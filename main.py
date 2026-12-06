#!/usr/bin/env python3
"""Draw the Cutest Puppy.

Pure-stdlib Python (math / os / struct / sys / zlib only). Renders one
1024x1024 PNG of a golden puppy portrait -- big glossy eyes, floppy ears,
pink bow, tiny tongue peeking out -- to $MAKEFUN_OUTPUT_DIR/entry.png
(default ./output/entry.png).

The grader gate: whole PNG, at most 1 MiB, at most 1024x1024 pixels.
This render is 1024x1024 and flat colours compress far below 1 MiB.

Run:  python3 main.py
"""

import math
import os
import struct
import sys
import zlib

W = H = 1024


# ---------------------------------------------------------------- canvas

class Canvas:
    def __init__(self, w, h):
        self.w = w
        self.h = h
        self.px = bytearray(w * h * 3)

    def row(self, y, x0, x1, rgb):
        """Opaque horizontal span fill (clamped)."""
        if y < 0 or y >= self.h:
            return
        x0 = max(0, x0)
        x1 = min(self.w, x1)
        if x1 <= x0:
            return
        r, g, b = rgb
        span = bytes((r, g, b)) * (x1 - x0)
        base = (y * self.w + x0) * 3
        self.px[base:base + len(span)] = span

    def ellipse(self, cx, cy, rx, ry, rgb):
        y0 = max(0, int(cy - ry))
        y1 = min(self.h - 1, int(cy + ry))
        for y in range(y0, y1 + 1):
            dy = (y + 0.5 - cy) / ry
            if abs(dy) >= 1.0:
                continue
            dx = rx * math.sqrt(1.0 - dy * dy)
            self.row(y, int(cx - dx), int(cx + dx), rgb)

    def ellipse_alpha(self, cx, cy, rx, ry, rgb, alpha):
        """Translucent ellipse (per-pixel blend; use for small shapes)."""
        y0 = max(0, int(cy - ry))
        y1 = min(self.h - 1, int(cy + ry))
        ia = 1.0 - alpha
        r, g, b = rgb
        for y in range(y0, y1 + 1):
            dy = (y + 0.5 - cy) / ry
            if abs(dy) >= 1.0:
                continue
            dx = rx * math.sqrt(1.0 - dy * dy)
            x0 = max(0, int(cx - dx))
            x1 = min(self.w, int(cx + dx))
            base = (y * self.w + x0) * 3
            for x in range(x0, x1):
                i = base + (x - x0) * 3
                self.px[i] = int(r * alpha + self.px[i] * ia)
                self.px[i + 1] = int(g * alpha + self.px[i + 1] * ia)
                self.px[i + 2] = int(b * alpha + self.px[i + 2] * ia)

    def poly(self, pts, rgb):
        """Even-odd scanline polygon fill. pts: list of (x, y) floats."""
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
            for i in range(0, len(xs) - 1, 2):
                self.row(y, int(math.ceil(xs[i])), int(math.floor(xs[i + 1])), rgb)

    def disc(self, cx, cy, r, rgb):
        self.ellipse(cx, cy, r, r, rgb)

    def stroke(self, pts, width, rgb):
        """Thick polyline: stamp discs along the path."""
        rad = width / 2.0
        for i in range(len(pts) - 1):
            x1, y1 = pts[i]
            x2, y2 = pts[i + 1]
            dist = math.hypot(x2 - x1, y2 - y1)
            steps = max(1, int(dist / max(1.0, rad * 0.6)))
            for s in range(steps + 1):
                t = s / steps
                self.disc(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, rad, rgb)


# ---------------------------------------------------------------- helpers

def cubic(p0, p1, p2, p3, n=20):
    pts = []
    for i in range(n + 1):
        t = i / n
        mt = 1.0 - t
        x = (mt ** 3 * p0[0] + 3 * mt * mt * t * p1[0]
             + 3 * mt * t * t * p2[0] + t ** 3 * p3[0])
        y = (mt ** 3 * p0[1] + 3 * mt * mt * t * p1[1]
             + 3 * mt * t * t * p2[1] + t ** 3 * p3[1])
        pts.append((x, y))
    return pts


def mirror_x(x):
    return W - x


def mirror_pts(pts):
    return [(mirror_x(x), y) for (x, y) in pts]


def arc_points(cx, cy, rx, ry, deg0, deg1, n=28):
    pts = []
    for i in range(n + 1):
        a = math.radians(deg0 + (deg1 - deg0) * i / n)
        pts.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
    return pts


# ---------------------------------------------------------------- palette

CREAM_TOP = (255, 231, 194)
CREAM_BOT = (255, 211, 160)
GLOW1 = (255, 243, 207)
GLOW2 = (255, 248, 226)
GLOW3 = (255, 251, 239)
CLOUD = (255, 249, 239)
GRASS = (169, 216, 154)
GRASS_LIGHT = (191, 230, 178)
SHADOW = (90, 50, 20)
EAR = (217, 152, 74)
EAR_INNER = (192, 127, 51)
HEAD = (246, 193, 119)
HEAD_LINE = (222, 158, 78)
TUFT = (232, 169, 79)
MUZZLE = (252, 235, 203)
MUZZLE_LINE = (239, 194, 127)
NOSE = (43, 28, 20)
NOSTRIL = (30, 18, 11)
MOUTH = (59, 36, 23)
TONGUE = (245, 139, 160)
TONGUE_LINE = (217, 106, 132)
EYE_WHITE = (255, 253, 246)
IRIS = (59, 36, 23)
PUPIL = (20, 11, 6)
BLUSH = (255, 159, 176)
COLLAR = (228, 87, 79)
GOLD = (245, 197, 66)
GOLD_LINE = (212, 160, 38)
BOW = (242, 109, 141)
BOW_DARK = (217, 79, 114)
PAW = (252, 235, 203)
PAW_LINE = (232, 169, 79)
TOE = (216, 155, 74)
HEART = (255, 143, 171)
FLOWER_PINK = (255, 159, 176)
FLOWER_YELLOW = (255, 209, 102)


# ---------------------------------------------------------------- scene

def draw(c):
    # --- background: warm vertical gradient
    for y in range(H):
        t = y / (H - 1)
        r = int(CREAM_TOP[0] + (CREAM_BOT[0] - CREAM_TOP[0]) * t)
        g = int(CREAM_TOP[1] + (CREAM_BOT[1] - CREAM_TOP[1]) * t)
        b = int(CREAM_TOP[2] + (CREAM_BOT[2] - CREAM_TOP[2]) * t)
        c.row(y, 0, W, (r, g, b))

    # --- soft sun glow, top right
    c.ellipse(830, 170, 300, 300, GLOW1)
    c.ellipse(830, 170, 220, 220, GLOW2)
    c.ellipse(830, 170, 140, 140, GLOW3)

    # --- clouds
    for (cx, cy, rx, ry) in [(170, 150, 90, 34), (110, 162, 60, 26),
                             (232, 162, 65, 28), (860, 300, 70, 26),
                             (810, 310, 48, 20), (905, 312, 50, 20)]:
        c.ellipse(cx, cy, rx, ry, CLOUD)

    # --- grass mound
    c.ellipse(512, 1180, 760, 240, GRASS)
    c.ellipse(512, 1230, 700, 210, GRASS_LIGHT)

    # --- tiny flowers on the grass
    for (fx, fy, petal) in [(150, 985, FLOWER_PINK), (880, 965, FLOWER_YELLOW),
                            (120, 875, FLOWER_YELLOW), (905, 865, FLOWER_PINK),
                            (255, 1010, FLOWER_YELLOW), (770, 1000, FLOWER_PINK)]:
        for k in range(5):
            a = math.radians(-90 + k * 72)
            c.disc(fx + 13 * math.cos(a), fy + 13 * math.sin(a), 10, petal)
        c.disc(fx, fy, 8, FLOWER_YELLOW if petal is FLOWER_PINK else FLOWER_PINK)

    # --- soft shadow under the pup
    c.ellipse_alpha(512, 968, 300, 42, SHADOW, 0.16)

    # --- chest
    c.ellipse(512, 880, 250, 170, HEAD)
    c.ellipse(512, 905, 170, 110, MUZZLE)

    # --- collar: red crescent band across the chest
    c.ellipse(512, 800, 255, 60, COLLAR)
    c.ellipse(512, 788, 255, 50, HEAD)
    # tag: gold disc + heart
    c.ellipse(512, 872, 34, 34, GOLD_LINE)
    c.ellipse(512, 872, 30, 30, GOLD)
    heart_pts = (cubic((498, 866), (498, 856), (512, 862), (512, 872), 10)
                 + cubic((512, 872), (512, 862), (526, 856), (526, 866), 10)
                 + [(512, 886)])
    c.poly(heart_pts, COLLAR)

    # --- floppy ears (behind the head)
    for side in (0, 1):
        pts = (cubic((340, 270), (270, 280), (190, 320), (160, 430), 16)
               + cubic((160, 430), (140, 530), (160, 620), (205, 690), 16)
               + cubic((205, 690), (250, 715), (300, 700), (330, 640), 16)
               + cubic((330, 640), (355, 520), (365, 400), (340, 270), 16))
        if side:
            pts = mirror_pts(pts)
        c.poly(pts, EAR)
        # inner ear, inset toward its centroid
        ccx, ccy = (255, 480) if not side else (769, 480)
        inner = [((x - ccx) * 0.60 + ccx, (y - ccy) * 0.62 + ccy) for (x, y) in pts]
        c.poly(inner, EAR_INNER)

    # --- head (outline, then fill)
    c.ellipse(512, 480, 302, 272, HEAD_LINE)
    c.ellipse(512, 480, 294, 264, HEAD)

    # --- forehead tuft
    for tri in [[(468, 238), (484, 196), (498, 236)],
                [(504, 236), (518, 192), (532, 238)],
                [(538, 238), (552, 200), (566, 240)]]:
        c.poly(tri, TUFT)

    # --- muzzle
    c.ellipse(435, 615, 106, 84, MUZZLE_LINE)
    c.ellipse(589, 615, 106, 84, MUZZLE_LINE)
    c.ellipse(435, 615, 98, 76, MUZZLE)
    c.ellipse(589, 615, 98, 76, MUZZLE)
    c.ellipse(512, 688, 70, 38, MUZZLE)

    # --- tongue (under the mouth line)
    c.ellipse(512, 672, 34, 26, TONGUE)
    c.stroke([(512, 660), (512, 690)], 4, TONGUE_LINE)

    # --- nose: rounded triangle + highlight + nostrils
    nose = (cubic((452, 552), (480, 530), (544, 530), (572, 552), 14)
            + cubic((572, 552), (560, 592), (535, 612), (512, 624), 14)
            + cubic((512, 624), (489, 612), (464, 592), (452, 552), 14))
    c.poly(nose, NOSE)
    c.ellipse_alpha(482, 548, 16, 10, (255, 255, 255), 0.85)
    c.ellipse(478, 578, 7, 10, NOSTRIL)
    c.ellipse(546, 578, 7, 10, NOSTRIL)

    # --- philtrum + w-mouth
    c.stroke([(512, 624), (512, 652)], 6, MOUTH)
    left_mouth = cubic((512, 652), (492, 676), (468, 672), (448, 640), 14)
    c.stroke(left_mouth, 6, MOUTH)
    c.stroke(mirror_pts(left_mouth), 6, MOUTH)

    # --- eyes: huge, glossy, with lashes and brows
    for cx in (405, 619):
        c.ellipse(cx, 465, 60, 70, EYE_WHITE)
        c.ellipse(cx, 468, 47, 57, IRIS)
        c.ellipse(cx, 470, 29, 37, PUPIL)
        c.disc(cx - 17, 442, 15, (255, 255, 255))
        c.disc(cx + 16, 488, 6, (255, 255, 255))
        c.stroke(arc_points(cx, 465, 62, 72, 200, 340), 7, IRIS)
        c.stroke(arc_points(cx, 382, 45, 18, 200, 340), 6, EAR_INNER)

    # --- blush
    c.ellipse_alpha(332, 600, 56, 30, BLUSH, 0.50)
    c.ellipse_alpha(692, 600, 56, 30, BLUSH, 0.50)

    # --- pink bow on top of the head
    left_loop = (cubic((500, 198), (465, 165), (445, 170), (438, 200), 12)
                 + cubic((438, 200), (445, 225), (470, 235), (500, 212), 12))
    c.poly(left_loop, BOW)
    c.poly(mirror_pts(left_loop), BOW)
    c.poly([(500, 212), (492, 248), (512, 228)], BOW_DARK)
    c.poly([(524, 212), (532, 248), (512, 228)], BOW_DARK)
    c.disc(512, 200, 17, BOW_DARK)
    c.disc(512, 200, 13, BOW)
    c.disc(506, 194, 5, (255, 255, 255))

    # --- paws resting at the bottom
    for px in (395, 629):
        c.ellipse(px, 925, 104, 66, PAW_LINE)
        c.ellipse(px, 925, 96, 58, PAW)
        for tx in (px - 20, px, px + 20):
            c.stroke([(tx, 905), (tx, 938)], 5, TOE)

    # --- floating hearts + sparkles
    for (hx, hy, s) in [(185, 330, 1.0), (845, 300, 0.85)]:
        hp = (cubic((hx - 14 * s, hy - 6 * s), (hx - 14 * s, hy - 16 * s),
                    (hx, hy - 10 * s), (hx, hy), 10)
              + cubic((hx, hy), (hx, hy - 10 * s),
                      (hx + 14 * s, hy - 16 * s), (hx + 14 * s, hy - 6 * s), 10)
              + [(hx, hy + 14 * s)])
        c.poly(hp, HEART)
    for (sx, sy, s) in [(820, 180, 12), (205, 215, 9), (905, 430, 8)]:
        c.poly([(sx, sy - s), (sx + s * 0.35, sy - s * 0.35),
                (sx + s, sy), (sx + s * 0.35, sy + s * 0.35),
                (sx, sy + s), (sx - s * 0.35, sy + s * 0.35),
                (sx - s, sy), (sx - s * 0.35, sy - s * 0.35)],
               (255, 255, 255))


# ---------------------------------------------------------------- png

def write_png(path, w, h, buf):
    raw = b"".join(b"\x00" + bytes(buf[y * w * 3:(y + 1) * w * 3])
                   for y in range(h))
    comp = zlib.compress(raw, 6)

    def chunk(tag, data):
        out = struct.pack(">I", len(data)) + tag + data
        return out + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", comp)
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "output")
    os.makedirs(out_dir, exist_ok=True)
    # Clean only the contents of the output folder, never the folder itself.
    for name in os.listdir(out_dir):
        p = os.path.join(out_dir, name)
        if os.path.isfile(p):
            os.remove(p)
    c = Canvas(W, H)
    draw(c)
    path = os.path.join(out_dir, "entry.png")
    size = write_png(path, W, H, c.px)
    print("wrote %s (%dx%d, %d bytes)" % (path, W, H, size))
    if size > 1048576:
        print("gate fail: image over 1 MiB", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
