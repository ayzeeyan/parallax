"""The cast, spoken locally with Kokoro-82M (Apache 2.0). One 48 kHz WAV per line, word times, and mouth shapes for the rig.

python post/narrate.py [line ...]   speak and align, all lines or some
python post/narrate.py --align      only align, after replacing WAVs in renders/p005/voice with recordings by actors
"""

import json
import re
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import butter, resample, resample_poly, sosfiltfilt

HOME = Path(__file__).resolve().parents[1]
OUT = HOME.parents[1] / "renders/p005/voice"
CACHE = Path.home() / ".cache/kokoro"


def stressed(engine, text):
    """Natural phonemes, except that *word* gains full stress and _word_ gives its stress away."""
    plain = re.sub(r"[*_]", "", text)
    sounds, words = engine.tokenizer.phonemize(plain, "en-us").split(" "), text.split()
    if len(sounds) != len(words):
        print("natural stress:", plain)
        return " ".join(sounds)
    for i, w in enumerate(words):
        if "*" in w and "ˈ" not in sounds[i]:
            sounds[i] = sounds[i].replace("ˌ", "ˈ") if "ˌ" in sounds[i] else re.sub(r"([aeiouæɑɐəɛɜɪɔʊʌ])", r"ˈ\1", sounds[i], count=1)
        elif "_" in w:
            sounds[i] = sounds[i].replace("ˈ", "ˌ")
    return " ".join(sounds)


def speak(script, only):
    from kokoro_onnx import Kokoro

    engine = Kokoro(str(CACHE / "kokoro-v1.0.onnx"), str(CACHE / "voices-v1.0.bin"))
    for key, who, text, speed, lift in script["lines"] + script["extras"]:
        if only and key not in only:
            continue
        voice = sum(engine.get_voice_style(name) * share for name, share in script["voices"][who].items())
        ratio = 2 ** (lift / 12)
        a, rate = engine.create(stressed(engine, text), voice=voice, speed=speed / (ratio if lift > 2 else 1), is_phonemes=True)
        a = resample(a.astype(np.float64), round(len(a) / ratio))  # small bodies, small voices
        loud = np.flatnonzero(np.abs(a) > 0.012)
        a = a[max(loud[0] - 300, 0) : loud[-1] + round(0.09 * rate)]
        a = resample_poly(a, 48000 // rate, 1)
        a[:200] *= np.linspace(0, 1, 200)
        a[-3000:] *= np.linspace(1, 0, 3000) ** 1.5
        sf.write(OUT / f"{key}.wav", a, 48000, subtype="PCM_24")


def shapes(key):
    """How far and how wide a mouth would open, 30 times a second."""
    a, rate = sf.read(OUT / f"{key}.wav")
    band = lambda lo, hi: sosfiltfilt(butter(2, (lo, hi), "band", fs=rate, output="sos"), a) ** 2  # noqa: E731
    n = int(len(a) / rate * 30) + 3
    at = lambda x: np.array([x[max(0, round((i / 30 - 0.022) * rate)) : max(1, round((i / 30 + 0.022) * rate))].mean() if (i / 30 - 0.022) * rate < len(x) else 0 for i in range(n)])  # noqa: E731
    body, low, front = np.sqrt(at(band(200, 3000))), at(band(280, 900)), at(band(1700, 3200))
    level = np.clip(body / np.percentile(body, 90), 0, 1.15)
    level = np.where(level < 0.10, 0, level) ** 0.8
    wide = np.clip(np.log10((front + 1e-9) / (low + 1e-9)) * 0.8 + 0.75, -0.35, 0.9) * np.clip(level * 3, 0, 1)
    data = dict(open=[round(float(v), 3) for v in level * 0.95], wide=[round(float(v), 3) for v in np.convolve(wide, [0.25, 0.5, 0.25], "same")])
    (HOME / "voice").mkdir(exist_ok=True)
    (HOME / f"voice/{key}.json").write_text(json.dumps(data) + "\n", encoding="utf8", newline="\n")


def align(script):
    from faster_whisper import WhisperModel

    model = WhisperModel("small.en", device="cpu", compute_type="int8", local_files_only=True)
    result = {}
    for key, _, text, *_ in script["lines"]:
        a, rate = sf.read(OUT / f"{key}.wav", dtype="float32")
        shapes(key)
        pad = np.zeros(8000, np.float32)
        found, _ = model.transcribe(np.concatenate([pad, resample_poly(a, 1, rate // 16000).astype(np.float32), pad]), word_timestamps=True, beam_size=5)
        words = [(w.word.strip(), max(0, round(w.start - 0.5, 3)), max(0.1, round(w.end - 0.5, 3))) for s in found for w in s.words]
        plain = re.sub(r"[*_]", "", text).split()
        clean = lambda w: re.sub(r"\W", "", w).lower()  # noqa: E731
        same = [clean(w[0]) for w in words] == [clean(w) for w in plain]
        if len(words) == len(plain):
            words = [(said, a_, b_) for said, (_, a_, b_) in zip(plain, words)]
        else:  # share the time by letters
            total, at, words = sum(map(len, plain)), 0, []
            for w in plain:
                words.append((w, round(at / total * len(a) / rate, 3), round((at + len(w)) / total * len(a) / rate, 3)))
                at += len(w)
        result[key] = dict(seconds=round(len(a) / rate, 3), text=" ".join(plain), heard=words, exact=same)
        print(f"{key:8} {len(a) / rate:5.2f} {'ok ' if same else 'DIFFERS'} {' '.join(f'{w[0]}@{w[1]:.2f}' for w in words)}")
    (OUT / "words.json").write_text(json.dumps(result, indent=1), encoding="utf8")


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    script = json.loads((HOME / "script.json").read_text(encoding="utf8"))
    if "--align" not in sys.argv:
        speak(script, sys.argv[1:])
    align(script)
