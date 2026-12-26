"""Render the four new shots. python post/render.py [profile] [workload] [shot ...]. Safe to interrupt and repeat."""

import json
import subprocess
import sys
import time
from pathlib import Path

HOME = Path(__file__).resolve().parents[1]
ROOT = HOME.parents[1]

if __name__ == "__main__":
    profile, workload, *only = [*sys.argv[1:], *["cinema", "eco"][len(sys.argv) - 1 :]]
    for shot, source, _, _ in json.loads((HOME / "timeline.json").read_text(encoding="utf8"))["shots"]:
        if source != "render" or (only and shot not in only):
            continue
        start = time.perf_counter()
        args = ["render", f"p001b-{shot}", "--engine", "prism", "--profile", profile, "--workload", workload, "--resume"]
        code = subprocess.run([sys.executable, "studio.py", *args], cwd=ROOT, check=False).returncode
        print(f"SHOT {shot} {profile} {workload} exit {code} {time.perf_counter() - start:.0f}s", flush=True)
        if code:
            sys.exit(code)
