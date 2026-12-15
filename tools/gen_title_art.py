#!/usr/bin/env python3
"""Generate the FancyMenu title screen art: a 1920x1080 night background and a transparent wordmark.

Run with Python 3.11+ and Pillow 10+: python tools/gen_title_art.py
Writes pack/config/fancymenu/assets/ttl_title_background.png and ttl_title_wordmark.png, used by
pack/config/fancymenu/customization/ttl_title_screen.txt. Deterministic (fixed seed). The motif: a
twilight sky over Jura's hills with two moons, one for each life, and a small slime on the near ridge.
Colours: deep blue #1D71B8, light blue #009FE3, accent yellow #FDC300. Font: Barlow if installed,
else Bahnschrift (Windows), else Segoe UI Bold / DejaVu Sans Bold.
"""

import argparse
import math
import random
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "pack/config/fancymenu/assets"
W, H = 1920, 1080
BLUE = (0x1D, 0x71, 0xB8)
LIGHT = (0x00, 0x9F, 0xE3)
YELLOW = (0xFD, 0xC3, 0x00)
NAVY = (0x07, 0x1C, 0x36)
FONT_CANDIDATES = (
    ("Barlow-ExtraBold.ttf", None), ("Barlow-Bold.ttf", None),
    ("bahnschrift.ttf", b"Bold"),
    ("segoeuib.ttf", None), ("DejaVuSans-Bold.ttf", None),
)
FONT_DIRS = (Path("C:/Windows/Fonts"), Path.home() / "AppData/Local/Microsoft/Windows/Fonts",
             Path("/usr/share/fonts/truetype/dejavu"), Path.home() / ".fonts")


def lerp(a, b, t):
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b))


def font(size: int) -> ImageFont.FreeTypeFont:
    for name, variation in FONT_CANDIDATES:
        for d in FONT_DIRS:
            p = d / name
            if p.is_file():
                f = ImageFont.truetype(str(p), size)
                if variation:
                    try:
                        f.set_variation_by_name(variation)
                    except (OSError, ValueError):
                        pass
                return f
    return ImageFont.load_default(size)


def glow(img: Image.Image, cx: int, cy: int, r: int, colour, strength: float) -> None:
    """Additive soft halo of radius r around (cx, cy)."""
    layer = Image.new("L", img.size, 0)
    ImageDraw.Draw(layer).ellipse((cx - r, cy - r, cx + r, cy + r), fill=round(255 * strength))
    layer = layer.filter(ImageFilter.GaussianBlur(r / 2.2))
    tint = Image.new("RGB", img.size, colour)
    img.paste(ImageChops.add(img, ImageChops.multiply(tint, Image.merge("RGB", (layer,) * 3))))


def ridge(seed: int, base: float, amp: float, waves) -> list[tuple[int, int]]:
    rnd = random.Random(seed)
    phases = [rnd.uniform(0, math.tau) for _ in waves]
    pts = []
    for x in range(0, W + 8, 8):
        y = base + sum(amp * a * math.sin(x / W * math.tau * f + p) for (f, a), p in zip(waves, phases))
        pts.append((x, round(y)))
    return pts + [(W, H), (0, H)]


def background() -> Image.Image:
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    stops = ((0.0, NAVY), (0.45, lerp(NAVY, BLUE, 0.75)), (0.72, BLUE), (0.86, LIGHT), (1.0, LIGHT))
    for y in range(H):
        t = y / (H - 1)
        for (t0, c0), (t1, c1) in zip(stops, stops[1:]):
            if t <= t1:
                d.line((0, y, W, y), fill=lerp(c0, c1, (t - t0) / (t1 - t0)))
                break

    rnd = random.Random(1987)
    for _ in range(170):
        x, y = rnd.randrange(W), round(H * 0.62 * rnd.random() ** 1.4)
        if abs(x - W / 2) < 330 and y < 300:  # keep the wordmark area calm
            continue
        v = rnd.randint(130, 235)
        r = 2 if rnd.random() < 0.12 else 1
        d.ellipse((x - r, y - r, x + r, y + r), fill=lerp(img.getpixel((x, y)), (255, 255, 255), v / 255))

    # Two moons: the first life (warm, full) and the second (cool crescent).
    glow(img, 400, 270, 170, (0xFF, 0xE6, 0xA8), 0.22)
    d.ellipse((400 - 92, 270 - 92, 400 + 92, 270 + 92), fill=(0xFE, 0xE0, 0x7A))
    d.ellipse((400 - 92 + 16, 270 - 92 + 10, 400 + 92 - 6, 270 + 92 - 14), fill=(0xFE, 0xD6, 0x4A))
    glow(img, 1550, 190, 140, LIGHT, 0.30)
    crescent = Image.new("L", img.size, 0)
    cd = ImageDraw.Draw(crescent)
    cd.ellipse((1550 - 50, 190 - 50, 1550 + 50, 190 + 50), fill=255)
    cd.ellipse((1550 - 50 + 24, 190 - 50 - 8, 1550 + 50 + 24, 190 + 50 - 8), fill=0)
    img.paste((0xD6, 0xF1, 0xFC), mask=crescent)
    d = ImageDraw.Draw(img)

    far = ridge(7, H * 0.80, 26, ((1.3, 1.0), (3.1, 0.5), (7.0, 0.2)))
    mid = ridge(11, H * 0.86, 30, ((0.9, 1.0), (2.4, 0.6), (9.0, 0.15)))
    near = ridge(23, H * 0.93, 24, ((0.7, 1.0), (1.9, 0.7), (11.0, 0.1)))
    d.polygon(far, fill=lerp(BLUE, NAVY, 0.35))
    d.polygon(mid, fill=lerp(BLUE, NAVY, 0.62))
    d.polygon(near, fill=lerp(NAVY, (0, 0, 0), 0.25))

    # A small slime on the near ridge, right of centre; the ridge is repainted over its base.
    sx = 1430
    sy = max(y for x, y in near[:-2] if abs(x - sx) <= 40)
    glow(img, sx, sy - 24, 70, LIGHT, 0.22)
    d = ImageDraw.Draw(img)
    d.ellipse((sx - 34, sy - 44, sx + 34, sy + 14), fill=LIGHT)
    d.polygon(((sx - 15, sy - 36), (sx, sy - 64), (sx + 15, sy - 36)), fill=LIGHT)
    d.ellipse((sx - 20, sy - 32, sx - 5, sy - 19), fill=(0xB8, 0xE9, 0xFB))
    d.polygon(near, fill=lerp(NAVY, (0, 0, 0), 0.25))
    return img


def wordmark() -> Image.Image:
    """1024x256 transparent title: TENSURA in white, TWO LIVES in yellow between two rules."""
    w, h = 1024, 256
    text = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(text)
    big, small = font(150), font(56)
    top = "TENSURA"
    tw = d.textlength(top, font=big)
    d.text(((w - tw) / 2, 10), top, font=big, fill=(255, 255, 255, 255))

    sub, spacing = "TWO LIVES", 14
    widths = [d.textlength(ch, font=small) for ch in sub]
    sw = sum(widths) + spacing * (len(sub) - 1)
    x, y = (w - sw) / 2, 178
    for ch, cw in zip(sub, widths):
        d.text((x, y), ch, font=small, fill=YELLOW + (255,))
        x += cw + spacing
    mid = y + 30
    d.rectangle(((w - sw) / 2 - 150, mid - 2, (w - sw) / 2 - 30, mid + 2), fill=YELLOW + (255,))
    d.rectangle(((w + sw) / 2 + 30, mid - 2, (w + sw) / 2 + 150, mid + 2), fill=YELLOW + (255,))

    shadow = Image.new("RGBA", (w, h), NAVY + (0,))
    shadow.putalpha(text.getchannel("A").point(lambda a: a * 0.85).filter(ImageFilter.GaussianBlur(7)))
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    out.alpha_composite(shadow, (0, 4))
    out.alpha_composite(text)
    return out


def main() -> None:
    argparse.ArgumentParser(description=__doc__.splitlines()[0]).parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    for name, img in (("ttl_title_background.png", background()), ("ttl_title_wordmark.png", wordmark())):
        path = OUT / name
        img.save(path, optimize=True)
        print(f"{path.relative_to(ROOT)}: {img.size[0]}x{img.size[1]}, {path.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
