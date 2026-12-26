"""Captions as Department paperwork, and subtitles. python post/captions.py [film second ...] draws only those frames.

Word timing and layout come from studio/captions.py. Narration arrives on ivory docket strips. The words that matter get
a green enamel plate with a brass edge, the same plate the building uses for its own signs.
"""

import json
import shutil
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HOME = Path(__file__).resolve().parents[1]
ROOT = HOME.parents[1]
sys.path.insert(0, str(ROOT))
from studio import captions as c  # noqa: E402

WORK = ROOT / "renders/p004"
STYLE = dict(c.CLEAN, left=92, right=892, lead=dict(size=66, wdth=88, wght=700, leading=1.50), key=dict(size=124, wdth=80, wght=840, leading=1.36))
TAPE = dict(lead=((246, 238, 220), (24, 30, 26)), key=((17, 66, 43), (255, 246, 226)))
BRASS = (214, 170, 92)
FEED = 0.13  # seconds the tape takes to feed one word


def prepare():
    spec, line = c.load(HOME / "captions.json"), c.load(HOME / "timeline.json")
    words = c.load(WORK / "voice/words.json")
    blocks = c.layout(spec, line["voice"], words, c.Type(HOME / "assets/MonaSans.ttf"), STYLE, end=line["seconds"])
    return blocks, round(line["seconds"] * 30)


def strip(canvas, row, t, leave):
    """One length of tape with the words that have been said."""
    size, (paper, ink) = row["size"], TAPE[row["role"]]
    x0 = STYLE["left"]
    pad, end, pop = round(size * 0.30), None, 0.0
    for i in row["items"]:
        s = c.smooth((t - i["on"] + 0.06) / FEED)
        if s <= 0.0:
            break
        right = i["x"] + i["word"].mask.width - 2 * c.Word.PAD
        end, pop = right if end is None else end + (right - end) * s, s
        if i is row["items"][0]:
            end = x0 + (right - x0) * (0.35 + 0.65 * s)
    if end is None:
        return
    y0, y1 = row["items"][0]["y"] + size * 0.15, row["items"][0]["y"] + size * 1.45
    w, h = round(end - x0) + 2 * pad, round(y1 - y0)
    m = 40
    big = Image.new("L", (2 * (w + 2 * m), 2 * (h + 2 * m)), 0)
    ImageDraw.Draw(big).rounded_rectangle([2 * m, 2 * m, 2 * (m + w), 2 * (m + h)], round(size * 0.13), fill=255)
    shape = big.resize((w + 2 * m, h + 2 * m), Image.Resampling.LANCZOS)
    tile = Image.new("RGBA", shape.size)
    tile.alpha_composite(c.tint(shape.filter(ImageFilter.GaussianBlur(13)), (4, 12, 9), 0.55), (0, 9))
    if row["role"] == "key":
        tile.alpha_composite(c.tint(shape, BRASS))
        inner = shape.filter(ImageFilter.MinFilter(11))
        tile.alpha_composite(c.tint(inner, paper))
    else:
        tile.alpha_composite(c.tint(shape, paper))
    text = Image.new("L", shape.size, 0)
    for i in row["items"]:
        s = c.smooth((t - i["on"] + 0.06) / FEED)
        if s > 0:
            word = i["word"].mask if s >= 1 else i["word"].mask.point(lambda v, s=s: int(v * s))
            at = (round(i["x"] - x0) + pad + m - c.Word.PAD, round(i["y"] - y0) + m - c.Word.PAD)
            layer = Image.new("L", shape.size, 0)
            layer.paste(word, at)
            text = c.ImageChops.lighter(text, c.ImageChops.multiply(layer, shape))
    tile.alpha_composite(c.tint(text, ink))
    c.paste(canvas, tile if leave > 0.999 else c.fade(tile, leave), x0 - pad - m + round(size * 0.1), y0 - m)


def frame(blocks, t):
    canvas = Image.new("RGBA", (c.W, c.H))
    for b in blocks:
        cut = b["phrase"].get("cut")  # an interrupted line does not get to fade
        leave = float(t < b["off"]) if cut else 1 - c.smooth((t - b["off"] + 0.10) / 0.10)
        if not b["phrase"].get("silent") and t >= b["on"] - 0.06 and leave > 0.01:
            for row in b["rows"]:
                strip(canvas, row, t, leave)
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
    """What the picture says without a voice is subtitled at the moment it appears, never before."""
    rows = [(b["on"], b["off"], "\n".join(" ".join(i["word"].text for i in r["items"]) for r in b["rows"])) for b in blocks]
    line = c.load(HOME / "timeline.json")
    start = {name: at for name, at, _ in line["shots"]}
    cue = {name: c.load(HOME / name / "cue.json") for name in ("slip", "ask", "nvm", "quit")}
    rows += [
        (start["slip"] + cue["slip"]["offer"][1], start["slip"] + cue["slip"]["stamp"] - 0.05, "[Common Sense]\nmaybe they're just busy?"),
        (start["slip"] + cue["slip"]["stamp"], start["chaos"] - 0.05, "[stamp] DENIED"),
        (start["ask"] + cue["ask"]["buzz"], start["ask"] + 0.6, "[phone] can I ask you something?"),
        (start["nvm"] + cue["nvm"]["buzz"], start["quit"] - 0.05, "[phone] nvm"),
        (start["quit"] + cue["quit"]["offer"][1], start["quit"] + cue["quit"]["stamp"] - 0.05, "[Common Sense] I quit."),
        (start["quit"] + cue["quit"]["stamp"], line["seconds"], "[stamp] DENIED"),
    ]
    return "\n".join(f"{n}\n{c.stamp(a)} --> {c.stamp(b)}\n{text}\n" for n, (a, b, text) in enumerate(sorted(rows), 1))


if __name__ == "__main__":
    blocks, count = prepare()
    (HOME / "captions.srt").write_text(subtitles(blocks), encoding="utf8")
    picks = [round(float(a) * 30) + 1 for a in sys.argv[1:]] or list(range(1, count + 1))
    folder = WORK / "captions"
    folder.mkdir(parents=True, exist_ok=True)
    size = -(-len(picks) // 8)
    with ProcessPoolExecutor(4) as pool:
        list(pool.map(write, *zip(*((folder, picks[i : i + size]) for i in range(0, len(picks), size)))))
    print(json.dumps([(b["phrase"]["line"], round(b["on"], 2), round(b["off"], 2)) for b in blocks]))
