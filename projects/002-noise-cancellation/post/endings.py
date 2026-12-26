"""Alternative last lines on the finished footage, from 32 s on. python post/endings.py. Writes exports/p002/alternate-endings."""

import json
import subprocess
import sys
from pathlib import Path

import soundfile as sf

HOME = Path(__file__).resolve().parents[1]
ROOT = HOME.parents[1]
sys.path[:0] = [str(ROOT), str(HOME / "post")]
import assemble  # noqa: E402
import captions as local  # noqa: E402
import narrate  # noqa: E402
import score  # noqa: E402
from studio import captions, grade  # noqa: E402

WORK, OUT = ROOT / "renders/p002", ROOT / "exports/p002/alternate-endings"
FROM = 32.0

if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    data = json.loads((HOME / "endings.json").read_text(encoding="utf8"))
    data.pop("note")
    voice = json.loads((HOME / "script.json").read_text(encoding="utf8"))["voice"]
    face, first = captions.Type(HOME / "assets/MonaSans.ttf"), round(FROM * 30) + 1
    cube = grade.cube(WORK / "parallax.cube", **assemble.FINISH).relative_to(ROOT).as_posix()
    for name, item in data.items():
        folder = WORK / "endings" / name
        (folder / "voice").mkdir(parents=True, exist_ok=True)
        narrate.OUT = folder / "voice"
        narrate.speak(dict(voice=voice, lines=item["lines"]))
        narrate.align(dict(lines=item["lines"]))
        words = json.loads((folder / "voice/words.json").read_text(encoding="utf8"))
        for key, _, _ in item["lines"]:  # score.narration reads one folder
            (WORK / f"voice/alt-{name}-{key}.wav").write_bytes((folder / f"voice/{key}.wav").read_bytes())
        starts = {k: v for k, v in score.LINE["voice"].items() if v < 33}
        starts |= {f"alt-{name}-{k}": v for k, v in item["voice"].items()}
        score.master(score.assemble(starts)[0], folder / "mix.wav")
        a, rate = sf.read(folder / "mix.wav")
        sf.write(folder / "cut.wav", a[round(FROM * rate) :], rate, subtype="PCM_24")
        blocks = captions.layout(dict(phrases=item["phrases"]), item["voice"], words, face, captions.CLEAN, end=score.LONG)
        base, labels, _, count = local.prepare()
        blocks = [b for b in base if b["on"] < 33] + blocks
        for old in folder.glob("0*.png"):
            old.unlink()
        for n in range(first, count + 1):
            local.frame(blocks, labels, (n - 1) / 30, face).save(folder / f"{n:06}.png", compress_level=1)
        graph = f"[0:v]scale=720:1280:flags=spline,format=gbrp16le,lut3d={cube}:interp=tetrahedral,format=gbrp[p];[2:v]scale=720:1280,format=gbrap[w];[p][w]overlay=format=gbrp:alpha=straight,{assemble.media.TO_WEB}[out]"
        start = ["-framerate", "30", "-start_number", str(first)]
        subprocess.run(["ffmpeg", "-v", "error", "-y", *start, "-i", str(WORK / "film/%06d.png"), "-i", str(folder / "cut.wav"), *start, "-i", str(folder / "%06d.png"),
                        "-filter_complex", graph, "-map", "[out]", "-map", "1:a", "-c:v", "libx264", "-crf", "19", "-pix_fmt", "yuv420p", "-color_range", "tv", "-colorspace", "bt709",
                        "-color_primaries", "bt709", "-color_trc", "bt709", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", str(OUT / f"{name}.mp4")], check=True, cwd=ROOT)  # fmt: skip
        print(name, "done", flush=True)
