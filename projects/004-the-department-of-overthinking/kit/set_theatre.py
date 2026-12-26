"""The scenario theatre: three futures on a turning prism, the way old stages changed scenes. All of them are cardboard."""

from math import cos, pi, radians, sin

import numpy as np
import stage
import world as w
from mathutils import Vector
from motion import ease, glide, ring, span

D, AXIS = 8.2, -17.0  # the painted flats stand this far from the axis


def bolt(s=1.0):
    return [(x * s, y * s) for x, y in ((0.3, 2.2), (1.5, 2.2), (0.7, 0.5), (1.7, 0.5), (-0.7, -2.4), (-0.1, -0.4), (-1.1, -0.4))]


def heart(half, s):
    """One side of a paper heart, torn down the middle."""
    out = []
    for t in np.linspace(0, pi, 30):
        x, y = 16 * sin(t) ** 3, 13 * cos(t) - 5 * cos(2 * t) - 2 * cos(3 * t) - cos(4 * t)
        out.append((half * x * s, y * s))
    top, low = out[0][1], out[-1][1]
    tear = [(half * d * s + 0.9 * s, low + (top - low) * k) for k, d in ((0.2, 1.6), (0.4, -2.2), (0.6, 1.6), (0.8, -1.8))]
    out = out + [(x if half > 0 else x, y) for x, y in tear]
    return out if half < 0 else out[::-1]


class Set:
    def __init__(self, scene, m, cue):
        self.cue = cue
        stage.backdrop(scene.world, (0, 0.2, -1), inner=(0.024, 0.040, 0.034), mid=(0.010, 0.018, 0.015), outer=(0.003, 0.007, 0.006))
        self.house(m)
        self.turn = t = w.group("Prism", None, (0, 0, AXIS))
        w.turned("Turntable", [(0, -11.6), (18.6, -11.6), (18.6, -10.4), (18.2, -10), (0, -10)], m["wood"], t, up=True, sides=120)
        w.turned("Turntable band", [(18.6, -11.4), (18.85, -11.2), (18.85, -10.8), (18.6, -10.6)], m["brass"], t, up=True, sides=120)
        self.peg = w.sh.surface("Peg ivory", (0.80, 0.68, 0.48), 0, 0.35)
        self.other = w.sh.surface("Peg green", (0.055, 0.21, 0.125), 0, 0.32, coat=0.2)
        self.sides = [w.group(f"Scene {k}", t, turn=(0, radians(120 * k), 0)) for k in range(3)]
        flats = [w.sh.surface("Rose paper", (0.34, 0.075, 0.050), 0, 0.7), w.sh.surface("Grey paper", (0.115, 0.145, 0.135), 0, 0.7), m["night"]]
        for g, mat in zip(self.sides, flats):
            w.slab("Flat", 2 * 3**0.5 * D - 0.6, 27, 0.2, D - 0.5, D, mat, g, (0, 3.5), 0.05)
        self.argument(m, self.sides[0])
        self.breakup(m, self.sides[1])
        self.elsewhere(m, self.sides[2])
        self.key = w.lamp("Stage key", (-22, 32, 26), (0, -2, -5), (20, 20), 8, (1.0, 0.82, 0.60))
        self.fill = w.lamp("Stage fill", (26, 12, 30), (0, 0, -5), (24, 30), 1.6, (0.8, 0.92, 0.88))
        self.house_light = w.lamp("House", (-30, 50, 60), (0, 0, 0), (40, 30), 3.4, (1.0, 0.86, 0.66))
        w.lamp("Caption light", (0, -4, 26), (0, -16.6, 0), (20, 5), 3.0, (1.0, 0.86, 0.66), shine=False)
        self.moon = w.lamp("Moonlight", (16, 26, 12), (-1, -4, -4), (12, 12), 0, (0.52, 0.72, 1.0))
        self.anger = w.lamp("Anger", (0, 20, 6), (0, -6, -5), (12, 12), 0, w.RED, shine=False)

    def house(self, m):
        n = 24
        arch = [(13.4 * cos(a), 7.5 + 7.0 * sin(a)) for a in np.linspace(0, pi, n)] + [(-13.4, -10), (13.4, -10)]
        w.sp.plate("Proscenium", [w.sp.rounded(46, 82, 1, 10), arch], -1.6, 0, m["green"], None, 0.3, 3)
        lip = [(14.5 * cos(a), 7.5 + 8.1 * sin(a)) for a in np.linspace(0, pi, n)] + [(-14.5, -11), (14.5, -11)]
        w.sp.plate("Arch lip", [lip, arch], -0.6, 0.9, m["brass"], None, 0.25, 3)
        self.drapes = []
        cloth = w.sh.surface("Curtain", (0.36, 0.012, 0.018), 0, 0.72)
        for s in (-1, 1):
            g = w.group("Drape", None, (s * 14.2, 0, -2.6))
            w.sp.tubes("Folds", [[(-s * 1.45 * k, 16, 0.4 * (k % 2)), (-s * 1.45 * k, 0, 0.4 * (k % 2)), (-s * (1.45 * k - 0.10 * k), -10.5, 0.4 * (k % 2))] for k in range(10)], 1.0, cloth, g, 14)
            self.drapes.append((g, s))
        w.sp.tubes("Pelmet", [[(x, 16.5, -2.0), (x, 11.4 + 0.035 * x * x, -2.0)] for x in np.arange(-13, 13.1, 1.3)], 0.92, cloth, None, 14)
        g = w.group("Marquee", None, (0, 20.2, 1.0))
        w.slab("Marquee", 31, 6.8, 1.2, -1, 0, m["ivory"], g, bevel=0.25)
        w.rim("Marquee lip", 30, 5.8, 1.0, 0.8, -1.1, 0.6, m["brass"], g, bevel=0.2)
        w.words("WORST CASE THEATRE", 3, m["stain"], g, (0, 0, 0.03), "narrow", extrude=0.12, width=25.6)
        bulbs, self.bulbs = w.glow("Marquee bulbs", (1.0, 0.62, 0.28), 1.6)
        for x in np.linspace(-15.2, 15.2, 13):
            for y in (-3.35, 3.35):
                w.ball("Bulb", 0.34, bulbs, g, (x, y, 0.85), 1, 12)
        foot, _ = w.glow("Footlights", (1.0, 0.66, 0.34), 0.9)
        for x in range(-12, 13, 4):
            w.ball("Footlight", 0.75, foot, None, (x, -10.6, 1.1), 1, 20)
        # the caption is a prism too
        w.rim("Caption frame", 26, 6.2, 0.6, 1.0, -1.0, 1.6, m["satin"], None, (0, -16.6), 0.25)
        w.boxes("Caption back", [((0, -16.6, -0.6), (26, 6.4, 0.4))], m["dark"], None, 0)
        self.caption = c = w.group("Caption", None, (0, -16.6, -0.9))
        for k, text in enumerate(("SCENARIO 1", "SCENARIO 2", "SCENARIO 9,417")):
            side = w.group(text, c, turn=(radians(120 * k), 0, 0))
            w.slab("Caption", 25.4, 5.9, 0.2, 1.45, 1.70, m["paper"], side, bevel=0.03)
            w.words(text, 3.4, m["ink"], side, (0, 0, 1.72), "narrow", width=17 if k < 2 else 22)
        self.gears = []
        for x, y, r, teeth in ((-9, -29, 7.6, 24), (6.0, -30.2, 7.0, 22), (18, -25.5, 5.4, 17)):
            o = w.sp.plate("Gear", [[((r + (0.45 if i % 4 < 2 else -0.45)) * cos(2 * pi * i / (4 * teeth)), (r + (0.45 if i % 4 < 2 else -0.45)) * sin(2 * pi * i / (4 * teeth))) for i in range(4 * teeth)], w.sp.circle(r * 0.72, 48), ], 0.4, 1.4, m["satin"], None, 0.06, 1)
            hub = w.boxes("Spokes", [((0, 0, 0.9), (1.35 * r, 0.9, 0.7)), ((0, 0, 0.9), (0.9, 1.35 * r, 0.7))], m["satin"], o, 0.1)
            w.turned("Hub", [(0, 1.9), (1.2, 1.8), (1.5, 1.2), (1.5, 0.4)], m["brass"], o, sides=32)
            hub.parent = o
            o.location = (x, y, 0)
            self.gears.append((o, 20 / r * (1 if x != 6.0 else -1)))

    def person(self, mat, parent, at, h=5.6):
        """A turned wooden peg. That is all it takes."""
        g = w.group("Peg", parent, at)
        w.turned("Body", [(0, 0), (1.55, 0), (1.62, 0.25), (1.30, h * 0.55), (0.85, h * 0.92), (0.6, h), (0, h)], mat, g, up=True, sides=40)
        w.ball("Head", 1.32, mat, g, (0, h + 1.05, 0), 1, 36)
        return g

    def argument(self, m, g):
        w.boxes("Skirting", [((0, -9.2, D + 0.1), (27, 1.5, 0.3))], m["ivory"], g, 0.05)
        w.boxes("Table", [((0, -5.6, 14), (6.4, 0.5, 4.4)), ((0, -8, 14), (0.8, 4.4, 0.8)), ((0, -9.8, 14), (3.6, 0.4, 2.6))], m["wood"], g, 0.08)
        w.turned("Vase", [(0, 0), (0.7, 0), (0.95, 0.9), (0.45, 1.8), (0.6, 2.2)], m["white"], g, (0, -5.3, 14), 32, up=True)
        frame = w.group("Picture", g, (0, 6, D + 0.1), (0, 0, radians(-9)))
        w.rim("Picture frame", 5, 4, 0.2, 0.5, 0, 0.5, m["satin"], frame, bevel=0.1)
        w.slab("Picture", 5, 4, 0.2, 0, 0.1, m["paper"], frame, bevel=0.02)
        self.fight = [(self.person(self.peg, g, (-6.6, -10, 14)), -1), (self.person(self.other, g, (6.6, -10, 14)), 1)]
        self.bolts = []
        for k, (x, y, s) in enumerate(((-4.2, 1.6, 1.0), (4.4, 2.2, 1.1), (-1.0, 4.4, 0.8), (1.6, 0.3, 0.75))):
            b = w.group("Bolt", g, (x, y, 14.5 + 0.3 * k))
            w.sp.plate("Bolt", [bolt(s)[::-1]], -0.16, 0.16, m["red"], b, 0.05, 2)
            self.bolts.append(b)

    def breakup(self, m, g):
        w.boxes("Skirting", [((0, -9.2, D + 0.1), (27, 1.5, 0.3))], m["ivory"], g, 0.05)
        w.boxes("Door", [((8.2, -2.2, D + 0.2), (6.6, 15.5, 0.4))], m["dark"], g, 0)
        w.boxes("Door frame", [((8.2 + s * 3.7, -2.0, D + 0.4), (0.9, 16.2, 0.9)) for s in (-1, 1)] + [((8.2, 6.0, D + 0.4), (8.3, 0.9, 0.9))], m["ivory"], g, 0.1)
        self.stays, self.goes = self.person(self.peg, g, (-6.5, -10, 14)), self.person(self.other, g, (1, -10, 13.5))
        w.boxes("Suitcase", [((2.6, 1.7, 0.6), (3.0, 2.4, 1.2))], m["card"], self.goes, 0.18)
        w.boxes("Straps", [((2.6 + x, 1.7, 0.6), (0.3, 2.46, 1.26)) for x in (-0.8, 0.8)] + [((2.6, 3.15, 0.6), (1.1, 0.25, 0.25))], m["ink"], self.goes, 0.03)
        self.halves = []
        for s in (-1, 1):
            h = w.group("Half heart", g, (-2.6, 4.6, 12.5))
            w.sp.plate("Half heart", [heart(s, 0.27)], -0.2, 0.2, m["red"], h, 0.06, 2)
            self.halves.append((h, s))

    def elsewhere(self, m, g):
        """Nobody asked for this one to be beautiful."""
        moon, _ = w.glow("Moon", (0.95, 0.92, 0.75), 0.9)
        w.turned("Moon", [(0, 0), (2.5, 0)], moon, g, (-6.2, 9.0, D + 0.25), 48)
        stars, _ = w.glow("Stars", (0.9, 0.92, 1.0), 0.8)
        rng = np.random.default_rng(8)
        for x, y in zip(rng.uniform(-13, 13, 26), rng.uniform(1, 14, 26)):
            if (x + 6.2) ** 2 + (y - 9) ** 2 > 12:
                w.turned("Star", [(0, 0), (rng.uniform(0.07, 0.17), 0)], stars, g, (x, y, D + 0.2), 8)
        hills = w.sh.surface("Hills", (0.030, 0.095, 0.055), 0, 0.8)
        for x, y, r, z in ((-9, -13.5, 9, 9.5), (8, -15.5, 11, 10.5)):
            w.ball("Hill", r, hills, g, (x, y, z), 1, 64).scale = (1, 1, 0.32)
        wedge = [(18.1 * sin(a), -18.1 * cos(a)) for a in np.linspace(radians(-59), radians(59), 40)]
        w.sp.plate("Meadow", [[*wedge, (13, -D), (-13, -D)][::-1]], 0, 0.5, hills, w.group("Ground", g, (0, -9.9, 0), (-pi / 2, 0, 0)), 0.1, 2)
        hut = w.group("Hut", g, (7.0, -4.9, 11.5), (0, radians(-18), 0))
        w.boxes("Hut", [((0, 1.6, 0), (4.6, 3.6, 3.6))], m["card"], hut, 0.08)
        w.boxes("Roof", [((0, 0, 0), (3.5, 0.4, 4.6))], m["red"], w.group("Roof", hut, (-1.45, 4.2, 0), (0, 0, radians(40))), 0.05)
        w.boxes("Roof", [((0, 0, 0), (3.5, 0.4, 4.6))], m["red"], w.group("Roof", hut, (1.45, 4.2, 0), (0, 0, radians(-40))), 0.05)
        pane, _ = w.glow("Hut window", (1.0, 0.55, 0.18), 1.8)
        w.boxes("Hut window", [((-0.4, 1.8, 1.85), (1.5, 1.5, 0.1))], pane, hut, 0)
        bench = w.group("Bench", g, (-3.4, -9.5, 15.5))
        w.boxes("Bench", [((0, 2.0, 0), (9.6, 0.5, 2.0)), ((-3.9, 0.9, 0), (0.6, 2, 1.6)), ((3.9, 0.9, 0), (0.6, 2, 1.6)), ((0, 4.0, -1.0), (9.6, 0.9, 0.35)), ((-3.9, 3, -1.0), (0.4, 3, 0.35)), ((3.9, 3, -1.0), (0.4, 3, 0.35))], m["wood"], bench, 0.08)
        self.alone = self.person(self.peg, bench, (-2.6, 2.25, 0.1), 4.3)
        goat = w.group("Goat", g, (5.2, -9.4, 14.6), (0, radians(-16), 0))
        goat.scale = (1.3,) * 3
        fur = m["white"]
        w.ball("Goat body", 1.5, fur, w.group("Barrel", goat, (0, 2.5, 0)), (0, 0, 0), 1, 32).scale = (1.45, 0.95, 0.9)
        w.sp.tubes("Goat legs", [[(x, 2, z), (x, 0, z)] for x in (-1.3, 1.3) for z in (-0.6, 0.6)], 0.24, fur, goat, 10)
        w.sp.tubes("Goat neck", [[(-1.3, 2.7, 0), (-2.1, 3.9, 0)]], 0.55, fur, goat, 14)
        w.sp.tubes("Goat tail", [[(2.0, 3.0, 0), (2.6, 3.6, 0)]], 0.22, fur, goat, 8)
        self.goat = head = w.group("Goat head", goat, (-2.0, 3.8, 0))
        w.ball("Goat face", 0.85, fur, head, (-0.5, 0.35, 0), 1, 24).scale = (1.25, 0.85, 0.75)
        w.sp.tubes("Horns", [[(0, 0.9, z), (0.35, 1.7, 1.2 * z), (0.95, 2.1, 1.5 * z)] for z in (-0.35, 0.35)], 0.16, m["ink"], head, 8)
        w.sp.tubes("Beard", [[(-1.0, -0.2, 0), (-1.1, -1.1, 0)]], 0.17, fur, head, 8)
        w.ball("Goat eye", 0.13, m["ink"], head, (-0.75, 0.55, 0.58), 1, 12)

    def pose(self, f, t):
        c = self.cue
        a, b = c["turns"]
        go = lambda at: ease(span(t, at, at + 0.52)) + 0.035 * ring(t, at + 0.48, 3.2, 7)  # noqa: E731
        k = go(a) + go(b)
        w.move(f, self.turn, turn=(0, radians(-120 * k), 0))
        flip = lambda at: ease(span(t, at + 0.05, at + 0.35)) + 0.06 * ring(t, at + 0.33, 5, 9)  # noqa: E731
        w.move(f, self.caption, turn=(radians(-120 * (flip(a) + flip(b))), 0, 0))
        for o, v in self.gears:
            w.move(f, o, turn=(0, 0, v * 0.9 * k + 0.05 * v * t))
        part = glide(t, *c["curtain"])
        for g, s in self.drapes:
            w.move(f, g, (s * (14.2 + 1.2 * part), 0, -2.6), scale=(1 - 0.72 * part, 1, 1))
        row = span(t, c["fight"], c["fight"] + 0.1) * (1 - span(t, a + 0.3, a + 0.5))
        for g, s in self.fight:
            w.move(f, g, (s * (6.6 - 0.9 * row * abs(sin(11 * t + s))), -10 + 0.7 * row * abs(sin(13 * t + 2 * s)), 14), (0, 0, s * 0.20 * row * sin(12 * t + 1.5 * s) + 0.05 * s))
        for i, o in enumerate(self.bolts):
            at = c["fight"] + 0.13 * i
            size = glide(t, at, at + 0.09) * (1 + 0.16 * sin(19 * t + 2 * i))
            w.move(f, o, turn=(0, 0, 0.25 * sin(15 * t + 3 * i)), scale=max(0.001, size))
        tear = c["tear"]
        s = ease(span(t, tear, tear + 0.35))
        for o, side in self.halves:
            w.move(f, o, (-2.6 + side * 1.3 * s, 4.6 - 0.9 * s, 12.5), (0, 0, -side * (0.30 * s + 0.05 * ring(t, tear + 0.3, 2.5, 4))))
        leave = glide(t, *c["leave"])
        step = abs(sin(16 * t)) * (0 < leave < 1)
        w.move(f, self.goes, (1 + 7.2 * leave, -10 + 0.35 * step, 13.5 - 3.6 * leave), (0, 0, 0.06 * sin(16 * t) * (0 < leave < 1)))
        w.move(f, self.stays, turn=(0, 0, -0.10 * s - 0.05 * leave))
        w.move(f, self.alone, turn=(0.06 * glide(t, *c["sigh"]) + 0.012 * sin(2.2 * t), 0, 0.10 * glide(t, *c["sigh"])))
        w.move(f, self.goat, turn=(0, 0.35 * glide(t, c["sigh"][0] + 0.3, c["sigh"][0] + 0.6), 0.07 * sin(10 * t) + 0.05))
        late = glide(t, b + 0.15, b + 0.6)
        w.power(f, self.key, 8 * (1 - 0.90 * late))
        w.power(f, self.fill, 1.6 * (1 - 0.70 * late))
        w.power(f, self.house_light, 3.4 * (1 - 0.85 * late))
        w.dial(f, self.bulbs, 1.6 * (1 - 0.85 * late))
        w.power(f, self.moon, 7.0 * late)
        w.power(f, self.anger, 6 * row * (0.6 + 0.4 * sin(17 * t)))
