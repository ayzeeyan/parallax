# Current state · 2026-12-25

Phase 0A complete on main. No active production. Phase 0B is prepared and awaits a separate assignment. The full smartphone production remains outside scope.

**Verified here** — Blender 5.3.1, Intel oneAPI, CPU, EEVEE, x264, Quick Sync H.264. Study 000 is a 72-frame, 24 fps preview plus full-HD hero and macro stills. All 15 tests passed with integration enabled. The [report](../reports/PHASE-00A-REPORT.md) lists local artifacts and the [timings](BENCHMARKS.md) cover planning assumptions.

**Resume** — From the root use `python studio.py doctor`, `python studio.py render 000 --device oneapi --resume` and `python studio.py inspect 000 --device oneapi --safe`. Generated files remain on this machine. See [production](PRODUCTION.md) to regenerate from source. Avoid changing the worker or study just to inspect an earlier job.

**Limits** — Shared memory, untested master resolution and long-run thermals. EXR was smoke-tested only. Use PNG for the current CLI. No real-time review or platform upload was performed.

**Next** — On assignment, read the [neutral brief](../benchmarks/001-optical-assembly/BRIEF.md) and only the assigned workspace. Shared infrastructure baseline is `ffd88a9` plus the common instructions and docs. No parity changes recorded yet. Submission `001-opus` is complete with no shared changes. See its [report](../benchmarks/001-optical-assembly/opus/REPORT.md). Preserve independent work until all three are complete.
