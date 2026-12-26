# Production 004 · The Department of Overthinking

What happens inside an overthinker who receives "okay." One minute, 21 shots, eleven sets.

| Path | Holds |
|---|---|
| `timeline.json` | The edit: shots, voice starts, music ride. Changing it re-renders nothing |
| `<shot>/cue.json` | Everything that happens in one shot, in shot seconds: set, moments, looks, camera |
| `kit/set_*.py` | The sets. One set serves several shots through its mode |
| `kit/world.py` | Materials, signs, gauges, stamps, papers, and the Inspector |
| `kit/motion.py` | Easing, overshoot, pulses. No Blender |
| `script.json captions.json` | Words and typography |
| `post` | Scaffold, render, voice, score, captions, assembly, checks, delivery |

[Script and alternatives](SCRIPT.md) · [Rights](SOURCES.md) · [Titles and description](PUBLISH.md) · [Report](../../reports/PRODUCTION-004-REPORT.md)

## Build, from the repository root

```powershell
$p = 'projects/004-the-department-of-overthinking'
python $p/post/scaffold.py                   # project.json and scene.py of every shot, from the timeline and cues
python $p/post/render.py cinema balanced     # 21 shots, resumable. Add shot names to limit it
python $p/post/narrate.py                    # local voice and word times
python $p/post/score.py                      # music, building, phone, stems and mix. --mix keeps music and effects
python $p/post/check_sound.py --words        # loudness by passage, speech clearance, transcription
python $p/post/captions.py                   # docket strips and captions.srt
python $p/post/assemble.py                   # captioned and clean films in exports/p004
python $p/post/check_motion.py               # jumps, held frames and flicker
python $p/post/deliver.py                    # stills, thumbnails, sheet, phone copy, stems
```

For a draft use `render.py preview performance` and `assemble.py preview`, about six minutes together.

A shot depends on its own cue, its set and the shared kit. Retiming one gag renders one shot. Effects read the same cues, so they follow. Music is written in film seconds: if a cut moves, move its bars in `post/score.py`.
