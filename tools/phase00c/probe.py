"""Run with Blender in the separate performance workspace. Never writes to source jobs."""

import runpy
import sys
import time
from pathlib import Path

import bpy

root = Path.cwd()
lab = root / "renders/phase00c"
lab.mkdir(parents=True, exist_ok=True)
mode = sys.argv[sys.argv.index("--") + 1]
job = dict(
    engine="CYCLES",
    device="oneapi",
    size=[1080, 1920],
    samples=48,
    denoise=True,
    blur=True,
    seed=23,
    fps=30,
    count=180,
    variant="film",
)
scene_path = root / "benchmarks/001-optical-assembly/opus/scene.py"
sys.path.insert(0, str(scene_path.parent))
worker = runpy.run_path("studio/blender.py")
bpy.ops.wm.read_factory_settings(use_empty=True)
s = bpy.context.scene
s.world = bpy.data.worlds.new("Studio")
if mode == "eevee":
    job["engine"] = "BLENDER_EEVEE"
if mode == "cpu":
    job["device"] = "cpu"
worker["configure"](s, job)
if mode == "hybrid":
    pref = bpy.context.preferences.addons["cycles"].preferences
    for d in pref.get_devices_for_type("ONEAPI"):
        d.use = d.type in ("ONEAPI", "CPU")
    print("Selected", [d.name for d in pref.devices if d.use])
t = time.perf_counter()
runpy.run_path(str(scene_path))["build"](s, job)
print(
    "BUILD",
    time.perf_counter() - t,
    len(s.objects),
    len(bpy.data.meshes),
    len(bpy.data.materials),
    len(bpy.data.images),
    sum(len(m.polygons) for m in bpy.data.meshes),
    flush=True,
)
c, r = s.cycles, s.render


def trial(label, frame, width=810, samples=12, noise=0, minimum=4):
    r.resolution_x, r.resolution_y = width, width * 16 // 9
    c.samples = s.eevee.taa_render_samples = samples
    c.use_adaptive_sampling = noise > 0
    c.adaptive_threshold, c.adaptive_min_samples = noise, minimum
    t0 = time.perf_counter()
    s.frame_set(frame)
    t1 = time.perf_counter()
    if "FINISHED" not in bpy.ops.render.render():
        raise RuntimeError("Cancelled")
    t2 = time.perf_counter()
    bpy.data.images["Render Result"].save_render(str(lab / f"{mode}-{label}-{frame}.png"), scene=s)
    t3 = time.perf_counter()
    print(
        "TRIAL",
        label,
        frame,
        width,
        samples,
        noise,
        minimum,
        *[round(x, 4) for x in (t1 - t0, t2 - t1, t3 - t2, t3 - t0)],
        flush=True,
    )


if mode == "diagnostic":
    c.denoising_prefilter = "FAST"
    for frame in (70, 71):
        trial("detail", frame, 900, 12)
elif mode == "profile":
    for frame in (71, 72):
        trial("baseline", frame, 1080, 48)
elif mode == "screen":
    trial("prime", 70)
    for frame in (71, 151):
        trial("fixed", frame)
        trial("adaptive", frame, 810, 20, 0.10)
        trial("low", frame, 720, 8)
        trial("native", frame, 1080, 16, 0.08)
elif mode == "ablate":
    trial("prime", 70)
    trial("normal", 71)
    for owner, prop, value in (
        (c, "use_denoising", False),
        (c, "denoising_prefilter", "FAST"),
        (c, "denoising_input_passes", "RGB"),
        (r, "use_compositing", False),
        (r, "use_motion_blur", False),
        (s.camera.data.dof, "use_dof", False),
        (c, "use_light_tree", False),
        (c, "glossy_bounces", 2),
        (c, "diffuse_bounces", 1),
        (r, "use_persistent_data", False),
    ):
        original = getattr(owner, prop)
        setattr(owner, prop, value)
        trial(prop, 71)
        setattr(owner, prop, original)
    trial("repeat", 71)
elif mode == "paths":
    trial("prime", 150)
    trial("normal", 151)
    s.objects["Traced light"].hide_render = True
    trial("cull", 151)
    r.compositor_device = "GPU"
    trial("gpu", 151)
    trial("gpu2", 151)
    r.compositor_device = "CPU"
    c.denoising_use_gpu = True
    trial("gpuoidn", 151)
    trial("gpuoidn2", 151)
elif mode == "resolution":
    c.denoising_prefilter = "FAST"
    trial("prime", 70, 720)
    for width in (720, 810, 900, 1080):
        for frame in (71, 113):
            trial(str(width), frame, width)
    for i in (1, 2):
        trial(f"all{i}", 151, 900)
        s.objects["Traced light"].hide_render = True
        trial(f"culled{i}", 151, 900)
        s.objects["Traced light"].hide_render = False
elif mode in ("cpu", "hybrid", "oneapi", "eevee"):
    if mode == "eevee":
        s.eevee.use_raytracing = True
        for mat in bpy.data.materials:
            if mat.node_tree and any(
                n.type == "BSDF_PRINCIPLED" and n.inputs["Transmission Weight"].default_value
                for n in mat.node_tree.nodes
            ):
                mat.use_raytrace_refraction = True
    for frame in (70, 71, 151):
        trial("device", frame, 540, 8)
else:
    raise ValueError(mode)
