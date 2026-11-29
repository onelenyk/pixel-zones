#!/usr/bin/env python3
"""Writes one resource set per debug flavour so every UI variant installs side by side.

    auto    -> app/src/main (time-driven, the real thing)
    morning -> app/src/morning   (forced morning palette, sun low-left)
    noon    -> app/src/noon      (forced noon palette, sun high-right)
    evening -> app/src/evening   (forced evening palette, sun setting)
    night   -> app/src/night     (forced night palette, moon + stars)

Each flavour gets its own app label so the watch face picker distinguishes them.
Run before building:

    python3 tools/gen_variants.py
"""
import os
import subprocess
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
LABELS = {
    "morning": "Pixel Morning",
    "noon": "Pixel Noon",
    "evening": "Pixel Evening",
    "night": "Pixel Night",
}


def main():
    for flavour, label in LABELS.items():
        res = os.path.join(ROOT, "app", "src", flavour, "res")
        xml = os.path.join(res, "raw", "watchface.xml")
        subprocess.run([sys.executable, os.path.join(ROOT, "tools", "gen_watchface.py"),
                        flavour, xml], check=True)

        values = os.path.join(res, "values")
        os.makedirs(values, exist_ok=True)
        with open(os.path.join(values, "strings.xml"), "w", encoding="utf-8") as f:
            f.write('<?xml version="1.0" encoding="utf-8"?>\n<resources>\n'
                    f'    <string name="watch_face_name">{label}</string>\n'
                    '</resources>\n')
        print(f"  label: {label}")


if __name__ == "__main__":
    main()
    print("variants ready")
