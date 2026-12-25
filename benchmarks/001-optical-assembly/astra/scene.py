"""Iris / Six. Assembly coordinates run from the board towards the subject."""

from math import cos, pi, radians, sin, tau

import bpy
from light import finish, optic, silicon, studio
from mathutils import Quaternion, Vector
from parts import box, frame, lathe, leaf, obj, optic_surface, radial, ring, wire


def materials():
    global ceramic, graphite, enamel, titanium, chrome, dark, gold, copper, resin
    ceramic = finish("Sintered graphite", (0.022, 0.027, 0.036), 0.45, 0.38, 44)
    graphite = finish("Anodised", (0.069, 0.081, 0.108), 0.86, 0.249, 57)
    enamel = finish("Piano", (0.01, 0.013, 0.02), 0.32, 0.144)
    titanium = finish("Blasted titanium", (0.32, 0.357, 0.408), 0.94, 0.285, 62)
    chrome = finish("Diamond cut", (0.68, 0.74, 0.82), 1, 0.145)
    dark = finish("Carbon black", (0.006, 0.008, 0.013), 0.05, 0.43)
    gold = finish("Bond gold", (0.93, 0.49, 0.145), 0.965, 0.259, 48)
    copper = finish("Copper varnish", (0.85, 0.217, 0.064), 0.92, 0.226)
    resin = finish("Substrate", (0.012, 0.032, 0.035), 0.28, 0.37, 78)


def detector(parent):
    box(parent, graphite, (0, 0, -0.545), (11.6, 11.6, 0.23), 0.045, 0.83)
    box(parent, resin, (0, 0, -0.22), (11.56, 11.56, 0.42), 0.04, 0.79)
    frame(parent, gold, (11.44, 11.44, 0.78), (11.31, 11.31, 0.73), -0.33, -0.26, 0.007)
    frame(parent, ceramic, (11.53, 11.53, 0.78), (10.97, 10.97, 0.56), -0.01, 0.26)
    box(parent, graphite, (0, 0, 0.104), (7.96, 6.23, 0.226), 0.025, 0.1)
    box(parent, chrome, (0, 0, 0.224), (7.69, 5.76, 0.024), 0.006)
    box(parent, enamel, (0, 0, 0.24), (7.645, 5.71, 0.018), 0.004)
    box(parent, silicon(), (0, 0, 0.256), (7.44, 5.58, 0.024), 0.006)
    # Gold wedge bonds from the inactive die margin to pairs of land banks.
    paths = []
    for side in (-1, 1):
        for j in range(4):
            for i in range(13):
                x = (j - 1.5) * 1.86 + (i - 6) * 0.127
                box(parent, gold, (x, side * 3, 0.225), (0.084, 0.175, 0.016), 0.004)
                box(
                    parent,
                    gold,
                    (x * 1.06, side * 3.69, 0.008),
                    (0.098, 0.345, 0.034),
                    0.009,
                )
                paths.append(
                    [
                        (
                            x * (1 + 0.06 * t),
                            side * (3 + 0.67 * t),
                            0.232 - 0.208 * t * t + 0.235 * sin(pi * t),
                        )
                        for t in (i / 16 for i in range(17))
                    ]
                )
        for i in range(15):
            x = (i - 7) * 0.58
            y = side * 4.67
            box(
                parent,
                ceramic if i % 4 else graphite,
                (x, y, 0.137),
                (0.324, 0.652, 0.292),
                0.034,
            )
            for s in (-1, 1):
                box(
                    parent,
                    titanium,
                    (x, y + s * 0.285, 0.143),
                    (0.335, 0.135, 0.3),
                    0.025,
                )
        for j in range(9):
            y = (j - 4) * 0.96
            box(parent, gold, (side * 5.16, y, 0.006), (0.305, 0.666, 0.03), 0.012, 0.1)
            box(parent, graphite, (side * 4.59, y, 0.13), (0.45, 0.55, 0.28), 0.04)
            for s in (-1, 1):
                box(
                    parent,
                    chrome,
                    (side * 4.59, y + s * 0.25, 0.135),
                    (0.46, 0.105, 0.29),
                    0.02,
                )
    wire(parent, gold, paths, 0.012, "Die bonds")
    for k in range(4):
        corner = obj("Registration", parent=parent)
        corner.rotation_euler.z = k * pi / 2
        ring(corner, gold, 0.14, 0.28, -0.01, 0.025, 0.008, 48).location = (
            4.92,
            4.92,
            0,
        )


def filter_pack(parent):
    frame(parent, ceramic, (11.51, 11.51, 0.77), (10.82, 10.82, 0.51), 0.26, 0.68)
    frame(parent, graphite, (11.51, 11.51, 0.77), (7.98, 6.26, 0.23), 0.68, 0.86)
    frame(parent, enamel, (11.46, 11.46, 0.75), (8.6, 6.91, 0.25), 0.86, 1.14)
    frame(
        parent, titanium, (11.56, 11.56, 0.78), (11.39, 11.39, 0.69), 0.71, 0.80, 0.012
    )
    pane = optic("Hot mirror", 1.51, (1.3, 0.15, 0.48), (0.74, 0.92, 0.91))
    box(parent, pane, (0, 0, 0.987), (8.56, 6.87, 0.25), 0.044, 0.22)
    for k in range(4):
        corner = obj("Weld land", parent=parent)
        corner.rotation_euler.z = k * pi / 2
        for i in range(3):
            box(
                corner,
                gold,
                (4.02 + i * 0.286, 4.68, 1.144),
                (0.19, 0.77, 0.017),
                0.006,
                0.06,
            )


# Object side first. Position, radius at flange, clear semi-diameter,
# upper and lower sag coefficients measured from the optical land.
PRESCRIPTION = [
    (5.76, 3.14, 2.54, (0.528, -0.07), (-0.102, 0.012)),
    (4.86, 3.26, 2.39, (0.026, -0.19), (0.122, 0.022)),
    (4.05, 3.38, 2.51, (0.314, 0.1), (0.098, 0.075)),
    (3.25, 3.51, 2.69, (0.087, -0.31), (0.156, -0.025)),
    (2.44, 3.69, 2.88, (0.365, -0.37), (0.183, -0.31)),
    (1.61, 3.84, 3.19, (-0.115, 0.77), (-0.058, 0.52)),
]


def optics():
    high = optic("Flint polymer", 1.607, (0.63, 0.29, 1.67), (0.979, 0.991, 0.999))
    low = optic("Crown polymer", 1.534, (0.145, 0.78, 1.56), (0.98, 0.996, 1))
    groups = []
    for i, (z, r, c, front, back) in enumerate(PRESCRIPTION):
        group = obj(f"Element {i + 1}")
        groups.append(group)
        optic_surface(
            group, high if i in (1, 3, 5) else low, r, c, z, 0.14, front, back
        )
        if i:
            # Black spacer around the optical zone, thin stop under the first lens.
            if i == 5:
                ring(group, graphite, 3.35, 3.884, 1.257, 1.456, 0.024)
            group = obj("Light trap", parent=group)
            upper = PRESCRIPTION[i - 1]
            inner, outer = c + 0.095, min(r - 0.148, upper[1] - 0.012)
            top = upper[0] - 0.155
            lathe(
                group,
                ceramic,
                [
                    (inner, z + 0.14),
                    (outer, z + 0.14),
                    (outer, z + 0.213),
                    (outer - 0.043, z + 0.246),
                    (outer - 0.043, top - 0.084),
                    (outer, top - 0.062),
                    (outer, top),
                    (inner + 0.094, top),
                    (inner, top - 0.109),
                ],
                0.009,
            )
            ring(
                group,
                graphite,
                outer - 0.043,
                outer - 0.009,
                top - 0.171,
                top - 0.116,
                0.005,
            )
            ring(group, enamel, inner + 0.103, outer - 0.024, top, top + 0.0007, 0.0002)
            if i == 1:
                lathe(
                    group,
                    dark,
                    [(1.97, 5.256), (inner, 5.21), (inner, 5.298), (1.97, 5.274)],
                    0.006,
                )
    return groups


def barrel(parent):
    # Rear-loaded, stepped bore. Small shoulders follow the individual diameters.
    profile = [
        (3.91, 1.25),
        (4.24, 1.25),
        (4.24, 1.62),
        (4.14, 1.68),
        (4.14, 3.64),
        (4.31, 3.69),
        (4.31, 4.25),
        (4.14, 4.31),
        (4.14, 4.69),
        (3.91, 4.83),
        (3.91, 5.79),
        (3.85, 5.88),
        (3.85, 6.05),
        (3.38, 6.05),
        (3.38, 5.94),
        (3.2, 5.94),
    ]
    for index, (z, r, *_) in enumerate(PRESCRIPTION):
        profile += [(r + 0.06, z - 0.24), (r + 0.06, z - 0.34)]
        if index + 1 < len(PRESCRIPTION):
            profile.append((PRESCRIPTION[index + 1][1] + 0.06, z - 0.34))
    lathe(parent, ceramic, profile, 0.016)
    radial(parent, graphite, 3.917, 5.318, 0.075, 0.079, 0.773, 156, 0.012)
    ring(parent, chrome, 3.91, 3.988, 4.841, 4.92, 0.014)
    ring(parent, graphite, 3.90, 3.977, 5.728, 5.845, 0.015)
    ring(parent, copper, 3.84, 3.943, 5.855, 5.947, 0.012)
    # Knife-edged internal baffles, narrow turned lands, mirror bevel.
    lathe(
        parent,
        graphite,
        [
            (2.56, 5.905),
            (3.37, 5.905),
            (3.37, 6.062),
            (3.89, 6.062),
            (3.89, 6.395),
            (3.72, 6.568),
            (3.57, 6.568),
            (3.52, 6.51),
            (2.86, 6.51),
            (2.56, 6.19),
        ],
        0.014,
    )
    lathe(
        parent,
        chrome,
        [(3.708, 6.566), (3.89, 6.385), (3.896, 6.42), (3.73, 6.59)],
        0.006,
    )
    ring(parent, enamel, 2.874, 3.53, 6.51, 6.538, 0.009)
    for i in range(7):
        r = 2.938 + 0.071 * i
        ring(parent, graphite, r, r + 0.036, 6.538, 6.551, 0.005)
    for i in range(5):
        r = 2.542 + 0.061 * i
        lathe(
            parent,
            dark,
            [
                (r, 6.135 + 0.061 * i),
                (r + 0.084, 6.15 + 0.061 * i),
                (r + 0.084, 6.23 + 0.061 * i),
                (r, 6.17 + 0.061 * i),
            ],
            0.006,
        )
    # A single close-wound helical voice coil on its insulating former.
    ring(parent, enamel, 4.14, 4.49, 1.728, 3.56, 0.023)
    for z in (1.631, 3.56):
        ring(parent, graphite, 4.224, 4.625, z, z + 0.097, 0.02)
    path = [
        (4.55 * cos(t), 4.55 * sin(t), 1.776 + 1.73 * t / (tau * 25))
        for t in (tau * i / 160 for i in range(25 * 160 + 1))
    ]
    wire(parent, copper, [path], 0.0335, "25 turn winding")


def motor(parent):
    frame(parent, ceramic, (11.54, 11.54, 0.78), (9.65, 9.65, 1.33), 1.14, 1.46)
    frame(parent, titanium, (11.56, 11.56, 0.79), (10.96, 10.96, 0.56), 1.46, 1.805)
    frame(
        parent, graphite, (11.56, 11.56, 0.79), (9.81, 9.81, 1.53), 3.73, 4.127, 0.047
    )
    frame(
        parent, chrome, (11.49, 11.49, 0.775), (10.92, 10.92, 0.51), 4.127, 4.22, 0.017
    )
    ring(parent, gold, 4.182, 4.435, 4.275, 4.332)
    ring(parent, graphite, 4.135, 4.199, 4.309, 4.386, 0.008)
    for j in range(4):
        q = obj("Pole shoe", parent=parent)
        q.rotation_euler.z = pi / 2 * j
        box(q, ceramic, (4.357, 4.357, 2.595), (1.764, 1.764, 2.27), 0.07, 0.37)
        # Side return yokes leave a clear slit down to the winding.
        for s in (-1, 1):
            x = s * 3.715
            box(q, titanium, (x, 5.52, 2.766), (2.78, 0.52, 1.932), 0.053, 0.184)
            box(q, graphite, (x, 5.785, 2.76), (1.92, 0.03, 1.21), 0.012, 0.17)
            for k in range(3):
                box(
                    q,
                    ceramic,
                    (x, 5.81, 2.461 + 0.3 * k),
                    (1.59, 0.032, 0.13),
                    0.012,
                    0.06,
                )
            box(q, enamel, (s * 2.855, 4.77, 2.77), (1.16, 0.978, 1.92), 0.084)
        box(q, ceramic, (4.563, 4.563, 4.191), (1.62, 1.62, 0.128), 0.028, 0.22)
        box(q, gold, (4.456, 4.456, 4.289), (1.36, 1.36, 0.067), 0.012, 0.36)
        pin = obj("Staked pin", parent=q, pos=(4.51, 4.51, 0))
        ring(pin, graphite, 0.273, 0.458, 4.323, 4.374, 0.009, 80)
        ring(pin, chrome, 0.207, 0.347, 4.374, 4.443, 0.01, 80)
        ring(pin, ceramic, 0.113, 0.235, 4.443, 4.469, 0.006, 80)
        for i in range(2):
            ring(q, ceramic, 0.032, 0.087, 4.323, 4.337, 0.003, 32).location = (
                4.91 - 0.858 * i,
                4.06 + 0.858 * i,
                0,
            )
        # Twin photo-etched ribbons with a return bend at the barrel end.
        for sign in (-1, 1):
            points = []
            for i in range(61):
                t = i / 60
                a = pi / 4 + sign * (0.066 + 0.616 * t)
                r = 4.77 + 1.07 * (1 - t) ** 3
                points.append((r * cos(a), r * sin(a)))
            for i in range(1, 25):
                a = pi / 4 + sign * (0.682 + 0.021 * sin(pi * i / 24))
                r = 4.671 + 0.099 * cos(pi * i / 24)
                points.append((r * cos(a), r * sin(a)))
            for i in range(1, 41):
                t = i / 40
                a = pi / 4 + sign * (0.682 - 0.348 * t)
                r = 4.572 - 0.193 * t**4
                points.append((r * cos(a), r * sin(a)))
            leaf(q, gold, points, 0.102, 4.277, 4.33)
        for i in range(4):
            box(
                q,
                gold,
                (-0.69 + 0.46 * i, 5.19, 4.146),
                (0.263, 0.405, 0.037),
                0.012,
                0.072,
            )


def step(frame, start, end):
    x = min(1.0, max(0.0, (frame - start) / (end - start)))
    return x * x * x * (10 + x * (6 * x - 15))


def aim(cam, target, width, az, el, roll, focus=0, aperture=29, lens=78):
    a, b = radians(az), radians(el)
    direction = Vector((sin(a) * cos(b), -cos(a) * cos(b), sin(b)))
    distance = width * lens / 20.25
    cam.location = Vector(target) + direction * distance
    cam.rotation_quaternion = direction.to_track_quat("Z", "Y") @ Quaternion(
        (0, 0, 1), radians(roll)
    )
    cam.data.lens = lens
    cam.data.dof.focus_distance = distance + focus
    # Work at enlarged render scale and convert the entrance pupil accordingly.
    cam.data.dof.aperture_fstop = aperture * 0.005


def pose(cam, groups, lifts, camera):
    for o, z in zip(groups, lifts):
        o.location.z = z
        for child in o.children:
            if child.name.startswith("Light trap"):
                child.location.z = 0.53 * min(1, z / 4)
    aim(cam, *camera)


SPREAD = (23.8, 16.2, 14.23, 12.12, 10.11, 7.99, 5.73, 2.44)


def plate(cam, groups, n):
    closed = (0,) * 8
    choices = [
        (closed, ((0, 0, 2.9), 17.5, 34, 39, -17, -2, 20)),
        (
            (19, 15, 13, 11, 9, 7, 5.1, 2.8),
            ((0, 0, 6.34), 12.34, 23, 20, 18, -0.45, 31),
        ),
        (closed, ((0, 0, 5.36), 10.05, 205, 58, 2, -1, 14)),
        (SPREAD, ((0, 0, 15.35), 21.2, 19, 12, -6, 0, 36, 98)),
        (closed, ((3.24, -2.91, 4.665), 5.1, 39, 42, 29, -0.64, 22)),
    ]
    pose(cam, groups, *choices[n - 1])


def film(cam, groups, f):
    draw = step(f, -5, 61)
    drop = step(f, 74, 126)
    arc = step(f, 93, 166)
    lifts = [
        z * (1 - step(f, 81 - i * 3.05, 121 - i * 3.25)) for i, z in enumerate(SPREAD)
    ]
    z = 0.34 + 14.96 * draw - 12.39 * drop
    width = 6.9 + 14.8 * draw - 4.44 * step(f, 83, 144)
    open_view = 1 - step(f, 0, 40)
    lifts = [height + 6.6 * open_view for height in lifts]
    camera = (
        (-1.03 * open_view, -2.18 * open_view, z),
        width,
        -15 + 34 * step(f, -29, 112) + 16 * arc,
        34 - 22 * draw + 34 * arc,
        -7 + draw - 22 * arc,
        -0.34 + draw * 0.34 - 1.93 * arc,
        14 + 25 * draw - 20 * arc,
        76 + 19 * draw - 21 * drop,
    )
    pose(cam, groups, lifts, camera)


def build(scene, job):
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 0.001
    scene.render.motion_blur_shutter = 0.29
    scene.cycles.max_bounces = 18
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 5
    scene.cycles.transmission_bounces = 16
    scene.cycles.transparent_max_bounces = 20
    scene.cycles.sample_clamp_indirect = 6
    scene.cycles.blur_glossy = 0.25
    studio(scene)
    materials()
    detector(obj("Sensor"))
    ir = obj("IR assembly")
    filter_pack(ir)
    housing = obj("Autofocus")
    barrel(housing)
    motor(housing)
    groups = [housing, *optics(), ir]

    cam = obj("Portrait", bpy.data.cameras.new("Portrait"))
    cam.rotation_mode = "QUATERNION"
    cam.data.dof.use_dof = True
    cam.data.clip_start = 0.05
    cam.data.clip_end = 500
    scene.camera = cam
    plates = job["variant"] == "plates"
    if plates:
        scene.render.use_motion_blur = False
    for n in range(1, (5 if plates else job["count"]) + 1):
        if plates:
            plate(cam, groups, n)
        else:
            film(cam, groups, 1 + 149 * (n - 1) / max(1, job["count"] - 1))
        for o in (
            groups
            + [cam]
            + [
                c
                for g in groups[1:-1]
                for c in g.children
                if c.name.startswith("Light trap")
            ]
        ):
            o.keyframe_insert("location", frame=n)
        cam.keyframe_insert("rotation_quaternion", frame=n)
        cam.data.keyframe_insert("lens", frame=n)
        cam.data.dof.keyframe_insert("focus_distance", frame=n)
        cam.data.dof.keyframe_insert("aperture_fstop", frame=n)
