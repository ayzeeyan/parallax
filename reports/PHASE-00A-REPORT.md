# Parallax · Phase 0A report

25 December 2026 · local Windows workstation · main

## Executive summary

The production foundation is running. Study 000, **MATERIAL AND MOTION STUDY**, is an original precision audio fader with animated travel, a synchronized light meter and a moving camera. The completed preview is a silent 540×960 H.264 MP4, 72 frames at 24 fps, exactly three seconds. Five full-HD still frames were rendered across hero and macro views. All 15 automated tests passed with Blender integration enabled. The next independent benchmark is prepared and has no entries.

## Environment and decisions

The [audit](../docs/ENVIRONMENT.md) records the ASUS S3407CA, Windows 11 x64 build 26300, Core Ultra 7 255H, 16 GiB RAM, 5.19 GiB initially free and 471 GiB free disk. Intel Graphics driver 32.0.101.9150 supported actual oneAPI renders with the CPU device disabled. CPU rendering and EEVEE also succeeded. Quick Sync was verified separately on video. No dedicated GPU was found.

Existing Blender 5.3.1 with Python 3.13.13 supplies geometry, animation, materials and rendering. Python 3.14.7 and Pillow 12.3.0 handle production and inspection. FFmpeg and FFprobe 9.0.1 provide encoding and validation. The [architecture](../docs/ARCHITECTURE.md) records sources and rationale. This machine selects Cycles oneAPI through ignored config/local.json. A fresh checkout defaults to CPU. x264 is the default encoder.

## Implementation and shared context

- The CLI separates scene generation, rendering, validation, visual sampling and export. Named quality profiles, per-job settings keys and per-frame hashes protect partial work. Temporary files are validated before publication. Worker exceptions, unexpected termination and bad streams surface as failures.
- Output uses AgX on sRGB, 16-bit PNG, explicit zscale conversion and tagged limited BT.709 yuv420p. Inspection can decode video back to sRGB. The checked-in code regenerates the study without downloaded models, textures or fonts.
- [AGENTS.md](../AGENTS.md) supplies shared instructions. [CLAUDE.md](../CLAUDE.md) imports them with a manual fallback. All seven [skills](../.skills/INDEX.md) passed the skill-creator validator. [Project state](../docs/PROJECT-STATE.md) is the handoff entry point.
- Git started as an empty repository on an unborn master branch. It now uses main only. No remote push, system tuning or global agent configuration changes were made.

## Verified operations

Run from the project root. The local device override is active. The [guide](../docs/PRODUCTION.md) covers fresh setup, device overrides and range semantics.

```powershell
python studio.py doctor
python studio.py list
python studio.py benchmark
python studio.py build 000 --profile draft --frame 60
python studio.py render 000 --device oneapi --save --resume
python studio.py render 000 --resume
python studio.py render 000 --profile production --frames 48-50
python studio.py render 000 --profile production --variant macro --frame 49
python studio.py render 000 --variant low --frame 33 --samples 18
python studio.py validate 000
python studio.py inspect 000 --safe
python studio.py export 000
python studio.py export 000 --delivery
python studio.py export 000 --encoder h264_qsv
python studio.py inspect 000 --video exports/000/preview-hero-8b13a3a5005f13ba-libx264.mp4 --safe
$env:PARALLAX_INTEGRATION="1"
python -m unittest discover -s tests -v
```

Use `--resume` on the still renders to preserve already verified work. The full preview resume verified all 72 frames without launching another render. Draft frames 59–61 also rendered and encoded at 30 and 60 fps under an output root containing spaces. A saved 30 fps scene reopened at frame 60 of 90 with 158 objects and an active camera. A half-float EXR rendered from it and probed as 270×480 gbrpf16le.

## Visual development and review

Early framing clipped the housing, glare obscured LEVEL, and a stack of surface strips read as a flat track. A wider lens and adjusted roll and aim restored margins. Lower, narrower softboxes kept the label readable. A Boolean channel with recessed rails and a dust seal added depth. Brighter screw heads, brushed grain, ribbed vermilion enamel and nickel edge highlights separate the materials.

The carriage rises from 18% to 83% and settles at 70%. Meter segments respond to the same travel function. Contact-sheet samples show the rise, peak and settle without a cut. The bright grip stays distinct at phone size. Frame 42 shows movement softness. Frame 49 near the peak is the preferred still for its crisp ribs and visible grain. The low view emphasizes the layered metalwork but loses scale readability to glare and shallow focus. The macro view shows grip and rail details. Neither alternative dictates a future style.

Review covered actual source frames, full-resolution RGB views, a contact sheet, mobile previews and extracted video samples. The x264 and QSV mobile frames retained the warm indicator and cool metal separation. Automated full-sequence checks reported zero errors and warnings. Visual review was sampled. Subtle temporal artifacts may still be visible during playback.

## Measurements

[Benchmark details](../docs/BENCHMARKS.md) include launch, build, first and later frames, memory, bytes, SSIM and estimates for all five requested durations.

| Test | Result |
|---|---|
| 540×960 six samples, warm frames | EEVEE 0.703 s, Cycles oneAPI 1.545 s, Cycles CPU 1.918 s |
| OneAPI preview | 114.41 s wall including scene save, 2,041 MiB peak working set, 156,899,497 PNG bytes |
| 1080×1920 48 samples, frames 48–50 | 43.26 s wall, 13.146 s warm mean, 3,413 MiB peak |
| H.264 libx264 / Quick Sync | 162.26 / 73.16 fps, 694,634 / 782,433 bytes |
| H.264 x264 delivery | 114.17 fps, 1,010,514 bytes |

The six-sample EEVEE surface was grainier. oneAPI was selected for sustained Cycles work. x264 produced a smaller preview faster in this short test. The higher-quality x264 setting returned the strongest measured SSIM. These observations apply to this clip and machine.

## Verification and limitations

The integration-enabled suite passed 15 of 15 in 7.60 s. It interrupted a live worker after two accepted frames, corrupted one frame and resumed. Only frames 33 and 34 were regenerated. Frame 32 retained its timestamp. Regenerated frame 33 was within the test tolerance of one mean 8-bit level per channel. A deliberately failing script returned Blender exit 7. Other tests cover discovery, profile keys, range boundaries, checksums, encoder failure, color round-trip, contact sheets and blind metadata handling. Ruff E4/E7/E9/F checks passed. Broader optional style checks reported formatting and idiom suggestions.

Remaining limits include shared memory, no sustained overnight or 4K measurements, and no guarantee of identical pixels across drivers. EXR automation, simulation caching, audio and platform delivery remain future work. Claude import behavior was checked against documentation only. No unresolved dependency blocks the current demonstration.

## Phase 0B readiness

The [neutral brief](../benchmarks/001-optical-assembly/BRIEF.md), astra, opus and sonnet workspaces, and `tools/collect_submissions.py` are ready. All three folders contain reserved metadata and a source placeholder only. The tested collector randomizes names, strips common metadata and separates the identity mapping. A coordinator must verify completeness and anonymity after all submissions. No optical geometry, comparative ranking or smartphone production was started.

## Git history

All subjects carry `[GPT-6.3-Astra]`. The report itself is the final handoff commit.

| Revision | Scope |
|---|---|
| 507f14e | Main baseline, dependency pin, asset policy and ignores |
| 5ebb629 | Independent brief, workspaces, collector and tests |
| ffd88a9 | CLI, worker, media pipeline, study and integration tests |
| 78e7766 | Shared instructions and seven skills |
| 0aa0367 | Environment, architecture, measurements, commands and project state |

## Local artifacts

Root is `C:\Users\Izyan\Projects\parallax`. Append the exact relative paths below. Generated files are ignored and remain local.

| Artifact | Relative path |
|---|---|
| Main preview | `exports/000/preview-hero-8b13a3a5005f13ba-libx264.mp4` |
| Higher-quality encode of preview | `exports/000/preview-hero-8b13a3a5005f13ba-libx264-delivery.mp4` |
| Quick Sync comparison | `exports/000/preview-hero-8b13a3a5005f13ba-h264_qsv.mp4` |
| Preferred 1080×1920 hero | `renders/000/production/hero/eb5cb1ee59374744/000049.png` |
| 1080×1920 macro | `renders/000/production/macro/edffe2d5cb451772/000049.png` |
| Low angle | `renders/000/preview/low/dd6e68b097c01192/000033.png` |
| Macro preview | `renders/000/preview/macro/ff9b74947f6e0068/000049.png` |
| Editable scene beside 72 PNGs | `renders/000/preview/hero/8b13a3a5005f13ba/scene.blend` |
| Contact sheet | `previews/000/preview-hero-8b13a3a5005f13ba/sequence/contact.png` |
| Mobile preview | `previews/000/preview-hero-8b13a3a5005f13ba/sequence/mobile.png` |
| Guide | `previews/000/preview-hero-8b13a3a5005f13ba/sequence/safe.png` |
| Decoded sample | `previews/000/preview-hero-8b13a3a5005f13ba/video-preview-hero-8b13a3a5005f13ba-libx264/still-000037.png` |
| Render timing | `renders/000/preview/hero/8b13a3a5005f13ba/stats-b605ae1989.json` |
| Device comparison | `reports/generated/benchmark.json` |
| Validation | `reports/generated/000/preview-hero-8b13a3a5005f13ba/validate-sequence.json` |
| Encode and probe | `reports/generated/000/preview-hero-8b13a3a5005f13ba/export-libx264.json` |
| Test log | `renders/tests.log` |
| EXR experiment | `renders/linear.exr` |
