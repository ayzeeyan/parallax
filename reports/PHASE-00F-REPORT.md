# Phase 0F · Storage

2026-12-26, Claude Opus 5.6. The audit was read-only. No existing production data was deleted, moved or recompressed, and nothing was pushed. Test encodes and re-renders went to a temporary folder outside the project.

## Answer

The project holds **146.7 GB**. Explorer shows **232.8 GB** (217 GiB), because each finished frame has two or three names: one in its job folder and hard links in `film/` and `draft-film/`. No junctions, symbolic links or sparse files were found, and no link leads outside the project.

| Where it goes | GB |
|---|---:|
| Finished `cinema` frames, current source | 67.2 |
| Superseded renders, every profile | 41.1 |
| Prism scene bundles | 18.0 |
| Current `swift`, `preview` and other working or partial frames | 8.1 |
| Frozen benchmarks and phase 0C studies | 6.1 |
| Exports | 2.3 |
| Voice, stems and mixes | 1.1 |
| Caption plates | 0.9 |
| Rust and Node builds | 1.2 |
| Review images, records, source and the rest | 0.8 |

By production: optical 30.1, 001 28.6, 002 27.5, 004 26.2, 003 14.2, 001B 14.1, everything else 6.1. A shared file is counted once.

By class: reproducible 92.1, obsolete 44.1, essential 7.8, final deliverables 2.3, uncertain 0.3. Identical copies account for 17.7 GB inside those classes, 11.1 of it between versions of the same scene bundle.

## Why it grew

1. **Grain at 16 bits barely compresses.** A 1080x1920 frame is 12.4 MB raw and about 10.8 MB as Prism's fast PNG. That is 13 GB for 40 seconds.
2. **A source edit makes a new folder and leaves the old one.** Keys do their job, but nothing retired the losers. The showcase kept three full `cinema` and three full `swift` versions.
3. **Bundles keep three versions per shot**, each with full copies of images and deforming meshes, up to 0.9 GB each.
4. **`draft-film` links kept superseded previews alive** after their shots changed.

Git is 3 MB and not a factor.

## Can the frames be recreated?

Yes for everything current. Two frames from each of four shots were rendered again from source. Four were identical byte for byte. The other four, each the first frame after a process start, differed by at most 149 of 65,535 levels, under one 8-bit step (85 to 91 dB).

- 21.6 GB of superseded renders came from source that was never committed. They cannot be recreated exactly. All are replaced versions, none is used by a finished film.
- `prescription.json` has CRLF endings here and LF in Git. Keys hash the working file, so **a fresh clone gets new keys and would not reuse existing frames**, although it renders the same picture. The file was left alone, because normalising it would supersede every finished frame.

## Plans

| | Conservative | Balanced | Aggressive |
|---|---:|---:|---:|
| Recovered now | 11.3 GB | 59.6 GB | 67.4 GB |
| Recovered after approval and masters | 11.3 GB | 59.6 GB | 134.6 GB |
| Project afterwards | 135.3 GB | 87.1 GB | 14.6 GB, with 2.6 GB of masters |
| To regenerate everything current | 1 min of builds | 6 min of frames, 53 scene exports of 5 to 80 s | 2.5 h of frames plus those exports |
| Risk | Very low | Low | Medium |

**Conservative.** `renders/*/bundles/*` data of superseded source (10.8 GB), `tools/phase00c` and `phase00d` builds and `node_modules` (0.56), `renders/*.part.png` (0.02), Python and Ruff caches. Lost: nothing in use. The phase 0C study tools need `cargo build` and `npm ci`, which downloads packages.

**Balanced** adds superseded `cinema`, `swift`, `preview`, `draft`, `hero` and phase 0D control frames (33.2), `draft-film` links, which are second names for some of those frames and add no space, current working renders (6.8), current bundle data (7.2), `renders/p00*/captions` (0.9) and draft cuts (0.1). Lost: earlier versions as frames. Every finished frame, export, stem, voice line, frozen benchmark and cited comparison stays, so caption, sound and grade edits still need no rendering. Captions are redrawn by `post/captions.py`.

**Aggressive** adds the two superseded optical versions cited in reports (7.9; their films stay in `exports/optical`) and, per production, finished frames with `film/` (67.2). The last group is held until the owner marks the production `approved` and a verified master exists. Lost: instant re-assembly. Later edits first render the film again, 11 to 22 minutes measured for 002 to 004, or work from the master.

Exact paths for each plan are in its manifest, `reports/generated/storage/cleanup-<plan>-<id>.json`.

**Recommendation: Balanced now, then Aggressive one production at a time after it has been watched and approved.** Productions 001 to 004 still await human playback, so their finished frames are worth keeping until then. Balanced alone does not reach the 45 GB goal.

## Masters

`storage archive` checks every source checksum, encodes one file per shot, compares every frame, then records it. It never touches the frames.

| Codec | Size | Quality |
|---|---:|---|
| PNG now | 10.8 MB a frame | exact |
| `lossless`, FFV1 16-bit | 5.3 to 6.3 MB | exact, proven by per-frame checksum |
| `master`, HEVC 4:4:4 12-bit CRF 4 | 0.3 to 0.5 MB, 1.1 for the hardest shot | worst frame 45 dB or refused |

All of 004 became 0.53 GB (worst frame 47.0 dB) in 4 minutes. 002 became 0.64 GB. Its bead shot fell to 43.0 dB, so the encoder now retries such shots at CRF 1: 45.6 dB, 0.48 GB for that shot. At full size and with differences amplified 16 times, only grain differs.

## Preventing growth

| Idea | Decision |
|---|---|
| Disk check before rendering | **Done.** Stops a render that would leave under 20 GB. One disk query |
| Retire superseded versions and previews | **Done** as a cleanup rule, by hand and with a manifest. Automatic deletion was rejected |
| Archive after delivery, in separate chunks per shot | **Done**, one verified file per shot |
| Selected frames for debugging | **Done.** `preserve` patterns. Reports that cite a key protect it |
| FFV1 as the working format | Halves frames losslessly, but resume, checks and post scripts read PNG. Worth doing with the next renderer change |
| Direct FFmpeg encoding from the renderer | Rejected. A driver reset would cost a chunk instead of a frame |
| Slower PNG compression | Rejected. Saves about 12% |
| Shared store for bundle images and meshes | Saves up to 11 GB today. Needs `studio/prism.py`, which is in every frame key. Do it with the next renderer change |
| Reuse geometry between productions | Already shared as source. Stored results are the bundles above |

## Targets

| Target | Evidence |
|---|---|
| Under 2 GB per completed Short | Met after Aggressive: 0.9 to 1.7 GB with master, exports and audio |
| Under 15 GB working | Met up to about 30 s. A 40 s Short needs about 18 GB and 004 needed 25. FFV1 working frames would meet it for 40 s |
| Under 45 GB for the studio | 14.6 GB after Aggressive. Balanced gives 87 GB |

## Implementation

`studio/storage.py`, `config/storage.json`, a one-line disk check in `studio/core.py`, and the `storage` command. [How to use it](../.skills/storage-management/SKILL.md).

Deletion needs a manifest and its id. It then classifies the project again, skips anything changed, recent, incomplete, unrecognised or linked from elsewhere, refuses while Blender, Prism or FFmpeg runs, holds the render lock, rejects links and junctions in any part of a path, and writes a journal. Render plans, timings and checksums are kept.

77 tests pass with integration on, 15 of them new. Deletion ran only in temporary fixture projects. The classifier was compared with the pipeline's own keys for 265 render folders: 253 agree, and the other 12 are test renders it keeps although today's settings would not produce them. The existing frames of `p004-ask` and `p002-ear` still verify after the change to `core.py`.

## Limits

- Cleanup has not run on real data. Sizes are file lengths, within 0.1% of allocated space.
- Reproduction was sampled on eight frames with today's driver, Blender 5.3.1 and Prism build. An update can change pixels slightly.
- Regeneration times come from recorded frame timings.
- 0.3 GB stays uncertain and is never removed: caption tests in `p002/endings`, `review/` and `tmp/` folders, early files in the root of `renders/`.
- The brief says not to start Production 004. It was already finished before this phase and was not changed.

## Next

The owner chooses a plan. Then write a fresh manifest with `storage cleanup --plan <plan>` and apply it.
