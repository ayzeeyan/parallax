"""Battery City: materials, lettering and parts. Units: a grown worker is about 17 tall. x right, y up, z to the viewer.

Buildings are chips, cylinders are capacitors, streets are copper traces. Helpers come from Production 004's kit.
"""

import importlib.util
import sys
from math import cos, pi, radians, sin
from pathlib import Path

HOME = Path(__file__).resolve().parents[1]
DEPARTMENT = HOME.parent / "004-the-department-of-overthinking/kit"
_spec = importlib.util.spec_from_file_location("department", DEPARTMENT / "world.py")
d = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(d)
sys.path.insert(0, str(HOME / "kit"))
import bmesh  # noqa: E402
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

stage, sh, sp, note, key, dial = d.stage, d.sh, d.sp, d.note, d.key, d.dial
glow, group, boxes, slab, rim, turned, ball, words, lamp, power, shown, move = (
    d.glow, d.group, d.boxes, d.slab, d.rim, d.turned, d.ball, d.words, d.lamp, d.power, d.shown, d.move)  # fmt: skip
RED, WARM, COOL, AMBER = (1.0, 0.045, 0.02), (1.0, 0.62, 0.30), (0.70, 0.86, 1.0), (1.0, 0.46, 0.08)


class Materials(dict):
    """Built on first use, so a set exports only what it shows."""

    def __missing__(self, name):
        self[name] = mat = getattr(self, "_" + name)()
        return mat

    _cream = lambda s: sh.surface("Cream enamel", (0.80, 0.66, 0.44), 0, 0.30, grain=0.003, scale=0.9, coat=0.35)
    _teal = lambda s: sh.surface("Teal enamel", (0.030, 0.155, 0.170), 0, 0.34, grain=0.003, scale=0.9, coat=0.3)
    _navy = lambda s: sh.surface("Midnight paint", (0.016, 0.030, 0.062), 0, 0.44, grain=0.003, scale=0.7, coat=0.1)
    _board = lambda s: sh.surface("Circuit board", (0.010, 0.040, 0.048), 0, 0.38, coat=0.25)
    _wall = lambda s: sh.surface("Hull plate", (0.045, 0.085, 0.105), 0.2, 0.46, grain=0.004, scale=0.5)
    _steel = lambda s: sh.surface("Brushed steel", (0.52, 0.55, 0.58), 1, 0.32, grain=0.002, scale=3)
    _iron = lambda s: sh.surface("Dark iron", (0.10, 0.12, 0.14), 0.8, 0.42, grain=0.003, scale=1.4)
    _copper = lambda s: sh.surface("Warm copper", (0.90, 0.42, 0.20), 1, 0.24)
    _satin = lambda s: sh.surface("Satin copper", (0.78, 0.36, 0.17), 1, 0.38)
    _rubber = lambda s: sh.surface("Rubber", (0.018, 0.019, 0.022), 0, 0.55)
    _hat = lambda s: sh.surface("Safety yellow", (0.92, 0.50, 0.015), 0, 0.26, coat=0.5)
    _white = lambda s: sh.surface("Ceramic", (0.78, 0.79, 0.78), 0, 0.24, coat=0.4)
    _orange = lambda s: sh.surface("Signal orange", (0.80, 0.16, 0.020), 0, 0.30, coat=0.4)
    _red = lambda s: sh.surface("Emergency red", (0.50, 0.018, 0.016), 0, 0.25, coat=0.5)
    _ink = lambda s: note(sh.surface("Ink", (0.010, 0.012, 0.016), 0, 0.45), specular=0.2)
    _black = lambda s: sh.surface("Black glass", (0.004, 0.005, 0.007), 0, 0.08, coat=0.5)
    _chip = lambda s: sh.surface("Chip epoxy", (0.020, 0.023, 0.030), 0, 0.50, grain=0.003, scale=1.2)
    _paper = lambda s: sh.surface("Notice", (0.80, 0.78, 0.70), 0, 0.6)
    _mouth = lambda s: note(sh.surface("Mouth", (0.006, 0.004, 0.005), 0, 0.6), specular=0.1)
    _skin = lambda s: sh.surface("Thumb", (0.62, 0.30, 0.20), 0, 0.42, coat=0.2)
    _brass = lambda s: s["copper"]  # parts borrowed from the Department ask for brass


def sky(scene, inner=(0.020, 0.040, 0.070), mid=(0.007, 0.013, 0.026), outer=(0.0022, 0.0040, 0.0085), way=(0, 0.1, -1)):
    stage.backdrop(scene.world, way, inner=inner, mid=mid, outer=outer)


def cylinder(name, a, b, r, mat, parent=None, sides=16):
    return sp.tubes(name, [[Vector(a), Vector(b)]], r, mat, parent, sides)


def pipes(name, paths, r, mat, parent=None, sides=12):
    return sp.tubes(name, [[Vector(p) for p in path] for path in paths], r, mat, parent, sides)


def capsule(name, a, b, r, mat, parent=None, sides=18):
    """Rounded rod from a to b."""
    a, b = Vector(a), Vector(b)
    n = (b - a).length
    arc = [(r * sin(pi / 2 * k / 5), -r * cos(pi / 2 * k / 5)) for k in range(6)]
    prof = [(0 if k == 0 else x, y) for k, (x, y) in enumerate(arc)] + [(x if k else 0, n - y) for k, (x, y) in reversed(list(enumerate(arc)))]
    o = sp.lathe(name, prof, mat, parent, sides, closed=False, angle=0)
    q = Vector((0, 0, 1)).rotation_difference((b - a).normalized())
    o.data.transform(Matrix.Translation(a) @ q.to_matrix().to_4x4())
    return o


def battery(m, parent, w=20.0, h=11.0, text="1%", size=11.5, color=(1.0, 0.018, 0.010), name="Sign", bar=True):
    """The battery icon as a building-sized neon sign. Returns (level socket, group)."""
    g = group(name, parent)
    lit, level = glow(name + " neon", color, 2.0)
    slab("Back plate", w + 2.6, h + 2.6, 2.6, -1.5, -0.5, m["navy"], g, bevel=0.3)
    rim("Back lip", w + 2.0, h + 2.0, 2.3, 0.5, -1.6, 0.1, m["iron"], g, bevel=0.2)
    rim("Outline", w - 0.9, h - 0.9, 1.7, 0.55, -0.4, 0.35, lit, g, bevel=0.2)
    slab("Nub back", 2.6, h * 0.46, 0.9, -1.5, -0.4, m["navy"], g, (w / 2 + 2.2, 0), bevel=0.3)
    slab("Nub", 1.3, h * 0.34, 0.5, -0.4, 0.35, lit, g, (w / 2 + 2.0, 0), bevel=0.2)
    if bar:
        slab("Last bar", 1.1, h - 3.6, 0.4, -0.4, 0.3, lit, g, (-w / 2 + 1.75, 0), bevel=0.15)
    words(text, size, lit, g, (1.0, -0.2, -0.1), "wide", extrude=0.35, bold=0.12)
    return level, g


def tower(items, mat, name="Tower", parent=None, bevel=0.0):
    return boxes(name, items, mat, parent, bevel)


def plate_floor(m, w, depth, y=0.0, z=0.0, parent=None, mat="iron", size=9.0):
    """Riveted deck plates with narrow gaps, one mesh."""
    items = []
    nx, nz = round(w / size), round(depth / size)
    for i in range(nx):
        for k in range(nz):
            items.append((((i + 0.5) * size - w / 2, y - 0.4, z + (k + 0.5) * size - depth / 2), (size - 0.22, 0.8, size - 0.22)))
    return boxes("Deck", items, m[mat], parent, 0.10)


def hazard(m, w, h, at, parent=None, n=9, thick=0.5):
    """Yellow and black kerb facing the viewer."""
    g = group("Hazard", parent, at)
    boxes("Kerb", [((0, 0, 0), (w, h, thick))], m["ink"], g, 0.06)
    bm = bmesh.new()
    step = w / n
    for i in range(n):
        x0 = -w / 2 + i * step + step * 0.05
        pts = [(x0, -h / 2), (x0 + step * 0.45, -h / 2), (x0 + step * 0.45 + h * 0.5, h / 2), (x0 + h * 0.5, h / 2)]
        pts = [(min(x, w / 2), y) for x, y in pts]
        bm.faces.new([bm.verts.new((x, y, thick / 2 + 0.02)) for x, y in pts])
    mesh = bpy.data.meshes.new("Stripes")
    bm.to_mesh(mesh)
    bm.free()
    sp.link("Stripes", mesh, m["hat"], g, 0)
    return g


def shafts(name, sheets, tone):
    """Additive light sheets. Each sheet is four corners (two near the source, two far) and fades along its length."""
    mat, head, gain = stage.beam_material(name)
    verts, faces, tones = [], [], []
    rows = 10
    for a, b, c, e, k in sheets:  # a-b at the source, e-c at the far end
        base = len(verts)
        for i in range(rows + 1):
            s = i / rows
            for q in range(9):
                u = q / 8
                near, far = Vector(a).lerp(Vector(b), u), Vector(e).lerp(Vector(c), u)
                verts.append(near.lerp(far, s))
                f = k * (1 - s) ** 1.3 * sin(pi * u) ** 1.5 * min(1, s * 12 + 0.3)
                tones.append([f * t for t in tone])
        for i in range(rows):
            for q in range(8):
                p = base + i * 9 + q
                faces.append((p, p + 1, p + 10, p + 9))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([tuple(v) for v in verts], [], faces)
    o = sp.link(name, mesh, mat, None, 0)
    mesh.attributes.new("travel", "FLOAT", "POINT").data.foreach_set("value", [0.0] * len(verts))
    mesh.color_attributes.new("tone", "FLOAT_COLOR", "POINT").data.foreach_set("color", [c for t in tones for c in (*t, 1)])
    o.visible_shadow = o.visible_diffuse = False
    dial(1, head, 2.0)
    return o, gain


class Sparks:
    """Short hot streaks thrown from a point at given moments."""

    def __init__(self, count, seed=3, color=(1.0, 0.55, 0.18), size=0.10, level=5.0):
        rng = np.random.default_rng(seed)
        mat, lv = glow("Spark", color, level)
        self.items = []
        for i in range(count):
            o = ball("Spark", size, mat, None, (0, -999, 0), 1, 8)
            a, up = rng.uniform(0, 2 * pi), rng.uniform(0.1, 1)
            self.items.append((o, Vector((cos(a) * rng.uniform(4, 22), up * 24, sin(a) * rng.uniform(2, 12))), rng.uniform(0.25, 0.7), rng.uniform(-0.05, 0.10)))

    def pose(self, f, t, bursts, gravity=60.0):
        """bursts: (time, point). Every spark belongs to the latest burst."""
        live = [b for b in bursts if b[0] <= t]
        for o, v, life, wait in self.items:
            s = t - live[-1][0] - wait if live else -1
            if not 0.02 <= s < life or not live or t < live[-1][0]:
                move(f, o, (0, -999, 0), None, 0.01)
                continue
            p = Vector(live[-1][1]) + v * (s + 0.05) + Vector((0, -gravity * s * s / 2, 0))
            w = v + Vector((0, -gravity * s, 0))
            o.rotation_mode = "QUATERNION"
            key(f, o, "location", p)
            key(f, o, "rotation_quaternion", Vector((0, 0, 1)).rotation_difference(w.normalized()))
            k = 1 - s / life
            key(f, o, "scale", (k, k, k * 7))


def skyline(m, rng, lots, groups=3, faces="f", unit=1.0, lit=0.5, tone=WARM):
    """Chips, ceramic blocks and capacitors as buildings, with windows. lots: (x, y0, z, width, height, depth).

    Returns one brightness socket per window group, so a district can lose power in steps."""
    chips, blocks, tins, trims = [], [], [], []
    panes = [[] for _ in range(groups)]
    for n, (x, y, z, w, h, dep) in enumerate(lots):
        kind = rng.random()
        if kind < 0.24:
            tins.append([(x, y, z), (x, y + h, z), w * 0.48])
            continue
        (chips if kind < 0.80 else blocks).append(((x, y + h / 2, z), (w, h, dep)))
        trims.append(((x, y + h + 0.12 * unit, z), (w * 0.82, 0.24 * unit, dep * 0.82)))
        g = panes[int(rng.integers(groups))]
        cols, rows = max(2, int(w / (1.25 * unit))), max(2, int(h / (1.7 * unit)))
        for i in range(cols):
            for k in range(rows):
                if rng.random() < lit:
                    px, py = x - w / 2 + (i + 0.5) * w / cols, y + (k + 0.6) * h / rows
                    g.append(((px, py, z + dep / 2 + 0.03 * unit), (w / cols * 0.52, h / rows * 0.50, 0.08 * unit)))
        if "t" in faces:  # lights on the roof line, for views from above
            for i in range(cols):
                for k in range(max(2, int(dep / (1.25 * unit)))):
                    if rng.random() < lit * 0.8:
                        q = max(2, int(dep / (1.25 * unit)))
                        g.append(((x - w / 2 + (i + 0.5) * w / cols, y + h + 0.26 * unit, z - dep / 2 + (k + 0.5) * dep / q), (w / cols * 0.45, 0.08 * unit, dep / q * 0.45)))
    if chips:
        boxes("Chips", chips, m["chip"], None, 0.10 * unit)
    if blocks:
        boxes("Ceramic blocks", blocks, m["wall"], None, 0.12 * unit)
    if trims:
        boxes("Roofs", trims, m["iron"], None, 0)
    for i, (a, b, r) in enumerate(tins):
        h = b[1] - a[1]
        turned("Capacitor", [(r, 0), (r, h * 0.86), (r * 0.93, h * 0.90), (r, h * 0.94), (r * 0.94, h), (0, h)], m["steel" if i % 3 else "teal"], None, a, 28, up=True)
    levels = []
    for i, p in enumerate(panes):
        mat, level = glow(f"Windows {i}", tone, 1.0)
        if p:
            boxes("Windows", p, mat, None, 0)
        levels.append(level)
    return levels


DRAGON = [(0, 0.50), (0.22, 0.60), (0.40, 0.92), (0.52, 1.18), (0.86, 1.42), (0.80, 1.02), (0.70, 0.56), (1.22, 0.66), (0.86, 0.14), (0.74, -0.22), (0.44, -0.58), (0.44, -0.92), (0.24, -1.14), (0, -1.18)]


def dragon(m, parent, r, face, eyes, thick=0.3, at=(0, 0, 0)):
    """The game's mascot, seen from the front: horns, ears, a square snout. Drawn for this film."""
    g = group("Dragon", parent, at)
    right = [(x * r, y * r) for x, y in DRAGON]
    outline = right[::-1] + [(-x, y) for x, y in right[1:-1]]
    sp.plate("Dragon face", [outline], 0, thick, face, g, thick * 0.3, 2)
    for s in (-1, 1):
        eye = [(s * x * r, y * r) for x, y in ((0.16, -0.02), (0.60, 0.34), (0.52, -0.06), (0.34, -0.14))]
        sp.plate("Dragon eye", [eye if s < 0 else eye[::-1]], thick * 0.9, thick * 1.25, eyes, g, thick * 0.08, 1)
        slab("Nostril", 0.16 * r, 0.11 * r, 0.05 * r, thick * 0.9, thick * 1.1, eyes, g, (s * 0.20 * r, -0.84 * r), bevel=0.01)
    return g
