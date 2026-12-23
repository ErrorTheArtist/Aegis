#!/usr/bin/env python3
import math

from PIL import Image

import gen_nika as GN
from tp_kit import (Atlas, Geo, BP, RP, ENTITY_FORMAT, blend, bx, clamp01, fixed_flip, jitter, mix, noise_fill, put,
                    save, smooth, solid, wjson)

F = GN.F
GOLD = (236, 182, 58)
GOLD_L = (255, 226, 128)
GOLD_D = (176, 116, 28)
GOLD_DEEP = (112, 66, 16)
SHINE = (255, 248, 214)
CURL = (150, 96, 28)
CURL_L = (212, 152, 56)
CURL_D = (80, 46, 12)
ROBE = (204, 82, 30)
ROBE_L = (238, 130, 58)
ROBE_D = (134, 44, 18)
TRIM = (246, 198, 80)
TRIM_D = (168, 112, 30)
BEAD = (70, 34, 22)
BEAD_L = (150, 84, 52)
JEWEL = (206, 28, 44)
JEWEL_L = (255, 122, 130)
LINE = (98, 50, 12)
SLIT = (48, 24, 8)
HALO_A = (255, 252, 226)
HALO_B = (255, 222, 116)
HALO_C = (226, 150, 38)
PETAL_A = (255, 232, 160)
PETAL_B = (255, 248, 238)
PETAL_C = (240, 140, 176)
SKULL = GN.SKULL
BROW = [(3.0, 13.3), (4.8, 11.9), (7.4, 11.1), (10.2, 11.1), (12.6, 11.9), (14.4, 13.3)]
LID = [(4.8, 17.2), (6.4, 16.2), (8.6, 15.8), (10.9, 15.9), (12.7, 16.4), (14.0, 17.1)]
EYE_SLIT = [(6.4, 17.1), (8.8, 16.9), (11.1, 17.0), (12.8, 17.3)]
CREASE = [(5.6, 15.0), (8.4, 14.3), (11.3, 14.4), (13.4, 15.2)]
LIPS = [(11.9, 24.6), (12.7, 25.2), (14.2, 25.65), (16.0, 25.8)]
BEADS = 9
G_BEADS = 13
HALO_AT = (0.0, 29.4, 6.6)
HALO_RING = (6.4, 9.2, 24, 0.5)
G_HALO_AT = (0.0, 56.0, 9.4)
G_HALO_RING = (10.5, 15.5, 28, 0.9)
SCALE = 1.5
SEAT = [0.0, 4.0, 0.49]
RING_SEGS = 18
RING_R = 8.0
LOTUS = [(8, 4.0, 13.0, 5.4, 64, 0), (8, 3.0, 10.0, 4.6, 44, 22.5), (6, 1.8, 7.0, 3.6, 22, 15)]
PAL = {"base": GOLD, "light": GOLD_L, "dark": GOLD_D, "line": GOLD_DEEP, "cuff": TRIM}


def stroke(px, n, pts, w, col, k=1.0, mirror_x=True):
    s = n / 32
    sets = [pts] + ([[(32 - x, y) for x, y in pts]] if mirror_x else [])
    lo = min(y for p in sets for _, y in p) - w - 1
    hi = max(y for p in sets for _, y in p) + w + 1
    for x in range(n):
        for y in range(max(0, int(lo * s)), min(n, int(hi * s) + 1)):
            u, v = (x + 0.5) / s, (y + 0.5) / s
            d = min(GN.path_d(u, v, p) for p in sets)
            a = k * clamp01((w - d) * s + 0.5)
            if a > 0:
                blend(px, x, y, col, a)


def disc(px, n, cx, cy, r, col, k=1.0, mirror_x=False, sx=1.0):
    s = n / 32
    for c in ([cx, 32 - cx] if mirror_x else [cx]):
        for x in range(max(0, int((c - r * sx - 1) * s)), min(n, int((c + r * sx + 1) * s) + 1)):
            for y in range(max(0, int((cy - r - 1) * s)), min(n, int((cy + r + 1) * s) + 1)):
                d = math.hypot(((x + 0.5) / s - c) / sx, (y + 0.5) / s - cy)
                a = k * clamp01((r - d) * s + 0.5)
                if a > 0:
                    blend(px, x, y, col, a)


def paint_gold(base=GOLD, light=GOLD_L, dark=GOLD_D, shine=0.45):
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


def curl_at(px, n, cx, cy, r, mask=None, wrap=True):
    for x in range(int(math.floor(cx - r - 1)), int(math.ceil(cx + r + 1)) + 1):
        for y in range(int(math.floor(cy - r - 1)), int(math.ceil(cy + r + 1)) + 1):
            xx, yy = (x % n, y % n) if wrap else (x, y)
            if not (0 <= xx < n and 0 <= yy < n) or (mask and not mask(xx, yy)):
                continue
            dx, dy = x + 0.5 - cx, y + 0.5 - cy
            d = math.hypot(dx, dy) / r
            if d > 1:
                continue
            c = mix(CURL_L, CURL, smooth(min(1.0, math.hypot(dx + r * 0.4, dy + r * 0.4) / (r * 1.25))))
            a = math.atan2(dy, dx) / (2 * math.pi)
            if r > 2.5 and d > 0.3 and abs(((a + d * 1.1) % 1) - 0.5) < 0.15:
                c = mix(c, CURL_D, 0.5)
            if d > 0.8:
                c = mix(c, CURL_D, 0.55)
            put(px, xx, yy, c)


def lay_curls(px, n, r, rnd, mask=None, wrap=True):
    cols = max(1, int(round(n / (2.04 * r))))
    sx = n / cols
    rows = max(2, int(round(n / (sx * 0.866))) // 2 * 2)
    sy = n / rows
    for j in range(rows):
        for i in range(cols):
            cx = (i + (0.5 if j % 2 else 0.0)) * sx + rnd.uniform(-0.12, 0.12) * r
            cy = (j + 0.5) * sy + rnd.uniform(-0.12, 0.12) * r
            curl_at(px, n, cx, cy, r, mask, wrap)


def paint_curls(r):
    def p(tile, rnd):
        n = tile.size[0]
        px = tile.load()
        for x in range(n):
            for y in range(n):
                put(px, x, y, jitter(CURL_D + (255,), rnd, 0.03))
        lay_curls(px, n, r * n / 32, rnd)
    return p


def paint_robe(base=ROBE, light=ROBE_L, dark=ROBE_D, seams=True):
    def p(tile, rnd):
        n = tile.size[0]
        k = n / 32
        px = tile.load()
        noise_fill(tile, rnd, base, 0.03)
        for _ in range(int(5 * k)):
            x0, drift = rnd.uniform(0, n), rnd.uniform(-0.15, 0.15)
            for y in range(n):
                x = int(round(x0 + drift * y)) % n
                blend(px, x, y, dark, 0.38)
                blend(px, (x + 1) % n, y, light, 0.26)
        if seams:
            for x in range(n):
                for y in range(n):
                    if x % int(16 * k) == 0 or y % int(11 * k) == 0:
                        blend(px, x, y, dark, 0.32)
                    elif x % int(16 * k) == 1 or y % int(11 * k) == 1:
                        blend(px, x, y, light, 0.18)
    return p


def paint_trim(tile, rnd):
    n = tile.size[0]
    k = n / 32
    paint_gold(TRIM, GOLD_L, TRIM_D, 0.25)(tile, rnd)
    px = tile.load()
    for x in range(n):
        for y in range(n):
            u, v = (x / k) % 8 - 3.5, (y / k) % 8 - 3.5
            d = abs(u) + abs(v)
            if 2.4 < d < 3.4:
                blend(px, x, y, TRIM_D, 0.55)
            elif d < 1.1:
                blend(px, x, y, JEWEL, 0.45)


def paint_bead(tile, rnd):
    n = tile.size[0]
    px = tile.load()
    for x in range(n):
        for y in range(n):
            d = math.hypot((x + 0.5) / n - 0.35, (y + 0.5) / n - 0.3)
            put(px, x, y, jitter(mix(BEAD_L, BEAD, smooth(d / 0.75)) + (255,), rnd, 0.03))
            if abs(((x + y * 0.4) / n * 5) % 1 - 0.5) < 0.08:
                blend(px, x, y, (40, 18, 10), 0.3)


def paint_jewel(tile, rnd):
    n = tile.size[0]
    px = tile.load()
    for x in range(n):
        for y in range(n):
            d = math.hypot((x + 0.5) / n - 0.35, (y + 0.5) / n - 0.32)
            put(px, x, y, jitter(mix(JEWEL_L, JEWEL, smooth(d / 0.6)) + (255,), rnd, 0.02))


def paint_halo(tile, rnd):
    n = tile.size[0]
    px = tile.load()
    for x in range(n):
        for y in range(n):
            t = (y + 0.5) / n
            c = mix(HALO_C, HALO_B, smooth(t / 0.3)) if t < 0.3 else mix(HALO_B, HALO_A, smooth((t - 0.3) / 0.7))
            put(px, x, y, jitter(c + (255,), rnd, 0.012))
            if t < 0.09:
                blend(px, x, y, GOLD_DEEP, 0.55)
            if 0.18 < t < 0.24:
                blend(px, x, y, HALO_C, 0.5)
            if abs((x + 0.5) / n * 2 % 1 - 0.5) < 0.06 and t > 0.3:
                blend(px, x, y, (255, 255, 255), 0.4 * t)


def paint_toes(tile, rnd):
    n = tile.size[0]
    paint_gold(shine=0.2)(tile, rnd)
    px = tile.load()
    for x in range(n):
        for y in range(n):
            u = (x + 0.5) / n * 5 % 1
            if u < 0.09 or u > 0.91:
                blend(px, x, y, GOLD_DEEP, 0.55)
            if (y + 0.5) / n < 0.3 and 0.25 < u < 0.75:
                blend(px, x, y, SHINE, 0.35)


def paint_sole(tile, rnd):
    noise_fill(tile, rnd, GOLD_D, 0.05)


def paint_lobe(tile, rnd):
    n = tile.size[0]
    paint_gold(shine=0.25)(tile, rnd)
    px = tile.load()
    stroke(px, n, [(16.0, 12.0), (16.0, 25.5)], 1.0, SLIT, 0.85, False)
    stroke(px, n, [(14.6, 11.0), (14.4, 26.5)], 0.6, GOLD_DEEP, 0.4, False)
    stroke(px, n, [(17.6, 11.5), (17.8, 26.0)], 0.6, SHINE, 0.35, False)
    for x in range(n):
        for y in range(n):
            u = (x + 0.5) / n * 32
            if u < 9.5 or u > 22.5 or (y + 0.5) / n > 0.94:
                blend(px, x, y, GOLD_DEEP, 0.4)


def hairline(u, v):
    edge = min(u, 32 - u)
    return v < 6.6 + 2.0 * ((u - 16) / 16) ** 2 + 3.5 * smooth((2.6 - edge) / 2.6)


def paint_face(tile, rnd):
    n = tile.size[0]
    s = n / 32
    paint_gold(shine=0.18)(tile, rnd)
    px = tile.load()
    hair = lambda x, y: hairline((x + 0.5) / s, (y + 0.5) / s)
    for x in range(n):
        for y in range(n):
            if hair(x, y):
                put(px, x, y, jitter(CURL_D + (255,), rnd, 0.03))
            elif hairline((x + 0.5) / s, (y + 0.5) / s - 1.0):
                blend(px, x, y, GOLD_D, 0.35)
    lay_curls(px, n, 1.6 * s, rnd, hair, False)
    disc(px, n, 8.2, 21.0, 3.2, (246, 160, 60), 0.12, True)
    disc(px, n, 16.0, 30.2, 2.4, GOLD_D, 0.12)
    stroke(px, n, [(p[0], p[1] + 1.1) for p in BROW], 0.55, SHINE, 0.3)
    stroke(px, n, BROW, 0.5, GOLD_DEEP, 0.85)
    stroke(px, n, CREASE, 0.5, GOLD_D, 0.35)
    stroke(px, n, [(7.0, 18.7), (12.0, 18.7)], 0.8, GOLD_D, 0.15)
    stroke(px, n, LID, 0.55, LINE, 0.95)
    stroke(px, n, EYE_SLIT, 0.42, SLIT, 0.9)
    stroke(px, n, [(16.0, 13.6), (16.0, 20.6)], 0.5, SHINE, 0.35, False)
    stroke(px, n, [(17.6, 14.4), (18.2, 21.0)], 0.7, GOLD_D, 0.26, False)
    stroke(px, n, [(13.4, 21.8), (14.6, 22.6), (16.0, 22.9), (17.4, 22.6), (18.6, 21.8)], 0.55, GOLD_D, 0.6, False)
    disc(px, n, 14.6, 22.1, 0.55, LINE, 0.55, True)
    stroke(px, n, [(16.0, 23.4), (16.0, 24.6)], 0.45, GOLD_D, 0.3, False)
    stroke(px, n, LIPS + [(32 - x, y) for x, y in LIPS[::-1]][1:], 0.5, LINE, 0.9, False)
    stroke(px, n, [(11.9, 24.6), (11.4, 24.1)], 0.4, LINE, 0.6)
    stroke(px, n, [(13.8, 26.6), (16.0, 27.0), (18.2, 26.6)], 0.6, SHINE, 0.3, False)
    stroke(px, n, [(14.2, 27.9), (16.0, 28.2), (17.8, 27.9)], 0.55, GOLD_D, 0.35, False)
    disc(px, n, 16.0, 12.3, 0.95, GOLD_D, 0.9)
    disc(px, n, 15.7, 12.0, 0.35, SHINE, 0.8)


def paint_side(tile, rnd):
    n = tile.size[0]
    s = n / 32

    def hair(x, y):
        u, v = (x + 0.5) / s, (y + 0.5) / s
        if v < 9.0 + 1.2 * smooth(u / 32):
            return True
        if u < 9.0 + 2.6 * smooth((v - 20) / 8) and v < 29.5:
            return True
        return u > 28.6 and v < 12.5

    paint_gold(shine=0.2)(tile, rnd)
    px = tile.load()
    for x in range(n):
        for y in range(n):
            if hair(x, y):
                put(px, x, y, jitter(CURL_D + (255,), rnd, 0.03))
    lay_curls(px, n, 1.6 * s, rnd, hair, False)
    for x in range(n):
        for y in range(n):
            u, v = (x + 0.5) / s, (y + 0.5) / s
            d = math.hypot((u - 14.0) / 3.0, (v - 12.6) / 4.6)
            if 0.78 < d < 1.0:
                blend(px, x, y, GOLD_DEEP, 0.55)
            elif d <= 0.78:
                blend(px, x, y, GOLD_D, 0.3 * (1 - d))
            dd = math.hypot((u - 14.4) / 1.5, (v - 12.0) / 2.9)
            if dd < 1:
                blend(px, x, y, GOLD_DEEP, 0.35 * (1 - dd))


def kesa(region, w, h):
    def p(tile, rnd):
        n = tile.size[0]
        g = Image.new("RGBA", tile.size)
        paint_gold(shine=0.3)(g, rnd)
        r = Image.new("RGBA", tile.size)
        paint_robe()(r, rnd)
        gp, rp, px = g.load(), r.load(), tile.load()
        for x in range(n):
            for y in range(n):
                u, v = (x + 0.5) * w / n, (y + 0.5) * h / n
                m = region(u, v)
                px[x, y] = (TRIM + (255,)) if m == 2 else (rp if m == 1 else gp)[x, y]
    return p


def line_side(u, v, a, b):
    return (b[0] - a[0]) * (v - a[1]) - (b[1] - a[1]) * (u - a[0])


def near_line(u, v, a, b, w):
    return GN.seg_d(u, v, a, b) < w


def front_region(u, v):
    a, b = (11.0, 0.0), (0.0, 21.0)
    if near_line(u, v, a, b, 0.9):
        return 2
    if v > 21.0 or line_side(u, v, a, b) < 0:
        return 1
    if math.hypot((u - 4.6) / 4.6, (v - 5.8) / 3.8) - 1 > -0.12 and math.hypot((u - 4.6) / 4.6, (v - 5.8) / 3.8) < 1.0 and v > 6:
        return 3
    return 0


def back_region(u, v):
    a, b = (7.0, 0.0), (18.0, 21.0)
    if near_line(u, v, a, b, 0.9):
        return 2
    return 1 if v > 21.0 or line_side(u, v, a, b) > 0 else 0


def right_region(u, v):
    if 20.3 < v < 21.4:
        return 2
    return 1 if v > 21.0 else 0


def up_region(u, v):
    if 10.4 < u < 11.4:
        return 2
    return 1 if u > 11.0 else 0


def pecs(tile, rnd):
    kesa(front_region, 32, 32)(tile, rnd)
    px = tile.load()
    for x in range(32):
        for y in range(32):
            if front_region(x + 0.5, y + 0.5) == 3:
                blend(px, x, y, GOLD_D, 0.45)


def golden_atlas():
    a = Atlas(256, 32, 7700)
    a.swatch("gold", paint_gold())
    a.swatch("gold_l", paint_gold(GOLD_L, (255, 244, 190), GOLD, 0.35))
    a.swatch("gold_dk", paint_gold(GOLD_D, GOLD, GOLD_DEEP, 0.25))
    a.swatch("curls", paint_curls(1.7))
    a.swatch("face", paint_face)
    a.swatch("side", paint_side)
    a.swatch("lobe", paint_lobe)
    a.swatch("robe", paint_robe())
    a.swatch("robe_dk", paint_robe(ROBE_D, ROBE, (90, 28, 10), False))
    a.swatch("trim", paint_trim)
    a.swatch("trim_dk", paint_gold(TRIM_D, TRIM, GOLD_DEEP, 0.15))
    a.swatch("torso_f", pecs)
    a.swatch("torso_b", kesa(back_region, 32, 32))
    a.swatch("torso_r", kesa(right_region, 32, 32))
    a.swatch("torso_u", kesa(up_region, 32, 32))
    a.swatch("halo", paint_halo)
    a.swatch("halo_rim", paint_gold(HALO_C, HALO_B, GOLD_D, 0.3))
    a.swatch("bead", paint_bead)
    a.swatch("jewel", paint_jewel)
    a.swatch("toes", paint_toes)
    a.swatch("sole", paint_sole)
    return a


def halo(g, a, parent, at, ring, name="halo"):
    r_in, r_out, segs, depth = ring
    g.bone(name, parent, at)
    r = (r_in + r_out) / 2
    w = r_out - r_in
    ln = 2 * math.pi * r / segs * 1.12
    for i in range(segs):
        th = 360 * i / segs
        t = math.radians(th)
        x, y = at[0] + r * math.sin(t), at[1] + r * math.cos(t)
        z = at[2] + (0.06 if i % 2 else -0.06) * (depth / 0.5)
        face = a.fixed("halo", 0, 0, 10, 32)
        bx(g, name, (x - ln / 2, y - w / 2, z - depth / 2), (ln, w, depth),
           {"north": face, "south": face, "up": "halo_rim", "down": "halo_rim", "east": "halo_rim", "west": "halo_rim"},
           rotation=(0, 0, round(th, 3)), pivot=(x, y, z))


def golden_head(a):
    g = Geo("geometry.truepiece.buddha_head", a, bounds=(4, 4.5), offset=(0, 2.2, 0))
    h = g.bone("head", None, (0, 24, 0))
    bx(g, h, SKULL[0], SKULL[1], {"north": a.fixed("face", 0, 0, 32, 32), "east": fixed_flip(a, "side", 0, 0, 32, 32),
                                  "west": a.fixed("side", 0, 0, 32, 32), "south": a.fixed("curls", 0, 0, 32, 32),
                                  "up": a.fixed("curls", 0, 0, 32, 32), "down": "gold_dk"})
    bx(g, h, (-0.75, 26.2, -5.15), (1.5, 2.3, 0.45), F("gold", "gold_l", "gold_dk", north="gold_l", skip=("south",)))
    bx(g, h, (-0.4, 28.95, -4.97), (0.8, 0.8, 0.26), F("gold_l", skip=("south",)))
    bx(g, h, (-3.3, 32.75, -3.0), (6.6, 1.5, 6.6), F("curls", skip=("down",)))
    bx(g, h, (-2.4, 34.1, -2.1), (4.8, 1.2, 4.8), F("curls", skip=("down",)))
    bx(g, h, (-1.4, 35.15, -1.1), (2.8, 0.7, 2.8), F("curls", skip=("down",)))
    bx(g, h, (-0.45, 32.95, -3.35), (0.9, 0.9, 0.5), F("jewel", skip=("south",)))
    for sx in (-1, 1):
        o, s = (4.7, 24.9, -0.35), (0.8, 3.6, 1.85)
        o = o if sx > 0 else (-o[0] - s[0], o[1], o[2])
        lobe = a.fixed("lobe", 8, 0, 16, 32)
        f = {"east": lobe if sx > 0 else None, "west": None if sx > 0 else fixed_flip(a, "lobe", 8, 0, 16, 32),
             "north": "gold", "south": "gold", "up": "gold", "down": "gold_dk"}
        bx(g, h, o, s, f)
    return g


R_ARM = [((-8.6, 11.4, -2.6), (5.2, 3.2, 5.2), F("toes", "gold", "gold_dk")),
         ((-8.45, 14.3, -2.45), (4.9, 10.2, 4.9), F("gold", "gold_l", "gold_dk")),
         ((-8.55, 14.4, -2.55), (5.1, 0.8, 5.1), F("gold_dk", "gold_dk", "gold_dk"))]
L_ARM = R_ARM + [((-8.65, 17.6, -2.65), (5.3, 7.1, 5.3), F("robe", "robe", "robe_dk")),
                 ((-8.75, 17.3, -2.75), (5.5, 0.9, 5.5), F("trim", "trim", "trim_dk"))]
LEG = [((-4.75, 3.3, -2.85), (5.5, 9.25, 5.7), F("robe", "robe", "robe_dk")),
       ((-4.95, 2.6, -3.05), (5.9, 1.2, 6.1), F("trim", "trim", "trim_dk")),
       ((-4.35, 0.5, -2.4), (4.75, 2.4, 4.8), F("gold", "gold", "gold_dk")),
       ((-4.5, -0.45, -3.35), (5.0, 1.45, 6.0), F("gold", "gold", "sole", north=("toes", 0, 0, 32, 8)))]
BAND = ((-1.75, 19.2), 1.6, 13.2, 27.65)


def golden_body(a):
    g = Geo("geometry.truepiece.buddha_body", a, bounds=(5, 4), offset=(0, 1.5, 0))
    b = GN.humanoid_bones(g)
    bx(g, b, (-4.5, 11.6, -2.5), (9.0, 12.85, 5.0), {"north": a.fixed("torso_f", 0, 0, 18, 25.7),
                                                    "south": a.fixed("torso_b", 0, 0, 18, 25.7),
                                                    "west": a.fixed("torso_r", 0, 0, 10, 25.7), "east": "robe",
                                                    "up": a.fixed("torso_u", 0, 0, 18, 10), "down": "robe_dk"})
    (cx, cy), w, ln, rot = BAND
    for z0 in (-3.0, 2.4):
        bx(g, b, (cx - w / 2, cy - ln / 2, z0), (w, ln, 0.6), F("trim", "trim", "trim_dk"), rotation=(0, 0, rot),
           pivot=(cx, cy, z0 + 0.3))
    bx(g, b, (-5.05, 11.0, -3.05), (10.1, 2.45, 6.1), F("trim", "trim", "trim_dk"))
    bx(g, b, (0.8, 10.4, -3.55), (2.2, 2.8, 0.6), F("robe_dk", "robe_dk", "robe_dk", skip=("south",)))
    for i, (piv, rot, o, s) in enumerate((((2.4, 10.7, -3.4), (-3, 0, -4), (1.75, 4.6, -3.7), (1.3, 6.3, 0.45)),
                                          ((1.4, 10.7, -3.35), (-2, 0, 3), (0.8, 5.4, -3.62), (1.2, 5.4, 0.42)))):
        g.bone(f"sash{i}", b, piv, rot)
        bx(g, f"sash{i}", o, s, F("robe_dk", "robe_dk", "robe_dk"))
    for k in range(BEADS):
        t = math.radians(200 + 140 * k / (BEADS - 1))
        x, y = 3.0 * math.cos(t), 23.4 + 3.3 * math.sin(t)
        if k == BEADS // 2:
            bx(g, b, (x - 0.7, y - 0.95, -3.6), (1.4, 1.4, 1.15), solid("bead", skip=("south",)))
            bx(g, b, (x - 0.35, y - 2.75, -3.3), (0.7, 1.9, 0.6), solid("jewel", skip=("south",)))
        else:
            dz = 0.1 if k % 2 else 0.0
            bx(g, b, (x - 0.5, y - 0.5, -3.4 + dz), (1.0, 1.0, 0.95 - dz), solid("bead", skip=("south",)))
    GN.limb_pair(g, a, "rightArm", -1, R_ARM)
    GN.limb_pair(g, a, "leftArm", 1, L_ARM)
    for sx, bone, tag in ((-1, "rightLeg", "r"), (1, "leftLeg", "l")):
        inset = GN.LEFT_INSET if sx > 0 else 0.0
        GN.limb_pair(g, a, bone, sx, LEG, inset)
        g.bone(f"skirt_{tag}", bone, (1.9 * sx, 12.6 + inset, 3.2))
        o, s = (-5.45, 4.2, 2.95), (5.85, 8.3, 0.55)
        o = o if sx < 0 else (-o[0] - s[0], o[1], o[2])
        bx(g, f"skirt_{tag}", (o[0], o[1] + inset, o[2] + inset), (s[0], s[1] - 2 * inset, s[2] - 2 * inset),
           F("robe", "robe", "robe_dk"))
    halo(g, a, b, HALO_AT, HALO_RING)
    return g


def gear_animations():
    body = {"halo": {"rotation": ["0", "0", "q.life_time * 18"],
                     "position": ["0", "math.sin(q.life_time * 60) * 0.25", "0"]}}
    for i in range(2):
        body[f"sash{i}"] = {"rotation": [f"q.modified_move_speed * {20 + 6 * i} + math.sin(q.life_time * {150 + 40 * i}) * 4",
                                         "0", f"-q.modified_move_speed * {26 - 8 * i} - math.sin(q.life_time * {120 + 30 * i}) * 3"]}
    for tag in ("r", "l"):
        body[f"skirt_{tag}"] = {"rotation": [f"q.modified_move_speed * 18 + math.sin(q.life_time * {160 if tag == 'r' else 175}) * 2",
                                             "0", "0"]}
    return {"animation.truepiece.buddha.body": {"loop": True, "bones": body}}


def gear_files():
    a = golden_atlas()
    for g in (golden_head(a), golden_body(a)):
        wjson(RP / "models" / "entity" / f"{g.ident.split('.')[-1]}.geo.json", g.json(), compact=True)
    save(a.img, RP / "textures" / "models" / "armor" / "truepiece" / "daibutsu_golden.png")
    for item, geo, anim in (("daibutsu_head", "geometry.truepiece.buddha_head", None),
                            ("daibutsu_body", "geometry.truepiece.buddha_body", "animation.truepiece.buddha.body")):
        desc = {"identifier": f"truepiece:{item}",
                "materials": {"default": "armor", "enchanted": "armor_enchanted"},
                "textures": {"default": "textures/models/armor/truepiece/daibutsu_golden",
                             "enchanted": "textures/misc/enchanted_item_glint"},
                "geometry": {"default": geo},
                "render_controllers": ["controller.render.armor"]}
        if anim:
            desc["animations"] = {"sway": anim}
            desc["scripts"] = {"animate": ["sway"]}
        wjson(RP / "attachables" / f"{item}.json", {"format_version": "1.10.0", "minecraft:attachable": {"description": desc}})
    return gear_animations()


def chest_region(u, v):
    x, y = -13.4 + u / 2, 46.8 - v / 2
    return robe_at(x, y)


def belly_region(u, v):
    x, y = -11.6 + u / 2, 36.0 - v / 2
    return robe_at(x, y)


def chest_back_region(u, v):
    x, y = 13.4 - u / 2, 46.8 - v / 2
    return robe_at(x, y)


def belly_back_region(u, v):
    x, y = 11.6 - u / 2, 36.0 - v / 2
    return robe_at(x, y)


def chest_up_region(u, v):
    return robe_at(-13.4 + u / 2, 47.0)


def robe_at(x, y):
    d = (x - (y - 39.0)) / math.sqrt(2)
    if abs(d) < 0.9:
        return 2
    return 1 if d > 0 else 0


def giant_kesa(region, w, h, belly=False):
    def p(tile, rnd):
        kesa(region, w, h)(tile, rnd)
        n = tile.size[0]
        px = tile.load()
        for x in range(n):
            for y in range(n):
                u, v = (x + 0.5) * w / n, (y + 0.5) * h / n
                if region(u, v) != 0:
                    continue
                if belly:
                    d = math.hypot((u - 23.2) / 23.2, (v - 9.0) / 9.5)
                    blend(px, x, y, GOLD_D, 0.4 * smooth((d - 0.55) / 0.45))
                    blend(px, x, y, SHINE, 0.25 * (1 - smooth(d / 0.4)))
                    if math.hypot(u - 23.2, (v - 11.8) * 1.3) < 1.4:
                        blend(px, x, y, GOLD_DEEP, 0.75)
                else:
                    for cx in (13.4, 40.2):
                        dd = math.hypot((u - cx) / 11.0, (v - 9.0) / 8.0)
                        if 0.85 < dd < 1.0 and v > 9.0:
                            blend(px, x, y, GOLD_D, 0.5)
                        elif dd < 0.85:
                            blend(px, x, y, SHINE, 0.18 * (1 - dd))
    return p


def paint_palm(tile, rnd):
    n = tile.size[0]
    s = n / 32
    paint_gold(GOLD_L, (255, 240, 180), GOLD, 0.2)(tile, rnd)
    px = tile.load()
    for x in range(n):
        for y in range(n):
            u, v = (x + 0.5) / s, (y + 0.5) / s
            if v > 17.5 and any(abs(u - c) < 0.45 for c in (10.1, 16.0, 21.9)):
                blend(px, x, y, GOLD_DEEP, 0.6)
            if v > 17.5 and any(abs(v - c) < 0.35 for c in (22.5, 27.0)) and 4.5 < u < 27.5:
                blend(px, x, y, GOLD_D, 0.4)
            d = math.hypot((u - 16) * 1.36, v - 9.2)
            if abs(d - 5.0) < 0.55 or abs(d - 1.3) < 0.5:
                blend(px, x, y, GOLD_DEEP, 0.75)
            elif d < 5.0 and d > 1.6:
                ang = math.degrees(math.atan2(v - 9.2, (u - 16) * 1.36)) % 45
                if ang < 4.5 or ang > 40.5:
                    blend(px, x, y, GOLD_DEEP, 0.6)
    stroke(px, n, [(6.0, 15.5), (12.0, 14.6), (25.0, 16.0)], 0.4, GOLD_D, 0.45, False)


def giant_atlas():
    a = Atlas(512, 64, 7720)
    a.swatch("gold", paint_gold())
    a.swatch("gold_l", paint_gold(GOLD_L, (255, 244, 190), GOLD, 0.35))
    a.swatch("gold_dk", paint_gold(GOLD_D, GOLD, GOLD_DEEP, 0.25))
    a.swatch("curls", paint_curls(1.55))
    a.swatch("crown", paint_curls(1.45))
    a.swatch("face", paint_face)
    a.swatch("side", paint_side)
    a.swatch("lobe", paint_lobe)
    a.swatch("robe", paint_robe())
    a.swatch("robe_dk", paint_robe(ROBE_D, ROBE, (90, 28, 10), False))
    a.swatch("trim", paint_trim)
    a.swatch("trim_dk", paint_gold(TRIM_D, TRIM, GOLD_DEEP, 0.15))
    a.swatch("chest", giant_kesa(chest_region, 64, 64))
    a.swatch("chest_b", giant_kesa(chest_back_region, 64, 64))
    a.swatch("chest_u", giant_kesa(chest_up_region, 64, 64))
    a.swatch("belly", giant_kesa(belly_region, 64, 64, True))
    a.swatch("belly_b", giant_kesa(belly_back_region, 64, 64))
    a.swatch("palm", paint_palm)
    a.swatch("toes", paint_toes)
    a.swatch("sole", paint_sole)
    a.swatch("halo", paint_halo)
    a.swatch("halo_rim", paint_gold(HALO_C, HALO_B, GOLD_D, 0.3))
    a.swatch("bead", paint_bead)
    a.swatch("jewel", paint_jewel)
    return a


G_ARM = [((-20.6, 37.6, -5.4), (9.2, 9.0, 10.8), F("gold", "gold_l", "gold_dk")),
         ((-20.0, 28.6, -4.6), (8.0, 10.0, 9.2), F("gold", "gold_l", "gold_dk"))]
G_SLEEVE = [((-21.0, 27.6, -5.8), (10.0, 19.8, 11.6), F("robe", "robe", "robe_dk")),
            ((-21.3, 27.0, -6.1), (10.6, 1.6, 12.2), F("trim", "trim", "trim_dk"))]
G_FORE = [((-19.8, 19.0, -4.4), (7.6, 11.2, 8.8), F("gold", "gold_l", "gold_dk")),
          ((-20.1, 19.4, -4.7), (8.2, 1.4, 9.4), F("trim", "trim", "trim_dk"))]
G_HAND = [((-20.2, 8.6, -2.0), (8.4, 11.4, 4.0), F("gold", "gold_l", "gold_dk", north=("palm", 8.5, 0, 47, 64),
                                                   south="gold_l")),
          ((-22.1, 12.4, -2.4), (2.4, 6.0, 2.8), F("gold", "gold_l", "gold_dk"))]


def mirror_parts(parts):
    out = []
    for o, s, f in parts:
        f = dict(f)
        f["east"], f["west"] = f.get("west"), f.get("east")
        out.append(((-o[0] - s[0], o[1], o[2]), s, f))
    return out


def fixed_faces(a, faces, flip=False):
    out = {}
    for k, v in faces.items():
        if isinstance(v, tuple):
            out[k] = fixed_flip(a, *v) if flip else a.fixed(*v)
        else:
            out[k] = v
    return out


def parts(g, a, bone, items, flip):
    for o, s, f in (mirror_parts(items) if flip else items):
        bx(g, bone, o, s, fixed_faces(a, f, flip))


def giant_geo(a):
    g = Geo("geometry.truepiece.great_buddha", a, bounds=(16, 14), offset=(0, 6.0, 0))
    g.bone("root", None, (0, 0, 0))
    for name, sx in (("leg0", -1), ("leg1", 1)):
        x = 6.8 * sx
        g.bone(name, "root", (x, 22, 0))
        bx(g, name, (x - 5.6, 11.4, -5.6), (11.2, 11.8, 11.2), F("robe", "robe", "robe_dk"))
        kn = f"{name}_k"
        g.bone(kn, name, (x, 12.0, 0))
        bx(g, kn, (x - 5.9, 3.8, -5.9), (11.8, 8.6, 11.8), F("robe", "robe", "robe_dk"))
        bx(g, kn, (x - 6.3, 2.6, -6.3), (12.6, 1.8, 12.6), F("trim", "trim", "trim_dk"))
        bx(g, kn, (x - 4.0, 1.4, -4.0), (8.0, 2.0, 8.0), F("gold", "gold", "gold_dk"))
        bx(g, kn, (x - 4.6, 0.0, -8.6), (9.2, 2.4, 12.4), F("gold", "gold", "sole", north=a.fixed("toes", 0, 0, 64, 16)))
    g.bone("body", "root", (0, 22, 0))
    bx(g, "body", (-12.6, 17.2, -8.4), (25.2, 9.0, 16.8), F("robe", "robe", "robe_dk"))
    bx(g, "body", (-13.0, 25.6, -8.8), (26.0, 2.8, 17.6), F("trim", "trim", "trim_dk"))
    bx(g, "body", (-11.6, 27.6, -10.4), (23.2, 8.4, 18.0), {"north": a.fixed("belly", 0, 0, 46.4, 16.8),
                                                           "south": a.fixed("belly_b", 0, 0, 46.4, 16.8),
                                                           "east": "robe", "west": "gold", "up": "gold", "down": "gold_dk"})
    bx(g, "body", (-13.4, 35.4, -8.0), (26.8, 11.4, 15.0), {"north": a.fixed("chest", 0, 0, 53.6, 22.8),
                                                           "south": a.fixed("chest_b", 0, 0, 53.6, 22.8),
                                                           "east": "robe", "west": "gold",
                                                           "up": a.fixed("chest_u", 0, 0, 53.6, 30), "down": "gold_dk"})
    bx(g, "body", (-4.6, 46.4, -5.0), (9.2, 2.8, 8.4), F("gold", "gold", "gold_dk"))
    for z0, (c, ln), lo in ((-8.75, ((2.4, 41.2), 17.6), "chest"), (-11.15, ((-7.2, 31.8), 12.6), "belly"),
                            (6.95, ((2.4, 41.2), 17.6), "chest"), (7.65, ((-7.2, 31.8), 12.6), "belly")):
        bx(g, "body", (c[0] - 1.6, c[1] - ln / 2, z0), (3.2, ln, 0.9), F("trim", "trim", "trim_dk"), rotation=(0, 0, 45),
           pivot=(c[0], c[1], z0 + 0.45))
    for k in range(G_BEADS):
        t = math.radians(200 + 140 * k / (G_BEADS - 1))
        x, y = 6.4 * math.cos(t), 45.6 + 7.0 * math.sin(t)
        if k == G_BEADS // 2:
            bx(g, "body", (x - 1.5, y - 1.2, -10.2), (3.0, 3.0, 2.3), solid("bead", skip=("south",)))
        else:
            dz = (k % 3) * 0.1
            bx(g, "body", (x - 1.1, y - 1.1, -10.0 + dz), (2.2, 2.2, 2.1 - dz), solid("bead", skip=("south",)))
    for arm, sx, flip in (("arm_r", -1, False), ("arm_l", 1, True)):
        x = 16.0 * sx
        g.bone(arm, "body", (x, 44.0, 0.0), (0, 0, -7 * sx))
        parts(g, a, arm, G_ARM + (G_SLEEVE if flip else []), flip)
        kn = f"{arm}_k"
        g.bone(kn, arm, (x, 29.6, 0.0))
        parts(g, a, kn, G_FORE, flip)
        hand = "hand_r" if sx < 0 else "hand_l"
        g.bone(hand, kn, (x, 19.6, 0.0), (0, 180, 0) if sx < 0 else None)
        parts(g, a, hand, G_HAND, flip)
    g.bone("head", "body", (0, 47.6, -1.0))
    bx(g, "head", (-8.0, 47.2, -9.0), (16.0, 15.0, 16.0), {"north": a.fixed("face", 0, 0, 64, 64),
                                                          "east": fixed_flip(a, "side", 0, 0, 64, 64),
                                                          "west": a.fixed("side", 0, 0, 64, 64), "south": "curls",
                                                          "up": "crown", "down": "gold_dk"})
    bx(g, "head", (-1.7, 51.6, -10.5), (3.4, 4.8, 1.6), F("gold", "gold_l", "gold_dk", north="gold_l", skip=("south",)))
    bx(g, "head", (-0.75, 57.4, -9.7), (1.5, 1.5, 0.8), F("gold_l", skip=("south", "down")))
    bx(g, "head", (-5.2, 61.8, -5.6), (10.4, 2.8, 10.4), F("crown", skip=("down",)))
    bx(g, "head", (-3.8, 64.4, -4.2), (7.6, 2.0, 7.6), F("crown", skip=("down",)))
    bx(g, "head", (-2.3, 66.2, -2.7), (4.6, 1.1, 4.6), F("crown", skip=("down",)))
    bx(g, "head", (-0.9, 62.4, -6.1), (1.8, 1.8, 1.0), F("jewel", skip=("south", "down")))
    for sx in (-1, 1):
        o, s = (7.9, 46.2, -1.6), (1.8, 9.2, 3.4)
        o = o if sx > 0 else (-o[0] - s[0], o[1], o[2])
        f = {"east": a.fixed("lobe", 8, 0, 16, 32) if sx > 0 else None,
             "west": None if sx > 0 else fixed_flip(a, "lobe", 8, 0, 16, 32),
             "north": "gold", "south": "gold", "up": "gold", "down": "gold_dk"}
        bx(g, "head", o, s, f)
    halo(g, a, "body", G_HALO_AT, G_HALO_RING)
    return g


PRE = [
    "v.grow = q.property('truepiece:grow');",
    "v.act = q.property('truepiece:act');",
    "v.move = math.lerp(v.move ?? 0, math.clamp(q.modified_move_speed * 2.0, 0, 1), math.min(1, q.delta_time * 5));",
    "v.air = math.lerp(v.air ?? 0, q.is_on_ground ? 0 : 1, math.min(1, q.delta_time * 8));",
    "v.g = q.modified_distance_moved * 15;",
    "v.t1 = v.act == 1 ? (v.t1 ?? 0) + q.delta_time : 0;",
    "v.wind = v.t1 > 0 ? math.clamp(v.t1 / 0.2, 0, 1) * (1 - math.clamp((v.t1 - 0.2) / 0.12, 0, 1))"
    " : math.lerp(v.wind ?? 0, 0, math.min(1, q.delta_time * 8));",
    "v.push = v.t1 > 0 ? math.clamp((v.t1 - 0.2) / 0.12, 0, 1) : math.lerp(v.push ?? 0, 0, math.min(1, q.delta_time * 4));",
    "v.t2 = v.act == 2 ? (v.t2 ?? 0) + q.delta_time : 0;",
    "v.open = v.t2 > 0 ? math.clamp(v.t2 / 0.3, 0, 1) * (1 - math.clamp((v.t2 - 0.3) / 0.1, 0, 1))"
    " : math.lerp(v.open ?? 0, 0, math.min(1, q.delta_time * 8));",
    "v.clap = v.t2 > 0 ? math.clamp((v.t2 - 0.3) / 0.1, 0, 1) : math.lerp(v.clap ?? 0, 0, math.min(1, q.delta_time * 4));",
    "v.t3 = v.act == 3 ? (v.t3 ?? 0) + q.delta_time : 0;",
    "v.lift = v.t3 > 0 ? math.clamp(v.t3 / 0.35, 0, 1) * (1 - math.clamp((v.t3 - 0.35) / 0.13, 0, 1))"
    " : math.lerp(v.lift ?? 0, 0, math.min(1, q.delta_time * 8));",
    "v.press = v.t3 > 0 ? math.clamp((v.t3 - 0.35) / 0.13, 0, 1) : math.lerp(v.press ?? 0, 0, math.min(1, q.delta_time * 4));",
    "v.both = math.min(1, v.open + v.clap + v.lift + v.press);",
    "v.calm = 1 - math.min(1, v.both + v.wind + v.push);",
    "v.lcalm = 1 - v.both;",
]
VARS = ("g", "move", "air", "wind", "push", "open", "clap", "lift", "press", "both", "calm", "lcalm")


def giant_bones():
    rest = "(1 - v.move)"
    b = {
        "root": {"position": ["0", "math.abs(math.cos(v.g)) * 0.9 * v.move * (1 - v.air) - 2.5 * v.press", "0"]},
        "body": {"rotation": [f"math.sin(q.life_time * 60) * 1.0 * {rest} + 4 * v.move - 3 * v.lift + 8 * v.press"
                              " - 2 * v.wind + 2 * v.push", "math.sin(v.g) * 3 * v.move", "math.sin(v.g) * 2.5 * v.move"]},
        "head": {"rotation": ["math.sin(q.life_time * 40) * 1.2 - 2 * v.move - 8 * v.press + 2 * v.lift",
                              f"math.sin(q.life_time * 17) * 2.5 * v.calm * {rest}", "0"]},
        "halo": {"rotation": ["0", "0", "q.life_time * 14"],
                 "position": ["0", "math.sin(q.life_time * 55) * 0.5", "0"],
                 "scale": "1 + 0.08 * (v.push + v.clap + v.press)"},
        "arm_r": {"rotation": ["(-14 - math.cos(v.g) * 6 * v.move + math.sin(q.life_time * 60) * 1.2) * v.calm"
                               " + 26 * v.wind - 84 * v.push - 16 * v.open - 84 * v.clap - 168 * v.lift - 52 * v.press"
                               " - 30 * v.air", "-6 * v.push - 26 * v.clap", "76 * v.open"]},
        "arm_r_k": {"rotation": ["-128 * v.calm - 40 * v.wind - 10 * v.open - 10 * v.clap - 10 * v.press", "0", "0"]},
        "hand_r": {"rotation": ["24 * v.calm - 20 * v.wind + 84 * v.push - 30 * v.press", "90 * v.clap", "0"]},
        "arm_l": {"rotation": ["(-10 + math.cos(v.g) * 8 * v.move + math.sin(q.life_time * 60 + 90) * 1.2) * v.lcalm"
                               " - 16 * v.open - 84 * v.clap - 168 * v.lift - 52 * v.press - 30 * v.air",
                               "26 * v.clap", "-76 * v.open"]},
        "arm_l_k": {"rotation": ["-22 * v.lcalm - 10 * v.open - 10 * v.clap - 10 * v.press", "0", "0"]},
        "hand_l": {"rotation": ["8 * v.lcalm - 30 * v.press", "90 * v.clap + 180 * v.press", "0"]},
    }
    for leg, ph in (("leg0", 0), ("leg1", 180)):
        b[leg] = {"rotation": [f"math.cos(v.g + {ph}) * 20 * v.move * (1 - v.air) - 22 * v.air - 10 * v.press", "0", "0"]}
        b[f"{leg}_k"] = {"rotation": [f"math.max(0, math.sin(v.g + {ph})) * 30 * v.move * (1 - v.air) + 34 * v.air"
                                      " + 18 * v.press", "0", "0"]}
    return b


def giant_files():
    a = giant_atlas()
    wjson(RP / "models" / "entity" / "great_buddha.geo.json", giant_geo(a).json(), compact=True)
    save(a.img, RP / "textures" / "entity" / "truepiece" / "great_buddha.png")
    wjson(RP / "entity" / "great_buddha.entity.json", {"format_version": "1.10.0", "minecraft:client_entity": {"description": {
        "identifier": "truepiece:great_buddha",
        "materials": {"default": "entity"},
        "textures": {"default": "textures/entity/truepiece/great_buddha"},
        "geometry": {"default": "geometry.truepiece.great_buddha"},
        "animations": {"move": "animation.truepiece.great_buddha.move"},
        "scripts": {"pre_animation": PRE, "scale": f"v.grow * {SCALE}", "animate": ["move"]},
        "render_controllers": ["controller.render.truepiece.default"],
        "enable_attachables": False}}})
    immune = ["fall", "suffocation", "fly_into_wall", "drowning", "in_wall", "magma", "freezing", "campfire",
              "soul_campfire", "stalactite", "stalagmite", "fire", "fire_tick", "lava"]
    wjson(BP / "entities" / "great_buddha.json", {"format_version": ENTITY_FORMAT, "minecraft:entity": {
        "description": {"identifier": "truepiece:great_buddha", "is_spawnable": False, "is_summonable": True,
                        "properties": {"truepiece:grow": {"type": "float", "range": [0.0, 1.0], "default": 1.0,
                                                          "client_sync": True},
                                       "truepiece:act": {"type": "int", "range": [0, 3], "default": 0, "client_sync": True}}},
        "component_groups": {"truepiece:gone": {"minecraft:instant_despawn": {}}},
        "events": {"truepiece:vanish": {"add": {"component_groups": ["truepiece:gone"]}}},
        "components": {
            "minecraft:type_family": {"family": ["truepiece_mount", "truepiece_buddha"]},
            "minecraft:collision_box": {"width": 3.0, "height": 4.4},
            "minecraft:custom_hit_test": {"hitboxes": [{"width": 3.8, "height": 6.4, "pivot": [0, 3.2, 0]}]},
            "minecraft:health": {"value": 800, "max": 800},
            "minecraft:physics": {},
            "minecraft:jump.static": {},
            "minecraft:is_tamed": {},
            "minecraft:fire_immune": {},
            "minecraft:knockback_resistance": {"value": 1.0},
            "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": False},
            "minecraft:breathable": {"total_supply": 15, "suffocate_time": 0, "breathes_air": True, "breathes_water": True},
            "minecraft:movement": {"value": 0.2},
            "minecraft:movement.basic": {},
            "minecraft:navigation.walk": {"avoid_water": True},
            "minecraft:horse.jump_strength": {"value": 0.6},
            "minecraft:can_power_jump": {},
            "minecraft:input_ground_controlled": {},
            "minecraft:variable_max_auto_step": {"base_value": 1.0625, "controlled_value": 2.0625,
                                                 "jump_prevented_value": 1.0625},
            "minecraft:damage_sensor": {"triggers": [{"cause": c, "deals_damage": "no"} for c in immune]},
            "minecraft:rideable": {
                "seat_count": 1, "crouching_skip_interact": True, "pull_in_entities": False, "family_types": ["player"],
                "interact_text": "", "on_rider_exit_event": "truepiece:vanish",
                "seats": {"position": SEAT, "third_person_camera_radius": 13.0,
                          "camera_relax_distance_smoothing": 6.0}},
            "minecraft:behavior.player_ride_tamed": {"priority": 0},
        }}})
    return {"animation.truepiece.great_buddha.move": {"loop": True, "bones": giant_bones()}}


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
    anims.update(giant_files())
    anims.update(fx_files())
    wjson(RP / "animations" / "daibutsu.animation.json", {"format_version": "1.10.0", "animations": anims})
    print("daibutsu models written")


if __name__ == "__main__":
    main()
