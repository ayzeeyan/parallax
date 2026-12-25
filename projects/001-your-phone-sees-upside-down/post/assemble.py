"""Join shots, captions and sound. The 3D frames are only read.

python post/assemble.py [profile] [--captions-only]
Writes exports/p001/<name>-clean.mp4 and <name>-captioned.mp4 at 1080x1920, H.264, Rec.709, AAC 48 kHz.
"""

import json
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
import importlib.util  # noqa: E402

import studio.media as media  # noqa: E402
from studio.core import pending, settings  # noqa: E402

spec = importlib.util.spec_from_file_location("studio_cli", ROOT / "studio.py")
cli = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cli)
WORK, OUT = ROOT / "renders/p001", ROOT / "exports/p001"


def jobs(profile):
    for shot, start, seconds in json.loads((HERE / "timeline.json").read_text())["shots"]:
        job = settings(cli.parser().parse_args(["export", shot, "--engine", "prism", "--profile", profile]))
        if job["count"] != round(seconds * job["fps"]):
            raise ValueError(f"{shot} length differs from the timeline")
        yield job


def link(work):
    """One numbered sequence of hard links, so the encoder reads a single stream and no pixels are copied."""
    film = WORK / "film"
    film.mkdir(parents=True, exist_ok=True)
    n = 0
    for job in work:
        for k in range(1, job["count"] + 1):
            n += 1
            dest = film / f"{n:06}.png"
            dest.unlink(missing_ok=True)
            os.link(Path(job["folder"]) / f"{k:06}.png", dest)
    return film


def encode(work, dest, captions, total, final):
    args = ["ffmpeg", "-hide_banner", "-v", "error", "-y", "-framerate", "30", "-start_number", "1", "-i", str(WORK / "film/%06d.png")]
    n = 1
    args += ["-i", str(WORK / "audio/mix.wav")]
    fit = "" if work[0]["size"] == [1080, 1920] else ",zscale=w=1080:h=1920:filter=spline36"
    graph = f"[0:v]format=gbrp16le{fit}"
    if captions:
        args += ["-framerate", "30", "-start_number", "1", "-i", str(WORK / "captions/%06d.png")]
        graph += f",format=gbrp[plate];[{n + 1}:v]format=gbrap[words];[plate][words]overlay=format=gbrp:alpha=straight"
    graph += f",{media.TO_709}[out]"
    quality = ["-crf", "15", "-preset", "slow"] if final else ["-crf", "20", "-preset", "veryfast"]
    args += ["-filter_complex", graph, "-map", "[out]", "-map", f"{n}:a", "-frames:v", str(total), "-c:v", "libx264", *quality]
    args += ["-profile:v", "high", "-g", "15", "-bf", "2", "-pix_fmt", "yuv420p", "-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709"]
    args += ["-c:a", "aac", "-b:a", "320k", "-ar", "48000", "-t", str(total / 30), "-movflags", "+faststart", str(dest)]
    subprocess.run(args, check=True)
    stream = media.probe(dest, dict(size=[1080, 1920], fps=30), total)
    print(dest, stream["nb_read_frames"], "frames", round(dest.stat().st_size / 1e6, 1), "MB", flush=True)


if __name__ == "__main__":
    flags = [a for a in sys.argv[1:] if a.startswith("--")]
    profile = next((a for a in sys.argv[1:] if not a.startswith("--")), "cinema")
    work = list(jobs(profile))
    for job in work:
        if missing := pending(job, range(1, job["count"] + 1)):
            raise SystemExit(f"{job['id']}: {len(missing)} frames missing, first {missing[0]}. Run post/render.py {profile}")
    total, final = sum(j["count"] for j in work), profile == "cinema"
    OUT.mkdir(parents=True, exist_ok=True)
    link(work)
    name = "001-your-phone-sees-upside-down" if final else f"draft-{profile}"
    if "--captions-only" not in flags:
        encode(work, OUT / f"{name}-clean.mp4", False, total, final)
    encode(work, OUT / f"{name}-captioned.mp4", True, total, final)
