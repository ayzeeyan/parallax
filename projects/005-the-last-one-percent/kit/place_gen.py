"""Backup power: a very large machine and the very small person running it. modes: ride, whirl."""

from math import cos, pi, radians, sin

import cell as c
import numpy as np
from mathutils import Matrix, Vector
from robot import Robot, act

SEAT, CRANK, AHEAD, TURN = 4.7, 1.22, 0.95, 0.52


class Place:
    def __init__(self, scene, m, cue):
        self.cue, self.whirl = cue, cue["mode"] == "whirl"
        c.sky(scene)
        c.plate_floor(m, 81, 45, 0, -2)
        c.boxes("Wall", [((i * 12, 6 + k * 12, -25), (11.7, 11.7, 1.2)) for i in range(-4, 5) for k in range(7)], m["wall"], None, 0.25)
        # Generator
        hub = c.group("Generator", None, (0, 37, -17))
        c.turned("Casing", [(19, -5), (19, 4), (20, 5.5), (25, 5.5), (26.5, 4), (26.5, -5)], m["navy"], hub, sides=96)
        c.turned("Casing lip", [(18.6, 3.6), (18.6, 5.8), (19.8, 6.4), (20.6, 5.8)], m["copper"], hub, sides=96)
        c.turned("Outer lip", [(24.6, 5.4), (25.2, 6.2), (26.4, 5.8), (26.9, 4.2)], m["satin"], hub, sides=96)
        for k in range(14):
            a = 2 * pi * k / 14
            g = c.group("Coil", hub, (22.6 * cos(a), 22.6 * sin(a), 5.0), (0, 0, a))
            c.pipes("Winding", [[(-1.7 + 0.68 * j, -2.6, 0.2), (-1.7 + 0.68 * j, -2.2, 1.6), (-1.7 + 0.68 * j, 2.2, 1.6), (-1.7 + 0.68 * j, 2.6, 0.2)] for j in range(6)], 0.34, m["copper"], g, 10)
        self.rotor = c.group("Rotor", hub)
        for k in range(9):
            a = 2 * pi * k / 9
            blade = c.group("Blade turn", self.rotor, (0, 0, 0), (0, 0, a))
            g = c.group("Blade", blade, (10.6, 0, 0), (radians(34), 0, 0))
            c.slab("Blade", 14.5, 4.6, 1.6, -0.3, 0.3, m["steel" if k % 3 else "copper"], g, bevel=0.2)
        c.turned("Nose", [(0, 6), (2.2, 5.6), (3.8, 4.0), (4.4, 1.5), (4.4, -3)], m["hat"], self.rotor, sides=64)
        c.turned("Back", [(0, -4), (19, -4)], m["ink"], hub, sides=64)
        sign = c.group("Name", None, (0, 68.5, -15))
        c.slab("Name plate", 40, 9, 1.0, -0.5, 0.4, m["hat"], sign)
        c.slab("Name face", 38.4, 7.4, 0.7, 0.3, 0.5, m["ink"], sign, bevel=0.05)
        lit, self.name = c.glow("Name light", (1.0, 0.66, 0.16), 1.0)
        c.words("BACKUP POWER", 6, lit, sign, (0, 0, 0.5), "narrow", extrude=0.1, width=35)
        c.boxes("Feet", [((s * 17, 7, -17), (8, 14, 9)) for s in (-1, 1)], m["navy"], None, 0.4)
        # Days, counted
        tally = c.group("Tally", None, (7.6, 9.0, -10))
        c.boxes("Board", [((0, 0, -0.3), (9, 8.6, 0.5)), ((-3.6, -7, -0.4), (0.7, 8, 0.5)), ((3.6, -7, -0.4), (0.7, 8, 0.5))], m["iron"], tally, 0.1)
        c.slab("Slate", 8.2, 7.8, 0.3, -0.1, 0.05, m["ink"], tally, bevel=0.03)
        marks = []
        for j in range(8):
            x, y = (-3.0, 1.0)[j % 2], 2.8 - 1.75 * (j // 2)
            marks += [[(x + 0.45 * i, y - 0.55, 0.08), (x + 0.45 * i + 0.05, y + 0.55, 0.08)] for i in range(4)] + [[(x - 0.3, y - 0.35, 0.10), (x + 1.7, y + 0.35, 0.10)]]
        c.pipes("Chalk", marks, 0.09, m["white"], tally, 6)
        # The bicycle, turned towards us
        self.bike = b = c.group("Bicycle", None, (0, 0, 0), (0, radians(cue["yaw"]), 0))
        c.pipes("Tubes", [[(0, 0.6, -2.2), (0, 3.4, -0.5)], [(0, 3.4, -0.5), (0, SEAT - 0.75, -0.25)], [(0, 3.3, -0.4), (0, SEAT - CRANK, AHEAD)], [(0, SEAT - CRANK, AHEAD), (0, 5.4, 2.7)], [(0, 0.6, 3.2), (0, 6.3, 2.5)]], 0.24, m["orange"], b, 14)
        c.boxes("Feet of the bicycle", [((0, 0.35, -2.2), (4.4, 0.6, 0.9)), ((0, 0.35, 3.2), (4.4, 0.6, 0.9))], m["iron"], b, 0.15)
        c.slab("Saddle", 2.0, 2.2, 0.8, -0.25, 0.2, m["rubber"], c.group("Saddle", b, (0, SEAT - 0.78, -0.2), (radians(-90), 0, 0)))
        self.bars = c.group("Handlebar", b, (0, 6.4, 2.5))
        c.capsule("Bar", (-2.3, 0, 0), (2.3, 0, 0), 0.20, m["steel"], self.bars), c.capsule("Grip L", (-2.5, 0, 0), (-1.4, 0, 0), 0.30, m["rubber"], self.bars), c.capsule("Grip R", (1.4, 0, 0), (2.5, 0, 0), 0.30, m["rubber"], self.bars)
        self.crank = c.group("Crank", b, (0, SEAT - CRANK, AHEAD))
        w = c.turned("Chainwheel", [(0.45, -0.12), (1.05, -0.12), (1.05, 0.12), (0.45, 0.12)], m["copper"], self.crank, (0.35, 0, 0), 40)
        w.rotation_euler.y = radians(90)
        c.cylinder("Axle", (-0.8, 0, 0), (0.8, 0, 0), 0.16, m["steel"], self.crank)
        c.cylinder("Crank R", (0.75, 0, 0), (0.75, TURN, 0), 0.13, m["steel"], self.crank), c.cylinder("Crank L", (-0.75, 0, 0), (-0.75, -TURN, 0), 0.13, m["steel"], self.crank)
        self.pedals = [c.group(f"Pedal {i}", b) for i in (0, 1)]
        for g in self.pedals:
            c.boxes("Pedal", [((0, -0.1, 0), (1.1, 0.2, 0.9))], m["iron"], g, 0.05)
        c.pipes("Belt", [[(x + 0.35, SEAT - CRANK + dy, AHEAD), (x * 0.2, 36.5 + 3 * dy, -11.5)] for x in (0.35,) for dy in (-0.9, 0.9)], 0.14, m["rubber"])
        c.pipes("Bracket", [[(0, 5.2, 2.7), (0, 4.5, 3.4), (0, 4.4, 4.3), (0, 4.8, 4.3)]], 0.14, m["steel"], b, 10)
        # What it is all for
        lamp = c.group("Bulb", b, (0, 5.4, 4.3))
        c.turned("Socket", [(0, -0.9), (0.42, -0.8), (0.46, 0.1), (0.3, 0.2)], m["copper"], lamp, up=True, sides=28)
        glass, self.bulb = c.glow("Bulb", (1.0, 0.60, 0.22), 0.4)
        c.turned("Bulb", [(0.30, 0.1), (0.34, 0.32), (0.44, 0.55), (0.60, 0.77), *((0.84 * cos(a), 1.26 + 0.84 * sin(a)) for a in [radians(q) for q in range(-34, 86, 8)]), (0, 2.10)], glass, lamp, up=True, sides=36)
        self.pip = Robot(m, "pip", says=cue["says"]["pip"], seed=3)
        self.sweat = c.Sparks(9, 8, (0.45, 0.75, 1.0), 0.11, 0.8)
        self.sparks = c.Sparks(50, 6, size=0.13) if self.whirl else None
        self.big = c.lamp("Machine", (-34, 62, 26), (0, 37, -14), (26, 26), 6.0, (0.62, 0.80, 1.0))
        self.warm = c.lamp("Machine warm", (34, 20, 22), (0, 36, -14), (18, 30), 5.0, (1.0, 0.55, 0.28))
        self.key = c.lamp("Key", (-9, 17, 17), (0, 7, 0), (9, 9), 6.5, (1.0, 0.80, 0.58))
        self.edge = c.lamp("Edge", (10, 15, -9), (0, 7, 0), (7, 12), 9.0, (0.34, 0.64, 1.0))
        self.alarm = c.lamp("Alarm", (14, 26, 14), (0, 9, 0), (12, 12), 0, c.RED)

    def pose(self, f, t):
        q = self.cue
        turned = act(q["turned"], t) if "turned" in q else 0
        angle = 2 * pi * (q["rate"] * t + turned) if "burst" not in q else 2 * pi * (1.6 * t + q["burst"] * max(0, t - 0.12) ** 2)
        c.move(f, self.rotor, None, (0, 0, -angle * q["gear"]))
        c.move(f, self.crank, None, (angle, 0, 0))
        yaw = Matrix.Rotation(radians(q["yaw"]), 3, "Y")
        feet = []
        for i, g in enumerate(self.pedals):
            s, a = (-1 if i == 0 else 1), angle + (pi if i == 0 else 0)
            p = Vector((s * 0.98, SEAT - CRANK + TURN * cos(a), AHEAD + TURN * sin(a)))
            c.move(f, g, p)
            feet.append(yaw @ p)
        bob = sin(angle)
        rise = act(q["rise"], t) if "rise" in q else 0.0
        b = self.pip.b
        effort = act(q["effort"], t)
        at = yaw @ Vector((0, SEAT - b["hip"] + rise, -0.15))
        hands = [yaw @ Vector((s * 1.95, 6.45, 2.5)) for s in (-1, 1)]
        if self.whirl:
            shake = 0.12 * sin(71 * t)
            c.dial(f, self.bulb, 0.6 + 5 * min(1, t / 0.5) if t < q["pop"] else 0.0)
            c.power(f, self.alarm, 9 * (0.5 + 0.5 * sin(2 * pi * 5 * t)))
            k = 1 if t < q["pop"] else 0.35
            c.power(f, self.big, 6 * k), c.power(f, self.warm, 9 * k), c.power(f, self.key, 6.5 * k)
            self.sparks.pose(f, t, [(a, (9 * (-1) ** i, 22 + 5 * i, -8)) for i, a in enumerate((0.15, 0.42, 0.7))], 50)
        else:
            shake = 0
            c.dial(f, self.bulb, 0.34 + 0.22 * abs(sin(angle)) * effort)
        fly = act(q["fly"], t) if "fly" in q else 0.0
        self.pip.pose(f, t, at, q["yaw"], 0.0, shift=(0.10 * bob, 0), lean=act(q["lean"], t) + 2.5 * abs(bob) * effort, sway=5 * bob * effort + shake * 20, look=act(q["look"], t), share=act(q["share"], t),
                      wide=act(q["wide"], t), brow=act(q["brow"], t), angry=act(q["angry"], t), squint=act(q["squint"], t), smile=act(q["smile"], t), nod=act(q["nod"], t) + 3 * abs(bob) * effort, turn=(0, 0, act(q["roll"], t) - 3 * bob * effort),
                      gape=act(q["gape"], t) * (0.55 + 0.45 * sin(2 * pi * 1.9 * t)) if not self.whirl else 1.0, hands=hands, grip=(0.9, 0.9), palms=[(yaw @ Vector((0, -0.35, 1)), Vector((0, 1, 0.3)))] * 2, shrug=0.35 + 0.15 * bob, feet=feet,
                      hat=(fly, 10 * fly, 6 + 14 * fly))
        head = self.pip.head_at
        if not self.whirl:
            self.sweat.pose(f, t, [(a, head + Vector((0, 1.2, 0))) for a in q["sweat"]], 40)
        else:
            self.sweat.pose(f, t, [(0.05, head), (0.45, head)], 40)
