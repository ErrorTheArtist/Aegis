#!/usr/bin/env python3
import math
import random

from PIL import Image

import idle_kit as IK
import kizaru_idle as KZ
from tp_kit import BP, ENTITY_FORMAT, RP, Atlas, Geo, fixed_flip, jitter, mirror, mix, save, shade, smooth, wjson

ID = "truepiece:kizaru"
GEO = "geometry.truepiece.kizaru"
TEX = "textures/entity/truepiece/kizaru"
RC_MAIN = "controller.render.truepiece.kizaru"
RC_GLOW = "controller.render.truepiece.kizaru_glow"
LOOT = "loot_tables/entities/kizaru.json"
TILE = 64
DENS = 4
COAT_DENS = 3
GLOW_DENS = 2
SCALE = 1.3
HP = 600
SPEED = 0.3
BOX = (0.7, 2.25)

SKIN = {"base": (176, 116, 76), "light": (204, 146, 104), "dark": (136, 86, 54), "deep": (94, 56, 34)}
HAIR = {"base": (30, 28, 34), "light": (74, 72, 88), "dark": (13, 12, 16)}
SUIT = {"base": (248, 206, 46), "light": (255, 234, 122), "stripe": (220, 150, 28), "deep": (168, 102, 14)}
SHIRT = {"base": (30, 118, 108), "light": (62, 152, 140), "dark": (16, 78, 72)}
TIE = {"base": (136, 78, 176), "light": (180, 124, 214), "dark": (90, 46, 128)}
COAT = {"base": (245, 247, 251), "shade": (208, 215, 230), "deep": (160, 170, 194)}
LINING = {"base": (190, 202, 222), "light": (220, 228, 242), "dark": (146, 158, 184)}
CUFF_GOLD = {"base": (238, 190, 44), "light": (255, 226, 110), "dark": (190, 134, 20)}
INK = (36, 46, 100)
BRASS = {"base": (198, 148, 64), "light": (242, 208, 130), "dark": (126, 86, 30)}
SHOE = {"base": (240, 240, 236), "shade": (200, 202, 204), "sole": (98, 96, 98), "gold": (232, 186, 52)}
LENS = {"base": (22, 20, 28), "rim": (8, 8, 10), "glint": (210, 214, 232), "sheen": (70, 60, 96)}
GLOW = {"core": (255, 252, 228), "light": (255, 240, 164), "base": (255, 214, 74), "dark": (242, 162, 26)}

HIP = 15.0
NECK = 28.0
SHOULDER = (5.2, 26.0)
ELBOW = (6.1, 20.6)
WRIST = (6.1, 15.35)
LEG_X = 1.95
FRONT = -3.6
SKULL = ((-3.75, 28.1, FRONT), (7.5, 8.2, 7.4))
FRAME = (-4.3, 36.6, 8.6)
FK = TILE / FRAME[2]
SINK = 0.15
JF = (-4.25, 28.0)
VB = 22.9
EDGE_X = -2.1
BUTTONS = [(x, y) for y in (22.3, 20.4, 18.5) for x in (-1.35, 1.35)]
HAND = (-6.1, 14.1, 0.0)
POCKET = {"arm": (6.0, 0, 15.0), "fore": (-20.0, 0, -42.0), "hand": 0.05}
BLADE = 20.0
ORB_C = (0.0, 18.0, 0.0)
ORB_R = (3.2, 6.2, 12.5)
SPARKS = 6
BROW = ((0.5, 2.75, 33.05, 33.55), 0.32, 7.0)
NOSE = [((-0.38, 0.38, 30.95, 32.95), 0.46), ((-0.7, 0.7, 30.25, 31.05), 0.72)]
CHEEK = ((1.45, 3.3, 30.45, 31.45), 0.22)
STACHE = ((-1.4, 1.4, 29.82, 30.22), 0.44)
LIPS = ((-0.98, 0.98, 29.22, 29.86), 0.3)
CHIN = ((-1.25, 1.25, 28.12, 29.26), 0.38)
LENS_BOX = ((0.3, 2.14, 31.78, 32.86), 0.62, 0.16)
EYE_C = (1.22, 32.32)
COAT_PIVOT = (0.0, 28.2, 0.6)
COAT_LOW = (0.0, 17.4, 0.6)
COAT_SLABS = [((-8.85, 17.25, 2.75), (17.7, 10.95, 0.5), "coat_sei", "coat"),
              ((-8.85, 6.6, 2.8), (17.7, 10.9, 0.5), "coat_gi", "coat_low"),
              ((-8.85, 2.4, 2.85), (17.7, 4.45, 0.5), "coat", "coat_low")]
WING = [((7.95, 17.25, -2.2), (0.85, 9.35, 5.3)), ((8.0, 3.2, -1.9), (0.85, 14.3, 5.0))]
WING_LOW = 17.4
GORE = [((-8.75, 17.25, 2.62), (3.4, 9.3, 0.5)), ((-8.8, 3.25, 2.66), (6.8, 14.2, 0.5))]
SLEEVE_PIVOT = (9.55, 26.3, 0.05)
SLEEVE = [((-10.45, 13.6, -1.65), (1.75, 11.8, 3.3), "coat", "coat_dk"),
          ((-10.3, 24.9, -1.5), (1.6, 1.95, 3.0), "coat", "coat_dk"),
          ((-10.65, 12.0, -1.85), (2.1, 1.75, 3.7), "cuff", "cuff_dk")]
CAPES = [((-4.5, 26.4, 0.4), (9.0, 2.0, 2.8), False), ((4.4, 26.35, 0.42), (4.5, 1.6, 2.76), True),
         ((3.9, 26.45, -2.5), (2.6, 1.9, 2.95), True), ((6.4, 26.4, -2.45), (2.5, 1.5, 2.9), True)]
WING_TILT = 8.5
LOW_TILT = 2.0
SLEEVE_TILT = 3.0
BILLOW = (21, 8)
FLOAT = (12, 7)
OPEN = 45
SOFT = 0.16
HINGE = (8.4, 2.95)
BIG = 2
GLYPH = 9.3
KANJI = {
    "coat_sei": (1.05, 0.054, [
        ((0.10, 0.08), (0.90, 0.08)), ((0.50, 0.08), (0.50, 0.92)), ((0.50, 0.47), (0.84, 0.47)),
        ((0.22, 0.40), (0.22, 0.92)), ((0.03, 0.92), (0.97, 0.92))]),
    "coat_gi": (0.75, 0.034, [
        ((0.30, 0.02), (0.38, 0.11)), ((0.70, 0.02), (0.62, 0.11)), ((0.14, 0.15), (0.86, 0.15)),
        ((0.20, 0.27), (0.80, 0.27)), ((0.05, 0.395), (0.95, 0.395)), ((0.50, 0.15), (0.50, 0.395)),
        ((0.40, 0.475), (0.10, 0.535)), ((0.03, 0.635), (0.97, 0.635)), ((0.28, 0.50), (0.28, 0.955)),
        ((0.28, 0.955), (0.17, 0.915)), ((0.04, 0.865), (0.47, 0.755)), ((0.55, 0.475), (0.63, 0.76)),
        ((0.63, 0.76), (0.90, 0.965)), ((0.90, 0.965), (0.955, 0.845)), ((0.90, 0.715), (0.55, 0.935)),
        ((0.74, 0.485), (0.84, 0.555))]),
}
NAME = "Admiral Kizaru"
LANG = [f"entity.truepiece:kizaru.name={NAME}", f"item.spawn_egg.entity.truepiece:kizaru.name={NAME}"]


def px_tile(fn):
    def p(t, rnd):
        px = t.load()
        n = t.size[0]
        for u in range(n):
            for v in range(n):
                c = fn(u, v, rnd)
                if c is None:
                    continue
                c = tuple(int(round(x)) for x in c)
                px[u, v] = c[:3] + ((c[3],) if len(c) > 3 else (255,))
    return p


def seg_d(x, y, a, b):
    ax, ay = a
    bx, by = b
    dx, dy = bx - ax, by - ay
    t = max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy or 1)))
    return math.hypot(x - ax - t * dx, y - ay - t * dy)


def stripe(u, off, period=7):
    s = (u + off) % period
    if s < 2:
        return SUIT["stripe"]
    if s == 2:
        return mix(SUIT["stripe"], SUIT["base"], 0.5)
    if s == period - 1:
        return SUIT["light"]
    return SUIT["base"]


def paint_suit(seed, k=1.0):
    off = random.Random(seed).randint(0, 6)
    return px_tile(lambda u, v, rnd: jitter(shade(stripe(u, off), k), rnd, 0.03))


def jacket_xy(u, v):
    return JF[0] + (u + 0.5) / DENS, JF[1] - (v + 0.5) / DENS


def v_half(y):
    return 1.55 * max(0.0, min(1.0, (y - VB) / (NECK - VB)))


def lapel_w(y):
    return 1.25 + 0.45 * max(0.0, min(1.0, (y - VB) / (NECK - VB)))


def edge_x(y):
    if y >= VB:
        return None
    x = EDGE_X * smooth((VB - y) / 0.9)
    return x - 0.6 * smooth((13.6 - y) / 1.0)


def paint_jacket_front():
    def fn(u, v, rnd):
        x, y = jacket_xy(u, v)
        ax = abs(x)
        hw = v_half(y)
        if y > VB and ax < hw:
            if ax < 0.45:
                return jitter(TIE["base"], rnd, 0.03)
            k = 0.82 if ax > hw - 0.25 else 1.0
            return jitter(shade(SHIRT["base"], k), rnd, 0.03)
        c = stripe(u, 3)
        k = 1.0 - 0.12 * smooth((ax - 2.8) / 1.3)
        lw = lapel_w(y)
        if y > VB - 0.3 and hw <= ax < hw + lw:
            notch = 25.85 < y < 26.35 and ax > hw + lw - 0.5
            if notch:
                return jitter(shade(SUIT["deep"], 0.85), rnd, 0.03)
            if ax - hw < 0.22:
                return jitter(SUIT["deep"], rnd, 0.03)
            if hw + lw - ax < 0.2:
                return jitter(shade(SUIT["deep"], 0.9), rnd, 0.03)
            k *= 1.05 if ax - hw < 0.7 else 0.96
        e = edge_x(y)
        if e is not None:
            if abs(x - e) < 0.13:
                return jitter(SUIT["deep"], rnd, 0.03)
            if e - 0.35 < x < e:
                k *= 0.86
        for bx, by in BUTTONS:
            if math.hypot(x - bx, (y - by + 0.28) * 1.3) < 0.55:
                k *= 0.8
        if ax > 1.6 and ax < 3.75 and abs(y - 17.4) < 0.12:
            return jitter(SUIT["deep"], rnd, 0.03)
        if ax > 1.6 and ax < 3.75 and 16.75 < y < 17.0:
            k *= 0.84
        if 1.7 < x < 3.3 and abs(y - 24.6) < 0.11:
            return jitter(SUIT["deep"], rnd, 0.03)
        if y < 12.85:
            k *= 0.85
        return jitter(shade(c, k), rnd, 0.03)
    return px_tile(fn)


def paint_flat(pal, key="base", amt=0.04, k=1.0):
    return px_tile(lambda u, v, rnd: jitter(shade(pal[key], k), rnd, amt))


def paint_skin(key="base"):
    def fn(u, v, rnd):
        n = 0.5 + 0.5 * math.sin(u * 0.7 + v * 0.45) * math.sin(v * 0.6 - u * 0.2)
        return jitter(mix(SKIN[key], SKIN["light" if key == "base" else "base"], 0.08 * n), rnd, 0.025)
    return px_tile(fn)


def face_xy(u, v):
    return FRAME[0] + (u + 0.5) / FK, FRAME[1] - (v + 0.5) / FK


def hairline(x):
    ax = abs(x)
    h = 35.15 + 0.3 * smooth(ax / 2.6) - 0.42 * math.exp(-(x / 0.55) ** 2)
    if ax > 3.05:
        h -= (ax - 3.05) / 0.7 * 1.6
    return h


def hair_col(x, y, rnd, k=1.0):
    w = 0.5 + 0.5 * math.sin(x * 5.3 + math.sin(y * 3.1) * 1.4)
    return jitter(shade(mix(HAIR["dark"], HAIR["light"], 0.12 + 0.3 * w * w), k), rnd, 0.05)


def paint_face():
    def fn(u, v, rnd):
        x, y = face_xy(u, v)
        ax = abs(x)
        if y > hairline(x):
            return hair_col(x, y, rnd)
        if ax > 3.25 and 31.2 < y:
            t = smooth((y - 31.2) / 0.6)
            return mix(jitter(shade(SKIN["base"], 0.82), rnd, 0.04), hair_col(x, y, rnd), t)
        k = 1.0 - 0.2 * smooth((ax - 1.3) / 2.4) - 0.12 * smooth((29.4 - y) / 1.2)
        c = mix(SKIN["light"], SKIN["base"], smooth((ax - 0.3) / 1.6))
        if 2.0 < ax and 30.4 < y < 31.4:
            c = mix(c, SKIN["light"], 0.25)
        bx = ax - 0.5
        if 0 <= bx <= 2.25:
            by = 33.3 + 0.13 * math.sin(math.pi * bx / 2.25) - 0.12 * bx / 2.25
            if abs(y - by) < 0.17:
                return jitter(HAIR["dark"], rnd, 0.05)
            if by - 0.45 < y < by - 0.17:
                k *= 0.9
        if math.hypot((ax - EYE_C[0]) / 1.05, (y - EYE_C[1]) / 0.66) < 1.0:
            return jitter(mix(SKIN["deep"], HAIR["dark"], 0.5), rnd, 0.04)
        if 0.36 < ax < 0.58 and 30.95 < y < 32.8:
            k *= 0.86
        if math.hypot((ax - 0.38) / 0.2, (y - 30.38) / 0.1) < 1.0:
            return jitter(SKIN["deep"], rnd, 0.04)
        if ax < 1.45:
            sy = 30.02 + 0.15 * (1 - (ax / 1.45) ** 2)
            if abs(y - sy) < 0.16:
                return hair_col(x, y, rnd, 0.9)
        if ax < 0.95:
            my = 29.58 + 0.07 * (ax / 0.95) ** 2
            if abs(y - my) < 0.07:
                return jitter(SKIN["deep"], rnd, 0.04)
            if my - 0.32 < y < my - 0.07:
                c = mix(c, SKIN["light"], 0.2)
        if 28.1 <= y <= 29.2:
            r = 1 - ((29.2 - y) / 1.15) ** 2
            if r > 0 and ax < 0.95 * math.sqrt(r):
                edge = smooth((0.95 * math.sqrt(r) - ax) / 0.2)
                return mix(jitter(shade(c, k), rnd, 0.03), hair_col(x, y, rnd), 0.35 + 0.6 * edge)
        if ax < 0.22 and 29.12 < y < 29.36:
            return hair_col(x, y, rnd)
        if y < 29.0 and ax > 1.0 and rnd.random() < 0.18:
            k *= 0.88
        return jitter(shade(c, k), rnd, 0.025)
    return px_tile(fn)


def side_xy(u, v):
    return FRONT + (u + 0.5) / FK, FRAME[1] - (v + 0.5) / FK


def hair_side(z):
    if z < 0.9:
        return 33.75 - 0.15 * smooth((z + 3.6) / 1.2)
    return 33.6 - 3.8 * smooth((z - 0.9) / 2.9)


def paint_side():
    def fn(u, v, rnd):
        z, y = side_xy(u, v)
        if y > hair_side(z):
            return hair_col(y, z, rnd)
        if z < FRONT + 0.95 and y > 31.2:
            t = smooth((y - 31.2) / 0.6) * smooth((FRONT + 0.95 - z) / 0.25)
            return mix(jitter(shade(SKIN["base"], 0.84), rnd, 0.04), hair_col(y, z, rnd), t)
        k = 0.86 - 0.08 * smooth((29.4 - y) / 1.2)
        if -0.45 < z < 1.2 and 30.3 < y < 32.7:
            k *= 0.88
        return jitter(shade(SKIN["base"], k), rnd, 0.03)
    return px_tile(fn)


def paint_hair(k=1.0, across=False):
    def fn(u, v, rnd):
        a, b = (v, u) if across else (u, v)
        w = 0.5 + 0.5 * math.sin(a * 1.3 + math.sin(b * 0.35) * 1.6)
        return jitter(shade(mix(HAIR["dark"], HAIR["light"], 0.1 + 0.32 * w * w), k), rnd, 0.05)
    return px_tile(fn)


def paint_lens():
    def fn(u, v, rnd):
        x, y = (u + 0.5) / 32 - 1, (v + 0.5) / 24 - 1
        r = math.hypot(x, y)
        if u >= 64 or v >= 48 or r > 1.0:
            return (0, 0, 0, 0)
        if r > 0.82:
            return LENS["rim"]
        c = mix(LENS["base"], LENS["sheen"], max(0.0, 0.5 - y * 0.6) * 0.5)
        if math.hypot(x + 0.38, y + 0.38) < 0.17:
            return LENS["glint"]
        return jitter(c, rnd, 0.03)
    return px_tile(fn)


def paint_coat(pal, seed, k=1.0, key="base", low="shade", fold=0.55):
    rr = random.Random(seed)
    folds = [(rr.uniform(0.08, 0.2), rr.uniform(0, 6.3)) for _ in range(3)]

    def fn(u, v, rnd):
        f = sum(math.sin(u * a + b) for a, b in folds) / 3 * 0.5 + 0.5
        return jitter(shade(mix(pal[key], pal[low], fold * f * f), k), rnd, 0.02)
    return px_tile(fn)


def paint_coat_back(a, name, at, seed):
    n = TILE * BIG
    x0, y0 = at
    if a.img.crop((x0, y0, x0 + n, y0 + n)).getbbox() or y0 < (len(a.slots) // (a.size // TILE) + 1) * TILE:
        raise ValueError("no room for " + name)
    t = Image.new("RGBA", (TILE, TILE), (0, 0, 0, 0))
    paint_coat(COAT, seed, fold=SOFT)(t, a.rnd)
    t = t.resize((n, n), Image.NEAREST)
    px = t.load()
    drop, th, glyph = KANJI[name]
    dens = back_dens(name)
    size = GLYPH * dens
    gx, gy = (n - size) / 2, drop * dens
    sub = (0.125, 0.375, 0.625, 0.875)
    for u in range(max(0, int(gx) - 1), min(n, int(gx + size) + 2)):
        for v in range(max(0, int(gy) - 1), min(n, int(gy + size) + 2)):
            hit = 0
            for i in sub:
                for j in sub:
                    x, y = (u + i - gx) / size, (v + j - gy) / size
                    hit += min(seg_d(x, y, p, q) for p, q in glyph) < th
            if hit:
                px[u, v] = tuple(int(round(c)) for c in mix(px[u, v][:3], INK, min(1.0, hit / 14))) + (255,)
    a.img.paste(t, at)
    return at


def back_dens(name):
    return TILE * BIG / next(s for _, s, tile, _ in COAT_SLABS if tile == name)[0]


def paint_lining(seed, k=1.0):
    base = paint_coat(LINING, seed, k, low="dark")

    def p(t, rnd):
        base(t, rnd)
    return p


def paint_brass(k=1.0):
    def fn(u, v, rnd):
        g = 0.5 + 0.5 * math.sin((u - v) * 0.4)
        return jitter(shade(mix(BRASS["dark"], BRASS["light"], 0.25 + 0.5 * g), k), rnd, 0.03)
    return px_tile(fn)


def paint_shoe():
    def fn(u, v, rnd):
        if v % 32 in (13, 14):
            return jitter(SHOE["gold"], rnd, 0.03)
        return jitter(mix(SHOE["base"], SHOE["shade"], 0.25 * (0.5 + 0.5 * math.sin(u * 0.3))), rnd, 0.02)
    return px_tile(fn)


def paint_aura(seed):
    rr = random.Random(seed)
    waves = [(rr.uniform(0.12, 0.3), rr.uniform(0.12, 0.3), rr.uniform(0, 6.3)) for _ in range(4)]
    sparks = {(rr.randrange(64), rr.randrange(64)) for _ in range(26)}

    def fn(u, v, rnd):
        k = sum(math.sin(u * a + v * b + c) for a, b, c in waves) / 4 * 0.5 + 0.5
        if (u, v) in sparks:
            return GLOW["core"] + (220,)
        return mix(GLOW["dark"], GLOW["light"], k) + (int(70 + 85 * k),)
    return px_tile(fn)


def paint_core(seed):
    rr = random.Random(seed)
    blobs = [(rr.uniform(0, 64), rr.uniform(0, 64), rr.uniform(5, 12)) for _ in range(8)]

    def fn(u, v, rnd):
        k = max(max(0.0, 1 - math.hypot(min(abs(u - x), 64 - abs(u - x)), min(abs(v - y), 64 - abs(v - y))) / r)
                for x, y, r in blobs)
        return mix(GLOW["light"], GLOW["core"], 0.6 * k) + (240,)
    return px_tile(fn)


def paint_plasma(seed):
    rr = random.Random(seed)
    waves = [(rr.uniform(0.1, 0.3), rr.uniform(0.1, 0.3), rr.uniform(0, 6.3)) for _ in range(3)]

    def fn(u, v, rnd):
        k = sum(math.sin(u * a + v * b + c) for a, b, c in waves) / 3 * 0.5 + 0.5
        return mix(GLOW["dark"], GLOW["base"], k) + (int(110 + 90 * k),)
    return px_tile(fn)


def paint_halo():
    def fn(u, v, rnd):
        r = math.hypot(u + 0.5 - 32, v + 0.5 - 32) / 32
        if r >= 1:
            return (0, 0, 0, 0)
        k = (1 - r) ** 1.7
        return mix(GLOW["dark"], GLOW["core"], min(1.0, k * 1.5)) + (int(230 * k),)
    return px_tile(fn)


def paint_sun():
    def fn(u, v, rnd):
        x, y = u + 0.5 - 32, v + 0.5 - 32
        r = math.hypot(x, y) / 32
        if r >= 1:
            return (0, 0, 0, 0)
        ray = 0.5 + 0.5 * math.cos(math.atan2(y, x) * 8)
        k = max((1 - r) ** 2.2 * 1.6, ray * (1 - r) ** 1.2 * 0.8)
        return mix(GLOW["dark"], GLOW["core"], min(1.0, k)) + (int(255 * min(1.0, k)),)
    return px_tile(fn)


def paint_blade(across="v"):
    def fn(u, v, rnd):
        t = abs((v if across == "v" else u) + 0.5 - 32) / 32
        k = 1.0 if t < 0.3 else max(0.0, 1 - (t - 0.3) / 0.7) ** 1.2
        return mix(GLOW["dark"], GLOW["core"], min(1.0, k * 1.25)) + (int(255 * (0.45 + 0.55 * k)),)
    return px_tile(fn)


def atlas():
    a = Atlas(512, TILE, 6060)
    a.swatch("suit", paint_suit(6061))
    a.swatch("suit_dk", paint_suit(6062, 0.8))
    a.swatch("jfront", paint_jacket_front())
    a.swatch("shirt", paint_flat(SHIRT))
    a.swatch("shirt_dk", paint_flat(SHIRT, "dark"))
    a.swatch("tie", paint_flat(TIE, amt=0.05))
    a.swatch("tie_dk", paint_flat(TIE, "dark"))
    a.swatch("skin", paint_skin())
    a.swatch("skin_dk", paint_skin("dark"))
    a.swatch("face", paint_face())
    a.swatch("side", paint_side())
    a.swatch("hair", paint_hair())
    a.swatch("hair_dk", paint_hair(0.7))
    a.swatch("hair_h", paint_hair(across=True))
    a.swatch("lens", paint_lens())
    a.swatch("rim", paint_flat(LENS, "rim", 0.02))
    a.swatch("coat", paint_coat(COAT, 6063))
    a.swatch("coat_dk", paint_coat(COAT, 6064, 0.9, "shade", "deep"))
    a.swatch("lining", paint_lining(6066))
    a.swatch("lining_dk", paint_lining(6067, 0.86))
    a.swatch("cuff", paint_coat(CUFF_GOLD, 6071, low="dark"))
    a.swatch("cuff_dk", paint_coat(CUFF_GOLD, 6072, 0.85, low="dark"))
    a.swatch("brass", paint_brass())
    a.swatch("brass_dk", paint_brass(0.72))
    a.swatch("shoe", paint_shoe())
    a.swatch("sole", paint_flat(SHOE, "sole", 0.03))
    a.swatch("g_aura", paint_aura(6068))
    a.swatch("g_core", paint_core(6069))
    a.swatch("g_plasma", paint_plasma(6070))
    a.swatch("g_halo", paint_halo())
    a.swatch("g_sun", paint_sun())
    a.swatch("g_blade", paint_blade())
    a.swatch("g_edge", paint_blade("u"))
    a.swatch("coat_back", paint_coat(COAT, 6073, fold=SOFT))
    for i, name in enumerate(KANJI):
        a.slots[name] = paint_coat_back(a, name, (TILE * BIG * i, TILE * 6), 6065 + i)
    return a


def F(side, top=None, bottom=None, north=None, south=None, skip=()):
    f = {k: side for k in ("north", "south", "east", "west")}
    f["up"] = top or side
    f["down"] = bottom or side
    if north:
        f["north"] = north
    if south:
        f["south"] = south
    for k in skip:
        f[k] = None
    return f


def box(g, bone, o, s, faces, dens=DENS, **kw):
    faces = {k: (g.atlas.fixed(*v) if isinstance(v, tuple) else v) for k, v in faces.items()}
    return g.box(bone, o, s, None, faces, dens=dens, **kw)


def side_of(sx, o, s):
    return o if sx < 0 else mirror(o, s)


def swap(f, sx):
    if sx < 0:
        return f
    f = dict(f)
    f["east"], f["west"] = f.get("west"), f.get("east")
    return f


def jwin(a, o, s):
    return a.fixed("jfront", (o[0] - JF[0]) * DENS, (JF[1] - o[1] - s[1]) * DENS, s[0] * DENS, s[1] * DENS)


def front_win(a, o, s, tile="face"):
    return a.fixed(tile, (o[0] - FRAME[0]) * FK, (FRAME[1] - o[1] - s[1]) * FK, s[0] * FK, s[1] * FK)


def relief(g, a, h, rect, d, faces):
    x0, x1, y0, y1 = rect
    o = (x0, y0, FRONT - d)
    s = (x1 - x0, y1 - y0, d + SINK)
    box(g, h, o, s, {"north": front_win(a, o, s), **faces})


def torso(g, a):
    o, s = (-4.1, HIP, -2.3), (8.2, NECK - HIP, 4.6)
    box(g, "body", o, s, {"north": jwin(a, o, s), "south": "suit", "east": "suit", "west": "suit", "up": "suit",
                          "down": "suit_dk"})
    o, s = (-4.25, 12.6, -2.45), (8.5, 2.65, 4.9)
    box(g, "body", o, s, {"north": jwin(a, o, s), "south": "suit", "east": "suit", "west": "suit", "up": "suit",
                          "down": "suit_dk"})
    box(g, "body", (-1.6, 26.6, -1.5), (3.2, 2.0, 3.0), F("skin_dk"))
    box(g, "body", (-2.45, 27.3, -2.25), (4.9, 1.1, 4.3), F("shirt", "shirt", "shirt_dk"))
    for sx in (-1, 1):
        o, s = (0.12, 26.45, -2.56), (1.3, 1.05, 0.28)
        o2 = side_of(-sx, o, s)
        box(g, "body", o2, s, F("shirt", "shirt", "shirt_dk"), rotation=(0, 0, 32 * sx),
            pivot=(0.12 * sx, 27.5, -2.42))
    box(g, "body", (-0.62, 25.95, -2.7), (1.24, 1.3, 0.4), F("tie", "tie", "tie_dk"))
    box(g, "body", (-0.5, VB, -2.6), (1.0, 3.1, 0.3), F("tie", "tie", "tie_dk"))
    for x, y in BUTTONS:
        box(g, "body", (x - 0.4, y - 0.4, -2.64), (0.8, 0.8, 0.36), F("brass", "brass", "brass_dk"))


def coat(g, a):
    for o, s, pair in CAPES:
        for sx in ((-1, 1) if pair else (-1,)):
            box(g, "body", side_of(-sx, o, s) if pair else o, s, F("coat", "coat", "lining"), dens=COAT_DENS)
    g.bone("coat", "body", COAT_PIVOT)
    g.bone("coat_low", "coat", COAT_LOW)
    for i, (o, s, tile, bone) in enumerate(COAT_SLABS):
        f = F("coat", "coat", "lining_dk", north="lining", south="coat_back")
        if tile in KANJI:
            f["south"] = (tile, 0, 0, TILE * BIG, s[1] * back_dens(tile))
        if i < len(COAT_SLABS) - 1:
            f["down"] = None
        f["up"] = ("coat", "lining", None)[i]
        box(g, bone, o, s, f, dens=COAT_DENS)
    for sx, name in ((-1, "coat_r"), (1, "coat_l")):
        g.bone(name, "coat", (8.2 * sx, 27.8, 0.6))
        g.bone(name + "2", name, (8.4 * sx, WING_LOW, 0.6))
        for (o, s), (go, gs), bone, y in zip(WING, GORE, (name, name + "2"), (27.8, WING_LOW)):
            top, inner = "lining" if bone.endswith("2") else "coat", "east" if sx < 0 else "west"
            f = F("coat", top, "lining_dk", north="lining", south="coat_back")
            f[inner] = "lining"
            box(g, bone, side_of(sx, go, gs), gs, f, dens=COAT_DENS)
            wing = bone.replace("coat", "wing")
            g.bone(wing, bone, (HINGE[0] * sx, y, HINGE[1]))
            f = swap(F("coat", top, "lining_dk"), sx)
            f[inner] = "lining"
            box(g, wing, side_of(sx, (-o[0] - s[0], o[1], o[2]), s), s, f, dens=COAT_DENS)
        sl = "sleeve_" + name[-1]
        g.bone(sl, name.replace("coat", "wing"), (SLEEVE_PIVOT[0] * sx, SLEEVE_PIVOT[1], SLEEVE_PIVOT[2]))
        for o, s, side, low in SLEEVE:
            box(g, sl, side_of(sx, o, s), s, F(side, side, low), dens=COAT_DENS)


def head(g, a):
    keep, a.pick = a.pick, random.Random(6080)
    h = g.bone("head", "body", (0, NECK, 0))
    o, s = SKULL
    sw, shh = s[2] * FK, s[1] * FK
    sv = (FRAME[1] - o[1] - s[1]) * FK
    box(g, h, o, s, {"north": front_win(a, o, s), "west": ("side", 0, sv, sw, shh),
                     "east": fixed_flip(a, "side", 0, sv, sw, shh), "south": "hair", "up": "hair", "down": "skin_dk"})
    (bx0, bx1, by0, by1), bd, tilt = BROW
    for sx in (-1, 1):
        ob = (bx0 if sx > 0 else -bx1, by0, FRONT - bd)
        sb = (bx1 - bx0, by1 - by0, bd + SINK)
        box(g, h, ob, sb, {"north": front_win(a, ob, sb), "up": "skin", "down": "skin_dk", "east": "skin",
                           "west": "skin"}, rotation=(0, 0, -tilt * sx), pivot=(ob[0] + sb[0] / 2, by0, FRONT))
    for rect, d in NOSE:
        relief(g, a, h, rect, d, {"up": "skin", "down": "skin_dk", "east": "skin_dk", "west": "skin_dk"})
    for sx in (-1, 1):
        (cx0, cx1, cy0, cy1), d = CHEEK
        relief(g, a, h, (cx0, cx1, cy0, cy1) if sx > 0 else (-cx1, -cx0, cy0, cy1), d,
               {"up": "skin", "down": "skin_dk", "east": "skin", "west": "skin"})
    relief(g, a, h, *STACHE, {"up": "hair", "down": "hair_dk", "east": "hair_dk", "west": "hair_dk"})
    for rect, d in (LIPS, CHIN):
        relief(g, a, h, rect, d, {"up": "skin", "down": "skin_dk", "east": "skin_dk", "west": "skin_dk"})
    (lx0, lx1, ly0, ly1), ld, lt = LENS_BOX
    lens = a.fixed("lens", 0, 0, 64, 48)
    for sx in (-1, 1):
        ol = (lx0 if sx > 0 else -lx1, ly0, FRONT - ld - lt)
        box(g, h, ol, (lx1 - lx0, ly1 - ly0, lt), {"north": lens, "south": lens})
        box(g, h, (lx1 if sx > 0 else -3.87, 32.28, FRONT - ld - lt), (3.87 - lx1, 0.16, 0.14), F("rim"))
        box(g, h, (3.75 if sx > 0 else -3.89, 32.28, FRONT - ld - lt), (0.14, 0.16, ld + lt + 3.9), F("rim"))
    box(g, h, (-lx0, 32.4, FRONT - ld - lt + 0.01), (2 * lx0, 0.16, 0.12), F("rim"))
    hair = dict(F("hair", "hair", "hair_dk"), east="hair_h", west="hair_h")
    box(g, h, (-3.9, 36.1, -3.55), (7.8, 0.6, 7.55), hair)
    box(g, h, (-3.45, 36.6, -3.2), (6.9, 0.32, 6.85), hair)
    box(g, h, (-3.95, 29.6, 3.6), (7.9, 6.75, 0.45), dict(hair, north=None))
    for sx in (-1, 1):
        o2, s2 = (3.72, 33.4, -2.9), (0.3, 2.95, 6.55)
        box(g, h, side_of(-sx, o2, s2) if sx < 0 else o2, s2, hair)
        o3, s3 = (3.7, 30.45, -0.25), (0.42, 2.0, 1.2)
        box(g, h, side_of(-sx, o3, s3) if sx < 0 else o3, s3, F("skin", "skin", "skin_dk"))
    a.pick = keep


def arm(g, sx, name):
    fore, hand = name[0] + "Fore", name[0] + "Hand"
    g.bone(name, "body", (SHOULDER[0] * sx, SHOULDER[1], 0))
    g.bone(fore, name, (ELBOW[0] * sx, ELBOW[1], 0))
    g.bone(hand, fore, (WRIST[0] * sx, WRIST[1], 0))
    parts = [(name, (-7.9, 19.9, -1.8), (3.6, 7.1, 3.6), F("suit", "suit", "suit_dk")),
             (fore, (-7.85, 16.3, -1.75), (3.5, 5.0, 3.5), F("suit", "suit", "suit_dk")),
             (fore, (-7.75, 15.25, -1.65), (3.3, 1.15, 3.3), F("shirt", "shirt", "shirt_dk")),
             (hand, (-7.6, 13.4, -1.5), (3.0, 1.95, 3.0), F("skin", "skin", "skin_dk"))]
    for bone, o, s, f in parts:
        box(g, bone, side_of(sx, o, s), s, f)


def leg(g, sx, name):
    g.bone(name, "root", (LEG_X * sx, HIP, 0))
    parts = [((-3.85, 2.9, -1.9), (3.8, 12.6, 3.8), F("suit", "suit", "suit_dk")),
             ((-3.9, 1.35, -2.0), (3.87, 1.8, 4.0), F("suit", "suit", "suit_dk")),
             ((-3.95, 0.0, -2.75), (3.91, 1.45, 4.7), F("shoe", "shoe", "sole")),
             ((-3.65, 0.02, -3.15), (3.4, 1.03, 0.45), F("shoe", "shoe", "sole"))]
    for o, s, f in parts:
        box(g, name, side_of(sx, o, s), s, f)


def blade(g):
    x, y, z = HAND
    g.bone("lt_blade", "rFore", HAND)
    box(g, "lt_blade", (x - 0.45, y - 0.45, -1.6), (0.9, 0.9, 3.2), F("g_core"), dens=GLOW_DENS)
    sun = ("g_sun", 0, 0, 64, 64)
    box(g, "lt_blade", (x - 2.4, y - 2.4, -1.95), (4.8, 4.8, 0.08), {"north": sun, "south": sun})
    side = ("g_blade", 0, 0, 64, 64)
    edge = ("g_edge", 0, 0, 64, 64)
    box(g, "lt_blade", (x - 0.5, y - 1.5, -2.0 - BLADE), (1.0, 3.0, BLADE),
        {"east": side, "west": fixed_flip(g.atlas, "g_blade", 0, 0, 64, 64), "up": edge, "down": edge,
         "north": ("g_core", 0, 0, 8, 8)})


def aura(g):
    parts = [("lt_aura_head", "head", (0, NECK, 0), (-4.25, 27.75, -4.4), (8.5, 9.6, 8.75)),
             ("lt_aura_body", "body", (0, NECK, 0), (-4.65, 12.2, -2.95), (9.3, 16.5, 5.9)),
             ("lt_aura_rarm", "rightArm", (-SHOULDER[0], SHOULDER[1], 0), (-8.35, 19.6, -2.25), (4.5, 8.1, 4.5)),
             ("lt_aura_larm", "leftArm", (SHOULDER[0], SHOULDER[1], 0), (3.85, 19.6, -2.25), (4.5, 8.1, 4.5)),
             ("lt_aura_rfore", "rFore", (-ELBOW[0], ELBOW[1], 0), (-8.3, 12.95, -2.2), (4.4, 8.75, 4.4)),
             ("lt_aura_lfore", "lFore", (ELBOW[0], ELBOW[1], 0), (3.9, 12.95, -2.2), (4.4, 8.75, 4.4)),
             ("lt_aura_rleg", "rightLeg", (-LEG_X, HIP, 0), (-4.3, -0.3, -3.5), (4.65, 16.1, 5.9)),
             ("lt_aura_lleg", "leftLeg", (LEG_X, HIP, 0), (-0.35, -0.3, -3.45), (4.65, 16.1, 5.8))]
    for name, parent, piv, o, s in parts:
        g.bone(name, parent, piv)
        box(g, name, o, s, F("g_aura"), dens=GLOW_DENS)


def sphere(g, bone, r, slabs, tile, c):
    cuts = [r * math.sin(math.radians(-90 + 180 * i / slabs)) for i in range(slabs + 1)]
    for y0, y1 in zip(cuts, cuts[1:]):
        yc = (y0 + y1) / 2
        rr = math.sqrt(max(0.3, r * r - yc * yc))
        n = rr * 0.42
        for j, (rot, wide) in enumerate(((None, True), (None, False), ((0, 45, 0), True), ((0, 45, 0), False))):
            e = 0.02 * j
            kw = {"rotation": rot, "pivot": (c[0], c[1] + yc, c[2])} if rot else {}
            o, s = ((-rr, y0 + e, -n), (2 * rr, y1 - y0 - 2 * e, 2 * n)) if wide else \
                ((-n, y0 + e, -rr), (2 * n, y1 - y0 - 2 * e, 2 * rr))
            g.box(bone, (o[0] + c[0], o[1] + c[1], o[2] + c[2]), s, tile, dens=1, **kw)


def orb(g):
    cx, cy, cz = ORB_C
    g.bone("lt_orb", "root", ORB_C)
    sphere(g, "lt_orb", ORB_R[0], 5, "g_core", ORB_C)
    sphere(g, "lt_orb", ORB_R[1], 7, "g_plasma", ORB_C)
    g.bone("lt_orb_halo", "lt_orb", ORB_C)
    halo = ("g_halo", 0, 0, 64, 64)
    r = ORB_R[2]
    box(g, "lt_orb_halo", (cx - r, cy - r, cz - 0.05), (2 * r, 2 * r, 0.1), {"north": halo, "south": halo})
    box(g, "lt_orb_halo", (cx - 0.05, cy - r, cz - r), (0.1, 2 * r, 2 * r), {"east": halo, "west": halo})
    box(g, "lt_orb_halo", (cx - r, cy - 0.05, cz - r), (2 * r, 0.1, 2 * r), {"up": halo, "down": halo})
    g.bone("lt_orb_spin", "lt_orb", ORB_C)
    sun = ("g_sun", 0, 0, 64, 64)
    for i in range(SPARKS):
        th = 2 * math.pi * i / SPARKS
        sx, sy, sz = cx + 8.4 * math.cos(th), cy + 2.0 * math.sin(3 * th), cz + 8.4 * math.sin(th)
        box(g, "lt_orb_spin", (sx - 1.4, sy - 1.4, sz - 0.05), (2.8, 2.8, 0.1), {"north": sun, "south": sun})
        box(g, "lt_orb_spin", (sx - 0.05, sy - 1.4, sz - 1.4), (0.1, 2.8, 2.8), {"east": sun, "west": sun})


def geometry(a):
    g = Geo(GEO, a, bounds=(4, 4), offset=(0, 1.6, 0))
    g.bone("root", None, (0, 0, 0))
    g.bone("waist", "root", (0, HIP, 0))
    g.bone("body", "waist", (0, NECK, 0))
    torso(g, a)
    coat(g, a)
    head(g, a)
    arm(g, -1, "rightArm")
    arm(g, 1, "leftArm")
    leg(g, -1, "rightLeg")
    leg(g, 1, "leftLeg")
    blade(g)
    aura(g)
    orb(g)
    return g


STEP = "math.cos(q.modified_distance_moved * 38.17)"
KICK = "math.sin(math.sqrt(math.clamp(v.attack_time ?? 0, 0, 1)) * 180)"


def animations():
    A = {}
    ax, ay, az = POCKET["arm"]
    fx_, fy, fz = POCKET["fore"]
    breathe = "math.sin(q.life_time * 70)"
    A["animation.truepiece.kizaru.stance"] = {"loop": True, "bones": {
        "rightArm": {"rotation": [f"({ax} + {breathe} * 1.2) * v.pr", ay, f"{az} * v.pr"]},
        "leftArm": {"rotation": [f"({ax} + {breathe} * 1.2) * v.pl", -ay, f"{-az} * v.pl"]},
        "rFore": {"rotation": [f"{fx_} * v.pr", fy, f"{fz} * v.pr"]},
        "lFore": {"rotation": [f"{fx_} * v.pl", -fy, f"{-fz} * v.pl"]},
        "rHand": {"scale": f"1 - {round(1 - POCKET['hand'], 3)} * v.pr"},
        "lHand": {"scale": f"1 - {round(1 - POCKET['hand'], 3)} * v.pl"},
        "body": {"rotation": [f"{breathe} * 0.6 * (1 - v.cast)", 0, 0]}}}
    A.update(KZ.animations())
    A["animation.truepiece.kizaru.walk"] = {"loop": True, "bones": {
        "rightLeg": {"rotation": [f"{STEP} * 34 * v.move", 0, 0]},
        "leftLeg": {"rotation": [f"-{STEP} * 34 * v.move", 0, 0]},
        "rightArm": {"rotation": [f"-{STEP} * 5 * v.move", 0, 0]},
        "leftArm": {"rotation": [f"{STEP} * 5 * v.move", 0, 0]},
        "body": {"rotation": [0, f"{STEP} * 4 * v.move", 0]}}}
    A["animation.truepiece.kizaru.look"] = {"loop": True, "bones": {
        "head": {"rotation": ["math.clamp(q.target_x_rotation, -60, 60)", "math.clamp(q.target_y_rotation, -70, 70)", 0]}}}
    A["animation.truepiece.kizaru.kick"] = {"loop": True, "bones": {
        "rightLeg": {"rotation": [f"-{KICK} * 100", 0, 0]},
        "leftLeg": {"rotation": [f"{KICK} * 8", 0, 0]},
        "body": {"rotation": [f"{KICK} * 12", 0, 0]},
        "root": {"position": [0, f"{KICK} * 1.2", 0]}}}
    sway = "math.sin(q.life_time * 70)"
    low = f"3 + math.max(math.max(v.move * 12, v.cast * {BILLOW[1]}), v.lit * {FLOAT[1]}) + math.sin(q.life_time * 70 - 50) * 2"
    wings = {}
    for side, k, at in (("r", 1, 0), ("l", -1, 40)):
        breeze = f"math.sin(q.life_time * 60 + {at})"
        wings["coat_" + side] = {"rotation": [0, 0, f"{k} * ({WING_TILT} + v.move * 2 + {breeze} * 1.2)"]}
        wings["coat_" + side + "2"] = {"rotation": [low, 0, f"{k} * ({LOW_TILT} + v.move * 2 + {breeze} * 1.5)"]}
        for part in ("", "2"):
            wings["wing_" + side + part] = {"rotation": [0, f"{k * OPEN} * math.max(v.cast, v.h{side})", 0]}
        wings["sleeve_" + side] = {"rotation": [f"v.move * 5 + math.sin(q.life_time * 80 + {at}) * 2", 0,
                                                f"{k} * ({SLEEVE_TILT} + v.move * 2)"]}
    A["animation.truepiece.kizaru.coat"] = {"loop": True, "bones": {
        "coat": {"rotation": [f"3 + math.max(math.max(v.move * 8, v.cast * {BILLOW[0]}), v.lit * {FLOAT[0]}) + {sway} * 1.2", 0, 0]},
        "coat_low": {"rotation": [low, 0, 0]}, **wings}}
    A["animation.truepiece.kizaru.light"] = {"loop": True, "bones": {
        **{f"lt_aura_{p}": {"scale": f"1 + math.sin(q.life_time * {420 + 37 * i} + {i * 60}) * 0.025"}
           for i, p in enumerate(("head", "body", "rarm", "larm", "rfore", "lfore", "rleg", "lleg"))},
        "lt_blade": {"scale": [1, "1 + math.sin(q.life_time * 1100) * 0.05", 1]},
        "lt_orb": {"scale": "1 + math.sin(q.life_time * 900) * 0.05"},
        "lt_orb_halo": {"rotation": ["q.life_time * 90", "q.life_time * 130", 0],
                        "scale": "1 + math.sin(q.life_time * 600) * 0.06"},
        "lt_orb_spin": {"rotation": [0, "q.life_time * 320", 0]}}}
    return {"format_version": "1.10.0", "animations": A}


LAYERS = ["stance", *KZ.LOOPS, "walk", "look", "kick", "coat", "light"]
IDLE_AC = "controller.animation.truepiece.kizaru_idle"
MODE = "q.property('truepiece:mode')"


def eased(name, to, pace):
    return f"v.{name} = math.lerp(v.{name} ?? 0, {to}, math.min(1, q.delta_time * {pace}));"


def pre_animation():
    calm = f"v.alert < 0.05 && v.move < 0.1 && v.cast < 0.05 && (v.attack_time ?? 0) <= 0 && {MODE} != 2 && (v.lit < 0.05 || v.lit > 0.95)"
    return ["v.is_first_person = 0.0;",
            eased("cast", "q.property('truepiece:cast') ? 1 : 0", 10),
            eased("move", "math.clamp(q.modified_move_speed * 2, 0, 1)", 6),
            "v.rest = 1 - v.move;",
            eased("alert", "q.property('truepiece:alert') ? 1 : 0", 5),
            eased("lit", f"{MODE} == 1 ? 1 : 0", 5),
            *IK.clock(calm),
            eased("hr", f"(v.alert > 0.5 || v.lit > 0.5 || {KZ.out_of_pocket('r')}) ? 1 : 0", 7),
            eased("hl", f"(v.lit > 0.5 || {KZ.out_of_pocket('l')}) ? 1 : 0", 7),
            "v.pr = (1 - v.cast) * (1 - v.hr);",
            "v.pl = (1 - v.cast) * (1 - v.hl);"]


def controllers():
    return {"format_version": "1.10.0", "animation_controllers": {IDLE_AC: IK.controller([("v.lit < 0.5 && ", KZ.HUMAN), ("v.lit > 0.5 && ", KZ.LIGHT)])}}


def client_entity():
    names = [*LAYERS, *KZ.GESTURES]
    return {"format_version": "1.10.0", "minecraft:client_entity": {"description": {
        "identifier": ID,
        "materials": {"default": "entity_alphatest", "glow": "entity_alphablend"},
        "textures": {"default": TEX},
        "geometry": {"default": GEO},
        "animations": {**{n: f"animation.truepiece.kizaru.{n}" for n in names}, "idles": IDLE_AC},
        "scripts": {"initialize": [IK.FIRST], "pre_animation": pre_animation(), "animate": [*LAYERS, "idles"]},
        "render_controllers": [RC_MAIN, RC_GLOW],
        "spawn_egg": {"base_color": "#F2C230", "overlay_color": "#F5F7FB"},
        "enable_attachables": False}}}


def render_controllers():
    mode = "q.property('truepiece:mode')"
    return {"format_version": "1.10.0", "render_controllers": {
        RC_MAIN: {"geometry": "Geometry.default", "materials": [{"*": "Material.default"}],
                  "textures": ["Texture.default"], "part_visibility": [{"*": f"{mode} != 2"}, {"lt_*": False}]},
        RC_GLOW: {"geometry": "Geometry.default", "materials": [{"*": "Material.glow"}], "textures": ["Texture.default"],
                  "ignore_lighting": True,
                  "part_visibility": [{"*": False}, {"lt_aura*": f"{mode} == 1"},
                                      {"lt_blade*": "q.property('truepiece:blade')"}, {"lt_orb*": f"{mode} == 2"}]}}}


def behavior():
    props = {"truepiece:mode": {"type": "int", "range": [0, 2], "default": 0, "client_sync": True},
             "truepiece:blade": {"type": "bool", "default": False, "client_sync": True},
             "truepiece:cast": {"type": "bool", "default": False, "client_sync": True},
             "truepiece:alert": {"type": "bool", "default": False, "client_sync": True},
             "truepiece:natural": {"type": "bool", "default": False}}
    comps = {
        "minecraft:type_family": {"family": ["kizaru", "admiral", "marine", "truepiece_boss", "monster", "mob"]},
        "minecraft:health": {"value": HP, "max": HP},
        "minecraft:boss": {"name": NAME, "hud_range": 48, "should_darken_sky": False},
        "minecraft:collision_box": {"width": BOX[0], "height": BOX[1]},
        "minecraft:scale": {"value": SCALE},
        "minecraft:movement": {"value": SPEED},
        "minecraft:movement.basic": {},
        "minecraft:navigation.walk": {"can_path_over_water": True, "avoid_water": True, "can_pass_doors": True},
        "minecraft:jump.static": {},
        "minecraft:physics": {},
        "minecraft:knockback_resistance": {"value": 0.7},
        "minecraft:follow_range": {"value": 48, "max": 48},
        "minecraft:attack": {"damage": 6},
        "minecraft:behavior.melee_box_attack": {"priority": 3, "track_target": True, "speed_multiplier": 1.15},
        "minecraft:behavior.hurt_by_target": {"priority": 1},
        "minecraft:behavior.nearest_attackable_target": {
            "priority": 2, "must_see": True, "within_radius": 24, "must_see_forget_duration": 8, "reselect_targets": True,
            "entity_types": [{"filters": {"test": "is_family", "subject": "other", "value": "player"}, "max_dist": 24}]},
        "minecraft:behavior.float": {"priority": 0},
        "minecraft:behavior.random_stroll": {"priority": 7, "speed_multiplier": 0.8},
        "minecraft:behavior.look_at_player": {"priority": 8, "look_distance": 12, "look_time": {"min": 2, "max": 4}},
        "minecraft:behavior.random_look_around": {"priority": 9},
        "minecraft:damage_sensor": {"triggers": [{"cause": c, "deals_damage": "no"} for c in ("fall", "lightning", "freezing")]},
        "minecraft:breathable": {"total_supply": 15, "suffocate_time": 0},
        "minecraft:hurt_on_condition": {"damage_conditions": [
            {"cause": "lava", "damage_per_tick": 4, "filters": {"test": "in_lava", "subject": "self", "operator": "==", "value": True}}]},
        "minecraft:despawn": {"filters": {"all_of": [{"test": "is_persistent", "value": False},
                                                     {"test": "distance_to_nearest_player", "operator": ">", "value": 64}]}},
        "minecraft:experience_reward": {"on_death": "q.last_hit_by_player ? 250 : 0"},
        "minecraft:loot": {"table": LOOT},
        "minecraft:nameable": {},
        "minecraft:is_hidden_when_invisible": {},
        "minecraft:conditional_bandwidth_optimization": {},
        "minecraft:pushable_by_block": {},
        "minecraft:pushable_by_entity": {},
    }
    return {"format_version": ENTITY_FORMAT, "minecraft:entity": {
        "description": {"identifier": ID, "is_spawnable": True, "is_summonable": True, "properties": props},
        "components": comps,
        "events": {"truepiece:natural": {"set_property": {"truepiece:natural": True}}}}}


def spawn_rule():
    return {"format_version": ENTITY_FORMAT, "minecraft:spawn_rules": {
        "description": {"identifier": ID, "population_control": "monster"},
        "conditions": [{
            "minecraft:spawns_on_surface": {},
            "minecraft:brightness_filter": {"min": 0, "max": 15, "adjust_for_weather": True},
            "minecraft:spawn_event": {"event": "truepiece:natural"},
            "minecraft:difficulty_filter": {"min": "easy", "max": "hard"},
            "minecraft:weight": {"default": 1},
            "minecraft:herd": {"min_size": 1, "max_size": 1},
            "minecraft:density_limit": {"surface": 1},
            "minecraft:biome_filter": [{"test": "has_biome_tag", "value": "monster"}] +
                                      [{"test": "has_biome_tag", "operator": "not", "value": t}
                                       for t in ("nether", "the_end", "ocean", "mooshroom_island")]}]}}


def loot():
    def pool(item, lo, hi, player=True):
        p = {"rolls": 1, "entries": [{"type": "item", "name": item, "weight": 1,
                                      "functions": [{"function": "set_count", "count": {"min": lo, "max": hi}}]}]}
        if player:
            p["conditions"] = [{"condition": "killed_by_player_or_pets"}]
        return p
    return {"pools": [pool("minecraft:emerald", 8, 16), pool("minecraft:gold_ingot", 4, 8), pool("minecraft:diamond", 1, 3),
                      pool("minecraft:golden_apple", 1, 2), pool("minecraft:glowstone_dust", 4, 10, False)]}


def main():
    a = atlas()
    g = geometry(a)
    save(a.img, RP / f"{TEX}.png")
    wjson(RP / "models" / "entity" / "kizaru.geo.json", g.json())
    wjson(RP / "animations" / "kizaru.animation.json", animations())
    wjson(RP / "animation_controllers" / "kizaru.animation_controllers.json", controllers())
    wjson(RP / "entity" / "kizaru.entity.json", client_entity())
    wjson(RP / "render_controllers" / "kizaru.render_controllers.json", render_controllers())
    wjson(BP / "entities" / "kizaru.json", behavior())
    wjson(BP / "spawn_rules" / "kizaru.json", spawn_rule())
    wjson(BP / LOOT, loot())
    print("kizaru written:", sum(len(b["cubes"]) for b in g.bones), "cubes")


if __name__ == "__main__":
    main()
