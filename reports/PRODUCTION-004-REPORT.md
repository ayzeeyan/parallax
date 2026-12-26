# Production 004 · The Department of Overthinking

Finished 2026-12-26 by Claude Opus 5.6. 60.0 s, 1,800 frames, 1080x1920, 30 fps, 21 shots, eleven sets, about 104 words. Nothing was pushed or uploaded. Earlier productions are unchanged.

Nobody has watched or heard this film in real time. Comic timing, the voice and the music were judged from frames, code and measurements.

## Files, in `exports/p004/`

| Deliverable | File |
|---|---|
| **Final, captioned** | `004-the-department-of-overthinking-captioned.mp4` (72 MB) |
| Clean master, no captions | `004-the-department-of-overthinking-clean.mp4` |
| Phone-sized copy, 360x640 | `004-the-department-of-overthinking-phone.mp4` |
| Contact sheet, eleven stills, four thumbnails | `004-the-department-of-overthinking-contact-sheet.png`, `stills/`, `thumbnails/` |
| Mix, narration, music and its six parts, effects | `audio/`, 48 kHz WAV |
| Subtitles, including the slips and messages | `004-the-department-of-overthinking.srt` |

Sources: `projects/004-the-department-of-overthinking/`, with [script and alternatives](../projects/004-the-department-of-overthinking/SCRIPT.md), [rights](../projects/004-the-department-of-overthinking/SOURCES.md), [publishing copy](../projects/004-the-department-of-overthinking/PUBLISH.md) and [build commands](../projects/004-the-department-of-overthinking/README.md).

## Main decisions

- **The full stop is the entrance.** The message fills the first frame, then the camera falls through its dot.
- **Common Sense is right.** Its slip says "maybe they're just busy?" and is DENIED. Dinner proves it, and it resigns at the end. DENIED.
- **The dinner is the only daylight.** No score, a fork, a clock in another room, and the thread that explains everything.
- **One theme.** The message chime is two notes. The Department adds three and repeats them in every style until the dinner. Six letter tiles play six notes, and the second row stops two short.
- **Captions** are ivory docket strips and green enamel plates. Slips, stamps and messages are never captioned. "They hate you" is subtitled but not drawn, because the document says it.
- **60 seconds.** At the top of the brief's range. Each shot adds a new joke, and the score is written to these cuts. If retention drops, `letters` (13.5 s) and `joke` (22 s) are the first places to trim.

## Time, measured

| Step | Wall time |
|---|---:|
| **Final 3D, 1,800 frames, `cinema` with `balanced`** | **22.3 min**, scene exports included, 0.74 s a frame |
| Full 540x960 animatic | 5.0 min |
| Score, effects and mix | about 45 s |
| Two final encodes | about 2 min |

The goal was 20 to 25 minutes. Later caption and sound changes re-rendered nothing.

## Checks

| Method | Result |
|---|---|
| Video | 1,800 frames, H.264 High, BT.709, 60.000 s |
| Audio, after AAC | -14.0 LUFS, -1.5 dB true peak, range 5.8 LU |
| Speech | 5.4 to 15.5 dB above the music in the speech band, except "They hate you" at 3.4. A recogniser gets every line from the full mix and from a mono small-speaker simulation. It writes "okayyy" as "okay" |
| Mono | Costs 0.9 dB |
| Motion | Jumps occur only at stamps, lights, messages and tile landings |
| Frames | Two sheets of the whole film, 16 frames at 360 px, consecutive full-size crops of the sign, archive, shaft and press |
| Tests | All 62 repository tests pass with integration on, 8 of them new |

Fixed after review: captions over the clock, the SCENARIO plate and the marquee; "Punctuation analysis" shown twice; missing letters visible too early; music that crowded five lines; and a DENIED stamp with so little mid-range that a phone would have lost the biggest hit in the film. It is now 10 dB stronger there.

## Limits

- Watch it once muted and once with sound. The pauses around DENIED, dinner and "nvm" matter most.
- The Inspector covers part of the third gauge label, THREAT, on some frames.
- FLOORS 41-63 and REQUEST TO SPEAK are small. They are extras.
- Paper and rails in the climax move too fast to inspect frame by frame on a phone. That is intended.
- Placement follows the usual Shorts safe area and was not tested in the app.

## Next

Watch it on a phone. The building can host other messages: sets, clerk and stamp are reusable, and a new story is a timeline and a set of cues.
