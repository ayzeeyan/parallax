"""The incident board. One number, which has never been high. modes: days, calm, relapse."""

from math import pi, radians

import bmesh
import stage
import world as w
from motion import glide, pulse, ring, span


def half(m, parent, mark, upper, z, size=21.0, back=False):
    """Half of a painted digit on its flap."""
    s = 1 if upper else -1
    if not back:
        w.slab("Flap", 15.0, 10.6, 0.7, -0.12, 0.12, m["ink"], parent, (0, 5.5 * s), 0.08)
    o = w.words(mark, size, m["paper"], parent, (0, 0, z), "wide")
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.bisect_plane(bm, geom=[*bm.verts, *bm.edges, *bm.faces], plane_co=(0, 0.14 * s, 0), plane_no=(0, -s, 0), clear_outer=True)
    bm.to_mesh(o.data)
    bm.free()
    if back:  # painted on the reverse: it reads once the flap has turned over
        o.rotation_euler.x, o.location.z = pi, -z


class Set:
    def __init__(self, scene, m, cue):
        self.cue = cue
        old, new = cue["digits"]
        stage.backdrop(scene.world, (0.1, 0.3, -1), inner=(0.03, 0.05, 0.04), mid=(0.012, 0.022, 0.018), outer=(0.004, 0.008, 0.007))
        w.boxes("Wall", [((x, y, -3), (19.6, 29.6, 2)) for x in (-40, -20, 0, 20, 40) for y in (-45, -15, 15, 45)], m["green"], None, 0.35)
        w.boxes("Wall back", [((0, 0, -4.4), (120, 130, 1))], m["dark"], None, 0)
        w.rivets([(x + dx, y + dy) for x in (-20, 0, 20) for y in (-45, -15, 15, 45) for dx in (-8.4, 8.4) for dy in (-13.2, 13.2)], m, None, -2.0, 0.42)
        w.sp.tubes("Conduit", [[(-15.5, -70, -1.0), (-15.5, -21, -1.0)], [(15.5, -70, -1.0), (15.5, -21, -1.0)]], 0.9, m["satin"], None, 16)
        self.board = b = w.group("Board", None, (-13.5, 17.5, 0))
        w.slab("Board", 33, 42, 1.8, -1.4, 0.0, m["ivory"], b, (13.5, -17.5), 0.3)
        w.rim("Board lip", 32.2, 41.2, 1.6, 0.8, -1.6, 0.5, m["brass"], b, (13.5, -17.5), 0.25)
        w.words("DAYS SINCE LAST", 2.4, m["ink"], b, (13.5, -1.0, 0.02), "narrow", width=24)
        w.words("OVERREACTION", 3.6, m["stain"], b, (13.5, -5.4, 0.02), "narrow", width=28)
        u = w.group("Counter", b, (13.5, -20.8, 0.6))
        w.rim("Counter frame", 16.6, 23.2, 1.0, 1.0, -0.6, 1.8, m["satin"], u, bevel=0.3)
        w.boxes("Counter back", [((0, 0, -0.5), (17, 24, 0.3))], m["dark"], u, 0)
        for top, mark in ((True, new), (False, old)):
            half(m, u, mark, top, 0.14)
        self.flap = w.group("Turning flap", u, (0, 0, 0.3))
        half(m, self.flap, old, True, 0.14)
        half(m, self.flap, new, False, 0.14, back=True)
        w.sp.tubes("Hinges", [[(-8.4, 0, 0.3), (-7.2, 0, 0.3)], [(7.2, 0, 0.3), (8.4, 0, 0.3)]], 0.7, m["brass"], u, 16)
        record = w.group("Record", b, (13.5, -36.3, 0.0))
        w.slab("Record", 17, 3.4, 0.5, 0, 0.25, m["green"], record, bevel=0.08)
        w.words("OUR RECORD: 2", 2.1, m["ivory"], record, (0, 0, 0.27), "narrow")
        w.rivets([(-0.1, 0.5), (27.1, 0.5), (27.1, -35.5)], m, b, 0.0, 0.5)
        self.lamps = [w.beacon(m, None, (x, 22.0, 0.5), f"Beacon {x}", 1.35) for x in (-11, 11)]
        neck = [(0, -30, -8), (0, -18, -7), (0, -8, -6), (0, -2.6, -4.6), (0, 0, -3.8)]
        self.clerk = w.Inspector(m, at=(9.0, -24.5, 8.5), size=1.35, neck=neck) if cue["mode"] != "relapse" else None
        self.key = w.lamp("Key", (-34, 46, 62), (0, 0, 0), (40, 40), 8.5, (1.0, 0.86, 0.66))
        self.fill = w.lamp("Fill", (44, -6, 50), (0, 0, 0), (40, 60), 1.4, (0.75, 0.95, 0.85))
        self.red = [w.lamp(f"Alarm {x}", (x, 40, 22), (0, 0, 0), (12, 12), 0, w.RED) for x in (-24, 24)]

    def pose(self, f, t):
        c, at = self.cue, self.cue["flip"]
        s = t - at
        angle = 180 * min(1, max(0, s) / 0.13) ** 2 - 16 * abs(ring(t, at + 0.13, 6, 9))
        w.move(f, self.flap, turn=(radians(min(180, max(0, angle))), 0, 0))
        mode = c["mode"]
        red = 1.0 if mode == "days" else 0.0 if mode == "calm" else span(t, at, at + 0.08)
        for i, level in enumerate(self.lamps):
            w.dial(f, level, 0.03 + 3.2 * red * pulse(t + 0.25 * i, 2.0, 3))
            w.power(f, self.red[i], 11 * red * pulse(t + 0.25 * i, 2.0, 2))
        w.power(f, self.key, 8.5 * (1 - 0.45 * red))
        drop = 0.0
        if mode == "relapse":
            drop = -11 * min(1, max(0, t - c["drop"]) / 0.12) ** 2 - 5 * ring(t, c["drop"] + 0.12, 3.2, 5)
        w.move(f, self.board, turn=(0, 0, radians(drop) + 0.004 * ring(t, at + 0.12, 14, 10)))
        if self.clerk:
            y = -14 + 14 * glide(t, *c["rise"])
            self.clerk.pose(f, w.gesture([(a, tuple(b)) for a, b in c["look"]], t), w.gesture(c["lids"], t) * w.blink(t, *c.get("blink", ())), 1.0, (0, y, 0))

    def shake(self, t):
        k = 0.5 * ring(t, self.cue["flip"] + 0.13, 13, 12) if self.cue["mode"] != "calm" else 0
        return 0, k, 0
