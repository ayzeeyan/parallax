"""Render the shots. python post/render.py [profile] [workload] [shot ...]. Safe to interrupt and repeat."""

import json
import subprocess
import sys
import time
from pathlib import Path

HOME = Path(__file__).resolve().parents[1]
ROOT = HOME.parents[1]

if __name__ == "__main__":
    profile, workload, *only = [*sys.argv[1:], *["cinema", "balanced"][len(sys.argv) - 1 :]]
    line = json.loads((HOME / "timeline.json").read_text(encoding="utf8"))
    for shot, _, seconds in line["shots"]:
        if only and shot not in only:
            continue
        start = time.perf_counter()
        args = ["render", f"p003-{shot}", "--engine", "prism", "--profile", profile, "--workload", workload, "--resume"]
        if shot in line["still_from"]:
            args += ["--frames", f"1-{line['still_from'][shot]}"]
        code = subprocess.run([sys.executable, "studio.py", *args], cwd=ROOT, check=False).returncode
        print(f"SHOT {shot} {profile} {workload} exit {code} {time.perf_counter() - start:.0f}s", flush=True)
        if code:
            sys.exit(code)
