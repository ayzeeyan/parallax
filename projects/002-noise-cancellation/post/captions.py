"""Caption and graph frames, and subtitles. python post/captions.py [film second ...] draws only those frames."""

import json
import shutil
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

HOME = Path(__file__).resolve().parents[1]
ROOT = HOME.parents[1]
sys.path[:0] = [str(ROOT), str(HOME / "post")]
import scope  # noqa: E402
from studio import captions  # noqa: E402

WORK = ROOT / "renders/p002"


def prepare():
    spec, line = captions.load(HOME / "captions.json"), captions.load(HOME / "timeline.json")
    face = captions.Type(HOME / "assets/MonaSans.ttf")
    words = captions.load(WORK / "voice/words.json")
    blocks = captions.layout(spec, line["voice"], words, face, captions.CLEAN, end=line["seconds"])
    shot = spec["labels"]["shot"]
    start = next(s[1] for s in line["shots"] if s[0] == shot)
    logs = sorted((ROOT / f"renders/p002-{shot}/bundles").glob("*/export.log"), key=lambda p: p.stat().st_mtime)
    points = captions.anchors(logs[-1], round(start * 30))
    return blocks, [(item, points) for item in spec["labels"]["items"]], face, round(line["seconds"] * 30)


def frame(blocks, labels, t, face):
    canvas = Image.new("RGBA", (captions.W, captions.H))
    scope.draw(canvas, t, face)
    canvas.alpha_composite(captions.frame(blocks, labels, t, face, captions.CLEAN))
    return canvas


def write(folder, picks):
    blocks, labels, face, _ = prepare()
    before = last = None
    for n in picks:
        im, path = frame(blocks, labels, (n - 1) / 30, face), folder / f"{n:06}.png"
        data = np.asarray(im)
        if before is not None and np.array_equal(data, before):
            shutil.copyfile(last, path)
        else:
            im.save(path, compress_level=1)
        before, last = data, path


if __name__ == "__main__":
    blocks, _, _, count = prepare()
    (HOME / "captions.srt").write_text(captions.subtitles(blocks), encoding="utf8")
    picks = [round(float(a) * 30) + 1 for a in sys.argv[1:]] or list(range(1, count + 1))
    folder = WORK / "captions"
    folder.mkdir(parents=True, exist_ok=True)
    size = -(-len(picks) // 12)
    with ProcessPoolExecutor(4) as pool:
        list(pool.map(write, *zip(*((folder, picks[i : i + size]) for i in range(0, len(picks), size)))))
    print(json.dumps([(b["phrase"]["line"], round(b["on"], 2), round(b["off"], 2)) for b in blocks]))
