"""Total darkness. Two people who still have to be here tomorrow."""

from math import pi, radians, sin

import cell as c
from mathutils import Matrix, Vector
from robot import Robot, act


class Place:
    def __init__(self, scene, m, cue):
        self.cue = cue
        c.sky(scene, (0.0015, 0.0022, 0.004), (0.0008, 0.0012, 0.0022), (0.0004, 0.0006, 0.0011))
        c.plate_floor(m, 63, 45, 0, 0)
        c.boxes("Wall", [((i * 11, 6 + k * 12, -16), (10.7, 11.7, 1.2)) for i in range(-3, 4) for k in range(4)], m["wall"], None, 0.25)
        c.d.rivets([(i * 11 + s * 4.6, 6 + k * 12 + u * 5.1) for i in range(-2, 3) for k in range(3) for s in (-1, 1) for u in (-1, 1)], dict(brass=m["steel"]), None, -15.35, 0.34)
        dead = dict()
        self.gus = Robot(m, "gus", says=cue["says"]["gus"], seed=30, paint=dead)
        self.pip = Robot(m, "pip", seed=31)
        # Emergency lamp: one bulb, one cage, one supervisor
        g = self.lamp = c.group("Lantern")
        c.turned("Lamp foot", [(0, -1.5), (0.95, -1.4), (1.0, -0.5), (0.8, -0.3), (0, -0.3)], m["hat"], g, up=True, sides=36)
        glass, self.level = c.glow("Lamp glass", (1.0, 0.62, 0.26), 0.0)
        c.turned("Lamp glass", [(0.62, -0.35), (0.74, 0.1), (0.74, 0.8), (0.5, 1.25), (0, 1.4)], glass, g, up=True, sides=36)
        c.pipes("Cage", [[(0.95 * a, -0.4, 0.95 * b), (0.98 * a, 0.9, 0.98 * b), (0.55 * a, 1.6, 0.55 * b), (0, 1.75, 0)] for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))], 0.09, m["steel"], g, 8)
        c.pipes("Handle", [[(-0.8, 1.5, 0), (-0.5, 2.4, 0), (0.5, 2.4, 0), (0.8, 1.5, 0)]], 0.12, m["steel"], g, 8)
        # What is left of the bicycle
        b = self.bar = c.group("Handlebar")
        c.capsule("Bar", (-2.2, 0, 0), (2.2, 0, 0), 0.20, m["steel"], b), c.capsule("Grip", (-2.5, 0, 0), (-1.4, 0, 0), 0.30, m["rubber"], b), c.capsule("Grip", (1.4, 0, 0), (2.5, 0, 0), 0.30, m["rubber"], b)
        c.pipes("Stem", [[(0, 0, 0), (0.1, -1.4, -0.1), (0.5, -1.9, -0.1)]], 0.22, m["orange"], b, 12)
        self.glow = c.lamp("Lamp light", (0.6, 7.2, 13.2), (0.0, 12.5, 7), (2.6, 2.6), 0, (1.0, 0.60, 0.28))
        self.back = c.lamp("Lamp on wall", (0.4, 9, 6), (0, 12, -16), (4, 4), 0, (1.0, 0.52, 0.22), shine=False)
        self.cool = c.lamp("Last blue", (18, 26, -8), (0, 12, 6), (8, 22), 0, (0.30, 0.55, 1.0))
        self.cool2 = c.lamp("Last blue 2", (-20, 24, -8), (0, 12, 6), (8, 22), 0, (0.30, 0.55, 1.0))

    def pose(self, f, t):
        q = self.cue
        on = act(q["lamp"], t) * (1 + 0.04 * sin(2 * pi * 7.3 * t) + 0.03 * sin(2 * pi * 11.9 * t))
        c.dial(f, self.level, 4.5 * on), c.power(f, self.glow, 9.0 * on), c.power(f, self.back, 1.1 * on), c.power(f, self.cool, 3.0 * on), c.power(f, self.cool2, 2.2 * on)
        w, p = q["gus"], q["pip"]
        at = Vector(w["at"])
        k = lambda d, n, o=0.0: act(d[n], t) if n in d else o  # noqa: E731
        lamp = at + act(w["lampat"], t)
        c.move(f, self.lamp, lamp, (0, 0, 0.05 * sin(2 * pi * 0.6 * t)))
        self.gus.pose(f, t, at, k(w, "yaw"), k(w, "crouch"), look=k(w, "look"), share=k(w, "share"), wide=k(w, "wide"), wink=(k(w, "winkl", 1), k(w, "winkr", 1)), brow=k(w, "brow"), angry=k(w, "angry"), squint=k(w, "squint"), smile=-0.35, shrug=k(w, "shrug"),
                      squash=k(w, "squash", 1), turn=(0, 0, k(w, "roll")), hands=[None, lamp + Vector((0.2, -0.9, 0.2))], grip=(0.3, 0.8), palms=[None, ((-0.65, 0.1, 0.6), (0.6, 0.1, 0.7))], hat=(0, -11, 4), charge=0.0, eyes=k(w, "eyes"), idle=False)
        at = Vector(p["at"])
        bar = at + act(p["bar"], t)
        yaw = k(p, "yaw")
        m3 = Matrix.Rotation(radians(yaw), 3, "Y")
        c.move(f, self.bar, bar, (0, radians(yaw), radians(-9)))
        self.pip.pose(f, t, at, yaw, k(p, "crouch"), look=k(p, "look"), share=k(p, "share"), wide=k(p, "wide"), brow=k(p, "brow"), angry=k(p, "angry"), smile=k(p, "smile"), squint=k(p, "squint"), hands=[bar + m3 @ Vector((s * 1.95, 0.25 * -s * -0.6, 0)) for s in (-1, 1)], grip=(0.9, 0.9),
                      palms=[((0, 0.2, 1), (0, 1, -0.2))] * 2, hat=(0.1, 9, -4), eyes=k(p, "eyes"), turn=(0, 0, k(p, "roll")), idle=False)
