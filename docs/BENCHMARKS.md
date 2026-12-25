# Local measurements · 25 December 2026

For optical work, see [Phase 0C](../reports/PHASE-00C-PERFORMANCE.md). Matched ten-pose Cycles means were 32.03 s on production, 13.07 s on premium and 6.15 s on balanced. Use `python studio.py estimate 000 --profile balanced --device oneapi` for a fresh estimate on the study. Existing Phase 0A measurements follow.

ASUS S3407CA, Core Ultra 7 255H, Intel Graphics, Blender 5.3.1. See [environment](ENVIRONMENT.md). All jobs ran sequentially. Timings are observations from this session. Power mode, fan behavior, thermal equilibrium and driver cache state were uncontrolled.

## Rendering

`python studio.py benchmark` launches a fresh process per engine for hero frames 33–35. All use 540×960, 24 fps, six samples and 0.4-frame shutter. Cycles uses OpenImageDenoise and five maximum bounces. [EEVEE](https://docs.blender.org/manual/en/5.3/render/eevee/index.html) uses rasterization without Cycles denoising. The other rows are additional CLI runs. All images are lossless RGB16 PNG.

| Path and frames | Size / samples | Ready / build s | First s | Subsequent mean s | Wall s | Peak MiB | PNG bytes total |
|---|---|---:|---:|---:|---:|---:|---:|
| Cycles CPU 33–35 | 540×960 / 6 | 1.98 / 0.83 | 2.14 | 1.918 | 8.18 | 822 | 6,530,721 |
| Cycles oneAPI 33–35 | 540×960 / 6 | 2.07 / 0.84 | 3.10 | 1.545 | 8.59 | 2,001 | 6,532,151 |
| EEVEE Intel 33–35 | 540×960 / 6 | 1.92 / 0.77 | 6.58 | 0.703 | 10.27 | 2,611 | 7,556,542 |
| oneAPI draft 33–35, blur off | 270×480 / 2 | 1.99 / 0.80 | 1.67 | 0.381 | 4.72 | 1,639 | 1,758,337 |
| oneAPI preview 1–72 + scene save | 540×960 / 6 | 1.90 / 0.81 | 2.73 | 1.541 | 114.41 | 2,041 | 156,899,497 |
| oneAPI production 48–50 | 1080×1920 / 48 | 1.92 / 0.78 | 14.65 | 13.146 | 43.26 | 3,413 | 25,225,615 |
| oneAPI macro 49 | 1080×1920 / 48 | 1.95 / 0.75 | 15.76 | — | 18.17 | 3,317 | 8,905,716 |

Ready time includes launch and build. Build is measured inside the worker. Per-frame time spans scene evaluation through PNG write. Wall includes process exit and parent checks. Peak is Blender's Windows peak working set sampled before exit, excluding host and any unaccounted GPU memory. The initial oneAPI smoke test took 10.60 s in device update alone. Reopening Blender does not clear driver caches.

EEVEE's first frame was expensive. It showed more grain and broken ridges on the moving cap at six samples. Cycles gave smoother contact and reflections, with denoising softening fine texture at preview quality. The higher sample still resolves the metal grain and grip. CPU had the smallest working set. No render crashes observed. Use draft for timing, oneAPI preview for longer review passes, CPU for memory-constrained work, and test production on representative frames before a long job.

## Encoding

Same 72 PNGs and color conversion for all three FFmpeg 9.0.1 runs. Wall interval covers FFmpeg startup, reading, conversion, encoding and muxing, excluding independent validation. Each MP4 passed counted FFprobe checks at 540×960, 24 fps, 3.000 s, H.264 yuv420p limited BT.709.

| Encoder | Seconds | Frames/s | Bytes | SSIM All |
|---|---:|---:|---:|---:|
| libx264 medium CRF 17 | 0.444 | 162.26 | 694,634 | 0.993933 |
| h264_qsv slow global quality 18 | 0.984 | 73.16 | 782,433 | 0.994214 |
| libx264 slow CRF 14 | 0.631 | 114.17 | 1,010,514 | 0.994825 |

FFmpeg ssim compared each decoded stream with the same source after the TO_709 filter in studio/media.py. Small differences do not establish perceived quality. QSV retained slightly higher similarity than the default at greater size and time here. Short jobs emphasize startup. Quality scales are independent. Keep x264 for compatibility and predictable quality. Measure again for longer or larger footage.

## Planning estimates in minutes

Assume one Cycles oneAPI process, ready + first + (N − 1) × observed subsequent mean. Excludes shutdown, encoding, retries and competing load. Draft and production warm means use only two frames. The preview mean uses 71. These are estimates for this study, with no sustained overnight or optical assembly data.

| Duration / fps | Frames | Draft | Preview | Production |
|---|---:|---:|---:|---:|
| 10 s / 30 | 300 | 2.0 | 7.8 | 65.8 |
| 30 s / 30 | 900 | 5.8 | 23.2 | 197.2 |
| 30 s / 60 | 1,800 | 11.5 | 46.3 | 394.4 |
| 45 s / 30 | 1,350 | 8.6 | 34.7 | 295.8 |
| 45 s / 60 | 2,700 | 17.2 | 69.4 | 591.6 |

At 8.4 MB per production PNG, 2,700 frames alone need roughly 23 GB. Allow room for revisions and caches. Glass, volumes, simulations, denoising and memory pressure can change the budget substantially.
