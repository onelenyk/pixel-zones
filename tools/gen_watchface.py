#!/usr/bin/env python3
"""Generates app/src/main/res/raw/watchface.xml (Watch Face Format v2).

"Pixel Zones" for Wear OS 5: sky bands that follow the time of day, a pixel sun
by day / pixel moon and stars by night, pixel mountains, a pixel bitmap font for
the time, live analog hands, complication slots, a pixel grid, and a dedicated
always-on-display layout.

    python3 tools/gen_pixel_font.py   # first: writes the glyph PNGs
    python3 tools/gen_watchface.py

All coordinates must stay integers: the Wear OS renderer misplaces or drops
<PartDraw> elements with fractional x/y, even though the WFF schema allows them.
"""
import math
import os
import sys

OUT = os.path.join(os.path.dirname(__file__), "..", "app", "src", "main", "res", "raw", "watchface.xml")

CANVAS = 450
BAND_ROWS = 5
MOUNTAIN_BASE_Y = 450
MOUNTAIN_STEP = 9

SKIES = {
    "morning": [("#9FD8EE", "#87CEEB"), ("#87CEEB", "#B0E0E6"), ("#FFE3B0", "#FFC48F")],
    "noon": [("#4A90E2", "#6FB7E8"), ("#6FB7E8", "#87CEEB"), ("#A8D8F0", "#C9E8F7")],
    "evening": [("#B34A6B", "#FF6B6B"), ("#FF6B6B", "#FFA07A"), ("#FFA07A", "#FFC9A0")],
    "night": [("#12132B", "#1A1A2E"), ("#1A1A2E", "#16213E"), ("#16213E", "#0F1626")],
}
MOUNTAINS = [(45, 180, 135, "#2d5016"), (135, 225, 169, "#1a3009"), (203, 202, 146, "#3d6b1e")]
MOUNTAINS_NIGHT = [(45, 180, 135, "#16260E"), (135, 225, 169, "#0B1505"), (203, 202, 146, "#1E3610")]

SUN_CENTER_X = 336
SUN_CENTER_Y = 112
SUN_CORE = 52
SUN_MID = 66
SUN_OUTER = 80

TIME_BOX_X = 158
TIME_BOX_Y = 22
TIME_BOX_W = 134
TIME_BOX_H = 44
TIME_BOX_BORDER = 4
TIME_BOX_FILL = "#CC000000"
ACCENT = "[CONFIGURATION.accent.0]"
TIME_BOX_COLOR = ACCENT
TIME_FONT_SIZE = 28
AMBIENT_TIME_Y = 186
AMBIENT_TIME_SIZE = 88

CLOUD_SHAPE = [(0, 8, 56, 12), (12, 0, 22, 8), (40, 4, 12, 4), (8, 20, 40, 6)]
CLOUDS = [("cloud_low", 104, 60, 3), ("cloud_high", 132, 260, 5)]

GRID_STEP = 30
GRID_ALPHA = 60

CLOCK_CENTER_X = 225
CLOCK_CENTER_Y = 348
CLOCK_RADIUS = 67
CLOCK_FILL = "#B3000000"
CLOCK_RING_COLOR = ACCENT
CLOCK_RING_WIDTH = 5
HAND_HOUR_LEN = 38
HAND_HOUR_WIDTH = 10
HAND_MINUTE_LEN = 56
HAND_MINUTE_WIDTH = 6
HAND_SECOND_LEN = 62
HAND_SECOND_WIDTH = 3

ACCENT_OPTIONS = [
    ("0", "accent_blue", "#4285F4"),
    ("1", "accent_sunset", "#FF8C00"),
    ("2", "accent_mint", "#2EC27E"),
    ("3", "accent_rose", "#FF6B6B"),
]
FLAVORS = [
    ("blue", "flavor_blue", "0"),
    ("sunset", "flavor_sunset", "1"),
    ("mint", "flavor_mint", "2"),
]

GLYPHS = "0123456789:"
GLYPH_W = 20
GLYPH_H = 28

COMPLICATIONS = [
    ("steps", 25, 195, "STEP_COUNT", "Steps"),
    ("battery", 325, 195, "WATCH_BATTERY", "Battery"),
]
COMP_SIZE = 100


def fmt(value):
    return str(int(round(value)))


def part(x, y, w, h, body, extra_attrs="", children=""):
    attrs = f'x="{fmt(x)}" y="{fmt(y)}" width="{fmt(w)}" height="{fmt(h)}"'
    if extra_attrs:
        attrs += " " + extra_attrs
    return f'      <PartDraw {attrs}>\n{children}        {body}\n      </PartDraw>'


def rect_fill(x, y, w, h, color, extra_attrs=""):
    shape = (f'<Rectangle x="0" y="0" width="{fmt(w)}" height="{fmt(h)}">'
             f'<Fill color="{color}" /></Rectangle>')
    return part(x, y, w, h, shape, extra_attrs=extra_attrs)


def hex_to_rgb(color):
    c = color.lstrip("#")
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))


def lerp(c1, c2, t):
    a, b = hex_to_rgb(c1), hex_to_rgb(c2)
    r, g, bl = (round(a[i] + (b[i] - a[i]) * t) for i in range(3))
    return f"#{r:02X}{g:02X}{bl:02X}"


def sky(zone_pairs):
    row_h = CANVAS / (3 * BAND_ROWS)
    return [
        rect_fill(0, z * (CANVAS / 3) + i * row_h, CANVAS, math.ceil(row_h) + 1,
                  lerp(top, bottom, i / (BAND_ROWS - 1)))
        for z, (top, bottom) in enumerate(zone_pairs)
        for i in range(BAND_ROWS)
    ]


def sun():
    return [
        rect_fill(SUN_CENTER_X - size / 2, SUN_CENTER_Y - size / 2, size, size, color)
        for size, color in ((SUN_OUTER, "#FF8C00"), (SUN_MID, "#FFA500"), (SUN_CORE, "#FFD700"))
    ]


def moon():
    out = []
    cell, span = 9, 3
    for gy in range(-span, span + 1):
        for gx in range(-span, span + 1):
            if math.hypot(gx, gy) > span + 0.3:
                continue
            if math.hypot(gx - 1.6, gy + 0.8) < span * 0.8:
                continue
            out.append(rect_fill(SUN_CENTER_X + gx * cell - cell / 2,
                                 SUN_CENTER_Y + gy * cell - cell / 2, cell, cell, "#D9D9D9"))
    return out


def stars():
    points = [(110, 45), (170, 72), (250, 48), (290, 112), (60, 118), (150, 130), (320, 60)]
    return [rect_fill(x, y, 4, 4, "#FFFFFF") for x, y in points]


def mountain(base_x, width, height, color):
    rows = max(1, height // MOUNTAIN_STEP)
    out = []
    for i in range(rows):
        t = (i + 1) / rows
        row_w = width * t
        out.append(rect_fill(base_x + (width - row_w) / 2,
                             MOUNTAIN_BASE_Y - height + i * MOUNTAIN_STEP,
                             max(2, row_w), MOUNTAIN_STEP + 1, color))
    return out


def grid():
    out = []
    for x in range(0, CANVAS + 1, GRID_STEP):
        out.append(rect_fill(x, 0, 1, CANVAS, "#000000", extra_attrs=f' alpha="{GRID_ALPHA}"'))
    for y in range(0, CANVAS + 1, GRID_STEP):
        out.append(rect_fill(0, y, CANVAS, 1, "#000000", extra_attrs=f' alpha="{GRID_ALPHA}"'))
    return out


def cloud_group(name, y, offset, speed):
    blocks = "\n".join(
        rect_fill(x, yy, w, h, "#FFFFFF", extra_attrs=' alpha="120"')
        for x, yy, w, h in CLOUD_SHAPE
    )
    return f'''
    <Group name="{name}" x="0" y="{y}" width="{CANVAS}" height="40">
      <Transform target="x" value="(([SECOND] * {speed}) + {offset}) % 620 - 80" />
{blocks}
    </Group>'''.rstrip()


def hand(length, width, color, expression):
    shape = (f'<Rectangle x="0" y="0" width="{fmt(width)}" height="{fmt(length)}">'
             f'<Fill color="{color}" /></Rectangle>')
    return part(CLOCK_CENTER_X - width / 2, CLOCK_CENTER_Y - length, width, length, shape,
                extra_attrs='pivotX="0.5" pivotY="1"',
                children=f'        <Transform target="angle" value="{expression}" />\n')


def user_configurations():
    options = "\n".join(
        f'      <ColorOption id="{opt_id}" displayName="{name}" colors="{color}" />'
        for opt_id, name, color in ACCENT_OPTIONS
    )
    flavors = "\n".join(
        f'      <Flavor id="{flavor_id}" displayName="{name}">\n'
        f'        <Configuration id="accent" optionId="{option_id}" />\n'
        f'      </Flavor>'
        for flavor_id, name, option_id in FLAVORS
    )
    return f'''  <UserConfigurations>
    <ColorConfiguration id="accent" displayName="accent_label" defaultValue="0">
{options}
    </ColorConfiguration>
    <Flavors defaultValue="blue">
{flavors}
    </Flavors>
  </UserConfigurations>'''


def bitmap_fonts():
    lines = ["  <BitmapFonts>", '    <BitmapFont name="pixel">']
    for glyph in GLYPHS:
        res = "glyphcolon" if glyph == ":" else f"glyph{glyph}"
        lines.append(f'      <Character name="{glyph}" resource="{res}" '
                     f'width="{GLYPH_W}" height="{GLYPH_H}" />')
    lines.append("    </BitmapFont>")
    lines.append("  </BitmapFonts>")
    return "\n".join(lines)


def multi_condition(branches, default_body):
    expressions = "\n".join(
        f'        <Expression name="{name}"><![CDATA[{expr}]]></Expression>'
        for name, expr, _ in branches
    )
    compares = "\n".join(
        f'      <Compare expression="{name}">\n{chr(10).join(body)}\n      </Compare>'
        for name, _, body in branches
    )
    return f'''
    <Condition>
      <Expressions>
{expressions}
      </Expressions>
{compares}
      <Default>
{chr(10).join(default_body)}
      </Default>
    </Condition>'''.rstrip()


def complication_slot(slot_id, x, y, provider, label):
    size = COMP_SIZE
    background = f'''        <PartDraw x="0" y="0" width="{size}" height="{size}">
          <Ellipse x="0" y="0" width="{size}" height="{size}">
            <Fill color="#B3000000" />
          </Ellipse>
        </PartDraw>'''
    text_body = f'''        <PartText x="0" y="0" width="{size}" height="{size}">
          <Text align="CENTER">
            <Font family="SYNC_TO_DEVICE" size="22" color="#FFFFFF">
              <Template>%s<Parameter expression="[COMPLICATION.TEXT]" /></Template>
            </Font>
          </Text>
        </PartText>'''
    return f'''
    <ComplicationSlot x="{x}" y="{y}" width="{size}" height="{size}" slotId="{slot_id}"
                      displayName="{label}" supportedTypes="SHORT_TEXT EMPTY" isCustomizable="TRUE">
      <Variant mode="AMBIENT" target="alpha" value="0" />
      <DefaultProviderPolicy defaultSystemProvider="{provider}" defaultSystemProviderType="SHORT_TEXT" />
      <BoundingOval x="0" y="0" width="{size}" height="{size}" outlinePadding="2.0" />
      <Complication type="SHORT_TEXT">
{background}
{text_body}
      </Complication>
      <Complication type="EMPTY">
{background}
      </Complication>
    </ComplicationSlot>'''.rstrip()


def build(period="auto"):
    p = [
        '<?xml version="1.0" encoding="utf-8"?>',
        "<!--\n"
        "  GENERATED by tools/gen_watchface.py - do not hand-edit.\n"
        "  Watch Face Format v2, Wear OS 5+. Canvas is 450x450 logical units.\n"
        "-->",
        f'<WatchFace width="{CANVAS}" height="{CANVAS}">',
        '  <Metadata key="CLOCK_TYPE" value="ANALOG" />',
        '  <Metadata key="PREVIEW_TIME" value="10:08:00" />',
        bitmap_fonts(),
        user_configurations(),
        '  <Scene backgroundColor="#000000">',
        '    <Group name="scene" x="0" y="0" width="450" height="450">',
        '      <Variant mode="AMBIENT" target="alpha" value="0" />',
    ]

    if period == "auto":
        p.append(multi_condition(
            [
                ("isMorning", "[HOUR_0_23] >= 6 && [HOUR_0_23] < 12", sky(SKIES["morning"])),
                ("isNoon", "[HOUR_0_23] >= 12 && [HOUR_0_23] < 18", sky(SKIES["noon"])),
                ("isEvening", "[HOUR_0_23] >= 18 && [HOUR_0_23] < 21", sky(SKIES["evening"])),
            ],
            sky(SKIES["night"]),
        ))
        p.append(multi_condition(
            [("isNight", "[HOUR_0_23] >= 21 || [HOUR_0_23] < 6", moon() + stars())],
            sun(),
        ))
        p.append(multi_condition(
            [("isNight", "[HOUR_0_23] >= 21 || [HOUR_0_23] < 6",
              [m for spec in MOUNTAINS_NIGHT for m in mountain(*spec)])],
            [m for spec in MOUNTAINS for m in mountain(*spec)],
        ))
    else:
        is_night = period == "night"
        p.extend(sky(SKIES[period]))
        p.extend((moon() + stars()) if is_night else sun())
        for spec in (MOUNTAINS_NIGHT if is_night else MOUNTAINS):
            p.extend(mountain(*spec))

    for name, y, offset, speed in CLOUDS:
        p.append(cloud_group(name, y, offset, speed))

    p.extend(grid())
    p.append(f'''
    <PartDraw x="{TIME_BOX_X}" y="{TIME_BOX_Y}" width="{TIME_BOX_W}" height="{TIME_BOX_H}">
      <Rectangle x="0" y="0" width="{TIME_BOX_W}" height="{TIME_BOX_H}">
        <Fill color="{TIME_BOX_FILL}" />
        <Stroke color="{TIME_BOX_COLOR}" thickness="{TIME_BOX_BORDER}" />
      </Rectangle>
    </PartDraw>'''.rstrip())
    p.append('    </Group>')

    p.append(f'''
    <DigitalClock x="0" y="0" width="{CANVAS}" height="{CANVAS}">
      <TimeText format="hh:mm" hourFormat="SYNC_TO_DEVICE" align="CENTER"
                x="{TIME_BOX_X}" y="{TIME_BOX_Y}" width="{TIME_BOX_W}" height="{TIME_BOX_H}" alpha="255">
        <Variant mode="AMBIENT" target="alpha" value="0" />
        <BitmapFont family="pixel" size="{TIME_FONT_SIZE}" color="{TIME_BOX_COLOR}" />
      </TimeText>
      <TimeText format="hh:mm" hourFormat="SYNC_TO_DEVICE" align="CENTER"
                x="0" y="{AMBIENT_TIME_Y}" width="{CANVAS}" height="90" alpha="0">
        <Variant mode="AMBIENT" target="alpha" value="255" />
        <BitmapFont family="pixel" size="{AMBIENT_TIME_SIZE}" color="#FFFFFF" />
      </TimeText>
    </DigitalClock>'''.rstrip())

    diameter = CLOCK_RADIUS * 2
    p.append('    <Group name="miniclock" x="0" y="0" width="450" height="450">')
    p.append('      <Variant mode="AMBIENT" target="alpha" value="0" />')
    p.append(f'''
    <PartDraw x="{CLOCK_CENTER_X - CLOCK_RADIUS}" y="{CLOCK_CENTER_Y - CLOCK_RADIUS}" width="{diameter}" height="{diameter}">
      <Ellipse x="0" y="0" width="{diameter}" height="{diameter}">
        <Fill color="{CLOCK_FILL}" />
        <Stroke color="{CLOCK_RING_COLOR}" thickness="{CLOCK_RING_WIDTH}" />
      </Ellipse>
    </PartDraw>'''.rstrip())
    p.append(rect_fill(CLOCK_CENTER_X - 5, CLOCK_CENTER_Y - 5, 10, 10, CLOCK_RING_COLOR))
    p.append(hand(HAND_HOUR_LEN, HAND_HOUR_WIDTH, "#FFFFFF",
                  "([HOUR_0_23] * 30) + ([MINUTE] * 0.5)"))
    p.append(hand(HAND_MINUTE_LEN, HAND_MINUTE_WIDTH, "#FFFFFF", "[MINUTE] * 6"))
    p.append(hand(HAND_SECOND_LEN, HAND_SECOND_WIDTH, CLOCK_RING_COLOR, "[SECOND] * 6"))
    p.append('    </Group>')

    for slot_id, x, y, provider, label in COMPLICATIONS:
        p.append(complication_slot(slot_id, x, y, provider, label))

    p.append("  </Scene>")
    p.append("</WatchFace>")
    return "\n".join(p) + "\n"


PERIODS = ("auto", "morning", "noon", "evening", "night")


if __name__ == "__main__":
    period = sys.argv[1] if len(sys.argv) > 1 else "auto"
    if period not in PERIODS:
        sys.exit(f"unknown period {period!r}; choose from {', '.join(PERIODS)}")
    out = sys.argv[2] if len(sys.argv) > 2 else OUT
    xml = build(period)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        f.write(xml)
    print(f"wrote {os.path.normpath(out)} period={period} ({len(xml)} bytes)")
