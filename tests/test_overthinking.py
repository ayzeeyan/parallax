"""Production 004: the edit, its shot cues, and jokes that must not arrive early."""

import importlib.util
import json
import re
import unittest
from pathlib import Path

HOME = Path(__file__).resolve().parents[1] / "projects/004-the-department-of-overthinking"
read = lambda path: json.loads(path.read_text(encoding="utf8"))  # noqa: E731
LINE = read(HOME / "timeline.json")
CUES = {name: read(HOME / name / "cue.json") for name, _, _ in LINE["shots"]}
SPAN = {name: (start, start + seconds) for name, start, seconds in LINE["shots"]}

spec = importlib.util.spec_from_file_location("p004_motion", HOME / "kit/motion.py")
motion = importlib.util.module_from_spec(spec)
spec.loader.exec_module(motion)


def plain(text):
    return re.sub(r"[^a-z' ]", "", text.lower().replace("-", " ")).split()


class Overthinking(unittest.TestCase):
    def test_shots_fill_the_film_on_whole_frames(self):
        at = 0
        for name, start, seconds in LINE["shots"]:
            self.assertAlmostEqual(start, at, places=6)
            self.assertAlmostEqual(seconds * 30, round(seconds * 30), places=6)
            self.assertEqual(read(HOME / name / "project.json")["seconds"], seconds)
            at += seconds
        self.assertAlmostEqual(at, LINE["seconds"], places=6)
        self.assertLessEqual(at, 60)

    def test_shot_inputs_exist_and_leave_the_edit_out(self):
        """Moving a cut must never re-render a frame."""
        for name in CUES:
            inputs = read(HOME / name / "project.json")["inputs"]
            self.assertTrue(all((HOME.parents[1] / path).exists() for path in inputs), name)
            self.assertFalse([path for path in inputs if "timeline" in path or "captions" in path])

    def test_moments_happen_inside_their_shot(self):
        for name, cue in CUES.items():
            seconds = SPAN[name][1] - SPAN[name][0]
            for key in ("buzz", "alarm", "flip", "stamp", "clamp", "sign", "lift"):
                value = cue.get(key)
                if isinstance(value, (int, float)):
                    self.assertTrue(0 <= value < seconds, f"{name} {key}")

    def test_stamp_waits_until_the_slip_is_read(self):
        for shot, least in (("slip", 0.9), ("quit", 0.6)):
            self.assertGreaterEqual(CUES[shot]["stamp"] - CUES[shot]["offer"][1], least)
        self.assertGreaterEqual(SPAN["slip"][1] - SPAN["slip"][0] - CUES["slip"]["stamp"], 1.5)

    def test_verdict_prints_each_word_as_it_is_spoken(self):
        words = [SPAN["verdict"][0] + at for at in CUES["verdict"]["words"]]
        self.assertAlmostEqual(words[0], LINE["voice"]["hate"], delta=0.05)
        self.assertEqual(words, sorted(words))

    def test_captions_spell_the_script_and_spoil_nothing(self):
        phrases = read(HOME / "captions.json")["phrases"]
        said = {}
        for phrase in phrases:
            said.setdefault(phrase["line"], []).extend(word for _, text in phrase["rows"] for word in plain(text))
        script = {key: text.replace("*", "").replace("_", "") for key, text, _ in read(HOME / "script.json")["lines"]}
        self.assertEqual(set(said), set(script))
        for key, text in script.items():
            self.assertEqual(said[key], plain(text), key)
        drawn = " ".join(text for p in phrases if not p.get("silent") for _, text in p["rows"]).lower()
        for secret in ("denied", "nvm", "i quit", "busy", "hate"):
            self.assertNotIn(secret, drawn)

    def test_board_remembers(self):
        self.assertEqual([CUES[shot]["digits"] for shot in ("days", "calm", "relapse")], [["1", "0"], ["0", "1"], ["1", "0"]])

    def test_overshoot_starts_and_ends_at_rest(self):
        self.assertAlmostEqual(motion.ring(1.0, 1.0, 5, 9), 0)
        self.assertAlmostEqual(motion.ring(0.5, 1.0, 5, 9), 0)
        self.assertLess(abs(motion.ring(4.0, 1.0, 5, 9)), 1e-3)


if __name__ == "__main__":
    unittest.main()
