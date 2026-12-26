# Production 003 · How to Move On (99% Complete)

Finished 2026-12-26 by Claude Opus 5.6. 28.0 s, 840 frames, 1080x1920, 30 fps, 37 words. Nothing was pushed or uploaded. Productions 001, 001B and 002 are unchanged.

Nobody has watched or heard this film. Whether it is funny, and whether the music is moving, are judgements from frames, code and measurements.

## Files, in `exports/p003/`

| Deliverable | File |
|---|---|
| **Final, captioned** | `003-how-to-move-on-captioned.mp4` (38 MB) |
| Clean master, no captions | `003-how-to-move-on-clean.mp4` |
| Phone-sized copy, 360x640 | `003-how-to-move-on-phone.mp4` |
| Contact sheet, six stills, three thumbnails | `003-how-to-move-on-contact-sheet.png`, `stills/`, `thumbnails/` |
| Three endings side by side, silent draft | `alternate-endings/film-wrong-chat-quiet.mp4` |
| Mix, narration, machine, phone, music and its five parts | `audio/`, 48 kHz WAV |
| Subtitles, including the message | `003-how-to-move-on.srt` |

Sources: `projects/003-how-to-move-on/`, with [script and endings](../projects/003-how-to-move-on/SCRIPT.md), [rights](../projects/003-how-to-move-on/SOURCES.md), [publishing copy](../projects/003-how-to-move-on/PUBLISH.md) and [build commands](../projects/003-how-to-move-on/README.md).

## Main decisions

- **One object.** An ivory enamel and brass machine with a counter, an iris over their profile, a shutter for old messages, a dial for your song and a glass heart. It is one model in every shot, driven by one clock.
- **The message completes the music.** The tune climbs for four bars and stops one note short. The phone's chime is that note.
- **Silence.** 2.6 s pass between the buzz and the next word. The mix falls to -64 dB, a quiet room and not a dropout. The picture holds completely still.
- **The attempt.** The counter creeps until it all but reads 100 while the narrator says "We're fine". It never arrives. A test guards that.
- **The collapse** is the same recording wound backwards, with one click for each of the 99 percent and a sound for each message that lands.
- **The last joke.** A hatch marked SELF-CONTROL has been visible since the first frame. A brass finger comes out of it and replies "heyyy". Then: Seen.
- **Captions** are printed label tape, readable on ivory, brass and red alike. The message is never captioned.
- **Voice.** Sixteen Kokoro options were compared by pitch range, pace and recognition confidence. af_heart with some af_bella was chosen for its low, dry range and because it is the model's best-graded voice. That is a reasoned guess, not a listening test.

## Time, measured

| Step | Wall time |
|---|---:|
| **Final 3D, 788 new frames, `cinema` with `balanced`** | **11.2 min**, scene exports included |
| Full 540x960 animatic | 4.4 min |
| Three endings at preview and draft size | about 1 min |
| Score, effects and mix | about 20 s |
| Two final encodes | about 1 min |

Typical frame 0.77 s. The 15 minute target was met. 52 held frames after the message reuse one render.

## Checks

| Method | Result |
|---|---|
| Automated, video | 840 frames, H.264 High, BT.709, 28.000 s |
| Automated, audio | -14.0 LUFS, -1.4 dB true peak after AAC, no offset between encoded audio and mix |
| Speech | 5.8 to 8.1 dB above the music in the speech band while music plays. A recogniser gets every word, from the full mix and from a mono small-speaker simulation |
| Mono | Costs 0.5 dB |
| Frame measurement | No unplanned jumps. The only held frames are the stillness |
| Flicker | Mean change of 1.1 and 0.6 of 255 against a 96-sample render, in one moving close-up and one slow one. Not comparable with the Phase 0E score, which used other windows |
| Frame inspection | Every shot, consecutive full-size encoded frames of counter, iris, burst and finger, 360 px copy |
| Tests | All 54 repository tests pass with integration on, 5 of them new |

Fixed after review: captions over the heart, a window frame that shaded the machine, music that crowded the voice, "completely" cut too early, "Yeah" heard as "Yes", and a final phone too low for the Shorts interface.

## Limits

- Comic timing, voice and music need a person. Watch it once muted and once with sound.
- "One more percent" has the least room over the music, 5.8 dB. Adjust `RIDE` in `post/score.py`.
- The jump from 00 % back to 99 % is a hard cut. The music and the last line lead into it, the picture does not.
- "Seen" is small. It is a bonus for people who notice.
- At full speed the units drum shows a stepped blur from 12 samples. It lasts under three seconds.
- Messages pass through each other in the air during the burst. They land clear of one another.
- Placement follows the usual Shorts safe area and was not tested in the app.

## Next

Watch it on a phone. If the joke lands, the machine is reusable: only `kit/story.py` decides what happens to it.
