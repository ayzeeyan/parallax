# Production 001 · Your Phone Sees Everything Upside Down

A 40 second vertical film, 1080x1920 at 30 fps. It opens on an upside-down picture, finds out why, and ends inside the viewer's eye on its own first frame.

| Folder | Holds |
|---|---|
| `chip world path pixels home eye` | One Prism scene per shot, in film order |
| `photo` | The scene behind `assets/photo.png`, the picture used in every shot |
| `kit` | Shared Blender helpers and the lighthouse |
| `post` | Narration, sound, captions, assembly and review |
| `script.json timeline.json captions.json` | Everything editable without touching 3D |

[Script](SCRIPT.md) · [Science and rights](SOURCES.md) · [Titles and description](PUBLISH.md) · [Report](../../reports/PRODUCTION-001-REPORT.md)

## Build, from the repository root

```powershell
$p = 'projects/001-your-phone-sees-upside-down'
python $p/post/render.py cinema balanced     # all six shots, resumable. Add shot names to limit it
python $p/post/narrate.py                    # local voice and word times
python $p/post/sound.py                      # stems and mix in renders/p001/audio
python $p/post/captions.py                   # caption frames and captions.srt
python $p/post/assemble.py cinema            # clean and captioned films in exports/p001
python $p/post/deliver.py                    # stills, stems, contact sheet and phone preview
```

- Use `render.py preview performance` and `assemble.py preview` for a fast draft.
- After editing only words, colours or positions: `captions.py`, then `assemble.py cinema --captions-only`.
- Label positions come from the export log of `p001-path`, so render that shot before the captions.
- Voice needs `kokoro-onnx`, `faster-whisper`, `soundfile` and `scipy`, plus the Kokoro v1.0 files in `~/.cache/kokoro`.
- To rebuild the photograph: `python studio.py render p001-photo --engine prism --profile hero --size 1200x1600 --samples 96 --frame 1`, then convert it to 8-bit RGB as `assets/photo.png`. This invalidates every shot.
- Editing `kit/stage.py` or a shot's scene invalidates finished frames of the shots that use it.
