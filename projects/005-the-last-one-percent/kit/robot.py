"""The maintenance crew. One articulated rig, three builds: Gus the supervisor, Dot the engineer, Pip on the generator.

A pose is computed whole for every frame, in world space, so any frame stands alone:
planted feet, two-bone legs and arms that reach real points, a head and eyes that look at real points.
Eyes lead, the head follows, the body follows that. Nothing drifts unless a shot asks for it.
"""

import json
from math import atan2, cos, degrees, exp, pi, radians, sin, sqrt

import bpy
import cell as c
import numpy as np
from mathutils import Matrix, Quaternion, Vector

HOME = c.HOME
BUILDS = dict(
    gus=dict(hip=4.7, hips=1.75, thigh=2.1, shin=2.1, torso=3.55, tall=6.3, head=(3.75, 4.9, 3.3), arm=(3.7, 3.6), eye=1.24, apart=1.42, foot=1.5, body="cream", low="teal", hat="hat", trim="copper"),
    dot=dict(hip=6.0, hips=1.15, thigh=2.75, shin=2.75, torso=2.25, tall=6.9, head=(2.9, 3.7, 2.6), arm=(3.7, 3.7), eye=1.02, apart=1.12, foot=1.15, body="teal", low="navy", hat="white", trim="copper"),
    pip=dict(hip=2.3, hips=0.95, thigh=1.05, shin=1.05, torso=1.75, tall=2.7, head=(2.55, 3.1, 2.3), arm=(1.85, 1.85), eye=0.98, apart=1.02, foot=0.85, body="satin", low="iron", hat="hat", trim="steel"),
)  # fmt: skip


def ease(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def act(keys, t):
    """Pose to pose. keys: (start, value[, seconds, overshoot]). Each move begins at its start and settles."""
    now = keys[0][1]
    for k in keys[1:]:
        if t < k[0]:
            break
        d = k[2] if len(k) > 2 else 0.22
        over = k[3] if len(k) > 3 else 0.10
        s = t - k[0]
        p = ease(s / d)
        if s > d * 0.75 and over:
            q = s - d * 0.75
            p += over * exp(-q * 11) * sin(2 * pi * 3.6 * q)
        now = tuple(a + (b - a) * p for a, b in zip(now, k[1])) if isinstance(k[1], (tuple, list, Vector)) else now + (k[1] - now) * p
    return Vector(now) if isinstance(now, (tuple, list)) and len(now) == 3 else now


def basis(z, up):
    """Rotation whose z axis is the given direction and whose y axis leans to up."""
    z = Vector(z).normalized()
    x = Vector(up).cross(z)
    x = x.normalized() if x.length > 1e-4 else Vector((1, 0, 0))
    return Matrix((x, z.cross(x), z)).transposed()


def bones(a, b, l1, l2, pole):
    """Middle joint and reachable end of a two-bone limb from a towards b, bending to pole."""
    v = b - a
    n = max(v.length, 1e-4)
    far = (l1 + l2) * 0.998
    if n > far:
        b, n = a + v * (far / n), far
    near = abs(l1 - l2) + 0.25 * min(l1, l2)
    if n < near:
        b, n = a + v.normalized() * near, near
    u = (b - a) / n
    side = pole - u * pole.dot(u)
    side = side.normalized() if side.length > 1e-4 else Vector((0, 0, 1))
    x = (l1 * l1 - l2 * l2 + n * n) / (2 * n)
    return a + u * x + side * sqrt(max(l1 * l1 - x * x, 0)), b


class Voice:
    """Mouth opening from the recorded line, 30 values a second, written by post/narrate.py."""

    def __init__(self, says):
        self.lines = [(at, json.loads((HOME / f"voice/{name}.json").read_text(encoding="utf8"))) for name, at in says]

    def __call__(self, t):
        best = (0.0, 0.0)
        for at, v in self.lines:
            i = (t - at) * 30
            if 0 <= i < len(v["open"]) - 1:
                k = int(i)
                f = i - k
                best = tuple(v[q][k] * (1 - f) + v[q][k + 1] * f for q in ("open", "wide"))
        return best


class Robot:
    def __init__(self, m, build, name=None, says=(), seed=1, hat=True, size=1.0, paint=None):
        self.b, self.name, self.size = dict(BUILDS[build], **(paint or {})), name or build, size
        self.seed = seed
        self.rng, self.voice, self.last = np.random.default_rng(seed), Voice(says), {}
        self.kind = build
        b, n = self.b, self.name
        self.parts = {}
        self.blinks = list(np.cumsum(self.rng.uniform(1.3, 3.2, 12)))
        self._body(m, b, n), self._head(m, b, n)
        for side, s in (("L", -1), ("R", 1)):
            self._arm(m, b, n, side, s), self._leg(m, b, n, side, s)
        if hat:
            self._hat(m, b, n)

    def pivot(self, key_):
        g = c.group(f"{self.name} {key_}")
        g.rotation_mode = "QUATERNION"
        self.parts[key_] = g
        return g

    # ------------------------------------------------------------ parts

    def _body(self, m, b, n):
        g, r, h = self.pivot("body"), b["torso"], b["tall"]
        waist = h * 0.40
        c.turned(f"{n} trousers", [(0, -0.75), (r * 0.62, -0.72), (r * 0.90, -0.25), (r * 1.0, 0.7), (r * 1.02, waist)], m[b["low"]], g, sides=56, up=True)
        c.turned(f"{n} belt", [(r * 1.0, waist - 0.28), (r * 1.07, waist - 0.22), (r * 1.07, waist + 0.22), (r * 1.0, waist + 0.28)], m[b["trim"]], g, sides=56, up=True)
        c.turned(f"{n} chest", [(r * 1.02, waist), (r * 1.0, h * 0.62), (r * 0.93, h * 0.80), (r * 0.76, h * 0.93), (r * 0.46, h * 0.995), (0, h)], m[b["body"]], g, sides=56, up=True)
        neck = self.pivot("neck")  # bellows of length 1, stretched to the head
        c.turned(f"{n} neck", [(r * 0.34 + 0.09 * (k % 2), k / 14) for k in range(15)], m["rubber"], neck, sides=28, up=True)
        if self.kind == "gus":  # his own battery. It agrees with the phone's
            badge = lambda x, y=h * 0.63: c.group("Badge", g, (x, y, sqrt(r * r - x * x) - 0.04), (radians(-3), atan2(x, sqrt(r * r - x * x)), 0))  # noqa: E731
            left, right = badge(-1.55), badge(1.45)
            c.slab("Chest plate", 2.3, 1.45, 0.35, -0.25, 0.10, m["copper"], left, bevel=0.05)
            c.slab("Chest glass", 1.95, 1.10, 0.22, 0.05, 0.13, m["black"], left, bevel=0.02)
            lit, self.charge = c.glow(f"{n} charge", c.RED, 1.2)
            c.slab("Chest bar", 0.34, 0.72, 0.08, 0.12, 0.17, lit, left, (-0.68, 0), bevel=0.01)
            c.words("GUS", 1.05, m["ink"], right, (0, 0, 0.06), "narrow", extrude=0.03)

    def _face_z(self, x, y):
        w, h, dz = self.b["head"]
        v = min(1.0, abs(y) / (h / 2))
        rad = (1 - v**4.0) ** 0.25
        return dz * rad * sqrt(max(0.02, 1 - (x / (w * max(rad, 0.1))) ** 2))

    def _head(self, m, b, n):
        g = self.pivot("head")
        w, h, dz = b["head"]
        prof = []
        for k in range(25):
            v = -1 + 2 * k / 24
            prof.append((max(0.0, (1 - abs(v) ** 4.0)) ** 0.25, v * h / 2))
        prof[0], prof[-1] = (0, -h / 2), (0, h / 2)
        shell = c.turned(f"{n} head", prof, m[b["body"]], g, sides=72, up=True)
        shell.data.transform(Matrix.Diagonal((w, 1, dz, 1)))
        for s in (-1, 1):  # ear bolts
            c.capsule(f"{n} ear", (s * (w - 0.15), 0.1, 0), (s * (w + 0.35), 0.1, 0), 0.62 * w / 3.75, m[b["trim"]], g)
        r, ex, ey = b["eye"], b["apart"], h * 0.075
        self.ez = ez = self._face_z(ex, ey) - r * 0.42
        lit, self.eyes = c.glow(f"{n} eye", (1.0, 0.86, 0.62), 0.85)
        self.gaze, self.lids, self.brows, self.tilt = [], [], [], []
        dome = lambda q: sqrt(r * r - q * q)  # noqa: E731
        for i, s in enumerate((-1, 1)):
            seat = c.group(f"{n} eye seat", g, (s * ex, ey, ez), (0, radians(9 * s), 0))
            c.turned(f"{n} eye ring", [(r * 1.00, -0.2 * r), (r * 1.20, 0.06 * r), (r * 1.20, 0.22 * r), (r * 1.08, 0.30 * r), (r * 1.0, 0.22 * r)], m[b["trim"]], seat, sides=44)
            gaze = c.group(f"{n} gaze", seat)
            c.ball(f"{n} eyeball", r, lit, gaze, sides=40)
            c.turned(f"{n} pupil", [(q, dome(q) + 0.02) for q in np.linspace(0, r * 0.50, 6)], m["ink"], gaze, sides=32)
            shine, _ = c.glow(f"{n} shine", (1, 1, 1), 2.4) if i == 0 else (self.shine, 0)
            self.shine = shine
            c.turned(f"{n} glint", [(0, 0), (r * 0.12, 0)], shine, gaze, (-r * 0.17, r * 0.20, dome(r * 0.26) + 0.05), sides=16)
            tilt = c.group(f"{n} lid tilt", seat)
            top, low = c.group(f"{n} upper", tilt), c.group(f"{n} lower", tilt)
            c.d.lid(f"{n} upper lid", r * 1.045, m[b["body"]], top, 1), c.d.lid(f"{n} lower lid", r * 1.03, m[b["body"]], low, -1)
            brow = c.group(f"{n} brow", g, (s * ex * 1.03, ey + r * 1.42, self._face_z(ex, ey + r * 1.42) + 0.08))
            c.capsule(f"{n} brow bar", (-r * 0.82, 0, 0), (r * 0.82, 0, 0), r * 0.20, m["rubber"], brow)
            self.gaze.append(gaze), self.lids.append((top, low)), self.brows.append((brow, brow.location.copy())), self.tilt.append(tilt)
        self._mouth(m, b, n, g)

    def _mouth(self, m, b, n, g):
        k = b["head"][0] / 3.75
        y0, sides = -b["head"][1] * 0.285, 40
        lip = 0.13 * k

        def bend(s, a, upper=None):
            """Corners go up or down together. A grin hangs from the upper lip, a frown stands on the lower one."""
            top = sin(a) if upper is None else upper
            deep = 0.62 - 0.36 * top * (1 if s > 0 else -1)
            return s * (0.36 - deep * (1 - abs(cos(a)) ** 2.8))

        def outline(w, o, s, grow=0.0):
            pts = []
            for i in range(sides):
                a = 2 * pi * i / sides
                pts.append(((w + grow) * k * cos(a), chin(y0 + o * k * sin(a) + bend(s, a) * k) + grow * k * sin(a)))
            return pts

        across, rows = 24, 11

        def chin(y):
            """The lower lip slows down as it nears the chin, and never goes under it."""
            edge, room = -0.29 * b["head"][1], 0.105 * b["head"][1]
            return y if y > edge else edge - room * (1 - exp((y - edge) / room))

        def cavity(w, o, s):
            pts = []
            for i in range(across + 1):  # columns between the lower and the upper lip, so the fill follows the face
                a = pi - pi * i / across
                x = w * k * cos(a)
                for j in range(rows + 1):
                    v = 2 * j / rows - 1
                    y = chin(y0 + bend(s, a, v) * k + o * k * sin(a) * v)
                    pts.append(Vector((x, y, self._face_z(x, y) + 0.07 * k)))
            return pts

        def ring(w, o, s):
            out = []
            for grow, lift in ((0.0, 0.02), (0.03, 0.12), (0.13, 0.14), (0.19, 0.0)):
                out += [Vector((x, y, self._face_z(x, y) + lift * k)) for x, y in outline(w, o, s, grow)]
            return out

        # A face is round, so width, opening and smile cannot simply be added. Every combination is modelled on the face
        # and the pose blends the nearest eight.
        self.grid = ((1.05, 1.55, 2.07), (0.10, 0.31, 0.52, 0.73, 0.94), (-0.75, -0.375, 0.0, 0.425, 0.85))
        nodes = [(i, j, q) for i in range(3) for j in range(5) for q in range(5)]
        self.mouth, self.said = [], {}
        fan = [(i * (rows + 1) + j, (i + 1) * (rows + 1) + j, (i + 1) * (rows + 1) + j + 1, i * (rows + 1) + j + 1) for i in range(across) for j in range(rows)]
        quads = [(j * sides + i, j * sides + (i + 1) % sides, (j + 1) * sides + (i + 1) % sides, (j + 1) * sides + i) for j in range(3) for i in range(sides)]
        for label, make, faces, mat in (("mouth", cavity, fan, "mouth"), ("lip", ring, quads, "rubber")):
            mesh = bpy.data.meshes.new(f"{n} {label}")
            mesh.from_pydata(make(1.05, 0.10, 0.0), [], faces)
            o = c.sp.link(f"{n} {label}", mesh, m[mat], g, 0)
            o.shape_key_add(name="Basis", from_mix=False)
            blocks = {}
            for node in nodes:
                block = blocks[node] = o.shape_key_add(name="mouth %d%d%d" % node, from_mix=False)
                for v, p in zip(block.data, make(*(axis[i] for axis, i in zip(self.grid, node)))):
                    v.co = p
            self.mouth.append(blocks)

    def _hat(self, m, b, n):
        g = self.pivot("hat")
        w, h, dz = b["head"]
        k = 1.16 if self.kind == "pip" else 1.0
        r = w * 1.05 * k
        shape = Matrix.Diagonal((1, 1, dz / w * 1.08, 1))
        dome = c.turned(f"{n} hat", [(r * 1.00, 0), (r * 1.0, 0.35), (r * 0.95, h * 0.20), (r * 0.78, h * 0.37), (r * 0.46, h * 0.47), (0, h * 0.50)], m[b["hat"]], g, sides=60, up=True)
        edge = [(r * 1.0 * cos(a), r * dz / w * 1.08 * sin(a)) for a in np.linspace(0, 2 * pi, 60, endpoint=False)]
        brim = [(x * 1.13, z * (1.10 if z < 0 else 1.42)) for x, z in edge]
        dome.data.transform(shape)
        lip = c.sp.plate(f"{n} brim", [[(x, -z) for x, z in brim][::-1]], -0.14, 0.14, m[b["hat"]], g, 0.09, 2)
        lip.data.transform(Matrix.Rotation(radians(-90), 4, "X"))
        for x in (-0.30, 0.0, 0.30):  # ribs
            pts = [(x * r, h * 0.50 * sqrt(max(0, 1 - (x * 1.0) ** 2 * 0.9)) * (1 - abs(q) ** 2.6) + 0.10, q * r * dz / w * 1.04) for q in np.linspace(-0.93, 0.93, 17)]
            c.pipes(f"{n} rib", [pts], r * (0.075 if x else 0.11), m[b["hat"]], g, 10)
        if self.kind == "gus":
            c.slab("Badge", 1.5, 1.1, 0.25, -0.1, 0.1, m["white"], g).location = (0, h * 0.21, dz * 1.12)
            c.words("1", 1.0, m["ink"], g, (0, h * 0.21, dz * 1.12 + 0.12), "wide", extrude=0.02)
            for o in g.children[-2:]:
                o.rotation_euler.x = radians(-16)

    def _arm(self, m, b, n, side, s):
        k = b["torso"] / 3.55 if self.kind != "dot" else 0.80
        k = max(k, 0.62)
        l1, l2 = b["arm"]
        up, fore, hand = self.pivot("arm" + side), self.pivot("fore" + side), self.pivot("hand" + side)
        c.ball(f"{n} shoulder", 0.98 * k, m[b["trim"]], up, sides=28)
        c.capsule(f"{n} upper arm", (0, 0, 0.3), (0, 0, l1 - 0.3), 0.50 * k, m["iron"], up)
        c.ball(f"{n} elbow", 0.66 * k, m[b["trim"]], fore, sides=24)
        c.turned(f"{n} sleeve", [(0.45 * k, 0.35), (0.62 * k, 0.6), (0.80 * k, l2 * 0.80), (0.72 * k, l2 * 0.90), (0.3 * k, l2 * 0.92)], m[b["body"]], fore, sides=28)
        c.ball(f"{n} wrist", 0.45 * k, m["rubber"], hand, sides=20)
        palm = c.ball(f"{n} palm", 0.78 * k, m["rubber"], hand, sides=28)
        palm.data.transform(Matrix.Translation((0, 0, 0.62 * k)) @ Matrix.Diagonal((1.0, 0.72, 1.0, 1)))
        fingers = []
        for x in (-0.46, 0.0, 0.46):
            f = c.group(f"{n} finger", hand, (x * k, 0.12 * k, 1.12 * k))
            c.capsule(f"{n} finger a", (0, 0, 0), (0, 0, 0.62 * k), 0.25 * k, m[b["trim"]], f, 14)
            tip = c.group(f"{n} fingertip", f, (0, 0, 0.66 * k))
            c.capsule(f"{n} finger b", (0, 0, 0), (0, 0, 0.48 * k), 0.23 * k, m["rubber"], tip, 14)
            fingers.append((f, tip, 1))
        f = c.group(f"{n} thumb", hand, (0, -0.42 * k, 0.75 * k))
        c.capsule(f"{n} thumb a", (0, 0, 0), (0, 0, 0.55 * k), 0.26 * k, m[b["trim"]], f, 14)
        tip = c.group(f"{n} thumbtip", f, (0, 0, 0.58 * k))
        c.capsule(f"{n} thumb b", (0, 0, 0), (0, 0, 0.36 * k), 0.24 * k, m["rubber"], tip, 14)
        fingers.append((f, tip, -1))
        self.parts["fingers" + side] = fingers
        self.reach = 1.05 * k  # wrist to the middle of a grip

    def _leg(self, m, b, n, side, s):
        k = b["foot"] / 1.5
        thigh, shin, foot = self.pivot("thigh" + side), self.pivot("shin" + side), self.pivot("foot" + side)
        c.ball(f"{n} hip", 0.82 * k, m["iron"], thigh, sides=24)
        c.capsule(f"{n} thigh bar", (0, 0, 0.2), (0, 0, b["thigh"] - 0.2), 0.50 * k, m["iron"], thigh)
        c.ball(f"{n} knee", 0.64 * k, m[b["trim"]], shin, sides=24)
        c.capsule(f"{n} shin bar", (0, 0, 0.2), (0, 0, b["shin"] - 0.1), 0.54 * k, m[b["low"]], shin)
        # Boot: sole on y = 0, ankle at 0.95 k
        sole = c.sp.plate(f"{n} sole", [c.sp.rounded(1.9 * k, 3.1 * k, 0.8 * k, 8, 0, -0.45 * k)], 0, 0.36 * k, m["rubber"], foot, 0.08, 2)
        toe = c.ball(f"{n} toe", 1.0, m[b["trim"]], foot, sides=32)
        toe.data.transform(Matrix.Translation((0, 0.34 * k, 0.62 * k)) @ Matrix.Diagonal((0.90 * k, 0.82 * k, 1.28 * k, 1)))
        sole.data.transform(Matrix.Rotation(radians(-90), 4, "X"))
        c.capsule(f"{n} ankle", (0, 0.55 * k, -0.15 * k), (0, 1.15 * k, -0.15 * k), 0.70 * k, m[b["low"]], foot)
        self.ankle = 0.95 * k

    # ------------------------------------------------------------ pose

    def _put(self, f, name, at, rot, scale=None):
        g = self.parts[name]
        q = rot.to_quaternion() if isinstance(rot, Matrix) else Quaternion(rot)
        if name in self.last and q.dot(self.last[name]) < 0:
            q.negate()
        self.last[name] = q.copy()
        c.key(f, g, "location", at), c.key(f, g, "rotation_quaternion", q)
        if scale is not None:
            c.key(f, g, "scale", scale)
        elif self.size != 1 and f == 1:
            g.scale = (self.size,) * 3

    def pose(self, f, t, at=(0, 0, 0), yaw=0.0, crouch=0.06, shift=(0, 0), lift=0.0, lean=0.0, sway=0.0, twist=0.0, squash=1.0,
             look=None, look_head=None, share=0.72, turn=(0, 0, 0), nod=0.0, wide=1.0, wink=(1.0, 1.0), brow=0.0, angry=0.0, squint=0.0, smile=0.0,
             mouth=None, gape=0.0, hands=None, grip=(0.25, 0.25), palms=None, shrug=0.0, feet=None, knees=None, toes=None, eyes=0.85, hat=(0, 0, 0), hat_at=None, breathe=1.0, poles=None, charge=None, idle=True):
        """Everything in degrees and world points. look is a world point. hands and feet are world points (left, right).

        wide 0 shut to 1.15 startled, brow -1 low to 1 high, angry -1 worried to 1 cross. twist turns the chest, not the feet."""
        b, z = self.b, self.size
        at = Vector(at)
        yaw_m = Matrix.Rotation(radians(yaw), 3, "Y")
        life = 0.010 * sin(2 * pi * 0.42 * t + self.seed) * breathe
        q = squash + life
        rot = yaw_m @ Matrix.Rotation(radians(twist), 3, "Y") @ Matrix.Rotation(radians(lean), 3, "X") @ Matrix.Rotation(radians(sway), 3, "Z")
        hip = at + yaw_m @ (Vector((shift[0], 0, shift[1])) * z) + Vector((0, (b["hip"] * (1 - crouch)) * z + lift, 0))
        wide_xz = 1 / sqrt(max(q, 0.3))
        self._put(f, "body", hip, rot, (wide_xz * z, q * z, wide_xz * z))
        body = lambda x, y, w: hip + rot @ Vector((x * wide_xz * z, y * q * z, w * wide_xz * z))  # noqa: E731
        # Head: turned by its own numbers and by what it looks at
        neck = body(0, b["tall"] + 0.95, 0)
        lift_h = b["head"][1] / 2 * 0.98 * z
        base = yaw_m @ Matrix.Rotation(radians(0.5 * twist), 3, "Y") @ Matrix.Rotation(radians(0.35 * lean), 3, "X") @ Matrix.Rotation(radians(0.45 * sway), 3, "Z")
        ht, hu, hr = turn
        aim = lambda m3, p, o: (lambda v: (degrees(atan2(v.x, v.z)), degrees(atan2(v.y, sqrt(v.x**2 + v.z**2)))))(m3.transposed() @ (Vector(p) - o))  # noqa: E731
        middle = neck + base @ Vector((0, lift_h, 0))
        ex = ey = 0.0
        if look_head is not None or look is not None:
            a, e = aim(base, look_head if look_head is not None else look, middle)
            ht += max(-75, min(75, a * share))
            hu += max(-42, min(58, e * share))
        head = base @ Matrix.Rotation(radians(ht), 3, "Y") @ Matrix.Rotation(radians(-hu + nod), 3, "X") @ Matrix.Rotation(radians(hr), 3, "Z")
        crown = neck + head @ Vector((0, lift_h, 0))
        self._put(f, "head", crown, head, (z,) * 3 if z != 1 else None)
        self.head_at, self.head_rot = crown, head
        root, chin = body(0, b["tall"] - 0.25, 0), crown - head @ Vector((0, lift_h * 0.80, 0))
        way = chin - root
        self._put(f, "neck", root, basis(rot @ Vector((0, 0, 1)) - way.normalized() * (rot @ Vector((0, 0, 1))).dot(way.normalized()), way), (z, max(way.length, 0.2), z))
        if look is not None:
            a, e = aim(head, look, crown)
            ex, ey = max(-36, min(36, a)), max(-28, min(32, e))
        o, w = self.voice(t) if mouth is None else mouth
        blink = 1.0
        if idle:
            for x in self.blinks:
                blink = min(blink, max(0.0, min(1.0, abs(t - x) / 0.075 - 0.30)))
        for i, s in enumerate((-1, 1)):
            open_ = max(0.0, min(1.18, wide * wink[i] * blink))
            c.key(f, self.gaze[i], "rotation_euler", (radians(-ey), radians(ex - 9 * s), 0))
            top, low = self.lids[i]
            c.key(f, top, "rotation_euler", (radians(-78 * open_**1.2), 0, 0))
            c.key(f, low, "rotation_euler", (radians(80 * min(1.0, max(0.0, open_ * 1.12 - 0.55 * squint)) ** 1.1), 0, 0))
            c.key(f, self.tilt[i], "rotation_euler", (0, 0, radians(-14 * angry * s * -1)))
            g, home = self.brows[i]
            r = b["eye"]
            c.key(f, g, "location", home + Vector((-0.10 * r * max(angry, 0) * s, r * (0.34 * brow - 0.26 * max(0, 1 - open_) - 0.10 * abs(angry)), 0)))
            c.key(f, g, "rotation_euler", (0, 0, radians(20 * angry * s)))
        o = max(o, gape)
        o *= 1 - 0.38 * min(1, max(0, smile))  # a grin takes room from the shout, or the mouth leaves the face
        smile *= 1 - 0.45 * min(1, o)
        now = {(): 1.0}
        for axis, v in zip(self.grid, (1.05 + 0.57 * w + 0.45 * max(0, smile), 0.10 + 0.84 * o, 0.85 * smile if smile > 0 else 0.75 * smile)):
            v = min(axis[-1], max(axis[0], v))
            i = max(q for q in range(len(axis) - 1) if axis[q] <= v)
            u = (v - axis[i]) / (axis[i + 1] - axis[i])
            now = {(*node, i + d): k * p for node, k in now.items() for d, p in ((0, 1 - u), (1, u)) if p > 1e-6}
        for blocks in self.mouth:
            for node, block in blocks.items():
                k, before = now.get(node, 0.0), self.said.get(node, 0.0)
                if k and not before and f > 1:
                    c.key(f - 1, block, "value", 0.0)
                if k or before or f == 1:
                    c.key(f, block, "value", k)
        self.said = now
        c.dial(f, self.eyes, eyes)
        if charge is not None and hasattr(self, "charge"):
            c.dial(f, self.charge, charge)
        if "hat" in self.parts:
            if hat_at is not None:
                self._put(f, "hat", hat_at[0], hat_at[1])
            else:
                hrot = head @ Matrix.Rotation(radians(hat[1]), 3, "Z") @ Matrix.Rotation(radians(-5 + hat[2]), 3, "X")
                self._put(f, "hat", crown + head @ (Vector((0, b["head"][1] * (0.345 if self.kind != "pip" else 0.30) + hat[0], 0)) * z), hrot)
        self._limbs(f, at, yaw_m, body, rot, hands, grip, palms, shrug, feet, knees, toes, poles)

    def side(self, i):
        return -1 if i == 0 else 1

    def rest(self, at, yaw, i, out=1.0, y=None, fwd=0.6):
        """Relaxed hand beside the hip."""
        b, s = self.b, self.side(i)
        return Vector(at) + Matrix.Rotation(radians(yaw), 3, "Y") @ (Vector((s * (b["torso"] + 1.0 * out), y if y is not None else b["hip"] + b["tall"] * 0.12, fwd)) * self.size)

    def _limbs(self, f, at, yaw_m, body, rot, hands, grip, palms, shrug, feet, knees, toes, poles):
        b, z = self.b, self.size
        yaw = degrees(atan2(yaw_m[0][2], yaw_m[0][0]))
        for i, side in enumerate("LR"):
            s = self.side(i)
            up = shrug[i] if isinstance(shrug, (tuple, list)) else shrug
            a = body(s * (b["torso"] * 0.98 + 0.25), b["tall"] * 0.76 + 0.9 * up * b["torso"] / 3.55, 0)
            goal = Vector(hands[i]) if hands and hands[i] is not None else self.rest(at, yaw, i)
            l1, l2 = (x * z for x in b["arm"])
            pole = rot @ Vector(poles[i] if poles else (s * 1.0, -0.75, -0.55))
            way = (goal - a).normalized()
            wrist = goal - way * self.reach * z
            elbow, wrist = bones(a, wrist, l1, l2, pole)
            d1, d2 = (elbow - a).normalized(), (wrist - elbow).normalized()
            back = rot @ Vector((0, 0, 1))
            self._put(f, "arm" + side, a, basis(d1, back)), self._put(f, "fore" + side, elbow, basis(d2, back))
            if palms and palms[i] is not None:  # fingers direction, back of the hand
                hrot = basis(Vector(palms[i][0]), Vector(palms[i][1]))
            else:
                point = (goal - wrist)
                hrot = basis(point if point.length > 0.05 else d2, rot @ Vector((s * 0.9, 0.35, 0.15)))
            self._put(f, "hand" + side, wrist, hrot)
            g = grip[i]
            for finger, tip, way_ in self.parts["fingers" + side]:
                bend = (8 + 72 * g) if way_ > 0 else -(6 + 62 * g)
                c.key(f, finger, "rotation_euler", (radians(bend - (14 if way_ > 0 else -34) * (1 - g)), 0, 0))
                c.key(f, tip, "rotation_euler", (radians(bend * 1.05), 0, 0))
        for i, side in enumerate("LR"):
            s = self.side(i)
            a = body(s * b["hips"], -0.25, 0)
            sole = Vector(feet[i]) if feet and feet[i] is not None else at + yaw_m @ (Vector((s * b["hips"] * 1.12, 0, 0.1)) * z)
            pitch, turn = toes[i] if toes else (0, 0)
            frot = yaw_m @ Matrix.Rotation(radians(s * 9 + turn), 3, "Y") @ Matrix.Rotation(radians(pitch), 3, "X")
            ankle = sole + frot @ Vector((0, self.ankle * z, -0.15 * b["foot"] / 1.5 * z))
            pole = yaw_m @ Vector(knees[i] if knees else (s * 0.45, 0.1, 1.0))
            knee, end = bones(a, ankle, b["thigh"] * z, b["shin"] * z, pole)
            front = yaw_m @ Vector((0, 0, 1))
            self._put(f, "thigh" + side, a, basis(knee - a, front)), self._put(f, "shin" + side, knee, basis(end - knee, front))
            self._put(f, "foot" + side, sole + (end - ankle), frot)

    def run(self, f, t, x0, speed, z=0.0, y=0.0, rate=2.6, phase=0.0, arms="up", **kw):
        """Sprint along x. Each foot stands still on the ground for its half of the step."""
        way = 1 if speed > 0 else -1
        yaw, b, k = 90 * way, self.b, self.size
        x = x0 + speed * t
        feet, toes = [], []
        for i in (0, 1):
            p = t * rate + phase + 0.5 * i
            n, u = int(p // 1), p % 1
            stand = lambda j: x0 + speed * ((j + 0.25 - phase - 0.5 * i) / rate)  # noqa: E731, B023  # body passes the foot mid-stance
            s = self.side(i)
            if u < 0.5:
                px, h, tip = stand(n), 0.0, 0.0
            else:
                v = ease((u - 0.5) * 2)
                px, h, tip = stand(n) + (stand(n + 1) - stand(n)) * v, sin(pi * v) * b["hip"] * 0.34, 34 * sin(2 * pi * (0.5 - v) + pi) * -1
            feet.append(Vector((px, y + h * k, z + s * way * -1 * b["hips"] * 0.9 * k * -1)))
            toes.append((tip, 0))
        bob = abs(sin(2 * pi * (t * rate + phase)))
        at = Vector((x, y, z))
        swing = sin(2 * pi * (t * rate + phase))
        if arms == "up":  # both arms in the air, the international sign
            top = b["hip"] + b["tall"] + b["head"][1] * 0.95
            hands = [at + Vector((way * (0.8 + 1.3 * swing * s), (top + 0.9 * sin(2 * pi * (t * rate * 1.5 + phase + 0.3 * s))) * k, -way * s * (b["torso"] + 1.4) * k)) for s in (-1, 1)]
        else:
            hands = [at + Vector((way * 2.4 * swing * s * k, (b["hip"] + b["tall"] * 0.45) * k, -way * s * (b["torso"] + 0.9) * k)) for s in (-1, 1)]
        self.pose(f, t, at, yaw, crouch=0.13, lift=bob * b["hip"] * 0.10 * k, lean=kw.pop("lean", 13), sway=4 * swing, hands=hands, feet=feet, toes=toes, **kw)
        return at
