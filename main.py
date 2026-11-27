#!/usr/bin/env python3
"""THE WORLD TODAY -- 27 November 2026.

Draws a one-page newspaper front page (1024x1024 PNG) summing up six
world-news stories from Friday 27 November 2026. Python standard
library only, no network, fully deterministic: two runs write
byte-identical output.

Run:  python3 main.py
Writes entry.png to /output/entry.png when /output exists, else to
MAKEFUN_OUTPUT_DIR, else beside this script.
"""

import os
import struct
import zlib
from binascii import crc32

# ------------------------------------------------------------------ font --
# A hand-made 5x7 bitmap font. Each glyph is seven rows of five cells;
# '#' is ink, '.' is blank. Only the characters this page uses are here.
FONT = {
    "A": (".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "B": ("####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."),
    "C": (".####", "#....", "#....", "#....", "#....", "#....", ".####"),
    "D": ("####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."),
    "E": ("#####", "#....", "#....", "####.", "#....", "#....", "#####"),
    "F": ("#####", "#....", "#....", "####.", "#....", "#....", "#...."),
    "G": (".####", "#....", "#....", "#.###", "#...#", "#...#", ".###."),
    "H": ("#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "I": ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "#####"),
    "J": ("..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."),
    "K": ("#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"),
    "L": ("#....", "#....", "#....", "#....", "#....", "#....", "#####"),
    "M": ("#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"),
    "N": ("#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"),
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
    "0": (".###.", "#..##", "#.#.#", "##..#", "#...#", "#...#", ".###."),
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
    ".": (".....", ".....", ".....", ".....", ".....", ".##..", ".##.."),
    ",": (".....", ".....", ".....", ".....", ".....", ".##..", ".#..."),
    ":": (".....", "..#..", ".....", ".....", ".....", "..#..", "....."),
    ";": (".....", "..#..", ".....", ".....", ".....", ".##..", ".#..."),
    "'": ("..#..", "..#..", ".#...", ".....", ".....", ".....", "....."),
    "-": (".....", ".....", ".....", "#####", ".....", ".....", "....."),
    "(": ("...##", "..#..", ".#...", ".#...", ".#...", "..#..", "...##"),
    ")": ("##...", "..#..", "...#.", "...#.", "...#.", "..#..", "##..."),
    "/": ("....#", "....#", "...#.", "...#.", "..#..", ".#...", "#...."),
    "&": (".###.", "#...#", "#.#..", ".#...", "#.#.#", "#..#.", ".##.#"),
    "$": ("..#..", ".####", "#.#..", ".###.", "..#.#", "####.", "..#.."),
    "%": ("##..#", "##.#.", "...#.", "..#..", ".#...", "#.##.", "#..##"),
    "!": ("..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."),
    "?": (".###.", "#...#", "....#", "...#.", "..#..", ".....", "..#.."),
    '"': (".#.#.", ".#.#.", ".....", ".....", ".....", ".....", "....."),
    "+": (".....", "..#..", "..#..", "#####", "..#..", "..#..", "....."),
    "=": (".....", ".....", "#####", ".....", "#####", ".....", "....."),
}

# --------------------------------------------------------------- canvas --
W, H = 1024, 1024
PAPER = (250, 248, 240)
INK = (22, 22, 22)
RED = (176, 32, 32)
GREY = (112, 110, 102)


class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.px = bytearray(bytes(bg) * (w * h))

    def set(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i:i + 3] = bytes(color)

    def rect(self, x, y, w, h, color):
        for yy in range(y, y + h):
            base = (yy * self.w + x) * 3
            for xx in range(w):
                j = base + xx * 3
                self.px[j:j + 3] = bytes(color)

    def frame(self, x, y, w, h, color, t=2):
        self.rect(x, y, w, t, color)
        self.rect(x, y + h - t, w, t, color)
        self.rect(x, y, t, h, color)
        self.rect(x + w - t, y, t, h, color)

    def hline(self, x, y, length, color, t=1):
        self.rect(x, y, length, t, color)

    def vline(self, x, y, length, color, t=1):
        self.rect(x, y, t, length, color)

    def line(self, x0, y0, x1, y1, color, t=1):
        dx, dy = abs(x1 - x0), abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx - dy
        while True:
            self.rect(x0 - t // 2, y0 - t // 2, t, t, color)
            if x0 == x1 and y0 == y1:
                return
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x0 += sx
            if e2 < dx:
                err += dx
                y0 += sy

    def disc(self, cx, cy, r, color):
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                if (xx - cx) ** 2 + (yy - cy) ** 2 <= r * r:
                    self.set(xx, yy, color)

    def ring(self, cx, cy, r, color, t=2):
        for yy in range(cy - r - 1, cy + r + 2):
            for xx in range(cx - r - 1, cx + r + 2):
                d = ((xx - cx) ** 2 + (yy - cy) ** 2) ** 0.5
                if r - t < d <= r:
                    self.set(xx, yy, color)

    def text(self, x, y, s, scale, color):
        cx = x
        for ch in s:
            glyph = FONT.get(ch, FONT[" "])
            for row in range(7):
                bits = glyph[row]
                for col in range(5):
                    if bits[col] == "#":
                        self.rect(cx + col * scale, y + row * scale,
                                  scale, scale, color)
            cx += 6 * scale
        return cx

    def text_width(self, s, scale):
        return len(s) * 6 * scale - scale

    def wrap(self, text, scale, max_width):
        """Greedy word wrap; returns a list of lines that fit max_width."""
        lines, cur = [], ""
        for word in text.split(" "):
            trial = word if not cur else cur + " " + word
            if self.text_width(trial, scale) <= max_width:
                cur = trial
            else:
                if cur:
                    lines.append(cur)
                cur = word
        if cur:
            lines.append(cur)
        return lines


# ------------------------------------------------------------------- png --
def png_bytes(cv):
    raw = b"".join(b"\x00" + bytes(cv.px[y * W * 3:(y + 1) * W * 3])
                   for y in range(H))

    def chunk(kind, data):
        out = struct.pack(">I", len(data)) + kind + data
        return out + struct.pack(">I", crc32(kind + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


# --------------------------------------------------------------- stories --
# Six stories from Friday 27 November 2026, each: kicker, headline, body.
STORIES = [
    ("POLITICS - OCEANIA", "NZ ELECTION DEADLOCK",
     "The final count leaves New Zealand's ruling coalition one seat "
     "short of a majority, so a new centrist party now decides who "
     "governs. (AP)"),
    ("DIPLOMACY - EUROPE", "TRUMP URGES PUTIN TO PULL BACK",
     "Trump says he asked Putin to end military aggression in Europe "
     "and believes a deal to end the war in Ukraine is possible. "
     "(AP)"),
    ("CONFLICT - THE GULF", "DRONE STRIKE KILLS TWO IN KUWAIT",
     "Two Italian technicians die in a drone strike in Kuwait as Iran "
     "steps up attacks on Gulf neighbours; Tehran denies blame. "
     "(NDTV)"),
    ("CRIME - INDIA", "CYBER SLAVERY RACKET BUSTED",
     "Delhi police rescue 164 foreigners, including 92 Indonesians, "
     "from a cyber-slavery racket run from premises in the capital. "
     "(NDTV)"),
    ("MARKETS - ENERGY", "BRENT NEAR $97 ON GULF FEARS",
     "Brent crude climbs near $97 a barrel after the Middle East "
     "attacks, though it is still down about 20% on the month. "
     "(NDTV)"),
    ("ECONOMY - LATIN AMERICA", "ARGENTINA BANS MONEY PRINTING",
     "Argentina bars its central bank from printing money to fund the "
     "government, a landmark curb on deficit financing. (Reuters)"),
]

# ------------------------------------------------------------------ icons --
# Small pictograms drawn with the same primitives, one per story.
# Each takes the top-left corner of a 92x92 box.


def icon_ballot(cv, x, y):
    cv.rect(x + 22, y + 8, 48, 8, INK)          # ballot paper
    cv.line(x + 30, y + 16, x + 38, y + 30, INK, 3)
    cv.line(x + 38, y + 30, x + 58, y + 6, INK, 3)  # tick above the box
    cv.frame(x + 14, y + 34, 64, 46, INK, 3)    # ballot box
    cv.hline(x + 30, y + 34, 32, PAPER, 3)      # slot


def icon_flags(cv, x, y):
    cv.vline(x + 20, y + 10, 70, INK, 3)
    cv.vline(x + 66, y + 10, 70, INK, 3)
    cv.rect(x + 23, y + 12, 34, 22, RED)        # flag one
    cv.rect(x + 34, y + 44, 32, 22, INK)        # flag two
    cv.hline(x + 12, y + 80, 68, INK, 3)        # ground


def icon_drone(cv, x, y):
    cv.rect(x + 38, y + 38, 16, 12, INK)        # body
    cv.line(x + 40, y + 40, x + 18, y + 18, INK, 3)
    cv.line(x + 52, y + 40, x + 74, y + 18, INK, 3)
    cv.line(x + 40, y + 48, x + 18, y + 66, INK, 3)
    cv.line(x + 52, y + 48, x + 74, y + 66, INK, 3)
    for cx, cy in ((16, 16), (76, 16), (16, 68), (76, 68)):
        cv.ring(x + cx, y + cy, 8, INK, 2)      # rotors
    cv.line(x + 46, y + 56, x + 46, y + 70, RED, 3)
    cv.disc(x + 46, y + 74, 4, RED)             # falling spark


def icon_lock(cv, x, y):
    cv.ring(x + 46, y + 30, 18, INK, 3)         # shackle
    cv.rect(x + 46, y + 12, 4, 10, PAPER)
    cv.frame(x + 24, y + 42, 44, 38, INK, 3)    # padlock body
    cv.disc(x + 46, y + 58, 5, INK)
    cv.vline(x + 46, y + 58, 12, INK, 3)


def icon_barrel(cv, x, y):
    cv.frame(x + 24, y + 14, 44, 62, INK, 3)    # barrel
    cv.hline(x + 24, y + 30, 44, INK, 3)
    cv.hline(x + 24, y + 60, 44, INK, 3)
    cv.line(x + 76, y + 76, x + 76, y + 22, RED, 4)   # rising arrow
    cv.line(x + 76, y + 22, x + 64, y + 34, RED, 4)
    cv.line(x + 76, y + 22, x + 88, y + 34, RED, 4)


def icon_note(cv, x, y):
    cv.frame(x + 12, y + 26, 68, 40, INK, 3)    # banknote
    cv.ring(x + 46, y + 46, 12, INK, 2)
    cv.text(x + 41, y + 39, "$", 2, INK)
    cv.line(x + 10, y + 18, x + 82, y + 74, RED, 5)   # ban slash


ICONS = (icon_ballot, icon_flags, icon_drone, icon_lock, icon_barrel,
         icon_note)

# ------------------------------------------------------------------ page --


def draw_page():
    cv = Canvas(W, H, PAPER)
    mx = 32  # side margin

    # Masthead.
    title = "THE WORLD TODAY"
    cv.text(mx + (W - 2 * mx - cv.text_width(title, 7)) // 2, 30,
            title, 7, INK)
    cv.hline(mx, 96, W - 2 * mx, RED, 4)
    date = "FRIDAY 27 NOVEMBER 2026"
    cv.text(mx + (W - 2 * mx - cv.text_width(date, 2)) // 2, 110,
            date, 2, RED)
    cv.hline(mx, 134, W - 2 * mx, INK, 2)
    strap = "SIX STORIES FROM AROUND THE WORLD - ONE DAY, ONE PAGE"
    cv.text(mx + (W - 2 * mx - cv.text_width(strap, 2)) // 2, 144,
            strap, 2, GREY)

    # Six panels: two columns, three rows.
    col_w = (W - 2 * mx - 24) // 2
    row_h, gap = 264, 16
    top = 172
    for i, (kicker, headline, body) in enumerate(STORIES):
        px = mx + (i % 2) * (col_w + 24)
        py = top + (i // 2) * (row_h + gap)
        cv.frame(px, py, col_w, row_h, INK, 2)
        inner = px + 14
        cv.text(inner, py + 12, "%d. %s" % (i + 1, kicker), 2, RED)
        ICONS[i](cv, px + col_w - 106, py + 34)
        head_w = col_w - 28 - 100
        lines = cv.wrap(headline, 3, head_w)
        hy = py + 38
        for ln in lines[:2]:
            cv.text(inner, hy, ln, 3, INK)
            hy += 26
        by = py + 38 + 2 * 26 + 10
        for ln in cv.wrap(body.upper(), 2, col_w - 28 - 100)[:6]:
            cv.text(inner, by, ln, 2, INK)
            by += 18

    # Footer.
    cv.hline(mx, 994, W - 2 * mx, INK, 2)
    foot = "DRAWN ENTIRELY IN CODE - NO PHOTOGRAPHS - 27 NOVEMBER 2026"
    cv.text(mx + (W - 2 * mx - cv.text_width(foot, 2)) // 2, 1004,
            foot, 2, GREY)
    return cv


def main():
    out_dir = "/output" if os.path.isdir("/output") else os.environ.get(
        "MAKEFUN_OUTPUT_DIR", os.path.dirname(os.path.abspath(__file__)))
    os.makedirs(out_dir, exist_ok=True)
    data = png_bytes(draw_page())
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as f:
        f.write(data)
    print("wrote %s (%d bytes)" % (path, len(data)))


if __name__ == "__main__":
    main()
