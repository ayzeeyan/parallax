"""Write project.json and scene.py for every shot in timeline.json. python post/scaffold.py

Each shot lists only the files it uses, so changing one set renders only its own shots again.
"""

import json
from pathlib import Path

HOME = Path(__file__).resolve().parents[1]
BASE = HOME.relative_to(HOME.parents[1]).as_posix()
OPUS = "benchmarks/001-optical-assembly/opus"
DEPARTMENT = "projects/004-the-department-of-overthinking"
SHARED = [f"{BASE}/kit/{n}.py" for n in ("cell", "robot", "film")] + [f"{DEPARTMENT}/{n}" for n in ("kit/world.py", "kit/motion.py", "assets/MachineSans.ttf", "assets/DocketSans.ttf")]
SHARED += ["projects/001-your-phone-sees-upside-down/kit/stage.py"] + [f"{OPUS}/{n}" for n in ("optics.py", "picture.py", "prescription.json", "scene.py", "shading.py", "shapes.py")]
SCENE = '''import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "kit"))
import film  # noqa: E402


def build(scene, job):
    film.build(HERE, scene, job)
'''


def main(names=()):
    line = json.loads((HOME / "timeline.json").read_text(encoding="utf8"))
    for name, _, seconds in line["shots"]:
        folder = HOME / name
        if names and name not in names:
            continue
        cue = json.loads((folder / "cue.json").read_text(encoding="utf8"))
        inputs = [f"{BASE}/kit/place_{cue['place']}.py", f"{BASE}/{name}/cue.json", *[f"{BASE}/voice/{n}.json" for says in cue.get("says", {}).values() for n, _ in says], *SHARED]
        project = dict(id=f"p005-{name}", title=f"P005 {name}", seconds=seconds, fps=30, seed=5, variants=["film"], inputs=inputs)
        for path, text in ((folder / "project.json", json.dumps(project, indent=1) + "\n"), (folder / "scene.py", SCENE)):
            if not path.exists() or path.read_text(encoding="utf8") != text:
                path.write_text(text, encoding="utf8", newline="\n")


if __name__ == "__main__":
    import sys

    main(sys.argv[1:])
