#!/usr/bin/env python3
import math

from PIL import Image

from tp_kit import (BP, RP, ENTITY_FORMAT, FACES6, Atlas, Geo, blend, bx, fixed_flip, jitter, mirror, mix, put, save,
                    shade, smooth, solid, turned, wjson)

T = Image.Transpose

FUR = (128, 80, 46)
FUR_LIGHT = (178, 126, 78)
FUR_DARK = (78, 46, 26)
CREAM = (238, 224, 198)
CREAM_LIGHT = (252, 246, 232)
CREAM_DARK = (196, 174, 142)
MUZZLE = (168, 120, 80)
MUZZLE_LIGHT = (206, 162, 118)
MUZZLE_DARK = (116, 78, 48)
HOOF = (54, 42, 38)
HOOF_LIGHT = (100, 84, 74)
HOOF_DARK = (26, 20, 18)
NOSE = (52, 92, 196)
NOSE_DARK = (26, 44, 118)
NOSE_SHINE = (150, 190, 250)
INK = (18, 12, 10)
EYE_WHITE = (246, 242, 234)
IRIS = (92, 54, 28)
EAR_IN = (214, 150, 128)
SHORTS = (172, 46, 54)
SHORTS_LIGHT = (212, 86, 88)
SHORTS_DARK = (104, 22, 32)
ANTLER = [(98, 72, 46), (146, 112, 74), (192, 160, 116), (228, 208, 168), (246, 236, 212)]
ANTLER_KEYS = [0.0, 0.22, 0.52, 0.8, 1.0]
LEFT_INSET = 0.1

SKULL = ((-4.75, 23.4, -4.75), (9.5, 9.5, 9.5))
EYE = [".KKK.", "KHIIK", "KIPIK", ".KKK."]
EYES_AT = (1, 5)
HEAVY_BEAM = [(1.7, 1.8, (-8, 0, 30)), (1.5, 2.6, (-8, 0, 12)), (1.35, 2.6, (10, 0, -4)), (1.2, 2.4, (14, 0, -12)),
              (1.05, 2.2, (12, 0, -10)), (0.85, 1.8, (8, 0, -6))]
HEAVY_TINES = {1: [(1.0, 2.4, (68, 0, 4)), (0.8, 1.4, (-30, 0, 0))],
               3: [(0.95, 2.4, (-30, 0, 26)), (0.75, 1.3, (-16, 0, 6))],
               4: [(0.85, 2.0, (36, 0, -26)), (0.7, 1.1, (-20, 0, 0))]}
TORSO = ((-4.6, 11.5, -2.6), (9.2, 13.05, 5.2))
PECS = ((-4.3, 18.5, -3.15), (8.6, 5.6, 0.6))
ABS = ((-3.4, 14.0, -2.95), (6.8, 4.5, 0.4))
RUFF = ((-3.6, 21.9, -3.55), (7.2, 2.8, 0.9))
RUFF_TUFTS = [(-3.4, 1.6, 1.0), (-1.75, 1.7, 1.5), (0.05, 1.7, 1.25), (1.85, 1.55, 0.9)]
BACK = ((-4.0, 15.0, 2.45), (8.0, 9.3, 0.7))
BAND = ((-4.85, 11.3, -2.85), (9.7, 2.6, 5.7))
KNOT = ((-0.7, 12.0, -3.15), (1.4, 1.2, 0.35))
ARM = [((-8.75, 17.75, -2.7), (5.3, 6.9, 5.4), "pelt"), ((-9.2, 20.25, -3.05), (5.4, 4.75, 6.1), "pelt"),
       ((-8.95, 14.25, -2.85), (5.6, 3.75, 5.7), "pelt"), ((-9.15, 13.0, -3.1), (6.0, 1.5, 6.2), "cream"),
       ((-8.8, 10.4, -2.8), (5.3, 2.85, 5.6), "hoof")]
ELBOW = ((-8.2, 16.8, 2.6), (4.0, 2.2, 0.8))
LEG = [((-4.65, 7.0, -2.75), (5.3, 5.75, 5.5), "shorts"), ((-4.8, 6.6, -2.9), (5.6, 1.0, 5.8), "shorts_dk"),
       ((-4.4, 2.5, -2.5), (4.8, 4.75, 5.0), "pelt"), ((-4.65, 1.75, -2.8), (5.3, 1.25, 5.6), "cream"),
       ((-4.6, -0.45, -3.4), (5.2, 2.45, 6.0), "hoof")]


def paint_pelt(base, light, dark, strands=3.0, ln=(4, 12)):
    def p(tile, rnd):
        n = tile.size[0]
        px = tile.load()
        for x in range(n):
            for y in range(n):
                px[x, y] = jitter(base + (255,), rnd, 0.045)
        for _ in range(int(n * n * strands / 32)):
            x, y0 = rnd.randrange(n), rnd.randrange(n)
            length = rnd.randint(*ln)
            c = light if rnd.random() < 0.5 else dark
            k = rnd.uniform(0.4, 0.78)
            drift = rnd.choice((-1, 0, 0, 1)) * 0.18
            for i in range(length):
                xx, yy = int(round(x + drift * i)) % n, (y0 + i) % n
                px[xx, yy] = mix(px[xx, yy][:3], c, k * (1 - (i / length) ** 2 * 0.6)) + (255,)
    return p


def pelt(base=FUR, light=FUR_LIGHT, dark=FUR_DARK, **kw):
    return paint_pelt(base, light, dark, **kw)


def paint_hoof(tile, rnd):
    n = tile.size[0]
    px = tile.load()
    for x in range(n):
        for y in range(n):
            c = mix(HOOF_LIGHT, HOOF, min(1.0, y / 5)) if y < 5 else mix(HOOF, HOOF_DARK, (y - 5) / (n - 5) * 0.7)
            if x % 9 == 4 and rnd.random() < 0.6:
                c = mix(c, HOOF_LIGHT, 0.25)
            px[x, y] = jitter(c + (255,), rnd, 0.04)


def paint_hoof_front(tile, rnd):
    paint_hoof(tile, rnd)
    px = tile.load()
    for u0, w in ((0, 11), (12, 11)):
        mid = u0 + w // 2
        for v in range(12):
            put(px, mid, v, HOOF_DARK)
            blend(px, mid - 1, v, HOOF_DARK, 0.4)
            blend(px, mid + 1, v, HOOF_LIGHT, 0.35)
        for u in range(u0, u0 + w):
            blend(px, u, 0, HOOF_LIGHT, 0.5)
            blend(px, u, 1, HOOF_LIGHT, 0.25)


def paint_nose(tile, rnd):
    n = tile.size[0]
    px = tile.load()
    for x in range(n):
        for y in range(n):
            px[x, y] = jitter(mix(NOSE, NOSE_DARK, min(1.0, y / 6) * 0.5) + (255,), rnd, 0.04)
    for u in range(1, 5):
        blend(px, u, 0, NOSE_SHINE, 0.55)
    blend(px, 1, 1, NOSE_SHINE, 0.7)
    blend(px, 2, 1, NOSE_SHINE, 0.35)
    for u in (0, 6):
        for v in range(4):
            blend(px, u, v, NOSE_DARK, 0.5)
    for u, v in ((1, 3), (2, 3), (4, 3), (5, 3)):
        put(px, u, v, mix(NOSE_DARK, INK, 0.6))


def antler_colour(f):
    for i in range(len(ANTLER_KEYS) - 1):
        if f <= ANTLER_KEYS[i + 1]:
            t = (f - ANTLER_KEYS[i]) / (ANTLER_KEYS[i + 1] - ANTLER_KEYS[i])
            return mix(ANTLER[i], ANTLER[i + 1], smooth(t))
    return ANTLER[-1]


def paint_agrad(tile, rnd):
    n = tile.size[0]
    px = tile.load()
    for y in range(n):
        c0 = antler_colour(1 - y / (n - 1))
        for x in range(n):
            c = c0
            if (x + y // 2) % 7 == 0:
                c = shade(c0, 0.9)
            px[x, y] = jitter(c + (255,), rnd, 0.03)


def paint_heavy_face(tile, rnd):
    pelt()(tile, rnd)
    px = tile.load()
    for u in range(19):
        for v in range(10, 19):
            blend(px, u, v, MUZZLE, 0.18 + 0.04 * (v - 10))
    eye = {}
    for u0 in (EYES_AT[0], 18 - EYES_AT[0] - 4):
        for r, line in enumerate(EYE):
            for c, ch in enumerate(line):
                if ch != ".":
                    eye[(u0 + c, EYES_AT[1] + r)] = ch
    for u in range(19):
        if 8 <= u <= 10:
            continue
        for v in (3, 4):
            if (u, v) not in eye:
                blend(px, u, v, FUR_DARK, 0.55 if v == 3 else 0.3)
    for (u, v) in list(eye):
        for du, dv in ((-1, 0), (1, 0), (0, 1), (0, -1)):
            q = (u + du, v + dv)
            if q not in eye and 0 <= q[0] < 19 and 0 <= q[1] < 19:
                blend(px, q[0], q[1], FUR_DARK, 0.35)
    cols = {"K": INK, "W": EYE_WHITE, "H": (255, 255, 255), "I": IRIS, "P": (10, 6, 4)}
    for (u, v), ch in eye.items():
        put(px, u, v, cols[ch])
    for u in range(6, 13):
        for v in range(0, 3):
            blend(px, u, v, FUR_LIGHT, 0.25)


def paint_muzzle(tile, rnd):
    pelt(MUZZLE, MUZZLE_LIGHT, MUZZLE_DARK, strands=1.6, ln=(2, 5))(tile, rnd)
    px = tile.load()
    for u in range(11):
        lift = 1 if u in (0, 10) else 0
        put(px, u, 6 - lift, mix(MUZZLE_DARK, INK, 0.6))
        blend(px, u, 5 - lift, MUZZLE_DARK, 0.3)
        for v in range(7, 9):
            blend(px, u, v, MUZZLE_LIGHT, 0.35)
    for u in range(12, 22):
        if u < 18:
            put(px, u, 6, mix(MUZZLE_DARK, INK, 0.5 if u < 16 else 0.25))
        for v in range(0, 3):
            blend(px, u, v, FUR, 0.25)


def paint_pecs(tile, rnd):
    pelt()(tile, rnd)
    px = tile.load()
    for u in range(18):
        x = (u + 0.5) / 2 - 4.3
        for v in range(12):
            y = 24.1 - (v + 0.5) / 2
            ax = abs(x)
            k = 0.0
            edge = 18.9 + 1.4 * (1 - min(1.0, ax / 4.0)) ** 2
            if y < edge + 0.6:
                k = 0.45 * (1 - (y - edge + 0.6) / 1.2) if y > edge - 0.6 else 0.45
            if ax < 0.45:
                k = max(k, 0.5)
            if y > 22.6:
                blend(px, u, v, FUR_LIGHT, 0.25)
            if k:
                blend(px, u, v, FUR_DARK, min(0.6, k))


def paint_abs(tile, rnd):
    pelt(CREAM, CREAM_LIGHT, CREAM_DARK, strands=1.8, ln=(3, 7))(tile, rnd)
    px = tile.load()
    for u in range(14):
        x = (u + 0.5) / 2 - 3.4
        for v in range(9):
            y = 18.5 - (v + 0.5) / 2
            if abs(x) < 0.4 or abs(y - 17.0) < 0.3 or abs(y - 15.4) < 0.3:
                blend(px, u, v, CREAM_DARK, 0.55)
            if abs(x) > 2.9:
                blend(px, u, v, MUZZLE, 0.35)


def paint_shorts(base, light, dark, every=5):
    def p(tile, rnd):
        n = tile.size[0]
        px = tile.load()
        lines, x = [], rnd.randint(1, every)
        while x < n + every:
            lines.append(x)
            x += rnd.randint(every - 1, every + 2)
        for y in range(n):
            wob = int(round(math.sin(y * 0.4) * 0.8))
            for x in range(n):
                d = min(abs(x - l - wob) for l in lines)
                c = dark if d == 0 else mix(base, dark, 0.3) if d == 1 else mix(base, light, 0.2) if d == 2 else base
                px[x, y] = jitter(c + (255,), rnd, 0.03)
    return p


def heavy_atlas():
    a = Atlas(256, 32, 7203)
    a.swatch("pelt", pelt())
    a.swatch("pelt_h", turned(pelt(), T.TRANSPOSE))
    a.swatch("pelt_dk", pelt(shade(FUR, 0.78), FUR, FUR_DARK))
    a.swatch("pelt_l", pelt(mix(FUR, FUR_LIGHT, 0.45), FUR_LIGHT, FUR))
    a.swatch("cream", pelt(CREAM, CREAM_LIGHT, CREAM_DARK, strands=2.4, ln=(4, 10)))
    a.swatch("cream_dk", pelt(CREAM_DARK, CREAM, shade(CREAM_DARK, 0.85), strands=2.0))
    a.swatch("muz", pelt(MUZZLE, MUZZLE_LIGHT, MUZZLE_DARK, strands=1.6, ln=(2, 5)))
    a.swatch("muz_dk", pelt(MUZZLE_DARK, MUZZLE, shade(MUZZLE_DARK, 0.8), strands=1.6, ln=(2, 5)))
    a.swatch("hface", paint_heavy_face)
    a.swatch("muzzle", paint_muzzle)
    a.swatch("nose", paint_nose)
    a.swatch("pecs", paint_pecs)
    a.swatch("abs", paint_abs)
    a.swatch("hoof", paint_hoof)
    a.swatch("hoof_f", paint_hoof_front)
    a.swatch("earin", pelt(EAR_IN, mix(EAR_IN, (255, 255, 255), 0.3), shade(EAR_IN, 0.8), strands=1.2, ln=(2, 4)))
    a.swatch("shorts", paint_shorts(SHORTS, SHORTS_LIGHT, SHORTS_DARK))
    a.swatch("shorts_dk", paint_shorts(shade(SHORTS, 0.74), SHORTS, SHORTS_DARK, 4))
    a.swatch("agrad", paint_agrad)
    return a


def F(side="pelt", top="pelt", bottom="pelt_dk", north=None, south=None, skip=()):
    d = {"east": side, "west": side, "north": north or side, "south": south or side, "up": top, "down": bottom}
    for f in skip:
        d[f] = None
    return d


def kind(k):
    if k == "pelt":
        return F()
    if k == "cream":
        return F("cream", "cream", "cream_dk")
    if k in ("shorts", "shorts_dk"):
        return F(k, "shorts_dk", "shorts_dk")
    if k == "hoof":
        return F("hoof", "hoof", "hoof")
    return solid(k)


def antler(g, a, parent, base, sx, tag, beam, tines, f0=0.0):
    total = sum(s[1] for s in beam)
    x, y, z = sx * base[0], base[1], base[2]
    u0, v0 = a.slots["agrad"]
    n = a.tile

    def faces(t, f_lo, f_hi):
        top = (1 - f_hi) * (n - 1)
        bot = (1 - f_lo) * (n - 1)
        w = max(1, int(round(t * 2)))
        out = {f: {"uv": [u0 + a.pick.randint(0, n - w), v0 + top], "uv_size": [w, max(1.0, bot - top)]}
               for f in ("north", "south", "east", "west")}
        cap = min(float(w), max(1.0, bot - top))
        out["up"] = {"uv": [u0, v0 + top], "uv_size": [w, cap]}
        out["down"] = {"uv": [u0, v0 + max(0.0, min(n - cap, bot - cap))], "uv_size": [w, cap]}
        return out

    done = 0.0
    for k, (t, ln, (rx, ry, rz)) in enumerate(beam):
        name = f"{tag}{k}"
        g.bone(name, parent, (x, y, z), (rx, sx * ry, sx * rz))
        lo, hi = f0 + (1 - f0) * done / total, f0 + (1 - f0) * (done + ln) / total
        bx(g, name, (x - t / 2, y - 0.25, z - t / 2), (t, ln + 0.5, t), faces(t, lo * 0.85, hi * 0.85 + 0.05))
        if k == 0:
            bx(g, name, (x - t / 2 - 0.3, y - 0.2, z - t / 2 - 0.3), (t + 0.6, 0.7, t + 0.6), faces(t + 0.6, 0.0, 0.08))
        tp, ty = name, y + ln
        for j, (t2, ln2, (rx2, ry2, rz2)) in enumerate(tines.get(k, [])):
            tn = f"{tag}{k}t{j}"
            g.bone(tn, tp, (x, ty, z), (rx2, sx * ry2, sx * rz2))
            bx(g, tn, (x - t2 / 2, ty - 0.25, z - t2 / 2), (t2, ln2 + 0.5, t2), faces(t2, hi * 0.85 + 0.05 * j, min(1.0, hi + 0.35 + 0.2 * j)))
            tp, ty = tn, ty + ln2
        parent, y, done = name, y + ln, done + ln


def heavy_head(a):
    g = Geo("geometry.truepiece.heavy_head", a, bounds=(4, 4.5), offset=(0, 2.0, 0))
    h = g.bone("head", None, (0, 24, 0))
    bx(g, h, SKULL[0], SKULL[1], F(north=a.fixed("hface", 0, 0, 19, 19)))
    bx(g, h, (-2.75, 23.6, -9.25), (5.5, 4.4, 4.6), {"north": a.fixed("muzzle", 0, 0, 11, 8.8),
                                                     "east": a.fixed("muzzle", 12, 0, 9.2, 8.8),
                                                     "west": fixed_flip(a, "muzzle", 12, 0, 9.2, 8.8),
                                                     "up": "muz", "down": "muz_dk"})
    bx(g, h, (-1.75, 28.0, -8.35), (3.5, 1.2, 3.7), {"north": "muz", "east": "muz", "west": "muz", "up": "pelt_l"})
    bx(g, h, (-1.6, 25.9, -9.6), (3.2, 1.9, 0.5), {"north": a.fixed("nose", 0, 0, 6.4, 3.8), "up": "nose",
                                                   "down": "nose", "east": "nose", "west": "nose"})
    bx(g, h, (-2.2, 23.0, -8.6), (4.4, 0.9, 3.95), {"north": "muz_dk", "east": "muz_dk", "west": "muz_dk",
                                                    "down": "pelt_dk", "south": "pelt_dk"})
    bx(g, h, (-2.6, 32.4, -5.15), (5.2, 1.0, 1.1), F("pelt_l", "pelt_l", "pelt"))
    for sx in (-1, 1):
        tag = "l" if sx > 0 else "r"
        o, s = (4.55, 23.9, -4.45), (0.7, 3.2, 3.4)
        bx(g, h, o if sx > 0 else mirror(o, s), s, F("pelt_l", "pelt_l", "pelt"))
        ear = f"ear_{tag}"
        g.bone(ear, h, (sx * 4.6, 30.2, 0.2), (0, 0, -22 * sx))
        o, s = (4.4, 29.4, -1.0), (2.4, 1.6, 2.4)
        bx(g, ear, o if sx > 0 else mirror(o, s), s, F(north="earin"))
        o, s = (6.7, 29.55, -0.8), (1.6, 1.3, 2.0)
        bx(g, ear, o if sx > 0 else mirror(o, s), s, F(north="earin"))
        o, s = (8.2, 29.7, -0.55), (0.9, 1.0, 1.5)
        bx(g, ear, o if sx > 0 else mirror(o, s), s, F("pelt_dk", "pelt_dk", "pelt_dk"))
        antler(g, a, h, (2.2, 32.6, 0.4), sx, f"ant_{tag}", HEAVY_BEAM, HEAVY_TINES)
    return g


def heavy_body(a):
    g = Geo("geometry.truepiece.heavy_body", a, bounds=(5, 4), offset=(0, 1.5, 0))
    b = g.bone("body", None, (0, 24, 0))
    for name, piv in (("rightArm", (-5, 22, 0)), ("leftArm", (5, 22, 0)), ("rightLeg", (-1.9, 12, 0)),
                      ("leftLeg", (1.9, 12, 0))):
        g.bone(name, None, piv)
    bx(g, b, TORSO[0], TORSO[1], F("pelt", "pelt", "pelt_dk"))
    bx(g, b, PECS[0], PECS[1], {"north": a.fixed("pecs", 0, 0, 17.2, 11.2), "east": "pelt", "west": "pelt",
                                "up": "pelt", "down": "pelt_dk"})
    bx(g, b, ABS[0], ABS[1], {"north": a.fixed("abs", 0, 0, 13.6, 9), "east": "cream", "west": "cream",
                              "down": "cream_dk"})
    bx(g, b, RUFF[0], RUFF[1], F("cream", "cream", "cream_dk"))
    for x0, w, drop in RUFF_TUFTS:
        bx(g, b, (x0, 21.9 - drop, -3.45), (w, drop + 0.25, 0.7), F("cream", "cream", "cream_dk", skip=("up", "south")))
    bx(g, b, BACK[0], BACK[1], F("pelt", "pelt", "pelt_dk", skip=("north",)))
    bx(g, b, BAND[0], BAND[1], kind("shorts"))
    bx(g, b, KNOT[0], KNOT[1], F("cream_dk", "cream_dk", "cream_dk", skip=("south",)))
    g.bone("tail", b, (0, 13.4, 2.7), (28, 0, 0))
    bx(g, "tail", (-1.3, 12.2, 2.6), (2.6, 2.4, 2.6), F("cream", "pelt", "cream_dk"))
    bx(g, "tail", (-0.9, 12.5, 5.0), (1.8, 1.8, 1.2), F("cream", "pelt", "cream_dk"))
    for arm, sx in (("rightArm", -1), ("leftArm", 1)):
        for o, s, k in ARM:
            o2 = o if sx < 0 else mirror(o, s)
            faces = kind(k)
            if k == "hoof":
                faces["north"] = a.fixed("hoof_f", 0, 0, 10.6, 5.7) if sx < 0 else fixed_flip(a, "hoof_f", 0, 0, 10.6, 5.7)
            bx(g, arm, o2, s, faces)
        o, s = ELBOW
        bx(g, arm, o if sx < 0 else mirror(o, s), s, F("pelt_l", "pelt_l", "pelt", skip=("north",)))
    for leg, sx in (("rightLeg", -1), ("leftLeg", 1)):
        d = LEFT_INSET if sx > 0 else 0.0
        for o, s, k in LEG:
            o2 = o if sx < 0 else mirror(o, s)
            faces = kind(k)
            if k == "hoof":
                faces["north"] = a.fixed("hoof_f", 12, 0, 10.4, 4.9) if sx < 0 else fixed_flip(a, "hoof_f", 12, 0, 10.4, 4.9)
            bx(g, leg, (o2[0], o2[1] + d, o2[2] + d), (s[0], s[1] - 2 * d, s[2] - 2 * d), faces)
    return g


def heavy_animations():
    head = {}
    for tag, k0, sx in (("l", 0, 1), ("r", 110, -1)):
        flick = f"math.max(0, math.sin(q.life_time * 47 + {k0}) - 0.96) * 520"
        head[f"ear_{tag}"] = {"rotation": [f"math.sin(q.life_time * 130 + {k0}) * 3", "0",
                                           f"{-sx} * ({flick} + math.sin(q.life_time * 90 + {k0}) * 3)"]}
    body = {"tail": {"rotation": ["math.sin(q.life_time * 300) * 4 + q.modified_move_speed * 14",
                                  "math.sin(q.life_time * 520) * 9", "0"]}}
    return {"animation.truepiece.heavy.head": {"loop": True, "bones": head},
            "animation.truepiece.heavy.body": {"loop": True, "bones": body}}


def heavy_files():
    a = heavy_atlas()
    head, body = heavy_head(a), heavy_body(a)
    wjson(RP / "models" / "entity" / "heavy_head.geo.json", head.json(), compact=True)
    wjson(RP / "models" / "entity" / "heavy_body.geo.json", body.json(), compact=True)
    save(a.img, RP / "textures" / "models" / "armor" / "truepiece" / "hito_heavy.png")
    for item, geo, anim in (("hito_antlers", "geometry.truepiece.heavy_head", "animation.truepiece.heavy.head"),
                            ("hito_fur", "geometry.truepiece.heavy_body", "animation.truepiece.heavy.body")):
        desc = {"identifier": f"truepiece:{item}",
                "materials": {"default": "armor", "enchanted": "armor_enchanted"},
                "textures": {"default": "textures/models/armor/truepiece/hito_heavy",
                             "enchanted": "textures/misc/enchanted_item_glint"},
                "geometry": {"default": geo},
                "animations": {"sway": anim},
                "scripts": {"animate": ["sway"]},
                "render_controllers": ["controller.render.armor"]}
        wjson(RP / "attachables" / f"{item}.json", {"format_version": "1.10.0", "minecraft:attachable": {"description": desc}})
    return heavy_animations()


SEAT = [0.0, 1.0, -0.3]
WALK_BEAM = [(1.6, 2.6, (-36, 0, 32)), (1.45, 3.2, (-18, 0, 10)), (1.3, 3.0, (6, 0, -6)), (1.15, 2.8, (18, 0, -10)),
             (1.0, 2.4, (20, 0, -8)), (0.85, 2.0, (16, 0, -6))]
WALK_TINES = {0: [(1.1, 2.8, (96, 0, -16)), (0.85, 1.6, (-22, 0, 0))],
              2: [(1.0, 2.8, (-56, 0, 22)), (0.75, 1.5, (-20, 0, 0))],
              3: [(0.9, 2.4, (46, 0, -24))],
              4: [(0.8, 2.0, (-36, 0, 26)), (0.6, 1.2, (-10, 0, 0))],
              5: [(0.7, 1.6, (30, 0, 30))]}
WALK_LEGS = [("leg0", -1, -7.6, False, 0), ("leg1", 1, -7.6, False, 180), ("leg2", -1, 7.6, True, 180),
             ("leg3", 1, 7.6, True, 0)]
BALL_R = 20.0
BALL_Y = 20.0
BALL_LAYERS = 10
REINDEER_EYE = [".KKK.", "KHIPK", ".KKK."]


def paint_reindeer_side(tile, rnd):
    pelt()(tile, rnd)
    px = tile.load()
    for u in range(16):
        for v in range(12):
            if v >= 8:
                blend(px, u, v, MUZZLE, 0.16 + 0.05 * (v - 8))
    cols = {"K": INK, "H": (255, 255, 255), "I": IRIS, "P": (10, 6, 4)}
    for r, line in enumerate(REINDEER_EYE):
        for c, ch in enumerate(line):
            if ch != ".":
                put(px, 2 + c, 3 + r, cols[ch])
    for u, v in ((1, 4), (2, 2), (3, 2), (4, 2), (6, 4), (2, 6), (3, 6), (4, 6)):
        blend(px, u, v, FUR_DARK, 0.5)
    for u in range(1, 7):
        blend(px, u, 1, FUR_LIGHT, 0.35)


def paint_shag(tile, rnd):
    pelt(mix(FUR, FUR_LIGHT, 0.35), FUR_LIGHT, FUR, strands=3.0, ln=(3, 8))(tile, rnd)
    px = tile.load()
    n = tile.size[0]
    for _ in range(n * 2):
        cx, cy, r = rnd.randrange(n), rnd.randrange(n), rnd.uniform(1.2, 2.6)
        c = mix(FUR_LIGHT, CREAM, 0.35) if rnd.random() < 0.6 else FUR
        for k in range(10):
            ang = k * 0.7
            u, v = int(cx + math.cos(ang) * r * k / 10) % n, int(cy + math.sin(ang) * r * k / 10) % n
            blend(px, u, v, c, 0.45)


def reindeer_atlas():
    a = Atlas(256, 48, 9157)
    a.swatch("pelt", pelt())
    a.swatch("pelt_dk", pelt(shade(FUR, 0.74), FUR, FUR_DARK))
    a.swatch("pelt_l", pelt(mix(FUR, FUR_LIGHT, 0.45), FUR_LIGHT, FUR))
    a.swatch("cream", pelt(CREAM, CREAM_LIGHT, CREAM_DARK, strands=2.4, ln=(4, 10)))
    a.swatch("cream_dk", pelt(CREAM_DARK, CREAM, shade(CREAM_DARK, 0.85), strands=2.0))
    a.swatch("mane", pelt(CREAM, CREAM_LIGHT, CREAM_DARK, strands=4.0, ln=(8, 20)))
    a.swatch("muz", pelt(MUZZLE, MUZZLE_LIGHT, MUZZLE_DARK, strands=1.6, ln=(2, 5)))
    a.swatch("muz_dk", pelt(MUZZLE_DARK, MUZZLE, shade(MUZZLE_DARK, 0.8), strands=1.6, ln=(2, 5)))
    a.swatch("muzzle", paint_muzzle)
    a.swatch("nose", paint_nose)
    a.swatch("rside", paint_reindeer_side)
    a.swatch("hoof", paint_hoof)
    a.swatch("hoof_f", paint_hoof_front)
    a.swatch("earin", pelt(EAR_IN, mix(EAR_IN, (255, 255, 255), 0.3), shade(EAR_IN, 0.8), strands=1.2, ln=(2, 4)))
    a.swatch("agrad", paint_agrad)
    a.swatch("shag", paint_shag)
    a.swatch("shag_dk", pelt(shade(FUR, 0.86), FUR_LIGHT, FUR_DARK, strands=3.0, ln=(3, 8)))
    a.swatch("ink", lambda t, r: t.paste((*INK, 255), (0, 0, t.size[0], t.size[1])))
    a.swatch("shine", lambda t, r: t.paste((255, 255, 255, 255), (0, 0, t.size[0], t.size[1])))
    return a


def reindeer_geo(a):
    g = Geo("geometry.truepiece.reindeer", a, bounds=(5, 5), offset=(0, 2.0, 0))
    g.bone("root", None, (0, 0, 9))
    body = g.bone("body", "root", (0, 16, 0))
    bx(g, body, (-5, 11.5, -10.5), (10, 10, 21), F("pelt", "pelt_dk", "cream_dk"))
    bx(g, body, (-5.4, 10.9, -11.1), (10.8, 9.0, 7.4), F("pelt", "pelt", "cream_dk", north="cream"))
    bx(g, body, (-4.4, 10.7, -5.5), (8.8, 1.0, 12.5), F("cream_dk", "cream_dk", "cream_dk", skip=("up",)))
    bx(g, body, (-5.3, 12.6, 6.8), (10.6, 8.2, 4.5), F("pelt", "pelt_dk", "cream_dk", south="cream"))
    bx(g, body, (-4.0, 21.0, -10.0), (8.0, 1.6, 9.5), F("pelt_dk", "pelt_dk", "pelt_dk", skip=("down",)))
    g.bone("tail", body, (0, 20.2, 10.9), (25, 0, 0))
    bx(g, "tail", (-1.3, 16.8, 10.2), (2.6, 3.6, 1.6), F("pelt", "pelt", "cream", north="cream"))
    neck = g.bone("neck", body, (0, 17.5, -9.5), (30, 0, 0))
    bx(g, neck, (-3.0, 16.0, -12.6), (6.0, 11.5, 6.0), F("pelt", "pelt", "pelt", north="cream"))
    bx(g, neck, (-2.6, 15.0, -13.7), (5.2, 9.0, 1.4), F("mane", "mane", "cream_dk", skip=("south",)))
    bx(g, neck, (-2.1, 13.6, -13.4), (4.2, 1.8, 1.2), F("mane", "mane", "cream_dk", skip=("up", "south")))
    head = g.bone("head", neck, (0, 27.0, -9.6), (-22, 0, 0))
    bx(g, head, (-3.2, 25.2, -14.6), (6.4, 5.6, 7.4), {"north": "pelt_l", "south": "pelt", "up": "pelt", "down": "pelt_dk",
                                                      "east": a.fixed("rside", 0, 0, 14.8, 11.2),
                                                      "west": fixed_flip(a, "rside", 0, 0, 14.8, 11.2)})
    bx(g, head, (-2.2, 24.8, -19.0), (4.4, 4.0, 4.6), {"north": a.fixed("muzzle", 1.1, 0.8, 8.8, 8.0),
                                                      "east": a.fixed("muzzle", 12, 0.8, 9.2, 8.0),
                                                      "west": fixed_flip(a, "muzzle", 12, 0.8, 9.2, 8.0),
                                                      "up": "muz", "down": "muz_dk"})
    bx(g, head, (-1.4, 26.5, -19.5), (2.8, 1.9, 0.6), {"north": a.fixed("nose", 0, 0, 5.6, 3.8), "up": "nose",
                                                      "down": "nose", "east": "nose", "west": "nose"})
    bx(g, head, (-1.7, 24.2, -18.4), (3.4, 0.8, 4.0), {"north": "muz_dk", "east": "muz_dk", "west": "muz_dk",
                                                      "down": "pelt_dk", "south": "pelt_dk"})
    for sx in (-1, 1):
        tag = "l" if sx > 0 else "r"
        ear = f"ear_{tag}"
        g.bone(ear, head, (sx * 3.0, 30.0, -9.2), (0, 0, -28 * sx))
        o, s = (3.0, 29.4, -10.0), (1.9, 1.3, 1.9)
        bx(g, ear, o if sx > 0 else mirror(o, s), s, F(north="earin"))
        o, s = (4.7, 29.5, -9.85), (1.3, 1.1, 1.6)
        bx(g, ear, o if sx > 0 else mirror(o, s), s, F(north="earin"))
        o, s = (5.8, 29.6, -9.65), (0.8, 0.9, 1.2)
        bx(g, ear, o if sx > 0 else mirror(o, s), s, F("pelt_dk", "pelt_dk", "pelt_dk"))
        antler(g, a, head, (2.0, 30.6, -10.4), sx, f"ant_{tag}", WALK_BEAM, WALK_TINES)
    for name, sx, z, hind, _ in WALK_LEGS:
        x = 3.0 * sx
        top, knee = (13.5, 6.6) if hind else (13.0, 6.8)
        g.bone(name, "root", (x, top, z), (10, 0, 0) if hind else None)
        uw, ud = (3.6, 3.8) if hind else (3.2, 3.4)
        bx(g, name, (x - uw / 2, knee - 0.4, z - ud / 2), (uw, top + 1.5 - knee + 0.4, ud), F())
        kn = f"{name}_k"
        g.bone(kn, name, (x, knee, z), (-18, 0, 0) if hind else None)
        bx(g, kn, (x - 1.15, 1.7, z - 1.15), (2.3, knee - 1.4, 2.3), F("pelt_dk", "pelt_dk", "pelt_dk"))
        bx(g, kn, (x - 1.45, 1.4, z - 1.45), (2.9, 1.0, 2.9), F("cream", "cream", "cream_dk"))
        bx(g, kn, (x - 1.4, 0.0, z - 1.75), (2.8, 1.7, 3.3), {**kind("hoof"), "north": a.fixed("hoof_f", 2.7, 0, 5.6, 3.4)})
    return g


def furball_geo(a):
    g = Geo("geometry.truepiece.furball", a, bounds=(4, 4), offset=(0, 1.3, 0))
    ball = g.bone("ball", None, (0, BALL_Y, 0))
    h = 2 * BALL_R / BALL_LAYERS
    for i in range(BALL_LAYERS):
        y0 = BALL_Y - BALL_R + i * h
        ym = y0 + h / 2 - BALL_Y
        r = math.sqrt(max(1.0, BALL_R * BALL_R - ym * ym))
        w, d = 2 * r * 0.94, 2 * r * 0.6
        under = "shag_dk" if i < 3 else "shag"
        bx(g, ball, (-w / 2, y0, -d / 2), (w, h + 0.3, d), F(under, "shag", "shag_dk"), dens=1)
        bx(g, ball, (-d / 2, y0 + 0.15, -w / 2), (d, h + 0.3, w), F(under, "shag", "shag_dk"), dens=1)
    rnd = __import__("random").Random(4421)
    for k in range(26):
        ang = math.radians(k * 137.5)
        yy = BALL_Y + (rnd.random() * 1.6 - 0.8) * BALL_R * 0.8
        r = math.sqrt(max(1.0, BALL_R * BALL_R - (yy - BALL_Y) ** 2)) * 0.9
        cx, cz = math.cos(ang) * r, math.sin(ang) * r
        if cz < -r * 0.6 and abs(yy - BALL_Y) < 6:
            continue
        t = rnd.uniform(2.2, 3.6)
        name = f"tuft{k}"
        g.bone(name, ball, (cx, yy, cz), (rnd.uniform(-20, 20), -math.degrees(ang) + 90, rnd.uniform(-20, 20)))
        bx(g, name, (cx - t / 2, yy - t / 2, cz - t / 2), (t, t, t + 2.4), F("shag", "shag", "shag_dk"), dens=1)
    front = -BALL_R * 0.94 * 0.98
    for sx in (-1, 1):
        o, s = (2.2, BALL_Y + 1.2, front - 0.6), (2.2, 2.4, 0.8)
        bx(g, ball, o if sx > 0 else mirror(o, s), s, solid("ink"))
        o, s = (2.5, BALL_Y + 2.6, front - 0.7), (0.8, 0.8, 0.2)
        bx(g, ball, o if sx < 0 else mirror(o, s), s, solid("shine", skip=("south",)))
    bx(g, ball, (-1.5, BALL_Y - 1.4, front - 0.9), (3.0, 2.0, 1.1), {**solid("nose"), "north": a.fixed("nose", 0, 0, 6.0, 4.0)})
    return g


def walk_bones():
    bones = {
        "root": {"rotation": ["-36 * v.rear + 6 * v.charge - 5 * v.air", "0", "0"],
                 "position": ["0", "math.abs(math.cos(v.g)) * 0.8 * v.move * (1 - v.air) - 0.6 * v.charge", "0"]},
        "neck": {"rotation": ["math.sin(q.life_time * 70) * 2.5 * (1 - v.move) + math.sin(v.g * 2) * 5 * v.move"
                              " + 34 * v.toss + 30 * v.charge - 20 * v.rear + 10 * v.air",
                              "math.sin(q.life_time * 40) * 4 * (1 - v.move)", "0"]},
        "head": {"rotation": ["22 * v.toss + 22 * v.charge - 8 * v.rear", "0", "0"]},
        "tail": {"rotation": ["math.sin(q.life_time * 300) * 6 + 30 * v.move + 18 * v.rear",
                              "math.sin(q.life_time * 520) * 10 * (1 - v.move)", "0"]},
    }
    for tag, k0, sx in (("l", 0, 1), ("r", 130, -1)):
        bones[f"ear_{tag}"] = {"rotation": ["0", "0", f"{-sx} * (math.max(0, math.sin(q.life_time * 43 + {k0}) - 0.95) * 600"
                                                     f" + math.sin(q.life_time * 80 + {k0}) * 4 + 20 * v.move)"]}
    for name, sx, z, hind, ph in WALK_LEGS:
        swing = f"math.cos(v.g + {ph}) * 32 * v.move * (1 - v.air)"
        lift = f"math.max(0, math.sin(v.g + {ph}))"
        if hind:
            up = f"{swing} + 36 * v.rear + 34 * v.air"
            kn = f"-{lift} * 40 * v.move * (1 - v.air) - 30 * v.rear - 50 * v.air"
        else:
            up = f"{swing} - 50 * v.rear + math.sin(q.life_time * 520 + {ph}) * 18 * v.rear - 38 * v.air"
            kn = f"{lift} * 50 * v.move * (1 - v.air) + 75 * v.rear + 70 * v.air"
        bones[name] = {"rotation": [up, "0", "0"]}
        bones[f"{name}_k"] = {"rotation": [kn, "0", "0"]}
    return bones


WALK_PRE = [
    "v.grow = q.property('truepiece:grow');",
    "v.act = q.property('truepiece:act');",
    "v.rear = math.lerp(v.rear ?? 0, v.act == 1 ? 1 : 0, math.min(1, q.delta_time * 9));",
    "v.toss = math.lerp(v.toss ?? 0, v.act == 2 ? 1 : 0, math.min(1, q.delta_time * 14));",
    "v.charge = math.lerp(v.charge ?? 0, v.act == 3 ? 1 : 0, math.min(1, q.delta_time * 9));",
    "v.move = math.lerp(v.move ?? 0, math.clamp(q.modified_move_speed * 2.4, 0, 1), math.min(1, q.delta_time * 6));",
    "v.air = math.lerp(v.air ?? 0, q.is_on_ground ? 0 : 1, math.min(1, q.delta_time * 10));",
    "v.g = q.modified_distance_moved * 24;",
]
BALL_BONES = {"ball": {"scale": ["1 + math.sin(q.life_time * 420) * 0.035", "1 - math.sin(q.life_time * 420) * 0.035",
                                 "1 + math.sin(q.life_time * 420) * 0.035"]}}


def walk_files():
    a = reindeer_atlas()
    wjson(RP / "models" / "entity" / "reindeer.geo.json", reindeer_geo(a).json(), compact=True)
    wjson(RP / "models" / "entity" / "furball.geo.json", furball_geo(a).json(), compact=True)
    save(a.img, RP / "textures" / "entity" / "truepiece" / "reindeer.png")
    wjson(RP / "entity" / "reindeer.entity.json", {"format_version": "1.10.0", "minecraft:client_entity": {"description": {
        "identifier": "truepiece:reindeer",
        "materials": {"default": "entity_alphatest"},
        "textures": {"default": "textures/entity/truepiece/reindeer"},
        "geometry": {"default": "geometry.truepiece.reindeer"},
        "animations": {"move": "animation.truepiece.reindeer.move"},
        "scripts": {"pre_animation": WALK_PRE, "scale": "v.grow", "animate": ["move"]},
        "render_controllers": ["controller.render.truepiece.default"],
        "enable_attachables": False}}})
    wjson(RP / "entity" / "furball.entity.json", {"format_version": "1.10.0", "minecraft:client_entity": {"description": {
        "identifier": "truepiece:furball",
        "materials": {"default": "entity_alphatest"},
        "textures": {"default": "textures/entity/truepiece/reindeer"},
        "geometry": {"default": "geometry.truepiece.furball"},
        "animations": {"wobble": "animation.truepiece.furball.wobble"},
        "scripts": {"scale": "q.property('truepiece:size')", "animate": ["wobble"]},
        "render_controllers": ["controller.render.truepiece.default"]}}})
    immune = ["fall", "suffocation", "fly_into_wall", "drowning", "in_wall", "magma", "freezing", "campfire",
              "soul_campfire", "stalactite", "stalagmite"]
    wjson(BP / "entities" / "reindeer.json", {"format_version": ENTITY_FORMAT, "minecraft:entity": {
        "description": {"identifier": "truepiece:reindeer", "is_spawnable": False, "is_summonable": True,
                        "properties": {"truepiece:grow": {"type": "float", "range": [0.0, 1.0], "default": 1.0,
                                                          "client_sync": True},
                                       "truepiece:act": {"type": "int", "range": [0, 3], "default": 0, "client_sync": True}}},
        "component_groups": {"truepiece:gone": {"minecraft:instant_despawn": {}}},
        "events": {"truepiece:vanish": {"add": {"component_groups": ["truepiece:gone"]}}},
        "components": {
            "minecraft:type_family": {"family": ["truepiece_mount", "truepiece_reindeer"]},
            "minecraft:collision_box": {"width": 1.2, "height": 1.7},
            "minecraft:health": {"value": 400, "max": 400},
            "minecraft:physics": {},
            "minecraft:jump.static": {},
            "minecraft:is_tamed": {},
            "minecraft:knockback_resistance": {"value": 0.8},
            "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": True},
            "minecraft:breathable": {"total_supply": 15, "suffocate_time": 0, "breathes_air": True, "breathes_water": True},
            "minecraft:movement": {"value": 0.33},
            "minecraft:movement.basic": {},
            "minecraft:navigation.walk": {"avoid_water": True},
            "minecraft:horse.jump_strength": {"value": 0.8},
            "minecraft:can_power_jump": {},
            "minecraft:input_ground_controlled": {},
            "minecraft:variable_max_auto_step": {"base_value": 1.0625, "controlled_value": 1.5625,
                                                 "jump_prevented_value": 0.5625},
            "minecraft:damage_sensor": {"triggers": [{"cause": c, "deals_damage": "no"} for c in immune]},
            "minecraft:rideable": {
                "seat_count": 1, "crouching_skip_interact": True, "pull_in_entities": False, "family_types": ["player"],
                "interact_text": "", "on_rider_exit_event": "truepiece:vanish",
                "seats": {"position": SEAT, "third_person_camera_radius": 5.5, "camera_relax_distance_smoothing": 4.0}},
            "minecraft:behavior.player_ride_tamed": {"priority": 0},
        }}})
    wjson(BP / "entities" / "furball.json", {"format_version": ENTITY_FORMAT, "minecraft:entity": {
        "description": {"identifier": "truepiece:furball", "is_spawnable": False, "is_summonable": True,
                        "properties": {"truepiece:size": {"type": "float", "range": [0.25, 8.0], "default": 1.0,
                                                          "client_sync": True}}},
        "components": {
            "minecraft:type_family": {"family": ["truepiece_fx", "inanimate"]},
            "minecraft:collision_box": {"width": 0.25, "height": 0.25},
            "minecraft:physics": {"has_gravity": False, "has_collision": False},
            "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": False},
            "minecraft:damage_sensor": {"triggers": [{"deals_damage": "no"}]},
            "minecraft:health": {"value": 1, "max": 1},
            "minecraft:fire_immune": {},
            "minecraft:knockback_resistance": {"value": 1.0},
            "minecraft:breathable": {"breathes_air": True, "breathes_water": True, "suffocate_time": 0},
        }}})
    return {"animation.truepiece.reindeer.move": {"loop": True, "bones": walk_bones()},
            "animation.truepiece.furball.wobble": {"loop": True, "bones": BALL_BONES}}


def main():
    anims = heavy_files()
    anims.update(walk_files())
    wjson(RP / "animations" / "hito.animation.json", {"format_version": "1.10.0", "animations": anims})
    print("hito models written")


if __name__ == "__main__":
    main()
