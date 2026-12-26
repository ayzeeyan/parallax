"""Players for Production 005. Synthesised here and by studio/score.py, no samples. The section players began in 004's score.

Everything returns mono or stereo arrays at 48 kHz.
"""

import numpy as np
from studio import score as s

rng = np.random.default_rng(5)


def lines(note, seconds, partials, attack=0.03, release=0.07, vibrato=0.004, after=0.25, rate=5.3):
    t = s.clock(seconds + release)
    f = s.hz(note) * (1 + vibrato * np.sin(2 * np.pi * rate * t + note) * s.ease((t - after) / 0.3))
    ph = 2 * np.pi * np.cumsum(f) / s.SR
    out = sum(a * np.sin(h * ph + 0.4 * h) for h, a in partials if h * s.hz(note) < 12000)
    return out * s.ease(t / attack) * (1 - s.ease((t - seconds) / release))


def bassoon(note, seconds, v=0.6):
    f = s.hz(note)
    form = lambda x: np.exp(-0.5 * (np.log2(x / 470) / 0.55) ** 2) + 0.45 * np.exp(-0.5 * (np.log2(x / 1180) / 0.35) ** 2) + 0.06  # noqa: E731
    return lines(note, seconds, [(h, form(f * h)) for h in range(1, 22)], 0.028, 0.06, 0.003) * v * 0.30


def clarinet(note, seconds, v=0.6):
    return lines(note, seconds, [(1, 1), (2, 0.05), (3, 0.5 * v + 0.1), (4, 0.05), (5, 0.3 * v), (7, 0.18 * v), (9, 0.08 * v)], 0.035) * v * 0.42


def horn(note, seconds, v=0.7, attack=0.045):
    t = s.clock(seconds + 0.12)
    out = np.zeros(len(t))
    for cents in (-5, 6):
        f = s.hz(note) * 2 ** (cents / 1200)
        for h in range(1, 19):
            if f * h > 9000:
                break
            open_ = (260 + 2700 * v) * (0.45 + 0.55 * np.minimum(1, t / (attack * 1.6)) * (0.72 + 0.28 * np.exp(-t * 5)))
            out += np.sin(2 * np.pi * f * h * t + 0.5 * h + cents) / h**0.8 / (1 + (h * f / open_) ** 2.4)
    return out * s.ease(t / attack) * (1 - s.ease((t - seconds) / 0.12)) * v * 0.24


def bow(note, seconds=0.13, v=0.7):
    """Section playing short, close to the string."""
    t = s.clock(seconds + 0.16)
    out = np.zeros((len(t), 2))
    for cents, pan in ((-8, -0.6), (0, 0.1), (7, 0.6)):
        x = s.soft_saw(s.hz(note) * 2 ** (cents / 1200), seconds + 0.16, rng.uniform(0, 6.28), 0.35 + 0.5 * v)
        a = (pan + 1) * np.pi / 4
        out += np.stack([x * np.cos(a), x * np.sin(a)], 1)
    bite = s.lane(rng.standard_normal(len(t)), "band", (1800, 6000)) * np.exp(-t * 90)
    return (out + 0.10 * bite[:, None]) * (s.ease(t / 0.012) * (0.55 + 0.45 * np.exp(-t * 14)) * (1 - s.ease((t - seconds) / 0.14)))[:, None] * v * 0.40


def legato(note, seconds, v=0.6, attack=0.18, release=0.5):
    """Sustained strings, six players with their own slow vibrato, swelling through the note."""
    total = seconds + release
    t = s.clock(total)
    out = np.zeros((len(t), 2))
    for cents, pan in ((-7, -0.9), (-4, -0.4), (-1, 0.0), (2, 0.3), (5, 0.6), (8, 0.95)):
        wob = 1 + 0.0035 * np.sin(2 * np.pi * rng.uniform(4.6, 5.8) * t + rng.uniform(0, 6)) * s.ease((t - 0.15) / 0.4)
        ph = 2 * np.pi * np.cumsum(s.hz(note) * 2 ** (cents / 1200) * wob) / s.SR + rng.uniform(0, 6)
        x = np.zeros(len(t))
        for h in range(1, 16):
            f = s.hz(note) * h
            if f > 9000:
                break
            x += np.sin(h * ph + h) / h / (1 + (f / (900 + 2600 * v)) ** 2) * (1 + 0.5 * np.exp(-0.5 * (np.log2(f / 1100) / 0.5) ** 2))
        a = (pan + 1) * np.pi / 4
        out += np.stack([x * np.cos(a), x * np.sin(a)], 1)
    swell = 0.7 + 0.3 * np.sin(np.pi * np.clip(t / seconds, 0, 1))
    return out * (s.ease(t / attack) * (1 - s.ease((t - seconds) / release)) * swell)[:, None] * v * 0.16


def choir(note, seconds, v=0.6, attack=0.35, release=0.7):
    """Ah: a buzzing source through five fixed resonances, eight slightly different singers."""
    t = s.clock(seconds + release)
    out = np.zeros((len(t), 2))
    form = lambda f: 1.0 * np.exp(-0.5 * ((f - 730) / 110) ** 2) + 0.62 * np.exp(-0.5 * ((f - 1130) / 120) ** 2) + 0.24 * np.exp(-0.5 * ((f - 2520) / 190) ** 2) + 0.10 * np.exp(-0.5 * ((f - 3400) / 260) ** 2) + 0.10 * np.exp(-f / 500)  # noqa: E731
    for k in range(8):
        f0 = s.hz(note) * 2 ** (rng.normal(0, 7) / 1200)
        wob = 1 + 0.005 * np.sin(2 * np.pi * rng.uniform(4.7, 5.9) * t + rng.uniform(0, 6)) * s.ease((t - 0.3) / 0.5)
        ph = 2 * np.pi * np.cumsum(f0 * wob) / s.SR + rng.uniform(0, 6)
        x = sum(form(f0 * h) * np.sin(h * ph + rng.uniform(0, 6)) for h in range(1, 24) if f0 * h < 5000)
        a = (-0.9 + 1.8 * k / 7 + 1) * np.pi / 4
        late = s.ease((t - rng.uniform(0, 0.06)) / attack)
        out += (x * late)[:, None] * np.array([np.cos(a), np.sin(a)])
    return out * (1 - s.ease((t - seconds) / release))[:, None] * v * 0.16


def harp(note, v=0.6, seconds=2.2):
    x = s.string(rng, note, v, 0.12, seconds)
    t = s.clock(seconds)
    return x + 0.25 * np.sin(2 * np.pi * s.hz(note) * t) * np.exp(-t * 3.2) * v * np.minimum(1, t / 0.003)


def pizz(note, v=0.7, seconds=0.75):
    x = s.string(rng, note, v, 0.55, seconds)
    t = s.clock(seconds)
    out = s.shape(np.pad(x + np.sin(2 * np.pi * s.hz(note) * t) * np.exp(-t * 13) * 0.35 * v, (0, 2400)), lambda f: s.high(60)(f) * s.low(4600, 1)(f) * s.bell(260, 3, 0.5)(f))
    tap = s.click(rng, 1500, 5) * 0.05 * v
    out[: len(tap)] += tap
    return out


def toy(note, v=0.6, seconds=1.5):
    t, f = s.clock(seconds), s.hz(note)
    x = np.sin(2 * np.pi * f * t) * np.exp(-t * 4) + 0.42 * np.sin(2 * np.pi * 3.01 * f * t) * np.exp(-t * 7) + 0.16 * np.sin(2 * np.pi * 6.1 * f * t) * np.exp(-t * 13)
    c = s.click(rng, 2300, 4, 0.5) * 0.18
    x[: len(c)] += c
    return x * np.minimum(1, t / 0.0012) * s.ease((seconds - t) / 0.3) * v * 0.45


def anvil(note=84, v=0.6):
    """The workers' instrument: a struck length of steel."""
    t, f = s.clock(0.7), s.hz(note)
    x = sum(a * np.sin(2 * np.pi * f * r * t + r) * np.exp(-t * d) for r, a, d in ((1, 1, 9), (1.47, 0.7, 12), (2.09, 0.55, 15), (2.56, 0.5, 19), (3.9, 0.3, 28)))
    c = s.click(rng, 3800, 4)
    x[: len(c)] += 0.8 * c
    return x * v * 0.26


def timpani(note, v=0.8, seconds=1.4):
    t, f = s.clock(seconds), s.hz(note)
    ph = 2 * np.pi * np.cumsum(f * (1 + 0.05 * np.exp(-t * 30))) / s.SR
    x = np.sin(ph) * np.exp(-t * 3.4) + 0.55 * np.sin(1.5 * ph) * np.exp(-t * 4.6) + 0.32 * np.sin(1.98 * ph) * np.exp(-t * 6) + 0.2 * np.sin(2.44 * ph) * np.exp(-t * 8)
    skin = s.lane(rng.standard_normal(len(t)), "band", (120, 1400)) * np.exp(-t * 55)
    return np.tanh(1.4 * (x + 0.45 * skin)) * s.ease((seconds - t) / 0.3) * v * 0.6


def snare(v=0.5):
    t = s.clock(0.2)
    return (s.lane(rng.standard_normal(len(t)), "band", (1100, 8500)) * np.exp(-t * 26) + 0.5 * np.sin(2 * np.pi * 190 * t) * np.exp(-t * 40)) * v * 0.45


def cymbal(seconds=2.4, v=0.6):
    t = s.clock(seconds)
    x = s.lane(rng.standard_normal((len(t), 2)), "high", 3200) * (np.exp(-t * 1.9) * np.minimum(1, t / 0.004))[:, None]
    return x * s.ease((seconds - t) / 0.4)[:, None] * v * 0.16


# ---------------------------------------------------------------- machines


def slam(size=1.0):
    """Something much too heavy, with enough middle for a phone speaker."""
    t = s.clock(1.4)
    x = np.tanh(2.6 * np.sin(2 * np.pi * np.cumsum(44 + 90 * np.exp(-t * 34)) / s.SR) * np.exp(-t * 5.5))
    crack = s.lane(rng.standard_normal(len(t)), "band", (450, 3200)) * (np.exp(-t * 30) + 0.25 * np.exp(-t * 9))
    knock = sum(a * np.sin(2 * np.pi * q * t + q) * np.exp(-t * d) for q, a, d in ((212, 0.2, 8), (420, 0.5, 20), (690, 0.4, 26), (1040, 0.3, 34)))
    return np.tanh(0.8 * x + 1.3 * crack + 0.9 * knock) * s.ease((1.4 - t) / 0.4) * size


def klaxon(seconds=0.42, f=311):
    t = s.clock(seconds)
    ph = 2 * np.pi * np.cumsum(f * (0.72 + 0.28 * s.ease(t / 0.10)) * (1 - 0.25 * s.ease((t - seconds + 0.12) / 0.12))) / s.SR
    x = np.tanh(3 * np.sin(ph) + 1.2 * np.sin(2 * ph + 0.6)) * (0.75 + 0.25 * np.sin(2 * np.pi * 31 * t))
    return s.lane(x, "band", (260, 2600)) * s.ease(t / 0.02) * s.ease((seconds - t) / 0.06) * 0.5


def servo(seconds, a=420, b=700, tone=0.35):
    """Small geared motor, pitch from a to b. Every joint in the crew uses it."""
    t = s.clock(seconds)
    ph = 2 * np.pi * np.cumsum(a + (b - a) * np.sin(np.pi * np.clip(t / seconds, 0, 1)) ** 0.6) / s.SR
    x = tone * (np.sin(ph) + 0.4 * np.sin(2.02 * ph) + 0.25 * np.sign(np.sin(0.5 * ph))) + 0.35 * s.lane(rng.standard_normal(len(t)), "band", (1200, 5200)) * (0.6 + 0.4 * np.sin(0.25 * ph))
    return x * s.ease(t / 0.02) * s.ease((seconds - t) / 0.04) * 0.35


def creak(seconds=0.25, f=240):
    """Metal that would rather not."""
    t = s.clock(seconds)
    rate = f * (1 + 0.5 * t / seconds + 0.06 * np.sin(2 * np.pi * 23 * t))
    x = np.tanh(4 * np.maximum(0, np.sin(2 * np.pi * np.cumsum(rate) / s.SR)) ** 6)
    return s.lane(x, "band", (350, 3800)) * np.sin(np.pi * t / seconds) ** 0.5 * 0.5


def zap(seconds=0.16):
    t = s.clock(seconds)
    return np.sign(np.sin(2 * np.pi * 118 * t)) * s.lane(rng.standard_normal(len(t)), "band", (1400, 7000)) * np.exp(-t * 2.6 / seconds) * 0.5


def down(seconds=0.5, a=900, b=60):
    """A district losing power: the hum falls away."""
    t = s.clock(seconds)
    ph = 2 * np.pi * np.cumsum(b + (a - b) * np.exp(-t * 5 / seconds)) / s.SR
    return (np.sin(ph) + 0.5 * np.sin(2 * ph) + 0.3 * np.sin(3 * ph)) * np.exp(-t * 3 / seconds) * s.ease(t / 0.004) * 0.4


def clank(f=520, v=1.0):
    t = s.clock(0.5)
    x = sum(a * np.sin(2 * np.pi * f * r * t) * np.exp(-t * d) for r, a, d in ((1, 1, 14), (1.52, 0.7, 18), (2.31, 0.5, 24), (3.4, 0.3, 34)))
    c = s.click(rng, 2600, 6)
    x[: len(c)] += c
    return x * 0.3 * v


def ding(note=88, seconds=1.6):
    t, f = s.clock(seconds), s.hz(note)
    x = sum(a * np.sin(2 * np.pi * f * r * t) * np.exp(-t * d) for r, a, d in ((1, 1, 3), (2.76, 0.4, 6), (5.4, 0.15, 12)))
    return x * np.minimum(1, t / 0.001) * s.ease((seconds - t) / 0.3) * 0.4


def engine(seconds, f0=38, f1=90):
    """A very large, very unnecessary V8."""
    t = s.clock(seconds)
    ph = 2 * np.pi * np.cumsum(f0 + (f1 - f0) * s.ease(t / seconds * 1.4)) / s.SR
    x = np.tanh(3 * (np.sin(ph) + 0.8 * np.sin(2 * ph + 0.4) + 0.6 * np.sin(3.5 * ph) + 0.5 * np.sin(6 * ph + 1)) * (0.7 + 0.3 * np.sin(0.5 * ph)))
    growl = s.lane(rng.standard_normal(len(t)), "band", (300, 2600)) * np.maximum(0, np.sin(4 * ph)) ** 2
    return (x * 0.6 + growl * 0.7) * s.ease(t / 0.05) * s.ease((seconds - t) / 0.08) * 0.5
