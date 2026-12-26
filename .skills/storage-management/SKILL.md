---
name: storage-management
description: Forecast, audit, archive and clean up the space a production uses.
---

Read-only unless you add `--execute`. Deleting existing data needs the owner's explicit approval of a named plan.

```powershell
python studio.py storage report                      # by production and class, about 5 s
python studio.py storage report 004                  # one production, with the reason for every class
python studio.py storage estimate 004                # frames, bundles, working peak, free disk
python studio.py storage audit --duplicates          # full inventory in reports/generated/storage, about 1 min
python studio.py storage cleanup --plan balanced     # dry run, writes a manifest
python studio.py storage cleanup --execute <manifest> --confirm <id>
python studio.py storage archive 004                 # dry run. Add --execute to write masters
```

## Life of a production

1. **Active.** The default for a new production. Its current frames, drafts and links are held. Superseded renders and
   bundles may go once they are an hour old.
2. **Review.** Films are exported. Set `"<folder>": "review"` in `config/storage.json`. Balanced cleanup now also releases
   previews, bundles, caption plates and draft cuts. Finished frames stay, so an edit needs no rendering.
3. **Approved.** Only the owner decides this, after watching. Run `storage archive <id> --execute`, set `"approved"`, then
   `cleanup --plan aggressive` may release finished frames, but only those with a verified master.

After step 3, `post/assemble.py` needs its frames again: `post/render.py cinema` recreates them from source, 11 to 22 minutes measured for 002 to 004.
For stills or a quick recut, read the master: `ffmpeg -i masters/<id>/<key>.mkv -pix_fmt rgb48be frames/%06d.png`.
Extracted frames do not pass `--resume`, which checks the original bytes.

## Rules worth knowing

- **Hard links.** `film/` and `draft-film/` hold second names for frames in job folders. Explorer counts both. Space returns only
  when every name goes, so never clean by hand from one side.
- **Bundles.** `post/captions.py` and 003's `score.py` read `bundles/*/export.log`. Never delete whole bundle folders. Cleanup removes
  `scene.json` and `*.bin` and keeps the log.
- **Frame keys.** Editing `studio/prism.py`, `studio/prism_export.py`, `studio/prism/src`, `studio/blender.py` or shared kits supersedes
  every frame that uses them. Batch such edits, and commit before a long render, so the source of each frame stays recoverable.
- **Uncertain files** are kept for good until a rule in `studio/storage.py` names them. Add the rule with a test.
- Keep anything special with a pattern under `preserve` in `config/storage.json`.
- Test deletion only in `tests/test_storage.py` fixtures.
