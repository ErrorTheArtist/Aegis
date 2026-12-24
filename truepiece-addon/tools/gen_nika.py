#!/usr/bin/env python3
import math
import random

from PIL import Image

from tp_kit import (BP, ENTITY_FORMAT, RP, Atlas, Geo, blend, bx, fixed_flip, jitter, mirror, mix, noise_fill, put,
                    save, shade, smooth, wjson)

T = Image.Transpose
SKIN = (226, 168, 124)
SKIN_LIGHT = (244, 198, 158)
SKIN_DARK = (178, 120, 86)
HAKI = (22, 18, 28)
HAKI_SHINE = (78, 70, 98)
HAKI_RED = (140, 22, 32)
VEST = (196, 38, 46)
VEST_LIGHT = (230, 82, 80)
VEST_DARK = (120, 20, 30)
SHORTS = (52, 92, 172)
SHORTS_LIGHT = (96, 138, 212)
SHORTS_DARK = (28, 52, 108)
SASH = (236, 192, 66)
SASH_DARK = (178, 128, 34)
HAIR = (26, 24, 32)
HAIR_LIGHT = (70, 74, 100)
STEAM = (222, 222, 230)
STEAM_LIGHT = (248, 248, 252)
STEAM_DARK = (168, 168, 184)
WHITE = (244, 242, 246)
WHITE_SHADE = (208, 204, 222)
WHITE_DEEP = (168, 160, 190)
RIM = (214, 38, 50)
RIM_DARK = (140, 18, 30)
INK = (16, 12, 14)
EYE = (250, 248, 244)
TEETH = (250, 248, 238)
TEETH_SHADE = (204, 196, 182)
MOUTH = (92, 22, 30)
TONGUE = (226, 102, 120)
SASH5 = (124, 72, 172)
SASH5_LIGHT = (166, 116, 210)
SASH5_DARK = (80, 42, 120)
SANDAL = (150, 104, 62)
SANDAL_DARK = (96, 62, 36)
LEFT_INSET = 0.1
SKULL = ((-4.75, 23.4, -4.75), (9.5, 9.5, 9.5))

IRIS5 = (238, 88, 152)
IRIS5_RING = (148, 26, 86)
SCAR = (160, 92, 78)
SCAR_DARK = (104, 54, 46)
TEAR = (150, 212, 248)
B_LID = ((0.6, 15.0), (2.0, 16.2), (8.0, 18.4), (12.8, 20.4))
B_IRIS = (9.6, 21.2)
S_IRIS = (9.2, 18.4)
S_BROW = ((0.4, 11.4), (3.4, 12.4), (6.8, 13.1), (10.2, 13.3), (12.6, 12.7), (13.7, 11.5), (13.2, 10.4), (12.1, 10.6),
          (11.9, 11.5))
BOUND_TIPS = [(1.0, 3.4, 2.2), (4.6, 4.6, 2.3), (8.4, 3.6, 2.2), (12.2, 4.8, 2.3), (16.0, 6.2, 2.2), (19.8, 4.8, 2.3),
              (23.6, 3.6, 2.2), (27.4, 4.6, 2.3), (31.0, 3.4, 2.2)]
SUN_TIPS = [(1.4, 2.0, 2.4), (5.6, 2.6, 2.6), (10.0, 1.8, 2.4), (14.0, 2.4, 2.4), (18.0, 2.4, 2.4), (22.0, 1.8, 2.4),
            (26.4, 2.6, 2.6), (30.6, 2.0, 2.4)]
BOUND_PAL = {"H": HAIR, "h": HAIR_LIGHT, "K": INK, "W": EYE, "G": (255, 255, 255), "r": RIM_DARK, "R": RIM,
             "P": (60, 8, 14), "T": TEETH, "t": TEETH_SHADE, "M": MOUTH, "n": SKIN_DARK, "s": SCAR, "S": SCAR_DARK}
SUN_PAL = {"H": WHITE, "h": (255, 255, 255), "d": WHITE_DEEP, "B": (255, 255, 255), "b": WHITE_SHADE, "K": INK,
           "W": EYE, "G": (255, 255, 255), "r": IRIS5_RING, "R": IRIS5, "P": INK, "T": TEETH, "t": TEETH_SHADE,
           "M": MOUTH, "Q": TONGUE, "n": SKIN_DARK, "s": SCAR, "S": SCAR_DARK, "c": TEAR}
FRONT_FLAMES = [(0, 0, 58, 13, 4.2, 1.6), (3, 0, 78, 9, 2.6, 1.2), (32, 0, 122, 13, 4.2, 1.6), (29, 0, 102, 9, 2.6, 1.2)]
BACK_FLAMES = [(0, 0, 50, 15, 4.6, 1.8), (5, 0, 84, 11, 3.0, 1.4), (32, 0, 130, 15, 4.6, 1.8), (27, 0, 96, 11, 3.0, 1.4),
               (16, 0, 90, 6, 2.2, 0.8)]
SIDE_FLAMES = [(3, 0, 88, 12, 3.6, 1.6), (12, 0, 94, 16, 4.4, 2.0), (21, 0, 86, 11, 3.4, 1.4), (26, 0, 100, 7, 2.4, 1.0)]
ARM_FLAMES_A = [(7, 31.5, -88, 15, 4.0, 2.0), (18, 31.5, -94, 21, 5.0, 2.6), (27, 31.5, -84, 11, 3.0, 1.6)]
ARM_FLAMES_B = [(5, 31.5, -92, 18, 4.4, 2.2), (15, 31.5, -86, 12, 3.4, 1.6), (25, 31.5, -90, 20, 4.8, 2.4)]
LEG_FLAMES = [(9, 31.5, -90, 13, 4.0, 1.8), (22, 31.5, -88, 17, 4.6, 2.2)]


def paint_skin(base=SKIN, light=SKIN_LIGHT, dark=SKIN_DARK, blot=0.1):
    def p(tile, rnd):
        n = tile.size[0]
        px = tile.load()
        for x in range(n):
            for y in range(n):
                put(px, x, y, jitter(mix(light, base, smooth(0.2 + 0.7 * y / (n - 1))) + (255,), rnd, 0.022))
        for _ in range(n // 3):
            cx, cy, r = rnd.uniform(0, n), rnd.uniform(0, n), rnd.uniform(2.5, 6)
            for x in range(n):
                for y in range(n):
                    d = math.hypot(x - cx, y - cy) / r
                    if d < 1:
                        blend(px, x, y, dark, blot * (1 - d))
    return p


def paint_cloth(base, light, dark, folds=5, hem=0):
    def p(tile, rnd):
        n = tile.size[0]
        px = tile.load()
        noise_fill(tile, rnd, base, 0.035)
        for k in range(folds):
            x0 = rnd.uniform(0, n)
            drift = rnd.uniform(-0.12, 0.12)
            for y in range(n):
                x = int(round(x0 + drift * y)) % n
                blend(px, x, y, dark, 0.45)
                blend(px, (x + 1) % n, y, light, 0.3)
        for y in range(n - hem, n):
            for x in range(n):
                blend(px, x, y, dark, 0.5)
    return p


def paint_strands(base, light, dark, density=2.4):
    def p(tile, rnd):
        n = tile.size[0]
        px = tile.load()
        noise_fill(tile, rnd, base, 0.04)
        for _ in range(int(n * density)):
            x, y0, ln = rnd.randrange(n), rnd.randrange(n), rnd.randint(4, 12)
            c = light if rnd.random() < 0.5 else dark
            drift = rnd.uniform(-0.3, 0.3)
            for i in range(ln):
                blend(px, int(round(x + drift * i)) % n, (y0 + i) % n, c, 0.6)
    return p


def paint_puffs(base, light, dark):
    def p(tile, rnd):
        n = tile.size[0]
        px = tile.load()
        noise_fill(tile, rnd, base, 0.02)
        for _ in range(9):
            cx, cy, r = rnd.uniform(0, n), rnd.uniform(0, n), rnd.uniform(4, 9)
            for x in range(n):
                for y in range(n):
                    dx, dy = (x - cx) / r, (y - cy) / r
                    d = math.hypot(dx, dy)
                    if d < 1:
                        blend(px, x, y, light, 0.5 * (1 - d) * (1 - max(0, dy)))
                        if 0.78 < d < 1 and dy > 0.1:
                            blend(px, x, y, dark, 0.55)
        for x in range(n):
            for y in range(n):
                blend(px, x, y, dark, 0.22 * smooth((y - n * 0.55) / (n * 0.45)))
    return p


def paint_haki(base=HAKI, shine=HAKI_SHINE, red=HAKI_RED, flames=5):
    def p(tile, rnd):
        n = tile.size[0]
        px = tile.load()
        noise_fill(tile, rnd, base, 0.1)
        for _ in range(3):
            y0, amp, ph = rnd.uniform(0, n), rnd.uniform(0.6, 2.2), rnd.uniform(0, 6.3)
            for x in range(n):
                y = int(round(y0 + math.sin(x * 0.33 + ph) * amp)) % n
                blend(px, x, y, shine, 0.6)
                blend(px, x, (y + 1) % n, shine, 0.25)
        for _ in range(flames):
            x0, y0 = rnd.uniform(0, n), rnd.uniform(n * 0.35, n)
            h, w = rnd.uniform(7, 15), rnd.uniform(2.2, 4.2)
            for i in range(int(h * 3)):
                t = i / (h * 3)
                x = x0 + math.sin(t * 6 + x0) * 1.4
                half = w * (1 - t)
                for dx in range(-4, 5):
                    blend(px, int(round(x + dx * half / 4)) % n, int(round(y0 - t * h)) % n, red, 0.5 * (1 - t))
    return p


def flame_mask(n, tongues, seed):
    rnd = random.Random(seed)
    m = [[False] * n for _ in range(n)]
    for x0, y0, ang, ln, w0, wav in tongues:
        ph = rnd.uniform(0, 6.3)
        dx, dy = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        steps = max(2, int(ln * 3))
        for i in range(steps + 1):
            t = i / steps
            off = math.sin(t * math.pi * 2.2 + ph) * wav * t
            cx, cy = x0 + dx * ln * t - dy * off, y0 + dy * ln * t + dx * off
            r = w0 * (1 - t) ** 0.85 + 0.3
            for x in range(max(0, int(cx - r - 1)), min(n, int(cx + r + 2))):
                for y in range(max(0, int(cy - r - 1)), min(n, int(cy + r + 2))):
                    if (x + 0.5 - cx) ** 2 + (y + 0.5 - cy) ** 2 <= r * r:
                        m[x][y] = True
    return m


def ink_flames(px, n, m, rnd, fill=True, glow=True):
    for x in range(n):
        for y in range(n):
            near = [m[x + dx][y + dy] for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)) if 0 <= x + dx < n and 0 <= y + dy < n]
            if m[x][y]:
                if not all(near):
                    put(px, x, y, jitter(RIM + (255,), rnd, 0.05))
                elif fill:
                    put(px, x, y, jitter(mix(HAKI, HAKI_SHINE, 0.25 * (rnd.random() < 0.15)) + (255,), rnd, 0.08))
            elif glow and any(near):
                blend(px, x, y, RIM_DARK, 0.45)


def paint_torso(tongues, seed, abs_from=None, spine=False):
    def p(tile, rnd):
        n = tile.size[0]
        paint_skin(blot=0.05)(tile, rnd)
        px = tile.load()
        if abs_from is not None:
            for x in range(n):
                for y in range(abs_from, n):
                    if abs(x + 0.5 - n / 2) < 0.8 or ((y - abs_from) % 7 == 6 and 6 < x < n - 6):
                        blend(px, x, y, SKIN_DARK, 0.5)
        if spine:
            for y in range(n):
                blend(px, n // 2, y, SKIN_DARK, 0.4)
                blend(px, n // 2 - 1, y, SKIN_DARK, 0.2)
        ink_flames(px, n, flame_mask(n, tongues, seed), rnd)
    return p


def paint_pecs(tile, rnd):
    n = tile.size[0]
    paint_skin(blot=0.05)(tile, rnd)
    px = tile.load()
    for x0, outer in ((0, 0), (16, 32)):
        for x in range(x0, x0 + 16):
            for y in range(13):
                dx, dy = (x + 0.5 - x0 - 8) / 7.6, (y + 0.5 - 5.8) / 6.0
                d = math.hypot(dx, dy)
                if d < 1:
                    blend(px, x, y, SKIN_LIGHT, 0.4 * (1 - d) * (1 - max(0, dy)))
                if 0.8 < d < 1.05 and dy > 0.1:
                    blend(px, x, y, SKIN_DARK, 0.7)
        sub = flame_mask(n, [(outer, 0, 40 if outer == 0 else 140, 9, 3.8, 1.2)], 31 + x0)
        for x in range(n):
            for y in range(n):
                if not (x0 <= x < x0 + 16 and y < 13):
                    sub[x][y] = False
        ink_flames(px, n, sub, rnd)
    for x in range(n):
        for y in range(13, n):
            if abs(x + 0.5 - n / 2) < 0.8 or (y - 13) % 6 == 5 and 5 < x < n - 5:
                blend(px, x, y, SKIN_DARK, 0.5)


def paint_belly(tile, rnd):
    n = tile.size[0]
    paint_skin(blot=0.05)(tile, rnd)
    px = tile.load()
    for x in range(n):
        for y in range(n):
            if abs(x + 0.5 - n / 2) < 0.8 and y < 20 or (y in (6, 13) and 6 < x < n - 6):
                blend(px, x, y, SKIN_DARK, 0.5)
            if (x + 0.5 - n / 2) ** 2 / 2.2 + (y - 22.5) ** 2 < 2.0:
                blend(px, x, y, SKIN_DARK, 0.75)


def rim(px, n, rnd, sides=("n", "s", "e", "w")):
    for x in range(n):
        for y in range(n):
            d = min([v for k, v in (("w", x), ("n", y), ("e", n - 1 - x), ("s", n - 1 - y)) if k in sides] or [99])
            if d == 0:
                put(px, x, y, jitter(RIM_DARK + (255,), rnd, 0.04))
            elif d == 1:
                put(px, x, y, jitter(RIM + (255,), rnd, 0.05))
            elif d == 2:
                blend(px, x, y, RIM_DARK, 0.45)


def paint_hakiblock(seed, tongues, sides=("n", "s", "e", "w")):
    def p(tile, rnd):
        n = tile.size[0]
        px = tile.load()
        noise_fill(tile, rnd, HAKI, 0.1)
        for _ in range(3):
            y0, amp, ph = rnd.uniform(4, n - 4), rnd.uniform(0.6, 1.8), rnd.uniform(0, 6.3)
            for x in range(n):
                y = int(round(y0 + math.sin(x * 0.3 + ph) * amp)) % n
                blend(px, x, y, HAKI_SHINE, 0.45)
        ink_flames(px, n, flame_mask(n, tongues, seed), rnd, fill=False, glow=False)
        rim(px, n, rnd, sides)
    return p


def paint_knuckles(tile, rnd):
    n = tile.size[0]
    px = tile.load()
    noise_fill(tile, rnd, HAKI, 0.08)
    for k in range(4):
        cx = 4.6 + k * 7.6
        for x in range(n):
            for y in range(n):
                d = ((x + 0.5 - cx) / 3.5) ** 2 + ((y + 0.5 - 15.5) / 10.5) ** 2
                if d < 1:
                    blend(px, x, y, HAKI_SHINE, 0.5 * (1 - d))
                if 0.78 < d < 1.0:
                    put(px, x, y, jitter(RIM + (255,), rnd, 0.05))
    rim(px, n, rnd)


def paint_fingers(tile, rnd):
    n = tile.size[0]
    px = tile.load()
    noise_fill(tile, rnd, HAKI, 0.08)
    for y0 in (8, 15, 22):
        for x in range(5, n - 2):
            put(px, x, y0, jitter(RIM_DARK + (255,), rnd, 0.05))
            blend(px, x, y0 + 1, HAKI_SHINE, 0.5)
    for y in range(4, n - 3):
        put(px, 5, y, jitter(RIM + (255,), rnd, 0.05))
    rim(px, n, rnd)


def paint_card(w, h, spikes, base, light, line, seed, rise=0.0, wob=0.0):
    def p(tile, rnd):
        rr = random.Random(seed)
        px = tile.load()
        m = [[False] * h for _ in range(w)]
        cx, cy, rx, ry = w / 2, h * 0.8, 9.8, h * 0.46

        def stamp(x0, y0, r):
            for x in range(max(0, int(x0 - r - 1)), min(w, int(x0 + r + 2))):
                for y in range(max(0, int(y0 - r - 1)), min(h, int(y0 + r + 2))):
                    if (x + 0.5 - x0) ** 2 + (y + 0.5 - y0) ** 2 <= r * r:
                        m[x][y] = True
        for x in range(w):
            for y in range(h):
                if ((x + 0.5 - cx) / rx) ** 2 + ((y + 0.5 - cy) / ry) ** 2 <= 1:
                    m[x][y] = True
        paths = []
        for ang, ln, w0 in spikes:
            a0 = math.radians(ang)
            x, y = cx + math.sin(a0) * rx * 0.82, cy - math.cos(a0) * ry * 0.82
            ph = rr.uniform(0, 6.3)
            steps = max(4, int(ln * 4))
            pts = []
            for i in range(steps + 1):
                t = i / steps
                a = a0 * (1 - rise * t) + math.radians(wob) * math.sin(t * math.pi * 1.5 + ph)
                stamp(x, y, w0 * (1 - t) ** 1.15 + 0.3)
                pts.append((x, y))
                x += math.sin(a) * ln / steps
                y -= math.cos(a) * ln / steps
            paths.append(pts)
        for x in range(w):
            for y in range(h):
                if not m[x][y]:
                    continue
                edge = any(not (0 <= x + dx < w and 0 <= y + dy < h) or not m[x + dx][y + dy]
                           for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
                put(px, x, y, jitter((line if edge else base) + (255,), rnd, 0.04))
        for pts in paths:
            for x, y in pts[2:int(len(pts) * 0.72)]:
                xi, yi = int(x), int(y)
                if 0 < xi < w - 1 and 0 < yi < h - 1 and all(m[xi + dx][yi + dy] for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                    blend(px, xi, yi, light, 0.65)
    return p


CARD_WINDOWS = {"bcard0": (30, 22), "bcard1": (30, 22), "bcard2": (30, 22),
                "scard0": (32, 26), "scard1": (32, 26), "scard2": (32, 26)}
BOUND_SPIKE_SETS = [
    [(-100, 5, 3.0), (-72, 7, 3.4), (-44, 7.5, 3.6), (-16, 7, 3.8), (10, 7, 3.8), (36, 7.5, 3.6), (62, 7, 3.4), (90, 5, 3.0)],
    [(-88, 5.5, 3.2), (-58, 7.5, 3.6), (-30, 7.5, 4.0), (-3, 7, 4.2), (24, 7.5, 4.0), (50, 7.5, 3.6), (78, 6, 3.2),
     (104, 4.5, 2.6)],
    [(-110, 5, 3.0), (-80, 6.5, 3.4), (-50, 7.5, 3.6), (-21, 7, 3.6), (14, 7, 3.6), (44, 7.5, 3.4), (74, 6.5, 3.2),
     (108, 5, 2.8)]]
SUN_FLAME_SETS = [
    [(-96, 9, 3.6), (-66, 10, 3.8), (-36, 9.5, 4.0), (-8, 8, 4.2), (20, 8, 4.0), (48, 9.5, 3.8), (78, 10, 3.6),
     (104, 8, 3.0)],
    [(-84, 10, 3.8), (-52, 10, 4.0), (-22, 8.5, 4.2), (6, 8, 4.4), (34, 9, 4.0), (62, 10, 3.8), (92, 9, 3.4)],
    [(-108, 8, 3.4), (-76, 9.5, 3.6), (-44, 9.5, 3.8), (-14, 8, 4.0), (16, 8, 4.0), (46, 9.5, 3.6), (80, 9.5, 3.4),
     (110, 7, 3.0)]]


def seg_d(x, y, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    t = max(0.0, min(1.0, ((x - a[0]) * dx + (y - a[1]) * dy) / (dx * dx + dy * dy)))
    return math.hypot(x - a[0] - t * dx, y - a[1] - t * dy)


def path_d(x, y, pts):
    return min(seg_d(x, y, pts[i], pts[i + 1]) for i in range(len(pts) - 1))


def along(pts, x):
    for a, b in zip(pts, pts[1:]):
        if a[0] <= x <= b[0]:
            return a[1] + (b[1] - a[1]) * (x - a[0]) / (b[0] - a[0])
    return pts[0][1] if x < pts[0][0] else pts[-1][1]


def half(x, y):
    return (x + 0.5 if x < 16 else 31.5 - x), y + 0.5


def grid_of(test):
    return [[test(*half(x, y)) for x in range(32)] for y in range(32)]


def touches(m, x, y):
    return any(0 <= x + dx < 32 and 0 <= y + dy < 32 and m[y + dy][x + dx]
               for dx in (-1, 0, 1) for dy in (-1, 0, 1) if dx or dy)


def fringe(f, tips, edge=None, light="h"):
    for x in range(32):
        reach = 8.0 + max(0.0, max(ln * (1 - abs(x + 0.5 - xc) / w) for xc, ln, w in tips))
        for y in range(32):
            if y + 0.5 < reach:
                f[y][x] = "H"
            elif edge and y + 0.5 < reach + 1.0:
                f[y][x] = edge
    for xc, ln, w in tips:
        x = int(xc)
        if 0 <= x < 32:
            for y in range(8, int(8 + ln * 0.6)):
                f[y][x] = light


def iris(f, op, c, r, ring, glint):
    for y in range(32):
        for x in range(32):
            if not op[y][x]:
                continue
            cx = c[0] if x < 16 else 32 - c[0]
            d = math.hypot(x + 0.5 - cx, y + 0.5 - c[1])
            if d <= r:
                f[y][x] = "P" if d <= r * 0.36 else "R" if d <= ring else "r"
    for cx in (c[0], 32 - c[0]):
        gx, gy = int(cx + glint[0]), int(c[1] + glint[1])
        if op[gy][gx]:
            f[gy][gx] = "G"


def scar(f, pts, ticks):
    for x, y in pts:
        if f[y][x] == ".":
            f[y][x] = "s"
    for x, y in ticks:
        if f[y][x] == ".":
            f[y][x] = "S"


def bound_face():
    f = [["."] * 32 for _ in range(32)]
    fringe(f, BOUND_TIPS)
    lid = grid_of(lambda x, y: path_d(x, y, B_LID[1:]) <= 1.2 or path_d(x, y, B_LID[:2]) <= 0.75)
    op = grid_of(lambda x, y: ((x - 7.6) / 5.6) ** 2 + ((y - 20.6) / 3.0) ** 2 <= 1 and y - along(B_LID, x) >= 1.2)
    for y in range(14, 27):
        for x in range(32):
            if lid[y][x] or (not op[y][x] and touches(op, x, y)):
                f[y][x] = "K"
            elif op[y][x]:
                f[y][x] = "W"
    iris(f, op, B_IRIS, 1.9, 1.2, (-0.8, -0.6))
    for x in (15, 16):
        f[24][x] = "n"
    for x in range(7, 25):
        f[26][x] = "K" if 7 < x < 24 else "."
        f[27][x] = "t" if x % 3 == 0 else "T"
        f[28][x] = "M"
        f[29][x] = "t" if x % 3 == 1 else "T"
        f[30][x] = "K" if 7 < x < 24 else "."
    for x in (7, 24):
        f[27][x] = f[29][x] = "K"
        f[28][x] = "K"
    for x in (6, 25):
        f[28][x] = "K"
    scar(f, [(23, 25), (24, 25), (25, 25), (26, 25), (27, 25)], [(24, 26), (26, 26)])
    return f


def sleep_face():
    f = [["."] * 32 for _ in range(32)]
    fringe(f, SUN_TIPS, "d")
    lid = grid_of(lambda x, y: abs(math.hypot(x - 8.3, y - 16.2) - 3.6) <= 0.75 and y >= 18.2)
    for y in range(14, 24):
        for x in range(32):
            if lid[y][x]:
                f[y][x] = "K"
    for x, y in ((4, 19), (3, 19)):
        f[y][x] = f[y][31 - x] = "K"
    brow = grid_of(lambda x, y: path_d(x, y - 0.6, S_BROW) <= 0.75)
    for y in range(9, 18):
        for x in range(32):
            if brow[y][x]:
                f[y][x] = "B"
    for x in range(12, 20):
        f[26][x] = "K"
    for x in (11, 20):
        f[25][x] = "K"
    f[23][15] = f[23][16] = "n"
    scar(f, [(20, 22), (21, 22), (22, 22), (23, 22)], [])
    return f


def sun_face(laugh=False):
    f = [["."] * 32 for _ in range(32)]
    fringe(f, SUN_TIPS, "d")
    if laugh:
        arc = grid_of(lambda x, y: abs(math.hypot(x - 8.3, y - 19.6) - 3.3) <= 0.8 and y <= 19.8)
        for y in range(14, 24):
            for x in range(32):
                if arc[y][x]:
                    f[y][x] = "K"
        for x, y in ((3, 20), (2, 20), (2, 21), (1, 21)):
            f[y][x] = f[y][31 - x] = "c"
    else:
        op = grid_of(lambda x, y: ((x - 8.3) / 4.0) ** 2 + ((y - 18.1) / 3.0) ** 2 <= 1)
        lash = grid_of(lambda x, y: ((x - 8.3) / 4.4) ** 2 + ((y - 17.4) / 3.5) ** 2 <= 1 and y < 16.5)
        for y in range(12, 25):
            for x in range(32):
                if op[y][x]:
                    f[y][x] = "W"
                elif touches(op, x, y) or lash[y][x]:
                    f[y][x] = "K"
        iris(f, op, S_IRIS, 2.4, 1.6, (-0.8, -0.9))
    lift = 1.0 if laugh else 0.0
    brow = grid_of(lambda x, y: path_d(x, y + lift, S_BROW) <= 0.8)
    shade_ = grid_of(lambda x, y: path_d(x, y + lift, S_BROW) <= 1.55 and y + lift > along(S_BROW[:6], x))
    for y in range(9, 18):
        for x in range(32):
            if brow[y][x]:
                f[y][x] = "B"
            elif shade_[y][x] and f[y][x] == ".":
                f[y][x] = "b"
    top, depth, hw = (24.0, 7.0, 11.5) if laugh else (24.8, 6.0, 11.0)
    grin = [[False] * 32 for _ in range(32)]
    for y in range(32):
        for x in range(32):
            u = (x + 0.5 - 16) / hw
            if abs(u) < 1:
                yt = top - 1.6 * u * u
                grin[y][x] = yt <= y + 0.5 <= yt + depth * math.sqrt(1 - u * u)
    for y in range(20, 32):
        for x in range(32):
            u = (x + 0.5 - 16) / hw
            if grin[y][x]:
                yt = top - 1.6 * u * u
                yb = yt + depth * math.sqrt(1 - u * u)
                if y + 0.5 < yt + 2.0:
                    f[y][x] = "t" if x % 3 == 0 else "T"
                elif y + 0.5 > yb - 1.2:
                    f[y][x] = "t" if x % 3 == 1 else "T"
                elif ((x + 0.5 - 16) / (5.5 if laugh else 4.6)) ** 2 + ((y + 0.5 - yb + 1.6) / 2.0) ** 2 <= 1:
                    f[y][x] = "Q"
                else:
                    f[y][x] = "M"
            elif touches(grin, x, y):
                f[y][x] = "K"
    if f[23][15] == ".":
        f[23][15] = f[23][16] = "n"
    scar(f, [(20, 21 if laugh else 22), (21, 21 if laugh else 22), (22, 21 if laugh else 22),
             (23, 21 if laugh else 22)], [])
    return f


def paint_face(rows, pal):
    def p(tile, rnd):
        noise_fill(tile, rnd, SKIN, 0.025)
        px = tile.load()
        for y, row in enumerate(rows):
            for x, ch in enumerate(row):
                if ch in pal:
                    put(px, x, y, jitter(pal[ch] + (255,), rnd, 0.02))
    return p


def paint_side(hair, hair_dark, rows=11):
    def p(tile, rnd):
        paint_skin()(tile, rnd)
        px = tile.load()
        for x in range(19):
            top = rows + int(round(math.sin(x * 0.9) * 1.2))
            for y in range(top):
                put(px, x, y, jitter((hair if (x + y) % 5 else hair_dark) + (255,), rnd, 0.04))
        for x in range(7, 11):
            for y in range(rows, rows + 4):
                blend(px, x, y, SKIN_DARK, 0.5 if 7 < x < 10 and rows < y < rows + 3 else 0.25)
    return p


def paint_sun_chest(tile, rnd):
    paint_skin(blot=0.05)(tile, rnd)
    px = tile.load()
    for x in range(18):
        for y in range(26):
            for cx in (4.4, 13.6):
                dx, dy = (x - cx) / 4.8, (y - 5.6) / 4.0
                d = math.hypot(dx, dy)
                if 0.8 < d < 1.0 and dy > 0.2:
                    blend(px, x, y, SKIN_DARK, 0.6)
                if d < 1:
                    blend(px, x, y, SKIN_LIGHT, 0.25 * (1 - d))
            if abs(x - 9) < 0.6 and 2 < y < 22:
                blend(px, x, y, SKIN_DARK, 0.45)
            if y in (12, 16, 20) and 5 < x < 13:
                blend(px, x, y, SKIN_DARK, 0.4)
            if (x - 9) ** 2 / 1.4 + (y - 22.5) ** 2 < 1.2:
                blend(px, x, y, SKIN_DARK, 0.7)


def paint_fist_front(base, light, dark):
    def p(tile, rnd):
        n = tile.size[0]
        px = tile.load()
        noise_fill(tile, rnd, base, 0.06)
        for x in range(n):
            for y in range(n):
                k = (x % 6) / 5
                if x % 6 == 0:
                    blend(px, x, y, dark, 0.75)
                elif k > 0.6:
                    blend(px, x, y, light, 0.2)
                if y in (n // 2, n // 2 + 1):
                    blend(px, x, y, dark, 0.55)
                if y < 3:
                    blend(px, x, y, light, 0.3)
    return p


def paint_sole(tile, rnd):
    noise_fill(tile, rnd, SANDAL, 0.05)
    px = tile.load()
    for x in range(tile.size[0]):
        for y in range(tile.size[1]):
            if y % 6 == 0:
                blend(px, x, y, SANDAL_DARK, 0.5)


def paint_sandal_foot(tile, rnd):
    paint_skin()(tile, rnd)
    px = tile.load()
    n = tile.size[0]
    for x in range(n):
        for y in range(n):
            if 9 < (x + y * 0.4) % 16 < 13:
                put(px, x, y, jitter(SANDAL + (255,), rnd, 0.05))


def bound_atlas():
    a = Atlas(256, 32, 7401)
    a.swatch("skin", paint_skin())
    a.swatch("skin_l", paint_skin(SKIN_LIGHT, mix(SKIN_LIGHT, (255, 255, 255), 0.3), SKIN))
    a.swatch("skin_dk", paint_skin(SKIN_DARK, SKIN, shade(SKIN_DARK, 0.8)))
    a.swatch("tfront", paint_torso(FRONT_FLAMES, 11, abs_from=12))
    a.swatch("tback", paint_torso(BACK_FLAMES, 12, spine=True))
    a.swatch("tside", paint_torso(SIDE_FLAMES, 13))
    a.swatch("tpec", paint_pecs)
    a.swatch("tbelly", paint_belly)
    a.swatch("hakib", paint_hakiblock(21, ARM_FLAMES_A))
    a.swatch("hakib2", paint_hakiblock(22, ARM_FLAMES_B))
    a.swatch("hakileg", paint_hakiblock(23, LEG_FLAMES))
    a.swatch("hakis", paint_hakiblock(24, ARM_FLAMES_A, ("e", "w")))
    a.swatch("hakis2", paint_hakiblock(25, ARM_FLAMES_B, ("e", "w")))
    a.swatch("hakilegs", paint_hakiblock(26, LEG_FLAMES, ("e", "w")))
    a.swatch("knuck", paint_knuckles)
    a.swatch("fingers", paint_fingers)
    a.swatch("haki", paint_haki())
    a.swatch("haki_dk", paint_haki(shade(HAKI, 0.7), shade(HAKI_SHINE, 0.75), shade(HAKI_RED, 0.8), 2))
    a.swatch("shorts", paint_cloth(SHORTS, SHORTS_LIGHT, SHORTS_DARK, 5))
    a.swatch("shorts_dk", paint_cloth(SHORTS_DARK, SHORTS, shade(SHORTS_DARK, 0.75), 4))
    a.swatch("sash", paint_cloth(SASH, mix(SASH, (255, 255, 255), 0.35), SASH_DARK, 4))
    a.swatch("steam", paint_puffs(STEAM, STEAM_LIGHT, STEAM_DARK))
    a.swatch("steam_dk", paint_puffs(STEAM_DARK, STEAM, shade(STEAM_DARK, 0.8)))
    a.swatch("bhair", paint_strands(HAIR, HAIR_LIGHT, (8, 8, 12)))
    a.swatch("bhair_dk", paint_strands(shade(HAIR, 0.7), HAIR, (4, 4, 6)))
    a.swatch("bface", paint_face(bound_face(), BOUND_PAL))
    a.swatch("bside", paint_side(HAIR, HAIR_LIGHT, 10))
    for i, sp in enumerate(BOUND_SPIKE_SETS):
        a.swatch(f"bcard{i}", paint_card(30, 22, sp, HAIR, HAIR_LIGHT, (8, 8, 12), 7450 + i, rise=0.12, wob=6))
    return a


def sun_atlas():
    a = Atlas(256, 32, 7402)
    a.swatch("skin", paint_skin())
    a.swatch("skin_l", paint_skin(SKIN_LIGHT, mix(SKIN_LIGHT, (255, 255, 255), 0.3), SKIN))
    a.swatch("skin_dk", paint_skin(SKIN_DARK, SKIN, shade(SKIN_DARK, 0.8)))
    a.swatch("schest", paint_sun_chest)
    a.swatch("white", paint_cloth(WHITE, (255, 255, 255), WHITE_SHADE, 5))
    a.swatch("white_dk", paint_cloth(WHITE_SHADE, WHITE, WHITE_DEEP, 4))
    a.swatch("shair", paint_strands(WHITE, (255, 255, 255), WHITE_SHADE, 1.8))
    a.swatch("shair_dk", paint_strands(WHITE_SHADE, WHITE, WHITE_DEEP, 1.6))
    a.swatch("cloud", paint_puffs(WHITE, (255, 255, 255), WHITE_SHADE))
    a.swatch("cloud_dk", paint_puffs(WHITE_SHADE, WHITE, WHITE_DEEP))
    a.swatch("sash", paint_cloth(SASH5, SASH5_LIGHT, SASH5_DARK, 4))
    a.swatch("sash_dk", paint_cloth(SASH5_DARK, SASH5, shade(SASH5_DARK, 0.8), 3))
    a.swatch("sole", paint_sole)
    a.swatch("sfoot", paint_sandal_foot)
    a.swatch("sface", paint_face(sun_face(), SUN_PAL))
    a.swatch("slaugh", paint_face(sun_face(True), SUN_PAL))
    a.swatch("sside", paint_side(WHITE, WHITE_SHADE, 12))
    for i, sp in enumerate(SUN_FLAME_SETS):
        a.swatch(f"scard{i}", paint_card(32, 26, sp, WHITE, (255, 255, 255), WHITE_DEEP, 7460 + i, rise=0.62, wob=14))
    a.swatch("ssleep", paint_face(sleep_face(), SUN_PAL))
    return a


def F(side, top=None, bottom=None, north=None, south=None, skip=()):
    d = {"east": side, "west": side, "north": north or side, "south": south or side, "up": top or side,
         "down": bottom or side}
    for f in skip:
        d[f] = None
    return d


def limb_pair(g, a, bone, sx, parts, inset=0.0):
    for o, s, faces in parts:
        o2 = o if sx < 0 else mirror(o, s)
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
        bx(g, bone, (o2[0], o2[1] + inset, o2[2] + inset), (s[0], s[1] - 2 * inset, s[2] - 2 * inset), f)


def hair_cards(g, a, h, cards):
    for i, (tile, (x, y, z), (w, hh)) in enumerate(cards):
        name = f"hc{i}"
        g.bone(name, h, (x + w / 2, y, z + 0.05))
        tw, th = CARD_WINDOWS[tile]
        bx(g, name, (x, y, z), (w, hh, 0.1), {"north": a.fixed(tile, 0, 0, tw, th), "south": fixed_flip(a, tile, 0, 0, tw, th)},
           only=("north", "south"))


def skull(g, a, h, face, side, hair):
    bx(g, h, SKULL[0], SKULL[1], {"north": a.fixed(face, 0, 0, 32, 32), "east": fixed_flip(a, side, 0, 0, 19, 19),
                                  "west": a.fixed(side, 0, 0, 19, 19), "south": hair, "up": hair, "down": "skin_dk"})


def humanoid_bones(g):
    b = g.bone("body", None, (0, 24, 0))
    for name, piv in (("rightArm", (-5, 22, 0)), ("leftArm", (5, 22, 0)), ("rightLeg", (-1.9, 12, 0)),
                      ("leftLeg", (1.9, 12, 0))):
        g.bone(name, None, piv)
    return b


def bound_head(a):
    g = Geo("geometry.truepiece.bound_head", a, bounds=(4, 4.5), offset=(0, 2.0, 0))
    h = g.bone("head", None, (0, 24, 0))
    skull(g, a, h, "bface", "bside", "bhair")
    bx(g, h, (-5.05, 30.6, -5.0), (10.1, 2.95, 10.0), F("bhair", "bhair", "bhair_dk"))
    bx(g, h, (-4.95, 24.8, 4.3), (9.9, 6.1, 0.95), F("bhair", "bhair", "bhair_dk", skip=("north",)))
    for sx in (-1, 1):
        o, s = (4.85, 28.2, -2.4), (0.55, 2.8, 6.9)
        bx(g, h, o if sx > 0 else mirror(o, s), s, F("bhair", "bhair", "bhair_dk"))
    hair_cards(g, a, h, BOUND_CARDS)
    return g


BOUND_CARDS = [("bcard0", (-7.5, 26.5, -1.8), (15.0, 11.0)), ("bcard1", (-7.8, 26.1, 1.2), (15.6, 11.6)),
               ("bcard2", (-7.4, 25.4, 4.0), (14.8, 11.0))]
FULL = (0, 0, 32, 32)


def block(name, cap=None, **over):
    d = {f: (name,) + FULL for f in ("north", "south", "east", "west")}
    d.update({f: ((cap or name),) + FULL for f in ("up", "down")})
    d.update(over)
    return d


BOUND_ARM = [((-13.6, 17.6, -5.1), (8.2, 7.8, 10.3), block("hakis", "hakib")),
             ((-14.2, 12.2, -4.6), (8.6, 6.2, 9.2), block("hakis2", "hakib")),
             ((-15.0, 6.8, -5.8), (10.0, 6.2, 11.2), block("hakis", "hakib")),
             ((-15.6, 1.6, -6.4), (11.2, 5.8, 12.2), block("hakib2", north=("fingers",) + FULL, down=("knuck",) + FULL))]
BOUND_ARM_CORE = [((-8.45, 11.55, -2.45), (4.9, 12.95, 4.9), F("haki", "haki", "haki_dk"))]
BOUND_LEG = [((-4.6, 6.4, -2.8), (5.4, 6.2, 5.6), F("shorts", "shorts_dk", "shorts_dk")),
             ((-4.8, 6.0, -3.05), (5.8, 1.1, 6.1), F("shorts_dk", "shorts_dk", "shorts_dk")),
             ((-4.45, 0.6, -2.6), (5.0, 6.2, 5.2), block("hakilegs", "hakileg")),
             ((-4.75, -0.45, -3.9), (5.6, 1.7, 6.7), block("hakileg"))]
BOUND_CAP = [((-10.2, 20.5, -4.9), (4.6, 5.2, 9.6), block("hakib"))]
STEAM_AT = [(-9.4, 25.6, 0.8), (9.4, 25.6, 1.0), (-6.4, 26.0, 4.2), (6.4, 26.1, 4.4), (-2.6, 25.8, 6.2), (2.8, 25.9, 6.0)]


def bound_body(a):
    g = Geo("geometry.truepiece.bound_body", a, bounds=(5, 4.5), offset=(0, 1.4, 0))
    b = humanoid_bones(g)
    bx(g, b, (-8.0, 10.6, -5.6), (16.0, 12.6, 11.2), {"north": a.fixed("tbelly", 0, 0, 32, 25), "south": "skin",
                                                     "east": "skin", "west": "skin", "up": "skin", "down": "skin_dk"})
    bx(g, b, (-9.4, 13.6, -6.9), (18.8, 9.9, 13.0), {"north": a.fixed("tfront", 0, 0, 32, 17),
                                                    "south": a.fixed("tback", 0, 0, 32, 17),
                                                    "west": a.fixed("tside", 0, 0, 26, 20),
                                                    "east": fixed_flip(a, "tside", 0, 0, 26, 20), "up": "skin",
                                                    "down": "skin_dk"})
    bx(g, b, (-8.6, 23.3, -3.6), (17.2, 1.7, 8.6), F("skin", "skin_l", "skin_dk"))
    bx(g, b, (-7.2, 22.4, 3.8), (14.4, 3.2, 2.9), F("skin", "skin_l", "skin_dk", south=a.fixed("tback", 0, 0, 32, 7)))
    for x0, win in ((-8.4, (0, 0, 16, 13)), (0.5, (16, 0, 16, 13))):
        bx(g, b, (x0, 16.8, -7.6), (7.9, 6.4, 0.8), {"north": a.fixed("tpec", *win), "east": "skin", "west": "skin",
                                                    "up": "skin", "down": "skin_dk"})
    bx(g, b, (-7.9, 8.9, -5.5), (15.8, 1.9, 10.6), F("sash", "sash", "sash"))
    bx(g, b, (2.2, 7.9, -6.1), (2.3, 2.6, 0.7), F("sash", "sash", "sash", skip=("south",)))
    bx(g, b, (-6.0, 7.4, -4.0), (12.0, 1.7, 8.0), F("shorts", "shorts", "shorts_dk"))
    limb_pair(g, a, b, -1, BOUND_CAP)
    limb_pair(g, a, b, 1, BOUND_CAP)
    for sx, bone, big in ((-1, "rightArm", "rArmBig"), (1, "leftArm", "lArmBig")):
        limb_pair(g, a, bone, sx, BOUND_ARM_CORE)
        g.bone(big, bone, (5 * sx, 22, 0))
        limb_pair(g, a, big, sx, BOUND_ARM)
    for sx, bone in ((-1, "rightLeg"), (1, "leftLeg")):
        limb_pair(g, a, bone, sx, BOUND_LEG, LEFT_INSET if sx > 0 else 0.0)
    g.bone("steam", b, (0, 25.6, 2.0))
    for i, (x, y, z) in enumerate(STEAM_AT):
        name = f"st{i}"
        g.bone(name, "steam", (x, y, z), (round(6 * math.sin(i * 1.3 + 0.4), 2), round(25 * math.sin(i * 2.1), 2),
                                          round(6 * math.cos(i * 1.9 + 0.2), 2)))
        w, hh, d = 3.4 + 0.5 * math.sin(i * 1.7), 2.2 + 0.4 * math.cos(i * 2.3), 3.0
        bx(g, name, (x - w / 2, y, z - d / 2), (w, hh, d), F("steam", "steam", "steam_dk"), dens=1)
        bx(g, name, (x - w * 0.72, y + 0.35, z - d * 0.36), (w * 1.44, hh * 0.62, d * 0.72), F("steam", "steam", "steam_dk"),
           dens=1)
        bx(g, name, (x - w * 0.34, y + hh - 0.25, z - d * 0.34), (w * 0.68, 1.3, d * 0.68), F("steam", "steam", "steam_dk"),
           dens=1)
    return g


STEAM_PUFFS = len(STEAM_AT)


def sun_head(a):
    g = Geo("geometry.truepiece.sun_head", a, bounds=(5, 5.5), offset=(0, 2.3, 0))
    h = g.bone("head", None, (0, 24, 0))
    skull(g, a, h, "sface", "sside", "shair")
    g.bone("laugh", h, (0, 27.0, -4.82))
    bx(g, "laugh", (-4.75, 23.4, -4.87), (9.5, 7.125, 0.1), {"north": a.fixed("slaugh", 0, 8, 32, 24)}, only=("north",))
    g.bone("sleep", h, (0, 27.0, -4.86))
    bx(g, "sleep", (-4.75, 23.4, -4.93), (9.5, 7.125, 0.1), {"north": a.fixed("ssleep", 0, 8, 32, 24)}, only=("north",))
    bx(g, h, (-5.1, 30.6, -5.05), (10.2, 2.95, 10.25), F("shair", "shair", "shair_dk"))
    bx(g, h, (-5.0, 24.5, 3.7), (10.0, 6.4, 1.9), F("shair", "shair", "shair_dk", skip=("north",)))
    for sx in (-1, 1):
        o, s = (4.8, 25.8, -3.5), (0.95, 5.2, 6.4)
        bx(g, h, o if sx > 0 else mirror(o, s), s, F("shair", "shair", "shair_dk"))
        o, s = (5.0, 24.6, -2.6), (0.8, 1.5, 3.4)
        bx(g, h, o if sx > 0 else mirror(o, s), s, F("shair", "shair", "shair_dk"))
    hair_cards(g, a, h, SUN_CARDS)
    return g


SUN_CARDS = [("scard0", (-8.0, 24.95, -1.8), (16.0, 13.0)), ("scard1", (-8.3, 24.6, 1.2), (16.6, 13.4)),
             ("scard2", (-7.9, 24.2, 4.0), (15.8, 12.8))]


SUN_ARM = [((-8.45, 15.0, -2.45), (4.9, 9.45, 4.9), F("white", "white", "white_dk")),
           ((-8.6, 21.2, -2.65), (5.2, 3.5, 5.3), F("white", "white", "white_dk", skip=("down",))),
           ((-8.75, 14.2, -2.8), (5.5, 1.7, 5.6), F("white_dk", "white", "white_dk")),
           ((-8.35, 11.55, -2.35), (4.7, 3.2, 4.7), F("skin", "skin_l", "skin_dk"))]
SUN_LEG = [((-4.75, 4.9, -2.85), (5.5, 7.6, 5.7), F("white", "white", "white_dk")),
           ((-4.9, 4.3, -3.0), (5.8, 1.3, 6.0), F("white_dk", "white_dk", "white_dk")),
           ((-4.35, 0.6, -2.4), (4.75, 4.0, 4.8), F("skin", "skin", "skin_dk")),
           ((-4.45, 0.05, -3.1), (4.9, 1.25, 5.75), F("sfoot", "sfoot", "sole")),
           ((-4.5, -0.45, -3.4), (5.0, 0.8, 6.1), F("sole", "sole", "sole")),
           ((-5.4, 6.0, -3.3), (0.55, 6.8, 6.6), F("white", "white", "white_dk")),
           ((-5.45, 6.2, -3.5), (3.35, 6.5, 0.55), F("white", "white", "white_dk"))]
SUN_LAPELS = [((-4.9, 20.6, -2.8), (1.9, 4.0, 1.8)), ((-4.95, 16.6, -2.85), (2.45, 4.25, 1.85)),
              ((-5.0, 12.8, -2.9), (3.1, 4.05, 1.9))]
HALO_C = (0.0, 29.2, 7.6)
HALO_R = 10.0
HALO_PUFFS = 15


def halo(g, b):
    g.bone("halo", b, HALO_C)
    cloud = F("cloud", "cloud", "cloud_dk")
    for i in range(HALO_PUFFS):
        th = -126 + 252 * i / (HALO_PUFFS - 1)
        t = math.radians(th)
        x, y = HALO_C[0] + HALO_R * math.sin(t), HALO_C[1] + HALO_R * math.cos(t)
        z = HALO_C[2] + (0.3 if i % 2 else -0.3)
        name = f"hl{i}"
        g.bone(name, "halo", (x, y, z), (0, 0, round(th, 2)))
        w, hh, d = 3.8 + 0.5 * math.sin(i * 1.9), 3.2 + 0.4 * math.cos(i * 2.7), 2.8
        bx(g, name, (x - w / 2, y - hh / 2, z - d / 2), (w, hh, d), cloud, dens=1)
        bx(g, name, (x - w * 0.3, y + hh / 2 - 0.5, z - d * 0.38), (w * 0.6, 1.7, d * 0.76), cloud, dens=1)
        bx(g, name, (x - w * 0.62, y - hh * 0.2, z - d * 0.36), (w * 1.24, hh * 0.5, d * 0.72), cloud, dens=1)


def sun_body(a):
    g = Geo("geometry.truepiece.sun_body", a, bounds=(5, 4), offset=(0, 1.5, 0))
    b = humanoid_bones(g)
    bx(g, b, (-4.5, 11.6, -2.5), (9.0, 12.85, 5.0), {"north": a.fixed("schest", 0, 0, 18, 25.7), "south": "skin",
                                                    "east": "skin", "west": "skin", "up": "skin_l", "down": "skin_dk"})
    bx(g, b, (-4.8, 13.0, -1.2), (9.6, 11.6, 3.95), F("white", "white", "white_dk", skip=("north",)))
    for o, s in SUN_LAPELS:
        for sx in (-1, 1):
            bx(g, b, o if sx < 0 else mirror(o, s), s, F("white", "white", "white_dk"))
    bx(g, b, (-5.5, 11.0, -3.6), (11.0, 2.4, 7.2), F("sash", "sash", "sash_dk"))
    bx(g, b, (1.7, 10.3, -4.15), (2.6, 3.2, 0.7), F("sash_dk", "sash", "sash_dk", skip=("south",)))
    for i, (piv, rot, o, s) in enumerate((((3.6, 10.6, -3.9), (-3, 0, -4), (2.95, 4.4, -4.15), (1.3, 6.4, 0.5)),
                                          ((2.5, 10.6, -3.8), (-2, 0, 3), (1.9, 5.6, -4.0), (1.2, 5.2, 0.45)))):
        g.bone(f"sash{i}", b, piv, rot)
        bx(g, f"sash{i}", o, s, F("sash", "sash", "sash_dk"))
    for sx, bone in ((-1, "rightArm"), (1, "leftArm")):
        limb_pair(g, a, bone, sx, SUN_ARM)
    for sx, bone, tag in ((-1, "rightLeg", "r"), (1, "leftLeg", "l")):
        inset = LEFT_INSET if sx > 0 else 0.0
        limb_pair(g, a, bone, sx, SUN_LEG, inset)
        g.bone(f"skirt_{tag}", bone, (1.9 * sx, 12.6 + inset, 3.2))
        o, s = (-5.45, 6.4, 2.95), (5.85, 6.25, 0.55)
        o = o if sx < 0 else mirror(o, s)
        bx(g, f"skirt_{tag}", (o[0], o[1] + inset, o[2] + inset), (s[0], s[1] - 2 * inset, s[2] - 2 * inset),
           F("white", "white", "white_dk"))
    halo(g, b)
    return g


FACES = ("sleep", "grin", "laugh")


def gear_animations():
    bound = {}
    for i in range(STEAM_PUFFS):
        u = f"math.mod(q.life_time * {0.7 + 0.13 * i:.2f} + {i * 0.37:.2f}, 1)"
        bound[f"st{i}"] = {"position": [f"math.sin({u} * 180 + {i * 50}) * 0.7", f"{u} * 3.4", "0"],
                           "scale": f"0.35 + math.sin({u} * 180) * 0.85"}
    bound_h = {}
    for i in range(len(BOUND_CARDS)):
        bound_h[f"hc{i}"] = {"rotation": [f"math.sin(q.life_time * {120 + 17 * i} + {i * 50}) * 1.6", "0",
                                          f"math.cos(q.life_time * {150 + 13 * i} + {i * 70}) * 1.4"]}
    hidden = {b: {"scale": 0} for b in ("body", "rightLeg", "leftLeg")}
    fp = {"rArmBig": {"scale": 0.55}, "lArmBig": {"scale": 0.55}, **hidden}
    bound_hfp = {f"hc{i}": {"scale": 0} for i in range(len(BOUND_CARDS))}
    sun_hfp = {f"hc{i}": {"scale": 0} for i in range(len(SUN_CARDS))}
    sun_h = {}
    for i in range(len(SUN_CARDS)):
        sun_h[f"hc{i}"] = {"rotation": [f"math.sin(q.life_time * {130 + 21 * i} + {i * 40}) * 2", "0",
                                        f"math.sin(q.life_time * {190 + 23 * i} + {i * 70}) * 3"],
                           "scale": ["1", f"1 + math.sin(q.life_time * {310 + 37 * i} + {i * 90}) * 0.07", "1"]}
    sun_b = {"halo": {"rotation": ["0", "0", "math.sin(q.life_time * 35) * 4"],
                      "position": ["0", "math.sin(q.life_time * 70) * 0.35", "0"]}}
    for i in range(HALO_PUFFS):
        sun_b[f"hl{i}"] = {"position": ["0", f"math.sin(q.life_time * 140 + {i * 67}) * 0.35", "0"],
                           "scale": f"1 + math.sin(q.life_time * 110 + {i * 41}) * 0.08"}
    for i in range(2):
        sun_b[f"sash{i}"] = {"rotation": [f"q.modified_move_speed * {20 + 6 * i} + math.sin(q.life_time * {150 + 40 * i}) * 4",
                                          "0", f"-q.modified_move_speed * {26 - 8 * i} - math.sin(q.life_time * {120 + 30 * i}) * 3"]}
    for tag in ("r", "l"):
        sun_b[f"skirt_{tag}"] = {"rotation": [f"q.modified_move_speed * 18 + math.sin(q.life_time * {160 if tag == 'r' else 175}) * 2",
                                              "0", "0"]}
    sun_h["laugh"] = {"scale": ["math.mod(q.life_time + 2.0, 6.0) < 1.4 ? 1.0 : 0.0"] * 3}
    sun_h["sleep"] = {"scale": 0}
    faces = {mood: dict(sun_h, laugh={"scale": 1 if mood == "laugh" else 0}, sleep={"scale": 1 if mood == "sleep" else 0})
             for mood in FACES}
    return {"animation.truepiece.bound.body": {"loop": True, "bones": bound},
            "animation.truepiece.bound.head": {"loop": True, "bones": bound_h},
            "animation.truepiece.bound.first_person": {"loop": True, "bones": fp},
            "animation.truepiece.bound.head_fp": {"loop": True, "bones": bound_hfp},
            "animation.truepiece.sun.head_fp": {"loop": True, "bones": sun_hfp},
            "animation.truepiece.sun.body_fp": {"loop": True, "bones": hidden},
            "animation.truepiece.sun.head": {"loop": True, "bones": sun_h},
            **{f"animation.truepiece.sun.{mood}": {"loop": True, "bones": b} for mood, b in faces.items()},
            "animation.truepiece.sun.body": {"loop": True, "bones": sun_b}}


def gear_files():
    out = {}
    for tex, atlas, head, body, items in (
            ("nika_bound", bound_atlas, bound_head, bound_body,
             (("nika_bound_head", "geometry.truepiece.bound_head", "animation.truepiece.bound.head",
               "animation.truepiece.bound.head_fp"),
              ("nika_bound_body", "geometry.truepiece.bound_body", "animation.truepiece.bound.body",
               "animation.truepiece.bound.first_person"))),
            ("nika_sun", sun_atlas, sun_head, sun_body,
             (("nika_sun_head", "geometry.truepiece.sun_head", "animation.truepiece.sun.head",
               "animation.truepiece.sun.head_fp"),
              ("nika_sun_body", "geometry.truepiece.sun_body", "animation.truepiece.sun.body",
               "animation.truepiece.sun.body_fp"),
              *((f"nika_sun_{mood}", "geometry.truepiece.sun_head", f"animation.truepiece.sun.{mood}",
                 "animation.truepiece.sun.head_fp") for mood in FACES)))):
        a = atlas()
        for g in (head(a), body(a)):
            wjson(RP / "models" / "entity" / f"{g.ident.split('.')[-1]}.geo.json", g.json(), compact=True)
        save(a.img, RP / "textures" / "models" / "armor" / "truepiece" / f"{tex}.png")
        for item, geo, anim, fp in items:
            desc = {"identifier": f"truepiece:{item}",
                    "materials": {"default": "armor", "enchanted": "armor_enchanted"},
                    "textures": {"default": f"textures/models/armor/truepiece/{tex}",
                                 "enchanted": "textures/misc/enchanted_item_glint"},
                    "geometry": {"default": geo},
                    "render_controllers": ["controller.render.armor"]}
            if anim:
                desc["animations"] = {"sway": anim}
                desc["scripts"] = {"animate": ["sway"]}
            if fp:
                desc["animations"]["fp"] = fp
                desc["scripts"]["animate"].append({"fp": "c.is_first_person"})
            wjson(RP / "attachables" / f"{item}.json", {"format_version": "1.10.0", "minecraft:attachable": {"description": desc}})
    out.update(gear_animations())
    return out


PALS = {
    "rubber": {"base": SKIN, "light": SKIN_LIGHT, "dark": SKIN_DARK, "line": shade(SKIN_DARK, 0.85), "cuff": SKIN_DARK},
    "haki": {"base": HAKI, "light": HAKI_SHINE, "dark": (6, 4, 8), "line": HAKI_RED, "cuff": HAKI_RED},
    "nika": {"base": mix(SKIN, (255, 236, 214), 0.3), "light": (255, 240, 222), "dark": SKIN, "line": (255, 214, 120),
             "cuff": WHITE},
}
SKINS = list(PALS)


def paint_arm(pal):
    def p(tile, rnd):
        if pal is PALS["haki"]:
            paint_haki(pal["base"], pal["light"], pal["line"], 4)(tile, rnd)
            return
        n = tile.size[0]
        px = tile.load()
        for x in range(n):
            for y in range(n):
                put(px, x, y, jitter(mix(pal["light"], pal["base"], 0.55) + (255,), rnd, 0.012))
    return p


def paint_cuff(pal):
    def p(tile, rnd):
        noise_fill(tile, rnd, pal["cuff"], 0.05)
    return p


def gomu_atlas(pal, seed=7410):
    a = Atlas(128, 32, seed)
    a.swatch("arm", paint_arm(pal))
    a.swatch("arm_dk", paint_arm({**pal, "light": pal["base"], "base": pal["dark"]}))
    a.swatch("fist", paint_skin(pal["base"], pal["light"], pal["dark"], 0.14) if pal is not PALS["haki"]
             else paint_haki(pal["base"], pal["light"], pal["line"], 3))
    a.swatch("fist_f", paint_fist_front(pal["base"], pal["light"], pal["dark"]))
    a.swatch("palm_f", paint_palm(pal))
    a.swatch("cuff", paint_cuff(pal))
    return a


def paint_palm(pal):
    def p(tile, rnd):
        n = tile.size[0]
        paint_skin(pal["base"], pal["light"], pal["dark"], 0.1)(tile, rnd)
        px = tile.load()
        for x in range(n):
            for y in range(n):
                for cy, k in ((n * 0.38, 0.12), (n * 0.55, -0.1), (n * 0.7, 0.05)):
                    if abs(y - cy - (x - n / 2) * k) < 0.7:
                        blend(px, x, y, pal["dark"], 0.6)
    return p


def fist_parts(g, a, bone):
    bx(g, bone, (-3.2, -3.0, -5.6), (6.4, 6.0, 4.8), {"north": a.fixed("fist_f", 0, 0, 25.6, 24), "south": "fist",
                                                     "east": "fist", "west": "fist", "up": "fist", "down": "fist"}, dens=4)
    for i in range(4):
        bx(g, bone, (-3.05 + i * 1.6, 0.4, -6.05), (1.3, 2.2, 0.6), {"north": "fist", "east": "fist", "west": "fist",
                                                                   "up": "fist", "down": "fist"}, dens=4)
    bx(g, bone, (-1.5, -3.5, -5.95), (3.4, 1.5, 2.2), {"north": "fist", "east": "fist", "west": "fist", "down": "fist",
                                                     "up": "fist"}, dens=4)
    bx(g, bone, (-2.45, -2.45, -1.2), (4.9, 4.9, 1.45), {"south": "cuff", "east": "cuff", "west": "cuff", "up": "cuff",
                                                       "down": "cuff"}, dens=4)


def palm_parts(g, a, bone):
    bx(g, bone, (-3.0, -3.2, -3.4), (6.0, 5.6, 1.9), {"north": a.fixed("palm_f", 0, 0, 24, 22.4), "south": "fist",
                                                     "east": "fist", "west": "fist", "up": "fist", "down": "fist"}, dens=4)
    for i, ln in enumerate((3.0, 3.7, 3.5, 2.8)):
        bx(g, bone, (-2.95 + i * 1.55, 2.3, -3.25), (1.3, ln, 1.55), {"north": "fist", "south": "fist", "east": "fist",
                                                                    "west": "fist", "up": "fist"}, dens=4)
    bx(g, bone, (2.9, -1.9, -3.3), (2.4, 1.5, 1.5), {"north": "fist", "south": "fist", "east": "fist", "up": "fist",
                                                   "down": "fist"}, rotation=(0, 0, 32), pivot=(2.9, -1.2, -2.5), dens=4)
    bx(g, bone, (-2.45, -2.45, -1.6), (4.9, 4.9, 1.6), {"south": "cuff", "east": "cuff", "west": "cuff", "up": "cuff",
                                                      "down": "cuff"}, dens=4)


TOON_RINGS = 7


def paint_crest(tile, rnd):
    n = tile.size[0]
    px = tile.load()
    for x in range(n):
        for y in range(n):
            c = mix((255, 255, 255), (206, 212, 232), smooth(y / (n - 1)))
            if y < 4:
                c = INK
            put(px, x, y, jitter(c + (255,), rnd, 0.01))


def toon_geo(a):
    g = Geo("geometry.truepiece.toon", a, bounds=(26, 8), offset=(0, 0.5, 0))
    g.bone("root", None, (0, 0, 0))
    for k in range(TOON_RINGS):
        r = 20 + k * 24
        name = f"w{k}"
        g.bone(name, "root", (0, 0, 0))
        n = max(10, int(2 * math.pi * r / 9))
        wd = 2 * math.pi * r / n * 1.06
        side = a.fixed("crest", 0, 0, 32, 32)
        top = a.fixed("crest", 8, 10, 16, 10)
        for j in range(n):
            g.box(name, (-wd / 2, 0, -r - 1.5), (wd, 2.2, 3.0), "crest", rotation=(0, j * 360 / n, 0), pivot=(0, 0, 0),
                  faces={"north": side, "south": side, "up": top}, only=("north", "south", "up"))
    return g


def paint_bolt(tile, rnd):
    n = tile.size[0]
    px = tile.load()
    for x in range(n):
        for y in range(n):
            d = max(abs(x + 0.5 - n / 2), abs(y + 0.5 - n / 2)) / (n / 2)
            put(px, x, y, mix((255, 255, 240), (96, 176, 255), smooth(min(1, d * 1.25))) + (255,))


def thunder_geo(a):
    g = Geo("geometry.truepiece.thunder", a, bounds=(5, 5), offset=(0, 0, 0))
    g.bone("root", None, (0, 0, 0))
    g.bone("bolt", "root", (0, 0, 0))
    pts = [(0, 0, 10), (2.6, 1.2, 4), (-2.2, -0.8, -2), (2.4, 0.8, -8), (-1.8, -1.0, -14), (1.0, 0.4, -20)]
    for (x0, y0, z0), (x1, y1, z1) in zip(pts, pts[1:]):
        dx, dy, dz = x1 - x0, y1 - y0, z1 - z0
        ln = math.sqrt(dx * dx + dy * dy + dz * dz)
        yaw = math.degrees(math.atan2(-dx, -dz))
        pitch = math.degrees(math.asin(dy / ln))
        cx, cy, cz = (x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2
        w = 2.4
        along = a.fixed("core", 15, 0, 2, 32)
        across = a.fixed("core", 0, 15, 32, 2)
        g.box("bolt", (cx - w / 2, cy - w / 2, cz - ln / 2 - 0.4), (w, w, ln + 0.8), "core", rotation=(pitch, yaw, 0),
              pivot=(cx, cy, cz), faces={"east": along, "west": along, "up": across, "down": across,
                                         "north": a.fixed("core", 8, 8, 16, 16), "south": a.fixed("core", 8, 8, 16, 16)})
    return g


def fx_atlases():
    out = {}
    for k in SKINS:
        out[k] = gomu_atlas(PALS[k])
    ta = Atlas(32, 32, 7430)
    ta.swatch("crest", paint_crest)
    ba = Atlas(32, 32, 7431)
    ba.swatch("core", paint_bolt)
    return out, ta, ba


def toon_bones():
    bones = {}
    for k in range(TOON_RINGS):
        wave = f"(q.life_time * 400 - {k * 46})"
        rise = f"math.max(0, math.sin({wave})) * math.max(0, 1 - q.life_time / 2.6)"
        bones[f"w{k}"] = {"position": ["0", f"{rise} * 3", "0"],
                          "scale": [f"math.clamp({wave} / 40, 0, 1)", f"1 + {rise} * 7", f"math.clamp({wave} / 40, 0, 1)"]}
    return bones


def fx_entity(ident, props, groups=None, events=None):
    comps = {
        "minecraft:type_family": {"family": ["truepiece_fx", "inanimate"]},
        "minecraft:collision_box": {"width": 0.25, "height": 0.25},
        "minecraft:physics": {"has_gravity": False, "has_collision": False},
        "minecraft:damage_sensor": {"triggers": [{"deals_damage": "no"}]},
        "minecraft:health": {"value": 1, "max": 1},
        "minecraft:fire_immune": {},
        "minecraft:knockback_resistance": {"value": 1.0},
        "minecraft:breathable": {"breathes_air": True, "breathes_water": True, "suffocate_time": 0},
    }
    wjson(BP / "entities" / f"{ident}.json", {"format_version": ENTITY_FORMAT, "minecraft:entity": {
        "description": {"identifier": f"truepiece:{ident}", "is_spawnable": False, "is_summonable": True,
                        "properties": {"truepiece:size": {"type": "float", "range": [0.25, 8.0], "default": 1.0,
                                                          "client_sync": True}, **props}},
        "components": comps}})


def client(ident, tex, geo, anims, scripts, rc="controller.render.truepiece.default", material="entity_alphatest"):
    wjson(RP / "entity" / f"{ident}.entity.json", {"format_version": "1.10.0", "minecraft:client_entity": {"description": {
        "identifier": f"truepiece:{ident}",
        "materials": {"default": material},
        "textures": tex,
        "geometry": {"default": geo},
        "animations": anims,
        "scripts": scripts,
        "render_controllers": [rc]}}})


def fx_files():
    _, ta, ba = fx_atlases()
    wjson(RP / "models" / "entity" / "toon.geo.json", toon_geo(ta).json(), compact=True)
    wjson(RP / "models" / "entity" / "thunder.geo.json", thunder_geo(ba).json(), compact=True)
    save(ta.img, RP / "textures" / "entity" / "truepiece" / "toon.png")
    save(ba.img, RP / "textures" / "entity" / "truepiece" / "thunder.png")
    fx_entity("toon", {})
    fx_entity("thunder", {"truepiece:pitch": {"type": "float", "range": [-90.0, 90.0], "default": 0.0, "client_sync": True}})
    client("toon", {"default": "textures/entity/truepiece/toon"}, "geometry.truepiece.toon",
           {"ripple": "animation.truepiece.toon.ripple"}, {"scale": "q.property('truepiece:size')", "animate": ["ripple"]})
    client("thunder", {"default": "textures/entity/truepiece/thunder"}, "geometry.truepiece.thunder",
           {"crackle": "animation.truepiece.thunder.crackle"},
           {"scale": "q.property('truepiece:size')", "animate": ["crackle"]})
    return {
        "animation.truepiece.toon.ripple": {"loop": True, "bones": toon_bones()},
        "animation.truepiece.thunder.crackle": {"loop": True, "bones": {
            "root": {"rotation": ["q.property('truepiece:pitch')", "0", "0"]},
            "bolt": {"rotation": ["0", "0", "q.life_time * 720"],
                     "scale": ["1 + math.sin(q.life_time * 2400) * 0.18", "1 + math.cos(q.life_time * 2100) * 0.18",
                               "1 + math.sin(q.life_time * 1700) * 0.08"]}}},
    }


def main():
    anims = {}
    anims.update(gear_files())
    anims.update(fx_files())
    wjson(RP / "animations" / "nika.animation.json", {"format_version": "1.10.0", "animations": anims})
    print("nika models written")


if __name__ == "__main__":
    main()
