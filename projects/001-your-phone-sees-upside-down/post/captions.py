"""Animated captions and tracked labels as transparent 1080x1920 frames, plus an SRT file.

python post/captions.py [first last]   writes renders/p001/captions/%06d.png and exports captions.srt
Timing comes from timeline.json and renders/p001/voice/words.json. Nothing here touches the 3D frames.
"""

import json
import re
import shutil
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

HERE = Path(__file__).resolve().parents[1]
WORK = HERE.parents[1] / "renders/p001"
OUT = WORK / "captions"
W, H, FPS = 1080, 1920, 30
TONES = dict(plain=(250, 246, 240), amber=(255, 184, 92), teal=(116, 222, 246))
MARKS = {"*": "amber", "_": "teal", "~": "over", "!": "upright"}


def font(size, weight=700, width=104):
    f = ImageFont.truetype(str(HERE / "assets/Archivo.ttf"), size)
    f.set_variation_by_axes([weight, width])
    return f


def smooth(t):
    t = min(1, max(0, t))
    return t * t * (3 - 2 * t)


def tokens(text):
    """Yield (word, style, line index) for a marked-up phrase."""
    style, line = None, 0
    for part in re.split(r"([|\s*_~!])", text):
        if part == "|":
            line += 1
        elif part in MARKS and part:
            style = None if style == MARKS[part] else MARKS[part]
        elif part.strip():
            yield part, style, line


def sprite(text, f, color):
    """One word with a soft shadow, padded so blur and movement never clip."""
    pad = 46
    box = f.getbbox(text)
    ascent, descent = f.getmetrics()
    size = (int(f.getlength(text)) + 2 * pad, ascent + descent + 2 * pad)
    mask = Image.new("L", size, 0)
    ImageDraw.Draw(mask).text((pad, pad), text, font=f, fill=255)
    wide = mask.filter(ImageFilter.GaussianBlur(17)).point(lambda v: min(255, int(v * 1.25)))
    tight = mask.filter(ImageFilter.GaussianBlur(4)).point(lambda v: int(v * 0.55))
    shade = Image.merge("RGBA", (*[Image.new("L", size, c) for c in (4, 7, 14)], ImageChops.lighter(wide, tight).point(lambda v: int(v * 0.90))))
    face = Image.merge("RGBA", (*[Image.new("L", size, c) for c in color], mask))
    shade.alpha_composite(face)
    return shade, pad, box


def layout(phrases_by_line, spec, voice, words):
    f = font(spec["size"])
    space, leading = f.getlength(" "), spec["size"] * 1.13
    items = []
    for key, block in spec["lines"].items():
        start, heard, n = voice[key], words[key]["heard"], 0
        for order, text in enumerate(block["phrases"]):
            height = block["y"][order] if isinstance(block["y"], list) else block["y"]
            toks = list(tokens(text))
            timed = heard[n : n + len(toks)]
            if len(timed) != len(toks):
                raise ValueError(f"{key}: caption words do not match the narration")
            n += len(toks)
            rows = max(t[2] for t in toks) + 1
            made = []
            for r in range(rows):
                row = [(t, h) for t, h in zip(toks, timed) if t[2] == r]
                total = sum(f.getlength(t[0]) for t, _ in row) + space * (len(row) - 1)
                x = (W - total) / 2
                y = height + (r - rows / 2) * leading
                for (word, style, _), (_, a, b) in row:
                    im, pad, _ = sprite(word, f, TONES.get(style, TONES["plain"]))
                    made.append(dict(im=im, x=x - pad, y=y - pad, on=start + a, off=start + b, style=style, text=word))
                    x += f.getlength(word) + space
            items.append(dict(line=key, words=made, on=made[0]["on"] - 0.04, said=start + timed[-1][2]))
    for a, b in zip(items, items[1:] + [None]):
        a["off"] = min(a["said"] + 0.55, b["on"] - 0.02 if b else 99)
        if any(w["style"] == "over" for w in a["words"]):
            a["off"] = min(a["said"] + 0.95, b["on"] - 0.02 if b else 99)
    items[-1]["off"] = 39.85
    return items


def fade(im, alpha):
    if alpha >= 0.999:
        return im
    im = im.copy()
    im.putalpha(im.getchannel("A").point(lambda v: int(v * alpha)))
    return im


def draw_phrase(canvas, item, t):
    leave = 1 - smooth((t - item["off"] + 0.13) / 0.13)
    group = [w for w in item["words"] if w["style"] in ("over", "upright")]
    for w in item["words"]:
        if w in group:
            continue
        s = smooth((t - w["on"] + 0.05) / 0.15)
        if s * leave > 0.01:
            canvas.alpha_composite(fade(w["im"], s * leave), (round(w["x"]), max(0, round(w["y"] + 12 * (1 - s)))))
    if group:  # these words physically turn over about their own middle
        x0, y0 = round(min(w["x"] for w in group)), round(min(w["y"] for w in group))
        x1 = round(max(w["x"] + w["im"].width for w in group))
        tile = Image.new("RGBA", (x1 - x0, group[0]["im"].height))
        for w in group:
            shown = smooth((t - w["on"] + 0.05) / 0.15) if w["style"] == "over" else smooth((t - group[0]["on"] + 0.05) / 0.12)
            tile.alpha_composite(fade(w["im"], shown), (round(w["x"]) - x0, 0))
        if group[0]["style"] == "over":
            angle = np.pi * smooth((t - group[-1]["off"] + 0.10) / 0.42)
        else:
            angle = np.pi * (1 - smooth((t - group[0]["on"] - 0.22) / 0.55))
        k = np.cos(angle)
        flat = tile.resize((tile.width, max(1, round(tile.height * abs(k)))), Image.Resampling.BICUBIC)
        if k < 0:
            flat = flat.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
        canvas.alpha_composite(fade(flat, leave), (max(0, x0), y0 + (tile.height - flat.height) // 2))


def anchors(shot):
    logs = sorted((WORK.parent / shot / "bundles").glob("*/export.log"), key=lambda p: p.stat().st_mtime)
    table = {}
    for line in logs[-1].read_text(encoding="utf8").splitlines():
        if line.startswith("ANCHOR "):
            _, f, name, x, y = line.split()
            table[name, int(f)] = (float(x) * W, float(y) * H)
    return table


def draw_labels(canvas, spec, table, start, t, f):
    for item in spec["items"]:
        local = t - start
        s = smooth((local - item["from"]) / 0.22) * (1 - smooth((local - item["to"]) / 0.2))
        at = table.get((item["anchor"], round(local * FPS) + 1))
        if s < 0.01 or not at:
            continue
        color = TONES[item["tone"]]
        layer = Image.new("RGBA", (W, H))
        d = ImageDraw.Draw(layer)
        x, y = at
        end = y + item["dy"] * s
        up = -1 if item["dy"] < 0 else 1
        d.line([(x, y + up * 26), (x, end)], fill=(*color, 215), width=3)
        d.ellipse([x - 11, y - 11, x + 11, y + 11], outline=(*color, 255), width=3)
        im, pad, _ = sprite(item["text"], f, color)
        tx = min(max(x - im.width / 2, 40 - pad), W - 50 - im.width + pad)
        ty = end - im.height + pad - 4 if up < 0 else end - pad + 4
        layer.alpha_composite(im, (max(0, round(tx)), round(ty)))
        canvas.alpha_composite(fade(layer, s))


def stamp(t):
    ms = round(t * 1000)
    return f"{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02},{ms % 1000:03}"


def main():
    spec = json.loads((HERE / "captions.json").read_text(encoding="utf8"))
    line = json.loads((HERE / "timeline.json").read_text(encoding="utf8"))
    words = json.loads((WORK / "voice/words.json").read_text(encoding="utf8"))
    items = layout(None, spec, line["voice"], words)
    blocks = []
    for i, item in enumerate(items, 1):
        text = " ".join(w["text"] for w in item["words"])
        blocks.append(f"{i}\n{stamp(item['on'])} --> {stamp(item['off'])}\n{text}\n")
    (HERE / "captions.srt").write_text("\n".join(blocks), encoding="utf8")
    start = next(s[1] for s in line["shots"] if s[0] == spec["labels"]["shot"])
    table, small = anchors(spec["labels"]["shot"]), font(44, 720, 118)
    count = round(line["seconds"] * FPS)
    first, last = (int(a) for a in sys.argv[1:3]) if len(sys.argv) > 2 else (1, count)
    OUT.mkdir(parents=True, exist_ok=True)
    blank = OUT / "blank.png"
    Image.new("RGBA", (W, H)).save(blank)
    for n in range(first, last + 1):
        t = (n - 1) / FPS
        canvas = Image.new("RGBA", (W, H))
        for item in items:
            if item["on"] - 0.05 <= t < item["off"]:
                draw_phrase(canvas, item, t)
        draw_labels(canvas, spec["labels"], table, start, t, small)
        path = OUT / f"{n:06}.png"
        if canvas.getextrema()[3][1] == 0:
            shutil.copyfile(blank, path)
        else:
            canvas.save(path, compress_level=1)
    print(f"{last - first + 1} caption frames in {OUT}")


if __name__ == "__main__":
    main()
