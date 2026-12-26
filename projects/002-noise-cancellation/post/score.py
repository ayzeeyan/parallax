"""The noise, its opposite, the music and the mix. Every note, cue and level is data here.

python post/score.py            everything, 48 kHz, in renders/p002/audio
python post/score.py --mix      reuse the rendered music and effects stems, rebuild signals, narration and mixes only

The cancellation is real arithmetic inside the mix. ENGINE is one signal. COPY is the same signal reversed, 14
microseconds late and 3.5 percent quieter. The film never turns the engine down to make the quiet, it adds the copy.
Each channel cancels by itself, so nothing depends on stereo.

100 bpm, 66 beats. The engine fires at 73.43 Hz, a D, and the score is in D. The channel motif A F# E D falls for the
noise. Its mirror B D E F# rises for the copy. The music stops dead at 18.6 s, so the experiment is heard alone.
"""

import json
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

HOME = Path(__file__).resolve().parents[1]
ROOT = HOME.parents[1]
sys.path[:0] = [str(ROOT), str(HOME / "kit")]
import drone  # noqa: E402
from studio import score as s  # noqa: E402

WORK = ROOT / "renders/p002"
OUT = WORK / "audio"
LINE = json.loads((HOME / "timeline.json").read_text(encoding="utf8"))
LONG, BEAT = LINE["seconds"], 60 / LINE["bpm"]
AT = {name: start for name, start, _ in LINE["shots"]}
LEVELS = dict(pads=0.26, keys=0.57, bass=0.48, percussion=0.62)
ENGINE_LEVEL, CLAP_LEVEL = 0.42, 0.42
rng = np.random.default_rng(29)
N = round(LONG * s.SR)
T = np.arange(N) / s.SR


# ---------------------------------------------------------------- the experiment


def engine():
    """Cabin drone: exact partials of one firing frequency, breathing slowly, over a bed of rushing air. It loops."""
    out = np.zeros((N, 2))
    first = {h: (a, p) for h, a, p in drone.PARTIALS}
    for h in range(1, 25):
        f = h * drone.F0
        a, p = first.get(h, (0.20 * (3 / h) ** 0.72 * rng.uniform(0.6, 1.15), rng.uniform(0, 2 * np.pi)))
        a *= 1 + 0.9 * np.exp(-0.5 * (np.log2(f / 440) / 0.55) ** 2)  # a body resonance that small speakers can carry
        whole = rng.integers(9, 34)  # slow beats, whole turns per loop
        breath = 1 + 0.22 * np.sin(2 * np.pi * whole * T / LONG + rng.uniform(0, 6.28))
        side = 0.10 * np.sin(2 * np.pi * rng.integers(3, 12) * T / LONG + rng.uniform(0, 6.28))
        x = a * breath * np.sin(2 * np.pi * f * T + p)
        out += np.stack([x * (1 + side), x * (1 - side)], 1)
    rush = lambda f: s.high(90)(f) * s.low(420, 1)(f) * s.low(2600, 2)(f)  # noqa: E731
    mid, wide = rng.standard_normal(N), rng.standard_normal((N, 2))
    air = s.shape(mid[:, None] * 0.8 + wide * 0.45, rush)
    out = out / out.std() + 0.62 * air / air.std()
    return out / out.std() * 0.16


def opposite(x):
    """Reversed, late by drone.LAG and quieter by drone.GAIN. The delay is exact, through the spectrum."""
    f = np.fft.rfftfreq(len(x), 1 / s.SR)
    return -drone.GAIN * np.fft.irfft(np.fft.rfft(x, axis=0) * np.exp(-2j * np.pi * f * drone.LAG)[:, None], len(x), axis=0)


def place(keys):
    return drone.level(keys, T)[:, None]


# Where the listener stands: at the ear, out in the room, or beside the circuit board.
AT_EAR = ((0, 1), (4.74, 1), (4.86, 0), (18.52, 0), (18.62, 1), (LONG, 1))
IN_ROOM = ((0, 0), (4.74, 0), (4.95, 1), (10.9, 1), (11.5, 0), (LONG, 0))
IN_CUP = ((0, 0), (11.2, 0), (11.6, 1), (17.6, 1), (18.6, 0), (LONG, 0))


def experiment():
    """Noise and copy as they reach the listener, still separate, so their sum can be checked."""
    noise = engine()
    copy = opposite(noise)
    room = s.shape(noise, lambda f: s.high(120)(f) * s.bell(900, 2.0, 1.2)(f))
    wire = s.shape(noise, lambda f: s.high(260, 2)(f) * s.low(1500, 2)(f))
    heard = noise * place(drone.NOISE) * place(AT_EAR) + 0.50 * room * place(IN_ROOM) + 0.26 * wire * place(IN_CUP)
    return heard, copy * place(drone.COPY) * place(AT_EAR), noise, copy


def clap():
    """Two hands, three close contacts and a short room. Bright and brief, nothing like the drone."""
    t = s.clock(0.5)
    x = np.zeros(len(t))
    for delay, g in ((0, 0.55), (0.0085, 0.7), (0.017, 1.0)):
        i = round(delay * s.SR)
        d = t[: len(t) - i]
        burst = s.lane(rng.standard_normal(len(d)), "band", (750, 3400))
        x[i:] += g * burst / burst.std() * (np.exp(-d * 150) + 0.10 * np.exp(-d * 26)) * np.minimum(1, d / 0.0006)
    x += 0.7 * np.sin(2 * np.pi * 210 * t) * np.exp(-t * 60)
    return x / np.abs(x).max()


# ---------------------------------------------------------------- composition, times in beats

NOISE_, COPY_ = (81, 78, 76, 74), (71, 74, 76, 78)

CHORDS = [  # start, end, notes, brightness, level
    (6.2, 8, (59, 62, 66), 0.22, 0.45),
    (8, 11, (43, 55, 59, 62, 66), 0.34, 0.74), (11, 14, (45, 57, 59, 62, 64), 0.40, 0.78), (14, 17, (47, 54, 57, 62, 64), 0.42, 0.78), (17, 19, (45, 55, 59, 62, 64), 0.60, 0.92),
    (19, 22, (47, 54, 57, 61, 66), 0.46, 0.84), (22, 24, (43, 55, 57, 59, 66), 0.52, 0.86), (24, 26.5, (50, 57, 62, 64, 66), 0.78, 1.05),
    (26.5, 29, (52, 55, 59, 62, 66), 0.50, 0.85), (29, 30.85, (45, 57, 61, 64, 67), 0.90, 1.05),
    (47, 51, (50, 57, 62), 0.16, 0.32), (55, 58, (47, 54, 62, 66), 0.24, 0.62), (58, 60, (43, 55, 59, 62), 0.26, 0.62), (60, 62.4, (50, 57, 62, 64, 66), 0.40, 0.72),
]  # fmt: skip

BASS = [  # start, length, note, level
    (8, 1.7, 31, 0.8), (10, 0.8, 31, 0.5), (11, 1.6, 33, 0.8), (13, 0.8, 33, 0.55), (14, 1.7, 35, 0.8), (16, 0.7, 35, 0.6), (17, 1.7, 33, 0.95),
    (19, 1.4, 35, 1.0), (20.5, 0.6, 35, 0.6), (21.25, 0.6, 42, 0.6), (22, 1.7, 31, 0.9), (24, 1.4, 38, 1.0), (25.5, 0.7, 38, 0.7),
    (26.5, 1.4, 40, 0.85), (28, 0.8, 40, 0.6), (29, 1.7, 33, 1.05), (60, 2.0, 38, 0.55),
]  # fmt: skip

# Muted strings. One character per sixteenth: digits pick a chord tone, letters the same an octave up.
STRINGS = [(11, "0..2..1...3."), (14, "0..2..1..3.2"), (17, "0.2.4.1."), (19, "0.2.41.3.b.2"), (22, "0.2.41.3"), (24, "0.3.b.2.4."), (26.5, "0.2.41.3.b"), (29, "0.2.4.b")]
# Two hands, eight sixteenths each: k kick, x and o small steel ratchets, s shaker.
BEATS = {(11, 14): ("k.......", "s.s.s.s."), (14, 18): ("k.....k.", "s.x.s.o."), (19, 24): ("k..k..k.", "xsosxsos"), (24, 26.5): ("k...k...", "s.x.s.x."), (26.5, 30): ("k..k..k.", "xsosxsox")}


def chord_at(beat):
    return next(c[2] for c in CHORDS if c[0] <= beat + 1e-6 < c[1])


def bells(track, notes, beats, gain, kind=s.glass, velocity=0.7, pan=(-0.4, 0.4), shift=0):
    for i, (n, b) in enumerate(zip(notes, beats)):
        track.add(b * BEAT, kind(n + shift, velocity), gain, np.interp(i, (0, max(len(notes) - 1, 1)), pan), 0.6)


def music():
    pads, keys, lows, drums = (s.Track(LONG) for _ in range(4))
    for a, b, notes, bright, level in CHORDS:
        for note in notes:
            pads.add(a * BEAT - 0.12, s.pad(rng, note, (b - a) * BEAT, bright, 0.35, 0.8 if b != 30.85 else 0.10), 0.30 * level, 0, 0.5)
    for a, length, note, level in BASS:
        lows.add(a * BEAT, s.bass(note, length * BEAT), 0.55 * level)
    for start, row in STRINGS:
        for i, c in enumerate(row):
            if c != ".":
                b = start + i / 4
                notes = [n for n in chord_at(b) if n > 50]
                note = notes["abcde".index(c) % len(notes)] + 12 if c.isalpha() else notes[int(c) % len(notes)]
                keys.add(b * BEAT + rng.normal(0, 0.002), s.string(rng, note, rng.uniform(0.5, 0.8), 0.55), 0.20, rng.uniform(-0.5, 0.5), 0.35)
    bells(keys, COPY_[:2], (6.1, 6.85), 0.17, pan=(0.2, -0.2))  # the first quiet, a question
    bells(keys, NOISE_, (8.0, 8.75, 9.5, 11.0), 0.20, pan=(-0.5, 0.4))
    bells(keys, NOISE_, (8.0, 8.75, 9.5, 11.0), 0.15, s.felt, 0.5, (-0.5, 0.4), -12)
    bells(keys, (81, 83, 86), (17.0, 17.5, 18.0), 0.12, pan=(-0.2, 0.3))
    bells(keys, NOISE_, (19.5, 20.25, 21.0, 22.0), 0.19, pan=(-0.7, -0.2))
    bells(keys, COPY_, (24.0, 24.75, 25.5, 26.0), 0.21, pan=(0.7, 0.2))  # the mirror image
    bells(keys, COPY_, (24.0, 24.75, 25.5, 26.0), 0.15, s.felt, 0.5, (0.7, 0.2), -12)
    bells(keys, NOISE_, (26.75, 27.5, 28.25, 29.5), 0.15, pan=(-0.8, -0.1))  # both at once, moving against each other
    bells(keys, COPY_, (26.75, 27.5, 28.25, 29.5), 0.15, pan=(0.8, 0.1))
    bells(keys, (62, 69), (47.0, 49.0), 0.10, s.felt, 0.4)
    # The last line. The two phrases meet on E and rest together on D.
    last = (55.3, 57.3, 59.0, 61.0)
    bells(keys, (81, 78, 76, 74), last, 0.21, s.felt, 0.7, (-0.5, 0.0))
    bells(keys, (71, 74, 76, 74), last, 0.17, s.felt, 0.6, (0.5, 0.0))
    bells(keys, (86,), (61.0,), 0.06)
    for (a, b), (one, two) in BEATS.items():
        for k in range(round((b - a) * 4)):
            t = (a + k / 4) * BEAT
            if one[k % 8] == "k":
                drums.add(t, s.kick(1.0 if k % 8 == 0 else 0.75), 0.34 if k % 8 == 0 else 0.22)
            late, v = rng.normal(0.002, 0.003), rng.uniform(0.7, 1.05)
            if two[k % 8] == "x":
                drums.add(t + late, s.ratchet(rng, 2350, 1), 0.085 * v, 0.35, 0.18)
            elif two[k % 8] == "o":
                drums.add(t + late, s.ratchet(rng, 1480, 1.3), 0.10 * v, -0.35, 0.18)
            elif two[k % 8] == "s":
                drums.add(t + late, s.shaker(rng, v), 0.10, 0.15, 0.1)
    drums.add(19 * BEAT, s.kick(1.8), 0.46)
    room, plate = s.hall(rng, 2.4, 4600), s.hall(rng, 1.0, 6500, 0.5)
    out = dict(pads=pads.out(room, 0.85), keys=keys.out(room, 0.8), bass=lows.out(), percussion=drums.out(plate, 0.7))
    stop = 1 - drone.level(((0, 0), (18.50, 0), (18.62, 1), (27.6, 1), (28.0, 0), (37.25, 0), (37.85, 1), (LONG, 1)), T)[:, None]
    begin = drone.level(((0, 0), (3.5, 0), (3.6, 1), (LONG, 1)), T)[:, None]
    out["pads"] = s.shape(out["pads"], lambda f: s.high(130)(f) * s.bell(320, -2.5, 0.8)(f))
    out["keys"] = s.shape(out["keys"], lambda f: s.high(150)(f) * s.bell(2900, -1.5, 0.6)(f))
    out["bass"] = s.shape(out["bass"], s.high(34, 3))
    return {k: v * stop * begin for k, v in out.items()}


# ---------------------------------------------------------------- picture-led sound


def rise(power):
    return lambda q: q**power * (1 - s.ease((q - 0.95) / 0.05))


def swell(peak):
    return lambda q: s.ease(q / peak) * (1 - s.ease((q - peak) / (1 - peak)))


def effects():
    e = s.Track(LONG)
    p, x = AT["port"], AT["inside"]
    # Into the cup: the pad closes round the ear.
    e.add(0.9, s.moved(s.air(rng, 2.2, (200, 700, 260), 0.7, swell(0.7)), 0.4, -0.1), 0.07, room=0.2)
    e.add(3.02, s.thunk(rng, 66, 0.1), 0.20)
    # Down to the pinhole.
    e.add(p + 2.6, s.air(rng, 2.4, (180, 520, 1500), 0.7, swell(0.8)), 0.09, room=0.3)
    e.add(p + 5.1, s.air(rng, 1.5, (300, 900, 3200), 0.6, rise(2.4)), 0.15, room=0.3)
    # The cup comes apart, one part after another, and the lid slides away.
    e.add(x, s.thunk(rng, 84, 1.0), 0.30, room=0.3)
    for i, t in enumerate((0.03, 0.08, 0.15, 0.17, 0.25, 0.35)):
        e.add(x + t, s.click(rng, 1700 + 420 * i, 9, 0.7), 0.13, -0.5 + 0.2 * i, 0.25)
        e.add(x + t + 0.62, s.ratchet(rng, 1500 + 300 * i, 0.7), 0.06, -0.5 + 0.2 * i, 0.3)
    e.add(x + 1.3, s.moved(s.air(rng, 1.0, (420, 1300, 500), 0.6, swell(0.45)), -0.1, -0.9), 0.08, room=0.3)
    # Two signals run along the copper, one falling, one rising.
    e.add(x + 1.2, s.moved(s.air(rng, 1.4, (2900, 1900, 1100), 0.10, swell(0.8)), -0.3, 0), 0.06, room=0.5)
    e.add(x + 2.62, s.click(rng, 2300, 10, 0.6), 0.16, room=0.3)
    e.add(x + 3.0, s.click(rng, 3100, 8, 0.4), 0.13, room=0.3)
    e.add(x + 3.0, s.moved(s.air(rng, 1.8, (1100, 2000, 3300), 0.10, swell(0.8)), 0, 0.4), 0.06, room=0.5)
    e.add(x + 3.7, s.air(rng, 1.3, (240, 800, 300), 0.7, swell(0.5)), 0.07, room=0.3)
    e.add(x + 6.2, s.air(rng, 1.0, (260, 800, 2400), 0.7, rise(2.2)), 0.12, room=0.2)  # draws into the cut
    e.add(18.6, s.thunk(rng, 58, 0.15), 0.22)
    e.add(20.1, s.click(rng, 1500, 7, 0.8), 0.07)
    e.add(38.55, s.click(rng, 1250, 9, 0.9), 0.10, room=0.15)  # the headphone is switched off
    out = s.shape(e.out(s.hall(rng, 1.6, 6500), 0.8), s.high(32, 2))
    c = s.Track(LONG)
    c.add(drone.CLAP, clap(), CLAP_LEVEL, 0, 0.22)
    late = opposite(np.pad(clap(), (round(0.16 * s.SR), 0))[:, None])[:, 0]  # the driver's answer, far too late and mostly gone
    c.add(drone.CLAP, s.lane(late, "low", 500), CLAP_LEVEL * 0.12)
    return out, c.out(s.hall(rng, 0.9, 5200, 0.7), 0.9)


def narration(starts=LINE["voice"]):
    n = s.Track(LONG)
    for key, start in starts.items():
        a, rate = sf.read(WORK / f"voice/{key}.wav")
        if rate != s.SR:
            raise ValueError(f"{key}.wav must be 48 kHz")
        a = np.pad(a if a.ndim == 1 else a.mean(1), (0, 2400))
        a = s.shape(a, lambda f: s.high(80)(f) * s.bell(210, 1.0, 0.6)(f) * s.bell(420, -1.5, 0.5)(f) * s.bell(3600, 2.2, 0.8)(f) * s.bell(7200, -1.5, 0.35)(f))
        level = np.sqrt(np.maximum(s.uniform_filter1d(a * a, round(0.18 * s.SR)), 1e-9))
        loud = np.sqrt(np.mean(a[np.abs(a) > 0.01] ** 2))
        a = a * np.clip((loud / np.maximum(level, loud * 0.5)) ** 0.30, 0.82, 1.2)
        a = 0.42 * np.tanh(a / np.sqrt(np.mean(a[np.abs(a) > 0.01] ** 2)) * 0.13 / 0.42)
        # Close and dry inside the quiet cup, a little more room outside it.
        n.add(start, a, 0.92 if start > 25 else 1.0, 0, 0.035 if start > 18 else 0.06)
    return n.out(s.hall(rng, 0.35, 5200, 0.6), 0.9)


def master(parts, dest, target=-14.0):
    """Raise to the loudness target, then hold true peaks. Quiet passages keep their distance."""
    total, gain = sum(parts.values()), 1.0
    for _ in range(5):
        out, reduction = s.limit(np.tanh(total * gain * 0.6) / 0.6)
        sf.write(dest, out, s.SR, subtype="PCM_24")
        got = s.measure(dest)
        gain *= 10 ** ((target - got["lufs"]) / 20)
        if abs(target - got["lufs"]) < 0.08:
            break
    return dict(got, limiter_db=round(reduction, 2)), gain


def assemble(starts=LINE["voice"]):
    """Every part of the mix at its final balance, before mastering."""
    load = lambda name: sf.read(OUT / f"{name}.wav")[0]  # noqa: E731
    voice = narration(starts)
    speech = s.presence(voice)
    dip = 10 ** (-3.5 * speech * drone.level(((0, 1), (18.5, 1), (18.6, 0.6), (LONG, 1)), T) / 20)[:, None]
    noise, copy, engine_, opposite_ = experiment()
    noise, copy = (ENGINE_LEVEL * a * dip for a in (noise, copy))  # one fader for both, or they would not cancel
    raw = {k: load(f"source-music-{k}") for k in ("pads", "keys", "bass", "percussion")}
    parts = {k: s.duck(a, speech, 3.0, 9.0, 5.0) * LEVELS[k] for k, a in raw.items()}
    fx = 1.1 * load("source-effects") * 10 ** (-3.0 * speech / 20)[:, None]
    full = dict(narration=voice, music=sum(parts.values()), effects=fx, clap=load("source-clap"), noise=noise, copy=copy)
    return full, parts, sum(a * LEVELS[k] for k, a in raw.items()), engine_, opposite_


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    save = lambda name, a: sf.write(OUT / f"{name}.wav", a, s.SR, subtype="FLOAT")  # noqa: E731
    if "--mix" not in sys.argv:
        for name, a in music().items():
            save(f"source-music-{name}", a)
        for name, a in zip(("effects", "clap"), effects()):
            save(f"source-{name}", a)
    full, parts, dry, engine_, opposite_ = assemble()
    report = {}
    report["mix"], gain = master(full, OUT / "mix.wav")
    report["music-master"], _ = master(dict(music=dry), OUT / "music-master.wav", -16.0)
    # The experiment on its own, four seconds each: engine, copy, both.
    seg, quiet = round(4 * s.SR), np.zeros((round(0.5 * s.SR), 2))
    edge = np.minimum(1, np.minimum(np.arange(seg), np.arange(seg)[::-1]) / (0.05 * s.SR))[:, None]
    one, two = engine_[:seg] * edge, opposite_[:seg] * edge
    sf.write(OUT / "demonstration.wav", np.concatenate([one, quiet, two, quiet, one + two]), s.SR, subtype="PCM_24")
    for name, a in [*full.items(), *((f"music-{k}", v) for k, v in parts.items())]:
        a = a * gain
        sf.write(OUT / f"stem-{name}.wav", a, s.SR, subtype="PCM_24" if np.abs(a).max() < 1 else "FLOAT")
        report[f"stem-{name}"] = s.measure(OUT / f"stem-{name}.wav")
    (OUT / "levels.json").write_text(json.dumps(report, indent=1), encoding="utf8")
    for name, row in report.items():
        print(f"{name:18}", row)
