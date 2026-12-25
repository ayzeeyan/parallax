"""Mesh builders shared by every part. Units are millimetres."""

from math import cos, pi, radians, sin

import bmesh
import bpy


def link(name, mesh, mats, parent=None, angle=28):
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    for m in mats if isinstance(mats, (list, tuple)) else [mats]:
        mesh.materials.append(m)
    mesh.shade_smooth()
    if angle:
        mesh.set_sharp_from_angle(angle=radians(angle))
    obj.parent = parent
    return obj


def lathe(name, profile, mats, parent=None, sides=160, closed=True, angle=28):
    """Revolve (radius, z[, material index]) points. Zero radius collapses to one pole."""
    bm = bmesh.new()
    rings = []
    for point in profile:
        r, z = point[:2]
        if r < 1e-6:
            rings.append([bm.verts.new((0, 0, z))])
        else:
            rings.append(
                [bm.verts.new((r * cos(2 * pi * i / sides), r * sin(2 * pi * i / sides), z)) for i in range(sides)]
            )
    pairs = list(zip(range(len(rings)), range(1, len(rings))))
    if closed and len(rings[0]) > 1:
        pairs.append((len(rings) - 1, 0))
    for a, b in pairs:
        lo, hi = rings[a], rings[b]
        index = profile[a][2] if len(profile[a]) > 2 else 0
        for i in range(sides):
            j = (i + 1) % sides
            quad = [lo[i % len(lo)], lo[j % len(lo)], hi[j % len(hi)], hi[i % len(hi)]]
            quad = list(dict.fromkeys(quad))
            if len(quad) > 2:
                bm.faces.new(quad).material_index = index
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    return link(name, mesh, mats, parent, angle)


def rounded(w, h, r, steps=20, cx=0, cy=0):
    """Continuous-corner rectangle outline (superellipse corners)."""
    path = []
    for i, (x, y) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        for j in range(steps + 1):
            a = (i + j / steps) * pi / 2
            c, s = cos(a), sin(a)
            e = 2 / 2.35
            path.append(
                (
                    cx + (w / 2 - r) * x + r * (abs(c) ** e) * (1 if c > 0 else -1),
                    cy + (h / 2 - r) * y + r * (abs(s) ** e) * (1 if s > 0 else -1),
                )
            )
    return path


def circle(r, sides=160, cx=0, cy=0):
    return [(cx + r * cos(2 * pi * i / sides), cy + r * sin(2 * pi * i / sides)) for i in range(sides)]


def plate(name, outlines, z0, z1, mats, parent=None, bevel=0.1, segments=4):
    """Filled outline with holes, finished top and bottom with a real edge radius."""
    curve = bpy.data.curves.new(name, "CURVE")
    curve.dimensions, curve.fill_mode = "2D", "BOTH"
    curve.extrude = (z1 - z0) / 2 - bevel
    curve.bevel_depth, curve.bevel_resolution, curve.offset = bevel, segments, -bevel
    for path in outlines:
        sp = curve.splines.new("POLY")
        sp.points.add(len(path) - 1)
        sp.points.foreach_set("co", [c for x, y in path for c in (x, y, 0, 1)])
        sp.use_cyclic_u = True
    temp = bpy.data.objects.new(name, curve)
    bpy.context.collection.objects.link(temp)
    mesh = bpy.data.meshes.new_from_object(temp.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(temp)
    mesh.transform(__import__("mathutils").Matrix.Translation((0, 0, (z0 + z1) / 2)))
    mesh.materials.clear()
    return link(name, mesh, mats, parent)


def tubes(name, paths, radius, mat, parent=None, sides=8):
    """Many round wires as one mesh. Rings face each path's local direction."""
    from mathutils import Vector

    verts, faces = [], []
    for path in paths:
        pts = [Vector(p) for p in path]
        side = None
        base = len(verts)
        for i, p in enumerate(pts):
            d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
            ref = side if side is not None else (Vector((0, 0, 1)) if abs(d.z) < 0.8 else Vector((1, 0, 0)))
            a = (ref - d * ref.dot(d)).normalized()
            side, b = a, d.cross(a)
            verts += [p + radius * (a * cos(2 * pi * k / sides) + b * sin(2 * pi * k / sides)) for k in range(sides)]
        for i in range(len(pts) - 1):
            for k in range(sides):
                q, n = base + i * sides, (k + 1) % sides
                faces.append((q + k, q + n, q + sides + n, q + sides + k))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    return link(name, mesh, mat, parent, 0)


def blocks(name, items, mats, parent=None, bevel=0.03):
    """Beveled boxes given as (center, size, material index) in one mesh."""
    bm = bmesh.new()
    for center, size, index in items:
        made = bmesh.ops.create_cube(bm, size=1)["verts"]
        for v in made:
            v.co = [c + a * s for c, a, s in zip(center, v.co, size)]
        for f in {f for v in made for f in v.link_faces}:
            f.material_index = index
    if bevel:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=2, affect="EDGES", profile=0.7)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    return link(name, mesh, mats, parent, 35)
