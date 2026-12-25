# Your Phone Sees Everything Upside Down · narration

Clean read for a voice artist or another synthesiser. 111 words, 40.0 s film. Natural, curious, unhurried. Leave the pauses to the edit.

| In (s) | File | Line |
|---:|---|---|
| 0.20 | see.wav | This is what your phone's camera actually sees. |
| 2.90 | every.wav | Every photo you've ever taken started upside down. |
| 6.20 | world.wav | But the world's the right way up. And so is your screen. |
| 9.70 | between.wav | So what happens in between? |
| 12.10 | stack.wav | Behind this glass is a stack of tiny lenses. |
| 15.50 | top.wav | Light from the top comes in heading down, so it lands at the bottom. |
| 19.40 | bottom.wav | Light from the bottom heads up, and lands at the top. |
| 22.60 | cross.wav | The paths cross, and the whole picture flips. |
| 25.60 | measure.wav | The sensor doesn't mind. It just measures light, pixel by pixel. |
| 29.90 | right.wav | Then your phone puts those pixels the right way up. |
| 34.30 | eyes.wav | And your eyes? Same trick. |
| 36.20 | now.wav | Right now, at the back of your eye, this video is upside down. |

## Replace the voice

1. Save one 48 kHz mono WAV per line, with the names above, in `renders/p001/voice/`. Trim silence at the head.
2. Keep each line shorter than the gap to the next one, or move its start in `timeline.json`.
3. Run `narrate.py --align`, `sound.py`, `captions.py` and `assemble.py` as listed in the README. No 3D frame is rendered again.

Editable data: `script.json` (text), `timeline.json` (starts), `captions.json` (phrases, emphasis, positions), `captions.srt` (generated subtitles).
