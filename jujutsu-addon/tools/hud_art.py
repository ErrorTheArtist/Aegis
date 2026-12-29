import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import hud_plan as Q
import paint as P
import path_art as B
import record_art as A

S = Q.S
VIOLET = [(0, (10, 0, 22)), (0.25, (62, 6, 118)), (0.5, (146, 34, 226)), (0.75, (232, 132, 255)), (1, (255, 240, 255))]
CRIMSON = [(0, (30, 0, 4)), (0.3, (116, 6, 14)), (0.55, (206, 28, 30)), (0.78, (255, 104, 74)), (1, (255, 226, 190))]
VENOM = [(0, (8, 22, 2)), (0.3, (38, 92, 8)), (0.55, (102, 176, 24)), (0.78, (186, 240, 84)), (1, (246, 255, 206))]
ASH = [(0, (6, 4, 8)), (0.3, (32, 26, 36)), (0.55, (74, 64, 82)), (0.78, (140, 126, 150)), (1, (224, 214, 232))]
AMBER = [(0, (40, 16, 2)), (0.3, (138, 74, 6)), (0.55, (226, 156, 28)), (0.78, (255, 218, 108)), (1, (255, 250, 220))]
SUN = [(0, (24, 6, 0)), (0.3, (130, 34, 6)), (0.55, (232, 110, 24)), (0.78, (255, 204, 96)), (1, (255, 250, 220))]
LACQUER = [(0, (5, 3, 7)), (0.42, (22, 12, 20)), (0.58, (54, 28, 38)), (0.76, (128, 74, 74)), (0.92, (224, 174, 150)), (1, (255, 242, 226))]
INK = (13, 8, 14)


def grid(w, h):
    x, y = A.grid(w, h)
    return x / S, y / S


def blade(x, y, w, h):
    tip = Q.SLANT * w
    long = math.hypot(tip, h)
    edge = ((x - w) * h + y * tip) / long
    return np.maximum(np.maximum(-x, edge), np.maximum(-y, y - h))


def field(box, w, h):
    x, y = grid(w, h)
    return blade(x - box[0], y - box[1], box[2], box[3])


def splash(gw, gh, bands, seed):
    w, h = round(gw * S), round(gh * S)
    x, y = grid(w, h)
    n = A.noise(w, h, seed, 5, 5, 3.0)
    hair = A.noise(w, h, seed + 3, 12, 4, 22.0)
    a = np.zeros((h, w))
    for cx, cy, rx, ry, k in bands:
        u, v = (x - cx) / rx, (y - cy) / ry
        d = np.maximum(np.abs(u) ** 2.4, 0) + np.abs(v + 0.10 * np.sin(u * 3 + seed)) ** 2.4
        a = np.maximum(a, k * np.clip((1.06 - d + (n - 0.5) * 0.9 - 1.5 * np.clip(u - 0.55, 0, 1) * np.clip((hair - 0.42) * 4, 0, 1)) * 2.4, 0, 1))
    return a * np.clip(np.minimum(np.minimum(x, gw - x), np.minimum(y, gh - y)) / 3, 0, 1)


def rail(img, box, seed, collar=True):
    w, h = img.size
    x, y = grid(w, h)
    d = field(box, w, h)
    n = A.noise(w, h, seed, 40, 3)
    body = B.cover(d - 2.6, 0.35)
    B.drop(img, body, 0.9 * S, 0.85, (0, 0.5 * S))
    rim = B.dome(d - 1.35, 1.45)
    B.put(img, A.relief(rim * S * 0.85, LACQUER, 1.0, 0.50, n) * np.clip((2.75 - d) / 0.6, 0.15, 1)[..., None], body)
    line = np.sqrt(np.clip(1 - ((d - 0.45) / 0.55) ** 2, 0, None))
    B.put(img, A.relief(line * 0.55 * S, A.GOLD, 1.0, 0.54, n), np.clip(line * 1.7, 0, 1))
    B.put(img, (17, 10, 18), B.cover(d + 0.05, 0.3))
    if collar:
        cx = box[0] - 1.2
        for off, wide, tall in ((0.0, 1.25, box[3] / 2 + 3.2), (2.2, 0.7, box[3] / 2 + 2.2)):
            q = B.slab(x - cx - off, y - box[1] - box[3] / 2, wide, tall, wide * 0.8)
            a = B.cover(q, 0.3)
            B.drop(img, a, 0.5 * S, 0.7, (0.3 * S, 0.3 * S))
            B.put(img, A.relief((B.dome(x - cx - off, wide * 1.15) + 0.12 * np.sin(y * 5.2)) * S, A.GOLD, 0.9, 0.50, n), a)
    tx, ty = box[0] + box[2] + 0.6, box[1] + 0.2
    q = np.abs(x - tx) * 0.75 + np.abs(y - ty) - 1.7
    B.put(img, A.relief(np.clip(-q, 0, None) * S * 0.8, A.GOLD, 1.0, 0.56, n), B.cover(q, 0.3))


def shine(img, box, notches=True):
    w, h = img.size
    x, y = grid(w, h)
    d = field(box, w, h)
    v = (y - box[1]) / box[3]
    inside = B.cover(d + 0.1, 0.3)
    B.put(img, (255, 250, 236), inside * np.exp(-((v - 0.20) / 0.10) ** 2) * 0.42)
    B.put(img, (0, 0, 0), inside * np.clip((v - 0.62) / 0.38, 0, 1) ** 1.5 * 0.45)
    B.put(img, (0, 0, 0), inside * np.exp(-np.clip(-d, 0, None) / 0.45) * 0.55)
    if notches:
        for i in range(1, 10):
            at = box[0] + (box[2] * (1 - Q.SLANT / 2)) * i / 10
            tall = v > (0.42 if i == 5 else 0.66)
            B.put(img, (8, 2, 4), inside * (np.abs(x - at) < 0.22) * tall * 0.75)


def ring_gold(img, cx, cy, r, wide, seed, ramp=A.GOLD, beads=0):
    w, h = img.size
    x, y = grid(w, h)
    x, y = x - cx, y - cy
    rr = np.hypot(x, y)
    n = A.noise(w, h, seed, 40, 3)
    d = np.abs(rr - r) - wide
    hgt = B.dome(rr - r, wide * 1.1)
    if beads:
        a = np.arctan2(y, x) / math.tau * beads
        hgt = hgt + 0.35 * wide * np.cos(a * math.tau)
    B.put(img, A.relief(hgt * S, ramp, 0.95, 0.50, n), B.cover(d, 0.3))


def back():
    w, h = Q.W * S, Q.H * S
    img = B.blank(w, h)
    a = splash(Q.W, Q.H, [(70, 14, 50, 11, 0.74), (66, 27, 50, 10, 0.72), (80, 39.5, 50, 8, 0.70), (27.5, 28, 30, 29, 0.62)], 5)
    B.put(img, INK, P.blur(a, 0.8) * 0.92)
    cx, cy = Q.CREST
    x, y = grid(w, h)
    r = np.hypot(x - cx, y - cy)
    B.drop(img, B.cover(r - Q.RIM, 0.4), 1.4 * S, 0.9, (0, 0.6 * S))
    B.put(img, (13, 8, 16), B.cover(r - Q.RIM + 0.5, 0.3))
    for box, seed in ((Q.HP, 11), (Q.CE, 12), (Q.FD, 13)):
        rail(img, box, seed)
    return img


def front():
    w, h = Q.W * S, Q.H * S
    img = B.blank(w, h)
    for box in (Q.HP, Q.CE, Q.FD):
        shine(img, box)
    cx, cy = Q.CREST
    x, y = grid(w, h)
    dx, dy = x - cx, y - cy
    r = np.hypot(dx, dy)
    n = A.noise(w, h, 14, 40, 3)
    lac = A.relief(B.dome(r - 21.9, 1.6) * S, LACQUER, 1.0, 0.50, n)
    B.put(img, lac, B.cover(np.abs(r - 21.9) - 1.25, 0.3))
    ring_gold(img, cx, cy, Q.RIM - 0.2, 0.62, 21)
    ring_gold(img, cx, cy, 20.75, 0.42, 22)
    ring_gold(img, cx, cy, 17.55, 0.55, 23, beads=64)
    for i in range(8):
        t = math.tau * (i + 0.5) / 8
        q = np.hypot(dx - 21.9 * math.cos(t), dy - 21.9 * math.sin(t))
        B.put(img, A.relief(B.dome(q, 1.25) * S, A.GOLD, 0.8, 0.50, n), B.cover(q - 1.1, 0.3))
    for t in (-math.pi / 2, 0, math.pi):
        q = np.abs((dx - 23.3 * math.cos(t))) + np.abs(dy - 23.3 * math.sin(t)) - 2.3
        a = B.cover(q, 0.3)
        B.drop(img, a, 0.4 * S, 0.6, (0, 0.3 * S))
        B.put(img, A.relief(np.clip(-q, 0, None) * S * 0.8, A.GOLD, 1.0, 0.54, n), a)
    for box, word in ((Q.HP, "HP"), (Q.CE, "CE")):
        a = A.glyphs(word, A.ANTIQUE, box[3] * 0.80 * S, w, h, (box[0] + 7.6) * S, (box[1] + box[3] * 0.47) * S)
        B.put(img, (14, 3, 10), np.clip(P.blur(a, 0.5 * S) * 3.4, 0, 1) * 0.92)
        B.put(img, (255, 236, 196), a)
    bx, by, bw, bh = Q.LEVEL
    q = B.slab(x - bx - bw / 2, y - by - bh / 2, bw / 2, bh / 2, 2.6)
    a = B.cover(q, 0.3)
    B.drop(img, a, 0.8 * S, 0.8, (0, 0.4 * S))
    B.put(img, np.array((58, 14, 20), float) * (1.25 - 0.5 * (y - by) / bh)[..., None], a)
    line = np.sqrt(np.clip(1 - ((q + 0.6) / 0.6) ** 2, 0, None))
    B.put(img, A.relief(line * 0.6 * S, A.GOLD, 1.0, 0.54, n), np.clip(line * 1.7, 0, 1))
    return img


def shrunk(img, n):
    return img.resize((n, n), Image.LANCZOS)


def crest(which):
    n = round(Q.FACE * 2 * S)
    k = 2
    x, y = P.grid(n * k)
    r = np.hypot(x, y)
    img = B.blank(n * k)
    tone = {"s": ((8, 18, 52), (34, 92, 190)), "c": ((26, 4, 14), (122, 12, 26)), "n": ((22, 16, 30), (74, 58, 92))}[which]
    lit = np.clip(1 - np.hypot(x + 0.2, y + 0.3), 0, 1) ** 1.2
    fog = A.noise(n * k, n * k, 33, 5, 5)
    B.put(img, np.array(tone[0], float) + (np.array(tone[1], float) - np.array(tone[0], float)) * (lit * (0.55 + 0.8 * fog))[..., None], B.cover(r - 0.985, 0.012))
    if which == "n":
        w = round(n * k * 0.86)
        art = A.wheel_frame(w, 0.0, None)
    else:
        w = round(n * k * 1.10)
        art = (B.sorcerer if which == "s" else B.curse)(w // 2).resize((w, w), Image.LANCZOS)
    at = (n * k - w) // 2
    top = B.blank(n * k)
    top.paste(art, (at, at))
    top = A.shadow(top, n * 0.03, 0.8, (0, 3))
    hole = B.cover(r - 0.985, 0.012)
    px = np.asarray(top, float).copy()
    px[..., 3] *= hole
    img.alpha_composite(Image.fromarray(np.clip(px, 0, 255).astype(np.uint8), "RGBA"))
    B.put(img, (0, 0, 0), hole * np.clip((r - 0.80) / 0.2, 0, 1) ** 2 * 0.62)
    return P.shrink(img, k)


def ring(k, n=Q.RINGS):
    size = 44 * S
    x, y = grid(size, size)
    x, y = x - 22, y - 22
    r = np.hypot(x, y)
    a = (np.arctan2(x, -y) / math.tau) % 1
    lo, hi = Q.RING
    mid, wide = (lo + hi) / 2, (hi - lo) / 2
    band = np.clip(1 - ((r - mid) / wide) ** 2, 0, 1)
    f = k / n
    on = np.clip((f - a) * math.tau * mid * 2 + 0.5, 0, 1) if k < n else np.ones_like(a)
    on = on * (k > 0)
    seg = np.clip(np.abs(((a * n) % 1) - 0.5) * -8 + 4.4, 0.25, 1)
    head = np.exp(-((np.abs(((a - f + 0.5) % 1) - 0.5) * math.tau * mid) / 1.6) ** 2) * (0 < k < n) * on
    v = 0.40 + 0.42 * band * seg + 0.35 * head
    return P.rgba(P.ramp(v, AMBER), np.clip(band * 2.2, 0, 1) * on)


def flow(ramp, gw, gh, seed, kind):
    w, h = round(gw * S), round(gh * S)
    x, y = grid(w, h)
    d = blade(x, y, gw, gh)
    v = y / gh
    a = B.cover(d - 0.25, 0.3)
    wide = w * 2
    one = P.tiled(wide, h, seed, 14, 2, 4, 0.55)
    two = P.tiled(wide, h, seed + 4, 26, 3, 3, 0.5)
    strip = B.blank(w * Q.FLOW, h)
    rng = np.random.default_rng(seed)
    for f in range(Q.FLOW):
        t = f / Q.FLOW
        p = np.roll(one, round(wide * t), 1)[:, :w]
        q = np.roll(two, round(wide * t * -1), 1)[:, :w]
        if kind == "blood":
            lum = 0.50 + 0.30 * (p - 0.5) + 0.16 * (q - 0.5) - 0.16 * np.abs(v - 0.42) * 2 + 0.10 * np.exp(-((v - 0.24) / 0.12) ** 2)
        else:
            web = np.clip(1 - np.abs(p - 0.5) * 9, 0, 1) ** 1.5
            lum = 0.40 + 0.34 * (q - 0.5) + 0.42 * web + 0.22 * np.exp(-((v - 0.5 - 0.10 * np.sin(x * 0.35 + t * math.tau)) / 0.20) ** 2) - 0.10 * np.abs(v - 0.5)
        rgb = P.ramp(np.clip(lum, 0, 1), ramp)
        if kind == "energy":
            lines = []
            for _ in range(3):
                x0 = rng.uniform(-10, gw - 16)
                pts = P.jag(rng, (x0 * S, rng.uniform(0.25, 0.75) * h), ((x0 + rng.uniform(16, 34)) * S, rng.uniform(0.25, 0.75) * h), 0.10, 5, 1.0)
                lines.append((pts, 1.6, 1.0))
            bolt = P.strokes(w, h, lines)
            rgb = rgb + (255 - rgb) * (bolt * 0.85 + P.blur(bolt, 2.4) * 0.6).clip(0, 1)[..., None]
        strip.paste(P.rgba(rgb, a), (f * w, 0))
    return strip


def covers():
    gw, gh = Q.HP[2:]
    w, h = gw * S, gh * S
    x, y = grid(w, h)
    d = blade(x, y, gw, gh)
    a = B.cover(d - 0.35, 0.3)
    hair = A.noise(w, h, 44, 5, 4, 0.16)
    fine = A.noise(w, h, 45, 26, 3, 0.4)
    span = gw * (1 - Q.SLANT / 2)
    out = []
    for i in range(Q.STEPS + 1):
        lean = Q.SLANT * gw * (0.5 - y / gh)
        at = span * i / Q.STEPS + lean + (hair - 0.5) * 3.4 + (fine - 0.5) * 1.4
        k = np.clip((x - at) / 0.55 + 0.5, 0, 1) if 0 < i < Q.STEPS else np.full_like(x, float(i == 0))
        out.append(P.white(a * k))
    return out


def alpha(img):
    return np.asarray(img.getchannel("A"), float) / 255


def halo(box, rgb, reach=2.6, k=1.0, gw=Q.W, gh=Q.H):
    w, h = round(gw * S), round(gh * S)
    d = field(box, w, h)
    g = np.exp(-np.abs(d - 0.8) / reach) * k
    return P.rgba(np.array(rgb, float), np.clip(g, 0, 1) * np.clip((d + 0.6) / 0.8, 0.25, 1))


def low():
    img = halo(Q.HP, (255, 40, 30), 2.8, 0.95)
    w, h = img.size
    x, y = grid(w, h)
    r = np.hypot(x - Q.CREST[0], y - Q.CREST[1])
    B.put(img, (255, 40, 30), np.exp(-np.abs(r - Q.RIM) / 2.0) * 0.7)
    return img


def fed():
    return halo(Q.FD, (255, 206, 96), 1.6, 0.8)


def golden():
    img = halo(Q.HP, (255, 214, 96), 1.6, 0.95)
    w, h = img.size
    d = field(Q.HP, w, h)
    B.put(img, (255, 240, 176), np.exp(-((d + 0.55) / 0.5) ** 2) * 0.9)
    return img


def brim(which):
    return halo(Q.CE, {"s": (80, 170, 255), "c": (190, 70, 255)}[which], 2.4, 0.75)


def flash():
    gw, gh = Q.CE[2] + 18, 26
    w, h = gw * S, gh * S
    box = (8, 9, *Q.CE[2:])
    strip = B.blank(w * 6, h)
    rng = np.random.default_rng(7)
    d = field(box, w, h)
    for f in range(6):
        one = B.blank(w, h)
        dark, red = [], []
        for i in range(5):
            x0 = rng.uniform(2, 30)
            pts = P.jag(rng, (x0 * S, rng.uniform(6, 20) * S), ((x0 + rng.uniform(24, 44)) * S, rng.uniform(3, 23) * S), 0.09, 6, 1.0)
            (dark if i % 2 else red).append((pts, 5.0, 1.6))
        r, k = P.strokes(w, h, red + dark), P.strokes(w, h, dark)
        B.put(one, (255, 24, 40), np.clip(np.exp(-np.abs(d) / 1.6) * 0.7 + P.blur(r, 1.8 * S) * 1.6 + P.blur(r, 0.5 * S) * 1.4, 0, 1))
        B.put(one, (255, 206, 200), P.strokes(w, h, [(p, 1.8, 1.0) for p, _, _ in red]))
        B.put(one, (10, 0, 6), k)
        strip.paste(one, (f * w, 0))
    return strip


def sealed():
    gw, gh = Q.CE[2] + 8, 18
    w, h = gw * S, gh * S
    x, y = grid(w, h)
    img = B.blank(w, h)
    box = (4, 5, *Q.CE[2:])
    d = field(box, w, h)
    B.put(img, (40, 36, 48), B.cover(d, 0.3) * 0.86)
    n = A.noise(w, h, 3, 40, 3)
    for slope, off in ((0.16, 0.0), (-0.16, 0.0)):
        c = (y - 9) - slope * (x - gw / 2) - off
        wave = 0.16 * np.sin((x + c) * 4.6)
        a = B.cover(np.abs(c) - 0.95, 0.3) * (x > 1) * (x < gw - 8)
        B.drop(img, a, 0.4 * S, 0.6, (0, 0.3 * S))
        B.put(img, A.relief((B.dome(c, 1.15) + wave) * S, B.STRAW, 0.9, 0.48, n), a)
    cx = gw / 2 - 4
    q = B.slab(x - cx, y - 9, 5.2, 7.8, 0.4)
    a = B.cover(q, 0.3)
    B.drop(img, a, 0.7 * S, 0.8, (0, 0.4 * S))
    B.put(img, np.array(A.PAPER, float) * (0.92 + 0.14 * n)[..., None], a)
    B.put(img, A.SHU, np.exp(-((q + 0.9) / 0.28) ** 2) * 0.8)
    B.put(img, A.SHU, A.brushed(A.glyphs("\u5c01", A.BOKU, 8.4 * S, w, h, cx * S, 9 * S), 6, 0.2))
    return img


class Pic:
    def __init__(self, gw=9, gh=9, k=4):
        self.k, self.gw, self.gh = k, gw, gh
        self.w, self.h = gw * S * k, gh * S * k
        self.x, self.y = np.meshgrid((np.arange(self.w) + 0.5) / S / k, (np.arange(self.h) + 0.5) / S / k)
        self.img = B.blank(self.w, self.h)
        self.u = S * k

    def noise(self, seed, cells=6):
        return A.noise(self.w, self.h, seed, cells, 4)

    def cover(self, d):
        return np.clip(0.5 - d * self.u / 2, 0, 1)

    def solid(self, d, rgb, a=1.0):
        B.put(self.img, np.array(rgb, float), self.cover(d) * a)

    def shape(self, d, ramp, wide, base=0.48, lift=1.0, grain=None):
        h = np.sqrt(np.clip(1 - (1 - np.clip(-d / wide, 0, 1)) ** 2, 0, 1)) * wide * self.u * lift
        B.put(self.img, A.relief(h, ramp, 1.0, base, grain), self.cover(d))

    def done(self):
        return P.shrink(self.img, self.k)


def heart_d(x, y, cx=4.5, cy=4.55, s=1.0):
    u, v = np.abs(x - cx) / s, (y - cy) / s
    lobe = np.hypot(u - 1.78, v + 1.25) - 1.98
    a, b = 0.735, 0.678
    side = u * a + (v - 3.35) * b
    low = np.maximum(side, -(v + 0.62))
    return np.minimum(np.minimum(lobe, low), np.maximum(u - 1.8, np.abs(v + 0.3) - 1.4)) * s


def heart(ramp, half=False, flash=False):
    p = Pic()
    d = heart_d(p.x, p.y)
    g = p.noise(8, 4)
    p.solid(d - 0.42, (12, 6, 10), 0.95)
    p.shape(d - 0.16, A.GOLD, 0.8, 0.50)
    p.solid(d + 0.50, (30, 14, 22))
    x = p.x - 4.5
    side = np.maximum(d + 0.50, x - 0.05 + 0.28 * np.sin(p.y * 2.6)) if half else d + 0.50
    p.shape(side, ramp, 1.9, 0.44, 0.9, g)
    flame = np.clip(1 - np.abs(np.hypot((p.x - 4.6), (p.y - 5.0) * 0.8) - 1.35 + 0.5 * np.sin(p.y * 2.2 + p.x)) / 0.5, 0, 1)
    B.put(p.img, P.ramp(np.full((1, 1), 0.8), ramp)[0, 0], flame * p.cover(side + 0.5) * 0.35)
    shine_ = np.hypot((p.x - 2.75) / 0.95, (p.y - 2.75) / 0.6) - 1
    B.put(p.img, (255, 255, 255), np.clip(-shine_, 0, 1) * p.cover(side + 0.2) * 1.0)
    if flash:
        B.put(p.img, (255, 255, 255), p.cover(d - 0.16) * 0.42)
        B.put(p.img, (255, 244, 214), p.cover(np.abs(d + 0.05) - 0.36))
    return p.done()


def rice():
    p = Pic()
    x, y = p.x - 4.5, p.y - 4.75
    d = np.hypot(np.maximum(np.abs(x) * 0.86 - (y + 2.1) * 0.51, 0), np.maximum(y - 1.7, 0)) - 1.5
    d = np.maximum(d, np.maximum(np.abs(x) * 0.86 - (y + 2.1) * 0.51, y - 1.7) - 1.5)
    p.solid(d - 0.45, (14, 8, 12), 0.95)
    ramp = [(0, (110, 84, 62)), (0.4, (206, 190, 164)), (0.6, (246, 238, 220)), (1, (255, 255, 252))]
    grains = 0.10 * np.sin(p.x * 8.2 + 1.3 * np.sin(p.y * 5)) * np.sin(p.y * 7.4)
    h = np.sqrt(np.clip(1 - (1 - np.clip(-d / 1.7, 0, 1)) ** 2, 0, 1)) * 1.7 * p.u * 0.8 + grains * p.u * 0.5
    B.put(p.img, A.relief(h, ramp, 1.0, 0.52), p.cover(d))
    nori = np.maximum(np.maximum(np.abs(x) - 1.45, 0.75 - y), d + 0.02)
    p.shape(nori, [(0, (4, 10, 10)), (0.5, (18, 40, 34)), (0.8, (58, 92, 76)), (1, (150, 190, 160))], 0.5, 0.46, 1.0, p.noise(5, 9))
    return p.done()


def plate():
    p = Pic()
    x, y = p.x - 4.5, p.y - 4.5
    wide = 3.15 + 0.16 * y
    d = np.maximum(np.maximum(np.abs(x) - wide, np.abs(y) - 3.7), (np.abs(x) + np.abs(y) - 6.2) * 0.707)
    p.solid(d - 0.45, (12, 6, 10), 0.95)
    g = p.noise(6, 7)
    p.shape(d, A.GOLD, 0.7, 0.48, 1.0, g)
    p.solid(d + 0.62, (28, 16, 24))
    keep = d + 0.62
    row = (y + 3.1) % 1.42
    steel = [(0, (22, 28, 48)), (0.4, (74, 92, 134)), (0.65, (150, 174, 216)), (1, (246, 252, 255))]
    B.put(p.img, A.relief(B.dome(row - 0.62, 0.72) * p.u, steel, 0.9, 0.50, g), p.cover(keep))
    B.put(p.img, (176, 34, 30), p.cover(keep) * np.clip(1 - np.abs(((p.x * 1.55) % 1) - 0.5) * 5, 0, 1) * (row > 1.05) * 0.95)
    return p.done()


def bubble(kind):
    p = Pic()
    r = np.hypot(p.x - 4.5, p.y - 4.5)
    if kind == "pop":
        a = np.arctan2(p.y - 4.5, p.x - 4.5)
        rays = np.clip(1 - np.abs(((a / math.tau * 8) % 1) - 0.5) * 6, 0, 1) * np.clip(1 - np.abs(r - 3.2) / 0.9, 0, 1)
        B.put(p.img, (190, 232, 255), np.clip(rays * 1.6, 0, 1))
        return p.done()
    d = r - 3.5
    p.solid(d - 0.4, (8, 12, 30), 0.85 if kind == "full" else 0.45)
    if kind == "empty":
        B.put(p.img, (92, 120, 160), p.cover(np.abs(d + 0.3) - 0.24) * 0.6)
        return p.done()
    p.shape(d, [(0, (6, 26, 78)), (0.4, (38, 112, 214)), (0.62, (120, 200, 255)), (1, (250, 255, 255))], 2.6, 0.44)
    swirl = np.clip(1 - np.abs(np.hypot(p.x - 4.9, p.y - 5.0) - 1.7) / 0.35, 0, 1) * (p.y > 4.4)
    B.put(p.img, (190, 236, 255), swirl * 0.55 * p.cover(d + 0.4))
    B.put(p.img, (255, 255, 255), np.clip(1 - np.hypot((p.x - 3.2) / 1.05, (p.y - 3.0) / 0.75), 0, 1) ** 0.6)
    return p.done()


def credit():
    gw, gh = Q.CREDIT
    img = B.board(gw, gh, 4.5, A.GOLD, (24, 13, 23))
    w, h = img.size
    x, y = grid(w, h)
    glow = np.exp(-(((x - gw / 2) / 30) ** 2 + ((y - 16.5) / 7) ** 2))
    B.put(img, (150, 50, 30), glow * 0.42)
    n = A.noise(w, h, 4, 40, 3)
    for side in (-1, 1):
        u = (x - gw / 2) * side
        line = np.abs(y - 16.2) - 0.34 * np.clip(1 - (u - 23) / 21, 0, 1)
        a = B.cover(line, 0.3) * (u > 23) * (u < 44)
        B.put(img, (232, 186, 96), a)
        q = np.abs(u - 23) + np.abs(y - 16.2) - 1.7
        B.put(img, A.relief(np.clip(-q, 0, None) * S, A.GOLD, 1.0, 0.56, n), B.cover(q, 0.3))
    one = A.glyphs(Q.LINES[0], A.ANTIQUE, 5.9 * S, w, h, w / 2, 7.6 * S)
    two = A.glyphs(Q.LINES[1], A.ANTIQUE, 12.5 * S, w, h, w / 2, 16.0 * S)
    three = A.glyphs(Q.LINES[2], A.ANTIQUE, 5.9 * S, w, h, w / 2, 24.5 * S)
    for a, c, back_ in ((one, (246, 234, 208), 0.35), (three, (196, 204, 255), 0.35)):
        B.put(img, (0, 0, 0), np.roll(a, (2, 1), (0, 1)) * 0.8)
        B.put(img, c, a)
    B.put(img, (0, 0, 0), np.clip(P.blur(two, 0.5 * S) * 1.6, 0, 1) * 0.8)
    B.put(img, (255, 120, 40), P.blur(two, 1.8 * S) * 0.75)
    B.put(img, A.relief(P.blur(two, 1.6) * 7, A.GOLD, 1.0, 0.62, n), two)
    return img


def credit_glow():
    gw, gh = Q.CREDIT
    w, h = gw * S, gh * S
    img = B.blank(w, h)
    two = A.glyphs(Q.LINES[1], A.ANTIQUE, 12.5 * S, w, h, w / 2, 16.0 * S)
    B.put(img, (255, 206, 120), np.clip(P.blur(two, 2.4 * S) * 1.1 + two * 0.35, 0, 1))
    return img


def caption(name):
    text, gw, gh = Q.TITLES[name]
    w, h = gw * S, gh * S
    img = B.blank(w, h)
    x, y = grid(w, h)
    if name == "hint":
        a = A.glyphs(text, A.ANTIQUE, 6.4 * S, w, h, w - 2 * S, h / 2, 0, anchor="rm")
        B.put(img, (150, 176, 226), a * 0.85)
        return img
    a = A.glyphs(text, A.ANTIQUE, 11.5 * S, w, h, w / 2, h / 2, 0.20)
    wide = np.abs(np.where(a.max(0) > 0.2)[0] / S - gw / 2).max() + 6
    for side in (-1, 1):
        u = (x - gw / 2) * side - wide
        line = np.abs(y - gh / 2) - 0.30 * np.clip(1 - u / 22, 0, 1)
        B.put(img, (142, 186, 255), B.cover(line, 0.3) * (u > 3) * (u < 22) * 0.9)
        B.put(img, (224, 240, 255), B.cover(np.abs(u) + np.abs(y - gh / 2) - 1.5, 0.3))
    B.put(img, (40, 92, 255), np.clip(P.blur(a, 2.2 * S) * 1.5, 0, 0.9))
    B.put(img, (120, 176, 255), np.clip(P.blur(a, 0.7 * S) * 1.1, 0, 0.8))
    B.put(img, (244, 250, 255), a)
    return img


def slot(gw=20, gh=22, first=False, last=False):
    w, h = gw * S, gh * S
    x, y = grid(w, h)
    n = A.noise(w, h, 12, 9, 4)
    rgb = A.relief(np.minimum(B.dome(y, 2.2), 9) * 0 + B.dome(np.abs(y - gh / 2) - gh / 2 + 1.2, 1.5) * S * 0.8, LACQUER, 1.0, 0.48, n)
    img = P.rgba(rgb, np.full((h, w), 0.96))
    d = B.slab(x - gw / 2, y - gh / 2, 8.6, 8.6, 1.2)
    B.put(img, np.array((66, 56, 70), float) * (1.16 - 0.40 * np.hypot((x - gw / 2) / 9, (y - gh / 2) / 9) + 0.16 * (n - 0.5))[..., None], B.cover(d, 0.3) * 0.86)
    B.put(img, (0, 0, 0), B.cover(d, 0.3) * np.exp(-np.clip(np.minimum(x - gw / 2, y - gh / 2) + 8.6, 0, None) / 1.4) * 0.5)
    line = np.sqrt(np.clip(1 - ((d - 0.15) / 0.42) ** 2, 0, None))
    B.put(img, A.relief(line * 0.42 * S, A.GOLD, 1.0, 0.46, n), np.clip(line * 1.5, 0, 1) * 0.92)
    e = np.minimum(y, gh - y)
    B.put(img, (6, 3, 6), np.clip(1 - e / 0.6, 0, 1))
    q = np.minimum(np.abs(x) + np.abs(y - gh / 2), np.abs(x - gw) + np.abs(y - gh / 2)) - 1.5
    B.put(img, A.relief(np.clip(-q, 0, None) * S * 0.8, A.GOLD, 1.0, 0.50, n), B.cover(q, 0.3))
    return img


def cap():
    w, h = 1 * S, 22 * S
    y = np.repeat(((np.arange(h) + 0.5) / S)[:, None], w, 1)
    return P.rgba(P.ramp(0.62 - 0.30 * y / 22, A.GOLD), np.ones((h, w)))


def held(frames=1):
    g = Q.HELD
    n = g * S
    strip = B.blank(n * frames, n)
    x, y = grid(n, n)
    u, v = x - g / 2, y - g / 2
    d = B.slab(u, v, 10.6, 10.6, 2.0)
    grain = A.noise(n, n, 17, 40, 3)
    ang = np.arctan2(v, u)
    r = np.maximum(d, 0)
    up = np.clip(0.5 - v / 22, 0, 1)
    fade = np.clip((g / 2 - np.maximum(np.abs(u), np.abs(v))) / 2.2, 0, 1) * (d > -1.2)
    for f in range(frames):
        t = f / frames
        one = B.blank(n, n)
        if frames > 1:
            lick = P.fbm(x / g * 2 + 0.4 * np.sin(y / g * 5), y / g + t, 67, 4, 7, 5)
            tall = (2.0 + 3.6 * up) * np.clip(0.45 + (lick - 0.42) * 3.4, 0.25, 1.35)
            heat = np.clip(1 - r / tall, 0, 1)
            glow = np.exp(-r / (1.1 + 1.6 * up)) * 0.55
            B.put(one, (70, 60, 255), glow * fade)
            tone = [(0, (44, 22, 190)), (0.35, (66, 96, 255)), (0.7, (140, 206, 255)), (1, (250, 254, 255))]
            B.put(one, P.ramp(np.clip(heat * 1.05, 0, 1), tone), np.clip(heat * 2.6, 0, 1) * fade)
        rim = B.dome(d + 0.35, 1.25)
        a = B.cover(np.abs(d + 0.35) - 1.05, 0.3)
        B.put(one, A.relief(rim * S * 0.85, A.GOLD, 1.0, 0.54, grain), a)
        corner = np.maximum(np.abs(np.abs(u) - 9.6), np.abs(np.abs(v) - 9.6)) - 2.0
        q = np.maximum(corner, -(np.maximum(np.abs(u), np.abs(v)) - 8.7))
        B.put(one, A.relief(np.clip(-q, 0, 0.8) * S, A.GOLD, 1.0, 0.56, grain), B.cover(q, 0.3))
        strip.paste(one, (f * n, 0))
    return strip


def held_still():
    one = held()
    edge = (Q.HELD - 24) // 2 * S
    return one.crop((edge, edge, edge + 24 * S, edge + 24 * S))


def trough(gw, gh):
    w, h = gw * S, gh * S
    x, y = grid(w, h)
    d = B.slab(x - gw / 2, y - gh / 2, gw / 2, gh / 2, 1.6)
    img = P.rgba(np.array(INK, float) * (0.8 + 0.6 * y / gh)[..., None], B.cover(d, 0.3))
    line = np.sqrt(np.clip(1 - ((d + 0.55) / 0.5) ** 2, 0, None))
    B.put(img, A.relief(line * 0.5 * S, A.GOLD, 1.0, 0.44), np.clip(line * 1.5, 0, 1) * 0.9)
    return img


def level_fill(gw, gh, ramp=AMBER):
    w, h = gw * S, gh * S
    x, y = grid(w, h)
    d = B.slab(x - gw / 2, y - gh / 2, gw / 2 - 0.9, gh / 2 - 0.95, 1.0)
    v = y / gh
    return P.rgba(P.ramp(0.66 + 0.24 * np.exp(-((v - 0.36) / 0.13) ** 2) - 0.42 * np.clip(v - 0.45, 0, 1), ramp), B.cover(d, 0.3))


def nib(gw=11, gh=5):
    px = np.zeros((gh, gw, 4))
    px[1:4, gw - 1] = (18, 8, 12, 190)
    px[1, gw - 1, 3] = 90
    return Image.fromarray(px.astype(np.uint8), "RGBA")
