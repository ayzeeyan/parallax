"""Measurements of the mix, not a listening test. python post/check_sound.py [--words]

Speech clearance in the speech band per line, mono fold-down, small-speaker balance, loop seam, and with --words a
transcription of the full mix, once as mixed and once through a phone-like band limit in mono.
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
sys.path.insert(0, str(ROOT))
from studio import score as s  # noqa: E402

OUT = ROOT / "renders/p001b/audio"
db = lambda x: float(20 * np.log10(np.sqrt(np.mean(np.square(x))) + 1e-9))  # noqa: E731
speech_band = lambda x: s.shape(x, lambda f: s.high(350)(f) * s.low(5000)(f))  # noqa: E731
phone = lambda x: s.shape(x.mean(1), lambda f: s.high(420, 3)(f) * s.low(9000)(f))  # noqa: E731


def main():
    line = json.loads((HOME / "timeline.json").read_text(encoding="utf8"))
    words = json.loads((OUT.parent / "voice/words.json").read_text(encoding="utf8"))
    get = lambda n: sf.read(OUT / f"{n}.wav")[0]  # noqa: E731
    mix, voice, music, rest = get("mix"), get("stem-narration"), get("stem-music"), get("stem-effects") + get("stem-ambience")
    v, m, r = speech_band(voice), speech_band(music), speech_band(rest)
    said = np.zeros(len(mix), bool)
    print("speech over music and over effects, 350 Hz to 5 kHz, dB")
    for key, start in line["voice"].items():
        a, b = (round((start + t) * s.SR) for t in (0, words[key]["seconds"] - 0.1))
        said[a:b] = True
        print(f"  {key:8} {db(v[a:b]) - db(m[a:b]):5.1f} {db(v[a:b]) - db(r[a:b]):6.1f}")
    print(f"music level, speaking {db(music[said]):.1f} dB, free {db(music[~said]):.1f} dB")
    mono = mix.mean(1)
    print(f"mono fold-down loses {db(mix) - db(mono):.2f} dB, correlation {np.corrcoef(mix.T)[0, 1]:.2f}")
    small = phone(music)
    print(f"music kept on a small speaker {db(small) - db(music.mean(1)):.1f} dB")
    step, usual = np.abs(mix[0] - mix[-1]).max(), np.percentile(np.abs(np.diff(mix, axis=0)).max(1), 99)
    edge = round(0.05 * s.SR)
    print(f"loop seam step {step:.5f}, usual sample step {usual:.5f}, level either side {db(mix[-edge:]):.1f} / {db(mix[:edge]):.1f} dB")
    print(f"true peak {20 * np.log10(s.true_peak(mix)):.2f} dBTP, samples at full scale {(np.abs(mix) > 0.999).sum()}")
    if "--words" in sys.argv:
        from faster_whisper import WhisperModel

        model = WhisperModel("small.en", device="cpu", compute_type="int8", local_files_only=True)
        want = re.sub(r"[^a-z ]", "", " ".join(w["text"].replace("...", " ") for w in words.values()).lower()).split()
        for name, a in (("mix", mono), ("phone speaker, mono", phone(mix) * 1.6)):
            found, _ = model.transcribe(resample_poly(a, 1, 3).astype(np.float32), beam_size=5)
            text = " ".join(x.text.strip() for x in found)
            got = re.sub(r"[^a-z ]", "", text.lower()).split()
            print(f"{name}: {'every word matches' if got == want else 'differs'}\n  {text}")


if __name__ == "__main__":
    main()
