"""Sequential aspheric ray tracer for the module's lens prescription (mm).

Light travels toward +z. The stop is the front vertex of the first element.
Surface rows are: thickness to next vertex, index after surface, semi-aperture,
curvature, conic, then normalized even-asphere terms r^4 to r^10 (sag in mm at the
semi-aperture). design_lens.py produced PRESCRIPTION from a rough starting form.
"""
import json
from pathlib import Path

import numpy as np

STORE = Path(__file__).with_name("prescription.json")


def load():
    return json.loads(STORE.read_text(encoding="utf8"))


def sag(row, r):
    """Surface height and slope at radius r."""
    _, _, semi, c, k, *poly = row
    root = np.sqrt(np.maximum(1 - (1 + k) * c * c * r * r, 0.02))
    z, dz = c * r * r / (1 + root), c * r / root
    u = r / semi
    for i, a in enumerate(poly):
        p = 2 * i + 4
        z = z + a * u**p
        dz = dz + a * p * u**(p - 1) / semi
    return z, dz


def trace(rows, origin, direction):
    """Return the (surface, ray, xyz) hit points in assembled lens coordinates."""
    p, d = origin.astype(float), direction / np.linalg.norm(direction, axis=1, keepdims=True)
    n0, vertex, hits = 1.0, 0.0, []
    for row in rows:
        t = (vertex - p[:, 2]) / d[:, 2]
        for _ in range(9):
            q = p + d * t[:, None]
            r = np.hypot(q[:, 0], q[:, 1])
            z, dz = sag(row, r)
            slope = dz / np.maximum(r, 1e-9)
            normal = np.stack([-slope * q[:, 0], -slope * q[:, 1], np.ones(len(q))], 1)
            t = t - np.clip((q[:, 2] - vertex - z) / np.sum(d * normal, 1), -1, 1)
        p = p + d * t[:, None]
        hits.append(p.copy())
        normal /= np.linalg.norm(normal, axis=1, keepdims=True)
        mu = n0 / row[1]
        cosi = np.sum(d * normal, 1)
        inside = np.maximum(1 - mu * mu * (1 - cosi * cosi), 1e-4)
        d = mu * d + (np.sqrt(inside) - mu * cosi)[:, None] * normal
        d /= np.linalg.norm(d, axis=1, keepdims=True)
        n0 = row[1]
        vertex += row[0]
    t = (vertex - p[:, 2]) / d[:, 2]
    hits.append(p + d * t[:, None])
    return np.array(hits)


def pupil(rings=((0, 1), (0.5, 6), (0.95, 10))):
    return np.array([[r * np.cos(6.28318 * i / n), r * np.sin(6.28318 * i / n)]
                     for r, n in rings for i in range(n)])


def field(tan_x, tan_y, stop, points, start=-3.0):
    """A parallel bundle from one distant point, filling the entrance pupil."""
    slope = np.array([tan_x, tan_y])
    xy = points * stop + slope * start
    origin = np.column_stack([xy, np.full(len(xy), start)])
    return origin, np.tile([tan_x, tan_y, 1.0], (len(xy), 1))
