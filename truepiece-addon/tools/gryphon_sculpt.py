import math

import numpy as np

import tp_sculpt as TS
from fruit_model import GRIP_Y

Y = GRIP_Y
L = 17.6
BASE = 4.0
W0, W1 = 1.62, 1.3
T0, T1 = 0.5, 0.34
SORI = 2.1
TIP = 3.4
SEGS = 9
K = 1 / 8
BLADE_DENS = 9
FINE = 1.15

GOLD = {"line": (66, 34, 10), "deep": (126, 74, 22), "shade": (184, 122, 38), "base": (232, 178, 66), "light": (255, 228, 138)}
RUBY = {"line": (50, 2, 14), "deep": (104, 6, 26), "shade": (166, 14, 38), "base": (226, 34, 54), "light": (255, 150, 140)}
BLACK = {"line": (10, 8, 14), "deep": (20, 18, 26), "shade": (32, 29, 40), "base": (47, 43, 57), "light": (84, 78, 98)}
WINE = {"line": (22, 6, 12), "deep": (48, 12, 22), "shade": (72, 18, 32), "base": (100, 28, 44), "light": (142, 52, 66)}


def centre(s):
    return SORI * (s / L) ** 2


def lean(s):
    return math.degrees(math.atan(SORI * 2 * s / L ** 2))


def width(s):
    return W0 + (W1 - W0) * s / L


def thick(s):
    return T0 + (T1 - T0) * s / L


def silhouette(s):
    k = np.clip((s - (L - TIP)) / TIP, 0, 1)
    return 0.98 * k ** 1.9, 1.0 - 0.10 * np.sin(np.clip((k - 0.35) / 0.65, 0, 1) * math.pi) - 0.05 * k


def steel(u, s, rnd):
    c = np.zeros((len(u), 3))
    edge, ridge = 0.13 + 0.012 * np.sin(s * 2.3), 0.44
    up = np.clip(s / L, 0, 1)[:, None]
    bevel = TS.lerp((226, 232, 242), (184, 193, 209), np.clip((u - edge) / (ridge - edge), 0, 1))
    flat = TS.lerp((150, 159, 178), (126, 134, 155), np.clip((u - ridge) / 0.2, 0, 1))
    c[:] = np.where((u < ridge)[:, None], bevel, flat)
    c = np.where((u < edge)[:, None], np.array((252, 253, 255.0)), c)
    c = np.where((np.abs(u - edge) < 0.03)[:, None], np.array((205, 214, 230.0)), c)
    c = np.where((np.abs(u - ridge) < 0.035)[:, None], np.array((240, 244, 252.0)), c)
    gleam = np.clip(np.sin(s * 0.62 - u * 2.4 + 0.6), 0, 1) ** 10
    c = c + (255 - c) * (gleam * 0.45)[:, None]
    run = (s > 0.6) & (s < L * 0.66)
    groove = run & (u > 0.64) & (u < 0.88)
    c = np.where(groove[:, None], TS.lerp((58, 50, 68), (88, 82, 104), np.clip((u - 0.64) / 0.24, 0, 1)), c)
    c = np.where((run & (np.abs(u - 0.65) < 0.028))[:, None], np.array((214, 222, 236.0)), c)
    vein = groove & (np.abs(u - 0.76 - 0.03 * np.sin(s * 2.1)) < 0.05)
    c = np.where(vein[:, None], TS.lerp((190, 24, 44), (120, 10, 32), np.clip(s / (L * 0.66), 0, 1)), c)
    c = np.where((u > 0.92)[:, None], np.array((104, 111, 131.0)), c)
    quill = (s > 0.5) & (s < 5.6)
    mid = 0.36 + 0.02 * s
    barb = quill & (np.abs(u - mid) < 0.2 * np.clip(1 - np.abs(s - 2.6) / 3.1, 0, 1)) & (np.mod(s * 2.6 - np.abs(u - mid) * 5.5, 1) < 0.42)
    c = np.where(barb[:, None], TS.lerp((250, 216, 120), (206, 148, 52), np.clip(np.abs(u - mid) / 0.2, 0, 1)), c)
    c = np.where((quill & (np.abs(u - mid) < 0.03))[:, None], np.array((255, 236, 164.0)), c)
    return c * (1 + (rnd - 0.5) * 0.045)[:, None] * (0.97 + 0.03 * up)


def blade_paint(zc, w, s0, y0, cut=False):
    def f(t):
        s = t.P[:, 1] - y0 + s0
        u = np.clip((t.P[:, 2] - (zc - w / 2)) / w, 0, 1)
        c = steel(u, s, TS.grain(t.P, 0.11, 7))
        c = np.where((t.F == TS.INDEX["north"])[:, None], np.array((250, 252, 255.0)), c)
        c = np.where((t.F == TS.INDEX["south"])[:, None], np.array((112, 119, 140.0)) * (0.95 + 0.1 * (np.mod(s * 1.4, 1) < 0.5))[:, None], c)
        a = np.full(len(c), 255.0)
        if cut:
            lo, hi = silhouette(s)
            side = (t.F == TS.INDEX["east"]) | (t.F == TS.INDEX["west"])
            a = np.where(side & ((u < lo) | (u > hi)), 0, a)
            a = np.where((t.F == TS.INDEX["north"]) & (lo > u + 0.05), 0, a)
            a = np.where((t.F == TS.INDEX["south"]) & (hi < u - 0.04), 0, a)
            a = np.where((t.F == TS.INDEX["up"]) | (t.F == TS.INDEX["down"]), 0, a)
        return np.concatenate([c, a[:, None]], 1)
    return f


LAYERS = ((1.0, 0.0, 0.3), (0.62, 0.24, 0.66), (0.42, 0.55, 1.0))


def blade(g, bone):
    body = L - TIP
    cuts = [body * i / SEGS for i in range(SEGS + 1)] + [body + TIP * f for f in (0.3, 0.56, 0.8, 1.0)]
    for i, (s0, s1) in enumerate(zip(cuts, cuts[1:])):
        sm = (s0 + s1) / 2
        w, t, zc = width(sm), thick(sm), centre(sm)
        rot, piv = (-lean(sm), 0, 0), (0, Y + BASE + sm, zc)
        ov = 0.07
        y0 = Y + BASE + s0 - ov
        paint = blade_paint(zc, w, s0 - ov, y0, s0 >= body - 1e-6)
        for j, (frac, start, fat) in enumerate(LAYERS):
            tt, e = t * fat + 0.075 * (i % 2), 0.026 * j
            z0, z1 = zc - w / 2 + w * start + 0.026 * (i % 2), zc - w / 2 + w * (start + frac) - 0.026 * (i % 2)
            g.box(bone, (-tt / 2, y0 + e, z0), (tt, s1 - s0 + 2 * ov - 2 * e, z1 - z0), paint, rot=rot, pivot=piv, dens=BLADE_DENS)


def metal(pal, step=0.9, seed=3):
    base = TS.plain(pal, rough=0.06, top=0.82, side=0.55, low=0.2)

    def f(t):
        c = base(t)
        glint = np.clip(np.sin((t.P[:, 1] * 0.7 + t.P[:, 2] * 0.5 + t.P[:, 0] * 0.3) * step + seed), 0, 1) ** 8
        return c + (TS.col(pal["light"]) - c) * (glint * 0.55)[:, None]
    return f


def feather_paint(length, w, root, tone):
    def f(t):
        y = (t.P[:, 1] - root[1]) / length
        z = (t.P[:, 2] - root[2]) / w * 2
        k = 0.44 + tone * 2 - 0.1 * np.abs(z) + 0.42 * np.clip(y, 0, 1)
        barb = (np.mod(y * length * 0.3 - np.abs(z) * 0.8, 1) < 0.24) & (np.abs(z) > 0.2)
        c = TS.tones(GOLD, k)
        c = np.where(barb[:, None], c * 0.86, c)
        c = np.where(((np.abs(z) < 0.18) & (y < 0.9))[:, None], TS.lerp(GOLD["deep"], GOLD["shade"], np.clip(y, 0, 1)), c)
        rim = (np.abs(z) > 0.76) | (y < 0.02)
        c = np.where(rim[:, None], TS.lerp(GOLD["line"], GOLD["deep"], np.full(len(c), 0.45)), c)
        thin = (t.F != TS.INDEX["east"]) & (t.F != TS.INDEX["west"])
        c = np.where(thin[:, None], TS.lerp(GOLD["shade"], GOLD["base"], np.clip(y, 0, 1)), c)
        return c * (1 + (TS.grain(t.P) - 0.5) * 0.05)[:, None]
    return f


def wing(h, side, feathers):
    for k, (z, y, turn, length, w, fat) in enumerate(feathers):
        root = (0.0, y, side * z)
        paint = feather_paint(length, w, root, 0.07 - 0.07 * (k % 2))
        for lo, hi, ww in ((-1.6, 0.6, 1.0), (0.55, 0.84, 0.78), (0.8, 1.0, 0.42)):
            y0 = lo if lo < 0 else lo * length
            thin = fat * (1 if ww == 1.0 else 0.92 if ww > 0.6 else 0.84)
            h.box("hilt", (-thin / 2, y + y0, root[2] - w * ww / 2), (thin, hi * length - y0, w * ww), paint, rot=(-side * turn, 0, 0), pivot=root, dens=FINE, keep=True)


def limb(h, side, pts):
    paint = metal(GOLD, 0.45, 1)
    for i, ((y0, z0, f0), (y1, z1, _)) in enumerate(zip(pts, pts[1:])):
        d = math.hypot(y1 - y0, z1 - z0)
        mid = (0, (y0 + y1) / 2, side * (z0 + z1) / 2)
        turn = math.degrees(math.atan2(z1 - z0, y1 - y0))
        h.box("hilt", (-f0 / 2, mid[1] - d / 2 - 0.5, mid[2] - f0 * 0.42), (f0, d + 1.0, f0 * 0.84), paint, rot=(-side * turn, 0, 0), pivot=mid, dens=FINE, keep=True)


def bow(h):
    pts = []
    n = 9
    for i in range(n + 1):
        a = i / n
        z = -13.0 - 11.0 * math.sin(math.pi * (0.2 + 0.8 * a) ** 0.92) * (1 - 0.18 * a)
        pts.append((19.5 - 56.0 * a, z + 5.5 * a ** 3))
    paint = metal(GOLD, 0.5)
    for i, ((y0, z0), (y1, z1)) in enumerate(zip(pts, pts[1:])):
        d = math.hypot(y1 - y0, z1 - z0)
        turn = math.degrees(math.atan2(z1 - z0, y1 - y0))
        fat = 4.6 - 1.2 * abs(i / (n - 1) - 0.5) * 2 + 0.05 * i
        mid = (0, (y0 + y1) / 2, (z0 + z1) / 2)
        h.box("hilt", (-fat / 2, mid[1] - d / 2 - 0.45, mid[2] - 1.15 - 0.03 * (i % 2)), (fat, d + 0.9, 2.3 + 0.06 * (i % 2)), paint, rot=(-turn if turn < 90 else 180 - turn, 0, 0),
              pivot=mid, dens=FINE, keep=True)


def grip_paint(t):
    y, x, z = t.P[:, 1], t.P[:, 0], t.P[:, 2]
    a = np.arctan2(z * 0.72, x)
    turn = np.mod(y / 5.2 + a / (2 * math.pi), 1)
    c = TS.tones(BLACK, 0.5 + 0.3 * np.sin(turn * 2 * math.pi) + 0.1 * (TS.noise(t.P, 1.4, 4) - 0.5))
    wire = turn < 0.15
    c = np.where(wire[:, None], TS.tones(GOLD, 0.74 - 2.6 * np.abs(turn - 0.07)), c)
    c = np.where(((turn >= 0.15) & (turn < 0.21))[:, None], TS.col(BLACK["line"]), c)
    seam = (turn > 0.5) & (turn < 0.58)
    c = np.where(seam[:, None], TS.col(WINE["base"]), c)
    return c * (1 + (TS.grain(t.P) - 0.5) * 0.08)[:, None]


def ruby_paint(t):
    k = 0.5 + 0.05 * (t.P[:, 1] - 21.5) - 0.05 * t.P[:, 2]
    c = TS.tones(RUBY, k)
    spark = (np.abs(t.P[:, 1] - 23.4) < 0.9) & (np.abs(t.P[:, 2] + 1.6) < 0.9)
    return np.where(spark[:, None], np.array((255, 236, 226.0)), c)


def head_paint(t):
    B = head_blobs()
    base = TS.toon(B, GOLD, line=0.3, soft=1.2, rough=0.05)(t)
    x, y, z = t.P.T
    scale = np.mod((y + 0.5 * np.abs(x)) * 0.36 + (np.mod(np.floor(z * 0.4), 2)) * 0.5, 1) < 0.16
    neck = (y > -41) & (z > -3.5)
    c = np.where((scale & neck)[:, None], TS.lerp(base, TS.col(GOLD["deep"]), np.full(len(base), 0.6)), base)
    beak = z < -7.4
    c = np.where(beak[:, None], TS.lerp(TS.col(BLACK["deep"]), TS.col(GOLD["light"]), np.clip((y + 45.2) / 4.6, 0, 1)), c)
    side = np.abs(x) > 2.4
    eye = side & (np.abs(y + 41.2) < 1.15) & (np.abs(z + 4.9) < 1.5)
    c = np.where(eye[:, None], TS.col(RUBY["base"]), c)
    c = np.where((eye & (np.abs(z + 5.3) < 0.55) & (y > -41.3))[:, None], np.array((255, 214, 196.0)), c)
    brow = side & (np.abs(y + 39.4 - 0.3 * (z + 5)) < 0.62) & (z > -8) & (z < -1.8)
    return np.where(brow[:, None], TS.col(GOLD["line"]), c)


def head_blobs():
    B = TS.Blob
    return [B((0, -38, 0.6), (4.7, 5.2, 5.6), tag="skull"), B((0, -42, -1.6), (4.3, 4.8, 6.0), (12, 0, 0), tag="face"),
            B((0, -41.0, -7.0), (2.2, 2.0, 4.6), (16, 0, 0), tag="beak"), B((0, -43.8, -10.4), (1.3, 3.0, 1.35), (-26, 0, 0), tag="hook"),
            B((0, -45.4, -4.4), (1.9, 1.2, 3.6), (8, 0, 0), tag="jaw"), B((2.6, -38.7, -4.6), (1.5, 1.2, 3.0), (14, 18, 0), tag="brow"),
            B((-2.6, -38.7, -4.6), (1.5, 1.2, 3.0), (14, -18, 0), tag="brow2")]


def hilt():
    h = TS.Model("hilt", dens=FINE)
    h.probe = 0.12
    h.bone("hilt")
    B = TS.Blob
    n = 7
    for i in range(n):
        y0, y1 = -33 + 49.0 * i / n, -33 + 49.0 * (i + 1) / n
        mid = (y0 + y1) / 2
        z = 1.1 * math.sin((mid + 33) / 49 * math.pi)
        swell = 1 + 0.1 * math.sin((mid + 33) / 49 * math.pi * 1.0)
        e = 0.05 * i
        h.box("hilt", (-3.5 * swell, y0 - 0.25, z - 5.3 * swell + e), (7.0 * swell, y1 - y0 + 0.5, 10.6 * swell - e), grip_paint, dens=FINE, keep=True)
        h.box("hilt", (-4.3 * swell, y0 - 0.21, z - 3.6 * swell + e), (8.6 * swell, y1 - y0 + 0.42, 7.2 * swell - e), grip_paint, dens=FINE, keep=True)
    gold = metal(GOLD)
    for y0, tall, wx, wz in ((-35.6, 3.4, 9.6, 12.4), (14.6, 2.6, 9.8, 13.0)):
        h.box("hilt", (-wx / 2, y0, -wz / 2 + 0.2), (wx, tall, wz), gold, dens=FINE, keep=True)
        h.box("hilt", (-wx / 2 - 0.7, y0 + 0.8, -wz / 2 + 1.1), (wx + 1.4, tall - 1.6, wz - 1.8), gold, dens=FINE, keep=True)
    h.loft("hilt", head_blobs(), -48.5, -32.4, head_paint, step=1.1, cost=0.8, most=4, dens=1.6, phase=0.045)
    for k, (z, top, ln) in enumerate(((3.6, -36.5, 5.2), (5.0, -39.4, 4.6), (5.4, -42.2, 3.8))):
        h.box("hilt", (-1.3 + 0.12 * k, top - ln, z), (2.6 - 0.24 * k, ln, 2.6), gold, rot=(26 + 9 * k, 0, 0), pivot=(0, top, z), dens=FINE, keep=True)
    boss = [B((0, 21.6, 0), (7.0, 6.2, 8.6), tag="boss"), B((0, 26.4, 0), (4.6, 4.2, 6.8), tag="neck")]
    h.loft("hilt", boss, 15.6, 30.2, TS.toon(boss, GOLD, line=0.3, soft=1.0, rough=0.05), step=1.5, cost=1.2, most=3, dens=FINE, phase=0.105)
    ring = metal(BLACK)
    for sx in (-1, 1):
        x = 6.1 if sx > 0 else -8.2
        h.box("hilt", (x, 17.4, -4.4), (2.1, 8.4, 8.8), ring, dens=FINE, keep=True)
        h.box("hilt", (x + 0.13, 16.3, -3.2), (1.84, 10.6, 6.4), ring, dens=FINE, keep=True)
        x = 7.6 if sx > 0 else -9.2
        h.box("hilt", (x, 18.5, -3.2), (1.6, 6.2, 6.4), ruby_paint, dens=2.0, keep=True)
        x = 8.7 if sx > 0 else -9.7
        h.box("hilt", (x, 19.7, -2.1), (1.0, 3.8, 4.2), ruby_paint, dens=2.0, keep=True)
    limb(h, -1, ((21.0, 5.0, 7.4), (20.4, 11.5, 6.6), (21.6, 17.0, 5.7), (24.6, 21.6, 4.8), (28.6, 24.4, 3.9)))
    limb(h, 1, ((21.0, 5.0, 7.5), (19.6, 12.0, 6.7), (20.2, 18.5, 5.8), (22.9, 24.2, 4.9), (27.2, 28.2, 4.0)))
    wing(h, -1, ((8.8, 21.4, 5, 11.6, 5.6, 5.6), (12.3, 21.2, 13, 14.6, 5.8, 5.1), (15.8, 22.0, 23, 17.4, 5.8, 4.6), (19.0, 23.6, 34, 19.0, 5.6, 4.1), (21.8, 26.0, 46, 18.0, 5.2, 3.6)))
    wing(h, 1, ((9.0, 20.8, 6, 12.4, 5.8, 5.7), (13.0, 20.4, 15, 16.2, 6.2, 5.2), (17.2, 20.8, 26, 19.8, 6.2, 4.7), (21.2, 22.4, 38, 22.0, 6.0, 4.2), (24.8, 25.0, 51, 21.0, 5.6, 3.7)))
    collar = metal(GOLD, 0.6, 5)
    h.box("hilt", (-2.7, 28.4, -7.2), (5.4, 6.2, 14.4), collar, dens=FINE, keep=True)
    h.box("hilt", (-2.45, 34.0, -6.9), (4.9, 2.2, 13.6), ring, dens=FINE, keep=True)
    bow(h)
    return h


SAYA_AT = (5.55, 12.6, -2.9)
SAYA_TILT = -40.0
SAYA_LEN = 18.6


def saya_paint(z0, x0):
    def f(t):
        d = (t.P[:, 2] - z0)
        y = t.P[:, 1] - SAYA_AT[1]
        k = 0.44 + 0.32 * np.clip(np.sin((y + 0.9) * 1.9), 0, 1) - 0.12 * (t.F == TS.INDEX["down"]) + 0.22 * (t.F == TS.INDEX["up"])
        c = TS.tones(BLACK, k + 0.08 * (TS.noise(t.P, 0.5, 4) - 0.5))
        side = (t.F == TS.INDEX["east"]) | (t.F == TS.INDEX["west"])
        lane = np.abs(y - 0.02 * d) < 0.09
        c = np.where((side & lane)[:, None], TS.col(GOLD["base"]), c)
        dia = side & (d > 3.4) & (d < 13.4) & (np.abs(np.mod(d, 2.5) - 1.25) / 0.72 + np.abs(y) / 0.46 < 1)
        c = np.where(dia[:, None], TS.lerp(RUBY["base"], RUBY["deep"], np.clip((0.3 - y), 0, 1)), c)
        ring = side & (d > 3.4) & (d < 13.4) & (np.abs(np.abs(np.mod(d, 2.5) - 1.25) / 0.72 + np.abs(y) / 0.46 - 1.12) < 0.13)
        c = np.where(ring[:, None], TS.col(GOLD["light"]), c)
        return c * (1 + (TS.grain(t.P, 0.12) - 0.5) * 0.06)[:, None]
    return f


def saya(g, bone):
    x, y, z = SAYA_AT
    segs = 7
    tx, ty = 0.98, 1.78
    bend = lambda d: 1.5 * (d / SAYA_LEN) ** 2
    paint = saya_paint(z, x)
    for k in range(segs):
        d0, d1 = SAYA_LEN * k / segs, SAYA_LEN * (k + 1) / segs
        dm = (d0 + d1) / 2
        turn = math.degrees(math.atan(1.5 * 2 * dm / SAYA_LEN ** 2))
        thin = 1 - 0.018 * k
        g.box(bone, (x - tx * thin / 2, y - ty * thin / 2 + bend(dm), z + d0 - 0.06), (tx * thin, ty * thin, d1 - d0 + 0.12), paint, rot=(turn, 0, 0),
              pivot=(x, y + bend(dm), z + dm), dens=BLADE_DENS)
    gold = metal(GOLD, 2.4, 2)
    fit = lambda d, long, fat, tall: g.box(bone, (x - fat / 2, y - tall / 2 + bend(d), z + d - long / 2), (fat, tall, long), gold,
                                           rot=(math.degrees(math.atan(3.0 * d / SAYA_LEN ** 2)), 0, 0), pivot=(x, y + bend(d), z + d), dens=BLADE_DENS, keep=True)
    for d, long, fat, tall in ((0.35, 1.5, 1.2, 2.02), (0.0, 0.34, 1.34, 2.2), (2.6, 0.62, 1.16, 1.98), (14.2, 0.5, 1.1, 1.9), (17.2, 3.0, 1.12, 1.86), (18.5, 0.9, 0.84, 1.36)):
        fit(d, long, fat, tall)
    for d in (0.9, 2.6):
        g.box(bone, (x - 0.86, y + 0.86 + bend(d), z + d - 0.32), (1.0, 0.5, 0.64), gold, dens=BLADE_DENS, keep=True)
    wine = TS.plain(WINE, rough=0.1)
    g.box(bone, (x - 0.62, y + 1.2, z - 0.1), (0.42, 0.72, 3.9), wine, rot=(8, 0, 0), pivot=(x, y + 1.2, z), dens=BLADE_DENS, keep=True)
    for k, (dz, ln, tilt) in enumerate(((1.0, 3.4, 40), (1.6, 2.9, 40))):
        g.box(bone, (x + 0.5 + 0.13 * k, y - 1.0 - ln, z + dz), (0.24, ln, 0.6), wine, rot=(tilt + 6 * k, 0, 4), pivot=(x + 0.6, y - 0.9, z + dz), dens=BLADE_DENS, keep=True)


def sword(g, bone):
    part = hilt()
    g.probe = 0.02
    g.stamp(part, (0, Y, 0), K, {"hilt": bone})
    blade(g, bone)


def built():
    g = TS.Model("geometry.truepiece.sword_gryphon", dens=BLADE_DENS, bounds=(6, 6), offset=(0, 1, 0))
    g.bone("item", None, (0, 24, 0))
    g.by["item"]["binding"] = "q.item_slot_to_bone_name(c.item_slot)"
    g.bone("sword", "item", (0, Y, 0))
    sword(g, "sword")
    g.bone("body", None, (0, 24, 0))
    g.bone("saya", "body", SAYA_AT, (SAYA_TILT, 0, 0))
    saya(g, "saya")
    sheet = TS.Sheet(((256, 256), (512, 256), (512, 512))).add(g).bake()
    return sheet, g
