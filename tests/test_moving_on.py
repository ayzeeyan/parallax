"""Production 003: the machine's clock and its edit."""

import importlib.util
import json
import unittest
from pathlib import Path

HOME = Path(__file__).resolve().parents[1] / "projects/003-how-to-move-on"


def load(path):
    spec = importlib.util.spec_from_file_location("p003_" + path.stem, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


story = load(HOME / "kit/story.py")
line = json.loads((HOME / "timeline.json").read_text(encoding="utf8"))
FRAMES = [n / 30 for n in range(round(line["seconds"] * 30))]


class MovingOn(unittest.TestCase):
    def test_counter_never_arrives_and_ends_at_zero(self):
        self.assertLess(max(story.count(t) for t in FRAMES), 100)
        self.assertGreater(story.count(story.THUMP - 0.05), 99.8)
        self.assertAlmostEqual(story.count(story.END), 0, places=3)

    def test_drums_carry_like_an_odometer(self):
        units, tens, hundreds = story.drums(5.0)
        self.assertAlmostEqual(units % 10, 9, places=2)
        self.assertAlmostEqual(tens, 9, places=2)
        self.assertAlmostEqual(hundreds, 0, places=2)
        self.assertEqual([round(x, 3) for x in story.drums(story.END)], [0, 0, 0])

    def test_nothing_moves_after_the_message(self):
        first = line["still_from"]["hey"]
        moments = [story.HEY + (first - 1) / 30, story.HEY + 1.5, 15.19]
        for part in (story.count, story.eye, story.door, story.needle, story.heart, story.screen, lambda t: story.spin(t, 4.2)):
            values = [float(part(t)) for t in moments]
            self.assertAlmostEqual(min(values), max(values), places=6)

    def test_message_is_not_spoiled(self):
        self.assertTrue(all(story.screen(t) == 0 for t in FRAMES if t < story.HEY - 1e-6))
        spoken = " ".join(text for p in json.loads((HOME / "captions.json").read_text(encoding="utf8"))["phrases"] for _, text in p["rows"])
        self.assertNotIn("hey", spoken.lower().split())

    def test_shots_fill_the_film(self):
        at = 0
        for name, start, seconds in line["shots"]:
            self.assertAlmostEqual(start, at, places=6)
            self.assertEqual(json.loads((HOME / name / "project.json").read_text(encoding="utf8"))["seconds"], seconds)
            at += seconds
        self.assertAlmostEqual(at, line["seconds"], places=6)
        self.assertEqual(line["seconds"], story.END)


if __name__ == "__main__":
    unittest.main()
