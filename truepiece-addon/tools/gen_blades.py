#!/usr/bin/env python3
import copy
import math
import random
from functools import lru_cache

from PIL import Image, ImageDraw

import gryphon_anims as GA
import gryphon_sculpt as GY
from coplanar import settle
from fruit_model import GRIP_Y, HOLD_POS, HOLD_ROT
from gen_anims import EASE, FIRST, FP_EYE, FP_REST, FPS, PIVOT, TP, euler_of, rot_keys, unspin, unwrap
from tp_kit import BP, ENTITY_FORMAT, ITEM_FORMAT, RP, Atlas, Geo, apply, clamp, mix, rot_matrix, save, shade, wjson

GRADES = {
    "saijo": ("Saijō Ō Wazamono", "Supreme Grade", 9, 1.25),
    "o": ("Ō Wazamono", "Great Grade", 8, 1.0),
    "ryo": ("Ryō Wazamono", "Skillful Grade", 7, 0.85),
    "waza": ("Wazamono", "Grade", 6, 0.7),
}
GRADE_ORDER = ("saijo", "o", "ryo", "waza")

SWORDS = {
    "wado_ichimonji": {
        "name": "Wado Ichimonji",
        "color": "§f",
        "grade": "o",
        "lore": "A white katana with a pale silver blade",
        "anim": "wado",
        "look": {"theme": "blade", "crescent": "truepiece:slash", "k": 1.0, "hit": "hit", "end": "punch"},
        "icon": {"edge": (246, 249, 255), "body": (196, 204, 220), "spine": (128, 138, 158), "guard": (226, 182, 66),
                 "guard_hi": (255, 226, 130), "guard_dark": (138, 96, 30), "wrap": (242, 242, 238),
                 "pattern": (70, 74, 92), "cap": (200, 156, 58), "habaki": (255, 214, 96)},
        "slashes": [{"len": 0.46, "hit": 3, "roll": 38}, {"len": 0.46, "hit": 3, "roll": 26}, {"len": 0.62, "hit": 4, "roll": 0}],
        "skills": {
            "wado_lion": ("§fShishi Sonson", "Iai · Lion's Song: dash through foes in one drawn cut"),
            "wado_phoenix": ("§bSanjūroku Pondo Hō", "36 Pound Phoenix: a flying slash that tears ahead"),
            "wado_blaze": ("§6Hiryū Kaen", "Flying Dragon Blaze: leap and cut down in a blazing arc"),
        },
    },
    "gryphon": {
        "name": "Gryphon",
        "color": "§c",
        "grade": "saijo",
        "lore": "Red-Haired Shanks's saber, winged in gold",
        "anim": "gryphon",
        "look": {"theme": "haki", "crescent": "truepiece:haki_slash", "k": 0.66, "hit": "hakihit", "end": "hakihit"},
        "slashes": [{"len": 0.5, "hit": 3, "roll": 6}, {"len": 0.5, "hit": 3, "roll": -34}, {"len": 0.55, "hit": 4, "roll": 78}, {"len": 0.8, "hit": 5, "roll": -4}],
        "skills": {
            "gryphon_kamusari": ("§cKamusari", "Divine Departure: a colossal wave of haki cut from the blade"),
            "gryphon_haoshoku": ("§4Haoshoku Haki", "Conqueror's Haki: your will bursts out and the weak collapse"),
            "gryphon_heaven": ("§6Heaven Splitter", "Raise the blade, then part the sky itself with one cut"),
        },
    },
}

EDGE = -1
SPINE = -EDGE
SIZE = 256
TILE = 64
BLADE_DENS = 8.0
TIP = 2.3


def tag_of(sid):
    return f"truepiece:sword_{sid}"


def grade_line(sid):
    name, label, dmg, _ = GRADES[SWORDS[sid]["grade"]]
    return f"§6{name} §8· {label}"


def strip_color(u, s, L, rnd):
    hamon = 0.3 + 0.07 * math.sin(s * 3.9) + 0.035 * math.sin(s * 9.1 + 1.0) + 0.02 * math.sin(s * 17.0 + 2.0)
    if s > L - 2.3:
        k = (s - (L - 2.3)) / 2.3
        hamon = hamon * (1 - 0.45 * k)
    ridge = 0.68
    if u < 0.09:
        c = (246, 249, 253)
    elif u < hamon - 0.035:
        c = mix((236, 240, 247), (226, 231, 239), (u - 0.09) / max(0.01, hamon - 0.12))
        if rnd.random() < 0.05:
            c = (252, 253, 255)
    elif u < hamon + 0.02:
        c = (253, 254, 255)
    elif u < ridge - 0.03:
        t = (u - hamon) / max(0.01, ridge - hamon)
        c = mix((188, 196, 208), (170, 178, 191), t)
        if rnd.random() < 0.12:
            c = shade(c, 0.94)
    elif u < ridge + 0.03:
        c = (214, 220, 229)
    else:
        t = (u - ridge) / (1 - ridge)
        c = mix((156, 164, 178), (126, 134, 148), t)
    if abs(s - (L - 2.3)) < 0.07 and u < ridge + 0.03:
        c = (224, 230, 238)
    return c


def blade_strip(L, seed=4101):
    rnd = random.Random(seed)
    w, h = 12, int(round(L * BLADE_DENS))
    img = Image.new("RGBA", (w, h))
    px = img.load()
    for y in range(h):
        s = L - (y + 0.5) / BLADE_DENS
        for x in range(w):
            px[x, y] = strip_color((x + 0.5) / w, s, L, rnd) + (255,)
    return img


def tip_inside(u, k):
    edge = 0.93 * k ** 1.8
    spine = 1.0 if k < 0.86 else 1.0 - (k - 0.86) / 0.14 * 0.45
    return edge <= u <= spine


def paint_tip(L):
    body = L - TIP
    rows = int(math.ceil(TIP * BLADE_DENS))
    rnd = random.Random(4102)

    def p(tile, rnd2):
        px = tile.load()
        for y in range(rows):
            s = L - (y + 0.5) / BLADE_DENS
            k = max(0.0, min(1.0, (s - body) / TIP))
            for x in range(12):
                u = (x + 0.5) / 12
                if tip_inside(u, k):
                    px[x, y] = strip_color(u, s, L, rnd) + (255,)
            if k < 0.12:
                for x in range(4):
                    px[16 + x, y] = (246, 249, 253, 255)
            if k < 0.84:
                for x in range(4):
                    px[24 + x, y] = (130, 138, 152, 255)
        for y in range(12):
            u = (y + 0.5) / 12
            if u > 0.86:
                for x in range(4):
                    px[32 + x, y] = (150, 158, 170, 255)
    return p


def paint_rows(src, y0):
    def p(tile, rnd):
        part = src.crop((0, y0, src.width, min(src.height, y0 + TILE)))
        tile.paste(part, (0, 0))
    return p


def paint_steel(base, light, dark):
    def p(tile, rnd):
        px = tile.load()
        for y in range(TILE):
            for x in range(TILE):
                k = x / (TILE - 1)
                c = mix(light, base, min(1, k * 1.6)) if k < 0.6 else mix(base, dark, (k - 0.6) / 0.4)
                if rnd.random() < 0.08:
                    c = shade(c, 0.96)
                px[x, y] = tuple(c) + (255,)
    return p


WRAP = (246, 246, 241)
WRAP_SH = (214, 214, 207)
WRAP_LINE = (168, 168, 162)
SAME = (228, 223, 204)
SAME_DOT = (204, 197, 174)
GOLD = (228, 180, 66)
GOLD_L = (253, 226, 132)
GOLD_D = (152, 104, 30)
GOLD_X = (98, 62, 18)
LACQUER = (243, 243, 239)
LACQUER_L = (253, 253, 251)
LACQUER_D = (206, 206, 202)
CORD = (64, 74, 124)
CORD_L = (104, 116, 172)
CORD_D = (36, 42, 78)
HILT_DENS = 8.0


def paint_wrap(tile, rnd):
    px = tile.load()
    period = 8
    for y in range(TILE):
        for x in range(TILE):
            px[x, y] = WRAP + (255,)
    for col0, width, flat in ((0, 10, True), (16, 7, False), (32, 10, True), (48, 7, False)):
        for y in range(TILE):
            ph = (y % period) / period
            for x in range(width):
                u = (x + 0.5) / width
                if flat:
                    du = abs(u - 0.5) * 2
                    dv = abs(ph - 0.5) * 2
                    inside = du * 0.62 + dv * 0.5 < 0.36
                    edge = du * 0.62 + dv * 0.5 < 0.44
                    if inside:
                        c = SAME_DOT if rnd.random() < 0.22 else SAME
                    elif edge:
                        c = WRAP_LINE
                    else:
                        side = (u < 0.5) == (ph < 0.5)
                        c = WRAP if side else WRAP_SH
                        if abs(u - ph) < 0.07 or abs(u - (1 - ph)) < 0.07:
                            c = mix(c, WRAP_LINE, 0.55)
                else:
                    a = (u + ph) % 1.0
                    b = (u - ph) % 1.0
                    c = WRAP if (a < 0.5) != (b < 0.5) else WRAP_SH
                    if min(abs(a - 0.5), abs(b - 0.5)) < 0.06:
                        c = WRAP_LINE
                px[col0 + x, y] = tuple(c) + (255,)


def paint_gold(tile, rnd):
    px = tile.load()
    for y in range(TILE):
        for x in range(TILE):
            k = (math.sin(x * 0.45 + y * 0.12) + 1) / 2
            c = mix(GOLD, GOLD_L, k * 0.45)
            if (x * 7 + y * 3) % 13 == 0:
                c = mix(c, GOLD_D, 0.5)
            if rnd.random() < 0.06:
                c = GOLD_L
            px[x, y] = tuple(c) + (255,)


def paint_gold_dark(tile, rnd):
    px = tile.load()
    for y in range(TILE):
        for x in range(TILE):
            c = mix(GOLD_D, GOLD, 0.35 + 0.25 * math.sin(x * 0.7 + y * 0.4))
            if (x + y) % 6 == 0:
                c = mix(c, GOLD_X, 0.6)
            px[x, y] = tuple(c) + (255,)


def paint_habaki(tile, rnd):
    px = tile.load()
    for y in range(TILE):
        for x in range(TILE):
            c = mix(GOLD, GOLD_L, 0.35)
            if (x + y * 2) % 5 == 0:
                c = mix(c, GOLD_D, 0.45)
            if y % 16 in (0, 1):
                c = GOLD_D
            px[x, y] = tuple(c) + (255,)


def paint_tsuba_face(tile, rnd):
    big = Image.new("RGBA", (TILE * 4, TILE * 4), GOLD_D + (255,))
    d = ImageDraw.Draw(big)
    c = TILE * 2
    r = TILE * 2
    d.ellipse((0, 0, 4 * TILE - 1, 4 * TILE - 1), fill=GOLD_D + (255,))
    d.ellipse((10, 10, 4 * TILE - 11, 4 * TILE - 11), fill=GOLD + (255,))
    d.ellipse((24, 24, 4 * TILE - 25, 4 * TILE - 25), fill=mix(GOLD, GOLD_L, 0.35) + (255,))
    for k in range(16):
        a = k * math.pi / 8
        x0, y0 = c + math.cos(a) * r * 0.42, c + math.sin(a) * r * 0.42
        x1, y1 = c + math.cos(a) * r * 0.78, c + math.sin(a) * r * 0.78
        d.line((x0, y0, x1, y1), fill=GOLD_D + (255,), width=5)
    for k in range(8):
        a = k * math.pi / 4 + math.pi / 8
        x, y = c + math.cos(a) * r * 0.62, c + math.sin(a) * r * 0.62
        d.ellipse((x - 9, y - 9, x + 9, y + 9), fill=GOLD_X + (255,))
        d.ellipse((x - 5, y - 6, x + 3, y + 2), fill=GOLD_L + (255,))
    d.ellipse((c - r * 0.3, c - r * 0.3, c + r * 0.3, c + r * 0.3), fill=GOLD_D + (255,))
    d.ellipse((c - r * 0.24, c - r * 0.24, c + r * 0.24, c + r * 0.24), fill=GOLD + (255,))
    tile.paste(big.resize((TILE, TILE), Image.BOX), (0, 0))


def paint_lacquer(tile, rnd):
    px = tile.load()
    for y in range(TILE):
        k = y / (TILE - 1)
        row = mix(LACQUER_L, LACQUER, min(1, k * 2.4)) if k < 0.42 else mix(LACQUER, LACQUER_D, (k - 0.42) / 0.58)
        for x in range(TILE):
            c = row
            if abs(k - 0.2) < 0.03:
                c = LACQUER_L
            if rnd.random() < 0.04:
                c = shade(c, 0.985)
            px[x, y] = tuple(c) + (255,)


def paint_cord(tile, rnd):
    px = tile.load()
    for y in range(TILE):
        for x in range(TILE):
            a = (x + y) % 6
            c = CORD_L if a < 2 else CORD if a < 4 else CORD_D
            px[x, y] = tuple(c) + (255,)


def paint_iron(tile, rnd):
    px = tile.load()
    for y in range(TILE):
        for x in range(TILE):
            c = (58, 56, 62) if (x // 4 + y // 4) % 2 else (70, 68, 76)
            px[x, y] = c + (255,)


def wado_atlas(L):
    a = Atlas(SIZE, TILE, 4100)
    strip = blade_strip(L)
    a.swatch("blade_hi", paint_rows(strip, 0))
    a.swatch("blade_lo", paint_rows(strip, TILE))
    a.swatch("blade_tip", paint_tip(L))
    a.swatch("edge", paint_steel((236, 240, 247), (252, 253, 255), (214, 220, 230)))
    a.swatch("spine", paint_steel((132, 140, 154), (156, 164, 178), (112, 120, 134)))
    a.swatch("wrap", paint_wrap)
    a.swatch("gold", paint_gold)
    a.swatch("gold_dark", paint_gold_dark)
    a.swatch("habaki", paint_habaki)
    a.swatch("tsuba", paint_tsuba_face)
    a.swatch("lacquer", paint_lacquer)
    a.swatch("cord", paint_cord)
    a.swatch("iron", paint_iron)
    return a, strip


class Blade:
    def __init__(self, g, bone, L, base, w0, w1, t0, t1, sori, segs=8):
        self.g, self.bone, self.L, self.base = g, bone, L, base
        self.w0, self.w1, self.t0, self.t1, self.sori, self.segs = w0, w1, t0, t1, sori, segs

    def width(self, s):
        return self.w0 + (self.w1 - self.w0) * s / self.L

    def thick(self, s):
        return self.t0 + (self.t1 - self.t0) * s / self.L

    def centre(self, s):
        return SPINE * self.sori * (s / self.L) ** 2

    def angle(self, s):
        slope = SPINE * self.sori * 2 * s / self.L ** 2
        return math.degrees(math.atan(slope))

    def side_window(self, s0, s1, frac, flip):
        a = self.g.atlas
        half = self.L / 2
        name, top = ("blade_hi", self.L) if s0 >= half - 1e-6 else ("blade_lo", half)
        y0 = (top - s1) * BLADE_DENS
        h = (s1 - s0) * BLADE_DENS
        c0 = 12 * (1 - frac)
        x0, y0b = a.slots[name]
        u = x0 + (c0 if EDGE < 0 else 0)
        w = 12 * frac
        if (EDGE < 0) == flip:
            return {"uv": [round(u + w, 3), round(y0b + y0, 3)], "uv_size": [round(-w, 3), round(h, 3)]}
        return {"uv": [round(u, 3), round(y0b + y0, 3)], "uv_size": [round(w, 3), round(h, 3)]}

    def piece(self, s0, s1, frac=1.0, ov=0.06):
        sm = (s0 + s1) / 2
        w = self.width(sm)
        t = self.thick(sm)
        wb = w * frac
        zc = self.centre(sm) + SPINE * (w - wb) / 2
        y0 = GRIP_Y + self.base + s0 - ov
        h = s1 - s0 + 2 * ov
        origin = (-t / 2, y0, zc - wb / 2)
        size = (t, h, wb)
        a = self.g.atlas
        edge_face = "north" if EDGE < 0 else "south"
        spine_face = "south" if EDGE < 0 else "north"
        faces = {
            "east": self.side_window(s0, s1, frac, False),
            "west": self.side_window(s0, s1, frac, True),
            edge_face: a.window("edge", t * 6, h * 6),
            spine_face: a.window("spine", t * 6, h * 6),
        }
        piv = (0, GRIP_Y + self.base + sm, self.centre(sm))
        rot = -self.angle(sm)
        self.g.box(self.bone, origin, size, None, faces, rotation=(rot, 0, 0), pivot=piv)

    def build(self, tip=TIP):
        body = self.L - tip
        n = self.segs
        for k in range(n):
            s0, s1 = body * k / n, body * (k + 1) / n
            self.piece(s0, s1)
        self.point(body)

    def point(self, body, ov=0.06):
        a = self.g.atlas
        sm = (body + self.L) / 2
        w = self.width(body)
        t = self.thick(sm)
        y0 = GRIP_Y + self.base + body - ov
        h = self.L - body + ov
        zc = self.centre(sm)
        tx, ty = a.slots["blade_tip"]
        rows = (self.L - body) * BLADE_DENS
        side = {"uv": [tx, ty], "uv_size": [12, round(rows, 3)]}
        mirrored = {"uv": [tx + 12, ty], "uv_size": [-12, round(rows, 3)]}
        east, west = (side, mirrored) if EDGE < 0 else (mirrored, side)
        edge_face = "north" if EDGE < 0 else "south"
        spine_face = "south" if EDGE < 0 else "north"
        faces = {"east": east, "west": west,
                 edge_face: {"uv": [tx + 16, ty], "uv_size": [4, round(rows, 3)]},
                 spine_face: {"uv": [tx + 24, ty], "uv_size": [4, round(rows, 3)]},
                 "up": {"uv": [tx + 32, ty], "uv_size": [4, 12]} if EDGE < 0 else {"uv": [tx + 36, ty], "uv_size": [-4, 12]}}
        piv = (0, GRIP_Y + self.base + sm, zc)
        self.g.box(self.bone, (-t / 2, y0, zc - w / 2), (t, h, w), None, faces, rotation=(-self.angle(sm), 0, 0), pivot=piv)


def ring_box(g, bone, s0, s1, sx, sz, sw, z=0.0, dens=6, faces=None):
    a = g.atlas
    h = s1 - s0
    f = {"east": a.window(sw, sz * dens, h * dens), "west": a.window(sw, sz * dens, h * dens),
         "north": a.window(sw, sx * dens, h * dens), "south": a.window(sw, sx * dens, h * dens),
         "up": a.window(sw, sx * dens, sz * dens), "down": a.window(sw, sx * dens, sz * dens)}
    if faces:
        f.update(faces)
    return g.box(bone, (-sx / 2, GRIP_Y + s0, z - sz / 2), (sx, h, sz), None, f)


def disc_window(a, x0, x1, z0, z1, r):
    tx, ty = a.slots["tsuba"]
    k = TILE / (2 * r)
    return {"uv": [round(tx + (x0 + r) * k, 3), round(ty + (z0 + r) * k, 3)],
            "uv_size": [round((x1 - x0) * k, 3), round((z1 - z0) * k, 3)]}


WADO = {"L": 15.6, "base": 3.55, "w0": 1.46, "w1": 1.06, "t0": 0.42, "t1": 0.3, "sori": 1.05,
        "hilt": (-4.35, 1.8), "hilt_size": (0.86, 1.3), "tsuba_r": 1.75}


def wado_hilt(g, bone):
    a = g.atlas
    s0, s1 = WADO["hilt"]
    hx, hz = WADO["hilt_size"]
    h = s1 - s0
    wx, wy = a.slots["wrap"]
    rows = h * HILT_DENS
    flat_e = {"uv": [wx, wy], "uv_size": [10, round(rows, 3)]}
    flat_w = {"uv": [wx + 32, wy], "uv_size": [10, round(rows, 3)]}
    side_n = {"uv": [wx + 16, wy], "uv_size": [7, round(rows, 3)]}
    side_s = {"uv": [wx + 48, wy], "uv_size": [7, round(rows, 3)]}
    g.box(bone, (-hx / 2, GRIP_Y + s0, -hz / 2), (hx, h, hz), None,
          {"east": flat_e, "west": flat_w, "north": side_n, "south": side_s,
           "up": a.window("gold", hx * 6, hz * 6), "down": a.window("gold", hx * 6, hz * 6)})
    for x, s in ((hx / 2 + 0.02, -1.45), (-hx / 2 - 0.08, -1.05)):
        g.box(bone, (x, GRIP_Y + s, -0.32), (0.06, 0.95, 0.64), None,
              {f: a.window("gold_dark", 2, 6) for f in ("east", "west", "north", "south", "up", "down")})
    ring_box(g, bone, s0 - 0.42, s0 + 0.1, hx + 0.14, hz + 0.14, "gold")
    ring_box(g, bone, s0 - 0.5, s0 - 0.38, hx - 0.1, hz - 0.1, "gold_dark")
    ring_box(g, bone, s1 - 0.06, s1 + 0.34, hx + 0.12, hz + 0.12, "gold")


def wado_guard(g, bone):
    a = g.atlas
    r = WADO["tsuba_r"]
    t0 = WADO["hilt"][1] + 0.32
    ring_box(g, bone, t0 - 0.02, t0 + 0.1, 1.16, 1.62, "gold_dark")
    for sx, sz, th in ((3.0, 2.1, 0.48), (2.5, 2.9, 0.42), (1.7, 3.5, 0.36)):
        c = t0 + 0.1 + 0.24
        s0, s1 = c - th / 2, c + th / 2
        disc_up = disc_window(a, -sx / 2, sx / 2, -sz / 2, sz / 2, r)
        ring_box(g, bone, s0, s1, sx, sz, "gold_dark", faces={"up": disc_up, "down": disc_up})
    top = t0 + 0.1 + 0.48
    ring_box(g, bone, top - 0.02, top + 0.1, 1.16, 1.62, "gold_dark")
    ring_box(g, bone, top + 0.08, WADO["base"] + 0.2, 0.62, 1.62, "habaki")


def wado_sword(g, bone):
    wado_hilt(g, bone)
    wado_guard(g, bone)
    Blade(g, bone, WADO["L"], WADO["base"], WADO["w0"], WADO["w1"], WADO["t0"], WADO["t1"], WADO["sori"]).build()


SAYA_AT = (5.35, 12.9, -2.6)
SAYA_TILT = -32.0
SAYA_LEN = 16.3


def wado_saya(g, bone):
    a = g.atlas
    x, y, z = SAYA_AT
    tx, ty = 0.86, 1.42
    segs = 4
    body0, body1 = 0.48, SAYA_LEN - 0.62
    g.box(bone, (x - (tx + 0.14) / 2, y - (ty + 0.14) / 2, z), (tx + 0.14, ty + 0.14, 0.52), None,
          {f: a.window("gold", 6, 6) for f in ("east", "west", "north", "south", "up", "down")})
    lac = a.slots["lacquer"]
    for k in range(segs):
        z0 = body0 + (body1 - body0) * k / segs
        z1 = body0 + (body1 - body0) * (k + 1) / segs
        drop = 0.55 * ((z0 + z1) / 2 / SAYA_LEN) ** 2
        ang = -math.degrees(math.atan(0.55 * 2 * ((z0 + z1) / 2) / SAYA_LEN ** 2))
        length = z1 - z0 + 0.1
        side = {"uv": [lac[0] + 4 + k * 13, lac[1]], "uv_size": [round(length * 3.4, 2), TILE]}
        g.box(bone, (x - tx / 2, y - ty / 2 - drop, z + z0 - 0.05), (tx, ty, length), None,
              {"east": side, "west": {"uv": [side["uv"][0] + side["uv_size"][0], side["uv"][1]],
                                      "uv_size": [-side["uv_size"][0], TILE]},
               "up": {"uv": [lac[0] + 2, lac[1] + 2], "uv_size": [4, 10]},
               "down": {"uv": [lac[0] + 2, lac[1] + 54], "uv_size": [4, 10]},
               "north": a.window("lacquer", 5, 8), "south": a.window("lacquer", 5, 8)},
              rotation=(ang, 0, 0), pivot=(x, y - drop, z + (z0 + z1) / 2))
    end_drop = 0.55
    g.box(bone, (x - (tx + 0.12) / 2, y - (ty + 0.12) / 2 - end_drop, z + body1 - 0.04), (tx + 0.12, ty + 0.12, 0.6), None,
          {f: a.window("gold", 6, 6) for f in ("east", "west", "north", "south", "up", "down")},
          rotation=(-math.degrees(math.atan(1.1 / SAYA_LEN)), 0, 0), pivot=(x, y - end_drop, z + body1))
    g.box(bone, (x + tx / 2 - 0.02, y - 0.1, z + 2.0), (0.26, 0.48, 0.66), None,
          {f: a.window("lacquer", 3, 3) for f in ("east", "west", "north", "south", "up", "down")})
    g.box(bone, (x - tx / 2 - 0.42, y - 0.3, z + 1.7), (0.5, 0.62, 1.1), None,
          {f: a.window("cord", 5, 5) for f in ("east", "west", "north", "south", "up", "down")})


@lru_cache(maxsize=None)
def gryphon():
    sheet, g = GY.built()
    geo = sheet.json(g)
    settle(geo["minecraft:geometry"][0]["bones"])
    return geo, sheet.img


def sword_model(sid):
    if sid == "gryphon":
        return gryphon()
    g, a = sword_geometry(sid)
    return g.json(), a.img


def sword_geometry(sid="wado_ichimonji", saya=True):
    a, _ = wado_atlas(WADO["L"])
    g = Geo(f"geometry.truepiece.sword_{sid}", a, bounds=(5, 5), offset=(0, 1, 0))
    g.bone("item", None, (0, 24, 0))
    g.by["item"]["binding"] = "q.item_slot_to_bone_name(c.item_slot)"
    g.bone("sword", "item", (0, GRIP_Y, 0))
    wado_sword(g, "sword")
    if saya:
        g.bone("body", None, (0, 24, 0))
        g.bone("saya", "body", SAYA_AT, rotation=(SAYA_TILT, 0, 0))
        wado_saya(g, "saya")
        settle(g.bones)
    return g, a


IP = (-6.0, 15.0, 1.0)
P_RA = (-5.0, 22.0, 0.0)
P_LA = (5.0, 22.0, 0.0)


def vadd(a, b):
    return tuple(x + y for x, y in zip(a, b))


def vsub(a, b):
    return tuple(x - y for x, y in zip(a, b))


def vmul(a, k):
    return tuple(x * k for x in a)


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def norm(a):
    n = math.sqrt(dot(a, a))
    return tuple(x / n for x in a)


def transpose(m):
    return tuple(tuple(m[j][i] for j in range(3)) for i in range(3))


def mmul(a, b):
    return tuple(tuple(sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)) for i in range(3))


def columns(a, b, c):
    return tuple((a[i], b[i], c[i]) for i in range(3))


THIRD_HOLD = ((HOLD_ROT, 0.0, 0.0), tuple(HOLD_POS))


def hold_local(q, hold):
    rot, pos = hold
    r = apply(rot_matrix(*rot), (q[0], q[1] - 24, q[2]))
    return (r[0] + pos[0] + IP[0], r[1] + pos[1] + IP[1], r[2] + pos[2] + IP[2])


def hold_for(m, g):
    r = apply(m, (0, GRIP_Y - 24, 0))
    rot = tuple(round(v, 3) for v in euler_of(m))
    return rot, tuple(round(g[i] - r[i] - IP[i], 3) for i in range(3))


class Grip:
    def __init__(self, hold=THIRD_HOLD):
        self.hold = hold
        m = rot_matrix(*hold[0])
        self.G = hold_local((0, GRIP_Y, 0), hold)
        self.D = apply(m, (0, 1, 0))
        self.E = apply(m, (0, 0, EDGE))
        self.L0 = (-self.G[0], self.G[1], self.G[2])
        self.reach = math.sqrt(dot(vsub(self.G, P_RA), vsub(self.G, P_RA)))

    def tilt(self, arm_m, d, e):
        d = norm(d)
        e = norm(vsub(e, vmul(d, dot(e, d))))
        want = columns(d, e, cross(d, e))
        have = columns(self.D, self.E, cross(self.D, self.E))
        return mmul(mmul(transpose(arm_m), want), transpose(have))

    def offset(self, ri_m):
        g = vsub(self.G, IP)
        return vsub(g, apply(ri_m, g))

    def grip_at(self, arm_m, pivot=P_RA, pos=(0, 0, 0)):
        return vadd(vadd(apply(arm_m, vsub(self.G, P_RA)), pivot), pos)


def wrap(x):
    return (x + 180.0) % 360.0 - 180.0


def flat_angle(v):
    return math.atan2(v[2], v[0])


YAW_SIGN = -1 if apply(rot_matrix(0, 90, 0), (1, 0, 0))[2] < 0 else 1


def aim_arm(v0, want, guess=(0.0, 0.0), rz=0.0):
    u = norm(v0)
    w = apply(transpose(rot_matrix(0, 0, rz)), norm(want))
    A, B = u[1], apply(rot_matrix(90, 0, 0), u)[1]
    R = math.hypot(A, B)
    phi = math.atan2(B, A)
    c = max(-1.0, min(1.0, w[1] / R))
    sols = []
    for sg in (1, -1):
        rx = math.degrees(phi + sg * math.acos(c))
        p = apply(rot_matrix(rx, 0, 0), u)
        if math.hypot(p[0], p[2]) < 1e-6 or math.hypot(w[0], w[2]) < 1e-6:
            ry = guess[1]
        else:
            ry = math.degrees(flat_angle(w) - flat_angle(p)) * YAW_SIGN
        sols.append((wrap(rx), wrap(ry)))
    best = min(sols, key=lambda r: abs(wrap(r[0] - guess[0])) + abs(wrap(r[1] - guess[1])) * 0.5)
    return (best[0], best[1], rz)


def frame_of(d, e):
    d = norm(d)
    e = vsub(e, vmul(d, dot(e, d)))
    if dot(e, e) < 1e-8:
        e = cross(d, (1, 0, 0)) if abs(d[0]) < 0.9 else cross(d, (0, 0, 1))
    e = norm(e)
    return columns(d, e, cross(d, e))


def quat_of(m):
    tr = m[0][0] + m[1][1] + m[2][2]
    if tr > 0:
        k = math.sqrt(tr + 1.0) * 2
        return ((m[2][1] - m[1][2]) / k, (m[0][2] - m[2][0]) / k, (m[1][0] - m[0][1]) / k, 0.25 * k)
    if m[0][0] > m[1][1] and m[0][0] > m[2][2]:
        k = math.sqrt(1.0 + m[0][0] - m[1][1] - m[2][2]) * 2
        return (0.25 * k, (m[0][1] + m[1][0]) / k, (m[0][2] + m[2][0]) / k, (m[2][1] - m[1][2]) / k)
    if m[1][1] > m[2][2]:
        k = math.sqrt(1.0 + m[1][1] - m[0][0] - m[2][2]) * 2
        return ((m[0][1] + m[1][0]) / k, 0.25 * k, (m[1][2] + m[2][1]) / k, (m[0][2] - m[2][0]) / k)
    k = math.sqrt(1.0 + m[2][2] - m[0][0] - m[1][1]) * 2
    return ((m[0][2] + m[2][0]) / k, (m[1][2] + m[2][1]) / k, 0.25 * k, (m[1][0] - m[0][1]) / k)


def mat_of(q):
    x, y, z, w = q
    return ((1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)),
            (2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)),
            (2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)))


def qslerp(a, b, u):
    c = sum(x * y for x, y in zip(a, b))
    if c < 0:
        b, c = tuple(-x for x in b), -c
    if c > 0.9995:
        q = tuple(x + (y - x) * u for x, y in zip(a, b))
    else:
        w = math.acos(c)
        s = math.sin(w)
        q = tuple((math.sin((1 - u) * w) * x + math.sin(u * w) * y) / s for x, y in zip(a, b))
    n = math.sqrt(sum(x * x for x in q))
    return tuple(x / n for x in q)


def blend_frames(a, b, u):
    m = mat_of(qslerp(quat_of(frame_of(a["blade"], a["edge"])), quat_of(frame_of(b["blade"], b["edge"])), u))
    return (m[0][0], m[1][0], m[2][0]), (m[0][1], m[1][1], m[2][1])


S_LEFT = (-5.2, -2.9, -3.8)


def left_on_hilt(grip, x, d, guess, span=S_LEFT):
    v0 = vsub(grip.L0, P_LA)
    reach = math.sqrt(dot(v0, v0))
    w = vsub(x, P_LA)
    b, c = dot(w, d), dot(w, w) - reach * reach
    cands = []
    if b * b - c >= 0:
        r = math.sqrt(b * b - c)
        cands = [s for s in (-b - r, -b + r) if span[0] <= s <= span[1]]
    if cands:
        s = min(cands, key=lambda v: abs(v - span[2]))
    else:
        s = min((span[0], span[1], span[2]), key=lambda v: abs(math.sqrt(dot(vadd(w, vmul(d, v)), vadd(w, vmul(d, v)))) - reach))
    target = vadd(x, vmul(d, s))
    rot = aim_arm(v0, vsub(target, P_LA), guess)
    miss = abs(math.sqrt(dot(vsub(target, P_LA), vsub(target, P_LA))) - reach)
    return rot, s, miss


BODY_BONES = ("root", "waist", "body", "head", "rightLeg", "leftLeg")
STANCE_BLEND = "(v.is_first_person || q.is_swimming || q.is_riding || q.is_sleeping || q.is_gliding) ? 0.0 : 1.0"


def lerp3(a, b, u):
    return tuple(x + (y - x) * u for x, y in zip(a, b))


def prepare(keys, grip):
    out = []
    v0 = vsub(grip.G, P_RA)
    prev_ra = (0.0, 0.0, 0.0)
    prev_la = (0.0, 0.0, 0.0)
    for t, ease, pose in keys:
        p = dict(pose)
        ra = p.get("ra", (0.0, 0.0, 0.0))
        if isinstance(ra, tuple) and len(ra) == 2 and ra[0] == "dir":
            ra = aim_arm(v0, ra[1], prev_ra[:2])
        elif isinstance(ra, tuple) and len(ra) == 2 and ra[0] == "both":
            ra = both_hands(grip, ra[1], p["blade"], prev_ra[:2])
        ra = unwrap(prev_ra, tuple(ra))
        la = unwrap(prev_la, tuple(p.get("la", (0.0, 0.0, 0.0))))
        p["ra"], p["la"] = ra, la
        prev_ra, prev_la = ra, la
        p.setdefault("blade", grip_dir(grip, ra))
        p.setdefault("edge", (0.0, -1.0, 0.0))
        p.setdefault("two", 0.0)
        p.setdefault("drop", 0.0)
        out.append((t, ease, p))
    return out


def both_hands(grip, hint, blade, guess):
    v0 = vsub(grip.G, P_RA)
    base = aim_arm(v0, hint, guess)
    best = None
    for dx in range(-30, 31, 3):
        for dy in range(-36, 37, 3):
            ra = (base[0] + dx, base[1] + dy, 0.0)
            m = rot_matrix(*ra)
            x = grip.grip_at(m)
            _, s, miss = left_on_hilt(grip, x, norm(blade), (0.0, 0.0))
            gap = clear_of_body(x, norm(blade))
            score = miss * 4 + (abs(dx) + abs(dy)) * 0.02 + gap
            if best is None or score < best[0]:
                best = (score, ra)
    return best[1]


def clear_of_body(x, d):
    worst = 0.0
    for k in range(-6, 3):
        q = vadd(x, vmul(d, k))
        if -4.6 < q[0] < 4.6 and 11.5 < q[1] < 24.5 and -2.8 < q[2] < 2.8:
            worst += 1.0
    return worst


def grip_dir(grip, ra):
    return apply(rot_matrix(*ra), grip.D)


def pose_at(keys, t):
    for (t0, _, a), (t1, ease, b) in zip(keys, keys[1:]):
        if t0 <= t <= t1:
            u = EASE[ease]((t - t0) / (t1 - t0)) if t1 > t0 else 1.0
            break
    else:
        a = b = keys[-1][2]
        u = 1.0
    out = {}
    for k in BODY_BONES:
        out[k] = lerp3(a.get(k, (0, 0, 0)), b.get(k, (0, 0, 0)), u)
    for k in ("ra", "la"):
        out[k] = lerp3(a[k], b[k], u)
    out["drop"] = a["drop"] + (b["drop"] - a["drop"]) * u
    out["two"] = a["two"] + (b["two"] - a["two"]) * u
    out["blade"], out["edge"] = blend_frames(a, b, u)
    return out


def solve(pose, grip, prev=None):
    ra_m = rot_matrix(*pose["ra"])
    ri_m = grip.tilt(ra_m, pose["blade"], pose["edge"])
    ri = euler_of(ri_m)
    if prev:
        ri = unwrap(prev["ri"], ri)
    la = pose["la"]
    miss = 0.0
    if pose["two"] > 0.5:
        fix = refine(grip, pose, prev["fix"] if prev and "fix" in prev else (0.0, 0.0))
        pose["fix"] = fix
        pose["ra"] = (pose["ra"][0] + fix[0], pose["ra"][1] + fix[1], pose["ra"][2])
        ra_m = rot_matrix(*pose["ra"])
        ri_m = grip.tilt(ra_m, pose["blade"], pose["edge"])
        ri = euler_of(ri_m)
        if prev:
            ri = unwrap(prev["ri"], ri)
    if pose["two"] > 1e-3:
        x = grip.grip_at(ra_m)
        guess = prev["la_ik"] if prev and "la_ik" in prev else la
        ik, _, miss = left_on_hilt(grip, x, norm(pose["blade"]), guess)
        ik = unwrap(la, ik)
        la = lerp3(la, ik, pose["two"])
        pose["la_ik"] = ik
        miss *= pose["two"]
    pose["ri"], pose["ri_pos"], pose["la_out"], pose["miss"] = ri, grip.offset(ri_m), la, miss
    return pose


def refine(grip, pose, start):
    d = norm(pose["blade"])

    def cost(f):
        m = rot_matrix(pose["ra"][0] + f[0], pose["ra"][1] + f[1], pose["ra"][2])
        _, _, miss = left_on_hilt(grip, grip.grip_at(m), d, (0.0, 0.0))
        return miss * miss * 4 + (f[0] * f[0] + f[1] * f[1]) * 0.002

    f = list(start)
    best = cost(f)
    step = 4.0
    while step > 0.2:
        moved = False
        for i in range(2):
            for sg in (1, -1):
                g = list(f)
                g[i] += sg * step
                c = cost(g)
                if c < best:
                    best, f, moved = c, g, True
        if not moved:
            step /= 2
    return tuple(f)


def frames_of(length):
    return [round(i / FPS, 3) for i in range(int(round(length * FPS)) + 1)]


def sword_anim(keys, length, grip, blend=TP, loop=False, report=None):
    keys = prepare(keys, grip)
    bones = {}
    prev = None
    worst = 0.0
    for t in frames_of(length):
        pose = solve(pose_at(keys, t), grip, prev)
        prev = pose
        worst = max(worst, pose["miss"])
        k = str(t)
        for b in BODY_BONES:
            bones.setdefault(b, {}).setdefault("rotation", {})[k] = rot_keys(pose[b], (0, 0), b == "body")
        bones["root"].setdefault("position", {})[k] = [0, round(pose["drop"], 2), 0]
        bones.setdefault("rightArm", {}).setdefault("rotation", {})[k] = rot_keys(pose["ra"], (0, 0), True)
        bones.setdefault("leftArm", {}).setdefault("rotation", {})[k] = rot_keys(pose["la_out"], (0, 0), True)
        bones.setdefault("rightItem", {}).setdefault("rotation", {})[k] = [round(v, 2) for v in pose["ri"]]
        bones["rightItem"].setdefault("position", {})[k] = [round(v, 3) for v in pose["ri_pos"]]
    for b in list(bones):
        for ch in list(bones[b]):
            vals = bones[b][ch].values()
            if all(isinstance(v, (int, float)) and abs(v) < 0.005 for vv in vals for v in vv):
                del bones[b][ch]
        if not bones[b]:
            del bones[b]
    if report is not None:
        report.append(worst)
    out = {"animation_length": length, "bones": bones}
    if blend is not None:
        out["blend_weight"] = blend
    if loop:
        out["loop"] = "hold_on_last_frame" if loop == "hold" else True
    return out


FP_ARM_REST, FP_POS_REST = FP_REST["rightArm"]


def view_point(v):
    return (v[0], FP_EYE + v[1], v[2])


def fp_frame(at, to, up=(0, 1, 0)):
    p, t = view_point(at), view_point(to)
    d = norm(vsub(t, p))
    f = norm(vsub(up, vmul(d, dot(up, d))))
    return columns(cross(d, f), vmul(d, -1), vmul(f, -1)), p


def first_hold(blade, edge):
    arm = rot_matrix(*FP_ARM_REST)
    d = apply(transpose(arm), norm(blade))
    e = apply(transpose(arm), norm(edge))
    e = norm(vsub(e, vmul(d, dot(e, d))))
    pole = columns((1, 0, 0), (0, 1, 0), (0, 0, 1))
    want = columns(cross(e, d) if EDGE < 0 else cross(d, e), d, vmul(e, EDGE))
    m = mmul(want, transpose(pole))
    return hold_for(m, Grip().G)


def fp_channels(m, p, arm, rest_rot, rest_pos, prev=None):
    e = euler_of(m)
    if prev is not None:
        e = unwrap(prev, e)
    piv = PIVOT[arm]
    pos = tuple(p[i] - piv[i] for i in range(3))
    return e, tuple(e[i] - rest_rot[i] for i in range(3)), tuple(pos[i] - rest_pos[i] for i in range(3))


def fp_pose_at(keys, t):
    for (t0, _, a), (t1, ease, b) in zip(keys, keys[1:]):
        if t0 <= t <= t1:
            u = EASE[ease]((t - t0) / (t1 - t0)) if t1 > t0 else 1.0
            break
    else:
        a = b = keys[-1][2]
        u = 1.0
    out = {}
    for k in ("at", "to", "up"):
        out[k] = lerp3(a["ra"][i_of(k)], b["ra"][i_of(k)], u)
    out["blade"], out["edge"] = blend_frames(a, b, u)
    out["two"] = a.get("two", 0.0) + (b.get("two", 0.0) - a.get("two", 0.0)) * u
    if "la" in a or "la" in b:
        la_a, la_b = a.get("la", b.get("la")), b.get("la", a.get("la"))
        out["la"] = tuple(lerp3(x, y, u) for x, y in zip(la_a, la_b))
    return out


def i_of(k):
    return ("at", "to", "up").index(k)


FP_SHOULDER = (11.0, -11.0, -1.0)


def fp_hand(hand):
    u = norm(vsub(hand, FP_SHOULDER))
    return (vsub(hand, vmul(u, 8.68)), vadd(hand, vmul(u, 10.0)))


def fp_keys(keys):
    out = []
    for t, ease, pose in keys:
        p = dict(pose)
        if "hand" in p:
            p["ra"] = fp_hand(p.pop("hand"))
        at, to, *up = p["ra"]
        p["ra"] = (at, to, up[0] if up else (0, 1, 0))
        if "la" in p:
            at, to, *up = p["la"]
            p["la"] = (at, to, up[0] if up else (0, 1, 0))
        out.append((t, ease, p))
    return out


def sword_fp(keys, length, grip, loop=False):
    keys = fp_keys(keys)
    bones = {}
    prev = {}
    for t in frames_of(length):
        pose = fp_pose_at(keys, t)
        m, p = fp_frame(pose["at"], pose["to"], pose["up"])
        e, rot, pos = fp_channels(m, p, "rightArm", FP_ARM_REST, FP_POS_REST, prev.get("ra"))
        prev["ra"] = e
        d, ed = pose["blade"], pose["edge"]
        ri_m = grip.tilt(m, d, ed)
        ri = euler_of(ri_m)
        if "ri" in prev:
            ri = unwrap(prev["ri"], ri)
        prev["ri"] = ri
        k = str(t)
        bones.setdefault("rightArm", {}).setdefault("rotation", {})[k] = [round(v, 2) for v in rot]
        bones["rightArm"].setdefault("position", {})[k] = [round(v, 3) for v in pos]
        bones.setdefault("rightItem", {}).setdefault("rotation", {})[k] = [round(v, 2) for v in ri]
        bones["rightItem"].setdefault("position", {})[k] = [round(v, 3) for v in grip.offset(ri_m)]
        if pose["two"] > 1e-3 or "la" in pose:
            if "la" in pose:
                lm, lp = fp_frame(*pose["la"])
            else:
                lm, lp = fp_frame(mirror_view(pose["at"]), mirror_view(pose["to"]), mirror_view(pose["up"]))
            if pose["two"] > 1e-3:
                x = vadd(p, apply(m, vsub(grip.G, P_RA)))
                hilt = vadd(x, vmul(norm(d), S_LEFT[2]))
                on = vsub(hilt, apply(lm, vsub(grip.L0, P_LA)))
                lp = lerp3(lp, on, pose["two"]) if "la" in pose else on
            e2, rot2, pos2 = fp_channels(lm, lp, "leftArm", (0, 0, 0), (0, 0, 0), prev.get("la"))
            prev["la"] = e2
            bones.setdefault("leftArm", {}).setdefault("rotation", {})[k] = [round(v, 2) for v in rot2]
            bones["leftArm"].setdefault("position", {})[k] = [round(v, 3) for v in pos2]
    out = {"animation_length": length, "blend_weight": FIRST, "bones": bones}
    if loop:
        out["loop"] = "hold_on_last_frame" if loop == "hold" else True
    return out


def mirror_view(v):
    return (-v[0], v[1], v[2])


STANCE_K = "math.clamp(q.modified_move_speed*3.5,0.0,1.0)"


def static_pose(pose, grip):
    return solve(pose_at(prepare([(0.0, "lin", pose)], grip), 0.0), grip)


def blend_expr(va, vb, solid=None, extra=""):
    k, i = STANCE_K, f"(1.0-{STANCE_K})"
    if solid == "both":
        head = "-this"
        body = f"{va:+.2f}" + (f"{vb - va:+.2f}*{k}" if abs(vb - va) > 0.005 else "")
    elif solid == "idle":
        head = f"-this*{i}"
        body = f"{va:+.2f}*{i}" + (f"{vb:+.2f}*{k}" if abs(vb) > 0.005 else "")
    else:
        if abs(vb - va) < 0.005 and not extra:
            return round(va, 3)
        head = ""
        body = f"{va:+.2f}" + (f"{vb - va:+.2f}*{k}" if abs(vb - va) > 0.005 else "")
    return (head + body + extra).lstrip("+")


def stance_anim(idle, walk, grip, breath=1.1):
    a, b = static_pose(idle, grip), static_pose(walk, grip)
    i = f"(1.0-{STANCE_K})"
    sway = f"+math.sin(q.life_time*110.0)*{breath:.2f}*{i}"
    bones = {}

    def put(bone, ch, va, vb, solid=None, extra=("", "", "")):
        vals = [blend_expr(va[n], vb[n], solid, extra[n]) for n in range(3)]
        if all(isinstance(v, (int, float)) and abs(v) < 0.005 for v in vals):
            return
        bones.setdefault(bone, {})[ch] = vals

    put("body", "rotation", a["body"], b["body"], None, (sway, "", ""))
    put("head", "rotation", a["head"], b["head"], None, (sway.replace("+math", "-math"), "", ""))
    put("waist", "rotation", a["waist"], b["waist"])
    put("rightLeg", "rotation", a["rightLeg"], b["rightLeg"])
    put("leftLeg", "rotation", a["leftLeg"], b["leftLeg"])
    put("rightArm", "rotation", a["ra"], b["ra"], "both")
    put("leftArm", "rotation", a["la_out"], b["la_out"], "idle")
    put("rightItem", "rotation", a["ri"], b["ri"])
    put("rightItem", "position", a["ri_pos"], b["ri_pos"])
    put("root", "position", (0, a["drop"], 0), (0, b["drop"], 0))
    return {"animation_length": 1.0, "loop": True, "blend_weight": STANCE_BLEND, "bones": bones}


def stance_fp(pose, grip, bob=0.7):
    a = sword_fp([(0.0, "lin", pose)], 0.05, grip)
    bones = {}
    for bone, chans in a["bones"].items():
        for ch, keys in chans.items():
            v = keys["0.0"]
            if bone == "rightArm" and ch == "rotation":
                v = [f"{v[0]:.2f}+math.sin(q.life_time*90.0)*{bob:.2f}", v[1], v[2]]
            bones.setdefault(bone, {})[ch] = v
    return {"animation_length": 1.0, "loop": True, "blend_weight": FIRST, "bones": bones}


def head_up(pose):
    p = dict(pose)
    w = p.get("waist", (0, 0, 0))[0]
    h = p.get("head", (0, 0, 0))
    p["head"] = (h[0] - 0.8 * w, h[1], h[2])
    return p


def keyed(keys):
    return [(t, e, head_up(p)) for t, e, p in keys]


W_IDLE = {"ra": ("both", (0.45, -0.55, -0.7)), "blade": (0.06, 0.5, -0.86), "edge": (0, -1, 0), "two": 1.0,
          "rightLeg": (-14, 0, 3), "leftLeg": (12, 0, -3), "body": (0, -6, 0), "head": (0, 6, 0), "drop": -0.36}
W_WALK = {"ra": ("dir", (-0.1, -0.95, -0.28)), "blade": (-0.25, -0.45, 0.86), "edge": (0, -1, 0), "two": 0.0, "la": (0, 0, -4)}
W_FP = {"hand": (6, -6, 11), "blade": (-0.45, 0.8, 0.4), "edge": (0.2, -0.4, 1)}
K1_WIND = {"ra": ("both", (-0.15, 0.75, -0.55)), "blade": (-0.3, 0.7, 0.65), "edge": (0, 0.35, -1), "two": 1.0,
           "body": (0, 22, 0), "head": (0, -22, 0), "waist": (-4, 0, 0), "rightLeg": (-10, 0, 3), "leftLeg": (10, 0, -3),
           "drop": -0.3}
K1_CUT = {"ra": ("both", (0.55, -0.6, -0.55)), "blade": (0.7, -0.4, -0.6), "edge": (0.5, -1, 0.2), "two": 1.0,
          "body": (0, -26, 0), "head": (0, 26, 0), "waist": (12, 0, 0), "rightLeg": (-22, 0, 4), "leftLeg": (14, 0, -4),
          "drop": -0.9}
K2_WIND = {"ra": ("both", (0.5, -0.7, -0.45)), "blade": (0.5, -0.55, 0.65), "edge": (0, 0.7, -0.7), "two": 1.0,
           "body": (0, -26, 0), "head": (0, 26, 0), "waist": (10, 0, 0), "rightLeg": (-12, 0, 3), "leftLeg": (12, 0, -3),
           "drop": -0.6}
K2_CUT = {"ra": ("both", (-0.3, 0.65, -0.65)), "blade": (-0.55, 0.7, 0.45), "edge": (-0.2, 1, 0.3), "two": 1.0,
          "body": (0, 24, 0), "head": (0, -24, 0), "waist": (-6, 0, 0), "rightLeg": (-18, 0, 4), "leftLeg": (10, 0, -3),
          "drop": -0.4}
K3_WIND = {"ra": ("both", (0.6, -0.35, -0.6)), "blade": (0.6, 0.08, 0.8), "edge": (-0.4, 0, -1), "two": 1.0,
           "body": (0, -36, 0), "head": (0, 36, 0), "waist": (6, 0, 0), "rightLeg": (-8, 0, 3), "leftLeg": (8, 0, -3),
           "drop": -0.5}
K3_CUT = {"ra": ("dir", (-0.8, -0.05, -0.6)), "blade": (-0.85, 0.08, 0.5), "edge": (0.4, 0, 1), "two": 0.0,
          "la": (30, 0, -24), "body": (0, 32, 0), "head": (0, -32, 0), "waist": (14, 0, 0), "rightLeg": (-30, 0, 4),
          "leftLeg": (22, 0, -4), "drop": -1.4}
L_DRAW = {"ra": ("both", (0.6, -0.75, -0.25)), "blade": (0.35, -0.3, 0.88), "edge": (0, 1, 0), "two": 1.0,
          "body": (0, -30, 0), "head": (0, 30, 0), "waist": (22, 0, 0), "rightLeg": (-34, 0, 6), "leftLeg": (30, 0, -6),
          "drop": -2.4}
L_CUT = {"ra": ("dir", (-0.85, 0.0, -0.5)), "blade": (-0.75, 0.05, 0.65), "edge": (0.5, 0, 1), "two": 0.0,
         "la": (40, 0, -30), "body": (0, 38, 0), "head": (0, -38, 0), "waist": (16, 0, 0), "rightLeg": (-40, 0, 6),
         "leftLeg": (34, 0, -6), "drop": -2.2}
P_WIND = {"ra": ("both", (-0.2, 0.85, -0.45)), "blade": (-0.25, 0.35, 0.9), "edge": (0, 1, 0), "two": 1.0,
          "body": (0, 34, 0), "head": (0, -34, 0), "waist": (-6, 0, 0), "rightLeg": (-12, 0, 4), "leftLeg": (12, 0, -4),
          "drop": -0.6}
P_CUT = {"ra": ("both", (0.55, -0.55, -0.6)), "blade": (0.75, -0.3, -0.58), "edge": (0.4, -1, 0), "two": 1.0,
         "body": (0, -32, 0), "head": (0, 32, 0), "waist": (18, 0, 0), "rightLeg": (-30, 0, 4), "leftLeg": (24, 0, -4),
         "drop": -1.4}
B_CROUCH = {"ra": ("both", (0.3, -0.75, -0.55)), "blade": (0.1, 0.2, -0.97), "edge": (0, -1, 0), "two": 1.0,
            "waist": (24, 0, 0), "rightLeg": (-20, 0, 2), "leftLeg": (-20, 0, -2), "drop": -2.0}
B_UP = {"ra": ("both", (0.1, 0.95, -0.25)), "blade": (0.05, 0.6, 0.8), "edge": (0, 0.2, -1), "two": 1.0,
        "waist": (-10, 0, 0), "rightLeg": (-30, 0, 4), "leftLeg": (20, 0, -4), "drop": 0.0}
B_CUT = {"ra": ("both", (0.25, -0.8, -0.55)), "blade": (0.05, -0.55, -0.83), "edge": (0, -1, 0.3), "two": 1.0,
         "waist": (34, 0, 0), "rightLeg": (-34, 0, 4), "leftLeg": (26, 0, -4), "drop": -2.6}

F1_WIND = {"hand": (9, -2, 10), "blade": (0.1, 0.95, 0.3), "edge": (-0.5, 0, 0.8)}
F1_CUT = {"hand": (-2, -6.5, 12), "blade": (-0.88, -0.25, 0.4), "edge": (-0.4, -0.9, 0)}
F2_WIND = {"hand": (-4, -7.5, 11), "blade": (-0.8, -0.45, 0.4), "edge": (0.2, 1, 0)}
F2_CUT = {"hand": (9, -2, 11), "blade": (0.55, 0.78, 0.3), "edge": (0.3, 0.8, -0.2)}
F3_WIND = {"hand": (-3, -6, 11), "blade": (-0.92, 0.1, 0.38), "edge": (0.4, 0, 0.9)}
F3_CUT = {"hand": (8, -5, 12), "blade": (0.85, 0.25, 0.45), "edge": (0, 0, -1)}
FL_DRAW = {"hand": (-1, -7.5, 11), "blade": (-0.85, -0.2, 0.48), "edge": (0, 1, 0)}
FL_CUT = {"hand": (8, -4.5, 12), "blade": (0.85, 0.3, 0.45), "edge": (0, 0, -1)}
FP_WIND = {"hand": (9, -1, 9), "blade": (0.25, 0.92, 0.3), "edge": (-0.6, 0, 0.8)}
FP_CUT = {"hand": (-2, -7, 12), "blade": (-0.85, -0.35, 0.4), "edge": (-0.4, -0.9, 0)}
FB_UP = {"hand": (3, 0, 10), "blade": (-0.1, 0.97, 0.22), "edge": (0, 0, 1)}
FB_CUT = {"hand": (2, -5.5, 13), "blade": (-0.25, -0.3, 0.92), "edge": (0, -1, -0.5)}

WADO_ANIMS = {
    "stance": (W_IDLE, W_WALK, W_FP),
    "slash1": ([(0.0, "lin", W_IDLE), (0.08, "io", K1_WIND), (0.17, "out", K1_CUT), (0.3, "lin", K1_CUT), (0.46, "io", W_IDLE)],
               [(0.0, "lin", W_FP), (0.08, "io", F1_WIND), (0.17, "out", F1_CUT), (0.3, "lin", F1_CUT), (0.46, "io", W_FP)], 0.46),
    "slash2": ([(0.0, "lin", W_IDLE), (0.08, "io", K2_WIND), (0.17, "out", K2_CUT), (0.3, "lin", K2_CUT), (0.46, "io", W_IDLE)],
               [(0.0, "lin", W_FP), (0.08, "io", F2_WIND), (0.17, "out", F2_CUT), (0.3, "lin", F2_CUT), (0.46, "io", W_FP)], 0.46),
    "slash3": ([(0.0, "lin", W_IDLE), (0.1, "io", K3_WIND), (0.21, "out", K3_CUT), (0.42, "lin", K3_CUT), (0.62, "io", W_IDLE)],
               [(0.0, "lin", W_FP), (0.1, "io", F3_WIND), (0.21, "out", F3_CUT), (0.42, "lin", F3_CUT), (0.62, "io", W_FP)], 0.62),
    "wado_lion": ([(0.0, "lin", W_IDLE), (0.22, "io", L_DRAW), (0.3, "out", L_CUT), (0.7, "lin", L_CUT), (1.0, "io", W_IDLE)],
                  [(0.0, "lin", W_FP), (0.22, "io", FL_DRAW), (0.3, "out", FL_CUT), (0.7, "lin", FL_CUT), (1.0, "io", W_FP)], 1.0),
    "wado_phoenix": ([(0.0, "lin", W_IDLE), (0.2, "io", P_WIND), (0.3, "out", P_CUT), (0.6, "lin", P_CUT), (0.9, "io", W_IDLE)],
                     [(0.0, "lin", W_FP), (0.2, "io", FP_WIND), (0.3, "out", FP_CUT), (0.6, "lin", FP_CUT), (0.9, "io", W_FP)], 0.9),
    "wado_blaze": ([(0.0, "lin", W_IDLE), (0.12, "io", B_CROUCH), (0.3, "out", B_UP), (0.45, "lin", B_UP), (0.55, "in", B_CUT),
                    (0.85, "lin", B_CUT), (1.05, "io", W_IDLE)],
                   [(0.0, "lin", W_FP), (0.12, "io", W_FP), (0.3, "out", FB_UP), (0.45, "lin", FB_UP), (0.55, "in", FB_CUT),
                    (0.85, "lin", FB_CUT), (1.05, "io", W_FP)], 1.05),
}
FP_HOLDS = {"wado_ichimonji": first_hold((-0.3, 0.55, 0.75), (0, -0.2, 1)), "gryphon": first_hold((-0.55, 0.6, 0.58), (-0.2, -0.6, 0.77))}
ANIMS = {"wado_ichimonji": WADO_ANIMS, "gryphon": GA.ANIMS}
IDLES = {"gryphon": GA.IDLES}
SPINS = {"gryphon": GA.SPINS}


def sword_animations(sid, report=None):
    prefix, anims, spins = SWORDS[sid]["anim"], ANIMS[sid], SPINS.get(sid, {})
    third, first = Grip(THIRD_HOLD), Grip(FP_HOLDS[sid])
    out = {}
    idle, walk, fp = anims["stance"]
    out[f"animation.truepiece.player.{prefix}_stance"] = stance_anim(head_up(idle), head_up(walk), third)
    out[f"animation.truepiece.player.{prefix}_stance.fp"] = stance_fp(fp, first)
    for name, val in anims.items():
        if name == "stance":
            continue
        tp, fpk, length = val
        key = name if name.startswith(prefix + "_") else f"{prefix}_{name}"
        body = sword_anim(keyed(tp), length, third, report=report)
        out[f"animation.truepiece.player.{key}"] = unspin(body, spins[name]) if name in spins else body
        out[f"animation.truepiece.player.{key}.fp"] = sword_fp(fpk, length, first)
    for name, (tp, fpk, length) in IDLES.get(sid, {}).items():
        out[f"animation.truepiece.player.{prefix}_{name}"] = sword_anim(keyed(tp), length, third, blend=STANCE_BLEND, loop="hold", report=report)
        out[f"animation.truepiece.player.{prefix}_{name}.fp"] = sword_fp(fpk, length, first, loop="hold")
    return out


def attachable_anims(sid):
    third_rot, third_pos = THIRD_HOLD
    first_rot, first_pos = FP_HOLDS[sid]
    return {
        f"animation.truepiece.sword.{sid}.third": {"loop": True, "bones": {
            "item": {"position": list(third_pos), "rotation": list(third_rot)}}},
        f"animation.truepiece.sword.{sid}.first": {"loop": True, "bones": {
            "item": {"position": list(first_pos), "rotation": list(first_rot)}}},
    }


SAYA_HIDE = {"animation.truepiece.sword.saya_hide": {"loop": True, "bones": {"saya": {"scale": 0}}}}


HAKI = ("gryphon",)


def attachable(iid, sid):
    lit = sid in HAKI
    tex, geo = {"default": f"textures/models/truepiece/sword_{sid}"}, {"default": f"geometry.truepiece.sword_{sid}"}
    return {"format_version": "1.10.0", "minecraft:attachable": {"description": {
        "identifier": f"truepiece:{iid}",
        "materials": {"default": "entity_alphatest", **({"haki": "entity_alphablend"} if lit else {})},
        "textures": {**tex, **({"haki": f"textures/models/truepiece/{sid}_haki"} if lit else {})},
        "geometry": {**geo, **({"haki": f"geometry.truepiece.{sid}_haki"} if lit else {})},
        "animations": {"third": f"animation.truepiece.sword.{sid}.third", "first": f"animation.truepiece.sword.{sid}.first",
                       "saya": "animation.truepiece.sword.saya_hide", **({"haki": f"animation.truepiece.sword.{sid}.haki"} if lit else {})},
        "scripts": {"animate": [{"third": "!c.is_first_person"}, {"first": "c.is_first_person"},
                                {"saya": "c.is_first_person || c.item_slot != 'main_hand'"}, *(["haki"] if lit else [])]},
        "render_controllers": ["controller.render.truepiece.default", *(["controller.render.truepiece.haki_edge"] if lit else [])]}}}


def item_file(iid, comps, category="none", group=None):
    cat = {"category": category}
    if group:
        cat["group"] = group
    wjson(BP / "items" / f"{iid}.json", {"format_version": ITEM_FORMAT, "minecraft:item": {
        "description": {"identifier": f"truepiece:{iid}", "menu_category": cat},
        "components": {"minecraft:icon": {"textures": {"default": f"truepiece_{iid}"}}, **comps}}})


def sword_name(sid):
    sw = SWORDS[sid]
    return f"{sw['color']}{sw['name']}"


def items():
    for sid, sw in SWORDS.items():
        dmg = GRADES[sw["grade"]][2]
        tags = ["truepiece:blade", tag_of(sid)]
        item_file(sid, {
            "minecraft:display_name": {"value": f"{sword_name(sid)}§r\n{grade_line(sid)}\n§7{sw['lore']}\n§8Hit: slash · Crouch: next skill · Use: cast it"},
            "minecraft:max_stack_size": 1,
            "minecraft:hand_equipped": {"value": True},
            "minecraft:damage": {"value": dmg},
            "minecraft:use_modifiers": {"use_duration": 0.25, "movement_modifier": 1.0},
            "minecraft:can_destroy_in_creative": False,
            "minecraft:tags": {"tags": ["truepiece:sword", *tags]},
        }, category="equipment", group="minecraft:itemGroup.name.sword")
        wjson(RP / "attachables" / f"{sid}.json", attachable(sid, sid))


GLOW = (150, 226, 255)
CORE = (250, 253, 255)


def paint_glow(col, alpha):
    def p(tile, rnd):
        px = tile.load()
        for y in range(TILE):
            for x in range(TILE):
                k = rnd.uniform(-0.06, 0.06)
                px[x, y] = tuple(clamp(int(c * (1 + k))) for c in col) + (alpha,)
    return p


def slash_fx():
    a = Atlas(128, 64, 4150)
    a.swatch("core", paint_glow(CORE, 235))
    a.swatch("glow", paint_glow(GLOW, 120))
    g = Geo("geometry.truepiece.slash", a, bounds=(7, 3), offset=(0, 0.5, 0))
    g.bone("root", None, (0, 8, 0))
    g.bone("arc", "root", (0, 8, 0))
    R, n, span = 22.0, 22, 150.0
    for k in range(n):
        a0 = math.radians(-span / 2 + span * k / n)
        a1 = math.radians(-span / 2 + span * (k + 1) / n)
        am = (a0 + a1) / 2
        f = math.cos(am / math.radians(span / 2) * math.pi / 2) ** 0.8
        for sw, w, h, out in (("glow", 0.5 + 5.0 * f, 0.3 + 2.8 * f, 0.6), ("core", 0.2 + 2.5 * f, 0.15 + 1.1 * f, 0.0)):
            r = R + out - w / 2
            cx, cz = math.sin(am) * r, R - 8 - math.cos(am) * r - 14
            arc = 2 * (R + out) * math.sin((a1 - a0) / 2) + 0.35
            g.box("arc", (cx - arc / 2, 8 - h / 2, cz - w / 2), (arc, h, w), sw,
                  rotation=(0, -math.degrees(am), 0), pivot=(cx, 8, cz))
    wjson(RP / "models" / "entity" / "slash.geo.json", g.json(), compact=True)
    save(a.img, RP / "textures" / "entity" / "truepiece" / "slash.png")
    wjson(RP / "entity" / "slash.entity.json", {"format_version": "1.10.0", "minecraft:client_entity": {"description": {
        "identifier": "truepiece:slash",
        "materials": {"default": "entity_alphablend"},
        "textures": {"default": "textures/entity/truepiece/slash"},
        "geometry": {"default": "geometry.truepiece.slash"},
        "animations": {"fly": "animation.truepiece.slash.fly"},
        "scripts": {"scale": "q.property('truepiece:size')", "animate": ["fly"]},
        "render_controllers": ["controller.render.truepiece.default"]}}})
    wjson(BP / "entities" / "slash.json", {"format_version": ENTITY_FORMAT, "minecraft:entity": {
        "description": {"identifier": "truepiece:slash", "is_spawnable": False, "is_summonable": True,
                        "properties": {"truepiece:size": {"type": "float", "range": [0.25, 8.0], "default": 1.0, "client_sync": True},
                                       "truepiece:roll": {"type": "float", "range": [-180.0, 180.0], "default": 0.0,
                                                          "client_sync": True}}},
        "components": {
            "minecraft:type_family": {"family": ["truepiece_fx", "inanimate"]},
            "minecraft:collision_box": {"width": 0.25, "height": 0.25},
            "minecraft:physics": {"has_gravity": False, "has_collision": False},
            "minecraft:damage_sensor": {"triggers": [{"deals_damage": "no"}]},
            "minecraft:health": {"value": 1, "max": 1},
            "minecraft:fire_immune": {},
            "minecraft:knockback_resistance": {"value": 1.0},
            "minecraft:breathable": {"breathes_air": True, "breathes_water": True, "suffocate_time": 0},
        }}})
    return {"animation.truepiece.slash.fly": {"loop": True, "bones": {
        "root": {"rotation": ["0", "0", "q.property('truepiece:roll')"]},
        "arc": {"rotation": ["0", "0", "math.sin(q.life_time * 900) * 3"],
                "scale": ["1 + q.life_time * 0.9 + math.sin(q.life_time * 1200) * 0.05", "1", "1"]}}}}


DROP_TILT = 48.0


DROP_AT = 10.5


def drop_model(sid):
    if sid != "gryphon":
        return drop_geometry(sid).json()
    bones = {b["name"]: b for b in gryphon()[0]["minecraft:geometry"][0]["bones"]}
    cubes = copy.deepcopy(bones["sword"]["cubes"])
    lift = DROP_AT - (GRIP_Y - 6.0 + GRIP_Y + GY.BASE + GY.L) / 2
    for c in cubes:
        c["origin"][1] = round(c["origin"][1] + lift, 4)
        if "pivot" in c:
            c["pivot"][1] = round(c["pivot"][1] + lift, 4)
    at = [0, DROP_AT, 0]
    out = copy.deepcopy(gryphon()[0])
    out["minecraft:geometry"][0]["description"].update(identifier=f"geometry.truepiece.drop_{sid}", visible_bounds_width=3, visible_bounds_height=3, visible_bounds_offset=[0, 0.7, 0])
    out["minecraft:geometry"][0]["bones"] = [
        {"name": "root", "pivot": [0, 0, 0]}, {"name": "base", "parent": "root", "pivot": at}, {"name": "obj", "parent": "base", "pivot": at},
        {"name": "tilt", "parent": "obj", "pivot": at, "rotation": [DROP_TILT, 0, 0]}, {"name": "sword", "parent": "tilt", "pivot": at, "cubes": cubes}]
    return out


def drop_geometry(sid):
    a, _ = wado_atlas(WADO["L"])
    g = Geo(f"geometry.truepiece.drop_{sid}", a, bounds=(2, 2), offset=(0, 0.5, 0))
    g.bone("root", None, (0, 0, 0))
    g.bone("base", "root", (0, DROP_AT, 0))
    g.bone("obj", "base", (0, DROP_AT, 0))
    g.bone("tilt", "obj", (0, DROP_AT, 0), rotation=(0, 0, DROP_TILT))
    g.bone("sword", "tilt", (0, DROP_AT, 0))
    wado_sword(g, "sword")
    cubes = g.by["sword"]["cubes"]
    lo = min(c["origin"][1] for c in cubes)
    hi = max(c["origin"][1] + c["size"][1] for c in cubes)
    lift = DROP_AT - (lo + hi) / 2
    for c in cubes:
        c["origin"][1] = round(c["origin"][1] + lift, 4)
        if "pivot" in c:
            c["pivot"][1] = round(c["pivot"][1] + lift, 4)
    return g


DROP_SCALE = 0.75


def data_js():
    grades = {k: {"name": v[0], "label": v[1], "damage": v[2], "power": v[3]} for k, v in GRADES.items()}
    swords = {}
    for sid, sw in SWORDS.items():
        swords[sid] = {"name": sw["name"], "title": sw["color"] + sw["name"], "grade": sw["grade"], "anim": sw["anim"],
                       "tag": tag_of(sid), "lore": sw["lore"], "skills": list(sw["skills"]), "slashes": sw["slashes"], "look": sw["look"],
                       "idles": {n: round(ln * 20) for n, (_, _, ln) in IDLES.get(sid, {}).items()}}
    skills = {iid: {"sword": sid, "name": strip(n), "title": n, "lore": lore} for sid, sw in SWORDS.items()
              for iid, (n, lore) in sw["skills"].items()}
    import json
    js = ("export const GRADES = " + json.dumps(grades, ensure_ascii=False, separators=(",", ":")) + ";\n"
          + "export const GRADE_ORDER = " + json.dumps(list(GRADE_ORDER)) + ";\n"
          + "export const SWORDS = " + json.dumps(swords, ensure_ascii=False, separators=(",", ":")) + ";\n"
          + "export const SWORD_SKILLS = " + json.dumps(skills, ensure_ascii=False, separators=(",", ":")) + ";\n")
    (BP / "scripts" / "sword_data.js").write_text(js)


def strip(text):
    out, skip = [], False
    for ch in text:
        if skip:
            skip = False
        elif ch == "§":
            skip = True
        else:
            out.append(ch)
    return "".join(out)


LANG = ["entity.truepiece:slash.name=Flying Slash"]


def main():
    anims = dict(SAYA_HIDE)
    for sid in SWORDS:
        geo, img = sword_model(sid)
        wjson(RP / "models" / "entity" / f"sword_{sid}.geo.json", geo, compact=True)
        save(img, RP / "textures" / "models" / "truepiece" / f"sword_{sid}.png")
        wjson(RP / "models" / "entity" / f"drop_{sid}.geo.json", drop_model(sid), compact=True)
        anims.update(attachable_anims(sid))
        anims.update(sword_animations(sid))
    anims.update(slash_fx())
    wjson(RP / "animations" / "truepiece_sword.animation.json", {"format_version": "1.10.0", "animations": anims}, compact=True)
    items()
    data_js()
    print("swords written:", len(SWORDS))


if __name__ == "__main__":
    main()
