# Parallax · shared instructions

## Start here

Parallax produces original cinematic educational Shorts for a global audience.
The target is a clear physical idea that reads on a phone with sound off.
Use native 9:16 composition. Aim for the finish of premium industrial photography.
Treat the demonstration as one experiment. The studio's visual language is open.

Read the current assignment and `docs/PROJECT-STATE.md`.
Use `.skills/INDEX.md` to choose relevant `.skills/<name>/SKILL.md` files.
Open those paths manually when your environment lacks discovery.
Then read only the sources, decisions and artifacts needed for the task.
This file is authoritative shared guidance. `CLAUDE.md` imports it.
In environments without repository loading, open this file explicitly.

## Working agreement

- Work on the assigned objective through its acceptance criteria.
- Make reversible implementation and creative choices independently.
- Keep research proportionate. Prefer installed APIs and primary documentation.
- Exercise your own judgment about prior advice. Record evidence behind decisions.
- Preserve working code and other people's edits. Avoid unrelated refactors.
- Finish verification and report concrete blockers, assumptions and residual risks.
- Respect the phase boundary. Await a new assignment before starting a new phase.

## Team

Opus 5.6 is the primary developer, graphics engineer, creative director and
production engineer. GPT-6.3-Astra is no longer available. Its commits, reports,
benchmark submission and subject tag stay as historical record.
Sonnet supports with production engineering, assets and tooling when assigned.

For independent benchmarks, read the shared brief and work only in your lane.
Keep peer workspaces and outputs closed until all participants finish.
Document shared fixes and make them available to each participant.
Visible media must contain no author identifiers. Keep blind review keys private.

## Git

- Inspect `git status -sb` and relevant diffs before editing and committing.
- Work on `main`. Stage explicit paths and review `git diff --cached`.
- Commit logical changes locally. Preserve unrelated work and published history.
- Push only on explicit request. Keep generated media and local settings ignored.
- Prefix every subject with the actual author's tag and a space.
  - `[GPT-6.3-Astra]` (history only)
  - `[Claude-Opus-5.6]`
  - `[Claude-Sonnet-5.6]`

## Map

- `studio.py` is the entry point. `studio/` holds reusable Python infrastructure.
- `studio/blender.py` runs in Blender. Keep host dependencies out of it.
- `studio/prism/` is the Rust path tracer for finished frames. `studio/prism.py` hosts it.
  `studio/prism_export.py` runs in Blender. Start with `.skills/prism-rendering/SKILL.md`.
- `config/profiles.json` sets shared quality levels. Machine settings stay local.
- `benchmarks/000-environment/` contains the procedural fader study.
- `benchmarks/001-optical-assembly/BRIEF.md` defines the next independent task.
- `projects/optical/` is the current showcase and the authoring example.
- `projects/001-your-phone-sees-upside-down/` is the first finished Short. Its README has the full pipeline.
- `projects/001b-your-phone-sees-upside-down/` is its tighter alternative cut and the example for `studio/captions.py`, `studio/grade.py` and `studio/score.py`.
- `projects/002-noise-cancellation/` is the second subject. It shows one signal driving picture, graph and sound.
- `projects/003-how-to-move-on/` is the first comedy. One clock drives one machine through every shot, sound and subtitle.
- `projects/004-the-department-of-overthinking/` is a one-minute comedy with eleven sets. Each shot has its own `cue.json`, so retiming one gag renders one shot.
- `projects/005-the-last-one-percent/` is a character comedy. `kit/robot.py` is a reusable articulated cast that speaks, with mouths driven by local voices.
- Add future productions under `projects/<slug>/`, or one subfolder per shot. See `docs/PRODUCTION.md`.
- `assets/README.md` covers provenance, rights and large sources.
- `renders/` contains regenerable scenes, PNGs, logs, plans and timing data.
- `previews/` contains visual checks. `exports/` contains encoded media. `masters/` holds verified archives of approved frames.
- `config/storage.json` sets budgets, production states and preserved paths. `studio/storage.py` applies them.
- `reports/generated/` holds machine results. Commit concise handoffs in `reports/`.

## Commands from the root

```powershell
python studio.py doctor
python studio.py list
python studio.py build 000 --profile draft --frame 60
python studio.py render 000 --profile draft --frames 33-35 --resume
python studio.py render 000 --profile production --frame 49 --resume
python studio.py render 000 --resume
python studio.py validate 000
python studio.py inspect 000 --safe
python studio.py export 000
python studio.py render optical --engine prism --profile cinema --resume
python studio.py render optical --engine prism --profile swift --workload eco --resume
python studio.py benchmark
python studio.py storage report
python studio.py storage estimate 004
python studio.py storage cleanup --plan balanced
python studio.py storage finalize 006 --published
python -m unittest discover -s tests -v
```

Keep the same profile, device, variant, overrides and output root downstream.
Use `--engine prism` with `cinema` for finished motion and `hero` for stills.
Defaults select preview, Cycles and the first variant. CPU works without local setup.
Use `--device oneapi` on the verified Intel machine or `--device cpu` for fallback.
Use `--engine eevee` alone for rasterization. Avoid concurrent renders here.
Frames start at 1. Both endpoints are included. Reuse only verified matching frames.
Consult `docs/ENVIRONMENT.md` and `docs/BENCHMARKS.md` for measured limits.

## Storage

Follow `.skills/storage-management/SKILL.md`. Budgets are 250 MB retained per published Short, 15 GB working and 15 GB for the studio.
A production is `active`, then `completed` once its export is verified, then `published` once the owner confirms the upload.
Never infer publication from an export. After that confirmation, run `storage finalize <id> --published --apply`.
It keeps the final captioned MP4, source, assets, voices and metadata, and removes the rest.
Run `storage estimate` before a production and `storage report` at handoff. Report both totals.
Commit scene source before long renders. Superseded versions retire automatically only when Git holds their source.
Preview timing at `preview`. Render `cinema` once the shot is settled, one shot at a time.
Other cleanup and archive commands are dry runs. Use `--execute` only after the owner approves that plan.
Never delete render folders, bundles or links by hand.

## Build and review

Use deterministic seeds, frame-based timing, portable paths and declared inputs.
Keep production-specific geometry and art choices with their scene.
Keep colors scene-linear through shading. Apply the chosen view transform once.
Preserve lossless frames for delivery. Protect expensive sequences with `--resume`.
Use original or documented, commercially cleared assets including fonts and audio.
Keep source reproducible from a clean checkout and documented dependencies.

Make visuals look better. Inspect actual rendered output and improve weak elements
using your own artistic judgment. Review the sheet, mobile view and full-size frames.
Check physical plausibility, silhouette, focus, reflections, contact and edge highlights.
Check adjacent frames for motion continuity, jitter, denoising smears and clipping.
Compare encoded frames with the source. Describe any limits on visual review.

Run relevant tests after changes. For render integration set
`$env:PARALLAX_INTEGRATION="1"` before running the suite.
Exercise changed paths with real inputs. Distinguish expected warnings from errors.
Update affected docs and skills when measured workflows change.
Hand off the exact commands, artifact paths, results, risks and next authorized step.
Keep `docs/PROJECT-STATE.md` short and current when phase status changes.
