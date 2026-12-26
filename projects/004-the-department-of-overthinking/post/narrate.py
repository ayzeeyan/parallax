"""Local narration with Kokoro-82M (Apache 2.0): blended stock voices, marked sentence stress, one 48 kHz WAV per line.

python post/narrate.py            speak and align
python post/narrate.py --align    only align, after replacing WAVs in renders/p004/voice with a human recording
"""

import json
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import resample_poly

HOME = Path(__file__).resolve().parents[1]
OUT = HOME.parents[1] / "renders/p004/voice"
CACHE = Path.home() / ".cache/kokoro"
FINAL = 0.10  # seconds of natural decay kept after the last word


def stressed(engine, text, own=()):
    """Natural phonemes with small corrections: *word* gains full stress, _word_ gives its stress away.

    Production 001B lightened every unmarked word, which flattened the melody. Here the voice keeps its own reading.
    """
    plain = text.replace("*", "").replace("_", "")
    sounds = engine.tokenizer.phonemize(plain, "en-us").split(" ")
    words = text.split()
    if len(sounds) != len(words):  # contractions can merge, then the natural reading is safer
        print("natural stress:", plain)
        return " ".join(sounds)
    for i, w in enumerate(words):
        if (bare := re.sub(r"[^a-z]", "", w.lower())) in own:
            sounds[i] = own[bare] + ("." if w.endswith(".") else "")
        if "*" in w and "ˈ" not in sounds[i]:
            sounds[i] = sounds[i].replace("ˌ", "ˈ")
        elif "_" in w:
            sounds[i] = sounds[i].replace("ˈ", "ˌ")
    return " ".join(sounds).replace("jˈɛh", "jˈɛə")  # espeak clips "yeah", which was heard as "yes"


def speak(script):
    from kokoro_onnx import Kokoro

    engine = Kokoro(str(CACHE / "kokoro-v1.0.onnx"), str(CACHE / "voices-v1.0.bin"))
    voice = sum(engine.get_voice_style(name) * share for name, share in script["voice"].items())
    for key, text, speed in script["lines"]:
        a, rate = engine.create(stressed(engine, text, script["sounds"]), voice=voice, speed=speed, is_phonemes=True)
        loud = np.flatnonzero(np.abs(a) > 0.012)
        a = a[max(loud[0] - 400, 0) : loud[-1] + round(FINAL * rate)]
        a = resample_poly(a.astype(np.float64), 48000 // rate, 1)
        if key in script["drawl"]:  # the last vowel, stretched without changing its pitch: okayyy
            tail, tempo = script["drawl"][key]
            n = len(a) - round(tail * 48000)
            args = ["ffmpeg", "-v", "error", "-f", "f64le", "-ar", "48000", "-ac", "1", "-i", "-", "-af", f"atempo={tempo}", "-f", "f64le", "-"]
            long = np.frombuffer(subprocess.run(args, input=a[n:].tobytes(), capture_output=True, check=True).stdout)
            mix = np.linspace(0, 1, 480)
            a = np.concatenate([a[:n], a[n : n + 480] * (1 - mix) + long[:480] * mix, long[480:]])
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
        for i in reversed(range(1, len(words))):  # "one-word" is one word
            if words[i][0].startswith("-"):
                words[i - 1 : i + 1] = [(words[i - 1][0] + words[i][0], words[i - 1][1], words[i][2])]
        if len(words) == len(text.split()):  # the written word, at the time it was heard
            words = [(re.sub(r"[*_]", "", said), a_, b_) for said, (_, a_, b_) in zip(text.split(), words)]
        plain = re.sub(r"[*_.]", "", text).split()
        same = [re.sub(r"\W", "", w[0]).lower() for w in words] == [re.sub(r"\W", "", w).lower() for w in plain]
        result[key] = dict(seconds=round(len(a) / rate, 3), text=re.sub(r"[*_]", "", text), heard=words, exact=same)
        print(f"{key:8} {len(a) / rate:5.2f} {'ok ' if same else 'DIFFERS'} {' '.join(f'{w[0]}@{w[1]:.2f}' for w in words)}")
    (OUT / "words.json").write_text(json.dumps(result, indent=1), encoding="utf8")


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    script = json.loads((HOME / "script.json").read_text(encoding="utf8"))
    if "--align" not in sys.argv:
        speak(script)
    align(script)
