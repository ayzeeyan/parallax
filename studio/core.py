"""Project discovery, frame semantics and validated render transactions."""

import hashlib
import json
import os
import re
import shutil
import subprocess
import time
import uuid
from fractions import Fraction
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
WORKER = ROOT / "studio/blender.py"
ENGINES = dict(cycles="CYCLES", eevee="BLENDER_EEVEE", prism="PRISM")
PRISM_PATHS = dict(bounces=4, glass=22)  # opaque bounces and glass surfaces per light path


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(data, indent=2) + "\n", encoding="utf8")
    tmp.replace(path)


def executable(name):
    key = "PARALLAX_" + name.upper()
    override = os.getenv(key)
    if override:
        found = shutil.which(override)
    else:
        found = shutil.which(name)
        if name == "blender" and not found:
            base = Path(os.getenv("ProgramFiles", "C:/Program Files")) / "Blender Foundation"
            found = max(
                base.glob("Blender */blender.exe"),
                default=None,
                key=lambda p: tuple(map(int, re.findall(r"\d+", p.parent.name))),
            )
    if not found:
        raise ValueError(f"Cannot locate {name}. Set {key} to its executable path.")
    return str(Path(found).absolute())


def output(args):
    result = subprocess.run(
        args, check=False, capture_output=True, encoding="utf8", errors="replace"
    )
    if result.returncode:
        raise RuntimeError(f"{args[0]} exited {result.returncode}: {result.stderr[-1500:]}")
    return result.stdout


def projects(root=ROOT):
    result = {}
    for pattern in (
        "projects/*/project.json",
        "projects/*/*/project.json",
        "benchmarks/*/project.json",
        "benchmarks/*/*/project.json",
    ):
        for path in sorted(root.glob(pattern)):
            data = read(path)
            key = data["id"]
            if key in result or not re.fullmatch(r"[a-z0-9][a-z0-9-]*", key):
                raise ValueError(f"Duplicate or invalid project ID in {path}")
            result[key] = (path.parent, data)
    return result


def frame_count(seconds, fps):
    n = Fraction(str(seconds)) * fps
    if n.denominator != 1 or n < 1:
        raise ValueError("Duration must span a positive whole number of frames")
    return int(n)


def selection(count, frame=None, frames=None):
    if frames:
        if not re.fullmatch(r"\d+-\d+", frames):
            raise ValueError("Use --frames START-END (inclusive)")
        start, end = map(int, frames.split("-"))
    elif frame is not None:
        start = end = frame
    else:
        start, end = 1, count
    if not 1 <= start <= end <= count:
        raise ValueError(f"Expected ordered frames in 1..{count}")
    return range(start, end + 1)


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def default_device():
    config = ROOT / "config/local.json"
    value = read(config).get("device", "cpu") if config.exists() else "cpu"
    if value not in ("oneapi", "cpu"):
        raise ValueError("Expected cpu or oneapi in config/local.json")
    return value


def settings(args):
    item = projects().get(args.project)
    if not item:
        raise ValueError("Unknown project. Try python studio.py list")
    folder, data = item
    if "seconds" not in data:
        raise ValueError("Reserved workspace. No scene assigned yet.")
    variant = args.variant or data["variants"][0]
    if variant not in data["variants"] or not re.fullmatch("[a-z0-9-]+", variant):
        raise ValueError(f"Choose a variant from {data['variants']}")
    fps = args.fps or data["fps"]
    profile = read(ROOT / "config/profiles.json")[args.profile]
    if args.size:
        profile["size"] = list(map(int, args.size.lower().split("x")))
    if args.samples is not None:
        profile["samples"] = args.samples
    for option in ("blur", "denoise"):
        value = getattr(args, option, None)
        if value is not None:
            profile[option] = value
    if (
        len(profile["size"]) != 2
        or any(d < 16 or d % 2 for d in profile["size"])
        or profile["samples"] < 1
        or fps not in (24, 30, 60)
    ):
        raise ValueError("Expected even WxH >=16, positive samples, 24/30/60 fps")
    if args.engine == "prism":
        if args.device or args.gpu_denoise:
            raise ValueError("Prism always traces and denoises on the GPU. Omit --device and --gpu-denoise.")
        if args.noise_threshold is not None or args.min_samples is not None:
            raise ValueError("Adaptive sampling requires Cycles.")
        profile.setdefault("prefilter", "FAST")
    elif profile.pop("classic", None):
        raise ValueError("Phase 0D control profiles require --engine prism")
    if args.engine == "eevee":
        if args.device:
            raise ValueError("EEVEE manages its GPU. Omit --device.")
        if args.denoise or args.noise_threshold is not None or args.min_samples is not None:
            raise ValueError("Adaptive sampling and denoising require Cycles.")
        profile["denoise"] = False
    if args.prefilter:
        if not profile["denoise"]:
            raise ValueError("--prefilter requires Cycles denoising")
        profile["prefilter"] = args.prefilter.upper()
    if not profile["denoise"]:
        profile.pop("prefilter", None)
    inputs = [WORKER, folder / "project.json", *sorted(folder.rglob("*.py"))]
    threshold = args.noise_threshold or 0
    minimum = args.min_samples or 0
    if not 0 <= threshold <= 1 or not 0 <= minimum <= profile["samples"]:
        raise ValueError("Expected noise threshold in 0..1 and minimum in 0..samples")
    if minimum and not threshold:
        raise ValueError("--min-samples requires a positive --noise-threshold")
    if threshold:
        profile.update(noise_threshold=threshold, min_samples=minimum)
    tuned = args.engine == "cycles" and (threshold or "prefilter" in profile)
    tuned = tuned or (args.engine == "eevee" and "prefilter" in profile)
    if args.engine == "prism":
        from studio import prism

        inputs.extend(prism.sources())
    adapter = ROOT / "studio/tune.py"
    if args.gpu_denoise:
        if not profile["denoise"] or (args.device or default_device()) != "oneapi":
            raise ValueError("--gpu-denoise requires Cycles oneAPI and denoising")
        profile["gpu_denoise"] = True
        tuned = True
        adapter = ROOT / "studio/gpu_denoise.py"
        inputs.append(adapter)
    if tuned:
        inputs.append(ROOT / "studio/tune.py")
    inputs.extend(ROOT / p for p in data.get("inputs", []))
    version = output([executable("blender"), "--version"]).splitlines()
    job = dict(
        profile,
        id=args.project,
        variant=variant,
        profile=args.profile,
        fps=fps,
        count=frame_count(data["seconds"], fps),
        seed=data["seed"],
        engine=ENGINES[args.engine],
        device=(args.device or default_device()) if args.engine == "cycles" else "graphics",
        blender=version[:5],
        inputs={p.relative_to(ROOT).as_posix(): digest(p) for p in inputs},
    )
    if args.engine == "prism":
        job.update(PRISM_PATHS)
    key = hashlib.sha256(json.dumps(job, sort_keys=True).encode()).hexdigest()[:16]
    job["key"] = key
    job["script"] = str(folder / "scene.py")
    if args.engine == "prism":
        job["bundle"] = str(prism.bundle_folder(job, args.output.resolve()))
    if tuned:
        job["builder"] = job["script"]
        job["script"] = str(adapter)
    job["folder"] = str(
        args.output.resolve() / "renders" / args.project / args.profile / variant / key
    )
    return job


def frame_path(job, n):
    return Path(job["folder"]) / f"{n:06}.png"


def decode(path, size):
    with Image.open(path) as im:
        if im.format != "PNG" or list(im.size) != list(size) or im.mode != "RGB":
            raise ValueError(f"Expected RGB PNG {size}, got {im.format} {im.mode} {im.size}")
        im.verify()
    with Image.open(path) as im:
        im.load()
        return im.copy()


def verified(job, n):
    path = frame_path(job, n)
    stamp = read(path.with_suffix(".json"))
    if stamp["key"] != job["key"] or stamp["frame"] != n or stamp["sha256"] != digest(path):
        raise ValueError("Stale or modified frame")
    return decode(path, job["size"])


BAD_FRAME = (OSError, ValueError, KeyError, TypeError, SyntaxError, EOFError)


def pending(job, frames):
    missing = []
    for n in frames:
        try:
            verified(job, n)
        except BAD_FRAME:
            missing.append(n)
    return missing


def render(job, frames, resume=False, save=False, build_only=False, retries=2, workload="performance"):
    if job["engine"] != "PRISM":
        return _render(job, frames, resume, save, build_only, retries, workload)
    from studio import prism

    with prism.sole_use():
        return _render(job, frames, resume, save, build_only, retries, workload)


def _render(job, frames, resume, save, build_only, retries, workload):
    folder = Path(job["folder"])
    folder.mkdir(parents=True, exist_ok=True)
    todo = [] if build_only else (pending(job, frames) if resume else list(frames))
    if not todo and not save:
        print(f"All {len(frames)} frames verified in {folder}")
        return
    from studio import storage

    storage.preflight(job, len(todo))
    run = uuid.uuid4().hex[:10]
    plan = folder / f"job-{run}.json"
    started = time.perf_counter()
    env = None
    if job["engine"] == "PRISM":
        from studio import prism

        if save:
            raise ValueError("Prism reads scenes through Blender. Save the .blend with --engine cycles.")
        prism.prepare(job)
        write(plan, dict(job, frames=todo, **prism.options(job, workload)))
        args, env = prism.command(plan), prism.environment()
    else:
        write(plan, dict(job, frames=todo, save=save, first=frames[0]))
        args = [
            executable("blender"),
            "-b",
            "--factory-startup",
            "--python-exit-code",
            "7",
            "-P",
            str(WORKER),
            "--",
            str(plan),
        ]
    print(folder, flush=True)
    stats = {"frames": [], "run": run}
    if job["engine"] == "PRISM":
        stats["workload"] = workload
    complete = False
    log = plan.with_suffix(".log")
    with (
        log.open("w", encoding="utf8") as f,
        subprocess.Popen(
            args,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            encoding="utf8",
            errors="replace",
            env=env,
        ) as proc,
    ):
        try:
            for line in proc.stdout:
                f.write(line)
                f.flush()
                if line.startswith("SETUP "):
                    stats["build_s"] = float(line.split()[1])
                    stats["ready_s"] = time.perf_counter() - started
                elif line.startswith("PEAK "):
                    stats["peak_bytes"] = int(line.split()[1])
                elif line.startswith("CPU "):
                    stats["cpu_s"] = float(line.split()[1])
                elif line.startswith("FRAME "):
                    _, raw, seconds = line.split()
                    n = int(raw)
                    if n != todo[len(stats["frames"])]:
                        raise RuntimeError(f"Unexpected worker frame {n}")
                    path = frame_path(job, n)
                    tmp = path.with_suffix(".part.png")
                    decode(tmp, job["size"])
                    checksum = digest(tmp)
                    tmp.replace(path)
                    record = dict(frame=n, seconds=float(seconds), bytes=path.stat().st_size)
                    write(path.with_suffix(".json"), dict(record, key=job["key"], sha256=checksum))
                    stats["frames"].append(record)
                    print(
                        f"{n:06}  {float(seconds):.2f}s  ({len(stats['frames'])}/{len(todo)})",
                        flush=True,
                    )
                elif line.strip() == "COMPLETE":
                    complete = True
                elif "Saved:" not in line and not line.startswith("TIMING "):
                    print(line.rstrip(), flush=True)
            failed = proc.wait() or not complete or len(stats["frames"]) != len(todo)
            if failed and job["engine"] == "PRISM" and stats["frames"] and retries:
                # A driver reset loses the process, not the finished frames.
                stats["wall_s"] = time.perf_counter() - started
                write(folder / f"stats-{run}.json", dict(stats, interrupted=True))
                print(f"GPU process stopped after {len(stats['frames'])} frames. Resuming.", flush=True)
                return _render(job, frames, True, False, False, retries - 1, workload)
            if failed:
                raise RuntimeError(f"Renderer failed (exit {proc.returncode}). See {log}")
        except BaseException:
            if proc.poll() is None:
                proc.terminate()
            raise
    stats["wall_s"] = time.perf_counter() - started
    write(folder / f"stats-{run}.json", stats)
    print(f"Wall time {stats['wall_s']:.2f}s", flush=True)
    return stats
