import math

import numpy as np

import paint as P

WHITE = (255, 255, 255)
RISE = 21.0
LEAN = -13.0
INCLINE = 11.0
COLD = [(0, (0, 0, 3)), (0.10, (4, 6, 20)), (0.24, (18, 24, 66)), (0.42, (62, 84, 160)), (0.62, (150, 182, 236)), (0.82, (226, 240, 255)), (1, WHITE)]
HOLE = np.array((0.0, math.sin(math.radians(RISE)), -math.cos(math.radians(RISE))))


def field(d, seed, scale, octaves=5):
    x, y, z = (d[..., i] * scale for i in range(3))
    a = P.fbm(x + 14, y + 14, seed, octaves, 28, 28)
    b = P.fbm(y + 14, z + 14, seed + 1, octaves, 28, 28)
    c = P.fbm(z + 14, x + 14, seed + 2, octaves, 28, 28)
    w = np.abs(d) ** 3 + 1e-6
    return (a * w[..., 2] + b * w[..., 0] + c * w[..., 1]) / w.sum(-1)


def stars(d, cells, seed, share, big):
    p = d * cells
    c = np.floor(p)
    h = c[..., 0] * 127.1 + c[..., 1] * 311.7 + c[..., 2] * 74.7 + seed * 19.19
    rnd = lambda k: np.abs(np.modf(np.sin(h + k * 12.9898) * 43758.5453)[0])
    at = np.stack([rnd(1), rnd(2), rnd(3)], -1) * 0.6 + 0.2
    dist = np.linalg.norm(p - c - at, axis=-1)
    size = big * (0.5 + 0.8 * rnd(5))
    return np.where(rnd(4) < share, np.exp(-(dist / size) ** 2) * (0.35 + 0.65 * rnd(6)), 0), rnd(7)


def around(d):
    side = np.array((1.0, 0.0, 0.0))
    over = np.cross(side, HOLE) * -1
    if over[1] < 0:
        over = -over
    ang = np.arccos(np.clip(d @ HOLE, -1, 1))
    u, v = d @ side, d @ over
    k = math.radians(LEAN)
    return ang, u * math.cos(k) + v * math.sin(k), v * math.cos(k) - u * math.sin(k)


def sky(d):
    ang, u, v = around(d)
    turn = np.arctan2(v, u)
    warp = np.stack([field(d, s, 2.1, 4) - 0.5 for s in (301, 311, 321)], -1)
    e = d + warp * 0.75
    e = e / np.linalg.norm(e, axis=-1, keepdims=True)
    ink = field(e, 331, 3.0, 6)
    fine = field(e, 341, 9.0, 5)
    thread = P.ridge(field(e, 351, 4.4, 5)) ** 7
    _, _, vv = around(e)
    band = np.exp(-(vv / 0.34) ** 2)
    pull = np.exp(-((ang - 0.62) / 0.36) ** 2)
    calm = 0.16 + 0.84 * P.step(0.20, 0.62, ang)
    cloud = np.clip((ink - 0.46) * 3.4, 0, 1) * (0.30 + 0.90 * band)
    arm = (turn / P.TAU * 2 + np.log(np.maximum(ang, 0.04)) * 0.95 + (fine - 0.5) * 0.55) * P.TAU
    swirl = np.clip(np.cos(arm) * 0.5 + 0.5, 0, 1) ** 3 * pull
    v_ = 0.015 + cloud * (0.22 + 0.95 * np.clip(fine - 0.22, 0, 1)) + swirl * (0.12 + 0.62 * np.clip((fine - 0.34) * 2, 0, 1)) + thread * (0.10 + 0.55 * band) * (0.2 + fine)
    spray = np.clip((fine - 0.60) * 7, 0, 1) * np.clip((ink - 0.50) * 5, 0, 1)
    v_ = v_ + spray * 0.42 * (0.3 + band)
    v_ = np.minimum(v_ * calm, 0.90)
    rgb = P.ramp(v_, COLD)
    violet = np.clip((field(d, 361, 1.7, 4) - 0.50) * 3.6, 0, 1) * (cloud + 0.12)
    rgb = rgb + violet[..., None] * np.array((62, 10, 78)) - violet[..., None] * np.array((0, 16, 0))
    clear = np.clip(1 - v_ * 0.9, 0.15, 1)
    for cells, seed, share, big, much in ((62.0, 3, 0.17, 0.30, 0.9), (34.0, 5, 0.10, 0.20, 1.1), (17.0, 9, 0.07, 0.115, 1.5)):
        s, hue = stars(d, cells, seed, share, big)
        tint = np.where(hue[..., None] > 0.8, np.array((255, 216, 236)), np.where(hue[..., None] > 0.45, np.array((196, 220, 255)), np.array(WHITE)))
        rgb = rgb + (s * clear * much)[..., None] * tint
    line = np.exp(-(np.abs(d[..., 1]) / 0.045))
    return np.clip(rgb + line[..., None] * np.array((14, 22, 56)), 0, 255)


def deep(d):
    m = d * np.array((1, -1, 1))
    low = -d[..., 1]
    wave = (field(d * np.array((1, 0.35, 1)), 371, 9.0, 3) - 0.5) * 0.10 * P.step(0.0, 0.25, low)
    m = m + np.stack([wave * 0.25, wave, wave * 0.25], -1)
    m /= np.linalg.norm(m, axis=-1, keepdims=True)
    rgb = sky(m)
    rgb = rgb * np.array((0.30, 0.38, 0.58)) * (0.62 + 0.38 * np.exp(-low / 0.30))[..., None]
    line = np.exp(-(low / 0.010) ** 2) * 0.55 + np.exp(-low / 0.055) * 0.45
    return np.clip(rgb + line[..., None] * np.array((26, 38, 84)), 0, 255)


def disc(n, inner, outer, seed, arms, coil, much):
    x, y = P.grid(n)
    r, a = np.hypot(x, y) * outer, np.arctan2(y, x) / P.TAU
    lg = np.log(np.maximum(r, 0.2))
    long = P.fbm((a + coil * lg) * arms, lg * 9, seed, 5, arms, 9)
    fine = P.fbm((a + coil * lg) * arms * 2, lg * 26, seed + 7, 4, arms * 2, 26)
    k = np.clip(long * 0.75 + fine * 0.65 - 0.36, 0, 1) * 1.75
    lanes = 0.62 + 0.38 * np.cos(lg * 34 + long * 5)
    edge = P.step(inner, inner * 1.10, r) * P.step(outer, inner + (outer - inner) * 0.42, r)
    hot = np.exp(-((r - inner) / (inner * 0.42)) ** 2)
    v = np.clip((k * lanes * much + hot * 0.62) * edge, 0, 1)
    shade = np.clip(0.24 + v * 0.95, 0, 1)
    rgb = P.ramp(shade, [(0, (30, 26, 104)), (0.32, (76, 104, 214)), (0.55, (156, 194, 255)), (0.78, (232, 243, 255)), (1, WHITE)])
    return P.rgba(rgb, np.clip(v * 1.25, 0, 1))


def core(n):
    x, y = P.grid(n)
    r = np.hypot(x, y)
    return P.rgba(np.ones((n, n, 1)) * np.array((0, 0, 2)), (r < 0.985).astype(float))


def bow(n, inner, outer):
    x, y = P.grid(n)
    r, a = np.hypot(x, y) * outer, np.arctan2(x, -y)
    u = a / P.TAU + 0.5
    over = 0.5 + 0.5 * np.cos(a)
    flow = P.fbm(u * 40, r * 7, 401, 5, 40, 16)
    fine = P.fbm(u * 90, r * 22, 409, 4, 90, 40)
    wide = 0.13 + 0.50 * over ** 1.5
    q = np.clip((r - inner) / wide, 0, 4)
    k = np.exp(-(q / 0.62) ** 1.6) * (0.48 + 0.85 * np.clip(flow * 0.8 + fine * 0.6 - 0.32, 0, 1)) * (0.42 + 0.58 * over)
    k = np.clip(k + np.exp(-((r - inner) / 0.028) ** 2) * 0.9 + np.exp(-np.maximum(r - inner, 0) / 0.30) * 0.16, 0, 1)
    k = k * P.step(outer, outer - 0.12, r) * P.step(-0.62, -0.28, np.cos(a)) * P.step(inner * 0.955, inner * 0.985, r)
    rgb = P.ramp(np.clip(0.30 + k * 0.8, 0, 1), [(0, (30, 26, 104)), (0.32, (76, 104, 214)), (0.55, (156, 194, 255)), (0.78, (232, 243, 255)), (1, WHITE)])
    return P.rgba(rgb, k)
