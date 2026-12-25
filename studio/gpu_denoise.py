"""Explicit oneAPI denoising path. CPU-prefilter jobs keep their existing identity."""

import runpy
from pathlib import Path


def build(scene, job):
    runpy.run_path(str(Path(__file__).with_name("tune.py")))["build"](scene, job)
    scene.cycles.denoising_use_gpu = True
