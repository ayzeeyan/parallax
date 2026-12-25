// Isolated headless Chrome. All scene and module requests are fulfilled locally.
import { chromium } from 'playwright';
import { readFile, mkdir, writeFile } from 'node:fs/promises';
import { resolve, sep } from 'node:path';

const mode = process.argv[2];
if (!['webgl', 'webgpu'].includes(mode)) throw Error('Expected webgl or webgpu');
const base = resolve('renders/phase00c/fader');
const hd = process.argv.includes('--hd');
const output = hd ? resolve(base,'hd') : base;
const lib = resolve('tools/phase00c/node_modules/three');
await mkdir(resolve(output, mode), {recursive: true});
const start = performance.now();
const browser = await chromium.launch({channel: 'chrome', headless: true});
try {
  const page = await browser.newPage();
  page.on('console', msg => console.log(msg.text().slice(0, 400)));
  page.on('pageerror', console.error);
  const module = mode === 'webgpu' ? 'three.webgpu' : 'three.module';
  const html = '<script type="importmap">' + JSON.stringify({imports:{
    three: '/lib/build/' + module + '.js', 'three/webgpu':'/lib/build/three.webgpu.js',
    'three/tsl':'/lib/build/three.tsl.js', 'three/addons/':'/lib/examples/jsm/'
  }}) + '</script>';
  await page.route('**/*', async route => {
    const url = new URL(route.request().url());
    if (url.origin !== 'https://studio.test') return route.abort();
    if (url.pathname === '/') return route.fulfill({contentType:'text/html', body:html});
    const isLib = url.pathname.startsWith('/lib/');
    const file = resolve(isLib ? lib : base, url.pathname.slice(isLib ? 5 : 1));
    if (!(isLib ? file.startsWith(lib + sep) && file.endsWith('.js') :
        [resolve(base,'study.gltf'),resolve(base,'mesh.bin')].includes(file))) return route.abort();
    await route.fulfill({body:await readFile(file),contentType:isLib?'text/javascript':'application/octet-stream'});
  });
  await page.goto('https://studio.test');
  const device = await page.evaluate(async ({gpu,width,height}) => {
    const T = await import('three');
    const {GLTFLoader} = await import('three/addons/loaders/GLTFLoader.js');
    const gltf = await new GLTFLoader().loadAsync('/study.gltf');
    const rig = gltf.parser.json.extras;
    const scene = new T.Scene();
    scene.add(gltf.scene);
    const camera = new T.PerspectiveCamera();
    const options = {antialias:true, preserveDrawingBuffer:true};
    const renderer = gpu ? new T.WebGPURenderer(options) : new T.WebGLRenderer(options);
    let adapter;
    if (gpu) {
      const {RectAreaLightTexturesLib} = await import('three/addons/lights/RectAreaLightTexturesLib.js');
      T.RectAreaLightNode.setLTC(RectAreaLightTexturesLib.init());
      await renderer.init();
      if (!renderer.backend.isWebGPUBackend) throw Error('WebGPU fell back to WebGL');
      const info = renderer.backend.device.adapterInfo;
      adapter = [info.vendor,info.architecture,info.description,info.isFallbackAdapter];
    } else {
      const {RectAreaLightUniformsLib} = await import('three/addons/lights/RectAreaLightUniformsLib.js');
      RectAreaLightUniformsLib.init();
      const gl = renderer.getContext();
      const ext = gl.getExtension('WEBGL_debug_renderer_info');
      adapter = gl.getParameter(ext ? ext.UNMASKED_RENDERER_WEBGL : gl.RENDERER);
    }
    renderer.setSize(width,height);
    renderer.toneMapping = T.AgXToneMapping;
    // Add soft contact under the grip and chassis. No shadow map on LTC emitters.
    function contact(w,h,spread,y) {
      const c = document.createElement('canvas');
      c.width = c.height = 512;
      const ctx = c.getContext('2d');
      const image = ctx.createImageData(512,512);
      for (let j=0;j<512;j++) for (let i=0;i<512;i++) {
        const dx = Math.abs((i/512-.5)*(w+2*spread))-w/2;
        const dy = Math.abs((j/512-.5)*(h+2*spread))-h/2;
        const d = Math.hypot(Math.max(dx,0),Math.max(dy,0))/spread;
        image.data[4*(512*j+i)+3] = 222*Math.exp(-6*d*d);
      }
      ctx.putImageData(image,0,0);
      const mesh = new T.Mesh(new T.PlaneGeometry(w+2*spread,h+2*spread),
        new T.MeshBasicMaterial({map:new T.CanvasTexture(c),transparent:true,depthWrite:false,toneMapped:false}));
      mesh.rotation.x = -Math.PI/2;
      mesh.position.y = y;
      scene.add(mesh);
      return mesh;
    }
    const grip = contact(1.65,.84,.64,.009);
    contact(3.5,8.05,2.1,-.745);
    // Display trim to approximate the extra contrast of the studio AgX look.
    const canvas = document.createElement('canvas');
    canvas.width=width; canvas.height=height;
    const ctx=canvas.getContext('2d');
    ctx.filter='contrast(117%) saturate(137%) brightness(94%)';
    scene.add(new T.AmbientLight(new T.Color(.12,.15,.18), Math.PI));
    for (const l of rig.lights) {
      const lamp = new T.RectAreaLight(new T.Color(...l.color),
        l.watts / (Math.PI*l.size[0]*l.size[1]), ...l.size);
      lamp.position.fromArray(l.position);
      lamp.setRotationFromMatrix(new T.Matrix4().setFromMatrix3(new T.Matrix3().fromArray(l.rotation)));
      scene.add(lamp);
    }
    window.frame = async n => {
      const f = rig.frames[n-1];
      // Recover the rigid view from the rows of Blender's perspective VP matrix.
      const vp = new T.Matrix4().fromArray(f.vp);
      const row = i => new T.Vector3().setFromMatrixColumn(vp.clone().transpose(), i).normalize();
      camera.position.fromArray(f.camera);
      camera.setRotationFromMatrix(new T.Matrix4().makeBasis(row(0),row(1),row(3).negate()));
      camera.updateMatrixWorld();
      camera.projectionMatrix.multiplyMatrices(vp,camera.matrixWorld);
      if (gpu) camera.projectionMatrix.premultiply(new T.Matrix4().set(
        1,0,0,0, 0,1,0,0, 0,0,.5,.5, 0,0,0,1));
      camera.projectionMatrixInverse.copy(camera.projectionMatrix).invert();
      camera.coordinateSystem = renderer.coordinateSystem;
      grip.position.z=f.slide;
      gltf.scene.traverse(o => {
        if (!o.isMesh) return;
        if (o.userData.moving) o.position.z = f.slide;
        const m = o.material;
        m.emissiveIntensity = m.name.startsWith('Meter ') ? f.meter[+m.name.slice(6)] : m.userData.strength;
      });
      const t = performance.now();
      renderer.render(scene,camera);
      ctx.drawImage(renderer.domElement,0,0);
      const data = canvas.toDataURL('image/png');
      return {data, ms:performance.now()-t};
    };
    return adapter;
  }, {gpu:mode === 'webgpu',width:hd?1080:540,height:hd?1920:960});
  const result = {device, ready_ms:performance.now()-start, frames:[]};
  console.log(mode,device,result.ready_ms);
  for (let n=33;n<=44;n++) {
    const before = performance.now();
    const {data,ms} = await page.evaluate(n=>window.frame(n),n);
    await writeFile(resolve(output,mode,n+'.png'), Buffer.from(data.split(',')[1],'base64'));
    result.frames.push({n,canvas_ms:ms,total_ms:performance.now()-before});
  }
  result.wall_ms = performance.now()-start;
  console.log(result.frames);
  await writeFile(resolve(output,mode,'stats.json'), JSON.stringify(result,null,2));
} finally {
  await browser.close();
}
