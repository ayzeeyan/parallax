"""Collect exports/p003 from the finished films: stills, thumbnails, sheet, phone copy, stems, subtitles.

python post/deliver.py
"""

import json
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HOME = Path(__file__).resolve().parents[1]
ROOT = HOME.parents[1]
sys.path[:0] = [str(ROOT), str(HOME / "post")]
import assemble  # noqa: E402
import captions  # noqa: E402
from studio import grade  # noqa: E402

WORK, OUT, NAME = assemble.WORK, assemble.OUT, assemble.NAME
STILLS = {"1-ninety-nine": 0.0, "2-their-profile": 3.65, "3-old-messages": 5.6, "4-hey": 13.3, "5-everything-reverses": 21.13, "6-heyyy": 27.9}
THUMBS = {  # seconds, top of the tape, small line, large line
    "a-hey": (13.3, 170, "99% over them.", "Then this."), "b-so-close": (0.0, 1215, "I was", "so close."), "c-one-text": (21.13, 1500, "It took", "one text."),
}  # fmt: skip
STEMS = {"complete-mix": "mix", "narration-only": "stem-narration", "music-only": "stem-music", "music-master": "music-master", "machine-effects": "stem-machine", "phone-sounds": "stem-phone",
         "music-guitar": "stem-music-guitar", "music-piano": "stem-music-piano", "music-strings": "stem-music-strings", "music-low": "stem-music-low", "music-rewind": "stem-music-rewind"}  # fmt: skip


def run(*args):
    subprocess.run(["ffmpeg", "-hide_banner", "-v", "error", "-y", *map(str, args)], check=True)


def picture(t):
    im = np.asarray(Image.open(WORK / f"film/{round(t * 30) + 1:06}.png").convert("RGB")) / 255.0
    return Image.fromarray((grade.look(im, **assemble.FINISH) * 255 + 0.5).astype(np.uint8))


def main():
    film = OUT / f"{NAME}-captioned.mp4"
    for folder in ("stills", "thumbnails", "audio"):
        (OUT / folder).mkdir(parents=True, exist_ok=True)
    for name, t in STILLS.items():
        picture(t).save(OUT / f"stills/{name}.png")
    face = captions.c.Type(HOME / "assets/MonaSans.ttf")
    for name, (t, y, *lines) in THUMBS.items():
        im = picture(t).convert("RGBA")
        for role, size, text in zip(("lead", "key"), (96, 158), lines):
            word = captions.c.Word(text, face(size, 108, 760), "plain", False, captions.STYLE)
            captions.strip(im, dict(role=role, size=size, items=[dict(word=word, x=captions.STYLE["left"], y=y, on=-1)]), 1, 1)
            y += round(size * 1.44)
        im.convert("RGB").save(OUT / f"thumbnails/{name}.png")
    for name, source in STEMS.items():
        shutil.copyfile(WORK / f"audio/{source}.wav", OUT / f"audio/{name}.wav")
    shutil.copyfile(HOME / "captions.srt", OUT / f"{NAME}.srt")
    run("-i", film, "-vf", "select='eq(mod(n,18),4)',scale=216:384:flags=lanczos,tile=12x4", "-frames:v", "1", "-pix_fmt", "rgb24", OUT / f"{NAME}-contact-sheet.png")
    tags = ["-pix_fmt", "yuv420p", "-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-movflags", "+faststart"]
    run("-i", film, "-vf", "scale=360:640:flags=lanczos", "-c:v", "libx264", "-preset", "slow", "-crf", "19", *tags, "-c:a", "aac", "-b:a", "160k", OUT / f"{NAME}-phone.mp4")
    print(json.dumps(sorted(str(p.relative_to(OUT)) for p in OUT.rglob("*") if p.is_file()), indent=1))


if __name__ == "__main__":
    main()
