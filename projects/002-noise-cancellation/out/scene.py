"""Shot 5. Shot 1 backwards: out of the quiet cup into the noise that never stopped, and home to the first frame."""

import sys
from pathlib import Path

HOME = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(HOME / "kit"), str(HOME.parent / "001-your-phone-sees-upside-down/kit")]
import room  # noqa: E402

START = 33.0


def view(t):
    return room.pose(1 - (t - 0.4) / 4.5)


def build(scene, job):
    room.build(scene, job, START, view)
