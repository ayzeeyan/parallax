"""The machine that moves you on. Units are centimetres, x right, y up, z towards the viewer. The fascia is z = 0.

Every part shows one thing a person does. Counter: how far along you are. Iris: their profile. Shutter: the old
messages. Dial and record: your song. Glass heart: what is left. Hatch marked SELF-CONTROL: see the ending.
All motion comes from story.py, so any shot can be cut anywhere.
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
import story  # noqa: E402
from mathutils import Euler, Matrix, Quaternion, Vector  # noqa: E402

sh, sp, note, key, dial = stage.sh, stage.sp, stage.note, stage.key, stage.dial
SIDE, MID = 9.7, 18.9  # module centres
DRUM_R, DRUM_Y, DRUM_X = 11.0, 31.0, (8.6 - 5.73, 8.6 - 11.46, 8.6 - 17.19)
TOP = 42.0
HINGE, REACH_R = Vector((0, 7.35, 0.35)), 5.25  # the finger is part of a circle around this point
SCREEN_AT, LEAN = Vector((0, 6.1, 5.35)), radians(-19)


# ---------------------------------------------------------------- materials


def brushed(name, color, metal, rough, along, height=0.0016):
    """Fine straight grain."""
    g = sh.Graph(name)
    g.set(Base_Color=(*color, 1), Metallic=metal, Roughness=rough)
    g.bump(g.noise(g.vec("MULTIPLY", g.coord(), along), 1.0, 2), height)
    return g.mat


def materials():
    s, m = sh.surface, {}
    m["ivory"] = s("Ivory enamel", (0.76, 0.61, 0.415), 0, 0.30, grain=0.0035, scale=0.9, coat=0.25)
    m["paper"] = s("Drum ivory", (0.86, 0.77, 0.62), 0, 0.42)
    m["ox"] = s("Oxblood lacquer", (0.135, 0.014, 0.014), 0, 0.22, coat=0.6)
    m["brass"] = s("Polished brass", (0.90, 0.60, 0.25), 1, 0.17)
    m["satin"] = brushed("Brushed brass", (0.83, 0.55, 0.24), 1, 0.30, (0.5, 26, 26))
    m["turned"] = s("Turned brass", (0.86, 0.57, 0.24), 1, 0.27, turned=9, grain=0.0025)
    note(m["turned"], turned=9, bump=0.0025, noise_scale=0)
    m["ink"] = s("Espresso ink", (0.030, 0.012, 0.010), 0, 0.42)
    note(m["ink"], specular=0.2)
    m["dark"] = s("Shadow lining", (0.030, 0.014, 0.012), 0, 0.6)
    m["ruby"] = s("Ruby lacquer", (0.46, 0.012, 0.022), 0, 0.18, coat=0.7)
    m["vinyl"] = s("Cherry vinyl", (0.075, 0.006, 0.009), 0, 0.24, turned=5, grain=0.006, coat=0.3)
    note(m["vinyl"], turned=5, bump=0.006, noise_scale=0, anisotropic=0.5)
    m["steel"] = s("Spring steel", (0.62, 0.60, 0.58), 1, 0.22)
    m["glass"] = sh.glass("Ruby glass", 1.46, tint=(0.80, 0.030, 0.055))
    m["rubber"] = s("Fingertip", (0.40, 0.020, 0.028), 0, 0.42)
    m["phone"] = s("Phone body", (0.045, 0.030, 0.030), 0.7, 0.30)
    m["black"] = s("Phone glass", (0.004, 0.003, 0.003), 0, 0.07)
    m["cloth"] = s("Wine paper sweep", (0.215, 0.050, 0.052), 0, 0.60)
    m["halo"] = s("Profile ground", (0.62, 0.25, 0.19), 0, 0.5)
    return m


# ---------------------------------------------------------------- shapes


def bake(obj, matrix):
    obj.data.transform(matrix)
    return obj


def words(body, size, mat, parent=None, at=(0, 0, 0), extrude=0.02, align="CENTER", space=1.0, bold=0.0):
    c = bpy.data.curves.new(body, "FONT")
    c.body, c.size, c.extrude, c.align_x, c.align_y = body, size, extrude, align, "CENTER"
    c.space_character, c.offset, c.resolution_u = space, bold, 4
    c.font = next((f for f in bpy.data.fonts if "Machine" in f.filepath), None) or bpy.data.fonts.load(str(HOME / "assets/MachineSans.ttf"))
    o = bpy.data.objects.new(body, c)
    bpy.context.collection.objects.link(o)
    mesh = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(o)
    mesh.materials.clear()
    out = sp.link(body, mesh, mat, parent, 30)
    out.location = at
    return out


def ribbon(cx, cy, r0, r1, a0, a1, steps=60):
    """Outline of a ring segment, degrees."""
    a = np.radians(np.linspace(a0, a1, steps))
    return [(cx + r1 * cos(k), cy + r1 * sin(k)) for k in a] + [(cx + r0 * cos(k), cy + r0 * sin(k)) for k in a[::-1]]


def bubble(w, h, mine):
    """Message outline: round corners, one of them pinched into a tail."""
    r, out = h * 0.46, []
    for i, (x, y) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        q = 0.16 if i == (3 if mine else 2) else r
        out += [(x * (w / 2 - q) + q * cos((i + j / 9) * pi / 2), y * (h / 2 - q) + q * sin((i + j / 9) * pi / 2)) for j in range(10)]
    return out


def heart_mesh(name, size, mat, parent, puff=1.0):
    """A blown-glass heart: the classic curve, inflated."""
    n, m = 96, 40
    bm = bmesh.new()
    rows = []
    for j in range(1, m):
        s = pi * j / m
        row = []
        for i in range(n):
            t = 2 * pi * i / n
            x, y = 16 * sin(t) ** 3, 13 * cos(t) - 5 * cos(2 * t) - 2 * cos(3 * t) - cos(4 * t) + 2.5
            k = sin(s) ** 0.80
            row.append(bm.verts.new((size * x * k / 32, size * (y * k - 2.5 * (1 - k)) / 32, size * 0.27 * puff * cos(s))))
        rows.append(row)
    caps = [bm.verts.new((0, -size * 2.5 / 32, z * size * 0.27 * puff)) for z in (1, -1)]
    for a, b in zip(rows, rows[1:]):
        for i in range(n):
            bm.faces.new((a[i], b[i], b[(i + 1) % n], a[(i + 1) % n]))
    for i in range(n):
        bm.faces.new((caps[0], rows[0][i], rows[0][(i + 1) % n]))
        bm.faces.new((caps[1], rows[-1][(i + 1) % n], rows[-1][i]))
    for _ in range(3):
        bmesh.ops.smooth_vert(bm, verts=bm.verts, factor=0.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    return sp.link(name, mesh, mat, parent, 0)


def ball(name, r, mat, parent, at=(0, 0, 0), squash=1.0):
    o = sp.lathe(name, [(r * sin(pi * k / 20) if 0 < k < 20 else 0, -r * cos(pi * k / 20) * squash) for k in range(21)], mat, parent, 48, closed=False, angle=0)
    o.location = at
    return o


def frame(name, outer, inner, z0, z1, mat, parent, bevel=0.14):
    return sp.plate(name, [outer, inner], z0, z1, mat, parent, bevel, 4)


# ---------------------------------------------------------------- parts


def drum(name, x, marks, m, parent):
    pivot = stage.empty(name, parent)
    pivot.location = (x, DRUM_Y, -DRUM_R - 0.85)
    w = 2.72
    side = Matrix.Rotation(pi / 2, 4, "Y")
    bake(sp.lathe(f"{name} drum", [(0, -w), (DRUM_R - 0.25, -w), (DRUM_R, -w + 0.2), (DRUM_R, w - 0.2), (DRUM_R - 0.25, w), (0, w)], m["paper"], pivot, 200, closed=False), side)
    for i, mark in enumerate(marks):
        if not mark:
            continue
        o = words(mark, 7.5 if mark != "%" else 5.6, m["ink"], pivot, extrude=0.0, bold=0.05)
        bm = bmesh.new()
        bm.from_mesh(o.data)
        for y in np.arange(-3.6, 3.61, 0.3):
            bmesh.ops.bisect_plane(bm, geom=[*bm.verts, *bm.edges, *bm.faces], plane_co=(0, y, 0), plane_no=(0, 1, 0))
        for v in bm.verts:
            a = v.co.y / DRUM_R + radians(36 * i)
            v.co = (v.co.x, (DRUM_R + 0.012) * sin(a), (DRUM_R + 0.012) * cos(a))
        bm.to_mesh(o.data)
        bm.free()
        o.data.shade_smooth()
    return pivot


def counter(m, root):
    ten = [str(i) for i in range(10)]
    wheels = [drum("Units", DRUM_X[0], ten, m, root), drum("Tens", DRUM_X[1], ten, m, root), drum("Hundreds", DRUM_X[2], ["", "1"], m, root)]
    drum("Percent", 8.6, ["%"], m, root)
    frame("Counter frame", sp.rounded(25.6, 9.8, 1.7, cy=DRUM_Y), sp.rounded(23.3, 7.5, 0.8, cy=DRUM_Y), -0.15, 0.55, m["satin"], root, 0.2)
    plate = stage.empty("Nameplate", root)
    plate.location = (-8.0, 38.75, 0)
    sp.plate("Nameplate", [sp.rounded(18.6, 3.5, 0.7, cx=8.0)], 0.02, 0.42, m["ox"], plate, 0.1, 3)
    words("MOVING ON", 2.55, m["ivory"], plate, (8.0, -0.02, 0.44), 0.05, space=1.07, bold=0.02)
    for x in (0, 16.0):
        screw(m, plate if x == 0 else plate, (x, 0, 0.42), 0.34)
    return wheels, plate


def screw(m, parent, at, r, turn=0.6):
    o = sp.lathe("Screw", [(0, 0.16), (r * 0.7, 0.15), (r, 0.05), (r, -0.02), (0, -0.02)], m["brass"], parent, 32, closed=False)
    o.location = at
    slot = sp.blocks("Slot", [((0, 0, 0.155), (1.5 * r, 0.24 * r, 0.03), 0)], m["dark"], o, 0)
    slot.rotation_euler.z = turn
    return o


def porthole(m, root, x, name):
    ring = sp.lathe(f"{name} ring", [(3.98, -0.5), (3.98, 0.30), (4.10, 0.46), (4.45, 0.52), (4.80, 0.42), (4.95, 0.18), (4.95, -0.15)], m["brass"], root, 160, closed=False)
    ring.location = (x, MID, 0)
    wall = sp.lathe(f"{name} wall", [(6.4, -0.7), (6.4, -4.2), (0, -4.2)], m["dark"], root, 96, closed=False)
    wall.location = (x, MID, 0)


def iris(m, root):
    porthole(m, root, -SIDE, "Profile")
    base = stage.empty("Profile", root)
    base.location = (-SIDE, MID, 0)
    glow, level = stage.glow_material("Profile glow", (1.0, 0.30, 0.16), 0.30)
    sp.lathe("Profile ground", [(0, -2.6), (4.6, -2.6)], glow, base, 96, closed=False)
    face, light = stage.glow_material("Profile figure", (1.0, 0.68, 0.38), 0.8)
    head = sp.lathe("Head", [(0, -2.2), (1.35, -2.2), (1.45, -2.3), (1.45, -2.55)], face, base, 80, closed=False)
    head.location.y = 1.15
    a = np.radians(np.linspace(0, 180, 60))
    sp.plate("Shoulders", [[(2.75 * cos(k), -3.9 + 3.05 * sin(k)) for k in a] + [(-2.75, -4.6), (2.75, -4.6)]], -2.55, -2.2, face, base, 0.06, 2)
    blades = []
    for i in range(12):
        spoke = stage.empty(f"Spoke {i}", base)
        spoke.rotation_euler.z = 2 * pi * i / 12
        arm = stage.empty(f"Blade {i}", spoke)
        arm.location = (4.40, 0, -0.78 - 0.045 * i)
        sp.plate(f"Blade {i}", [[(0.3, 0), (-4.75, 0), (-4.2, 0.55), (-2.6, 1.7), (-0.9, 2.45), (0.3, 2.3)][::-1]], 0, 0.035, m["turned"], arm, 0.008, 1)
        blades.append(arm)
    return blades, (level, light)


TALK = [  # text, mine. Invented. Written to be ordinary, because that is what hurts
    ("home safe?", 0), ("just got in", 1), ("goodnight", 0), ("you first", 1), ("thought of you", 0), ("miss this", 1),
    ("u up?", 0), ("always", 1), ("wear a jacket", 0), ("save me a seat", 1),
    ("haha stop", 0), ("no you stop", 1), ("call me?", 0), ("5 more mins", 1), ("I made soup", 0), ("wait for me", 1), ("our song!!", 0), ("same time tmrw?", 1),
]  # fmt: skip


def tile(m, text, mine, parent=None):
    root = stage.empty(f"Message {text}", parent)
    line = words(text, 0.96, m["paper" if mine else "ink"], root, (0, 0.02, 0.195), 0.008, bold=0.008)
    long = np.ptp([v.co.x for v in line.data.vertices])
    fit = min(1.0, 4.75 / long)
    line.scale = (fit, fit, 1)
    w = long * fit + 1.25
    sp.plate(f"Tile {text}", [bubble(w, 1.95, mine)], -0.19, 0.19, m["ruby" if mine else "ivory"], root, 0.09, 3)
    return root, w


def archive(m, root):
    frame("Archive frame", sp.rounded(7.9, 10.6, 1.3, cy=MID), sp.rounded(6.5, 9.3, 0.7, cy=MID), -0.15, 0.5, m["satin"], root, 0.18)
    sp.blocks("Archive walls", [((-3.5, MID, -3.4), (0.3, 9.9, 5.4), 0), ((3.5, MID, -3.4), (0.3, 9.9, 5.4), 0), ((0, MID, -6.0), (7, 9.9, 0.2), 0)], m["dark"], root, 0)
    shutter = stage.empty("Shutter")
    sp.plate("Shutter", [sp.rounded(6.45, 9.25, 0.6)], -0.12, 0.12, m["ivory"], shutter, 0.05, 2)
    sp.blocks("Shutter ribs", [((0, y, 0.13), (5.6, 0.20, 0.10), 0) for y in (-3.7, -3.1, -2.5, 2.5, 3.1, 3.7)], m["satin"], shutter, 0.03)
    words("ARCHIVED", 1.03, m["ink"], shutter, (0, 0, 0.125), 0.01, space=1.04, bold=0.012)
    return shutter


def song(m, root):
    porthole(m, root, SIDE, "Song")
    base = stage.empty("Song", root)
    base.location = (SIDE, MID, 0)
    record = stage.empty("Record", base)
    record.location = (0, -1.2, -1.5)
    sp.lathe("Vinyl", [(1.75, 0.0), (1.85, 0.06), (5.0, 0.06), (5.1, 0), (5.0, -0.1), (1.75, -0.1)], m["vinyl"], record, 160)
    sp.lathe("Record label", [(0, 0.05), (1.75, 0.05)], m["ruby"], record, 80, closed=False)
    mark = heart_mesh("Label heart", 0.9, m["paper"], record, 0.25)
    mark.location = (0, -1.05, 0.05)
    a = np.radians(np.linspace(-9, 189, 90))
    face = [(4.4 * cos(k), 4.4 * sin(k) - 0.0) for k in a] + [(-1.5 + 3.0 * k / 20, -0.62 - 0.55 * sin(pi * k / 20)) for k in range(21)]
    sp.plate("Dial", [face], -1.0, -0.86, m["paper"], base, 0.03, 2)
    ticks = []
    for k in range(13):
        r0, r1, ang = 3.05, 3.8 if k % 6 == 0 else 3.5, radians(168 - 13 * k)
        ticks.append([(r * cos(ang), r * sin(ang) - 0.55, -0.85) for r in (r0, r1)])
    sp.tubes("Dial ticks", ticks, 0.045, m["ink"], base, 6)
    words("OUCH", 0.80, m["ruby"], base, (-1.55, 1.12, -0.85), 0.006, bold=0.02)
    words("JUST A\nSONG", 0.62, m["ink"], base, (1.55, 1.22, -0.85), 0.006, bold=0.012)
    hand = stage.empty("Needle", base)
    hand.location = (0, -0.55, -0.55)
    sp.plate("Needle", [[(-0.13, -0.7), (0.13, -0.7), (0.075, 3.0), (0, 3.5), (-0.075, 3.0)]], -0.04, 0.05, m["ruby"], hand, 0.015, 2)
    sp.lathe("Needle cap", [(0, 0.24), (0.32, 0.2), (0.46, 0.06), (0.46, -0.1)], m["brass"], hand, 48, closed=False)
    return record, hand


def heart(m, root):
    seat = stage.empty("Heart", root)
    seat.location = (0, TOP, -7.0)
    sp_ = [(0, 0.0), (4.6, 0.0), (4.6, 0.35), (4.2, 0.6), (3.2, 0.75), (2.4, 1.2), (2.0, 1.9), (2.2, 2.3), (1.6, 2.35), (0, 2.1)]
    bake(sp.lathe("Heart stand", sp_, m["turned"], seat, 128, closed=False), Matrix.Rotation(-pi / 2, 4, "X"))
    body = stage.empty("Heart body", seat)
    body.location = (0, 6.35, 0)
    heart_mesh("Heart glass", 10.4, m["glass"], body)
    core, level = stage.glow_material("Heart core", (1.0, 0.026, 0.014), 1.0)
    note(core, color=[0.55, 0.02, 0.02], roughness=0.25)
    heart_mesh("Heart core", 4.4, core, body, 1.15)
    lamp = stage.softbox("Heart light", (0, TOP + 6, -1.0), (6, 6), 1, (1.0, 0.16, 0.08), (0, 20, 14))
    lamp.data.shape = "DISK"
    lamp.visible_glossy = False
    lamp.parent = root
    return body, level, lamp


def governor(m, root):
    """Three brass weights on a spindle. They are the machine's breathing: when they stop, it has stopped."""
    base = stage.empty("Governor", root)
    base.location = (11.2, TOP, -6.5)
    up = Matrix.Rotation(-pi / 2, 4, "X")
    bake(sp.lathe("Governor foot", [(0, 0), (2.5, 0), (2.5, 0.3), (1.5, 0.6), (0.55, 1.0), (0.32, 1.4), (0.32, 7.0), (0.6, 7.2), (0.6, 7.6), (0, 7.9)], m["brass"], base, 72, closed=False), up)
    turn = stage.empty("Governor arms", base)
    for i in range(3):
        a = 2 * pi * i / 3
        c, s = cos(a), sin(a)
        sp.tubes("Governor arm", [[(0.3 * c, 6.6, 0.3 * s), (1.6 * c, 5.6, 1.6 * s), (2.3 * c, 4.3, 2.3 * s), (1.6 * c, 2.9, 1.6 * s), (0.3 * c, 2.0, 0.3 * s)]], 0.11, m["steel"], turn, 8)
        ball("Governor weight", 0.72, m["brass"], turn, (2.35 * c, 4.3, 2.35 * s))
    return turn


def bell(m, root):
    base = stage.empty("Bell", root)
    base.location = (-11.2, TOP, -6.5)
    up = Matrix.Rotation(-pi / 2, 4, "X")
    bake(sp.lathe("Bell foot", [(0, 0), (3.0, 0), (3.0, 0.35), (2.6, 0.6), (0, 0.6)], m["ox"], base, 96, closed=False), up)
    dome = stage.empty("Bell dome", base)
    dome.location.y = 1.0
    shape = [(2.75, 0), (2.8, 0.12), (2.7, 0.5), (2.45, 1.3), (1.9, 2.1), (1.1, 2.6), (0.45, 2.75), (0.42, 3.05), (0, 3.15)]
    bake(sp.lathe("Bell", shape, m["brass"], dome, 128, closed=False), up)
    return dome


def hatch(m, root):
    frame("Hatch frame", sp.rounded(4.5, 2.85, 0.8, cy=12.1), sp.rounded(3.5, 1.95, 0.45, cy=12.1), -0.15, 0.3, m["brass"], root, 0.1)
    flap = stage.empty("Hatch", root)
    flap.location = (0, 13.07, 0.05)
    sp.plate("Hatch", [sp.rounded(3.42, 1.9, 0.42, cy=-0.97)], -0.12, 0.08, m["satin"], flap, 0.04, 2)
    words("SELF-CONTROL", 0.62, m["ink"], root, (0, 10.2, 0.0), 0.008, space=1.04, bold=0.01)
    arm = stage.empty("Finger", root)
    arm.location = HINGE
    ring = lambda a: Vector((0, REACH_R * sin(a), REACH_R * cos(a)))  # noqa: E731
    path = [ring(radians(a)) for a in np.linspace(2, 100, 60)]
    sp.tubes("Finger", [path], 0.40, m["brass"], arm, 28)
    for a in (34, 66):
        sp.tubes("Knuckle", [[ring(radians(a + d)) for d in np.linspace(-3.2, 3.2, 8)]], 0.55, m["satin"], arm, 28)
    sp.tubes("Finger cuff", [[ring(radians(a)) for a in np.linspace(7, 15, 8)]], 0.52, m["satin"], arm, 28)
    ball("Fingertip", 0.60, m["rubber"], arm, ring(radians(3)))
    return flap, arm


def phone(scene, m, root):
    base = stage.empty("Phone", root)
    base.location, base.rotation_euler.x = SCREEN_AT, LEAN
    sp.plate("Phone body", [sp.rounded(16.4, 8.0, 1.25)], -0.82, -0.02, m["phone"], base, 0.16, 4)
    sp.plate("Phone glass", [sp.rounded(16.1, 7.7, 1.1)], -0.06, 0.0, m["black"], base, 0.02, 2)
    layers = []
    for i in range(7):
        im = bpy.data.images.load(str(HOME / f"assets/screen-{i}.png"))
        im.colorspace_settings.name = "Non-Color"
        a = np.empty(im.size[0] * im.size[1] * 4, np.float32)
        im.pixels.foreach_get(a)
        shades, where = np.unique(np.round(a.reshape(-1, 4)[:, :3] * 255), axis=0, return_inverse=True)
        lit = stage.inverse_view(scene, shades[None] / 255 * 0.95)[0]  # a flat drawing has few colours
        layers.append(stage.to_image(f"Screen {i}", lit[where.ravel()].reshape(im.size[1], im.size[0], 3)[::-1]))
    mat, focus, gain = stage.picture_material("Screen", layers, base=(0.003, 0.002, 0.002), rough=0.05, film=0, metal=0)
    note(mat, specular=0.12)
    stage.quad("Screen", 15.2, 15.2 * 496 / 1040, mat, base, z=0.012)
    light = stage.softbox("Screen light", (0, 6.4, 7.0), (14, 6), 1, (1.0, 0.86, 0.68), (0, 14, 40))
    light.visible_glossy = False
    dock = [(-1, 0.02), (9.4, 0.02), (9.9, 0.4), (9.9, 1.1), (9.4, 1.55), (6.95, 1.9), (6.6, 2.7), (6.2, 2.75), (6.0, 2.2), (4.9, 2.1), (2.2, 5.5), (-1, 5.5)]
    bake(sp.plate("Dock", [dock], -9.3, 9.3, m["ox"], root, 0.22, 4), Matrix.Rotation(-pi / 2, 4, "Y"))
    return focus, gain, light


# ---------------------------------------------------------------- flying things


class Flight:
    """Two analytic hops and a stop, flat on the table. No simulation, so any frame stands alone."""

    G = 330.0

    def __init__(self, rng, obj, start, leave, land, up, half, yaw, flips):
        self.obj, self.p0, self.t0 = obj, Vector(start), leave
        self.half, self.land = half, Vector((land[0], half, land[1]))
        self.vy = up
        drop = self.p0.y - half
        self.t1 = (up + (up * up + 2 * self.G * drop) ** 0.5) / self.G
        self.t2 = rng.uniform(0.16, 0.26)
        self.first = self.land - Vector((self.land.x - self.p0.x, 0, self.land.z - self.p0.z)).normalized() * rng.uniform(1.2, 2.6)
        self.flat = Quaternion((0, 1, 0), yaw) @ Quaternion((1, 0, 0), -pi / 2)
        self.axis = Vector(rng.normal(size=3)).normalized()
        self.turns = flips * 2 * pi

    def at(self, t):
        s = t - self.t0
        k = min(1.0, max(0.0, s / (self.t1 + self.t2)))
        left = (1 - k) ** 1.35
        q = Quaternion(self.axis, self.turns * left) @ self.flat
        if s < self.t1:
            p = self.p0.lerp(self.first, max(0, s) / self.t1)
            p.y = self.p0.y + self.vy * s - self.G * s * s / 2
        else:
            u = min(1.0, (s - self.t1) / self.t2)
            p = self.first.lerp(self.land, 1 - (1 - u) ** 2)
            p.y = self.half + self.G / 2 * self.t2**2 * u * (1 - u) * 1.0
        # tumbling tiles need room for their longest side until they lie flat
        return p, q


def burst(rng, tiles, shutter):
    """Where every message ends up: around the phone, never on it, never on each other."""
    spots, out = [(3.6, 15.8)], []

    def free():
        for _ in range(4000):
            p = (rng.uniform(-22, 22), rng.uniform(-6, 29))
            if (abs(p[0]) < 13.2 and p[1] < 13.4) or (abs(p[0]) < 19.6 and p[1] < 2.5):
                continue
            if all(abs(p[0] - q[0]) > 5.6 or abs(p[1] - q[1]) > 2.5 for q in spots):
                spots.append(p)
                return p
        raise RuntimeError("no room on the table")

    out.append(Flight(rng, shutter, (0, MID, 0.4), story.BURST, (-14.2, 19.5), 58, 0.13, 0.35, 1.5))
    spots.append((-14.2, 19.5)), spots.append((-14.2, 17.0)), spots.append((-14.2, 22.0))
    for i, (o, w) in enumerate(tiles):
        late = i == len(tiles) - 1
        leave = story.STRAGGLER if late else story.BURST + 0.03 + 0.95 * (i / 32) ** 1.25 + rng.uniform(0, 0.03)
        spot = (3.6, 15.8) if late else free()
        out.append(Flight(rng, o, (rng.uniform(-0.8, 0.8), MID + rng.uniform(-3, 3), -1.2), leave, spot, 14 if late else rng.uniform(70, 150), 0.2, rng.uniform(-0.5, 0.5), 1 if late else rng.choice([1, 2, 2, 3])))
    for i, f in enumerate(out):  # the score plays every landing
        print(f"HIT {f.t0 + f.t1:.3f} {f.land.x / 19:.2f} {1.0 if i == 0 else 0.5}", flush=True)
        print(f"HIT {f.t0 + f.t1 + f.t2:.3f} {f.land.x / 19:.2f} 0.2", flush=True)
    return out


# ---------------------------------------------------------------- assembly


def room(scene, m):
    """One sheet of warm paper, curved up behind the machine, in evening light."""
    prof = [(-140, 0), (70, 0)]
    pts = [(z, 0.0) for z in (160, 60, 0, -30)] + [(-30 - 45 * sin(a), 45 - 45 * cos(a)) for a in np.linspace(0.05, pi / 2, 24)] + [(-75, 190)]
    mesh = bpy.data.meshes.new("Sweep")
    v = [(x, y, z) for z, y in pts for x in (-220, 220)]
    mesh.from_pydata(v, [], [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(pts) - 1)])
    sp.link("Sweep", mesh, m["cloth"], None, 0)
    stage.backdrop(scene.world, (-0.3, 0.35, -1.0), inner=(0.085, 0.036, 0.024), mid=(0.036, 0.016, 0.015), outer=(0.014, 0.009, 0.012))
    box = stage.softbox
    bars = [((x, 0, 0), (1.6, 60, 1), 0) for x in (-21, 0, 21)] + [((0, y, 0), (42, 1.6, 1), 0) for y in (-29, -8, 29)]
    bars += [((x, 0, 0), (70, 220, 1), 0) for x in (-56, 56)] + [((0, y, 0), (42, 80, 1), 0) for y in (-69, 69)]
    window = sp.blocks("Window", bars, m["dark"], None, 0)
    window.location, window.rotation_euler, window.scale = (-94, 101.6, 98.6), (0, radians(-36), 0), (0.36,) * 3
    return dict(
        sun=box("Low sun", (-124, 112, 142), (1.6, 1.6), 7.5e5, (1.0, 0.50, 0.20), (26, 60, -75), feather=0),
        key=box("Evening window", (-62, 66, 58), (40, 58), 1.02e5, (1.0, 0.72, 0.43), (0, 20, 0)),
        fill=box("Dusk fill", (74, 44, 44), (50, 70), 1.05e4, (0.72, 0.62, 0.86), (0, 20, 0)),
        front=box("Paper bounce", (10, 34, 96), (60, 40), 0.75e4, (1.0, 0.84, 0.70), (0, 22, 0)),
        rim=box("Rim", (34, 70, -40), (50, 26), 4.6e4, (1.0, 0.60, 0.33), (0, 30, -8)),
        wall=box("Wall pool", (-34, 58, -34), (30, 30), 1.5e4, (1.0, 0.50, 0.26), (-6, 36, -75)),
    )


class Machine:
    def __init__(self, scene, seed=11):
        rng = np.random.default_rng(seed)
        stage.finish(scene, exposure=0.05, bloom=0.10, threshold=1.5, size=0.4, vignette=0.26, grain=0.008)
        m = self.m = materials()
        self.lights = room(scene, m)
        self.power = {k: o.data.energy for k, o in self.lights.items()}
        self.root = root = stage.empty("Machine")
        holes = [sp.rounded(23.8, 8.0, 1.0, cy=DRUM_Y), sp.circle(4.2, 120, -SIDE, MID), sp.circle(4.2, 120, SIDE, MID), sp.rounded(6.9, 9.7, 0.8, cy=MID), sp.rounded(3.7, 2.15, 0.5, cy=12.1)]
        sp.plate("Fascia", [sp.rounded(33, TOP - 0.6, 2.8, cy=TOP / 2 + 0.3), *holes], -0.6, 0.0, m["ivory"], root, 0.10, 3)
        frame("Shell", sp.rounded(34.2, TOP, 3.4, cy=TOP / 2), sp.rounded(32.4, TOP - 1.4, 2.6, cy=TOP / 2), -23.5, 0.25, m["ox"], root, 0.35)
        sp.plate("Back", [sp.rounded(33, TOP - 1, 2.8, cy=TOP / 2)], -23.6, -23.2, m["ox"], root, 0.1, 2)
        for x in (-15.0, 15.0):
            for y in (2.2, 25.6, 39.6):
                screw(m, root, (x, y, 0.0), 0.36, x * y)
        for x, label in ((-SIDE, "THEIR PROFILE"), (0, "OLD CHATS"), (SIDE, "OUR SONG")):
            words(label, 0.74, m["ink"], root, (x, 25.05, 0.0), 0.008, space=1.05, bold=0.012)
        self.wheels, self.plate = counter(m, root)
        self.blades, self.face = iris(m, root)
        self.shutter = archive(m, root)
        self.record, self.hand = song(m, root)
        self.heart, self.core, self.heart_light = heart(m, root)
        self.weights, self.bell = governor(m, root), bell(m, root)
        self.flap, self.arm = hatch(m, root)
        self.focus, self.gain, self.phone_light = phone(scene, m, root)
        self.lamps = []
        for x, done, lost in ((-SIDE, story.CLOSE_EYE + 0.5, story.EYE_OPENS), (SIDE, story.SETTLE_SONG + 0.9, story.OUCH)):
            mat, level = stage.glow_material(f"Lamp {x}", (1.0, 0.24, 0.012), 0.0)
            note(mat, color=[0.50, 0.16, 0.03], coat=1.0, roughness=0.3)
            cup = sp.lathe("Lamp cup", [(0.62, 0), (0.62, 0.22), (0.5, 0.3), (0.42, 0.2)], m["brass"], root, 48, closed=False)
            cup.location = (x, 12.4, 0)
            ball("Lamp", 0.44, mat, root, (x, 12.4, 0.12))
            self.lamps.append((level, done, lost))
        self.tiles = [tile(m, *t) for t in [*TALK, *TALK[:-4]]]  # the second set waits inside
        self.flights = burst(rng, self.tiles, self.shutter)
        wire = [(0.85 * cos(a), 0.85 * sin(a), a * 0.17) for a in np.linspace(0, 2 * pi * 9, 260)]
        self.spring = stage.empty("Spring", root)
        self.spring.location = (2.0, 15.4, -1.0)
        self.coil = sp.tubes("Spring", [wire], 0.10, m["steel"], self.spring, 8)
        self.rail = Matrix()

    def pose(self, f, t):
        s = story
        dx, dy, dz, roll = s.shake(t)
        key(f, self.root, "location", (dx, dy, dz))
        key(f, self.root, "rotation_euler", (0, 0, radians(roll)))
        for o, v in zip(self.wheels, s.drums(t)):
            key(f, o, "rotation_euler", (radians(36 * v), 0, 0))
        key(f, self.plate, "rotation_euler", (0, 0, radians(s.sign(t))))
        for arm in self.blades:
            key(f, arm, "rotation_euler", (0, 0, -radians(1.0 + 57 * s.eye(t))))
        key(f, self.hand, "rotation_euler", (0, 0, -radians(76 * s.needle(t))))
        key(f, self.record, "rotation_euler", (0, 0, -s.spin(t, 2.1)))
        key(f, self.weights, "rotation_euler", (0, s.spin(t, 4.2), 0))
        glow = s.heart(t)
        dial(f, self.core, 0.02 + 1.9 * max(0, glow - 0.02) ** 1.6)
        key(f, self.heart, "scale", (1 + 0.07 * max(0, glow - 0.35),) * 3)
        key(f, self.heart_light.data, "energy", 60 + 1.5e4 * max(0, glow - 0.30) ** 1.3)
        key(f, self.bell, "rotation_euler", (0, 0, radians(5) * s.ring(t, s.ZERO + 0.02, 7, 2.2)))
        key(f, self.flap, "rotation_euler", (-radians(118 * s.lid(t)), 0, 0))
        key(f, self.arm, "rotation_euler", (radians(104 * (s.finger(t) - 1)), 0, 0))
        dial(f, self.focus, s.screen(t))
        dial(f, self.gain, 0.55 + 0.45 * s.span(t, s.HEY, s.HEY + 0.05))
        lit = s.span(t, s.HEY, s.HEY + 0.12)
        key(f, self.phone_light.data, "energy", 1 + 1900 * lit * (1 if t < s.TAP else 0.45))
        for level, done, lost in self.lamps:
            dial(f, level, 1.15 * s.lamp(t, done, lost))
        wild = s.span(t, s.EYE_OPENS, s.EYE_OPENS + 0.1)
        dial(f, self.face[0], 0.30 + 0.35 * wild)
        dial(f, self.face[1], 0.75 + 0.75 * wild)
        hush = 1 - 0.42 * s.ease(s.span(t, s.HEY + 0.05, s.HEY + 0.6)) * (1 - s.ease(s.span(t, s.FALL, s.FALL + 0.4)))  # the room holds its breath
        red, dim = s.alarm(t), hush - 0.38 * s.ease(s.span(t, s.FALL, s.FALL + 0.5)) * (1 - 0.7 * s.ease(s.span(t, s.ZERO, s.ZERO + 1.2)))
        for name, o in self.lights.items():
            key(f, o.data, "energy", self.power[name] * dim)
        cool = np.array((0.72, 0.62, 0.86)) * (1 - red) + np.array((1.0, 0.10, 0.07)) * red
        key(f, self.lights["fill"].data, "color", tuple(cool))
        key(f, self.lights["fill"].data, "energy", self.power["fill"] * (dim + 3.0 * red))
        self.messages(f, t)
        out = s.span(t, s.BURST, s.BURST + 0.12)
        key(f, self.coil, "hide_render", bool(t < s.BURST or s.ENDING == "quiet"))
        wob = s.ring(t, s.BURST, 2.6, 1.1)
        key(f, self.spring, "scale", (1, 1, max(0.05, 0.62 * out * (1 + 0.45 * wob))))
        key(f, self.spring, "rotation_euler", (radians(24 + 16 * s.ring(t, s.BURST, 2.1, 0.9)), radians(20 * s.ring(t, s.BURST + 0.1, 1.7, 0.9) + 14), 0))

    def messages(self, f, t):
        s = story
        for i, (o, w) in enumerate(self.tiles):
            o.rotation_mode = "QUATERNION"
            flight = self.flights[i + 1]
            if t < flight.t0:
                y = 12.2 + (2.32 * i + s.belt(t)) % (2.32 * len(TALK))
                mine = TALK[i % len(TALK)][1]
                p, q = Vector(((1 if mine else -1) * (3.05 - w / 2), y, -1.25)), Quaternion()
                shown = i < len(TALK) and y < 25.8 and t < s.BURST
            else:
                (p, q), shown = flight.at(t), s.ENDING != "quiet"
            key(f, o, "location", p), key(f, o, "rotation_quaternion", q)
            for part in o.children:
                key(f, part, "hide_render", not bool(shown))
        self.shutter.rotation_mode = "QUATERNION"
        if t < s.BURST or s.ENDING == "quiet":
            d = s.door(t)
            p, q = Vector((0, MID + 9.6 * (1 - d), -0.42)), Quaternion()
        else:
            p, q = self.flights[0].at(t)
        key(f, self.shutter, "location", p), key(f, self.shutter, "rotation_quaternion", q)
        for part in self.shutter.children:
            key(f, part, "hide_render", bool((t < s.BURST or s.ENDING == "quiet") and d < 0.02))
