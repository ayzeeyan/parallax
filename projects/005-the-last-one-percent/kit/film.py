"""Turn a shot folder into a scene. cue.json names the place, its moments and its camera, all in the shot's own seconds.

A camera view is [second, target, framed width, turn, lift, blur, roll], angles in degrees. Moving the edit never changes a scene.
"""

import importlib
import json
from math import cos, exp, radians, sin
from pathlib import Path

import cell  # first, it finds the shared modules
from mathutils import Vector

stage = cell.stage


def shake(t, hits):
    """Camera jolts: (time, size). Each decays in about a third of a second."""
    x = y = 0.0
    for at, size in hits:
        s = t - at
        if s >= 0:
            k = size * exp(-s * 8)
            x += k * sin(47 * s + 1.1) * 0.6
            y += k * cos(61 * s)
    return Vector((x, y, 0))


def build(folder, scene, job):
    cue = json.loads((Path(folder) / "cue.json").read_text(encoding="utf8"))
    m = cell.Materials()
    stage.finish(scene, **{**dict(exposure=0.0, bloom=0.16, threshold=1.2, size=0.42, vignette=0.24, grain=0.007), **cue.get("finish", {})})
    room = importlib.import_module("place_" + cue["place"]).Place(scene, m, cue)
    cam = stage.Camera(scene, lens=cue.get("lens", 50))
    cam.obj.data.clip_start = 0.01
    views = [[*v, 0][:7] for v in cue["camera"]]
    pick = lambda i: [(v[0], v[i]) for v in views]  # noqa: E731
    for f, t in stage.times(job):
        room.pose(f, t)
        jolt = shake(t, cue.get("jolts", ()))
        target, width, turn, lift, blur, roll = (stage.track(pick(i), t) for i in range(1, 7))
        a, e, r = radians(turn), radians(lift), radians(roll)
        target = Vector(target) + jolt
        eye = target + cam.distance(width) * Vector((sin(a) * cos(e), sin(e), cos(a) * cos(e)))
        cam.pose(f, eye, target, up=(sin(r), cos(r), 0), blur=blur)
