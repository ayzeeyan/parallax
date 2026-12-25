# Current state · 2026-12-25

Phase 0C technical evaluation complete on main. Phase 0A and the Astra and Opus independent submissions remain frozen. No collection, scoring of submissions, migration or full production authorized.

**Verified here** — Blender 5.3.1, Intel oneAPI, CPU, EEVEE, x264, Quick Sync H.264. Study 000 is a 72-frame, 24 fps preview plus full-HD hero and macro stills. All 15 tests passed with integration enabled. The [report](../reports/PHASE-00A-REPORT.md) lists local artifacts and the [timings](BENCHMARKS.md) cover planning assumptions.

**Resume** — From the root use `python studio.py doctor`, `python studio.py render 000 --device oneapi --resume` and `python studio.py inspect 000 --device oneapi --safe`. Generated files remain on this machine. See [production](PRODUCTION.md) to regenerate from source. Avoid changing the worker or study just to inspect an earlier job.

**Limits** — Shared memory, untested master resolution and long-run thermals. EXR was smoke-tested only. Use PNG for the current CLI. No real-time review or platform upload was performed.

**Phase 0C** — [Report](../reports/PHASE-00C-PERFORMANCE.md) and [local review](../renders/phase00c/review/index.html). All 20 integration-enabled tests passed. For new optical shots on this laptop use `--profile balanced --device oneapi --gpu-denoise --prefilter accurate`, then export with `--hd`. Plan with `estimate` and reuse with `render --resume`. The mechanical WebGL, WebGPU and Rust trials remain isolated. Preserve other participants' workspaces. Await a new assignment.
