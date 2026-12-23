#!/usr/bin/env python3
"""Totally Innocent: a cat, a tipped mug, and a trail of evidence.

Pure-stdlib flat illustration rendered at 2x and box-downsampled to
1024x1024 for smooth edges. No text anywhere in the picture.
"""
import math
import os
import struct
import zlib

SS = 2
W = H = 1024
INK = (74, 48, 38)


class Painter:
    """A tiny supersampling rasteriser working in 1024-space."""

    def __init__(self):
        self.w = self.h = W * SS
        self.buf = bytearray(self.w * self.h * 3)

    def _span(self, y, x0, x1, colour):
        y = int(round(y))
        if y < 0 or y >= self.h:
            return
        x0 = max(0, int(round(x0)))
        x1 = min(self.w, int(round(x1)))
        if x1 <= x0:
            return
        start = (y * self.w + x0) * 3
        self.buf[start:start + (x1 - x0) * 3] = bytes(colour) * (x1 - x0)

    def rect(self, x, y, w, h, colour):
        for row in range(int(y * SS), int((y + h) * SS)):
            self._span(row, x * SS, (x + w) * SS, colour)

    def oval(self, cx, cy, rx, ry, colour):
        top, bot = int((cy - ry) * SS), int((cy + ry) * SS)
        for row in range(top, bot + 1):
            t = (row / SS - cy) / ry
            if abs(t) >= 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            self._span(row, (cx - dx) * SS, (cx + dx) * SS, colour)

    def disc(self, cx, cy, r, colour):
        self.oval(cx, cy, r, r, colour)

    def poly(self, points, colour):
        ys = [p[1] for p in points]
        for row in range(int(min(ys) * SS), int(max(ys) * SS) + 1):
            y = row / SS
            hits = []
            for (x1, y1), (x2, y2) in zip(points, points[1:] + points[:1]):
                if (y1 <= y < y2) or (y2 <= y < y1):
                    hits.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
            hits.sort()
            for a, b in zip(hits[::2], hits[1::2]):
                self._span(row, a * SS, b * SS, colour)

    def stroke(self, points, width, colour):
        r = width / 2
        for (x1, y1), (x2, y2) in zip(points, points[1:]):
            steps = max(2, int(math.hypot(x2 - x1, y2 - y1) / max(2.0, r * 0.55)))
            for i in range(steps + 1):
                t = i / steps
                self.disc(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, r, colour)

    def curve(self, p0, p1, p2, width, colour):
        pts = []
        for i in range(41):
            t = i / 40
            pts.append(((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0],
                        (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]))
        self.stroke(pts, width, colour)

    def blob(self, lobes, colour):
        for cx, cy, rx, ry in lobes:
            self.oval(cx, cy, rx, ry, colour)

    def save(self, path):
        out = bytearray(W * H * 3)
        src, sw = self.buf, self.w * 3
        for y in range(H):
            r0, r1 = (2 * y) * sw, (2 * y + 1) * sw
            base = y * W * 3
            for x in range(W):
                i0, i1 = r0 + 6 * x, r1 + 6 * x
                j = base + 3 * x
                for c in range(3):
                    out[j + c] = (src[i0 + c] + src[i0 + 3 + c] +
                                  src[i1 + c] + src[i1 + 3 + c]) // 4
        raw = b"".join(b"\x00" + bytes(out[y * W * 3:(y + 1) * W * 3])
                       for y in range(H))

        def chunk(tag, data):
            return (struct.pack(">I", len(data)) + tag + data +
                    struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

        png = (b"\x89PNG\r\n\x1a\n" +
               chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)) +
               chunk(b"IDAT", zlib.compress(raw, 9)) +
               chunk(b"IEND", b""))
        with open(path, "wb") as fh:
            fh.write(png)


def pawprint(p, cx, cy, angle, colour, scale=1.0):
    """One little print: a pad plus four toes, rotated by angle (degrees)."""
    a = math.radians(angle)
    ca, sa = math.cos(a), math.sin(a)

    def place(dx, dy, rx, ry):
        p.oval(cx + (dx * ca - dy * sa) * scale,
               cy + (dx * sa + dy * ca) * scale, rx * scale, ry * scale, colour)

    place(0, 6, 13, 10)
    for dx, dy in ((-16, -8), (-6, -14), (6, -14), (16, -8)):
        place(dx, dy, 5.5, 7.5)


def scene(p):
    # ---- warm kitchen wall with tiles -------------------------------------
    p.rect(0, 0, 1024, 1024, (250, 231, 199))
    for gx in range(0, 1024, 128):
        p.rect(gx, 0, 3, 640, (240, 214, 176))
    for gy in range(0, 640, 128):
        p.rect(0, gy, 1024, 3, (240, 214, 176))
    # sunny window, upper right
    p.rect(700, 56, 264, 300, (255, 250, 238))
    p.rect(716, 72, 232, 268, (183, 222, 235))
    p.disc(884, 140, 40, (255, 214, 110))
    p.blob([(770, 150, 52, 22), (812, 138, 44, 26), (852, 152, 40, 20)],
           (255, 255, 255))
    p.rect(824, 72, 10, 268, (255, 250, 238))
    p.rect(716, 198, 232, 10, (255, 250, 238))
    p.rect(688, 348, 288, 18, (214, 164, 116))
    # little plant on the sill
    p.poly([(742, 348), (754, 306), (798, 306), (810, 348)], (199, 106, 74))
    for tip in ((740, 262), (776, 244), (812, 264), (758, 282), (796, 282)):
        p.curve((776, 308), ((776 + tip[0]) / 2, 286), tip, 9, (96, 154, 92))
        p.oval(tip[0], tip[1], 17, 10, (118, 178, 108))
    # shelf with jars, upper left
    p.rect(56, 238, 300, 16, (196, 138, 92))
    for jx, jh, jc in ((84, 92, (168, 199, 190)), (168, 118, (232, 183, 140)),
                       (262, 82, (190, 168, 205))):
        p.rect(jx, 238 - jh, 62, jh, jc)
        p.rect(jx - 4, 238 - jh - 14, 70, 16, (146, 102, 72))
        p.rect(jx + 8, 238 - jh + 14, 12, jh - 34, (255, 255, 255))
    # hanging pendant lamp
    p.stroke([(512, 0), (512, 92)], 6, INK)
    p.poly([(452, 168), (572, 168), (532, 92), (492, 92)], (224, 122, 84))
    p.disc(512, 178, 26, (255, 224, 150))
    p.oval(512, 196, 120, 42, (255, 238, 196))

    # ---- counter -----------------------------------------------------------
    p.poly([(0, 648), (1024, 648), (1024, 1024), (0, 1024)], (222, 170, 118))
    p.rect(0, 648, 1024, 14, (196, 138, 92))
    for gx in range(40, 1024, 150):
        p.stroke([(gx, 700), (gx - 26, 1024)], 4, (206, 152, 102))
    p.oval(400, 884, 300, 44, (206, 152, 102))          # soft shadow under cat
    p.oval(742, 884, 250, 40, (206, 152, 102))          # shadow under spill

    # ---- the spilled coffee (drawn before mug and cat) --------------------
    coffee = (94, 52, 30)
    p.blob([(700, 852, 190, 58), (822, 826, 150, 48), (612, 824, 110, 42),
            (902, 876, 118, 40), (742, 902, 210, 46), (560, 868, 76, 30)],
           coffee)
    p.blob([(688, 838, 120, 26), (838, 812, 84, 18)], (122, 74, 44))
    p.oval(664, 830, 52, 10, (168, 116, 78))            # glossy sheen
    for dx, dy, r in ((512, 902, 13), (958, 806, 10), (972, 918, 15),
                      (470, 838, 9), (900, 948, 9)):
        p.disc(dx, dy, r, coffee)
    # incriminating pawprints trailing across the puddle toward the cat,
    # picked out in a lighter roast so they read against the dark coffee
    for cx, cy, ang in ((848, 902, -105), (756, 932, -80), (656, 908, -100),
                        (572, 934, -75)):
        pawprint(p, cx, cy, ang, (150, 98, 62), 1.1)

    # ---- tipped mug on its side, mouth facing the puddle ------------------
    teal, teal_dark = (66, 158, 160), (46, 122, 126)
    # handle loop arching above the body, both ends anchored to it
    p.curve((782, 736), (838, 622), (892, 762), 30, teal_dark)
    p.curve((782, 736), (838, 622), (892, 762), 18, teal)
    # body: a squat cylinder lying down
    p.poly([(652, 706), (884, 742), (884, 862), (652, 830)], teal)
    p.poly([(652, 706), (884, 742), (884, 782), (652, 752)], (92, 182, 184))
    p.oval(884, 802, 30, 60, teal_dark)                 # base end
    p.oval(884, 802, 19, 44, (58, 140, 144))
    # open mouth with coffee still inside the rim
    p.oval(652, 768, 42, 64, (240, 248, 246))
    p.oval(650, 768, 31, 52, coffee)
    p.oval(644, 742, 16, 22, (140, 92, 58))
    # a drip escaping the rim
    p.curve((636, 812), (622, 846), (628, 874), 13, coffee)
    # cheerful stripe around the mug
    p.poly([(742, 720), (778, 726), (778, 848), (742, 842)], (255, 205, 120))
    p.disc(760, 784, 13, (255, 240, 214))

    # ---- the cat: sitting very still, being innocent ----------------------
    fur, fur_dark, cream = (240, 158, 84), (214, 120, 56), (255, 240, 220)
    # tail curled around the front, tip twitching by the pawprints
    p.curve((238, 842), (180, 930), (360, 952), 46, fur)
    p.curve((360, 952), (470, 950), (520, 906), 42, fur)
    for tx in (250, 320, 392, 462):
        p.stroke([(tx, 918), (tx + 6, 956)], 13, fur_dark)
    # haunches and body
    p.oval(268, 792, 96, 118, fur)
    p.oval(468, 792, 92, 114, fur)
    p.oval(368, 712, 158, 196, fur)
    p.oval(368, 756, 102, 140, cream)                   # chest bib
    for sx, sy in ((258, 648), (478, 648), (240, 724), (496, 724)):
        p.stroke([(sx, sy), (sx + (26 if sx < 368 else -26), sy + 12)], 13, fur_dark)
    # front legs and paws planted neatly together
    p.oval(318, 830, 36, 76, fur)
    p.oval(418, 830, 36, 76, fur)
    p.oval(318, 900, 46, 26, cream)
    p.oval(418, 900, 46, 26, cream)
    for px in (318, 418):
        for off in (-16, 16):
            p.stroke([(px + off, 886), (px + off, 906)], 5, (196, 140, 104))
    # one paw still faintly coffee-stained
    p.oval(418, 906, 30, 15, (150, 96, 60))

    # head
    p.poly([(252, 428), (228, 300), (340, 356)], fur)   # left ear
    p.poly([(484, 428), (508, 300), (396, 356)], fur)   # right ear
    p.poly([(262, 398), (250, 330), (316, 366)], (250, 183, 170))
    p.poly([(474, 398), (486, 330), (420, 366)], (250, 183, 170))
    p.oval(368, 452, 158, 138, fur)
    p.oval(368, 512, 104, 74, cream)                    # muzzle patch
    for sx in (316, 368, 420):                          # forehead stripes
        p.stroke([(sx, 336), (sx, 378)], 13, fur_dark)
    p.stroke([(232, 470), (272, 478)], 11, fur_dark)    # cheek stripes
    p.stroke([(504, 470), (464, 478)], 11, fur_dark)
    # enormous wide eyes, staring straight at the viewer
    for ex in (304, 432):
        p.oval(ex, 448, 42, 50, (255, 255, 255))
        p.oval(ex, 452, 27, 36, (84, 150, 92))
        p.oval(ex, 454, 13, 24, (34, 30, 28))
        p.disc(ex - 11, 434, 9, (255, 255, 255))
        p.disc(ex + 12, 472, 5, (255, 255, 255))
    # raised brows of pure innocence
    p.curve((266, 392), (304, 372), (342, 392), 8, fur_dark)
    p.curve((394, 392), (432, 372), (470, 392), 8, fur_dark)
    # nose and tiny 'o' mouth
    p.poly([(352, 510), (384, 510), (368, 528)], (238, 120, 130))
    p.oval(368, 552, 13, 16, (146, 84, 72))
    p.oval(368, 552, 7, 10, (110, 56, 48))
    # whiskers
    for wy, tilt in ((512, -14), (532, 0), (552, 14)):
        p.stroke([(292, wy), (196, wy + tilt)], 5, (255, 252, 244))
        p.stroke([(444, wy), (540, wy + tilt)], 5, (255, 252, 244))
    # blush
    p.oval(262, 526, 26, 14, (250, 178, 150))
    p.oval(474, 526, 26, 14, (250, 178, 150))


def main():
    p = Painter()
    scene(p)
    if os.path.isdir("/output"):
        path = "/output/entry.png"
    else:
        os.makedirs("output", exist_ok=True)
        path = os.path.join("output", "entry.png")
    p.save(path)
    print("wrote", path)


if __name__ == "__main__":
    main()
