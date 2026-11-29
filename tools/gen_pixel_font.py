#!/usr/bin/env python3
"""Generates the pixel-font glyph PNGs into app/src/main/res/drawable/.

One PNG per glyph is required: WFF's <BitmapFont> has no atlas mode, each
<Character> points at its own image via `resource="glyphN"`.

    python3 tools/gen_pixel_font.py
"""
import os
import struct
import zlib

OUT_DIR = os.path.join(os.path.dirname(__file__), "..", "app", "src", "main", "res", "drawable")

SCALE = 4
GLYPH_W = 5
GLYPH_H = 7

GLYPHS = {
    "0": ["01110", "10001", "10011", "10101", "11001", "10001", "01110"],
    "1": ["00100", "01100", "00100", "00100", "00100", "00100", "01110"],
    "2": ["01110", "10001", "00001", "00010", "00100", "01000", "11111"],
    "3": ["11111", "00010", "00100", "00010", "00001", "10001", "01110"],
    "4": ["00010", "00110", "01010", "10010", "11111", "00010", "00010"],
    "5": ["11111", "10000", "11110", "00001", "00001", "10001", "01110"],
    "6": ["00110", "01000", "10000", "11110", "10001", "10001", "01110"],
    "7": ["11111", "00001", "00010", "00100", "01000", "01000", "01000"],
    "8": ["01110", "10001", "10001", "01110", "10001", "10001", "01110"],
    "9": ["01110", "10001", "10001", "01111", "00001", "00010", "01100"],
    ":": ["00000", "00100", "00100", "00000", "00100", "00100", "00000"],
}

FILE_NAMES = {":": "glyphcolon"}


def png_rgba(width, height, pixels):
    raw = b"".join(
        b"\x00" + b"".join(pixels[y][x] for x in range(width))
        for y in range(height)
    )

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw, 9))
            + chunk(b"IEND", b""))


def render(bitmap):
    width = GLYPH_W * SCALE
    height = GLYPH_H * SCALE
    pixels = [[b"\x00\x00\x00\x00" for _ in range(width)] for _ in range(height)]
    for gy, row in enumerate(bitmap):
        for gx, cell in enumerate(row):
            if cell != "1":
                continue
            for y in range(gy * SCALE, (gy + 1) * SCALE):
                for x in range(gx * SCALE, (gx + 1) * SCALE):
                    pixels[y][x] = b"\xff\xff\xff\xff"
    return png_rgba(width, height, pixels)


if __name__ == "__main__":
    os.makedirs(OUT_DIR, exist_ok=True)
    for glyph, bitmap in GLYPHS.items():
        if len(bitmap) != GLYPH_H or any(len(row) != GLYPH_W for row in bitmap):
            raise SystemExit(f"glyph {glyph!r} has wrong dimensions")
        name = FILE_NAMES.get(glyph, f"glyph{glyph}")
        path = os.path.join(OUT_DIR, f"{name}.png")
        with open(path, "wb") as f:
            f.write(render(bitmap))
    print(f"wrote {len(GLYPHS)} glyphs to {os.path.normpath(OUT_DIR)} "
          f"({GLYPH_W * SCALE}x{GLYPH_H * SCALE}px each)")
