"""Collect exports/p005 from the finished films: stills, thumbnails, sheet, phone copy, stems, subtitles.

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
# Film seconds follow the shots, so a retimed edit still finds its stills
START = {name: at for name, at, _ in assemble.LINE["shots"]}
STILLS = {"1-one-percent": ("sign", 0.9), "2-the-city": ("city", 1.0), "3-nobody-panic": ("panic", 0.9), "4-location": ("apps", 2.3), "5-backup-power": ("gen", 0.3), "6-the-cable": ("arrive", 2.0), "7-beautiful": ("faces", 2.1),
          "8-joy": ("joy", 0.7), "9-slow-charging": ("panel", 1.4), "10-dragon-truck": ("launch", 1.2), "11-i-hate-this-job": ("end", 3.4)}  # fmt: skip
THUMBS = {  # shot and second, top of the line, size, words
    "a-hold-on": (("sign", 0.9), 150, 200, "HOLD ON."), "b-really": (("launch", 1.2), 70, 190, "AT 1%?!"), "c-i-hate-this-job": (("end", 3.4), 330, 150, "I hate this job."),
}  # fmt: skip
STEMS = {"complete-mix": "mix", "dialogue-only": "stem-dialogue", "dialogue-gus": "stem-dialogue-gus", "dialogue-pip": "stem-dialogue-pip", "crowd-voices": "stem-crowd", "music-only": "stem-music", "music-master": "music-master", "effects-only": "stem-effects",
         **{f"music-{k}": f"stem-music-{k}" for k in ("strings", "brass", "wood", "small", "choir", "drums", "game")}}  # fmt: skip


def run(*args):
    subprocess.run(["ffmpeg", "-hide_banner", "-v", "error", "-y", *map(str, args)], check=True)


def picture(at):
    t = START[at[0]] + at[1]
    im = np.asarray(Image.open(WORK / f"film/{round(t * 30) + 1:06}.png").convert("RGB")) / 255.0
    return Image.fromarray((grade.look(im, **assemble.FINISH) * 255 + 0.5).astype(np.uint8))


def main():
    film = OUT / f"{NAME}-captioned.mp4"
    for folder in ("stills", "thumbnails", "audio"):
        (OUT / folder).mkdir(parents=True, exist_ok=True)
    for name, t in STILLS.items():
        picture(t).save(OUT / f"stills/{name}.png")
    face = captions.c.Type(captions.FONT)
    for name, (at, y, size, text) in THUMBS.items():
        im = picture(at).convert("RGBA").resize((1080, 1920))
        while face(size, 84, 860).getlength(text) > 960:
            size -= 2
        word = captions.tile(text, size, "key")
        im.alpha_composite(word, (540 - word.width // 2, y - 70))
        im.convert("RGB").save(OUT / f"thumbnails/{name}.png")
    for name, source in STEMS.items():
        shutil.copyfile(WORK / f"audio/{source}.wav", OUT / f"audio/{name}.wav")
    shutil.copyfile(HOME / "captions.srt", OUT / f"{NAME}.srt")
    run("-i", film, "-vf", "select='eq(mod(n,30),12)',scale=216:384:flags=lanczos,tile=9x5", "-frames:v", "1", "-pix_fmt", "rgb24", OUT / f"{NAME}-contact-sheet.png")
    tags = ["-pix_fmt", "yuv420p", "-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-movflags", "+faststart"]
    run("-i", film, "-vf", "scale=360:640:flags=lanczos", "-c:v", "libx264", "-preset", "slow", "-crf", "19", *tags, "-c:a", "aac", "-b:a", "160k", OUT / f"{NAME}-phone.mp4")
    print(json.dumps(sorted(str(p.relative_to(OUT)) for p in OUT.rglob("*") if p.is_file()), indent=1))


if __name__ == "__main__":
    main()
