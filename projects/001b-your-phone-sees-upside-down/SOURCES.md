# Science, simplifications and rights

Most claims carry over from Production 001 and its [source table](../001-your-phone-sees-upside-down/SOURCES.md). The changed lines were checked on 2026-12-26.

| Line | Basis |
|---|---|
| Your phone sees the world upside down | A converging lens forms an inverted real image. [OpenStax College Physics 2e, 25.6](https://openstax.org/books/college-physics-2e/pages/25-6-image-formation-by-lenses) |
| The sensor records it upside down. Then your phone just turns it back | Sensor output has its own orientation and is rotated for the screen. [Android camera preview guide](https://developer.android.com/media/camera/camera2/camera-preview) |
| Your eyes do it too. This video is upside down inside your eye | The eye forms an inverted real image on the retina. [OpenStax College Physics 2e, 26.1](https://openstax.org/books/college-physics-2e/pages/26-1-physics-of-the-eye) |
| Your brain just never mentioned it | The same section says retinal images are inverted and seem upright to us |

## Simplifications

- "Sees" and "records it upside down" describe the optical image relative to an upright scene. Phones differ in how the sensor is mounted, often sideways, and in how readout order, motion sensing and orientation tags share the correction.
- "Never mentioned it" is a joke about not noticing. The film does not say that the brain turns a picture over.
- Folded telephoto cameras add mirrors or prisms, which can turn the image further.
- Beams, miniature, stretched sensor gap, bare colour sensor, 90 x 120 cells and flat retina picture are simplified as described for Production 001. Bundles are still traced through the project's own lens prescription.

## Rights

| Item | Origin | Licence |
|---|---|---|
| Models, animation, photograph | Made for this project in code | Original |
| Music and effects | Composed in `post/score.py`, synthesised by `studio/score.py`. No samples, loops or generated audio models | Original |
| Narration | [Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M), stock voices am_fenrir and am_michael blended, generated locally | Model weights Apache 2.0 |
| Typeface | [Mona Sans](https://github.com/github/mona-sans), from the Google Fonts repository | SIL OFL 1.1, `assets/MonaSans-OFL.txt` |

Nothing was uploaded. Check the current YouTube synthetic-media question when publishing.
