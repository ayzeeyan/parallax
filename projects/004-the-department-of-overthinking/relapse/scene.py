import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "kit"))
import shots  # noqa: E402


def build(scene, job):
    shots.build(HERE, scene, job)
