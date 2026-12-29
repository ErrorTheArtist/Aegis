import math
from functools import lru_cache

import numpy as np

from tp_sculpt import INDEX, Blob, Model, Sheet, both, col, ease, flat, grain, hair, hash1, lerp, plain, rot_matrix, scale_field, tones, toon

AZURE = {"light": (142, 206, 246), "base": (62, 140, 214), "shade": (36, 92, 166), "deep": (22, 58, 118), "line": (12, 30, 70)}
BACK = {"light": (74, 140, 212), "base": (34, 82, 158), "shade": (22, 56, 118), "deep": (14, 36, 84), "line": (8, 20, 52)}
BELLY = {"light": (255, 244, 206), "base": (240, 216, 156), "shade": (206, 170, 104), "deep": (164, 122, 70), "line": (110, 74, 44)}
MANE = {"light": (120, 128, 226), "base": (62, 64, 150), "shade": (38, 38, 98), "deep": (24, 23, 66), "line": (13, 12, 38)}
GOLD = {"light": (255, 236, 176), "base": (232, 190, 108), "shade": (186, 134, 66), "deep": (134, 88, 44), "line": (84, 50, 28)}
PLUM = {"light": (178, 128, 232), "base": (116, 70, 176), "shade": (76, 42, 126), "deep": (48, 26, 86), "line": (28, 14, 52)}
IVORY = {"light": (255, 254, 246), "base": (238, 230, 212), "shade": (198, 184, 160), "deep": (150, 132, 112), "line": (96, 78, 66)}
CLAW = {"light": (112, 112, 136), "base": (62, 60, 80), "shade": (40, 38, 54), "deep": (26, 24, 36), "line": (12, 12, 20)}
MAW = {"light": (206, 78, 92), "base": (160, 44, 64), "shade": (110, 24, 44), "deep": (70, 12, 30), "line": (40, 6, 18)}
TONGUE = {"light": (250, 146, 150), "base": (222, 96, 112), "shade": (176, 60, 84), "deep": (130, 38, 62), "line": (90, 22, 44)}
FIN = {"light": (170, 236, 250), "base": (78, 182, 226), "shade": (40, 122, 186), "deep": (24, 78, 142), "line": (12, 40, 92)}
WHISKER = {"light": (250, 232, 190), "base": (222, 184, 120), "shade": (170, 122, 76), "deep": (118, 78, 54), "line": (72, 44, 34)}
IRIS = ((255, 246, 150), (255, 196, 46), (226, 108, 20))
INK = (14, 10, 24)

HEAD_PIVOT = (0, 24, 0)
Y0 = 24
HEAD_DENS = 1.7
JAW_AT = (0, Y0 - 7, -8)
ROAR_JAW = 34

CRANIUM = [Blob((0, 6.5, -2), (20, 17, 21), tag="skull"), Blob((0, 17, 3), (13, 8, 14), tag="skull"),
           Blob((0, 1.5, -46), (13, 9.4, 36), tag="bridge"), Blob((0, 8.4, -50), (4.4, 4.4, 24), tag="ridge")]
FACE = both([Blob((11.0, 17.5, -26), (8.4, 6.0, 15), (12, 0, 14), tag="brow"), Blob((9.5, -3, -60), (8, 6.2, 25), tag="lip"),
             Blob((7.4, 11.0, -82.5), (5.6, 5.2, 7.6), tag="nostril"), Blob((18.0, -1, -12), (8.8, 13.5, 17), tag="cheek"),
             Blob((14.2, 6.0, -34), (5.8, 6.6, 9), tag="orbit"), Blob((9.0, 21.0, 1), (6.8, 6.4, 7.6), tag="base")])
NOSE = [Blob((0, 6.0, -80), (12.8, 9.2, 12.5), tag="nose")]
SKULL = [b.moved((0, Y0, 0)) for b in CRANIUM + FACE + NOSE]
MANDIBLE = [b.moved((0, Y0, 0)) for b in both([Blob((8.6, -14, -46), (6.2, 6.4, 38), tag="jaw"),
                                               Blob((15, -9, -12), (7, 9, 13), tag="hinge")])
            + [Blob((0, -14.5, -74), (10.5, 7.5, 11), tag="chin"), Blob((0, -14, -30), (12, 8, 34), tag="gullet")]]
UPPER_LIP = Y0 - 8.0
LOWER_LIP = Y0 - 8.75
EYE = (18.6, Y0 + 7.4, -36.5)
EYE_YAW = 24
NOSTRIL = (7.6, Y0 + 10.6, -90)


def scaly(P, n, c, around, along, size, pal, amount=1.0, light=0.35):
    t, e, cc, rr = scale_field(around / size, along / (size * 0.86))
    tone = hash1(cc * 31 + rr * 17, 5) - 0.5
    d = lerp(c * 0.80, c, ease(t * 1.7))
    d = lerp(d, col(pal["light"]), light * ease((t - 0.45) * 2.2) * ease(e * 5))
    d = np.where((e < 0.13)[:, None], lerp(d, col(pal["line"]), np.full(len(d), 0.62)), d)
    return lerp(c, d * (1 + tone * 0.13)[:, None], np.full(len(d), amount) if np.isscalar(amount) else amount)


def head_skin(t, n, c, gap, who, tags):
    P = t.P
    x, y, z = P[:, 0], P[:, 1] - Y0, P[:, 2]
    ang = np.arctan2(x, np.maximum(y - 2, -20) + 6)
    wide = np.clip(0.45 + (z + 92) / 150, 0.4, 1.0)
    smooth_nose = np.clip((z + 78) / 16, 0, 1)
    k = 1 - 0.55 * (1 - smooth_nose)
    skin = scaly(P, n, c, ang * 17 * wide / np.maximum(wide, 0.55), z, 4.4 * np.maximum(wide, 0.62), AZURE, k)
    top = ease((n[:, 1] - 0.35) * 1.8) * (y > 4)
    skin = lerp(skin, skin * np.array([0.56, 0.62, 0.76]), top * 0.8)
    lip = ease((-4.6 - y) / 1.6) * (z < -14)
    skin = lerp(skin, col(BELLY["base"]) * (0.78 + 0.28 * n[:, 1:2] + 0.1), lip)
    seam = (np.abs(y + 4.7) < 0.42) & (z < -16)
    skin = np.where(seam[:, None], col(AZURE["line"]), skin)
    brow = np.isin(who, [tags[k] for k in tags if k in ("brow", ("m", "brow"))])
    skin = np.where((brow & (gap > 0.6) & (n[:, 1] > 0.35))[:, None], lerp(skin, col(FIN["light"]), 0.34), skin)
    under = brow & (n[:, 1] < -0.1)
    skin = np.where(under[:, None], col(BACK["line"]), skin)
    hole = ((np.abs(x) - NOSTRIL[0]) / 2.5) ** 2 + ((P[:, 1] - NOSTRIL[1] + 0.35 * (np.abs(x) - NOSTRIL[0])) / 1.7) ** 2
    front = z < -86.5
    skin = np.where((front & (hole < 1.9))[:, None], lerp(skin, col(AZURE["line"]), 0.6), skin)
    skin = np.where((front & (hole < 1.0))[:, None], col(INK), skin)
    wr = (np.abs(np.mod(z + 0.16 * y * y, 5.2) - 2.6) < 0.55) & (z > -76) & (z < -52) & (n[:, 1] > 0.5) & (np.abs(x) < 7)
    skin = np.where(wr[:, None], skin * 0.72, skin)
    roof = (t.F == INDEX["down"]) & (P[:, 1] < UPPER_LIP + 0.6)
    ridges = 0.42 + 0.22 * np.sin(z * 1.35) - 0.2 * (np.abs(x) < 0.8)
    return np.where(roof[:, None], tones(MAW, ridges), skin)


def jaw_skin(t, n, c, gap, who, tags):
    P = t.P
    x, y, z = P[:, 0], P[:, 1] - Y0, P[:, 2]
    ang = np.arctan2(x, y + 24)
    skin = scaly(P, n, c, ang * 15, z, 4.2, AZURE, 0.9)
    pale = ease((-15.5 - y) / 2.6)
    band = np.mod(z, 5.0) / 5.0
    plate = tones(BELLY, 0.80 - 0.45 * band + 0.3 * n[:, 1] - 0.012 * np.abs(x))
    plate = np.where((band > 0.88)[:, None], col(BELLY["line"]), plate)
    skin = lerp(skin, plate, pale)
    lip = ease((y + 11.6) / 1.4) * (z < -16)
    skin = lerp(skin, col(BELLY["base"]) * 0.98, lip)
    seam = (np.abs(y + 11.8) < 0.42) & (z < -18)
    skin = np.where(seam[:, None], col(AZURE["line"]), skin)
    floor = (t.F == INDEX["up"]) & (P[:, 1] > LOWER_LIP - 0.7)
    return np.where(floor[:, None], tones(MAW, 0.4 + 0.15 * np.sin(z * 0.9)), skin)


def eye_paint(sx):
    m = rot_matrix(0, sx * EYE_YAW, 0)

    def f(t):
        q = (t.P - np.array([sx * EYE[0], EYE[1], EYE[2]])) @ np.eye(3)
        u, v = q[:, 2] / 6.4, q[:, 1] / 3.6
        lid = 0.92 - 0.55 * (u + 0.15) ** 2 - 0.30 * u
        low = -0.78 + 0.42 * (u - 0.1) ** 2
        inside = (v < lid) & (v > low) & (np.abs(u) < 0.96)
        c = np.zeros((len(u), 4))
        c[:, :3], c[:, 3] = INK, np.where((v < lid + 0.42) & (v > low - 0.34) & (np.abs(u) < 1.0), 255, 0)
        r = np.sqrt((u * 1.55 + 0.12) ** 2 + (v * 0.94 - 0.05) ** 2)
        ir = np.where((r < 0.34)[:, None], col(IRIS[0]), np.where((r < 0.70)[:, None], col(IRIS[1]), col(IRIS[2])))
        ir = np.where((r > 0.99)[:, None], col((250, 240, 206)), ir)
        ir = np.where((v > lid - 0.34)[:, None], ir * 0.62, ir)
        slit = np.abs(u * 1.55 + 0.12) < 0.17 * np.clip(1 - np.abs(v / 1.0) ** 2.0, 0, 1) + 0.03
        ir = np.where(slit[:, None], col(INK), ir)
        glint = (u * 1.55 + 0.46) ** 2 + (v - 0.34) ** 2 < 0.035
        ir = np.where(glint[:, None], 255.0, ir)
        c[inside, :3] = ir[inside]
        return c
    return f


HORN = [(8.6, 11, (-34, 0, 14)), (7.8, 11, (-9, 0, 8)), (7.1, 11, (-8, 0, 3)), (6.4, 11, (-5, 0, -4)), (5.7, 10, (4, 0, -8)),
        (5.0, 10, (10, 0, -9)), (4.2, 9, (12, 0, -7)), (3.4, 9, (11, 0, -4)), (2.5, 8, (9, 0, 0)), (1.5, 7, (8, 0, 0))]
TINE = [(4.6, 8, (46, 0, 26)), (3.7, 8, (-14, 0, -8)), (2.8, 7, (-14, 0, -8)), (1.7, 7, (-10, 0, -4))]
HORN_BASE = (9.2, Y0 + 24.0, 2.0)


def horn_skin(y0, s0, total, width, split, pals):
    def f(t):
        s = (s0 + t.P[:, 1] - y0) / total
        side = t.A * 2 - 1
        k = np.clip((s - split) / 0.26, 0, 1)
        k = np.where(np.abs(k - 0.5) < 0.5, np.clip(k + (grain(t.P, 0.8, 3) - 0.5) * 0.5, 0, 1), k)
        tone = 0.70 - 0.34 * np.abs(side + 0.25) + 0.10 * (t.F == INDEX["north"]) - 0.12 * (t.F == INDEX["south"])
        ring = np.mod((s0 + t.P[:, 1] - y0) + side * 1.1, 5.5)
        tone = np.where(ring < 1.0, tone - 0.42, np.where(ring < 2.0, tone + 0.16, tone))
        fluted = np.abs(np.mod(side * 2.2 + s * 5, 1.0) - 0.5) < 0.09
        tone = np.where(fluted, tone - 0.2, tone)
        a, b = tones(pals[0], tone), tones(pals[1], tone + 0.05)
        return lerp(a, b, (k > 0.5).astype(float) * 0.75 + (k > 0.12) * 0.25)
    return f


def horn(g, tag, parent, base, segs, sx, split, s0=0.0, total=None, fork=None, pals=(GOLD, PLUM), dens=2.0, gap=0.14):
    total = total or sum(s[1] for s in segs)
    x, y, z = sx * base[0], base[1], base[2]
    done = s0
    for k, (w, ln, (rx, ry, rz)) in enumerate(segs):
        name = f"{tag}{k}"
        g.bone(name, parent, (x, y, z), (rx, sx * ry, sx * rz))
        nxt = segs[k + 1][0] if k + 1 < len(segs) else w * 0.35
        paint = horn_skin(y, done, total, w, split, pals)
        ww = (w * 2 + nxt) / 3
        for fx, fz in ((1.0, 0.66), (0.66, 1.0)):
            g.box(name, (x - ww * fx / 2, y - w * 0.2, z - ww * fz / 2), (ww * fx, ln + w * 0.2 + 0.1 + gap * fx, ww * fz), paint, dens=dens,
                  only=("north", "south", "east", "west", "up") if k == len(segs) - 1 else ("north", "south", "east", "west"))
        if fork and k == fork[0]:
            horn(g, fork[1], name, (abs(x), y + ln * 0.4, z), fork[2], sx, 0.0 if split < 0.5 else split, done + ln * 0.4, total, None, pals, dens, gap)
        parent, y, done = name, y + ln, done + ln


TOOTH = plain(IVORY, top=0.8, side=0.74, low=0.6)


def tooth(g, bone, x, y, z, w, ln, up, lean=0.0, dens=2.5):
    sgn = 1 if up else -1
    pal = TOOTH
    for k, (f, a, b) in enumerate(((1.0, 0.0, 0.55), (0.5, 0.55, 1.0))):
        ww = w * f
        lo, hi = y + sgn * ln * a, y + sgn * ln * b
        dz = lean * (a + b) / 2
        g.box(bone, (x - ww / 2, min(lo, hi), z - ww / 2 + dz), (ww, abs(hi - lo), ww), pal, dens=dens, keep=True,
              only=("north", "south", "east", "west", "down" if not up else "up"))


def lip_x(z, lower=False):
    s = min(1.0, max(0.0, (z + 92) / 80))
    w = 11.4 + 5.0 * s ** 0.7
    if z < -84:
        w *= math.sqrt(max(0.05, 1 - ((-84 - z) / 9.5) ** 2))
    return w - (2.0 if lower else 0.8)


WHISKERS = 11
WHISKER_REST = ((-26, 86), (-10, -4), (-6, -9), (0, -12), (6, -12), (10, -9), (8, -2), (4, 7), (-4, 10), (-8, 9), (-8, 7))


def whiskers(g):
    for sx, tag in ((1, "l"), (-1, "r")):
        parent, x, y, z = "skull", sx * 13.2, Y0 + 3.6, -80.0
        for k in range(WHISKERS):
            name = f"whisker_{tag}{k}"
            rot = (WHISKER_REST[k][0], sx * WHISKER_REST[k][1], 0)
            g.bone(name, parent, (x, y, z), rot)
            w = 2.9 * (1 - k / (WHISKERS + 1.5)) + 0.35
            ln = 10.5
            g.box(name, (x - w / 2, y - w / 2, z - 0.8 if k else z - 2.0), (w, w, ln + (0.8 if k else 2.0)), whisker_z, dens=1.6,
                  only=("north", "south", "east", "west", "up", "down") if k == WHISKERS - 1 else ("east", "west", "up", "down"))
            parent, z = name, z + ln


def whisker_z(t):
    side = np.where((t.F == INDEX["up"]) | (t.F == INDEX["down"]), t.A, t.B) * 2 - 1
    return tones(WHISKER, 0.74 - 0.34 * np.abs(side) - 0.22 * (t.F == INDEX["down"])) * (1 + (grain(t.P, 0.5, 2) - 0.5) * 0.08)[:, None]


MANE_RING = [(roll, 1.0, 50, 27, 0) for roll in (-122, -91, -61, -30, 0, 30, 61, 91, 122)] + \
            [(roll, 0.8, 66, 13, 8) for roll in (-104, -74, -44, -15, 15, 44, 74, 104)]
MANE_CARDS = {ln: [hair((0, 0, -5), (0, 0, 1), (1, 0, 0), ln + 5, 22, MANE, seed=41 + v + ln, gap=5.2, wide=12.5, sway=5.5, short=0.55,
                        taper=0.95, dense=3, full=24, crown=0.3, ink=0.75) for v in range(3)] for ln in (50, 66)}


def card(g, bone, at, w, a, b, paint, share, dens=1.5, axis="z"):
    x, y, z = at
    if axis == "z":
        g.box(bone, (x - w / 2, y - 0.05, z + a), (w, 0.1, b - a), paint, only=("up", "down"), dens=dens, keep=True, twin=True, share=share,
              design=((-w / 2, -0.05, a), (w, 0.1, b - a)))
    else:
        g.box(bone, (x - w / 2, y + a, z - 0.05), (w, b - a, 0.1), paint, only=("north", "south"), dens=dens, keep=True, twin=True, share=share,
              design=((-w / 2, a, -0.05), (w, b - a, 0.1)))


def mane(g):
    for k, (roll, near, ln, flare, back) in enumerate(MANE_RING):
        a = math.radians(roll)
        x, y, z = 19.0 * near * math.sin(a), Y0 + 7 + 17 * near * math.cos(a), 3.0 + back
        name = f"mane{k}"
        g.bone(name, "skull", (x, y, z), (flare, 0, -roll))
        cut, v = ln * 0.5, k % 3
        card(g, name, (x, y, z), 32, -5, cut, MANE_CARDS[ln][v], ("mane", ln, v, 0))
        g.bone(name + "t", name, (x, y, z + cut))
        card(g, name + "t", (x, y, z), 32, cut, ln, MANE_CARDS[ln][v], ("mane", ln, v, 1))


BROW_CARD = hair((0, 0, 0), (0, 0, 1), (1, 0, 0), 34, 9, MANE, seed=77, gap=3.4, wide=7.5, sway=2.4, short=0.6, taper=0.95, dense=2, full=12,
                 crown=0.3, curve=5, ink=0.6)


def brows(g):
    for sx, tag in ((1, "l"), (-1, "r")):
        for k, (x, y, z, rx, ry, rz) in enumerate(((15.5, 20.5, -33, 27, 27, -24), (17.0, 16.5, -27, 14, 36, -52))):
            at = (sx * x, Y0 + y, z)
            name = f"brow_{tag}{k}"
            g.bone(name, "skull", at, (rx, sx * ry, sx * rz))
            card(g, name, at, 16, 0, 34, BROW_CARD, ("brow", 0))


def fin_paint(root, ln, h, rays, seed, sx):
    def f(t):
        q = t.P - col(root)
        x, y = q[:, 2] / ln, q[:, 1] / h
        c = np.zeros((len(x), 4))
        ang = np.arctan2(y, np.maximum(x, 1e-6))
        r = np.sqrt(x * x + y * y)
        lo, hi = -0.62, 0.78
        u = (ang - lo) / (hi - lo) * rays
        k = np.abs(u - np.round(u))
        tip = 0.62 + 0.38 * (1 - np.clip(k * 2, 0, 1) ** 0.7) * (0.75 + 0.25 * hash1(np.round(u), seed))
        on = (u > -0.3) & (u < rays + 0.3) & (r < tip) & (x >= 0)
        c[on, 3] = 255
        web = tones(FIN, 0.80 - 0.62 * r + 0.10 * np.sin(u * 6.28))
        c[:, :3] = np.where((k < 0.13)[:, None], col(AZURE["deep"]), web)
        edge = on & (r > tip - 0.075)
        c[edge, :3] = col(FIN["light"])
        return c
    return f


FINS = [((19.5, Y0 + 3, -2), 34, 26, (4, 38, 0), 5), ((20.5, Y0 - 5, -6), 27, 21, (-22, 46, 0), 4)]


def ears(g):
    for sx, tag in ((1, "l"), (-1, "r")):
        for k, ((x, y, z), ln, h, (rx, ry, rz), rays) in enumerate(FINS):
            name = f"fin_{tag}{k}"
            g.bone(name, "skull", (sx * x, y, z), (rx, sx * ry, sx * rz))
            g.box(name, (sx * x - 0.05, y - h * 0.62, z - 1), (0.1, h * 1.4, ln + 1), fin_paint((sx * x, y, z), ln, h, rays, 7 + k, sx),
                  only=("east", "west"), dens=1.8, keep=True, twin=True)


BEARD_CARDS = [hair((0, 3, 0), (0, -1, 0), (1, 0, 0), 37, 17, MANE, seed=70 + v, gap=4.4, wide=9.5, sway=3.4, short=0.55, taper=0.95, dense=3,
                    full=13, crown=0.5, ink=0.65) for v in range(2)]


BEARD_ROOTS = ((0, -79, 14, 0), (0, -71, 26, 0), (-7.5, -67, 30, 34), (7.5, -67, 30, -34), (0, -62, 40, 0))


def beard(g):
    g.bone("beard", "jaw", (0, Y0 - 19, -72))
    for k, (x, z, rx, ry) in enumerate(BEARD_ROOTS):
        at = (x, Y0 - 18.0, z)
        g.bone(f"beard{k}", "beard", at, (-rx, ry, 0))
        card(g, f"beard{k}", at, 25, -34, 3, BEARD_CARDS[k % 2], ("beard", k % 2), axis="y")


def tongue(g):
    g.bone("tongue", "jaw", (0, Y0 - 9, -26))
    for k, (z, w, h, y) in enumerate(((-34, 9, 2.0, -9.0), (-44, 10, 2.4, -8.8), (-54, 9.4, 2.2, -8.9), (-62, 7, 1.7, -9.3))):
        g.box("tongue", (-w / 2, Y0 + y - 1.2, z - 5.2), (w, h + (0.05 * k), 10.6),
              lambda t: np.where((np.abs(t.P[:, 0]) < 0.45)[:, None], col(TONGUE["deep"]), tones(TONGUE, 0.86 - 0.075 * np.abs(t.P[:, 0]) - 0.5 * (t.F == INDEX["down"]))),
              dens=1.6, only=("up", "north", "east", "west"), keep=True)


def head_model():
    g = Model("geometry.truepiece.dragon_head", HEAD_DENS, (26, 22), (0, 0.5, 0))
    g.bone("head", None, HEAD_PIVOT)
    g.bone("skull", "head", HEAD_PIVOT)
    g.bone("jaw", "skull", JAW_AT)
    g.box("head", (-4.6, 23.4, -4.6), (9.2, 9.2, 9.2), flat(AZURE["deep"]), dens=1)
    skin = toon(SKULL, AZURE, line=0.42, soft=2.4, extra=head_skin, up=0.94, contour=0.8)
    g.loft("skull", SKULL, -92.5, 20, skin, step=3.6, cost=6.0, axis=2, most=5, clip=(UPPER_LIP, 99), grid=0.5, least=1.0)
    low = toon(MANDIBLE, AZURE, line=0.4, soft=2.0, extra=jaw_skin, up=0.96, contour=0.8)
    g.loft("jaw", MANDIBLE, -86, 2, low, step=4.0, cost=6.0, axis=2, most=5, clip=(-99, LOWER_LIP), grid=0.5, least=1.0, phase=0.13)
    for sx in (1, -1):
        g.box("skull", (sx * EYE[0] - 1.6, EYE[1] - 5.0, EYE[2] - 6.8), (3.2, 10.0, 13.6), eye_paint(sx), rot=(0, sx * EYE_YAW, sx * -8),
              pivot=(sx * EYE[0], EYE[1], EYE[2]), only=("east" if sx > 0 else "west",), dens=2.6, keep=True)
        horn(g, "horn_l" if sx > 0 else "horn_r", "skull", HORN_BASE, HORN, sx, 0.52, fork=(3, "tine_l" if sx > 0 else "tine_r", TINE))
        for k in range(8):
            z = -88 + k * 7.4
            big = k in (1, 2)
            tooth(g, "skull", sx * lip_x(z), UPPER_LIP + 0.8, z, 3.4 if big else 2.4, 9.0 if big else 4.2 + (k % 2), False, 0.8)
        for k in range(7):
            z = -80.5 + k * 7.4
            big = k == 0
            tooth(g, "jaw", sx * lip_x(z, True), LOWER_LIP - 0.8, z, 3.0 if big else 2.2, 8.0 if big else 4.0 + (k % 2) * 0.8, True, 0.6)
    for x in (-3.6, 3.6):
        tooth(g, "skull", x, UPPER_LIP + 0.8, -90.2, 2.4, 4.6, False, 0.4)
        tooth(g, "jaw", x * 0.7, LOWER_LIP - 0.8, -82.6, 2.2, 4.2, True, 0.4)
    whiskers(g)
    mane(g)
    brows(g)
    ears(g)
    beard(g)
    tongue(g)
    return g


SEG = 18.0
OVER = 11.0
COUNT = 32
RADIUS = 24.0
ROWS = 4
AROUND = 22
NECK_Y = Y0 + 2
START = 8.0
SKIN_SEGS = 7
LEGS = {0: (5, 1), 1: (5, -1), 2: (17, 1), 3: (17, -1)}


def radius(i):
    t = i / (COUNT - 1)
    if t < 0.24:
        return 16.4 + 7.6 * float(ease(t / 0.24))
    if t < 0.46:
        return 24.0
    return 24.0 - 19.6 * ((t - 0.46) / 0.54) ** 1.12


def body_skin(variant, roll, pals=(AZURE, BACK, BELLY)):
    AZURE, BACK, BELLY = pals
    m = rot_matrix(0, 0, roll)

    def f(t):
        P = t.P @ m.T
        x, y, z = P[:, 0], P[:, 1], P[:, 2]
        ang = np.arctan2(x, y)
        r = np.maximum(np.hypot(x, y), 1e-6)
        n = np.stack([x / r, y / r, x * 0], -1)
        up = np.cos(ang)
        k = np.clip((up + 0.1) / 0.85, 0, 1)
        base = lerp(lerp(col(AZURE["base"]), col(AZURE["light"]), 0.35 * ease((0.1 - up) * 2.4)), col(BACK["base"]), ease(k * 1.15) * 0.95)
        base = np.where((np.abs(ang) < 0.30)[:, None], col(BACK["shade"]), base)
        v = z / (SEG / ROWS)
        s, e, cc, rr = scale_field(ang / (2 * math.pi) * AROUND, v)
        tone = hash1(np.mod(cc, AROUND) * 31 + np.mod(rr, ROWS) * 17 + variant * 977, 5) - 0.5
        lite = lerp(col(AZURE["light"]), col(BACK["light"]), ease(k))
        c = lerp(base * 0.72, base, ease(s * 1.7))
        c = lerp(c, lite, 0.55 * ease((s - 0.42) * 2.4) * ease(e * 5))
        c = np.where((e < 0.12)[:, None], lerp(c, col(BACK["line"]), 0.72), c)
        c = c * (1 + tone * 0.16)[:, None] * (0.93 + 0.07 * up)[:, None]
        under = np.pi - np.abs(ang)
        w = 0.80
        band = np.mod(v / 2, 1.0)
        plate = tones(BELLY, 0.84 - 0.52 * band - 0.22 * (under / w) ** 2)
        plate = np.where((band > 0.86)[:, None], col(BELLY["line"]), plate)
        plate = np.where(((band < 0.1) & (under < w * 0.8))[:, None], col((255, 252, 232)), plate)
        c = np.where((under < w)[:, None], plate, c)
        c = np.where((np.abs(under - w) < 0.055)[:, None], col(BACK["line"]), c)
        c = np.where((np.abs(under - w - 0.13) < 0.08)[:, None], lerp(c, col(BELLY["base"]), 0.7), c)
        rim = t.F == INDEX["south"]
        c = np.where(rim[:, None], c * 0.86, c)
        return c * (1 + (grain(P, 0.5, variant) - 0.5) * 0.05)[:, None]
    return f


CREST = [hair((0, -4, 2), (0, 1, 0), (0, 0, 1), 25, 20, MANE, seed=90 + v, gap=7.0, wide=13.0, sway=1.6, short=0.7, taper=1.0, dense=2, full=8,
              crown=0.0, lean=0.62, ink=0.7) for v in range(3)]


SKINS = [lru_cache(maxsize=None)(lambda roll, v=v: body_skin(v, roll)) for v in range(2)]


def facets(r, sides):
    half = r * math.tan(math.pi / sides)
    return [(360 * k / sides, half) for k in range(sides)]


def tube(g, bone, at, r, length, variant, sides, skins=SKINS, dens=2.4, name="tube", step=0.05):
    skin = skins[variant]
    k = r / RADIUS
    for j, (roll, half) in enumerate(facets(r, sides)):
        full = RADIUS * math.tan(math.pi / sides)
        g.box(bone, (at[0] - half, at[1] + r - 2, at[2]), (2 * half, 2, length - step * (j % 2)), skin(roll), rot=(0, 0, roll), pivot=at, only=("up", "south"),
              share=(name, variant, sides, j), design=((-full, RADIUS - 2, 0), (2 * full, 2, SEG + OVER)), dens=dens, keep=True)


def plume():
    return [hair((0, 0, -8), (0, 0, 1), (1, 0, 0), 78, 22, MANE, seed=120 + v, gap=5.2, wide=13.0, sway=6.0, short=0.5, taper=0.95, dense=3, full=26,
                 crown=0.35, ink=0.75) for v in range(2)]


def limb_skin(blobs):
    def extra(t, n, c, gap, who, tags):
        P = t.P
        ang = np.arctan2(P[:, 0], P[:, 2])
        d = scaly(P, n, c * 0.86, ang * 8.0, -P[:, 1], 3.9, AZURE, 1.0)
        return lerp(d, d * np.array([0.62, 0.68, 0.84]), ease((n[:, 1] + 0.2) * 0.9))
    return toon(blobs, AZURE, line=0.4, soft=2.2, extra=extra, up=0.94, contour=0.7)


UPPER = [Blob((0, -3, 0), (10.5, 13.5, 12.5), tag="ball"), Blob((0, -15, 0.6), (8.2, 13.5, 9.6), tag="arm"), Blob((0, -26, 1.6), (5.6, 5.4, 6.4), tag="elbow")]
FORE = [Blob((0, -32, 0), (6.6, 9.5, 7.6), tag="fore"), Blob((0, -42, 0), (4.7, 9.5, 5.0), tag="shin"), Blob((0, -50, 0), (4.9, 3.6, 5.2), tag="wrist")]
PAW = [Blob((0, -53, -2.5), (7.6, 4.6, 8.6), tag="palm")]
TOES = ((-5.4, -8.0, 27, 1.0), (0, -9.6, 0, 1.12), (5.4, -8.0, -27, 1.0), (0, 4.6, 180, 0.86))
ELBOW_TUFT = hair((0, 3, 0), (0, -1, 0), (1, 0, 0), 26, 10, MANE, seed=150, gap=3.6, wide=6.0, sway=2.6, short=0.55, taper=0.75, dense=2, full=7,
                  crown=0.4)


def claw_paint(t):
    return tones(CLAW, 0.50 + 0.34 * (t.F == INDEX["up"]) + 0.14 * (t.F == INDEX["west"]) - 0.22 * (t.F == INDEX["down"]) + (t.B - 0.5) * 0.1)


def toe_skin(t):
    P = t.P
    c = np.tile(col(AZURE["base"]), (len(P), 1))
    up = t.F == INDEX["up"]
    band = np.mod(P[:, 2] / 3.4 + 0.12 * np.abs(np.mod(P[:, 0], 5) - 2.5), 1.0)
    c = tones(AZURE, np.where(up, 0.70, 0.52) - 0.34 * band - 0.24 * (t.F == INDEX["down"]))
    return np.where((band > 0.86)[:, None], col(AZURE["line"]), c)


TALON = ((5.0, 5.2, 6.2, 12, toe_skin), (4.2, 4.5, 5.6, -10, toe_skin), (2.9, 3.4, 5.4, -30, claw_paint), (2.0, 2.4, 4.6, -52, claw_paint),
         (1.1, 1.3, 3.8, -74, claw_paint))


def digit(m, bone, p, w, h, ln, pitch, yaw, paint, dens=None, back=1.0):
    m.box(bone, (p[0] - w / 2, p[1] - h / 2, p[2] - ln), (w, h, ln + back), paint, rot=(pitch, yaw, 0), pivot=tuple(p),
          only=("north", "east", "west", "up", "down"), keep=True, dens=dens)


def limb():
    m = Model("limb", 1.8)
    m.loft("upper", UPPER, -30, 9, limb_skin(UPPER), step=4.4, cost=9.0, most=3, grid=0.5, least=1.0)
    m.loft("fore", FORE, -53, -25, limb_skin(FORE), step=4.6, cost=9.0, most=3, grid=0.5, least=1.0, phase=0.03)
    m.loft("paw", PAW, -57, -49, toe_skin, step=2.7, cost=8.0, most=3, grid=0.5, least=1.0, phase=0.05)
    skin = toe_skin
    for x, z, yaw, k in TOES:
        p = np.array((x, -53.4, z), float)
        for w, h, ln, pitch, paint in TALON:
            digit(m, "paw", p, w * k, h * k, ln * k, pitch, yaw, paint)
            p = p + rot_matrix(pitch, yaw, 0) @ np.array((0, 0, -ln * k))
    return m


LIMB_REST = {"front": ((38, 0, 30), (-78, 0, -10), (34, 0, -8)), "rear": ((30, 0, 32), (-70, 0, -12), (30, 0, -8))}


def body_model():
    g = Model("geometry.truepiece.dragon_body", 2.0, (100, 60), (0, 0, 0))
    g.bone("body", None, HEAD_PIVOT)
    g.bone("neck", "body", HEAD_PIVOT)
    z = START
    g.bone("sn", "neck", HEAD_PIVOT)
    tube(g, "sn", (0, NECK_Y, START - SEG - 4), radius(0) * 0.985, SEG + OVER, 0, 12)
    parent = "neck"
    part = limb()
    for i in range(COUNT):
        name, r = f"b{i}", radius(i) - 0.03 * (i % 2)
        g.bone(name, parent, (0, NECK_Y, z))
        k = r / RADIUS
        skin = name
        if i < SKIN_SEGS:
            skin = g.bone(f"s{i}", name, (0, NECK_Y, z))
        tube(g, skin, (0, NECK_Y, z), r, SEG + max(3.0, OVER * k), i % 2, 12 if r > 9 else 8)
        if i >= 1:
            h, v = 23 * (0.45 + 0.55 * k), i % 3
            for sx in (1, -1):
                at = (0, NECK_Y + r * 0.9, z)
                g.box(skin, (sx * (0.08) - 0.05, at[1] - h * 0.16, z - 1), (0.1, h * 1.16, SEG + 15), CREST[v], rot=(0, 0, sx * (12 + 3 * (i % 2))), pivot=at,
                      only=("east", "west"), dens=1.5, keep=True, twin=True, share=("crest", v), design=((-0.05, -4, -1), (0.1, 29, 33)))
        for n, (at, sx) in LEGS.items():
            if at == i:
                kind = "front" if n < 2 else "rear"
                rest = LIMB_REST[kind]
                p = (sx * r * 0.80, NECK_Y - r * 0.42, z + 8)
                size = 1.34 if n < 2 else 1.42
                names = {"upper": f"leg{n}", "fore": f"leg{n}k", "paw": f"leg{n}f"}
                for b, (bone, par, py) in enumerate((("upper", name, 0), ("fore", f"leg{n}", -26), ("paw", f"leg{n}k", -51))):
                    rx, ry, rz = rest[b]
                    g.bone(names[bone], par, (p[0], p[1] + py * size, p[2]), (rx, sx * ry, sx * rz))
                g.stamp(part, p, size, names, "limb")
                g.bone(f"leg{n}t", f"leg{n}", (p[0], p[1] - 24 * size, p[2] + 6 * size), (-62, 0, 0))
                card(g, f"leg{n}t", (p[0], p[1] - 24 * size, p[2] + 6 * size), 15, -23, 3, ELBOW_TUFT, ("elbow", 0), axis="y")
        parent, z = name, z + SEG
    cards = plume()
    covers(g)
    for k in range(PLUMES):
        roll = k * 360 / PLUMES
        name = f"tuft{k}"
        at = (0, NECK_Y, z - 6)
        g.bone(name, parent, at, (15 if k % 2 else 8, 0, roll))
        card(g, name, at, 30, -8, 34, cards[k % 2], ("plume", k % 2, 0))
        g.bone(name + "t", name, (0, NECK_Y, z + 28))
        card(g, name + "t", at, 30, 34, 70, cards[k % 2], ("plume", k % 2, 1))
    return g


@lru_cache(maxsize=None)
def built():
    head, body = head_model(), body_model()
    return Sheet(((1024, 1024),)).add(head, body).bake(), head, body


def limb_paint(t):
    P = t.P
    flat_on = np.abs(t.n[:, 0]) > 0.5
    across = np.where(flat_on, P[:, 2] + 40.7, P[:, 0])
    s, e, cc, rr = scale_field(across / 1.62, -P[:, 1] / 1.36)
    tone = hash1(cc * 31 + rr * 17, 9) - 0.5
    outer = np.clip((np.abs(P[:, 0]) - 4.2) / 4, 0, 1)
    base = lerp(np.tile(col(AZURE["base"]), (len(P), 1)), col(BACK["base"]), 0.75 * outer)
    c = lerp(base * 0.70, base * 1.04, ease(s * 1.7))
    c = lerp(c, col(AZURE["light"]), 0.42 * ease((s - 0.42) * 2.4) * ease(e * 5))
    c = np.where((e < 0.13)[:, None], lerp(c, col(BACK["line"]), 0.7), c)
    return c * (1 + tone * 0.16 - 0.10 * (t.F == INDEX["down"]) - 0.06 * flat_on)[:, None]


FINGERS = ((-8.1, -1.7, 9, 1.0), (-6.0, -2.1, 0, 1.12), (-3.9, -1.7, -9, 1.0), (-4.2, 1.2, -26, 0.85))


def covers(g):
    g.box("body", (-4.5, 11.5, -2.5), (9, 13, 5), limb_paint, dens=1, keep=True)
    for sx, arm, leg in ((-1, "rightArm", "rightLeg"), (1, "leftArm", "leftLeg")):
        g.bone(arm, None, (sx * 5, 22, 0))
        g.bone(leg, None, (sx * 1.9, 12, 0))
        at = lambda x, w: x if sx < 0 else -x - w
        g.box(arm, (at(-8.45, 4.9), 11.5, -2.45), (4.9, 13.0, 4.9), limb_paint, dens=4, keep=True)
        g.box(arm, (at(-8.8, 5.6), 10.6, -2.95), (5.6, 3.4, 5.9), limb_paint, dens=4, keep=True)
        for x, z, roll, k in FINGERS:
            px, lean = (x, roll) if sx < 0 else (-x, -roll)
            y, dz = 10.9, z
            for w, ln, pitch, paint in ((1.7, 2.3, -16, limb_paint), (1.45, 2.0, -6, limb_paint), (1.15, 2.1, 6, claw_paint), (0.8, 2.0, 18, claw_paint),
                                        (0.4, 1.6, 30, claw_paint)):
                w, ln = w * k, ln * k
                g.box(arm, (px - w / 2, y - ln, dz - w / 2), (w, ln + 0.5, w), paint, rot=(pitch, 0, lean), pivot=(px, y, dz), dens=4, keep=True,
                      only=("north", "south", "east", "west", "down"))
                d = rot_matrix(pitch, 0, lean) @ np.array((0, -ln, 0))
                px, y, dz = px + d[0], y + d[1], dz + d[2]
        g.box(leg, ((-4.35, -0.45, -2.4) if sx < 0 else (-0.45, -0.35, -2.3)), ((4.8, 12.9, 4.8) if sx < 0 else (4.75, 12.7, 4.6)), limb_paint, dens=1, keep=True)


LOOK_CLAMP = 70
LOOK_PITCH = 0.55
LOOK_X = f"math.clamp(q.target_x_rotation, -{LOOK_CLAMP}, {LOOK_CLAMP}) * {LOOK_PITCH}"
NECK_FOLLOW = (0.4, 0.3, 0.2, 0.1)
NEAR = "q.distance_from_camera < 6"
YAW = {"hover": 90, "fast": 60, "step": 19, "rate": 0.8, "phase": 30}
PITCH = {"hover": 17, "fast": 11, "step": 33, "rate": 1.0, "phase": 0, "rest": 3.0}
BEND = 0.42
LAGS = COUNT // 2
PLUMES = 7


def ramp(i):
    return 0.0 if i < 0 else min(1.0, 0.1 + i * 0.12)


def joint(i, w):
    a, b = ramp(i), ramp(i - 1)
    p, k = math.radians(w["phase"] - i * w["step"]), math.radians(w["step"])
    re = a * math.cos(p) - b * math.cos(p + k)
    im = a * math.sin(p) - b * math.sin(p + k)
    return math.hypot(re, im), math.degrees(math.atan2(im, re))


def swing(i, w, var):
    amp, ph = joint(i, w)
    rate = f" * {w['rate']:g}" if w["rate"] != 1 else ""
    return f"math.sin(v.ph{rate} {'+' if ph >= 0 else '-'} {abs(ph):.1f}) * {amp:.3f} * {var}"


def body_rotations():
    out = {"neck": [LOOK_X, "q.target_y_rotation", "0"]}
    for i in range(COUNT):
        j = i // 2
        prev = LOOK_X if j == 0 else f"v.f{j - 1}"
        follow = f" - q.target_y_rotation * {NECK_FOLLOW[i]}" if i < len(NECK_FOLLOW) else ""
        rest = PITCH["rest"] * (ramp(i) - ramp(i - 1))
        out[f"b{i}"] = [f"{swing(i, PITCH, 'v.ax')} + (v.f{j} - {prev}) * 0.5" + (f" + {rest:.2f}" if rest else ""),
                        f"{swing(i, YAW, 'v.ay')} - v.bend * {BEND}{follow}", "0"]
    for n in LEGS:
        ph = n * 90
        out[f"leg{n}"] = [f"math.sin(v.ph * 1.3 + {ph}) * 11 * (1 - v.fast * 0.6) + v.fast * 62", "0", f"math.sin(v.ph * 0.9 + {ph}) * 5"]
        out[f"leg{n}k"] = [f"math.sin(v.ph * 1.3 + {ph + 50}) * 10 + v.fast * 14", "0", "0"]
        out[f"leg{n}f"] = [f"math.sin(v.ph * 1.3 + {ph + 110}) * 12 + v.fast * 46", "0", "0"]
        out[f"leg{n}t"] = [f"math.sin(v.ph * 1.4 + {ph}) * 9", f"math.sin(v.ph * 1.1 + {ph}) * 6", "0"]
    for k in range(PLUMES):
        out[f"tuft{k}"] = [f"math.sin(v.ph * 1.4 - {k * 40}) * 5 - v.fast * 3", f"math.sin(v.ph - {k * 30}) * 5", "0"]
        out[f"tuft{k}t"] = [f"math.sin(v.ph * 1.4 - {k * 40 + 70}) * 12", f"math.sin(v.ph * 1.2 - {k * 30 + 50}) * 9", "0"]
    return out


def head_rotations(roar=False):
    jaw = f"{ROAR_JAW} * v.open + math.sin(q.life_time * 2400) * 1.5" if roar else "math.sin(v.ph * 0.9) * 1.6 + 1.6"
    flare = " + v.open * 16" if roar else ""
    out = {"skull": [f"{LOOK_X} - q.target_x_rotation", "0", "0"], "jaw": [jaw, "0", "0"],
           "tongue": [f"math.sin(v.ph * 1.1) * 1.5{' - v.open * 5' if roar else ''}", "math.sin(v.ph * 0.9) * 2", "0"],
           "beard": [f"math.sin(v.ph * 1.2) * 5 - v.fast * 22{f' - {ROAR_JAW * 0.4:g} * v.open' if roar else ''}", "math.sin(v.ph * 0.9 + 40) * 3", "0"]}
    for k in range(len(BEARD_ROOTS)):
        out[f"beard{k}"] = [f"math.sin(v.ph * 1.4 - {k * 50}) * 6", "0", f"math.sin(v.ph * 1.1 - {k * 65}) * 5"]
    for tag, k0, sx in (("l", 0, 1), ("r", 90, -1)):
        for k in range(WHISKERS):
            amp = 3 + k * 1.1
            back = f" - v.fast * {sx * (26 if k == 0 else 3)}"
            out[f"whisker_{tag}{k}"] = [f"math.sin(v.ph * 1.6 - {k * 40 + k0}) * {amp:.1f}", f"math.sin(v.ph * 1.1 - {k * 32 + k0}) * {amp:.1f}{back}", "0"]
        for k in range(len(FINS)):
            out[f"fin_{tag}{k}"] = [f"math.sin(v.ph * 1.2 + {k0 + k * 60}) * 3", f"{sx} * (math.sin(v.ph * 1.4 + {k * 70}) * 6 - v.fast * 14{flare})", "0"]
        for k in range(2):
            out[f"brow_{tag}{k}"] = [f"math.sin(v.ph * 1.4 + {k0 + k * 50}) * 5 - v.fast * 7", f"math.sin(v.ph * 1.1 + {k0 + k * 40}) * 5", "0"]
    for k in range(len(MANE_RING)):
        out[f"mane{k}"] = [f"math.sin(v.ph * 1.4 - {k * 45}) * 4 - v.fast * 9{flare}", "0", f"math.sin(v.ph * 0.9 - {k * 35}) * 3"]
        out[f"mane{k}t"] = [f"math.sin(v.ph * 1.4 - {k * 45 + 60}) * 10", f"math.sin(v.ph * 1.1 - {k * 30}) * 7", "0"]
    return out


RAGE = "q.is_item_name_any('slot.armor.head', 0, 'truepiece:seiryu_dragon_roar')"
FLY_PRE = [
    "v.spd = math.lerp(v.spd ?? 1, 1 + math.min(q.ground_speed, 24) * 0.06, math.min(1, q.delta_time * 3));",
    "v.ph = math.mod((v.ph ?? 0) + q.delta_time * 130 * v.spd, 7200);",
    "v.fast = math.lerp(v.fast ?? 0, math.clamp((q.ground_speed + math.abs(q.vertical_speed) - 1.5) / 8, 0, 1),"
    " math.min(1, q.delta_time * 1.6));",
]
ROAR_PRE = FLY_PRE + ["v.open = math.min(1, (v.open ?? 0) + q.delta_time * 7);"]
BODY_PRE = FLY_PRE + [
    f"v.rage = math.lerp(v.rage ?? 0, {RAGE}, math.min(1, q.delta_time * 4));",
    f"v.ay = {YAW['hover']} - v.fast * {YAW['hover'] - YAW['fast']} + v.rage * 8;",
    f"v.ax = {PITCH['hover']} - v.fast * {PITCH['hover'] - PITCH['fast']} + v.rage * 5;",
    "v.yaw = q.body_y_rotation;",
    "v.dy = v.yaw - (v.lyaw ?? v.yaw);",
    "v.dy = v.dy > 180 ? v.dy - 360 : (v.dy < -180 ? v.dy + 360 : v.dy);",
    "v.lyaw = v.yaw;",
    "v.rate = q.delta_time > 0 ? v.dy / q.delta_time : 0;",
    "v.bend = math.lerp(v.bend ?? 0, math.clamp(v.rate * 0.05, -8, 8), math.min(1, q.delta_time * 3));",
    "v.pitch = math.lerp(v.pitch ?? 0, math.clamp(-q.vertical_speed * 2.2, -32, 32), math.min(1, q.delta_time * 3));",
] + [f"v.f{i} = math.lerp(v.f{i} ?? 0, {'v.pitch' if i == 0 else f'v.f{i - 1}'}, math.min(1, q.delta_time * 7));" for i in range(LAGS)]
NEAR_HEAD = [f"mane{k}" for k in range(len(MANE_RING))] + [f"fin_{t}{k}" for t in "lr" for k in range(len(FINS))] + ["horn_l0", "horn_r0"]
NEAR_BODY = ["sn"] + [f"s{i}" for i in range(SKIN_SEGS)] + ["leg0", "leg1"]


def animations():
    hide = {"scale": 0}
    rot = lambda bones: {b: {"rotation": r} for b, r in bones.items()}
    body = rot(body_rotations())
    limbs = ("body", "rightArm", "leftArm", "rightLeg", "leftLeg")
    sets = {"head": rot(head_rotations()), "roar": rot(head_rotations(True)), "body": body, "head_fp": {"head": hide},
            "body_fp": {b: hide for b in ("body", "rightLeg", "leftLeg")}, "head_near": {b: hide for b in NEAR_HEAD},
            "body_near": {b: hide for b in NEAR_BODY}, "head_ui": {"head": hide}, "body_ui": {b: hide for b in limbs}}
    return {f"animation.truepiece.dragon.{k}": {"loop": True, "bones": v} for k, v in sets.items()}
