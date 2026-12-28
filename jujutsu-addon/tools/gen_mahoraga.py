#!/usr/bin/env python3
import math
import sys

import mahoraga_anims as MA
import mahoraga_entity as ME
from sculpt import BP, FORMAT, NS, RP, Blob, Model, both, clamp, dim, flipped, grain, mix, noise, surface, wjson

ID = f"{NS}:mahoraga"
GEO = f"geometry.{NS}.mahoraga"
TEX = f"textures/entity/{NS}/mahoraga"

SKIN = {"light": (248, 250, 254), "base": (234, 239, 246), "shade": (178, 189, 200), "deep": (138, 149, 161), "line": (86, 96, 108)}
CLOTH = {"light": (64, 86, 86), "base": (46, 64, 65), "shade": (35, 49, 51), "deep": (25, 36, 38), "line": (15, 22, 24)}
SASH = {"light": (220, 216, 220), "base": (198, 193, 198), "shade": (160, 155, 162), "deep": (126, 122, 130), "line": (90, 86, 95)}
WRAP = {"light": (112, 126, 122), "base": (86, 98, 96), "shade": (64, 74, 74), "deep": (47, 55, 56), "line": (34, 41, 42)}
GOLD = {"light": (250, 236, 142), "base": (224, 202, 86), "shade": (154, 128, 50), "deep": (112, 92, 40), "line": (76, 60, 28)}
FEATHER = {"light": (206, 213, 221), "base": (150, 160, 170), "shade": (106, 116, 127), "deep": (72, 80, 91), "line": (46, 52, 61)}
RING = {"light": (74, 76, 86), "base": (34, 35, 41), "shade": (20, 20, 25), "deep": (12, 12, 16), "line": (8, 8, 10)}
BUCKLE = {"light": (92, 104, 110), "base": (50, 60, 66), "shade": (34, 41, 46), "deep": (22, 27, 31), "line": (13, 16, 19)}
TOOTH = {"light": (250, 250, 246), "base": (228, 230, 228), "shade": (184, 190, 194), "line": (92, 98, 106)}
GUM = (118, 126, 136)
MAW = (30, 28, 36)
INK = (62, 66, 78)
NAIL = (36, 38, 46)

HIP = 36.0
SCALE = MA.SCALE
TALL = 1.13

SHOULDER = (10.4, 53.0, 0.0)
ELBOW = (11.8, 41.0, 0.3)
WRIST = (11.8, 28.5, 0.0)
LEG = (4.7, 34.5, 0.0)
KNEE = (5.0, 19.0, 0.0)
ANKLE = (5.0, 4.5, 0.6)
NECK = (0.0, 57.0, -1.2)
JAW = (0.0, 58.4, -2.6)
WHEEL = (0.0, 74.6, -0.8)


def near(blobs):
    cache = {}

    def f(p):
        k = tuple(int(math.floor(v / 2)) for v in p)
        if k not in cache:
            m = tuple(v * 2 + 1 for v in k)
            d = sorted(((b.at(m)[0], i) for i, b in enumerate(blobs)), key=lambda t: t[0])
            cache[k] = [blobs[i] for v, i in d if v < d[0][0] + 5.5][:9]
        return cache[k]
    return f


def tones(pal, t, k=1.0):
    c = pal["light"] if t > 0.66 else pal["base"] if t > 0.46 else pal["shade"] if t > 0.24 else pal["deep"]
    return dim(c, k)


def toon(blobs, pal, line=0.15, soft=0.75, rough=0.03, extra=None, bias=0.0):
    pick = near(blobs)

    def f(p, face, a, b):
        n, gap, who, other, q = surface(pick(p), p)
        k = 1 + (grain(p) - 0.5) * rough
        if face == "up":
            k *= 0.83 + 0.17 * clamp(n[1] * 1.15) ** 2
        elif face == "down":
            k *= 1.10
        if extra:
            c = extra(p, n, face)
            if c is not None:
                return dim(c, k)
        if gap < line:
            return dim(mix(pal["line"], pal["deep"], 0.25 + clamp(gap / line) * 0.6), k)
        t = 0.66 + 0.40 * n[1] + 0.12 * abs(n[2]) - 0.20 * abs(n[0]) + bias
        if gap < soft:
            t -= (soft - gap) / soft * 0.24
        t += (noise(p, 2.2, 3) - 0.5) * 0.06
        return tones(pal, t, k)
    return f


def plain(pal, c=None, rough=0.05, top=0.72, side=0.52, low=0.18):
    lift = {"up": top, "down": low}

    def f(p, face, a, b):
        return tones(pal, lift.get(face, side) + (noise(p, 1.2, 5) - 0.5) * 0.16, 1 + (grain(p) - 0.5) * rough)
    return f


def flat(c, rough=0.06):
    return lambda p, face, a, b: dim(c, 1 + (grain(p) - 0.5) * rough)


def round_paint(c, pal, r):
    def f(p, face, a, b):
        d = [p[i] - c[i] for i in range(3)]
        l = math.sqrt(sum(v * v for v in d)) or 1
        y = d[1] / l
        t = 0.56 + 0.60 * y
        return tones(pal, t, 1 + (grain(p) - 0.5) * 0.04)
    return f


TORSO = [
    Blob((0, 47.5, 0.3), (8.0, 10.0, 4.9), line=False, tag="ribs"),
    Blob((0, 40.0, 0.0), (6.7, 6.5, 4.3), line=False, tag="ribs"),
    Blob((0, 56.6, -0.7), (3.3, 4.6, 3.3), tag="neck"),
    *both([
        Blob((4.3, 50.2, -2.9), (4.9, 3.9, 3.2), (0, 0, -8), tag="pec"),
        Blob((5.0, 55.0, 0.9), (5.8, 2.3, 3.0), (0, 0, 16), tag="trap"),
        Blob((1.7, 56.6, -3.0), (0.85, 3.8, 1.0), (0, 0, 14), tag="cord"),
        Blob((8.0, 47.4, 1.4), (2.9, 7.4, 3.5), (0, 0, 10), tag="lat"),
        Blob((7.2, 46.4, -2.6), (1.9, 0.95, 1.7), (0, 0, 28), tag="ser0"),
        Blob((7.0, 44.4, -2.6), (1.9, 0.95, 1.7), (0, 0, 28), tag="ser1"),
        Blob((6.6, 42.4, -2.5), (1.8, 0.95, 1.7), (0, 0, 28), tag="ser2"),
        Blob((1.75, 45.4, -3.9), (1.75, 1.12, 1.35), tag="ab0"),
        Blob((1.75, 43.1, -3.8), (1.75, 1.12, 1.35), tag="ab1"),
        Blob((1.7, 40.8, -3.6), (1.7, 1.12, 1.35), tag="ab2"),
        Blob((1.6, 38.3, -3.3), (1.6, 1.3, 1.35), tag="ab3"),
        Blob((5.0, 40.2, -1.5), (2.2, 3.6, 2.9), (0, 0, 8), tag="obl"),
        Blob((1.6, 45.5, 3.4), (1.6, 9.5, 1.9), tag="spine"),
        Blob((5.2, 51.4, 3.3), (3.4, 3.4, 2.1), (0, 0, -18), tag="blade"),
        Blob((5.8, 46.6, 3.4), (2.6, 3.8, 1.8), (0, 0, 12), tag="back"),
    ]),
]
UPPER = [
    Blob((10.2, 52.2, -1.9), (3.0, 4.5, 2.6), (0, 0, 6), tag="d0"),
    Blob((12.1, 52.2, 0.2), (3.2, 5.1, 3.2), (0, 0, -4), tag="d1"),
    Blob((10.6, 52.1, 2.2), (3.0, 4.4, 2.5), tag="d2"),
    Blob((11.1, 45.9, -1.5), (2.7, 4.8, 2.4), tag="bi"),
    Blob((10.9, 46.2, 1.8), (2.4, 5.2, 2.3), tag="tri"),
    Blob((13.1, 46.5, 0.9), (1.9, 4.6, 2.3), tag="tri2"),
    Blob((12.9, 43.0, -0.8), (1.5, 3.0, 1.9), tag="bra"),
    Blob((11.8, 41.2, 0.8), (2.2, 2.0, 2.1), tag="elb", line=False),
]
FORE = [
    Blob((12.9, 38.0, -0.9), (2.2, 5.2, 2.1), tag="f0"),
    Blob((10.8, 37.6, -0.4), (2.1, 5.0, 2.2), tag="f1"),
    Blob((11.9, 37.2, 1.5), (2.2, 5.2, 1.9), tag="f2"),
    Blob((11.8, 32.4, 0.0), (1.9, 6.6, 1.9), tag="f3", line=False),
]
PALM = [
    Blob((11.9, 25.9, 0.1), (1.65, 3.7, 2.8), tag="p0"),
    Blob((11.3, 25.9, -2.0), (1.4, 2.4, 1.4), (20, 0, 0), tag="p1"),
]
UPPER, FORE = ([Blob((b.c[0] + 0.25, b.c[1], b.c[2]), (b.r[0] * k, b.r[1], b.r[2] * k), b.rot, b.tag, b.line) for b in l] for l, k in ((UPPER, 1.09), (FORE, 1.12)))
THIGH = [
    Blob((4.7, 30.0, 0.0), (4.9, 9.0, 5.0), tag="t0", line=False),
    Blob((5.7, 22.2, -0.2), (5.4, 6.9, 5.8), tag="t0", line=False),
    Blob((5.1, 16.7, 0.1), (3.7, 2.3, 4.0), tag="t1"),
    Blob((7.2, 26.0, -3.0), (2.6, 5.6, 2.4), (0, 0, 22), tag="t2"),
    Blob((3.2, 21.0, -3.6), (2.2, 5.2, 2.2), (0, 0, -20), tag="t3"),
    Blob((8.6, 21.0, 1.8), (2.6, 5.4, 3.0), (18, 0, 8), tag="t4"),
    Blob((4.6, 23.6, 3.6), (3.4, 5.6, 2.6), (0, 0, 14), tag="t5"),
]
SHIN = [
    Blob((5.2, 13.2, 1.1), (2.3, 5.4, 2.3), tag="s0"),
    Blob((4.0, 12.6, 0.9), (1.7, 4.8, 2.1), tag="s1"),
    Blob((4.9, 10.8, -0.8), (1.6, 7.0, 1.6), tag="s2"),
    Blob((5.0, 5.4, 0.7), (1.6, 3.4, 1.8), tag="s3", line=False),
]
FOOT = [
    Blob((4.9, 2.9, -0.4), (2.0, 2.6, 2.8), tag="a", line=False),
    Blob((5.0, 1.7, -3.0), (2.4, 2.1, 4.0), tag="a", line=False),
    Blob((5.0, 1.5, 1.7), (1.8, 1.8, 1.7), tag="heel"),
]
HIPS = [
    Blob((0, 34.6, 0.0), (8.1, 5.0, 5.0), tag="h", line=False),
    *both([Blob((4.6, 32.6, 0.1), (4.4, 4.2, 5.2), tag="h2", line=False)]),
]
BELT = [
    Blob((0, 39.6, 0.0), (7.4, 1.8, 5.0), (0, 0, 4), tag="b0"),
    Blob((0, 37.7, 0.0), (7.9, 1.8, 5.5), (0, 0, -6), tag="b1"),
    Blob((0, 35.8, 0.0), (8.2, 1.9, 5.8), (0, 0, 4), tag="b2"),
    Blob((0, 33.8, 0.0), (8.3, 1.8, 5.9), (0, 0, -4), tag="b3"),
    Blob((5.2, 36.8, -3.4), (3.6, 1.2, 2.7), (0, 0, 26), tag="b4"),
    Blob((-5.6, 36.2, -3.0), (3.0, 1.3, 2.6), (0, 0, -30), tag="b5"),
]
SKULL = [
    Blob((0, 62.3, -0.1), (4.15, 4.5, 6.0), (14, 0, 0), tag="core"),
    Blob((0, 61.4, -3.4), (3.1, 2.7, 3.0), tag="core"),
]
FAN = ((0, 60.0, -7.4), 24.0, 24.0)


def ridges(p, n, face):
    if p[1] < 60.4 or abs(p[0]) > 3.6 and p[1] < 61.2:
        return None
    (ox, oy, oz), lean, step = FAN
    c, k = math.cos(math.radians(lean)), math.sin(math.radians(lean))
    dy, dz = p[1] - oy, p[2] - oz
    u = dy * c - dz * k * 0.55
    r = math.hypot(p[0], u)
    a = math.degrees(math.atan2(p[0], u)) + 5 * math.sin(p[2] * 0.7 + p[0])
    off = (a / step + 0.5) - math.floor(a / step + 0.5)
    d = min(off, 1 - off) * math.radians(step) * r
    if r < 0.8:
        return None
    if d < 0.13:
        return mix(SKIN["deep"], SKIN["line"], clamp(0.75 - (p[2] + 2) * 0.09))
    if d < 0.45 and (off < 0.5) == (p[0] > 0):
        return SKIN["shade"]
    return None


FACE = [
    Blob((0, 60.9, -5.1), (1.05, 2.0, 1.8), tag="core"),
    Blob((0, 59.3, -3.7), (2.9, 1.5, 2.9), tag="lip"),
    *both([Blob((2.35, 60.6, -4.5), (1.4, 1.35, 1.6), tag="sock"), Blob((3.0, 58.4, -2.2), (1.3, 2.4, 2.3), tag="cheek")]),
]
CHIN = [
    Blob((0, 55.4, -4.0), (2.2, 1.2, 2.3), tag="chin"),
    *both([Blob((2.2, 56.3, -2.4), (1.1, 1.3, 2.8), tag="jaw")]),
]


def chest_mark(p, n, face):
    if face != "north" and face != "up" or p[2] > -2.5:
        return None
    x, y = abs(p[0]), p[1]
    line = 50.4 + 0.075 * x * x * 0.35
    for i, cx in enumerate((1.75, 3.35, 4.95, 6.5)):
        cy = 50.4 + 0.026 * cx * cx + (0.18 if i % 2 else -0.14)
        d = math.hypot(x - cx, (y - cy) * 1.08)
        if abs(d - 0.62) < 0.19:
            return INK
        if i in (1, 3) and abs(x - cx + 0.1) < 0.17 and -1.35 < y - cy < -0.55:
            return INK
    if x > 1.0 and x < 6.6 and abs(y - line) < 0.13 and not any(math.hypot(x - cx, y - line) < 0.62 for cx in (1.75, 3.35, 4.95, 6.5)):
        return INK
    if x < 1.15 and (abs(y - 50.75) < 0.16 or abs(y - 50.05) < 0.16):
        return INK
    if x < 0.42 and 47.7 < y < 50.1:
        return INK
    return None


def feathers(length, depth, seed, side, first, last):
    gap = 0.86

    def f(p, face, a, b):
        if face not in ("north", "south"):
            return None
        u = a if face == "north" else 1 - a
        if side < 0:
            u = 1 - u
        x = u * length
        h = (1 - b) * depth
        best = None
        for i in range(-1, int(length / gap) + 1):
            r = grain((i + 0.5, seed + 0.5, 0.5), 1.0, 7)
            top = depth * (0.66 + 0.34 * r) * (0.72 + 0.28 * math.sin(math.pi * clamp((i * gap + 0.6) / length)))
            if last:
                top *= clamp((length - i * gap - 0.3) / 3.4) ** 0.7
            if first:
                top *= 0.35 + 0.65 * clamp((i * gap + 0.6) / 2.6)
            if h > top or top < 0.3:
                continue
            c = i * gap + (0.55 + 0.25 * grain((i + 0.5, seed + 9.5, 0.5), 1.0, 7)) * h
            half = 0.72 * (1 - (h / top) ** 2.2) + 0.09
            if abs(x - c) <= half:
                best = ((x - c) / half, h / top)
        if best is None:
            return None
        s, t = best
        c = FEATHER["shade"] if t < 0.3 else FEATHER["base"] if t < 0.7 else FEATHER["light"]
        if s > 0.62:
            c = FEATHER["line"]
        elif s > 0.2:
            c = mix(c, FEATHER["deep"], 0.5)
        elif s < -0.5:
            c = mix(c, FEATHER["light"], 0.45)
        return dim(c, 0.97 + 0.06 * grain(p))
    return f


def wing(g, name, side, at, segs):
    x, y, z = side * at[0], at[1], at[2]
    parent = "head"
    start = 0.0
    for i, (length, thick, tip, lift, sweep, fringe) in enumerate(segs):
        bone = f"{name}{i}"
        x0 = x + side * start
        g.bone(bone, parent, (x0, y, z), (0, -side * sweep, -side * lift))
        cuts = 4
        for k in range(cuts):
            u0, u1 = length * k / cuts, length * (k + 1) / cuts + (0.12 if k < cuts - 1 else 0.0)
            t = thick + (tip - thick) * (k + 0.5) / cuts
            d = t * 0.92
            lo = x0 + side * u0 if side > 0 else x0 - u1
            g.box(bone, (lo, y - t / 2, z - d / 2), (u1 - u0, t, d), plain(SKIN, side=0.6))
        for j, (off, tilt, extra) in enumerate(((-0.14, 0, 0.0), (0.2, 14, 0.5), (0.34, -12, 0.9))):
            fl, fd = length + (0.9 if i == len(segs) - 1 else 0.3), fringe - extra
            lo = x0 if side > 0 else x0 - fl
            g.box(bone, (lo, y - 0.1, z + off - 0.03), (fl, fd, 0.06), feathers(fl, fd, 11 * i + 31 * j + int(at[1] * 7), side, i == 0, i == len(segs) - 1),
                  rot=(tilt, 0, 0), pivot=(x0, y, z + off), only=("north", "south"), dens=5, keep=True)
        if i == len(segs) - 1:
            lo = x0 + side * length if side > 0 else x0 - length - 0.9
            g.box(bone, (lo, y - tip * 0.32, z - tip * 0.3), (0.9, tip * 0.64, tip * 0.6), plain(SKIN, side=0.6))
        parent = bone
        start += length


def teeth(g, bone, top, high, upper):
    spots = []
    for i in range(3):
        spots.append((0.46 + i * 0.86, -6.05 + 0.10 * i * i, 0.0))
    for side in (-1, 1):
        for i, (x, z, _) in enumerate(spots):
            tall = high * (1.0 if i < 2 else 0.88)
            y = top - tall if upper else top
            g.box(bone, (side * x - 0.41, y, z - 0.05 * (i % 2)), (0.82, tall, 0.8), tooth_paint(upper), dens=8)
        for i in range(3):
            tall = high * (0.92 - 0.1 * i)
            y = top - tall if upper else top
            z = -5.05 + i * 0.86
            lo = 2.12 + 0.14 * i
            y += 0.03 * (i + 1) * (1 if upper else -1)
            g.box(bone, (lo if side > 0 else -lo - 0.7, y, z), (0.7, tall, 0.8), tooth_paint(upper), dens=8)


def tooth_paint(upper):
    def f(p, face, a, b):
        v = b if upper else 1 - b
        if face in ("up", "down"):
            return TOOTH["shade"]
        if v > 0.93:
            return TOOTH["line"]
        if a < 0.13:
            return TOOTH["line"]
        if a > 0.87:
            return TOOTH["shade"]
        return TOOTH["shade"] if v < 0.22 else TOOTH["light"] if v > 0.45 else TOOTH["base"]
    return f


def wrap_paint(blobs):
    base = toon(blobs, WRAP, line=0.0, soft=0.0, bias=0.02)

    def f(p, face, a, b):
        c = base(p, face, a, b)
        s = (p[1] + 0.10 * p[0] + 0.05 * p[2]) % 0.75
        return dim(WRAP["line"], 1.05) if s < 0.24 else c
    return f


def blade_width(t):
    return 2.3 * (1 - t) ** 0.82 + 0.03


BLADE = (31.8, 6.6)


def blade_paint(p, face, a, b):
    t = clamp((BLADE[0] - p[1]) / (BLADE[0] - BLADE[1]))
    w = blade_width(t)
    s = abs(p[2]) / w
    if s > 1:
        return None
    c = mix((74, 80, 96), (214, 221, 232), clamp(t * 1.5) ** 0.8)
    if t > 0.7:
        c = mix(c, (250, 252, 255), (t - 0.7) / 0.3)
    if s > 0.74:
        c = mix(c, (255, 255, 255), 0.6)
    elif s < 0.16:
        c = dim(c, 0.72)
    elif p[2] > 0:
        c = dim(c, 0.88)
    return dim(c, 0.98 + 0.04 * grain(p))


def arm(g, side):
    n = "right" if side < 0 else "left"
    r = n[0]
    fix = (lambda b: flipped(b)) if side < 0 else (lambda b: b)
    g.bone(f"{n}Arm", "body", (side * SHOULDER[0], *SHOULDER[1:]))
    up, fore, palm = fix(UPPER), fix(FORE), fix(PALM)
    g.loft(f"{n}Arm", up, 40.5, 57.5, toon(up, SKIN), step=1.25, cost=0.75, most=4)
    g.bone(f"{r}Fore", f"{n}Arm", (side * ELBOW[0], *ELBOW[1:]))
    skin = toon(fore, SKIN)
    if side < 0:
        g.loft(f"{r}Fore", fore, 33.5, 42.5, skin, step=1.3, cost=0.75, most=3)
        g.loft(f"{r}Fore", fore, 28.0, 33.5, wrap_paint(fore), step=1.375, cost=0.5, most=3, grow=0.3)
    else:
        g.loft(f"{r}Fore", fore, 28.0, 42.5, skin, step=1.3, cost=0.75, most=3)
    g.bone(f"{r}Hand", f"{r}Fore", (side * WRIST[0], *WRIST[1:]))
    hand = toon(palm, SKIN)
    if side < 0:
        g.loft(f"{r}Hand", palm, 23.75, 28.5, wrap_paint(palm), step=1.2, cost=0.45, most=3, grow=0.2)
        g.loft(f"{r}Hand", palm, 22.25, 23.75, hand, step=0.75, cost=0.45, most=3, phase=0.03)
    else:
        g.loft(f"{r}Hand", palm, 22.25, 28.5, hand, step=1.25, cost=0.45, most=3)
    for i, (z, long) in enumerate(((-2.45, 4.5), (-1.2, 5.1), (0.05, 4.9), (1.3, 4.0))):
        b = f"{r}F{i}"
        y = 23.0
        g.bone(b, f"{r}Hand", (side * 12.1, y, z + 0.58), (0, 0, side * 12))
        lo = 11.5 if side > 0 else -12.7
        g.box(b, (lo, y - long / 2, z), (1.2, long / 2 + 0.4, 1.16), digit_paint(0))
        g.bone(b + "t", b, (side * 12.1, y - long / 2, z + 0.58), (0, 0, side * 28))
        g.box(b + "t", (lo + 0.07, y - long, z + 0.07), (1.06, long / 2 + 0.15, 1.02), digit_paint(1, side))
    g.bone(f"{r}T", f"{r}Hand", (side * 11.3, 26.4, -2.3), (-30, 0, side * 10))
    lo = 10.7 if side > 0 else -11.95
    g.box(f"{r}T", (lo, 23.3, -3.1), (1.25, 3.4, 1.35), digit_paint(0))
    g.bone(f"{r}Tt", f"{r}T", (side * 11.3, 23.5, -2.5), (24, 0, 0))
    g.box(f"{r}Tt", (lo + 0.08, 21.2, -3.02), (1.09, 2.45, 1.19), digit_paint(1, side))
    g.bone(f"{r}Cuff", f"{r}Fore", (side * 11.8, 29.0, 0), (6, 0, side * 7))
    ring = plain(RING, top=0.8, side=0.5)
    g.ring(f"{r}Cuff", (side * 11.9, 29.0, 0), 3.05, 3.1, 0.6, ring, n=12)
    if side < 0:
        g.bone("blade", "rFore", (-13.65, 31.0, 0.0), (0, -50, 2))
        top, tip = BLADE
        for i in range(8):
            a, b = i / 8, (i + 1) / 8
            w = blade_width(b) * 0.86
            y0, y1 = top + (tip - top) * b, top + (tip - top) * a
            if w > 0.2:
                g.box("blade", (-13.74, y0, -w), (0.28, y1 - y0, 2 * w), blade_core)
        for x in (-13.84, -13.41):
            g.box("blade", (x, tip, -2.35), (0.05, top - tip, 4.7), blade_paint, only=("east", "west"), dens=6, keep=True)
        g.box("blade", (-14.25, 30.6, -2.45), (1.3, 1.9, 4.9), wrap_paint(fore))


def blade_core(p, face, a, b):
    q = (p[0], p[1], min(max(p[2], -blade_width(0.5)), blade_width(0.5)) * 0.4)
    return dim(blade_paint(q, face, a, b) or (220, 226, 236), 0.92)


def digit_paint(tip, side=1):
    def f(p, face, a, b):
        if tip and face in (("east",) if side > 0 else ("west",)) and b > 0.45 and 0.14 < a < 0.86:
            return NAIL
        if tip and face == "down":
            return NAIL
        if face in ("north", "south", "east", "west"):
            if b < 0.10:
                return SKIN["line"]
            t = 0.75 - 0.35 * abs(a - 0.5) * 2
            return dim(SKIN["light"] if t > 0.55 else SKIN["shade"], 0.98 + 0.04 * grain(p))
        return SKIN["shade"]
    return f


def toe_paint(p, face, a, b):
    if face == "up" and b > 0.42 and 0.16 < a < 0.84:
        return NAIL
    if face == "north" and b < 0.35 and 0.16 < a < 0.84:
        return NAIL
    if face in ("up", "north") and (a < 0.1 or a > 0.9):
        return SKIN["line"]
    return SKIN["light"] if face in ("up", "north") else SKIN["shade"]


def leg(g, side):
    n = "right" if side < 0 else "left"
    r = n[0]
    fix = (lambda b: flipped(b)) if side < 0 else (lambda b: b)
    thigh, shin, foot = fix(THIGH), fix(SHIN), fix(FOOT)
    g.bone(f"{n}Leg", "waist", (side * LEG[0], *LEG[1:]))
    g.loft(f"{n}Leg", thigh, 14.75, 35.0, toon(thigh, CLOTH, line=0.14, soft=1.3), step=1.4, cost=1.1, most=4)
    g.bone(f"{r}Shin", f"{n}Leg", (side * KNEE[0], *KNEE[1:]))
    g.loft(f"{r}Shin", shin, 3.75, 18.5, toon(shin, SKIN), step=1.4, cost=0.7, most=3)
    g.bone(f"{r}Foot", f"{r}Shin", (side * ANKLE[0], *ANKLE[1:]))
    ground = [b for b in foot]
    g.loft(f"{r}Foot", ground, 0.0, 5.0, toon(foot, SKIN), step=0.75, cost=0.45, most=3)
    for i, (x, w, z, h) in enumerate(((3.05, 1.3, -7.5, 1.35), (4.4, 0.95, -7.7, 1.15), (5.4, 0.9, -7.3, 1.05), (6.3, 0.85, -6.7, 0.95), (7.05, 0.8, -5.9, 0.9))):
        lo = x if side > 0 else -x - w
        g.box(f"{r}Foot", (lo, 0.02 + 0.01 * i, z), (w, h, 2.6), toe_paint)
    g.bone(f"{r}Anklet", f"{r}Shin", (side * 5.0, 5.9, 0.7), (7, 0, side * -6))
    g.ring(f"{r}Anklet", (side * 5.0, 5.9, 0.7), 2.55, 2.75, 0.5, plain(RING, top=0.8, side=0.5), n=12)


def buckle_paint(p, face, a, b):
    if face == "north" and (a < 0.09 or a > 0.91 or b < 0.12 or b > 0.88):
        return BUCKLE["light"] if b < 0.12 or a < 0.09 else BUCKLE["deep"]
    return dim(BUCKLE["base"] if face in ("north", "up") else BUCKLE["shade"], 0.95 + 0.1 * grain(p))


def sash_paint(p, face, a, b):
    x = p[0] + 2.6
    c = SASH["base"]
    if face in ("north", "south"):
        w = 0.35 * math.sin(p[1] * 0.45)
        if abs(x - 0.75 - w) < 0.2 and p[1] < 31:
            c = SASH["shade"]
        elif abs(x + 0.55 + w * 0.7) < 0.42 and 21.5 < p[1] < 27:
            c = SASH["shade"]
        elif x < -1.75:
            c = SASH["light"]
        elif x > 1.95:
            c = SASH["shade"]
    elif face == "down":
        c = SASH["deep"]
    else:
        c = SASH["shade"]
    return dim(c, 0.975 + 0.05 * grain(p))


def build():
    g = Model(GEO, dens=4, bounds=(8, 8), offset=(0, 2.8, 0), tall=TALL, neck=NECK[1])
    g.bone("root")
    g.bone("waist", "root", (0, HIP, 0))
    g.loft("waist", HIPS, 30.0, 35.0, toon(HIPS, CLOTH, line=0.14, soft=1.2), step=1.25, cost=0.7, most=5)
    g.loft("waist", BELT, 32.25, 41.0, toon(BELT, SASH, line=0.15, soft=0.9), step=1.1, cost=0.9, most=4, phase=0.06)
    g.bone("buckle", "waist", (-2.6, 39.0, -5.6), (-8, 6, 9))
    for w, h, d in ((5.3, 1.7, 1.6), (3.9, 3.1, 1.45), (4.6, 2.4, 1.72)):
        g.box("buckle", (-2.6 - w / 2, 38.9 - h / 2, -6.1 - d / 2), (w, h, d), buckle_paint)
    parent = "waist"
    for i, (hi, lo) in enumerate(((38.0, 31.5), (31.5, 25.0), (25.0, 18.0))):
        g.bone(f"sash{i}", parent, (-2.6, hi, -6.2))
        extra = 0.25 if i else 0.0
        g.box(f"sash{i}", (-4.95, lo, -6.6 + 0.03 * i), (4.7, hi - lo + extra, 0.62), sash_paint)
        parent = f"sash{i}"
    g.box("sash2", (-3.9, 17.0, -6.54), (3.65, 1.0, 0.62), sash_paint)
    g.box("sash2", (-2.6, 16.0, -6.54), (2.35, 1.0, 0.62), sash_paint)

    g.bone("body", "waist", (0, HIP + 1.5, 0))
    g.loft("body", TORSO, 36.5, 59.0, toon(TORSO, SKIN, extra=chest_mark), step=1.0, cost=0.6, most=6)

    for side in (-1, 1):
        arm(g, side)
        leg(g, side)

    g.bone("head", "body", NECK)
    face = SKULL + FACE
    paint = toon(face, SKIN, line=0.15, soft=0.6, extra=ridges)
    g.loft("head", face, -7.0, 6.5, paint, step=0.85, cost=0.45, axis=2, most=5)
    g.box("head", (-2.5, 57.1, -5.2), (5.0, 1.5, 3.6), flat(MAW))
    g.box("head", (-2.75, 58.35, -5.9), (5.5, 0.55, 3.4), flat(GUM))
    teeth(g, "head", 58.45, 1.35, True)
    g.bone("jaw", "head", JAW)
    g.loft("jaw", CHIN, 54.25, 56.5, toon(CHIN, SKIN, line=0.15, soft=0.5), step=0.75, cost=0.4, most=4)
    g.box("jaw", (-2.53, 55.99, -5.82), (5.06, 0.46, 3.32), flat(GUM))
    teeth(g, "jaw", 55.95, 1.0, False)

    for side, r in ((-1, "r"), (1, "l")):
        wing(g, f"{r}Up", side, (2.1, 61.1, -4.9), ((5.4, 1.2, 0.95, 24, 18, 2.7), (7.2, 0.95, 0.42, 32, 12, 3.2)))
        wing(g, f"{r}Low", side, (2.4, 60.1, -4.7), ((6.0, 1.2, 0.95, -8, 20, 2.5), (6.2, 0.95, 0.4, 22, 16, 2.9)))

    parent = "head"
    y, w = 62.6, 3.9
    for i in range(9):
        long = 5.2
        c = (0, y - long / 2, 5.0)
        blobs = [Blob(c, (w / 2 + 0.12, long * 0.66, w / 2 + 0.05), tag="t", line=False)]
        g.bone(f"tail{i}", parent, (0, y, 5.0))
        g.loft(f"tail{i}", blobs, y - long - 0.4, y + 0.4, tail_paint(blobs, y, long), step=2.0, cost=0.9, most=2)
        parent = f"tail{i}"
        y -= long
        w = max(1.0, w - 0.34)

    g.bone("wheel", "body", WHEEL)
    g.bone("wheelTilt", "wheel", WHEEL)
    g.bone("wheelSpin", "wheelTilt", WHEEL)
    gold = plain(GOLD, top=0.8, side=0.5, low=0.2)
    g.ball("wheelSpin", WHEEL, 1.75, round_paint(WHEEL, GOLD, 1.75))
    g.ring("wheelSpin", WHEEL, 6.7, 6.7, 0.6, gold, n=24, high=0.75)
    for i in range(4):
        a = i * 45
        g.box("wheelSpin", (WHEEL[0] - 10.4, WHEEL[1] - 0.24 + 0.013 * i, WHEEL[2] - 0.24), (20.8, 0.48, 0.48), gold, rot=(0, a, 0), pivot=WHEEL,
              only=("north", "south", "up", "down"))
    for i in range(8):
        a = math.radians(i * 45)
        c = (WHEEL[0] + 10.7 * math.cos(a), WHEEL[1], WHEEL[2] + 10.7 * math.sin(a))
        g.ball("wheelSpin", c, 1.5, round_paint(c, GOLD, 1.5))
    return g


def tail_paint(blobs, top, long):
    base = toon(blobs, SKIN, line=0)

    def f(p, face, a, b):
        t = (top - p[1]) / long
        if 0.0 < t < 0.05 or 0.10 < t < 0.14:
            return SKIN["line"]
        if t < 0.16 and t > -0.1:
            return SKIN["shade"]
        return base(p, face, a, b)
    return f


def main():
    g = build()
    MA.write({b["name"]: (b.get("parent"), tuple(b["pivot"]), b.get("rotation", (0, 0, 0))) for b in g.bones})
    ME.write()
    if "--anims" in sys.argv:
        return
    g.bake()
    wjson(RP / "models" / "entity" / "mahoraga.geo.json", g.json(), compact=True)
    out = RP / f"{TEX}.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    g.img.save(out, optimize=True)
    cubes = sum(len(b["cubes"]) for b in g.bones)
    if "--count" in sys.argv:
        for b in g.bones:
            if len(b["cubes"]) > 8:
                print(f"  {b['name']}: {len(b['cubes'])} cubes, {sum(len(c['uv']) for c in b['cubes'])} faces")
    print(f"Mahoraga: {cubes} cubes, {sum(len(i['uv']) for i in g.items)} faces, {len(g.bones)} bones, {g.size} texture, {g.texels} texels")


if __name__ == "__main__":
    main()
