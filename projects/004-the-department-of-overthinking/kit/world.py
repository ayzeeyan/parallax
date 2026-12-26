"""The Department: its materials, its lettering, its staff. Units are centimetres, x right, y up, z towards the viewer.

Every set builds from these parts, so all floors belong to one building. Motion comes from each shot's cue.json.
"""

import sys
from math import cos, pi, radians, sin
from pathlib import Path

HOME = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(HOME / "kit"), str(HOME.parent / "001-your-phone-sees-upside-down/kit")]
import bmesh  # noqa: E402
import bpy  # noqa: E402
import numpy as np  # noqa: E402
import stage  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402
from motion import glide  # noqa: E402

sh, sp, note, key, dial, empty = stage.sh, stage.sp, stage.note, stage.key, stage.dial, stage.empty
AMBER, RED, CREAM = (1.0, 0.42, 0.10), (1.0, 0.035, 0.02), (1.0, 0.80, 0.55)
FONTS = dict(wide="MachineSans.ttf", narrow="DocketSans.ttf")


# ---------------------------------------------------------------- materials


class Materials(dict):
    """Built on first use, so a set only exports what it shows."""

    def __missing__(self, name):
        self[name] = mat = getattr(self, "_" + name)()
        return mat

    _green = lambda s: sh.surface("Forest enamel", (0.026, 0.098, 0.060), 0, 0.30, grain=0.003, scale=0.8, coat=0.3)
    _deep = lambda s: sh.surface("Deep green", (0.011, 0.040, 0.027), 0, 0.42, coat=0.1)
    _ivory = lambda s: sh.surface("Ivory enamel", (0.76, 0.64, 0.45), 0, 0.30, grain=0.003, scale=0.9, coat=0.25)
    _paper = lambda s: sh.surface("Paper", (0.86, 0.79, 0.64), 0, 0.62)
    _white = lambda s: sh.surface("Porcelain", (0.88, 0.85, 0.79), 0, 0.18, coat=0.5)
    _card = lambda s: sh.surface("Cardboard", (0.42, 0.27, 0.14), 0, 0.75, grain=0.01, scale=2.2)
    _brass = lambda s: sh.surface("Polished brass", (0.90, 0.60, 0.25), 1, 0.19)
    _satin = lambda s: sh.surface("Satin brass", (0.83, 0.55, 0.24), 1, 0.33)
    _steel = lambda s: sh.surface("Steel", (0.60, 0.60, 0.58), 1, 0.26)
    _ink = lambda s: note(sh.surface("Ink", (0.016, 0.018, 0.014), 0, 0.42), specular=0.2)
    _dark = lambda s: sh.surface("Lining", (0.008, 0.012, 0.010), 0, 0.6)
    _black = lambda s: sh.surface("Black glass", (0.004, 0.004, 0.004), 0, 0.07, coat=0.5)
    _red = lambda s: sh.surface("Emergency lacquer", (0.50, 0.018, 0.016), 0, 0.22, coat=0.6)
    _stain = lambda s: note(sh.surface("Stamp ink", (0.62, 0.012, 0.014), 0, 0.5), specular=0.15)
    _wood = lambda s: sh.surface("Oak", (0.42, 0.235, 0.110), 0, 0.42, grain=0.004, scale=0.5)
    _glass = lambda s: sh.glass("Glass", 1.46, tint=(0.96, 0.985, 0.96))
    _pea = lambda s: sh.surface("Pea", (0.16, 0.36, 0.045), 0, 0.30, coat=0.2)
    _night = lambda s: sh.surface("Night paint", (0.030, 0.060, 0.115), 0, 0.6)


def glow(name, color, level=1.0):
    """Lamp material and its strength, which can be animated with dial()."""
    return stage.glow_material(name, color, level)


# ---------------------------------------------------------------- building


def group(name, parent=None, at=(0, 0, 0), turn=(0, 0, 0)):
    o = empty(name, parent)
    o.location, o.rotation_euler = at, turn
    return o


def boxes(name, items, mat, parent=None, bevel=0.05):
    """Boxes as (centre, size) in one mesh."""
    return sp.blocks(name, [(c, s, 0) for c, s in items], mat, parent, bevel)


def slab(name, w, h, r, z0, z1, mat, parent=None, at=(0, 0), bevel=0.12, holes=()):
    return sp.plate(name, [sp.rounded(w, h, r, 10, *at), *holes], z0, z1, mat, parent, bevel, 3)


def rim(name, w, h, r, thick, z0, z1, mat, parent=None, at=(0, 0), bevel=0.12):
    return slab(name, w + 2 * thick, h + 2 * thick, r + thick, z0, z1, mat, parent, at, bevel, [sp.rounded(w, h, r, 10, *at)])


def turned(name, profile, mat, parent=None, at=(0, 0, 0), sides=64, up=False):
    """Revolved part, around z or, with up, around y."""
    o = sp.lathe(name, profile, mat, parent, sides, closed=False)
    if up:
        o.data.transform(Matrix.Rotation(-pi / 2, 4, "X"))
    o.location = at
    return o


def ball(name, r, mat, parent=None, at=(0, 0, 0), squash=1.0, sides=40):
    o = sp.lathe(name, [(r * sin(pi * k / 18) if 0 < k < 18 else 0, -r * cos(pi * k / 18) * squash) for k in range(19)], mat, parent, sides, closed=False, angle=0)
    o.location = at
    return o


def words(body, size, mat, parent=None, at=(0, 0, 0), font="wide", align="CENTER", extrude=0.0, space=1.0, width=None, bold=0.0, turn=0.0):
    """Flat or raised lettering, centred on its height. width scales it to an exact length."""
    c = bpy.data.curves.new(body, "FONT")
    c.body, c.size, c.extrude, c.align_x, c.align_y = body, size, extrude, align, "CENTER"
    c.space_character, c.space_line, c.offset, c.resolution_u = space, 0.86, bold, 4
    path = str(HOME / "assets" / FONTS[font])
    c.font = next((f for f in bpy.data.fonts if f.filepath == path), None) or bpy.data.fonts.load(path)
    o = bpy.data.objects.new(body, c)
    bpy.context.collection.objects.link(o)
    mesh = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(o)
    mesh.materials.clear()
    if width:
        mesh.transform(Matrix.Scale(width / np.ptp([v.co.x for v in mesh.vertices]), 4))
    out = sp.link(body, mesh, mat, parent, 30)
    out.location, out.rotation_euler.z = at, turn
    return out


def extent(obj):
    x, y = [v.co.x for v in obj.data.vertices], [v.co.y for v in obj.data.vertices]
    return min(x), max(x), min(y), max(y)


def rivets(spots, m, parent, z=0.0, r=0.32):
    """Dome rivets in one mesh."""
    bm = bmesh.new()
    for x, y in spots:
        made = bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=6, radius=r)["verts"]
        for v in made:
            v.co = (v.co.x + x, v.co.y + y, v.co.z * 0.6 + z)
    mesh = bpy.data.meshes.new("Rivets")
    bm.to_mesh(mesh)
    bm.free()
    return sp.link("Rivets", mesh, m["brass"], parent, 0)


def plaque(m, text, size, w, h, parent=None, at=(0, 0, 0), plate="green", ink="ivory", font="narrow", width=None, r=0.8):
    """Enamel sign with a brass lip. Returns its pivot."""
    g = group(text, parent, at)
    slab("Plaque", w, h, r, -0.3, 0.3, m[plate], g, bevel=0.12)
    rim("Plaque lip", w - 0.2, h - 0.2, r, 0.35, -0.35, 0.5, m["brass"], g, bevel=0.12)
    words(text, size, m[ink], g, (0, 0, 0.32), font, extrude=0.06, width=width)
    return g


def lamp(name, at, aim, size, k, color=CREAM, feather=1.7, shine=True):
    """Soft light described by the brightness it leaves at its target. k is 10 for a key, 1 for a fill."""
    d = (Vector(at) - Vector(aim)).length
    size = size if isinstance(size, tuple) else (size, size)
    o = stage.softbox(name, at, size, max(k, 1e-4) * d * d, color, aim, feather=feather)
    o["unit"] = d * d
    if not shine:
        o.visible_glossy = False
    return o


def power(f, o, k):
    key(f, o.data, "energy", max(k, 1e-4) * o["unit"])


def shown(f, obj, on):
    """Show or hide an object and everything under it."""
    for o in (obj, *obj.children_recursive):
        if o.type == "MESH":
            key(f, o, "hide_render", not on)


def move(f, o, at=None, turn=None, scale=None):
    if at is not None:
        key(f, o, "location", at)
    if turn is not None:
        key(f, o, "rotation_euler", turn)
    if scale is not None:
        key(f, o, "scale", (scale,) * 3 if isinstance(scale, (int, float)) else scale)


def beacon(m, parent, at, name, size=1.0):
    """Red dome with a turning reflector. Returns (level, reflector)."""
    g = group(name, parent, at)
    g.scale = (size,) * 3
    mat, level = glow(name, RED, 0.0)
    note(mat, color=[0.30, 0.012, 0.010], roughness=0.18, coat=0.8)
    turned("Beacon foot", [(0, 0), (2.5, 0), (2.5, 0.8), (2.1, 1.1), (0, 1.1)], m["brass"], g, up=True, sides=40)
    turned("Beacon dome", [(1.9, 1.0), (1.9, 2.6), (1.6, 3.5), (0.9, 4.1), (0, 4.3)], mat, g, up=True, sides=40)
    return level


def gauge(m, parent, at, r, name="Gauge", ticks=9, danger=0.3):
    """Dial instrument. Returns its hand, 0 left to -240 degrees right."""
    g = group(name, parent, at)
    turned("Bezel", [(r * 0.92, -0.4), (r * 0.92, 0.5), (r, 0.75), (r * 1.10, 0.6), (r * 1.14, 0.1), (r * 1.14, -0.4)], m["brass"], g)
    turned("Face", [(0, 0), (r * 0.94, 0)], m["paper"], g)
    marks, hot = [], []
    for i in range(ticks):
        a = radians(210 - 240 * i / (ticks - 1))
        (hot if i / (ticks - 1) > 1 - danger else marks).append([(q * r * cos(a), q * r * sin(a), 0.03) for q in (0.66, 0.84)])
    sp.tubes("Ticks", marks, r * 0.022, m["ink"], g, 6)
    sp.tubes("Hot ticks", hot, r * 0.035, m["stain"], g, 6)
    hand = group("Hand", g, (0, 0, 0.2))
    sp.plate("Hand", [[(-r * 0.2, -r * 0.035), (r * 0.8, -r * 0.012), (r * 0.8, r * 0.012), (-r * 0.2, r * 0.035)]], -0.04, 0.06, m["stain"], hand, 0.01, 1)
    turned("Cap", [(0, 0.3), (r * 0.09, 0.26), (r * 0.12, 0.05)], m["brass"], hand, sides=24)
    hand.rotation_euler.z = radians(210)
    return hand


def needle(f, hand, v):
    key(f, hand, "rotation_euler", (0, 0, radians(210 - 240 * v)))


# ---------------------------------------------------------------- staff


def lid(name, r, mat, parent, sign):
    """Half of an eyelid, a spherical shell that turns about x."""
    n, k = 28, 12
    bm = bmesh.new()
    grid = []
    for i in range(n + 1):
        a = radians(-86 + 172 * i / n)
        grid.append([bm.verts.new((r * sin(a), sign * r * cos(a) * sin(radians(98 * j / k)), r * cos(a) * cos(radians(98 * j / k)))) for j in range(k + 1)])
    for a, b in zip(grid, grid[1:]):
        for j in range(k):
            bm.faces.new((a[j], b[j], b[j + 1], a[j + 1]))
    bmesh.ops.solidify(bm, geom=list(bm.faces), thickness=0.14)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    return sp.link(name, mesh, mat, parent, 40)


class Inspector:
    """Civil servant. One eye, two lids, a clerk's green eyeshade and a red pencil. No opinions, only findings.

    The plain model works for Common Sense: no eyeshade, no pencil, one strip of tape.
    """

    def __init__(self, m, name="Inspector", parent=None, at=(0, 0, 0), size=1.0, plain=False, neck=None):
        self.root = group(name, parent, at)
        self.at = Vector(at)
        self.root.scale = (size,) * 3
        self.head = h = group(f"{name} head", self.root)
        turned("Shell", [(0, -4.9), (1.5, -4.75), (2.9, -4.0), (3.75, -2.6), (4.05, -1.0), (4.0, 0.0), (3.75, 0.42), (3.4, 0.55), (3.1, 0.45)], m["ivory"], h, sides=72)
        turned("Collar", [(2.86, 0.0), (2.88, 0.62), (2.98, 0.78), (3.14, 0.78), (3.26, 0.60), (3.26, 0.2)], m["brass"], h, sides=72)
        ball("Eye", 2.72, m["black"], h, (0, 0, -0.6), sides=56)
        iris, self.level = glow(f"{name} iris", (1.0, 0.33, 0.04), 0.55)
        dome = lambda r: (2.76**2 - r * r) ** 0.5 - 0.6  # noqa: E731
        turned("Iris", [(r, dome(r)) for r in np.linspace(0.75, 1.62, 6)], iris, h, sides=56)
        self.pupil = group("Pupil", h)
        turned("Pupil", [(0, dome(0) + 0.03), (0.6, dome(0.6) + 0.03), (1.0, dome(1.0) + 0.03)], m["black"], self.pupil, sides=48)
        glint, _ = glow(f"{name} glint", (1.0, 0.95, 0.85), 1.6)
        turned("Glint", [(0, 0), (0.26, 0)], glint, h, (-0.72, 0.85, dome(1.1) + 0.10), sides=20)
        self.lids = [group("Upper lid", h, (0, 0, -0.6)), group("Lower lid", h, (0, 0, -0.6))]
        lid("Upper lid", 2.84, m["ivory"], self.lids[0], 1), lid("Lower lid", 2.80, m["ivory"], self.lids[1], -1)
        if plain:
            boxes("Tape", [((0, 0, 0), (2.6, 0.9, 0.08))], m["paper"], group("Patch", h, (2.6, 2.75, 0.15), (radians(-38), radians(38), -0.7)), 0)
        else:
            brim = [(4.0 * cos(a), 2.6 * sin(a)) for a in np.linspace(0, pi, 24)] + [(4.9 * cos(a), 6.4 * sin(a) + 0.2) for a in np.linspace(pi, 0, 30)]
            shade = sp.plate("Eyeshade", [brim[::-1]], -0.12, 0.12, m["green"], h, 0.07, 2)
            shade.location, shade.rotation_euler = (0, 2.35, -1.2), (radians(80), 0, 0)
            turned("Band", [(4.06, -1.9), (4.20, -1.9), (4.20, -0.9), (4.06, -0.9)], m["deep"], h, sides=72)
            sp.tubes("Pencil", [[(4.45, 1.0, -3.6), (4.45, 1.0, 1.9)]], 0.30, m["red"], h, 8)
            sp.tubes("Pencil tip", [[(4.45, 1.0, 1.9), (4.45, 1.0, 2.5)]], 0.19, m["paper"], h, 8)
        if neck:
            sp.tubes("Neck", [[Vector(p) for p in neck]], 0.62, m["satin"], self.root, 14)
            sp.tubes("Neck rings", [[Vector(p) - Vector((0, 0.18, 0)), Vector(p) + Vector((0, 0.18, 0))] for p in neck[1:-1:2]], 0.86, m["brass"], self.root, 16)
            ball("Joint", 1.25, m["brass"], self.root, (0, 0, -3.6))

    def pose(self, f, look=(0, 0, 0), wide=1.0, pupil=1.0, at=None, level=None):
        """look is turn right, up and tilt in degrees. wide 0 shut, 1 open."""
        turn, up, roll = look
        key(f, self.head, "rotation_euler", (radians(-up), radians(turn), radians(roll)))
        key(f, self.lids[0], "rotation_euler", (radians(-84 * wide**1.5), 0, 0))
        key(f, self.lids[1], "rotation_euler", (radians(80 * min(1, (wide * 1.12) ** 1.5)), 0, 0))
        key(f, self.pupil, "scale", (pupil, pupil, 1))
        if at is not None:
            key(f, self.root, "location", self.at + Vector(at))
        if level is not None:
            dial(f, self.level, level)


def blink(t, *moments):
    """Multiplier for the lids, 0 at each moment."""
    return min([1.0, *(max(0.0, min(1.0, abs(t - a) / 0.07 - 0.35)) for a in moments)])


def gesture(track, t):
    """Quick, decided movement between poses given as (time, values): a clerk does not drift."""
    now = track[0][1]
    for (_, before), (at, after) in zip(track, track[1:]):
        k = glide(t, at, at + 0.20)
        if t >= at:
            now = tuple(a + (b - a) * k for a, b in zip(before, after)) if isinstance(after, (tuple, list)) else before + (after - before) * k
    return now


# ---------------------------------------------------------------- paper


def sheet(m, w, h, parent=None, at=(0, 0, 0), mat="paper", thick=0.05):
    g = group("Sheet", parent, at)
    slab("Sheet", w, h, 0.15, -thick, thick, m[mat], g, bevel=0.02)
    return g


def denied(m, parent, w, turn=radians(7), text="DENIED"):
    """The verdict of a very large rubber stamp."""
    g = group("Mark", parent, (0, 0, 0.09), (0, 0, turn))
    t = words(text, 4, m["stain"], g, (0, 0, 0.012), "narrow", width=w, bold=0.03)
    x0, x1, y0, y1 = extent(t)
    rim("Mark frame", x1 - x0 + 1.5, y1 - y0 + 1.3, 0.5, 0.42, -0.01, 0.01, m["stain"], g, ((x0 + x1) / 2, (y0 + y1) / 2), bevel=0.004)
    return g


class Flutter:
    """Loose sheets tumbling through a room. Analytic, so any frame stands alone."""

    def __init__(self, m, count, low, high, speed, seed=5, size=(5.5, 7.5), wrap=True):
        rng = np.random.default_rng(seed)
        self.low, self.high, self.wrap = np.array(low, float), np.array(high, float), wrap
        self.items = []
        for i in range(count):
            o = slab("Loose sheet", size[0], size[1], 0.1, -0.03, 0.03, m["paper" if i % 5 else "ivory"], None, bevel=0.01)
            self.items.append((o, rng.uniform(self.low, self.high), speed * rng.uniform(0.6, 1.4), rng.uniform(0, 6.3, 3), rng.uniform(1.5, 5, 3)))

    def pose(self, f, t, on=True):
        for o, p, v, phase, rate in self.items:
            q = p + np.array((2.5 * sin(rate[0] * t + phase[0]), v * t, 2.5 * cos(rate[1] * t + phase[1])))
            q[1] = self.low[1] + (q[1] - self.low[1]) % (self.high[1] - self.low[1])
            move(f, o, q, tuple(phase + rate * t))
            if not on:
                key(f, o, "hide_render", True)
