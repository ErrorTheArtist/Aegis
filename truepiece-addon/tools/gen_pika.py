#!/usr/bin/env python3
import math
import random
from collections import deque

from PIL import Image

import gen_nika as GN
from tp_kit import RP, Atlas, Geo, blend, fixed_flip, jitter, mirror, mix, put, save, smooth, wjson

F = GN.F
TILE = 64
DENS = 4
SKULL = GN.SKULL
FRONT = SKULL[0][2]
FRAME = (-5.0, 33.15, 10.0)
FK = TILE / FRAME[2]
SINK = 0.15
LEFT_INSET = GN.LEFT_INSET
GLOW_MAT = "entity_alphablend"
RC_MAIN = "controller.render.truepiece.light"
RC_GLOW = "controller.render.truepiece.light_glow"
GLINT = {"base": (255, 204, 46), "light": (255, 234, 128), "dark": (234, 154, 24), "deep": (192, 104, 12),
         "line": (122, 60, 8), "core": (255, 253, 242), "vein": (255, 253, 242), "vk": 0.8}
PURE = {"base": (255, 245, 204), "light": (255, 253, 242), "dark": (255, 234, 128), "deep": (234, 154, 24),
        "line": (192, 104, 12), "core": (255, 253, 242), "vein": (234, 154, 24), "vk": 0.45}
LIGHT = {"base": (255, 233, 136), "light": (255, 247, 200), "dark": (246, 196, 70), "deep": (226, 148, 40),
         "line": (156, 88, 20), "core": (255, 255, 242), "vein": (255, 255, 236), "vk": 0.5, "metal": (206, 128, 28)}
ORB = {"base": (255, 222, 80), "light": (255, 240, 150), "dark": (255, 196, 34), "deep": (240, 156, 18),
       "line": (180, 108, 10), "core": (255, 252, 214), "vein": (255, 255, 240), "vk": 0.5}
RIDGE = (0.55, 4.05, 29.2, 0.8, 0.5, 3.0)
NOSE = [((-0.48, 0.48, 26.75, 28.85), 0.48), ((-0.82, 0.82, 26.2, 26.95), 0.74)]
CHEEK = ((1.6, 4.3, 26.3, 27.35), 0.3)
LIPS = ((-1.5, 1.5, 24.75, 25.45), 0.32)
CHIN = ((-1.65, 1.65, 23.3, 24.6), 0.24)
EYE_C = (2.15, 27.92)
EYE_W = 1.3
CARDS = [("fc0", (-7.4, 27.4, -2.7), (14.8, 12.0)), ("fc1", (-7.8, 27.0, 0.5), (15.6, 12.7)),
         ("fc2", (-7.2, 26.6, 3.3), (14.4, 11.7))]
SIDE_CARDS = [("sc0", (4.35, 27.6, -3.6), (8.2, 9.0)), ("sc1", (-4.45, 27.6, -3.6), (8.2, 9.0))]
PECS = ((0.3, 4.1, 18.3, 21.6), 0.3)
AUREOLE = ((0, 29.5, 7.7), 12.5)
ABS = [(16.0, 17.6), (14.4, 15.9), (12.85, 14.3)]
SWORD_PIVOT = (-6.0, 12.3, 0.0)
BLADE = 22.0
CHISEL = 3.4
GUARD_Z = -4.6
FLAPS = [("cl_f", "body", (0, 10.2, -2.95), None, (-3.0, 2.0, -3.0), (6.0, 8.2), "cf"),
         ("cl_b0", "body", (0, 10.2, 2.95), None, (-4.2, 4.0, 2.9), (8.4, 6.2), "cb0"),
         ("cl_b1", "cl_b0", (0, 4.2, 2.95), None, (-4.0, 0.4, 3.02), (8.0, 4.0), "cb1"),
         ("cl_r0", "body", (-4.85, 10.6, 0.4), (0, 30, -12), (-11.85, 5.4, 0.35), (7.0, 5.4), "cs0"),
         ("cl_r1", "cl_r0", (-11.6, 8.0, 0.4), (0, 16, -16), (-17.6, 2.6, 0.47), (6.0, 6.0), "cs1")]
ORB_C = (0.0, 15.0, 0.0)
ORB_R = (2.8, 5.6, 13.0)
SPARKS = 6
SUN_R = 7.0
SHELL_R = 9.5
CORONA = 8


def tex_size(w, h):
    k = w / h
    if k >= 1:
        return 64, max(8, min(64, int(round(64 / k))))
    return max(8, min(64, int(round(64 * k)))), 64


def depth_map(m, w, h):
    d = [[-1] * h for _ in range(w)]
    q = deque()
    for x in range(w):
        for y in range(h):
            if not m[x][y]:
                d[x][y] = 0
                q.append((x, y))
            elif x in (0, w - 1) or y in (0, h - 1):
                d[x][y] = 1
                q.append((x, y))
    while q:
        x, y = q.popleft()
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, ny = x + dx, y + dy
            if 0 <= nx < w and 0 <= ny < h and d[nx][ny] < 0:
                d[nx][ny] = d[x][y] + 1
                q.append((nx, ny))
    return d


def flame_mask(w, h, tongues, seed, base=(0.5, 0.86, 0.38, 0.16)):
    rr = random.Random(seed)
    m = [[False] * h for _ in range(w)]

    def stamp(x0, y0, r):
        for x in range(max(0, int(x0 - r - 1)), min(w, int(x0 + r + 2))):
            for y in range(max(0, int(y0 - r - 1)), min(h, int(y0 + r + 2))):
                if (x + 0.5 - x0) ** 2 + (y + 0.5 - y0) ** 2 <= r * r:
                    m[x][y] = True
    cx, cy, rx, ry = base[0] * w, base[1] * h, base[2] * w, base[3] * h
    for x in range(w):
        for y in range(h):
            if ((x + 0.5 - cx) / rx) ** 2 + ((y + 0.5 - cy) / ry) ** 2 <= 1:
                m[x][y] = True
    for u, ang, ln, wd in tongues:
        x, y = u * w, cy - ry * 0.3
        ph = rr.uniform(0, 6.3)
        wob = rr.uniform(8, 16)
        length = ln * h
        steps = max(6, int(length * 1.4))
        for i in range(steps + 1):
            t = i / steps
            a = math.radians(ang * (1 - 0.3 * t) + wob * math.sin(t * math.pi * 1.7 + ph))
            stamp(x, y, wd * (1 - t) ** 0.85 + 0.7)
            x += math.sin(a) * length / steps
            y -= math.cos(a) * length / steps
    return m


def fan(n, spread, ln, wd, seed):
    rr = random.Random(seed)
    out = []
    for i in range(n):
        t = i / (n - 1) - 0.5
        out.append((0.5 + t * 0.78 + rr.uniform(-0.03, 0.03), t * spread + rr.uniform(-6, 6),
                    ln * (1 - 0.35 * abs(t) * 2) * rr.uniform(0.9, 1.08), wd * rr.uniform(0.85, 1.1)))
    return out


def paint_card(w, h, tongues, pal, seed, glow=False, down=False, base=(0.5, 0.86, 0.38, 0.16)):
    def p(tile, rnd):
        m = flame_mask(w, h, tongues, seed, base)
        d = depth_map(m, w, h)
        px = tile.load()
        for x in range(w):
            for y in range(h):
                if not m[x][y]:
                    continue
                k = d[x][y]
                yy = h - 1 - y if down else y
                if glow:
                    c = mix(pal["dark"], pal["core"], min(1.0, (k - 1) / 4))
                    px[x, yy] = c + (min(255, 70 + 46 * k),)
                    continue
                c = pal["line"] if k <= 1 else pal["deep"] if k <= 2 else pal["base"] if k <= 4 else pal["light"] if k <= 6 \
                    else pal["core"]
                put(px, x, yy, jitter(c + (255,), rnd, 0.03))
    return p


def paint_light(pal, seed, key="base", streaks=5, facets=2, sparkle=True):
    def p(tile, rnd):
        rr = random.Random(seed)
        n = tile.size[0]
        px = tile.load()
        for x in range(n):
            for y in range(n):
                put(px, x, y, jitter(mix(pal["light"], pal[key], 0.3 + 0.7 * smooth(y / (n - 1))) + (255,), rnd, 0.02))
        for _ in range(facets):
            ang = rr.uniform(0, math.pi)
            ox, oy = rr.uniform(0, n), rr.uniform(0, n)
            nx, ny = math.cos(ang), math.sin(ang)
            for x in range(n):
                for y in range(n):
                    s = (x + 0.5 - ox) * nx + (y + 0.5 - oy) * ny
                    if abs(s) < 0.6:
                        blend(px, x, y, pal["deep"], 0.45)
                    elif 0.6 <= s < 2.4:
                        blend(px, x, y, pal["core"], 0.3)
        for _ in range(streaks):
            x0, amp, ph = rr.uniform(0, n), rr.uniform(1.5, 5.0), rr.uniform(0, 6.3)
            wd, k = rr.uniform(0.8, 2.0), rr.uniform(0.06, 0.14)
            for y in range(n):
                cx = x0 + amp * math.sin(y * k + ph)
                for x in range(int(cx - wd - 3), int(cx + wd + 4)):
                    dd = abs(x + 0.5 - cx)
                    if dd < wd + 2:
                        blend(px, x % n, y, pal["vein"], pal["vk"] * (1 - dd / (wd + 2)) ** 1.6)
        if sparkle:
            for _ in range(n // 6):
                put(px, rr.randrange(n), rr.randrange(n), pal["core"] + (255,))
    return p


def paint_core(pal, seed):
    def p(tile, rnd):
        rr = random.Random(seed)
        n = tile.size[0]
        px = tile.load()
        blobs = [(rr.uniform(0, n), rr.uniform(0, n), rr.uniform(4, 10)) for _ in range(9)]
        for x in range(n):
            for y in range(n):
                k = 0.0
                for bx_, by_, r in blobs:
                    dx = min(abs(x - bx_), n - abs(x - bx_))
                    dy = min(abs(y - by_), n - abs(y - by_))
                    k = max(k, 1 - math.hypot(dx, dy) / r)
                put(px, x, y, jitter(mix(pal["core"], pal["light"], 0.55 * max(0.0, k)) + (255,), rnd, 0.015))
    return p


def paint_band(pal):
    def p(tile, rnd):
        n = tile.size[0]
        px = tile.load()
        for x in range(n):
            for y in range(n):
                c = mix(pal["dark"], pal["deep"], 0.25 + 0.2 * math.sin(y * 0.8))
                if (x % 8 in (3, 4)) and (y % 8 in (3, 4)):
                    c = pal["core"]
                elif (x + y) % 8 == 0 or (x - y) % 8 == 0:
                    c = mix(c, pal["light"], 0.35)
                put(px, x, y, jitter(c + (255,), rnd, 0.02))
    return p


def paint_hair(pal, seed, key="base"):
    def p(tile, rnd):
        rr = random.Random(seed)
        n = tile.size[0]
        px = tile.load()
        for x in range(n):
            for y in range(n):
                put(px, x, y, jitter(mix(pal["light"], pal[key], 0.25 + 0.6 * (y / n)) + (255,), rnd, 0.02))
        for _ in range(26):
            x0, ph, amp = rr.uniform(0, n), rr.uniform(0, 6.3), rr.uniform(0.6, 2.2)
            col = rr.choice((pal["core"], pal["deep"], pal["light"]))
            k = 0.55 if col == pal["deep"] else 0.7
            for y in range(n):
                x = int(x0 + amp * math.sin(y * 0.18 + ph)) % n
                blend(px, x, y, col, k)
    return p


def paint_fringe(pal, seed):
    def p(tile, rnd):
        paint_hair(pal, seed)(tile, rnd)
        rr = random.Random(seed + 1)
        n = tile.size[0]
        px = tile.load()
        tips = [(i * 5.2 + rr.uniform(-1, 1), rr.uniform(3.0, 6.5)) for i in range(9)]
        for x in range(n):
            reach = 7.0
            for tx, ln in tips:
                reach = max(reach, 7.0 + ln * max(0.0, 1 - abs(x + 0.5 - tx) / 2.6))
            for y in range(n):
                if y >= reach and y < 13:
                    px[x, y] = (0, 0, 0, 0)
                elif reach - 1.2 <= y < reach:
                    put(px, x, y, pal["deep"] + (255,))
    return p


def fu(x):
    return (x - FRAME[0]) * FK


def fv(y):
    return (FRAME[1] - y) * FK


def brow_d(x, y, sx):
    x0, x1, yc, th, _, tilt = RIDGE
    ax = abs(x)
    if not x0 - 0.1 <= ax <= x1 + 0.1 or x * sx <= 0:
        return 9
    mid = (x0 + x1) / 2
    line = yc + (ax - mid) * math.tan(math.radians(tilt))
    taper = 0.34 - 0.12 * (ax - x0) / (x1 - x0)
    return abs(y - line) - taper


def mouth_d(x, y):
    if not -1.35 <= x <= 1.3:
        return 9
    t = (x + 1.35) / 2.65
    line = 24.98 + 0.22 * smooth(t) ** 2
    return abs(y - line) - (0.07 + 0.05 * math.sin(t * math.pi))


def paint_side(pal, seed):
    def p(tile, rnd):
        rr = random.Random(seed)
        n = tile.size[0]
        px = tile.load()
        hair = paint_hair(pal, seed)
        tmp = Image.new("RGBA", (n, n))
        hair(tmp, rnd)
        hp = tmp.load()
        for u in range(n):
            top = 13 + int(round(math.sin(u * 0.5 + rr.uniform(0, 0.2)) * 1.5))
            for v in range(n):
                c = mix(pal["light"], pal["base"], 0.3 + 0.4 * v / n)
                if v < top:
                    put(px, u, v, hp[u, v][:3] + (255,))
                    continue
                if v == top:
                    c = pal["deep"]
                dx, dy = (u - 19) / 2.6, (v - 22) / 4.2
                d = math.hypot(dx, dy)
                if d < 1:
                    c = mix(pal["base"], pal["dark"], 0.5) if d < 0.62 else pal["deep"] if d > 0.85 else c
                put(px, u, v, jitter(c + (255,), rnd, 0.015))
    return p


def chest_d(x, y):
    return (x + 4.5) * DENS, (24.45 - y) * DENS


def glow_ray(pal, wedge=True):
    def p(tile, rnd):
        n = tile.size[0]
        px = tile.load()
        for v in range(n):
            f = (v + 0.5) / n
            half = (0.25 + 0.75 * (1 - f)) if wedge else 1.0
            along = (0.25 + 0.75 * f) ** 0.9
            for u in range(n):
                d = abs(u + 0.5 - n / 2) / (n / 2) / half
                across = max(0.0, 1 - d) ** 1.6
                a = int(255 * across * along)
                c = mix(pal["dark"], pal["core"], min(1.0, across * 1.6))
                px[u, v] = c + (a,) if a > 4 else (0, 0, 0, 0)
    return p


def glow_sun(pal):
    def p(tile, rnd):
        n = tile.size[0]
        px = tile.load()
        for u in range(n):
            for v in range(n):
                dx, dy = (u + 0.5 - n / 2) / (n / 2), (v + 0.5 - n / 2) / (n / 2)
                r = math.hypot(dx, dy)
                ang = math.atan2(dy, dx)
                k = 0.45 * max(0.0, 1 - r) ** 2
                if r < 0.26:
                    k = 1.0
                elif abs(r - 0.36) < 0.045:
                    k = max(k, 0.9)
                for i in range(12):
                    reach = 0.98 if i % 2 == 0 else 0.68
                    if r < 0.42 or r > reach:
                        continue
                    d = abs((ang - i * math.pi / 6 + math.pi) % (2 * math.pi) - math.pi)
                    half = 0.15 * (1 - (r - 0.42) / (reach - 0.42)) + 0.01
                    if d < half:
                        k = max(k, 0.95 * (1 - d / half) ** 0.5)
                a = int(255 * min(1.0, k))
                px[u, v] = mix(pal["dark"], pal["core"], min(1.0, k * 1.3)) + (a,) if a > 4 else (0, 0, 0, 0)
    return p


def glow_aureole(pal):
    def p(tile, rnd):
        n = tile.size[0]
        px = tile.load()
        for u in range(n):
            for v in range(n):
                dx, dy = (u + 0.5 - n / 2) / (n / 2), (v + 0.5 - n / 2) / (n / 2)
                r = math.hypot(dx, dy)
                ang = math.atan2(dy, dx)
                k = 0.35 * max(0.0, 1 - abs(r - 0.62) / 0.2) if r < 0.98 else 0.0
                if abs(r - 0.62) < 0.07:
                    k = max(k, 1.0 - abs(r - 0.62) / 0.07 * 0.3)
                elif abs(r - 0.5) < 0.025:
                    k = max(k, 0.6)
                for i in range(24):
                    reach = 0.98 if i % 2 == 0 else 0.84
                    if r < 0.7 or r > reach:
                        continue
                    d = abs((ang - i * math.pi / 12 + math.pi) % (2 * math.pi) - math.pi)
                    half = 0.07 * (1 - (r - 0.7) / (reach - 0.7)) + 0.008
                    if d < half:
                        k = max(k, 0.9 * (1 - d / half) ** 0.5)
                a = int(255 * min(1.0, k))
                px[u, v] = mix(pal["dark"], pal["core"], min(1.0, k * 1.2)) + (a,) if a > 4 else (0, 0, 0, 0)
    return p


def glow_bar(pal, edge=0.3, alpha=255, across_v=False):
    def p(tile, rnd):
        n = tile.size[0]
        px = tile.load()
        for i in range(n):
            t = abs(i + 0.5 - n / 2) / (n / 2)
            k = 1.0 if t < edge else max(0.0, 1 - (t - edge) / (1 - edge)) ** 1.5
            for j in range(n):
                a = int(alpha * k * (0.85 + 0.15 * math.sin(j * 0.7)))
                c = mix(pal["dark"], pal["core"], min(1.0, k * 1.2)) + (a,) if a > 4 else (0, 0, 0, 0)
                px[(j, i) if across_v else (i, j)] = c
    return p


def paint_brow(pal):
    def p(tile, rnd):
        n = tile.size[0]
        w, h = (RIDGE[1] - RIDGE[0]) * FK, RIDGE[3] * FK
        px = tile.load()
        for u in range(n):
            for v in range(n):
                t = min(1.0, u / max(1.0, w))
                half = h * (0.1 + 0.08 * t)
                d = abs(v + 0.5 - h * 0.5) - half
                c = mix(pal["light"], pal["base"], 0.3)
                if v + 0.5 < h * 0.2:
                    c = mix(c, pal["core"], 0.4)
                if d < 0:
                    c = mix(pal["dark"], pal["deep"], 0.7)
                elif d < 0.8:
                    c = mix(c, pal["dark"], 0.45)
                put(px, u, v, jitter(c + (255,), rnd, 0.015))
    return p


def glow_plasma(pal, seed, alpha=(80, 170)):
    def p(tile, rnd):
        paint_core(pal, seed)(tile, rnd)
        n = tile.size[0]
        px = tile.load()
        rr = random.Random(seed + 9)
        waves = [(rr.uniform(0.1, 0.3), rr.uniform(0.1, 0.3), rr.uniform(0, 6.3)) for _ in range(3)]
        for u in range(n):
            for v in range(n):
                k = sum(math.sin(u * a + v * b + c) for a, b, c in waves) / 3 * 0.5 + 0.5
                c = mix(pal["dark"], pal["core"], k)
                px[u, v] = c + (int(alpha[0] + (alpha[1] - alpha[0]) * k),)
    return p


def eye_in(x, y, sx):
    cx, cy = EYE_C[0] * sx, EYE_C[1]
    t = (x - cx) / EYE_W * sx
    if abs(t) >= 1:
        return False
    top = cy + 0.34 * (1 - t * t) ** 0.6 - 0.04 * t
    bot = cy - 0.3 * (1 - t * t) ** 0.8 + 0.08 * t
    return bot <= y <= top


def seg_d(x, y, a, b):
    (x0, y0), (x1, y1) = a, b
    dx, dy = x1 - x0, y1 - y0
    t = max(0.0, min(1.0, ((x - x0) * dx + (y - y0) * dy) / (dx * dx + dy * dy)))
    return math.hypot(x - x0 - t * dx, y - y0 - t * dy)


LINES = [(((-0.95, 26.35), (-1.85, 25.05)), 0.07, 0.5), (((0.95, 26.35), (1.85, 25.05)), 0.07, 0.5),
         (((-3.5, 28.2), (-4.1, 28.55)), 0.05, 0.4), (((-3.5, 27.75), (-4.1, 27.55)), 0.05, 0.4),
         (((3.5, 28.2), (4.1, 28.55)), 0.05, 0.4), (((3.5, 27.75), (4.1, 27.55)), 0.05, 0.4),
         (((-2.75, 27.05), (-1.45, 26.95)), 0.05, 0.3), (((2.75, 27.05), (1.45, 26.95)), 0.05, 0.3)]


def paint_face(pal, glow=False):
    def p(tile, rnd):
        n = tile.size[0]
        px = tile.load()
        rr = random.Random(7845)
        for u in range(n):
            for v in range(n):
                x, y = FRAME[0] + (u + 0.5) / FK, FRAME[1] - (v + 0.5) / FK
                eye = eye_in(x, y, -1) or eye_in(x, y, 1)
                near = any(eye_in(x + dx, y + dy, s) for s in (-1, 1) for dx, dy in
                           ((0.12, 0), (-0.12, 0), (0, 0.12), (0, -0.1), (0, 0.2)))
                if glow:
                    if eye:
                        px[u, v] = pal["core"] + (170,)
                    else:
                        halo = min(math.hypot((x - EYE_C[0] * s) / 1.7, (y - EYE_C[1]) / 0.8) for s in (-1, 1))
                        a = int(90 * max(0.0, 1 - halo) ** 1.6)
                        px[u, v] = pal["light"] + (a,) if a > 6 else (0, 0, 0, 0)
                    continue
                c = mix(pal["light"], pal["base"], 0.25 + 0.35 * smooth((31.0 - y) / 7.6))
                if abs(x) > 3.35:
                    c = mix(c, pal["dark"], min(1.0, (abs(x) - 3.35) / 0.9) * 0.75)
                for k, yl in enumerate((29.95, 30.35)):
                    line = yl + 0.08 * math.sin(x * (1.3 - 0.2 * k) + k)
                    if abs(x) < 2.8 - 0.5 * k and abs(y - line) < 0.06:
                        c = mix(c, pal["deep"], 0.4)
                for (a0, a1), wd, k in LINES:
                    if seg_d(x, y, a0, a1) < wd:
                        c = mix(c, pal["deep"], k)
                if 25.95 < y < 26.25 and abs(x) < 0.95:
                    c = mix(c, pal["deep"], 0.5)
                if abs(x) < 0.22 and 26.9 < y < 28.7:
                    c = mix(c, pal["core"], 0.45)
                if 2.2 < abs(x) < 4.4 and 23.4 < y < 25.6 and rr.random() < 0.22:
                    c = mix(c, pal["deep"], 0.3)
                bd = min(brow_d(x, y, -1), brow_d(x, y, 1))
                if bd < 0:
                    c = mix(pal["deep"], pal["line"], 0.4)
                elif bd < 0.1:
                    c = mix(c, pal["deep"], 0.6)
                if mouth_d(x, y) < 0:
                    c = pal["line"]
                if eye:
                    sx = 1 if x > 0 else -1
                    r = math.hypot(x - EYE_C[0] * sx, (y - EYE_C[1]) * 1.15)
                    c = pal["core"]
                    if r < 0.36:
                        c = mix(pal["deep"], pal["line"], 0.35)
                    if r < 0.15:
                        c = pal["line"]
                    if math.hypot(x - EYE_C[0] * sx - 0.12, y - EYE_C[1] - 0.12) < 0.08:
                        c = pal["core"]
                elif near:
                    c = pal["line"]
                put(px, u, v, jitter(c + (255,), rnd, 0.015))
    return p


def curl(px, n, cx, cy, r, turns, ph, pal, tail=1.0, line=0.9):
    near = {}
    steps = int(70 * turns + 40 * tail)
    pts = []
    for i in range(steps + 1):
        t = i / steps * (turns + tail)
        if t <= turns:
            ang = ph + t * 2 * math.pi
            rad = r * (1 - 0.8 * t / turns)
            pts.append((cx + math.cos(ang) * rad, cy + math.sin(ang) * rad))
        else:
            s = t - turns
            pts.append((cx + math.cos(ph) * r + s * r * 1.1 * math.cos(ph + 1.9),
                        cy + math.sin(ph) * r + s * r * 1.1 * math.sin(ph + 1.9) + math.sin(s * 5) * r * 0.18))
    for x, y in pts:
        for ix in range(int(x - 3), int(x + 4)):
            for iy in range(int(y - 3), int(y + 4)):
                d = math.hypot(ix + 0.5 - x, iy + 0.5 - y)
                key = (ix % n, iy % n)
                if d < near.get(key, 9):
                    near[key] = d
    for (ix, iy), d in near.items():
        if d < line:
            blend(px, ix, iy, pal["deep"], 0.85)
        elif d < line + 1.8:
            blend(px, ix, iy, pal["core"], 0.6 * (1 - (d - line) / 1.8))


def paint_swirl(pal, seed):
    def p(tile, rnd):
        paint_light(pal, seed, streaks=1, facets=0, sparkle=False)(tile, rnd)
        rr = random.Random(seed + 1)
        n = tile.size[0]
        px = tile.load()
        for k in range(4):
            curl(px, n, rr.uniform(0, n), rr.uniform(0, n), rr.uniform(6, 10), rr.uniform(1.1, 1.6), rr.uniform(0, 6.3), pal,
                 rr.uniform(0.6, 1.2))
    return p


def paint_chest(pal, seed, back=False):
    def p(tile, rnd):
        paint_light(pal, seed, streaks=1, facets=0, sparkle=False)(tile, rnd)
        px = tile.load()
        w, h = 36, 52
        pv = (24.45 - (PECS[0][2] + PECS[0][3]) / 2) * DENS
        pr = (PECS[0][1] - PECS[0][0]) / 2 * DENS + 0.4
        ph = (PECS[0][3] - PECS[0][2]) / 2 * DENS + 0.2
        pu = [(x + 4.5) * DENS for x in (-(PECS[0][0] + PECS[0][1]) / 2, (PECS[0][0] + PECS[0][1]) / 2)]
        lines = [(24.45 - y) * DENS for y in (ABS[0][1], ABS[1][1] + 0.25, ABS[2][1] + 0.27)]
        for u in range(w):
            for v in range(h):
                if back:
                    for sx in (-1, 1):
                        d = math.hypot((u - 18 - sx * 8.5) / 6.5, (v - 15) / 7.5)
                        if 0.88 < d < 1.0:
                            blend(px, u, v, pal["deep"], 0.45)
                    if abs(u - 17.5) < 0.6 and 4 < v < 46:
                        blend(px, u, v, pal["deep"], 0.5)
                    continue
                for cx in pu:
                    dx, dy = (u - cx) / pr, (v - pv) / ph
                    d = math.hypot(dx, dy)
                    if 0.86 < d < 1.0 and dy > 0.15:
                        blend(px, u, v, pal["deep"], 0.7)
                    if d < 0.85:
                        blend(px, u, v, pal["core"], 0.28 * (1 - d))
                if abs(u - 17.5) < 0.6 and 21 < v < 47:
                    blend(px, u, v, pal["deep"], 0.5)
                if any(abs(v + 0.5 - L) < 0.6 for L in lines) and 8 < u < 28:
                    blend(px, u, v, pal["deep"], 0.4)
        rr = random.Random(seed + 4)
        spots = ((5.0, 7.5, 5.5), (3.6, 19.0, 4.2)) if not back else ((6.0, 9.0, 5.5), (4.5, 21.0, 4.0))
        for sx in (-1, 1):
            for cu, cv, r in spots:
                u0 = cu if sx < 0 else w - cu
                curl(px, 64, u0, cv, r, 1.3, rr.uniform(0, 6.3), pal, 0.8, 0.8)
    return p


def cloth_mask(w, h, seed, tatters, depth, solid):
    rr = random.Random(seed)
    ph = rr.uniform(0, 6.3)
    offs = [rr.uniform(-0.1, 0.12) for _ in range(tatters)]
    m = [[False] * h for _ in range(w)]
    for x in range(w):
        u = (x + 0.5) / w
        if solid:
            bot = h
        else:
            f = u * tatters
            i = min(tatters - 1, int(f))
            point = 1 - abs(2 * (f - i) - 1)
            bot = h * (1 - depth * (1 - point ** 1.3) + depth * offs[i] * point - 0.03 * (1 + math.sin(u * 8 + ph)))
        for y in range(h):
            m[x][y] = y + 0.5 <= bot
    return m


def cloth_card(w, h, pal, seed, tatters=3, depth=0.32, solid=False, side=False):
    def p(tile, rnd):
        mw, mh = (h, w) if side else (w, h)
        m = cloth_mask(mw, mh, seed, tatters, depth, solid)
        d = depth_map(m, mw, mh)
        rr = random.Random(seed + 5)
        folds = [(rr.uniform(0, mw), rr.uniform(0.7, 1.7), rr.uniform(0, 6.3), rr.uniform(0.05, 0.12))
                 for _ in range(max(3, mw // 9))]
        img = Image.new("RGBA", (mw, mh), (0, 0, 0, 0))
        ip = img.load()
        for x in range(mw):
            for y in range(mh):
                if not m[x][y]:
                    continue
                c = mix(pal["light"], pal["base"], 0.2 + 0.6 * y / mh)
                for fx_, wd, ph, kk in folds:
                    dd = abs(x + 0.5 - fx_ - 1.6 * math.sin(y * kk + ph))
                    if dd < wd:
                        c = mix(c, pal["dark"], 0.55 * (1 - dd / wd))
                    elif dd < wd + 1.5:
                        c = mix(c, pal["core"], 0.35 * (1 - (dd - wd) / 1.5))
                k = d[x][y]
                if k <= 1 and not (solid and y >= mh - 1) and y > 0:
                    c = pal["line"]
                elif k <= 2 and y > 1:
                    c = mix(c, pal["deep"], 0.55)
                ip[x, y] = jitter(c + (255,), rnd, 0.02)
        if side:
            img = img.transpose(Image.Transpose.ROTATE_270)
        tile.paste(img, (0, 0))
    return p


def paint_cloth(pal, seed, key="base"):
    def p(tile, rnd):
        rr = random.Random(seed)
        n = tile.size[0]
        px = tile.load()
        for x in range(n):
            for y in range(n):
                put(px, x, y, jitter(mix(pal["light"], pal[key], 0.45) + (255,), rnd, 0.02))
        for _ in range(7):
            x0, wd, ph, k = rr.uniform(0, n), rr.uniform(1.0, 2.2), rr.uniform(0, 6.3), rr.uniform(0.06, 0.12)
            for y in range(n):
                cx = x0 + 1.8 * math.sin(y * k + ph)
                for x in range(int(cx - wd - 2), int(cx + wd + 3)):
                    dd = abs(x + 0.5 - cx)
                    if dd < wd:
                        blend(px, x % n, y, pal["deep"], 0.4 * (1 - dd / wd))
                    elif dd < wd + 1.5:
                        blend(px, x % n, y, pal["core"], 0.3)
    return p




def paint_rim(pal):
    def p(tile, rnd):
        n = tile.size[0]
        px = tile.load()
        for u in range(n):
            for v in range(n):
                t = abs((v + 0.5) / n - 0.4)
                put(px, u, v, jitter(mix(pal["core"], pal["metal"], min(1.0, t * 3.2)) + (255,), rnd, 0.02))
    return p






def glow_blade(pal, cut=None, across="v"):
    def p(tile, rnd):
        n = tile.size[0]
        px = tile.load()
        for u in range(n):
            for v in range(n):
                if cut and cut((u + 0.5) / n, (v + 0.5) / n):
                    px[u, v] = (0, 0, 0, 0)
                    continue
                t = abs((v if across == "v" else u) + 0.5 - n / 2) / (n / 2)
                k = 1.0 if t < 0.28 else max(0.0, 1 - (t - 0.28) / 0.72) ** 1.2
                px[u, v] = mix(pal["dark"], pal["core"], min(1.0, k * 1.25)) + (int(255 * (0.45 + 0.55 * k)),)
    return p


def glow_halo(pal):
    def p(tile, rnd):
        n = tile.size[0]
        px = tile.load()
        for u in range(n):
            for v in range(n):
                r = math.hypot(u + 0.5 - n / 2, v + 0.5 - n / 2) / (n / 2)
                if r >= 1:
                    px[u, v] = (0, 0, 0, 0)
                    continue
                k = (1 - r) ** 1.7
                px[u, v] = mix(pal["dark"], pal["core"], min(1.0, k * 1.5)) + (int(230 * k),)
    return p


def light_atlas():
    pal, seed = LIGHT, 7901
    a = Atlas(512, TILE, seed)
    a.swatch("skin", paint_light(pal, seed + 1, streaks=2, facets=0, sparkle=False))
    a.swatch("skin_dk", paint_light(pal, seed + 2, key="dark", streaks=1, facets=0, sparkle=False))
    a.swatch("light", paint_light(pal, seed + 3))
    a.swatch("light_dk", paint_light(pal, seed + 4, key="dark", streaks=3))
    a.swatch("core", paint_core(pal, seed + 5))
    a.swatch("swirl", paint_swirl(pal, seed + 6))
    a.swatch("band", paint_band(pal))
    a.swatch("chest", paint_chest(pal, seed + 7))
    a.swatch("back", paint_chest(pal, seed + 8, back=True))
    a.swatch("hair", paint_hair(pal, seed + 9))
    a.swatch("hair_dk", paint_hair(pal, seed + 10, key="dark"))
    a.swatch("fringe", paint_fringe(pal, seed + 11))
    a.swatch("face", paint_face(pal))
    a.swatch("side", paint_side(pal, seed + 12))
    a.swatch("geyes", paint_face(pal, glow=True))
    a.swatch("brow", paint_brow(pal))
    a.swatch("rim", paint_rim(pal))
    a.swatch("cloth", paint_cloth(pal, seed + 14))
    a.swatch("cloth_dk", paint_cloth(pal, seed + 15, key="dark"))
    a.swatch("g_sun", glow_sun(pal))
    a.swatch("g_sword", glow_blade(pal, cut=lambda u, v: u < CHISEL / BLADE * (1 - v)))
    a.swatch("g_edge", glow_blade(pal, across="u"))
    a.swatch("g_edge_cut", glow_blade(pal, cut=lambda u, v: v > 1 - CHISEL / BLADE, across="u"))
    a.swatch("g_aureole", glow_aureole(pal))
    a.swatch("orb_core", paint_core(ORB, seed + 17))
    a.swatch("g_plasma", glow_plasma(ORB, seed + 18, alpha=(110, 200)))
    a.swatch("g_halo", glow_halo(ORB))
    for i, (tile, _, (w, h)) in enumerate(CARDS + SIDE_CARDS):
        tw, th = tex_size(w, h)
        tongues = fan(6, 110 if tile.startswith("f") else 80, 0.72, 8.5, seed + 20 + i)
        a.swatch(tile, paint_card(tw, th, tongues, pal, seed + 40 + i))
    for i, (_, _, _, _, _, (w, h), tile) in enumerate(FLAPS):
        side = tile.startswith("cs")
        tw, th = tex_size(w, h)
        a.swatch(tile, cloth_card(tw, th, pal, seed + 60 + i, tatters=2 if side else 3, depth=0.36,
                                  solid=tile in ("cb0", "cs0"), side=side))
    return a


def box(g, bone, o, s, faces, **kw):
    faces = {k: (g.atlas.fixed(*v) if isinstance(v, tuple) else v) for k, v in faces.items()}
    return g.box(bone, o, s, None, faces, dens=kw.pop("dens", DENS), **kw)


def front_win(a, o, s, tile="face"):
    return a.fixed(tile, (o[0] - FRAME[0]) * FK, (FRAME[1] - o[1] - s[1]) * FK, s[0] * FK, s[1] * FK)


def chest_win(a, o, s, tile="chest"):
    u, v = chest_d(o[0], o[1] + s[1])
    return a.fixed(tile, u, v, s[0] * DENS, s[1] * DENS)


def relief(g, a, h, rect, d, faces, back=None):
    x0, x1, y0, y1 = rect
    o = (x0, y0, FRONT - d)
    s = (x1 - x0, y1 - y0, (back if back is not None else FRONT + SINK) - (FRONT - d))
    box(g, h, o, s, {"north": front_win(a, o, s), **faces})




def limbs(g, a, bone, sx, parts, inset=0.0):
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
        box(g, bone, (o2[0], o2[1] + inset, o2[2] + inset), (s[0], s[1] - 2 * inset, s[2] - 2 * inset), f)


def card(g, a, bone, o, size, tile, plane="xy", flip=False, full=False):
    w, h = size
    tw, th = (TILE, TILE) if full else tex_size(w, h)
    one, two = a.fixed(tile, 0, 0, tw, th), fixed_flip(a, tile, 0, 0, tw, th)
    if flip:
        one, two = two, one
    if plane == "xy":
        box(g, bone, o, (w, h, 0.1), {"north": one, "south": two})
    else:
        box(g, bone, o, (0.1, h, w), {"east": one, "west": two})


def cards_on(g, a, h):
    for i, (tile, (x, y, z), (w, hh)) in enumerate(CARDS):
        name = f"hc{i}"
        g.bone(name, h, (x + w / 2, y, z + 0.05))
        card(g, a, name, (x, y, z), (w, hh), tile)
    for i, (tile, (x, y, z), (w, hh)) in enumerate(SIDE_CARDS):
        name = f"hs{i}"
        g.bone(name, h, (x + 0.05, y, z + w / 2))
        card(g, a, name, (x, y, z), (w, hh), tile, plane="yz")




def light_head(a):
    keep, a.pick = a.pick, random.Random(7870)
    g = Geo("geometry.truepiece.light_head", a, bounds=(5, 6), offset=(0, 2.5, 0))
    h = g.bone("head", None, (0, 24, 0))
    box(g, h, SKULL[0], SKULL[1], {"north": front_win(a, SKULL[0], SKULL[1]), "east": fixed_flip(a, "side", 0, 0, 38, 38),
                                  "west": a.fixed("side", 0, 0, 38, 38), "south": "hair", "up": "hair", "down": "skin_dk"})
    x0, x1, yc, th, d, tilt = RIDGE
    bw, bh = (x1 - x0) * FK, th * FK
    for sx in (-1, 1):
        o = (x0 if sx > 0 else -x1, yc - th / 2, FRONT - d)
        s = (x1 - x0, th, d + SINK)
        brow = a.fixed("brow", 0, 0, bw, bh) if sx > 0 else fixed_flip(a, "brow", 0, 0, bw, bh)
        box(g, h, o, s, {"north": brow, "up": "skin", "down": "skin_dk", "east": "skin", "west": "skin"},
            rotation=(0, 0, -tilt * sx), pivot=(o[0] + s[0] / 2, yc, FRONT))
    for rect, dd in NOSE:
        relief(g, a, h, rect, dd, {"up": "skin", "down": "skin_dk", "east": "skin_dk", "west": "skin_dk"})
    for rect, dd in (LIPS, CHIN):
        relief(g, a, h, rect, dd, {"up": "skin", "down": "skin_dk", "east": "skin", "west": "skin"})
    for sx in (-1, 1):
        (cx0, cx1, cy0, cy1), dd = CHEEK
        rect = (cx0, cx1, cy0, cy1) if sx > 0 else (-cx1, -cx0, cy0, cy1)
        relief(g, a, h, rect, dd, {"up": "skin", "down": "skin_dk", "east": "skin", "west": "skin"})
    box(g, h, (-5.1, 30.6, -5.05), (10.2, 2.95, 10.25), {"north": a.fixed("fringe", 0, 0, 40.8, 11.8), "south": "hair",
                                                       "east": "hair", "west": "hair", "up": "hair", "down": "hair_dk"})
    box(g, h, (-5.0, 24.6, 3.75), (10.0, 6.2, 1.85), F("hair", "hair", "hair_dk", skip=("north",)))
    for sx in (-1, 1):
        o, s = (4.82, 28.6, -3.4), (0.78, 2.4, 7.3)
        box(g, h, o if sx > 0 else mirror(o, s), s, F("hair", "hair", "hair_dk"))
    g.bone("lt_eyes", h, (0, EYE_C[1], FRONT - 0.07))
    o, s = (-3.75, 27.4, FRONT - 0.09), (7.5, 1.25, 0.05)
    box(g, "lt_eyes", o, s, {"north": front_win(a, o, s, "geyes")})
    cards_on(g, a, h)
    a.pick = keep
    return g


ARM = [((-8.45, 15.0, -2.45), (4.9, 9.45, 4.9), F("light", "light", "light_dk")),
       ((-8.8, 20.9, -2.85), (5.6, 3.9, 5.7), F("swirl", "swirl", "light_dk")),
       ((-8.7, 14.2, -2.7), (5.4, 1.7, 5.4), F("band", "band", "band")),
       ((-8.35, 11.55, -2.35), (4.7, 3.2, 4.7), F("core", "core", "core"))]
LEG = [((-4.35, 5.6, -2.45), (4.9, 6.85, 4.9), F("cloth", "cloth", "cloth_dk")),
       ((-4.6, 4.3, -2.75), (5.4, 2.3, 5.5), F("cloth_dk", "cloth_dk", "cloth_dk")),
       ((-4.3, 0.5, -2.4), (4.8, 4.3, 4.8), F("cloth", "cloth", "cloth_dk")),
       ((-4.45, -0.45, -3.0), (5.1, 1.35, 5.65), F("light_dk", "light", "light_dk"))]


def torso(g, a, b):
    box(g, b, (-4.5, 11.6, -2.5), (9.0, 12.85, 5.0), {"north": chest_win(a, (-4.5, 11.6), (9.0, 12.85)),
                                                   "south": a.fixed("back", 0, 0, 36, 51.4), "east": "light", "west": "light",
                                                   "up": "light", "down": "light_dk"})
    for sx in (-1, 1):
        (x0, x1, y0, y1), d = PECS
        o = (x0 if sx > 0 else -x1, y0, -2.5 - d)
        s = (x1 - x0, y1 - y0, d + 0.2)
        box(g, b, o, s, {"north": chest_win(a, o, s), "up": "skin", "down": "skin_dk", "east": "skin", "west": "skin"})
        for y0, y1 in ABS:
            o = (0.25 if sx > 0 else -2.55, y0, -2.7)
            s = (2.3, y1 - y0, 0.4)
            box(g, b, o, s, {"north": chest_win(a, o, s), "up": "skin", "down": "skin_dk", "east": "skin", "west": "skin"})






def sash(g, a, b):
    box(g, b, (-4.85, 10.0, -2.85), (9.7, 2.75, 5.7), F("cloth", "cloth", "cloth_dk"))
    box(g, b, (-4.95, 12.35, -2.95), (9.9, 0.7, 5.9), F("cloth_dk", "cloth_dk", "cloth_dk"))
    box(g, b, (-0.75, 10.65, -3.15), (1.5, 1.5, 0.35), F("core", "core", "core", skip=("south",)))
    g.bone("lt_emblem", b, (0, 11.4, -3.2))
    box(g, "lt_emblem", (-2.5, 8.2, -3.24), (5.0, 6.4, 0.05), {"north": a.fixed("g_sun", 0, 0, 64, 64)})
    for name, parent, piv, rot, o, size, tile in FLAPS:
        g.bone(name, parent, piv, rot)
        card(g, a, name, o, size, tile)
        if name.startswith("cl_r"):
            lname = "cl_l" + name[4:]
            lparent = "cl_l" + parent[4:] if parent.startswith("cl_r") else parent
            g.bone(lname, lparent, (-piv[0], piv[1], piv[2]), (rot[0], -rot[1], -rot[2]))
            card(g, a, lname, mirror(o, (size[0], 0, 0)), size, tile, flip=True)




def aureole(g, a):
    (x, y, z), r = AUREOLE
    g.bone("lt_aureole", "body", (x, y, z))
    sun = a.fixed("g_aureole", 0, 0, 64, 64)
    box(g, "lt_aureole", (x - r, y - r, z - 0.05), (2 * r, 2 * r, 0.1), {"north": sun, "south": sun})


def sword(g, a):
    x, y, z = SWORD_PIVOT
    g.bone("sword", "rightArm", SWORD_PIVOT)
    box(g, "sword", (x - 0.45, y - 0.45, -3.9), (0.9, 0.9, 6.3), F("rim", "rim", "rim"))
    box(g, "sword", (x - 0.6, y - 0.6, 2.4), (1.2, 1.2, 0.8), F("core", "core", "core"))
    box(g, "sword", (x - 2.2, y - 0.3, GUARD_Z), (4.4, 0.6, 0.6), F("rim", "rim", "rim"))
    box(g, "sword", (x - 0.3, y - 2.6, GUARD_Z - 0.05), (0.6, 5.2, 0.6), F("rim", "rim", "rim"))
    box(g, "sword", (x - 0.2, y - 1.15, GUARD_Z - BLADE + CHISEL), (0.4, 2.3, BLADE - CHISEL), F("core", "core", "core"))
    g.bone("lt_guard", "sword", (x, y, GUARD_Z - 0.12))
    sun = a.fixed("g_sun", 0, 0, 64, 64)
    box(g, "lt_guard", (x - 4.5, y - 4.5, GUARD_Z - 0.14), (9.0, 9.0, 0.04), {"north": sun, "south": sun})
    g.bone("lt_blade", "sword", (x, y, GUARD_Z))
    side = a.fixed("g_sword", 0, 0, 64, 64)
    box(g, "lt_blade", (x - 0.5, y - 1.8, GUARD_Z - BLADE), (1.0, 3.6, BLADE),
        {"east": side, "west": fixed_flip(a, "g_sword", 0, 0, 64, 64), "up": a.fixed("g_edge_cut", 0, 0, 64, 64),
         "down": a.fixed("g_edge", 0, 0, 64, 64)})


def light_body(a):
    keep, a.pick = a.pick, random.Random(7880)
    g = Geo("geometry.truepiece.light_body", a, bounds=(7, 6), offset=(0, 1.6, 0))
    b = GN.humanoid_bones(g)
    torso(g, a, b)
    sash(g, a, b)
    for sx, bone in ((-1, "rightArm"), (1, "leftArm")):
        limbs(g, a, bone, sx, ARM)
    for sx, bone in ((-1, "rightLeg"), (1, "leftLeg")):
        limbs(g, a, bone, sx, LEG, LEFT_INSET if sx > 0 else 0.0)
    aureole(g, a)
    sword(g, a)
    a.pick = keep
    return g


def sphere(g, bone, r, slabs, tile, dens=1, c=(0, 0, 0)):
    cuts = [r * math.sin(math.radians(-90 + 180 * i / slabs)) for i in range(slabs + 1)]
    for y0, y1 in zip(cuts, cuts[1:]):
        yc = (y0 + y1) / 2
        rr = math.sqrt(max(0.3, r * r - yc * yc))
        n = rr * 0.42
        for j, (rot, wide) in enumerate(((None, True), (None, False), ((0, 45, 0), True), ((0, 45, 0), False))):
            e = 0.02 * j
            kw = {"rotation": rot, "pivot": (c[0], c[1] + yc, c[2])} if rot else {}
            o, s = ((-rr, y0 + e, -n), (2 * rr, y1 - y0 - 2 * e, 2 * n)) if wide else \
                ((-n, y0 + e, -rr), (2 * n, y1 - y0 - 2 * e, 2 * rr))
            g.box(bone, (o[0] + c[0], o[1] + c[1], o[2] + c[2]), s, tile, dens=dens, **kw)


def light_orb(a):
    keep, a.pick = a.pick, random.Random(7890)
    g = Geo("geometry.truepiece.light_orb", a, bounds=(4, 4), offset=(0, 1.0, 0))
    g.bone("body", None, (0, 24, 0))
    g.bone("orb", "body", ORB_C)
    g.bone("core", "orb", ORB_C)
    sphere(g, "core", ORB_R[0], 5, "orb_core", c=ORB_C)
    g.bone("lt_orb", "orb", ORB_C)
    sphere(g, "lt_orb", ORB_R[1], 7, "g_plasma", c=ORB_C)
    g.bone("lt_halo", "orb", ORB_C)
    halo = a.fixed("g_halo", 0, 0, 64, 64)
    cx, cy, cz = ORB_C
    r = ORB_R[2]
    box(g, "lt_halo", (cx - r, cy - r, cz - 0.05), (2 * r, 2 * r, 0.1), {"north": halo, "south": halo})
    box(g, "lt_halo", (cx - 0.05, cy - r, cz - r), (0.1, 2 * r, 2 * r), {"east": halo, "west": halo})
    box(g, "lt_halo", (cx - r, cy - 0.05, cz - r), (2 * r, 0.1, 2 * r), {"up": halo, "down": halo})
    for k, ang in enumerate((45, -45)):
        box(g, "lt_halo", (cx - r * 0.85, cy - r * 0.85, cz - 0.05 + 0.03 * (k + 1)), (1.7 * r, 1.7 * r, 0.1),
            {"north": halo, "south": halo}, rotation=(0, ang, 0), pivot=ORB_C)
    g.bone("lt_spin", "orb", ORB_C)
    sun = a.fixed("g_sun", 0, 0, 64, 64)
    for i in range(SPARKS):
        th = 2 * math.pi * i / SPARKS
        sx, sy, sz = cx + 7.6 * math.cos(th), cy + 1.8 * math.sin(3 * th), cz + 7.6 * math.sin(th)
        box(g, "lt_spin", (sx - 1.3, sy - 1.3, sz - 0.05), (2.6, 2.6, 0.1), {"north": sun, "south": sun})
        box(g, "lt_spin", (sx - 0.05, sy - 1.3, sz - 1.3), (0.1, 2.6, 2.6), {"east": sun, "west": sun})
    a.pick = keep
    return g


def fx_atlas():
    a = Atlas(256, TILE, 7860)
    a.swatch("sun_core", paint_core(PURE, 7861))
    a.swatch("g_shell", glow_plasma(GLINT, 7862))
    a.swatch("g_ray", glow_ray(GLINT))
    a.swatch("core", paint_core(PURE, 7863))
    a.swatch("g_beam", glow_bar(GLINT, 0.18, 230))
    a.swatch("g_beam_v", glow_bar(GLINT, 0.18, 230, across_v=True))
    a.swatch("g_beam2", glow_bar(GLINT, 0.0, 120))
    a.swatch("g_beam2_v", glow_bar(GLINT, 0.0, 120, across_v=True))
    return a


def sun_geo(a):
    g = Geo("geometry.truepiece.sun", a, bounds=(8, 8), offset=(0, 0, 0))
    g.bone("root", None, (0, 0, 0))
    g.bone("core", "root", (0, 0, 0))
    sphere(g, "core", SUN_R, 7, "sun_core", dens=2)
    g.bone("lt_shell", "root", (0, 0, 0))
    sphere(g, "lt_shell", SHELL_R, 7, "g_shell", dens=1)
    ray = a.fixed("g_ray", 0, 0, 64, 64)
    for k, tilt in enumerate(((0, 0, 0), (90, 0, 0), (0, 90, 0))):
        ring, spin = f"lt_ring{k}", f"lt_spin{k}"
        g.bone(ring, "root", (0, 0, 0), tilt if any(tilt) else None)
        g.bone(spin, ring, (0, 0, 0))
        for i in range(CORONA):
            name = f"lt_c{k}_{i}"
            g.bone(name, spin, (0, 0, 0), (0, 0, 360 * i / CORONA + 22.5 * k))
            ln = 15.0 if i % 2 else 10.0
            g.box(name, (-1.4, SUN_R - 1.0, -0.05 + 0.02 * k), (2.8, ln, 0.1), None, faces={"north": ray, "south": ray})
    return g


def laser_geo(a):
    g = Geo("geometry.truepiece.laser", a, bounds=(24, 24), offset=(0, 0, 0))
    g.bone("root", None, (0, 0, 0))
    g.bone("beam", "root", (0, 0, 0))
    g.box("beam", (-0.3, -0.3, -16), (0.6, 0.6, 16), "core", dens=1)
    g.bone("lt_beam", "beam", (0, 0, 0))
    for k, (w, tile) in enumerate(((1.1, "g_beam"), (2.2, "g_beam2"))):
        top, side = a.fixed(tile, 0, 0, 64, 64), a.fixed(tile + "_v", 0, 0, 64, 64)
        g.box("lt_beam", (-w, -w, -16), (2 * w, 2 * w, 16), None,
              faces={"east": side, "west": side, "up": top, "down": top})
    return g


def glow_bones(*geos):
    out = []
    for g in geos:
        for b in g.bones:
            if b["name"].startswith("lt_") and b["name"] not in out:
                out.append(b["name"])
    return sorted(out)


def render_controllers(names):
    hide = [{"*": True}] + [{n: False} for n in names]
    show = [{"*": False}] + [{n: True} for n in names]
    wjson(RP / "render_controllers" / "light.render_controllers.json", {"format_version": "1.10.0", "render_controllers": {
        RC_MAIN: {"geometry": "Geometry.default", "materials": [{"*": "Material.default"}], "textures": ["Texture.default"],
                  "ignore_lighting": True, "part_visibility": hide},
        RC_GLOW: {"geometry": "Geometry.default", "materials": [{"*": "Material.glow"}], "textures": ["Texture.default"],
                  "ignore_lighting": True, "part_visibility": show}}})


def flicker():
    out = {}
    for i in range(len(CARDS)):
        out[f"hc{i}"] = {"rotation": [f"math.sin(q.life_time * {140 + 19 * i} + {i * 50}) * 2", "0",
                                      f"math.sin(q.life_time * {190 + 23 * i} + {i * 70}) * 3"],
                         "scale": ["1", f"1 + math.sin(q.life_time * {330 + 41 * i} + {i * 90}) * 0.08", "1"]}
    for i in range(len(SIDE_CARDS)):
        out[f"hs{i}"] = {"rotation": [f"math.sin(q.life_time * {160 + 29 * i} + {i * 80}) * 3", "0", "0"],
                         "scale": ["1", f"1 + math.sin(q.life_time * {360 + 37 * i} + {i * 60}) * 0.1", "1"]}
    out["lt_eyes"] = {"scale": ["1", "1 + math.sin(q.life_time * 400) * 0.06", "1"]}
    return out


def sway():
    sp = "q.modified_move_speed"
    t = "q.life_time"
    out = {"lt_emblem": {"scale": f"0.92 + math.sin({t} * 300) * 0.1"},
           "lt_aureole": {"rotation": ["0", "0", f"{t} * 24"], "scale": f"1 + math.sin({t} * 200) * 0.04"},
           "lt_blade": {"scale": [f"1 + math.sin({t} * 900) * 0.12", f"1 + math.sin({t} * 700 + 40) * 0.07", "1"]},
           "lt_guard": {"scale": f"0.94 + math.sin({t} * 520) * 0.08"},
           "cl_f": {"rotation": [f"-{sp} * 34 + math.sin({t} * 170) * 3", "0", f"math.sin({t} * 130) * 2"]},
           "cl_b0": {"rotation": [f"{sp} * 38 + math.sin({t} * 150) * 4", "0", "0"]},
           "cl_b1": {"rotation": [f"{sp} * 22 + math.sin({t} * 150 - 60) * 7", "0", "0"]}}
    for side, k in (("r", 1), ("l", -1)):
        out[f"cl_{side}0"] = {"rotation": ["0", f"{k} * (math.sin({t} * 140) * 8 + {sp} * 18)", f"{k} * math.sin({t} * 115 + 30) * 6"]}
        out[f"cl_{side}1"] = {"rotation": ["0", f"{k} * (math.sin({t} * 140 - 55) * 12 + {sp} * 10)",
                                           f"{k} * math.sin({t} * 115 - 25) * 10"]}
    return out


def gear_animations():
    t = "q.life_time"
    orb = {"orb": {"scale": f"1 + math.sin({t} * 720) * 0.05"},
           "core": {"rotation": [f"{t} * 70", f"{t} * 110", "0"]},
           "lt_orb": {"rotation": [f"{t} * 90", f"-{t} * 140", "0"], "scale": f"1 + math.sin({t} * 540) * 0.06"},
           "lt_halo": {"scale": f"0.9 + math.sin({t} * 480) * 0.1"},
           "lt_spin": {"rotation": ["0", f"{t} * 400", "0"]}}
    return {"animation.truepiece.light.head": {"loop": True, "bones": flicker()},
            "animation.truepiece.light.body": {"loop": True, "bones": sway()},
            "animation.truepiece.light.orb": {"loop": True, "bones": orb},
            "animation.truepiece.light.head_fp": {"loop": True, "bones": {"head": {"scale": 0}}},
            "animation.truepiece.light.body_fp": {"loop": True, "bones": {"body": {"scale": 0}, "rightLeg": {"scale": 0},
                                                                          "leftLeg": {"scale": 0}}},
            "animation.truepiece.light.orb_fp": {"loop": True, "bones": {"body": {"scale": 0}}}}


TEX = "pika_light"
ITEMS = (("pika_light_head", light_head, "animation.truepiece.light.head", "animation.truepiece.light.head_fp"),
         ("pika_light_body", light_body, "animation.truepiece.light.body", "animation.truepiece.light.body_fp"),
         ("pika_orb", light_orb, "animation.truepiece.light.orb", "animation.truepiece.light.orb_fp"))


def gear_files():
    a = light_atlas()
    geos = []
    for item, build, anim, fp in ITEMS:
        g = build(a)
        geos.append(g)
        wjson(RP / "models" / "entity" / f"{g.ident.split('.')[-1]}.geo.json", g.json(), compact=True)
        desc = {"identifier": f"truepiece:{item}",
                "materials": {"default": "entity_alphatest", "glow": GLOW_MAT},
                "textures": {"default": f"textures/models/armor/truepiece/{TEX}"},
                "geometry": {"default": g.ident},
                "animations": {"sway": anim, "fp": fp},
                "scripts": {"animate": ["sway", {"fp": "c.is_first_person"}]},
                "render_controllers": [RC_MAIN, RC_GLOW]}
        wjson(RP / "attachables" / f"{item}.json", {"format_version": "1.10.0", "minecraft:attachable": {"description": desc}})
    save(a.img, RP / "textures" / "models" / "armor" / "truepiece" / f"{TEX}.png")
    return geos


def client(ident, geo, anims, scripts):
    wjson(RP / "entity" / f"{ident}.entity.json", {"format_version": "1.10.0", "minecraft:client_entity": {"description": {
        "identifier": f"truepiece:{ident}",
        "materials": {"default": "entity_alphatest", "glow": GLOW_MAT},
        "textures": {"default": "textures/entity/truepiece/pika_fx"},
        "geometry": {"default": geo},
        "animations": anims,
        "scripts": scripts,
        "render_controllers": [RC_MAIN, RC_GLOW]}}})


def fx_files():
    a = fx_atlas()
    sun, laser = sun_geo(a), laser_geo(a)
    wjson(RP / "models" / "entity" / "sun.geo.json", sun.json(), compact=True)
    wjson(RP / "models" / "entity" / "laser.geo.json", laser.json(), compact=True)
    save(a.img, RP / "textures" / "entity" / "truepiece" / "pika_fx.png")
    GN.fx_entity("sun", {})
    GN.fx_entity("laser", {"truepiece:pitch": {"type": "float", "range": [-90.0, 90.0], "default": 0.0, "client_sync": True},
                           "truepiece:len": {"type": "float", "range": [0.5, 64.0], "default": 8.0, "client_sync": True}})
    client("sun", "geometry.truepiece.sun", {"blaze": "animation.truepiece.sun.blaze"},
           {"scale": "q.property('truepiece:size')", "animate": ["blaze"]})
    client("laser", "geometry.truepiece.laser", {"fire": "animation.truepiece.laser.fire"},
           {"scale": "q.property('truepiece:size')", "animate": ["fire"]})
    grow = "math.min(1, q.life_time * 3.2)"
    sun_bones = {"root": {"scale": f"{grow} * (1 + math.sin(q.life_time * 500) * 0.04)"},
                 "core": {"rotation": ["q.life_time * 40", "q.life_time * 70", "0"]},
                 "lt_shell": {"rotation": ["0", "-q.life_time * 50", "q.life_time * 30"],
                              "scale": "1 + math.sin(q.life_time * 260) * 0.08"},
                 "lt_spin0": {"rotation": ["0", "0", "q.life_time * 90"]},
                 "lt_spin1": {"rotation": ["0", "0", "-q.life_time * 70"]},
                 "lt_spin2": {"rotation": ["0", "0", "q.life_time * 80"]}}
    for k in range(3):
        for i in range(CORONA):
            sun_bones[f"lt_c{k}_{i}"] = {"scale": ["1", f"0.7 + {grow} * 0.4 + math.sin(q.life_time * {300 + 23 * i} + {k * 60 + i * 40}) * 0.18", "1"]}
    fade = "math.max(0, 1 - q.life_time * 2.6)"
    return [sun, laser], {
        "animation.truepiece.sun.blaze": {"loop": True, "bones": sun_bones},
        "animation.truepiece.laser.fire": {"loop": True, "bones": {
            "root": {"rotation": ["q.property('truepiece:pitch')", "0", "0"]},
            "beam": {"scale": [f"{fade} * (1 + math.sin(q.life_time * 2200) * 0.12)",
                               f"{fade} * (1 + math.cos(q.life_time * 1900) * 0.12)",
                               "q.property('truepiece:len') / q.property('truepiece:size')"]}}},
    }


def main():
    anims = {}
    geos = gear_files()
    anims.update(gear_animations())
    fx_geos, fx_anims = fx_files()
    anims.update(fx_anims)
    render_controllers(glow_bones(*geos, *fx_geos))
    wjson(RP / "animations" / "pika.animation.json", {"format_version": "1.10.0", "animations": anims})
    print("pika models written")


if __name__ == "__main__":
    main()
