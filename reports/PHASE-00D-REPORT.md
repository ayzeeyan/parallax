# Phase 0D · Fast cinematic rendering

25 December 2026 · Windows 11, Core Ultra 7 255H, 16 GB shared, Intel Graphics 32.0.101.9150, Blender 5.3.1. Local work on main.

**Result.** A new renderer, Prism, replaces Cycles for everyday finished frames. On the frozen optical film it averages 1.25 s per 1080×1920 frame against 29.05 s in Cycles, and looks close to the same. A 30-second video takes about 12 minutes on the `swift` profile and about 21 on `cinema`. The under-5-minute ideal was not reached.

## See it

| What | Where |
|---|---|
| Showcase, 14 s, 1080×1920, silent | `exports/optical/cinema-film-af600d7d8be70f14-libx264-delivery.mp4` |
| Same film on the faster profile | `exports/optical/swift-film-5f1848ecf6f99b85-libx264-delivery-hd-spline36.mp4` |
| Six full-size stills, 24 samples | `exports/optical/stills/` |
| Three.js, Prism and Cycles, matched frames | `exports/optical/comparison.png` |
| 1:1 crops and phone-size versions | `exports/optical/detail.png`, `exports/optical/mobile.png` |
| Frozen film re-rendered in Prism | `exports/optical-match/cinema-match-f1c4418485713b95-libx264-delivery.mp4` |
| Original Cycles frames, untouched | `renders/001-opus/production/film/da0c6c87fc717437/` |

These files are local and ignored by Git.

The showcase is one continuous take. City lights sit in the lens, the module opens, traced light falls through the glass, and the city lands upside down on the sensor. The camera turns half way round to stand it upright, then the module closes on the opening pose.

## Why not WebGL

The Phase 0C Three.js method was run on the same scene and poses. It takes about 0.06 s per frame, but its glass cannot show other glass, dark interiors are lit by a flat ambient term, and it has no depth of field or motion blur. Those are the qualities this subject depends on, and they need ray tracing.

WebGL has no ray tracing API. A shader BVH on the same triangles ran one bounce per pixel in 27 ms and up to four in 64 ms, with minimal shading and readback included. That is usable speed. The obstacles are the 396 ms rebuild when the merged geometry moves, and the need to write the same path tracer with fewer facilities. The Intel GPU exposes hardware ray queries through Vulkan, which rebuild object positions for every sample. No matched speed test of hardware against shader rays was made.

## How it works

1. `studio/prism_export.py` runs the ordinary Blender builder once and writes geometry, motion, materials, lights and cameras. This takes 3–13 s and is reused until the scene changes.
2. `studio/prism/`, a Rust and wgpu program, path traces each frame with real refraction, dispersion, thin-film colour, area-light shadows, depth of field and motion blur.
3. OpenImageDenoise, from the Blender installation, cleans the frame on the GPU. Bloom, Blender's own AgX transform, light grain and a 16-bit PNG follow.

Existing frame stamps, resume, validation, inspection and FFmpeg export are unchanged. All 180 original Cycles frames still validate under their original key.

**Baked or simplified.** The world light is a 1024×512 map. The view transform is a 64³ table. The picture on the sensor is a precomputed focus stack of a procedurally drawn city, as in the original film. Light paths are glowing tubes from a separate optical trace, not light simulated by the renderer. No Cycles imagery is used.

## Measured speed

| Full run | Frames | Mean s | Slowest s | Wall s | Peak MiB |
|---|---:|---:|---:|---:|---:|
| Original film, Cycles 48 samples | 180 | 29.05 | 56.96 in the ten-pose test | 5234 | 4617 |
| Original film, Prism `cinema` | 180 | 1.247 | 2.03 | 237 | 1598 |
| Showcase, Prism `cinema` | 420 | 1.374 | 2.80 | 591 | 1598 |
| Showcase, Prism `swift` | 420 | 0.751 | 1.11 | 317 | 1349 |

- On the ten Phase 0C poses Prism averages 1.34 s, against 32.03 s for Cycles production and 5.84 s for the recommended Balanced setup. That is 24 and 4.4 times faster.
- The `cinema` showcase run shared the GPU with another job for under a minute, so its figure is slightly pessimistic.
- `cinema` is 1080×1920 at 8 samples. `swift` is 900×1600 at 6 samples, enlarged on export. `hero` is 24 samples and took 2.4–5.5 s per still.
- Peak is process working set and may omit some GPU allocations.

Planning estimates at 30 fps for scenes like the showcase, including export and encoding. Only the 6-second and 14-second lengths were actually run.

| Length | `swift` | `cinema` | Cycles production |
|---|---:|---:|---:|
| 6 s | 2.6 min | 4.5 min | 87 min |
| 30 s | 12 min | 21.5 min | 7.3 h |
| 60 s | 24 min | 43 min | 14.5 h |

## Quality

Mean difference from the Cycles reference over six poses is 6.3 of 255 levels for Prism and 38.1 for Three.js. The Three.js version was not re-lit by hand and omits the light paths, so part of its gap is setup rather than capability.

Reviewed at full size, 1:1 crops, phone size, consecutive frames and decoded video.

- **Close to Cycles:** glass edges and nesting, copper, shadows, focus, bloom, colour.
- **Softer than Cycles:** fine lathe marks and brushed grain, and the pink and green coating tints. The copper aperture ring is a little darker. A few extra light fragments appear on the filter rim in the frozen film.
- **Stability:** frame-to-frame variation was 5–12% above the Cycles reference on two test ranges. That test predates the final denoiser setting. A scan of the final showcase found no flicker outside fast motion.
- **Fast defocused glass** near 11–12 s is the noisiest passage. It is clean at normal size with faint mottling when magnified.
- The loop point steps about twice as much as a normal frame.

Study 000 also rendered without scene changes in about 0.7 s per frame and matched its Cycles still closely, with softer panel grain.

## Reproduce

```powershell
python studio.py render optical --engine prism --profile cinema --resume
python studio.py validate optical --engine prism --profile cinema
python studio.py inspect optical --engine prism --profile cinema --safe
python studio.py export optical --engine prism --profile cinema --delivery

python studio.py render optical --engine prism --profile swift --resume
python studio.py export optical --engine prism --profile swift --hd spline36 --delivery
python studio.py render optical --engine prism --profile hero --frame 150 --resume

python studio.py render optical-match --engine prism --profile cinema --resume
npm ci --prefix tools/phase00c
npm ci --prefix tools/phase00d --legacy-peer-deps
node tools/phase00d/webgl.mjs <optical-match bundle folder> renders/phase00d/threejs 1,46,90,113,134,156
python tools/phase00d/review.py <optical-match frame folder>

$env:PARALLAX_INTEGRATION="1"
python -m unittest discover -s tests -v
```

All 26 tests passed with integration on. They cover frame identity, damaged-frame repair, agreement with Cycles on a simple scene, and refusal of unsupported lights.

## Risks and limits

- **Driver reset.** An early full render lost the GPU at frame 24. Tracing and denoising were then using it at the same time. They now take turns, and three full films have since completed. The host also resumes by itself, which was tested by killing the renderer mid-run.
- Ray queries are marked experimental in wgpu. Versions are pinned. Other GPUs are untested.
- Area lights only. No volumes, subsurface scattering, hair, general image textures or true caustics. Unread material nodes are reported at export. Use Cycles for shots that need these.
- Runs longer than ten minutes, thermal behaviour and platform uploads are untested. The films have no sound.

## Next

Prism is ready for regular production of shots within these limits. Review the showcase, then assign a first real Short. A 30-second run would confirm the estimates above. Authoring guidance is in [.skills/prism-rendering](../.skills/prism-rendering/SKILL.md).
