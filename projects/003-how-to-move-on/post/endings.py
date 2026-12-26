"""Silent previews of the three endings, from the burst onwards, side by side. python post/endings.py

"film" is the one in use. "wrong-chat" answers the collapse with a second message. "quiet" has no collapse: the machine
politely undoes itself. All three come from kit/story.py through the variant of shot zero, at draft quality.
"""

import subprocess
import sys
from pathlib import Path

HOME = Path(__file__).resolve().parents[1]
ROOT = HOME.parents[1]
sys.path[:0] = [str(ROOT), str(HOME / "post")]
import assemble  # noqa: E402
from studio.core import settings  # noqa: E402

NAMES = ("film", "wrong-chat", "quiet")

if __name__ == "__main__":
    out, inputs = assemble.OUT / "alternate-endings", []
    out.mkdir(parents=True, exist_ok=True)
    for name in NAMES:
        args = ["p003-zero", "--engine", "prism", "--profile", "draft", "--variant", name]
        subprocess.run([sys.executable, "studio.py", "render", *args, "--resume"], cwd=ROOT, check=True, stdout=subprocess.DEVNULL)
        job = settings(assemble.cli.parser().parse_args(["export", *args]))
        inputs += ["-framerate", "30", "-i", str(Path(job["folder"]) / "%06d.png")]
    big = ";".join(f"[{i}:v]scale=540:960:flags=lanczos[v{i}]" for i in range(3))
    tags = ["-c:v", "libx264", "-crf", "20", "-pix_fmt", "yuv420p", "-movflags", "+faststart"]
    subprocess.run(["ffmpeg", "-hide_banner", "-v", "error", "-y", *inputs, "-filter_complex", f"{big};[v0][v1][v2]hstack=3[o]", "-map", "[o]", *tags, str(out / "film-wrong-chat-quiet.mp4")], check=True)
    print(out)
