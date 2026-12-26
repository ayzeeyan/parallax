"""Collect exports/p001b from the finished films: stills, sheet, phone copy, comparison, stems, subtitles, narration.

python post/deliver.py
"""

import json
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HOME = Path(__file__).resolve().parents[1]
ROOT = HOME.parents[1]
sys.path[:0] = [str(ROOT), str(HOME / "post")]
from studio import captions, grade  # noqa: E402

WORK, OUT = ROOT / "renders/p001b", ROOT / "exports/p001b"
NAME = "001b-your-phone-sees-upside-down"
BEFORE = ROOT / "exports/p001/001-your-phone-sees-upside-down-captioned.mp4"
STILLS = {"1-hook-sensor": 1.03, "2-paths-cross": 17.0, "3-inside-the-eye": 27.6}  # graded, without captions
STEMS = {
    "music-master": "music-master.wav", "narration-only": "stem-narration.wav", "effects-only": "stem-effects.wav", "ambience-only": "stem-ambience.wav",
    "music-in-mix": "stem-music.wav", "music-pads": "stem-music-pads.wav", "music-keys": "stem-music-keys.wav", "music-bass": "stem-music-bass.wav",
    "music-percussion": "stem-music-percussion.wav", "complete-mix": "mix.wav", "complete-mix-no-music": "mix-no-music.wav",
}  # fmt: skip


def run(*args):
    subprocess.run(["ffmpeg", "-hide_banner", "-v", "error", "-y", *map(str, args)], check=True)


def main():
    film = OUT / f"{NAME}-captioned.mp4"
    for folder in ("stills", "audio"):
        (OUT / folder).mkdir(parents=True, exist_ok=True)
    for name, t in STILLS.items():
        im = np.asarray(Image.open(WORK / f"film/{round(t * 30) + 1:06}.png").convert("RGB")) / 255.0
        Image.fromarray((grade.look(im) * 255 + 0.5).astype(np.uint8)).save(OUT / f"stills/{name}.png")
    for name, source in STEMS.items():
        shutil.copyfile(WORK / "audio" / source, OUT / f"audio/{name}.wav")
    shutil.copyfile(HOME / "captions.srt", OUT / f"{NAME}.srt")
    shutil.copyfile(HOME / "SCRIPT.md", OUT / "narration.md")

    # Every 0.7 s of the encoded film, decoded the way a phone shows it.
    run("-i", film, "-vf", "select='eq(mod(n,21),3)',scale=216:384:flags=lanczos,tile=12x4", "-frames:v", "1", "-pix_fmt", "rgb24", OUT / f"{NAME}-contact-sheet.png")

    tags = ["-pix_fmt", "yuv420p", "-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-movflags", "+faststart"]
    run("-i", film, "-vf", "scale=360:640:flags=lanczos", "-c:v", "libx264", "-preset", "slow", "-crf", "19", *tags, "-c:a", "aac", "-b:a", "160k", OUT / f"{NAME}-phone.mp4")

    # Both cuts side by side from the same moment. Audio track 1 is 001B, track 2 is 001.
    bar = Image.new("RGB", (1100, 64), (8, 9, 13))
    face, pen = captions.Type(HOME / "assets/MonaSans.ttf")(30, 110, 700), ImageDraw.Draw(bar)
    pen.text((20, 14), "001", font=face, fill=(200, 200, 205))
    pen.text((580, 14), "001B", font=face, fill=(255, 255, 255))
    bar.save(WORK / "bar.png")
    graph = "[0:v]scale=540:960:flags=lanczos,pad=560:960[a];[1:v]scale=540:960:flags=lanczos,tpad=stop_mode=add:stop_duration=7[b];[a][b]hstack=shortest=1,pad=1100:1024:0:64:color=0x08090d[c];[c][2:v]overlay=0:0[v]"
    run("-i", BEFORE, "-i", film, "-i", WORK / "bar.png", "-filter_complex", graph, "-map", "[v]", "-map", "1:a", "-map", "0:a", "-c:v", "libx264", "-preset", "medium", "-crf", "20", *tags, "-c:a", "aac", "-b:a", "192k", OUT / "comparison-001-and-001b.mp4")
    print(json.dumps(sorted(str(p.relative_to(OUT)) for p in OUT.rglob("*") if p.is_file()), indent=1))


if __name__ == "__main__":
    main()
