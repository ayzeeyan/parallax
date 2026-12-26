"""Draw the fictional phone screen. python post/screens.py writes assets/screen-0..6.png, inputs of every shot.

No real app, person or conversation. The contact name is a joke and the time is invented.
"""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HOME = Path(__file__).resolve().parents[1]
W, H, K = 1040, 496, 2
IVORY, ROSE, DIM, RUBY = (250, 240, 224), (226, 176, 156), (120, 92, 84), (196, 30, 48)
CARD, INK, BLACK = (246, 234, 216), (52, 26, 24), (15, 9, 10)


def font(size, weight=600, width=104):
    f = ImageFont.truetype(str(HOME / "assets/MonaSans.ttf"), size * K)
    axes = [a["name"].decode().lower() for a in f.get_variation_axes()]
    f.set_variation_by_axes([width if "width" in a else weight for a in axes])
    return f


class Page:
    def __init__(self):
        self.im = Image.new("RGB", (W * K, H * K), BLACK)
        self.d = ImageDraw.Draw(self.im)

    def box(self, x0, y0, x1, y1, r, fill):
        self.d.rounded_rectangle([v * K for v in (x0, y0, x1, y1)], r * K, fill=fill)

    def text(self, x, y, s, size, fill, weight=600, anchor="ls", width=104):
        self.d.text((x * K, y * K), s, font=font(size, weight, width), fill=fill, anchor=anchor)

    def face(self, x, y, r, back, front):
        """The blank profile everyone knows. The same head sits behind the iris."""
        side = 2 * r * K
        mask = Image.new("L", (side, side), 0)
        ImageDraw.Draw(mask).ellipse([0, 0, side - 1, side - 1], fill=255)
        tile = Image.new("RGB", (side, side), back)
        d, q = ImageDraw.Draw(tile), side / 2
        d.ellipse([q - 0.36 * q, 0.38 * q, q + 0.36 * q, 1.10 * q], fill=front)
        d.ellipse([q - 0.68 * q, 1.24 * q, q + 0.68 * q, 2.6 * q], fill=front)
        self.im.paste(tile, (int((x - r) * K), int((y - r) * K)), mask)


def asleep():
    p = Page()
    p.text(W / 2, 288, "11:47", 150, (92, 66, 60), 500, "ms", 110)
    return p


def card(drop=0, size=1.0, said="hey"):
    p = Page()
    p.text(W / 2, 74, "11:47", 44, DIM, 560, "ms", 110)
    m = 46 + (1 - size) * 300
    p.box(m, 104 + drop, W - m, 452 + drop, 58, CARD)
    if size == 1.0:
        p.face(176, 278 + drop, 84, (222, 170, 150), CARD)
        p.text(300, 196 + drop, "DO NOT REPLY", 46, (150, 84, 74), 720, width=108)
        p.text(W - 92, 196 + drop, "now", 40, (176, 132, 118), 560, "rs")
        p.text(292, 388 + drop, said, 214 if said == "hey" else 74, INK, 760, width=108)
    return p


def reply(seen=False):
    p = Page()
    p.text(64, 70, "DO NOT REPLY", 38, DIM, 700, width=108)
    p.box(56, 100, 380, 252, 70, CARD)
    p.text(218, 208, "hey", 104, INK, 720, "ms")
    p.box(488, 270, W - 56, 428, 74, RUBY)
    p.text(736, 382, "heyyy", 108, IVORY, 720, "ms")
    if seen:
        p.text(W - 74, 481, "Seen", 50, ROSE, 700, "rs")
    return p


if __name__ == "__main__":
    for i, page in enumerate((asleep(), card(-190, 0.62), card(16, 1.0), card(), reply(), reply(True), card(said="sorry, wrong chat"))):
        page.im.resize((W, H), Image.Resampling.LANCZOS).save(HOME / f"assets/screen-{i}.png")
    sheet = Image.new("RGB", (W * 2 + 20, H * 4 + 60), (90, 60, 50))
    for i in range(7):
        sheet.paste(Image.open(HOME / f"assets/screen-{i}.png"), ((i % 2) * (W + 20), (i // 2) * (H + 20)))
    out = HOME.parents[1] / "renders/p003/look"
    out.mkdir(parents=True, exist_ok=True)
    sheet.save(out / "screens.png")
