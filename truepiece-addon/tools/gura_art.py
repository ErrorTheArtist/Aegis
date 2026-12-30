import math
import random

import numpy as np
from PIL import Image, ImageDraw

from haki_art import blurred, bolt_mask, branches, fbm, grid, jag, lerp, over, rgba, smooth

NAVY = np.array([12, 40, 92], float)
SEA = np.array([48, 122, 200], float)
ICE = np.array([168, 222, 250], float)
SNOW = np.array([255, 255, 255], float)
WATER = [np.array(c, float) for c in ((6, 44, 88), (10, 74, 126), (18, 112, 164), (44, 158, 196), (110, 206, 222), (192, 238, 242), (250, 254, 255))]
SOILS = ("stone", "dirt", "sand", "nether", "end", "snow", "water")
EARTH = {
    "stone": (((92, 92, 98), (150, 150, 156)), ((66, 66, 74), (124, 122, 128))),
    "dirt": (((58, 104, 42), (118, 172, 74)), ((74, 50, 34), (142, 102, 68))),
    "sand": (((190, 170, 118), (236, 222, 172)), ((156, 134, 88), (216, 196, 142))),
    "nether": (((74, 24, 28), (142, 58, 58)), ((48, 14, 18), (112, 40, 40))),
    "end": (((186, 188, 134), (234, 236, 188)), ((140, 142, 98), (206, 206, 158))),
    "snow": (((206, 224, 240), (252, 254, 255)), ((130, 170, 206), (206, 228, 244))),
    "water": (((18, 104, 160), (120, 210, 226)), ((8, 60, 108), (44, 150, 192))),
}


def cracked(masks, ss, rim=1.5, halo=7.0, glow=0.42):
    outer, inner = masks
    line = np.asarray(outer, float) / 255
    core = np.asarray(inner, float) / 255
    near = np.clip(np.maximum(line, blurred(outer, rim * ss) * 2.6), 0, 1)
    far = np.clip(blurred(outer, halo * ss) * 2.6, 0, 1)
    rgb = lerp(ICE, SEA, np.clip(near * 1.2, 0, 1))
    rgb = lerp(rgb, NAVY, np.clip(near * 1.5 - 0.7, 0, 1) * 0.85)
    rgb = lerp(rgb, SNOW, np.clip(line * 1.4, 0, 1))
    rgb = lerp(rgb, SNOW, core)
    alpha = np.maximum.reduce([line, near * 0.9, far * glow])
    pre = np.dstack([rgb * alpha[..., None], alpha * 255])
    h, w = line.shape
    small = pre.reshape(h // ss, ss, w // ss, ss, 4).mean((1, 3))
    a = small[..., 3:4] / 255
    return rgba(small[..., :3] / np.maximum(a, 1e-4), small[..., 3] / 255)


class Pane:
    def __init__(self, seed, arms=12, rings=(0.09, 0.22, 0.4, 0.62, 0.88)):
        rnd = random.Random(seed)
        self.seed, self.arms, self.n = seed, arms, len(rings)
        self.angles = [(i + rnd.uniform(-0.27, 0.27)) / arms * math.tau for i in range(arms)]
        self.node = []
        for a in self.angles:
            row = []
            for j, r in enumerate(rings):
                t, q = a + rnd.uniform(-0.1, 0.1) * (1.2 - r), min(0.97, r * rnd.uniform(0.84, 1.14))
                row.append((math.cos(t) * q, math.sin(t) * q))
            self.node.append(row)
        self.edges = {}
        for i in range(arms):
            k = (i + 1) % arms
            self.edges["c", i] = jag(rnd, (0.0, 0.0), self.node[i][0], 0.05, 2)
            for j in range(self.n):
                self.edges["r", i, j] = jag(rnd, self.node[i][j], self.node[k][j], 0.06, 3)
                if j + 1 < self.n:
                    self.edges["a", i, j] = jag(rnd, self.node[i][j], self.node[i][j + 1], 0.07, 3)
        self.bright = {(i, j): rnd.random() for i in range(arms) for j in range(self.n)}
        self.drop = {k for k in self.edges if k[0] == "r" and rnd.random() < 0.2}
        self.spurs = []
        for i in range(arms):
            x, y = self.node[i][-1]
            a, r = math.atan2(y, x) + rnd.uniform(-0.14, 0.14), math.hypot(x, y)
            tip = min(1.0, r + rnd.uniform(0.04, 0.2))
            self.spurs += branches(rnd, jag(rnd, (x, y), (math.cos(a) * tip, math.sin(a) * tip), 0.08, 4), 1, 0.12, 0.9, 0.25, (25, 60), 0)
            for _ in range(2):
                j = rnd.randint(1, self.n - 2)
                (x0, y0), (x1, y1) = self.node[i][j], self.node[(i + 1) % arms][j + 1]
                k = rnd.uniform(0.35, 0.75)
                self.spurs.append((jag(rnd, (x0, y0), (x0 + (x1 - x0) * k, y0 + (y1 - y0) * k), 0.1, 4), 0.55, 0.2))

    def cell(self, i, j):
        k = (i + 1) % self.arms
        if j == 0:
            return self.edges["c", i] + self.edges["r", i, 0][1:] + self.edges["c", k][::-1][1:]
        return (self.edges["a", i, j - 1] + self.edges["r", i, j][1:] + self.edges["a", k, j - 1][::-1][1:] + self.edges["r", i, j - 1][::-1][1:-1])

    def cells(self):
        return [(i, j) for j in range(self.n) for i in range(self.arms)]

    def lines(self, size, wide):
        at = lambda pts: [((x + 1) * size / 2, (y + 1) * size / 2) for x, y in pts]
        thick = lambda p: wide * (1.25 - 0.95 * math.hypot(*p))
        out = []
        for key, pts in self.edges.items():
            if key in self.drop:
                continue
            k = 1.0 if key[0] != "r" else 0.62
            out.append((at(pts), thick(pts[0]) * k, thick(pts[-1]) * k))
        out += [(at(pts), wide * a * 0.42, wide * b * 0.42) for pts, a, b in self.spurs]
        return out


def sheen(size, pane, power, ss=2):
    base = np.zeros((size, size, 4))
    u, v = grid(size, size)
    for i, j in pane.cells():
        b = pane.bright[i, j]
        m = Image.new("L", (size * ss, size * ss), 0)
        ImageDraw.Draw(m).polygon([((x + 1) * size * ss / 2, (y + 1) * size * ss / 2) for x, y in pane.cell(i, j)], fill=255)
        k = np.asarray(m.resize((size, size), Image.Resampling.BOX), float) / 255
        a = math.tau * ((b * 7.3) % 1)
        slant = 0.5 + 0.5 * np.sin((u * math.cos(a) + v * math.sin(a)) * (9 + 7 * b) + b * 20)
        far = 1 - 0.55 * j / pane.n
        if b > 0.8:
            col, alpha = lerp(ICE, SNOW, slant), 0.34 + 0.4 * slant
        elif b < 0.22:
            col, alpha = lerp(NAVY, SEA, slant), 0.2 + 0.16 * slant
        else:
            col, alpha = lerp(SEA, ICE, 0.4 + 0.6 * slant), 0.1 + 0.22 * slant * b
        base[..., :3] += col * k[..., None]
        base[..., 3] += alpha * far * power * k
    return rgba(base[..., :3], base[..., 3])


def web(size, pane, wide=5.0, grown=1.0, glass=1.0, glow=0.42, ss=2):
    img = cracked(bolt_mask(size, size, pane.lines(size, wide), ss, inner=0.5), ss, glow=glow)
    if glass > 0:
        img = over(sheen(size, pane, glass), img)
    u, v = grid(size, size)
    r = np.hypot(u - 0.5, v - 0.5) * 2
    a = np.asarray(img, float).copy()
    th = np.arctan2(v - 0.5, u - 0.5)
    edge = grown * (1.0 + 0.16 * np.sin(th * 5 + pane.seed) + 0.1 * np.sin(th * 11))
    a[..., 3] *= smooth(edge + 0.02, edge - 0.08, r) if grown < 1 else 1
    hot = np.exp(-((r / 0.13) ** 2)) * min(1, grown * 2)
    a[..., :3] = a[..., :3] * (1 - hot[..., None]) + 255 * hot[..., None]
    a[..., 3] = np.maximum(a[..., 3], hot * 255) * smooth(1.0, 0.94, r)
    return Image.fromarray(np.round(np.clip(a, 0, 255)).astype(np.uint8), "RGBA")


def splinter(pane, key, scale, ss=3):
    pts = pane.cell(*key)
    x0, y0 = min(x for x, _ in pts), min(y for _, y in pts)
    x1, y1 = max(x for x, _ in pts), max(y for _, y in pts)
    w, h = max(4, math.ceil((x1 - x0) * scale) + 2), max(4, math.ceil((y1 - y0) * scale) + 2)
    at = [((x - x0) * scale * ss + ss, (y - y0) * scale * ss + ss) for x, y in pts]
    body, line = Image.new("L", (w * ss, h * ss), 0), Image.new("L", (w * ss, h * ss), 0)
    ImageDraw.Draw(body).polygon(at, fill=255)
    ImageDraw.Draw(line).line(at + at[:1], fill=255, width=ss * 2)
    b, k = (np.asarray(m.resize((w, h), Image.Resampling.BOX), float) / 255 for m in (body, line))
    u, v = grid(w, h)
    f = pane.bright[key]
    gleam = smooth(0.55, 0.62, np.sin((u + v * 0.7) * 5 + f * 9) * 0.5 + 0.5)
    rgb = lerp(lerp(SEA, ICE, 0.35 + 0.65 * v), SNOW, np.clip(gleam * 0.8 + k, 0, 1))
    return rgba(rgb, np.clip(np.maximum(b * (0.42 + 0.34 * gleam), k * 0.95), 0, 1)), (x0, y0, x1, y1)


def fin(w, h, seed):
    u, v = grid(w, h)
    rays = fbm(u * 26, v * 1.6, seed, 3)
    a = np.maximum(smooth(0.5, 0.0, v) * smooth(0.42, 0.66, rays), np.exp(-((v / 0.09) ** 2)))
    rgb = lerp(ICE, SNOW, np.clip(1.1 - v * 1.6, 0, 1))
    rgb = lerp(rgb, SEA, smooth(0.25, 0.8, v) * 0.7)
    return rgba(rgb, a * smooth(0, 0.03, u) * smooth(1, 0.8, u) * smooth(1.0, 0.5, v))


def looped(fn, phase):
    return fn(phase) * (1 - phase) + fn(phase - 1) * phase


def shell(w, h, seed, phase, wrap=12, veil=0.2, power=1.0):
    u, v = grid(w, h)
    warp = fbm(u * wrap, v * 5, seed + 1, 3, wrap)
    n = looped(lambda q: fbm(u * wrap + warp * 1.5, v * 6 - q * 1.7, seed, 3, wrap), phase)
    ripple = np.abs(n - 0.5)
    line = np.exp(-((ripple / 0.022) ** 2))
    soft = np.exp(-((ripple / 0.07) ** 2))
    rgb = lerp(lerp(SEA, ICE, 0.45 + soft * 0.5), SNOW, line)
    return rgba(rgb, (veil * (0.55 + warp * 0.6) + soft * 0.3 + line * 0.62) * power)


def hoop(size, seed, wide=0.05):
    u, v = grid(size, size)
    x, y = (u - 0.5) * 2, (v - 0.5) * 2
    r, th = np.hypot(x, y), np.arctan2(y, x)
    wob = 0.022 * np.sin(th * 7 + seed) + 0.014 * np.sin(th * 17 + seed * 2)
    d = r - 0.86 - wob
    line = np.exp(-((d / wide) ** 2))
    second = np.exp(-(((r - 0.68 + wob) / (wide * 0.5)) ** 2)) * 0.6
    blue = np.exp(-((d / (wide * 2.1)) ** 2))
    rgb = lerp(SEA, SNOW, np.clip(line * 1.4 + second, 0, 1))
    return rgba(rgb, np.maximum.reduce([line, second, blue * 0.5]) * smooth(1.0, 0.97, r))


def dome(w, h, seed, k, n=8):
    u, v = grid(w, h)
    y = 1 - v
    age = k / (n - 1)
    base = shell(w, h, seed, (k * 0.37) % 1, 16, 0.12, 1.0)
    rnd = random.Random(seed + 5)
    lines = []
    for i in range(11):
        x = (i + rnd.uniform(-0.35, 0.35)) / 11 * w
        main = jag(rnd, (x, h + 2), (x + rnd.uniform(-0.09, 0.09) * w, rnd.uniform(0.0, 0.42) * h), 0.07, 7, 1.3)
        lines += branches(rnd, main, 6, h * 0.62, 3.6, 1.0, (30, 80))
    veins = cracked(bolt_mask(w, h, lines, 2, wrap=True), 2, 1.1, 5.0, 0.36)
    img = over(base, veins)
    a = np.asarray(img, float).copy()
    skirt = np.exp(-((y / 0.13) ** 2))
    a[..., :3] = a[..., :3] * (1 - skirt[..., None]) + 255 * skirt[..., None]
    a[..., 3] = np.maximum(a[..., 3], skirt * 235)
    eat = fbm(u * 26, v * 7, seed + 9, 3, 26)
    keep = 1 - age
    a[..., 3] *= (0.9 * keep ** 0.65 + 0.02) * smooth(0.7 - 0.62 * keep, 0.95 - 0.62 * keep, eat + 0.2)
    return Image.fromarray(np.round(np.clip(a, 0, 255)).astype(np.uint8), "RGBA")


def tones(k, stops):
    n = len(stops) - 1
    i = np.clip(np.floor(k * (n + 1)), 0, n).astype(int)
    return np.array(stops)[i]


def soil(w, h, name, top, seed):
    lo, hi = (np.array(c, float) for c in EARTH[name][0 if top else 1])
    u, v = grid(w, h)
    n = fbm(u * 6, v * 6, seed, 4, 6)
    fine = fbm(u * 20, v * 20, seed + 2, 2, 20)
    k = np.clip(0.42 + (n - 0.5) * 1.3 + (fine - 0.5) * 0.8, 0, 1)
    rgb = lerp(lo, hi, np.floor(k * 6) / 5)
    cut = np.exp(-(((fbm(u * 4 + 3, v * 4, seed + 7, 3, 4) - 0.5) / 0.016) ** 2))
    rgb = lerp(rgb, lo * 0.55, cut * 0.8)
    if not top:
        band = EARTH[name][0]
        crust = v < 0.13 + 0.09 * (fbm(u * 9, np.zeros_like(u), seed + 4, 2, 9) - 0.5) * 2
        rgb = np.where(crust[..., None], lerp(np.array(band[0], float), np.array(band[1], float), k), rgb)
        rgb = rgb * (1.02 - 0.3 * v)[..., None]
    if name == "water":
        foam = smooth(0.62, 0.7, n + (0.12 if top else 0) * fine)
        rgb = lerp(rgb, SNOW, foam * 0.85)
    return rgba(rgb, np.ones(u.shape))


def sea_front(w, h, seed, phase):
    u, v = grid(w, h)
    y = 1 - v
    bend = fbm(u * 5, y * 1.6, seed + 3, 3, 5) - 0.5
    streak = looped(lambda q: fbm(u * 22 + bend * 5, y * 2.4 - q * 1.5, seed, 4, 22), phase)
    wide = looped(lambda q: fbm(u * 7 + bend * 3, y * 1.7 - q * 1.1, seed + 5, 3, 7), phase)
    k = 0.06 + 0.5 * y ** 1.25 + (streak - 0.5) * 0.75 + (wide - 0.5) * 0.55
    lace = np.exp(-(((streak - 0.52) / 0.03) ** 2)) * smooth(0.15, 0.75, y + (wide - 0.5))
    k = np.maximum(k, lace * 0.92)
    foot = smooth(0.17, 0.05, y + (wide - 0.5) * 0.25)
    crest = smooth(0.8, 0.94, y + (streak - 0.5) * 0.35)
    k = np.maximum.reduce([k, foot * 0.98, crest])
    return rgba(tones(np.clip(k, 0, 0.999), WATER), np.ones(u.shape))


def sea_back(w, h, seed, phase):
    u, v = grid(w, h)
    y = 1 - v
    n = looped(lambda q: fbm(u * 12, y * 3 + q * 1.2, seed, 4, 12), phase)
    k = 0.05 + 0.34 * y + (n - 0.5) * 0.9
    return rgba(tones(np.clip(k, 0, 0.86), WATER), np.ones(u.shape))


def sea_crest(w, h, seed, phase):
    u, v = grid(w, h)
    streak = looped(lambda q: fbm(u * 30, v * 1.6 - q * 1.4, seed, 4, 30), phase)
    k = 0.6 + 0.42 * v + (streak - 0.5) * 1.1
    return rgba(tones(np.clip(k, 0.32, 0.999), WATER), np.ones(u.shape))


def foam(w, h, seed, phase):
    u, v = grid(w, h)
    n = looped(lambda q: fbm(u * 7 + q * 0.6, v * 7 - q, seed, 4, 7), phase)
    hole = smooth(0.5, 0.44, n)
    rgb = lerp(SNOW, WATER[4], hole)
    rgb = lerp(rgb, WATER[3], smooth(0.38, 0.33, n))
    return rgba(np.round(rgb / 12) * 12, np.ones(u.shape))


def spray_strip(w, h, seed):
    u, v = grid(w, h)
    n = fbm(u * 30, v * 6, seed, 4, 30)
    lift = fbm(u * 9, np.zeros_like(u), seed + 2, 3, 9)
    a = smooth(0.42, 0.62, n + 0.35 * (v - 0.35) + (lift - 0.5) * 0.5) * smooth(0.0, 0.5, v) * smooth(1.0, 0.82, v)
    return rgba(lerp(ICE, SNOW, smooth(0.45, 0.75, n)), a * 0.85)


def star(size, seed, arms=9, wide=6.5):
    pane = Pane(seed, arms, (0.12, 0.3, 0.55, 0.85))
    return web(size, pane, wide, 1.0, 0.7, 0.5)


def rent(size, seed):
    pane = Pane(seed, 11, (0.1, 0.27, 0.5, 0.8))
    return web(size, pane, 7.5, 1.0, 0.0, 0.62)


def drops(size, seed):
    u, v = grid(size, size)
    x, y = (u - 0.5) * 2, (v - 0.5) * 2
    d = np.hypot(x, y * (1.0 + 0.25 * (y < 0)))
    lit = np.exp(-(((x + 0.28) ** 2 + (y + 0.3) ** 2) / 0.05))
    return rgba(lerp(lerp(WATER[4], ICE, smooth(0.9, 0.3, d)), SNOW, lit), smooth(0.92, 0.8, d) * (0.62 + 0.3 * smooth(0.4, 0.85, d) + lit * 0.4))


def mist(size, seed):
    img = Image.new("RGBA", (size * 2, size * 2), (0, 0, 0, 0))
    u, v = grid(size, size)
    x, y = (u - 0.5) * 2, (v - 0.5) * 2
    for k in range(4):
        n = fbm(u * 4, v * 4, seed + k, 4, 0)
        d = np.hypot(x, y) + (n - 0.5) * 0.75
        rgb = lerp(lerp(WATER[4], ICE, smooth(0.95, 0.4, d + y * 0.3)), SNOW, smooth(0.75, 0.25, d + (y + x) * 0.25))
        img.paste(rgba(rgb, smooth(0.95, 0.35, d) * 0.95), (k % 2 * size, k // 2 * size))
    return img


def ripples(size, seed):
    u, v = grid(size, size)
    x, y = (u - 0.5) * 2, (v - 0.5) * 2
    r, th = np.hypot(x, y), np.arctan2(y, x)
    wob = 0.012 * np.sin(th * 9 + seed) + 0.008 * np.sin(th * 23 + seed)
    a, rgb = np.zeros(r.shape), np.zeros((*r.shape, 3)) + ICE
    for at, wide, k in ((0.93, 0.02, 1.0), (0.8, 0.014, 0.6), (0.69, 0.01, 0.36)):
        d = r - at - wob
        line, blue = np.exp(-((d / wide) ** 2)), np.exp(-(((d + wide * 2) / (wide * 2)) ** 2))
        rgb = lerp(lerp(rgb, SEA, blue * 0.9), SNOW, line)
        a = np.maximum.reduce([a, line * k, blue * 0.5 * k])
    a = np.maximum(a, smooth(0.45, 0.9, r) * smooth(0.95, 0.9, r) * 0.16)
    return rgba(rgb, a * smooth(1.0, 0.97, r))


def chips(size, seed, n=4):
    rnd = random.Random(seed)
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    c, ss = size // n, 4
    for i in range(n):
        for j in range(n):
            sides = rnd.choice((3, 3, 4))
            pts = [(q + rnd.uniform(-0.26, 0.26)) / sides * math.tau for q in range(sides)]
            shape = [(c / 2 + math.cos(a) * c * rnd.uniform(0.24, 0.47), c / 2 + math.sin(a) * c * rnd.uniform(0.24, 0.47)) for a in pts]
            body, line = Image.new("L", (c * ss, c * ss), 0), Image.new("L", (c * ss, c * ss), 0)
            big = [(x * ss, y * ss) for x, y in shape]
            ImageDraw.Draw(body).polygon(big, fill=255)
            ImageDraw.Draw(line).line(big + big[:1], fill=255, width=ss)
            b, k = (np.asarray(m.resize((c, c), Image.Resampling.BOX), float) / 255 for m in (body, line))
            u, v = grid(c, c)
            gleam = smooth(0.5, 0.6, (u + v) / 2 + rnd.uniform(-0.2, 0.2))
            rgb = lerp(lerp(SEA, ICE, 0.5 + 0.5 * v), SNOW, np.clip(gleam * 0.7 + k, 0, 1))
            img.paste(rgba(rgb, np.maximum(b * (0.5 + 0.35 * gleam), k)), (i * c, j * c))
    return img

