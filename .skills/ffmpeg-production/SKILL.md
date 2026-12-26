---
name: ffmpeg-production
description: Encode a verified PNG range and diagnose SDR color, timing or codec failures.
---

Require FFmpeg with zscale and libx264, plus FFprobe. Render the desired selection first. Use the same render options for export.

```powershell
python studio.py export 000
python studio.py export 000 --delivery
```

Pass the printed path to `python studio.py inspect 000 --video <path>`. Check count, dimensions, fps, duration, yuv420p, TV range and three BT.709 tags in the report. If a subset starts at frame 33, repeat that range when inspecting the clip.

To scale 9:16 plates, append `--hd spline36` on export and video inspection. For independent graphics use `--overlay` on export with an output-sized RGBA PNG or directory of stamped-number PNGs. Review the decoded composite. See docs/PRODUCTION.md for alpha, precision and naming.

studio/media.py converts full-range display sRGB to limited Rec.709 with zscale and reverses this for review. A second look or feeding linear EXRs to this filter will shift tones. Check dark, neutral and saturated patches. Compare via decoded images in the same display space.

For films meant for phones use `media.TO_WEB`, which keeps display values. The CLI export still uses the 2.4 gamma conversion and lifts blacks in most players.

If h264_qsv fails initialization use libx264. Encoder listings only show build support. An incomplete encode stays at .part.mp4. A successful export requires a counted stream. Inspect the JSON report for the failed command's diagnostic.
