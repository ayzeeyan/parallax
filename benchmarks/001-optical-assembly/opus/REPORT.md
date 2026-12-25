# 001-opus · optical assembly submission

## Concept: the picture arrives upside down

A phone camera looks at you, and city lights float inside its pupil. The module rises out of the phone, light
threads through it, and a blur on the sensor pulls into focus as a skyline hanging from the top of the frame. The parts then
close over the picture and the eye returns. The palette is bottle-green ceramic, dark titanium, copper and dusk amber.

## Viewer engagement

| Time | Beat | What the viewer gets |
|---|---|---|
| 0.0–0.3 s | A familiar object as an eye | Recognition, plus a question: what is glowing in there? |
| 0.3–1.7 s | Ten part groups telescope toward the viewer, then the camera cranes down | Hidden scale and order |
| 1.8–3.1 s | Light enters at the top and is bent by each element | Cause and direction |
| 3.1–4.0 s | Blur, focus, slight overshoot, lock | Anticipation, then the inverted city |
| 4.0–4.6 s | Beams are gone, the picture holds | Time to notice that it is upside down |
| 4.5–6.0 s | Glass sweeps across the picture and the module closes | Resolution, with a near-seamless loop to frame 1 |

It is one continuous take with no cuts, text or audio.

## Technical implementation

- **Real lens.** `design_lens.py` optimizes an original six-element aspheric design with damped least squares. Computed
  monochromatic RMS spots are 2.6–4.9 µm from 0° to 37.5° (focal length about 6.4 mm near the axis, about f/2, 8.0 mm track). The same
  `prescription.json` drives the glass meshes, barrel bores and light paths.
- **Real rays.** Five field bundles of 15 rays are refracted by `optics.py`. Each beam takes its colour from the part of the
  picture where it lands. Shape keys keep every vertex attached to its part.
- **Picture.** `picture.py` draws the skyline in linear light and convolves eight HDR defocus levels with a lens disc.
- **Shading.** Refraction with thin-film coatings, transparent shadow rays, lathe-mark anisotropy, feathered softboxes
  and a small bloom before the view transform. All geometry, textures and images are original. No external assets are used.

## Important refinements

1. Dimmed the broad sources in the top-down view, darkened the titanium and tightened depth of field, so the pupil is the subject.
2. Let the edge strips refract inside the glass. The lenses had vanished against the dark background.
3. Cut beam intensity and faded it out by the moment of focus, so nothing covers the final picture.
4. Raised the lens group during the sensor shot to keep the filter frame off the skyline.
5. A numeric clearance check found hidden overlaps (third element and barrel, bezel and barrel nose). Bores now follow the prescription.
6. Eased the first frames of the opening and relit the bond wires, which had looked like flat plastic.

## Rendering measurements

Blender 5.3.1, Cycles, Intel Graphics through oneAPI, OpenImageDenoise, fixed seed 23, 22 maximum bounces, AgX Medium High
Contrast at +0.2 EV. ASUS S3407CA, Core Ultra 7 255H, 16 GB shared memory.

| Output | Size | Samples | Wall time | Peak working set |
|---|---|---:|---:|---:|
| 01 hero, aperture (`eye`) | 1440×2560 | 128 | 128.0 s | 5897 MiB |
| 02 hero, emergence (`rise`) | 1440×2560 | 128 | 92.0 s | 5977 MiB |
| 03 exploded (`stack`) | 1440×2560 | 128 | 56.6 s | 5999 MiB |
| 04 hero, inverted image (`sensor`) | 1440×2560 | 128 | 110.7 s | 5968 MiB |
| 05 macro, photosites (`macro`) | 1440×2560 | 128 | 94.9 s | 6016 MiB |
| 06 film, 180 frames at 30 fps | 1080×1920 | 48 | 5,234 s (87.2 min) | 4617 MiB |

Film frames averaged 29.0 s (13.9–57.0 s) with a 0.4-frame shutter. Encoding with x264 slow, CRF 14, took 5.9 s.

Verified: 180 decoded frames, 6.000 s, H.264 yuv420p BT.709, no pipeline warnings, and all 15 repository tests pass with integration enabled. SSIM is 0.9953 between the encode and
the source after the same Rec.709 conversion, and 0.9990 between frames 180 and 1. A frame-difference scan found no isolated flicker.

## Simplifications and limitations

- Air gaps are stretched in the exploded view. Ray heights are true at each surface, but slopes between parts are not.
- Beams are emissive tubes, and the picture is a precomputed defocus series. Neither is a light-transport simulation.
- Focus travel is exaggerated and shown while the module is open. Photosites in the macro are about 0.05 mm, far larger than real ones.
- Actuator magnets, flex cable, spacers and adhesive are omitted. The lens was optimized at one wavelength, without tolerancing.
- For about five frames near 5.3 s the closing barrel fills much of the view with soft focus.
- Review used stills, contact sheets, crops and frame differences. It was not watched in real time or on a physical phone.
- The film uses the studio's standard sRGB to Rec.709 conversion. In players that skip the reverse conversion its shadows look
  lighter than the stills, by about 10 of 255 levels in measured dark patches.

## Artifacts

Stills and film are in `exports/001-opus/submission/`:
`01-hero-aperture.png`, `02-hero-emergence.png`, `03-exploded-light-path.png`, `04-hero-inverted-image.png`, `05-macro-photosites.png`, `06-film.mp4`.
Contact sheet: `previews/001-opus/production-film-da0c6c87fc717437/video-06-film/contact.png`.
Lossless frames: `renders/001-opus/production/film/da0c6c87fc717437/`.

## Reproduction

Source revision `d72808c`. From the repository root, in PowerShell:

```powershell
foreach ($v in "eye","rise","stack","sensor","macro") {
  python studio.py render 001-opus --device oneapi --variant $v --profile production --size 1440x2560 --samples 128 --frame 1 --resume
}
python studio.py render 001-opus --device oneapi --profile production --variant film --resume
python studio.py validate 001-opus --device oneapi --profile production --variant film
python studio.py inspect 001-opus --device oneapi --profile production --variant film --safe
python studio.py export 001-opus --device oneapi --profile production --variant film --delivery
# Remove metadata without changing pixels, once per still and once for the film
ffmpeg -i <frame.png> -map_metadata -1 -fflags +bitexact -flags:v +bitexact -pix_fmt rgb48be -update 1 <still.png>
ffmpeg -i <export.mp4> -map_metadata -1 -map 0:v -c copy -fflags +bitexact -movflags +faststart 06-film.mp4
# Optional: redo the lens design. This replaces prescription.json and changes the render key
blender -b --factory-startup --python benchmarks/001-optical-assembly/opus/design_lens.py -- 0
```

No shared infrastructure was changed.
