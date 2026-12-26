"""Shot 1. The noise is all around. The camera puts the headphone on, and the copy starts."""

import sys
from pathlib import Path

HOME = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(HOME / "kit"), str(HOME.parent / "001-your-phone-sees-upside-down/kit")]
import room  # noqa: E402

START = 0.0


def view(t):
    return room.pose(t / 3.3)


def build(scene, job):
    room.build(scene, job, START, view)
