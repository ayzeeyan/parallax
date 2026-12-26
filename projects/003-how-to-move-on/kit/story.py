"""One clock for picture, sound and type. Pure functions of film time, so every shot sees the same machine.

75 bpm, a beat is 24 frames. Only NumPy, so Blender, the score and the captions can all import it.
"""

import numpy as np

BEAT = 0.8
CLOSE_EYE, CLOSE_DOOR, SETTLE_SONG = 3.35, 6.15, 8.65  # each habit ends just after it is named
ROLL = 10.55  # the last percent begins
HEY = 12.8
CREEP, THUMP, FALL = 16.1, 17.85, 18.4  # it tries, the heart gives one beat, everything goes
EYE_OPENS, OUCH, BURST = 19.32, 19.92, 20.5
ZERO = 22.8
STRAGGLER = 23.15  # one message was still in there
LID, REACH, TAP, SEEN = 25.6, 25.8, 26.65, 27.25
END = 28.0
ENDING = "film"  # shots.py sets this. "wrong-chat" and "quiet" are the endings that lost, kept as previews


def ease(x):
    x = min(1.0, max(0.0, x))
    return x * x * x * (x * (6 * x - 15) + 10)


def span(t, a, b):
    return min(1.0, max(0.0, (t - a) / (b - a)))


def ring(t, start, freq, decay):
    """A damped swing that starts at 1 when something is struck."""
    s = t - start
    return 0.0 if s < 0 else float(np.exp(-s * decay) * np.cos(2 * np.pi * freq * s))


def count(t):
    """Percent moved on. 99.45 when the message lands, 99.88 at the bravest, then all the way down."""
    if t < HEY:
        settle = 0.045 * np.sin(2 * np.pi * 5.0 * t) * np.exp(-6 * t)  # the last drum has only just arrived
        return 99 + settle + 0.45 * ease(span(t, ROLL, HEY + 0.35)) / ease(span(HEY, ROLL, HEY + 0.35))
    if t < FALL:
        up = 0.43 * (0.62 * ease(span(t, CREEP, CREEP + 0.75)) + 0.38 * ease(span(t, CREEP + 0.85, CREEP + 1.45)))
        shiver = 0.012 * np.sin(2 * np.pi * 9 * t) * span(t, CREEP + 0.3, CREEP + 1.2) * (1 - span(t, CREEP + 1.45, CREEP + 1.6))
        return 99.45 + up + shiver - 0.10 * ease(span(t, THUMP, THUMP + 0.12)) * (1 - 0.3 * span(t, THUMP + 0.12, FALL))
    s = span(t, FALL, ZERO)
    if ENDING == "quiet":  # it simply agrees, politely, one percent at a time
        return 99.81 * (1 - s)
    v = 99.81 * (1 - (0.55 * s**1.9 + 0.45 * ease(s)))
    return v + 0.22 * ring(t, ZERO, 3.2, 6.0) * np.sin(min(1, (t - ZERO) * 12) * np.pi / 2) if t >= ZERO else v


def drums(t):
    """Turns of the units, tens and hundreds drums in digits, with an odometer's carry."""
    v = count(t)
    lift = lambda x: max(0.0, (x % 10) - 9) if x > 0 else 0.0  # noqa: E731
    tens = np.floor(v / 10) + lift(v) if v > 0 else 0.0
    return v, tens, np.floor(tens / 10) + lift(tens) if tens > 0 else 0.0


def eye(t):
    """Iris opening, 1 open and 0 shut."""
    if ENDING == "quiet" and t > EYE_OPENS:
        return ease(span(t, 20.7, 21.9))
    if t < EYE_OPENS:
        s = span(t, CLOSE_EYE, CLOSE_EYE + 0.55)
        peek = 0.16 * np.sin(np.pi * span(t, CLOSE_EYE + 0.62, CLOSE_EYE + 1.12)) ** 2  # one last look
        return 1 - ease(s) + peek
    return min(1.0, 1 - 0.95 * np.exp(-(t - EYE_OPENS) * 26) + 0.10 * ring(t, EYE_OPENS + 0.08, 6, 7) - 0.0)


def door(t):
    """Archive shutter, 0 up and 1 down. It bounces once."""
    s = span(t, CLOSE_DOOR, CLOSE_DOOR + 0.30)
    if ENDING == "quiet" and t > FALL:
        return 1 - ease(span(t, 21.2, 22.6))
    return s * s - 0.05 * np.sin(np.pi * span(t, CLOSE_DOOR + 0.30, CLOSE_DOOR + 0.44)) if t < BURST else 1.0


def belt(t):
    """How far the old messages have scrolled, in centimetres. They slow down, then stop."""
    x = min(t, CLOSE_DOOR)
    return 2.3 * x - 1.15 * max(0.0, x - 5.2) ** 2


def needle(t):
    """-1 is OUCH, 1 is JUST A SONG."""
    if ENDING == "quiet" and t > OUCH:
        return 0.88 - 1.8 * ease(span(t, 21.0, 22.4))
    if t < OUCH:
        v = -0.92 + 0.10 * np.sin(5.1 * t) * np.exp(-0.2 * t) * (1 - span(t, SETTLE_SONG, SETTLE_SONG + 0.3))
        return v + 1.80 * ease(span(t, SETTLE_SONG, SETTLE_SONG + 0.95)) + 0.07 * ring(t, SETTLE_SONG + 0.9, 3.0, 4.0) * span(t, SETTLE_SONG + 0.8, SETTLE_SONG + 1.0)
    return max(-1.12, 0.88 - 2.0 * min(1.0, (t - OUCH) / 0.10) ** 2) + 0.14 * abs(ring(t, OUCH + 0.1, 9, 6))


def spin(t, speed, back=-7.0):
    """Angle of a running part: steady, dead still from HEY, a crawl while it tries, then violently backwards."""
    a = speed * min(t, HEY)
    a += 0.35 * speed * 1.45 * ease(span(t, CREEP, CREEP + 1.45))
    s = max(0.0, min(t, ZERO + 0.5) - FALL)
    run = ZERO + 0.5 - FALL
    return a + back * speed * run * (span(s, 0, run) ** 2 * (3 - 2 * span(s, 0, run))) * 0.8


def heart(t):
    """Glow of the core. It fades with every habit, and it is never quite nothing."""
    if t < FALL:
        level = 0.30 - 0.06 * ease(span(t, 3.4, 3.9)) - 0.07 * ease(span(t, 6.2, 6.6)) - 0.08 * ease(span(t, 9.0, 9.8)) - 0.05 * ease(span(t, ROLL, HEY))
        pulse = 0.05 * np.maximum(0, np.sin(2 * np.pi * t / 1.6)) ** 8 * (t < HEY)
        s = t - THUMP
        return level + pulse + (0.75 * min(1, s / 0.05) * np.exp(-s * 6) if s > 0 else 0)
    beat = (t - FALL) / (0.4 if t < ZERO else 0.8) % 1
    thud = np.exp(-beat * 5) + 0.6 * np.exp(-max(0, beat - 0.28) * 7) * (beat > 0.28)
    return min(1.0, (t - FALL) / 0.12) * (0.62 + 0.42 * thud)


def lamp(t, done, lost):
    """Amber when a habit is behind you."""
    on = ease(span(t, done, done + 0.12))
    if t > lost:
        on *= 0.5 * (np.sin(53 * t) > 0.1) * (1 - span(t, lost + 0.25, lost + 0.7))
    return float(on)


def alarm(t):
    """Ruby light in the room, 0 to 1."""
    if t < FALL or ENDING == "quiet":
        return 0.0
    return min(1, (t - FALL) / 0.15) * (0.55 + 0.45 * np.cos(2 * np.pi * 2.5 * (t - FALL))) * (1 - 0.65 * ease(span(t, ZERO - 0.2, ZERO + 0.6)))


def sign(t):
    """Degrees the nameplate has dropped. One screw lets go and it lands on the counter's frame."""
    s = t - FALL - 0.28
    if s < 0 or ENDING == "quiet":
        return 0.0
    fall = min(1.0, (s / 0.16) ** 2)
    return -9.0 * fall + 4.2 * abs(np.sin(2 * np.pi * 1.9 * max(0, s - 0.16))) * np.exp(-max(0, s - 0.16) * 3.2) * (s > 0.16)


def shake(t):
    """Offset x, y, z and roll in degrees."""
    if t < FALL or ENDING == "quiet":
        return 0.0, 0.0, 0.0, 0.0
    k = min(1, (t - FALL) / 0.6) * (1 - ease(span(t, ZERO - 0.5, ZERO + 0.25)))
    hop = max(0.0, np.sin(2 * np.pi * 3.75 * (t - FALL))) * 0.80 * k
    stop = 0.35 * ring(t, ZERO, 5, 8)
    return 0.22 * k * np.sin(61 * t), hop, 0.15 * k * np.sin(47 * t + 1), 1.5 * k * np.sin(2 * np.pi * 1.9 * (t - FALL)) + stop


def lid(t):
    if ENDING == "wrong-chat":
        return 0.0
    return ease(span(t, LID, LID + 0.16)) * (1 - ease(span(t, TAP + 0.62, TAP + 0.74)))


def finger(t):
    """0 hidden, 1 touching the screen. It arrives, thinks about it for a moment, and does it anyway."""
    if ENDING == "wrong-chat":
        return 0.0
    out = 0.86 * ease(span(t, REACH, REACH + 0.34)) - 0.05 * ease(span(t, REACH + 0.45, TAP - 0.09)) + 0.19 * ease(span(t, TAP - 0.09, TAP))
    return out * (1 - ease(span(t, TAP + 0.18, TAP + 0.60)))


def screen(t):
    """Layer of the phone picture. 0 asleep, 1-3 the card arrives, 4 replied, 5 seen."""
    if t < HEY:
        return 0.0
    if t < TAP + 0.02:
        return 3 * span(t, HEY, HEY + 0.13)
    if ENDING == "wrong-chat":
        return 6.0
    return 4.0 if t < SEEN else 4 + span(t, SEEN, SEEN + 0.07)
