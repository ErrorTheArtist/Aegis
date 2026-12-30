import math
from functools import lru_cache

import numpy as np

import seiryu_dragon as SD
from tp_sculpt import INDEX, Blob, Model, Sheet, both, col, ease, flat, grain, hair, hash1, lerp, noise, plain, rot_matrix, scale_field, tones, toon

U = 0.25
FINE = {"grid": 0.5, "lock": 0.5}
PHASE = {"face": 0.083, "jaw": 0.333, "grin": 0.166, "mop": 0.25, "torso": 0.0, "belt": 0.25, "arm": 0.416, "band": 0.166, "palm": 0.083, "flap": 0.333,
         "leg-1": 0.083, "leg1": 0.166, "shin-1": 0.416, "shin1": 0.25}
SKIN = {"light": (190, 204, 246), "base": (150, 166, 226), "shade": (122, 137, 203), "deep": (84, 97, 162), "line": (36, 42, 92)}
DUSK = {"light": (148, 162, 222), "base": (104, 116, 184), "shade": (76, 86, 148), "deep": (50, 58, 112), "line": (26, 30, 70)}
HIDE = {"light": (246, 224, 178), "base": (216, 184, 132), "shade": (174, 138, 94), "deep": (130, 98, 66), "line": (74, 50, 36)}
INDIGO = {"light": (112, 98, 226), "base": (70, 58, 174), "shade": (48, 38, 132), "deep": (32, 26, 96), "line": (16, 12, 54)}
TEAL = {"light": (130, 234, 214), "base": (54, 178, 164), "shade": (34, 130, 130), "deep": (22, 88, 98), "line": (10, 46, 58)}
JET = {"light": (92, 88, 122), "base": (42, 40, 58), "shade": (26, 24, 38), "deep": (16, 14, 24), "line": (6, 5, 12)}
HORN = {"light": (250, 236, 196), "base": (218, 198, 150), "shade": (176, 150, 108), "deep": (128, 102, 74), "line": (76, 56, 44)}
VIOLET = {"light": (168, 124, 236), "base": (108, 70, 184), "shade": (74, 44, 138), "deep": (48, 28, 98), "line": (26, 14, 56)}
BRASS = {"light": (255, 244, 170), "base": (242, 206, 88), "shade": (196, 146, 46), "deep": (138, 92, 30), "line": (78, 48, 20)}
SCLERA = ((255, 250, 170), (255, 224, 60), (232, 164, 22))
INK = (12, 9, 20)


def scales(P, c, around, along, size, amount=1.0, ticks=0.0, seed=5):
    size = size * 1.62
    t, e, cc, rr = scale_field(around / size, along / (size * 0.86))
    tone = hash1(cc * 31 + rr * 17, seed) - 0.5
    d = lerp(c * 0.86, c, ease(t * 1.7))
    d = lerp(d, col(SKIN["light"]), 0.40 * ease((t - 0.45) * 2.2) * ease(e * 5))
    d = np.where((e < 0.12)[:, None], lerp(d, col(SKIN["deep"]), np.full(len(d), 0.72)), d)
    d = d * (1 + tone * 0.09)[:, None]
    if np.any(ticks):
        dark = (hash1(cc * 13 + rr * 41, seed + 3) < ticks) & (t > 0.26) & (t < 0.80) & (e > 0.42)
        d = np.where(dark[:, None], lerp(d, col(DUSK["deep"]), 0.88), d)
    return lerp(c, d, np.full(len(d), amount) if np.isscalar(amount) else amount)


TORSO = [Blob((0, 82, 0.5), (28, 21, 16.5), (4, 0, 0), tag="ribs"), Blob((0, 58, 0), (24.5, 20, 14.6), tag="waist"),
         Blob((0, 101, 1), (12, 11, 11), tag="neck")]
TORSO += both([Blob((12, 85, -9.5), (13.5, 9.5, 8.2), (0, 0, 8), tag="pec"), Blob((12, 98.5, 3.5), (14.5, 7.5, 10), (0, 0, 20), tag="trap"),
               Blob((20, 77, 4), (9.5, 18, 12.5), (0, 0, -8), tag="lat"), Blob((17.5, 60, -4.5), (6.2, 11, 8.6), (0, 0, -8), tag="oblique"),
               Blob((10, 84, 12), (12, 13, 6.5), tag="blade")])
TORSO += both([Blob((6.0, 63, -9.4), (6.6, 15, 6.6), tag="abs")])


def front_plate(P):
    y, x = P[:, 1], np.abs(P[:, 0])
    edge = np.interp(y, (44, 58, 68, 74.5, 77, 82, 90, 98, 104), (12.5, 13.5, 14.5, 23.5, 25, 22, 13, 8, 5.5))
    return (x < edge + 0.9 * np.sin(y * 1.9)) & (P[:, 2] < -3.2), x - edge


def skin_paint(blobs, around, ticks=0.16, size=3.3, shade_back=True, line=0.4):
    def extra(t, n, c, gap, who, tags):
        a, along = around(t.P)
        lit = 0.86 + 0.20 * n[:, 1] + 0.07 * np.abs(n[:, 2]) - 0.05 * np.clip(1.6 - gap, 0, 1.6)
        c = col(SKIN["base"])[None, :] * np.clip(lit, 0.66, 1.12)[:, None] * np.where(t.F == INDEX["up"], 1.04, 1.0)[:, None]
        out = scales(t.P, c, a, along, size, 1.0, ticks(t.P) if callable(ticks) else ticks)
        return np.where((gap < line)[:, None], lerp(out, col(SKIN["line"]), 0.55), out)
    return toon(blobs, SKIN, line=line, soft=2.4, extra=extra, up=0.94, contour=0.7)


def abs_paint(t, n, c, gap, who, tags):
    x, y = np.abs(t.P[:, 0]), t.P[:, 1]
    rows = np.array([75.5, 68.2, 60.8, 53.6, 44.0])
    edge = rows[None, :] + 0.10 * np.maximum(x - 1, 0)[:, None] ** 1.35 * np.array([1.0, 0.4, 0.1, -0.2, 0])
    k = np.clip((y[:, None] < edge).sum(1) - 1, 0, 3)
    top, low = edge[np.arange(len(y)), k], edge[np.arange(len(y)), k + 1]
    v = (y - low) / np.maximum(top - low, 1)
    u = x / 11.6
    lump = tones(HIDE, 0.40 + 0.46 * v - 0.30 * np.abs(u - 0.45) + 0.10 * (v > 0.7))
    line = (x < 0.55) | (np.min(np.abs(y[:, None] - edge[:, :4]), axis=1) < 0.62) | (np.abs(x - 11.6 + 0.5 * k) < 0.55)
    lump = np.where(line[:, None], col(HIDE["line"]) * 1.12, lump)
    navel = (x < 1.4) & (np.abs(y - 55.6) < 1.5)
    lump = np.where(navel[:, None], col(HIDE["line"]), lump)
    on = (y < edge[:, 0]) & (x < 12.4) & (t.F == INDEX["north"])
    return np.where(on[:, None], lump, c)


def torso_paint():
    blue = skin_paint(TORSO, lambda P: (np.arctan2(P[:, 0], np.abs(P[:, 2]) + 7) * 22, -P[:, 1]), 0.14, 3.5)
    tan = toon(TORSO, HIDE, line=0.62, soft=3.0, up=0.95, contour=1.0, bias=0.02, extra=abs_paint)

    def f(t):
        a, b = blue(t), tan(t)
        on, d = front_plate(t.P)
        rim = (np.abs(d) < 0.75) & (t.P[:, 2] < -3.2)
        out = np.where(on[:, None], b, a)
        return np.where(rim[:, None], lerp(out, col(HIDE["line"]), 0.6), out)
    return f


def limb_around(cx, cz=0.0, k=11.0):
    return lambda P: (np.arctan2(P[:, 0] - cx, P[:, 2] - cz + 0.01) * k, -P[:, 1])


ARM = [Blob((-25.5, 90, 0), (13.6, 12, 13.6), tag="delt"), Blob((-25, 76, -3), (11.2, 13, 11.5), tag="biceps"),
       Blob((-25, 75, 4.5), (11, 14, 9.6), tag="triceps"), Blob((-25, 60.5, 0), (12.6, 11.5, 12.8), tag="fore")]
PALM = [Blob((-25, 44.5, 0), (10.6, 7.8, 11.2), tag="palm")]
KNUCKLE = [(-8.6, 8.4, 0.92), (-2.9, 9.0, 1.04), (2.9, 9.0, 1.0), (8.6, 8.4, 0.88)]


def claw(t):
    k = 0.46 + 0.34 * (t.F == INDEX["north"]) + 0.22 * (t.F == INDEX["up"]) + 0.12 * (t.F == INDEX["west"]) - 0.2 * (t.F == INDEX["down"])
    return tones(JET, k + (t.A - 0.5) * 0.16)


def chain(g, bone, p, links, lean=0.0, yaw=0.0):
    p = np.array(p, float)
    for w, d, ln, pitch, paint in links:
        rot = (pitch, yaw, lean)
        g.box(bone, (p[0] - w / 2, p[1] - ln, p[2] - d / 2), (w, ln + 1.1, d), paint, rot=rot, pivot=tuple(p), keep=True,
              only=("north", "south", "east", "west", "down"))
        p = p + rot_matrix(*rot) @ np.array((0, -ln, 0))


def finger_paint(t):
    side = np.abs(t.A * 2 - 1)
    c = tones(SKIN, 0.66 - 0.34 * side ** 2 + 0.10 * (t.B < 0.4) - 0.2 * (t.F == INDEX["down"]))
    joint = (t.B > 0.80) & (t.F != INDEX["down"])
    c = np.where(joint[:, None], col(SKIN["deep"]), c)
    return np.where(((side > 0.82) & (t.W > 5))[:, None], lerp(c, col(SKIN["line"]), 0.45), c)


def spike(g, bone, p, rot, w=3.6, ln=8.0):
    pal = SPIKE
    for f, a, b in ((1.0, -0.12, 0.36), (0.66, 0.36, 0.70), (0.32, 0.70, 1.0)):
        ww = w * f
        g.box(bone, (p[0] - ww / 2, p[1] + ln * a, p[2] - ww / 2), (ww, ln * (b - a), ww), pal, rot=rot, pivot=p, keep=True,
              only=("north", "south", "east", "west", "up"))


SPIKE = plain(BRASS, top=0.8, side=0.6, low=0.3)


def band_paint(t):
    y = (t.P[:, 1] - 52.5) / 3.8
    c = tones(JET, 0.52 - 0.22 * np.abs(y) + 0.16 * (y > 0.55) - 0.12 * (t.F == INDEX["down"]))
    stud = (np.abs(np.mod(t.P[:, 0] + t.P[:, 2], 6.2) - 3.1) < 0.55) & (np.abs(np.abs(y) - 0.62) < 0.16)
    return np.where(stud[:, None], col(BRASS["base"]), c)


def flip(items, sx):
    return items if sx < 0 else [b.mirror() for b in items]


def arms(g):
    for sx, bone in ((-1, "rightArm"), (1, "leftArm")):
        g.bone(bone, None, (sx * 20, 88, 0))
        blobs, palm = flip(ARM, sx), flip(PALM, sx)
        side = limb_around(sx * 25)
        paint = skin_paint(blobs, side, lambda P: np.interp(P[:, 1], (52, 70, 92), (0.03, 0.10, 0.30)), 3.4)
        g.box(bone, (-34.2 if sx < 0 else 14.8, 46.3, -9.7), (19.5, 51.5, 19.5), paint)
        g.loft(bone, blobs, 49, 101, paint, step=3.4, cost=6.0, most=4, least=1.0, phase=PHASE["arm"], **FINE)
        g.loft(bone, [Blob((sx * 25, 52.6, 0), (13.9, 30, 14.1))], 48.8, 56.4, band_paint, step=3.8, cost=5.0, most=3, least=1.0, phase=PHASE["band"], **FINE)
        g.loft(bone, palm, 38, 50, skin_paint(palm, side, 0.05, 3.0), step=3.0, cost=4.0, most=3, least=1.0, phase=PHASE["palm"], **FINE)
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
            spike(g, bone, at, (rx, ry, rz), 3.8, ln)
        for z, ln, k in KNUCKLE:
            chain(g, bone, (sx * 27.4, 41.5, z), ((5.2 * k, 5.0 * k, 5.6, 0, finger_paint), (4.7 * k, 4.6 * k, 4.8, 0, finger_paint)), lean=sx * 8)
            q = np.array((sx * 27.4, 41.5, z)) + rot_matrix(0, 0, sx * 8) @ np.array((0, -10.2, 0))
            chain(g, bone, q, ((3.8 * k, 3.7 * k, 4.2, 0, claw), (2.6 * k, 2.6 * k, 3.6, 0, claw), (1.3 * k, 1.3 * k, 2.8, 0, claw)), lean=-sx * 14)
        chain(g, bone, (sx * 17.6, 46.0, -8.0), ((5.4, 5.2, 6.0, -14, finger_paint), (4.4, 4.4, 4.6, -6, claw), (2.4, 2.4, 4.0, 4, claw)), lean=-sx * 20)


HIPS = [Blob((0, 48.5, 0), (25.4, 7.4, 16.2), tag="belt")]


def sash_paint(t):
    n = np.stack([t.P[:, 0] / 26, t.P[:, 1] * 0, t.P[:, 2] / 16], -1)
    ang = np.arctan2(n[:, 0], n[:, 2])
    y = t.P[:, 1] - 48
    w = np.mod(y / 3.4 + 0.5 * np.sin(ang * 3.0) + ang * 0.7, 1.0)
    c = tones(TEAL, 0.66 - 0.5 * np.abs(w - 0.42) + 0.05 * y)
    return np.where((w > 0.90)[:, None], col(TEAL["line"]), c)


def cloth(pal, blobs, hem=None, trim=None):
    def extra(t, n, c, gap, who, tags):
        P = t.P
        a = np.arctan2(P[:, 0] - np.sign(P[:, 0]) * 9, P[:, 2] + 0.01)
        f = np.mod(a * 1.75 + 0.55 * np.sin(P[:, 1] * 0.13 + a * 2) + noise(P, 13, 8) * 0.5, 1.0)
        out = np.where((f > 0.86)[:, None], lerp(c, col(pal["deep"]), 0.55), np.where((f < 0.16)[:, None], lerp(c, col(pal["light"]), 0.42), c))
        if hem:
            lo, hi = hem
            on = (P[:, 1] > lo) & (P[:, 1] < hi)
            out = np.where(on[:, None], tones(trim, 0.62 - 0.3 * np.abs((P[:, 1] - lo) / (hi - lo) - 0.45) + 0.1 * (t.F == INDEX["up"])), out)
        return out
    return toon(blobs, pal, line=0.5, soft=3.0, extra=extra, up=0.95, contour=0.8)


UPPER = {-1: ((-16.8, 12.7, -9.3), (18.5, 36.5, 18.5)), 1: ((-1.5, 13.0, -9.5), (18.5, 36.5, 19.0))}
LOWER = {-1: ((-17.3, -1.3, -9.8), (19.5, 14.5, 19.5)), 1: ((-2.0, -1.5, -10.0), (19.5, 15.0, 20.0))}
LEG = [Blob((-9, 43, 0), (13.6, 13, 14.6), tag="hip"), Blob((-9.6, 32, -1), (14.6, 15, 15.6), tag="thigh"),
       Blob((-10, 21.5, -1.4), (16.0, 10.5, 16.8), tag="puff")]
FLAP = [Blob((-13.5, 42, 0), (11.6, 15.5, 16.4), (0, 0, 8), tag="flap")]
SHIN = [Blob((-7.8, 9, 0), (10.6, 14, 11), tag="shin"), Blob((-7.8, 1.6, -4.5), (11.6, 6.2, 13.5), tag="foot")]
TOES = ((-7.4, -13.0, 26, 1.0), (0.0, -15.6, 0, 1.14), (7.4, -13.0, -26, 0.96), (0, 8.0, 180, 0.8))
TALON = ((7.2, 6.6, 8.2, -7, "skin"), (6.2, 5.7, 7.0, 7, "skin"), (4.9, 4.7, 5.8, 9, "claw"), (3.4, 3.4, 5.2, 19, "claw"), (1.6, 1.8, 4.0, 28, "claw"))


def toe_paint(t):
    up = t.F == INDEX["up"]
    band = np.mod(t.P[:, 2] / 3.3 + 0.14 * np.abs(np.mod(t.P[:, 0], 5) - 2.5), 1.0)
    c = tones(SKIN, np.where(up, 0.74, 0.56) - 0.32 * band - 0.24 * (t.F == INDEX["down"]))
    return np.where((band > 0.86)[:, None], col(SKIN["deep"]), c)


def legs(g):
    for sx, bone in ((-1, "rightLeg"), (1, "leftLeg")):
        g.bone(bone, None, (sx * 7.6, 48, 0))
        leg, flap, shin = (flip(b, sx) for b in (LEG, FLAP, SHIN))
        baggy = cloth(INDIGO, leg, (11.4, 14.6), BRASS)
        paint = skin_paint(shin, limb_around(sx * 7.8), 0.10, 3.2)
        g.box(bone, *UPPER[sx], baggy)
        g.box(bone, *LOWER[sx], paint)
        g.loft(bone, leg, 11.5, 50.5, baggy, step=3.2, cost=6.0, most=4, least=1.0, phase=PHASE[f"leg{sx}"], **FINE)
        g.loft(bone, flap, 28, 53, cloth(TEAL, flap, (28, 31), BRASS), step=3.6, cost=6.0, most=3, least=1.0, phase=PHASE["flap"], **FINE)
        g.loft(bone, shin, -1.8, 13, paint, step=2.5, cost=5.0, most=4, least=1.0, phase=PHASE[f"shin{sx}"], **FINE)
        for x, z, yaw, k in TOES:
            p = np.array((sx * 7.8 - sx * x, 2.0, z), float)
            for w, h, ln, pitch, what in TALON:
                rot = (pitch, -sx * yaw if abs(yaw) < 180 else yaw, 0)
                SD.digit(g, bone, p, w * k, h * k, ln * k, rot[0], rot[1], toe_paint if what == "skin" else claw)
                p = p + rot_matrix(*rot) @ np.array((0, 0, -ln * k))


BELLY = {"light": (250, 232, 184), "base": (220, 192, 138), "shade": (182, 150, 100), "deep": (142, 110, 74), "line": (84, 60, 44)}
TAIL_SKIN = [lru_cache(maxsize=None)(lambda roll, v=v: SD.body_skin(v, roll, (SKIN, DUSK, BELLY))) for v in range(2)]
TAIL_N = 12
TAIL_SEG = 15.0
TAIL_REST = ((-34, 0), (-24, 0), (-4, 4), (12, 8), (18, 12), (14, 15), (8, 15), (4, 12), (2, 6), (6, -2), (10, -8), (10, -10))
TAIL_AT = (0, 53, 6)
RIDGE = [hair((0, -4, 2), (0, 1, 0), (0, 0, 1), 25, 20, JET, seed=290 + v, gap=5.0, wide=9.0, sway=2.4, short=0.6, taper=1.0, dense=3, full=8,
              crown=0.0, lean=0.62, ink=0.5, bias=0.10) for v in range(3)]
BRUSH = [hair((0, 0, -8), (0, 0, 1), (1, 0, 0), 60, 27, JET, seed=320 + v, gap=4.2, wide=9.5, sway=6.0, short=0.5, taper=0.95, dense=3, full=18,
              crown=0.4, ink=0.5, bias=0.10) for v in range(2)]
BRUSHES = 6


def tail_radius(i):
    return 14.0 - 9.4 * (i / (TAIL_N - 1)) ** 0.9


def tail(g):
    parent, (x, y, z) = "body", TAIL_AT
    for i in range(TAIL_N):
        name, r = f"tail{i}", tail_radius(i)
        rx, ry = TAIL_REST[i]
        g.bone(name, parent, (x, y, z), (rx, ry, 0))
        SD.tube(g, name, (x, y, z - (3 if i else 0)), r, TAIL_SEG + 6 + (0 if i else -3), i % 2, 10, TAIL_SKIN, 1.35, "tail", 0.6)
        if i >= 1:
            h, v = 15 * (0.62 + 0.38 * r / 14), i % 3
            for sx in (1, -1):
                at = (x, y + r * 0.88, z)
                g.box(name, (x + sx * 0.08 - 0.05, at[1] - h * 0.16, z - 1), (0.1, h * 1.16, TAIL_SEG + 10), RIDGE[v], rot=(0, 0, sx * (14 + 3 * (i % 2))),
                      pivot=at, only=("east", "west"), dens=1.0, keep=True, twin=True, share=("ridge", v), design=((-0.05, -4, -1), (0.1, 29, 33)))
        parent, z = name, z + TAIL_SEG
    for k in range(BRUSHES):
        name, at = f"ttuft{k}", (x, y, z - 2)
        g.bone(name, parent, at, (14 if k % 2 else 6, 0, k * 360 / BRUSHES))
        SD.card(g, name, at, 34, -8, 24, BRUSH[k % 2], ("brush", k % 2, 0), dens=1.4)
        g.bone(name + "t", name, (x, y, z + 19))
        SD.card(g, name + "t", at, 34, 24, 52, BRUSH[k % 2], ("brush", k % 2, 1), dens=1.4)


def ends_paint(root):
    def f(t):
        q = t.P - col(root)
        s = -q[:, 1] / 27
        half = 5.6 + 2.4 * s
        c = np.zeros((len(s), 4))
        edge = half - np.abs(q[:, 0])
        on = (edge > 0) & (s < 1 - 0.10 * np.abs(np.mod(q[:, 0], 3.2) - 1.6) / 1.6)
        w = np.mod(q[:, 0] / 4.2 + 0.4 * np.sin(s * 5), 1.0)
        c[:, :3] = tones(TEAL, 0.68 - 0.45 * np.abs(w - 0.4) - 0.12 * s)
        c[:, :3] = np.where((edge < 0.9)[:, None], col(TEAL["line"]), c[:, :3])
        trim = (s > 0.80) & (s < 0.90)
        c[:, :3] = np.where(trim[:, None], col(BRASS["base"]), c[:, :3])
        c[on, 3] = 255
        return c
    return f


def body_model():
    g = Model("geometry.truepiece.hybrid_scales", 1.25, (6, 6), (0, 1.5, 0))
    g.probe = 0.06
    g.bone("body", None, (0, 96, 0))
    paint = torso_paint()
    g.box("body", (-17.63, 46.3, -9.62), (35.26, 52.06, 19.24), paint)
    g.loft("body", TORSO, 47, 110, paint, step=3.2, cost=6.0, most=6, least=1.0, phase=PHASE["torso"], **FINE)
    g.loft("body", HIPS, 43.5, 54.5, sash_paint, step=3.6, cost=6.0, most=4, least=1.0, phase=PHASE["belt"], **FINE)
    knot = plain(TEAL, top=0.75, side=0.6, low=0.3)
    g.box("body", (11.5, 45.6, -19.4), (7.6, 6.8, 5.6), knot, rot=(0, -26, 10), pivot=(15, 49, -16), keep=True)
    for k, (x, rz, ry) in enumerate(((13.4, 8, -18), (17.8, -10, -40))):
        name, at = f"sash_end{k}", (x, 46.6, -17.6 + k * 2.6)
        g.bone(name, "body", at, (-6, ry, rz))
        g.box(name, (at[0] - 8.5, at[1] - 27, at[2] - 0.05), (17, 28, 0.1), ends_paint(at), only=("north", "south"), dens=1.3, keep=True, twin=True)
    tail(g)
    arms(g)
    legs(g)
    return g.shrunk(U)


FACE = [Blob((0, 115, 1), (22.5, 19, 21.5), tag="skull"), Blob((0, 127, -3), (15, 8, 18), tag="skull"),
        Blob((0, 107, -25), (9.6, 9.0, 17), tag="bridge"), Blob((0, 107.4, -38), (9.2, 6.4, 6.6), tag="nose")]
FACE += both([Blob((5.4, 110.4, -40), (4.2, 3.6, 4.6), tag="nostril"), Blob((8.2, 101.5, -30), (7.4, 6.0, 14), tag="lip"),
              Blob((17.0, 104.5, -9), (8.6, 12, 15), tag="cheek"), Blob((12.5, 119.6, -19), (11.0, 4.4, 8.6), (14, 0, -18), tag="brow"),
              Blob((20.5, 116, 4), (5.6, 9, 11), tag="temple")])
JAW = both([Blob((9.8, 93.5, -20), (6.6, 5.6, 18), tag="jaw"), Blob((15.5, 97, -5), (7.6, 9, 13), tag="hinge")]) + \
    [Blob((0, 92.6, -33), (9.0, 5.6, 8.0), tag="chin"), Blob((0, 92, -14), (11, 6, 20), tag="gullet")]
LIP = (98.6, 95.6)


def face_paint():
    def extra(t, n, c, gap, who, tags):
        P = t.P
        x, y, z = P[:, 0], P[:, 1], P[:, 2]
        ang = np.arctan2(x, np.maximum(y - 112, -16) + 24)
        d = scales(P, c, ang * 30, z * 0.7 - y * 0.7, 3.3, np.clip(0.35 + (z + 44) / 24, 0.35, 1.0), 0.05)
        lip = ease((101.0 - y) / 1.4) * (z < -9)
        d = lerp(d, col(HIDE["base"]) * (0.86 + 0.2 * n[:, 1:2]), lip)
        d = np.where(((np.abs(y - 101.1) < 0.4) & (z < -9))[:, None], col(SKIN["line"]), d)
        brow = np.isin(who, [tags[k] for k in tags if k in ("brow", ("m", "brow"))])
        d = np.where((brow & (n[:, 1] < -0.05))[:, None], col(DUSK["line"]), d)
        beside = (t.F == INDEX["east"]) | (t.F == INDEX["west"])
        corner = ((z + 24.6) / 3.0) ** 2 + ((y - 112.4) / 2.7) ** 2
        d = np.where((beside & (np.abs(x) > 19) & (corner < 1.0))[:, None], lerp(col(SCLERA[1]), col(SCLERA[2]), np.clip((y - 111) / 3, 0, 1)), d)
        d = np.where((brow & (gap > 0.5) & (n[:, 1] > 0.3))[:, None], lerp(d, col(DUSK["base"]), 0.7), d)
        top = ease((y - 120) / 6) * ease((n[:, 1] - 0.2) * 2)
        d = lerp(d, d * np.array([0.72, 0.76, 0.88]), top)
        front = z < -43.4
        hole = ((np.abs(x) - 5.0) / 2.0) ** 2 + ((y - 110.2 + 0.4 * (np.abs(x) - 5)) / 1.35) ** 2
        d = np.where((front & (hole < 2.0))[:, None], lerp(d, col(SKIN["line"]), 0.6), d)
        d = np.where((front & (hole < 1.0))[:, None], col(INK), d)
        wr = (np.abs(np.mod(z + 0.12 * (y - 116) ** 2, 4.2) - 2.1) < 0.5) & (z > -36) & (z < -20) & (n[:, 1] > 0.45) & (np.abs(x) < 6)
        d = np.where(wr[:, None], d * 0.72, d)
        roof = (t.F == INDEX["down"]) & (y < LIP[0] + 0.6)
        return np.where(roof[:, None], tones(SD.MAW, 0.4 + 0.2 * np.sin(z * 1.3)), d)
    return toon(FACE, SKIN, line=0.45, soft=2.2, extra=extra, up=0.95, contour=0.85)


def jaw_paint():
    def extra(t, n, c, gap, who, tags):
        P = t.P
        ang = np.arctan2(P[:, 0], P[:, 1] - 80)
        d = scales(P, c, ang * 18, P[:, 2], 3.2, 0.9, 0.05)
        pale = ease((91.5 - P[:, 1]) / 1.8)
        band = np.mod(P[:, 2], 4.4) / 4.4
        plate = tones(HIDE, 0.8 - 0.4 * band + 0.3 * n[:, 1])
        plate = np.where((band > 0.88)[:, None], col(HIDE["line"]), plate)
        d = lerp(d, plate, pale)
        lip = ease((P[:, 1] - 93.6) / 1.0) * (P[:, 2] < -8)
        d = lerp(d, col(HIDE["base"]) * 0.96, lip)
        return np.where(((np.abs(P[:, 1] - 93.4) < 0.35) & (P[:, 2] < -8))[:, None], col(SKIN["line"]), d)
    return toon(JAW, SKIN, line=0.4, soft=2.0, extra=extra, up=0.95, contour=0.85)


EYE_AT = (12.6, 111.8, -29.6)


def eye_paint(sx):
    def f(t):
        u = sx * (t.P[:, 0] - sx * EYE_AT[0]) / 7.6
        v = (t.P[:, 1] - EYE_AT[1]) / 4.4
        lid = 0.36 + 0.62 * u - 0.30 * u * u
        low = -0.74 + 0.26 * (u - 0.1) ** 2 + 0.16 * u
        inside = (v < lid) & (v > low) & (np.abs(u) < 0.94)
        c = np.zeros((len(u), 4))
        c[:, :3], c[:, 3] = INK, np.where((v < lid + 0.5) & (v > low - 0.36) & (np.abs(u) < 1.0), 255, 0)
        r = np.sqrt((u * 1.45) ** 2 + (v * 0.95 + 0.12) ** 2)
        ir = np.where((r < 0.36)[:, None], col(SCLERA[0]), np.where((r < 0.72)[:, None], col(SCLERA[1]), col(SCLERA[2])))
        ir = np.where((v > lid - 0.30)[:, None], ir * 0.66, ir)
        slit = np.abs(u * 1.45) < 0.15 * np.clip(1 - np.abs(v + 0.15) ** 2, 0, 1) + 0.05
        ir = np.where(slit[:, None], col(INK), ir)
        glint = (u * 1.45 + 0.34) ** 2 + (v - 0.05) ** 2 < 0.03
        c[inside, :3] = np.where(glint[:, None], 255.0, ir)[inside]
        return c
    return f


def grin_paint(t):
    side = np.where((t.F == INDEX["east"]) | (t.F == INDEX["west"]), t.P[:, 2], t.P[:, 0])
    k = np.mod(side, 2.5)
    y = t.P[:, 1]
    c = tones(SD.IVORY, 0.74 - 0.1 * np.abs(k - 1.25) + 0.05 * (y - 97))
    c = np.where(((k < 0.42) | (np.abs(y - 97.1) < 0.3))[:, None], col(SD.IVORY["line"]), c)
    return np.where((t.F == INDEX["up"])[:, None] | (t.F == INDEX["down"])[:, None], col(SD.MAW["deep"]), c)


SIDE_HORN = [(12.0, 15, (0, 0, 98)), (11.4, 14, (0, 0, 6)), (10.7, 13, (0, 0, -20)), (10.0, 13, (0, 0, -34)), (9.2, 13, (0, 0, -36)), (8.3, 14, (0, 0, -26)),
             (7.3, 13, (0, 0, -18)), (6.2, 13, (0, 0, 14)), (4.8, 12, (0, 0, 22)), (3.0, 11, (0, 0, 10))]
CROWN_HORN = [(8.4, 11, (-10, 0, 6)), (7.7, 11, (4, 0, 0)), (6.9, 11, (4, 0, -3)), (6.0, 10, (4, 0, -4)), (4.8, 10, (2, 0, -3)), (3.2, 10, (0, 0, -2))]
BACK_HORN = [(6.8, 9, (-26, 0, 30)), (6.0, 9, (8, 0, -6)), (5.0, 9, (8, 0, -8)), (3.8, 8, (6, 0, -8)), (2.2, 8, (4, 0, -4))]
HORNS = (("horn_", (19.5, 111.5, -1.13), SIDE_HORN, 0.50), ("crown_", (8.2, 128.0, -9), CROWN_HORN, 0.42), ("hornb_", (16.5, 126.5, 6), BACK_HORN, 0.36))

WHISKERS = 8
WHISKER_LN = 11.5
WHISKER_REST = ((-24, 62), (6, -10), (4, -30), (4, -20), (2, 6), (0, 8), (-2, -6), (-2, -8))


def whisker_paint(t):
    side = t.A * 2 - 1
    return tones(JET, 0.56 - 0.3 * np.abs(side + 0.2) + 0.14 * (t.F == INDEX["north"]))


def whiskers(g):
    for sx, tag in ((1, "l"), (-1, "r")):
        parent, x, y, z = "head", sx * 9.6, 104.6, -39.0
        for k in range(WHISKERS):
            name, (rx, rz) = f"wh_{tag}{k}", WHISKER_REST[k]
            g.bone(name, parent, (x, y, z), (rx, 0, -sx * rz))
            w = 3.0 * (1 - k / (WHISKERS + 2.0)) + 0.3
            g.box(name, (x - w / 2, y - WHISKER_LN, z - w / 2), (w, WHISKER_LN + 0.9, w), whisker_paint, keep=True,
                  only=("north", "south", "east", "west", "down"), dens=1.3)
            parent, y = name, y - WHISKER_LN


GOATEE = [hair((0, 3, 0), (0, -1, 0), (1, 0, 0), 34, 17, JET, seed=400 + v, gap=3.4, wide=7.4, sway=4.0, short=0.5, taper=0.95, dense=3, full=11,
               crown=0.6, ink=0.45, bias=0.08) for v in range(2)]
GOATEE_ROOTS = ((0, -39, 16, 0), (-5.5, -35, 24, 38), (5.5, -35, 24, -38), (0, -31, 32, 0))
LOCKS = {ln: [hair((0, 4, 0), (0, -1, 0), (1, 0, 0), ln + 4, 22, JET, seed=430 + v + ln, gap=4.2, wide=10.0, sway=5.0, short=0.5, taper=0.95, dense=3,
                   full=18, crown=0.35, ink=0.5, bias=0.08) for v in range(3)] for ln in (34, 58)}
STRANDS = [(-150, 34, 20, 18), (-122, 34, 20, 15), (-96, 34, 19, 12), (-68, 58, 18, 10), (-42, 58, 17, 9), (-16, 58, 15, 12), (16, 58, 15, 12),
           (42, 58, 17, 9), (68, 58, 18, 10), (96, 34, 19, 12), (122, 34, 20, 15), (150, 34, 20, 18),
           (-108, 34, 17, 34), (-80, 34, 17, 32), (-52, 58, 15, 30), (-26, 58, 13, 34), (0, 58, 12, 36), (26, 58, 13, 34), (52, 58, 15, 30),
           (80, 34, 17, 32), (108, 34, 17, 34)]


def locks(g):
    for k, (roll, ln, rad, lift) in enumerate(STRANDS):
        a = math.radians(roll)
        at = (rad * math.sin(a), 114 - rad * 0.72 * math.cos(a), 13.0 + (4 if k >= 12 else 0) + (k % 2) * 0.8)
        name, v = f"hs{k}", k % 3
        g.bone(name, "head", at, (lift, 0, -roll))
        cut = ln * 0.5
        SD.card(g, name, at, 30, -cut, 4, LOCKS[ln][v], ("lock", ln, v, 0), dens=1.25, axis="y")
        g.bone(name + "t", name, (at[0], at[1] - cut, at[2]))
        SD.card(g, name + "t", at, 30, -ln, -cut, LOCKS[ln][v], ("lock", ln, v, 1), dens=1.25, axis="y")


def mop_paint(t):
    a = np.arctan2(t.P[:, 0], t.P[:, 2] - 2)
    s = np.mod(a * 5.5 + 0.5 * np.sin(t.P[:, 1] * 0.22 + a * 3), 1.0)
    c = tones(JET, 0.52 - 0.36 * np.abs(s - 0.4) + 0.01 * (t.P[:, 1] - 112))
    return np.where((s > 0.9)[:, None], col(JET["line"]), c)


def head_model():
    g = Model("geometry.truepiece.hybrid_horns", 1.5, (6, 6), (0, 2, 0))
    g.probe = 0.06
    g.bone("head", None, (0, 96, 0))
    paint = face_paint()
    g.box("head", (-18.58, 93.42, -18.58), (37.5, 37.0, 37.0), paint)
    g.loft("head", FACE, -45, 14, paint, step=2.4, cost=4.0, axis=2, most=5, clip=(LIP[0], 199), least=0.8, phase=PHASE["face"], **FINE)
    g.loft("head", JAW, -41, 8, jaw_paint(), step=2.6, cost=4.0, axis=2, most=4, clip=(-99, LIP[1]), least=0.8, phase=PHASE["jaw"], **FINE)
    grin = [Blob((0, 97, -20), (13.2, 60, 22.6))]
    g.loft("head", grin, LIP[1] - 0.6, LIP[0] + 0.6, grin_paint, step=4.0, cost=2.0, most=5, least=1.0, phase=PHASE["grin"], dens=2.2, **FINE)
    mop = [Blob((0, 113, 6), (24.5, 23, 19), tag="mop")]
    g.loft("head", mop, 96, 134, mop_paint, step=4.0, cost=6.0, most=4, least=1.0, phase=PHASE["mop"], clip=(3.0, 99), **FINE)
    for sx in (1, -1):
        x, y, z = sx * EYE_AT[0], EYE_AT[1], EYE_AT[2]
        g.box("head", (x - 8.0, y - 5.4, z), (16.0, 11.0, 3.0), eye_paint(sx), rot=(0, sx * 7, 0), pivot=(x, y, z), only=("north",), dens=3.0, keep=True)
        for tz, ln, w in ((-37.9, 6.4, 2.9), (-30.0, 3.6, 2.2)):
            SD.tooth(g, "head", sx * (9.9 if tz < -35 else 12.4), LIP[0] + 0.6, tz, w, ln, False)
        SD.tooth(g, "head", sx * 10.6, LIP[1] - 0.6, -33.3, 2.7, 6.2, True)
        for tag, base, segs, split in HORNS:
            SD.horn(g, tag + ("l" if sx > 0 else "r"), "head", base, segs, sx, split, pals=(HORN, VIOLET), dens=1.5, gap=0.8)
    whiskers(g)
    g.bone("beard", "head", (0, 90, -34))
    for k, (x, z, rx, ry) in enumerate(GOATEE_ROOTS):
        at = (x, 89.0, z)
        g.bone(f"beard{k}", "beard", at, (-rx, ry, 0))
        SD.card(g, f"beard{k}", at, 25, -31, 3, GOATEE[k % 2], ("goatee", k % 2), dens=1.6, axis="y")
    locks(g)
    return g.shrunk(U)


@lru_cache(maxsize=None)
def built():
    head, body = head_model(), body_model()
    return Sheet(((512, 512), (1024, 512), (1024, 1024))).add(head, body).bake(), head, body


WALK = "math.clamp(q.modified_move_speed, 0, 1)"
STEP = "math.clamp(q.modified_move_speed * 2, 0, 1)"
LOOK = "q.target_x_rotation"


def sway(rate, lag, amp):
    return f"math.sin(q.life_time * {rate} - {lag}) * {amp:.1f}"


def animations():
    body, head = {}, {}
    for k in range(TAIL_N):
        rx, ry = sway(120, k * 32, 1.4 + k * 0.55), sway(85, k * 28, 2.0 + k * 1.1)
        if k == 0:
            rx += f" + {STEP} * 12 - q.is_sneaking * 10 + q.is_riding * 42"
        elif k < 3:
            rx += f" + {STEP} * 5"
        if k >= 2:
            ry += f" + math.sin(q.modified_distance_moved * 18 - {k * 28}) * {k * 0.9:.1f} * {WALK}"
        body[f"tail{k}"] = [rx, ry, "0"]
    for k in range(BRUSHES):
        body[f"ttuft{k}"] = [sway(170, k * 50, 5), "0", sway(120, k * 40, 5)]
        body[f"ttuft{k}t"] = [sway(170, k * 50 + 60, 11), "0", "0"]
    for k in range(2):
        body[f"sash_end{k}"] = [f"{sway(140, k * 50, 5)} - {WALK} * 10", "0", sway(110, k * 60, 4)]
    for tag, k0 in (("l", 0), ("r", 80)):
        for k in range(WHISKERS):
            rx = sway(120, k * 38 + k0, 1.6 + k * 0.9) + (f" - {LOOK} * 0.85" if k == 1 else "")
            head[f"wh_{tag}{k}"] = [rx, "0", sway(90, k * 33 + k0, 1.4 + k * 0.8)]
    for k in range(len(STRANDS)):
        down = abs(STRANDS[k][0]) < 70
        head[f"hs{k}"] = [sway(130, k * 47, 3) + (f" - {LOOK} * 0.6" if down else ""), "0", sway(100, k * 35, 2.4)]
        head[f"hs{k}t"] = [sway(130, k * 47 + 55, 7), "0", sway(100, k * 35 + 50, 4)]
    head["beard"] = [f"math.clamp(-{LOOK} * 0.7, -30, 30)", "0", "0"]
    for k in range(len(GOATEE_ROOTS)):
        head[f"beard{k}"] = [sway(130, k * 50, 4), "0", sway(100, k * 65, 4)]
    sets = {"tail": body, "head": head}
    out = {f"animation.truepiece.hybrid.{n}": {"loop": True, "bones": {b: {"rotation": v} for b, v in bones.items()}} for n, bones in sets.items()}
    hide = {"scale": 0}
    out["animation.truepiece.hybrid.head_fp"] = {"loop": True, "bones": {"head": hide}}
    out["animation.truepiece.hybrid.body_fp"] = {"loop": True, "bones": {b: hide for b in ("body", "rightLeg", "leftLeg")}}
    return out
