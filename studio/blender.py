"""Run only inside Blender. The parent process owns job identity and reuse."""
import json
import random
import runpy
import sys
import time
from pathlib import Path

import bpy

start = time.perf_counter()


def configure(scene, job):
    render = scene.render
    render.engine = job["engine"]
    if render.engine == 'CYCLES':
        cycles = scene.cycles
        cycles.device = 'CPU'
        if job["device"] == 'oneapi':
            pref = bpy.context.preferences.addons["cycles"].preferences
            pref.compute_device_type = 'ONEAPI'
            devices = pref.get_devices_for_type('ONEAPI')
            if not any(d.type == 'ONEAPI' for d in devices):
                raise RuntimeError("No oneAPI device. Retry with --device cpu.")
            for d in devices:
                d.use = d.type == 'ONEAPI'
            print("Cycles enabled:", [d.name for d in devices if d.use], flush=True)
            cycles.device = 'GPU'
        cycles.samples = job["samples"]
        cycles.seed = job["seed"]
        cycles.use_animated_seed = False
        cycles.use_denoising = job["denoise"]
        cycles.denoiser = 'OPENIMAGEDENOISE'
        cycles.max_bounces = 5
        cycles.use_adaptive_sampling = False
        render.use_persistent_data = True
    else:
        scene.eevee.taa_render_samples = job["samples"]
    render.resolution_x, render.resolution_y = job["size"]
    render.resolution_percentage = 100
    render.fps, render.fps_base = job["fps"], 1
    scene.frame_start, scene.frame_end = 1, job["count"]
    render.use_motion_blur = job["blur"]
    render.motion_blur_shutter = .4
    render.image_settings.file_format = 'PNG'
    render.image_settings.color_mode = 'RGB'
    render.image_settings.color_depth = '16'
    render.image_settings.compression = 16
    scene.display_settings.display_device = 'sRGB'
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'


def main(job):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.world = bpy.data.worlds.new("Studio")
    configure(scene, job)
    random.seed(job["seed"])
    sys.path.insert(0, str(Path(job["script"]).parent))
    runpy.run_path(job["script"])["build"](scene, job)
    if not scene.camera:
        raise RuntimeError("Scene builder did not set scene.camera")
    folder = Path(job["folder"])
    render = scene.render
    render.filepath = "//manual/"
    scene.frame_set(job["first"])
    if job["save"]:
        if 'FINISHED' not in bpy.ops.wm.save_as_mainfile(filepath=str(folder/"scene.blend")):
            raise RuntimeError("Save cancelled")
    print("SETUP", time.perf_counter()-start, flush=True)
    for frame in job["frames"]:
        before = time.perf_counter()
        scene.frame_set(frame)
        render.filepath = str(folder/f"{frame:06}.part.png")
        if 'FINISHED' not in bpy.ops.render.render(write_still=True):
            raise RuntimeError(f"Frame {frame} cancelled")
        print("FRAME", frame, time.perf_counter()-before, flush=True)
    if sys.platform == "win32":
        import ctypes as ct
        class Memory(ct.Structure):
            _fields_ = [("cb", ct.c_ulong), ("faults", ct.c_ulong),
                        ("peak", ct.c_size_t), ("other", ct.c_size_t*7)]
        mem = Memory()
        if ct.windll.psapi.GetProcessMemoryInfo(ct.c_void_p(-1), ct.byref(mem), ct.sizeof(mem)):
            print("PEAK", mem.peak, flush=True)
    print("COMPLETE", flush=True)


if __name__ == "__main__":
    main(json.loads(Path(sys.argv[-1]).read_text(encoding="utf8")))
