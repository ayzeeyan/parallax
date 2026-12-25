# Science, simplifications and rights

## What the film claims, and where it was checked

| Claim | Source |
|---|---|
| A converging lens forms a real image, inverted relative to the object. A camera projects such an image onto its film or sensor | [OpenStax College Physics 2e, 25.6](https://openstax.org/books/college-physics-2e/pages/25-6-image-formation-by-lenses) |
| The eye forms an inverted real image on the retina, and we still see the world upright | [OpenStax College Physics 2e, 26.1](https://openstax.org/books/college-physics-2e/pages/26-1-physics-of-the-eye) |
| Sensor output has its own orientation and must be rotated by a known angle to be upright on the screen | [Android CameraCharacteristics, SENSOR_ORIENTATION](https://developer.android.com/reference/android/hardware/camera2/CameraCharacteristics) and [camera preview guide](https://developer.android.com/media/camera/camera2/camera-preview) |

Inversion here means the optical image. It is unrelated to the mirrored preview of a selfie camera, which the film does not mention. Seen from the lens side, an inverted image is upside down with left and right unchanged. Seen from the photographer's side it is turned by 180 degrees. The sensor views use the first, and the rows turning over in shot 4 connect the two.

## Computed, not drawn by hand

- Both bundles are traced through the project's own six-element lens prescription (`benchmarks/001-optical-assembly/opus/prescription.json`). Their directions are solved so that the lamp and the shore land where they appear in the photograph.
- The upside-down picture seen while falling into the lens at 0:11 is refracted by the modelled glass.

## Simplifications

- The miniature lighthouse stands in for a distant one. Rays inside the lens are those of a distant scene, so the bend at the first surface is approximate.
- Air between the last lens and the sensor is stretched by 7.6 mm, so the picture can be seen. Real modules leave well under a millimetre or two.
- Seven rays stand for all the light from a point. Visible beams are illustrative.
- The sensor is drawn as if bare, with a full-colour picture. Real sensors sit under microlenses and a colour filter array, and record one colour per pixel. The 90 x 120 grid stands for millions of pixels.
- "Puts those pixels the right way up" covers mounting angle, readout order, motion sensing and orientation tags. Phones differ in how they divide this, and most sensors are also mounted sideways.
- "Every photo you've ever taken" assumes an ordinary lens. Folded telephoto cameras add mirrors or prisms, which can turn the image further.
- "Same trick" refers to the optics. The brain does not turn a picture over. It learns to interpret the signals it receives.
- The eye is stylised. The picture inside it is shown flat and evenly lit.

## Rights

| Item | Origin | Licence |
|---|---|---|
| All 3D models, the photograph, textures, animation | Made for this project in code. `assets/photo.png` is a render of `photo/scene.py` | Original |
| Camera module, sensor, handset geometry | Adapted from `benchmarks/001-optical-assembly/opus` | Original |
| Music, effects, ambience | Synthesised by `post/sound.py`. No samples | Original |
| Narration | [Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M), stock voice af_heart, generated locally | Model weights Apache 2.0 |
| Typeface | [Archivo](https://github.com/Omnibus-Type/Archivo) | SIL OFL 1.1, `assets/Archivo-OFL.txt` |

Nothing was uploaded to an outside service. YouTube asks creators to disclose realistic synthetic media. This is stylised animation with a synthetic narrator, so check the current upload form when publishing.
