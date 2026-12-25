---
name: performance-optimization
description: Benchmark devices, sampling costs and working set before a long render.
---

Prism timings, workloads and the flicker score are in reports/PHASE-00E-REPORT.md. Judge a sampling change by flicker against a 96-sample render at equal time, and check mean colour for bias. The remaining notes concern Cycles.

Read docs/ENVIRONMENT.md and record current driver, free memory, power conditions if known and Blender build. Avoid competing render or encode jobs.

For a new project use `python studio.py estimate 000 --profile balanced --device oneapi` with the intended ID and shot flags. This renders up to three reusable frames if history is absent. For read-only use add `--probe 0`. Follow with `render --resume`. For a hardware survey run `python studio.py benchmark` only when refreshing the generated baseline is intended. Compare matching poses at delivery resolution and inspect neighboring frames. See reports/PHASE-00C-PERFORMANCE.md for the isolated comparison workflow.

Use ready_s for launch through scene build, first-frame seconds for initialization and later samples for steady throughput. wall_s includes shutdown. peak_bytes measures Blender working set on Windows and omits some GPU allocations. Driver caches can survive process restarts.

Estimate total seconds as ready + first + (frames − 1) × warm mean, plus encode and contingency. Recheck with a longer range if the estimate matters. Monitor for memory pressure or sustained slowdown. Prefer CPU when shared GPU memory is tight. Validate quality after every optimization.
