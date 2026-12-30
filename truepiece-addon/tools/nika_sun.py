import math
from functools import lru_cache

import numpy as np

import nika_bound as NB
import nika_face as NF
import tp_form as TF
from tp_form import FINE, U, flip, put
from tp_sculpt import INDEX, Blob, Model, Sheet, both, hair, noise, plain, tones, toon

SKIN = NF.SKIN
SNOW = NF.SNOW
COAT = {"light": (255, 255, 255), "base": (238, 236, 246), "shade": (208, 202, 228), "deep": (168, 158, 202), "line": (118, 104, 160)}
LINING = {"light": (222, 214, 242), "base": (192, 182, 222), "shade": (160, 148, 198), "deep": (128, 114, 172), "line": (92, 78, 138)}
VIOLET = {"light": (190, 132, 240), "base": (134, 76, 196), "shade": (98, 50, 152), "deep": (66, 30, 110), "line": (38, 16, 68)}
STRAW = {"light": (226, 184, 116), "base": (184, 136, 78), "shade": (140, 98, 56), "deep": (100, 66, 40), "line": (58, 36, 24)}
PHASE = {"torso": 0.0, "coat": 0.333, "collar": 0.166, "belt": 0.25, "sleeve": 0.416, "cuff": 0.083, "fore": 0.166, "fist": 0.333, "leg-1": 0.083, "leg1": 0.166,
         "hem-1": 0.333, "hem1": 0.0, "shin-1": 0.416, "shin1": 0.25, "tail": 0.166}

TORSO = [Blob((0, 82, 0), (24.5, 21, 14.6), (3, 0, 0), tag="ribs"), Blob((0, 60, 0), (21.5, 20, 13.2), tag="waist"), Blob((0, 100, 1), (12, 8, 10.5), tag="neck")]
TORSO += both([Blob((10.4, 84, -8.4), (12.0, 8.8, 7.0), (0, 0, 7), tag="pec"), Blob((15, 62, -3.6), (6.0, 12, 8.4), (0, 0, -8), tag="oblique")])
TORSO += both([Blob((5.6, 64, -8.0), (6.0, 15, 6.0), tag="abs")])


def scars(t, c):
    x, y = np.abs(t.P[:, 0]), t.P[:, 1]
    front = (t.F == INDEX["north"]) & (t.P[:, 2] < -3)
    edge, k, v, seam, side = TF.rows_of(x, y, (76.0, 69.0, 62.0, 55.0, 45.0), (0.9, 0.4, 0.1, -0.2, 0.0), 10.6)
    lump = c * (0.91 + 0.15 * v - 0.09 * np.abs(x / 10.6 - 0.45))[:, None]
    lump = put(lump, (x < 0.5) | (seam < 0.52) | (side < 0.45), SKIN["line"], 0.55)
    lump = put(lump, (x < 1.3) & (np.abs(y - 57.4) < 1.4), SKIN["line"])
    c = np.where((front & (y < edge[:, 0]) & (x < 11.4))[:, None], lump, c)
    u, w = t.P[:, 0] * 0.9, y - 83
    d = np.minimum(np.abs(u - w), np.abs(u + w))
    c = put(c, front & (np.abs(w) < 7.6) & (d < 1.6 - 0.10 * np.abs(w)), (190, 106, 84))
    return put(c, front & (np.abs(w) < 7.0) & (d < 0.8 - 0.06 * np.abs(w)), (240, 172, 140))


def torso_paint():
    return toon(TORSO, SKIN, line=0.5, soft=2.8, up=0.95, contour=0.8, extra=lambda t, n, c, gap, who, tags: scars(t, c))


MANTLE = [Blob((0, 78, 6.4), (25.5, 32, 11.4), tag="back"), Blob((0, 56, 6.0), (24.5, 26, 11.2), tag="back")]
MANTLE += both([Blob((19.8, 76, -1.4), (8.6, 31, 14.8), (0, 0, 2), tag="panel"), Blob((15.6, 72, -11.2), (5.8, 27, 4.2), (0, 0, 8), tag="lapel")])
COLLAR = both([Blob((15.2, 98.0, -1.5), (9.0, 6.4, 13.4), (0, 0, 24), tag="collar")]) + [Blob((0, 99.4, 10.6), (17, 6.6, 6.0), tag="collar")]


def gathers(P, about, count, ends, seed=0.0):
    a = np.arctan2(P[:, 0] - about, P[:, 2] + 0.01) / (2 * math.pi) * count
    w = np.abs(np.mod(a + 0.10 * np.sin(P[:, 1] * 0.09 + a * 2.1) + seed, 1.0) - 0.5) * 2
    reach = 0.45 + 0.55 * np.abs(np.sin(np.floor(a + seed) * 2.3 + 0.7))
    near = np.zeros(len(P))
    for y, span in ends:
        near = np.maximum(near, 1 - np.abs(P[:, 1] - y) / (span * reach))
    return w, np.clip(near, 0, 1)


def drape(blobs, count, ends, about=0.0, pal=COAT, seed=0.0):
    def extra(t, n, c, gap, who, tags):
        side = np.sign(t.P[:, 0]) * about
        w, near = gathers(t.P, side, count, ends, seed)
        c = put(c, w < 0.34 * near, pal["shade"], 0.9)
        c = put(c, w < 0.13 * near, pal["deep"], 0.85)
        return put(c, w > 1 - 0.22 * near, pal["light"], 0.85)
    return toon(blobs, pal, line=0.34, soft=2.2, extra=extra, up=0.98, contour=0.5, bias=0.10)


SLEEVE = [Blob((-24.8, 88, 0), (13.8, 12.6, 14.2), tag="delt"), Blob((-25.6, 74, 0), (14.6, 15.5, 15.4), tag="puff")]
CUFF = [Blob((-25.8, 61.0, 0), (16.6, 5.4, 17.2), tag="cuff")]
FOREARM = [Blob((-24.6, 53, 0), (11.4, 13.0, 11.6), tag="fore")]
FIST = TF.sized(NB.FIST, (-39.6, 22, -0.5), 0.60, (-24.7, 41.0, -0.4))
KNUCK = [(z * 0.60 - 0.3, k) for z, k in NB.KNUCKLES]


def fist_paint(blobs):
    base = toon(blobs, SKIN, line=0.42, soft=1.8, up=0.95, contour=0.85)

    def f(t):
        c = base(t)
        x, y, z = np.abs(t.P[:, 0]), t.P[:, 1], t.P[:, 2]
        d = np.min(np.abs(z[:, None] - np.array([k[0] for k in KNUCK])[None, :]), axis=1)
        low = (t.F == INDEX["down"]) & (y < 38) & (x > 16)
        c = np.where(low[:, None], tones(SKIN, 0.78 - 0.16 * d + 0.03 * (noise(t.P, 2, 6) - 0.5)), c)
        return put(c, low & (d > 1.75), SKIN["line"], 0.9)
    return f


CORE = ((-33.7, 46.2, -9.2), (19.2, 51.55, 18.5))


def arms(g):
    o, s = CORE
    for sx, bone in ((-1, "rightArm"), (1, "leftArm")):
        g.bone(bone, None, (sx * 20, 88, 0))
        sleeve, cuff, fore, fist = (flip(b, sx) for b in (SLEEVE, CUFF, FOREARM, FIST))
        white, skin = drape(sleeve, 11, ((62, 22), (101, 9)), 25), toon(fore, SKIN, line=0.4, soft=2.2, up=0.95, contour=0.8)
        g.box(bone, (o[0] if sx < 0 else -o[0] - s[0], o[1], o[2]), s, NB.split(white, skin, 60.0))
        g.loft(bone, sleeve, 61, 101, white, step=3.2, cost=5.0, most=4, least=1.0, phase=PHASE["sleeve"], **FINE)
        g.loft(bone, cuff, 56.0, 66.2, NB.fluff(cuff, SNOW), step=2.4, cost=4.0, most=4, least=1.0, phase=PHASE["cuff"], **FINE)
        g.loft(bone, fore, 45, 60, skin, step=3.0, cost=4.0, most=3, least=1.0, phase=PHASE["fore"], **FINE)
        g.loft(bone, fist, 30, 50, fist_paint(fist), step=1.9, cost=3.0, most=5, least=0.75, phase=PHASE["fist"], dens=2.0, **FINE)


BELT = [Blob((0, 47.6, 1.4), (26.6, 8.4, 19.4), tag="belt")]


def sash_paint(t):
    ang = np.arctan2(t.P[:, 0] / 25, t.P[:, 2] / 17)
    y = t.P[:, 1] - 47
    w = np.mod(y / 3.8 + 0.4 * np.sin(ang * 3.0) + ang * 0.7, 1.0)
    return put(tones(VIOLET, 0.70 - 0.5 * np.abs(w - 0.42) + 0.04 * y), w > 0.90, VIOLET["line"], 0.9)


PANTS = [Blob((-9.2, 43, 0), (13.6, 12, 14.4), tag="hip"), Blob((-10.0, 31.5, -0.4), (15.6, 13.5, 16.0), tag="thigh")]
HEM = [Blob((-10.0, 20.6, -0.3), (15.4, 4.8, 15.8), tag="hem")]
SHIN = [Blob((-9.0, 12.5, 0.6), (10.6, 12.5, 11.2), tag="calf"), Blob((-8.8, 2.6, -3.0), (10.8, 5.0, 12.6), tag="foot")]
SHIN += [Blob((-8.8 + x, 1.8, -14.6 - 0.4 * z), (2.3 * k, 2.8 * k, 3.8), tag=f"toe{i}") for i, (x, z, k) in enumerate(((7.0, 1.5, 1.3), (2.2, 2.0, 1.0), (-2.2, 0.5, 0.96), (-6.0, -2.0, 0.9), (-9.4, -6.0, 0.84)))]


def straps(base):
    def f(t):
        c = base(t)
        x, y, z = np.abs(t.P[:, 0]) - 8.8, t.P[:, 1], t.P[:, 2]
        band = (y < 9) & (np.abs(z + 13.4 - 1.15 * np.abs(x - 3.4)) < 1.5) & (z > -14.5) & (z < 3)
        c = put(c, band, STRAW["shade"])
        return put(c, (np.abs(y - 9.2) < 1.3), STRAW["shade"])
    return f


def legs(g):
    for sx, bone, tag in ((-1, "rightLeg", "r"), (1, "leftLeg", "l")):
        g.bone(bone, None, (sx * 7.6, 48, 0))
        pants, hem, shin = (flip(b, sx) for b in (PANTS, HEM, SHIN))
        white = drape(pants, 10, ((24, 18), (47, 11)), 10, seed=0.3)
        skin = straps(toon(shin, SKIN, line=0.4, soft=2.2, up=0.95, contour=0.85))
        g.box(bone, *NB.THIGHS[sx], NB.split(white, skin, 20.0))
        g.box(bone, *NB.FEET[sx], skin)
        g.loft(bone, pants, 21, 46.5, white, step=3.2, cost=6.0, most=4, least=1.0, phase=PHASE[f"leg{sx}"], **FINE)
        g.loft(bone, hem, 16.2, 25.0, NB.fluff(hem, SNOW), step=2.4, cost=4.0, most=3, least=1.0, phase=PHASE[f"hem{sx}"], **FINE)
        g.loft(bone, shin, -0.4, 19, skin, step=2.4, cost=5.0, most=5, least=1.0, phase=PHASE[f"shin{sx}"], **FINE)
        g.box(bone, (sx * 8.9 - 11.33, -1.87 + 0.14 * (sx > 0), -18.4 + 0.48 * (sx > 0)), (22.4, 2.2, 29.0), plain(STRAW, top=0.7, side=0.45, low=0.2), keep=True)
        name = f"skirt_{tag}"
        g.bone(name, bone, (sx * 7.6, 50.4, 12.8), (4, 0, 0))
        flap = [Blob((sx * 11.4, 34, 14.0 + 0.1 * (sx > 0)), (14.2, 22, 4.6), (0, sx * 12, sx * 4), tag="flap"), Blob((sx * 21.0, 37, 5.5), (4.2, 18, 11.5), (0, 0, sx * 7), tag="side")]
        g.loft(name, flap, 14.5, 45, drape(flap, 26, ((14, 34),), 6, seed=0.2), step=3.4, cost=5.0, most=4, least=1.0, phase=PHASE["tail"] + 0.083 * (sx > 0), **FINE)


HALO_C = (0.0, 117.0, 31.0)
HALO_R = 40.0
HALO_PUFFS = 17


def halo(g):
    g.bone("halo", "body", HALO_C)
    for i in range(HALO_PUFFS):
        th = -128 + 256 * i / (HALO_PUFFS - 1)
        t = math.radians(th)
        r = HALO_R + (2.6 if i % 2 else -1.4) + 1.2 * math.sin(i * 2.3)
        at = (HALO_C[0] + r * math.sin(t), HALO_C[1] + r * math.cos(t), HALO_C[2] + (2.0 if i % 2 else -2.0) - 9.0 * (abs(th) / 128) ** 3)
        k = (0.94 + 0.20 * math.sin(i * 1.9 + 0.6)) * (1 - 0.40 * (abs(th) / 128) ** 5)
        g.bone(f"hl{i}", "halo", at, (12 * math.sin(i * 2.7), 34 * math.sin(i * 1.3), 26 * math.sin(i * 4.1)))
        g.stamp(NB.puff(i % 2), at, k, {"puff": f"hl{i}"}, ("puff", i % 2))


def body_model():
    g = Model("geometry.truepiece.sun_body", 1.4, (5.5, 5), (0, 1.8, 0))
    g.probe, g.cap = 0.06, 90
    g.bone("body", None, (0, 96, 0))
    paint = torso_paint()
    g.box("body", (-17.63, 46.3, -9.62), (35.26, 52.06, 19.24), paint)
    g.loft("body", TORSO, 47, 107, paint, step=2.8, cost=5.0, most=5, least=1.0, phase=PHASE["torso"], **FINE)
    g.loft("body", MANTLE, 47, 104, drape(MANTLE, 19, ((46, 44),)), step=3.2, cost=5.0, most=6, least=1.0, phase=PHASE["coat"], **FINE)
    g.loft("body", COLLAR, 91, 107, drape(COLLAR, 9, ((90, 9),), seed=0.4), step=2.6, cost=4.0, most=6, least=1.0, phase=PHASE["collar"], **FINE)
    g.loft("body", BELT, 41.5, 54.0, sash_paint, step=2.8, cost=5.0, most=4, least=1.0, phase=PHASE["belt"], **FINE)
    knot = plain(VIOLET, top=0.8, side=0.6, low=0.3)
    g.box("body", (8.5, 43.6, -19.4), (8.4, 8.0, 6.0), knot, rot=(0, -20, 8), pivot=(12.5, 47, -16), keep=True)
    for k, (x, rz, ry, ln) in enumerate(((10.6, 8, -12, 34), (15.4, -11, -30, 28))):
        name, at = f"sash{k}", (x, 45.0, -18.4 + k * 2.2)
        g.bone(name, "body", at, (-6, ry, rz))
        g.box(name, (at[0] - 8, at[1] - ln, at[2] - 0.05), (16, ln + 1, 0.1), NB.tail_paint(at, ln, VIOLET), only=("north", "south"), dens=1.6, keep=True, twin=True)
    arms(g)
    legs(g)
    halo(g)
    return g.shrunk(U)


LOCK = dict(SNOW, line=(142, 130, 184), deep=(186, 178, 212))
CUTS = (-2.0, 10.0, 22.0, 37.0)
FLAME = [hair((0, 0, -2), (0, 0, 1), (1, 0, 0), 39, 21, LOCK, seed=760 + v, gap=6.0, wide=14.0, sway=9.0, short=0.66, taper=0.60, dense=2, full=16, crown=0.55, ink=0.46,
              bias=0.20) for v in range(4)]
CREST = (((-15.6, 122.6, -21.0, -20), (-9.4, 123.6, -22.2, -9), (-3.2, 124.0, -22.6, 4), (3.4, 124.0, -22.4, -5), (9.6, 123.6, -22.0, 10), (15.8, 122.6, -20.8, 22)), (72, -10, -24)), \
        (((-17.5, 128.0, -9.0, -40), (-10.4, 131.0, -10.0, -18), (-3.4, 132.0, -11.0, 6), (4.0, 132.0, -11.0, -8), (10.8, 131.0, -10.0, 20), (17.5, 128.0, -9.0, 40)), (62, 8, -40)), \
        (((-18.0, 128.6, 0.0, -48), (-9.0, 132.0, -1.0, -14), (0.0, 133.0, -1.6, 4), (9.0, 132.0, -1.0, 16), (18.0, 128.6, 0.0, 48)), (54, 10, -44)), \
        (((-18.0, 126.0, 9.0, -30), (-9.0, 130.0, 9.0, -20), (0.0, 131.0, 9.0, 0), (9.0, 130.0, 9.0, 20), (18.0, 126.0, 9.0, 30)), (44, 14, -46)), \
        (((-19.0, 119.0, 8.0, -26), (-11.0, 122.0, 15.0, -22), (-3.6, 123.0, 17.0, -7), (3.6, 123.0, 17.0, 7), (11.0, 122.0, 15.0, 22), (19.0, 119.0, 8.0, 26)), (18, 14, -46)), \
        (((-18.6, 111.0, 9.0, -22), (-9.6, 113.0, 17.0, -20), (0.0, 114.0, 18.4, 0), (9.6, 113.0, 17.0, 20), (18.6, 111.0, 9.0, 22)), (-22, 16, -30)), \
        (((-14.6, 104.0, 14.6, -14), (-5.2, 105.0, 17.6, -10), (5.2, 105.0, 17.6, 10), (14.6, 104.0, 14.6, 14)), (-50, 18, 14))
CURLS = (((0.4, 133, 2.6), (1.6, 124, 2.3), (-1.4, 119.4, 1.0), (-3.0, 120.4, 0.05)), ((5.0, 133, 2.8), (6.2, 124, 2.4), (4.2, 119.2, 1.0), (2.6, 119.8, 0.05)),
         ((9.4, 133, 2.8), (11.4, 123.6, 2.5), (10.2, 118.4, 1.1), (8.4, 118.6, 0.05)), ((13.6, 133, 2.8), (16.4, 122.4, 2.5), (16.6, 115.4, 1.2), (14.8, 113.6, 0.05)),
         ((17.0, 133, 2.6), (19.6, 119, 2.1), (18.8, 109, 1.1), (16.8, 106.4, 0.05)))


def head_model():
    g = Model("geometry.truepiece.sun_head", 1.5, (5, 5.5), (0, 2.4, 0))
    g.probe, g.cap = 0.06, 130
    g.bone("head", None, (0, 96, 0))
    NF.block("grin").core(g, "head", (-18.34, 93.42, -18.34), (36.68, 37.2, 36.48))
    for mood in ("grin", "laugh", "sleep"):
        g.bone(mood, "head", (0, 108, -19))
        NF.face(mood).relief(g, mood)
    NF.ears(g)
    NB.shell(g, NF.FROST, 1.6)
    for k, sx in enumerate((-1, 1)):
        TF.fringe(g, f"bang{k}", sx, CURLS, -21.8 - 0.25 * k, 7, 0, LOCK, 120 + k, 0.22, 1, (0.0, 124.6, -21.8), dens=3.0, ink=0.4, top=124.6)
    NB.locks(g, CREST, FLAME, "flame", 21, CUTS, 2.8)
    return g.shrunk(U)


LOCKS = sum(len(spots) for spots, _ in CREST)


@lru_cache(maxsize=None)
def built():
    head, body = head_model(), body_model()
    return Sheet(((1024, 512), (1024, 1024))).add(head, body).bake(), head, body
