"""Run inside Blender. Turn any studio scene builder into a bundle for the Prism renderer.

The builder stays the single source of truth. This records evaluated meshes, rigid and
deforming motion at shutter open and close, every material value, area lights, the world
and the exact view transform. Nothing here renders the subject.

Blender node graphs are not executed by Prism. Plain Principled values and a noise bump
are read automatically. A material or light may carry a "prism" JSON property to describe
the rest, see .skills/prism-rendering/SKILL.md.
"""

import json
import random
import runpy
import sys
import time
from math import pi, tan
from pathlib import Path

import bpy
import numpy as np

ROW, LIGHT, CAMERA = 40, 20, 20
FIELDS = dict(  # position of every named value in a material row
    metallic=3, roughness=4, ior=5, transmission=6, coat=7, coat_roughness=8, film=9, film_ior=10,
    anisotropic=11, strength=15, noise_scale=16, noise_detail=17, bump=18, turned=19, vary=20,
    vary_scale=21, kind=22, layers=23, focus=24, head=25, gain=26, specular=27, mosaic=31, dispersion=32,
    flutes=33, layer=34, quiet=35,
)  # fmt: skip
KINDS = dict(surface=0, glass=1, beam=2, image=3)


def note(data):
    return json.loads(data["prism"]) if data and "prism" in data else {}


def number(mat, value):
    """A spec value is a number, or the name of an animated Value node."""
    return mat.node_tree.nodes[value].outputs[0].default_value if isinstance(value, str) else value


def socket(bsdf, name, fallback=0.0):
    s = bsdf.inputs.get(name)
    if s is not None and s.is_linked and s.links[0].from_node.type == "VALUE":
        s = s.links[0].from_node.outputs[0]
    return fallback if s is None else s.default_value


def source(sock):
    return sock.links[0].from_node if sock is not None and sock.is_linked else None


def stretch(noise):
    """Per-axis scale applied to object coordinates before a noise, as used for brushed metal."""
    node = source(noise.inputs["Vector"])
    if node and node.type == "VECT_MATH" and node.operation == "MULTIPLY":
        return node.inputs[1].default_value
    if node and node.type == "VECT_MATH" and node.operation == "SCALE":
        return [node.inputs["Scale"].default_value] * 3
    if node and node.type == "MAPPING":
        return node.inputs["Scale"].default_value
    return (1, 1, 1)


def untranslated(mat):
    """Linked inputs that neither the reader nor a prism note accounts for."""
    bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None) if mat.node_tree else None
    if note(mat):
        return []
    if not bsdf:
        return ["surface"]
    missed = []
    for s in bsdf.inputs:
        node = source(s)
        if not node or node.type == "VALUE" or s.name == "Tangent":
            continue
        height = source(node.inputs["Height"]) if node.type == "BUMP" else None
        if not (height and height.type == "TEX_NOISE"):
            missed.append(s.name)
    return missed


def material_row(mat):
    row = np.zeros(ROW, np.float32)
    spec = note(mat)
    bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None) if mat.node_tree else None
    values = dict(ior=1.5, specular=0.5, roughness=0.5, noise_detail=2, vary_scale=0.35)
    row[0:3] = 0.8
    row[36:39] = 1
    if bsdf:
        row[0:3] = socket(bsdf, "Base Color")[:3]
        row[12:15] = socket(bsdf, "Emission Color")[:3]
        for key, name in dict(
            metallic="Metallic", roughness="Roughness", ior="IOR", transmission="Transmission Weight",
            coat="Coat Weight", coat_roughness="Coat Roughness", film="Thin Film Thickness",
            film_ior="Thin Film IOR", anisotropic="Anisotropic", strength="Emission Strength",
            specular="Specular IOR Level",
        ).items():  # fmt: skip
            values[key] = socket(bsdf, name)
        bump = source(bsdf.inputs["Normal"])
        noise = source(bump.inputs["Height"]) if bump and bump.type == "BUMP" else None
        if noise and noise.type == "TEX_NOISE":
            values.update(
                noise_scale=noise.inputs["Scale"].default_value,
                noise_detail=noise.inputs["Detail"].default_value,
                bump=bump.inputs["Distance"].default_value * bump.inputs["Strength"].default_value,
            )
            row[36:39] = stretch(noise)
        if values["transmission"] > 0.5:
            values["kind"] = KINDS["glass"]
    tint = spec.pop("color", None)
    if tint:
        row[0:3] = tint
    images = spec.pop("images", None)
    if images:
        values["layers"] = len(images)
    kind = spec.pop("kind", None)
    if kind:
        values["kind"] = KINDS[kind]
    for key, value in spec.items():
        values[key] = number(mat, value)
    for key, value in values.items():
        row[FIELDS[key]] = value
    row[28:31] = 0.93 * row[0:3] if values.get("kind") == 1 else 1
    return row


def light_row(obj):
    lamp, m = obj.data, np.array(obj.matrix_world)
    row = np.zeros(LIGHT, np.float32)
    if lamp.type != "AREA" or lamp.shape not in ("RECTANGLE", "SQUARE", "DISK", "ELLIPSE"):
        raise RuntimeError(f"Prism supports area lights only. Convert {obj.name} ({lamp.type}).")
    spec = note(lamp)
    if lamp.use_nodes and len(lamp.node_tree.nodes) > 2 and "feather" not in spec:
        raise RuntimeError(f"{obj.name} uses light nodes. Describe them with a prism feather value.")
    round_ = lamp.shape in ("DISK", "ELLIPSE")
    sx = lamp.size
    sy = lamp.size_y if lamp.shape in ("RECTANGLE", "ELLIPSE") else lamp.size
    u, v, n = (m[:3, i] for i in range(3))
    sx, sy = sx * np.linalg.norm(u), sy * np.linalg.norm(v)
    u, v, n = (a / np.linalg.norm(a) for a in (u, v, n))
    area = sx * sy * (pi / 4 if round_ else 1)
    row[0:3], row[3] = m[:3, 3], float(round_)
    # Visibility bits: 1 diffuse, 2 glossy, 4 transmission.
    bits = obj.visible_diffuse + 2 * obj.visible_glossy + 4 * obj.visible_transmission
    row[4:7], row[7] = u * sx / 2, 0 if obj.hide_render else bits
    row[8:11], row[11] = v * sy / 2, area
    power = lamp.energy * 2 ** getattr(lamp, "exposure", 0) * spec.get("gain", 1)
    row[12:15] = np.array(lamp.color) * power / (pi * area)
    row[15] = spec.get("feather", 0)
    row[16:19] = -n
    return row


def camera_row(scene, dg):
    cam = scene.camera.evaluated_get(dg)
    data, m = cam.data, np.array(cam.matrix_world)
    w, h = scene.render.resolution_x, scene.render.resolution_y
    fit = max(w, h) if data.sensor_fit == "AUTO" else w if data.sensor_fit == "HORIZONTAL" else h
    sensor = data.sensor_height if data.sensor_fit == "VERTICAL" else data.sensor_width
    half = sensor / (2 * data.lens) if data.type == "PERSP" else tan(0.5)
    row = np.zeros(CAMERA, np.float32)
    for i, column in enumerate((3, 0, 1, 2)):
        row[4 * i : 4 * i + 3] = m[:3, column]
    row[12:15] *= -1  # forward
    row[3], row[7] = half * w / fit, half * h / fit
    dof = data.dof
    focus = dof.focus_distance
    if dof.focus_object:
        away = np.array(dof.focus_object.evaluated_get(dg).matrix_world)[:3, 3] - m[:3, 3]
        focus = float(away @ row[12:15])
    row[11] = focus
    # Blender treats lens millimetres as thousandths of a scene unit here.
    row[15] = data.lens / 1000 / (2 * dof.aperture_fstop) if dof.use_dof else 0
    row[16], row[17] = 2 * data.shift_x * half, 2 * data.shift_y * half
    return row


def pieces(obj, dg, slots):
    """Triangles of one object, split by material and welded by position, normal and UV."""
    ev = obj.evaluated_get(dg)
    mesh = ev.to_mesh()
    mesh.calc_loop_triangles()
    n = len(mesh.loop_triangles)
    if not n:
        ev.to_mesh_clear()
        return []
    get = lambda seq, name, size, kind=np.float32: (lambda a: (seq.foreach_get(name, a), a)[1])(np.empty(size, kind))  # noqa: E731
    pos = get(mesh.vertices, "co", 3 * len(mesh.vertices)).reshape(-1, 3)
    verts = get(mesh.loop_triangles, "vertices", 3 * n, np.int32)
    loops = get(mesh.loop_triangles, "loops", 3 * n, np.int32)
    which = get(mesh.loop_triangles, "material_index", n, np.int32)
    normal = get(mesh.corner_normals, "vector", 3 * len(mesh.loops)).reshape(-1, 3)
    attrs = np.zeros((3 * n, 8), np.float32)
    attrs[:, 0:3] = normal[loops]
    if mesh.uv_layers.active:
        uv = get(mesh.uv_layers.active.data, "uv", 2 * len(mesh.loops)).reshape(-1, 2)
        attrs[:, 3:5] = uv[loops]
    tone = mesh.color_attributes.get("tone")
    if tone:
        c = get(tone.data, "color", 4 * len(tone.data)).reshape(-1, 4)
        c = np.clip(c[verts if tone.domain == "POINT" else loops] * 255 + 0.5, 0, 255).astype(np.uint32)
        attrs[:, 5] = (c[:, 0] | c[:, 1] << 8 | c[:, 2] << 16).view(np.float32)
    travel = mesh.attributes.get("travel")
    if travel:
        attrs[:, 6] = get(travel.data, "value", len(mesh.vertices))[verts]
    out = []
    for index in np.unique(which):
        pick = np.repeat(which == index, 3)
        key = np.column_stack([verts[pick], np.round(attrs[pick, :5] * 8191).astype(np.int32)])
        _, first, inverse = np.unique(key, axis=0, return_index=True, return_inverse=True)
        source_vertex = verts[pick][first]
        slot = obj.material_slots[min(index, len(obj.material_slots) - 1)].material if obj.material_slots else None
        if slot is None:
            raise RuntimeError(f"{obj.name} needs a material")
        if slot not in slots:
            slots.append(slot)
        out.append(
            dict(obj=obj, material=slots.index(slot), vertex=source_vertex, pos=pos[source_vertex],
                 attrs=attrs[pick][first], index=inverse.ravel().astype(np.uint32))
        )  # fmt: skip
    ev.to_mesh_clear()
    return out


def bake_world(world, folder, size=(1024, 512)):
    """Latitude and longitude map of the world shader alone."""
    scene = bpy.data.scenes.new("World bake")
    scene.world = world
    cam = bpy.data.objects.new("World camera", bpy.data.cameras.new("World camera"))
    scene.collection.objects.link(cam)
    cam.rotation_euler, cam.data.type = (pi / 2, 0, 0), "PANO"
    cam.data.panorama_type = "EQUIRECTANGULAR"
    scene.camera, scene.render.engine = cam, "CYCLES"
    scene.cycles.samples, scene.cycles.use_denoising, scene.cycles.device = 1, False, "CPU"
    scene.render.resolution_x, scene.render.resolution_y = size
    scene.render.image_settings.file_format = "OPEN_EXR"
    scene.render.image_settings.color_depth = "32"
    path = folder / "world.exr"
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True, scene=scene.name)
    image = bpy.data.images.load(str(path))
    data = np.empty(size[0] * size[1] * 4, np.float32)
    image.pixels.foreach_get(data)
    bpy.data.images.remove(image)
    path.unlink()
    return data


def bake_view(scene, folder, n=64):
    """The scene's own exposure, view transform and look, sampled on a log2 grid."""
    axis = 2.0 ** (np.arange(n) / (n - 1) * 20 - 12) - 2.0**-12
    b, g, r = np.meshgrid(axis, axis, axis, indexing="ij")
    rgba = np.stack([r, g, b, np.ones_like(r)], -1).astype(np.float32).reshape(-1)
    image = bpy.data.images.new("View grid", n * n, n, float_buffer=True, is_data=False)
    image.colorspace_settings.name = "Linear Rec.709"
    image.pixels.foreach_set(rgba)
    image.update()
    settings = scene.render.image_settings
    settings.file_format, settings.color_mode, settings.color_depth = "PNG", "RGB", "16"
    path = folder / "view.png"
    image.save_render(str(path), scene=scene)
    back = bpy.data.images.load(str(path))
    back.colorspace_settings.name = "Non-Color"
    data = np.empty(n * n * n * 4, np.float32)
    back.pixels.foreach_get(data)
    path.unlink()
    return data.reshape(-1, 4)[:, :3].copy()


def main(job):
    start = time.perf_counter()
    folder = Path(job["bundle"])
    folder.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.world = bpy.data.worlds.new("Studio")
    sys.path.insert(0, str(Path(job["worker"]).parent))
    runpy.run_path(job["worker"])["configure"](scene, dict(job, engine="CYCLES", device="cpu", denoise=False))
    random.seed(job["seed"])
    sys.path.insert(0, str(Path(job["script"]).parent))
    runpy.run_path(job["script"])["build"](scene, dict(job, engine="CYCLES"))
    if not scene.camera:
        raise RuntimeError("Scene builder did not set scene.camera")
    look = note(scene)
    scene.frame_set(1)
    dg = bpy.context.evaluated_depsgraph_get()
    slots, parts = [], []
    for obj in scene.objects:
        if obj.type in ("MESH", "FONT", "CURVE", "SURFACE"):
            animated = obj.animation_data and any(
                c.data_path == "hide_render" for c in fcurves(obj.animation_data)
            )
            if not obj.hide_render or animated:
                parts += pieces(obj, dg, slots)
    lamps = [o for o in scene.objects if o.type == "LIGHT"]
    layers = []
    for mat in slots:  # image stacks from every material share one texture array
        names = note(mat).get("images")
        if names:
            layers += [(mat.name, bpy.data.images[n]) for n in names]
    doc = dict(objects=[], materials=[m.name for m in slots], lights=[o.name for o in lamps], look=look)
    kinds = [int(material_row(m)[FIELDS["kind"]]) for m in slots]
    pos, attrs, index = [], [], []
    v0 = i0 = 0
    for k, p in enumerate(parts):
        obj = p["obj"]
        deform = bool(obj.data.shape_keys) if obj.type == "MESH" else False
        doc["objects"].append(
            dict(name=obj.name, material=p["material"], kind=kinds[p["material"]], first_vertex=v0,
                 vertices=len(p["pos"]), first_index=i0, indices=len(p["index"]), shadow=bool(obj.visible_shadow),
                 deform=f"deform-{k}.bin" if deform else None)
        )  # fmt: skip
        pos.append(p["pos"]), attrs.append(p["attrs"]), index.append(p["index"])
        v0, i0 = v0 + len(p["pos"]), i0 + len(p["index"])
    np.concatenate(pos).astype("<f4").tofile(folder / "positions.bin")
    np.concatenate(attrs).astype("<f4").tofile(folder / "attributes.bin")
    np.concatenate(index).astype("<u4").tofile(folder / "indices.bin")
    if layers:
        w, h = layers[0][1].size
        with (folder / "images.bin").open("wb") as f:
            for _, image in layers:
                a = np.empty(image.size[0] * image.size[1] * 4, np.float32)
                image.pixels.foreach_get(a)
                a = a.reshape(image.size[1], image.size[0], 4)
                ys = (np.arange(h) + 0.5) * a.shape[0] / h - 0.5
                xs = (np.arange(w) + 0.5) * a.shape[1] / w - 0.5
                for axis, c in ((0, ys), (1, xs)):
                    lo = np.clip(np.floor(c).astype(int), 0, a.shape[axis] - 1)
                    hi = np.minimum(lo + 1, a.shape[axis] - 1)
                    t = np.clip(c - lo, 0, 1).astype(np.float32).reshape((-1, 1, 1) if axis == 0 else (1, -1, 1))
                    a = a.take(lo, axis) * (1 - t) + a.take(hi, axis) * t
                a.astype("<f2").tofile(f)
        doc["images"] = [w, h, len(layers)]
    streams = {k: (folder / o["deform"]).open("wb") for k, o in enumerate(doc["objects"]) if o["deform"]}
    shutter = scene.render.motion_blur_shutter / 2 if job["blur"] else 0
    last = 0
    with (folder / "frames.bin").open("wb") as f:
        for n in range(1, job["count"] + 1):
            moments = []
            for t in (n - shutter, n + shutter):
                scene.frame_set(int(t // 1), subframe=t % 1)
                dg = bpy.context.evaluated_depsgraph_get()
                world = {o: np.array(o.evaluated_get(dg).matrix_world, "<f4")[:3].ravel() for o in {p["obj"] for p in parts}}
                moments.append((camera_row(scene, dg), np.array([world[p["obj"]] for p in parts])))
                for k, stream in streams.items():
                    ev = parts[k]["obj"].evaluated_get(dg)
                    mesh = ev.to_mesh()
                    co = np.empty(3 * len(mesh.vertices), np.float32)
                    mesh.vertices.foreach_get("co", co)
                    stream.write(co.reshape(-1, 3)[parts[k]["vertex"]].astype("<f4").tobytes())
                    ev.to_mesh_clear()
            if shutter:
                scene.frame_set(n)
            block = [moments[0][0], moments[1][0], moments[0][1], moments[1][1]]
            block.append(np.array([0 if p["obj"].hide_render else 1 for p in parts], np.float32))
            block += [np.array([material_row(m) for m in slots]), np.array([light_row(o) for o in lamps])]
            data = np.concatenate([np.asarray(b, "<f4").ravel() for b in block])
            last = data.nbytes
            f.write(data.tobytes())
    for stream in streams.values():
        stream.close()
    bake_view(scene, folder).astype("<f4").tofile(folder / "view.bin")
    bake_world(scene.world, folder).astype("<f4").tofile(folder / "world.bin")
    doc.update(frame_bytes=last, count=job["count"], world=[1024, 512], view=64)
    for mat in slots:
        if missed := untranslated(mat):
            print(f"PRISM-NOTE {mat.name}: node input not translated ({', '.join(missed)})", flush=True)
    print(f"PRISM {len(parts)} objects, {i0 // 3} triangles, {len(slots)} materials, "
          f"{time.perf_counter() - start:.1f}s", flush=True)  # fmt: skip
    (folder / "scene.json").write_text(json.dumps(doc, indent=1), encoding="utf8")


def fcurves(data):
    """Curves of the assigned action in Blender's layered animation system."""
    action = data.action
    if not action:
        return []
    return [c for layer in action.layers for strip in layer.strips for bag in strip.channelbags for c in bag.fcurves]


if __name__ == "__main__":
    main(json.loads(Path(sys.argv[-1]).read_text(encoding="utf8")))
