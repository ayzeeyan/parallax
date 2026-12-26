"""Instruments, space and mastering for original Parallax soundtracks. NumPy and SciPy only, no samples.

Everything is written onto a circular timeline: notes, reverb tails and filters wrap from the last sample to the
first, so any film scored with this module loops without a seam. A production supplies the notes and the cues.
"""

import re
import subprocess

import numpy as np
from scipy.ndimage import minimum_filter1d, uniform_filter1d
from scipy.signal import butter, lfilter, resample_poly, sosfilt

SR = 48000


def hz(note):
    return 440 * 2 ** ((note - 69) / 12)


def ease(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def clock(seconds):
    return np.arange(round(seconds * SR)) / SR


def lane(x, kind, freq, order=2):
    return sosfilt(butter(order, freq, kind, fs=SR, output="sos"), x, axis=0)


def shape(x, gain):
    """Circular filter from a gain curve over frequency."""
    f = np.fft.rfftfreq(len(x), 1 / SR)
    g = gain(np.maximum(f, 1e-3))
    return np.fft.irfft(np.fft.rfft(x, axis=0) * (g[:, None] if x.ndim > 1 else g), len(x), axis=0)


def high(freq, order=2):
    return lambda f: 1 / np.sqrt(1 + (freq / f) ** (2 * order))


def low(freq, order=2):
    return lambda f: 1 / np.sqrt(1 + (f / freq) ** (2 * order))


def bell(freq, db, width=1.0):
    return lambda f: 10 ** (db / 20 * np.exp(-0.5 * (np.log2(f / freq) / width) ** 2))


class Track:
    """A stereo stem on the loop, with its own send to the room."""

    def __init__(self, seconds):
        self.n = round(seconds * SR)
        self.dry, self.send = np.zeros((self.n, 2)), np.zeros((self.n, 2))

    def add(self, t, sig, gain=1.0, pan=0.0, room=0.0):
        if sig.ndim == 1:
            a = (np.clip(pan, -1, 1) + 1) * np.pi / 4
            sig = np.stack([sig * np.cos(a), sig * np.sin(a)], 1) * np.sqrt(2)
        at = (np.arange(len(sig)) + round(t * SR)) % self.n
        np.add.at(self.dry, at, sig * gain) if len(sig) > self.n else self._mix(self.dry, at, sig * gain)
        if room:
            self._mix(self.send, at, sig * gain * room)

    @staticmethod
    def _mix(target, at, sig):
        target[at] += sig

    def out(self, ir=None, wet=1.0):
        if ir is None:
            return self.dry.copy()
        size = self.n
        spec = np.fft.rfft(self.send, axis=0) * np.fft.rfft(ir, size, axis=0)
        return self.dry + wet * np.fft.irfft(spec, size, axis=0)


def hall(rng, seconds=2.4, dark=5200, early=0.35, predelay=0.018):
    """Room response: a few early reflections, then a tail whose highs die first."""
    t = clock(seconds * 1.3)
    tail = np.zeros((len(t), 2))
    for lo, hi, stretch, g in ((120, 500, 1.0, 0.8), (500, 2000, 0.85, 1.0), (2000, dark, 0.55, 0.8), (dark, 12000, 0.28, 0.35)):
        noise = lane(rng.standard_normal((len(t), 2)), "band", (lo, hi))
        tail += g * noise / noise.std() * np.exp(-6.9 * t / (seconds * stretch))[:, None]
    tail *= ease(t / 0.03)[:, None]
    tail /= np.sqrt((tail**2).sum(0))
    for k in range(9):
        i = round((0.007 + 0.055 * rng.random()) * SR)
        tail[i, k % 2] += early * rng.choice([-1, 1]) * (1 - k / 12)
    return np.concatenate([np.zeros((round(predelay * SR), 2)), tail])


# ---------------------------------------------------------------- pitched instruments


def soft_saw(freq, seconds, phase, bright):
    """Band-limited saw as a sum of harmonics with a gentle, slowly breathing roll-off."""
    t = clock(seconds)
    top = min(24, int(7000 / freq))
    out = np.zeros(len(t))
    for h in range(1, top + 1):
        cut = 380 + 3600 * bright
        level = 1 / h / (1 + (h * freq / cut) ** 2.6)
        if level > 2e-4:
            out += level * np.sin(h * (2 * np.pi * freq * t + phase) + 0.7 * h)
    return out


def pad(rng, note, seconds, bright=0.4, attack=0.5, release=1.2):
    """Warm ensemble: four detuned voices across the field, opening slightly as they sustain."""
    total = seconds + release
    t = clock(total)
    out = np.zeros((len(t), 2))
    for cents, pan in ((-9, -0.8), (-3, 0.35), (4, -0.35), (8, 0.8)):
        f, ph = hz(note) * 2 ** (cents / 1200), rng.uniform(0, 6.28)
        dull, open_ = soft_saw(f, total, ph, bright * 0.35), soft_saw(f, total, ph, bright)
        breath = 0.45 + 0.35 * ease(t / max(seconds, 0.1)) + 0.2 * np.sin(2 * np.pi * rng.uniform(0.08, 0.2) * t + ph)
        v, a = dull * (1 - breath) + open_ * breath, (pan + 1) * np.pi / 4
        out += np.stack([v * np.cos(a), v * np.sin(a)], 1)
    env = ease(t / attack) * (1 - ease((t - seconds) / release))
    return out * env[:, None] * 0.25


def glass(note, velocity=0.7, seconds=3.2, detune=0.0011):
    """Struck glass. Free-bar partials, each a slowly beating pair, brighter when struck harder."""
    t, f = clock(seconds), hz(note)
    out = np.zeros(len(t))
    for ratio, level, decay in ((1, 1.0, 1.5), (2.756, 0.34, 2.8), (5.404, 0.17, 5.0), (8.933, 0.08, 9.0), (2.0, 0.16, 2.0)):
        if f * ratio < 15000:
            g = level * (velocity if ratio > 2.2 else 1) * np.exp(-t * decay)
            out += g * (np.sin(2 * np.pi * f * ratio * t) + 0.6 * np.sin(2 * np.pi * f * ratio * (1 + detune) * t + 0.4))
    strike = np.random.default_rng(int(note * 7)).standard_normal(len(t)) * np.exp(-t * 900)
    out += 0.25 * velocity * lane(strike, "band", (2500, 9000))
    return out * np.minimum(1, t / 0.0015) * ease((seconds - t) / 0.4) * velocity * 0.42


def felt(note, velocity=0.6, seconds=3.5):
    """Felted keys: a round tone, a darkening body and a quiet hammer."""
    t, f = clock(seconds), hz(note)
    out = np.zeros(len(t))
    for h in range(1, 9):
        stretch = h * np.sqrt(1 + 0.0004 * h * h)
        if f * stretch < 9000:
            level = np.exp(-(h - 1) * (1.15 - 0.45 * velocity)) / (1 + 0.15 * h)
            out += level * np.sin(2 * np.pi * f * stretch * t) * (0.7 * np.exp(-t * (1.1 + 0.8 * h)) + 0.3 * np.exp(-t * (0.5 + 0.3 * h)))
    thud = lane(np.random.default_rng(int(note)).standard_normal(len(t)) * np.exp(-t * 120), "low", 420)
    out += 0.5 * velocity * thud
    return out * np.minimum(1, t / 0.004) * ease((seconds - t) / 0.5) * velocity * 0.6


def string(rng, note, velocity=0.7, damp=0.5, seconds=1.4):
    """Plucked muted string (Karplus-Strong), tuned between samples."""
    n, period = round(seconds * SR), SR / hz(note) - 0.5
    whole, part = int(period), period - int(period)
    burst = np.zeros(n)
    m = whole + 1
    burst[:m] = lane(rng.uniform(-1, 1, m), "low", 1400 + 5200 * velocity, 1)
    burst[:m] -= burst[:m].mean()
    keep = 0.5 ** (1 / (hz(note) * (0.9 - 0.75 * damp)))
    a = np.zeros(whole + 3)
    a[0] = 1
    # Two-point average for damping, spread over the fractional delay.
    a[whole] -= keep * 0.5 * (1 - part)
    a[whole + 1] -= keep * 0.5
    a[whole + 2] -= keep * 0.5 * part
    out = lfilter([1.0], a, burst)
    t = clock(seconds)
    return out / (np.abs(out).max() + 1e-9) * ease((seconds - t) / 0.25) * velocity * 0.5


def bass(note, seconds, drive=0.5, attack=0.03, release=0.14):
    """Sub with soft saturation, so a phone speaker still hears the line through its harmonics."""
    t = clock(seconds + release)
    f = hz(note)
    x = np.sin(2 * np.pi * f * t) * (0.55 + 0.45 * np.exp(-t * 1.6)) * ease(t / attack) * (1 - ease((t - seconds) / release))
    return (np.tanh(x * (1 + 2.2 * drive)) + 0.22 * drive * np.sin(4 * np.pi * f * t) * np.abs(x)) * 0.5


# ---------------------------------------------------------------- percussion and mechanics


def kick(depth=1.0):
    t = clock(0.45)
    f = 47 + 95 * np.exp(-t * 42)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * (9.5 / depth))
    return (np.tanh(1.7 * x) * 0.7 + 0.10 * np.exp(-t * 700)) * ease((0.45 - t) / 0.1)


def click(rng, freq=3200, ms=9, body=0.0):
    t = clock(0.09)
    x = lane(rng.standard_normal(len(t)), "band", (freq * 0.6, min(freq * 1.7, 20000))) * np.exp(-t * 1000 / ms)
    if body:
        x += body * np.sin(2 * np.pi * freq * 0.13 * t) * np.exp(-t * 70)
    return x / np.abs(x).max()


def ratchet(rng, tone=2100, tight=1.0):
    """A small steel escapement: strike, ring, and the softer return 14 ms later."""
    t = clock(0.13)
    out = np.zeros(len(t))
    for delay, g in ((0, 1.0), (0.014 * tight, 0.45)):
        i = round(delay * SR)
        s = t[: len(t) - i]
        ring = sum(a * np.sin(2 * np.pi * tone * r * s) * np.exp(-s * d) for r, a, d in ((1, 0.5, 95), (1.83, 0.4, 130), (2.71, 0.25, 180)))
        out[i:] += g * (ring + 0.7 * rng.standard_normal(len(s)) * np.exp(-s * 520))
    return lane(out, "high", 700) * 0.6


def shaker(rng, velocity=1.0):
    t = clock(0.09)
    return lane(rng.standard_normal(len(t)), "high", 6200) * ease(t / 0.014) * np.exp(-t * 55) * 0.35 * velocity


def thunk(rng, freq=78, metal=1.0):
    """Two machined parts meeting."""
    t = clock(0.6)
    f = freq * (1 + 1.3 * np.exp(-t * 48))
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 14)
    x += metal * sum(a * np.sin(2 * np.pi * q * t) * np.exp(-t * d) for q, a, d in ((431, 0.28, 28), (918, 0.22, 36), (1547, 0.17, 44), (2630, 0.10, 60)))
    c = click(rng, 2500, 6)
    x[: len(c)] += 0.35 * c
    return x * 0.6


def boom(freq=46, seconds=2.2):
    t = clock(seconds)
    phase = 2 * np.pi * np.cumsum(freq * (1 + np.exp(-t * 9))) / SR
    return (np.sin(phase) + 0.30 * np.sin(2 * phase) + 0.14 * np.sin(3 * phase)) * np.exp(-t * 2.6) * ease(t / 0.01) * ease((seconds - t) / 0.4) * 0.7


def air(rng, seconds, freqs, width=0.5, env=None):
    """Noise whose colour moves through the given centre frequencies."""
    n, hop = round(seconds * SR), 512
    size = 2 * hop
    out = np.zeros((n + 2 * size, 2))
    win, f = np.hanning(size), np.fft.rfftfreq(size, 1 / SR)
    where = np.linspace(0, 1, len(freqs))
    for i in range(0, n + size, hop):
        c = np.exp(np.interp(i / n, where, np.log(freqs)))
        tilt = np.exp(-0.5 * (np.log2(np.maximum(f, 20) / c) / width) ** 2)
        out[i : i + size] += np.fft.irfft(np.fft.rfft(rng.standard_normal((size, 2)), axis=0) * tilt[:, None], axis=0) * win[:, None]
    s = np.linspace(0, 1, n)
    out = out[:n] * (env(s) if env else np.sin(np.pi * s) ** 2)[:, None]
    return out / (np.abs(out).max() + 1e-9)


def moved(sig, a, b):
    """Pan a mono or stereo sound from a to b, equal power."""
    mono = sig if sig.ndim == 1 else sig.mean(1)
    p = (np.linspace(a, b, len(mono)) + 1) * np.pi / 4
    return np.stack([mono * np.cos(p), mono * np.sin(p)], 1) * np.sqrt(2)


def reverse(sig):
    return sig[::-1].copy()


# ---------------------------------------------------------------- mix and master


def presence(voice, attack=0.09, release=0.34, floor=0.012):
    """0..1 where speech sounds. It opens just before a word and closes slowly after it."""
    x = np.abs(voice).max(1) if voice.ndim > 1 else np.abs(voice)
    hop = 480
    x = np.pad(x, (0, -len(x) % hop)).reshape(-1, hop).max(1) > floor
    level, out = 0.0, np.zeros(len(x))
    for i in range(len(x)):
        ahead = x[i : i + round(attack * SR / hop) + 1].any()
        level += (1 - level) * 0.34 if ahead else -level * (hop / SR / release * 2.2)
        out[i] = level
    at = np.arange(len(voice)) / hop
    return ease(np.interp(at, np.arange(len(out)), out))


def duck(music, speech, low_db=2.0, mid_db=6.0, high_db=3.5):
    """Make room where speech lives, 350 Hz to 5 kHz, and leave weight and air almost alone."""
    bottom = shape(music, low(350))
    top = shape(music, high(5000))
    middle = music - bottom - top
    g = lambda db: 10 ** (-db * speech / 20)[:, None]  # noqa: E731
    return bottom * g(low_db) + middle * g(mid_db) + top * g(high_db)


def true_peak(x):
    return float(np.abs(resample_poly(np.concatenate([x[-64:], x, x[:64]]), 4, 1, axis=0)).max())


def limit(x, ceiling=0.84, window=0.0025):
    """Look-ahead limiter that also wraps, so the loop point keeps the same gain."""
    over = np.abs(resample_poly(np.concatenate([x[-64:], x, x[:64]]), 4, 1, axis=0)).max(1)[256:-256]
    peak = over[: len(x) * 4].reshape(-1, 4).max(1)
    need = np.minimum(1, ceiling / np.maximum(peak, 1e-9))
    n = 2 * round(window * SR) + 1
    g = uniform_filter1d(minimum_filter1d(need, 2 * n + 1, mode="wrap"), n, mode="wrap")
    slow = uniform_filter1d(minimum_filter1d(need, 8 * n + 1, mode="wrap"), 6 * n, mode="wrap")
    g = np.minimum(g, 0.5 * g + 0.5 * slow)
    return x * g[:, None], float(20 * np.log10(g.min()))


def measure(path):
    """EBU R128 through FFmpeg."""
    args = ["ffmpeg", "-hide_banner", "-i", str(path), "-map", "0:a:0", "-af", "ebur128=peak=true", "-f", "null", "-"]
    text = subprocess.run(args, capture_output=True, encoding="utf8", errors="replace", check=True).stderr
    tail = text[text.rindex("Summary:") :]
    grab = lambda name: float(re.search(name + r":\s+(-?[\d.]+|-inf)", tail)[1])  # noqa: E731
    return dict(lufs=grab("I"), range=grab("LRA"), peak=grab("Peak"))
