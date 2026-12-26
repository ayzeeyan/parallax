"""The evidence board: yesterday's reply above, today's below, and two letters nobody has seen since."""

from math import radians, sin

import stage
import world as w
from motion import glide, ring, snap, span

PITCH, TOP, LOW = 5.55, 14.4, 3.6


class Set:
    def __init__(self, scene, m, cue):
        self.cue = cue
        stage.backdrop(scene.world, (0.1, 0.3, -1), inner=(0.03, 0.05, 0.04), mid=(0.012, 0.022, 0.018), outer=(0.004, 0.008, 0.007))
        felt = w.sh.surface("Felt", (0.030, 0.082, 0.052), 0, 0.85, grain=0.012, scale=6)
        w.slab("Board", 39.5, 66, 1.0, -1.6, 0, felt, None, (0, -3), 0.2)
        w.rim("Board frame", 38.5, 65, 0.8, 1.6, -2.0, 1.1, m["satin"], None, (0, -3), 0.35)
        w.boxes("Wall", [((0, 0, -4), (120, 130, 2))], m["green"], None, 0.3)
        self.tiles = []
        for row, (y, text, tag) in enumerate(((TOP, "okayyy", "YESTERDAY"), (LOW, "okay", "TODAY"))):
            w.boxes("Rail", [((0, y - 2.95, 0.5), (35.4, 0.7, 1.8)), ((0, y + 2.95, 0.4), (35.4, 0.35, 0.9))], m["brass"], None, 0.12)
            g = w.group(tag, None, (-10.9 if row == 0 else -13.0, y + 4.45, 0.3))
            w.slab("Label", 12.4 if row == 0 else 8.2, 2.3, 0.3, -0.1, 0.1, m["ivory"], g, bevel=0.04)
            w.words(tag, 1.85, m["ink"], g, (0, 0, 0.12), "narrow", space=1.05)
            for i, ch in enumerate(text):
                t = w.group(f"{ch}{i}", None)
                w.slab("Tile", 5.0, 5.0, 0.5, -0.35, 0.35, m["ivory"], t, bevel=0.12)
                w.words(ch, 4.6, m["ink"], t, (0, 0.5, 0.36), "wide")
                self.tiles.append((t, (i - 2.5) * PITCH, y, cue["rows"][row] + cue["pace"][row] * i, row, i))
        self.gaps, self.levels = [], []
        for i in (4, 5):
            x = (i - 2.5) * PITCH
            chalk, level = w.glow(f"Chalk {i}", (1.0, 0.10, 0.05), 0)
            g = w.group("Gap", None, (x, LOW, 0.1))
            w.boxes("Empty slot", [((0, 0, -0.05), (5.0, 5.0, 0.08))], m["dark"], g, 0)
            ghost = [(-1.62, 1.5), (-0.95, 1.5), (0.0, -0.45), (0.92, 1.5), (1.58, 1.5), (-0.35, -2.05), (-1.0, -2.05), (-0.32, -0.72)]
            order = [0, 1, 2, 3, 4, 5, 6, 7]
            w.sp.tubes("Chalk outline", [[(ghost[k][0], ghost[k][1], 0.16) for k in [*order, 0]]], 0.10, chalk, g, 8)
            dash = [(x0, y0) for x0, y0 in ((-2.3, -2.3), (2.3, -2.3), (2.3, 2.3), (-2.3, 2.3))]
            w.sp.tubes("Slot edge", [[(*dash[k], 0.05), (*dash[(k + 1) % 4], 0.05)] for k in range(4)], 0.09, chalk, g, 6)
            self.gaps.append(g), self.levels.append(level)
        self.posters = []
        for k, x in enumerate((-8.6, 8.6)):
            p = w.group("Poster", None, (x, -2.4, 0.5))
            sheet = w.group("Poster sheet", p, (0, -11.4, 0))
            w.slab("Poster", 14.6, 21.5, 0.15, -0.06, 0.06, m["paper"], sheet, bevel=0.02)
            w.words("MISSING", 4, m["stain"], sheet, (0, 8.0, 0.075), "narrow", width=12.2)
            w.slab("Portrait", 10.4, 10.6, 0.3, 0.05, 0.10, m["card" if k else "ivory"], sheet, (0, -0.2), 0.02)
            w.words("y", 11, m["ink"], sheet, (0, 0.9, 0.12), "wide", turn=radians(-5 if k else 0))
            w.words("LAST SEEN" if k == 0 else "ANSWERS TO", 1.25, m["ink"], sheet, (0, -6.9, 0.075), "narrow", space=1.05)
            w.words("YESTERDAY" if k == 0 else "\"Y\"", 2.2, m["ink"], sheet, (0, -8.9, 0.075), "narrow", space=1.03)
            w.ball("Pin", 0.55, m["red"], p, (0, -1.3, 0.35), 0.8, 24)
            self.posters.append((p, cue["posters"][k]))
        neck = [(9, -30, -6), (7, -20, -7), (4, -10, -8), (1.4, -3, -5.4), (0, 0, -3.9)]
        self.clerk = w.Inspector(m, at=cue["at"], size=1.25, neck=neck)
        self.key = w.lamp("Key", (-36, 48, 56), (0, 0, 0), (36, 36), 7.5, (1.0, 0.86, 0.66))
        w.lamp("Fill", (44, -10, 46), (0, 0, 0), (36, 60), 1.3, (0.72, 0.95, 0.85))
        self.red = w.lamp("Gap light", (12, LOW + 4, 14), (11, LOW, 0), (8, 5), 0, w.RED, shine=False)

    def pose(self, f, t):
        c = self.cue
        for o, x, y, at, row, i in self.tiles:
            k = glide(t, at, at + 0.10)
            w.move(f, o, (x, y + 0.35 * ring(t, at + 0.09, 7, 12), 0.5 + 9 * (1 - k)), (radians(-70) * (1 - k), 0, 0.02 * sin(5 * i + row)))
            w.shown(f, o, t > at - 0.04)
        for k, (g, level) in enumerate(zip(self.gaps, self.levels)):
            s = t - c["gaps"][k]
            on = (s > 0) * (1.0 if s > 0.22 else float(int(s / 0.045) % 2 == 0))
            w.dial(f, level, 2.6 * on)
            w.shown(f, g, s > -0.02)  # nothing is missing until somebody counts
        w.power(f, self.red, 7 * glide(t, c["gaps"][0], c["gaps"][0] + 0.1))
        for k, (p, at) in enumerate(self.posters):
            u = snap(t, at, 0.16, 0.0)
            w.move(f, p, turn=(radians(-95) * (1 - u) + 0.10 * ring(t, at + 0.14, 3.2, 5), 0, radians((-2.2, 1.8)[k]) + 0.05 * ring(t, at + 0.12, 2.6, 4)), scale=(1, max(0.02, u), 1))
            w.shown(f, p, t > at)
        look, lids = w.gesture([(a, tuple(b)) for a, b in c["look"]], t), w.gesture(c["lids"], t)
        self.clerk.pose(f, look, lids * w.blink(t, *c["blink"]), 1.0, (0, -14 * (1 - glide(t, *c["rise"])), 0))
