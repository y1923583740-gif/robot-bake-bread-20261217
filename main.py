#!/usr/bin/env python3
"""The Proud Little Baker.

A tiny kitchen robot, chef hat askew and apron dusted with flour, proudly
holds up a hilariously lopsided sourdough loaf while the oven glows behind
him. Rendered with nothing but the Python standard library: shapes are
rasterised by hand into a pixel buffer at 2x resolution, box-downscaled for
clean edges, and encoded as a PNG with zlib. No randomness, no assets, no
network -- two runs produce byte-identical output.
"""

import math
import os
import struct
import zlib

SIZE = 1024          # final image is SIZE x SIZE
SS = 2               # supersampling factor
W = SIZE * SS
H = SIZE * SS

# --------------------------------------------------------------------------
# Palette
# --------------------------------------------------------------------------
INK = (74, 52, 40)          # warm brown outline
CREAM_TOP = (250, 238, 214)
CREAM_BOT = (243, 216, 178)
FLOOR = (201, 141, 90)
FLOOR_DARK = (176, 118, 70)
TEAL = (64, 145, 150)       # robot body / oven
TEAL_DARK = (44, 105, 112)
TEAL_LIGHT = (140, 205, 205)
MINT = (196, 232, 222)
FACE = (38, 48, 64)         # dark face screen
EYE = (255, 252, 240)
CHEEK = (248, 150, 140)
APRON = (255, 250, 238)
APRON_SHADE = (238, 226, 200)
FLOUR = (255, 255, 252)
HAT = (255, 253, 246)
HAT_SHADE = (232, 222, 204)
CRUST = (196, 124, 58)      # sourdough
CRUST_DARK = (158, 90, 38)
CRUST_LIGHT = (226, 164, 92)
SCORE = (246, 220, 172)
TRAY = (120, 128, 140)
TRAY_DARK = (88, 96, 110)
OVEN_GLOW = (255, 166, 66)
OVEN_GLOW_HOT = (255, 214, 130)
STEAM = (255, 255, 255)
SPARK = (250, 190, 70)
RED = (214, 84, 72)

buf = bytearray(W * H * 3)


def _span(y, x0, x1, color):
    """Fill one horizontal run of pixels."""
    if y < 0 or y >= H:
        return
    x0 = max(0, x0)
    x1 = min(W, x1)
    if x1 <= x0:
        return
    start = (y * W + x0) * 3
    buf[start:start + (x1 - x0) * 3] = bytes(color) * (x1 - x0)


def _s(v):
    return int(round(v * SS))


# --------------------------------------------------------------------------
# Shape primitives (coordinates are in final-image space)
# --------------------------------------------------------------------------
def rect(x, y, w, h, color):
    for yy in range(_s(y), _s(y + h)):
        _span(yy, _s(x), _s(x + w), color)


def ellipse(cx, cy, rx, ry, color):
    cx, cy, rx, ry = _s(cx), _s(cy), max(1, _s(rx)), max(1, _s(ry))
    for yy in range(cy - ry, cy + ry + 1):
        t = (yy - cy) / ry
        if abs(t) > 1:
            continue
        dx = int(rx * math.sqrt(1.0 - t * t))
        _span(yy, cx - dx, cx + dx + 1, color)


def rrect(x, y, w, h, r, color):
    x0, y0, x1, y1, r = _s(x), _s(y), _s(x + w), _s(y + h), _s(r)
    for yy in range(y0, y1):
        if yy < y0 + r:
            dy = (y0 + r) - yy
            inset = r - int(math.sqrt(max(0, r * r - dy * dy)))
        elif yy >= y1 - r:
            dy = yy - (y1 - r) + 1
            inset = r - int(math.sqrt(max(0, r * r - dy * dy)))
        else:
            inset = 0
        _span(yy, x0 + inset, x1 - inset, color)


def polygon(points, color):
    pts = [(_s(x), _s(y)) for x, y in points]
    ys = [p[1] for p in pts]
    for yy in range(min(ys), max(ys) + 1):
        nodes = []
        for i in range(len(pts)):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % len(pts)]
            if y1 == y2:
                continue
            if min(y1, y2) <= yy < max(y1, y2):
                nodes.append(int(x1 + (yy - y1) * (x2 - x1) / (y2 - y1)))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            _span(yy, nodes[i], nodes[i + 1] + 1, color)


def thick_line(x1, y1, x2, y2, width, color):
    """A capsule from (x1, y1) to (x2, y2)."""
    ax, ay, bx, by = _s(x1), _s(y1), _s(x2), _s(y2)
    r = max(1, _s(width) // 2)
    dx, dy = bx - ax, by - ay
    length2 = dx * dx + dy * dy or 1
    for yy in range(min(ay, by) - r, max(ay, by) + r + 1):
        if yy < 0 or yy >= H:
            continue
        # Solve for the x-extent of the capsule on this scanline by
        # sampling the distance field across the bounding box.
        row = []
        for xx in range(min(ax, bx) - r, max(ax, bx) + r + 1):
            t = max(0.0, min(1.0, ((xx - ax) * dx + (yy - ay) * dy) / length2))
            px, py = ax + t * dx, ay + t * dy
            if (xx - px) ** 2 + (yy - py) ** 2 <= r * r:
                row.append(xx)
        if row:
            _span(yy, row[0], row[-1] + 1, color)


def polyline(points, width, color):
    for i in range(len(points) - 1):
        thick_line(points[i][0], points[i][1],
                   points[i + 1][0], points[i + 1][1], width, color)
    for x, y in points:
        ellipse(x, y, width / 2, width / 2, color)


def arc(cx, cy, rx, ry, start_deg, end_deg, width, color):
    steps = 40
    pts = []
    for i in range(steps + 1):
        a = math.radians(start_deg + (end_deg - start_deg) * i / steps)
        pts.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
    polyline(pts, width, color)


def steam_curl(cx, cy, height, sway, width, color):
    pts = []
    for i in range(25):
        t = i / 24
        pts.append((cx + sway * math.sin(t * math.pi * 1.6),
                    cy - height * t))
    polyline(pts, width, color)


def sparkle(cx, cy, r, color):
    polygon([(cx, cy - r), (cx + r * 0.28, cy - r * 0.28),
             (cx + r, cy), (cx + r * 0.28, cy + r * 0.28),
             (cx, cy + r), (cx - r * 0.28, cy + r * 0.28),
             (cx - r, cy), (cx - r * 0.28, cy - r * 0.28)], color)


# Outlined variants: a slightly larger INK shape behind the fill gives the
# whole picture a friendly sticker-book look.
def ellipse_o(cx, cy, rx, ry, color, ow=5):
    ellipse(cx, cy, rx + ow, ry + ow, INK)
    ellipse(cx, cy, rx, ry, color)


def rrect_o(x, y, w, h, r, color, ow=5):
    rrect(x - ow, y - ow, w + 2 * ow, h + 2 * ow, r + ow, INK)
    rrect(x, y, w, h, r, color)


def polygon_o(points, color, ow=5):
    cx = sum(p[0] for p in points) / len(points)
    cy = sum(p[1] for p in points) / len(points)
    grown = []
    for x, y in points:
        vx, vy = x - cx, y - cy
        d = math.hypot(vx, vy) or 1
        grown.append((x + vx / d * ow, y + vy / d * ow))
    polygon(grown, INK)
    polygon(points, color)


# --------------------------------------------------------------------------
# Scene
# --------------------------------------------------------------------------
def draw_background():
    for yy in range(H):
        t = yy / H
        color = tuple(int(CREAM_TOP[i] + (CREAM_BOT[i] - CREAM_TOP[i]) * t)
                      for i in range(3))
        _span(yy, 0, W, color)
    # Wall tiles, faint
    tile = (240, 220, 190)
    for gx in range(0, SIZE, 128):
        rect(gx, 0, 3, 824, tile)
    for gy in range(0, 824, 128):
        rect(0, gy, SIZE, 3, tile)
    # Floor with planks
    rect(0, 824, SIZE, SIZE - 824, FLOOR)
    rect(0, 824, SIZE, 6, FLOOR_DARK)
    for gx in range(64, SIZE, 170):
        rect(gx, 830, 4, SIZE - 830, FLOOR_DARK)
    # Bunting across the top
    flag_colors = [RED, SPARK, TEAL, CHEEK, TEAL_LIGHT]
    pts = [(x, 26 + 34 * math.sin(x / SIZE * math.pi)) for x in range(0, SIZE + 1, 32)]
    polyline(pts, 4, INK)
    for i, fx in enumerate(range(56, SIZE - 40, 104)):
        fy = 26 + 34 * math.sin(fx / SIZE * math.pi)
        polygon_o([(fx - 30, fy + 2), (fx + 30, fy + 2), (fx, fy + 62)],
                  flag_colors[i % len(flag_colors)], ow=3)


def draw_oven():
    # Body
    rrect_o(52, 496, 262, 360, 26, TEAL_DARK)
    rrect(52, 496, 262, 58, 26, TEAL)
    rect(52, 528, 262, 26, TEAL)
    # Knobs
    for kx in (104, 183, 262):
        ellipse_o(kx, 525, 17, 17, MINT, ow=4)
        thick_line(kx, 525, kx + 9, 514, 6, INK)
    # Glowing door window
    rrect_o(84, 584, 198, 196, 20, FACE)
    ellipse(183, 692, 78, 66, OVEN_GLOW)
    ellipse(183, 700, 52, 42, OVEN_GLOW_HOT)
    # A little loaf silhouette baking inside
    ellipse(183, 722, 56, 30, CRUST_DARK)
    ellipse(183, 712, 44, 24, CRUST)
    # Handle
    thick_line(84, 566, 282, 566, 13, INK)
    thick_line(84, 566, 282, 566, 7, TRAY)
    # Feet
    rect(78, 856, 30, 26, INK)
    rect(258, 856, 30, 26, INK)
    # Heat shimmer above the oven
    for hx in (116, 183, 250):
        steam_curl(hx, 478, 86, 13, 9, STEAM)


def draw_robot():
    cx = 512
    # Ground shadow
    ellipse(cx, 892, 215, 30, FLOOR_DARK)
    # Legs and shoes
    rrect_o(cx - 108, 800, 56, 72, 18, TEAL_DARK)
    rrect_o(cx + 52, 800, 56, 72, 18, TEAL_DARK)
    ellipse_o(cx - 86, 880, 58, 24, RED)
    ellipse_o(cx + 86, 880, 58, 24, RED)
    # Left arm waving proudly (drawn before the body so it tucks behind)
    thick_line(cx - 150, 600, cx - 238, 470, 52, INK)
    thick_line(cx - 150, 600, cx - 238, 470, 40, TEAL)
    ellipse_o(cx - 248, 452, 34, 34, MINT)
    for ang in (-50, -15, 20):
        a = math.radians(ang - 90)
        thick_line(cx - 248, 452,
                   cx - 248 + 44 * math.cos(a), 452 + 44 * math.sin(a),
                   15, INK)
    # Right arm reaching up to hold the tray
    thick_line(cx + 150, 600, cx + 262, 452, 52, INK)
    thick_line(cx + 150, 600, cx + 262, 452, 40, TEAL)
    ellipse_o(cx + 272, 442, 32, 32, MINT)
    # Body
    rrect_o(cx - 168, 516, 336, 316, 64, TEAL)
    ellipse(cx - 96, 586, 62, 88, TEAL_LIGHT)   # soft highlight
    # Apron: bib, skirt, straps and a pocket
    polygon_o([(cx - 104, 548), (cx + 104, 548),
               (cx + 138, 812), (cx - 138, 812)], APRON)
    polygon([(cx - 104, 548), (cx + 104, 548),
             (cx + 112, 640), (cx - 112, 640)], APRON_SHADE)
    thick_line(cx - 92, 548, cx - 52, 492, 20, INK)
    thick_line(cx - 92, 548, cx - 52, 492, 12, APRON)
    thick_line(cx + 92, 548, cx + 52, 492, 20, INK)
    thick_line(cx + 92, 548, cx + 52, 492, 12, APRON)
    rrect_o(cx - 58, 712, 116, 78, 14, APRON_SHADE, ow=4)
    # Flour handprints and dust on the apron
    for hx, hy in ((cx - 74, 668), (cx + 66, 700)):
        ellipse(hx, hy, 20, 24, FLOUR)
        for dx, dy in ((-20, -24), (-7, -32), (7, -32), (20, -22)):
            ellipse(hx + dx, hy + dy, 7, 12, FLOUR)
    for fx, fy, fr in ((cx - 30, 620, 13), (cx + 96, 612, 10),
                       (cx + 8, 664, 9), (cx - 108, 756, 12),
                       (cx + 112, 776, 9)):
        ellipse(fx, fy, fr, fr * 0.7, FLOUR)
    # A heart stitched on the bib
    ellipse(cx - 17, 592, 19, 17, RED)
    ellipse(cx + 17, 592, 19, 17, RED)
    polygon([(cx - 34, 600), (cx + 34, 600), (cx, 644)], RED)
    # Neck and head
    rect(cx - 34, 486, 68, 44, TEAL_DARK)
    ellipse_o(cx - 168, 392, 26, 40, TEAL_DARK)   # ear knobs
    ellipse_o(cx + 168, 392, 26, 40, TEAL_DARK)
    ellipse(cx - 168, 392, 11, 18, SPARK)
    ellipse(cx + 168, 392, 11, 18, SPARK)
    rrect_o(cx - 168, 244, 336, 268, 84, MINT)
    # Face screen
    rrect_o(cx - 132, 288, 264, 188, 62, FACE, ow=4)
    # Big proud eyes looking up at the loaf
    for ex in (cx - 62, cx + 62):
        ellipse(ex, 366, 30, 38, EYE)
        ellipse(ex + 9, 354, 15, 19, INK)
        ellipse(ex + 14, 346, 6, 8, EYE)
    # Raised happy brows
    arc(cx - 62, 330, 34, 20, 200, 330, 9, EYE)
    arc(cx + 62, 330, 34, 20, 210, 340, 9, EYE)
    # Rosy cheeks and an open grin
    ellipse(cx - 96, 428, 26, 15, CHEEK)
    ellipse(cx + 96, 428, 26, 15, CHEEK)
    arc(cx, 408, 44, 36, 15, 165, 11, EYE)
    # Flour smudge on one cheek of the shell
    ellipse(cx + 128, 478, 24, 13, FLOUR)
    ellipse(cx - 138, 300, 16, 10, FLOUR)
    # Antenna poking out beside the hat
    thick_line(cx - 118, 258, cx - 152, 196, 12, INK)
    ellipse_o(cx - 158, 186, 17, 17, RED, ow=4)


def draw_hat():
    # Chef hat, tilted jauntily to one side: puffy lobes over a slanted band.
    cx, cy = 548, 196
    for dx, dy, r in ((-96, 6, 62), (-34, -34, 76), (40, -38, 80),
                      (104, -2, 60), (0, 14, 72)):
        ellipse_o(cx + dx, cy + dy, r, r * 0.86, HAT)
    for dx, dy, r in ((-70, 26, 30), (66, 30, 28)):
        ellipse(cx + dx, cy + dy, r, r * 0.6, HAT_SHADE)
    polygon_o([(cx - 128, cy + 34), (cx + 132, cy + 8),
               (cx + 126, cy + 72), (cx - 118, cy + 98)], HAT)
    thick_line(cx - 122, cy + 82, cx + 128, cy + 56, 7, HAT_SHADE)


def draw_tray_and_loaf():
    # Tray held high on the right, with the mitten hand visible beneath it
    polygon_o([(612, 452), (962, 452), (922, 492), (652, 492)], TRAY)
    thick_line(628, 460, 946, 460, 7, TRAY_DARK)
    ellipse_o(784, 500, 32, 24, MINT)
    for fx in (766, 784, 802):
        thick_line(fx, 486, fx, 504, 6, INK)
    # The lopsided loaf: one side risen tall, the other slumped over the
    # tray's edge like it is trying to escape.
    ellipse_o(726, 356, 128, 104, CRUST)          # tall risen side
    ellipse(700, 322, 92, 72, CRUST_LIGHT)        # golden top
    ellipse_o(856, 408, 104, 58, CRUST)           # slumped side
    ellipse_o(922, 462, 54, 68, CRUST)            # drooping over the edge
    ellipse(922, 500, 38, 30, CRUST_LIGHT)
    arc(922, 448, 40, 34, 20, 160, 8, CRUST_DARK)  # fold where it bends
    ellipse(668, 300, 46, 30, SCORE)              # pale floury patch
    # Scored slashes across the crust
    for sx, sy in ((664, 330), (726, 302), (788, 322)):
        arc(sx, sy, 40, 22, 200, 335, 13, SCORE)
    arc(852, 396, 44, 20, 205, 330, 11, SCORE)
    # Steam curls rising off the fresh loaf
    steam_curl(676, 238, 104, 16, 11, STEAM)
    steam_curl(762, 224, 122, 18, 12, STEAM)
    steam_curl(852, 316, 84, 13, 10, STEAM)
    # Sparkles of pride
    sparkle(968, 150, 22, SPARK)
    sparkle(934, 268, 20, SPARK)
    sparkle(876, 176, 15, SPARK)


def draw_foreground():
    # Flour sack bottom-right
    polygon_o([(836, 856), (850, 760), (934, 760), (948, 856)], APRON_SHADE)
    ellipse_o(892, 758, 46, 20, FLOUR)
    ellipse(892, 806, 30, 22, CRUST_LIGHT)
    arc(892, 800, 30, 16, 200, 340, 7, CRUST_DARK)
    # Rolling pin on the floor
    thick_line(120, 922, 330, 922, 34, INK)
    thick_line(120, 922, 330, 922, 24, CRUST_LIGHT)
    thick_line(84, 922, 124, 922, 16, INK)
    thick_line(326, 922, 366, 922, 16, INK)
    # Scattered flour
    for fx, fy, fr in ((430, 918, 34), (640, 936, 26), (770, 904, 20),
                       (250, 876, 18)):
        ellipse(fx, fy, fr, fr * 0.32, FLOUR)


def render():
    draw_background()
    draw_oven()
    draw_robot()
    draw_hat()
    draw_tray_and_loaf()
    draw_foreground()


# --------------------------------------------------------------------------
# Downscale + PNG encoding (standard library only)
# --------------------------------------------------------------------------
def downscale():
    out = bytearray(SIZE * SIZE * 3)
    stride = W * 3
    for y in range(SIZE):
        top = (2 * y) * stride
        bot = top + stride
        dst = y * SIZE * 3
        for x in range(SIZE):
            i = top + 6 * x
            j = bot + 6 * x
            o = dst + 3 * x
            out[o] = (buf[i] + buf[i + 3] + buf[j] + buf[j + 3]) >> 2
            out[o + 1] = (buf[i + 1] + buf[i + 4] + buf[j + 1] + buf[j + 4]) >> 2
            out[o + 2] = (buf[i + 2] + buf[i + 5] + buf[j + 2] + buf[j + 5]) >> 2
    return out


def _chunk(tag, data):
    return (struct.pack(">I", len(data)) + tag + data
            + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))


def write_png(path, pixels):
    raw = bytearray()
    row = SIZE * 3
    for y in range(SIZE):
        raw.append(0)  # filter: none
        raw += pixels[y * row:(y + 1) * row]
    png = (b"\x89PNG\r\n\x1a\n"
           + _chunk(b"IHDR", struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0))
           + _chunk(b"IDAT", zlib.compress(bytes(raw), 6))
           + _chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)


def main():
    render()
    pixels = downscale()
    if os.path.isdir("/output"):
        path = "/output/entry.png"
    else:
        path = os.path.join(os.getcwd(), "entry.png")
    write_png(path, pixels)
    print("wrote", path)


if __name__ == "__main__":
    main()
