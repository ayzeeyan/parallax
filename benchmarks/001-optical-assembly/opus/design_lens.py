"""Offline optimizer for the lens shapes. Run with Blender's bundled Python (NumPy).

blender -b --factory-startup --python benchmarks/001-optical-assembly/opus/design_lens.py
Damped least squares on ray spots, image height and manufacturable thicknesses.
"""

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import optics  # noqa: E402

STOP, FOCAL = 1.65, 6.6
SEED = int(sys.argv[-1]) if sys.argv[-1].isdigit() else 0
A, B = 1.544, 1.661  # low and high index moulded resins
# thickness, index, semi-aperture, curvature, conic, r4..r10
START = [
    [0.95, A, 1.85, 0.36, 0, 0, 0, 0, 0],
    [0.10, 1, 1.85, 0.04, 0, 0, 0, 0, 0],
    [0.34, B, 1.80, 0.08, 0, 0, 0, 0, 0],
    [0.52, 1, 1.75, 0.22, 0, 0, 0, 0, 0],
    [0.55, A, 1.95, 0.03, 0, 0, 0, 0, 0],
    [0.45, 1, 2.10, -0.02, 0, 0, 0, 0, 0],
    [0.45, B, 2.30, -0.06, 0, 0, 0, 0, 0],
    [0.42, 1, 2.65, -0.04, 0, 0, 0, 0, 0],
    [0.80, A, 3.35, 0.12, 0, -0.1, 0, 0, 0],
    [0.90, 1, 3.75, -0.10, 0, 0, 0, 0, 0],
    [0.62, A, 4.45, -0.12, 0, 0.1, 0, 0, 0],
    [0.35, 1, 4.85, 0.22, 0, -0.5, 0, 0, 0],
    [0.21, 1.517, 5.3, 0, 0, 0, 0, 0, 0],
    [0.75, 1, 5.3, 0, 0, 0, 0, 0, 0],
]
CURVED = 12
FIELDS = np.tan(np.radians([0, 9, 17, 25, 32, 37.5]))
POINTS = optics.pupil(((0, 1), (0.35, 6), (0.7, 8), (1, 12)))


def unpack(x):
    rows = [list(r) for r in START]
    n = 0
    for i in range(CURVED):
        rows[i][3], rows[i][4] = x[n] * 0.1, x[n + 1]
        rows[i][5:9] = x[n + 2 : n + 6] * 0.1
        n += 6
    for i in range(CURVED + 2):
        if i != 12:
            rows[i][0] = x[n]
            n += 1
    return rows


def pack(rows):
    x = []
    for r in rows[:CURVED]:
        x += [r[3] / 0.1, r[4], *[a / 0.1 for a in r[5:9]]]
    return np.array(x + [rows[i][0] for i in range(CURVED + 2) if i != 12])


def residual(x, start, limit):
    rows, out = unpack(x), []
    u = np.linspace(0, 1, 9)
    for tan in FIELDS[:limit]:
        o, d = optics.field(0, tan, STOP, POINTS * [1, 1 - 0.3 * tan])  # edge vignetting
        hits = optics.trace(rows, o, d)
        end = hits[-1][:, :2]
        out.append((end - end.mean(0)).ravel() / 0.01 / len(end) ** 0.5)
        out.append([(end[0, 1] - FOCAL * tan) / 0.2])
        # Light must stay within each clear aperture.
        for row, h in zip(rows, hits):
            over = np.hypot(h[:, 0], h[:, 1]).max() - row[2] * 0.97
            out.append([max(over, 0) / 0.03])
    for i in range(CURVED):
        z0, _ = optics.sag(rows[i], u * rows[i][2])
        z1, slope = optics.sag(rows[i + 1], u * rows[i][2])
        gap = rows[i][0] + z1 - z0
        low = 0.24 if i % 2 == 0 else 0.05
        out.append(np.maximum(low - gap, 0) / 0.01)
        out.append(np.maximum(gap - 1.35, 0) / 0.03)
        _, slope = optics.sag(rows[i], u * rows[i][2])
        out.append(np.maximum(np.abs(slope) - 1.15, 0) / 0.04)
    out.append([max(sum(r[0] for r in rows) - 8.0, 0) / 0.03])
    out.append(np.maximum(0.3 - np.array([rows[11][0], rows[13][0]]), 0) / 0.01)
    out.append((x - start) * 0.004)
    return np.nan_to_num(np.concatenate([np.ravel(a) for a in out]), nan=99, posinf=99, neginf=-99)


def solve(x, start, limit, steps):
    stall, damp, r = 0, 1.0, residual(x, start, limit)
    for _ in range(steps):
        jac = np.empty((len(r), len(x)))
        for i in range(len(x)):
            y = x.copy()
            y[i] += 1e-5
            jac[:, i] = (residual(y, start, limit) - r) / 1e-5
        jac = np.clip(np.nan_to_num(jac), -1e5, 1e5)
        gram, grad = jac.T @ jac, jac.T @ r
        for _ in range(9):
            y = x - np.linalg.solve(gram + damp * np.diag(np.diag(gram) + 0.002), grad)
            s = residual(y, start, limit)
            if s @ s < r @ r:
                gain = 1 - (s @ s) / (r @ r)
                x, r, damp = y, s, max(damp * 0.25, 1e-9)
                break
            damp *= 4
        else:
            break
        stall = stall + 1 if gain < 1e-3 else 0
        if stall > 6:
            break
    print("fields", limit, "merit", r @ r, flush=True)
    return x, r @ r


def main():
    start = pack(START)
    # Several perturbed starting forms can run side by side. Seed 0 is unperturbed.
    noise = np.random.default_rng(SEED).normal(size=len(start)) * (SEED > 0)
    x = start + noise * np.where(np.abs(start) > 0.2, 0.15 * np.abs(start), 0.12)
    for limit in range(1, len(FIELDS) + 1):
        x, merit = solve(x, start, limit, 40 if limit < 6 else 250)
    rows = unpack(x)
    for tan in FIELDS:
        o, d = optics.field(0, tan, STOP, POINTS * [1, 1 - 0.3 * tan])
        end = optics.trace(rows, o, d)[-1][:, :2]
        rms = np.sqrt(((end - end.mean(0)) ** 2).sum(1).mean())
        print(f"{np.degrees(np.arctan(tan)):5.1f} deg  y={end[0, 1]:.3f} mm  rms spot={rms * 1000:.1f} um")
    for r in rows:
        print([round(float(v), 4) for v in r])
    if merit > 10:
        raise RuntimeError("Did not converge. Keeping the existing prescription.")
    data = dict(stop=STOP, seed=SEED, merit=float(merit), surfaces=[[round(float(v), 7) for v in r] for r in rows])
    target = optics.STORE.with_name(f"prescription-{SEED}.json") if SEED else optics.STORE
    target.write_text(json.dumps(data, indent=1) + "\n", encoding="utf8")


main()
