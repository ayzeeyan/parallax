"""Opt-in scene adapter. Keep the shared worker and legacy cache keys intact."""

import runpy
import sys
from pathlib import Path


def build(scene, job):
    script = job["builder"]
    sys.path.insert(0, str(Path(script).parent))
    runpy.run_path(script)["build"](scene, dict(job, script=script))
    cycles = scene.cycles
    if "noise_threshold" in job:
        cycles.use_adaptive_sampling = True
        cycles.adaptive_threshold = job["noise_threshold"]
        cycles.adaptive_min_samples = job["min_samples"]
    if "prefilter" in job:
        cycles.denoising_prefilter = job["prefilter"]
