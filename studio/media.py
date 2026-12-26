"""SDR conversion, sequence integrity, delivery and review media."""

import hashlib
import json
import math
import shutil
import subprocess
import time
from fractions import Fraction
from pathlib import Path

from PIL import Image, ImageDraw

from studio.core import (
    BAD_FRAME,
    digest,
    executable,
    frame_path,
    output,
    verified,
    write,
)

# PNG is already display-referred. Transfer conversion is separate from the AgX look.
TO_709 = (
    "format=gbrp16le,zscale=matrixin=gbr:transferin=iec61966-2-1:primariesin=709:"
    "rangein=full:matrix=709:transfer=709:primaries=709:range=limited:"
    "dither=error_diffusion,format=yuv420p"
)
# Phones and browsers show Rec.709 code values as they are. This keeps display values unchanged, so blacks stay black there.
TO_WEB = TO_709.replace("transferin=iec61966-2-1", "transferin=709")
TO_SRGB = (
    "zscale=matrixin=709:transferin=709:primariesin=709:rangein=limited:"
    "matrix=gbr:transfer=iec61966-2-1:primaries=709:range=full,format=gbrp,format=rgb24"
)


def scaling(hd):
    if not hd:
        return ""
    return f"format=gbrp16le,zscale=w=1080:h=1920:filter={hd},"


def overlay_key(path, frames, size):
    checksum = hashlib.sha256()
    sources = (path / f"{n:06}.png" for n in frames) if path.is_dir() else [path]
    for source in sources:
        with Image.open(source) as image:
            if image.format != "PNG" or image.mode != "RGBA" or list(image.size) != size:
                raise ValueError(f"Expected RGBA PNG {size} at {source}")
            image.verify()
        checksum.update(digest(source).encode())
    return checksum.hexdigest()[:12]


def encode_command(job, frames, dest, encoder, delivery, hd=None, overlay=None):
    options = (
        ["-crf", "14" if delivery else "17", "-preset", "slow" if delivery else "medium"]
        if encoder == "libx264"
        else ["-global_quality", "15" if delivery else "18", "-preset", "slow"]
    )
    filters = ["-vf", scaling(hd) + TO_709]
    if overlay:
        # Composite straight-alpha graphics in display RGB after scaling the plate.
        filters = ["-framerate", str(job["fps"])]
        if overlay.is_dir():
            filters += [
                "-start_number",
                str(frames[0]),
                "-start_number_range",
                "1",
                "-i",
                str(overlay / "%06d.png"),
            ]
        else:
            filters += ["-f", "image2", "-pattern_type", "none", "-i", str(overlay)]
        filters += [
            "-filter_complex",
            f"[0:v]{scaling(hd)}format=gbrp[plate];[1:v]format=gbrap[graphics];"
            f"[plate][graphics]overlay=format=gbrp:alpha=straight,{TO_709}",
        ]
    return [
        executable("ffmpeg"),
        "-hide_banner",
        "-v",
        "error",
        "-xerror",
        "-y",
        "-framerate",
        str(job["fps"]),
        "-start_number",
        str(frames[0]),
        "-start_number_range",
        "1",
        "-i",
        str(Path(job["folder"]) / "%06d.png"),
        *filters,
        "-frames:v",
        str(len(frames)),
        "-c:v",
        encoder,
        *options,
        "-pix_fmt",
        "yuv420p",
        "-color_range",
        "tv",
        "-colorspace",
        "bt709",
        "-color_primaries",
        "bt709",
        "-color_trc",
        "bt709",
        "-movflags",
        "+faststart",
        "-an",
        str(dest),
    ]


def check_stream(stream, job, count):
    expected = dict(
        width=job["size"][0],
        height=job["size"][1],
        codec_name="h264",
        pix_fmt="yuv420p",
        color_range="tv",
        color_space="bt709",
        color_transfer="bt709",
        color_primaries="bt709",
        nb_read_frames=str(count),
    )
    invalid = [
        f"{k}: {stream.get(k)} expected {value}"
        for k, value in expected.items()
        if stream.get(k) != value
    ]
    for rate in ("avg_frame_rate", "r_frame_rate"):
        value = stream.get(rate, "0/1")
        if value.endswith("/0") or Fraction(value) != job["fps"]:
            invalid.append(f"Unexpected {rate} {value}")
    duration = float(stream.get("duration", -1))
    if not math.isclose(duration, count / job["fps"], abs_tol=0.001):
        invalid.append(f"Unexpected duration {duration}")
    if invalid:
        raise ValueError(", ".join(invalid))


def probe(path, job, count):
    raw = output(
        [
            executable("ffprobe"),
            "-v",
            "error",
            "-select_streams",
            "v:0",
            "-count_frames",
            "-show_streams",
            "-of",
            "json",
            str(path),
        ]
    )
    streams = json.loads(raw)["streams"]
    if not streams:
        raise ValueError("Missing video stream")
    check_stream(streams[0], job, count)
    return streams[0]


def encode(job, frames, dest, encoder, delivery, hd=None, overlay=None):
    dest.parent.mkdir(parents=True, exist_ok=True)
    temp = dest.with_suffix(".part.mp4")
    args = encode_command(job, frames, temp, encoder, delivery, hd, overlay)
    start = time.perf_counter()
    output(args)
    elapsed = time.perf_counter() - start
    stream = probe(temp, dict(job, size=[1080, 1920]) if hd else job, len(frames))
    temp.replace(dest)
    print(f"{dest}  {elapsed:.3f}s  {len(frames) / elapsed:.2f} fps")
    return dict(
        path=str(dest),
        bytes=dest.stat().st_size,
        seconds=elapsed,
        fps=len(frames) / elapsed,
        stream=stream,
        command=args,
    )


def video_images(path, size):
    args = [
        executable("ffmpeg"),
        "-v",
        "error",
        "-xerror",
        "-i",
        str(path),
        "-map",
        "0:v:0",
        "-vf",
        TO_SRGB,
        "-fps_mode",
        "passthrough",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-",
    ]
    with subprocess.Popen(args, stdout=subprocess.PIPE) as proc:
        try:
            length = size[0] * size[1] * 3
            while data := proc.stdout.read(length):
                if len(data) != length:
                    raise ValueError("Truncated video decode")
                yield Image.frombytes("RGB", tuple(size), data)
            if proc.wait():
                raise RuntimeError("Video decode failed")
        finally:
            if proc.poll() is None:
                proc.terminate()


def sample_indices(frames, limit=9):
    n = min(len(frames), limit)
    return [frames[round(i * (len(frames) - 1) / max(1, n - 1))] for i in range(n)]


def review(samples, folder, safe):
    folder.mkdir(parents=True, exist_ok=True)
    w, h = samples[0][1].size
    cols = min(3, len(samples))
    tw, th = 216, round(216 * h / w)
    sheet = Image.new("RGB", (cols * tw, math.ceil(len(samples) / cols) * (th + 20)), (12, 16, 22))
    draw = ImageDraw.Draw(sheet)
    for i, (n, im) in enumerate(samples):
        x, y = (i % cols) * tw, (i // cols) * (th + 20)
        sheet.paste(im.resize((tw, th), Image.Resampling.LANCZOS), (x, y))
        draw.text((x + 8, y + th + 3), f"{n:06}", fill="white")
    sheet.save(folder / "contact.png")
    mobile = samples[len(samples) // 2][1].resize(
        (360, round(360 * h / w)), Image.Resampling.LANCZOS
    )
    mobile.save(folder / "mobile.png")
    if safe:
        mw, mh = mobile.size
        ImageDraw.Draw(mobile).rectangle(
            (0.08 * mw, 0.1 * mh, 0.85 * mw, 0.8 * mh), outline="#52ffd9", width=2
        )
        mobile.save(folder / "safe.png")


def inspect_frames(job, frames, args, report, folder):
    video = getattr(args, "video", None)
    if video:
        report["video"] = probe(video, job, len(frames))
        source = video_images(video, job["size"])
    picks = sample_indices(frames) if args.command == "inspect" else []
    previous = None
    samples = []
    for n in frames:
        try:
            im = next(source) if video else verified(job, n)
        except (StopIteration, *BAD_FRAME) as exc:
            report["errors"].append(f"Frame {n}: {exc or 'missing'}")
            previous = None
            continue
        key = hashlib.sha256(im.tobytes()).digest()
        if key == previous and not getattr(args, "allow_holds", False):
            report["warnings"].append(f"Frame {n} repeats predecessor")
        previous = key
        if not getattr(args, "allow_black", False) and im.convert("L").getextrema()[1] <= 1:
            report["warnings"].append(f"Frame {n} appears black")
        if n in picks:
            samples.append((n, im))
    if video and next(source, None) is not None:
        source.close()
        report["errors"].append("Extra video frames")
    if samples and not report["errors"]:
        review(samples, folder, args.safe)
        for n, im in samples:
            path = folder / f"still-{n:06}.png"
            if video:
                im.save(path)
            else:
                shutil.copyfile(frame_path(job, n), path)
        print(folder)


def process(args, job, frames):
    hd = getattr(args, "hd", None)
    overlay = getattr(args, "overlay", None)
    if hd and job["size"][0] * 16 != job["size"][1] * 9:
        raise ValueError("--hd requires a 9:16 source")
    if hd and args.command != "export" and not args.video:
        raise ValueError("Use --hd with export or --video")
    size = [1080, 1920] if hd else job["size"]
    name = f"{job['profile']}-{job['variant']}-{job['key']}"
    if len(frames) != job["count"]:
        name += f"-{frames[0]:06}-{frames[-1]:06}"
    kind = "sequence"
    if getattr(args, "video", None):
        kind = "video-" + args.video.stem
    if args.command == "export":
        kind = args.encoder + ("-delivery" if args.delivery else "")
        if overlay:
            kind += "-overlay-" + overlay_key(overlay, frames, size)
    if hd:
        kind += "-hd-" + hd
    root = args.output.resolve()
    folder = root / "previews" / job["id"] / name / kind
    path = root / "reports/generated" / job["id"] / name / f"{args.command}-{kind}.json"
    report = dict(
        job=job,
        first=frames[0],
        last=frames[-1],
        duration=len(frames) / job["fps"],
        errors=[],
        warnings=[],
    )
    try:
        review_job = dict(job, size=size) if getattr(args, "video", None) else job
        inspect_frames(review_job, frames, args, report, folder)
        if args.command == "export" and not report["errors"]:
            dest = root / "exports" / job["id"] / f"{name}-{kind}.mp4"
            report["encoding"] = encode(job, frames, dest, args.encoder, args.delivery, hd, overlay)
    except (OSError, ValueError, RuntimeError) as exc:
        report["errors"].append(str(exc))
    write(path, report)
    print(f"{path}  {len(report['warnings'])} warnings")
    if report["errors"]:
        raise ValueError(f"{len(report['errors'])} errors. First: {report['errors'][0]}")
