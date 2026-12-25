---
name: visual-inspection
description: Review geometry, lighting and motion using real images and decoded video.
---

Start from a rendered range or a matching studio MP4. Use `python studio.py inspect 000 --safe` for a complete preview or repeat the render's selection. Open the printed directory with an image viewer or image-capable tool.

1. Follow contact.png in frame order. Look for silhouette collisions, framing drift, camera reversals and changes in apparent mass.
2. View mobile.png at 360×640. Check the subject with sound off. safe.png is a conservative editing guide, independent of platform UI versions.
3. Inspect stills at native size. Trace highlights, bevel widths, glass boundaries, brushed texture, contact shadows and focus. Compare neighboring frames around acceleration and direction changes.
4. Inspect the encoded clip via `--video`. Compare the same numbered image against its source. For subtle flicker inspect contiguous frames or play the actual clip.
5. Record a specific weakness, change it, rerender and compare. State whether review was sampled or real-time.

Black frames and identical neighbors are warnings. Use `--allow-black` or `--allow-holds` for intentional cases. Missing or corrupt frames require repair. Statistics cannot certify polish.
