"""The wave graph. It draws the same two signals that move the beads and sound in the mix, and their real sum.

Amber is the noise, cyan the copy. When they share the air both lines follow the sum, so they become one flat line.
"""

import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HOME = Path(__file__).resolve().parents[1]
ROOT = HOME.parents[1]
sys.path[:0] = [str(ROOT), str(HOME / "kit")]
import drone  # noqa: E402
from studio import captions  # noqa: E402

LEFT, RIGHT, MID, HIGH, PITCH = 84, 912, 1392, 74, 312  # pixels: ends, baseline, amplitude, one cycle
GROW = 2
AMBER, CYAN, WHITE = (np.array(captions.TONES[k], float) for k in ("amber", "cyan", "plain"))
FLIP = (14.30, 14.95)  # the copy turns over as the narrator says mirror image
MEET = (24.45, 25.15)
SPANS = ((12.55, 18.45), (18.85, 32.7))


def at(t, a, b):
    return captions.smooth((t - a) / (b - a))


def signals(t, x):
    """Film time and pixels to the two drawn lines, their strengths and how far they have met."""
    phase = 2 * np.pi * (498 - x) / PITCH + drone.turn(t)  # moves right, like the air beside it
    noise, copy = drone.wave(phase), drone.copy(phase)
    if t < 18.6:
        turned = 1 - 2 * at(t, *FLIP)
        return noise, -turned * copy, 1.0, at(t, FLIP[0] - 0.02, FLIP[0] + 0.12), 0.0
    met = at(t, *MEET)
    spike = 0.9 * drone.blip((498 - x + 900 * (t - drone.CLAP)) / 30.0) * (30.4 < t < 32.6)
    show = float(drone.level(drone.NOISE, t))
    return noise + met * copy + spike, copy + met * noise + spike, show, float(drone.level(drone.COPY, t)) if t > 19.9 else 0.0, met


def line(size, x, y, width):
    im = Image.new("L", size, 0)
    ImageDraw.Draw(im).line([(float(a), float(b)) for a, b in zip(x, y)], fill=255, width=width, joint="curve")
    return im


def draw(canvas, t, face):
    alpha = max(at(t, a, a + 0.35) * (1 - at(t, b - 0.25, b)) for a, b in SPANS)
    if alpha < 0.01:
        return
    x = np.arange(LEFT, RIGHT + 1, 3.0)
    one, two, a, b, met = signals(t, x)
    top, h = MID - 190, 330
    size = (captions.W * GROW, h * GROW)
    edge = np.clip(np.minimum(np.arange(captions.W) - LEFT, RIGHT - np.arange(captions.W)) / 90.0, 0, 1)
    fade = Image.fromarray((np.tile(edge * edge * (3 - 2 * edge), (h, 1)) * 255).astype(np.uint8))
    layer = Image.new("RGBA", (captions.W, h))
    # A soft dark pool keeps the graph readable over bright parts.
    pool = Image.new("L", (captions.W, h), 0)
    ImageDraw.Draw(pool).rounded_rectangle([LEFT - 10, 95, RIGHT + 10, h - 45], 60, fill=165)
    layer.alpha_composite(captions.tint(pool.filter(ImageFilter.GaussianBlur(38)), captions.INK))
    base = Image.new("L", (captions.W, h), 0)
    ImageDraw.Draw(base).line([(LEFT, MID - top), (RIGHT, MID - top)], fill=70, width=2)
    layer.alpha_composite(captions.tint(Image.fromarray(np.minimum(np.asarray(base), np.asarray(fade))), captions.TONES["plain"]))
    for y, tone, show in ((one, AMBER, a), (two, CYAN, b * (1 - met) if met > 0.98 else b)):
        if show < 0.01:
            continue
        color = tuple(int(c) for c in tone * (1 - met) + WHITE * met)
        body = line(size, x * GROW, (MID - top - HIGH * y) * GROW, 7 * GROW).resize((captions.W, h), Image.Resampling.LANCZOS)
        body = Image.fromarray((np.asarray(body, float) * np.asarray(fade, float) / 255).astype(np.uint8))
        layer.alpha_composite(captions.tint(body.filter(ImageFilter.GaussianBlur(9)), color, 0.45 * show))
        layer.alpha_composite(captions.tint(body, color, show))
    if FLIP[1] < t < 18.6:  # two riders on the same moment, one up while the other is down
        s, pen = at(t, FLIP[1], FLIP[1] + 0.3), Image.new("L", (captions.W, h), 0)
        n = int(np.argmin(np.abs(x - 498)))
        ImageDraw.Draw(pen).line([(498, MID - top - HIGH * one[n]), (498, MID - top - HIGH * two[n])], fill=120, width=3)
        layer.alpha_composite(captions.tint(pen, captions.TONES["plain"], s))
        for y, tone in ((one[n], "amber"), (two[n], "cyan")):
            dot = Image.new("L", (captions.W * 2, h * 2), 0)
            cy = (MID - top - HIGH * y) * 2
            ImageDraw.Draw(dot).ellipse([996 - 30, cy - 30, 996 + 30, cy + 30], fill=255)
            layer.alpha_composite(captions.tint(dot.resize((captions.W, h), Image.Resampling.LANCZOS), captions.TONES[tone], s))
    font = dict(size=36, wdth=112, wght=720)
    names = [("NOISE", "amber", a * (1 - at(t, *MEET)) if t < 24.0 or met < 1 else 0, LEFT)]
    width = face(**font).getlength("NOISE") + 44 if t < 18.6 or met > 0 else 0
    names.append(("COPY", "cyan", b * (1 - met) * (at(t, *FLIP) if t < 18.6 else 1), LEFT + width))
    names.append(("WHAT YOU HEAR", "plain", met * at(t, MEET[1] - 0.1, MEET[1] + 0.25), LEFT))
    for text, tone, show, left in names:
        if show > 0.01:
            word = captions.Word(text, face(**font), tone, False, captions.STYLE)
            captions.paste(layer, word.draw(1, show), left - word.PAD, 40 - word.PAD)
    canvas.alpha_composite(layer if alpha > 0.999 else captions.fade(layer, alpha), (0, top))
