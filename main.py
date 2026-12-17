#!/usr/bin/env python3
"""World's Worst Alarm Clock: Wake the Cat.

A caption-free, text-free flat illustration drawn with the Python standard
library only. The scene is rasterised on a 2x supersampled canvas and
box-downsampled to a 1024x1024 PNG written by hand (zlib + struct).
Output: /output/entry.png (falls back to ./entry.png if /output is absent).
"""

import math
import os
import struct
import zlib

OUT_W = 1024
OUT_H = 1024
SS = 2  # supersampling factor for smooth edges
W = OUT_W * SS
H = OUT_H * SS

# Palette (RGB)
NAVY_TOP = (18, 24, 64)
NAVY_BOT = (43, 52, 110)
FLOOR = (122, 74, 48)
FLOOR_DARK = (96, 56, 36)
RUG = (104, 62, 150)
RUG_RING = (140, 92, 190)
INK = (32, 26, 48)
CREAM = (255, 243, 214)
RED = (224, 49, 49)
RED_DARK = (168, 28, 36)
GOLD = (250, 190, 60)
GOLD_DARK = (214, 144, 28)
ORANGE = (245, 140, 40)
ORANGE_DARK = (205, 102, 22)
ORANGE_LIGHT = (255, 176, 92)
BELLY = (255, 226, 178)
PINK = (248, 140, 160)
TEAL = (38, 166, 154)
TEAL_DARK = (24, 122, 114)
WHITE = (255, 255, 255)
SKY_BLUE = (140, 205, 250)
MOON = (255, 236, 170)


class Canvas:
    def __init__(self):
        self.px = bytearray(W * H * 3)

    def _span(self, y, x0, x1, color):
        if y < 0 or y >= H:
            return
        x0 = max(0, x0)
        x1 = min(W - 1, x1)
        if x1 < x0:
            return
        row = y * W * 3
        self.px[row + x0 * 3: row + (x1 + 1) * 3] = bytes(color) * (x1 - x0 + 1)

    def rect(self, x, y, w, h, color):
        x0, y0 = int(x * SS), int(y * SS)
        x1, y1 = int((x + w) * SS) - 1, int((y + h) * SS) - 1
        for yy in range(max(0, y0), min(H, y1 + 1)):
            self._span(yy, x0, x1, color)

    def ellipse(self, cx, cy, rx, ry, color, angle=0.0):
        cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
        if angle == 0.0:
            for yy in range(int(cy - ry), int(cy + ry) + 1):
                t = (yy - cy) / ry
                if abs(t) > 1:
                    continue
                dx = rx * math.sqrt(1 - t * t)
                self._span(yy, int(cx - dx), int(cx + dx), color)
            return
        ca, sa = math.cos(angle), math.sin(angle)
        ext = math.sqrt(rx * rx + ry * ry)
        for yy in range(int(cy - ext), int(cy + ext) + 1):
            if yy < 0 or yy >= H:
                continue
            for xx in range(int(cx - ext), int(cx + ext) + 1):
                if xx < 0 or xx >= W:
                    continue
                dx, dy = xx - cx, yy - cy
                u = (dx * ca + dy * sa) / rx
                v = (-dx * sa + dy * ca) / ry
                if u * u + v * v <= 1.0:
                    i = (yy * W + xx) * 3
                    self.px[i:i + 3] = bytes(color)

    def circle(self, cx, cy, r, color):
        self.ellipse(cx, cy, r, r, color)

    def polygon(self, points, color):
        pts = [(x * SS, y * SS) for x, y in points]
        ys = [p[1] for p in pts]
        for yy in range(int(min(ys)), int(max(ys)) + 1):
            nodes = []
            for i in range(len(pts)):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % len(pts)]
                if (y0 <= yy < y1) or (y1 <= yy < y0):
                    nodes.append(x0 + (yy - y0) * (x1 - x0) / (y1 - y0))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self._span(yy, int(nodes[i]), int(nodes[i + 1]), color)

    def line(self, x0, y0, x1, y1, width, color):
        # Thick line as a quad with round caps.
        dx, dy = x1 - x0, y1 - y0
        length = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / length * width / 2, dx / length * width / 2
        self.polygon([(x0 + nx, y0 + ny), (x1 + nx, y1 + ny),
                      (x1 - nx, y1 - ny), (x0 - nx, y0 - ny)], color)
        self.circle(x0, y0, width / 2, color)
        self.circle(x1, y1, width / 2, color)

    def curve(self, points, width, color):
        # Smooth polyline through points (Catmull-Rom), stamped with discs.
        pts = [points[0]] + list(points) + [points[-1]]
        for i in range(1, len(pts) - 2):
            p0, p1, p2, p3 = pts[i - 1], pts[i], pts[i + 1], pts[i + 2]
            steps = 28
            for s in range(steps + 1):
                t = s / steps
                t2, t3 = t * t, t * t * t
                x = 0.5 * ((2 * p1[0]) + (-p0[0] + p2[0]) * t +
                           (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2 +
                           (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3)
                y = 0.5 * ((2 * p1[1]) + (-p0[1] + p2[1]) * t +
                           (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2 +
                           (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3)
                self.circle(x, y, width / 2, color)

    def arc(self, cx, cy, r, a0, a1, width, color):
        steps = max(12, int(abs(a1 - a0) * r / 3))
        for s in range(steps + 1):
            a = a0 + (a1 - a0) * s / steps
            self.circle(cx + r * math.cos(a), cy + r * math.sin(a),
                        width / 2, color)

    def outlined_ellipse(self, cx, cy, rx, ry, fill, outline=INK, ow=7,
                         angle=0.0):
        self.ellipse(cx, cy, rx + ow, ry + ow, outline, angle)
        self.ellipse(cx, cy, rx, ry, fill, angle)

    def star(self, cx, cy, r, color):
        pts = []
        for i in range(8):
            a = -math.pi / 2 + i * math.pi / 4
            rad = r if i % 2 == 0 else r * 0.38
            pts.append((cx + rad * math.cos(a), cy + rad * math.sin(a)))
        self.polygon(pts, color)

    def downsample(self):
        out = bytearray(OUT_W * OUT_H * 3)
        src = self.px
        for y in range(OUT_H):
            for x in range(OUT_W):
                r = g = b = 0
                for dy in range(SS):
                    base = ((y * SS + dy) * W + x * SS) * 3
                    for dx in range(SS):
                        i = base + dx * 3
                        r += src[i]
                        g += src[i + 1]
                        b += src[i + 2]
                o = (y * OUT_W + x) * 3
                n = SS * SS
                out[o] = r // n
                out[o + 1] = g // n
                out[o + 2] = b // n
        return bytes(out)


def write_png(path, rgb):
    raw = bytearray()
    stride = OUT_W * 3
    for y in range(OUT_H):
        raw.append(0)  # filter: none
        raw.extend(rgb[y * stride:(y + 1) * stride])

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", OUT_W, OUT_H, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def draw_room(c):
    for y in range(0, 792, 8):
        c.rect(0, y, 1024, 8, lerp(NAVY_TOP, NAVY_BOT, y / 792))
    # Wall stars
    for x, y, r in [(70, 90, 16), (180, 60, 12), (520, 90, 14),
                    (600, 180, 11), (90, 230, 12), (480, 210, 10),
                    (980, 90, 13), (990, 330, 11)]:
        c.star(x, y, r, MOON)
    # Round window with crescent moon (top right)
    c.circle(800, 185, 132, INK)
    c.circle(800, 185, 118, (24, 34, 92))
    for x, y, r in [(735, 130, 10), (760, 235, 8), (700, 195, 7)]:
        c.star(x, y, r, WHITE)
    c.circle(848, 150, 50, MOON)
    c.circle(875, 132, 44, (24, 34, 92))
    c.line(800, 67, 800, 303, 14, INK)
    c.line(682, 185, 918, 185, 14, INK)
    c.rect(660, 300, 280, 22, TEAL_DARK)
    # Floor + baseboard + planks
    c.rect(0, 768, 1024, 26, TEAL_DARK)
    c.rect(0, 794, 1024, 230, FLOOR)
    for x in range(60, 1024, 150):
        c.line(x, 794, x - 45, 1024, 6, FLOOR_DARK)
    c.line(0, 900, 1024, 900, 6, FLOOR_DARK)
    # Rug
    c.ellipse(605, 888, 435, 108, INK)
    c.ellipse(605, 885, 425, 100, RUG)
    c.ellipse(605, 885, 340, 76, RUG_RING)
    c.ellipse(605, 885, 255, 54, RUG)
    # Ground shadows
    c.ellipse(300, 845, 235, 42, (74, 42, 62))
    c.ellipse(680, 868, 320, 48, (74, 42, 62))


def draw_cat(c):
    # Tail curling up behind the body, striped, tip flopped over
    tail = [(905, 790), (975, 720), (985, 620), (945, 545), (890, 530)]
    c.curve(tail, 58, INK)
    c.curve(tail, 44, ORANGE)
    for x, y in [(968, 675), (978, 600), (940, 548)]:
        c.line(x - 18, y + 8, x + 18, y - 8, 13, ORANGE_DARK)
    c.circle(890, 530, 24, ORANGE_LIGHT)
    # Pillow under the head
    c.outlined_ellipse(845, 752, 158, 64, TEAL, ow=7, angle=-0.07)
    c.ellipse(845, 740, 120, 42, (72, 196, 182), angle=-0.07)
    # Ears (behind head)
    for outer, inner in [
            ([(758, 575), (742, 448), (842, 518)],
             [(772, 545), (764, 482), (818, 522)]),
            ([(862, 518), (952, 442), (968, 572)],
             [(886, 520), (934, 480), (944, 545)])]:
        c.polygon([(x + (x - 850) * 0.06, y + (y - 640) * 0.06)
                   for x, y in outer], INK)
        c.polygon(outer, ORANGE)
        c.polygon(inner, PINK)
    # Sprawled body, belly up
    c.outlined_ellipse(648, 742, 272, 132, ORANGE, ow=8, angle=-0.05)
    c.ellipse(628, 772, 178, 84, BELLY, angle=-0.05)
    for x, y in [(500, 668), (565, 648), (640, 640)]:
        c.line(x, y, x + 22, y + 42, 15, ORANGE_DARK)
    # Hind paw flopped out to the left
    c.outlined_ellipse(525, 838, 82, 42, ORANGE_LIGHT, ow=7, angle=0.18)
    for dx in (-34, 0, 34):
        c.line(525 + dx, 818, 529 + dx, 844, 7, ORANGE_DARK)
    # Front paw draped limply over the belly
    c.outlined_ellipse(598, 700, 40, 88, ORANGE, ow=7, angle=0.32)
    c.circle(628, 772, 38, ORANGE_LIGHT)
    for dx in (-18, 4, 24):
        c.line(628 + dx, 748, 630 + dx, 772, 6, ORANGE_DARK)
    # Head
    c.outlined_ellipse(850, 640, 124, 118, ORANGE, ow=8)
    for x in (812, 850, 888):
        c.line(x, 535, x, 572, 13, ORANGE_DARK)
    # Serenely closed eyes
    c.arc(792, 618, 27, math.pi * 0.12, math.pi * 0.88, 10, INK)
    c.arc(908, 618, 27, math.pi * 0.12, math.pi * 0.88, 10, INK)
    # Muzzle, nose, tiny contented mouth
    c.ellipse(850, 692, 64, 42, BELLY)
    c.polygon([(829, 664), (871, 664), (850, 690)], PINK)
    c.arc(832, 688, 18, math.pi * 0.15, math.pi * 0.9, 7, INK)
    c.arc(868, 688, 18, math.pi * 0.1, math.pi * 0.85, 7, INK)
    c.ellipse(758, 682, 26, 15, (250, 172, 150))
    c.ellipse(942, 682, 26, 15, (250, 172, 150))
    # Whiskers
    for x0, y0, x1, y1 in [(782, 682, 706, 664), (782, 700, 710, 706),
                           (918, 682, 992, 660), (918, 700, 990, 708)]:
        c.line(x0, y0, x1, y1, 6, WHITE)
    # Snore bubble swelling at the nose: utterly unbothered
    c.circle(920, 686, 25, (86, 110, 180))
    c.arc(920, 686, 25, 0, math.pi * 2, 7, SKY_BLUE)
    c.circle(910, 674, 8, WHITE)


def sweat_drop(c, x, y, s):
    c.polygon([(x, y - s * 1.7), (x - s * 0.75, y + s * 0.4),
               (x + s * 0.75, y + s * 0.4)], SKY_BLUE)
    c.circle(x, y + s * 0.45, s * 0.78, SKY_BLUE)
    c.circle(x - s * 0.28, y + s * 0.3, s * 0.24, WHITE)


def draw_clock(c):
    # Wobbly legs and oversized shoes
    c.line(215, 665, 168, 798, 24, INK)
    c.line(390, 665, 432, 798, 24, INK)
    c.outlined_ellipse(158, 820, 62, 30, RED, ow=7, angle=-0.08)
    c.outlined_ellipse(448, 820, 62, 30, RED, ow=7, angle=0.08)
    # Left arm brandishing a cymbal it has clearly already crashed
    c.curve([(112, 545), (58, 615), (82, 682)], 34, INK)
    c.outlined_ellipse(92, 716, 64, 24, GOLD, ow=7, angle=0.38)
    c.circle(92, 706, 17, GOLD_DARK)
    c.circle(82, 682, 25, WHITE)
    c.arc(92, 716, 92, math.pi * 0.75, math.pi * 1.25, 9, GOLD)
    c.arc(92, 716, 122, math.pi * 0.8, math.pi * 1.2, 9, WHITE)
    # Handle, bells and hammer
    c.arc(302, 345, 108, math.pi, math.pi * 2, 18, INK)
    c.line(205, 385, 168, 322, 20, INK)
    c.line(400, 385, 436, 322, 20, INK)
    c.outlined_ellipse(158, 298, 98, 60, GOLD, ow=8, angle=-0.62)
    c.outlined_ellipse(448, 298, 98, 60, GOLD, ow=8, angle=0.62)
    c.ellipse(140, 282, 58, 30, (255, 216, 110), angle=-0.62)
    c.ellipse(466, 282, 58, 30, (255, 216, 110), angle=0.62)
    c.line(302, 330, 302, 262, 16, INK)
    c.circle(302, 250, 24, RED)
    # Bell-ringing motion arcs
    for cx, a0, a1 in [(158, math.pi * 0.95, math.pi * 1.55),
                       (448, math.pi * 1.45, math.pi * 2.05)]:
        c.arc(cx, 298, 128, a0, a1, 11, GOLD)
        c.arc(cx, 298, 162, a0 + 0.12, a1 - 0.12, 11, WHITE)
    # Body and face
    c.outlined_ellipse(302, 518, 202, 202, RED, ow=9)
    c.outlined_ellipse(302, 518, 168, 168, CREAM, ow=7)
    for i in range(12):
        a = i * math.pi / 6
        cardinal = i % 3 == 0
        c.circle(302 + 140 * math.cos(a), 518 + 140 * math.sin(a),
                 13 if cardinal else 9, RED if cardinal else INK)
    # Determined, exhausted eyes locked on the cat
    c.outlined_ellipse(238, 452, 36, 45, WHITE, ow=7)
    c.outlined_ellipse(366, 452, 36, 45, WHITE, ow=7)
    c.circle(256, 470, 15, INK)
    c.circle(384, 470, 15, INK)
    c.circle(261, 464, 5, WHITE)
    c.circle(389, 464, 5, WHITE)
    c.line(198, 398, 276, 424, 15, INK)
    c.line(406, 398, 328, 424, 15, INK)
    # Clock hands
    c.line(302, 540, 378, 472, 15, INK)
    c.line(302, 540, 248, 592, 18, INK)
    c.circle(302, 540, 17, RED)
    c.circle(302, 540, 7, GOLD)
    # Wide-open shouting mouth
    c.outlined_ellipse(302, 638, 54, 40, (120, 24, 36), ow=7)
    c.ellipse(302, 662, 34, 17, PINK)
    c.polygon([(262, 612), (342, 612), (334, 634), (270, 634)], WHITE)
    c.ellipse(188, 582, 30, 17, (250, 172, 150))
    c.ellipse(416, 582, 30, 17, (250, 172, 150))
    # Sweat flying: this clock has been at it for hours
    sweat_drop(c, 88, 408, 26)
    sweat_drop(c, 522, 402, 24)
    sweat_drop(c, 540, 500, 19)


def draw_props(c):
    # Upper arm: megaphone blasted straight at the cat's ear
    c.curve([(478, 468), (540, 452), (582, 482)], 34, INK)
    cone = [(578, 452), (688, 398), (688, 566), (578, 514)]
    c.polygon([(x + (x - 633) * 0.07, y + (y - 482) * 0.07)
               for x, y in cone], INK)
    c.polygon(cone, RED)
    c.polygon([(578, 452), (688, 398), (688, 440), (578, 478)], RED_DARK)
    c.outlined_ellipse(688, 482, 27, 86, GOLD, ow=7)
    c.ellipse(688, 482, 15, 66, (120, 24, 36))
    c.circle(582, 482, 26, WHITE)
    for r, col in [(48, GOLD), (82, WHITE), (116, GOLD)]:
        c.arc(700, 482, r, -0.72, 0.72, 11, col)
    # Lower arm: feather tickling the belly to no effect whatsoever
    c.curve([(462, 648), (535, 705), (612, 728)], 32, INK)
    c.circle(618, 728, 25, WHITE)
    c.outlined_ellipse(692, 722, 86, 29, WHITE, ow=7, angle=-0.30)
    c.ellipse(700, 718, 58, 17, SKY_BLUE, angle=-0.30)
    c.line(618, 740, 772, 692, 8, TEAL_DARK)
    for t in (0.3, 0.5, 0.7, 0.88):
        x = 618 + (772 - 618) * t
        y = 740 + (692 - 740) * t
        c.line(x, y, x + 22, y - 24, 5, TEAL)
        c.line(x, y, x + 24, y + 18, 5, TEAL)
    # Effort sparkles around the clock
    for x, y, r in [(560, 300, 17), (60, 300, 15), (520, 640, 13)]:
        c.star(x, y, r, GOLD)


def main():
    c = Canvas()
    draw_room(c)
    draw_cat(c)
    draw_clock(c)
    draw_props(c)
    rgb = c.downsample()
    out_dir = "/output" if os.path.isdir("/output") else "."
    path = os.path.join(out_dir, "entry.png")
    try:
        size = write_png(path, rgb)
    except OSError:
        path = "entry.png"
        size = write_png(path, rgb)
    print(f"wrote {path} ({OUT_W}x{OUT_H}, {size} bytes)")


if __name__ == "__main__":
    main()
