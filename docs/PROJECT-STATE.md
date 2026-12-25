# Current state · 2026-12-25

Phase 0D complete on main. Claude Opus 5.6 is the primary developer and creative lead. GPT-6.3-Astra is no longer available and its work stays as history. Both optical submissions and their reference renders remain frozen.

**Use now** — Prism, the hardware path tracer, for finished frames. `--engine prism` with `--profile swift` (0.75 s/frame, export with `--hd spline36`), `cinema` (1.4 s/frame) or `hero` for stills. Read [the skill](../.skills/prism-rendering/SKILL.md) before authoring. Cycles remains the reference and covers what Prism does not support.

**Showcase** — `projects/optical`, 14 s. `benchmarks/phase00d` is the frozen Opus film re-rendered for comparison. [Report](../reports/PHASE-00D-REPORT.md) lists media, timings, commands and limits.

**Verified** — 26 tests with integration on. Original Cycles job keys are unchanged. Earlier results are in [Phase 0A](../reports/PHASE-00A-REPORT.md), [Phase 0C](../reports/PHASE-00C-PERFORMANCE.md) and [timings](BENCHMARKS.md).

**Limits** — One GPU job at a time. Area lights only, no volumes or subsurface. Renders over ten minutes, master resolution, sound and uploads are untested.

**Next** — Await a new assignment. A first real 30-second Short is the natural test.
