#!/usr/bin/env python3
"""One Image: The Fridge at 3 A.M.

Writes ONE PNG: inside an open fridge at 3 a.m., the leftovers are holding
a secret meeting around the cake -- while one slice tiptoes away, leaving a
crumb trail. The milk carton stands guard with a toothpick spear.

Pure Python standard library (zlib + struct PNG encoder, hand-rolled
rasteriser with supersampling), so it runs anywhere Python 3 does:
    python3 main.py            # writes fridge-3am.png next to this file
Honours MAKEFUN_OUTPUT_DIR when set (writes the PNG there instead).
Deterministic: same bytes on every run.
"""
import math
import os
import struct
import zlib

W, H = 1200, 900          # output size
SS = 2                    # supersample factor for smooth edges
CW, CH = W * SS, H * SS   # canvas size


# ---------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.px = bytearray(w * h * 3)

    def set(self, x, y, rgb):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i], self.px[i + 1], self.px[i + 2] = rgb

    def blend(self, x, y, rgb, a):
        if 0 <= x < self.w and 0 <= y < self.h and a > 0:
            i = (y * self.w + x) * 3
            if a >= 1:
                self.px[i], self.px[i + 1], self.px[i + 2] = rgb
            else:
                b = 1 - a
                self.px[i] = int(self.px[i] * b + rgb[0] * a)
                self.px[i + 1] = int(self.px[i + 1] * b + rgb[1] * a)
                self.px[i + 2] = int(self.px[i + 2] * b + rgb[2] * a)

    def rect(self, x0, y0, x1, y1, rgb, a=1.0):
        x0, y0 = max(0, int(x0)), max(0, int(y0))
        x1, y1 = min(self.w, int(x1)), min(self.h, int(y1))
        if x1 <= x0 or y1 <= y0:
            return
        if a >= 1:
            row = bytes(rgb) * (x1 - x0)
            for y in range(y0, y1):
                i = (y * self.w + x0) * 3
                self.px[i:i + len(row)] = row
        else:
            for y in range(y0, y1):
                for x in range(x0, x1):
                    self.blend(x, y, rgb, a)

    def ellipse(self, cx, cy, rx, ry, rgb, a=1.0):
        for y in range(int(cy - ry), int(cy + ry) + 1):
            t = (y - cy) / ry
            if abs(t) > 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            self.rect(cx - dx, y, cx + dx + 1, y + 1, rgb, a)

    def circle(self, cx, cy, r, rgb, a=1.0):
        self.ellipse(cx, cy, r, r, rgb, a)

    def ring(self, cx, cy, r, width, rgb, a=1.0, a0=0.0, a1=2 * math.pi):
        steps = max(24, int(r * 4))
        for i in range(steps + 1):
            t = a0 + (a1 - a0) * i / steps
            self.circle(cx + r * math.cos(t), cy + r * math.sin(t),
                        width / 2, rgb, a)

    def line(self, x0, y0, x1, y1, width, rgb, a=1.0):
        n = max(2, int(math.hypot(x1 - x0, y1 - y0) * 2))
        for i in range(n + 1):
            t = i / n
            self.circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t,
                        width / 2, rgb, a)

    def poly(self, pts, rgb, a=1.0):
        ys = [p[1] for p in pts]
        for y in range(int(min(ys)), int(max(ys)) + 1):
            nodes = []
            for i in range(len(pts)):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % len(pts)]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    nodes.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self.rect(nodes[i], y, nodes[i + 1] + 1, y + 1, rgb, a)

    def rrect(self, x0, y0, x1, y1, r, rgb, a=1.0):
        self.rect(x0 + r, y0, x1 - r, y1, rgb, a)
        self.rect(x0, y0 + r, x1, y1 - r, rgb, a)
        for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                       (x0 + r, y1 - r), (x1 - r, y1 - r)):
            self.circle(cx, cy, r, rgb, a)

    def glow(self, cx, cy, r, rgb, strength=0.5):
        step = 3
        for y in range(int(cy - r), int(cy + r) + 1, step):
            for x in range(int(cx - r), int(cx + r) + 1, step):
                d = math.hypot(x - cx, y - cy) / r
                if d < 1:
                    self.rect(x, y, x + step, y + step, rgb,
                              strength * (1 - d) ** 2)


def S(v):
    """Scale a design coordinate (1200x900 space) to canvas space."""
    return v * SS


# ---------------------------------------------------------------- palette
NIGHT = (16, 20, 38)
NIGHT2 = (26, 32, 56)
FLOOR = (34, 30, 44)
FRIDGE_OUT = (120, 138, 158)
FRIDGE_EDGE = (84, 100, 122)
INSIDE = (214, 238, 244)
INSIDE_D = (168, 208, 222)
SHELF = (240, 250, 252)
LIGHT = (255, 244, 196)
INK = (38, 34, 48)
WHITE = (252, 252, 250)
PINK = (246, 150, 178)
PINK_D = (222, 104, 142)
CREAM = (255, 240, 214)
CHOC = (110, 66, 44)
RED = (216, 54, 72)
ORANGE = (244, 138, 48)
GREEN = (92, 178, 96)
GREEN_D = (52, 128, 70)
YELLOW = (250, 204, 72)
BLUE = (86, 150, 220)
PURPLE = (148, 112, 196)


def eyes(c, cx, cy, gap, r, look=(0, 0), blink=False):
    for sgn in (-1, 1):
        ex = cx + sgn * gap
        if blink:
            c.line(S(ex - r), S(cy), S(ex + r), S(cy), S(3.2), INK)
        else:
            c.circle(S(ex), S(cy), S(r), WHITE)
            c.circle(S(ex + look[0]), S(cy + look[1]), S(r * 0.52), INK)
            c.circle(S(ex + look[0] + r * 0.2), S(cy + look[1] - r * 0.2),
                     S(r * 0.18), WHITE)


def smile(c, cx, cy, r, flip=False):
    if flip:
        c.ring(S(cx), S(cy + r * 0.9), S(r), S(3.4), INK,
               a0=math.pi * 1.15, a1=math.pi * 1.85)
    else:
        c.ring(S(cx), S(cy - r * 0.4), S(r), S(3.4), INK,
               a0=math.pi * 0.18, a1=math.pi * 0.82)


def blush(c, cx, cy, gap):
    for sgn in (-1, 1):
        c.ellipse(S(cx + sgn * gap), S(cy), S(10), S(6), PINK, 0.55)


def draw():
    c = Canvas(CW, CH)

    # --- dark kitchen -------------------------------------------------
    for y in range(CH):
        t = y / CH
        col = tuple(int(NIGHT[i] + (NIGHT2[i] - NIGHT[i]) * t)
                    for i in range(3))
        c.rect(0, y, CW, y + 1, col)
    # window with moon, top right
    c.rrect(S(952), S(64), S(1128), S(268), S(10), (30, 40, 74))
    c.rrect(S(952), S(64), S(1128), S(268), S(10), (30, 40, 74))
    for sx, sy in ((985, 100), (1020, 210), (1085, 92), (1105, 190),
                   (1000, 160), (1062, 238)):
        c.circle(S(sx), S(sy), S(3), (220, 228, 255), 0.9)
    c.circle(S(1078), S(128), S(30), (240, 238, 210))
    c.circle(S(1064), S(118), S(26), (30, 40, 74))
    c.line(S(1040), S(64), S(1040), S(268), S(7), (18, 24, 48))
    c.line(S(952), S(166), S(1128), S(166), S(7), (18, 24, 48))
    # wall clock: 3:00
    c.circle(S(852), S(138), S(52), (238, 240, 246))
    c.ring(S(852), S(138), S(52), S(8), INK)
    for k in range(12):
        a = k * math.pi / 6
        c.circle(S(852 + 42 * math.cos(a)), S(138 + 42 * math.sin(a)),
                 S(3.4), INK)
    c.line(S(852), S(138), S(852), S(104), S(7), INK)          # minute -> 12
    c.line(S(852), S(138), S(884), S(138), S(8), RED)          # hour -> 3
    c.circle(S(852), S(138), S(6), INK)
    # floor + rug
    c.rect(0, S(762), CW, CH, FLOOR)
    c.ellipse(S(600), S(838), S(470), S(46), (52, 44, 74))
    c.ellipse(S(600), S(838), S(400), S(36), (62, 52, 88))

    # --- fridge body --------------------------------------------------
    # light spill on the floor
    c.poly([(S(210), S(762)), (S(690), S(762)), (S(880), S(900)),
            (S(60), S(900))], LIGHT, 0.20)
    # open door, swung to the left (perspective slab)
    c.poly([(S(96), S(150)), (S(196), S(108)), (S(196), S(762)),
            (S(96), S(800))], FRIDGE_OUT)
    c.poly([(S(112), S(172)), (S(184), S(138)), (S(184), S(740)),
            (S(112), S(772))], INSIDE_D)
    # door shelves with bottles
    for i, sy in enumerate((300, 470, 640)):
        c.poly([(S(112), S(sy)), (S(184), S(sy - 26)), (S(184), S(sy - 8)),
                (S(112), S(sy + 18))], SHELF)
    for bx, by, col in ((132, 300, RED), (158, 288, YELLOW),
                        (132, 470, GREEN), (158, 458, ORANGE),
                        (140, 640, BLUE)):
        c.rrect(S(bx - 11), S(by - 58), S(bx + 11), S(by - 4), S(6), col)
        c.rect(S(bx - 5), S(by - 72), S(bx + 5), S(by - 56), INK)
    # main cabinet
    c.rrect(S(196), S(96), S(700), S(780), S(18), FRIDGE_OUT)
    c.rrect(S(216), S(116), S(680), S(758), S(12), INSIDE)
    # interior shading + back wall panels
    c.rect(S(216), S(116), S(252), S(758), INSIDE_D, 0.55)
    c.rect(S(644), S(116), S(680), S(758), INSIDE_D, 0.55)
    # fridge light
    c.rrect(S(404), S(124), S(492), S(146), S(10), LIGHT)
    c.glow(S(448), S(210), S(330), LIGHT, 0.35)
    # shelves
    for sy in (330, 540, 742):
        c.rect(S(228), S(sy), S(668), S(sy + 14), SHELF)
        c.rect(S(228), S(sy + 14), S(668), S(sy + 20), INSIDE_D)

    # --- top shelf: sleepy jars --------------------------------------
    # pickle jar, asleep
    c.rrect(S(268), S(238), S(348), S(330), S(14), (196, 232, 200))
    c.rect(S(262), S(220), S(354), S(244), GREEN_D)
    for px, py in ((292, 286), (322, 300), (306, 264)):
        c.ellipse(S(px), S(py), S(13), S(24), GREEN)
    eyes(c, 308, 292, 15, 7, blink=True)
    c.circle(S(366), S(214), S(7), BLUE, 0.8)      # sleep bubble
    c.circle(S(384), S(196), S(10), BLUE, 0.6)
    c.circle(S(408), S(172), S(14), BLUE, 0.4)
    # jam jar watching the meeting
    c.rrect(S(540), S(246), S(618), S(330), S(14), (244, 196, 206))
    c.rect(S(534), S(228), S(624), S(252), RED)
    c.ellipse(S(579), S(296), S(30), S(26), RED, 0.75)
    eyes(c, 579, 288, 14, 7, look=(-2, 3))
    smile(c, 579, 300, 10)

    # --- middle shelf: THE MEETING ------------------------------------
    # the cake, centre stage, one slice already gone
    cake_cx, cake_base = 448, 540
    c.ellipse(S(cake_cx), S(cake_base - 6), S(150), S(26), (198, 214, 226))
    c.ellipse(S(cake_cx), S(cake_base - 12), S(150), S(26), SHELF)
    # cake body (wedge cut out on the right)
    c.rect(S(cake_cx - 118), S(438), S(cake_cx + 118), S(cake_base - 14),
           CREAM)
    c.rect(S(cake_cx - 118), S(472), S(cake_cx + 118), S(492), PINK)
    c.rect(S(cake_cx - 118), S(506), S(cake_cx + 118), S(522), CHOC)
    c.ellipse(S(cake_cx), S(438), S(118), S(30), PINK)
    c.ellipse(S(cake_cx), S(438), S(118), S(30), PINK)
    # the missing wedge: interior-coloured cut + exposed layers
    c.poly([(S(cake_cx + 6), S(438)), (S(cake_cx + 118), S(414)),
            (S(cake_cx + 118), S(cake_base - 14)),
            (S(cake_cx + 6), S(cake_base - 14))], INSIDE)
    c.poly([(S(cake_cx + 6), S(438)), (S(cake_cx + 66), S(426)),
            (S(cake_cx + 66), S(cake_base - 14)),
            (S(cake_cx + 6), S(cake_base - 14))], (255, 248, 232))
    c.rect(S(cake_cx + 6), S(472), S(cake_cx + 66), S(492), PINK_D)
    c.rect(S(cake_cx + 6), S(506), S(cake_cx + 66), S(522), CHOC)
    # dashed ghost of the missing slice, still on the plate
    for t in range(0, 100, 9):
        gx = cake_cx + 66 + (118 - 66) * t / 100
        gy = 426 + (414 - 426) * t / 100
        c.circle(S(gx), S(gy), S(3), PINK_D, 0.65)
        c.circle(S(cake_cx + 118), S(414 + (cake_base - 428) * t / 100),
                 S(3), PINK_D, 0.65)
    # icing drips + cherries on what remains
    for dx in (-96, -64, -30, 2):
        c.circle(S(cake_cx + dx), S(452), S(13), PINK)
    for dx, dy in ((-78, 424), (-34, 414), (16, 420)):
        c.circle(S(cake_cx + dx), S(dy), S(13), RED)
        c.circle(S(cake_cx + dx - 4), S(dy - 5), S(4), WHITE, 0.85)
        c.line(S(cake_cx + dx), S(dy - 12), S(cake_cx + dx + 8),
               S(dy - 26), S(3.4), GREEN_D)
    # cake face: guilty, looking away from the missing slice
    eyes(c, cake_cx - 44, 486, 17, 9, look=(-4, -2))
    smile(c, cake_cx - 44, 502, 12, flip=True)
    blush(c, cake_cx - 44, 502, 34)

    # cheese wedge, chairing the meeting (raised arm, tiny gavel = spoon)
    c.poly([(S(252), S(540)), (S(252), S(452)), (S(348), S(540))], YELLOW)
    c.poly([(S(252), S(540)), (S(252), S(452)), (S(348), S(540))], YELLOW)
    for hx, hy, hr in ((282, 512, 13), (306, 528, 9), (272, 478, 8)):
        c.circle(S(hx), S(hy), S(hr), (226, 168, 44))
    eyes(c, 284, 496, 13, 7.5, look=(3, 0))
    c.ellipse(S(284), S(514), S(8), S(10), INK)     # mid-speech "o"
    c.line(S(312), S(496), S(336), S(440), S(9), YELLOW)   # arm up
    c.line(S(336), S(440), S(352), S(408), S(6), (190, 190, 200))
    c.ellipse(S(358), S(400), S(15), S(10), (214, 220, 230))  # spoon

    # egg, taking minutes on a sticky note
    c.ellipse(S(618), S(486), S(40), S(54), WHITE)
    c.ellipse(S(618), S(486), S(40), S(54), WHITE)
    eyes(c, 618, 478, 14, 8, look=(-3, 3))
    smile(c, 618, 494, 10)
    blush(c, 618, 494, 28)
    c.rect(S(576), S(516), S(632), S(562), (255, 246, 170))  # note pad
    for i in range(3):
        c.line(S(584), S(528 + i * 11), S(618 - i * 7), S(528 + i * 11),
               S(3.4), (150, 140, 110))
    c.line(S(644), S(510), S(612), S(534), S(8), WHITE)      # arm
    c.line(S(612), S(534), S(598), S(520), S(5), ORANGE)     # pencil

    # --- bottom shelf: guard + escapee --------------------------------
    # milk carton standing guard, toothpick spear, helmet = bottle cap
    mx, my = 312, 742
    c.poly([(S(mx - 44), S(my - 150)), (S(mx), S(my - 196)),
            (S(mx + 44), S(my - 150))], BLUE)
    c.rect(S(mx - 44), S(my - 150), S(mx + 44), S(my), WHITE)
    c.rect(S(mx - 44), S(my - 96), S(mx + 44), S(my - 58), BLUE)
    c.circle(S(mx), S(my - 77), S(15), WHITE)
    eyes(c, mx, my - 122, 15, 8, look=(4, 0))       # watching the door
    c.line(S(mx - 12), S(my - 104), S(mx + 12), S(my - 104), S(4), INK)
    c.line(S(mx - 30), S(my - 136), S(mx - 12), S(my - 130), S(5), INK)
    c.line(S(mx + 30), S(my - 136), S(mx + 12), S(my - 130), S(5), INK)
    # spear
    c.line(S(mx + 66), S(my), S(mx + 66), S(my - 168), S(7),
           (196, 150, 96))
    c.poly([(S(mx + 54), S(my - 168)), (S(mx + 78), S(my - 168)),
            (S(mx + 66), S(my - 198))], (214, 220, 230))
    c.line(S(mx + 42), S(my - 70), S(mx + 66), S(my - 92), S(10), WHITE)
    # little feet at attention
    c.ellipse(S(mx - 24), S(my + 4), S(20), S(8), INK)
    c.ellipse(S(mx + 24), S(my + 4), S(20), S(8), INK)

    # leftover container, snoring through the meeting
    c.rrect(S(430), S(648), S(566), S(742), S(12), (206, 226, 238))
    c.rect(S(422), S(628), S(574), S(652), BLUE)
    c.ellipse(S(498), S(700), S(52), S(30), (244, 196, 120), 0.8)
    eyes(c, 498, 694, 16, 8, blink=True)
    c.ellipse(S(498), S(714), S(9), S(11), INK)
    c.circle(S(586), S(618), S(8), BLUE, 0.8)
    c.circle(S(606), S(596), S(11), BLUE, 0.55)

    # carrot peeking from the crisper, pointing at the escapee
    c.poly([(S(618), S(742)), (S(646), S(742)), (S(632), S(664))], ORANGE)
    for dx in (-12, 0, 12):
        c.line(S(632), S(668), S(632 + dx), S(626), S(7), GREEN)
    eyes(c, 632, 700, 11, 6.5, look=(4, 2))
    c.ellipse(S(632), S(716), S(7), S(9), INK)      # gasp

    # --- the escapee slice, tiptoeing out ------------------------------
    # crumb trail from the fridge to the slice
    for i, (tx, ty) in enumerate(((706, 770), (748, 792), (792, 780),
                                  (836, 802), (878, 790))):
        c.circle(S(tx), S(ty), S(6 - i * 0.6), CREAM)
        c.circle(S(tx + 16), S(ty + 12), S(4), PINK)
    sx, sy = 940, 788     # slice centre, on the floor, mid-tiptoe
    c.poly([(S(sx - 78), S(sy - 96)), (S(sx + 62), S(sy - 128)),
            (S(sx + 62), S(sy))], CREAM)
    c.poly([(S(sx - 78), S(sy - 96)), (S(sx + 62), S(sy - 128)),
            (S(sx + 62), S(sy - 104)), (S(sx - 40), S(sy - 80))], PINK)
    c.line(S(sx - 52), S(sy - 62), S(sx + 62), S(sy - 84), S(13), PINK_D)
    c.line(S(sx - 26), S(sy - 34), S(sx + 62), S(sy - 50), S(11), CHOC)
    c.circle(S(sx + 40), S(sy - 132), S(15), RED)   # cherry hat
    c.circle(S(sx + 35), S(sy - 138), S(5), WHITE, 0.85)
    eyes(c, sx + 6, sy - 72, 15, 8.5, look=(-5, -1))  # glancing back
    c.ellipse(S(sx + 6), S(sy - 50), S(8), S(10), INK)  # "shh" o
    # tiptoe legs
    c.line(S(sx - 6), S(sy), S(sx - 16), S(sy + 34), S(9), CREAM)
    c.line(S(sx + 34), S(sy), S(sx + 52), S(sy + 22), S(9), CREAM)
    c.ellipse(S(sx - 22), S(sy + 40), S(19), S(8), INK)
    c.ellipse(S(sx + 62), S(sy + 28), S(19), S(8), INK)
    # motion ticks
    for dx, dy in ((-118, -70), (-126, -34), (-112, -104)):
        c.line(S(sx + dx), S(sy + dy), S(sx + dx + 30), S(sy + dy),
               S(6), (200, 210, 240), 0.8)

    # cat silhouette in the dark, watching everything
    kx, ky = 1108, 812
    c.ellipse(S(kx), S(ky), S(56), S(40), (10, 12, 24))
    c.circle(S(kx - 44), S(ky - 34), S(30), (10, 12, 24))
    c.poly([(S(kx - 70), S(ky - 52)), (S(kx - 62), S(ky - 86)),
            (S(kx - 42), S(ky - 60))], (10, 12, 24))
    c.poly([(S(kx - 34), S(ky - 60)), (S(kx - 18), S(ky - 86)),
            (S(kx - 12), S(ky - 50))], (10, 12, 24))
    c.ring(S(kx + 58), S(ky - 6), S(34), S(11), (10, 12, 24),
           a0=-0.4, a1=1.9)
    for sgn in (-1, 1):     # glowing eyes, fixed on the slice
        c.ellipse(S(kx - 44 + sgn * 13), S(ky - 36), S(6), S(8), YELLOW)
        c.ellipse(S(kx - 46 + sgn * 13), S(ky - 36), S(2.4), S(6), INK)

    # vignette (coarse blocks; the downsample smooths them out)
    step = 8
    for y in range(0, CH, step):
        for x in range(0, CW, step):
            d = math.hypot(x - CW / 2, y - CH / 2) / (CW * 0.72)
            if d > 0.55:
                a = min(0.42, (d - 0.55) * 0.8)
                c.rect(x, y, x + step, y + step, (4, 6, 16), a)
    return c


def downsample(c):
    """Box-average the supersampled canvas down to W x H (SS=2)."""
    assert SS == 2
    out = bytearray(W * H * 3)
    row_len = CW * 3
    for y in range(H):
        r0 = c.px[(2 * y) * row_len:(2 * y + 1) * row_len]
        r1 = c.px[(2 * y + 1) * row_len:(2 * y + 2) * row_len]
        base = y * W * 3
        for ch in range(3):
            out[base + ch:base + W * 3:3] = bytes(
                (a + b + d + e) // 4
                for a, b, d, e in zip(r0[ch::6], r0[ch + 3::6],
                                      r1[ch::6], r1[ch + 3::6]))
    return out


def write_png(path, rgb):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n" +
           chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)) +
           chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
           chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


PNG_MAGIC = b"\x89PNG\r\n\x1a\n"


def verify_png(path, expected_size):
    """Read the PNG back and fail loudly if it is missing or corrupt.

    Checks the file exists, is non-empty, starts with the PNG magic
    bytes, and has exactly the size write_png reported. Raises
    RuntimeError (non-zero exit) on any mismatch instead of silently
    leaving a truncated or non-PNG file behind.
    """
    if not os.path.isfile(path):
        raise RuntimeError(f"verify failed: {path} does not exist")
    with open(path, "rb") as f:
        data = f.read()
    head = data[:len(PNG_MAGIC)]
    actual_size = os.path.getsize(path)
    if actual_size == 0:
        raise RuntimeError(f"verify failed: {path} is empty")
    if head != PNG_MAGIC:
        raise RuntimeError(
            f"verify failed: {path} has bad PNG magic {head!r}")
    if actual_size != expected_size:
        raise RuntimeError(
            f"verify failed: {path} is {actual_size} bytes, "
            f"expected {expected_size}")
    # IHDR must declare exactly W x H, and the file must end with IEND,
    # so a truncated or wrong-size render fails here instead of shipping.
    if data[12:16] != b"IHDR":
        raise RuntimeError(f"verify failed: {path} missing IHDR chunk")
    ihdr_w, ihdr_h = struct.unpack(">II", data[16:24])
    if (ihdr_w, ihdr_h) != (W, H):
        raise RuntimeError(
            f"verify failed: {path} is {ihdr_w}x{ihdr_h}, "
            f"expected {W}x{H}")
    if b"IEND" not in data[-16:]:
        raise RuntimeError(f"verify failed: {path} missing IEND chunk")
    return actual_size


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or os.path.dirname(
        os.path.abspath(__file__))
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "fridge-3am.png")
    size = write_png(path, downsample(draw()))
    verify_png(path, size)
    print(f"wrote {path} ({W}x{H}, {size} bytes)")


if __name__ == "__main__":
    main()
