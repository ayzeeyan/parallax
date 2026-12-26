"""Brightness regulation: a phone slider the size of a house, and one supervisor heavy enough to move it."""

from math import cos, pi, radians, sin

import cell as c
from mathutils import Vector
from robot import Robot, act

LOW, HIGH = 11.0, 33.0  # the slider's fill


def sun(m, mat, parent, at, r):
    g = c.group("Sun", parent, at)
    c.slab("Sun disc", 2 * r, 2 * r, r * 0.999, -0.1, 0.25, mat, g, bevel=0.06)
    for k in range(8):
        a = pi * k / 4
        c.capsule("Ray", (cos(a) * r * 1.45, sin(a) * r * 1.45, 0.05), (cos(a) * r * 1.95, sin(a) * r * 1.95, 0.05), r * 0.17, mat, g, 12)
    return g


class Place:
    def __init__(self, scene, m, cue):
        self.cue = cue
        c.sky(scene, (0.004, 0.006, 0.012), (0.002, 0.003, 0.006), (0.001, 0.0016, 0.0035))
        c.plate_floor(m, 63, 36, 0, 6)
        c.boxes("Wall", [((i * 10.5, 5 + k * 10.5, -9), (10.2, 10.2, 1.2)) for i in range(-4, 5) for k in range(6)], m["wall"], None, 0.25)
        c.d.rivets([(i * 10.5 + s * 4.4, 5 + k * 10.5 + u * 4.4) for i in range(-3, 4) for k in range(5) for s in (-1, 1) for u in (-1, 1)], dict(brass=m["steel"]), None, -8.35, 0.30)
        g = c.group("Slider", None, (0, 22, -7.6))
        c.slab("Pill", 11.4, 34, 5.0, -0.8, 0.5, m["ink"], g, bevel=0.3)
        c.rim("Pill lip", 11.4, 34, 5.0, 0.9, -0.8, 1.2, m["copper"], g, bevel=0.3)
        mat, self.fill = c.glow("Fill", (1.0, 0.90, 0.72), 1.2)
        self.bar = c.group("Bar", None, (0, 6.6, -7.1))
        c.boxes("Bar", [((0, 0.5, 0), (9.4, 1.0, 0.5))], mat, self.bar, 0.0)
        big, self.big = c.glow("Big sun", (1.0, 0.86, 0.55), 1.2)
        small, self.small = c.glow("Small sun", (1.0, 0.80, 0.50), 0.5)
        sun(m, big, None, (0, 46.5, -8.0), 2.3), sun(m, small, None, (11.0, 8.5, -8.0), 1.0)
        self.lever = c.group("Lever", None, (0, 26, 0))
        c.cylinder("Arm", (0, 0, -7.5), (0, 0, 0.4), 0.85, m["steel"], self.lever, 24)
        c.turned("Collar", [(1.0, 0), (1.9, 0.1), (1.9, 1.3), (1.0, 1.4)], m["copper"], self.lever, (0, 0, -7.0), 40)
        c.capsule("Grip", (-6.6, 0, 0.4), (6.6, 0, 0.4), 0.80, m["hat"], self.lever, 28)
        for x in (-5.2, 5.2):
            c.cylinder("Band", (x - 0.35, 0, 0.4), (x + 0.35, 0, 0.4), 0.88, m["ink"], self.lever, 28)
        self.gus = Robot(m, "gus", says=cue["says"]["gus"], seed=2)
        self.key = c.lamp("Key", (-16, 40, 30), (0, 18, 0), (22, 22), 7, (1.0, 0.90, 0.74))
        self.fillin = c.lamp("Fill in", (20, 16, 32), (0, 16, 0), (26, 26), 2.2, (0.70, 0.84, 1.0), shine=False)
        self.glow = c.lamp("Slider light", (0, 24, -5.5), (0, 20, 12), (9, 30), 3.0, (1.0, 0.86, 0.62), shine=False)
        self.edge = c.lamp("Edge", (18, 30, -6), (0, 16, 2), (6, 26), 5, (0.60, 0.80, 1.0))

    def pose(self, f, t):
        q = self.cue
        y = act(q["lever"], t)
        lum = act(q["light"], t)
        c.move(f, self.lever, (0, y, 0))
        c.key(f, self.bar, "scale", (1, max(0.2, y - 6.9), 1))
        c.dial(f, self.fill, 1.25 * lum), c.dial(f, self.big, 1.3 * lum), c.dial(f, self.small, 0.05 + 0.7 * lum)
        for o, k in ((self.key, 7), (self.fillin, 2.2), (self.glow, 3.0), (self.edge, 5)):
            c.power(f, o, k * lum)
        root = max(0.0, y - 15.9)  # hanging until his boots find the floor
        kick = act(q["kick"], t)
        feet = []
        for s in (-1, 1):
            swing = kick * sin(2 * pi * 2.7 * t + (0 if s < 0 else pi))
            feet.append(Vector((s * (2.0 + 0.3 * kick), root + max(0, swing) * 1.3 - 0.1 * kick, 0.6 + 1.9 * swing)))
        self.gus.pose(f, t, (0, root, 1.8), act(q["yaw"], t), act(q["crouch"], t) if root < 0.3 else 0.0, lean=2 * kick * sin(2 * pi * 2.7 * t), sway=5 * kick * sin(2 * pi * 1.35 * t),
                      look=act(q["look"], t), share=act(q["share"], t), wide=act(q["wide"], t), brow=act(q["brow"], t), angry=act(q["angry"], t), squint=act(q["squint"], t), smile=-0.35,
                      squash=act(q["squash"], t), hands=[Vector((-4.0, y + 0.1, 0.5)), Vector((4.0, y + 0.1, 0.5))], grip=(0.92, 0.92), palms=[((0, 0.75, -0.65), (0, 0.65, 0.75))] * 2,
                      shrug=act(q["shrug"], t), feet=feet, eyes=0.85 if lum > 0.3 else 0.55, charge=1.3 * min(1, lum + 0.12), toes=[(28 * kick, 0)] * 2)
