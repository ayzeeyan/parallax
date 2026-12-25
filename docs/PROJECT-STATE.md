# Current state · 2026-12-26

Phase 0E complete on main. Claude Opus 5.6 is the primary developer and creative lead. GPT-6.3-Astra is no longer available and its work stays as history. Both optical submissions and their reference renders remain frozen.

**Use now** — Prism, the hardware path tracer, for finished frames. `--engine prism` with `--profile cinema` (0.99 s/frame), `swift` (0.45 s/frame, export with `--hd spline36`) or `hero` for stills. `--workload eco` renders gently in the background. Read [the skill](../.skills/prism-rendering/SKILL.md) before authoring. Cycles remains the reference and covers what Prism does not support.

**Showcase** — `projects/optical`, 14 s. `benchmarks/phase00d` is the frozen Opus film re-rendered for comparison. The [Phase 0E report](../reports/PHASE-00E-REPORT.md) lists current media, timings, commands and limits. [Phase 0D](../reports/PHASE-00D-REPORT.md) introduced the renderer.

**Verified** — 32 tests with integration on. Original Cycles job keys are unchanged. Earlier results are in [Phase 0A](../reports/PHASE-00A-REPORT.md), [Phase 0C](../reports/PHASE-00C-PERFORMANCE.md) and [timings](BENCHMARKS.md).

**Limits** — One GPU job at a time. Area lights only, no volumes or subsurface. Slight shimmer remains in fast blurred glass and on the gold wires. Renders over ten minutes, master resolution, sound and uploads are untested.

**Next** — Await a new assignment. Review the new films on a phone, then a first real 30-second Short.
