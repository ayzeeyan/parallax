"""One signal for eyes and ears. Pure Python and NumPy, shared by the 3D scenes, the scope graphics and the soundtrack.

The noise is a periodic engine drone. The copy is the same signal, reversed, slightly late and slightly quiet, which is
what limits a real headphone. The pictures play the first partials SLOW times slower than the sound.
"""

import numpy as np

SECONDS = 39.6
TURNS = 48  # drawn cycles in the film. A whole number, so the last frame leads into the first
F0 = 2908 / SECONDS  # 73.43 Hz, the engine's firing frequency in the soundtrack. A D, so the score is in tune with it
SLOW = F0 * SECONDS / TURNS  # the picture runs about 60 times slower than the sound
PARTIALS = ((1, 1.0, 0.0), (2, 0.42, 0.9), (3, 0.20, 2.2))  # harmonic, pressure, phase. Shared by picture and sound
LAG, GAIN = 14e-6, 0.965  # seconds of delay and level of the copy

# Film seconds and level. NOISE is the engine at the listening position, COPY is what the driver plays.
# At 20.1 the engine is taken away so the copy can be heard alone. At 24.4 it returns and meets the copy.
NOISE = ((19.95, 1), (20.3, 0), (24.35, 0), (24.95, 1))
COPY = ((2.95, 0), (3.4, 1), (17.4, 1), (18.6, 0), (19.95, 0), (20.3, 1), (38.55, 1), (39.15, 0))
CLAP = 31.12  # a sudden sound, too short to be matched


def level(keys, t):
    """Smooth ramps between (time, level) keys. Scalar or array."""
    x, y = zip(*keys)
    i = np.clip(np.searchsorted(x, t, side="right") - 1, 0, len(x) - 2)
    x, y = np.array(x), np.array(y, float)
    s = np.clip((t - x[i]) / (x[i + 1] - x[i]), 0, 1)
    return y[i] + (y[i + 1] - y[i]) * s * s * (3 - 2 * s)


def turn(t):
    """Phase of the slowed picture at a film time."""
    return 2 * np.pi * F0 / SLOW * t


def wave(phase):
    """Pressure of the drone, about -1..1. Positive is squeezed air."""
    return sum(a * np.sin(h * phase + p) for h, a, p in PARTIALS) / 1.25


def push(phase):
    """Displacement whose compression is wave(phase), for a wave moving towards smaller coordinates, in units of 1/k."""
    return sum(a / h * np.cos(h * phase + p) for h, a, p in PARTIALS) / 1.25


def copy(phase):
    """What the driver plays: reversed, a touch late and quiet. The delay is real time, so it shrinks on the slow clock."""
    late = 2 * np.pi * F0 * LAG
    return -GAIN * wave(phase - late)


def blip(x):
    """One sudden squeeze and stretch, centred on zero."""
    return -x * np.exp(0.5 - x * x / 2)
