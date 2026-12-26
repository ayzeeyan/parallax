"""Production 002: the signals behind the picture and the sound, the clean captions and the graph. No renderer needed."""

import importlib.util
import json
import sys
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

from studio import captions

HOME = Path(__file__).resolve().parents[1] / "projects/002-noise-cancellation"


def load(path):
    spec = importlib.util.spec_from_file_location("p002_" + path.stem, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


class NoiseCancellation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.drone = load(HOME / "kit/drone.py")
        cls.face = captions.Type(HOME / "assets/MonaSans.ttf")

    def test_noise_and_copy_nearly_cancel_and_neither_is_quiet(self):
        phase = np.linspace(0, 2 * np.pi, 2000)
        noise, copy = self.drone.wave(phase), self.drone.copy(phase)
        self.assertGreater(copy.std(), 0.9 * noise.std())
        self.assertLess(np.abs(noise + copy).max(), 0.06 * np.abs(noise).max())
        self.assertGreater(np.abs(noise + copy).max(), 0)  # never presented as perfect

    def test_beads_crowd_where_pressure_is_high(self):
        phase = np.linspace(0, 2 * np.pi, 4001)
        squeeze = -np.gradient(self.drone.push(phase), phase)  # crowding is the negative slope of displacement
        self.assertLess(np.abs(squeeze - self.drone.wave(phase))[2:-2].max(), 0.01)

    def test_picture_and_sound_loop(self):
        d, line = self.drone, json.loads((HOME / "timeline.json").read_text(encoding="utf8"))
        self.assertEqual(d.SECONDS, line["seconds"])
        for cycles in (d.F0 * d.SECONDS, d.turn(d.SECONDS) / (2 * np.pi)):
            self.assertAlmostEqual(cycles, round(cycles), places=6)
        for keys in (d.NOISE, d.COPY):
            self.assertEqual(float(d.level(keys, 0.0)), float(d.level(keys, d.SECONDS)))

    def test_shots_fill_the_timeline_on_the_beat(self):
        line, at = json.loads((HOME / "timeline.json").read_text(encoding="utf8")), 0
        for name, start, seconds in line["shots"]:
            self.assertAlmostEqual(start, at)
            self.assertAlmostEqual(start / 0.6, round(start / 0.6), places=6)
            self.assertEqual(json.loads((HOME / name / "project.json").read_text(encoding="utf8"))["seconds"], seconds)
            at = start + seconds
        self.assertAlmostEqual(at, line["seconds"])

    def test_clean_reveal_is_sharp_and_leaves_the_first_style_alone(self):
        words = {"a": {"heard": [["Quiet", 0.0, 0.4]]}}
        spec = {"phrases": [dict(line="a", rows=[["key", "Quiet"]])]}
        colours = {}
        for name, style in (("clean", captions.CLEAN), ("rack", captions.STYLE)):
            blocks = captions.layout(spec, {"a": 1.0}, words, self.face, style, end=3)
            im = np.asarray(captions.frame(blocks, [], 1.0, self.face, style), int)
            seen = im[im[..., 3] > 40]
            bright = seen[seen[:, :3].max(1) > 120]
            colours[name] = 0 if not len(bright) else int(np.ptp(bright[:, :3], axis=1).max())
        self.assertLess(colours["clean"], 20)  # no coloured ghosts while the word arrives
        self.assertGreater(colours["rack"], 40)

    def test_phrase_can_hold_while_the_next_arrives(self):
        words = {"a": {"heard": [["One", 0, 0.3]]}, "b": {"heard": [["Two", 0, 0.3]]}}
        spec = {"phrases": [dict(line="a", rows=[["key", "One"]], hold=True, until=4), dict(line="b", y=600, rows=[["key", "Two"]], until=4)]}
        first, second = captions.layout(spec, {"a": 1, "b": 2}, words, self.face, captions.CLEAN, end=5)
        self.assertEqual((first["off"], second["off"]), (4, 4))

    def test_graph_becomes_flat_when_the_signals_meet(self):
        scope = load(HOME / "post/scope.py")

        def height(t):
            canvas = Image.new("RGBA", (captions.W, captions.H))
            scope.draw(canvas, t, self.face)
            lit = np.asarray(canvas).astype(int)[scope.MID - 95 : scope.MID + 120, 200:800]
            return np.ptp(np.nonzero((lit[..., 3] > 200) & (lit[..., :3].max(-1) > 200))[0])

        self.assertGreater(height(23.0), 90)
        self.assertLess(height(27.0), 24)

    def test_graph_and_clap_move_towards_the_ear(self):
        scope = load(HOME / "post/scope.py")
        x = np.arange(84, 913, 1.0)
        for t in (22.0, scope.drone.CLAP):
            row = 1 if t < 24 else 0
            a, b = (scope.signals(s, x)[row] for s in (t, t + 1 / 30))
            shift = {d: np.abs(np.roll(a, d) - b)[120:-120].mean() for d in range(-60, 61)}
            self.assertGreater(min(shift, key=shift.get), 0)


if __name__ == "__main__":
    unittest.main()
