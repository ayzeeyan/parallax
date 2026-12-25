"""Forecast a single resumed render from verified, matching frame measurements."""

import math
import statistics
from bisect import bisect_left
from datetime import datetime, timedelta
from pathlib import Path

from studio.core import BAD_FRAME, frame_path, pending, read, render


def representatives(frames, count):
    """Choose the midpoint of each equal portion of the remaining work."""
    count = min(len(frames), count)
    return [frames[(2 * i + 1) * len(frames) // (2 * count)] for i in range(count)]


def history(job, completed):
    times = {}
    for n in completed:
        try:
            seconds = float(read(frame_path(job, n).with_suffix(".json"))["seconds"])
            if math.isfinite(seconds) and seconds > 0:
                times[n] = seconds
        except BAD_FRAME:
            continue
    startup = []
    for path in Path(job["folder"]).glob("stats-*.json"):
        try:
            stats = read(path)
            records = stats["frames"]
            if not records or not any(times.get(f["frame"]) == f["seconds"] for f in records):
                continue
            # Includes launch, build, shutdown and any unhidden validation cost.
            overhead = stats["wall_s"] - sum(f["seconds"] for f in records)
            if math.isfinite(overhead) and overhead >= 0:
                startup.append(overhead)
        except BAD_FRAME:
            continue
    return times, statistics.median(startup) if startup else None


def forecast(missing, times, startup):
    if not missing:
        return dict(seconds=0, low=0, high=0)
    if not times:
        raise ValueError("No matching timings. Use estimate with --probe 3.")
    values = list(times.values())
    base = startup or 0
    keys = sorted(times)
    # A long test run through one easy pose should not dominate a sparse survey.
    seconds = base
    for n in missing:
        i = bisect_left(keys, n)
        left, right = keys[max(0, i - 1)], keys[min(i, len(keys) - 1)]
        seconds += times[left if abs(n - left) <= abs(n - right) else right]
    return dict(
        seconds=seconds,
        low=base + len(missing) * min(values),
        high=base + len(missing) * max(values),
    )


def estimate(job, frames, probe=None):
    missing = pending(job, frames)
    completed = set(frames).difference(missing)
    times, startup = history(job, completed)
    if probe is None:
        probe = 0 if times else 3
    picks = representatives(missing, probe)
    if picks:
        print(f"Measuring {picks} for reuse with --resume", flush=True)
        render(job, picks)
        completed.update(picks)
        times, startup = history(job, completed)
    remaining = len(frames) - len(completed)
    result = forecast(set(frames).difference(completed), times, startup)
    result.update(remaining=remaining, measured=times, startup=startup)
    print(f"{job['id']} {job['variant']} {job['profile']} {job['device']} {job['key']}")
    print(f"{len(completed)}/{len(frames)} verified, {remaining} left")
    if remaining:
        print(
            f"{len(times)} measured frames, mean {statistics.mean(times.values()):.2f}s "
            "(includes first-frame costs)"
        )
        print(
            f"Process overhead {startup:.2f}s"
            if startup is not None
            else "Process overhead unknown and excluded"
        )
        print(
            f"Estimated remaining {timedelta(seconds=round(result['seconds']))} "
            f"(nearest measured pose, fast/slow bounds {result['low']:.0f}-{result['high']:.0f}s)"
        )
        finish = datetime.now().astimezone() + timedelta(seconds=result["seconds"])
        print(f"Estimated finish if resumed now {finish.isoformat(timespec='seconds')}")
        if len(times) < 3:
            print("Sparse sample. Range may miss substantial variation.")
    return result
