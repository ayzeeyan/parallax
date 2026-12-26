# Production 001B · Your Phone Sees the World Upside Down

Finished 2026-12-26 by Claude Opus 5.6. 33.6 s, 1008 frames, 1080x1920, 30 fps, 81 words. Nothing was pushed or uploaded. Production 001 and its exports are unchanged.

**Recommendation: publish 001B.** It asks its question sooner, shows both light paths in one frame, and keeps blacks black on phones. This is an editorial judgement from frames and measurements. Nobody has watched or heard it yet, and no audience data exists.

## Files, in `exports/p001b/`

| Deliverable | File |
|---|---|
| **Final, captioned, with music** | `001b-your-phone-sees-upside-down-captioned.mp4` (49 MB) |
| Clean master, no captions | `001b-your-phone-sees-upside-down-clean.mp4` |
| Captioned, without music | `001b-your-phone-sees-upside-down-no-music.mp4` |
| Phone-sized copy, 360x640 | `001b-your-phone-sees-upside-down-phone.mp4` |
| 001 beside 001B | `comparison-001-and-001b.mp4`. Audio track 1 is 001B, track 2 is 001 |
| Contact sheet, three stills | `...-contact-sheet.png`, `stills/` |
| Music master, stems, narration, effects, both mixes | `audio/`, 48 kHz WAV |
| Subtitles, narration script | `...-upside-down.srt`, `narration.md` |

Titles and description are in the production's `PUBLISH.md`, claims and licences in `SOURCES.md`.

## What changed and why

| | 001 | 001B |
|---|---|---|
| Length, words | 40.0 s, 114 | 33.6 s, 81 |
| Question asked | 9.7 s | 2.8 s |
| Inside the lens | 11.7 s | 8.4 s |
| Light paths | Two separate tours, then a wide view | Follow amber once, then cyan crosses it in one held wide frame |
| Ending | "this video is upside down" | "Your brain just never mentioned it", which leads back into the first line |
| Captions | One centred size | Quiet lead line and a large key line that rack into focus |
| Sound | Bed under narration | Score composed to the cut at 100 bpm |

- **Hook.** Starts moving at once, states the surprise in 2.2 s, and the phone turns to show the contradiction as the narrator says "normal".
- **Mechanism.** The wide frame carries the explanation without sound: labels show TOP landing low and BOTTOM landing high.
- **Eye.** Framed closer, so the iris fills the phone and the plain skin stays at the edge.
- **Type.** Mona Sans, left aligned. Amber and cyan text only name the matching light. Two words turn over, both with the picture.
- **Score.** A four-note motif falls with the amber light. Its exact mirror rises with the cyan light. They meet on one note and trade places where the paths cross, and the harmony opens as the picture appears.
- **Voice.** Eleven Kokoro options were compared by pitch range, pace and recognition confidence. A blend weighted towards am_fenrir, the widest-ranging American voice, with some am_michael and marked sentence stress replaced af_heart.
- **Look.** One subtle LUT deepens blue-black shadows and warms highlights. No blur, glow or grain was added.
- **Encoding.** 001 was encoded for a 2.4 gamma display. Decoded the way phones and browsers show it, its method lifts blacks by about 8 of 255. 001B keeps display values, so dark scenes hold.

## Time, measured

| Step | Wall time |
|---|---:|
| chip, 108 frames | 1007 s |
| path, 324 frames | 1301 s |
| pixels, 162 frames | 1095 s |
| eye, 216 frames | 828 s |
| **New 3D frames, 810, `cinema` with `eco`** | **70.5 min** |
| Score, effects and mixes | about 1.5 min |
| Caption frames | about 1 min |
| Three encodes and all deliverables | 6 min |

The 15 minute target was missed. `eco` rests as long as it works, and another program of the user's was using most of the GPU for part of the time. Pixel frames took about 1.5 s when the GPU was free and 6 to 17 s when it was not. At the `balanced` rates measured for Production 001, the same frames would take roughly 16 minutes. That is an estimate. Reusing `world` and `home` avoided 198 of 1008 frames. Low resolution previews took about 9 minutes more.

## Checks

| Method | Result |
|---|---|
| Automated, video | All four 001B films decode without errors. 1008 frames, H.264 High, BT.709, 33.600 s |
| Automated, audio | -14.0 LUFS, -1.5 dBTP after AAC, no clipped samples, no offset between encoded audio and mix |
| Audio analysis | Speech is 4.5 to 14 dB above the music in the speech band on every line. Mono costs 0.5 dB. The loop seam is smaller than an ordinary sample step |
| Speech recogniser | Every word matches the script, from the full mix and from a mono phone-speaker simulation |
| Frame measurement | No repeated frames. The only jumps are cuts and the shutter blink. Last and first frame differ by 1.1 of 255 |
| Frame inspection | Opening second, every shot, both turning words, captions on bright and dark pictures, 360 px size, clean and captioned |
| Tests | All 41 repository tests pass with integration on, 9 of them new |

Fixed after review: three repeated frames in the reused phone turn, key words that left too soon for a muted viewer, a clipped sensor in the wide frame, music that crowded the voice, and lifted blacks.

## Limits

- Motion, rhythm, voice and music were judged from stills, code and measurements. They need a person with headphones and a phone.
- The voice is still synthetic. The script and pauses are ready for a human recording without new 3D.
- "The paths cross" has the least room over the music, 4.5 dB. Lower `LEVELS` in `post/score.py` if it feels busy.
- Loudness range is only 1.4 LU, because narration runs through most of the film. The score alone has 5.3.
- Fast glass can still shimmer slightly. The turning rows look busy for about three frames.
- Caption placement follows the usual Shorts safe area and was not tested in the app.

## Reusable parts

`studio/captions.py`, `studio/grade.py`, `studio/score.py`, the time maps in `kit/warp.py`, and the [channel identity skill](../.skills/channel-identity/SKILL.md). Commands are in the production [README](../projects/001b-your-phone-sees-upside-down/README.md). Music, voice, captions and grade can all change without rendering 3D.

Next: watch both versions on a phone, muted and with sound, and choose. Production 002 has not been started.
