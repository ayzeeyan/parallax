"""Shot 4. Recorded upside down, then every row trades places. The low pass is brief."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "kit"))
import original

build = original.load("pixels").build
