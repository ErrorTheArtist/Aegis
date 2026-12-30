import math

import numpy as np

import seiryu_dragon as SD
from tp_sculpt import INDEX, Blob, col, ease, grain, hair, hash1, lerp, noise, tones

SKIN = {"light": (246, 208, 164), "base": (222, 170, 124), "shade": (188, 132, 94), "deep": (146, 94, 68), "line": (70, 40, 34)}
JET = {"light": (76, 80, 114), "base": (41, 41, 58), "shade": (26, 26, 39), "deep": (15, 15, 24), "line": (6, 6, 11)}
INK = (16, 10, 12)
RING = (92, 50, 48)
IVORY = {"light": (252, 248, 236), "base": (232, 222, 200), "shade": (190, 172, 146)}
GOLD = {"rim": (112, 52, 14), "low": (255, 214, 84), "top": (226, 132, 28)}
WHITE = {"light": (250, 242, 226), "shade": (190, 166, 152), "vein": (206, 92, 78)}
DENS = 4.0
CELL = (0.5, 0.5)
STEP = 0.75
BACK = 7.2
OFF = (0.17, 0.11, 0.0833)
LOW, TOP = 92.0, 119.5
WIDTH = ((92.0, 5.4), (94.0, 8.0), (96.5, 10.4), (99.5, 11.8), (103.0, 12.4), (114.5, 12.5), (117.0, 12.0), (119.5, 10.8))
EYE = (6.4, 107.5)
SLANT = math.radians(15)
EYE_W = 3.7
BROW = (((7.8, 111.4, 0.9), (10.4, 112.0, 0.95), (12.5, 112.8, 0.05)), ((5.0, 111.0, 1.2), (8.6, 112.6, 1.45), (11.0, 114.5, 0.7), (12.2, 116.2, 0.05)),
        ((2.6, 110.2, 1.1), (6.0, 112.0, 1.7), (9.0, 114.4, 0.85), (10.7, 116.7, 0.05)), ((0.8, 109.4, 0.5), (2.6, 110.7, 1.5), (5.4, 113.2, 1.0), (7.4, 116.0, 0.05)))
STACHE = (((3.0, 101.6, 0.8), (7.0, 101.7, 1.15), (10.6, 99.8, 0.8), (13.4, 96.2, 0.05)),
          ((0.2, 101.0, 0.8), (3.2, 101.3, 1.45), (7.2, 99.4, 1.5), (10.4, 95.0, 1.25), (12.0, 89.0, 1.0), (12.0, 82.5, 0.75), (10.2, 76.6, 0.05)),
          ((0.3, 100.7, 0.5), (3.2, 100.3, 0.9), (6.2, 97.6, 1.0), (7.8, 93.4, 0.6), (8.0, 89.6, 0.05)))
BANGS = {1: (((6.2, 118.6, 0.9), (9.6, 117.6, 1.1), (12.2, 113.8, 0.85), (13.0, 108.4, 0.05)), ((8.6, 118.4, 0.9), (11.8, 116.8, 0.9), (13.9, 113.0, 0.05))),
         -1: (((5.4, 118.6, 0.9), (9.0, 117.8, 1.2), (11.8, 114.4, 0.95), (13.2, 109.6, 0.05)), ((9.0, 118.2, 0.8), (12.0, 116.0, 0.9), (13.7, 111.4, 0.05)),
              ((0.4, 118.8, 0.6), (1.7, 116.4, 0.62), (1.5, 113.6, 0.05)))}
FOLD = ((3.9, 104.4, 0.12), (6.2, 102.8, 0.34), (8.4, 100.0, 0.3), (9.2, 97.6, 0.1))


def curve(pts, n=14):
    p = np.array(pts, float)
    q = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    t = np.linspace(0, 1, n, endpoint=False)[:, None]
    out = [0.5 * (2 * q[i] + (q[i + 1] - q[i - 1]) * t + (2 * q[i - 1] - 5 * q[i] + 4 * q[i + 1] - q[i + 2]) * t ** 2
                  + (3 * q[i] - q[i - 1] - 3 * q[i + 1] + q[i + 2]) * t ** 3) for i in range(1, len(q) - 2)]
    return np.vstack(out + [p[-1:]])


def along(x, y, pts, saw=0.0, teeth=9.0):
    c = curve(pts)
    d = np.hypot(x[:, None] - c[None, :, 0], y[:, None] - c[None, :, 1])
    k = d.argmin(1)
    g = np.gradient(c[:, :2], axis=0)
    g /= np.maximum(np.linalg.norm(g, axis=1), 1e-9)[:, None]
    side = g[k, 0] * (y - c[k, 1]) - g[k, 1] * (x - c[k, 0])
    s = k / (len(c) - 1)
    hw = np.maximum(c[k, 2], 0.02)
    return hw * (1 + saw * (np.mod(s * teeth, 1.0) - 0.5)) - d.min(1), s, side / hw


def stroke(c, x, y, pts, tone, k=1.0):
    e, _, _ = along(x, y, pts)
    return np.where((e > 0)[:, None], lerp(c, col(tone), k), c)


def bump(x, y, cx, cy, rx, ry):
    return np.exp(-(((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2))


def width(y):
    ys, ws = zip(*WIDTH)
    return np.interp(y, ys, ws)


def eye_axes(x, y):
    a, b = np.abs(x) - EYE[0], y - EYE[1]
    return (a * math.cos(SLANT) + b * math.sin(SLANT)) / EYE_W, b * math.cos(SLANT) - a * math.sin(SLANT)


def lids(u):
    k = np.clip(np.abs(u), 0, 1)
    return 0.52 * (1 - k ** 3.0) + 0.10 * u, -1.22 * (1 - k ** 2.2) + 0.10 * u


def lips(a):
    return 100.0 - 0.047 * a ** 2, 96.9 + 0.043 * a ** 2


def height(x, y):
    a = np.abs(x)
    h = 8.2 + 3.4 * (1 - np.clip(a / 12.6, 0, 1) ** 2.6)
    h = h - 0.16 * np.maximum(y - 114.5, 0) ** 1.25 - 0.10 * np.maximum(99 - y, 0) * np.clip(a / 9, 0, 1)
    out = h.copy()
    ridge = 110.95 + 0.30 * a
    out = np.where((np.abs(y - ridge) < 1.5) & (a > 1.0) & (a < 12.0), h + 2.3 - 0.6 * (a / 12) ** 2, out)
    out = np.where((a < 1.5) & (y > 109.8) & (y < 113.0), h + 1.5, out)
    u, v = eye_axes(x, y)
    _, floor = lids(u)
    bag = floor - 0.45 * np.clip(1.2 - np.abs(u), 0, 1)
    out = np.where((v < bag) & (y > 102.7 + 0.16 * a) & (a > 3.4) & (a < 11.8), h + 1.2 - 0.5 * np.clip((a - 9) / 3, 0, 1), out)
    out = np.where((a < 7.4 - 0.5 * np.maximum(y - 101, 0)) & (y > 99.5) & (y < 102.8), np.maximum(out, 12.9 - 0.035 * a ** 2), out)
    up, low = lips(a)
    gap = (y < up) & (y > low) & (a < 6.4)
    out = np.where((y <= low) & (y > low - 1.4) & (a < 5.2), 12.8 - 0.05 * a ** 2, out)
    out = np.where((y <= 95.9) & (a < 6.2), np.maximum(out, 12.7 - 0.07 * a ** 2 - 0.12 * np.maximum(94.0 - y, 0) ** 1.4), out)
    out = np.where(gap, 11.3 - 0.02 * a ** 2, out)
    out = np.where((np.abs(u) < 1.12) & (v >= bag) & (v < 2.0), 10.0, out)
    wing = ((a - 3.2) / 1.6) ** 2 + ((y - 103.9) / 1.3) ** 2 < 1
    out = np.where(wing, 14.0, out)
    nose = a < 1.5 + 1.0 * ease((106.8 - y) / 2.6)
    return np.where(nose & (y > 102.5) & (y < 110.6), 12.5 + 0.46 * (110.6 - y) - 0.5 * np.maximum(103.6 - y, 0), out)


def strands(u, v, seed=0, freq=1.0, lift=0.0):
    w = v * freq + 0.45 * np.sin(u * 0.55 + v * 0.9) + 0.25 * np.sin(u * 1.3 + 2)
    k = np.floor(w)
    f = w - k
    t = 0.30 + 0.36 * hash1(k, 40 + seed) + 0.20 * (0.5 - np.abs(f - 0.42)) + lift
    c = tones(JET, t)
    return np.where((f > 0.86)[:, None], col(JET["line"]), c)


def hairline(a):
    return 117.6 - 1.9 * np.exp(-(a / 1.5) ** 2) + 0.55 * ease((a - 3) / 4) - 4.4 * ease((a - 9.4) / 2.8)


def beardline(a):
    return 95.6 + 0.9 * np.exp(-(a / 1.1) ** 2) + 1.7 * ease((a - 6.0) / 4.0) + 7.4 * ease((a - 10.7) / 1.4)


def ragged(v, seed, much, freq=1.4):
    w = v * freq
    k = np.floor(w)
    return much * (hash1(k, seed) - 0.5) * 2 * (1 - np.abs(w - k - 0.5) * 1.6)


def paint_skin(x, y, P):
    a = np.abs(x)
    v = 0.56 + 0.06 * (noise(P, 2.4, 3) - 0.5)
    for cx, cy, rx, ry, k in ((0, 115.4, 6.4, 1.7, 0.18), (8.6, 105.6, 3.0, 1.2, 0.20), (0, 107.0, 0.9, 3.2, 0.22), (0.2, 104.2, 1.5, 0.9, 0.22),
                              (3.0, 104.4, 1.0, 0.8, 0.12), (9.8, 101.6, 2.2, 2.2, -0.26), (2.7, 107.4, 0.9, 2.6, -0.42), (12.2, 112.0, 2.4, 3.6, -0.2),
                              (6.2, 113.6, 5.0, 0.8, -0.10), (5.2, 102.2, 1.6, 1.0, 0.10), (0, 97.6, 3.0, 0.5, -0.2)):
        v = v + k * bump(a, y, cx, cy, rx, ry)
    c = tones(SKIN, v)
    r = ((a - EYE[0]) / 5.3) ** 2 + ((y - EYE[1] - 0.16 * (a - EYE[0]) + 0.35) / 3.5) ** 2
    c = np.where((r < 0.9)[:, None], lerp(c, col(RING), 0.30), c)
    c = np.where((r < 0.56)[:, None], lerp(c, col(RING), 0.50), c)
    for pts in (((2.9, 105.6, 0.1), (5.6, 104.6, 0.26), (9.4, 105.8, 0.08)), ((4.6, 103.9, 0.05), (6.6, 103.7, 0.2), (8.8, 104.5, 0.05)), ((10.9, 108.9, 0.2), (12.4, 109.9, 0.05)), ((10.8, 107.6, 0.2), (12.4, 107.5, 0.05)),
                ((0.75, 110.2, 0.15), (1.15, 111.8, 0.32), (0.85, 113.6, 0.08)), ((0.0, 115.2, 0.22), (4.0, 115.5, 0.26), (7.6, 114.9, 0.05)),
                ((0.0, 113.9, 0.2), (2.6, 114.1, 0.24), (4.8, 113.8, 0.05)), FOLD, ((2.3, 106.6, 0.08), (2.7, 105.3, 0.22), (2.2, 104.9, 0.05)), ((0.9, 102.75, 0.05), (1.6, 102.6, 0.2), (2.2, 102.9, 0.05))):
        c = stroke(c, a, y, pts, SKIN["line"], 0.78)
    nostril = ((a - 2.5) / 1.1) ** 2 + ((y - 103.0) / 0.45) ** 2 < 1
    c = np.where(nostril[:, None], col(SKIN["line"]), c)
    rim = np.abs(((a - 3.2) / 1.6) ** 2 + ((y - 103.9) / 1.3) ** 2 - 1) < 0.22
    return np.where((rim & (a > 3.0) & (y > 103))[:, None], lerp(c, col(SKIN["line"]), 0.62), c)


def paint_eye(c, x, y):
    u, v = eye_axes(x, y)
    top, low = lids(u)
    heavy = 0.62 + 0.42 * np.clip(u + 0.5, 0, 1)
    lid = (v < top + heavy) & (v >= top) & (np.abs(u) < 1.03)
    crease = (np.abs(v - top - heavy - 0.55) < 0.16) & (np.abs(u - 0.1) < 0.8)
    under = (v > low - 0.3) & (v <= low) & (np.abs(u) < 0.98)
    c = np.where(crease[:, None], lerp(c, col(SKIN["line"]), 0.8), c)
    c = np.where((lid | under)[:, None], col(INK), c)
    open_ = (v < top) & (v > low) & (np.abs(u) < 1)
    white = np.where((v > top - 0.5)[:, None], col(WHITE["shade"]), col(WHITE["light"]))
    vein = (np.abs(u) > 0.62) & (np.abs(np.mod(v * 1.7 + u * 2.6 * np.sign(u), 1.0) - 0.5) < 0.10)
    white = np.where(vein[:, None], lerp(white, col(WHITE["vein"]), 0.55), white)
    white = np.where((u < -0.80)[:, None], col((206, 116, 100)), white)
    px, py = u * EYE_W + 0.25, v + 0.14
    r = np.hypot(px, py)
    iris = lerp(col(GOLD["low"]), col(GOLD["top"]), np.clip(py / 1.1 + 0.5, 0, 1))
    iris = np.where((r > 0.98)[:, None], col(GOLD["rim"]), iris)
    iris = np.where((v > top - 0.3)[:, None], iris * 0.7, iris)
    ball = np.where((r < 1.28)[:, None], iris, white)
    ball = np.where((r < 0.46)[:, None], col(INK), ball)
    shine = (np.abs(px * np.sign(x) - 0.62) < 0.26) & (np.abs(py - 0.26) < 0.2)
    ball = np.where(shine[:, None], 255.0, ball)
    return np.where(open_[:, None], ball, c)


def paint_mouth(c, x, y):
    a = np.abs(x)
    up, low = lips(a)
    inside = (y < up) & (y > low) & (a < 6.2)
    edge = (y < up + 0.42) & (y > low - 0.42) & (a < 6.6)
    c = np.where(((y <= low - 0.42) & (y > low - 1.3) & (a < 4.6))[:, None], col((184, 110, 88)), c)
    c = np.where(((y <= low - 1.3) & (y > low - 1.75) & (a < 3.6))[:, None], lerp(c, col(SKIN["deep"]), 0.7), c)
    c = np.where(edge[:, None], col(INK), c)
    mid = 98.5 - 0.004 * a ** 2
    k = np.mod(a + 0.72, 1.44) - 0.72
    tooth = np.where((y > mid)[:, None], col(IVORY["light"]), col(IVORY["base"]))
    tooth = np.where((y > up - 0.45)[:, None], col(IVORY["shade"]), tooth)
    tooth = np.where((np.abs(np.abs(k) - 0.72) < 0.14)[:, None], col((96, 58, 50)), tooth)
    fang = np.abs(a - 3.5) < 0.95 * np.clip((y - low + 0.1) / 2.3, 0, 1)
    seam = np.abs(y - mid) < 0.15
    tooth = np.where((seam & ~fang)[:, None], col((70, 36, 36)), tooth)
    rim = (np.abs(np.abs(a - 3.5) - 1.02 * np.clip((y - low + 0.2) / 2.3, 0, 1)) < 0.15) & (y < up)
    tooth = np.where(fang[:, None], col(IVORY["light"]), np.where(rim[:, None], col((70, 36, 36)), tooth))
    return np.where(inside[:, None], tooth, c)


def front(P, x, y):
    a = np.abs(x)
    c = paint_skin(x, y, P)
    c = paint_eye(c, x, y)
    c = paint_mouth(c, x, y)
    for locks, seed, lift in ((BROW, 90, 0.02), (STACHE, 80, 0.05)):
        k = comb(locks, a, y, seed, lift)
        c = np.where((k[:, 3] > 0)[:, None], k[:, :3], c)
    fuzz = y < beardline(a) + ragged(x, 71, 0.6)
    _, low = lips(a)
    fuzz &= ~((y > low - 1.35) & (a < 5.0))
    c = np.where(fuzz[:, None], strands(y, x * 0.9 + 0.05 * y * np.sign(x), 5, 1.15, 0.02), c)
    mop = y > hairline(a) + ragged(x, 72, 0.7)
    return np.where(mop[:, None], strands(y, x * (1 - 0.02 * (y - 117)), 6, 0.95, 0.03), c)


def profile(P, z, y):
    v = 0.52 + 0.06 * (noise(P, 2.4, 4) - 0.5) + 0.18 * bump(z, y, -8, 105.6, 2.4, 1.3) - 0.22 * bump(z, y, -5.5, 101.8, 3.0, 2.0)
    v = v - 0.16 * bump(z, y, -6.0, 111.5, 2.4, 2.2)
    c = tones(SKIN, v)
    burn = (z > -6.6 + 0.10 * (y - 104) + ragged(y, 73, 0.5)) & (y > 100)
    jaw = y < 101.4 + 0.75 * (z + 8.5) + ragged(z, 74, 0.8)
    top = y > 113.6 + ragged(z, 75, 0.8) - 0.5 * (z + 7)
    c = np.where((burn | jaw)[:, None], strands(y, z * 1.0 - 0.12 * y, 7, 1.1, 0.0), c)
    return np.where(top[:, None], strands(z, y * 1.0 - 0.25 * z, 8, 1.0, 0.03), c)


def visage(t):
    P, x, y, z = t.P, t.P[:, 0], t.P[:, 1], t.P[:, 2]
    side = np.isin(t.F, (INDEX["east"], INDEX["west"]))
    up, down = t.F == INDEX["up"], t.F == INDEX["down"]
    into = np.where(up, y - 0.3, np.where(down, y + 0.3, y))
    c = front(P, np.where(side, x - np.where(t.F == INDEX["east"], 0.3, -0.3), x), into)
    flank = side & (np.abs(x) > width(y) - 0.8) & (z > -10.2)
    if flank.any():
        c[flank] = profile(P[flank], z[flank], y[flank])
    k = np.where(up, 1.04, np.where(down, 0.92, np.where(side & ~flank, 0.93, 1.0)))
    return c * (k * (1 + (grain(P) - 0.5) * 0.03))[:, None]


def rects(level):
    h, w = level.shape
    left = level != 0
    out = []
    while left.any():
        j, i = np.argwhere(left)[0]
        v = level[j, i]
        best = None
        run = w
        for jj in range(j, h):
            if level[jj, i] != v or not left[jj, i]:
                break
            n = 0
            while n < run and i + n < w and left[jj, i + n] and level[jj, i + n] == v:
                n += 1
            run = n
            area = run * (jj - j + 1)
            if best is None or area > best[0]:
                best = (area, run, jj - j + 1)
        _, n, m = best
        left[j:j + m, i:i + n] = False
        out.append((i, j, n, m, v))
    return out


def relief(g):
    cw, ch = CELL
    nx, ny = int(round(13.0 / cw)), int(round((TOP - LOW) / ch))
    x = (np.arange(nx) + 0.5) * cw
    y = LOW + (np.arange(ny) + 0.5) * ch
    X, Y = np.meshgrid(x, y)
    level = np.round(height(X, Y) / STEP).astype(int)
    level[X > np.round(width(Y) / cw) * cw] = 0
    for i, j, n, m, v in rects(level):
        z = v * STEP + OFF[0]
        size = (n * cw, m * ch, z - BACK)
        centre = i == 0
        for sx in (1, -1) if not centre else (0,):
            ox = i * cw + OFF[2] if sx >= 0 else -(i + n) * cw - OFF[2]
            wide = size[0]
            if centre:
                ox, wide = -n * cw - OFF[2], 2 * (n * cw + OFF[2])
            g.box("head", (ox, LOW + j * ch + OFF[1], -z), (wide, size[1], size[2]), visage, dens=DENS, only=("north", "east", "west", "up", "down"))


SKULL = ((93.9, 96.0, 7.4, -7.6, 1.0), (96.0, 98.6, 9.9, -7.9, 5.0), (98.6, 101.6, 11.45, -8.0, 8.0), (101.6, 116.0, 12.25, -7.9, 9.6), (116.0, 119.3, 11.6, -7.4, 9.0))


def skull(g):
    for y0, y1, w, z0, z1 in SKULL:
        g.box("head", (-w, y0, z0), (2 * w, y1 - y0, z1 - z0), visage, dens=3.0, only=("east", "west", "up", "down"))


def ear_paint(sx):
    def f(t):
        z, y = t.P[:, 2], t.P[:, 1]
        c = tones(SKIN, 0.50 + 0.12 * (y - 107.6) / 3 - 0.10 * (z > -0.2))
        out = t.F == INDEX["east" if sx > 0 else "west"]
        r = np.hypot((z + 1.4) / 1.25, (y - 107.6) / 2.5)
        c = np.where((out & (np.abs(r - 0.72) < 0.16))[:, None], col(SKIN["line"]), c)
        return np.where((out & (r < 0.56))[:, None], col(SKIN["deep"]), c)
    return f


def ears(g):
    for sx in (1, -1):
        paint = ear_paint(sx)
        for y0, y1, z0, z1, x1 in ((104.2, 106.0, -2.7, -0.4, 13.6), (106.0, 109.2, -3.1, 0.7, 14.5), (109.2, 110.9, -2.6, 0.2, 14.0)):
            g.box("head", (12.0 if sx > 0 else -x1, y0, z0), (x1 - 12.0, y1 - y0, z1 - z0), paint, dens=DENS, keep=True)


def comb(locks, x, y, seed, lift=0.0, ink=0.26):
    c = np.zeros((len(x), 4))
    for n, pts in enumerate(locks):
        e, s, side = along(x, y, pts, 0.10, 5.0 + n)
        on = e > 0
        v = 0.40 + 0.10 * float(hash1(n, seed)[0]) + 0.22 * side + 0.24 * np.exp(-((s - 0.32) / 0.14) ** 2) + lift
        rib = (np.abs(np.abs(side - 0.1 * np.sin(s * 9 + n)) - 0.36) < 0.10) & (e > ink * 1.6) & (s > 0.08) & (s < 0.8)
        k = np.where(((e < ink) | rib)[:, None], col(JET["line"]), tones(JET, v))
        c[on, :3], c[on, 3] = k[on], 255
    return c


def tufts(locks, sx, seed, lift=0.0):
    return lambda t: comb(locks, t.P[:, 0] * sx, t.P[:, 1], seed, lift)


def plate(g, bone, lo, hi, z, paint, share=None):
    g.box(bone, (lo[0], lo[1], z), (hi[0] - lo[0], hi[1] - lo[1], 0.1), paint, only=("north", "south"), dens=DENS, keep=True, twin=True)


def spread(locks, pad=0.6):
    p = np.vstack([curve(l) for l in locks])
    return (max(0.0, float((p[:, 0] - p[:, 2]).min()) - pad), float((p[:, 1] - p[:, 2]).min()) - pad,
            float((p[:, 0] + p[:, 2]).max()) + pad, float((p[:, 1] + p[:, 2]).max()) + pad)


def fringe(g, name, sx, locks, z, yaw, tilt, seed, lift=0.0, layers=1, pivot=None):
    x0, y0, x1, y1 = spread(locks)
    at = pivot or (0.0, y1, z)
    g.bone(name, "head", at, (tilt, -sx * yaw, 0))
    for n in range(layers):
        plate(g, name, (x0 if sx > 0 else -x1, y0), (x1 if sx > 0 else -x0, y1), z + 0.55 * n, tufts(locks[n:], sx, seed + n, lift - 0.12 * n))


def whiskers(g):
    for k, sx in enumerate((-1, 1)):
        fringe(g, f"stache{k}", sx, STACHE, -15.1, 21, -2, 80, 0.05, 1, (0.0, 101.4, -15.1))
        fringe(g, f"brow{k}", sx, BROW, -14.7, 17, 0, 90, 0.02, 1, (0.6 * sx, 111.0, -14.7))
        fringe(g, f"bang{k}", sx, BANGS[sx], -13.3, 14, 0, 100, 0.06, 1, (0.0, 118.6, -13.3))


def bundle(length, width_, seed, **more):
    kw = dict(gap=2.7, wide=5.4, sway=2.6, short=0.66, taper=0.8, dense=3, full=length * 0.5, crown=0.45, ink=0.32, bias=0.0)
    kw.update(more)
    return hair((0, 2, 0), (0, -1, 0), (1, 0, 0), length, width_, JET, seed=seed, **kw)


BEARD = [bundle(29, 9, 620 + v, crown=0.75) for v in range(2)]
SHORT = [bundle(11, 9, 630 + v) for v in range(2)]
BEARD_CORE = [Blob((0, 93.4, -8.6), (6.2, 3.8, 4.4), tag="beard"), Blob((0, 88.6, -9.6), (4.7, 6.4, 3.6), tag="beard"),
              Blob((0, 81.6, -10.8), (2.7, 6.6, 2.4), tag="beard")]
BEARD_ROOTS = (("long", 0.0, 94.8, -13.2, -8, 0), ("long", -3.2, 95.2, -12.6, -7, 20), ("long", 3.2, 95.2, -12.6, -7, -20), ("long", 0.0, 94.0, -9.6, -3, 0),
               ("short", -7.2, 96.0, -10.8, -6, 34), ("short", 7.2, 96.0, -10.8, -6, -34), ("short", -10.2, 97.8, -7.4, -4, 60), ("short", 10.2, 97.8, -7.4, -4, -60),
               ("short", -12.0, 100.2, -3.6, -2, 84), ("short", 12.0, 100.2, -3.6, -2, -84))


def beard_paint(t):
    c = strands(t.P[:, 1], np.arctan2(t.P[:, 0], -t.P[:, 2] - 4) * 7.5, 9, 1.0, -0.06)
    return c


def beard(g, dens, fine, phase):
    g.bone("beard", "head", (0, 99, -8))
    g.loft("beard", BEARD_CORE, 76, 97, beard_paint, step=2.2, cost=4.0, most=4, least=0.75, phase=phase, dens=dens, **fine)
    for k, (kind, x, y, z, rx, ry) in enumerate(BEARD_ROOTS):
        at = (x, y, z)
        g.bone(f"beard{k}", "beard", at, (rx, ry, 0))
        if kind == "long":
            SD.card(g, f"beard{k}", at, 11, -29, 1.6, BEARD[k % 2], ("beard", k % 2), dens=dens, axis="y")
        else:
            SD.card(g, f"beard{k}", at, 10, -11, 1.6, SHORT[k % 2], ("short", k % 2), dens=dens, axis="y")


CREST = [hair((0, 0, -1), (0, 0, 1), (1, 0, 0), 29, 8.4, JET, seed=660 + v, gap=2.4, wide=5.0, sway=2.4, short=0.5, taper=0.72, dense=3, full=11,
              crown=0.75, ink=0.32, bias=-0.03) for v in range(4)]
CREST_ROWS = ((((-9.0, 115.2, -6.8, -46), (-6.4, 117.0, -8.6, -28), (-3.4, 117.4, -9.8, -12), (0.0, 116.6, -10.0, 0), (3.4, 117.4, -9.8, 12), (6.4, 117.0, -8.6, 28),
                (9.0, 115.2, -6.8, 46)), (46, -24, -24)),
              (((-9.2, 119.0, -5.0, -48), (-4.8, 121.4, -6.6, -24), (0.0, 122.0, -7.4, 5), (4.8, 121.4, -6.6, 24), (9.2, 119.0, -5.0, 48)), (38, -14, -20)),
              (((-7.6, 120.6, 0.6, -40), (7.6, 120.6, 0.6, 40), (-2.8, 122.4, -1.0, -12), (2.8, 122.4, -1.0, 14)), (26, -14, -26)),
              (((-7.6, 119.8, 5.4, -28), (0.0, 121.2, 4.6, 0), (7.6, 119.8, 5.4, 28)), (6, -20, -24)))
CUTS = (-0.5, 7, 15, 28)


def crest(g, dens):
    n = 0
    for spots, bends in CREST_ROWS:
        for x, y, z, yaw in spots:
            at, parent, v = (x, y, z), "head", n % 4
            for i, bend in enumerate(bends):
                name = f"crest{n}" + "abc"[i]
                pivot = (x, y, z + (CUTS[i] if i else 0))
                g.bone(name, parent, pivot, (bend, yaw, -yaw * 0.35) if i == 0 else (bend, 0, 0))
                SD.card(g, name, at, 14.4, CUTS[i], CUTS[i + 1], CREST[v], ("crest", v, i), dens=dens)
                parent = name
            n += 1
