#!/usr/bin/env python3
import json
import math
import sys
from multiprocessing import cpu_count, get_context

import numpy as np
from PIL import Image

import effects_entity as FE
import mahoraga_entity as ME
import mahoraga_skills as MS
import paint as P
from planes import Planes, Sheet, model, picture
from sculpt import BP, FORMAT, NS, RP, Blob, Model, dim, grain, mix, noise, num, wjson

WHITE = (255, 255, 255)
HOLY = [(0, (12, 116, 124)), (0.30, (44, 190, 186)), (0.58, (142, 246, 226)), (0.80, (226, 255, 248)), (1, WHITE)]
GILT = [(0, (138, 66, 8)), (0.30, (226, 142, 24)), (0.58, (255, 208, 84)), (0.80, (255, 244, 190)), (1, (255, 255, 246))]
VOID = [(0, (54, 62, 128)), (0.35, (126, 150, 232)), (0.65, (214, 226, 255)), (1, WHITE)]
DUST = [(0, (96, 80, 62)), (0.45, (162, 142, 116)), (0.8, (214, 200, 178)), (1, (248, 242, 232))]
TONES = ("holy", "gilt", "void", "dust")
RAMP = {"holy": HOLY, "gilt": GILT, "void": VOID, "dust": DUST}

SOILS = {
    "grass": {"rock": ((150, 112, 78), (122, 88, 60), (96, 68, 46), (70, 48, 32)), "top": ((126, 176, 74), (98, 148, 56), (74, 118, 42))},
    "stone": {"rock": ((150, 150, 152), (122, 122, 125), (96, 96, 100), (70, 70, 75)), "top": ((166, 166, 168), (136, 136, 139), (108, 108, 112))},
    "sand": {"rock": ((222, 204, 150), (200, 178, 124), (172, 148, 100), (138, 114, 74)), "top": ((236, 222, 174), (218, 200, 150), (196, 176, 126))},
    "snow": {"rock": ((150, 142, 140), (122, 114, 112), (98, 90, 90), (72, 66, 68)), "top": ((252, 254, 255), (232, 240, 246), (206, 218, 230))},
    "nether": {"rock": ((140, 58, 54), (112, 40, 38), (84, 28, 28), (56, 18, 20)), "top": ((156, 66, 60), (124, 46, 44), (94, 32, 32))},
    "end": {"rock": ((226, 226, 172), (204, 204, 148), (176, 176, 124), (142, 142, 98)), "top": ((238, 238, 190), (220, 220, 168), (196, 196, 144))},
    "slate": {"rock": ((104, 104, 112), (80, 80, 88), (60, 60, 68), (42, 42, 50)), "top": ((116, 116, 124), (92, 92, 100), (70, 70, 78))},
}
SOIL = list(ME.SOILS)
GOLD = ((255, 250, 206), (250, 218, 104), (214, 162, 48), (150, 100, 26), (92, 56, 14))

FLICKER = 4
FADE = 6
BLADE_LONG, BLADE_WIDE = 192.0, 40.0


def tone_ramp(tone, v):
    return P.ramp(v, RAMP[tone])


def saber_frame(tone, f):
    w, h = 512, 128
    u, v = P.grid(w, h)
    u = (u + 1) / 2
    flow = P.tiled(w, h, 5, 16, 4, 4, sx=-f * 16 / FLICKER)
    lick = P.tiled(w, h, 6, 8, 3, 4, sx=-f * 8 / FLICKER)
    taper = np.clip(1 - np.clip((u - 0.80) / 0.20, 0, 1) ** 1.7, 0, 1) * P.step(0.0, 0.03, u) ** 0.5
    r = np.abs(v) / np.maximum(taper, 1e-3)
    core = P.step(0.30, 0.16, r + (flow - 0.5) * 0.05)
    edge = 0.60 + (lick - 0.5) * 0.80 + 0.10 * np.sin(u * 40 + f * 1.6)
    body = P.step(edge, edge - 0.42, r)
    halo = np.exp(-(r / 0.62) ** 2.0) * 0.55
    a = np.clip(np.maximum(core, body * (0.50 + 0.45 * flow)) + halo * (1 - core), 0, 1) * (taper > 0.01) * P.step(1.0, 0.90, np.abs(v))
    heat = np.clip(core + body * 0.55 * flow + halo * 0.45, 0, 1)
    rgb = tone_ramp(tone, heat)
    if tone == "void":
        ink = P.step(0.26, 0.14, r + (flow - 0.5) * 0.12)
        rim = P.step(0.40, 0.29, r) * (1 - ink)
        rgb = rgb * (1 - ink[..., None]) + np.array((6, 6, 14)) * ink[..., None]
        rgb = rgb * (1 - rim[..., None]) + 255 * rim[..., None]
        a = np.maximum(a, np.maximum(ink, rim) * (taper > 0.01))
    return P.rgba(rgb, a).transpose(Image.TRANSPOSE)


def sweep_frame(kind, f):
    n = 512
    tone = "holy" if kind == "ring" else kind
    x, y = P.grid(n)
    r, a = np.hypot(x, y), (np.degrees(np.arctan2(x, -y)) + 360) % 360
    long = 250.0 if kind == "ring" else 150.0
    t = a / long
    lead = np.where(a <= long, (1 - np.clip(t, 0, 1)) ** 1.15, 0) * P.step(0, 0.012, t)
    fine = P.fbm(r * 34, a / 360 * 3, 21, 3, 34, 3)
    broad = P.fbm(r * 9, a / 360 * 2, 23, 3, 9, 2)
    band = P.step(0.985, 0.93, r) * P.step(0.20, 0.86, r) ** 1.25
    rim = np.exp(-((r - 0.925) / 0.022) ** 2)
    lines = np.clip(fine * 1.5 - 0.42 + broad * 0.35, 0, 1)
    e = f / (FADE - 1)
    k = lead * band * (0.34 + 0.95 * lines) + rim * lead * 1.1
    k = np.clip(k, 0, 1)
    gate = e * 0.92
    keep = P.step(gate - 0.10, gate + 0.16, lead * 0.55 + fine * 0.55) if f else 1.0
    k = k * keep * (1 - e * 0.55)
    heat = np.clip(k * 0.72 + rim * lead * 0.6 + lead ** 5 * 0.5 * band, 0, 1)
    rgb = tone_ramp(tone, heat)
    if tone == "void":
        ink = (P.step(0.99, 0.955, r) * P.step(0.80, 0.90, r) * lead)[..., None]
        rgb = rgb * (1 - ink * 0.9)
    return P.rgba(rgb, k)


def pillar_frame(tone, f):
    out = {}
    w, h = 32, 512
    u, v = P.grid(w, h)
    n = P.tiled(w, h, 31, 2, 8, 3, sy=f * 8 / FLICKER)
    out["core"] = P.rgba(tone_ramp(tone, 0.86 + 0.14 * n), np.ones((h, w)) * 0.96)
    w = 192
    n = P.tiled(w, h, 33, 24, 4, 4, sy=f * 4 / FLICKER)
    m = P.tiled(w, h, 34, 10, 8, 4, sy=f * 8 / FLICKER)
    k = np.clip(P.ridge(n) ** 3 * 0.9 + (m - 0.42) * 1.2, 0, 1)
    out["streak"] = P.rgba(tone_ramp(tone, 0.30 + 0.70 * k), 0.10 + 0.62 * k)
    w = 128
    u, v = P.grid(w, h)
    m = P.tiled(w, h, 35, 6, 6, 4, sy=f * 6 / FLICKER)
    k = np.exp(-(np.abs(u) / 0.42) ** 1.7) * (0.62 + 0.5 * m) * P.step(1, 0.86, np.abs(u))
    out["halo"] = P.rgba(tone_ramp(tone, k * 0.9), k * 0.80)
    n = 128
    x, y = P.grid(n)
    r, a = np.hypot(x, y), np.arctan2(y, x)
    ray = P.ridge(P.fbm((a / P.TAU + 0.5) * 24, r * 0 + 0.5, 36 + f, 2, 24, 1)) ** 2
    k = np.clip(np.exp(-(r / 0.30) ** 2) + np.exp(-(r / 0.62) ** 2) * (0.25 + 0.75 * ray), 0, 1) * P.step(1, 0.8, r)
    out["disc"] = P.rgba(tone_ramp(tone, k), k)
    return out


PILLAR_SHEET = Sheet(512, 512).spot("core", 32, 512).spot("streak", 192, 512).spot("halo", 128, 512).spot("disc", 128, 128)
PILLAR_TALL = 720.0


def pillar_model():
    g = Planes(f"geometry.{NS}.pillar", PILLAR_SHEET, (24, 60), (0, 24, 0))
    g.bone("root")
    g.bone("core", "root")
    g.bone("tube", "root")
    g.bone("halo", "root")
    g.bone("disc", "root")
    for yaw in (0, 45):
        g.box("core", (-5, 0, -5), (10, PILLAR_TALL, 10), {k: "core" for k in ("north", "south", "east", "west")}, (0, yaw, 0), (0, 0, 0))
    r, n = 15.0, 10
    side = 2 * r * math.tan(math.pi / n)
    for i in range(n):
        u = (i / n, 0, (i + 1) / n, 1)
        for face in ("north", "south"):
            g.box("tube", (-side / 2, 0, -r), (side, PILLAR_TALL, 0), {face: ("streak", u)}, (0, i * 360 / n, 0), (0, 0, 0))
    for i in range(3):
        g.sheet_z("halo", -40, 0, 0, 80, PILLAR_TALL, "halo", (0, 30 + i * 60, 0), (0, 0, 0))
    g.sheet_y("disc", -52, 1.2, -52, 104, 104, "disc")
    return g


def stars(w, h, seed, count):
    rng = np.random.default_rng(seed)
    a = np.zeros((h, w))
    for _ in range(count):
        x, y = rng.integers(1, w - 1), rng.integers(1, h - 1)
        b = rng.uniform(0.35, 1.0)
        a[y, x] = max(a[y, x], b)
        if b > 0.82:
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                a[y + dy, x + dx] = max(a[y + dy, x + dx], 0.45)
    return a


def deep_space(w, h, seed):
    n = P.tiled(w, h, seed, 4, 3, 5)
    m = P.tiled(w, h, seed + 1, 6, 4, 4)
    rgb = P.ramp(np.clip((n - 0.40) * 2.2, 0, 1), [(0, (4, 4, 10)), (0.5, (20, 16, 52)), (0.8, (52, 40, 118)), (1, (112, 104, 206))])
    rgb = rgb * (0.7 + 0.6 * m[..., None])
    return rgb + stars(w, h, seed + 2, w * h // 330)[..., None] * 235


def rift_frame(f):
    w, h = 512, 224
    x, y = P.grid(w, h)
    wob = (P.tiled(w, h, 41, 24, 6, 3, sy=f * 2) - 0.5)
    front = -0.72 + 1.30 * np.abs(x) ** 2.15
    thick = 0.62 * np.clip(1 - np.abs(x) ** 2.2, 0, 1) ** 0.9 + 1e-3
    s = (y - front) / thick + wob * 0.16
    inside = P.step(-0.02, 0.05, s) * P.step(1.05, 0.90, s)
    rim = np.exp(-((s - 0.015) / 0.055) ** 2) + 0.55 * np.exp(-((s - 0.97) / 0.05) ** 2)
    glow = np.where(s < 0, np.exp(s * thick / 0.10), 0) * 0.85
    wisp = np.where(s > 0.9, np.exp(-(s - 0.9) * thick / 0.22), 0) * np.clip(P.tiled(w, h, 43, 40, 2, 3) * 2 - 0.75, 0, 1)
    tips = np.clip(1 - np.abs(x) ** 7, 0, 1)
    space = deep_space(w, h, 47)
    light = np.clip(rim + glow * 0.75 + wisp * 0.6, 0, 1)
    rgb = space * inside[..., None] + tone_ramp("void", 0.25 + 0.75 * light) * (1 - inside[..., None])
    rgb = rgb * (1 - np.clip(rim, 0, 1)[..., None]) + 255 * np.clip(rim, 0, 1)[..., None]
    a = np.clip(inside * 0.97 + rim + glow + wisp * 0.7, 0, 1) * tips * P.step(1.0, 0.94, np.abs(y))
    w2, h2 = 512, 32
    x, y = P.grid(w2, h2)
    n = P.tiled(w2, h2, 44 + f, 32, 2, 3)
    k = np.exp(-(np.abs(y) / 0.16) ** 1.5) + np.exp(-(np.abs(y) / 0.50) ** 1.8) * (0.25 + 0.65 * n)
    ink = P.step(0.13, 0.06, np.abs(y))[..., None]
    k = np.clip(k, 0, 1) * np.clip(1 - np.abs(x) ** 5, 0, 1)
    edge = tone_ramp("void", k) * (1 - ink) + np.array((5, 5, 12)) * ink
    return {"blade": P.rgba(rgb, a).transpose(Image.FLIP_TOP_BOTTOM), "edge": P.rgba(edge, k)}


RIFT_SHEET = Sheet(512, 256).spot("blade", 512, 224).spot("edge", 512, 32)
RIFT_WIDE = 224.0


def rift_model():
    g = Planes(f"geometry.{NS}.rift", RIFT_SHEET, (24, 12), (0, 0, 0))
    g.bone("root")
    g.bone("aim", "root")
    g.bone("roll", "aim")
    deep = RIFT_WIDE * 224 / 512
    g.sheet_y("roll", -RIFT_WIDE / 2, 0, -deep / 2, RIFT_WIDE, deep, "blade")
    n = 16
    at = lambda q: (q * RIFT_WIDE / 2, (-0.72 + 1.30 * abs(q) ** 2.15) * deep / 2)
    for i in range(n):
        a, b = at(i / n * 2 - 1), at((i + 1) / n * 2 - 1)
        mid = ((a[0] + b[0]) / 2, 0, (a[1] + b[1]) / 2)
        if abs(mid[2]) > deep / 2 + 6:
            continue
        long, yaw = math.dist(a, b) + 0.4, -math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
        g.sheet_z("roll", mid[0] - long / 2, -22, mid[2] - 0.4, long, 44, ("edge", (i / n, 0, (i + 1) / n, 1)), (0, yaw, 0), mid)
    return g


def tear_frame(f):
    w, h = 512, 160
    x, y = P.grid(w, h)
    wob = P.tiled(w, h, 51, 20, 5, 4, sx=0.35 * f, sy=0.5 * f) - 0.5
    lens = np.clip(1 - np.abs(x) ** 1.7, 0, 1) ** 1.25 * 0.66 + 1e-3
    s = np.abs(y) / lens + wob * (0.55 + 0.35 * np.abs(x))
    inside = P.step(1.0, 0.90, s)
    rim = np.exp(-((s - 0.985) / 0.075) ** 2)
    glow = np.where(s > 1, np.exp(-(s - 1) * lens / 0.13), 0) * 0.8
    rays = np.clip(P.tiled(w, h, 53, 64, 1, 3) * 2.2 - 0.95, 0, 1) * np.where(s > 1, np.exp(-(s - 1) * lens / 0.30), 0)
    space = deep_space(w, h, 57)
    out = np.clip(glow * 0.8 + rays * 0.8, 0, 1)
    rgb = space * inside[..., None] + tone_ramp("void", 0.3 + 0.7 * out) * (1 - inside[..., None])
    rgb = rgb * (1 - np.clip(rim, 0, 1)[..., None]) + 255 * np.clip(rim, 0, 1)[..., None]
    a = np.clip(inside * 0.98 + rim + glow + rays * 0.8, 0, 1) * np.clip(1 - np.abs(x) ** 9, 0, 1) * P.step(1.0, 0.86, np.abs(y))
    return P.rgba(rgb, a)


TEAR_SHEET = Sheet(512, 160).spot("tear", 512, 160)


def tear_model():
    g = Planes(f"geometry.{NS}.tear", TEAR_SHEET, (20, 10), (0, 0, 0))
    g.bone("root")
    g.bone("aim", "root")
    g.bone("roll", "aim")
    g.sheet_z("roll", -112, -35, 0, 224, 70, "tear")
    g.sheet_z("roll", -112, -35, 0, 224, 70, "tear", (62, 0, 0), (0, 0, 0))
    return g


def wave_frame(tone, f):
    w, h = 512, 96
    x, y = P.grid(w, h)
    up = (1 - y) / 2
    e = f / (FADE - 1)
    n = P.tiled(w, h, 61, 28, 2, 4, sy=f * 0.35)
    m = P.tiled(w, h, 63, 10, 3, 5, sy=f * 0.5)
    lick = np.clip(0.42 + n * 0.75 + (m - 0.5) * 0.7, 0.05, 1)
    foot = np.exp(-(up / 0.075) ** 1.3)
    k = np.clip(np.clip(1 - up / lick, 0, 1) ** 1.25 * (0.35 + 0.95 * m) + foot * (0.45 + 0.5 * n), 0, 1)
    keep = P.step(e * 0.86 - 0.12, e * 0.86 + 0.12, m * 0.7 + (1 - up) * 0.36) if f else 1.0
    k = k * keep * (1 - e * 0.50)
    a = k * (0.92 if tone != "dust" else 0.88)
    rgb = tone_ramp(tone, np.clip(k * 0.88 + foot * 0.22, 0, 1))
    if tone == "void":
        ink = np.exp(-((up - 0.16) / 0.07) ** 2)[..., None] * 0.92
        rgb = rgb * (1 - ink) + np.array((6, 6, 14)) * ink
    return P.rgba(rgb, a * P.step(0, 0.03, 1 - up))


WAVE_SHEET = Sheet(512, 96).spot("wave", 512, 96)


def wave_model():
    g = Planes(f"geometry.{NS}.wave", WAVE_SHEET, (48, 16), (0, 3, 0))
    g.bone("root")
    g.bone("aim", "root")
    g.bone("ring", "aim")
    r, n, tall = 32.0, 28, 30.0
    side = 2 * r * math.tan(math.pi / n)
    for i in range(n):
        g.box("ring", (-side / 2, 0, -r), (side, tall, 0), {k: ("wave", (i / n, 0, (i + 1) / n, 1)) for k in ("north", "south")}, (0, i * 360 / n, 0), (0, 0, 0))
    return g


def rend_frame(f):
    w, h = 128, 256
    x, y = P.grid(w, h)
    e = f / (FADE - 1)
    line = np.array(P.jag(np.random.default_rng(71), (0.0, -1.0), (0.0, 1.0), 0.13, 5, 1.12))
    c = np.interp(y, line[:, 1], line[:, 0]) if (np.diff(line[:, 1]) > 0).all() else np.interp(y, *np.sort(line[:, ::-1], 0).T)
    wide = (0.24 + 0.20 * P.tiled(w, h, 72, 1, 9, 3)) * (1 - e * 0.75)
    d = np.abs(x - c)
    core = P.step(wide, wide * 0.5, d)
    glow = np.exp(-(d / (wide * 2.3)) ** 1.6)
    k = np.clip(core + glow * 0.75, 0, 1)
    crack = P.rgba(tone_ramp("holy", np.clip(core * 0.75 + glow * 0.4 - e * 0.1, 0, 1)), k * P.step(1, 0.7, np.abs(x)))
    w, h = 256, 256
    x, y = P.grid(w, h)
    up = (1 - y) / 2
    n = P.tiled(w, h, 74, 14, 2, 4, sy=f * 0.5)
    m = P.tiled(w, h, 75, 6, 4, 5, sy=f * 0.8)
    lick = np.clip(0.30 + n * 0.70 + (m - 0.5) * 0.4, 0.05, 1)
    k = np.clip(1 - up / lick, 0, 1) ** 1.05 * (0.35 + 0.85 * m) + np.exp(-(up / 0.12) ** 1.2) * (0.35 + 0.45 * n)
    ray = np.clip(P.ridge(P.tiled(w, h, 76, 20, 1, 2)) ** 5 * (1 - up) * 1.1, 0, 1)
    k = np.clip(k + ray * 0.55, 0, 1)
    keep = P.step(e * 0.9 - 0.12, e * 0.9 + 0.14, m * 0.75 + (1 - up) * 0.32) if f else 1.0
    k = k * keep * (1 - e * 0.4)
    ends = P.step(1.0, 0.45, np.abs(x) + (n - 0.5) * 0.25)
    return {"crack": crack, "veil": P.rgba(tone_ramp("holy", np.clip(k * 1.05, 0, 1)), k * 0.94 * ends)}


REND_SHEET = Sheet(384, 256).spot("crack", 128, 256).spot("veil", 256, 256)
REND_LONG = 40.0


def rend_glow():
    g = Planes(f"geometry.{NS}.rend_glow", REND_SHEET, (12, 14), (0, 4, 0))
    g.bone("root")
    g.bone("crack", "root")
    g.bone("veil", "root")
    g.sheet_y("crack", -15, 1.1, -REND_LONG / 2 - 1, 30, REND_LONG + 2, "crack", faces=("up",))
    for x, lean in ((0, 0), (-3, 9), (3, -9)):
        g.sheet_x("veil", x, 0, -REND_LONG * 0.72, 104 if not lean else 78, REND_LONG * 1.44, "veil", (0, 0, lean), (x, 0, 0))
    g.sheet_z("veil", -16, 0, 0, 32, 70, "veil")
    return g


REND_SLABS = ((-1, -13, 19, 20, 7, 38), (-1, 4, 22, 24, 8, 50), (-1, 18, 15, 17, 6, 33), (1, -17, 16, 18, 6, 35), (1, -1, 21, 23, 8, 47), (1, 15, 18, 20, 7, 40))


def rend_model(soil):
    g = Model(f"geometry.{NS}.rend", dens=1.5, bounds=(8, 6), offset=(0, 1, 0))
    rng = np.random.default_rng(29)
    g.bone("root")
    paint = rocky(soil, "up", 14)
    for i, (side, z, wide, deep, thick, _) in enumerate(REND_SLABS):
        at = (side * (deep * 0.92 + 3.0), 0.0, z)
        g.bone(f"s{i}", "root", at, (0, 90 * -side, 0))
        slab(g, f"s{i}", at, wide, deep, thick, rng, paint)
    return g


def rend_animation():
    bones = {}
    for i, (side, z, wide, deep, thick, tilt) in enumerate(REND_SLABS):
        d, deepest = 0.02 + 0.02 * (i % 3), -thick * 1.8
        r = lambda k: [num(tilt * k), 0, 0]
        bones[f"s{i}"] = {
            "rotation": {"0.0": r(0), f"{d:.3f}": r(0), f"{d + 0.09:.3f}": r(1.25), f"{d + 0.2:.3f}": r(1), "2.6": r(1), "3.3": r(0.5)},
            "position": {"0.0": [0, num(deepest), 0], f"{d:.3f}": [0, num(deepest), 0], f"{d + 0.09:.3f}": [0, 3, 0], f"{d + 0.2:.3f}": [0, -1.5, 0],
                         "2.6": [0, -1.5, 0], "3.3": [0, num(-deep * 1.1), 0]}}
    return {"loop": "hold_on_last_frame", "animation_length": 3.3, "bones": bones}


def rocky(soil, flat_top=None, seed=0):
    rock, top = SOILS[soil]["rock"], SOILS[soil]["top"]

    def f(p, face, a, b):
        n = noise(p, 3.4, seed + 5) * 0.62 + noise(p, 1.3, seed + 8) * 0.38
        k = 1 + (grain(p, 0.5, seed) - 0.5) * 0.16
        lit = {"up": 0.10, "down": -0.22, "north": 0.02, "south": -0.02, "east": -0.05, "west": 0.05}[face]
        near = min(a, 1 - a, b, 1 - b)
        if face == flat_top:
            i = 0 if n > 0.60 else 1 if n > 0.40 else 2
            return dim(top[i], k * (0.90 if near < 0.05 else 1))
        t = n + lit + (0.10 if near < 0.06 else 0)
        c = rock[0] if t > 0.66 else rock[1] if t > 0.48 else rock[2] if t > 0.30 else rock[3]
        crack = abs(noise(p, 2.6, seed + 11) - 0.5)
        if crack < 0.022:
            c = rock[3]
        if flat_top == "up" and face != "down" and b < 0.17 + 0.14 * noise(p, 1.6, seed + 3):
            c = top[1 if n > 0.5 else 2]
        return dim(c, k)
    return f


def slab(g, bone, at, wide, deep, thick, rng, paint):
    x, y, z = at
    g.box(bone, (x - wide / 2, y - thick, z), (wide, thick, deep * 0.72), paint, keep=True)
    lean = rng.uniform(-0.22, 0.22) * wide
    g.box(bone, (x - wide * 0.34 + lean, y - thick * 0.94, z + deep * 0.70), (wide * 0.68, thick * 0.82, deep * 0.22), paint, keep=True)
    g.box(bone, (x - wide * 0.18 + lean * 1.4, y - thick * 0.88, z + deep * 0.90), (wide * 0.36, thick * 0.66, deep * 0.16), paint, keep=True)
    g.box(bone, (x - wide * 0.30 - lean, y - thick * 1.42, z + deep * 0.06), (wide * 0.56, thick * 0.46, deep * 0.48), paint, keep=True)


RINGS = ((44, 7, 26, 26, 9, 30), (72, 10, 34, 36, 11, 44), (99, 13, 32, 32, 10, 28))


def crater_plan():
    rng = np.random.default_rng(12)
    out = []
    for ring, (r, n, wide, deep, thick, tilt) in enumerate(RINGS):
        for i in range(n):
            a = P.TAU * (i + rng.uniform(-0.22, 0.22) + ring * 0.37) / n
            out.append({"ring": ring, "a": a, "r": r * rng.uniform(0.93, 1.07), "wide": wide * rng.uniform(0.75, 1.15), "deep": deep * rng.uniform(0.7, 1.2),
                        "thick": thick * rng.uniform(0.8, 1.2), "tilt": tilt * rng.uniform(0.72, 1.3), "roll": rng.uniform(-9, 9), "sink": rng.uniform(0, 5)})
    return out


def crater_model(soil):
    g = Model(f"geometry.{NS}.crater", dens=1.5, bounds=(18, 8), offset=(0, 1, 0))
    rng = np.random.default_rng(13)
    g.bone("root")
    paint = rocky(soil, "up", 3)
    for i, s in enumerate(crater_plan()):
        at = (math.sin(s["a"]) * s["r"], 0.0, -math.cos(s["a"]) * s["r"])
        g.bone(f"s{i}", "root", at, (0, -math.degrees(s["a"]), 0))
        slab(g, f"s{i}", at, s["wide"], s["deep"], s["thick"], rng, paint)
    return g


def crater_animation():
    bones = {}
    for i, s in enumerate(crater_plan()):
        d = 0.02 + s["ring"] * 0.045
        t, k = s["tilt"], -s["sink"]
        deep = -s["thick"] * 1.7 - s["deep"] * 0.2
        bones[f"s{i}"] = {
            "rotation": {"0.0": [0, 0, 0], f"{d:.3f}": [0, 0, 0], f"{d + 0.10:.3f}": [num(t * 1.22), 0, num(s["roll"])], f"{d + 0.20:.3f}": [num(t * 0.94), 0, num(s["roll"])],
                         f"{d + 0.28:.3f}": [num(t), 0, num(s["roll"])], "3.4": [num(t), 0, num(s["roll"])], "4.2": [num(t * 0.55), 0, num(s["roll"])]},
            "position": {"0.0": [0, num(deep), 0], f"{d:.3f}": [0, num(deep), 0], f"{d + 0.10:.3f}": [0, num(k + 5), 0], f"{d + 0.24:.3f}": [0, num(k), 0],
                         "3.4": [0, num(k), 0], "4.2": [0, num(deep - s["deep"] * 0.7), 0]}}
    return {"loop": "hold_on_last_frame", "animation_length": 4.2, "bones": bones}


CHUNKS = 34


def debris_plan():
    rng = np.random.default_rng(17)
    out = []
    for i in range(CHUNKS):
        a = P.TAU * (i * 0.618 % 1)
        fast = rng.uniform(70, 205)
        out.append({"a": a, "vx": math.sin(a) * fast, "vz": -math.cos(a) * fast, "vy": rng.uniform(170, 400) * (1.15 - fast / 420),
                    "s": rng.uniform(4.0, 12.5) * (1.12 - i / CHUNKS * 0.35), "w": [rng.uniform(-420, 420) for _ in range(3)], "r": rng.uniform(4, 30)})
    return out


GRAVITY = 420.0


def debris_model(soil):
    g = Model(f"geometry.{NS}.debris", dens=1.75, bounds=(36, 24), offset=(0, 6, 0))
    rng = np.random.default_rng(19)
    g.bone("root")
    paint = rocky(soil, None, 6)
    grassy = rocky(soil, "up", 7)
    for i, c in enumerate(debris_plan()):
        at = (math.sin(c["a"]) * c["r"], 2.0, -math.cos(c["a"]) * c["r"])
        g.bone(f"c{i}", "root", at)
        s = c["s"]
        w, h, d = (s * rng.uniform(0.8, 1.25) for _ in range(3))
        use = grassy if i % 3 == 0 else paint
        g.box(f"c{i}", (at[0] - w / 2, at[1] - h / 2, at[2] - d / 2), (w, h, d), use, keep=True)
        g.box(f"c{i}", (at[0] - w * 0.32, at[1] - h * 0.66, at[2] - d * 0.36), (w * 0.72, h * 1.24, d * 0.64), use, keep=True)
        g.box(f"c{i}", (at[0] - w * 0.68, at[1] - h * 0.30, at[2] - d * 0.24), (w * 1.30, h * 0.62, d * 0.56), use, keep=True)
    return g


def debris_animation():
    bones = {}
    t = "q.life_time"
    for i, c in enumerate(debris_plan()):
        land = 2 * c["vy"] / GRAVITY
        fall = f"math.min({t}, {num(land)})"
        bones[f"c{i}"] = {
            "position": [f"{num(-c['vx'])} * {fall}", f"{num(c['vy'])} * {fall} - {num(GRAVITY / 2)} * {fall} * {fall}", f"{num(c['vz'])} * {fall}"],
            "rotation": [f"{num(w)} * {fall}" for w in c["w"]],
            "scale": f"math.clamp(({num(land + 1.1)} - {t}) * 2.5, 0, 1)"}
    return {"loop": True, "bones": bones}


def boulder_model(soil):
    g = Model(f"geometry.{NS}.boulder", dens=2, bounds=(8, 8), offset=(0, 0, 0))
    g.bone("root")
    g.bone("rock", "root")
    rng = np.random.default_rng(23)
    blobs = [Blob((0, 0, 0), (21, 19, 20), tag="a", line=False)]
    for i in range(7):
        a, e = P.TAU * i / 7 + rng.uniform(-0.3, 0.3), rng.uniform(-0.8, 0.8)
        d = (math.cos(a) * math.cos(e), math.sin(e), math.sin(a) * math.cos(e))
        blobs.append(Blob(tuple(v * 11 for v in d), tuple(rng.uniform(11, 16) for _ in range(3)), tuple(rng.uniform(-40, 40) for _ in range(3)), line=False))
    base = rocky(soil, None, 9)
    top = rocky(soil, "up", 10)

    def paint(p, face, a, b):
        return top(p, face, a, 0.05 if face != "up" else b) if p[1] > 15.0 + 3 * noise(p, 6, 2) else base(p, face, a, b)
    g.loft("rock", blobs, -25, 25, paint, step=5.0, cost=9.0, most=4)
    for i in range(12):
        a, e = P.TAU * rng.random(), rng.uniform(-1.1, 1.1)
        d = (math.cos(a) * math.cos(e), math.sin(e), math.sin(a) * math.cos(e))
        s = rng.uniform(8, 15)
        c = tuple(v * 21 for v in d)
        g.box("rock", tuple(c[k] - s / 2 for k in range(3)), (s, s * rng.uniform(0.6, 1.1), s * rng.uniform(0.7, 1.2)), paint,
              rot=tuple(rng.uniform(-45, 45) for _ in range(3)), pivot=c, keep=True)
    return g


def held_boulder(geo, rig):
    src = geo["minecraft:geometry"][0]
    bones = []
    for n in ("root", "waist", "body", "leftArm", "lFore"):
        bones.append({k: rig[n][k] for k in ("name", "parent", "pivot", "rotation") if k in rig[n]})
    wrist = rig["lHand"]["pivot"]
    at = tuple(w + v for w, v in zip(wrist, MS.HELD_AT))
    rock = json.loads(json.dumps(next(b for b in src["bones"] if b["name"] == "rock")))
    for c in rock["cubes"]:
        for k in ("origin", "pivot"):
            if k in c:
                c[k] = [num(c[k][i] + at[i]) for i in range(3)]
    bones.append({"name": "boulder", "parent": "lFore", "pivot": [num(v) for v in at], "cubes": rock["cubes"]})
    return {"format_version": "1.16.0", "minecraft:geometry": [{"description": {**src["description"], "identifier": f"geometry.{NS}.mahoraga_boulder",
            "visible_bounds_width": 12, "visible_bounds_height": 16, "visible_bounds_offset": [0, 4, 0]}, "bones": bones}]}


WHEEL_R = 48.0


def gilded(p, face, a, b):
    r = math.hypot(p[0], p[2])
    ang = math.degrees(math.atan2(p[0], -p[2])) % 360
    lift = {"up": 0.30, "down": 0.12, "north": 0.02, "south": 0.02, "east": -0.04, "west": -0.04}[face]
    t = 0.46 + lift + (noise(p, 3.0, 4) - 0.5) * 0.30
    if face in ("up", "down") and 25.0 < r < 36.0:
        q = ang / 7.5 % 1
        if abs(r - 30.2) < 3.0 and (abs(q - 0.5) < 0.12 or abs(abs(r - 30.2) - 1.5) < 0.35 and abs(q - 0.5) < 0.34):
            return dim(GOLD[4], 1.15)
    near = min(a, 1 - a, b, 1 - b)
    if near < 0.06:
        t += 0.16
    c = GOLD[0] if t > 0.80 else GOLD[1] if t > 0.52 else GOLD[2] if t > 0.32 else GOLD[3]
    return dim(c, 1 + (grain(p, 0.5) - 0.5) * 0.06)


def orb_paint(c, r):
    def f(p, face, a, b):
        d = [p[i] - c[i] for i in range(3)]
        l = math.sqrt(sum(v * v for v in d)) or 1
        t = 0.52 + 0.55 * d[1] / l - 0.12 * d[0] / l
        if abs(d[1]) < r * 0.10:
            return dim(GOLD[3], 1.0)
        return GOLD[0] if t > 0.88 else GOLD[1] if t > 0.55 else GOLD[2] if t > 0.28 else GOLD[3]
    return f


def wheel_model():
    g = Model(f"geometry.{NS}.wheel", dens=3, bounds=(30, 30), offset=(0, 0, 0))
    g.bone("root")
    g.bone("aim", "root")
    g.bone("spin", "aim")
    g.ring("spin", (0, 0, 0), 32.8, 32.8, 4.4, gilded, n=32, high=4.6)
    g.ring("spin", (0, 0, 0), 27.6, 27.6, 1.8, gilded, n=32, high=6.4)
    g.ring("spin", (0, 0, 0), 36.6, 36.6, 1.2, gilded, n=32, high=6.0)
    g.ring("spin", (0, 0, 0), 13.6, 13.6, 2.0, gilded, n=20, high=4.4)
    g.ball("spin", (0, 0, 0), 9.0, orb_paint((0, 0, 0), 9.0))
    for i in range(4):
        a = i * 45
        g.box("spin", (-46, -1.35 + 0.04 * i, -1.35), (92, 2.7, 2.7), gilded, rot=(0, a, 0), pivot=(0, 0, 0), only=("north", "south", "up", "down"))
    for i in range(8):
        a = math.radians(i * 45)
        c = (WHEEL_R * math.cos(a), 0, WHEEL_R * math.sin(a))
        g.ball("spin", c, 7.4, orb_paint(c, 7.4))
        for r, s in ((21.0, 4.6), (40.0, 5.2)):
            e = (r * math.cos(a), 0, r * math.sin(a))
            g.box("spin", (e[0] - s / 2, -s / 2, e[2] - s / 2), (s, s, s), gilded, rot=(0, -i * 45, 0), pivot=e, keep=True)
    return g


def sigil_frame():
    n = 512
    a = P.sigil(n)
    x, y = P.grid(n)
    r = np.hypot(x, y)
    k = P.bloom(a, (2.5, 0.8), (9, 0.9))
    veil = P.step(1.0, 0.93, r) * (0.10 + 0.16 * np.clip(1 - np.abs(r - 0.84) / 0.12, 0, 1)) + np.exp(-(r / 0.22) ** 2) * 0.5
    return P.rgba(tone_ramp("gilt", np.clip(0.30 + a * 0.75 + k * 0.25, 0, 1)), np.clip(k + veil, 0, 1) * P.step(1, 0.985, r))


SIGIL_SHEET = Sheet(512, 512).spot("sigil", 512, 512)


def wheel_glow():
    g = Planes(f"geometry.{NS}.wheel_glow", SIGIL_SHEET, (30, 30), (0, 0, 0))
    g.bone("root")
    g.bone("aim", "root")
    g.bone("seal", "aim")
    g.bone("seal2", "aim")
    g.sheet_y("seal", -84, -5, -84, 168, 168, "sigil")
    g.sheet_y("seal2", -56, 7, -56, 112, 112, "sigil")
    return g


SWEEP_SHEET = Sheet(512, 512).spot("sweep", 512, 512)
SABER_SHEET = Sheet(128, 512).spot("saber", 128, 512)


def saber_model(rig):
    g = Planes(f"geometry.{NS}.mahoraga_saber", SABER_SHEET, (32, 32), (0, 4, 0))
    g.follow(rig, ("root", "waist", "body", "rightArm", "rFore", "blade"))
    x, y, z = rig["blade"]["pivot"]
    g.bone("saber", "blade", (x, y - 4, z))
    for i in range(4):
        rot = (0, i * 45, 0)
        g.sheet_z("saber", x - BLADE_WIDE / 2, y - 4 - BLADE_LONG, z, BLADE_WIDE, BLADE_LONG, "saber", rot, (x, y, z))
    return g


def sweep_model():
    g = Planes(f"geometry.{NS}.mahoraga_sweep", SWEEP_SHEET, (40, 40), (0, 4, 0))
    x, y, z = MS.SWEEP_AT
    r = MS.SWEEP_R
    g.bone("sweep", None, MS.SWEEP_AT)
    g.sheet_y("sweep", x - r, y, z - r, 2 * r, 2 * r, "sweep")
    return g


def rig_of():
    geo = json.loads((RP / "models" / "entity" / "mahoraga.geo.json").read_text())["minecraft:geometry"][0]
    return {b["name"]: b for b in geo["bones"]}


def soils(name, build, sizes=((256, 256), (512, 256), (512, 512), (1024, 512), (1024, 1024))):
    first = None
    for s in SOIL:
        g = build(s)
        g.bake(sizes)
        picture(f"{name}_{s}", g.img)
        doc = g.json()
        if first is None:
            first = doc
            wjson(RP / "models" / "entity" / f"{name}.geo.json", doc, compact=True)
        elif json.dumps(doc) != json.dumps(first):
            raise SystemExit(f"{name}: {s} doesn't share the layout")
    faces = sum(len(c["uv"]) for b in first["minecraft:geometry"][0]["bones"] for c in b.get("cubes", []))
    print(f"{name}: {faces} faces, {g.size} × {len(SOIL)}")
    return first


PICTURES = {
    "saber": (SABER_SHEET, saber_frame), "sweep": (SWEEP_SHEET, sweep_frame), "pillar": (PILLAR_SHEET, pillar_frame), "rift": (RIFT_SHEET, rift_frame),
    "tear": (TEAR_SHEET, tear_frame), "rend": (REND_SHEET, rend_frame), "wave": (WAVE_SHEET, wave_frame), "sigil": (SIGIL_SHEET, sigil_frame),
}


def paint_one(job):
    name, args = job
    sheet, make = PICTURES[name]
    out = make(*args)
    picture("_".join(str(v) for v in (name, *args)), sheet.paint(out if isinstance(out, dict) else {name: out}))


def paint_planes():
    jobs = [("saber", (t, f)) for t in ("holy", "void", "gilt") for f in range(FLICKER)] + [("sweep", (t, f)) for t in ("holy", "void", "gilt", "ring") for f in range(FADE)]
    jobs += [("pillar", (t, f)) for t in ("holy", "gilt") for f in range(FLICKER)] + [(n, (f,)) for n in ("rift", "tear") for f in range(3)]
    jobs += [("rend", (f,)) for f in range(FADE)] + [("wave", (t, f)) for t in TONES for f in range(FADE)] + [("sigil", ())]
    with get_context("fork").Pool(min(4, cpu_count())) as pool:
        pool.map(paint_one, jobs, chunksize=1)


def main():
    rig = rig_of()
    if "--planes" in sys.argv or len(sys.argv) == 1:
        paint_planes()
        for name, g in (("pillar", pillar_model()), ("rift", rift_model()), ("tear", tear_model()), ("wave", wave_model()), ("rend_glow", rend_glow()),
                        ("wheel_glow", wheel_glow()), ("mahoraga_saber", saber_model(rig)), ("mahoraga_sweep", sweep_model())):
            model(name, g)
    if "--solids" in sys.argv or len(sys.argv) == 1:
        soils("crater", crater_model)
        soils("debris", debris_model)
        soils("rend", rend_model)
        wjson(RP / "models" / "entity" / "mahoraga_boulder.geo.json", held_boulder(soils("boulder", boulder_model), rig), compact=True)
        g = wheel_model()
        g.bake(((512, 512), (1024, 512), (1024, 1024)))
        picture("wheel", g.img)
        wjson(RP / "models" / "entity" / "wheel.geo.json", g.json(), compact=True)
        print(f"wheel: {sum(len(i['uv']) for i in g.items)} faces, {g.size}")
    if "--entities" in sys.argv or len(sys.argv) == 1:
        FE.write({"crater": crater_animation(), "debris": debris_animation(), "rend": rend_animation()}, SOIL, TONES, FLICKER, FADE)


if __name__ == "__main__":
    main()
