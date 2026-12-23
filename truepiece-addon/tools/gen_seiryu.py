#!/usr/bin/env python3
import math

from PIL import Image

from tp_kit import (BP, RP, ENTITY_FORMAT, FACES6, Atlas, Geo, blend, bx, clamp01, fixed_flip, flip_x, jitter, mirror, mix,
                    paint_fur, paint_plates, paint_solid, put, r2, save, shade, smooth, solid, turned, wjson)

T = Image.Transpose

AZURE = (58, 132, 204)
AZURE_LIGHT = (150, 212, 246)
AZURE_DARK = (22, 62, 118)
BACK = (38, 96, 166)
BACK_LIGHT = (96, 160, 222)
RIM = (16, 44, 92)
BELLY = (240, 222, 168)
BELLY_LINE = (176, 146, 92)
MANE = (246, 242, 230)
MANE_LIGHT = (255, 254, 248)
MANE_DARK = (200, 192, 176)
HORN = (214, 170, 92)
HORN_TIP = (250, 234, 184)
HORN_LINE = (168, 122, 58)
HORN_RING = (128, 88, 42)
CLAW = (234, 230, 214)
TEETH = (250, 250, 244)
MOUTH = (110, 26, 38)
TONGUE = (192, 70, 90)
DARK = (16, 30, 58)
SPINE = (24, 54, 108)
SPINE_TIP = (88, 156, 220)
FIN = (104, 182, 232)

DRAGON_SCALE = 1.6
HY = 30
NECK_Z = 20
SEGMENTS = [(24, 22, 24), (26, 25, 27), (28, 28, 30), (28, 30, 31), (28, 29.6, 30.6), (28, 29, 30), (28, 28, 29),
            (27, 26, 27), (26, 23, 24), (25, 20, 21), (24, 17, 18), (22, 14, 15), (20, 11, 12), (18, 8, 9)]
BASE_X = [-4, 2, 4, 2, 0, 0, 0, 0, 0, 0, 1, 1, 2, 2]
LEGS = {0: (2, -1), 1: (2, 1), 2: (7, -1), 3: (7, 1)}
WHISKER_SEGS = 6
WAVE_X = 36
WAVE_Y = 32
COIL_X = [0, 0, 6, 6, 2, -4, -8, -8, -4, 0, 4, 6, 4, 2]
COIL_Y = [0, 0, 10, 12, 12, 8, -10, -14, -14, -10, 6, 10, 10, 6]
OVERLAP = 6
MANE_ROLLS = [-105, -75, -45, -15, 15, 45, 75, 105]
NECK_TUFTS = [(0, 0.15), (0, 0.6), (1, 0.15), (1, 0.6), (2, 0.2)]
NECK_ROLLS = [-40, 0, 40]
TUFT_ROLLS = [-70, -35, 0, 35, 70]
SCALED = ("sc", "bk", "br")
K_DRAGON = DRAGON_SCALE / 0.9375
CROWN = (0, 43.35, 8)
EYE_Y = 1.62 / 0.9375 * 16
HEAD_PIVOT = (0, 24, 0)
LOOK_PITCH = 0.55
LOOK_CLAMP = 70
LOOK_X = f"math.clamp(q.target_x_rotation, -{LOOK_CLAMP}, {LOOK_CLAMP}) * {LOOK_PITCH}"
NECK_FOLLOW = (0.6, 0.25, 0.15)
NEAR = "q.distance_from_camera < 6"
SKIN_SEGS = 2
NEAR_HEAD = [f"mane{k}" for k in range(8)] + ["cheek_l", "cheek_r"]
MANE_PITCH = -18
NMANE_PITCH = 2
ROAR_JAW = 34


def whisker_rot(k, sx):
    return (-8 if k == 0 else -5, sx * (32 if k == 0 else 6), 0)


def ramp(i):
    return min(1.0, 0.3 + i * 0.25)


def amp_x(i):
    return ramp(i) * (8.0 + i * 0.45)


def amp_y(i):
    return ramp(i) * (5.5 + i * 0.35)


def coil_x(i):
    return COIL_X[i]


def coil_y(i):
    return COIL_Y[i]


def bend_k(i):
    return 0.35 + i * 0.02


def paint_fish(base, light, rim, s=8):
    def p(tile, rnd):
        n = tile.size[0]
        px = tile.load()
        for x in range(n):
            for y in range(n):
                px[x, y] = shade(base, 0.6) + (255,)
        rx, ry = s * 0.8, s * 0.64
        for col in range(n // s + 1, -2, -1):
            cu = col * s
            off = s // 2 if col % 2 else 0
            for row in range(-1, n // s + 2):
                cv = row * s + off
                tone = rnd.uniform(-0.07, 0.07)
                for du in range(-int(rx) - 1, int(rx) + 2):
                    for dv in range(-int(ry) - 1, int(ry) + 2):
                        x, y = cu + du, cv + dv
                        if not (0 <= x < n and 0 <= y < n):
                            continue
                        e = (du / rx) ** 2 + (dv / ry) ** 2
                        if e > 1:
                            continue
                        t = du / rx
                        c = mix(shade(base, 0.72), mix(base, light, 0.45), clamp01(t + 0.35) ** 0.9)
                        if e > 0.68 and t > 0.15:
                            c = mix(c, rim, min(1.0, (e - 0.68) * 3.0))
                        elif 0.0 < t < 0.55 and dv < -ry * 0.2 and e < 0.5:
                            c = mix(c, light, 0.35)
                        px[x, y] = shade(c, 1 + tone) + (255,)
    return p


def paint_ridges(base, light, line):
    def p(tile, rnd):
        n = tile.size[0]
        px = tile.load()
        rows = [rnd.random() for _ in range(n)]
        for y in range(n):
            k = 0.25 + 0.5 * (0.5 + 0.5 * math.sin(y * 0.8 + rows[y] * 2))
            for x in range(n):
                c = mix(base, light, k * 0.8)
                if rows[y] < 0.16:
                    c = mix(c, line, 0.55)
                px[x, y] = jitter(c + (255,), rnd, 0.025)
    return p


def paint_fin(tile, rnd):
    n = tile.size[0]
    px = tile.load()
    for x in range(n):
        rib = x % 6 < 2
        for y in range(n):
            c = mix(AZURE_LIGHT, FIN, y / n)
            if rib:
                c = mix(c, AZURE_DARK, 0.5)
            px[x, y] = jitter(c + (255,), rnd, 0.04)


def paint_eye(tile, rnd):
    px = tile.load()
    n = tile.size[0]
    for x in range(n):
        for y in range(n):
            px[x, y] = MOUTH + (255,)
    w, h = 16, 10
    for x in range(w):
        for y in range(h):
            u = (x + 0.5) / w * 2 - 1
            v = (y + 0.5) / h * 2 - 1
            r = u * u + (v / (1 - 0.35 * u * u)) ** 2 if abs(u) < 1 else 9
            if r > 1:
                px[x, y] = shade(AZURE_DARK, 0.8) + (255,)
                continue
            c = mix((255, 226, 92), (236, 128, 26), (v + 1) / 2)
            if r > 0.72:
                c = (150, 28, 30)
            if abs(u - 0.05) < 0.16 and abs(v) < 0.85:
                c = (12, 8, 10)
            if -0.55 < u < -0.3 and -0.6 < v < -0.25:
                c = (255, 250, 220)
            px[x, y] = c + (255,)


def scaled(a, name, base, light, rim, s=8):
    a.swatch(f"{name}_e", paint_fish(base, light, rim, s))
    a.swatch(f"{name}_w", turned(paint_fish(base, light, rim, s), T.FLIP_LEFT_RIGHT))
    a.swatch(f"{name}_up", turned(paint_fish(base, light, rim, s), T.ROTATE_90))
    a.swatch(f"{name}_dn", turned(paint_fish(base, light, rim, s), T.ROTATE_270))


def common_swatches(a, band):
    a.swatch("belly", paint_plates(BELLY, BELLY_LINE, band))
    a.swatch("belly_v", turned(paint_plates(BELLY, BELLY_LINE, band), T.TRANSPOSE))
    a.swatch("mane", paint_fur(MANE, MANE_LIGHT, MANE_DARK))
    a.swatch("mane_h", turned(paint_fur(MANE, MANE_LIGHT, MANE_DARK), T.TRANSPOSE))
    a.swatch("horn_h", paint_ridges(HORN, HORN_TIP, HORN_LINE))
    a.swatch("horn_v", turned(paint_ridges(HORN, HORN_TIP, HORN_LINE), T.TRANSPOSE))
    a.swatch("ring", paint_solid(HORN_RING, 0.08))
    a.swatch("claw", turned(paint_ridges(CLAW, (252, 252, 246), (190, 184, 168)), T.TRANSPOSE))
    a.swatch("teeth", paint_solid(TEETH, 0.03))
    a.swatch("spine", paint_solid(SPINE, 0.07))
    a.swatch("spine_tip", paint_solid(SPINE_TIP, 0.07))


def dragon_atlas():
    a = Atlas(512, 64, 4101)
    scaled(a, "sc", AZURE, AZURE_LIGHT, RIM)
    scaled(a, "bk", BACK, BACK_LIGHT, shade(RIM, 0.8))
    scaled(a, "br", shade(BACK, 0.82), AZURE, shade(RIM, 0.7), 6)
    common_swatches(a, 12)
    a.swatch("mouth", paint_solid(MOUTH, 0.08))
    a.swatch("tongue", paint_solid(TONGUE, 0.07))
    a.swatch("eye", paint_eye)
    a.swatch("dark", paint_solid(DARK, 0.06))
    a.swatch("fin", paint_fin)
    return a


def pick(fam, view):
    if fam is None:
        return None
    return f"{fam}_{view}" if fam in SCALED else fam


def F(side="sc", top="bk", bottom="belly", north="side", south="side", leg=False):
    e, w = ("dn", "dn") if leg else ("e", "w")
    nf = side if north == "side" else north
    sf = side if south == "side" else south
    return {"east": pick(side, e), "west": pick(side, w), "up": pick(top, "up"), "down": pick(bottom, "up"),
            "north": pick(nf, "dn" if leg else "e"), "south": pick(sf, "dn" if leg else "e")}


MANE_F = {"east": "mane_h", "west": "mane_h", "up": "mane", "down": "mane", "north": "mane", "south": "mane"}
HORN_F = {"east": "horn_h", "west": "horn_h", "up": "horn_v", "down": "horn_v", "north": "horn_v", "south": "horn_v"}
BELLY_F = {"east": "belly_v", "west": "belly_v", "north": "belly_v", "south": "belly_v", "down": "belly", "up": None}


def build_head(g, a):
    h = "skull"
    bx(g, h, (-15, 12, -4), (30, 32, 28), F("sc", "bk", "belly"))
    bx(g, h, (-12, 44, -2), (24, 3, 22), F("bk", "bk", None))
    bx(g, h, (-13, 9, 0), (26, 3, 22), BELLY_F)
    bx(g, h, (-12, 22, -24), (24, 16, 20), F("sc", "bk", "mouth", None, None))
    bx(g, h, (-10, 22, -40), (20, 14, 16), F("sc", "bk", "mouth", None, None))
    bx(g, h, (-11, 23, -46), (22, 15, 6), F("sc", "bk", "mouth", "side", None))
    bx(g, h, (-3.5, 36, -40), (7, 3, 18), F("br", "br", None, "br", None))
    bx(g, h, (-4.5, 38, -22), (9, 3.5, 20), F("br", "br", None, "br", None))
    g.box(h, (-9, 12, -4.3), (18, 10, 0.3), "mouth", only=("north",))
    ex, ey = a.slots["eye"]
    for sx in (-1, 1):
        side = "east" if sx > 0 else "west"
        bx(g, h, (15 if sx > 0 else -17, 12, -2), (2, 18, 20), F("sc", "bk", "belly", "side", None))
        g.box(h, (sx * 6 - 2.5, 30, -46.15), (5, 3.5, 0.15), "dark", only=("north",))
        bx(g, h, (sx * 6 - 3.5, 34, -47), (7, 4.5, 7.5), F("bk", "bk", "sc", "side", None))
        bx(g, h, (9 if sx > 0 else -18, 38, -8), (9, 5.5, 14), F("br", "br", "br", "br", None))
        bx(g, h, (4 if sx > 0 else -10, 37, -10), (6, 4, 8), F("br", "br", "br", "br", None))
        uv = {"uv": [ex, ey], "uv_size": [16, 10]} if sx > 0 else {"uv": [ex + 16, ey], "uv_size": [-16, 10]}
        g.box(h, (15.0 if sx > 0 else -15.5, 30, -3), (0.5, 7.5, 12), None, {side: uv}, only=(side,))
        bx(g, h, (15 if sx > 0 else -17, 30, 10), (2, 15, 16), solid("fin"), rotation=(0, sx * 22, 0), pivot=(sx * 16, 37, 10))
        bx(g, h, (15 if sx > 0 else -17, 18, 12), (2, 10, 12), solid("fin"), rotation=(0, sx * 32, 0), pivot=(sx * 16, 23, 12))
        for k in range(7):
            g.box(h, (sx * 8.7 - 1, 19, -41 + k * 5), (2, 3, 2), "teeth", {"up": None})
        g.box(h, (sx * 9.5 - 1.3, 14.5, -44), (2.6, 7.5, 2.6), "teeth", {"up": None})
        g.box(h, (sx * 3 - 1, 19.5, -42), (2, 2.5, 2), "teeth", {"up": None})
        build_horn(g, sx)
        build_whisker(g, sx)
        build_cheek(g, sx)
    build_mane(g)
    build_jaw(g)


def build_jaw(g):
    j = "jaw"
    g.bone(j, "skull", (0, 20, -4))
    bx(g, j, (-10, 12, -30), (20, 9, 26), F("sc", "mouth", "belly", None, "sc"))
    bx(g, j, (-8, 12, -43), (16, 8.5, 13), F("sc", "mouth", "belly", "side", None))
    g.box(j, (-5.5, 21, -38), (11, 0.6, 30), "tongue", only=("up",))
    for sx in (-1, 1):
        for k in range(7):
            g.box(j, (sx * 8 - 1, 21, -40 + k * 5), (2, 3, 2), "teeth", {"down": None})
        g.box(j, (sx * 5.5 - 1.2, 20.5, -42), (2.4, 5.5, 2.4), "teeth", {"down": None})
        bx(g, j, (7 if sx > 0 else -12, 7, -24), (5, 5, 16), MANE_F)
    g.bone("beard", j, (0, 12, -34))
    bx(g, "beard", (-6, 4, -38), (12, 8, 12), MANE_F)
    bx(g, "beard", (-4.5, -3, -36), (9, 7, 8), MANE_F)
    bx(g, "beard", (-2.5, -8, -34), (5, 5, 5), MANE_F)


def build_horn(g, sx):
    x, y, z = sx * 8.0, 44.5, 8.0
    thick = [7.4, 6.6, 5.8, 5.0, 4.2, 3.4, 2.6, 1.9, 1.3]
    angles = [64, 54, 44, 35, 28, 22, 18, 17, 20]
    seg = 7.0
    for k, (t, ang) in enumerate(zip(thick, angles)):
        rad = math.radians(ang)
        cx, cy, cz = x + sx * 0.45, y + math.sin(rad) * seg / 2, z + math.cos(rad) * seg / 2
        bx(g, "skull", (cx - t / 2, cy - t / 2, cz - seg / 2 - 0.6), (t, t, seg + 1.2), HORN_F,
           rotation=(ang, 0, 0), pivot=(cx, cy, cz))
        if k in (1, 3, 5):
            bx(g, "skull", (cx - t / 2 - 0.35, cy - t / 2 - 0.35, cz - seg / 2 - 0.1), (t + 0.7, t + 0.7, 1.3), solid("ring"),
               rotation=(ang, 0, 0), pivot=(cx, cy, cz))
        if k == 2:
            bx(g, "skull", (cx - 1.4, cy, cz - 1.4), (2.8, 9, 2.8), HORN_F, rotation=(-18, 0, 0), pivot=(cx, cy, cz))
        x, y, z = x + sx * 0.9, y + math.sin(rad) * seg, z + math.cos(rad) * seg


def build_whisker(g, sx):
    parent = "skull"
    tag = "l" if sx > 0 else "r"
    px, py, pz = sx * 11.5, 31.0, -42.0
    for k in range(WHISKER_SEGS):
        name = f"whisker_{tag}{k}"
        g.bone(name, parent, (px, py, pz), whisker_rot(k, sx))
        t = 2.4 - k * 0.26
        bx(g, name, (px - t / 2, py - t / 2, pz), (t, t, 13), MANE_F)
        parent, pz = name, pz + 12.5


def build_cheek(g, sx):
    tag = "l" if sx > 0 else "r"
    x = sx * 17
    g.bone(f"cheek_{tag}", "skull", (x, 20, 4), (8, sx * 30, 0))
    bx(g, f"cheek_{tag}", (x - 2.5, 16, 4), (5, 8, 18), MANE_F)
    g.bone(f"cheek_{tag}t", f"cheek_{tag}", (x, 20, 21), (0, sx * 14, 0))
    bx(g, f"cheek_{tag}t", (x - 1.8, 17, 20), (3.6, 6, 14), MANE_F)


def build_mane(g):
    cy, cz, r = 30, 16, 12.5
    for k, roll in enumerate(MANE_ROLLS):
        name = f"mane{k}"
        w = 11 if abs(roll) < 60 else 9
        g.bone(name, "skull", (0, cy, cz), (MANE_PITCH, 0, roll))
        bx(g, name, (-w / 2, cy + r - 2.5, cz), (w, 5, 22), MANE_F)
        g.bone(name + "t", name, (0, cy + r, cz + 20), (-10, 0, 0))
        bx(g, name + "t", (-w * 0.36, cy + r - 2, cz + 18), (w * 0.72, 4, 18), MANE_F)


def build_body(g):
    zs = [NECK_Z]
    parent = "neck"
    for i, (ln, w, h) in enumerate(SEGMENTS):
        name, z0 = f"b{i}", zs[-1]
        g.bone(name, parent, (0, HY, z0), (BASE_X[i], 0, 0))
        sk = g.bone(f"s{i}", name, (0, HY, z0)) if i < SKIN_SEGS else name
        bx(g, sk, (-w / 2, HY - h / 2, z0 - OVERLAP), (w, h, ln + OVERLAP), F("sc", "bk", None))
        cw = w * 0.72
        bx(g, sk, (-cw / 2, HY + h / 2 - 0.5, z0 - OVERLAP + 1), (cw, 3, ln + OVERLAP - 2), F("bk", "bk", None))
        bx(g, sk, (-w / 2 - 0.4, HY - h / 2 - 0.6, z0 - OVERLAP + 0.4), (w + 0.8, h * 0.34, ln + OVERLAP - 0.8), BELLY_F)
        if 3 <= i <= 12:
            s = w / 28
            sy = HY + h / 2 + 2
            bx(g, sk, (-1.8 * s, sy, z0 + ln * 0.2), (3.6 * s, 5 * s, ln * 0.5), solid("spine", ("down",)))
            bx(g, sk, (-1.3 * s, sy + 5 * s, z0 + ln * 0.32), (2.6 * s, 4 * s, ln * 0.32), solid("spine", ("down",)))
            bx(g, sk, (-0.8 * s, sy + 9 * s, z0 + ln * 0.45), (1.6 * s, 3.2 * s, ln * 0.16), solid("spine_tip", ("down",)))
        zs.append(z0 + ln)
        parent = name
    for j, (seg, f) in enumerate(NECK_TUFTS):
        ln, w, h = SEGMENTS[seg]
        zt = zs[seg] + ln * f
        for q, roll in enumerate(NECK_ROLLS):
            name = f"nmane{j}_{q}"
            tw = w * (0.45 if roll == 0 else 0.32) * (0.92 if j % 2 else 1)
            r = h / 2 + 1.5
            g.bone(name, f"s{seg}" if seg < SKIN_SEGS else f"b{seg}", (0, HY, zt), (NMANE_PITCH, 0, roll))
            bx(g, name, (-tw / 2, HY + r - 2, zt), (tw, 4.5, ln * 0.75), MANE_F)
            bx(g, name, (-tw * 0.32, HY + r - 1.6, zt + ln * 0.7), (tw * 0.64, 3.4, ln * 0.5), MANE_F)
    last = len(SEGMENTS) - 1
    zt = zs[-1] - 3
    for k, roll in enumerate(TUFT_ROLLS):
        name = f"tuft{k}"
        g.bone(name, f"b{last}", (0, HY, zt), (10, 0, roll))
        bx(g, name, (-4.2, HY + 1.5, zt), (8.4, 3.6, 18), MANE_F)
        g.bone(name + "t", name, (0, HY + 3.3, zt + 17), (-8, 0, 0))
        bx(g, name + "t", (-2.8, HY + 1.9, zt + 16), (5.6, 2.8, 15), MANE_F)
    for leg, (seg, side) in LEGS.items():
        ln, w, h = SEGMENTS[seg]
        build_leg(g, leg, f"b{seg}", side, w, h, zs[seg] + ln * 0.45)
    return zs


def build_leg(g, i, seg, side, w, h, z):
    px, py = side * (w / 2 - 3.5), HY - h / 2 + 6
    name = f"leg{i}"
    knee = name + "k"
    g.bone(name, seg, (px, py, z), (60, 0, side * -10))
    bx(g, name, (px - 4.5, py - 17, z - 4.5), (9, 18, 9), F("sc", "bk", None, leg=True))
    bx(g, name, (px - 3, py - 17, z + 3), (6, 6, 9), MANE_F)
    g.bone(knee, name, (px, py - 15.5, z), (-55, 0, 0))
    bx(g, knee, (px - 3.5, py - 28, z - 3.5), (7, 13.5, 7), F("sc", None, None, leg=True))
    bx(g, knee, (px - 4.5, py - 31.5, z - 7), (9, 4, 11), F("sc", "bk", "belly"))
    for c in range(3):
        cx = px - 3.4 + c * 3.4
        bx(g, knee, (cx - 0.8, py - 32, z - 10.5), (1.6, 2.2, 4), solid("claw"))
        bx(g, knee, (cx - 0.55, py - 32.6, z - 12.6), (1.1, 1.6, 2.4), solid("claw"), rotation=(35, 0, 0),
           pivot=(cx, py - 31.4, z - 10.5))
    bx(g, knee, (px - 0.7, py - 30, z + 3.2), (1.4, 1.6, 3), solid("claw"))


def dragon_limbs(g):
    bx(g, "body", (-4.4, 11.6, -2.4), (8.8, 12.8, 4.8), F("sc", "bk", "belly"))
    for arm, x0, px in (("rightArm", -8.4, -5), ("leftArm", 3.6, 5)):
        g.bone(arm, None, (px, 22, 0))
        bx(g, arm, (x0, 11.6, -2.4), (4.8, 12.8, 4.8), F("sc", "bk", "belly", leg=True))
        bx(g, arm, (x0 - 0.3, 11.2, -2.7), (5.4, 2.4, 5.4), MANE_F)
        for c in range(3):
            cx = x0 + 0.9 + c * 1.5
            bx(g, arm, (cx - 0.45, 8.5, -2.6), (0.9, 2.9, 0.9), solid("claw"), rotation=(-28, 0, 0), pivot=(cx, 11.2, -2.15))
        tx = x0 + (4.5 if px < 0 else 0.3)
        bx(g, arm, (tx - 0.45, 9.0, -0.45), (0.9, 2.5, 0.9), solid("claw"), rotation=(0, 0, 20 if px < 0 else -20),
           pivot=(tx, 11.2, 0))
    for leg, origin, size, px in (("rightLeg", (-4.3, -0.45, -2.4), (4.8, 12.9, 4.8), -1.9),
                                  ("leftLeg", (-0.4, -0.35, -2.3), (4.7, 12.7, 4.6), 1.9)):
        g.bone(leg, None, (px, 12, 0))
        bx(g, leg, origin, size, F("sc", "bk", "belly", leg=True))


def to_model(p):
    return tuple((p[i] - CROWN[i]) * K_DRAGON + (EYE_Y if i == 1 else 0) for i in range(3))


def to_old(p):
    return tuple((p[i] - (EYE_Y if i == 1 else 0)) / K_DRAGON + CROWN[i] for i in range(3))


def remapped(g, pinned):
    out = []
    for b in g.json()["minecraft:geometry"][0]["bones"]:
        nb = dict(b, pivot=list(HEAD_PIVOT) if b["name"] in pinned else [r2(v) for v in to_model(b["pivot"])])
        cubes = []
        for c in b.get("cubes", []):
            nc = dict(c, origin=[r2(v) for v in to_model(c["origin"])], size=[r2(v * K_DRAGON) for v in c["size"]])
            if "pivot" in c:
                nc["pivot"] = [r2(v) for v in to_model(c["pivot"])]
            if "inflate" in c:
                nc["inflate"] = r2(c["inflate"] * K_DRAGON)
            cubes.append(nc)
        if cubes:
            nb["cubes"] = cubes
        out.append(nb)
    return out


def merged(bones, g):
    by = {b["name"]: b for b in bones}
    for b in g.json()["minecraft:geometry"][0]["bones"]:
        if b["name"] in by:
            by[b["name"]].setdefault("cubes", []).extend(b.get("cubes", []))
        else:
            bones.append(b)
    return bones


class Built:
    def __init__(self, ident, atlas, bones, bounds, offset):
        self.data = {"format_version": "1.16.0", "minecraft:geometry": [{
            "description": {"identifier": ident, "texture_width": atlas.size, "texture_height": atlas.size,
                            "visible_bounds_width": bounds[0], "visible_bounds_height": bounds[1],
                            "visible_bounds_offset": list(offset)},
            "bones": bones}]}

    def json(self):
        return self.data


def dragon_head(a):
    ident = "geometry.truepiece.dragon_head"
    g = Geo(ident, a)
    g.bone("head", None, to_old(HEAD_PIVOT))
    g.bone("skull", "head", to_old(HEAD_PIVOT))
    build_head(g, a)
    core = Geo(ident, a)
    core.bone("head", None, HEAD_PIVOT)
    bx(core, "head", (-4.6, 23.4, -4.6), (9.2, 9.2, 9.2), F("sc", "bk", "belly"))
    return Built(ident, a, merged(remapped(g, ("head", "skull")), core), (24, 20), (0, 0.5, 0))


def dragon_body(a):
    ident = "geometry.truepiece.dragon_body"
    g = Geo(ident, a)
    g.bone("body", None, to_old(HEAD_PIVOT))
    g.bone("neck", "body", to_old(HEAD_PIVOT))
    build_body(g)
    limbs = Geo(ident, a)
    limbs.bone("body", None, HEAD_PIVOT)
    dragon_limbs(limbs)
    return Built(ident, a, merged(remapped(g, ("body", "neck")), limbs), (80, 40), (0, 0, 0))


FREQ = {"lat": 0.8, "leg": 1.3, "whisker": 1.6, "sway": 1.1, "jaw": 0.9, "mane": 1.4}


def head_rotations(roar=False):
    jaw = (f"{ROAR_JAW} * v.open + math.sin(q.life_time * 2400) * 1.5" if roar
           else f"math.sin(v.ph * {FREQ['jaw']}) * 1.5")
    out = {"skull": [f"{LOOK_X} - q.target_x_rotation", "0", "0"],
           "jaw": [jaw, "0", "0"],
           "beard": [f"math.sin(v.ph * 1.2) * 6{f' - {ROAR_JAW * 0.3:g} * v.open' if roar else ''}",
                     "math.sin(v.ph * 0.9 + 40) * 4", "0"]}
    for tag, k0, sx in (("l", 0, 1), ("r", 90, -1)):
        for k in range(WHISKER_SEGS):
            amp = 4 + k * 1.2
            back = f" - v.fast * {sx * 14}" if k == 0 else ""
            out[f"whisker_{tag}{k}"] = [f"math.sin(v.ph * {FREQ['whisker']} - {k * 40 + k0}) * {amp:.1f}",
                                        f"math.sin(v.ph * {FREQ['sway']} - {k * 30 + k0}) * {amp:.1f}{back}", "0"]
        out[f"cheek_{tag}"] = [f"math.sin(v.ph * {FREQ['mane']} + {k0}) * 4", f"math.sin(v.ph * 0.9 + {k0}) * 5", "0"]
        out[f"cheek_{tag}t"] = [f"math.sin(v.ph * {FREQ['mane']} + {k0 - 60}) * 8", f"math.sin(v.ph * 1.1 + {k0 - 40}) * 7", "0"]
    for k in range(len(MANE_ROLLS)):
        out[f"mane{k}"] = [f"math.sin(v.ph * {FREQ['mane']} - {k * 45}) * 4 - v.fast * 10", "0",
                           f"math.sin(v.ph * 0.9 - {k * 35}) * 3"]
        out[f"mane{k}t"] = [f"math.sin(v.ph * {FREQ['mane']} - {k * 45 + 60}) * 9", f"math.sin(v.ph * 1.1 - {k * 30}) * 5", "0"]
    return out


def wave_x(i):
    return f"math.sin(v.ph - {i * WAVE_X}) * {ramp(i) * (13 + i * 0.6):.2f}"


def wave_y(i):
    return f"math.sin(v.ph * {FREQ['lat']} - {i * WAVE_Y} + 60) * {ramp(i) * (10 + i * 0.6):.2f}"


def body_rotations():
    out = {"neck": [LOOK_X, "q.target_y_rotation", "0"]}
    for i in range(len(SEGMENTS)):
        prev = LOOK_X if i == 0 else f"v.f{i - 1}"
        follow = f" - q.target_y_rotation * {NECK_FOLLOW[i]}" if i < len(NECK_FOLLOW) else ""
        wx = wave_x(i) if i == 0 else f"{wave_x(i)} - {wave_x(i - 1)}"
        wy = wave_y(i) if i == 0 else f"{wave_y(i)} - {wave_y(i - 1)}"
        out[f"b{i}"] = [f"({wx}) * (1 - v.fast * 0.25) + v.f{i} - {prev} + v.hov * {coil_x(i):.2f}",
                        f"({wy}) * (1.2 - v.fast * 0.5) - v.bend * {bend_k(i):.2f} + v.hov * {coil_y(i):.2f}{follow}", "0"]
    for leg in LEGS:
        ph = leg * 90
        out[f"leg{leg}"] = [f"math.sin(v.ph * {FREQ['leg']} + {ph}) * 12 * (1 - v.fast * 0.6) + v.fast * 35", "0", "0"]
        out[f"leg{leg}k"] = [f"math.sin(v.ph * {FREQ['leg']} + {ph + 50}) * 10 + v.fast * 20", "0", "0"]
    for j in range(len(NECK_TUFTS)):
        for q in range(len(NECK_ROLLS)):
            out[f"nmane{j}_{q}"] = [f"math.sin(v.ph * {FREQ['mane']} - {j * 50 + q * 25}) * 7 - v.fast * 8", "0",
                                    f"math.sin(v.ph * 0.9 - {j * 40 + q * 30}) * 4"]
    for k in range(len(TUFT_ROLLS)):
        out[f"tuft{k}"] = [f"math.sin(v.ph * {FREQ['mane']} - {k * 40}) * 6", f"math.sin(v.ph - {k * 30}) * 5", "0"]
        out[f"tuft{k}t"] = [f"math.sin(v.ph * {FREQ['mane']} - {k * 40 + 70}) * 11", f"math.sin(v.ph * 1.2 - {k * 30 + 50}) * 7", "0"]
    return out


FLY_PRE = [
    "v.spd = math.lerp(v.spd ?? 1, 1 + math.min(q.ground_speed, 24) * 0.06, math.min(1, q.delta_time * 3));",
    "v.ph = math.mod((v.ph ?? 0) + q.delta_time * 180 * v.spd, 7200);",
    "v.fast = math.lerp(v.fast ?? 0, math.clamp((q.ground_speed + math.abs(q.vertical_speed) - 1.5) / 8, 0, 1),"
    " math.min(1, q.delta_time * 2));",
    "v.hov = 1 - v.fast;",
]
ROAR_PRE = FLY_PRE + ["v.open = math.min(1, (v.open ?? 0) + q.delta_time * 7);"]
BODY_PRE = FLY_PRE + [
    "v.yaw = q.body_y_rotation;",
    "v.dy = v.yaw - (v.lyaw ?? v.yaw);",
    "v.dy = v.dy > 180 ? v.dy - 360 : (v.dy < -180 ? v.dy + 360 : v.dy);",
    "v.lyaw = v.yaw;",
    "v.rate = q.delta_time > 0 ? v.dy / q.delta_time : 0;",
    "v.bend = math.lerp(v.bend ?? 0, math.clamp(v.rate * 0.06, -9, 9), math.min(1, q.delta_time * 4));",
    "v.pitch = math.lerp(v.pitch ?? 0, math.clamp(-q.vertical_speed * 2.2, -32, 32), math.min(1, q.delta_time * 3));",
] + [f"v.f{i} = math.lerp(v.f{i} ?? 0, {'v.pitch' if i == 0 else f'v.f{i - 1}'}, math.min(1, q.delta_time * 7));"
     for i in range(len(SEGMENTS))]


def dragon_animations():
    hide = {"scale": 0}
    rot = lambda bones: {b: {"rotation": r} for b, r in bones.items()}
    body = rot(body_rotations())
    body["neck"]["relative_to"] = {"rotation": "entity"}
    return {"animation.truepiece.dragon.head": {"loop": True, "bones": rot(head_rotations())},
            "animation.truepiece.dragon.roar": {"loop": True, "bones": rot(head_rotations(True))},
            "animation.truepiece.dragon.body": {"loop": True, "bones": body},
            "animation.truepiece.dragon.head_fp": {"loop": True, "bones": {"head": hide}},
            "animation.truepiece.dragon.body_fp": {"loop": True, "bones": {"body": hide, "rightLeg": hide, "leftLeg": hide}},
            "animation.truepiece.dragon.head_near": {"loop": True, "bones": {b: hide for b in NEAR_HEAD}},
            "animation.truepiece.dragon.body_near": {"loop": True, "bones": {f"s{i}": hide for i in range(SKIN_SEGS)}},
            "animation.truepiece.dragon.head_ui": {"loop": True, "bones": {"head": hide}},
            "animation.truepiece.dragon.body_ui": {"loop": True, "bones": {b: hide for b in
                                                                           ("body", "rightArm", "leftArm", "rightLeg", "leftLeg")}}}


DRAGON_ITEMS = (("seiryu_dragon_head", "head", "head", FLY_PRE), ("seiryu_dragon_roar", "head", "roar", ROAR_PRE),
                ("seiryu_dragon_body", "body", "body", BODY_PRE))


def dragon_files():
    a = dragon_atlas()
    wjson(RP / "models" / "entity" / "dragon_head.geo.json", dragon_head(a).json(), compact=True)
    wjson(RP / "models" / "entity" / "dragon_body.geo.json", dragon_body(a).json(), compact=True)
    save(a.img, RP / "textures" / "models" / "armor" / "truepiece" / "seiryu_dragon.png")
    wjson(RP / "animations" / "seiryu_dragon.animation.json", {"format_version": "1.10.0", "animations": dragon_animations()})
    for item, part, anim, pre in DRAGON_ITEMS:
        anims = {"fly": f"animation.truepiece.dragon.{anim}", "fp": f"animation.truepiece.dragon.{part}_fp",
                 "ui": f"animation.truepiece.dragon.{part}_ui"}
        anims["near"] = f"animation.truepiece.dragon.{part}_near"
        animate = ["fly", {"fp": "c.is_first_person"}, {"ui": "q.is_in_ui"}, {"near": NEAR}]
        desc = {"identifier": f"truepiece:{item}",
                "materials": {"default": "entity"},
                "textures": {"default": "textures/models/armor/truepiece/seiryu_dragon"},
                "geometry": {"default": f"geometry.truepiece.dragon_{part}"},
                "animations": anims,
                "scripts": {"pre_animation": pre, "animate": animate},
                "render_controllers": ["controller.render.truepiece.default"]}
        wjson(RP / "attachables" / f"{item}.json", {"format_version": "1.10.0", "minecraft:attachable": {"description": desc}})


HY_SCALES = (124, 138, 184)
HY_LIGHT = (176, 188, 226)
HY_RIM = (64, 74, 114)
HY_TAN = (206, 188, 134)
HY_TAN_LIGHT = (232, 218, 172)
HY_TAN_LINE = (140, 118, 76)
HY_PANTS = (74, 62, 166)
HY_PANTS_LIGHT = (106, 94, 202)
HY_PANTS_DARK = (40, 32, 104)
HY_SASH = (64, 152, 142)
HY_SASH_LIGHT = (110, 198, 180)
HY_SASH_DARK = (40, 66, 118)
HY_HAIR = (20, 18, 26)
HY_HAIR_LIGHT = (58, 56, 72)
HY_GOLD = (234, 200, 88)
HY_BLACK = (22, 20, 26)
HY_EYE = (250, 226, 72)
HY_INK = (16, 14, 20)
HORN_GRAD = [(222, 208, 168), (204, 186, 174), (160, 124, 180), (114, 74, 156), (76, 46, 114)]
HORN_KEYS = [0.0, 0.42, 0.56, 0.74, 1.0]
SKULL = ((-4.75, 23.4, -4.75), (9.5, 9.5, 9.5))
BIG_HORN = [(2.6, 2.4, (-4, 0, 96)), (2.5, 2.2, (0, 0, -12)), (2.35, 2.0, (0, 0, -22)), (2.2, 2.0, (0, 0, -24)),
            (2.0, 2.4, (-4, 0, -22)), (1.8, 2.8, (-2, 0, -14)), (1.55, 2.6, (0, 0, -10)), (1.3, 2.2, (0, 0, -10)),
            (1.0, 1.8, (0, 0, -10))]
MID_HORN = [(1.8, 1.6, (-6, 0, 44)), (1.55, 1.5, (0, 0, -8)), (1.25, 1.4, (0, 0, -10)), (0.85, 1.1, (0, 0, -10))]
TOP_HORN = [(2.1, 2.4, (-8, 0, 9)), (1.9, 2.4, (0, 0, -1)), (1.7, 2.4, (0, 0, -2)), (1.5, 2.2, (4, 0, -2)),
            (1.25, 2.0, (4, 0, 0)), (0.9, 1.6, (4, 0, 3))]
HORNS = [("horn_", (4.5, 29.25, 0.25), BIG_HORN, 0.58), ("hornb_", (3.5, 32.4, 1.0), MID_HORN, 0.4),
         ("hornc_", (1.3, 32.6, -1.25), TOP_HORN, 0.5)]
WHISKER = [(26, -14), (-8, 6), (-6, 2), (-5, 2), (-4, 2), (-3, 2)]
HAIR_STRANDS = [(-3.6, 7.0), (-1.8, 8.0), (0.0, 8.5), (1.8, 8.0), (3.6, 7.0)]
HAIR_ENDS = [(-4.75, 12.75), (-2.375, 13.75), (0.0, 13.75), (2.375, 12.75)]
EYE = ["KKK....", "KYLYKK.", ".KYOPYK", "..KKPK."]
ARM = [((-9.25, 19.75, -2.95), (5.75, 5.0, 5.9)), ((-8.75, 24.75, -2.45), (4.75, 0.5, 4.9)),
       ((-9.75, 20.75, -2.45), (0.5, 3.5, 4.9)), ((-8.95, 16.75, -2.7), (5.35, 3.25, 5.4)),
       ((-8.75, 15.25, -2.55), (5.1, 1.75, 5.1)), ((-9.0, 13.0, -2.7), (5.45, 2.5, 5.4))]
BAND = ((-9.5, 11.25, -3.05), (6.0, 2.0, 6.1))
FIST = ((-9.1, 7.75, -2.8), (5.25, 3.5, 5.6))
KNUCKLES = ((-8.85, 9.25, -3.3), (4.75, 1.5, 0.5))
SPIKES = [((-10.25, 11.875, -0.375), (0.75, 0.75, 0.75), (-11.0, 12.0, -0.25), (0.75, 0.5, 0.5)),
          ((-6.875, 11.875, -3.8), (0.75, 0.75, 0.75), (-6.75, 12.0, -4.55), (0.5, 0.5, 0.75)),
          ((-6.875, 11.875, 3.05), (0.75, 0.75, 0.75), (-6.75, 12.0, 3.8), (0.5, 0.5, 0.75))]
LEG = [((-4.75, 8.0, -3.0), (5.2, 4.75, 6.0), "pants"), ((-5.5, 4.75, -3.5), (6.1, 3.5, 7.0), "pants"),
       ((-5.75, 4.0, -3.75), (6.5, 1.0, 7.5), "pants_dk"), ((-4.5, 0.75, -2.5), (5.0, 3.5, 5.0), "s"),
       ((-3.25, 0.75, 2.25), (2.5, 2.25, 1.5), "s"), ((-4.6, -0.45, -4.5), (5.2, 1.7, 7.25), "s")]
TOES = [(-3.9, 30, 3.25), (-2.15, 8, 4.0), (-0.7, 0, 3.0)]
LEFT_INSET = 0.1
TAIL_N = 10
TAIL_PITCH = [12, 30, 42, 30, 8, 3, 3, 3, 2, -1]
TAIL_YAW = [0, 0, 0, 0, -6, -18, -32, -46, -58, -66]
TAIL_ROLLS = [-36, -18, 0, 18, 36]
TAIL_LIFT = {1: 12, 2: 6}


def paint_hscales(base, light, rim, w=4, h=4):
    def p(tile, rnd):
        n = tile.size[0]
        px = tile.load()
        ground = mix(base, light, 0.22)
        streak = [rnd.uniform(-0.04, 0.04) for _ in range(n)]
        for y in range(n):
            for x in range(n):
                px[x, y] = shade(ground, 1 + streak[x] + rnd.uniform(-0.012, 0.012)) + (255,)
        for r in range(n // h):
            off = w // 2 if r % 2 else 0
            for c in range(n // w):
                x0, y0 = (c * w + off + 1) % n, r * h + 1
                k = rnd.uniform(0.82, 1.0)
                for dx, dy, f in ((0, -1, -0.3), (1, -1, -0.3), (0, 0, 0.6), (1, 0, 0.68), (1, 1, 0.42)):
                    u, v = (x0 + dx) % n, (y0 + dy) % n
                    cur = px[u, v][:3]
                    px[u, v] = (mix(cur, rim, f * k) if f > 0 else mix(cur, light, -f)) + (255,)
    return p


def paint_hair(base, light):
    def p(tile, rnd):
        n = tile.size[0]
        px = tile.load()
        for x in range(n):
            col = mix(base, light, rnd.random() * 0.3)
            for y in range(n):
                px[x, y] = jitter(col + (255,), rnd, 0.03)
        for _ in range(n):
            x, y0, ln = rnd.randrange(n), rnd.randrange(n), rnd.randint(6, n)
            for i in range(ln):
                px[x, (y0 + i) % n] = mix(light, base, i / ln) + (255,)
    return p


def paint_folds(base, light, dark, every=6):
    def p(tile, rnd):
        n = tile.size[0]
        px = tile.load()
        lines, x = [], rnd.randint(1, every)
        while x < n + every:
            lines.append(x)
            x += rnd.randint(every - 2, every + 2)
        for y in range(n):
            wob = int(round(math.sin(y * 0.35) * 0.8))
            for x in range(n):
                d = min(abs(x - l - wob) for l in lines)
                c = dark if d == 0 else mix(base, dark, 0.35) if d == 1 else mix(base, light, 0.22) if d == 2 else base
                px[x, y] = jitter(c + (255,), rnd, 0.03)
    return p


def paint_band(tile, rnd):
    n = tile.size[0]
    px = tile.load()
    for x in range(n):
        for y in range(n):
            c = HY_BLACK
            if y % 4 == 0:
                c = (46, 42, 52)
            if y % 4 in (1, 2) and x % 5 in (2, 3):
                c = mix(HY_GOLD, (255, 255, 255), 0.3) if (y % 4, x % 5) == (1, 2) else \
                    HY_GOLD if y % 4 == 1 or x % 5 == 2 else shade(HY_GOLD, 0.62)
            px[x, y] = jitter(c + (255,), rnd, 0.04)


def paint_hy_face(tile, rnd):
    paint_hscales(HY_SCALES, HY_LIGHT, HY_RIM)(tile, rnd)
    px = tile.load()
    for u in range(19):
        blend(px, u, 0, HY_RIM, 0.3)
        blend(px, u, 1, HY_RIM, 0.15)
    eye = {}
    for r, line in enumerate(EYE):
        for c, ch in enumerate(line):
            if ch != ".":
                eye[(1 + c, 6 + r)] = ch
                eye[(17 - c, 6 + r)] = ch
    for (u, v) in list(eye):
        for du in (-1, 0, 1):
            for dv in (-1, 0, 1):
                q = (u + du, v + dv)
                if q not in eye and 0 <= q[0] < 19 and 0 <= q[1] < 19:
                    blend(px, q[0], q[1], HY_RIM, 0.4)
    for u in range(19):
        lift = int(abs(u - 9) * 0.34)
        for v in (5 - lift, 6 - lift):
            if 0 <= v < 19 and (u, v) not in eye:
                blend(px, u, v, HY_INK, 0.55 if v == 5 - lift else 0.3)
    cols = {"K": HY_INK, "Y": HY_EYE, "L": (255, 250, 206), "O": (244, 178, 52), "P": (12, 8, 10)}
    for (u, v), ch in eye.items():
        put(px, u, v, cols[ch])
    for u in (8, 9, 10):
        for v in range(6, 11):
            blend(px, u, v, HY_LIGHT, 0.22)
    for v in range(10, 19):
        for u in list(range(0, 3)) + list(range(16, 19)):
            blend(px, u, v, HY_RIM, 0.18)


def paint_muzzle(tile, rnd):
    paint_hscales(mix(HY_SCALES, HY_LIGHT, 0.22), mix(HY_LIGHT, (255, 255, 255), 0.15), HY_RIM)(tile, rnd)
    px = tile.load()
    for u, v in ((3, 1), (4, 1), (4, 2), (8, 1), (9, 1), (8, 2)):
        put(px, u, v, HY_INK)
    for u in range(13):
        blend(px, u, 5, HY_RIM, 0.3)
        put(px, u, 6, mix(HY_RIM, HY_INK, 0.55))
    for v in range(7):
        for u in (5, 6, 7):
            blend(px, u, 8 + v, HY_LIGHT, 0.3)
    for u, v in ((3, 6), (4, 6), (8, 6), (9, 6), (3, 5), (9, 5)):
        put(px, u, 8 + v, HY_INK)
    for u in range(7):
        blend(px, 14 + u, 5, HY_RIM, 0.3)
        put(px, 14 + u, 6, mix(HY_RIM, HY_INK, 0.55))
    for u in range(12):
        for v in range(3):
            blend(px, 14 + u, 8 + v, HY_RIM, 0.2 + 0.12 * v)
        blend(px, 14 + u, 8, HY_INK, 0.35)
        put(px, 14 + u, 12, TEETH if u % 3 != 2 else MOUTH)
        put(px, 14 + u, 13, shade(MOUTH, 0.7))


def paint_hy_torso(tile, rnd):
    paint_hscales(HY_SCALES, HY_LIGHT, HY_RIM)(tile, rnd)
    px = tile.load()
    for u in range(22):
        for v in range(14):
            x, y = -5.5 + (u + 0.5) / 2, 24.5 - (v + 0.5) / 2
            half, ax = 4.7 - (24.5 - y) * 0.2, abs(-5.5 + (u + 0.5) / 2)
            if ax > half:
                continue
            c = shade(HY_TAN, 0.97)
            if 19.5 <= y <= 23.5 and 0.5 < ax < 4.5:
                ty, tx = (23.5 - y) / 4.0, (ax - 0.5) / 4.0
                c = mix(HY_TAN_LIGHT, HY_TAN, smooth(ty * 1.25))
                if ty > 0.8:
                    c = mix(c, HY_TAN_LINE, min(1.0, (ty - 0.8) * 4))
                if tx > 0.8:
                    c = mix(c, HY_TAN_LINE, 0.3)
            elif ax <= 0.5:
                c = mix(HY_TAN, HY_TAN_LINE, 0.5)
            if ax > half - 0.5:
                c = mix(c, HY_RIM, 0.4)
            put(px, u, v, jitter(c + (255,), rnd, 0.025))
    for u in range(22):
        for v in range(7):
            x = -5.5 + (u + 0.5) / 2
            if abs(x) < 1.7 - v * 0.26:
                put(px, u, v, mix(HY_HAIR, HY_HAIR_LIGHT, rnd.random() * 0.3))
    for u in range(18):
        for v in range(8):
            x, y = -4.5 + (u + 0.5) / 2, 17.5 - (v + 0.5) / 2
            half = 3.6 - (17.5 - y) * 0.1
            if abs(x) > half:
                continue
            c = shade(HY_TAN, 0.93)
            if abs(x) > half - 0.5:
                c = mix(c, HY_RIM, 0.4)
            put(px, u, 15 + v, jitter(c + (255,), rnd, 0.025))


def paint_abs_fist(tile, rnd):
    paint_hscales(mix(HY_SCALES, HY_LIGHT, 0.4), mix(HY_LIGHT, (255, 255, 255), 0.2), HY_RIM)(tile, rnd)
    px = tile.load()
    for u in range(14):
        for v in range(12):
            x, y = -3.5 + (u + 0.5) / 2, 19.5 - (v + 0.5) / 2
            k = ((19.5 - y) % 2.0) / 2.0
            c = mix(HY_TAN_LIGHT, shade(HY_TAN, 0.9), smooth(k * 1.1))
            if k > 0.76:
                c = mix(c, HY_TAN_LINE, 0.65)
            if abs(x) < 0.5:
                c = mix(c, HY_TAN_LINE, 0.55)
            elif abs(x) > 2.9:
                c = mix(c, HY_TAN_LINE, 0.4)
            put(px, u, v, jitter(c + (255,), rnd, 0.02))
    for u in range(10):
        sep = u in (2, 5, 7)
        blend(px, 16 + u, 0, HY_RIM if sep else (255, 255, 255), 0.35 if sep else 0.3)
        blend(px, 16 + u, 1, HY_RIM, 0.55 if sep else 0.05)
        blend(px, 16 + u, 2, HY_RIM, 0.6 if sep else 0.3)


def horn_colour(f):
    for i in range(len(HORN_KEYS) - 1):
        if f <= HORN_KEYS[i + 1]:
            t = (f - HORN_KEYS[i]) / (HORN_KEYS[i + 1] - HORN_KEYS[i])
            return mix(HORN_GRAD[i], HORN_GRAD[i + 1], smooth(t))
    return HORN_GRAD[-1]


def paint_hgrad(tile, rnd):
    n = tile.size[0]
    px = tile.load()
    for y in range(n):
        c0 = horn_colour(1 - y / (n - 1))
        for x in range(n):
            c = shade(c0, 0.87) if y % 4 == 3 else c0
            px[x, y] = jitter(c + (255,), rnd, 0.025)


def horn_f(p, split):
    mid = 0.49
    return mid * p / split if p < split else mid + (1 - mid) * (p - split) / (1 - split)


def hybrid_atlas():
    a = Atlas(256, 32, 5203)
    sc = (HY_SCALES, HY_LIGHT, HY_RIM)
    a.swatch("s_dn", paint_hscales(*sc))
    a.swatch("s_up", turned(paint_hscales(*sc), T.ROTATE_180))
    a.swatch("s_r", turned(paint_hscales(*sc), T.ROTATE_90))
    a.swatch("s_l", turned(paint_hscales(*sc), T.ROTATE_270))
    a.swatch("d_dn", paint_hscales(shade(HY_SCALES, 0.8), HY_SCALES, shade(HY_RIM, 0.85)))
    a.swatch("l_dn", paint_hscales(mix(HY_SCALES, HY_LIGHT, 0.4), mix(HY_LIGHT, (255, 255, 255), 0.2), HY_RIM))
    a.swatch("face", paint_hy_face)
    a.swatch("muzzle", paint_muzzle)
    a.swatch("torso", paint_hy_torso)
    a.swatch("abs", paint_abs_fist)
    a.swatch("tan", paint_solid(HY_TAN, 0.05))
    a.swatch("tan_dk", paint_solid(shade(HY_TAN, 0.78), 0.05))
    a.swatch("tan_pl", paint_plates(HY_TAN, HY_TAN_LINE, 4))
    a.swatch("hair", paint_hair(HY_HAIR, HY_HAIR_LIGHT))
    a.swatch("hair_h", turned(paint_hair(HY_HAIR, HY_HAIR_LIGHT), T.TRANSPOSE))
    a.swatch("pants", paint_folds(HY_PANTS, HY_PANTS_LIGHT, HY_PANTS_DARK, 6))
    a.swatch("pants_dk", paint_folds(shade(HY_PANTS, 0.72), HY_PANTS, HY_PANTS_DARK, 5))
    a.swatch("sash", turned(paint_folds(HY_SASH, HY_SASH_LIGHT, HY_SASH_DARK, 4), T.TRANSPOSE))
    a.swatch("sash_dk", turned(paint_folds(shade(HY_SASH, 0.78), HY_SASH, HY_SASH_DARK, 4), T.TRANSPOSE))
    a.swatch("band", paint_band)
    a.swatch("gold", paint_ridges(HY_GOLD, mix(HY_GOLD, (255, 255, 255), 0.4), shade(HY_GOLD, 0.72)))
    a.swatch("black", paint_solid(HY_BLACK, 0.05))
    a.swatch("claw", paint_solid((40, 36, 46), 0.06))
    a.swatch("teeth", paint_solid(TEETH, 0.03))
    a.swatch("mouth", paint_solid(MOUTH, 0.06))
    a.swatch("hgrad", paint_hgrad)
    return a


def sc(skip=(), **over):
    d = {"east": "s_dn", "west": "s_dn", "north": "s_dn", "south": "s_dn", "up": "s_dn", "down": "d_dn"}
    d.update(over)
    for f in skip:
        d[f] = None
    return d


def kind(k):
    if k == "s":
        return sc()
    if k in ("pants", "pants_dk"):
        return {f: (k if f not in ("up", "down") else "pants_dk") for f in FACES6}
    return solid(k)


HAIR_F = {"east": "hair", "west": "hair", "north": "hair", "south": "hair", "up": "hair_h", "down": "hair_h"}


def hy_horn(g, a, base, segs, sx, tag, split):
    total = sum(s[1] for s in segs)
    x, y, z = sx * base[0], base[1], base[2]
    u0, v0 = a.slots["hgrad"]
    parent, done = "head", 0.0
    for k, (t, ln, (rx, ry, rz)) in enumerate(segs):
        name = f"{tag}{k}"
        g.bone(name, parent, (x, y, z), (rx, sx * ry, sx * rz))
        top = (1 - horn_f((done + ln) / total, split)) * 31
        bot = (1 - horn_f(done / total, split)) * 31
        w = max(1, int(round(t * 2)))
        faces = {f: {"uv": [u0 + a.pick.randint(0, 32 - w), v0 + top], "uv_size": [w, max(1.0, bot - top)]}
                 for f in ("north", "south", "east", "west")}
        cap = min(float(w), max(1.0, bot - top))
        faces["up"] = {"uv": [u0, v0 + top], "uv_size": [w, cap]}
        faces["down"] = {"uv": [u0, v0 + max(0.0, min(32.0 - cap, bot - cap))], "uv_size": [w, cap]}
        bx(g, name, (x - t / 2, y - 0.25, z - t / 2), (t, ln + 0.5, t), faces)
        parent, y, done = name, y + ln, done + ln


def hybrid_horns(a):
    g = Geo("geometry.truepiece.hybrid_horns", a, bounds=(3.5, 4), offset=(0, 1.75, 0))
    h = g.bone("head", None, (0, 24, 0))
    bx(g, h, SKULL[0], SKULL[1], sc(north=a.fixed("face", 0, 0, 19, 19)))
    bx(g, h, (-3.25, 24.5, -8.0), (6.5, 3.5, 3.5), sc(("south",), north=a.fixed("muzzle", 0, 0, 13, 7),
                                                    up=a.fixed("muzzle", 0, 8, 13, 7),
                                                    east=a.fixed("muzzle", 14, 0, 7, 7),
                                                    west=fixed_flip(a, "muzzle", 14, 0, 7, 7), down="mouth"))
    bx(g, h, (-3.0, 23.5, -7.5), (6.0, 1.0, 3.25), {"north": a.fixed("muzzle", 14, 12, 12, 2), "east": "mouth",
                                                    "west": "mouth", "down": "mouth"})
    bx(g, h, (-3.0, 22.0, -7.5), (6.0, 1.5, 3.25), sc(north=a.fixed("muzzle", 14, 8, 12, 3), up="mouth"))
    g.bone("beard", h, (0, 22.0, -6.5))
    for o, s in (((-1.75, 20.5, -7.25), (3.5, 1.75, 1.5)), ((-0.5, 18.75, -7.0), (1.0, 2.0, 1.0)),
                 ((-1.6, 19.5, -7.1), (1.0, 1.25, 1.0)), ((0.6, 19.5, -7.1), (1.0, 1.25, 1.0))):
        bx(g, "beard", o, s, HAIR_F)
    bx(g, h, (-5.0, 23.5, 4.5), (10.0, 9.4, 1.0), {**HAIR_F, "north": None})
    bx(g, h, (-4.85, 32.5, 1.5), (9.7, 0.75, 3.75), HAIR_F)
    for sx in (-1, 1):
        tag = "l" if sx > 0 else "r"
        o, s = (4.5, 24.0, 0.5), (1.25, 8.5, 4.75)
        bx(g, h, o if sx > 0 else mirror(o, s), s, HAIR_F)
        o, s = (0.5, 30.0, -5.25), (4.0, 0.75, 0.75)
        bx(g, h, o if sx > 0 else mirror(o, s), s, sc(("south",), north="d_dn"), rotation=(0, 0, -12 * sx),
           pivot=(sx * 0.5, 30.4, -4.9))
        o, s = (2.5, 23.0, -8.0), (0.5, 1.5, 0.5)
        bx(g, h, o if sx > 0 else mirror(o, s), s, solid("teeth"))
        for prefix, base, segs, split in HORNS:
            hy_horn(g, a, base, segs, sx, f"{prefix}{tag}", split)
        parent, y = h, 25.25
        for k, (rx, rz) in enumerate(WHISKER):
            name = f"wh_{tag}{k}"
            g.bone(name, parent, (sx * 3.5, y, -7.25), (rx, 0, sx * rz))
            bx(g, name, (sx * 3.5 - 0.25, y - 2.6, -7.5), (0.5, 2.8, 0.5), solid("black"))
            parent, y = name, y - 2.6
    for j, (x, ln) in enumerate(HAIR_STRANDS):
        name = f"hs{j}"
        g.bone(name, h, (x, 32.6, 5.0), (18, 0, 0))
        e = 0.1 * (j % 2)
        bx(g, name, (x - 1.0, 32.6 - ln, 4.75 + e), (2.0, ln + 0.4 - e, 1.0 - 2 * e), HAIR_F)
    return g


def hybrid_scales(a):
    g = Geo("geometry.truepiece.hybrid_scales", a, bounds=(5, 4), offset=(0, 1.5, 0))
    b = g.bone("body", None, (0, 24, 0))
    for name, piv in (("rightArm", (-5, 22, 0)), ("leftArm", (5, 22, 0)), ("rightLeg", (-1.9, 12, 0)),
                      ("leftLeg", (1.9, 12, 0))):
        g.bone(name, None, piv)
    bx(g, b, (-5.5, 17.5, -3.0), (11.0, 7.0, 6.0), sc(north=a.fixed("torso", 0, 0, 22, 14)))
    bx(g, b, (-4.5, 13.5, -2.75), (9.0, 4.25, 5.5), sc(("up",), north=a.fixed("torso", 0, 14.5, 18, 8.5)))
    for sx in (-1, 1):
        o, s = (-4.5, 19.5, -3.5), (4.0, 4.0, 0.5)
        bx(g, b, o if sx < 0 else mirror(o, s), s,
           {"north": a.fixed("torso", 2 if sx < 0 else 12, 2, 8, 8), "east": "tan", "west": "tan", "up": "tan",
            "down": "tan_dk"})
    bx(g, b, (-3.5, 13.5, -3.25), (7.0, 6.0, 0.5), {"north": a.fixed("abs", 0, 0, 14, 12), "east": "tan",
                                                    "west": "tan", "up": "tan"})
    bx(g, b, (-4.75, 14.0, 2.5), (9.5, 10.5, 1.75), {**HAIR_F, "north": None})
    bx(g, b, (-4.85, 22.0, 2.5), (9.7, 2.5, 2.5), {**HAIR_F, "north": None})
    for x0, y0 in HAIR_ENDS:
        bx(g, b, (x0 + 0.05, y0, 2.6), (2.275, 14.25 - y0, 1.55), {**HAIR_F, "north": None, "up": None})
    bx(g, b, (-5.0, 11.0, -3.5), (10.0, 2.75, 7.0), solid("sash"))
    bx(g, b, (1.5, 11.25, -4.25), (2.5, 2.25, 1.0), solid("sash_dk"))
    g.bone("sash_end", b, (2.75, 11.25, -3.9))
    bx(g, "sash_end", (1.75, 8.25, -4.15), (1.5, 3.25, 0.5), solid("sash_dk"))
    bx(g, "sash_end", (3.0, 8.75, -4.05), (1.25, 2.75, 0.3), solid("sash_dk"), rotation=(0, 0, -10),
       pivot=(3.6, 11.5, -3.9))
    for arm, sx in (("rightArm", -1), ("leftArm", 1)):
        for o, s in ARM:
            bx(g, arm, o if sx < 0 else mirror(o, s), s, sc())
        o, s = BAND
        bx(g, arm, o if sx < 0 else mirror(o, s), s, solid("band"))
        o, s = FIST
        bx(g, arm, o if sx < 0 else mirror(o, s), s, sc(east="l_dn", west="l_dn", south="l_dn", up="l_dn",
                                                         north="l_dn"))
        o, s = KNUCKLES
        bx(g, arm, o if sx < 0 else mirror(o, s), s,
           sc(north=a.fixed("abs", 16, 0, 9.5, 3) if sx < 0 else fixed_flip(a, "abs", 16, 0, 9.5, 3), east="l_dn",
              west="l_dn", up="l_dn", south=None))
        for o1, s1, o2, s2 in SPIKES:
            bx(g, arm, o1 if sx < 0 else mirror(o1, s1), s1, solid("gold"))
            bx(g, arm, o2 if sx < 0 else mirror(o2, s2), s2, solid("gold"))
        for i in range(4):
            o, s = (-8.6 + i * 1.2, 7.75, -3.3), (0.6, 1.25, 0.5)
            bx(g, arm, o if sx < 0 else mirror(o, s), s, solid("claw", ("south",)))
    for leg, sx in (("rightLeg", -1), ("leftLeg", 1)):
        d = LEFT_INSET if sx > 0 else 0.0
        for o, s, k in LEG:
            o2 = o if sx < 0 else mirror(o, s)
            bx(g, leg, (o2[0], o2[1] + d, o2[2] + d), (s[0], s[1] - 2 * d, s[2] - 2 * d), kind(k))
        o, s = (-2.5, 0.2, 2.5), (1.0, 0.55, 1.75)
        bx(g, leg, o if sx < 0 else mirror(o, s), s, solid("claw"))
        for cx, turn, ln in TOES:
            piv = (cx if sx < 0 else -cx, 0.6, -4.5)
            rot = (0, turn if sx < 0 else -turn, 0)
            for o, s, k in (((cx - 0.6, 0.15, -4.25 - ln), (1.2, 0.95, ln), "s"),
                            ((cx - 0.4, 0.2, -5.5 - ln), (0.8, 0.8, 1.25), "claw"),
                            ((cx - 0.25, 0.0, -6.25 - ln), (0.5, 0.6, 0.9), "claw")):
                bx(g, leg, o if sx < 0 else mirror(o, s), s, kind(k), rotation=rot, pivot=piv)
    parent, y, z = b, 10.25, 2.25
    pitch, yaw = 0, 0
    for k in range(TAIL_N):
        name = f"tail{k}"
        g.bone(name, parent, (0, y, z), (-(TAIL_PITCH[k] - pitch), TAIL_YAW[k] - yaw, 0))
        pitch, yaw = TAIL_PITCH[k], TAIL_YAW[k]
        t, ln = 6.0 - k * 0.46, 4.0
        bx(g, name, (-t / 2, y - t / 2, z - 0.75), (t, t, ln + 0.75),
           {"east": "s_r", "west": "s_l", "up": "s_up", "down": "tan_pl", "north": "s_dn", "south": "s_dn"})
        if k >= 1:
            s = max(0.6, t / 5.0)
            top = y + t / 2
            bx(g, name, (-0.3 * s, top - 0.2, z - 0.5), (0.6 * s, 0.55, ln + 0.4), solid("black", ("down",)))
            for off in (0.6, 2.6):
                piv = (0, top, z + off + 0.5 * s)
                bx(g, name, (-0.5 * s, top - 0.25, z + off), (1.0 * s, 1.75 * s + 0.25, 1.0 * s),
                   solid("black", ("down",)), rotation=(-35, 0, 0), pivot=piv)
                bx(g, name, (-0.25 * s, top + 1.5 * s - 0.1, z + off + 0.25 * s), (0.5 * s, 1.1 * s, 0.5 * s),
                   solid("black", ("down",)), rotation=(-35, 0, 0), pivot=piv)
        parent, z = name, z + ln
    for k, roll in enumerate(TAIL_ROLLS):
        name = f"ttuft{k}"
        g.bone(name, parent, (0, y, z - 1), (8, 0, roll))
        bx(g, name, (-1.0, y + 0.2, z - 1.5), (2.0, 1.1, 6.0), HAIR_F)
        g.bone(name + "t", name, (0, y + 0.8, z + 4.3), (-10, 0, 0))
        bx(g, name + "t", (-0.65, y + 0.35, z + 3.9), (1.3, 0.9, 4.2), HAIR_F)
    return g


def hybrid_animations():
    walk = "math.clamp(q.modified_move_speed, 0, 1)"
    lift = "math.clamp(q.modified_move_speed * 2, 0, 1)"
    body = {}
    for k in range(TAIL_N):
        rx = f"math.sin(q.life_time * 160 - {k * 36}) * {1.5 + k * 0.7:.1f}"
        ry = f"math.sin(q.life_time * 110 - {k * 32}) * {2.5 + k * 1.5:.1f}"
        if k == 0:
            rx += f" + {lift} * 14 - q.is_sneaking * 28"
        elif k in TAIL_LIFT:
            rx += f" + {lift} * {TAIL_LIFT[k]}"
        if k >= 2:
            ry += f" + math.sin(q.modified_distance_moved * 22 - {k * 30}) * {k * 1.2:.1f} * {walk}"
        body[f"tail{k}"] = {"rotation": [rx, ry, "0"]}
    for k in range(len(TAIL_ROLLS)):
        body[f"ttuft{k}"] = {"rotation": [f"math.sin(q.life_time * 200 - {k * 50}) * 7", "0",
                                          f"math.sin(q.life_time * 150 - {k * 40}) * 6"]}
        body[f"ttuft{k}t"] = {"rotation": [f"math.sin(q.life_time * 220 - {k * 50 + 60}) * 12", "0", "0"]}
    body["sash_end"] = {"rotation": ["math.sin(q.life_time * 170) * 6", "0", "math.sin(q.life_time * 130 + 40) * 5"]}
    head = {}
    look = "q.target_x_rotation"
    for tag, k0 in (("l", 0), ("r", 80)):
        for k in range(len(WHISKER)):
            rx = f"math.sin(q.life_time * 140 - {k * 40 + k0}) * {2 + k * 1.2:.1f}"
            if k == 0:
                rx += f" - {look} * 0.85"
            head[f"wh_{tag}{k}"] = {"rotation": [rx, "0", f"math.sin(q.life_time * 100 - {k * 35 + k0}) * {1.5 + k:.1f}"]}
    for j in range(len(HAIR_STRANDS)):
        head[f"hs{j}"] = {"rotation": [f"math.sin(q.life_time * 150 - {j * 45}) * 4 - {look} * 0.75", "0",
                                       f"math.sin(q.life_time * 110 - {j * 35}) * 3"]}
    head["beard"] = {"rotation": [f"math.clamp(-{look} * 0.7, -30, 30)", "0", "0"]}
    return {"animation.truepiece.hybrid.tail": {"loop": True, "bones": body},
            "animation.truepiece.hybrid.head": {"loop": True, "bones": head}}


def hybrid_files():
    a = hybrid_atlas()
    horns, scales = hybrid_horns(a), hybrid_scales(a)
    wjson(RP / "models" / "entity" / "hybrid_horns.geo.json", horns.json(), compact=True)
    wjson(RP / "models" / "entity" / "hybrid_scales.geo.json", scales.json(), compact=True)
    save(a.img, RP / "textures" / "models" / "armor" / "truepiece" / "seiryu_hybrid.png")
    wjson(RP / "animations" / "hybrid.animation.json", {"format_version": "1.10.0", "animations": hybrid_animations()})
    for item, geo, anim in (("seiryu_horns", "geometry.truepiece.hybrid_horns", "animation.truepiece.hybrid.head"),
                            ("seiryu_scales", "geometry.truepiece.hybrid_scales", "animation.truepiece.hybrid.tail")):
        desc = {"identifier": f"truepiece:{item}",
                "materials": {"default": "armor", "enchanted": "armor_enchanted"},
                "textures": {"default": "textures/models/armor/truepiece/seiryu_hybrid",
                             "enchanted": "textures/misc/enchanted_item_glint"},
                "geometry": {"default": geo},
                "animations": {"sway": anim},
                "scripts": {"animate": ["sway"]},
                "render_controllers": ["controller.render.armor"]}
        wjson(RP / "attachables" / f"{item}.json", {"format_version": "1.10.0", "minecraft:attachable": {"description": desc}})


def paint_wind(tile, rnd):
    px = tile.load()
    n = tile.size[0]
    for x in range(n):
        for y in range(n):
            px[x, y] = (220, 244, 255, 46)
    for _ in range(n * 2):
        x0, y0 = rnd.randrange(n), rnd.randrange(n)
        ln = rnd.randint(n // 4, n // 2)
        c = mix((255, 255, 255), (150, 214, 240), rnd.random())
        al = rnd.randint(90, 190)
        for i in range(ln):
            xx, yy = (x0 + i) % n, (y0 + i // 3) % n
            px[xx, yy] = c + (al,)


def paint_blade(tile, rnd):
    px = tile.load()
    n = tile.size[0]
    for x in range(n):
        for y in range(n):
            t = abs((y + 0.5) / n * 2 - 1)
            c = mix((255, 255, 255), (120, 210, 250), t)
            al = int(235 - 120 * t)
            if rnd.random() < 0.08:
                al = max(60, al - 80)
            px[x, y] = c + (al,)


def fx_files():
    wa = Atlas(64, 64, 6301)
    wa.swatch("wind", paint_wind)
    t = Geo("geometry.truepiece.tatsumaki", wa, bounds=(10, 10), offset=(0, 4, 0))
    t.bone("root", None, (0, 0, 0))
    for k in range(8):
        name = f"r{k}"
        y = k * 13.0
        t.bone(name, "root", (0, y, 0))
        r = 7 + 3.2 * k + 0.55 * k * k
        n = 8 + k
        w = 2 * math.pi * r / n * 1.04
        for j in range(n):
            ang = j * 360 / n + k * 11
            t.box(name, (-w / 2, y, -r - 0.25), (w, 15, 0.5), "wind", rotation=(0, ang, 0), pivot=(0, y, 0),
                  only=("north", "south"))
    wjson(RP / "models" / "entity" / "tatsumaki.geo.json", t.json(), compact=True)
    save(wa.img, RP / "textures" / "entity" / "truepiece" / "tatsumaki.png")
    ba = Atlas(32, 32, 6302)
    ba.swatch("blade", paint_blade)
    b = Geo("geometry.truepiece.kaifu", ba, bounds=(5, 3), offset=(0, 0.5, 0))
    b.bone("root", None, (0, 8, 0))
    for k in range(-6, 7):
        f = 1 - abs(k) / 7
        h = 0.6 + 2.6 * f
        d = 1.0 + 2.4 * f
        z = -12 + 0.42 * k * k
        b.box("root", (k * 4 - 2.4, 8 - h / 2, z - d / 2), (4.8, h, d), "blade")
    wjson(RP / "models" / "entity" / "kaifu.geo.json", b.json(), compact=True)
    save(ba.img, RP / "textures" / "entity" / "truepiece" / "kaifu.png")
    spin = {f"r{k}": {"rotation": ["0", f"q.life_time * {540 - k * 34} * {1 if k % 2 == 0 else 1.15}", "0"],
                      "position": [f"math.sin(q.life_time * 160 + {k * 47}) * {k * 0.45:.2f}", "0",
                                   f"math.cos(q.life_time * 140 + {k * 41}) * {k * 0.45:.2f}"]} for k in range(8)}
    wjson(RP / "animations" / "fx.animation.json", {"format_version": "1.10.0", "animations": {
        "animation.truepiece.tatsumaki.spin": {"loop": True, "bones": spin},
        "animation.truepiece.kaifu.shimmer": {"loop": True, "bones": {"root": {
            "rotation": ["0", "0", "math.sin(q.life_time * 900) * 4"],
            "scale": ["1 + math.sin(q.life_time * 1300) * 0.05", "1", "1 + math.sin(q.life_time * 1300) * 0.05"]}}}}})
    for ident, geo, anim, aname in (("tatsumaki", "geometry.truepiece.tatsumaki", "animation.truepiece.tatsumaki.spin", "spin"),
                                    ("kaifu", "geometry.truepiece.kaifu", "animation.truepiece.kaifu.shimmer", "shimmer")):
        wjson(RP / "entity" / f"{ident}.entity.json", {"format_version": "1.10.0", "minecraft:client_entity": {"description": {
            "identifier": f"truepiece:{ident}",
            "materials": {"default": "entity_alphablend"},
            "textures": {"default": f"textures/entity/truepiece/{ident}"},
            "geometry": {"default": geo},
            "animations": {aname: anim},
            "scripts": {"scale": "q.property('truepiece:size')", "animate": [aname]},
            "render_controllers": ["controller.render.truepiece.default"]}}})
        comps = {
            "minecraft:type_family": {"family": ["truepiece_fx", "inanimate"]},
            "minecraft:collision_box": {"width": 0.25, "height": 0.25},
            "minecraft:physics": {"has_gravity": False, "has_collision": False},
            "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": False},
            "minecraft:damage_sensor": {"triggers": [{"deals_damage": "no"}]},
            "minecraft:health": {"value": 1, "max": 1},
            "minecraft:fire_immune": {},
            "minecraft:knockback_resistance": {"value": 1.0},
            "minecraft:breathable": {"breathes_air": True, "breathes_water": True, "suffocate_time": 0},
        }
        if ident == "tatsumaki":
            comps["minecraft:conditional_bandwidth_optimization"] = {}
        wjson(BP / "entities" / f"{ident}.json", {"format_version": ENTITY_FORMAT, "minecraft:entity": {
            "description": {"identifier": f"truepiece:{ident}", "is_spawnable": False, "is_summonable": True,
                            "properties": {"truepiece:size": {"type": "float", "range": [0.25, 8.0], "default": 1.0,
                                                              "client_sync": True}}},
            "components": comps}})


def render_controllers():
    wjson(RP / "render_controllers" / "truepiece.render_controllers.json", {"format_version": "1.10.0", "render_controllers": {
        "controller.render.truepiece.default": {"geometry": "Geometry.default", "materials": [{"*": "Material.default"}],
                                                "textures": ["Texture.default"]}}})


def main():
    dragon_files()
    hybrid_files()
    fx_files()
    render_controllers()
    print("seiryu models written")


if __name__ == "__main__":
    main()
