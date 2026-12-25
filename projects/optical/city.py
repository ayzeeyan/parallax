"""An original dusk city in scene-linear light: hazy layers, lit floors and rippled water."""

import numpy as np

W, H = 1600, 1200
SHORE = 0.105  # waterline, as a fraction of the height from the bottom
SUN = (0.585, 0.345)


def smooth_noise(rng, w, h, cells_x, cells_y, octaves=4):
    out, amp = np.zeros((h, w), np.float32), 1.0
    for _ in range(octaves):
        grid = rng.random((cells_y + 2, cells_x + 2))
        y, x = np.linspace(0, cells_y, h), np.linspace(0, cells_x, w)
        j, i = y.astype(int), x.astype(int)
        fy, fx = (y - j)[:, None], (x - i)[None]
        fy, fx = fy * fy * (3 - 2 * fy), fx * fx * (3 - 2 * fx)
        a = grid[j][:, i] * (1 - fx) + grid[j][:, i + 1] * fx
        b = grid[j + 1][:, i] * (1 - fx) + grid[j + 1][:, i + 1] * fx
        out += amp * (a * (1 - fy) + b * fy)
        amp, cells_x, cells_y = amp / 2, cells_x * 2, cells_y * 2
    return out / 2


def draw(seed):
    rng = np.random.default_rng(seed)
    v = 1 - (np.arange(H, dtype=np.float32) + 0.5)[:, None] / H
    u = ((np.arange(W, dtype=np.float32) + 0.5) / W)[None]
    stops = [0.12, 0.27, 0.40, 0.56, 0.78, 1.0]
    ramp = np.array(
        [(2.3, 0.62, 0.10), (1.75, 0.50, 0.11), (0.95, 0.32, 0.14), (0.30, 0.19, 0.19), (0.065, 0.13, 0.19), (0.016, 0.06, 0.105)]
    )
    img = np.stack([np.interp(v, stops, ramp[:, i]) for i in range(3)], -1) * np.ones((1, W, 1))
    d = np.hypot((u - SUN[0]) * W / H, v - SUN[1])
    img += np.exp(-d / 0.10)[..., None] * np.array([2.0, 0.62, 0.10])
    # Long cloud banks, lit from below.
    cloud = smooth_noise(rng, W, H, 3, 26)
    lit = np.clip((cloud - 0.50) * 4.2, 0, 1) * np.clip((v - 0.34) * 5, 0, 1) * np.clip((1.02 - v) * 2.4, 0, 1)
    glow = np.array([1.25, 0.36, 0.16]) * np.exp(-np.abs(v - 0.38) / 0.22)[..., None] + np.array([0.02, 0.028, 0.045])
    img = img * (1 - 0.55 * lit[..., None]) + glow * lit[..., None]
    disk = np.clip((0.066 - d) * H / 2, 0, 1)[..., None]
    img = img * (1 - disk) + np.array([15, 6.0, 1.5]) * disk

    haze = np.array([1.15, 0.33, 0.12])
    # Distance haze, height range, building width, lit fraction, window pitch.
    for far, low, high, width, share, pitch in (
        (0.50, 0.20, 0.36, 0.030, 0.00, (6, 7)),
        (0.25, 0.18, 0.45, 0.038, 0.12, (6, 7)),
        (0.085, 0.16, 0.50, 0.050, 0.26, (7, 9)),
        (0.012, 0.13, 0.31, 0.066, 0.40, (9, 11)),
    ):
        x = -0.02
        while x < 1.0:
            wide = width * rng.uniform(0.6, 1.35)
            top = low + (high - low) * rng.beta(1.6, 2.4)
            near_sun = abs(x + wide / 2 - SUN[0]) < 0.085
            if near_sun:
                top = min(top, 0.30 if far > 0.3 else 0.235)
            landmark = far == 0.085 and abs(x - 0.25) < 0.026
            if landmark:
                top, wide = 0.66, 0.052
            tone = haze * far + np.array([0.007, 0.011, 0.016]) * (1 - far)
            steps = [(0.0, 1.0, top)]
            if landmark or rng.random() < 0.45:
                steps += [(0.16, 0.84, top + 0.022), (0.32, 0.68, top + 0.042)]
            if landmark or rng.random() < 0.22:
                steps.append((0.485, 0.515, top + (0.125 if landmark else 0.075)))
            for a, b, t in steps:
                x0, x1 = int((x + wide * a) * W), int(np.ceil((x + wide * b) * W))
                y0, y1 = int((1 - t) * H), int((1 - SHORE) * H)
                x0c, x1c = max(x0, 0), min(x1, W)
                if x1c <= x0c:
                    continue
                # Warm rim on the side that faces the sun, and haze pooling at street level.
                rows = np.linspace(0, 1, y1 - y0)[:, None, None]
                body = tone * (1 - 0.35 * rows) + haze * (0.05 + 0.32 * far) * rows**2
                img[y0:y1, x0c:x1c] = body
                edge = x1c - 2 if x < SUN[0] else x0c
                if x1c - x0c > 8:
                    img[y0:y1, edge : edge + 2] += np.array([0.50, 0.15, 0.045]) * (0.25 + far)
            if share:
                x0, x1 = int(x * W) + 4, int((x + wide) * W) - 5
                px, py = pitch
                size = (max(py - 4, 2), max(px - 3, 2))
                for yy in range(int((1 - top) * H) + 7, int((1 - SHORE) * H) - 5, py):
                    floor = share * rng.choice([0.25, 1.0, 2.3], p=[0.35, 0.5, 0.15])
                    for xx in range(x0, x1, px):
                        if 0 <= xx < W - 8 and rng.random() < floor:
                            cool = rng.random() < 0.13
                            color = np.array([0.75, 1.9, 2.3] if cool else [3.6, 1.55, 0.42])
                            img[yy : yy + size[0], xx : xx + size[1]] = color * rng.uniform(0.18, 1.35) * (1 - 0.6 * far)
            if landmark:
                y = int((1 - top - 0.125) * H)
                xm = int((x + wide / 2) * W)
                img[y - 3 : y + 2, xm - 2 : xm + 3] = (9, 0.6, 0.25)
            x += wide + rng.uniform(-0.006, 0.006)
    # Promenade lights, then water that mirrors everything with stretched ripples.
    shore = int((1 - SHORE) * H)
    for x in range(10, W - 10, 26):
        img[shore - 7 : shore - 3, x : x + 4] = np.array([9, 4.2, 1.2]) * rng.uniform(0.5, 1.3)
    depth = H - shore
    ripple = smooth_noise(rng, W, depth, 26, 42, 3) - 1.0
    y = np.arange(depth)[:, None]
    from_top = np.clip((shore - 2 - y * 1.55 + ripple * (6 + y * 0.42)).astype(int), 0, shore - 1)
    sway = np.clip(np.arange(W)[None] + (ripple * (2 + y * 0.10)).astype(int), 0, W - 1)
    mirror = img[from_top, sway]
    blur = 9  # vertical smear, as on moving water
    padded = np.concatenate([np.repeat(mirror[:1], blur, 0), mirror, np.repeat(mirror[-1:], blur, 0)])
    total = np.cumsum(np.concatenate([np.zeros((1, W, 3)), padded]), 0)
    mirror = (total[2 * blur :] - total[: -2 * blur])[:depth] / (2 * blur)
    fade = np.linspace(0.42, 0.14, depth)[:, None, None]
    img[shore:] = mirror * fade * np.array([0.92, 0.95, 1.0]) + np.array([0.004, 0.010, 0.016])
    return img.astype(np.float32)


def lights(seed):
    """Loose points on black: what a far city becomes deep inside the closed lens."""
    rng = np.random.default_rng(seed + 1)
    img = np.zeros((H, W, 3), np.float32) + np.array([0.004, 0.007, 0.010], np.float32)
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    for _ in range(620):
        cx, cy, r = rng.uniform(0, W), rng.uniform(0, H), rng.uniform(4, 10)
        tone = [(3.4, 1.35, 0.28), (3.0, 0.75, 0.16), (0.30, 1.5, 2.1)][rng.choice(3, p=[0.52, 0.22, 0.26])]
        x0, x1, y0, y1 = int(max(cx - 24, 0)), int(cx + 25), int(max(cy - 24, 0)), int(cy + 25)
        d = np.hypot(x[y0:y1, x0:x1] - cx, y[y0:y1, x0:x1] - cy)
        img[y0:y1, x0:x1] += np.clip(r - d, 0, 1)[..., None] * np.array(tone) * rng.uniform(0.35, 1.5)
    return img.astype(np.float32)
