import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

import paint as P
import record_plan as R

S = R.S
FONTS = Path(__file__).parent / "fonts"
BOKU, ANTIQUE = FONTS / "YujiBoku.ttf", FONTS / "ZenAntique.ttf"
SUMI = (30, 22, 26)
SHU = (178, 34, 28)
PAPER = (239, 228, 201)
GOLD = [(0, (38, 20, 8)), (0.22, (96, 56, 18)), (0.45, (172, 118, 42)), (0.66, (226, 178, 82)), (0.84, (252, 226, 150)), (1, (255, 250, 222))]
STEEL = [(0, (12, 10, 16)), (0.35, (44, 40, 52)), (0.7, (96, 92, 108)), (1, (190, 188, 204))]
LIGHT = np.array((-0.46, -0.62, 0.64))


def grid(w, h):
    return np.meshgrid(np.arange(w) + 0.5, np.arange(h) + 0.5)


def noise(w, h, seed, cells=6, octaves=5, stretch=1.0):
    x, y = np.meshgrid((np.arange(w) + 0.5) / max(w, h) * cells, (np.arange(h) + 0.5) / max(w, h) * cells * stretch)
    n = max(4, cells)
    return P.fbm(x, y, seed, octaves, n, n)


def relief(height, ramp=GOLD, depth=1.0, base=0.46, grain=None):
    gy, gx = np.gradient(height * depth)
    n = np.stack([-gx, -gy, np.ones_like(gx)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    d = n @ (LIGHT / np.linalg.norm(LIGHT))
    v = base + (d - 0.64) * 1.15 + np.clip(d - 0.9, 0, 1) * 2.4
    if grain is not None:
        v = v + (grain - 0.5) * 0.16
    return P.ramp(v, ramp)


def layer(rgb, a):
    return P.rgba(rgb, a)


def mask(img):
    return np.asarray(img.convert("L"), float) / 255


def box_mask(w, h, x, y, bw, bh, r=0.0, soft=1.0):
    gx, gy = grid(w, h)
    qx = np.abs(gx - x - bw / 2) - bw / 2 + r
    qy = np.abs(gy - y - bh / 2) - bh / 2 + r
    d = np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - r
    return np.clip(0.5 - d / soft, 0, 1)


def glyphs(text, font, size, w, h, cx, cy, gap=0.0, upright=False, anchor="mm"):
    k = 3
    f = ImageFont.truetype(str(font), round(size * k))
    img = Image.new("L", (w * k, h * k), 0)
    d = ImageDraw.Draw(img)
    if upright:
        step = size * k * (1 + gap)
        y = cy * k - step * (len(text) - 1) / 2
        for ch in text:
            d.text((cx * k, y), ch, font=f, fill=255, anchor="mm")
            y += step
    elif gap:
        wide = [d.textlength(ch, font=f) + gap * size * k for ch in text]
        x = cx * k - (sum(wide) - gap * size * k) / 2 if anchor[0] == "m" else cx * k
        for ch, n in zip(text, wide):
            d.text((x, cy * k), ch, font=f, fill=255, anchor="l" + anchor[1])
            x += n
    else:
        d.text((cx * k, cy * k), text, font=f, fill=255, anchor=anchor)
    return mask(img.resize((w, h), Image.BOX))


def brushed(a, seed, dry=0.34):
    h, w = a.shape
    n = noise(w, h, seed, 26, 4, 0.35)
    streak = noise(w, h, seed + 1, 40, 3, 5.0)
    edge = P.blur(a, max(1.0, S * 0.35))
    keep = np.clip((edge - 0.30 + (n - 0.5) * 0.30) * 5, 0, 1)
    ink = 1 - dry * np.clip((streak - 0.56) * 5, 0, 1) * np.clip((n - 0.42) * 4, 0, 1)
    return a * np.clip(0.35 + 0.65 * keep, 0, 1) * ink


def stroke(w, h, seed, thick=0.42, tail=0.35):
    x, y = np.meshgrid((np.arange(w) + 0.5) / w, (np.arange(h) + 0.5) / h * 2 - 1)
    rng = np.random.default_rng(seed)
    mid = 0.16 * np.sin(x * 3.1 + rng.uniform(0, 6)) + 0.05 * np.sin(x * 9 + rng.uniform(0, 6))
    fat = thick * P.step(0, 0.05, x) * (1 - 0.72 * P.step(0.25, 1.0, x)) * P.step(1.0, 0.93, x)
    hair = noise(w, h, seed, 14, 4, 26.0)
    body = np.clip((fat - np.abs(y - mid)) * h / 2.4, 0, 1)
    dry = np.clip((x - tail) / (1 - tail), 0, 1)
    return body * np.clip(1.25 - dry * 1.9 * np.clip((hair - 0.36) * 3.2, 0, 1), 0, 1)


def wheel_height(x, y, turn=0.0):
    c, s = math.cos(turn), math.sin(turn)
    x, y = x * c - y * s, x * s + y * c
    r = np.hypot(x, y)
    a = np.arctan2(y, x)
    k = np.round(a / (math.pi / 4)) * math.pi / 4
    along = x * np.cos(k) + y * np.sin(k)
    off = -x * np.sin(k) + y * np.cos(k)

    def tube(d, w):
        return np.sqrt(np.clip(1 - (d / w) ** 2, 0, None)) * w

    def ball(px, py, w):
        return np.sqrt(np.clip(w * w - (along - px) ** 2 - (off - py) ** 2, 0, None))

    out = np.zeros_like(r)
    parts = [(tube(off, 0.026 + 0.012 * np.sin(np.clip((along - 0.2) / 0.5, 0, 1) * math.pi)) * ((along > 0.10) & (along < 0.98)), 0.01)]
    parts.append((tube(r - 0.665, 0.060), 0.028))
    parts.append((tube(r - 0.575, 0.016), 0.022))
    parts.append((tube(r - 0.755, 0.016), 0.022))
    parts.append((tube(r - 0.325, 0.030), 0.024))
    parts.append((np.sqrt(np.clip(0.165 ** 2 - r ** 2, 0, None)) * 0.7, 0.03))
    parts.append((tube(r - 0.185, 0.020), 0.03))
    parts.append((ball(0.905, 0, 0.082), 0.03))
    parts.append((ball(0.905, 0, 0.040) * 1.4, 0.06))
    parts.append((ball(0.665, 0, 0.052), 0.062))
    parts.append((ball(0.325, 0, 0.036), 0.045))
    parts.append((ball(0.800, 0, 0.040) * 0.8, 0.025))
    for h, lift in parts:
        out = np.maximum(out, np.where(h > 0, h + lift, 0))
    marks = np.abs(((a + math.pi / 8) / (math.pi / 4)) % 1 - 0.5)
    dent = np.clip(1 - np.abs(r - 0.665) / 0.030, 0, 1) * (np.abs(((a / math.pi * 32) % 1) - 0.5) < 0.16) * (marks < 0.38)
    return out - dent * 0.010 * (out > 0)


def wheel_frame(n, turn, grain):
    k = 2
    x, y = P.grid(n * k)
    h = wheel_height(x * 1.09, y * 1.09, turn)
    a = (h > 0.004).astype(float)
    rgb = relief(h * n * k / 2, GOLD, 1.0, 0.47, grain)
    ao = P.blur(a, 3 * k) - a * 0.2
    img = P.shrink(layer(rgb * (0.86 + 0.14 * np.clip(h * 9, 0, 1))[..., None], a), k)
    al = np.asarray(img.getchannel("A"), float) / 255
    glow = np.clip(P.blur(al, n * 0.016) * 0.42, 0, 1)
    out = layer((34, 14, 6), glow)
    out.alpha_composite(img)
    return out


def ease(t):
    return t * t * (3 - 2 * t)


def dial(n, frames):
    strip = Image.new("RGBA", (n * frames, n))
    grain = noise(n * 2, n * 2, 77, 30, 3)
    move = 11
    for f in range(frames):
        t = min(1, f / move)
        turn = -(ease(t) + (0.10 * math.sin(t * math.pi) if t < 1 else 0)) * math.pi / 4
        strip.paste(wheel_frame(n, turn, grain), (f * n, 0))
    return strip


def washi(w, h, seed, mirror):
    base = np.array(PAPER, float)
    n = noise(w, h, seed, 5, 6)
    fine = noise(w, h, seed + 1, 60, 3)
    img = base * (0.955 + 0.075 * n + 0.035 * (fine - 0.5))[..., None]
    img[..., 2] -= 10 * (1 - n)
    rng = np.random.default_rng(seed + 5)
    hair = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(hair)
    for _ in range(230):
        x, y, a, long = rng.uniform(0, w), rng.uniform(0, h), rng.uniform(0, 6.3), rng.uniform(10, 46)
        pts = []
        for i in range(8):
            pts.append((x, y))
            x += math.cos(a) * long / 8
            y += math.sin(a) * long / 8
            a += rng.uniform(-0.35, 0.35)
        d.line(pts, fill=int(rng.uniform(70, 190)), width=1)
    hair = mask(hair.filter(ImageFilter.GaussianBlur(0.6)))
    img = img + (np.array((255, 250, 236)) - img) * (hair * 0.55)[..., None]
    img = img - (np.roll(hair, (1, 1), (0, 1)) * 13)[..., None]
    gx, gy = grid(w, h)
    edge = np.minimum(np.minimum(gx, w - gx), np.minimum(gy, h - gy)) / S
    burn = np.clip(1 - (edge + (noise(w, h, seed + 7, 9, 4) - 0.5) * 9) / 13, 0, 1) ** 1.6
    img = img * (1 - np.array((0.13, 0.25, 0.42)) * burn[..., None])
    inner = (w - gx if not mirror else gx) / S
    img = img * (1 - 0.46 * np.exp(-inner / 4.5) - 0.12 * np.exp(-inner / 18))[..., None]
    img = img * (1 + 0.035 * np.exp(-((inner - 34) / 20) ** 2))[..., None]
    return np.clip(img, 0, 255)


def hills(w, h, seed, top, soft=0.55):
    out = np.zeros((h, w))
    x = (np.arange(w) + 0.5) / w
    y = (np.arange(h) + 0.5)[:, None] / h
    for k in range(3):
        line = top + k * 0.045 + 0.10 * (P.fbm(x[None, :] * (2.0 + k), np.full((1, w), 0.5 + k), seed + k, 5, 5, 4)[0] - 0.5) * 2.0
        d = y - line[None, :]
        wash = np.where(d > 0, np.exp(-d * (13 - 2 * k)), 0) * P.step(0, 0.006, d)
        out = 1 - (1 - out) * (1 - wash * (soft - 0.13 * k))
    n = noise(w, h, seed + 9, 7, 5)
    return out * (0.55 + 0.8 * n)


def corner(n, seed=3, ramp=GOLD):
    k = 2
    x, y = grid(n * k, n * k)
    u, v = x / (n * k), y / (n * k)
    reach = np.maximum(u, v)
    r = np.hypot(u, v)
    shape = np.minimum(np.clip((0.97 - r) * 14, 0, 1), 1)
    bite = np.hypot(u - 0.80, v - 0.80)
    shape = np.minimum(shape, np.clip((bite - 0.42) * 22, 0, 1))
    for c in ((0.93, 0.33), (0.33, 0.93)):
        shape = np.minimum(shape, np.clip((np.hypot(u - c[0], v - c[1]) - 0.13) * 22, 0, 1))
    shape = np.where((u < 0.02) | (v < 0.02), np.clip(np.minimum(u, v) * 90, 0, 1), shape)
    h = np.clip(shape, 0, 1) * 0.055
    bead = np.hypot(u - 0.24, v - 0.24)
    h = h + np.sqrt(np.clip(0.085 ** 2 - bead ** 2, 0, None)) * 0.8 + 0.018 * np.exp(-((bead - 0.125) / 0.014) ** 2)
    ang = np.arctan2(v - 0.24, u - 0.24)
    vine = np.abs(np.sin(ang * 3 + r * 17)) < 0.13
    h = h - 0.014 * vine * (bead > 0.155) * (shape > 0.9)
    h = h + 0.012 * (np.abs(reach - 0.055) < 0.018) * (shape > 0.9)
    rgb = relief(h * n * k, ramp, 1.0, 0.44, noise(n * k, n * k, seed, 24, 3))
    return P.shrink(layer(rgb, (shape > 0.4).astype(float)), k)


def shadow(img, r, a, off=(0, 0), rgb=(0, 0, 0)):
    al = P.blur(np.asarray(img.getchannel("A"), float) / 255, r) * a
    al = np.roll(al, (off[1], off[0]), (0, 1))
    out = layer(rgb, al)
    out.alpha_composite(img)
    return out


def dust(w, h, seed, n, near):
    rng = np.random.default_rng(seed)
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for _ in range(n):
        x, y = near(rng)
        r = rng.uniform(0.4, 1.5)
        c = P.ramp(np.array([rng.uniform(0.45, 0.95)]), GOLD)[0]
        d.ellipse([x - r, y - r, x + r, y + r], fill=(*map(int, c), int(rng.uniform(90, 230))))
    return img


def book():
    w, h = R.W * S, R.H * S
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    bx, by, bw, bh = (v * S for v in R.BOOK)
    cover = box_mask(w, h, bx, by, bw, bh, 5 * S)
    gx, gy = grid(w, h)
    sheen = np.clip(1 - np.abs((gx * 0.8 + gy) / (w * 0.8 + h) - 0.24) * 5, 0, 1) ** 2 + 0.6 * np.clip(1 - np.abs((gx * 0.8 + gy) / (w * 0.8 + h) - 0.78) * 7, 0, 1) ** 2
    n = noise(w, h, 40, 9, 5)
    lac = np.array((19, 13, 17), float) + np.array((44, 20, 24), float) * (sheen * 0.8 + 0.22 * n)[..., None]
    edge = np.minimum(np.minimum(gx - bx, bx + bw - gx), np.minimum(gy - by, by + bh - gy)) / S
    lac = lac + np.array((86, 54, 50)) * (np.exp(-((edge - 0.7) / 0.5) ** 2) * (0.45 + 0.4 * (gy < h / 2)))[..., None]
    line = np.exp(-((edge - 3.1) / 0.28) ** 2)
    lac = lac + (P.ramp(0.45 + 0.35 * noise(w, h, 44, 14, 4), GOLD) - lac) * np.clip(line, 0, 1)[..., None]
    slab = layer(lac, cover)
    slab.alpha_composite(ImageChops.multiply(dust(w, h, 9, 900, lambda g: (g.choice([bx + g.exponential(60), bx + bw - g.exponential(60)]), by + g.uniform(0, bh))), layer((255, 255, 255), cover)))
    img = soften(shadow(slab, 4 * S, 0.75, (0, 2 * S)), slab)
    for page, mirror in ((R.LEFT, False), (R.RIGHT, True)):
        px, py, pw, ph = (v * S for v in page)
        for k in range(6, 0, -1):
            off = k * 0.62 * S
            x0 = px - (off if not mirror else 0)
            m = box_mask(w, h, x0, py + 1.2 * S, pw + off, ph - 0.6 * S + off * 0.72, 1.4 * S)
            tone = np.array((206, 188, 150) if k % 2 else (152, 126, 92), float) * (1 - 0.055 * k)
            img.alpha_composite(layer(tone, m))
        sheet = washi(pw, ph, 11 + mirror, mirror)
        ink = hills(pw, ph, 21 + 5 * mirror, 0.86 if not mirror else 0.885, 0.30)
        sheet = sheet * (1 - ink[..., None] * (1 - np.array((74, 70, 86)) / 255))
        if mirror:
            ghost = wheel_mark(int(96 * S))
            at = (pw - int(66 * S), ph - int(70 * S))
            spot = np.zeros((ph, pw))
            cut = ghost[: ph - at[1], : pw - at[0]]
            spot[at[1]: at[1] + cut.shape[0], at[0]: at[0] + cut.shape[1]] = cut
            sheet = sheet * (1 - spot[..., None] * 0.055 * np.array((0.7, 1.0, 1.35)))
        img.alpha_composite(Image.fromarray(np.dstack([sheet, np.asarray(box_mask(pw, ph, 0, 0, pw, ph, 1.6 * S)) * 255]).round().astype(np.uint8), "RGBA"), (px, py))
        frame = Image.new("L", (pw * 2, ph * 2), 0)
        d = ImageDraw.Draw(frame)
        a, b = 3.2 * S * 2, 9 * S * 2
        x0, y0, x1, y1 = a, a, pw * 2 - a, ph * 2 - a
        for off, wide, tone in ((0, 2, 150), (1.4 * S * 2, 1, 96)):
            X0, Y0, X1, Y1 = x0 + off, y0 + off, x1 - off, y1 - off
            c = b - off * 0.4
            for (cx, cy, sx, sy) in ((X0, Y0, 1, 1), (X1, Y0, -1, 1), (X0, Y1, 1, -1), (X1, Y1, -1, -1)):
                d.line([(cx, cy + sy * c), (cx + sx * c * 0.42, cy + sy * c), (cx + sx * c * 0.42, cy + sy * c * 0.42), (cx + sx * c, cy + sy * c * 0.42), (cx + sx * c, cy)], fill=tone, width=wide + 1)
            d.line([(X0 + c, Y0), (X1 - c, Y0)], fill=tone, width=wide + 1)
            d.line([(X0 + c, Y1), (X1 - c, Y1)], fill=tone, width=wide + 1)
            d.line([(X0, Y0 + c), (X0, Y1 - c)], fill=tone, width=wide + 1)
            d.line([(X1, Y0 + c), (X1, Y1 - c)], fill=tone, width=wide + 1)
        fm = mask(frame.resize((pw, ph), Image.BOX)) * (0.55 + 0.6 * noise(pw, ph, 71 + mirror, 20, 3))
        img.alpha_composite(layer((132, 82, 34), fm), (px, py))
    sx = R.SPINE * S
    gut = np.exp(-np.abs(gx - sx) / (1.5 * S)) * ((gy > (R.LEFT[1] + 0.5) * S) & (gy < (R.LEFT[1] + R.LEFT[3] + 2) * S))
    img.alpha_composite(layer((26, 12, 8), gut * 0.85))
    for k in range(5):
        y = (R.LEFT[1] + 16 + k * 40.5) * S
        cord = np.exp(-(((gx - sx) / (3.4 * S)) ** 4)) * np.clip(1.5 - np.abs(gy - y) / (0.62 * S), 0, 1)
        tw = 0.72 + 0.28 * np.sin((gx + gy * 1.4) / S * 5.0)
        img.alpha_composite(layer(np.array((176, 40, 34), float) * tw[..., None], cord))
    n0 = 27 * S
    c = shadow(widened(corner(n0), 2 * S), 1.2 * S, 0.65, (0, S // 2))
    for fx, fy in ((0, 0), (1, 0), (0, 1), (1, 1)):
        t = c
        if fx:
            t = t.transpose(Image.FLIP_LEFT_RIGHT)
        if fy:
            t = t.transpose(Image.FLIP_TOP_BOTTOM)
        x = bx - 1 * S - 2 * S if not fx else bx + bw + 1 * S - n0 - 2 * S
        y = by - 1 * S - 2 * S if not fy else by + bh + 1 * S - n0 - 2 * S
        paste(img, relight(t, fx, fy, n0), x, y)
    return img


def relight(t, fx, fy, n0):
    if not fx and not fy:
        return t
    a = np.asarray(t, float).copy()
    k = 0.90 if fx and fy else 0.96
    a[..., :3] *= k
    return Image.fromarray(a.astype(np.uint8), "RGBA")


def soften(img, solid):
    a = np.asarray(img, float).copy()
    h = a.shape[0]
    y = np.arange(h)
    edge = np.clip(np.minimum(y, h - 1 - y) / (3 * S), 0, 1)[:, None]
    keep = np.asarray(solid)[..., 3] > 0
    a[..., 3] = np.where(keep, a[..., 3], a[..., 3] * edge)
    return Image.fromarray(a.round().astype(np.uint8), "RGBA")


def widened(img, n):
    out = Image.new("RGBA", (img.width + 2 * n, img.height + 2 * n), (0, 0, 0, 0))
    out.paste(img, (n, n))
    return out


def paste(img, top, x, y):
    full = Image.new("RGBA", img.size, (0, 0, 0, 0))
    full.paste(top, (round(x), round(y)))
    img.alpha_composite(full)


def wheel_mark(n):
    x, y = P.grid(n)
    return (wheel_height(x * 1.02, y * 1.02) > 0.004).astype(float)


def ribbon():
    w, h = 14 * S, 34 * S
    x, y = grid(w, h)
    u, v = x / w * 2 - 1, y / h
    sway = 0.18 * np.sin(v * 3.4)
    band = np.clip((0.36 - np.abs(u - sway)) * 12, 0, 1) * np.clip((0.70 - v) * 40, 0, 1)
    fold = 0.74 + 0.3 * np.cos((u - sway) * 4.0) + 0.06 * np.sin(y / S * 9)
    img = layer(np.array((168, 30, 30), float) * fold[..., None], band)
    knot = np.hypot((u - 0.13) * 0.8, (v - 0.70) * 2.6)
    img.alpha_composite(layer(relief(np.sqrt(np.clip(0.07 - knot ** 2, 0, None)) * 40, GOLD, 1.0, 0.46), (knot < 0.26).astype(float)))
    fringe = ((v > 0.75) & (np.abs(u - 0.10) < 0.30 + (v - 0.75) * 0.5)) * (np.sin((u - 0.1) * 46) > -0.45) * np.clip((0.985 + 0.02 * np.sin(u * 31) - v) * 40, 0, 1)
    img.alpha_composite(layer(np.array((150, 26, 28), float) * (0.7 + 0.4 * np.sin(u * 46)[..., None] ** 2), fringe.astype(float)))
    return shadow(img, 1.2 * S, 0.5, (S // 2, S // 2))


def frame():
    x, y, w, h = (v * S for v in R.FRAME)
    px, py, pw, ph = (v * S for v in R.PLATE)
    ix, iy = px - x, py - y
    hole = box_mask(w, h, ix, iy, pw, ph, 1.5 * S)
    gx, gy = grid(w, h)
    rag = (noise(w, h, 91, 30, 4) - 0.5) * 3.4 * S
    d = np.minimum(np.minimum(gx - ix, ix + pw - gx), np.minimum(gy - iy, iy + ph - gy))
    rim = np.clip(1 - (d - rag) / (1.5 * S), 0, 1) * hole
    outer = box_mask(w, h, 1.4 * S, 1.4 * S, w - 2.8 * S, h - 2.8 * S, 2.5 * S)
    e = np.minimum(np.minimum(gx, w - gx), np.minimum(gy, h - gy)) / S
    lac = np.array((26, 17, 21), float) + np.array((36, 20, 22), float) * noise(w, h, 5, 8, 4)[..., None]
    lac = lac + np.array((70, 40, 38)) * (np.exp(-((e - 1.8) / 0.35) ** 2) * (gy < h / 2))[..., None]
    height = 0.8 * np.exp(-((e - 4.6) / 0.62) ** 2)
    gold = relief(height * S, GOLD, 1.6, 0.50, noise(w, h, 6, 30, 3))
    g = np.clip(np.exp(-((e - 4.6) / 0.5) ** 2) * 1.6, 0, 1)
    img = layer(lac * (1 - g[..., None]) + gold * g[..., None], outer * (1 - hole))
    img.alpha_composite(layer((16, 10, 14), rim * 0.95))
    c = corner(15 * S, 8)
    for fx, fy in ((0, 0), (1, 0), (0, 1), (1, 1)):
        t = c.transpose(Image.FLIP_LEFT_RIGHT) if fx else c
        t = t.transpose(Image.FLIP_TOP_BOTTOM) if fy else t
        paste(img, t, w - 15 * S - 0.6 * S if fx else 0.6 * S, h - 15 * S - 0.6 * S if fy else 0.6 * S)
    return shadow(img, 1.2 * S, 0.45, (0, S // 2))


def alcove():
    w, h = (v * S for v in R.PORTRAIT[2:])
    gx, gy = grid(w, h)
    u, v = gx / w, gy / h
    n = noise(w, h, 31, 5, 5)
    sky = np.array((16, 15, 32), float) + (np.array((58, 52, 92), float) - np.array((16, 15, 32), float)) * (np.clip(v * 1.2, 0, 1) ** 1.4 * (0.7 + 0.6 * n))[..., None]
    d = np.hypot((u - 0.5) * w / h, v - 0.40)
    disc = P.step(0.292, 0.284, d)
    halo = np.exp(-np.maximum(0, d - 0.288) * 9) * 0.40
    moon = np.array((238, 214, 160), float) * (0.84 + 0.22 * noise(w, h, 33, 7, 5))[..., None]
    img = sky + (moon - sky) * (disc * 0.96)[..., None] + np.array((230, 190, 120)) * (halo * (1 - disc))[..., None]
    streak = np.clip(P.fbm(u * 2, v * 13, 36, 4, 4, 14) - 0.55, 0, 1) * 2.2
    img = img * (1 - 0.6 * streak[..., None])
    for k, (y0, tone) in enumerate(((0.80, (44, 38, 66)), (0.86, (28, 24, 44)), (0.93, (14, 12, 22)))):
        line = y0 + 0.06 * (P.fbm(np.arange(w)[None, :] / w * (3 + k), np.full((1, w), 0.4), 50 + k, 5, 6, 4)[0] - 0.5) * 2
        m = np.clip((v - line[None, :]) * h / 1.5, 0, 1)
        img = img + (np.array(tone, float) - img) * m[..., None]
    inner = box_mask(w, h, 4 * S, 4 * S, w - 8 * S, h - 8 * S, 2 * S)
    e = np.minimum(np.minimum(gx, w - gx), np.minimum(gy, h - gy)) / S
    gold = relief(np.exp(-((e - 3.4) / 0.6) ** 2) * S, GOLD, 1.5, 0.5, noise(w, h, 6, 30, 3))
    g = np.clip(np.exp(-((e - 3.4) / 0.5) ** 2) * 1.6, 0, 1)
    lac = np.array((26, 17, 21), float) + 24 * noise(w, h, 5, 8, 4)[..., None]
    out = np.where(inner[..., None] > 0.5, img, lac)
    out = out * (1 - g[..., None]) + gold * g[..., None]
    vig = 1 - 0.5 * np.clip(np.hypot((u - 0.5) * 1.5, (v - 0.5) * 1.3) - 0.45, 0, 1)
    img = layer(out * np.where(inner > 0.5, vig, 1)[..., None], box_mask(w, h, 0.6 * S, 0.6 * S, w - 1.2 * S, h - 1.2 * S, 2.4 * S))
    c = corner(14 * S, 8)
    for fx, fy in ((0, 0), (1, 0), (0, 1), (1, 1)):
        t = c.transpose(Image.FLIP_LEFT_RIGHT) if fx else c
        t = t.transpose(Image.FLIP_TOP_BOTTOM) if fy else t
        paste(img, t, w - 14 * S if fx else 0, h - 14 * S if fy else 0)
    return img


def title():
    w, h = (v * S for v in R.TITLE[2:])
    a = brushed(glyphs("\u546a\u8853\u9332", BOKU, 33 * S, w, h, w * 0.445, 18 * S, 0.02), 3, 0.42)
    img = layer((0, 0, 0), P.blur(a, S) * 0.14)
    img.alpha_composite(layer(SUMI, a))
    e = glyphs("JUJUTSU RECORD", ANTIQUE, 9.4 * S, w, h, w * 0.5, 43.5 * S, 0.17)
    img.alpha_composite(layer((104, 58, 24), e * 0.96))
    for sx in (0.045, 0.955):
        x, y = grid(w, h)
        dd = np.abs(x - w * sx) + np.abs(y - 43.5 * S)
        img.alpha_composite(layer(SHU, np.clip(1.9 * S - dd, 0, 1)))
    seal = stamp("\u5f71", 17, 61, small=True)
    paste(img, seal, w - 21 * S, 14 * S)
    return img


def stamp(text, size, seed, small=False, faint=False):
    n = round(size * S)
    a = box_mask(n, n, n * 0.05, n * 0.05, n * 0.9, n * 0.9, n * 0.13, 2.0)
    rag = noise(n, n, seed, 12, 4)
    x, y = grid(n, n)
    d = np.minimum(np.minimum(x, n - x), np.minimum(y, n - y)) / n - 0.05
    a = np.clip((d + (rag - 0.5) * 0.045) * n / 1.4, 0, 1) * (a > 0.02)
    line = np.clip(1.4 - np.abs(d - 0.052) * n / (0.017 * n), 0, 1)
    k = glyphs(text, BOKU, n * (0.70 if len(text) == 1 else 0.40), n, n, n * 0.5, n * 0.505, 0.0, upright=len(text) > 1)
    k = P.blur(k, max(0.6, n * 0.006))
    k = np.clip((k - 0.35) * 3.4, 0, 1)
    if faint:
        ghost = np.clip(np.maximum(line * 0.9 * (np.sin((x + y) / n * 60) > -0.2), 0) * 0.42 + k * 0.17, 0, 1) * (a > 0.4)
        return layer((92, 70, 58), ghost * (0.7 + 0.5 * rag))
    ink = a * (1 - np.clip(k + line * 0.92, 0, 1))
    wear = 1 - 0.75 * np.clip((noise(n, n, seed + 1, 22, 4) - 0.60) * 7, 0, 1)
    tone = np.array(SHU, float) * (0.84 + 0.30 * noise(n, n, seed + 2, 5, 4))[..., None]
    out = layer((255, 246, 226), a * 0.34)
    out.alpha_composite(layer(tone, np.clip(ink * wear, 0, 1)))
    return out


def head(kanji, english, seed):
    w, h = (v * S for v in R.HEAD[2:])
    lines = english.split("|")
    size = {1: 24, 2: 23, 3: 20, 4: 16.5, 5: 15.5}[len(kanji)]
    a = np.zeros((h, w))
    f = ImageFont.truetype(str(BOKU), 100)
    ew = max(ImageFont.truetype(str(ANTIQUE), 100).getlength(t) for t in lines) / 100
    kw = f.getlength(kanji) / 100 * size
    es = min(12.6 if len(lines) == 1 else 10.6, (150 - kw - 7) / ew)
    ink = brushed(glyphs(kanji, BOKU, size * S, w, h, 2 * S, 14 * S, anchor="lm"), seed, 0.3)
    img = layer(SUMI, ink)
    x = (2 + kw + 6) * S
    if len(lines) == 1:
        e = glyphs(lines[0], ANTIQUE, es * S, w, h, x, 15 * S, anchor="lm")
    else:
        e = np.maximum(glyphs(lines[0], ANTIQUE, es * S, w, h, x, 9 * S, anchor="lm"), glyphs(lines[1], ANTIQUE, es * S, w, h, x, 20 * S, anchor="lm"))
    img.alpha_composite(layer((112, 26, 22), e * 0.96))
    line = stroke(round(w * 0.985), 5 * S, seed + 40, 0.40, 0.30)
    full = np.zeros((h, w))
    full[h - 5 * S:h, : line.shape[1]] = line
    img.alpha_composite(layer(SUMI, full * 0.86))
    return img


def slip(w, h, state, seed=5):
    w, h = w * S, h * S
    gx, gy = grid(w, h)
    body = box_mask(w, h, 0.8 * S, 0.8 * S, w - 1.6 * S, h - 2.4 * S, 2.2 * S)
    e = np.minimum(np.minimum(gx - 0.8 * S, w - 0.8 * S - gx), np.minimum(gy - 0.8 * S, h - 1.6 * S - gy)) / S
    tone = {"default": (247, 238, 214), "hover": (255, 248, 226), "pressed": (226, 208, 172)}[state]
    n = noise(w, h, seed, 9, 5)
    rgb = np.array(tone, float) * (0.965 + 0.06 * n)[..., None]
    rgb = rgb * (1 - 0.10 * np.clip(gy / h, 0, 1) ** 3)[..., None]
    line = np.exp(-((e - 1.5) / 0.26) ** 2)
    edge = (150, 100, 44) if state == "default" else (196, 52, 36)
    rgb = rgb + (np.array(edge, float) - rgb) * (line * (0.55 if state == "default" else 0.95))[..., None]
    img = layer(rgb, body)
    if state != "pressed":
        img = shadow(img, 0.8 * S if state == "default" else 1.3 * S, 0.42 if state == "default" else 0.62, (0, round(0.7 * S)), (60, 34, 16))
    return img


def medal(name, tone, rim=GOLD, size=26, art=None, seed=1):
    k = 2
    n = size * S * k
    x, y = P.grid(n)
    r = np.hypot(x, y)
    base = np.array(tone, float)
    rgb = base * (1.15 - 0.55 * r + 0.25 * (noise(n, n, seed, 6, 5) - 0.5))[..., None] + 26 * np.clip(1 - np.hypot(x + 0.3, y + 0.42) * 1.5, 0, 1)[..., None]
    ring = np.sqrt(np.clip(1 - ((r - 0.885) / 0.095) ** 2, 0, None))
    rgb = np.where((np.abs(r - 0.885) < 0.095)[..., None], relief(ring * 0.095 * n / 2, rim, 1.0, 0.47, noise(n, n, 8, 30, 3)), rgb)
    if art is not None:
        a = art(n)
        glow = P.blur(a, n * 0.03) * 0.55 * (r < 0.80)
        rgb = rgb + (np.array((255, 226, 160)) - rgb) * (glow * 0.35)[..., None]
        rgb = rgb + (np.array((255, 247, 224)) - rgb) * (a * (r < 0.80))[..., None]
    return P.shrink(layer(rgb, np.clip((0.985 - r) * n / 3, 0, 1)), k)


def sign(text, scale=1.02):
    return lambda n: glyphs(text, BOKU, n * 0.5 * scale, n, n, n * 0.5, n * 0.505)


def pen(n):
    img = Image.new("L", (n, n), 0)
    return img, ImageDraw.Draw(img), lambda *p: [(n * (0.5 + 0.5 * a), n * (0.5 + 0.5 * b)) for a, b in p]


def a_wheel(n):
    x, y = P.grid(n)
    return (wheel_height(x * 1.62, y * 1.62) > 0.01).astype(float)


def a_brush(n):
    img, d, q = pen(n)
    d.line(q((0.44, -0.58), (0.06, 0.02)), fill=255, width=round(n * 0.055))
    d.polygon(q((0.12, -0.06), (0.00, 0.10), (-0.16, 0.24), (-0.36, 0.52), (-0.10, 0.36), (0.10, 0.14), (0.20, 0.02)), fill=255)
    d.arc([n * 0.20, n * 0.66, n * 0.80, n * 0.90], 20, 165, fill=255, width=round(n * 0.032))
    return mask(img)


def a_seal(n):
    img, d, q = pen(n)
    d.rounded_rectangle([n * 0.33, n * 0.46, n * 0.67, n * 0.76], n * 0.03, fill=255)
    d.polygon(q((-0.12, -0.12), (-0.18, -0.44), (0, -0.56), (0.18, -0.44), (0.12, -0.12)), fill=255)
    d.rectangle([n * 0.30, n * 0.72, n * 0.70, n * 0.78], fill=255)
    d.line(q((-0.20, 0.22), (0.20, 0.22)), fill=0, width=round(n * 0.03))
    return mask(img)


def a_people(n):
    img, d, q = pen(n)
    for cx, k in ((-0.32, 0.8), (0.32, 0.8), (0.0, 1.05)):
        d.ellipse([*q((cx - 0.17 * k, -0.40 * k - 0.05))[0], *q((cx + 0.17 * k, -0.06 * k - 0.05))[0]], fill=255, outline=0, width=round(n * 0.018))
        d.polygon(q((cx - 0.27 * k, 0.48), (cx - 0.22 * k, 0.10), (cx, 0.0), (cx + 0.22 * k, 0.10), (cx + 0.27 * k, 0.48)), fill=255, outline=0, width=round(n * 0.018))
    return mask(img)


def a_lantern(n):
    img, d, q = pen(n)
    d.ellipse([*q((-0.34, -0.36))[0], *q((0.34, 0.40))[0]], fill=255)
    for y in (-0.18, 0.02, 0.22):
        d.line(q((-0.36, y), (0.36, y)), fill=0, width=round(n * 0.022))
    d.rectangle([*q((-0.17, -0.47))[0], *q((0.17, -0.35))[0]], fill=255)
    d.rectangle([*q((-0.17, 0.39))[0], *q((0.17, 0.50))[0]], fill=255)
    d.line(q((0, -0.62), (0, -0.46)), fill=255, width=round(n * 0.025))
    return mask(img)


def a_gear(n):
    x, y = P.grid(n)
    r, a = np.hypot(x, y), np.arctan2(y, x)
    t = np.clip(np.cos(a * 8) * 3, -1, 1)
    return np.clip((0.44 + 0.075 * t - r) * n / 3, 0, 1) * np.clip((r - 0.20) * n / 3, 0, 1)


def a_key(n):
    img, d, q = pen(n)
    d.ellipse([*q((-0.52, -0.22))[0], *q((-0.10, 0.20))[0]], outline=255, width=round(n * 0.055))
    d.line(q((-0.12, -0.01), (0.54, -0.01)), fill=255, width=round(n * 0.055))
    for x in (0.34, 0.50):
        d.line(q((x, 0), (x, 0.24)), fill=255, width=round(n * 0.055))
    return mask(img)


def a_person(n):
    img, d, q = pen(n)
    d.ellipse([*q((-0.22, -0.54))[0], *q((0.22, -0.08))[0]], fill=255)
    d.polygon(q((-0.40, 0.52), (-0.32, 0.10), (0, -0.02), (0.32, 0.10), (0.40, 0.52)), fill=255)
    return mask(img)


def a_check(n):
    img, d, q = pen(n)
    d.line(q((-0.36, 0.02), (-0.08, 0.32), (0.42, -0.36)), fill=255, width=round(n * 0.085), joint="curve")
    return mask(img)


CHAPTER_ART = {"mahoraga": a_wheel, "record": a_brush, "seals": a_seal, "sorcerers": a_people, "guide": a_lantern, "settings": a_gear, "operator": a_key, "credits": a_brush}
CHAPTER_TONE = {"mahoraga": (96, 62, 18), "record": (126, 30, 28), "seals": (142, 30, 26), "sorcerers": (44, 50, 98), "guide": (28, 82, 84), "settings": (66, 60, 76),
                "operator": (84, 36, 92), "credits": (112, 72, 26)}
SKILL_TONE = {"extermination": (18, 104, 108), "severance": (38, 40, 108), "whirl": (22, 88, 100), "descent": (150, 92, 22), "uproot": (108, 62, 38), "judgement": (160, 110, 24),
              "adapt": (118, 84, 26)}
SKILL_SIGN = {"extermination": "\u5263", "severance": "\u65ad", "whirl": "\u65cb", "descent": "\u5929", "uproot": "\u5c71", "judgement": "\u88c1", "adapt": "\u5fdc"}


def medals():
    out = {}
    for i, (n, art) in enumerate(CHAPTER_ART.items()):
        out[f"icon_{n}"] = medal(n, CHAPTER_TONE[n], art=art, seed=20 + i)
    for i, (n, text) in enumerate(SKILL_SIGN.items()):
        out[f"skill_{n}"] = medal(n, SKILL_TONE[n], art=sign(text), seed=40 + i)
    out["icon_person"] = medal("person", (52, 58, 104), art=a_person, seed=60)
    out["icon_turn"] = medal("turn", (104, 74, 22), art=a_wheel, seed=61)
    out["switch_on"] = medal("on", (150, 30, 26), art=a_check, seed=62)
    out["switch_off"] = medal("off", (150, 138, 118), rim=STEEL, seed=63)
    return out


def tab(name, here):
    w, h = R.TAB[0] * S, R.TAB[1] * S
    gx, gy = grid(w, h)
    out = 28 if here else 23
    body = box_mask(w, h, -6 * S, 1.2 * S, (out + 6) * S, h - 3 * S, 3.2 * S)
    tone = np.array((184, 34, 30) if here else tuple(int(c * 0.72 + 14) for c in CHAPTER_TONE[name]), float)
    weave = 0.93 + 0.05 * np.sin(gx / S * 7) + 0.05 * np.sin(gy / S * 7)
    rgb = tone * (weave * (0.82 + 0.34 * np.clip(1 - gy / h, 0, 1)) * (0.55 + 0.45 * np.clip(gx / (5 * S), 0, 1)))[..., None]
    e = np.minimum(np.minimum(gy - 1.2 * S, h - 1.8 * S - gy), out * S - gx) / S
    line = np.exp(-((e - 1.7) / 0.24) ** 2)
    rgb = rgb + (P.ramp(np.full((h, w), 0.72), GOLD) - rgb) * (line * 0.9)[..., None]
    n = h - 6 * S
    art = CHAPTER_ART[name](n * 2)
    art = mask(Image.fromarray((art * 255).astype(np.uint8)).resize((n, n), Image.LANCZOS))
    a = np.zeros((h, w))
    x0, y0 = round((out / 2 + 1.5) * S - n / 2), round(2.5 * S)
    a[y0:y0 + n, x0:x0 + n] = art[:, : max(0, w - x0)]
    rgb = rgb + (np.array((255, 238, 196) if here else (244, 226, 186), float) - rgb) * a[..., None]
    return shadow(layer(rgb, body), S, 0.55, (S // 2, S // 2))


def back_button(state):
    w, h = R.BACK[2] * S, R.BACK[3] * S
    ink = SUMI if state == "default" else SHU
    a = np.zeros((h, w))
    img, d, q = pen(h)
    d.line(q((0.55, 0.05), (-0.55, 0.05)), fill=255, width=round(h * 0.11))
    d.line(q((-0.1, -0.42), (-0.62, 0.05), (-0.1, 0.5)), fill=255, width=round(h * 0.12), joint="curve")
    a[:, 2 * S: 2 * S + h] = mask(img)
    e = glyphs("Back", ANTIQUE, 9.4 * S, w, h, 18.5 * S, h * 0.52, anchor="lm")
    return layer(ink, np.maximum(brushed(a, 7, 0.2), e))


def close_button(state):
    n = R.CLOSE[2] * S
    x, y = P.grid(n)
    r = np.hypot(x, y)
    tone = np.array((176, 32, 28) if state == "default" else (222, 54, 40), float)
    rgb = tone * (1.12 - 0.42 * r + 0.2 * (noise(n, n, 3, 6, 4) - 0.5))[..., None]
    ring = np.sqrt(np.clip(1 - ((r - 0.80) / 0.09) ** 2, 0, None))
    rgb = np.where((np.abs(r - 0.80) < 0.09)[..., None], relief(ring * 0.09 * n / 2, GOLD, 1.0, 0.47), rgb)
    img, d, q = pen(n)
    d.line(q((-0.30, -0.30), (0.30, 0.30)), fill=255, width=round(n * 0.085))
    d.line(q((0.28, -0.32), (-0.30, 0.30)), fill=255, width=round(n * 0.075))
    a = brushed(mask(img.filter(ImageFilter.GaussianBlur(1))), 5, 0.1)
    rgb = rgb + (np.array((255, 244, 220), float) - rgb) * a[..., None]
    return shadow(layer(rgb, np.clip((0.89 - r) * n / 2, 0, 1)), S, 0.6, (0, S // 2))


def tile(name, kanji, english, size, state, seed, picture=None):
    w, h = size[0] * S, size[1] * S
    gx, gy = grid(w, h)
    u, v = gx / w, gy / h
    tone = np.array(CHAPTER_TONE[name], float)
    n = noise(w, h, seed, 5, 5)
    body = box_mask(w, h, 0.8 * S, 0.8 * S, w - 1.6 * S, h - 2.6 * S, 2.6 * S)
    rgb = np.array((18, 13, 18), float) + tone * (0.34 + 0.75 * np.clip(u * 0.75 + (n - 0.5) * 0.9, 0, 1))[..., None]
    if picture is not None:
        pic = np.asarray(cover(picture, w, h), float)
        k = P.step(0.10, 0.62, u + (n - 0.5) * 0.35)
        rgb = rgb * (1 - k[..., None]) + pic * k[..., None]
    mark = glyphs(kanji[0], BOKU, h * (0.98 if picture is None else 0), w, h, w * 0.80, h * 0.50) if picture is None else np.zeros((h, w))
    rgb = rgb + (np.array((255, 226, 168), float) - rgb) * (brushed(mark, seed, 0.3) * 0.20)[..., None]
    if state == "hover":
        rgb = np.clip(rgb * 1.22 + 14, 0, 255)
    e = np.minimum(np.minimum(gx - 0.8 * S, w - 0.8 * S - gx), np.minimum(gy - 0.8 * S, h - 1.8 * S - gy)) / S
    gold = relief(np.exp(-((e - 1.7) / 0.42) ** 2) * S, GOLD, 1.5, 0.52 if state != "hover" else 0.66, noise(w, h, 6, 30, 3))
    g = np.clip(np.exp(-((e - 1.7) / 0.36) ** 2) * 1.7, 0, 1)
    rgb = rgb * (1 - g[..., None]) + gold * g[..., None]
    img = shadow(layer(rgb, body), S, 0.5, (0, round(0.8 * S)), (50, 28, 14))
    if picture is None:
        m = medal(name, CHAPTER_TONE[name], size=20, art=CHAPTER_ART[name], seed=seed)
        paste(img, shadow(widened(m, S), 0.8 * S, 0.6, (0, S // 2)), 3.6 * S, h / 2 - 11.4 * S)
        words = english.split("|")
        es = min(9.6, 42 / (ImageFont.truetype(str(ANTIQUE), 100).getlength(english) / 100))
        t = glyphs(english, ANTIQUE, es * S, w, h, 27.5 * S, h * 0.475, anchor="lm")
    else:
        t = np.maximum(glyphs(kanji, BOKU, 24 * S, w, h, 9 * S, h * 0.38, anchor="lm"), glyphs(english, ANTIQUE, 11.5 * S, w, h, 9.5 * S, h * 0.75, anchor="lm"))
    img.alpha_composite(layer((10, 6, 8), np.clip(P.blur(t, 0.6 * S) * 1.4, 0, 0.75)))
    img.alpha_composite(layer((255, 240, 208), t))
    return img


def cover(img, w, h):
    k = max(w / img.width, h / img.height)
    big = img.resize((round(img.width * k), round(img.height * k)), Image.LANCZOS)
    x, y = (big.width - w) // 2, round((big.height - h) * 0.42)
    return big.crop((x, y, x + w, y + h))


def act(state):
    w, h = R.CARD[0] * S, 20 * S
    gx, gy = grid(w, h)
    body = box_mask(w, h, 0.8 * S, 0.8 * S, w - 1.6 * S, h - 2.4 * S, 3.0 * S)
    tone = {"default": (34, 22, 27), "hover": (128, 26, 24), "pressed": (78, 16, 16)}[state]
    rgb = np.array(tone, float) * (1.0 + 0.7 * np.exp(-((gy / h - 0.18) / 0.16) ** 2) + 0.4 * (noise(w, h, 8, 9, 4) - 0.5))[..., None]
    e = np.minimum(np.minimum(gx - 0.8 * S, w - 0.8 * S - gx), np.minimum(gy - 0.8 * S, h - 1.6 * S - gy)) / S
    gold = relief(np.exp(-((e - 1.9) / 0.42) ** 2) * S, GOLD, 1.5, 0.54, noise(w, h, 6, 30, 3))
    g = np.clip(np.exp(-((e - 1.9) / 0.34) ** 2) * 1.6, 0, 1)
    rgb = rgb * (1 - g[..., None]) + gold * g[..., None]
    return shadow(layer(rgb, body), S, 0.5, (0, round(0.7 * S)), (50, 28, 14))


def rule():
    w, h = 148 * S, 2 * S
    x, y = grid(w, h)
    dash = np.clip(np.sin(x / S * 1.9) * 3 + 1.4, 0, 1)
    return layer((132, 92, 48), np.clip(1.2 - np.abs(y - h / 2) / (0.34 * S), 0, 1) * dash * 0.75)


def leaf(mirror):
    w, h = R.LEFT[2] * S // 2, R.LEFT[3] * S // 2
    x, y = grid(w, h)
    u = x / w if mirror else 1 - x / w
    rgb = np.array(PAPER, float) * (0.99 - 0.30 * np.exp(-u * 7) - 0.16 * u ** 3 + 0.05 * (noise(w, h, 90, 6, 5) - 0.5))[..., None]
    ink = hills(w, h, 27, 0.84, 0.34)
    rgb = rgb * (1 - ink[..., None] * (1 - np.array((74, 70, 86)) / 255))
    return layer(rgb, np.ones((h, w)))


def veil():
    w, h = 640, 400
    x, y = np.meshgrid((np.arange(w) + 0.5) / w * 2 - 1, (np.arange(h) + 0.5) / h * 2 - 1)
    n = noise(w, h, 120, 5, 6)
    r = np.hypot(x * 0.95, y * 1.05)
    a = np.clip(0.66 + 0.34 * P.step(0.45, 1.25, r) + 0.22 * (n - 0.5), 0, 1)
    rgb = np.array((8, 6, 14), float) + np.array((26, 40, 62), float) * (np.clip(n - 0.38, 0, 1) * 1.7 * np.clip(1.25 - r, 0, 1))[..., None]
    k = 2
    wx, wy = np.meshgrid((np.arange(w) + 0.5) / h * 2 - w / h, y[:, 0])
    ghost = P.blur((wheel_height(wx * 0.82, wy * 0.82, 0.2) > 0.004).astype(float), 1.2)
    rgb = rgb + np.array((196, 146, 66), float) * (ghost * 0.17)[..., None]
    return layer(rgb, a)


def wisp(seed, tone):
    w, h = 256, 128
    x, y = np.meshgrid((np.arange(w) + 0.5) / w, (np.arange(h) + 0.5) / h * 2 - 1)
    warp = P.fbm(x * 3, y * 1.5 + 3, seed, 5, 5, 6)
    a = 0
    rng = np.random.default_rng(seed)
    for k in range(4):
        mid = 0.45 * np.sin(x * 5 + rng.uniform(0, 6)) * (1 - x * 0.4) + (warp - 0.5) * 1.5 + rng.uniform(-0.2, 0.2)
        a = np.maximum(a, np.exp(-((y - mid) / (0.035 + 0.10 * x)) ** 2) * (0.9 - 0.15 * k))
    a = a * P.step(0, 0.25, x) * P.step(1.0, 0.45, x) * (0.4 + 0.9 * warp) * P.step(1, 0.6, np.abs(y))
    return layer(np.array(tone, float) + 90 * (a ** 2)[..., None], np.clip(a * 0.85, 0, 1))


def embers(seed):
    w, h = 256, 256
    rng = np.random.default_rng(seed)
    a = np.zeros((h, w))
    x, y = grid(w, h)
    for _ in range(26):
        cx, cy, r = rng.uniform(8, w - 8), rng.uniform(8, h - 8), rng.uniform(0.7, 2.0)
        d = np.hypot(x - cx, y - cy)
        a = np.maximum(a, np.clip(r - d, 0, 1) + np.exp(-d / (r * 2.4)) * 0.45)
    return layer((255, 204, 116), np.clip(a, 0, 1))


def track(kind):
    w, h = 4 * S, 40 * S
    a = box_mask(w, h, (1.4 if kind == "track" else 0.6) * S, 0, (1.2 if kind == "track" else 2.8) * S, h, (0.6 if kind == "track" else 1.4) * S)
    if kind == "track":
        return layer((150, 116, 72), a * 0.45)
    x, y = grid(w, h)
    return layer(P.ramp(0.62 - 0.34 * np.abs(x / w * 2 - 1.15), GOLD), a)


def aura():
    x, y = P.grid(256)
    r = np.hypot(x, y)
    rays = 0.8 + 0.2 * np.cos(np.arctan2(y, x) * 8)
    return layer((255, 208, 118), np.clip(1 - r, 0, 1) ** 1.7 * rays * 0.95)


def gleam():
    w, h = 300, 116
    x, y = grid(w, h)
    e = np.minimum(np.minimum(x, w - x), np.minimum(y, h - y)) / 4
    a = np.exp(-e / 2.6) * 0.75 + 0.16 * np.exp(-(((x / w + y / h * 0.35) - 0.45) / 0.12) ** 2)
    return layer((255, 224, 150), a * box_mask(w, h, 2, 2, w - 4, h - 6, 10))


def ring():
    n = 36 * S
    x, y = grid(n, n)
    d = np.maximum(np.abs(x - n / 2), np.abs(y - n / 2)) / S
    return layer((232, 176, 66), np.clip(1.2 - np.abs(d - 16.6) / 0.55, 0, 1) * 0.95 + np.exp(-np.abs(d - 16.6) / 1.3) * 0.35)


def tag():
    w, h = 58 * S, 15 * S
    x, y = grid(w, h)
    body = box_mask(w, h, S, S, w - 2 * S, h - 2.6 * S, 3 * S)
    e = np.minimum(np.minimum(x - S, w - S - x), np.minimum(y - S, h - 1.6 * S - y)) / S
    rgb = np.array((30, 20, 25), float) + (P.ramp(np.full((h, w), 0.68), GOLD) - np.array((30, 20, 25), float)) * np.exp(-((e - 1.4) / 0.32) ** 2)[..., None]
    return shadow(layer(rgb, body), S, 0.6, (0, S // 2))
