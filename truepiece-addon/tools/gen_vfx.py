#!/usr/bin/env python3
import json
import math
import random
import re

from PIL import Image, ImageChops, ImageDraw, ImageFilter

import gura_art as QA
import haki_art as HA
from gen_particles import AGE, OUT, SIZE, TEX, bill, effect
from tp_kit import BP, save

EASE = f"(1 - math.pow(1 - {AGE}, 3))"
COL = ("variable.r", "variable.g", "variable.b")
DEEP = ("variable.r2", "variable.g2", "variable.b2")


def cnt(d):
    return f"(variable.count > 0 ? variable.count : {d})"


def life(d):
    return f"(variable.life > 0 ? variable.life : {d})"


def span(d):
    return f"(variable.time > 0 ? variable.time : {d})"


def tall(d):
    return f"(variable.height > 0 ? variable.height : {d})"


def length(d):
    return f"(variable.len > 0 ? variable.len : {d})"


def sstep(a, b, x):
    t = max(0.0, min(1.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


class Noise:
    def __init__(self, seed, n=64):
        r = random.Random(seed)
        self.n = n
        self.g = [r.random() for _ in range(n * n)]

    def __call__(self, x, y):
        n = self.n
        x0, y0 = math.floor(x), math.floor(y)
        fx, fy = x - x0, y - y0
        fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
        i0, j0 = x0 % n, y0 % n
        i1, j1 = (i0 + 1) % n, (j0 + 1) % n
        g = self.g
        a, b, c, d = g[j0 * n + i0], g[j0 * n + i1], g[j1 * n + i0], g[j1 * n + i1]
        return a + (b - a) * fx + (c - a) * fy + (a - b - c + d) * fx * fy

    def fbm(self, x, y, octaves=4):
        s, amp, tot, f = 0.0, 1.0, 0.0, 1.0
        for _ in range(octaves):
            s += self(x * f, y * f) * amp
            tot += amp
            amp *= 0.5
            f *= 2.03
        return s / tot


def field(w, h, fn):
    img = Image.new("L", (w, h))
    px = img.load()
    for y in range(h):
        v = (y + 0.5) / h * 2 - 1
        for x in range(w):
            px[x, y] = int(max(0.0, min(1.0, fn((x + 0.5) / w * 2 - 1, v))) * 255)
    return img


def white(alpha):
    img = Image.new("RGBA", alpha.size, (255, 255, 255, 0))
    img.putalpha(alpha)
    return img


def glow(core, *halo):
    out = core
    for r, k in halo:
        out = ImageChops.add(out, core.filter(ImageFilter.GaussianBlur(r)).point(lambda v, k=k: min(255, int(v * k))))
    return out


def jag(rnd, a, b, rough, depth, grow=1.0):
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


def stroke(d, pts, w0, w1, fill=255):
    n = max(1, len(pts) - 1)
    for i, (p, q) in enumerate(zip(pts, pts[1:])):
        w = w0 + (w1 - w0) * i / n
        d.line([p, q], fill=fill, width=max(1, round(w)))
        r = w / 2
        d.ellipse([q[0] - r, q[1] - r, q[0] + r, q[1] + r], fill=fill)


def mask(img, fn):
    return ImageChops.multiply(img, field(img.width, img.height, fn))


def arc_strip(seed):
    w, h = 512, 64
    rnd = random.Random(seed)
    img = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(img)
    lo, hi = 16, h - 16
    main = jag(rnd, (2, h / 2 + rnd.uniform(-3, 3)), (w - 8, h / 2 + rnd.uniform(-9, 9)), 0.035, 7, 1.45)
    main = [(x, max(lo, min(hi, y))) for x, y in main]
    stroke(d, main, 7, 2.4)
    for _ in range(rnd.randint(2, 4)):
        i = rnd.randint(len(main) // 5, len(main) * 3 // 4)
        sx, sy = main[i]
        ang = math.radians(rnd.choice([-1, 1]) * rnd.uniform(12, 30))
        n = rnd.uniform(0.16, 0.34) * w
        br = jag(rnd, (sx, sy), (min(w - 6, sx + math.cos(ang) * n), sy + math.sin(ang) * n), 0.06, 5, 1.4)
        stroke(d, [(x, max(lo - 4, min(hi + 4, y))) for x, y in br], (7 - 4.6 * i / len(main)) * 0.55, 1.5)
    a = glow(img, (2.5, 0.9), (7, 0.6))
    a = mask(a, lambda u, v: sstep(1.0, 0.8, u) * sstep(-1.0, -0.97, u) * sstep(1.0, 0.7, abs(v)))
    return a.resize((256, 32), Image.BOX)


def arcs_texture():
    img = Image.new("L", (256, 128), 0)
    for i in range(4):
        img.paste(arc_strip(101 + i), (0, i * 32))
    save(white(img), TEX / "arcs.png")


def sky_strip(seed):
    w, h = 128, 1024
    rnd = random.Random(seed)
    img = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(img)
    main = jag(rnd, (w / 2 + rnd.uniform(-18, 18), 0), (w / 2 + rnd.uniform(-6, 6), h), 0.018, 8, 1.42)
    main = [(max(24, min(w - 24, x)), y) for x, y in main]
    stroke(d, main, 5, 9)
    for _ in range(rnd.randint(3, 5)):
        i = rnd.randint(len(main) // 10, len(main) * 3 // 4)
        sx, sy = main[i]
        ang = math.radians(90 + rnd.choice([-1, 1]) * rnd.uniform(18, 40))
        n = rnd.uniform(0.1, 0.26) * h
        br = jag(rnd, (sx, sy), (sx + math.cos(ang) * n, sy + math.sin(ang) * n), 0.05, 6, 1.4)
        stroke(d, [(max(10, min(w - 10, x)), y) for x, y in br], 3.2, 1.0)
    a = glow(img, (4, 0.9), (12, 0.5))
    a = mask(a, lambda u, v: sstep(-1.0, -0.9, v) * sstep(1.0, 0.8, abs(u)))
    return a.resize((64, 512), Image.BOX)


def skybolt_texture():
    img = Image.new("L", (256, 512), 0)
    for i in range(4):
        img.paste(sky_strip(211 + i), (i * 64, 0))
    save(white(img), TEX / "skybolt.png")


def crack_texture():
    s = 512
    c = s / 2
    rnd = random.Random(307)
    img = Image.new("L", (s, s), 0)
    d = ImageDraw.Draw(img)
    mains = []
    n = 9
    for i in range(n):
        base = (i + rnd.uniform(-0.3, 0.3)) / n * 2 * math.pi
        end = rnd.uniform(0.6, 0.95) * (c - 18)
        a, r = base, rnd.uniform(8, 14)
        pts = [(c + math.cos(a) * r, c + math.sin(a) * r)]
        heads = [a]
        while r < end:
            a = a * 0.75 + base * 0.25 + rnd.uniform(-0.24, 0.24)
            r += rnd.uniform(10, 18)
            pts.append((c + math.cos(a) * r, c + math.sin(a) * r))
            heads.append(a)
        stroke(d, pts, 16, 2.6)
        mains.append(pts)
        for j in range(2, len(pts) - 2):
            if rnd.random() < 0.16 + 0.2 * j / len(pts):
                fa = heads[j] + rnd.choice([-1, 1]) * rnd.uniform(0.4, 0.9)
                fl = rnd.uniform(30, 110)
                px, py = pts[j]
                fork = jag(rnd, (px, py), (px + math.cos(fa) * fl, py + math.sin(fa) * fl), 0.2, 3)
                stroke(d, fork, (16 - 13.4 * j / len(pts)) * 0.6, 1.6)
    for frac, wid in ((rnd.uniform(0.3, 0.38), 4.4), (rnd.uniform(0.58, 0.7), 3.2)):
        rad = frac * c
        for i in range(n):
            if rnd.random() > 0.45:
                continue
            p, q = mains[i], mains[(i + 1) % n]
            a = min(p, key=lambda t: abs(math.hypot(t[0] - c, t[1] - c) - rad))
            b = min(q, key=lambda t: abs(math.hypot(t[0] - c, t[1] - c) - rad))
            if math.hypot(a[0] - c, a[1] - c) < rad * 0.7 or math.hypot(b[0] - c, b[1] - c) < rad * 0.7:
                continue
            stroke(d, jag(rnd, a, b, 0.16, 3), wid, wid * 0.7)
    d.ellipse([c - 26, c - 26, c + 26, c + 26], fill=255)
    for _ in range(12):
        a = rnd.uniform(0, 2 * math.pi)
        r0, r1 = rnd.uniform(14, 22), rnd.uniform(34, 60)
        stroke(d, jag(rnd, (c + math.cos(a) * r0, c + math.sin(a) * r0), (c + math.cos(a) * r1, c + math.sin(a) * r1), 0.25, 2), 5, 1.5)
    a = glow(img, (3, 0.9), (10, 0.6), (26, 0.32))
    a = mask(a, lambda u, v: sstep(1.0, 0.9, math.hypot(u, v)))
    save(white(a.resize((256, 256), Image.BOX)), TEX / "crack.png")


N1 = Noise(31)
N2 = Noise(47)
N3 = Noise(53)
RRND = random.Random(5)
RAYS = [((i + RRND.uniform(-0.3, 0.3)) / 14 * 2 * math.pi, RRND.uniform(0.05, 0.12), RRND.uniform(0.55, 1.0), RRND.uniform(0.6, 1.0)) for i in range(14)]


def vortex_fn(u, v):
    r = math.hypot(u, v)
    if r >= 1:
        return 0.0
    th = math.atan2(v, u)
    lr = math.log(r + 0.03)
    band = (0.5 + 0.5 * math.cos(th * 4 + lr * 5.0)) ** 3.2
    fine = 0.72 + 0.28 * math.cos(th * 12 + lr * 15.0)
    mottle = 0.55 + 0.6 * N1.fbm(u * 5 + 3, v * 5 + 7, 3)
    a = band * fine * mottle * 1.25 * sstep(1.0, 0.55, r) * sstep(0.0, 0.18, r)
    return a + math.exp(-((r / 0.13) ** 2)) * 0.95 + 0.1 * sstep(1.0, 0.3, r)


def bloom_fn(u, v):
    r = math.hypot(u, v)
    return (0.9 * math.exp(-((r / 0.17) ** 2)) + 0.5 * math.exp(-((r / 0.45) ** 2)) + 0.18 * math.exp(-((r / 0.8) ** 2))) * sstep(1.0, 0.82, r)


def rays_fn(u, v):
    r = math.hypot(u, v)
    th = math.atan2(v, u)
    a = 0.0
    for ang, w, n, b in RAYS:
        dth = (th - ang + math.pi) % (2 * math.pi) - math.pi
        ww = w * (1.25 - 0.7 * min(1.0, r / n))
        a += b * math.exp(-((dth / ww) ** 2)) * max(0.0, 1 - r / n) ** 1.2
    return (a + math.exp(-((r / 0.12) ** 2)) + 0.25 * math.exp(-((r / 0.4) ** 2))) * sstep(1.0, 0.9, r)


def wave_fn(u, v):
    r = math.hypot(u, v)
    r0 = 0.86
    if r > r0:
        a = math.exp(-(((r - r0) / 0.035) ** 2))
    else:
        a = math.exp(-(((r0 - r) / 0.16) ** 1.5)) * 0.9 + 0.05
    th = math.atan2(v, u)
    a *= 0.82 + 0.18 * N1.fbm(math.cos(th) * 3 + 5, math.sin(th) * 3 + 5, 3)
    return a * sstep(1.0, 0.96, r)


def pillar_fn(u, v):
    t = (v + 1) / 2
    core = math.exp(-((u / 0.14) ** 2)) + 0.45 * math.exp(-((u / 0.48) ** 2))
    stri = 0.78 + 0.22 * N2.fbm(u * 6 + 3, t * 1.5, 3)
    return core * stri * sstep(0.0, 0.3, t) * (0.75 + 0.25 * t) * sstep(1.0, 0.85, abs(u))


def fields():
    save(white(field(256, 256, vortex_fn)), TEX / "vortex.png")
    save(white(field(128, 128, bloom_fn)), TEX / "bloom.png")
    save(white(field(256, 256, rays_fn)), TEX / "rays.png")
    save(white(field(256, 256, wave_fn)), TEX / "wave.png")
    save(white(field(64, 256, pillar_fn)), TEX / "pillar.png")


HEAT = [(0.0, (170, 30, 15)), (0.12, (225, 60, 22)), (0.3, (255, 130, 35)), (0.5, (255, 205, 80)), (0.75, (255, 250, 220)), (1.0, (255, 255, 240))]


def heat_rgb(h):
    for (a, ca), (b, cb) in zip(HEAT, HEAT[1:]):
        if h <= b:
            k = (h - a) / (b - a)
            return tuple(int(x + (y - x) * k) for x, y in zip(ca, cb))
    return HEAT[-1][1]


def tongue(u, h, x0, base, top, wid, phase, sway):
    if h < base or h > top:
        return 0.0, 0.0
    s = (h - base) / (top - base)
    w = wid * (1 - s) ** 0.9 * math.sqrt(min(1.0, s * 4 + 0.25))
    e = 1 - abs(u - x0 - sway * s ** 1.5 * math.sin(2.5 * s + phase)) / max(w, 1e-3)
    if e <= 0:
        return 0.0, 0.0
    return sstep(0.0, 0.35, e) * (0.6 + 0.4 * e), e * (1 - 0.5 * s)


def flame_frame(k):
    t = k / 7
    lift = 0.32 * sstep(0.55, 1.0, t)
    shrink = 1 - 0.45 * t
    parts = [(0.0, 0.92 - 0.25 * t * t, 0.62, 0.0, 0.16), (-0.36, 0.64 + 0.08 * math.sin(k * 1.7), 0.4, 1.4, 0.14),
             (0.34, 0.6 + 0.08 * math.cos(k * 1.3), 0.36, 2.6, 0.14), (-0.1, 0.78 + 0.06 * math.sin(k * 2.3), 0.3, 3.7, 0.2)]
    img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    px = img.load()
    for y in range(64):
        h = (63.5 - y) / 64
        for x in range(64):
            u = (x + 0.5) / 32 - 1
            a, heat = 0.0, 0.0
            for x0, top, wid, ph, sw in parts:
                aa, hh = tongue(u, h, x0 * shrink, 0.02 + lift, min(0.98, 0.02 + lift + top * shrink), wid * shrink, k * 1.1 + ph, sw)
                a, heat = max(a, aa), max(heat, hh)
            if a <= 0:
                continue
            a *= sstep(0.22, 0.42, N2.fbm(u * 5 + k * 0.3, h * 1.5 - k * 0.7, 3) + 0.3 * (1 - h))
            if a <= 0.01:
                continue
            px[x, y] = heat_rgb(max(0.0, min(1.0, heat * (1.05 - 0.4 * t)))) + (int(max(0.0, min(1.0, a * 1.3)) * 255),)
    return img


def flame_texture():
    img = Image.new("RGBA", (512, 64), (0, 0, 0, 0))
    for k in range(8):
        img.paste(flame_frame(k), (k * 64, 0))
    save(img, TEX / "flame.png")


def billow_texture():
    img = Image.new("RGBA", (128, 128), (0, 0, 0, 0))
    px = img.load()
    for cell in range(4):
        ox, oy = cell * 7.3 + 2, cell * 3.1 + 9
        for y in range(64):
            v = (y + 0.5) / 32 - 1
            for x in range(64):
                u = (x + 0.5) / 32 - 1
                n = N3.fbm(u * 2.2 + ox, v * 2.2 + oy, 4)
                a = sstep(0.95, 0.45, math.hypot(u, v) + (n - 0.5) * 0.55) * (0.6 + 0.4 * N3.fbm(u * 4.5 + ox, v * 4.5 + oy, 3))
                light = max(0.0, min(1.0, 0.74 - 0.26 * (u * 0.6 + v * 0.8) + 0.12 * (n - 0.5)))
                g = int(255 * light)
                px[cell % 2 * 64 + x, cell // 2 * 64 + y] = (g, g, g, int(max(0.0, min(1.0, a)) * 255))
    save(img, TEX / "billow.png")


def rubble_texture():
    k, cell = 4, 32
    img = Image.new("RGBA", (cell * 2 * k, cell * 2 * k), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    rnd = random.Random(19)
    lx, ly = -0.6, -0.8
    for i in range(4):
        cx, cy = (i % 2 * cell + cell / 2) * k, (i // 2 * cell + cell / 2) * k
        m = rnd.randint(6, 8)
        pts = []
        for j in range(m):
            a = (j + rnd.uniform(-0.3, 0.3)) / m * 2 * math.pi
            r = rnd.uniform(9, 13) * k
            pts.append((cx + math.cos(a) * r, cy + math.sin(a) * r))
        core = (cx - 1.5 * k + rnd.uniform(-k, k), cy - 1.5 * k + rnd.uniform(-k, k))
        for j in range(m):
            p, q = pts[j], pts[(j + 1) % m]
            ex, ey = q[0] - p[0], q[1] - p[1]
            n = math.hypot(ex, ey) or 1
            nx, ny = ey / n, -ex / n
            g = int(255 * (0.42 + 0.5 * max(0.0, nx * lx + ny * ly)))
            d.polygon([core, p, q], fill=(g, g, g, 255))
        top = [(core[0] + (x - core[0]) * 0.45, core[1] + (y - core[1]) * 0.45) for x, y in pts]
        d.polygon(top, fill=(238, 238, 238, 255))
        d.line(pts + [pts[0]], fill=(64, 64, 64, 255), width=k)
    img = img.resize((64, 64), Image.BOX)
    a = img.getchannel("A").point(lambda v: 255 if v >= 110 else 0)
    img.putalpha(a)
    save(img, TEX / "rubble.png")


def fist_texture():
    k = 4
    img = Image.new("RGBA", (64 * k, 64 * k), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    ink, skin, shade, deep, lite = (36, 24, 22, 255), (252, 210, 168, 255), (226, 166, 124, 255), (196, 128, 92, 255), (255, 236, 212, 255)

    def rr(x0, y0, x1, y1, r, fill, w):
        d.rounded_rectangle([x0 * k, y0 * k, x1 * k, y1 * k], radius=r * k, fill=fill, outline=ink, width=round(w * k))

    rr(19, 44, 45, 63, 5, shade, 2.2)
    rr(9, 12, 55, 54, 9, skin, 2.5)
    d.rounded_rectangle([11 * k, 42 * k, 53 * k, 52 * k], radius=7 * k, fill=shade)
    for i in range(4):
        x0 = 11 + i * 10.6
        y0 = 15 if i == 3 else 13
        rr(x0, y0, x0 + 10.2, 35, 4.5, skin, 2)
        d.rounded_rectangle([(x0 + 2) * k, (y0 + 2) * k, (x0 + 8.2) * k, (y0 + 6) * k], radius=2 * k, fill=lite)
        d.line([(x0 + 2) * k, 32 * k, (x0 + 8.2) * k, 32 * k], fill=deep, width=k)
    rr(12, 31, 47, 43, 6, skin, 2.2)
    d.line([15 * k, 40.5 * k, 44 * k, 40.5 * k], fill=shade, width=2 * k)
    rr(37, 33, 45, 41, 3, lite, 1.2)
    save(img.resize((64, 64), Image.BOX), TEX / "fist.png")


def textures():
    arcs_texture()
    skybolt_texture()
    crack_texture()
    fields()
    flame_texture()
    billow_texture()
    rubble_texture()
    fist_texture()


def ch(i, hot, deep):
    e = f"math.lerp(1, {COL[i]}, math.min(1, {AGE} * {round(1 / hot, 3)}))" if hot else COL[i]
    if deep is not None:
        e = f"math.lerp({e}, {DEEP[i]}, math.clamp(({AGE} - {deep}) * {round(1 / (1 - deep), 3)}, 0, 1))"
    return e


def themed(alpha, hot=0.3, deep=None):
    return {"minecraft:particle_appearance_tinting": {"color": [ch(0, hot, deep), ch(1, hot, deep), ch(2, hot, deep), alpha]}}


def board(size, uvd, mode="rotate_xyz", extra=None):
    b = {"size": size, "facing_camera_mode": mode, "uv": uvd}
    if extra:
        b.update(extra)
    return {"minecraft:particle_appearance_billboard": b}


def variant(w, h, cw, chh, cols, rows):
    rr = "v.particle_random_2" if cols > 1 else "v.particle_random_4"
    return {"texture_width": w, "texture_height": h,
            "uv": [f"math.floor(v.particle_random_4 * {cols}) * {cw}" if cols > 1 else 0,
                   f"math.floor({rr} * {rows}) * {chh}" if rows > 1 else 0],
            "uv_size": [cw, chh]}


ONE = {"minecraft:emitter_rate_instant": {"num_particles": 1}, "minecraft:emitter_shape_point": {},
       "minecraft:particle_initial_speed": 0, "minecraft:particle_motion_dynamic": {}}
DIR = ["variable.dx", "variable.dy", "variable.dz"]
CUSTOM = {"direction": {"mode": "custom", "custom_direction": DIR}}
FLICKER = "(math.random(0, 1) > 0.32 ? 1 : 0.3)"
YAW = "v.particle_random_1 * 360"
PITCH = "(v.particle_random_2 * 2 - 1) * (variable.spread > 0 ? variable.spread : 55)"
NX, NY, NZ = f"math.cos({PITCH}) * math.cos({YAW})", f"math.sin({PITCH})", f"math.cos({PITCH}) * math.sin({YAW})"
ARC = f"(0.55 + v.particle_random_3 * 0.45) * 2.4 * {SIZE}"
GPITCH = "(v.particle_random_2 * 2 - 1) * 75"
GX, GY, GZ = f"math.cos({GPITCH}) * math.cos({YAW})", f"math.sin({GPITCH})", f"math.cos({GPITCH}) * math.sin({YAW})"
GR = f"(1.6 + v.particle_random_3 * 1.4) * {SIZE}"
SPIN = "v.particle_random_1 * 360 + v.particle_age * 520"


def bolts(pid, material, tint):
    effect(pid, "arcs", material, {
        "minecraft:emitter_rate_steady": {"spawn_rate": f"{cnt(8)} * 12", "max_particles": cnt(8)},
        "minecraft:emitter_lifetime_once": {"active_time": span(0.4)},
        "minecraft:emitter_shape_point": {},
        "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(0.1, 0.2)"},
        "minecraft:particle_initial_speed": 0,
        "minecraft:particle_motion_parametric": {"relative_position": [f"{NX} * {ARC}", f"{NY} * {ARC}", f"{NZ} * {ARC}"]},
        **board([ARC, f"{ARC} * 0.16"], variant(256, 128, 256, 32, 1, 4), "lookat_direction",
                {"direction": {"mode": "custom", "custom_direction": [NX, NY, NZ]}}),
        **tint})


def particles():
    effect("flare", "bloom", "particles_add", {
        **ONE, "minecraft:particle_lifetime_expression": {"max_lifetime": life(0.35)},
        **bill([f"(1.2 + {EASE} * 1.8) * {SIZE}"] * 2, 128, 128), **themed(f"math.pow(1 - {AGE}, 2)", hot=0.45)})
    effect("rays", "rays", "particles_add", {
        **ONE, "minecraft:particle_lifetime_expression": {"max_lifetime": life(0.6)},
        "minecraft:particle_initial_spin": {"rotation": "math.random(0, 360)", "rotation_rate": "math.random(-40, 40)"},
        **bill([f"(1.6 + {EASE} * 1.4) * {SIZE}"] * 2, 256, 256),
        **themed(f"math.min(1, {AGE} * 10) * math.pow(1 - {AGE}, 1.4)", hot=0.5)})
    bolts("arcs", "particles_add", themed(f"(1 - {AGE}) * {FLICKER}", hot=0.4))
    bolts("darkarcs", "particles_blend", {"minecraft:particle_appearance_tinting": {"color": [
        "variable.r2 * 0.12", "variable.g2 * 0.12", "variable.b2 * 0.12", f"0.95 * (1 - {AGE}) * {FLICKER}"]}})
    effect("skybolt", "skybolt", "particles_add", {
        "minecraft:emitter_rate_steady": {"spawn_rate": f"{cnt(2)} * 8", "max_particles": cnt(2)},
        "minecraft:emitter_lifetime_once": {"active_time": span(0.45)},
        "minecraft:emitter_shape_point": {"offset": [f"math.random(-0.6, 0.6) * {SIZE}", f"{tall(22)} * 0.5", f"math.random(-0.6, 0.6) * {SIZE}"]},
        "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(0.12, 0.22)"},
        "minecraft:particle_initial_speed": 0, "minecraft:particle_motion_dynamic": {},
        **board([f"{tall(22)} * 0.0625 * (0.8 + v.particle_random_3 * 0.4)", f"{tall(22)} * 0.5"], variant(256, 512, 64, 512, 4, 1), "lookat_y"),
        **themed(f"(1 - {AGE}) * {FLICKER}", hot=0.5)})
    flat = {**ONE, "minecraft:particle_initial_spin": {"rotation": "variable.spin", "rotation_rate": 0}}
    crack_size = [f"2.6 * {SIZE} * (0.75 + 0.25 * math.min(1, {AGE} * 14))"] * 2
    effect("crack", "crack", "particles_add", {
        **flat, "minecraft:particle_lifetime_expression": {"max_lifetime": life(2.4)},
        **bill(crack_size, 256, 256, "emitter_transform_xz"),
        **themed(f"math.min(1, {AGE} * 16) * math.pow(1 - {AGE}, 1.1) * (0.88 + 0.12 * math.sin(v.particle_age * 1100))", hot=0.25, deep=0.5)})
    effect("scorch", "bloom", "particles_blend", {
        **flat, "minecraft:particle_lifetime_expression": {"max_lifetime": life(2.4) + " * 1.4"},
        "minecraft:particle_appearance_lighting": {},
        **bill([f"1.7 * {SIZE}"] * 2, 128, 128, "emitter_transform_xz"),
        "minecraft:particle_appearance_tinting": {"color": [0.07, 0.06, 0.05, f"0.6 * math.min(1, {AGE} * 20) * math.pow(1 - {AGE}, 0.8)"]}})
    effect("scar", "crack", "particles_blend", {
        **flat, "minecraft:particle_lifetime_expression": {"max_lifetime": life(2.4) + " * 1.8"},
        "minecraft:particle_appearance_lighting": {},
        **bill(crack_size, 256, 256, "emitter_transform_xz"),
        "minecraft:particle_appearance_tinting": {"color": [0.1, 0.08, 0.07, f"0.85 * math.min(1, {AGE} * 20) * math.pow(1 - {AGE}, 0.6)"]}})
    for pid, mode, base in (("vortex", "rotate_xyz", 0.6), ("vortexflat", "emitter_transform_xz", 0.9)):
        effect(pid, "vortex", "particles_add", {
            **ONE, "minecraft:particle_lifetime_expression": {"max_lifetime": life(0.9)},
            "minecraft:particle_initial_spin": {"rotation": "math.random(0, 360)", "rotation_rate": -620},
            **bill([f"({base} + {EASE} * {base * 2.2}) * {SIZE}"] * 2, 256, 256, mode),
            **themed(f"math.min(1, {AGE} * 7) * math.pow(1 - {AGE}, 1.2)", hot=0.35)})
    effect("blastwave", "wave", "particles_add", {
        **ONE, "minecraft:particle_lifetime_expression": {"max_lifetime": life(0.65)},
        **bill([f"(0.4 + {EASE} * 3.8) * {SIZE}"] * 2, 256, 256, "emitter_transform_xz"),
        **themed(f"math.pow(1 - {AGE}, 1.3)", hot=0.3)})
    effect("darkwave", "wave", "particles_blend", {
        **ONE, "minecraft:particle_lifetime_expression": {"max_lifetime": life(0.65)},
        **bill([f"(0.4 + {EASE} * 3.6) * {SIZE}"] * 2, 256, 256, "emitter_transform_xz"),
        "minecraft:particle_appearance_tinting": {"color": [*(f"{DEEP[i]} * 0.55" for i in range(3)), f"0.75 * math.pow(1 - {AGE}, 1.2)"]}})
    effect("dustwave", "wave", "particles_blend", {
        **ONE, "minecraft:particle_lifetime_expression": {"max_lifetime": life(0.9)},
        "minecraft:particle_appearance_lighting": {},
        **bill([f"(0.4 + {EASE} * 3.2) * {SIZE}"] * 2, 256, 256, "emitter_transform_xz"),
        "minecraft:particle_appearance_tinting": {"color": [0.64, 0.57, 0.48, f"0.7 * math.pow(1 - {AGE}, 1.1)"]}})
    effect("airring", "wave", "particles_add", {
        "minecraft:emitter_rate_instant": {"num_particles": 1}, "minecraft:emitter_shape_point": {"direction": DIR},
        "minecraft:particle_lifetime_expression": {"max_lifetime": life(0.4)},
        "minecraft:particle_initial_speed": "variable.speed",
        "minecraft:particle_motion_dynamic": {"linear_drag_coefficient": 3},
        **bill([f"(0.35 + {EASE} * 1.6) * {SIZE}"] * 2, 256, 256, "direction_z", CUSTOM),
        **themed(f"math.pow(1 - {AGE}, 1.5)", hot=0.4)})
    effect("burstring", "wave", "particles_add", {
        **ONE, "minecraft:particle_lifetime_expression": {"max_lifetime": life(0.45)},
        **bill([f"(0.3 + {EASE} * 2.5) * {SIZE}"] * 2, 256, 256), **themed(f"math.pow(1 - {AGE}, 1.4)", hot=0.4)})
    effect("rubble", "rubble", "particles_alpha", {
        "minecraft:emitter_rate_instant": {"num_particles": f"math.clamp({cnt(12)}, 2, 32)"},
        "minecraft:emitter_shape_disc": {"radius": f"0.5 * {SIZE}", "plane_normal": "y",
                                         "direction": ["math.random(-1, 1)", "math.random(1.1, 2.4)", "math.random(-1, 1)"]},
        "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(1.4, 2.4)"},
        "minecraft:particle_initial_speed": f"math.random(4, 9) * math.sqrt({SIZE})",
        "minecraft:particle_initial_spin": {"rotation": "math.random(0, 360)", "rotation_rate": "math.random(-480, 480)"},
        "minecraft:particle_motion_dynamic": {"linear_acceleration": [0, -24, 0], "linear_drag_coefficient": 0.35, "rotation_drag_coefficient": 0.6},
        "minecraft:particle_motion_collision": {"collision_radius": 0.1, "coefficient_of_restitution": 0.28, "collision_drag": 5},
        "minecraft:particle_appearance_lighting": {},
        **board([f"(0.09 + v.particle_random_3 * 0.14) * math.sqrt({SIZE})"] * 2, variant(64, 64, 32, 32, 2, 2)),
        "minecraft:particle_appearance_tinting": {"color": ["0.5 + v.particle_random_1 * 0.16", "0.46 + v.particle_random_1 * 0.14",
                                                            "0.41 + v.particle_random_1 * 0.12", f"{AGE} < 0.85 ? 1 : 0"]}})
    effect("billow", "billow", "particles_blend", {
        "minecraft:emitter_rate_instant": {"num_particles": f"math.clamp({cnt(10)}, 2, 28)"},
        "minecraft:emitter_shape_disc": {"radius": f"0.7 * {SIZE}", "plane_normal": "y", "direction": "outwards"},
        "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(1.3, 2.3)"},
        "minecraft:particle_initial_speed": f"math.random(2.5, 6) * {SIZE}",
        "minecraft:particle_initial_spin": {"rotation": "math.random(0, 360)", "rotation_rate": "math.random(-30, 30)"},
        "minecraft:particle_motion_dynamic": {"linear_acceleration": [0, 0.7, 0], "linear_drag_coefficient": 2.4},
        "minecraft:particle_appearance_lighting": {},
        **board([f"(0.5 + {EASE} * 1.1) * {SIZE} * (0.75 + v.particle_random_3 * 0.5)"] * 2, variant(128, 128, 64, 64, 2, 2)),
        "minecraft:particle_appearance_tinting": {"color": [f"math.lerp(0.6, {DEEP[i]}, 0.3) * (0.92 + v.particle_random_1 * 0.16)" for i in range(3)]
                                                  + [f"0.78 * math.min(1, {AGE} * 6) * math.pow(1 - {AGE}, 1.25)"]}})
    effect("blaze", "flame", "particles_blend", {
        "minecraft:emitter_rate_instant": {"num_particles": f"math.clamp({cnt(14)}, 3, 40)"},
        "minecraft:emitter_shape_point": {"offset": [f"variable.dx * math.random(0, {length(0)})", f"variable.dy * math.random(0, {length(0)})",
                                                     f"variable.dz * math.random(0, {length(0)})"],
                                          "direction": ["variable.dx + math.random(-0.25, 0.25)", "variable.dy + math.random(-0.15, 0.3)",
                                                        "variable.dz + math.random(-0.25, 0.25)"]},
        "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(0.45, 0.8)"},
        "minecraft:particle_initial_speed": "variable.speed * math.random(0.7, 1.3)",
        "minecraft:particle_initial_spin": {"rotation": "math.random(-18, 18)", "rotation_rate": "math.random(-30, 30)"},
        "minecraft:particle_motion_dynamic": {"linear_acceleration": [0, 3.2, 0], "linear_drag_coefficient": 2.0},
        **board([f"(0.6 + {AGE} * 1.5) * {SIZE} * (0.8 + v.particle_random_2 * 0.4)"] * 2,
                {"texture_width": 512, "texture_height": 64, "flipbook": {"base_UV": [0, 0], "size_UV": [64, 64], "step_UV": [64, 0],
                                                                          "frames_per_second": 12, "max_frame": 8,
                                                                          "stretch_to_lifetime": True, "loop": False}}),
        "minecraft:particle_appearance_tinting": {"color": [f"math.lerp(1, 0.55, math.pow({AGE}, 1.5))"] * 3
                                                  + [f"math.min(1, {AGE} * 10) * (1 - math.pow({AGE}, 3))"]}})
    effect("gather", "streak", "particles_add", {
        "minecraft:emitter_rate_steady": {"spawn_rate": f"{cnt(32)} * 2.5", "max_particles": cnt(32)},
        "minecraft:emitter_lifetime_once": {"active_time": span(0.8)},
        "minecraft:emitter_shape_point": {},
        "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(0.35, 0.5)"},
        "minecraft:particle_initial_speed": 0,
        "minecraft:particle_motion_parametric": {"relative_position": [f"{n} * {GR} * math.pow(1 - {AGE}, 1.6)" for n in (GX, GY, GZ)]},
        **bill([f"(0.12 + 0.6 * (1 - {AGE})) * math.sqrt({SIZE})", f"0.05 * math.sqrt({SIZE})"], 32, 32, "lookat_direction",
               {"direction": {"mode": "custom", "custom_direction": [GX, GY, GZ]}}),
        "minecraft:particle_appearance_tinting": {"color": [f"math.lerp({COL[i]}, 1, {AGE})" for i in range(3)]
                                                  + [f"math.min(1, {AGE} * 5) * (0.6 + 0.4 * {AGE})"]}})
    effect("cinders", "streak", "particles_add", {
        "minecraft:emitter_rate_instant": {"num_particles": f"math.clamp({cnt(16)}, 4, 40)"},
        "minecraft:emitter_shape_sphere": {"radius": f"0.25 * {SIZE}", "direction": "outwards"},
        "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(0.6, 1.3)"},
        "minecraft:particle_initial_speed": f"math.random(5, 11) * math.sqrt({SIZE})",
        "minecraft:particle_motion_dynamic": {"linear_acceleration": [0, -16, 0], "linear_drag_coefficient": 1.2},
        "minecraft:particle_motion_collision": {"collision_radius": 0.05, "coefficient_of_restitution": 0.45, "collision_drag": 2},
        **bill([f"0.16 * math.sqrt({SIZE})", "0.025"], 32, 32, "lookat_direction",
               {"direction": {"mode": "derive_from_velocity", "min_speed_threshold": 0.05}}),
        **themed(f"1 - {AGE}", hot=0.25, deep=0.6)})
    effect("fists", "fist", "particles_blend", {
        "minecraft:emitter_rate_instant": {"num_particles": f"math.clamp({cnt(5)}, 1, 16)"},
        "minecraft:emitter_shape_point": {"offset": [f"variable.d{a} * math.random(0.25, 1) * {length(3)} + math.random(-{s}, {s}) * {SIZE}"
                                                     for a, s in (("x", 0.45), ("y", 0.35), ("z", 0.45))], "direction": DIR},
        "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(0.16, 0.3)"},
        "minecraft:particle_initial_speed": "math.random(3, 7)",
        "minecraft:particle_motion_dynamic": {"linear_drag_coefficient": 4},
        "minecraft:particle_initial_spin": {"rotation": "math.random(-25, 25)"},
        **bill([f"(0.5 + {AGE} * 0.25) * {SIZE}"] * 2, 64, 64),
        "minecraft:particle_appearance_tinting": {"color": [*COL, f"math.min(1, {AGE} * 12) * (1 - {AGE} * {AGE})"]}})
    effect("rush", "streak", "particles_add", {
        "minecraft:emitter_rate_instant": {"num_particles": f"math.clamp({cnt(10)}, 2, 30)"},
        "minecraft:emitter_shape_point": {"offset": [f"variable.d{a} * math.random(0, 1) * {length(3)} + math.random(-{s}, {s}) * {SIZE}"
                                                     for a, s in (("x", 0.7), ("y", 0.55), ("z", 0.7))], "direction": DIR},
        "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(0.12, 0.24)"},
        "minecraft:particle_initial_speed": "math.random(14, 26)",
        "minecraft:particle_motion_dynamic": {"linear_drag_coefficient": 3},
        **bill([f"(0.5 + v.particle_random_3 * 0.7) * {SIZE}", f"0.035 * math.sqrt({SIZE})"], 32, 32, "lookat_direction", CUSTOM),
        **themed(f"math.min(1, {AGE} * 10) * (1 - {AGE})", hot=0.3)})
    effect("pillar", "pillar", "particles_add", {
        "minecraft:emitter_rate_instant": {"num_particles": 1}, "minecraft:emitter_shape_point": {"offset": [0, f"{tall(14)} * 0.5", 0]},
        "minecraft:particle_initial_speed": 0, "minecraft:particle_motion_dynamic": {},
        "minecraft:particle_lifetime_expression": {"max_lifetime": life(1.0)},
        **bill([f"1.4 * {SIZE} * math.min(1, {AGE} * 9) * math.pow(1 - {AGE}, 0.6) * (0.9 + 0.1 * math.sin(v.particle_age * 1500))", f"{tall(14)} * 0.5"],
               64, 256, "lookat_y"),
        **themed(f"math.pow(1 - {AGE}, 0.5)", hot=0.5, deep=0.7)})
    effect("halo", "wave", "particles_add", {
        "minecraft:emitter_rate_steady": {"spawn_rate": 6, "max_particles": 6},
        "minecraft:emitter_lifetime_once": {"active_time": span(1.0)},
        "minecraft:emitter_shape_point": {},
        "minecraft:particle_lifetime_expression": {"max_lifetime": 0.8},
        "minecraft:particle_initial_speed": 0,
        "minecraft:particle_motion_parametric": {"relative_position": [0, f"{AGE} * {tall(2.4)}", 0]},
        **bill([f"(1.4 - {AGE} * 0.5) * {SIZE}"] * 2, 256, 256, "emitter_transform_xz"),
        **themed(f"math.min(1, {AGE} * 6) * (1 - {AGE})", hot=0.4)})
    effect("spiral", "streak", "particles_add", {
        "minecraft:emitter_rate_steady": {"spawn_rate": 40, "max_particles": 36},
        "minecraft:emitter_lifetime_once": {"active_time": span(1.0)},
        "minecraft:emitter_shape_point": {},
        "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(0.5, 0.75)"},
        "minecraft:particle_initial_speed": 0,
        "minecraft:particle_motion_parametric": {"relative_position": [
            f"math.cos({SPIN}) * {SIZE} * (1.1 - {AGE} * 0.4)",
            f"{AGE} * {tall(2.6)} * (0.6 + v.particle_random_2 * 0.6)",
            f"math.sin({SPIN}) * {SIZE} * (1.1 - {AGE} * 0.4)"]},
        **bill(["0.45 + v.particle_random_3 * 0.3", "0.045"], 32, 32, "lookat_direction",
               {"direction": {"mode": "custom", "custom_direction": [f"-math.sin({SPIN})", "0.35", f"math.cos({SPIN})"]}}),
        **themed(f"math.min(1, {AGE} * 6) * (1 - {AGE})", hot=0.4)})


def haki_particles():
    tint = {"minecraft:particle_appearance_tinting": {"color": [1, 1, 1, f"math.pow(1 - {AGE}, 0.5) * {FLICKER}"]}}
    reach = f"(0.6 + v.particle_random_3 * 0.4) * 2.4 * {SIZE}"
    effect("hakiarcs", "hakiarcs", "particles_blend", {
        "minecraft:emitter_rate_steady": {"spawn_rate": f"{cnt(8)} * 12", "max_particles": cnt(8)},
        "minecraft:emitter_lifetime_once": {"active_time": span(0.4)},
        "minecraft:emitter_shape_point": {},
        "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(0.12, 0.26)"},
        "minecraft:particle_initial_speed": 0,
        "minecraft:particle_motion_parametric": {"relative_position": [f"{NX} * {reach}", f"{NY} * {reach}", f"{NZ} * {reach}"]},
        **board([reach, f"{reach} * 0.25"], variant(256, 256, 256, 64, 1, 4), "lookat_direction",
                {"direction": {"mode": "custom", "custom_direction": [NX, NY, NZ]}}), **tint})
    effect("gloom", "billow", "particles_blend", {
        "minecraft:emitter_rate_steady": {"spawn_rate": f"{cnt(16)} * 4", "max_particles": f"math.clamp({cnt(16)}, 2, 36)"},
        "minecraft:emitter_lifetime_once": {"active_time": span(0.5)},
        "minecraft:emitter_shape_disc": {"radius": f"2.2 * {SIZE}", "offset": [0, f"0.85 * {SIZE}", 0], "plane_normal": "y", "direction": "outwards"},
        "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(1.0, 1.9)"},
        "minecraft:particle_initial_speed": f"math.random(0.2, 1.2) * {SIZE}",
        "minecraft:particle_initial_spin": {"rotation": "math.random(0, 360)", "rotation_rate": "math.random(-40, 40)"},
        "minecraft:particle_motion_dynamic": {"linear_acceleration": [0, 0.9, 0], "linear_drag_coefficient": 0.8},
        **board([f"(0.5 + {EASE} * 0.7) * {SIZE} * (0.7 + v.particle_random_3 * 0.6)"] * 2, variant(128, 128, 64, 64, 2, 2)),
        "minecraft:particle_appearance_tinting": {"color": [f"math.lerp({DEEP[i]} * 0.55, 0.04, v.particle_random_1)" for i in range(3)]
                                                  + [f"0.62 * math.min(1, {AGE} * 5) * math.pow(1 - {AGE}, 1.2)"]}})
    plain = lambda a: {"minecraft:particle_appearance_tinting": {"color": [1, 1, 1, a]}}
    effect("hakicrack", "hakicrack", "particles_blend", {
        **ONE, "minecraft:particle_lifetime_expression": {"max_lifetime": life(2.6)},
        "minecraft:particle_initial_spin": {"rotation": "variable.spin"},
        **bill([f"2.8 * {SIZE} * (0.6 + 0.4 * math.min(1, {AGE} * 14))"] * 2, 512, 512, "emitter_transform_xz"),
        **plain(f"math.min(1, {AGE} * 20) * math.pow(1 - {AGE}, 0.7) * (0.92 + 0.08 * math.sin(v.particle_age * 1100))")})
    effect("hakiring", "hakiring", "particles_blend", {
        **ONE, "minecraft:particle_lifetime_expression": {"max_lifetime": life(0.7)},
        **bill([f"(0.4 + {EASE} * 3.8) * {SIZE}"] * 2, 512, 512, "emitter_transform_xz"), **plain(f"math.pow(1 - {AGE}, 1.1)")})
    effect("hakiswirl", "vortex", "particles_blend", {
        **ONE, "minecraft:particle_lifetime_expression": {"max_lifetime": life(0.9)},
        "minecraft:particle_initial_spin": {"rotation": "math.random(0, 360)", "rotation_rate": -620},
        **bill([f"(0.9 + {EASE} * 1.9) * {SIZE}"] * 2, 256, 256, "emitter_transform_xz"),
        "minecraft:particle_appearance_tinting": {"color": [0.82, 0.03, 0.06, f"0.9 * math.min(1, {AGE} * 7) * math.pow(1 - {AGE}, 1.1)"]}})
    effect("motes", "bloom", "particles_add", {
        "minecraft:emitter_rate_steady": {"spawn_rate": f"{cnt(24)} * 2.5", "max_particles": f"math.clamp({cnt(24)}, 4, 60)"},
        "minecraft:emitter_lifetime_once": {"active_time": span(0.8)},
        "minecraft:emitter_shape_disc": {"radius": f"2.6 * {SIZE}", "plane_normal": "y", "direction": ["math.random(-0.3, 0.3)", 1, "math.random(-0.3, 0.3)"]},
        "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(0.8, 1.7)"},
        "minecraft:particle_initial_speed": f"math.random(1.2, 4.2) * math.sqrt({SIZE})",
        "minecraft:particle_motion_dynamic": {"linear_acceleration": ["math.random(-2, 2)", 1.6, "math.random(-2, 2)"], "linear_drag_coefficient": 0.6},
        **bill([f"(0.05 + v.particle_random_3 * 0.1) * math.sqrt({SIZE}) * (1 - {AGE} * 0.6)"] * 2, 128, 128),
        **themed(f"math.min(1, {AGE} * 8) * (1 - {AGE})", hot=0.35)})
    effect("pebbles", "rubble", "particles_alpha", {
        "minecraft:emitter_rate_steady": {"spawn_rate": f"{cnt(18)} * 3", "max_particles": f"math.clamp({cnt(18)}, 4, 44)"},
        "minecraft:emitter_lifetime_once": {"active_time": span(0.6)},
        "minecraft:emitter_shape_disc": {"radius": f"2.8 * {SIZE}", "plane_normal": "y", "direction": [0, 1, 0]},
        "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(1.2, 2.0)"},
        "minecraft:particle_initial_speed": 0,
        "minecraft:particle_initial_spin": {"rotation": "math.random(0, 360)", "rotation_rate": "math.random(-200, 200)"},
        "minecraft:particle_motion_dynamic": {"linear_acceleration": [0, f"{AGE} < 0.6 ? 3.4 : -26", 0], "linear_drag_coefficient": 0.5},
        "minecraft:particle_motion_collision": {"collision_radius": 0.05, "coefficient_of_restitution": 0.2, "collision_drag": 4},
        "minecraft:particle_appearance_lighting": {},
        **board([f"(0.05 + v.particle_random_3 * 0.12) * math.sqrt({SIZE})"] * 2, variant(64, 64, 32, 32, 2, 2)),
        "minecraft:particle_appearance_tinting": {"color": ["0.42 + v.particle_random_1 * 0.16", "0.36 + v.particle_random_1 * 0.14",
                                                            "0.36 + v.particle_random_1 * 0.12", f"{AGE} < 0.92 ? 1 : 0"]}})


def quake_particles():
    plain = lambda a: {"minecraft:particle_appearance_tinting": {"color": [1, 1, 1, a]}}
    flip = "math.abs(math.cos(v.particle_age * (420 + v.particle_random_1 * 700) + v.particle_random_2 * 360))"
    chip = f"(0.07 + v.particle_random_3 * 0.17) * math.sqrt({SIZE})"
    effect("glassbits", "glassbits", "particles_blend", {
        "minecraft:emitter_rate_instant": {"num_particles": f"math.clamp({cnt(18)}, 4, 48)"},
        "minecraft:emitter_shape_sphere": {"radius": f"0.7 * {SIZE}", "direction": "outwards"},
        "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(0.8, 1.6)"},
        "minecraft:particle_initial_speed": f"math.random(3, 10) * math.sqrt({SIZE})",
        "minecraft:particle_initial_spin": {"rotation": "math.random(0, 360)", "rotation_rate": "math.random(-420, 420)"},
        "minecraft:particle_motion_dynamic": {"linear_acceleration": [0, -13, 0], "linear_drag_coefficient": 1.0},
        "minecraft:particle_motion_collision": {"collision_radius": 0.05, "coefficient_of_restitution": 0.3, "collision_drag": 5},
        **board([f"{chip} * (0.15 + 0.85 * {flip})", chip], variant(256, 256, 64, 64, 4, 4)),
        **plain(f"math.min(1, (1 - {AGE}) * 3)")})
    effect("crackflash", "crackflash", "particles_blend", {
        **ONE, "minecraft:particle_lifetime_expression": {"max_lifetime": life(0.34)},
        "minecraft:particle_initial_spin": {"rotation": "math.random(0, 360)"},
        **bill([f"(0.5 + math.min(1, {AGE} * 5) * 0.7) * {SIZE}"] * 2, 256, 256), **plain(f"math.pow(1 - {AGE}, 0.6)")})
    effect("quakering", "ripples", "particles_blend", {
        "minecraft:emitter_rate_instant": {"num_particles": 1}, "minecraft:emitter_shape_point": {"direction": DIR},
        "minecraft:particle_lifetime_expression": {"max_lifetime": life(0.5)},
        "minecraft:particle_initial_speed": "variable.speed",
        "minecraft:particle_motion_dynamic": {"linear_drag_coefficient": 2.5},
        **bill([f"(0.3 + {EASE} * 2.0) * {SIZE}"] * 2, 256, 256, "direction_z", CUSTOM), **plain(f"math.pow(1 - {AGE}, 1.2)")})
    effect("quakewave", "ripples", "particles_blend", {
        **ONE, "minecraft:particle_lifetime_expression": {"max_lifetime": life(0.8)},
        **bill([f"(0.4 + {EASE} * 3.6) * {SIZE}"] * 2, 256, 256, "emitter_transform_xz"), **plain(f"math.pow(1 - {AGE}, 1.1)")})
    effect("quakecrack", "quakecrack", "particles_blend", {
        **ONE, "minecraft:particle_lifetime_expression": {"max_lifetime": life(2.8)},
        "minecraft:particle_initial_spin": {"rotation": "variable.spin"},
        **bill([f"2.8 * {SIZE} * (0.6 + 0.4 * math.min(1, {AGE} * 14))"] * 2, 512, 512, "emitter_transform_xz"),
        **plain(f"math.min(1, {AGE} * 20) * math.pow(1 - {AGE}, 0.7) * (0.9 + 0.1 * math.sin(v.particle_age * 1500))")})
    effect("seaspray", "mist", "particles_blend", {
        "minecraft:emitter_rate_steady": {"spawn_rate": f"{cnt(16)} * 5", "max_particles": f"math.clamp({cnt(16)}, 2, 40)"},
        "minecraft:emitter_lifetime_once": {"active_time": span(0.4)},
        "minecraft:emitter_shape_box": {"half_dimensions": ["variable.hx", 0.4, "variable.hz"], "direction": ["math.random(-0.35, 0.35)", 1, "math.random(-0.35, 0.35)"]},
        "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(0.7, 1.4)"},
        "minecraft:particle_initial_speed": f"math.random(3, 9) * math.sqrt({SIZE})",
        "minecraft:particle_initial_spin": {"rotation": "math.random(0, 360)", "rotation_rate": "math.random(-60, 60)"},
        "minecraft:particle_motion_dynamic": {"linear_acceleration": [0, -9, 0], "linear_drag_coefficient": 0.9},
        **board([f"(0.35 + {EASE} * 0.8) * {SIZE} * (0.7 + v.particle_random_3 * 0.6)"] * 2, variant(128, 128, 64, 64, 2, 2)),
        "minecraft:particle_appearance_tinting": {"color": [1, 1, 1, f"0.85 * math.min(1, {AGE} * 8) * math.pow(1 - {AGE}, 1.1)"]}})
    effect("droplets", "droplets", "particles_blend", {
        "minecraft:emitter_rate_steady": {"spawn_rate": f"{cnt(22)} * 5", "max_particles": f"math.clamp({cnt(22)}, 4, 60)"},
        "minecraft:emitter_lifetime_once": {"active_time": span(0.35)},
        "minecraft:emitter_shape_box": {"half_dimensions": ["variable.hx", 0.4, "variable.hz"], "direction": ["math.random(-0.6, 0.6)", 1, "math.random(-0.6, 0.6)"]},
        "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(0.8, 1.5)"},
        "minecraft:particle_initial_speed": f"math.random(5, 13) * math.sqrt({SIZE})",
        "minecraft:particle_motion_dynamic": {"linear_acceleration": [0, -18, 0], "linear_drag_coefficient": 0.5},
        "minecraft:particle_motion_collision": {"collision_radius": 0.04, "expire_on_contact": True},
        **bill([f"(0.05 + v.particle_random_3 * 0.11) * math.sqrt({SIZE})"] * 2, 32, 32), **plain(f"math.min(1, (1 - {AGE}) * 4)")})


def quake_texture():
    save(QA.chips(256, 70), TEX / "glassbits.png")
    save(QA.star(256, 15), TEX / "crackflash.png")
    save(QA.ripples(256, 3), TEX / "ripples.png")
    save(QA.rent(512, 21), TEX / "quakecrack.png")
    save(QA.drops(32, 1), TEX / "droplets.png")
    save(QA.mist(64, 90), TEX / "mist.png")


def haki_texture():
    img = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
    for k in range(4):
        img.paste(HA.strip(256, 64, 900 + k, 5.2, 7, 0.05, 90, halo=7.0, rim=1.1), (0, k * 64))
    save(img, TEX / "hakiarcs.png")
    save(HA.shatter(512, 33), TEX / "hakicrack.png")
    save(HA.ring(512, 12), TEX / "hakiring.png")


THEMES = {
    "azure": {"c": (0.45, 0.82, 1.0), "d": (0.12, 0.38, 0.95)},
    "storm": {"c": (0.74, 0.86, 1.0), "d": (0.42, 0.45, 1.0)},
    "flame": {"c": (1.0, 0.62, 0.2), "d": (0.8, 0.16, 0.04)},
    "rose": {"c": (1.0, 0.56, 0.74), "d": (0.82, 0.18, 0.42), "calm": True},
    "earth": {"c": (0.95, 0.82, 0.58), "d": (0.45, 0.36, 0.26), "calm": True},
    "rubber": {"c": (1.0, 0.9, 0.78), "d": (0.95, 0.45, 0.32), "skin": (1.0, 0.86, 0.72), "calm": True},
    "haki": {"c": (1.0, 0.18, 0.15), "d": (0.42, 0.02, 0.06), "skin": (0.4, 0.21, 0.27), "dark": True},
    "sun": {"c": (0.96, 0.93, 1.0), "d": (0.72, 0.6, 1.0), "skin": (1.0, 0.94, 0.9)},
    "gold": {"c": (1.0, 0.83, 0.32), "d": (0.92, 0.5, 0.08)},
    "light": {"c": (1.0, 0.96, 0.6), "d": (1.0, 0.74, 0.2)},
    "blade": {"c": (0.9, 0.96, 1.0), "d": (0.3, 0.52, 0.92)},
    "quake": {"c": (0.92, 0.97, 1.0), "d": (0.42, 0.62, 0.84), "calm": True},
}

G, B, C, D, P, U = "g", "b", "c", "d", "p", "u"
PRESETS = {
    "hit": [("flare", C, 0.55, {}, 1), ("arcs", C, 0.5, {"count": 4, "time": 0.2}, 0), ("cinders", C, 0.6, {"count": 8}, 0),
            ("burstring", C, 0.5, {}, 0)],
    "punch": [("airring", D, 1.0, {"speed": 8}, 1), ("airring", D, 0.6, {"speed": 16, "life": 0.3}, 0), ("flare", C, 0.6, {}, 0),
              ("burstring", C, 0.5, {}, 0), ("cinders", C, 0.5, {"count": 8}, 0), ("arcs", C, 0.5, {"count": 4, "spread": 30, "time": 0.2}, 0)],
    "impact": [("flare", C, 1.2, {}, 1), ("rays", C, 0.9, {}, 1), ("arcs", C, 1.0, {"count": 8}, 0), ("burstring", C, 1.0, {}, 0),
               ("cinders", C, 1.0, {"count": 14}, 0), ("scorch", G, 0.9, {}, 0), ("crack", G, 0.9, {}, 0), ("scar", G, 0.9, {}, 0),
               ("blastwave", G, 1.0, {}, 0), ("rubble", G, 0.8, {"count": 14}, 0), ("billow", G, 0.6, {"count": 6}, 0)],
    "slam": [("crack", G, 1.5, {}, 1), ("scar", G, 1.5, {}, 1), ("blastwave", G, 1.6, {}, 1), ("scorch", G, 1.5, {}, 0), ("dustwave", G, 1.4, {}, 0),
             ("flare", U, 0.9, {}, 0), ("rubble", G, 1.3, {"count": 18}, 0), ("billow", G, 1.1, {"count": 12}, 0),
             ("arcs", U, 0.8, {"count": 6, "spread": 25}, 0)],
    "cataclysm": [("flare", C, 2.2, {"life": 0.5}, 1), ("rays", C, 2.0, {}, 1), ("crack", G, 2.6, {}, 1), ("scar", G, 2.6, {}, 1),
                  ("scorch", G, 2.6, {}, 0),
                  ("blastwave", G, 3.0, {}, 1), ("vortex", C, 1.4, {}, 0), ("arcs", C, 2.0, {"count": 14}, 0), ("burstring", C, 2.2, {}, 0),
                  ("cinders", C, 2.0, {"count": 30}, 0), ("dustwave", G, 2.6, {}, 0), ("rubble", G, 2.0, {"count": 28}, 0),
                  ("billow", G, 2.0, {"count": 18}, 0)],
    "charge": [("gather", C, 1.0, {}, 1), ("vortex", C, 1.0, {"life": 0.8}, 0), ("flare", C, 0.5, {"life": 0.8}, 0),
               ("arcs", C, 0.4, {"count": 4, "time": 0.8}, 0)],
    "strike": [("skybolt", B, 1.0, {"height": 24, "count": 2}, 1), ("flare", U, 1.4, {}, 1), ("crack", G, 1.3, {}, 1), ("scar", G, 1.3, {}, 0),
               ("scorch", G, 1.3, {}, 0),
               ("blastwave", G, 1.4, {}, 0), ("arcs", U, 1.0, {"count": 8, "spread": 20}, 0), ("rubble", G, 0.9, {"count": 10}, 0),
               ("billow", G, 0.8, {"count": 8}, 0)],
    "beam": [("flare", C, 0.8, {}, 1), ("airring", P, 1.1, {"speed": 0, "n": 4}, 0), ("arcs", P, 0.7, {"count": 5, "spread": 25, "n": 3}, 0)],
    "transform": [("halo", C, 1.0, {}, 1), ("pillar", B, 1.0, {"height": 10, "life": 1.1}, 1), ("flare", C, 1.6, {}, 1),
                  ("spiral", C, 1.0, {"time": 1.2}, 0), ("rays", C, 1.6, {}, 0), ("blastwave", G, 2.0, {}, 0), ("crack", G, 1.2, {}, 0),
                  ("scar", G, 1.2, {}, 0), ("arcs", C, 1.2, {"count": 10, "time": 0.6}, 0), ("burstring", C, 1.6, {}, 0)],
    "storm": [("vortexflat", G, 2.0, {"life": 1.4}, 1), ("vortex", C, 1.3, {"life": 1.2}, 1), ("arcs", C, 1.3, {"count": 10, "time": 0.8}, 0),
              ("spiral", C, 1.6, {"time": 1.2}, 0), ("billow", G, 1.0, {"count": 10}, 0)],
    "fists": [("fists", D, 1.0, {"count": 6}, 1), ("rush", D, 1.0, {"count": 10}, 0)],
    "dust": [("billow", G, 0.7, {"count": 5}, 1), ("rubble", G, 0.5, {"count": 4}, 0)],
    "sweep": [("blastwave", G, 1.4, {}, 1), ("vortexflat", G, 1.2, {"life": 0.5}, 0), ("dustwave", G, 1.4, {}, 0),
              ("billow", G, 0.9, {"count": 8}, 0), ("rubble", G, 0.8, {"count": 8}, 0), ("burstring", C, 1.2, {}, 0)],
    "roar": [("airring", P, 1.4, {"speed": 4, "n": 3}, 1), ("burstring", C, 1.4, {}, 0), ("rays", C, 1.2, {}, 0),
             ("dustwave", G, 1.6, {}, 0), ("billow", G, 1.0, {"count": 8}, 0)],
    "flash": [("flare", C, 3.2, {"life": 0.6}, 1), ("rays", C, 3.0, {"life": 0.8}, 1), ("burstring", C, 2.6, {}, 0), ("vortex", C, 1.0, {}, 0)],
    "blaze": [("blaze", D, 1.0, {"count": 18, "speed": 14}, 1), ("flare", C, 0.5, {}, 0), ("cinders", C, 0.8, {"count": 10}, 0)],
}
PRESETS.update({
    "hakihit": [("flare", C, 0.7, {}, 1), ("hakiarcs", C, 0.8, {"count": 7, "time": 0.25}, 1), ("cinders", C, 0.7, {"count": 10}, 0)],
    "hakicharge": [("gather", C, 1.6, {"count": 26}, 1), ("hakiarcs", C, 0.8, {"count": 9, "time": 0.6}, 1), ("gloom", G, 1.0, {"count": 14}, 0),
                   ("motes", G, 1.0, {"count": 26}, 0), ("pebbles", G, 1.0, {"count": 18}, 0), ("hakiswirl", G, 1.6, {"life": 0.9}, 0)],
    "hakiburst": [("flare", C, 3.2, {"life": 0.4}, 1), ("rays", C, 3.0, {"life": 0.6}, 1), ("hakiarcs", C, 3.0, {"count": 18, "time": 0.7}, 1),
                  ("hakicrack", G, 3.2, {"life": 3.8}, 1), ("scorch", G, 3.2, {"life": 3.0}, 0), ("hakiring", G, 4.6, {"life": 0.9}, 1),
                  ("dustwave", G, 4.4, {"life": 1.2}, 0), ("cinders", C, 2.4, {"count": 36}, 0), ("motes", G, 3.0, {"count": 44, "time": 1.4}, 0),
                  ("pebbles", G, 2.6, {"count": 40, "time": 0.8}, 0), ("gloom", G, 2.6, {"count": 16}, 0)],
    "hakibolt": [("flare", U, 1.7, {}, 1), ("hakiarcs", U, 1.3, {"count": 9, "spread": 28, "time": 0.35}, 1), ("hakicrack", G, 1.5, {}, 1),
                 ("scorch", G, 1.6, {}, 0), ("hakiring", G, 1.7, {}, 0), ("rubble", G, 1.0, {"count": 12}, 0), ("billow", G, 1.0, {"count": 6}, 0)],
    "hakiwake": [("hakicrack", G, 1.15, {"life": 2.0}, 1), ("hakiarcs", C, 1.2, {"count": 5, "time": 0.2}, 1), ("billow", G, 0.9, {"count": 5}, 0),
                 ("rubble", G, 0.9, {"count": 7}, 0), ("cinders", C, 1.0, {"count": 8}, 0)],
    "hakiend": [("flare", C, 2.8, {"life": 0.55}, 1), ("rays", C, 2.6, {}, 1), ("hakiarcs", C, 2.6, {"count": 18, "time": 0.6}, 1), ("hakicrack", G, 3.0, {"life": 3.4}, 1),
                ("scorch", G, 2.9, {}, 0), ("hakiring", G, 3.4, {}, 1), ("cinders", C, 2.4, {"count": 36}, 0), ("dustwave", G, 3.0, {}, 0),
                ("rubble", G, 2.2, {"count": 28}, 0), ("billow", G, 2.2, {"count": 18}, 0)],
})
PRESETS.update({
    "quakehit": [("flare", C, 0.7, {}, 1), ("crackflash", C, 1.1, {}, 1), ("glassbits", C, 0.6, {"count": 12}, 0), ("burstring", C, 0.6, {}, 0)],
    "quakecharge": [("gather", C, 1.5, {"count": 26}, 1), ("glassbits", C, 0.3, {"count": 8}, 0), ("dustwave", G, 0.8, {}, 0), ("pebbles", G, 0.9, {"count": 18}, 0)],
    "quakepunch": [("flare", C, 1.3, {}, 1), ("quakering", D, 1.6, {"speed": 9}, 1), ("quakering", D, 1.0, {"speed": 18, "life": 0.4}, 0), ("quakering", D, 2.2, {"speed": 4, "life": 0.6}, 0),
                   ("rush", D, 1.2, {"count": 16}, 0), ("glassbits", C, 1.0, {"count": 26}, 1), ("burstring", C, 1.0, {}, 0)],
    "quakeburst": [("flare", C, 2.6, {"life": 0.4}, 1), ("rays", C, 2.2, {"life": 0.5}, 1), ("crackflash", C, 3.0, {"life": 0.4}, 1), ("glassbits", C, 2.0, {"count": 44}, 1),
                   ("burstring", C, 2.4, {}, 0), ("quakecrack", G, 2.2, {"life": 3.4}, 1), ("scorch", G, 2.2, {}, 0), ("quakewave", G, 2.6, {}, 1),
                   ("dustwave", G, 2.8, {}, 0), ("rubble", G, 1.8, {"count": 26}, 0), ("billow", G, 1.8, {"count": 16}, 0)],
    "quakeslam": [("flare", U, 1.8, {}, 1), ("quakecrack", G, 2.4, {"life": 3.8}, 1), ("scorch", G, 2.4, {"life": 3.2}, 0), ("quakewave", G, 3.0, {"life": 0.9}, 1),
                  ("quakewave", G, 1.8, {"life": 1.3}, 0), ("dustwave", G, 3.4, {"life": 1.2}, 0), ("rubble", G, 2.0, {"count": 30}, 1), ("billow", G, 2.0, {"count": 20}, 0),
                  ("pebbles", G, 2.4, {"count": 34, "time": 0.8}, 0), ("glassbits", U, 1.2, {"count": 20}, 0)],
    "quakewake": [("quakecrack", G, 1.1, {"life": 2.0}, 1), ("billow", G, 1.0, {"count": 6}, 0), ("rubble", G, 1.0, {"count": 10}, 0), ("dustwave", G, 1.2, {}, 0)],
    "quakesplash": [("seaspray", B, 1.7, {"count": 26, "hx": 2.2, "hz": 2.2}, 1), ("droplets", B, 1.5, {"count": 40, "hx": 1.8, "hz": 1.8}, 0), ("quakewave", G, 1.5, {}, 0)],
    "quakefoam": [("seaspray", C, 1.2, {"count": 9, "hx": 1.6, "hz": 1.6}, 1), ("droplets", C, 1.0, {"count": 14, "hx": 1.6, "hz": 1.6}, 0)],
})
DARK = {"arcs": "darkarcs", "blastwave": "darkwave"}
CALM = ["arcs", "darkarcs", "skybolt"]
LIFT = {"scorch": 0.02, "scar": 0.03, "crack": 0.05, "vortexflat": 0.06, "darkwave": 0.06, "blastwave": 0.07, "dustwave": 0.08, "hakiswirl": 0.06, "hakicrack": 0.05, "hakiring": 0.07, "quakecrack": 0.05, "quakewave": 0.07}
HEAVY = ["flare", "rays", "arcs", "darkarcs", "skybolt", "crack", "scar", "scorch", "vortex", "vortexflat", "blastwave", "darkwave", "dustwave", "airring",
         "burstring", "rubble", "billow", "blaze", "gather", "cinders", "fists", "rush", "pillar", "halo", "spiral", "hakiarcs", "gloom", "motes", "pebbles", "hakicrack", "hakiring", "hakiswirl",
         "glassbits", "crackflash", "quakering", "quakewave", "quakecrack", "seaspray", "droplets"]


def reads(pid):
    text = (OUT / f"{pid}.particle.json").read_text()
    return sorted(set(re.findall(r"\bvariable\.([a-z_0-9]+)", text)))


def data():
    out = {"THEMES": {k: {kk: list(vv) if isinstance(vv, tuple) else vv for kk, vv in v.items()} for k, v in THEMES.items()},
           "PRESETS": {k: [list(x) for x in v] for k, v in PRESETS.items()},
           "DARK": DARK, "CALM": CALM, "LIFT": LIFT, "READS": {p: reads(p) for p in HEAVY}}
    (BP / "scripts" / "vfx_data.js").write_text("".join(f"export const {k} = {json.dumps(v, separators=(',', ':'))};\n" for k, v in out.items()))


def main():
    textures()
    haki_texture()
    quake_texture()
    particles()
    haki_particles()
    quake_particles()
    data()
    print("heavy effects written")


if __name__ == "__main__":
    main()
