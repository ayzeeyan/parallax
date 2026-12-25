# Iris / Six · Phase 0B-1

Private production notes. Source revision `6c9f08dcc8ceb953a57d1deba10df13e48a94515` on main. No changes to shared infrastructure, presets or collection.

## The shot

The first subject is the row of gold wires carrying signals away from the sensor. The camera backs away as a coated filter passes through focus. Six elements resolve into one vertical column. The gaps close from the sensor outwards. The barrel descends over the stack and the camera rises to catch a blue reflection inside the pupil.

One continuous 150-frame move. Quintic curves overlap the pullback, roll, orbital rise and staggered axial travel. The camera goes from 76 to 95 to 74 mm with a keyed focus plane and aperture. The view is magnified for macro photography. The apparent component motion is an exploded diagram in reverse, with no simulated tools, gravity or motor dynamics.

## Construction

- One scene unit represents 1 mm. The module is about 11.6 mm square and 7.25 mm deep. [A six-element mobile lens layout](https://patents.google.com/patent/CN117148543B/en) informed the fixed stop between L1 and L2. Each lens is a closed 256-sector solid with independent polynomial sags, a moulded land and a bevel. The rear element has an inflection. [Lens module construction](https://patents.google.com/patent/US20100027137A1/en) and [light control at spacer edges](https://patents.google.com/patent/US20150022896A1/en) informed the stepped bore, relieved black spacers and retainer.
- [TDK's actuator overview](https://www.tdk.com/en/ir/terms/index.html) informed the focus carrier. A continuous 25-turn copper helix, folded gold-coloured flexures and four corner anchors show the load path. The open yoke exposes the winding. [Compact module packaging](https://patents.google.com/patent/US20060219862A1/en) informed the IR pane and wire bonds around the 7.44 × 5.58 mm active area.
- I sampled each clear-zone profile at 1,001 radii. Minimum thickness was 0.168 mm and the smallest sampled axial gap to the next element or filter was 0.300 mm. The lift functions preserved order and nonnegative spacer clearance at 1,491 times over the shot. These checks exclude full tolerance stacks, subframe spline error and housing interference.
- Original geometry, shaders, lighting and motion. No imported assets, fonts or audio. Blender's bundled NumPy builds the floating-point studio map. Long cool cards define glass and silver edges, a warm return reveals copper, and fine bump variation separates the bead-blasted and cut faces. Cycles traces refraction at IOR 1.534 and 1.607. Tinted Fresnel reflection, simplified transparent shadows and the sensor spectrum are artistic approximations. No optical prescription, spectral response, image formation or autofocus performance has been verified. Adhesive, electronics, cabling and the lower suspension are simplified or omitted.

## Review

The pale stage washed out the filter. A dark blue sweep and narrower sources restored contrast. I lifted the spacers away from the clear lands, replaced wire-like supports with folded ribbons, increased depth of field, tested 18 front angles and shortened the shutter to 0.29 frame. The first full-size still pass and the final pass use the same scene and settings. The local packaging helper and manifest line endings changed the job key.

I inspected all five stills at native dimensions via RGB8 review copies. The regenerated pass differed by at most one 8-bit level per channel. Delivery preserves each final 16-bit IDAT stream exactly and removes the Blender path and text. I reviewed sequence sheets, adjacent frames, 360 × 640 views and decoded samples. I did not watch real-time playback. The pullback briefly softens the upper lenses, and the darkest spacers can merge visually as the gaps close.

Two panels went black for a frame when a multi-frame job moved to a stationary housing pose. I saw this at 67 in a sparse test and 41 in the longer job. Individual rerenders fixed both. I compared 40–42, 66–68 and 121–123 and checked the sequence for similar dark jumps. The cause remains unconfirmed. Recheck after resuming at a new boundary.

FFprobe counted 150 frames at 30/1, 5.000 s with one H.264 stream. Native comparisons at 1, 41, 67 and 150 show slight softening on gold wires and glass edges. Mean absolute RGB error across 150 decoded sRGB frames was 1.24/255. See `previews/001-astra/native/compare.png` with source at left. All studio inspections and sequence validation returned zero warnings. The Blender file reopened with 743 objects, 150 frames and the packed light map. Ruff passed. All 15 tests passed with integration enabled, including the intentional Blender error. CUDA discovery warnings did not affect oneAPI.

## Measurements

Windows 11, Core Ultra 7 255H, Intel Graphics 32.0.101.9150. Blender 5.3.1 `6dba84d904e6`, Cycles oneAPI GPU only, OpenImageDenoise, fixed seed 2419, up to 18 bounces including 16 transmission. AgX Medium High Contrast to RGB16 sRGB PNG. Still blur off. FFmpeg 9.0.1 uses zscale and libx264 slow CRF 14 for silent limited-range BT.709 YUV 4:2:0.

| Output | Pixels / samples | Frame time, mean (range) | Wall | Peak working set |
| --- | --- | --- | --- | --- |
| Five plates | 1080 × 1920 / 64 | 20.62 s (14.26–26.21) | 106.07 s | 4,024 MiB |
| Film | 720 × 1280 / 18 | 3.84 s (3.20–5.34) | 597.91 s | 3,407 MiB |

Film wall time sums five jobs including two repairs, excluding review and earlier look tests. A seven-frame test and six neighbours were reused via verified resume. The 137 remaining frames took 526.73 s. Frame means use retained stamps. Process peaks exclude untracked GPU allocations. Encoding took 1.953 s for 4,096,437 bytes.

## Reproduce from the repository root

Use the shared environment in [ENVIRONMENT.md](../../../docs/ENVIRONMENT.md) with host Python 3.14 and Pillow 12. Run one worker at a time. Omit `--save` to resume without replacing a manual scene.

```powershell
$stills = '--profile production --device oneapi --variant plates --frames 1-5 --samples 64'.Split(' ')
$film = '--profile preview --device oneapi --variant film --size 720x1280 --samples 18'.Split(' ')
python studio.py render 001-astra @stills --resume --save
python studio.py inspect 001-astra @stills
python studio.py render 001-astra @film --resume --save
python studio.py render 001-astra @film --frame 41
python studio.py render 001-astra @film --frame 67
python studio.py validate 001-astra @film
python studio.py inspect 001-astra @film --safe
python studio.py export 001-astra @film --delivery
python benchmarks/001-optical-assembly/astra/deliver.py
python studio.py inspect 001-astra @film --video exports/001-astra/submission/06-assembly.mp4 --safe
$env:PARALLAX_INTEGRATION = "1"
python -m unittest discover -s tests -v
```

## Local artifacts

- `exports/001-astra/submission/` contains only `01-module.png`, `02-glass.png`, `03-pupil.png`, `04-exploded.png`, `05-flexure.png` and `06-assembly.mp4`.
- `renders/001-astra/production/plates/a43ad7f53d5cc1e5/` and `renders/001-astra/preview/film/86c47762ce3618c7/` contain scene.blend, stamped PNGs, plans, logs and stats.
- `previews/001-astra/preview-film-86c47762ce3618c7/video-06-assembly/contact.png` and adjacent `mobile.png` sample the delivery. The `sequence/` sibling samples the source. Still sheet at `previews/001-astra/production-plates-a43ad7f53d5cc1e5-000001-000005/sequence/contact.png`.
- Reports under `reports/generated/001-astra/preview-film-86c47762ce3618c7/`. Keep source and notes out of blind review. Stop here until the coordinator authorizes the next phase.
