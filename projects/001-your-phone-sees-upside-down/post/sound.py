"""Original score, sound effects, ambience and mix. Everything is synthesised here with NumPy.

python post/sound.py    writes 48 kHz stems and the mix to renders/p001/audio
Replacing files in renders/p001/voice (or music.wav in assets) and rerunning is enough for a new version.
"""

import json
import re
import subprocess
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import butter, fftconvolve, sosfilt, sosfiltfilt

HERE = Path(__file__).resolve().parents[1]
WORK = HERE.parents[1] / "renders/p001"
OUT = WORK / "audio"
SR = 48000
LINE = json.loads((HERE / "timeline.json").read_text(encoding="utf8"))
N = round(LINE["seconds"] * SR)
AT = {s[0].split("-")[1]: s[1] for s in LINE["shots"]}
rng = np.random.default_rng(11)
stems = {k: np.zeros((N + 8 * SR, 2)) for k in ("narration", "music", "effects", "ambience")}
wet = np.zeros((N + 8 * SR, 2))  # shared room for effects


def filt(x, kind, freq, order=2):
    return sosfilt(butter(order, freq, kind, fs=SR, output="sos"), x, axis=0)


def put(stem, t, sig, gain=1.0, pan=0.0, room=0.0):
    i = round(t * SR)
    if sig.ndim == 1:
        a = (pan + 1) * np.pi / 4
        sig = np.stack([sig * np.cos(a), sig * np.sin(a)], 1) * 1.2
    if i < 0:
        sig, i = sig[-i:], 0
    sig = sig[: len(stems[stem]) - i]
    stems[stem][i : i + len(sig)] += sig * gain
    if room:
        wet[i : i + len(sig)] += sig * gain * room


def time(seconds):
    return np.arange(round(seconds * SR)) / SR


def hall(seconds, dark):
    t = time(seconds)
    ir = rng.standard_normal((len(t), 2)) * np.exp(-6.2 * t / seconds)[:, None]
    ir = filt(filt(ir, "low", dark), "high", 180)
    return ir / np.sqrt((ir**2).sum(0))


def ease(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


# ------------------------------------------------------------ instruments


def sweep(seconds, freqs, width=0.5, shape=None):
    """Noise whose colour moves through the given centre frequencies."""
    n, hop = round(seconds * SR), 512
    size = 2 * hop
    out = np.zeros((n + 2 * size, 2))
    win, f = np.hanning(size), np.fft.rfftfreq(size, 1 / SR)
    where = np.linspace(0, 1, len(freqs))
    for i in range(0, n + size, hop):
        c = np.exp(np.interp(i / n, where, np.log(freqs)))
        tilt = np.exp(-0.5 * (np.log2(np.maximum(f, 20) / c) / width) ** 2)
        spec = np.fft.rfft(rng.standard_normal((size, 2)), axis=0) * tilt[:, None]
        out[i : i + size] += np.fft.irfft(spec, axis=0) * win[:, None]
    out = out[:n]
    s = np.linspace(0, 1, n)
    env = shape(s) if shape else np.sin(np.pi * s) ** 2
    out *= env[:, None]
    return out / (np.abs(out).max() + 1e-9)


def ping(freq, decay=0.5, bright=1.0):
    """A small glass tap."""
    t = time(decay * 4)
    out = sum(a * np.sin(2 * np.pi * freq * r * t) * np.exp(-t * d / decay) for r, a, d in ((1, 1, 2.2), (2.76, 0.42 * bright, 3.6), (5.40, 0.20 * bright, 6), (8.9, 0.08 * bright, 9)))
    out[: SR // 1000] *= np.linspace(0, 1, SR // 1000)
    return out * 0.6


def click(freq=3200, ms=9, body=0.0):
    t = time(0.08)
    x = filt(rng.standard_normal(len(t)), "band", (freq * 0.6, min(freq * 1.7, 20000))) * np.exp(-t * 1000 / ms)
    if body:
        x += body * np.sin(2 * np.pi * freq * 0.13 * t) * np.exp(-t * 70)
    return x / np.abs(x).max()


def thunk(low=78, metal=1.0):
    t = time(0.7)
    f = low * (1 + 1.4 * np.exp(-t * 48))
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 13)
    x += metal * sum(a * np.sin(2 * np.pi * q * t) * np.exp(-t * d) for q, a, d in ((431, 0.30, 26), (918, 0.22, 34), (1547, 0.16, 42), (2630, 0.09, 55)))
    c = click(2500, 6)
    x[: len(c)] += 0.35 * c
    return x * 0.7


def boom(freq=46, seconds=2.4):
    t = time(seconds)
    f = freq * (1 + 1.0 * np.exp(-t * 9))
    phase = 2 * np.pi * np.cumsum(f) / SR
    return (np.sin(phase) + 0.30 * np.sin(2 * phase) + 0.14 * np.sin(3 * phase)) * np.exp(-t * 2.4) * ease(t / 0.012) * 0.7


def travel(seconds, notes):
    """A run of glass taps that carries a bundle of light from one place to another."""
    out = np.zeros((round((seconds + 1.6) * SR), 2))
    for k, f in enumerate(notes):
        s = (k / (len(notes) - 1)) ** 0.92 * seconds
        p, i = ping(f, 0.34, 0.6) * (0.45 + 0.55 * k / len(notes)), round(s * SR)
        a = (k / len(notes) * 1.2 - 0.6 + 1) * np.pi / 4  # left to right, as on screen
        out[i : i + len(p)] += (np.stack([p * np.cos(a), p * np.sin(a)], 1))[: len(out) - i]
    return out


# ------------------------------------------------------------ score, 96 bpm, sixteen bars of 2.5 s

BAR = 2.5
hz = lambda m: 440 * 2 ** ((m - 69) / 12)  # noqa: E731
CHORDS = [  # bass, then upper voices. The last bar leads back into the first
    (35, (54, 57, 61, 62)), (31, (54, 57, 59, 62)), (38, (54, 57, 61, 64)), (37, (52, 57, 59, 64)),
    (35, (54, 57, 61, 62)), (31, (54, 57, 59, 62)), (40, (55, 59, 62, 66)), (31, (55, 59, 62, 66)),
    (42, (54, 57, 62, 64)), (33, (52, 57, 62, 64)), (35, (54, 57, 61, 62)), (31, (54, 59, 62, 66)),
    (33, (52, 57, 61, 64)), (38, (54, 57, 62, 64)), (40, (55, 59, 62, 66)), (42, (54, 57, 61, 64)),
]  # fmt: skip
LEVEL = dict(  # bar by bar
    pad=[0.75, 0.8, 0.95, 0.95, 0.7, 0.7, 0.75, 0.75, 0.8, 1.0, 0.75, 0.8, 1.0, 1.0, 0.8, 0.8],
    pluck=[0.45, 0.6, 0.85, 0.85, 0.35, 0.5, 0.45, 0.55, 0.6, 0.85, 0.8, 0.95, 1.0, 0.9, 0.0, 0.35],
    bass=[0.0, 0.4, 0.8, 0.8, 0.35, 0.45, 0.5, 0.5, 0.6, 0.85, 0.7, 0.8, 0.9, 0.9, 0.5, 0.45],
    pulse=[0, 0, 0.5, 0.5, 0, 0, 0, 0, 0.3, 0.6, 0.8, 0.9, 1.0, 0.5, 0, 0],
)


def music():
    dry = np.zeros((N + 8 * SR, 2))
    soft = np.zeros_like(dry)

    def add(target, t, sig, g):
        i = round(t * SR)
        sig = sig[: len(target) - i]
        target[i : i + len(sig)] += sig * g

    for b, (root, tones) in enumerate(CHORDS):
        t0 = b * BAR
        t = time(BAR + 1.7)
        env = ease(t / 0.7) * (1 - ease((t - BAR) / 1.6))
        for k, note in enumerate(tones):
            for side, cents in ((0, -5), (1, 5)):
                f = hz(note) * 2 ** (cents / 1200) * (1 + 0.0009 * np.sin(2 * np.pi * 0.31 * t + k + side))
                phase = 2 * np.pi * np.cumsum(f) / SR
                glow = 0.6 + 0.4 * np.sin(2 * np.pi * 0.13 * (t + t0) + k)
                tone = sum(np.sin(h * phase + h) * h**-1.9 * (glow if h > 2 else 1) for h in range(1, 8))
                stereo = np.zeros((len(t), 2))
                stereo[:, side], stereo[:, 1 - side] = tone * env, tone * env * 0.35
                add(soft, t0, stereo, 0.050 * LEVEL["pad"][b])
        if LEVEL["bass"][b]:
            t = time(BAR)
            phase = 2 * np.pi * hz(root) * t
            tone = (np.sin(phase) + 0.42 * np.sin(2 * phase) + 0.16 * np.sin(3 * phase)) * ease(t / 0.05) * np.exp(-t * 0.75) * (1 - ease((t - BAR + 0.12) / 0.12))
            add(dry, t0, np.stack([tone, tone], 1), 0.15 * LEVEL["bass"][b])
        steps = [0, 2, 1, 3, 2, 1, 3, 2]
        for s in range(8):
            if s in (1, 5) and LEVEL["pluck"][b] < 0.5:
                continue
            note = tones[steps[(s + b) % 8]] + (12 if (s + b) % 3 else 24)
            t = time(1.3)
            f = hz(note)
            tone = (np.sin(2 * np.pi * f * t) * np.exp(-t * 5) + 0.25 * np.sin(2 * np.pi * 3.0 * f * t) * np.exp(-t * 16) + 0.5 * np.sin(np.pi * f * t) * np.exp(-t * 6)) * ease(t / 0.003)
            accent = (1.0 if s % 4 == 0 else 0.68) * rng.uniform(0.85, 1.08)
            when = t0 + s * BAR / 8 + rng.uniform(0, 0.006)
            for echo, (delay, g) in enumerate(((0, 1), (0.469, 0.36), (0.938, 0.15))):
                p = (0.35 if (s + echo) % 2 else -0.35) * (1 if echo else 0.5)
                a = (p + 1) * np.pi / 4
                add(soft if echo else dry, when + delay, np.stack([tone * np.cos(a), tone * np.sin(a)], 1), 0.085 * g * accent * LEVEL["pluck"][b])
        for s in range(4):
            if LEVEL["pulse"][b]:
                t = time(0.4)
                k = np.sin(2 * np.pi * np.cumsum(52 * (1 + 1.6 * np.exp(-t * 55))) / SR) * np.exp(-t * 15)
                add(dry, t0 + s * BAR / 4, np.stack([k, k], 1), 0.17 * LEVEL["pulse"][b])
                h = filt(rng.standard_normal(2400), "high", 7000) * np.exp(-time(0.05) * 90)
                add(dry, t0 + (s + 0.5) * BAR / 4, np.stack([h, h * 0.7], 1), 0.018 * LEVEL["pulse"][b])
    mix = dry + 0.85 * soft
    for c in (0, 1):
        room = fftconvolve(soft[:, c] + 0.5 * dry[:, c], hall(2.6, 4200)[:, c])[: len(mix)]
        mix[:, c] += 0.55 * room
    mix[: len(mix) - N] += mix[N:]  # tails return to the start, so the film loops
    mix[N:] = 0
    # A breath of near silence before the eye.
    t = np.arange(N) / SR
    gap = 1 - 0.80 * ease((t - 34.0) / 0.12) * (1 - ease((t - 35.7) / 1.0))
    mix[:N] *= gap[:, None]
    stems["music"][:N] += filt(mix[:N], "high", 38) * 1.0


# ------------------------------------------------------------ places


def ambience():
    t = np.arange(N) / SR
    noise = rng.standard_normal((N, 2))
    waves = np.zeros((N, 2))
    for period, phase, lo, hi, g in ((5.1, 0.3, 160, 900, 1.0), (7.3, 2.0, 300, 2600, 0.55), (3.7, 4.0, 1200, 6500, 0.20)):
        swell = 0.30 + 0.70 * (0.5 + 0.5 * np.sin(2 * np.pi * t / period + phase)) ** 2.2
        waves += filt(np.roll(noise, int(phase * 9000), 0), "band", (lo, hi)) * swell[:, None] * g
    waves /= np.abs(waves).max()
    room = filt(rng.standard_normal((N, 2)), "band", (60, 420))
    room /= np.abs(room).max()
    inside = lambda a, b, e=0.25: ease((t - a + e / 2) / e) * (1 - ease((t - b + e / 2) / e))  # noqa: E731
    sea = inside(AT["world"], AT["path"] - 0.5, 0.5) + inside(AT["home"], AT["eye"], 0.12)
    stems["ambience"][:N] += waves * 0.34 * np.clip(sea, 0, 1)[:, None]
    far = filt(waves, "low", 420) * 1.6
    stems["ambience"][:N] += far * 0.22 * (inside(-1, AT["world"], 0.4) + inside(37.0, 41, 1.2))[:, None]
    stems["ambience"][:N] += room * 0.10 * (inside(-1, AT["world"], 0.4) + inside(AT["path"], AT["home"], 0.4) + inside(AT["eye"], 41, 0.3))[:, None]


def effects():
    c, w, p, x, h, e = (AT[k] for k in ("chip", "world", "path", "pixels", "home", "eye"))
    late = lambda q: lambda s: ease(s / q) * (1 - ease((s - q) / (1 - q)))  # noqa: E731
    # 1. The picture shrinks to a chip, then the module closes over it.
    put("effects", 0.0, boom(52, 2.2), 0.30)
    put("effects", c + 0.55, sweep(2.0, (300, 1500, 500), 0.7, late(0.45)), 0.10, room=0.4)
    lands = dict(sensor=3.95, filter=4.02, L6=4.14, L5=4.26, L4=4.38, L3=4.50, L2=4.62, L1=4.74)
    put("effects", c + 3.3, sweep(1.5, (700, 2600, 1100), 0.8, late(0.7)), 0.08, room=0.3)
    put("effects", c + lands["sensor"], thunk(105, 0.5), 0.30, room=0.2)
    for i, k in enumerate(("filter", "L6", "L5", "L4", "L3", "L2", "L1")):
        put("effects", c + lands[k], ping((1175, 1319, 1480, 1760, 1976, 2217, 2349)[i], 0.16), 0.15, pan=-0.3 + 0.1 * i, room=0.5)
        put("effects", c + lands[k], click(3800 + 250 * i, 5), 0.13, pan=-0.3 + 0.1 * i)
    put("effects", c + 5.0, thunk(120, 1.2), 0.36, room=0.25)
    put("effects", c + 5.34, thunk(74, 1.0), 0.62, room=0.35)
    put("effects", c + 5.34, click(2100, 10, 0.6), 0.26)
    put("effects", c + 5.4, sweep(0.95, (260, 1300, 700), 0.8, late(0.62)), 0.18, room=0.3)
    # 2. Outside. The handset turns twice, then we fall into its lens.
    put("effects", w + 0.05, sweep(1.0, (900, 420), 0.6, late(0.3)), 0.12)
    put("effects", w + 1.02, click(1700, 8, 0.8), 0.13)
    put("effects", w + 3.45, sweep(1.1, (350, 1200, 600), 0.6, late(0.5)), 0.13)
    put("effects", w + 4.4, click(1500, 8, 0.8), 0.14)
    put("effects", w + 4.35, sweep(1.45, (180, 500, 2800), 0.7, lambda s: s**2.4 * (1 - ease((s - 0.95) / 0.05))), 0.34, room=0.3)
    put("effects", p - 0.02, boom(44, 2.6), 0.58)
    # 3. Glass elements part and close, then light makes two journeys.
    scale = (1175, 1319, 1480, 1760, 1976, 2349, 2637)
    for i in range(7):
        put("effects", p + 0.42 + 0.13 * i + 0.10, ping(scale[i], 0.5, 0.8), 0.10, pan=-0.6 + 0.2 * i, room=0.9)
        put("effects", p + 2.75 + 0.05 * i + 0.62, click(3300 + 300 * i, 5), 0.12, pan=-0.4 + 0.15 * i, room=0.2)
    put("effects", p + 3.15, sweep(0.8, (500, 1100, 600), 0.6, late(0.5)), 0.07)
    down = (2349, 2217, 1976, 1760, 1480, 1319, 1175, 988, 880, 740, 659, 587, 494)
    put("effects", p + 3.95, travel(2.15, down), 0.125, room=0.8)
    put("effects", p + 6.13, ping(440, 1.0, 0.5) , 0.26, pan=0.4, room=0.9)
    put("effects", p + 6.13, boom(62, 1.2), 0.30)
    put("effects", p + 7.05, sweep(0.8, (900, 400), 0.6, late(0.5)), 0.07)
    put("effects", p + 7.95, travel(1.45, down[::-1]), 0.125, room=0.8)
    put("effects", p + 9.43, ping(2349, 1.0, 0.5), 0.17, pan=0.4, room=0.9)
    put("effects", p + 9.43, boom(80, 1.0), 0.24)
    for f, d in ((440, 0), (1175, 0.05), (2349, 0.10)):  # both landings at once: the crossing
        put("effects", p + 10.95 + d, ping(f, 1.3, 0.4), 0.13, room=1.0)
    put("effects", p + 12.35, sweep(1.2, (420, 950, 700), 0.35, late(0.5)), 0.12, room=0.2)
    for k in range(9):  # focus motor
        put("effects", p + 12.45 + 0.075 * k, click(2400, 3), 0.045, pan=0.2)
    # 4. The picture breaks into cells, rises, and every row changes places.
    put("effects", x + 0.95, click(2600, 12, 0.5), 0.30, room=0.3)
    put("effects", x + 0.95, ping(1760, 0.25), 0.12, room=0.5)
    for s in np.sort(rng.beta(2, 2.2, 90)) * 1.5:
        put("effects", x + 1.05 + s, click(rng.uniform(2600, 6200), 3), 0.035 * rng.uniform(0.5, 1.3), pan=rng.uniform(-0.8, 0.8), room=0.15)
        if rng.random() < 0.28:
            put("effects", x + 1.05 + s, ping(rng.choice([587, 740, 880, 1175, 1480, 1760]) * 2, 0.10), 0.032, pan=rng.uniform(-0.8, 0.8), room=0.5)
    put("effects", x + 4.3, sweep(1.85, (260, 1700, 420), 0.7, late(0.5)), 0.22, room=0.3)
    for r in range(120):
        when = 4.35 + 0.40 * abs(2 * (r + 0.5) / 120 - 1) + 0.30 + 0.70 * r / 120
        put("effects", x + when, click(1900 + 16 * r, 3.2), 0.050 * rng.uniform(0.6, 1.2), pan=r / 60 - 1)
    put("effects", x + 6.03, thunk(96, 0.7), 0.42, room=0.3)
    # 5. The shutter.
    put("effects", h + 0.92, click(2300, 14, 0.9), 0.52, room=0.15)
    put("effects", h + 1.005, click(3400, 9, 0.5), 0.40, room=0.15)
    put("effects", h + 0.93, sweep(0.10, (3000, 1800), 0.8), 0.09)
    # 6. Two heartbeats, a fall through the pupil, and the first frame again.
    for beat, g in ((0.12, 0.62), (0.40, 0.42), (1.12, 0.55), (1.40, 0.36)):
        put("effects", e + beat, boom(50, 0.7), g)
    put("effects", e + 1.35, sweep(1.35, (160, 420, 2300), 0.7, lambda s: s**2.2 * (1 - ease((s - 0.93) / 0.07))), 0.30, room=0.3)
    put("effects", e + 2.62, boom(42, 2.8), 0.55)
    for i, f in enumerate((494, 587, 880, 1175)):
        put("effects", e + 3.0 + 0.16 * i, ping(f, 1.1, 0.3), 0.07, pan=-0.4 + 0.25 * i, room=1.0)
    put("effects", e + 4.85, sweep(0.95, (300, 900), 0.6, lambda s: s**2), 0.07)
    for k in (0, 1):
        stems["effects"][:, k] += 0.42 * fftconvolve(wet[:, k], hall(1.9, 6500)[:, k])[: len(wet)]
    tail = np.linspace(1, 0, round(0.05 * SR))[:, None]
    stems["effects"][N - len(tail) : N] *= tail


def narration():
    room = hall(0.42, 5200)
    for key, start in LINE["voice"].items():
        a, rate = sf.read(WORK / f"voice/{key}.wav")
        if rate != SR:
            raise ValueError(f"{key}.wav must be 48 kHz")
        a = a if a.ndim == 1 else a.mean(1)
        a = sosfiltfilt(butter(2, 75, "high", fs=SR, output="sos"), a)
        a = a + 0.28 * filt(a, "high", 3800, 1)  # a little presence for phone speakers
        level = np.sqrt(np.maximum(sosfiltfilt(butter(1, 9, fs=SR, output="sos"), a * a), 1e-9))
        a = a * np.minimum(1, (0.085 / np.maximum(level, 0.085)) ** 0.42)  # gentle levelling
        a = a / np.sqrt(np.mean(a[np.abs(a) > 0.01] ** 2)) * 0.115
        a = 0.36 * np.tanh(a / 0.36)  # rounds the few tallest peaks before the limiter sees them
        put("narration", start, a / 1.2 * np.sqrt(2), 1.0)
        wetter = np.stack([fftconvolve(a, room[:, k]) for k in (0, 1)], 1)
        put("narration", start, wetter, 0.045)


def measure(path):
    text = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(path), "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, encoding="utf8", errors="replace", check=True).stderr
    tail = text[text.rindex("Summary:") :]
    grab = lambda name: float(re.search(name + r":\s+(-?[\d.]+)", tail)[1])  # noqa: E731
    return dict(lufs=grab("I"), range=grab("LRA"), peak=grab("Peak"))


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    narration()
    own = HERE / "assets/music.wav"
    if own.exists():  # a licensed or commissioned replacement, 48 kHz stereo, at least as long as the film
        stems["music"][:N] += sf.read(own)[0][:N]
    else:
        music()
    ambience()
    effects()
    voice = np.abs(stems["narration"][:N]).max(1)
    duck = sosfiltfilt(butter(1, 2.2, fs=SR, output="sos"), (voice > 0.012).astype(float))
    duck = np.clip(duck, 0, 1)[:, None]
    parts = dict(narration=stems["narration"][:N], music=stems["music"][:N] * (1 - 0.46 * duck) * 0.85,
                 effects=stems["effects"][:N] * (1 - 0.30 * duck), ambience=stems["ambience"][:N] * (1 - 0.35 * duck))  # fmt: skip
    raw = OUT / "raw.wav"
    sf.write(raw, sum(parts.values()), SR, subtype="FLOAT")
    gain = 10 ** ((-14.0 - measure(raw)["lufs"]) / 20)
    for _ in range(3):  # the limiter costs a little loudness, so approach the target from below
        sf.write(raw, sum(parts.values()) * gain, SR, subtype="FLOAT")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(raw), "-af", "aresample=192000,alimiter=limit=0.80:attack=4:release=70:level=false,aresample=48000", "-c:a", "pcm_s24le", str(OUT / "mix.wav")], check=True)
        got = measure(OUT / "mix.wav")
        gain *= 10 ** ((-14.0 - got["lufs"]) / 20)
    for name, a in parts.items():
        sf.write(OUT / f"stem-{name}.wav", a * gain, SR, subtype="PCM_24" if np.abs(a * gain).max() < 1 else "FLOAT")
    raw.unlink()
    report = dict(mix=got, stems={n: measure(OUT / f"stem-{n}.wav") for n in parts})
    (OUT / "levels.json").write_text(json.dumps(report, indent=1))
    print(json.dumps(report))
