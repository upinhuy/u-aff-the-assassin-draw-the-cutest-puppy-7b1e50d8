#!/usr/bin/env python3
"""Draw the Cutest Puppy — draws ONE cute puppy image with pure code.

Pure Python standard library only (struct, zlib, math, random). No network,
no files read, no external assets. Writes exactly one file: /output/entry.png
(960x960, well under the 1 MiB / 1024x1024 gate).

The puppy: Milo, a cream pocket puppy with caramel floppy ears, huge glossy
eyes, a tiny pink tongue, a red bow, and a little red heart held between his
front paws, sitting in soft grass under a warm peach sky with floating hearts.
"""

import math
import os
import random
import struct
import zlib

W = 960
H = 960
OUT = "/output/entry.png"

# ---------------------------------------------------------------------------
# Tiny software rasterizer: an RGBA canvas with alpha-blended shapes.
# ---------------------------------------------------------------------------

class Canvas:
    def __init__(self, w, h):
        self.w = w
        self.h = h
        self.px = bytearray(w * h * 4)

    def blend(self, x, y, r, g, b, a):
        if x < 0 or y < 0 or x >= self.w or y >= self.h or a <= 0:
            return
        i = (y * self.w + x) * 4
        if a >= 255:
            self.px[i] = r
            self.px[i + 1] = g
            self.px[i + 2] = b
            self.px[i + 3] = 255
            return
        inv = 255 - a
        self.px[i] = (r * a + self.px[i] * inv) // 255
        self.px[i + 1] = (g * a + self.px[i + 1] * inv) // 255
        self.px[i + 2] = (b * a + self.px[i + 2] * inv) // 255
        self.px[i + 3] = max(self.px[i + 3], a)

    def hline(self, x0, x1, y, color):
        if len(color) == 3:
            color = color + (255,)
        elif len(color) > 4:
            color = color[:4]
        r, g, b, a = color
        if y < 0 or y >= self.h:
            return
        x0 = max(0, x0)
        x1 = min(self.w - 1, x1)
        if x1 < x0:
            return
        if a >= 255:
            i = (y * self.w + x0) * 4
            n = x1 - x0 + 1
            self.px[i:i + 4 * n] = bytes((r, g, b, 255)) * n
        else:
            for x in range(x0, x1 + 1):
                self.blend(x, y, r, g, b, a)

    def fill_ellipse(self, cx, cy, rx, ry, color):
        """Filled ellipse, centre (cx, cy), radii rx/ry (floats ok)."""
        if rx <= 0 or ry <= 0:
            return
        y0 = max(0, int(math.floor(cy - ry)))
        y1 = min(self.h - 1, int(math.ceil(cy + ry)))
        for y in range(y0, y1 + 1):
            dy = (y + 0.5 - cy) / ry
            if abs(dy) >= 1.0:
                continue
            dx = rx * math.sqrt(1.0 - dy * dy)
            self.hline(int(math.ceil(cx - dx)), int(math.floor(cx + dx)), y, color)

    def fill_circle(self, cx, cy, r, color):
        self.fill_ellipse(cx, cy, r, r, color)

    def fill_polygon(self, pts, color):
        """Scanline fill of a simple polygon (list of (x, y))."""
        if len(pts) < 3:
            return
        ys = [p[1] for p in pts]
        y0 = max(0, int(math.floor(min(ys))))
        y1 = min(self.h - 1, int(math.ceil(max(ys))))
        n = len(pts)
        for y in range(y0, y1 + 1):
            yc = y + 0.5
            xs = []
            for i in range(n):
                x1, y1p = pts[i]
                x2, y2p = pts[(i + 1) % n]
                if (y1p <= yc < y2p) or (y2p <= yc < y1p):
                    t = (yc - y1p) / (y2p - y1p)
                    xs.append(x1 + t * (x2 - x1))
            xs.sort()
            for k in range(0, len(xs) - 1, 2):
                self.hline(int(math.ceil(xs[k])), int(math.floor(xs[k + 1])), y, color)

    def stroke_line(self, x0, y0, x1, y1, color, width=3):
        """Thick anti-aliased-ish line (drawn as a stack of circles)."""
        dx = x1 - x0
        dy = y1 - y0
        steps = int(max(abs(dx), abs(dy))) + 1
        r = width / 2.0
        for s in range(steps + 1):
            t = s / steps
            self.fill_circle(x0 + dx * t, y0 + dy * t, r, color)

    def stroke_polyline(self, pts, color, width=3):
        for i in range(len(pts) - 1):
            self.stroke_line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1],
                             color, width)

    def stroke_ellipse(self, cx, cy, rx, ry, color, width=3):
        pts = []
        steps = 90
        for i in range(steps + 1):
            a = 2 * math.pi * i / steps
            pts.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
        self.stroke_polyline(pts, color, width)


def cubic(p0, p1, p2, p3, steps=24):
    """Sample a cubic Bezier curve into a polyline."""
    pts = []
    for i in range(steps + 1):
        t = i / steps
        u = 1 - t
        x = (u ** 3 * p0[0] + 3 * u * u * t * p1[0]
             + 3 * u * t * t * p2[0] + t ** 3 * p3[0])
        y = (u ** 3 * p0[1] + 3 * u * u * t * p1[1]
             + 3 * u * t * t * p2[1] + t ** 3 * p3[1])
        pts.append((x, y))
    return pts


def lerp_color(c0, c1, t):
    return tuple(int(c0[i] + (c1[i] - c0[i]) * t) for i in range(3))


# ---------------------------------------------------------------------------
# PNG encoder (pure stdlib): 8-bit RGBA, no filter, zlib level 9.
# ---------------------------------------------------------------------------

def write_png(canvas, path):
    raw = bytearray()
    w, h = canvas.w, canvas.h
    px = canvas.px
    for y in range(h):
        raw.append(0)  # filter: None
        raw.extend(px[y * w * 4:(y + 1) * w * 4])

    def chunk(typ, data):
        out = struct.pack(">I", len(data)) + typ + data
        out += struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF)
        return out

    ihdr = struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", ihdr)
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)
    return len(png)

# ---------------------------------------------------------------------------
# Colours
# ---------------------------------------------------------------------------
CREAM = (255, 243, 223, 255)
CREAM_SHADE = (247, 223, 184, 255)
CREAM_LIGHT = (255, 250, 238, 255)
CARAMEL = (201, 138, 75, 255)
CARAMEL_DARK = (169, 111, 53, 255)
OUTLINE = (107, 66, 38, 255)      # soft warm brown, never black
DARK = (61, 35, 20, 255)          # nose / eye dark
EYE = (58, 36, 23, 255)
TONGUE = (247, 143, 167, 255)
TONGUE_DARK = (232, 110, 138, 255)
BLUSH = (255, 179, 193, 110)
BOW = (228, 87, 78, 255)
BOW_DARK = (196, 58, 52, 255)
HEART = (233, 79, 79, 255)
GRASS = (168, 214, 143, 255)
GRASS_DARK = (140, 196, 122, 255)


def heart_shape(cx, cy, s):
    """A heart polygon centred at (cx, cy), size s."""
    top = [
        (cx, cy + 0.95 * s),
        (cx - 1.05 * s, cy - 0.10 * s),
        (cx - 0.95 * s, cy - 0.85 * s),
        (cx - 0.45 * s, cy - 1.05 * s),
        (cx, cy - 0.55 * s),
        (cx + 0.45 * s, cy - 1.05 * s),
        (cx + 0.95 * s, cy - 0.85 * s),
        (cx + 1.05 * s, cy - 0.10 * s),
    ]
    return top


def draw_background(c):
    # Warm vertical gradient: cream dawn at top, peach glow at the bottom.
    top = (255, 246, 230)
    bottom = (255, 211, 172)
    for y in range(H):
        t = y / (H - 1)
        col = lerp_color(top, bottom, t)
        c.hline(0, W - 1, y, (col[0], col[1], col[2], 255))
    # Soft radial glow behind the puppy.
    for i in range(26, 0, -1):
        a = int(10 * (1 - i / 26) + 4)
        c.fill_ellipse(480, 430, 300 + i * 9, 280 + i * 8,
                       (255, 251, 242, a))
    # Dreamy bokeh circles.
    rng = random.Random(7)
    bokeh = [
        (120, 150, 46, (255, 255, 255, 60)),
        (845, 130, 58, (255, 220, 200, 70)),
        (890, 420, 34, (255, 255, 255, 55)),
        (80, 480, 30, (255, 205, 190, 60)),
        (790, 760, 40, (255, 255, 255, 45)),
        (150, 700, 26, (255, 230, 210, 55)),
    ]
    for (x, y, r, col) in bokeh:
        c.fill_circle(x, y, r, col)
    # A few tiny floating hearts, barely there, like a daydream.
    for (x, y, s, a) in [(140, 240, 16, 90), (830, 250, 13, 80),
                         (905, 600, 11, 70), (70, 620, 12, 75),
                         (760, 90, 12, 70)]:
        c.fill_polygon(heart_shape(x, y, s), (255, 150, 170, a))
    # Gentle paper speckle so the sky is not perfectly flat.
    for _ in range(1400):
        x = rng.randrange(W)
        y = rng.randrange(H)
        c.blend(x, y, 255, 255, 255, rng.randrange(8, 26))


def draw_grass(c):
    # Soft grassy mound the puppy sits on.
    c.fill_ellipse(480, 1010, 620, 220, GRASS)
    c.fill_ellipse(480, 985, 520, 175, GRASS_DARK)
    c.fill_ellipse(480, 1005, 430, 150, (178, 222, 152, 255))
    rng = random.Random(21)
    # Grass blades.
    for _ in range(46):
        x = rng.randrange(30, W - 30)
        y = rng.randrange(880, 955)
        hgt = rng.randrange(18, 42)
        lean = rng.randrange(-12, 13)
        c.fill_polygon([(x - 4, y), (x + lean, y - hgt), (x + 4, y)],
                       (120, 180, 105, 255))
    # Tiny wildflowers.
    for (x, y, col) in [(120, 905, (255, 255, 255, 255)),
                        (200, 925, (255, 183, 197, 255)),
                        (840, 910, (255, 255, 255, 255)),
                        (770, 930, (255, 220, 120, 255)),
                        (60, 885, (255, 220, 120, 255)),
                        (905, 885, (255, 183, 197, 255))]:
        for k in range(5):
            a = 2 * math.pi * k / 5 - math.pi / 2
            c.fill_circle(x + 6 * math.cos(a), y + 6 * math.sin(a), 4.5, col)
        c.fill_circle(x, y, 4, (255, 190, 80, 255))


def draw_puppy(c):
    # ---- tail: wagging, peeking out on the right -------------------------
    tail = cubic((640, 800), (730, 780), (770, 720), (745, 640), 20)
    fat = []
    for (x, y) in tail:
        fat.append((x - 16, y))
    for (x, y) in reversed(tail):
        fat.append((x + 16, y))
    c.fill_polygon(fat, CARAMEL)
    c.fill_circle(745, 640, 20, CREAM)  # cream tail tip

    # ---- body: sitting, round and small under the big head --------------
    c.fill_ellipse(480, 790, 200, 140, OUTLINE + (255,))
    c.fill_ellipse(480, 790, 192, 132, CREAM)
    c.fill_ellipse(480, 830, 120, 95, CREAM_LIGHT)  # fluffy chest
    c.fill_ellipse(480, 870, 150, 60, CREAM_SHADE + (255,))  # belly shade

    # ---- back paws peeking out at the sides ------------------------------
    c.fill_ellipse(300, 895, 52, 26, CREAM)
    c.fill_ellipse(660, 895, 52, 26, CREAM)
    for (px, py) in [(292, 890), (308, 890)]:
        c.stroke_line(px, py - 6, px, py + 10, OUTLINE + (255,), 3)
    for (px, py) in [(652, 890), (668, 890)]:
        c.stroke_line(px, py - 6, px, py + 10, OUTLINE + (255,), 3)

    # ---- head: one big round cuddle-face ---------------------------------
    c.fill_ellipse(480, 430, 258, 232, OUTLINE + (255,))
    c.fill_ellipse(480, 430, 250, 224, CREAM)
    # Caramel patch over the right side of the head (his signature spot),
    # kept fully inside the head so it reads as a spot, not a hat.
    c.fill_ellipse(600, 310, 75, 55, CARAMEL)
    c.fill_ellipse(645, 345, 38, 28, CARAMEL)

    # ---- ears: big floppy caramel ears hanging beside the face -----------
    # Smooth Bezier outlines so the ears read soft, not polygonal.
    # Left ear.
    ear_l = (cubic((350, 240), (260, 250), (200, 330), (205, 470), 20)
             + cubic((205, 470), (210, 540), (230, 590), (255, 605), 12)[1:]
             + cubic((255, 605), (300, 560), (315, 470), (325, 360), 16)[1:]
             + cubic((325, 360), (332, 300), (340, 260), (350, 240), 10)[1:])
    c.fill_polygon(ear_l, OUTLINE + (255,))
    ear_l_in = (cubic((348, 248), (268, 258), (214, 332), (218, 466), 20)
                + cubic((218, 466), (222, 536), (238, 582), (254, 592), 12)[1:]
                + cubic((254, 592), (292, 552), (306, 470), (316, 362), 16)[1:]
                + cubic((316, 362), (324, 302), (334, 266), (348, 248), 10)[1:])
    c.fill_polygon(ear_l_in, CARAMEL)
    c.fill_ellipse(262, 430, 15, 52, CARAMEL_DARK + (55,))  # inner ear shade
    # Right ear (mirror).
    ear_r = (cubic((610, 240), (700, 250), (760, 330), (755, 470), 20)
             + cubic((755, 470), (750, 540), (730, 590), (705, 605), 12)[1:]
             + cubic((705, 605), (660, 560), (645, 470), (635, 360), 16)[1:]
             + cubic((635, 360), (628, 300), (620, 260), (610, 240), 10)[1:])
    c.fill_polygon(ear_r, OUTLINE + (255,))
    ear_r_in = (cubic((612, 248), (692, 258), (746, 332), (742, 466), 20)
                + cubic((742, 466), (738, 536), (722, 582), (706, 592), 12)[1:]
                + cubic((706, 592), (668, 552), (654, 470), (644, 362), 16)[1:]
                + cubic((644, 362), (636, 302), (626, 266), (612, 248), 10)[1:])
    c.fill_polygon(ear_r_in, CARAMEL)
    c.fill_ellipse(698, 430, 15, 52, CARAMEL_DARK + (55,))

    # ---- blush cheeks -----------------------------------------------------
    c.fill_ellipse(322, 520, 42, 26, BLUSH)
    c.fill_ellipse(638, 520, 42, 26, BLUSH)

    # ---- eyes: huge, glossy, looking straight at you ---------------------
    for (ex, ey) in [(388, 405), (572, 405)]:
        c.fill_ellipse(ex, ey, 56, 66, OUTLINE + (255,))
        c.fill_ellipse(ex, ey, 50, 60, EYE)
        # Big sparkle: the "aww" highlight.
        c.fill_circle(ex - 16, ey - 20, 17, (255, 255, 255, 255))
        c.fill_circle(ex + 16, ey + 16, 8, (255, 255, 255, 235))
        c.fill_circle(ex + 20, ey - 26, 5, (255, 255, 255, 220))
    # Happy eyelashes on the outer corners.
    for pts in [[(338, 360), (322, 344), (312, 326)],
                [(622, 360), (638, 344), (648, 326)]]:
        c.stroke_polyline(pts, OUTLINE + (255,), 4)
    c.stroke_polyline([(340, 348), (326, 336)], OUTLINE + (255,), 4)
    c.stroke_polyline([(620, 348), (634, 336)], OUTLINE + (255,), 4)

    # ---- muzzle, nose, mouth, tongue -------------------------------------
    c.fill_ellipse(432, 545, 62, 44, (253, 235, 210, 255))
    c.fill_ellipse(528, 545, 62, 44, (253, 235, 210, 255))
    # Nose: soft rounded shape with a shine.
    nose = [(480, 496), (452, 518), (450, 534), (470, 550), (490, 550),
            (510, 534), (508, 518)]
    c.fill_polygon(nose, DARK)
    c.fill_circle(466, 516, 7, (255, 255, 255, 200))
    # Mouth: two little "w" curves under the nose.
    c.stroke_polyline(cubic((480, 552), (470, 570), (452, 576), (438, 566), 12),
                      OUTLINE + (255,), 4)
    c.stroke_polyline(cubic((480, 552), (490, 570), (508, 576), (522, 566), 12),
                      OUTLINE + (255,), 4)
    # Tongue peeking out, just a little.
    tongue = (cubic((462, 566), (458, 596), (466, 616), (480, 618), 12)
              + cubic((480, 618), (494, 616), (502, 596), (498, 566), 12)[1:])
    c.fill_polygon(tongue, TONGUE)
    c.stroke_line(480, 572, 480, 612, TONGUE_DARK + (255,), 3)

    # ---- red bow on the left ear ------------------------------------------
    bow_cx, bow_cy = 296, 268
    c.fill_polygon([(bow_cx - 8, bow_cy), (bow_cx - 58, bow_cy - 30),
                    (bow_cx - 58, bow_cy + 30)], BOW_DARK)
    c.fill_polygon([(bow_cx + 8, bow_cy), (bow_cx + 58, bow_cy - 30),
                    (bow_cx + 58, bow_cy + 30)], BOW_DARK)
    c.fill_polygon([(bow_cx - 6, bow_cy), (bow_cx - 50, bow_cy - 24),
                    (bow_cx - 50, bow_cy + 24)], BOW)
    c.fill_polygon([(bow_cx + 6, bow_cy), (bow_cx + 50, bow_cy - 24),
                    (bow_cx + 50, bow_cy + 24)], BOW)
    c.fill_circle(bow_cx, bow_cy, 14, BOW_DARK)
    c.fill_circle(bow_cx, bow_cy, 10, BOW)
    c.fill_circle(bow_cx - 3, bow_cy - 3, 3.5, (255, 255, 255, 220))

    # ---- front paws together, holding a little red heart ------------------
    c.fill_ellipse(420, 872, 46, 34, OUTLINE + (255,))
    c.fill_ellipse(540, 872, 46, 34, OUTLINE + (255,))
    c.fill_ellipse(420, 872, 40, 28, CREAM)
    c.fill_ellipse(540, 872, 40, 28, CREAM)
    for (px, py) in [(408, 866), (424, 866)]:
        c.stroke_line(px, py - 4, px, py + 12, OUTLINE + (255,), 3)
    for (px, py) in [(536, 866), (552, 866)]:
        c.stroke_line(px, py - 4, px, py + 12, OUTLINE + (255,), 3)
    # The heart he is offering you.
    c.fill_polygon(heart_shape(480, 838, 34), (196, 58, 52, 255))
    c.fill_polygon(heart_shape(480, 836, 30), HEART)
    c.fill_circle(466, 820, 7, (255, 255, 255, 210))
    c.fill_circle(458, 832, 4, (255, 255, 255, 170))


def main():
    c = Canvas(W, H)
    draw_background(c)
    draw_grass(c)
    draw_puppy(c)
    size = write_png(c, OUT)
    print(f"wrote {OUT} ({size} bytes, {W}x{H})")


if __name__ == "__main__":
    main()
