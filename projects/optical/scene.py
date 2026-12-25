"""One continuous turn around a phone camera, for the Prism renderer.

An eye opens, light falls through real lenses, and a city lands upside down. Orbiting half
a turn stands it upright. The other half closes the module back into the first frame.
Geometry, lens design and picture come from 001-opus. Timing, camera, light and finish are new.
"""

import json
import runpy
from math import cos, pi, radians, sin
from pathlib import Path

import bpy
import city
import numpy as np
from mathutils import Vector

BASE = Path(__file__).resolve().parents[2] / "benchmarks/phase00d/scene.py"
LENGTH = 14.0

# Seconds. The first and last values of every track agree, so the film loops.
OPEN, CLOSE = 0.80, 10.75
VIEW = dict(
    size=[(0, 9.6), (0.8, 11.6), (2.5, 46.5), (3.1, 45), (4.6, 29), (5.8, 17.2), (6.9, 16.0),
          (8.2, 17.0), (9.8, 13.6), (10.8, 13.0), (12.2, 18.5), (LENGTH, 9.6)],
    z=[(0, 1.55), (0.8, 1.7), (2.5, 19.4), (3.2, 19.8), (4.5, 11.5), (5.75, 1.9), (6.9, 1.4), (10.8, 1.0), (12.2, 2.6), (13.5, 1.55)],
    azimuth=[(0, -93), (0.8, -91), (2.6, -74), (4.8, -68), (6.9, -63), (9.7, 95), (10.7, 99), (13.8, 267)],
    elevation=[(0, 70), (0.8, 69), (2.5, 17), (4.3, 19), (5.8, 43), (6.9, 46), (9.8, 48), (10.8, 49), (13.5, 70)],
    lens=[(0, 0.3), (0.8, 0.3), (1.9, 0.5), (4.5, 0.5), (6.0, 0.4), (10.5, 0.4), (13.0, 0.3)],
)  # fmt: skip
HEAD = [(2.15, -0.1), (3.3, 0.24), (5.65, 1.12)]
BEAM = [(2.1, 1), (5.5, 1), (6.0, 0.4), (6.5, 0)]
FOCUS = [(1.4, 8), (1.6, 7), (5.2, 7), (5.55, 6.2), (6.15, 0), (6.3, 0.8), (6.52, 0),
         (10.9, 0), (12.3, 8), (LENGTH, 8)]
IMAGE = [(0, 2.0), (0.75, 2.0), (1.35, 0), (5.1, 0), (5.6, 1.4), (6.4, 1.8), (11.2, 1.8), (12.8, 2.0)]
LIFT = [(4.9, 0), (5.9, 3.6), (6.6, 3.6), (7.5, 6.6), (8.8, 6.6), (9.8, 4.6)]  # clears the orbiting view
BANK = [(6.8, 1), (7.4, 0.12), (8.8, 0.12), (9.8, 0.7)]  # keeps its reflection off the picture mid-turn
EDGE = [(6.9, 1), (7.6, 0.55), (8.4, 0.55), (9.3, 1)]
KICKER = [(8.0, 1), (9.6, 2.4), (11.0, 2.4), (12.8, 1)]


FILL = [(8.4, 0), (9.7, 1), (10.9, 1), (12.1, 0)]  # lights the horizontal metal once the view has turned


def add_fill(scene, base, note_light):
    fill = base["softbox"]("Return fill", (4, -34, 46), (44, 16), 1, (1, 0.94, 0.86), (0, 0, 0))
    fill.data["prism"] = note_light
    return fill


def animate(scene, job, base):
    curve, settle, smooth = base["curve"], base["settle"], base["smooth"]
    parts, spread = base["PARTS"], base["SPREAD"]

    def opened(name, t):
        i = parts.index(name)
        back = smooth((t - CLOSE - 0.055 * (len(parts) - 1 - i)) / 1.35)
        return settle((t - OPEN - 0.075 * i) / 1.55) * (1 - back)

    def shift(name, t):
        amount = opened(name, t)
        z = spread[name] * amount
        if name.startswith("L"):  # focus travel follows the blur on the sensor
            z += curve([(5.6, 0), (6.15, -1.0), (6.3, -0.86), (6.52, -0.9)], t) * amount
        return z if name == "sensor" else z + curve(LIFT, t) * amount

    beam = bpy.data.objects["Traced light"]
    keys = beam.data.shape_keys.key_blocks
    light_nodes = bpy.data.materials["Traced light"].node_tree
    picture_nodes = bpy.data.materials["Image sensor"].node_tree
    lamps = {o.name: o for o in scene.objects if o.type == "LIGHT"}
    bank, kicker, sweep = lamps["Overhead bank"], lamps["Front kicker"], lamps["Moving glint"]
    edge = lamps["Left edge"]
    fill = add_fill(scene, base, bank.data["prism"])
    cam = scene.camera
    rig = {name: scene.objects[name] for name in parts}
    moving = [cam, sweep, *rig.values()]
    for owner in (*moving, cam.data, beam.data.shape_keys, light_nodes, picture_nodes, bank.data, kicker.data):
        owner.animation_data_clear()
    tracks = (
        (picture_nodes.nodes["Value"].outputs[0], FOCUS, 1),
        (picture_nodes.nodes["Value.001"].outputs[0], IMAGE, 1),
        (light_nodes.nodes["Value"].outputs[0], HEAD, 1),
        (light_nodes.nodes["Value.001"].outputs[0], BEAM, 0.5),
    )
    for f in range(1, job["count"] + 1):
        t = (f - 1) / job["fps"]
        view = {k: curve(v, t) for k, v in VIEW.items()}
        for name, empty in rig.items():
            empty.location.z = shift(name, t)
            empty.keyframe_insert("location", index=2, frame=f)
            keys[name].value = shift(name, t) / 10
            keys[name].keyframe_insert("value", frame=f)
        keys["entry"].value = (shift("bezel", t) + 9 * opened("bezel", t)) / 10
        keys["entry"].keyframe_insert("value", frame=f)
        for socket, track, scale in tracks:
            socket.default_value = curve(track, t) * scale
            socket.keyframe_insert("default_value", frame=f)
        a, e = radians(view["azimuth"]), radians(view["elevation"])
        target = Vector((0, 0, view["z"]))
        away = Vector((cos(a) * cos(e), sin(a) * cos(e), sin(e)))
        distance = view["size"] * cam.data.lens / 36
        cam.location = target + away * distance
        # Unwrapped Euler angles keep shutter interpolation continuous through a full turn.
        cam.rotation_euler = (pi / 2 - e, 0, a + pi / 2)
        cam.data.dof.focus_distance = distance
        cam.data.dof.aperture_fstop = cam.data.lens / 1000 / (2 * view["lens"])
        facing = smooth((view["elevation"] - 38) / 30)
        bank.data.energy = 15000 * (1 - 0.84 * facing) * curve(BANK, t)
        kicker.data.energy = 4200 * (1 - 0.75 * facing) * curve(KICKER, t)
        fill.data.energy = 850 * curve(FILL, t)
        edge.data.energy = 34000 * curve(EDGE, t)
        for lamp in (bank, kicker, fill, edge):
            lamp.data.keyframe_insert("energy", frame=f)
        sweep.location.x = 26 * sin(4 * pi * t / LENGTH + 0.5)
        sweep.rotation_euler = (Vector((0, 0, 2)) - sweep.location).to_track_quat("-Z", "Y").to_euler()
        for owner, path in (
            (cam, "location"),
            (cam, "rotation_euler"),
            (sweep, "location"),
            (sweep, "rotation_euler"),
            (cam.data.dof, "focus_distance"),
            (cam.data.dof, "aperture_fstop"),
        ):
            owner.keyframe_insert(path, frame=f)


def repaint(job):
    """Swap the original skyline for the richer city, keeping its lens-shaped defocus levels."""
    import picture  # 001-opus module, importable once the original scene has been built

    sharp = city.draw(job["seed"])
    stack = [picture.defocus(sharp, radius) for radius in picture.RADII] + [city.lights(job["seed"])]
    names = []
    for i, level in enumerate(stack):
        pixels = np.ones((city.H, city.W, 4), np.float32)
        pixels[..., :3] = level[::-1]
        image = bpy.data.images.new(f"City {i}", city.W, city.H, float_buffer=True)
        image.colorspace_settings.name = "Linear Rec.709"
        image.pixels.foreach_set(pixels.ravel())
        image.update()
        names.append(image.name)
    note = json.loads(bpy.data.materials["Image sensor"]["prism"])
    bpy.data.materials["Image sensor"]["prism"] = json.dumps(dict(note, images=names))


def refine(scene, note):
    """Finish that the original could not afford: dispersion, grain and a gentle falloff."""
    for name, spread in (("Low index resin", 0.016), ("Coated front element", 0.016), ("High index resin", 0.034)):
        note(name, dispersion=spread)
    note("Infrared filter", quiet=1)  # its polished rim otherwise scatters beam fragments
    look = json.loads(scene["prism"])
    look.update(grain=0.012, vignette=0.22)
    scene["prism"] = json.dumps(look)


def build(scene, job):
    shared = runpy.run_path(str(BASE))
    base = shared["original"](scene, job)
    animate(scene, job, base)
    repaint(job)
    refine(scene, shared["describe"])
