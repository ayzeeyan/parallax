# Production 003 · How to Move On (99% Complete)

A machine that moves you on, 28 seconds, one message. The first Parallax comedy.

| Path | Holds |
|---|---|
| `kit/story.py` | The one clock. Every moving part as a function of film time. Picture, sound and subtitles import it |
| `kit/machine.py` | The machine, the room, and where every message lands |
| `kit/shots.py` | All cameras. The eleven shot folders only name one of them |
| `script.json timeline.json captions.json` | Words, edit, typography. Editable without 3D |
| `post` | Phone screens, narration, score and mix, captions, assembly, checks |

[Script and endings](SCRIPT.md) · [Rights and references](SOURCES.md) · [Titles and description](PUBLISH.md) · [Report](../../reports/PRODUCTION-003-REPORT.md)

## Build, from the repository root

```powershell
$p = 'projects/003-how-to-move-on'
python $p/post/screens.py                    # phone pictures, inputs of the 3D scene
python $p/post/render.py cinema balanced     # eleven shots, resumable, about 11 minutes. Add shot names to limit it
python $p/post/narrate.py                    # local voice and word times
python $p/post/score.py                      # music, machine, phone, stems and mix. --mix keeps music and effects
python $p/post/check_sound.py --words        # speech clearance, silence, loop, transcription
python $p/post/captions.py                   # label tape and captions.srt
python $p/post/assemble.py                   # captioned and clean films in exports/p003
python $p/post/check_motion.py               # jumps, held frames and flicker
python $p/post/deliver.py                    # stills, thumbnails, sheet, phone copy, stems
python $p/post/endings.py                    # the three endings side by side, draft quality
```

For a draft use `render.py preview performance` and `assemble.py preview`. The score reads tile landings from the log of shot `zero`, so render that shot first.

Every file in `kit` is an input of every shot: changing one re-renders the film. Captions, music, voice and grade do not. `still_from` in the timeline reuses one frame while nothing moves.
