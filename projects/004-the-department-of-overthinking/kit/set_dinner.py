"""Meanwhile. A plate, a glass, a phone nobody is worried about."""

from math import cos, pi, radians, sin

import numpy as np
import stage
import world as w
from mathutils import Vector
from motion import ease, glide, ring, span

PLATE = Vector((-1.2, 0, -7.0))


class Set:
    def __init__(self, scene, m, cue):
        self.cue = cue
        rng = np.random.default_rng(6)
        stage.backdrop(scene.world, (-0.4, 0.6, -0.6), inner=(0.42, 0.36, 0.28), mid=(0.26, 0.23, 0.19), outer=(0.15, 0.14, 0.12))
        plank = w.sh.surface("Table", (0.40, 0.215, 0.100), 0, 0.42, grain=0.004, scale=0.45, coat=0.08)
        w.boxes("Table", [((0, -1, -60 + 11.5 * i), (160, 2, 11.42)) for i in range(12)], plank, None, 0.05)
        linen = w.sh.surface("Linen", (0.115, 0.215, 0.160), 0, 0.85, grain=0.01, scale=5)
        mat = w.slab("Place mat", 46, 30, 0.8, 0.0, 0.22, linen, None, bevel=0.06)
        mat.rotation_euler, mat.location = (-pi / 2, radians(2), 0), (-5, 0, -7)
        w.turned("Plate", [(0, 0.55), (8.0, 0.6), (9.2, 0.95), (12.2, 1.9), (12.6, 1.95), (12.6, 1.7), (9.0, 0.4), (7.4, 0.22), (0, 0.22)], w.sh.surface("Stoneware", (0.74, 0.69, 0.59), 0, 0.24, coat=0.4), None, PLATE, 128, up=True)
        w.turned("Plate line", [(12.0, 1.905), (11.5, 1.77)], m["green"], None, PLATE + Vector((0, 0.03, 0)), 128, up=True)
        # rice, an egg, peas. Nothing about this is a message
        rice = w.sh.surface("Rice", (0.86, 0.82, 0.72), 0, 0.55)
        w.ball("Rice mound", 4.9, rice, None, PLATE + Vector((-4.0, 0.7, -2.4)), 0.62, 48).rotation_euler.x = -pi / 2
        verts = [PLATE + Vector((-4.0, 0.7, -2.4)) + Vector((4.9 * sin(a) * cos(b), 3.05 * cos(a), 4.9 * sin(a) * sin(b))) for a, b in zip(np.arccos(rng.uniform(0.05, 1, 640)), rng.uniform(0, 2 * pi, 640))]
        w.sp.tubes("Grains", [[p, p + Vector(rng.normal(0, 0.24, 3))] for p in verts], 0.13, rice, None, 6)
        edge = [((4.4 + 0.45 * sin(3 * a + 1) + 0.3 * sin(5 * a)) * cos(a), (3.9 + 0.4 * sin(2 * a) + 0.25 * sin(7 * a)) * sin(a)) for a in np.linspace(0, 2 * pi, 72, endpoint=False)]
        egg = w.sp.plate("Egg white", [edge], 0, 0.42, m["white"], None, 0.18, 4)
        egg.rotation_euler, egg.location = (-pi / 2, 0.5, 0), PLATE + Vector((4.4, 0.62, -3.2))
        yolk = w.sh.surface("Yolk", (0.95, 0.40, 0.025), 0, 0.14, coat=0.7)
        w.ball("Yolk", 1.85, yolk, None, PLATE + Vector((4.2, 1.05, -3.1)), 0.55, 48).rotation_euler.x = -pi / 2
        self.peas = []
        spots = []
        for _ in range(4000):
            p = (rng.uniform(-5, 7), rng.uniform(1.5, 8.2))
            if (p[0] - 1.0) ** 2 / 27 + (p[1] - 4.9) ** 2 / 9 < 1 and all((p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2 > 1.50 for q in spots) and (p[0] - 1.8) ** 2 + (p[1] - 5.4) ** 2 > 1.9:
                spots.append(p)
        for x, z in [(1.8, 5.4), *spots[:34]]:
            self.peas.append(w.ball("Pea", 0.62, m["pea"], None, PLATE + Vector((x, 1.22, z)), 1, 24))
        self.peas[1:] = sorted(self.peas[1:], key=lambda o: -o.location.x)  # the one with room to leave
        self.home = [o.location.copy() for o in self.peas]
        self.fork = fk = w.group("Fork", None)
        curve = lambda u: Vector((0, 0.02 * u * u + 0.16 * u, u))  # noqa: E731
        w.sp.tubes("Tines", [[Vector((x, 0, 0)) + curve(u) for u in np.linspace(0, 3.6, 8)] + [Vector((0.75 * x, 0, 0)) + curve(4.6)] for x in (-0.84, -0.28, 0.28, 0.84)], 0.15, m["steel"], fk, 10)
        w.sp.tubes("Neck", [[curve(u) for u in (4.4, 5.0, 5.8)]], 0.62, m["steel"], fk, 16)
        w.sp.tubes("Handle", [[curve(5.6), curve(8), Vector((0, 4.2, 14)), Vector((0, 11, 30)), Vector((0, 17, 46))]], 0.36, m["steel"], fk, 16)
        fk.rotation_mode = "YXZ"
        self.phone(m)
        g = Vector((11.6, 0, -23.0))
        w.turned("Glass", [(0, 0.3), (2.9, 0.35), (3.3, 9.6), (3.45, 9.7), (3.55, 9.6), (3.2, 0.2), (2.9, 0), (0, 0)], m["glass"], None, g, 72, up=True)
        water = w.sh.glass("Water", 1.33, tint=(0.97, 0.99, 0.98))
        w.turned("Water", [(0, 0.42), (2.82, 0.46), (3.10, 6.2), (0, 6.2)], water, None, g, 64, up=True)
        w.lamp("Window", (-46, 58, -30), (0, 0, 0), (60, 44), 7.6, (1.0, 0.92, 0.80))
        w.lamp("Room", (40, 60, 40), (0, 0, 0), (60, 60), 2.0, (0.98, 0.93, 0.86))

    def phone(self, m):
        """Theirs. Face up, unhurried."""
        p = w.group("Phone", None, (6.4, 0.0, 14.6), (-pi / 2, radians(-9), 0))
        w.slab("Phone body", 10.6, 21.4, 1.7, 0, 0.8, m["ink"], p, bevel=0.2)
        w.slab("Phone screen", 9.9, 20.7, 1.4, 0.76, 0.84, m["black"], p, bevel=0.03)
        page, _ = w.glow("Chat", (0.93, 0.93, 0.88), 0.66)
        w.slab("Chat", 9.3, 20.1, 1.2, 0.84, 0.86, page, p, bevel=0.005)
        said, _ = w.glow("Said", (0.62, 0.66, 0.62), 0.42)
        mine, _ = w.glow("Mine", (0.05, 0.30, 0.17), 0.50)
        light, _ = w.glow("Mine text", (1.0, 0.98, 0.92), 0.8)
        w.slab("Bubble", 7.6, 3.5, 1.0, 0.865, 0.875, said, p, (-0.55, 4.2), 0.002)
        w.words("see you\ntomorrow?", 1.3, m["ink"], p, (-0.55, 4.2, 0.885), "wide", width=5.9)
        w.slab("Bubble", 6.6, 2.9, 1.2, 0.865, 0.875, mine, p, (1.05, -0.2), 0.002)
        w.words("okay.", 1.9, light, p, (1.05, -0.1, 0.885), "wide", width=4.8)

    def pose(self, f, t):
        c = self.cue
        down, up = c["down"], c["up"]
        tip = self.home[0] + Vector((0, 0.10, 0))
        k = ease(span(t, *down))
        lift = ease(span(t, *up))
        at = tip + Vector((-7, 13, 20)) * (1 - k) + Vector((-9, 17, 26)) * lift + Vector((0, 0.35 * sin(pi * span(t, down[1], up[0])) ** 2, 0))
        w.move(f, self.fork, at, (radians(-14 - 16 * lift), radians(-24), 0))
        w.move(f, self.peas[0], at - Vector((0, 0.10, 0)) if t >= down[1] else self.home[0])
        # one pea reconsiders its position
        a, b = c["roll"]
        s = span(t, a, b)
        s = 1 - (1 - s) ** 2.4
        path = Vector((3.4, 0, 0.6)) * s
        o = self.home[1]
        w.move(f, self.peas[1], o + path, (path.z / 0.62, 0, -path.x / 0.62))
