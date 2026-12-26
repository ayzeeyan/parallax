"""An original closed-back over-ear headphone with hybrid noise cancelling. Millimetres. Runs inside Blender.

One cup is modelled around the origin. +Z points away from the head and -Z into the ear, Y is up. Parts hang on one
empty each, so the same model is assembled, exploded or cut in half.

From outside to ear: spun disc and vent ring with the outer microphone port, circuit board, magnet, voice coil and
membrane on a baffle, grille with the inner microphone, cushion.
"""

import random
from math import cos, pi, radians, sin

import bmesh
import bpy
import stage
from mathutils import Vector

sh, sp, note, smooth = stage.sh, stage.sp, stage.note, stage.smooth
PARTS = ("shell", "vent", "board", "magnet", "coil", "membrane", "basket", "grille", "pad")
MIC = (0.0, 29.0)  # outer microphone, on the axis of its port
CHIP = (0.0, 4.0)
PAD_FACE = -30.0
SPAN = -210.0  # the other cup sits here


def materials():
    m = {k: v for k, v in stage.opus.materials().items() if k in ("copper", "gold", "cap", "tin", "matte")}
    s = sh.surface
    m["graphite"] = s("Graphite shell", (0.030, 0.032, 0.036), 0, 0.40, grain=0.0016, scale=9)
    m["alu"] = s("Machined aluminium", (0.74, 0.75, 0.77), 1, 0.16)
    m["satin"] = s("Bead blasted aluminium", (0.46, 0.47, 0.49), 1, 0.33, grain=0.002, scale=12)
    m["spun"] = s("Spun graphite aluminium", (0.30, 0.31, 0.33), 1, 0.36, turned=9, grain=0.004)
    note(m["spun"], turned=9, bump=0.0035, noise_scale=0)
    m["vent"] = s("Vent ring", (0.055, 0.057, 0.062), 1, 0.36)
    m["mesh"] = s("Acoustic mesh", (0.010, 0.010, 0.011), 0, 0.75, grain=0.03, scale=6)
    m["leather"] = s("Protein leather", (0.030, 0.028, 0.029), 0, 0.46, grain=0.040, scale=1.7)
    m["thread"] = s("Thread", (0.20, 0.19, 0.18), 0, 0.55)
    m["foam"] = s("Memory foam", (0.105, 0.098, 0.090), 0, 0.85, grain=0.10, scale=2.2)
    m["rubber"] = s("Gasket", (0.014, 0.014, 0.015), 0, 0.62)
    m["steel"] = s("Pole steel", (0.42, 0.42, 0.43), 1, 0.27, turned=6, grain=0.003)
    note(m["steel"], turned=6, bump=0.003, noise_scale=0)
    m["nickel"] = s("Nickel magnet", (0.70, 0.69, 0.67), 1, 0.13)
    m["film"] = s("Driver film", (0.52, 0.42, 0.33), 1, 0.20)
    note(m["film"], film=0, bump=0)
    m["mask"] = s("Solder mask", (0.0045, 0.012, 0.014), 0, 0.34, coat=0.35)
    m["trace"] = s("Buried trace", (0.018, 0.050, 0.052), 0.4, 0.34)
    m["package"] = s("Chip package", (0.016, 0.017, 0.019), 0, 0.42, grain=0.003, scale=14)
    m["laser"] = s("Laser marking", (0.30, 0.31, 0.32), 0, 0.6)
    m["cut"] = s("Cut plastic", (0.060, 0.065, 0.075), 0, 0.50)
    m["cut_metal"] = s("Cut metal", (0.23, 0.235, 0.25), 1, 0.36, grain=0.002, scale=6)
    return m


# ---------------------------------------------------------------- shapes


def oval(r):
    return r + 7 * smooth((r - 34.3) / 4.7)


def tall(r):
    return r + 7


def soft(points, times=2):
    """Corner cutting on a closed profile. Corners become small radii, points on the axis stay where they are."""
    for _ in range(times):
        out = []
        for i, (r, z) in enumerate(points):
            if r == 0:
                out.append((r, z))
                continue
            for q, w in (points[i - 1], points[(i + 1) % len(points)]):
                out.append((0.75 * r + 0.25 * q, 0.75 * z + 0.25 * w))
        points = out
    return points


def turn(name, profile, mat, parent=None, cut=None, height=None, sides=192, closed=True, warp=None, angle=30, power=2.0):
    """Revolve a (radius, z) profile round the cup axis, circular or oval. cut keeps the far half and caps it."""
    height = height or (lambda r: r)
    a0, count = (pi / 2, sides // 2 + 1) if cut else (0.0, sides)
    e = 2 / power
    bend = lambda v: (abs(v) ** e) * (1 if v >= 0 else -1)  # noqa: E731
    bm, rings = bmesh.new(), []
    for i in range(count):
        a = a0 + 2 * pi * i / sides
        ring = []
        for r, z in profile:
            x, y = (0.0 if cut and i in (0, count - 1) else r * bend(cos(a))), height(r) * bend(sin(a)) if r > 1e-6 else 0.0
            ring.append(bm.verts.new((x, y, z + (warp(r, a, z) if warp else 0))))
        rings.append(ring)
    n = len(profile)
    spans = range(n if closed else n - 1)
    for i in range(count - 1 if cut else count):
        p, q = rings[i], rings[(i + 1) % count]
        for k in spans:
            bm.faces.new((p[k], q[k], q[(k + 1) % n], p[(k + 1) % n]))
    if cut and closed:
        for ring in (rings[0], rings[-1]):
            bm.faces.new([bm.verts.new(v.co) for v in ring]).material_index = 1
    bmesh.ops.remove_doubles(bm, verts=[v for r in rings for v in r if abs(v.co.x) + abs(v.co.y) < 1e-5], dist=1e-4)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    return sp.link(name, mesh, [mat, cut] if cut else mat, parent, angle)


def sweep(name, path, axis, sections, mat, parent=None, angle=35):
    """Carry a closed (across, out) section along a path. axis points across."""
    axis = Vector(axis)
    bm, rings = bmesh.new(), []
    pts = [Vector(p) for p in path]
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        out = axis.cross(d).normalized()
        rings.append([bm.verts.new(p + axis * a + out * b) for a, b in sections(i / (len(pts) - 1))])
    for p, q in zip(rings, rings[1:]):
        for k in range(len(p)):
            j = (k + 1) % len(p)
            bm.faces.new((p[k], q[k], q[j], p[j]))
    bm.faces.new(rings[0]), bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    return sp.link(name, mesh, mat, parent, angle)


def slab(w, h, r):
    return sp.rounded(w, h, min(r, w / 2 - 0.01, h / 2 - 0.01), 5)


def perforated(name, r0, r1, z0, z1, hole, pitch, mat, parent, cut, skip=(), rows=None):
    """Real drilled holes. With a cut, only the far half is made and its edge follows the plane."""
    keep = lambda x, y: (not cut or x < -hole - 0.25) and all((x - a) ** 2 + (y - b) ** 2 > (c + hole + 0.2) ** 2 for a, b, c in skip)  # noqa: E731
    if cut:
        arc = lambda r, s: [(r * cos(a), r * sin(a)) for a in [pi / 2 + pi * i / 96 for i in range(97)][::s]]  # noqa: E731
        outlines = [arc(r1, 1) + (arc(r0, -1) if r0 else [])]
    else:
        outlines = [sp.circle(r1, 192)] + ([sp.circle(r0, 192)] if r0 else [])
    if rows:  # concentric
        for k, r in enumerate(rows):
            n = int(2 * pi * r / pitch)
            for i in range(n):
                a = 2 * pi * (i + 0.5 * (k % 2)) / n
                if keep(r * cos(a), r * sin(a)):
                    outlines.append(sp.circle(hole, 28, r * cos(a), r * sin(a)))
    else:  # hexagonal
        n = int(r1 / pitch) + 2
        for j in range(-n - 2, n + 3):
            for i in range(-n, n + 1):
                x, y = (i + 0.5 * (j % 2)) * pitch, j * pitch * 0.866
                if x * x + y * y < (r1 - hole - 1.2) ** 2 and keep(x, y):
                    outlines.append(sp.circle(hole, 22, x, y))
    if not cut:
        outlines += [sp.circle(c, 40, a, b) for a, b, c in skip]
    return sp.plate(name, outlines, z0, z1, mat, parent, 0.09, 1)


# ---------------------------------------------------------------- one cup


def cup(m, cut=False, seed=7, board=True):
    """Returns one empty per part, plus the shape keys and points the scenes animate."""
    root = stage.empty("Cup")
    rig = {name: stage.empty("Cup " + name, root) for name in PARTS}
    plastic, metal = (m["cut"], m["cut_metal"]) if cut else (None, None)
    foam = m["foam"] if cut else None

    # Shell, chamfered ring, spun disc and drilled vent.
    shell = rig["shell"]
    turn("Shell", soft([(38.2, -1.2), (39.0, 0), (39.6, 6), (39.0, 12), (37.4, 16.4), (35.2, 19.2), (33.4, 20.2), (32.4, 20.2), (32.4, 18.4),
                        (33.4, 18.0), (35.2, 15.6), (36.7, 11.5), (37.3, 6), (36.9, 0), (36.6, -1.2)], 3), m["graphite"], shell, plastic, oval, 256)  # fmt: skip
    turn("Chamfer ring", soft([(32.0, 18.6), (32.0, 21.0), (32.7, 21.9), (33.5, 21.9), (34.5, 20.9), (34.5, 19.4), (33.6, 18.6)], 2), m["alu"], shell, metal, sides=256)
    turn("Spun disc", soft([(0, 19.9), (13, 20.2), (21, 20.9), (24.3, 21.9), (25.4, 22.2), (25.9, 21.6), (25.9, 19.6), (25.0, 18.8), (0, 18.4)], 3), m["spun"], shell, metal, sides=256)
    turn("Disc edge", soft([(25.7, 19.2), (25.7, 21.9), (26.05, 22.2), (26.5, 21.9), (26.5, 19.2)], 2), m["alu"], shell, metal, sides=256)
    perforated("Vent ring", 26.4, 32.1, 19.5, 20.3, 0.50, 1.52, m["vent"], rig["vent"], cut, [(*MIC, 2.55)], (27.35, 28.65, 29.95, 31.25))
    if cut:
        turn("Vent cloth", [(26, 18.7), (32.3, 18.7), (32.3, 19.1), (26, 19.1)], m["mesh"], rig["vent"], plastic)
    else:
        sp.plate("Vent cloth", [sp.circle(32.3, 128), sp.circle(26, 128), sp.circle(2.5, 40, *MIC)], 18.7, 19.1, m["mesh"], rig["vent"], 0.02, 1)
    port = stage.empty("Port", rig["vent"])
    port.location = (*MIC, 0)
    turn("Port bushing", soft([(1.55, 17.9), (1.55, 20.1), (1.95, 20.75), (2.45, 20.75), (2.75, 20.3), (2.6, 19.6), (2.45, 17.9)], 2), m["alu"], port, metal, sides=128)

    # Circuit board with the outer microphone, processor and small parts.
    b = rig["board"]
    if cut:
        turn("Board", soft([(0, 11.2), (31, 11.2), (31, 12.4), (0, 12.4)], 1), m["mask"], b, plastic)
    else:
        sp.plate("Board", [sp.circle(31.2, 160), *(sp.circle(1.2, 24, 28 * cos(a), 28 * sin(a)) for a in (0.62, 2.52, 3.76, 5.66))], 11.2, 12.4, m["mask"], b, 0.08, 2)
    can = stage.empty("Outer microphone", b)
    can.location = (*MIC, 0)
    turn("Microphone boot", soft([(2.35, 12.4), (2.35, 17.7), (3.2, 17.7), (3.5, 16.8), (3.5, 12.4)], 2), m["rubber"], can, plastic, sides=96)
    turn("Microphone can", soft([(1.95, 12.4), (1.95, 17.0), (1.7, 17.3), (1.7, 17.55), (2.3, 17.55), (2.3, 12.4)], 1), m["gold"], can, metal, sides=96)
    ripple = lambda r, a, z: 0.035 * cos(r * 9.0) * smooth((r - 0.45) / 0.2)  # noqa: E731
    skin = turn("Microphone diaphragm", [(0.02 + 1.90 * i / 40, 16.9) for i in range(41)], m["gold"], can, m["gold"] if cut else None, sides=96, closed=False, warp=ripple)
    flex(skin, lambda r: 1 - smooth(r / 1.85), "drum")
    turn("Microphone back plate", [(0, 15.2), (1.95, 15.2), (1.95, 15.6), (0, 15.6)], m["tin"], can, metal, sides=64)
    if board:
        parts_on_board(m, b, cut, seed)

    # Motor.
    turn("Yoke", soft([(0, 8.9), (12.4, 8.9), (12.4, 2.3), (11.3, 2.3), (11.3, 7.7), (0, 7.7)], 3), m["steel"], rig["magnet"], metal)
    turn("Magnet", soft([(0, 7.6), (9.0, 7.6), (9.0, 3.3), (0, 3.3)], 3), m["nickel"], rig["magnet"], metal)
    turn("Pole piece", soft([(0, 3.25), (9.4, 3.25), (9.4, 1.9), (0, 1.9)], 3), m["steel"], rig["magnet"], metal)
    turns = 15
    coil = [(9.85, 0.1), (9.85, 5.2)]
    for i in range(turns):
        z = 5.05 - 0.33 * i
        coil += [(10.45 + 0.17 * cos(a), z + 0.165 * sin(a)) for a in (pi / 2, pi / 4, 0, -pi / 4)]
    turn("Voice coil", coil, m["copper"], rig["coil"], m["copper"] if cut else None, sides=160, angle=80)

    # Membrane: a dome over the coil and a corrugated surround, one sheet.
    dome = [(10.0 * i / 24, -0.35 - 2.3 * (1 - (i / 24) ** 2)) for i in range(25)]
    roll = [(10.0 + 10.4 * i / 36, -0.35 - 1.5 * sin(pi * i / 36) ** 0.8) for i in range(1, 37)]
    ribs = lambda r, a, z: 0.16 * smooth((r - 11.2) / 2.5) * smooth((19.6 - r) / 2.5) * sin(a * 40 + 2.2 * (r - 15))  # noqa: E731
    sheet = [*dome, *roll]
    skin = turn("Membrane", [*sheet, *((r, z + 0.13) for r, z in reversed(sheet))], m["film"], rig["membrane"], m["film"] if cut else None, sides=640, warp=ribs)
    flex(skin, lambda r: 1 - smooth((r - 10.3) / 9.6), "drive")
    turn("Membrane rim", soft([(20.2, -0.9), (20.2, 0.5), (22.0, 0.5), (22.0, -0.9)], 2), m["satin"], rig["membrane"], metal)

    # Basket and baffle.
    k = rig["basket"]
    turn("Basket", soft([(22.0, 0.6), (22.0, 2.0), (16.6, 7.0), (12.5, 7.6), (12.5, 6.5), (15.8, 5.9), (20.4, 1.6), (20.4, 0.6)], 2), m["satin"], rig["magnet"], metal)
    turn("Baffle", soft([(22.2, -1.6), (22.2, 0.4), (36.3, 0.4), (36.3, -1.6)], 2), m["graphite"], k, plastic, tall)
    for a in (0.7, 2.44, 3.84, 5.58):
        if not cut or cos(a) < -0.1:
            screw(m, k, (30.5 * cos(a), 36 * sin(a), 0.4), 1.7)

    # Grille over the driver, with the inner microphone facing the ear.
    g = rig["grille"]
    perforated("Grille", 0, 22.6, -6.0, -5.2, 0.85, 2.35, m["vent"], g, cut, [(0, -15.2, 1.6)])
    turn("Grille skirt", soft([(22.3, -6.3), (22.3, -4.9), (24.6, -1.6), (26.5, -1.6), (23.8, -6.0), (23.0, -6.6)], 2), m["satin"], g, metal)
    inner = stage.empty("Inner microphone", g)
    inner.location = (0, -15.2, 0)
    turn("Inner microphone can", soft([(0.75, -7.2), (0.75, -6.9), (1.5, -6.7), (1.5, -4.4), (2.0, -4.4), (2.0, -7.2)], 1), m["gold"], inner, metal, sides=64)
    turn("Inner microphone face", [(0, -6.6), (1.55, -6.6)], m["matte"], inner, m["matte"] if cut else None, sides=48, closed=False)

    # Cushion.
    outer = soft([(29.0, -1.7), (27.0, -5), (26.2, -12), (26.4, -21), (28.2, -27.5), (32, -30.4), (36.6, -30.2), (40.4, -26.6), (41.6, -18.5), (41.2, -8), (39.4, -1.7)], 3)
    cx, cz = 33.7, -16.0
    if cut:
        shrink = [(r + (cx - r) * 0.13, z + (cz - z) * 0.075) for r, z in outer]
        turn("Cushion foam", shrink, m["foam"], rig["pad"], foam, tall, 192)
        half = len(outer)
        ring = turn("Cushion cover", outer, m["leather"], rig["pad"], None, tall, 192)
        bm = bmesh.new()  # open skin, cut by the same plane
        bm.from_mesh(ring.data)
        bmesh.ops.bisect_plane(bm, geom=[*bm.verts, *bm.edges, *bm.faces], plane_co=(0, 0, 0), plane_no=(1, 0, 0), clear_outer=True)
        bm.to_mesh(ring.data)
        bm.free()
        for s in (1, -1):  # the visible thickness of the cover
            edge = [Vector((0.02, s * tall(r), z)) for r, z in outer]
            inside = [Vector((0.02, s * tall(r), z)) for r, z in shrink]
            mesh = bpy.data.meshes.new("Cover edge")
            mesh.from_pydata([*edge, *inside], [], [(i, (i + 1) % half, half + (i + 1) % half, half + i) for i in range(half)])
            sp.link("Cover edge", mesh, m["leather"], rig["pad"], 0)
    else:
        turn("Cushion", outer, m["leather"], rig["pad"], None, tall, 256)
        stitches = []
        for i in range(150):
            a = 2 * pi * i / 150
            seam = lambda q, r=28.35, z=-27.95: (r * cos(q), (r + 7) * sin(q), z)  # noqa: E731
            stitches.append([seam(a), seam(a + 0.011), seam(a + 0.022), seam(a + 0.030)])
        sp.tubes("Stitching", stitches, 0.20, m["thread"], rig["pad"], 6)
    return dict(root=root, **rig)


def flex(obj, weight, key):
    """A shape key that moves the skin one millimetre along the axis, held at its rim."""
    obj.shape_key_add(name="Basis")
    k = obj.shape_key_add(name=key)
    k.slider_min, k.slider_max = -10, 10
    for v, p in zip(obj.data.vertices, k.data):
        p.co.z += weight((v.co.x**2 + v.co.y**2) ** 0.5)


def screw(m, parent, at, r=1.5):
    e = stage.empty("Screw", parent)
    e.location = at
    turn("Screw head", soft([(0, 0.55), (r * 0.42, 0.55), (r * 0.5, 0.9), (r * 0.9, 0.8), (r, 0.3), (r, 0), (0, 0)], 2), m["satin"], e, sides=40)


def parts_on_board(m, b, cut, seed):
    rng = random.Random(seed)
    top, (cx, cy) = 12.4, CHIP
    legs = [((cx + s * 5.35, cy - 4 + 0.8 * i, top + 0.12), (0.9, 0.36, 0.24), 0) for i in range(11) for s in (-1, 1)]
    legs += [((cx - 4 + 0.8 * i, cy + s * 5.35, top + 0.12), (0.36, 0.9, 0.24), 0) for i in range(11) for s in (-1, 1)]
    if cut:
        legs = [k for k in legs if k[0][0] < -0.4]
        sp.blocks("Processor", [((-2.55, cy, top + 0.75), (5.1, 10.2, 1.3), 0)], m["package"], b, 0.12)
    else:
        sp.blocks("Processor", [((cx, cy, top + 0.75), (10.2, 10.2, 1.3), 0)], m["package"], b, 0.16)
        for text, size, x, y in (("PLX 180", 1.75, -3.6, 0.35), ("ANTI-PHASE", 0.95, -3.6, -1.25), ("ENGINE", 0.95, -3.6, -2.45)):
            curve = bpy.data.curves.new(text, "FONT")
            curve.body, curve.size, curve.extrude = text, size, 0.004
            o = bpy.data.objects.new(text, curve)
            bpy.context.collection.objects.link(o)
            o.data.materials.append(m["laser"])
            o.location, o.parent = (cx + x, cy + y, top + 1.408), b
        turn("Pin one", [(0, top + 1.41), (0.42, top + 1.41)], m["laser"], b, sides=32, closed=False).location = (cx - 3.9, cy + 3.8, 0)
    sp.blocks("Processor pins", legs, m["gold"], b, 0.05)

    taken, small = [(cx, cy, 7.6), (*MIC, 5.0), (0, 17, 3.2), (0, -14, 3.0)], []
    for _ in range(1500):
        if len(small) > 74:
            break
        a, r = rng.uniform(0, 2 * pi), 28.4 * rng.random() ** 0.5
        x, y, long = r * cos(a), r * sin(a), rng.choice((1.0, 1.0, 1.6, 2.2))
        if any((x - p) ** 2 + (y - q) ** 2 < (d + long * 0.75) ** 2 for p, q, d in taken) or (cut and x > -1.5):
            continue
        if min(abs(a - k) for k in (0.62, 2.52, 3.76, 5.66)) < 0.13 and r > 23:
            continue
        taken.append((x, y, long * 0.95))
        w, h, tall_ = long, long * 0.55, long * 0.42
        flip = rng.random() < 0.5
        size = lambda u, v, t: (v, u, t) if flip else (u, v, t)  # noqa: E731
        step = lambda d: (0, d) if flip else (d, 0)  # noqa: E731
        body = 0 if rng.random() < 0.6 else 2
        small.append(((x, y, top + tall_ / 2), size(w * 0.62, h, tall_), body))
        for s in (-1, 1):
            dx, dy = step(s * w * 0.40)
            small.append(((x + dx, y + dy, top + tall_ / 2), size(w * 0.22, h * 1.02, tall_ * 1.03), 1))
    sp.blocks("Small parts", small, [m["cap"], m["tin"], m["package"]], b, 0.05)

    lines = []
    for i in range(46):  # quiet traces that leave the processor and bend once
        side, k = i % 4, (i // 4) - 5.5
        d, n = ((1, 0), (0, 1), (-1, 0), (0, -1))[side], ((0, 1), (1, 0), (0, 1), (1, 0))[side]
        p = lambda u, v: (cx + d[0] * u + n[0] * v, cy + d[1] * u + n[1] * v, top + 0.005)  # noqa: E731
        reach, spread = rng.uniform(11, 20), 1.0 + 0.10 * rng.random()
        line = [p(5.8, k * 0.8), p(7.2, k * 0.8), p(8.6 + abs(k) * 0.35, k * 1.35 * spread), p(reach, k * 1.35 * spread)]
        line = [q for q in line if q[0] ** 2 + q[1] ** 2 < 28.5**2]
        if len(line) > 2 and not (cut and any(q[0] > -0.4 for q in line)):
            lines.append(line)
    sp.tubes("Traces", lines, 0.13, m["trace"], b, 6)
    if not cut:
        for a in (0.62, 2.52, 3.76, 5.66):
            screw(m, b, (28 * cos(a), 28 * sin(a), top), 1.9)


# ---------------------------------------------------------------- the whole headphone


def fork(m, parent):
    """Yoke that carries a cup on two pivots."""
    path = [(43.2 * cos(a), 52.5 * sin(a) ** 0.92 if a not in (0.0, pi) else 0.0, 8) for a in [pi * i / 72 for i in range(73)]]
    path = [(43.2, -5, 8), *path, (-43.2, -5, 8)]
    sweep("Fork", path, (0, 0, 1), lambda t: slab(6.4, 2.6, 0.9), m["satin"], parent)
    for s in (-1, 1):
        hinge = stage.empty("Hinge", parent)
        hinge.location, hinge.rotation_euler = (s * 40.6, 0, 8), (0, s * pi / 2, 0)
        turn("Pivot", soft([(0, 0), (0, 4.3), (1.1, 4.3), (1.5, 4.0), (3.0, 4.0), (3.4, 3.6), (3.4, 0)], 2), m["alu"], hinge, sides=64)


def band(m, parent):
    mid = SPAN / 2
    arch = lambda t, lift=0.0: (0, 66 + (74 + lift) * abs(sin(pi * t)) ** 0.80, mid + (98 + lift) * (abs(cos(pi * t)) ** 0.86) * (1 if t < 0.5 else -1))  # noqa: E731
    wide = lambda t: 13 + 13 * smooth(min(t, 1 - t) / 0.22)  # noqa: E731
    path = [arch(i / 120) for i in range(121)]
    sweep("Headband", path, (1, 0, 0), lambda t: slab(wide(t), 5.0, 2.4), m["graphite"], parent)
    pad = [arch(0.2 + 0.6 * i / 80, -5.2) for i in range(81)]
    sweep("Headband cushion", pad, (1, 0, 0), lambda t: slab(4 + (wide(0.2 + 0.6 * t) - 5) * smooth(min(t, 1 - t) / 0.05 + 0.25), 1.5 + 7.5 * smooth(min(t, 1 - t) / 0.10), 4.2), m["leather"], parent)
    for z, s in ((mid + 98, 1), (mid - 98, -1)):
        sweep("Slider", [(0, 52, z + s), (0, 60, z + s), (0, 68, z), (0, 76, z - s)], (1, 0, 0), lambda t: slab(9, 2.2, 0.8), m["alu"], parent)
        sweep("Slider sleeve", [(0, 64, z + 0.3 * s), (0, 70, z), (0, 78, z - 1.6 * s)], (1, 0, 0), lambda t: slab(14.5, 6.6, 2.6), m["satin"], parent)


def headphone(m, board=False):
    """Both cups, forks and headband. The first cup is the detailed one and keeps its rig."""
    rig = cup(m, board=board)
    root = stage.empty("Headphone")
    fork(m, root)
    band(m, root)
    other = stage.empty("Other side", root)
    other.location, other.rotation_euler = (0, 0, SPAN), (0, pi, 0)
    bpy.context.view_layer.update()
    for o in [o for o in bpy.data.objects if o.type == "MESH" and (o.name.startswith(("Fork", "Pivot")) or top_parent(o) == rig["root"])]:
        twin = o.copy()
        bpy.context.collection.objects.link(twin)
        twin.parent, twin.matrix_parent_inverse = other, stage.Matrix.Identity(4)
        twin.matrix_local = o.matrix_world
    rig["whole"] = root
    return rig


def top_parent(o):
    while o.parent:
        o = o.parent
    return o


def keys(name):
    """Shape key block of a flexing skin and its owner, for animation."""
    o = bpy.data.objects[name]
    return o.data.shape_keys.key_blocks[1]
