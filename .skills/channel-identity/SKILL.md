---
name: channel-identity
description: Apply the Parallax caption, colour, music and mix system to an episode.
---

First used in `projects/001b-your-phone-sees-upside-down`, which is the working example for every part below.

## Edit clock

Fix the tempo with the edit. At 100 bpm and 30 fps a beat is 18 frames, so cuts can fall on beats exactly.
Keep voice starts and shots in `timeline.json`, and scene timing in a separate file. Only the second is a scene input.
For films with many sets, give each shot its own `cue.json` in shot seconds, as in `projects/004-the-department-of-overthinking`.
Then a retimed gag re-renders one shot, and the effects track reads the same cues.
`kit/warp.py` replays a finished scene on a new clock with correct motion blur, or picks existing frames.

## Captions, `studio/captions.py`

- Mona Sans (SIL OFL 1.1). A quiet lead line at 66 px and one key line up to 132 px, left aligned in x 84–876.
- Slots: `upper` starts at y 300, `lower` at 1250. Move a phrase with `y` when it would cover the mechanism.
- Prefer `captions.CLEAN`, from Production 002: words arrive sharp and settle. The default `STYLE` racks them into focus, as in 001B.
- `hold` keeps a phrase while the next arrives. `wdth` and `leading` tune single rows.
- Amber and cyan text only names the matching light path, or that episode's two opposing things.
- `turn` flips a word when the subject flips. Use it once or twice in a film, never as decoration.
- Phrases must use every spoken word in order. A mismatch stops the build.

- Another look can keep the timing and replace the drawing. `projects/003-how-to-move-on/post/captions.py` prints label tape
  from the same layout, for pictures too bright for white type.
- When a sign or document already shows the spoken words, mark the phrase `"silent"` (Production 004): subtitled, not drawn.
- Never caption a surprise the picture is about to deliver. Put it in the subtitles at its own moment.

## Look, `studio/grade.py`

One LUT on finished frames before captions. No grain, blur or glow is added in post. Regrade by re-encoding only.
Encode with `media.TO_WEB`. `TO_709` targets a 2.4 gamma display and looks milky on phones and in browsers.
Inspect encoded frames with a plain decode, because that is what viewers see.

## Score, `studio/score.py`

- Instruments and mastering without samples. Everything is circular, so the soundtrack loops by construction.
- Channel motif: A F# E D falling, and its mirror B D E F# rising. They meet on E and trade places. Each episode
  writes its own harmony, rhythm and use of the motif. Keep the four-note shape.
- Tie notes to picture events. Give the main discovery one bar where the harmony opens.
- `duck` clears 350 Hz to 5 kHz under speech. Aim for at least 6 dB of clearance per line in `post/check_sound.py`.
- Master at -14 LUFS with the encoded true peak below -1 dBTP. Measure again after AAC.
- When sound is the subject, build picture and sound from one function. See `kit/drone.py` in Production 002.
- Check single hits through the small-speaker filter too. The stamp in Production 004 was the loudest event in the mix and
  nearly vanished on a phone until it had content between 400 Hz and 3 kHz.
- Plan silence. Continuous narration left 001B with a loudness range of 1.4 LU.

These checks are measurements. Nobody has judged the sound or the motion by ear or eye until a person plays the film.
