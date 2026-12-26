"""Parallax caption system: two-tier titles that rack into focus on the spoken word, plus tracked labels.

A production supplies a spec, spoken word times and a font. This module returns or writes straight-alpha
1080x1920 RGBA frames. It never reads or changes 3D frames. See .skills/channel-identity/SKILL.md.

Spec
  phrases: [{"line": id, "slot": "upper", "rows": [["lead", "Your phone sees the world"], ["key", "upside down."]]}]
    Rows use the words of that narration line in order. "key:amber" and "key:cyan" colour a row,
    *word* and _word_ colour one word.
    Optional: "wdth" sets a row's letter width, {"1": 80}, "leading" its line height, "hold" lets a phrase stay while the next one arrives,
    "whole" shows all rows at "from",
    "from" shows the lead row from that film second, "until" ends the phrase,
    "turn": "over" flips the key row after it is read, "turn": "upright" rights it as it is spoken.
  labels: [{"text", "tone", "anchor", "dy", "from", "to"}] follow points given as {(name, frame): (x, y)}.
"""

import json
import math
import re
import shutil
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

W, H, FPS = 1080, 1920, 30
TONES = dict(plain=(252, 249, 243), amber=(255, 186, 96), cyan=(122, 224, 247))
INK = (5, 7, 13)
STYLE = dict(
    left=84, right=876,  # clear of the Shorts buttons on the right
    slots=dict(upper=300, lower=1325),  # top of the block, clear of the Shorts header and title
    lead=dict(size=66, wdth=100, wght=600, leading=1.20),
    key=dict(size=132, wdth=108, wght=800, leading=0.98),
    label=dict(size=48, wdth=114, wght=720),
    focus=0.20, blur=13, split=15, leave=0.13,
    reveal="rack",
)  # fmt: skip
CLEAN = dict(STYLE, reveal="clean", focus=0.15, rise=12)  # from Production 002: sharp words that settle, no blur


def smooth(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


class Type:
    """Variable font with width and weight axes."""

    def __init__(self, path):
        self.path, self.cache = str(path), {}

    def __call__(self, size, wdth, wght, **_):
        key = (size, wdth, wght)
        if key not in self.cache:
            f = ImageFont.truetype(self.path, size)
            order = [a["name"].decode().lower() for a in f.get_variation_axes()]
            f.set_variation_by_axes([wdth if "width" in name else wght for name in order])
            self.cache[key] = f
        return self.cache[key]


def tint(mask, color, alpha=1.0):
    out = Image.new("RGBA", mask.size, (*color, 0))
    out.putalpha(mask if alpha >= 0.999 else mask.point(lambda v: int(v * alpha)))
    return out


def shade(mask):
    """A wide pool of dark air plus a tight edge, so type holds on sky, glass and black alike."""
    wide = mask.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(30)).point(lambda v: min(150, int(v * 0.95)))
    tight = mask.filter(ImageFilter.GaussianBlur(5)).point(lambda v: int(v * 0.55))
    return ImageChops.lighter(wide, tight)


class Word:
    PAD = 90

    def __init__(self, text, font, tone, key, style):
        size = (math.ceil(font.getlength(text)) + 2 * self.PAD, sum(font.getmetrics()) + 2 * self.PAD)
        self.mask = Image.new("L", size, 0)
        ImageDraw.Draw(self.mask).text((self.PAD, self.PAD), text, font=font, fill=255)
        self.text, self.tone, self.key, self.style = text, tone, key, style
        self.under, self.still = shade(self.mask), None

    def draw(self, focus, alpha):
        """focus 0..1 racks the word in. Plain key words arrive as two views that become one."""
        if focus >= 0.999:
            if self.still is None:
                self.still = tint(self.under, INK)
                self.still.alpha_composite(tint(self.mask, TONES[self.tone]))
            return self.still if alpha >= 0.999 else fade(self.still, alpha)
        soft = 1 - focus
        out = tint(self.under, INK, focus * alpha)
        mask = self.mask.filter(ImageFilter.GaussianBlur(self.style["blur"] * soft**1.3))
        if self.key and self.tone == "plain":
            shift = round(self.style["split"] * soft**1.5)
            for tone, dx in (("amber", -shift), ("cyan", shift)):
                if shift:
                    out.alpha_composite(tint(ImageChops.offset(mask, dx, 0), TONES[tone], 0.55 * min(1, focus * 2.5) * alpha * min(1, soft * 3)))
        out.alpha_composite(tint(mask, TONES[self.tone], focus**0.8 * alpha))
        return out


def fade(im, alpha):
    im = im.copy()
    im.putalpha(im.getchannel("A").point(lambda v: int(v * alpha)))
    return im


def tidy(word):
    return re.sub(r"\W", "", word).lower()


def layout(spec, starts, words, type_, style=STYLE, end=None):
    """Place every phrase. words[line]["heard"] holds (word, start, end) within that line."""
    used, blocks = {}, []
    for phrase in spec["phrases"]:
        line = phrase["line"]
        heard, base = words[line]["heard"], starts[line]
        top, rows = phrase.get("y", style["slots"][phrase.get("slot", "upper")]), []
        for kind, text in phrase["rows"]:
            role, _, tone = kind.partition(":")
            look, room = dict(style[role]), style["right"] - style["left"]
            look["wdth"] = phrase.get("wdth", {}).get(str(len(rows)), look["wdth"])
            look["leading"] = phrase.get("leading", {}).get(str(len(rows)), look["leading"])
            while type_(**look).getlength(re.sub(r"[*_]", "", text)) > room:
                look["size"] -= 2
            font, x, row = type_(**look), style["left"], []
            for raw in text.split():
                token = raw.strip("*_")
                hue = "amber" if raw[0] == "*" else "cyan" if raw[0] == "_" else tone or "plain"
                n = used.get(line, 0)
                if n >= len(heard) or tidy(heard[n][0]) != tidy(token):
                    raise ValueError(f"{line}: caption word {token!r} does not match the narration")
                used[line] = n + 1
                word = Word(token, font, hue, role == "key", style)
                row.append(dict(word=word, x=x, y=top, on=base + heard[n][1], off=base + heard[n][2]))
                x += font.getlength(token + " ")
            if role == "key" and row:  # optical margin: large letters sit slightly left
                for item in row:
                    item["x"] -= look["size"] * 0.045
            rows.append(dict(role=role, items=row, size=look["size"]))
            top += round(look["size"] * look["leading"])
        items = [i for r in rows for i in r["items"]]
        if "from" in phrase:
            for i in items if phrase.get("whole") else rows[0]["items"]:
                i["on"] = phrase["from"]
        blocks.append(dict(phrase=phrase, rows=rows, on=items[0]["on"], said=items[-1]["off"]))
    for line, n in used.items():
        if n != len(words[line]["heard"]):
            raise ValueError(f"{line}: {len(words[line]['heard']) - n} spoken words have no caption")
    for a, b in zip(blocks, [*blocks[1:], None]):
        limit = b["on"] - 0.03 if b and not a["phrase"].get("hold") else (end or 1e9)
        a["off"] = min(a["phrase"].get("until", a["said"] + 0.75), limit)
    return blocks


def paste(canvas, im, x, y):
    x, y = round(x), round(y)
    cut = im.crop((max(0, -x), max(0, -y), min(im.width, W - x), min(im.height, H - y)))
    canvas.alpha_composite(cut, (max(0, x), max(0, y)))


def turned(row, block, t, style):
    """A key row that turns about its own middle, once, when the subject does."""
    pad = Word.PAD
    x0, y0 = round(min(i["x"] for i in row["items"])) - pad, round(row["items"][0]["y"]) - pad
    width = round(max(i["x"] + i["word"].mask.width for i in row["items"])) - x0
    tile = Image.new("RGBA", (width, row["items"][0]["word"].mask.height))
    first, last = row["items"][0], row["items"][-1]
    for i in row["items"]:
        focus = smooth((t - i["on"] + 0.05) / style["focus"])
        if focus > 0.01:
            tile.alpha_composite(i["word"].draw(focus, 1), (max(0, round(i["x"]) - pad - x0), 0))
    if block["phrase"]["turn"] == "over":
        angle = math.pi * smooth((t - block["phrase"].get("turn_at", last["off"] + 0.05)) / 0.5)
    else:
        angle = math.pi * (1 - smooth((t - block["phrase"].get("turn_at", first["on"])) / 0.6))
    k = math.cos(angle)
    flat = tile.resize((tile.width, max(1, round(tile.height * abs(k)))), Image.Resampling.BICUBIC)
    if k < 0:
        flat = flat.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    return flat, x0, y0 + (tile.height - flat.height) / 2


def draw(canvas, block, t, style=STYLE):
    leave = 1 - smooth((t - block["off"] + style["leave"]) / style["leave"])
    if leave <= 0.01 or t < block["on"] - 0.06:
        return
    for row in block["rows"]:
        if row["role"] == "key" and "turn" in block["phrase"]:
            im, x, y = turned(row, block, t, style)
            paste(canvas, im if leave > 0.999 else fade(im, leave), x, y)
            continue
        for i in row["items"]:
            focus = smooth((t - i["on"] + 0.06) / style["focus"])
            if focus > 0.01 and style["reveal"] == "clean":
                paste(canvas, i["word"].draw(1, focus * leave), i["x"] - Word.PAD, i["y"] - Word.PAD + style["rise"] * (1 - focus))
            elif focus > 0.01:
                paste(canvas, i["word"].draw(focus, leave), i["x"] - Word.PAD, i["y"] - Word.PAD)


def draw_label(canvas, item, at, s, type_, style=STYLE):
    """A ring on the point, a hairline and one word."""
    color, (x, y) = TONES[item["tone"]], at
    up = -1 if item["dy"] < 0 else 1
    end = y + item["dy"] * s
    layer = Image.new("RGBA", (W, H))
    big = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(big)
    d.line([(x, y + up * 17), (x, end)], fill=220, width=3)
    d.ellipse([x - 15, y - 15, x + 15, y + 15], outline=255, width=4)
    layer.alpha_composite(tint(big.filter(ImageFilter.GaussianBlur(5)), INK, 0.8))
    layer.alpha_composite(tint(big, color))
    word = item.setdefault("_word", Word(item["text"], type_(**style["label"]), item["tone"], False, style))
    im = word.draw(1, 1)
    inner = im.width - 2 * Word.PAD
    tx = min(max(x - inner / 2, 40), W - 40 - inner)
    ty = end - 62 if up < 0 else end + 4
    paste(layer, im, tx - Word.PAD, ty - Word.PAD)
    canvas.alpha_composite(layer if s > 0.999 else fade(layer, s))


def frame(blocks, labels, t, type_, style=STYLE):
    canvas = Image.new("RGBA", (W, H))
    n = round(t * FPS) + 1
    for item, points in labels:
        s = smooth((t - item["from"]) / 0.25) * (1 - smooth((t - item["to"]) / 0.2))
        if s > 0.01 and (item["anchor"], n) in points:
            draw_label(canvas, item, points[item["anchor"], n], s, type_, style)
    for block in blocks:
        draw(canvas, block, t, style)
    return canvas


def anchors(log, first=0):
    """Tracked points that a scene logged with Camera.anchor. first is the film frame before the shot."""
    table = {}
    for line in Path(log).read_text(encoding="utf8").splitlines():
        if line.startswith("ANCHOR "):
            _, f, name, x, y = line.split()
            table[name, int(f) + first] = (float(x) * W, float(y) * H)
    return table


def stamp(t):
    ms = round(max(0, t) * 1000)
    return f"{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02},{ms % 1000:03}"


def subtitles(blocks):
    out = []
    for n, b in enumerate(blocks, 1):
        text = "\n".join(" ".join(i["word"].text for i in r["items"]) for r in b["rows"])
        out.append(f"{n}\n{stamp(b['on'])} --> {stamp(b['off'])}\n{text}\n")
    return "\n".join(out)


def write(folder, blocks, labels, count, type_, style=STYLE, frames=None):
    """Write numbered PNGs. Blank frames share one file, and unchanged neighbours are copied."""
    folder.mkdir(parents=True, exist_ok=True)
    blank = folder / "blank.png"
    Image.new("RGBA", (W, H)).save(blank)
    before, last = None, None
    for n in frames or range(1, count + 1):
        im, path = frame(blocks, labels, (n - 1) / FPS, type_, style), folder / f"{n:06}.png"
        data = np.asarray(im)
        if not data[..., 3].any():
            shutil.copyfile(blank, path)
        elif before is not None and np.array_equal(data, before):
            shutil.copyfile(last, path)
        else:
            im.save(path, compress_level=1)
        before, last = data, path


def load(path):
    return json.loads(Path(path).read_text(encoding="utf8"))
