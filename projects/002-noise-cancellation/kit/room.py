"""The open room of shots 1 and 5: a headphone standing in air that a passing drone keeps shaking."""

from math import cos, pi, sin

import air
import bpy
import drone
import headset
import numpy as np
import stage
from mathutils import Vector

WAVE, SMALL = 72.0, 15.0  # drawn wavelengths, room and cup, mm. The real ones are metres long
STRAIN = 0.62
LEVEL = -16.0  # one flat slice of the air is drawn, through both cups, so its bands stay readable


def pose(s):
    """Camera between the opening view, s = 0, and the seat of the ear, s = 1. Returns target, offset, width."""
    s = min(1.0, max(0.0, s))
    e = s * s * s * (s * (6 * s - 15) + 10)
    swing = stage.curve([(0, 0), (0.55, 0.62), (1, 1)], s)
    target = Vector((14, 40, -121)).lerp(Vector((0, -1, -13)), stage.curve([(0, 0), (0.5, 0.60), (1, 1)], s))
    a = 0.70 + (0.60 - 0.70) * swing  # round from the head's side
    lift = 0.30 - 0.06 * e
    away = Vector((sin(a) * cos(lift), sin(lift), -cos(a) * cos(lift)))
    width = np.exp(np.log(246) + (np.log(66) - np.log(246)) * e)
    return target, away, float(width)


def arch(points):
    """Distance to the headband."""
    t = np.linspace(0, 1, 60)
    y = 66 + 72 * np.abs(np.sin(pi * t)) ** 0.8
    z = headset.SPAN / 2 + 98 * np.abs(np.cos(pi * t)) ** 0.86 * np.where(t < 0.5, 1, -1)
    d = np.sqrt((points[:, 1:2] - y) ** 2 + (points[:, 2:3] - z) ** 2).min(1)
    return np.maximum(d - 8, np.abs(points[:, 0]) - 15)


def outside(points):
    x, y, z = points.T
    keep = np.ones(len(points), bool)
    for lo, hi in ((-46, 32), (headset.SPAN - 32, headset.SPAN + 46)):
        keep &= ~(((x / 52) ** 2 + (y / 64) ** 2 < 1) & (z > lo) & (z < hi))
    return keep & (arch(points) > 6) & ~((np.abs(x) < 14) & (y > 40) & (y < 84) & (np.abs(z - 2) < 14)) & ~(
        (np.abs(x) < 14) & (y > 40) & (y < 84) & (np.abs(z - headset.SPAN + 2) < 14))


def build(scene, job, start, view):
    stage.finish(scene, exposure=0.25, vignette=0.24, bloom=0.30, threshold=0.9)
    m = headset.materials()
    headset.headphone(m)
    stage.backdrop(scene.world, (-0.55, 0.10, 0.80), inner=(0.050, 0.030, 0.022), mid=(0.013, 0.013, 0.019), outer=(0.0035, 0.0045, 0.0080))
    box = stage.softbox
    box("Overhead", (60, 420, -150), (420, 300), 2.3e6, (0.80, 0.90, 1), (0, 30, -105))
    box("Warm side", (-420, 90, 160), (160, 420), 2.0e6, (1, 0.55, 0.26), (0, 20, -60))
    box("Cool edge", (330, 60, 260), (90, 420), 0.9e6, (0.55, 0.80, 1), (0, 20, -60))
    box("Front", (160, 60, -520), (240, 420), 0.55e6, (0.90, 0.95, 1), (0, 20, -80))
    box("Disc glow", (120, 150, -760), (420, 200), 0.9e6, (0.75, 0.86, 1), (0, 0, -230))
    inner = box("Copy light", (0, 0, -8.5), (30, 30), 1, tuple(air.CYAN), (0, 0, -60))  # the driver tints its own cup
    inner.data.shape = "DISK"

    box("Cup fill", (22, 26, -70), (40, 40), 9000, (0.86, 0.94, 1), (0, 0, -6))
    big = air.Air("Room", ((-330, 330), (LEVEL - 5, LEVEL + 5), (-420, 520)), 3.0, 6.6, 0.62, outside, job["seed"], 1)
    bowl = lambda p: (p[:, 0] / 24.0) ** 2 + (p[:, 1] / 31.0) ** 2 < 1  # noqa: E731
    near = air.Air("Cup air", ((-25, 25), (-32, 32), (-34, -8.4)), 0.8, 3.7, 0.25, bowl, job["seed"] + 1, 2)
    glow = box("Behind the grille", (0, 0, -4.9), (42, 42), 1, tuple(air.CYAN), (0, 0, 0))
    membrane, coil = headset.keys("Membrane"), bpy.data.objects["Cup coil"]
    drum = headset.keys("Microphone diaphragm")
    twins = [o.data.shape_keys.key_blocks[1] for o in bpy.data.objects if o.name.startswith("Membrane.")]
    cam = stage.Camera(scene, lens=58)
    k, small = 2 * pi / WAVE, 2 * pi / SMALL
    for f, t in stage.times(job):
        now = start + t
        w, c = drone.turn(now), float(drone.level(drone.COPY, now)) if now < 12 or now > 25 else 0.0
        phase = k * big.z + w
        p = drone.wave(phase)
        big.pose(f, STRAIN / k * drone.push(phase), 0.10 + 2.6 * np.maximum(p, 0) ** 1.8, air.AMBER)
        # Inside the cup the copy is added. What is left moves the beads.
        phase = small * near.z + w
        p = drone.wave(phase) + c * drone.copy(phase)
        calm = np.array([c] * len(near.z))
        tone = air.AMBER * (1 - calm[:, None]) + air.PEARL * calm[:, None]
        near.pose(f, STRAIN / small * (drone.push(phase) - c * drone.GAIN * drone.push(phase)), 0.08 * (1 - c) + 2.4 * np.maximum(p, 0) ** 1.8 + 0.50 * c, tone)
        drive = -0.75 * c * float(drone.wave(small * -3.0 + w))
        for key in (membrane, *twins):
            stage.key(f, key, "value", -drive)
        stage.key(f, coil, "location", (0, 0, -drive))
        stage.key(f, drum, "value", 0.10 * float(drone.wave(w)))
        stage.key(f, inner.data, "energy", 1 + 2600 * c)
        stage.key(f, glow.data, "energy", 1 + 9000 * c)
        target, away, width = view(t)
        cam.pose(f, target + away * cam.distance(width), target, blur=0.010 * width)
