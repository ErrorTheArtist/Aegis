import math

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

import book_plan as P
import skill_paint as K
from hud_art import GOLD, INK, RED
from skill_stage import fbm

T = P.T
SEPIA = (92, 54, 30)
DARK = (58, 32, 18)
BLOOD = (134, 30, 24)
PAPER = [(150, 108, 64), (186, 146, 94), (212, 178, 124), (229, 201, 150), (239, 217, 172), (245, 228, 190)]
LEATHER = [(26, 12, 9), (44, 20, 13), (64, 30, 18), (84, 42, 24), (106, 56, 32), (132, 76, 44)]


def grid(size):
    w, h = size
    return np.meshgrid(np.arange(w) + 0.5, np.arange(h) + 0.5)


def solid(rgb, alpha=None):
    a = np.clip(rgb, 0, 255).astype(np.uint8)
    al = np.full(a.shape[:2], 255, np.uint8) if alpha is None else np.clip(alpha, 0, 255).astype(np.uint8)
    return Image.fromarray(np.dstack([a, al]))


def mask_of(a):
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def soft(mask, r):
    return mask.filter(ImageFilter.GaussianBlur(r))


def pick(ramp, t):
    pal = np.array(ramp, float)
    xs = np.linspace(0, 1, len(ramp))
    t = np.clip(t, 0, 1)
    return np.stack([np.interp(t, xs, pal[:, k]) for k in range(3)], -1)


def wash(img, color, mask):
    img.alpha_composite(K.tint(color, mask))


def paper(size, seed=1, light=0.0, scale=1.0):
    X, Y = grid(size)
    k = scale / 100
    n = fbm(X * k * 0.8, Y * k * 0.8, seed) - 0.5
    f = fbm(X * k * 7, Y * k * 1.6, seed + 3, 3) - 0.5
    g = np.random.default_rng(seed).random((size[1], size[0])) - 0.5
    blot = np.clip(fbm(X * k * 1.7, Y * k * 1.7, seed + 7, 4) - 0.6, 0, 1) * 2.0
    return pick(PAPER, 0.80 + light + n * 0.42 + f * 0.13 + g * 0.045 - blot)


def hide(size, seed=5):
    X, Y = grid(size)
    n = fbm(X / 150, Y / 150, seed) - 0.5
    f = fbm(X / 9, Y / 9, seed + 1, 2) - 0.5
    return pick(LEATHER, 0.46 + n * 0.55 + f * 0.30)


def outline(pts, size, ss=3):
    return K.shape(size, pts, ss)


def rounded(size, box, r, ss=3):
    img = Image.new("L", (size[0] * ss, size[1] * ss), 0)
    ImageDraw.Draw(img).rounded_rectangle([v * ss for v in box], r * ss, fill=255)
    return img.resize(size, Image.Resampling.LANCZOS)


def strokes(size, lines, wide=1.0, ss=3):
    img = Image.new("L", (size[0] * ss, size[1] * ss), 0)
    d = ImageDraw.Draw(img)
    for pts in lines:
        d.line([(x * ss, y * ss) for x, y in pts], fill=255, width=max(1, round(wide * ss)), joint="curve")
    return img.resize(size, Image.Resampling.LANCZOS)


def scaled(mask, k):
    return mask.point(lambda v: int(v * k))


def circle(cx, cy, r, n=72, a0=0.0, a1=360.0):
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cy + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def rose(size, cx, cy, r, color=SEPIA, k=0.5):
    img = Image.new("RGBA", size, (0, 0, 0, 0))
    lines = [circle(cx, cy, r), circle(cx, cy, r * 0.94), circle(cx, cy, r * 0.62), circle(cx, cy, r * 0.2)]
    for i in range(72):
        a = math.radians(i * 5)
        lines.append([(cx + math.cos(a) * r * (0.94 if i % 2 else 0.9), cy + math.sin(a) * r * (0.94 if i % 2 else 0.9)), (cx + math.cos(a) * r, cy + math.sin(a) * r)])
    wash(img, color, scaled(strokes(size, lines, 1.0), k))
    for step, long, wide, off in ((90, 0.62, 0.11, 45), (90, 0.98, 0.15, 0)):
        for i in range(4):
            a = math.radians(i * step + off - 90)
            b, c = a - math.pi / 4, a + math.pi / 4
            tip = (cx + math.cos(a) * r * long, cy + math.sin(a) * r * long)
            left = (cx + math.cos(b) * r * wide * 1.42, cy + math.sin(b) * r * wide * 1.42)
            right = (cx + math.cos(c) * r * wide * 1.42, cy + math.sin(c) * r * wide * 1.42)
            wash(img, color, scaled(outline([(cx, cy), tip, right], size), k))
            wash(img, color, scaled(strokes(size, [[(cx, cy), left, tip, (cx, cy)]], 1.0), k))
    return img


def page_shape(size, box, inner, lift):
    x0, y0, x1, y1 = box
    n = 60
    top, low = [], []
    for i in range(n + 1):
        u = i / n
        x = x0 + (x1 - x0) * u
        s = u if inner == "right" else 1 - u
        bend = lift * (math.sin(math.pi * min(1, s * 1.04) ** 1.7) - 0.9 * s ** 9)
        top.append((x, y0 - bend))
        low.append((x, y1 - bend * 0.8))
    return outline(top + low[::-1], size)


def leaf_tone(size, box, inner):
    X, _ = grid(size)
    x0, _, x1, _ = box
    s = (X - x0) / (x1 - x0)
    s = s if inner == "right" else 1 - s
    d = np.clip(1 - s, 0, 1)
    gutter = np.exp(-(d / 0.045) ** 1.1) * 0.62 + np.exp(-(d / 0.16) ** 2) * 0.14
    swell = np.exp(-((s - 0.62) / 0.24) ** 2) * 0.05
    edge = np.exp(-(np.clip(s, 0, 1) / 0.035) ** 1.2) * 0.14
    return 1.0 + swell - gutter - edge


def spot(img, x, y, r, a0=0, a1=360):
    size = img.size
    wash(img, INK, soft(K.disc(size, x + 1, y + 3, r + 1), 2))
    wash(img, INK, K.disc(size, x, y, r + 1.4))
    img.alpha_composite(K.relief(K.disc(size, x, y, r), GOLD, max(3, int(r * 0.8)), 1.1))


def corner(img, x, y, sx, sy, s=26):
    size = img.size
    s *= T
    pts = [(0, 0), (s, 0), (s * 1.06, s * 0.09), (s * 0.9, s * 0.2), (s * 0.62, s * 0.24), (s * 0.44, s * 0.34), (s * 0.34, s * 0.44), (s * 0.24, s * 0.62), (s * 0.2, s * 0.9), (s * 0.09, s * 1.06), (0, s)]
    m = outline([(x + sx * a, y + sy * b) for a, b in pts], size)
    m = ImageChops.multiply(m, rounded(size, (P.BOOK[0] * T - 4, P.BOOK[1] * T - 4, (P.BOOK[0] + P.BOOK[2]) * T + 4, (P.BOOK[1] + P.BOOK[3]) * T + 4), 20))
    wash(img, INK, soft(ImageChops.offset(m, 2, 5), 4))
    wash(img, INK, K.grown(m, 2))
    img.alpha_composite(K.relief(m, GOLD, 8, 1.0, noise=1.2, seed=3))
    groove = K.ring(K.grown(m, -6), 2)
    wash(img, (74, 38, 12), scaled(groove, 0.8))
    c = (x + sx * s * 0.2, y + sy * s * 0.2)
    spot(img, *c, 2.6 * T)
    for a, b in ((0.72, 0.1), (0.1, 0.72)):
        spot(img, x + sx * s * a, y + sy * s * b, 1.2 * T)


def chart(size, seed=4):
    X, Y = grid(size)
    n = fbm(X / 210, Y / 210, seed)
    img = Image.new("RGBA", size, (0, 0, 0, 0))
    for level, k in ((0.56, 0.34), (0.585, 0.17), (0.61, 0.12)):
        inside = n > level
        edge = inside ^ np.roll(inside, 1, 0) | inside ^ np.roll(inside, 1, 1)
        wash(img, SEPIA, soft(mask_of(edge * 255.0 * k * 1.7), 0.5))
    land = np.clip((n - 0.56) * 9, 0, 1) * 0.10
    wash(img, SEPIA, mask_of(land * 255))
    return img


def rhumbs(size, cx, cy, n=16, k=0.16):
    far = size[0] + size[1]
    lines = [[(cx, cy), (cx + math.cos(math.radians(i * 360 / n)) * far, cy + math.sin(math.radians(i * 360 / n)) * far)] for i in range(n)]
    return K.tint(SEPIA, scaled(strokes(size, lines, 0.8), k))


def border(size, box, k=0.55):
    x0, y0, x1, y1 = box
    c = 9 * T / 3
    lines = []
    for g, cut in ((0, c), (2.2 * T, c * 0.4)):
        a, b, d, e = x0 + g, y0 + g, x1 - g, y1 - g
        lines.append([(a + cut, b), (d - cut, b), (d - cut, b + cut), (d, b + cut), (d, e - cut), (d - cut, e - cut), (d - cut, e), (a + cut, e), (a + cut, e - cut), (a, e - cut), (a, b + cut), (a + cut, b + cut), (a + cut, b)])
    return K.tint(SEPIA, scaled(strokes(size, lines, 1.0), k))


def silk(size, x, y0, y1, wide, ramp=RED):
    w = wide * T / 2
    tail = [(x - w, y0), (x + w, y0), (x + w * 1.1, y1), (x, y1 - w * 1.1), (x - w * 0.9, y1)]
    m = outline(tail, size)
    img = Image.new("RGBA", size, (0, 0, 0, 0))
    wash(img, INK, scaled(soft(ImageChops.offset(m, 3, 4), 4), 0.6))
    wash(img, INK, K.grown(m, 1))
    X, Y = grid(size)
    t = 0.55 + 0.26 * np.sin((X - x) / w * 1.7 + 0.6) + 0.06 * np.sin(Y / 9)
    img.alpha_composite(K.clip(solid(pick(ramp, t)), m))
    return img


def spread():
    size = (P.CANVAS[0] * T, P.CANVAS[1] * T)
    img = Image.new("RGBA", size, (0, 0, 0, 0))
    bx, by, bw, bh = (v * T for v in P.BOOK)
    board = rounded(size, (bx, by, bx + bw, by + bh), 5 * T)
    wash(img, (6, 3, 4), scaled(soft(ImageChops.offset(K.grown(board, 2), 0, 3 * T), 4 * T), 0.72))
    wash(img, INK, K.grown(board, 2))
    skin = hide(size)
    img.alpha_composite(K.clip(solid(skin), board))
    rim = K.relief(board, LEATHER, 10, 0.9, noise=2.2, seed=9, lift=0.02)
    img.alpha_composite(K.clip(rim, scaled(board, 0.62)))
    seam = K.ring(K.grown(board, -7), 2)
    X, Y = grid(size)
    dash = mask_of(((X + Y) % 15 < 10) * 255.0)
    wash(img, INK, scaled(ImageChops.offset(seam, 1, 1), 0.7))
    wash(img, (214, 162, 88), ImageChops.multiply(seam, dash))
    lx, ly, lw, lh = (v * T for v in P.LEFT)
    rx, ry, rw, rh = (v * T for v in P.RIGHT)
    mid = P.SPINE * T
    lift = 3.2 * T
    under = Image.new("L", size, 0)
    for i in range(6, 0, -1):
        g = i * 2.0
        block = ImageChops.lighter(page_shape(size, (lx - g, ly + g * 0.35, mid, ly + lh + g * 0.8), "right", lift), page_shape(size, (mid, ry + g * 0.35, rx + rw + g, ry + rh + g * 0.8), "left", lift))
        if i == 6:
            wash(img, (5, 2, 2), scaled(soft(ImageChops.offset(K.grown(block, 3), 2, 6), 7), 0.8))
        wash(img, (98, 66, 38) if i % 2 else (214, 184, 134), block)
        under = ImageChops.lighter(under, block)
    for box, inner, seed in (((lx, ly, mid, ly + lh), "right", 11), ((mid, ry, rx + rw, ry + rh), "left", 23)):
        m = page_shape(size, box, inner, lift)
        tone = leaf_tone(size, box, inner)
        n = fbm(X / 60, Y / 60, seed + 2) - 0.5
        rough = np.clip(np.asarray(soft(ImageChops.invert(m), 9 * T), float) / 255 * 1.35 - 0.04 + n * 0.13, 0, 1)
        col = paper(size, seed) * (tone - rough * 0.34)[..., None]
        leaf = solid(col)
        wash(leaf, (92, 52, 24), mask_of(np.clip(rough - 0.16, 0, 1) * 130))
        img.alpha_composite(K.clip(leaf, m))
    pages = Image.new("L", size, 0)
    pages.paste(255, (int(lx), int(ly), int(rx + rw), int(ry + rh)))
    marks = Image.new("RGBA", size, (0, 0, 0, 0))
    marks.alpha_composite(chart(size))
    marks.alpha_composite(rhumbs(size, P.SPINE * T - 86 * T, 176 * T))
    marks.alpha_composite(rhumbs(size, P.SPINE * T + 92 * T, 150 * T, 24, 0.12))
    marks.alpha_composite(rose(size, P.SPINE * T - 91 * T, 170 * T, 31 * T, k=0.26))
    img.alpha_composite(K.clip(marks, scaled(pages, 0.8)))
    img.alpha_composite(border(size, (lx + 2.6 * T, ly + 2.4 * T, mid - 6.5 * T, ly + lh - 3 * T), 0.5))
    img.alpha_composite(border(size, (mid + 6.5 * T, ry + 2.4 * T, rx + rw - 2.6 * T, ry + rh - 3 * T), 0.5))
    ring = K.ring(K.disc(size, 352 * T, 206 * T, 17 * T), 4)
    wash(img, (112, 62, 26), scaled(ImageChops.multiply(soft(ring, 1.2), mask_of((fbm(X / 40, Y / 40, 31) > 0.45) * 255.0)), 0.34))
    img.alpha_composite(silk(size, mid + 1 * T, (P.BOOK[1] - 1) * T, (P.BOOK[1] + P.BOOK[3] + 7) * T, 7))
    for x, y, sx, sy in ((bx, by, 1, 1), (bx + bw, by, -1, 1), (bx, by + bh, 1, -1), (bx + bw, by + bh, -1, -1)):
        corner(img, x, y, sx, sy)
    return img


BLUE = [(10, 22, 62), (18, 46, 110), (32, 82, 164), (62, 134, 212), (126, 192, 242), (220, 242, 255)]
GREEN = [(8, 34, 18), (16, 70, 34), (32, 114, 52), (72, 164, 76), (142, 212, 122), (228, 250, 206)]
PURPLE = [(30, 10, 54), (62, 24, 104), (104, 48, 158), (154, 88, 208), (206, 152, 240), (246, 224, 255)]
EMBER = [(70, 14, 8), (134, 34, 12), (196, 70, 18), (236, 124, 32), (252, 186, 84), (255, 240, 190)]
TEAL = [(6, 28, 32), (10, 50, 54), (16, 78, 80), (28, 112, 110), (64, 154, 146), (150, 214, 200)]
STEEL = [(36, 42, 58), (70, 80, 100), (112, 124, 146), (160, 172, 190), (208, 216, 228), (244, 248, 252)]
IVORY = [(96, 74, 52), (146, 120, 88), (194, 170, 132), (226, 208, 172), (244, 232, 206), (255, 250, 238)]


def blank(size):
    return Image.new("RGBA", size, (0, 0, 0, 0))


def raise_(img, mask, ramp, r=5, up=1.0, rim=1):
    wash(img, INK, K.grown(mask, rim))
    img.alpha_composite(K.relief(mask, ramp, r, up))


def spin(pts, deg):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return [(x * c - y * s, x * s + y * c) for x, y in pts]


def icon(name, size, cx, cy, r):
    img = blank(size)
    at = lambda pts: outline([(cx + x * r, cy + y * r) for x, y in pts], size, 4)
    dot = lambda x, y, q: K.disc(size, cx + x * r, cy + y * r, q * r)
    if name == "energy":
        raise_(img, at([(0.22, -1), (-0.70, 0.18), (-0.08, 0.18), (-0.26, 1), (0.70, -0.30), (0.08, -0.30), (0.52, -1)]), GOLD, 4)
    elif name == "recharge":
        K.glass(img, cx, cy, r / 16)
    elif name == "mastery":
        raise_(img, at([(math.cos(math.radians(i * 36 - 90)) * (1 if i % 2 == 0 else 0.46), math.sin(math.radians(i * 36 - 90)) * (1 if i % 2 == 0 else 0.46)) for i in range(10)]), GOLD, 6)
    elif name == "level":
        for y, ramp in ((0.30, BLUE), (-0.42, BLUE)):
            raise_(img, at([(-0.82, y + 0.36), (0, y - 0.46), (0.82, y + 0.36), (0.82, y + 0.72), (0, y - 0.02), (-0.82, y + 0.72)]), ramp, 4)
    elif name == "health":
        pts = [(16 * math.sin(t) ** 3 / 17, -(13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)) / 17) for t in np.linspace(0, 2 * math.pi, 60)]
        raise_(img, at(pts), RED, 7)
        wash(img, (255, 255, 255), scaled(dot(-0.42, -0.40, 0.16), 0.7))
    elif name == "power":
        raise_(img, at([(math.cos(math.radians(i * 22.5 - 90)) * (1.05 if i % 4 == 0 else 0.86 if i % 2 == 0 else 0.44), math.sin(math.radians(i * 22.5 - 90)) * (1.05 if i % 4 == 0 else 0.86 if i % 2 == 0 else 0.44)) for i in range(16)]), EMBER, 6)
        img.alpha_composite(K.tint((255, 246, 214), dot(0, 0, 0.26)))
    elif name == "damage":
        for deg in (-42, 42):
            raise_(img, at(spin([(-0.11, 0.42), (-0.11, -0.84), (0, -1.12), (0.11, -0.84), (0.11, 0.42)], deg)), STEEL, 3)
            raise_(img, at(spin([(-0.36, 0.36), (0.36, 0.36), (0.36, 0.54), (-0.36, 0.54)], deg)), GOLD, 2)
            raise_(img, at(spin([(-0.10, 0.54), (0.10, 0.54), (0.10, 0.98), (-0.10, 0.98)], deg)), LEATHER[1:], 2)
    elif name == "grade":
        for deg in (-20, 20):
            raise_(img, at(spin([(-0.24, 0.1), (0.24, 0.1), (0.24, 1.05), (0, 0.84), (-0.24, 1.05)], deg)), RED, 3)
        raise_(img, dot(0, -0.22, 0.72), GOLD, 6)
        wash(img, INK, dot(0, -0.22, 0.46))
        img.alpha_composite(K.relief(at([(math.cos(math.radians(i * 36 - 90)) * (0.42 if i % 2 == 0 else 0.19), -0.22 + math.sin(math.radians(i * 36 - 90)) * (0.42 if i % 2 == 0 else 0.19)) for i in range(10)]), IVORY, 2))
    elif name == "form":
        for i in (-1, 0, 1):
            x = i * 0.56
            raise_(img, at([(x + 0.34, -1.0 + abs(i) * 0.16), (x + 0.24, -0.1), (x - 0.34, 1.0 - abs(i) * 0.16), (x - 0.06, -0.2)]), EMBER, 3)
    elif name == "clock":
        raise_(img, dot(0, 0, 0.98), GOLD, 5)
        wash(img, INK, dot(0, 0, 0.76))
        img.alpha_composite(K.tint((246, 236, 208), dot(0, 0, 0.68)))
        wash(img, INK, strokes(size, [[(cx, cy - 0.46 * r), (cx, cy), (cx + 0.34 * r, cy + 0.18 * r)]], max(1.6, r * 0.13)))
    elif name == "seats":
        raise_(img, at([(-0.84, 0.92), (-0.76, 0.36), (-0.40, 0.08), (0.40, 0.08), (0.76, 0.36), (0.84, 0.92)]), TEAL, 6)
        raise_(img, dot(0, -0.42, 0.48), IVORY, 6)
    elif name == "speed":
        for x in (-0.50, 0.34):
            raise_(img, at([(x - 0.42, -0.86), (x + 0.02, -0.86), (x + 0.62, 0), (x + 0.02, 0.86), (x - 0.42, 0.86), (x + 0.18, 0)]), TEAL, 4)
    elif name == "fruit":
        raise_(img, at([(-0.05, -0.62), (0.18, -0.98), (0.80, -1.02), (0.52, -0.62)]), GREEN, 3)
        raise_(img, dot(0, 0.14, 0.84), PURPLE, 8)
        for a, b, q in ((-0.34, -0.10, 0.30), (0.36, 0.16, 0.30), (-0.20, 0.58, 0.24)):
            pts = [(cx + (a + math.cos(t) * q * t / 8.4) * r, cy + (b + math.sin(t) * q * t / 8.4) * r) for t in np.linspace(1.2, 8.4, 30)]
            wash(img, (244, 214, 255), scaled(strokes(size, [pts], max(1.2, r * 0.09)), 0.9))
    elif name == "skills":
        for x, y, q in ((-0.16, 0.14, 0.92), (0.66, -0.62, 0.40)):
            raise_(img, at([(x + math.cos(math.radians(i * 45 - 90)) * (q if i % 2 == 0 else q * 0.30), y + math.sin(math.radians(i * 45 - 90)) * (q if i % 2 == 0 else q * 0.30)) for i in range(8)]), BLUE, 4)
    elif name == "foes":
        skull = ImageChops.lighter(dot(0, -0.20, 0.80), rounded(size, (cx - 0.46 * r, cy + 0.2 * r, cx + 0.46 * r, cy + 0.98 * r), 0.16 * r))
        raise_(img, skull, IVORY, 6)
        for x in (-0.34, 0.34):
            wash(img, INK, dot(x, -0.10, 0.23))
        wash(img, INK, at([(0, 0.14), (0.13, 0.38), (-0.13, 0.38)]))
        wash(img, INK, strokes(size, [[(cx + x * r, cy + 0.62 * r), (cx + x * r, cy + 0.98 * r)] for x in (-0.2, 0, 0.2)], 1.2))
    elif name == "place":
        pin = ImageChops.lighter(dot(0, -0.32, 0.68), at([(-0.60, -0.02), (0.60, -0.02), (0, 1.04)]))
        raise_(img, pin, RED, 6)
        wash(img, INK, dot(0, -0.32, 0.32))
        img.alpha_composite(K.tint((250, 240, 214), dot(0, -0.32, 0.25)))
    elif name == "regen":
        for a in (0, 180):
            arc = circle(cx, cy, 0.72 * r, 24, a + 24, a + 150)
            m = strokes(size, [arc], r * 0.30)
            t = math.radians(a + 150)
            x, y = math.cos(t) * 0.72, math.sin(t) * 0.72
            tip = at([(x + a_, y + b_) for a_, b_ in spin([(-0.36, 0.06), (0.36, 0.06), (0, 0.62)], a + 150)])
            raise_(img, ImageChops.lighter(m, tip), GREEN, 4)
    else:
        raise_(img, at([(-0.58, -0.80), (0.58, -0.80), (1.0, -0.22), (0, 1.0), (-1.0, -0.22)]), TEAL, 9)
        wash(img, (220, 250, 240), scaled(strokes(size, [[(cx - r, cy - 0.22 * r), (cx + r, cy - 0.22 * r)], [(cx - 0.36 * r, cy - 0.22 * r), (cx, cy + r)], [(cx + 0.36 * r, cy - 0.22 * r), (cx, cy + r)]], 1.0), 0.55))
    return img


def slip(size, seed=2):
    w, h = size
    rng = np.random.default_rng(seed)
    n = 26
    up = [(3 + (w - 7) * i / n, 2.5 + rng.uniform(-0.8, 0.8)) for i in range(n + 1)]
    down = [(3 + (w - 7) * i / n, h - 5 + rng.uniform(-0.9, 0.9)) for i in range(n + 1)]
    m = outline(up + [(w - 4, h * 0.3), (w - 5.2, h * 0.55)] + down[::-1] + [(3.6, h * 0.6), (2.6, h * 0.35)], size)
    img = blank(size)
    wash(img, (52, 26, 10), scaled(soft(ImageChops.offset(m, 1, 3), 2), 0.62))
    img.alpha_composite(K.clip(solid(paper(size, seed, 0.10, 0.8)), m))
    rim = K.ring(m, 1)
    wash(img, (126, 82, 44), scaled(rim, 0.8))
    return img


def fact(name):
    size = (P.FACT[0] * T, P.FACT[1] * T)
    img = slip(size, sum(map(ord, name)))
    x = 10.5 * T
    wash(img, (112, 70, 34), scaled(K.disc(size, x, size[1] * 0.47, 8.3 * T), 0.24))
    img.alpha_composite(icon(P.ICONS.get(name, name), size, x, size[1] * 0.47, 6.4 * T))
    K.write(img, P.CAPTIONS[name], (19.5 * T, 8.4 * T), 23, ((150, 84, 30), (110, 52, 18)), wide=56 * T, ink=(248, 230, 194), rim=0.4, shade=False)
    return img


def face(size, tone, seed, dark=0.0):
    w, h = size
    c, d = np.array(tone["c"]) * 255, np.array(tone["d"]) * 255
    X, Y = grid(size)
    k = np.clip(0.62 - X / w * 0.34 + (0.5 - Y / h) * 0.26 - dark, 0, 1)
    k = np.floor(k * 9) / 9
    return solid(np.array([18, 11, 18]) * (1 - k[..., None]) + (d * 0.55 + c * 0.12) * k[..., None])


def framed(img, body, wide=4, ramp=GOLD):
    inner = K.grown(body, -1)
    img.alpha_composite(K.tint(INK, K.ring(inner, wide + 2)))
    edge = K.ring(inner, wide)
    img.alpha_composite(K.clip(K.relief(edge, ramp, max(2, wide - 1), 1.3), edge))


def banner(size, pic, tone, name, seed=1, tall=30, at=(7, 12.6), room=0.93):
    w, h = size
    strip = blank(size)
    band = pic.convert("RGBA")
    strip.paste(band, (w - band.width, (h - band.height) // 2))
    strip = K.clip(strip, K.fade(size, w - band.width, w - band.width * 0.45))
    img = blank(size)
    body = K.board(size, (1, 1, w - 1, h - 1), 7)
    wash(img, INK, body)
    top = face(size, tone, seed)
    top.alpha_composite(strip)
    under = Image.new("RGBA", size, (8, 5, 10, 255))
    under.putalpha(Image.fromarray(np.repeat((np.clip((np.arange(h) - h * 0.46) / (h * 0.54), 0, 1) * 178).astype(np.uint8)[:, None], w, 1)))
    top.alpha_composite(K.clip(under, K.fade(size, w * 1.05, w * 0.35)))
    img.alpha_composite(K.clip(top, K.grown(body, -1)))
    framed(img, body)
    K.write(img, name, (at[0] * T, at[1] * T), tall, ((255, 252, 240), K.AMBER), wide=int(w * room - at[0] * T), rim=2.0)
    return img


def plain(size, seed=4):
    w, h = size
    img = blank(size)
    body = K.board(size, (1, 1, w - 1, h - 1), 7)
    wash(img, INK, body)
    top = K.planks(size, seed, joints=(h // 2,), dark=0.06)
    shade = Image.new("RGBA", size, (10, 6, 8, 255))
    shade.putalpha(K.fade(size, 0, w, 120))
    top.alpha_composite(shade)
    img.alpha_composite(K.clip(top, K.grown(body, -1)))
    framed(img, body)
    return img


def lit(size, cut=7, k=1.0, shape=None):
    w, h = size
    body = shape or K.board(size, (1, 1, w - 1, h - 1), cut)
    img = blank(size)
    wash(img, (255, 236, 176), scaled(K.grown(body, -1), 0.13 * k))
    edge = K.ring(K.grown(body, -1), 5)
    wash(img, (255, 214, 118), scaled(soft(K.ring(body, 9), 4), 0.75 * k))
    wash(img, (255, 248, 214), scaled(edge, 0.62 * k))
    return K.clip(img, body)


def pushed(size, cut=7, shape=None):
    w, h = size
    return K.tint((10, 6, 8), scaled(shape or K.board(size, (1, 1, w - 1, h - 1), cut), 0.38))


def over(kind):
    size = (P.ROW[0] * T, P.ROW[1] * T)
    w, h = size
    body = K.grown(K.board(size, (1, 1, w - 1, h - 1), 7), -5)
    img = blank(size)
    x = w - 17 * T
    if kind == "active":
        wash(img, (255, 178, 70), scaled(ImageChops.multiply(soft(K.ring(body, 10), 5), body), 0.9))
        img.alpha_composite(icon("mastery", size, x, h * 0.5, 7.4 * T))
        return img
    wash(img, (12, 9, 14), scaled(body, 0.60 if kind == "locked" else 0.46))
    if kind == "locked":
        K.lock(img, x, h * 0.46, 1.25)
    else:
        K.glass(img, x, h * 0.5, 1.25)
    return img


def act(name):
    size = (P.ACT[2] * T, P.ACT[3] * T)
    w, h = size
    tone = {"picked": (LEATHER, 0.1), "leave": (RED, 0.0), "pack": (RED, 0.0), "nobars": (LEATHER, 0.1), "manage": (PURPLE, 0.0)}.get(name, (TEAL, 0.0))[0]
    img = blank(size)
    body = K.board(size, (2, 2, w - 2, h - 5), 9)
    wash(img, (46, 22, 8), scaled(soft(ImageChops.offset(body, 1, 4), 3), 0.7))
    wash(img, INK, K.grown(body, 1))
    X, Y = grid(size)
    n = fbm(X / 44, Y / 13, 7) - 0.5
    img.alpha_composite(K.clip(solid(pick(tone, 0.52 - (Y / h - 0.3) * 0.42 + n * 0.12)), body))
    framed(img, body, 5)
    K.write(img, P.ACTS[name], (w / 2, h * 0.60), 31, ((255, 252, 236), (250, 214, 138)), wide=int(w * 0.84), anchor="m", rim=2.0)
    for x in (6.2 * T, w - 6.2 * T):
        K.nail(img, x, h * 0.46, 3.0)
    return img


def back_shape(size):
    w, h = size
    y1 = h - 4
    return outline([(3, y1 / 2 + 1), (12 * T / 2, 3), (w - 3, 3), (w - 6 * T / 1.6, y1 / 2 + 1), (w - 3, y1), (12 * T / 2, y1)], size)


def back():
    size = (P.BACK[2] * T, P.BACK[3] * T)
    w, h = size
    body = back_shape(size)
    img = blank(size)
    wash(img, (46, 18, 8), scaled(soft(ImageChops.offset(body, 1, 4), 3), 0.7))
    wash(img, INK, K.grown(body, 1))
    X, Y = grid(size)
    img.alpha_composite(K.clip(solid(pick(RED, 0.50 + 0.16 * np.sin(X / 13 + 0.4) - (Y / h - 0.4) * 0.34)), body))
    seam = K.ring(K.grown(body, -4), 2)
    dash = mask_of(((X + Y) % 11 < 7) * 255.0)
    wash(img, (250, 206, 122), ImageChops.multiply(seam, dash))
    K.write(img, "Back", (w * 0.52, h * 0.60), 32, ((255, 250, 232), (250, 212, 140)), anchor="m", rim=2.0)
    return img


def close(hot=False):
    size = (P.CLOSE[2] * T, P.CLOSE[3] * T)
    c = size[0] / 2
    img = blank(size)
    wash(img, (6, 3, 4), scaled(soft(K.disc(size, c + 1, c + 4, c - 7), 3), 0.8))
    raise_(img, K.disc(size, c, c, c - 6), GOLD, 7, 1.1, 2)
    wash(img, INK, K.disc(size, c, c, c - 13))
    img.alpha_composite(K.relief(K.disc(size, c, c, c - 15), EMBER if hot else RED, 9, 0.9))
    q = (c - 15) * 0.52
    m = strokes(size, [[(c - q, c - q), (c + q, c + q)], [(c + q, c - q), (c - q, c + q)]], 5.4)
    raise_(img, m, IVORY, 3, 1.0, 1)
    return img


def bar(n):
    size = (P.BAR[2] * T, P.BAR[3] * T)
    w, h = size
    img = blank(size)
    body = K.board(size, (1, 1, w - 1, h - 1), 8)
    wash(img, INK, body)
    hole = K.grown(body, -5)
    wash(img, (30, 17, 16), hole)
    if n:
        X, Y = grid(size)
        long = 6 + (w - 12) * n / P.BAR_STEPS
        v = np.clip(1 - np.abs(Y / h - 0.36) * 1.9, 0, 1)
        fill = solid(pick(EMBER, 0.24 + np.floor(v * 6) / 6 * 0.62))
        m = ImageChops.multiply(hole, mask_of(np.clip(long - X, 0, 1) * 255))
        img.alpha_composite(K.clip(fill, m))
        if n < P.BAR_STEPS:
            wash(img, (255, 244, 206), ImageChops.multiply(hole, mask_of(np.clip(1.6 - np.abs(X - long + 1.6), 0, 1) * 255)))
    framed(img, body, 3)
    return img


def frame():
    size = (P.FRAME[2] * T, P.FRAME[3] * T)
    w, h = size
    m = 6 * T
    img = blank(size)
    hole = rounded(size, (m, m, w - m, h - m), 3)
    body = rounded(size, (3, 2, w - 3, h - 5), 6)
    ring = ImageChops.subtract(body, hole)
    wash(img, (44, 20, 6), scaled(ImageChops.subtract(soft(ImageChops.offset(body, 1, 5), 4), hole), 0.8))
    wash(img, INK, ImageChops.subtract(K.grown(body, 1), hole))
    wood = K.planks(size, 21)
    img.alpha_composite(K.clip(wood, ring))
    img.alpha_composite(K.clip(K.relief(ring, [(20, 10, 6), (48, 25, 14), (92, 54, 30), (140, 90, 50), (188, 132, 78), (222, 172, 110)], 8, 1.0), scaled(ring, 0.55)))
    gold = ImageChops.subtract(rounded(size, (m - 5, m - 5, w - m + 5, h - m + 5), 5), hole)
    wash(img, INK, K.ring(rounded(size, (m - 7, m - 7, w - m + 7, h - m + 7), 6), 2))
    img.alpha_composite(K.relief(gold, GOLD, 3, 1.2))
    outer = K.ring(body, 3)
    img.alpha_composite(K.relief(outer, GOLD, 2, 1.1))
    lip = ImageChops.subtract(K.grown(ImageChops.invert(hole), 5), ImageChops.invert(hole))
    wash(img, (8, 4, 6), scaled(soft(lip, 2), 0.62))
    for x, sx in ((0, 1), (w, -1)):
        for y, sy in ((0, 1), (h - 3, -1)):
            s = 13 * T
            pts = [(1, 1), (s, 1), (s * 1.06, s * 0.16), (s * 0.72, s * 0.40), (s * 0.40, s * 0.72), (s * 0.16, s * 1.06), (1, s)]
            c = outline([(x + sx * a, y + sy * b) for a, b in pts], size)
            c = ImageChops.multiply(c, K.grown(body, 1))
            wash(img, INK, ImageChops.multiply(K.grown(c, 2), K.grown(body, 1)))
            img.alpha_composite(K.relief(c, GOLD, 6, 1.0))
            K.nail(img, x + sx * s * 0.30, y + sy * s * 0.30, 4.2)
    return img


def titled(pic, name, sub, tone):
    size = (int(P.PLATE[2] * P.PLATE_T), int(P.PLATE[3] * P.PLATE_T))
    w, h = size
    img = pic.convert("RGBA").resize(size, Image.Resampling.LANCZOS)
    X, Y = grid(size)
    edge = np.clip(np.hypot((X / w - 0.5) * 1.05, (Y / h - 0.47) * 0.95) - 0.40, 0, 1) * 1.5
    foot = np.clip((Y / h - 0.60) / 0.34, 0, 1) ** 1.2 * 0.86
    c = np.array(tone["d"]) * 255 * 0.16 + np.array([8, 5, 10])
    img.alpha_composite(solid(np.broadcast_to(c, (h, w, 3)).copy(), np.clip(np.maximum(edge, foot), 0, 0.94) * 255))
    if name:
        K.write(img, name, (w / 2, h * (0.865 if sub else 0.92)), 41, ((255, 250, 232), (250, 190, 84)), wide=int(w * 0.90), anchor="m", rim=2.6)
    if sub:
        K.write(img, sub, (w / 2, h * 0.958), 20, ((250, 234, 200), (232, 204, 156)), wide=int(w * 0.9), anchor="m", rim=1.4)
    return img


def poster(view):
    size = (P.POSTER[2] * T, P.POSTER[3] * T)
    w, h = size
    rng = np.random.default_rng(6)
    n = 46
    edge = lambda a, b, k: [a + (b - a) * i / n for i in range(n + 1)] if k else None
    xs, ys = edge(7, w - 8, 1), edge(6, h - 10, 1)
    jag = lambda: rng.uniform(-1.8, 1.8)
    pts = [(x, 6 + jag()) for x in xs] + [(w - 8 + jag(), y) for y in ys] + [(x, h - 10 + jag()) for x in xs[::-1]] + [(7 + jag(), y) for y in ys[::-1]]
    m = outline(pts, size)
    img = blank(size)
    wash(img, (44, 20, 6), scaled(soft(ImageChops.offset(m, 2, 6), 6), 0.72))
    col = paper(size, 17, 0.02, 0.9)
    X, Y = grid(size)
    rough = np.clip(np.asarray(soft(ImageChops.invert(m), 13), float) / 255 * 1.5 - 0.05 + (fbm(X / 24, Y / 24, 8) - 0.5) * 0.3, 0, 1)
    sheet = solid(col * (1 - rough * 0.42)[..., None])
    fold = np.exp(-((Y - h * 0.53) / 2.2) ** 2) * 0.10 + np.exp(-((X - w * 0.5) / 2.2) ** 2) * 0.06
    wash(sheet, (90, 50, 22), mask_of(fold * 255))
    img.alpha_composite(K.clip(sheet, m))
    img.alpha_composite(border(size, (15, 14, w - 16, h - 18), 0.8))
    ox, oy = P.POSTER[0], P.POSTER[1]
    K.write(img, "Captain", (w / 2, 20.5 * T), 58, (BLOOD, (92, 16, 14)), wide=int(w * 0.76), anchor="m", ink=(246, 222, 178), rim=1.0, shade=False)
    for sx in (-1, 1):
        x = w / 2 + sx * 62 * T
        img.alpha_composite(K.tint(BLOOD, K.disc(size, x, 16 * T, 2.0 * T)))
        wash(img, BLOOD, strokes(size, [[(x + 3 * T, 16 * T), (x + 8 * T, 16 * T)], [(x - 3 * T, 16 * T), (x - 8 * T, 16 * T)]], 2.4))
    x, y, ww, wh = ((P.WINDOW[0] - ox) * T, (P.WINDOW[1] - oy) * T, P.WINDOW[2] * T, P.WINDOW[3] * T)
    wash(img, (70, 36, 16), rounded(size, (x - 5, y - 5, x + ww + 5, y + wh + 5), 2))
    wash(img, (232, 204, 150), rounded(size, (x - 3, y - 3, x + ww + 3, y + wh + 3), 2))
    img.paste(view.convert("RGBA").resize((ww, wh), Image.Resampling.LANCZOS), (x, y))
    inside = Image.new("L", size, 0)
    inside.paste(255, (x, y, x + ww, y + wh))
    wash(img, (20, 8, 10), scaled(ImageChops.multiply(inside, soft(ImageChops.invert(inside), 9)), 0.9))
    wash(img, SEPIA, scaled(strokes(size, [[(30, h - 13 * T), (w / 2 - 26, h - 13 * T)], [(w / 2 + 26, h - 13 * T), (w - 30, h - 13 * T)]], 2.0), 0.7))
    img.alpha_composite(rose(size, w // 2, h - 13 * T, 7 * T, SEPIA, 0.8))
    for cx in (15 * T / 3 + 12, w - 15 * T / 3 - 12):
        spot(img, cx + (6 if cx < w / 2 else -6), 22, 3.0 * T)
    return img


def heading():
    size = (P.HEADING[2] * T, P.HEADING[3] * T)
    w, h = size
    img = blank(size)
    K.write(img, "TruePiece", (w * 0.035, h * 0.66), 58, ((176, 44, 30), (112, 18, 16)), ink=(248, 226, 182), rim=1.2, shade=False)
    x = w * 0.045 + K.measure("TruePiece", 58) + 14
    K.write(img, "Logbook", (x, h * 0.66), 40, ((104, 60, 28), (62, 32, 16)), wide=int(w - x - 14), ink=(248, 226, 182), rim=0.8, shade=False)
    y = h * 0.86
    wash(img, SEPIA, scaled(strokes(size, [[(8, y), (w / 2 - 18, y)], [(w / 2 + 18, y), (w - 8, y)]], 1.8), 0.85))
    for dx, r in ((0, 5.4), (-13, 2.8), (13, 2.8)):
        wash(img, BLOOD, outline([(w / 2 + dx, y - r), (w / 2 + dx + r, y), (w / 2 + dx, y + r), (w / 2 + dx - r, y)], size))
    return img


def flourish():
    size = (P.WIDE[0] * T, P.WIDE[1] * T)
    w, h = size
    img = blank(size)
    y = h * 0.5
    lines = []
    for s in (-1, 1):
        lines.append([(w / 2 + s * 34, y), (w / 2 + s * 150, y)])
        lines.append([(w / 2 + s * (150 + math.sin(t) * 15), y - 15 + math.cos(t) * 15) for t in np.linspace(0, 4.6, 24)])
        lines.append([(w / 2 + s * (34 + 10 * math.cos(t) * (1 - t / 9)), y + 10 * math.sin(t) * (1 - t / 9)) for t in np.linspace(0, 8, 40)])
    wash(img, SEPIA, scaled(strokes(size, lines, 2.0), 0.72))
    wash(img, BLOOD, scaled(outline([(w / 2, y - 9), (w / 2 + 9, y), (w / 2, y + 9), (w / 2 - 9, y)], size), 0.9))
    return img


def upright(colors):
    row = np.array([(*c, 255) if c else (0, 0, 0, 0) for c in colors], np.uint8)
    return Image.fromarray(np.repeat(row[None, :, :], 6, 0))


def knob():
    g = GOLD
    return upright([None, INK, g[1], g[2], g[3], g[4], g[-1], g[-1], g[4], g[3], g[2], g[1], g[0], INK, None])


def rail():
    return upright([None] * 5 + [(150, 104, 62), (112, 70, 36), (92, 54, 28), (112, 70, 36), (150, 104, 62)] + [None] * 5)


def lamp():
    size = (200, 120)
    X, Y = grid(size)
    w, h = size
    d = np.hypot((X / w - 0.5) * 1.25, (Y / h - 0.46) * 1.35)
    inside = np.clip((0.485 - np.abs(X / w - 0.5)) * 40, 0, 1) * np.clip((0.46 - np.abs(Y / h - 0.5)) * 40, 0, 1)
    return solid(np.broadcast_to(np.array([255.0, 206.0, 120.0]), (h, w, 3)).copy(), np.clip(0.60 - d, 0, 1) ** 1.4 * 74 * inside)


def desk():
    keep = 2
    size = (P.BOARD[0] * keep, P.BOARD[1] * keep)
    w, h = size
    img = blank(size)
    body = K.board(size, (6, 5, w - 6, h - 8), 12)
    wash(img, (4, 2, 4), scaled(soft(ImageChops.offset(K.grown(body, 2), 0, 5), 6), 0.8))
    wash(img, INK, K.grown(body, 1))
    top = K.planks(size, 31, joints=tuple(range(54, h, 62)), dark=0.12)
    X, Y = grid(size)
    dim = np.clip(np.hypot((X / w - 0.5) * 1.2, (Y / h - 0.46) * 1.1) - 0.18, 0, 1) * 0.9
    wash(top, (10, 6, 10), mask_of((0.34 + dim * 0.6) * 255))
    img.alpha_composite(K.clip(top, body))
    framed(img, body, 5)
    x, y, ww, wh = (v * keep for v in P.FORM)
    m = rounded(size, (x - 5, y - 4, x + ww + 5, y + wh + 4), 8)
    wash(img, (8, 5, 9), scaled(m, 0.58))
    wash(img, (214, 158, 74), scaled(K.ring(m, 1), 0.65))
    for cx, cy in ((22, 21), (w - 22, 21), (22, h - 24), (w - 22, h - 24)):
        K.nail(img, cx, cy, 5)
    return img
