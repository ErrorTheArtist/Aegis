import math

import numpy as np
from PIL import Image, ImageDraw

import gen_limitless as GL
import limitless_plan as LP
import paint as P

N = 256
INK = {"blue": (4, 8, 48), "red": (46, 2, 10), "purple": (26, 2, 52), "hole": (4, 4, 22)}


def blank(n=N):
    return Image.new("RGBA", (n, n), (0, 0, 0, 0))


def put(img, rgb, a):
    img.alpha_composite(P.rgba(rgb, a))


def lay(img, art, size, x=0, y=0, k=1.0):
    art = art.resize((round(size), round(size)), Image.LANCZOS)
    if k != 1.0:
        art.putalpha(art.getchannel("A").point(lambda v: int(v * k)))
    sheet = blank(img.size[0])
    sheet.paste(art, (round((img.size[0] - size) / 2 + x), round((img.size[1] - size) / 2 + y)))
    img.alpha_composite(sheet)


def backing(img, tone, r=0.80, k=0.88):
    x, y = P.grid(img.size[0])
    put(img, INK[tone], np.clip((r - np.hypot(x, y)) * 5, 0, 1) * k)


def lying(tone, wide, turn, flat, side):
    x, y = P.grid(N)
    c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    u, v = (x * c + y * s) / wide, (-x * s + y * c) / (wide * flat)
    r, a = np.hypot(u, v), np.arctan2(v, u)
    flow = P.fbm((a / P.TAU + 0.5) * 9 + np.log(np.maximum(r, 0.05)) * 3, r * 6, 127, 4, 9, 6)
    band = P.step(0.58, 0.68, r) * P.step(1.0, 0.80, r)
    k = np.clip(band * (0.35 + 1.0 * P.ridge(flow) ** 1.6) + np.exp(-((r - 0.70) / 0.045) ** 2) * 0.8, 0, 1)
    k = k * (np.clip(v * 14 + 0.5, 0, 1) if side == "front" else np.clip(0.5 - v * 14, 0, 1))
    return k, GL.tone(tone, np.clip(0.34 + k * 0.52, 0, 1))


def orb(tone, size=0.62, ring=0.94, turn=-24, flat=0.30, rays=0.0):
    img = blank()
    backing(img, tone, 0.86, 0.80)
    lay(img, GL.halo_frame(tone, 0), N * 1.0)
    if rays:
        lay(img, GL.rays_frame(tone, 1), N * 1.15, k=rays)
    k, rgb = lying(tone, ring, turn, flat, "back")
    put(img, rgb, k * 0.9)
    lay(img, GL.core_frame(tone, 0), N * size / 0.70)
    k, rgb = lying(tone, ring, turn, flat, "front")
    put(img, INK[tone], np.clip(P.blur(k, 4) * 1.2, 0, 0.7))
    put(img, rgb, k)
    return img


def lapse_blue():
    img = orb("blue", 0.60, 0.97, -26, 0.30)
    rng = np.random.default_rng(5)
    dots = Image.new("L", (N, N), 0)
    d = ImageDraw.Draw(dots)
    for i in range(16):
        a = i / 16 * math.tau + rng.uniform(-0.15, 0.15)
        r0, r1 = rng.uniform(0.74, 0.84), rng.uniform(0.90, 0.99)
        p = [(N / 2 * (1 + math.cos(a + 0.24 * k) * (r0 + (r1 - r0) * k)), N / 2 * (1 + math.sin(a + 0.24 * k) * (r0 + (r1 - r0) * k))) for k in (0, 0.5, 1)]
        d.line(p, fill=255, width=6, joint="curve")
    a = np.asarray(dots, float) / 255
    put(img, GL.tone("blue", np.full((N, N), 0.72)), P.blur(a, 1.2))
    return img


def reversal_red():
    img = blank()
    x, y = P.grid(N)
    r, a = np.hypot(x, y), np.arctan2(y, x)
    k = np.zeros((N, N))
    rng = np.random.default_rng(11)
    for i in range(14):
        c = i / 14 * math.tau + 0.12
        d = np.abs((a - c + math.pi) % math.tau - math.pi)
        long = 0.98 if i % 2 == 0 else rng.uniform(0.74, 0.86)
        k = np.maximum(k, np.clip((0.20 * np.clip(1 - r / long, 0, 1) - d) * 26, 0, 1) * (r > 0.3))
    put(img, INK["red"], np.clip(P.blur(k, 5) * 2.2, 0, 0.95))
    put(img, GL.tone("red", np.clip(0.86 - r * 0.55, 0, 1)), k)
    lay(img, GL.halo_frame("red", 0), N * 0.95)
    lay(img, GL.core_frame("red", 0), N * 0.58 / 0.70)
    return img


def hollow_purple():
    img = blank()
    x, y = P.grid(N)
    backing(img, "purple", 0.92, 0.84)
    for tone, off, seed in (("blue", math.pi * 0.86, 3), ("red", -math.pi * 0.14, 4)):
        r, a = np.hypot(x, y), np.arctan2(y, x)
        t = ((a - off) % math.tau) / math.tau
        body = np.clip(1 - np.abs(r - (0.84 - 0.24 * t)) / (0.19 * np.clip(1 - t / 0.62, 0, 1) * np.clip(t / 0.10, 0, 1) ** 0.6 + 1e-6), 0, 1)
        flow = P.fbm(t * 12, r * 7, seed, 3, 12, 7)
        k = np.clip(body * (0.65 + 0.8 * P.ridge(flow)), 0, 1) * (t < 0.62)
        put(img, GL.tone(tone, np.clip(0.34 + k * 0.45, 0, 1)), np.clip(k * 1.5, 0, 1))
    lay(img, GL.halo_frame("purple", 0), N * 0.92)
    lay(img, GL.core_frame("purple", 0), N * 0.60 / 0.70)
    return img


def loop(grow=1.0):
    x, y = P.grid(N)
    best = np.full((N, N), 9.0)
    way = np.zeros((N, N))
    for t in np.linspace(0, math.tau, 220, endpoint=False):
        s = 1 + math.sin(t) ** 2
        px, py = 0.80 * grow * math.cos(t) / s, 1.0 * grow * math.sin(t) * math.cos(t) / s
        d = np.hypot(x - px, y - py)
        way = np.where(d < best, (t / math.tau) % 1, way)
        best = np.minimum(best, d)
    return best, way


def infinity(on=False):
    img = blank()
    x, y = P.grid(N)
    r = np.hypot(x, y)
    if on:
        put(img, INK["blue"], np.clip((0.97 - r) * 6, 0, 1) * 0.92)
        put(img, GL.tone("blue", np.clip(0.75 - r * 0.6, 0, 1)), np.clip(1 - r, 0, 1) ** 0.8 * 0.85)
        a = np.arctan2(y, x)
        ring = np.exp(-((r - 0.90) / 0.035) ** 2)
        cells = P.ridge(P.fbm((a / P.TAU + 0.5) * 16, r * 5, 61, 2, 16, 5)) ** 4
        put(img, GL.tone("blue", np.clip(0.55 + ring * 0.4, 0, 1)), np.clip(ring + cells * P.step(0.55, 0.85, r) * P.step(0.97, 0.88, r) * 0.7, 0, 1))
    d, way = loop(0.92 if on else 0.98)
    fat = 0.135 if on else 0.150
    body = np.clip((fat - d) * 40, 0, 1)
    put(img, INK["blue"], np.clip((fat + 0.075 - d) * 40, 0, 1) * 0.96)
    bright = np.clip(1 - (d / fat) ** 2, 0, 1)
    t = (0.52 + 0.48 * bright) if on else (0.24 + 0.40 * bright)
    put(img, GL.tone("blue", np.clip(t, 0, 1)), body)
    over = np.minimum(np.abs(way - 0.25), 1 - np.abs(way - 0.25))
    seam = np.exp(-((over - 0.050) / 0.010) ** 2) * (np.abs(x) < 0.26)
    put(img, INK["blue"], P.blur(seam * body, 2) * (0.55 if on else 0.85))
    if on:
        lay(img, GL.rays_frame("blue", 2), N * 0.72, x=-N * 0.27, y=-N * 0.17, k=0.9)
    return img


RUNNER = {"head": (0.24, -0.66, 0.135), "limbs": [
    ((0.12, -0.38), (-0.10, 0.06), 0.24), ((0.16, -0.42), (0.44, -0.24), 0.10), ((0.44, -0.24), (0.68, -0.44), 0.08), ((0.04, -0.40), (-0.30, -0.38), 0.10), ((-0.30, -0.38), (-0.50, -0.14), 0.08),
    ((-0.08, 0.08), (0.30, 0.20), 0.16), ((0.30, 0.20), (0.24, 0.64), 0.11), ((0.24, 0.64), (0.38, 0.68), 0.07), ((-0.10, 0.08), (-0.32, 0.44), 0.15), ((-0.32, 0.44), (-0.74, 0.54), 0.10), ((-0.74, 0.54), (-0.80, 0.40), 0.07)]}


def runner(dx, dy, k):
    img = Image.new("L", (N, N), 0)
    d = ImageDraw.Draw(img)
    q = lambda x, y: ((x * k + dx + 1) * N / 2, (y * k + dy + 1) * N / 2)
    for a, b, w in RUNNER["limbs"]:
        r = w * k * N / 4
        d.line([q(*a), q(*b)], fill=255, width=round(2 * r))
        for p in (a, b):
            c = q(*p)
            d.ellipse((c[0] - r, c[1] - r, c[0] + r, c[1] + r), fill=255)
    x, y, r = RUNNER["head"]
    c, r = q(x, y), r * k * N / 2
    d.ellipse((c[0] - r, c[1] - r, c[0] + r, c[1] + r), fill=255)
    return np.asarray(img, float) / 255


def blue_step():
    img = blank()
    x, y = P.grid(N)
    lines = np.zeros((N, N))
    rng = np.random.default_rng(3)
    for _ in range(13):
        h, a, b = rng.uniform(-0.62, 0.66), rng.uniform(-0.98, -0.6), rng.uniform(-0.1, 0.4)
        w = rng.uniform(0.012, 0.030)
        t = np.clip((x - a) / (b - a), 0, 1)
        lines = np.maximum(lines, np.clip((w * t - np.abs(y - h)) * 60, 0, 1) * (x > a) * (x < b))
    put(img, INK["blue"], np.clip(P.blur(lines, 3) * 1.8, 0, 0.8))
    put(img, GL.tone("blue", np.clip(0.30 + (x + 1) * 0.28, 0, 1)), lines * 0.9)
    for dx, k, v in ((-0.42, 0.50, 0.34), (-0.16, 0.80, 0.48)):
        m = runner(dx, 0.02, 1.0)
        put(img, INK["blue"], np.clip(P.blur(m, 3) * 1.6, 0, 1) * k * 0.8)
        put(img, GL.tone("blue", np.full((N, N), v)), m * k)
    m = runner(0.16, 0.02, 1.12)
    put(img, INK["blue"], np.clip(P.blur(m, 5) * 3.2, 0, 0.97))
    put(img, GL.tone("blue", np.clip(0.92 - np.clip(P.blur(m, 9) - 0.35, 0, 1) * 0.55, 0, 1)), m)
    return img


def unlimited_void():
    img = blank()
    x, y = P.grid(N)
    r = np.hypot(x, y)
    put(img, (6, 6, 30), np.clip((0.97 - r) * 9, 0, 1))
    clouds = P.fbm(x * 2.4 + 3, y * 2.4 + 3, 71, 4, 6, 6)
    put(img, P.ramp(clouds, [(0, (10, 10, 60)), (0.5, (46, 40, 150)), (0.8, (120, 96, 230)), (1, (200, 190, 255))]), np.clip(clouds * 1.6 - 0.45, 0, 0.8) * np.clip((0.95 - r) * 9, 0, 1))
    rng = np.random.default_rng(9)
    stars = np.zeros((N, N))
    for _ in range(46):
        a, q = rng.uniform(0, math.tau), math.sqrt(rng.uniform(0.2, 0.84))
        stars = np.maximum(stars, np.exp(-(np.hypot(x - q * math.cos(a), y - q * math.sin(a)) / rng.uniform(0.012, 0.032)) ** 2))
    put(img, (240, 246, 255), stars)
    put(img, (190, 204, 255), np.exp(-((r - 0.925) / 0.030) ** 2))
    k, rgb = lying("hole", 0.90, -18, 0.26, "back")
    put(img, rgb, k)
    put(img, (150, 176, 255), np.clip(np.exp(-((r - 0.43) / 0.10) ** 2), 0, 1) * 0.9)
    put(img, (2, 2, 8), np.clip((0.385 - r) * 40, 0, 1))
    put(img, (244, 248, 255), np.exp(-((r - 0.395) / 0.030) ** 2))
    k, rgb = lying("hole", 0.90, -18, 0.26, "front")
    put(img, (4, 4, 22), np.clip(P.blur(k, 4) * 1.1, 0, 0.6))
    put(img, rgb, k)
    return img


ICONS = {"infinity": infinity, "infinity_open": lambda: infinity(True), "blue_step": blue_step, "lapse_blue": lapse_blue, "reversal_red": reversal_red, "hollow_purple": hollow_purple, "unlimited_void": unlimited_void}


def icon(name, n=64):
    img = ICONS[name]()
    a = np.asarray(P.shrink(img, N // n), float)
    alpha = a[..., 3]
    a[..., 3] = np.clip((alpha - 14) * 1.12, 0, 255)
    return Image.fromarray(a.round().astype(np.uint8), "RGBA")


def sheet(path):
    out = Image.new("RGB", (len(ICONS) * 270, 380), (139, 139, 139))
    for i, n in enumerate(ICONS):
        art = icon(n)
        out.paste(art.resize((256, 256), Image.NEAREST), (i * 270 + 7, 6), art.resize((256, 256), Image.NEAREST))
        for j, (bg, s) in enumerate((((30, 34, 56), 32), ((139, 139, 139), 32), ((14, 14, 18), 48))):
            pad = Image.new("RGB", (60, 60), bg)
            small = art.resize((s, s), Image.BOX)
            pad.paste(small, ((60 - s) // 2,) * 2, small)
            out.paste(pad, (i * 270 + 10 + j * 70, 290))
    out.save(path)


if __name__ == "__main__":
    import sys
    sheet(sys.argv[1])
