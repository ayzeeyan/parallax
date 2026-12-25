import json
import os
import runpy
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np

from studio import core, prism

parser = runpy.run_path(str(core.ROOT / "studio.py"))["parser"]
LIVE = os.getenv("PARALLAX_INTEGRATION") == "1"

SCENE = '''
import json
import bpy

def build(scene, job):
    bpy.ops.mesh.primitive_plane_add(size=40)
    ground = bpy.context.object
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1, location=(0, 0, 1), segments=48, ring_count=24)
    ball = bpy.context.object
    bpy.ops.object.shade_smooth()
    for obj, color, metal in ((ground, (.18, .18, .18, 1), 0), (ball, (.8, .25, .1, 1), 0)):
        mat = bpy.data.materials.new(obj.name)
        node = mat.node_tree.nodes["Principled BSDF"]
        node.inputs["Base Color"].default_value = color
        node.inputs["Metallic"].default_value = metal
        node.inputs["Roughness"].default_value = .5
        obj.data.materials.append(mat)
    ball.location.x = -1
    ball.keyframe_insert("location", frame=1)
    ball.location.x = 1
    ball.keyframe_insert("location", frame=job["count"])
    lamp = bpy.data.lights.new("Key", "AREA")
    lamp.size, lamp.energy = 4, 900
    key = bpy.data.objects.new("Key", lamp)
    key.location = (0, 0, 8)
    cam = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
    cam.location, cam.rotation_euler = (0, -12, 5), (1.2, 0, 0)
    for obj in (key, cam):
        scene.collection.objects.link(obj)
    scene.camera = cam
'''


class PrismIdentityTests(unittest.TestCase):
    def job(self, *args):
        opts = parser().parse_args(["render", "000", "--engine", "prism", *args])
        with (
            patch.object(core, "executable", return_value="b"),
            patch.object(core, "output", return_value="Blender 5.3"),
        ):
            return core.settings(opts)

    def test_sampling_reuses_the_scene_but_not_the_frames(self):
        base = self.job("--profile", "cinema")
        more = self.job("--profile", "cinema", "--samples", "16")
        self.assertNotEqual(base["key"], more["key"])
        self.assertEqual(base["bundle"], more["bundle"])
        self.assertEqual(base["bundle"], self.job("--profile", "preview")["bundle"])
        for change in (["--fps", "30"], ["--no-blur"], ["--variant", "macro"], ["--size", "1080x1080"]):
            self.assertNotEqual(base["bundle"], self.job("--profile", "cinema", *change)["bundle"])

    def test_shader_changes_frames_and_exporter_changes_scene(self):
        inputs = self.job()["inputs"]
        self.assertIn("studio/prism/src/trace.wgsl", inputs)
        self.assertIn("studio/prism_export.py", inputs)
        job = self.job()
        same = dict(job, inputs=dict(inputs, **{"studio/prism/src/trace.wgsl": "changed"}))
        self.assertEqual(prism.bundle_folder(same, "x"), prism.bundle_folder(job, "x"))
        other = dict(job, inputs=dict(inputs, **{"studio/prism_export.py": "changed"}))
        self.assertNotEqual(prism.bundle_folder(other, "x"), prism.bundle_folder(job, "x"))

    def test_incompatible_options_are_refused(self):
        for bad in (["--device", "cpu"], ["--noise-threshold", ".1"], ["--gpu-denoise"]):
            with self.assertRaises(ValueError):
                self.job(*bad)

    def test_cycles_jobs_do_not_depend_on_prism(self):
        opts = parser().parse_args(["render", "000", "--device", "cpu"])
        with (
            patch.object(core, "executable", return_value="b"),
            patch.object(core, "output", return_value="Blender 5.3"),
        ):
            job = core.settings(opts)
        self.assertFalse([k for k in job["inputs"] if "prism" in k])
        self.assertNotIn("bounces", job)


@unittest.skipUnless(LIVE, "set PARALLAX_INTEGRATION=1 for live rendering")
class PrismLiveTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory(prefix="prism test ")
        cls.addClassCleanup(tmp.cleanup)
        root = Path(tmp.name)
        folder = root / "scene"
        folder.mkdir()
        (folder / "scene.py").write_text(SCENE, encoding="utf8")
        manifest = dict(id="ball", title="Ball", seconds=0.2, fps=30, seed=5, variants=["a"])
        (folder / "project.json").write_text(json.dumps(manifest), encoding="utf8")
        cls.found = {"ball": (folder, manifest)}
        cls.root = root

    def job(self, *args):
        opts = parser().parse_args(
            ["render", "ball", "--output", str(self.root), "--size", "180x320", "--profile", "cinema", *args]
        )
        # Inputs are recorded relative to the repository, so give the temporary scene that shape.
        with (
            patch.object(core, "projects", return_value=self.found),
            patch.object(Path, "relative_to", lambda p, other: Path(p.name)),
        ):
            job = core.settings(opts)
        return job

    def pixels(self, job, n):
        return np.asarray(core.verified(job, n)).astype(np.float32)

    def test_render_resume_determinism_and_cycles_agreement(self):
        job = self.job("--engine", "prism", "--samples", "32")
        core.render(job, range(1, 4))
        first = [core.digest(core.frame_path(job, n)) for n in range(1, 4)]
        self.assertTrue((Path(job["bundle"]) / "scene.json").exists())
        # A damaged frame is the only one replaced, and it comes back the same.
        core.frame_path(job, 2).write_bytes(b"broken")
        self.assertEqual(core.pending(job, range(1, 4)), [2])
        stats = core.render(job, range(1, 4), resume=True)
        self.assertEqual([f["frame"] for f in stats["frames"]], [2])
        again, before = self.pixels(job, 2), first[1]
        if core.digest(core.frame_path(job, 2)) != before:
            core.render(job, [2])
            self.assertLess(np.abs(self.pixels(job, 2) - again).mean(), 0.05)
        self.assertGreater(np.abs(self.pixels(job, 1) - self.pixels(job, 3)).mean(), 0.3)

        cycles = self.job("--engine", "cycles", "--device", "cpu", "--samples", "64")
        core.render(cycles, [3])
        a, b = self.pixels(job, 3), self.pixels(cycles, 3)
        self.assertLess(np.abs(a.mean((0, 1)) - b.mean((0, 1))).max(), 4)
        self.assertLess(np.abs(a - b).mean(), 5)

    def test_unsupported_light_fails_clearly(self):
        text = SCENE.replace('"Key", "AREA"', '"Key", "POINT"').replace("lamp.size, lamp.energy = 4, 900", "lamp.energy = 900")
        path = self.found["ball"][0] / "scene.py"
        path.write_text(text, encoding="utf8")
        try:
            with self.assertRaisesRegex(RuntimeError, "area lights only"):
                core.render(self.job("--engine", "prism"), [1])
        finally:
            path.write_text(SCENE, encoding="utf8")


if __name__ == "__main__":
    unittest.main()
