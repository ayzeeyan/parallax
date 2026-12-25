"""Render every shot in order. python post/render.py [profile] [workload] [shot ...]. Safe to interrupt and repeat."""

import json
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[1]

if __name__ == "__main__":
    profile, workload, *only = [*sys.argv[1:], *["cinema", "balanced"][len(sys.argv) - 1 :]]
    for shot, _, _ in json.loads((HERE / "timeline.json").read_text())["shots"]:
        if only and shot not in only:
            continue
        start = time.perf_counter()
        args = ["render", shot, "--engine", "prism", "--profile", profile, "--workload", workload, "--resume"]
        code = subprocess.run([sys.executable, "studio.py", *args], cwd=ROOT, check=False).returncode
        print(f"SHOT {shot} {profile} exit {code} {time.perf_counter() - start:.0f}s", flush=True)
        if code:
            sys.exit(code)
