"""Local narration with Kokoro-82M (Apache 2.0). One 48 kHz WAV per script line, plus word times.

python projects/001-your-phone-sees-upside-down/post/narrate.py [voice] [speed]
A human recording replaces it by putting <line id>.wav files in the same folder and rerunning with --align.
"""

import json
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import resample_poly

HERE = Path(__file__).resolve().parents[1]
OUT = HERE.parents[1] / "renders/p001/voice"
CACHE = Path.home() / ".cache/kokoro"


def speak(script, voice, speed, out):
    from kokoro_onnx import Kokoro

    engine = Kokoro(str(CACHE / "kokoro-v1.0.onnx"), str(CACHE / "voices-v1.0.bin"))
    for key, text in script["lines"]:
        a, rate = engine.create(text, voice=voice, speed=speed, lang="en-us")
        loud = np.flatnonzero(np.abs(a) > 0.012)
        a = a[max(loud[0] - 500, 0) : loud[-1] + 2200]
        a = resample_poly(a.astype(np.float64), 48000 // rate, 1)
        n = 480
        a[:n] *= np.linspace(0, 1, n)
        a[-4 * n :] *= np.linspace(1, 0, 4 * n)
        sf.write(out / f"{key}.wav", a, 48000, subtype="PCM_24")


def align(script, out):
    from faster_whisper import WhisperModel

    model = WhisperModel("small.en", device="cpu", compute_type="int8", local_files_only=True)
    result = {}
    for key, text in script["lines"]:
        path = out / f"{key}.wav"
        a, rate = sf.read(path, dtype="float32")
        found, _ = model.transcribe(resample_poly(a, 1, rate // 16000), word_timestamps=True, beam_size=5)
        words = [(w.word.strip(), round(w.start, 3), round(w.end, 3)) for s in found for w in s.words]
        result[key] = dict(seconds=round(sf.info(path).duration, 3), text=text, heard=words)
    (out / "words.json").write_text(json.dumps(result, indent=1), encoding="utf8")
    return result


if __name__ == "__main__":
    script = json.loads((HERE / "script.json").read_text(encoding="utf8"))
    args = [a for a in sys.argv[1:] if a != "--align"]
    voice = args[0] if args else script["voice"]
    speed = float(args[1]) if len(args) > 1 else script["speed"]
    out = OUT if not args else OUT / voice
    out.mkdir(parents=True, exist_ok=True)
    if "--align" not in sys.argv:
        speak(script, voice, speed, out)
    total = 0
    for key, row in align(script, out).items():
        total += row["seconds"]
        print(f"{key:8} {row['seconds']:5.2f}  {' '.join(w[0] for w in row['heard'])}")
    print("total", round(total, 2))
