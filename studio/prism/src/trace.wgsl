// Path tracer for Prism. Hardware ray queries, one sample per pixel per dispatch.
enable wgpu_ray_query;

struct Globals {
  cam: array<vec4f, 5>,     // origin+half width, right+half height, up+focus, forward+lens radius, shift
  cam1: array<vec4f, 5>,    // the same at shutter close
  width: u32, height: u32, sample: u32, samples: u32,
  seed: u32, lights: u32, beams: u32, max_glass: u32,
  max_bounces: u32, clamp_indirect: f32, time: f32, pad: f32,
};
struct Object { first_index: u32, first_vertex: u32, material: u32, kind: u32 };
struct Light { center: vec4f, u: vec4f, v: vec4f, radiance: vec4f, normal: vec4f };
struct Material {
  base: vec3f, metallic: f32,
  roughness: f32, ior: f32, transmission: f32, coat: f32,
  coat_roughness: f32, film: f32, film_ior: f32, anisotropic: f32,
  emission: vec3f, strength: f32,
  noise_scale: f32, noise_detail: f32, bump: f32, turned: f32,
  vary: f32, vary_scale: f32, kind: f32, layers: f32,
  focus: f32, head: f32, gain: f32, specular: f32,
  shadow: vec3f, mosaic: f32,
  dispersion: f32, flutes: f32, layer: f32, quiet: f32,
  stretch: vec3f, spare: f32,
};

@group(0) @binding(0) var<uniform> g: Globals;
@group(0) @binding(1) var scene: acceleration_structure;
@group(0) @binding(2) var<storage, read> indices: array<u32>;
@group(0) @binding(3) var<storage, read> positions: array<f32>;
@group(0) @binding(4) var<storage, read> attributes: array<f32>;
@group(0) @binding(5) var<storage, read> objects: array<Object>;
@group(0) @binding(6) var<storage, read> materials: array<Material>;
@group(0) @binding(7) var<storage, read> lights: array<Light>;
@group(0) @binding(8) var<storage, read> world: array<vec4f>;
@group(0) @binding(9) var pictures: texture_2d_array<f32>;
@group(0) @binding(10) var smooth_sampler: sampler;
@group(0) @binding(11) var<storage, read_write> film: array<vec4f>;

const PI = 3.14159265;
const SOLID = 1u; const GLASS = 2u; const BEAM = 4u; const GHOST = 8u;
const DIFFUSE_BIT = 1u; const GLOSSY_BIT = 2u; const TRANSMIT_BIT = 4u;

// ------------------------------------------------------------ sampling
var<private> pixel_key: u32;

fn hash(v: u32) -> u32 {
  var x = v;
  x = (x ^ (x >> 16u)) * 0x7feb352du;
  x = (x ^ (x >> 15u)) * 0x846ca68bu;
  return x ^ (x >> 16u);
}
fn owen(v: u32, seed: u32) -> u32 {  // Laine-Karras scramble of a reversed integer
  var x = v + seed;
  x ^= x * 0x6c50b47cu; x ^= x * 0xb82f1e52u; x ^= x * 0xc7afe638u; x ^= x * 0x8d22f6e6u;
  return x;
}
/// Owen-scrambled (0,2)-sequence point for one decision along the path.
fn rnd(dim: u32) -> vec2f {
  let key = hash(pixel_key + dim * 0x9e3779b9u);
  let index = reverseBits(owen(reverseBits(g.sample), key));
  var y = 0u; var c = 0x80000000u; var i = index;
  for (var k = 0; k < 8 && i != 0u; k++) {
    if ((i & 1u) != 0u) { y ^= c; }
    c ^= c >> 1u; i >>= 1u;
  }
  let sx = reverseBits(owen(index, hash(key ^ 0x51633e2du)));
  let sy = reverseBits(owen(reverseBits(y), hash(key ^ 0x68bc21ebu)));
  return vec2f(f32(sx >> 8u), f32(sy >> 8u)) / 16777216.0;
}
fn disk(u: vec2f) -> vec2f {
  let r = sqrt(u.x); let a = 2.0 * PI * u.y;
  return r * vec2f(cos(a), sin(a));
}
fn basis(n: vec3f) -> mat3x3f {
  let s = select(-1.0, 1.0, n.z >= 0.0);
  let a = -1.0 / (s + n.z); let b = n.x * n.y * a;
  return mat3x3f(vec3f(1.0 + s * n.x * n.x * a, s * b, -s * n.x), vec3f(b, s + n.y * n.y * a, -n.y), n);
}

// ------------------------------------------------------------ noise
fn lattice(p: vec3i) -> vec3f {
  let h = hash(u32(p.x) * 73856093u ^ u32(p.y) * 19349663u ^ u32(p.z) * 83492791u);
  return vec3f(vec3u(h, h >> 10u, h >> 20u) & vec3u(1023u)) / 511.5 - 1.0;
}
/// Gradient noise value and analytic gradient, value near -0.7..0.7.
fn gnoise(p: vec3f) -> vec4f {
  let i = vec3i(floor(p)); let f = fract(p);
  let u = f * f * f * (f * (f * 6.0 - 15.0) + 10.0);
  let du = 30.0 * f * f * (f * (f - 2.0) + 1.0);
  var g8: array<vec3f, 8>; var v8: array<f32, 8>;
  for (var k = 0; k < 8; k++) {
    let o = vec3i(k & 1, (k >> 1u) & 1, k >> 2u);
    g8[k] = lattice(i + o); v8[k] = dot(g8[k], f - vec3f(o));
  }
  let x0 = mix(vec4f(g8[0], v8[0]), vec4f(g8[1], v8[1]), u.x);
  let x1 = mix(vec4f(g8[2], v8[2]), vec4f(g8[3], v8[3]), u.x);
  let x2 = mix(vec4f(g8[4], v8[4]), vec4f(g8[5], v8[5]), u.x);
  let x3 = mix(vec4f(g8[6], v8[6]), vec4f(g8[7], v8[7]), u.x);
  let y0 = mix(x0, x1, u.y); let y1 = mix(x2, x3, u.y);
  let m = mix(y0, y1, u.z);
  let dx = mix(mix(v8[1] - v8[0], v8[3] - v8[2], u.y), mix(v8[5] - v8[4], v8[7] - v8[6], u.y), u.z);
  let dy = mix(x1.w - x0.w, x3.w - x2.w, u.z);
  let dz = y1.w - y0.w;
  return vec4f(m.xyz + du * vec3f(dx, dy, dz), m.w);
}

// ------------------------------------------------------------ rays and surfaces
struct Hit {
  ok: bool, t: f32, object: u32, front: bool,
  p: vec3f, local: vec3f, ng: vec3f, n: vec3f, uv: vec2f, tangent: vec3f,
};

fn vertex(i: u32) -> vec3f { return vec3f(positions[3u * i], positions[3u * i + 1u], positions[3u * i + 2u]); }

fn intersect(o: vec3f, d: vec3f, tmax: f32) -> Hit {
  var q: ray_query;
  rayQueryInitialize(&q, scene, RayDesc(RAY_FLAG_FORCE_OPAQUE, SOLID | GLASS | GHOST, 0.0, tmax, o, d));
  rayQueryProceed(&q);
  let r = rayQueryGetCommittedIntersection(&q);
  var h: Hit;
  if (r.kind == RAY_QUERY_INTERSECTION_NONE) { return h; }
  h.ok = true; h.t = r.t; h.object = r.instance_custom_data;
  let ob = objects[h.object];
  let at = ob.first_index + 3u * r.primitive_index;
  let i = vec3u(indices[at], indices[at + 1u], indices[at + 2u]) + ob.first_vertex;
  let b = vec3f(1.0 - r.barycentrics.x - r.barycentrics.y, r.barycentrics);
  let a0 = vertex(i.x); let a1 = vertex(i.y); let a2 = vertex(i.z);
  h.local = a0 * b.x + a1 * b.y + a2 * b.z;
  h.p = r.object_to_world * vec4f(h.local, 1.0);
  let inv = r.world_to_object;
  let m = transpose(mat3x3f(inv[0], inv[1], inv[2]));  // normals use the inverse transpose
  h.ng = normalize(m * cross(a1 - a0, a2 - a0));
  var n = vec3f(0.0); var uv = vec2f(0.0);
  for (var k = 0u; k < 3u; k++) {
    let v = 8u * i[k];
    n += b[k] * vec3f(attributes[v], attributes[v + 1u], attributes[v + 2u]);
    uv += b[k] * vec2f(attributes[v + 3u], attributes[v + 4u]);
  }
  h.n = normalize(m * n); h.uv = uv;
  if (dot(h.n, h.ng) < 0.0) { h.ng = -h.ng; }
  h.front = dot(h.ng, d) < 0.0;
  let around = vec3f(-h.local.y, h.local.x, 0.0);
  h.tangent = (r.object_to_world * vec4f(around, 0.0));
  return h;
}

fn nudge(p: vec3f, n: vec3f, d: vec3f) -> vec3f {
  let scale = max(max(abs(p.x), abs(p.y)), max(abs(p.z), 8.0));
  return p + n * select(-1.0, 1.0, dot(n, d) > 0.0) * scale * 8e-6;
}

/// Straight-line visibility. Glass tints the light instead of blocking it, w reports a clear view.
fn visibility(o: vec3f, d: vec3f, tmax: f32) -> vec4f {
  var q: ray_query; var tint = vec4f(1.0);
  rayQueryInitialize(&q, scene, RayDesc(RAY_FLAG_TERMINATE_ON_FIRST_HIT, SOLID | GLASS, 0.0, tmax, o, d));
  while (rayQueryProceed(&q)) {
    let c = rayQueryGetCandidateIntersection(&q);
    tint *= vec4f(materials[objects[c.instance_custom_data].material].shadow, 0.0);
  }
  if (rayQueryGetCommittedIntersection(&q).kind != RAY_QUERY_INTERSECTION_NONE) { return vec4f(0.0); }
  return tint;
}

/// Glossy light rays stop at smooth glass. The continuing path refracts through it instead.
fn clear(o: vec3f, d: vec3f, tmax: f32) -> f32 {
  var q: ray_query;
  rayQueryInitialize(&q, scene, RayDesc(RAY_FLAG_TERMINATE_ON_FIRST_HIT | RAY_FLAG_FORCE_OPAQUE, SOLID | GLASS, 0.0, tmax, o, d));
  rayQueryProceed(&q);
  return select(0.0, 1.0, rayQueryGetCommittedIntersection(&q).kind == RAY_QUERY_INTERSECTION_NONE);
}

/// Additive light paths crossed by this segment.
fn beams(o: vec3f, d: vec3f, tmax: f32) -> vec3f {
  var q: ray_query; var sum = vec3f(0.0);
  rayQueryInitialize(&q, scene, RayDesc(RAY_FLAG_FORCE_NO_OPAQUE, BEAM, 0.0, tmax, o, d));
  while (rayQueryProceed(&q)) {
    let c = rayQueryGetCandidateIntersection(&q);
    if (c.t >= tmax) { continue; }
    let ob = objects[c.instance_custom_data]; let m = materials[ob.material];
    let at = ob.first_index + 3u * c.primitive_index;
    let i = vec3u(indices[at], indices[at + 1u], indices[at + 2u]) + ob.first_vertex;
    let b = vec3f(1.0 - c.barycentrics.x - c.barycentrics.y, c.barycentrics);
    var n = vec3f(0.0); var tone = vec3f(0.0); var travel = 0.0;
    for (var k = 0u; k < 3u; k++) {
      let v = 8u * i[k];
      n += b[k] * vec3f(attributes[v], attributes[v + 1u], attributes[v + 2u]);
      tone += b[k] * unpack4x8unorm(bitcast<u32>(attributes[v + 5u])).rgb;
      travel += b[k] * attributes[v + 6u];
    }
    let behind = m.head - travel;
    let tip = pow(saturate(1.0 - 9.0 * abs(behind)), 3.0);
    let core = pow(min(abs(dot(normalize(c.object_to_world * vec4f(n, 0.0)), d)), 1.0), 1.4);
    sum += tone * saturate(behind * 60.0) * (1.0 + 5.0 * tip) * core * m.gain;
  }
  return sum;
}

fn environment(d: vec3f) -> vec3f {
  let u = (atan2(d.x, d.y) / (2.0 * PI) + 0.5) * 1024.0 - 0.5;
  let v = clamp((asin(clamp(d.z, -1.0, 1.0)) / PI + 0.5) * 512.0 - 0.5, 0.0, 510.99);
  let x = floor(u); let f = vec2f(u - x, fract(v)); let y = u32(v);
  let x0 = u32(i32(x) + 1024) % 1024u; let x1 = (x0 + 1u) % 1024u;
  return mix(mix(world[y * 1024u + x0], world[y * 1024u + x1], f.x),
             mix(world[(y + 1u) * 1024u + x0], world[(y + 1u) * 1024u + x1], f.x), f.y).rgb;
}

// ------------------------------------------------------------ area lights
struct Glow { t: f32, value: vec3f, density: f32 };

fn emitted(l: Light, uv: vec2f) -> vec3f {
  let f = l.radiance.w;
  if (f == 0.0) { return l.radiance.rgb; }
  return l.radiance.rgb * f * f * saturate(1.0 - uv.x * uv.x) * saturate(1.0 - uv.y * uv.y);
}
fn look_at_lights(o: vec3f, d: vec3f, tmax: f32, bit: u32) -> Glow {
  var r = Glow(tmax, vec3f(0.0), 0.0);
  for (var i = 0u; i < g.lights; i++) {
    let l = lights[i];
    let c = dot(d, l.normal.xyz);
    if (c >= -1e-5 || (u32(l.u.w) & bit) == 0u) { continue; }
    let t = dot(l.center.xyz - o, l.normal.xyz) / c;
    if (t <= 0.0 || t >= r.t) { continue; }
    let q = o + d * t - l.center.xyz;
    let uv = vec2f(dot(q, l.u.xyz) / dot(l.u.xyz, l.u.xyz), dot(q, l.v.xyz) / dot(l.v.xyz, l.v.xyz));
    if (max(abs(uv.x), abs(uv.y)) > 1.0 || (l.center.w > 0.5 && dot(uv, uv) > 1.0)) { continue; }
    r = Glow(t, emitted(l, uv), -t * t / (l.v.w * c));
  }
  return r;
}

/// Diffuse light: one point per light, then one shadow ray for a contribution-weighted pick.
fn sample_lights(p: vec3f, n: vec3f, ng: vec3f, dim: u32) -> vec3f {
  var total = 0.0; var chosen = vec3f(0.0); var weight = 0.0; var way = vec3f(0.0); var reach = 0.0;
  var pick = rnd(dim).x;
  for (var i = 0u; i < g.lights; i++) {
    let l = lights[i];
    if ((u32(l.u.w) & DIFFUSE_BIT) == 0u) { continue; }
    let u = rnd(dim + 1u + i);
    let uv = select(u * 2.0 - 1.0, disk(u), l.center.w > 0.5);
    let q = l.center.xyz + l.u.xyz * uv.x + l.v.xyz * uv.y - p;
    let d2 = dot(q, q); let d = q / sqrt(d2);
    let c = dot(n, d); let e = -dot(d, l.normal.xyz);
    if (c <= 0.0 || e <= 0.0 || dot(ng, d) <= 0.0) { continue; }
    let value = emitted(l, uv) * c * e * l.v.w / (d2 * PI);
    let w = max(value.x, max(value.y, value.z));
    if (w <= 0.0) { continue; }
    total += w;
    if (pick * total < w) { chosen = value; weight = w; way = d; reach = sqrt(d2); pick = pick * total / w; }
    else { pick = (pick * total - w) / max(total - w, 1e-9); }
  }
  if (weight <= 0.0) { return vec3f(0.0); }
  return chosen * (total / weight) * visibility(nudge(p, ng, way), way, reach * 0.9999).rgb;
}

// ------------------------------------------------------------ microfacets
fn half_vector(v: vec3f, a: vec2f, u: vec2f) -> vec3f {  // spherical-cap visible normals
  let s = normalize(vec3f(a * v.xy, v.z));
  let phi = 2.0 * PI * u.x; let z = (1.0 - u.y) * (1.0 + s.z) - s.z;
  let r = sqrt(saturate(1.0 - z * z));
  let c = vec3f(r * cos(phi), r * sin(phi), z) + s;
  return normalize(vec3f(a * c.xy, max(c.z, 1e-6)));
}
fn lambda(v: vec3f, a: vec2f) -> f32 {
  let t = a * v.xy;
  return 0.5 * (sqrt(1.0 + dot(t, t) / max(v.z * v.z, 1e-9)) - 1.0);
}
fn schlick(f0: vec3f, c: f32) -> vec3f { return f0 + (1.0 - f0) * pow(saturate(1.0 - c), 5.0); }

fn amplitude(n0: f32, c0: f32, n1: f32, c1: f32) -> vec2f {  // s and p reflection amplitudes
  return vec2f((n0 * c0 - n1 * c1) / (n0 * c0 + n1 * c1), (n1 * c0 - n0 * c1) / (n1 * c0 + n0 * c1));
}
/// Dielectric reflectance, with interference in an optional coating (nm).
fn reflectance(c0: f32, n0: f32, n1: f32, film: f32, film_ior: f32) -> vec3f {
  let s2 = n0 * n0 * (1.0 - c0 * c0);
  if (s2 >= n1 * n1) { return vec3f(1.0); }
  let c1 = sqrt(1.0 - s2 / (n1 * n1));
  if (film <= 0.0 || s2 >= film_ior * film_ior) {
    let r = amplitude(n0, c0, n1, c1);
    return vec3f(0.5 * dot(r, r));
  }
  let cf = sqrt(1.0 - s2 / (film_ior * film_ior));
  let a = amplitude(n0, c0, film_ior, cf); let b = amplitude(film_ior, cf, n1, c1);
  let ab = a * b; let sq = a * a + b * b;
  var out = vec3f(0.0);
  let waves = vec3f(612.0, 549.0, 464.0);
  for (var k = 0; k < 3; k++) {
    // Each channel covers a broad band, so thick films lose contrast and turn pastel.
    let phase = 4.0 * PI * film_ior * film * cf / waves[k];
    let x = cos(phase) * exp(-0.0035 * phase * phase);
    let r = (sq + 2.0 * ab * x) / (1.0 + ab * ab + 2.0 * ab * x);
    out[k] = 0.5 * (r.x + r.y);
  }
  return out;
}

struct Look { base: vec3f, n: vec3f, rough: f32 };

/// Procedural detail. Anything finer than the pixel becomes roughness instead of shimmer.
fn detail(h: Hit, m: Material, n0: vec3f, footprint: f32, near: bool) -> Look {
  var s = Look(m.base, n0, m.roughness);
  if (m.vary > 0.0 && near) {
    var a = 0.0; var amp = 0.5; var p = h.local * m.vary_scale;
    for (var k = 0; k < 4; k++) { a += amp * gnoise(p).w; p = p * 2.0 + 7.1; amp *= 0.5; }
    s.rough = clamp(m.roughness + m.vary * a, 0.02, 1.0);
  }
  if (m.bump <= 0.0) { return s; }
  var slope = vec3f(0.0); var lost = 0.0;
  let turned = m.turned > 0.0;
  let radius = max(length(h.local.xy), 1e-4);
  let along = select(m.stretch, vec3f(1.0), turned);
  let finest = max(along.x, max(along.y, along.z)); let mean = dot(along, along) / 3.0;
  var f = select(m.noise_scale, m.turned, turned); var amp = m.bump * 0.55;
  for (var k = 0; k < 3; k++) {
    let keep = 1.0 - smoothstep(0.25, 0.9, footprint * f * finest);
    if (keep > 0.0 && near) {
      if (turned) {
        let w = gnoise(vec3f(radius * f, 3.7 * f32(k), 0.0)).x;
        slope += keep * amp * f * w * vec3f(h.local.xy / radius, 0.0);
      } else { slope += keep * amp * f * along * gnoise(h.local * along * f + f32(k) * 5.3).xyz; }
    }
    lost += (1.0 - keep * keep) * amp * amp * f * f * mean * 0.5;
    f *= 2.0; amp *= 0.5;
  }
  // Object rotation is ignored for noise direction, which only matters for turned parts.
  slope -= n0 * dot(slope, n0);
  s.n = normalize(n0 - slope);
  let a2 = pow(s.rough, 4.0) + min(lost, 0.12);
  s.rough = clamp(sqrt(sqrt(a2)), 0.02, 1.0);
  return s;
}

/// Light reflected by one glossy lobe, sampled separately from the continuing path.
fn glint(p: vec3f, ng: vec3f, f: mat3x3f, v: vec3f, a: vec2f, f0: vec3f, u: vec2f) -> vec3f {
  let h = half_vector(v, a, u);
  let l = reflect(-v, h);
  if (l.z <= 0.0) { return vec3f(0.0); }
  let d = f * l;
  if (dot(d, ng) <= 0.0) { return vec3f(0.0); }
  let glow = look_at_lights(p, d, 1e9, GLOSSY_BIT);
  if (max(glow.value.x, max(glow.value.y, glow.value.z)) <= 1e-4) { return vec3f(0.0); }
  let lv = lambda(v, a);
  let shape = (1.0 + lv) / (1.0 + lv + lambda(l, a));
  let view = visibility(nudge(p, ng, d), d, glow.t * 0.9999);
  var seen = view.rgb;
  if (view.w == 0.0 && view.x > 0.0) {
    // A straight tinted ray through glass is plausible for broad lobes only. Weight it like a light sample.
    let q = vec3f(h.xy / a, h.z); let k = dot(q, q);
    let lobe = 1.0 / (PI * a.x * a.y * k * k * (1.0 + lv) * 4.0 * v.z);
    let ratio = lobe / max(glow.density / f32(g.lights), 1e-9);
    seen /= 1.0 + ratio;
  }
  return schlick(f0, dot(v, h)) * shape * glow.value * seen;
}

fn picture(m: Material, h: Hit) -> vec3f {
  let last = m.layers - 1.0; let f = clamp(m.focus, 0.0, last); let i = floor(f);
  let uv = vec2f(h.uv.x, h.uv.y);
  let a = textureSampleLevel(pictures, smooth_sampler, uv, i32(m.layer + i), 0.0).rgb;
  let b = textureSampleLevel(pictures, smooth_sampler, uv, i32(m.layer + min(i + 1.0, last)), 0.0).rgb;
  return mix(a, b, f - i) * m.gain;
}

fn cap(c: vec3f, limit: f32) -> vec3f {
  let m = max(c.x, max(c.y, c.z));
  return select(c, c * limit / m, m > limit && limit > 0.0);
}

// ------------------------------------------------------------ paths
struct Path { color: vec3f, albedo: vec3f, normal: vec3f };

fn follow(o0: vec3f, d0: vec3f, spread: f32) -> Path {
  var o = o0; var d = d0; var through = vec3f(1.0); var out: Path;
  var travelled = 0.0; var bounce = 0u; var glass = 0u; var dim = 8u;
  var sees = 0u;              // which lights the next segment may hit directly
  var guided = false;         // denoiser guides are recorded once
  var tinted = vec3f(1.0); var soft = false; var hush = false;
  for (var step = 0u; step < 40u; step++) {
    let h = intersect(o, d, 1e6);
    let tmax = select(1e6, h.t, h.ok);
    if (g.beams != 0u && !soft && !hush) {
      let b = beams(o, d, tmax);
      out.color += through * b;
      if (!guided) { out.albedo += b / (1.0 + b); }
    }
    if (sees != 0u) {
      let glow = look_at_lights(o, d, tmax, sees);
      out.color += cap(through * glow.value, g.clamp_indirect);
      if (glow.t < tmax) { break; }  // lights are opaque to the rays that can see them
    }
    if (!h.ok) {
      let e = environment(d);
      out.color += through * e;
      if (!guided) { out.albedo += tinted * saturate(e * 4.0); }
      break;
    }
    travelled += h.t;
    let m = materials[objects[h.object].material];
    let ng = select(-h.ng, h.ng, h.front);
    var n = select(-h.n, h.n, h.front);
    let kind = u32(m.kind);
    dim += 12u;

    if (kind == 1u) {
      glass++;
      if (glass > g.max_glass) { break; }
      if (dot(n, d) > -1e-3) { n = normalize(n - d * (dot(n, d) + 1e-3)); }
      var mn = n;
      let u = rnd(dim); let v = rnd(dim + 1u);
      let rough = m.roughness * m.roughness;
      if (rough > 1e-3) { let f = basis(n); mn = f * half_vector(-d * f, vec2f(rough), v); }
      let c = saturate(-dot(d, mn));
      var ior = m.ior; var spectral = vec3f(1.0);
      if (m.dispersion > 0.0) {  // sample one of three wavelengths, once per path
        let w = min(u32(rnd(3u).x * 3.0), 2u);
        ior += m.dispersion * vec3f(-0.5, 0.0, 0.62)[w];
        if (glass == 1u) { spectral = vec3f(0.0); spectral[w] = 3.0; }
      }
      let n0 = select(ior, 1.0, h.front); let n1 = select(1.0, ior, h.front);
      let r = reflectance(c, n0, n1, m.film, m.film_ior);
      if (!guided && glass == 1u) { out.normal = n; }
      let mirror = reflect(d, mn);
      // The bright sources are added analytically, so they never depend on a lucky choice.
      if (rough <= 1e-3 && !soft) {
        let glow = look_at_lights(h.p, mirror, 1e9, GLOSSY_BIT);
        if (max(glow.value.x, max(glow.value.y, glow.value.z)) > 1e-3) {
          let lit = through * r * glow.value;
          if (max(lit.x, max(lit.y, lit.z)) > 2e-3) {
            let seen = clear(nudge(h.p, ng, mirror), mirror, glow.t * 0.9999);
            out.color += cap(lit * seen, select(g.clamp_indirect, 0.0, glass == 1u && bounce == 0u));
          }
        }
      }
      let mean = (r.x + r.y + r.z) / 3.0;
      let p = select(clamp(mean, 0.08, 1.0), 1.0, mean > 0.999);
      if (u.x < p) {
        through *= r / p; d = mirror; hush = hush || m.quiet > 0.0;
        sees = select(0u, GLOSSY_BIT, rough > 1e-3 && !soft);
      } else {
        through *= (1.0 - r) / (1.0 - p) * sqrt(m.base) * spectral;
        tinted *= sqrt(m.base);
        d = refract(d, mn, n0 / n1);
        if (dot(d, d) < 0.5) { break; }
        d = normalize(d);
        sees = select(TRANSMIT_BIT, 0u, soft);
      }
      o = nudge(h.p, h.ng, d);
    } else {
      let footprint = travelled * spread;
      let look = detail(h, m, n, footprint, bounce == 0u);
      n = look.n;
      if (dot(n, d) > -0.02) { n = normalize(n - d * (dot(n, d) + 0.02)); }
      var emission = m.emission * m.strength;
      if (kind == 3u) { emission = picture(m, h); }
      out.color += through * emission;

      var f = basis(n);
      let r2 = look.rough * look.rough; var a = vec2f(r2);
      if (m.anisotropic > 0.0) {
        let t = h.tangent - n * dot(n, h.tangent);
        if (dot(t, t) > 1e-10) { let x = normalize(t); f = mat3x3f(x, cross(n, x), n); }
        let aspect = sqrt(1.0 - 0.9 * m.anisotropic);
        a = vec2f(r2 / aspect, r2 * aspect);
      }
      let v = -d * f;
      let k = (m.ior - 1.0) / (m.ior + 1.0);
      var f0 = mix(vec3f(min(k * k * m.specular * 2.0, 1.0)), look.base, m.metallic);
      if (m.film > 0.0) {
        f0 = mix(reflectance(v.z, 1.0, m.ior, m.film, m.film_ior), look.base, m.metallic * 0.5);
      }
      let fv = schlick(f0, v.z) * (1.0 - 0.5 * look.rough * pow(1.0 - v.z, 2.0));
      let under = look.base * (1.0 - m.metallic) * (1.0 - fv);
      let fc = m.coat * (0.04 + 0.96 * pow(1.0 - v.z, 5.0));
      let base_weight = through * (1.0 - fc);
      if (!guided) {
        let e = emission / (1.0 + emission);
        out.albedo += tinted * saturate(look.base * (1.0 - m.metallic) + fv + e);
        if (glass == 0u) { out.normal = n; }
        guided = true;
      }
      // Direct light, lobe by lobe.
      var lit = vec3f(0.0);
      if (max(under.x, max(under.y, under.z)) * max(through.x, max(through.y, through.z)) > 2e-3) { lit += under * sample_lights(h.p, n, ng, dim); }
      let spread_a = select(a, max(a, vec2f(0.09)), soft);
      lit += glint(h.p, ng, f, v, spread_a, f0, rnd(dim + 7u));
      lit *= base_weight;
      let coat_a = vec2f(max(m.coat_roughness * m.coat_roughness, 1e-3));
      if (m.coat > 0.0) { lit += through * m.coat * glint(h.p, ng, f, v, coat_a, vec3f(0.04), rnd(dim + 8u)); }
      out.color += cap(lit, select(g.clamp_indirect, 0.0, bounce == 0u && glass == 0u));

      bounce++;
      if (bounce >= g.max_bounces) { break; }
      // Continue along one lobe.
      let ws = max(fv.x, max(fv.y, fv.z)) * (1.0 - fc); let wd = max(under.x, max(under.y, under.z)) * (1.0 - fc);
      let sum = fc + ws + wd;
      if (sum <= 1e-4) { break; }
      let u = rnd(dim + 9u); let s = rnd(dim + 10u); let pick = u.x * sum;
      if (pick < fc + ws) {
        let coat = pick < fc;
        let al = select(a, coat_a, coat);
        let hv = half_vector(v, al, s); let l = reflect(-v, hv);
        if (l.z <= 0.0) { break; }
        let lv = lambda(v, al); let shape = (1.0 + lv) / (1.0 + lv + lambda(l, al));
        d = f * l;
        if (coat) { through *= sum / fc * m.coat * schlick(vec3f(0.04), dot(v, hv)) * shape; }
        else { through *= (1.0 - fc) * sum / ws * schlick(f0, dot(v, hv)) * shape; }
        soft = soft || al.x > 0.1;
      } else {
        let q = disk(s); d = f * vec3f(q, sqrt(max(1.0 - s.x, 0.0)));
        through *= under * (1.0 - fc) * sum / wd;
        soft = true;
      }
      sees = 0u;  // lights were already added above
      if (dot(d, ng) <= 0.0) { break; }
      o = nudge(h.p, ng, d);
    }
    let strongest = max(through.x, max(through.y, through.z));
    if (strongest < 8e-3) { break; }
    if (glass + bounce > 1u && strongest < 0.4) {
      let keep = max(strongest * 2.5, 0.05);
      if (rnd(dim + 11u).x > keep) { break; }
      through /= keep;
    }
  }
  return out;
}

fn tent(u: f32) -> f32 {  // close to a Blackman-Harris reconstruction filter 1.5 px wide
  let t = 2.0 * u - 1.0;
  return sign(t) * (1.0 - sqrt(1.0 - abs(t))) * 0.82;
}

@compute @workgroup_size(8, 8)
fn main(@builtin(global_invocation_id) id: vec3u) {
  if (id.x >= g.width || id.y >= g.height) { return; }
  let index = id.y * g.width + id.x;
  pixel_key = hash(index ^ hash(g.seed));
  let j = rnd(0u); let lens = disk(rnd(1u));
  let time = saturate(g.time + (rnd(2u).x - 0.5) / f32(g.samples));
  var c: array<vec4f, 5>;
  for (var i = 0; i < 5; i++) { c[i] = mix(g.cam[i], g.cam1[i], time); }
  let size = vec2f(f32(g.width), f32(g.height));
  let at = (vec2f(id.xy) + 0.5 + vec2f(tent(j.x), tent(j.y))) / size * 2.0 - 1.0;
  let x = at.x * c[0].w + c[4].x; let y = -at.y * c[1].w + c[4].y;
  let focus = c[2].w; let aperture = c[3].w * lens;
  let origin = c[0].xyz + c[1].xyz * aperture.x + c[2].xyz * aperture.y;
  let target_ = c[0].xyz + (c[3].xyz + c[1].xyz * x + c[2].xyz * y) * focus;
  let p = follow(origin, normalize(target_ - origin), 2.0 * c[0].w / size.x);
  let n = g.width * g.height; let w = 1.0 / f32(g.sample + 1u);
  var color = p.color;
  if (any(color != color)) { color = vec3f(0.0); }
  film[index] = vec4f(mix(film[index].rgb, max(color, vec3f(0.0)), w), 1.0);
  film[n + index] = vec4f(mix(film[n + index].rgb, saturate(p.albedo), w), 1.0);
  film[2u * n + index] = vec4f(mix(film[2u * n + index].rgb, p.normal, w), 1.0);
}
