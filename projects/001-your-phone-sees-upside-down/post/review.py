"""Contact sheet, phone-sized preview and consecutive strips from a finished video. post/review.py <video> [seconds ...]"""

import subprocess
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
VIEW = "zscale=matrixin=709:transferin=709:primariesin=709:rangein=limited:matrix=gbr:transfer=iec61966-2-1:range=full,format=gbrp,format=rgb24"


def grab(video, t, width):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.4f}", "-i", str(video), "-frames:v", "1", "-vf", f"{VIEW},scale={width}:-2:flags=lanczos", "-f", "image2pipe", "-c:v", "ppm", "-"], capture_output=True, check=True).stdout
    from io import BytesIO

    return Image.open(BytesIO(raw)).convert("RGB")


def sheet(video, times, columns, width, dest):
    frames = [grab(video, t, width) for t in times]
    h = frames[0].height
    out = Image.new("RGB", (columns * width, -(-len(frames) // columns) * h))
    for i, im in enumerate(frames):
        out.paste(im, (i % columns * width, i // columns * h))
    out.save(dest)
    print(dest)


if __name__ == "__main__":
    video = Path(sys.argv[1])
    folder = ROOT / "renders/p001/review"
    folder.mkdir(parents=True, exist_ok=True)
    if len(sys.argv) > 2:
        sheet(video, [float(a) for a in sys.argv[2:]], 6, 330, folder / "strip.png")
    else:
        sheet(video, [i + 0.4 for i in range(40)], 10, 216, folder / f"{video.stem}-sheet.png")
