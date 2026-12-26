"""Collect exports/p002 from the finished films: stills, thumbnails, sheet, phone copy, stems, subtitles.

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
from studio import captions, grade  # noqa: E402

WORK, OUT, NAME = assemble.WORK, assemble.OUT, assemble.NAME
STILLS = {"1-noise-rolls-in": 0.0, "2-inside-the-quiet-cup": 4.3, "3-outer-microphone": 10.6, "4-voice-coil": 17.4, "5-storm-outside-calm-inside": 30.1}
THUMBS = {"a-storm-outside-calm-inside": (30.1, "How is this", "silent?"), "b-noise-rolls-in": (0.0, "Silence", "is a sound."), "c-quiet-cup": (4.3, "This is", "making noise.")}
STEMS = {"complete-mix": "mix", "narration-only": "stem-narration", "music-only": "stem-music", "music-master": "music-master", "environment-noise": "stem-noise", "anti-noise": "stem-copy",
         "effects-only": "stem-effects", "clap-only": "stem-clap", "noise-demonstration": "demonstration", "music-pads": "stem-music-pads", "music-keys": "stem-music-keys",
         "music-bass": "stem-music-bass", "music-percussion": "stem-music-percussion"}  # fmt: skip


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
    face = captions.Type(HOME / "assets/MonaSans.ttf")
    for name, (t, lead, key) in THUMBS.items():
        im, y = picture(t).convert("RGBA"), 215
        for text, size, tone in ((lead, 104, "plain"), (key, 156, "cyan")):
            while face(size, 108, 800).getlength(text) > 880:
                size -= 2
            word = captions.Word(text, face(size, 108, 800), tone, True, captions.STYLE)
            captions.paste(im, word.draw(1, 1), 84 - word.PAD, y - word.PAD)
            y += round(size * 1.12)
        im.convert("RGB").save(OUT / f"thumbnails/{name}.png")
    for name, source in STEMS.items():
        shutil.copyfile(WORK / f"audio/{source}.wav", OUT / f"audio/{name}.wav")
    shutil.copyfile(HOME / "captions.srt", OUT / f"{NAME}.srt")
    run("-i", film, "-vf", "select='eq(mod(n,25),4)',scale=216:384:flags=lanczos,tile=12x4", "-frames:v", "1", "-pix_fmt", "rgb24", OUT / f"{NAME}-contact-sheet.png")
    tags = ["-pix_fmt", "yuv420p", "-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-movflags", "+faststart"]
    run("-i", film, "-vf", "scale=360:640:flags=lanczos", "-c:v", "libx264", "-preset", "slow", "-crf", "19", *tags, "-c:a", "aac", "-b:a", "160k", OUT / f"{NAME}-phone.mp4")
    print(json.dumps(sorted(str(p.relative_to(OUT)) for p in OUT.rglob("*") if p.is_file()), indent=1))


if __name__ == "__main__":
    main()
