"""Isolated Phase 0C experiment on the film only. The source production stays frozen."""

import math
import runpy
import sys
from pathlib import Path


def build(scene, job):
    source = Path(__file__).resolve().parents[1] / "001-optical-assembly/opus"
    sys.path.insert(0, str(source))
    original = runpy.run_path(str(source / "scene.py"))
    original["build"](scene, job)
    # The leading edge is negative until after 1.75s. Gain is zero from 3.95s.
    # Leave at least one full frame for shutter and interpolated socket keys.
    start = math.floor(original["HEAD"][0][0] * job["fps"])
    end = math.ceil(original["BEAM"][-1][0] * job["fps"]) + 2
    obj = scene.objects["Traced light"]
    for frame, hidden in ((1, True), (start, False), (end, True)):
        obj.hide_render = hidden
        obj.keyframe_insert("hide_render", frame=frame)
