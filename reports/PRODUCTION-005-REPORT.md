# Production 005 · The Last 1% of Your Battery

Finished 2026-12-26 by Claude Opus 5.6. 42.3 s, 1,269 frames, 1080x1920, 30 fps, 19 shots, eleven sets, 19 spoken lines. Nothing was pushed or uploaded. Earlier productions are unchanged.

Nobody has watched or heard this film in real time. Comic timing, voices and music were judged from frames, code and measurements.

## Files, in `exports/p005/`

| Deliverable | File |
|---|---|
| **Final, captioned** | `005-the-last-one-percent-captioned.mp4` (55 MB) |
| Clean master, no captions | `005-the-last-one-percent-clean.mp4` |
| Phone copy, 360x640 | `005-the-last-one-percent-phone.mp4` |
| Contact sheet, eleven stills, three thumbnails | `005-the-last-one-percent-contact-sheet.png`, `stills/`, `thumbnails/` |
| Mix, dialogue by character, crowd, music and its seven parts, effects | `audio/`, 48 kHz WAV |
| Subtitles, including on-screen words | `005-the-last-one-percent.srt` |
| Compact frame masters | `masters/p005-*` |

Sources: `projects/005-the-last-one-percent/`, with [script and alternatives](../projects/005-the-last-one-percent/SCRIPT.md), [rights](../projects/005-the-last-one-percent/SOURCES.md), [publishing copy](../projects/005-the-last-one-percent/PUBLISH.md), and [build commands and how to reuse the cast](../projects/005-the-last-one-percent/README.md).

## Main decisions

- **Frame one is the thumbnail.** Gus, a neon 1%, and a cable about to snap. Two other openings were compared and became shots two and three.
- **No narrator.** Gus, Pip and a public address say everything. The story also reads from pictures alone.
- **The charger is played straight.** A cathedral, a choir, no wink. Then a snail.
- **"We can work with that."** Hope makes the game crueller than anger would.
- **One tune** goes from struck steel to choir to toy piano, and DRAGON TRUCK plays over it.
- **Captions** are heavy centred words in the dark part of each picture. Shouts are larger and lean, Pip speaks in copper.
- **42.3 seconds**, slightly past the 32 to 42 target. If retention drops, trim `apps` (9.9 s) first.

## Time, measured

| Step | Wall time |
|---|---:|
| First full `cinema` pass at `balanced` | **17.8 min**, 0.84 s a frame with exports |
| Second full pass, after the mouth fix | 32.6 min |
| Full 540x960 animatic, with sound and checks | about 9 min |
| Two final encodes | about 2 min |

The film was rendered twice. The first pass showed that wide smiles slid off Gus's chin, so the rig was corrected and every frame replaced. The second pass ran slower: in `deal` and `end`, tracing and denoising both took 1.2 to 2.4 times as long. Denoising does not depend on the scene, so the GPU was slower at that time. The reason was not established. `city` ran at its usual speed.

## Checks

| Method | Result |
|---|---|
| Video | 1,269 frames, H.264 High, BT.709, 42.300 s |
| Audio, after AAC | -14.0 LUFS, -1.3 dB peak, range 9.0 LU |
| Speech | 2.7 to 15.7 dB above the music in the speech band where music plays. A recogniser gets every scripted line from the full mix and from a mono small-speaker simulation. Crowd shouts are not reliably recognised |
| Mono | Costs 1.3 dB |
| Motion | Jumps occur only at impacts, lights and app landings. The 22 held frames are the blackouts |
| Frames | Sheets of the whole animatic at 150 px, three frames a second, then 50 finished frames at 440 px across both passes and consecutive crops of the mouth |
| Tests | All 78 repository tests pass with integration on |

Fixed after review: music that hid "Is that... a charger?", the mouth, a faceted light bulb, a caption over Gus's face, and a thumbnail headline touching the game's sign.

## Storage

| | |
|---|---:|
| Verified masters, 19 shots, 12-bit HEVC, worst frame 45.9 dB | 0.31 GB |
| Kept long term: masters, exports, voices and audio | about 1.0 GB, under the 2 GB budget |
| Finished frames, current version | 13.4 GB |
| **On disk now, all versions** | **36.3 GB, above the brief's 20 GB** |

The excess is superseded: about 13 GB is the first `cinema` pass, the rest is mostly drafts. Nothing was deleted, because cleanup needs the owner's approval. One version alone would have peaked at 17.6 GB. The studio total is 183 GB against its 45 GB budget, which it exceeded before this production.

To release space, review `python studio.py storage cleanup --plan balanced` first. It lists every production, not only this one.

## Limits

- Watch it once muted and once with sound. The pauses after SLOW CHARGING and in the final darkness matter most.
- "No. No, no, no" is the least protected line, 2.7 dB above the game. It is meant to be losing.
- The blackout at 38.3 s holds near-black for about a second. On some phones it will look like the video ended. That is the joke, and a risk.
- FULL IN 11 HR 42 MIN and the tally marks are small. They are extras.
- Placement follows the usual Shorts safe area and was not tested in the app.

## Next

Watch it on a phone, then decide on approval and cleanup. The cast is reusable: a new story is a timeline, some cues and new lines.
