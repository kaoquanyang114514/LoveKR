#!/usr/bin/env python3
"""Generate a simple KRFL app icon set for the LÖVE iOS AppIcon xcassets."""
import os
import sys
from PIL import Image, ImageDraw

OUT = sys.argv[1] if len(sys.argv) > 1 else "icon_out"

W, H = 1024, 1024


def base_icon():
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    # vertical gradient: deep night blue -> dark
    top = (16, 34, 64)
    bot = (6, 12, 26)
    for y in range(H):
        f = y / (H - 1)
        c = tuple(int(top[i] + (bot[i] - top[i]) * f) for i in range(3))
        d.line([(0, y), (W, y)], fill=c)
    # ground
    d.rectangle([0, 780, W, H], fill=(28, 46, 38))
    # castle tower
    stone = (148, 148, 152)
    dark = (96, 96, 104)
    # main body
    d.rectangle([380, 300, 644, 820], fill=stone, outline=dark, width=6)
    # crenellations
    for x in range(380, 645, 44):
        d.rectangle([x, 260, x + 26, 300], fill=stone, outline=dark, width=4)
    # door
    d.rectangle([470, 660, 554, 820], fill=(52, 36, 24), outline=(30, 20, 12), width=5)
    d.ellipse([470, 610, 554, 700], fill=(52, 36, 24), outline=(30, 20, 12), width=5)
    # window
    d.rectangle([482, 380, 542, 460], fill=(20, 26, 40), outline=dark, width=4)
    # flag
    d.rectangle([506, 140, 518, 262], fill=(70, 60, 50))
    d.polygon([(518, 148), (640, 185), (518, 222)], fill=(196, 48, 48))
    # stars
    import random
    rnd = random.Random(7)
    for _ in range(40):
        x, y = rnd.randint(30, W - 30), rnd.randint(30, 560)
        r = rnd.choice([2, 2, 3])
        d.ellipse([x - r, y - r, x + r, y + r], fill=(230, 230, 200))
    return img


def main():
    img = base_icon()
    os.makedirs(OUT, exist_ok=True)
    sizes = {
        "icon-29pt@1x.png": 29,
        "icon-29pt@2x.png": 58,
        "icon-29pt@3x.png": 87,
        "icon-40pt@1x.png": 40,
        "icon-40pt@2x.png": 80,
        "icon-40pt@3x.png": 120,
        "icon-60pt@2x.png": 120,
        "icon-60pt@3x.png": 180,
        "icon-76pt@1x.png": 76,
        "icon-76pt@2x.png": 152,
        "icon-83.5pt@2x.png": 167,
        "icon-1024pt@1x.png": 1024,
    }
    for name, s in sizes.items():
        img.resize((s, s), Image.LANCZOS).save(os.path.join(OUT, name))
    print("wrote", len(sizes), "icons to", OUT)


if __name__ == "__main__":
    main()
