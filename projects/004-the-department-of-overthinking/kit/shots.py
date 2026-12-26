"""Turn a shot folder into a scene. cue.json names the set, its moments and its camera, all in the shot's own seconds.

A camera view is [second, target, framed width, turn, lift, blur, roll], angles in degrees. Moving the edit never changes a scene.
"""

import importlib
import json
from math import cos, radians, sin
from pathlib import Path

import world  # first, it finds the shared modules
import stage
from mathutils import Vector


def build(folder, scene, job):
    cue = json.loads((Path(folder) / "cue.json").read_text(encoding="utf8"))
    m = world.Materials()
    stage.finish(scene, **{**dict(exposure=0.0, bloom=0.12, threshold=1.3, size=0.4, vignette=0.26, grain=0.008), **cue.get("finish", {})})
    room = importlib.import_module("set_" + cue["set"]).Set(scene, m, cue)
    cam = stage.Camera(scene, lens=cue.get("lens", 50))
    cam.obj.data.clip_start = 0.01
    views = [[*v, 0][:7] for v in cue.get("camera", [])]
    pick = lambda i: [(v[0], v[i]) for v in views]  # noqa: E731
    for f, t in stage.times(job):
        room.pose(f, t)
        jolt = Vector(room.shake(t)) if hasattr(room, "shake") else Vector()
        if not views:  # the set flies its own camera
            eye, target, up, blur, focus = room.camera(t, cam)
            cam.pose(f, Vector(eye) + jolt, Vector(target) + jolt, up=up, blur=blur, focus=focus)
            continue
        target, width, turn, lift, blur, roll = (stage.track(pick(i), t) for i in range(1, 7))
        a, e, r = radians(turn), radians(lift), radians(roll)
        target = Vector(target) + jolt
        eye = target + cam.distance(width) * Vector((sin(a) * cos(e), sin(e), cos(a) * cos(e)))
        cam.pose(f, eye, target, up=(sin(r), cos(r), 0), blur=blur)
