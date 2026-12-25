"""Sequential sparse CLI benchmarks with verified resume. Run from the root."""

import runpy
import sys
from pathlib import Path

sys.path.insert(0, str(Path.cwd()))
cli = runpy.run_path("studio.py")
for profile in sys.argv[1:]:
    project, variant = "001-opus", "film"
    extra = []
    if profile == "gpu":
        profile = "balanced"
        root = Path("renders/phase00c/gpu")
        extra = ["--gpu-denoise", "--prefilter", "accurate"]
    else:
        root = Path("renders/phase00c")
    if profile == "gated":
        project, profile = "perf-optics", "balanced"
        frames = [
            1,
            23,
            46,
            50,
            51,
            52,
            53,
            71,
            90,
            113,
            119,
            120,
            121,
            122,
            134,
            150,
            151,
            152,
            156,
            172,
        ]
    elif profile.startswith("plates-"):
        project, variant = "001-astra", "plates"
        profile = profile.removeprefix("plates-")
        frames = [1, 2, 3, 4, 5]
    else:
        frames = [1, 23, 46, 71, 90, 113, 134, 151, 156, 172]
        if profile in ("balanced", "premium"):
            frames = frames[:4] + list(range(85, 97)) + frames[5:]
    args = cli["parser"]().parse_args(
        [
            "render",
            project,
            "--variant",
            variant,
            "--device",
            "oneapi",
            "--profile",
            profile,
            "--output",
            str(root),
            *extra,
        ]
    )
    job = cli["settings"](args)
    cli["render"](job, frames, resume=True)
