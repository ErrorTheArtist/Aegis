import math
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

TAU = 2 * math.pi


def grid(w, h=None):
    h = h or w
    return np.meshgrid((np.arange(w) + 0.5) / w * 2 - 1, (np.arange(h) + 0.5) / h * 2 - 1)


def step(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


@lru_cache(maxsize=24)
def lattice(seed, nx, ny):
    return np.random.default_rng(seed).random((ny, nx))


def value(x, y, cells):
    ny, nx = cells.shape
    i, j = np.floor(x).astype(int), np.floor(y).astype(int)
    fx, fy = x - i, y - j
    fx, fy = fx * fx * fx * (fx * (fx * 6 - 15) + 10), fy * fy * fy * (fy * (fy * 6 - 15) + 10)
    a, b = cells[j % ny, i % nx], cells[j % ny, (i + 1) % nx]
    c, d = cells[(j + 1) % ny, i % nx], cells[(j + 1) % ny, (i + 1) % nx]
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy


def fbm(x, y, seed, octaves=5, nx=4, ny=4, fall=0.5):
    out = np.zeros(np.broadcast(x, y).shape)
    amp, total = 1.0, 0.0
    for o in range(octaves):
        k = 2 ** o
        out += value(x * k, y * k, lattice(seed * 31 + o, nx * k, ny * k)) * amp
        total += amp
        amp *= fall
    return out / total


def tiled(w, h, seed, nx=4, ny=4, octaves=5, fall=0.5, sx=0.0, sy=0.0):
    x, y = np.meshgrid((np.arange(w) + 0.5) / w * nx + sx, (np.arange(h) + 0.5) / h * ny + sy)
    return fbm(x, y, seed, octaves, nx, ny, fall)


def ridge(v):
    return 1 - np.abs(v * 2 - 1)


def blur(a, r, wrap=False):
    if wrap:
        n = int(r * 3) + 2
        a = np.pad(a, n, mode="wrap")
    img = Image.fromarray(np.clip(a * 255, 0, 255).astype(np.uint8), "L").filter(ImageFilter.GaussianBlur(r))
    out = np.asarray(img, float) / 255
    return out[n:-n, n:-n] if wrap else out


def bloom(a, *halos):
    out = a.copy()
    for r, k in halos:
        out = out + blur(a, r) * k
    return np.clip(out, 0, 1)


def ramp(v, stops):
    v = np.clip(v, 0, 1)
    xs = [s[0] for s in stops]
    return np.stack([np.interp(v, xs, [s[1][i] for s in stops]) for i in range(3)], -1)


def rgba(rgb, a):
    a = np.clip(a, 0, 1)
    if not isinstance(rgb, np.ndarray) or rgb.ndim == 1:
        rgb = np.broadcast_to(np.array(rgb, float), (*a.shape, 3))
    return Image.fromarray(np.dstack([np.clip(rgb, 0, 255), a * 255]).round().astype(np.uint8), "RGBA")


def white(a):
    return rgba((255, 255, 255), a)


def shrink(img, k):
    a = np.asarray(img.convert("RGBA"), float)
    h, w = a.shape[0] // k, a.shape[1] // k
    a = a[:h * k, :w * k].reshape(h, k, w, k, 4)
    alpha = a[..., 3:]
    rgb = (a[..., :3] * alpha).sum((1, 3)) / np.maximum(alpha.sum((1, 3)), 1e-6)
    flat = a[..., :3].mean((1, 3))
    al = alpha.mean((1, 3))
    return Image.fromarray(np.dstack([np.where(al > 0, rgb, flat), al]).round().astype(np.uint8), "RGBA")


def jag(rng, a, b, rough=0.05, depth=7, grow=1.4):
    pts = [a, b]
    for level in range(depth):
        k = rough * grow ** level
        out = [pts[0]]
        for p, q in zip(pts, pts[1:]):
            dx, dy = q[0] - p[0], q[1] - p[1]
            o = rng.uniform(-1, 1) * k
            out += [((p[0] + q[0]) / 2 - dy * o, (p[1] + q[1]) / 2 + dx * o), q]
        pts = out
    return pts


def strokes(w, h, lines):
    img = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(img)
    for pts, w0, w1 in lines:
        n = max(1, len(pts) - 1)
        for i, (p, q) in enumerate(zip(pts, pts[1:])):
            t = w0 + (w1 - w0) * i / n
            d.line([p, q], fill=255, width=max(1, round(t)))
            r = t / 2
            d.ellipse([q[0] - r, q[1] - r, q[0] + r, q[1] + r], fill=255)
    return np.asarray(img, float) / 255


def cracks(size, seed, arms=9, reach=0.94, width=9.0, twigs=3, core=0.06):
    rng = np.random.default_rng(seed)
    mid = size / 2
    lines = []
    for k in range(arms):
        a = TAU * (k + rng.uniform(-0.28, 0.28)) / arms
        r = reach * mid * rng.uniform(0.72, 1.0)
        start = (mid + math.cos(a) * core * mid, mid + math.sin(a) * core * mid)
        end = (mid + math.cos(a) * r, mid + math.sin(a) * r)
        main = jag(rng, start, end, 0.10, 6, 1.16)
        lines.append((main, width, 1.2))
        for _ in range(twigs):
            i = int(rng.uniform(0.2, 0.75) * len(main))
            b = a + rng.choice([-1, 1]) * rng.uniform(0.45, 1.0)
            n = (r - core * mid) * rng.uniform(0.18, 0.42)
            sub = jag(rng, main[i], (main[i][0] + math.cos(b) * n, main[i][1] + math.sin(b) * n), 0.12, 5, 1.16)
            lines.append((sub, width * (1 - i / len(main)) * 0.7, 1.0))
    return strokes(size, size, lines)


def sigil(size, seed=4, teeth=8):
    k = 2
    n = size * k
    mid = n / 2
    img = Image.new("L", (n, n), 0)
    d = ImageDraw.Draw(img)
    rng = np.random.default_rng(seed)

    def circle(r, w, v=255):
        R = r * mid
        d.ellipse([mid - R, mid - R, mid + R, mid + R], outline=v, width=max(1, round(w * mid)))

    def at(r, a):
        return mid + math.cos(a) * r * mid, mid + math.sin(a) * r * mid

    for r, w in ((0.965, 0.012), (0.93, 0.005), (0.74, 0.010), (0.70, 0.004), (0.44, 0.010), (0.40, 0.004), (0.17, 0.012)):
        circle(r, w)
    for i in range(teeth):
        a = TAU * i / teeth
        d.line([at(0.17, a), at(0.40, a)], fill=255, width=round(0.012 * mid))
        d.line([at(0.44, a), at(0.70, a)], fill=255, width=round(0.007 * mid))
        x, y = at(0.835, a)
        for R, v in ((0.088, 255), (0.072, 0), (0.044, 255), (0.028, 0)):
            d.ellipse([x - R * mid, y - R * mid, x + R * mid, y + R * mid], fill=v)
        b = a + math.pi / teeth
        d.polygon([at(0.44, b - 0.10), at(0.665, b), at(0.44, b + 0.10)], outline=255, width=round(0.006 * mid))
        d.line([at(0.40, b), at(0.24, b)], fill=255, width=round(0.005 * mid))
    marks = 40
    for i in range(marks):
        a = TAU * (i + 0.5) / marks
        if min(abs((a * teeth / TAU) % 1), 1 - abs((a * teeth / TAU) % 1)) < 0.19:
            continue
        p = [at(r, a + s) for r in (0.785, 0.835, 0.885) for s in (-0.030, 0.0, 0.030)]
        pick = rng.permutation(9)[:5]
        for u, v in zip(pick, pick[1:]):
            d.line([p[u], p[v]], fill=255, width=round(0.007 * mid))
    for i in range(72):
        a = TAU * i / 72
        d.line([at(0.93, a), at(0.965, a)], fill=255, width=round(0.004 * mid))
    a = np.asarray(img, float) / 255
    return a.reshape(size, k, size, k).mean((1, 3))


def puffs(size, frames, seed):
    x, y = grid(size)
    out = []
    rng = np.random.default_rng(seed)
    lumps = [(rng.uniform(0, TAU), rng.uniform(0.12, 0.50), rng.uniform(0.30, 0.46)) for _ in range(11)]
    for f in range(frames):
        t = f / (frames - 1)
        h = np.zeros_like(x)
        for a, r, s in lumps:
            r2 = r * (0.86 + 0.42 * t)
            s2 = s * (0.95 + 0.10 * t)
            q = 1 - ((x - math.cos(a) * r2) ** 2 + (y - math.sin(a) * r2) ** 2) / s2 ** 2
            h = np.maximum(h, np.sqrt(np.clip(q, 0, 1)) * s2)
        core = 1 - (x ** 2 + y ** 2) / 0.42 ** 2
        h = np.maximum(h, np.sqrt(np.clip(core, 0, 1)) * 0.5)
        n = fbm((x + 1) * 2.6 + seed, (y + 1) * 2.6 - t * 0.9, seed + 3, 5, 16, 16)
        fine = fbm((x + 1) * 5.0, (y + 1) * 5.0 - t * 1.4, seed + 9, 4, 16, 16)
        h = h + (n - 0.5) * 0.34 + (fine - 0.5) * 0.10
        gate = 0.10 + 0.40 * t ** 1.6
        a = step(gate, gate + 0.20 + 0.10 * t, h) * step(1.0, 0.82, np.hypot(x, y))
        gy, gx = np.gradient(blur(np.clip(h, 0, 1), size / 64), 2 / size)
        l = 1 / np.sqrt(gx ** 2 + gy ** 2 + 0.55)
        shade = np.clip((0.45 * gx + 0.75 * gy + 0.62) * l, 0, 1.25)
        shade = 0.42 + 0.58 * np.clip(shade, 0, 1) + (n - 0.5) * 0.16
        out.append((shade, a))
    return out
