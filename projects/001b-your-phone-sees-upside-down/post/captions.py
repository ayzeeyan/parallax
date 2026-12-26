"""Caption frames and subtitles. python post/captions.py [film second ...] draws only those frames."""

import json
import sys
from pathlib import Path

HOME = Path(__file__).resolve().parents[1]
ROOT = HOME.parents[1]
sys.path.insert(0, str(ROOT))
from studio import captions  # noqa: E402

WORK = ROOT / "renders/p001b"


def prepare():
    spec, line = captions.load(HOME / "captions.json"), captions.load(HOME / "timeline.json")
    face = captions.Type(HOME / "assets/MonaSans.ttf")
    blocks = captions.layout(spec, line["voice"], captions.load(WORK / "voice/words.json"), face, end=line["seconds"])
    shot = spec["labels"]["shot"]
    start = next(s[2] for s in line["shots"] if s[0] == shot)
    logs = sorted((ROOT / f"renders/p001b-{shot}/bundles").glob("*/export.log"), key=lambda p: p.stat().st_mtime)
    points = captions.anchors(logs[-1], round(start * 30))
    return blocks, [(item, points) for item in spec["labels"]["items"]], face, round(line["seconds"] * 30)


if __name__ == "__main__":
    blocks, labels, face, count = prepare()
    (HOME / "captions.srt").write_text(captions.subtitles(blocks), encoding="utf8")
    picks = [round(float(a) * 30) + 1 for a in sys.argv[1:]] or None
    captions.write(WORK / "captions", blocks, labels, count, face, frames=picks)
    print(json.dumps([(b["phrase"]["line"], round(b["on"], 2), round(b["off"], 2)) for b in blocks]))
