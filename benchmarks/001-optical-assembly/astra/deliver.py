"""Package the two validated studio jobs without re-encoding the stills."""

import runpy
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))


def clean_png(source, dest):
    data = source.read_bytes()
    if data[24:26] != bytes([16, 2]):
        raise ValueError("Expected 16-bit RGB")
    out = bytearray(data[:8])
    i = 8
    while i < len(data):
        end = i + 12 + int.from_bytes(data[i : i + 4], "big")
        # Keep the original image stream and display characterization.
        if data[i + 4 : i + 8] in (
            b"IHDR",
            b"IDAT",
            b"IEND",
            b"sRGB",
            b"gAMA",
            b"cHRM",
        ):
            out.extend(data[i:end])
        i = end
    dest.write_bytes(out)


def main():
    from studio.core import decode, frame_path, settings, verified
    from studio.media import probe

    parser = runpy.run_path(str(ROOT / "studio.py"))["parser"]()

    def job(options):
        return settings(
            parser.parse_args(
                ["render", "001-astra", "--device", "oneapi", *options.split()]
            )
        )

    plates = job("--variant plates --profile production --samples 64")
    film = job("--variant film --size 720x1280 --samples 18")
    exports = ROOT / "exports" / "001-astra"
    movie = exports / f"preview-film-{film['key']}-libx264-delivery.mp4"
    probe(movie, film, film["count"])
    folder = exports / "submission"
    folder.mkdir(exist_ok=True)
    for i, label in enumerate(("module", "glass", "pupil", "exploded", "flexure"), 1):
        source = verified(plates, i)
        dest = folder / f"{i:02}-{label}.png"
        clean_png(frame_path(plates, i), dest)
        copy = decode(dest, plates["size"])
        if "srgb" not in copy.info or copy.tobytes() != source.tobytes():
            raise ValueError(f"Review {dest}")
    shutil.copyfile(movie, folder / "06-assembly.mp4")
    print(folder)


if __name__ == "__main__":
    main()
