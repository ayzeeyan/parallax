"""Host side of the Prism renderer: identity, scene bundles and the native process.

Blender evaluates a production once into a bundle. The renderer in studio/prism then traces
any frames, sizes and sample counts from it. core.render owns stamps, resume and timing.
"""

import contextlib
import hashlib
import json
import os
import shutil
import subprocess
import time
from pathlib import Path

from studio import core

CRATE = core.ROOT / "studio/prism"
EXPORTER = core.ROOT / "studio/prism_export.py"
SHADER = CRATE / "src/trace.wgsl"
CLASSIC = CRATE / "reference/trace-0d.wgsl"
LOCK = core.ROOT / ".cache/prism.lock"
PAUSE = core.ROOT / ".cache/prism.pause"
KEEP = 3  # recent bundles per project, each roughly 150 MB for the optical assembly
SOURCES = [EXPORTER, core.ROOT / "studio/prism.py", CRATE / "Cargo.toml", CRATE / "Cargo.lock"]


def sources():
    return [*SOURCES, CLASSIC, *sorted((CRATE / "src").glob("*"))]


def binary():
    name = "prism.exe" if os.name == "nt" else "prism"
    return CRATE / "target/release" / name


def compile_renderer():
    """Cargo is a fast no-op when nothing changed. A finished build works without Rust."""
    cargo = shutil.which("cargo")
    if not cargo:
        if binary().exists():
            return
        raise ValueError("Prism needs Rust once to build. Install rustup, or use --engine cycles.")
    args = [cargo, "build", "--release", "--locked", "--manifest-path", str(CRATE / "Cargo.toml")]
    result = subprocess.run(args, check=False, capture_output=True, encoding="utf8", errors="replace")
    if result.returncode:
        raise RuntimeError(f"Prism build failed\n{result.stderr[-3000:]}")


def bundle_folder(job, root):
    """Everything that changes the scene, and nothing that only changes its sampling."""
    w, h = job["size"]
    skip = ("studio/prism/", "studio/prism.py")
    identity = dict(
        inputs={k: v for k, v in job["inputs"].items() if not k.startswith(skip)},
        aspect=round(w / h, 6),
        **{k: job[k] for k in ("id", "variant", "fps", "count", "seed", "blur", "blender")},
    )
    key = hashlib.sha256(json.dumps(identity, sort_keys=True).encode()).hexdigest()[:16]
    return Path(root) / "renders" / job["id"] / "bundles" / f"{job['variant']}-{key}"


def prepare(job):
    """Build the renderer and record the scene, unless both already match."""
    compile_renderer()
    folder = Path(job["bundle"])
    if (folder / "scene.json").exists():  # written last, so it marks a complete bundle
        os.utime(folder)
        return
    folder.mkdir(parents=True, exist_ok=True)
    plan = folder / "export.json"
    core.write(plan, dict(job, worker=str(core.WORKER)))
    blender = core.executable("blender")
    args = [blender, "-b", "--factory-startup", "--python-exit-code", "7", "-P", str(EXPORTER), "--", str(plan)]
    started = time.perf_counter()
    result = subprocess.run(
        args, check=False, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding="utf8", errors="replace"
    )
    (folder / "export.log").write_text(result.stdout, encoding="utf8")
    if result.returncode or not (folder / "scene.json").exists():
        tail = "\n".join(result.stdout.splitlines()[-12:])
        raise RuntimeError(f"Scene export failed. See {folder / 'export.log'}\n{tail}")
    line = next((s for s in result.stdout.splitlines() if s.startswith("PRISM ")), "")
    print(f"Recorded scene in {time.perf_counter() - started:.1f}s. {line[6:]}", flush=True)
    for line in result.stdout.splitlines():
        if line.startswith("PRISM-NOTE "):
            print(f"Check material {line[11:]}", flush=True)
    others = [p for p in folder.parent.iterdir() if p != folder and (p / "scene.json").exists()]
    for old in sorted(others, key=lambda p: p.stat().st_mtime, reverse=True)[KEEP - 1 :]:
        shutil.rmtree(old, ignore_errors=True)


def command(plan):
    return [str(binary()), str(plan)]


def options(job=(), workload="performance"):
    """Plan values that locate machine-specific pieces or pace the work. None of them change a pixel."""
    shared = Path(core.executable("blender")).parent / "blender.shared"
    pace = dict(core.read(core.ROOT / "config/workloads.json")[workload], pause=str(PAUSE))
    return dict(shader=str(CLASSIC if "classic" in job else SHADER), oidn=str(shared), workload=pace)


@contextlib.contextmanager
def sole_use():
    """One Prism render at a time. The system releases the lock even if this process dies."""
    LOCK.parent.mkdir(parents=True, exist_ok=True)
    with LOCK.open("a+b") as f:
        f.seek(0)
        try:
            if os.name == "nt":
                import msvcrt

                msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl

                fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            raise ValueError("Another Prism render is running. Wait for it, or stop it first.") from None
        yield


def pause(hold):
    if hold:
        PAUSE.parent.mkdir(parents=True, exist_ok=True)
        PAUSE.touch()
        print("Prism will hold after the current frame, and new renders will wait. Continue with: python studio.py unpause")
    else:
        PAUSE.unlink(missing_ok=True)
        print("Prism may continue.")


def environment():
    # Blender 5.3 ships only the second-generation Level Zero adapter for its GPU denoiser.
    return dict(os.environ, UR_LOADER_USE_LEVEL_ZERO_V2="1")
