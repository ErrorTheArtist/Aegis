#!/usr/bin/env python3
import math
import random

from PIL import Image, ImageDraw, ImageFilter

from tp_kit import mix

TEAL = [(10, 36, 46), (16, 62, 72), (26, 92, 100), (44, 126, 130), (92, 176, 170)]
COPPER = [(52, 22, 16), (106, 48, 30), (166, 84, 48), (212, 122, 70), (244, 172, 112), (255, 224, 180)]
PATINA = [(12, 44, 46), (24, 78, 76), (50, 124, 114), (98, 174, 156)]
WOOD_D = [(30, 18, 14), (54, 32, 24), (84, 54, 36), (120, 80, 54), (150, 106, 72)]
WOOD_L = [(98, 60, 34), (146, 98, 58), (188, 136, 84), (216, 170, 114), (238, 204, 154)]
SAFFRON = [(142, 66, 14), (200, 108, 22), (236, 152, 42), (252, 190, 82), (255, 224, 146)]
CREAM = [(178, 152, 112), (218, 198, 156), (242, 228, 196), (255, 248, 226)]
HIDE = [(58, 74, 92), (104, 126, 144), (156, 176, 188), (204, 216, 220), (238, 244, 244)]
WINE = [(58, 14, 26), (100, 24, 38), (146, 40, 54), (192, 82, 84)]
IRON = [(18, 20, 26), (38, 42, 50), (64, 70, 80), (104, 112, 124)]
GOLD = [(112, 66, 18), (182, 122, 34), (232, 182, 72), (255, 228, 144)]
IVORY = [(150, 126, 88), (204, 182, 138), (238, 224, 188), (255, 250, 232)]
ROPE = [(94, 68, 40), (146, 112, 68), (190, 156, 104), (222, 196, 146)]
INK = (20, 24, 32)
BONE = (242, 234, 214)
BLACK = [(12, 12, 18), (24, 24, 32), (38, 38, 48), (58, 58, 70)]
LETTERS = {
    "C": [".###.", "#...#", "#....", "#....", "#....", "#...#", ".###."],
    "O": [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "P": ["####.", "#...#", "#...#", "####.", "#....", "#....", "#...."],
    "E": ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
    "R": ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
    "N": ["#...#", "##..#", "#.#.#", "#.#.#", "#..##", "#...#", "#...#"],
    "A": [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "W": ["#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"],
    "H": ["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "L": ["#....", "#....", "#....", "#....", "#....", "#....", "#####"],
}


class Sheet:
    def __init__(self, size, seed):
        self.size = size
        self.seed = seed
        self.img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        self.want = []
        self.at = {}
        self.pick = random.Random(f"{seed}:pick")

    def add(self, name, w, h, painter):
        self.want.append((name, int(w), int(h), painter))
        return name

    def pack(self):
        sky = [(0, 0, self.size)]
        for name, w, h, painter in sorted(self.want, key=lambda r: (-r[2], -r[1], r[0])):
            x, y = self.spot(sky, (w + 4) // 4 * 4, (h + 4) // 4 * 4)
            tile = Image.new("RGBA", (w, h), (0, 0, 0, 0))
            painter(tile, random.Random(f"{self.seed}:{name}"))
            self.img.paste(tile, (x, y))
            self.at[name] = (x, y, w, h)
        return self

    def spot(self, sky, w, h):
        best = None
        for i, (x, _, _) in enumerate(sky):
            if x + w > self.size:
                break
            top, j = 0, i
            while j < len(sky) and sky[j][0] < x + w:
                top = max(top, sky[j][1])
                j += 1
            if top + h <= self.size and (best is None or top + h < best[0]):
                best = (top + h, x, top)
        if best is None:
            raise ValueError(f"no room for {w}x{h}")
        _, x, y = best
        out = []
        for sx, sy, sw in sky:
            if sx + sw <= x or sx >= x + w:
                out.append((sx, sy, sw))
                continue
            if sx < x:
                out.append((sx, sy, x - sx))
            if sx + sw > x + w:
                out.append((x + w, sy, sx + sw - x - w))
        out.append((x, y + h, w))
        sky[:] = sorted(out)
        return x, y

    def window(self, name, w, h):
        x, y, rw, rh = self.at[name]
        w = max(1, min(rw, int(round(w))))
        h = max(1, min(rh, int(round(h))))
        return {"uv": [x + self.pick.randint(0, rw - w), y + self.pick.randint(0, rh - h)], "uv_size": [w, h]}

    def cut(self, name, x, y, w, h, flip=False):
        x0, y0, _, _ = self.at[name]
        x, y, w, h = (round(v, 3) for v in (x, y, w, h))
        if flip:
            return {"uv": [x0 + x + w, y0 + y], "uv_size": [-w, h]}
        return {"uv": [x0 + x, y0 + y], "uv_size": [w, h]}

    def full(self, name, flip=False):
        _, _, w, h = self.at[name]
        return self.cut(name, 0, 0, w, h, flip)

    def row(self, name, index, rh, w):
        x, y, rw, _ = self.at[name]
        w = max(1, min(rw, int(round(w))))
        return {"uv": [x + self.pick.randint(0, rw - w), y + index * rh], "uv_size": [w, rh]}


def ramp(cols, t):
    t = max(0.0, min(0.9999, t)) * (len(cols) - 1)
    i = int(t)
    return mix(cols[i], cols[i + 1], t - i)


def solid(col):
    return tuple(int(c) for c in col[:3]) + (255,)


def planks(cols, rows, rh, tones=None, nails=COPPER, wear=0.03):
    def p(img, rnd):
        px = img.load()
        w = img.size[0]
        for r in range(rows):
            base = (tones[r] if tones else 0.5) + rnd.uniform(-0.04, 0.04)
            f = [rnd.uniform(0, 6.28) for _ in range(3)]
            for y in range(rh):
                grain = rnd.uniform(-0.05, 0.05)
                for x in range(w):
                    t = base + grain + 0.05 * math.sin(x * 0.07 + f[0] + 0.9 * math.sin(y * 0.8 + f[1])) + rnd.uniform(-wear, wear)
                    if y == 0:
                        t += 0.17
                    elif y == rh - 1:
                        t -= 0.34
                    elif y == rh - 2:
                        t -= 0.1
                    px[x, r * rh + y] = solid(ramp(cols, t))
            x = rnd.randint(6, 16)
            while x < w - 3 and nails:
                for dy in (3, rh - 5):
                    px[x, r * rh + dy] = solid(nails[4])
                    px[x + 1, r * rh + dy + 1] = solid(ramp(cols, 0.08))
                x += rnd.randint(22, 34)
    return p


def plates(pw, ph):
    def p(img, rnd):
        px = img.load()
        w, h = img.size
        tone = {}
        for y in range(h):
            row = y // ph
            off = (pw // 2) if row % 2 else 0
            for x in range(w):
                col = (x + off) // pw
                lx, ly = (x + off) % pw, y % ph
                k = tone.setdefault((row, col), (rnd.uniform(0.38, 0.56), rnd.random()))
                t = k[0] + rnd.uniform(-0.04, 0.04) + 0.05 * math.sin(x * 0.25 + y * 0.4)
                green = max(0.0, (ly / ph - 0.35)) * (0.5 + 0.9 * k[1])
                if lx == 0 or ly == 0:
                    t += 0.18
                if lx == pw - 1 or ly == ph - 1:
                    t -= 0.24
                    green += 0.2
                c = mix(ramp(COPPER, t), ramp(PATINA, t + 0.12), min(0.85, green))
                if (lx, ly) in ((2, 2), (pw - 3, 2), (2, ph - 3), (pw - 3, ph - 3)):
                    c = COPPER[4]
                px[x, y] = solid(c)
    return p


def metal(cols, base=0.55, amt=0.03, streak=0.05, deep=None):
    def p(img, rnd):
        px = img.load()
        w, h = img.size
        rows = [rnd.uniform(-streak, streak) for _ in range(h)]
        f = rnd.uniform(0, 6)
        spots = [(rnd.uniform(0, w), rnd.uniform(0, h), rnd.uniform(2.5, 6.0)) for _ in range(w * h // 420)] if deep else []
        for y in range(h):
            for x in range(w):
                t = base + rows[y] + 0.06 * math.sin(x * 0.18 + y * 0.31 + f) + rnd.uniform(-amt, amt)
                c = ramp(cols, t)
                k = 0.0
                for sx, sy, r in spots:
                    q = math.hypot(x - sx, (y - sy) * 1.5) / r
                    if q < 1:
                        k = max(k, (1 - q) ** 0.7)
                if k:
                    c = mix(c, ramp(deep, t + 0.05), min(0.7, k * 0.8 + rnd.uniform(-0.06, 0.06)) if k > 0.12 else 0)
                px[x, y] = solid(c)
    return p


def cable(cols, pitch=6):
    def p(img, rnd):
        px = img.load()
        w, h = img.size
        for y in range(h):
            v = (y + 0.5) / h
            body = math.sin(math.pi * v)
            for x in range(w):
                u = ((x + y * 1.1) % pitch) / pitch
                t = 0.16 + 0.5 * body * math.sin(math.pi * u) ** 0.7 + (0.18 if v < 0.45 else 0) + rnd.uniform(-0.03, 0.03)
                px[x, y] = solid(ramp(cols, t))
    return p


def hide(img, rnd):
    px = img.load()
    w, h = img.size
    blobs = [(rnd.uniform(0, w), rnd.uniform(0, h) ** 1.25 / h ** 0.25 * 0.66, rnd.choice((1.3, 1.9, 2.6, 3.6))) for _ in range(w * h // 74)]
    f = rnd.uniform(0, 6)
    for y in range(h):
        v = y / h
        for x in range(w):
            edge = 0.6 + 0.035 * math.sin(x * 0.11 + f) + rnd.uniform(-0.03, 0.03)
            k = max(0.0, min(1.0, (v - edge) / 0.16 + 0.5))
            t = 0.56 - 0.12 * (1 - v) + 0.03 * math.sin(x * 0.14 + y * 0.09) + rnd.uniform(-0.012, 0.012)
            spot = 0.0
            for bx, by, r in blobs:
                q = math.hypot(x - bx, (y - by) * 1.2) / r
                if q < 1:
                    spot = max(spot, min(1.0, (1 - q) * 3.0))
            t -= 0.24 * spot
            t = t + (0.88 + rnd.uniform(-0.03, 0.03) - 0.1 * max(0.0, v - 0.8) / 0.2 - t) * k
            px[x, y] = solid(ramp(HIDE, t))


def tusk(img, rnd):
    px = img.load()
    w, h = img.size
    for y in range(h):
        for x in range(w):
            u = ((y + x * 16.0 / (8 * w)) % 16) / 16
            t = 0.62 + 0.26 * math.sin(math.pi * u) + rnd.uniform(-0.03, 0.03)
            c = ramp(IVORY, t)
            if u < 0.13:
                c = mix(c, COPPER[2], 0.8)
            elif u < 0.24:
                c = IVORY[3]
            px[x, y] = solid(c)


def deck(plank, seam, z_len):
    def p(img, rnd):
        px = img.load()
        w, h = img.size
        lanes = w // plank + 1
        tone = [[rnd.uniform(0.44, 0.64) for _ in range(12)] for _ in range(lanes)]
        joint = [rnd.randint(18, 60) for _ in range(lanes)]
        f = [rnd.uniform(0, 6) for _ in range(lanes)]
        for x in range(w):
            lane, lx = x // plank, x % plank
            for y in range(h):
                k = (y + joint[lane]) // 58
                ly = (y + joint[lane]) % 58
                t = tone[lane][k % 12] + 0.05 * math.sin(y * 0.11 + f[lane] + math.sin(lx * 1.3)) + rnd.uniform(-0.035, 0.035)
                if lx == 0:
                    t = 0.1 + rnd.uniform(0, 0.05)
                elif lx == 1:
                    t += 0.1
                if ly == 0:
                    t -= 0.34
                if ly in (2, 55) and lx in (2, plank - 2):
                    t -= 0.3
                px[x, y] = solid(ramp(WOOD_L, t))
        for _ in range(9):
            cx, cy, r = rnd.uniform(0, w), rnd.uniform(0, h), rnd.uniform(3, 9)
            for x in range(max(0, int(cx - r)), min(w, int(cx + r) + 1)):
                for y in range(max(0, int(cy - r)), min(h, int(cy + r) + 1)):
                    q = math.hypot(x - cx, y - cy) / r
                    if q < 1:
                        px[x, y] = solid(mix(px[x, y][:3], WOOD_L[0], 0.22 * (1 - q)))
    return p


def cushion(cols=WINE, trim=GOLD):
    def p(img, rnd):
        px = img.load()
        w, h = img.size
        for y in range(h):
            for x in range(w):
                e = min(x, y, w - 1 - x, h - 1 - y)
                u, v = (x + 0.5) / w * 2 - 1, (y + 0.5) / h * 2 - 1
                t = 0.68 - 0.3 * (u * u + v * v) + rnd.uniform(-0.04, 0.04)
                if (x + y) % 8 == 0 or (x - y) % 8 == 0:
                    t -= 0.12
                c = ramp(cols, t)
                if e == 1:
                    c = ramp(trim, 0.66 + rnd.uniform(-0.1, 0.1))
                elif e == 0:
                    c = ramp(cols, 0.15)
                px[x, y] = solid(c)
    return p


def pane(img, rnd):
    px = img.load()
    w, h = img.size
    for y in range(h):
        for x in range(w):
            u, v = (x + 0.5) / w * 2 - 1, (y + 0.5) / h * 2 - 1
            q = max(0.0, 1 - 0.6 * math.hypot(u, v))
            c = mix((226, 120, 34), (255, 236, 160), q)
            if x in (0, w - 1) or y in (0, h - 1) or x == w // 2 or y == h // 2:
                c = COPPER[1]
            px[x, y] = solid(c)


def flame(img, rnd):
    px = img.load()
    w, h = img.size
    for y in range(h):
        for x in range(w):
            q = math.hypot((x + 0.5) / w * 2 - 1, (y + 0.5) / h * 2 - 1)
            c = mix((255, 252, 226), (255, 190, 74), min(1.0, q))
            px[x, y] = tuple(c) + (255,)


def halo(img, rnd):
    px = img.load()
    w, h = img.size
    for y in range(h):
        for x in range(w):
            q = math.hypot((x + 0.5) / w * 2 - 1, (y + 0.5) / h * 2 - 1)
            a = max(0.0, 1 - q) ** 1.5
            px[x, y] = (255, int(188 + 50 * a), int(84 + 90 * a), int(150 * a))


def coins(img, rnd):
    px = img.load()
    w, h = img.size
    for y in range(h):
        for x in range(w):
            px[x, y] = solid(ramp(GOLD, 0.2 + rnd.uniform(0, 0.12)))
    d = ImageDraw.Draw(img)
    for _ in range(w * h // 14):
        x, y, r = rnd.uniform(0, w), rnd.uniform(0, h), rnd.uniform(1.4, 2.4)
        d.ellipse((x - r, y - r * 0.8, x + r, y + r * 0.8), fill=solid(ramp(GOLD, rnd.uniform(0.55, 0.95))), outline=solid(GOLD[0]))
    for _ in range(4):
        x, y = rnd.randint(1, w - 2), rnd.randint(1, h - 2)
        px[x, y] = solid(rnd.choice([(74, 200, 190), (214, 60, 74), (255, 255, 244)]))


def shroud(img, rnd):
    w, h = img.size
    d = ImageDraw.Draw(img)
    lines = 4
    for i in range(lines):
        u = i / (lines - 1)
        x0 = 1 + u * (w - 3)
        x1 = w / 2 + (u - 0.5) * w * 0.24
        d.line((x1, 0, x0, h - 1), fill=solid(ROPE[1]), width=1)
    for y in range(6, h, 6):
        k = y / h
        half = w * (0.12 + 0.36 * k)
        d.line((w / 2 - half, y, w / 2 + half, y), fill=solid(ROPE[2] if (y // 6) % 2 else ROPE[1]), width=1)


def carve(w, h, draw, soft=0.55, k=4):
    big = Image.new("L", (w * k, h * k), 0)
    draw(ImageDraw.Draw(big), k)
    small = big.resize((w, h), Image.BOX)
    return small.filter(ImageFilter.GaussianBlur(soft)) if soft else small


def emboss(img, height, rnd, cols=COPPER, deep=PATINA, base=0.46, depth=0.62, alpha=None, floor=0.5):
    w, h = img.size
    H, px = height.load(), img.load()
    A = alpha.load() if alpha else None
    for y in range(h):
        for x in range(w):
            if A and A[x, y] < 110:
                continue
            c = H[x, y] / 255
            gx = (H[min(w - 1, x + 1), y] - H[max(0, x - 1), y]) / 255
            gy = (H[x, min(h - 1, y + 1)] - H[x, max(0, y - 1)]) / 255
            lit = 0.5 * gx + 0.72 * gy
            t = base + depth * lit + 0.16 * (c - 0.5) + rnd.uniform(-0.025, 0.025)
            top = ramp(cols, t + 0.06)
            low = ramp(deep, 0.3 + depth * lit * 0.8 + rnd.uniform(-0.04, 0.04))
            px[x, y] = solid(mix(low, top, min(1.0, c / floor)))


def poly(d, k, pts, v):
    d.polygon([(x * k, y * k) for x, y in pts], fill=v)


def stroke(d, k, pts, width, v):
    q = [(x * k, y * k) for x, y in pts]
    d.line(q, fill=v, width=max(1, int(round(width * k))), joint="curve")
    r = width * k / 2
    for x, y in (q[0], q[-1]):
        d.ellipse((x - r, y - r, x + r, y + r), fill=v)


def disc(d, k, x, y, r, v):
    d.ellipse(((x - r) * k, (y - r) * k, (x + r) * k, (y + r) * k), fill=v)


def star(d, k, x, y, r, n, inner, v, turn=-90.0):
    pts = []
    for i in range(n * 2):
        a = math.radians(turn + 180.0 * i / n)
        q = r if i % 2 == 0 else r * inner
        pts.append((x + math.cos(a) * q, y + math.sin(a) * q))
    poly(d, k, pts, v)


def rope_edge(d, k, x0, x1, y, h, v=215, pitch=5.0):
    x = x0
    while x < x1:
        poly(d, k, [(x, y + h), (x + pitch * 0.62, y + h), (x + pitch * 1.3, y), (x + pitch * 0.68, y)], v)
        x += pitch


def whale(cx, cy, L, arch=0.3, fat=0.125, flip=1, tilt=0.0):
    ca, sa = math.cos(math.radians(tilt)), math.sin(math.radians(tilt))

    def P(x, y):
        x, y = x * ca - y * sa, x * sa + y * ca
        return (cx + flip * x, cy + y)
    n = 22
    top, bot = [], []
    for i in range(n + 1):
        t = i / n
        x = (t - 0.5) * L
        y = -math.sin(math.pi * (0.05 + 0.9 * t)) * L * arch + L * arch * 0.62
        s = -math.cos(math.pi * (0.05 + 0.9 * t)) * math.pi * 0.9 * arch
        m = math.hypot(1, s)
        w = L * fat * (math.sin(math.pi * min(1.0, 0.03 + 0.62 * t)) ** 0.9 if t < 0.78 else (1 - ((t - 0.78) / 0.24) ** 2) ** 0.5)
        top.append((x + s / m * w, y - w / m))
        bot.append((x - s / m * w * 0.9, y + w * 0.9 / m))
    body = [P(*q) for q in top + bot[::-1]]
    tx, ty = -0.5 * L, top[0][1]
    fluke = [P(*q) for q in ((tx + 0.04 * L, ty), (tx - 0.1 * L, ty - 0.13 * L), (tx - 0.17 * L, ty - 0.11 * L), (tx - 0.08 * L, ty + 0.01 * L),
                             (tx - 0.15 * L, ty + 0.13 * L), (tx - 0.07 * L, ty + 0.12 * L), (tx + 0.05 * L, ty + 0.05 * L))]
    hx, hy = 0.49 * L, (top[-1][1] + bot[-1][1]) / 2
    horn = [P(hx - 0.04 * L, hy - 0.045 * L), P(hx + 0.46 * L, hy + 0.05 * L), P(hx - 0.04 * L, hy + 0.025 * L)]
    fin = [P(0.16 * L, 0.02 * L), P(0.06 * L, 0.2 * L), P(-0.02 * L, 0.21 * L), P(0.05 * L, 0.03 * L)]
    eye = P(0.36 * L, (top[-5][1] + bot[-5][1]) / 2 - 0.01 * L)
    return {"body": body, "fluke": fluke, "horn": horn, "fin": fin, "eye": eye}


def put_whale(d, k, w, L, v=250):
    for part in ("horn", "fluke", "body"):
        poly(d, k, w[part], v)
    pts = w["body"]
    n = len(pts) // 2
    belly = [((pts[i][0] * 0.3 + pts[-1 - i][0] * 0.7), (pts[i][1] * 0.3 + pts[-1 - i][1] * 0.7)) for i in range(4, n - 2)]
    stroke(d, k, belly, max(0.5, L * 0.012), 110)
    poly(d, k, w["fin"], 160)
    disc(d, k, w["eye"][0], w["eye"][1], max(0.7, L * 0.02), 20)


def outline(d, k, parts, grow, v=0):
    for part in parts:
        q = [(x * k, y * k) for x, y in part]
        d.line(q + [q[0], q[1]], fill=v, width=int(grow * 2 * k), joint="curve")
        d.polygon(q, fill=v)


def curl(cx, cy, r, turns=1.35, start=150.0, flip=1, squash=0.92):
    pts = []
    n = 34
    for i in range(n + 1):
        t = i / n
        a = math.radians(start + 360.0 * turns * t)
        q = r * (1 - t) ** 0.85 + 0.25
        pts.append((cx + flip * math.cos(a) * q, cy + math.sin(a) * q * squash))
    return pts


def frieze(img, rnd):
    w, h = img.size

    def draw(d, k):
        d.rectangle((0, 0, w * k, 1.2 * k), fill=235)
        d.rectangle((0, (h - 1.2) * k, w * k, h * k), fill=235)
        rope_edge(d, k, -4, w + 4, 1.8, 3.4)
        rope_edge(d, k, -4, w + 4, h - 5.2, 3.4)
        x = 6.0
        while x < w + 10:
            poly(d, k, [(x - 13, h - 6), (x - 8, h - 8.4), (x - 2, h - 9.4), (x + 5, h - 8.6), (x + 13, h - 6)], 150)
            stroke(d, k, [(x - 13, h - 6.6), (x - 9.4, h - 8.8), (x - 6.4, h - 12.8)] + curl(x, h - 13.4, 6.6, 1.25, 176.0), 1.9, 196)
            x += 21.0
        for i, cx in enumerate((0.135, 0.385, 0.635, 0.875)):
            L = 62 if i % 2 == 0 else 56
            W = whale(cx * w, h * 0.47, L, arch=0.17, fat=0.105)
            outline(d, k, [W["body"], W["fluke"], W["horn"]], 2.2)
            put_whale(d, k, W, L)
        for i, cx in enumerate((0.03, 0.262, 0.512, 0.768, 0.972)):
            x, y = cx * w, h * 0.42
            disc(d, k, x, y, 9.4, 0)
            if i % 2 == 0:
                star(d, k, x, y, 9.0, 8, 0.42, 160, -90 + 22.5)
                star(d, k, x, y, 9.4, 4, 0.3, 250)
                disc(d, k, x, y, 2.0, 60)
            else:
                disc(d, k, x, y, 7.4, 245)
                disc(d, k, x + 3.4, y - 1.6, 6.2, 0)
                star(d, k, x + 4.4, y - 0.4, 3.4, 5, 0.42, 250)
    emboss(img, carve(w, h, draw), rnd)


def scrolls(img, rnd):
    w, h = img.size

    def shape(d, k, on):
        spec = [(0.86, 0.5, 0.36, 1), (0.6, 0.56, 0.31, -1), (0.36, 0.6, 0.24, 1), (0.15, 0.62, 0.17, -1)]
        for cx, cy, r, side in spec:
            pts = curl(cx * w, cy * h, r * h * 1.25, 1.5, 200.0, 1, 0.95 * side)
            stroke(d, k, pts, 5.2 if on else 7.4, 250 if on else 255)
        sweep = [(w * t, h * (0.93 - 0.12 * math.sin(math.pi * t * 1.6))) for t in [i / 24 for i in range(25)]]
        stroke(d, k, sweep, 3.2 if on else 5.4, 230 if on else 255)
        for t in (0.26, 0.5, 0.74, 0.95):
            x = w * t
            poly(d, k, [(x - 7, h * 0.9), (x - 1, h * 0.14), (x + 3, h * 0.12), (x + 1, h * 0.9)], 210 if on else 255)
    height = carve(w, h, lambda d, k: shape(d, k, True), 0.7)
    alpha = carve(w, h, lambda d, k: shape(d, k, False), 0)
    emboss(img, height, rnd, alpha=alpha, base=0.52)


def letters(d, k, text, x, y, size, v):
    for ch in text:
        if ch != " ":
            for r, row in enumerate(LETTERS[ch]):
                for c, bit in enumerate(row):
                    if bit == "#":
                        d.rectangle(((x + c * size) * k, (y + r * size) * k, (x + (c + 1) * size) * k - 1, (y + (r + 1) * size) * k - 1), fill=v)
        x += (6 if ch != " " else 4) * size
    return x


def text_width(text, size):
    return (sum(6 if ch != " " else 4 for ch in text) - 1) * size


def rose(d, k, x, y, r):
    disc(d, k, x, y, r, 235)
    disc(d, k, x, y, r * 0.88, 40)
    star(d, k, x, y, r * 0.8, 8, 0.4, 150, -90 + 22.5)
    star(d, k, x, y, r * 0.86, 4, 0.26, 215, -45)
    star(d, k, x, y, r * 0.98, 4, 0.24, 255)
    disc(d, k, x, y, r * 0.16, 90)
    disc(d, k, x, y, r * 0.09, 255)


def transom(img, rnd):
    w, h = img.size
    mid = w / 2

    def edge(x, inset=0.0):
        u = (x - mid) / (w / 2 - inset)
        return inset + h * 0.2 * abs(u) ** 2.2

    def plate(d, k, inset, v):
        n = 40
        pts = [(inset + (w - 2 * inset) * i / n, edge(inset + (w - 2 * inset) * i / n, inset)) for i in range(n + 1)]
        side = w * 0.055
        poly(d, k, pts + [(w - inset - side, h - inset), (inset + side, h - inset)], v)

    def draw(d, k):
        plate(d, k, 0, 235)
        plate(d, k, 2.4, 60)
        plate(d, k, 4.0, 215)
        plate(d, k, 5.6, 0)
        rose(d, k, mid, h * 0.45, h * 0.235)
        for s in (-1, 1):
            W = whale(mid + s * w * 0.165, h * 0.175, w * 0.2, arch=0.12, fat=0.12, flip=-s, tilt=-8.0)
            outline(d, k, [W["body"], W["fluke"]], 1.6)
            put_whale(d, k, W, w * 0.2)
            wx = mid + s * w * 0.32
            d.rounded_rectangle(((wx - 14) * k, h * 0.3 * k, (wx + 14) * k, h * 0.62 * k), radius=5 * k, fill=250)
            d.rounded_rectangle(((wx - 11.4) * k, (h * 0.3 + 2.6) * k, (wx + 11.4) * k, (h * 0.62 - 2.6) * k), radius=3 * k, fill=90)
            for i in range(3):
                x = mid + s * (w * 0.09 + i * 15.0)
                stroke(d, k, [(x - s * 8, h * 0.93), (x - s * 5, h * 0.905)] + curl(x, h * 0.895, 4.4, 1.2, 180.0, s), 1.5, 215)
        y0, y1 = h * 0.69, h * 0.845
        poly(d, k, [(w * 0.1, y0 + 2), (w * 0.17, y0 - 1), (w * 0.83, y0 - 1), (w * 0.9, y0 + 2), (w * 0.87, (y0 + y1) / 2), (w * 0.9, y1 + 2), (w * 0.83, y1),
                    (w * 0.17, y1), (w * 0.1, y1 + 2), (w * 0.13, (y0 + y1) / 2)], 170)
        text = "COPPER NARWHAL"
        letters(d, k, text, mid - text_width(text, 1) / 2, (y0 + y1) / 2 - 3.9, 1, 0)
    alpha = carve(w, h, lambda d, k: plate(d, k, 0, 255), 0)
    emboss(img, carve(w, h, draw, 0.45), rnd, alpha=alpha)
    px = img.load()
    text = "COPPER NARWHAL"
    x, y = int(mid - text_width(text, 1) / 2), int((h * 0.69 + h * 0.845) / 2 - 3.9)
    for ch in text:
        if ch != " ":
            for r, row in enumerate(LETTERS[ch]):
                for c, bit in enumerate(row):
                    if bit == "#":
                        px[x + c, y + r] = solid(COPPER[0])
                        if px[x + c + 1, y + r + 1][:3] != COPPER[0]:
                            px[x + c + 1, y + r + 1] = solid(COPPER[4])
        x += 6 if ch != " " else 4
    for s in (-1, 1):
        wx = int(mid + s * w * 0.32)
        x0, x1, y0, y1 = wx - 11, wx + 11, int(h * 0.3 + 3), int(h * 0.62 - 3)
        for yy in range(y0, y1):
            for xx in range(x0, x1):
                if min(xx - x0, x1 - 1 - xx) + min(yy - y0, y1 - 1 - yy) < 2:
                    continue
                q = max(0.0, 1 - 0.75 * math.hypot((xx - wx) / 11, (yy - (y0 + y1) / 2) / ((y1 - y0) / 2)))
                c = mix((206, 104, 30), (255, 230, 150), q)
                if (xx - x0) % 11 == 10 or (yy - y0) % 10 == 9:
                    c = COPPER[1]
                px[xx, yy] = solid(c)


def inlay(img, rnd):
    w, h = img.size

    def draw(d, k):
        disc(d, k, w / 2, h / 2, w / 2 - 0.5, 235)
        rose(d, k, w / 2, h / 2, w / 2 - 3)
    alpha = carve(w, h, lambda d, k: disc(d, k, w / 2, h / 2, w / 2 - 0.5, 255), 0)
    emboss(img, carve(w, h, draw), rnd, alpha=alpha)


def bulkhead(img, rnd):
    w, h = img.size
    px = img.load()
    f = rnd.uniform(0, 6)
    for y in range(h):
        for x in range(w):
            t = 0.42 + 0.06 * math.sin(y * 0.4 + f + math.sin(x * 0.2)) + rnd.uniform(-0.04, 0.04)
            if x % 10 == 0:
                t -= 0.26
            elif x % 10 == 1:
                t += 0.08
            px[x, y] = solid(ramp(WOOD_D, t + 0.1))

    def draw(d, k):
        d.rectangle((0, 0, w * k, 3 * k), fill=230)
        d.rectangle((0, (h - 3) * k, w * k, h * k), fill=230)
        for s in (-1, 1):
            cx = w / 2 + s * w * 0.27
            d.rounded_rectangle(((cx - 17) * k, 5 * k, (cx + 17) * k, (h - 5) * k), radius=3 * k, fill=240)
            d.rounded_rectangle(((cx - 14.6) * k, 7.2 * k, (cx + 14.6) * k, (h - 7.2) * k), radius=2 * k, fill=50)
            W = whale(cx, h * 0.52, 21, arch=0.14, fat=0.13, flip=-s)
            put_whale(d, k, W, 21)
        rose(d, k, w / 2, h / 2, h * 0.36)
    height = carve(w, h, draw)
    alpha = height.point(lambda v: 255 if v > 24 else 0)
    emboss(img, height, rnd, alpha=alpha)


def crest(img, rnd):
    w, h = img.size

    def draw(d, k):
        d.rounded_rectangle((0, 0, w * k - 1, h * k - 1), radius=3 * k, fill=230)
        d.rounded_rectangle((1.8 * k, 1.8 * k, (w - 1.8) * k, (h - 1.8) * k), radius=2 * k, fill=30)
        W = whale(w * 0.46, h * 0.5, w * 0.52, arch=0.13, fat=0.13)
        put_whale(d, k, W, w * 0.52)
    emboss(img, carve(w, h, draw), rnd)


def emblem(size, k=4):
    n = size * k
    img = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    def P(x, y):
        return (n / 2 + x * n / 2, n / 2 + y * n / 2)

    def line(pts, width, col):
        d.line([P(*p) for p in pts], fill=solid(col), width=int(width * n / 2), joint="curve")

    def shape(pts, col):
        d.polygon([P(*p) for p in pts], fill=solid(col))

    def oval(x, y, rx, ry, col):
        d.ellipse((*P(x - rx, y - ry), *P(x + rx, y + ry)), fill=solid(col))
    for s in (-1, 1):
        a, b = (-0.86 * s, 0.86), (0.78 * s, -0.46)
        ux, uy = b[0] - a[0], b[1] - a[1]
        m = math.hypot(ux, uy)
        ux, uy = ux / m, uy / m
        line([a, b], 0.13, INK)
        line([a, b], 0.075, COPPER[3])
        tip = (b[0] + ux * 0.2, b[1] + uy * 0.2)
        nx, ny = -uy, ux
        for g, col in ((0.045, INK), (0.0, BONE)):
            shape([(tip[0] + ux * g * 1.6, tip[1] + uy * g * 1.6), (b[0] + nx * (0.13 + g) - ux * (0.1 + g), b[1] + ny * (0.13 + g) - uy * (0.1 + g)), (b[0], b[1]),
                   (b[0] - nx * (0.13 + g) - ux * (0.1 + g), b[1] - ny * (0.13 + g) - uy * (0.1 + g))], col)
        oval(a[0], a[1], 0.095, 0.095, INK)
        oval(a[0], a[1], 0.055, 0.055, BONE)
    horn = [(-0.115, -0.14), (-0.012, -0.98), (0.012, -0.98), (0.115, -0.14)]
    shape([(-0.17, -0.1), (-0.05, -1.0), (0.05, -1.0), (0.17, -0.1)], INK)
    shape(horn, COPPER[4])
    for i in range(7):
        t = i / 7
        y = -0.16 - 0.8 * t
        r = 0.112 * (1 - t) + 0.008
        line([(-r, y + 0.03), (r, y - 0.05)], 0.034, COPPER[1])
    oval(0, 0.2, 0.545, 0.475, INK)
    shape([(-0.37, 0.4), (0.37, 0.4), (0.33, 0.93), (-0.33, 0.93)], INK)
    oval(0, 0.2, 0.49, 0.42, BONE)
    shape([(-0.31, 0.45), (0.31, 0.45), (0.27, 0.87), (-0.27, 0.87)], BONE)
    shade_c = (206, 192, 160)
    shape([(-0.47, 0.3), (-0.3, 0.52), (-0.27, 0.86), (-0.2, 0.86), (-0.2, 0.56)], shade_c)
    for s in (-1, 1):
        shape([(0.07 * s, 0.24), (0.14 * s, 0.08), (0.38 * s, 0.04), (0.4 * s, 0.26), (0.26 * s, 0.4), (0.11 * s, 0.37)], INK)
        oval(0.24 * s, 0.22, 0.045, 0.045, COPPER[4])
    shape([(0, 0.4), (0.07, 0.53), (-0.07, 0.53)], INK)
    for x in (-0.16, -0.055, 0.055, 0.16):
        line([(x, 0.66), (x * 0.95, 0.88)], 0.032, INK)
    line([(-0.28, 0.66), (0.28, 0.66)], 0.032, INK)
    line([(-0.2, -0.17), (0.2, -0.17)], 0.09, INK)
    line([(-0.18, -0.17), (0.18, -0.17)], 0.05, COPPER[3])
    return img


def flag(img, rnd):
    w, h = img.size
    px = img.load()
    f = rnd.uniform(0, 6)
    for y in range(h):
        for x in range(w):
            u = x / (w - 1)
            tear = 5.5 * max(0.0, math.sin(y * 0.62 + f)) + 3.5 * max(0.0, math.sin(y * 1.7 + 1.0))
            if x > w - 1 - tear:
                continue
            t = 0.34 + 0.16 * math.sin(u * 9.0 + y * 0.05) + rnd.uniform(-0.05, 0.05)
            c = ramp(BLACK, t)
            if x < 3:
                c = ramp(ROPE, 0.6)
            elif y in (1, h - 2):
                c = ramp(COPPER, 0.5)
            px[x, y] = solid(c)
    s = h - 5
    em = emblem(s).resize((s, s), Image.LANCZOS)
    img.alpha_composite(em, (int(w * 0.46 - s / 2), 3))


def pennant(cols_a, cols_b):
    def p(img, rnd):
        px = img.load()
        w, h = img.size
        for y in range(h):
            v = abs((y + 0.5) / h * 2 - 1)
            for x in range(w):
                u = x / w
                if v > 1 - u * 0.62 or (u > 0.76 and v < (u - 0.76) * 2.1):
                    continue
                t = 0.55 + 0.14 * math.sin(u * 14) + rnd.uniform(-0.04, 0.04)
                px[x, y] = solid(ramp(cols_b if v < 0.26 else cols_a, t))
    return p


def bunting(cols):
    def p(img, rnd):
        px = img.load()
        w, h = img.size
        for y in range(h):
            v = (y + 0.5) / h
            for x in range(w):
                u = abs((x + 0.5) / w * 2 - 1)
                if u > 1.04 - v:
                    continue
                t = 0.62 - 0.22 * v + rnd.uniform(-0.04, 0.04)
                px[x, y] = solid(ramp(ROPE, 0.6) if y == 0 else ramp(cols, t))
    return p


class Fan:
    def __init__(self, angles, lengths, dens, mark=None, bands=(SAFFRON, CREAM), trim=TEAL, seed=0):
        self.angles, self.lengths, self.dens = angles, lengths, dens
        self.bands, self.trim = bands, trim
        self.reach = max(lengths) + 1.0
        self.gap = max(b - a for a, b in zip(angles, angles[1:]))
        self.height = self.reach * math.tan(math.radians(self.gap)) + 1.2
        self.mark = mark
        self.seed = seed
        if mark:
            self.em = emblem(int(mark[2] * dens * 2), 2).resize((int(mark[2] * dens * 2),) * 2, Image.LANCZOS)

    def edge(self, k, u):
        return self.lengths[k] + (self.lengths[k + 1] - self.lengths[k]) * u - 5.4 * math.sin(math.pi * u) ** 0.9

    def size(self):
        return int(math.ceil(self.reach * self.dens)), int(math.ceil(self.height * self.dens))

    def colour(self, z, y, r, u, k, rnd):
        rim = self.edge(k, u) - r
        cols = self.bands[k % 2]
        t = 0.6 - 0.3 * abs(u - 0.5) + 0.07 * math.sin(r * 0.35 + k) + rnd.uniform(-0.035, 0.035)
        for q in (0.3, 0.56, 0.8):
            if abs(r - self.reach * q) < 0.28:
                t -= 0.2
        if rim < 1.0:
            cols, t = COPPER, t + 0.12
        elif rim < 4.6:
            cols, t = self.trim, t + 0.02
            if 2.2 < rim < 3.4 and int(u * 9 + 0.5) % 2:
                cols, t = COPPER, 0.74
        elif rim < 5.4:
            cols, t = COPPER, t + 0.1
        c = ramp(cols, t)
        if self.mark:
            mz, my, mr = self.mark
            q = math.hypot(z - mz, y - my)
            if q < mr + 2.2:
                c = ramp(COPPER, 0.62 + 0.2 * (y - my) / mr) if q > mr + 0.9 else ramp(TEAL, 0.2 + 0.1 * (y - my) / mr + rnd.uniform(-0.02, 0.02))
                s = self.em.size[0]
                ex, ey = int((z - mz + mr * 0.86) / (mr * 1.72) * s), int((my - y + mr * 0.9) / (mr * 1.72) * s)
                if 0 <= ex < s and 0 <= ey < s:
                    e = self.em.getpixel((ex, ey))
                    if e[3] > 60:
                        c = mix(c, e[:3], e[3] / 255)
        return c

    def gore(self, k):
        def p(img, rnd):
            px = img.load()
            w, h = img.size
            a0, a1 = self.angles[k], self.angles[k + 1]
            ca, sa = math.cos(math.radians(a0)), math.sin(math.radians(a0))
            for j in range(h):
                y = self.height - (j + 0.5) / self.dens
                for i in range(w):
                    z = (i + 0.5) / self.dens
                    Z, Y = z * ca - y * sa, z * sa + y * ca
                    r, a = math.hypot(Z, Y), math.degrees(math.atan2(Y, Z))
                    if a < a0 - 0.5 or a > a1 + 0.5:
                        continue
                    u = min(1.0, max(0.0, (a - a0) / (a1 - a0)))
                    if r > self.edge(k, u):
                        continue
                    px[i, j] = solid(self.colour(Z, Y, r, u, k, rnd))
        return p
