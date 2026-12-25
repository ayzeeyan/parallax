"""Shot 3. Two bundles of light leave the top and the foot of the lighthouse and trade places."""

import sys
from math import cos, pi, radians, sin
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "kit"))
import bpy
import coast
import numpy as np
import stage
from mathutils import Matrix, Vector
from stage import dial, key, smooth, times, track

AWAY = 13.0  # the miniature stands this far in front of the lens, mm. It stands in for a distant scene
GAP = 7.6  # extra air drawn between the last lens and the sensor, so the picture can be seen
TOP_Y, FOOT_Y, SIDE_X = 1.94, -2.45, 0.69  # where lamp and waterline sit in the photograph, in sensor mm
SENSOR = Vector((0, 0, stage.SENSOR_Z - GAP))
LENSES = [f"L{i}" for i in range(1, 7)]
SPREAD = dict(L1=5.6, L2=4.3, L3=3.0, L4=1.9, L5=0.8, L6=-0.6, filter=-2.0)
PART = {name: 0.42 + 0.13 * i for i, name in enumerate(LENSES + ["filter"])}

# Seconds within the shot, matched to the narration.
RAY_TOP, RAY_FOOT = (3.95, 6.15), (7.95, 9.45)


def solve(rows, stop, x, y):
    """Direction of the parallel bundle whose traced image falls at sensor position (x, y)."""
    tx, ty = x / 6.5, y / 6.5
    for _ in range(12):
        o, d = stage.optics.field(tx, ty, stop, np.zeros((1, 2)))
        hit = stage.optics.trace(rows, o, d)[-1, 0]
        tx, ty = tx + (x - hit[0]) / 7.5, ty + (y - hit[1]) / 7.5
    return tx, ty


def bundle(rows, stop, tan, start):
    """From one point on the miniature, through the real prescription, to one point on the sensor."""
    points = [(0, 0)] + [(0.80 * cos(a), 0.80 * sin(a)) for a in np.linspace(0, 2 * pi, 7)[:-1] + pi / 2]
    o, d = stage.optics.field(*tan, stop, np.array(points))
    hits = stage.optics.trace(rows, o, d)
    end = hits[-1].mean(0)
    place = lambda p: Vector((p[0], p[1], stage.opus.VERTEX - p[2]))  # noqa: E731
    landing = Vector((end[0], end[1], SENSOR.z + 0.03))
    return [[Vector(start)] + [place(h) for h in hits[:12, i]] + [landing] for i in range(len(points))], landing


def build(scene, job):
    stage.finish(scene, vignette=0.20, bloom=0.30)
    images, _ = stage.photo(scene)
    m = stage.module_materials()
    active, focus, gain = stage.picture_material("Image sensor", images)
    rig = stage.module(m, active, barrel=False)
    data = stage.optics.load()
    rows, stop = data["surfaces"], data["stop"]

    # A lens sends each direction to the opposite side, so the lamp's image is low and the shore's is high.
    top = solve(rows, stop, -SIDE_X, -TOP_Y)
    foot = solve(rows, stop, -SIDE_X, -FOOT_Y)
    pupil = Vector((0, 0, stage.opus.VERTEX))
    lamp = pupil + AWAY * Vector((-top[0], -top[1], 1))
    shore = pupil + AWAY * Vector((-foot[0], -foot[1], 1))
    scale = (lamp.y - shore.y) / (coast.LAMP - 0.8)
    parts = coast.build(job["seed"], mini=True)
    root = parts["root"]
    root.matrix_world = (
        Matrix.Translation((lamp.x, shore.y - 0.8 * scale, lamp.z))
        @ Matrix(((-1, 0, 0), (0, 0, 1), (0, 1, 0))).to_4x4()
        @ Matrix.Scale(scale, 4)
    )
    # Start the lower bundle where its line of sight actually meets the rock.
    bpy.context.view_layer.update()
    rock = bpy.data.objects["Headland"]
    to_local = rock.matrix_world.inverted()
    a, b = to_local @ pupil, to_local @ shore
    found, where, _, _ = rock.ray_cast(a, (b - a).normalized())
    foot_point = rock.matrix_world @ where if found else shore
    pool = stage.sh.surface("Still water", (0.004, 0.012, 0.017), 0, 0.05)
    stage.note(pool, noise_scale=0.6, bump=0.05, ior=1.33)
    stage.sp.lathe("Water disc", [(0, 0.35), (16.0, 0.35), (16.35, 0.1), (16.35, -0.9), (16.0, -1.15), (0, -1.15)], pool, root, 128, closed=False).location.x = 2.5
    parts["shaft"].default_value = 0.05
    home = root.location.copy()
    beams, landed = {}, {}
    for name, tan, start, tone in (("top", top, lamp, stage.AMBER), ("foot", foot, foot_point, stage.TEAL)):
        mat, head, level = stage.beam_material("Light from the " + name)
        paths, landing = bundle(rows, stop, tan, start)
        stage.tube_fan("Light from the " + name, paths, mat, tone, radius=0.045)
        spot_mat, spot = stage.glow_material("Landing " + name, tone, 0)
        o = stage.sp.lathe("Landing " + name, [(0, 0), (0.17, 0)], spot_mat, None, 32, closed=False)
        o.location = landing
        beams[name], landed[name] = (head, level, spot, o), landing
    print("RAYS lamp", tuple(lamp), "shore", tuple(shore), "scale", scale, flush=True)

    stage.backdrop(scene.world, (-0.9, 0.15, -0.35), inner=(0.060, 0.046, 0.066), mid=(0.016, 0.019, 0.032))
    top_bank = stage.softbox("Long top light", (10, 40, 6), (14, 60), 15000, (0.72, 0.86, 1), (0, 0, 4), refracted=True)
    low = stage.softbox("Low back light", (-34, -16, 0), (8, 60), 15000, (1, 0.62, 0.36), (0, 0, 4), refracted=True)
    front = stage.softbox("Front fill", (34, 16, 34), (26, 26), 3800, (0.80, 0.88, 1), (0, 0, 6))
    stage.softbox("Dusk rim", (-22, 14, 34), (16, 20), 9000, (1, 0.50, 0.26), tuple(lamp))

    mid_lens = Vector((0, 0, -1.0))
    cam = stage.Camera(scene, lens=58)
    eye_keys = [  # target, framed width, azimuth from the side towards the front, elevation
        (0.0, (0, 0, 2.2), 11, 66, 8), (1.4, (0, 0, 0.6), 17, 44, 10), (2.9, (0, 0, -0.6), 19, 30, 9),
        (3.75, (lamp.x, lamp.y - 0.5, lamp.z - 0.6), 9.5, 20, 7), (4.45, (lamp.x, lamp.y - 0.7, lamp.z - 1.6), 10.5, 21, 7),
        (5.45, (0, 0, 0.0), 13, 26, 7), (6.2, (0, -0.8, SENSOR.z + 1.2), 11.5, 32, 7), (7.0, (0, -0.8, SENSOR.z + 1.2), 11.0, 34, 7),
        (7.9, (shore.x, shore.y + 1.8, shore.z - 1.4), 11, 22, 11), (8.3, (shore.x, shore.y + 1.8, shore.z - 2.2), 12, 23, 10),
        (8.95, (0, 0, 0.0), 13, 27, 7), (9.5, (0, 0.6, SENSOR.z + 1.2), 11.5, 32, 5), (10.05, (0, 0.6, SENSOR.z + 1.2), 11.2, 33, 5),
        (10.95, (0.5, -0.2, 3.1), 30.5, 38, 9), (12.35, (0.5, -0.2, 2.9), 29.5, 41, 9), (13.7, (0, 0, SENSOR.z + 0.6), 11.5, 56, 5),
    ]  # fmt: skip
    pick = lambda i: [(k[0], k[i]) for k in eye_keys]  # noqa: E731
    for f, t in times(job):
        apart = {}
        for name, start in PART.items():
            out = stage.settle((t - start) / 0.95) if t < 2.4 else 1
            back = smooth((t - 2.75 - 0.05 * list(PART).index(name)) / 0.75)
            apart[name] = SPREAD[name] * out * (1 - back)
            away_z = 7.5 * smooth((t - 12.5) / 0.9)  # clears the view of the finished picture
            key(f, rig[name], "location", (0, 0, apart[name] + away_z))
        key(f, rig["sensor"], "location", (0, 0, -GAP))
        key(f, parts["turn"], "rotation_euler", (0, 0, 0.9 + 0.25 * t))
        settle_in = smooth((t - 12.25) / 0.6)
        # The miniature waits out of sight while the lenses introduce themselves.
        key(f, root, "location", home if t > 2.4 else home + Vector((0, 0, 400)))
        for name, (a, b) in (("top", RAY_TOP), ("foot", RAY_FOOT)):
            head, level, spot, marker = beams[name]
            dial(f, head, -0.05 + 1.2 * min(1, max(0, (t - a) / (b - a))) ** 1.15)
            quiet = 0.55 if name == "top" and 7.6 < t < 10.6 else 1.0
            quiet = track([(7.3, 1.0), (8.0, 0.35), (10.3, 0.35), (11.0, 1.0)], t) if name == "top" else 1.0
            dial(f, level, 0.70 * quiet * (1 - settle_in))
            hit = smooth((t - b + 0.12) / 0.16)
            power = hit * (5.5 + 9 * (1 - smooth((t - b) / 0.5))) * quiet * (1 - settle_in)
            dial(f, spot, power)
            key(f, marker, "hide_render", power < 0.02)  # an unlit marker would be a black dot on the picture
        dial(f, focus, track([(12.05, 5.0), (12.95, 0.0)], t))
        dial(f, gain, track([(11.9, 0.0), (12.65, 1.15)], t))
        woke = smooth((t - 0.1) / 1.2)
        for lamp_, power in ((top_bank, 15000), (low, 15000), (front, 3800)):
            key(f, lamp_.data, "energy", power * (0.04 + 0.96 * woke))
        at = Vector(track(pick(1), t))
        b, e = radians(track(pick(3), t)), radians(track(pick(4), t))
        away = Vector((cos(b) * cos(e), sin(e), sin(b) * cos(e)))
        width = track(pick(2), t)
        cam.pose(f, at + away * cam.distance(width), at, blur=0.012 * width)
        for name, point in (("lamp", lamp), ("shore", foot_point), ("lamp-image", landed["top"]), ("shore-image", landed["foot"])):
            cam.anchor(f, name, point)
