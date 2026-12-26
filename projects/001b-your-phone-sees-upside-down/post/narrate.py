"""Local narration with Kokoro-82M (Apache 2.0): blended stock voices, marked sentence stress, one 48 kHz WAV per line.

python post/narrate.py            speak and align
python post/narrate.py --align    only align, after replacing WAVs in renders/p001b/voice with a human recording
"""

import json
import re
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import resample_poly

HOME = Path(__file__).resolve().parents[1]
OUT = HOME.parents[1] / "renders/p001b/voice"
CACHE = Path.home() / ".cache/kokoro"
FINAL = 0.10  # seconds of natural decay kept after the last word


def stressed(engine, text):
    """Phonemes in which only the marked words keep full stress."""
    plain = text.replace("*", "")
    sounds = engine.tokenizer.phonemize(plain, "en-us").split(" ")
    marks = ["*" in w for w in text.split()]
    if len(sounds) != len(marks):  # contractions can merge, then the natural reading is safer
        print("natural stress:", plain)
        return " ".join(sounds)
    return " ".join(s if m else s.replace("ˈ", "ˌ") for s, m in zip(sounds, marks))


def speak(script):
    from kokoro_onnx import Kokoro

    engine = Kokoro(str(CACHE / "kokoro-v1.0.onnx"), str(CACHE / "voices-v1.0.bin"))
    voice = sum(engine.get_voice_style(name) * share for name, share in script["voice"].items())
    for key, text, speed in script["lines"]:
        a, rate = engine.create(stressed(engine, text), voice=voice, speed=speed, is_phonemes=True)
        loud = np.flatnonzero(np.abs(a) > 0.012)
        a = a[max(loud[0] - 400, 0) : loud[-1] + round(FINAL * rate)]
        a = resample_poly(a.astype(np.float64), 48000 // rate, 1)
        a[:240] *= np.linspace(0, 1, 240)
        a[-3600:] *= np.linspace(1, 0, 3600) ** 1.5
        sf.write(OUT / f"{key}.wav", a, 48000, subtype="PCM_24")


def align(script):
    from faster_whisper import WhisperModel

    model = WhisperModel("small.en", device="cpu", compute_type="int8", local_files_only=True)
    result = {}
    for key, text, _ in script["lines"]:
        a, rate = sf.read(OUT / f"{key}.wav", dtype="float32")
        found, _ = model.transcribe(resample_poly(a, 1, rate // 16000), word_timestamps=True, beam_size=5)
        words = [(w.word.strip(), round(w.start, 3), round(w.end, 3)) for s in found for w in s.words]
        plain = re.sub(r"[*.]", "", text).split()
        same = [re.sub(r"\W", "", w[0]).lower() for w in words] == [re.sub(r"\W", "", w).lower() for w in plain]
        result[key] = dict(seconds=round(len(a) / rate, 3), text=text.replace("*", ""), heard=words, exact=same)
        print(f"{key:8} {len(a) / rate:5.2f} {'ok ' if same else 'DIFFERS'} {' '.join(f'{w[0]}@{w[1]:.2f}' for w in words)}")
    (OUT / "words.json").write_text(json.dumps(result, indent=1), encoding="utf8")


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    script = json.loads((HOME / "script.json").read_text(encoding="utf8"))
    if "--align" not in sys.argv:
        speak(script)
    align(script)
