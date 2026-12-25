//! Prism: offline cinematic renderer on hardware ray queries.
//! Reads a plan written by studio/prism.py and speaks the same line protocol as the Blender worker.
mod denoise;
mod finish;
mod gentle;

use serde_json::Value;
use std::io::{Read, Seek, SeekFrom, Write};
use std::path::{Path, PathBuf};
use std::{fs, sync::mpsc, time::Instant};
use wgpu::util::{BufferInitDescriptor, DeviceExt};
use wgpu::*;

const CAMERA: usize = 20;
const MATERIAL: usize = 40;
const LIGHT: usize = 20;

fn floats(path: PathBuf) -> Vec<f32> {
    let bytes = fs::read(&path).unwrap_or_else(|e| panic!("{path:?}: {e}"));
    bytemuck::pod_collect_to_vec(&bytes)
}
fn int(v: &Value) -> usize {
    v.as_u64().expect("expected an integer") as usize
}
fn real(v: &Value, fallback: f32) -> f32 {
    v.as_f64().map_or(fallback, |x| x as f32)
}

struct Object {
    material: usize,
    kind: usize,
    first_vertex: usize,
    vertices: usize,
    first_index: usize,
    indices: usize,
    shadow: bool,
    deform: Option<fs::File>,
}

/// One frame of recorded motion.
struct Moment {
    cameras: Vec<f32>,
    matrices: Vec<f32>,
    visible: Vec<f32>,
    materials: Vec<f32>,
    lights: Vec<f32>,
    deform: Vec<(usize, Vec<f32>)>,
}

fn main() {
    let plan_path = std::env::args().nth(1).expect("usage: prism plan.json");
    let plan: Value = serde_json::from_slice(&fs::read(&plan_path).unwrap()).unwrap();
    let clock = Instant::now();
    let load = gentle::Workload::new(&plan["workload"]);
    load.apply();
    let bundle = Path::new(plan["bundle"].as_str().unwrap()).to_owned();
    let folder = Path::new(plan["folder"].as_str().unwrap()).to_owned();
    let doc: Value = serde_json::from_slice(&fs::read(bundle.join("scene.json")).unwrap()).unwrap();
    let (w, h) = (int(&plan["size"][0]), int(&plan["size"][1]));
    let samples = int(&plan["samples"]) as u32;
    let mut objects: Vec<Object> = doc["objects"]
        .as_array()
        .unwrap()
        .iter()
        .map(|o| Object {
            material: int(&o["material"]),
            kind: int(&o["kind"]),
            first_vertex: int(&o["first_vertex"]),
            vertices: int(&o["vertices"]),
            first_index: int(&o["first_index"]),
            indices: int(&o["indices"]),
            shadow: o["shadow"] == true,
            deform: o["deform"].as_str().map(|f| fs::File::open(bundle.join(f)).unwrap()),
        })
        .collect();
    let light_count = doc["lights"].as_array().unwrap().len();
    let material_count = doc["materials"].as_array().unwrap().len();

    // ---------------------------------------------------------------- device
    let instance = Instance::default();
    let adapter = pollster::block_on(instance.request_adapter(&RequestAdapterOptions {
        power_preference: PowerPreference::HighPerformance,
        ..Default::default()
    }))
    .expect("no Vulkan adapter");
    let need = Features::EXPERIMENTAL_RAY_QUERY;
    assert!(adapter.features().contains(need), "{} has no hardware ray queries", adapter.get_info().name);
    let (device, queue) = pollster::block_on(adapter.request_device(&DeviceDescriptor {
        required_features: need,
        required_limits: adapter.limits(),
        // Ray queries are marked experimental in wgpu 30. Every shape used here is validated by tests.
        experimental_features: unsafe { ExperimentalFeatures::enabled() },
        ..Default::default()
    }))
    .expect("device");
    println!("Prism on {}", adapter.get_info().name);

    // ---------------------------------------------------------------- geometry
    let store = |bytes: &[u8], usage| device.create_buffer_init(&BufferInitDescriptor { label: None, contents: bytes, usage });
    let input = BufferUsages::STORAGE | BufferUsages::BLAS_INPUT | BufferUsages::COPY_DST;
    let rest = floats(bundle.join("positions.bin"));
    let positions = store(bytemuck::cast_slice(&rest), input);
    let indices = store(&fs::read(bundle.join("indices.bin")).unwrap(), input);
    let attributes = store(&fs::read(bundle.join("attributes.bin")).unwrap(), BufferUsages::STORAGE);
    let table: Vec<u32> = objects
        .iter()
        .flat_map(|o| [o.first_index, o.first_vertex, o.material, o.kind].map(|x| x as u32))
        .collect();
    let table = store(bytemuck::cast_slice(&table), BufferUsages::STORAGE);
    let world = store(&fs::read(bundle.join("world.bin")).unwrap(), BufferUsages::STORAGE);
    let sizes: Vec<BlasTriangleGeometrySizeDescriptor> = objects
        .iter()
        .map(|o| BlasTriangleGeometrySizeDescriptor {
            vertex_format: VertexFormat::Float32x3,
            vertex_count: o.vertices as u32,
            index_format: Some(IndexFormat::Uint32),
            index_count: Some(o.indices as u32),
            flags: if o.kind == 1 || o.kind == 2 {
                AccelerationStructureGeometryFlags::NO_DUPLICATE_ANY_HIT_INVOCATION
            } else {
                AccelerationStructureGeometryFlags::OPAQUE
            },
        })
        .collect();
    let blas: Vec<Blas> = sizes
        .iter()
        .zip(&objects)
        .map(|(size, o)| {
            device.create_blas(
                &CreateBlasDescriptor {
                    label: None,
                    flags: if o.deform.is_some() {
                        AccelerationStructureFlags::PREFER_FAST_BUILD
                    } else {
                        AccelerationStructureFlags::PREFER_FAST_TRACE
                    },
                    update_mode: AccelerationStructureUpdateMode::Build,
                },
                BlasGeometrySizeDescriptors::Triangles { descriptors: vec![size.clone()] },
            )
        })
        .collect();
    let build = |i: usize| BlasBuildEntry {
        blas: &blas[i],
        geometry: BlasGeometries::TriangleGeometries(vec![BlasTriangleGeometry {
            size: &sizes[i],
            vertex_buffer: &positions,
            first_vertex: objects_first(&doc, i),
            vertex_stride: 12,
            index_buffer: Some(&indices),
            first_index: Some(sizes_first(&doc, i)),
            transform_buffer: None,
            transform_buffer_offset: None,
        }]),
    };
    let mut tlas = device.create_tlas(&CreateTlasDescriptor {
        label: None,
        max_instances: objects.len() as u32,
        flags: AccelerationStructureFlags::PREFER_FAST_TRACE,
        update_mode: AccelerationStructureUpdateMode::Build,
    });
    let all: Vec<_> = (0..objects.len()).map(build).collect();
    let mut enc = device.create_command_encoder(&Default::default());
    enc.build_acceleration_structures(&all, std::iter::empty());
    queue.submit([enc.finish()]);

    // ---------------------------------------------------------------- resources
    let (iw, ih, layers) = match doc["images"].as_array() {
        Some(a) => (int(&a[0]) as u32, int(&a[1]) as u32, int(&a[2]) as u32),
        None => (1, 1, 1),
    };
    let blank = vec![0u8; 8];
    let pixels = if doc["images"].is_array() { fs::read(bundle.join("images.bin")).unwrap() } else { blank };
    let pictures = device.create_texture_with_data(
        &queue,
        &TextureDescriptor {
            label: None,
            size: Extent3d { width: iw, height: ih, depth_or_array_layers: layers },
            mip_level_count: 1,
            sample_count: 1,
            dimension: TextureDimension::D2,
            format: TextureFormat::Rgba16Float,
            usage: TextureUsages::TEXTURE_BINDING,
            view_formats: &[],
        },
        util::TextureDataOrder::LayerMajor,
        &pixels,
    );
    drop(pixels);
    let sampler = device.create_sampler(&SamplerDescriptor {
        mag_filter: FilterMode::Linear,
        min_filter: FilterMode::Linear,
        ..Default::default()
    });
    let blank = |size: usize, usage| {
        device.create_buffer(&BufferDescriptor { label: None, size: size as u64, usage, mapped_at_creation: false })
    };
    let globals = blank(256, BufferUsages::UNIFORM | BufferUsages::COPY_DST);
    let writable = BufferUsages::STORAGE | BufferUsages::COPY_DST;
    let materials = blank(material_count * MATERIAL * 4, writable);
    let lights = blank(light_count.max(1) * LIGHT * 4, writable);
    let film_bytes = w * h * 16 * 3;
    let film = blank(film_bytes, BufferUsages::STORAGE | BufferUsages::COPY_SRC);
    let readback = blank(film_bytes, BufferUsages::MAP_READ | BufferUsages::COPY_DST);
    let source = fs::read_to_string(plan["shader"].as_str().unwrap()).unwrap();
    let shader = device.create_shader_module(ShaderModuleDescriptor { label: Some("trace"), source: ShaderSource::Wgsl(source.into()) });
    let pipe = device.create_compute_pipeline(&ComputePipelineDescriptor {
        label: None,
        layout: None,
        module: &shader,
        entry_point: Some("main"),
        compilation_options: Default::default(),
        cache: None,
    });
    let picture_view = pictures.create_view(&TextureViewDescriptor { dimension: Some(TextureViewDimension::D2Array), ..Default::default() });
    let buffers = [&indices, &positions, &attributes, &table, &materials, &lights, &world];
    let mut entries = vec![
        BindGroupEntry { binding: 0, resource: globals.as_entire_binding() },
        BindGroupEntry { binding: 1, resource: tlas.as_binding() },
        BindGroupEntry { binding: 9, resource: BindingResource::TextureView(&picture_view) },
        BindGroupEntry { binding: 10, resource: BindingResource::Sampler(&sampler) },
        BindGroupEntry { binding: 11, resource: film.as_entire_binding() },
    ];
    for (i, b) in buffers.iter().enumerate() {
        entries.push(BindGroupEntry { binding: 2 + i as u32, resource: b.as_entire_binding() });
    }
    let bind = device.create_bind_group(&BindGroupDescriptor { label: None, layout: &pipe.get_bind_group_layout(0), entries: &entries });

    // ---------------------------------------------------------------- finishing thread
    let look = &doc["look"];
    let bloom = &look["bloom"];
    let finish = finish::Look {
        lut: floats(bundle.join("view.bin")),
        n: int(&doc["view"]),
        threshold: real(&bloom["threshold"], 1.),
        strength: real(&bloom["strength"], 0.),
        size: real(&bloom["size"], 0.45),
        grain: real(&look["grain"], 0.),
        vignette: real(&look["vignette"], 0.),
    };
    // Phase 0D sampling, kept as a reference control, used one noise pattern for the whole film.
    let classic = plan["classic"] == true;
    let clean = plan["denoise"] == true;
    let raw = plan["raw"] == true;
    let denoiser = clean.then(|| {
        let folder = Path::new(plan["oidn"].as_str().unwrap());
        denoise::Denoiser::new(folder, w, h, plan["prefilter"] != "FAST").unwrap_or_else(|e| panic!("denoiser: {e}"))
    });
    if let Some(d) = &denoiser {
        println!("Denoising on {}", d.name);
    }
    println!("SETUP {}", clock.elapsed().as_secs_f64());
    // The CPU grades and compresses one frame while the GPU works on the next. Tracing and denoising
    // stay on one thread. Letting two APIs compete for the GPU once cost us the device mid-film.
    let (send, receive) = mpsc::sync_channel::<(u32, Vec<f32>, f64, f64, f64)>(1);
    let (recycle, spare) = mpsc::channel::<Vec<f32>>();
    let worker = std::thread::spawn(move || {
        let mut last = Instant::now();
        for (n, film, traced, denoised, rested) in receive {
            let begin = Instant::now();
            if raw {
                fs::write(folder.join(format!("{n:06}.raw")), bytemuck::cast_slice(&film)).unwrap();
            }
            finish.save(&film, w, h, n, &folder.join(format!("{n:06}.part.png")));
            let done = begin.elapsed().as_secs_f64();
            println!("TIMING {n} trace {traced:.3} denoise {denoised:.3} finish {done:.3} rest {rested:.3}");
            println!("FRAME {n} {}", last.elapsed().as_secs_f64());
            std::io::stdout().flush().unwrap();
            last = Instant::now();
            let _ = recycle.send(film);
        }
    });

    // ---------------------------------------------------------------- frames
    let mut frames = fs::File::open(bundle.join("frames.bin")).unwrap();
    let stride = int(&doc["frame_bytes"]);
    for n in plan["frames"].as_array().unwrap() {
        let n = int(n);
        load.wait_for_room();
        let begin = Instant::now();
        let mut rested = 0f64;
        let at = read_moment(&mut frames, stride, n, &mut objects, material_count, light_count);
        queue.write_buffer(&materials, 0, bytemuck::cast_slice(&at.materials));
        if light_count > 0 {
            queue.write_buffer(&lights, 0, bytemuck::cast_slice(&at.lights));
        }
        // Skip the beam query on frames where nothing additive is lit.
        let beams = objects.iter().enumerate().any(|(i, o)| {
            let m = &at.materials[o.material * MATERIAL..];
            o.kind == 2 && at.visible[i] > 0. && m[26] > 0. && m[25] > 0.
        });
        let seed = plan["seed"].as_u64().unwrap_or(0) as u32 ^ if classic { 0 } else { (n as u32).wrapping_mul(0x9e3779b9) };
        for s in 0..samples {
            let time = (s as f32 + 0.5) / samples as f32;
            let count = objects.len();
            for (i, o) in objects.iter().enumerate() {
                let m: [f32; 12] = std::array::from_fn(|k| {
                    at.matrices[12 * i + k] * (1. - time) + at.matrices[12 * (count + i) + k] * time
                });
                let mask = match (o.kind, o.shadow) {
                    (1, _) => 2,
                    (2, _) => 4,
                    (_, true) => 1,
                    _ => 8,
                };
                let shown = at.visible[i] > 0. && (o.kind != 2 || beams);
                tlas[i] = shown.then(|| TlasInstance::new(&blas[i], m, i as u32, mask));
            }
            let mut moved = vec![];
            if beams || at.deform.iter().any(|(i, _)| objects[*i].kind != 2) {
                for (i, d) in &at.deform {
                    let half = d.len() / 2;
                    let mixed: Vec<f32> = (0..half).map(|k| d[k] * (1. - time) + d[half + k] * time).collect();
                    queue.write_buffer(&positions, 12 * objects[*i].first_vertex as u64, bytemuck::cast_slice(&mixed));
                    moved.push(build(*i));
                }
            }
            let mut g = at.cameras.clone();
            let max_glass = int(&plan["glass"]) as u32;
            let head = [w as u32, h as u32, s, samples, seed, light_count as u32, beams as u32, max_glass, int(&plan["bounces"]) as u32];
            g.extend(head.map(f32::from_bits));
            g.extend([real(&look["clamp"], 10.), time, 0.]);
            // Short dispatches let the desktop use the GPU in between. One band per frame is the fastest.
            let rows = h.div_ceil(8).div_ceil(load.bands);
            for band in 0..load.bands {
                let left = h.div_ceil(8).saturating_sub(band * rows).min(rows);
                if left == 0 {
                    break;
                }
                *g.last_mut().unwrap() = f32::from_bits((band * rows * 8) as u32);
                queue.write_buffer(&globals, 0, bytemuck::cast_slice(&g));
                let mut enc = device.create_command_encoder(&Default::default());
                if band == 0 {
                    enc.build_acceleration_structures(&moved, [&tlas]);
                }
                {
                    let mut pass = enc.begin_compute_pass(&Default::default());
                    pass.set_pipeline(&pipe);
                    pass.set_bind_group(0, &bind, &[]);
                    pass.dispatch_workgroups((w as u32).div_ceil(8), left as u32, 1);
                }
                if s + 1 == samples && band * rows + left == h.div_ceil(8) {
                    enc.copy_buffer_to_buffer(&film, 0, &readback, 0, film_bytes as u64);
                }
                let sent = Instant::now();
                queue.submit([enc.finish()]);
                if load.rest > 0. || load.bands > 1 || s % 2 == 1 {
                    device.poll(PollType::wait_indefinitely()).unwrap(); // keep the driver queue short
                }
                rested += load.breathe(sent.elapsed());
            }
        }
        readback.slice(..).map_async(MapMode::Read, |r| r.unwrap());
        device.poll(PollType::wait_indefinitely()).unwrap();
        let mut host = spare.try_recv().unwrap_or_else(|_| vec![0f32; w * h * 4]);
        let traced;
        {
            let mapped = readback.slice(..).get_mapped_range().unwrap();
            let film: &[f32] = bytemuck::cast_slice(&mapped);
            if let Some(d) = &denoiser {
                let all = unsafe { std::slice::from_raw_parts_mut(d.shared, w * h * 16) };
                all[..film.len()].copy_from_slice(film);
                traced = begin.elapsed().as_secs_f64();
                d.run();
                rested += load.breathe(std::time::Duration::from_secs_f64(begin.elapsed().as_secs_f64() - traced));
                host.copy_from_slice(&all[w * h * 12..]);
            } else {
                host.copy_from_slice(&film[..w * h * 4]);
                traced = begin.elapsed().as_secs_f64();
            }
        }
        readback.unmap();
        send.send((n as u32, host, traced, begin.elapsed().as_secs_f64() - traced, rested)).unwrap();
    }
    drop(send);
    worker.join().expect("finishing thread failed");
    if let Some(bytes) = peak_memory() {
        println!("PEAK {bytes}");
    }
    if let Some(seconds) = gentle::cpu_seconds() {
        println!("CPU {seconds:.2}");
    }
    println!("COMPLETE");
}

/// Peak working set of this process, matching the Blender worker's report.
#[cfg(windows)]
fn peak_memory() -> Option<usize> {
    #[repr(C)]
    #[derive(Default)]
    struct Counters {
        size: u32,
        faults: u32,
        peak: usize,
        rest: [usize; 7],
    }
    #[link(name = "psapi")]
    unsafe extern "system" {
        fn GetProcessMemoryInfo(process: isize, counters: *mut Counters, size: u32) -> i32;
    }
    let size = std::mem::size_of::<Counters>() as u32;
    let mut c = Counters { size, ..Default::default() };
    (unsafe { GetProcessMemoryInfo(-1, &mut c, size) } != 0).then_some(c.peak)
}
#[cfg(not(windows))]
fn peak_memory() -> Option<usize> {
    None
}

fn objects_first(doc: &Value, i: usize) -> u32 {
    int(&doc["objects"][i]["first_vertex"]) as u32
}
fn sizes_first(doc: &Value, i: usize) -> u32 {
    int(&doc["objects"][i]["first_index"]) as u32
}

fn read_moment(f: &mut fs::File, stride: usize, n: usize, objects: &mut [Object], materials: usize, lights: usize) -> Moment {
    let mut bytes = vec![0u8; stride];
    f.seek(SeekFrom::Start((stride * (n - 1)) as u64)).unwrap();
    f.read_exact(&mut bytes).expect("frame missing from bundle");
    let all: Vec<f32> = bytemuck::pod_collect_to_vec(&bytes);
    let mut at = 0;
    let mut take = |count: usize| {
        at += count;
        all[at - count..at].to_vec()
    };
    let count = objects.len();
    let cameras = take(2 * CAMERA);
    let matrices = take(24 * count);
    let visible = take(count);
    let materials = take(materials * MATERIAL);
    let lights = take(lights * LIGHT);
    let mut deform = vec![];
    for (i, o) in objects.iter_mut().enumerate() {
        if let Some(file) = &mut o.deform {
            let mut bytes = vec![0u8; 24 * o.vertices];
            file.seek(SeekFrom::Start((bytes.len() * (n - 1)) as u64)).unwrap();
            file.read_exact(&mut bytes).unwrap();
            deform.push((i, bytemuck::pod_collect_to_vec(&bytes)));
        }
    }
    Moment { cameras, matrices, visible, materials, lights, deform }
}