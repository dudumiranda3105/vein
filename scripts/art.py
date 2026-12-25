#!/usr/bin/env python3
"""Draws the README art into .github/readme: the title banner and the section tags.

Needs: pip install pillow fonttools brotli
"""

import io
import random
import sys
from pathlib import Path

from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(Path(__file__).parent))
import icon  # noqa: E402  (shares the droplet renderer with the app icon)

FONTS = ROOT / "packaging" / "fonts"
OUT = ROOT / ".github" / "readme"

OBSIDIAN = (9, 9, 9, 255)
RED = (220, 31, 58, 255)
BONE = (227, 225, 221, 255)
DIM = (137, 137, 137, 255)


def load_font(name: str, size: int) -> ImageFont.FreeTypeFont:
    font = TTFont(FONTS / name)
    font.flavor = None
    buf = io.BytesIO()
    font.save(buf)
    buf.seek(0)
    return ImageFont.truetype(buf, size)


def torn_polygon(x0, y0, x1, y1, rng, amp=3.5, step=7):
    """A rectangle with a hand-torn edge, like the stamps on blood-lang.org."""
    pts = []
    x = x0
    while x < x1:
        pts.append((x, y0 + rng.uniform(-amp, amp)))
        x += step
    y = y0
    while y < y1:
        pts.append((x1 + rng.uniform(-amp, amp), y))
        y += step
    x = x1
    while x > x0:
        pts.append((x, y1 + rng.uniform(-amp, amp)))
        x -= step
    y = y1
    while y > y0:
        pts.append((x0 + rng.uniform(-amp, amp), y))
        y -= step
    return pts


def text_width(font, text, tracking=0):
    return sum(font.getlength(ch) + tracking for ch in text) - tracking


def draw_tracked(draw, xy, text, font, fill, tracking=0):
    x, y = xy
    for ch in text:
        draw.text((x, y), ch, font=font, fill=fill)
        x += font.getlength(ch) + tracking


def section_tag(label: str, seed: int) -> None:
    rng = random.Random(seed)
    font = load_font("openmono-bold-latin.woff2", 52)
    tracking = 6
    w = int(text_width(font, label, tracking))
    pad_x, pad_y = 30, 14
    img = Image.new("RGBA", (w + pad_x * 2 + 16, 96), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.polygon(torn_polygon(8, 10, img.width - 8, img.height - 10, rng), fill=RED)
    asc, desc = font.getmetrics()
    draw_tracked(d, (8 + pad_x, (img.height - asc - desc) // 2 - 2), label, font, OBSIDIAN, tracking)
    img.save(OUT / f"{label.lower()}.png")


def droplet(canvas: Image.Image, x: int, y: int, cell: int) -> None:
    """The pixel-art droplet from the app, with a halftone halo around it."""
    n = 52
    grid = icon.render_grid(n)
    d = ImageDraw.Draw(canvas)
    center = n / 2
    for gy in range(n):
        for gx in range(n):
            px = grid[gy][gx]
            cx = x + gx * cell
            cy = y + gy * cell
            if px is not None:
                d.rectangle([cx, cy, cx + cell - 2, cy + cell - 2], fill=px[:3] + (255,))
                continue
            dist = ((gx - center) ** 2 + (gy - center * 1.05) ** 2) ** 0.5 / center
            prob = max(0.0, 1.0 - dist * 1.25) ** 2 * 0.62
            if prob > (icon.BAYER4[gy & 3][gx & 3] + 0.5) / 16.0:
                s = max(2, cell // 3)
                o = (cell - s) // 2
                d.rectangle([cx + o, cy + o, cx + o + s, cy + o + s], fill=(120, 18, 36, 255))


def stamped_line(draw, xy, parts, font, bold):
    """One line of the tagline: plain words in bone, stamped words in solid red."""
    x, y = xy
    rng = random.Random(len(parts) * 977 + int(y))
    asc, desc = font.getmetrics()
    line_h = asc + desc
    for text, stamped in parts:
        if stamped:
            w = int(text_width(bold, text))
            draw.polygon(torn_polygon(x - 6, y + 4, x + w + 6, y + line_h - 2, rng, amp=2.2, step=6), fill=RED)
            draw.text((x, y), text, font=bold, fill=OBSIDIAN)
            x += w + 12
        else:
            draw.text((x, y), text, font=font, fill=BONE)
            x += font.getlength(text)


def banner() -> None:
    rng = random.Random(31)
    img = Image.new("RGBA", (1800, 630), OBSIDIAN)
    d = ImageDraw.Draw(img)

    droplet(img, 1170, 46, 10)

    tag_font = load_font("openmono-bold-latin.woff2", 168)
    tracking = 18
    w = int(text_width(tag_font, "VEIN", tracking))
    pad_x, pad_y = 54, 20
    x0, y0 = 48, 48
    asc, desc = tag_font.getmetrics()
    x1, y1 = x0 + w + pad_x * 2, y0 + asc + desc + pad_y
    d.polygon(torn_polygon(x0, y0, x1, y1, rng, amp=5, step=9), fill=RED)
    draw_tracked(d, (x0 + pad_x, y0 + pad_y // 2 - 6), "VEIN", tag_font, OBSIDIAN, tracking)

    reg = load_font("openmono-regular-latin.woff2", 40)
    bold = load_font("openmono-bold-latin.woff2", 40)
    stamped_line(d, (56, 336), [("a ", False), ("STUPIDLY FAST", True), (" media downloader.", False)], reg, bold)
    stamped_line(d, (56, 412), [("YT-DLP", True), (" + ", False), ("FFMPEG", True), (" in a ", False), ("NATIVE", True), (" window.", False)], reg, bold)
    stamped_line(d, (56, 488), [("written in ", False), ("BLOOD", True), (". one ", False), (".EXE", True), (". no electron.", False)], reg, bold)

    img.convert("RGB").save(OUT / "title.png", optimize=True)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    banner()
    for i, label in enumerate(["INSTALL", "FEATURES", "BUILD", "LICENSE"]):
        section_tag(label, 100 + i)
    for p in sorted(OUT.glob("*.png")):
        print(f"{p.relative_to(ROOT)}: {p.stat().st_size:,} bytes")


if __name__ == "__main__":
    main()
