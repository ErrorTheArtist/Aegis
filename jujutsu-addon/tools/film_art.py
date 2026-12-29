import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import paint as P
import record_art as A

WHITE = (255, 255, 255)
PANE = (320, 208)
PUPIL = 0.30
FRAME = 0.045
IRIS = [(0, (2, 4, 26)), (0.16, (6, 18, 88)), (0.36, (16, 70, 206)), (0.56, (46, 150, 255)), (0.76, (134, 218, 255)), (0.92, (226, 248, 255)), (1, WHITE)]
GLASS = [(0, (8, 12, 44)), (0.30, (32, 62, 170)), (0.58, (92, 168, 255)), (0.82, (206, 236, 255)), (1, WHITE)]
VIOLET = [(0, (18, 8, 48)), (0.30, (84, 36, 176)), (0.58, (172, 118, 255)), (0.82, (234, 214, 255)), (1, WHITE)]
GILT = [(0, (30, 16, 26)), (0.30, (134, 78, 60)), (0.58, (246, 182, 104)), (0.82, (255, 234, 190)), (1, WHITE)]


def iris(n):
    x, y = P.grid(n)
    r, a = np.hypot(x, y), np.arctan2(y, x) / P.TAU
    bend = (P.fbm(a * 10, r * 3, 501, 4, 10, 8) - 0.5) * 0.05
    long = P.ridge(P.fbm((a + bend) * 70, r * 2.4, 503, 4, 70, 8)) ** 2.2
    fine = P.ridge(P.fbm((a + bend) * 160, r * 5, 507, 3, 160, 8)) ** 2.6
    cloud = P.fbm(a * 14, r * 6, 511, 5, 14, 12)
    inner = np.exp(-((r - PUPIL) / 0.10) ** 2)
    ruff = np.exp(-((r - 0.47 - (cloud - 0.5) * 0.10) / 0.035) ** 2)
    v = 0.20 + long * 0.42 + fine * 0.20 + inner * 0.55 + ruff * 0.24 + (cloud - 0.5) * 0.34
    v = v * (0.40 + 0.72 * P.step(1.0, 0.66, r)) * (0.55 + 0.45 * P.step(PUPIL * 0.94, PUPIL * 1.10, r))
    v = v * (1 - 0.86 * P.step(0.86, 0.985, r))
    v = v + 0.16 * np.clip(-y, 0, 1) * P.step(1.0, 0.7, r)
    rgb = P.ramp(np.clip(v, 0, 1), IRIS)
    rng = np.random.default_rng(12)
    spark = np.zeros((n, n))
    for _ in range(150):
        q, s, k = rng.uniform(0, P.TAU), rng.uniform(0.36, 0.88), rng.uniform(0.3, 1.0)
        spark += np.exp(-(((x - math.cos(q) * s) ** 2 + (y - math.sin(q) * s) ** 2) / (0.0052 * (0.4 + k)) ** 2)) * k
    rgb = np.clip(rgb + np.clip(spark, 0, 1)[..., None] * 255, 0, 255)
    return P.rgba(rgb, P.step(PUPIL * 0.965, PUPIL * 1.01, r) * P.step(1.0, 0.985, r))


def veil(n):
    x, y = P.grid(n)
    r, a = np.hypot(x, y), np.arctan2(y, x) / P.TAU
    ray = P.fbm(a * 48, r * 1.2, 521, 4, 48, 4)
    k = np.clip((ray - 0.52) * 5, 0, 1) * np.exp(-((r - PUPIL * 1.05) / 0.30) ** 2) * P.step(PUPIL, PUPIL * 1.06, r)
    ring = np.exp(-((r - PUPIL * 1.05) / 0.016) ** 2)
    k = np.clip(k * 0.85 + ring * 0.9, 0, 1) * P.step(1, 0.9, r)
    return P.rgba(P.ramp(np.clip(0.42 + k * 0.6, 0, 1), IRIS), k)


def lid_edge(x, top):
    k = np.clip(np.abs(x), 0, 1)
    arch = np.sqrt(np.clip(1 - k ** 2.3, 0, 1))
    return arch * (0.92 if top else 0.74) - (0.10 * x if top else -0.05 * x)


def sclera(w, h):
    x, y = P.grid(w, h)
    y = -y
    n = P.fbm(x * 6 + 8, y * 4 + 8, 531, 5, 16, 16)
    r = np.hypot(x * w / h, y)
    shade = 0.80 - 0.60 * np.abs(x) ** 2.2 - 0.62 * P.step(0.10, 1.0, y) - 0.20 * P.step(-0.45, -1.0, y) + (n - 0.5) * 0.08
    vein = P.ridge(P.fbm(x * 7 + 9, y * 6 + 9, 537, 5, 20, 20)) ** 20 * P.step(0.62, 1.0, np.abs(x)) * 0.10
    glow = np.exp(-((r - 0.78) / 0.16) ** 2) * 0.22
    rgb = P.ramp(np.clip(shade - vein + glow, 0, 1), [(0, (4, 6, 24)), (0.35, (48, 68, 142)), (0.7, (158, 190, 240)), (1, (240, 249, 255))])
    rgb = rgb * (P.step(1.0, 0.72, np.abs(x)) * P.step(1.0, 0.80, np.abs(y)))[..., None]
    return P.rgba(rgb, (r > 0.70).astype(float))


def lashes(w, h, top):
    img = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(img)
    rng = np.random.default_rng(41 if top else 43)
    count = 74 if top else 46
    for i in range(count):
        u = -0.96 + 1.92 * (i + rng.uniform(-0.35, 0.35)) / (count - 1)
        e = float(lid_edge(np.array(u), top))
        long = (0.44 if top else 0.17) * (0.62 + 0.38 * math.cos(u * 1.2)) * rng.uniform(0.66, 1.18)
        lean = u * 0.62 + rng.uniform(-0.07, 0.07)
        pts = []
        for s in np.linspace(0, 1, 14):
            px = u + lean * long * (0.35 * s + 0.45 * s * s)
            py = e + 0.01 - long * 0.30 * math.sin(s * math.pi * 0.72) + long * 0.66 * s * s
            pts.append(((px + 1) / 2 * w, ((-py if top else py) + 1) / 2 * h))
        for j, (p, q) in enumerate(zip(pts, pts[1:])):
            wide = (w / 150 if top else w / 260) * (1 - j / 13.5) ** 0.8
            d.line([p, q], fill=255, width=max(1, round(wide)))
    return np.asarray(img.filter(ImageFilter.GaussianBlur(w / 1600)), float) / 255


def lid(w, h, top):
    k = 2
    x, y = P.grid(w * k, h * k)
    v = -y if top else y
    edge = lid_edge(x, top)
    solid = np.clip((v - edge) / 0.006 + 0.5, 0, 1)
    shade = np.exp(-np.clip(edge - v, 0, 9) / (0.12 if top else 0.05)) * (0.62 if top else 0.35) * (v < edge)
    rim = np.exp(-((v - edge - 0.010) / 0.012) ** 2) * (np.abs(x) < 0.985)
    fold = np.exp(-((v - edge - 0.20 + 0.06 * np.abs(x)) / 0.026) ** 2) * P.step(0.98, 0.6, np.abs(x)) * (1.0 if top else 0.25)
    rgb = np.zeros((h * k, w * k, 3)) + np.array((1, 1, 5))
    rgb = rgb + (fold * 0.6)[..., None] * np.array((30, 46, 104)) + (rim * solid)[..., None] * np.array((96, 132, 200))
    al = np.maximum(solid, shade)
    lash = lashes(w * k, h * k, top)
    tone = P.ramp(np.clip(0.50 + 0.5 * P.fbm(x * 12 + 14, y * 6 + 8, 541, 3, 30, 20), 0, 1), [(0, (74, 100, 170)), (0.5, (196, 218, 252)), (1, WHITE)])
    rgb = rgb * (1 - lash[..., None]) + tone * lash[..., None]
    return P.shrink(P.rgba(np.clip(rgb, 0, 255), np.maximum(al, lash)), k)


def depths(n):
    x, y = P.grid(n)
    rng = np.random.default_rng(91)
    out = np.zeros((n, n))
    for _ in range(220):
        a, r, s = rng.uniform(0, P.TAU), rng.uniform(0, 0.96) ** 0.7, rng.uniform(0.003, 0.009)
        out += np.exp(-((x - math.cos(a) * r) ** 2 + (y - math.sin(a) * r) ** 2) / s ** 2) * rng.uniform(0.3, 1)
    dust = np.clip((P.fbm(x * 4 + 8, y * 4 + 8, 561, 5, 16, 16) - 0.45) * 2.4, 0, 1) * 0.30
    k = np.clip(out + dust, 0, 1) * P.step(1, 0.7, np.hypot(x, y))
    return P.rgba(P.ramp(np.clip(0.25 + k, 0, 1), IRIS), k)


def glint(n):
    x, y = P.grid(n)
    a = np.exp(-(((x + 0.36) / 0.20) ** 2 + ((y + 0.42) / 0.26) ** 2) ** 2)
    a = a * (0.72 + 0.28 * P.step(-0.10, -0.60, y))
    b = np.exp(-(((x - 0.40) / 0.09) ** 2 + ((y - 0.38) / 0.09) ** 2) ** 2) * 0.55
    c = np.exp(-(((x + 0.10) / 0.05) ** 2 + ((y + 0.62) / 0.05) ** 2) ** 2) * 0.6
    return P.rgba(np.ones((n, n, 1)) * np.array(WHITE), np.clip(a + b + c, 0, 1) * 0.92)


def wall(w, h, seed, stops, much):
    line = P.tiled(w, h, seed, 60, 3, 4)
    wide = P.tiled(w, h, seed + 7, 14, 2, 4)
    slow = P.tiled(w, h, seed + 13, 6, 6, 5)
    k = np.clip((line - 0.50) * 4.2, 0, 1) * np.clip(wide * 1.6 - 0.35, 0, 1) + np.clip((slow - 0.50) * 2.0, 0, 1) * 0.40
    k = np.clip(k * much, 0, 1)
    return P.rgba(P.ramp(np.clip(0.15 + k * 0.9, 0, 1), stops), np.clip(k * 1.15, 0, 1))


def dash(w, h, stops):
    x, y = P.grid(w, h)
    t = (y + 1) / 2
    k = np.exp(-(x / 0.26) ** 2) * np.sin(np.pi * np.clip(t, 0, 1)) ** 0.8
    halo = np.exp(-(x / 0.55) ** 2) * np.sin(np.pi * t) * 0.35
    return P.rgba(P.ramp(np.clip(0.35 + k * 0.7, 0, 1), stops), np.clip(k + halo, 0, 1) * (np.abs(x) < 0.97))


def gate(n):
    x, y = P.grid(n)
    r, a = np.hypot(x, y), np.arctan2(y, x) / P.TAU
    ray = P.fbm(a * 40, r * 0.6, 551, 4, 40, 4)
    k = np.exp(-(r / 0.16) ** 2) + np.exp(-(r / 0.34) ** 1.4) * 0.55 + np.clip((ray - 0.5) * 3, 0, 1) * np.exp(-(r / 0.42) ** 2) * 0.7
    k = np.clip(k, 0, 1) * P.step(1, 0.8, r)
    return P.rgba(P.ramp(np.clip(0.35 + k * 0.8, 0, 1), GLASS), k)


W, H, K = PANE[0], PANE[1], 2


def drawn(f, soft=0.8):
    img = Image.new("L", (W * K, H * K), 0)
    f(ImageDraw.Draw(img))
    return np.asarray(img.filter(ImageFilter.GaussianBlur(soft)), float) / 255


def spots():
    x, y = np.meshgrid((np.arange(W * K) + 0.5) / K, (np.arange(H * K) + 0.5) / K)
    return x, y


def path(d, pts, fill=255, wide=2.0):
    d.line([(a * K, b * K) for a, b in pts], fill=round(fill), width=max(1, round(wide * K)), joint="curve")


def wave():
    x, y = spots()
    foam = P.fbm(x / 22, y / 22, 601, 5, 20, 14)

    def f(d):
        for i in range(26):
            s = i / 25
            pts = []
            for q in np.linspace(0, 1, 60):
                a = -0.2 + q * 4.3
                r = (76 - s * 60) * (1 - q * 0.42)
                pts.append((178 + math.cos(a + 2.75) * r * 1.35 + s * 14, 112 + math.sin(a + 2.75) * r - s * 4))
            path(d, pts, 235 - 150 * abs(s - 0.35), 1.3)
        for i in range(12):
            path(d, [(u, 156 + i * 4.4 + math.sin(u / 26 + i * 0.7) * (5 - i * 0.2)) for u in range(0, 321, 4)], 190 - i * 8, 1.2)
    crest = np.exp(-(((x - 214) / 62) ** 2 + ((y - 66) / 26) ** 2)) * np.clip((foam - 0.46) * 6, 0, 1)
    moon = (np.hypot(x - 62, y - 52) < 23) * 0.8
    return drawn(f) + crest + moon


def city():
    x, y = spots()
    rng = np.random.default_rng(7)

    def f(d):
        at = -6
        while at < W:
            w, h = rng.uniform(15, 34), rng.uniform(34, 122)
            d.rectangle([at * K, (150 - h) * K, (at + w) * K, 150 * K], fill=46, outline=150, width=K)
            if h > 90:
                path(d, [(at + w / 2, 150 - h), (at + w / 2, 132 - h)], 220, 1.2)
            for wx in np.arange(at + 4, at + w - 4, 5):
                for wy in np.arange(156 - h, 146, 6.5):
                    if rng.random() < 0.48:
                        d.rectangle([wx * K, wy * K, (wx + 2.4) * K, (wy + 3.2) * K], fill=int(rng.uniform(150, 255)))
            at += w + rng.uniform(-3, 4)
    a = drawn(f, 0.5)
    low = np.flipud(a)
    n = round((H - 150) * K)
    out = a.copy()
    mirror = a[150 * K - 2 * n:150 * K][::-1][::2][:n]
    out[150 * K:150 * K + len(mirror)] = mirror * 0.45 * (0.6 + 0.4 * np.sin(y[150 * K:150 * K + len(mirror)] * 1.9))
    return out + np.exp(-((y - 150) / 26) ** 2) * 0.22 * (y < 150) + low * 0


def gaze():
    x, y = spots()
    u, v = (x - 160) / 118, (y - 104) / 62
    edge = 1 - np.abs(u) ** 1.9
    inside = np.abs(v) < edge * 0.86
    r, a = np.hypot(u * 118 / 62, v), np.arctan2(v, u) / P.TAU
    fibre = P.ridge(P.fbm(a * 40, r * 3, 611, 4, 40, 8)) ** 2
    ball = (r < 0.74) * (0.10 + 0.42 * fibre) * (r > 0.28) + np.exp(-((r - 0.74) / 0.03) ** 2) + np.exp(-((r - 0.28) / 0.03) ** 2)
    rim = np.exp(-((np.abs(v) - np.clip(edge, 0, 1) * 0.86) / 0.035) ** 2) * (np.abs(u) < 1.0)
    rays = np.clip(np.cos(a * P.TAU * 24), 0, 1) ** 8 * P.step(1.25, 1.4, r) * np.exp(-(r - 1.3) / 0.35) * ~inside
    return inside * (ball + 0.05) + rim + np.clip(rays, 0, 1) * 0.55


def tree():
    rng = np.random.default_rng(5)

    def grow(d, x, y, a, n, w, s, flip):
        if n < 3:
            return
        q = (x + math.cos(a) * n, y - math.sin(a) * n * flip)
        path(d, [(x, y), q], 120 + 13 * s, w)
        for k in (-1, 1):
            grow(d, *q, a + k * rng.uniform(0.22, 0.62), n * rng.uniform(0.70, 0.86), max(0.7, w * 0.68), s + 1, flip)

    def f(d):
        grow(d, 160, 118, math.pi / 2, 29, 7.0, 0, 1)
        grow(d, 160, 118, math.pi / 2, 20, 6.0, 0, -1)
    x, y = spots()
    return drawn(f, 0.7) + np.exp(-(np.hypot((x - 160) / 84, (y - 62) / 52)) ** 2) * 0.24


def neurons():
    rng = np.random.default_rng(19)
    at = [(rng.uniform(16, 304), rng.uniform(14, 194), rng.uniform(3, 8)) for _ in range(17)]

    def f(d):
        for i, (x, y, r) in enumerate(at):
            near = sorted(at, key=lambda q: math.hypot(q[0] - x, q[1] - y))[1:5]
            for q in near:
                path(d, P.jag(rng, (x, y), q[:2], 0.05, 5, 1.1), 150, 1.1)
            for _ in range(7):
                a, n = rng.uniform(0, P.TAU), rng.uniform(10, 30)
                path(d, P.jag(rng, (x, y), (x + math.cos(a) * n, y + math.sin(a) * n), 0.08, 4, 1.1), 110, 0.9)
            d.ellipse([(x - r) * K, (y - r) * K, (x + r) * K, (y + r) * K], fill=255)
    a = drawn(f, 0.8)
    return a + P.blur(a, 9) * 0.8


def moons():
    x, y = spots()
    out = np.zeros_like(x)
    n = P.fbm(x / 12, y / 12, 621, 5, 30, 20)
    for i in range(7):
        k = i - 3
        cx, cy, r = 160 + k * 42, 146 - (9 - k * k) * 9.0, 15 + (3 - abs(k)) * 3.2
        q = np.hypot(x - cx, y - cy) / r
        side = (x - cx) / r
        dark = np.abs(k) / 3
        lit = side * np.sign(-k if k else 1) > (-1 + 2 * dark) * np.sqrt(np.clip(1 - ((y - cy) / r) ** 2, 0, 1)) if k else np.ones_like(x, bool)
        out += (q < 1) * np.where(lit, 0.12 + 0.95 * np.clip(n - 0.18, 0, 1), 0.05) + np.exp(-((q - 1) / 0.05) ** 2) * 0.6
    return out + np.exp(-((np.hypot((x - 160) / 150, (y - 186) / 118) - 1) / 0.006) ** 2) * 0.4


def galaxy():
    x, y = spots()
    u, v = (x - 160) / 130, (y - 104) / 62
    u, v = u * 0.95 + v * 0.30, v * 0.95 - u * 0.30
    r, a = np.hypot(u, v), np.arctan2(v, u)
    n = P.fbm(x / 14, y / 14, 631, 5, 30, 20)
    arm = np.clip(np.cos(2 * a - np.log(np.maximum(r, 0.02)) * 5.2) * 0.5 + 0.5, 0, 1) ** 2.6
    s = (np.random.default_rng(3).random(x.shape) > 0.9975) * 1.0
    return arm * np.exp(-(r / 0.62) ** 2) * (0.35 + 1.15 * n) + np.exp(-(r / 0.13) ** 2) * 1.2 + P.blur(s, 1.0) * 5


def helix():
    def f(d):
        for i in range(52):
            t = i / 51
            x = 8 + t * 304
            a = t * P.TAU * 2.4
            y0, y1 = 104 + math.sin(a) * 60, 104 - math.sin(a) * 60
            path(d, [(x, y0), (x, y1)], 70 + 60 * abs(math.cos(a)), 1.6)
            for y, z in ((y0, math.cos(a)), (y1, -math.cos(a))):
                r = 4.4 + z * 2.0
                d.ellipse([(x - r) * K, (y - r) * K, (x + r) * K, (y + r) * K], fill=round(190 + 65 * z))
        for s in (1, -1):
            path(d, [(8 + t * 304, 104 + s * math.sin(t * P.TAU * 2.4) * 60) for t in np.linspace(0, 1, 160)], 220, 2.2)
    a = drawn(f, 0.7)
    return a + P.blur(a, 6) * 0.5


def peaks():
    x, y = spots()
    out = np.zeros_like(x)
    sun = np.hypot(x - 208, y - 62)
    out += (sun < 30) * 0.95 + np.exp(-(np.maximum(sun - 30, 0) / 22)) * 0.40
    for i, base in enumerate((92, 118, 146, 172)):
        ridge = base - (P.fbm(x / 70 + i * 3.3, np.zeros_like(x) + 0.5, 641 + i, 6, 40, 4) - 0.42) * (120 - i * 16)
        body = y > ridge
        snow = np.clip((P.fbm(x / 9 + (y - ridge) / 30, y / 26, 651 + i, 4, 60, 20) - 0.42) * 4, 0, 1) * np.exp(-(y - ridge) / 26)
        out = np.where(body, 0.07 + 0.05 * i + snow * 0.75 + np.exp(-((y - ridge) / 1.4) ** 2) * 0.75, out)
    return out


SAYINGS = ("無限理法界氏", "領域展開無量空", "理心応瞬目眼", "断絶界定術式", "天地空章墜光", "世生死戦殺伝", "蒼赫茈虚空無", "呪術師条家定")


def script():
    a = np.zeros((H * K, W * K))
    rng = np.random.default_rng(8)
    for i in range(9):
        words = [c for c in SAYINGS[i % len(SAYINGS)] if ord(c) in A_LETTERS]
        size = rng.uniform(19, 26) * K
        cx = (22 + i * 34.5) * K
        a = np.maximum(a, A.glyphs("".join(words * 2)[:8], A.BOKU, size, W * K, H * K, cx, H * K / 2 + rng.uniform(-22, 22) * K, 0.10, True) * rng.uniform(0.45, 1.0))
    return a


def pulse():
    x, y = spots()
    out = np.zeros_like(x)
    for i in range(7):
        env = np.exp(-((x - 160) / 74) ** 2) * (62 - i * 7.5) + 3
        line = 104 + env * np.sin(x / (5.0 + i * 1.7) + i * 1.1) * np.cos(x / 31 + i)
        slope = np.gradient(line, axis=1) * K
        out += np.exp(-((y - line) / (0.9 * np.sqrt(1 + slope ** 2))) ** 2) * (1.0 - i * 0.10)
    grid = ((np.abs(x % 20 - 10) < 0.35) | (np.abs(y % 20 - 10) < 0.35)) * 0.14
    return out + grid


def proof():
    x, y = spots()

    def f(d):
        ring = lambda cx, cy, r, v=230, w=1.5: path(d, [(cx + math.cos(a) * r, cy + math.sin(a) * r) for a in np.linspace(0, P.TAU, 90)], v, w)
        ring(160, 104, 78)
        ring(160, 104, 39, 180, 1.1)
        for k in range(6):
            a = k * P.TAU / 6
            ring(160 + math.cos(a) * 39, 104 + math.sin(a) * 39, 39, 140, 1.0)
        for turn in (0, math.pi):
            path(d, [(160 + math.sin(turn + k * P.TAU / 3) * 78, 104 - math.cos(turn + k * P.TAU / 3) * 78) for k in (0, 1, 2, 0)], 240, 1.6)
        for k in range(72):
            a, n = k * P.TAU / 72, 88 if k % 6 else 94
            path(d, [(160 + math.cos(a) * 82, 104 + math.sin(a) * 82), (160 + math.cos(a) * n, 104 + math.sin(a) * n)], 170, 1.0)
        for s in (1, -1):
            for k in range(5):
                path(d, [(160 + s * 102, 40 + k * 30), (160 + s * (122 + 7 * (k % 3) * 3), 40 + k * 30)], 150, 1.6)
                path(d, [(160 + s * 102, 50 + k * 30), (160 + s * (112 + 9 * ((k + 1) % 3)), 50 + k * 30)], 110, 1.2)
    return drawn(f, 0.7) + np.exp(-(np.hypot(x - 160, y - 104) / 10) ** 2)


def flock():
    x, y = spots()
    rng = np.random.default_rng(27)
    cloud = np.clip((P.fbm(x / 60, y / 26, 661, 6, 20, 20) - 0.44) * 2.6, 0, 1) * 0.55

    def f(d):
        for _ in range(34):
            t = rng.random()
            cx, cy = 26 + t * 262 + rng.uniform(-16, 16), 160 - t * 116 + rng.uniform(-30, 30)
            s, b = 5 + t * 13, rng.uniform(-0.2, 0.75)
            for k in (-1, 1):
                path(d, [(cx + k * s * q, cy - math.sin(q * math.pi) * s * 0.42 - q * s * b * 0.6) for q in np.linspace(0, 1, 9)], 255, 0.9 + s * 0.10)
    return cloud + drawn(f, 0.6)


def bloom():
    x, y = spots()
    u, v = (x - 160) / 92, (y - 104) / 92
    r, a = np.hypot(u, v), np.arctan2(v, u)
    out = np.zeros_like(x)
    for i, (n, big, turn) in enumerate(((8, 1.0, 0.0), (8, 0.80, 0.39), (6, 0.56, 0.1), (6, 0.34, 0.6))):
        edge = big * (0.55 + 0.45 * np.abs(np.cos((a + turn) * n / 2)) ** 0.7)
        inside = r < edge
        vein = np.clip(np.cos((a + turn) * n * 5), 0, 1) ** 6 * 0.25
        out = np.where(inside, 0.04 + 0.05 * i + (r / edge) ** 4 * 0.26 + vein, out) + np.exp(-((r - edge) / 0.014) ** 2) * 0.9
    return out + np.exp(-(r / 0.09) ** 2)


def storm():
    x, y = spots()
    rng = np.random.default_rng(33)
    n = P.fbm(x / 46, y / 22, 671, 6, 20, 20)

    def f(d):
        for ax, bx, w in ((120, 92, 2.6), (206, 232, 2.0), (156, 168, 1.4)):
            main = P.jag(rng, (ax, 44), (bx, 162), 0.06, 7, 1.25)
            path(d, main, 255, w)
            for _ in range(4):
                p = main[int(rng.uniform(0.15, 0.7) * len(main))]
                path(d, P.jag(rng, p, (p[0] + rng.uniform(-46, 46), p[1] + rng.uniform(20, 52)), 0.07, 5, 1.2), 190, w * 0.5)
    bolt = drawn(f, 0.6)
    cloud = np.clip((n - 0.36) * 2.4, 0, 1) * np.exp(-((y - 34) / 34) ** 2) * 0.85
    sea = (y > 162) * (0.10 + 0.5 * np.clip((P.fbm(x / 26, y / 3.2, 677, 4, 30, 80) - 0.5) * 5, 0, 1))
    return bolt + P.blur(bolt, 10) * 0.9 + cloud + sea


def maze():
    rng = np.random.default_rng(6)

    def f(d):
        for k in range(1, 10):
            r = k * 10.0
            gaps = sorted(rng.uniform(0, P.TAU, 2))
            for a0, a1 in ((gaps[0] + 0.16, gaps[1] - 0.10), (gaps[1] + 0.16, gaps[0] + P.TAU - 0.10)):
                if a1 > a0:
                    path(d, [(160 + math.cos(a) * r, 104 + math.sin(a) * r) for a in np.linspace(a0, a1, 60)], 225, 1.9)
            for a in rng.uniform(0, P.TAU, 3 if k > 2 else 1):
                path(d, [(160 + math.cos(a) * r, 104 + math.sin(a) * r), (160 + math.cos(a) * (r + 10), 104 + math.sin(a) * (r + 10))] if k < 9 else [(0, 0), (0, 0)], 225, 1.9)
    x, y = spots()
    return drawn(f, 0.7) + np.exp(-(np.hypot(x - 160, y - 104) / 5) ** 2)


PICTURES = [(wave, GLASS), (city, GILT), (gaze, GLASS), (tree, VIOLET), (neurons, GLASS), (moons, GLASS), (galaxy, VIOLET), (helix, GLASS),
            (peaks, GILT), (script, GLASS), (pulse, VIOLET), (proof, GLASS), (flock, GLASS), (bloom, VIOLET), (storm, GLASS), (maze, GILT)]
A_LETTERS = set()


def letters():
    from fontTools.ttLib import TTFont
    A_LETTERS.update(TTFont(str(A.BOKU)).getBestCmap())


def pane(i):
    letters()
    f, stops = PICTURES[i]
    k = np.clip(f(), 0, 1.2)
    x, y = spots()
    k = np.clip(k + P.blur(np.clip(k, 0, 1), 5) * 0.42, 0, 1)
    side = np.minimum(np.minimum(x, W - x), np.minimum(y, H - y))
    sheen = np.clip(1 - np.abs((x + y * 0.9 - 150) / 46), 0, 1) * 0.10 + np.clip(1 - np.abs((x + y * 0.9 - 262) / 14), 0, 1) * 0.10
    rim = np.exp(-((side - 4.0) / 1.5) ** 2) * 0.95 + np.exp(-((side - 8.4) / 0.8) ** 2) * 0.35
    v = np.clip(k * P.step(5, 12, side) + sheen + rim, 0, 1)
    al = np.clip(0.42 + v * 0.75, 0, 1) * P.step(0.8, 2.6, side)
    return P.shrink(P.rgba(P.ramp(np.clip(0.06 + v * 0.95, 0, 1), stops), al), K)


if __name__ == "__main__":
    import sys
    from multiprocessing import get_context
    out = Image.new("RGB", (1340, 1500), (4, 5, 14))
    with get_context("fork").Pool(4) as pool:
        for i, img in enumerate(pool.map(pane, range(16), chunksize=1)):
            out.paste(img, (6 + i % 4 * 332, 6 + i // 4 * 216), img)
        jobs = [pool.apply_async(iris, (512,)), pool.apply_async(veil, (512,)), pool.apply_async(sclera, (512, 280)), pool.apply_async(lid, (512, 280, True)), pool.apply_async(lid, (512, 280, False)),
                pool.apply_async(wall, (256, 256, 701, GLASS, 1.0)), pool.apply_async(gate, (256,))]
        for j, (x, y) in zip(jobs, ((6, 880), (524, 880), (1042 - 200, 1200), (6, 1210), (424, 1210), (1050, 880), (1050, 1150))):
            img = j.get()
            out.paste(img, (x, y), img)
    out.save(sys.argv[1])
