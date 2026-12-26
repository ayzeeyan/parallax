"""Common Sense: one window, one bulb, one member of staff. modes: wide, slip, quit."""

from math import cos, pi, radians, sin

import numpy as np
import stage
import world as w
from mathutils import Vector
from motion import ease, glide, ring, span

TILT = radians(-60)  # the counter leans towards the viewer so its paper can be read


class Set:
    def __init__(self, scene, m, cue):
        self.cue, self.mode = cue, cue["mode"]
        stage.backdrop(scene.world, (0, 0.3, -1), inner=(0.020, 0.034, 0.028), mid=(0.008, 0.015, 0.012), outer=(0.003, 0.006, 0.005))
        wide = self.mode == "wide"
        self.wall(m, wide)
        self.booth(m)
        self.giants(m) if wide else self.desk(m)
        self.bulb = w.lamp("Bulb light", (0, 6.2, 3.4), (0, -2, 1), (2.4, 2.4), 16, (1.0, 0.62, 0.28))
        w.lamp("Key", (-26, 44, 46), (0, -4, 0), (26, 26), 1.6 if wide else 4.2, (1.0, 0.86, 0.66))
        w.lamp("Fill", (34, 6, 40), (0, 0, 0), (30, 50), 0.35 if wide else 0.9, (0.70, 0.95, 0.85))

    def wall(self, m, wide):
        holes = [w.sp.rounded(9.0, 8.2, 0.6, 10, 0, 0.3)] + ([] if wide else [w.sp.rounded(18.4, 1.5, 0.3, 10, 0, -5.2)])
        w.slab("Panel", 23.4, 24.4, 0.4, -1.6, 0, m["green"], None, (0, 1.5), 0.25, holes)
        items = [((x, y, -1.1), (23.4, 23.4, 2)) for x in (-24, 24) for y in (-22.5, 1.5, 25.5)] + [((0, y, -1.1), (23.4, 23.4, 2)) for y in (-22.8, 26)]
        w.boxes("Panels", items, m["green"], None, 0.3)
        w.boxes("Joints", [((x, 0, -2.0), (3, 90, 1)) for x in (-12, 12, 36, -36)], m["dark"], None, 0)
        w.rivets([(x + dx, y + dy) for x in (-24, 0, 24) for y in (1.5, 26) for dx in (-10.6, 10.6) for dy in (-11.0, 11.0)], m, None, 0.0, 0.34)

    def booth(self, m):
        w.rim("Window frame", 8.8, 8.0, 0.5, 0.55, -0.3, 0.5, m["satin"], None, (0, 0.3), 0.15)
        w.boxes("Booth", [((0, 0.3, -9), (12, 11, 0.4)), ((-5.6, 0.3, -5), (0.4, 11, 8)), ((5.6, 0.3, -5), (0.4, 11, 8)), ((0, 5.6, -5), (12, 0.4, 8))], m["deep"], None, 0)
        w.boxes("Shelf", [((-2.4, 2.2, -8.2), (4, 0.25, 1.4))], m["card"], None, 0.04)
        w.boxes("The one book", [((-3.6, 3.1, -8.2), (0.55, 1.6, 1.2))], m["red"], None, 0.05)
        sign = w.group("Sign", None, (0.15, 7.4, 0.25), (0, 0, radians(-2.2)))
        w.slab("Cardboard", 12.6, 2.9, 0.12, -0.08, 0.08, m["card"], sign, bevel=0.03)
        w.words("common sense", 1.7, m["ink"], sign, (0, 0, 0.10), "wide", width=11.2)
        for x, a in ((-6.0, 0.7), (6.0, -0.6)):
            w.boxes("Tape", [((0, 0, 0), (2.3, 0.85, 0.03))], m["paper"], w.group("Tape", sign, (x, 1.0, 0.12), (0, 0, a)), 0)
        self.wire = w.group("Bulb", None, (2.6, 4.3, -2.6))
        w.sp.tubes("Flex", [[(0, 0, 0), (0, -1.6, 0)]], 0.06, m["ink"], self.wire, 6)
        w.turned("Holder", [(0.3, -1.5), (0.34, -2.1), (0, -2.1)], m["brass"], self.wire, up=True, sides=20)
        lit, self.lit = w.glow("Bulb", (1.0, 0.60, 0.25), 3.0)
        w.ball("Bulb", 0.55, lit, self.wire, (0, -2.6, 0), 1.0, 28)
        self.shutter = w.group("Shutter", None, (0, 0.3, -0.75))
        w.boxes("Slats", [((0, -4 + 0.62 + 1.15 * i, 0), (9.2, 1.05, 0.22)) for i in range(7)], m["ivory"], self.shutter, 0.08)
        web = [[(-4.4 + r * sin(a), 4.25 - r * cos(a), 0.1) for a in np.linspace(0.02, pi / 2 - 0.02, 8)] for r in (0.9, 1.5, 2.1)]
        web += [[(-4.4, 4.25, 0.1), (-4.4 + 2.5 * sin(a), 4.25 - 2.5 * cos(a), 0.1)] for a in (0.15, 0.6, 1.05, 1.45)]
        w.sp.tubes("Cobweb", web, 0.016, m["paper"], None, 4)
        self.clerk = w.Inspector(m, "Common Sense", None, (-0.9, -0.5, -3.4), 0.72, plain=True)

    def giants(self, m):
        """What the neighbours were given."""
        for text, y, width, plate, floors in (("PANIC", 62, 44, "red", "FLOORS 1-40"), ("ASSUMPTIONS", 37, 48, "ivory", "FLOORS 41-63")):
            g = w.group(text, None, (0, y, 6.0))
            ink = m["ivory" if plate == "red" else "ink"]
            w.slab("Giant sign", 54, 20, 1.6, -1.4, 0, m[plate], g, bevel=0.35)
            w.rim("Giant lip", 53, 19, 1.4, 0.9, -1.5, 0.7, m["brass"], g, bevel=0.3)
            t = w.words(text, 9, ink, g, (0, 1.8, 0.02), "narrow", extrude=0.25, width=width)
            if text == "PANIC":
                t.scale, t.location.y = (1, 0.72, 1), 2.4
            w.words(floors, 2.7, ink, g, (0, -6.7, 0.02), "narrow", space=1.05)
            w.rivets([(x, dy) for x in (-24.5, 24.5) for dy in (-7.5, 7.5)], m, g, 0, 0.7)
        w.boxes("Upper wall", [((x, y, -1.1), (23.4, 23.4, 2)) for x in (-24, 0, 24) for y in (50, 74, 98)], m["green"], None, 0.3)
        w.sp.tubes("Mains", [[(x, 110, 2.6), (x, 20, 2.6), (x + 6 * s, 12, 2.6), (x + 6 * s, -40, 2.6)] for x, s in ((-21, 1), (21, -1))], 1.7, m["satin"], None, 20)
        rings = [(x, y) for x in (-15, 15) for y in (-20, -4, 8)] + [(x, y) for x in (-21, 21) for y in (24, 49, 74)]
        w.sp.tubes("Flanges", [[(x, y - 0.7, 2.6), (x, y + 0.7, 2.6)] for x, y in rings], 2.4, m["brass"], None, 20)
        w.lamp("Sign light", (0, 78, 40), (0, 50, 0), (50, 10), 8, (1.0, 0.84, 0.62))
        w.boxes("Little shelf", [((0, -4.2, 1.2), (10.6, 0.35, 3.0))], m["wood"], None, 0.1)

    def desk(self, m):
        d = w.group("Counter", None, (0, -5.6, 0.1), (TILT, 0, 0))
        w.slab("Counter top", 25, 15.5, 0.5, -0.9, 0, m["wood"], d, (0, -7.7), 0.2)
        w.rim("Counter edge", 24.6, 15.1, 0.5, 0.4, -1.0, 0.14, m["satin"], d, (0, -7.7), 0.12)
        w.boxes("Counter inside", [((0, 5.6, 1.15), (11, 9.6, 0.2))], m["deep"], d, 0)  # hides the paper behind the window
        w.boxes("Front", [((0, -26, 12.6), (25, 24, 1))], m["deep"], None, 0.2)
        self.slip = s = w.group("Slip", d, (0, -6.6, 0.08))
        w.slab("Slip", 16.6, 11.4, 0.2, -0.05, 0.05, m["paper"], s, bevel=0.02)
        w.words("REQUEST TO SPEAK" if self.mode == "slip" else "RESIGNATION", 1.05, m["green"], s, (-7.4, 4.5, 0.065), "narrow", "LEFT", space=1.05)
        w.boxes("Rule", [((0, 3.65, 0.055), (14.8, 0.09, 0.01))], m["green"], s, 0)
        if self.mode == "slip":
            w.words("maybe they're\njust busy?", 2.6, m["ink"], s, (0, 0.45, 0.065), "wide", width=14.4)
        else:
            w.words("I quit.", 4.6, m["ink"], s, (0, 0.55, 0.065), "wide", width=12.4)
        self.mark = w.denied(m, s, 10.4, radians(9))
        self.mark.location = (2.3, -3.1, 0.09)
        arm = w.group("Arm", s, (0, 5.9, 0.35))
        w.sp.tubes("Arm", [[(0, 0, 0), (0, 3, 0.2), (0, 9, 0.2)]], 0.34, m["satin"], arm, 14)
        w.ball("Knuckle", 0.55, m["brass"], arm, (0, 0.2, 0.05), 1, 24)
        w.sp.tubes("Fingers", [[(x, 0.2, 0.1), (1.7 * x, -0.7, 0.35), (1.9 * x, -1.5, -0.10)] for x in (-0.55, 0, 0.55)], 0.20, m["brass"], arm, 10)
        # Rubber stamp of the main office. It does not fit in the picture.
        self.stamp = g = w.group("Stamp", d, (0, -6.9, 0))
        w.slab("Rubber", 20, 11.6, 0.8, 0.02, 1.2, m["stain"], g, bevel=0.15)
        w.slab("Stamp plate", 21.4, 13, 1.0, 1.2, 3.4, m["satin"], g, bevel=0.3)
        w.slab("Stamp block", 20.4, 12, 1.4, 3.4, 9.0, m["green"], g, bevel=0.6)
        w.turned("Stamp shaft", [(5.2, 9), (5.2, 10), (3.2, 11), (3.2, 70)], m["brass"], g, (0, 0, 0), 64)
        w.turned("Shaft rings", [(3.2, 16), (4.4, 16.2), (4.4, 18), (3.2, 18.2)], m["ivory"], g, (0, 0, 0), 64)

    def pose(self, f, t):
        c = self.cue
        swing = 0.0
        if self.mode == "wide":
            w.move(f, self.shutter, (0, 0.3 + 8.4 * glide(t, *c["open"]), -0.75))
        else:
            w.move(f, self.shutter, (0, 8.7, -0.75))
            hit, up = c["stamp"], c["lift"]
            # out, one hesitant nudge, a hit, and the long way back
            y = 12.0 * (1 - glide(t, *c["offer"])) - 0.5 * glide(t, c["offer"][1] + 0.12, c["offer"][1] + 0.30)
            y += 14.0 * ease(span(t, *c["back"]))
            w.move(f, self.slip, (0.0, -6.3 + y, 0.08), (0, 0, radians(-2.0) + 0.02 * ring(t, hit, 9, 10)))
            if t < hit:
                z = 46 * (1 - span(t, hit - 0.15, hit) ** 2.2)
            else:
                z = 1.2 * abs(ring(t, hit, 7, 16)) if t < up else 46 * ease(span(t, up, up + 0.75)) ** 1.2
            w.move(f, self.stamp, (0, -6.9, 0.16 + z), (0, 0, radians(7)))
            w.shown(f, self.stamp, z < 45.5)
            w.shown(f, self.mark, t >= hit)
            swing = 0.55 * ring(t, hit, 1.5, 1.1)
        w.move(f, self.wire, turn=(0.3 * swing, 0, swing + 0.03 * sin(1.7 * t)))
        flick = 1.0
        for a in c.get("flicker", ()):
            flick *= 1 - 0.85 * (0 <= t - a < 0.05 or 0.09 <= t - a < 0.13)
        w.dial(f, self.lit, 3.0 * flick)
        w.power(f, self.bulb, 16 * flick)
        y = -5.5 * (1 - glide(t, *c["rise"])) - 6.0 * ease(span(t, *c.get("sink", (98, 99))))
        lids = w.gesture(c["lids"], t) * w.blink(t, *c.get("blink", ()))
        self.clerk.pose(f, w.gesture([(a, tuple(b)) for a, b in c["look"]], t), lids, w.gesture(c.get("pupil", [[0, 1.0]]), t), (0, y, 0))

    def shake(self, t):
        if self.mode == "wide":
            return 0, 0, 0
        k = ring(t, self.cue["stamp"], 11, 9)
        return Vector((0.10 * k, 0.55 * k, 0))
