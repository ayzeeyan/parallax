"""The projected scene: an original dusk skyline, drawn in linear light with NumPy."""
import bpy
import numpy as np

RADII = (0, 0.0045, 0.010, 0.019, 0.032, 0.050, 0.074, 0.105)


def skyline(seed, w=1200, h=900):
    rng = np.random.default_rng(seed)
    v, u = np.mgrid[0:h, 0:w]
    v, u = 1 - v / h, u / w
    stops = [0, .22, .34, .5, .72, 1]
    ramp = [(1.9, .50, .07), (1.9, .50, .07), (1.15, .30, .09),
            (.36, .17, .15), (.05, .13, .17), (.012, .055, .085)]
    img = np.stack([np.interp(v, stops, [c[i] for c in ramp]) for i in range(3)], -1)
    # Low sun with a soft atmospheric glow.
    d = np.hypot((u - .60) * w / h, v - .43)
    img += np.exp(-d / .12)[..., None] * np.array([1.6, .48, .08])
    img = np.where((d < .088)[..., None], np.array([13, 5.2, 1.15]), img)
    for y in (.52, .585, .62, .70):  # thin cloud bars
        band = np.exp(-((v - y - .006 * np.sin(u * 9 + y * 40)) / .006)**2)
        band *= np.clip(np.sin(u * 5 + y * 71) * 1.4, 0, 1)
        img += band[..., None] * np.array([.62, .2, .07]) * (1.15 - y)

    def block(x0, x1, top, color):
        a, b, t = int(x0 * w), int(x1 * w), int((1 - top) * h)
        img[max(t, 0):, max(a, 0):b] = color
        return a, b, t

    for color, low, high, step, lit in [
        ((.47, .125, .045), .30, .47, .040, 0),
        ((.12, .045, .034), .25, .56, .058, .10),
        ((.006, .010, .013), .14, .44, .092, .30),
    ]:
        x = -.02
        while x < 1:
            width = step * rng.uniform(.65, 1.4)
            top = rng.uniform(low, high)
            if abs(x + width / 2 - .60) < .10:
                top = min(top, .36 if lit < .2 else .27)  # keep the sun readable
            if lit > .2 and abs(x - .22) < .05:
                top = .69
            a, b, t = block(x, x + width, top, color)
            style = rng.integers(4)
            if style == 0:
                block(x + width * .25, x + width * .75, top + .035, color)
            if style == 1 or top > .6:
                block(x + width * .47, x + width * .53, top + .10, color)
                block(x + width * .3, x + width * .7, top + .018, color)
            if lit:
                px, py = (13, 17) if lit > .2 else (9, 12)
                for yy in range(t + 10, h - 8, py):
                    for xx in range(a + 7, b - 8, px):
                        if rng.random() < lit:
                            tone = np.array([3.4, 1.35, .33] if rng.random() < .86 else [.7, 1.9, 2.0])
                            size = (8, 6) if lit > .2 else (4, 3)
                            if 0 <= xx < w - 8:
                                img[yy:yy + size[0], xx:xx + size[1]] = tone * rng.uniform(.25, 1.5)
            x += width + rng.uniform(-.004, .012)
    for _ in range(60):  # street lights
        x, y = rng.uniform(0, w - 8), h - rng.uniform(6, 95)
        img[int(y):int(y) + 7, int(x):int(x) + 7] = np.array([12, 4.6, 1.0]) * rng.uniform(.4, 1.3)
    return img.astype(np.float32)


def defocus(img, radius):
    if not radius:
        return img
    h, w, _ = img.shape
    r = radius * w
    pad = int(r) + 2
    big = np.pad(img, ((pad, pad), (pad, pad), (0, 0)), mode='edge')
    H, W = big.shape[:2]
    y, x = np.minimum(np.arange(H), H - np.arange(H))[:, None], np.minimum(np.arange(W), W - np.arange(W))
    rr = np.hypot(x, y)
    disc = np.clip(r + .5 - rr, 0, 1) * (.82 + .30 * (rr / r)**4)  # faint bright rim
    kernel = np.fft.rfft2(disc / disc.sum())
    out = np.stack([np.fft.irfft2(np.fft.rfft2(big[..., i]) * kernel, (H, W)) for i in range(3)], -1)
    return np.maximum(out[pad:-pad, pad:-pad], 0).astype(np.float32)


def levels(seed):
    """Images ordered from sharp to fully defocused, plus the sharp array."""
    base, images = skyline(seed), []
    for i, radius in enumerate(RADII):
        a = defocus(base, radius)
        if i > 2:
            a = (a[::2, ::2] + a[1::2, ::2] + a[::2, 1::2] + a[1::2, 1::2]) / 4
        h, w, _ = a.shape
        im = bpy.data.images.new(f"Projected scene {i}", w, h, float_buffer=True)
        im.colorspace_settings.name = 'Linear Rec.709'
        rgba = np.ones((h, w, 4), np.float32)
        rgba[..., :3] = a[::-1]
        im.pixels.foreach_set(rgba.ravel())
        im.update()
        im.pack()
        images.append(im)
    return images, base
