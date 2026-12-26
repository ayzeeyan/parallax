# Current state · 2026-12-27

Productions 001, 001B, 002, 003, 004 and 005 are finished and published. 001B supersedes 001. Phase 0E is complete on main. Claude Opus 5.6 is the primary developer and creative lead. GPT-6.3-Astra is no longer available and its work stays as history. Both optical submissions and their reference renders remain frozen.

**Use now** — Prism, the hardware path tracer, for finished frames. `--engine prism` with `--profile cinema` (0.99 s/frame), `swift` (0.45 s/frame, export with `--hd spline36`) or `hero` for stills. `--workload eco` renders gently in the background. Read [the skill](../.skills/prism-rendering/SKILL.md) before authoring. Cycles remains the reference and covers what Prism does not support.

**Production 001** — `projects/001-your-phone-sees-upside-down`, a 40 s Short with narration, sound and captions. The [report](../reports/PRODUCTION-001-REPORT.md) lists files, measurements and limits. Each shot is its own project in a subfolder.

**Production 001B** — `projects/001b-your-phone-sees-upside-down`, a 33.6 s alternative cut with new staging, captions and an original score. [Report](../reports/PRODUCTION-001B-REPORT.md). It introduces the [channel identity](../.skills/channel-identity/SKILL.md): `studio/captions.py`, `studio/grade.py`, `studio/score.py`.

**Production 002** — `projects/002-noise-cancellation`, a 39.6 s Short in which the soundtrack performs real cancellation. 20 minutes of rendering at `balanced`. [Report](../reports/PRODUCTION-002-REPORT.md).

**Production 003** — `projects/003-how-to-move-on`, a 28 s comedy about one message. 11 minutes of rendering at `balanced`. [Report](../reports/PRODUCTION-003-REPORT.md).

**Production 004** — `projects/004-the-department-of-overthinking`, a 60 s comedy in eleven sets about the reply "okay." 22 minutes of rendering at `balanced`. Each shot has its own cue file, so an edit never re-renders 3D. [Report](../reports/PRODUCTION-004-REPORT.md).

**Production 005** — `projects/005-the-last-one-percent`, a 42.3 s comedy with a speaking robot crew inside a phone at 1%. 18 minutes of rendering at `balanced`, rendered twice. The cast is reusable. [Report](../reports/PRODUCTION-005-REPORT.md).

**Showcase** — `projects/optical`, 14 s. `benchmarks/phase00d` is the frozen Opus film re-rendered for comparison. The [Phase 0E report](../reports/PHASE-00E-REPORT.md) lists current media, timings, commands and limits. [Phase 0D](../reports/PHASE-00D-REPORT.md) introduced the renderer.

**Storage** — 1.4 GB on disk. The generated files of all published productions and of the old benchmarks were removed on 2026-12-27, 181.6 GB. Final films, source, voices and records remain. Editing a published film renders it again first. After the next publication run `python studio.py storage finalize <id> --published --apply`. [Report](../reports/PHASE-00F1-REPORT.md), [earlier audit](../reports/PHASE-00F-REPORT.md).

**Verified** — 83 tests with integration on. Original Cycles job keys are unchanged. Earlier results are in [Phase 0A](../reports/PHASE-00A-REPORT.md), [Phase 0C](../reports/PHASE-00C-PERFORMANCE.md) and [timings](BENCHMARKS.md).

**Limits** — One GPU job at a time. Area lights only, no volumes or subsurface. Slight shimmer remains in fast blurred glass and on the gold wires. Master resolution and uploads are untested. Sound was measured but not heard.

**Next** — Await a new assignment. Production 006 has not been started.
