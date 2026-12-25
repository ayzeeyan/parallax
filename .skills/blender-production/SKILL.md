---
name: blender-production
description: Construct, save and troubleshoot a procedural scene inside Blender 5.3.
---

Run `python studio.py doctor` first. The host and Blender have separate Python interpreters. Use the installed bpy and mathutils.

Implement `build(scene, job)` in the production's scene.py. The worker supplies a cleared scene, world, engine, FPS, sample count, seed and AgX settings. Assign scene.camera. Author keyframes across 1..job["count"] so the saved file is playable and motion blur can evaluate subframes. Handle one-frame projects without dividing by zero.

Use object-space dimensions before beveling. Inspect thin faces, edge normals and contact at macro scale. For version-sensitive properties, probe with Blender's `--factory-startup -b --python-expr` or inspect RNA. Blender 5.3 uses BLENDER_EEVEE and scene.eevee.taa_render_samples here.

Save with `python studio.py build 000 --profile draft --frame 60`. Open scene.blend or load it in background and check frame_end, object count and active camera. Render a real frame separately. If the worker fails, read the matching job log including the first Python exception. CUDA discovery warnings alone occurred on successful Intel runs.
