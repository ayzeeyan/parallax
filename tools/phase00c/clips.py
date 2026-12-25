"""Deliver only the short measured runs and a separate native graphics proof."""

import runpy
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path.cwd()))
main = runpy.run_path("studio.py")["main"]
lab = Path("renders/phase00c")
proof = lab / "annotation.png"
canvas = Image.new("RGBA", (1080, 1920))
draw = ImageDraw.Draw(canvas)
draw.rounded_rectangle((74, 1445, 622, 1575), 24, fill=(8, 18, 24, 222))
draw.line((108, 1474, 108, 1546), fill="#ffa468", width=5)
draw.text(
    (142, 1465), "Light reaches the sensor", font=ImageFont.load_default(size=37), fill="white"
)
draw.text(
    (142, 1519), "Illustrated ray paths", font=ImageFont.load_default(size=24), fill="#92d5ea"
)
canvas.save(proof)
for profile in ("balanced", "premium"):
    options = [
        "001-opus",
        "--profile",
        profile,
        "--output",
        str(lab),
        "--frames",
        "85-96",
        "--device",
        "oneapi",
    ]
    hd = ["--hd", "spline36"] if profile == "balanced" else []
    main(["inspect", *options, "--safe"])
    main(["export", *options, *hd, "--delivery"])
    if hd:
        main(["export", *options, *hd, "--delivery", "--overlay", str(proof)])
    for path in (lab / "exports/001-opus").glob(f"{profile}-*-delivery*.mp4"):
        main(["inspect", *options, *hd, "--video", str(path)])
