"""Composite single film seconds from the current cut for review. python post/look.py <film|draft-film> <out.png> [--raw] t t ..."""

import sys
from pathlib import Path

import numpy as np
from PIL import Image

HOME = Path(__file__).resolve().parents[1]
ROOT = HOME.parents[1]
sys.path[:0] = [str(ROOT), str(HOME / "post")]
import captions as local  # noqa: E402
from studio import grade  # noqa: E402


def main(film, dest, times, raw=False, width=360, columns=7):
    blocks, labels, face, _ = local.prepare()
    tiles = []
    for t in times:
        n = round(t * 30) + 1
        im = Image.open(ROOT / f"renders/p002/{film}/{n:06}.png").convert("RGB").resize((1080, 1920), Image.Resampling.LANCZOS)
        if not raw:
            im = Image.fromarray((grade.look(np.asarray(im) / 255.0, contrast=0.10) * 255 + 0.5).astype(np.uint8))
            im = Image.alpha_composite(im.convert("RGBA"), local.frame(blocks, labels, (n - 1) / 30, face)).convert("RGB")
        tiles.append(im.resize((width, width * 16 // 9), Image.Resampling.LANCZOS))
    h = tiles[0].height
    sheet = Image.new("RGB", (min(columns, len(tiles)) * width, -(-len(tiles) // columns) * h))
    for i, im in enumerate(tiles):
        sheet.paste(im, (i % columns * width, i // columns * h))
    sheet.save(dest)


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    main(args[0], args[1], [float(a) for a in args[2:]], "--raw" in sys.argv)
