"""The frozen 001-opus film, rebuilt unchanged so any engine can render the same frames.

Only descriptive notes are added. They tell Prism what the procedural node graphs do.
Cycles ignores them.
"""

import json
import runpy
import sys
from pathlib import Path

import bpy

SOURCE = Path(__file__).resolve().parents[2] / "benchmarks/001-optical-assembly/opus"
BLOOM = {"threshold": 1.1, "strength": 0.22, "size": 0.45}


def describe(name, **values):
    bpy.data.materials[name]["prism"] = json.dumps(values)


def annotate(scene):
    describe("Turned titanium", turned=26, bump=0.004, noise_scale=0)
    describe("Bottle green ceramic", vary=0.08, vary_scale=0.35)
    describe("Traced light", kind="beam", head="Value", gain="Value.001")
    stack = [f"Projected scene {i}" for i in range(8)]
    describe("Image sensor", kind="image", images=stack, focus="Value", gain="Value.001")
    for light in bpy.data.lights:
        light["prism"] = json.dumps({"feather": 1.7})
    scene["prism"] = json.dumps({"bloom": BLOOM, "clamp": 6})


def original(scene, job):
    """Build the submitted film and return its module namespace."""
    sys.path.insert(0, str(SOURCE))
    build = runpy.run_path(str(SOURCE / "scene.py"))["build"]
    build(scene, dict(job, variant="film"))
    annotate(scene)
    return build.__globals__


def build(scene, job):
    original(scene, job)
