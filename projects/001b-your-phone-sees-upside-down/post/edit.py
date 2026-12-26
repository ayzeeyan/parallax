"""The edit clock for assembly and sound: which original moment plays at each time of a shot."""

import json
import sys
from pathlib import Path

HOME = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HOME / "kit"))
import warp  # noqa: E402

LINE = json.loads((HOME / "timeline.json").read_text(encoding="utf8"))
AT = {shot[0]: shot[2] for shot in LINE["shots"]}
SPAN = {shot[0]: shot[3] for shot in LINE["shots"]}


def moment(shot):
    """Original seconds for a time within the shot.

    New shots follow kit/clock.json. Reused shots play finished frames at normal speed from an offset, and hurry
    smoothly through one calm hold. Speed never drops below normal there, so no frame is shown twice.
    """
    if shot not in LINE["reuse"]:
        return warp.curve(warp.MAPS[shot])
    offset, a, b, gain = LINE["reuse"][shot]

    def at(t):
        s = min(1.0, max(0.0, (t - a) / (b - a)))
        return offset + t + gain * s * s * (3 - 2 * s)

    return at


def when(shot, original):
    """Film time at which a shot reaches a moment of the original choreography."""
    return AT[shot] + warp.inverse(moment(shot), original, SPAN[shot])
