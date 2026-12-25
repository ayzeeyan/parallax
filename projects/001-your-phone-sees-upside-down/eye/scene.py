"""Shot 6. The same trick inside the viewer. Through a pupil, back to the first frame."""

import sys
from math import cos, pi, radians, sin
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "kit"))
import bpy
import coast
import numpy as np
import stage
from mathutils import Matrix, Vector
from stage import dial, key, smooth, times, track

IRIS = 6.0
BACK = 46.0  # the picture waits this far behind the pupil
SIZE = 3.0  # and is this many times the sensor's size
FULL = 4.2 * SIZE  # framed width that repeats the first frame of the film


def iris_texture(seed, w=3072, h=1600):
    """Polar map: u runs around the iris, v from the pupil (0) to the rim (1)."""
    rng = np.random.default_rng(seed)
    v = ((np.arange(h) + 0.5) / h)[:, None]

    def ring(cx, cy, octaves):
        n = coast.noise(rng, w, h, cx, cy, octaves)
        k = np.linspace(0, 1, w)[None]
        fade = np.clip((k - 0.93) / 0.07, 0, 1)  # close the seam
        return n * (1 - fade) + n[:, ::1][:, [0]] * fade

    fibre = ring(420, 5, 3)
    strand = ring(120, 4, 3)
    slow = ring(9, 3, 4)
    warp = np.clip(v + (slow - 0.5) * 0.16, 0, 1)
    stops = [0.0, 0.10, 0.27, 0.36, 0.62, 0.86, 0.95, 1.0]
    tones = [(0.05, 0.018, 0.006), (0.34, 0.13, 0.028), (0.62, 0.27, 0.060), (0.26, 0.21, 0.085), (0.055, 0.200, 0.205), (0.030, 0.120, 0.150), (0.010, 0.030, 0.042), (0.004, 0.008, 0.012)]
    img = np.stack([np.interp(warp, stops, [c[i] for c in tones]) for i in range(3)], -1)
    line = np.clip((fibre - 0.36) * 2.6, 0, 1) ** 1.5 * np.clip((strand - 0.22) * 2.3, 0.12, 1.2)
    img *= (0.18 + 2.3 * line)[..., None]
    crypt = np.clip((ring(34, 6, 3) - 0.60) * 7, 0, 1) * np.exp(-(((v - 0.36) / 0.17) ** 2))
    img *= (1 - 0.72 * crypt)[..., None]
    folds = 1 + 0.16 * np.sin(warp * 46) * np.clip((v - 0.55) * 4, 0, 1)
    return (img * folds[..., None]).astype(np.float32)[::-1]


def iris(mat, narrow=1.75, wide=2.9, around=420, across=70):
    def ring_points(pupil):
        a = np.linspace(0, 2 * pi, around + 1)
        s = np.linspace(0, 1, across)[:, None]
        r = pupil + (IRIS - pupil) * s
        z = 0.55 * np.sin(np.clip(s, 0, 1) * pi) ** 0.8 * 0.5 - 0.25 * s + 0.05 * np.sin(a * 53) * s * (1 - s) * 2
        return np.stack([r * np.cos(a), r * np.sin(a), z * np.ones_like(a)], -1).reshape(-1, 3)

    n = around + 1
    i = (np.arange(across - 1)[:, None] * n + np.arange(around)).ravel()
    faces = np.stack([i, i + n, i + n + 1, i + 1], -1)
    mesh = bpy.data.meshes.new("Iris")
    mesh.from_pydata(ring_points(narrow).tolist(), [], faces.tolist())
    uv = mesh.uv_layers.new(name="UVMap")
    loops = np.empty(len(mesh.loops), np.int32)
    mesh.loops.foreach_get("vertex_index", loops)
    uv.data.foreach_set("uv", np.stack([(loops % n) / around, (loops // n) / (across - 1)], -1).ravel().astype(np.float32))
    obj = stage.sp.link("Iris", mesh, mat, None, 0)
    obj.shape_key_add(name="Basis")
    k = obj.shape_key_add(name="Wide", from_mix=False)
    k.data.foreach_set("co", ring_points(wide).astype(np.float32).ravel())
    return k


def lids():
    """Soft skin above and below, with lashes. Always out of focus."""
    skin = stage.sh.surface("Skin", (0.085, 0.040, 0.027), 0, 0.5, grain=0.03, scale=5)
    lash = stage.sh.surface("Lash", (0.006, 0.004, 0.003), 0, 0.4)
    zc, radius = -10.6, 13.7
    on = lambda x, y, r=radius: (x, y, zc + np.sqrt(max(r * r - x * x - y * y, 0.01)))  # noqa: E731
    rng = np.random.default_rng(3)
    for name, edge, grow in (("Upper lid", lambda x: 5.0 - 0.036 * x * x, 1), ("Lower lid", lambda x: -5.75 + 0.026 * x * x, -1)):
        xs, verts = np.linspace(-9, 9, 90), []
        for x in xs:
            e = edge(x)
            verts += [on(x, e + grow * 0.25, 12.5), on(x, e + grow * 0.04, 13.0), on(x, e + grow * 0.02, 13.35)]
            verts += [on(x, e + grow * (0.22 + 0.55 * k) + 0, radius + 0.25 * sin(min(k, 6) / 6 * pi)) for k in np.linspace(0, 9, 24)]
        n = 27
        faces = [(i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j) for i in range(len(xs) - 1) for j in range(n - 1)]
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata([tuple(map(float, v)) for v in verts], [], faces)
        stage.sp.link(name, mesh, skin, None, 0)
        hairs = []
        for x in np.linspace(-7.5, 7.5, 52 if grow > 0 else 24):
            x = x + rng.uniform(-0.16, 0.16)
            long, base = rng.uniform(2.6, 3.8) * (1 if grow > 0 else 0.5), Vector(on(x, edge(x) + grow * 0.05, 13.5))
            lean = x * 0.11 + rng.uniform(-0.22, 0.22)
            hairs.append([base + Vector((lean * long * s, grow * long * (1.1 * s * s - 0.35 * s), long * (0.95 * s - 0.3 * s * s))) for s in np.linspace(0, 1, 9)])
        stage.sp.tubes(name + " lashes", hairs, 0.032, lash, None, 6)


def build(scene, job):
    stage.finish(scene, vignette=0.18, bloom=0.22)
    images, sharp = stage.photo(scene, radii=(0,))
    h, w, _ = sharp.shape
    y, x = np.mgrid[0:h, 0:w]
    d = np.hypot((x / w - 0.5) * 0.75, y / h - 0.5) / 0.5
    # The first picture sets the resolution of the shared stack, so the fine iris leads.
    images.insert(0, stage.to_image("Iris colour", iris_texture(job["seed"] + 4)))
    images.append(stage.to_image("Seen", sharp * (np.clip((0.73 - d) / 0.36, 0, 1) ** 1.4)[..., None]))
    far, layer, seen = stage.picture_material("Retina picture", images, base=(0, 0, 0), rough=1, film=0, metal=0)
    stage.quad("Retina picture", 5.7 * SIZE, 7.6 * SIZE, far, flip=True).location.z = -BACK
    glow, pick, shine = stage.picture_material("Iris", images, base=(0.03, 0.02, 0.012), rough=0.45, film=0, metal=0)
    pick.default_value = 0
    wide = iris(glow)
    white = stage.sh.surface("Sclera", (0.42, 0.36, 0.34), 0, 0.30, coat=0.6)
    zc = -np.sqrt(12.2**2 - IRIS**2)
    globe = [(12.2 * sin(a), zc + 12.2 * cos(a)) for a in np.linspace(np.arcsin((IRIS - 0.12) / 12.2), 1.35, 40)]
    stage.sp.lathe("Sclera", globe, white, None, 160, closed=False)
    lids()
    clear = stage.sh.glass("Cornea", 1.376)
    r0, z0 = 7.9, -np.sqrt(7.9**2 - 6.15**2)
    dome = lambda r: [(r * sin(a), z0 + r * cos(a)) for a in np.linspace(0, np.arcsin(6.15 / 7.9), 50)]  # noqa: E731
    cornea = stage.sp.lathe("Cornea", dome(r0) + dome(r0 - 0.5)[::-1], clear, None, 192, closed=False)
    cornea.visible_shadow = False
    # The phone in the viewer's hand, seen only as its reflection in the wet surface.
    glare, which, bright = stage.picture_material("Phone in hand", images, base=(0, 0, 0), rough=1, film=0, metal=0)
    which.default_value = 1
    held = stage.quad("Phone in hand", 66, 88, glare)  # turned about y, so its picture mirrors as reflections do
    held.location = (-34, 30, 120)
    held.rotation_euler = (radians(12), radians(180 - 15), 0)

    stage.backdrop(scene.world, (0, 0.2, 1), inner=(0.020, 0.018, 0.024), mid=(0.008, 0.008, 0.012), outer=(0.002, 0.002, 0.003))
    stage.softbox("Window", (70, 60, 60), (30, 60), 60000, (0.70, 0.84, 1), (0, 0, 0))
    stage.softbox("Warm lamp", (-70, -40, 40), (30, 40), 26000, (1, 0.60, 0.36), (0, 0, 0))
    cam = stage.Camera(scene)
    near, far_z = cam.distance(8.3), -BACK + cam.distance(FULL)
    for f, t in times(job):
        # A slow approach, a fall through the pupil, and a landing on the first frame.
        z = track([(0, near), (1.7, near * 0.86), (2.55, 1.0), (3.5, far_z + 9), (5.6, far_z), (5.8, far_z)], t)
        key(f, wide, "value", 1 - 0.92 * smooth((t - 0.25) / 0.6) + 0.55 * smooth((t - 1.5) / 0.8))
        dial(f, shine, 1.25)
        dial(f, bright, 26 * (1 - smooth((t - 1.55) / 0.68)))
        dial(f, layer, 2 - smooth((t - 3.5) / 1.9))
        dial(f, seen, smooth((t - 2.0) / 1.0))
        key(f, cornea, "hide_render", z < 7)
        rack = smooth((t - 1.75) / 0.85)  # focus travels from the iris to the picture during the fall
        cam.pose(f, (0, 0, z), (0, 0, z - 10), blur=track([(0, 0.55), (1.7, 0.45), (2.4, 0.06), (3.4, 0.02)], t),
                 focus=1 / (rack / (z + BACK) + (1 - rack) / max(z - 0.1, 0.5)))  # fmt: skip
