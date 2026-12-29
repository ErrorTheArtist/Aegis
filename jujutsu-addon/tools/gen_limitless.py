#!/usr/bin/env python3
import math
import sys
from multiprocessing import cpu_count, get_context

import numpy as np
from PIL import Image

import limitless_entity as LE
import limitless_items as LI
import limitless_poses as LP
import paint as P
from planes import Planes, Sheet, model, picture
from sculpt import NS, rot_matrix

WHITE = (255, 255, 255)
RAMP = {
    "blue": [(0, (4, 14, 92)), (0.26, (14, 62, 226)), (0.52, (58, 156, 255)), (0.78, (190, 236, 255)), (1, WHITE)],
    "red": [(0, (74, 0, 18)), (0.26, (214, 8, 36)), (0.52, (255, 72, 58)), (0.78, (255, 206, 176)), (1, WHITE)],
    "purple": [(0, (38, 2, 92)), (0.26, (112, 18, 214)), (0.52, (198, 78, 255)), (0.78, (246, 206, 255)), (1, WHITE)],
    "hole": [(0, (10, 12, 44)), (0.30, (62, 86, 190)), (0.58, (150, 190, 255)), (0.80, (232, 244, 255)), (1, WHITE)],
}
TONES = tuple(RAMP)
FRAMES = 4
FADE = 6

ORB_SHEET = Sheet(512, 512).spot("core", 256, 256).spot("halo", 256, 256).spot("ring", 256, 256).spot("rays", 256, 256)
WAKE_SHEET = Sheet(128, 512).spot("wake", 128, 512)
VEIL_SHEET = Sheet(256, 256).spot("veil", 256, 256)
SHELL_SHEET = Sheet(256, 256).spot("cell", 256, 256)
DOME_ROUND, DOME_HIGH = 20, 9
DOME_CELL = (96, 72)
DOME_R = 32.0
DOME_GAP = 0.5
SKY_AT = np.array((0.0, 0.56, -0.83))


def tone(name, v):
    return P.ramp(v, RAMP[name])


def polar(n, f, seed, arms, rings, twist, pull, octaves=4, scale=1.0):
    x, y = P.grid(n)
    r = np.hypot(x, y) / scale
    a = np.arctan2(y, x) / P.TAU
    u = (a + twist * np.log(np.maximum(r, 0.02))) * arms
    v = np.log(np.maximum(r, 0.02)) * rings + pull * f / FRAMES * rings
    return r, a, P.fbm(u, v, seed, octaves, arms, rings)


def core_frame(name, f):
    n = 256
    size = 0.70
    way = {"blue": (0.42, 1), "red": (-0.10, -1), "purple": (0.24, 1), "hole": (0.5, 1)}[name]
    r, a, flow = polar(n, f, 101, 6, 4, way[0], way[1], 5, size)
    _, _, fine = polar(n, f, 107, 14, 8, way[0] * 1.3, way[1], 3, size)
    z = np.sqrt(np.clip(1 - r * r, 0, 1))
    inside = P.step(1.02, 0.97, r)
    veins = np.clip(P.ridge(flow) ** 3 * 0.85 + P.ridge(fine) ** 4 * 0.45, 0, 1)
    rim = np.exp(-((r - 0.955) / 0.055) ** 2)
    glow = np.where(r > 0.95, np.exp(-(r - 0.95) / 0.13), 0) * P.step(1 / size, 1.12, r)
    if name == "blue":
        k = 0.16 + 0.62 * veins * (0.35 + 0.65 * (1 - z)) + np.exp(-(r / 0.34) ** 2) * 0.95 + rim * 0.50
        alpha = inside * 0.96
    elif name == "red":
        k = 0.24 + 0.55 * veins + np.exp(-(r / 0.52) ** 2.4) * 0.72 + rim * 0.30
        alpha = inside * 0.97
    elif name == "purple":
        k = 0.12 + 0.74 * veins * (0.45 + 0.55 * z) + rim * 0.66 + np.exp(-(r / 0.24) ** 2) * 0.55
        alpha = inside * 0.98
    else:
        k = rim * 1.0
        alpha = inside
    rgb = tone(name, np.clip(np.where(r > 0.95, 0.30 + 0.62 * glow, k), 0, 1))
    if name == "hole":
        dark = P.step(0.97, 0.86, r)[..., None]
        rgb = rgb * (1 - dark) + np.array((2, 2, 8)) * dark
    if name in ("blue", "purple"):
        ink = (P.step(0.44, 0.30, flow) * P.step(0.98, 0.80, r) * P.step(0.20, 0.45, r) * (0.55 if name == "blue" else 0.75))[..., None]
        rgb = rgb * (1 - ink) + np.array((3, 6, 40) if name == "blue" else (20, 0, 46)) * ink
    x, y = P.grid(n)
    if name != "hole":
        shine = np.exp(-(((x + 0.26) / 0.15) ** 2 + ((y + 0.32) / 0.09) ** 2)) * 0.55
        rgb = rgb + (255 - rgb) * (shine * inside)[..., None]
    return P.rgba(rgb, np.clip(alpha + glow * 0.86, 0, 1))


def halo_frame(name, f):
    n = 256
    r, a, flow = polar(n, f, 113, 9, 3, 0.30 if name != "red" else 0.0, 1 if name != "red" else -1, 4)
    k = np.exp(-(r / 0.34) ** 1.7) * 0.85 + np.exp(-(r / 0.62) ** 2.2) * np.clip(flow * 1.9 - 0.62, 0, 1) * 0.75
    k = np.clip(k, 0, 1) * P.step(1.0, 0.72, r)
    if name == "hole":
        k = np.clip(k * 0.65 + np.exp(-((r - 0.46) / 0.07) ** 2) * 0.55, 0, 1) * P.step(1.0, 0.72, r)
    return P.rgba(tone(name, np.clip(0.18 + k * 0.72, 0, 1)), k * 0.80)


def ring_frame(name, f):
    n = 256
    r, a, flow = polar(n, f, 127, 8, 5, 0.75, 1, 4)
    band = P.step(0.46, 0.60, r) * P.step(0.995, 0.74, r)
    k = band * np.clip(P.ridge(flow) ** 2.2 * 1.25 - 0.12, 0, 1)
    edge = np.exp(-((r - 0.605) / 0.022) ** 2) * (0.45 + 0.55 * flow)
    k = np.clip(k + edge, 0, 1)
    return P.rgba(tone(name, np.clip(0.22 + k * 0.52 + edge * 0.14, 0, 1)), k * 0.86)


def rays_frame(name, f):
    n = 256
    x, y = P.grid(n)
    r, a = np.hypot(x, y), np.arctan2(y, x)
    turn = a / P.TAU + 0.5
    spokes = P.ridge(P.fbm(turn * 18, r * 0 + f + 0.5, 131, 2, 18, FRAMES)) ** 5
    long = 0.35 + 0.65 * P.fbm(turn * 11, r * 0 + f + 0.5, 133, 2, 11, FRAMES)
    k = spokes * np.clip(1 - r / long, 0, 1) ** 1.3 * 1.5
    cross = np.exp(-(np.abs(y) / 0.012) ** 1.2) * np.clip(1 - np.abs(x), 0, 1) ** 2 + np.exp(-(np.abs(x) / 0.012) ** 1.2) * np.clip(1 - np.abs(y), 0, 1) ** 3 * 0.7
    k = np.clip(k + cross * 0.9, 0, 1) * P.step(1.0, 0.86, r)
    return P.rgba(tone(name, np.clip(0.35 + k * 0.75, 0, 1)), k * 0.88)


def orb_frame(name, f):
    return {"core": core_frame(name, f), "halo": halo_frame(name, f), "ring": ring_frame(name, f), "rays": rays_frame(name, f)}


def orb_model():
    g = Planes(f"geometry.{NS}.orb", ORB_SHEET, (12, 12), (0, 0, 0))
    g.bone("root")
    g.bone("back", "root")
    g.bone("glow", "back")
    g.bone("rays", "back")
    g.bone("face", "root")
    g.bone("core", "face")
    g.bone("ringA", "root", rot=(62, 0, 22))
    g.bone("spinA", "ringA")
    g.bone("ringB", "root", rot=(-54, 0, -34))
    g.bone("spinB", "ringB")
    g.sheet_z("glow", -34, -34, -9, 68, 68, "halo", faces=("south",))
    g.sheet_z("rays", -44, -44, -7, 88, 88, "rays", faces=("south",))
    g.sheet_z("core", -14, -14, 0, 28, 28, "core", faces=("south",))
    g.sheet_y("spinA", -17, 0, -17, 34, 34, "ring")
    g.sheet_y("spinB", -22, 0, -22, 44, 44, "ring")
    return g


def wake_frame(name, f):
    w, h = 512, 128
    u, v = P.grid(w, h)
    u = (u + 1) / 2
    flow = P.tiled(w, h, 141, 12, 5, 4, sx=f * 12 / FRAMES)
    fine = P.tiled(w, h, 143, 6, 14, 3, sx=f * 6 / FRAMES)
    wide = 0.80 * (1 - u) ** 0.55 * P.step(0, 0.04, u) + 1e-3
    r = np.abs(v) / wide
    core = P.step(0.34, 0.05, r) * (1 - u) ** 0.8
    body = np.clip(1 - r, 0, 1) ** 0.8 * np.clip(P.ridge(fine) ** 2 * 0.9 + flow * 0.8 - 0.25, 0, 1)
    k = np.clip(core + body * (1 - u) ** 0.5 + np.exp(-(r / 0.75) ** 2) * 0.28 * (1 - u), 0, 1) * P.step(1.0, 0.9, np.abs(v))
    return P.rgba(tone(name, np.clip(0.16 + k * 0.9, 0, 1)), k * 0.92).transpose(Image.TRANSPOSE)


def wake_model():
    g = Planes(f"geometry.{NS}.wake", WAKE_SHEET, (24, 12), (0, 0, 0))
    g.bone("root")
    g.bone("aim", "root")
    g.bone("spin", "aim")
    for i in range(4):
        g.sheet_y("spin", -12, 0, 0, 24, 96, "wake", (0, 0, i * 45), (0, 0, 0))
    return g


def veil_frame(f):
    n = 256
    x, y = P.grid(n)
    r, a = np.hypot(x, y), np.arctan2(y, x)
    e = (f + 0.6) / FADE
    warp = P.fbm((a / P.TAU + 0.5) * 7, r * 3, 151, 3, 7, 4) - 0.5
    q = r + warp * 0.045
    k = np.zeros_like(r)
    for i, (gap, thin, much) in enumerate(((0.0, 0.020, 1.0), (0.16, 0.014, 0.7), (0.30, 0.011, 0.45), (0.43, 0.009, 0.28))):
        at = max(0.0, e * 1.02 - gap)
        if at > 0.01:
            k += np.exp(-((q - at) / (thin * (1 + e))) ** 2) * much
            k += np.where(q < at, np.exp(-(at - q) / 0.10), 0) * much * 0.26
    k = np.clip(k + np.exp(-(r / 0.13) ** 2) * (1 - e) * 1.1, 0, 1) * P.step(1.0, 0.90, r) * (1 - max(0, e - 0.55) * 1.6)
    return P.rgba(tone("hole", np.clip(0.42 + k * 0.7, 0, 1)), k * 0.95)


def veil_model():
    g = Planes(f"geometry.{NS}.veil", VEIL_SHEET, (6, 6), (0, 0, 0))
    g.bone("root")
    g.bone("aim", "root")
    g.sheet_z("aim", -16, -16, 0, 32, 32, "veil")
    return g


def shell_frame(f):
    n = 256
    x, y = P.grid(n)
    e = f / (FADE - 1)
    lines = np.zeros((n, n))
    for i in range(3):
        a = i * math.pi / 3
        w = (x * math.cos(a) + y * math.sin(a)) * 3.0
        lines += np.exp(-(np.abs(w - np.round(w)) / 0.045) ** 1.4) * 0.55
    noise = P.tiled(n, n, 161, 4, 4, 4)
    edge = np.maximum(np.abs(x), np.abs(y))
    k = np.clip(lines * (0.35 + 0.75 * noise) + P.step(0.86, 1.0, edge) * 0.35, 0, 1)
    keep = P.step(e * 0.95 - 0.12, e * 0.95 + 0.10, noise) if f else 1.0
    k = k * keep * (1 - 0.45 * e) + 0.06 * (1 - e)
    return P.rgba(tone("hole", np.clip(0.42 + k * 0.6, 0, 1)), k * 0.85)


def tiles(round_, low, high, r):
    out = []
    for j in range(len(low)):
        a, b = low[j], high[j]
        mid = (a + b) / 2
        tall = 2 * r * math.tan((b - a) / 2)
        wide = 2 * r * math.tan(math.pi / round_) * max(math.cos(a), math.cos(b), math.cos(mid) if a * b < 0 else 0)
        for i in range(round_):
            out.append((-math.degrees(mid), i * 360 / round_, wide, tall))
    return out


def shell_model():
    g = Planes(f"geometry.{NS}.shell", SHELL_SHEET, (8, 8), (0, 0, 0))
    g.bone("root")
    g.bone("ball", "root")
    edges = [math.radians(v) for v in np.linspace(-84, 84, 8)]
    for pitch, yaw, wide, tall in tiles(12, edges[:-1], edges[1:], 16.0):
        g.box("ball", (-wide / 2, -tall / 2, -16), (wide, tall, 0), {"north": "cell"}, (pitch, yaw, 0), (0, 0, 0))
    return g


def stars_at(d, cells, seed, share, big):
    p = d * cells
    c = np.floor(p)
    h = c[..., 0] * 127.1 + c[..., 1] * 311.7 + c[..., 2] * 74.7 + seed * 19.19
    rnd = lambda k: np.abs(np.modf(np.sin(h + k * 12.9898) * 43758.5453)[0])
    at = np.stack([rnd(1), rnd(2), rnd(3)], -1) * 0.6 + 0.2
    dist = np.linalg.norm(p - c - at, axis=-1)
    on = rnd(4) < share
    size = big * (0.5 + 0.8 * rnd(5))
    return np.where(on, np.exp(-(dist / size) ** 2) * (0.45 + 0.55 * rnd(6)), 0), rnd(7)


def field(d, seed, scale, octaves=5):
    x, y, z = (d[..., i] * scale for i in range(3))
    a = P.fbm(x + 14, y + 14, seed, octaves, 28, 28)
    b = P.fbm(y + 14, z + 14, seed + 1, octaves, 28, 28)
    c = P.fbm(z + 14, x + 14, seed + 2, octaves, 28, 28)
    w = np.abs(d) ** 3 + 1e-6
    return (a * w[..., 2] + b * w[..., 0] + c * w[..., 1]) / w.sum(-1)


def cosmos(d):
    sky = SKY_AT / np.linalg.norm(SKY_AT)
    side = np.cross(sky, (1.0, 0, 0))
    side /= np.linalg.norm(side)
    over = np.cross(side, sky)
    c = (d * sky).sum(-1)
    ang = np.arccos(np.clip(c, -1, 1))
    turn = np.arctan2((d * side).sum(-1), (d * over).sum(-1))
    cloud = field(d, 171, 3.4)
    warp = field(d, 181, 5.2, 4)
    fine = field(d, 191, 11.0, 4)
    arm = (turn / P.TAU * 3 + np.log(np.maximum(ang, 0.05)) * 1.15 + warp * 0.9) * P.TAU
    swirl = (0.5 + 0.5 * np.cos(arm)) ** 2.2 * np.exp(-((ang - 0.75) / 0.62) ** 2)
    haze = np.clip((cloud - 0.42) * 2.4, 0, 1)
    v = 0.05 + 0.42 * swirl * (0.5 + fine) + 0.26 * haze * (0.4 + fine)
    rgb = P.ramp(v, [(0, (2, 3, 12)), (0.10, (7, 10, 38)), (0.26, (20, 32, 104)), (0.44, (52, 92, 206)), (0.62, (132, 176, 250)), (0.8, (224, 238, 255)), (1, WHITE)])
    pink = np.clip((warp - 0.52) * 3.2, 0, 1) * haze
    rgb = rgb + pink[..., None] * np.array((74, 18, 96))
    ray = P.ridge(P.fbm((turn / P.TAU + 0.5) * 40, ang * 0.6, 197, 3, 40, 8)) ** 7 * np.exp(-((ang - 0.60) / 0.42) ** 2)
    rgb = rgb + (ray * 190)[..., None] * np.array((0.8, 0.92, 1.0))
    halo = np.exp(-((ang - 0.335) / 0.030) ** 2) + 0.55 * np.exp(-np.clip(ang - 0.335, 0, 9) / 0.085) * (ang > 0.335)
    rgb = rgb + np.clip(halo, 0, 1)[..., None] * 255
    dark = P.step(0.335, 0.305, ang)[..., None]
    rgb = rgb * (1 - dark) + np.array((1, 1, 6)) * dark
    clear = 1 - dark[..., 0]
    for cells, seed, share, big in ((26.0, 3, 0.10, 0.17), (15.0, 5, 0.07, 0.15), (8.0, 9, 0.05, 0.10)):
        s, hue = stars_at(d, cells, seed, share, big)
        tint = np.where(hue[..., None] > 0.7, np.array((255, 214, 232)), np.where(hue[..., None] > 0.35, np.array((206, 226, 255)), np.array(WHITE)))
        rgb = rgb + (s * clear)[..., None] * tint * 1.2
    return rgb


def shroud(d):
    y = d[..., 1]
    n = field(d, 211, 4.0)
    fine = field(d, 221, 13.0, 3)
    vein = P.ridge(n) ** 14 * 0.42
    v = 0.02 + 0.09 * n + vein * (0.1 + fine) + 0.10 * np.clip(y, 0, 1) ** 2 + 0.24 * np.exp(-((y + 0.02) / 0.05) ** 2)
    return P.ramp(v, [(0, (2, 2, 8)), (0.2, (12, 16, 44)), (0.45, (48, 70, 160)), (0.7, (150, 184, 246)), (1, WHITE)])


def dome_tiles():
    edges = [math.radians(v) for v in np.linspace(-12, 90, DOME_HIGH + 1)]
    return tiles(DOME_ROUND, edges[:-1], edges[1:], DOME_R)


def dome_sheet():
    w, h = DOME_CELL
    s = Sheet(w * 20, h * DOME_HIGH * 2)
    for k in ("in", "out"):
        for i in range(DOME_ROUND * DOME_HIGH):
            s.spot(f"{k}{i}", w, h)
    return s


def dome_picture(sheet):
    w, h = DOME_CELL
    images = {}
    for i, (pitch, yaw, wide, tall) in enumerate(dome_tiles()):
        m = np.array(rot_matrix(pitch, yaw, 0))
        x, y = P.grid(w, h)
        for k, flip, make in (("in", -1, cosmos), ("out", 1, shroud)):
            p = np.stack([x * wide / 2 * flip, -y * tall / 2, np.full_like(x, -DOME_R)], -1) @ m.T
            p /= np.linalg.norm(p, axis=-1, keepdims=True)
            images[f"{k}{i}"] = P.rgba(make(p), np.ones((h, w)))
    return sheet.paint(images)


def dome_model(sheet):
    g = Planes(f"geometry.{NS}.void_dome", sheet, (40, 40), (0, 4, 0))
    g.bone("root")
    g.bone("dome", "root")
    for i, (pitch, yaw, wide, tall) in enumerate(dome_tiles()):
        for r, face, name in ((DOME_R + DOME_GAP, "north", "out"), (DOME_R, "south", "in")):
            w, h = wide * r / DOME_R + 0.04, tall * r / DOME_R + 0.04
            g.box("dome", (-w / 2, -h / 2, -r), (w, h, 0), {face: f"{name}{i}"}, (pitch, yaw, 0), (0, 0, 0))
    return g


FLOOR_SHEET = Sheet(1024, 1024).spot("floor", 768, 768).spot("cross", 256, 256)


def floor_frame():
    n = 768
    x, y = P.grid(n)
    r, a = np.hypot(x, y), np.arctan2(y, x)
    cloud = P.fbm((x + 1) * 3, (y + 1) * 3, 231, 5, 16, 16)
    warp = P.fbm((x + 1) * 5, (y + 1) * 5, 233, 4, 16, 16)
    arm = (a / P.TAU * 4 + np.log(np.maximum(r, 0.02)) * 1.3 + warp * 0.8) * P.TAU
    swirl = (0.5 + 0.5 * np.cos(arm)) ** 3 * np.exp(-((r - 0.45) / 0.40) ** 2)
    v = 0.05 + 0.24 * swirl * (0.4 + cloud) + 0.16 * np.clip((cloud - 0.45) * 2.5, 0, 1)
    rgb = P.ramp(v, [(0, (2, 3, 14)), (0.12, (8, 12, 46)), (0.28, (24, 40, 124)), (0.5, (86, 132, 232)), (0.8, (220, 236, 255)), (1, WHITE)])
    ring = sum(np.exp(-((r - q) / 0.0045) ** 2) * m for q, m in ((0.14, 0.9), (0.31, 0.6), (0.52, 0.5), (0.74, 0.42), (0.955, 0.8)))
    spoke = np.exp(-(np.abs(np.modf(np.abs(a / P.TAU * 24 + 0.5))[0] - 0.5) * r / 0.012) ** 1.6) * P.step(0.14, 0.2, r) * 0.13
    rgb = rgb + np.clip(ring * (0.45 + warp) + spoke, 0, 1)[..., None] * np.array((190, 214, 255))
    rng = np.random.default_rng(237)
    s = np.zeros((n, n))
    for _ in range(n * n // 700):
        i, j = rng.integers(2, n - 2, 2)
        b = rng.uniform(0.3, 1.0) ** 2
        s[i, j] = max(s[i, j], b)
        if b > 0.7:
            for p, q in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                s[i + p, j + q] = max(s[i + p, j + q], b * 0.45)
    rgb = rgb + s[..., None] * 240
    floor = P.rgba(rgb, P.step(1.0, 0.992, r) * 0.97)
    n = 256
    x, y = P.grid(n)
    r = np.hypot(x, y)
    k = np.clip(np.exp(-(r / 0.20) ** 1.4) + np.exp(-(np.abs(y) / 0.02) ** 1.1) * np.clip(1 - np.abs(x), 0, 1) ** 1.6, 0, 1) * P.step(1, 0.85, r)
    return {"floor": floor, "cross": P.rgba(tone("hole", np.clip(0.4 + k, 0, 1)), k)}


def floor_model():
    g = Planes(f"geometry.{NS}.void_floor", FLOOR_SHEET, (40, 40), (0, 1, 0))
    g.bone("root")
    g.bone("disc", "root")
    g.sheet_y("disc", -31.4, 0, -31.4, 62.8, 62.8, "floor", faces=("up",))
    return g


PICTURES = {"orb": (ORB_SHEET, orb_frame), "wake": (WAKE_SHEET, wake_frame), "veil": (VEIL_SHEET, veil_frame), "shell": (SHELL_SHEET, shell_frame),
            "void_floor": (FLOOR_SHEET, floor_frame)}


def paint_one(job):
    name, args = job
    if name == "void_dome":
        return picture(name, dome_picture(dome_sheet()).convert("RGB"))
    sheet, make = PICTURES[name]
    out = make(*args)
    return picture("_".join(str(v) for v in (name, *args)), sheet.paint(out if isinstance(out, dict) else {next(iter(sheet.spots)): out}))


def main():
    only = sys.argv[sys.argv.index("--only") + 1].split(",") if "--only" in sys.argv else None
    if "--entities" not in sys.argv:
        jobs = [("void_dome", ()), ("void_floor", ())] + [("orb", (t, f)) for t in TONES for f in range(FRAMES)]
        jobs += [("wake", (t, f)) for t in TONES[:3] for f in range(FRAMES)] + [(n, (f,)) for n in ("veil", "shell") for f in range(FADE)]
        jobs = [j for j in jobs if not only or j[0] in only]
        with get_context("fork").Pool(min(4, cpu_count())) as pool:
            pool.map(paint_one, jobs, chunksize=1)
    for name, g in (("orb", orb_model()), ("wake", wake_model()), ("veil", veil_model()), ("shell", shell_model()), ("void_dome", dome_model(dome_sheet())),
                    ("void_floor", floor_model())):
        model(name, g)
    LE.write(TONES, FRAMES, FADE)
    LP.write()
    LI.write()


if __name__ == "__main__":
    main()
