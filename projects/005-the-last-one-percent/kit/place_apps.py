"""Background apps: towers that go quietly, and one that does not."""

from math import cos, pi, radians, sin

import cell as c
import numpy as np
from mathutils import Vector
from robot import Robot, act


def heart():
    return [(1.0 * 16 * sin(a) ** 3 / 17, (13 * cos(a) - 5 * cos(2 * a) - 2 * cos(3 * a) - cos(4 * a)) / 17 + 0.12) for a in np.linspace(0, 2 * pi, 60, endpoint=False)][::-1]


def cloud():
    pts = [(-1.0, -0.5)]
    for x, y, r, a0, a1 in ((-0.62, -0.12, 0.38, 200, 95), (-0.05, 0.12, 0.52, 160, 40), (0.62, -0.10, 0.40, 80, -70)):
        pts += [(x + r * cos(radians(a)), y + r * sin(radians(a))) for a in np.linspace(a0, a1, 14)]
    return ([(-0.75, -0.48)] + pts[1:] + [(0.7, -0.48)])[::-1]


def pin():
    round_ = [(0.62 * cos(radians(a)), 0.32 + 0.62 * sin(radians(a))) for a in np.linspace(-28, 208, 40)]
    return round_ + [(0, -1.0)]


def bubble():
    return c.sp.rounded(1.9, 1.35, 0.5, 8, 0, 0.12)


class Place:
    def __init__(self, scene, m, cue):
        self.cue = cue
        c.sky(scene)
        c.plate_floor(m, 99, 63, 0, -8, None, "board")
        rng = np.random.default_rng(8)
        lots = [(x + rng.uniform(-1, 1), 0, -52 + rng.uniform(-6, 4), rng.uniform(7, 10), rng.uniform(18, 46), 7) for x in range(-50, 51, 10)]
        self.far = c.skyline(m, rng, lots, 2, "f", 1.0, 0.35, (1.0, 0.55, 0.24))
        self.apps = []
        kinds = dict(heart=((1.0, 0.10, 0.16), heart), cloud=((0.10, 0.42, 1.0), cloud), pin=((0.05, 0.68, 0.30), pin), bubble=((1.0, 0.42, 0.05), bubble), note=((0.55, 0.14, 0.95), None))
        for i, (kind, x, z, h) in enumerate(cue["apps"]):
            tone, path = kinds[kind]
            white = c.glow(f"Symbol {i}", (1.0, 0.98, 0.92), 1.0)
            g = c.group(f"App {i}", None, (x, 0, z))
            c.boxes("Tower", [((0, h / 2 - 20, 0), (9.0, h + 40, 7.0))], m["chip"], g, 0.35)
            c.boxes("Bands", [((0, h - 13.5 - 3 * k, 0), (9.3, 0.5, 7.3)) for k in range(6)], m["satin"], g, 0.1)
            tile, level = c.glow(f"Tile {i}", tone, 1.0)
            face = c.group("Face", g, (0, h - 5.6, 3.6))
            c.slab("Tile back", 11.6, 11.6, 3.2, -0.6, 0.3, m["iron"], face, bevel=0.2)
            c.slab("Tile", 10.6, 10.6, 2.9, 0.1, 0.7, tile, face, bevel=0.2)
            if path:
                shape = [(x_ * 3.5, y_ * 3.5) for x_, y_ in path()]
                holes = [c.sp.circle(0.85, 32, 0, 1.12)[::-1]] if kind == "pin" else []
                c.sp.plate("Symbol", [shape, *holes], 0.6, 1.1, white[0], face, 0.08, 2)
            else:
                for dx in (-1.5, 1.9):
                    c.ball("Note", 1.05, white[0], face, (dx, -2.1, 0.8), 0.5)
                c.boxes("Stem", [((-0.65, 0.2, 0.9), (0.55, 4.8, 0.4)), ((2.75, 0.6, 0.9), (0.55, 4.8, 0.4)), ((1.05, 2.8, 0.9), (3.9, 1.1, 0.4))], white[0], face, 0.05)
            c.rim("Hatch", 10.2, 8.2, 0.6, 0.9, -0.2, 0.7, m["hat"], c.group("Hatch turn", None, (x, 0, z), (radians(-90), 0, 0)), bevel=0.15)
            self.apps.append((g, level, h, white[1]))
        self.gus = Robot(m, "gus", says=cue["says"]["gus"], seed=6)
        self.key = c.lamp("Key", (-20, 30, 32), (-3, 11, 8), (18, 18), 6.0, (1.0, 0.82, 0.60))
        self.rim = c.lamp("Rim", (14, 30, -12), (-3, 12, 8), (12, 22), 8.0, (0.36, 0.64, 1.0))
        self.sky = c.lamp("Sky", (0, 70, 0), (0, 0, -20), (70, 50), 1.6, (0.42, 0.64, 1.0), shine=False)
        self.pinlight = c.lamp("Pin light", (12, 14, 6), (0, 11, 9), (9, 9), 0, (0.10, 0.9, 0.42), shine=False)

    def pose(self, f, t):
        q = self.cue
        for i, (g, level, h, white) in enumerate(self.apps):
            up = act(q["rise"][i], t)
            c.move(f, g, (g.location.x, -(h + 1.2) * (1 - up), g.location.z))
            c.dial(f, level, 0.42 * act(q["lit"][i], t) + 0.006)
            c.dial(f, white, 0.95 * act(q["lit"][i], t) + 0.004)
        c.power(f, self.pinlight, act(q["pinlight"], t))
        for level in self.far:
            c.dial(f, level, 0.35)
        at = Vector((q["gus"][0], 0, q["gus"][1]))
        yaw = act(q["yaw"], t)
        hands = [at + act(q["left"], t), at + act(q["right"], t)]
        self.gus.pose(f, t, at, yaw, act(q["crouch"], t), look=act(q["look"], t), share=act(q["share"], t), twist=act(q["twist"], t), lean=act(q["lean"], t), wide=act(q["wide"], t), brow=act(q["brow"], t),
                      angry=act(q["angry"], t), squint=act(q["squint"], t), smile=-0.3, shrug=act(q["shrug"], t), hands=hands, grip=(0.3, act(q["grip"], t)), turn=(0, 0, act(q["roll"], t)), charge=1.4,
                      palms=[None, None])
