"""Humor intake. A joke from three weeks ago is received, examined, and not found funny."""

from math import radians, sin

import stage
import world as w
from mathutils import Vector
from motion import ease, glide, ring, span


class Set:
    def __init__(self, scene, m, cue):
        self.cue = cue
        stage.backdrop(scene.world, (0.1, 0.3, -1), inner=(0.03, 0.05, 0.04), mid=(0.012, 0.022, 0.018), outer=(0.004, 0.008, 0.007))
        w.boxes("Wall", [((x, y, -14), (23.5, 23.5, 2)) for x in (-36, -12, 12, 36) for y in (-36, -12, 12, 36)], m["green"], None, 0.35)
        w.boxes("Wall back", [((0, 0, -15.4), (120, 130, 1))], m["dark"], None, 0)
        w.sp.tubes("Conveyor pipes", [[(-40, y, -11), (40, y, -11)] for y in (19, 23)], 1.1, m["satin"], None, 16)
        self.table = d = w.group("Table", None, (0, -9, 0), (radians(-32), 0, 0))
        w.slab("Bed", 60, 25, 0.5, -2, -0.6, m["ivory"], d, (0, 0), 0.3)
        w.boxes("Belt", [((0, 0, -0.35), (70, 17, 0.5))], m["ink"], d, 0)
        self.slats = w.group("Belt slats", d)
        w.boxes("Belt slats", [((x, 0, -0.08), (0.35, 16.6, 0.1)) for x in range(-66, 67, 6)], m["deep"], self.slats, 0)
        w.boxes("Belt edges", [((0, s * 9.4, 0.2), (70, 1.5, 1.6)) for s in (-1, 1)], m["satin"], d, 0.3)
        self.slip = s = w.group("Joke", d)
        w.slab("Joke", 20, 11.8, 0.3, 0.0, 0.10, m["paper"], s, bevel=0.03)
        w.slab("Joke tab", 9.5, 2.4, 0.4, 0.0, 0.10, m["paper"], s, (-4.6, 6.6), 0.03)
        w.words("3 WEEKS AGO", 1.35, m["green"], s, (-4.6, 6.55, 0.12), "narrow", space=1.04)
        w.words("haha jk", 5, m["ink"], s, (0, 0.4, 0.115), "wide", width=16.6)
        self.clamps = []
        for x in (-1, 1):
            g = w.group("Clamp", d, (x * 11.6, 0, 0.9))
            w.boxes("Clamp", [((0, 0, 0), (2.6, 7, 1.2))], m["brass"], g, 0.25)
            w.boxes("Clamp pad", [((-x * 1.5, 0, -0.25), (0.8, 6, 0.8))], m["red"], g, 0.15)
            self.clamps.append((g, x))
        self.mark = w.denied(m, s, 14.5, radians(-8), "SUSPICIOUS")
        self.mark.location = (1.6, -3.9, 0.125)
        self.press = p = w.group("Stamp arm", d, (1.6, -3.9, 0))
        w.slab("Pad", 17.4, 5.8, 0.6, 0.02, 1.0, m["stain"], p, bevel=0.1)
        w.slab("Head", 18.4, 6.8, 0.8, 1.0, 3.6, m["green"], p, bevel=0.35)
        w.turned("Ram", [(2.4, 3.6), (2.4, 5), (1.5, 5.6), (1.5, 44)], m["brass"], p, (0, 0, 0), 48)
        w.boxes("Front", [((0, -31, 13), (60, 24, 2))], m["green"], None, 0.4)
        w.plaque(m, "HUMOR INTAKE", 2.4, 24, 4.4, None, (0, -21.8, 14.6), width=20, plate="ivory", ink="ink")
        neck = [(0, 26, -8), (0, 18, -9), (0, 10, -9), (0, 4, -6.6), (0, 0, -4.0)]
        self.clerk = w.Inspector(m, at=cue["at"], size=1.55, neck=neck)
        w.lamp("Key", (-34, 44, 52), (0, -4, 0), (34, 34), 7.5, (1.0, 0.86, 0.66))
        w.lamp("Fill", (42, 2, 46), (0, 0, 0), (36, 60), 1.2, (0.72, 0.95, 0.85))
        w.lamp("Edge", (24, 34, -6), (0, 4, 0), (30, 8), 3.0, (1.0, 0.70, 0.40))
        self.halt = w.lamp("Verdict", (-14, 26, 20), (0, -8, 0), (10, 10), 0, w.RED, shine=False)

    def pose(self, f, t):
        c = self.cue
        a, b = c["arrive"]
        x = -44 * (1 - span(t, a, b)) ** 1.6
        w.move(f, self.slip, (x + 0.5 * ring(t, b, 5, 9), 0, 0), (0, 0, radians(1.4)))
        w.move(f, self.slats, ((x % 6) - 6, 0, 0))
        for g, side in self.clamps:
            w.move(f, g, (side * (11.6 + 7 * (1 - glide(t, c["clamp"], c["clamp"] + 0.09))), 0, 0.9))
        hit, up = c["stamp"], c["stamp"] + 0.16
        z = 34 * (1 - span(t, hit - 0.12, hit) ** 2.2) if t < up else 34 * ease(span(t, up, up + 0.4))
        w.move(f, self.press, (1.6, -3.9, 0.14 + z), (0, 0, radians(-8)))
        w.shown(f, self.press, z < 33.5)
        w.shown(f, self.mark, t >= hit)
        w.power(f, self.halt, 4 * glide(t, hit, hit + 0.05))
        look, lids = w.gesture([(q, tuple(v)) for q, v in c["look"]], t), w.gesture(c["lids"], t)
        self.clerk.pose(f, look, lids * w.blink(t, *c["blink"]), w.gesture(c["pupil"], t), Vector((0, 0, 0)) + Vector(w.gesture([(q, tuple(v)) for q, v in c["lean"]], t)))

    def shake(self, t):
        return 0, 0.35 * ring(t, self.cue["stamp"], 11, 11) + 0.12 * ring(t, self.cue["clamp"] + 0.08, 14, 14), 0
