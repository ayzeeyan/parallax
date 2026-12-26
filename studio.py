"""Headless production CLI for Parallax."""

import argparse
import platform
import subprocess
import sys
from pathlib import Path

from studio.core import (
    ROOT,
    executable,
    output,
    projects,
    read,
    render,
    selection,
    settings,
    write,
)


def parser():
    p = argparse.ArgumentParser(description=__doc__)
    commands = p.add_subparsers(dest="command", required=True)
    commands.add_parser("doctor", help="show tool versions and enumerate Cycles devices")
    commands.add_parser("list", help="discover productions and variants")
    commands.add_parser("benchmark", help="time three preview frames on CPU, oneAPI and EEVEE")
    commands.add_parser("pause", help="hold a running Prism render after its current frame")
    commands.add_parser("unpause", help="let a paused Prism render continue")
    from studio import storage

    storage.add_parser(commands)
    for action, help_text in [
        ("build", "save an editable scene without rendering"),
        ("render", "render lossless PNGs"),
        ("estimate", "forecast resume time, sampling up to 3 frames if no timings exist"),
        ("validate", "check frames or --video"),
        ("inspect", "validate and sample stills, sheet and mobile view"),
        ("export", "encode and verify a silent H.264 MP4"),
    ]:
        cmd = commands.add_parser(action, help=help_text)
        cmd.add_argument("project", help="project ID from list")
        cmd.add_argument(
            "--profile", choices=list(read(ROOT / "config/profiles.json")), default="preview"
        )
        cmd.add_argument("--engine", choices=["cycles", "eevee", "prism"], default="cycles", help="prism is the fast path tracer")
        cmd.add_argument(
            "--device",
            choices=["cpu", "oneapi"],
            help="Cycles only, default from config/local.json or CPU",
        )
        cmd.add_argument("--variant", help="named composition")
        cmd.add_argument("--output", type=Path, default=ROOT, help="root for generated folders")
        cmd.add_argument("--fps", type=int, choices=(24, 30, 60))
        cmd.add_argument("--size", help="override dimensions, e.g. 720x1280")
        cmd.add_argument("--samples", type=int)
        cmd.add_argument("--blur", action=argparse.BooleanOptionalAction)
        cmd.add_argument("--denoise", action=argparse.BooleanOptionalAction, help="Cycles only")
        cmd.add_argument("--prefilter", choices=["accurate", "fast", "none"])
        cmd.add_argument("--gpu-denoise", action="store_true", help="oneAPI OpenImageDenoise")
        cmd.add_argument(
            "--noise-threshold", type=float, help="Cycles adaptive sampling, 0 for fixed"
        )
        cmd.add_argument("--min-samples", type=int, help="Cycles adaptive minimum, 0 for auto")
        group = cmd.add_mutually_exclusive_group()
        group.add_argument("--frame", type=int, help="one frame, starting at 1")
        group.add_argument("--frames", help="inclusive range, e.g. 10-24")
        if action == "estimate":
            cmd.add_argument(
                "--probe",
                type=int,
                choices=range(10),
                help="measure this many missing frames, 0 for history only",
            )
        if action == "render":
            cmd.add_argument(
                "--workload",
                choices=list(read(ROOT / "config/workloads.json")),
                default="balanced",
                help="Prism only, how hard to push the machine. Pixels are the same for all",
            )
            cmd.add_argument(
                "--resume", action="store_true", help="verify and reuse matching frames"
            )
            cmd.add_argument("--save", action="store_true", help="also save scene.blend")
        if action in ("validate", "inspect"):
            cmd.add_argument(
                "--video", type=Path, help="check encoded selection instead of sequence"
            )
            cmd.add_argument("--allow-black", action="store_true")
            cmd.add_argument("--allow-holds", action="store_true")
        if action in ("export", "validate", "inspect"):
            cmd.add_argument(
                "--hd",
                nargs="?",
                const="spline36",
                choices=["spline36", "lanczos", "bicubic"],
                help="scale export to 1080x1920, or expect HD --video",
            )
        if action == "inspect":
            cmd.add_argument(
                "--safe", action="store_true", help="also draw a development safety guide"
            )
        if action == "export":
            cmd.add_argument(
                "--overlay",
                type=Path,
                help="output-sized RGBA PNG or directory of six-digit PNG frames",
            )
            cmd.add_argument("--encoder", choices=["libx264", "h264_qsv"], default="libx264")
            cmd.add_argument("--delivery", action="store_true", help="use higher quality settings")
    return p


def doctor():
    import PIL

    print(platform.platform(), sys.version, "Pillow", PIL.__version__, flush=True)
    for name in ("ffmpeg", "ffprobe"):
        path = executable(name)
        print(path, output([path, "-version"]).splitlines()[0], flush=True)
    blender = executable("blender")
    print(blender, flush=True)
    subprocess.run(
        [
            blender,
            "-b",
            "--factory-startup",
            "--python-exit-code",
            "7",
            "--python-expr",
            "import bpy,sys; print(sys.version); "
            "p=bpy.context.preferences.addons['cycles'].preferences; p.refresh_devices(); "
            "print([(d.name,d.type) for d in p.devices])",
        ],
        check=True,
    )


def benchmark():
    results = {}
    for name, options in [
        ("cpu", ["--device", "cpu"]),
        ("oneapi", ["--device", "oneapi"]),
        ("eevee", ["--engine", "eevee"]),
    ]:
        args = parser().parse_args(
            ["render", "000", "--output", str(ROOT / "reports/generated/bench"), *options]
        )
        job = settings(args)
        try:
            results[name] = dict(job=job, stats=render(job, range(33, 36)))
        except (RuntimeError, OSError, ValueError) as exc:
            results[name] = dict(error=str(exc))
        write(ROOT / "reports/generated/benchmark.json", results)
    if any("error" in r for r in results.values()):
        raise RuntimeError("One or more paths unavailable. Check reports/generated/benchmark.json")


def main(argv=None):
    args = parser().parse_args(argv)
    if args.command == "doctor":
        return doctor()
    if args.command == "list":
        for key, (_, data) in projects().items():
            print(key, data["title"], ", ".join(data.get("variants", ["reserved"])))
        return
    if args.command in ("pause", "unpause"):
        from studio import prism

        return prism.pause(args.command == "pause")
    if args.command == "benchmark":
        return benchmark()
    if args.command == "storage":
        from studio import storage

        return storage.run(args)
    job = settings(args)
    frames = selection(job["count"], args.frame, args.frames)
    if args.command == "build":
        return render(job, frames, save=True, build_only=True)
    if args.command == "render":
        render(job, frames, args.resume, args.save, workload=args.workload)
        if args.output.resolve() == ROOT:
            from studio import storage

            storage.retire(args.project)
        return
    if args.command == "estimate":
        from studio.estimate import estimate

        return estimate(job, frames, args.probe)
    from studio.media import process

    process(args, job, frames)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, RuntimeError, OSError, subprocess.SubprocessError) as exc:
        sys.exit(f"Parallax error: {exc}")
    except KeyboardInterrupt:
        sys.exit("Interrupted. Use render with the same options and --resume.")
