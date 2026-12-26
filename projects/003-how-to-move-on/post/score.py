"""Score, mechanical sound and mix. Every note and cue is data here, and every cue time comes from kit/story.py.

python post/score.py            everything, 48 kHz, in renders/p003/audio
python post/score.py --mix      reuse rendered music and effects, rebuild narration and the mix

75 bpm in D, seven notes looking for an eighth. Fingerpicked guitar and felt piano climb for four bars towards D. The
bar line where it should arrive is the message, and the phone's own chime plays the missing note. The collapse is the
same recording, wound backwards until bar one.
"""

import json
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

HOME = Path(__file__).resolve().parents[1]
ROOT = HOME.parents[1]
sys.path[:0] = [str(ROOT), str(HOME / "kit")]
import story as st  # noqa: E402
from studio import score as s  # noqa: E402

WORK = ROOT / "renders/p003"
OUT = WORK / "audio"
LINE = json.loads((HOME / "timeline.json").read_text(encoding="utf8"))
LONG, BEAT = LINE["seconds"], 60 / LINE["bpm"]
LEVELS = dict(guitar=1.30, piano=0.37, strings=0.155, low=0.46)
RIDE = [(0, 0), (7.2, 0), (7.5, -3), (9.7, -3), (10.3, 0), (10.6, -4), (12.2, -4), (12.8, 0), (LONG, 0)]  # dB, a hand on the fader under the two busiest lines
rng = np.random.default_rng(41)
N = round(LONG * s.SR)
T = np.arange(N) / s.SR

# ---------------------------------------------------------------- composition, times in beats

CHORDS = [  # beat, bass, fingers from low to high
    (0, 50, (57, 62, 64, 66)), (2, 50, (57, 62, 66, 69)), (4, 49, (57, 61, 64, 69)), (6, 47, (54, 57, 62, 66)),
    (8, 43, (55, 59, 62, 66)), (10, 42, (57, 62, 66, 69)), (12, 40, (55, 59, 62, 66)), (14, 45, (57, 62, 64, 67)), (15, 45, (57, 61, 64, 67)),
]  # fmt: skip
HAND = "b.1.2013b.2.3120"  # sixteenths over four beats: b is the thumb, digits are fingers
TUNE = [  # beat, note, strength. A small reach upwards that sighs back, twice, and then keeps climbing
    (0.5, 69, 0.50), (1, 78, 0.72), (2.5, 76, 0.55), (3, 74, 0.52), (4.5, 73, 0.46), (5, 76, 0.60), (6.5, 74, 0.52), (7, 71, 0.50),
    (8.5, 71, 0.50), (9, 79, 0.76), (10.5, 78, 0.60), (11, 74, 0.55),
    (12, 76, 0.58), (12.5, 78, 0.62), (13, 79, 0.68), (13.5, 81, 0.72), (14, 83, 0.78), (15, 85, 0.88),
]  # fmt: skip
AGAIN = [(33.5, 69, 0.50), (34, 78, 0.60), (34.5, 76, 0.46)]  # the first notes return as the film starts over


def guitar(note, velocity, seconds=2.8):
    """Nylon and a wooden body around the plucked string."""
    x = s.string(rng, note, velocity, 0.12, seconds)
    body = s.shape(np.pad(x, (0, 4800)), lambda f: s.high(70)(f) * s.low(5200, 1)(f) * s.bell(108, 4, 0.35)(f) * s.bell(215, 3, 0.4)(f) * s.bell(1500, -3, 0.8)(f))
    nail = s.click(rng, 2600, 4) * 0.035 * velocity
    body[: len(nail)] += nail
    return body


def music():
    strum, keys, bow, low = (s.Track(LONG) for _ in range(4))
    for beat, thumb, fingers in CHORDS:
        length = 1 if beat >= 14 else 2
        for k in range(length * 4):
            c = HAND[(round(beat * 4) + k) % 16]
            if c == ".":
                continue
            at = (beat + k / 4) * BEAT + (rng.normal(0, 0.004) if beat + k else 0)
            swell = 0.86 + 0.02 * beat
            if c == "b":
                strum.add(at, guitar(thumb, 0.80 * swell), 0.62, -0.08, 0.16)
            else:
                strum.add(at, guitar(fingers[int(c)], rng.uniform(0.50, 0.68) * swell), 0.46, -0.25 + 0.16 * int(c), 0.22)
        if beat >= 4:
            grow = 0.35 + 0.06 * (beat - 4)
            for note in (thumb + 12, *fingers[1:]):
                bow.add(beat * BEAT - 0.10, s.pad(rng, note, length * BEAT, 0.22 + 0.028 * beat, 0.45, 0.7), 0.30 * grow, 0, 0.5)
            low.add(beat * BEAT, s.bass(thumb - 12 if thumb > 45 else thumb, length * BEAT * 0.92, 0.45), 0.40 * min(1, grow + 0.2))
    for beat, note, v in TUNE + AGAIN:
        keys.add(beat * BEAT + abs(rng.normal(0.004, 0.004)), s.felt(note, v, 3.2), 0.46, 0.18, 0.42)
        if beat >= 8 and beat < 20:  # an octave below joins for the climb
            keys.add(beat * BEAT + 0.008, s.felt(note - 12, v * 0.8, 3.0), 0.28, -0.12, 0.35)
    for beat in (0, 4, 8, 10, 12, 13, 14, 15, 15.5):
        low.add(beat * BEAT, s.kick(1.1), 0.12 + 0.012 * beat)
    hall = s.hall(rng, 2.0, 5600)
    # Everything stops with the message. Notes near the end are the pick-up into the first bar and may ring across it.
    gate = np.where(T < st.HEY, s.ease((st.HEY + 0.004 - T) / 0.030), s.ease((T - 26.4) / 0.1))[:, None]
    return dict(guitar=strum.out(hall, 0.8) * gate, piano=keys.out(hall, 0.9) * gate, strings=bow.out(hall, 0.9) * gate, low=low.out() * gate)


def rewound(parts):
    """Four bars back to the beginning, faster and faster, as tape does it."""
    tape = sum(a * LEVELS[k] for k, a in parts.items())[: round(st.HEY * s.SR)]
    tape = s.shape(np.concatenate([tape, np.zeros((4800, 2))]), s.low(6500, 2))
    n = round((st.ZERO - st.FALL) * s.SR)
    u = np.arange(n) / n
    where = 0.25 * u + 0.75 * u**1.7
    wow = 0.0012 * np.sin(2 * np.pi * 5.3 * u * 4.4) * u * (1 - u)
    at = (1 - np.clip(where + wow, 0, 1)) * (st.HEY * s.SR - 1)
    out = np.stack([np.interp(at, np.arange(len(tape)), tape[:, k]) for k in (0, 1)], 1)
    return out * (s.ease(np.arange(n) / 1200) * s.ease((n - np.arange(n)) / 300))[:, None]


# ---------------------------------------------------------------- the machine


def shing(freq, seconds, up=True):
    """Thin steel sliding on steel."""
    a = s.air(rng, seconds, (freq, freq * 1.7) if up else (freq * 1.7, freq), 0.16, lambda x: x**0.6 * (1 - x) ** 0.8)
    return a * 0.7


def desk_bell(note=93):
    t, f = s.clock(3.6), s.hz(note)
    x = sum(a * np.sin(2 * np.pi * f * r * t + r) * np.exp(-t * d) for r, a, d in ((1, 1, 1.5), (1.003, 0.6, 1.7), (2.01, 0.35, 2.6), (2.74, 0.5, 3.4), (5.2, 0.25, 8), (8.1, 0.1, 16)))
    c = s.click(rng, 5200, 3)
    x[: len(c)] += 0.8 * c
    return x * np.minimum(1, t / 0.0006) * s.ease((3.6 - t) / 0.5) * 0.4


def boing(seconds=1.5):
    """A real spring does this: high frequencies arrive first, and the whole coil bobs."""
    t = s.clock(seconds)
    bob = 1 + 0.16 * np.sin(2 * np.pi * 7.5 * t + 1) * np.exp(-t * 1.8)
    phase = 2 * np.pi * np.cumsum((150 + 260 * np.exp(-t * 9)) * bob) / s.SR
    return sum(np.sin(k * phase) / k**1.3 for k in range(1, 9)) * np.exp(-t * 3.0) * np.minimum(1, t / 0.002) * 0.4


def chip(size):
    """Enamelled tile on a table."""
    t = s.clock(0.16)
    f = rng.uniform(1500, 2600) / (1 + size)
    x = sum(a * np.sin(2 * np.pi * f * r * t) * np.exp(-t * d) for r, a, d in ((1, 1, 60), (2.3, 0.6, 90), (3.9, 0.35, 130)))
    c = s.click(rng, 1500, 5, 0.8)
    x[: len(c)] += 0.8 * c
    return x * 0.5


def buzz():
    """A phone on a wooden stand, two short pulses."""
    t = s.clock(0.50)
    on = s.ease(t / 0.012) * s.ease((0.17 - t) / 0.02) + s.ease((t - 0.25) / 0.012) * s.ease((0.46 - t) / 0.03)
    x = np.tanh(2.4 * np.sin(2 * np.pi * 168 * t)) + 0.5 * np.sin(2 * np.pi * 336 * t) + 0.35 * np.sign(np.sin(2 * np.pi * 168 * t)) * s.lane(rng.standard_normal(len(t)), "band", (900, 3200))
    return s.lane(x, "high", 130) * on * 0.42


def chime():
    """The missing note, delivered by a telephone. A, then the D that the piano was climbing to."""
    out = np.zeros(round(1.3 * s.SR))
    for at, note, g in ((0.0, 81, 0.75), (0.105, 86, 1.0)):
        t = s.clock(1.3 - at)
        f = s.hz(note)
        x = (np.sin(2 * np.pi * f * t) + 0.34 * np.sin(2 * np.pi * 3.01 * f * t) * np.exp(-t * 22) + 0.2 * np.sin(4 * np.pi * f * t) * np.exp(-t * 9)) * np.exp(-t * 6.5) * np.minimum(1, t / 0.002)
        out[round(at * s.SR) :][: len(x)] += g * x
    return out * s.ease((1.3 - s.clock(1.3)) / 0.2) * 0.5


def bloop():
    t = s.clock(0.20)
    return np.sin(2 * np.pi * np.cumsum(430 + 620 * s.ease(t / 0.11)) / s.SR) * np.exp(-t * 17) * np.minimum(1, t / 0.003) * 0.6


def beat(gain=1.0):
    t = s.clock(0.62)
    out = np.zeros(len(t))
    for at, g, f in ((0, 1.0, 58), (0.17, 0.7, 50)):
        d = t[: len(t) - round(at * s.SR)]
        x = np.sin(2 * np.pi * np.cumsum(f * (1 + 0.9 * np.exp(-d * 40))) / s.SR) * np.exp(-d * 17)
        out[len(t) - len(d) :] += g * np.tanh(2.2 * x)  # driven, so a phone speaker hears the harmonics
    return out * s.ease((0.62 - t) / 0.1) * gain * 0.6


def landings():
    logs = sorted((ROOT / "renders/p003-zero/bundles").glob("*/export.log"), key=lambda p: p.stat().st_mtime)
    return [tuple(map(float, x.split()[1:])) for x in logs[-1].read_text(encoding="utf8").splitlines() if x.startswith("HIT ")]


def effects():
    e, phone, dry = s.Track(LONG), s.Track(LONG), s.Track(LONG)
    # Clockwork. Quiet eighths that keep time with the guitar until the moment nothing does.
    for k in range(32):
        e.add(k * BEAT / 2, s.ratchet(rng, 2500 if k % 2 else 1900, 1.0), 0.055 if k % 2 else 0.080, 0.45, 0.12)
    e.add(0.0, s.thunk(rng, 120, 0.8), 0.20, 0.1, 0.15)
    e.add(0.10, s.ratchet(rng, 1500, 1.2), 0.10, 0.1, 0.1)
    # Their profile: blades close, open a crack for one last look, and close.
    a = st.CLOSE_EYE
    e.add(a, shing(2600, 0.55), 0.20, -0.2, 0.2)
    e.add(a + 0.50, s.click(rng, 2100, 9, 0.8), 0.32, -0.2, 0.2)
    e.add(a + 0.64, shing(3600, 0.22, False), 0.10, -0.2, 0.2)
    e.add(a + 0.88, shing(3600, 0.22), 0.11, -0.2, 0.2)
    e.add(a + 1.10, s.click(rng, 2300, 8, 0.6), 0.22, -0.2, 0.2)
    # Old chats: the shutter comes down.
    a = st.CLOSE_DOOR
    for k in range(7):
        e.add(a + 0.30 * (k / 7) ** 0.6, s.ratchet(rng, 1250 + 60 * k, 0.8), 0.13 + 0.02 * k, 0, 0.15)
    e.add(a + 0.30, s.thunk(rng, 92, 1.0), 0.46, 0, 0.2)
    e.add(a + 0.44, s.thunk(rng, 120, 0.6), 0.13, 0, 0.2)
    # Your song: surface noise, a needle that finally lies down.
    crackle = np.zeros(round(3.2 * s.SR))
    for i in rng.integers(0, len(crackle) - 400, 70):
        crackle[i : i + 200] += rng.uniform(0.2, 1) * rng.choice([-1, 1]) * np.exp(-np.arange(200) / 18)
    e.add(7.2, s.lane(crackle, "band", (900, 7000)) * s.ease((3.2 - s.clock(3.2)) / 0.5), 0.10, 0.2)
    e.add(st.SETTLE_SONG, s.air(rng, 0.9, (700, 1100, 800), 0.22), 0.06, 0.2, 0.2)
    e.add(st.SETTLE_SONG + 0.92, s.click(rng, 2600, 8, 0.6), 0.26, 0.2, 0.2)
    # The last percent.
    for k in range(18):
        e.add(st.ROLL + 0.122 * k, s.ratchet(rng, 1150 + 34 * k, 0.9), 0.07 + 0.006 * k, 0.1, 0.1)
    # The message.
    phone.add(st.HEY, buzz(), 0.62, 0, 0.05)
    phone.add(st.HEY + 0.02, chime(), 0.74, 0, 0.10)
    # It tries.
    for k, at in enumerate((0.16, 0.27, 0.36, 0.45, 0.56, 0.70, 0.98, 1.12, 1.25, 1.38)):
        dry.add(st.CREEP + at, s.ratchet(rng, 1050 + 40 * k, 1.3), 0.17, 0.1, 0.05)
    dry.add(st.CREEP + 0.05, s.air(rng, 1.45, (170, 330, 420), 0.25, lambda x: np.sin(np.pi * x) ** 0.7), 0.07, 0, 0.05)
    dry.add(st.THUMP, beat(), 1.0, 0, 0.05)
    dry.add(st.THUMP + 0.08, s.ratchet(rng, 900, 1.5), 0.16, 0.1, 0.05)
    # It fails.
    a = st.FALL
    e.add(a, s.thunk(rng, 62, 1.3), 1.0, 0, 0.25)
    e.add(a, s.boom(44, 2.4), 0.62)
    e.add(a, s.air(rng, st.ZERO - a, (90, 150, 260, 420, 300), 0.8, lambda x: s.ease(x * 6) * s.ease((1 - x) * 30)), 0.34)
    e.add(a, s.air(rng, st.ZERO - a, (700, 1300, 2600, 3300), 0.22, lambda x: x * s.ease((1 - x) * 40)), 0.11, 0.3, 0.2)
    t = np.arange(a, st.ZERO + 0.01, 0.001)
    v = np.floor([st.count(x) for x in t])
    for k, at in enumerate(t[1:][np.diff(v) != 0]):  # one click for every percent, all ninety-nine
        e.add(at, s.ratchet(rng, rng.uniform(1300, 1700), 0.6), 0.20 + 0.10 * (k % 10 == 0), 0.1, 0.1)
    e.add(a + 0.44, s.thunk(rng, 210, 1.6), 0.50, -0.2, 0.3)
    for k, g in ((0.70, 0.22), (0.96, 0.12), (1.22, 0.06)):
        e.add(a + k, s.thunk(rng, 240, 1.4), g, -0.2, 0.3)
    e.add(st.EYE_OPENS - 0.03, shing(2400, 0.20), 0.42, -0.4, 0.3)
    e.add(st.EYE_OPENS + 0.07, s.thunk(rng, 150, 1.5), 0.58, -0.4, 0.3)
    e.add(st.OUCH + 0.09, s.thunk(rng, 135, 1.4), 0.70, 0.4, 0.3)
    e.add(st.OUCH + 0.09, s.string(rng, 57.4, 1.0, 0.25, 1.2), 0.40, 0.4, 0.3)
    e.add(st.BURST, s.thunk(rng, 70, 1.2), 0.95, 0, 0.3)
    e.add(st.BURST, s.boom(50, 1.8), 0.60)
    e.add(st.BURST + 0.02, boing(), 0.40, 0.25, 0.25)
    e.add(st.BURST, s.air(rng, 1.5, (500, 1500, 700), 0.8, lambda x: s.ease(x * 12) * (1 - x) ** 1.4), 0.26, 0, 0.3)
    for at, x, g in landings():
        e.add(at, chip(g), (0.28 + 0.5 * g) * (0.5 if g < 0.3 else 1), 0.8 * np.clip(x, -1, 1), 0.2)
    for k in range(11):
        e.add(a + 0.4 * k, beat(), 0.42)
    # Zero. The bell was meant for one hundred.
    e.add(st.ZERO, s.thunk(rng, 74, 1.2), 0.95, 0, 0.25)
    e.add(st.ZERO + 0.03, desk_bell(), 0.50, -0.45, 0.35)
    e.add(st.STRAGGLER, s.click(rng, 700, 14, 1.0), 0.22, 0, 0.15)
    for k in range(6):
        e.add(a + 4.8 + 0.8 * k, beat(), 0.40)
    # Self-control.
    e.add(st.LID, s.click(rng, 1700, 9, 0.7), 0.30, 0, 0.12)
    e.add(st.LID + 0.13, s.click(rng, 2400, 7, 0.5), 0.16, 0, 0.12)
    e.add(st.REACH, s.air(rng, 0.40, (480, 900, 760), 0.09, lambda x: np.sin(np.pi * x) ** 0.4), 0.17, 0, 0.1)
    e.add(st.TAP, s.click(rng, 1300, 8, 1.0), 0.50, 0, 0.08)
    phone.add(st.TAP + 0.04, bloop(), 0.52, 0, 0.08)
    e.add(st.TAP + 0.20, s.air(rng, 0.42, (820, 700, 420), 0.09, lambda x: np.sin(np.pi * x) ** 0.4), 0.15, 0, 0.1)
    e.add(st.TAP + 0.72, s.click(rng, 1500, 10, 0.9), 0.30, 0, 0.12)
    phone.add(st.SEEN, s.felt(93, 0.5, 0.5), 0.16, 0, 0.1)
    room = s.hall(rng, 0.9, 6000, 0.6)
    machine = s.shape(e.out(room, 0.7), s.high(34, 2))
    # The stillness is real. Nothing of the machine rings on under the message.
    hold = (T >= st.HEY) & (T < st.CREEP - 0.02)
    fade = np.where(hold, np.exp(-(T - st.HEY) / 0.05), 1.0)[:, None]
    return dict(machine=machine * fade + dry.out(room, 0.35), phone=phone.out(room, 0.5))


def narration(starts=LINE["voice"]):
    n = s.Track(LONG)
    for key, start in starts.items():
        a, rate = sf.read(WORK / f"voice/{key}.wav")
        if rate != s.SR:
            raise ValueError(f"{key}.wav must be 48 kHz")
        a = np.pad(a if a.ndim == 1 else a.mean(1), (0, 2400))
        a = s.shape(a, lambda f: s.high(95)(f) * s.bell(230, 1.2, 0.6)(f) * s.bell(3400, 2.0, 0.8)(f) * s.bell(7600, -1.5, 0.35)(f))
        level = np.sqrt(np.maximum(s.uniform_filter1d(a * a, round(0.18 * s.SR)), 1e-9))
        loud = np.sqrt(np.mean(a[np.abs(a) > 0.01] ** 2))
        a = a * np.clip((loud / np.maximum(level, loud * 0.5)) ** 0.25, 0.85, 1.2)
        a = 0.42 * np.tanh(a / np.sqrt(np.mean(a[np.abs(a) > 0.01] ** 2)) * 0.13 / 0.42)
        n.add(start, a, 0.86 if key == "fine" else 0.96, 0, 0.03)  # close, as if from the next chair
    return n.out(s.hall(rng, 0.30, 5200, 0.6), 0.8)


def master(parts, dest, target=-14.0):
    """Raise to the loudness target, then hold true peaks. Quiet passages keep their distance."""
    total, gain = sum(parts.values()), 1.0
    for _ in range(6):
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
    load = lambda name: sf.read(OUT / f"{name}.wav")[0]  # noqa: E731
    if "--mix" not in sys.argv:
        for name, a in [*music().items(), *effects().items()]:
            save(f"source-{name}", a)
    raw = {k: load(f"source-{k}") for k in LEVELS}
    tape = np.zeros((N, 2))
    back = rewound(raw)
    at = round(st.FALL * s.SR)
    tape[at : at + len(back)] = 0.85 * back
    voice = narration()
    speech = s.presence(voice)
    ride = 10 ** (np.interp(T, *zip(*RIDE)) / 20)[:, None]
    parts = {k: s.duck(a, speech, 2.5, 13.0, 6.0) * LEVELS[k] * ride for k, a in raw.items()}
    parts["rewind"] = tape
    fx = {k: load(f"source-{k}") * 10 ** (-3.0 * speech / 20)[:, None] for k in ("machine", "phone")}
    tone = s.shape(rng.standard_normal((N, 2)), lambda f: s.high(120)(f) * s.low(700, 1)(f))
    fx["machine"] = fx["machine"] + tone / tone.std() * 10 ** (-66 / 20)  # a quiet room, so the silence is a place and not a dropout
    full = dict(narration=voice, music=sum(parts.values()), **fx)
    report = {}
    report["mix"], gain = master(full, OUT / "mix.wav")
    report["music-master"], _ = master(dict(music=sum(a * LEVELS[k] for k, a in raw.items()) + tape), OUT / "music-master.wav", -16.0)
    for name, a in [*full.items(), *((f"music-{k}", v) for k, v in parts.items())]:
        a = a * gain
        sf.write(OUT / f"stem-{name}.wav", a, s.SR, subtype="PCM_24" if np.abs(a).max() < 1 else "FLOAT")
        report[f"stem-{name}"] = s.measure(OUT / f"stem-{name}.wav")
    (OUT / "levels.json").write_text(json.dumps(report, indent=1), encoding="utf8")
    for name, row in report.items():
        print(f"{name:18}", row)
