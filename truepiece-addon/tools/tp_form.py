import math

import numpy as np

from tp_sculpt import INDEX, Blob, col, grain, hash1, lerp, rot_matrix, tones

U = 0.25
FINE = {"grid": 0.5, "lock": 0.5}


class Worn:
    def __init__(self, sheet, model):
        self.sheet, self.model, self.ident = sheet, model, model.ident

    def json(self):
        return self.sheet.json(self.model)


def curve(pts, n=14):
    p = np.array(pts, float)
    q = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    t = np.linspace(0, 1, n, endpoint=False)[:, None]
    out = [0.5 * (2 * q[i] + (q[i + 1] - q[i - 1]) * t + (2 * q[i - 1] - 5 * q[i] + 4 * q[i + 1] - q[i + 2]) * t ** 2
                  + (3 * q[i] - q[i - 1] - 3 * q[i + 1] + q[i + 2]) * t ** 3) for i in range(1, len(q) - 2)]
    return np.vstack(out + [p[-1:]])


def along(x, y, pts, saw=0.0, teeth=9.0):
    c = curve(pts)
    pad = 1.0 + float(c[:, 2].max()) * 1.2
    near = (x > c[:, 0].min() - pad) & (x < c[:, 0].max() + pad) & (y > c[:, 1].min() - pad) & (y < c[:, 1].max() + pad)
    e, s, side = np.full(len(x), -9.0), np.zeros(len(x)), np.zeros(len(x))
    if not near.any():
        return e, s, side
    px, py = x[near], y[near]
    d = np.hypot(px[:, None] - c[None, :, 0], py[:, None] - c[None, :, 1])
    k = d.argmin(1)
    g = np.gradient(c[:, :2], axis=0)
    g /= np.maximum(np.linalg.norm(g, axis=1), 1e-9)[:, None]
    s[near] = k / (len(c) - 1)
    hw = np.maximum(c[k, 2], 0.02)
    side[near] = (g[k, 0] * (py - c[k, 1]) - g[k, 1] * (px - c[k, 0])) / hw
    e[near] = hw * (1 + saw * (np.mod(s[near] * teeth, 1.0) - 0.5)) - d.min(1)
    return e, s, side


def stroke(c, x, y, pts, tone, k=1.0):
    e, _, _ = along(x, y, pts)
    return np.where((e > 0)[:, None], lerp(c, col(tone), k), c)


def strokes(c, x, y, many, tone, k=1.0):
    for pts in many:
        c = stroke(c, x, y, pts, tone, k)
    return c


def bump(x, y, cx, cy, rx, ry):
    return np.exp(-(((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2))


def disc(x, y, cx, cy, rx, ry, tilt=0.0):
    a = math.radians(tilt)
    u, v = (x - cx) * math.cos(a) + (y - cy) * math.sin(a), (y - cy) * math.cos(a) - (x - cx) * math.sin(a)
    return np.hypot(u / rx, v / ry)


def put(c, on, tone, k=1.0):
    return np.where(on[:, None], lerp(c, col(tone), k) if k < 1 else col(tone), c)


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


def strands(u, v, pal, seed=0, freq=1.0, lift=0.0):
    w = v * freq + 0.45 * np.sin(u * 0.55 + v * 0.9) + 0.25 * np.sin(u * 1.3 + 2)
    k = np.floor(w)
    f = w - k
    t = 0.30 + 0.36 * hash1(k, 40 + seed) + 0.20 * (0.5 - np.abs(f - 0.42)) + lift
    return np.where((f > 0.86)[:, None], col(pal["line"]), tones(pal, t))


def ragged(v, seed, much, freq=1.4):
    w = v * freq
    k = np.floor(w)
    return much * (hash1(k, seed) - 0.5) * 2 * (1 - np.abs(w - k - 0.5) * 1.6)


def comb(locks, x, y, pal, seed, lift=0.0, ink=0.26):
    c = np.zeros((len(x), 4))
    for n, pts in enumerate(locks):
        e, s, side = along(x, y, pts, 0.10, 5.0 + n)
        on = e > 0
        v = 0.40 + 0.10 * float(hash1(n, seed)[0]) + 0.22 * side + 0.24 * np.exp(-((s - 0.32) / 0.14) ** 2) + lift
        rib = (np.abs(np.abs(side - 0.1 * np.sin(s * 9 + n)) - 0.36) < 0.10) & (e > ink * 1.6) & (s > 0.08) & (s < 0.8)
        k = np.where(((e < ink) | rib)[:, None], col(pal["line"]), tones(pal, v))
        c[on, :3], c[on, 3] = k[on], 255
    return c


def tufts(locks, sx, pal, seed, lift=0.0, ink=0.26):
    return lambda t: comb(locks, t.P[:, 0] * sx, t.P[:, 1], pal, seed, lift, ink)


def plate(g, bone, lo, hi, z, paint, dens):
    g.box(bone, (lo[0], lo[1], z), (hi[0] - lo[0], hi[1] - lo[1], 0.1), paint, only=("north", "south"), dens=dens, keep=True, twin=True)


def spread(locks, pad=0.6):
    p = np.vstack([curve(l) for l in locks])
    return (max(0.0, float((p[:, 0] - p[:, 2]).min()) - pad), float((p[:, 1] - p[:, 2]).min()) - pad,
            float((p[:, 0] + p[:, 2]).max()) + pad, float((p[:, 1] + p[:, 2]).max()) + pad)


def fringe(g, name, sx, locks, z, yaw, tilt, pal, seed, lift=0.0, layers=1, pivot=None, dens=4.0, parent="head", ink=0.26, top=None):
    x0, y0, x1, y1 = spread(locks)
    y1 = min(y1, top or y1)
    at = pivot or (0.0, y1, z)
    g.bone(name, parent, at, (tilt, -sx * yaw, 0))
    for n in range(layers):
        plate(g, name, (x0 if sx > 0 else -x1, y0), (x1 if sx > 0 else -x0, y1), z + 0.55 * n, tufts(locks[n:], sx, pal, seed + n, lift - 0.12 * n, ink), dens)


class Face:
    def __init__(self, front, profile, height, width, low, top, back, flank, dens=3.0, cell=0.75, step=0.8, off=(0.17, 0.11, 0.083), wall=None):
        self.front, self.profile, self.height, self.width, self.low, self.top = front, profile, height, width, low, top
        self.back, self.flank, self.dens, self.cell, self.step, self.off = back, flank, dens, cell, step, off
        self.wall, self.paint = wall, self.visage

    def visage(self, t):
        P, x, y, z = t.P, t.P[:, 0], t.P[:, 1], t.P[:, 2]
        side = np.isin(t.F, (INDEX["east"], INDEX["west"]))
        up, down = t.F == INDEX["up"], t.F == INDEX["down"]
        into = np.where(up, y - 0.3, np.where(down, y + 0.3, y))
        c = np.asarray(self.front(P, np.where(side, x - np.where(t.F == INDEX["east"], 0.3, -0.3), x), into), float)
        flank = (side | (t.F == INDEX["south"])) & (z > self.flank)
        if flank.any():
            c[flank] = self.profile(P[flank], z[flank], y[flank])
        if self.wall:
            c = self.wall(c, x, y, (up | down | side) & ~flank)
        k = np.where(up, 1.04, np.where(down, 0.92, np.where(side & ~flank, 0.93, 1.0)))
        return c * (k * (1 + (grain(P) - 0.5) * 0.03))[:, None]

    def relief(self, g, bone, reach=None):
        cell, (oz, oy, ox) = self.cell, self.off
        wide = reach or float(np.max(self.width(np.linspace(self.low, self.top, 50))))
        nx, ny = int(math.ceil(wide / cell)), int(round((self.top - self.low) / cell))
        X, Y = np.meshgrid((np.arange(nx) + 0.5) * cell, self.low + (np.arange(ny) + 0.5) * cell)
        level = np.round(self.height(X, Y) / self.step).astype(int)
        level[X > np.round(self.width(Y) / cell) * cell] = 0
        only = ("north", "east", "west", "up", "down")
        for i, j, n, m, v in rects(level):
            z = v * self.step + oz
            for sx in (1, -1) if i else (0,):
                x0 = i * cell + ox if sx > 0 else -(i + n) * cell - ox
                w = n * cell
                if not i:
                    x0, w = -n * cell - ox, 2 * (n * cell + ox)
                g.box(bone, (x0, self.low + j * cell + oy, -z), (w, m * cell, z - self.back), self.paint, dens=self.dens, only=only)

    def core(self, g, bone, o, s, dens=2.4, only=None):
        g.box(bone, o, s, self.paint, dens=dens, only=only)


def peaks(u, seed, sharp=1.7, skew=0.0):
    k = np.floor(u)
    f = np.clip((u - k) + skew * (0.5 - np.abs(u - k - 0.5)), 0, 1)
    return (0.45 + 0.55 * hash1(k, seed)) * (1 - np.abs(2 * f - 1)) ** sharp


def sized(items, about, k, to):
    a, t = np.array(about, float), np.array(to, float)
    return [Blob((b.c - a) * k + t, b.r * k, b.rot, b.tag, b.line) for b in items]


def flip(items, sx):
    return items if sx < 0 else [b.mirror() for b in items]


def rows_of(x, y, lines, bow, half, tilt=0.5):
    edge = np.array(lines)[None, :] + 0.10 * np.maximum(x - 1, 0)[:, None] ** 1.35 * np.array(bow)
    k = np.clip((y[:, None] < edge).sum(1) - 1, 0, len(lines) - 2)
    r = np.arange(len(y))
    top, low = edge[r, k], edge[r, k + 1]
    seam = np.min(np.abs(y[:, None] - edge[:, :-1]), axis=1)
    return edge, k, (y - low) / np.maximum(top - low, 1), seam, np.abs(x - half + tilt * k)
