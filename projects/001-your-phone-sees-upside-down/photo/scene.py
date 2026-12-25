"""The photograph the phone takes. Render at 1200x1600, frame 1, then copy to assets/photo.png."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "kit"))
import coast  # noqa: E402
import stage  # noqa: E402


def lights(root=None, scale=1.0):
    made = [
        stage.softbox("Afterglow", (-70, 60, 34), (60, 46), 95000, (1, 0.50, 0.24), (0, 0, 14)),
        stage.softbox("Cool sky", (40, -70, 60), (80, 60), 62000, (0.52, 0.72, 1.0), (0, 0, 12)),
    ]
    return made


def build(scene, job):
    stage.finish(scene, exposure=0.35, bloom=0.30, threshold=1.2, size=0.55, vignette=0.12, grain=0)
    parts = coast.build(job["seed"])
    coast.world_light(scene.world)
    parts["turn"].rotation_euler.z = 0.42
    lights()
    cam = stage.Camera(scene, lens=64)
    for f, _ in stage.times(job):
        cam.pose(f, (5.5, -66, 5.4), (4.6, 0, 14.4), up=(0, 0, 1), blur=0.0001)
