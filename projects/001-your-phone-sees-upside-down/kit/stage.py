"""Shared Blender helpers for Production 001. Runs inside Blender only.

Reuses the frozen 001-opus module geometry, optics and materials without changing them.
"""

import importlib.util
import json
import runpy
import sys
import tempfile
from math import radians
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[1]
OPUS = ROOT / "benchmarks/001-optical-assembly/opus"
sys.path.insert(0, str(OPUS))
import optics  # noqa: E402
import picture  # noqa: E402
import shading as sh  # noqa: E402
import shapes as sp  # noqa: E402

_spec = importlib.util.spec_from_file_location("opus_scene", OPUS / "scene.py")
opus = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(opus)
curve, smooth, settle = opus.curve, opus.smooth, opus.settle

AMBER, TEAL = (1.0, 0.40, 0.06), (0.08, 0.70, 0.95)  # light from the top, light from the bottom
SENSOR = (5.7, 7.6)  # portrait image area in mm


def note(data, **values):
    data["prism"] = json.dumps({**json.loads(data.get("prism", "{}")), **values})
    return data


def empty(name, parent=None):
    obj = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(obj)
    obj.parent = parent
    return obj


def finish(scene, exposure=0.2, bloom=0.22, threshold=1.1, size=0.45, vignette=0.22, grain=0.010):
    scene.view_settings.exposure = exposure
    note(scene, bloom=dict(threshold=threshold, strength=bloom, size=size), clamp=6, grain=grain, vignette=vignette)


def module_materials():
    m = opus.materials()
    note(m["turned"], turned=26, bump=0.004, noise_scale=0)
    note(m["back"], vary=0.08, vary_scale=0.35)
    for key, spread in (("low", 0.016), ("front", 0.016), ("high", 0.034)):
        note(m[key], dispersion=spread)
    note(m["infrared"], quiet=1)
    return m


def softbox(*args, feather=1.7, **kw):
    obj = opus.softbox(*args, **kw)
    note(obj.data, feather=feather)
    return obj


# ---------------------------------------------------------------- pictures


def inverse_view(scene, shown):
    """Scene-linear light that this scene's own view transform displays as the given sRGB picture."""
    export = runpy.run_path(str(ROOT / "studio/prism_export.py"), run_name="prism_export")
    n = 64
    with tempfile.TemporaryDirectory() as folder:
        grid = export["bake_view"](scene, Path(folder)).reshape(n, n, n, 3)

    def view(c):
        at = np.clip((np.log2(np.maximum(c, 0) + 2.0**-12) + 12) / 20, 0, 1) * (n - 1)
        i = np.minimum(at.astype(int), n - 2)
        f, out = at - i, 0
        for k in range(8):
            o = np.array([k & 1, k >> 1 & 1, k >> 2])
            w = np.where(o, f, 1 - f).prod(-1, keepdims=True)
            j = i + o
            out = out + w * grid[j[..., 2], j[..., 1], j[..., 0]]
        return out

    goal = np.clip(shown, 0.004, 0.965)
    c = goal**2.2
    for _ in range(40):  # damped, and never purer than the display can show, or dark blues and reds run away
        c = np.clip(c * np.clip(goal / np.maximum(view(c), 1e-3), 0.6, 1.6) ** 0.8, 1e-5, 14)
        c = np.maximum(c, 0.045 * c.max(-1, keepdims=True))
    print("PHOTO mean display error", float(np.abs(view(c) - goal).mean()), flush=True)
    return c.astype(np.float32)


def to_image(name, pixels):
    h, w, _ = pixels.shape
    im = bpy.data.images.new(name, w, h, float_buffer=True)
    im.colorspace_settings.name = "Linear Rec.709"
    rgba = np.ones((h, w, 4), np.float32)
    rgba[..., :3] = pixels[::-1]
    im.pixels.foreach_set(rgba.ravel())
    im.update()
    return im


def shown_photo(name="photo.png"):
    im = bpy.data.images.load(str(HERE / "assets" / name))
    im.colorspace_settings.name = "Non-Color"
    a = np.empty(im.size[0] * im.size[1] * 4, np.float32)
    im.pixels.foreach_get(a)
    return a.reshape(im.size[1], im.size[0], 4)[::-1, :, :3].copy()


def photo(scene, radii=(0, 0.006, 0.014, 0.028, 0.05, 0.085)):
    """The lighthouse photograph as a stack from sharp to defocused. Returns images and the sharp array."""
    sharp = inverse_view(scene, shown_photo())
    return [to_image(f"Photo {i}", picture.defocus(sharp, r)) for i, r in enumerate(radii)], sharp


def picture_material(name, images, base=(0.012, 0.016, 0.02), rough=0.16, film=430.0, metal=0.35):
    """Emissive picture surface. Animate the returned focus and gain sockets."""
    g = sh.Graph(name)
    focus, gain = g.node("ShaderNodeValue"), g.node("ShaderNodeValue")
    focus.name, gain.name = "Focus", "Gain"
    gain.outputs[0].default_value = 1
    g.set(Base_Color=(*base, 1), Roughness=rough, Metallic=metal)
    if film:
        g.set(Thin_Film_Thickness=film, Thin_Film_IOR=1.7)
    note(g.mat, kind="image", images=[im.name for im in images], focus="Focus", gain="Gain")
    return g.mat, focus.outputs[0], gain.outputs[0]


def beam_material(name):
    """Additive light. Animate the returned head and gain sockets."""
    g = sh.Graph(name)
    head, gain = g.node("ShaderNodeValue"), g.node("ShaderNodeValue")
    head.name, gain.name = "Head", "Gain"
    note(g.mat, kind="beam", head="Head", gain="Gain")
    return g.mat, head.outputs[0], gain.outputs[0]


def glow_material(name, color, strength=1.0):
    g = sh.Graph(name)
    level = g.node("ShaderNodeValue")
    level.outputs[0].default_value = strength
    g.set(Base_Color=(0, 0, 0, 1), Emission_Color=(*color, 1), Emission_Strength=level.outputs[0], Roughness=0.5)
    return g.mat, level.outputs[0]


def quad(name, w, h, mat, parent=None, flip=False, z=0.0):
    """Upright rectangle in XY facing +z. flip turns the picture upside down, as a lens does."""
    mesh = bpy.data.meshes.new(name)
    corners = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    mesh.from_pydata([(x * w / 2, y * h / 2, z) for x, y in corners], [], [(0, 1, 2, 3)])
    uv = mesh.uv_layers.new(name="UVMap")
    for loop, (x, y) in zip(uv.data, corners):
        loop.uv = ((x + 1) / 2, (1 - y) / 2 if flip else (y + 1) / 2)
    return sp.link(name, mesh, mat, parent, 0)


def portrait_sensor(m, parent, active):
    """The 001-opus sensor turned upright, with a correctly oriented image area."""
    turn = empty("Sensor turn", parent)
    turn.rotation_euler.z = radians(90)
    opus.make_sensor(m, turn, active)
    old = bpy.data.objects["Image area"]
    z = old.location.z
    bpy.data.objects.remove(old)
    area = quad("Image area", *SENSOR, active, parent, flip=True)
    area.location.z = z
    return area


def tube_fan(name, paths, mat, tone, radius=0.05, sides=8, parent=None):
    """Round light paths with a travel attribute that runs from 0 to 1 by distance."""
    verts, faces, travel = [], [], []
    longest = max(sum((b - a).length for a, b in zip(p, p[1:])) for p in paths)
    for path in paths:
        side, along, start = None, 0.0, len(verts)
        for i, p in enumerate(path):
            d = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized()
            ref = side or Vector((1, 0, 0))
            a = (ref - d * ref.dot(d)).normalized()
            side, b = a, d.cross(a)
            along += (p - path[i - 1]).length if i else 0
            for k in range(sides):
                ang = 6.2831853 * k / sides
                verts.append(p + radius * (a * np.cos(ang) + b * np.sin(ang)))
                travel.append(along / longest)
        for i in range(len(path) - 1):
            for k in range(sides):
                q, n = start + i * sides, (k + 1) % sides
                faces.append((q + k, q + n, q + sides + n, q + sides + k))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    obj = sp.link(name, mesh, mat, parent, 0)
    mesh.attributes.new("travel", "FLOAT", "POINT").data.foreach_set("value", travel)
    color = mesh.color_attributes.new("tone", "FLOAT_COLOR", "POINT")
    color.data.foreach_set("color", [c for _ in verts for c in (*tone, 1)])
    obj.visible_shadow = obj.visible_diffuse = False
    return obj


# ---------------------------------------------------------------- animation


class Camera:
    """A look-at camera described by framed width at the subject, so shots read like layouts."""

    def __init__(self, scene, lens=85):
        self.obj = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
        bpy.context.collection.objects.link(self.obj)
        scene.camera = self.obj
        self.lens, self.last = lens, None
        self.obj.data.lens, self.obj.data.sensor_width, self.obj.data.clip_end = lens, 36, 100000
        self.obj.data.sensor_fit = "HORIZONTAL"
        self.obj.data.dof.use_dof = True
        self.obj.rotation_mode = "QUATERNION"

    def distance(self, width):
        return width * self.lens / 36

    def pose(self, f, eye, target, up=(0, 1, 0), blur=0.3, focus=None):
        eye, target = Vector(eye), Vector(target)
        z = (eye - target).normalized()
        x = Vector(up).cross(z).normalized()
        q = Matrix((x, z.cross(x), z)).transposed().to_quaternion()
        if self.last and q.dot(self.last) < 0:
            q.negate()
        self.last = q.copy()
        cam = self.obj
        cam.location, cam.rotation_quaternion = eye, q
        cam.data.dof.focus_distance = focus or (eye - target).length
        cam.data.dof.aperture_fstop = self.lens / 1000 / (2 * max(blur, 1e-6))
        self.axes, self.half = (x, z.cross(x), z, eye), 18 / self.lens
        key(f, cam, "location"), key(f, cam, "rotation_quaternion")
        key(f, cam.data.dof, "focus_distance"), key(f, cam.data.dof, "aperture_fstop")


    def anchor(self, f, name, point):
        """Log where a point lands on screen (0..1 from the top left) so graphics can follow it."""
        x, y, z, eye = self.axes
        d = Vector(point) - eye
        depth = max(-d.dot(z), 1e-6) * self.half
        print(f"ANCHOR {f} {name} {0.5 + d.dot(x) / depth / 2:.5f} {0.5 - d.dot(y) / depth / 2 * 9 / 16:.5f}", flush=True)


def key(f, owner, path, value=None, index=-1):
    if value is not None:
        setattr(owner, path, value)
    owner.keyframe_insert(path, index=index, frame=f)


def dial(f, socket, value):
    socket.default_value = value
    socket.keyframe_insert("default_value", frame=f)


def times(job):
    for f in range(1, job["count"] + 1):
        yield f, (f - 1) / job["fps"]


def track(keys, t):
    """Smooth curve through (time, number or tuple) keys."""
    if isinstance(keys[0][1], (tuple, list)):
        return tuple(curve([(k, v[i]) for k, v in keys], t) for i in range(len(keys[0][1])))
    return curve(keys, t)


# ---------------------------------------------------------------- shared sets


def module(m, active, barrel=True):
    """The camera module from the lens prescription, one empty per part, assembled at z=0."""
    rows = optics.load()["surfaces"]
    rig = {name: empty(name) for name in opus.PARTS}
    seats, z = [], opus.VERTEX
    for i in range(0, len(rows), 2):
        z1 = z - rows[i][0]
        if i < 12:
            resin = m["high"] if rows[i][1] > 1.6 else m["front"] if i == 0 else m["low"]
            opus.make_lens(f"Element {i // 2 + 1}", rows[i], rows[i + 1], z, z1, [resin, m["frost"]], rig[f"L{i // 2 + 1}"])
            seats.append(opus.flange(rows[i], rows[i + 1], z, z1)[:2])
        else:
            turn = empty("Filter turn", rig["filter"])
            turn.rotation_euler.z = radians(90)
            sp.plate("Infrared filter", [sp.rounded(10.2, 8.2, 0.7)], z1, z, m["infrared"], turn, 0.03, 2)
            sp.plate("Filter frame", [sp.rounded(11.6, 9.6, 1.6), sp.rounded(9.7, 7.7, 0.6)], z1 - 0.11, z1 - 0.02, m["black"], turn, 0.04, 2)
        z = z1 - rows[i + 1][0]
    if barrel:
        opus.make_bezel(m, rig["bezel"])
        opus.make_barrel(m, rig["barrel"], seats)
    portrait_sensor(m, rig["sensor"], active)
    return rig


SENSOR_Z = opus.VERTEX - sum(row[0] for row in optics.load()["surfaces"]) + 0.002


def backdrop(world, glow, inner=(0.050, 0.040, 0.062), mid=(0.014, 0.016, 0.028), outer=(0.0035, 0.0048, 0.0085)):
    """Near-black dusk with one soft pool of light behind the subject."""
    sh.backdrop(world, Vector(glow).normalized())
    ramp = next(n for n in world.node_tree.nodes if n.type == "VALTORGB").color_ramp.elements
    for e, c in zip(ramp, (outer, mid, inner)):
        e.color = (*c, 1)


def phone(m, photo_images):
    """Complete handset in module coordinates: back at z=0 facing +z, screen facing -z."""
    before = set(bpy.data.objects)
    opus.make_phone(m)
    x0, x1, y0, y1 = -12.6, 58.4, -136, 12.6
    w, h, cx, cy = x1 - x0, y1 - y0, (x0 + x1) / 2, (y0 + y1) / 2
    black = sh.surface("Front glass", (0.0022, 0.0024, 0.003), 0, 0.05)
    sp.plate("Front glass", [sp.rounded(w + 0.7, h + 0.7, 12.3, 28, cx, cy)], -8.72, -8.2, black, None, 0.18, 4)
    screen, focus, gain = picture_material("Screen", photo_images, base=(0.002, 0.002, 0.002), rough=0.06, film=0, metal=0)
    pw, ph, py = 66.5, 66.5 * 4 / 3, cy + 15.5
    mesh = bpy.data.meshes.new("Screen photo")
    corners = [(1, -1), (-1, -1), (-1, 1), (1, 1)]  # seen from -z, the viewer's right is -x
    mesh.from_pydata([(cx + x * pw / 2, py + y * ph / 2, -8.74) for x, y in corners], [], [(0, 1, 2, 3)])
    uv = mesh.uv_layers.new(name="UVMap")
    for loop, (x, y) in zip(uv.data, corners):
        loop.uv = ((1 - x) / 2, (y + 1) / 2)
    sp.link("Screen photo", mesh, screen, None, 0)
    ui, _ = glow_material("Interface", (0.9, 0.93, 1.0), 1.1)
    amber, _ = glow_material("Interface accent", (1.0, 0.55, 0.12), 1.3)
    by = cy - 53
    for name, ro, ri, mat in (("Shutter ring", 5.6, 5.0, ui), ("Shutter button", 4.45, 0, ui)):
        o = sp.lathe(name, [(ri, 0), (ro, 0)], mat, None, 64, closed=False)
        o.location = (cx, by, -8.75)
    for i, x in enumerate((-9, 0, 9)):
        o = sp.lathe("Zoom dot", [(0, 0), (0.95 if i == 1 else 0.6, 0)], amber if i == 1 else ui, None, 32, closed=False)
        o.location = (cx + x, by + 13, -8.75)
    fresh = [o for o in bpy.data.objects if o not in before and o.parent is None]
    return fresh, dict(center=Vector((cx, cy, -4.4)), photo=Vector((cx, py, -8.74)), photo_width=pw, gain=gain, focus=focus)
