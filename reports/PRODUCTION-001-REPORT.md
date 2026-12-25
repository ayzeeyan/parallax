# Production 001 · Your Phone Sees Everything Upside Down

Finished 2026-12-26 by Claude Opus 5.6. 40.0 s, 1200 frames, 1080x1920, 30 fps. Nothing was uploaded. It has not been watched or heard at normal speed by a person yet.

## Files

| Deliverable | Path |
|---|---|
| **Final film, captioned** | `exports/p001/001-your-phone-sees-upside-down-captioned.mp4` (77 MB) |
| **Clean master, no captions** | `exports/p001/001-your-phone-sees-upside-down-clean.mp4` (68 MB) |
| Contact sheet, whole film | `exports/p001/001-your-phone-sees-upside-down-contact-sheet.png` |
| Phone-sized preview, 360x640 | `exports/p001/001-your-phone-sees-upside-down-mobile.mp4` |
| Stills and thumbnail | `exports/p001/stills/`, thumbnail is `thumbnail.png` |
| Stems and mix, 48 kHz WAV | `exports/p001/stems/` |
| Subtitles | `exports/p001/001-your-phone-sees-upside-down.srt` |
| Narration script | `projects/001-your-phone-sees-upside-down/SCRIPT.md` |
| Caption and timing data | `captions.json`, `timeline.json`, `script.json` in the same folder |
| Sources, simplifications, licences | `SOURCES.md` in the same folder |
| Titles and description | `PUBLISH.md` in the same folder |
| Commands | `README.md` in the same folder |

`exports/` and `renders/` are ignored by Git. Drafts are in `renders/p001/drafts/`. They are temporary.

## Concept and narrative

The film opens on an upside-down lighthouse with no explanation, then shows that the picture is lying on a camera sensor. It asks why, follows light through the lens, and ends inside the viewer's own eye on the first frame, so it loops.

| Time | Shot | Job |
|---:|---|---|
| 0:00 | `chip` | Hook. Upside-down picture, sensor, camera assembling over it |
| 0:06 | `world` | The contradiction. World and screen are upright. Fall into the lens |
| 0:12 | `path` | The reason. Amber from the top lands low, teal from the bottom lands high |
| 0:25 | `pixels` | Light becomes measurements, then the rows turn upright |
| 0:32 | `home` | The photo on the phone |
| 0:34 | `eye` | The twist. The same thing is happening in the viewer's eye |

Decisions: two coloured bundles instead of many, so a muted viewer can follow them. TOP and BOTTOM labels appear only when both paths are visible. Three caption phrases turn over with the picture. The script is 114 words, above the suggested 65 to 95, which is why the film runs to 40 s.

## Scientific verification

Image inversion by a lens and in the eye was checked against OpenStax College Physics 2e, sections 25.6 and 26.1. Sensor orientation was checked against the Android camera documentation. Links are in `SOURCES.md`.

The light bundles are ray traced through the project's six-element lens. The film does not claim that all phones share one pipeline, does not mention mirrored selfies, and does not say the brain turns a picture over. That the sensor measures light pixel by pixel is standard knowledge. No dedicated source page was confirmed for it.

Main liberties: the miniature stands in for a distant scene, the gap before the sensor is stretched by 7.6 mm, the sensor is drawn without colour filters and with 90 x 120 cells, and the retina picture is flat and evenly lit. The full list is in `SOURCES.md`.

## Rendering, measured

Prism, `cinema` profile, 12 samples with denoising and motion blur, `balanced` workload, one job at a time.

| Shot | Frames | First pass, wall |
|---|---:|---:|
| chip | 180 | 562 s |
| world | 171 | 732 s |
| path | 411 | 320 s |
| pixels | 204 | 234 s |
| home | 60 | 141 s |
| eye | 174 | 146 s |
| **Total** | **1200** | **35.6 min** |

- Corrections to `world`, `path` and `eye` took another 15.8 min. The last `eye` pass used the `performance` workload.
- Median frame time was 0.73 s, mean 1.1 s. Seventeen frames took over 5 s, several of them over 60 s. The likely cause is the renderer waiting for free memory. It was not confirmed.
- Scene export took 171 s and 142 s for the first two shots.

## Audio

Narration is Kokoro-82M (Apache 2.0), stock voice `af_heart`, generated on this computer. Music, effects and ambience are synthesised in `post/sound.py` without samples. The encoded film measures -14.1 LUFS with a -1.9 dB true peak.

A speech recogniser transcribed every line correctly from the full mix. This shows the words are intelligible. It does not judge how natural the voice sounds.

## Visual inspection

Checked: contact sheets of the encoded film, full-size decoded frames, frames at phone size, sampled and consecutive frames in every shot, and a frame-difference scan for jumps.

Fixed after review:
- Glare that washed out the phone as it turned.
- Unlit ray markers that left dark dots on the sensor picture.
- A reflection that vanished in one frame, and a focus snap, on the way into the pupil.
- Captions over the lamp and gold pads, and a label touching the lighthouse base.

Confirmed: the last frame differs from the first by 1.8 of 255 on average, so the loop is close. The clean master scores 0.96 luma SSIM against the lossless frames. All 32 repository tests pass with integration on.

## Known limits

- Motion was judged from still frames and measurements. Pacing, music and voice need a person.
- Fast blurred glass can shimmer slightly, as noted in Phase 0E.
- The skin around the eye is simple and slightly leathery. It is visible for about a second.
- Some captions cross detailed parts of the picture. They have a shadow and stay readable in the frames checked.
- Caption placement avoids the usual Shorts buttons, but was not tested in the YouTube app.

## Reproduce

Run the commands in the production `README.md` from the repository root. Finished frames are reused. Assembly with both versions took about ten minutes here, much of it checking frame hashes.

## Remaining work

1. Watch it on a phone, once with sound and once muted.
2. Decide whether to keep the synthetic voice. `SCRIPT.md` explains how to replace it without rendering 3D again.
3. Upload by hand and check the current synthetic-media disclosure question.

Production 002 has not been started.
