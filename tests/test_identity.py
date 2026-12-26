"""Captions, grade, score tools and the Production 001B clock. Fast, no renderer or model needed."""

import importlib.util
import sys
import unittest
from pathlib import Path

import numpy as np

from studio import captions, grade, score

HOME = Path(__file__).resolve().parents[1] / "projects/001b-your-phone-sees-upside-down"


def load(path):
    spec = importlib.util.spec_from_file_location(path.stem, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Identity(unittest.TestCase):
    def setUp(self):
        self.face = captions.Type(HOME / "assets/MonaSans.ttf")
        self.words = {"a": {"heard": [["Light", 0.0, 0.2], ["goes", 0.2, 0.5], ["down.", 0.6, 1.0]]}}

    def block(self, rows, **extra):
        return captions.layout({"phrases": [dict(line="a", rows=rows, **extra)]}, {"a": 1.0}, self.words, self.face, end=9)

    def test_caption_stays_in_the_safe_area(self):
        blocks = self.block([["lead", "Light goes"], ["key:amber", "down."]])
        im = np.asarray(captions.frame(blocks, [], 2.2, self.face))
        ys, xs = np.nonzero(im[..., 3] > 200)
        self.assertGreaterEqual(xs.min(), 60)
        self.assertLessEqual(xs.max(), 900)
        self.assertGreater(ys.min(), 200)
        self.assertEqual(tuple(im[im[..., 3] == 255].max(0)[:3]), tuple(np.maximum(captions.TONES["amber"], captions.TONES["plain"])))

    def test_caption_arrives_with_its_word_and_leaves(self):
        blocks = self.block([["lead", "Light goes"], ["key", "down."]])
        seen = lambda t: int((np.asarray(captions.frame(blocks, [], t, self.face))[..., 3] > 200).sum())  # noqa: E731
        self.assertEqual(seen(0.8), 0)
        self.assertLess(seen(1.5), seen(2.0))
        self.assertEqual(seen(blocks[0]["off"] + 0.05), 0)

    def test_long_key_shrinks_to_fit(self):
        words = {"a": {"heard": [["extraordinarily", 0, 1], ["complicated", 1, 2]]}}
        spec = {"phrases": [dict(line="a", rows=[["key", "extraordinarily complicated"]])]}
        row = captions.layout(spec, {"a": 0}, words, self.face)[0]["rows"][0]
        self.assertLess(row["size"], captions.STYLE["key"]["size"])

    def test_wrong_or_missing_words_fail(self):
        with self.assertRaises(ValueError):
            self.block([["lead", "Light goes up."]])
        with self.assertRaises(ValueError):
            self.block([["lead", "Light goes"]])

    def test_grade_is_subtle_neutral_and_monotone(self):
        ramp = np.repeat(np.linspace(0, 1, 256)[:, None], 3, 1)
        out = grade.look(ramp)
        self.assertLess(np.abs(out - ramp).max(), 0.07)
        self.assertTrue((np.diff(out @ grade.LUMA) >= -1e-6).all())
        self.assertLess(np.abs(out[[0, -1]] - ramp[[0, -1]]).max(), 1e-6)

    def test_score_wraps_and_limits(self):
        track = score.Track(1.0)
        track.add(0.9, np.ones(round(0.2 * score.SR)), 1.0)
        self.assertGreater(track.out()[100].min(), 0.5)
        loud = np.random.default_rng(1).standard_normal((score.SR, 2))
        out, reduction = score.limit(loud, 0.8)
        self.assertLess(score.true_peak(out), 0.86)
        self.assertLess(reduction, 0)

    def test_string_is_in_tune(self):
        for note in (50, 62, 74):
            x = score.string(np.random.default_rng(2), note, 0.8, 0.1, 1.4)
            n = 1 << 19
            spec = np.abs(np.fft.rfft(x * np.hanning(len(x)), n))
            f = np.arange(len(spec)) * score.SR / n
            near = (f > score.hz(note) * 0.94) & (f < score.hz(note) * 1.06)
            cents = 1200 * np.log2(f[near][spec[near].argmax()] / score.hz(note))
            self.assertLess(abs(cents), 8, note)

    def test_reused_shots_never_repeat_a_frame(self):
        sys.path.insert(0, str(HOME / "post"))
        edit = load(HOME / "post/edit.py")
        last = dict(world=171, home=60)
        for shot in edit.LINE["reuse"]:
            picks = [round(edit.moment(shot)(k / 30) * 30) + 1 for k in range(round(edit.SPAN[shot] * 30))]
            steps = np.diff(picks)
            self.assertTrue(((steps >= 1) & (steps <= 3)).all(), shot)
            self.assertLessEqual(picks[-1], last[shot])

    def test_clock_never_runs_backwards(self):
        sys.path.insert(0, str(HOME / "kit"))
        warp = load(HOME / "kit/warp.py")
        for shot, points in warp.MAPS.items():
            at = warp.curve(points)
            values = [at(t) for t in np.linspace(0, points[-1][0], 400)]
            self.assertTrue(all(b >= a - 1e-9 for a, b in zip(values, values[1:])), shot)
            self.assertAlmostEqual(at(warp.inverse(at, points[1][1], points[-1][0])), points[1][1], places=5)


if __name__ == "__main__":
    unittest.main()
