"""Every conversation since October. modes: open, frenzy."""

from math import sin

import numpy as np
import stage
import world as w
from motion import ease, glide, pulse, ring, span

AISLE, ROWS, COLS, H, W = 30.0, 17, 18, 9.0, 13.0
FLOOR = -26.0


class Set:
    def __init__(self, scene, m, cue):
        self.cue, self.wild = cue, cue["mode"] == "frenzy"
        rng = np.random.default_rng(4)
        stage.backdrop(scene.world, (0, 0.1, -1), inner=(0.030, 0.042, 0.032), mid=(0.010, 0.018, 0.014), outer=(0.003, 0.007, 0.006))
        self.movers = []
        still = dict(front=[], plate=[], pull=[])
        for side in (-1, 1):
            for r in range(ROWS):
                for c in range(COLS):
                    y, z = FLOOR + 5 + H * r, 22 - W * c
                    parts = dict(
                        front=[((0, 0, 0), (1.2, H - 0.8, W - 0.8))], plate=[((-side * 0.75, 1.3, 0), (0.3, 2.3, 6.4))], pull=[((-side * 1.0, -1.9, 0), (1.2, 0.8, 4.2))]
                    )
                    if rng.random() < (0.34 if r > 1 else 0.12) and c > 0:
                        g = w.group("Drawer", None, (side * AISLE, y, z))
                        for key_, mat, bevel in (("front", "green", 0.25), ("plate", "paper", 0.0), ("pull", "brass", 0.0)):
                            w.boxes(key_, parts[key_], m[mat], g, bevel)
                        w.boxes("Tray", [((side * 9, -2.6, 0), (17, 0.4, W - 2)), ((side * 9, -0.8, W / 2 - 1.2), (17, 4, 0.3)), ((side * 9, -0.8, 1.2 - W / 2), (17, 4, 0.3))], m["deep"], g, 0)
                        w.boxes("Files", [((side * (2.2 + 1.5 * k), 0.4 + rng.uniform(-0.5, 0.9), 0), (0.35, 6.0, W - 3.4)) for k in range(9)], m["card" if (r + c) % 3 else "paper"], g, 0)
                        self.movers.append((g, side, y, z, c, r, rng.uniform(0, 1), rng.uniform(12, 17) if not 3 < r < 10 else rng.uniform(3, 6)))  # keep the month in sight
                    else:
                        for k, v in parts.items():
                            still[k] += [((side * AISLE + a[0], y + a[1], z + a[2]), s) for a, s in v]
        w.boxes("Fronts", still["front"], m["green"], None, 0.25)
        w.boxes("Label plates", still["plate"], m["paper"], None, 0)
        w.boxes("Pulls", still["pull"], m["brass"], None, 0)
        top = FLOOR + H * ROWS
        w.boxes("Carcass", [((s * (AISLE + 11), (FLOOR + top) / 2, 28 - W * COLS / 2), (20, top - FLOOR, W * COLS)) for s in (-1, 1)], m["dark"], None, 0)
        w.boxes("Floor", [((0, FLOOR - 1, -80), (80, 2, 260))], m["deep"], None, 0)
        w.boxes("End wall", [((0, 30, -214), (90, 130, 2))], m["green"], None, 0)
        pane, _ = w.glow("End window", (1.0, 0.55, 0.22), 0.55)
        w.boxes("End window", [((x, y, -212.6), (9, 13, 0.4)) for x in (-15, -5, 5, 15) for y in (-6, 9, 24, 39, 54)], pane, None, 0)
        w.boxes("Kerbs", [((s * 11.5, FLOOR + 3, -80), (1.6, 7, 260)) for s in (-1, 1)], m["satin"], None, 0.2)
        w.boxes("Belt", [((0, FLOOR + 4, -80), (21, 1, 260))], m["dark"], None, 0)
        self.boxes = []
        for i in range(16):  # the evidence arrives
            g = w.group("Crate", None)
            w.boxes("Crate", [((0, 3.2, 0), (11, 6.4, 8))], m["card"], g, 0.2)
            w.boxes("Crate label", [((0, 3.3, 4.03), (7.5, 3.4, 0.05))], m["paper"], g, 0)
            w.boxes("Crate papers", [((-3.6 + 1.2 * k, 7.0 + 0.5 * sin(3 * k + i), 0), (0.3, 3.2, 6.6)) for k in range(7)], m["paper"], g, 0)
            self.boxes.append((g, i * 15.0, 0.06 * sin(7 * i)))
        for s in (-1, 1):
            w.sp.tubes("Post", [[(s * 17, 62, 40), (s * 17, 62, -220)], [(s * 17, 71, 40), (s * 17, 71, -220)]], 1.5, m["brass"], None, 14)
        w.boxes("Ribs", [((0, 82, z), (2 * AISLE + 4, 5, 3)) for z in range(20, -210, -26)], m["ivory"], None, 0.4)
        self.capsules = [w.turned("Capsule", [(0, -5), (2.1, -4.5), (2.5, -3), (2.5, 3), (2.1, 4.5), (0, 5)], m["red" if i % 3 == 0 else "ivory"], None, sides=20) for i in range(14)]
        self.months = []
        for z, text in ((-38, "DECEMBER"), (-92, "NOVEMBER"), (-150, "OCTOBER")):
            g = w.group(text, None, (0, 44 if text != "OCTOBER" else 33, z))
            w.slab("Month", 45, 13, 1.4, -1, 0, m["ivory" if text == "OCTOBER" else "green"], g, bevel=0.3)
            w.rim("Month lip", 44, 12, 1.2, 0.8, -1.1, 0.6, m["brass"], g, bevel=0.25)
            w.words(text, 8.6, m["stain" if text == "OCTOBER" else "ivory"], g, (0, 0, 0.03), "narrow", extrude=0.2, width=37)
            w.sp.tubes("Chains", [[(x, 6.5, -0.4), (x, 48, -0.4)] for x in (-17, 17)], 0.35, m["satin"], g, 8)
            self.months.append(g)
        self.tubes, self.lamps = [], []
        for i, z in enumerate((6, -46, -98, -150)):
            mat, level = w.glow(f"Lamp {i}", (1.0, 0.78, 0.50), 0)
            w.boxes("Lamp", [((x, 78, z), (3.0, 1.2, 26)) for x in (-7, 7)], mat, None, 0)
            self.tubes.append(level)
            self.lamps.append(w.lamp(f"Row light {i}", (0, 76, z), (0, 0, z), (34, 26), 0, (1.0, 0.82, 0.58), shine=False))
        self.sign = w.lamp("October light", (0, 62, -112), (0, 33, -150), (30, 10), 0, (1.0, 0.9, 0.75))
        self.red = w.lamp("Alarm", (0, 50, 10), (0, 0, -90), (30, 30), 0, w.RED)
        self.paper = w.Flutter(m, 60 if self.wild else 14, (-24, FLOOR, -170), (24, 90, 10), 55 if self.wild else 12, 3, (6, 8.5))

    def pose(self, f, t):
        c = self.cue
        go = c["open"]
        for g, side, y, z, col, row, luck, reach in self.movers:
            if self.wild:
                out = (0.5 + 0.5 * sin(13 * t * (0.6 + luck) + 40 * luck)) * reach
            else:
                at = go + 0.085 * col + 0.55 * luck
                out = reach * (glide(t, at, at + 0.26) + 0.13 * ring(t, at + 0.2, 3.4, 6))
                again = go + 1.5 + 2.0 * ((luck * 7.3) % 1)
                if luck > 0.55:
                    out *= 1 - 0.8 * glide(t, again, again + 0.22) + 0.8 * glide(t, again + 0.45, again + 0.7)
            w.move(f, g, (side * (AISLE - max(0, out)), y, z))
        speed = 95 if self.wild else 34 * ease(span(t, go, go + 0.8))
        run = 95 * t if self.wild else 34 * (max(0, t - go - 0.4) if t > go + 0.8 else 0.4 * span(t, go, go + 0.8) ** 2)
        for g, s, a in self.boxes:
            w.move(f, g, (0.8 * sin(9 * a), FLOOR + 4.5 + (0.35 * abs(sin(31 * t + 20 * a)) if speed > 5 else 0), -200 + (s + run) % 240), (0, a, 0))
        for i, o in enumerate(self.capsules):
            v = 260 if i % 2 else 200
            w.move(f, o, ((-17, 17)[i % 2], (62, 71)[i % 4 // 2], 40 - (i * 41 + v * (1.6 if self.wild else 1) * t) % 260))
            w.shown(f, o, self.wild or t > go)
        for i, (level, o) in enumerate(zip(self.tubes, self.lamps)):
            at = c["lights"][i]
            on = 1.0 if self.wild else (t > at) * (0.35 if 0.05 < t - at < 0.10 else 1.0)
            if self.wild and (int(t * 30) + 3 * i) % 7 == 0:
                on = 0.3
            w.dial(f, level, 0.01 + 1.7 * on)
            w.power(f, o, 6.0 * on * (0.55 if self.wild else 1))
        w.power(f, self.sign, 0 if self.wild else 7 * (t > c["lights"][3]))
        w.power(f, self.red, 6 * pulse(t, 3.0, 2) if self.wild else 0)
        for k, g in enumerate(self.months):
            w.move(f, g, turn=(0.05 * sin(1.7 * t + k) * (4 if self.wild else 1), 0, 0.03 * sin(2.6 * t + 2 * k) * (4 if self.wild else 0.6)))
        self.paper.pose(f, t, self.wild or t > go + 0.3)

    def shake(self, t):
        return (0.7 * sin(43 * t), 0.7 * sin(57 * t + 1), 0) if self.wild else (0, 0, 0)
