"""Shot 5. The picture lands on the screen the right way up, in front of the real place."""

import sys
from math import cos, pi, radians, sin
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "kit"))
import importlib.util

import stage
from mathutils import Matrix, Vector
from stage import dial, key, smooth, times, track

_spec = importlib.util.spec_from_file_location("world_scene", Path(__file__).resolve().parents[1] / "world/scene.py")
world = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(world)
START = 77.3  # the photo spans 86% of the frame, exactly as shot 4 leaves it
SHUTTER = 0.93


def build(scene, job):
    s = world.place(scene, job)
    info, cam = s["info"], stage.Camera(scene)
    photo = Vector((0, -4.4, info["photo"].y - info["center"].y))
    for f, t in times(job):
        key(f, s["turn"], "rotation_euler", (0, 0, 0.42 + 0.11 * t))
        world.sea_drift(f, t + 6, s)
        pull = track([(0.12, 0.0), (0.95, 1.0)], t)
        width = START + (world.FRONT - 4 * smooth((t - 1) / 1) - START) * pull
        at = photo.lerp(Vector((0, -4.4, world.VIEW_Z)), pull)
        cam.pose(f, at + Vector((0, -cam.distance(width), 0)), at, up=(0, 0, 1), blur=0.02 + 0.6 * pull)
        blink = abs(t - SHUTTER - 0.05) < 0.06
        dial(f, info["gain"], 0.0 if blink else 1.0)
