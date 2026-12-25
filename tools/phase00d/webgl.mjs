// Evidence for the renderer decision. Reads a Prism bundle in Chrome with WebGL 2.
//   node tools/phase00d/webgl.mjs <bundle> <output> 1,46,90,113
// 1. The Phase 0C Three.js approach, unmodified in method: PBR factors, LTC area lights,
//    ambient fill, AgX and the same display trim. Glass uses Three's transmission material.
// 2. Closest-hit throughput of a shader BVH (three-mesh-bvh) on the same triangles.
import { createRequire } from 'node:module';
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import { resolve } from 'node:path';

const require = createRequire(resolve('tools/phase00c/package.json'));
const { chromium } = require('playwright');
const [bundle, output, list] = process.argv.slice(2);
const doc = JSON.parse(await readFile(resolve(bundle, 'scene.json'), 'utf8'));
await mkdir(output, { recursive: true });
const three = resolve('tools/phase00c/node_modules/three');
const bvh = resolve('tools/phase00d/node_modules/three-mesh-bvh');
const mount = { '/three/': three, '/bvh/': bvh, '/bundle/': resolve(bundle) };
const page_ = `<!doctype html><script type="importmap">{"imports":{"three":"/three/build/three.module.js",
"three/addons/":"/three/examples/jsm/","three-mesh-bvh":"/bvh/src/index.js"}}</script>`;

const browser = await chromium.launch({ channel: 'chrome', args: ['--use-angle=d3d11', '--ignore-gpu-blocklist'] });
try {
  const page = await browser.newPage();
  page.on('console', m => m.type() === 'error' && console.log('page:', m.text()));
  await page.route('http://studio.local/**', async route => {
    const path = new URL(route.request().url()).pathname;
    if (path === '/') return route.fulfill({ contentType: 'text/html', body: page_ });
    const [prefix, root] = Object.entries(mount).find(([p]) => path.startsWith(p)) ?? [];
    if (!root) return route.abort();
    const type = path.endsWith('.js') ? 'text/javascript' : 'application/octet-stream';
    try { return await route.fulfill({ contentType: type, body: await readFile(resolve(root, path.slice(prefix.length))) }); }
    catch { return route.fulfill({ status: 404 }); }
  });
  await page.goto('http://studio.local/');
  await page.evaluate(async doc => {
    const T = await import('three');
    const { RectAreaLightUniformsLib } = await import('three/addons/lights/RectAreaLightUniformsLib.js');
    const get = async n => (await fetch('/bundle/' + n)).arrayBuffer();
    const [pos, att, idx, frames] = await Promise.all(['positions', 'attributes', 'indices', 'frames'].map(n => get(n + '.bin')));
    const P = new Float32Array(pos), A = new Float32Array(att), I = new Uint32Array(idx), F = new Float32Array(frames);
    const stride = doc.frame_bytes / 4, count = doc.objects.length, M = 40, L = 20;
    const [W, H] = [1080, 1920];
    RectAreaLightUniformsLib.init();
    const renderer = new T.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
    renderer.setSize(W, H, false);
    renderer.toneMapping = T.AgXToneMapping;
    renderer.toneMappingExposure = 2 ** 0.2;
    const scene = new T.Scene();
    scene.background = new T.Color(0.008, 0.017, 0.0165);
    scene.add(new T.AmbientLight(new T.Color(0.12, 0.15, 0.18), Math.PI));
    const camera = new T.PerspectiveCamera(20, W / H, 1, 500);
    let texture = null;
    if (doc.images) {
      const [iw, ih] = doc.images;
      const half = new Uint16Array(await get('images.bin'));
      texture = Array.from({ length: doc.images[2] }, (_, i) => {
        const t = new T.DataTexture(half.subarray(i * iw * ih * 4, (i + 1) * iw * ih * 4), iw, ih, T.RGBAFormat, T.HalfFloatType);
        t.magFilter = t.minFilter = T.LinearFilter; t.needsUpdate = true;
        return t;
      });
    }
    const row = (f, m) => { const at = f * stride + 40 + 25 * count + m * M; return F.subarray(at, at + M); };
    const mats = doc.materials.map((name, m) => {
      const r = row(0, m), kind = r[22];
      const mat = new T.MeshPhysicalMaterial({ color: new T.Color(r[0], r[1], r[2]), metalness: r[3], roughness: r[4],
        clearcoat: r[7], clearcoatRoughness: r[8], anisotropy: r[11], side: T.DoubleSide });
      if (kind === 1) Object.assign(mat, { transmission: 1, ior: r[5], thickness: 1, side: T.FrontSide });
      if (kind === 2) return new T.MeshBasicMaterial({ transparent: true, blending: T.AdditiveBlending, depthWrite: false });
      return mat;
    });
    const meshes = doc.objects.map((o, i) => {
      const g = new T.BufferGeometry();
      const n = new Float32Array(o.vertices * 3), uv = new Float32Array(o.vertices * 2);
      for (let k = 0; k < o.vertices; k++) {
        const a = 8 * (o.first_vertex + k);
        n.set(A.subarray(a, a + 3), 3 * k); uv.set(A.subarray(a + 3, a + 5), 2 * k);
      }
      g.setAttribute('position', new T.BufferAttribute(P.slice(3 * o.first_vertex, 3 * (o.first_vertex + o.vertices)), 3));
      g.setAttribute('normal', new T.BufferAttribute(n, 3)); g.setAttribute('uv', new T.BufferAttribute(uv, 2));
      g.setIndex(new T.BufferAttribute(I.slice(o.first_index, o.first_index + o.indices), 1));
      const mesh = new T.Mesh(g, mats[o.material]);
      mesh.matrixAutoUpdate = false; mesh.visible = o.kind !== 2;
      scene.add(mesh);
      return mesh;
    });
    const lamps = doc.lights.map(() => { const l = new T.RectAreaLight(); l.matrixAutoUpdate = false; scene.add(l); return l; });
    const canvas = document.createElement('canvas'); canvas.width = W; canvas.height = H;
    const ctx = canvas.getContext('2d');
    ctx.filter = 'contrast(117%) saturate(137%) brightness(94%)';
    const v3 = (a, i) => new T.Vector3(a[i], a[i + 1], a[i + 2]);
    window.pose = f => {
      const c = F.subarray(f * stride, f * stride + 20);
      const m = new T.Matrix4().makeBasis(v3(c, 4), v3(c, 8), v3(c, 12).negate()).setPosition(v3(c, 0));
      m.decompose(camera.position, camera.quaternion, camera.scale); camera.updateMatrixWorld();
      camera.fov = 2 * Math.atan(c[7]) * 180 / Math.PI; camera.updateProjectionMatrix();
      meshes.forEach((mesh, i) => {
        const a = F.subarray(f * stride + 40 + 12 * i);
        mesh.matrix.set(a[0], a[1], a[2], a[3], a[4], a[5], a[6], a[7], a[8], a[9], a[10], a[11], 0, 0, 0, 1);
        mesh.matrixWorld.copy(mesh.matrix);
      });
      mats.forEach((mat, m) => {
        const r = row(f, m);
        if (r[22] !== 3) return;
        mat.emissive = new T.Color(1, 1, 1); mat.emissiveMap = texture[Math.round(r[24])]; mat.emissiveIntensity = r[26];
        mat.needsUpdate = true;
      });
      const base = f * stride + 40 + 25 * count + doc.materials.length * M;
      lamps.forEach((lamp, i) => {
        const a = F.subarray(base + L * i, base + L * i + L);
        const u = v3(a, 4), v = v3(a, 8), n = v3(a, 16);
        lamp.width = 2 * u.length(); lamp.height = 2 * v.length();
        const f2 = a[15] ? a[15] ** 2 * 4 / 9 : 1; // mean of the feathered emission
        lamp.color.setRGB(a[12], a[13], a[14]); lamp.intensity = f2;
        lamp.matrix.makeBasis(u.normalize(), v.normalize(), n.clone().negate()).setPosition(v3(a, 0));
        lamp.matrixWorld.copy(lamp.matrix);
      });
    };
    window.shoot = f => {
      const t = performance.now();
      window.pose(f); renderer.render(scene, camera); ctx.drawImage(renderer.domElement, 0, 0);
      const data = canvas.toDataURL('image/png');
      return { data, ms: performance.now() - t };
    };
    window.rays = async f => {
      const { MeshBVH, MeshBVHUniformStruct, BVHShaderGLSL, SAH } = await import('three-mesh-bvh');
      window.pose(f);
      const points = [], order = []; let base = 0;
      meshes.forEach((mesh, i) => {
        if (doc.objects[i].kind === 2) return;
        const p = mesh.geometry.attributes.position.clone().applyMatrix4(mesh.matrixWorld);
        points.push(p.array); for (const k of mesh.geometry.index.array) order.push(k + base);
        base += p.count;
      });
      const flat = new Float32Array(base * 3); let at = 0; for (const p of points) { flat.set(p, at); at += p.length; }
      const g = new T.BufferGeometry(); g.setAttribute('position', new T.BufferAttribute(flat, 3)); g.setIndex(order);
      const built = performance.now(); const tree = new MeshBVH(g, { strategy: SAH }); const build = performance.now() - built;
      const u = { bvh: { value: new MeshBVHUniformStruct() }, cam: { value: camera.matrixWorld }, inv: { value: camera.projectionMatrixInverse },
        depth: { value: 1 }, seed: { value: 0 } };
      u.bvh.value.updateFrom(tree);
      const material = new T.RawShaderMaterial({ glslVersion: T.GLSL3, uniforms: u, depthTest: false,
        vertexShader: 'in vec3 position; void main(){ gl_Position = vec4(position.xy, 0., 1.); }',
        fragmentShader: `precision highp float; precision highp int; precision highp isampler2D; precision highp usampler2D;
          ${BVHShaderGLSL.common_functions}${BVHShaderGLSL.bvh_struct_definitions}${BVHShaderGLSL.bvh_ray_functions}
          uniform BVH bvh; uniform mat4 cam, inv; uniform int depth; uniform float seed; out vec4 color; uint s;
          float r(){ s = (s ^ (s >> 16u)) * 0x7feb352du; s = (s ^ (s >> 15u)) * 0x846ca68bu; s ^= s >> 16u; return float(s >> 8u) / 16777216.; }
          void main(){ s = uint(gl_FragCoord.x) + 1080u * uint(gl_FragCoord.y) + uint(seed) * 9781u;
            vec4 q = inv * vec4(gl_FragCoord.xy / vec2(1080., 1920.) * 2. - 1., 0., 1.);
            vec3 o = cam[3].xyz, d = normalize(mat3(cam) * (q.xyz / q.w)); float hits = 0.;
            for (int i = 0; i < depth; i++) { uvec4 f; vec3 n, b; float side, t;
              if (!bvhIntersectFirstHit(bvh, o, d, f, n, b, side, t)) break;
              hits += 1.; o += d * t + n * 5e-4; float z = 2. * r() - 1., a = 6.2831853 * r();
              d = normalize(n + vec3(sqrt(1. - z * z) * vec2(cos(a), sin(a)), z)); }
            color = vec4(hits / float(depth), 0., 0., 1.); }` });
      const target = new T.WebGLRenderTarget(W, H, { type: T.FloatType });
      const quad = new T.Mesh(new T.PlaneGeometry(2, 2), material); quad.frustumCulled = false;
      const stage = new T.Scene(); stage.add(quad);
      const buffer = new Float32Array(4 * W * H), out = { build_ms: build };
      for (const depth of [1, 4]) {
        u.depth.value = depth; const times = [];
        for (let k = 0; k < 4; k++) {
          u.seed.value = k; const t = performance.now();
          renderer.setRenderTarget(target); renderer.render(stage, camera);
          renderer.readRenderTargetPixels(target, 0, 0, W, H, buffer); times.push(performance.now() - t);
        }
        let hits = 0; for (let i = 0; i < buffer.length; i += 4) hits += buffer[i] * depth;
        out['depth' + depth] = { ms: Math.min(...times), hits };
      }
      renderer.setRenderTarget(null);
      return out;
    };
  }, doc);
  const numbers = list.split(',').map(Number), result = { frames: [] };
  await page.evaluate(f => { window.shoot(f); }, numbers[0] - 1);
  for (const n of numbers) {
    const { data, ms } = await page.evaluate(f => window.shoot(f), n - 1);
    await writeFile(resolve(output, String(n).padStart(6, '0') + '.png'), Buffer.from(data.split(',')[1], 'base64'));
    result.frames.push({ n, ms });
  }
  result.rays = await page.evaluate(f => window.rays(f), 45);
  await writeFile(resolve(output, 'webgl.json'), JSON.stringify(result, null, 2));
  console.log(JSON.stringify(result));
} finally {
  await browser.close();
}
