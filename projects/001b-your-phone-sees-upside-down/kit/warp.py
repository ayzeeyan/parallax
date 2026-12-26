"""Smooth monotone time maps. Pure Python, so Blender scenes and the sound edit share one clock."""

import json
from bisect import bisect_right
from pathlib import Path

# Pairs of new shot time and original Production 001 shot time. An input of every new shot.
MAPS = json.loads(Path(__file__).with_name("clock.json").read_text(encoding="utf8"))


def curve(points):
    """Monotone cubic through (new time, original time) pairs. Never runs backwards or overshoots."""
    x, y = zip(*points)
    d = [(b - a) / (q - p) for a, b, p, q in zip(y, y[1:], x, x[1:])]
    m = [d[0]] + [0 if a * b <= 0 else 2 * a * b / (a + b) for a, b in zip(d, d[1:])] + [d[-1]]

    def at(t):
        t = min(max(t, x[0]), x[-1])
        i = min(bisect_right(x, t) - 1, len(d) - 1)
        h = x[i + 1] - x[i]
        s = (t - x[i]) / h
        return (
            y[i] * (1 + 2 * s) * (1 - s) ** 2
            + h * m[i] * s * (1 - s) ** 2
            + y[i + 1] * s * s * (3 - 2 * s)
            + h * m[i + 1] * s * s * (s - 1)
        )

    return at


def inverse(at, value, end):
    """New time at which the map reaches an original time."""
    lo, hi = 0.0, end
    for _ in range(40):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if at(mid) < value else (lo, mid)
    return hi


def retimed(shot, original):
    """Wrap a scene's times() so its choreography plays on the new clock with true motion blur."""
    at = curve(MAPS[shot])

    def times(job):
        for f, t in original(job):
            yield f, at(t)

    return times
