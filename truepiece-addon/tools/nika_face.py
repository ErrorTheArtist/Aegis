import math

import numpy as np

import tp_form as TF
from tp_form import bump, disc, put, ragged, strokes
from tp_sculpt import col, ease, lerp, noise, tones

SKIN = {"light": (252, 214, 170), "base": (234, 182, 134), "shade": (202, 144, 102), "deep": (156, 104, 74), "line": (76, 40, 34)}
JET = {"light": (96, 92, 128), "base": (44, 40, 58), "shade": (27, 24, 38), "deep": (16, 13, 24), "line": (6, 5, 11)}
SNOW = {"light": (255, 255, 255), "base": (240, 238, 248), "shade": (206, 200, 226), "deep": (164, 154, 196), "line": (112, 98, 152)}
HAKI = {"light": (84, 74, 112), "base": (46, 39, 63), "shade": (30, 24, 43), "deep": (18, 14, 27), "line": (7, 5, 12)}
FROST = dict(SNOW, line=(186, 178, 212))
INK = (18, 11, 14)
RED = (206, 34, 46)
SCAR = (132, 66, 54)
EYE = (8.1, 109.6)
ROUND = (8.0, 110.4)
SLANT = math.radians(15)
WIDTH = ((88.5, 5.6), (90.5, 8.4), (93.0, 11.4), (96.5, 14.4), (101.0, 16.8), (106.0, 18.2), (120.0, 18.3), (124.0, 18.0), (131.0, 17.4))
MOUTH = {"fury": (102.0, -0.016, 96.0, 0.006, 9.8), "grin": (99.6, 0.046, 92.9, 0.106, 10.5), "laugh": (101.2, 0.030, 90.6, 0.128, 10.4),
         "sleep": (97.7, 0.030, 97.0, 0.042, 5.0)}
FLOOR = {"fury": 91.5, "grin": 88.5, "laugh": 86.25, "sleep": 91.5}


def width(y, mood="fury"):
    drop = {"laugh": 3.0, "grin": 1.2}.get(mood, 0.0)
    ys, ws = zip(*WIDTH)
    return np.interp(np.asarray(y) + drop * ease((104 - np.asarray(y)) / 12), ys, ws)


def lips(a, mood):
    u, ku, l, kl, _ = MOUTH[mood]
    return u + ku * a ** 2, l + kl * a ** 2


def slanted(x, y):
    a, b = np.abs(x) - EYE[0], y - EYE[1]
    return (a * math.cos(SLANT) + b * math.sin(SLANT)) / 5.4, b * math.cos(SLANT) - a * math.sin(SLANT)


def lids(u):
    k = np.clip(np.abs(u), 0, 1)
    return 1.75 * (1 - k ** 2.6) + 0.30 * u, -2.35 * (1 - k ** 2.4) + 0.30 * u


def height(mood):
    def f(x, y):
        a = np.abs(x)
        h = 19.0 + 3.0 * (1 - np.clip(a / 18.4, 0, 1) ** 2.4)
        h = h - 0.11 * np.maximum(y - 117, 0) ** 1.3 - 0.10 * np.maximum(100 - y, 0) * np.clip(a / 11, 0, 1)
        h = h + 1.5 * bump(a, y, 11.0, 103.6, 4.2, 3.2)
        out = h.copy()
        if mood == "fury":
            ridge = 114.4 + 0.30 * (a - 3)
            out = np.where((np.abs(y - ridge) < 1.55) & (a > 1.2) & (a < 15.5), h + 1.9 - 0.7 * (a / 15.5) ** 2, out)
            out = np.where((a < 1.9) & (y > 112.4) & (y < 116.2), h + 1.2, out)
            u, v = slanted(x, y)
            out = np.where((np.abs(u) < 1.10) & (v < 2.5) & (v > -3.0), 19.9, out)
        elif mood == "grin":
            out = np.where(disc(a, y, *ROUND, 5.7, 6.0) < 1, 20.3, out)
        up, low = lips(a, mood)
        half = MOUTH[mood][4]
        hole = (y < up) & (y > low) & (a < half)
        out = np.where((y < low) & (y > low - 1.5) & (a < half - 2.4), np.maximum(out, 22.6 - 0.02 * a ** 2), out)
        chin = low - 1.5 if mood != "sleep" else low - 2.6
        out = np.where((y <= chin) & (a < 7.0), np.maximum(out, 22.4 - 0.05 * a ** 2 - 0.10 * np.maximum(chin - 1.5 - y, 0) ** 1.4), out)
        if mood == "fury":
            out = np.where(hole, 21.0 - 0.012 * a ** 2, out)
        elif mood != "sleep":
            teeth = hole & (y > up - (2.3 if mood == "grin" else 2.1))
            out = np.where(hole, 19.0, out)
            out = np.where(teeth, 20.9 - 0.012 * a ** 2, out)
        nose = a < 1.5 + 1.1 * ease((107.4 - y) / 2.4)
        return np.where(nose & (y > 103.9) & (y < 109.6), 21.8 + 0.52 * (109.6 - y) - 0.7 * np.maximum(104.9 - y, 0), out)
    return f


BANGS = {"fury": (((0.6, 133, 2.6), (0.8, 122, 2.0), (-1.6, 115.6, 0.05)), ((4.6, 133, 2.8), (5.6, 122, 2.1), (4.0, 116.6, 0.05)),
                  ((8.8, 133, 2.8), (10.6, 122, 2.1), (9.4, 116.9, 0.05)), ((13.0, 133, 2.8), (15.4, 121.4, 2.2), (15.0, 113.4, 0.05)),
                  ((16.6, 133, 2.4), (18.6, 119, 1.8), (17.2, 107.6, 0.05)))}
BANGS_L = (((-3.4, 133, 2.6), (-2.4, 122, 1.9), (0.2, 116.8, 0.05)), ((3.6, 133, 2.8), (6.4, 121.8, 2.1), (7.6, 115.6, 0.05)),
           ((9.6, 133, 2.8), (12.2, 121.8, 2.2), (12.8, 115.0, 0.05)), ((15.2, 133, 2.6), (17.6, 120, 1.9), (16.8, 109.6, 0.05)))


def hairline(a, white):
    return 120.4 - 0.5 * np.cos(a * 0.9) + 0.5 * ease((a - 4) / 5) - 7.0 * ease((a - 14.8) / 3.2) + (0.6 if white else 0.0)


def paint_skin(x, y, P, mood):
    a = np.abs(x)
    v = 0.60 + 0.05 * (noise(P, 2.6, 3) - 0.5)
    for cx, cy, rx, ry, k in ((0, 117.4, 8.0, 2.4, 0.16), (11.4, 103.8, 3.4, 1.8, 0.20), (0, 107.4, 1.0, 2.8, 0.20), (3.4, 107.2, 1.1, 3.0, -0.24),
                              (14.6, 97.0, 3.0, 4.6, -0.28), (17.6, 108.0, 2.0, 7.0, -0.24), (0, 90.4, 6.0, 1.4, -0.12)):
        v = v + k * bump(a, y, cx, cy, rx, ry)
    c = tones(SKIN, v)
    c = put(c, (disc(a, y, 1.35, 104.35, 0.8, 0.42) < 1), SKIN["line"], 0.85)
    c = strokes(c, a, y, [((2.6, 106.2, 0.05), (2.9, 105.0, 0.24), (2.2, 104.2, 0.05))], SKIN["line"], 0.6)
    cut = strokes(c, -x, y, [((4.4, 104.4, 0.10), (8.0, 104.2, 0.34), (11.8, 104.9, 0.08)), ((6.4, 105.3, 0.05), (6.3, 104.2, 0.24), (6.5, 103.0, 0.05)),
                             ((9.0, 105.5, 0.05), (9.1, 104.3, 0.24), (9.0, 103.3, 0.05))], SCAR, 1.0)
    return cut


RINGS = {"rim": (124, 18, 34), "band": (228, 60, 62), "low": (255, 168, 72), "core": (86, 12, 24)}
PINK = {"rim": (138, 22, 82), "band": (240, 92, 158), "low": (255, 196, 224), "core": (120, 16, 70)}


def iris(c, px, py, on, r, tone, slit=0.36):
    d = np.hypot(px, py) / r
    ring = np.where((d > 0.80)[:, None], col(tone["rim"]), np.where((d > 0.60)[:, None], col(tone["band"]), col(tone["low"])))
    ring = np.where((np.abs(d - 0.46) < 0.09)[:, None], col(tone["band"]), ring)
    ring = np.where((d < slit)[:, None], col(tone["core"]), ring)
    ring = np.where((d < slit * 0.62)[:, None], col(INK), ring)
    c = np.where((on & (d < 1.0))[:, None], ring, c)
    return np.where((on & (np.abs(d - 1.04) < 0.09))[:, None], col(INK), c)


def fierce(c, x, y):
    u, v = slanted(x, y)
    a = np.abs(x)
    top, low = lids(u)
    ring = (np.abs(u) < 1.22) & (v < top + 1.35 + 0.5 * np.clip(u, 0, 1)) & (v > low - 1.0)
    c = put(c, ring, INK)
    wings = [((12.6, 111.4, 1.0), (15.4, 113.6, 0.8), (17.8, 117.0, 0.05)), ((12.4, 109.4, 0.8), (15.2, 109.6, 0.55), (18.0, 111.0, 0.05)),
             ((11.4, 107.4, 0.7), (13.4, 106.0, 0.5), (15.8, 105.6, 0.05)), ((3.4, 107.6, 0.55), (2.7, 105.8, 0.4), (3.0, 104.2, 0.05))]
    c = strokes(c, a, y, wings, INK)
    glow = [((13.6, 113.2, 0.1), (15.4, 115.0, 0.26), (17.0, 117.6, 0.05)), ((13.8, 108.6, 0.05), (15.6, 108.9, 0.22), (17.8, 110.1, 0.05))]
    c = strokes(c, a, y, glow, RED, 0.9)
    white = (v < top) & (v > low) & (np.abs(u) < 1.0)
    ball = np.where((v > top - 0.65)[:, None], col((206, 194, 200)), col((255, 252, 246)))
    c = np.where(white[:, None], ball, c)
    px, py = u * 5.4 + 0.7, v + 0.15
    c = iris(c, px, py, white, 2.05, RINGS, 0.40)
    lit = (np.abs(px * np.sign(x) - 0.9) < 0.42) & (np.abs(py - 0.75) < 0.36) & white
    return put(c, lit, (255, 255, 255))


def wide_eye(c, x, y):
    a = np.abs(x)
    d = disc(a, y, *ROUND, 4.9, 5.3)
    c = put(c, d < 1.14, INK)
    lash = [((10.8, 114.6, 0.7), (13.2, 115.8, 0.5), (15.4, 116.0, 0.05)), ((12.0, 112.6, 0.6), (14.6, 113.2, 0.4), (16.4, 112.9, 0.05))]
    c = strokes(c, a, y, lash, INK)
    white = d < 0.98
    c = np.where(white[:, None], np.where((y > 114.2)[:, None], col((222, 214, 236)), col((255, 255, 255))), c)
    px, py = a - ROUND[0] + 0.7, y - ROUND[1] + 0.2
    c = iris(c, px, py, white, 3.3, PINK, 0.34)
    s = np.sign(x)
    c = put(c, (disc(px * s, py, 1.2, 1.5, 0.95, 0.85) < 1) & white, (255, 255, 255))
    return put(c, (disc(px * s, py, -1.3, -1.5, 0.5, 0.45) < 1) & white, (255, 255, 255))


def closed(c, x, y, happy):
    a = np.abs(x)
    if happy:
        arc = [((2.9, 108.6, 0.35), (4.6, 111.9, 0.85), (8.0, 113.4, 1.0), (11.4, 111.9, 0.85), (13.2, 108.6, 0.35))]
        c = strokes(c, a, y, arc, INK)
        drop = disc(a, y, 14.9, 107.2, 1.25, 1.9, -24)
        c = put(c, drop < 1.0, (92, 160, 216))
        return put(c, drop < 0.66, (206, 238, 255))
    arc = [((3.2, 110.2, 0.3), (5.6, 108.3, 0.7), (8.4, 107.7, 0.8), (11.2, 108.5, 0.7), (13.2, 110.4, 0.3))]
    c = strokes(c, a, y, arc, INK)
    return strokes(c, a, y, [((6.0, 107.9, 0.35), (5.4, 106.6, 0.05)), ((8.8, 107.4, 0.35), (9.0, 106.0, 0.05)), ((11.4, 108.2, 0.35), (12.4, 107.0, 0.05))], INK)


def brows(c, x, y, mood):
    a = np.abs(x)
    if mood == "fury":
        locks = (((1.6, 113.0, 0.9), (5.4, 114.6, 1.5), (10.4, 116.6, 1.35), (14.2, 119.0, 0.7), (16.2, 121.4, 0.05)),)
        k = TF.comb(locks, a, y, JET, 90, 0.04, 0.3)
    else:
        lift = {"grin": 0.0, "laugh": 0.6, "sleep": -2.6}[mood]
        locks = (((2.4, 117.9 + lift, 0.7), (6.0, 119.3 + lift, 1.3), (10.2, 119.4 + lift, 1.25), (13.8, 117.7 + lift, 0.9), (15.0, 115.6 + lift, 0.5),
                  (13.9, 114.7 + lift, 0.05)),)
        k = TF.comb(locks, a, y, SNOW, 91, 0.18, 0.34)
    return np.where((k[:, 3] > 0)[:, None], k[:, :3], c)


IVORY = ((255, 252, 240), (226, 216, 202), (74, 40, 44))
THROAT = (84, 14, 32)
TONGUE = ((244, 122, 138), (206, 76, 100))


def mouth(c, x, y, mood):
    a = np.abs(x)
    up, low = lips(a, mood)
    half = MOUTH[mood][4]
    if mood == "sleep":
        c = strokes(c, a, y, [((0.0, 97.6, 0.34), (3.0, 98.0, 0.34), (5.2, 99.2, 0.10))], INK)
        return strokes(c, x, y, [((-1.6, 95.4, 0.05), (0.0, 95.0, 0.22), (1.6, 95.4, 0.05))], SKIN["deep"])
    inside = (y < up) & (y > low) & (a < half)
    rim = (y < up + 0.62) & (y > low - 0.62) & (a < half + 0.7)
    c = put(c, (y < low - 0.6) & (y > low - 1.5) & (a < half - 3.4), SKIN["shade"])
    c = put(c, rim, INK)
    if mood == "fury":
        c = strokes(c, a, y, [((9.9, 103.4, 0.05), (11.5, 100.6, 0.34), (10.8, 96.6, 0.30), (9.4, 94.6, 0.05))], SKIN["line"], 0.75)
        mid = 99.1 - 0.004 * a ** 2
        k = np.mod(a, 2.35)
        tooth = np.where((y > up - 0.7)[:, None], col(IVORY[1]), np.where((y > mid)[:, None], col(IVORY[0]), col(lerp(IVORY[0], IVORY[1], 0.4))))
        tooth = put(tooth, (np.abs(y - mid) < 0.24) | ((np.minimum(k, 2.35 - k) < 0.18) & (a > 1)) | (a < 0.18), IVORY[2])
        return np.where(inside[:, None], tooth, c)
    band = 2.3 if mood == "grin" else 2.1
    tongue = disc(x, y, 0.0, low[0] * 0 + MOUTH[mood][2] + 0.2, 6.4, 3.4 if mood == "grin" else 5.2) < 1
    hollow = np.where(tongue[:, None], np.where((np.abs(x) < 0.3)[:, None], col(TONGUE[1]), col(TONGUE[0])), col(THROAT))
    k = np.mod(a, 2.5)
    tooth = np.where((y > up - 0.6)[:, None], col(IVORY[1]), col(IVORY[0]))
    tooth = put(tooth, ((np.minimum(k, 2.5 - k) < 0.17) & (a > 1)) | (a < 0.17), IVORY[2])
    seam = np.abs(y - (up - band)) < 0.26
    under = (y < low + 1.35 - 0.02 * a) & (a < half - 2.6)
    low_t = np.where((np.minimum(k, 2.5 - k) < 0.17)[:, None], col(IVORY[2]), col(IVORY[1]))
    fill = np.where((y > up - band)[:, None], tooth, np.where(under[:, None], low_t, hollow))
    fill = put(fill, seam | (under & (np.abs(y - low - 1.35) < 0.2)), IVORY[2])
    c = np.where(inside[:, None], fill, c)
    crease = [((half + 0.4, float(MOUTH[mood][0] + MOUTH[mood][1] * half ** 2) - 1.4, 0.1), (half + 1.5, float(MOUTH[mood][0] + MOUTH[mood][1] * half ** 2) + 0.6, 0.36),
               (half + 0.6, float(MOUTH[mood][0] + MOUTH[mood][1] * half ** 2) + 2.4, 0.05))]
    return strokes(c, a, y, crease, SKIN["line"], 0.8)


def front(mood):
    white = mood != "fury"
    pal = FROST if white else JET

    def f(P, x, y):
        a = np.abs(x)
        c = paint_skin(x, y, P, mood)
        if mood == "fury":
            c = fierce(c, x, y)
        elif mood == "grin":
            c = wide_eye(c, x, y)
        else:
            c = closed(c, x, y, mood == "laugh")
        c = brows(c, x, y, mood)
        c = mouth(c, x, y, mood)
        w = width(y, mood)
        c = put(c, (y < 104) & (a > w - 0.9), SKIN["line"], 0.7)
        neck = (y < 104) & (a > w)
        c = put(c, neck, SKIN["deep"])
        top = y > hairline(a, white) + ragged(x, 72, 0.7, 0.8)
        return np.where(top[:, None], TF.strands(y, x * (1 - 0.02 * (y - 117)), pal, 6, 0.75, 0.05 if white else 0.02), c)
    return f


def profile(mood):
    white = mood != "fury"
    pal = FROST if white else JET

    def f(P, z, y):
        v = 0.56 + 0.05 * (noise(P, 2.6, 4) - 0.5) - 0.20 * bump(z, y, -12, 97, 5.0, 3.6) + 0.12 * bump(z, y, -13.4, 104, 3.0, 2.2)
        c = tones(SKIN, v)
        c = put(c, y < 95.4 + 0.42 * (z + 18.4) * (z < -6) + 5.2 * (z >= -6), SKIN["deep"], 0.85)
        mop = (y > 116.6 - 0.55 * (z + 14) + ragged(z, 75, 0.9, 0.9)) | (z > 1.6 + 0.10 * (y - 104) + ragged(y, 73, 0.8, 0.9)) | \
              ((z > -13.6 + ragged(y, 74, 0.6, 0.9)) & (z < -8.4) & (y > 106.4))
        return np.where(mop[:, None], TF.strands(y, z * 1.0 - 0.14 * y, pal, 7, 0.75, 0.04 if white else 0.0), c)
    return f


def rim_wall(mood):
    def f(c, x, y, wall):
        a = np.abs(x)
        up, low = lips(a, mood)
        return put(c, wall & (y < up + 1.3) & (y > low - 1.5) & (a < MOUTH[mood][4] + 1.3), (44, 16, 22))
    return f if mood != "sleep" else None


def face(mood):
    return TF.Face(front(mood), profile(mood), height(mood), lambda y: width(y, mood), FLOOR[mood], 124.5, 17.4, -17.2, dens=3.0 if mood == "fury" else 2.5, cell=0.75, step=0.8, wall=rim_wall(mood))


def nape(P, x, y):
    c = front("sleep")(P, x, y)
    return put(c, y < 108, SKIN["deep"])


def block(mood):
    return face("fury") if mood == "fury" else TF.Face(nape, profile("sleep"), height("sleep"), width, FLOOR["sleep"], 124.5, 17.4, -17.2)


def ear_paint(sx):
    def f(t):
        z, y = t.P[:, 2], t.P[:, 1]
        c = tones(SKIN, 0.52 + 0.14 * (y - 106) / 4 - 0.12 * (z > 0.6))
        r = np.hypot((z + 1.2) / 1.9, (y - 106.4) / 3.4)
        c = put(c, np.abs(r - 0.78) < 0.15, SKIN["line"], 0.8)
        return put(c, r < 0.52, SKIN["deep"])
    return f


def ears(g):
    for sx in (1, -1):
        paint = ear_paint(sx)
        for y0, y1, z0, z1, x1 in ((101.8, 104.2, -2.9, 0.2, 20.4), (104.2, 109.0, -3.5, 1.7, 21.6), (109.0, 111.2, -2.9, 1.0, 20.8)):
            g.box("head", (18.0 if sx > 0 else -x1, y0, z0), (x1 - 18.0, y1 - y0, z1 - z0), paint, dens=3.0, keep=True)
