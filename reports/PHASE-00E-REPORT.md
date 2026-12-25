# Phase 0E · Steadier, faster, gentler Prism

26 December 2026 · Core Ultra 7 255H, Intel Graphics, 16 GB shared, Blender 5.3.1. Local commits on main.

**Result.** Measured flicker in the Swift film is down 46% and it renders 40% faster, at 0.45 s per frame. Cinema is down 48% and 28% faster, at 0.99 s, with 12 samples instead of 8. Three workloads let a render run beside other work without changing a pixel. Some flicker remains in fast glass and on the gold wires.

## See it

| What | Where |
|---|---|
| Optimized Swift film | `exports/optical/swift-film-6809f92f95e92a11-libx264-delivery-hd-spline36.mp4` |
| Optimized Cinema film | `exports/optical/cinema-film-fb8ce96d7eb5b131-libx264-delivery.mp4` |
| Old Swift beside new Swift, full film | `exports/optical/phase00e/swift/side-by-side.mp4` |
| Seven passages at full size, quarter speed | `exports/optical/phase00e/swift/crops-quarter-speed.mp4` |
| Three consecutive frames per passage | `exports/optical/phase00e/swift/crop-*.png` |
| Old Swift beside new Cinema | `exports/optical/phase00e/old-swift-to-new-cinema/` |

All are local and ignored by Git. The original films and frames are untouched. Start with the quarter-speed crops.

## 1. What caused the flicker

Too much random noise reached the denoiser, and the denoiser turned it into slightly different detail on every frame.

- **Main source: glossy metal.** Each surface looked for the lights with one random reflection. On satin metal most missed and a few hit, so gold pads, bond wires, copper and the bezel ring came out as sparse speckle. The denoiser guessed a new pattern each frame.
- **Second source: glass.** Every lens surface randomly reflects or refracts. This accounts for about a third of the noise that remains.
- **Third source: dispersion.** Each sample carried one colour, in uneven numbers, which left purple and green speckle in blurred glass.

Ruled out by test:

| Suspect | Evidence |
|---|---|
| Video encoding | Decoded frames change slightly less from frame to frame than the PNGs, in all four passages checked |
| Enlargement to 1080 | The flicker is present in the 900×1600 frames |
| A noise pattern that changes per frame | The seed was already fixed. Varying it measured worse |
| Exposure | The largest brightness steps fall on the same fast camera move, frames 30–34, in old and new |

Intersection precision was not tested separately. No sign of it appeared in the crops or the 96-sample frames.

## 2. What was corrected

| Artifact | Now |
|---|---|
| Blotches crawling over the bezel ring | Gone in the frames reviewed. Machined rings are visible again |
| Gold pads flashing | Steady |
| Broken highlights on the copper coil | Continuous |
| Colour speckle in blurred glass | Much reduced |

Flicker is measured by subtracting a 96-sample render of the same frames, which removes all intended motion and light, then measuring what still changes between neighbours. Units are 8-bit display levels, over 35 frame pairs in seven passages.

| Passage | Old Swift | New Swift | Old Cinema | New Cinema |
|---|---:|---:|---:|---:|
| 1.0 s opening | 4.07 | 1.68 | 3.78 | 1.82 |
| 2.9 s glass and copper | 1.40 | 0.90 | 1.28 | 0.80 |
| 4.9 s traced light | 3.35 | 2.53 | 2.76 | 1.80 |
| 7.9 s gold wires | 3.42 | 2.21 | 2.78 | 1.61 |
| 11.5 s fast glass | 4.76 | 3.27 | 4.04 | 2.35 |
| 11.9 s fast glass | 4.72 | 2.13 | 4.12 | 1.93 |
| 12.4 s closing ring | 3.82 | 1.19 | 3.21 | 1.02 |
| **Mean** | **3.65** | **1.98** | **3.14** | **1.62** |

The reference is 900×1600 with the new sampling, so Cinema figures include some resizing difference and the old films carry a small constant handicap. Against the old renderer's own 96-sample frames, the first sampling fix alone still cut flicker by about a quarter. A held shot renders identically on every frame, and a test now guards that.

## 3. What remains

- **Fast, blurred glass around 11.5 s** is still the least steady passage, with faint mottling when magnified.
- **Gold wires** still twinkle slightly. They are two or three pixels wide and reflect a detailed picture. Cinema is noticeably better.
- **Traced light through stacked lenses** improved least, by about a quarter in Swift.
- Overall colour is up to about 1.2 levels warmer and brighter, because metal highlights are now found reliably.
- Playback was judged from consecutive frames and measurements, not by watching the film in real time. Please watch it on a phone.

## 4. Speed

| Full film, 420 frames | Mean s | Slowest s | Wall s |
|---|---:|---:|---:|
| Swift, Phase 0D | 0.751 | 1.11 | 317 |
| Swift, now | 0.454 | 0.70 | 191 |
| Cinema, Phase 0D, 8 samples | 1.374 | 2.80 | 591 |
| Cinema, now, 12 samples | 0.989 | 1.64 | 418 |

| Target | Result |
|---|---|
| Draft 0.10–0.20 | 0.03 s warm |
| Swift 0.35–0.50 | 0.45 s |
| Balanced 0.60–0.80 | About 0.75 s estimated. Measured only on the heavy traced-light passage, at 0.95 s |
| Cinema 1.00–1.30 | 0.99 s |

Tracing fell from about 0.60 to 0.28 s per Swift frame during tuning. Most came from letting all light candidates at a surface share one shadow ray. Cheaper light sampling and procedural grain gave the rest. Denoising is unchanged at 0.19 s and is now about 40% of a Swift frame. Loading, readback and PNG writing were too small to be worth changing.

A 30-second Short should take about 7.5 minutes on Swift and 15.5 on Cinema with the `performance` workload, including export. Those are projections from 14 seconds.

## 5. CPU, GPU and memory

Measured on frames 140–199, one of the heaviest passages. GPU is the busiest engine as reported by Windows. CPU is a share of all 16 threads.

| Run | s/frame | GPU | CPU | CPU seconds | Peak MiB |
|---|---:|---:|---:|---:|---:|
| Swift, Phase 0D | 0.86 | 75% | 2.7% | 23.5 | 1353 |
| Swift, performance | 0.56 | 60% | 4.5% | 24.9 | 1353 |
| Swift, balanced | 0.64 | 48% | 2.7% | 17.2 | 1351 |
| Swift, eco | 1.19 | 28% | 2.8% | 33.2 | 1351 |
| Cinema, Phase 0D | 1.54 | 81% | 2.1% | 32.8 | 1602 |
| Cinema, performance | 1.26 | 73% | 2.6% | 31.9 | 1603 |
| Cinema, balanced | 1.44 | 60% | 1.7% | 23.5 | 1600 |

GPU load fell. CPU load was already low. It did not fall in `performance`, and eco uses more CPU seconds because it runs on slower, efficient cores. Memory is unchanged and stayed flat, with at least 6 GB free throughout. These are sampled observations, not guaranteed caps.

## 6. Background rendering

```powershell
python studio.py render optical --engine prism --profile swift --workload eco --resume
python studio.py pause
python studio.py unpause
```

| Workload | GPU jobs per sample | Rest after each | PNG threads | Priority | Waits below |
|---|---:|---:|---:|---|---:|
| performance | 1 | none | all | normal | – |
| balanced (default) | 3 | 20% of the job | 4 | below normal | 1.5 GB free |
| eco | 8 | 100% of the job | 2 | low, efficiency mode | 2 GB free |

- Quality and workload are independent. Three test frames were bit-identical across all three, so you can switch midway with `--resume`.
- Priorities apply to the Prism process only, for both CPU and GPU. No system, driver or power setting is changed.
- Pause takes effect after the current frame and also holds new renders until `unpause`.
- The memory wait lasts at most a minute per frame, then rendering continues.
- Only one Prism render can run at a time. A second is refused with a message.
- Settings are in `config/workloads.json`.
- How smooth the desktop feels was not measured. Denoising is one GPU job of roughly 0.2 s that cannot be split, so brief hitches are possible even in eco.

## 7. Recommendation

- **Everyday production:** `--profile cinema` with the default `balanced` workload. It is the steadiest and still faster than the old Cinema.
- **Reviews and drafts of a cut:** `--profile swift`, exported with `--hd spline36`.
- **While you work on something else:** add `--workload eco`. Expect about twice the time.

## Driver stability

The Phase 0D reset came from tracing and denoising using the GPU at the same time. They still take turns, no more than two samples are queued, and shorter dispatches are now available. No reset occurred in this phase, including three full film renders and several long reference runs. Recovery was tested by killing the render process at frame 109 of the Cinema film. It resumed by itself at 110 and the finished sequence validated.

## Tried and rejected

| Idea | Outcome |
|---|---|
| Blending neighbouring frames along optical flow | 1% steadier at best on average, worse in fast glass |
| Extra samples only where noisy | No better than spending the same time evenly |
| Faster denoiser modes | Saved 0.03–0.05 s, 7–10% more flicker |
| Splitting shadow rays into two queries | Brightened glossy surfaces incorrectly |
| Suppressing repeated reflections in glass | Darkened the lenses |

Because no frame history is used, there is no ghosting, no warm-up, and any frame or range renders the same on its own.

## Reproduce

```powershell
python studio.py render optical --engine prism --profile swift --workload performance --resume
python studio.py export optical --engine prism --profile swift --hd spline36 --delivery
python studio.py render optical --engine prism --profile cinema --resume
python studio.py export optical --engine prism --profile cinema --delivery

# Phase 0D sampling, kept as a control
python studio.py render optical --engine prism --profile swift-0d --frame 90

# Flicker score: render a reference range, then compare frame folders
python studio.py render optical --engine prism --profile swift --samples 96 --frames 238-243 --resume
python tools/phase00e/review.py score <reference folder> <folder> <folder>
python tools/phase00e/review.py clips <before folder> <after folder> <output folder>

$env:PARALLAX_INTEGRATION="1"
python -m unittest discover -s tests -v
```

All 32 tests pass with integration on. New ones cover held shots, frame order, workload independence, pausing, the render lock and the control profiles. The control reproduced three original Swift frames to within about half an 8-bit level at the worst pixel.

## Next

Watch the new films on a phone. If they hold up, Prism is ready for a first real 30-second Short. Sustained renders beyond ten minutes, and heat, remain untested.
