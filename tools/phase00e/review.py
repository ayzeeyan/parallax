"""Temporal stability review of finished frame folders. Runs on the CPU and reads only.

python tools/phase00e/review.py clips BEFORE AFTER OUT        side-by-side clips and full-size crops
python tools/phase00e/review.py score REFERENCE A [B ...]     flicker against a converged render

Subtracting a converged render of the same frames removes every intended change of light, camera and
object. Whatever still changes from one frame to the next is flicker, in 8-bit display levels.
Film grain is the same function of frame and pixel in every folder, so it cancels as well.
"""

import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from studio.core import executable  # noqa: E402

# name, first frame, last frame, x, y of a 540x960 window in the 1080x1920 picture
SHOTS = [
    ("1 opening", 24, 44, 270, 900),
    ("2 glass and copper", 75, 110, 270, 500),
    ("3 traced light", 135, 170, 270, 700),
    ("4 gold wires", 230, 260, 0, 330),
    ("5 picture", 285, 310, 0, 700),
    ("6 fast glass", 335, 365, 270, 300),
    ("7 closing ring", 366, 392, 420, 200),
]


def frame(folder, n, size=None):
    a = cv2.imread(str(Path(folder) / f"{n:06}.png"), cv2.IMREAD_UNCHANGED)
    if a is None:
        raise SystemExit(f"Missing frame {n} in {folder}")
    if size and a.shape[1] != size[0]:
        a = cv2.resize(a, size, interpolation=cv2.INTER_LANCZOS4)
    return a


def label(a, text):
    cv2.putText(a, text, (20, 44), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 0), 5, cv2.LINE_AA)
    cv2.putText(a, text, (20, 44), cv2.FONT_HERSHEY_SIMPLEX, 1, (235, 235, 235), 2, cv2.LINE_AA)


def encoder(path, w, h, fps=30):
    args = [executable("ffmpeg"), "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{w}x{h}"]
    args += ["-r", str(fps), "-i", "-", "-c:v", "libx264", "-crf", "13", "-preset", "slow", "-pix_fmt", "yuv420p"]
    return subprocess.Popen([*args, "-movflags", "+faststart", str(path)], stdin=subprocess.PIPE)


def pair(before, after, n, x=None, y=None):
    out = []
    for folder, name in ((before, "Before"), (after, "After")):
        a = (frame(folder, n, (1080, 1920)) / 257 + 0.5).astype(np.uint8)
        a = a[y : y + 960, x : x + 540] if x is not None else a
        a = np.ascontiguousarray(a)
        label(a, name)
        out.append(a)
    return np.hstack(out)


def clips(before, after, out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    full = encoder(out / "side-by-side.mp4", 2160, 1920)
    for n in range(1, 421):
        full.stdin.write(pair(before, after, n).tobytes())
    full.stdin.close()
    slow = encoder(out / "crops-quarter-speed.mp4", 1080, 960)
    for name, a, b, x, y in SHOTS:
        for n in range(a, b + 1):
            view = pair(before, after, n, x, y)
            label(view[900:], name)
            for _ in range(4):
                slow.stdin.write(view.tobytes())
        middle = (a + b) // 2
        rows = [pair(before, after, middle + k, x, y)[200:700] for k in range(3)]
        cv2.imwrite(str(out / f"crop-{name.replace(' ', '-')}.png"), np.vstack(rows))
    slow.stdin.close()
    if full.wait() or slow.wait():
        raise SystemExit("Encoding failed")
    print(out)


def score(reference, folders):
    numbers = sorted(int(p.stem) for p in Path(reference).glob("[0-9]*.png") if p.stem.isdigit())
    pairs = [n for n in numbers if n + 1 in numbers]
    size = frame(reference, numbers[0]).shape[1::-1]
    for folder in folders:
        rows = {}
        for n in pairs:
            e = [
                cv2.GaussianBlur((frame(folder, k, size).astype(np.float32) - frame(reference, k)) / 257, (0, 0), 1.5)
                for k in (n, n + 1)
            ]
            rows[n] = np.abs(e[1] - e[0]).mean(2)
        print(f"{folder}\n  flicker {np.mean([r.mean() for r in rows.values()]):.2f}", end="")
        print(f"  worst 1% {np.mean([np.percentile(r, 99) for r in rows.values()]):.1f}")
        print("  " + "  ".join(f"{n}:{r.mean():.2f}" for n, r in rows.items()))


if __name__ == "__main__":
    if sys.argv[1] == "clips":
        clips(*sys.argv[2:5])
    else:
        score(sys.argv[2], sys.argv[3:])
