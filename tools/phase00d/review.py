"""Three.js, Prism and Cycles side by side. Run from the root after the renders in reports/PHASE-00D-REPORT.md.

python tools/phase00d/review.py <prism match folder>
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

OUT = Path("renders/phase00d/review")
SOURCES = {
    "Three.js, Phase 0C method": Path("renders/phase00d/threejs"),
    "Prism, 8 samples": Path(sys.argv[1]),
    "Cycles, 48 samples": Path("renders/001-opus/production/film/da0c6c87fc717437"),
}
POSES = (1, 46, 90, 113, 134, 156)
CROPS = {46: (290, 700), 90: (290, 560), 113: (290, 900), 156: (290, 700)}
font = ImageFont.load_default(size=22)


def load(folder, n):
    return Image.open(folder / f"{n:06}.png").convert("RGB")


def grid(rows, path):
    w, h = rows[0][1][0].size
    sheet = Image.new("RGB", (w * len(rows[0][1]), (h + 34) * len(rows)), (16, 16, 16))
    draw = ImageDraw.Draw(sheet)
    for y, (label, images) in enumerate(rows):
        draw.text((10, y * (h + 34) + 4), label, font=font, fill=(230, 230, 230))
        for x, image in enumerate(images):
            sheet.paste(image, (x * w, y * (h + 34) + 34))
    sheet.save(path)


OUT.mkdir(parents=True, exist_ok=True)
rows = [(k, [load(d, n).resize((360, 640), Image.LANCZOS) for n in POSES]) for k, d in SOURCES.items()]
grid(rows, OUT / "comparison.png")
rows = [(k, [load(d, n).crop((x, y, x + 500, y + 500)) for n, (x, y) in CROPS.items()]) for k, d in SOURCES.items()]
grid(rows, OUT / "detail.png")
# Displayed at about the physical size of a phone.
rows = [(k, [load(d, n).resize((203, 360), Image.LANCZOS) for n in POSES]) for k, d in SOURCES.items()]
grid(rows, OUT / "mobile.png")

reference = SOURCES["Cycles, 48 samples"]
for name, folder in list(SOURCES.items())[:2]:
    errors = []
    for n in POSES:
        a, b = (np.asarray(load(d, n), np.float32) for d in (folder, reference))
        errors.append(np.abs(a - b).mean())
    print(name, "mean absolute error vs Cycles, 8-bit levels", np.round(errors, 2), round(float(np.mean(errors)), 2))
