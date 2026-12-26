---
name: storage-management
description: Forecast, audit, archive and clean up the space a production uses, and release a production after it is published.
---

## After publishing

```powershell
python studio.py storage finalize 006 --published            # dry run
python studio.py storage finalize 006 --published --apply    # delete
```

Run it only after the owner says the film is public. An export is not a publication. Commit the production first.

It decodes the whole `*-captioned.mp4`, checks that `projects/<slug>` is committed, records the film's checksum in
`projects/<slug>/published.json`, sets the state to `published` and removes the rest. Files written in the last hour are held, so
repeat the command later if it reports some. Commit `published.json` and `config/storage.json` afterwards.

| Kept | Removed |
|---|---|
| Final captioned MP4, subtitles, thumbnails | Clean, phone and draft cuts, stills, sheets, alternate endings |
| Source, assets, kits, scripts and copy in `projects/` | Every frame of every version, bundles, masters |
| Voice takes and word timing in `renders/<id>/voice` | Stems, mixes, caption plates, review images |
| Render plans, timings and `export.log` | Frame stamps and job logs |

Editing a published film later: `post/render.py cinema`, then `post/score.py`, `captions.py` and `assemble.py`. `assemble.py` writes over
`exports/<id>`, so copy the published film first if it must survive.

## States, in `config/storage.json`

| State | Meaning | What cleanup may take |
|---|---|---|
| `active` | Default. In development | Superseded versions and unfinished frames |
| `completed` | The final export is verified | Also previews, bundles, plates, drafts. Finished frames only once `storage archive` has a verified master |
| `published` | The owner confirmed publication. Set by `finalize` | Everything in the right column above |
| `retired` | A benchmark or showcase with its results recorded | The same, without a final film. `preserve` lists its reference pictures |

## Commands

```powershell
python studio.py storage report                      # by production and class
python studio.py storage report 004                  # one production, with the reason for every class
python studio.py storage estimate 004                # frames, bundles, working peak, free disk
python studio.py storage audit --duplicates          # full inventory in reports/generated/storage
python studio.py storage cleanup --plan balanced     # dry run, writes a manifest
python studio.py storage cleanup --execute <manifest> --confirm <id>
python studio.py storage archive 004                 # dry run. Add --execute to write masters
```

`cleanup --execute` needs the owner's approval of that plan.

## What happens by itself

After each `render`, superseded frames and bundles of the same production are removed when their source is in Git history, they are an
hour old and no report cites them. **Commit before a long render**, so its versions can retire. Versions whose source was never committed
stay until publication, because nothing can recreate them. Turn it off with `"auto_retire": false`.

## Rules worth knowing

- **Hard links.** `film/` and `draft-film/` hold second names for frames in job folders. Explorer counts both. Space returns only
  when every name goes, so never clean by hand from one side.
- **Bundles.** `post/captions.py` and 003's `score.py` read `bundles/*/export.log`. Never delete whole bundle folders.
- **Frame keys.** Editing `studio/prism.py`, `studio/prism_export.py`, `studio/prism/src`, `studio/blender.py` or shared kits supersedes
  every frame that uses them. Batch such edits.
- **Masters.** `ffmpeg -i masters/<id>/<key>.mkv -pix_fmt rgb48be frames/%06d.png` extracts frames. They do not pass `--resume`.
- **Uncertain files** are kept until a rule in `studio/storage.py` names them. Add the rule with a test.
- Test deletion only in `tests/test_storage.py` fixtures.
