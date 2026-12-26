"""DRAGON TRUCK. The least efficient thing a phone can be asked to do."""

from math import cos, pi, radians, sin

import cell as c
import numpy as np
from mathutils import Vector
from robot import Robot, act


class Place:
    def __init__(self, scene, m, cue):
        self.cue = cue
        c.sky(scene, (0.05, 0.012, 0.030), (0.018, 0.006, 0.016), (0.006, 0.004, 0.010))
        c.plate_floor(m, 99, 90, 0, -20)
        rng = np.random.default_rng(17)
        lots = [(x, -4, -78, rng.uniform(8, 12), rng.uniform(26, 60), 7) for x in range(-66, 67, 12)]
        self.far = c.skyline(m, rng, lots, 3, "f", 1.1, 0.5)
        self.truck = g = c.group("Truck")
        c.slab("Body", 31, 19, 4, -9, 7, m["red"], g, (0, 23), 1.2)
        c.slab("Cab", 25, 11, 3, -10, 3, m["red"], g, (0, 36.5), 1.0)
        c.slab("Windscreen", 21, 7.5, 2, 2.6, 3.3, m["black"], g, (0, 36.8), 0.2)
        c.slab("Grille", 25, 11.5, 2.4, 6.6, 7.4, m["ink"], g, (0, 17.6), 0.2)
        teeth = []
        for k in range(8):
            for up in (0, 1):
                x = -10.5 + 3.0 * k + 0.0
                y0, y1 = (23.0, 18.4) if up else (12.2, 16.8)
                teeth.append([(x - 1.35, y0), (x, y1), (x + 1.35, y0)][:: 1 if up else -1])
        c.sp.plate("Teeth", teeth, 7.3, 8.6, m["white"], g, 0.25, 2)
        gold, self.gold = c.glow("Gold", (1.0, 0.50, 0.04), 1.0)
        eyes, self.eyes = c.glow("Truck eyes", (1.0, 0.82, 0.30), 3.0)
        for s in (-1, 1):  # headlights with a temper
            eye = [(s * x, y) for x, y in ((3.4, 26.0), (13.2, 30.4), (12.6, 26.0), (7.6, 24.4))]
            c.sp.plate("Headlight", [eye if s < 0 else eye[::-1]], 6.8, 8.0, eyes, g, 0.2, 2)
            c.boxes("Lid", [], m["ink"], g) if False else None
            horn = [(s * (11 + 7.5 * sin(1.7 * u)), 42 + 13 * u, 0 - 1.5 * u) for u in np.linspace(0, 1, 14)]
            for i, (a, b) in enumerate(zip(horn, horn[1:])):
                c.capsule("Horn", a, b, 1.9 * (1 - 0.88 * i / 13), m["white"], g, 18)
            for k in range(2):  # stacks
                x = s * (19.5 + 3.2 * k)
                c.cylinder("Stack", (x, 22, -7), (x, 46 - 3 * k, -7), 1.25, m["steel"], g, 24)
        self.flames = []
        fire, self.fire = c.glow("Flame", (1.0, 0.34, 0.04), 3.0)
        core, _ = c.glow("Flame core", (1.0, 0.80, 0.35), 4.0)
        for s in (-1, 1):
            for k in range(2):
                fl = c.group("Flame", g, (s * (19.5 + 3.2 * k), 46.5 - 3 * k, -7))
                for r, h, mat, z in ((1.25, 8.0, fire, 0), (0.7, 5.0, core, 0.75)):
                    c.turned("Flame", [(0, 0), (r * 0.8, 0.5), (r, 1.6), (r * 0.72, h * 0.5), (r * 0.25, h * 0.85), (0, h)], mat, fl, (0, 0, z), 20, up=True)
                self.flames.append(fl)
        self.wheels = []
        for s in (-1, 1):
            w = c.group("Wheel", g, (s * 23.5, 13, -2))
            tyre = c.turned("Tyre", [(8, -5.4), (11.6, -5.4), (12.8, -4.2), (13.0, 0), (12.8, 4.2), (11.6, 5.4), (8, 5.4)], m["rubber"], w, sides=72)
            tyre.rotation_euler.y = radians(90)
            lugs = c.group("Lugs", w)
            for k in range(18):
                a = 2 * pi * k / 18
                c.boxes("Lug", [((-2.9, 0, 0), (4.6, 1.5, 1.7)), ((2.9, 0, 0), (4.6, 1.5, 1.7))], m["iron"], c.group("Lug turn", lugs, (0, 13.1 * cos(a), 13.1 * sin(a)), (a, 0, 0)), 0.25)
            self.wheels.append(w)
        # Title
        self.title = s = c.group("Title", None, (0, 62, -14))
        c.slab("Title plate", 47, 21, 3, -1.6, 0, m["ink"], s, bevel=0.4)
        hot, self.hot = c.glow("Title edge", (1.0, 0.05, 0.22), 1.6)
        c.rim("Title edge", 45.6, 19.6, 2.5, 0.6, -0.3, 0.5, hot, s, bevel=0.15)
        c.words("DRAGON", 10, gold, s, (0, 4.6, 0.05), "wide", extrude=0.7, width=41, bold=0.1)
        c.words("TRUCK", 10, gold, s, (0, -4.8, 0.05), "wide", extrude=0.7, width=34, bold=0.1)
        self.gus = Robot(m, "gus", says=cue["says"].get("gus", ()), seed=15)
        self.pip = Robot(m, "pip", seed=16)
        self.key = c.lamp("Key", (-16, 24, 36), (0, 11, 10), (18, 18), 5.0, (1.0, 0.84, 0.70))
        self.hero = c.lamp("Truck light", (-30, 60, 30), (0, 26, -20), (30, 30), 0, (1.0, 0.70, 0.52))
        self.beam = [c.lamp(f"Headlight {s}", (s * 9, 28, -10), (s * 2, 8, 12), (10, 5), 0, (1.0, 0.72, 0.34)) for s in (-1, 1)]
        self.pink = c.lamp("Pink", (32, 40, -4), (4, 14, -2), (12, 30), 0, (1.0, 0.10, 0.36))

    def pose(self, f, t):
        q = self.cue
        z, on = act(q["drive"], t), act(q["on"], t)
        rumble = 0.22 * on * sin(2 * pi * 13 * t)
        c.move(f, self.truck, (0.1 * sin(31 * t) * on, rumble, z))
        for w in self.wheels:
            c.move(f, w, None, (z / 13 + 0.0, 0, 0))
        c.move(f, self.title, (0, act(q["title"], t), -14))
        beat = 0.72 + 0.28 * (sin(2 * pi * 6 * t) > 0)
        c.dial(f, self.gold, (0.35 + 0.75 * beat) * on + 0.02), c.dial(f, self.hot, 1.7 * on * (1.72 - beat)), c.dial(f, self.eyes, 3.0 * min(1, on + 0.6))
        c.dial(f, self.fire, 3.0)
        for i, g in enumerate(self.flames):
            k = on * (0.75 + 0.35 * sin(41 * t + 2.3 * i)) + 0.001
            c.key(f, g, "scale", (0.7 + 0.4 * k, k, 0.7 + 0.4 * k))
        c.power(f, self.hero, 6.5 * on), c.power(f, self.pink, 12 * on * (1.6 - beat))
        for o in self.beam:
            c.power(f, o, 10 * max(on, act(q["glare"], t)))
        for i, level in enumerate(self.far):
            c.dial(f, level, 0.6 * (1 if t < q["fail"][i] else 0.0) + 0.01)
        for r, k in ((self.gus, "gus"), (self.pip, "pip")):
            w = q[k]
            at = Vector(w["at"])
            get = lambda n, o=0.0: act(w[n], t) if n in w else o  # noqa: E731, B023
            r.pose(f, t, at, get("yaw"), get("crouch", 0.06), look=get("look"), share=get("share", 0.5), wide=get("wide", 1.0), brow=get("brow"), angry=get("angry"), squint=get("squint"), smile=get("smile"), gape=get("gape"), shrug=get("shrug"),
                   lean=get("lean"), hands=[at + act(h, t) if h else None for h in w["hands"]], grip=(0.2, 0.2), hat=(0, 0, get("hat")), turn=(get("turn"), 0, get("roll")), charge=1.4)
