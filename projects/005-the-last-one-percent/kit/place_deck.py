"""The control deck. A supervisor says nobody panic. Everybody behind disagrees."""

from math import pi, sin

import cell as c
from mathutils import Vector
from robot import Robot, act


class Place:
    def __init__(self, scene, m, cue):
        self.cue = cue
        c.sky(scene)
        c.plate_floor(m, 90, 45, 0, 0)
        c.hazard(m, 90, 1.4, (0, -0.9, 22.8), n=34)
        wall = []
        for i in range(-4, 5):
            for k in range(4):
                wall.append(((i * 11, 6 + k * 12, -23), (10.7, 11.7, 1.2)))
        c.boxes("Wall", wall, m["wall"], None, 0.25)
        c.d.rivets([(i * 11 + s * 4.6, 6 + k * 12 + u * 5.1) for i in range(-3, 4) for k in range(4) for s in (-1, 1) for u in (-1, 1)], dict(brass=m["steel"]), None, -22.35, 0.34)
        c.pipes("Mains", [[(-50, y, -20.5), (50, y, -20.5)] for y in (33.5, 36.3)], 1.0, m["satin"])
        c.boxes("Clamps", [((x, 34.9, -20.6), (1.2, 6.4, 2.8)) for x in range(-36, 37, 12)], m["iron"], None, 0.2)
        # The plan
        g = c.group("Plan", None, (-1.0, 27.4, -21.6))
        c.slab("Plan board", 22, 9.6, 0.8, -0.3, 0.4, m["hat"], g)
        c.slab("Plan face", 20.8, 8.4, 0.5, 0.3, 0.5, m["paper"], g, bevel=0.05)
        c.words("EMERGENCY PLAN", 2.6, m["red"], g, (0, 2.1, 0.52), "narrow", extrude=0.03, width=18.6)
        c.words("STEP 1: HOPE", 3.0, m["ink"], g, (0, -1.7, 0.52), "narrow", extrude=0.03, width=15.5)
        self.beacons = [c.d.beacon(m, None, (x, 30.8, -20.8), f"Beacon {x}", 1.0) for x in (-16.5, 14.5)]
        self.gus = Robot(m, "gus", says=cue["says"]["gus"], seed=9)
        c.capsule("Microphone", (-1.3, 0, 0), (1.5, 0, 0), 0.50, m["iron"], self.gus.parts["handL"]).location = (0, -0.1, 1.15)
        c.ball("Microphone head", 0.78, m["steel"], self.gus.parts["handL"], (2.1, -0.1, 1.15))
        paints = [dict(), dict(body="orange", hat="hat"), dict(body="steel", low="teal", hat="orange"), dict(body="cream", low="navy", hat="hat"), dict(body="copper", hat="white")]
        self.crew = [Robot(m, r[0], f"Crew {i}", seed=20 + i, paint=paints[i % 5]) for i, r in enumerate(cue["runners"])]
        self.key = c.lamp("Key", (-15, 30, 30), (0, 11, 8), (18, 18), 6.0, (1.0, 0.80, 0.58))
        self.rim = c.lamp("Rim", (18, 26, -8), (0, 12, 9), (10, 22), 7.0, (0.36, 0.62, 1.0))
        self.back = c.lamp("Back", (0, 40, 2), (0, 10, -16), (50, 10), 3.4, (0.50, 0.72, 1.0), shine=False)
        self.alarm = [c.lamp(f"Alarm {s}", (s * 24, 30, -4), (-s * 4, 10, -14), (12, 12), 0, c.RED) for s in (-1, 1)]

    def pose(self, f, t):
        q = self.cue
        pulse = [(0.5 + 0.5 * sin(2 * pi * (1.7 * t + 0.5 * k))) ** 2 for k in (0, 1)]
        for k in (0, 1):
            c.power(f, self.alarm[k], 7.5 * pulse[k]), c.dial(f, self.beacons[k], 0.1 + 2.2 * pulse[k])
        for r, (kind, x0, speed, z, phase) in zip(self.crew, q["runners"]):
            ahead = Vector((x0 + speed * t + (30 if speed > 0 else -30), 14, z + 4))
            r.run(f, t, x0, speed, z, rate=abs(speed) / (9.5 if kind != "pip" else 5.6), phase=phase, look=ahead, wide=1.15, brow=1, angry=-0.8, gape=0.75 + 0.25 * sin(19 * t + phase * 9), smile=-0.5)
        self.gus.pose(f, t, (0, 0, 9), 0, act(q["crouch"], t), look=act(q["look"], t), share=act(q["share"], t), wide=act(q["wide"], t), brow=act(q["brow"], t), angry=act(q["angry"], t),
                      smile=-0.25, shrug=act(q["shrug"], t), turn=(0, 0, act(q["roll"], t)), squash=act(q["squash"], t), charge=1.4,
                      hands=[Vector((-1.7, act(q["mic"], t), 13.9)), None], grip=(0.85, 0.3), palms=[((1, 0.05, -0.1), (0.1, -0.35, 1)), None])
