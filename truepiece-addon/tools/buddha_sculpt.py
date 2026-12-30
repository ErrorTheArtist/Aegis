import math
from functools import lru_cache

import numpy as np

import buddha_face as BF
import nika_bound as NB
import tp_form as TF
from tp_form import FINE, U, disc, flip, peaks, put, strokes
from tp_sculpt import INDEX, Blob, Model, Sheet, both, col, lerp, noise, rot_matrix, tones, toon

GOLD, PALE, OLIVE, INK = BF.GOLD, BF.PALE, BF.OLIVE, BF.INK
CURLS = (0.0, 113.6, 1.8), (20.0, 22.6, 19.0)


def head_model():
    g = Model("geometry.truepiece.buddha_head", 1.6, (4, 4), (0, 2, 0))
    g.probe, g.cap = 0.06, 130
    g.bone("head", None, (0, 96, 0))
    f = BF.face()
    f.core(g, "head", (-18.34, 93.42, -18.34), (36.68, 37.2, 36.48))
    f.relief(g, "head")
    mop = [Blob((0, 114, 3.0), (22.0, 22.4, 20.4), tag="mop")]
    dark = lambda t: BF.tress(np.arctan2(t.P[:, 0], t.P[:, 2]) * 14, t.P[:, 1], t.P)
    g.loft("head", mop, 97, 114, dark, step=3.1, cost=6.0, most=4, least=1.0, phase=0.25, clip=(-3.0, 99), **FINE)
    g.loft("head", mop, 114, 124, dark, step=3.4, cost=6.0, most=4, least=1.0, phase=0.0, clip=(-14.0, 99), **FINE)
    g.loft("head", [Blob((0, 122.5, 1.0), (21.0, 13.4, 21.0), tag="cap")], 122, 136, dark, step=2.8, cost=6.0, most=4, least=1.0, phase=0.47, **FINE)
    BF.bangs(g)
    BF.curls(g, "head", *CURLS, lambda p: p[1] > 95 and p[2] > (-15.5 if p[1] > 122 else 0.5 if p[1] < 117 else -9.0))
    BF.ears(g)
    return g.shrunk(U)


def gilt(blobs, cut=None, pal=GOLD, line=0.5, bias=0.0):
    def extra(t, n, c, gap, who, tags):
        return cut(t, n, c) if cut else c
    return toon(blobs, pal, line=line, soft=2.6, extra=extra, up=0.97, contour=0.85, bias=bias - 0.10)


def gleam(blobs, seed=1, pal=OLIVE, spare=GOLD, rim=0.0, count=3.0, length=0.10):
    def extra(t, n, c, gap, who, tags):
        P = t.P
        about = np.sign(P[:, 0]) * (28 if P[:, 1].mean() > 45 else 10)
        a = np.arctan2(P[:, 0] - about, P[:, 2] + 0.01) / (2 * math.pi) * count
        cell = np.floor(a + seed * 0.37)
        w = np.abs(np.mod(a + seed * 0.37 + 0.13 * np.sin(P[:, 1] * length + cell * 2.0), 1.0) - 0.5) * 2
        reach = 0.5 + 0.5 * np.sin(P[:, 1] * 0.21 + cell * 2.4 + seed)
        c = put(c, w < 0.20 * np.clip(reach * 1.6 - 0.5, 0, 1), spare["base"])
        if rim:
            c = put(c, n[:, 0] * np.sign(P[:, 0]) > rim, spare["base"])
        return c
    return toon(blobs, pal, line=0.5, soft=2.4, extra=extra, up=0.97, contour=0.8)


SLIM = [Blob((0, 82, 0), (25.5, 21, 15.0), (3, 0, 0), tag="ribs"), Blob((0, 60, 0), (22.0, 20, 13.4), tag="waist"), Blob((0, 100, 1), (12.5, 8, 11), tag="neck")]
SLIM += both([Blob((11.0, 84, -8.6), (12.6, 9.2, 7.4), (0, 0, 7), tag="pec"), Blob((15.4, 62, -3.6), (6.2, 12, 8.6), (0, 0, -8), tag="oblique")])
SLIM += both([Blob((5.8, 64, -8.2), (6.2, 15, 6.2), tag="abs")])
HUGE = [Blob((0, 84, 1), (35.5, 19, 20.5), tag="chest"), Blob((0, 58, -4.5), (38.5, 28, 29.5), tag="belly"), Blob((0, 100, 1), (15, 9, 12), tag="neck")]
HUGE += both([Blob((15.6, 83.0, -15.0), (17.8, 12.6, 12.0), (0, 0, 5), tag="pec"), Blob((21, 97, 2), (16, 8, 13), (0, 0, 18), tag="trap")])


def throat(t, c, top, low, half):
    x, y = np.abs(t.P[:, 0]), t.P[:, 1]
    front = t.P[:, 2] < 0
    c = put(c, front & (x < half * np.clip((y - low) / (top - low), 0, 1) ** 0.8), OLIVE["base"])
    return np.where(front[:, None], strokes(c, x, y, [((half + 6, top + 2, 0.4), (half + 2.4, (top + low) / 2 + 2, 1.5), (half * 0.55, low + 0.5, 0.05)),
                                                      ((half + 14, top - 2, 0.4), (half + 8, (top + low) / 2 - 1, 1.4), (half + 1.5, low - 3, 0.05))], OLIVE["base"]), c)


def slim_marks(t, n, c):
    x, y = np.abs(t.P[:, 0]), t.P[:, 1]
    front = (t.P[:, 2] < -2)
    edge, k, v, seam, side = TF.rows_of(x, y, (76.0, 69.0, 62.0, 55.0, 45.0), (0.9, 0.4, 0.1, -0.2, 0.0), 11.0)
    on = front & (t.F == INDEX["north"]) & (y < edge[:, 0]) & (x < 11.6)
    m = put(c, (x < 0.7) | (seam < 0.8) | (side < 0.7), OLIVE["base"])
    m = put(m, (x > 6.5 + 2.4 * v) & (v < 0.55), OLIVE["base"])
    c = np.where(on[:, None], m, c)
    moon = (disc(x, y, 11.6, 82.6, 9.4, 7.4) < 1) & (disc(x, y, 13.6, 85.0, 9.2, 7.2) > 1)
    c = put(c, front & moon, OLIVE["base"])
    flank = (x > 14) & (y < 72) & (np.abs(np.mod(y - 0.5 * x, 7.0) - 3.5) < 2.4 * np.clip((x - 14) / 7, 0, 1))
    c = put(c, front & flank, OLIVE["base"])
    return throat(t, c, 104, 87, 8.0)


def huge_marks(t, n, c):
    x, y, z = np.abs(t.P[:, 0]), t.P[:, 1], t.P[:, 2]
    front = z < 2
    moon = (disc(x, y, 14.6, 81.4, 12.4, 9.6) < 1) & (disc(x, y, 17.6, 84.0, 11.6, 9.0) > 1)
    c = put(c, front & moon, OLIVE["base"])
    top = 71.0 - 0.0035 * (x - 6) ** 2 - 2.4 * np.exp(-(x / 2.6) ** 2)
    wall = 31.0 - 0.018 * (y - 57) ** 2 - 9.0 * peaks(y / 8.6 + 0.2, 7, 1.6, 0.6)
    c = put(c, front & (y < top) & (x < wall), OLIVE["base"])
    c = np.where(front[:, None], strokes(c, x, y, [((4.0, 74.6, 0.1), (13.0, 72.4, 1.1), (24.0, 74.8, 1.2), (31.0, 81.0, 0.05))], OLIVE["base"]), c)
    shine = [((23.5, 65.5, 0.05), (18.0, 60.5, 1.0), (10.0, 58.0, 0.7), (3.0, 58.6, 0.05)), ((24.5, 58.0, 0.05), (18.0, 52.4, 1.2), (8.0, 50.0, 0.05)),
             ((22.0, 49.4, 0.05), (14.0, 45.2, 1.1), (4.0, 44.4, 0.05))]
    c = np.where((front & (y < top - 1.0))[:, None], strokes(c, x, y, shine, GOLD["base"]), c)
    back = (z > 4) & (t.F == INDEX["south"])
    c = put(c, back & (np.abs(x - 3.0 - 0.5 * np.sin(y * 0.2)) < 1.2 * np.clip((92 - y) / 20, 0, 1)), OLIVE["base"])
    return throat(t, c, 104, 86, 9.0)


def wound(blobs, half, deep, seed):
    def extra(t, n, c, gap, who, tags):
        P = t.P
        a = np.arctan2(P[:, 0] / half, P[:, 2] / deep)
        pull = np.abs(np.mod(a * 1.9 + seed + 0.13 * who + 0.05 * P[:, 1], 1.0) - 0.5) * 2
        c = put(c, pull < 0.10, GOLD["deep"])
        c = put(c, (pull > 0.10) & (pull < 0.20), GOLD["light"])
        return put(c, gap < 0.62, INK)
    return toon(blobs, GOLD, line=0.62, soft=1.6, extra=extra, up=0.98, contour=1.0, bias=-0.06)


def wraps(count, y0, gap, half, high, deep, z):
    return [Blob((0.8 * math.sin(i * 2.2), y0 + gap * i, z), (half + 1.2 * math.sin(i * 1.7 + 0.5) - 0.32 * abs(i - count / 2.6) ** 1.5, high, deep + 0.8 * math.cos(i * 2.1)),
                 (0, 0, 2.6 * math.sin(i * 1.9 + 0.4)), tag=f"wrap{i}") for i in range(count)]


def twist(root, ln, half):
    def f(t):
        q = t.P - col(root)
        s = -q[:, 1] / ln
        r = np.hypot(q[:, 0], q[:, 2] * 0.7)
        w = np.mod(q[:, 1] / 5.4 + 0.16 * q[:, 0] + 0.10 * q[:, 2], 1.0)
        c = tones(GOLD, 0.74 - 0.5 * np.abs(w - 0.45))
        c = put(c, w > 0.84, INK)
        return put(c, (s > 0.74) & (s < 0.83), OLIVE["base"])
    return f


def tails(g, at, spec):
    x, y, z = at
    for i, (dx, ln, r, tilt) in enumerate(spec):
        name, root = f"tail{i}", (x + dx, y, z + 0.7 * i)
        g.bone(name, "body", root, (-4, 0, tilt))
        rope = [Blob((root[0], y - ln * 0.36, root[2]), (r, ln * 0.52, r * 0.8), tag="rope"), Blob((root[0], y - ln * 0.88, root[2]), (r * 1.5, ln * 0.14, r * 1.05), tag="end")]
        g.loft(name, rope, y - ln, y + 1, twist(root, ln, r), step=3.2, cost=3.0, most=3, least=0.8, phase=0.083 + 0.25 * i, **FINE)


TROUSERS = [Blob((-9.2, 43, 0), (13.4, 12, 14.2), tag="hip"), Blob((-9.8, 29, -0.4), (13.6, 17.0, 14.0), tag="thigh"), Blob((-9.2, 14, 0.4), (12.0, 8.0, 13.0), tag="cuff")]
LOAFER = [Blob((-9.0, 3.4, -3.2), (11.0, 5.6, 14.4), tag="shoe"), Blob((-9.0, 2.6, -12.0), (9.4, 4.6, 7.4), tag="toe")]
WIDE = [Blob((-10.6, 44, 0), (17.0, 13, 17.4), tag="hip"), Blob((-12.4, 29, -1.0), (16.4, 17.0, 16.4), tag="thigh"), Blob((-10.6, 14.5, 0.2), (13.4, 9.0, 14.0), tag="cuff")]


def polish(blobs):
    def cut(t, n, c):
        x, y, z = np.abs(t.P[:, 0]) - 9, t.P[:, 1], t.P[:, 2]
        up = (t.F == INDEX["up"]) | (y > 5.2)
        c = put(c, up & (np.abs(z + 5.4 - 0.05 * x ** 2) < 1.5), GOLD["base"])
        c = put(c, (z < -9) & (np.hypot(x - 1.5, (z + 13) * 0.7) < 3.4) & up, GOLD["base"])
        return put(c, y < 0.9, GOLD["shade"])
    return gilt(blobs, cut, OLIVE)


def legs(g, pants, skin_seed):
    for sx, bone in ((-1, "rightLeg"), (1, "leftLeg")):
        g.bone(bone, None, (sx * 7.6, 48, 0))
        cloth, shoe = flip(pants, sx), flip(LOAFER, sx)
        dark, black = gleam(cloth, skin_seed + sx, count=5.0, length=0.13), polish(shoe)
        g.box(bone, *NB.THIGHS[sx], dark)
        g.box(bone, *NB.FEET[sx], NB.split(dark, black, 7.6))
        g.loft(bone, cloth, 7.4, 48, dark, step=3.4, cost=6.0, most=4, least=1.0, phase=NB.PHASE[f"leg{sx}"], **FINE)
        g.loft(bone, shoe, -1.8, 8.8, black, step=2.2, cost=4.0, most=4, least=1.0, phase=NB.PHASE[f"shin{sx}"], **FINE)


SMALL_ARM = [Blob((-24.6, 88, 0), (13.4, 12.4, 13.8), tag="delt"), Blob((-24.8, 72, -2.4), (11.4, 12.6, 11.0), tag="biceps"), Blob((-24.8, 71, 3.0), (11.2, 13.2, 10.6), tag="triceps"),
             Blob((-24.8, 54, 0), (11.6, 13.0, 11.8), tag="fore")]
BIG_ARM = [Blob((-30.0, 88, 0), (17.0, 15.0, 17.0), tag="delt"), Blob((-31.0, 73, -3), (14.0, 14.6, 13.0), tag="biceps"), Blob((-31.4, 72, 4), (14.0, 15.4, 12.0), tag="triceps"),
           Blob((-30.6, 54, 0), (14.4, 16.0, 14.4), tag="fore"), Blob((-29.6, 42, 0), (11.6, 8.0, 11.8), tag="wrist")]
SMALL_FIST = TF.sized(NB.FIST, (-39.6, 22, -0.5), 0.62, (-24.7, 40.6, -0.4))
BIG_FIST = TF.sized(NB.FIST, (-39.6, 22, -0.5), 0.86, (-29.8, 26.0, -0.4))
PALM_K = 0.80
PALM = [Blob((-29.0, 26.5, -0.6), (13.4, 13.6, 6.4), tag="palm"), Blob((-36.6, 24.0, -3.4), (6.0, 9.4, 4.6), (0, 0, -14), tag="heel"), Blob((-22.6, 24.5, -3.0), (5.6, 9.6, 4.2), (0, 0, 8), tag="edge")]
FINGERS = ((-38.4, 17.0, 3.0, 17.5, -7), (-31.8, 15.0, 3.2, 20.0, -2), (-25.0, 15.0, 3.1, 18.6, 3), (-18.6, 17.4, 2.7, 14.6, 9))


def knuckled(blobs, pal, k, at):
    base = toon(blobs, pal, line=0.5, soft=2.0, up=0.95, contour=0.85)
    seams = np.array([z * k - 0.1 for z, _ in NB.KNUCKLES])
    foot = at[1] - 22 * k + 14.5 * k + 1.0

    def f(t):
        c = base(t)
        x, y, z = np.abs(t.P[:, 0]), t.P[:, 1], t.P[:, 2]
        d = np.min(np.abs(z[:, None] - seams[None, :]), axis=1)
        low = (t.F == INDEX["down"]) & (y < foot) & (x > abs(at[0]) - 15 * k)
        c = np.where(low[:, None], tones(pal, 0.78 - 0.11 * d / k), c)
        c = put(c, low & (d > 2.9 * k), INK)
        shine = np.exp(-(((x - abs(at[0]) - 10.4 * k) / 2.6) ** 2 + ((y - foot + 1) / 3.0) ** 2 + (d / 1.6) ** 2))
        return lerp(c, col(pal["light"]), np.clip(shine, 0, 1) * 0.7)
    return f


def palm_paint(t):
    x, y = t.P[:, 0], t.P[:, 1]
    front = t.F == INDEX["north"]
    v = 0.64 + 0.24 * TF.bump(x, y, -36.4, 24, 4.4, 7) + 0.20 * TF.bump(x, y, -22.8, 24, 4.0, 7) - 0.22 * TF.bump(x, y, -29.4, 24, 3.4, 5) + 0.14 * TF.bump(x, y, -29, 34, 9, 2.4)
    c = np.where(front[:, None], tones(PALE, v), tones(GOLD, 0.52 + 0.1 * (t.F == INDEX["up"])))
    creases = [((-41.0, 33.0, 0.1), (-34.4, 31.0, 0.55), (-32.6, 24.0, 0.6), (-34.0, 15.4, 0.1)), ((-38.8, 34.8, 0.1), (-30.0, 31.6, 0.5), (-20.6, 26.0, 0.1)), ((-33.0, 36.6, 0.1), (-25.4, 36.4, 0.45), (-18.6, 32.6, 0.1))]
    return np.where(front[:, None], strokes(c, x, y, creases, PALE["line"], 0.85), c)


def finger_paint(ln):
    def f(t):
        y, z = t.P[:, 1], t.P[:, 2]
        front = t.F == INDEX["north"]
        c = np.where(front[:, None], tones(PALE, 0.70 - 0.05 * np.abs(t.P[:, 0])), tones(GOLD, np.full(len(y), 0.50)))
        joint = np.minimum(np.abs(y + ln * 0.36), np.abs(y + ln * 0.68))
        c = put(c, joint < 0.42, PALE["line"])
        return put(c, np.abs(t.P[:, 0]) > 2.9, PALE["deep"])
    return f


def open_hand(g, bone):
    g.loft(bone, PALM, 13, 40, palm_paint, step=2.6, cost=4.0, most=4, least=1.0, phase=0.166, dens=1.8, **FINE)
    for i, (x, y, r, ln, lean) in enumerate(FINGERS):
        cuts = ((1.0, 0.0, 0.40), (0.94, 0.38, 0.72), (0.84, 0.70, 0.95), (0.56, 0.93, 1.02))
        for j, (w, a, b) in enumerate(cuts):
            g.box(bone, (x - r * w, y - ln * b, -1.0 - r * w * 0.8 + 0.05 * j - 0.13 * (i % 2)), (2 * r * w, ln * (b - a), 1.7 * r * w + 0.24 * (i % 2)), finger_paint(ln), rot=(0, 0, lean), pivot=(x, y, -0.6),
                  design=((-3 * w, -ln * b, -2.4 * w), (6 * w, ln * (b - a), 4.8 * w)), dens=2.0, keep=True)
    for j, (w, a, b) in enumerate(((1.0, 0.0, 0.52), (0.92, 0.50, 0.94), (0.6, 0.92, 1.04))):
        r, ln = 3.5, 15.0
        g.box(bone, (-41.0 - r * w, 27.0 - ln * b, -4.9 - r * w * 0.8 + 0.30 * j), (2 * r * w, ln * (b - a), 1.8 * r * w), finger_paint(ln), rot=(0, 0, -38), pivot=(-41.0, 28.0, -3.6),
              design=((-3 * w, -ln * b, -2.4 * w), (6 * w, ln * (b - a), 4.8 * w)), dens=2.0, keep=True)


CORE = {-1: ((-33.85, 46.2, -9.42), (19.35, 51.55, 18.753)), 1: ((14.4, 46.2, -9.42), (19.25, 51.55, 18.753))}


def arms(g, blobs, tone, hands, low):
    for sx, bone in ((-1, "rightArm"), (1, "leftArm")):
        g.bone(bone, None, (sx * 20, 88, 0))
        arm = flip(blobs, sx)
        skin = tone(arm, sx)
        g.box(bone, *CORE[sx], skin)
        g.loft(bone, arm, low, 103, skin, step=3.4, cost=6.0, most=4, least=1.0, phase=0.416, **FINE)
        hands(g, bone, sx)


CAPE = [Blob((0, 77, 10.4), (24.5, 33, 7.4), tag="back"), Blob((0, 56, 11.4), (26.5, 26, 7.0), tag="back")]
CAPE += both([Blob((22.0, 99.6, 1.0), (18.6, 7.6, 17.6), (0, 0, -16), tag="cap"), Blob((13.0, 100.6, 2.0), (11.0, 6.6, 15.6), (0, 0, 18), tag="collar")])


def coat_paint(blobs, seed=0, count=17, low=30.0, rim=None):
    def extra(t, n, c, gap, who, tags):
        P = t.P
        a = np.arctan2(P[:, 0], P[:, 2] + 0.01) / (2 * math.pi) * count + seed
        w = np.abs(np.mod(a + 0.16 * np.sin(P[:, 1] * 0.10 + np.floor(a) * 1.7), 1.0) - 0.5) * 2
        reach = 0.35 + 0.65 * np.abs(np.sin(np.floor(a) * 2.3 + 0.7))
        near = np.clip(1 - (P[:, 1] - low) / (52 * reach), 0, 1)
        c = put(c, (w < 0.42 * near) & (P[:, 1] < 94), GOLD["base"])
        lick = np.clip((P[:, 1] - 88) / 12, 0, 1)
        s = np.abs(np.mod(P[:, 2] / 11.0 + 0.03 * np.abs(P[:, 0]), 1.0) - 0.5) * 2
        c = put(c, (P[:, 1] > 92) & (s < 0.34 * lick * np.clip((np.abs(P[:, 0]) - 16) / 16, 0, 1)), GOLD["base"])
        return put(c, P[:, 1] < low + 1.8, GOLD["base"])
    return toon(blobs, OLIVE, line=0.5, soft=2.4, extra=extra, up=0.97, contour=0.7)


def cuff(g, bone, at, w, h, d, front=-1):
    x, y, z = at
    gold, dark = plainly(GOLD), plainly(OLIVE)
    g.box(bone, (x - w / 2, y, z - d / 2), (w, h, d), gold, keep=True)
    g.box(bone, (x - w / 2 - 0.5, y + h * 0.30, z - d / 2 - 0.5), (w + 1.0, h * 0.40, d + 1.0), dark, keep=True)
    g.box(bone, (x - 1.8, y + h * 0.30 + 0.3, z + (d / 2 + 0.2 if front > 0 else -d / 2 - 1.4)), (3.6, h * 0.40 - 0.6, 1.2), plainly(PALE), keep=True)


def plainly(pal):
    lift = np.array([0.56, 0.56, 0.56, 0.56, 0.80, 0.24])
    return PLAIN.setdefault(id(pal), lambda t: tones(pal, lift[t.F] + 0.10 * (noise(t.P, 2.0, 5) - 0.5)))


PLAIN = {}


def golden_model():
    g = Model("geometry.truepiece.buddha_body", 1.35, (4.5, 4), (0, 1.4, 0))
    g.probe, g.cap = 0.06, 90
    g.bone("body", None, (0, 96, 0))
    skin = gilt(SLIM, slim_marks)
    g.box("body", (-17.13, 46.3, -9.85), (34.48, 52.06, 19.7), skin, keep=True, dens=0.5)
    g.loft("body", SLIM, 47, 107, skin, step=2.8, cost=5.0, most=5, least=1.0, phase=0.0, **FINE)
    sash = wraps(3, 42.4, 5.4, 26.6, 5.2, 18.8, 0.6)
    g.loft("body", sash, 37.6, 58.6, wound(sash, 26, 18, 0.7), step=1.8, cost=5.0, most=4, least=1.0, phase=0.25, **FINE)
    tails(g, (-8.0, 46.0, -20.4), ((0.0, 30.0, 3.0, 7), (6.6, 25.0, 2.7, -8)))
    arms(g, SMALL_ARM, lambda b, sx: gilt(b, arm_marks(sx)), small_hands, 44)
    legs(g, TROUSERS, 3)
    g.bone("cape", "body", (0, 101, 8))
    cape = coat_paint(CAPE, 0, 17, 31.0)
    g.loft("cape", [b for b in CAPE if b.tag == "back"], 31, 100, cape, step=3.6, cost=6.0, most=5, least=1.0, phase=0.333, **FINE)
    g.loft("body", [b for b in CAPE if b.tag != "back"], 90, 110, cape, step=2.6, cost=5.0, most=6, least=1.0, phase=0.25, **FINE)
    for sx, tag in ((-1, "r"), (1, "l")):
        name = f"sleeve_{tag}"
        g.bone(name, "cape", (sx * 27, 97, 17), (0, 0, sx * 7))
        arm = [Blob((sx * 28.0, 80, 17.6), (10.0, 20.0, 5.0), tag="up"), Blob((sx * 28.4, 60, 18.0), (9.0, 14.0, 4.6), tag="low")]
        g.loft(name, arm, 51, 99, gleam(arm, 5 + sx, count=5.0), step=3.6, cost=4.0, most=3, least=1.0, phase=0.083 + 0.166 * (sx > 0), **FINE)
        cuff(g, name, (sx * 28.4, 44.5, 18.0), 19.4, 9.0, 11.4, front=1)
    return g.shrunk(U)


def arm_marks(sx):
    def f(t, n, c):
        x, y, z = t.P[:, 0] - sx * 25, t.P[:, 1], t.P[:, 2]
        out = x * sx
        a = np.arctan2(z, out) / math.pi
        c = put(c, (np.abs(np.mod(a * 2.0 + 0.012 * y, 1.0) - 0.5) < 0.17 * np.abs(np.sin(y * 0.105 + 0.6))) & (y < 92) & (y > 46), OLIVE["base"])
        return c
    return f


def small_hands(g, bone, sx):
    fist = flip(SMALL_FIST, sx)
    g.loft(bone, fist, 29.6, 50, knuckled(fist, GOLD, 0.62, (-24.7, 40.6)), step=1.9, cost=3.0, most=5, least=0.75, phase=0.333, dens=2.0, **FINE)


def big_hands(g, bone, sx):
    if sx < 0:
        hand = Model("hand", 1.8)
        open_hand(hand, hand.bone("hand", None, (0, 0, 0)))
        return g.stamp(hand, (-30.0 * (1 - PALM_K), 8.33, -0.32), PALM_K, {"hand": bone})
    fist = flip(BIG_FIST, sx)
    g.loft(bone, fist, 11, 40, knuckled(fist, OLIVE, 0.86, (-29.8, 26.0)), step=2.3, cost=4.0, most=5, least=1.0, phase=0.333, dens=1.6, **FINE)


WING = ((-20, 102.0, 6.0, 9.0), (-36, 105.5, 8.0, 12.5), (-53, 104.0, 11.0, 14.0), (-68, 97.0, 13.0, 13.5), (-79, 85.0, 13.5, 11.8), (-87, 70.0, 12.5, 9.2), (-93, 54.0, 11.0, 6.0), (-98, 36.0, 9.0, 0.4))
WING_CUT = 17


def strip(points, n):
    p = np.array(points, float)
    q = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    out = []
    for u in np.linspace(0, len(p) - 1, n + 1):
        i = min(int(u), len(p) - 2)
        t = u - i
        a, b, c, d = q[i], q[i + 1], q[i + 2], q[i + 3]
        out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    return np.array(out)


def wing_paint(total, half):
    def f(t):
        s, v = t.P[:, 0] / total, t.P[:, 1]
        h = np.interp(s, np.linspace(0, 1, len(half)), half)
        c = tones(OLIVE, 0.54 + 0.05 * (noise(t.P, 3, 8) - 0.5))
        u = v / np.maximum(h, 0.3)
        for k, (at, start, stop, wide) in enumerate(((0.56, 0.08, 0.72, 0.17), (0.20, 0.22, 0.90, 0.16), (-0.18, 0.05, 0.66, 0.15), (-0.52, 0.30, 0.96, 0.17), (0.02, 0.62, 1.0, 0.13))):
            r = np.clip((s - start) / (stop - start), 0, 1)
            on = np.abs(u - at - 0.16 * np.sin(s * 7 + k * 1.3)) < wide * np.sin(math.pi * r) ** 0.8 * (0.55 + 0.45 * r)
            c = put(c, on & (r > 0) & (r < 1), GOLD["base"])
        edge = h - np.abs(v)
        c = put(c, edge < 1.7, GOLD["base"])
        c = put(c, (edge > 1.7) & (edge < 2.3), INK)
        side = ~np.isin(t.F, (INDEX["north"], INDEX["south"]))
        return put(c, side, GOLD["shade"])
    return f


def wing(g, sx, tag):
    pts = strip([(-sx * x, y, z, h) for x, y, z, h in WING], WING_CUT)
    name = g.bone(f"coat_{tag}", "body", (sx * 24, 103, 7))
    legs_ = np.linalg.norm(np.diff(pts[:, :2], axis=0), axis=1)
    run = np.concatenate([[0], np.cumsum(legs_)])
    paint = wing_paint(run[-1], pts[:, 3])
    fronts, backs = [], []
    for i in range(WING_CUT):
        a, b = pts[i], pts[i + 1]
        mid, ln, h = (a + b) / 2, legs_[i], max(a[3], b[3], 0.9)
        d = b[:2] - a[:2]
        ang = math.degrees(math.atan2(d[1], d[0]))
        spin = next(r for r in (ang, -ang) if abs((rot_matrix(0, 0, r) @ np.array((1.0, 0, 0)))[1] - d[1] / ln) < 1e-6)
        over = 1.4
        z0, z1 = mid[2] - 1.7 + 0.06 * i, mid[2] + 1.7 - 0.06 * i
        while any(abs(z0 - z) < 0.14 for z in fronts[-2:]):
            z0 -= 0.05
        while any(abs(z1 - z) < 0.14 for z in backs[-2:]):
            z1 += 0.05
        fronts.append(z0)
        backs.append(z1)
        thick = z1 - z0
        g.box(name, (mid[0] - ln / 2 - over, mid[1] - h, z0), (ln + 2 * over, 2 * h, thick), paint, rot=(0, 0, round(spin, 3)), pivot=tuple(mid[:3]),
              design=((run[i] - over, -h, -thick / 2), (ln + 2 * over, 2 * h, thick)), dens=1.7, keep=True,
              only=("north", "south", "up", "down") + (("east", "west") if i == WING_CUT - 1 else ()))


YOKE = both([Blob((27.0, 100.6, 3.0), (20.0, 9.4, 18.0), (0, 0, -8), tag="cap"), Blob((15.0, 102.0, 4.0), (12.0, 7.0, 16.0), (0, 0, 16), tag="collar")])
BACK = [Blob((0, 80, 16.6), (31.0, 30, 7.6), tag="back"), Blob((0, 60, 17.4), (30.0, 24, 7.0), tag="back")]


def horn(g, sx, tag):
    root, hip = (sx * 38, 100, 15.0), (sx * 38, 128, 15.0)
    low, high = f"sleeve_{tag}", f"sleeve_{tag}2"
    g.bone(low, "body", root, (0, 0, sx * -34))
    g.bone(high, low, hip, (0, 0, sx * 26))
    one = [Blob((root[0], 112, 15), (11.4, 22.0, 10.0), tag="low")]
    two = [Blob((root[0], 142, 15), (8.8, 24.0, 8.4), tag="high")]
    if (rot_matrix(0, 0, sx * -34) @ np.array((0, 1.0, 0)))[0] * sx < 0:
        g.by[low]["rotation"][2] *= -1
        g.by[high]["rotation"][2] *= -1
    g.loft(low, one, 94, 130, gleam(one, 2 + sx, rim=0.72, count=4.0), step=3.6, cost=4.0, most=3, least=1.0, phase=0.083 + 0.29 * (sx > 0), **FINE)
    g.loft(high, two, 126, 154, gleam(two, 6 + sx, rim=0.72, count=4.0), step=3.6, cost=4.0, most=3, least=1.0, phase=0.25 + 0.25 * (sx > 0), **FINE)
    cuff(g, high, (root[0], 152, 15), 18.6, 11.0, 17.8)


def great_model():
    g = Model("geometry.truepiece.buddha_great", 1.3, (6.5, 6), (0, 2.2, 0))
    g.probe, g.cap = 0.06, 90
    g.bone("body", None, (0, 96, 0))
    skin = gilt(HUGE, huge_marks)
    g.box("body", (-17.13, 46.3, -9.85), (34.48, 52.06, 19.7), skin, keep=True, dens=0.5)
    g.loft("body", HUGE, 32, 108, skin, step=2.8, cost=7.0, most=6, least=1.0, phase=0.0, **FINE)
    ropes = wraps(5, 33.0, 5.0, 39.6, 5.0, 30.6, -3.6)
    g.loft("body", ropes, 29.6, 56.4, wound(ropes, 39, 30, 1.3), step=1.8, cost=7.0, most=5, least=1.0, phase=0.25, **FINE)
    tails(g, (-9.0, 41.0, -35.4), ((0.0, 34.0, 4.0, 8), (9.0, 28.0, 3.5, -8)))
    arms(g, BIG_ARM, lambda b, sx: gleam(b, 1 + sx, rim=0.80, count=4.0), big_hands, 36)
    legs(g, WIDE, 7)
    yoke = coat_paint(YOKE + BACK, 0.4, 17, 38.0)
    g.loft("body", YOKE, 90, 112, yoke, step=2.8, cost=6.0, most=6, least=1.0, phase=0.333, **FINE)
    g.loft("body", BACK, 38, 104, yoke, step=3.8, cost=6.0, most=5, least=1.0, phase=0.166, **FINE)
    for sx, tag in ((-1, "r"), (1, "l")):
        wing(g, sx, tag)
        horn(g, sx, tag)
    return g.shrunk(U)


@lru_cache(maxsize=None)
def built():
    head, slim, great = head_model(), golden_model(), great_model()
    sizes = ((1024, 512), (1024, 1024))
    return Sheet(sizes).add(head, slim).bake(), head, slim, Sheet(sizes).add(great).bake(), great
