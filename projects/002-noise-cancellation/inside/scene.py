"""Shot 3. The cup comes apart. What the microphone hears runs into the processor and leaves it turned over."""

from math import cos, pi, sin

import sys
from pathlib import Path

HOME = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(HOME / "kit"), str(HOME.parent / "001-your-phone-sees-upside-down/kit")]
import air  # noqa: E402
import bpy  # noqa: E402
import drone  # noqa: E402
import headset  # noqa: E402
import numpy as np  # noqa: E402
import stage  # noqa: E402
from mathutils import Vector  # noqa: E402

START = 11.4
APART = dict(shell=118, vent=92, board=64, magnet=33, coil=0, membrane=0, basket=0, grille=-24, pad=-44)
LEAVE = dict(shell=0.0, pad=0.05, vent=0.12, grille=0.14, board=0.22, magnet=0.32)
AMBER_RUN, CYAN_RUN = (1.15, 2.55), (3.0, 4.75)
VIEW = [  # seconds, target, log width, round, lift
    (0.0, (0, 0, 10), 4.70, 0.60, 0.26), (1.2, (0, 4, 34), 5.24, 0.74, 0.56), (1.65, (0, 3, 40), 5.20, 0.72, 0.58),
    (2.75, (0, 6, 77.5), 3.62, 0.46, 0.62), (3.75, (0, 3, 77.5), 3.50, 0.52, 0.60),
    (4.75, (0, -3, 3), 4.02, 0.98, 0.42), (6.2, (0, -2, 2), 3.80, 1.04, 0.36), (7.2, (0, -2, 2), 3.72, 1.10, 0.33),
]  # fmt: skip


def ribbon(m, apart):
    """Flexible circuit from the board edge to the voice coil. Drawn for the opened position."""
    top, end = Vector((0, -30.4, 11.0 + apart)), Vector((0, -11.0, 5.2))
    a, b = top + Vector((0, -13, -4)), end + Vector((0, -26, 12))
    bez = lambda s: (1 - s) ** 3 * top + 3 * s * (1 - s) ** 2 * a + 3 * s * s * (1 - s) * b + s**3 * end  # noqa: E731
    path = [bez(i / 60) for i in range(61)]
    o = headset.sweep("Flex", path, (1, 0, 0), lambda t: headset.slab(5.2 - 3.0 * t, 0.16, 0.05), m["flex"])
    lines = [[p + Vector((x * (1 - 0.6 * i / 60), 0, 0)) for i, p in enumerate(path)] for x in (-1.6, -0.55, 0.55, 1.6)]
    stage.sp.tubes("Flex copper", lines, 0.13, m["copper"], None, 6)
    return o, path


def build(scene, job):
    stage.finish(scene, exposure=0.25, vignette=0.24, bloom=0.34, threshold=0.9)
    m = headset.materials()
    m["flex"] = stage.sh.surface("Polyimide", (0.36, 0.13, 0.025), 0, 0.30, coat=0.4)
    rig = headset.cup(m, seed=job["seed"])
    flex, run = ribbon(m, APART["board"])
    stage.backdrop(scene.world, (-0.85, -0.10, -0.5), inner=(0.044, 0.034, 0.036), mid=(0.011, 0.013, 0.020), outer=(0.0035, 0.0045, 0.0080))
    box = stage.softbox
    box("Long overhead", (-20, 250, 60), (160, 330), 1.3e6, (0.82, 0.91, 1), (0, 0, 40))
    box("Warm rim", (-250, 20, 20), (90, 330), 5.5e5, (1, 0.56, 0.28), (0, 0, 40))
    box("Cool front", (230, 60, 190), (130, 200), 4.0e5, (0.78, 0.89, 1), (0, 0, 40))
    box("Driver light", (110, 70, 34), (30, 90), 4.0e4, (1, 0.95, 0.88), (0, 0, 0))

    on = 12.4 + 0.42
    cx, cy = headset.CHIP
    amber, a_head, a_gain = stage.beam_material("Noise signal")
    lanes = lambda pts: [[Vector((x + dx, y, z)) for x, y, z in pts] for dx in (-0.55, 0, 0.55)]  # noqa: E731
    stage.tube_fan("Noise signal", lanes([(0, headset.MIC[1] - 3.2, on), (0, 20, on), (cx, cy + 5.8, on)]), amber, air.AMBER, 0.17, parent=rig["board"])
    cyan, c_head, c_gain = stage.beam_material("Copy signal")
    lift = Vector((0, 0, APART["board"]))
    path = [Vector((cx, cy - 5.8 - 24.4 * i / 20, on)) + lift for i in range(21)] + [p + Vector((0, -0.35, 0.35)) for p in run]
    stage.tube_fan("Copy signal", lanes(path), cyan, air.CYAN, 0.17)

    membrane, coil = headset.keys("Membrane"), rig["coil"]
    drum = headset.keys("Microphone diaphragm")
    cam = stage.Camera(scene, lens=58)
    pick = lambda i: [(v[0], v[i]) for v in VIEW]  # noqa: E731
    for f, t in stage.times(job):
        now, w = START + t, drone.turn(START + t)
        for name, start in LEAVE.items():
            lid = stage.smooth((t - 1.35) / 1.0) if name in ("shell", "vent") else 0.0  # the lid slides clear of the board
            stage.key(f, rig[name], "location", (60 * lid, -230 * lid, APART[name] * stage.settle((t - start) / 1.05) + 60 * lid))
        for o in (flex, bpy.data.objects["Flex copper"]):
            stage.key(f, o, "hide_render", t < 1.12)
        for head, gain, (a, b) in ((a_head, a_gain, AMBER_RUN), (c_head, c_gain, CYAN_RUN)):
            s = (t - a) / (b - a)
            stage.dial(f, head, -0.1 + 1.25 * min(1.0, max(0.0, s)))
            stage.dial(f, gain, 0.9 * (0.72 + 0.28 * float(drone.wave(w))) if s > 0 else 0.0)
        c = float(drone.level([(CYAN_RUN[1] - 0.15, 0), (CYAN_RUN[1] + 0.35, 1)], t))
        drive = 1.35 * c * float(drone.wave(w))
        stage.key(f, membrane, "value", drive)
        stage.key(f, coil, "location", (0, 0, drive))
        stage.key(f, drum, "value", 0.5 * float(drone.wave(w)))
        target, width = Vector(stage.track(pick(1), t)), float(np.exp(stage.track(pick(2), t)))
        a, e = stage.track(pick(3), t), stage.track(pick(4), t)
        away = Vector((sin(a) * cos(e), sin(e), cos(a) * cos(e)))
        cam.pose(f, target + away * cam.distance(width), target, blur=0.009 * width + 0.06)
        z = APART["board"] * stage.settle((t - LEAVE["board"]) / 1.05)
        cam.anchor(f, "mic", (*headset.MIC, 17 + z))
        cam.anchor(f, "chip", (cx, cy, 14 + z))
