"""Cameras. A shot is a start in the film and views as (seconds, target, framed width, turn, lift, blur) in degrees."""

from math import cos, radians, sin

import machine
import stage
import story
from mathutils import Vector

LENS = 62
SHOTS = {
    "open": (0.0, [(0.0, (0, 33.2, 0), 29.0, -7, 3, 0.10), (0.35, (0, 33.2, 0), 29.2, -6.8, 3, 0.10), (2.4, (0, 31.2, 0), 42.0, -15, 8, 0.16)]),
    "profile": (2.4, [(0.0, (-9.2, 19.6, 0), 14.6, 17, 7, 0.16), (2.4, (-9.4, 19.4, 0), 12.6, 8, 5, 0.16)]),
    "chats": (4.8, [(0.0, (0.1, 19.6, 0), 10.6, -20, -4, 0.15), (2.4, (0, 19.5, 0), 12.4, -9, 3, 0.15)]),
    "song": (7.2, [(0.0, (9.7, 19.7, 0), 11.4, -16, -2, 0.13), (3.2, (9.6, 19.7, 0), 13.4, -3, 5, 0.13)]),
    "almost": (10.4, [(0.0, (0.4, 33.0, 0), 28.0, 14, 5, 0.14), (2.4, (-0.4, 33.6, 0), 20.6, 4, 1, 0.14)]),
    "hey": (12.8, [(0.0, (0, 6.7, 4.5), 19.4, -7, 11, 0.16), (2.4, (0, 6.7, 4.5), 19.4, -7, 11, 0.16)]),
    "fine": (15.2, [(0.0, (0, 17.7, 0), 33.6, 0, 4, 0.12), (3.2, (0, 17.9, 0), 31.8, 0, 4, 0.12)]),
    "fall-count": (18.4, [(0.0, (-1.0, 30.6, 0), 23.0, -13, 2, 0.12), (0.8, (0.4, 31.4, 0), 27.0, -18, 4, 0.12)]),
    "fall-eye": (19.2, [(0.0, (-9.7, 18.9, 0), 10.6, 6, 2, 0.12), (0.6, (-9.7, 18.9, 0), 8.8, 2, 1, 0.12)]),
    "fall-song": (19.8, [(0.0, (9.7, 19.0, 0), 11.6, -14, 3, 0.12), (0.6, (9.5, 19.1, 0), 9.6, -8, 2, 0.12)]),
    "zero": (20.4, [(0.0, (0, 20.0, 0), 34.0, 9, 5, 0.20), (0.8, (0, 21.8, 0), 42.0, 7, 10, 0.20), (2.4, (0, 21.0, 0), 39.0, 5, 10, 0.18), (3.4, (0, 18.9, 0), 35.0, 2, 9, 0.15), (5.4, (0, 17.6, 0), 32.8, 0, 8, 0.13), (7.6, (0, 17.1, 0), 31.6, 0, 8, 0.13)]),
}  # fmt: skip


def shake(t):
    """The camera feels the machine through the floor."""
    k = stage.smooth((t - story.FALL) / 0.3) * (1 - stage.smooth((t - story.ZERO + 0.3) / 0.6)) if t > story.FALL else 0
    return Vector((0.16 * k * sin(43 * t), 0.20 * k * sin(57 * t + 2), 0))


def build(name, scene, job):
    start, views = SHOTS[name]
    story.ENDING = job["variant"]
    rig = machine.Machine(scene)
    cam = stage.Camera(scene, lens=LENS)
    pick = lambda i: [(v[0], v[i]) for v in views]  # noqa: E731
    for f, t in stage.times(job):
        rig.pose(f, start + t)
        target, width, turn, lift, blur = (stage.track(pick(i), t) for i in range(1, 6))
        target = Vector(target) + shake(start + t)
        a, e = radians(turn), radians(lift)
        eye = target + cam.distance(width) * Vector((sin(a) * cos(e), sin(e), cos(a) * cos(e)))
        cam.pose(f, eye, target, blur=blur)
