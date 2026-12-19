#!/usr/bin/env python3
"""Generate KRFL app icon set using ONLY the Python standard library (no PIL).
Draws a simple night-sky + castle silhouette in pure PNG bytes."""
import os
import sys
import zlib
import struct
import random

OUT = sys.argv[1] if len(sys.argv) > 1 else "icon_out"
W = H = 1024


def make_png(w, h, raw_rows):
    raw = bytearray()
    for row in raw_rows:
        raw.append(0)  # filter type 0
        raw.extend(row)

    def chunk(t, d):
        c = t + d
        return struct.pack(">I", len(d)) + c + struct.pack(">I", zlib.crc32(c) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)  # 8-bit RGBA
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 6)) + chunk(b"IEND", b""))


def base_rows():
    rows = []
    rnd = random.Random(7)
    stars = [(rnd.randint(30, W - 30), rnd.randint(30, 560),
              rnd.choice([1, 1, 2])) for _ in range(45)]
    for y in range(H):
        f = y / (H - 1)
        rb = int(16 + (6 - 16) * f)
        gb = int(34 + (12 - 34) * f)
        bb = int(64 + (26 - 64) * f)
        row = bytearray()
        for x in range(W):
            r, g, b = rb, gb, bb
            # night sky gradient default; stars
            for sx, sy, sr in stars:
                if (x - sx) ** 2 + (y - sy) ** 2 <= sr * sr:
                    r, g, b = 235, 235, 210
                    break
            # ground
            if y >= 780:
                r, g, b = 28, 50, 40
            # castle body
            if 380 <= x <= 644 and 300 <= y <= 820:
                r, g, b = 150, 150, 155
            # crenellations
            if 260 <= y < 300 and 380 <= x <= 644 and ((x - 380) % 44) < 26:
                r, g, b = 150, 150, 155
            # window
            if 482 <= x <= 542 and 380 <= y <= 460:
                r, g, b = 22, 28, 44
            # door (rounded top)
            if 470 <= x <= 554 and 660 <= y <= 820:
                r, g, b = 52, 36, 24
            if 470 <= x <= 554 and 605 <= y < 660:
                dx, dy = x - 512, y - 650
                if (dx * dx) / 1764.0 + (dy * dy) / 2025.0 <= 1.0:
                    r, g, b = 52, 36, 24
            # flag pole
            if 506 <= x <= 518 and 140 <= y <= 262:
                r, g, b = 72, 62, 50
            # flag (triangle)
            if 518 <= x <= 640 and 148 <= y <= 222:
                if x <= 518 + (640 - 518) * (1 - abs(y - 185) / 37.0):
                    r, g, b = 200, 50, 50
            row.extend((r, g, b, 255))
        rows.append(row)
    return rows


def resize(rows, sw, sh, size):
    out = []
    for y in range(size):
        sy = y * sh // size
        src = rows[sy]
        row = bytearray()
        for x in range(size):
            sx = x * sw // size
            i = sx * 4
            row.extend(src[i:i + 4])
        out.append(row)
    return out


def main():
    os.makedirs(OUT, exist_ok=True)
    base = base_rows()
    sizes = {
        "icon-29pt@1x.png": 29, "icon-29pt@2x.png": 58, "icon-29pt@3x.png": 87,
        "icon-40pt@1x.png": 40, "icon-40pt@2x.png": 80, "icon-40pt@3x.png": 120,
        "icon-60pt@2x.png": 120, "icon-60pt@3x.png": 180,
        "icon-76pt@1x.png": 76, "icon-76pt@2x.png": 152,
        "icon-83.5pt@2x.png": 167, "icon-1024pt@1x.png": 1024,
    }
    for name, s in sizes.items():
        data = make_png(s, s, resize(base, W, H, s))
        with open(os.path.join(OUT, name), "wb") as f:
            f.write(data)
    print("wrote", len(sizes), "icons to", OUT)


if __name__ == "__main__":
    main()
