"""The composition and sound design for this film. Every note, cue and level is data here.

python post/score.py            music, effects, ambience, narration and both mixes, 48 kHz, in renders/p001b/audio
python post/score.py --mix      reuse the rendered music and effects stems, rebuild narration and mixes only

100 bpm, 56 beats, cuts on beats 6, 14, 32, 41 and 44.
The channel motif is four falling notes, A F# E D. Its mirror rises, B D E F#. Together they meet on E and swap
places, which is what the light does. Amber falls with the light from the top, cyan rises with the light from below.
"""

import json
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

HOME = Path(__file__).resolve().parents[1]
ROOT = HOME.parents[1]
sys.path[:0] = [str(ROOT), str(HOME / "post")]
from edit import AT, LINE, when  # noqa: E402
from studio import score as s  # noqa: E402

WORK = ROOT / "renders/p001b"
OUT = WORK / "audio"
LONG, BEAT = LINE["seconds"], 60 / LINE["bpm"]
LEVELS = dict(pads=0.29, keys=0.66, bass=0.50, percussion=0.72)  # the only mix faders for the score
rng = np.random.default_rng(21)


# ---------------------------------------------------------------- composition, times in beats

AMBER, CYAN = (81, 78, 76, 74), (71, 74, 76, 78)

CHORDS = [  # start, end, notes, brightness, level
    (0, 4, (47, 54, 57, 61, 62), 0.22, 0.62), (4, 6, (43, 54, 57, 59, 62), 0.28, 0.66),
    (6, 10, (52, 55, 59, 62, 66), 0.30, 0.66), (10, 14, (45, 55, 59, 62, 64), 0.52, 0.86),
    (14, 18, (47, 54, 57, 61, 66), 0.40, 0.74), (18, 22, (43, 55, 57, 59, 62), 0.34, 0.68), (22, 24, (42, 54, 57, 62, 64), 0.38, 0.70),
    (24, 27, (52, 55, 59, 62, 66), 0.44, 0.74), (27, 29.6, (45, 57, 59, 62, 64, 67), 0.60, 0.66),
    (30, 32, (50, 57, 62, 64, 66, 69), 0.95, 1.15), (32, 35, (50, 57, 61, 64, 66), 0.55, 0.80),
    (35, 38, (47, 57, 59, 62, 66), 0.48, 0.78), (38, 39.5, (43, 57, 59, 62, 66), 0.55, 0.84), (39.5, 41, (45, 57, 61, 64, 69), 0.72, 0.95),
    (41, 43.5, (50, 57, 62, 66, 69), 0.50, 0.72),
    (44, 48, (46, 53, 57, 60, 62), 0.26, 0.86), (48, 52, (43, 53, 57, 58, 62), 0.28, 0.84), (52, 56, (42, 52, 57, 59, 61), 0.34, 0.84),
]  # fmt: skip

BASS = [  # start, length, note, level
    (6, 1.6, 40, 0.5), (8, 0.8, 40, 0.42), (9.5, 0.45, 38, 0.4), (10, 1.6, 33, 0.62), (12, 1.5, 33, 0.7),
    (14, 1.8, 35, 1.0), (16, 0.7, 35, 0.72), (17, 0.8, 42, 0.6), (18, 1.7, 31, 0.8), (20, 0.8, 31, 0.6), (21.4, 1.0, 38, 0.8), (22.5, 1.2, 42, 0.6),
    (24, 1.4, 40, 0.75), (25.5, 0.6, 40, 0.55), (26.25, 0.7, 42, 0.62), (27, 1.4, 33, 0.8),
    (30, 1.9, 38, 1.05), (32, 1.4, 38, 0.8), (33.5, 1.2, 37, 0.7), (35, 1.4, 35, 0.8), (36.5, 1.2, 35, 0.65), (38, 1.3, 31, 0.8), (39.6, 1.3, 33, 0.95),
    (41, 2.2, 38, 0.7), (44, 3.4, 34, 0.62), (48, 3.4, 31, 0.62), (52, 3.3, 30, 0.60),
]  # fmt: skip

# Muted strings. One character per sixteenth: digits pick a chord tone from low to high, letters pick it an octave up.
STRINGS = [
    (6, "0..2..1...3..2.."), (10, "0..2.1..3..2.4.3"),
    (14, "0.2.4..1..3.b..."), (18, "0..2....1..3...."), (22, "0..2.1.."), (24, "0..3.1..4..2"), (27, "0.2.3.4.b."),
    (32, "0.2.41.3.2b."), (35, "0.3.12.4.1c."), (38, "0.2.4."), (39.5, "0.1.2b"),
]  # fmt: skip

# Percussion per half bar of eight sixteenths. k kick, x escapement, o its lower partner, s shaker.
BEATS = {
    (6, 10): ("k.......", "....x..."), (10, 13): ("k.....k.", "..x..x.x"),
    (14, 18): ("k..k..k.", "x.ox.x.o"), (18, 22): ("k.....k.", "..x...o."), (22, 24): ("k..k....", "..x.x..o"),
    (24, 28): ("k.....k.", "x..o..x."),
    (32, 38): ("k..k..k.", "xsoxsxos"), (38, 40): ("k..k..kk", "xsxoxsxx"),
}


def bells(track, notes, beats, level, voice=s.glass, room=0.7, pan=(-0.3, 0.3), octave=0):
    for k, (note, beat) in enumerate(zip(notes, beats)):
        human = rng.normal(0, 0.004)
        track.add(beat * BEAT + human, voice(note + octave, 0.62 + 0.08 * (k == len(notes) - 1)), level, np.interp(k, (0, len(notes) - 1), pan), room)


def music():
    pads, keys, lows, drums = (s.Track(LONG) for _ in range(4))
    for a, b, notes, bright, level in CHORDS:
        for note in notes:
            weight = 0.8 if note < 50 else 1.0
            pads.add(a * BEAT - 0.06, s.pad(rng, note, (b - a) * BEAT, bright, 0.24 if a in (14, 30) else 0.55, 1.1), 0.23 * level * weight, room=0.45)
    for a, length, note, level in BASS:
        lows.add(a * BEAT, s.bass(note, length * BEAT, 0.75), 0.42 * level)
    chord_at = lambda beat: next(c[2] for c in reversed(CHORDS) if c[0] <= beat)  # noqa: E731
    for start, pattern in STRINGS:
        for k, ch in enumerate(pattern):
            if ch == ".":
                continue
            beat = start + k / 4
            tones = chord_at(beat)[1:]
            note = tones[int(ch) % len(tones)] if ch.isdigit() else tones["abcde".index(ch) % len(tones)] + 12
            loud = (0.9 if k % 4 == 0 else 0.62) * rng.uniform(0.88, 1.08)
            t, pan = beat * BEAT + rng.normal(0, 0.005) + (0.010 if k % 4 == 2 else 0), 0.55 * np.sin(k * 1.9)
            tone = s.string(rng, note, loud, 0.42)
            keys.add(t, tone, 0.36, pan, 0.35)
            for n, g in ((1, 0.28), (2, 0.11)):  # dotted echo, darker and opposite each time
                keys.add(t + n * 0.75 * BEAT, s.lane(tone, "low", 2400 / n, 1), 0.36 * g, -pan if n % 2 else pan, 0.5)

    # The motif. A falling question at the opening, then its unfinished mirror.
    bells(keys, AMBER, (0, 0.5, 1.0, 2.0), 0.20)
    bells(keys, CYAN[:3], (8.5, 9.0, 9.75), 0.17, pan=(0.3, -0.3))
    # The lens opens: seven quick glass notes, one per element, on the frames where they part.
    for i, note in enumerate((66, 69, 71, 73, 74, 78, 81)):
        keys.add(AT["path"] + 0.10 + 0.085 * i + 0.03, s.glass(note, 0.5 + 0.03 * i, 2.4), 0.115, -0.6 + 0.2 * i, 0.8)
    # Amber falls with its light and lands with it. Cyan rises with its own.
    bells(keys, AMBER, (18.0, 19.2, 20.4, 21.4), 0.21, pan=(-0.6, 0.5))
    bells(keys, AMBER, (18.0, 19.2, 20.4, 21.4), 0.16, s.felt, 0.4, (-0.6, 0.5), -12)
    bells(keys, CYAN, (24.1, 24.85, 25.6, 26.25), 0.21, pan=(-0.6, 0.5))
    bells(keys, CYAN, (24.1, 24.85, 25.6, 26.25), 0.16, s.felt, 0.4, (-0.6, 0.5), -12)
    # They cross, meeting on E, and the harmony opens as the picture appears.
    cross = (27.5, 28.25, 29.0, 30.0)
    bells(keys, AMBER, cross, 0.15, pan=(-0.7, 0.7))
    bells(keys, CYAN, cross, 0.15, pan=(0.7, -0.7))
    for note, g in ((62, 0.20), (69, 0.17), (74, 0.15), (86, 0.09)):
        keys.add(30 * BEAT, s.felt(note, 0.8, 4), g, (note - 72) / 30, 0.7)
    pads.add(30 * BEAT - 1.1, s.reverse(s.glass(74, 0.8, 1.1)) * s.ease(s.clock(1.1) / 1.1), 0.22, 0, 0.6)
    # The picture stands up: the mirror completes itself.
    bells(keys, (71, 74, 76, 78, 81), (38.6, 38.85, 39.1, 39.35, 39.6), 0.19, pan=(-0.5, 0.5))
    bells(keys, (62, 69, 74), (41.0, 41.06, 41.12), 0.24, s.felt, 0.6)
    bells(keys, (78, 76), (42.9, 43.4), 0.17, s.felt, 0.8)
    # The eye: the same falling motif in a warmer, borrowed key, slowly.
    bells(keys, (77, 74, 72, 70), (44.0, 46.9, 47.35, 50.0), 0.24, s.felt, 0.9)
    bells(keys, (89,), (47.35,), 0.06)
    bells(keys, (74, 73, 71), (52.0, 54.0, 55.0), 0.19, s.felt, 0.9)
    bells(keys, (90, 88), (53.6, 54.4), 0.05)
    keys.add(LONG - 1.5, s.reverse(s.glass(81, 0.7, 1.5)) * s.ease(s.clock(1.5) / 1.5), 0.20, 0, 0.5)  # draws into the first note

    for (a, b), (one, two) in BEATS.items():
        steps = round((b - a) * 4)
        for k in range(steps):
            t = (a + k / 4) * BEAT
            if one[k % 8] == "k":
                drums.add(t, s.kick(1.0 if k % 8 == 0 else 0.75), 0.36 if k % 8 == 0 else 0.22)
            late, v = rng.normal(0.002, 0.003), rng.uniform(0.7, 1.05)
            if two[k % 8] == "x":
                drums.add(t + late, s.ratchet(rng, 2350, 1), 0.085 * v, 0.35, 0.18)
            elif two[k % 8] == "o":
                drums.add(t + late, s.ratchet(rng, 1480, 1.3), 0.10 * v, -0.35, 0.18)
            elif two[k % 8] == "s":
                drums.add(t + late, s.shaker(rng, v), 0.11, 0.15, 0.1)
    drums.add(14 * BEAT, s.kick(1.8), 0.5)
    drums.add(30 * BEAT, s.kick(1.8), 0.42)

    room, plate = s.hall(rng, 2.8, 4600), s.hall(rng, 1.1, 6500, 0.5)
    out = dict(pads=pads.out(room, 0.9), keys=keys.out(room, 0.85), bass=lows.out(), percussion=drums.out(plate, 0.7))
    # The pad leans back a little from each strong beat, like breath rather than a pump.
    lean = np.zeros(len(out["pads"]))
    for (a, b), (one, _) in BEATS.items():
        for k in range(round((b - a) * 4)):
            if one[k % 8] == "k":
                i = round((a + k / 4) * BEAT * s.SR)
                env = np.exp(-s.clock(0.4) * 9)
                lean[i : i + len(env)] = np.maximum(lean[i : i + len(env)], env[: len(lean) - i])
    out["pads"] = s.shape(out["pads"] * (1 - 0.20 * lean)[:, None], lambda f: s.high(130)(f) * s.bell(320, -2.5, 0.8)(f))
    out["keys"] = s.shape(out["keys"], lambda f: s.high(150)(f) * s.bell(2900, -1.5, 0.6)(f))
    out["bass"] = s.shape(out["bass"], s.high(34, 3))
    return {k: v * 1.0 for k, v in out.items()}


# ---------------------------------------------------------------- picture-led sound


def rise(power):
    return lambda q: q**power * (1 - s.ease((q - 0.95) / 0.05))


def swell(peak):
    return lambda q: s.ease(q / peak) * (1 - s.ease((q - peak) / (1 - peak)))


def effects():
    e = s.Track(LONG)
    p, x, h, y = AT["path"], AT["pixels"], AT["home"], AT["eye"]
    # The picture shrinks to a chip, and the module closes over it, part by part.
    e.add(0.25, s.air(rng, 1.5, (260, 1100, 420), 0.7, swell(0.5)), 0.05, room=0.3)
    parts = dict(filter=4.02, L6=4.14, L5=4.26, L4=4.38, L3=4.50, L2=4.62, L1=4.74)
    e.add(when("chip", 3.95), s.thunk(rng, 112, 0.5), 0.16, room=0.2)
    for i, at in enumerate(parts.values()):
        t = when("chip", at)
        e.add(t, s.glass((66, 69, 71, 73, 74, 78, 81)[i] + 12, 0.35, 0.7), 0.10, -0.35 + 0.1 * i, 0.4)
        e.add(t, s.click(rng, 3600 + 260 * i, 5), 0.075, -0.35 + 0.1 * i)
    e.add(when("chip", 5.0), s.thunk(rng, 124, 1.1), 0.22, room=0.25)
    e.add(when("chip", 5.34), s.thunk(rng, 80, 1.0), 0.40, room=0.35)
    e.add(when("chip", 5.34), s.click(rng, 2100, 10, 0.6), 0.15)
    e.add(3.05, s.moved(s.air(rng, 1.15, (240, 1100, 520), 0.8, swell(0.5)), -0.6, 0.6), 0.10, room=0.3)
    # Outside: the handset turns, rests, turns back, and we fall into the glass.
    e.add(when("world", 1.02), s.click(rng, 1650, 8, 0.8), 0.085)
    e.add(when("world", 3.45), s.moved(s.air(rng, 1.0, (330, 1050, 560), 0.6, swell(0.5)), 0.5, -0.4), 0.075)
    e.add(p - 1.25, s.air(rng, 1.25, (170, 480, 2500), 0.7, rise(2.4)), 0.20, room=0.3)
    e.add(p, s.boom(44, 2.2), 0.28)
    # Glass slides apart, then seats again.
    e.add(p + 0.1, s.moved(s.air(rng, 0.9, (900, 3200, 1800), 0.35, swell(0.3)), -0.5, 0.5), 0.035, room=0.6)
    for i in range(7):
        e.add(p + 1.35 + 0.04 * i + 0.50, s.ratchet(rng, 2500 + 170 * i, 0.6), 0.055, -0.45 + 0.15 * i, 0.25)
    # Each beam has a thin singing edge that moves with it, down for amber and up for cyan.
    e.add(p + 2.35, s.moved(s.air(rng, 2.15, (3400, 2300, 1200), 0.10, swell(0.75)), -0.7, 0.45), 0.055, room=0.6)
    e.add(p + 4.43, s.thunk(rng, 92, 0.15), 0.26, 0.35, 0.5)
    e.add(p + 5.15, s.air(rng, 0.95, (620, 330), 0.6, swell(0.4)), 0.045)
    e.add(p + 6.05, s.moved(s.air(rng, 1.35, (1200, 2300, 3600), 0.10, swell(0.8)), -0.6, 0.6), 0.055, room=0.6)
    e.add(p + 7.33, s.thunk(rng, 138, 0.15), 0.20, 0.45, 0.5)
    for k in range(9):  # the focus motor brings the picture in
        e.add(p + 8.95 + 0.085 * k, s.click(rng, 2300, 3), 0.026, 0.3)
    e.add(p + 9.3, s.moved(s.air(rng, 1.1, (420, 1000, 600), 0.4, swell(0.45)), 0.2, -0.8), 0.06, room=0.2)
    # Recorded: the picture snaps into cells that rise like grains.
    t0, t1 = when("pixels", 0.95), when("pixels", 2.5)
    e.add(t0, s.click(rng, 2600, 12, 0.5), 0.17, room=0.3)
    for q in np.sort(rng.beta(2, 2.2, 70)):
        e.add(t0 + 0.05 + q * (t1 - t0), s.click(rng, rng.uniform(2600, 6200), 3), 0.020 * rng.uniform(0.5, 1.3), rng.uniform(-0.8, 0.8), 0.15)
    # Turned back: every row changes places in one roll, then seats.
    for r in range(0, 120, 2):
        at = 4.35 + 0.40 * abs(2 * (r + 0.5) / 120 - 1) + 0.30 + 0.70 * r / 120
        e.add(when("pixels", at), s.click(rng, 1900 + 16 * r, 3.2), 0.036 * rng.uniform(0.6, 1.2), r / 60 - 1, 0.1)
    e.add(when("pixels", 4.35), s.air(rng, 1.6, (260, 1500, 420), 0.7, swell(0.5)), 0.085, room=0.3)
    e.add(when("pixels", 6.03), s.thunk(rng, 98, 0.7), 0.28, room=0.3)
    # The shutter.
    e.add(h + 0.83, s.click(rng, 2300, 14, 0.9), 0.26, room=0.15)
    e.add(h + 0.91, s.click(rng, 3400, 9, 0.5), 0.20, room=0.15)
    # The viewer: a pulse, and a fall through the pupil.
    for beat, g in ((0.05, 0.34), (0.32, 0.22), (1.25, 0.32), (1.52, 0.21)):
        e.add(y + beat, s.boom(52, 0.6), g)
    e.add(when("eye", 2.62) - 1.2, s.air(rng, 1.25, (150, 400, 2000), 0.7, rise(2.2)), 0.16, room=0.3)
    e.add(when("eye", 2.62), s.boom(43, 2.4), 0.24)
    return s.shape(e.out(s.hall(rng, 1.8, 6500), 0.8), s.high(32, 2))


def ambience():
    n = round(LONG * s.SR)
    t = np.arange(n) / s.SR
    waves = np.zeros((n, 2))
    for turns, lo, hi, g in ((7, 160, 900, 1.0), (5, 300, 2600, 0.55), (9, 1200, 6500, 0.20)):  # whole turns per loop
        lift = 0.30 + 0.70 * (0.5 + 0.5 * np.sin(2 * np.pi * turns * t / LONG + turns)) ** 2.2
        waves += s.shape(rng.standard_normal((n, 2)), lambda f, a=lo, b=hi: s.high(a)(f) * s.low(b)(f)) * lift[:, None] * g
    waves /= np.abs(waves).max()
    inside = lambda a, b, w: s.ease((t - a + w / 2) / w) * (1 - s.ease((t - b + w / 2) / w))  # noqa: E731
    near = inside(AT["world"], AT["path"] - 0.3, 0.4) + inside(AT["home"], AT["eye"], 0.12)
    far = inside(-1, AT["world"], 0.4) + inside(AT["eye"] + 2.6, LONG + 1, 1.0)  # behind glass, and joined at the loop
    return waves * 0.26 * near[:, None] + s.shape(waves, s.low(420)) * 0.24 * far[:, None]


def narration():
    n = s.Track(LONG)
    for key, start in LINE["voice"].items():
        a, rate = sf.read(WORK / f"voice/{key}.wav")
        if rate != s.SR:
            raise ValueError(f"{key}.wav must be 48 kHz")
        a = np.pad(a if a.ndim == 1 else a.mean(1), (0, 2400))
        a = s.shape(a, lambda f: s.high(85)(f) * s.bell(260, -2.0, 0.7)(f) * s.bell(3600, 2.6, 0.8)(f) * s.bell(7200, -1.5, 0.35)(f))
        # Slow levelling keeps emphasis, unlike hard compression.
        level = np.sqrt(np.maximum(s.uniform_filter1d(a * a, round(0.18 * s.SR)), 1e-9))
        loud = np.sqrt(np.mean(a[np.abs(a) > 0.01] ** 2))
        a = a * np.clip((loud / np.maximum(level, loud * 0.5)) ** 0.35, 0.8, 1.2)
        a = 0.42 * np.tanh(a / np.sqrt(np.mean(a[np.abs(a) > 0.01] ** 2)) * 0.13 / 0.42)
        n.add(start, a, 1.0, 0, 0.05)
    return n.out(s.hall(rng, 0.35, 5200, 0.6), 0.9)


def master(parts, dest, target=-14.0):
    """Raise to the loudness target, then hold true peaks. Two passes settle it."""
    total, gain = sum(parts.values()), 1.0
    for _ in range(4):
        out, reduction = s.limit(np.tanh(total * gain * 0.6) / 0.6)
        sf.write(dest, out, s.SR, subtype="PCM_24")
        got = s.measure(dest)
        gain *= 10 ** ((target - got["lufs"]) / 20)
        if abs(target - got["lufs"]) < 0.08:
            break
    return dict(got, limiter_db=round(reduction, 2)), gain


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    save = lambda name, a: sf.write(OUT / f"{name}.wav", a, s.SR, subtype="FLOAT")  # noqa: E731
    if "--mix" not in sys.argv:
        for name, a in music().items():
            save(f"source-music-{name}", a)
        save("source-effects", effects())
        save("source-ambience", ambience())
    load = lambda name: sf.read(OUT / f"{name}.wav")[0]  # noqa: E731
    parts = {k: load(f"source-music-{k}") for k in ("pads", "keys", "bass", "percussion")}
    voice = narration()
    speech = s.presence(voice)
    score_ = {k: s.duck(a, speech, 3.0, 9.0, 5.0) * LEVELS[k] for k, a in parts.items()}
    fx = 1.15 * load("source-effects") * 10 ** (-3.0 * speech / 20)[:, None]
    sea = load("source-ambience") * 10 ** (-3.0 * speech / 20)[:, None]
    full = dict(narration=voice, music=sum(score_.values()), effects=fx, ambience=sea)
    report = {}
    report["mix"], gain = master(full, OUT / "mix.wav")
    report["mix-no-music"], _ = master({k: v for k, v in full.items() if k != "music"}, OUT / "mix-no-music.wav")
    dry = sum(a * LEVELS[k] for k, a in parts.items())
    report["music-master"], _ = master(dict(music=dry), OUT / "music-master.wav", -16.0)
    for name, a in [*full.items(), *((f"music-{k}", v) for k, v in score_.items())]:
        a = a * gain
        sf.write(OUT / f"stem-{name}.wav", a, s.SR, subtype="PCM_24" if np.abs(a).max() < 1 else "FLOAT")
        report[f"stem-{name}"] = s.measure(OUT / f"stem-{name}.wav")
    (OUT / "levels.json").write_text(json.dumps(report, indent=1), encoding="utf8")
    for name, row in report.items():
        print(f"{name:18}", row)
