# Production 002 · The Sound of Silence

How active noise cancellation works, in 39.6 seconds. The soundtrack performs the effect that the picture explains.

| Path | Holds |
|---|---|
| `in port inside ear out` | The five shots. `in` and `out` share `kit/room.py` |
| `kit/drone.py` | The one signal behind beads, graph and sound, with the film's noise and copy levels |
| `kit/headset.py` | The headphone: whole, exploded or cut in half |
| `kit/air.py` | Air as beads that ride a pressure wave |
| `script.json timeline.json captions.json endings.json` | Words, edit, typography and unused endings. Editable without 3D |
| `post` | Narration, score and mix, graph, captions, assembly, checks |

[Script](SCRIPT.md) · [Science and rights](SOURCES.md) · [Titles and description](PUBLISH.md) · [Report](../../reports/PRODUCTION-002-REPORT.md)

## Build, from the repository root

```powershell
$p = 'projects/002-noise-cancellation'
python $p/post/render.py cinema balanced     # five shots, resumable. Add shot names to limit it, or use eco
python $p/post/narrate.py                    # local voice and word times
python $p/post/score.py                      # signals, music, effects, stems and mix. --mix keeps music and effects
python $p/post/check_sound.py --words        # cancellation depth, speech clearance, mono, loop, transcription
python $p/post/captions.py                   # captions, graph and captions.srt
python $p/post/assemble.py                   # captioned and clean films in exports/p002
python $p/post/check_motion.py               # jumps, repeats and flicker
python $p/post/endings.py                    # alternative last lines
python $p/post/deliver.py                    # stills, thumbnails, sheet, phone copy, stems
```

For a draft use `render.py preview` and `assemble.py preview`. `post/look.py film out.png 4.6 17.2` composites single moments.

`kit/drone.py` is an input of every shot. Changing its levels re-renders the film. Captions, music, voice and grade do not.
