"""Movement curves. Plain functions of time, no Blender."""

from math import cos, exp, pi, sin


def span(t, a, b):
    return min(1.0, max(0.0, (t - a) / (b - a)))


def ease(x):
    x = min(1.0, max(0.0, x))
    return x * x * x * (x * (6 * x - 15) + 10)


def glide(t, a, b):
    return ease(span(t, a, b))


def fall(t, a, d):
    """Accelerates into a stop, like something dropped."""
    return span(t, a, a + d) ** 2


def ring(t, start, freq, decay):
    """A damped swing that starts at 0 the moment something is struck."""
    s = t - start
    return 0.0 if s <= 0 else exp(-s * decay) * sin(2 * pi * freq * s)


def snap(t, a, d=0.14, over=0.14, freq=5.0):
    """Arrives fast, goes a little too far, settles."""
    return glide(t, a, a + d) + over * ring(t, a + d * 0.8, freq, 9)


def pulse(t, rate, sharp=1.0):
    """0..1, a lamp that turns past you."""
    return (0.5 + 0.5 * cos(2 * pi * rate * t)) ** sharp


def buzz(t, at):
    """Two short pulses of a phone on wood."""
    s = t - at
    on = 0 <= s < 0.17 or 0.25 <= s < 0.46
    return sin(2 * pi * 28 * s) if on else 0.0
