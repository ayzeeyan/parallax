---
name: performance-optimization
description: Benchmark devices, sampling costs and working set before a long render.
---

Read docs/ENVIRONMENT.md and record current driver, free memory, power conditions if known and Blender build. Avoid competing render or encode jobs.

Run `python studio.py benchmark`. Inspect reports/generated/benchmark.json for frames 33–35. Compare the same pose at native resolution. Record requested samples, denoising and blur because six EEVEE samples and six Cycles samples produced visibly different surfaces.

Use ready_s for launch through scene build, first-frame seconds for initialization and later samples for steady throughput. wall_s includes shutdown. peak_bytes measures Blender working set on Windows and omits some GPU allocations. Driver caches can survive process restarts.

Estimate total seconds as ready + first + (frames − 1) × warm mean, plus encode and contingency. Recheck with a longer range if the estimate matters. Monitor for memory pressure or sustained slowdown. Prefer CPU when shared GPU memory is tight. Validate quality after every optimization.
