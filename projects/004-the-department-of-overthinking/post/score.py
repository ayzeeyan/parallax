"""Score, machinery and mix. Notes are data here, cue times come from each shot's cue.json.

python post/score.py            everything, 48 kHz, in renders/p004/audio
python post/score.py --mix      reuse rendered music and effects, rebuild narration and the mix

120 bpm in C minor. The phone's chime is two notes, G and E flat. The Department hears them and adds D, D flat, C: that is
the theme, and it cannot leave them alone. On the evidence board six tiles play six notes. The second row has two rests.
"""

import json
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

HOME = Path(__file__).resolve().parents[1]
ROOT = HOME.parents[1]
sys.path[:0] = [str(ROOT), str(HOME / "kit")]
from motion import glide  # noqa: E402
from studio import score as s  # noqa: E402

WORK = ROOT / "renders/p004"
OUT = WORK / "audio"
LINE = json.loads((HOME / "timeline.json").read_text(encoding="utf8"))
LONG, BEAT = LINE["seconds"], 60 / LINE["bpm"]
START = {name: at for name, at, _ in LINE["shots"]}
CUE = {name: json.loads((HOME / name / "cue.json").read_text(encoding="utf8")) for name in START}
LEVELS = dict(pluck=2.6, wood=0.62, brass=0.21, strings=0.62, toys=1.7, drums=0.50)
rng = np.random.default_rng(44)
N = round(LONG * s.SR)
T = np.arange(N) / s.SR

# ---------------------------------------------------------------- players


def voice_of(note, seconds, partials, attack=0.03, release=0.07, vibrato=0.004, after=0.25):
    t = s.clock(seconds + release)
    f = s.hz(note) * (1 + vibrato * np.sin(2 * np.pi * 5.3 * t + note) * s.ease((t - after) / 0.3))
    ph = 2 * np.pi * np.cumsum(f) / s.SR
    out = sum(a * np.sin(h * ph + 0.4 * h) for h, a in partials if h * s.hz(note) < 12000)
    return out * s.ease(t / attack) * (1 - s.ease((t - seconds) / release))


def clarinet(note, seconds, v=0.6):
    x = voice_of(note, seconds, [(1, 1), (2, 0.05), (3, 0.50 * v + 0.1), (4, 0.05), (5, 0.30 * v), (7, 0.18 * v), (9, 0.08 * v)], 0.035)
    puff = s.lane(rng.standard_normal(len(x)), "band", (900, 3800)) * np.exp(-s.clock(len(x) / s.SR) * 18)
    return (x + 0.05 * puff[: len(x)]) * v * 0.42


def bassoon(note, seconds, v=0.6):
    f = s.hz(note)
    form = lambda x: np.exp(-0.5 * (np.log2(x / 470) / 0.55) ** 2) + 0.45 * np.exp(-0.5 * (np.log2(x / 1180) / 0.35) ** 2) + 0.06  # noqa: E731
    return voice_of(note, seconds, [(h, form(f * h)) for h in range(1, 22)], 0.028, 0.06, 0.003) * v * 0.30


def horn(note, seconds, v=0.7, attack=0.045):
    """Soft brass: it brightens as it speaks and closes again."""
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


def pizz(note, v=0.7, seconds=0.75):
    x = s.string(rng, note, v, 0.55, seconds)
    t = s.clock(seconds)
    body = np.sin(2 * np.pi * s.hz(note) * t) * np.exp(-t * 13) * 0.35 * v
    out = s.shape(np.pad(x + body, (0, 2400)), lambda f: s.high(60)(f) * s.low(4600, 1)(f) * s.bell(260, 3, 0.5)(f))
    tap = s.click(rng, 1500, 5) * 0.05 * v
    out[: len(tap)] += tap
    return out


def bell_toy(note, v=0.6, seconds=1.5):
    """Toy piano: a struck rod in a small wooden box."""
    t, f = s.clock(seconds), s.hz(note)
    x = np.sin(2 * np.pi * f * t) * np.exp(-t * 4.0) + 0.42 * np.sin(2 * np.pi * 3.01 * f * t) * np.exp(-t * 7) + 0.16 * np.sin(2 * np.pi * 6.1 * f * t) * np.exp(-t * 13)
    c = s.click(rng, 2300, 4, 0.5) * 0.18
    x[: len(c)] += c
    return x * np.minimum(1, t / 0.0012) * s.ease((seconds - t) / 0.3) * v * 0.45


def timpani(note, v=0.8, seconds=1.4):
    t, f = s.clock(seconds), s.hz(note)
    ph = 2 * np.pi * np.cumsum(f * (1 + 0.05 * np.exp(-t * 30))) / s.SR
    x = np.sin(ph) * np.exp(-t * 3.4) + 0.55 * np.sin(1.5 * ph) * np.exp(-t * 4.6) + 0.32 * np.sin(1.98 * ph) * np.exp(-t * 6) + 0.2 * np.sin(2.44 * ph) * np.exp(-t * 8)
    skin = s.lane(rng.standard_normal(len(t)), "band", (120, 1400)) * np.exp(-t * 55)
    return np.tanh(1.4 * (x + 0.45 * skin)) * s.ease((seconds - t) / 0.3) * v * 0.6


def snare(v=0.5):
    t = s.clock(0.2)
    return (s.lane(rng.standard_normal(len(t)), "band", (1100, 8500)) * np.exp(-t * 26) + 0.5 * np.sin(2 * np.pi * 190 * t) * np.exp(-t * 40)) * v * 0.45


# ---------------------------------------------------------------- composition, seconds and MIDI notes

THEME = [(0, 67, 0.5), (0.5, 75, 1.0), (1.5, 74, 0.5), (2.0, 73, 0.5), (2.5, 72, 1.4)]  # beat, note, length
REPLY = [(0, 67, 0.5), (0.5, 72, 1.0), (1.5, 71, 0.5), (2.0, 70, 0.5), (2.5, 68, 0.5), (3.0, 67, 0.9)]
WALK = [(48, 43, 48, 51), (50, 49, 48, 47)]
KEYS = dict(Cm=(36, (60, 63, 67)), Ab=(44, (60, 63, 68)), Fm=(41, (60, 65, 68)), G=(43, (59, 62, 67)), Db=(37, (61, 65, 68)), Bb=(46, (58, 62, 65)), Eb=(39, (58, 63, 67)))
HIT = 0.004


def music():
    k = {name: s.Track(LONG) for name in LEVELS}
    hall, close = s.hall(rng, 2.1, 5600), s.hall(rng, 0.9, 5200, 0.6)

    def tune(track, player, notes, at, up=0, v=0.6, gain=0.5, pan=0.0, room=0.3, pace=BEAT, tail=0.92):
        for beat, note, length in notes:
            k[track].add(at + beat * pace + abs(rng.normal(0, 0.004)), player(note + up, length * pace * tail, v), gain, pan, room)

    def sneak(at, beats, v=0.6, first=0, chords=True):
        for b in range(beats):
            bar = WALK[(first + b) // 4 % 2]
            k["pluck"].add(at + b * BEAT, pizz(bar[b % 4], v), 0.62, -0.12, 0.16)
            if chords and b % 2:
                for j, n in enumerate((60, 63, 67)):
                    k["pluck"].add(at + (b + 0.5) * BEAT + 0.008 * j, pizz(n, v * 0.55), 0.26, 0.25, 0.22)

    def drive(at, seconds, chord, v=0.6, step=0.25, lift=0):
        """Busy strings: the sound of a department at work."""
        root, notes = KEYS[chord]
        pattern = (0, 0, 7, 0, 12, 0, 7, 3) if chord in ("Cm", "Fm") else (0, 0, 7, 0, 12, 0, 7, 4)
        for i in range(round(seconds / step)):
            k["strings"].add(at + i * step, bow(root + 12 + lift + pattern[i % 8], step * 0.55, v * (1.0 if i % 4 == 0 else 0.72)), 0.50, -0.2, 0.22)
        for n in notes:
            k["strings"].add(at, bow(n + lift, 0.16, v), 0.34, 0.25, 0.3)

    def stab(at, chord, seconds=0.3, v=0.8, gain=0.5, lift=0):
        root, notes = KEYS[chord]
        for n in (root + 12, *notes, notes[0] + 12):
            k["brass"].add(at, horn(n + lift, seconds, v), gain * 0.5, rng.uniform(-0.4, 0.4), 0.45)
        k["drums"].add(at, timpani(root + 12 if root < 40 else root, v), gain, 0, 0.35)

    # The message, then nerves
    for at, n in ((1.0, 48), (1.5, 51), (2.0, 50), (2.25, 49), (2.5, 48)):
        k["pluck"].add(at, pizz(n, 0.42), 0.5, -0.1, 0.25)
    k["strings"].add(2.3, s.pad(rng, 48, 1.7, 0.7, 1.5, 0.05) * s.ease(s.clock(1.75) / 1.7)[:, None], 0.55, 0, 0.3)
    k["strings"].add(2.3, s.pad(rng, 55, 1.7, 0.8, 1.5, 0.05) * s.ease(s.clock(1.75) / 1.7)[:, None], 0.40, 0, 0.3)
    # Lockdown
    stab(4.0, "Cm", 0.5, 0.95, 0.8)
    drive(4.0, 2, "Cm", 0.75), drive(6.0, 1, "Ab", 0.75), drive(7.0, 1.25, "G", 0.8)
    tune("brass", horn, THEME, 5.0, -12, 0.80, 0.55, 0, 0.5, tail=0.96)
    stab(6.0, "Ab", 0.8, 0.85, 0.6), stab(7.0, "G", 0.6, 0.8, 0.5)
    for i in range(17):
        k["drums"].add(4.0 + 0.25 * i, snare(0.16 + 0.12 * (i % 4 == 0)), 0.5, 0.2, 0.2)
    # ...and the counter falls into a hole in the music. One bassoon has seen this before
    k["wood"].add(8.56, bassoon(43, 0.13, 0.6), 0.42, 0.1, 0.2), k["wood"].add(8.74, bassoon(36, 0.22, 0.65), 0.46, 0.1, 0.2)
    # Punctuation
    sneak(9.0, 4, 0.60)
    tune("wood", clarinet, THEME[:3], 9.0, 0, 0.45, 0.45, 0.25, 0.3)
    k["pluck"].add(11.0, pizz(48, 0.6), 0.6, 0, 0.2)
    k["toys"].add(11.0 + CUE["dot"]["lift"][0], bell_toy(91, 0.5), 0.5, 0.1, 0.4)
    k["wood"].add(12.22, clarinet(61, 0.10, 0.4), 0.4, 0.2, 0.2)
    k["wood"].add(13.22, bassoon(37, 0.24, 0.55), 0.55, 0.2, 0.25)
    # Six tiles, six notes
    song, rows, pace = (72, 74, 75, 79, 79, 79), CUE["letters"]["rows"], CUE["letters"]["pace"]
    for i, n in enumerate(song):
        k["toys"].add(START["letters"] + rows[0] + pace[0] * i + 0.10, bell_toy(n, 0.62), 0.62, -0.3 + 0.1 * i, 0.35)
        if i < 4:
            k["toys"].add(START["letters"] + rows[1] + pace[1] * i + 0.10, bell_toy(n, 0.62), 0.62, -0.3 + 0.1 * i, 0.35)
    sneak(13.5, 5, 0.50, 0, False)
    k["wood"].add(16.45, bassoon(43, 0.2, 0.55), 0.5, 0, 0.2), k["wood"].add(16.70, bassoon(42, 0.55, 0.6), 0.6, 0, 0.25)
    for j, n in enumerate((60, 63, 66)):
        k["strings"].add(16.70, s.pad(rng, n, 0.7, 0.4, 0.05, 0.2), 0.26, 0, 0.3)
    # The archives
    stab(18.0, "Cm", 0.5, 0.9, 0.62)
    for at, d, chord in ((18.0, 1, "Cm"), (19.0, 1, "Ab"), (20.0, 1, "Fm"), (21.0, 1, "G")):
        drive(at, d, chord, 0.62)
        k["drums"].add(at, timpani(KEYS[chord][0] + (12 if KEYS[chord][0] < 40 else 0), 0.6), 0.5, 0, 0.3)
        for n in KEYS[chord][1]:
            k["strings"].add(at, s.pad(rng, n + 12, 0.95, 0.5, 0.12, 0.25), 0.20, 0, 0.4)
    tune("brass", horn, THEME, 18.0, -12, 0.62, 0.40, 0, 0.5), tune("brass", horn, REPLY, 20.0, -12, 0.66, 0.40, 0, 0.5)
    stab(22.0, "Cm", 0.18, 0.7, 0.45)
    # A joke, heard by people who do not joke
    tune("wood", bassoon, [(0, 48, 0.4), (1, 51, 0.4), (1.5, 50, 0.4), (2, 49, 0.4), (2.5, 48, 0.4)], 22.5, -12, 0.55, 0.55, -0.1, 0.2)
    for at in (22.5, 23.0, 23.5, 24.5, 25.0):
        k["pluck"].add(at + 0.25, pizz(60, 0.35), 0.28, 0.3, 0.2), k["pluck"].add(at + 0.25, pizz(63, 0.35), 0.28, 0.3, 0.2)
    k["wood"].add(25.62, bassoon(36, 0.25, 0.6), 0.6, 0, 0.25)
    # The theatre has its own small orchestra
    play = [(0, 67), (0.5, 75), (1.0, 74), (1.5, 73), (2, 72), (2.5, 67), (3, 68), (3.5, 67)]
    for b, n in play:
        k["toys"].add(26.0 + b * BEAT, bell_toy(n + 12, 0.48), 0.44, 0.2, 0.35)
    at = START["theatre"] + CUE["theatre"]["fight"]
    for i in range(6):
        k["strings"].add(at + 0.125 * i, bow((60, 61)[i % 2], 0.06, 0.75), 0.50, -0.2, 0.25), k["strings"].add(at + 0.125 * i, bow((66, 67)[i % 2], 0.06, 0.75), 0.42, 0.2, 0.25)
    for at, n, d in ((28.55, 67, 0.45), (29.0, 63, 0.5), (29.5, 60, 0.5)):
        k["strings"].add(at, s.pad(rng, n - 12, d, 0.5, 0.08, 0.3), 0.50, 0, 0.4), k["wood"].add(at, clarinet(n, d, 0.5), 0.34, 0.1, 0.4)
    # and for a moment nobody is joking: the theme, slower, in a kinder key
    for n in (51, 58, 63, 67):
        k["strings"].add(29.95, s.pad(rng, n, 1.95, 0.36, 0.5, 0.5), 0.26, 0, 0.6)
    tune("wood", clarinet, [(0, 67, 0.6), (0.7, 75, 1.3), (2.1, 74, 0.6), (2.8, 70, 1.1)], 30.0, 0, 0.50, 0.55, 0.1, 0.6)
    # Common Sense: the same tune with everything taken out
    for at, n in ((32.1, 60), (32.75, 64), (33.4, 62), (34.0, 60)):
        k["toys"].add(at, s.felt(n + 12, 0.34, 2.0), 0.50, 0, 0.4)
    k["toys"].add(35.72, s.felt(76, 0.30, 1.6), 0.45, 0, 0.35), k["toys"].add(36.02, s.felt(79, 0.32, 1.6), 0.45, 0, 0.35)
    down = START["slip"] + CUE["slip"]["back"][0]
    k["wood"].add(down - 0.10, bassoon(51, 0.24, 0.5), 0.55, 0, 0.25), k["wood"].add(down + 0.22, bassoon(48, 0.50, 0.45), 0.55, 0, 0.3)
    # The whole building, at once
    for i, (chord, lift) in enumerate((("Cm", 0), ("Db", 0), ("Cm", 2), ("Db", 2), ("Cm", 4), ("G", 0), ("G", 1), ("G", 2), ("G", 3))):
        at = 39.0 + 0.5 * i
        drive(at, 0.5, chord, 0.62 + 0.04 * i, 0.125, lift)
        k["drums"].add(at, timpani(48 if i < 5 else 43 + i - 5, 0.55 + 0.04 * i), 0.6, 0, 0.3), k["drums"].add(at + 0.25, timpani(43, 0.4 + 0.04 * i), 0.45, 0, 0.3)
    tune("brass", horn, THEME, 39.0, -12, 0.72, 0.42, -0.1, 0.45, 0.25), tune("brass", horn, THEME, 40.0, -10, 0.78, 0.45, 0.1, 0.45, 0.25)
    tune("brass", horn, THEME, 41.0, -8, 0.85, 0.50, 0, 0.45, 0.25)
    for i in range(36):
        k["drums"].add(39.0 + 0.125 * i, snare(0.12 + 0.012 * i), 0.55, 0.15, 0.2)
    for i, n in enumerate((67, 68, 69, 70, 71)):
        k["brass"].add(42.0 + 0.3 * i, horn(n, 0.28, 0.80 + 0.04 * i), 0.34, 0, 0.5), k["wood"].add(42.0 + 0.3 * i, clarinet(n + 12, 0.28, 0.8), 0.30, 0.2, 0.4)
    # Three words, three chords, and far too much dignity
    they, hate, you = (START["verdict"] + x for x in CUE["verdict"]["words"])
    stab(they, "Cm", 0.10, 1.0, 0.85), stab(hate, "Ab", 0.16, 1.0, 0.85), stab(you, "Cm", 1.55, 1.0, 1.0)
    for n in (36, 48, 60, 63, 67, 72, 75):
        k["brass"].add(you, horn(n, 1.5, 0.95), 0.30, rng.uniform(-0.5, 0.5), 0.6), k["strings"].add(you, s.pad(rng, n, 1.45, 0.75, 0.04, 0.35), 0.24, 0, 0.5)
    for i in range(24):
        k["drums"].add(you + 0.06 * i, timpani(48, 0.16 + 0.022 * i, 0.5), 0.5, 0, 0.3)
    # Standing down
    for at, n in ((50.6, 48), (51.1, 43), (51.6, 48), (52.1, 43)):
        k["pluck"].add(at, pizz(n, 0.5), 0.55, -0.1, 0.25)
    tune("toys", lambda n, d, v: s.felt(n, v, 2.0), [(0, 67, 1), (0.5, 76, 1), (1.5, 74, 1), (2.0, 74, 1), (2.5, 72, 1)], 50.6, 0, 0.42, 0.55, 0.1, 0.4)
    # Again
    back = START["ask"] + CUE["ask"]["alarm"]
    stab(back, "Cm", 0.4, 0.95, 0.75)
    drive(back, 0.75, "Cm", 0.8, 0.125), drive(START["relapse"], 1.0, "Cm", 0.9, 0.125, 2)
    tune("brass", horn, THEME, START["relapse"], -10, 0.95, 0.60, 0, 0.5, 0.25)
    for i in range(14):
        k["drums"].add(back + 0.125 * i, snare(0.25 + 0.02 * i), 0.55, 0.15, 0.2)
        if i % 2 == 0:
            k["drums"].add(back + 0.125 * i, timpani(48 if i % 4 == 0 else 43, 0.7), 0.6, 0, 0.3)
    # The theme gives up halfway, like everyone else
    last = START["quit"] + CUE["quit"]["lift"] + 0.42
    for at, n, d in ((0, 50, 0.18), (0.25, 49, 0.18), (0.5, 48, 0.55)):
        k["wood"].add(last + at, bassoon(n - 12, d, 0.6), 0.62, 0, 0.28)

    out = {name: track.out(close if name in ("pluck", "wood") else hall, 0.85) for name, track in k.items()}
    # Doors that shut on the music, hall and all: the counter, the stamp, dinner, nvm
    stop = [(START["days"] + CUE["days"]["flip"] + 0.02, 0.10), (START["slip"] + 1.45, 0.30), (START["dinner"], 0.012), (START["nvm"], 0.012), (START["quit"] - 0.01, 0.01)]
    again = [8.5, 38.0, 50.5, 57.0, 58.4]
    gate = np.ones(N)
    for (a, fade), b in zip(stop, again):
        gate *= 1 - s.ease((T - a) / fade) * s.ease((b - T) / 0.02)
    return {name: a * gate[:, None] for name, a in out.items()}


# ---------------------------------------------------------------- the building


def chime(soft=1.0):
    """The message. The first two notes of everything that follows."""
    out = np.zeros(round(1.4 * s.SR))
    for at, note, g in ((0.0, 79, 0.75), (0.115, 87, 1.0)):
        t, f = s.clock(1.4 - at), s.hz(note)
        x = (np.sin(2 * np.pi * f * t) + 0.30 * np.sin(2 * np.pi * 3.01 * f * t) * np.exp(-t * 24) + 0.2 * np.sin(4 * np.pi * f * t) * np.exp(-t * 9)) * np.exp(-t * 6.5) * np.minimum(1, t / 0.002)
        out[round(at * s.SR) :][: len(x)] += g * x
    return out * s.ease((1.4 - s.clock(1.4)) / 0.2) * 0.5 * soft


def rattle():
    t = s.clock(0.50)
    on = s.ease(t / 0.012) * s.ease((0.17 - t) / 0.02) + s.ease((t - 0.25) / 0.012) * s.ease((0.46 - t) / 0.03)
    x = np.tanh(2.4 * np.sin(2 * np.pi * 168 * t)) + 0.5 * np.sin(2 * np.pi * 336 * t) + 0.35 * np.sign(np.sin(2 * np.pi * 168 * t)) * s.lane(rng.standard_normal(len(t)), "band", (900, 3200))
    return s.lane(x, "high", 130) * on * 0.42


def klaxon(seconds=0.42, f=311):
    """Diaphragm horn. It winds up and winds down."""
    t = s.clock(seconds)
    pitch = f * (0.72 + 0.28 * s.ease(t / 0.10)) * (1 - 0.25 * s.ease((t - seconds + 0.12) / 0.12))
    ph = 2 * np.pi * np.cumsum(pitch) / s.SR
    x = np.tanh(3 * np.sin(ph) + 1.2 * np.sin(2 * ph + 0.6)) * (0.75 + 0.25 * np.sin(2 * np.pi * 31 * t))
    return s.lane(x, "band", (260, 2600)) * s.ease(t / 0.02) * s.ease((seconds - t) / 0.06) * 0.5


def servo(seconds, a=420, b=700, tone=0.35):
    """Small geared motor, pitch from a to b."""
    t = s.clock(seconds)
    f = a + (b - a) * np.sin(np.pi * np.clip(t / seconds, 0, 1)) ** 0.6
    ph = 2 * np.pi * np.cumsum(f) / s.SR
    x = tone * (np.sin(ph) + 0.4 * np.sin(2.02 * ph) + 0.25 * np.sign(np.sin(0.5 * ph))) + 0.35 * s.lane(rng.standard_normal(len(t)), "band", (1200, 5200)) * (0.6 + 0.4 * np.sin(0.25 * ph))
    return x * s.ease(t / 0.02) * s.ease((seconds - t) / 0.04) * 0.35


def paper(seconds=0.25, bright=3200):
    t = s.clock(seconds)
    grain = np.repeat(rng.uniform(0.2, 1, len(t) // 180 + 1), 180)[: len(t)]
    return s.lane(rng.standard_normal(len(t)), "band", (bright * 0.4, min(bright * 2.4, 16000))) * grain * np.sin(np.pi * t / seconds) ** 0.6 * 0.4


def slam(size=1.0):
    """Something much too heavy for the job."""
    t = s.clock(1.6)
    f = 44 + 90 * np.exp(-t * 34)
    x = np.tanh(2.6 * np.sin(2 * np.pi * np.cumsum(f) / s.SR) * np.exp(-t * 5.5))
    x += 0.5 * s.lane(rng.standard_normal(len(t)), "band", (90, 900)) * np.exp(-t * 16) + 0.35 * s.lane(rng.standard_normal(len(t)), "band", (900, 5000)) * np.exp(-t * 60)
    ring_ = sum(a * np.sin(2 * np.pi * q * t) * np.exp(-t * d) for q, a, d in ((212, 0.16, 7), (347, 0.12, 9), (589, 0.08, 12), (1130, 0.05, 18)))
    # small speakers have no bass, so the desk, the ink pad and everything in the drawer say it again higher up
    crack = s.lane(rng.standard_normal(len(t)), "band", (450, 3200)) * (np.exp(-t * 30) + 0.25 * np.exp(-t * 9))
    knock = sum(a * np.sin(2 * np.pi * q * t + q) * np.exp(-t * d) for q, a, d in ((420, 0.5, 20), (690, 0.4, 26), (1040, 0.3, 34)))
    return np.tanh(0.8 * x + ring_ + 1.3 * crack + 0.9 * knock) * s.ease((1.6 - t) / 0.4) * size


def drawer(v=1.0):
    t = s.clock(0.42)
    roll = s.lane(rng.standard_normal(len(t)), "band", (260, 1900)) * (0.6 + 0.4 * np.sign(np.sin(2 * np.pi * 47 * t))) * np.sin(np.pi * np.clip(t / 0.28, 0, 1)) * 0.35
    c = s.thunk(rng, rng.uniform(120, 190), 0.8)[: round(0.18 * s.SR)]
    roll[round(0.23 * s.SR) :][: len(c)] += 0.8 * c[: len(roll) - round(0.23 * s.SR)]
    return roll * v


def bell(note=96, seconds=2.2):
    t, f = s.clock(seconds), s.hz(note)
    x = sum(a * np.sin(2 * np.pi * f * r * t + r) * np.exp(-t * d) for r, a, d in ((1, 1, 2.2), (1.003, 0.6, 2.4), (2.01, 0.3, 4), (2.74, 0.4, 5), (5.2, 0.2, 10)))
    return x * np.minimum(1, t / 0.0006) * s.ease((seconds - t) / 0.4) * 0.35


def clink(f=3100, seconds=0.7):
    t = s.clock(seconds)
    x = sum(a * np.sin(2 * np.pi * f * r * t) * np.exp(-t * d) for r, a, d in ((1, 1, 11), (1.52, 0.7, 14), (2.31, 0.5, 20), (3.4, 0.25, 30)))
    c = s.click(rng, 4200, 3)
    x[: len(c)] += 0.4 * c
    return x * 0.3


def zap():
    t = s.clock(0.16)
    return np.sign(np.sin(2 * np.pi * 118 * t)) * s.lane(rng.standard_normal(len(t)), "band", (1400, 7000)) * np.exp(-t * 16) * 0.5


def effects():
    e, phone, near = s.Track(LONG), s.Track(LONG), s.Track(LONG)
    at = lambda shot, x: START[shot] + x  # noqa: E731
    ear = lambda shot, x, sig, gain, pan=0.0, room=0.15, track=e: track.add(at(shot, x), sig, gain, pan, room)  # noqa: E731
    tick = lambda f=2300, g=0.7: s.click(rng, f, 7, 0.6) * g  # noqa: E731

    # The phone
    for shot, g in (("never", 1.0), ("ask", 0.95), ("nvm", 0.70)):
        b = CUE[shot]["buzz"]
        ear(shot, b, rattle(), 0.50 * g, 0, 0.05, phone), ear(shot, b + 0.02, chime(), 0.85 * g, 0, 0.12, phone)
    a, b = CUE["never"]["fall"]
    ear("never", a, s.air(rng, b - a, (2600, 1200, 420, 130), 0.5, lambda x: x**1.8), 0.60, 0, 0.3)
    for i in range(7):  # the brass rings go by
        ear("never", b - 0.42 + 0.05 * i, s.air(rng, 0.12, (900, 500), 0.4), 0.30, (-1) ** i * 0.5, 0.2)
    # The well
    lock = CUE["shaft"]["lock"]
    ear("shaft", 0, slam(0.8), 0.60, 0, 0.6), ear("shaft", 0, s.air(rng, 2.3, (300, 900, 500), 0.7, lambda x: np.sin(np.pi * x) ** 0.6), 0.22, 0, 0.4)
    for i in range(12):
        ear("shaft", lock + 0.16 + 0.085 * i, s.thunk(rng, 150 - 7 * i, 1.4), 0.40 - 0.018 * i, (-1) ** i * 0.45, 0.5)
    for i in range(3):
        ear("shaft", lock + 0.05 + 1.0 * i, klaxon(), 0.30, 0.3 * (-1) ** i, 0.5)
    on = CUE["shaft"]["sign"]
    ear("shaft", on, s.thunk(rng, 95, 1.2), 0.42, 0, 0.4), ear("shaft", on, zap(), 0.18, 0, 0.3), ear("shaft", on + 0.12, s.thunk(rng, 110, 1.0), 0.35, 0, 0.4)
    # The board
    flip = CUE["days"]["flip"]
    ear("days", 0.0, klaxon(0.4), 0.16, 0.2, 0.5)
    ear("days", flip, s.air(rng, 0.13, (900, 2200), 0.5), 0.12), ear("days", flip + 0.12, s.thunk(rng, 170, 1.5), 0.72, 0, 0.3), ear("days", flip + 0.12, tick(1500), 0.45)
    ear("days", CUE["days"]["rise"][0], servo(0.17, 500, 900), 0.20, 0.35)
    ear("days", 1.72, tick(3200, 0.5), 0.25, 0.35)
    # Punctuation
    a, b, back = CUE["scan"]["sweep"]
    ear("scan", 0, servo(1.12, 210, 380, 0.45), 0.26, 0, 0.15), ear("scan", 0, s.moved(s.air(rng, 1.1, (1800, 2600), 0.2), -0.7, 0.7), 0.08)
    ear("scan", b, s.thunk(rng, 140, 0.9), 0.32, 0.5, 0.2), ear("scan", back, servo(0.3, 380, 640, 0.5), 0.36, 0.4), ear("scan", back + 0.29, s.thunk(rng, 170, 1.0), 0.30, 0.4)
    for i in range(3):
        ear("scan", back + 0.33 + 0.11 * i, bell_toy(94, 0.5, 0.25), 0.22, 0.4, 0.1)
    c = CUE["dot"]
    ear("dot", c["reach"][0], servo(0.3, 600, 820), 0.20, 0, 0.1, near), ear("dot", c["grab"][1], clink(2300, 0.3), 0.26, 0, 0.1, near)
    pop = s.clock(0.09)
    ear("dot", c["lift"][0] + 0.02, np.sin(2 * np.pi * np.cumsum(260 + 900 * (pop / 0.09) ** 1.5) / s.SR) * np.sin(np.pi * pop / 0.09), 0.42, 0, 0.1, near)
    ear("dot", c["lift"][0], servo(0.38, 520, 760), 0.15, 0, 0.1, near), ear("dot", c["enter"][0], servo(0.36, 330, 520), 0.20, 0.5, 0.1, near)
    for x in (1.42, 1.52, 1.72):
        ear("dot", x, tick(2800 if x < 1.7 else 1900, 0.6), 0.24, 0.4, 0.08, near)
    # The tiles, the gaps, the posters
    c = CUE["letters"]
    for row, count in ((0, 6), (1, 4)):
        for i in range(count):
            ear("letters", c["rows"][row] + c["pace"][row] * i + 0.09, s.thunk(rng, 260, 0.9), 0.24, -0.4 + 0.12 * i, 0.12)
    for g in c["gaps"]:
        ear("letters", g, zap(), 0.30, 0.3, 0.12)
    for g in c["posters"]:
        ear("letters", g, paper(0.18, 2600), 0.42, 0, 0.12), ear("letters", g + 0.15, s.thunk(rng, 230, 0.4), 0.34, 0, 0.15)
    # The archives
    c = CUE["archive"]
    for i, x in enumerate(c["lights"]):
        ear("archive", x, s.thunk(rng, 84, 1.3), 0.52 - 0.06 * i, 0, 0.6), ear("archive", x + 0.02, zap(), 0.08, 0, 0.3)
    for i in range(46):
        x = c["open"] + 0.15 + 3.2 * rng.uniform(0, 1) ** 1.3
        ear("archive", x, drawer(), rng.uniform(0.10, 0.24), rng.uniform(-0.9, 0.9), 0.4)
    ear("archive", c["open"], s.air(rng, 3.9, (110, 150, 140), 0.5, lambda x: s.ease(x * 6) * s.ease((1 - x) * 8)), 0.26, 0, 0.2)
    for i in range(8):
        side = (-1) ** i * 0.8
        ear("archive", c["open"] + 0.3 + 0.45 * i, s.moved(s.air(rng, 0.42, (700, 1700, 900), 0.35), side, 0.2 * side), 0.17, 0, 0.3)
    # Humor
    c = CUE["joke"]
    ear("joke", 0, servo(0.62, 160, 260, 0.5), 0.26, -0.3, 0.12), ear("joke", c["clamp"] + 0.08, s.thunk(rng, 125, 1.3), 0.62, 0, 0.2)
    for x in (1.95, 2.2, 3.55):
        ear("joke", x, tick(2400, 0.7), 0.32, 0, 0.08, near)
    ear("joke", 1.75, servo(0.2, 420, 560), 0.14, 0, 0.08, near), ear("joke", 2.75, servo(0.2, 560, 420), 0.14, 0, 0.08, near)
    ear("joke", c["stamp"], slam(0.7), 0.52, 0, 0.25), ear("joke", c["stamp"] + 0.18, servo(0.35, 300, 520), 0.12, 0, 0.1)
    # The theatre
    c = CUE["theatre"]
    ear("theatre", c["curtain"][0], paper(0.6, 1400), 0.30, 0, 0.3)
    for i in range(6):
        ear("theatre", c["fight"] + 0.13 * i, zap(), 0.26, (-1) ** i * 0.4, 0.2)
    for turn in c["turns"]:
        for i in range(8):
            ear("theatre", turn + 0.06 * i, s.ratchet(rng, 1300 + 60 * i, 1.0), 0.20, 0, 0.15)
        ear("theatre", turn + 0.5, s.thunk(rng, 105, 0.9), 0.44, 0, 0.2)
    ear("theatre", c["tear"], paper(0.32, 3400), 0.55, -0.1, 0.15)
    for i in range(4):
        ear("theatre", c["leave"][0] + 0.13 * i, s.thunk(rng, 300, 0.1), 0.16, 0.1 + 0.1 * i, 0.15)
    t = s.clock(2.3)
    cricket = np.sin(2 * np.pi * 4300 * t) * (np.sin(2 * np.pi * 26 * t) > 0) * (np.sin(2 * np.pi * 1.45 * t) > 0.1)
    ear("theatre", 3.7, s.lane(cricket, "band", (3200, 6200)) * s.ease(t / 0.4) * s.ease((2.3 - t) / 0.3), 0.035, 0.5, 0.3)
    ear("theatre", 5.12, bell(77, 0.5), 0.12, 0.3, 0.2)
    # Common Sense
    c = CUE["sense"]
    ear("sense", 0.3, s.air(rng, 1.6, (900, 500, 220), 0.5), 0.16, 0, 0.2)
    ear("sense", c["open"][0], np.concatenate([s.ratchet(rng, 900 + 70 * i, 1.2)[: round(0.05 * s.SR)] for i in range(8)]), 0.26, 0, 0.12, near)
    ear("sense", c["rise"][0], servo(0.34, 700, 1150), 0.12, 0, 0.08, near)
    for shot, seconds in (("sense", 3.0), ("slip", 4.0), ("quit", 3.0)):
        t = s.clock(seconds)
        hum = (np.sin(2 * np.pi * 120 * t) + 0.5 * np.sin(2 * np.pi * 240 * t) + 0.4 * np.sin(2 * np.pi * 360 * t) + 0.25 * np.sin(2 * np.pi * 600 * t)) * s.ease(t / 0.05) * s.ease((seconds - t) / 0.05)
        ear(shot, 0, hum, 0.007 if shot == "sense" else 0.012, 0.2, 0.0, near)
        for x in CUE[shot].get("flicker", ()):
            ear(shot, x, zap(), 0.10, 0.2, 0.05, near)
    for shot in ("slip", "quit"):
        c = CUE[shot]
        a, b = c["offer"]
        ear(shot, a, paper(b - a + 0.05, 2400), 0.42, 0, 0.06, near), ear(shot, b + 0.12, paper(0.16, 2800), 0.26, 0, 0.06, near)
        for x in c["blink"]:
            ear(shot, x, tick(3400, 0.5), 0.20, 0, 0.05, near)
        ear(shot, c["stamp"] - 0.16, s.air(rng, 0.16, (240, 900), 0.6, lambda x: x**2), 0.45, 0, 0.05, near)
        ear(shot, c["stamp"], slam(1.0), 0.92, 0, 0.10, near)
        ear(shot, c["lift"], s.air(rng, 0.6, (300, 160), 0.5), 0.16, 0, 0.1, near)
        for i in range(4):  # the bulb keeps swinging
            ear(shot, c["lift"] + 0.3 + 0.33 * i, servo(0.10, 1500, 1750, 0.6), 0.035 / (1 + 0.5 * i), 0.3 * (-1) ** i, 0.05, near)
        if c["back"][0] < 10:
            ear(shot, c["back"][0], paper(0.75, 1900), 0.28, 0, 0.06, near), ear(shot, c["sink"][0], servo(0.5, 620, 420), 0.10, 0, 0.05, near)
    # Everything at once
    for i in range(5):
        ear("chaos", 0.02 + 0.5 * i, klaxon(0.34, 311 if i % 2 else 294), 0.24, (-1) ** i * 0.4, 0.4)
    ear("chaos", 0, s.air(rng, 4.4, (90, 130, 200, 300), 0.7, lambda x: 0.4 + 0.6 * x), 0.30, 0, 0.2)
    for i in range(26):
        ear("frenzy", -0.6 + 1.7 * rng.random(), drawer(), rng.uniform(0.10, 0.22), rng.uniform(-0.9, 0.9), 0.3)
    for i in range(14):
        ear("press", 0.11 * i, s.thunk(rng, 92 if i % 2 else 118, 1.1), 0.26 + 0.012 * i, (-1) ** i * 0.6, 0.2)
        ear("press", 0.055 + 0.11 * i, s.ratchet(rng, 1100 + 50 * i, 0.9), 0.16, 0.2, 0.15)
    ear("press", 0, servo(1.5, 140, 620, 0.5), 0.26, 0, 0.2)
    ear("verdict", 0.0, s.air(rng, 0.5, (900, 260), 0.6, lambda x: (1 - x) ** 2), 0.30, 0, 0.3)
    for x in CUE["verdict"]["words"]:
        ear("verdict", x, s.thunk(rng, 78, 1.3), 0.70, 0, 0.3), ear("verdict", x - 0.08, paper(0.12, 2600), 0.20, 0, 0.1)
    # Meanwhile
    c = CUE["dinner"]
    ear("dinner", c["down"][1], clink(2950), 0.26, -0.1, 0.10, near), ear("dinner", c["down"][1] + 0.16, clink(3350, 0.4), 0.12, -0.05, 0.10, near)
    ear("dinner", c["up"][0] + 0.12, clink(2700, 0.5), 0.09, -0.2, 0.1, near)
    for i in range(7):
        ear("dinner", c["roll"][0] + 0.02 + 0.13 * i * (1 + 0.10 * i), tick(1700, 0.4), 0.05, 0.1 + 0.05 * i, 0.05, near)
    for i in range(4):
        ear("dinner", 0.55 + 1.0 * i, s.ratchet(rng, 1900 if i % 2 else 1650, 1.4), 0.055, 0.6, 0.35, near)  # a clock in another room
    ear("dinner", 3.35, clink(2050, 0.9), 0.10, 0.45, 0.2, near)
    # Standing down, and not
    ear("calm", 0.05, s.air(rng, 1.0, (500, 130), 0.5), 0.12, 0, 0.3)
    ear("calm", CUE["calm"]["flip"] + 0.12, s.thunk(rng, 190, 1.2), 0.45, 0, 0.25), ear("calm", CUE["calm"]["flip"] + 0.16, bell(91), 0.42, 0.1, 0.35)
    for i in range(4):
        ear("ask", CUE["ask"]["alarm"] + 0.45 * i, klaxon(0.36, 311 if i % 2 else 330), 0.28, (-1) ** i * 0.4, 0.4)
    c = CUE["relapse"]
    ear("relapse", c["flip"] + 0.10, s.thunk(rng, 150, 1.6), 0.80, 0, 0.3), ear("relapse", c["drop"] + 0.12, s.thunk(rng, 205, 2.2), 0.80, 0.2, 0.4), ear("relapse", c["drop"] + 0.34, s.thunk(rng, 240, 1.8), 0.35, 0.2, 0.4)

    room = s.hall(rng, 1.5, 5600, 0.5)
    building, small = e.out(room, 0.75), near.out(s.hall(rng, 0.35, 4800, 0.7), 0.6)
    hush = np.ones(N)  # rooms end where the picture does
    for a, b in ((START["slip"] + CUE["slip"]["stamp"] - 0.9, START["chaos"]), (START["dinner"], START["calm"]), (START["nvm"], LONG)):
        hush *= 1 - s.ease((T - a) / 0.02) * s.ease((b - T) / 0.01)
    air = s.shape(rng.standard_normal((N, 2)), lambda f: s.high(120)(f) * s.low(800, 1)(f))
    air = air / air.std() * 10 ** (-62 / 20)
    return dict(building=s.shape(building * hush[:, None] + small, s.high(34, 2)) + air, phone=phone.out(s.hall(rng, 0.6, 6000, 0.6), 0.5) * (1 - s.ease((T - START["nvm"] - 1.40) / 0.1) * s.ease((LONG - T) / 0.01))[:, None])


def narration():
    n = s.Track(LONG)
    for key, start in LINE["voice"].items():
        a, rate = sf.read(WORK / f"voice/{key}.wav")
        if rate != s.SR:
            raise ValueError(f"{key}.wav must be 48 kHz")
        a = np.pad(a if a.ndim == 1 else a.mean(1), (0, 2400))
        a = s.shape(a, lambda f: s.high(95)(f) * s.bell(230, 1.2, 0.6)(f) * s.bell(3400, 2.0, 0.8)(f) * s.bell(7600, -1.5, 0.35)(f))
        level = np.sqrt(np.maximum(s.uniform_filter1d(a * a, round(0.18 * s.SR)), 1e-9))
        loud = np.sqrt(np.mean(a[np.abs(a) > 0.01] ** 2))
        a = a * np.clip((loud / np.maximum(level, loud * 0.5)) ** 0.25, 0.85, 1.2)
        a = 0.42 * np.tanh(a / np.sqrt(np.mean(a[np.abs(a) > 0.01] ** 2)) * 0.13 / 0.42)
        n.add(start, a, LINE.get("loud", {}).get(key, 0.96), 0, 0.03)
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
    voice = narration()
    speech = s.presence(voice)
    ride = 10 ** (np.interp(T, *zip(*LINE["ride"])) / 20)[:, None]
    parts = {k: s.duck(a, speech, 6.0, 19.0, 10.0) * LEVELS[k] * ride for k, a in raw.items()}
    fx = {k: s.duck(load(f"source-{k}"), speech, 3.0, 8.0, 5.0) for k in ("building", "phone")}
    full = dict(narration=voice, music=sum(parts.values()), **fx)
    report = {}
    report["mix"], gain = master(full, OUT / "mix.wav")
    report["music-master"], _ = master(dict(music=sum(a * LEVELS[k] for k, a in raw.items())), OUT / "music-master.wav", -16.0)
    full["effects"] = fx["building"] + fx["phone"]
    for name, a in [*full.items(), *((f"music-{k}", v) for k, v in parts.items())]:
        a = a * gain
        sf.write(OUT / f"stem-{name}.wav", a, s.SR, subtype="PCM_24" if np.abs(a).max() < 1 else "FLOAT")
        report[f"stem-{name}"] = s.measure(OUT / f"stem-{name}.wav")
    (OUT / "levels.json").write_text(json.dumps(report, indent=1), encoding="utf8")
    for name, row in report.items():
        print(f"{name:18}", row)
