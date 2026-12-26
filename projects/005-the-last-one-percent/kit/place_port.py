"""The charging port, built like a cathedral. modes: arrive, faces, seat, joy, deal."""

from math import cos, pi, radians, sin

import cell as c
import numpy as np
from mathutils import Matrix, Vector
from robot import Robot, act

ALTAR = Vector((0, 0, -30))
PALE = (0.80, 0.90, 1.0)


class Place:
    def __init__(self, scene, m, cue):
        self.cue, self.mode = cue, cue["mode"]
        c.sky(scene, (0.012, 0.022, 0.040), (0.005, 0.009, 0.018), (0.002, 0.004, 0.009))
        c.plate_floor(m, 99, 117, 0, -16, None, "board")
        # Nave: ribbed copper piers, arches overhead
        self.lines = []
        for k, z in enumerate((10, -10, -30, -50, -70)):
            strip, level = c.glow(f"Pier light {k}", PALE, 0.0)
            for s in (-1, 1):
                x = s * 27
                g = c.group("Pier", None, (x, 0, z))
                c.boxes("Plinth", [((0, 2, 0), (10, 4, 10)), ((0, 4.8, 0), (8.6, 1.6, 8.6))], m["navy"], g, 0.3)
                c.pipes("Pier", [[(3.0 * cos(a), 5, 3.0 * sin(a)), (3.0 * cos(a), 62, 3.0 * sin(a))] for a in np.linspace(0, 2 * pi, 10, endpoint=False)], 1.0, m["satin"], g, 12)
                for y in (16, 34, 52):
                    c.turned("Collar", [(4.1, -0.9), (4.6, -0.7), (4.6, 0.7), (4.1, 0.9)], m["steel"], g, (0, y, 0), 40, up=True)
                c.boxes("Pier strip", [((-s * 4.75, 34, 0), (0.25, 32, 0.8))], strip, g, 0)
            arch = [(27 * cos(a), 62 + 19 * sin(a), z) for a in np.linspace(0, pi, 33)]
            c.pipes("Arch", [arch, [(x * 0.93, 62 + (y - 62) * 0.88, z) for x, y, _ in arch]], 1.1, m["satin"])
            self.lines.append(level)
        c.boxes("Aisle walls", [((s * 36, 36, z), (2, 72, 18)) for s in (-1, 1) for z in (10, -10, -30, -50, -70)], m["wall"], None, 0.3)
        c.boxes("End wall", [((0, 40, -84), (76, 84, 2))], m["wall"], None, 0.3)
        # A rose window, wound like a coil. It is dark until the light has a reason
        rose = c.group("Rose", None, (0, 57, -82.7))
        c.turned("Rose rim", [(20.5, 0), (20.5, 1.8), (22.0, 2.6), (23.4, 1.8), (23.4, 0)], m["copper"], rose, sides=96)
        c.turned("Rose ring", [(8.0, 0), (8.0, 1.4), (8.6, 1.8), (9.2, 1.4), (9.2, 0)], m["copper"], rose, sides=72)
        self.rose = []
        for n, (tone, r, w, h, count, off) in enumerate((((1.0, 0.70, 0.34), 14.7, 5.4, 9.4, 12, 0), ((0.30, 0.74, 1.0), 5.3, 2.9, 4.0, 8, 0.5), ((1.0, 0.86, 0.62), 0, 4.2, 4.2, 1, 0))):
            pane, level = c.glow(f"Rose pane {n}", tone, 0.0)
            for i in range(count):
                a = 2 * pi * (i + off) / count
                spoke = c.group("Pane turn", rose, (r * cos(a), r * sin(a), 0), (0, 0, a - pi / 2))
                c.slab("Pane", w, h, min(w, h) * 0.499, 0.1, 0.5, pane, spoke, bevel=0.1)
                c.rim("Lead", w, h, min(w, h) * 0.499, 0.35, 0.0, 1.0, m["iron"], spoke, bevel=0.1)
            self.rose.append(level)
        # The way in: a slot in the roof, and light behind it
        roof = c.group("Roof", None, (0, 80, ALTAR.z), (radians(-90), 0, 0))
        c.sp.plate("Roof", [c.sp.rounded(80, 96, 2, 6), c.sp.rounded(27, 10.5, 5.2, 16)], -1.5, 1.5, m["navy"], roof, 0.3, 3)
        c.sp.plate("Slot lip", [c.sp.rounded(30, 13.5, 6.7, 16), c.sp.rounded(26.6, 10.1, 5.0, 16)], -2.6, 1.0, m["copper"], roof, 0.4, 3)
        day, self.day = c.glow("Daylight", (0.86, 0.94, 1.0), 0.0)
        c.slab("Daylight", 27, 10.5, 5.2, 3.0, 3.4, day, roof)
        # The plug
        self.plug = p = c.group("Plug", None, (0, 90, ALTAR.z))
        turn = c.group("Plug turn", p, (0, 0, 0), (radians(-90), 0, 0))
        c.sp.plate("Shell", [c.sp.rounded(20.5, 7.2, 3.55, 16), c.sp.rounded(18.6, 5.4, 2.65, 16)], 0, 19, m["steel"], turn, 0.35, 4)
        c.slab("Tongue", 15.5, 1.7, 0.5, 2.0, 16, m["ink"], turn)
        c.boxes("Pins", [((-6.6 + 1.2 * k, s * 0.92, 7), (0.7, 0.14, 9)) for k in range(12) for s in (-1, 1)], m["copper"], turn, 0.03)
        c.slab("Boot", 26, 13, 4.6, 18.5, 46, m["white"], turn, bevel=1.2)
        c.turned("Cable", [(3.4, 45), (3.6, 47), (3.0, 48), (3.0, 130)], m["white"], turn, sides=40)
        ring, self.ring = c.glow("Boot ring", PALE, 0.0)
        c.rim("Boot ring", 25.6, 12.6, 4.5, 0.5, 20.5, 21.3, ring, turn, bevel=0.1)
        # The altar
        g = c.group("Altar", None, tuple(ALTAR))
        c.boxes("Steps", [((0, 1.0, 0), (46, 2.0, 24)), ((0, 2.9, 0), (38, 1.8, 18))], m["iron"], g, 0.3)
        flat = c.group("Altar turn", g, (0, 3.8, 0), (radians(-90), 0, 0))
        c.sp.plate("Socket", [c.sp.rounded(29, 14, 5.5, 16), c.sp.rounded(21.6, 8.3, 4.1, 16)], 0, 7, m["copper"], flat, 0.5, 4)
        seam, self.seam = c.glow("Seam", (0.75, 0.90, 1.0), 0.0)
        c.sp.plate("Seam", [c.sp.rounded(23.4, 10.0, 5.0, 16), c.sp.rounded(21.7, 8.4, 4.2, 16)], 6.9, 7.25, seam, flat, 0.05, 2)
        lines = [((s * (12 + 5 * k), 0.16, ALTAR.z + 14 + 27), (0.5, 0.2, 54)) for s in (-1, 1) for k in (0, 1)]
        conduit, self.conduit = c.glow("Conduits", (0.62, 0.84, 1.0), 0.0)
        c.boxes("Conduits", lines, conduit, None, 0)
        # Light you can see: thin sheets that add to whatever is behind them
        top, rng = 78, np.random.default_rng(4)
        sheets = []
        for k in range(cue.get("rays", 9)):
            u = -1 + 2 * k / 8
            zz = ALTAR.z - 9 + rng.uniform(-3, 2)  # behind the plug, so its edge stays sharp
            sheets.append(((-12 + 2 * k, top, zz), (-6 + 2 * k, top, zz), (u * 34 + 9, 1, zz - 8), (u * 34 - 7, 1, zz - 8), rng.uniform(0.5, 1.0)))
        self.rays, self.gain = c.shafts("Rays", sheets, (0.62, 0.80, 1.0))
        paints = [dict(), dict(body="orange"), dict(body="steel", low="teal", hat="orange"), dict(body="cream", low="navy"), dict(body="copper", hat="white"), dict(body="teal", hat="hat")]
        self.crew = [Robot(m, r["build"], f"Crew {i}", seed=40 + i, paint=paints[i % 6]) for i, r in enumerate(cue["crew"])]
        self.gus = Robot(m, "gus", says=cue["says"].get("gus", ()), seed=5) if "gus" in cue else None
        self.pip = Robot(m, "pip", says=cue["says"].get("pip", ()), seed=7) if "pip" in cue else None
        if self.mode in ("faces", "joy", "deal") and "crate" in cue:
            x, z, h = cue["crate"]
            c.boxes("Crate", [((x, h / 2, z), (7, h, 6)), ], m["satin"], None, 0.3)
            c.boxes("Crate bands", [((x, y, z), (7.3, 0.7, 6.3)) for y in (0.8, h - 0.8)], m["iron"], None, 0.1)
        self.caps = []
        for i, k in enumerate(cue.get("hats", ())):
            g = c.group(f"Loose hat {i}")
            c.turned("Loose hat", [(3.9, 0), (3.9, 0.35), (3.7, 1.0), (3.0, 1.9), (1.8, 2.4), (0, 2.55)], m[k["mat"]], g, sides=48, up=True)
            c.turned("Loose brim", [(3.6, -0.14), (4.7, -0.14), (4.8, 0), (4.7, 0.14), (3.6, 0.14)], m[k["mat"]], g, sides=48, up=True)
            self.caps.append(g)
        self.shaft = c.lamp("Shaft", (0, 77, ALTAR.z), (0, 0, ALTAR.z + 8), (26, 12), 0, (0.80, 0.91, 1.0))
        self.halo = c.lamp("Halo", (0, 60, ALTAR.z - 6), (0, 10, 16), (44, 16), 0, (0.72, 0.87, 1.0))
        self.hero = c.lamp("Plug light", (-26, 22, 12), (0, 42, ALTAR.z), (24, 24), 0, (0.92, 0.96, 1.0))
        self.front = c.lamp("Front", *cue["front"], (22, 22), 1.0, tuple(cue.get("frontcolor", (0.80, 0.91, 1.0))))
        self.fill = c.lamp("Fill", (-24, 24, 44), (0, 12, 6), (26, 26), 1.0, tuple(cue.get("fillcolor", (1.0, 0.62, 0.40))), shine=False)
        self.edge = c.lamp("Edge", (20, 28, -8), (0, 12, 10), (10, 24), 1.0, (0.40, 0.66, 1.0))
        self.edge2 = c.lamp("Edge 2", (-22, 26, -8), (0, 12, 10), (10, 24), 1.0, tuple(cue.get("edgecolor", (1.0, 0.30, 0.12))))
        self.nave = c.lamp("Nave", (0, 72, 0), (0, 0, -40), (40, 60), 1.0, (0.55, 0.75, 1.0), shine=False)

    def pose(self, f, t):
        q = self.cue
        light = act(q["light"], t)  # 0 emergency, 1 heaven
        y = act(q["plug"], t)
        c.move(f, self.plug, (0, y, ALTAR.z))
        c.dial(f, self.day, 3.0 * light), c.dial(f, self.ring, 1.6 * light)
        c.dial(f, self.seam, 5.0 * act(q["surge"], t)), c.dial(f, self.conduit, 1.6 * act(q["surge"], t))
        c.dial(f, self.gain, act(q["ray"], t))
        for level, k in zip(self.rose, (1.0, 1.1, 1.3)):
            c.dial(f, level, k * act(q["rose"], t))
        c.power(f, self.hero, act(q["hero"], t))
        for k, level in enumerate(self.lines):
            c.dial(f, level, 1.4 * act(q["piers"], t - 0.10 * abs(k - 2)))
        for o, name in ((self.shaft, "shaft"), (self.halo, "halo"), (self.front, "frontk"), (self.fill, "fillk"), (self.edge, "edgek"), (self.edge2, "edge2k"), (self.nave, "navek")):
            c.power(f, o, act(q[name], t))
        for i, (r, who) in enumerate(zip(self.crew, q["crew"])):
            self.person(f, t, r, who)
        for r, key in ((self.gus, "gus"), (self.pip, "pip")):
            if r:
                self.person(f, t, r, q[key])
        for g, k in zip(self.caps, q.get("hats", ())):
            t0, p, v, land, spin = k["at"], Vector(k["from"]), Vector(k["v"]), k["land"], k["spin"]
            s = max(0.0, t - t0)
            grav = 70.0
            hit = (v.y + (v.y**2 + 2 * grav * (p.y - land)) ** 0.5) / grav
            if s < hit:
                at, tip = p + v * s + Vector((0, -grav * s * s / 2, 0)), spin * (hit - s)
            else:  # one small bounce, then it rocks to rest
                e, up = s - hit, 9.0
                h = max(0.0, up * e - grav * e * e / 2)
                at = p + Vector((v.x, 0, v.z)) * (hit + min(e, 0.2) * 0.3)
                at.y = land + h
                tip = 0.30 * sin(17 * e) * 2.718 ** (-6 * e)
            c.move(f, g, at, (tip, 0.3 * tip, 0.6 * tip))

    def person(self, f, t, r, w):
        b, k = r.b, lambda name, other=0.0: act(w[name], t) if name in w else other  # noqa: E731
        at, yaw = Vector(w["at"]), k("yaw", 0.0)
        hop = 0.0
        if "hop" in w:  # (rate, height, phase, stop)
            rate, high, ph, stop = w["hop"]
            u = (min(t, stop) * rate + ph) % 1
            hop = max(0.0, 4 * u / 0.62 * (1 - u / 0.62)) * high if u < 0.62 else 0.0
            dip = max(0.0, sin(pi * (u - 0.62) / 0.38)) if u >= 0.62 else 0.0
        else:
            dip = 0.0
        m3 = Matrix.Rotation(radians(yaw), 3, "Y")
        spread = k("arms", 0.0)  # 0 at the sides, 1 up in the air
        reach = b["hip"] + b["tall"] + b["head"][1] * 1.05
        hands = []
        for i, s in enumerate((-1, 1)):
            down = Vector((s * (b["torso"] + 1.2), b["hip"] + b["tall"] * 0.10, 0.8))
            up = Vector((s * (b["torso"] + b["head"][0] * 0.62), reach + 0.8 * sin(2 * pi * (w["hop"][0] * 2 * min(t, w["hop"][3]) + 0.4 * i)) if "hop" in w else reach, 0.6))
            side = Vector((s * (b["torso"] + 3.4), b["hip"] + b["tall"] * 0.6, 2.4))
            v = down.lerp(side, min(1, spread * 2)) if spread < 0.5 else side.lerp(up, spread * 2 - 1)
            own = w.get(("left", "right")[i])
            hands.append(at + act(own, t) if own else at + m3 @ (v + Vector((0, hop - dip * 0.6, 0))))
        feet = [at + m3 @ Vector((s * b["hips"] * (1.12 + 0.25 * min(1, hop)), hop * (0.96 if hop else 0), 0.1)) for s in (-1, 1)]
        r.pose(f, t, at, yaw, k("crouch", 0.06) + 0.16 * dip, lift=hop, look=k("look", (0, 40, 0)), share=k("share", 0.72), wide=k("wide", 1.0), brow=k("brow"), angry=k("angry"), squint=k("squint"), smile=k("smile"), gape=k("gape"),
               lean=k("lean"), sway=k("sway"), twist=k("twist"), squash=k("squash", 1.0) + 0.05 * min(1, hop) - 0.10 * dip, turn=(0, k("up"), k("roll")), nod=k("nod"), shrug=k("shrug", 0.9 * max(0, spread - 0.4)), hands=hands,
               grip=(k("grip", 0.15),) * 2, feet=feet, toes=[(22 * min(1, hop), 0)] * 2, wink=(k("winkl", 1.0), k("winkr", 1.0)), charge=k("charge", 1.4), eyes=k("eyes", 0.85), idle=w.get("idle", True))
