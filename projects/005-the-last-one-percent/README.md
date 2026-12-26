# Production 005 · The Last 1% of Your Battery

A maintenance crew inside a phone tries to survive its owner. 42.3 s, 19 shots, eleven sets.

| Path | Holds |
|---|---|
| `timeline.json` | The edit: shots, off-screen lines, music ride, line levels. Changing it re-renders nothing |
| `<shot>/cue.json` | Everything in one shot, in shot seconds: poses, looks, lines on camera, lights, camera |
| `kit/robot.py` | **The cast.** Reusable rig with three builds: `gus`, `dot`, `pip` |
| `kit/cell.py` | Materials, battery sign, sparks, light shafts, pipes, skyline |
| `kit/place_*.py kit/film.py` | The sets, and the scene builder that reads a cue |
| `script.json voice/ captions.json` | Words, mouth shapes taken from the voices, typography |
| `post` | Scaffold, render, voice, players, score, captions, assembly, checks, delivery |

[Script and alternatives](SCRIPT.md) · [Rights](SOURCES.md) · [Titles and description](PUBLISH.md) · [Report](../../reports/PRODUCTION-005-REPORT.md)

## Build, from the repository root

```powershell
$p = 'projects/005-the-last-one-percent'
python $p/post/narrate.py                    # local voices, word times, mouth shapes
python $p/post/scaffold.py                   # project.json and scene.py of every shot
python $p/post/render.py cinema balanced     # 19 shots, resumable. Add shot names to limit it
python $p/post/score.py                      # music, effects, cast, stems, mix. --mix keeps music and effects
python $p/post/check_sound.py --words        # loudness by passage, speech clearance, transcription
python $p/post/captions.py                   # captions and captions.srt
python $p/post/assemble.py                   # captioned and clean films in exports/p005
python $p/post/check_motion.py               # jumps, held frames and flicker
python $p/post/deliver.py                    # stills, thumbnails, sheet, phone copy, stems
```

For a draft use `render.py preview performance` and `assemble.py preview`, about seven minutes together.

## Using the cast again

`Robot(materials, "gus", name="Gus", says=[...])` makes a character. `pose(frame, seconds, ...)` takes a position, crouch, lean, head, gaze, eyelids, hands and mouth for one frame. Feet and hands are solved with two-bone IK, so planted feet stay planted. A track is `[[start, value, seconds, overshoot], ...]`. `says` places a line, and the mouth follows `voice/<line>.json`.

A new line re-renders only the shot that speaks it. Music is written against shot starts, so it follows small retimes. Check the phrase after a large one.
