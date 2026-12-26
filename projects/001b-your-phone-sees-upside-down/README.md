# Production 001B · Your Phone Sees the World Upside Down

A 33.6 second alternative cut of Production 001. Four shots are staged or timed again, two reuse finished 001 frames. Production 001 itself is unchanged and is an input.

| Path | Holds |
|---|---|
| `chip path pixels eye` | The new shots. `path` has new staging, the others replay the 001 scene on a new clock |
| `kit` | `clock.json` time maps, `warp.py`, `original.py` |
| `script.json timeline.json captions.json` | Words, edit and typography. Editable without 3D |
| `post/score.py` | The composition, sound design and mix |
| `post/edit.py` | The shared edit clock. `reuse` in `timeline.json` times the two reused shots |
| `assets` | Mona Sans and its licence |

[Script](SCRIPT.md) · [Science and rights](SOURCES.md) · [Titles and description](PUBLISH.md) · [Report](../../reports/PRODUCTION-001B-REPORT.md)

## Build, from the repository root

Needs the finished cinema frames of `p001-world` and `p001-home`. On a clean checkout run `001/post/render.py` for those two first.

```powershell
$p = 'projects/001b-your-phone-sees-upside-down'
python $p/post/render.py cinema eco          # four shots, resumable. Add shot names to limit it
python $p/post/narrate.py                    # local voice and word times
python $p/post/score.py                      # music, effects, stems and mixes
python $p/post/check_sound.py --words        # speech clearance, mono, loop, transcription
python $p/post/captions.py                   # caption frames and captions.srt
python $p/post/assemble.py                   # captioned, clean and no-music films in exports/p001b
python $p/post/deliver.py                    # stills, sheet, phone copy, comparison, stems
```

| Change | Rerun |
|---|---|
| Music notes, levels, effects | `score.py`, `assemble.py` |
| Mix only | `score.py --mix`, `assemble.py` |
| Caption words, sizes, places | `captions.py`, `assemble.py --captions-only` |
| Voice line or its start | `narrate.py`, then everything below it. No 3D |
| `kit/clock.json` | `render.py` for the changed shots |

`kit/clock.json` still lists `world` and `home`. Those two entries are not used, and removing them would invalidate finished frames.

`post/check_motion.py` lists jumps, repeats and flicker. `post/look.py film out.png 4.6 17.2` composites single moments in a second or two.
