"""Punctuation analysis. A very large instrument for a very small mark. modes: scan, dot."""

from math import cos, pi, radians, sin

import stage
import world as w
from mathutils import Vector
from motion import ease, glide, ring, span

DOT, DR = Vector((13.4, -2.55, 0.9)), 1.15


class Set:
    def __init__(self, scene, m, cue):
        self.cue, self.scan = cue, cue["mode"] == "scan"
        stage.backdrop(scene.world, (0.1, 0.3, -1), inner=(0.03, 0.05, 0.04), mid=(0.012, 0.022, 0.018), outer=(0.004, 0.008, 0.007))
        w.boxes("Wall", [((x, y, -5), (23.5, 23.5, 2)) for x in (-36, -12, 12, 36) for y in (-48, -24, 0, 24, 48)], m["green"], None, 0.35)
        w.boxes("Wall back", [((0, 0, -6.4), (120, 130, 1))], m["dark"], None, 0)
        w.slab("Specimen", 38, 15, 0.8, -2.0, 0, m["paper"], None, (0, 0), 0.15)
        w.rim("Specimen frame", 37, 14, 0.8, 1.6, -2.4, 0.9, m["satin"], None, bevel=0.3)
        t = w.words("okay", 11.5, m["ink"], None, (-16.6, -0.6, 0.0), "wide", "LEFT", extrude=0.5, width=27.4)
        t.location.x = -16.4
        self.dot = w.group("Full stop", None, DOT)
        w.ball("Full stop", DR, m["black"], self.dot, (0, 0, 0), 0.62, 56)
        if self.scan:
            self.room(m)
        self.scanner(m) if self.scan else self.claw(m)
        self.clerk = w.Inspector(m, at=(0, 0, 0), size=1.25 if self.scan else 0.62, neck=[(0, -26, -7), (0, -16, -8), (0, -8, -7), (0, -3, -5), (0, 0, -3.9)])
        w.lamp("Key", (-34, 46, 56), (0, 0, 0), (38, 38), 7.5, (1.0, 0.86, 0.66))
        w.lamp("Fill", (44, 0, 46), (0, 0, 0), (36, 60), 1.3, (0.72, 0.95, 0.85))
        w.lamp("Edge", (26, 40, -2), (0, 0, 0), (30, 8), 3.0, (1.0, 0.70, 0.40))

    def room(self, m):
        w.plaque(m, "PUNCTUATION ANALYSIS", 3, 41, 6.6, None, (0, 17.6, -2.8), width=36)
        self.hands = [w.gauge(m, None, (x, -18.5, -3.6), 5.2, f"Gauge {x}") for x in (-13.5, 0, 13.5)]
        for x, label in ((-13.5, "WARMTH"), (0, "TONE"), (13.5, "THREAT")):
            w.words(label, 1.9, m["ivory"], None, (x, -26.4, -3.95), "narrow", space=1.05)
        w.sp.tubes("Pipes", [[(-18, -70, -2), (-18, -30, -2), (-15, -28, -2), (18, -28, -2), (21, -31, -2), (21, -70, -2)]], 0.8, m["satin"], None, 16)
        w.boxes("Console", [((0, -37, 1), (40, 12, 8))], m["ivory"], None, 0.6)
        w.boxes("Keys", [((x, -35.5 + 2.4 * k, 5.2 - 0.0 * k), (2.6, 1.5, 0.9)) for x in range(-15, 16, 5) for k in (0, 1)], m["green"], None, 0.2)

    def scanner(self, m):
        for y in (-10.6, 10.6):
            w.sp.tubes("Guide rail", [[(-40, y, 5), (40, y, 5)]], 0.75, m["brass"], None, 20)
        self.head = h = w.group("Scanner", None, (0, 0, 5))
        w.boxes("Carriage", [((0, y, 0), (9, 3.4, 3.6)) for y in (-10.6, 10.6)], m["green"], h, 0.5)
        w.boxes("Yoke", [((s * 6.6, 0, 0), (1.5, 21, 1.8)) for s in (-1, 1)], m["satin"], h, 0.25)
        frame, h = h, w.group("Lens", h, (0, -2.0, 0))
        w.turned("Barrel", [(5.0, -2.2), (5.0, 1.6), (5.4, 2.2), (6.2, 2.2), (6.8, 1.6), (6.8, -1.2), (6.2, -2.2)], m["brass"], h, sides=96)
        ring_, self.light = w.glow("Scan ring", (1.0, 1.0, 1.0), 1.0)
        self.tint = ring_.node_tree.nodes["Principled BSDF"].inputs["Emission Color"]
        w.turned("Scan ring", [(5.05, 1.2), (4.6, 1.2)], ring_, h, sides=96)
        w.sp.tubes("Cross hairs", [[(-5, 0, 0.4), (-1.9, 0, 0.4)], [(1.9, 0, 0.4), (5, 0, 0.4)], [(0, 1.9, 0.4), (0, 5, 0.4)], [(0, -5, 0.4), (0, -1.9, 0.4)]], 0.09, m["stain"], h, 6)
        self.head = frame
        self.beam = w.lamp("Scan light", (0, 0, 7.5), (0, 0, 0), (7, 7), 16, (1, 1, 1), shine=False)

    def claw(self, m):
        self.grip = g = w.group("Tweezers", None, DOT)
        self.tines = []
        for s in (-1, 1):
            tine = w.group("Tine", g, (0, 9, 0))
            w.sp.tubes("Tine", [[(0, 0, 0), (s * 1.5, -2.5, 0), (s * 1.95, -5.6, 0), (s * 1.5, -8.0, 0), (s * 1.02, -9.1, 0)]], 0.24, m["satin"], tine, 14)
            self.tines.append((tine, s))
        w.turned("Wrist", [(0, 8.6), (0.9, 8.7), (1.1, 9.4), (1.1, 11.5), (0.7, 12), (0.7, 40)], m["brass"], g, up=True, sides=40)
        w.turned("Cuff", [(1.1, 9.9), (1.45, 10.0), (1.45, 11.0), (1.1, 11.1)], m["green"], g, up=True, sides=40)
        self.tag = tag = w.group("Tag", g, (-1.9, 6.2, 0.3))
        w.sp.tubes("String", [[(0, 0, 0), (-0.5, -1.0, 0.2)]], 0.045, m["paper"], tag, 6)
        w.slab("Tag", 5.4, 2.5, 0.4, 0.15, 0.25, m["card"], tag, (-1.7, -2.2), 0.03)
        w.words("EXHIBIT A", 1.5, m["ink"], tag, (-1.7, -2.2, 0.27), "narrow", width=4.6)

    def pose(self, f, t):
        c = self.cue
        if self.scan:
            a, b, back = c["sweep"]
            x = -21 + (22.5 + 21) * (0.5 * span(t, a, b) + 0.5 * ease(span(t, a, b)))
            x += (DOT.x - 22.5) * glide(t, back, back + 0.28)  # wait. go back
            hot = glide(t, back + 0.2, back + 0.3)
            for k, hand in enumerate(self.hands):
                v = (0.75, 0.5, 0.05)[k] + 0.03 * sin(9 * t + k)
                w.needle(f, hand, v + ((0.02, 0.5, 1.02)[k] - v) * min(1, 1.1 * hot))
            w.move(f, self.head, (x, 0, 5))
            w.move(f, self.beam, (x, -2, 7.5))
            w.power(f, self.beam, 16)
            color = tuple(a + (b - a) * hot for a, b in zip((1.0, 0.80, 0.52), w.RED))
            w.key(f, self.beam.data, "color", color)
            self.tint.default_value = (*color, 1)
            self.tint.keyframe_insert("default_value", frame=f)
            w.dial(f, self.light, 1.6 + 1.2 * hot)
        else:
            self.lift(f, t)
        at = Vector(c["at"])
        if not self.scan:
            at = at + Vector((9 * (1 - glide(t, *c["enter"])), 0, 0))
        look, lids = w.gesture([(a, tuple(b)) for a, b in c["look"]], t), w.gesture(c["lids"], t)
        self.clerk.pose(f, look, lids * w.blink(t, *c.get("blink", ())), w.gesture(c.get("pupil", [[0, 1.0]]), t), at)

    def lift(self, f, t):
        """Reach, hesitate, take it into custody."""
        c = self.cue
        lift = c["lift"]
        down = glide(t, *c["reach"])
        up = 6.4 * ease(span(t, *lift)) + 0.25 * ring(t, lift[1], 2.2, 4)
        w.move(f, self.grip, DOT + Vector((0, 20 * (1 - down) + up, 0)), (0, 0, 0.05 * ring(t, lift[1], 1.6, 2.5)))
        for tine, s in self.tines:
            w.key(f, tine, "rotation_euler", (0, 0, s * radians(9 * (1 - glide(t, *c["grab"])))))
        held = t >= lift[0]
        w.move(f, self.dot, DOT + Vector((-0.02 * ring(t, lift[1], 1.6, 2.5), up if held else 0, 0)))
        w.move(f, self.tag, turn=(0, 0, 0.35 * ring(t, lift[0] + 0.1, 1.7, 1.6) + 0.25 * ring(t, lift[1], 1.9, 2.0)))
