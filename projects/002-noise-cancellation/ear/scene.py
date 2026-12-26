"""Shot 4. The cup and an ear, cut in half. The engine alone, the copy alone, then both in the same air.

The beads in the cup follow the sum of the two signals. The ear is a plain test ear, like the ones used to measure
headphones. The drawn wavelength is about 15 mm so that several bands fit. The real drone is metres long.
"""

from math import cos, pi, sin

import sys
from pathlib import Path

HOME = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(HOME / "kit"), str(HOME.parent / "001-your-phone-sees-upside-down/kit")]
import air  # noqa: E402
import drone  # noqa: E402
import headset  # noqa: E402
import numpy as np  # noqa: E402
import stage  # noqa: E402
from mathutils import Vector  # noqa: E402

START, WAVE, STRAIN = 18.6, 15.0, 0.62
MEET = 24.35  # the engine comes back into the cup
DRUM = -57.5
VIEW = [  # seconds, target, log width, round, lift
    (0.0, (0, -2, 0), 4.80, 0.34, 0.16), (1.1, (0, -2, -3), 4.76, 0.28, 0.14), (2.3, (0, -6, -23), 4.36, 0.06, 0.08),
    (5.4, (0, -6, -24), 4.33, 0.10, 0.07), (8.6, (0, -6, -25), 4.28, 0.17, 0.08), (9.3, (0, -6, -24), 4.30, 0.19, 0.09),
    (11.5, (0, -2, -2), 4.79, 0.34, 0.16), (12.7, (0, -2, -3), 4.77, 0.33, 0.16), (14.4, (0, -2, -6), 4.72, 0.28, 0.14),
]  # fmt: skip


def ear():
    s = stage.sh.surface
    skin, face = s("Test ear", (0.120, 0.082, 0.070), 0, 0.46, grain=0.02, scale=2.5), s("Test ear skin", (0.27, 0.150, 0.115), 0, 0.50)
    outline = [(0, -66), (0, -84), (110, -84), (110, -48), (70, -35), (45, -31.0), (30, -30.6), (25.0, -29.6), (21.8, -25.6), (18.6, -24.8), (16.0, -27.2),
               (14.2, -32.0), (10.5, -35.6), (6.4, -37.4), (4.4, -40.5), (4.0, -46), (4.1, -52), (4.0, -60.5), (6.5, -63), (5.5, -66)]  # fmt: skip
    shape = headset.soft(outline, 3)
    headset.turn("Test ear", shape, skin, None, face, sides=192)
    # A darker body a little inside the outline leaves a rim of skin, so the ear canal reads at a glance.
    pts = np.array(shape)
    along = np.roll(pts, -1, 0) - np.roll(pts, 1, 0)
    side = np.column_stack([-along[:, 1], along[:, 0]]) / np.maximum(np.linalg.norm(along, axis=1), 1e-6)[:, None]
    area = 0.5 * np.sum(pts[:, 0] * np.roll(pts[:, 1], -1) - np.roll(pts[:, 0], -1) * pts[:, 1])
    inner = pts + side * (1.5 if area > 0 else -1.5)
    core = s("Test ear body", (0.040, 0.029, 0.030), 0, 0.62, grain=0.05, scale=1.2)
    for flip in (1, -1):
        mesh = stage.bpy.data.meshes.new("Test ear body")
        keep = [(0.03, flip * max(r, 1.5), z) for r, z in inner]
        mesh.from_pydata(keep, [], [tuple(range(len(keep)))[::flip]])
        stage.sp.link("Test ear body", mesh, core, None, 0)
    film = s("Eardrum", (0.75, 0.62, 0.55), 0, 0.30, coat=0.5)
    sheet = [(4.15 * i / 24, DRUM - 1.0 * (1 - i / 24)) for i in range(25)]
    drum = headset.turn("Eardrum", [*sheet, *((r, z - 0.28) for r, z in reversed(sheet))], film, None, film, sides=96)
    headset.flex(drum, lambda r: 1 - stage.smooth((r - 0.6) / 3.5), "hear")


def hollow(p):
    """Air between the grille and the eardrum, in a slice just behind the cut."""
    x, y, z = p.T
    r = np.sqrt(x * x + y * y)
    wall = np.interp(-z, (7.2, 22, 24, 27, 30, 32, 35.6, 37.4, 40.5, 46, 56.3), (25.4, 25.4, 18, 15.4, 14, 13.2, 9.6, 6.0, 3.7, 3.3, 3.3))
    pocket = (z > -28.6) & (r < 25.4) & (r > 23.0)  # beside the outer ear
    return (x < -0.35) & ((r < wall - 0.3) | pocket) & (z < -7.2) & (z > -56.0)


def around(p):
    """The noisy air outside the cup and the head."""
    r = np.sqrt(p[:, 0] ** 2 + (np.abs(p[:, 1]) - 7).clip(0) ** 2)
    return ((p[:, 2] > 26) | (r > 45.5)) & (p[:, 0] < -0.35)


def build(scene, job):
    stage.finish(scene, exposure=0.25, vignette=0.22, bloom=0.30, threshold=0.9)
    m = headset.materials()
    rig = headset.cup(m, cut=True, seed=job["seed"])
    ear()
    stage.backdrop(scene.world, (-1, 0.05, 0.25), inner=(0.026, 0.021, 0.024), mid=(0.010, 0.011, 0.017), outer=(0.0035, 0.0045, 0.0080))
    box = stage.softbox
    box("Overhead", (30, 260, 0), (120, 260), 9.0e5, (0.84, 0.92, 1), (0, 0, -10))
    box("Section light", (240, 60, 150), (90, 220), 5.5e5, (0.95, 0.97, 1), (0, 0, -10))
    box("Warm side", (40, -30, 260), (260, 90), 4.0e5, (1, 0.58, 0.30), (0, 0, 10))
    glow = box("Copy light", (-1, 0, -4.9), (40, 40), 1, tuple(air.CYAN), (-1, 0, 0))
    wash = box("Copy wash", (-4, 0, -7), (40, 40), 1, tuple(air.CYAN), (-4, 0, -60))

    thin = (-8.5, 0.0)
    out = air.Air("Outside", (thin, (-130, 130), (-28, 120)), 0.75, 2.15, 0.30, around, job["seed"], 2)
    one = air.Air("Engine air", (thin, (-27, 27), (-57, -7)), 0.75, 1.75, 0.27, hollow, job["seed"] + 1, 2)
    two = air.Air("Copy air", (thin, (-27, 27), (-57, -7)), 0.75, 1.75, 0.27, hollow, job["seed"] + 2, 2)
    membrane, drum, mic = (headset.keys(n) for n in ("Membrane", "Eardrum", "Microphone diaphragm"))
    cam = stage.Camera(scene, lens=70)
    k, pick = 2 * pi / WAVE, lambda i: [(v[0], v[i]) for v in VIEW]

    def clap(z, now, size=1.0):
        """A single squeeze crossing the set at 230 mm a second, reaching the eardrum with its sound."""
        return size * drone.blip((z - DRUM - 230 * (drone.CLAP + 0.05 - now)) / 7.0)

    for f, t in stage.times(job):
        now = START + t
        w, n, c = drone.turn(now), float(drone.level(drone.NOISE, now)), float(drone.level(drone.COPY, now))

        def field(z):
            """How far the returning engine has reached. It enters at the driver and crosses to the ear."""
            return stage.np.array([stage.smooth((now - MEET - (-7 - q) / 75) / 0.45) for q in z])

        near = c * (1 - n)
        for body, copy_side in ((one, False), (two, True)):
            phase = k * body.z + w
            met = field(body.z) if now > MEET - 0.1 else np.zeros(len(body.z))
            engine, answer = drone.wave(phase), c * drone.copy(phase)
            ride, back = drone.push(phase), -c * drone.GAIN * drone.push(phase)
            hit = clap(body.z, now)
            if copy_side:
                show, p, move = c * (1 - met), answer + met * engine, back + met * ride
                tone = air.CYAN * (1 - met[:, None]) + air.PEARL * met[:, None]
            else:
                show, p, move = (met if now > 22 else np.full(len(met), n)), engine + met * answer, ride + met * back
                tone = air.AMBER * (1 - met[:, None]) + air.PEARL * met[:, None]
            strike = np.maximum(hit, 0)[:, None]
            tone = tone * (1 - np.minimum(strike, 1)) + air.AMBER * np.minimum(strike, 1)
            light = 0.09 + 2.6 * np.maximum(p, 0) ** 1.8 + 0.20 * met + 4.0 * np.maximum(hit, 0) ** 1.5
            body.pose(f, STRAIN / k * move + 2.6 * np.exp(-(((body.z - DRUM - 230 * (drone.CLAP + 0.05 - now)) / 9.0) ** 2)) * -1, light, tone, show)
        phase = k * out.z + w
        far = max(n, 0.0)
        hit = clap(out.z, now)
        out.pose(f, far * STRAIN / k * drone.push(phase) - 2.6 * np.exp(-(((out.z - DRUM - 230 * (drone.CLAP + 0.05 - now)) / 9.0) ** 2)),
                 0.09 + 2.6 * far * np.maximum(drone.wave(phase), 0) ** 1.8 + 5.0 * np.maximum(hit, 0) ** 1.5, air.AMBER)  # fmt: skip
        late = -0.8 * float(clap(np.array([DRUM]), now - 0.16)[0])  # the driver answers after the clap has gone
        drive = 1.1 * c * float(drone.wave(k * -3 + w)) + late
        stage.key(f, membrane, "value", drive)
        stage.key(f, rig["coil"], "location", (0, 0, drive))
        here = k * DRUM + w
        met = float(field([DRUM])[0]) if now > MEET - 0.1 else 0.0
        heard = (n if now < 22 else met) * float(drone.wave(here)) + c * float(drone.copy(here))
        stage.key(f, drum, "value", -1.5 * heard - 2.4 * float(clap(np.array([DRUM]), now)[0]))
        stage.key(f, mic, "value", -0.35 * far * float(drone.wave(k * 17 + w)))
        stage.key(f, glow.data, "energy", 1 + 9000 * c)
        stage.key(f, wash.data, "energy", 1 + 1500 * c * (1 if near > 0 else 0.4 + 0.6 * (1 - met)))
        target, width = Vector(stage.track(pick(1), t)), float(np.exp(stage.track(pick(2), t)))
        a, e = stage.track(pick(3), t), stage.track(pick(4), t)
        cam.pose(f, target + Vector((cos(a) * cos(e), sin(e), sin(a) * cos(e))) * cam.distance(width), target, blur=0.0035 * width)
        cam.anchor(f, "drum", (0, 0, DRUM))
        cam.anchor(f, "driver", (0, 12, -2))
        cam.anchor(f, "mic", (0, 29, 19))
        cam.anchor(f, "ear", (0, 0, -50))
