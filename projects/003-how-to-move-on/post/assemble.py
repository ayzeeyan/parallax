"""Cut the film: finished frames on one timeline, the channel look, captions, sound.

python post/assemble.py [cinema|preview] [--captions-only]
Cinema writes the finished films to exports/p003, preview a fast draft to renders/p003/drafts. 3D frames are only read.
"""

import importlib.util
import json
import os
import subprocess
import sys
import time
from pathlib import Path

HOME = Path(__file__).resolve().parents[1]
ROOT = HOME.parents[1]
sys.path.insert(0, str(ROOT))
from studio import grade, media  # noqa: E402
from studio.core import pending, settings  # noqa: E402

spec = importlib.util.spec_from_file_location("studio_cli", ROOT / "studio.py")
cli = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cli)
LINE = json.loads((HOME / "timeline.json").read_text(encoding="utf8"))
WORK, OUT = ROOT / "renders/p003", ROOT / "exports/p003"
NAME = "003-how-to-move-on"
FINISH = dict(contrast=0.10, cool=0.006, warm=0.010, colour=1.02)  # an evening palette, so the shared look stays gentle


def cut(profile):
    """The PNG behind every film frame."""
    for shot, start, seconds in LINE["shots"]:
        count = round(seconds * 30)
        job = settings(cli.parser().parse_args(["export", f"p003-{shot}", "--engine", "prism", "--profile", profile]))
        still = LINE["still_from"].get(shot, count)  # after this frame nothing moves, so one frame stands for the rest
        if missing := pending(job, range(1, still + 1)):
            raise SystemExit(f"{shot}: {len(missing)} frames missing, first {missing[0]}")
        print(f"{start:5.1f}s {shot:7} {count} frames", flush=True)
        for k in range(1, count + 1):
            yield Path(job["folder"]) / f"{min(k, still):06}.png"


def link(files, film):
    """One numbered sequence of hard links, so the encoder reads a single stream and no pixels are copied."""
    film.mkdir(parents=True, exist_ok=True)
    for old in film.glob("*.png"):
        old.unlink()
    for n, path in enumerate(files, 1):
        os.link(path, film / f"{n:06}.png")
    return n


def encode(film, dest, captioned, sound, total, final, first=1):
    cube = grade.cube(WORK / "parallax.cube", **FINISH).relative_to(ROOT).as_posix()
    start = ["-framerate", "30", "-start_number", str(first)]
    args = ["ffmpeg", "-hide_banner", "-v", "error", "-y", *start, "-i", str(film / "%06d.png"), "-i", str(sound)]
    graph = f"[0:v]scale=1080:1920:flags=spline,format=gbrp16le,lut3d={cube}:interp=tetrahedral"
    if captioned:
        args += [*start, "-i", str(WORK / "captions/%06d.png")]
        graph += ",format=gbrp[plate];[2:v]format=gbrap[words];[plate][words]overlay=format=gbrp:alpha=straight"
    graph += f",{media.TO_WEB}[out]"
    quality = ["-crf", "16", "-preset", "slow"] if final else ["-crf", "20", "-preset", "veryfast"]
    args += ["-filter_complex", graph, "-map", "[out]", "-map", "1:a", "-frames:v", str(total), "-c:v", "libx264", *quality]
    args += ["-profile:v", "high", "-g", "15", "-bf", "2", "-pix_fmt", "yuv420p", "-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709"]
    args += ["-c:a", "aac", "-b:a", "320k", "-ar", "48000", "-t", str(total / 30), "-movflags", "+faststart", str(dest)]
    began = time.perf_counter()
    subprocess.run(args, check=True, cwd=ROOT)
    stream = media.probe(dest, dict(size=[1080, 1920], fps=30), total)
    print(dest.name, stream["nb_read_frames"], "frames", round(dest.stat().st_size / 1e6, 1), "MB", f"{time.perf_counter() - began:.0f}s", flush=True)


if __name__ == "__main__":
    final = "preview" not in sys.argv
    out = OUT if final else WORK / "drafts"
    out.mkdir(parents=True, exist_ok=True)
    film = WORK / ("film" if final else "draft-film")
    total = link(cut("cinema" if final else "preview"), film)
    if total != round(LINE["seconds"] * 30):
        raise SystemExit("The shots do not add up to the timeline")
    if "--links" in sys.argv:
        sys.exit()
    encode(film, out / f"{NAME}-captioned.mp4", True, WORK / "audio/mix.wav", total, final)
    if final and "--captions-only" not in sys.argv:
        encode(film, out / f"{NAME}-clean.mp4", False, WORK / "audio/mix.wav", total, final)
