import math
from functools import lru_cache

import numpy as np

import nika_face as NF
import seiryu_dragon as SD
import tp_form as TF
from tp_form import FINE, U, flip, peaks, put
from tp_sculpt import INDEX, Blob, Model, Sheet, both, col, ease, hair, lerp, noise, plain, tones, toon

SKIN = NF.SKIN
HAKI = NF.HAKI
JET = NF.JET
RED = {"light": (255, 112, 84), "base": (222, 40, 50), "shade": (168, 20, 38), "deep": (110, 12, 28), "line": (60, 6, 16)}
GOLD = {"light": (255, 236, 140), "base": (244, 196, 62), "shade": (208, 146, 36), "deep": (152, 96, 24), "line": (88, 50, 16)}
BLUE = {"light": (120, 168, 240), "base": (62, 108, 200), "shade": (42, 76, 156), "deep": (28, 50, 112), "line": (14, 24, 62)}
FUR = {"light": (255, 255, 252), "base": (234, 234, 240), "shade": (202, 202, 216), "deep": (162, 162, 184), "line": (110, 108, 136)}
CLOUD = {"light": (255, 255, 255), "base": (236, 238, 246), "shade": (204, 206, 224), "deep": (178, 178, 206), "line": (186, 186, 214)}
PHASE = {"torso": 0.0, "belt": 0.25, "arm": 0.416, "fore": 0.166, "fist": 0.333, "leg-1": 0.083, "leg1": 0.166, "shin-1": 0.416, "shin1": 0.25, "hem-1": 0.333, "hem1": 0.0,
         "mop": 0.25, "crown": 0.0}
RIM = 1.15

TORSO = [Blob((0, 82, 0), (33, 21, 19.5), (3, 0, 0), tag="ribs"), Blob((0, 60, 0), (24.5, 21, 15.5), tag="waist"), Blob((0, 100, 2), (15, 9, 12), tag="neck")]
TORSO += both([Blob((14.6, 82.5, -12.2), (16.2, 11.6, 9.6), (0, 0, 7), tag="pec"), Blob((17, 98.5, 3.5), (18, 8.5, 12), (0, 0, 20), tag="trap"),
               Blob((25, 77, 4), (11, 20, 14.5), (0, 0, -10), tag="lat"), Blob((18.5, 61, -5), (7, 12.5, 9.4), (0, 0, -8), tag="oblique"),
               Blob((12, 83, 13), (14, 14.5, 8.0), tag="blade")])
TORSO += both([Blob((6.3, 63, -10.2), (7.0, 15.5, 7.0), tag="abs")])


def coat_edge(P, seed=3):
    x, y = np.abs(P[:, 0]), P[:, 1]
    back = P[:, 2] > 2
    base = np.where(back, np.interp(y, (46, 60, 74, 88, 98, 106), (46, 41, 31, 24, 19, 16)), np.interp(y, (50, 60, 70, 78, 86, 98, 106), (48, 40, 28, 21, 18.5, 17.5, 15)))
    fade = np.where(back, 1.0, 1 - 0.45 * ease((y - 88) / 9))
    lick = np.where(back, 13.0, 9.0) * fade * peaks(y / np.where(back, 7.4, 8.6) + 0.35 * np.sin(x * 0.18) + back * 0.5, seed, 2.3, 0.7) * ease((y - 54) / 14)
    return x - (base - lick)


def abs_lines(t, c):
    x, y = np.abs(t.P[:, 0]), t.P[:, 1]
    edge, k, v, seam, side = TF.rows_of(x, y, (74.6, 67.4, 60.2, 53.2, 44.0), (1.0, 0.4, 0.1, -0.2, 0.0), 12.6)
    lump = c * (0.90 + 0.17 * v - 0.10 * np.abs(x / 12.6 - 0.45))[:, None]
    lump = put(lump, (x < 0.55) | (seam < 0.58) | (side < 0.5), SKIN["line"], 0.6)
    lump = put(lump, (x < 1.4) & (np.abs(y - 55.8) < 1.5), SKIN["line"])
    on = (y < edge[:, 0]) & (x < 13.4) & (t.F == INDEX["north"]) & (t.P[:, 2] < -4)
    c = np.where(on[:, None], lump, c)
    u, w = t.P[:, 0] * 0.8, y - 81.5
    front = (t.P[:, 2] < -8) & (t.F == INDEX["north"])
    cross = front & (np.abs(w) < 8.6) & (np.minimum(np.abs(u - w), np.abs(u + w)) < 1.75 - 0.10 * np.abs(w))
    core = front & (np.abs(w) < 8.0) & (np.minimum(np.abs(u - w), np.abs(u + w)) < 0.85 - 0.06 * np.abs(w))
    return put(put(c, cross, (196, 112, 88)), core, (238, 168, 136))


def gloss(P, c, n, seed=1):
    a = np.arctan2(P[:, 0], P[:, 2] + 0.01)
    streak = np.mod(a * 2.6 + P[:, 1] * 0.10 + 0.6 * np.sin(P[:, 1] * 0.17 + a * 3) + noise(P, 9, seed), 1.0)
    return lerp(c, col(HAKI["light"]), 0.34 * ease(1 - np.abs(streak - 0.5) * 7) * np.clip(0.5 + n[:, 1], 0, 1))


def torso_paint():
    bare = toon(TORSO, SKIN, line=0.55, soft=3.0, up=0.95, contour=0.85, extra=lambda t, n, c, gap, who, tags: abs_lines(t, c))
    black = toon(TORSO, HAKI, line=0.5, soft=2.6, up=0.95, contour=0.8, bias=-0.10, extra=lambda t, n, c, gap, who, tags: gloss(t.P, c, n))

    def f(t):
        d = coat_edge(t.P)
        c = np.where((d > 0)[:, None], black(t), bare(t))
        c = put(c, np.abs(d - 0.1) < RIM, RED["base"])
        c = put(c, (d > -2.6) & (d < -RIM), (240, 142, 104), 0.7)
        return put(c, (d > RIM) & (d < RIM + 0.9), RED["deep"])
    return f


def haki_paint(blobs, licks=None, line=0.55, tint=True):
    def extra(t, n, c, gap, who, tags):
        P = t.P
        c = gloss(P, c, n, 4)
        if tint:
            c = put(c, gap < line * 0.62, RED["shade"], 0.9)
        if licks:
            y0, reach, sgn, seed = licks
            a = np.arctan2(P[:, 0] - np.sign(P[:, 0]) * 39, P[:, 2])
            e = sgn * (P[:, 1] - y0) - reach * peaks(a * 1.27 + 0.10 * np.sin(P[:, 1] * 0.35), seed, 1.3, 0.6)
            c = put(c, (e < 0) & (e > -5.0), HAKI["line"], 0.75)
            c = put(c, np.abs(e) < 1.0, RED["base"])
            c = put(c, (e > -2.0) & (e < -1.0), RED["deep"], 0.85)
        return c
    return toon(blobs, HAKI, line=line, soft=2.4, up=0.95, contour=0.9, extra=extra, bias=-0.10)


UPPER = [Blob((-37.0, 88.5, 0), (16.8, 14.6, 16.4), tag="delt"), Blob((-37.5, 74, -4.5), (13.0, 13.6, 11.5), tag="biceps"), Blob((-38, 73.5, 5), (13.0, 14.5, 10.5), tag="triceps"),
         Blob((-25.0, 74, 0), (15.2, 33, 15.0), tag="inner")]
FORE = [Blob((-38.8, 54.5, -1.5), (16.4, 17.0, 16.6), (0, 0, 4), tag="fore"), Blob((-46, 57, 3), (10.0, 15.0, 13.0), (0, 0, 6), tag="outer"),
        Blob((-39.5, 41, -1), (13.4, 8.0, 13.8), tag="wrist")]
KNUCKLES = ((-10.6, 0.92), (-3.7, 1.02), (3.4, 1.0), (10.2, 0.88))
FIST = [Blob((-39.6, 26, -0.5), (15.6, 13.6, 16.6), tag="hand")]
FIST += [Blob((-42.4, 14.5, z - 0.4), (13.0 * k, 9.6 * k, 4.5), (0, 0, 4), tag=f"finger{i}") for i, (z, k) in enumerate(KNUCKLES)]
FIST += [Blob((-29.4, 17.0, z - 0.4), (5.2, 6.2, 4.4), tag=f"tip{i}") for i, (z, k) in enumerate(KNUCKLES)]
FIST += [Blob((-31.5, 23.5, -15.6), (9.6, 5.6, 5.4), (0, 14, 22), tag="thumb"), Blob((-39.8, 18.6, -16.6), (6.6, 4.8, 4.2), (0, 0, 12), tag="thumb_tip")]
CORE = ((-33.4, 46.4, -9.55), (19.0, 51.4, 19.1))


def fist_extra(base):
    def f(t):
        c = base(t)
        x, y, z = np.abs(t.P[:, 0]), t.P[:, 1], t.P[:, 2]
        d = np.min(np.abs(z[:, None] - np.array([k[0] - 0.4 for k in KNUCKLES])[None, :]), axis=1)
        low = (t.F == INDEX["down"]) & (y < 22) & (x > 25)
        c = np.where(low[:, None], tones(HAKI, 0.86 - 0.17 * d - 0.05 * np.abs(x - 41) + 0.03 * (noise(t.P, 2, 6) - 0.5)), c)
        c = put(c, low & (d > 3.0), HAKI["line"])
        joint = low & (np.abs(x - 34.6) < 0.6)
        c = put(c, joint, RED["shade"], 0.9)
        shine = np.exp(-(((x - 50.0) / 3.4) ** 2 + ((y - 14.5) / 4.6) ** 2 + (d / 1.9) ** 2))
        return lerp(c, col((186, 172, 226)), np.clip(shine, 0, 1) * 0.8)
    return f


def arms(g):
    for sx, bone, big in ((-1, "rightArm", "rArmBig"), (1, "leftArm", "lArmBig")):
        up, fore, fist = (flip(b, sx) for b in (UPPER, FORE, FIST))
        g.bone(bone, None, (sx * 20, 88, 0))
        g.bone(big, bone, (sx * 20, 88, 0))
        o, s = CORE
        core = haki_paint(up, None)
        g.box(bone, (o[0] if sx < 0 else -o[0] - s[0], o[1], o[2]), s, core)
        g.loft(big, up, 44, 104, haki_paint(up, (68, 15.0, 1, 21 + sx)), step=3.4, cost=6.0, most=4, least=1.0, phase=PHASE["arm"], **FINE)
        g.loft(big, fore, 34, 72, haki_paint(fore, (41, 17.0, 1, 31 + sx)), step=3.4, cost=6.0, most=4, least=1.0, phase=PHASE["fore"], **FINE)
        g.loft(big, fist, 4.0, 38.5, fist_extra(haki_paint(fist, None, 0.7)), step=2.6, cost=5.0, axis=1, most=5, least=1.0, phase=PHASE["fist"], **FINE)


BELT = [Blob((0, 47.4, 0), (27.0, 8.4, 18.6), tag="belt")]


def sash_paint(t):
    ang = np.arctan2(t.P[:, 0] / 26, t.P[:, 2] / 17)
    y = t.P[:, 1] - 47
    w = np.mod(y / 3.6 + 0.45 * np.sin(ang * 3.0) + ang * 0.8, 1.0)
    c = tones(GOLD, 0.68 - 0.52 * np.abs(w - 0.42) + 0.04 * y)
    return put(c, w > 0.90, GOLD["line"], 0.85)


def tail_paint(root, ln, pal):
    def f(t):
        q = t.P - col(root)
        s = -q[:, 1] / ln
        half = 4.4 + 2.6 * s
        edge = half - np.abs(q[:, 0] - 0.8 * np.sin(s * 5))
        on = (edge > 0) & (s < 1 - 0.12 * np.abs(np.mod(q[:, 0], 3.2) - 1.6) / 1.6)
        w = np.mod(q[:, 0] / 4.0 + 0.4 * np.sin(s * 5), 1.0)
        c = np.zeros((len(s), 4))
        c[:, :3] = tones(pal, 0.70 - 0.45 * np.abs(w - 0.4) - 0.12 * s)
        c[:, :3] = put(c[:, :3], edge < 0.8, pal["line"])
        c[:, :3] = put(c[:, :3], (s > 0.84) & (s < 0.90), pal["deep"])
        c[on, 3] = 255
        return c
    return f


def cloth(pal, blobs, seed=8):
    def extra(t, n, c, gap, who, tags):
        P = t.P
        a = np.arctan2(P[:, 0] - np.sign(P[:, 0]) * 9, P[:, 2] + 0.01)
        f = np.mod(a * 1.9 + 0.55 * np.sin(P[:, 1] * 0.16 + a * 2) + noise(P, 12, seed) * 0.5, 1.0)
        return np.where((f > 0.86)[:, None], lerp(c, col(pal["deep"]), 0.6), np.where((f < 0.17)[:, None], lerp(c, col(pal["light"]), 0.45), c))
    return toon(blobs, pal, line=0.5, soft=3.0, extra=extra, up=0.95, contour=0.8)


def fluff(blobs, pal=FUR):
    def extra(t, n, c, gap, who, tags):
        s = np.mod(np.arctan2(t.P[:, 0] - np.sign(t.P[:, 0]) * 9, t.P[:, 2]) * 4.2 + 0.4 * np.sin(t.P[:, 1] * 0.9), 1.0)
        return put(c, s > 0.88, pal["deep"], 0.7)
    return toon(blobs, pal, line=0.4, soft=2.0, extra=extra, up=0.97, contour=0.6)


def split(upper, lower, y):
    return lambda t: np.where((t.P[:, 1] > y)[:, None], upper(t), lower(t))


THIGHS = {-1: ((-16.8, 12.7, -9.3), (18.5, 36.5, 18.5)), 1: ((-1.5, 13.0, -9.5), (18.5, 36.5, 19.0))}
FEET = {-1: ((-17.3, -1.3, -9.8), (19.5, 14.5, 19.5)), 1: ((-2.0, -1.5, -10.0), (19.5, 15.0, 20.0))}
SHORTS = [Blob((-9.4, 43, 0), (15.0, 12, 15.2), tag="hip"), Blob((-10.2, 33, -0.4), (15.8, 11.5, 16.2), tag="thigh")]
HEM = [Blob((-10.2, 24.4, -0.4), (15.6, 4.4, 16.0), tag="hem")]
SHIN = [Blob((-9.2, 14.5, 0.6), (11.8, 13.5, 12.4), tag="calf"), Blob((-8.8, 1.8, -3.4), (11.8, 5.6, 13.4), tag="foot")]
SHIN += [Blob((-8.8 + x, 1.0, -16.2 - 0.4 * z), (2.5 * k, 3.6 * k, 4.4), tag=f"toe{i}") for i, (x, z, k) in enumerate(((7.6, 1.5, 1.35), (2.4, 2.0, 1.0), (-2.4, 0.5, 0.96), (-6.4, -2.5, 0.9), (-10.0, -7.0, 0.84)))]


def legs(g):
    for sx, bone in ((-1, "rightLeg"), (1, "leftLeg")):
        g.bone(bone, None, (sx * 7.6, 48, 0))
        shorts, hem, shin = (flip(b, sx) for b in (SHORTS, HEM, SHIN))
        blue, black = cloth(BLUE, shorts), haki_paint(shin, None, 0.5)
        g.box(bone, *THIGHS[sx], split(blue, black, 23.0))
        g.box(bone, *FEET[sx], black)
        g.loft(bone, shorts, 24.5, 46.0, blue, step=3.2, cost=6.0, most=4, least=1.0, phase=PHASE[f"leg{sx}"], **FINE)
        g.loft(bone, hem, 20.4, 28.2, fluff(hem), step=2.4, cost=4.0, most=3, least=1.0, phase=PHASE[f"hem{sx}"], **FINE)
        g.loft(bone, shin, -1.8, 24, black, step=2.5, cost=5.0, most=5, least=1.0, phase=PHASE[f"shin{sx}"], **FINE)


PUFFS = ([Blob((0, 0, 0), (8.2, 7.8, 7.6), tag="a"), Blob((-7.0, -2.6, 1.4), (5.4, 5.2, 5.4), tag="b"), Blob((6.8, -1.8, -1.8), (5.8, 5.6, 5.6), tag="c"),
          Blob((2.6, 6.0, 1.0), (5.2, 5.0, 5.0), tag="d"), Blob((-4.4, 4.2, -2.6), (4.4, 4.2, 4.2), tag="e")],
         [Blob((0, 0, 0), (7.6, 8.4, 7.2), tag="a"), Blob((-6.0, 3.4, -1.4), (5.2, 5.2, 5.2), tag="b"), Blob((6.6, 2.4, 1.6), (5.2, 5.4, 5.2), tag="c"),
          Blob((-3.0, -6.2, 1.4), (5.6, 4.6, 5.2), tag="d"), Blob((5.0, -5.2, -2.2), (4.2, 4.0, 4.2), tag="e")])


@lru_cache(maxsize=None)
def puff(v, pal="cloud"):
    m = Model("puff", 1.3)
    m.probe, m.cap = 0.12, 90
    m.bone("puff")
    m.loft("puff", PUFFS[v], -10.9, 11.2, toon(PUFFS[v], CLOUD, line=0.3, soft=2.6, up=0.97, contour=0.5, bias=0.06), step=3.0, cost=9.0, most=2, least=1.0, **FINE)
    m.cull()
    for it in m.items:
        it["only"], it["keep"] = tuple(it["faces"]), True
    m.items = [it for it in m.items if it["only"]]
    return m


STEAM = ((-30, 101, 9, 1.05), (30, 101, 9.6, 1.05), (-22, 104, 17, 1.12), (22, 104, 17.6, 1.12), (-11, 104, 22, 1.16), (11, 104.4, 22.4, 1.16), (-36, 97, -1, 0.86), (36, 97, -0.4, 0.86))


def steam(g):
    g.bone("steam", "body", (0, 102, 8))
    for i, (x, y, z, k) in enumerate(STEAM):
        name = f"st{i}"
        g.bone(name, "steam", (x, y, z), (6 * math.sin(i * 1.3 + 0.4), 25 * math.sin(i * 2.1), 6 * math.cos(i * 1.9 + 0.2)))
        g.stamp(puff(i % 2), (x, y, z), k, {"puff": name}, ("puff", i % 2))


def body_model():
    g = Model("geometry.truepiece.bound_body", 1.35, (5, 4.5), (0, 1.4, 0))
    g.probe, g.cap = 0.06, 90
    g.bone("body", None, (0, 96, 0))
    paint = torso_paint()
    g.box("body", (-17.63, 46.3, -9.62), (35.26, 52.06, 19.24), paint)
    g.loft("body", TORSO, 47, 108, paint, step=3.0, cost=6.0, most=6, least=1.0, phase=PHASE["torso"], **FINE)
    g.loft("body", BELT, 42.0, 53.0, sash_paint, step=2.8, cost=5.0, most=4, least=1.0, phase=PHASE["belt"], **FINE)
    knot = plain(GOLD, top=0.8, side=0.6, low=0.3)
    g.box("body", (10.5, 43.6, -20.2), (8.4, 7.4, 6.0), knot, rot=(0, -24, 10), pivot=(14.5, 47, -17), keep=True)
    for k, (x, rz, ry, ln) in enumerate(((12.4, 9, -14, 27), (17.4, -11, -34, 23))):
        name, at = f"sash{k}", (x, 44.8, -18.6 + k * 2.4)
        g.bone(name, "body", at, (-6, ry, rz))
        g.box(name, (at[0] - 8, at[1] - ln, at[2] - 0.05), (16, ln + 1, 0.1), tail_paint(at, ln, GOLD), only=("north", "south"), dens=1.6, keep=True, twin=True)
    arms(g)
    legs(g)
    steam(g)
    return g.shrunk(U)


TUFT = [hair((0, 0, -2), (0, 0, 1), (1, 0, 0), 38, 17, JET, seed=700 + v, gap=4.4, wide=10.6, sway=3.6, short=0.62, taper=0.62, dense=3, full=14, crown=0.7, ink=0.42,
             bias=0.0) for v in range(4)]
CUTS = (-2.0, 9.0, 20.0, 33.0)
CREST = (((-15.0, 121.6, -19.4, -26), (-7.6, 122.4, -20.8, -12), (0.0, 122.6, -21.2, 3), (7.8, 122.4, -20.8, 14), (15.2, 121.6, -19.4, 28)), (70, -8, -22)), \
        (((-17.5, 128.0, -9.0, -38), (-10.4, 131.0, -10.0, -18), (-3.4, 132.0, -11.0, -5), (4.0, 132.0, -11.0, 7), (10.8, 131.0, -10.0, 20), (17.5, 128.0, -9.0, 38)), (60, -4, -30)), \
        (((-18.0, 128.6, 0.0, -48), (-9.0, 132.0, -1.0, -20), (0.0, 133.0, -1.6, 0), (9.0, 132.0, -1.0, 20), (18.0, 128.6, 0.0, 48)), (50, -8, -30)), \
        (((-18.0, 126.0, 9.0, -30), (-9.0, 130.0, 9.0, -20), (0.0, 131.0, 9.0, 0), (9.0, 130.0, 9.0, 20), (18.0, 126.0, 9.0, 30)), (34, -14, -30)), \
        (((-19.0, 120.0, 10.0, -24), (-11.0, 123.0, 15.0, -22), (-3.6, 124.0, 17.0, -7), (3.6, 124.0, 17.0, 7), (11.0, 123.0, 15.0, 22), (19.0, 120.0, 10.0, 24)), (14, -26, -30)), \
        (((-18.0, 113.0, 12.0, -20), (-9.6, 115.0, 17.0, -20), (0.0, 116.0, 18.4, 0), (9.6, 115.0, 17.0, 20), (18.0, 113.0, 12.0, 20)), (-18, -30, -16)), \
        (((-14.6, 105.0, 14.6, -14), (-5.2, 106.0, 17.6, -10), (5.2, 106.0, 17.6, 10), (14.6, 105.0, 14.6, 14)), (-44, -26, -6))
ROLL = 46
MOP = [Blob((0, 113.5, 3.4), (22.6, 21.6, 20.4), tag="mop")]
CAP = [Blob((0, 124.5, 0.0), (21.6, 11.0, 21.4), tag="cap")]


def mop_paint(pal, seed=5.5):
    def f(t):
        a = np.arctan2(t.P[:, 0], t.P[:, 2] - 2)
        s = np.mod(a * seed + 0.5 * np.sin(t.P[:, 1] * 0.22 + a * 3), 1.0)
        c = tones(pal, 0.52 - 0.36 * np.abs(s - 0.4) + 0.008 * (t.P[:, 1] - 112))
        return put(c, s > 0.9, pal["line"])
    return f


def locks(g, rows, cards, tag, width, cuts, dens, k=1.0, start=0):
    n = start
    for spots, bends in rows:
        for x, y, z, yaw in spots:
            at, parent, v = (x, y, z), "head", n % len(cards)
            roll = -math.copysign(ROLL if bends[0] > 0 else -14, x) if abs(x) > 14 else -yaw * 0.30 + 12 * math.sin(n * 2.7)
            for i, bend in enumerate(bends):
                name = f"hc{n}" + ("" if i == 0 else "ab"[i - 1])
                pivot = (x, y, z + (cuts[i] if i else 0))
                g.bone(name, parent, pivot, (bend + (3 * math.sin(n * 2.3) if i else 5 * math.sin(n * 1.7)), yaw, roll) if i == 0 else (bend + 4 * math.sin(n * 3.1), 0, 6 * math.sin(n * 1.9)))
                SD.card(g, name, at, width, cuts[i], cuts[i + 1], cards[v], (tag, v, i), dens=dens)
                parent = name
            n += 1
    return n


def shell(g, pal, dens, low=97.0):
    paint = mop_paint(pal)
    g.loft("head", MOP, low, 112, paint, step=3.0, cost=5.0, most=4, least=1.0, phase=PHASE["mop"], clip=(3.4, 99), dens=dens, **FINE)
    g.loft("head", MOP, 112, 122, paint, step=3.0, cost=5.0, most=4, least=1.0, phase=PHASE["mop"], clip=(-8.0, 99), dens=dens, **FINE)
    g.loft("head", CAP, 121, 135.6, paint, step=2.4, cost=5.0, most=5, least=1.0, phase=PHASE["crown"], dens=dens, **FINE)


def head_model():
    g = Model("geometry.truepiece.bound_head", 1.5, (4.5, 5), (0, 2.2, 0))
    g.probe, g.cap = 0.06, 130
    g.bone("head", None, (0, 96, 0))
    f = NF.face("fury")
    f.core(g, "head", (-18.34, 93.42, -18.34), (36.68, 37.2, 36.48))
    f.relief(g, "head")
    NF.ears(g)
    shell(g, JET, 1.6)
    for k, sx in enumerate((-1, 1)):
        TF.fringe(g, f"bang{k}", sx, NF.BANGS["fury"] if sx > 0 else NF.BANGS_L, -21.6, 7, 0, JET, 100, 0.05, 1, (0.0, 124.4, -21.6), dens=3.0, ink=0.4, top=124.4)
    n = locks(g, CREST, TUFT, "tuft", 17, CUTS, 2.6)
    return g.shrunk(U)


LOCKS = sum(len(spots) for spots, _ in CREST)


@lru_cache(maxsize=None)
def built():
    head, body = head_model(), body_model()
    return Sheet(((1024, 512), (1024, 1024))).add(head, body).bake(), head, body
