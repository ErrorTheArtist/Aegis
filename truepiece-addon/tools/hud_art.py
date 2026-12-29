import math

from PIL import Image

from skill_plan import BITS

T = 2
W, H = 168, 63

INK = (17, 10, 9)
SEAM = (46, 25, 12)
GOLD = [(60, 30, 10), (98, 54, 16), (142, 86, 24), (186, 122, 36), (222, 160, 52), (244, 194, 82), (255, 224, 134), (255, 247, 212)]
BONE = [(104, 88, 70), (150, 132, 106), (194, 178, 148), (226, 214, 186), (246, 238, 216), (255, 252, 240)]
ROPE = [(66, 36, 14), (104, 62, 26), (146, 94, 42), (184, 128, 62), (216, 164, 88), (242, 202, 128)]
STEEL = [(38, 44, 58), (66, 74, 92), (102, 112, 132), (146, 156, 174), (190, 198, 212), (226, 232, 240), (250, 252, 255)]
STRAW = [(104, 58, 18), (146, 90, 28), (188, 128, 42), (222, 166, 62), (242, 198, 90), (252, 222, 128), (255, 240, 176)]
RED = [(70, 8, 16), (110, 14, 24), (152, 24, 32), (192, 38, 42), (222, 62, 56), (244, 104, 88)]
MEAT = [(66, 24, 12), (104, 42, 18), (146, 64, 28), (184, 92, 42), (214, 126, 64), (240, 166, 98)]
NAVY = [(6, 9, 18), (10, 15, 28), (16, 23, 40), (24, 34, 56), (36, 50, 78)]
CLOTH = [(13, 14, 22), (23, 25, 37), (35, 38, 54), (50, 54, 74), (68, 73, 98), (92, 98, 126)]
SEA = [(12, 34, 78), (20, 58, 116), (36, 92, 160), (74, 142, 206), (150, 206, 240)]
FOAM = [(168, 208, 236), (216, 236, 248), (250, 253, 255)]


def unit(v):
    k = math.sqrt(sum(c * c for c in v))
    return tuple(c / k for c in v)


LIGHT = unit((-0.45, -0.72, 0.62))


def clamp(v, lo=0.0, hi=1.0):
    return lo if v < lo else hi if v > hi else v


def mix(a, b, t):
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


def ramp(colors, v):
    return colors[int(round(clamp(v) * (len(colors) - 1)))]


def lit(n):
    return n[0] * LIGHT[0] + n[1] * LIGHT[1] + n[2] * LIGHT[2]


def metal(n):
    d = lit(n)
    s = max(0.0, 2 * d * n[2] - LIGHT[2])
    bounce = max(0.0, n[1] * 0.7 + n[0] * 0.3) * (1 - n[2])
    return 0.2 + 0.55 * max(0.0, d) + 0.5 * s ** 10 + 0.3 * bounce


def matte(n):
    return 0.22 + 0.72 * max(0.0, lit(n))


def solid(colors, shade=metal, gain=1.0, lift=0.0):
    return lambda n, s, d, x, y: ramp(colors, shade(n) * gain + lift)


def arc(cx, cy, r, a0, a1, n=48, w0=1.0, w1=None):
    w1 = w0 if w1 is None else w1
    out = []
    for i in range(n + 1):
        t = i / n
        a = math.radians(a0 + (a1 - a0) * t)
        out.append((cx + r * math.cos(a), cy + r * math.sin(a), w0 + (w1 - w0) * t))
    return out


def spline(points, n=10):
    pts = [points[0]] + list(points) + [points[-1]]
    out = []
    for i in range(1, len(pts) - 2):
        a, b, c, d = pts[i - 1:i + 3]
        for k in range(n):
            t = k / n
            out.append(tuple(0.5 * (2 * b[m] + (c[m] - a[m]) * t + (2 * a[m] - 5 * b[m] + 4 * c[m] - d[m]) * t * t + (3 * b[m] - a[m] - 3 * c[m] + d[m]) * t ** 3) for m in range(len(b))))
    out.append(tuple(points[-1]))
    return out


class Layer:
    def __init__(self, w=W, h=H):
        self.w, self.h = round(w * T), round(h * T)
        self.px = {}

    def put(self, i, j, z, color, part):
        if 0 <= i < self.w and 0 <= j < self.h:
            old = self.px.get((i, j))
            if old is None or z > old[0]:
                self.px[(i, j)] = (z, color, part)

    def cells(self, x0, y0, x1, y1):
        for j in range(max(0, math.floor(y0 * T)), min(self.h, math.ceil(y1 * T))):
            for i in range(max(0, math.floor(x0 * T)), min(self.w, math.ceil(x1 * T))):
                yield i, j, (i + 0.5) / T, (j + 0.5) / T

    def tube(self, pts, paint, z=0.0, part=0):
        if len(pts) == 1:
            pts = [pts[0], pts[0]]
        segs = []
        run = 0.0
        for (ax, ay, ar), (bx, by, br) in zip(pts, pts[1:]):
            dx, dy = bx - ax, by - ay
            k = math.hypot(dx, dy)
            segs.append((ax, ay, ar, dx, dy, br - ar, k, run))
            run += k
        pad = max(p[2] for p in pts)
        box = (min(p[0] for p in pts) - pad, min(p[1] for p in pts) - pad, max(p[0] for p in pts) + pad, max(p[1] for p in pts) + pad)
        for i, j, x, y in self.cells(*box):
            best = None
            for ax, ay, ar, dx, dy, dr, k, s0 in segs:
                t = clamp(((x - ax) * dx + (y - ay) * dy) / (k * k)) if k else 0.0
                r = ar + dr * t
                ox, oy = x - ax - dx * t, y - ay - dy * t
                q = math.hypot(ox, oy) / r
                if q < 1 and (best is None or q < best[0]):
                    side = (dx * oy - dy * ox) / k if k else 0.0
                    best = (q, ox / r, oy / r, r, s0 + k * t, side)
            if best:
                q, nx, ny, r, s, side = best
                nz = math.sqrt(1 - q * q)
                self.put(i, j, z + nz * r, paint((nx, ny, nz), s, side, x, y), part)

    def ring(self, cx, cy, r, half, paint, z=0.0, part=0, flat=0.0):
        for i, j, x, y in self.cells(cx - r - half, cy - r - half, cx + r + half, cy + r + half):
            ox, oy = x - cx, y - cy
            k = math.hypot(ox, oy) or 1e-6
            q = (k - r) / half
            if abs(q) < 1:
                e = 0.0 if abs(q) < flat else (abs(q) - flat) / (1 - flat) * (1 if q > 0 else -1)
                nz = math.sqrt(max(0.0, 1 - e * e))
                self.put(i, j, z + nz * half, paint((e * ox / k, e * oy / k, nz), math.atan2(oy, ox), k - r, x, y), part)

    def ball(self, cx, cy, r, paint, z=0.0, part=0, squash=1.0):
        for i, j, x, y in self.cells(cx - r, cy - r, cx + r, cy + r):
            nx, ny = (x - cx) / r, (y - cy) / r
            q = nx * nx + ny * ny
            if q < 1:
                nz = math.sqrt(1 - q)
                self.put(i, j, z + nz * r * squash, paint((nx, ny, nz), 0.0, 0.0, x, y), part)

    def egg(self, cx, cy, rx, ry, deg, paint, z=0.0, part=0):
        c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
        far = max(rx, ry)
        for i, j, x, y in self.cells(cx - far, cy - far, cx + far, cy + far):
            u, v = ((x - cx) * c + (y - cy) * s) / rx, (-(x - cx) * s + (y - cy) * c) / ry
            q = u * u + v * v
            if q < 1:
                nz = math.sqrt(1 - q)
                n = unit((u / rx * c - v / ry * s, u / rx * s + v / ry * c, nz / min(rx, ry)))
                self.put(i, j, z + nz * min(rx, ry), paint(n, u, v, x, y), part)

    def plate(self, pts, paint, bevel=1.1, tilt=0.82, z=0.0, part=0):
        turn = 1 if sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1])) > 0 else -1
        edges = []
        for (ax, ay), (bx, by) in zip(pts, pts[1:] + pts[:1]):
            k = math.hypot(bx - ax, by - ay)
            edges.append((ax, ay, (by - ay) / k * turn, -(bx - ax) / k * turn))
        box = (min(p[0] for p in pts), min(p[1] for p in pts), max(p[0] for p in pts), max(p[1] for p in pts))
        for i, j, x, y in self.cells(*box):
            odd = False
            for (xa, ya), (xb, yb) in zip(pts, pts[1:] + pts[:1]):
                if (ya > y) != (yb > y) and x < (xb - xa) * (y - ya) / (yb - ya) + xa:
                    odd = not odd
            if not odd:
                continue
            near, nx, ny = min((abs((x - ax) * ex + (y - ay) * ey), ex, ey) for ax, ay, ex, ey in edges)
            k = tilt * clamp(1 - near / bevel)
            self.put(i, j, z + min(near, bevel), paint((nx * k, ny * k, math.sqrt(1 - k * k)), 0.0, near, x, y), part)

    def flat(self, inside, box, paint, z=0.0, part=0):
        for i, j, x, y in self.cells(*box):
            if inside(x, y):
                self.put(i, j, z, paint(x, y), part)

    def prune(self, part, over):
        while True:
            loose = []
            for (i, j), v in self.px.items():
                near = [self.px.get((i + di, j + dj)) for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1))]
                if v[2] == part and sum(1 for n in near if n and n[2] == part) < 2 and any(n and n[2] == over for n in near):
                    loose.append((i, j))
            if not loose:
                return
            for k in loose:
                del self.px[k]

    def seams(self, gap=0.55, color=SEAM):
        dark = []
        for (i, j), (z, _, part) in self.px.items():
            for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                near = self.px.get((i + di, j + dj))
                if near and near[2] != part and near[0] > z + gap:
                    dark.append((i, j))
                    break
        for k in dark:
            z, _, part = self.px[k]
            self.px[k] = (z, color, part)
        return self

    def image(self, ink=INK, round_ink=True):
        img = Image.new("RGBA", (self.w, self.h), (0, 0, 0, 0))
        out = img.load()
        for (i, j), (_, c, _) in self.px.items():
            out[i, j] = tuple(c) + (255,)
        if ink:
            near = ((1, 0), (-1, 0), (0, 1), (0, -1)) + (((1, 1), (1, -1), (-1, 1), (-1, -1)) if round_ink else ())
            for i, j in self.px:
                for di, dj in near:
                    k = (i + di, j + dj)
                    if k not in self.px and 0 <= k[0] < self.w and 0 <= k[1] < self.h:
                        out[k] = tuple(ink) + (255,)
        return img


WHEEL = (21.0, 40.5)
RIM = 12.1
RIM_HALF = 2.4
GROOVE = 0.76
STUD = 1.3
SPAN = 20.0


def wheel(turn=0.0):
    a = Layer()
    cx, cy = WHEEL
    gold = solid(GOLD)
    for i, j, x, y in a.cells(cx - RIM, cy - RIM, cx + RIM, cy + RIM):
        k = math.hypot(x - cx, y - cy)
        if k < RIM:
            a.put(i, j, -4, ramp(NAVY, 0.55 - 0.045 * k - 0.012 * (y - cy)), 9)
    for m in range(8):
        ang = math.radians(45 * m + turn)
        ux, uy = math.cos(ang), math.sin(ang)
        at = lambda r: (cx + ux * r, cy + uy * r)
        a.tube([(*at(3.0), 1.15), (*at(6.2), 0.85), (*at(RIM), 1.05)], gold, z=0.0, part=1)
        a.tube([(*at(RIM + 1.4), 1.3), (*at(RIM + 3.2), 0.95), (*at(RIM + 4.4), 1.3), (*at(SPAN - 2.2), 2.05), (*at(SPAN - 1.8), 2.0)], gold, z=0.5, part=2)
    a.ring(cx, cy, RIM, RIM_HALF, gold, z=1.0, part=3, flat=0.2)
    for i, j, x, y in a.cells(cx - RIM - 1, cy - RIM - 1, cx + RIM + 1, cy + RIM + 1):
        k = math.hypot(x - cx, y - cy) - RIM
        if abs(k) < GROOVE:
            a.put(i, j, 5.0, (30, 17, 10) if k * (y - cy) <= 0 else (54, 31, 15), 3)
    for m in range(8):
        ang = math.radians(45 * m + turn)
        a.ball(cx + math.cos(ang) * RIM, cy + math.sin(ang) * RIM, STUD, gold, z=6.0, part=5)
    a.ball(cx, cy, 4.2, gold, z=1.0, part=6, squash=0.4)
    a.ring(cx, cy, 3.0, 0.7, solid(GOLD, lift=-0.35), z=3.0, part=6)
    a.ball(cx, cy, 2.2, gold, z=4.0, part=7)
    return a.seams().image()


HP_TOP, HP_BOT, HP_MID, HP_END = 20.25, 32.75, 40.0, 147.0
EN_TOP, EN_BOT, EN_MID, EN_END = 36.5, 47.5, 40.5, 127.0
FD_TOP, FD_BOT, FD_MID, FD_END = 50.75, 61.25, 39.0, 99.0
VOLUTE = (143.6, 13.9)


def frame_path(top, bot, cx, right, r, n=20):
    mid = (top + bot) / 2
    rad = (bot - top) / 2
    left = arc(cx, mid, rad, 270, 90, n, r)
    return [(right, top, r)] + left + [(right, bot, r)]


def volute():
    cx, cy = VOLUTE
    out = []
    start = HP_TOP - cy
    for i in range(61):
        t = 1.42 * i / 60
        a = math.radians(90 - 360 * t)
        rad = start * 0.45 ** t
        out.append((cx + rad * math.cos(a), cy + rad * math.sin(a), 1.25 - 0.3 * t))
    return out


def frames():
    a = Layer()
    gold = solid(GOLD)
    a.tube(volute()[::-1] + frame_path(HP_TOP, HP_BOT, HP_MID, 145.4, 1.25)[1:], gold, part=1)
    hp = a.image()
    b = Layer()
    b.tube(frame_path(EN_TOP, EN_BOT, EN_MID, EN_END, 1.0), gold, part=1)
    b.tube(arc(EN_END, (EN_TOP + EN_BOT) / 2, (EN_BOT - EN_TOP) / 2, -90, 90, 20, 1.0), gold, part=1)
    b.ball(132.6, 42.0, 2.1, gold, z=1.2, part=2)
    en = b.seams().image()
    c = Layer()
    c.tube(frame_path(FD_TOP, FD_BOT, FD_MID, FD_END, 0.75), gold, part=1)
    c.tube(arc(FD_END, (FD_TOP + FD_BOT) / 2, (FD_BOT - FD_TOP) / 2, -90, 90, 20, 0.75), gold, part=1)
    fd = c.image()
    return hp, en, fd


ANCHOR = 151.4


def anchor():
    a = Layer()
    x = ANCHOR
    gold = solid(GOLD)
    a.ring(x, 17.2, 2.15, 0.95, gold, z=0.6, part=1)
    a.tube([(x, 19.8, 1.0), (x, 34.0, 1.4)], gold, part=2)
    a.tube([(x - 4.5, 22.4, 0.85), (x + 4.5, 22.4, 0.85)], gold, z=0.4, part=3)
    a.ball(x - 4.6, 22.4, 1.25, gold, z=0.6, part=3)
    a.ball(x + 4.6, 22.4, 1.25, gold, z=0.6, part=3)
    curve = spline([(x - 7.2, 29.4, 0.9), (x - 5.8, 32.4, 1.15), (x - 3.0, 34.7, 1.4), (x, 35.6, 1.6), (x + 3.0, 34.7, 1.4), (x + 5.8, 32.4, 1.15), (x + 7.2, 29.4, 0.9)])
    a.tube(curve, gold, z=0.3, part=2)
    for s in (-1, 1):
        a.plate([(x + s * 8.3, 24.2), (x + s * 9.9, 31.0), (x + s * 7.5, 30.0), (x + s * 4.5, 29.4)], gold, bevel=1.7, z=1.6, part=4)
    a.tube([(x, 35.2, 1.5), (x, 37.2, 0.3)], gold, z=0.35, part=2)
    return a.seams(0.75).image()


PLAQUE = (17.0, 3.0, 72.0, 15.5)
NOTCH = 3.6


def plaque_path():
    x0, y0, x1, y1 = PLAQUE
    n = NOTCH
    pts = [(x0, y0), (x1 - n, y0), (x1 - n + 0.6, y0 + 1.8), (x1 - 1.6, y0 + n - 0.6), (x1, y0 + n), (x1, y1 - n), (x1 - 1.6, y1 - n + 0.6), (x1 - n + 0.6, y1 - 1.8), (x1 - n, y1), (x0, y1), (x0, y0)]
    return [(x, y, 1.0) for x, y in pts]


def in_plaque(x, y):
    x0, y0, x1, y1 = PLAQUE
    if not (x0 < x < x1 and y0 < y < y1):
        return False
    return not (x1 - x < NOTCH - 1.2 and min(y - y0, y1 - y) < NOTCH - 1.2)


def plaque():
    a = Layer()
    gold = solid(GOLD)
    x0, y0, x1, y1 = PLAQUE
    a.flat(in_plaque, PLAQUE, lambda x, y: ramp(NAVY, 0.9 - (y - y0) / (y1 - y0) * 0.75), z=-3, part=9)
    a.tube(plaque_path(), gold, part=1)
    a.ball(x1 - 4.0, (y0 + y1) / 2, 1.2, gold, z=0.4, part=2)
    return a.seams().image()


POLE = ((74.6, 17.2), (78.2, 3.4))


def pole():
    a = Layer()
    gold = solid(GOLD)
    (x0, y0), (x1, y1) = POLE
    dx, dy = x1 - x0, y1 - y0
    k = math.hypot(dx, dy)
    ux, uy = dx / k, dy / k
    px, py = -uy, ux
    a.tube([(x0, y0, 1.35), (x1, y1, 1.05)], gold, part=1)

    def collar(t, half, r):
        x, y = x0 + dx * t, y0 + dy * t
        a.tube([(x - px * half, y - py * half, r), (x + px * half, y + py * half, r)], gold, z=0.9, part=2)

    collar(0.02, 1.0, 1.0)
    collar(0.2, 0.8, 0.75)
    collar(0.86, 0.85, 0.8)
    a.ball(x1 + ux * 1.0, y1 + uy * 1.0, 2.25, gold, z=1.0, part=3)
    return a.seams().image()


ROPE_PATH = [(104.0, 13.9, 1.2), (109.0, 14.0, 1.2), (114.5, 16.3, 1.2), (120.5, 18.6, 1.2), (126.0, 17.2, 1.2), (131.5, 12.9, 1.2), (137.0, 11.2, 1.2), (142.5, 13.8, 1.2), (146.0, 17.0, 1.2)]


def strands(n, s, d, x, y):
    p = ((s + d * 1.25) / 3.1) % 1.0
    if p < 0.17:
        return ramp(ROPE, 0.16)
    bulge = 1 - (2 * (p - 0.17) / 0.83 - 1) ** 2
    return ramp(ROPE, 0.12 + 0.55 * matte(n) + 0.4 * bulge)


def rope():
    a = Layer()
    a.tube(spline(ROPE_PATH, 12), strands, part=1)
    return a.image()


HAT = (16.2, 12.2)
HAT_R = 15.6
HAT_TILT = (17, 25)
BRIM_IN = 0.6
BRIM = [(1.0, -0.06), (0.99, -0.03), (0.92, -0.02), (0.82, -0.008), (0.72, 0.0), (BRIM_IN, 0.012)]
CROWN = [(BRIM_IN, 0.012), (0.605, 0.12), (0.6, 0.24), (0.58, 0.36), (0.54, 0.46), (0.475, 0.55), (0.38, 0.62), (0.26, 0.665), (0.12, 0.69), (0.0, 0.696)]
BAND = 0.23


def profile(points, n):
    run = [0.0]
    for (a, b), (c, d) in zip(points, points[1:]):
        run.append(run[-1] + math.hypot(c - a, d - b))
    out = []
    for i in range(n + 1):
        want = run[-1] * i / n
        k = max(0, min(len(points) - 2, next((m for m in range(len(run) - 1) if run[m + 1] >= want), len(points) - 2)))
        t = (want - run[k]) / (run[k + 1] - run[k])
        (a, b), (c, d) = points[k], points[k + 1]
        out.append((a + (c - a) * t, b + (d - b) * t, d - b, a - c, want))
    return out


def hat():
    a = Layer()
    cx, cy = HAT
    pitch, roll = HAT_TILT
    cp, sp = math.cos(math.radians(pitch)), math.sin(math.radians(pitch))
    cr, sr = math.cos(math.radians(roll)), math.sin(math.radians(roll))

    def turn(x, y, z):
        y, z = y * cp - z * sp, y * sp + z * cp
        return x * cr - y * sr, x * sr + y * cr, z

    def rise(r, ang):
        return 0.045 * math.cos(2 * ang) * max(0.0, r - BRIM_IN) / (1 - BRIM_IN)

    def sweep(points, n, part):
        for r, h, nr, nh, run in profile(points, n):
            size = math.hypot(nr, nh) or 1
            steps = max(12, int(r * 780))
            for m in range(steps):
                ang = 2 * math.pi * m / steps
                c, q = math.cos(ang), math.sin(ang)
                bend, slope, twist = 0.0, 0.0, 0.0
                if part == 1:
                    bend = rise(r, ang)
                    slope = (rise(r + 0.004, ang) - rise(r - 0.004, ang)) / 0.008
                    twist = (rise(r, ang + 0.01) - rise(r, ang - 0.01)) / (0.02 * max(r, 0.1))
                x, y, z = turn(r * c, h + bend, r * q)
                er, eh = nr / size - slope * nh / size, nh / size
                nx, ny, nz = turn(*unit((er * c + twist * eh * q, eh, er * q - twist * eh * c)))
                below = nz < 0
                if below:
                    nx, ny, nz = -nx, -ny, -nz
                glow = max(0.0, lit((nx, -ny, nz)))
                i, j = math.floor((cx + HAT_R * x) * T), math.floor((cy - HAT_R * y) * T)
                braid = int(run * HAT_R * T / 2.3)
                weave = (0.03 if braid % 2 else -0.04) + (0.025 if (int(ang * r * HAT_R * T / 2.8) + braid) % 2 else -0.02)
                if part == 2 and h < BAND:
                    color = ramp(RED, 0.12 + 0.82 * glow ** 1.1 + (0.12 if h > BAND - 0.05 else -0.16 if h < 0.05 else 0.0))
                elif part == 1 and below:
                    color = ramp(STRAW, 0.06 + 0.2 * glow + weave)
                else:
                    v = 0.08 + 0.86 * glow ** 1.35 + weave
                    if part == 1 and r < BRIM_IN + 0.07:
                        v -= 0.24
                    if part == 1 and r > 0.985:
                        v = 0.16
                    color = ramp(STRAW, v)
                a.put(i, j, z * HAT_R, color, part)

    sweep(BRIM, 64, 1)
    sweep(CROWN, 96, 2)
    a.prune(1, 2)
    return a.seams(1.2, (92, 46, 14)).image()


EMBLEM = [
    "........rrrrrrr...........",
    "......rrRRRRRRRrr.........",
    ".....rRRPPRRRRRRRr........",
    "....rRRPPRRRRRRRRRr.......",
    "....rRPPRRRRRRRRRRr..rr...",
    "...rRRPRRRRRRRRRRRRrrRRr..",
    "...rRRRRRRRRRRRRRRRrRRRRr.",
    "...rrRRRRRRRRRRRRRrrRRrr..",
    "....WrrrrrrrrrrrrrwrRRr...",
    "....WWWWWWWWWWWWWWwwrRRr..",
    "....WKKKKWWWWWKKKKww.rRr..",
    "....WKKKKKWWWKKKKKww..r...",
    "....WKKKKKWWWKKKKKww......",
    "....WWKKKWWKWWKKKWww......",
    ".....WWWWWKKKWWWWWw.......",
    ".....wwWWWWWWWWWwww.......",
    "......wWKWWKWWKWww........",
    "......wWKWWKWWKWw.........",
    ".......wwwwwwwww..........",
]
EMBLEM_INK = {"r": (124, 18, 28), "R": (204, 44, 46), "P": (246, 116, 98), "W": (248, 242, 224), "w": (196, 180, 150), "K": (10, 9, 14)}


def emblem():
    a = Layer(15, 15)
    bone = solid(BONE, matte, lift=0.1)
    for sx in (1, -1):
        x0, y0, x1, y1 = 6.6 - sx * 4.7, 8.2, 6.6 + sx * 4.7, 12.4
        a.tube([(x0, y0, 0.72), (x1, y1, 0.72)], bone, z=0.5 if sx > 0 else 0.0, part=1 + (sx > 0))
        for x, y, d in ((x0, y0, -1), (x1, y1, 1)):
            a.ball(x + sx * d * 0.35, y - 0.65, 1.02, bone, z=0.8 if sx > 0 else 0.3, part=1 + (sx > 0))
            a.ball(x + sx * d * 0.05, y + 0.6, 1.02, bone, z=0.8 if sx > 0 else 0.3, part=1 + (sx > 0))
    img = a.seams(0.4, (90, 76, 60)).image((10, 9, 14))
    px = img.load()
    for j, row in enumerate(EMBLEM):
        for i, ch in enumerate(row):
            if ch != ".":
                px[i, j + 1] = EMBLEM_INK[ch] + (255,)
                for di, dj in ((1, 0), (-1, 0), (0, 1)):
                    x, y = i + di, j + dj
                    if 0 <= x < len(row) and 0 <= y < len(EMBLEM) and EMBLEM[y][x] == "." and px[x, y + 1][3] and px[x, y + 1][:3] not in EMBLEM_INK.values():
                        px[x, y + 1] = (10, 9, 14, 255)
    return img


FLAG = (76, 0, 114, 20)
FLAG_FRAMES = 12
FLAG_FPS = 12
FLAG_W, FLAG_H = 34.0, 14.6
TORN = [(0.0, 1.0), (0.12, 0.93), (0.27, 0.8), (0.42, 0.93), (0.56, 0.77), (0.76, 0.96), (0.9, 0.86), (1.0, 0.8)]


def torn(v):
    for (a, x), (b, y) in zip(TORN, TORN[1:]):
        if v <= b:
            return x + (y - x) * (v - a) / (b - a)
    return TORN[-1][1]


def flag(t):
    x0, y0, x1, y1 = FLAG
    a = Layer(x1 - x0, y1 - y0)
    t %= 1.0
    mark = emblem()
    mx = mark.load()
    for i in range(a.w):
        x = i / T
        u = clamp((x - 0.6) / FLAG_W, 0, 1.05)
        wave = 2 * math.pi * (1.15 * u - t)
        lift = 1.6 * u ** 0.75 * math.sin(wave)
        slope = math.cos(wave)
        top = 2.6 - 0.6 * u + round(lift * T) / T
        for j in range(a.h):
            y = (j + 0.5) / T
            v = (y - top) / FLAG_H
            if not 0 <= v <= 1:
                continue
            left = 1.6 - v * 3.0
            if x < left + 0.4 or (x - 0.6) / FLAG_W > torn(v):
                continue
            tone = 0.4 + 0.42 * slope * min(1.0, 0.45 + u) - 0.14 * v + 0.08 * math.sin(2 * wave + 4 * v)
            color = ramp(CLOTH, tone)
            ei, ej = i - 10, math.floor((y - top) * T + 1e-6) - 1
            if 0 <= ei < mark.width and 0 <= ej < mark.height and mx[ei, ej][3]:
                color = mix(mx[ei, ej][:3], (18, 14, 30), clamp(0.12 - 0.3 * slope * min(1.0, 0.35 + u), 0, 0.4))
            a.put(i, j, 0, color, 1)
    return a.image()


SEA_BOX = (140, 18, 168, 41)
SEA_FRAMES = 10
SEA_FPS = 8


def sea(t):
    x0, y0, x1, y1 = SEA_BOX
    a = Layer(x1 - x0, y1 - y0)
    s, c = math.sin(2 * math.pi * t), math.cos(2 * math.pi * t)

    def water(lift):
        def paint(n, r, d, x, y):
            stripe = 0.2 if abs(d - 0.55) < 0.3 or abs(d + 0.75) < 0.26 else 0.0
            return ramp(SEA, 0.26 + lift + 0.36 * max(0.0, lit(n)) + stripe)
        return paint

    foam = lambda n, r, d, x, y: ramp(FOAM, 0.2 + 0.95 * max(0.0, lit(n)))
    a.tube(spline([(3.0, 18.6, 1.0), (9.0, 20.0 + 0.2 * c, 2.0), (15.0, 19.4 + 0.3 * s, 2.7), (20.2, 16.4 + 0.3 * s, 3.1), (22.4, 11.6 + 0.3 * s, 2.8), (21.6, 7.4 + 0.4 * s, 2.0), (18.6 - 0.3 * c, 5.8 + 0.5 * s, 1.2)], 10), water(0.0), part=1)
    a.tube(spline([(24.8, 14.0 + 0.3 * s, 0.5), (25.2, 9.8 + 0.3 * s, 1.0), (23.4, 5.6 + 0.4 * s, 1.5), (19.6, 3.9 + 0.5 * s, 1.7), (16.6 - 0.3 * c, 5.6 + 0.6 * s, 1.35), (16.4 - 0.4 * c, 7.7 + 0.6 * s, 0.8)], 10), foam, z=2.0, part=2)
    a.ball(21.0, 3.3 + 0.5 * s, 1.5, foam, z=2.2, part=2)
    a.tube(spline([(12.0, 20.6 + 0.3 * c, 0.9), (17.0, 20.6 + 0.3 * c, 1.7), (22.0, 18.6 + 0.3 * c, 2.1), (24.6, 15.6 + 0.4 * c, 1.7), (23.6, 13.4 + 0.4 * c, 1.0)], 10), water(0.12), z=2.4, part=3)
    a.tube(spline([(25.6, 17.8 + 0.3 * c, 0.6), (26.0, 14.8 + 0.4 * c, 1.1), (24.0, 12.5 + 0.4 * c, 1.35), (21.6 - 0.3 * s, 13.6 + 0.5 * c, 0.95)], 10), foam, z=4.0, part=4)
    a.tube(spline([(21.0, 18.4 + 0.3 * c, 0.7), (16.0, 20.6 + 0.3 * c, 0.65), (10.0, 21.0 + 0.2 * s, 0.35)], 10), foam, z=4.2, part=4)
    for k, (dx, dy, way) in enumerate(((17.0, 1.9, -1), (24.6, 2.6, 1), (13.6, 5.2, -1))):
        h = (t + 0.37 * k) % 1.0
        if 0.08 < h < 0.86:
            a.ball(dx + way * (h - 0.4) * 2.4, dy + 5.0 * (h - 0.42) ** 2, 0.55 if k < 2 else 0.45, foam, z=5.0, part=5)
    return a.seams(0.8, (14, 34, 74)).image((8, 16, 40))


MEAT_AT = (104.0, 56.0)


def drumstick():
    a = Layer()
    cx, cy = MEAT_AT
    deg = -24
    ux, uy = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    bone = solid(BONE, matte, lift=0.12)
    a.tube([(cx - ux * 8.0, cy - uy * 8.0, 1.05), (cx + ux * 8.0, cy + uy * 8.0, 1.05)], bone, part=1)
    for d in (-1, 1):
        for q in (-1, 1):
            a.ball(cx + d * ux * 8.5 - q * uy * 1.15, cy + d * uy * 8.5 + q * ux * 1.15, 1.45, bone, z=0.4, part=1)

    def flesh(n, u, v, x, y):
        w = 0.16 + 0.66 * max(0.0, lit(n)) + 0.3 * max(0.0, 2 * lit(n) * n[2] - LIGHT[2]) ** 7
        if 0.62 < abs(u) < 0.72:
            w -= 0.16
        return ramp(MEAT, w)

    a.egg(cx, cy, 6.3, 4.7, deg, flesh, z=1.0, part=2)
    return a.seams(0.5, (60, 22, 12)).image()


SHIELD = (143.6, 46.8)
SHIELD_BOX = (135, 39, 153, 56)


def shield():
    a = Layer()
    cx, cy = SHIELD
    path = spline([(cx - 7.2, cy - 5.6), (cx, cy - 6.4), (cx + 7.2, cy - 5.6)], 8) + spline([(cx + 7.2, cy - 5.6), (cx + 6.9, cy + 0.6), (cx + 4.4, cy + 4.6), (cx, cy + 7.2)], 8)[1:] + spline([(cx, cy + 7.2), (cx - 4.4, cy + 4.6), (cx - 6.9, cy + 0.6), (cx - 7.2, cy - 5.6)], 8)[1:]

    def inside(x, y):
        odd = False
        for (xa, ya), (xb, yb) in zip(path, path[1:]):
            if (ya > y) != (yb > y) and x < (xb - xa) * (y - ya) / (yb - ya) + xa:
                odd = not odd
        return odd

    def paint(x, y):
        k = abs(x - cx)
        return ramp(STEEL, 0.17 - 0.02 * (y - cy) + (0.07 if x < cx else -0.05) - 0.01 * k + (0.1 if k < 0.5 else 0.0))

    a.flat(inside, (cx - 8, cy - 8, cx + 8, cy + 8), paint, z=-2, part=1)
    a.tube([(x, y, 0.95) for x, y in path], solid(GOLD), part=2)
    return a.seams().image()


def strut():
    a = Layer()
    cx, cy = WHEEL
    a.tube(arc(cx, cy, 17.4, -90, 90, 60, 1.0), solid(GOLD, lift=-0.1), part=1)
    return a.image()


def capsule(top, bot, cx, end, inset=0.0, cap=1.0):
    mid, rad = (top + bot) / 2, (bot - top) / 2 - inset

    def inside(x, y):
        if abs(y - mid) >= rad:
            return False
        w = math.sqrt(rad * rad - (y - mid) ** 2)
        return cx - w < x < end + w * cap

    return inside, (cx - rad, mid - rad, end + rad * cap, mid + rad)


def hollow(top, bot, cx, end):
    inside, box = capsule(top, bot, cx, end)
    a = Layer()
    a.flat(inside, box, lambda x, y: ramp(NAVY, 0.02 + 0.62 * ((y - top) / (bot - top)) ** 2))
    return a.image()


BARS = {
    "hp": (HP_TOP, HP_BOT, HP_MID, 145.5, 1.75, 0.0),
    "en": (EN_TOP, EN_BOT, EN_MID, EN_END, 1.5, 1.0),
    "fd": (FD_TOP, FD_BOT, FD_MID, FD_END, 1.25, 1.0),
}


def snap(box):
    return (math.floor(box[0] + 1e-6), math.floor(box[1] + 1e-6), math.ceil(box[2] - 1e-6), math.ceil(box[3] - 1e-6))


def bar_box(kind):
    return snap(capsule(*BARS[kind])[1])


def crop(img, box):
    return img.crop(tuple(round(v * T) for v in box))


def bands(kind):
    inside, box = capsule(*BARS[kind])
    rows = sorted({j for _, j, x, y in Layer().cells(*box) if abs(y - (box[1] + box[3]) / 2) < (box[3] - box[1]) / 2})
    n = len(rows)
    top, low = round(n * 0.2), round(n * 0.26)
    return {j: 0 if k < top else 2 if k >= n - low else 1 for k, j in enumerate(rows)}


SHADES = (1.0, 0.86, 0.66)


SPANS = {"hp": (40, 145), "en": (41, 127), "fd": (39, 99)}


def filled(kind, rows=None, gain=1.0):
    inside, box = capsule(*BARS[kind])
    band = bands(kind)
    order = sorted(band)
    img = Image.new("RGBA", (W * T, H * T), (0, 0, 0, 0))
    px = img.load()
    for i, j, x, y in Layer().cells(*box):
        if inside(x, y) and (rows is None or order.index(j) >= len(order) - rows):
            px[i, j] = (round(255 * min(1.0, (SHADES[band[j]] if rows is None else 1.0) * gain)),) * 3 + (255,)
    return img


def pieces(kind, rows=None):
    x0, y0, x1, y1 = bar_box(kind)
    left, right = SPANS[kind]
    full = filled(kind, rows)
    mid = (left + right) // 2
    out = {str(n): crop(full, (mid, y0, mid + 1, y1)).resize((n * T, (y1 - y0) * T), Image.Resampling.NEAREST) for n in BITS if n <= right - left}
    out["tip"] = crop(filled(kind, rows, 1.22), (mid, y0, mid + 1, y1))
    out["left"] = crop(full, (x0, y0, left, y1))
    if x1 - right > 1:
        out["right"] = crop(full, (right, y0, x1, y1))
    return out


def glass():
    img = Image.new("RGBA", (W * T, H * T), (0, 0, 0, 0))
    px = img.load()
    for kind in BARS:
        inside, box = capsule(*BARS[kind])
        band = bands(kind)
        first = min(band)
        for i, j, x, y in Layer().cells(*box):
            if inside(x, y):
                if j == first + 1:
                    px[i, j] = (255, 255, 255, 84)
                elif band[j] == 0:
                    px[i, j] = (255, 255, 255, 34)
                elif band[j] == 2:
                    px[i, j] = (0, 0, 0, 30)
    return img


WHEEL_BOX = (0, 20, 42, 61)
RING_BOX = (7, 26, 35, 55)
XP = [(40, 118, 30), (92, 206, 54), (170, 250, 96), (236, 255, 190)]
TEXT = {
    "lv": (31, 5, 36, 10),
    "hp": (40, 22, 100, 10),
    "en": (40, 37.5, 86, 10),
    "fd": (38, 51.5, 56, 10),
    "ar": (134, 41.5, 19, 10),
}


def xp_ring(step, steps):
    cx, cy = WHEEL
    studs = [(cx + math.cos(math.radians(45 * m)) * RIM, cy + math.sin(math.radians(45 * m)) * RIM) for m in range(8)]
    a = Layer()
    reach = 2 * math.pi * step / steps
    for i, j, x, y in a.cells(*RING_BOX):
        k = math.hypot(x - cx, y - cy) - RIM
        ang = math.atan2(x - cx, cy - y) % (2 * math.pi)
        if abs(k) >= GROOVE or step == 0 or ang > reach + 1e-9:
            continue
        if any(math.hypot(x - sx, y - sy) < STUD + 0.35 for sx, sy in studs):
            continue
        v = 1.0 - abs(k) / GROOVE * 0.55
        if step < steps and reach - ang < 0.22:
            v = 1.0
        elif v > 0.8:
            v = 0.72
        a.put(i, j, 0, ramp(XP, v), 1)
    return crop(a.image(None), RING_BOX)


def recolor(img, colors, light=GOLD):
    out = Image.new("RGBA", img.size, (0, 0, 0, 0))
    src, dst = img.load(), out.load()
    index = {c: k / (len(light) - 1) for k, c in enumerate(light)}
    for j in range(img.height):
        for i in range(img.width):
            c = src[i, j]
            if c[3] and c[:3] in index:
                dst[i, j] = ramp(colors, index[c[:3]]) + (255,)
    return out


def under(img, *over):
    out = img.copy()
    px = out.load()
    for o in over:
        q = o.load()
        for j in range(img.height):
            for i in range(img.width):
                if q[i, j][3]:
                    px[i, j] = (0, 0, 0, 0)
    return out


HOT = [(96, 0, 8), (140, 4, 14), (184, 12, 22), (222, 28, 32), (246, 60, 52), (255, 104, 86), (255, 160, 136), (255, 226, 210)]
AURUM = [(150, 96, 20), (196, 136, 36), (232, 178, 58), (255, 210, 86), (255, 228, 128), (255, 240, 170), (255, 249, 214), (255, 255, 244)]


def back():
    return stack(strut(), rope(), hollow(HP_TOP, HP_BOT, HP_MID, HP_END), hollow(EN_TOP, EN_BOT, EN_MID, EN_END), hollow(FD_TOP, FD_BOT, FD_MID, FD_END))


def front():
    hp, en, fd = frames()
    return stack(hp, en, fd, anchor(), drumstick(), plaque(), pole(), hat())


def over_hp(colors, paint):
    img = recolor(frames()[0], colors)
    inside, box = capsule(*BARS["hp"])
    px = img.load()
    for i, j, x, y in Layer().cells(*box):
        if inside(x, y):
            px[i, j] = paint(i, j, min(y - box[1], box[3] - y))
    return under(img, anchor(), wheel(), pole(), hat())


def low():
    return over_hp(HOT, lambda i, j, edge: (255, 40, 40, round(120 * (1 - min(edge, 4.0) / 4.0) ** 1.4)))


def absorb():
    band = bands("hp")
    return over_hp(AURUM, lambda i, j, edge: (255, 214, 92, (170 if (i + 2 * j) % 9 < 5 else 120) if band[j] == 0 else 0))


def flash():
    img = Image.new("RGBA", (W * T, H * T), (0, 0, 0, 0))
    px = img.load()
    cover = hat().load()
    for i, j, x, y in Layer().cells(*PLAQUE):
        if in_plaque(x, y) and not cover[i, j][3]:
            px[i, j] = (255, 206, 84, 120)
    img.alpha_composite(under(recolor(plaque(), AURUM), hat(), pole()))
    return img


def wheel_cut(turn=0.0):
    return crop(wheel(turn), WHEEL_BOX)


SPIN_FRAMES = 9
SPIN_FPS = 18


def strip(images):
    w, h = images[0].size
    out = Image.new("RGBA", (w * len(images), h), (0, 0, 0, 0))
    for k, img in enumerate(images):
        out.paste(img, (k * w, 0))
    return out


def spin():
    return strip([wheel_cut(45.0 * k / SPIN_FRAMES) for k in range(SPIN_FRAMES)])


def flag_strip():
    return strip([flag(k / FLAG_FRAMES) for k in range(FLAG_FRAMES)])


def sea_strip():
    return strip([sea(k / SEA_FRAMES) for k in range(SEA_FRAMES)])


def stack(*images):
    out = Image.new("RGBA", (W * T, H * T), (0, 0, 0, 0))
    for img in images:
        out.alpha_composite(img)
    return out
