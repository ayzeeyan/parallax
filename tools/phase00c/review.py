"""Compare actual plates, processed in the same display space as studio export."""

import html
import json
import subprocess
import sys
from pathlib import Path
from urllib.parse import quote

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFont

sys.path.insert(0, str(Path.cwd()))
from studio.core import executable, read, verified
from studio.media import encode, scaling, video_images

lab = Path("renders/phase00c")
out = lab / "review"
out.mkdir(exist_ok=True)
font = ImageFont.load_default(size=16)
sample = (1, 23, 46, 71, 90, 113, 134, 151, 156, 172)
profiles = ("reference", "premium", "balanced", "fast")
optics = Path("renders/001-opus/production/film/da0c6c87fc717437")
plates = Path("renders/001-astra/production/plates/a43ad7f53d5cc1e5")


def folder(profile, still=False):
    if profile == "gpu":
        return next((lab / "gpu/renders/001-opus/balanced/film").iterdir())
    if profile == "reference":
        return plates if still else optics
    which = "001-astra" if still else "001-opus"
    variant = "plates" if still else "film"
    paths = list((lab / "renders" / which / profile / variant).glob("*"))
    if len(paths) != 1:
        raise ValueError(f"Expected one trial key, found {paths}")
    return paths[0]


def scale(path, method="spline36"):
    data = subprocess.check_output(
        [
            executable("ffmpeg"),
            "-v",
            "error",
            "-i",
            str(path),
            "-vf",
            scaling(method) + "format=rgb24",
            "-f",
            "rawvideo",
            "-",
        ]
    )
    return Image.frombytes("RGB", (1080, 1920), data)


def get(profile, n, still=False):
    root = folder(profile, still)
    job = read(next(root.glob("job-*.json")))
    image = verified(dict(job, folder=str(root)), n)
    return image if image.width == 1080 else scale(root / f"{n:06}.png")


def metrics(a, b):
    # Non-overlapping 8x8 display-luma SSIM. Both inputs are display RGB8.
    def blocks(im):
        x = np.asarray(im.convert("L"), dtype=np.float32)
        return x[: x.shape[0] // 8 * 8, : x.shape[1] // 8 * 8].reshape(x.shape[0] // 8, 8, -1, 8)

    x, y = blocks(a), blocks(b)

    def mean(v):
        return v.mean(axis=(1, 3))

    m, n = mean(x), mean(y)
    similarity = (
        (2 * m * n + 6.5025)
        * (2 * (mean(x * y) - m * n) + 58.5225)
        / ((m * m + n * n + 6.5025) * (mean(x * x) + mean(y * y) - m * m - n * n + 58.5225))
    )
    diff = np.asarray(ImageChops.difference(a, b), dtype=np.float32)
    return dict(
        ssim=float(similarity.mean()),
        mae=float(diff.mean()),
        psnr=float(10 * np.log10(255**2 / max(1e-9, (diff**2).mean()))),
        bias=float((y - x).mean()),
    )


def sheet(name, rows):
    w, h = rows[0][0][1].size
    im = Image.new("RGB", ((w + 6) * len(rows[0]) + 6, (h + 36) * len(rows) + 6), "#10171e")
    draw = ImageDraw.Draw(im)
    for j, row in enumerate(rows):
        for i, (title, frame) in enumerate(row):
            x, y = 6 + i * (w + 6), 6 + j * (h + 36)
            draw.text((x + 5, y + 4), title, font=font, fill="#dae5e9")
            im.paste(frame, (x, y + 28))
    im.save(out / f"{name}.png")
    im.save(out / f"{name}.jpg", quality=90, subsampling=0)


def mobile(im):
    return im.resize((360, 640), Image.Resampling.LANCZOS)


def sequence():
    stats = {}
    movies = list((lab / "exports/001-opus").glob("*-delivery*.mp4"))
    for profile in ("balanced", "premium"):
        path = next(
            p for p in movies if p.name.startswith(profile + "-") and "overlay" not in p.name
        )
        decoded = list(video_images(path, (1080, 1920)))
        assert len(decoded) == 12
        stats[profile] = []
        rows = [[], [], []]
        prev = prev_ref = None
        for j, n in enumerate(range(85, 97)):
            ref, im = get("reference", n), get(profile, n)
            item = dict(n=n, encoded=metrics(im, decoded[j]), source=metrics(ref, im))
            if j:
                delta = np.asarray(im, dtype=np.int16) - prev
                ref_delta = np.asarray(ref, dtype=np.int16) - prev_ref
                item["delta_mae"] = float(np.abs(delta - ref_delta).mean())
                item["motion_ratio"] = float(np.abs(delta).mean() / np.abs(ref_delta).mean())
            prev, prev_ref = np.asarray(im, dtype=np.int16), np.asarray(ref, dtype=np.int16)
            stats[profile].append(item)
            if 88 <= n <= 91:
                for row, title, frame in zip(
                    rows, ("Reference", profile, "Decoded"), (ref, im, decoded[j])
                ):
                    row.append((f"{title}  /  {n}", mobile(frame)))
        sheet(f"motion-{profile}", rows)
    return stats


def quality():
    stats = {}
    for still in (False, True):
        for n in range(1, 6) if still else sample:
            columns = profiles[:3] if still else profiles
            frames = [get(p, n, still) for p in columns]
            ref = frames[0]
            tag = ("plate" if still else "film") + f"-{n:03}"
            stats[tag] = {p: metrics(ref, im) for p, im in zip(columns[1:], frames[1:])}
            x, y = {71: (345, 918), 113: (36, 780), 46: (264, 565), 90: (410, 720)}.get(
                n, (380, 780)
            )
            row = [(p.title() + f"  /  {n}", mobile(im)) for p, im in zip(columns, frames)]
            sheet(tag, [row])
            if n in (1, 2, 3, 4, 5, 46, 71, 90, 113, 151):
                crop = [
                    (p.title() + "  /  2x", im.crop((x, y, x + 220, y + 255)).resize((440, 510)))
                    for p, im in zip(columns, frames)
                ]
                diffs = [("Reference", mobile(ref))] + [
                    (
                        p.title() + "  /  abs diff x8",
                        mobile(ImageChops.difference(ref, im).point(lambda v: min(255, v * 8))),
                    )
                    for p, im in zip(columns[1:], frames[1:])
                ]
                sheet(tag + "-crop", [crop])
                sheet(tag + "-difference", [diffs])
    return stats


def alternatives():
    rows = []
    for n in (33, 37, 44):
        paths = [
            Path(f"renders/000/preview/hero/8b13a3a5005f13ba/{n:06}.png"),
            next((lab / "renders/000/preview/hero").glob(f"*/{n:06}.png")),
        ]
        paths.extend(lab / f"fader/{e}/{n}.png" for e in ("webgl", "webgpu", "native"))
        row = [
            (f"{p}  /  {n}", Image.open(path).convert("RGB"))
            for p, path in zip(
                ("Cycles preview", "EEVEE", "Three.js WebGL", "Three.js WebGPU", "Rust wgpu"), paths
            )
        ]
        rows.append([(p, mobile(im)) for p, im in row])
        if n == 37:
            sheet("engines-native", [row])
    sheet("engines", rows)
    sheet(
        "eevee-glass",
        [
            [
                ("Reference", mobile(get("reference", n))),
                ("Cycles 8", mobile(Image.open(lab / f"oneapi-device-{n}.png"))),
                ("EEVEE 8", mobile(Image.open(lab / f"eevee-device-{n}.png"))),
            ]
            for n in (71, 151)
        ],
    )


def gpu():
    results = {}
    folder_gpu = folder("gpu")
    frames = range(85, 97)
    clip = out / "gpu.mp4"
    encode(read(next(folder_gpu.glob("job-*.json"))), frames, clip, "libx264", True, "spline36")
    decoded = list(video_images(clip, (1080, 1920)))
    rows = []
    for n in sorted(set(sample).union(frames)):
        ref = get("reference", n)
        trial = get("gpu", n)
        results[n] = metrics(ref, trial)
        if n in frames:
            results[n]["decoded"] = metrics(trial, decoded[n - 85])
        if n in (71, 89, 90, 91, 113, 151):
            rows.append(
                [
                    (f"{key}  /  {n}", mobile(image))
                    for key, image in (
                        ("Reference", ref),
                        ("Balanced", get("balanced", n)),
                        ("GPU accurate", trial),
                    )
                ]
            )
    sheet("gpu-detail", rows[::2])
    sheet("gpu-motion", rows[1:4])
    return results


def gates():
    root = next((lab / "renders/perf-optics/balanced/film").iterdir())
    job = read(next(root.glob("job-*.json")))
    results = {}
    for start, end in [(50, 53), (119, 122), (150, 152)]:
        rows = [[], []]
        for n in range(start, end + 1):
            ref = get("reference", n)
            verified(job, n)
            alt = scale(root / f"{n:06}.png")
            results[n] = metrics(ref, alt)
            rows[0].append((f"Reference  /  {n}", mobile(ref)))
            rows[1].append((f"Visibility test  /  {n}", mobile(alt)))
        sheet(f"gate-{start}", rows)
    a, b = [Image.open(lab / f"resolution-{label}1-151.png") for label in ("all", "culled")]
    sheet(
        "culling",
        [
            [
                ("All geometry", mobile(a)),
                ("Inactive tubes hidden", mobile(b)),
                (
                    "Difference x8",
                    mobile(ImageChops.difference(a, b).point(lambda v: min(255, v * 8))),
                ),
            ]
        ],
    )
    return results


def mechanical():
    hd = lab / "fader/hd"
    folder = hd / "panels"
    folder.mkdir(exist_ok=True)
    frames = range(33, 45)
    for n in frames:
        paths = [next((hd / "renders/000/preview/hero").glob(f"*/{n:06}.png"))]
        paths.extend(hd / f"{e}/{n}.png" for e in ("webgl", "webgpu", "native"))
        panel = Image.new("RGB", (1080, 1920))
        crops = []
        for i, (p, title) in enumerate(
            zip(paths, ("EEVEE", "Three.js WebGL", "Three.js WebGPU", "Rust wgpu"))
        ):
            with Image.open(p) as source:
                assert source.size == (1080, 1920)
                image = source.convert("RGB")
                crops.append((title, image.crop((320, 535, 800, 925))))
                x, y = i % 2 * 540, i // 2 * 960
                panel.paste(image.resize((540, 960), Image.Resampling.LANCZOS), (x, y))
                ImageDraw.Draw(panel).text(
                    (x + 32, y + 24), title, fill="white", font=ImageFont.load_default(size=25)
                )
        if n == 37:
            sheet("hd-detail", [crops[:2], crops[2:]])
        panel.save(folder / f"{n:06}.png")
    video = out / "mechanical.mp4"
    encode(dict(folder=str(folder), size=[1080, 1920], fps=24), frames, video, "libx264", True)
    images = video_images(video, (1080, 1920))
    for n, im in zip(frames, images, strict=True):
        if n == 37:
            mobile(im).save(out / "mechanical-decoded.png")


def gallery():
    parts = [
        """<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width">
    <title>Parallax · Phase 0C</title><style>body{background:#10171e;color:#dae5e9;font:17px system-ui;
    max-width:1450px;margin:auto;padding:2vw}img{width:100%}video{width:min(31%,360px)}
    a{color:#94deda}summary{cursor:pointer;padding:12px}details{border-top:1px solid #44505b}</style>
    <h1>Parallax · Phase 0C</h1><p>Open a sheet for comparison. Select the image for its full-size PNG.</p>
    <p>Mechanical study · Balanced · Premium · Balanced with a separate HD annotation · Balanced with GPU denoising</p>"""
    ]
    clips = sorted(
        (lab / "exports/001-opus").glob("*.mp4"), key=lambda p: ("overlay" in p.name, p.name)
    )
    for p in [out / "mechanical.mp4", *clips, out / "gpu.mp4"]:
        src = p.name if p.parent == out else "../" + p.relative_to(lab).as_posix()
        parts.append(
            f'<video controls muted loop playsinline preload="metadata" src="{quote(src)}"></video>'
        )
    for p in sorted(out.glob("*.png")):
        if not p.with_suffix(".jpg").exists():
            continue
        name = html.escape(p.stem)
        opened = " open" if name in ("engines", "film-071") else ""
        parts.append(
            f'<details{opened}><summary>{name}</summary><a href="{name}.png"><img loading="lazy" src="{name}.jpg" alt="{name}"></a></details>'
        )
    (out / "index.html").write_text("\n".join(parts), encoding="utf8")


def filters():
    result = {}
    for n in (71, 113):
        ref = get("reference", n)
        rows = []
        for w in (720, 810, 900, 1080):
            path = lab / f"resolution-{w}-{n}.png"
            row = []
            for method in ("bicubic", "spline36", "lanczos"):
                frame = scale(path, method)
                result[f"{n}-{w}-{method}"] = metrics(ref, frame)
                box = (320, 593, 590, 800) if n == 71 else (8, 795, 278, 1002)
                row.append((f"{w}  /  {method}", frame.crop(box).resize((540, 414))))
            rows.append(row)
        sheet(f"filters-{n}", rows)
    return result


for action in sys.argv[1:]:
    results = {
        "sequence": sequence,
        "quality": quality,
        "alternatives": alternatives,
        "filters": filters,
        "gates": gates,
        "gpu": gpu,
        "mechanical": mechanical,
        "gallery": gallery,
    }[action]()
    if results:
        (out / f"{action}.json").write_text(json.dumps(results, indent=2))
