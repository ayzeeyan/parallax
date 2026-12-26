"""The conclusion press. It takes the entire building to print three words. modes: run, verdict."""

from math import cos, pi, radians, sin

import stage
import world as w
from motion import ease, glide, pulse, ring, span

SLOT = -9.5


class Set:
    def __init__(self, scene, m, cue):
        self.cue, self.run = cue, cue["mode"] == "run"
        stage.backdrop(scene.world, (0.1, 0.3, -1), inner=(0.03, 0.05, 0.04), mid=(0.012, 0.022, 0.018), outer=(0.004, 0.008, 0.007))
        w.boxes("Wall", [((x, y, -13), (23.5, 23.5, 2)) for x in (-36, -12, 12, 36) for y in (-36, -12, 12, 36)], m["green"], None, 0.35)
        w.boxes("Wall back", [((0, 0, -14.4), (120, 130, 1))], m["dark"], None, 0)
        w.boxes("Housing", [((0, SLOT - 15.5, 0), (44, 26, 15))], m["ivory"], None, 0.9)
        w.boxes("Throat", [((0, SLOT - 1.6, 0), (32, 2.6, 5))], m["dark"], None, 0)
        w.boxes("Towers", [((s * 19.4, 3, -3.5), (5.6, 27, 8)) for s in (-1, 1)], m["green"], None, 0.6)
        w.plaque(m, "CONCLUSIONS", 3.4, 27, 5.4, None, (0, SLOT - 9.2, 7.9), width=22)
        w.words("FINAL. NO REFUNDS.", 1.5, m["ink"], None, (0, SLOT - 14.4, 7.52), "narrow", space=1.04)
        self.rolls = []
        for z, y in ((2.9, SLOT + 0.4), (-2.9, SLOT + 0.4)):
            g = w.group("Roller", None, (0, y, z))
            axle = w.turned("Roller", [(0, -17), (0.9, -17), (0.9, -15.6), (2.3, -15.5), (2.3, 15.5), (0.9, 15.6), (0.9, 17), (0, 17)], m["brass"], g, sides=48)
            axle.rotation_euler.y = pi / 2
            w.boxes("Roller marks", [((x, 2.25 * sin(a), 2.25 * cos(a)), (0.5, 0.35, 0.35)) for x in range(-14, 15, 4) for a in (0, 2.1, 4.2)], m["ink"], g, 0)
            self.rolls.append((g, 1 if z > 0 else -1))
        self.pistons = []
        for k, (x, s) in enumerate(((-19.4, 0), (19.4, pi))):
            w.sp.tubes("Cylinder", [[(x, 17, -2), (x, 25, -2)]], 1.9, m["satin"], None, 28)
            g = w.group("Piston", None, (x, 25, -2))
            w.sp.tubes("Rod", [[(0, -6, 0), (0, 5, 0)]], 0.85, m["steel"], g, 20)
            w.ball("Piston cap", 1.7, m["red"], g, (0, 5.4, 0), 0.8, 32)
            self.pistons.append((g, s))
        self.hands = [w.gauge(m, None, (s * 19.4, y, 0.6), 2.3, f"Gauge {s} {y}", 7) for s in (-1, 1) for y in (10.5, 4.6)]
        self.lamps = []
        for i in range(6):
            mat, level = w.glow(f"Indicator {i}", (1.0, 0.30, 0.03), 0)
            w.ball("Indicator", 0.8, mat, None, ((-1, 1)[i % 2] * 19.4, -0.6 - 2.6 * (i // 2), 0.6), 0.7, 24)
            self.lamps.append(level)
        self.wheels = []
        for x, y, r, v in ((-6, 9, 8.5, 1), (8.2, 13.5, 6.6, -1.29), (3, -1.5, 5.6, 1.5)):
            n = 22 if r > 8 else 17 if r > 6 else 14
            tooth = lambda i, r=r: r + (0.5 if i % 4 < 2 else -0.5)  # noqa: E731
            o = w.sp.plate("Wheel", [[(tooth(i) * cos(2 * pi * i / (4 * n)), tooth(i) * sin(2 * pi * i / (4 * n))) for i in range(4 * n)], w.sp.circle(r * 0.7, 48)], -0.6, 0.6, m["satin"], None, 0.08, 1)
            w.boxes("Spokes", [((0, 0, 0), (1.35 * r, 1.0, 0.8)), ((0, 0, 0), (1.0, 1.35 * r, 0.8))], m["satin"], o, 0.1)
            o.location = (x, y, -9.5)
            self.wheels.append((o, v))
        self.doc = d = w.group("Finding", None)
        w.slab("Document", 27, 37, 0.3, -0.07, 0.07, m["paper"], d, (0, 18.5), 0.02)
        w.rim("Border", 24.4, 34.4, 0.3, 0.28, 0.06, 0.085, m["green"], d, (0, 18.5), 0.005)
        w.words("OFFICIAL FINDING", 1.9, m["green"], d, (0, 33.2, 0.085), "narrow", space=1.04)
        w.boxes("Rule", [((0, 31.6, 0.08), (21, 0.14, 0.02))], m["green"], d, 0)
        for text, y in (("THEY", 26.6), ("HATE", 18.0), ("YOU.", 9.4)):
            w.words(text, 9.4, m["ink"], d, (0, y, 0.085), "narrow", width=20.5 if text != "YOU." else 19.0).scale.y = 0.82
        seal = w.group("Seal", d, (10.6, 4.4, 0.1), (0, 0, radians(-14)))
        w.sp.plate("Seal", [[((2.9 + 0.22 * (i % 2)) * cos(2 * pi * i / 48), (2.9 + 0.22 * (i % 2)) * sin(2 * pi * i / 48)) for i in range(48)]], 0, 0.3, m["red"], seal, 0.06, 2)
        w.words("VERY\nSURE", 1.7, m["paper"], seal, (0, 0, 0.31), "narrow")
        self.key = w.lamp("Key", (-32, 46, 54), (0, 2, 0), (34, 34), 7.5, (1.0, 0.88, 0.70))
        w.lamp("Fill", (42, 0, 46), (0, 0, 0), (36, 60), 1.2, (0.72, 0.95, 0.85))
        self.reds = [w.lamp(f"Alarm {s}", (s * 28, 34, 10), (0, 0, -6), (12, 12), 0, w.RED) for s in (-1, 1)]
        self.paper = w.Flutter(m, 22, (-20, -34, -9), (20, 36, 14), 38, 12, (4.5, 6)) if self.run else None

    def pose(self, f, t):
        c = self.cue
        if self.run:
            rise, work = 2.0 + 3.2 * ease(span(t, 0.5, 1.5)), 1.0 + 0.8 * t
            angle = 9 * t + 5 * t * t
        else:
            rise, angle = 5.2, 24.75
            goal = (15.8, 24.2, 36.6)
            for at, y in zip(c["words"], goal):
                before = rise
                k = ease(span(t, at - 0.10, at + 0.02))
                rise = before + (y - before) * k + 0.16 * ring(t, at + 0.02, 8, 12)
            angle += (rise - 5.2) / 2.3
            work = 1.8 * (1 - glide(t, 0.0, 0.16))
        w.move(f, self.doc, (0, SLOT + rise - 37 + 1.5, 0), (radians(-1.5), 0, 0))
        for g, s in self.rolls:
            w.move(f, g, turn=(s * -angle, 0, 0))
        for g, s in self.pistons:
            w.move(f, g, (g.location.x, 24 + 3.2 * sin(26 * t + s) * min(1, work), -2))
        for o, v in self.wheels:
            w.move(f, o, turn=(0, 0, v * (3.5 * t + 3 * t * t if self.run else 12 + 0.6 * ease(span(t, 0, 0.3)))))
        for k, hand in enumerate(self.hands):
            w.needle(f, hand, (0.45 + 0.6 * span(t, 0, 1.3) + 0.05 * sin(37 * t + k)) if self.run else 1.05 - 1.0 * glide(t, 1.5 + 0.06 * k, 2.1))
        for k, level in enumerate(self.lamps):
            w.dial(f, level, 2.2 * ((int(t * 15) + k) % 3 == 0) if self.run else 2.0 * (t > c["words"][k // 2]))
        for k, o in enumerate(self.reds):
            w.power(f, o, 9 * pulse(t + 0.17 * k, 3.0, 2) if self.run else 0)
        w.power(f, self.key, 4.6 if self.run else 9.0)
        if self.paper:
            self.paper.pose(f, t)

    def shake(self, t):
        if self.run:
            k = 0.25 + 0.35 * t
            return k * sin(61 * t), k * sin(79 * t + 1), 0
        return 0, sum(0.4 * ring(t, at, 12, 12) for at in self.cue["words"]), 0
