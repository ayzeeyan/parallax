"""Small solid modelling tools. One scene unit represents one millimetre."""

from math import cos, pi, sin, tau

import bpy


def obj(name, data=None, parent=None, pos=(0, 0, 0)):
    o = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(o)
    o.parent = parent
    o.location = pos
    return o


def mesh(name, parent, mat, verts, faces, bevel=0, smooth=False):
    data = bpy.data.meshes.new(name)
    data.from_pydata(verts, [], faces)
    data.materials.append(mat)
    data.update()
    o = obj(name, data, parent)
    if smooth:
        data.polygons.foreach_set("use_smooth", [True] * len(faces))
    if bevel:
        b = o.modifiers.new("Edge break", "BEVEL")
        b.width = bevel
        b.segments = 3
        b.harden_normals = True
        b.angle_limit = 0.45
        o.modifiers.new("Face normals", "WEIGHTED_NORMAL")
    return o


def section(name, parent, mat, loops, bevel=0, smooth=True):
    n = len(loops[0])
    faces = []
    verts = []
    for i, loop in enumerate(loops):
        offset = i * n
        other = ((i + 1) % len(loops)) * n
        verts.extend(loop)
        for j in range(n):
            k = (j + 1) % n
            faces.append((offset + j, offset + k, other + k, other + j))
    return mesh(name, parent, mat, verts, faces, bevel, smooth)


def circle(r, z, n, a0=0):
    return [(r * cos(a0 + tau * i / n), r * sin(a0 + tau * i / n), z) for i in range(n)]


def lathe(parent, mat, profile, bevel=0, n=192, name="Turning"):
    loops = [circle(r, z, n) for r, z in profile]
    return section(name, parent, mat, loops, bevel)


def ring(parent, mat, lo, hi, z, top, bevel=0.012, n=192):
    return lathe(parent, mat, [(lo, z), (hi, z), (hi, top), (lo, top)], bevel, n)


def outline(x, y, r, z, n=12):
    points = []
    for j in range(4):
        dx = x / 2 - r if j in (0, 3) else -x / 2 + r
        dy = y / 2 - r if j in (0, 1) else -y / 2 + r
        for k in range(n):
            a = pi / 2 * (j + k / (n - 1))
            points.append((dx + r * cos(a), dy + r * sin(a), z))
    return points


def frame(parent, mat, outside, inside, z, top, bevel=0.024):
    return section(
        "Frame",
        parent,
        mat,
        [
            outline(*inside, z),
            outline(*outside, z),
            outline(*outside, top),
            outline(*inside, top),
        ],
        bevel,
    )


def box(parent, mat, pos, size, b=0.018, r=None):
    w, d, h = size
    loop = (
        outline(w, d, r, 0)
        if r
        else [
            (-w / 2, -d / 2, 0),
            (w / 2, -d / 2, 0),
            (w / 2, d / 2, 0),
            (-w / 2, d / 2, 0),
        ]
    )
    n = len(loop)
    verts = [(x, y, z) for z in (-h / 2, h / 2) for x, y, _ in loop]
    faces = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    faces += [tuple(reversed(range(n))), tuple(range(n, n * 2))]
    o = mesh("Blank", parent, mat, verts, faces, b, True)
    o.location = pos
    return o


def wire(parent, mat, paths, radius, name="Wire"):
    c = bpy.data.curves.new(name, "CURVE")
    c.dimensions = "3D"
    c.bevel_depth = radius
    c.bevel_resolution = 2
    c.materials.append(mat)
    for path in paths:
        spline = c.splines.new("POLY")
        spline.points.add(len(path) - 1)
        spline.points.foreach_set("co", [v for p in path for v in (*p, 1.0)])
    return obj(name, c, parent)


def radial(parent, mat, r, z, w, d, h, count, b=0, offset=0):
    o = box(parent, mat, (0, 0, 0), (d, w, h), b)
    for j in range(count):
        angle = tau * (j + offset) / count
        item = o if not j else o.copy()
        if j:
            bpy.context.scene.collection.objects.link(item)
        item.location = (r * cos(angle), r * sin(angle), z)
        item.rotation_euler.z = angle


def optic_surface(parent, mat, radius, clear, z, half, front, rear):
    # Sample each polynomial sag out to the transition to the moulded land.
    # Explicit centre vertices keep the refractive volume manifold.
    def face(coeff, sign):
        a, b = coeff
        return [
            (clear * t, z + sign * half + (1 - t * t) * (a + b * t * t))
            for t in (i / 48 for i in range(1, 49))
        ]

    profile = (
        face(rear, -1)
        + [
            (clear + 0.065, z - half - 0.014),
            (radius - 0.065, z - half - 0.014),
            (radius - 0.018, z - half + 0.012),
            (radius, z - half + 0.052),
            (radius, z + half - 0.048),
            (radius - 0.03, z + half - 0.006),
            (radius - 0.07, z + half),
            (clear + 0.06, z + half),
        ]
        + list(reversed(face(front, 1)))
    )
    n = 256
    verts = [(0, 0, z - half + rear[0]), (0, 0, z + half + front[0])]
    faces = []
    for i, (r, height) in enumerate(profile):
        s = len(verts)
        verts.extend(circle(r, height, n))
        for j in range(n):
            k = (j + 1) % n
            if i:
                faces.append((s - n + j, s - n + k, s + k, s + j))
            else:
                faces.append((0, s + k, s + j))
            if i == len(profile) - 1:
                faces.append((1, s + j, s + k))
    return mesh("Moulded asphere", parent, mat, verts, faces, smooth=True)


def leaf(parent, mat, path, width, bottom, top):
    """Sweep a rectangular spring along a planar path."""
    verts, faces = [], []
    for j, (x, y) in enumerate(path):
        a, b = path[max(j - 1, 0)], path[min(j + 1, len(path) - 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        scale = 0.5 * width / (dx * dx + dy * dy) ** 0.5
        for sign, z in ((1, bottom), (-1, bottom), (-1, top), (1, top)):
            verts.append((x + sign * dy * scale, y - sign * dx * scale, z))
        if j:
            for i in range(4):
                s, t = 4 * j + i, 4 * j + (i + 1) % 4
                faces.append((s - 4, s, t, t - 4))
    last = len(verts)
    faces.extend([(0, 1, 2, 3), tuple(reversed(range(last - 4, last)))])
    return mesh("Flexure", parent, mat, verts, faces, 0.009, True)
