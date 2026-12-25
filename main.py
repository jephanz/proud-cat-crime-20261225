"""Proud Cat Crime Scene - wordless deadpan joke, no text anywhere.

Composition candidates considered:
 1. Cat mid-pounce knocking the pot over - rejected, the brief is the
    aftermath and the cat's shameless pride, not the action.
 2. Wide room with tiny cat and tiny pot - rejected, the gag must read in
    one glance at thumbnail size for blind judging.
 3. Big tabby sitting bolt upright centre-frame, chin high, eyes shut in
    smug satisfaction, one paw still resting on the overturned pot, soil
    spill and muddy paw prints leading straight to the culprit - CHOSEN.
    Silhouette, expression and evidence all read instantly; zero text.
 4. Cat hiding behind a curtain with only tail showing - cute, but the
    proud face is the punchline and would be lost.

Pure standard library: scanline rasterizer on a 1024x1024 buffer plus a
zlib/struct PNG encoder. No Pillow, no fonts, no network. Deterministic.
"""

import math
import os
import random
import struct
import zlib

SIZE = 1024


def blend_toward(a, b, t):
    return tuple(round(a[i] * (1 - t) + b[i] * t) for i in range(3))


class Raster:
    """Tiny software rasterizer: rows of RGB bytes, span-based fills."""

    def __init__(self):
        self.buf = bytearray(SIZE * SIZE * 3)

    def hline(self, y, xa, xb, rgb, alpha=1.0):
        if not (0 <= y < SIZE):
            return
        xa, xb = max(0, int(xa)), min(SIZE, int(xb))
        if xb <= xa:
            return
        start = (y * SIZE + xa) * 3
        end = start + (xb - xa) * 3
        if alpha >= 0.999:
            self.buf[start:end] = bytes(rgb) * (xb - xa)
            return
        keep = 1.0 - alpha
        for i in range(start, end, 3):
            self.buf[i] = int(self.buf[i] * keep + rgb[0] * alpha)
            self.buf[i + 1] = int(self.buf[i + 1] * keep + rgb[1] * alpha)
            self.buf[i + 2] = int(self.buf[i + 2] * keep + rgb[2] * alpha)

    def box(self, xa, ya, xb, yb, rgb, alpha=1.0):
        for y in range(int(ya), int(yb)):
            self.hline(y, xa, xb, rgb, alpha)

    def grad(self, xa, ya, xb, yb, upper, lower):
        rows = max(1, int(yb) - int(ya))
        for n, y in enumerate(range(int(ya), int(yb))):
            self.hline(y, xa, xb, blend_toward(upper, lower, n / rows))

    def ell(self, cx, cy, rx, ry, rgb, alpha=1.0):
        for y in range(int(cy - ry), int(cy + ry) + 1):
            f = (y - cy) / ry
            if -1.0 <= f <= 1.0:
                dx = rx * math.sqrt(1.0 - f * f)
                self.hline(y, cx - dx, cx + dx, rgb, alpha)

    def rell(self, cx, cy, rx, ry, degrees, rgb, alpha=1.0):
        """Ellipse rotated by `degrees`; tested pixel by pixel in its bbox."""
        rad = math.radians(degrees)
        co, si = math.cos(rad), math.sin(rad)
        reach = int(max(rx, ry)) + 2
        keep = 1.0 - alpha
        for y in range(int(cy - reach), int(cy + reach) + 1):
            if not (0 <= y < SIZE):
                continue
            for x in range(int(cx - reach), int(cx + reach) + 1):
                if not (0 <= x < SIZE):
                    continue
                dx, dy = x - cx, y - cy
                u = (dx * co + dy * si) / rx
                v = (dy * co - dx * si) / ry
                if u * u + v * v <= 1.0:
                    i = (y * SIZE + x) * 3
                    if alpha >= 0.999:
                        self.buf[i:i + 3] = bytes(rgb)
                    else:
                        self.buf[i] = int(self.buf[i] * keep + rgb[0] * alpha)
                        self.buf[i + 1] = int(self.buf[i + 1] * keep
                                              + rgb[1] * alpha)
                        self.buf[i + 2] = int(self.buf[i + 2] * keep
                                              + rgb[2] * alpha)

    def rbox(self, xa, ya, xb, yb, corner, rgb, alpha=1.0):
        corner = min(corner, (xb - xa) / 2, (yb - ya) / 2)
        for y in range(int(ya), int(yb)):
            inset = 0.0
            if y < ya + corner:
                d = (ya + corner - y) / corner
                inset = corner - corner * math.sqrt(max(0.0, 1 - d * d))
            elif y > yb - corner:
                d = (y - yb + corner) / corner
                inset = corner - corner * math.sqrt(max(0.0, 1 - d * d))
            self.hline(y, xa + inset, xb - inset, rgb, alpha)

    def poly(self, points, rgb, alpha=1.0):
        top = int(min(p[1] for p in points))
        bottom = int(max(p[1] for p in points))
        count = len(points)
        for y in range(top, bottom + 1):
            crossings = []
            for i in range(count):
                x1, y1 = points[i]
                x2, y2 = points[(i + 1) % count]
                if (y1 <= y < y2) or (y2 <= y < y1):
                    crossings.append(x1 + (y - y1) / (y2 - y1) * (x2 - x1))
            crossings.sort()
            for i in range(0, len(crossings) - 1, 2):
                self.hline(y, crossings[i], crossings[i + 1], rgb, alpha)

    def dot(self, cx, cy, r, rgb, alpha=1.0):
        self.ell(cx, cy, r, r, rgb, alpha)

    def stroke(self, xa, ya, xb, yb, width, rgb, alpha=1.0):
        length = math.hypot(xb - xa, yb - ya)
        stamps = max(1, int(length / max(1.0, width * 0.35)))
        for i in range(stamps + 1):
            t = i / stamps
            self.dot(xa + (xb - xa) * t, ya + (yb - ya) * t, width / 2,
                     rgb, alpha)

    def curve(self, points, width, rgb, alpha=1.0):
        for i in range(len(points) - 1):
            self.stroke(points[i][0], points[i][1], points[i + 1][0],
                        points[i + 1][1], width, rgb, alpha)

    def arc(self, cx, cy, rx, ry, start, stop, width, rgb, alpha=1.0):
        steps = max(8, int(abs(stop - start) * max(rx, ry) / 6))
        prev = None
        for i in range(steps + 1):
            ang = start + (stop - start) * i / steps
            point = (cx + rx * math.cos(ang), cy + ry * math.sin(ang))
            if prev is not None:
                self.stroke(prev[0], prev[1], point[0], point[1], width,
                            rgb, alpha)
            prev = point

    def write_png(self, destination):
        scanlines = bytearray()
        row_bytes = SIZE * 3
        for y in range(SIZE):
            scanlines.append(0)
            scanlines.extend(self.buf[y * row_bytes:(y + 1) * row_bytes])
        payload = zlib.compress(bytes(scanlines), 6)

        def frame(tag, data):
            return (struct.pack(">I", len(data)) + tag + data
                    + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

        image = (b"\x89PNG\r\n\x1a\n"
                 + frame(b"IHDR",
                         struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0))
                 + frame(b"IDAT", payload)
                 + frame(b"IEND", b""))
        assert len(image) <= 1048576, "PNG too large: %d" % len(image)
        with open(destination, "wb") as handle:
            handle.write(image)


def muddy_print(r, cx, cy, scale, degrees, rgb, alpha):
    rad = math.radians(degrees)
    co, si = math.cos(rad), math.sin(rad)

    def toe(dx, dy, rx, ry):
        r.rell(cx + dx * co - dy * si, cy + dx * si + dy * co,
               rx, ry, degrees, rgb, alpha)

    toe(0, 8 * scale, 15 * scale, 12 * scale)
    for dx, dy in ((-17, -6), (-6, -14), (6, -14), (17, -6)):
        toe(dx * scale, dy * scale, 6 * scale, 8 * scale)


def leaf(r, cx, cy, length, degrees, rgb):
    r.rell(cx, cy, length, length * 0.34, degrees, rgb)
    rad = math.radians(degrees)
    r.stroke(cx - length * 0.85 * math.cos(rad),
             cy - length * 0.85 * math.sin(rad),
             cx + length * 0.85 * math.cos(rad),
             cy + length * 0.85 * math.sin(rad),
             3.5, blend_toward(rgb, (255, 255, 255), 0.35))


def scene():
    rng = random.Random(777)
    r = Raster()

    # ---- quiet room: sage wall, warm floor, oval rug ----------------------
    r.grad(0, 0, SIZE, 700, (214, 226, 204), (196, 214, 186))
    r.grad(0, 700, SIZE, SIZE, (196, 154, 108), (164, 120, 80))
    r.box(0, 692, SIZE, 706, (176, 132, 92))
    for x in range(-80, SIZE + 80, 170):
        r.stroke(x, 706, x - 46, SIZE, 3, (146, 106, 70), 0.5)
    r.ell(512, 856, 452, 138, (222, 196, 158))               # rug
    r.ell(512, 856, 452, 138, (0, 0, 0), 0.0)
    r.arc(512, 856, 420, 118, 0, 2 * math.pi, 7, (196, 160, 118))
    r.arc(512, 856, 372, 96, 0, 2 * math.pi, 5, (204, 172, 128))
    # picture frame + window light patch for a lived-in wall
    r.rbox(96, 110, 300, 300, 10, (150, 112, 76))
    r.box(116, 130, 280, 280, (238, 240, 226))
    r.ell(198, 196, 44, 44, (246, 206, 110))                 # simple sun print
    r.poly([(116, 280), (180, 214), (236, 280)], (140, 178, 130))
    r.poly([(196, 280), (248, 226), (280, 280)], (116, 160, 112))
    r.poly([(700, 0), (1024, 0), (1024, 560), (820, 700)], (255, 248, 214),
           0.20)                                             # sunlight wash

    # ---- the evidence: soil spill, shards, flattened plant ----------------
    soil = (92, 64, 44)
    soil_d = (70, 47, 32)
    r.ell(700, 884, 250, 62, soil, 0.92)
    r.ell(612, 866, 150, 44, soil_d, 0.9)
    r.ell(806, 902, 150, 40, soil, 0.9)
    for _ in range(130):                                     # soil crumbs
        x = rng.gauss(700, 170)
        y = rng.gauss(884, 34)
        r.dot(x, y, rng.uniform(2.5, 6.5),
              soil_d if rng.random() < 0.5 else (118, 86, 58), 0.95)
    for _ in range(46):                                      # stray crumbs
        r.dot(rng.uniform(300, 980), rng.uniform(820, 972),
              rng.uniform(2, 4.5), soil, 0.8)
    # flattened plant sprawled from the pot mouth
    leaf(r, 872, 842, 74, -18, (74, 142, 78))
    leaf(r, 900, 884, 66, 14, (60, 126, 66))
    leaf(r, 838, 810, 58, -46, (88, 156, 88))
    leaf(r, 922, 824, 52, -58, (66, 134, 72))
    leaf(r, 856, 918, 60, 32, (80, 148, 82))
    r.stroke(800, 862, 884, 848, 9, (70, 120, 66))           # bent stem
    r.stroke(800, 866, 896, 892, 8, (62, 110, 60))
    # terracotta shards
    terra = (196, 104, 66)
    terra_d = (168, 82, 50)
    r.poly([(588, 918), (648, 896), (636, 940), (592, 944)], terra)
    r.poly([(640, 952), (696, 936), (700, 972), (652, 978)], terra_d)
    r.poly([(520, 886), (562, 872), (566, 902), (528, 908)], terra)
    r.poly([(916, 936), (962, 922), (958, 956), (922, 960)], terra_d)
    r.stroke(600, 922, 636, 906, 4, terra_d)
    r.stroke(652, 956, 692, 946, 4, terra)

    # ---- overturned pot (lying on its side, mouth to the right) ----------
    r.ell(788, 910, 128, 30, (0, 0, 0), 0.18)                # contact shadow
    r.poly([(704, 796), (868, 820), (868, 910), (704, 892)], terra)
    r.poly([(704, 796), (868, 820), (868, 856), (704, 838)],
           blend_toward(terra, (255, 220, 190), 0.35))       # lit band
    r.poly([(704, 864), (868, 884), (868, 910), (704, 892)], terra_d)
    r.ell(708, 844, 26, 50, terra_d)                         # pot base
    r.ell(708, 844, 17, 38, blend_toward(terra_d, (0, 0, 0), 0.25))
    r.ell(868, 865, 30, 52, (150, 74, 46))                   # rim
    r.ell(870, 865, 21, 41, soil_d)                          # dark mouth + soil
    r.ell(876, 880, 14, 26, soil)
    r.stroke(742, 814, 742, 880, 5, terra_d, 0.7)            # crack
    r.stroke(742, 846, 770, 860, 4, terra_d, 0.7)

    # ---- muddy paw-print trail leading to the culprit ---------------------
    trail = [(86, 958, 78), (168, 996, 66), (252, 962, 74),
             (330, 1000, 62), (150, 906, 70), (238, 916, 64)]
    for x, y, deg in trail:
        muddy_print(r, x, y, 1.05, deg, soil_d, 0.78)

    # ---- the culprit: grey tabby, sitting tall, utterly unrepentant -------
    fur = (150, 154, 162)
    fur_d = (116, 120, 130)
    fur_dd = (92, 96, 106)
    cream = (238, 238, 234)
    cx = 452
    r.ell(cx, 918, 252, 52, (0, 0, 0), 0.16)                 # ground shadow
    # tail curled around the front, tip flicking with pride
    tail_pts = [(cx - 190, 880), (cx - 268, 856), (cx - 286, 786),
                (cx - 240, 736), (cx - 178, 742)]
    r.curve(tail_pts, 52, fur)
    r.curve(tail_pts, 52, fur_d, 0.0)
    for t in (0.25, 0.5, 0.75):
        i = t * (len(tail_pts) - 1)
        lo = int(i)
        frac = i - lo
        x = tail_pts[lo][0] + (tail_pts[lo + 1][0] - tail_pts[lo][0]) * frac
        y = tail_pts[lo][1] + (tail_pts[lo + 1][1] - tail_pts[lo][1]) * frac
        r.dot(x, y, 24, fur_d, 0.38)                         # tail rings
    r.dot(cx - 172, 744, 28, cream)                          # pale tail tip
    # haunches + upright torso
    r.ell(cx - 128, 806, 112, 118, fur)
    r.ell(cx + 128, 806, 112, 118, fur)
    r.ell(cx, 700, 168, 228, fur)
    r.ell(cx, 724, 116, 186, cream)                          # chest bib
    r.ell(cx, 776, 88, 128, (246, 246, 242))
    for sgn in (-1, 1):                                      # flank stripes
        for k, dy in enumerate((-120, -64, -8, 48)):
            r.stroke(cx + sgn * 156, 700 + dy, cx + sgn * 104,
                     716 + dy, 13, fur_d)
        for k in range(3):                                   # haunch stripes
            r.arc(cx + sgn * 128, 806, 78 - k * 22, 84 - k * 22,
                  -0.4 if sgn > 0 else math.pi - 0.9,
                  0.9 if sgn > 0 else math.pi + 0.4, 10, fur_d, 0.8)
    # front legs: left planted primly, right still ON the pot
    r.stroke(cx - 88, 742, cx - 94, 884, 48, fur)
    r.ell(cx - 94, 896, 44, 26, fur)
    for k in (-18, 0, 18):
        r.stroke(cx - 94 + k, 884, cx - 94 + k, 902, 5, fur_dd)
    r.stroke(cx + 92, 716, 736, 798, 52, fur)                # guilty arm
    r.stroke(cx + 104, 736, 724, 812, 16, fur_d, 0.5)        # arm shading
    r.ell(748, 800, 50, 34, fur)                             # paw atop the pot
    for k in (-24, 0, 24):
        r.stroke(748 + k, 780, 748 + k, 806, 5, fur_dd)
    r.dot(748, 822, 13, soil, 0.85)                          # soil on the paw
    # hind feet peeking out
    for sgn in (-1, 1):
        r.ell(cx + sgn * 168, 906, 58, 28, fur)
        for k in (-24, 0, 24):
            r.stroke(cx + sgn * 168 + k, 892, cx + sgn * 168 + k, 912,
                     5, fur_dd)
    # head held high
    hy = 392
    r.poly([(cx - 128, hy - 78), (cx - 156, hy - 208), (cx - 40, hy - 138)],
           fur)
    r.poly([(cx + 128, hy - 78), (cx + 156, hy - 208), (cx + 40, hy - 138)],
           fur)
    r.poly([(cx - 118, hy - 100), (cx - 136, hy - 182), (cx - 66, hy - 132)],
           (238, 190, 188))
    r.poly([(cx + 118, hy - 100), (cx + 136, hy - 182), (cx + 66, hy - 132)],
           (238, 190, 188))
    r.ell(cx, hy, 158, 140, fur)
    r.ell(cx - 88, hy + 58, 70, 56, fur)
    r.ell(cx + 88, hy + 58, 70, 56, fur)
    r.ell(cx, hy + 78, 84, 58, cream)                        # muzzle
    for dx in (-48, 0, 48):                                  # forehead M stripes
        r.stroke(cx + dx, hy - 132, cx + dx * 0.75, hy - 84, 12, fur_d)
    for sgn in (-1, 1):                                      # cheek stripes
        for dy in (0, 34, 68):
            r.stroke(cx + sgn * 142, hy + dy, cx + sgn * 98, hy + dy + 8,
                     10, fur_d)
    # smug closed eyes: serene downward arcs, brows relaxed
    for sgn in (-1, 1):
        ex = cx + sgn * 60
        r.arc(ex, hy - 26, 34, 22, math.pi * 0.08, math.pi * 0.92, 10, fur_dd)
        r.arc(ex, hy - 58, 36, 14, math.pi * 1.12, math.pi * 1.88, 7, fur_d)
    # nose high, tiny satisfied mouth
    r.poly([(cx - 16, hy + 40), (cx + 16, hy + 40), (cx, hy + 60)],
           (214, 128, 134))
    r.stroke(cx, hy + 60, cx, hy + 72, 5, fur_dd)
    r.arc(cx - 17, hy + 66, 17, 13, 0.15, math.pi * 0.95, 6, fur_dd)
    r.arc(cx + 17, hy + 66, 17, 13, 0.05, math.pi * 0.85, 6, fur_dd)
    for sgn in (-1, 1):                                      # whiskers, serene
        for dy, tilt in ((46, -6), (66, 4), (86, 14)):
            r.stroke(cx + sgn * 54, hy + dy, cx + sgn * 158, hy + dy + tilt,
                     4, (250, 250, 246), 0.9)
    # dirt smudge on the cheek - the tell
    r.ell(cx + 108, hy + 58, 24, 16, soil, 0.62)
    r.ell(cx + 124, hy + 44, 14, 10, soil_d, 0.6)
    r.dot(cx + 92, hy + 74, 7, soil, 0.6)
    r.dot(cx - 108, hy + 96, 6, soil, 0.55)                  # speck on chin
    # chest fluff zigzag
    for k in range(5):
        x = cx - 56 + k * 28
        r.poly([(x, 566), (x + 28, 566), (x + 14, 596)], cream)

    # a few soil specks on the rug near the trail's end
    for _ in range(26):
        r.dot(rng.uniform(430, 640), rng.uniform(840, 950),
              rng.uniform(2, 4), soil, 0.7)
    return r


def main():
    picture = scene()
    try:
        os.makedirs("/output", exist_ok=True)
        picture.write_png("/output/entry.png")
    except OSError:
        os.makedirs("output", exist_ok=True)
        picture.write_png(os.path.join("output", "entry.png"))


if __name__ == "__main__":
    main()
