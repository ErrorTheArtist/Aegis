#!/usr/bin/env python3
import math
import random

import gen_nika as GN
from PIL import Image

from tp_kit import Atlas, Geo, RP, blend, bx, clamp01, fixed_flip, jitter, mix, noise_fill, put, save, smooth, turned, wjson

F = GN.F
GOLD = (250, 216, 40)
GOLD_L = (255, 241, 128)
GOLD_D = (212, 168, 18)
GOLD_DEEP = (136, 108, 6)
OLIVE = (72, 64, 4)
OLIVE_L = (114, 98, 8)
SHINE = (255, 252, 212)
IVORY = (252, 248, 226)
CURL = (238, 202, 34)
CURL_L = (255, 240, 116)
CURL_D = (116, 96, 8)
PETAL_A = (255, 232, 160)
PETAL_B = (255, 248, 238)
PETAL_C = (240, 140, 176)
SKULL = GN.SKULL
TILE = 64
DENS = 4
RING_SEGS = 18
RING_R = 8.0
LOTUS = [(8, 4.0, 13.0, 5.4, 64, 0), (8, 3.0, 10.0, 4.6, 44, 22.5), (6, 1.8, 7.0, 3.6, 22, 15)]
PAL = {"base": GOLD, "light": GOLD_L, "dark": GOLD_D, "line": GOLD_DEEP, "cuff": GOLD_D}
FRAME = (-5.0, 33.15, 10.0)
FK = 32 / FRAME[2]
FRONT = SKULL[0][2]
SINK = 0.15
T_LIT = mix(GOLD, GOLD_L, 0.6)
T_SIDE = mix(GOLD, GOLD_D, 0.62)
T_SHADE = mix(GOLD_D, GOLD_DEEP, 0.4)
T_DEEP = mix(GOLD_DEEP, OLIVE, 0.45)
RELIEF = [((-2.5, 2.5, 24.4, 25.5), 0.36, 0.0, "shadow", "shadow", "shadow"),
          ((-3.05, 3.05, 25.6, 26.95), 0.46, 0.0, "skin_up", "shadow", "skin_side"),
          ((-1.9, 1.9, 23.3, 24.2), 0.56, 0.0, "skin_up", "shadow", "skin_side"),
          ((-2.6, 2.6, 24.08, 24.48), 0.64, 0.0, "shadow", "shadow", "skin_side"),
          ((-2.7, 2.7, 25.45, 25.85), 0.68, 0.0, "skin_up", "shadow", "skin_side"),
          ((-0.55, 0.55, 27.3, 29.05), 0.78, 0.0, "skin_up", "shadow", "skin_side"),
          ((-1.65, 1.65, 26.9, 27.3), 0.98, 0.0, "skin_up", "shadow", "skin_side"),
          ((-1.65, 1.65, 26.25, 26.9), 0.98, 0.46, None, "nostrils", "skin_side"),
          ((-0.7, 0.7, 26.4, 27.75), 1.22, 0.0, "skin_up", "shadow", "skin_side")]
CHEEK = ((-4.25, -1.55, 26.55, 27.6), 0.52)
BROW_BOX = (-4.3, -0.42, 29.38, 0.84, 0.7, 15)
KNOT = (1.5, 1.04, 0.84)
RIDGE_BOX = (-4.4, -0.3, 29.25, 1.15, 0.42)
FRINGE = ((-3.3, 3.3, 31.95, 33.05), 0.18)
TEMPLE = ((-4.92, -3.45, 30.3, 32.95), 0.1)
SIDELOCK = ((-4.92, -4.36, 25.9, 30.3), 0.14)
LOCK_TOP = [(-0.95, 31.95), (1.05, 31.95), (1.55, 31.42), (1.88, 30.72), (2.02, 30.08)]
LOCK_BOT = [(-0.95, 31.95), (0.0, 31.38), (0.85, 30.88), (1.5, 30.42), (2.02, 30.08)]
TUFTS = [(-2.3, 0.28), (-1.0, -0.22), (0.4, 0.3), (1.75, -0.26)]
HAIR_BACK = 0.8
EYE_U = [(-3.62, 28.28), (-3.0, 28.47), (-2.3, 28.52), (-1.65, 28.36), (-1.05, 28.06)]
EYE_L = [(-3.62, 28.28), (-3.05, 27.94), (-2.35, 27.83), (-1.65, 27.87), (-1.05, 28.06)]
FOLD = [(-1.62, 27.0), (-2.05, 26.4), (-2.55, 25.8), (-2.92, 25.1), (-3.05, 24.35)]
AFRO = [(28.15, 30.35, 6.25, -4.15, 5.45), (30.2, 32.45, 6.6, -4.3, 5.85), (32.3, 34.1, 6.2, -4.0, 5.55),
        (33.95, 35.3, 5.3, -3.3, 4.85), (35.15, 36.1, 3.7, -2.1, 3.55), (25.55, 28.45, 5.4, 0.75, 5.2)]
EAR = ((4.65, 22.4, -2.5), (1.35, 6.8, 3.0))
LOBE = ((4.7, 21.6, -2.2), (1.55, 1.3, 2.4))
EAR_PIVOT = (4.65, 25.8, -2.5)
EAR_FLARE = 20
BELLY_C = (14.7, 6.2, 8.1, 6.6)
BELLY_BACK = -3.1
BELLY_SLABS = 11
G_ROPE = [(8.85, 10.55), (10.25, 12.05), (11.6, 13.3)]
ROPE_BACK = (5.3, 4.25)
LIGHT = (-0.45, 0.62, -0.64)
WING_TOP = [(-7.4, 26.6), (-10.0, 26.7), (-12.5, 26.5), (-15.0, 25.8), (-16.9, 24.6), (-18.4, 22.9), (-19.7, 20.5),
            (-20.6, 17.8), (-21.1, 14.8), (-21.4, 12.4)]
WING_BOT = [(-7.4, 19.4), (-10.0, 20.0), (-12.2, 20.6), (-15.0, 19.9), (-16.6, 18.8), (-17.8, 17.3), (-19.1, 15.6),
            (-20.0, 14.2), (-21.4, 12.4)]
WING_FRAME = (-21.6, 27.0, 14.4, 14.8)
WING_COLS = 14
SLEEVE = ((-8.8, 24.6, 4.6), -32.0, 7.6, 26.0, 5.8)


def lines(px, n, w, h, pts, width, col, k=1.0, mirror=None):
    sets = [pts] + ([[(mirror - x, y) for x, y in pts]] if mirror is not None else [])
    sx, sy = n / w, n / h
    xs = [x for p in sets for x, _ in p]
    ys = [y for p in sets for _, y in p]
    for x in range(max(0, int((min(xs) - width - 1) * sx)), min(n, int((max(xs) + width + 1) * sx) + 1)):
        for y in range(max(0, int((min(ys) - width - 1) * sy)), min(n, int((max(ys) + width + 1) * sy) + 1)):
            u, v = (x + 0.5) / sx, (y + 0.5) / sy
            d = min(GN.path_d(u, v, p) for p in sets)
            a = k * clamp01((width - d) * min(sx, sy) + 0.5)
            if a > 0:
                blend(px, x, y, col, a)


def oval(px, n, w, h, cx, cy, rx, ry, col, k=1.0, soft=0.0, mirror=None):
    sx, sy = n / w, n / h
    for c in [cx] + ([mirror - cx] if mirror is not None else []):
        for x in range(max(0, int((c - rx - 1) * sx)), min(n, int((c + rx + 1) * sx) + 1)):
            for y in range(max(0, int((cy - ry - 1) * sy)), min(n, int((cy + ry + 1) * sy) + 1)):
                d = math.hypot(((x + 0.5) / sx - c) / rx, ((y + 0.5) / sy - cy) / ry)
                a = k * (clamp01((1 - d) / soft) if soft else clamp01((1 - d) * min(rx * sx, ry * sy) + 0.5))
                if a > 0:
                    blend(px, x, y, col, a)


def crescent(px, n, w, h, outer, inner, col, k=1.0):
    (cx, cy, rx, ry), (ix, iy, irx, iry) = outer, inner
    sx, sy = n / w, n / h
    for x in range(max(0, int((cx - rx - 1) * sx)), min(n, int((cx + rx + 1) * sx) + 1)):
        for y in range(max(0, int((cy - ry - 1) * sy)), min(n, int((cy + ry + 1) * sy) + 1)):
            u, v = (x + 0.5) / sx, (y + 0.5) / sy
            do = math.hypot((u - cx) / rx, (v - cy) / ry)
            di = math.hypot((u - ix) / irx, (v - iy) / iry)
            a = clamp01((1 - do) * rx * sx + 0.5) * clamp01((di - 1) * irx * sx + 0.5)
            if a > 0:
                blend(px, x, y, col, k * a)


def interp(pts, u):
    if u <= pts[0][0]:
        return pts[0][1]
    for (u0, v0), (u1, v1) in zip(pts, pts[1:]):
        if u <= u1:
            return v0 + (v1 - v0) * (u - u0) / (u1 - u0)
    return pts[-1][1]


def band(px, n, w, h, top, bot, col, k=1.0, mirror=None):
    sx, sy = n / w, n / h
    pairs = [(top, bot)]
    if mirror is not None:
        pairs.append(([(mirror - x, y) for x, y in top[::-1]], [(mirror - x, y) for x, y in bot[::-1]]))
    for t, b in pairs:
        lo, hi = max(t[0][0], b[0][0]), min(t[-1][0], b[-1][0])
        for x in range(max(0, int(lo * sx)), min(n, int(hi * sx) + 1)):
            u = (x + 0.5) / sx
            if not lo <= u <= hi:
                continue
            ta, tb = interp(t, u), interp(b, u)
            for y in range(max(0, int(ta * sy) - 1), min(n, int(tb * sy) + 2)):
                v = (y + 0.5) / sy
                a = k * clamp01(min(v - ta, tb - v) * sy + 0.5)
                if a > 0:
                    blend(px, x, y, col, a)


def shade(px, n, fn, col):
    for x in range(n):
        for y in range(n):
            a = fn((x + 0.5) / n, (y + 0.5) / n)
            if a > 0:
                blend(px, x, y, col, a)


def paint_gold(base=GOLD, light=GOLD_L, dark=GOLD_D, shine=0.4):
    def p(tile, rnd):
        n = tile.size[0]
        k = n / 32
        px = tile.load()
        for x in range(n):
            for y in range(n):
                put(px, x, y, jitter(mix(light, base, smooth(0.15 + 0.75 * y / (n - 1))) + (255,), rnd, 0.016))
        for _ in range(int(8 * k)):
            cx, cy, r = rnd.uniform(0, n), rnd.uniform(0, n), rnd.uniform(2, 5) * k
            for x in range(int(cx - r), int(cx + r) + 1):
                for y in range(int(cy - r), int(cy + r) + 1):
                    d = math.hypot(x - cx, y - cy) / r
                    if d < 1:
                        blend(px, x % n, y % n, dark, 0.13 * (1 - d))
        for _ in range(int(5 * k)):
            cx, cy, r = rnd.uniform(0, n), rnd.uniform(0, n), rnd.uniform(1.5, 3.5) * k
            for x in range(int(cx - 2 * r), int(cx + 2 * r) + 1):
                for y in range(int(cy - r), int(cy + r) + 1):
                    d = math.hypot((x - cx) * 0.5, y - cy) / r
                    if d < 1:
                        blend(px, x % n, y % n, SHINE, shine * (1 - d) ** 2)
    return p


def curl_at(px, n, cx, cy, r, mask=None):
    for x in range(int(math.floor(cx - r - 1)), int(math.ceil(cx + r + 1)) + 1):
        for y in range(int(math.floor(cy - r - 1)), int(math.ceil(cy + r + 1)) + 1):
            xx, yy = x % n, y % n
            if mask and not mask(xx, yy):
                continue
            dx, dy = x + 0.5 - cx, y + 0.5 - cy
            d = math.hypot(dx, dy) / r
            if d > 1:
                continue
            c = mix(CURL_L, CURL, smooth(min(1.0, math.hypot(dx + r * 0.4, dy + r * 0.4) / (r * 1.25))))
            a = math.atan2(dy, dx) / (2 * math.pi)
            if r > 2.0 and d > 0.3 and abs(((a + d * 1.1) % 1) - 0.5) < 0.15:
                c = mix(c, CURL_D, 0.5)
            if d > 0.8:
                c = mix(c, CURL_D, 0.6)
            put(px, xx, yy, c)


def paint_afro(tile, rnd):
    n = tile.size[0]
    px = tile.load()
    noise_fill(tile, rnd, CURL_D, 0.04)
    r = 1.25 * n / 32
    cols = max(1, int(round(n / (2.04 * r))))
    sx = n / cols
    rows = max(2, int(round(n / (sx * 0.866))) // 2 * 2)
    sy = n / rows
    for j in range(rows):
        for i in range(cols):
            curl_at(px, n, (i + (0.5 if j % 2 else 0.0)) * sx + rnd.uniform(-0.15, 0.15) * r,
                    (j + 0.5) * sy + rnd.uniform(-0.15, 0.15) * r, r * rnd.uniform(0.92, 1.08))


def hair_at(px, x, y, u, v, rnd):
    t = math.sin(u * 4.7 + math.sin(v * 0.9) * 1.6)
    put(px, x, y, jitter(mix(OLIVE, OLIVE_L, 0.4 * max(0.0, t)) + (255,), rnd, 0.03))


def paint_hair(tile, rnd):
    n = tile.size[0]
    px = tile.load()
    for x in range(n):
        for y in range(n):
            hair_at(px, x, y, (x + 0.5) * 32 / n, (y + 0.5) * 32 / n, rnd)


def fp(x, y):
    return ((x - FRAME[0]) * FK, (FRAME[1] - y) * FK)


def fps(pts):
    return [fp(x, y) for x, y in pts]


def in_lock(x, y):
    return LOCK_TOP[0][0] <= x <= LOCK_TOP[-1][0] and interp(LOCK_BOT, x) < y < interp(LOCK_TOP, x)


def head_hair(x, y):
    ax = abs(x)
    side = y > 25.9 and ax > 4.36 + 0.4 * max(0.0, 26.6 - y)
    return y > 31.95 - 1.65 * smooth((ax - 2.65) / 0.8) or side or in_lock(x, y)


def ridge_low(x):
    x0, x1, yc, t, d = RIDGE_BOX
    tilt = math.radians(BROW_BOX[5])
    return yc + ((x0 + x1) / 2 + abs(x)) * math.tan(tilt) - t / 2 / math.cos(tilt)


def soft_step(e, n):
    return clamp01(e * n / FRAME[2] + 0.5)


def face_tone(x, y, n):
    ax = abs(x)
    c = GOLD
    c = mix(c, T_LIT, 0.55 * smooth((y - 29.95) / 0.35) * smooth((3.0 - ax) / 0.5))
    jaw = 3.3 + 0.36 * (y - 23.45) if y < 26.3 else 9.0
    c = mix(c, T_SIDE, 0.92 * max(soft_step(ax - 4.42, n), soft_step(ax - jaw, n)))
    c = mix(c, T_SIDE, 0.8 * soft_step(23.72 - y, n))
    lo = ridge_low(x)
    eye = soft_step(ax - 0.55, n) * soft_step(4.3 - ax, n)
    c = mix(c, T_SHADE, 0.55 * soft_step(y - 27.72, n) * soft_step(lo - y, n) * eye)
    c = mix(c, T_SHADE, 0.5 * soft_step(ax - 1.6, n) * soft_step(2.05 - ax, n) * soft_step(y - 26.3, n) * soft_step(27.3 - y, n))
    c = mix(c, T_SIDE, 0.55 * soft_step(ax - 2.95, n) * soft_step(26.5 - y, n))
    c = mix(c, T_DEEP, 0.6 * soft_step(y - lo + 0.25, n) * soft_step(lo + 0.05 - y, n) * eye)
    c = mix(c, T_SHADE, 0.5 * soft_step(y - 26.3, n) * soft_step(26.55 - y, n) * soft_step(ax - 3.05, n) * soft_step(4.25 - ax, n))
    c = mix(c, T_SHADE, 0.6 * soft_step(y - 25.85, n) * soft_step(26.25 - y, n) * soft_step(1.5 - ax, n))
    c = mix(c, T_DEEP, 0.75 * soft_step(y - 23.86, n) * soft_step(24.08 - y, n) * soft_step(2.2 - ax, n))
    return c


def paint_face(tile, rnd):
    rnd = random.Random(7781)
    n = tile.size[0]
    px = tile.load()
    for tx in range(n):
        for ty in range(n):
            x, y = FRAME[0] + (tx + 0.5) / n * FRAME[2], FRAME[1] - (ty + 0.5) / n * FRAME[2]
            put(px, tx, ty, jitter(face_tone(x, y, n) + (255,), rnd, 0.01))
    W = 32
    oval(px, n, W, W, *fp(0, 23.85), 0.85 * FK, 0.22 * FK, T_LIT, 0.6)
    band(px, n, W, W, fps(EYE_U), fps(EYE_L), mix(IVORY, (255, 255, 255), 0.5), 1.0, 32)
    oval(px, n, W, W, *fp(-2.15, 28.12), 0.21 * FK, 0.21 * FK, OLIVE, 1.0, mirror=32)
    lines(px, n, W, W, fps([(-3.85, 28.2)] + EYE_U), 0.075 * FK, OLIVE, 1.0, 32)
    lines(px, n, W, W, fps(EYE_L), 0.035 * FK, OLIVE, 0.8, 32)
    lines(px, n, W, W, fps([(-3.7, 27.5), (-3.0, 27.35), (-2.2, 27.38), (-1.65, 27.5)]), 0.045 * FK, OLIVE, 0.85, 32)
    lines(px, n, W, W, fps([(-3.4, 27.2), (-2.6, 27.08), (-2.0, 27.12)]), 0.035 * FK, OLIVE, 0.6, 32)
    for a, b in (((-3.68, 28.32), (-4.18, 28.58)), ((-3.7, 28.22), (-4.24, 28.18)), ((-3.62, 28.1), (-4.08, 27.82))):
        lines(px, n, W, W, fps([a, b]), 0.035 * FK, OLIVE, 0.8, 32)
    lines(px, n, W, W, fps([(-0.38, 28.45), (0.38, 28.45)]), 0.035 * FK, OLIVE, 0.7)
    lines(px, n, W, W, fps([(0, 27.85), (0, 28.95)]), 0.09 * FK, SHINE, 0.55)
    oval(px, n, W, W, *fp(0, 27.25), 0.3 * FK, 0.2 * FK, SHINE, 0.55)
    oval(px, n, W, W, *fp(-1.05, 26.4), 0.32 * FK, 0.12 * FK, OLIVE, 0.95, mirror=32)
    lines(px, n, W, W, fps([(-1.58, 27.05), (-1.45, 26.6), (-1.2, 26.32)]), 0.045 * FK, OLIVE, 0.85, 32)
    lines(px, n, W, W, fps([(-1.75, 27.15)] + FOLD[1:]), 0.1 * FK, OLIVE, 1.0, 32)
    lines(px, n, W, W, fps([(-2.55, 24.6), (-2.45, 24.0), (-2.1, 23.58), (-1.5, 23.33)]), 0.065 * FK, OLIVE, 0.9, 32)
    band(px, n, W, W, fps([(-2.48, 25.47), (2.48, 25.47)]), fps([(-2.48, 24.45), (2.48, 24.45)]), IVORY)
    band(px, n, W, W, fps([(-2.48, 25.47), (2.48, 25.47)]), fps([(-2.48, 25.3), (2.48, 25.3)]), GOLD_D, 0.25)
    oval(px, n, W, W, *fp(-2.4, 24.95), 0.35 * FK, 0.5 * FK, T_SHADE, 0.5, soft=1.0, mirror=32)
    for x0 in (0.0, 0.8, -0.8, 1.58, -1.58, 2.22, -2.22):
        lines(px, n, W, W, fps([(x0, 24.98), (x0, 25.47)]), 0.035 * FK, OLIVE, 0.9)
    for x0 in (0.4, -0.4, 1.2, -1.2, 1.95, -1.95):
        lines(px, n, W, W, fps([(x0, 24.45), (x0, 24.95)]), 0.035 * FK, OLIVE, 0.9)
    lines(px, n, W, W, fps([(-2.48, 24.96), (2.48, 24.96)]), 0.045 * FK, OLIVE)
    lines(px, n, W, W, fps([(-2.48, 24.45), (-2.48, 25.47), (2.48, 25.47), (2.48, 24.45), (-2.48, 24.45)]), 0.06 * FK, OLIVE)
    lines(px, n, W, W, fps([(-2.5, 25.2), (-2.8, 25.42)]), 0.04 * FK, OLIVE, 0.8, 32)
    lines(px, n, W, W, fps([(-2.5, 24.65), (-2.78, 24.4)]), 0.04 * FK, OLIVE, 0.8, 32)
    lines(px, n, W, W, fps([(0, 23.42), (0, 23.75)]), 0.045 * FK, OLIVE, 0.75)
    lines(px, n, W, W, fps([(0, 29.2), (0, 30.25)]), 0.055 * FK, OLIVE)
    lines(px, n, W, W, fps([(0, 30.25), (-0.7, 30.85)]), 0.05 * FK, OLIVE, 0.9, 32)
    lines(px, n, W, W, fps([(-0.32, 29.25), (-0.36, 29.85)]), 0.035 * FK, OLIVE, 0.7, 32)
    for tx in range(n):
        for ty in range(n):
            u, v = (tx + 0.5) * W / n, (ty + 0.5) * W / n
            x, y = FRAME[0] + u / FK, FRAME[1] - v / FK
            if head_hair(x, y):
                hair_at(px, tx, ty, u, v, rnd)
            elif head_hair(x, y + 0.22) or head_hair(x + 0.22, y) or head_hair(x - 0.22, y):
                blend(px, tx, ty, T_DEEP, 0.5)
    for tx in range(n):
        for ty in range(n):
            x, y = FRAME[0] + (tx + 0.5) / n * FRAME[2], FRAME[1] - (ty + 0.5) / n * FRAME[2]
            if in_lock(x, y):
                t = (y - interp(LOCK_BOT, x)) / max(0.01, interp(LOCK_TOP, x) - interp(LOCK_BOT, x))
                blend(px, tx, ty, OLIVE_L, 0.35 * smooth(1 - abs(t - 0.55) / 0.25))
    lines(px, n, W, W, fps(LOCK_BOT), 0.04 * FK, OLIVE)
    lines(px, n, W, W, fps(LOCK_TOP[1:]), 0.04 * FK, OLIVE)
    for x0, lean in TUFTS:
        for k in range(4):
            t0, t1 = k / 4, (k + 1) / 4
            lines(px, n, W, W, fps([(x0 + lean * t0, 32.0 - 0.42 * t0), (x0 + lean * t1, 32.0 - 0.42 * t1)]),
                  (0.16 - 0.1 * t1) * FK, OLIVE)


def side_hair(z, y):
    if z > 0.75 or (z > -4.15 and y > 28.15) or (z < -3.95 and y > 25.9):
        return True
    return z < -2.9 and y > 25.9 + 1.2 * ((z + 3.95) / 1.05) ** 2


def paint_side(tile, rnd):
    rnd = random.Random(7782)
    n = tile.size[0]
    px = tile.load()
    for tx in range(n):
        for ty in range(n):
            u, v = (tx + 0.5) * 32 / n, (ty + 0.5) * 32 / n
            z, y = SKULL[0][2] + SKULL[1][2] * (1 - u / 32), SKULL[0][1] + SKULL[1][1] * (1 - v / 32)
            if side_hair(z, y):
                hair_at(px, tx, ty, u, v, rnd)
                continue
            c = T_SIDE
            jaw = 23.72 + 0.32 * (z + 4.75)
            c = mix(c, T_SHADE, 0.85 * clamp01((jaw - y) * n / SKULL[1][1] + 0.5))
            d = math.hypot((z + 1.0) / 1.9, (y - 25.8) / 3.6)
            c = mix(c, T_SHADE, 0.45 * smooth((1 - d) / 0.6))
            put(px, tx, ty, jitter(c + (255,), rnd, 0.01))
            if side_hair(z, y + 0.22) or side_hair(z + 0.22, y):
                blend(px, tx, ty, T_DEEP, 0.5)


def paint_nostrils(tile, rnd):
    noise_fill(tile, rnd, T_SHADE, 0.04)
    n = tile.size[0]
    px = tile.load()
    for x in range(n):
        for y in range(n):
            u, v = (x + 0.5) / n, (y + 0.5) / n
            for cx in (0.3, 0.7):
                d = math.hypot((u - cx) / 0.13, (v - 0.5) / 0.42)
                if d < 1:
                    blend(px, x, y, OLIVE, clamp01((1 - d) * 8))


def paint_ear(tile, rnd):
    n = tile.size[0]
    paint_gold(shine=0.25)(tile, rnd)
    px = tile.load()
    for x in range(n):
        for y in range(n):
            u, v = ((x + 0.5) - 16) / 32, (y + 0.5) / n
            if not 0 <= u <= 1:
                continue
            if u < 0.2 or v < 0.08:
                blend(px, x, y, GOLD_L, 0.55)
            if 0.2 <= u < 0.27 and 0.07 < v < 0.5:
                blend(px, x, y, GOLD_DEEP, 0.5)
            d = math.hypot((u - 0.6) / 0.27, (v - 0.27) / 0.17)
            if d < 1:
                blend(px, x, y, GOLD_D, 0.55 + 0.25 * (1 - d))
            if math.hypot((u - 0.74) / 0.1, (v - 0.33) / 0.065) < 1:
                blend(px, x, y, OLIVE, 0.85)
            if abs(u - 0.52) < 0.055 and 0.58 < v < 0.9:
                blend(px, x, y, OLIVE, 0.9 * clamp01((0.055 - abs(u - 0.52)) * 60))
            elif 0.46 < u < 0.5 and 0.6 < v < 0.88:
                blend(px, x, y, SHINE, 0.3)
            if u > 0.93 or v > 0.95:
                blend(px, x, y, GOLD_DEEP, 0.45)
    lines(px, n, 1, 1, [((16 + 0.8 * 32) / n, 0.12), ((16 + 0.84 * 32) / n, 0.45)], 0.012, SHINE, 0.35)


def paint_arm(tile, rnd):
    n = tile.size[0]
    paint_gold(shine=0.3)(tile, rnd)
    px = tile.load()
    shade(px, n, lambda u, v: 0.24 * smooth(abs(u - 0.5) * 2.4 - 0.5), GOLD_D)
    for pts in ([(10, 3), (8.8, 14), (10.6, 27)], [(22.5, 5), (23.4, 18), (22.0, 30)]):
        lines(px, n, 32, 32, pts, 0.7, GOLD_DEEP, 0.22)
    lines(px, n, 32, 32, [(15, 6), (14.4, 20)], 0.9, SHINE, 0.2)


def paint_knuckle(tile, rnd):
    n = tile.size[0]
    paint_gold(shine=0.2)(tile, rnd)
    px = tile.load()
    W, H = 5.2, 5.2
    for i in range(4):
        cx = 0.95 + i * 1.1
        oval(px, n, W, H, cx, 0.95, 0.5, 0.42, SHINE, 0.4, soft=0.8)
        lines(px, n, W, H, [(cx - 0.45, 1.35), (cx, 1.5), (cx + 0.45, 1.35)], 0.07, GOLD_DEEP, 0.55)
    for cx in (1.5, 2.6, 3.7):
        lines(px, n, W, H, [(cx, 1.45), (cx, 3.3)], 0.08, OLIVE, 0.7)
    lines(px, n, W, H, [(0.3, 2.3), (4.9, 2.3)], 0.08, GOLD_DEEP, 0.5)


def paint_palm(tile, rnd):
    n = tile.size[0]
    paint_gold(GOLD_L, SHINE, GOLD, 0.2)(tile, rnd)
    px = tile.load()
    W, H = 5.0, 5.0
    oval(px, n, W, H, 0.9, 1.2, 1.4, 1.3, GOLD_D, 0.4, soft=1.0)
    lines(px, n, W, H, [(0.4, 3.6), (2.4, 3.3), (4.6, 3.8)], 0.11, OLIVE, 0.7)
    lines(px, n, W, H, [(0.5, 2.8), (2.5, 2.5), (4.3, 2.0)], 0.11, OLIVE, 0.6)
    lines(px, n, W, H, [(2.1, 0.3), (1.7, 1.4), (1.1, 2.6)], 0.11, OLIVE, 0.6)
    for cx in (0.95, 2.1, 3.25, 4.4):
        oval(px, n, W, H, cx, 4.8, 0.5, 0.35, GOLD_D, 0.35, soft=1.0)


def paint_finger(tile, rnd):
    n = tile.size[0]
    paint_gold(shine=0.25)(tile, rnd)
    px = tile.load()
    for v0 in (0.36, 0.68):
        shade(px, n, lambda u, v, v0=v0: 0.6 * clamp01(1 - abs(v - v0) * 40), GOLD_DEEP)


def paint_rope(base, light, dark):
    def p(tile, rnd):
        n = tile.size[0]
        px = tile.load()
        period = n / 6
        for x in range(n):
            for y in range(n):
                t = ((x + y * 0.9) % period) / period
                c = mix(light, base, smooth(abs(t - 0.4) * 2.2))
                if t > 0.8:
                    c = mix(c, dark, (t - 0.8) / 0.2)
                if t < 0.07:
                    c = mix(c, OLIVE, 0.55)
                put(px, x, y, jitter(c + (255,), rnd, 0.02))
        for _ in range(n):
            x, y = rnd.uniform(0, n), rnd.uniform(0, n)
            for i in range(5):
                blend(px, int(x + i * 0.7) % n, int(y - i * 0.8) % n, dark, 0.25)
    return p


def paint_coat(base, light, streak, seed, count=7):
    def p(tile, rnd):
        n = tile.size[0]
        px = tile.load()
        rr = random.Random(seed)
        for x in range(n):
            for y in range(n):
                put(px, x, y, jitter(mix(light, base, smooth(0.2 + 0.6 * y / (n - 1))) + (255,), rnd, 0.018))
        for i in range(count + 3):
            dark = i < count
            y0 = rr.uniform(-0.05, 1.05) * n
            amp, freq, ph = rr.uniform(2, 7) * n / 64, rr.uniform(0.5, 1.3), rr.uniform(0, 6.28)
            slope = rr.uniform(-0.45, 0.45)
            t0, t1 = rr.uniform(-0.3, 0.3), rr.uniform(0.7, 1.3)
            wmax = (rr.uniform(1.6, 4.2) if dark else rr.uniform(0.8, 1.6)) * n / 64
            for x in range(n):
                t = x / n
                if not t0 < t < t1:
                    continue
                yc = y0 + slope * x + amp * math.sin(t * 2 * math.pi * freq + ph)
                w = wmax * math.sin(math.pi * (t - t0) / (t1 - t0)) ** 0.7
                for y in range(int(yc - w - 1), int(yc + w + 2)):
                    a = clamp01(w - abs(y + 0.5 - yc) + 0.5)
                    if a > 0:
                        blend(px, x, y % n, streak if dark else SHINE, (0.9 if dark else 0.4) * a)
    return p


def paint_cuff(tile, rnd):
    n = tile.size[0]
    paint_gold(shine=0.25)(tile, rnd)
    px = tile.load()
    shade(px, n, lambda u, v: 0.9 if 0.16 < u < 0.84 and 0.2 < v < 0.84 else 0.0, OLIVE)
    oval(px, n, 1, 1, 0.5, 0.36, 0.1, 0.1, GOLD_L, 1.0)
    lines(px, n, 1, 1, [(0.42, 0.36), (0.5, 0.28), (0.58, 0.36), (0.5, 0.44), (0.42, 0.36)], 0.012, GOLD_DEEP, 0.8)
    lines(px, n, 1, 1, [(0.24, 0.62), (0.76, 0.62)], 0.012, GOLD_D, 0.6)
    shade(px, n, lambda u, v: 0.5 if v < 0.07 or v > 0.93 else 0.0, GOLD_DEEP)


def paint_pants(base, dark, light):
    def p(tile, rnd):
        n = tile.size[0]
        px = tile.load()
        noise_fill(tile, rnd, base, 0.025)
        for _ in range(int(6 * n / 32)):
            x0, drift, ph = rnd.uniform(0, n), rnd.uniform(-0.12, 0.12), rnd.uniform(0, 6.28)
            for y in range(n):
                x = int(round(x0 + drift * y + math.sin(y / n * 6.28 + ph) * n / 40)) % n
                blend(px, x, y, dark, 0.4)
                blend(px, (x + 1) % n, y, light, 0.28)
        shade(px, n, lambda u, v: 0.2 * smooth((v - 0.7) / 0.3), dark)
    return p


def paint_shoe(tile, rnd):
    n = tile.size[0]
    px = tile.load()
    noise_fill(tile, rnd, mix(GOLD_DEEP, OLIVE, 0.3), 0.03)
    shade(px, n, lambda u, v: 0.55 * clamp01(1 - v / 0.22), GOLD)
    shade(px, n, lambda u, v: 0.35 * clamp01(1 - abs(v - 0.3) * 25), SHINE)
    lines(px, n, 1, 1, [(0.15, 0.55), (0.5, 0.48), (0.85, 0.55)], 0.015, OLIVE, 0.7)


def paint_chest(w, h, pecs, giant=False):
    def p(tile, rnd):
        n = tile.size[0]
        paint_gold(shine=0.25)(tile, rnd)
        px = tile.load()
        (dx, cy, rx, ry) = pecs
        for side in (-1, 1):
            cx = w / 2 + side * dx
            oval(px, n, w, h, cx + side * rx * 0.25, cy - ry * 0.35, rx * 0.75, ry * 0.6, SHINE, 0.3, soft=0.9)
            crescent(px, n, w, h, (cx, cy + ry * 0.08, rx * 1.04, ry * 1.02),
                     (cx + side * rx * 0.26, cy - ry * 0.22, rx * 0.95, ry * 0.86), OLIVE, 0.8 if giant else 0.65)
        lines(px, n, w, h, [(w / 2, cy - ry * 1.1), (w / 2, cy + ry * 1.2)], 0.2 if giant else 0.18, OLIVE, 0.55)
        lines(px, n, w, h, [(0.6, 0.7), (w * 0.27, 1.0), (w * 0.45, 0.9)], 0.18, GOLD_DEEP, 0.4, mirror=w)
        if giant:
            return
        lines(px, n, w, h, [(w / 2, 5.8), (w / 2, 9.6)], 0.2, OLIVE, 0.6)
        for vv in (6.9, 8.4):
            lines(px, n, w, h, [(w * 0.3, vv), (w / 2, vv + 0.12), (w * 0.7, vv)], 0.18, OLIVE, 0.5)
        lines(px, n, w, h, [(1.9, 5.6), (2.2, 7.6), (2.9, 9.8)], 0.22, GOLD_DEEP, 0.4, mirror=w)
        oval(px, n, w, h, w / 2, 5.0, 3.8, 0.8, GOLD_D, 0.3, soft=1.0)
        shade(px, n, lambda u, v: 0.3 if u < 0.08 or u > 0.92 else 0.0, GOLD_D)
    return p


def paint_back(tile, rnd):
    n = tile.size[0]
    w, h = 9.0, 12.85
    paint_gold(shine=0.22)(tile, rnd)
    px = tile.load()
    lines(px, n, w, h, [(4.5, 0.6), (4.5, 10.2)], 0.2, OLIVE, 0.45)
    lines(px, n, w, h, [(1.5, 2.0), (2.5, 4.1), (3.5, 5.0)], 0.22, GOLD_DEEP, 0.45, mirror=w)
    lines(px, n, w, h, [(0.9, 5.8), (2.0, 8.6), (3.2, 10.4)], 0.25, GOLD_DEEP, 0.3, mirror=w)
    shade(px, n, lambda u, v: 0.3 if u < 0.08 or u > 0.92 else 0.0, GOLD_D)


def paint_flank(tile, rnd):
    n = tile.size[0]
    paint_gold(shine=0.2)(tile, rnd)
    px = tile.load()
    shade(px, n, lambda u, v: 0.25 * smooth(abs(u - 0.5) * 2.2 - 0.3), GOLD_D)
    for i in range(3):
        lines(px, n, 5.0, 12.85, [(1.2, 5.4 + i * 1.3), (2.6, 4.9 + i * 1.3)], 0.12, GOLD_DEEP, 0.35)


def unit(v):
    ln = math.sqrt(sum(x * x for x in v)) or 1.0
    return tuple(x / ln for x in v)


def toon(v):
    c = mix(GOLD_DEEP, OLIVE, 0.25)
    for edge, col in ((0.12, GOLD_D), (0.45, GOLD), (0.84, GOLD_L)):
        c = mix(c, col, smooth((v - edge) / 0.04 + 0.5))
    return mix(c, SHINE, 0.5 * smooth((v - 0.96) / 0.03))


def lit(nv):
    return toon(sum(a * b for a, b in zip(unit(nv), unit(LIGHT))))


def belly_at(y):
    yc, B, A, D = BELLY_C
    f = math.sqrt(max(0.0, 1 - ((y - yc) / B) ** 2))
    return A * f, BELLY_BACK - D * f


def paint_belly(tile, rnd):
    n = tile.size[0]
    yc, B, A, D = BELLY_C
    px = tile.load()
    for i in range(n):
        for j in range(n):
            x, y = -A + (i + 0.5) / n * 2 * A, yc + B - (j + 0.5) / n * 2 * B
            e = 1 - (x / A) ** 2 - ((y - yc) / B) ** 2
            c = lit((x / A ** 2, (y - yc) / B ** 2, -math.sqrt(e) / D)) if e > 0 else toon(0.0)
            put(px, i, j, jitter(c + (255,), rnd, 0.015))
    W, H = 2 * A, 2 * B
    oval(px, n, W, H, A, B + 1.3, 0.5, 0.4, OLIVE, 0.85)
    lines(px, n, W, H, [(A - 0.55, B + 1.0), (A, B + 0.85), (A + 0.55, B + 1.0)], 0.1, GOLD_DEEP, 0.6)
    lines(px, n, W, H, [(A, B - 4.6), (A, B + 0.4)], 0.12, GOLD_D, 0.3)


def paint_belly_side(east):
    def p(tile, rnd):
        n = tile.size[0]
        yc, B, A, D = BELLY_C
        px = tile.load()
        for i in range(n):
            for j in range(n):
                u, y = (i + 0.5) / n * D, yc + B - (j + 0.5) / n * 2 * B
                e = 1 - (u / D) ** 2 - ((y - yc) / B) ** 2
                sx = math.sqrt(e) / A if e > 0 else 0.0
                c = lit((sx if east else -sx, (y - yc) / B ** 2, -u / D ** 2)) if e > 0 else toon(0.0)
                put(px, i, j, jitter(c + (255,), rnd, 0.015))
    return p


FOLDS = [(0.3, 0.075, -0.05, 0.95, 0.0), (0.56, 0.09, 0.05, 1.05, 1.3), (0.8, 0.06, 0.15, 0.85, 2.1)]
SHEEN = [(0.16, 0.035, 0.1, 0.8, 0.6), (0.44, 0.03, 0.2, 0.9, 2.4)]


def wing_edges(x):
    return interp(sorted(WING_TOP), x), interp(sorted(WING_BOT), x)


def paint_wing(tile, rnd):
    n = tile.size[0]
    x0, top, w, h = WING_FRAME
    px = tile.load()
    span = WING_TOP[0][0] - WING_TOP[-1][0]
    for i in range(n):
        for j in range(n):
            x, y = x0 + (i + 0.5) / n * w, top - (j + 0.5) / n * h
            t = clamp01((WING_TOP[0][0] - x) / span)
            yt, yb = wing_edges(x)
            s = clamp01((yt - y) / max(0.3, yt - yb))
            c = mix(GOLD_L, GOLD, smooth(s / 0.45)) if s < 0.45 else mix(GOLD, GOLD_D, smooth((s - 0.45) / 0.55))
            for band, col, k in ((FOLDS, OLIVE, 0.92), (SHEEN, SHINE, 0.55)):
                for sc, wd, t0, t1, ph in band:
                    if t0 < t < t1:
                        d = abs(s - sc - 0.04 * math.sin(t * 7 + ph))
                        a = clamp01((wd * math.sin(math.pi * (t - t0) / (t1 - t0)) ** 0.7 - d) * 60 + 0.5)
                        c = mix(c, col, k * a)
            if s < 0.06:
                c = mix(c, SHINE, 0.45)
            elif s > 0.94:
                c = mix(c, OLIVE, 0.7)
            put(px, i, j, jitter(c + (255,), rnd, 0.015))


def golden_atlas():
    a = Atlas(512, TILE, 7700)
    a.swatch("gold", paint_gold())
    a.swatch("gold_l", paint_gold(GOLD_L, SHINE, GOLD, 0.35))
    a.swatch("gold_dk", paint_gold(GOLD_D, GOLD, GOLD_DEEP, 0.2))
    a.swatch("afro", paint_afro)
    a.swatch("hair", paint_hair)
    a.swatch("face", paint_face)
    a.swatch("side", paint_side)
    a.swatch("ear", paint_ear)
    a.swatch("arm", paint_arm)
    a.swatch("knuckle", paint_knuckle)
    a.swatch("palm", paint_palm)
    a.swatch("finger", paint_finger)
    a.swatch("rope", paint_rope(GOLD, GOLD_L, GOLD_DEEP))
    a.swatch("rope_dk", paint_rope(GOLD_D, GOLD, OLIVE))
    a.swatch("coat", paint_coat(GOLD, GOLD_L, OLIVE, 7710, 4))
    a.swatch("sleeve", turned(paint_coat(GOLD, GOLD_L, OLIVE, 7712, 3), Image.Transpose.ROTATE_90))
    a.swatch("wing", paint_wing)
    a.swatch("lining", paint_coat(GOLD_D, GOLD, OLIVE, 7711, 9))
    a.swatch("cuff", paint_cuff)
    a.swatch("pants", paint_pants(mix(GOLD_D, GOLD_DEEP, 0.3), OLIVE, GOLD))
    a.swatch("pants_dk", paint_pants(mix(GOLD_DEEP, OLIVE, 0.3), OLIVE, GOLD_D))
    a.swatch("shoe", paint_shoe)
    a.swatch("sole", lambda t, r: noise_fill(t, r, OLIVE, 0.05))
    a.swatch("chest", paint_chest(9.0, 12.85, (2.2, 3.2, 2.0, 1.75)))
    a.swatch("back", paint_back)
    a.swatch("flank", paint_flank)
    a.swatch("pecs", paint_chest(10.8, 5.7, (2.65, 2.85, 2.45, 2.25), True))
    a.swatch("belly", paint_belly)
    a.swatch("belly_w", paint_belly_side(False))
    a.swatch("belly_e", paint_belly_side(True))
    a.swatch("shadow", paint_gold(T_SHADE, mix(T_SHADE, GOLD_D, 0.4), T_DEEP, 0.0))
    a.swatch("nostrils", paint_nostrils)
    a.swatch("skin", lambda t, r: noise_fill(t, r, GOLD, 0.012))
    a.swatch("skin_up", paint_gold(T_LIT, mix(T_LIT, GOLD_L, 0.5), GOLD, 0.0))
    a.swatch("skin_side", paint_gold(T_SIDE, mix(T_SIDE, GOLD, 0.35), T_SHADE, 0.0))
    return a


def box(g, bone, o, s, faces, **kw):
    return bx(g, bone, o, s, faces, dens=DENS, **kw)


def proj(a, tile, u0, v0, w, h, frame, flip=False):
    fu, fw, fh = frame
    u, v = (u0 - fu) / fw * TILE, v0 / fh * TILE
    uw, vh = w / fw * TILE, h / fh * TILE
    return fixed_flip(a, tile, u, v, uw, vh) if flip else a.fixed(tile, u, v, uw, vh)


def front_win(a, o, s):
    k = TILE / FRAME[2]
    return a.fixed("face", (o[0] - FRAME[0]) * k, (FRAME[1] - o[1] - s[1]) * k, s[0] * k, s[1] * k)


def limbs(g, a, bone, sx, parts, inset=0.0):
    for o, s, faces in parts:
        o2 = o if sx < 0 else (-o[0] - s[0], o[1], o[2])
        f = dict(faces)
        if sx > 0:
            f["east"], f["west"] = f.get("west"), f.get("east")
            for k, v in f.items():
                if isinstance(v, tuple):
                    f[k] = fixed_flip(a, *v)
        else:
            for k, v in f.items():
                if isinstance(v, tuple):
                    f[k] = a.fixed(*v)
        box(g, bone, (o2[0], o2[1] + inset, o2[2] + inset), (s[0], s[1] - 2 * inset, s[2] - 2 * inset), f)


def bevelled(g, bone, x, y0, y1, z0, z1, bev, bevx, faces, back=True):
    zb, z2 = (z1 - bev, z1) if back else (z1, z1 - 0.06)
    box(g, bone, (-x, y0, z0 + bev), (2 * x, y1 - y0, zb - z0 - bev), faces(-x, y0, y1, z0 + bev, zb))
    box(g, bone, (-(x - bevx), y0 + 0.04, z0), (2 * (x - bevx), y1 - y0 - 0.08, z2 - z0),
        faces(-(x - bevx), y0 + 0.04, y1 - 0.04, z0, z2))


def relief(g, a, h, rect, d, base, faces, back=None):
    x0, x1, y0, y1 = rect
    z1 = FRONT + SINK if base == 0 else FRONT - base + 0.1
    o, s = (x0, y0, FRONT - d), (x1 - x0, y1 - y0, (back if back is not None else z1) - (FRONT - d))
    f = {"north": front_win(a, o, s), **faces}
    box(g, h, o, s, {k: v for k, v in f.items() if v is not None})


def buddha_head(a):
    keep, a.pick = a.pick, random.Random(7790)
    g = Geo("geometry.truepiece.buddha_head", a, bounds=(4.5, 5), offset=(0, 2.4, 0))
    h = g.bone("head", None, (0, 24, 0))
    box(g, h, SKULL[0], SKULL[1], {"north": front_win(a, SKULL[0], SKULL[1]), "east": fixed_flip(a, "side", 0, 0, TILE, TILE),
                                  "west": a.fixed("side", 0, 0, TILE, TILE), "south": "hair", "up": "hair", "down": "shadow"})
    for sx in (-1, 1):
        for (x0, x1, yc, t, d), faces in ((RIDGE_BOX, {"north": "skin", "up": "skin_up", "down": "shadow", "east": "skin_side",
                                                       "west": "skin_side"}),
                                          (BROW_BOX[:5], {"north": "hair", "up": "hair", "down": "shadow", "east": "hair",
                                                          "west": "hair"})):
            o = (x0 if sx < 0 else -x1, yc - t / 2, FRONT - d)
            box(g, h, o, (x1 - x0, t, d + SINK), faces, rotation=(0, 0, -BROW_BOX[5] * sx),
                pivot=(o[0] + (x1 - x0) / 2, yc, FRONT))
        x0, x1, yc, t, d, tilt = BROW_BOX
        ln, th, kd = KNOT
        r = (x1 - x0) / 2 - ln / 2 + 0.08
        cx, cy = (x0 + x1) / 2 + r * math.cos(math.radians(tilt)), yc - r * math.sin(math.radians(tilt))
        cx = cx if sx < 0 else -cx
        box(g, h, (cx - ln / 2, cy - th / 2, FRONT - kd), (ln, th, kd + SINK),
            {"north": "hair", "up": "hair", "down": "shadow", "east": "hair", "west": "hair"},
            rotation=(0, 0, -tilt * sx), pivot=(cx, cy, FRONT))
    for rect, d, base, up, down, side in RELIEF:
        down = a.fixed("nostrils", 0, 0, TILE, TILE) if down == "nostrils" else down
        relief(g, a, h, rect, d, base, {"up": up, "down": down, "east": side, "west": side})
    for sx in (-1, 1):
        (x0, x1, y0, y1), d = CHEEK
        rect = (x0, x1, y0, y1) if sx < 0 else (-x1, -x0, y0, y1)
        relief(g, a, h, rect, d, 0.0, {"up": "skin_up", "down": "shadow", "east": "skin_side", "west": "skin_side"})
        (x0, x1, y0, y1), d = TEMPLE
        rect = (x0, x1, y0, y1) if sx < 0 else (-x1, -x0, y0, y1)
        relief(g, a, h, rect, d, 0.0, {"up": "hair", "down": "hair", "east": "hair", "west": "hair"}, FRONT + HAIR_BACK)
        (x0, x1, y0, y1), d = SIDELOCK
        rect = (x0, x1, y0, y1) if sx < 0 else (-x1, -x0, y0, y1)
        relief(g, a, h, rect, d, 0.0, {"down": "hair", "east": "hair", "west": "hair"}, FRONT + HAIR_BACK)
    rect, d = FRINGE
    relief(g, a, h, rect, d, 0.0, {"up": "hair", "down": "hair", "east": "hair", "west": "hair"}, FRONT + HAIR_BACK)
    for y0, y1, hx, z0, z1 in AFRO:
        bevelled(g, h, hx, y0, y1, z0, z1, 0.9, 0.9, lambda *_: {"north": "afro", "south": "afro", "east": "afro",
                                                                "west": "afro", "up": "afro", "down": "hair"})
    for sx in (-1, 1):
        piv = (EAR_PIVOT[0] * sx, EAR_PIVOT[1], EAR_PIVOT[2])
        for (o, s), drawn in ((EAR, True), (LOBE, False)):
            o = o if sx > 0 else (-o[0] - s[0], o[1], o[2])
            outer = (a.fixed("ear", 16, 0, 32, TILE) if sx < 0 else fixed_flip(a, "ear", 16, 0, 32, TILE)) if drawn else "gold"
            f = {"north": "gold", "south": "gold_dk", "up": "gold", "down": "gold_dk",
                 "east": outer if sx > 0 else "gold_dk", "west": "gold_dk" if sx > 0 else outer}
            box(g, h, o, s, f, rotation=(0, EAR_FLARE * sx, 0), pivot=piv)
    a.pick = keep
    return g


GOLDEN_ARM = [((-8.6, 11.4, -2.6), (5.2, 3.2, 5.2), F("gold", "gold", "gold_dk", north=("knuckle", 0, 0, TILE, 40))),
              ((-8.45, 14.3, -2.45), (4.9, 10.2, 4.9), F("arm", "gold_l", "gold_dk")),
              ((-7.75, 17.6, -2.72), (3.5, 4.6, 0.35), F("arm", "gold_l", "gold_dk", skip=("south",)))]
GOLDEN_LEG = [((-4.75, 3.6, -2.85), (5.5, 8.95, 5.7), F("pants", "pants", "pants_dk")),
              ((-4.95, 2.55, -3.05), (5.9, 1.3, 6.1), F("pants_dk")),
              ((-4.45, 0.95, -2.55), (4.95, 1.85, 5.1), F("shoe", "shoe", "sole")),
              ((-4.6, -0.45, -3.55), (5.25, 1.6, 6.2), F("shoe", "shoe", "sole"))]


def coat_faces(outer="coat", inner="lining"):
    return {"north": inner, "south": outer, "east": outer, "west": outer, "up": outer, "down": inner}


def golden_body(a):
    g = Geo("geometry.truepiece.buddha_body", a, bounds=(5, 4), offset=(0, 1.5, 0))
    b = GN.humanoid_bones(g)
    box(g, b, (-4.5, 11.6, -2.5), (9.0, 12.85, 5.0), {"north": a.fixed("chest", 0, 0, TILE, TILE),
                                                    "south": a.fixed("back", 0, 0, TILE, TILE),
                                                    "west": a.fixed("flank", 0, 0, TILE, TILE),
                                                    "east": fixed_flip(a, "flank", 0, 0, TILE, TILE),
                                                    "up": "gold", "down": "gold_dk"})
    for y, hh, hx, hz, rot in ((10.85, 1.45, 5.0, 3.0, 0.0), (12.05, 1.4, 5.17, 3.17, 2.5), (13.25, 1.32, 4.96, 2.96, -2.0)):
        box(g, b, (-hx, y, -hz), (2 * hx, hh, 2 * hz), F("rope", "rope", "rope_dk"), rotation=(0, rot, 0) if rot else None)
    box(g, b, (-0.4, 11.15, -3.75), (3.0, 2.7, 0.95), F("rope", "rope", "rope_dk", skip=("south",)))
    for i, (piv, o, s, rot) in enumerate((((0.5, 11.6, -3.4), (-0.05, 7.4, -3.6), (1.1, 4.4, 0.65), 6),
                                          ((1.7, 11.6, -3.45), (1.25, 7.9, -3.65), (1.0, 3.9, 0.6), -5))):
        g.bone(f"tail{i}", b, piv, (0, 0, rot))
        box(g, f"tail{i}", o, s, F("rope", "rope", "rope_dk"))
    for sx in (-1, 1):
        for o, s in (((-8.95, 23.55, -2.95), (5.4, 1.5, 6.6)), ((-8.4, 24.95, -2.45), (4.3, 0.55, 5.6))):
            box(g, b, o if sx < 0 else (-o[0] - s[0], o[1], o[2]), s, coat_faces())
    box(g, b, (-4.6, 22.2, 2.6), (9.2, 2.85, 0.7), coat_faces())
    box(g, b, (-3.4, 24.3, 2.2), (6.8, 1.4, 1.2), coat_faces())
    cape = g.bone("cape", b, (0, 24.4, 3.0))
    box(g, cape, (-6.2, 15.6, 2.85), (12.4, 8.9, 0.55), coat_faces())
    box(g, cape, (-6.9, 7.6, 3.05), (13.8, 8.4, 0.5), coat_faces())
    for sx, tag in ((-1, "r"), (1, "l")):
        g.bone(f"sleeve_{tag}", cape, (6.6 * sx, 23.8, 4.2))
        for o, s, f in (((-7.9, 12.6, 3.1), (2.6, 11.4, 2.3), coat_faces("sleeve", "sleeve")),
                        ((-8.15, 11.2, 2.85), (3.1, 1.6, 2.8), F("cuff"))):
            box(g, f"sleeve_{tag}", o if sx < 0 else (-o[0] - s[0], o[1], o[2]), s, f)
    limbs(g, a, "rightArm", -1, GOLDEN_ARM)
    limbs(g, a, "leftArm", 1, GOLDEN_ARM)
    for sx, bone in ((-1, "rightLeg"), (1, "leftLeg")):
        limbs(g, a, bone, sx, GOLDEN_LEG, GN.LEFT_INSET if sx > 0 else 0.0)
    return g


G_ARM = [((-9.35, 15.7, -2.95), (5.9, 9.15, 5.9), F("arm", "gold_l", "gold_dk")),
         ((-9.65, 21.2, -3.25), (6.4, 3.9, 6.5), F("arm", "gold_l", "gold_dk")),
         ((-9.1, 11.2, -2.75), (5.55, 4.8, 5.5), F("arm", "gold", "gold_dk")),
         ((-8.9, 10.1, -2.55), (4.95, 1.4, 5.1), F("gold_dk"))]
G_HAND = [((-8.7, 6.4, -1.75), (4.6, 3.9, 2.6), F("gold", "gold_l", "gold_dk", north=("palm", 0, 0, 59, 50))),
          ((-9.75, 7.5, -1.55), (1.25, 2.7, 1.6), F("gold", "gold_l", "gold_dk", north=("finger", 10, 0, 10, 52)))]
G_FINGERS = [(-8.5, 3.0), (-7.35, 3.4), (-6.2, 3.2), (-5.05, 2.6)]
G_FIST = [((-9.15, 6.9, -2.85), (5.6, 4.6, 5.7), F("gold", "gold", "gold_dk", north=("knuckle", 0, 0, TILE, 46)))]
G_LEG = [((-5.35, 3.4, -3.35), (6.3, 9.45, 6.7), F("pants", "pants", "pants_dk")),
         ((-5.55, 2.45, -3.55), (6.7, 1.35, 7.1), F("pants_dk")),
         ((-4.75, 0.9, -2.75), (5.5, 1.85, 5.5), F("shoe", "shoe", "sole")),
         ((-4.95, -0.45, -3.95), (5.9, 1.6, 6.85), F("shoe", "shoe", "sole"))]


def belly_faces(a):
    yc, B, A, D = BELLY_C

    def f(x0, y0, y1, z0, z1):
        v0, h = yc + B - y1, y1 - y0
        side = (0, v0, z1 - z0, h, (0, D, 2 * B))
        return {"north": proj(a, "belly", x0, v0, -2 * x0, h, (-A, 2 * A, 2 * B)),
                "west": proj(a, "belly_w", *side), "east": proj(a, "belly_e", *side, True),
                "up": "gold", "down": "gold_dk", "south": "gold_dk"}
    return f


def belly_slabs():
    yc, B, A, D = BELLY_C
    h = 2 * B / BELLY_SLABS
    out = []
    for i in range(BELLY_SLABS):
        y0 = yc - B + i * h
        hx, zf = belly_at(y0 + h / 2)
        out.append((y0 - 0.02, y0 + h + 0.02, hx, zf))
    return out


def rope_wraps():
    out = []
    for y0, y1 in G_ROPE:
        hx, zf = max((belly_at(y) for y in (y0, y1)), key=lambda r: r[0])
        out.append((y0, y1, hx + 0.6, zf - 0.75))
    return out


def rope_faces(*_):
    return F("rope", "rope", "rope_dk")


def wing(g, a, sx, tag):
    name = g.bone(f"coat_{tag}", "body", (8.0 * sx, 24.0, 5.0))
    x0, top, fw, fh = WING_FRAME
    xs = WING_TOP[0][0]
    step = (xs - WING_TOP[-1][0]) / WING_COLS
    for c in range(WING_COLS):
        xb = xs - c * step
        xa = xb - step
        (ta, ba), (tb, bb) = wing_edges(xa), wing_edges(xb)
        yt, yb = max(ta, tb), min(ba, bb)
        yb = min(yb, yt - 0.6)
        win = (xa, top - yt, step, yt - yb, (x0, fw, fh))
        front, back = proj(a, "wing", *win), proj(a, "wing", *win, True)
        if sx > 0:
            front, back = back, front
        box(g, name, (xa if sx < 0 else -xb, yb, 5.0 + 0.08 * c), (step, yt - yb, 0.5),
            {"north": front, "south": back, "east": "gold", "west": "gold", "up": "gold_l", "down": "gold_dk"})


def sleeve(g, sx, tag):
    piv, rot0, ln0, rot1, ln1 = SLEEVE
    k = -sx if sx > 0 else 1
    p0 = (piv[0] * k, piv[1], piv[2])
    s1 = g.bone(f"sleeve_{tag}", "body", p0, (0, 0, rot0 * k))
    box(g, s1, (p0[0] - 2.5, p0[1] - 0.4, p0[2] - 2.3), (5.0, ln0 + 0.9, 4.6), coat_faces("sleeve", "sleeve"))
    p1 = (p0[0], p0[1] + ln0, p0[2])
    s2 = g.bone(f"sleeve_{tag}2", s1, p1, (0, 0, rot1 * k))
    box(g, s2, (p1[0] - 2.3, p1[1] - 0.4, p1[2] - 2.1), (4.6, ln1 + 0.8, 4.2), coat_faces("sleeve", "sleeve"))
    box(g, s2, (p1[0] - 2.65, p1[1] + ln1, p1[2] - 2.45), (5.3, 2.7, 4.9), F("cuff"))


def great_body(a):
    g = Geo("geometry.truepiece.buddha_great", a, bounds=(3.5, 3.0), offset=(0, 1.3, 0))
    b = GN.humanoid_bones(g)
    box(g, b, (-4.7, 11.4, -2.6), (9.4, 13.3, 5.2), {"north": "gold_dk", "south": "gold_dk", "east": "gold", "west": "gold",
                                                   "up": "gold", "down": "gold_dk"})
    box(g, b, (-5.6, 11.9, 2.2), (11.2, 12.4, 1.4), F("gold", "gold", "gold_dk", skip=("north",)))
    box(g, b, (-4.6, 8.6, -3.2), (9.2, 12.4, 0.65), F("gold_dk", skip=("north", "south")))
    box(g, b, (-5.4, 18.7, -5.0), (10.8, 5.7, 2.4), {"north": a.fixed("pecs", 0, 0, TILE, TILE), "east": "gold", "west": "gold",
                                                    "up": "gold_l", "down": "gold_dk", "south": None})
    o, s = (-4.8, 19.3, -5.55), (9.6, 4.6, 0.6)
    box(g, b, o, s, {"north": proj(a, "pecs", o[0], 24.4 - (o[1] + s[1]), s[0], s[1], (-5.4, 10.8, 5.7)),
                     "east": "gold", "west": "gold", "up": "gold_l", "down": "gold_dk", "south": None})
    faces = belly_faces(a)
    for i, (y0, y1, hx, zf) in enumerate(belly_slabs()):
        zb = BELLY_BACK + 0.04 * (i % 2)
        bevelled(g, b, hx, y0, y1, zf, zb, 0.3 * (zb - zf), 0.3 * hx, faces, back=False)
    wraps = rope_wraps()
    for k, (y0, y1, hx, zf) in enumerate(wraps):
        bevelled(g, b, hx, y0, y1, zf, -3.0 + 0.05 * k, 0.3 * (-3.0 - zf), 0.3 * hx, rope_faces, back=False)
        bevelled(g, b, ROPE_BACK[0] - k * 0.12, y0 + 0.06, y1 - 0.06, -3.2, ROPE_BACK[1] + k * 0.1, 0.8, 0.9, rope_faces)
    zk = min(w[3] for w in wraps)
    box(g, b, (-2.7, 9.1, zk - 1.0), (5.4, 4.2, 1.3), F("rope", "rope", "rope_dk"))
    for i, (x, w, ln, rot) in enumerate(((-0.9, 1.7, 6.2, 8), (1.2, 1.5, 5.4, -6))):
        g.bone(f"tail{i}", b, (x, 9.4, zk - 0.5), (0, 0, rot))
        box(g, f"tail{i}", (x - w / 2, 9.4 - ln, zk - 0.85), (w, ln, 0.95), F("rope", "rope", "rope_dk"))
    for sx in (-1, 1):
        for o, s in (((-11.6, 20.8, -3.9), (7.4, 2.9, 8.2)), ((-11.1, 23.6, -3.4), (6.7, 1.7, 7.2)),
                     ((-10.3, 25.2, -2.6), (5.4, 0.9, 5.6))):
            box(g, b, o if sx < 0 else (-o[0] - s[0], o[1], o[2]), s, coat_faces())
    box(g, b, (-5.8, 10.5, 4.35), (11.6, 15.0, 0.75), coat_faces())
    box(g, b, (-4.6, 24.2, 3.4), (9.2, 2.6, 1.6), coat_faces())
    for sx, tag in ((-1, "r"), (1, "l")):
        wing(g, a, sx, tag)
        sleeve(g, sx, tag)
    right = G_ARM + G_HAND + [((x0, 6.5 - ln, -1.55), (1.05, ln, 1.25),
                               F("gold", "gold_l", "gold_dk", north=("finger", 14 * i, 0, 10, round(64 * ln / 3.4))))
                              for i, (x0, ln) in enumerate(G_FINGERS)]
    limbs(g, a, "rightArm", -1, right)
    limbs(g, a, "leftArm", 1, G_ARM + G_FIST)
    for sx, bone in ((-1, "rightLeg"), (1, "leftLeg")):
        limbs(g, a, bone, sx, G_LEG, GN.LEFT_INSET if sx > 0 else 0.0)
    return g


def gear_animations():
    body = {"cape": {"rotation": ["6 + q.modified_move_speed * 46 + math.sin(q.life_time * 110) * 2.5", "0",
                                  "math.sin(q.life_time * 80) * 1.5"]}}
    great = {}
    for sx, tag in ((-1, "r"), (1, "l")):
        body[f"sleeve_{tag}"] = {"rotation": [f"math.sin(q.life_time * {130 + 20 * sx}) * 3", "0",
                                              f"{2 * sx} + math.sin(q.life_time * {95 + 15 * sx}) * {3 * sx}"]}
        great[f"coat_{tag}"] = {"rotation": [f"math.sin(q.life_time * {60 + 8 * sx}) * 2",
                                             f"{-sx} * (q.modified_move_speed * 12 - math.sin(q.life_time * 45) * 3)",
                                             f"{sx} * math.sin(q.life_time * 70 + 30) * 3"]}
        great[f"sleeve_{tag}"] = {"rotation": [f"math.sin(q.life_time * {55 + 6 * sx}) * 3", "0",
                                               f"{sx} * math.sin(q.life_time * 75) * 4"]}
        great[f"sleeve_{tag}2"] = {"rotation": ["0", "0", f"{sx} * math.sin(q.life_time * 90 + 40) * 6"]}
    for i in range(2):
        sway = {"rotation": [f"-q.modified_move_speed * {30 + 8 * i} + math.sin(q.life_time * {150 + 30 * i}) * 5", "0",
                             f"math.sin(q.life_time * {120 + 25 * i}) * 4"]}
        body[f"tail{i}"] = sway
        great[f"tail{i}"] = sway
    hide = {"scale": 0}
    return {"animation.truepiece.buddha.body": {"loop": True, "bones": body},
            "animation.truepiece.buddha.great": {"loop": True, "bones": great},
            "animation.truepiece.buddha.head_fp": {"loop": True, "bones": {"head": hide}},
            "animation.truepiece.buddha.body_fp": {"loop": True, "bones": {b: hide for b in ("body", "rightLeg", "leftLeg")}}}


def gear_files():
    a = golden_atlas()
    for g in (buddha_head(a), golden_body(a), great_body(a)):
        wjson(RP / "models" / "entity" / f"{g.ident.split('.')[-1]}.geo.json", g.json(), compact=True)
    save(a.img, RP / "textures" / "models" / "armor" / "truepiece" / "daibutsu_golden.png")
    for item, geo, anim, fp in (("daibutsu_head", "geometry.truepiece.buddha_head", None, "head_fp"),
                                ("daibutsu_body", "geometry.truepiece.buddha_body", "body", "body_fp"),
                                ("daibutsu_great", "geometry.truepiece.buddha_great", "great", "body_fp")):
        desc = {"identifier": f"truepiece:{item}",
                "materials": {"default": "armor", "enchanted": "armor_enchanted"},
                "textures": {"default": "textures/models/armor/truepiece/daibutsu_golden",
                             "enchanted": "textures/misc/enchanted_item_glint"},
                "geometry": {"default": geo},
                "render_controllers": ["controller.render.armor"]}
        desc["animations"] = {"fp": f"animation.truepiece.buddha.{fp}"}
        desc["scripts"] = {"animate": [{"fp": "c.is_first_person"}]}
        if anim:
            desc["animations"]["sway"] = f"animation.truepiece.buddha.{anim}"
            desc["scripts"]["animate"].insert(0, "sway")
        wjson(RP / "attachables" / f"{item}.json", {"format_version": "1.10.0", "minecraft:attachable": {"description": desc}})
    return gear_animations()


def paint_ring(tile, rnd):
    n = tile.size[0]
    px = tile.load()
    for x in range(n):
        for y in range(n):
            t = abs((y + 0.5) / n - 0.5) * 2
            c = mix((255, 255, 236), (255, 196, 72), smooth(t))
            put(px, x, y, jitter(c + (255,), rnd, 0.01))
            px[x, y] = px[x, y][:3] + (int(235 - 90 * t),)


def petal_shape(u, v):
    t = 1 - v
    if not 0 < t < 1:
        return 0.0
    hw = 0.47 * math.sin(math.pi * t ** 0.85) ** 0.7
    return hw - abs(u - 0.5)


def paint_petal(back=False):
    def p(tile, rnd):
        n = tile.size[0]
        px = tile.load()
        for x in range(n):
            for y in range(n):
                u, v = (x + 0.5) / n, (y + 0.5) / n
                e = petal_shape(u, v)
                if e <= 0:
                    px[x, y] = (0, 0, 0, 0)
                    continue
                t = 1 - v
                c = mix(PETAL_A, PETAL_B, smooth(t / 0.45)) if t < 0.45 else mix(PETAL_B, PETAL_C, smooth((t - 0.45) / 0.55))
                if back:
                    c = mix(c, PETAL_C, 0.25)
                c = jitter(c + (255,), rnd, 0.015)
                put(px, x, y, c)
                if abs(u - 0.5) < 0.025 or any(abs((u - 0.5) - k * 0.14 * t) < 0.018 for k in (-1, 1)):
                    blend(px, x, y, (226, 120, 150), 0.35)
                if e < 0.035:
                    blend(px, x, y, (214, 100, 140), 0.5)
    return p


def paint_pod(top):
    def p(tile, rnd):
        n = tile.size[0]
        paint_gold(GOLD_L, (255, 244, 190), GOLD, 0.3)(tile, rnd)
        if top:
            px = tile.load()
            for cx, cy in ((0.5, 0.5), (0.25, 0.3), (0.75, 0.3), (0.25, 0.7), (0.75, 0.7), (0.5, 0.18), (0.5, 0.82)):
                for x in range(n):
                    for y in range(n):
                        if math.hypot((x + 0.5) / n - cx, (y + 0.5) / n - cy) < 0.08:
                            blend(px, x, y, GOLD_DEEP, 0.7)
    return p


def fx_atlases():
    ra = Atlas(32, 32, 7740)
    ra.swatch("ring", paint_ring)
    la = Atlas(64, 32, 7741)
    la.swatch("petal", paint_petal())
    la.swatch("petal_b", paint_petal(True))
    la.swatch("pod", paint_pod(False))
    la.swatch("pod_top", paint_pod(True))
    return ra, la


def shock_geo(a):
    g = Geo("geometry.truepiece.shockwave", a, bounds=(10, 8), offset=(0, 0, 0))
    g.bone("root", None, (0, 0, 0))
    g.bone("ring", "root", (0, 0, 0))
    ln = 2 * math.pi * RING_R / RING_SEGS * 1.1
    for i in range(RING_SEGS):
        th = 360 * i / RING_SEGS
        t = math.radians(th)
        x, z = RING_R * math.sin(t), -RING_R * math.cos(t)
        y = 0.04 if i % 2 else -0.04
        g.box("ring", (x - ln / 2, y - 0.6, z - 0.4), (ln, 1.2, 0.8), None, {f: a.fixed("ring", 0, 0, 32, 32)
                                                                          for f in ("north", "south", "east", "west", "up", "down")},
              rotation=(0, -th, 0), pivot=(x, y, z))
    return g


def lotus_geo(a):
    g = Geo("geometry.truepiece.lotus", a, bounds=(4, 2), offset=(0, 0.5, 0))
    g.bone("root", None, (0, 0, 0))
    for layer, (count, r0, ln, w, _, off) in enumerate(LOTUS):
        y0 = 0.2 + layer * 0.6
        for i in range(count):
            th = 360 * i / count + off
            p, q = f"p{layer}_{i}", f"q{layer}_{i}"
            g.bone(p, "root", (0, 0, 0), (0, round(th, 3), 0))
            g.bone(q, p, (0, y0, -r0))
            bx(g, q, (-w / 2, y0, -r0 - 0.15 - layer * 0.02), (w, ln, 0.3),
               {"north": a.fixed("petal", 0, 0, 32, 32), "south": fixed_flip(a, "petal_b", 0, 0, 32, 32)},
               only=("north", "south"))
    bx(g, "root", (-2.4, 0.0, -2.4), (4.8, 1.9, 4.8), F("pod", "pod_top", "pod"))
    return g


def fx_files():
    ra, la = fx_atlases()
    wjson(RP / "models" / "entity" / "shockwave.geo.json", shock_geo(ra).json(), compact=True)
    wjson(RP / "models" / "entity" / "lotus.geo.json", lotus_geo(la).json(), compact=True)
    save(ra.img, RP / "textures" / "entity" / "truepiece" / "shockwave.png")
    save(la.img, RP / "textures" / "entity" / "truepiece" / "lotus.png")
    GN.fx_entity("shockwave", {"truepiece:pitch": {"type": "float", "range": [-90.0, 90.0], "default": 0.0,
                                                  "client_sync": True}})
    GN.fx_entity("lotus", {})
    GN.client("shockwave", {"default": "textures/entity/truepiece/shockwave"}, "geometry.truepiece.shockwave",
              {"burst": "animation.truepiece.shockwave.burst"}, {"scale": "q.property('truepiece:size')", "animate": ["burst"]},
              material="entity_alphablend")
    GN.client("lotus", {"default": "textures/entity/truepiece/lotus"}, "geometry.truepiece.lotus",
              {"bloom": "animation.truepiece.lotus.bloom"}, {"scale": "q.property('truepiece:size')", "animate": ["bloom"]})
    bloom = {"root": {"rotation": ["0", "q.life_time * 12", "0"]}}
    for layer, (count, _, _, _, ang, _) in enumerate(LOTUS):
        for i in range(count):
            bloom[f"q{layer}_{i}"] = {"rotation": [f"{8 + layer * 4} + {ang - 8 - layer * 4} * math.clamp(q.life_time / 0.9, 0, 1)"
                                                   f" * (2 - math.clamp(q.life_time / 0.9, 0, 1))"
                                                   f" + math.sin(q.life_time * 90 + {i * 47 + layer * 30}) * 2", "0", "0"]}
    return {
        "animation.truepiece.shockwave.burst": {"loop": True, "bones": {
            "root": {"rotation": ["q.property('truepiece:pitch')", "0", "0"]},
            "ring": {"scale": ["1 + q.life_time * 9", "math.max(0, 1.5 - q.life_time * 2.4)", "1 + q.life_time * 9"]}}},
        "animation.truepiece.lotus.bloom": {"loop": True, "bones": bloom},
    }


def main():
    anims = gear_files()
    anims.update(fx_files())
    wjson(RP / "animations" / "daibutsu.animation.json", {"format_version": "1.10.0", "animations": anims})
    print("daibutsu models written")


if __name__ == "__main__":
    main()
