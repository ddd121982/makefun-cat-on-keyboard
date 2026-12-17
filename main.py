"""Deny Everything: The Cat on the Keyboard.

One-frame picture: a cat caught sitting on the keyboard,
one paw still planted on the keys, the other raised in
innocent denial, wide eyes straight at the viewer, while
the monitor behind glows with the gibberish it just typed
(drawn as squiggle bars, no readable words). Lessons check
for image entries: the gag must read at thumbnail size, so
the face is huge, the paw is in the foreground, and the
composition has exactly three elements -- screen, cat, keys.

Pure standard library: shapes rasterised at 2048x2048,
box-averaged to 1024x1024, PNG encoded with zlib/struct.
"""

import math
import os
import random
import struct
import zlib

SS = 2
SIZE = 1024
W = SIZE * SS


class Canvas:
    def __init__(self, bg):
        self.px = bytearray(bytes(bg) * (W * W))

    def _span(self, y, x0, x1, color, alpha=255):
        if y < 0 or y >= W:
            return
        x0, x1 = max(0, x0), min(W, x1)
        if x1 <= x0:
            return
        i = (y * W + x0) * 3
        n = x1 - x0
        if alpha >= 255:
            self.px[i:i + n * 3] = bytes(color) * n
        else:
            r, g, b = color
            inv = 255 - alpha
            d = self.px
            for _ in range(n):
                d[i] = (r * alpha + d[i] * inv) // 255
                d[i + 1] = (g * alpha + d[i + 1] * inv) // 255
                d[i + 2] = (b * alpha + d[i + 2] * inv) // 255
                i += 3

    def rect(self, x, y, w, h, color, alpha=255):
        for yy in range(round(y * SS), round((y + h) * SS)):
            self._span(yy, round(x * SS), round((x + w) * SS),
                       color, alpha)

    def gradient(self, x, y, w, h, top, bottom):
        rows = max(1, round(h * SS))
        for row in range(rows):
            t = row / max(1, rows - 1)
            color = tuple(round(top[i] + (bottom[i] - top[i]) * t)
                          for i in range(3))
            self._span(round(y * SS) + row, round(x * SS),
                       round((x + w) * SS), color)

    def ellipse(self, cx, cy, rx, ry, color, alpha=255):
        cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
        for yy in range(math.ceil(cy - ry), math.floor(cy + ry) + 1):
            t = (yy - cy) / ry
            if abs(t) >= 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            self._span(yy, round(cx - dx), round(cx + dx),
                       color, alpha)

    def circle(self, cx, cy, r, color, alpha=255):
        self.ellipse(cx, cy, r, r, color, alpha)

    def polygon(self, points, color, alpha=255):
        pts = [(x * SS, y * SS) for x, y in points]
        ys = [p[1] for p in pts]
        for yy in range(math.ceil(min(ys)), math.floor(max(ys)) + 1):
            nodes = []
            for (x1, y1), (x2, y2) in zip(pts, pts[1:] + pts[:1]):
                if (y1 <= yy < y2) or (y2 <= yy < y1):
                    nodes.append(x1 + (yy - y1) * (x2 - x1) / (y2 - y1))
            nodes.sort()
            for a, b in zip(nodes[::2], nodes[1::2]):
                self._span(yy, round(a), round(b), color, alpha)

    def line(self, x1, y1, x2, y2, width, color, alpha=255):
        steps = max(2, int(math.hypot(x2 - x1, y2 - y1) * SS))
        for i in range(steps + 1):
            t = i / steps
            self.circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t,
                        width / 2, color, alpha)

    def arc(self, cx, cy, r, a0, a1, width, color, alpha=255):
        steps = max(8, int(abs(a1 - a0) * r))
        for i in range(steps + 1):
            a = a0 + (a1 - a0) * i / steps
            self.circle(cx + r * math.cos(a), cy + r * math.sin(a),
                        width / 2, color, alpha)

    def to_png(self):
        raw = bytearray()
        for y in range(SIZE):
            raw.append(0)
            for x in range(SIZE):
                r = g = b = 0
                for dy in range(SS):
                    base = ((y * SS + dy) * W + x * SS) * 3
                    for dx in range(SS):
                        i = base + dx * 3
                        r += self.px[i]
                        g += self.px[i + 1]
                        b += self.px[i + 2]
                n = SS * SS
                raw += bytes((r // n, g // n, b // n))

        def chunk(tag, data):
            body = tag + data
            return (struct.pack(">I", len(data)) + body
                    + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF))

        ihdr = struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0)
        return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
                + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
                + chunk(b"IEND", b""))


# Palette: night desk, screen glow, grey tabby.
ROOM_TOP = (38, 44, 72)
ROOM_BOT = (24, 28, 50)
DESK = (74, 58, 66)
BEZEL = (30, 32, 40)
SCREEN = (196, 232, 255)
SCREEN_LINE = (70, 120, 180)
KEYBOARD = (52, 56, 70)
KEY = (228, 232, 240)
KEY_DARK = (196, 202, 216)
CAT = (150, 158, 172)
CAT_DARK = (104, 112, 130)
CAT_CREAM = (240, 240, 244)
PINK = (240, 150, 160)
INK = (40, 40, 48)
WHITE = (255, 255, 255)
GREEN = (90, 200, 130)


def draw_monitor(c):
    # Monitor behind the cat, screen full of typed gibberish.
    c.rect(112, 56, 800, 520, BEZEL)
    c.gradient(140, 84, 744, 464, (222, 244, 255), SCREEN)
    rng = random.Random(42)  # fixed seed: same gibberish every run
    y = 128
    while y < 510:
        x = 178 + rng.choice((0, 0, 36, 72))
        while x < 820:
            wlen = rng.randint(26, 92)
            color = SCREEN_LINE if rng.random() < 0.8 else GREEN
            c.rect(x, y, min(wlen, 848 - x), 15, color, 210)
            x += wlen + rng.randint(14, 30)
        y += 42
    # Blinking cursor block at the end of the damage.
    c.rect(806, 492, 16, 30, INK)
    # Stand.
    c.polygon([(462, 576), (562, 576), (596, 664), (428, 664)], BEZEL)
    c.ellipse(512, 672, 170, 22, BEZEL)


def draw_keyboard(c):
    # Keyboard slab across the bottom, slight perspective.
    c.polygon([(36, 1024), (96, 800), (928, 800), (988, 1024)],
              KEYBOARD)
    rows = [(828, 44, 62), (892, 52, 70), (962, 58, 78)]
    for top, kh, kw in rows:
        x = 512 - 6 * kw
        for _ in range(12):
            c.rect(x + 4, top, kw - 8, kh, KEY)
            c.rect(x + 4, top + kh - 10, kw - 8, 10, KEY_DARK)
            x += kw
    # A few keys pressed down / highlighted where paws landed.
    for x, top, kw, kh in ((300, 892, 70, 52), (654, 892, 70, 52),
                           (370, 962, 78, 58), (682, 962, 78, 58),
                           (760, 962, 78, 58)):
        c.rect(x + 4, top + 6, kw - 8, kh - 6, (255, 214, 120))


def draw_cat(c):
    # Body sitting on the keyboard, mostly hidden by the head.
    c.ellipse(512, 830, 300, 210, CAT)
    c.ellipse(512, 880, 205, 150, CAT_CREAM)
    # Tail curling up the right side, tip twitching.
    c.arc(800, 760, 130, math.radians(-95), math.radians(70),
          52, CAT)
    c.arc(800, 760, 130, math.radians(-95), math.radians(-55),
          52, CAT_DARK)
    # Ears, one folded back guiltily.
    c.polygon([(300, 430), (330, 215), (470, 355)], CAT)
    c.polygon([(724, 430), (700, 250), (560, 355)], CAT)
    c.polygon([(338, 392), (356, 272), (436, 352)], PINK)
    c.polygon([(688, 396), (672, 300), (592, 356)], PINK)
    # Huge head, the whole gag.
    c.ellipse(512, 520, 265, 235, CAT)
    c.ellipse(512, 625, 175, 125, CAT_CREAM)       # muzzle area
    # Forehead tabby stripes.
    for x, h in ((448, 62), (512, 76), (576, 62)):
        c.ellipse(x, 345, 13, h // 2, CAT_DARK)
    for x in (300, 724):
        c.ellipse(x, 520, 34, 13, CAT_DARK)
    # Wide innocent eyes, pupils small, looking at the viewer.
    for ex in (408, 616):
        c.ellipse(ex, 500, 62, 72, WHITE)
        c.ellipse(ex, 508, 30, 40, (70, 160, 110))
        c.ellipse(ex, 508, 13, 30, INK)
        c.circle(ex - 14, 478, 13, WHITE)
        c.circle(ex + 16, 532, 7, WHITE)
        # Raised worried brows.
        c.arc(ex, 452, 58, math.radians(205), math.radians(335),
              11, CAT_DARK)
    # Tiny nose and small denying mouth.
    c.polygon([(488, 612), (536, 612), (512, 638)], PINK)
    c.arc(488, 640, 25, math.radians(10), math.radians(150), 8, INK)
    c.arc(538, 640, 25, math.radians(30), math.radians(170), 8, INK)
    # Whiskers.
    for dy in (-18, 2, 22):
        c.line(392, 622 + dy, 238, 606 + dy * 2, 6, WHITE)
        c.line(632, 622 + dy, 786, 606 + dy * 2, 6, WHITE)
    c.ellipse(362, 612, 42, 22, PINK, 120)
    c.ellipse(662, 612, 42, 22, PINK, 120)
    # Left paw raised in denial, pads showing.
    c.line(330, 800, 238, 640, 92, CAT)
    c.ellipse(232, 612, 66, 76, CAT)
    c.ellipse(232, 636, 34, 30, PINK)
    for dx, dy in ((-44, -52), (-15, -66), (15, -66), (44, -52)):
        c.ellipse(232 + dx, 612 + dy, 15, 19, PINK)
    # Right paw planted squarely on the keys, foreground.
    c.line(690, 820, 726, 940, 104, CAT)
    c.ellipse(736, 962, 108, 62, CAT)
    for dx in (-64, -22, 22, 64):
        c.line(736 + dx, 928, 736 + dx, 962, 8, CAT_DARK)
    c.ellipse(736, 990, 52, 26, CAT_CREAM)
    # Sweat drop of guilt.
    c.polygon([(812, 330), (788, 392), (836, 392)], (130, 205, 245))
    c.circle(812, 392, 24, (130, 205, 245))


def scene():
    c = Canvas(ROOM_TOP)
    c.gradient(0, 0, SIZE, SIZE, ROOM_TOP, ROOM_BOT)
    c.rect(0, 700, SIZE, SIZE - 700, DESK)
    draw_monitor(c)
    # Screen glow spilling onto the desk.
    c.ellipse(512, 730, 460, 90, SCREEN, 46)
    draw_keyboard(c)
    draw_cat(c)
    return c


def main():
    png = scene().to_png()
    assert len(png) <= 1024 * 1024, len(png)
    folder = "/output" if os.access("/", os.W_OK) else "./output"
    os.makedirs(folder, exist_ok=True)
    dest = os.path.join(folder, "entry.png")
    with open(dest, "wb") as fh:
        fh.write(png)
    print(f"wrote {dest}: {len(png)} bytes, 1024x1024")


if __name__ == "__main__":
    main()
