//! Offscreen renderer for the specific evaluated glTF layout from exchange.py.
use serde_json::{Value, json};
use std::{fs, path::Path, time::Instant};
use wgpu::{util::DeviceExt, *};

fn number(v: &Value) -> f32 {
    v.as_f64().unwrap() as f32
}
fn index(v: &Value) -> usize {
    v.as_u64().unwrap() as usize
}
fn floats(v: &Value) -> Vec<f32> {
    v.as_array().unwrap().iter().map(number).collect()
}

fn unpack(doc: &Value, data: &[u8]) -> Vec<f32> {
    let mut result = Vec::new();
    let attr = |id: &Value| {
        let a = &doc["accessors"][index(id)];
        assert_eq!(a["componentType"], 5126);
        let v = &doc["bufferViews"][index(&a["bufferView"])];
        let start = index(&v["byteOffset"]);
        bytemuck::cast_slice::<u8, f32>(&data[start..start + index(&v["byteLength"])])
    };
    for node in doc["nodes"].as_array().unwrap() {
        let prim = &doc["meshes"][index(&node["mesh"])]["primitives"][0];
        let mat = &doc["materials"][index(&prim["material"])];
        let pbr = &mat["pbrMetallicRoughness"];
        let base = floats(&pbr["baseColorFactor"]);
        let meter = mat["name"]
            .as_str()
            .unwrap()
            .strip_prefix("Meter ")
            .map_or(-1., |n| n.parse::<f32>().unwrap());
        let mut emit = floats(&mat["emissiveFactor"]);
        if meter < 0. {
            for c in &mut emit {
                *c *= number(&mat["extras"]["strength"]);
            }
        }
        let moving = if node["extras"]["moving"] == true {
            1.
        } else {
            0.
        };
        let pos = attr(&prim["attributes"]["POSITION"]);
        let norm = attr(&prim["attributes"]["NORMAL"]);
        for (p, n) in pos.chunks_exact(3).zip(norm.chunks_exact(3)) {
            result.extend_from_slice(p);
            result.push(moving);
            result.extend_from_slice(n);
            result.push(meter);
            result.extend_from_slice(&base[..3]);
            result.push(number(&pbr["metallicFactor"]));
            result.extend_from_slice(&emit);
            result.push(number(&pbr["roughnessFactor"]));
        }
    }
    result
}

fn main() {
    let clock = Instant::now();
    let folder = Path::new("renders/phase00c/fader");
    let hd = std::env::args().any(|arg| arg == "--hd");
    let out = folder.join(if hd { "hd/native" } else { "native" });
    fs::create_dir_all(&out).unwrap();
    let doc: Value = serde_json::from_slice(&fs::read(folder.join("study.gltf")).unwrap()).unwrap();
    let vertices = unpack(&doc, &fs::read(folder.join("mesh.bin")).unwrap());
    let instance = Instance::default();
    let adapter = pollster::block_on(instance.request_adapter(&Default::default())).unwrap();
    let info = adapter.get_info();
    println!("{info:?}");
    assert_ne!(info.device_type, DeviceType::Cpu);
    let (device, queue) = pollster::block_on(adapter.request_device(&Default::default())).unwrap();
    let shader = device.create_shader_module(include_wgsl!("studio.wgsl"));
    let format = TextureFormat::Rgba8UnormSrgb;
    let depth = TextureFormat::Depth32Float;
    let pipe=device.create_render_pipeline(&RenderPipelineDescriptor{
        label:None,layout:None,vertex:VertexState{module:&shader,entry_point:Some("vs"),
            compilation_options:Default::default(),buffers:&[Some(VertexBufferLayout{
                array_stride:64, step_mode:VertexStepMode::Vertex,
                attributes:&vertex_attr_array![0=>Float32x4,1=>Float32x4,2=>Float32x4,3=>Float32x4]})]},
        fragment:Some(FragmentState{module:&shader,entry_point:Some("fs"),compilation_options:Default::default(),
            targets:&[Some(format.into())]}),primitive:Default::default(),
        depth_stencil:Some(DepthStencilState{format:depth,depth_write_enabled:Some(true),
            depth_compare:Some(CompareFunction::Less),stencil:Default::default(),bias:Default::default()}),
        multisample:MultisampleState{count:4,..Default::default()},multiview_mask:None,cache:None});
    let size = Extent3d {
        width: if hd { 1080 } else { 540 },
        height: if hd { 1920 } else { 960 },
        depth_or_array_layers: 1,
    };
    let texture = |format, sample_count, usage| {
        device.create_texture(&TextureDescriptor {
            label: None,
            size,
            mip_level_count: 1,
            sample_count,
            dimension: TextureDimension::D2,
            format,
            usage,
            view_formats: &[],
        })
    };
    let attachment = TextureUsages::RENDER_ATTACHMENT;
    let target = texture(format, 1, attachment | TextureUsages::COPY_SRC);
    let view = target.create_view(&Default::default());
    let msaa = texture(format, 4, attachment).create_view(&Default::default());
    let z = texture(depth, 4, attachment).create_view(&Default::default());
    let vb = device.create_buffer_init(&util::BufferInitDescriptor {
        label: None,
        contents: bytemuck::cast_slice(&vertices),
        usage: BufferUsages::VERTEX,
    });
    let buffer = |size, usage| {
        device.create_buffer(&BufferDescriptor {
            label: None,
            size,
            usage,
            mapped_at_creation: false,
        })
    };
    let row = (size.width * 4).next_multiple_of(256);
    let read = buffer(
        (row * size.height) as u64,
        BufferUsages::MAP_READ | BufferUsages::COPY_DST,
    );
    let ub = buffer(512, BufferUsages::UNIFORM | BufferUsages::COPY_DST);
    let group = device.create_bind_group(&BindGroupDescriptor {
        label: None,
        layout: &pipe.get_bind_group_layout(0),
        entries: &[BindGroupEntry {
            binding: 0,
            resource: ub.as_entire_binding(),
        }],
    });
    let ready = clock.elapsed().as_secs_f64() * 1000.;
    let mut results = Vec::new();
    for n in 33..=44 {
        let start = Instant::now();
        let frame = &doc["extras"]["frames"][n - 1];
        let mut params = floats(&frame["vp"]);
        params.extend(floats(&frame["camera"]));
        params.push(number(&frame["slide"]));
        params.extend(floats(&frame["meter"]));
        params.resize(64, 0.);
        for l in doc["extras"]["lights"].as_array().unwrap() {
            params.extend(floats(&l["position"]));
            params.push(number(&l["watts"]));
            params.extend(floats(&l["color"]));
            params.push(0.);
            let basis = floats(&l["rotation"]);
            for i in 0..2 {
                params.extend_from_slice(&basis[3 * i..3 * i + 3]);
                params.push(number(&l["size"][i]));
            }
        }
        queue.write_buffer(&ub, 0, bytemuck::cast_slice(&params));
        let mut enc = device.create_command_encoder(&Default::default());
        {
            let mut pass = enc.begin_render_pass(&RenderPassDescriptor {
                color_attachments: &[Some(RenderPassColorAttachment {
                    view: &msaa,
                    depth_slice: None,
                    resolve_target: Some(&view),
                    ops: Operations {
                        load: LoadOp::Clear(Color::BLACK),
                        store: StoreOp::Discard,
                    },
                })],
                depth_stencil_attachment: Some(RenderPassDepthStencilAttachment {
                    view: &z,
                    depth_ops: Some(Operations {
                        load: LoadOp::Clear(1.),
                        store: StoreOp::Discard,
                    }),
                    stencil_ops: None,
                }),
                ..Default::default()
            });
            pass.set_pipeline(&pipe);
            pass.set_bind_group(0, &group, &[]);
            pass.set_vertex_buffer(0, vb.slice(..));
            pass.draw(0..(vertices.len() / 16) as u32, 0..1);
        }
        enc.copy_texture_to_buffer(
            target.as_image_copy(),
            TexelCopyBufferInfo {
                buffer: &read,
                layout: TexelCopyBufferLayout {
                    offset: 0,
                    bytes_per_row: Some(row),
                    rows_per_image: None,
                },
            },
            size,
        );
        queue.submit([enc.finish()]);
        read.slice(..).map_async(MapMode::Read, |r| r.unwrap());
        device.poll(PollType::wait_indefinitely()).unwrap();
        let mut rgba = Vec::with_capacity((size.width * size.height * 4) as usize);
        for line in read
            .slice(..)
            .get_mapped_range()
            .unwrap()
            .chunks_exact(row as usize)
        {
            rgba.extend_from_slice(&line[..size.width as usize * 4]);
        }
        read.unmap();
        let raster = start.elapsed().as_secs_f64() * 1000.;
        let file = fs::File::create(out.join(format!("{n}.png"))).unwrap();
        let mut png = png::Encoder::new(file, size.width, size.height);
        png.set_color(png::ColorType::Rgba);
        png.set_compression(png::Compression::Fast);
        let mut writer = png.write_header().unwrap();
        writer.write_image_data(&rgba).unwrap();
        writer.finish().unwrap();
        results.push(
            json!({"n":n,"readback_ms":raster,"total_ms":start.elapsed().as_secs_f64()*1000.}),
        );
    }
    let stats = json!({"device":format!("{info:?}"),"ready_ms":ready,"frames":results,"wall_ms":clock.elapsed().as_secs_f64()*1000.});
    println!("{stats}");
    fs::write(out.join("stats.json"), stats.to_string()).unwrap();
}
