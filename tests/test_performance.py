import os
import runpy
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image

from studio import core, estimate, media

parser = runpy.run_path(str(core.ROOT / "studio.py"))["parser"]


class PerformanceTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="performance test ")
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def job(self, *args):
        opts = parser().parse_args(["render", "000", "--output", str(self.root), *args])
        with (
            patch.object(core, "executable", return_value="b"),
            patch.object(core, "output", return_value="Blender 5.3"),
        ):
            return core.settings(opts)

    def test_legacy_and_tuned_identity(self):
        control = self.job("--profile", "production")
        ref = self.job("--profile", "reference")
        for key in ("samples", "denoise", "blur", "size", "inputs"):
            self.assertEqual(ref[key], control[key])
        self.assertNotIn("builder", control)
        base = self.job("--profile", "balanced")
        self.assertIn("studio/tune.py", base["inputs"])
        self.assertEqual(base["prefilter"], "FAST")
        for flags in (
            ["--no-blur"],
            ["--no-denoise"],
            ["--prefilter", "accurate"],
            ["--noise-threshold", ".1"],
            ["--noise-threshold", ".1", "--min-samples", "3"],
        ):
            self.assertNotEqual(self.job("--profile", "balanced", *flags)["key"], base["key"])
        self.assertEqual(self.job("--profile", "balanced", "--frame", "5")["key"], base["key"])
        self.assertNotIn("prefilter", self.job("--profile", "balanced", "--engine", "eevee"))
        for flags in (
            ["--min-samples", "2"],
            ["--noise-threshold", "nan"],
            ["--noise-threshold", ".1", "--min-samples", "7"],
            ["--engine", "eevee", "--denoise"],
            ["--no-denoise", "--prefilter", "fast"],
        ):
            with self.assertRaises(ValueError):
                self.job(*flags)

    def test_gpu_denoiser_is_explicit_and_isolated(self):
        flags = ["--profile", "balanced", "--device", "oneapi"]
        gpu = self.job(*flags, "--gpu-denoise")
        self.assertNotEqual(gpu["key"], self.job(*flags)["key"])
        self.assertTrue({"studio/tune.py", "studio/gpu_denoise.py"} <= gpu["inputs"].keys())
        for bad in (["--device", "cpu"], ["--engine", "eevee"], [*flags, "--no-denoise"]):
            with self.assertRaises(ValueError):
                self.job(*bad, "--gpu-denoise")

    def test_estimate_samples_remaining_and_reuses_stamps(self):
        self.assertEqual(
            estimate.forecast([4, 7, 8], {1: 10, 2: 10, 3: 10, 9: 2}, 5)["seconds"], 19
        )
        job = self.job("--size", "90x160")
        frames = range(1, 10)

        def measure(job, picks):
            records = []
            for n in picks:
                path = core.frame_path(job, n)
                path.parent.mkdir(parents=True, exist_ok=True)
                Image.new("RGB", (90, 160), "teal").save(path)
                record = dict(frame=n, seconds=n)
                records.append(record)
                core.write(
                    path.with_suffix(".json"),
                    dict(record, key=job["key"], sha256=core.digest(path)),
                )
            core.write(path.parent / "stats-test.json", dict(wall_s=sum(picks) + 4, frames=records))

        with patch.object(estimate, "render", side_effect=measure) as run:
            result = estimate.estimate(job, frames)
            run.assert_called_once_with(job, [2, 5, 8])
            self.assertEqual((result["seconds"], result["low"], result["high"]), (34, 16, 52))
            core.frame_path(job, 5).write_bytes(b"broken")
            self.assertEqual(estimate.estimate(job, frames)["remaining"], 7)
            self.assertEqual(estimate.estimate(job, [2, 8])["seconds"], 0)
            with self.assertRaises(ValueError):
                estimate.estimate(dict(job, key="wrong"), frames, 0)
            self.assertEqual(run.call_count, 1)
        self.assertEqual(estimate.representatives([3, 7], 9), [3, 7])

    def test_scaled_and_overlaid_export(self):
        job = dict(size=[90, 160], fps=24, folder=str(self.root))
        frames = range(7, 9)
        overlays = self.root / "overlays"
        overlays.mkdir()
        for n in frames:
            Image.new("RGB", (90, 160), (30, 60, 90)).save(core.frame_path(job, n))
            layer = Image.new("RGBA", (1080, 1920))
            layer.paste(("red" if n == 7 else "blue"), (0, 0, 100, 100))
            layer.save(overlays / f"{n:06}.png")
        size = [1080, 1920]
        key = media.overlay_key(overlays, frames, size)
        for source in (overlays, overlays / "000007.png"):
            movie = self.root / "out.mp4"
            media.encode(job, frames, movie, "libx264", False, "spline36", source)
            a, b = list(media.video_images(movie, size))
            self.assertGreater(a.getpixel((20, 20))[0], 230)
            self.assertGreater(b.getpixel((20, 20))[2 if source.is_dir() else 0], 230)
            self.assertLess(
                max(abs(x - y) for x, y in zip(b.getpixel((500, 500)), (30, 60, 90))), 6
            )
        Image.new("RGBA", tuple(size)).save(overlays / "000008.png")
        self.assertNotEqual(key, media.overlay_key(overlays, frames, size))
        with self.assertRaises(ValueError):
            media.overlay_key(overlays, frames, [90, 160])

    @unittest.skipUnless(os.environ.get("PARALLAX_INTEGRATION") == "1", "requires Blender")
    def test_live_tuned_probe_and_resume(self):
        opts = parser().parse_args(
            [
                "render",
                "000",
                "--device",
                "cpu",
                "--size",
                "144x256",
                "--profile",
                "balanced",
                "--noise-threshold",
                ".1",
                "--min-samples",
                "4",
                "--output",
                str(self.root),
            ]
        )
        job = core.settings(opts)
        self.assertEqual(estimate.estimate(job, range(30, 33), 2)["remaining"], 1)
        stats = core.render(job, range(30, 33), resume=True)
        self.assertEqual([f["frame"] for f in stats["frames"]], [31])
        self.assertEqual(core.pending(job, range(30, 33)), [])
