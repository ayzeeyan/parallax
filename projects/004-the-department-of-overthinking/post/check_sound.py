"""Measurements of the mix, not a listening test. python post/check_sound.py [--words]

Loudness of each passage, speech clearance per line, loop seam, peaks, and with --words a transcription of the full mix
and of a small mono speaker.
"""

import json
import re
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import resample_poly

HOME = Path(__file__).resolve().parents[1]
ROOT = HOME.parents[1]
sys.path[:0] = [str(ROOT), str(HOME / "kit")]
from studio import score as s  # noqa: E402

OUT = ROOT / "renders/p004/audio"
db = lambda x: float(20 * np.log10(np.sqrt(np.mean(np.square(x))) + 1e-9))  # noqa: E731
band = lambda x, lo, hi, n=2: s.shape(x, lambda f: s.high(lo, n)(f) * s.low(hi, n)(f))  # noqa: E731
phone = lambda x: band(x.mean(1), 420, 9000, 3)  # noqa: E731


def main():
    line = json.loads((HOME / "timeline.json").read_text(encoding="utf8"))
    words = json.loads((OUT.parent / "voice/words.json").read_text(encoding="utf8"))
    get = lambda n: sf.read(OUT / f"{n}.wav")[0]  # noqa: E731
    cut = lambda x, a, b: x[round(a * s.SR) : round(b * s.SR)]  # noqa: E731
    mix, voice, music, rest = get("mix"), get("stem-narration"), get("stem-music"), get("stem-effects")
    small = phone(mix)
    print("passage                 full   small speaker, dB")
    at = {name: (start, start + seconds) for name, start, seconds in line["shots"]}
    passages = [("message", 0, 0.6), ("lockdown", 4, 8), ("after the counter", 8.6, 9), ("investigation", 9, 17), ("archives", 18, 22), ("another life", 30, 32), ("slip is read", 36, 36.8), ("DENIED", 37, 37.4), ("after DENIED", 37.9, 38.15)]
    passages += [("everything", 39, 43.5), ("they hate you", 44.1, 46), ("dinner", *at["dinner"]), ("standing down", *at["calm"]), ("again", 53.75, 55.5), ("nvm, after", 56.5, 57), ("DENIED again", 58.45, 58.85)]
    for name, a, b in passages:
        print(f"  {name:18} {db(cut(mix, a, b)):7.1f} {db(cut(small, a, b)):10.1f}")
    print("speech over music and over the machine, 350 Hz to 5 kHz, dB")
    v, m, r = (band(x, 350, 5000) for x in (voice, music, rest))
    for key, start in line["voice"].items():
        a, b = start, start + words[key]["seconds"] - 0.1
        print(f"  {key:9} {db(cut(v, a, b)) - db(cut(m, a, b)):6.1f} {db(cut(v, a, b)) - db(cut(r, a, b)):6.1f}")
    print(f"mono fold-down loses {db(mix) - db(mix.mean(1)):.2f} dB")
    step, usual = np.abs(mix[0] - mix[-1]).max(), np.percentile(np.abs(np.diff(mix, axis=0)).max(1), 99)
    print(f"loop seam step {step:.4f}, usual sample step {usual:.4f}, level either side {db(mix[-2400:]):.1f} / {db(mix[:2400]):.1f} dB")
    print(f"true peak {20 * np.log10(s.true_peak(mix)):.2f} dBTP, samples at full scale {(np.abs(mix) > 0.999).sum()}")
    level = [db(cut(mix, t, t + 0.4)) for t in np.arange(0, line["seconds"] - 0.4, 0.4)]
    print("level every 0.4 s:", " ".join(f"{x:.0f}" for x in level))
    if "--words" in sys.argv:
        from faster_whisper import WhisperModel

        model = WhisperModel("small.en", device="cpu", compute_type="int8", local_files_only=True)
        clean = lambda x: re.sub(r"[^a-z ]", "", x.lower().replace("...", " ")).split()  # noqa: E731
        want = clean(" ".join(w["text"] for w in words.values()))
        for name, a in (("mix", mix.mean(1)), ("phone speaker, mono", phone(mix) * 1.6)):
            found, _ = model.transcribe(resample_poly(a, 1, 3).astype(np.float32), beam_size=5)
            text = " ".join(x.text.strip() for x in found)
            print(f"{name}: {'every word matches' if clean(text) == want else 'differs'}\n  {text}")


if __name__ == "__main__":
    main()
