"""Package benchmark stills and videos for a blind visual review."""

from __future__ import annotations

import argparse
import json
import secrets
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Iterable

from PIL import Image


PARTICIPANTS = ("001-astra", "001-opus", "001-sonnet")
IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".webp"}
VIDEO_SUFFIXES = {".mp4"}


def collect_submissions(
    root: Path,
    *,
    output: Path,
    key_file: Path,
    ffmpeg: str = "ffmpeg",
    ffprobe: str = "ffprobe",
    participants: Iterable[str] = PARTICIPANTS,
) -> dict[str, str]:
    """Copy sanitized media to randomly assigned anonymous folders.

    The private mapping is returned for the caller and written to key_file.
    The blind output contains media only, with generic file names.
    """
    root, output, key_file = root.resolve(), output.resolve(), key_file.resolve()
    participants = tuple(participants)
    if len(participants) != len(set(participants)) or not participants:
        raise ValueError("Participant IDs must be a non-empty unique list")
    if key_file.is_relative_to(output):
        raise ValueError("Keep the private key outside the blind folder")
    if output.exists() or key_file.exists():
        raise FileExistsError("Blind output or private key already exists")

    sources: dict[str, list[Path]] = {}
    for participant in participants:
        folder = root / "exports" / participant / "submission"
        if not folder.is_dir():
            raise FileNotFoundError(f"Missing submission folder: {folder}")
        media = sorted(
            p for p in folder.rglob("*")
            if p.is_file() and p.suffix.lower() in IMAGE_SUFFIXES | VIDEO_SUFFIXES
        )
        if not media:
            raise ValueError(f"No supported stills or MP4 found in {folder}")
        sources[participant] = media

    assignments = list(participants)
    secrets.SystemRandom().shuffle(assignments)
    mapping = {participant: f"anonymous-{index:02d}" for index, participant in enumerate(assignments, 1)}
    output.mkdir(parents=True)
    key_file.parent.mkdir(parents=True, exist_ok=True)
    try:
        for participant, media in sources.items():
            blind_folder = output / mapping[participant]
            blind_folder.mkdir()
            for index, source in enumerate(media, 1):
                destination = blind_folder / f"asset-{index:03d}{source.suffix.lower()}"
                if source.suffix.lower() in IMAGE_SUFFIXES:
                    _sanitize_image(source, destination)
                else:
                    _sanitize_video(source, destination, ffmpeg, ffprobe)
        key_file.write_text(json.dumps(mapping, indent=2) + "\n", encoding="utf-8")
    except Exception:
        shutil.rmtree(output, ignore_errors=True)
        key_file.unlink(missing_ok=True)
        raise
    return mapping


def _sanitize_image(source: Path, destination: Path) -> None:
    with Image.open(source) as image:
        if getattr(image, "is_animated", False):
            raise ValueError(f"Animated still image is unsupported: {source}")
        image.load()
        image.info.clear()
        image.save(destination, format=image.format, **_image_save_options(image.format))


def _image_save_options(fmt: str) -> dict:
    if fmt == "JPEG":
        return {"quality": 100, "subsampling": 0}
    if fmt == "WEBP":
        return {"lossless": True}
    return {}


def _sanitize_video(source: Path, destination: Path, ffmpeg: str, ffprobe: str) -> None:
    subprocess.run(
        [ffmpeg, "-hide_banner", "-loglevel", "error", "-y", "-i", str(source),
         "-map", "0:v:0", "-map", "0:a?", "-map_metadata", "-1",
         "-map_metadata:s:v:0", "-1", "-map_metadata:s:a:0", "-1", "-map_chapters", "-1",
         "-c", "copy", str(destination)],
        check=True,
    )
    result = subprocess.run(
        [ffprobe, "-v", "error", "-show_entries", "format=duration", "-of", "json", str(destination)],
        check=True, capture_output=True, text=True,
    )
    details = json.loads(result.stdout)
    if float(details.get("format", {}).get("duration", 0)) <= 0:
        raise ValueError(f"Video has no valid duration: {source}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1], help="Parallax repository root")
    parser.add_argument("--output", type=Path, help="Blind media folder (default: reports/benchmark-001/blind)")
    parser.add_argument("--key-file", type=Path, help="Private identity map (default: reports/benchmark-001/private-key.json)")
    parser.add_argument("--ffmpeg", default="ffmpeg", help="FFmpeg executable")
    parser.add_argument("--ffprobe", default="ffprobe", help="FFprobe executable")
    args = parser.parse_args(argv)
    report_dir = args.root / "reports" / "benchmark-001"
    output = args.output or report_dir / "blind"
    key_file = args.key_file or report_dir / "private-key.json"
    try:
        collect_submissions(args.root, output=output, key_file=key_file, ffmpeg=args.ffmpeg, ffprobe=args.ffprobe)
    except (OSError, ValueError, subprocess.SubprocessError, json.JSONDecodeError) as exc:
        print(f"Collection failed: {exc}", file=sys.stderr)
        return 1
    print(f"Blind media written to {output}. Keep the private key at {key_file} outside the review package.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
