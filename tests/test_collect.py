import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from PIL import Image, PngImagePlugin

from tools.collect_submissions import collect_submissions


class CollectSubmissionsTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.output = self.root / "reports" / "blind"
        self.key = self.root / "reports" / "private-key.json"
        for participant in ("001-astra", "001-opus", "001-sonnet"):
            folder = self.root / "exports" / participant / "submission"
            folder.mkdir(parents=True)
            metadata = PngImagePlugin.PngInfo()
            metadata.add_text("Author", participant)
            Image.new("RGB", (12, 20), (30, 80, 150)).save(folder / f"{participant}-hero.png", pnginfo=metadata)

    def tearDown(self):
        self.temp.cleanup()

    def test_blind_collection_renames_files_strips_metadata_and_keeps_private_key(self):
        mapping = collect_submissions(self.root, output=self.output, key_file=self.key)
        self.assertEqual(set(mapping), {"001-astra", "001-opus", "001-sonnet"})
        self.assertEqual(json.loads(self.key.read_text(encoding="utf-8")), mapping)
        self.assertEqual({p.name for p in self.output.iterdir()}, set(mapping.values()))
        for folder in self.output.iterdir():
            media = list(folder.iterdir())
            self.assertEqual([p.name for p in media], ["asset-001.png"])
            with Image.open(media[0]) as image:
                self.assertNotIn("Author", image.info)

    def test_refuses_to_replace_existing_blind_material(self):
        self.output.mkdir(parents=True)
        marker = self.output / "keep.txt"
        marker.write_text("keep", encoding="utf-8")
        with self.assertRaises(FileExistsError):
            collect_submissions(self.root, output=self.output, key_file=self.key)
        self.assertTrue(marker.exists())

    def test_requires_all_three_submission_folders_before_creating_output(self):
        missing = self.root / "exports" / "001-sonnet" / "submission"
        for child in missing.iterdir():
            child.unlink()
        missing.rmdir()
        with self.assertRaises(FileNotFoundError):
            collect_submissions(self.root, output=self.output, key_file=self.key)
        self.assertFalse(self.output.exists())
        self.assertFalse(self.key.exists())

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "FFmpeg tools are not installed")
    def test_video_is_copied_and_common_container_metadata_is_removed(self):
        source = self.root / "exports" / "001-astra" / "submission" / "named-video.mp4"
        subprocess.run(
            [shutil.which("ffmpeg"), "-hide_banner", "-loglevel", "error", "-y", "-f", "lavfi",
             "-i", "color=c=navy:s=160x284:r=2", "-t", "1", "-c:v", "libx264",
             "-pix_fmt", "yuv420p", "-metadata", "title=001-astra",
             "-metadata:s:v:0", "title=001-astra", str(source)],
            check=True,
        )
        mapping = collect_submissions(self.root, output=self.output, key_file=self.key)
        copied = self.output / mapping["001-astra"] / "asset-002.mp4"
        result = subprocess.run(
            [shutil.which("ffprobe"), "-v", "error", "-show_entries",
             "format=duration:format_tags=title:stream_tags=title",
             "-of", "json", str(copied)], check=True, capture_output=True, text=True,
        )
        info = json.loads(result.stdout)
        self.assertGreater(float(info["format"]["duration"]), 0)
        self.assertNotIn("title", info["format"].get("tags", {}))
        self.assertNotIn("title", info["streams"][0].get("tags", {}))


if __name__ == "__main__":
    unittest.main()
