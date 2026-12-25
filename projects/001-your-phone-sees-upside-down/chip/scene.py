"""Shot 1. An upside-down picture fills the frame, turns out to be a chip, and a phone closes over it."""

import sys
from math import cos, pi, radians, sin
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "kit"))
import bpy
import stage
from mathutils import Matrix, Vector
from stage import dial, key, smooth, times, track

# Seconds within the shot. Every part lands on its own click, see script.json for the sound cues.
LAND = dict(sensor=3.95, filter=4.02, L6=4.14, L5=4.26, L4=4.38, L3=4.50, L2=4.62, L1=4.74, barrel=5.00, bezel=5.34)
WIDTH = [(0, 4.2), (0.75, 4.4), (2.3, 14.5), (3.3, 17.5), (4.4, 28), (5.3, 32), (6.0, 80)]
ELEVATION = [(0, 90), (0.75, 88.5), (2.35, 58), (3.4, 52), (4.4, 47), (5.3, 56), (6.0, 74)]
AZIMUTH = [(0, -90), (0.75, -90), (2.4, -112), (4.1, -104), (5.3, -84), (6.0, -90)]
TARGET = [(0, (0, 0, 0.57)), (0.75, (0, 0, 0.57)), (2.4, (0, -0.3, 0.6)), (3.3, (0, -0.4, 1.0)), (4.3, (0, 0, 5.5)), (5.3, (0.6, -1.5, 1.5)), (6.0, (17, -40, 0))]
BLUR = [(0, 0.02), (1.0, 0.10), (2.4, 0.28), (4.0, 0.42), (5.3, 0.34), (6.0, 0.3)]
HIGH = dict(sensor=6.95, filter=74, L6=80, L5=85, L4=90, L3=95, L2=100, L1=105, barrel=122, bezel=140)


def height(name, t):
    """A fall that decelerates into its seat with a very small overshoot."""
    fall = 0.62 if name == "sensor" else 0.95
    s = min(1, max(0, (t - LAND[name] + fall) / fall))
    ease = 1 - (1 - s) ** 2.6
    settle = 0.10 * sin(min(1, max(0, (t - LAND[name]) / 0.22)) * pi) if name != "sensor" else 0
    return HIGH[name] * (1 - ease) + settle


def build(scene, job):
    stage.finish(scene, vignette=0.18)
    images, _ = stage.photo(scene)
    m = stage.module_materials()
    active, focus, gain = stage.picture_material("Image sensor", images)
    rig = stage.module(m, active)
    stage.phone(m, images[:1])
    stage.backdrop(scene.world, (-0.3, 0.8, -0.35))
    bank = stage.softbox("Overhead bank", (-16, 30, 62), (50, 14), 9000, (0.86, 0.93, 1), (0, 0, 4))
    left = stage.softbox("Left edge", (-46, 4, 24), (8, 62), 30000, (0.66, 0.84, 1), (0, 0, 8), refracted=True)
    stage.softbox("Right warm edge", (42, 22, 20), (6, 58), 34000, (1, 0.62, 0.34), (0, 0, 8), refracted=True)
    kick = stage.softbox("Front kicker", (26, -52, 42), (12, 28), 3600, (1, 0.90, 0.80), (0, 0, 6))
    cam = stage.Camera(scene)
    for f, t in times(job):
        for name, part in rig.items():
            key(f, part, "location", (0, 0, height(name, t)))
        e, a = radians(track(ELEVATION, t)), radians(track(AZIMUTH, t))
        at = Vector(track(TARGET, t))
        away = Vector((cos(a) * cos(e), sin(a) * cos(e), sin(e)))
        cam.pose(f, at + away * cam.distance(track(WIDTH, t)), at, blur=track(BLUR, t))
        dial(f, focus, 0)
        dial(f, gain, track([(0, 1.0), (2.8, 1.0), (4.0, 1.5), (4.8, 0.6)], t))
        up = smooth((t - 0.6) / 1.4)  # lights swell as the scale is revealed
        key(f, bank.data, "energy", 9000 * up), key(f, left.data, "energy", 30000 * (0.02 + 0.98 * up))
        key(f, kick.data, "energy", 3600 * up * (1 - smooth((t - 5.0) / 0.5)))
