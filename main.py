#!/usr/bin/env python3
"""A friendly robot trying to bake bread. Pure standard library only.

Renders a deterministic 1024x1024 PNG to /output/entry.png when that
directory exists, otherwise to ./entry.png. No third-party imports, so it
runs in a bare Python grading environment.
"""
import math
import os
import struct
import zlib

W = H = 1024
px = bytearray(W * H * 3)


def blend(x, y, color, alpha=1.0):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        if alpha >= 1.0:
            px[i], px[i + 1], px[i + 2] = color
        else:
            for c in range(3):
                px[i + c] = int(px[i + c] * (1 - alpha) + color[c] * alpha)


def rect(x0, y0, x1, y1, color, alpha=1.0):
    for y in range(max(0, y0), min(H, y1)):
        for x in range(max(0, x0), min(W, x1)):
            blend(x, y, color, alpha)


def rrect(x0, y0, x1, y1, r, color, alpha=1.0):
    for y in range(max(0, y0), min(H, y1)):
        for x in range(max(0, x0), min(W, x1)):
            cx = min(max(x, x0 + r), x1 - r)
            cy = min(max(y, y0 + r), y1 - r)
            if (x - cx) ** 2 + (y - cy) ** 2 <= r * r:
                blend(x, y, color, alpha)


def ellipse(cx, cy, rx, ry, color, alpha=1.0):
    for y in range(max(0, cy - ry), min(H, cy + ry + 1)):
        for x in range(max(0, cx - rx), min(W, cx + rx + 1)):
            if ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1.0:
                blend(x, y, color, alpha)


def circle(cx, cy, r, color, alpha=1.0):
    ellipse(cx, cy, r, r, color, alpha)


def ring(cx, cy, r, wdt, color, alpha=1.0):
    for y in range(max(0, cy - r), min(H, cy + r + 1)):
        for x in range(max(0, cx - r), min(W, cx + r + 1)):
            d = math.hypot(x - cx, y - cy)
            if r - wdt <= d <= r:
                blend(x, y, color, alpha)


def thick_line(x0, y0, x1, y1, wdt, color, alpha=1.0):
    steps = max(abs(x1 - x0), abs(y1 - y0), 1)
    for s in range(steps + 1):
        t = s / steps
        circle(int(x0 + (x1 - x0) * t), int(y0 + (y1 - y0) * t), wdt // 2, color, alpha)


def heart(cx, cy, s, color, alpha=1.0):
    circle(cx - s // 2, cy - s // 4, s // 2, color, alpha)
    circle(cx + s // 2, cy - s // 4, s // 2, color, alpha)
    for y in range(cy - s // 4, cy + s):
        half = int(s * (1 - (y - cy + s // 4) / (s * 1.25)))
        rect(cx - half, y, cx + half, y + 1, color, alpha)


# --- background: warm kitchen gradient ---
for y in range(H):
    t = y / H
    color = (int(255 - 40 * t), int(238 - 62 * t), int(205 - 70 * t))
    rect(0, y, W, y + 1, color)
# window with soft light
rrect(660, 90, 950, 400, 28, (255, 252, 235))
rrect(660, 90, 950, 400, 28, (214, 164, 110), 0.0)
rect(796, 90, 814, 400, (222, 178, 124))
rect(660, 236, 950, 254, (222, 178, 124))
circle(880, 165, 42, (255, 205, 92))
for cx, cy, r in [(725, 170, 34), (760, 150, 28), (700, 185, 24)]:
    circle(cx, cy, r, (255, 255, 255), 0.9)
# floor
rect(0, 800, W, H, (196, 138, 92))
for i in range(6):
    rect(0, 800 + i * 38, W, 803 + i * 38, (176, 118, 76))
# rug
ellipse(470, 905, 360, 62, (214, 92, 84), 0.85)
ellipse(470, 905, 290, 44, (232, 128, 112), 0.85)

# --- oven (right) ---
rrect(640, 470, 960, 830, 26, (86, 92, 110))
rrect(640, 470, 960, 545, 26, (104, 112, 132))
for i, cx in enumerate([700, 780, 860, 925]):
    circle(cx, 508, 17, (52, 56, 70))
    circle(cx, 508, 7, (255, 170, 80) if i == 1 else (170, 178, 196))
rrect(680, 575, 920, 770, 20, (40, 34, 40))
rrect(695, 590, 905, 755, 16, (255, 140, 52))
rrect(695, 590, 905, 755, 16, (255, 190, 90), 0.55)
# loaf rising inside oven
ellipse(800, 700, 105, 52, (196, 116, 48))
ellipse(800, 682, 96, 46, (226, 152, 72))
for dx in (-52, 0, 52):
    thick_line(800 + dx - 16, 668, 800 + dx + 16, 652, 9, (250, 205, 140))
rect(680, 770, 920, 786, (60, 64, 80))

# --- robot (left-center) ---
body = (240, 244, 248)
trim = (84, 160, 190)
dark = (46, 54, 68)
# legs and feet
rect(330, 720, 378, 812, trim)
rect(452, 720, 500, 812, trim)
rrect(306, 806, 402, 842, 16, dark)
rrect(428, 806, 524, 842, 16, dark)
# body
rrect(290, 470, 545, 745, 60, body)
rrect(290, 470, 545, 745, 60, trim, 0.0)
rrect(350, 560, 485, 680, 24, (222, 238, 246))
heart(417, 618, 34, (232, 92, 104))
for i, cx in enumerate([372, 417, 462]):
    circle(cx, 525, 12, [(255, 170, 80), (120, 205, 140), (240, 110, 120)][i])
# apron
rrect(330, 650, 505, 745, 30, (250, 226, 170), 0.95)
rect(330, 650, 505, 668, (240, 200, 130))
# left arm waving
thick_line(300, 540, 190, 430, 46, trim)
circle(182, 420, 34, body)
for dx, dy in [(-30, -34), (0, -44), (30, -34)]:
    thick_line(182, 420, 182 + dx, 420 + dy, 16, body)
# right arm holding a tray toward the oven
thick_line(535, 560, 650, 620, 46, trim)
circle(656, 624, 32, body)
# tray with dough balls
ellipse(690, 612, 105, 20, (150, 158, 172))
ellipse(690, 604, 105, 18, (186, 194, 208))
for cx in (632, 690, 748):
    ellipse(cx, 588, 34, 24, (250, 232, 196))
    ellipse(cx, 580, 26, 17, (255, 242, 214))
# neck + head
rect(392, 438, 442, 480, trim)
rrect(272, 205, 562, 455, 78, body)
# ears
rrect(238, 300, 282, 380, 18, trim)
rrect(552, 300, 596, 380, 18, trim)
circle(260, 340, 13, (255, 170, 80))
circle(574, 340, 13, (255, 170, 80))
# face screen
rrect(310, 248, 524, 420, 56, (34, 44, 62))
# happy eyes (arcs)
for cx in (378, 456):
    for a in range(15, 166, 3):
        rad = math.radians(a)
        circle(int(cx + 30 * math.cos(rad)), int(340 - 26 * math.sin(rad)), 8, (140, 235, 255))
# smile
for a in range(205, 336, 3):
    rad = math.radians(a)
    circle(int(417 + 42 * math.cos(rad)), int(352 - 34 * math.sin(rad)), 7, (255, 214, 130))
# cheeks
ellipse(342, 372, 24, 14, (255, 140, 150), 0.75)
ellipse(492, 372, 24, 14, (255, 140, 150), 0.75)
# chef hat
ellipse(417, 212, 118, 34, (255, 255, 255))
for cx, cy, r in [(345, 178, 52), (417, 152, 64), (489, 178, 52)]:
    circle(cx, cy, r, (255, 255, 255))
rect(318, 196, 516, 226, (255, 255, 255))
rect(318, 218, 516, 230, (226, 232, 240))
# antenna heart peeking over the hat
thick_line(417, 120, 417, 84, 12, trim)
heart(417, 62, 28, (232, 92, 104))

# flour dust + sparkles + hearts
for cx, cy, r in [(150, 640, 7), (205, 700, 5), (120, 540, 5), (600, 300, 6),
                  (620, 420, 5), (150, 300, 6), (90, 420, 5)]:
    circle(cx, cy, r, (255, 255, 255), 0.85)
heart(150, 210, 26, (240, 120, 135), 0.9)
heart(612, 180, 20, (240, 120, 135), 0.85)
heart(96, 130, 18, (240, 120, 135), 0.8)
# steam curls over oven
for base_x in (740, 800, 860):
    for s in range(46):
        t = s / 46
        x = int(base_x + 18 * math.sin(t * 5.2))
        y = int(455 - t * 95)
        circle(x, y, 6, (255, 255, 255), 0.5 * (1 - t) + 0.15)


def write_png(path):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw += px[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)


if __name__ == "__main__":
    out = "/output/entry.png" if os.path.isdir("/output") else "entry.png"
    write_png(out)
    print(out)
