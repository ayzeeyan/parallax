"""Shot 4. The picture becomes measured light, then every row trades places and it stands upright."""

import sys
from math import cos, pi, radians, sin
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "kit"))
import bpy
import numpy as np
import stage
from mathutils import Matrix, Vector
from stage import dial, key, smooth, times, track

COLS, ROWS = 90, 120
W, H = 57.0, 76.0  # ten times life size
CELL = W / COLS
FACE = W / 0.86  # framed width when the picture is square to the viewer
SPLIT = 0.95  # the sharp picture becomes cells
TURN, TURNED = 4.35, 6.05


def columns(sharp, face, wall):
    """One object per sensor row. Each column holds one colour and is as tall as it is bright."""
    h, w, _ = sharp.shape
    small = sharp[: h // ROWS * ROWS, : w // COLS * COLS].reshape(ROWS, h // ROWS, COLS, w // COLS, 3).mean((1, 3))
    light = np.clip(small @ np.array([0.2126, 0.7152, 0.0722]), 0, 6)
    tall = 0.6 + 6.2 * (light / 1.2) ** 0.62
    rows = []
    for r in range(ROWS):  # r counts down from the top of the upright photograph
        verts, faces, slots, uvs = [], [], [], []
        for c in range(COLS):
            x, half, top = (c + 0.5) * CELL - W / 2, CELL * 0.455, float(min(tall[r, c], 11))
            n, b = len(verts), CELL * 0.07
            verts += [(x + sx * half, sy * half, z) for z in (0, top - b) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            verts += [(x + sx * (half - b), sy * (half - b), top) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            made = [(n + 8, n + 9, n + 10, n + 11)]
            for lo, hi in ((0, 4), (4, 8)):
                made += [(n + lo + k, n + lo + (k + 1) % 4, n + hi + (k + 1) % 4, n + hi + k) for k in range(4)]
            faces += made
            slots += [0] + [1] * 4 + [0] * 4
            uvs += [((c + 0.5) / COLS, 1 - (r + 0.5) / ROWS)] * (4 * len(made))
        mesh = bpy.data.meshes.new("Row")
        mesh.from_pydata(verts, [], faces)
        uv = mesh.uv_layers.new(name="UVMap")
        uv.data.foreach_set("uv", [v for p in uvs for v in p])
        obj = stage.sp.link("Row", mesh, [face, wall], None, 0)
        mesh.polygons.foreach_set("material_index", slots)
        mesh.shade_flat()
        rows.append(obj)
    return rows


def build(scene, job):
    stage.finish(scene, vignette=0.18, bloom=0.26)
    images, sharp = stage.photo(scene, radii=(0,))
    flat, _, _ = stage.picture_material("Image sensor", images)
    face, _, _ = stage.picture_material("Cell face", images, base=(0.02, 0.022, 0.026), rough=0.22, film=0, metal=0)
    wall, _, side = stage.picture_material("Cell wall", images, base=(0.018, 0.02, 0.026), rough=0.30, film=0, metal=0.2)
    plane = stage.quad("Sharp picture", W, H, flat, flip=True, z=0)
    rows = columns(sharp, face, wall)
    stage.backdrop(scene.world, (0.1, 0.9, -0.5), inner=(0.040, 0.036, 0.060))
    stage.softbox("High bank", (-60, 130, 110), (150, 40), 240000, (0.60, 0.78, 1), (0, 0, 0))
    stage.softbox("Warm side", (130, -20, 60), (30, 150), 150000, (1, 0.62, 0.36), (0, 0, 0))
    cam = stage.Camera(scene)
    # In the inverted picture the lamp is near the bottom, so the low pass starts beside it.
    target = [(0, (0, 0, 0)), (0.9, (0, 0, 0)), (2.6, (-5.5, -16, 2)), (4.1, (-3, 2, 2)), (5.5, (0, 0, 0))]
    width = [(0, FACE), (0.9, FACE * 0.97), (2.6, 23), (4.1, 34), (5.6, FACE * 1.04), (6.1, FACE)]
    lift = [(0, 90), (0.9, 90), (2.6, 33), (4.1, 38), (5.5, 90)]  # degrees above the picture plane
    sweep = [(0, -90), (0.9, -90), (2.6, -112), (4.1, -72), (5.5, -90)]
    for f, t in times(job):
        cells = t >= SPLIT
        key(f, plane, "hide_render", cells)
        rise = 0.03 + 0.97 * smooth((t - 1.05) / 1.35) * (1 - smooth((t - 4.75) / 1.25))
        dial(f, side, 0.42)
        for r, obj in enumerate(rows):
            y = -(H / 2 - (r + 0.5) * H / ROWS)  # inverted on the sensor
            late = 0.40 * abs(2 * (r + 0.5) / ROWS - 1)
            a = pi * smooth((t - TURN - late) / (TURNED - TURN - 0.40))
            lift_off = 1.0 * sin(a)
            key(f, obj, "location", (0, y * cos(a), y * sin(a) * 0.62 + lift_off - 7.0 * rise * 0))
            key(f, obj, "scale", (1, 1, rise))
            key(f, obj, "hide_render", not cells)
        e, a = radians(track(lift, t)), radians(track(sweep, t))
        at = Vector(track(target, t))
        away = Vector((cos(a) * cos(e), sin(a) * cos(e), sin(e)))
        cam.pose(f, at + away * cam.distance(track(width, t)), at, blur=track([(0, 0.02), (0.9, 0.05), (2.6, 0.55), (4.1, 0.5), (5.5, 0.05)], t))
