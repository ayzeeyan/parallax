"""An optical module opens along its axis, lets light through, and resolves a picture.

Millimetre units. The phone's back is z=0 and the optical axis is +z. All lens
surfaces, ray heights and the inverted picture come from prescription.json.
Exploded spacing stretches the air gaps only (an educational simplification).
"""
from math import cos, pi, radians, sin

import bpy
import numpy as np
from mathutils import Vector

import optics
import picture
import shading as sh
import shapes as sp

VERTEX = 1.63  # assembled height of the first lens vertex
PARTS = ("bezel", "barrel", "L1", "L2", "L3", "L4", "L5", "L6", "filter", "sensor")
SPREAD = dict(bezel=33.5, barrel=28.9, L1=19.4, L2=18.0, L3=16.7, L4=15.8, L5=15.0, L6=14.0,
              filter=11.6, sensor=6.95)
TILE = (7.6, 5.7)  # active image area


def smooth(t):
    t = min(1, max(0, t))
    return t * t * t * (t * (6 * t - 15) + 10)


def settle(t):
    """Fast departure and a long, slightly sprung arrival."""
    t = min(1, max(0, t))
    return 1 - (1 - t)**3 * (1 - 1.1 * t)


def curve(keys, t):
    """Monotone cubic through (time, value) keys, flat at both ends."""
    if t <= keys[0][0]:
        return keys[0][1]
    if t >= keys[-1][0]:
        return keys[-1][1]
    x, y = [k[0] for k in keys], [k[1] for k in keys]
    d = [(y[i + 1] - y[i]) / (x[i + 1] - x[i]) for i in range(len(x) - 1)]
    m = [0] + [0 if a * b <= 0 else 2 * a * b / (a + b) for a, b in zip(d, d[1:])] + [0]
    i = max(j for j in range(len(d)) if x[j] <= t)
    h = x[i + 1] - x[i]
    s = (t - x[i]) / h
    return ((1 + 2 * s) * (1 - s)**2 * y[i] + s * (1 - s)**2 * h * m[i]
            + s * s * (3 - 2 * s) * y[i + 1] + s * s * (s - 1) * h * m[i + 1])


# ---------------------------------------------------------------- timing (seconds)

def open_amount(name, t):
    """0 assembled, 1 exploded. Outer parts leave first and return last."""
    i = PARTS.index(name)
    out = settle((t - .30 - .075 * i) / 1.4)
    back = smooth((t - 4.50 - .055 * (len(PARTS) - 1 - i)) / .78)
    return out * (1 - back)


def shift(name, t):
    base = SPREAD[name] * open_amount(name, t)
    if name.startswith("L"):  # focus travel, with one small correction
        focus = curve([(3.2, 0), (3.7, -1.0), (3.85, -.86), (4.0, -.9)], t)
        base += focus * open_amount(name, t)
    if name != "sensor":
        base += curve(LIFT, t) * open_amount(name, t)
    return base


FOCUS = [(1.0, 0), (1.5, 7), (2.75, 7), (3.2, 6.2), (3.7, 0), (3.8, .9), (3.97, 0)]
IMAGE = [(0, .9), (.25, .9), (.65, 0), (2.7, 0), (3.1, 1.5), (3.8, 1.9), (4.75, 1.9), (5.6, .9)]
HEAD = [(1.75, -.1), (3.05, 1.12)]
BEAM = [(1.7, 1), (3.1, 1), (3.7, .32), (4.3, .22), (4.6, 0)]
LIFT = [(2.55, 0), (3.35, 2.6), (4.5, 2.6)]  # clears the view of the sensor
# height of view (mm), target z, azimuth, elevation, aperture radius
VIEW = dict(
    size=[(0, 17.5), (.3, 18), (1.65, 47.5), (2.65, 44.5), (3.5, 18.5), (4.45, 16.3), (5.65, 17.5)],
    z=[(0, 1.6), (.35, 1.8), (1.65, 19.6), (2.55, 18.8), (3.45, 1.7), (4.5, 1.2), (5.6, 1.6)],
    azimuth=[(0, -90), (2.0, -62), (2.8, -58), (3.6, -72), (4.5, -80), (5.6, -90)],
    elevation=[(0, 70), (.35, 69.3), (1.65, 17), (2.6, 17), (3.5, 43), (4.5, 47), (5.65, 70)],
    lens=[(0, .55), (1.6, .55), (2.6, .6), (3.6, .55), (6, .55)],
)
STILLS = {  # time, then camera overrides
    "eye": (0.0, dict(size=13.6, z=1.5, azimuth=-97, elevation=66, lens=.4)),
    "stack": (2.95, dict(size=47, z=19, azimuth=-58, elevation=16, lens=.35)),
    "sensor": (4.2, dict(size=15.5, z=1.35, azimuth=-74, elevation=42, lens=.26)),
    "macro": (4.2, dict(size=4.6, z=.62, azimuth=-128, elevation=30, lens=.22, x=-3.3, y=.55)),
    "rise": (.98, dict(size=30, z=9.2, azimuth=-66, elevation=33, lens=.4)),
}


# ---------------------------------------------------------------- construction

def materials():
    m = {}
    m["back"] = sh.surface("Bottle green ceramic", (.0045, .021, .0165), .0, .30, coat=.55, vary=.08)
    m["satin"] = sh.surface("Blasted titanium", (.098, .092, .086), 1, .34, grain=.005, scale=26)
    m["turned"] = sh.surface("Turned titanium", (.62, .57, .50), 1, .20, turned=26, grain=.004)
    m["bright"] = sh.surface("Polished chamfer", (.86, .78, .66), 1, .08)
    m["black"] = sh.surface("Black anodize", (.0055, .006, .0065), .15, .46, grain=.0016, scale=60)
    m["black"].node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = .22
    m["matte"] = sh.surface("Optical black", (.0035, .0035, .004), 0, .62)
    m["copper"] = sh.surface("Enamelled copper", (.93, .36, .16), 1, .19)
    m["brass"] = sh.surface("Etched spring", (.88, .62, .29), 1, .24, grain=.002, scale=40)
    m["gold"] = sh.surface("Bond gold", (1.0, .70, .28), 1, .17)
    m["ceramic"] = sh.surface("Black substrate", (.010, .013, .014), 0, .42, grain=.002, scale=40)
    m["cap"] = sh.surface("Capacitor body", (.36, .22, .13), 0, .42)
    m["tin"] = sh.surface("Tinned ends", (.80, .80, .78), 1, .25)
    m["frost"] = sh.glass("Moulded flange", 1.53, rough=.09)
    m["cover"] = sh.glass("Cover glass", 1.52, 105)
    m["low"] = sh.glass("Low index resin", 1.544, 300)
    m["front"] = sh.glass("Coated front element", 1.544, 135, 1.85)
    m["high"] = sh.glass("High index resin", 1.661, 215)
    m["infrared"] = sh.glass("Infrared filter", 1.517, 520, 2.1, tint=(.80, .95, .97))
    return m


def make_lens(name, front, back, z0, z1, mats, parent):
    """Closed solid from two traced surfaces, plus a moulded mounting flange."""
    n, semi = 44, max(front[2], back[2])
    top = [(front[2] * i / n, z0 - float(optics.sag(front, front[2] * i / n)[0]), 0) for i in range(n + 1)]
    low = [(back[2] * i / n, z1 - float(optics.sag(back, back[2] * i / n)[0]), 0) for i in range(n + 1)]
    seat, rim = semi + .06, semi + .42
    hi = max(top[-1][1], low[-1][1] + .30)
    lo = low[-1][1]
    top[-1] = (*top[-1][:2], 1)
    edge = [(seat, hi, 1), (rim - .05, hi, 1), (rim, hi - .05, 1), (rim, lo + .05, 1), (rim - .05, lo, 1),
            (seat, lo, 1)]
    return sp.lathe(name, top + edge + low[::-1], mats, parent, sides=192, closed=False)


def ridges(r0, z0, r1, z1, n, depth, index=0):
    """Anti-glare steps between two profile points."""
    out = []
    for i in range(n):
        a, b = i / n, (i + 1) / n
        r, z = r0 + (r1 - r0) * a, z0 + (z1 - z0) * a
        rb, zb = r0 + (r1 - r0) * b, z0 + (z1 - z0) * b
        out += [(r, z, index), (rb, z - depth * .15, index), (rb, zb, index)]
    return out


def make_bezel(m, parent, scale_name="Bezel"):
    sp.plate(scale_name + " plate", [sp.rounded(15, 15, 5.6), sp.circle(4.75)], .05, 2.05, m["satin"], parent, .16, 5)
    sp.lathe(scale_name + " turned ring", [
        (4.62, 1.2, 0), (4.62, 2.72, 0), (4.70, 2.86, 1), (4.82, 2.90, 0), (5.72, 2.90, 0), (5.84, 2.86, 1),
        (6.02, 2.62, 0), (6.02, 2.0, 0), (5.3, 1.2, 0)], [m["turned"], m["bright"]], parent, 224)
    sp.lathe(scale_name + " shadow gap", [(6.0, 2.03), (6.16, 2.03), (6.16, 2.075), (6.0, 2.075)], m["matte"], parent)
    sp.lathe(scale_name + " cover glass", [
        (0, 2.68), (4.50, 2.68), (4.58, 2.60), (4.58, 2.16), (4.50, 2.10), (0, 2.10)],
        m["cover"], parent, 160, closed=False)
    cone = [(4.55, 2.06)] + ridges(4.5, 2.04, 3.05, 1.62, 7, .5) + [(3.0, 1.54), (4.55, 1.54)]
    sp.lathe(scale_name + " light trap", cone, m["black"], parent, 160)


def make_barrel(m, parent):
    v = VERTEX
    inner = [(2.02, v + .12), (1.88, v + .06), (1.88, v - .02), (2.29, v - .05), (2.29, v - 1.55),
             (2.42, v - 1.6), (2.42, v - 2.6), (3.1, v - 2.7), (3.1, v - 4.3), (4.2, v - 4.4),
             (4.2, v - 5.6), (5.3, v - 5.7), (5.3, v - 7.0)]
    outer = [(5.58, v - 7.0), (5.62, v - 6.94)]
    for i in range(6):  # lower thread
        z = v - 6.8 + i * .16
        outer += [(5.62, z), (5.50, z + .05), (5.50, z + .09), (5.62, z + .14)]
    outer += [(5.62, v - 5.75), (5.95, v - 5.72), (5.95, v - 5.52), (5.45, v - 5.5)]
    outer += [(5.45, v - 2.95), (5.95, v - 2.93), (5.98, v - 2.88), (5.98, v - 2.70), (5.92, v - 2.64)]
    outer += [(4.6, v - 2.60), (4.45, v - 2.5), (4.45, v - 2.1)]
    for i in range(5):  # upper thread
        z = v - 2.05 + i * .15
        outer += [(4.45, z), (4.33, z + .05), (4.33, z + .09), (4.45, z + .14)]
    outer += [(4.45, v - 1.25), (4.33, v - 1.13), (3.15, v - .95), (3.0, v - .8), (3.0, v + .02), (2.9, v + .12)]
    sp.lathe("Aperture ring", [(1.93, v + .02), (1.93, v + .13), (1.97, v + .17), (2.10, v + .17), (2.22, v + .06),
                               (2.22, v + .02)], m["copper"], parent, 192)
    face = ridges(2.86, v + .12, 2.06, v + .02, 5, .05)
    sp.lathe("Lens barrel", inner[::-1][::-1] + outer + face, m["black"], parent, 224)
    wire = []
    for i in range(10):  # close-packed focus coil, revolved as round wires
        z = v - 5.35 + i * .252
        wire += [(5.70 + .125 * sin(a), z - .125 * cos(a)) for a in np.linspace(0, pi, 9)]
    sp.lathe("Focus coil", wire + [(5.44, wire[-1][1]), (5.44, wire[0][1])], m["copper"], parent, 224, angle=70)
    # Photo-etched leaf spring with four folded arms.
    z = v - 2.56
    sp.lathe("Spring ring", [(4.75, z), (5.75, z), (5.75, z + .05), (4.75, z + .05)], m["brass"], parent, 192)
    arms = []
    for q in range(4):  # each arm leaves the ring and spirals out to a housing pad
        a0, path = q * pi / 2 + .02, []
        for s in np.linspace(0, 1, 26):
            r = 5.66 + .74 * smooth(s * 1.15)
            path.append((r * cos(a0 + s), r * sin(a0 + s), z + .025))
        arms.append(path)
        end = path[-1]
        sp.lathe("Spring pad", [(0, 0), (.20, 0), (.20, .05), (0, .05)], m["brass"], parent, 32,
                 closed=False).location = (end[0], end[1], z)
    sp.tubes("Spring arms", arms, .06, m["brass"], parent, 6)


def make_sensor(m, parent, active):
    top = VERTEX - sum(r[0] for r in optics.load()["surfaces"])
    base = top - .34
    sp.plate("Sensor package", [sp.rounded(13.3, 13.3, 4.2)], base - 1.0, base, m["ceramic"], parent, .10, 3)
    sp.plate("Package rim", [sp.rounded(13.0, 13.0, 4.1), sp.rounded(12.3, 12.3, 3.8)], base - .02, base + .16,
             m["satin"], parent, .05, 3)
    sp.blocks("Silicon die", [((0, 0, base + .16), (8.7, 6.7, .32), 0)], m["black"], parent, .02)
    w, h = TILE
    mesh = bpy.data.meshes.new("Image area")
    mesh.from_pydata([(-w/2, -h/2, 0), (w/2, -h/2, 0), (w/2, h/2, 0), (-w/2, h/2, 0)], [], [(0, 1, 2, 3)])
    uv = mesh.uv_layers.new(name="UVMap")
    for loop, co in zip(uv.data, ((1, 1), (0, 1), (0, 0), (1, 0))):  # rotated by the optics
        loop.uv = co
    obj = sp.link("Image area", mesh, active, parent, 0)
    obj.location.z = top + .002
    wires, pads = [], []
    for side in (-1, 1):
        for i in range(27):
            y = (i - 13) * .235
            a, b = side * 4.12, side * (4.95 + .16 * (i % 2))
            path = []
            for s in np.linspace(0, 1, 28):
                lift = .34 * (1 - s) + .36 * sin(pi * s**.75) + .02
                path.append((a + (b - a) * s, y * (1 + .05 * s), base + lift))
            wires.append(path)
            pads += [((a, y, base + .325), (.15, .13, .02), 0), ((b, y * 1.05, base + .01), (.24, .15, .03), 0)]
        for i in range(24):
            pads.append((((i - 11.5) * .30, side * 3.98, base + .01), (.15, .34, .03), 0))
    sp.tubes("Bond wires", wires, .021, m["gold"], parent, 8)
    sp.blocks("Bond pads", pads, m["gold"], parent, 0)
    chips = []
    for side in (-1, 1):
        for i, x in enumerate((-3.0, -2.1, -1.2, .5, 1.4, 2.7)):
            y, long = side * 4.95, .62 if i % 3 else .8
            chips.append(((x, y, base + .15), (long * .56, .36, .28), 0))
            chips += [((x + e * long * .38, y, base + .15), (long * .24, .38, .30), 1) for e in (-1, 1)]
    sp.blocks("Passives", chips, [m["cap"], m["tin"]], parent, .025)


def make_phone(m):
    x0, x1, y0, y1 = -12.6, 58.4, -136, 12.6
    w, h, cx, cy = x1 - x0, y1 - y0, (x0 + x1) / 2, (y0 + y1) / 2
    hole = sp.rounded(13.9, 13.9, 4.5)
    sp.plate("Phone back", [sp.rounded(w, h, 12, 28, cx, cy), hole], -.9, 0, m["back"], None, .12, 4)
    sp.plate("Well lip", [sp.rounded(13.88, 13.88, 4.5), sp.rounded(13.5, 13.5, 4.3)], -.9, -.25, m["bright"], None, .04, 2)
    sp.plate("Phone frame", [sp.rounded(w + 1.5, h + 1.5, 12.7, 28, cx, cy)], -8.3, -.55, m["satin"], None, .7, 6)
    well = bpy.context.scene.objects["Phone frame"]
    # Cut the cavity from the frame so the module has real space to sit in.
    cutter = sp.plate("Well cutter", [sp.rounded(13.8, 13.8, 4.4)], -7.9, 2, m["matte"], None, .05, 1)
    mod = well.modifiers.new("Cavity", 'BOOLEAN')
    mod.object, mod.operation = cutter, 'DIFFERENCE'
    cutter.hide_render = True
    # Second, shorter camera and a flash make the object read as a phone.
    other = bpy.data.objects.new("Second camera", None)
    bpy.context.collection.objects.link(other)
    make_bezel(m, other, "Second")
    other.location = (0, -18.6, -.02)
    sp.lathe("Second pupil", [(0, 1.5), (1.9, 1.05), (1.9, .8), (0, .8)], m["low"], other, closed=False)
    sp.lathe("Second floor", [(0, .3), (4.6, .3), (4.6, .2), (0, .2)], m["matte"], other, closed=False)
    sp.lathe("Flash lens", [(0, .12)] + ridges(.3, .12, 1.55, .10, 6, -.05) + [(1.7, .02), (0, .02)], m["frost"], None, closed=False).location = (13.4, -9.3, .02)
    sp.lathe("Flash ring", [(1.72, 0), (1.72, .12), (1.8, .16), (1.95, .16), (2.03, .1), (2.03, 0)], m["bright"], None).location = (13.4, -9.3, 0)
    sp.lathe("Flash emitter", [(0, .012), (1.72, .012), (1.72, .0), (0, .0)], sh.surface("Phosphor", (.75, .55, .12), 0, .5), None, closed=False).location = (13.4, -9.3, 0)


def make_rays(rows, stop, scene_picture, mat, parent=None):
    """Tubes whose vertices follow the parts through one shape key per part."""
    h, w, _ = scene_picture.shape
    first = VERTEX
    owners = [p for p in PARTS if p.startswith("L") for _ in (0, 1)] + ["filter", "filter", "sensor"]
    points = optics.pupil(((0, 1), (.62, 5), (.96, 9)))
    paths, tones, owner_rows = [], [], []
    for tx, ty in ((0, 0), (.44, .33), (-.44, .33), (.44, -.33), (-.44, -.33)):
        o, d = optics.field(tx, ty, stop, points)
        hits = optics.trace(rows, o, d)
        end = hits[-1].mean(0)
        px = int((.5 - end[0] / TILE[0]) * w), int((.5 + end[1] / TILE[1]) * h)
        y, x = px[1], px[0]
        area = scene_picture[max(0, y - 60):y + 60, max(0, x - 60):x + 60].mean((0, 1))
        tone = (area / area.max())**1.5
        for i in range(len(points)):
            entry = [o[i] + d[i] * ((v + 3.0)) for v in (-4.6, -.86, -.12)]
            path = np.vstack([entry, hits[:, i]])
            paths.append(path)
            tones.append(tone)
    names = ["entry", "bezel", "barrel"] + owners
    sides, radius = 8, .042
    verts, faces, who, colors = [], [], [], []
    for path, tone in zip(paths, tones):
        base = len(verts)
        for p, name in zip(path, names):
            for k in range(sides):
                a = 2 * pi * k / sides
                verts.append((p[0] + radius * cos(a), p[1] + radius * sin(a), first - p[2]))
                who.append(name)
                colors += [*tone, 1]
        for i in range(len(path) - 1):
            for k in range(sides):
                q, n = base + i * sides, (k + 1) % sides
                faces.append((q + k, q + n, q + sides + n, q + sides + k))
    mesh = bpy.data.meshes.new("Traced light")
    mesh.from_pydata(verts, [], faces)
    obj = sp.link("Traced light", mesh, mat, parent, 0)
    spread = dict(SPREAD, entry=SPREAD["bezel"] + 9)
    full = np.array([v[2] + spread[n] for v, n in zip(verts, who)])
    travel = mesh.attributes.new("travel", 'FLOAT', 'POINT')
    travel.data.foreach_set("value", (full.max() - full) / (full.max() - full.min()))
    mesh.color_attributes.new("tone", 'FLOAT_COLOR', 'POINT').data.foreach_set("color", colors)
    obj.shape_key_add(name="Basis")
    keys = {}
    for part in ("entry",) + PARTS:
        key = obj.shape_key_add(name=part, from_mix=False)
        key.slider_max = 10
        co = np.array(verts, np.float32)
        co[np.array(who) == part, 2] += 10  # value 1.0 moves this part's vertices 10 mm
        key.data.foreach_set("co", co.ravel())
        keys[part] = key
    obj.visible_shadow = obj.visible_diffuse = False
    return keys


def softbox(name, pos, size, power, color, target=(0, 0, 8), spread=180, refracted=False):
    data = bpy.data.lights.new(name, 'AREA')
    data.shape, data.size, data.size_y = 'RECTANGLE', *size
    data.energy, data.color, data.spread = power, color, radians(spread)
    sh.feather(data)
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    obj.location = pos
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat('-Z', 'Y').to_euler()
    obj.visible_camera = False
    obj.visible_transmission = refracted  # bright edges inside the glass
    return obj


def glare(scene):
    """Small veiling glow around bright points, before the view transform."""
    tree = bpy.data.node_groups.new("Finish", 'CompositorNodeTree')
    tree.interface.new_socket("Image", in_out='OUTPUT', socket_type='NodeSocketColor')
    layers = tree.nodes.new("CompositorNodeRLayers")
    bloom = tree.nodes.new("CompositorNodeGlare")
    out = tree.nodes.new("NodeGroupOutput")
    bloom.inputs["Type"].default_value = 'Bloom'
    bloom.inputs["Threshold"].default_value = 1.1
    bloom.inputs["Strength"].default_value = .22
    bloom.inputs["Size"].default_value = .45
    bloom.inputs["Saturation"].default_value = .9
    tree.links.new(layers.outputs["Image"], bloom.inputs["Image"])
    tree.links.new(bloom.outputs["Image"], out.inputs[0])
    scene.compositing_node_group = tree
    scene.render.use_compositing = True


def configure(scene):
    c = scene.cycles
    c.max_bounces, c.transmission_bounces, c.transparent_max_bounces = 22, 22, 64
    c.diffuse_bounces, c.glossy_bounces = 2, 5
    c.caustics_reflective = c.caustics_refractive = False
    c.sample_clamp_indirect, c.sample_clamp_direct = 6, 0
    c.blur_glossy = .3
    c.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
    scene.view_settings.exposure = .2


def build(scene, job):
    configure(scene)
    variant = job["variant"]
    data = optics.load()
    rows = data["surfaces"]
    m = materials()
    images, base = picture.levels(job["seed"])
    active, focus, image_gain = sh.imager(images, .05 if variant == "macro" else 0)
    beam, head, beam_gain = sh.filament()
    rig = {}
    for name in PARTS:
        rig[name] = bpy.data.objects.new(name, None)
        bpy.context.collection.objects.link(rig[name])
    make_phone(m)
    make_bezel(m, rig["bezel"])
    make_barrel(m, rig["barrel"])
    z = VERTEX
    for i in range(0, len(rows), 2):
        z1 = z - rows[i][0]
        if i < 12:
            resin = m["high"] if rows[i][1] > 1.6 else m["front"] if i == 0 else m["low"]
            make_lens(f"Element {i // 2 + 1}", rows[i], rows[i + 1], z, z1, [resin, m["frost"]], rig[f"L{i // 2 + 1}"])
        else:
            sp.plate("Infrared filter", [sp.rounded(10.2, 8.2, .7)], z1, z, m["infrared"], rig["filter"], .03, 2)
            sp.plate("Filter frame", [sp.rounded(11.6, 9.6, 1.6), sp.rounded(9.7, 7.7, .6)], z1 - .22, z1 - .02,
                     m["black"], rig["filter"], .04, 2)
        z = z1 - rows[i + 1][0]
    make_sensor(m, rig["sensor"], active)
    keys = make_rays(rows, data["stop"], base, beam)

    sh.backdrop(scene.world, Vector((-.50, .86, .02)).normalized())
    bank = softbox("Overhead bank", (-16, 26, 62), (46, 12), 15000, (.93, 1, .97), (0, 0, 4))
    softbox("Left edge", (-46, 14, 22), (7, 62), 34000, (.80, .96, 1), (0, 0, 14), refracted=True)
    softbox("Right warm edge", (40, 30, 18), (5, 58), 30000, (1, .72, .46), (0, 0, 14), refracted=True)
    kicker = softbox("Front kicker", (24, -50, 40), (10, 26), 4200, (1, .93, .84), (0, 0, 10))
    sweep = softbox("Moving glint", (0, -8, 70), (3.6, 60), 24000, (1, .95, .88), (0, 0, 2))

    cam = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
    bpy.context.collection.objects.link(cam)
    scene.camera = cam
    cam.data.lens, cam.data.sensor_width, cam.data.clip_end = 85, 36, 1000
    cam.data.dof.use_dof = True
    still = STILLS.get(variant)
    # A variant is a fixed pose; the film samples every frame of the timeline.
    for f in range(1, job["count"] + 1):
        t = still[0] if still else (f - 1) / job["fps"]
        view = {k: curve(v, t) for k, v in VIEW.items()}
        view.update(still[1] if still else {})
        for name in PARTS:
            rig[name].location.z = shift(name, t)
            rig[name].keyframe_insert("location", index=2, frame=f)
            keys[name].value = shift(name, t) / 10
            keys[name].keyframe_insert("value", frame=f)
        keys["entry"].value = (shift("bezel", t) + 9 * open_amount("bezel", t)) / 10
        keys["entry"].keyframe_insert("value", frame=f)
        for socket, track, scale in ((focus, FOCUS, 1), (image_gain, IMAGE, 1), (head, HEAD, 1), (beam_gain, BEAM, 0 if variant in ("macro", "sensor") else .5)):
            socket.default_value = curve(track, t) * scale
            socket.keyframe_insert("default_value", frame=f)
        a, e = radians(view["azimuth"]), radians(view["elevation"])
        target = Vector((view.get("x", 0), view.get("y", 0), view["z"]))
        away = Vector((cos(a) * cos(e), sin(a) * cos(e), sin(e)))
        distance = view["size"] * cam.data.lens / 36
        cam.location = target + away * distance
        cam.rotation_euler = away.to_track_quat('Z', 'Y').to_euler()
        cam.data.dof.focus_distance = distance
        cam.data.dof.aperture_fstop = cam.data.lens / 1000 / (2 * view["lens"])
        # Dim the broad sources as the camera looks down, so the glass falls to black.
        facing = smooth((view["elevation"] - 38) / 30)
        bank.data.energy, kicker.data.energy = 15000 * (1 - .84 * facing), 4200 * (1 - .75 * facing)
        for lamp in (bank, kicker):
            lamp.data.keyframe_insert("energy", frame=f)
        sweep.location.x = 26 * sin(2 * pi * t / 6 + .5)
        sweep.rotation_euler = (Vector((0, 0, 2)) - sweep.location).to_track_quat('-Z', 'Y').to_euler()
        for owner, path in ((cam, "location"), (cam, "rotation_euler"), (sweep, "location"), (sweep, "rotation_euler"),
                            (cam.data.dof, "focus_distance"), (cam.data.dof, "aperture_fstop")):
            owner.keyframe_insert(path, frame=f)
    glare(scene)
