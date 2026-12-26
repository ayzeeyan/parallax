"""Shot 2. A slice of air, squeezing and stretching, rolls up to a pinhole in the shell. Behind it is a microphone."""

from math import cos, pi, sin

import sys
from pathlib import Path

HOME = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(HOME / "kit"), str(HOME.parent / "001-your-phone-sees-upside-down/kit")]
import air  # noqa: E402
import drone  # noqa: E402
import headset  # noqa: E402
import numpy as np  # noqa: E402
import stage  # noqa: E402
from mathutils import Vector  # noqa: E402

START, WAVE, STRAIN = 4.8, 34.0, 0.66
PORT = Vector((*headset.MIC, 19.5))
TARGET = [(0, (0, 27, 128)), (1.6, (0, 27, 118)), (2.9, (0, 27, 78)), (4.6, tuple(PORT)), (6.6, tuple(PORT))]
WIDTH = [(0, 4.35), (1.6, 4.38), (3.1, 4.55), (4.9, 2.95), (6.0, 2.42), (6.6, 2.0)]  # natural log of the framed width, mm
ROUND = [(0, 1.22), (1.6, 1.12), (3.1, 0.92), (4.9, 0.55), (6.6, 0.30)]
LIFT = [(0, 0.40), (1.6, 0.44), (3.1, 0.34), (4.9, 0.30), (6.6, 0.22)]


def build(scene, job):
    stage.finish(scene, exposure=0.25, vignette=0.24, bloom=0.30, threshold=0.9)
    m = headset.materials()
    headset.headphone(m, board=False)
    stage.backdrop(scene.world, (-0.75, -0.15, -0.6), inner=(0.030, 0.024, 0.026), mid=(0.011, 0.012, 0.018), outer=(0.0035, 0.0045, 0.0080))
    box = stage.softbox
    box("Long overhead", (-40, 260, 120), (300, 120), 6.0e5, (0.82, 0.91, 1), (0, 20, 20))
    box("Warm rim", (-260, 60, 90), (90, 260), 5.0e5, (1, 0.55, 0.26), (0, 20, 10))
    box("Cool face light", (150, 60, 260), (120, 220), 1.3e5, (0.78, 0.89, 1), (0, 20, 20))
    pin = box("Port light", (26, 62, 74), (22, 22), 9000, (1, 0.93, 0.84), tuple(PORT))
    slab = air.Air("Air", ((-150, 150), (22, 36), (27, 330)), 1.6, 3.6, 0.28, lambda p: np.ones(len(p), bool), job["seed"], 2)
    drum = headset.keys("Microphone diaphragm")
    cam = stage.Camera(scene, lens=58)
    k = 2 * pi / WAVE
    for f, t in stage.times(job):
        w = drone.turn(START + t)
        phase = k * slab.z + w
        p = drone.wave(phase)
        slab.pose(f, STRAIN / k * drone.push(phase), 0.09 + 2.6 * np.maximum(p, 0) ** 1.8, air.AMBER)
        heard = float(drone.wave(k * 17 + w))
        stage.key(f, drum, "value", -0.55 * heard)
        stage.key(f, pin.data, "energy", 9000 * (0.55 + 0.45 * stage.smooth((t - 2.6) / 1.6)))
        target, width = Vector(stage.track(TARGET, t)), float(np.exp(stage.track(WIDTH, t)))
        a, e = stage.track(ROUND, t), stage.track(LIFT, t)
        away = Vector((sin(a) * cos(e), sin(e), cos(a) * cos(e)))
        cam.pose(f, target + away * cam.distance(width), target, blur=0.012 * width + 0.05)
