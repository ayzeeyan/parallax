"""The screen from inside: a ceiling of apps, and the owner's thumb arriving on one of them."""

from math import cos, pi, radians, sin

import cell as c
import numpy as np
from mathutils import Vector
from robot import Robot, act

UP = 50.0


class Place:
    def __init__(self, scene, m, cue):
        self.cue = cue
        c.sky(scene, (0.020, 0.040, 0.070), (0.006, 0.012, 0.024), (0.003, 0.005, 0.011), (0, 0.5, -1))
        c.plate_floor(m, 81, 45, 0, -4)
        rng = np.random.default_rng(31)
        lots = [(x + rng.uniform(-1, 1), -6, -62 + rng.uniform(-8, 4), rng.uniform(7, 11), rng.uniform(20, 42), 7) for x in range(-66, 67, 11)]
        self.far = c.skyline(m, rng, lots, 2, "f", 1.0, 0.4, (1.0, 0.55, 0.24))
        c.pipes("Rail", [[(-40, 7, -24), (40, 7, -24)], [(-40, 3.8, -24), (40, 3.8, -24)]] + [[(x, 0, -24), (x, 7, -24)] for x in range(-36, 37, 12)], 0.32, m["satin"])
        roof = c.group("Screen", None, (0, UP, 0), (radians(90), pi, 0))  # local z points down at us, local y away from us, x mirrored
        c.slab("Glass", 78, 130, 9, -3.0, -2.2, m["black"], roof, (0, 34), 0.2)
        c.rim("Bezel", 78, 130, 9, 3, -4, 1.0, m["steel"], roof, (0, 34), 0.5)
        tones = [(0.10, 0.42, 1.0), (1.0, 0.42, 0.05), (0.05, 0.68, 0.30), (0.9, 0.12, 0.30), (0.10, 0.62, 0.75), (0.55, 0.30, 0.95), (0.95, 0.72, 0.08)]
        white, _ = c.glow("Symbols", (1, 1, 1), 0.30)
        self.tiles = []
        mats = []
        for i, tone in enumerate(tones):
            mat, level = c.glow(f"Tile tone {i}", tone, 0.22)
            mats.append(mat), self.tiles.append(level)
        n = 0
        for row in range(5):
            for col in range(4):
                x, y = -27 + 18 * col, 4 + 19 * row
                if (row, col) == (1, 1):
                    self.spot = (x, y)
                    continue
                g = c.group("Tile", roof, (x, y, -1.2), (0, 0, pi))
                c.slab("Tile", 12.5, 12.5, 3.4, -0.9, 0, mats[n % 7], g, bevel=0.2)
                if n % 4 == 0:
                    c.slab("Dot", 6, 6, 2.99, 0, 0.3, white, g, bevel=0.05)
                elif n % 4 == 1:
                    c.boxes("Bars", [((0, k * 2.2 - 2.2, 0.15), (6.4, 1.0, 0.3)) for k in range(3)], white, g, 0)
                elif n % 4 == 2:
                    c.sp.plate("Arrow", [[(-2.4, -3), (3.4, 0), (-2.4, 3)]], 0, 0.3, white, g, 0.05, 1)
                else:
                    c.rim("Ring", 5.2, 5.2, 2.59, 1.0, 0, 0.3, white, g, bevel=0.05)
                n += 1
        x, y = self.spot
        self.game = c.group("Game", roof, (x, y, -1.0))
        hot, self.hot = c.glow("Game tile", (1.0, 0.09, 0.16), 0.3)
        gold, self.gold = c.glow("Game symbol", (1.0, 0.80, 0.28), 0.4)
        c.slab("Game tile", 13.5, 13.5, 3.7, -0.9, 0, hot, self.game, bevel=0.2)
        c.dragon(m, self.game, 4.4, gold, m["ink"], 0.4, (0, -0.4, 0)).rotation_euler.z = pi
        # The thumb is outside, so we see only where it touches: ridges, flattened on glass
        self.thumb = c.group("Thumb", roof, (x + 0.6, y - 1.0, -2.15), (0, 0, radians(-14)))
        prof = [(0, 0.55)] + [(r, 0.55 * (1 - (r / 17) ** 6) + (0.16 if k % 2 else -0.05) * (r < 16.4)) for k, r in enumerate(np.linspace(0.5, 17, 56))]
        pad = c.turned("Fingerprint", prof, m["skin"], self.thumb, sides=96)
        from mathutils import Matrix
        pad.data.transform(Matrix.Diagonal((0.86, 1.14, 1, 1)))
        self.gus = Robot(m, "gus", says=(), seed=8)
        self.pip = Robot(m, "pip", seed=12)
        self.key = c.lamp("Key", (-24, 26, 14), (0, 11, -8), (18, 18), 4.0, (0.75, 0.86, 1.0))
        self.top = c.lamp("Screen light", (0, 46, -24), (0, 8, -8), (50, 40), 4.0, (0.55, 0.74, 1.0), shine=False)
        self.warm = c.lamp("Warm", (24, 16, 4), (0, 11, -8), (12, 22), 3.0, (1.0, 0.55, 0.30))
        self.under = c.lamp("Under the thumb", (-x, 14, -y + 14), (-x, UP, -y), (24, 24), 5.0, (1.0, 0.86, 0.76), shine=False)
        self.blaze = c.lamp("Blaze", (-x, 45, -y + 2), (0, 8, -8), (14, 14), 0, (1.0, 0.16, 0.20))

    def pose(self, f, t):
        q = self.cue
        press, hot = act(q["press"], t), act(q["hot"], t)
        c.key(f, self.thumb, "scale", (max(0.001, press), max(0.001, press), max(0.02, min(1, press))))
        throb = 1 + 0.10 * hot * (0.5 + 0.5 * sin(2 * pi * 4 * t))
        c.key(f, self.game, "scale", (throb, throb, 1))
        c.dial(f, self.hot, 0.32 + 1.5 * hot), c.dial(f, self.gold, 0.45 + 2.2 * hot)
        for level in self.tiles:
            c.dial(f, level, 0.24 * (1 - 0.75 * hot))
        for level in self.far:
            c.dial(f, level, 0.30)
        c.power(f, self.blaze, 15 * hot * (0.75 + 0.25 * sin(2 * pi * 8 * t)))
        c.power(f, self.top, 4 * (1 - 0.5 * hot)), c.power(f, self.under, 5.0)
        for r, k in ((self.gus, "gus"), (self.pip, "pip")):
            w = q[k]
            at = Vector(w["at"])
            r.pose(f, t, at, w["yaw"], act(w["crouch"], t), look=act(w["look"], t), share=1.0, lean=act(w["lean"], t), shrug=act(w["shrug"], t), wide=1.1, brow=0.8,
                   hands=[at + act(h, t) if h else None for h in w["hands"]], grip=(0.2, 0.2), hat=(0, 0, act(w["hat"], t)))
