"""Blender exporter for study 000. Evaluated world triangles and a sampled camera rig."""

import json
import runpy
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix

out = Path("renders/phase00c/fader")
out.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
s = bpy.context.scene
s.world = bpy.data.worlds.new("Studio")
s.render.resolution_x, s.render.resolution_y = 540, 960
s.render.resolution_percentage = 100
s.render.fps, s.frame_end = 24, 72
runpy.run_path("benchmarks/000-environment/scene.py")["build"](s, dict(count=72, variant="hero"))
doc = dict(
    asset={"version": "2.0"},
    scene=0,
    scenes=[dict(nodes=[])],
    nodes=[],
    meshes=[],
    materials=[],
    bufferViews=[],
    accessors=[],
    extras=dict(frames=[], lights=[]),
)
rig = doc["extras"]
blob = bytearray()
axis = Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, -1, 0, 0), (0, 0, 0, 1)))


def attribute(arr):
    n = len(doc["accessors"])
    data = np.asarray(arr, dtype="<f4")
    doc["accessors"].append(
        dict(
            bufferView=n,
            componentType=5126,
            count=len(data),
            type="VEC3",
            min=data.min(axis=0).tolist(),
            max=data.max(axis=0).tolist(),
        )
    )
    doc["bufferViews"].append(dict(buffer=0, byteOffset=len(blob), byteLength=data.nbytes))
    blob.extend(data.tobytes())
    return n


for f in range(1, 73):
    s.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get()
    cam = s.camera
    proj = cam.calc_matrix_camera(dg, x=540, y=960)
    vp = proj @ (axis @ cam.matrix_world).inverted()
    meter = [
        bpy.data.materials[f"Meter {i:02}"]
        .node_tree.nodes.get("Principled BSDF")
        .inputs["Emission Strength"]
        .default_value
        for i in range(41)
    ]
    rig["frames"].append(
        dict(
            vp=list(np.array(vp).T.flatten().tolist()),
            camera=list(axis @ cam.location),
            meter=meter,
            slide=-s.objects["Linear carriage"].location.y,
        )
    )

materials = {}
for obj in s.objects:
    if obj.type == "LIGHT":
        rig["lights"].append(
            dict(
                position=list(axis @ obj.location),
                color=list(obj.data.color),
                watts=obj.data.energy,
                size=[obj.data.size, obj.data.size_y],
                rotation=np.array((axis @ obj.matrix_world).to_3x3()).T.flatten().tolist(),
            )
        )
    if obj.type not in ("MESH", "FONT") or obj.hide_render:
        continue
    mat = obj.data.materials[0]
    if mat.name not in materials:
        materials[mat.name] = len(materials)
        v = mat.node_tree.nodes.get("Principled BSDF").inputs
        pbr = dict(
            baseColorFactor=list(v["Base Color"].default_value),
            roughnessFactor=v["Roughness"].default_value,
            metallicFactor=v["Metallic"].default_value,
        )
        emission = list(v["Emission Color"].default_value)[:3]
        doc["materials"].append(
            dict(
                name=mat.name,
                pbrMetallicRoughness=pbr,
                emissiveFactor=emission,
                extras=dict(strength=v["Emission Strength"].default_value),
            )
        )
    ev = obj.evaluated_get(dg)
    mesh = ev.to_mesh()
    mesh.calc_loop_triangles()
    transform = axis @ ev.matrix_world
    if obj.parent:
        assert obj.parent.name == "Linear carriage"
        transform.translation.z -= rig["frames"][-1]["slide"]
    mesh.transform(transform)
    pos = np.array([v.co[:] for v in mesh.vertices])
    norms = np.array([n.vector[:] for n in mesh.corner_normals])
    idx = np.array([t.vertices[:] for t in mesh.loop_triangles]).ravel()
    loops = np.array([t.loops[:] for t in mesh.loop_triangles]).ravel()
    attrs = dict(POSITION=attribute(pos[idx]), NORMAL=attribute(norms[loops]))
    ev.to_mesh_clear()
    i = len(doc["nodes"])
    doc["meshes"].append(dict(primitives=[dict(attributes=attrs, material=materials[mat.name])]))
    doc["nodes"].append(dict(mesh=i, name=obj.name, extras=dict(moving=bool(obj.parent))))
    doc["scenes"][0]["nodes"].append(i)
doc["buffers"] = [dict(uri="mesh.bin", byteLength=len(blob))]
(out / "mesh.bin").write_bytes(blob)
(out / "study.gltf").write_text(json.dumps(doc), encoding="utf8")
print(len(doc["nodes"]), "objects", len(blob) // 72, "triangles")
