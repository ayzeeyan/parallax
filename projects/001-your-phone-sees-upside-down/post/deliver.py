"""Collect the hand-off files beside the finished films: stills, thumbnail, phone-sized preview, contact sheet, stems.

    python post/deliver.py
"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

HOME = Path(__file__).resolve().parents[1]
ROOT = HOME.parents[1]
OUT = ROOT / "exports/p001"
WORK = ROOT / "renders/p001"
NAME = "001-your-phone-sees-upside-down"
# Film seconds of the stills, taken from the lossless frames.
STILLS = {"thumbnail": 1.9, "01-sensor": 3.4, "02-world": 8.2, "03-lens-stack": 14.2, "04-crossing": 23.4, "05-pixels": 28.6, "06-eye": 34.9, "07-retina": 37.4}


def main():
    (OUT / "stills").mkdir(parents=True, exist_ok=True)
    (OUT / "stems").mkdir(exist_ok=True)
    for name, second in STILLS.items():
        shutil.copyfile(WORK / f"film/{round(second * 30) + 1:06}.png", OUT / f"stills/{name}.png")
    for stem in (WORK / "audio").glob("*.wav"):
        shutil.copyfile(stem, OUT / "stems" / stem.name)
    shutil.copyfile(HOME / "captions.srt", OUT / f"{NAME}.srt")
    video = OUT / f"{NAME}-captioned.mp4"
    subprocess.run([sys.executable, str(HOME / "post/review.py"), str(video)], check=True)
    shutil.copyfile(WORK / f"review/{NAME}-captioned-sheet.png", OUT / f"{NAME}-contact-sheet.png")
    subprocess.run(["ffmpeg", "-hide_banner", "-v", "error", "-y", "-i", str(video), "-vf", "scale=360:640:flags=lanczos", "-c:v", "libx264", "-preset", "slow", "-crf", "20",
                    "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", str(OUT / f"{NAME}-mobile.mp4")], check=True)  # fmt: skip
    print(json.dumps(sorted(str(p.relative_to(OUT)) for p in OUT.rglob("*") if p.is_file()), indent=1))


if __name__ == "__main__":
    main()
