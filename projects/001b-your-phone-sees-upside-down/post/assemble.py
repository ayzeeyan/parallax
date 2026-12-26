"""Cut the film: reused and new frames on one timeline, the channel look, captions, sound.

python post/assemble.py [cinema|preview] [--captions-only] [--stills t t ...]
The 3D frames are only read. Cinema writes the finished films to exports/p001b, preview a fast draft to renders/p001b/drafts.
"""

import os
import subprocess
import sys
import time
from pathlib import Path

HOME = Path(__file__).resolve().parents[1]
ROOT = HOME.parents[1]
sys.path[:0] = [str(ROOT), str(HOME / "post")]
import importlib.util  # noqa: E402

from edit import LINE, moment  # noqa: E402
from studio import grade, media  # noqa: E402
from studio.core import pending, settings  # noqa: E402

spec = importlib.util.spec_from_file_location("studio_cli", ROOT / "studio.py")
cli = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cli)
WORK, OUT = ROOT / "renders/p001b", ROOT / "exports/p001b"
NAME = "001b-your-phone-sees-upside-down"


def cut(profile):
    """The PNG behind every film frame. Reused shots pick whole Production 001 frames."""
    for shot, source, start, seconds in LINE["shots"]:
        reuse, count = source == "reuse", round(seconds * 30)
        name = f"p001-{shot}" if reuse else f"p001b-{shot}"
        job = settings(cli.parser().parse_args(["export", name, "--engine", "prism", "--profile", "cinema" if reuse else profile]))
        picks = [round(moment(shot)(k / 30) * 30) + 1 if reuse else k + 1 for k in range(count)]
        if missing := pending(job, sorted(set(picks))):
            raise SystemExit(f"{name}: {len(missing)} frames missing, first {missing[0]}")
        print(f"{start:5.1f}s {name:12} {count} frames from {picks[0]}..{picks[-1]}", flush=True)
        for k in picks:
            yield Path(job["folder"]) / f"{k:06}.png"


def link(files, film):
    """One numbered sequence of hard links, so the encoder reads a single stream and no pixels are copied."""
    film.mkdir(parents=True, exist_ok=True)
    for old in film.glob("*.png"):
        old.unlink()
    for n, path in enumerate(files, 1):
        os.link(path, film / f"{n:06}.png")
    return n


def encode(film, dest, captioned, sound, total, final):
    cube = grade.cube(WORK / "parallax.cube").relative_to(ROOT).as_posix()
    args = ["ffmpeg", "-hide_banner", "-v", "error", "-y", "-framerate", "30", "-start_number", "1", "-i", str(film / "%06d.png"), "-i", str(sound)]
    graph = f"[0:v]scale=1080:1920:flags=spline,format=gbrp16le,lut3d={cube}:interp=tetrahedral"
    if captioned:
        args += ["-framerate", "30", "-start_number", "1", "-i", str(WORK / "captions/%06d.png")]
        graph += ",format=gbrp[plate];[2:v]format=gbrap[words];[plate][words]overlay=format=gbrp:alpha=straight"
    graph += f",{media.TO_WEB}[out]"
    quality = ["-crf", "15", "-preset", "slow"] if final else ["-crf", "20", "-preset", "veryfast"]
    args += ["-filter_complex", graph, "-map", "[out]", "-map", "1:a", "-frames:v", str(total), "-c:v", "libx264", *quality]
    args += ["-profile:v", "high", "-g", "15", "-bf", "2", "-pix_fmt", "yuv420p", "-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709"]
    args += ["-c:a", "aac", "-b:a", "320k", "-ar", "48000", "-t", str(total / 30), "-movflags", "+faststart", str(dest)]
    began = time.perf_counter()
    subprocess.run(args, check=True, cwd=ROOT)
    stream = media.probe(dest, dict(size=[1080, 1920], fps=30), total)
    print(dest.name, stream["nb_read_frames"], "frames", round(dest.stat().st_size / 1e6, 1), "MB", f"{time.perf_counter() - began:.0f}s", flush=True)


if __name__ == "__main__":
    flags = [a for a in sys.argv[1:] if a.startswith("--")]
    final = "preview" not in sys.argv
    out = OUT if final else WORK / "drafts"
    out.mkdir(parents=True, exist_ok=True)
    film = WORK / ("film" if final else "draft-film")
    total = link(cut("cinema" if final else "preview"), film)
    if total != round(LINE["seconds"] * 30):
        raise SystemExit("The shots do not add up to the timeline")
    audio = WORK / "audio"
    if "--links" in flags:
        sys.exit()
    encode(film, out / f"{NAME}-captioned.mp4", True, audio / "mix.wav", total, final)
    if final and "--captions-only" not in flags:
        encode(film, out / f"{NAME}-clean.mp4", False, audio / "mix.wav", total, final)
        encode(film, out / f"{NAME}-no-music.mp4", True, audio / "mix-no-music.wav", total, final)
