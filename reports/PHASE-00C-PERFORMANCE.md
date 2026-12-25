# Phase 0C · Rendering performance and quality

25 December 2026 · Windows 11, Core Ultra 7 255H, 16 GB shared, Intel Graphics 32.0.101.9150, Blender 5.3.1 6dba84d904e6, FFmpeg 9.0.1. Local work on main. The source films and their reference jobs are unchanged.

**Decision.** Use Cycles oneAPI for optical delivery. On ten matched poses the original averaged 32.03 s, Balanced 6.15 s (5.21×) and Premium 13.07 s (2.45×). On this Intel laptop use **Balanced with GPU denoising and accurate prefiltering**, 5.84 s (5.48×). Budget about 87 minutes for 30 seconds at 30 fps. Reserve native resolution for hero glass and fine wires. A separate visibility experiment reached 4.96 s (6.46×). For mechanical previews, Three.js WebGL gave the best weighted tradeoff. Rust was fastest in the tested export path. Keep Blender for authoring, EEVEE checks and Cycles references.

[Local review page](../renders/phase00c/review/index.html) · [Mechanical comparison](../renders/phase00c/review/engines.png) · [Glass](../renders/phase00c/review/film-071.png) · [Wire detail](../renders/phase00c/review/film-113-crop.png) · [Motion and decoded frames](../renders/phase00c/review/motion-balanced.png). Generated media stays local and ignored.

## Controls and method

- [Opus source d72808c](../benchmarks/001-optical-assembly/opus/REPORT.md), job `da0c6c87fc717437`. 180 frames at 30 fps, 1080×1920, 48 fixed samples, seed 23, 0.4-frame shutter, animated depth of field, 22 total / 2 diffuse / 5 glossy / 22 transmission / 64 transparent bounces. Reflective and refractive caustics off, indirect clamp 6, glossy filter 0.3, exposure +0.2, scene-linear bloom. Five separate 1440×2560 stills used 128 samples.
- [Astra source 6c9f08d](../benchmarks/001-optical-assembly/astra/REPORT.md), film `86c47762ce3618c7`, plates `a43ad7f53d5cc1e5`. 150 frames at 30 fps, 720×1280, 18 fixed samples, seed 2419, shutter 0.29, animated focus, 18 / 2 / 5 / 16 / 20 bounces, indirect clamp 6, glossy filter 0.25, default caustics. Five 1080×1920 plates used 64 samples with blur off. Original film mean 3.84 s including a different lighting design. Its two historical panel repairs remain documented in the submission.
- Both controls use Cycles oneAPI GPU only, fixed seed, persistent data, light tree, CPU OpenImageDenoise high quality with accurate albedo and normal prefilter, AgX Medium High Contrast, display-sRGB RGB16 PNG. The worker already builds once per job and retains shaders, images and geometry. The benchmark uses these same builders in new directories. No changes to optics, lighting, exposure, transmission, authored motion or compositor in the quality presets.
- Time the same Opus frames **1, 23, 46, 71, 90, 113, 134, 151, 156, 172**. They cover the pupil, pullback, copper, exploded lenses, illuminated paths, focused sensor and heavy closing defocus. The sample overweights slow poses by 10% against the full control mean of 29.05 s. Separately compare all 12 consecutive frames 85–96 at 30 fps and all five Astra plates. No whole-film rerender. Serial jobs, warmed driver caches, fresh Blender per preset. Ready includes launch through setup. Frame times include evaluation through file write. Peak is Windows Blender process working set, excluding some device allocations.

| Film run | Size / samples | Ready / first s | Warm mean and range s, 9 poses | Ten-pose mean s | Peak MiB |
|---|---|---:|---:|---:|---:|
| Original production | 1080×1920 / 48 | 4.78 / 25.55 | 32.75 (17.09–56.96) | 32.03 | 4617 |
| Premium | 1080×1920 / 20 | 4.36 / 11.37 | 13.26 (6.50–23.23) | 13.07 | 4238 |
| Balanced | 900×1600 / 12 | 4.43 / 6.24 | 6.14 (3.23–10.26) | 6.15 | 3538 |
| Balanced, accurate GPU denoise | 900×1600 / 12 | 4.43 / 6.03 | 5.82 (2.94–10.03) | 5.84 | 3182 |
| Balanced, inactive tubes hidden | 900×1600 / 12 | 4.40 / 5.87 | 4.85 (2.29–7.36) | 4.96 | 3513 |
| Fast, development | 720×1280 / 8 | 4.31 / 4.08 | 2.94 (1.71–4.67) | 3.05 | 3103 |
| Previs, blur off | 270×480 / 2 | 4.29 / 2.18 | 0.35 (0.28–0.41) | 0.54 | 2539 |

The 21-frame Balanced and Premium jobs took 114.04 and 236.41 s including setup and extra motion frames. On the 12 moving frames alone, original / Premium / Balanced means were 22.86 / 9.11 / 4.31 s. The five Astra plates took 106.07 / 34.82 / 20.02 s wall with peaks of 4024 / 3780 / 3391 MiB. Premium missed the 10–12 s goal on the hard sample. Both cheaper targets were achievable on average.

## Where time went

The original Opus log records 5234.21 s wall, 4.78 s ready including 3.32 s worker setup, 5228.56 s inside frames and 0.87 s residual. Parent verification overlaps rendering. Frames 136–170 averaged 44.29 s and consumed 29.6% of render time. Frames 33–85 averaged 17.66 s. The original 5.9 s x264 encode is separate. Repeated process startup cannot explain the long film.

New debug traces in `renders/phase00c/{profile,diagnostic}.log` separate Cycles accounting from explicit PNG saving. The poses are adjacent and the settings differ. Do not subtract these columns to infer single-option savings.

| Stage, seconds | Original settings 71 first / 72 warm | Balanced 70 first / 71 warm |
|---|---:|---:|
| Python frame_set | .003 / .001 | .003 / .001 |
| GPU path tracing | 12.814 / 12.652 | 2.476 / 2.413 |
| CPU denoising | 4.551 / 4.220 | .470 / .450 |
| Display conversion, PNG compression and write together | .383 / .261 | .327 / .185 |
| Total incl. sync, bloom and other work | 19.594 / 17.558 | 5.090 / 3.266 |

Balanced Python construction took 3.16 s. Cycles reported 61 objects, 44 meshes in the Blender file, 217,567 pre-evaluation polygons, 21 materials and eight generated images. Kernel test to load completion took about .72 s. Device update was .879 s then .0001 s. Scene synchronization took .014 then .009 s. The Embree GPU BVH pool handled 49 then 25 tasks. Its reported pool lifetime spans frames, so it cannot be counted as exclusive build time. Warm Cycles time including synchronization exceeded its render-only time by .147 s. Texture generation, packing, shader compilation, BVH and writes were not individually timed beyond these bounds. No external texture downloads. Mesh instancing, lower subdivision and disk-caching the procedural skyline would primarily target small or one-off costs here. Keep the cached HDR defocus levels and material reuse. The most expensive poses combine glossy layers, multi-surface refraction, transparent ray tubes, small gold highlights and defocus. There is no isolated cost measurement per material.

Windows Balanced plan, about 4.9 GiB available initially, once below 1 GiB under load. Compute-engine counter samples on Blender reached roughly saturation (97–103% reported), then fell to 16% as CPU activity increased. This is a spot check. No reliable thermal or bandwidth attribution. One worker only. Restarting Blender cannot guarantee a cold driver cache.

### Controlled changes

- At 540×960, eight samples, frames 70 first / 71 / 151 took 3.71 / 2.15 / 3.32 s on oneAPI, 5.26 / 4.72 / 10.30 on CPU, 7.15 / 4.15 / 7.94 on combined oneAPI plus CPU, 24.16 / .96 / 1.45 on EEVEE with ray tracing. Retain CPU for fallback. No path guiding on the GPU per the [Blender sampling manual](https://docs.blender.org/manual/en/5.3/render/cycles/render_settings/sampling.html).
- At 810×1440 with accurate CPU denoising, 12 fixed samples took 7.56 / 13.21 s on 71 / 151. Adaptive .10, min 4, max 20 took 9.33 / 16.78 s. At HD, .08, min 4, max 16 took 15.35 / 27.64 s. These combinations lost on time. Different caps confound the threshold effect. Adaptive remains opt-in.
- Single-factor screen, same frame 71 and 12 samples. Baseline 7.52 s, repeated 5.23 s. No denoise 3.26, FAST prefilter 3.42, RGB only 3.28, no compositor 5.99, no motion blur 6.97, no depth of field 7.88, no light tree 6.60, glossy 2 instead of 5 took 7.39, diffuse 1 instead of 2 took 8.22, persistence off 5.59. Drift is larger than several differences. Keep normals, albedo, authored bounce limits, key light sampling, bloom and blur. Avoid removing reflected off-camera geometry. GPU compositor 7.19 / 7.29 versus CPU 7.19 s at 810 with the inactive rays hidden. No clear advantage.
- [Visibility experiment](../benchmarks/phase00c/scene.py). On frame 151 at Balanced, hiding fully inactive additive tubes took 6.54 / 6.32 s versus 9.03 / 9.08 s. At 810 the traced portion alone fell from 6.80 to 4.50 s. At 30 fps keep tubes present from 52 through 120, ahead of emission through after fade. Inspect 50–53, 119–122 and 150–152. No obvious switch or black glass. Frame 151 changed by 1.23 RGB levels on average with local differences up to 50. The separate project remains experimental because transparent crossings affect stochastic paths. Never cull active beams, reflected lights or shadows globally.
- Intel GPU OpenImageDenoise was confirmed in `devices.log`. With identical hidden-tube geometry and accurate prefilter, denoising at 810 took 2.38 s on CPU, 2.19 s on first GPU use and .226 s on repeat. The whole warm frame fell from 7.19 to 5.02 s. With all geometry back, Balanced plus accurate GPU denoising took 108.37 s for 21 frames, including 4.08 s/frame over 85–96. Its 5% wall advantage over the FAST CPU preset is small enough to vary. The better reproduction of fine wires is the more compelling reason to use it. Keep this hardware-specific override opt-in. Do not multiply the GPU and visibility gains.

## Image checks and delivery

All means below use matching frames at 1080×1920. Reduced plates use FFmpeg Spline36. PSNR uses RGB8, SSIM uses non-overlapping 8×8 display luma blocks, MAE is mean absolute RGB error in 8-bit levels. The comparison is against a finite-sample denoised image. These scores measure resemblance, including reference noise.

| Trial | Film SSIM / PSNR dB / MAE | Astra plates SSIM / PSNR dB / MAE |
|---|---|---|
| Premium | .9735 / 36.01 / 1.79 | .9773 / 35.72 / 1.65 |
| Balanced with accurate GPU denoise | .9697 / 34.88 / 2.18 | untested |
| Balanced | .9628 / 33.91 / 2.47 | .9624 / 33.44 / 2.40 |
| Fast | .9484 / 31.75 / 3.21 | untested |

- At phone scale the stack stays clear, the sensor skyline resolves and warm/cool paths remain distinct. Glass rims and turning marks soften, especially on Fast. In the moving 85–96 sample, small wire loops merge with FAST prefiltering. The GPU accurate version separates more loops. Some fine reflections still change and defocused highlights look mottled at full size. Use original production or reference at 48 samples, or the 64-sample plate settings, for uncompromised hero work. The [difference view](../renders/phase00c/review/film-090-difference.png) multiplies absolute error by eight.
- For Premium and Balanced, consecutive-frame mean absolute change relative to the same reference transitions ranged from .994–1.000 and .985–.998. No severe flash seen. Mean signed luma bias over the ten poses stayed below one level in magnitude. Encoded vs scaled source MAE was 1.11 / 1.06 for Premium / Balanced and 1.06 for the GPU version. Checked adjacent images, decoded clips, sheets, native samples and crops. No sustained playback, physical phone, full-length thermal or upload validation. Local sparkle can escape global metrics.
- Holding 12 samples and FAST prefilter fixed, frame 71 / 113 took 2.18 / 4.39 s at 720×1280, 2.75 / 5.38 at 810×1440, 3.30 / 6.88 at 900×1600 and 4.67 / 9.88 at 1080×1920. In [magnified filter comparisons](../renders/phase00c/review/filters-113.png) the resolution change mattered more than the kernel. At 900, bicubic, Spline36 and Lanczos scored 33.12, 33.10 and 33.09 dB. Spline36 gives clean edges with little ringing. None restores lost wire texture.
- Keep the 3D plate lossless and scale before graphics. Verified independent static and numbered animated RGBA overlays. Twelve HD H.264 frames took .676 s from Balanced, .650 with a separate title and .656 from Premium, excluding validation. Captions, measurement graphics and narration can change outside Blender. Studio exports remain silent. Only reuse a static plate with locked viewpoint, light, focus, shadow and reflection relationships. Bake fixed indirect light or use probes on static sets where visually checked. Holdouts and shadow catchers require separate interaction passes. For compositing physical light use linear EXR before the look. The moving optical camera, contact shadows, reflected lights and refracted tubes rule out a flat background or screen-space beam substitution here. Resume verified frame ranges for local fixes.

## Alternative renderer evaluation

Study 000 hero, frames 33–44 inclusive (0.5 s at 24 fps), both 540×960 and 1080×1920. Blender evaluated bevels, the Boolean slot and text. The exported glTF has 151 visible objects, 61,408 triangles, split normals, metallic/roughness values, color and emission. Custom extras store all 72 camera matrices, carriage positions, 41 meter levels and four rectangular softboxes. Three.js and Rust read the same geometry and sampled parameters. EEVEE uses the original source evaluated at the same times, 16 samples, motion blur off. The old Cycles preview with blur is a visual guide. Export and compilation are one-time development costs outside the timing table.

| Renderer and API | 540 ready / first / warm ms | HD ready / first / warm ms | HD 12 frames wall s | 540 / HD peak MiB |
|---|---:|---:|---:|---:|
| Blender EEVEE | 1918 / 1130 / 783 | 1934 / 2740 / 2273 | 30.05 | 2743 / 2379 |
| Three.js WebGL 2, Intel ANGLE D3D11 | 614 / 247 / 32.5 | 673 / 280 / 77.3 | 2.31 | 824 / 977 |
| Three.js WebGPU, Intel Xe LPG | 664 / 341 / 30.1 | 677 / 341 / 75.2 | 2.38 | 900 / 1108 |
| Rust wgpu, Intel Vulkan | 315 / 45 / 26.5 | 175 / 76 / 56.1 | 2.26 | 342 / 338 |

Each warm mean covers 11 subsequent frames through PNG output. Native HD render and synchronous readback alone averaged 41.6 ms. Browser canvas draw, trim and PNG serialization took 45.6 / 44.1 ms before Playwright transfer and writing. The wall times include startup and shutdown. Blender includes host validation, the others validate after timing. The native and browser timings exclude compiler and glTF generation. Native and browser use 8-bit RGBA PNG and sampled process-tree RSS every ~20 ms, which can double-count shared pages and miss peaks. Blender uses RGB16 and OS peak working set. Treat the figures as throughput for these implementations. No claim of equal rendering work or general engine speed. Checked [WebGPU backend selection](https://threejs.org/manual/pages/webgpurenderer) and rejected automatic WebGL fallback.

The Three.js ports use the same PBR factors, LTC area lights, ambient fill, two soft contact masks, AgX with display contrast and saturation trim. Added masks after the first grip floated. Rust uses four-sample MSAA, a custom GGX shader with 24 integration points per emitter, analytic contact and a filmic curve. The ports omit authored procedural grain, dynamic shadow maps, full AgX matching, bloom and lens blur. Three.js looks cleaner but flatter around the edges. WebGPU showed more stair steps on the index stripe. Rust shows a warmer yellow meter and dotted grip highlights. EEVEE preserves the grain but it crawls at low sample counts. [HD detail](../renders/phase00c/review/hd-detail.png) and [four-way clip](../renders/phase00c/review/mechanical.mp4).

### Weighted decision for the mechanical workload

Scores out of 10 are engineering judgments. Speed favors measured warm HD output, memory favors smaller observed working sets. Flexibility and development reflect the effort to change a shot, materials and lighting. AI programmability reflects the amount of custom integration code and available inspection hooks. Stability reflects completed short runs, recovery support and observed artifacts. No longitudinal reliability trial.

| Candidate | Fidelity 35% | Speed 25% | Flexibility 15% | Development 10% | Memory 5% | AI 5% | Stability 5% | Weighted |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Three.js WebGL | 7.5 | 9 | 8 | 8.5 | 8 | 9 | 8 | 8.18 |
| Three.js WebGPU | 7 | 9 | 8.5 | 7 | 7.5 | 8 | 7 | 7.80 |
| Rust wgpu | 6.5 | 10 | 9 | 4 | 9 | 6 | 7 | 7.63 |
| EEVEE | 8 | 4 | 9 | 9 | 5 | 9 | 8 | 7.15 |

Use Three.js WebGL for quick mechanical, opaque exploded views, diagrams and animation blocking. WebGPU is promising for compute-heavy effects. Choose native only where readback, custom shading or process memory justify the extra shader, loader and tooling work. These prototypes lack production resume, arbitrary glTF support and optical validation. Keep EEVEE for existing Blender sets, opaque product animation, industrial environments and simulation previews when preserving the authored shaders matters. Check light probes, baked lighting, contact occlusion and temporal shadows per set. No separate probe bake was benchmarked. Keep Cycles for complex transparency, hero metals, reflected offscreen objects and physically coupled simulations. [EEVEE's single-depth screen tracing and refraction limitations](https://docs.blender.org/manual/en/latest/render/eevee/limitations/limitations.html) matter here. Even with raytrace refraction enabled, the [optical test](../renders/phase00c/review/eevee-glass.png) lost the beams, darkened lenses and changed internal reflections. The mechanical rankings do not transfer to optical delivery.

## Planning estimates in minutes

One process at 30 fps. Ready + first + (frame count − 1) × mean of the other nine poses, except the control uses all 179 warm frames. Excludes encode, retries and thermal drift. Conservative for this film because the matched poses skew expensive. The six-second reference wall time was measured. The other durations are projections.

| Optical configuration | 6 s | 15 s | 30 s | 60 s |
|---|---:|---:|---:|---:|
| Production / reference | 87.2 | 218.0 | 436.0 | 872.0 |
| Premium | 39.8 | 99.5 | 198.9 | 397.7 |
| Balanced | 18.5 | 46.1 | 92.2 | 184.3 |
| Balanced, GPU accurate | 17.6 | 43.8 | 87.4 | 174.8 |
| Balanced, visibility experiment | 14.7 | 36.5 | 72.9 | 145.7 |
| Fast | 8.9 | 22.2 | 44.2 | 88.4 |
| Previs | 1.2 | 2.8 | 5.4 | 10.8 |

At 24 fps the same 30 seconds needs 720 frames instead of 900, roughly 70 minutes with GPU accurate if per-frame cost holds. Re-evaluate keyframes and motion blur at the new FPS. Prefer 30 fps for rapid moves and fine specular detail. Use native 24 fps for slower shots after checking cadence. No interpolation. A separate Fast 24 fps probe of frames 25, 73 and 121 took 3.93, 2.22 and 4.27 s. Three points cannot establish a cadence advantage beyond count.

## Run and reproduce

PowerShell at the repository root. For a daily shot substitute the actual project ID and range. The GPU sample already exists here. These commands only target its 12-frame motion section.

```powershell
$opts = '001-opus --profile balanced --device oneapi --gpu-denoise --prefilter accurate --output renders/phase00c/gpu'.Split(' ')
python studio.py estimate @opts --probe 0
python studio.py render @opts --frames 85-96 --resume
python studio.py inspect @opts --frames 85-96 --hd --video renders/phase00c/review/gpu.mp4
python studio.py export @opts --frames 85-96 --hd spline36 --delivery
python studio.py export @opts --frames 85-96 --hd spline36 --delivery --overlay renders/phase00c/annotation.png
```

With no matching history, omit `--probe 0` to measure up to three midpoints. `--probe 5` explicitly adds up to five reusable frames. Forecast verifies the selected PNGs and stamps, assigns each missing frame the nearest measured time and adds median overhead from matching jobs. It prints local completion time and fast/slow scenarios. First-use penalties can be overrepresented. Previously unseen hard poses can exceed the bounds. A real CPU-prefilter Balanced history check saw 21/180 verified and estimated 15:24 remaining (519–1636 s). The next render must use `--resume`. For per-shot settings, use separate ranges and exports and retain every render flag. Changing prefilter, device, sample cap, threshold, adapter or source changes the frame key.

Reproduction below assumes the original lossless jobs are present. The gallery reads their retained keys and the Phase 0A preview `8b13a3a5005f13ba`. The experimental scripts require the studio dependencies plus NumPy 2.5.2 and psutil 7.2.2, Node 24, Chrome, Rust 1.99.1 with a Windows linker and the two lockfiles. Browser tests use a fresh headless context with locally fulfilled requests. Rust's first release build took 47 s. No outside render service. Keep jobs serial. Repeating the probes refreshes only experimental outputs.

```powershell
python studio.py doctor
$lab = 'renders/phase00c'
$b = 'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe'
New-Item -ItemType Directory -Force $lab | Out-Null
foreach ($mode in 'profile','diagnostic','paths') {
  $log = if ($mode -eq 'paths') {'devices'} else {$mode}
  & $b -b --factory-startup --debug-cycles --log 'cycles*' --log-level trace --python-exit-code 7 -P tools/phase00c/probe.py -- $mode --cycles-print-stats *> "$lab/$log.log"
}
foreach ($mode in 'screen','ablate','oneapi','cpu','hybrid','eevee','resolution') {
  & $b -b --factory-startup --python-exit-code 7 -P tools/phase00c/probe.py -- $mode *> "$lab/$mode.log"
}
python tools/phase00c/trials.py previs fast balanced premium plates-balanced plates-premium gated gpu
python studio.py estimate 001-opus --profile fast --device oneapi --fps 24 --output renders/phase00c/fps24 --probe 3
python tools/phase00c/clips.py
& $b -b --factory-startup --python-exit-code 7 -P tools/phase00c/exchange.py
npm ci --prefix tools/phase00c --ignore-scripts --no-audit --no-fund
cargo build --release --locked --manifest-path tools/phase00c/native/Cargo.toml -j 4
python studio.py render 000 --output renders/phase00c --engine eevee --samples 16 --no-blur --frames 33-44 --resume
python studio.py render 000 --output renders/phase00c/fader/hd --engine eevee --samples 16 --no-blur --frames 33-44 --size 1080x1920 --resume
python tools/phase00c/compare.py
python tools/phase00c/compare.py --hd
python tools/phase00c/review.py alternatives sequence quality filters gates mechanical gpu gallery
$env:PARALLAX_INTEGRATION='1'
python -m unittest discover -s tests -v
```

**Evidence.** Look in `renders/phase00c/` for raw probe logs, `renders/` for stamped trials, `gpu/renders/` for the recommended variant, `fader/` and `fader/hd/` for glTF, images and engine results. `review/` holds the gallery, PNG sheets, metrics and [GPU sample](../renders/phase00c/review/gpu.mp4). [Premium](../renders/phase00c/exports/001-opus/premium-film-959231baf25c9fe1-000085-000096-libx264-delivery.mp4), [Balanced](../renders/phase00c/exports/001-opus/balanced-film-cc3b9ede69d10300-000085-000096-libx264-delivery-hd-spline36.mp4) and [annotated](../renders/phase00c/exports/001-opus/balanced-film-cc3b9ede69d10300-000085-000096-libx264-delivery-overlay-24e7096abee5-hd-spline36.mp4) clips are under `exports/001-opus/` inside the lab. Generated files stay out of Git.

Logged studio job walls totaled 716 s. Additional standalone probe frame timers totaled 509 s, including the interrupted trial's completed frames. This is about 20.4 minutes before standalone startup, canceled work, integration tests and browser/native checks, within the approximate 30-minute rendering allowance. Total engineering time was longer. No long production job was launched. All 20 tests passed with integration enabled. The deliberate worker error and missing CUDA/HIP warnings are expected. Original job keys were verified unchanged. Implementation commits are `f97a85e` (profiles, estimates, export), `88b2e2f` (comparisons and isolation), `c4a1fb4` (GPU denoising). Stop at technical evaluation. Await a new assignment for any pipeline migration or full production.
