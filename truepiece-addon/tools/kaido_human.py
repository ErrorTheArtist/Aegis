import math
from functools import lru_cache

import numpy as np

import seiryu_dragon as SD
import seiryu_hybrid as SH
from tp_sculpt import INDEX, Blob, Model, Sheet, both, col, ease, grain, hair, hash1, lerp, noise, plain, rot_matrix, scale_field, tones, toon

U = SH.U
FINE = SH.FINE
HEAD_DENS = 2.4
PHASE = {"torso": 0.0, "belt": 0.25, "ruff": 0.333, "cap": 0.166, "coat": 0.416, "upper": 0.416, "fore": 0.333, "band": 0.166,
         "fist": 0.0, "leg-1": 0.083, "leg1": 0.166, "wrap-1": 0.416, "wrap1": 0.0, "foot-1": 0.083, "foot1": 0.333,
         "face": 0.083, "mop": 0.25, "crown": 0.416}
SKIN = {"light": (244, 204, 160), "base": (218, 166, 120), "shade": (184, 130, 92), "deep": (140, 92, 64), "line": (76, 46, 36)}
INK = (16, 11, 12)
JET = {"light": (78, 82, 112), "base": (34, 34, 48), "shade": (22, 22, 33), "deep": (13, 13, 21), "line": (5, 5, 10)}
COAT = {"light": (132, 110, 204), "base": (88, 68, 156), "shade": (62, 46, 118), "deep": (42, 30, 84), "line": (20, 14, 46)}
LINING = {"light": (104, 80, 160), "base": (66, 46, 118), "shade": (48, 32, 88), "deep": (32, 20, 62), "line": (16, 8, 34)}
PLUME = {"light": (250, 246, 255), "base": (224, 216, 242), "shade": (186, 174, 220), "deep": (140, 126, 184), "line": (88, 74, 132)}
PANTS = {"light": (236, 230, 242), "base": (204, 196, 220), "shade": (166, 156, 188), "deep": (124, 112, 150), "line": (70, 60, 92)}
ROPE = {"light": (254, 250, 236), "base": (234, 224, 198), "shade": (200, 186, 152), "deep": (156, 140, 108), "line": (98, 84, 62)}
WRAP = {"light": (250, 248, 240), "base": (226, 222, 210), "shade": (192, 186, 170), "deep": (146, 140, 124), "line": (90, 84, 72)}
SOLE = {"light": (126, 92, 66), "base": (92, 64, 44), "shade": (68, 46, 32), "deep": (46, 30, 22), "line": (24, 16, 12)}
TATTOO = {"base": (236, 104, 40), "light": (252, 160, 70), "line": (126, 30, 20)}
IRON = {"light": (110, 116, 132), "base": (58, 62, 74), "shade": (38, 40, 50), "deep": (24, 25, 32), "line": (10, 10, 14)}
STEEL = {"light": (238, 242, 248), "base": (188, 194, 206), "shade": (140, 146, 160), "deep": (96, 100, 114), "line": (50, 52, 62)}
HORN = {"light": (252, 248, 236), "base": (226, 220, 204), "shade": (186, 178, 160), "deep": (138, 128, 112), "line": (80, 72, 62)}
HORN_TIP = {"light": (246, 244, 240), "base": (206, 204, 200), "shade": (162, 160, 156), "deep": (112, 110, 108), "line": (62, 60, 60)}
EYE_WHITE = (222, 208, 182)
IRIS = (58, 34, 22)

ELBOW = 67.0
WRIST = 51.0
GRIP = (25.0, 42.6, -0.6)
NECK = (0.0, 6.4, -5.6)


def skin(blobs, extra=None, line=0.42, soft=2.6, contour=0.75):
    return toon(blobs, SKIN, line=line, soft=soft, up=0.95, contour=contour, extra=extra)


def abs_paint(t, n, c, gap, who, tags):
    x, y = np.abs(t.P[:, 0]), t.P[:, 1]
    rows = np.array([75.5, 68.2, 60.8, 53.6, 44.0])
    edge = rows[None, :] + 0.10 * np.maximum(x - 1, 0)[:, None] ** 1.35 * np.array([1.0, 0.4, 0.1, -0.2, 0])
    k = np.clip((y[:, None] < edge).sum(1) - 1, 0, 3)
    top, low = edge[np.arange(len(y)), k], edge[np.arange(len(y)), k + 1]
    v = (y - low) / np.maximum(top - low, 1)
    lump = c * (0.90 + 0.16 * v - 0.10 * np.abs(x / 11.6 - 0.45))[:, None]
    line = (x < 0.5) | (np.min(np.abs(y[:, None] - edge[:, :4]), axis=1) < 0.55) | (np.abs(x - 11.6 + 0.5 * k) < 0.5)
    lump = np.where(line[:, None], lerp(c, col(SKIN["line"]), 0.62), lump)
    navel = (x < 1.3) & (np.abs(y - 55.6) < 1.4)
    lump = np.where(navel[:, None], col(SKIN["line"]), lump)
    on = (y < edge[:, 0]) & (x < 12.4) & (t.F == INDEX["north"]) & (t.P[:, 2] < -4)
    out = np.where(on[:, None], lump, c)
    hair_line = (x < 3.2 + 1.6 * np.sin(y * 0.7)) & (y > 58) & (y < 92) & (t.P[:, 2] < -8) & (grain(t.P, 0.75, 9) > 0.55)
    return np.where(hair_line[:, None], lerp(out, col(JET["base"]), 0.5), out)


def torso_paint():
    return skin(SH.TORSO, abs_paint, line=0.55, soft=3.0, contour=0.8)


def rope_paint(t):
    P = t.P
    ang = np.arctan2(P[:, 0], P[:, 2])
    s = np.mod(ang * 3.0 + (P[:, 1] - 48) * 0.15, 1.0)
    v = 0.30 + 0.52 * np.sin(s * math.pi) ** 0.7 + 0.05 * (t.F == INDEX["up"]) - 0.16 * (t.F == INDEX["down"])
    v = v - 0.18 * np.clip(np.abs(P[:, 1] - 48.5) / 7.4 - 0.55, 0, 1)
    c = tones(ROPE, v + (noise(P, 2.2, 4) - 0.5) * 0.08)
    return np.where((s < 0.11)[:, None], lerp(c, col(ROPE["line"]), 0.85), c)


def cloth(pal, blobs, seed=8, contour=0.75):
    def extra(t, n, c, gap, who, tags):
        P = t.P
        a = np.arctan2(P[:, 0] - np.sign(P[:, 0]) * 9, P[:, 2] + 0.01)
        f = np.mod(a * 1.75 + 0.55 * np.sin(P[:, 1] * 0.13 + a * 2) + noise(P, 13, seed) * 0.5, 1.0)
        return np.where((f > 0.86)[:, None], lerp(c, col(pal["deep"]), 0.55), np.where((f < 0.16)[:, None], lerp(c, col(pal["light"]), 0.42), c))
    return toon(blobs, pal, line=0.5, soft=3.0, extra=extra, up=0.95, contour=contour)


def plume_paint(blobs):
    def extra(t, n, c, gap, who, tags):
        P = t.P
        ang = np.arctan2(P[:, 0], P[:, 2] - 4)
        s = np.mod(ang * 9.0 + 0.35 * np.sin(P[:, 1] * 0.5 + ang * 4) + noise(P, 4, 6) * 0.6, 1.0)
        out = lerp(c, col(PLUME["light"]), 0.35 * ease(1 - np.abs(s - 0.45) * 3))
        return np.where((s > 0.9)[:, None], lerp(c, col(PLUME["shade"]), 0.45), out)
    return toon(blobs, PLUME, line=0.4, soft=2.4, extra=extra, up=0.96, contour=0.5)


CAPS = both([Blob((23.5, 100.6, 1.5), (15.6, 7.2, 18.0), (0, 0, -16), tag="cap")])
RUFF = [Blob((18.0 * math.sin(math.radians(a)), 103.5 - 3.5 * math.cos(math.radians(a)), 4.0 + 15.5 * math.cos(math.radians(a))),
             (10.5, 7.2, 8.6), (0, a, 0), tag=f"ruff{k}") for k, a in enumerate(range(-140, 141, 35))]
PANEL = [Blob((0, 80, 22.6), (24.0, 25, 5.2), tag="panel"), Blob((0, 30, 25.8), (26.0, 40, 5.6), tag="panel_low")]
PANEL += both([Blob((22.0, 82, 20.4), (12.5, 24, 4.8), (0, 24, 0), tag="side"), Blob((24.5, 32, 23.0), (14.0, 39, 5.2), (0, 26, 0), tag="side_low")])
HEM = -8.0


def folds(pal, seed):
    def extra(t, n, c, gap, who, tags):
        P = t.P
        u = P[:, 0] / (27.0 + 9.0 * ease((84 - P[:, 1]) / 80))
        f = np.mod(u * 3.4 + 0.08 * np.sin(P[:, 1] * 0.11 + u * 3) + (noise(P, 10, seed) - 0.5) * 0.2, 1.0)
        c = np.where((f > 0.84)[:, None], lerp(c, col(pal["deep"]), 0.45 * ease((f - 0.84) / 0.16)), c)
        return np.where((f < 0.2)[:, None], lerp(c, col(pal["light"]), 0.3 * ease(1 - f / 0.2)), c)
    return toon(PANEL, pal, line=0.08, soft=3.2, extra=extra, up=0.95, contour=0.4)


def coat_paint():
    outer = folds(COAT, 12)
    inner = folds(LINING, 13)

    def f(t):
        P = t.P
        c = np.where((t.F == INDEX["north"])[:, None], inner(t), outer(t))
        hem = (P[:, 1] < HEM + 4.5) & (P[:, 1] > HEM + 1.0)
        c = np.where(hem[:, None], tones(PLUME, 0.6 - 0.25 * np.abs(P[:, 1] - HEM - 2.7) / 1.8), c)
        return c
    return f


def shide_paint():
    seg = 6.4

    def f(t):
        u = t.P[:, 0]
        v = -t.P[:, 1]
        k = np.clip(np.floor((v - 2.6) / seg), 0, 3)
        off = np.where(v < 2.6, 0.0, np.where(np.mod(k, 2) > 0.5, -1.7, 1.7))
        cx = off + np.where(v < 2.6, 0.0, ((v - 2.6) - k * seg) / seg * 0.6 * np.sign(off))
        d = np.abs(u - cx)
        c = np.zeros((len(u), 4))
        on = (d < 1.9) & (v < 2.6 + seg * 4 - 0.4) & (v > -0.4)
        c[:, :3] = np.where((d > 1.4)[:, None], col((132, 128, 122)), col((252, 252, 246)))
        fold = np.abs(np.mod(v - 2.6, seg)) < 0.35
        c[:, :3] = np.where((fold & (v > 2.0))[:, None], col((206, 204, 198)), c[:, :3])
        c[on, 3] = 255
        return c
    return f


SHIDE = shide_paint()


def body_parts(g):
    g.bone("root", None, (0, 0, 0))
    g.bone("waist", "root", (0, 48, 0))
    g.bone("body", "waist", (0, 96, 0))
    paint = torso_paint()
    g.loft("body", SH.TORSO, 47, 110, paint, step=3.2, cost=6.0, most=6, least=1.0, phase=PHASE["torso"], **FINE)
    g.loft("body", SH.HIPS, 42.0, 55.5, rope_paint, step=2.8, cost=5.0, most=4, least=1.0, phase=PHASE["belt"], grow=1.2, **FINE)
    g.loft("body", CAPS, 92, 109, cloth(COAT, CAPS, 10, 0.5), step=2.8, cost=5.0, most=4, least=1.0, phase=PHASE["cap"], **FINE)
    g.loft("body", RUFF, 95, 112, plume_paint(RUFF), step=2.6, cost=5.0, most=5, least=1.0, phase=PHASE["ruff"], **FINE)
    g.bone("coat", "body", (0, 101, 18))
    g.loft("coat", PANEL, HEM, 103, coat_paint(), step=3.4, cost=6.0, most=7, least=1.0, phase=PHASE["coat"], **FINE)
    for k, a in enumerate((-125, -105, -85, -65, 65, 85, 105, 125)):
        r = math.radians(a)
        at = (24.0 * math.sin(r), 104.0 - 4.0 * math.cos(r), 5.0 + 21.0 * math.cos(r))
        name = f"plume{k}"
        g.bone(name, "body", at, (-40 + 10 * math.cos(r), a, 0))
        SD.card(g, name, at, 13, 0, 17, PLUME_CARDS[k % 2], ("plume", k % 2), dens=1.6)
    mane(g)


PLUME_CARDS = [hair((0, 0, 0), (0, 0, 1), (1, 0, 0), 18, 11, PLUME, seed=500 + v, gap=2.6, wide=5.2, sway=2.0, short=0.6, taper=0.9, dense=2,
                    full=8, crown=0.4, ink=0.5, bias=0.06) for v in range(2)]
MANE_LN = (29, 66)
MANE_CARDS = [hair((0, 4, 0), (0, -1, 0), (1, 0, 0), MANE_LN[0] + MANE_LN[1] + 4, 21, JET, seed=540 + v, gap=3.6, wide=8.4, sway=6.5, short=0.62,
                   taper=0.92, dense=3, full=30, crown=0.3, ink=0.5, bias=0.08) for v in range(3)]
MANE = [(-12.5, 116.5, 4.5, -30), (-7.0, 120.5, 6.0, -14), (0.0, 121.5, 6.5, 0), (7.0, 120.5, 6.0, 14), (12.5, 116.5, 4.5, 30),
        (-10.0, 111.5, 7.5, -22), (-3.5, 113.5, 8.5, -6), (3.5, 113.5, 8.5, 6), (10.0, 111.5, 7.5, 22)]


def mane(g):
    for k, (x, y, z, yaw) in enumerate(MANE):
        name, v = f"mane{k}", k % 3
        lift = 62 if k < 5 else 58
        g.bone(name, "body", (x, y, z), (lift, yaw, -yaw * 0.25))
        SD.card(g, name, (x, y, z), 26, -MANE_LN[0], 4, MANE_CARDS[v], ("mane", v, 0), dens=1.3, axis="y")
        g.bone(name + "t", name, (x, y - MANE_LN[0], z), (-lift + 6, 0, 0))
        SD.card(g, name + "t", (x, y, z), 26, -MANE_LN[0] - MANE_LN[1], -MANE_LN[0], MANE_CARDS[v], ("mane", v, 1), dens=1.3, axis="y")


def limb_around(cx, cz=0.0, k=11.0):
    return lambda P: (np.arctan2(P[:, 0] - cx, P[:, 2] - cz + 0.01) * k, -P[:, 1])


def tattoo(blobs, sx):
    base = skin(blobs, line=0.4, soft=2.4, contour=0.7)
    around = limb_around(sx * 25)

    def f(t):
        c = base(t)
        if sx < 0:
            return c
        a, along = around(t.P)
        tt, e, cc, rr = scale_field(a / 4.6, along / 3.9)
        tint = lerp(col(TATTOO["base"]), col(TATTOO["light"]), np.clip(ease((tt - 0.1) * 1.6) * 0.8, 0, 1))
        ink = c * (tint / col(SKIN["base"]))
        on = (t.P[:, 1] > 56.6) & (t.P[:, 1] < 98.0 - 3.0 * np.abs(np.sin(t.P[:, 2] * 0.21)))
        ink = np.where((e < 0.15)[:, None], c * (col(TATTOO["line"]) / col(SKIN["base"])), ink)
        return np.where(on[:, None], ink, c)
    return f


FIST = [Blob((25.0, 42.8, -0.6), (8.6, 7.8, 10.2), tag="fist"), Blob((27.6, 40.4, -1.0), (5.6, 4.6, 9.4), tag="knuckle"),
        Blob((21.4, 45.2, -6.4), (3.6, 3.4, 4.6), (0, 0, 20), tag="thumb")]


def fist_paint(sx):
    def extra(t, n, c, gap, who, tags):
        P = t.P
        z = P[:, 2]
        groove = (np.min(np.abs(z[:, None] - np.array([-5.2, -1.3, 2.6])[None, :]), axis=1) < 0.45) & ((sx * P[:, 0] > 26.5) | (P[:, 1] < 37.5))
        c = np.where(groove[:, None], lerp(c, col(SKIN["line"]), 0.7), c)
        knuck = (sx * P[:, 0] > 31.0) & (np.mod(z + 7.0, 3.9) < 1.0)
        return np.where(knuck[:, None], lerp(c, col(SKIN["light"]), 0.3), c)
    blobs = FIST if sx > 0 else [b.mirror() for b in FIST]
    return blobs, skin(blobs, extra, line=0.35, soft=1.8)


def arms(g):
    for sx, arm, fore, hand in ((-1, "rightArm", "rFore", "rHand"), (1, "leftArm", "lFore", "lHand")):
        g.bone(arm, "body", (sx * 20, 88, 0))
        g.bone(fore, arm, (sx * 25, ELBOW, 0))
        g.bone(hand, fore, (sx * 25, WRIST, 0))
        blobs = SH.flip(SH.ARM, sx)
        paint = tattoo(blobs, sx)
        g.loft(arm, blobs, ELBOW - 3.5, 102, paint, step=3.4, cost=6.0, most=4, least=1.0, phase=PHASE["upper"], **FINE)
        g.loft(fore, blobs, 46.5, ELBOW + 3.0, paint, step=3.2, cost=6.0, most=4, least=1.0, phase=PHASE["fore"], **FINE)
        g.loft(fore, [Blob((sx * 25, 52.6, 0), (13.9, 30, 14.1))], 48.8, 56.4, SH.band_paint, step=3.8, cost=5.0, most=3, least=1.0,
               phase=PHASE["band"], **FINE)
        for a, ln in ((0, 8.4), (90, 8.4), (180, 8.4), (270, 7.0), (45, 7.4), (135, 7.4)):
            r = math.radians(a)
            at = (sx * 25 + sx * 13.2 * math.cos(r), 52.6, -13.4 * math.sin(r))
            rx, ry, rz = 0, 0, 0
            if a in (90, 270):
                rx = -90 if a == 90 else 90
            elif a in (0, 180):
                rz = sx * (90 if a == 0 else -90)
            else:
                rx, ry, rz = 0, sx * (45 if a == 45 else 135), sx * 90
            SH.spike(g, fore, at, (rx, ry, rz), 3.8, ln)
        fb, fp = fist_paint(sx)
        g.loft(hand, fb, 33.5, 52.0, fp, step=2.4, cost=4.0, most=4, least=1.0, phase=PHASE["fist"], **FINE)
    club(g)


CLUB_LEN = 92.0
CLUB_ROWS = 8


def club_width(s):
    return 10.8 + 6.2 * min(1.0, s / 70.0) ** 0.8 + 0.035 * max(0.0, s - 70.0)


def club(g):
    x, y, z = -GRIP[0], GRIP[1], GRIP[2]
    g.bone("club", "rHand", (x, y, z))
    iron = plain(IRON, top=0.74, side=0.5, low=0.24)
    wrap = plain(SOLE, top=0.6, side=0.45, low=0.2)
    steel = plain(STEEL, top=0.82, side=0.6, low=0.3)
    g.box("club", (x - 4.75, y - 4.75, z + 9.25), (9.5, 9.5, 4.4), steel, keep=True)
    g.box("club", (x - 3.2, y - 3.2, z - 12.0), (6.4, 6.4, 21.6), wrap, keep=True)
    g.box("club", (x - 5.8, y - 5.8, z - 14.8), (11.6, 11.6, 3.2), steel, keep=True)
    s, step = 14.4, (CLUB_LEN - 14.4) / 6
    for k in range(6):
        w0 = club_width(s + step)
        for rz in (0, 45):
            cut = 0.35 if rz else 0.0
            g.box("club", (x - w0 / 2, y - w0 / 2, z - s - step - 0.2 * (k % 2) + cut), (w0, w0, step + 0.2 + 0.2 * (k % 2) - 2 * cut), iron,
                  rot=(0, 0, rz) if rz else None, pivot=(x, y, z - s - step / 2) if rz else None, keep=True)
        s += step
    end = club_width(CLUB_LEN) - 2.4
    g.box("club", (x - end / 2, y - end / 2, z - CLUB_LEN - 3.2), (end, end, 3.4), steel, keep=True)
    for i in range(CLUB_ROWS):
        d = 21.0 + i * (CLUB_LEN - 27.0) / (CLUB_ROWS - 1)
        r = club_width(d) * 0.5 * 1.04
        for j in range(4):
            a = j * 90 + (45 if i % 2 else 0)
            at = np.array((x, y, z - d)) + rot_matrix(0, 0, a) @ np.array((0, r - 0.6, 0))
            for f, lo, hi in ((1.0, 0.0, 0.5), (0.52, 0.5, 1.0)):
                w, ln = 4.6 * f, 6.2
                g.box("club", (at[0] - w / 2, at[1] + ln * lo, at[2] - w / 2), (w, ln * (hi - lo), w), steel, rot=(0, 0, a), pivot=tuple(at),
                      keep=True, only=("north", "south", "east", "west", "up"))


LEG = [Blob((-9, 43, 0), (13.6, 13, 14.6), tag="hip"), Blob((-9.6, 32, -1), (14.6, 15, 15.6), tag="thigh"),
       Blob((-10, 20.5, -1.4), (15.6, 11.0, 16.4), tag="puff"), Blob((-9.2, 11.2, -1.0), (13.0, 7.6, 14.0), tag="cuff")]
WRAP_AT = [Blob((-8.8, 6.6, -0.8), (9.4, 3.4, 9.8), tag="wrap")]
FOOT = [Blob((-8.6, 2.0, -4.6), (8.2, 3.4, 12.0), tag="foot")]


def wrap_paint(t):
    P = t.P
    ang = np.arctan2(P[:, 0] + np.sign(P[:, 0]) * 8.8, P[:, 2])
    s = np.mod(ang * 1.6 + P[:, 1] * 0.55, 1.0)
    c = tones(WRAP, 0.58 - 0.3 * np.abs(s - 0.5) - 0.14 * (t.F == INDEX["down"]))
    return np.where((s < 0.1)[:, None], col(WRAP["line"]), c)


def foot_paint(t):
    P = t.P
    c = tones(SKIN, 0.58 + 0.12 * (t.F == INDEX["up"]) - 0.18 * (t.F == INDEX["down"]) + (noise(P, 2, 7) - 0.5) * 0.1)
    toes = (P[:, 2] < -11.5) & (np.mod(np.abs(P[:, 0]) + 0.6, 3.4) < 0.5) & (t.F != INDEX["down"])
    c = np.where(toes[:, None], col(SKIN["line"]), c)
    strap = (np.abs(P[:, 2] + 6.5) < 1.1) & (P[:, 1] > 2.5)
    return np.where(strap[:, None], tones(SOLE, 0.55 + 0.2 * (t.F == INDEX["up"])), c)


def legs(g):
    for sx, bone in ((-1, "rightLeg"), (1, "leftLeg")):
        g.bone(bone, "root", (sx * 7.6, 48, 0))
        leg, wrap, foot = (SH.flip(b, sx) for b in (LEG, WRAP_AT, FOOT))
        g.loft(bone, leg, 6.5, 50.5, cloth(PANTS, leg, 8 + sx), step=3.2, cost=6.0, most=4, least=1.0, phase=PHASE[f"leg{sx}"], **FINE)
        g.loft(bone, wrap, 3.4, 10.0, wrap_paint, step=2.2, cost=4.0, most=3, least=1.0, phase=PHASE[f"wrap{sx}"], **FINE)
        g.loft(bone, foot, -0.6, 5.4, foot_paint, step=2.0, cost=4.0, most=4, least=1.0, phase=PHASE[f"foot{sx}"], **FINE)
        g.box(bone, (sx * 8.6 - 8.6, -1.8, -17.8), (17.2, 1.9, 25.8), plain(SOLE, top=0.66, side=0.42, low=0.2), keep=True)
        for k, x in enumerate((-12.5, -4.2, 4.2, 12.5)):
            if (x < 0) != (sx < 0):
                continue
            at = (x, 44.0, -17.6 + 0.8 * (abs(x) > 8))
            name = f"shide{k}"
            g.bone(name, bone, at, (-11, 10 * (1 if x > 0 else -1) * (abs(x) > 8), 0))
            g.box(name, (at[0] - 2.4, at[1] - 28.4, at[2] - 0.05), (4.8, 29.0, 0.1), SHIDE, only=("north", "south"), dens=2.2, keep=True,
                  twin=True, share=("shide",), design=((-2.4, -28.4, -0.05), (4.8, 29.0, 0.1)))


def body_model():
    g = Model("geometry.truepiece.kaido", 1.25, (7, 7), (0, 2.5, 0))
    body_parts(g)
    arms(g)
    legs(g)
    head(g)
    return g.shrunk(U)


SKULL_C = (0.0, 108.6, 0.6)
FACE = [Blob(SKULL_C, (12.4, 12.6, 12.8), tag="skull"), Blob((0, 115.2, 0), (9.6, 6.2, 10.4), tag="skull"),
        Blob((0, 108.4, -11.6), (2.0, 4.0, 2.4), (-14, 0, 0), tag="bridge"), Blob((0, 105.2, -13.4), (2.6, 2.1, 2.5), tag="nose"),
        Blob((0, 101.6, -10.2), (5.8, 3.2, 3.8), tag="muzzle"), Blob((0, 99.6, -5.6), (10.2, 4.8, 8.6), tag="jaw"),
        Blob((0, 98.2, -9.4), (4.8, 3.4, 3.6), tag="chin")]
FACE += both([Blob((5.0, 111.0, -10.4), (5.4, 2.3, 3.0), (0, 0, -14), tag="brow"), Blob((2.2, 104.8, -12.0), (1.6, 1.5, 1.8), tag="wing"),
              Blob((7.0, 106.4, -8.6), (4.2, 3.4, 4.0), tag="cheek"), Blob((12.2, 107, 1.5), (1.7, 3.4, 2.7), tag="ear")])
EYE = (4.7, 108.0, -12.1)
MOUTH = 101.0


def face_paint():
    def extra(t, n, c, gap, who, tags):
        P = t.P
        x, y, z = P[:, 0], P[:, 1], P[:, 2]
        brow = np.isin(who, [tags[k] for k in tags if k in ("brow", ("m", "brow"))])
        arch = 110.3 + 0.20 * np.maximum(np.abs(x) - 1.2, 0) - 0.012 * (np.abs(x) - 5.5) ** 2
        bushy = brow & (z < -9.0) & (y > arch) & (np.abs(x) > 1.0) & (grain(P, 0.4, 11) > 0.10)
        c = np.where(bushy[:, None], tones(JET, 0.42 + 0.3 * n[:, 1] + (grain(P, 0.3, 12) - 0.5) * 0.3), c)
        socket = ((np.abs(x) - EYE[0]) / 3.4) ** 2 + ((y - EYE[1] + 0.2) / 2.4) ** 2 < 1.0
        c = np.where((socket & (z < -9))[:, None], c * 0.82, c)
        crease = (np.abs(x) < 1.8) & (y > 108.8) & (y < 111.6) & (np.abs(np.mod(x + 0.9, 1.8) - 0.9) < 0.22) & (z < -10)
        c = np.where(crease[:, None], lerp(c, col(SKIN["line"]), 0.6), c)
        front = z < -12.2
        lip = (np.abs(y - MOUTH + 0.05 * x * x) < 0.95) & front & (np.abs(x) < 4.4)
        c = np.where(lip[:, None], lerp(c, col((150, 74, 62)), 0.5), c)
        mouth = (np.abs(y - MOUTH + 0.05 * x * x) < 0.3) & front & (np.abs(x) < 4.2)
        c = np.where(mouth[:, None], col(INK), c)
        wing = np.isin(who, [tags[k] for k in tags if k in ("wing", ("m", "wing"))])
        nostril = wing & (n[:, 1] < -0.4)
        c = np.where(nostril[:, None], col(SKIN["line"]), c)
        return c
    return skin(FACE, extra, line=0.32, soft=1.6, contour=0.8)


def eye_paint(sx):
    def f(t):
        u = sx * (t.P[:, 0] - sx * EYE[0]) / 2.5
        v = (t.P[:, 1] - EYE[1]) / 1.6
        top = 0.16 + 0.40 * u - 0.30 * u * u
        low = -0.44 + 0.26 * u * u
        c = np.zeros((len(u), 4))
        rim = (v < top + 0.26) & (v > low - 0.1) & (np.abs(u) < 1.0) & (v > low - 0.1 + 0.25 * np.abs(u) ** 3)
        inside = (v < top) & (v > low) & (np.abs(u) < 0.92)
        c[:, :3] = INK
        c[rim, 3] = 255
        white = lerp(col(EYE_WHITE), col(EYE_WHITE) * 0.7, np.clip((v - top + 0.4) / 0.4, 0, 1))
        r = np.sqrt(((u + 0.04) * 1.15) ** 2 + (v + 0.10) ** 2)
        iris = np.where((r < 0.2)[:, None], col(INK), col(IRIS))
        eye = np.where((r < 0.36)[:, None], iris, white)
        glint = ((u + 0.14) * 1.15) ** 2 + (v - 0.0) ** 2 < 0.01
        eye = np.where(glint[:, None], 255.0, eye)
        c[inside, :3] = eye[inside]
        return c
    return f


HORN_SEGS = [(5.6, 6.0, (-6, 0, 58)), (5.2, 5.6, (-4, 0, -12)), (4.7, 5.4, (-6, 0, -14)), (4.1, 5.2, (-7, 0, -13)), (3.4, 5.0, (-7, 0, -10)),
             (2.6, 4.6, (-6, 0, -7)), (1.6, 4.2, (-4, 0, -3))]
HORN_BASE = (9.4, 113.6, -2.2)
MOUSTACHE = [hair((0, 1, 0), (0, -1, 0), (1, 0, 0), 13, 5.4, JET, seed=600 + v, gap=1.3, wide=2.6, sway=1.2, short=0.7, taper=0.9, dense=3,
                  full=8, crown=0.3, ink=0.35, bias=0.06) for v in range(2)]
BEARD = [hair((0, 2, 0), (0, -1, 0), (1, 0, 0), 30, 11, JET, seed=620 + v, gap=1.6, wide=3.4, sway=2.6, short=0.62, taper=0.92, dense=3, full=16,
              crown=0.4, ink=0.35, bias=0.08) for v in range(2)]
BEARD_ROOTS = ((0.0, 97.6, -10.6, -16, 0, 15), (-4.8, 98.4, -8.8, -14, 22, 13), (4.8, 98.4, -8.8, -14, -22, 13), (-8.6, 100.6, -5.0, -8, 46, 11),
               (8.6, 100.6, -5.0, -8, -46, 11))
LOCKS = [hair((0, 2, 0), (0, -1, 0), (1, 0, 0), 22, 8, JET, seed=640 + v, gap=1.9, wide=3.8, sway=2.4, short=0.6, taper=0.9, dense=3, full=10,
              crown=0.4, ink=0.4, bias=0.08) for v in range(2)]
CREST = [hair((0, 0, -1), (0, 0, 1), (1, 0, 0), 34, 7.6, JET, seed=660 + v, gap=1.7, wide=3.6, sway=2.2, short=0.66, taper=0.9, dense=3,
              full=18, crown=0.35, ink=0.4, bias=0.1) for v in range(2)]
CROWN = ((-10.0, -40, 26), (-6.6, -26, 32), (-3.2, -12, 36), (0.0, 0, 38), (3.2, 12, 36), (6.6, 26, 32), (10.0, 40, 26))
SIDE_LOCKS = ((-11.0, 109.0, -3.6, 8, 12), (11.0, 109.0, -3.6, 8, -12), (-11.6, 111.0, 2.0, 12, 22), (11.6, 111.0, 2.0, 12, -22))


def mop_paint(t):
    a = np.arctan2(t.P[:, 0], t.P[:, 2] - 1)
    s = np.mod(a * 5.5 + 0.5 * np.sin(t.P[:, 1] * 0.36 + a * 3), 1.0)
    c = tones(JET, 0.50 - 0.36 * np.abs(s - 0.4) + 0.012 * (t.P[:, 1] - 106))
    return np.where((s > 0.9)[:, None], col(JET["line"]), c)


def head(g):
    g.bone("head", "body", (0, 96, 0))
    g.loft("head", FACE, -17, 14, face_paint(), step=1.6, cost=3.0, axis=2, most=5, least=0.5, phase=PHASE["face"], dens=HEAD_DENS, **FINE)
    mop = [Blob((0, 109.6, 2.6), (14.2, 14.6, 14.4), tag="mop")]
    g.loft("head", mop, 96.5, 124, mop_paint, step=2.4, cost=4.0, most=4, least=0.75, phase=PHASE["mop"], clip=(-7.4, 99), dens=HEAD_DENS, **FINE)
    crown = [Blob((0, 117.0, -3.0), (11.2, 6.8, 11.6), tag="crown")]
    g.loft("head", crown, 115.5, 124.5, mop_paint, step=2.2, cost=4.0, most=4, least=0.75, phase=PHASE["crown"], clip=(-11.0, 99), dens=HEAD_DENS,
           **FINE)
    for sx in (1, -1):
        x, y, z = sx * EYE[0], EYE[1], EYE[2]
        g.box("head", (x - 2.6, y - 1.6, z), (5.2, 3.2, 0.5), eye_paint(sx), rot=(0, sx * 12, 0), pivot=(x, y, z), only=("north",), dens=7.0,
              keep=True)
        SD.horn(g, "horn_" + ("l" if sx > 0 else "r"), "head", HORN_BASE, HORN_SEGS, sx, 0.62, pals=(HORN, HORN_TIP), dens=HEAD_DENS, gap=0.4)
    for k, sx in enumerate((-1, 1)):
        at = (sx * 1.6, 103.8, -13.5)
        g.bone(f"stache{k}", "head", at, (-8, -sx * 26, -sx * 30))
        SD.card(g, f"stache{k}", at, 7.4, -12.5, 1.0, MOUSTACHE[k], ("stache", k), dens=HEAD_DENS, axis="y")
    g.bone("beard", "head", (0, 99, -8))
    for k, (x, y, z, rx, ry, ln) in enumerate(BEARD_ROOTS):
        at = (x, y, z)
        g.bone(f"beard{k}", "beard", at, (rx, ry, 0))
        SD.card(g, f"beard{k}", at, 15, -30, 2, BEARD[k % 2], ("beard", k % 2), dens=HEAD_DENS, axis="y")
    for k, (x, yaw, lift) in enumerate(CROWN):
        at = (x, 121.4 - 0.05 * x * x, -8.6 + 0.03 * x * x)
        name, v = f"crest{k}", k % 2
        g.bone(name, "head", at, (lift, yaw, -yaw * 0.3))
        SD.card(g, name, at, 10, -1, 15, CREST[v], ("crest", v, 0), dens=HEAD_DENS)
        g.bone(name + "t", name, (at[0], at[1], at[2] + 15), (-58, 0, 0))
        SD.card(g, name + "t", at, 10, 15, 33, CREST[v], ("crest", v, 1), dens=HEAD_DENS)
    for k, (x, y, z, rx, rz) in enumerate(SIDE_LOCKS):
        at = (x, y, z)
        g.bone(f"lock{k}", "head", at, (rx, 0, rz))
        SD.card(g, f"lock{k}", at, 11, -20, 2, LOCKS[k % 2], ("lock", k % 2), dens=HEAD_DENS, axis="y")


@lru_cache(maxsize=None)
def built():
    g = body_model()
    return Sheet(((512, 512), (1024, 512), (1024, 1024), (2048, 1024))).add(g).bake(), g
