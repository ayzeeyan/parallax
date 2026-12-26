"""Load a Production 001 scene untouched and play it on the Production 001B clock."""

import importlib.util
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
P001 = HERE.parents[1] / "001-your-phone-sees-upside-down"
sys.path[:0] = [str(HERE), str(P001 / "kit")]
import warp  # noqa: E402


def load(shot):
    spec = importlib.util.spec_from_file_location("p001_" + shot, P001 / shot / "scene.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.times = warp.retimed(shot, module.times)
    return module
