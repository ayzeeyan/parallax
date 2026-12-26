"""Shot 1. The Production 001 opening in 3.6 s instead of 6. Moves at once, assembles, and is gone."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "kit"))
import original

build = original.load("chip").build
