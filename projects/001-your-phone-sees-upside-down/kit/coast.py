"""An original dusk headland with a lighthouse. Units are metres, z up, seen from -y.

The same model is the real place, the subject of the photograph and the tabletop miniature.
"""

from math import cos, pi, sin

import bpy
import numpy as np
from mathutils import Vector
from stage import beam_material, empty, glow_material, note, picture_material, sh, sp, to_image

LAMP = 27.6  # height of the light above the sea
GROUND = 4.2
STOPS = [0.0, 0.05, 0.13, 0.26, 0.46, 0.75, 1.0]
SKY = [(1.45, 0.50, 0.20), (1.25, 0.42, 0.20), (0.74, 0.29, 0.22), (0.30, 0.20, 0.26), (0.085, 0.13, 0.22), (0.024, 0.062, 0.125), (0.012, 0.036, 0.080)]
SUN = -0.30  # direction of the afterglow, as x over y


def noise(rng, w, h, cx, cy, octaves=4):
    out, amp = np.zeros((h, w)), 1.0
    for _ in range(octaves):
        g = rng.random((cy + 2, cx + 2))
        y, x = np.linspace(0, cy, h), np.linspace(0, cx, w)
        j, i = y.astype(int), x.astype(int)
        fy, fx = (y - j)[:, None], (x - i)[None]
        fy, fx = fy * fy * (3 - 2 * fy), fx * fx * (3 - 2 * fx)
        a = g[j][:, i] * (1 - fx) + g[j][:, i + 1] * fx
        b = g[j + 1][:, i] * (1 - fx) + g[j + 1][:, i + 1] * fx
        out += amp * (a * (1 - fy) + b * fy)
        amp, cx, cy = amp / 2, cx * 2, cy * 2
    return out / (2 - 2 * amp)


def paint_sky(seed, w=1600, h=1200):
    """v runs from the horizon (0) to well above the frame (1)."""
    rng = np.random.default_rng(seed)
    v = (1 - (np.arange(h) + 0.5) / h)[:, None] * 1.12 - 0.12
    u = ((np.arange(w) + 0.5) / w)[None] * 2 - 1
    img = np.stack([np.interp(v * 1.55, STOPS, [c[i] for c in SKY]) for i in range(3)], -1) * np.ones((1, w, 1))
    d = np.hypot((u + 0.30) * 1.5, v * 2.2)
    img += np.exp(-d / 0.17)[..., None] * np.array([1.9, 0.72, 0.20])
    bank = noise(rng, w, h, 5, 20, 5)
    wisp = noise(rng, w, h, 5, 44, 4)
    lit = np.clip((bank - 0.52) * 5.0, 0, 1) * np.clip(v * 9, 0, 1) * np.clip((0.70 - v) * 2.4, 0, 1)
    lit = np.clip(lit + 0.45 * np.clip((wisp - 0.58) * 6, 0, 1) * np.clip(v * 6, 0, 1), 0, 1)
    under = np.exp(-np.abs(v) / 0.20)[..., None] * np.array([1.55, 0.46, 0.24]) + np.array([0.045, 0.055, 0.085])
    side = (0.55 + 0.75 * np.exp(-np.abs(u + 0.30) / 0.4))[..., None]
    img = img * (1 - 0.62 * lit[..., None]) + under * side * lit[..., None]
    for _ in range(90):  # first stars, only where the sky is already dark
        x, y = rng.integers(4, w - 4), rng.integers(4, int(h * 0.62))
        img[y : y + 2, x : x + 2] += rng.uniform(0.08, 0.55) * (1 - lit[y, x])
    return img.astype(np.float32)


def world_light(world):
    """The same dusk for reflections and ambient light."""
    world.use_nodes = True
    tree = world.node_tree
    bg = tree.nodes.get("Background")
    where = tree.nodes.new("ShaderNodeTexCoord")
    split = tree.nodes.new("ShaderNodeSeparateXYZ")
    ramp = tree.nodes.new("ShaderNodeValToRGB")
    e = ramp.color_ramp.elements
    rows = [(0.0, (0.020, 0.030, 0.042))] + [(0.02 + 0.9 * s, c) for s, c in zip(STOPS, SKY)]
    e[0].position, e[0].color = rows[0][0], (*rows[0][1], 1)
    e[1].position, e[1].color = rows[-1][0], (*rows[-1][1], 1)
    for s, c in rows[1:-1]:
        e.new(s).color = (*c, 1)
    # The afterglow is on the far side only, so what faces the viewer stays cool.
    dot = tree.nodes.new("ShaderNodeVectorMath")
    dot.operation = "DOT_PRODUCT"
    dot.inputs[1].default_value = Vector((SUN, 1, 0)).normalized()
    warm = tree.nodes.new("ShaderNodeMapRange")
    warm.inputs["From Min"].default_value, warm.inputs["From Max"].default_value = -0.7, 1
    warm.inputs["To Min"].default_value, warm.inputs["To Max"].default_value = 0.16, 1.0
    tree.links.new(where.outputs["Generated"], split.inputs[0])
    tree.links.new(where.outputs["Generated"], dot.inputs[0])
    tree.links.new(split.outputs[2], ramp.inputs[0])
    tree.links.new(dot.outputs["Value"], warm.inputs[0])
    tree.links.new(ramp.outputs[0], bg.inputs[0])
    tree.links.new(warm.outputs[0], bg.inputs[1])


def island(seed, mats, parent, n=300, mini=False):
    rng = np.random.default_rng(seed)
    x, y = np.meshgrid(np.linspace(-26, 40, n), np.linspace(-24, 30, n))
    wide = noise(rng, n, n, 5, 5, 5) - 0.5
    fine = np.abs(noise(rng, n, n, 17, 15, 5) - 0.5) * 2
    if mini:
        r = np.hypot((x - 2.5) / 12.5, y / 9.5)
    else:
        r = np.where(x < 0, np.hypot(x / 13, y / 13), np.hypot(x / 27, y / 14))
    edge = np.clip((1.12 - r - wide * 0.55) / 0.42, 0, 1)
    top = GROUND * (edge * edge * (3 - 2 * edge))
    rough = np.clip(1 - np.abs(edge - 0.45) / 0.5, 0, 1)
    z = top * (1 + 0.10 * wide) - 1.4 + 1.4 * edge + rough * (fine - 0.32) * 4.2
    terrace = np.round(z / 0.85) * 0.85
    z = z * (1 - 0.55 * rough) + terrace * 0.55 * rough
    flat = np.clip(1.4 - np.hypot(x / 6.5, y / 6.5), 0, 1) + np.clip(1.4 - np.hypot((x - 11.5) / 6, (y - 1) / 5), 0, 1)
    flat = np.clip(flat * 2, 0, 1)
    z = z * (1 - flat) + GROUND * flat
    verts = np.stack([x, y, z], -1).reshape(-1, 3)
    i = np.arange((n - 1) * n).reshape(n - 1, n)[:, :-1].ravel()
    faces = np.stack([i, i + 1, i + n + 1, i + n], -1)
    zf = z.ravel()[faces]
    keep = zf.max(1) > (-1.2 if not mini else -0.9)
    faces, zf = faces[keep], zf[keep]
    mesh = bpy.data.meshes.new("Headland")
    mesh.from_pydata(verts.tolist(), [], faces.tolist())
    grass = (np.ptp(zf, axis=1) < 0.20) & (zf.mean(1) > 3.0)
    obj = sp.link("Headland", mesh, mats, parent, 0)
    mesh.polygons.foreach_set("material_index", grass.astype(np.int32))
    return obj


def build(seed, mini=False, stack=None):
    """Returns the root empty and the animated parts. A miniature has no sea or sky.

    Prism indexes picture layers from one shared stack, so every picture material in a scene must
    receive the same list. Pass it as stack, with the painted sky last.
    """
    root = empty("Coast")
    white = sh.surface("Lime wash", (0.78, 0.76, 0.72), 0, 0.55, grain=0.02, scale=2.2)
    red = sh.surface("Signal red", (0.50, 0.028, 0.018), 0, 0.34, coat=0.25)
    iron = sh.surface("Painted iron", (0.030, 0.034, 0.040), 0.3, 0.42)
    rock = sh.surface("Wet basalt", (0.060, 0.052, 0.050), 0, 0.62, grain=0.16, scale=1.5)
    turf = sh.surface("Sea turf", (0.060, 0.075, 0.030), 0, 0.85, grain=0.10, scale=4)
    slate = sh.surface("Slate roof", (0.085, 0.040, 0.034), 0, 0.5, grain=0.05, scale=5)
    stone = sh.surface("Granite", (0.22, 0.21, 0.20), 0, 0.7, grain=0.05, scale=3)
    pane = sh.glass("Lantern glass", 1.5, tint=(1, 0.97, 0.9))
    warm, _ = glow_material("Lit window", (1.0, 0.42, 0.10), 2.6)
    lamp, lamp_level = glow_material("Lamp", (1.0, 0.62, 0.24), 42)

    island(seed, [rock, turf], root, mini=mini)
    g = GROUND
    # Tapered tower with painted bands.
    bands = [(0.0, 4.6, 0), (4.6, 9.2, 1), (9.2, 13.6, 0), (13.6, 17.8, 1), (17.8, 20.2, 0)]
    radius = lambda h: 3.25 - 1.25 * (h / 20.2) ** 0.85 + 0.55 * max(0, 1 - h / 2.4) ** 2  # noqa: E731
    outline = []
    for a, b, k in bands:
        outline += [(radius(h), g + h, k) for h in np.linspace(a, b, 9)[:-1]]
    outline += [(radius(20.2), g + 20.2, 0), (0, g + 20.2, 0)]
    sp.lathe("Tower", outline, [white, red], root, 96, closed=False)
    sp.lathe("Footing", [(4.3, g - 0.6), (4.3, g + 0.35), (3.7, g + 0.55), (3.0, g + 0.55)], stone, root, 64, closed=False)
    sp.lathe("Gallery", [(2.0, g + 19.4), (2.5, g + 20.0), (3.15, g + 20.3), (3.15, g + 20.62), (0, g + 20.62)], [iron], root, 64, closed=False)
    sp.lathe("Lantern base", [(1.75, g + 20.6), (1.75, g + 21.55), (1.85, g + 21.6), (1.85, g + 21.75), (0, g + 21.75)], white, root, 64, closed=False)
    sp.lathe("Lantern glass", [(1.55, g + 21.76), (1.55, g + 25.0), (1.49, g + 25.0), (1.49, g + 21.76)], pane, root, 48)
    sp.lathe("Lantern roof", [(1.95, g + 25.0), (1.98, g + 25.18), (1.62, g + 25.9), (0.95, g + 26.6), (0.30, g + 26.95), (0.26, g + 27.2), (0.42, g + 27.45), (0.26, g + 27.72), (0.05, g + 27.8), (0.035, g + 29.6), (0, g + 29.6)], [red], root, 64, closed=False)
    sp.lathe("Lantern soffit", [(0, g + 25.0), (1.95, g + 25.0)], iron, root, 48, closed=False)
    bars = []
    for i in range(10):
        a = 2 * pi * i / 10
        bars.append([(1.62 * cos(a), 1.62 * sin(a), g + z) for z in (21.7, 25.05)])
    sp.tubes("Mullions", bars, 0.055, iron, root, 6)
    rail = [[(3.05 * cos(a), 3.05 * sin(a), g + z) for a in np.linspace(0, 2 * pi, 65)] for z in (21.1, 21.6)]
    rail += [[(3.05 * cos(2 * pi * i / 20), 3.05 * sin(2 * pi * i / 20), g + z) for z in (20.6, 21.6)] for i in range(20)]
    sp.tubes("Railing", rail, 0.045, iron, root, 6)
    sp.lathe("Lamp", [(0, LAMP - 0.85), (0.42, LAMP - 0.6), (0.62, LAMP), (0.42, LAMP + 0.6), (0, LAMP + 0.85)], lamp, root, 32, closed=False)
    for h, turn in ((5.6, 0.10), (11.0, -0.42), (16.0, 0.12)):  # stair windows that face the viewer
        r = radius(h)
        a = -pi / 2 + turn
        o = sp.blocks("Stair window", [((0, 0, 0), (0.62, 0.24, 1.15), 0), ((0, 0.02, 0), (0.86, 0.2, 1.42), 1)], [warm, stone], root, 0.02)
        o.location, o.rotation_euler.z = (r * cos(a), r * sin(a), g + h), a + pi / 2
    r = radius(1.4)
    sp.blocks("Door", [((0, -r - 0.02, g + 1.55), (1.25, 0.3, 2.3), 0), ((0, -r + 0.1, g + 1.65), (1.7, 0.4, 2.75), 1)], [red, stone], root, 0.03)
    # Keeper's cottage to the viewer's right breaks the left-right symmetry.
    house = empty("Cottage", root)
    house.location, house.rotation_euler.z = (11.8, 0.6, g), -0.20
    sp.blocks("Cottage walls", [((0, 0, 1.45), (7.4, 4.6, 3.1), 0), ((2.5, 0.2, 5.2), (0.75, 0.75, 2.0), 0), ((2.5, 0.2, 6.3), (0.95, 0.95, 0.22), 1)], [white, stone], house, 0.03)
    roof = bpy.data.meshes.new("Cottage roof")
    a, b, lo, hi = 4.0, 2.75, 2.85, 5.0
    roof.from_pydata([(-a, -b, lo), (a, -b, lo), (a, b, lo), (-a, b, lo), (-a, 0, hi), (a, 0, hi)], [], [(0, 1, 5, 4), (2, 3, 4, 5), (0, 4, 3), (1, 2, 5), (0, 3, 2, 1)])
    sp.link("Cottage roof", roof, slate, house, 10)
    panes = [((x, -2.31, 1.65), (0.95, 0.12, 1.1), 0) for x in (-2.4, 0.0, 2.4)]
    frames = [((x, -2.29, 1.65), (1.2, 0.1, 1.36), 1) for x in (-2.4, 0.0, 2.4)]
    frames += [((x, -2.38, 1.65), size, 1) for x in (-2.4, 0.0, 2.4) for size in ((0.07, 0.06, 1.1), (0.95, 0.06, 0.07))]
    sp.blocks("Cottage windows", panes + frames, [warm, stone], house, 0.01)
    posts = [((x, -6.4 - 0.02 * x * x * 0.2, g + 0.45), (0.13, 0.13, 1.5), 0) for x in np.arange(3.5, 17, 1.6)]
    if not mini:
        sp.blocks("Fence", posts, [stone], root, 0.02)

    # The turning light: two soft shafts.
    shaft_mat, head, shaft = beam_material("Light shaft")
    head.default_value, shaft.default_value = 3, 0.11
    turn = empty("Beam turn", root)
    turn.location.z = LAMP
    for s in (1, -1):
        rows, sides = 26, 40
        verts, faces, tones = [], [], []
        for i in range(rows):
            q = i / (rows - 1)
            fade = (1 - q) ** 1.6 * min(1, q * 9 + 0.35)
            for k in range(sides):
                a = 2 * pi * k / sides
                rr = 0.55 + 3.4 * q
                verts.append((s * (1.0 + 62 * q), rr * cos(a), rr * sin(a)))
                tones += [fade, 0.74 * fade, 0.42 * fade, 1]
        for i in range(rows - 1):
            for k in range(sides):
                p, n = i * sides, (k + 1) % sides
                faces.append((p + k, p + n, p + sides + n, p + sides + k))
        mesh = bpy.data.meshes.new("Shaft")
        mesh.from_pydata(verts, [], faces)
        o = sp.link("Shaft", mesh, shaft_mat, turn, 0)
        mesh.attributes.new("travel", "FLOAT", "POINT").data.foreach_set("value", [0.0] * len(verts))
        mesh.color_attributes.new("tone", "FLOAT_COLOR", "POINT").data.foreach_set("color", tones)
        o.visible_shadow = False

    parts = dict(root=root, turn=turn, lamp=lamp_level, shaft=shaft)
    if not mini:
        sea = sh.surface("Evening sea", (0.006, 0.020, 0.026), 0, 0.07, grain=0.030, scale=0.34)
        note(sea, noise_scale=0.42, bump=0.085, ior=1.33)
        plane = bpy.data.meshes.new("Sea")
        plane.from_pydata([(-900, -300, 0), (900, -300, 0), (900, 420, 0), (-900, 420, 0)], [], [(0, 1, 2, 3)])
        parts["sea"] = sp.link("Sea", plane, sea, root, 0)
        sky_mat, layer, _ = picture_material("Dusk sky", stack or [to_image("Sky", paint_sky(seed))], base=(0, 0, 0), rough=1, film=0, metal=0)
        layer.default_value = len(stack or [0]) - 1
        w, h, base = 640, 400, -43
        mesh = bpy.data.meshes.new("Sky")
        mesh.from_pydata([(-w / 2, 410, base), (w / 2, 410, base), (w / 2, 410, base + h), (-w / 2, 410, base + h)], [], [(0, 1, 2, 3)])
        uv = mesh.uv_layers.new(name="UVMap")
        for loop, co in zip(uv.data, ((0, 0), (1, 0), (1, 1), (0, 1))):
            loop.uv = co
        parts["sky"] = sp.link("Sky", mesh, sky_mat, root, 0)
        parts["sky"].visible_shadow = False
    return parts
