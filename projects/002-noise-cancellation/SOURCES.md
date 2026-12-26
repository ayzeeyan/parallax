# Science, simplifications and rights

Checked on 2026-12-26.

| Line or picture | Basis |
|---|---|
| Sound is just air. Squeezing, and stretching | Sound in air is a longitudinal wave of compressions and rarefactions. [OpenStax College Physics 2e, 17.1](https://openstax.org/books/college-physics-2e/pages/17-1-sound) |
| Your headphones make another one. Every push becomes a pull | A second sound with "maxima and minima exactly reversed" is added, and pressures add like ordinary numbers. [OpenStax 17.5](https://openstax.org/books/college-physics-2e/pages/17-5-sound-interference-and-resonance-standing-waves-in-air-columns) |
| The air barely moves | The same section: complete cancellation needs the simplest conditions, and reductions of 30 dB or more are possible. The film leaves 3.5 % of the amplitude and a small delay, and says *barely* |
| A tiny microphone on the outside. A second one near the ear is drawn but not discussed | Feedforward, feedback and hybrid layouts. [Wikipedia, Noise-canceling headphones](https://en.wikipedia.org/wiki/Noise-canceling_headphones) |
| Microseconds later | The anti-noise must be ready by the time the noise arrives, and the short path in a headphone leaves little time. [arXiv 2306.01425](https://arxiv.org/html/2306.01425v2). Slow digital processing limits the highest frequency that can be cancelled, which is why low-latency processors exist. [US 9,894,438 B2](https://patents.google.com/patent/US9894438B2/en). Figures near 16 microseconds appeared in search summaries of related patents and were not verified in a document |
| A steady engine is easy to match. A sudden clap slips right through | Low, constant sounds are the easy case. Short, high sounds are often over before an answer is ready. [Sonos explainer](https://www.sonos.com/en-us/blog/how-does-noise-canceling-work), a manufacturer's text. The arXiv review also says cancellation works best at low frequencies |
| The rumble never left | Cancellation is shown only inside the cup. The noise outside keeps its strength in every shot |

Excerpts of the arXiv, Sonos and patent pages were read, not the full documents.

## Literal and conceptual

Literal in kind: the order of parts, a microphone facing out, a driver facing the ear, crowding and thinning of air along the direction of travel, addition of the two pressures.

Conceptual, for the picture:

- **Beads are not molecules.** Each stands for a small parcel of air. Colour marks where a sound came from. Air has no such colours.
- **Scale.** A 73 Hz wave is nearly 5 m long. The film draws 15 to 72 mm, so that several bands fit.
- **Time.** Motion is about 60 times slower than the sound it accompanies.
- **Size of motion.** Diaphragm, eardrum, microphone membrane and air move far more than in life.
- **The copy alone.** A headphone never plays the copy without noise around. The film separates them to compare them. "Exactly the same" means to the listener: reversing a steady drone does not change how it sounds.
- **The clap.** Passive padding and the electronics soften a real clap somewhat. The film lets it through whole.
- **The chip.** Real systems filter the signal to suit the ear cup, the driver and the fit, and adapt with the inner microphone. The lit traces and the mirrored graph show only the reversal.
- **The product.** An invented headphone with extra spacing when opened. The ear is a plain test shape.
- **No prediction.** The outer microphone hears the noise first. Nothing in the film claims to know the future.

## The sound demonstration

`post/score.py` makes the drone and its copy from `kit/drone.py`, the function that also moves the beads and draws the graph. The quiet passages are the sum of the two, not a fade. The cancellation happens within each channel, never between left and right, so it survives a mono phone speaker. `post/check_sound.py` measures it. It works on the recording only and does nothing to the noise around the viewer.

## Rights

| Item | Origin | Licence |
|---|---|---|
| Models, animation, graph | Made for this project in code | Original |
| Drone, clap, music, effects | Composed in `post/score.py`, synthesised by `studio/score.py`. No samples, loops or generated audio models | Original |
| Narration | [Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M), stock voices am_fenrir and am_michael blended, generated locally | Model weights Apache 2.0 |
| Typeface | [Mona Sans](https://github.com/github/mona-sans), from the Google Fonts repository | SIL OFL 1.1, `assets/MonaSans-OFL.txt` |

Nothing was uploaded.
