import math
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

BLACK = np.array([9, 2, 7], float)
WINE = np.array([58, 4, 16], float)
CRIMSON = np.array([168, 10, 26], float)
RIM = np.array([255, 44, 38], float)
HOT = np.array([255, 196, 172], float)
GOLD = np.array([255, 214, 128], float)


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def lerp(a, b, k):
    k = np.asarray(k)[..., None]
    return a * (1 - k) + b * k


def lattice(seed, nx, ny):
    return np.random.default_rng(seed).random((ny, nx))


def noise(x, y, seed, nx=64, ny=64):
    g = lattice(seed, nx, ny)
    i, j = np.floor(x).astype(int), np.floor(y).astype(int)
    u, v = x - i, y - j
    u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v)
    i0, j0, i1, j1 = i % nx, j % ny, (i + 1) % nx, (j + 1) % ny
    return (g[j0, i0] * (1 - u) + g[j0, i1] * u) * (1 - v) + (g[j1, i0] * (1 - u) + g[j1, i1] * u) * v


def fbm(x, y, seed, octaves=4, wrap=None):
    out, amp, tot = 0.0, 1.0, 0.0
    for o in range(octaves):
        nx = wrap * 2 ** o if wrap else 64
        out = out + amp * noise(x * 2 ** o, y * 2 ** o + o * 5.7, seed * 31 + o, nx)
        tot += amp
        amp *= 0.5
    return out / tot


def grid(w, h):
    return np.meshgrid((np.arange(w) + 0.5) / w, (np.arange(h) + 0.5) / h)


def rgba(rgb, alpha):
    a = np.clip(alpha, 0, 1)
    out = np.dstack([np.clip(rgb, 0, 255), a * 255])
    return Image.fromarray(np.round(out).astype(np.uint8), "RGBA")


def over(a, b):
    out = a.copy()
    out.alpha_composite(b)
    return out


def fade(img, k):
    arr = np.asarray(img, float).copy()
    arr[..., 3] *= k
    return Image.fromarray(np.round(np.clip(arr, 0, 255)).astype(np.uint8), "RGBA")


def sunk(img, foot, k=1.0):
    arr = np.asarray(img, float).copy()
    _, v = grid(img.width, img.height)
    arr[..., 3] *= smooth(1.0, 1 - foot, v) * k
    return Image.fromarray(np.round(np.clip(arr, 0, 255)).astype(np.uint8), "RGBA")


def jag(rnd, a, b, rough, depth, grow=1.35):
    pts = [a, b]
    for level in range(depth):
        k = rough * grow ** level
        out = [pts[0]]
        for p, q in zip(pts, pts[1:]):
            dx, dy = q[0] - p[0], q[1] - p[1]
            n = math.hypot(dx, dy) or 1
            o = rnd.uniform(-1, 1) * n * k
            out += [((p[0] + q[0]) / 2 - dy / n * o, (p[1] + q[1]) / 2 + dx / n * o), q]
        pts = out
    return pts


def draw(d, pts, w0, w1, k=1.0):
    n = max(1, len(pts) - 1)
    for i, (p, q) in enumerate(zip(pts, pts[1:])):
        w = (w0 + (w1 - w0) * i / n) * k
        d.line([p, q], fill=255, width=max(1, round(w)))
        r = w / 2
        d.ellipse([q[0] - r, q[1] - r, q[0] + r, q[1] + r], fill=255)


def branches(rnd, main, count, reach, w0, w1, spread=(18, 46), level=1):
    out = [(main, w0, w1)]
    n = len(main)
    for _ in range(count):
        i = rnd.randint(n // 12, n * 4 // 5)
        p, q = main[max(0, i - 3)], main[min(n - 1, i + 3)]
        a = math.atan2(q[1] - p[1], q[0] - p[0]) + math.radians(rnd.choice([-1, 1]) * rnd.uniform(*spread))
        ln = reach * rnd.uniform(0.45, 1.0) * (1 - 0.45 * i / n)
        wide = (w0 + (w1 - w0) * i / n) * rnd.uniform(0.42, 0.66)
        limb = jag(rnd, main[i], (main[i][0] + math.cos(a) * ln, main[i][1] + math.sin(a) * ln), 0.07, 5)
        out.append((limb, wide, max(1.0, wide * 0.25)))
        if level and ln > reach * 0.5:
            out += branches(rnd, limb, 2, ln * 0.5, wide * 0.8, max(1.0, wide * 0.2), spread, 0)[1:]
    return out


def bolt_mask(w, h, lines, ss=3, wrap=False, inner=0.46):
    out = []
    for k in (1.0, inner):
        img = Image.new("L", (w * ss, h * ss), 0)
        d = ImageDraw.Draw(img)
        for pts, w0, w1 in lines:
            for dx in (-w, 0, w) if wrap else (0,):
                if k < 1 and max(w0, w1) * k < 0.55:
                    continue
                draw(d, [((x + dx) * ss, y * ss) for x, y in pts], w0, w1, ss * k)
        out.append(img)
    return out


def blurred(img, r, wrap=False):
    if not wrap:
        return np.asarray(img.filter(ImageFilter.GaussianBlur(r)), float) / 255
    w, h = img.size
    pad = int(r * 3) + 2
    big = Image.new("L", (w + pad * 2, h))
    big.paste(img.crop((w - pad, 0, w, h)), (0, 0))
    big.paste(img, (pad, 0))
    big.paste(img.crop((0, 0, pad, h)), (pad + w, 0))
    return np.asarray(big.filter(ImageFilter.GaussianBlur(r)), float)[:, pad:pad + w] / 255


def inked(masks, ss=3, rim=1.1, halo=6.0, glow=0.62, wrap=False):
    outer, inner = masks
    core = np.asarray(inner, float) / 255
    line = np.asarray(outer, float) / 255
    near = np.clip(np.maximum(line, blurred(outer, rim * ss, wrap) * 2.0), 0, 1)
    mid = np.clip(blurred(outer, halo * 0.45 * ss, wrap) * 1.9, 0, 1)
    far = np.clip(blurred(outer, halo * ss, wrap) * 2.4, 0, 1)
    rgb = lerp(CRIMSON, RIM, np.clip(mid * 0.9 + near * 0.5, 0, 1))
    rgb = lerp(rgb, HOT, line * 0.85)
    rgb = lerp(rgb, BLACK, core)
    alpha = np.maximum.reduce([line, near * 0.96, mid * 0.8, far * glow])
    pre = np.dstack([rgb * alpha[..., None], alpha * 255])
    h, w = core.shape
    small = pre.reshape(h // ss, ss, w // ss, ss, 4).mean((1, 3))
    a = small[..., 3:4] / 255
    return rgba(small[..., :3] / np.maximum(a, 1e-4), small[..., 3] / 255)


def strip(w, h, seed, wide=4.0, count=5, rough=0.05, reach=None, sag=None, taper=(1.0, 0.45), glow=0.55, rim=1.7, halo=5.0):
    rnd = random.Random(seed)
    main = jag(rnd, (1, h / 2 + rnd.uniform(-0.1, 0.1) * h), (w - 2, h / 2 + rnd.uniform(-0.12, 0.12) * h), rough, 7, 1.4)
    mean, far = h / 2, max(abs(y - h / 2) for _, y in main)
    main = [(x, mean + (y - mean) * min(1.0, 0.27 * h / far)) for x, y in main]
    lines = branches(rnd, main, count, reach or w * 0.26, wide * taper[0], wide * taper[1], (14, 34))
    if sag:
        lines = [([(x, y + sag(x / w) * h) for x, y in pts], a, b) for pts, a, b in lines]
    for i, (pts, a, b) in enumerate(lines):
        over = max(abs(y - mean) for _, y in pts)
        if i and over > 0.42 * h:
            y0 = pts[0][1]
            k = max(0.0, (0.42 * h - abs(y0 - mean)) / max(1e-6, over - abs(y0 - mean)))
            lines[i] = ([(x, y0 + (y - y0) * min(1.0, k)) for x, y in pts], a, b)
    img = inked(bolt_mask(w, h, lines), rim=rim, halo=halo, glow=glow)
    u, v = grid(w, h)
    a = np.asarray(img, float).copy()
    a[..., 3] *= smooth(0, 0.02, u) * smooth(1, 0.94, u) * smooth(0, 0.12, v) * smooth(1, 0.88, v)
    return Image.fromarray(np.round(a).astype(np.uint8), "RGBA")


def pillar_bolt(w, h, seed, wide=6.0, count=7):
    rnd = random.Random(seed)
    main = jag(rnd, (w / 2 + rnd.uniform(-0.16, 0.16) * w, 0), (w / 2, h - 1), 0.03, 8, 1.36)
    main = [(w / 2 + (x - w / 2) * min(1.0, (h - y) / (0.2 * h) + 0.12), y) for x, y in main]
    lines = branches(rnd, main, count, h * 0.24, wide * 0.7, wide, (18, 44))
    fit = []
    for i, (pts, a, b) in enumerate(lines):
        far = max(abs(x - w / 2) for x, _ in pts)
        x0 = pts[0][0]
        k = min(1.0, max(0.0, 0.4 * w - abs(x0 - w / 2)) / max(1e-6, far - abs(x0 - w / 2))) if i and far > 0.4 * w else 1.0
        fit.append(([(x0 + (x - x0) * k, min(h - 1, y)) for x, y in pts], a, b))
    lines = fit
    return inked(bolt_mask(w, h, lines), rim=1.3, halo=9.0, glow=0.6)


def web(w, h, seed, count=7, wide=2.6):
    rnd = random.Random(seed)
    lines = []
    for i in range(count):
        x = (i + rnd.uniform(-0.3, 0.3)) / count * w
        main = jag(rnd, (x, h + 2), (x + rnd.uniform(-0.12, 0.12) * w, rnd.uniform(-0.05, 0.4) * h), 0.08, 7, 1.3)
        lines += branches(rnd, main, 5, h * 0.7, wide, wide * 0.4, (25, 70))
    return inked(bolt_mask(w, h, lines, wrap=True), rim=1.0, halo=6.0, glow=0.5, wrap=True)


def shatter(size, seed, arms=9, wide=9.0):
    rnd = random.Random(seed)
    c = size / 2
    lines = []
    for i in range(arms):
        a = (i + rnd.uniform(-0.3, 0.3)) / arms * math.tau
        ln = c * rnd.uniform(0.62, 0.95)
        main = jag(rnd, (c, c), (c + math.cos(a) * ln, c + math.sin(a) * ln), 0.07, 6, 1.3)
        lines += branches(rnd, main, 5, ln * 0.5, wide, wide * 0.16, (22, 62))
    lines.append(([(c - 3, c), (c + 3, c)], wide * 1.5, wide * 1.5))
    img = inked(bolt_mask(size, size, lines, inner=0.62), rim=1.4, halo=7.0, glow=0.5)
    u, v = grid(size, size)
    a = np.asarray(img, float).copy()
    a[..., 3] *= smooth(1.0, 0.82, np.hypot(u - 0.5, v - 0.5) * 2)
    return Image.fromarray(np.round(np.clip(a, 0, 255)).astype(np.uint8), "RGBA")


def ring(size, seed):
    u, v = grid(size, size)
    x, y = (u - 0.5) * 2, (v - 0.5) * 2
    r, th = np.hypot(x, y), (np.arctan2(y, x) / math.tau) % 1.0
    n = fbm(th * 40, r * 5, seed, 3, 40)
    front = np.exp(-(((r - 0.93) / 0.022) ** 2))
    body = smooth(0.95, 0.9, r) * smooth(0.42 + 0.3 * n, 0.9, r)
    inner = np.exp(-(((r - 0.76 - 0.05 * n) / 0.02) ** 2)) * 0.75
    rgb = lerp(CRIMSON, BLACK, smooth(0.72, 0.88, r) * smooth(0.96, 0.9, r))
    rgb = lerp(rgb, RIM, np.clip(front + inner, 0, 1))
    rgb = lerp(rgb, HOT, front ** 2 * 0.8)
    return rgba(rgb, np.maximum.reduce([front, body * 0.78, inner * 0.8]))


def wisps(w, h, seed, phase, wrap=8, rise=2.2, thick=0.5, low=0.36, body=0.62, stretch=2.6, ragged=0.34):
    u, v = grid(w, h)
    y = 1 - v
    warp = fbm(u * wrap, y * stretch - phase * rise * 0.6, seed + 3, 3, wrap) - 0.5
    n = fbm(u * wrap + warp * 1.4, y * stretch - phase * rise, seed, 4, wrap)
    tall = 0.62 + ragged * (fbm(u * wrap, np.full_like(u, phase * 0.7), seed + 7, 2, wrap) - 0.5) * 2
    lick = fbm(u * wrap * 3, y * 1.1 - phase * rise * 1.4, seed + 11, 3, wrap * 3)
    f = n * 0.6 + lick * 0.4 + thick * (1 - y / np.maximum(tall, 0.1)) - 0.12
    t = 0.5
    inside = smooth(t, t + 0.12, f)
    edge = np.exp(-(((f - t - 0.045) / 0.045) ** 2))
    vein = np.exp(-(((lick - 0.5) / 0.03) ** 2)) * inside * 0.7
    edge = np.maximum(edge, vein)
    core = smooth(t + 0.1, t + 0.34, f)
    rgb = lerp(CRIMSON, RIM, edge)
    rgb = lerp(rgb, HOT, np.clip(edge - 0.8, 0, 1) * 1.6)
    rgb = lerp(rgb, WINE, core * 0.75)
    rgb = lerp(rgb, BLACK, core * core * 0.9)
    alpha = np.maximum(edge * 0.95, inside * body + core * 0.16)
    top = smooth(1.0, 0.55, y)
    alpha = alpha * top * (low + (1 - low) * smooth(0.7, 0.05, y))
    return rgba(rgb, alpha)


def crescent(w, h, seed, phase):
    u, v = grid(w, h)
    x, z = (u - 0.5) * 2, v
    lead = 0.05 + 0.62 * x * x
    d = z - lead
    span = np.clip(1 - np.abs(x), 0, 1) ** 0.62
    body = smooth(-0.012, 0.02, d) * smooth(0.30 * span + 0.02, 0.06 * span, d)
    rows = fbm(u * 34, z * 2.4 - phase * 2.2, seed, 3)
    tail = smooth(0.0, 0.05, d) * smooth(0.72 * span + 0.04, 0.05, d) * smooth(0.42, 0.72, rows + 0.18 * (1 - d * 1.6))
    line = np.exp(-(((d - 0.008) / 0.02) ** 2)) * smooth(0, 0.1, span)
    seam = np.exp(-(((d - 0.17 * span) / 0.03) ** 2)) * smooth(0, 0.2, span) * 0.8
    rgb = lerp(CRIMSON, BLACK, smooth(0.02, 0.09, d) * smooth(0.24 * span + 0.02, 0.1 * span, d))
    rgb = lerp(rgb, RIM, np.clip(line + seam, 0, 1))
    rgb = lerp(rgb, HOT, line ** 2 * 0.9)
    alpha = np.maximum.reduce([body * 0.94, tail * 0.62, line, seam * 0.8]) * smooth(0, 0.14, span)
    return rgba(rgb, alpha * smooth(1.0, 0.9, z))


def crescent_bolts(w, h, seed):
    rnd = random.Random(seed)
    lines = []
    for off, wide in ((0.05, 2.6), (0.13, 2.0)):
        pts = jag(rnd, (6, 0), (w - 6, 0), 0.02, 7, 1.4)
        pts = [(x, h * (0.05 + off + 0.62 * ((x / w - 0.5) * 2) ** 2) + y) for x, y in pts]
        lines += branches(rnd, pts, 5, 46, wide, wide * 0.6, (30, 80))
    return inked(bolt_mask(w, h, lines), rim=0.9, halo=4.5, glow=0.4)


def bar(w, h, seed):
    u, v = grid(w, h)
    y = np.abs(v - 0.5) * 2
    n = fbm(u * 20, v * 4, seed, 3)
    edge = smooth(0.42, 0.86, y + (n - 0.5) * 0.35)
    rgb = lerp(lerp(BLACK, WINE, n * 0.7), RIM, edge)
    rgb = lerp(rgb, HOT, smooth(0.86, 1.0, y) * 0.8)
    return rgba(rgb, np.full(u.shape, 1.0))


def rock(w, h, seed, glow=True):
    u, v = grid(w, h)
    n = fbm(u * 5, v * 5, seed, 4)
    fine = fbm(u * 18, v * 18, seed + 2, 2)
    k = np.clip(0.25 + (n - 0.5) * 1.4 + (fine - 0.5) * 0.5 + (1 - v) * 0.25, 0, 1)
    k = np.floor(k * 6) / 5
    rgb = lerp(np.array([46, 38, 44], float), np.array([132, 118, 116], float), np.clip(k, 0, 1))
    if glow:
        vein = np.abs(fbm(u * 3.4 + 2, v * 3.4, seed + 5, 3) - 0.5)
        rgb = lerp(rgb, CRIMSON, np.exp(-((vein / 0.03) ** 2)) * 0.8)
        rgb = lerp(rgb, RIM, np.exp(-((vein / 0.012) ** 2)))
    return rgba(rgb, np.ones(u.shape))


def fissure(w, h, seed, phase):
    rnd = random.Random(seed)
    lines = []
    cx = w / 2
    main = jag(rnd, (cx, -2), (cx, h + 2), 0.05, 6, 1.3)
    main = [(cx + (x - cx) * min(1.0, y / (0.12 * h), (h - y) / (0.12 * h)) if 0 <= y <= h else cx, y) for x, y in main]
    lines.append((main, w * 0.2, w * 0.2))
    for i in range(16):
        y = (i + rnd.uniform(0.1, 0.9)) / 16 * h
        s = 1 if i % 2 else -1
        ln = rnd.uniform(0.22, 0.44) * w
        lines += branches(rnd, jag(rnd, (cx, y), (cx + s * ln, y + rnd.uniform(-0.2, 0.2) * h), 0.14, 4), 2, ln * 0.6, w * rnd.uniform(0.06, 0.1), 1.4, (25, 60), 0)
    img = inked(bolt_mask(w, h, lines, inner=0.6), rim=1.6, halo=9.0, glow=0.7)
    u, v = grid(w, h)
    a = np.asarray(img, float).copy()
    a[..., :3] *= (0.86 + 0.14 * math.sin(phase * math.pi * 2 + 1))
    a[..., 3] *= smooth(0, 0.1, u) * smooth(1, 0.9, u)
    return Image.fromarray(np.round(np.clip(a, 0, 255)).astype(np.uint8), "RGBA")


def storm(w, h, seed, flash=0.0, hole=0.0, split=True):
    u, v = grid(w, h)
    x, z = u, (v - 0.5) * 2
    r = np.hypot(x, z)
    th = np.arctan2(z, x)
    swirl = th * 2 + np.log(r + 0.08) * 2.6
    band = 0.5 + 0.5 * np.cos(swirl * 2)
    px, pz = x * np.cos(r * 1.8) - z * np.sin(r * 1.8), x * np.sin(r * 1.8) + z * np.cos(r * 1.8)
    n = fbm(px * 5 + 11, pz * 5 + 17, seed, 5)
    m = fbm(px * 13 + 3, pz * 13 + 9, seed + 4, 3)
    k = np.clip(0.12 + band * 0.34 + (n - 0.5) * 1.7 + (m - 0.5) * 0.6, 0, 1)
    k = np.floor(k * 9) / 8
    rgb = lerp(np.array([17, 9, 17], float), np.array([150, 84, 88], float), np.clip(k, 0, 1))
    lit = np.exp(-((np.abs(n - 0.52) / 0.02) ** 2)) * smooth(0.95, 0.2, r)
    rgb = lerp(rgb, CRIMSON, lit * (0.45 + 0.5 * flash))
    if flash:
        glow = np.exp(-(((r - 0.4) / 0.34) ** 2)) * smooth(0.4, 0.7, m)
        rgb = lerp(rgb, RIM, glow * 0.6 * flash)
    if split:
        seam = np.exp(-((x / 0.045) ** 1.4)) * smooth(1.0, 0.7, np.abs(z))
        rgb = lerp(rgb, RIM, np.clip(seam * 1.5, 0, 1))
        rgb = lerp(rgb, GOLD, np.clip(seam * 1.6 - 0.5, 0, 1))
    eat = fbm(x * 9 + 5, z * 9 + 5, seed + 9, 3)
    alpha = np.where(eat + (1 - r) * 0.22 < hole, 0.0, 1.0)
    return rgba(rgb, alpha)


def shafts(w, h, seed, power):
    u, v = grid(w, h)
    n = fbm(u * 11, v * 0.4, seed, 3)
    ray = smooth(0.46, 0.74, n)
    rgb = lerp(np.array([255, 178, 120], float), np.array([255, 244, 214], float), ray)
    alpha = (0.05 + 0.4 * ray) * (1 - v) ** 1.5 * smooth(0, 0.22, u) * smooth(1, 0.78, u) * power
    return rgba(rgb, alpha)
