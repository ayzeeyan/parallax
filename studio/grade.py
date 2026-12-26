"""The Parallax look as one small 3D LUT: deeper blue-black shadows, slightly warm highlights, firm midtones.

Applied once to finished display frames at 16 bits, before captions. Subtle on purpose, so it cannot band or clip.
"""

import numpy as np

LUMA = np.array([0.2126, 0.7152, 0.0722])


def look(c, contrast=0.16, cool=0.012, warm=0.012, colour=1.07):
    """Display sRGB 0..1 in and out."""
    c = np.clip(np.asarray(c, float), 0, 1)
    y = (c @ LUMA)[..., None]
    pivot = 0.36
    curved = np.where(y < pivot, pivot * (y / pivot) ** (1 + contrast), 1 - (1 - pivot) * ((1 - y) / (1 - pivot)) ** (1 + contrast * 0.55))
    c = c * curved / np.maximum(y, 1e-6)
    peak = c.max(-1, keepdims=True)  # ease back towards grey instead of clipping one channel
    over = np.clip((peak - 0.985) / np.maximum(peak - curved, 1e-6), 0, 1)
    c = c + (curved - c) * over
    low = np.clip(1 - curved / 0.30, 0, 1) ** 1.5 * np.clip(curved / 0.05, 0, 1)
    high = np.clip((curved - 0.55) / 0.35, 0, 1) * np.clip((1 - curved) / 0.10, 0, 1)
    c = c + cool * low * np.array([-0.9, 0.05, 1.0]) + warm * high * np.array([1.0, 0.15, -1.1])
    spread = c.max(-1, keepdims=True) - c.min(-1, keepdims=True)
    y = (c @ LUMA)[..., None]
    return np.clip(y + (c - y) * (1 + (colour - 1) * np.clip(1 - spread / 0.7, 0, 1)), 0, 1)


def cube(path, n=49, **kw):
    """Write the look as an Adobe .cube file for FFmpeg or any editor."""
    g = np.linspace(0, 1, n)
    b, gr, r = np.meshgrid(g, g, g, indexing="ij")
    out = look(np.stack([r, gr, b], -1), **kw).reshape(-1, 3)
    path.parent.mkdir(parents=True, exist_ok=True)
    rows = "\n".join("%.6f %.6f %.6f" % tuple(v) for v in out)
    path.write_text(f'TITLE "Parallax"\nLUT_3D_SIZE {n}\n{rows}\n', encoding="ascii")
    return path
