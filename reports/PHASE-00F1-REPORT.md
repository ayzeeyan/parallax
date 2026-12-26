# Phase 0F.1 · Cleanup after publication

2026-12-27, Claude Opus 5.6. The owner confirmed that 001, 001B, 002, 003, 004 and 005 are published and authorized deletion of their generated files, including versions whose source was never committed. Nothing was pushed or uploaded.

## Result

| | Before | After |
|---|---:|---:|
| Project on disk, linked files counted once | 182.96 GB | 1.40 GB |
| Files | 77,869 | 4,945 |
| Free on the disk | 302.96 GB | 484.68 GB |

**181.6 GB recovered** by file size. The disk reports 181.7 GB more free space.

| Production | Kept outside source |
|---|---:|
| 001 | 98 MB |
| 001B | 53 MB |
| 002 | 120 MB |
| 003 | 46 MB |
| 004 | 86 MB |
| 005 | 66 MB |

Largest that remain: the compiled Prism renderer 591 MB, the six films 398 MB, frozen benchmark submissions 124 MB, optical stills 66 MB, cleanup journals and manifests 60 MB.

## Kept

- One captioned MP4 per Short, unchanged, in `exports/<id>/`. Each decodes fully, picture and sound. Size, frame count and checksum are in `projects/<slug>/published.json`.
- Subtitles, thumbnails, voice takes, word timing, render plans, timings and bundle export logs.
- All tracked source, kits, assets and tools, and the compiled renderer.
- From the benchmarks: both submissions, the current optical film and stills, Phase 0C review pictures and measurements, Phase 0D review pictures and Three.js frames.

## Lost for good

- Old versions whose source was never committed.
- Instant re-assembly. `post/assemble.py` and `post/deliver.py` need `post/render.py cinema` and `post/score.py` first.
- `tools/phase00c` and `tools/phase00d` comparisons need their frames rendered again, and `npm ci` or `cargo build` in their folders. Older reports still name files that are gone.

## New behaviour

- `storage finalize <id> --published --apply` verifies the film and committed source, then cleans one production. A dry run without `--apply`, refused without `--published`.
- States are `active`, `completed`, `published` and `retired`. `review` and `approved` are gone.
- After each render, superseded versions retire if Git holds their source, they are an hour old and no report cites them. Phase 0F rejected automatic deletion. It is limited here to what a commit can recreate, and uses the same checks as a manual cleanup.
- Budgets are 250 MB per published Short and 15 GB for the studio.

All deletion went through `storage.execute`, with a journal per run in `reports/generated/storage/`. The one-hour quiet window was respected, so the last 14 GB of 005 was removed later than the rest.

## Verification

- 83 tests pass with integration on, including live Blender and Prism renders.
- All 985 declared production inputs exist. The caption layout of 001B to 005 still loads from the kept voices and logs. 001 has no such check and was not tried.
- `p005-sign` and `p005-city` were rendered again before their originals went: same keys, 70 dB or better against the originals. `p002-ear` also renders.
- Full re-assembly of a published film was not tried.

## Uncertain, kept

Hand-written scraps with no rule, a few kilobytes: `renders/p001/tmp/*.py`, `renders/p004/{review,sheet,try}.py` and `msg*.txt`, `renders/phase00c/trace.py` and `review/index.html`, `renders/job.json`. `studio/grain.py` is untracked, unused, and was left as found.
