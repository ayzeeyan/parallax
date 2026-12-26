"""Shot 6. Closer on the iris, so it fills the phone and the plain skin stays at the edge."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "kit"))
import original

scene = original.load("eye")
NEAR = 6.8  # framed width at the start, was 8.3


class Closer(scene.stage.Camera):
    def distance(self, width):
        return super().distance(NEAR if width == 8.3 else width)


def build(blend, job):
    wide, scene.stage.Camera = scene.stage.Camera, Closer
    try:
        scene.build(blend, job)
    finally:
        scene.stage.Camera = wide
