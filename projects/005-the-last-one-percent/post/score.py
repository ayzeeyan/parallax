"""Score, machinery, cast and mix. Notes are data here. Effects read each shot's cue.json, so they follow the picture.

python post/score.py            everything, 48 kHz, in renders/p005/audio
python post/score.py --mix      keep rendered music and effects, rebuild voices and the mix

One tune, the workers' tune: D D F E C# D A. Struck on steel in D minor when things are bad, sung in D major when a
cable arrives, picked out on a toy piano when it turns out to be a slow one. DRAGON TRUCK plays on top of it and wins.
"""

import json
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

HOME = Path(__file__).resolve().parents[1]
ROOT = HOME.parents[1]
sys.path[:0] = [str(ROOT), str(HOME / "post")]
import band as b  # noqa: E402
from studio import score as s  # noqa: E402

WORK = ROOT / "renders/p005"
OUT = WORK / "audio"
LINE = json.loads((HOME / "timeline.json").read_text(encoding="utf8"))
LONG = LINE["seconds"]
START = {name: at for name, at, _ in LINE["shots"]}
CUE = {name: json.loads((HOME / name / "cue.json").read_text(encoding="utf8")) for name in START}
LEVELS = dict(strings=0.66, brass=0.30, wood=0.62, small=1.25, choir=0.55, drums=0.52, game=0.50)
rng = b.rng
N = round(LONG * s.SR)
T = np.arange(N) / s.SR

MINOR = [(0, 62, 0.5), (0.5, 62, 0.5), (1, 65, 1), (2, 64, 0.5), (2.5, 61, 0.5), (3, 62, 1), (4, 57, 1.6)]
MAJOR = [(0, 62, 0.5), (0.5, 62, 0.5), (1, 66, 1), (2, 64, 0.5), (2.5, 61, 0.5), (3, 62, 1), (4, 69, 1.8)]
CHORDS = dict(Dm=(38, (62, 65, 69)), Bb=(34, (62, 65, 70)), Gm=(43, (62, 67, 70)), A=(33, (61, 64, 69)), D=(38, (62, 66, 69)), G=(43, (62, 67, 71)), Bm=(35, (62, 66, 71)), Em=(40, (59, 64, 67)), A4=(33, (62, 64, 69)))


def spoken():
    """(film second, line, shot) for every line: those spoken on camera and those heard over a picture."""
    out = [(at, key, None) for key, at in LINE["voice"].items()]
    for shot, cue in CUE.items():
        for says in cue.get("says", {}).values():
            out += [(START[shot] + at, key, shot) for key, at in says]
    return sorted(out)


def moment(shot, track, index=1):
    """When a cue track makes its numbered move, in film seconds."""
    return START[shot] + track[index][0]


def music():
    k = {name: s.Track(LONG) for name in LEVELS}
    hall, vast, close = s.hall(rng, 1.9, 5600), s.hall(rng, 3.4, 6200, 0.3, 0.03), s.hall(rng, 0.8, 5200, 0.6)

    def tune(track, player, notes, at, beat, up=0, v=0.6, gain=0.5, pan=0.0, room=0.3, tail=0.92):
        for x, note, length in notes:
            k[track].add(at + x * beat, player(note + up, length * beat * tail, v), gain, pan, room)

    ping = lambda n, d, v: b.anvil(n, v)  # noqa: E731
    tinkle = lambda n, d, v: b.toy(n, v)  # noqa: E731

    def drive(at, seconds, chord, v=0.6, step=0.2, lift=0, shape=(0, 0, 7, 0, 12, 0, 7, 3)):
        root = CHORDS[chord][0] + 12
        for i in range(round(seconds / step)):
            k["strings"].add(at + i * step, b.bow(root + lift + shape[i % 8], step * 0.55, v * (1.0 if i % 4 == 0 else 0.7)), 0.5, -0.2, 0.2)

    def stab(at, chord, seconds=0.25, v=0.85, gain=0.6, lift=0, drum=True):
        root, notes = CHORDS[chord]
        for n in (root + 12, *notes, notes[0] + 12):
            k["brass"].add(at, b.horn(n + lift, seconds, v), gain * 0.5, rng.uniform(-0.4, 0.4), 0.4)
        for n in notes:
            k["strings"].add(at, b.bow(n + lift, min(seconds, 0.3), v), gain * 0.5, 0.2, 0.3)
        if drum:
            k["drums"].add(at, b.timpani(root + 12 if root < 40 else root, v), gain, 0, 0.3)

    # 1. The sign. Already falling
    snap = START["sign"] + CUE["sign"]["snap"]
    for i in range(3):
        k["strings"].add(0.0 + 0.055 * i, b.bow(74 + i, 0.05, 0.9), 0.5, 0, 0.2)
    stab(snap, "Dm", 0.35, 1.0, 1.0), k["drums"].add(snap, b.cymbal(1.6, 0.8), 0.5, 0, 0.2)
    drive(snap + 0.4, 2.0, "Dm", 0.62)
    tune("small", ping, MINOR[:6], 1.36, 0.30, 12, 0.7, 0.42, 0.2, 0.25), tune("wood", b.bassoon, MINOR[:6], 1.36, 0.30, -12, 0.7, 0.5, -0.1, 0.2)
    # 2. The city goes out in eight steps, and so does the scale
    at = START["city"]
    k["strings"].add(at, b.legato(50, 0.75, 0.9, 0.02, 0.2), 0.8, 0, 0.5)
    for i, n in enumerate((62, 65, 69, 74, 77, 81)):
        k["strings"].add(at + 0.07 * i, b.bow(n, 0.07, 0.85), 0.5, -0.5 + 0.2 * i, 0.4)
    for i, n in enumerate((74, 73, 72, 70, 69, 65, 64, 62)):
        x = START["city"] + CUE["city"]["districts"][i][1][0]
        k["brass"].add(x, b.horn(n - 12, 0.11, 0.8), 0.42, -0.3 + 0.08 * i, 0.5), k["strings"].add(x, b.bow(n - 24, 0.11, 0.8), 0.6, 0.2, 0.3)
    k["strings"].add(at + 1.85, b.legato(38, 0.5, 0.7, 0.05, 0.2), 0.9, 0, 0.4)
    # 3. Nobody panic: a gallop
    at = START["panic"]
    for i in range(13):
        x = at + 0.14 * i
        k["small"].add(x, b.pizz((50, 57, 53, 57)[i % 4], 0.62), 0.5, -0.2, 0.15)
        k["wood"].add(x, b.clarinet((74, 77, 76, 73, 74, 81, 80, 77, 76, 73, 70, 73, 74)[i], 0.09, 0.6), 0.30, 0.3, 0.25)
        k["drums"].add(x, b.snare(0.30 if i % 2 else 0.12), 0.4, 0.2, 0.15)
    # 4. Brightness: winding up, and out
    at, slam_ = START["lever"], START["lever"] + CUE["lever"]["light"][3][0]
    n = round((slam_ - at) / 0.13)
    for i in range(n):
        k["strings"].add(at + 0.13 * i, b.bow(57 + i, 0.08, 0.55 + 0.04 * i), 0.62, 0.1, 0.2)
        k["drums"].add(at + 0.13 * i, b.timpani(45, 0.25 + 0.05 * i, 0.6), 0.5, 0, 0.2)
    stab(slam_, "Dm", 0.10, 1.0, 0.8)
    for x, note in ((1.45, 50), (1.72, 51)):  # two eyes, two notes
        k["small"].add(at + x, b.pizz(note, 0.45), 0.55, 0, 0.35)
    k["small"].add(at + CUE["lever"]["lever"][4][0] + 0.06, b.toy(86, 0.5), 0.5, 0.1, 0.35)
    # 5. Four apps go politely
    at = START["apps"]
    for i in range(4):
        k["small"].add(at + 0.02 + 0.24 * i, b.pizz((50, 57)[i % 2], 0.55), 0.55, -0.1, 0.15)
    for i, chord in enumerate(("Dm", "Bb", "Gm", "A")):
        stab(moment("apps", CUE["apps"]["rise"][i]) + 0.22, chord, 0.09, 0.8, 0.5)
    pop = moment("apps", CUE["apps"]["rise"][4])
    k["small"].add(pop + 0.05, b.toy(90, 0.7), 0.7, 0.4, 0.3), k["small"].add(pop + 0.13, b.toy(93, 0.6), 0.6, 0.4, 0.3)
    k["wood"].add(pop + 0.42, b.bassoon(45, 0.16, 0.6), 0.5, -0.2, 0.2), k["wood"].add(pop + 0.62, b.bassoon(44, 0.5, 0.6), 0.45, -0.2, 0.2)
    down = moment("apps", CUE["apps"]["rise"][4], 3)
    for i, n in enumerate((62, 61, 60, 59, 58)):
        k["wood"].add(down - 0.02 + 0.085 * i, b.clarinet(n, 0.07, 0.5), 0.40, 0.3, 0.25)
    # 6. Backup power: a fanfare for a machine, then a music box for its engine
    at = START["gen"]
    stab(at, "Bb", 0.32, 1.0, 0.85), stab(at + 0.36, "D", 0.62, 1.0, 0.95)
    k["drums"].add(at + 0.36, b.cymbal(1.4, 0.6), 0.5, 0, 0.3)
    turn = 1 / CUE["gen"]["rate"] / 2
    for i in range(8):
        x = at + 1.1 + turn * i
        k["small"].add(x, b.pizz((38, 45)[i % 2] + 12, 0.40), 0.5, -0.2, 0.12)
    tune("small", tinkle, MINOR, at + 1.1, turn, 24, 0.38, 0.42, 0.2, 0.3)
    # 7. Salvation
    at, seat = START["arrive"], START["seat"] + CUE["seat"]["surge"][1][0]
    k["strings"].add(at + 0.1, b.legato(26, 3.3, 0.6, 0.8, 0.6), 0.9, 0, 0.5)
    path = [(at + 0.35, 1.55, "D"), (at + 1.75, 1.45, "Bm"), (at + 3.05, 1.40, "G"), (at + 4.3, 1.1, "Em"), (at + 5.3, seat - at - 5.3 + 0.02, "A4")]
    for i, (x, d, chord) in enumerate(path):
        root, notes = CHORDS[chord]
        grow = 0.50 + 0.11 * i
        k["strings"].add(x, b.legato(root, d, grow, 0.25, 0.5), 0.75, 0.1, 0.5)
        for j, n in enumerate((root + 12, *notes, notes[0] + 12, notes[1] + 12)):
            k["strings"].add(x, b.legato(n, d, grow, 0.35, 0.6), 0.42, -0.5 + 0.2 * j, 0.7)
            if j:
                k["choir"].add(x, b.choir(n, d, grow, 0.4, 0.7), 0.42, 0, 0.8)
        for j, n in enumerate((root + 24, *[q + 12 for q in notes], notes[0] + 24, notes[1] + 24)):
            k["small"].add(x + 0.075 * j, b.harp(n, 0.45), 0.34, -0.5 + 0.2 * j, 0.6)
    tune("brass", b.horn, MAJOR, at + 1.75, 0.62, 0, 0.58, 0.85, -0.1, 0.8, 0.98), tune("strings", b.legato, [(x, n, d) for x, n, d in MAJOR if d >= 1], at + 1.75, 0.62, 12, 0.7, 0.8, 0.1, 0.8, 0.98)
    for i in range(14):
        k["drums"].add(seat - 0.7 + 0.05 * i, b.timpani(45, 0.12 + 0.045 * i, 0.5), 0.6, 0, 0.4)
    k["drums"].add(seat - 1.1, s.reverse(b.cymbal(1.15, 0.9)), 0.5, 0, 0.2)
    # 8. It worked
    stop = START["panel"] + CUE["panel"]["lit"][1][0]
    stab(seat, "D", 0.7, 1.0, 1.1), k["drums"].add(seat, b.cymbal(2.4, 1.0), 0.7, 0, 0.3)
    beat = 0.29
    tune("brass", b.horn, MAJOR, seat + 0.58, beat, 12, 0.9, 0.62, 0, 0.5), tune("strings", b.legato, MAJOR, seat + 0.58, beat, 24, 0.8, 0.40, 0.2, 0.5), tune("small", ping, MAJOR, seat + 0.58, beat, 24, 0.6, 0.35, 0.3, 0.3)
    for i in range(12):
        x = seat + 0.58 + beat * i
        if x > stop:
            break
        chord = ("D", "D", "D", "G", "A", "A", "D", "D", "G", "G", "A", "A")[i]
        stab(x, chord, 0.13, 0.75, 0.42)
        k["drums"].add(x + beat / 2, b.snare(0.5), 0.5, 0.2, 0.2), k["drums"].add(x + beat * 0.75, b.snare(0.3), 0.4, 0.2, 0.2)
        for j, n in enumerate(CHORDS[chord][1]):
            k["choir"].add(x, b.choir(n + 12, 0.16, 0.8, 0.03, 0.2), 0.35, 0, 0.5)
    tune("brass", b.horn, MAJOR[:4], seat + 0.58 + 6 * beat, beat, 14, 0.95, 0.62, 0, 0.5)
    # 9. We can work with that: the tune, in socks
    at = START["deal"] + 2.35
    for x, note in ((0.0, 74), (0.22, 74), (0.44, 78), (0.88, 76), (1.10, 73)):
        k["small"].add(at + x + 0.35, b.toy(note, 0.34), 0.5, 0.1, 0.35)
    for x, note in ((0.35, 50), (0.79, 57), (1.23, 45)):
        k["small"].add(at + x, b.pizz(note, 0.35), 0.5, -0.1, 0.25)
    # 10. Something enormous is choosing
    at, hot = START["sky"], moment("sky", CUE["sky"]["hot"])
    for n in (26, 38, 39, 45):
        k["strings"].add(at + 0.3, b.legato(n, hot - at - 0.3, 0.75, 0.9, 0.1), 0.55, 0, 0.5)
    for i in range(18):
        k["strings"].add(hot - 0.95 + 0.053 * i, b.bow((74, 75)[i % 2] + i // 6, 0.04, 0.35 + 0.03 * i), 0.4, 0.3, 0.3)
    # 11. DRAGON TRUCK
    riff = (40, 40, 52, 40, 41, 40, 50, 47)
    step, end = 0.105, START["beg"] + CUE["beg"]["off"]

    def pluck(note, seconds, v=0.8):  # a cheap and very loud game synthesiser
        t = s.clock(seconds + 0.05)
        ph = 2 * np.pi * s.hz(note) * t
        x = np.tanh(2.5 * (np.sign(np.sin(ph)) * 0.5 + np.sign(np.sin(1.006 * ph)) * 0.4 + 0.5 * np.sin(ph / 2)))
        return s.lane(x, "low", 5200) * np.exp(-t * 5) * s.ease((seconds + 0.05 - t) / 0.04) * v * 0.32

    for i, n in enumerate((76, 80, 83, 88)):
        k["game"].add(hot + 0.07 * i, pluck(n, 0.16), 0.6, 0.2, 0.2)
    i, x = 0, START["launch"] + 0.36
    while x < end:
        late = x - START["whirl"]
        lift = 0 if late < 0 else int(late / 0.42)
        k["game"].add(x, pluck(riff[i % 8] + lift, 0.10, 0.9), 0.75, -0.2, 0.1)
        if i % 4 == 0:
            k["game"].add(x, pluck((64, 67, 65, 71)[i // 4 % 4] + 12 + lift, 0.34, 0.6), 0.55, 0.35, 0.25), k["drums"].add(x, s.kick(1.0), 1.0, 0, 0.05)
        if i % 4 == 2:
            k["drums"].add(x, b.snare(0.9), 0.9, 0, 0.2)
        if late >= 0 and i % 2 == 0:
            k["strings"].add(x, b.bow(62 + lift + (i // 2) % 5, 0.09, 0.8), 0.6, 0.3, 0.3)
        x += step
        i += 1
    tune("brass", b.horn, MINOR, START["whirl"], 0.21, 0, 1.0, 0.85, 0, 0.4), tune("brass", b.horn, MINOR, START["whirl"] + 1.26, 0.21, 2, 1.0, 0.9, 0, 0.4), tune("brass", b.horn, MINOR[:3], START["whirl"] + 2.4, 0.15, 5, 1.0, 0.95, 0, 0.4)
    # 12. After the last word
    k["wood"].add(LONG - 0.36, b.bassoon(38, 0.22, 0.6), 0.55, 0, 0.12)

    out = {name: t.out(vast if name == "choir" else close if name in ("small", "wood", "game") else hall, 0.9) for name, t in k.items()}
    # Doors that shut on the music, hall and all
    shut = [(slam_ + 0.16, 0.12, slam_ + 0.34), (stop + 0.42, 0.05, START["deal"] + 2.0), (end, 0.006, LONG - 0.40), (START["arrive"] - 0.25, 0.25, START["arrive"])]
    gate = np.ones(N)
    for a, fade, again in shut:
        gate *= 1 - s.ease((T - a) / fade) * s.ease((again - T) / 0.02)
    # SLOW CHARGING takes the power from the orchestra too: the recording itself runs down
    i0, n = round(stop * s.SR), round(0.42 * s.SR)
    u = np.arange(n) / n
    read = i0 + np.cumsum((1 - u) ** 1.6)
    for name, a in out.items():
        left = np.clip(read.astype(int), 0, N - 2)
        f = (read - left)[:, None]
        slow = a[left] * (1 - f) + a[left + 1] * f
        a = a * gate[:, None]
        a[i0 : i0 + n] = slow * (1 - s.ease((u - 0.8) / 0.2))[:, None]
        out[name] = a
    return out


def effects():
    e, near = s.Track(LONG), s.Track(LONG)
    ear = lambda shot, x, sig, gain, pan=0.0, room=0.15, track=e: track.add(START[shot] + x, sig, gain, pan, room)  # noqa: E731
    tick = lambda f=2300, g=0.7: s.click(rng, f, 7, 0.6) * g  # noqa: E731
    blink = lambda: np.concatenate([tick(2900, 0.5)[:2000], tick(2200, 0.4)])  # noqa: E731

    # Sign
    c = CUE["sign"]
    ear("sign", 0, b.creak(0.2, 190), 0.55, 0, 0.1), ear("sign", c["snap"], b.clank(330, 1.4), 0.9, 0.4, 0.3), ear("sign", c["snap"], b.slam(0.9), 0.75, 0, 0.2)
    t = s.clock(0.5)
    ear("sign", c["snap"], np.sin(2 * np.pi * np.cumsum(900 - 650 * s.ease(t / 0.4)) / s.SR) * np.exp(-t * 9) * 0.5, 0.35, 0.6, 0.3)  # cable
    for x in c["sparks"]:
        ear("sign", x, b.zap(0.3), 0.42, 0.5, 0.2)
    ear("sign", 0.55, b.creak(0.5, 130), 0.3, -0.2, 0.15), ear("sign", 1.35, b.servo(0.25, 300, 420), 0.25, 0, 0.1)
    for x in (0.02, 0.62, 1.22, 1.82):  # low battery, from somewhere above
        ear("sign", x, b.ding(76, 0.4), 0.28, 0.1, 0.4), ear("sign", x + 0.11, b.ding(71, 0.5), 0.28, 0.1, 0.4)
    # City
    ear("city", 0, s.air(rng, 0.9, (300, 1400, 700), 0.6), 0.55, 0, 0.3)
    for i, d in enumerate(CUE["city"]["districts"]):
        ear("city", d[1][0], s.thunk(rng, 92 - 4 * i, 1.1), 0.62, 0.3 * (-1) ** i, 0.4), ear("city", d[1][0], b.down(0.45, 700 - 50 * i, 50), 0.30, 0.3 * (-1) ** i, 0.4)
    # Nobody panic
    for i in range(3):
        ear("panic", 0.05 + 0.6 * i, b.klaxon(0.4), 0.22, 0.5 * (-1) ** i, 0.4)
    for i in range(24):
        ear("panic", 0.07 * i + 0.02 * rng.random(), s.thunk(rng, rng.uniform(190, 320), 0.7), 0.13, rng.uniform(-0.8, 0.8), 0.15)
    ear("panic", 1.40, b.servo(0.3, 420, 260), 0.30, 0, 0.1)
    # Brightness
    c = CUE["lever"]
    for i in range(5):
        ear("lever", 0.05 + 0.19 * i, b.creak(0.12, 260 + 20 * i), 0.24, 0.1 * (-1) ** i, 0.15)
    for k in (1, 2):
        ear("lever", c["lever"][k][0], b.clank(420, 1.0), 0.7, 0, 0.25)
    ear("lever", c["lever"][3][0], b.creak(0.14, 420), 0.5), ear("lever", c["lever"][3][0] + 0.13, b.slam(1.0), 0.95, 0, 0.35), ear("lever", c["light"][3][0], b.down(0.8, 1200, 40), 0.55, 0, 0.3)
    for x in (1.32, 1.74):
        ear("lever", x, b.servo(0.08, 900, 1100), 0.18, 0, 0.1, near)
    for x in (1.95, 2.55):
        ear("lever", x, blink(), 0.40, 0, 0.1, near)
    ear("lever", c["lever"][4][0], b.creak(0.08, 380), 0.45), ear("lever", c["lever"][4][0] + 0.05, b.clank(560, 0.8), 0.6, 0, 0.2)
    # Apps
    c = CUE["apps"]
    ear("apps", 0.90, b.servo(0.14, 500, 800), 0.28)
    for i in range(4):
        x = c["rise"][i][1][0]
        ear("apps", x, b.down(0.3, 800 - 90 * i, 60), 0.35, (-0.5, -0.1, 0.4, 0.6)[i], 0.3), ear("apps", x + 0.22, s.thunk(rng, 85 - 5 * i, 1.0), 0.70, (-0.5, -0.1, 0.4, 0.6)[i], 0.3)
    x = c["rise"][4][1][0]
    ear("apps", x, b.servo(0.15, 260, 900, 0.5), 0.5, 0.4, 0.15), ear("apps", x + 0.13, b.clank(700, 0.8), 0.5, 0.4, 0.2)
    ear("apps", 1.95, b.servo(0.32, 240, 330, 0.5), 0.30, -0.2, 0.1), ear("apps", 2.05, blink(), 0.3, -0.2, 0.08, near)
    ear("apps", c["rise"][4][2][0], b.servo(0.18, 360, 280, 0.5), 0.3, 0.4, 0.15), ear("apps", c["rise"][4][3][0], b.servo(0.40, 420, 200, 0.5), 0.42, 0.4, 0.15)
    # Backup power
    c = CUE["gen"]
    ear("gen", 0, s.air(rng, 1.3, (90, 180, 120), 0.6), 0.5, 0, 0.4), ear("gen", 0.68, s.air(rng, 0.6, (1200, 400, 200), 0.6), 0.45, 0, 0.2)
    half = 0.5 / c["rate"]
    for i in range(1, round(3.55 / half)):
        x, soft = i * half, 0.25 if i * half < 0.9 else 1.0
        ear("gen", x, b.creak(0.16, 520 if i % 2 else 610), 0.26 * soft, 0.1, 0.12, near), ear("gen", x + 0.12, s.ratchet(rng, 1500, 1.0), 0.16 * soft, 0.1, 0.1, near)
    # The port
    t = s.clock(3.4)
    ear("arrive", 0.0, s.air(rng, 3.3, (70, 110, 90), 0.6, lambda u: np.sin(np.pi * u) ** 0.5), 0.75, 0, 0.5), ear("arrive", 0.25, s.thunk(rng, 48, 0.4), 0.8, 0, 0.7)
    ear("arrive", 0.35, s.air(rng, 1.6, (1800, 5200), 0.5, lambda u: np.sin(np.pi * u)), 0.10, 0, 0.6)
    ear("faces", 0.3, b.servo(0.4, 520, 700, 0.3), 0.10, -0.2, 0.2, near), ear("faces", 1.5, b.servo(0.5, 300, 380, 0.3), 0.10, 0, 0.2, near)
    hit = CUE["seat"]["surge"][1][0]
    ear("seat", 0, s.air(rng, 0.45, (200, 900), 0.6, lambda u: u**1.5), 0.6, 0, 0.2), ear("seat", hit, b.slam(1.1), 1.0, 0, 0.45), ear("seat", hit + 0.02, b.clank(240, 1.4), 0.7, 0, 0.4)
    ear("seat", hit + 0.03, s.moved(s.air(rng, 0.8, (500, 3000, 6000), 0.5, lambda u: (1 - u) ** 1.2), -0.5, 0.5), 0.30, 0, 0.4)
    for i in range(8):
        ear("return", CUE["return"]["districts"][7 - i][1][0], s.thunk(rng, 110 + 14 * i, 0.9), 0.36, 0.3 * (-1) ** i, 0.3)
    for i in range(16):
        ear("joy", 1.6 * rng.random(), s.thunk(rng, rng.uniform(160, 300), 0.6), 0.15, rng.uniform(-0.8, 0.8), 0.2)
    # Two words
    ear("panel", 0.18, b.ding(81, 0.35), 0.8, 0, 0.12, near), ear("panel", 0.32, b.ding(74, 0.9), 0.8, 0, 0.12, near), ear("panel", 0.18, b.zap(0.1), 0.15, 0, 0.1, near)
    ear("panel", CUE["panel"]["small"][1][0], tick(1800, 0.7), 0.35, 0, 0.1, near)
    t = s.clock(1.3)
    ear("panel", 0.3, np.sin(2 * np.pi * 100 * t) * s.ease(t / 0.1) * s.ease((1.3 - t) / 0.02) + 0.5 * np.sin(2 * np.pi * 200 * t) * s.ease((1.3 - t) / 0.02), 0.012, 0, 0, near)
    # Hats come down
    g = 70.0
    for h, pan in zip(CUE["deal"]["hats"], (-0.4, 0.6)):
        v, y = h["v"][1], h["from"][1]
        land = h["at"] + (v + (v * v + 2 * g * y) ** 0.5) / g
        for q, (dx, gain) in enumerate(((0, 1.0), (0.257, 0.45), (0.36, 0.25), (0.44, 0.16), (0.50, 0.1))):
            ear("deal", land + dx, b.clank(610 - 40 * q + 90 * pan, gain), 0.75, pan, 0.35)
    for x in (1.72, 1.90):
        ear("deal", x, blink(), 0.45, 0, 0.08, near)
    ear("deal", 0.70, b.servo(0.75, 380, 230), 0.32, 0, 0.12, near), ear("deal", 1.45, b.creak(0.3, 90), 0.16, 0, 0.2)
    for x in (2.55, 2.95):
        ear("deal", x, b.servo(0.12, 420, 500), 0.16, 0, 0.1, near)
    # The thumb
    c = CUE["sky"]
    ear("sky", c["press"][1][0] + 0.05, b.slam(1.3), 1.1, 0, 0.6), ear("sky", c["press"][1][0] + 0.05, s.boom(40, 1.8), 0.7, 0, 0.3), ear("sky", 0.5, b.creak(0.5, 70), 0.45, 0.2, 0.5)
    ear("sky", 0.42, b.servo(0.3, 300, 460), 0.22, -0.2, 0.1)
    # Launch
    ear("launch", 0, b.engine(1.7, 40, 96), 0.80, 0, 0.15), ear("launch", 0.36, b.slam(1.2), 1.0, 0, 0.3), ear("launch", CUE["launch"]["title"][1][0] + 0.17, b.slam(0.9), 0.8, 0, 0.3)
    for x in CUE["launch"]["fail"]:
        ear("launch", x, b.down(0.35, 700, 50), 0.4, -0.3, 0.3)
    ear("whirl", 0, b.engine(2.85, 80, 170), 0.35, 0, 0.1)
    ear("whirl", 0.1, b.servo(0.75, 200, 2200, 0.7), 0.55, 0.1, 0.1)
    for i in range(20):
        x = 0.12 + (i / 16) ** 0.5 * 0.62
        ear("whirl", x, s.ratchet(rng, 1300 + 60 * i, 0.8), 0.22, 0.1, 0.1)
    for x in (0.15, 0.42, 0.7):
        ear("whirl", x, b.zap(0.35), 0.5, 0.4, 0.2)
    ear("whirl", CUE["whirl"]["pop"], b.clank(1500, 1.2), 0.8, 0.2, 0.2)
    for i, d in enumerate(CUE["fall"]["districts"]):
        ear("fall", d[1][0], s.thunk(rng, 100 - 5 * i, 1.3), 0.72, 0.4 * (-1) ** i, 0.3), ear("fall", d[1][0], b.zap(0.2), 0.32, 0.4 * (-1) ** i, 0.2)
    for i in range(6):
        ear("fall", 0.33 * i, b.klaxon(0.28, 392 if i % 2 else 330), 0.30, 0.4 * (-1) ** i, 0.3)
    for x in CUE["beg"]["sparks"]:
        ear("beg", x, b.zap(0.3), 0.5, 0.4, 0.2), ear("beg", x, b.creak(0.3, 160), 0.45, -0.1, 0.2)

    room, small = e.out(s.hall(rng, 1.5, 5600, 0.5), 0.75), near.out(s.hall(rng, 0.35, 4800, 0.7), 0.6)
    off = START["beg"] + CUE["beg"]["off"]
    out = room + small
    out *= (1 - s.ease((T - off) / 0.008))[:, None]
    # Nothing. Then the last sounds, alone
    last = s.Track(LONG)
    x = off + 0.10
    for i, (n, d) in enumerate(((74, 0.0), (69, 0.13), (62, 0.27))):  # the phone says goodbye with the end of the workers' tune
        t = s.clock(1.0)
        bend = np.exp(-np.maximum(0, t - 0.15) * (1.2 if i == 2 else 0.15))
        v = np.sin(2 * np.pi * np.cumsum(s.hz(n) * bend) / s.SR)
        last.add(x + d, (v + 0.3 * np.sin(4 * np.pi * np.cumsum(s.hz(n) * bend) / s.SR)) * np.exp(-t * (3.0 if i == 2 else 7)) * s.ease(t / 0.004) * s.ease((1 - t) / 0.2), 0.34, 0, 0.12)
    c = CUE["end"]
    for who, k in (("gus", 1.0), ("pip", 1.35)):
        for key_ in c[who]["wide"][1:4]:
            last.add(START["end"] + key_[0], tick(2300 * k, 0.6), 0.30, -0.2 if who == "gus" else 0.35, 0.10)
    last.add(START["end"] + 1.12, b.servo(0.12, 700, 900), 0.10, -0.2, 0.1), last.add(START["end"] + 1.38, b.creak(0.08, 300), 0.18, 0, 0.1)
    last.add(START["end"] + c["lamp"][1][0], b.clank(1250, 0.7), 0.55, 0, 0.10), last.add(START["end"] + c["lamp"][1][0], tick(1500, 1.0), 0.6, 0, 0.05)
    last.add(START["end"] + 1.86, b.servo(0.22, 330, 390), 0.12, -0.1, 0.1), last.add(START["end"] + 2.13, b.servo(0.35, 390, 210), 0.14, -0.1, 0.1)
    t = s.clock(2.5)
    last.add(START["end"] + 1.52, np.sin(2 * np.pi * 120 * t) * (1 + 0.3 * np.sin(2 * np.pi * 7.3 * t)) * s.ease(t / 0.05) * s.ease((2.5 - t) / 0.3), 0.008, 0, 0)
    return dict(world=s.shape(out, s.high(34, 2)) + last.out(s.hall(rng, 0.9, 4200, 0.4), 0.7))


def voices():
    """The cast. Everyone here is a machine, so each voice also passes through a small metal chest."""
    gus, small, crowd = s.Track(LONG), s.Track(LONG), s.Track(LONG)
    pip = {"day", "charger"}
    loud = LINE.get("loud", {})
    for at, key, _ in spoken():
        a, _ = sf.read(WORK / f"voice/{key}.wav")
        a = np.pad(a, (0, 4800))
        k = 1.45 if key in pip else 1.0
        chest = sum(g * s.lane(a, "band", (f * k * 0.93, f * k * 1.07), 1) for f, g in ((410, 0.30), (1240, 0.28), (2650, 0.22)))
        d = round(0.0042 / k * s.SR)
        comb = np.concatenate([np.zeros(d), a[:-d]])
        a = s.shape(a + 0.8 * chest + 0.16 * comb, lambda f: s.high(100)(f) * s.bell(230, 1.5, 0.6)(f) * s.bell(3300, 2.5, 0.8)(f))
        a = a / np.sqrt(np.mean(a[np.abs(a) > 0.01 * np.abs(a).max()] ** 2)) * 0.13
        a = 0.42 * np.tanh(a / 0.42)
        room, pan = 0.05, 0.0
        if key == "dying":  # the public address
            a = np.tanh(3 * s.lane(a, "band", (420, 3600))) * 0.36
            room = 0.55
        elif key == "keep":  # called across a hall
            a, room, pan = s.shape(a, s.low(4200)), 0.45, -0.3
        elif key == "beauty":
            room = 0.30
        elif key == "charger":
            room, pan = 0.30, 0.2
        elif key in ("wait", "what"):
            room = 0.20
        (small if key in pip else gus).add(at, a, loud.get(key, 1.0), pan, room)
    ear = lambda shot, x, key, g, pan=0.0, room=0.35: crowd.add(START[shot] + x, sf.read(WORK / f"voice/{key}.wav")[0], g, pan, room)  # noqa: E731
    for x, key, g, pan in ((-0.05, "aah1", 0.20, 0.7), (0.15, "aah2", 0.15, -0.7), (1.28, "tooth", 0.50, 0.6), (0.7, "aah3", 0.12, -0.6)):
        ear("panic", x, key, g, pan)
    for x, key, g, pan in ((0.42, "yay1", 0.35, -0.5), (0.55, "yay2", 0.30, 0.5)):
        ear("seat", x, key, g, pan)
    for x, key, g, pan in ((0.0, "yay2", 0.35, 0.6), (0.18, "yay3", 0.55, -0.4), (0.7, "yay1", 0.40, 0.4), (0.95, "yay2", 0.35, -0.6)):
        ear("joy", x, key, g, pan)
    ear("whirl", 0.05, "aah2", 0.65, 0.1, 0.15), ear("whirl", 0.45, "aah1", 0.55, 0.1, 0.15)
    stop = START["panel"] + CUE["panel"]["lit"][1][0]
    hall = s.hall(rng, 1.4, 4800, 0.5)
    gate = (1 - s.ease((T - stop) / 0.05) * s.ease((START["deal"] - T) / 0.05))[:, None]
    return gus.out(hall, 0.8), small.out(hall, 0.8), crowd.out(hall, 0.8) * gate


def master(parts, dest, target=-14.0):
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
    gus, pip, crowd = voices()
    cast = gus + pip
    speech = s.presence(cast)
    ride = 10 ** (np.interp(T, *zip(*LINE["ride"])) / 20)[:, None]
    parts = {k: s.duck(a, speech, 4.0, 13.0, 6.0) * LEVELS[k] * ride for k, a in raw.items()}
    full = dict(dialogue=cast, crowd=s.duck(crowd, speech, 3, 7, 4), music=sum(parts.values()), effects=s.duck(load("source-world"), speech, 3.0, 9.0, 5.0))
    report = {}
    report["mix"], gain = master(full, OUT / "mix.wav")
    report["music-master"], _ = master(dict(music=sum(a * LEVELS[k] for k, a in raw.items())), OUT / "music-master.wav", -15.0)
    for name, a in [*full.items(), ("dialogue-gus", gus), ("dialogue-pip", pip), *((f"music-{k}", v) for k, v in parts.items())]:
        a = a * gain
        sf.write(OUT / f"stem-{name}.wav", a, s.SR, subtype="PCM_24" if np.abs(a).max() < 1 else "FLOAT")
        report[f"stem-{name}"] = s.measure(OUT / f"stem-{name}.wav")
    (OUT / "levels.json").write_text(json.dumps(report, indent=1), encoding="utf8")
    for name, row in report.items():
        print(f"{name:18}", row)
