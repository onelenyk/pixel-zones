#!/usr/bin/env python3
"""Exits 0 when the screenshot shows our watch face, 1 when it shows Wear OS chrome.

Detection is by the #4285F4 accent, which paints the time-box border and the
mini clock ring in every time-of-day period (the sky goes black at night, so
brightness is not a reliable signal).
"""
import os
import struct
import subprocess
import sys
import tempfile

ACCENT = (66, 133, 244)
ACCENT_TOLERANCE = 26
MIN_ACCENT_SAMPLES = 200
STEP = 2


def read_frame(path):
    with tempfile.TemporaryDirectory() as tmp:
        bmp = os.path.join(tmp, "frame.bmp")
        subprocess.run(["sips", "-s", "format", "bmp", path, "--out", bmp],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        data = open(bmp, "rb").read()

    offset = struct.unpack_from("<I", data, 10)[0]
    width, height = struct.unpack_from("<ii", data, 18)
    bpp = struct.unpack_from("<H", data, 28)[0]
    row = ((width * bpp // 8) + 3) // 4 * 4
    stride = bpp // 8
    height = abs(height)

    def pixel(x, y):
        yy = (height - 1 - y) if height else y
        p = offset + yy * row + x * stride
        return data[p + 2], data[p + 1], data[p]

    return pixel, width, height


def main(path):
    pixel, width, height = read_frame(path)
    hits = 0
    for y in range(0, height, STEP):
        for x in range(0, width, STEP):
            r, g, b = pixel(x, y)
            if (abs(r - ACCENT[0]) < ACCENT_TOLERANCE
                    and abs(g - ACCENT[1]) < ACCENT_TOLERANCE
                    and abs(b - ACCENT[2]) < ACCENT_TOLERANCE):
                hits += 1
    return 0 if hits >= MIN_ACCENT_SAMPLES else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
