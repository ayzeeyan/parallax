"""Their phone, at night. The full stop of the message is a real hole, and the film goes in through it.

mode okay, ask or nvm. No real app, contact or conversation.
"""

from math import cos, sin

import stage
import world as w
from mathutils import Vector
from motion import buzz, ease, glide, pulse, snap, span

INK2 = (0.20, 0.185, 0.14)


class Set:
    def __init__(self, scene, m, cue):
        self.cue, self.m, mode = cue, m, cue["mode"]
        stage.backdrop(scene.world, (0.2, 0.25, -1.0), inner=(0.020, 0.050, 0.044), mid=(0.008, 0.021, 0.020), outer=(0.003, 0.007, 0.008))
        self.body = b = w.group("Phone")
        self.card = c = w.group("Card", b, (0, 0, 0))
        page, self.level = w.glow("Message card", (1.0, 0.88, 0.66), 0.62)
        soft = w.sh.surface("Soft ink", INK2, 0, 0.6)
        holes = []
        if mode == "okay":
            t = w.words("okay", 6.4, m["ink"], c, (-6.55, -1.35, 0.14), "wide", "LEFT")
            _, x1, y0, _ = w.extent(t)
            base = min(v.co.y for v in t.data.vertices if v.co.x < 1.5) - 1.35
            self.r = 0.66
            self.dot = Vector((-6.55 + x1 + 1.02, base + self.r, 0))
            holes = [w.sp.circle(self.r, 64, self.dot.x, self.dot.y)]
            w.turned("Well", [(self.r, 0.125), (self.r, -70)], m["dark"], b, self.dot, 64)
            for i in range(9):  # brass rings that only show from inside
                ring, _ = w.glow(f"Ring {i}", w.AMBER, 0.25 + 0.12 * i)
                w.turned("Ring", [(self.r * 0.985, -6.0 - 2.6 * i), (self.r * 0.985, -6.16 - 2.6 * i)], ring, b, self.dot, 48)
            w.slab("Card", 16.2, 9.6, 1.6, -0.02, 0.12, page, c, bevel=0.02, holes=holes)
            self.header(c, soft, 3.45)
        elif mode == "ask":
            w.slab("Card", 16.2, 11.4, 1.6, -0.02, 0.12, page, c, bevel=0.02)
            w.words("can I ask you\nsomething?", 2.5, m["ink"], c, (-6.9, -1.3, 0.14), "wide", "LEFT", width=13.6)
            self.header(c, soft, 4.2)
        else:
            old, _ = w.glow("Older card", (1.0, 0.88, 0.66), 0.16)
            up = w.group("Older", b, (0, 9.6, 0))
            w.slab("Card", 16.2, 6.2, 1.4, -0.02, 0.12, old, up, bevel=0.02)
            w.words("can I ask you\nsomething?", 1.8, m["ink"], up, (-6.9, 0, 0.14), "wide", "LEFT", width=9.6)
            w.slab("Card", 16.2, 10.4, 1.6, -0.02, 0.12, page, c, bevel=0.02)
            w.words("nvm", 6.9, m["ink"], c, (-6.9, -1.2, 0.14), "wide", "LEFT")
            self.header(c, soft, 3.7)
        clock, _ = w.glow("Clock", (0.75, 0.95, 0.80), 0.16)
        if mode != "nvm":
            w.words(cue.get("clock", "7:42"), 4.6, clock, b, (0, 11.6, 0.03), "wide")
        w.slab("Front glass", 18.6, 39.4, 2.6, -0.5, 0.0, m["black"], b, (0, 0), 0.1, holes)
        w.rim("Frame", 18.7, 39.5, 2.6, 0.28, -1.2, 0.04, m["steel"], b, bevel=0.12)
        w.slab("Back", 18.9, 39.7, 2.7, -1.2, -0.6, m["deep"], b, (0, 0), 0.1, holes)
        w.boxes("Bedside", [((0, -21.3, -20), (160, 2.6, 90))], m["wood"], None, 0.3)
        bulb, _ = w.glow("Bedside lamp", (1.0, 0.46, 0.15), 0.8)
        w.turned("Shade", [(4.5, 0), (7.5, -9)], bulb, None, (-13, 17, -44), 48, up=True)
        w.lamp("Lamp light", (-40, 30, -8), (0, 0, 0), (14, 14), 5.0, (1.0, 0.55, 0.25))
        w.lamp("Window", (46, 40, 30), (0, 0, 0), (40, 50), 1.5, (0.55, 0.80, 0.85))
        self.alarm = w.lamp("Alarm", (0, -30, 40), (0, 0, 0), (30, 20), 0, w.RED, shine=False)

    def header(self, c, soft, y):
        w.words("them", 1.5, soft, c, (-6.9, y, 0.14), "wide", "LEFT")
        w.words("now", 1.3, soft, c, (6.9, y, 0.14), "wide", "RIGHT")

    def pose(self, f, t):
        at = self.cue["buzz"]
        z = buzz(t, at)
        w.move(f, self.body, (0.07 * z, 0, 0), (0, 0, 0.0035 * z))
        k = snap(t, at - 0.05, 0.16, 0.10) if at > 0.03 else 1 + 0.05 * (1 - glide(t, 0, 0.2))
        w.move(f, self.card, scale=max(0.001, k))
        w.dial(f, self.level, 0.62 * (0.25 + 0.75 * span(t, at - 0.02, at + 0.06) if at > 0.03 else 1))
        red = self.cue.get("alarm")
        w.power(f, self.alarm, 0 if red is None or t < red else 9 * pulse(t - red + 0.25, 2.0, 2))

    def camera(self, t, cam):
        """A slow lean, then one long fall into the full stop."""
        if "fall" not in self.cue:
            return None
        a, b = self.cue["fall"]
        start = cam.distance(21.0)
        s = span(t, a, b)
        lean = 0.10 * ease(span(t, 0, b))
        d = (start * (1 - lean) + 16) * 2.718 ** (-4.05 * s**1.5) - 16
        k = ease(span(t, a - 0.7, a + 0.62 * (b - a)))
        side = Vector((-0.16, 0.05, 1)).normalized().lerp(Vector((0, 0, 1)), k)
        aim = Vector((0, 0.2, 0)).lerp(self.dot, k)
        eye = aim + Vector((side.x, side.y, 0)) * max(d, 0) + Vector((0, 0, d))
        return eye, aim + Vector((0, 0, min(0, d - 6))), (0, 1, 0), min(0.16, 0.012 * max(d, 0.5)), max(d, 1.2)
