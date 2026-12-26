"""The battery sign over the city, and the one worker holding it up. modes: open, beg."""

from math import cos, exp, pi, radians, sin

import cell as c
import numpy as np
from mathutils import Matrix, Vector
from robot import Robot, act

W, H = 20.0, 11.0
MOUNT = Vector((-8.5, 44, -0.5))


class Place:
    def __init__(self, scene, m, cue):
        self.cue, self.beg = cue, cue["mode"] == "beg"
        c.sky(scene, (0.030, 0.055, 0.095), (0.010, 0.018, 0.036), (0.003, 0.0055, 0.012), (0, -0.05, -1))
        c.plate_floor(m, 63, 27, 0, 1.5)
        c.hazard(m, 60, 1.5, (0, -0.95, 15.2), n=22)
        c.boxes("Under", [((0, -5, -4), (62, 8, 36))], m["navy"], None, 0.2)
        rail = [[(-32, 7, -11), (32, 7, -11)], [(-32, 3.8, -11), (32, 3.8, -11)]] + [[(x, 0, -11), (x, 7, -11)] for x in range(-30, 31, 10)]
        c.pipes("Rail", rail, 0.32, m["satin"])
        rng = np.random.default_rng(12)
        lots = []
        for row, z in enumerate((-26, -42, -62, -86)):
            x = -46 - 6 * row
            while x < 46 + 6 * row:
                w = rng.uniform(6, 12) * (1 + 0.12 * row)
                lots.append((x + w / 2, -14, z + rng.uniform(-3, 3), w, 14 + rng.uniform(4, 22) * (1 + 0.30 * row), 7))
                x += w + rng.uniform(0.8, 2.5)
        self.windows = c.skyline(m, rng, lots, 5, "f", 1.0, 0.42)
        # Sign, its two hangers
        self.sign = c.group("Hanging sign")
        self.level, _ = c.battery(m, self.sign, W, H)
        c.boxes("Lugs", [((x, H / 2 + 1.9, -1), (2.0, 1.4, 1.0)) for x in (-8.5, 8.5)], m["copper"], self.sign, 0.15)
        self.left = c.group("Left cable")
        c.cylinder("Cable", (0, 0, 0), (0, 1, 0), 0.24, m["rubber"], self.left)
        self.right = c.group("Right cable")
        pts = [(1.2 * sin(3.0 * k / 12), 26 - 13 * k / 12, 0.8 * sin(5 * k / 12)) for k in range(13)]
        c.pipes("Torn cable", [pts], 0.24, m["rubber"], self.right)
        c.pipes("Strands", [[pts[-1], (pts[-1][0] + 0.6 * cos(a), pts[-1][1] - 1.4, 0.6 * sin(a))] for a in (0, 1.5, 3, 4.4)], 0.07, m["copper"], self.right, 6)
        self.gus = Robot(m, "gus", says=cue["says"]["gus"], seed=4)
        self.sparks = c.Sparks(26, 5)
        self.glare = c.lamp("Sign light", (0, 21, 8), (0, 9, 1), (22, 7), 5, c.RED)
        self.front = c.lamp("Front", (-14, 26, 34), (0, 10, 0), (20, 20), 4.6, (1.0, 0.80, 0.62), shine=False)
        self.edge = c.lamp("Edge", (22, 22, -16), (0, 10, 0), (14, 26), 7, (0.35, 0.62, 1.0))
        self.edge2 = c.lamp("Edge 2", (-24, 12, -14), (0, 10, 0), (12, 24), 4.0, (0.30, 0.60, 0.95))
        self.town = c.lamp("Town", (0, 60, -20), (0, 0, -50), (90, 40), 1.6, (0.4, 0.62, 1.0), shine=False)

    def pose(self, f, t):
        q = self.cue
        snap = q["snap"]
        s = t - snap
        gone = max(0.0, s)
        tremble = (0.5 + 0.5 * min(1, gone * 3)) * (0.06 * sin(53 * t) + 0.05 * sin(37 * t + 1))
        crouch = act(q["crouch"], t) + 0.012 * tremble * 10
        squash = act(q["squash"], t)
        b = self.gus.b
        top = b["hip"] * (1 - crouch) + b["tall"] * squash + 0.95 + b["head"][1] * 0.98 / 2 + b["head"][1] * 0.845
        tilt = radians(act(q["tilt"], t) + tremble * 4)
        middle = Vector((0.6, top + (H / 2 + 1.3) / cos(tilt) + 0.05, 0.6))
        c.move(f, self.sign, middle, (radians(-3), 0, tilt))
        face = Matrix.Rotation(tilt, 3, "Z")
        lug = middle + face @ Vector((-8.5, H / 2 + 2.4, -1))
        span = MOUNT - lug
        self.left.rotation_mode = "QUATERNION"
        c.key(f, self.left, "location", lug)
        c.key(f, self.left, "rotation_quaternion", Vector((0, 1, 0)).rotation_difference(span.normalized()))
        c.key(f, self.left, "scale", (1, span.length, 1))
        lug2 = middle + face @ Vector((8.5, H / 2 + 2.4, -1))
        whip = 0 if s < 0 else exp(-s * 2.2) * sin(9 * s)
        recoil = 13 * min(1, max(0, s) / 0.16) ** 0.6
        c.move(f, self.right, (lug2.x if s < 0 else lug2.x + 0.6 + 2 * whip, lug2.y - 13 + (0 if s < 0 else 2.4 + recoil * 0.62), -0.5), (0.3 * whip, 0, 0.55 * whip))
        hands = [middle + face @ Vector((x, -H / 2 - 1.35, 0.5)) for x in (-6.0, 5.8)]
        look = act(q["look"], t)
        self.gus.pose(f, t, (0, 0, 0), 0, crouch, (0.25 * tremble * 4, 0), 0, act(q["lean"], t), 3 * tremble, 0, squash,
                      look=look, share=0.5, turn=(0, 0, act(q["roll"], t) + 5 * tremble), wide=act(q["wide"], t), brow=act(q["brow"], t), angry=act(q["angry"], t), squint=act(q["squint"], t),
                      smile=-0.75, hands=hands, grip=(0.55, 0.55), palms=[((0, 0.6, 1), (-1, 0.2, 0)), ((0, 0.6, 1), (1, 0.2, 0))], shrug=0.9,
                      feet=[Vector((-3.5, 0, 0.9)), Vector((3.5, 0, 0.5))], knees=[(-1.0, 0.1, 0.8), (1.0, 0.1, 0.8)], charge=2.2)
        flick = 1.0
        for a in q["flicker"]:
            if a <= t < a + 0.07 or a + 0.11 <= t < a + 0.15:
                flick = 0.25
        off = q.get("off", 99)
        if t >= off:
            flick = 0.0
        c.dial(f, self.level, 0.95 * flick)
        c.power(f, self.glare, 5.5 * flick)
        for i, level in enumerate(self.windows):
            at = q["dark"][i % len(q["dark"])]
            on = 1.0 if t < at else (0.5 if at + 0.05 < t < at + 0.09 else 0.0)
            c.dial(f, level, 0.9 * on + 0.012)
        c.power(f, self.front, 4.4 * (0.6 + 0.4 * flick) if t < off else 0)
        for o, k in ((self.edge, 7), (self.edge2, 4.0), (self.town, 1.6)):
            c.power(f, o, k if t < off else 0)
        end = Vector((9.2, middle.y + 9.5, 0.5))
        self.sparks.pose(f, t, [(a, end) for a in q["sparks"]])
