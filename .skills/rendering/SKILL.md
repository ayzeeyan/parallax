---
name: rendering
description: Choose quality, render inclusive ranges and recover interrupted jobs.
---

For finished shots start with [prism-rendering](../prism-rendering/SKILL.md). The steps below apply to every engine. Check free memory and space, then pick the device using docs/BENCHMARKS.md. Run one Blender worker at a time on this laptop. Preview and production use motion blur. Draft omits it.

```powershell
python studio.py render 000 --profile draft --frames 33-35 --resume
python studio.py inspect 000 --profile draft --frames 33-35
```

Scale up after checking the hardest pose. Preserve options when resuming. A successful frame has a six-digit PNG and a matching JSON sidecar. The parent verifies the image and digest. A .part.png alone is unfinished. Never rename partial files into the sequence.

After interruption repeat the same render with `--resume`. Check the processed count and run `validate` for that selection. An unexpected new key usually indicates a changed source, asset, quality option, device or Blender build. Keep the old directory until review. For simulations bake the entire required preroll and declare immutable cache inputs before random-access rendering.
