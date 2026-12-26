"""Frame-to-frame measurements of the cut. python post/check_motion.py [film|draft-film]

Lists jumps that are not cuts, held frames, brightness steps, and fine flicker in the calmest second of each shot.
Numbers point at places to look. They do not judge the motion.
"""

import json
import sys
from pathlib import Path

import cv2
import numpy as np

HOME = Path(__file__).resolve().parents[1]
WORK = HOME.parents[1] / "renders/p004"


def main(film="film"):
    line = json.loads((HOME / "timeline.json").read_text(encoding="utf8"))
    count = round(line["seconds"] * 30)
    read = lambda n: cv2.resize(cv2.imread(str(WORK / film / f"{n:06}.png")), (270, 480), interpolation=cv2.INTER_AREA).astype(np.float32)  # noqa: E731
    frames = np.stack([read(n) for n in range(1, count + 1)])
    step = np.abs(np.diff(frames, axis=0)).mean((1, 2, 3))
    light = frames.mean((1, 2, 3))
    cuts = [round(s[1] * 30) - 1 for s in line["shots"]][1:]
    print("cuts", {round((c + 1) / 30, 2): round(float(step[c]), 1) for c in cuts})
    held = []
    for i in range(2, len(step) - 2):
        around = np.median(np.delete(step[max(0, i - 4) : i + 5], min(i, 4)))
        if i not in cuts and step[i] > 2.6 * around + 1.0:
            print(f"jump   {(i + 1) / 30:6.2f}s  {step[i]:.1f} against {around:.1f}")
        if step[i] < 0.02:
            held.append(i)
    print(f"held frames {len(held)}", f"from {(held[0] + 1) / 30:.2f}s to {(held[-1] + 1) / 30:.2f}s" if held else "")
    for name, start, seconds in line["shots"]:
        a, b = round(start * 30), round((start + seconds) * 30)
        s = step[a : b - 1]
        calm = min(range(max(1, len(s) - 28)), key=lambda k: s[k : k + 28].mean())
        part = frames[a + calm : a + calm + 29]
        flicker = np.abs(part[2:] - 2 * part[1:-1] + part[:-2]).mean() / 2  # movement cancels, noise stays
        print(f"{name:7} light {light[a:b].min():5.1f}..{light[a:b].max():5.1f}  largest step {np.abs(np.diff(light[a:b])).max():4.1f}  flicker {flicker:.2f} of 255 near {(a + calm) / 30:.1f}s")
    print(f"loop: last to first {np.abs(frames[-1] - frames[0]).mean():.2f}, first to second {step[0]:.2f}, last step {step[-1]:.2f}")


if __name__ == "__main__":
    main(*sys.argv[1:])
