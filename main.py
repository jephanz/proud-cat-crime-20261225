"""Proud Cat, Obvious Crime Scene - wordless picture, drawn in code.

Candidates considered:
1. Smug grey tabby sitting bolt upright, chin high, eyes serenely
   shut, one paw still resting on the overturned flowerpot; soil,
   shards, a flattened plant and muddy paw prints lead straight to it.
2. Cat beside a spilled coffee cup only - clear, but the mess is small
   and the gag reads weaker at thumbnail size.
3. Cat mid-leap away from the pot - dynamic, yet it looks guilty and
   fleeing rather than proudly pretending nothing happened.
4. Two cats, one pointing at the other - funny, but it splits the
   focal point and muddies the deadpan single-cat joke.
Candidate 1 wins: pride versus obvious evidence in one glance, no
words anywhere, and the muddy hind paw plus cheek smudge confess what
the face denies. Drawn at 2x with Pillow, downscaled to 1024x1024.
"""

import math
import os

from PIL import Image, ImageDraw

S = 2
W = 1024 * S


def sc(v):
    return int(v * S)


def box(x0, y0, x1, y1):
    return [sc(x0), sc(y0), sc(x1), sc(y1)]


def pts(seq):
    return [(sc(x), sc(y)) for x, y in seq]


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def ellipse(d, b, **kw):
    d.ellipse(box(*b), **kw)


def rrect(d, b, r, **kw):
    d.rounded_rectangle(box(*b), radius=sc(r), **kw)


def poly(d, seq, **kw):
    d.polygon(pts(seq), **kw)


def line(d, seq, fill, w=6):
    d.line(pts(seq), fill=fill, width=sc(w), joint="curve")


def circle(d, cx, cy, r, **kw):
    ellipse(d, (cx - r, cy - r, cx + r, cy + r), **kw)


def paw_print(d, cx, cy, r, col, ang=0):
    ellipse(d, (cx - r, cy - r * 0.8, cx + r, cy + r * 0.8), fill=col)
    for dx, dy in ((-1.15, -0.95), (-0.4, -1.3), (0.4, -1.3),
                   (1.15, -0.95)):
        ca, sa = math.cos(ang), math.sin(ang)
        x = cx + (dx * ca - dy * sa) * r
        y = cy + (dx * sa + dy * ca) * r
        circle(d, x, y, r * 0.42, fill=col)


def leaf(d, cx, cy, ln, ang, col):
    ca, sa = math.cos(ang), math.sin(ang)
    tip = (cx + ln * ca, cy + ln * sa)
    side = (cx + ln * 0.45 * ca - ln * 0.3 * sa,
            cy + ln * 0.45 * sa + ln * 0.3 * ca)
    side2 = (cx + ln * 0.45 * ca + ln * 0.3 * sa,
             cy + ln * 0.45 * sa - ln * 0.3 * ca)
    poly(d, [(cx, cy), side, tip, side2], fill=col)
    line(d, [(cx, cy), tip], lerp(col, (30, 70, 40), 0.45), 4)


def draw():
    img = Image.new("RGB", (W, W), (246, 238, 224))
    d = ImageDraw.Draw(img, "RGBA")
    for y in range(sc(700)):
        d.line([(0, y), (W, y)],
               fill=lerp((250, 242, 228), (240, 224, 198), y / sc(700)))
    # floor boards
    poly(d, [(0, 700), (1024, 700), (1024, 1024), (0, 1024)],
         fill=(198, 152, 108))
    for y in (764, 836, 916):
        line(d, [(0, y), (1024, y)], (172, 126, 84), 6)
    for x in range(90, 1024, 210):
        line(d, [(x, 706), (x - 60, 1020)], (182, 136, 92), 5)
    line(d, [(0, 700), (1024, 700)], (226, 204, 172), 16)
    # quiet background: picture frame and a sunny window, kept pale
    rrect(d, (92, 110, 330, 330), 10, fill=(214, 186, 150))
    rrect(d, (112, 130, 310, 310), 6, fill=(238, 228, 206))
    circle(d, 262, 182, 30, fill=(246, 206, 130))
    poly(d, [(112, 310), (196, 222), (262, 310)], fill=(190, 204, 178))
    poly(d, [(210, 310), (272, 244), (310, 310)], fill=(172, 192, 164))
    rrect(d, (724, 84, 946, 420), 90, fill=(255, 250, 238))
    rrect(d, (742, 102, 928, 402), 78, fill=(196, 226, 230))
    line(d, [(835, 106), (835, 398)], (255, 250, 238), 12)
    line(d, [(746, 252), (924, 252)], (255, 250, 238), 12)
    circle(d, 788, 160, 26, fill=(255, 218, 132))
    # rug under the scene
    ellipse(d, (120, 760, 940, 990), fill=(216, 150, 128))
    ellipse(d, (170, 786, 890, 964), fill=(228, 172, 146))
    ellipse(d, (226, 810, 834, 940), fill=(238, 194, 166))

    # the evidence: soil spill, shards, flattened plant
    ellipse(d, (470, 806, 900, 946), fill=(96, 66, 44))
    ellipse(d, (520, 824, 852, 924), fill=(116, 82, 54))
    for cx, cy, r in ((580, 862, 16), (660, 896, 20), (748, 852, 14),
                      (806, 900, 17), (626, 916, 12), (716, 922, 13)):
        circle(d, cx, cy, r, fill=(84, 56, 36))
    for seq in ([(612, 812), (664, 796), (650, 838)],
                [(788, 806), (838, 822), (800, 848)],
                [(540, 896), (588, 884), (574, 922)]):
        poly(d, seq, fill=(204, 116, 78))
    # plant sprawled out of the pot, leaves flattened on the rug
    line(d, [(700, 820), (790, 770), (884, 786)], (84, 140, 84), 11)
    line(d, [(700, 820), (800, 846), (902, 838)], (84, 140, 84), 10)
    line(d, [(700, 820), (772, 738), (850, 716)], (96, 152, 92), 9)
    leaf(d, 884, 786, 86, -0.25, (96, 164, 96))
    leaf(d, 902, 838, 80, 0.15, (82, 148, 88))
    leaf(d, 850, 716, 78, -0.7, (110, 178, 104))
    leaf(d, 800, 760, 64, -1.15, (96, 164, 96))
    leaf(d, 818, 856, 62, 0.75, (88, 156, 92))
    # one brave flower still upright on its bent stem
    line(d, [(700, 820), (742, 700), (728, 626)], (84, 140, 84), 9)
    for a in range(6):
        ang = a * math.pi / 3
        circle(d, 728 + 34 * math.cos(ang), 600 + 34 * math.sin(ang),
               27, fill=(244, 150, 168))
    circle(d, 728, 600, 24, fill=(252, 208, 96))

    # overturned terracotta pot on its side, mouth toward the plant
    poly(d, [(452, 726), (700, 772), (700, 900), (452, 930)],
         fill=(204, 116, 78))
    poly(d, [(452, 726), (700, 772), (700, 818), (452, 786)],
         fill=(222, 140, 96))
    ellipse(d, (668, 762, 734, 910), fill=(176, 92, 58))
    ellipse(d, (684, 782, 722, 890), fill=(96, 66, 44))
    ellipse(d, (420, 712, 486, 944), fill=(222, 140, 96))
    ellipse(d, (438, 736, 472, 920), fill=(190, 104, 66))
    line(d, [(500, 800), (560, 872), (612, 824)], (160, 82, 50), 7)

    # muddy paw prints marching from the soil to the cat
    paw_print(d, 540, 952, 17, (96, 66, 44), 0.4)
    paw_print(d, 462, 916, 17, (96, 66, 44), -0.3)
    paw_print(d, 404, 962, 17, (110, 78, 50), 0.3)

    # THE CAT: bolt upright, chest out, tail curled neatly round
    grey, dark, cream = (150, 156, 168), (104, 110, 124), (240, 240, 238)
    d.arc(box(150, 700, 560, 960), 300, 130, fill=grey, width=sc(56))
    d.arc(box(150, 700, 560, 960), 330, 60, fill=dark, width=sc(20))
    poly(d, [(238, 918), (252, 640), (318, 540), (452, 540),
             (512, 640), (526, 918)], fill=grey)
    ellipse(d, (300, 612, 466, 920), fill=cream)
    for i in range(4):  # tabby stripes on the flanks
        y = 640 + i * 66
        line(d, [(262, y), (318, y + 22)], dark, 13)
        line(d, [(502, y), (446, y + 22)], dark, 13)
    # front legs straight as pillars, paws side by side
    rrect(d, (318, 716, 372, 916), 24, fill=grey)
    rrect(d, (394, 716, 448, 916), 24, fill=grey)
    ellipse(d, (306, 886, 384, 932), fill=cream)
    ellipse(d, (382, 886, 460, 932), fill=cream)
    for x in (332, 358, 408, 434):
        line(d, [(x, 902), (x, 922)], (196, 196, 196), 5)
    # hind paw, muddy, giving the game away
    ellipse(d, (470, 884, 566, 934), fill=grey)
    paw_print(d, 522, 908, 13, (96, 66, 44), 0.2)
    # one front paw raised and resting possessively on the pot rim
    line(d, [(478, 668), (548, 762)], grey, 52)
    ellipse(d, (512, 736, 588, 796), fill=cream)
    for x in (534, 556):
        line(d, [(x, 754), (x, 778)], (196, 196, 196), 5)

    # head held high: ears up, eyes shut in serene innocence
    poly(d, [(262, 392), (246, 212), (382, 300)], fill=grey)
    poly(d, [(502, 392), (518, 212), (382, 300)], fill=grey)
    poly(d, [(282, 362), (274, 256), (354, 310)], fill=(244, 190, 196))
    poly(d, [(482, 362), (490, 256), (410, 310)], fill=(244, 190, 196))
    ellipse(d, (232, 282, 532, 586), fill=grey)
    for i, dx in enumerate((-52, 0, 52)):  # forehead stripes
        line(d, [(382 + dx, 300), (382 + dx, 352)], dark, 13)
    ellipse(d, (292, 430, 472, 576), fill=cream)
    # closed, smug, upward-curving eyes
    d.arc(box(282, 386, 356, 452), 200, 340, fill=(58, 60, 70),
          width=sc(11))
    d.arc(box(408, 386, 482, 452), 200, 340, fill=(58, 60, 70),
          width=sc(11))
    # raised brows of total innocence
    d.arc(box(286, 356, 352, 404), 210, 330, fill=dark, width=sc(8))
    d.arc(box(412, 356, 478, 404), 210, 330, fill=dark, width=sc(8))
    poly(d, [(362, 462), (402, 462), (382, 486)], fill=(232, 128, 140))
    d.arc(box(340, 476, 384, 522), 20, 130, fill=(90, 84, 88),
          width=sc(8))
    d.arc(box(380, 476, 424, 522), 50, 160, fill=(90, 84, 88),
          width=sc(8))
    for sgn in (-1, 1):  # whiskers, immaculate
        for dy in (-14, 6, 26):
            line(d, [(382 + sgn * 52, 478 + dy // 2),
                     (382 + sgn * 196, 462 + dy)],
                 (252, 252, 250), 5)
    ellipse(d, (258, 468, 322, 508), fill=(244, 170, 160, 130))
    ellipse(d, (442, 468, 506, 508), fill=(244, 170, 160, 130))
    # a single soil smudge on the cheek - the only confession
    circle(d, 478, 520, 13, fill=(110, 78, 50))
    circle(d, 494, 534, 8, fill=(96, 66, 44))

    return img.resize((1024, 1024), Image.LANCZOS)


def main() -> None:
    os.makedirs("/output", exist_ok=True)
    img = draw()
    img.save("/output/entry.png", optimize=True)
    size = os.path.getsize("/output/entry.png")
    assert img.size == (1024, 1024) and size <= 1024 * 1024, size
    print(f"entry.png {img.size} {size} bytes")


if __name__ == "__main__":
    main()
