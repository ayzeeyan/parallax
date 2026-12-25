"""Run from the project root. All writes go to temporary directories."""

import importlib.util
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image, ImageChops, ImageStat

from studio import core, media

spec = importlib.util.spec_from_file_location("cli", core.ROOT / "studio.py")
cli = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cli)


class PipelineTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="parallax check ")
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.job = dict(
            id="test", key="abc", size=[90, 160], fps=30, folder=str(self.root), count=3
        )

    def make(self, n, color="teal", size=(90, 160)):
        p = core.frame_path(self.job, n)
        Image.new("RGB", size, color).save(p)
        core.write(p.with_suffix(".json"), dict(key="abc", frame=n, sha256=core.digest(p)))
        return p

    def test_discovery_and_duplicate(self):
        core.write(self.root / "projects/new/project.json", {"id": "new"})
        self.assertEqual(set(core.projects(self.root)), {"new"})
        core.write(self.root / "benchmarks/test/project.json", {"id": "new"})
        with self.assertRaises(ValueError):
            core.projects(self.root)

    def test_executable_override_with_spaces_and_missing_override(self):
        name = "PARALLAX_BLENDER"
        fake = self.root / "file with spaces.exe"
        fake.touch(mode=0o755)
        with patch.dict(os.environ, {name: str(fake)}):
            self.assertEqual(Path(core.executable("blender")), fake)
            fake.unlink()
            with self.assertRaisesRegex(ValueError, name):
                core.executable("blender")

    def test_ranges_and_time(self):
        self.assertEqual(core.frame_count("3.5", 60), 210)
        self.assertEqual(len(core.selection(90, frames="30-90")), 61)
        self.assertEqual(list(core.selection(72, frame=72)), [72])
        for bad in ("0-1", "3-2", "1-6", "1:3"):
            with self.assertRaises(ValueError):
                core.selection(5, frames=bad)
        with self.assertRaises(ValueError):
            core.frame_count(".01", 24)

    def test_profile_key_excludes_subset_includes_settings_and_source(self):
        def job(*args):
            parsed = cli.parser().parse_args(["render", "000", "--device", "cpu", *args])
            with (
                patch.object(core, "output", return_value="Blender 5.3"),
                patch.object(core, "executable", return_value="b"),
            ):
                return core.settings(parsed)

        base = job()
        self.assertEqual(job("--frame", "6")["key"], base["key"])
        self.assertEqual(job("--profile", "production")["size"], [1080, 1920])
        for arg, value in [
            ("--samples", "18"),
            ("--fps", "60"),
            ("--size", "90x160"),
            ("--variant", "macro"),
        ]:
            self.assertNotEqual(base["key"], job(arg, value)["key"])
        with patch.object(core, "digest", return_value="changed"):
            self.assertNotEqual(base["key"], job()["key"])
        with self.assertRaises(ValueError):
            job("--size", "41x70")

    def test_resume_rejects_bad_png_stamps_dimensions_and_renamed_frames(self):
        self.make(1)
        self.make(2).write_bytes(b"incomplete")
        self.make(3, size=(20, 20))
        self.make(4).with_suffix(".json").write_text("{")
        self.make(5).with_suffix(".json").write_text(self.make(1).with_suffix(".json").read_text())
        (self.root / "000006.part.png").write_bytes(b"partial")
        self.assertEqual(core.pending(self.job, range(1, 7)), [2, 3, 4, 5, 6])
        self.assertEqual(core.pending(dict(self.job, key="other"), [1]), [1])
        self.assertEqual(core.frame_path(self.job, 1).name, "000001.png")

    def test_black_and_duplicate_are_warnings_missing_is_error(self):
        self.make(1, "black")
        self.make(2, "black")
        args = cli.parser().parse_args(["validate", "000"])
        report = dict(warnings=[], errors=[])
        media.inspect_frames(self.job, range(1, 4), args, report, self.root)
        self.assertEqual((len(report["errors"]), len(report["warnings"])), (1, 3))
        args.allow_black = args.allow_holds = True
        report = dict(warnings=[], errors=[])
        media.inspect_frames(self.job, range(1, 3), args, report, self.root)
        self.assertEqual(report, dict(warnings=[], errors=[]))

    def test_encode_subset_and_verification(self):
        with patch.object(media, "executable", return_value="ffmpeg"):
            cmd = media.encode_command(
                self.job, range(7, 10), self.root / "clip.mp4", "libx264", False
            )
        self.assertIn(str(self.root / "%06d.png"), cmd)
        for k, v in [
            ("-frames:v", "3"),
            ("-start_number", "7"),
            ("-framerate", "30"),
            ("-pix_fmt", "yuv420p"),
        ]:
            self.assertEqual(cmd[cmd.index(k) + 1], v)
        stream = dict(
            width=90,
            height=160,
            codec_name="h264",
            pix_fmt="yuv420p",
            color_range="tv",
            color_space="bt709",
            color_primaries="bt709",
            color_transfer="bt709",
            nb_read_frames="3",
            duration=".100000",
            avg_frame_rate="30/1",
            r_frame_rate="30/1",
        )
        media.check_stream(stream, self.job, 3)
        for k, v in [
            ("duration", "1"),
            ("avg_frame_rate", "24/1"),
            ("color_range", "pc"),
            ("nb_read_frames", "2"),
            ("width", 180),
        ]:
            with self.assertRaises(ValueError):
                media.check_stream({**stream, k: v}, self.job, 3)

    def test_sheet_and_samples_include_endpoints(self):
        picks = media.sample_indices(range(12, 90))
        self.assertEqual((picks[0], picks[-1], len(set(picks))), (12, 89, 9))
        media.review([(n, Image.new("RGB", (90, 160), "blue")) for n in picks], self.root, True)
        with Image.open(self.root / "contact.png") as im:
            self.assertEqual(im.size, (648, 1212))
        with Image.open(self.root / "mobile.png") as im:
            self.assertEqual(im.size, (360, 640))
            with Image.open(self.root / "safe.png") as guide:
                self.assertIsNotNone(ImageChops.difference(guide, im).getbbox())

    def test_failed_encoder_does_not_replace_existing_movie(self):
        dest = self.root / "movie.mp4"
        dest.write_bytes(b"preserve me")
        with (
            patch.object(media, "output", side_effect=RuntimeError("failed")),
            patch.object(media, "executable", return_value="ffmpeg"),
        ):
            with self.assertRaisesRegex(RuntimeError, "failed"):
                media.encode(self.job, range(1, 4), dest, "libx264", False)
        self.assertEqual(dest.read_bytes(), b"preserve me")

    def test_ffmpeg_round_trip_and_extraction(self):
        colors = [(20, 30, 40), (116, 128, 130), (230, 135, 79)]
        for n, c in enumerate(colors, 1):
            self.make(n, c)
        video = self.root / "trip.mp4"
        media.encode(self.job, range(1, 4), video, "libx264", True)
        images = list(media.video_images(video, self.job["size"]))
        self.assertEqual(len(images), 3)
        for image, color in zip(images, colors):
            self.assertLess(max(abs(a - b) for a, b in zip(image.getpixel((12, 12)), color)), 5)
        video.write_bytes(b"bad video")
        with self.assertRaises(RuntimeError):
            media.probe(video, self.job, 3)


@unittest.skipUnless(
    os.environ.get("PARALLAX_INTEGRATION") == "1", "set PARALLAX_INTEGRATION=1 for real Blender"
)
class BlenderTests(unittest.TestCase):
    def test_recovery_rebuild_and_propagation(self):
        with tempfile.TemporaryDirectory(prefix="studio render ") as tmp:
            args = cli.parser().parse_args(
                [
                    "render",
                    "000",
                    "--profile",
                    "draft",
                    "--size",
                    "144x256",
                    "--device",
                    "cpu",
                    "--output",
                    tmp,
                ]
            )
            job = core.settings(args)
            frames = range(32, 35)
            # Stop the live Blender worker at a write boundary after two verified frames.
            decode = core.decode

            def interrupt(path, size):
                if path.name == "000034.part.png":
                    raise KeyboardInterrupt()
                return decode(path, size)

            with (
                patch.object(core, "decode", side_effect=interrupt),
                self.assertRaises(KeyboardInterrupt),
            ):
                core.render(job, frames, save=True)
            self.assertEqual(core.pending(job, frames), [34])
            self.assertTrue((Path(job["folder"]) / "scene.blend").is_file())
            before = core.verified(job, 33)
            untouched = core.frame_path(job, 32).stat().st_mtime_ns
            core.frame_path(job, 33).write_bytes(b"truncated")
            core.frame_path(job, 34).with_suffix(".part.png").write_bytes(b"aborted")
            stats = core.render(job, frames, resume=True)
            self.assertEqual([s["frame"] for s in stats["frames"]], [33, 34])
            self.assertEqual(core.frame_path(job, 32).stat().st_mtime_ns, untouched)
            delta = ImageStat.Stat(ImageChops.difference(before, core.verified(job, 33)))
            self.assertLess(max(delta.mean), 1)
            self.assertEqual(core.pending(job, frames), [])
            bad = Path(tmp) / "broken.py"
            bad.write_text("raise RuntimeError('deliberate Blender failure')")
            with self.assertRaisesRegex(RuntimeError, "exit 7"):
                core.render(dict(job, script=str(bad)), [34])
