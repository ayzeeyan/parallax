# Production guide

Start with `python studio.py doctor` and `python studio.py list`. Use `python studio.py render --help` for options. Run from the repository root. `000` is a three-second, 24 fps study with hero, macro and low views.

## Choose quality

| Profile | Pixels | Samples | Motion blur |
|---|---|---:|---|
| draft | 270×480 | 2 | off |
| preview (default) | 540×960 | 6 | 0.4 frame |
| production | 1080×1920 | 48 | 0.4 frame |
| master | 2160×3840 | 96 | 0.4 frame |
| previs | 270×480 | 2 | off |
| fast | 720×1280 | 8 | on |
| balanced | 900×1600 | 12 | on |
| premium | 1080×1920 | 20 | on |
| reference | 1080×1920 | 48 | on |
| swift | 900×1600 | 6 | on, for `--engine prism`, export with `--hd spline36` |
| cinema | 1080×1920 | 12 | on, for `--engine prism` |
| hero | 1080×1920 | 24 | on, for `--engine prism` |
| swift-0d, cinema-0d | as Phase 0D | 6, 8 | on, frozen Prism controls |

**Prism is the everyday path for finished frames.** Use `--engine prism --profile cinema`. It reads the same Blender builders and accepts any profile. It needs Rust to build and a Vulkan adapter with ray queries. See [the skill](../.skills/prism-rendering/SKILL.md) and [Phase 0E](../reports/PHASE-00E-REPORT.md). `--workload eco`, `balanced` (default) or `performance` sets how hard it pushes the laptop without changing pixels. `python studio.py pause` and `unpause` hold and release a render. The remaining advice in this section concerns Cycles.

Cycles uses fixed sampling and OpenImageDenoise. EEVEE uses its own render sample count. Change shared defaults in config/profiles.json or pass `--size 720x1280`, `--samples 12` and `--fps 24`, `30` or `60` as needed. Use even dimensions for H.264. Master is optional and may exceed this machine's shared memory budget.

Previs through premium use FAST prefiltering with Cycles. Use previs for timing and fast for development. Start routine shots at balanced, inspect motion and promote fine wires, glass or critical textures to premium or reference. Reference has production settings in a separate directory. Existing production jobs still resolve with `--profile production`. See [measured limits](../reports/PHASE-00C-PERFORMANCE.md).

On the verified Intel adapter, try `--device oneapi --gpu-denoise --prefilter accurate` for higher quality guiding passes. This changes the frame key. Allow for first-use compilation and shared memory pressure. Omit both denoising overrides to restore the preset. Check the actual backend again after driver changes.

## Plan a shot

```powershell
$shot = '000 --variant hero --profile balanced --device oneapi --frames 33-44 --output renders/shot-test'.Split(' ')
python studio.py estimate @shot
python studio.py render @shot --resume
python studio.py export @shot --hd spline36 --delivery
```

Estimate verifies the selection first. With no matching timings it renders up to three missing midpoint samples, which count toward resume. Use `--probe 0` for history only or `--probe 1` through `--probe 9` to request additional probes. Each missing frame uses the closest measured pose in the selection. The ETA adds median job overhead and includes cold costs in the observed frame times. Fastest and slowest observations bound the scenario, with no statistical confidence guarantee. Allow extra time for long-run variation, validation and export. Only probe random-access scenes or baked simulations.

Choose a separate profile, variant and range per shot. Repeat all render flags downstream. Optional overrides include `--no-blur`, `--no-denoise`, `--prefilter accurate`, and `--noise-threshold 0.08 --min-samples 4 --samples 20`. Zero threshold requests fixed sampling under the standard worker. Builders can still set shutter and disable blur for plates. A separate export per shot preserves its identity.

For 9:16 sources, `--hd` selects a 1080×1920 output using Spline36. Bicubic and Lanczos are also available. Omit it for native size. Specify `--hd` again with `inspect --video` or `validate --video` on scaled clips. Add `--overlay path/to/title.png` on export for a straight-alpha, display-sRGB RGBA PNG at output size. A directory supplies six-digit PNGs using original frame numbers, one per selected frame. A transparent PNG represents a blank interval. Overlays use 8-bit display RGB blending after scaling, before Rec.709 conversion. The unoverlaid path retains 16-bit RGB until delivery conversion. Editing graphics changes the export name without invalidating 3D frames.

## Render and recover

```powershell
python studio.py build 000 --profile draft --frame 60
python studio.py render 000 --profile draft --frames 33-35 --resume
python studio.py render 000 --profile production --frame 49 --device oneapi --resume
python studio.py render 000 --profile production --variant macro --frame 49 --device oneapi --resume
python studio.py render 000 --device oneapi --save --resume
```

`build` creates an editable scene without rendering. `--save` also saves the scene on a render invocation. Save manual edits elsewhere before rebuilding. Repeating `--save` may replace scene.blend. The saved scene uses a separate manual output path. To resume frames only, drop `--save` and retain `--resume`.

The range 33–35 means three frames. Playback time starts at (frame − 1) / fps. A range of N frames encodes to N / fps seconds. Project duration × fps must be integral. The fader uses normalized endpoints for its travel. One complete sequence is frames 1–72 at 24 fps, 1–90 at 30 fps or 1–180 at 60 fps.

Cycles defaults to CPU on a fresh checkout. On this workstation the local override selects oneAPI. Use `--engine eevee` without a device flag. Repeat the same selection, profile, device, variant, size, rate, samples and `--output` root for downstream commands. The printed directory includes a source and settings key. `--output "renders/smoke path"` relocates all generated subfolders for a job.

After interruption use `--resume`. It checks matching stamps and bytes and decodes frames before reuse. Without it the selected range is regenerated. On failure inspect `job-*.log`, then repair the cause. Changing source or quality creates a different key. Keep partial results for earlier versions until no longer needed.

## Inspect and export

```powershell
python studio.py validate 000
python studio.py inspect 000 --safe
python studio.py export 000
python studio.py export 000 --delivery
python studio.py export 000 --encoder h264_qsv
```

The above assumes a complete default preview. For a partial sequence repeat the range throughout, for example `python studio.py inspect 000 --profile draft --frames 33-35`. For a movie append `--video` with the printed MP4 path to inspect or validate. The following command targets this laptop's Phase 0A export.

```powershell
python studio.py inspect 000 --device oneapi --video exports/000/preview-hero-8b13a3a5005f13ba-libx264.mp4 --safe
```

Movies are silent. Default x264 is CRF 17 medium, delivery CRF 14 slow. QSV uses global quality 18 or 15 slow. See [codec options](https://ffmpeg.org/ffmpeg-codecs.html). Delivery changes compression only. Choose the source resolution explicitly.

Look in `previews/<id>/<job>/` for the sheet, full-size samples, 360-wide midpoint and optional guide. MP4 review expects studio SDR H.264 and checks stream properties against the requested range. Reports live under `reports/generated/<id>/<job>/`. Black and repeated images are warnings. Allow intentional ones with `--allow-black` and `--allow-holds`. Open images and review motion as described in [.skills/visual-inspection](../.skills/visual-inspection/SKILL.md).

## Create a production

Add `projects/<slug>/project.json` and `scene.py`. The same pair is supported directly below a benchmark or in its participant folder. Example manifest for an independently assigned project follows.

```json
{"id":"study-02","title":"Study 02","seconds":5,"fps":30,"seed":17,"variants":["hero"],"inputs":[]}
```

Keep IDs unique, with lowercase letters, digits and hyphens. Use `inputs` for any external source modules, assets or baked cache files relative to the repository root. List files individually. Local Python files are included automatically. Supply a `build(scene, job)` function that assigns the active camera, creates the original geometry and lights, and animates the entire timeline using job["count"], job["fps"], job["seed"] and job["variant"]. See the [study](../benchmarks/000-environment/scene.py). Keep simulation preparation separate and make each rendered frame resolvable from immutable baked state. No simulation cache manager is installed.

## Storage

A 40 s Short at `cinema` writes about 13 GB of 16-bit frames, 3 GB of previews and up to 3 GB of scene bundles. Superseded versions retire after the next render once Git holds their source. Renders stop before starting if they would leave under 20 GB free. See [storage-management](../.skills/storage-management/SKILL.md) for reports, forecasts, masters and cleanup, and the [Phase 0F report](../reports/PHASE-00F-REPORT.md) for measurements. New productions count as `active` until `config/storage.json` says otherwise. After the owner confirms publication, `python studio.py storage finalize <id> --published --apply` keeps the final film and source and removes the rest.

## Tests

```powershell
python -m unittest discover -s tests -v
$env:PARALLAX_INTEGRATION="1"
python -m unittest discover -s tests -v
```

The first run includes real FFmpeg checks. The second includes live Blender recovery and a deliberate failing script. Its traceback is expected when the suite ends in OK. The flag is session-local. Use `python studio.py benchmark` for sequential timing trials. Each run refreshes the generated summary and retains per-run logs.
