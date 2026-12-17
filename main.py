#!/usr/bin/env python3
"""One Image: A Friendly Robot Trying to Bake Bread.

Deterministic Pillow illustration, rendered at 2x and downscaled to
1024x1024. No randomness: every mark is placed by hand, so repeated
runs produce byte-identical PNGs.
"""

import math
import os

from PIL import Image, ImageDraw, ImageFilter

SS = 2                 # supersampling factor
SIZE = 1024            # final size
W = SIZE * SS          # working canvas

# ---- palette -------------------------------------------------------------
INK = (74, 44, 36)          # warm brown outline
TEAL = (47, 178, 166)
TEAL_DARK = (23, 128, 120)
TEAL_LIGHT = (126, 216, 205)
CREAM = (255, 246, 229)
CREAM_SHADE = (243, 222, 190)
FACE = (38, 50, 77)         # dark robot face screen
GLOW = (174, 240, 232)
ORANGE = (255, 138, 61)
CORAL = (255, 154, 138)
BREAD = (231, 154, 60)
BREAD_DARK = (184, 94, 30)
BREAD_LIGHT = (255, 196, 107)
FLOUR = (255, 252, 245)
GOLD = (255, 190, 64)


def s(v):
    return v * SS


def box(x0, y0, x1, y1):
    return [s(x0), s(y0), s(x1), s(y1)]


def pts(coords):
    return [(s(x), s(y)) for x, y in coords]


def smooth(coords, rounds=3):
    """Chaikin corner-cutting for blobby hand-drawn shapes."""
    p = [(float(x), float(y)) for x, y in coords]
    for _ in range(rounds):
        q = []
        for i in range(len(p)):
            a = p[i]
            b = p[(i + 1) % len(p)]
            q.append((a[0] * 0.75 + b[0] * 0.25, a[1] * 0.75 + b[1] * 0.25))
            q.append((a[0] * 0.25 + b[0] * 0.75, a[1] * 0.25 + b[1] * 0.75))
        p = q
    return p


def blob(d, coords, fill, outline=INK, width=7, rounds=3):
    p = pts(smooth(coords, rounds))
    d.polygon(p, fill=fill)
    if outline:
        d.line(p + [p[0]], fill=outline, width=s(width), joint="curve")


def ell(d, x0, y0, x1, y1, fill, outline=INK, width=7):
    d.ellipse(box(x0, y0, x1, y1), fill=fill,
              outline=outline, width=s(width) if outline else 1)


def rrect(d, x0, y0, x1, y1, r, fill, outline=INK, width=7):
    d.rounded_rectangle(box(x0, y0, x1, y1), radius=s(r), fill=fill,
                        outline=outline, width=s(width) if outline else 1)


def thick_line(d, coords, fill, width, outline=None, outline_extra=7):
    p = pts(coords)
    if outline:
        d.line(p, fill=outline, width=s(width + outline_extra), joint="curve")
        for x, y in (p[0], p[-1]):
            r = s(width + outline_extra) / 2
            d.ellipse([x - r, y - r, x + r, y + r], fill=outline)
    d.line(p, fill=fill, width=s(width), joint="curve")
    for x, y in (p[0], p[-1]):
        r = s(width) / 2
        d.ellipse([x - r, y - r, x + r, y + r], fill=fill)


def arc(d, x0, y0, x1, y1, start, end, fill, width):
    d.arc(box(x0, y0, x1, y1), start, end, fill=fill, width=s(width))


def star(d, cx, cy, r, fill=GOLD):
    p = []
    for i in range(8):
        ang = math.pi / 4 * i - math.pi / 2
        rad = r if i % 2 == 0 else r * 0.34
        p.append((cx + rad * math.cos(ang), cy + rad * math.sin(ang)))
    d.polygon(pts(p), fill=fill)


def flour_splat(d, cx, cy, r, fill=FLOUR, alpha=None):
    """Flour splodge: a cluster of overlapping soft circles + specks."""
    blobs = [(0, 0, 0.78), (-0.55, 0.18, 0.5), (0.55, 0.12, 0.54),
             (-0.28, -0.42, 0.46), (0.34, -0.38, 0.42), (0.05, 0.45, 0.5)]
    if alpha is not None:
        layer = Image.new("RGBA", (W, W), (0, 0, 0, 0))
        ld = ImageDraw.Draw(layer)
        for dx, dy, dr in blobs:
            ld.ellipse(box(cx + dx * r - dr * r, cy + dy * r - dr * r,
                           cx + dx * r + dr * r, cy + dy * r + dr * r),
                       fill=fill + (alpha,))
        return layer
    for dx, dy, dr in blobs:
        d.ellipse(box(cx + dx * r - dr * r, cy + dy * r - dr * r,
                      cx + dx * r + dr * r, cy + dy * r + dr * r), fill=fill)
    for dx, dy, dr in ((1.3, 0.35, 0.16), (-1.25, -0.3, 0.14),
                       (0.55, -1.1, 0.12), (-0.65, 1.0, 0.15)):
        d.ellipse(box(cx + dx * r - dr * r, cy + dy * r - dr * r,
                      cx + dx * r + dr * r, cy + dy * r + dr * r), fill=fill)
    return None


def soft_shadow(img, x0, y0, x1, y1, alpha=90, blur=18):
    layer = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    ld.ellipse(box(x0, y0, x1, y1), fill=(90, 45, 25, alpha))
    img.alpha_composite(layer.filter(ImageFilter.GaussianBlur(s(blur))))


def background(img, d):
    # warm vertical gradient
    top, bottom = (255, 233, 196), (255, 199, 143)
    for y in range(W):
        t = y / W
        d.line([(0, y), (W, y)],
               fill=tuple(int(top[i] + (bottom[i] - top[i]) * t)
                          for i in range(3)))
    # big kitchen arch behind the robot
    arch = [(212, 880), (212, 330)] + \
           [(512 + 300 * math.cos(math.radians(a)),
             330 - 250 * math.sin(math.radians(a)))
            for a in range(180, -1, -10)] + [(812, 880)]
    d.polygon(pts(arch), fill=(255, 243, 214))
    d.line(pts(arch), fill=(240, 183, 120), width=s(10), joint="curve")
    # faint wall tiles inside the arch
    for y in range(300, 860, 92):
        d.line(pts([(238, y), (786, y)]), fill=(250, 226, 188), width=s(4))
    for x in range(330, 760, 108):
        d.line(pts([(x, 150), (x, 870)]), fill=(250, 226, 188), width=s(4))
    # floor
    d.rectangle(box(0, 890, 1024, 1024), fill=(201, 123, 74))
    d.line(pts([(0, 890), (1024, 890)]), fill=(168, 92, 52), width=s(8))
    for x in range(-200, 1200, 170):
        d.line(pts([(x, 1024), (x + 90, 890)]), fill=(186, 108, 62),
               width=s(6))
    d.line(pts([(0, 962), (1024, 962)]), fill=(186, 108, 62), width=s(6))
    # bunting in the top corners
    for side in (-1, 1):
        x0 = 512 + side * 512
        rope = [(x0, 6), (512 + side * 330, 74), (512 + side * 185, 44)]
        thick_line(d, rope, (168, 92, 52), 5)
        cols = [TEAL, ORANGE, CORAL, GOLD, TEAL_LIGHT]
        for i in range(5):
            t = 0.12 + i * 0.19
            # point on the quadratic rope
            ax, ay = rope[0]
            bx, by = rope[1]
            cx, cy = rope[2]
            px = (1 - t) ** 2 * ax + 2 * (1 - t) * t * bx + t ** 2 * cx
            py = (1 - t) ** 2 * ay + 2 * (1 - t) * t * by + t ** 2 * cy
            d.polygon(pts([(px - 26, py), (px + 26, py), (px, py + 52)]),
                      fill=cols[i])
    # little shelf with jars, left; hanging pan, right (kept to the edges)
    rrect(d, 44, 402, 196, 420, 8, (168, 92, 52), outline=None)
    for jx, jc, jh in ((62, TEAL_LIGHT, 62), (112, CORAL, 80),
                       (156, GOLD, 54)):
        rrect(d, jx, 402 - jh, jx + 34, 402, 9, jc, width=5)
        rrect(d, jx + 4, 402 - jh - 12, jx + 30, 402 - jh + 2, 6,
              CREAM, width=5)
    thick_line(d, [(905, 250), (905, 300)], INK, 9)
    ell(d, 838, 298, 972, 432, (120, 130, 145), width=7)
    ell(d, 862, 322, 948, 408, (154, 166, 180), outline=None)
    ell(d, 884, 344, 926, 386, (120, 130, 145), outline=None)
    # rug
    ell(d, 232, 912, 792, 1004, (244, 170, 110), outline=(214, 132, 78),
        width=6)
    ell(d, 300, 928, 724, 988, (250, 190, 130), outline=None)


def robot(img, d):
    soft_shadow(img, 300, 928, 730, 986, alpha=110, blur=16)

    # ---- legs and big proud shoes (one stepping forward) ----
    thick_line(d, [(445, 848), (438, 916)], TEAL_DARK, 46, outline=INK)
    thick_line(d, [(585, 848), (602, 912)], TEAL_DARK, 46, outline=INK)
    rrect(d, 356, 902, 514, 956, 26, ORANGE, width=8)     # back shoe
    rrect(d, 530, 910, 720, 970, 28, ORANGE, width=8)     # forward shoe
    d.line(pts([(362, 938), (508, 938)]), fill=(214, 96, 32), width=s(7))
    d.line(pts([(536, 950), (714, 950)]), fill=(214, 96, 32), width=s(7))
    ell(d, 384, 910, 466, 930, (255, 171, 102), outline=None)
    ell(d, 562, 918, 656, 940, (255, 171, 102), outline=None)
    flour_splat(d, 648, 934, 24)                          # floury toe
    flour_splat(d, 424, 922, 16)

    # ---- body: teal barrel chest, cream apron ----
    blob(d, [(392, 548), (632, 548), (672, 660), (660, 856),
             (600, 892), (424, 892), (364, 856), (352, 660)],
         TEAL, width=9, rounds=2)
    blob(d, [(430, 640), (594, 640), (626, 838), (580, 872),
             (444, 872), (398, 838)], CREAM, width=7, rounds=2)
    # apron pocket + heart badge (fully below the tray)
    rrect(d, 468, 796, 556, 856, 14, CREAM_SHADE, width=6)
    heart = [(512, 842), (490, 820), (490, 804), (503, 797), (512, 806),
             (521, 797), (534, 804), (534, 820)]
    d.polygon(pts(smooth(heart, 2)), fill=CORAL)
    # chest light peeking above the apron
    ell(d, 488, 566, 536, 614, GOLD, width=6)
    ell(d, 500, 576, 522, 598, (255, 224, 150), outline=None)
    flour_splat(d, 612, 824, 24)                          # on the apron
    flour_splat(d, 628, 776, 16)
    
    # flour handprint pressed into the apron
    layer = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    ld.ellipse(box(424, 818, 462, 854), fill=FLOUR + (235,))
    for fx, fy, fr in ((420, 804, 8), (436, 798, 9), (452, 800, 8),
                       (466, 808, 7), (412, 828, 7)):
        ld.ellipse(box(fx - fr, fy - fr - 8, fx + fr, fy + fr + 8),
                   fill=FLOUR + (235,))
    img.alpha_composite(layer)

    # ---- arms reaching wide out and up to the tray ----
    thick_line(d, [(392, 606), (262, 688), (284, 722)], TEAL, 52,
               outline=INK)
    thick_line(d, [(632, 606), (762, 684), (742, 718)], TEAL, 52,
               outline=INK)
    ell(d, 368, 578, 424, 634, TEAL_DARK, width=7)        # shoulder joints
    ell(d, 600, 578, 656, 634, TEAL_DARK, width=7)
    flour_splat(d, 292, 648, 19)
    flour_splat(d, 732, 642, 16)

    # ---- neck + bow tie ----
    rrect(d, 478, 516, 546, 566, 12, TEAL_DARK, width=7)
    d.polygon(pts([(512, 548), (462, 526), (462, 570)]), fill=ORANGE)
    d.polygon(pts([(512, 548), (562, 526), (562, 570)]), fill=ORANGE)
    d.line(pts([(512, 548), (462, 526), (462, 570), (512, 548)]),
           fill=INK, width=s(6), joint="curve")
    d.line(pts([(512, 548), (562, 526), (562, 570), (512, 548)]),
           fill=INK, width=s(6), joint="curve")
    ell(d, 498, 534, 526, 562, (214, 96, 32), width=6)

    # ---- ears / side knobs ----
    ell(d, 286, 368, 352, 452, TEAL, width=8)
    ell(d, 672, 368, 738, 452, TEAL, width=8)
    ell(d, 306, 388, 332, 432, ORANGE, width=6)
    ell(d, 692, 388, 718, 432, ORANGE, width=6)

    # ---- head: cream shell, dark glowing face ----
    rrect(d, 326, 228, 698, 540, 96, CREAM, width=9)
    ell(d, 356, 248, 520, 330, (255, 252, 240), outline=None)  # sheen
    rrect(d, 366, 282, 658, 502, 76, FACE, width=8)
    # short raised brow dashes
    thick_line(d, [(420, 330), (472, 318)], GLOW, 11)
    thick_line(d, [(552, 318), (604, 330)], GLOW, 11)
    # eyes squeezed shut with pride (happy upward arcs)
    arc(d, 404, 344, 490, 420, 195, 345, GLOW, 17)
    arc(d, 534, 344, 620, 420, 195, 345, GLOW, 17)
    # rosy cheeks
    ell(d, 392, 420, 452, 458, CORAL, outline=None)
    ell(d, 572, 420, 632, 458, CORAL, outline=None)
    # wide proud grin: glowing smile curve with a little tongue
    arc(d, 452, 398, 572, 500, 18, 162, GLOW, 15)
    ell(d, 492, 450, 532, 476, CORAL, outline=None)
    arc(d, 452, 398, 572, 500, 55, 125, GLOW, 15)
    # flour on the face: forehead splat + a dab on the nose
    flour_splat(d, 618, 312, 24)
    flour_splat(d, 512, 414, 13)
    flour_splat(d, 386, 486, 16)

    # ---- antenna peeking out beside the hat ----
    thick_line(d, [(664, 258), (712, 196)], TEAL_DARK, 14, outline=INK,
               outline_extra=6)
    ell(d, 688, 158, 738, 208, ORANGE, width=7)
    ell(d, 700, 168, 720, 188, (255, 196, 140), outline=None)

    # ---- chef hat, tilted with pride ----
    blob(d, [(368, 252), (340, 196), (372, 138), (438, 104), (512, 118),
             (580, 92), (650, 128), (684, 190), (664, 252), (580, 272),
             (440, 272)], FLOUR, width=9, rounds=3)
    # soft shading tucked under the puffs
    ell(d, 398, 196, 492, 240, (248, 234, 210), outline=None)
    ell(d, 548, 182, 644, 228, (248, 234, 210), outline=None)
    # hat band (slightly askew)
    band = [(366, 238), (662, 222), (666, 282), (370, 298)]
    d.polygon(pts(band), fill=(255, 250, 238))
    d.line(pts(band + [band[0]]), fill=INK, width=s(8), joint="curve")
    for bx in (440, 512, 584):
        d.line(pts([(bx, 232 - (bx - 366) * 0.05),
                    (bx + 3, 290 - (bx - 366) * 0.05)]),
               fill=CREAM_SHADE, width=s(9))
    flour_splat(d, 452, 168, 20, fill=(243, 222, 190))    # dusty patch
    flour_splat(d, 606, 196, 15, fill=(243, 222, 190))


def tray_and_bread(img, d):

    # tray back rim (the loaf sits in front of it)
    ell(d, 252, 688, 772, 764, (196, 205, 216), width=9)
    ell(d, 282, 698, 742, 750, (226, 233, 242), outline=None)

    # ---- the lopsided loaf: tall proud dome, collapsed sagging side ----
    loaf = [(326, 716), (312, 646), (340, 588), (412, 552), (492, 546),
            (560, 572), (622, 606), (682, 632), (718, 664), (724, 706),
            (690, 728), (560, 734), (420, 734), (348, 728)]
    blob(d, loaf, BREAD, width=9, rounds=3)
    # golden crown highlight on the tall side
    crown = [(356, 606), (410, 566), (482, 560), (536, 582), (492, 606),
             (414, 612), (370, 622)]
    d.polygon(pts(smooth(crown, 2)), fill=BREAD_LIGHT)
    # darker baked base band
    base = [(332, 688), (480, 704), (660, 700), (716, 700), (700, 726),
            (560, 732), (420, 732), (350, 724)]
    d.polygon(pts(smooth(base, 2)), fill=BREAD_DARK)
    # scoring slashes marching down the slope
    for sx, sy in ((400, 594), (468, 582), (532, 596)):
        leaf = [(sx - 36, sy + 14), (sx - 8, sy - 12), (sx + 36, sy - 16),
                (sx + 10, sy + 10)]
        d.polygon(pts(smooth(leaf, 2)), fill=(255, 240, 205))
    # wrinkles where the right side gave up
    arc(d, 596, 606, 676, 664, 20, 150, BREAD_DARK, 8)
    arc(d, 622, 636, 700, 692, 20, 150, BREAD_DARK, 8)
    # a sad little air hole + flour dusting on the collapsed side
    ell(d, 600, 650, 636, 676, BREAD_DARK, outline=None)
    ell(d, 610, 656, 628, 668, (140, 66, 20), outline=None)
    flour_splat(d, 676, 648, 20)
    flour_splat(d, 420, 562, 15)

    # tray front band, drawn over the loaf base
    d.pieslice(box(252, 688, 772, 764), 8, 172, fill=(210, 220, 232))
    arc(d, 252, 688, 772, 764, 8, 172, INK, 9)
    arc(d, 292, 700, 732, 756, 25, 155, (238, 244, 250), 10)

    # the collapsed flap drooping right over the tray edge
    flap = [(596, 638), (666, 646), (706, 698), (702, 762), (668, 798),
            (628, 788), (606, 732), (592, 682)]
    blob(d, flap, BREAD, width=8, rounds=3)
    arc(d, 622, 716, 686, 772, 30, 160, BREAD_DARK, 7)
    arc(d, 612, 676, 676, 722, 25, 155, BREAD_DARK, 7)
    flour_splat(d, 656, 734, 15)
    # one brave sesame seed sliding off the droop
    ell(d, 678, 792, 702, 808, (255, 238, 200), width=4)

    # mitten hands gripping the tray rim
    ell(d, 238, 694, 320, 754, CREAM, width=8)
    ell(d, 704, 694, 786, 754, CREAM, width=8)
    arc(d, 260, 706, 300, 744, 300, 140, CREAM_SHADE, 7)
    arc(d, 724, 706, 764, 744, 40, 240, CREAM_SHADE, 7)
    flour_splat(d, 280, 720, 16)
    flour_splat(d, 746, 720, 14)


def foreground(img, d):
    # drifting flour puffs + sparkles of pride
    for cx, cy, r in ((168, 300, 30), (856, 640, 34), (140, 620, 24),
                      (880, 180, 26), (196, 800, 22), (836, 820, 24)):
        flour_splat(d, cx, cy, r)
    for cx, cy, r in ((238, 190, 26), (806, 300, 22), (176, 476, 20),
                      (862, 520, 26), (292, 842, 18), (756, 858, 18)):
        star(d, cx, cy, r)
    # flour footprints trailing in
    for cx, cy, r in ((296, 958, 19), (224, 982, 15), (752, 978, 17)):
        flour_splat(d, cx, cy, r)


def render():
    img = Image.new("RGBA", (W, W), (255, 233, 196, 255))
    d = ImageDraw.Draw(img)
    background(img, d)
    robot(img, d)
    tray_and_bread(img, d)
    foreground(img, d)
    return img.convert("RGB").resize((SIZE, SIZE), Image.LANCZOS)


def main():
    out = os.environ.get("ENTRY_OUTPUT", "/output/entry.png")
    img = render()
    parent = os.path.dirname(os.path.abspath(out))
    os.makedirs(parent, exist_ok=True)
    img.save(out, "PNG")
    local = os.path.join(os.getcwd(), "entry.png")
    if os.path.abspath(local) != os.path.abspath(out):
        img.save(local, "PNG")


if __name__ == "__main__":
    main()
