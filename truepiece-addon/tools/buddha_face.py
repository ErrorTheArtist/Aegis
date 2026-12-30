import math

import numpy as np

import tp_form as TF
from tp_form import bump, disc, put, strokes
from tp_sculpt import col, ease, lerp, noise, rot_matrix, tones

GOLD = {"light": (255, 246, 120), "base": (255, 230, 40), "shade": (232, 190, 22), "deep": (160, 124, 10), "line": (58, 50, 4)}
PALE = {"light": (255, 255, 220), "base": (255, 249, 156), "shade": (248, 224, 84), "deep": (206, 166, 24), "line": (120, 96, 8)}
OLIVE = {"light": (104, 92, 14), "base": (68, 60, 5), "shade": (56, 49, 3), "deep": (42, 37, 2), "line": (26, 22, 0)}
INK = (32, 27, 0)
STEEL = ((255, 255, 246), (214, 210, 184), (96, 88, 60))
EYE = (7.4, 109.4)
SLANT = math.radians(20)
WIDTH = ((90.0, 6.6), (92.0, 9.2), (94.5, 11.8), (98.0, 14.4), (102.0, 16.4), (107.0, 17.6), (120.0, 17.9), (124.0, 17.6), (131.0, 17.2))
MOUTH = (102.4, -0.010, 96.2, 0.004, 9.4)
FLOOR = 90.75


def width(y):
    ys, ws = zip(*WIDTH)
    return np.interp(np.asarray(y), ys, ws)


def lips(a):
    u, ku, l, kl, _ = MOUTH
    return u + ku * a ** 2, l + kl * a ** 2


def slanted(x, y):
    a, b = np.abs(x) - EYE[0], y - EYE[1]
    return (a * math.cos(SLANT) + b * math.sin(SLANT)) / 4.5, b * math.cos(SLANT) - a * math.sin(SLANT)


def ridge(a):
    return 112.2 + 0.42 * (a - 2.4) - 0.012 * np.maximum(a - 8, 0) ** 2


def height(x, y):
    a = np.abs(x)
    h = 19.0 + 3.0 * (1 - np.clip(a / 18.2, 0, 1) ** 2.4)
    h = h - 0.10 * np.maximum(y - 118, 0) ** 1.3 - 0.10 * np.maximum(100 - y, 0) * np.clip(a / 11, 0, 1)
    h = h + 2.1 * bump(a, y, 11.2, 105.0, 3.6, 2.6) - 1.0 * bump(a, y, 13.2, 99.0, 2.8, 3.4)
    out = np.where((np.abs(y - ridge(a)) < 1.9) & (a > 0.6) & (a < 15.0), h + 2.9 - 1.0 * (a / 15) ** 2, h)
    u, v = slanted(x, y)
    out = np.where((np.abs(u) < 1.12) & (v < 1.9) & (v > -2.5), 19.5, out)
    up, low = lips(a)
    half = MOUTH[4]
    out = np.where((y >= up) & (y < up + 1.7) & (a < half - 0.6), np.maximum(out, 23.1 - 0.02 * a ** 2), out)
    out = np.where((y <= low) & (y > low - 1.6) & (a < half - 1.4), np.maximum(out, 23.0 - 0.02 * a ** 2), out)
    out = np.where((y < up) & (y > low) & (a < half), 21.4 - 0.014 * a ** 2, out)
    chin = low - 1.8
    out = np.where((y <= chin) & (a < 6.4), np.maximum(out, 23.4 - 0.05 * a ** 2 - 0.12 * np.maximum(chin - 1.8 - y, 0) ** 1.4), out)
    nose = a < 1.7 + 1.9 * ease((107.0 - y) / 2.2)
    return np.where(nose & (y > 103.6) & (y < 111.4), 22.6 + 0.46 * (111.4 - y) - 0.8 * np.maximum(105.0 - y, 0), out)


HAIR = (((-2.2, 133, 3.4), (-0.6, 122, 3.2), (1.6, 117.6, 1.7), (3.4, 114.4, 0.05)), ((-7.6, 133, 3.4), (-9.0, 123, 3.0), (-11.0, 118.6, 1.6), (-10.4, 114.8, 0.05)),
        ((3.8, 133, 3.2), (5.6, 123, 2.7), (7.4, 119.6, 1.3), (6.8, 116.4, 0.05)), ((9.6, 133, 3.2), (11.6, 123, 2.9), (13.6, 118.4, 1.5), (13.4, 113.6, 0.05)),
        ((-12.4, 133, 3.2), (-14.6, 122, 2.8), (-15.8, 115.6, 1.6), (-15.4, 110.8, 0.05)), ((14.0, 133, 3.2), (16.4, 120, 2.4), (16.8, 112.0, 1.4), (16.0, 107.4, 0.05)))


def hairline(x):
    a = np.abs(x)
    return 121.4 + 0.5 * np.sin(x * 0.8) - 1.2 * np.exp(-((x - 1) / 3.0) ** 2) - 24.0 * ease((a - 15.2) / 1.6)


def tress(x, y, P):
    s = np.mod(x * 0.42 + 0.5 * np.sin(y * 0.22 + x * 0.6), 1.0)
    return put(tones(OLIVE, 0.52 - 0.4 * np.abs(s - 0.4) + 0.05 * (noise(P, 2, 4) - 0.5)), s > 0.88, OLIVE["line"])


def front(P, x, y):
    a = np.abs(x)
    v = 0.60 + 0.05 * (noise(P, 2.6, 3) - 0.5)
    for cx, cy, rx, ry, k in ((0, 117.4, 4.4, 1.0, 0.2), (11.6, 105.4, 2.0, 0.9, 0.24), (0, 107.2, 1.0, 3.4, 0.24), (0, 92.8, 3.4, 1.8, 0.26)):
        v = v + k * bump(a, y, cx, cy, rx, ry)
    c = tones(GOLD, v)
    wrinkles = [((2.0, 116.0, 0.05), (1.5, 114.4, 0.42), (1.9, 112.6, 0.3)), ((3.6, 117.0, 0.05), (7.6, 118.6, 0.40), (11.6, 118.0, 0.05)),
                ((2.6, 119.2, 0.05), (6.4, 120.4, 0.34), (9.6, 120.2, 0.05))]
    c = strokes(c, a, y, wrinkles, OLIVE["base"])
    dark = [((2.6, 110.4, 0.5), (3.6, 107.6, 1.0), (3.4, 104.4, 0.9), (2.2, 103.4, 0.1)), ((3.8, 105.4, 0.1), (7.4, 104.0, 0.95), (11.0, 100.8, 1.15), (12.2, 96.4, 0.9), (10.4, 92.6, 0.05)),
            ((5.4, 106.6, 0.05), (9.6, 106.4, 0.55), (13.4, 103.8, 0.7), (15.4, 99.6, 0.05)), ((12.0, 108.6, 0.05), (14.8, 106.8, 0.6), (16.2, 102.8, 0.05)),
            ((15.4, 118.0, 0.05), (15.9, 112.0, 0.9), (15.7, 105.6, 0.1)), ((3.4, 94.2, 0.05), (5.6, 92.6, 0.75), (5.2, 90.6, 0.4))]
    c = strokes(c, a, y, dark, OLIVE["base"])
    c = put(c, disc(a, y, 1.7, 104.2, 0.95, 0.55) < 1, INK)
    c = put(c, (np.abs(y - 94.6 + 0.10 * a ** 1.4) < 0.42) & (a < 4.2), OLIVE["base"])
    u, w = slanted(x, y)
    k = np.clip(np.abs(u), 0, 1)
    top, low = 1.05 * (1 - k ** 2.6) + 0.1, -1.55 * (1 - k ** 2.2)
    c = put(c, (np.abs(u) < 1.30) & (w < top + 1.3) & (w > low - 0.9), INK)
    white = (w < top) & (w > low) & (np.abs(u) < 1.0)
    c = np.where(white[:, None], np.where((w > top - 0.55)[:, None], col(STEEL[1]), col(STEEL[0])), c)
    px, py = u * 4.5 + 0.8, w + 0.1
    r = np.hypot(px, py)
    c = put(c, white & (r < 1.2), (150, 118, 12))
    c = put(c, white & ((r < 0.55) | (np.abs(r - 1.2) < 0.2)), INK)
    c = strokes(c, a, y, [((4.2, 106.7, 0.05), (7.6, 106.6, 0.36), (11.4, 108.4, 0.05))], INK, 0.9)
    brow = TF.comb((((1.0, 111.4, 1.1), (4.6, 113.2, 1.85), (9.4, 115.2, 1.6), (13.0, 116.0, 0.9), (15.2, 115.4, 0.05)),), a, y, OLIVE, 90, 0.0, 0.34)
    c = np.where((brow[:, 3] > 0)[:, None], brow[:, :3], c)
    up, bot = lips(a)
    half = MOUTH[4]
    c = put(c, (y < up + 0.8) & (y > bot - 0.8) & (a < half + 0.8), INK)
    mid = 99.4 - 0.004 * a ** 2
    t = np.mod(a, 2.5)
    tooth = np.where((y > up - 0.7)[:, None], col(STEEL[1]), np.where((y > mid)[:, None], col(STEEL[0]), col(lerp(STEEL[0], STEEL[1], 0.5))))
    tooth = put(tooth, (np.abs(y - mid) < 0.26) | ((np.minimum(t, 2.5 - t) < 0.19) & (a > 1)) | (a < 0.19), STEEL[2])
    c = np.where(((y < up) & (y > bot) & (a < half))[:, None], tooth, c)
    return np.where((y > hairline(x))[:, None], tress(x, y, P), c)


def profile(P, z, y):
    c = tones(GOLD, 0.60 + 0.05 * (noise(P, 2.6, 3) - 0.5) - 0.22 * ease((101 - y) / 9))
    c = strokes(c, z, y, [((-16, 99.0, 0.1), (-10, 96.6, 1.3), (-3.0, 98.0, 1.2), (1.6, 102.6, 0.1)), ((-15, 104.4, 0.05), (-11, 102.8, 0.7), (-6.6, 103.2, 0.05))], OLIVE["base"])
    line = np.interp(z, (-18, -13.6, -10.6, -8.4, 0, 20), (118, 117, 108.4, 100.0, 96, 90))
    line = line + 0.8 * np.sin(z * 1.7)
    return np.where((y > line)[:, None], tress(z, y, P), c)


def face():
    return TF.Face(front, profile, height, width, FLOOR, 124.5, 17.4, -17.2, dens=3.0, cell=0.75, step=0.8)


def curl(t):
    d = np.maximum(np.abs(t.P[:, 0]), np.abs(t.P[:, 1]))
    r, a = np.hypot(t.P[:, 0], t.P[:, 1]), np.arctan2(t.P[:, 1], t.P[:, 0])
    c = tones(GOLD, 0.74 - 0.10 * r)
    swirl = np.mod(r / 1.35 - a / (2 * math.pi), 1.0)
    return put(put(c, swirl < 0.34, GOLD["deep"]), d > 2.75, OLIVE["base"])


def aim(n):
    want = np.array(n, float) / np.linalg.norm(n)
    best = None
    for sx in (1, -1):
        for sy in (1, -1):
            for flip in (0.0, 180.0):
                rot = (sx * math.degrees(math.asin(np.clip(want[1], -1, 1))), sy * math.degrees(math.atan2(want[0], -want[2])) + flip, 0.0)
                gap = np.linalg.norm(rot_matrix(*rot) @ np.array((0, 0, -1.0)) - want)
                if best is None or gap < best[0] - 1e-6:
                    best = (gap, rot)
    return tuple(round(v, 2) for v in best[1])


def curls(g, bone, c, r, keep, count=290, size=5.2, power=4.0):
    c, r, n = np.array(c, float), np.array(r, float), 0
    for i in range(count):
        lift = 0.09 * (i % 11)
        y = 1 - 2 * (i + 0.5) / count
        th = i * math.pi * (3 - math.sqrt(5))
        s = math.sqrt(1 - y * y)
        d = np.array((s * math.sin(th), y, s * math.cos(th)))
        p = c + d / (np.abs(d / r) ** power).sum() ** (1 / power)
        if not keep(p):
            continue
        q = (p - c) / r
        rot = aim(np.sign(q) * np.abs(q) ** (power - 1) / r)
        k = size * (0.95 + 0.08 * math.sin(i * 2.7)) * (np.linalg.norm(p - c) / 21.0) ** 1.2
        for j, (w, lo, hi) in enumerate(((1.0, 0.0, 2.6), (0.62, 2.4, 3.8))):
            g.box(bone, (p[0] - k * w / 2, p[1] - k * w / 2, p[2] - hi - lift), (k * w, k * w, hi - lo + 0.5), curl, rot=rot, pivot=tuple(p), only=("north", "east", "west", "up", "down"),
                  share=("curl", j), design=((-3 * w, -3 * w, -hi), (6 * w, 6 * w, hi - lo)), dens=2.0, keep=True)
        n += 1
    return n


def bangs(g):
    hang = TF.tufts(HAIR, 1, OLIVE, 60, 0.02, 0.34)
    g.bone("bangs", "head", (0, 126, -22))
    TF.plate(g, "bangs", (-9.5, 108.0), (9.5, 126.4), -23.0, hang, 3.0)
    for sx, name in ((-1, "bang_r"), (1, "bang_l")):
        g.bone(name, "bangs", (sx * 9.5, 126, -23.0), (0, -sx * 24, 0))
        TF.plate(g, name, (min(sx * 9.5, sx * 19.5), 105.0), (max(sx * 9.5, sx * 19.5), 126.4), -23.0, hang, 3.0)


def lobe(sx):
    def f(t):
        x, y, z = t.P[:, 0], t.P[:, 1], t.P[:, 2]
        c = tones(GOLD, 0.62 + 0.05 * (noise(t.P, 2.4, 9) - 0.5))
        c = strokes(c, z, y, [((-6.6, 113, 0.1), (-1.6, 114.4, 0.6), (0.6, 110, 0.6), (-1.4, 104.6, 0.5), (-3.6, 101.8, 0.1)), ((-5.0, 110.6, 0.1), (-2.6, 110.8, 0.6), (-2.8, 107.2, 0.1)),
                              ((-7.6, 104.0, 0.1), (-7.2, 95.0, 0.45), (-6.0, 86.6, 0.1)), ((-1.8, 100.0, 0.1), (-1.4, 93.0, 0.45), (-2.8, 86.6, 0.1))], OLIVE["base"])
        return put(c, y < 90.2, GOLD["deep"])
    return f


def ears(g):
    for sx in (-1, 1):
        paint = lobe(sx)
        for (x, y, z), (w, h, d) in (((17.6, 100.0, -7.8), (4.0, 15.4, 9.0)), ((18.2, 115.0, -6.6), (2.8, 1.6, 6.2)), ((17.8, 90.6, -7.2), (4.4, 9.6, 7.6)), ((18.4, 88.8, -6.4), (3.4, 2.0, 5.8))):
            g.box("head", (x if sx > 0 else -x - w, y, z + (0.08 if sx > 0 else 0)), (w, h, d), paint, rot=(0, 0, sx * 7), pivot=(sx * 18, 115, -3), keep=True)
