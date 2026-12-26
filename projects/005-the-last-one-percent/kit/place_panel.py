"""The notice: two words nobody wanted."""

from math import cos, pi, radians, sin

import cell as c
import numpy as np
from robot import act


class Place:
    def __init__(self, scene, m, cue):
        self.cue = cue
        c.sky(scene)
        c.boxes("Wall", [((i * 15, k * 15 - 4, -2), (14.6, 14.6, 1.2)) for i in range(-3, 4) for k in range(-3, 4)], m["wall"], None, 0.3)
        c.d.rivets([(i * 15 + s * 6.4, k * 15 - 4 + u * 6.4) for i in range(-2, 3) for k in range(-2, 3) for s in (-1, 1) for u in (-1, 1)], dict(brass=m["steel"]), None, -1.3, 0.4)
        c.pipes("Conduit", [[(-7, 34, -0.4), (-7, 6, -0.4)], [(7, 34, -0.4), (7, 6, -0.4)]], 0.8, m["satin"])
        c.pipes("Conduit low", [[(0, -7, 0), (0, -30, 0)]], 1.1, m["satin"])
        g = c.group("Panel", None, (0, 0, 0))
        c.slab("Housing", 19, 14.5, 1.8, -1.4, 0.8, m["iron"], g, bevel=0.4)
        c.rim("Lip", 16.6, 12.1, 1.1, 0.7, 0.2, 1.5, m["copper"], g, bevel=0.25)
        c.slab("Glass", 16.6, 12.1, 1.1, 0.5, 0.85, m["black"], g, bevel=0.05)
        c.d.rivets([(s * 8.7, u * 6.5) for s in (-1, 1) for u in (-1, 1)], dict(brass=m["steel"]), g, 0.8, 0.42)
        amber, self.amber = c.glow("Amber", (1.0, 0.40, 0.045), 0)
        dim, self.dim = c.glow("Dim amber", (1.0, 0.36, 0.05), 0)
        c.words("SLOW", 5.0, amber, g, (0, 3.15, 0.87), "narrow", extrude=0.02, width=11.4)
        c.words("CHARGING", 3.8, amber, g, (0, -0.95, 0.87), "narrow", extrude=0.02, width=14.4)
        c.words("FULL IN 11 HR 42 MIN", 1.2, dim, g, (0, -4.4, 0.87), "wide", extrude=0.02, width=13.6)
        # A snail, for those who do not read
        snail = c.group("Snail", None, (0, 9.6, -0.6))
        c.slab("Snail plate", 9.4, 5.2, 0.9, -0.5, 0.2, m["hat"], snail)
        spiral = [((0.18 + 0.112 * a) * cos(a) + 0.3, (0.18 + 0.112 * a) * sin(a) + 0.35, 0.26) for a in np.linspace(0, 4.4 * pi, 70)]
        c.pipes("Shell", [spiral], 0.20, m["ink"], snail, 8)
        c.pipes("Body", [[(2.6, -1.45, 0.24), (-1.2, -1.45, 0.24), (-2.3, -1.35, 0.24), (-2.75, -0.7, 0.24), (-2.8, 0.2, 0.24)]], 0.36, m["ink"], snail, 10)
        c.pipes("Horns", [[(-2.75, 0.2, 0.24), (-3.2, 1.3, 0.24)], [(-2.75, 0.2, 0.24), (-2.3, 1.35, 0.24)]], 0.13, m["ink"], snail, 8)
        for x in (-3.2, -2.3):
            c.ball("Eye", 0.24, m["ink"], snail, (x, 1.4, 0.24), 0.6, 14)
        self.key = c.lamp("Key", (-22, 26, 30), (0, 2, 0), (20, 20), 3.2, (0.70, 0.86, 1.0))
        self.edge = c.lamp("Edge", (24, 4, 10), (0, 0, 0), (8, 24), 4.0, (1.0, 0.55, 0.28))
        self.own = c.lamp("Own light", (0, 1, 6), (0, 0, 0), (12, 8), 0, (1.0, 0.45, 0.10), shine=False)

    def pose(self, f, t):
        v = act(self.cue["lit"], t)
        c.dial(f, self.amber, 0.80 * v), c.dial(f, self.dim, 0.55 * act(self.cue["small"], t)), c.power(f, self.own, 1.4 * v)
