"""Time process trees and check the three alternative renderers against study 000."""

import json
import statistics
import subprocess
import sys
import time
from pathlib import Path

import psutil
from PIL import Image, ImageChops, ImageStat

hd = "--hd" in sys.argv
base = Path("renders/phase00c/fader")
if hd:
    base /= "hd"
base.mkdir(exist_ok=True)
for engine in ("native", "webgl", "webgpu"):
    args = (
        ["tools/phase00c/native/target/release/parallax-probe.exe"]
        if engine == "native"
        else ["node", "tools/phase00c/browser.mjs", engine]
    )
    if hd:
        args.append("--hd")
    start = time.perf_counter()
    peak = 0
    with (
        (base / f"{engine}.log").open("w") as log,
        subprocess.Popen(args, stdout=log, stderr=log) as proc,
    ):
        parent = psutil.Process(proc.pid)
        while proc.poll() is None:
            try:
                peak = max(
                    peak,
                    sum(p.memory_info().rss for p in [parent, *parent.children(recursive=True)]),
                )
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass
            time.sleep(0.02)
        if proc.returncode:
            raise RuntimeError(f"Failed {engine}, see {log.name}")
    wall = time.perf_counter() - start
    folder = base / engine
    stats = json.loads((folder / "stats.json").read_text())
    times = [f["total_ms"] for f in stats["frames"]]
    print(engine, stats["device"], wall, peak / 2**20, times[0], statistics.mean(times[1:]))
    prev = None
    for i in range(33, 45):
        with Image.open(folder / f"{i}.png") as image:
            assert image.size == ((1080, 1920) if hd else (540, 960))
            frame = image.convert("RGB")
            assert frame.convert("L").getextrema()[1] > 100
            if prev:
                assert ImageChops.difference(frame, prev).getbbox()
            prev = frame
            if hd:
                frame = frame.resize((540, 960), Image.Resampling.LANCZOS)
            with Image.open(f"renders/000/preview/hero/8b13a3a5005f13ba/{i:06}.png") as ref:
                stats["frames"][i - 33]["mae"] = statistics.mean(
                    ImageStat.Stat(ImageChops.difference(frame, ref)).mean
                )
    stats.update(wall_s=wall, sampled_rss=peak)
    (folder / "results.json").write_text(json.dumps(stats, indent=2))
