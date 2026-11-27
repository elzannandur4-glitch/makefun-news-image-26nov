#!/usr/bin/env python3
"""One-page newspaper image for 26 November 2026.

Renders a 1024x1024 PNG: a navy masthead, eight news stories with
category chips, and a sources footer. Pure standard library — the pixel
buffer, the bitmap typeface and the PNG encoder are all written here.
"""

import os
import struct
import sys
import zlib

PAGE_W = 1024
PAGE_H = 1024

# ---------------------------------------------------------------------------
# Palette
# ---------------------------------------------------------------------------
NAVY = (13, 43, 69)
GOLD = (232, 185, 58)
GOLD_RULE = (217, 165, 33)
INK = (26, 26, 26)
BODY = (51, 51, 51)
GREY = (136, 136, 136)
PAPER = (255, 255, 255)
RULE = (216, 216, 216)
WHITE = (255, 255, 255)

CHIP_COLOURS = {
    "OIL": (31, 78, 121),
    "TARIFFS": (31, 122, 92),
    "SHARES": (123, 45, 139),
    "CRASH": (168, 50, 50),
    "COURTS": (90, 107, 125),
    "ASIA": (46, 125, 50),
    "CONFLICT": (176, 58, 46),
    "SPACE": (183, 149, 11),
}

# ---------------------------------------------------------------------------
# Bitmap typeface
#
# Every glyph is a 5-wide, 7-tall grid. "#" is an inked cell, "." is blank.
# Lowercase letters sit on the baseline with the descenders of g, j, p, q
# and y dropping into the bottom rows.
# ---------------------------------------------------------------------------
GLYPHS = {
    "A": (".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "B": ("####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."),
    "C": (".####", "#....", "#....", "#....", "#....", "#....", ".####"),
    "D": ("####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."),
    "E": ("#####", "#....", "#....", "####.", "#....", "#....", "#####"),
    "F": ("#####", "#....", "#....", "####.", "#....", "#....", "#...."),
    "G": (".####", "#....", "#....", "#.###", "#...#", "#...#", ".###."),
    "H": ("#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "I": ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "#####"),
    "J": ("..###", "....#", "....#", "....#", "....#", "#...#", ".###."),
    "K": ("#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"),
    "L": ("#....", "#....", "#....", "#....", "#....", "#....", "#####"),
    "M": ("#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"),
    "N": ("#...#", "##..#", "##..#", "#.#.#", "#..##", "#..##", "#...#"),
    "O": (".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "P": ("####.", "#...#", "#...#", "####.", "#....", "#....", "#...."),
    "Q": (".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"),
    "R": ("####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"),
    "S": (".####", "#....", "#....", ".###.", "....#", "....#", "####."),
    "T": ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."),
    "U": ("#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "V": ("#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."),
    "W": ("#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"),
    "X": ("#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"),
    "Y": ("#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."),
    "Z": ("#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"),
    "a": (".....", ".....", ".###.", "....#", ".####", "#...#", ".###."),
    "b": ("#....", "#....", "####.", "#...#", "#...#", "#...#", "####."),
    "c": (".....", ".....", ".####", "#....", "#....", "#....", ".####"),
    "d": ("....#", "....#", ".####", "#...#", "#...#", "#...#", ".####"),
    "e": (".....", ".....", ".###.", "#...#", "#####", "#....", ".###."),
    "f": ("..##.", ".#...", ".#...", "####.", ".#...", ".#...", ".#..."),
    "g": (".....", ".....", ".####", "#...#", "#...#", ".####", "....#"),
    "h": ("#....", "#....", "####.", "#...#", "#...#", "#...#", "#...#"),
    "i": (".....", "..#..", ".....", ".##..", "..#..", "..#..", ".###."),
    "j": (".....", "....#", ".....", "..##.", "...#.", "...#.", "##.#."),
    "k": ("#....", "#....", "#..#.", "#.#..", "##...", "#.#..", "#..#."),
    "l": (".##..", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."),
    "m": (".....", ".....", "##.#.", "#.#.#", "#.#.#", "#.#.#", "#.#.#"),
    "n": (".....", ".....", "####.", "#...#", "#...#", "#...#", "#...#"),
    "o": (".....", ".....", ".###.", "#...#", "#...#", "#...#", ".###."),
    "p": (".....", ".....", "####.", "#...#", "#...#", "####.", "#...."),
    "q": (".....", ".....", ".####", "#...#", "#...#", ".####", "....#"),
    "r": (".....", ".....", "#.##.", "##..#", "#....", "#....", "#...."),
    "s": (".....", ".....", ".####", "#....", ".###.", "....#", "####."),
    "t": (".....", ".#...", "####.", ".#...", ".#...", ".#...", "..##."),
    "u": (".....", ".....", "#...#", "#...#", "#...#", "#...#", ".###."),
    "v": (".....", ".....", "#...#", "#...#", "#...#", ".#.#.", "..#.."),
    "w": (".....", ".....", "#...#", "#...#", "#.#.#", "#.#.#", ".#.#."),
    "x": (".....", ".....", "#...#", ".#.#.", "..#..", ".#.#.", "#...#"),
    "y": (".....", ".....", "#...#", "#...#", ".####", "....#", ".###."),
    "z": (".....", ".....", "#####", "...#.", "..#..", ".#...", "#####"),
    "0": (".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "1": ("..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."),
    "2": (".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"),
    "3": ("####.", "....#", "....#", ".###.", "....#", "....#", "####."),
    "4": ("...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."),
    "5": ("#####", "#....", "####.", "....#", "....#", "#...#", ".###."),
    "6": (".###.", "#....", "#....", "####.", "#...#", "#...#", ".###."),
    "7": ("#####", "....#", "...#.", "...#.", "..#..", "..#..", "..#.."),
    "8": (".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."),
    "9": (".###.", "#...#", "#...#", ".####", "....#", "....#", ".###."),
    " ": (".....", ".....", ".....", ".....", ".....", ".....", "....."),
    ".": (".....", ".....", ".....", ".....", ".....", ".....", ".##.."),
    ",": (".....", ".....", ".....", ".....", ".....", ".##..", ".#..."),
    "-": (".....", ".....", ".....", "#####", ".....", ".....", "....."),
    ":": (".....", ".##..", ".##..", ".....", ".##..", ".##..", "....."),
    "$": ("..#..", ".####", "#.#..", ".###.", "..#.#", "####.", "..#.."),
    "'": ("..#..", "..#..", ".#...", ".....", ".....", ".....", "....."),
}

GLYPH_W = 5
GLYPH_H = 7
ADVANCE = 6  # glyph width plus one blank column, in font units


def text_width(text, scale):
    """Pixel width of a string at the given scale."""
    return len(text) * ADVANCE * scale


# ---------------------------------------------------------------------------
# Pixel buffer
# ---------------------------------------------------------------------------
class Page:
    def __init__(self, width, height, background):
        self.width = width
        self.height = height
        self.pixels = bytearray(width * height * 3)
        self.fill(background)

    def fill(self, colour):
        r, g, b = colour
        self.pixels[:] = bytes((r, g, b)) * (self.width * self.height)

    def set_pixel(self, x, y, colour):
        if 0 <= x < self.width and 0 <= y < self.height:
            i = (y * self.width + x) * 3
            self.pixels[i], self.pixels[i + 1], self.pixels[i + 2] = colour

    def rect(self, x, y, w, h, colour):
        x0 = max(0, x)
        y0 = max(0, y)
        x1 = min(self.width, x + w)
        y1 = min(self.height, y + h)
        if x1 <= x0 or y1 <= y0:
            return
        row = bytes(colour) * (x1 - x0)
        for yy in range(y0, y1):
            start = (yy * self.width + x0) * 3
            self.pixels[start:start + len(row)] = row

    def draw_glyph(self, ch, x, y, scale, colour):
        rows = GLYPHS.get(ch)
        if rows is None:
            return
        for gy, row in enumerate(rows):
            for gx, cell in enumerate(row):
                if cell == "#":
                    self.rect(
                        x + gx * scale, y + gy * scale, scale, scale, colour
                    )

    def draw_text(self, text, x, y, scale, colour, bold=False):
        """Draw a string. bold draws a second pass one pixel to the right."""
        cursor = x
        for ch in text:
            self.draw_glyph(ch, cursor, y, scale, colour)
            if bold:
                self.draw_glyph(ch, cursor + 1, y, scale, colour)
            cursor += ADVANCE * scale
        return cursor


# ---------------------------------------------------------------------------
# PNG encoder (colour type 2, 8-bit, filter 0 scanlines)
# ---------------------------------------------------------------------------
def _chunk(kind, data):
    out = struct.pack(">I", len(data)) + kind + data
    out += struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    return out


def save_png(page, path):
    header = struct.pack(
        ">IIBBBBB", page.width, page.height, 8, 2, 0, 0, 0
    )
    raw = bytearray()
    stride = page.width * 3
    for y in range(page.height):
        raw.append(0)
        raw += page.pixels[y * stride:(y + 1) * stride]
    png = (
        b"\x89PNG\r\n\x1a\n"
        + _chunk(b"IHDR", header)
        + _chunk(b"IDAT", zlib.compress(bytes(raw), 9))
        + _chunk(b"IEND", b"")
    )
    with open(path, "wb") as fh:
        fh.write(png)


# ---------------------------------------------------------------------------
# Content — the eight stories of 26 November 2026
# ---------------------------------------------------------------------------
STORIES = [
    (
        "OIL",
        "Saudi refinery hit as oil tops $94",
        "Houthis claim strikes on Ras Tanura as Brent crude climbs.",
    ),
    (
        "TARIFFS",
        "Trump sets new tariffs on China",
        "New duties hit partners, with China facing the steepest rate.",
    ),
    (
        "SHARES",
        "Stocks fall almost 4 percent",
        "AI fears drag shares lower as tech stocks slide.",
    ),
    (
        "CRASH",
        "31 killed in Cairo tanker fire",
        "A fuel tanker crashes on a Cairo road and bursts into flames.",
    ),
    (
        "COURTS",
        "Court backs dropping top charges",
        "Judges say the gravest bribery counts should go.",
    ),
    (
        "ASIA",
        "Pyongyang ousts Swiss diplomat",
        "Pyongyang orders Switzerland to shut its office.",
    ),
    (
        "CONFLICT",
        "Russia admits big war losses",
        "Its own data puts the war dead near half a million.",
    ),
    (
        "SPACE",
        "Pakistan flies to China station",
        "Zeeshan Ali is the first Pakistani on a Chinese space mission.",
    ),
]

MASTHEAD = "26 NOVEMBER 2026"
SUBHEAD = "THE WORLD TODAY IN ONE IMAGE"
FOOTER = "Sources: Reuters - AP - BBC"

MARGIN = 48
MASTHEAD_H = 148
BODY_TOP = 176
BLOCK_PITCH = 97
HEADLINE_SCALE = 4
SUMMARY_SCALE = 2
CHIP_SCALE = 2


def render():
    page = Page(PAGE_W, PAGE_H, PAPER)

    # Masthead band with a gold rule underneath.
    page.rect(0, 0, PAGE_W, MASTHEAD_H, NAVY)
    page.rect(0, MASTHEAD_H, PAGE_W, 5, GOLD_RULE)

    # Weekday dateline above the title (26 November 2026 is a Thursday).
    day_scale = 2
    dx = (PAGE_W - text_width("THURSDAY", day_scale)) // 2
    page.draw_text("THURSDAY", dx, 10, day_scale, GOLD, bold=True)

    title_scale = 8
    tx = (PAGE_W - text_width(MASTHEAD, title_scale)) // 2
    page.draw_text(MASTHEAD, tx, 34, title_scale, WHITE, bold=True)

    sub_scale = 4
    sx = (PAGE_W - text_width(SUBHEAD, sub_scale)) // 2
    page.draw_text(SUBHEAD, sx, 104, sub_scale, GOLD, bold=True)

    # Story rows.
    for i, (chip, headline, summary) in enumerate(STORIES):
        top = BODY_TOP + i * BLOCK_PITCH
        headline_y = top + 6

        # Category chip: coloured block, white label, small padding.
        chip_w = text_width(chip, CHIP_SCALE) + 18
        chip_h = GLYPH_H * CHIP_SCALE + 12
        page.rect(MARGIN, headline_y + 1, chip_w, chip_h, CHIP_COLOURS[chip])
        page.draw_text(
            chip, MARGIN + 9, headline_y + 7, CHIP_SCALE, WHITE, bold=True
        )

        # Headline to the right of the chip.
        hx = MARGIN + chip_w + 14
        page.draw_text(headline, hx, headline_y, HEADLINE_SCALE, INK, bold=True)

        # One summary line underneath.
        page.draw_text(
            summary, MARGIN, headline_y + 40, SUMMARY_SCALE, BODY
        )

        # Hairline divider under the row (skip after the last story).
        if i < len(STORIES) - 1:
            page.rect(MARGIN, top + 80, PAGE_W - 2 * MARGIN, 1, RULE)

    # Footer.
    foot_scale = 2
    fx = (PAGE_W - text_width(FOOTER, foot_scale)) // 2
    page.draw_text(FOOTER, fx, 972, foot_scale, GREY)

    return page


def main(argv):
    if len(argv) > 1:
        out = argv[1]
    elif os.environ.get("MAKEFUN_OUTPUT_DIR"):
        # The grader mounts the repo read-only and gives us a writable
        # output directory; write the image there when it is provided.
        out = os.path.join(os.environ["MAKEFUN_OUTPUT_DIR"], "entry.png")
    else:
        out = "entry.png"
    save_png(render(), out)
    print("wrote", out)


if __name__ == "__main__":
    main(sys.argv)
