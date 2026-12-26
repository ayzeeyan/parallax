"""Collect exports/p004 from the finished films: stills, thumbnails, sheet, phone copy, stems, subtitles.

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
STILLS = {"1-okay": 0.7, "2-the-department": 6.3, "3-overreaction": 8.8, "4-exhibit-a": 13.1, "5-missing": 17.3, "6-archives": 20.2, "7-scenario-9417": 31.4, "8-denied": 38.0, "9-they-hate-you": 45.8, "10-dinner": 48.4, "11-i-quit": 59.6}
THUMBS = {  # seconds, top of the tape, small line, large line
    "a-they-hate-you": (45.6, 1470, "All they said was", "okay."), "b-denied": (38.0, 130, "Common sense tried.", ""), "c-okay": (0.7, 1250, "Never send this", "to an overthinker."),
    "d-overreaction": (8.8, 1580, "Your brain at", "7:42 PM"),
}  # fmt: skip
STEMS = {"complete-mix": "mix", "narration-only": "stem-narration", "music-only": "stem-music", "music-master": "music-master", "effects-only": "stem-effects", "building-effects": "stem-building", "phone-sounds": "stem-phone",
         **{f"music-{k}": f"stem-music-{k}" for k in ("pluck", "wood", "brass", "strings", "toys", "drums")}}  # fmt: skip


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
        for role, size, text in zip(("lead", "key"), (92, 150), lines):
            if not text:
                continue
            while face(size, 82, 820).getlength(text) > 850:
                size -= 2
            word = captions.c.Word(text, face(size, 82, 820), "plain", False, captions.STYLE)
            captions.strip(im, dict(role=role, size=size, items=[dict(word=word, x=captions.STYLE["left"], y=y, on=-1)]), 1, 1)
            y += round(size * 1.52)
        im.convert("RGB").save(OUT / f"thumbnails/{name}.png")
    for name, source in STEMS.items():
        shutil.copyfile(WORK / f"audio/{source}.wav", OUT / f"audio/{name}.wav")
    shutil.copyfile(HOME / "captions.srt", OUT / f"{NAME}.srt")
    run("-i", film, "-vf", "select='eq(mod(n,30),20)',scale=216:384:flags=lanczos,tile=12x5", "-frames:v", "1", "-pix_fmt", "rgb24", OUT / f"{NAME}-contact-sheet.png")
    tags = ["-pix_fmt", "yuv420p", "-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-movflags", "+faststart"]
    run("-i", film, "-vf", "scale=360:640:flags=lanczos", "-c:v", "libx264", "-preset", "slow", "-crf", "19", *tags, "-c:a", "aac", "-b:a", "160k", OUT / f"{NAME}-phone.mp4")
    print(json.dumps(sorted(str(p.relative_to(OUT)) for p in OUT.rglob("*") if p.is_file()), indent=1))


if __name__ == "__main__":
    main()
