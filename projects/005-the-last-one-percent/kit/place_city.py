"""The phone from above: a city in a tray. Its districts lose or regain power in order."""

from math import pi, radians, sin

import cell as c
import numpy as np
from mathutils import Vector
from robot import act

W, L = 72.0, 150.0


class Place:
    def __init__(self, scene, m, cue):
        self.cue = cue
        c.sky(scene, (0.018, 0.034, 0.060), (0.007, 0.012, 0.024), (0.003, 0.005, 0.011), (0, -1, 0))
        flat = c.group("Phone", None, (0, 0, 0), (radians(-90), 0, 0))
        c.slab("Board", W, L, 11, -1, 0, m["board"], flat, bevel=0.2)
        c.rim("Frame", W, L, 11, 2.6, -4, 9, m["steel"], flat, bevel=0.9)
        c.boxes("Buttons", [((W / 2 + 3.1, 34, 3), (1.4, 17, 4.5)), ((-W / 2 - 3.1, 42, 3), (1.4, 10, 4.5)), ((-W / 2 - 3.1, 27, 3), (1.4, 10, 4.5))], m["steel"], flat, 0.6)
        rng = np.random.default_rng(21)
        # Battery: the power station, and the only thing everybody watches
        c.slab("Cell", 50, 60, 3, 0, 5.5, m["navy"], flat, (0, -36), 0.5)
        c.rim("Cell lip", 49, 59, 3, 0.7, 0, 6.2, m["satin"], flat, (0, -36), 0.3)
        c.boxes("Straps", [((0, -36 + s * 21, 5.7), (50, 1.4, 0.7)) for s in (-1, 1)], m["copper"], flat, 0.2)
        self.level, sign = c.battery(m, flat, 34, 18.5, "1%", 19.5, name="Station")
        sign.location = (-1.5, -36, 8.0)
        # Cameras: three round towers in the corner, as on the other side of every phone
        for x, y, r in ((-23, 61, 7.2), (-23, 43, 7.2), (-7.5, 52, 7.2)):
            g = c.group("Camera", flat, (x, y, 0))
            c.turned("Barrel", [(r, 0), (r, 9), (r * 0.94, 10), (r * 0.80, 10), (r * 0.76, 8.6), (r * 0.5, 8.0), (0, 8.4)], m["iron"], g)
            c.turned("Ring", [(r * 0.90, 9.6), (r * 0.90, 10.6), (r * 1.02, 10.6), (r * 1.02, 9.6)], m["copper"], g)
            c.ball("Glass", r * 0.70, m["black"], g, (0, 0, 7.6), 0.35)
        lots = [[] for _ in range(8)]
        def fill(x0, x1, z0, z1, step, tall):
            z = z0
            while z < z1:
                x = x0
                deep = step * rng.uniform(0.8, 1.2)
                while x < x1 - 2:
                    w = min(step * rng.uniform(0.7, 1.7), x1 - x)
                    cx, cz = x + w / 2, z + deep / 2
                    camera = -31 < cx < 2 and -70 < cz < -34
                    if not camera and rng.random() < 0.93:
                        k = min(7, int((cz + L / 2) / L * 8.3))
                        lots[k].append((cx, 0, cz, w - 1.2, tall * rng.uniform(0.45, 1.5), deep - 1.3))
                    x += w
                z += deep
        fill(-32, 33, -71, 3, 6.6, 6.5)
        fill(-34, -26.5, 6, 66, 6.5, 4.0), fill(26.5, 34, 6, 66, 6.5, 4.0)
        self.windows = [c.skyline(m, rng, lot, 1, "ft", 0.62, 0.62, (1.0, 0.60, 0.26))[0] for lot in lots]
        # Streets are traces
        self.streets = []
        for k in range(8):
            mat, level = c.glow(f"Street {k}", (1.0, 0.44, 0.14), 0.7)
            z = -L / 2 + (k + 0.5) * L / 8.3
            items = [((x, 0.1, z), (0.35, 0.2, L / 8.3)) for x in ((-19.5, -6.2, 5.0, 18.5) if z < 0 else (-26.0, 26.0))]
            if z < 0:
                items += [((0, 0.1, z - 4), (64, 0.2, 0.35))]
            c.boxes("Traces", items, mat, None, 0)
            self.streets.append(level)
        mat, self.traffic = c.glow("Traffic", (1.0, 0.85, 0.6), 2.0)
        self.cars = [(c.capsule("Car", (0, 0.5, -0.5), (0, 0.5, 0.5), 0.28, mat, None, 10), (-19.5, -6.2, 5.0, 18.5)[i % 4], rng.uniform(0, 70), rng.uniform(16, 34) * (-1) ** i) for i in range(14)]
        self.moon = c.lamp("Moon", (-40, 90, -70), (0, 0, 0), (60, 60), 2.2, (0.42, 0.64, 1.0))
        self.edge = c.lamp("Edge", (70, 40, 30), (0, 0, -10), (30, 80), 1.7, (0.45, 0.66, 1.0))
        self.red = c.lamp("Station light", (0, 26, 34), (0, 4, 36), (34, 20), 2.6, c.RED, shine=False)

    def pose(self, f, t):
        q = self.cue
        for k in range(8):
            v = act(q["districts"][k], t)
            if q.get("panic"):
                v *= 0.6 + 0.6 * (sin(61 * t + 9 * k) > -0.2)
            c.dial(f, self.windows[k], 1.35 * v + 0.006)
            c.dial(f, self.streets[k], 0.75 * v + 0.004)
        for o, x, s, v in self.cars:
            c.move(f, o, (x, 0.2, -72 + (s + v * t) % 72))
        c.dial(f, self.traffic, 2.0 * act(q["districts"][3], t))
        s = act(q["sign"], t) * (1 if q.get("steady") else 0.86 + 0.14 * sin(2 * pi * 2 * t))
        c.dial(f, self.level, 1.05 * s)
        c.power(f, self.red, 2.8 * s)
        amb = act(q.get("ambient", [[0, 1]]), t)
        c.power(f, self.moon, 4.4 * amb), c.power(f, self.edge, 3.4 * amb)
