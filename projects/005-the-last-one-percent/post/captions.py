"""Captions as the crew would paint them: heavy, centred, in the dark part of each picture. And subtitles.

python post/captions.py [film second ...]   draws only those frames when seconds are given

A word appears when it is said and then holds still. Shouts are larger and lean. Pip speaks in copper.
"""

import json
import re
import shutil
import sys
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HOME = Path(__file__).resolve().parents[1]
ROOT = HOME.parents[1]
sys.path[:0] = [str(ROOT)]
from studio import captions as c  # noqa: E402

WORK = ROOT / "renders/p005"
W, H, MIDDLE, WIDEST = 1080, 1920, 540, 900
INK = (5, 9, 18)
TONES = dict(gus=(255, 246, 228), pip=(255, 196, 140), key=(255, 196, 24))
POP = 0.085
FONT = ROOT / "projects/004-the-department-of-overthinking/assets/MonaSans.ttf"


def times():
    line = c.load(HOME / "timeline.json")
    start = {name: at for name, at, _ in line["shots"]}
    said = dict(line["voice"])
    for shot in start:
        for says in c.load(HOME / shot / "cue.json").get("says", {}).values():
            said.update({key: start[shot] + at for key, at in says})
    return line, start, said


def prepare():
    line, _, said = times()
    spec, heard = c.load(HOME / "captions.json")["phrases"], c.load(WORK / "voice/words.json")
    type_ = c.Type(FONT)
    blocks = []
    for p in spec:
        words = list(heard[p["line"]]["heard"])
        size, rows, top = p["size"], [], p["y"]
        while max(type_(size, 84, 860).getlength(re.sub(r"[*]", "", r)) for r in p["rows"]) > WIDEST:
            size -= 2
        font, n, key = type_(size, 84, 860), 0, False
        for r in p["rows"]:
            plain = r.replace("*", "")
            x = MIDDLE - font.getlength(plain) / 2
            for raw in r.split():
                key = key or raw.startswith("*")
                word = raw.strip("*")
                if c.tidy(word) != c.tidy(words[n][0]):
                    raise ValueError(f"{p['line']}: caption word {word!r} is not what was said, {words[n][0]!r}")
                rows.append(dict(text=word, x=x, y=top, size=size, on=said[p["line"]] + words[n][1], tone="key" if key else p.get("who", "gus")))
                x += font.getlength(word + " ")
                key = key and not raw.endswith("*")
                n += 1
            top += round(size * 1.08)
        if n != len(words):
            raise ValueError(f"{p['line']}: {len(words) - n} spoken words have no caption")
        end = said[p["line"]] + p.get("off", heard[p["line"]]["seconds"] + p.get("hold", 0.30))
        blocks.append(dict(phrase=p, words=rows, on=rows[0]["on"], off=end))
    for a, b in zip(blocks, blocks[1:]):
        a["off"] = min(a["off"], b["on"] - 0.04)
    cuts = [s[1] for s in line["shots"]]
    for b in blocks:  # a caption leaves with its picture
        later = [x for x in cuts if b["words"][-1]["on"] + 0.12 < x < b["off"]]
        b["off"] = min([b["off"], line["seconds"], *later])
    return blocks, line


@lru_cache(maxsize=256)
def tile(text, size, tone):
    """A word with a midnight outline and a soft pool of shade, at twice the size for clean scaling."""
    font, pad = c.Type(FONT)(size, 84, 860), 70
    w, h = int(font.getlength(text)) + 2 * pad, int(size * 1.4) + 2 * pad
    fill, line_ = Image.new("L", (w, h)), Image.new("L", (w, h))
    ImageDraw.Draw(fill).text((pad, pad), text, font=font, fill=255)
    ImageDraw.Draw(line_).text((pad, pad), text, font=font, fill=255, stroke_width=round(size * 0.075), stroke_fill=255)
    out = Image.new("RGBA", (w, h))
    out.alpha_composite(c.tint(line_.filter(ImageFilter.GaussianBlur(18)), INK, 0.75))
    out.alpha_composite(c.tint(line_, INK)), out.alpha_composite(c.tint(fill, TONES[tone]))
    return out


def frame(blocks, t):
    canvas = Image.new("RGBA", (W, H))
    for b in blocks:
        if not b["on"] - 0.04 <= t < b["off"]:
            continue
        layer = Image.new("RGBA", (W, H))
        for w in b["words"]:
            s = c.smooth((t - w["on"] + 0.04) / POP)
            if s <= 0:
                continue
            im = tile(w["text"], w["size"], w["tone"])
            x, y = w["x"] - 70, w["y"] - 70
            if s < 1:
                k = 0.84 + 0.16 * s
                small = im.resize((round(im.width * k), round(im.height * k)), Image.Resampling.BICUBIC)
                x, y = x + (im.width - small.width) / 2, y + (im.height - small.height) / 2
                im = c.fade(small, s)
            c.paste(layer, im, x, y)
        if tilt := b["phrase"].get("tilt"):
            layer = layer.rotate(-tilt, Image.Resampling.BICUBIC, center=(MIDDLE, b["words"][0]["y"] + 80))
        canvas.alpha_composite(layer)
    return canvas


def write(folder, picks):
    blocks, _ = prepare()
    before = last = None
    for n in picks:
        im, path = frame(blocks, (n - 1) / 30), folder / f"{n:06}.png"
        data = np.asarray(im)
        if before is not None and np.array_equal(data, before):
            shutil.copyfile(last, path)
        else:
            im.save(path, compress_level=1)
        before, last = data, path


def subtitles(blocks):
    _, start, _ = times()
    who = lambda b: "PIP: " if b["phrase"].get("who") == "pip" else "GUS: "  # noqa: E731
    rows = [(b["on"], max(b["off"], b["on"] + 0.7), who(b) + " ".join(b["phrase"]["rows"]).replace("*", "")) for b in blocks]
    cue = {n: c.load(HOME / n / "cue.json") for n in ("panel", "launch", "beg", "arrive")}
    rows += [
        (start["panic"] + 1.55, start["lever"] - 0.02, "[someone] Not the Bluetooth!"),
        (start["arrive"] + 0.4, start["faces"] - 0.65, "[orchestra swells]"),
        (start["return"], start["panel"] - 0.05, "[cheering]"),
        (start["panel"] + cue["panel"]["lit"][1][0], start["deal"] + 0.6, "[sign] SLOW CHARGING. Full in 11 hr 42 min"),
        (start["launch"] + 0.4, start["fall"] + 0.4, "[game launching] DRAGON TRUCK"),
        (start["beg"] + cue["beg"]["off"], start["end"] + 1.4, "[phone shuts down]"),
    ]
    rows.sort()
    fixed = [(a, min(b, rows[i + 1][0] - 0.01) if i + 1 < len(rows) else b, x) for i, (a, b, x) in enumerate(rows)]
    return "\n".join(f"{n}\n{c.stamp(a)} --> {c.stamp(b)}\n{x}\n" for n, (a, b, x) in enumerate(fixed, 1))


if __name__ == "__main__":
    blocks, line = prepare()
    (HOME / "captions.srt").write_text(subtitles(blocks), encoding="utf8")
    picks = [round(float(a) * 30) + 1 for a in sys.argv[1:]] or list(range(1, round(line["seconds"] * 30) + 1))
    folder = WORK / "captions"
    folder.mkdir(parents=True, exist_ok=True)
    size = -(-len(picks) // 8)
    with ProcessPoolExecutor(4) as pool:
        list(pool.map(write, *zip(*((folder, picks[i : i + size]) for i in range(0, len(picks), size)))))
    print(json.dumps([(b["phrase"]["line"], round(b["on"], 2), round(b["off"], 2)) for b in blocks]))
