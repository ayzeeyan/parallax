"""Shots 2 and 5. The phone in front of the real lighthouse. Millimetres, z up, seen from -y."""

import sys
from math import cos, pi, radians, sin
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "kit"))
import bpy
import coast
import stage
from mathutils import Matrix, Vector
from stage import dial, key, smooth, times, track

SCALE, AWAY = 40, 66  # one coast metre is 40 mm here, so real and modelled depths share one range
FRONT = 120.0  # framed width at the phone, mm
VIEW_Z = 39.0


def place(scene, job):
    stage.finish(scene, exposure=0.30, vignette=0.16)
    images, _ = stage.photo(scene, radii=(0,))
    images.append(stage.to_image("Sky", coast.paint_sky(job["seed"])))
    m = stage.module_materials()
    active, _, live = stage.picture_material("Image sensor", images)
    live.default_value = 0.25
    before = set(bpy.data.objects)
    stage.module(m, active)
    loose = [o for o in bpy.data.objects if o not in before and o.parent is None]
    body, info = stage.phone(m, images)
    # Module space (x, y up, z out of the back) to this scene: the screen faces the viewer.
    spin = stage.empty("Phone spin")
    turn = stage.empty("Phone axes", spin)
    axes = Matrix(((-1, 0, 0), (0, 0, 1), (0, 1, 0))).to_4x4()
    turn.matrix_local = axes @ Matrix.Translation(-info["center"])
    for o in loose + body:
        o.parent = turn

    parts = coast.build(job["seed"], stack=images)
    root = parts["root"]
    root.scale = (SCALE,) * 3
    root.location = (-150, AWAY * SCALE, VIEW_Z - 7.6 * SCALE)
    coast.world_light(scene.world)
    for name, pos, size, power, color, target in (
        ("Afterglow", (-70, 60, 34), (60, 46), 95000, (1, 0.50, 0.24), (0, 0, 14)),
        ("Cool sky", (40, -40, 60), (80, 50), 50000, (0.52, 0.72, 1.0), (0, 0, 12)),
    ):
        lamp = stage.softbox(name, pos, size, power * SCALE**2, color, target)
        lamp.parent = root
    stage.softbox("Rail left", (-190, 10, 60), (30, 260), 150000, (1, 0.60, 0.36), (0, 0, 20))
    stage.softbox("Rail right", (200, -60, 90), (34, 260), 170000, (0.56, 0.76, 1), (0, 0, 20))
    stage.softbox("Front glow", (60, -330, 260), (240, 90), 900000, (0.80, 0.88, 1), (0, 0, 30))
    return dict(parts, spin=spin, info=info, live=live)


def sea_drift(f, t, parts):
    key(f, parts["sea"], "location", (0.55 * t, -0.35 * t, 0))


def build(scene, job):
    """Shot 2: it is upright out there, and on the screen. The phone turns to show its lens."""
    s = place(scene, job)
    cam = stage.Camera(scene)
    lens = Vector((-22.9, -6.1, 61.7))  # the main camera once the back faces the viewer
    for f, t in times(job):
        # Half a turn to the screen, a rest, then half a turn back to the lens.
        angle = 180 - 180 * stage.track([(-0.45, 0.0), (0.0, 0.10), (1.05, 1.0), (3.35, 1.0), (4.45, 2.0)], t)
        key(f, s["spin"], "rotation_euler", (radians(1.2 * sin(t * 1.1)), 0, radians(angle)))
        key(f, s["spin"], "location", (0, 0, 1.1 * sin(t * 1.5)))
        key(f, s["turn"], "rotation_euler", (0, 0, 0.42 + 0.11 * t))
        sea_drift(f, t, s)
        width = track([(0, 138), (1.2, FRONT), (3.3, 112), (4.3, 96), (5.05, 24), (5.7, 1.5)], t)
        push = track([(3.3, 0.0), (4.6, 0.85), (5.1, 1.0)], t)
        at = Vector((0, -5, VIEW_Z)).lerp(lens + Vector((0, 0, 1.1 * sin(t * 1.5))), push)
        side = track([(0, 10), (1.6, 0), (3.4, -6), (5.0, 0)], t)
        cam.pose(f, at + Vector((side, -cam.distance(width), 0)), at, up=(0, 0, 1), blur=track([(0, 0.62), (4.2, 0.62), (5.1, 0.25), (5.7, 0.05)], t))
