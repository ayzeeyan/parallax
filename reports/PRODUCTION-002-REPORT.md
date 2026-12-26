# Production 002 · The Sound of Silence

Finished 2026-12-26 by Claude Opus 5.6. 39.6 s, 1188 frames, 1080x1920, 30 fps, 75 words. Nothing was pushed or uploaded. Productions 001 and 001B are unchanged.

Nobody has watched or heard this film. Every statement about how it looks or sounds comes from frames, code and measurements.

## Files, in `exports/p002/`

| Deliverable | File |
|---|---|
| **Final, captioned** | `002-noise-cancellation-captioned.mp4` (107 MB) |
| Clean master, no captions or graph | `002-noise-cancellation-clean.mp4` |
| Phone-sized copy, 360x640 | `002-noise-cancellation-phone.mp4` |
| Contact sheet, five stills, three thumbnails | `002-noise-cancellation-contact-sheet.png`, `stills/`, `thumbnails/` |
| Other endings, last 7.6 s, 720x1280 | `alternate-endings/made-it.mp4`, `alternate-endings/the-moment-it-stops.mp4` |
| Mix, narration, music, effects, clap, noise, anti-noise, music stems | `audio/`, 48 kHz WAV |
| Demonstration alone: noise, copy, both | `audio/noise-demonstration.wav` |
| Subtitles | `002-noise-cancellation.srt` |

Sources: `projects/002-noise-cancellation/`, with [script](../projects/002-noise-cancellation/SCRIPT.md), [science](../projects/002-noise-cancellation/SOURCES.md), [publishing copy](../projects/002-noise-cancellation/PUBLISH.md) and [build commands](../projects/002-noise-cancellation/README.md).

## Creative decisions

- **The soundtrack does the experiment.** The drone fades at 0:03 and again at 0:24 because its reversed copy is added. No volume is turned down. One function moves the beads, draws the graph and makes the sound.
- **The copy is heard alone.** It is about as loud as the noise. That makes the drop that follows mean something.
- **Trick, method, trick again.** The last shot is the first in reverse, out of the quiet cup and back to the opening frame.
- **Air is matter, not a ribbon.** Thin slices of beads crowd and open along the direction of travel. Amber is noise, cyan the copy, pearl what is left.
- **Hero images.** The lit ear cup at 0:04, the voice coil at 0:17, and the storm outside with still air inside at 0:30, which is the recommended thumbnail.
- **Score.** The channel motif falls with the noise, its mirror rises with the copy. Music leaves completely for the experiment.

## Ending

Three were written and voiced. "This silence? Your headphones made it." repeats the hook. "And the moment its opposite stops..." loops neatly but leaves a thought open. **"The rumble never left. It just met its opposite."** was chosen: it is new, true and complete. After the last word come about 1.4 s in which music fades and the picture settles, then the copy switches off and the noise is simply there again. The first preview had no such room, so the shot was lengthened by 1.2 s.

## Against 001B

| | 001B | 002 |
|---|---|---|
| Words per second | 2.4 | 1.9 |
| Loudness range | 1.4 LU | 4.6 LU |
| Quiet passages | None planned | Two near-silences and a quiet close |
| Incoming captions | Blurred, colour-split | Sharp from the first frame, `captions.CLEAN` |
| Speech over music, lowest line | 4.5 dB | 6.1 dB |
| Jumps that are not cuts | Shutter blink | None |
| 3D render, wall time | 70.5 min for 810 frames | 20.3 min for 1188 |

The voice is the same blend. It now uses its own stress instead of marked stress, and shorter sentences. A wider voice comparison was planned but not done, because the analysis library it needed is not installed.

## Render performance

ASUS Vivobook S14, Core Ultra 7 255H, Intel integrated graphics. Prism, `cinema`, `balanced`.

| Shot | Frames | Wall time |
|---|---:|---:|
| in | 144 | 187 s |
| port | 198 | 164 s |
| inside | 216 | 191 s |
| ear | 432 | 451 s |
| out | 198 | 221 s |
| **Total** | **1188** | **20.3 min** |

- **Active:** about 16.6 min of tracing and denoising. **Deliberate rest:** 3.1 min. **Export and start-up:** about 0.6 min. Six frames were reused from timing tests.
- **Contention:** the GPU was idle at the start. Load from other programs was not logged during the render. This production's own caption, audio and test jobs ran beside the first two shots, where some frames took up to 2.1 s against a 1.24 s median.
- The 15 minute target was missed by about 5 minutes. Tracing and denoising alone would also have missed it slightly.
- Draft passes: a full preview took about 5 min. Captions take 26 s, each full-size encode under a minute, both ending previews about 50 s.
- Disk: 25 GB of regenerable frames in `renders/p002-*`, 0.4 GB of exports. Memory use was not recorded.

## Checks

| Method | Result |
|---|---|
| Decoding | All five films decode without errors. 1188 frames, H.264 High, BT.709, limited range, 39.600 s |
| Encoded against source | Nine frames: PSNR 31 to 42 dB, brightness shift under 1 of 255. Lowest where thousands of beads move at once |
| Cancellation | Stems at 26 to 28 s: noise -21.6, copy -21.9, sum -46.2 dB. A drop of about 21 dB on a simulated small speaker, 26 dB in mono |
| Loudness | -14.1 LUFS and -1.5 dBTP after AAC. No clipped samples. No offset between film and mix. Mono costs 0.4 dB |
| Loop | Last to first frame 4.95 of 255, an ordinary step there is 4.72. The sound seam is smaller than a usual sample step |
| Frame steps | No repeats, and no jumps other than the four cuts |
| Speech recogniser | Every word matches, in the full mix and in a mono phone-speaker simulation |
| Frame inspection | All shots, opening, consecutive frames of air and clap, captions at 240 to 540 px width |
| Tests | All 49 repository tests pass with integration on, 8 of them new. 168 caption frames of 001B are identical before and after the change to `studio/captions.py` |

Fixed after review: a graph that ran against the air, amber "push" lost on copper, touching caption rows, a cropped thumbnail, faceted metal edges, an ear section that was hard to read, a clap that vanished inside the cup.

## Simplifications

Drawn waves are 15 to 72 mm long, real ones nearly 5 m. Motion is about 60 times slower than the sound. Movements are exaggerated. The copy never plays alone in a real headphone. A real clap is softened somewhat by padding. The full list is in SOURCES.md.

## Limits

- Rhythm, voice, music and the strength of the audio effect need a person with a phone and with headphones.
- A phone speaker plays little of the 73 Hz fundamental. The drone reaches it through its harmonics, about 7 dB weaker.
- Dense moving beads are hard to compress. YouTube's own encoding may soften them. It was not tested.
- The "SPEAKER" label sits on busy detail at 0:21 and is the weakest piece of type.
- Caption placement follows the usual Shorts safe area and was not tested in the app.
- The microsecond latency claim rests on patent and review text, not on a measured product. See SOURCES.md.

Next: watch it on a phone, muted and with sound, then decide on publishing. Production 003 has not been started.
