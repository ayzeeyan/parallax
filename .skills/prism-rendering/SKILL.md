---
name: prism-rendering
description: Author, render and tune scenes for Prism, the studio's fast hardware path tracer.
---

Prism is the default for finished frames. Blender evaluates `build(scene, job)` once into a bundle. A native
Rust renderer (`studio/prism`) then traces it with hardware ray queries, denoises on the GPU and applies the
scene's own view transform. Cycles still renders the same builder for reference.

## Render

```powershell
python studio.py render <id> --engine prism --profile preview --frames 1-60 --resume   # look and timing
python studio.py render <id> --engine prism --profile cinema --resume                  # everyday final, 12 samples
python studio.py render <id> --engine prism --profile swift --resume                   # fastest final, 900x1600, export with --hd spline36
python studio.py render <id> --engine prism --profile hero --frame 150                 # stills, 24 samples
python studio.py inspect <id> --engine prism --profile cinema --safe
python studio.py export <id> --engine prism --profile cinema --delivery
```

Add `--workload eco` while the laptop is in use, or `performance` when it is idle. The default is `balanced`. Pixels are
identical, so it can change between resumes. `python studio.py pause` holds a render after its current frame.

The first run compiles the renderer (Rust, about 40 s). Scene changes re-export. Shader or sampling changes reuse
the bundle. Bundles live in `renders/<id>/bundles/`, are safe to delete, and only the latest three are kept.

## Author a scene

Write an ordinary Blender builder. These are read directly.

- Meshes, text and curves with modifiers, rigid motion, parenting, shape keys, animated `hide_render`.
- Principled base colour, metallic, roughness, IOR, specular level, coat, transmission, thin film, anisotropy
  (radial around local Z), emission. Animated values work, including through a Value node.
- Bump from a Noise Texture on object coordinates, with optional per-axis scaling for brushed metal.
- Area lights of any shape, with diffuse, glossy and transmission visibility. World shaders are baked.
- Camera, focus, aperture, shift, 0.4-frame shutter, exposure, view transform and look.

Point, spot and sun lights stop the export with an error. Other node graphs print `Check material`. Describe them
with a note that Cycles ignores.

```python
mat["prism"] = json.dumps({"dispersion": 0.02})
```

| Note on a material | Meaning |
|---|---|
| `kind` | `surface`, `glass`, `beam` (additive light path) or `image` (emissive picture stack) |
| `color`, `roughness`, `ior`, `film` and other values | replace what was read |
| `noise_scale`, `bump` | grain frequency per unit and height |
| `turned` | lathe marks per unit of radius, with `bump` as height |
| `vary`, `vary_scale` | slow roughness variation |
| `dispersion` | index spread from red to blue, 0.01–0.04 looks natural |
| `images`, `focus`, `gain` | image names, layer position and strength. A string names an animated Value node. All picture materials in a scene share one stack, so give each the same `images` list |
| `head`, `gain` | beam progress and strength, using mesh attributes `travel` and `tone` |
| `quiet` | reflections in this glass do not show beams |

On light data, `{"feather": 1.7}` gives a softbox a parabolic falloff and `{"gain": 0.8}` trims it for Prism only.
On the scene, `{"bloom": {"threshold", "strength", "size"}, "grain", "vignette", "clamp"}` sets the finish.
See `projects/optical/scene.py` for all of them in use.

## Keep it clean and fast

- Cost follows samples, glass layers filling the frame and light count. Large feathered area lights are cheapest.
- Speckle in deep defocus or behind several lenses: raise `--samples` for that range before anything else.
- Detail finer than a pixel becomes roughness, so grain never shimmers. Expect less visible texture than Cycles.
- Never run two GPU renders at once. Sharing the GPU between two APIs once reset the driver. The host resumes
  automatically after a reset, up to twice.
- Flicker is sampling noise that the denoiser redraws each frame. Score changes with `tools/phase00e/review.py`.
- The noise pattern is fixed for the whole film on purpose. Changing it per frame makes held shots boil.
- Edit `studio/prism/src/trace.wgsl` without recompiling. It is loaded at run time and is part of the frame key.

## Limits

No volumes, subsurface scattering, hair, image textures other than picture stacks, displacement at render time or
true caustics. Object steps within a shutter equal the sample count. Use Cycles for shots that need these.
