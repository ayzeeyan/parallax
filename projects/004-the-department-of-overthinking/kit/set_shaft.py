"""The building from inside: a round well of offices, and the name on the wall. modes: arrive, chaos."""

from math import cos, pi, radians, sin

import bmesh
import bpy
import numpy as np
import stage
import world as w
from mathutils import Matrix, Vector
from motion import ease, glide, pulse, ring, span

R, STEP, FLOORS, SIDES = 60.0, 27.0, 12, 16
SIGN = -205.0


def around(name, size, radius, y, mat, parent=None, skip=(), bevel=0.12, turn=0.0, sides=SIDES):
    """A ring of boxes that face the middle, in one mesh."""
    bm = bmesh.new()
    for i in range(sides):
        if i in skip:
            continue
        made = bmesh.ops.create_cube(bm, size=1)["verts"]
        spot = Matrix.Rotation(2 * pi * i / sides + turn, 4, "Y") @ Matrix.Translation((0, y, -radius))
        bmesh.ops.transform(bm, matrix=spot @ Matrix.Diagonal((*size, 1)), verts=made)
    if bevel:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=1, affect="EDGES")
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    return w.sp.link(name, mesh, mat, parent, 35)


class Set:
    def __init__(self, scene, m, cue):
        self.cue, self.chaos = cue, cue["mode"] == "chaos"
        stage.backdrop(scene.world, (0, -1, 0), inner=(0.05, 0.06, 0.04), mid=(0.012, 0.022, 0.016), outer=(0.004, 0.009, 0.007))
        self.windows, self.strips, self.shutters, self.domes = [], [], [], []
        gap = (0, 15, 1)  # the name of the department hangs here
        for i in range(FLOORS):
            y = -STEP * i
            sign = abs(y - SIGN) < 32
            skip = gap if sign else ()
            w.turned("Wall", [(R + 1, y - STEP), (R + 1, y)], m["deep"], None, sides=64, up=True)
            w.turned("Balcony", [(R, y - 1.6), (47, y - 1.6), (46.2, y - 1.0), (46.2, y + 1.6), (47, y + 2.2), (48, y + 2.2), (48.4, y), (R, y)], m["ivory" if i % 4 == 2 else "green"], None, sides=96, up=True)
            w.sp.tubes("Rail", [[(46.8 * cos(a), y + 7.5, 46.8 * sin(a)) for a in np.linspace(0, 2 * pi, 97)]], 0.42, m["brass"], None, 10)
            around("Posts", (0.45, 6, 0.45), 46.8, y + 4.8, m["brass"], None, (), 0, 0.1, 32)
            lit, level = w.glow(f"Windows {i}", (1.0, 0.56, 0.22), 1.0)
            around("Windows", (11.5, 13.5, 0.4), R - 0.6, y + 11, lit, None, skip, 0)
            around("Frames", (13.2, 1.2, 1.6), R - 0.8, y + 18.2, m["ivory"], None, skip)
            around("Mullions", (0.7, 13.5, 1.2), R - 0.8, y + 11, m["ivory"], None, skip)
            around("Pillars", (3.2, STEP - 2, 3.0), R - 1.2, y + 13, m["green"], None, (0, 15) if sign else (), 0.3, pi / SIDES)
            self.windows.append(level)
            self.shutters.append(around("Shutters", (12.6, 14.6, 0.7), R - 1.8, 0, m["green"], None, skip, 0.15))
            strip, level = w.glow(f"Strip {i}", (1.0, 0.62, 0.30), 1.0)
            w.turned("Strip", [(52.5, y - 1.75), (50.5, y - 1.75)], strip, None, sides=64, up=True)
            self.strips.append(level)
            self.domes.append([w.beacon(m, None, (46.8 * sin(a), y + 7.8, -46.8 * cos(a)), f"Beacon {i} {k}", 1.15) for k, a in enumerate((0.55 + i, 0.55 + i + pi))])
        w.turned("Ceiling", [(9.2, 21), (R + 2, 21), (R + 2, 24), (9.2, 24)], m["deep"], None, sides=96, up=True)
        w.turned("Chute", [(9.0, 70), (9.0, 19.5), (9.6, 18.6), (10.6, 18.6), (11.4, 19.6), (11.4, 21)], m["satin"], None, sides=96, up=True)
        w.turned("Floor", [(0, -STEP * FLOORS + 4), (R + 1, -STEP * FLOORS + 4)], m["ivory"], None, sides=64, up=True)
        for r in (14, 30, 44):
            w.turned("Inlay", [(r, -STEP * FLOORS + 4.2), (r + 3, -STEP * FLOORS + 4.2)], m["green"], None, sides=64, up=True)
        self.bridges(m)
        self.post(m)
        self.name(m)
        spots = [(0.95, 2), (2.3, 3), (4.2, 3), (5.4, 5), (0.62, 6.0), (5.75, 7.0), (3.4, 8), (1.4, 9)]
        self.clerks = []
        for k, (a, i) in enumerate(spots):
            y = -STEP * i + 13
            c = w.Inspector(m, f"Clerk {k}", None, (47.5 * sin(a), y, -47.5 * cos(a)), 1.5, neck=[(0, -9, -7), (0, -5, -6.4), (0, -2, -5.0), (0, 0, -4.2)])
            c.root.rotation_mode = "XYZ"
            self.clerks.append((c, -np.degrees(a), a))
        self.key = w.lamp("Skylight", (10, 14, 12), (0, -80, -10), (34, 34), 3.0, (1.0, 0.88, 0.70), shine=False)
        self.mids = [w.lamp(f"Middle {y}", (x, y, z), (-x, y - 45, -z), (30, 30), 2.2, (1.0, 0.76, 0.48), shine=False) for x, y, z in ((-26, -70, 22), (26, -160, 24))]
        self.face = w.lamp("Sign light", (0, SIGN + 42, 26), (0, SIGN, -44), (44, 12), 7, (1.0, 0.86, 0.64))
        self.reds = [w.lamp(f"Alarm {k}", at, aim, (16, 16), 0, w.RED) for k, (at, aim) in enumerate((((30, -40, 20), (-40, -90, -20)), ((-32, -130, 20), (40, -190, -20)), ((30, -250, 20), (-30, -200, -20))))]
        self.paper = w.Flutter(m, 70 if self.chaos else 16, (-34, -318, -34), (34, -10, 34), 60 if self.chaos else 16, 9, (6.5, 9))

    def bridges(self, m):
        for y, a, off in ((-STEP * 3, 0.5, 27), (-STEP * 5, 2.2, 26), (-STEP * 9, 1.1, 25), (-STEP * 10, 2.8, 27)):
            g = w.group("Bridge", None, (0, y, 0), (0, a, 0))
            w.boxes("Deck", [((0, 0, off), (82, 1.4, 8))], m["green"], g, 0.3)
            w.boxes("Bridge rails", [((0, 6.5, off + s * 3.6), (82, 0.8, 0.8)) for s in (-1, 1)] + [((x, 3.4, off + s * 3.6), (0.5, 6, 0.5)) for x in range(-36, 37, 9) for s in (-1, 1)], m["brass"], g, 0)

    def post(self, m):
        """Pneumatic post: open brass guides, and capsules that never stop."""
        self.capsules = []
        for k in range(8):  # none of them crosses the name
            a = 0.98 + 4.32 * k / 7
            x, z = 42.5 * sin(a), -42.5 * cos(a)
            w.sp.tubes("Guides", [[(x + 2.1 * cos(b), 21, z + 2.1 * sin(b)), (x + 2.1 * cos(b), -STEP * FLOORS, z + 2.1 * sin(b))] for b in (0.3, 2.4, 4.5)], 0.32, m["brass"], None, 8)
            for j in range(5):
                c = w.turned("Capsule", [(0, -4.2), (1.3, -3.9), (1.6, -3.0), (1.6, 3.0), (1.3, 3.9), (0, 4.2)], m["red" if (j + k) % 3 == 0 else "ivory"], None, sides=20, up=True)
                self.capsules.append((c, x, z, j * 66 + k * 23, (1 if k % 2 else -1) * (90 + 17 * (k % 3))))

    def name(self, m):
        g = w.group("Name", None, (0, SIGN, -31))
        g.scale = (0.86,) * 3
        w.slab("Name plate", 78, 34, 2.4, -2, 0, m["green"], g, bevel=0.5)
        w.rim("Name lip", 76.6, 32.6, 2.0, 1.3, -2.2, 1.0, m["brass"], g, bevel=0.4)
        self.letters, self.bright = w.glow("Letters", (1.0, 0.78, 0.48), 0.1)
        w.words("THE DEPARTMENT OF", 6, m["ivory"], g, (0, 8.6, 0.05), "narrow", extrude=0.4, width=50)
        w.words("OVERTHINKING", 12, self.letters, g, (0, -3.6, 0.05), "narrow", extrude=0.8, width=70)
        bulbs, self.bulbs = w.glow("Bulbs", (1.0, 0.62, 0.28), 1.5)
        for x in range(-36, 37, 6):
            for y in (-14.4, 14.4):
                w.ball("Bulb", 0.75, bulbs, g, (x, y, 0.4), 1, 14)

    def pose(self, f, t):
        c, lock = self.cue, self.cue.get("lock", 0)
        for i in range(FLOORS):
            at = lock + 0.085 * i
            on = 1.0 if self.chaos else glide(t, at, at + 0.12)
            y = -STEP * i + 11
            if self.chaos:
                shut = 0.5 + 0.5 * sin(9 * t + 2.4 * i)
            else:
                shut = min(1.0, span(t, at, at + 0.16) ** 2) - 0.10 * abs(ring(t, at + 0.16, 5, 10))
            w.move(f, self.shutters[i], (0, y + 15.5 * (1 - shut), 0))
            w.dial(f, self.windows[i], 0.75 if not self.chaos else 0.5 + 0.5 * (sin(23 * t + 5 * i) > 0))
            for level, k in ((self.strips[i], 0), (self.domes[i][0], 0), (self.domes[i][1], 0.25)):
                flash = pulse(t + k - 0.09 * i, 2.0, 2)
                w.dial(f, level, (0.9 * (1 - on) + 0.05 + 0.5 * on * flash) if level is self.strips[i] else 0.03 + 3.0 * on * flash)
        alert = 1.0 if self.chaos else glide(t, lock, lock + 0.9)
        w.power(f, self.key, 3.0 * (1 - 0.55 * alert))
        for o in self.mids:
            w.power(f, o, 2.2 * (1 - 0.6 * alert))
        for k, o in enumerate(self.reds):
            w.power(f, o, 8.0 * alert * pulse(t + 0.17 * k, 2.0, 2))
        lit = c.get("sign", 0)
        flick = glide(t, lit, lit + 0.05) * (0.2 + 0.8 * (t > lit + 0.12)) if not self.chaos else 1
        w.dial(f, self.bright, 0.08 + 1.5 * flick)
        w.dial(f, self.bulbs, 0.1 + 1.6 * flick)
        w.power(f, self.face, 2 + 5 * flick)
        for o, x, z, phase, v in self.capsules:
            w.move(f, o, (x, 21 - (phase + v * t * (2.4 if self.chaos else 1) + 2000) % 345, z))
        eye = self.where(t)[0]
        for k, (o, _, a) in enumerate(self.clerks):
            d = Vector(eye) - o.at
            flat = Matrix.Rotation(-a, 3, "Y")  # each clerk leans in from its own balcony
            d = flat.transposed() @ d
            key_turn = np.degrees(np.arctan2(d.x, d.z))
            up = np.degrees(np.arctan2(d.y, np.hypot(d.x, d.z)))
            if self.chaos:
                key_turn, up = 60 * sin(7 * t + k), 30 * sin(5 * t + 2 * k)
            pop = 1.0 if self.chaos else glide(t, lock + 0.10 * k + 0.1, lock + 0.10 * k + 0.35)
            if f == 1:
                o.root.rotation_euler = (0, -a, 0)
            o.pose(f, (max(-70, min(70, key_turn)), max(-50, min(60, up)), 0), 0.1 + 0.85 * pop, 1.0, (0, -8 * (1 - pop), 0))
        self.paper.pose(f, t)

    def where(self, t):
        if self.chaos:
            s = t / self.cue["seconds"]
            a = 0.4 + 1.1 * s
            y = -300 + 95 * ease(0.15 + 0.85 * s) - 6
            eye = Vector((14 * sin(a), y, 14 * cos(a) + 6))
            return eye, Vector((-4 * sin(a), y + 60, -11)), Vector((sin(0.7 * t + 0.2), 0.15, -cos(0.7 * t + 0.2)))
        a, b = self.cue["drop"]
        s = span(t, a, b)
        y = 62 + (SIGN + 5 - 62) * (0.35 * s + 0.65 * ease(s) if s < 1 else 1)
        p = radians(90) * (1 - ease(span(t, a + 0.42 * (b - a), b + 0.05)))  # 90 looks straight down
        eye = Vector((0, y, 29 * ease(span(t, a + 0.35 * (b - a), b))))
        if t > b:
            eye.z -= 2.5 * (t - b)
        d = Vector((0, -sin(p), -cos(p)))
        return eye, eye + d * 60, Vector((0, cos(p), -sin(p)))

    def camera(self, t, cam):
        eye, target, up = self.where(t)
        return eye, target, up, 0.05, 66

    def shake(self, t):
        if not self.chaos:
            return 0, 0, 0
        return 0.5 * sin(41 * t), 0.6 * sin(53 * t + 1), 0.5 * sin(47 * t + 2)
