// Path tracer for Prism. Hardware ray queries, one sample per pixel per dispatch.
enable wgpu_ray_query;

struct Globals {
  cam: array<vec4f, 5>,     // origin+half width, right+half height, up+focus, forward+lens radius, shift
  cam1: array<vec4f, 5>,    // the same at shutter close
  width: u32, height: u32, sample: u32, samples: u32,
  seed: u32, lights: u32, beams: u32, max_glass: u32,
  max_bounces: u32, clamp_indirect: f32, time: f32, first_row: u32,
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
var<private> pixel_order: u32;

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
fn weave(v: u32) -> u32 {  // leaves a gap after each of the low 16 bits
  var x = v & 0xffffu;
  x = (x | (x << 8u)) & 0x00ff00ffu; x = (x | (x << 4u)) & 0x0f0f0f0fu;
  x = (x | (x << 2u)) & 0x33333333u; return (x | (x << 1u)) & 0x55555555u;
}
/// Owen-scrambled (0,2)-sequence point for one decision along the path. All pixels share one sequence in
/// Z order, so neighbours complement each other and the denoiser is left with less low-frequency mottling.
fn rnd(dim: u32) -> vec2f {
  let key = hash(hash(g.seed) + dim * 0x9e3779b9u);
  let index = reverseBits(owen(reverseBits(pixel_order + g.sample), key));
  var y = index;  // Sobol's second dimension, as a bitwise binomial transform
  y ^= (y >> 1u) & 0x55555555u; y ^= (y >> 2u) & 0x33333333u; y ^= (y >> 4u) & 0x0f0f0f0fu;
  y ^= (y >> 8u) & 0x00ff00ffu; y ^= y >> 16u;
  let sx = reverseBits(owen(index, hash(key ^ 0x51633e2du)));
  let sy = reverseBits(owen(y, hash(key ^ 0x68bc21ebu)));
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
fn corner(h: u32) -> vec3f {
  let v = hash(h);
  return vec3f(vec3u(v, v >> 10u, v >> 20u) & vec3u(1023u)) / 511.5 - 1.0;
}
/// Gradient noise value and analytic gradient, value near -0.7..0.7. Written out because arrays spill.
fn gnoise(p: vec3f) -> vec4f {
  let i = vec3i(floor(p)); let f = fract(p); let e = f - 1.0;
  let u = f * f * f * (f * (f * 6.0 - 15.0) + 10.0);
  let du = 30.0 * f * f * (f * (f - 2.0) + 1.0);
  let lo = vec3u(i) * vec3u(73856093u, 19349663u, 83492791u);
  let hi = vec3u(i + 1) * vec3u(73856093u, 19349663u, 83492791u);
  let g0 = corner(lo.x ^ lo.y ^ lo.z); let g1 = corner(hi.x ^ lo.y ^ lo.z);
  let g2 = corner(lo.x ^ hi.y ^ lo.z); let g3 = corner(hi.x ^ hi.y ^ lo.z);
  let g4 = corner(lo.x ^ lo.y ^ hi.z); let g5 = corner(hi.x ^ lo.y ^ hi.z);
  let g6 = corner(lo.x ^ hi.y ^ hi.z); let g7 = corner(hi.x ^ hi.y ^ hi.z);
  let near = vec4f(dot(g0, f), dot(g2, vec3f(f.x, e.y, f.z)), dot(g4, vec3f(f.x, f.y, e.z)), dot(g6, vec3f(f.x, e.y, e.z)));
  let far = vec4f(dot(g1, vec3f(e.x, f.y, f.z)), dot(g3, vec3f(e.x, e.y, f.z)), dot(g5, vec3f(e.x, f.y, e.z)), dot(g7, e));
  let along = mix(near, far, u.x); let rise = far - near;
  let y0 = mix(along.x, along.y, u.y); let y1 = mix(along.z, along.w, u.y);
  let slope = vec3f(mix(mix(rise.x, rise.y, u.y), mix(rise.z, rise.w, u.y), u.z), mix(along.y - along.x, along.w - along.z, u.z), y1 - y0);
  let gradient = mix(mix(mix(g0, g1, u.x), mix(g2, g3, u.x), u.y), mix(mix(g4, g5, u.x), mix(g6, g7, u.x), u.y), u.z);
  return vec4f(gradient + du * slope, mix(y0, y1, u.z));
}
/// The first gradient component of gnoise on the plane z = 0, where only four corners count.
fn ripple(x: f32, y: f32) -> f32 {
  let i = vec2i(floor(vec2f(x, y))); let f = fract(vec2f(x, y));
  let u = f * f * f * (f * (f * 6.0 - 15.0) + 10.0);
  let du = 30.0 * f.x * f.x * (f.x * (f.x - 2.0) + 1.0);
  let a = lattice(vec3i(i, 0)); let b = lattice(vec3i(i + vec2i(1, 0), 0));
  let c = lattice(vec3i(i + vec2i(0, 1), 0)); let d = lattice(vec3i(i + vec2i(1, 1), 0));
  let va = dot(a.xy, f); let vb = dot(b.xy, f - vec2f(1.0, 0.0));
  let vc = dot(c.xy, f - vec2f(0.0, 1.0)); let vd = dot(d.xy, f - 1.0);
  return mix(mix(a.x, b.x, u.x), mix(c.x, d.x, u.x), u.y) + du * mix(vb - va, vd - vc, u.y);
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

/// The glossy lobe of a surface, as light sampling needs it.
struct Gloss { frame: mat3x3f, v: vec3f, a: vec2f, f0: vec3f };

/// Every way light can reach a surface competes for one shadow ray, weighted by contribution.
struct Reservoir { total: f32, weight: f32, pick: f32, reach: f32, way: vec3f, value: vec3f, veiled: vec3f };

/// `veiled` is what counts when the light turns out to be seen through glass.
fn offer(r: ptr<function, Reservoir>, value: vec3f, veiled: vec3f, way: vec3f, reach: f32) {
  let w = max(value.x, max(value.y, value.z));
  if (w <= 0.0) { return; }
  (*r).total += w;
  if ((*r).pick * (*r).total < w) {
    (*r).pick = (*r).pick * (*r).total / w;
    (*r).value = value; (*r).veiled = veiled; (*r).weight = w; (*r).way = way; (*r).reach = reach;
  } else { (*r).pick = ((*r).pick * (*r).total - w) / max((*r).total - w, 1e-9); }
}

/// One point per light for the diffuse and glossy lobes. The glossy part shares its work with glint()
/// through multiple importance sampling.
fn sample_lights(r: ptr<function, Reservoir>, p: vec3f, n: vec3f, ng: vec3f, seedling: vec2f, under: vec3f, s: Gloss, gain: f32) {
  let lv = lambda(s.v, s.a);
  for (var i = 0u; i < g.lights; i++) {
    let bits = u32(lights[i].u.w);
    if ((bits & (DIFFUSE_BIT | GLOSSY_BIT)) == 0u) { continue; }
    let l = lights[i];
    // One well-spread point per surface, shifted along a golden sequence for each light.
    let u = fract(seedling + f32(i) * vec2f(0.7548777, 0.5698403));
    let uv = select(u * 2.0 - 1.0, disk(u), l.center.w > 0.5);
    let q = l.center.xyz + l.u.xyz * uv.x + l.v.xyz * uv.y - p;
    let d2 = dot(q, q); let d = q / sqrt(d2);
    let c = dot(n, d); let e = -dot(d, l.normal.xyz);
    if (c <= 0.0 || e <= 0.0 || dot(ng, d) <= 0.0) { continue; }
    let glow = emitted(l, uv) * e * l.v.w / d2;  // radiance over the density of this point
    var value = vec3f(0.0); var veiled = vec3f(0.0);
    if ((bits & DIFFUSE_BIT) != 0u) { value = under * glow * c / PI; veiled = value; }
    let to = d * s.frame;
    if ((bits & GLOSSY_BIT) != 0u && to.z > 0.0) {
      let h = normalize(s.v + to);
      let q3 = vec3f(h.xy / s.a, h.z); let k = dot(q3, q3);
      let peak = 1.0 / (PI * s.a.x * s.a.y * k * k * 4.0 * s.v.z);
      let ratio = peak / (1.0 + lv) * e * l.v.w / d2;  // lobe density over light density
      let part = schlick(s.f0, dot(s.v, h)) * peak / (1.0 + lv + lambda(to, s.a)) * glow * gain / (1.0 + ratio);
      value += part; veiled += part / (1.0 + ratio * f32(g.lights));
    }
    offer(r, value, veiled, d, sqrt(d2));
  }
}

/// Trace the shadow ray for the winner. `scale` is the weight the result will carry on screen.
fn settle(r: Reservoir, p: vec3f, ng: vec3f, scale: f32, u: f32) -> vec3f {
  if (r.weight <= 0.0) { return vec3f(0.0); }
  // Faint light rarely earns a shadow ray. The survivors make up for the rest.
  let odds = clamp(r.total * scale / 0.03, 0.1, 1.0);
  if (u > odds) { return vec3f(0.0); }
  let seen = visibility(nudge(p, ng, r.way), r.way, r.reach * 0.9999);
  return select(r.veiled, r.value, seen.w > 0.0) * (r.total / (r.weight * odds)) * seen.rgb;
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
    var f = m.vary_scale;
    for (var k = 0; k < 4 && footprint * f < 0.7; k++) { a += amp * gnoise(p).w; p = p * 2.0 + 7.1; amp *= 0.5; f *= 2.0; }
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
        let w = ripple(radius * f, 3.7 * f32(k));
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

/// Offers the light found by one glossy lobe, sampled separately from the continuing path.
fn glint(r: ptr<function, Reservoir>, p: vec3f, ng: vec3f, s: Gloss, gain: f32, u: vec2f, shared_: bool) {
  let h = half_vector(s.v, s.a, u);
  let l = reflect(-s.v, h);
  if (l.z <= 0.0) { return; }
  let d = s.frame * l;
  if (dot(d, ng) <= 0.0) { return; }
  let glow = look_at_lights(p, d, 1e9, GLOSSY_BIT);
  if (max(glow.value.x, max(glow.value.y, glow.value.z)) <= 1e-4) { return; }
  let lv = lambda(s.v, s.a);
  let shape = (1.0 + lv) / (1.0 + lv + lambda(l, s.a));
  let q = vec3f(h.xy / s.a, h.z); let k = dot(q, q);
  let lobe = 1.0 / (PI * s.a.x * s.a.y * k * k * (1.0 + lv) * 4.0 * s.v.z);
  let ratio = lobe / max(glow.density, 1e-9);
  var value = gain * schlick(s.f0, dot(s.v, h)) * shape * glow.value;
  if (shared_) { value *= ratio / (1.0 + ratio); }
  // A straight tinted ray through glass is plausible for broad lobes only. Weight it like a light sample.
  offer(r, value, value / (1.0 + ratio * f32(g.lights)), d, glow.t);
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
        let w = (g.sample + pixel_key) % 3u;  // every third sample, so colour stays balanced
        // Part of each sample stays neutral and the rest bends further to match, so colours separate by the
        // same distance with half the colour noise.
        ior += m.dispersion / 0.7 * vec3f(-0.5, 0.0, 0.62)[w];
        if (glass == 1u) { spectral = vec3f(0.3); spectral[w] = 2.4; }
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
          if (max(lit.x, max(lit.y, lit.z)) > 6e-3) {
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
      if (!guided) {
        let e = emission / (1.0 + emission);
        out.albedo += tinted * saturate(look.base * (1.0 - m.metallic) + fv + e);
        if (glass == 0u) { out.normal = n; }
        guided = true;
      }
      // Direct light from every lobe, resolved by a single shadow ray.
      let coat_a = vec2f(max(m.coat_roughness * m.coat_roughness, 1e-3));
      let strong = max(through.x, max(through.y, through.z));
      var lit = vec3f(0.0);
      if (strong > 2e-3) {
        let spin = rnd(dim); var r: Reservoir; r.pick = spin.x;
        let wide = select(a, max(a, vec2f(0.09)), soft);
        let broad = min(wide.x, wide.y) > 0.004;  // sharper lobes find the lights on their own
        glint(&r, h.p, ng, Gloss(f, v, wide, f0), 1.0 - fc, rnd(dim + 7u), broad);
        if (m.coat > 0.0) { glint(&r, h.p, ng, Gloss(f, v, coat_a, vec3f(0.04)), m.coat, rnd(dim + 8u), false); }
        if (broad || max(under.x, max(under.y, under.z)) > 0.0) {
          sample_lights(&r, h.p, n, ng, rnd(dim + 1u), under * (1.0 - fc), Gloss(f, v, wide, select(vec3f(0.0), f0, broad)), 1.0 - fc);
        }
        lit = through * settle(r, h.p, ng, strong, spin.y);
      }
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
fn main(@builtin(global_invocation_id) at_: vec3u) {
  let id = vec2u(at_.x, at_.y + g.first_row);  // a frame may arrive in several horizontal bands
  if (id.x >= g.width || id.y >= g.height) { return; }
  let index = id.y * g.width + id.x;
  pixel_key = hash(index ^ hash(g.seed));
  pixel_order = (weave(id.x) | (weave(id.y) << 1u)) * (2u << firstLeadingBit(max(g.samples, 2u) - 1u));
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
