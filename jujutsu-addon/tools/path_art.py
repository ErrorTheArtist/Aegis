import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import paint as P
import path_plan as Q
import record_art as A

S = Q.S
STRAW = [(0, (44, 24, 8)), (0.3, (122, 80, 28)), (0.55, (206, 156, 72)), (0.78, (246, 214, 138)), (1, (255, 250, 226))]
BLADE = [(0, (10, 16, 34)), (0.3, (58, 78, 116)), (0.52, (138, 164, 204)), (0.74, (214, 230, 250)), (1, (255, 255, 255))]
BONE = [(0, (30, 14, 12)), (0.28, (104, 76, 58)), (0.5, (188, 164, 128)), (0.74, (238, 224, 194)), (1, (255, 252, 240))]
FLESH = [(0, (6, 2, 8)), (0.3, (34, 10, 24)), (0.5, (72, 18, 36)), (0.7, (136, 40, 52)), (0.88, (222, 116, 104)), (1, (255, 226, 206))]
IRON = [(0, (8, 6, 12)), (0.35, (40, 32, 48)), (0.6, (92, 80, 104)), (0.82, (176, 164, 188)), (1, (246, 240, 250))]
BLUE = [(0, (3, 8, 34)), (0.25, (10, 42, 128)), (0.5, (34, 112, 238)), (0.75, (122, 206, 255)), (1, (240, 252, 255))]
BLOOD = [(0, (8, 0, 6)), (0.3, (62, 0, 16)), (0.55, (186, 12, 24)), (0.78, (255, 84, 44)), (1, (255, 226, 170))]


def turned(x, y, deg, cx=0.0, cy=0.0):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    x, y = x - cx, y - cy
    return x * c + y * s, -x * s + y * c


def dome(d, w):
    return np.sqrt(np.clip(1 - (d / w) ** 2, 0, None)) * w


def cover(d, soft):
    return np.clip(0.5 - d / soft, 0, 1)


def slab(x, y, w, h, r=0.0):
    qx, qy = np.abs(x) - w + r, np.abs(y) - h + r
    return np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - r


def put(img, rgb, a):
    img.alpha_composite(P.rgba(rgb, a))


def drop(img, a, r, k=0.7, off=(0, 0), rgb=(0, 0, 0)):
    n = np.roll(P.blur(a, r), (round(off[1]), round(off[0])), (0, 1))
    put(img, rgb, n * k)


def metal(h, n, ramp, base=0.47, lift=1.0, grain=None):
    return A.relief(h * n / 2, ramp, lift, base, grain)


def blank(w, h=None):
    return Image.new("RGBA", (w, h or w), (0, 0, 0, 0))


def katana(img, x, y, n, deg, grain):
    along, off = turned(x, y, deg)
    off = off - 0.055 * (along * 1.0) ** 2 + 0.02
    soft = 2.4 / n * 2
    tip = np.clip((0.99 - along) / 0.13, 0, 1) ** 0.62
    wide = 0.056 * tip
    d = np.maximum(np.abs(off) - wide, np.maximum(-0.42 - along, along - 0.99))
    blade = cover(d, soft)
    ridge = np.where(off > -0.004, 0.048 - (off + 0.004) * 0.85, 0.048 + (off + 0.004) * 1.5)
    rgb = metal(ridge, n, BLADE, 0.50, 1.0, grain)
    wave = off + 0.024 + 0.0055 * np.sin(along * 58) + 0.003 * np.sin(along * 131)
    rgb = rgb + (np.array((250, 253, 255)) - rgb) * (np.clip(-wave * n / 5, 0, 1) * 0.62)[..., None]
    hilt = cover(np.maximum(np.abs(off) - 0.048, np.maximum(along + 0.46, -0.94 - along)), soft)
    cross = np.abs(((along * 11 + off * 13) % 1) - 0.5) < 0.23
    other = np.abs(((along * 11 - off * 13) % 1) - 0.5) < 0.23
    wrap = np.where(cross | other, 1.0, 0.0)
    skin = metal(dome(off, 0.055) + 0.006 * wrap, n, [(0, (4, 6, 16)), (0.45, (24, 34, 78)), (0.8, (96, 122, 196)), (1, (224, 236, 255))], 0.42)
    skin = np.where((wrap < 0.5)[..., None], metal(dome(off, 0.055), n, STRAW, 0.52), skin)
    guard = np.hypot((along + 0.44) / 0.030, off / 0.135)
    pommel = np.hypot((along + 0.945) / 0.032, off / 0.062)
    solid = np.maximum(np.maximum(blade, hilt), np.maximum(cover((guard - 1) * 0.03, soft), cover((pommel - 1) * 0.03, soft)))
    drop(img, solid, n * 0.012, 0.75, (n * 0.006, n * 0.012))
    put(img, rgb, blade)
    put(img, skin, hilt)
    for g, w in ((guard, 0.030), (pommel, 0.032)):
        put(img, metal(np.sqrt(np.clip(1 - g ** 2, 0, None)) * w * 1.6, n, A.GOLD, 0.5, 1.0, grain), cover((g - 1) * 0.03, soft))


def rope(img, x, y, n, r0, w, twists, ramp, grain):
    r, a = np.hypot(x, y), np.arctan2(y, x)
    u = (r - r0) / w
    turn = (a / math.tau * twists + u * 0.42) % 1
    strand = np.sin(turn * math.pi) ** 0.55
    h = dome(r - r0, w) * (0.52 + 0.48 * strand)
    fibre = 0.5 + 0.5 * np.sin((a / math.tau * twists * 9 + u * 7) * math.tau)
    rgb = metal(h, n, ramp, 0.46, 1.0, grain) * (0.88 + 0.12 * fibre)[..., None] * (0.55 + 0.45 * np.clip(strand * 1.5, 0, 1))[..., None]
    edge = np.abs(u) - (0.90 + 0.10 * strand)
    m = cover(edge * w, 3 / n)
    drop(img, m, n * 0.014, 0.8, (n * 0.004, n * 0.012))
    put(img, rgb, m)


def shide(img, n, cx, cy, k, flip):
    zig = [(0, 0), (0.115, 0.012), (0.115, 0.105), (0.195, 0.115), (0.195, 0.215), (0.275, 0.228), (0.262, 0.345), (0.135, 0.322), (0.142, 0.232), (0.062, 0.222), (0.066, 0.126), (-0.004, 0.116)]
    pic = Image.new("L", (n, n), 0)
    d = ImageDraw.Draw(pic)
    pts = [((cx + px * k * flip) * n / 2 + n / 2, (cy + py * k) * n / 2 + n / 2) for px, py in zig]
    d.polygon(pts, fill=255)
    m = A.mask(pic.filter(ImageFilter.GaussianBlur(0.8)))
    x, y = P.grid(n)
    fold = np.floor(np.clip((y - cy) / (0.112 * k), 0, 3))
    tone = np.array((246, 249, 255), float) * (1.0 - 0.10 * (fold % 2))[..., None] - np.array((70, 48, 14), float) * np.clip((y - cy) / (0.38 * k), 0, 1)[..., None] * 0.55
    edge = m * (1 - P.blur(m, n * 0.004)) * 1.5
    drop(img, m, n * 0.010, 0.7, (n * 0.004, n * 0.010))
    put(img, tone, m)
    put(img, (36, 62, 118), np.clip(edge, 0, 1) * 0.7)


def ofuda(img, n, deg=-6.0, glyph="\u546a"):
    x, y = P.grid(n)
    u, v = turned(x, y, deg, 0.0, 0.0)
    u = u + 0.012 * np.sin(v * 4.2)
    w, h = 0.262, 0.60
    d = slab(u, v, w, h, 0.012)
    notch = np.maximum(np.abs(np.abs(u) - w) + np.abs(v + h) - 0.085, -1)
    d = np.maximum(d, -notch)
    a = cover(d, 3 / n)
    glow = np.exp(-np.maximum(d, 0) / 0.075)
    put(img, (92, 186, 255), glow * 0.72)
    drop(img, a, n * 0.012, 0.6, (n * 0.006, n * 0.014))
    paper = A.noise(n, n, 5, 14, 5)
    rgb = np.array((250, 243, 222), float) * (0.93 + 0.10 * paper)[..., None]
    curl = np.clip((v - 0.40) / 0.22, 0, 1)
    rgb = rgb * (1 - 0.30 * curl ** 2 + 0.10 * np.exp(-((v - 0.41) / 0.045) ** 2))[..., None]
    rgb = rgb * (1 - 0.12 * np.clip(u / w, 0, 1) ** 2)[..., None] - np.array((40, 16, 0), float) * (np.exp(-np.maximum(-d, 0) / 0.022) * 0.7)[..., None]
    line = np.clip(1.4 - np.abs(-d - 0.030) * n / 3.0, 0, 1)
    k = round(n * 1.0)
    big = np.asarray(Image.fromarray((A.glyphs(glyph, A.BOKU, n * 0.250, k, k, k * 0.5, k * 0.462) * 255).astype(np.uint8)).rotate(-deg * -1, Image.BICUBIC, center=(k / 2, k / 2)), float) / 255
    ink = A.brushed(big, 14, 0.24)
    marks = Image.new("L", (n, n), 0)
    dr = ImageDraw.Draw(marks)

    def q(px, py):
        c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
        return ((px * c - py * s) * n / 2 + n / 2, (px * s + py * c) * n / 2 + n / 2)

    for i, yy in enumerate((-0.50, -0.455)):
        dr.line([q(-0.13 + 0.02 * i, yy), q(-0.02, yy - 0.012), q(0.13 - 0.02 * i, yy)], fill=255, width=round(n * 0.010), joint="curve")
    dr.arc([*q(-0.052, -0.415), *q(0.052, -0.311)], 0, 360, fill=255, width=round(n * 0.008))
    dr.line([q(0, -0.415), q(0, -0.300)], fill=255, width=round(n * 0.008))
    for i in range(3):
        px = -0.075 + i * 0.075
        dr.line([q(px, 0.165), q(px + 0.012, 0.215), q(px - 0.010, 0.262), q(px + 0.004, 0.300)], fill=235, width=round(n * 0.0085), joint="curve")
    ink = np.maximum(ink, A.brushed(A.mask(marks), 9, 0.2))
    rgb = rgb + (np.array(A.SUMI, float) - rgb) * ink[..., None]
    rgb = rgb + (np.array((178, 40, 32), float) - rgb) * (line * 0.8)[..., None]
    red = slab(u, v - 0.425, 0.082, 0.082, 0.016)
    cut = A.glyphs("\u8853", A.BOKU, n * 0.068, n, n, *q(0, 0.427))
    rgb = rgb + (np.array(A.SHU, float) - rgb) * (cover(red, 3 / n) * (1 - cut) * (0.75 + 0.3 * paper))[..., None]
    put(img, rgb, a)


def star(x, y, n, r):
    pts = [(r * math.sin(i * math.tau / 5), -r * math.cos(i * math.tau / 5)) for i in range(5)]
    d = np.full(x.shape, 9.0)
    for i in range(5):
        (ax, ay), (bx, by) = pts[i], pts[(i + 2) % 5]
        t = np.clip(((x - ax) * (bx - ax) + (y - ay) * (by - ay)) / ((bx - ax) ** 2 + (by - ay) ** 2), 0, 1)
        d = np.minimum(d, np.hypot(x - ax - t * (bx - ax), y - ay - t * (by - ay)))
    return d


def sorcerer(size=Q.EMBLEM * S, glyph=True):
    k = 2
    n = size * k
    x, y = P.grid(n)
    r = np.hypot(x, y)
    a = np.arctan2(y, x)
    grain = A.noise(n, n, 6, 40, 3)
    img = blank(n)
    z = 1.04
    disc = cover(r - 0.70, 3 / n)
    drop(img, disc, n * 0.03, 0.8, rgb=(2, 6, 26))
    fog = A.noise(n, n, 21, 5, 5)
    lac = np.array((10, 24, 70), float) + np.array((26, 74, 168), float) * (np.clip(1 - np.hypot(x + 0.16, y + 0.24) * 1.15, 0, 1) ** 1.2 * (0.6 + 0.8 * fog))[..., None]
    lac = lac * (1 - 0.5 * np.clip((r - 0.45) / 0.27, 0, 1) ** 2)[..., None]
    put(img, lac, disc)
    ticks = np.abs(((a / math.tau * 40) % 1) - 0.5) < 0.17
    etch = np.maximum(np.clip(1.5 - np.abs(r - 0.615) * n / 4.5, 0, 1), np.clip(1.5 - np.abs(r - 0.530) * n / 3.6, 0, 1))
    etch = np.maximum(etch, ticks * (np.abs(r - 0.573) < 0.020))
    pent = star(x, y, n, 0.530)
    etch = np.maximum(etch, np.clip(1.5 - np.abs(pent) * n / 5.0, 0, 1) * (r < 0.535))
    put(img, (118, 196, 255), P.blur(etch, n * 0.010) * 0.8 * disc)
    put(img, P.ramp(0.62 + 0.3 * grain, A.GOLD), etch * disc)
    for cx, cy, f in ((-0.30, 0.66, 1), (0.30, 0.66, -1), (-0.70, 0.24, 1), (0.70, 0.24, -1)):
        shide(img, n, cx, cy, 0.80, -f)
    rope(img, x, y, n, 0.735, 0.078, 30, STRAW, grain)
    sword = blank(n)
    katana(sword, x * z, y * z, n, -50, grain)
    img.alpha_composite(sword.transpose(Image.FLIP_LEFT_RIGHT))
    img.alpha_composite(sword)
    ofuda(img, n)
    return P.shrink(img, k)


def horn(x, y, n, side):
    x = x * side
    t = np.linspace(0, 1, 60)
    px = 0.40 + 0.44 * np.sin(t * 1.75) - 0.24 * t ** 2.4
    py = -0.46 - 0.10 * t - 0.44 * t ** 1.7
    d = np.full(x.shape, 9.0)
    at = np.zeros_like(x)
    for i in range(60):
        q = np.hypot(x - px[i], y - py[i]) - 0.125 * (1 - t[i]) ** 0.72 - 0.004
        at = np.where(q < d, t[i], at)
        d = np.minimum(d, q)
    return d, at


def curse(size=Q.EMBLEM * S, eye=True):
    k = 2
    n = size * k
    x, y = P.grid(n)
    grain = A.noise(n, n, 9, 40, 3)
    lump = A.noise(n, n, 12, 7, 5)
    img = blank(n)
    soft = 3 / n
    for side in (-1, 1):
        d, at = horn(x, y, n, side)
        m = cover(d, soft)
        h = np.clip(-d, 0, None) ** 0.62 * 0.62 + 0.010 * np.abs(np.sin(at * 46))
        rgb = metal(h, n, IRON, 0.46, 1.0, grain) * (0.42 + 0.62 * np.clip(1.15 - at * 0.5, 0, 1))[..., None]
        rgb = rgb + np.array((190, 26, 26), float) * (np.clip(at - 0.55, 0, 1) * 1.1)[..., None]
        drop(img, m, n * 0.012, 0.8, (0, n * 0.010))
        put(img, rgb, m)
    r = np.hypot(x * 0.985, (y - 0.06) * 1.03)
    a = np.arctan2(y - 0.06, x)
    rag = 0.035 * np.sin(a * 9 + 0.6) + 0.025 * np.sin(a * 17 + 2) + 0.05 * (lump - 0.5)
    drip = 0
    for cx, long, w in ((-0.44, 0.20, 0.055), (-0.20, 0.13, 0.045), (0.07, 0.24, 0.058), (0.31, 0.15, 0.048), (0.52, 0.22, 0.045)):
        yy = 0.06 + math.sqrt(max(0, 0.76 ** 2 - cx ** 2))
        t = (y - yy) / long
        body = np.maximum(np.abs(x - cx) - w * (0.42 + 1.5 * np.exp(-np.clip(t + 0.10, 0, 9) * 4.5)), np.maximum(yy - 0.12 - y, y - yy - long))
        bead = np.hypot(x - cx, (y - yy - long) * np.where(y < yy + long, 0.62, 1.0)) - w * 0.74
        drip = np.minimum(drip, np.minimum(body, bead)) if isinstance(drip, np.ndarray) else np.minimum(body, bead)
    head = np.minimum(r - 0.80 - rag * 0.6, drip)
    mouth_x, mouth_y = x / 0.575, (y - 0.075) / 0.525
    maw = np.hypot(mouth_x, mouth_y)
    body = cover(head, soft)
    skin = np.clip(-head, 0, 0.20) ** 0.55 * 0.36 + 0.030 * lump + 0.022 * np.exp(-((maw - 1.19) / 0.055) ** 2)
    vein = np.abs(A.noise(n, n, 31, 9, 4) - 0.5)
    skin = skin + 0.008 * np.exp(-(vein / 0.018) ** 2)
    flesh = metal(skin, n, FLESH, 0.36, 1.0, grain)
    flesh = flesh * (0.72 + 0.4 * np.clip(0.5 - y * 0.6, 0, 1))[..., None]
    drop(img, body, n * 0.02, 0.85, rgb=(20, 0, 4))
    put(img, flesh, body)
    rim = np.exp(-np.maximum(-head, 0) / 0.020) * body
    put(img, (255, 62, 40), rim * 0.55 * np.clip(0.55 - y * 0.3 + np.abs(x) * 0.4, 0, 1))
    for cx, cy, w, tilt in ((-0.60, -0.36, 0.074, 34), (0.61, -0.34, 0.066, -32), (-0.70, 0.13, 0.050, 82), (0.71, 0.17, 0.056, -84), (0.0, -0.655, 0.066, 0), (-0.52, 0.52, 0.044, -40), (0.50, 0.56, 0.050, 38)):
        small_eye(img, x, y, n, cx, cy, w, tilt)
    hole = cover((maw - 1.10) * 0.5, soft)
    deep = np.array((58, 4, 12), float) * np.clip(1.15 - maw * 0.55, 0, 1)[..., None]
    put(img, deep, hole)
    gum = np.clip(1 - np.abs(maw - 1.11 - (lump - 0.5) * 0.10) / 0.15, 0, 1)
    ang = np.arctan2(mouth_y, mouth_x)
    count = 22
    gumh = gum ** 0.5 * 0.055 * (0.66 + 0.34 * np.abs(np.sin(ang * count / 2)) ** 0.6) + 0.010 * lump
    put(img, metal(gumh, n, [(0, (24, 2, 8)), (0.4, (112, 18, 30)), (0.7, (204, 66, 70)), (1, (255, 220, 208))], 0.40, 1.0, grain), P.step(0.0, 0.42, gum))
    teeth(img, n, mouth_x, mouth_y, count, 0.0, 1.075, 0.50, 0.92, grain, 5)
    teeth(img, n, mouth_x, mouth_y, count, 0.5, 1.10, 0.36, 1.0, grain, 8)
    if eye:
        put_eye(img, n)
    return P.shrink(img, k)


def small_eye(img, x, y, n, cx, cy, w, tilt):
    u, v = turned(x, y, tilt, cx, cy)
    lid = np.abs(v) - 0.56 * w * np.clip(1 - (u / w) ** 2, 0, None)
    m = cover(np.maximum(lid, np.abs(u) - w), 3 / n)
    put(img, (8, 0, 4), P.blur(m, n * 0.006) * 0.95)
    rr = np.hypot(u, v) / w
    rgb = P.ramp(np.clip(1.05 - rr * 0.95, 0, 1), [(0, (84, 0, 8)), (0.45, (232, 44, 20)), (0.8, (255, 186, 60)), (1, (255, 246, 196))])
    rgb = rgb * (1 - np.clip((0.15 * w - np.abs(u)) * n / 2, 0, 1) * (np.abs(v) < 0.5 * w))[..., None]
    put(img, rgb, m)
    put(img, (255, 255, 255), np.clip(1 - np.hypot(u + 0.26 * w, v + 0.2 * w) / (0.13 * w), 0, 1))


def teeth(img, n, mx, my, count, shift, root, reach, fat, grain, seed):
    ang = np.arctan2(my, mx)
    r = np.hypot(mx, my)
    rng = np.random.default_rng(seed)
    i = np.floor(ang / math.tau * count + shift + 0.5).astype(int) % count
    mid = (np.floor(ang / math.tau * count + shift + 0.5) - shift) * math.tau / count
    vert = np.abs(np.sin(mid))
    long = (reach * (0.42 + 0.58 * vert ** 0.8)) * rng.uniform(0.84, 1.14, count)[i]
    lean = rng.uniform(-0.06, 0.06, count)[i]
    along = r * np.cos(ang - mid)
    off = r * np.sin(ang - mid) + lean * (root - along)
    t = np.clip((root - along) / long, 0, 1.2)
    w = math.pi / count * fat * np.clip(1 - t, 0, 1) ** 0.62 * root
    d = np.maximum(np.abs(off) - w, along - root)
    m = cover(d * 0.55, 3 / n) * (t < 1)
    h = np.sqrt(np.clip(1 - (off / np.maximum(w, 1e-4)) ** 2, 0, None)) * w * 0.72
    rgb = metal(h, n, BONE, 0.53, 0.9, grain)
    rgb = rgb * (1 - 0.55 * np.exp(-t / 0.10))[..., None] + np.array((90, 10, 10), float) * np.exp(-t / 0.13)[..., None]
    drop(img, m, n * 0.007, 0.9, (n * 0.002, n * 0.006), (16, 0, 2))
    put(img, rgb, m)


def eyeball(n, look=(0.0, 0.0), lid=1.0, pinch=1.0, glow=1.0):
    k = 2
    n = n * k
    x, y = P.grid(n)
    r = np.hypot(x, y)
    img = blank(n)
    put(img, (255, 40, 20), np.exp(-np.maximum(r - 0.70, 0) / 0.085) * 0.55 * glow)
    ball = cover(r - 0.72, 3 / n)
    shade = np.clip(1.05 - np.hypot(x + 0.22, y + 0.28) * 0.85, 0, 1)
    vein = np.exp(-(np.abs(A.noise(n, n, 44, 11, 4) - 0.5) / 0.022) ** 2) * np.clip((r - 0.34) / 0.3, 0, 1)
    white = np.array((250, 226, 196), float) * (0.42 + 0.60 * shade)[..., None]
    white = white + (np.array((176, 14, 18), float) - white) * (vein * 0.85)[..., None]
    white = white + (np.array((120, 6, 14), float) - white) * (np.clip((r - 0.50) / 0.22, 0, 1) ** 1.5 * 0.85)[..., None]
    put(img, white, ball)
    cx, cy = look
    u, v = (x - cx) / math.sqrt(max(0.2, 1 - cx * cx)), (y - cy) / math.sqrt(max(0.2, 1 - cy * cy))
    q = np.hypot(u, v)
    a = np.arctan2(v, u)
    spokes = P.fbm((a / math.tau + 0.5) * 34, q * 3, 8, 4, 34, 5)
    iris = P.ramp(np.clip(1.10 - q / 0.44 * 0.95 + (spokes - 0.5) * 0.75, 0, 1), [(0, (70, 0, 6)), (0.35, (196, 16, 14)), (0.62, (255, 104, 24)), (0.85, (255, 206, 84)), (1, (255, 250, 206))])
    iris = iris * (1 - 0.8 * np.exp(-((q - 0.435) / 0.030) ** 2))[..., None]
    put(img, iris, cover(q - 0.44, 4 / n) * ball)
    slit = np.abs(u) - 0.105 * pinch * np.sqrt(np.clip(1 - (v / 0.375) ** 2, 0, None))
    slit = np.maximum(slit, np.abs(v) - 0.375)
    put(img, (255, 236, 150), np.exp(-np.maximum(slit, 0) / 0.022) * 0.65 * cover(q - 0.40, 0.04) * ball)
    put(img, (8, 0, 4), cover(slit, 3 / n) * ball)
    put(img, (255, 255, 255), np.clip(1 - np.hypot(x + 0.22, (y + 0.27) * 1.25) / 0.115, 0, 1) ** 0.6 * 0.95 * ball)
    put(img, (255, 220, 200), np.clip(1 - np.hypot(x - 0.24, y - 0.30) / 0.055, 0, 1) * 0.7 * ball)
    if lid < 1:
        top = -0.74 + (0.74 + 0.10) * (1 - lid)
        bot = 0.74 - (0.74 - 0.10) * (1 - lid)
        bow = 0.10 * np.clip(1 - (x / 0.72) ** 2, 0, 1)
        up = cover(y - top - bow * (1 - lid * 0.6), 3 / n)
        low = cover(bot - bow * (1 - lid) - y, 3 / n)
        shut = np.maximum(up, low) * ball
        fold = metal(np.sqrt(np.clip(0.74 ** 2 - r ** 2, 0, None)) * 0.55 + 0.014 * np.sin((y - np.sign(y) * bow) * 46), n, FLESH, 0.42)
        put(img, fold, shut)
        put(img, (10, 0, 4), np.clip(1 - np.abs(np.where(y < (top + bot) / 2, y - top - bow * (1 - lid * 0.6), y - bot + bow * (1 - lid))) * n / 12, 0, 1) * ball * 0.9)
    return P.shrink(img, k)


def put_eye(img, n):
    m = round(n * Q.EYE / Q.EMBLEM)
    e = eyeball(m // 2).resize((m, m), Image.LANCZOS)
    A.paste(img, e, (n - m) / 2, n * 0.53 - m / 2)


def fire(which, frames=Q.FLIP[2]):
    n = Q.FLIP[0]
    x, y = P.grid(n)
    ramp, seed = (BLUE, 71) if which == "sorcerer" else (BLOOD, 83)
    strip = blank(n * frames, n)
    r = np.hypot(x, y)
    up = np.clip(-y / np.maximum(r, 1e-3), 0, 1) ** 1.3
    tall = 0.13 + 0.30 * up
    for f in range(frames):
        t = f / frames
        warp = P.fbm(x * 1.5 + 3, y * 1.5 + t * 3 + 3, seed + 5, 3, 6, 3) - 0.5
        a = P.fbm(x * 5.4 + 6 + warp * 1.7, y * 2.3 + t * 4 + 4, seed, 5, 12, 4)
        v = np.clip(1.22 - (r - 0.40) / tall + (a - 0.5) * 2.5 - 1.5 * P.step(0.58, 0.98, r), 0, 1.4)
        tone = np.clip(0.10 + v * 0.62 + 0.20 * np.clip(1 - np.abs(v - 0.34) / 0.26, 0, 1), 0, 1)
        al = P.step(0.02, 0.42, v) * np.clip((1 - np.maximum(np.abs(x), np.abs(y))) * 9, 0, 1)
        if which == "curse":
            hot = np.maximum(np.clip(1 - np.abs(v - 0.26) / 0.40, 0, 1), 0.55 * np.clip(1 - np.abs(v - 0.86 - 0.3 * warp) / 0.13, 0, 1) * up)
            rgb = P.ramp(0.18 + 0.66 * hot, ramp)
        else:
            rgb = P.ramp(tone, ramp)
        strip.paste(P.rgba(rgb, al * 0.96), (f * n, 0))
    return strip


LOOKS = [(0, 0, 1, 1), (0, 0, 1, 1), (0, 0, 1, 1.12), (0, 0, 1, 1), (-0.10, 0.02, 1, 0.9), (-0.22, 0.03, 1, 0.8), (-0.24, 0.03, 1, 0.8), (-0.24, 0.03, 1, 0.85), (-0.24, 0.02, 1, 0.8), (0.04, 0.0, 1, 0.8),
         (0.22, 0.0, 1, 0.8), (0.25, 0.01, 1, 0.8), (0.25, 0.01, 1, 0.85), (0.24, 0.0, 1, 0.8), (0.10, 0, 0.62, 0.9), (0, 0, 0.12, 0.9), (0, 0, 0.0, 0.9), (0, 0, 0.45, 0.7), (0, 0, 0.9, 0.62), (0, 0, 1, 0.75)]


def wink():
    n = Q.WINK[0]
    strip = blank(n * len(LOOKS), n)
    seen = {}
    for i, (a, b, lid, pinch) in enumerate(LOOKS):
        if (a, b, lid, pinch) not in seen:
            seen[a, b, lid, pinch] = eyeball(n, (a, b), lid, pinch, 0.9)
        strip.paste(seen[a, b, lid, pinch], (i * n, 0))
    return strip


def halo(which):
    n = 256
    x, y = P.grid(n)
    r = np.hypot(x, y)
    a = np.arctan2(y, x)
    ray = 0.62 + 0.38 * np.cos(a * 12 + 1.2 * np.sin(a * 5)) ** 2
    glow = np.exp(-((r - 0.60) / 0.16) ** 2) * ray + np.clip(1 - r, 0, 1) ** 2 * 0.5
    return P.rgba((150, 214, 255) if which == "sorcerer" else (255, 92, 50), np.clip(glow, 0, 1) * np.clip((1 - r) * 6, 0, 1))


def shape(w, h, draw, k=2, soft=0.0):
    img = Image.new("L", (w * k, h * k), 0)
    draw(ImageDraw.Draw(img), k)
    img = img.resize((w, h), Image.BOX)
    return A.mask(img.filter(ImageFilter.GaussianBlur(soft)) if soft else img)


def pagoda(d, k, x, y, s, tiers=3):
    for i in range(tiers):
        w = s * (1.0 - 0.19 * i)
        y0 = y - i * s * 0.50
        d.rectangle([(x - w * 0.30) * k, (y0 - s * 0.36) * k, (x + w * 0.30) * k, (y0 + s * 0.02) * k], fill=255)
        roof = [(-0.66, 0.02), (-0.60, -0.06), (-0.40, -0.13), (-0.20, -0.25), (0.20, -0.25), (0.40, -0.13), (0.60, -0.06), (0.66, 0.02), (0.42, -0.005), (-0.42, -0.005)]
        d.polygon([((x + px * w) * k, (y0 - s * 0.28 + py * s) * k) for px, py in roof], fill=255)
    top = y - (tiers - 1) * s * 0.50 - s * 0.53
    d.rectangle([(x - s * 0.012) * k, (top - s * 0.42) * k, (x + s * 0.012) * k, (top + s * 0.04) * k], fill=255)
    for i in range(4):
        d.rectangle([(x - s * 0.045) * k, (top - s * (0.10 + 0.07 * i)) * k, (x + s * 0.045) * k, (top - s * (0.08 + 0.07 * i)) * k], fill=255)


def torii(d, k, x, y, s):
    for side in (-1, 1):
        d.polygon([((x + side * s * 0.36) * k, (y - s * 0.86) * k), ((x + side * s * 0.43) * k, (y - s * 0.86) * k), ((x + side * s * 0.50) * k, y * k), ((x + side * s * 0.41) * k, y * k)], fill=255)
    beam = [(-0.74, -1.06), (-0.40, -0.985), (0, -0.965), (0.40, -0.985), (0.74, -1.06), (0.70, -0.93), (0.38, -0.865), (0, -0.85), (-0.38, -0.865), (-0.70, -0.93)]
    d.polygon([((x + px * s) * k, (y + py * s) * k) for px, py in beam], fill=255)
    d.rectangle([(x - s * 0.55) * k, (y - s * 0.72) * k, (x + s * 0.55) * k, (y - s * 0.645) * k], fill=255)
    d.rectangle([(x - s * 0.045) * k, (y - s * 0.88) * k, (x + s * 0.045) * k, (y - s * 0.66) * k], fill=255)


def cedar(d, k, x, y, s, rng):
    pts = [(x, y - s)]
    rows = 11
    side = []
    for i in range(1, rows + 1):
        t = i / rows
        wide = s * 0.17 * t ** 0.85
        for sgn in (-1, 1):
            side.append((sgn, x + sgn * wide * rng.uniform(0.85, 1.2), y - s * (1 - t) + rng.uniform(-1, 1) * s * 0.008, x + sgn * wide * 0.42, y - s * (1 - t) - s * 0.012))
    right = [p for q in side if q[0] > 0 for p in ((q[1], q[2]), (q[3], q[4]))]
    left = [p for q in side if q[0] < 0 for p in ((q[1], q[2]), (q[3], q[4]))]
    pts += right + left[::-1]
    d.polygon([(a * k, b * k) for a, b in pts], fill=255)
    d.rectangle([(x - s * 0.012) * k, (y - s * 0.1) * k, (x + s * 0.012) * k, (y + s * 0.1) * k], fill=255)


def branch(d, k, x, y, ang, long, w, rng, deep=0):
    if long < 5 or deep > 7:
        return
    pts = [(x, y)]
    for i in range(5):
        ang += rng.uniform(-0.26, 0.26)
        x += math.cos(ang) * long / 5
        y += math.sin(ang) * long / 5
        pts.append((x, y))
        thick = w * (1 - 0.34 * (i + 1) / 5)
        d.line([(pts[-2][0] * k, pts[-2][1] * k), (x * k, y * k)], fill=255, width=max(1, round(thick * k)))
        d.ellipse([(x - thick / 2) * k, (y - thick / 2) * k, (x + thick / 2) * k, (y + thick / 2) * k], fill=255)
        if i > 1 and rng.random() < 0.55:
            branch(d, k, x, y, ang + rng.choice([-1, 1]) * rng.uniform(0.5, 1.05), long * rng.uniform(0.34, 0.62), thick * 0.62, rng, deep + 1)
    branch(d, k, x, y, ang + rng.uniform(-0.5, 0.5), long * 0.62, w * 0.60, rng, deep + 1)


def grasp(d, k, x, y, s, lean, rng, side=1):
    def limb(pts, w0, w1):
        for i, (a, b) in enumerate(zip(pts, pts[1:])):
            t = w0 + (w1 - w0) * i / max(1, len(pts) - 1)
            u = w0 + (w1 - w0) * (i + 1) / max(1, len(pts) - 1)
            n = max(2, int(math.hypot(b[0] - a[0], b[1] - a[1]) / 1.2))
            for j in range(n + 1):
                q = j / n
                r = (t + (u - t) * q) / 2
                cx, cy = a[0] + (b[0] - a[0]) * q, a[1] + (b[1] - a[1]) * q
                d.ellipse([(cx - r) * k, (cy - r) * k, (cx + r) * k, (cy + r) * k], fill=255)

    c, q = math.cos(lean), math.sin(lean)

    def at(px, py):
        px *= side
        return (x + (px * c - py * q) * s, y + (px * q + py * c) * s)

    limb([at(-0.06, 1.7), at(-0.10, 1.1), at(-0.04, 0.62), at(0.0, 0.26)], 0.34 * s, 0.20 * s)
    limb([at(-0.02, 0.26), at(-0.07, 0.02), at(-0.10, -0.14)], 0.22 * s, 0.17 * s)
    limb([at(0.02, 0.26), at(0.04, 0.02), at(0.05, -0.16)], 0.22 * s, 0.17 * s)
    limb([at(0.05, 0.24), at(0.15, 0.04), at(0.18, -0.09)], 0.18 * s, 0.15 * s)
    fingers = (((-0.13, -0.13), -0.30, 0.25, (0.10, 0.62, 0.95)), ((-0.03, -0.17), -0.10, 0.29, (0.06, 0.50, 0.90)), ((0.08, -0.16), 0.08, 0.27, (0.04, 0.50, 0.85)), ((0.18, -0.08), 0.28, 0.21, (0.06, 0.50, 0.80)))
    for (px, py), a, long, turns in fingers:
        pts = [(px, py)]
        ang = a * rng.uniform(0.85, 1.2)
        for step, t in zip((1.0, 0.72, 0.52), turns):
            ang += t * rng.uniform(0.55, 0.85) * (0.4 if step == 1.0 else 1)
            px, py = px + math.sin(ang) * long * step, py - math.cos(ang) * long * step
            pts.append((px, py))
        limb([at(*o) for o in pts], 0.125 * s, 0.070 * s)
        for o in pts[1:3]:
            limb([at(*o), at(o[0] + 0.002, o[1])], 0.128 * s, 0.128 * s)
        ang += 0.35
        limb([at(*pts[-1]), at(px + math.sin(ang) * 0.07, py - math.cos(ang) * 0.07), at(px + math.sin(ang + 0.3) * 0.14, py - math.cos(ang + 0.3) * 0.14)], 0.062 * s, 0.006 * s)
    limb([at(-0.08, 0.20), at(-0.24, 0.06), at(-0.34, -0.10), at(-0.33, -0.25)], 0.17 * s, 0.085 * s)
    limb([at(-0.33, -0.25), at(-0.30, -0.32), at(-0.25, -0.38)], 0.070 * s, 0.006 * s)


def drift(w, h, seed, stretch=3.0, cells=3):
    x, y = np.meshgrid((np.arange(w) + 0.5) / w * cells, (np.arange(h) + 0.5) / h * cells * stretch)
    warp = P.fbm(x + 3, y * 0.6 + 1, seed + 3, 4, 8, 16) - 0.5
    return P.fbm(x + warp * 1.3, y + warp * 0.8, seed, 6, cells + 2, round(cells * stretch) + 2)


def strips(w, h, seed, spots):
    img = blank(w, h)
    rng = np.random.default_rng(seed)
    for px, py, s, deg in spots:
        tw, th = round(s * S), round(s * 2.35 * S)
        b = Image.new("RGBA", (tw * 3, th * 2), (0, 0, 0, 0))
        d = ImageDraw.Draw(b)
        x0, y0 = tw, th // 2
        d.rectangle([x0, y0, x0 + tw, y0 + th], fill=(232, 240, 255, 255))
        ink = (24, 40, 86, 255)
        d.rectangle([x0 + tw * 0.10, y0 + th * 0.045, x0 + tw * 0.90, y0 + th * 0.955], outline=(120, 140, 190, 255), width=max(1, tw // 16))
        for i in range(5):
            yy = y0 + th * (0.16 + 0.15 * i)
            pts = [(x0 + tw * (0.28 + 0.44 * j / 4), yy + rng.uniform(-1, 1) * th * 0.035) for j in range(5)]
            d.line(pts, fill=ink, width=max(2, tw // 9))
        d.line([(x0 + tw * 0.5, y0 + th * 0.12), (x0 + tw * 0.5, y0 + th * 0.80)], fill=ink, width=max(2, tw // 9))
        b = b.rotate(deg, Image.BICUBIC)
        a = np.asarray(b.getchannel("A"), float) / 255
        g = P.rgba((86, 176, 255), P.blur(a, S * 2.2) * 0.95)
        g.alpha_composite(b)
        A.paste(img, g, px * S - b.width / 2, py * S - b.height / 2)
    return img


TRIM = {"sorcerer": A.GOLD, "curse": [(0, (18, 4, 6)), (0.35, (84, 22, 22)), (0.6, (168, 62, 44)), (0.82, (236, 150, 104)), (1, (255, 236, 208))]}
BURN = {"sorcerer": (150, 214, 255), "curse": (255, 84, 42)}
LAC = {"sorcerer": (14, 14, 28), "curse": (20, 7, 11)}
OTHER = {"sorcerer": "curse", "curse": "sorcerer"}


def half(side, look, paint):
    x0, y0, gw, gh = Q.LEFT if side == "sorcerer" else Q.RIGHT
    w, h = gw * S, gh * S
    gx, gy = A.grid(w, h)
    rgb = paint(w, h, gx, gy)
    edge = seam_edge(side, gx, gy)
    e = np.minimum(np.minimum(gx if side == "sorcerer" else w - gx, gy), h - gy) / S
    ramp = TRIM[look]
    vig = np.clip(1 - np.minimum(e, np.maximum(edge, 0) * 1.4) / 26, 0, 1) ** 2
    rgb = rgb * (1 - 0.62 * vig)[..., None]
    rgb = np.where((e < 3.4)[..., None], np.array(LAC[look], float) * (1 + 0.8 * np.exp(-((e - 0.8) / 0.4) ** 2))[..., None], rgb)
    for at, wide in ((3.7, 0.62), (6.2, 0.22)):
        near = np.exp(-((e - at) / (wide * 0.85)) ** 2)
        gold = A.relief(near * S, ramp, 1.6, 0.52, A.noise(w, h, 6, 30, 3))
        g = np.clip(near * (1.7 if wide > 0.5 else 0.9), 0, 1)
        rgb = rgb * (1 - g[..., None]) + gold * g[..., None]
    far = np.maximum(edge, 0)
    hot = np.exp(-far / 2.2) * 0.85 + np.exp(-far / 9) * 0.38
    rgb = rgb + (np.array(BURN[look], float) - rgb) * hot[..., None]
    rgb = rgb + (255 - rgb) * (np.exp(-far / 0.55) * 0.9)[..., None]
    out = P.rgba(rgb, np.clip(edge * S / 1.4 + 0.5, 0, 1))
    c = A.corner(24 * S, 3, ramp)
    fx = side == "curse"
    for fy in (False, True):
        t = c.transpose(Image.FLIP_LEFT_RIGHT) if fx else c
        t = t.transpose(Image.FLIP_TOP_BOTTOM) if fy else t
        A.paste(out, t, w - 24 * S if fx else 0, h - 24 * S if fy else 0)
    return out


def scene(which):
    x0, y0 = (Q.LEFT if which == "sorcerer" else Q.RIGHT)[:2]
    hx, hy = (Q.HEART[which][0] - x0) * S, (Q.HEART[which][1] - y0) * S

    def paint(w, h, gx, gy):
        u, v = gx / w, gy / h
        img = (dusk if which == "sorcerer" else dread)(w, h, gx, gy, u, v, np.hypot(gx - hx, gy - hy) / S, hx, hy)
        rgb = np.asarray(img.convert("RGB"), float)
        dark = np.array((5, 9, 26) if which == "sorcerer" else (14, 3, 7), float)
        return rgb + (dark - rgb) * (P.step(0.56, 0.76, v) * 0.80)[..., None]

    return half(which, which, paint)


def scales(gx, gy, r):
    best = np.zeros(gx.shape)
    done = np.zeros(gx.shape, bool)
    row = np.floor(gy / (r * 0.5)).astype(int)
    for k in range(2, -1, -1):
        rr = row + k
        cy = rr * r * 0.5
        shift = (rr % 2) * r
        cx = (np.floor((gx - shift) / (2 * r)) + 0.5) * 2 * r + shift
        d = np.hypot(gx - cx, gy - cy - r * 0.5) / r
        hit = (d < 1) & ~done
        ring = np.clip(1 - np.abs(((d * 3.4) % 1) - 0.5) * 3.2, 0, 1)
        best = np.where(hit, ring, best)
        done |= hit
    return best


def page(which):
    side = OTHER[which]

    def paint(w, h, gx, gy):
        n = A.noise(w, h, 61, 4, 6)
        u, v = gx / w, gy / h
        base = np.array((11, 17, 44) if which == "sorcerer" else (30, 6, 12), float)
        tint = np.array((30, 62, 132) if which == "sorcerer" else (110, 18, 20), float)
        near = (1 - u) if side == "curse" else u
        rgb = base + tint * (0.55 * n * (0.35 + 0.9 * near ** 2))[..., None]
        wave = scales(gx, gy, 11.0 * S) * P.step(0.55, 1.0, v + (n - 0.5) * 0.3)
        rgb = rgb + np.array((74, 122, 206) if which == "sorcerer" else (190, 44, 34), float) * (wave * 0.16)[..., None]
        mark = A.glyphs(Q.PATHS[which][0][1 if which == "curse" else 0], A.BOKU, 150 * S, w, h, w * (0.60 if side == "curse" else 0.40), h * 0.50)
        rgb = rgb + np.array((90, 140, 220) if which == "sorcerer" else (200, 40, 34), float) * (A.brushed(mark, 5, 0.4) * 0.10)[..., None]
        return rgb * (0.94 + 0.10 * A.noise(w, h, 62, 70, 2))[..., None]

    return half(side, which, paint)


def lit(which):
    x0, y0, gw, gh = Q.LEFT if which == "sorcerer" else Q.RIGHT
    k = 2
    w, h = gw * k, gh * k
    gx, gy = A.grid(w, h)
    edge = seam_edge(which, gx * S / k, gy * S / k)
    e = np.minimum(np.minimum(gx if which == "sorcerer" else w - gx, gy), h - gy) / k
    hx, hy = Q.HEART[which][0] - x0, Q.HEART[which][1] - y0
    dx, dy = gx / k - hx, gy / k - hy
    r, a = np.hypot(dx, dy), np.arctan2(dy, dx)
    ray = np.clip(np.cos(a * 18) * 0.5 + 0.5, 0, 1) ** 3 * np.exp(-r / 78) * P.step(44, 64, r)
    glow = np.exp(-np.maximum(np.minimum(e - 3, np.maximum(edge, 0)), 0) / 7) * 0.62 + ray * 0.62 + np.exp(-((r - 58) / 13) ** 2) * 0.42
    return P.rgba((164, 220, 255) if which == "sorcerer" else (255, 126, 70), np.clip(glow, 0, 0.9) * np.clip(edge * k + 0.5, 0, 1) * (e > 0))


def name(which):
    gw, gh = Q.NAMES[which][2:]
    w, h = gw * S, gh * S
    kanji, english = Q.PATHS[which]
    big = A.brushed(A.glyphs(kanji, A.BOKU, 29 * S, w, h, w * 0.5, 16.5 * S, 0.06), 4 if which == "sorcerer" else 6, 0.22)
    word = A.glyphs(english, A.ANTIQUE, 12.6 * S, w, h, w * 0.5, 38 * S, 0.045)
    img = blank(w, h)
    glow = (60, 140, 255) if which == "sorcerer" else (236, 28, 18)
    both = np.maximum(big, word)
    put(img, (0, 0, 0), np.clip(P.blur(both, 2.2 * S) * 1.5, 0, 0.9))
    put(img, glow, np.clip(P.blur(both, 1.5 * S) * 1.25, 0, 1))
    top = P.ramp(np.clip(A.grid(w, h)[1] / (30 * S), 0, 1), [(0, (255, 255, 255)), (0.6, (222, 240, 255) if which == "sorcerer" else (255, 226, 206)), (1, (150, 204, 255) if which == "sorcerer" else (255, 132, 96))])
    put(img, top, big)
    put(img, (244, 232, 204) if which == "sorcerer" else (255, 226, 200), word)
    return img


def column(which, kanji=None):
    kanji = kanji or Q.SCROLLS[which][0]
    w, h = Q.SCROLL[0], Q.SCROLL[1] * len(kanji)
    a = A.brushed(A.glyphs(kanji, A.BOKU, w * 0.80, w, h, w * 0.5, h * 0.5, Q.SCROLL[1] / (w * 0.80) - 1, True), {"sorcerer": 14, "curse": 23, "gojo": 37}[which] + ord(kanji[0]) % 7 * (which == "gojo" and len(kanji) > 3), 0.30)
    gx, gy = A.grid(w, h)
    img = blank(w, h)
    edge = np.clip(np.minimum(np.minimum(gx, w - gx), np.minimum(gy, h - gy)) / 14, 0, 1)
    if which == "sorcerer":
        put(img, (4, 14, 58), np.clip(P.blur(a, 9) * 1.8, 0, 0.92) * edge)
        put(img, (46, 128, 255), np.clip(P.blur(a, 5) * 1.5, 0, 1) * edge)
        put(img, P.ramp(np.clip(P.fbm(gx / 70, gy / 70, 31, 4, 8, 12) * 1.25 - 0.1, 0, 1), [(0, (126, 196, 255)), (0.5, (220, 242, 255)), (1, (255, 255, 255))]), a)
    elif which == "gojo":
        put(img, (16, 4, 70), np.clip(P.blur(a, 10) * 1.9, 0, 0.94) * edge)
        put(img, P.ramp(np.clip(gy / h, 0, 1), [(0, (40, 150, 255)), (0.5, (104, 84, 255)), (1, (190, 60, 255))]), np.clip(P.blur(a, 5) * 1.7, 0, 1) * edge)
        put(img, P.ramp(np.clip(P.fbm(gx / 60, gy / 60, 41, 4, 8, 14) * 1.3 - 0.12, 0, 1), [(0, (158, 206, 255)), (0.5, (236, 244, 255)), (1, (255, 255, 255))]), a)
    else:
        drip = np.zeros((h, w))
        rng = np.random.default_rng(12)
        for _ in range(26):
            x, y = int(rng.uniform(0.16, 0.84) * w), int(rng.uniform(0.12, 0.95) * h)
            if a[y, x] > 0.7:
                long, fat = rng.uniform(24, 78), rng.uniform(1.6, 3.6)
                t = np.clip((gy - y) / long, 0, 1)
                drip = np.maximum(drip, np.clip(fat * (1 - 0.55 * t) + 0.5 - np.abs(gx - x), 0, 1) * (gy >= y) * (gy < y + long))
                drip = np.maximum(drip, np.clip(fat * 1.15 + 0.5 - np.hypot(gx - x, gy - y - long), 0, 1))
        a = np.maximum(a, drip)
        put(img, (120, 0, 8), np.clip(P.blur(a, 11) * 1.7, 0, 0.9) * edge)
        put(img, (255, 48, 24), np.clip(P.blur(a, 6) * 2.9, 0, 1) * edge)
        put(img, (255, 222, 168), np.clip(P.blur(a, 2.6) * 2.6, 0, 1) * edge)
        put(img, (10, 0, 6), np.clip((P.blur(a, 1.2) - 0.42) * 4, 0, 1))
    return img


def still(which, size):
    w, h = 172, 172 * size[1] / size[0]
    x0, y0 = Q.HEART[which][0] - w / 2 + (6 if which == "sorcerer" else -6), Q.HEART[which][1] - h / 2 + 4
    sx, sy = (Q.LEFT if which == "sorcerer" else Q.RIGHT)[:2]
    img = Image.new("RGBA", (round(w * S), round(h * S)), (5, 9, 26, 255) if which == "sorcerer" else (14, 3, 7, 255))
    img.alpha_composite(scene(which).crop((round((x0 - sx) * S), round((y0 - sy) * S), round((x0 - sx + w) * S), round((y0 - sy + h) * S))))
    at = lambda box, up=0: (round((Q.HEART[which][0] - x0 - box / 2) * S), round((Q.HEART[which][1] - y0 - box / 2 + up) * S))
    flame = fire(which).crop((512, 0, 768, 256)).resize((Q.FIRE * S,) * 2, Image.BICUBIC)
    for part, spot in ((flame, at(Q.FIRE, -6)), ((sorcerer() if which == "sorcerer" else curse()), at(Q.EMBLEM))):
        sheet = blank(*img.size)
        sheet.paste(part, spot)
        img.alpha_composite(sheet)
    return img.convert("RGB").resize(size, Image.LANCZOS)


def spark():
    w, h, frames = Q.SPARK
    k = h / Q.SEAM[3]
    strip = blank(w * frames, h)
    gx, gy = A.grid(w, h)
    y = gy / k + Q.SEAM[1]
    mid = (Q.seam(y) + jitter(y) - Q.SEAM[0]) * k
    fade = P.step(Q.LEFT[1] - 12, Q.LEFT[1] + 8, y) * P.step(Q.LEFT[1] + Q.LEFT[3] + 3, Q.LEFT[1] + Q.LEFT[3] - 14, y)
    col = np.where((gx < mid)[..., None], np.array((120, 196, 255), float), np.array((255, 104, 54), float))
    for f in range(frames):
        rng = np.random.default_rng(300 + f)
        lines = []
        for _ in range(4):
            a = rng.uniform(Q.LEFT[1] + 6, Q.LEFT[1] + Q.LEFT[3] - 60)
            b = a + rng.uniform(26, 62)
            pa, pb = [((Q.seam(t) + float(jitter(np.array([t]))[0]) - Q.SEAM[0] + rng.uniform(-4, 4)) * k, (t - Q.SEAM[1]) * k) for t in (a, b)]
            path = P.jag(rng, pa, pb, 0.10, 6, 1.15)
            lines.append((path, 2.4, 1.0))
            i = rng.integers(12, len(path) - 12)
            side = rng.choice([-1, 1])
            lines.append((P.jag(rng, path[i], (path[i][0] + side * rng.uniform(12, 34), path[i][1] + rng.uniform(-26, 26)), 0.12, 5, 1.2), 1.6, 0.6))
        arcs = P.bloom(P.strokes(w, h, lines), (2.0, 0.9), (6.0, 0.9))
        beat = 0.72 + 0.28 * math.sin(f / frames * math.tau * 2)
        d = np.abs(gx - mid) / k
        core = np.exp(-(d / 1.05) ** 2) * (0.85 + 0.15 * beat)
        glow = np.exp(-d / 5.5) * 0.55 * beat
        a = np.clip(core + glow + arcs, 0, 1) * fade
        white = np.clip(core * 1.1 + arcs * 0.9 - 0.12, 0, 1)
        rgb = col + (255 - col) * white[..., None]
        edge = np.clip(np.minimum(gx, w - gx) / 10, 0, 1)
        strip.paste(P.rgba(rgb, a * edge), (f * w, 0))
    return strip


def board(gw, gh, cut=5.0, ramp=A.GOLD, tone=(20, 14, 22)):
    w, h = gw * S, gh * S
    gx, gy = A.grid(w, h)
    qx, qy = np.abs(gx - w / 2) - w / 2 + 1.6 * S, np.abs(gy - h / 2) - h / 2 + 1.8 * S
    d = np.maximum(np.maximum(qx, qy), (qx + qy + cut * S) * 0.7071)
    body = cover(d, 1.4)
    n = A.noise(w, h, 13, 9, 4)
    rgb = np.array(tone, float) * (0.9 + 0.7 * n)[..., None] + np.array((44, 26, 36), float) * (np.exp(-((gy / h - 0.22) / 0.16) ** 2) * 0.6)[..., None]
    e = -d / S
    for at, wide in ((1.3, 0.55), (3.0, 0.20)):
        near = np.exp(-((e - at) / wide) ** 2)
        gold = A.relief(near * S, ramp, 1.6, 0.52, A.noise(w, h, 6, 30, 3))
        g = np.clip(near * (1.7 if wide > 0.5 else 0.9), 0, 1)
        rgb = rgb * (1 - g[..., None]) + gold * g[..., None]
    img = blank(w, h)
    drop(img, body, 1.3 * S, 0.85, (0, 0.6 * S))
    put(img, rgb, body)
    return img


def plaque():
    gw, gh = Q.PLAQUE[2:]
    img = board(gw, gh, 6)
    w, h = img.size
    k = A.brushed(A.glyphs("\u5c90\u8def", A.BOKU, 15.5 * S, w, h, 24 * S, h * 0.49, 0.02), 4, 0.18)
    e = A.glyphs("Choose Your Path", A.ANTIQUE, 10.6 * S, w, h, 90.5 * S, h * 0.485)
    for a, c in ((k, (255, 214, 130)), (e, (250, 236, 206))):
        put(img, (255, 150, 40), P.blur(a, 1.6 * S) * 0.40)
        put(img, c, a)
    return img


def creed():
    return board(*Q.CREED[2:], 4)


def heading(which):
    gw, gh = Q.HEAD
    w, h = gw * S, gh * S
    k = A.brushed(A.glyphs("\u8a93\u7d04", A.BOKU, 25 * S, w, h, 1 * S, 14 * S, anchor="lm"), 8, 0.24)
    e = np.maximum(A.glyphs("Will you walk", A.ANTIQUE, 10.4 * S, w, h, 59 * S, 9 * S, anchor="lm"), A.glyphs("this path?", A.ANTIQUE, 10.4 * S, w, h, 59 * S, 20 * S, anchor="lm"))
    line = np.zeros((h, w))
    line[h - 5 * S: h] = A.stroke(w, 5 * S, 41, 0.36, 0.30)
    img = blank(w, h)
    glow = (60, 140, 255) if which == "sorcerer" else (236, 28, 18)
    put(img, glow, np.clip(P.blur(np.maximum(k, e), 1.2 * S) * 0.7, 0, 1))
    put(img, (250, 240, 216), k)
    put(img, (255, 214, 140) if which == "sorcerer" else (255, 176, 136), e)
    put(img, glow, line * 0.95)
    return img


def vow(which, state):
    gw, gh = Q.VOW
    w, h = gw * S, gh * S
    tone = {"sorcerer": {"default": (18, 52, 128), "hover": (34, 98, 214), "pressed": (10, 32, 86)}, "curse": {"default": (112, 16, 20), "hover": (190, 34, 26), "pressed": (70, 8, 14)}}[which][state]
    img = board(gw, gh, 6, TRIM[which] if state != "hover" else A.GOLD, tone)
    gx, gy = A.grid(w, h)
    u, v = gx / w * 2 - 1, gy / h * 2 - 1
    inside = np.asarray(img.getchannel("A"), float) / 255 * P.step(1.0, 0.72, np.maximum(np.abs(u) ** 6, np.abs(v)))
    n = P.fbm(gx / S / 15, gy / S / 11, 19, 3, 20, 8)
    lick = np.clip((n - 0.40 + 0.34 * v) * 1.7, 0, 1) * inside
    put(img, BURN[which], lick * (0.30 if state != "hover" else 0.60))
    put(img, (255, 255, 255), np.exp(-((v + 0.52) / 0.10) ** 2) * inside * 0.20 * (1 - np.abs(u) ** 3))
    for side in (-1, 1):
        d = np.abs(gx - w * (0.5 + 0.435 * side)) + np.abs(gy - h * 0.485)
        put(img, (255, 226, 160), np.clip(2.6 * S - d, 0, 1) * (1 - np.clip(1.4 * S - d, 0, 1)))
    return img


def back(state):
    gw, gh = Q.BACK
    w, h = gw * S, gh * S
    pic, d, q = A.pen(h)
    d.line(q((0.55, 0.05), (-0.55, 0.05)), fill=255, width=round(h * 0.10))
    d.line(q((-0.1, -0.42), (-0.62, 0.05), (-0.1, 0.5)), fill=255, width=round(h * 0.11), joint="curve")
    a = np.zeros((h, w))
    a[:, 2 * S: 2 * S + h] = A.mask(pic)
    a = np.maximum(A.brushed(a, 7, 0.2), A.glyphs("Both paths", A.ANTIQUE, 9.4 * S, w, h, 19 * S, h * 0.52, anchor="lm"))
    img = blank(w, h)
    put(img, (0, 0, 0), np.clip(P.blur(a, S) * 1.2, 0, 0.8))
    put(img, (214, 200, 176) if state == "default" else (255, 236, 176), a)
    return img


def void():
    w, h = 640, 400
    x, y = np.meshgrid((np.arange(w) + 0.5) / w * 1280 - 640, (np.arange(h) + 0.5) / h * 800 - 400)
    mid = -y * Q.LEAN / Q.LEFT[3]
    d = x - mid
    n = drift(w, h, 77, 1.4, 4)
    cold = np.array((6, 12, 34), float) + np.array((30, 74, 150), float) * (np.clip(n - 0.40, 0, 1) * 1.6)[..., None]
    warm = np.array((26, 4, 8), float) + np.array((156, 26, 18), float) * (np.clip(n - 0.40, 0, 1) * 1.6)[..., None]
    k = P.step(-26, 26, d)
    rgb = cold * (1 - k[..., None]) + warm * k[..., None]
    fall = np.exp(-np.hypot(x / 420, y / 260) ** 2)
    rgb = rgb * (0.45 + 0.85 * fall)[..., None]
    side = P.step(-3.2, 3.2, d)[..., None]
    rgb = rgb + (np.array((120, 190, 255), float) * (1 - side) + np.array((255, 110, 60), float) * side) * (np.exp(-np.abs(d) / 9) * 0.85 + np.exp(-np.abs(d) / 46) * 0.25)[..., None]
    return P.rgba(rgb, np.full((h, w), 0.97))


def dust(seed=4):
    n = 256
    rng = np.random.default_rng(seed)
    x, y = A.grid(n, n)
    a = np.zeros((n, n))
    for _ in range(22):
        cx, cy, r = rng.uniform(10, n - 10), rng.uniform(10, n - 10), rng.uniform(0.7, 2.2)
        d = np.hypot((x - cx) * 1.2, (y - cy) * 0.8)
        a = np.maximum(a, np.clip(r - d, 0, 1) + np.exp(-d / (r * 2.2)) * 0.5)
    return P.white(a)


def flash():
    x, y = P.grid(256)
    r, a = np.hypot(x, y), np.arctan2(y, x)
    ray = 0.55 + 0.45 * np.clip(np.cos(a * 9 + 0.8 * np.sin(a * 4)), 0, 1)
    v = np.clip(1 - r, 0, 1)
    tone = np.where((x < -y * 0.13)[..., None], np.array((176, 220, 255), float), np.array((255, 176, 130), float))
    k = np.clip(v ** 1.5 * 1.7, 0, 1)
    return P.rgba(tone + (255 - tone) * k[..., None], np.clip(v ** 1.4 * ray * 1.7, 0, 1))


def badge(which):
    img = (sorcerer if which == "sorcerer" else curse)(26 * S)
    return img


def poly(d, q, *pts, fill=255):
    d.polygon(q(*pts), fill=fill)


def a_ward(n):
    x, y = P.grid(n)
    wide = 0.44 * np.where(y < -0.02, 1, np.sqrt(np.clip(1 - ((y + 0.02) / 0.62) ** 2, 0, 1)))
    d = np.maximum(np.abs(x) - wide, np.maximum(-0.48 - y - 0.10 * np.abs(x) / 0.44 + 0.05, y - 0.60))
    outer = np.clip(0.5 - d * n / 3, 0, 1)
    inner = np.clip(0.5 - (d + 0.075) * n / 3, 0, 1)
    img, dr, q = A.pen(n)
    poly(dr, q, (0.02, -0.36), (0.13, -0.14), (0.10, -0.03), (0.20, -0.10), (0.24, 0.10), (0.14, 0.32), (0, 0.40), (-0.15, 0.32), (-0.24, 0.10), (-0.16, -0.10), (-0.09, 0.02), (-0.10, -0.18))
    poly(dr, q, (0.01, 0.02), (0.09, 0.18), (0.05, 0.31), (-0.04, 0.32), (-0.09, 0.18), fill=0)
    return np.maximum(outer - inner, A.mask(img))


def a_flash(n):
    img, d, q = A.pen(n)
    poly(d, q, (0.20, -0.66), (-0.32, 0.06), (-0.04, 0.08), (-0.22, 0.66), (0.34, -0.12), (0.06, -0.12))
    for a, r0, r1 in ((0.35, 0.46, 0.70), (1.0, 0.50, 0.66), (3.5, 0.46, 0.70), (4.1, 0.50, 0.66), (2.75, 0.52, 0.64), (5.9, 0.52, 0.64)):
        c, s = math.cos(a), math.sin(a)
        poly(d, q, (c * r1, s * r1), (c * r0 - s * 0.035, s * r0 + c * 0.035), (c * r0 + s * 0.035, s * r0 - c * 0.035))
    return A.mask(img)


def a_exorcist(n):
    img, d, q = A.pen(n)
    poly(d, q, (-0.17, -0.60), (0.17, -0.60), (0.24, -0.53), (0.24, 0.60), (-0.24, 0.60), (-0.24, -0.53))
    w = round(n * 0.032)
    d.line(q((-0.13, -0.42), (0.13, -0.42)), fill=0, width=w)
    d.line(q((-0.13, -0.30), (0.13, -0.30)), fill=0, width=w)
    d.line(q((0, -0.42), (0, 0.10)), fill=0, width=w)
    d.arc([*q((-0.13, -0.20))[0], *q((0.13, 0.06))[0]], 0, 360, fill=0, width=w)
    for i in (-1, 0, 1):
        d.line(q((i * 0.10, 0.18), (i * 0.10 + 0.03, 0.28), (i * 0.10 - 0.02, 0.38), (i * 0.10 + 0.02, 0.48)), fill=0, width=round(n * 0.026), joint="curve")
    for sx in (-1, 1):
        d.line(q((sx * 0.36, -0.34), (sx * 0.52, -0.42)), fill=255, width=round(n * 0.045))
        d.line(q((sx * 0.37, 0.02), (sx * 0.56, 0.02)), fill=255, width=round(n * 0.045))
        d.line(q((sx * 0.36, 0.36), (sx * 0.52, 0.45)), fill=255, width=round(n * 0.045))
    return A.mask(img)


def a_regrowth(n):
    x, y = P.grid(n)
    u, v = x / 0.50, -(y - 0.02) / 0.50
    heart = (u * u + v * v - 1) ** 3 - u * u * v ** 3
    d = np.where(heart < 0, 1.0, 0.0)
    a = P.blur(d, n * 0.004)
    img, dr, q = A.pen(n)
    w = round(n * 0.036)
    dr.line(q((-0.05, -0.42), (0.06, -0.22), (-0.07, -0.02), (0.05, 0.18), (-0.02, 0.44)), fill=255, width=round(n * 0.030), joint="curve")
    for i, yy in enumerate((-0.27, -0.11, 0.05, 0.21)):
        dr.line(q((-0.15, yy + 0.03), (0.14, yy - 0.02)), fill=255, width=w)
    return np.clip(a - A.mask(img), 0, 1)


def a_night(n):
    x, y = P.grid(n)
    moon = np.minimum(np.clip((0.56 - np.hypot(x + 0.04, y)) * n / 3, 0, 1), np.clip((np.hypot(x - 0.20, y + 0.12) - 0.46) * n / 3, 0, 1))
    lid = np.abs(y - 0.02) - 0.155 * np.clip(1 - ((x - 0.24) / 0.30) ** 2, 0, None)
    eye = np.clip(0.5 - np.maximum(lid, np.abs(x - 0.24) - 0.30) * n / 3, 0, 1)
    slit = np.clip(0.5 - (np.abs(x - 0.24) - 0.045 * np.sqrt(np.clip(1 - ((y - 0.02) / 0.15) ** 2, 0, 1))) * n / 3, 0, 1)
    gap = np.clip(0.5 - (np.maximum(lid, np.abs(x - 0.24) - 0.30) - 0.055) * n / 3, 0, 1)
    return np.maximum(moon * (1 - gap), eye * (1 - slit))


def a_light(n):
    img, d, q = A.pen(n)
    c, k = math.cos(math.radians(45)), math.sin(math.radians(45))

    def at(*pts):
        return q(*[(x * c - y * k, x * k + y * c) for x, y in pts])

    d.polygon(at((-0.095, -0.26), (0.055, -0.26), (0.080, 0.10), (0.060, 0.42), (-0.02, 0.68), (-0.10, 0.36)), fill=255)
    d.line(at((-0.02, -0.20), (0.005, 0.12), (-0.02, 0.50)), fill=70, width=round(n * 0.018), joint="curve")
    d.ellipse([*q((-0.02 * c + 0.30 * k - 0.115, -0.02 * k - 0.30 * c - 0.115))[0], *q((-0.02 * c + 0.30 * k + 0.115, -0.02 * k - 0.30 * c + 0.115))[0]], fill=255)
    d.line(at((-0.02, -0.32), (-0.02, -0.66)), fill=255, width=round(n * 0.062))
    for a, r0, r1 in ((0.0, 0.30, 0.60), (0.45, 0.34, 0.66), (-0.45, 0.26, 0.48), (math.pi, 0.30, 0.60), (math.pi - 0.45, 0.34, 0.66), (math.pi + 0.45, 0.26, 0.48)):
        x, y = math.cos(a), math.sin(a)
        d.polygon(at((x * r1, 0.12 + y * r1), (x * r0 - y * 0.034, 0.12 + y * r0 + x * 0.034), (x * r0 + y * 0.034, 0.12 + y * r0 - x * 0.034)), fill=255)
    return A.mask(img)


TRAIT_ART = {"ward": a_ward, "flash": a_flash, "exorcist": a_exorcist, "regrowth": a_regrowth, "night": a_night, "light": a_light}
TRAIT_TONE = {"ward": (28, 74, 168), "flash": (40, 14, 26), "exorcist": (24, 104, 128), "regrowth": (150, 22, 30), "night": (54, 26, 96), "light": (150, 104, 26)}


def trait(key):
    rim = A.GOLD if key in Q.TRAITS["sorcerer"] else TRIM["curse"]
    return A.medal(key, TRAIT_TONE[key], rim=rim, art=TRAIT_ART[key], seed=70 + list(TRAIT_ART).index(key))


def seam_edge(which, gx, gy):
    y = gy / S + Q.LEFT[1]
    mid = Q.seam(y) + jitter(y)
    x = gx / S + (Q.LEFT if which == "sorcerer" else Q.RIGHT)[0]
    return (mid - Q.GAP / 2 - x) if which == "sorcerer" else (x - mid - Q.GAP / 2)


def jitter(y):
    y = np.asarray(y, float)
    return (P.fbm(y / 17, np.full(y.shape, 0.4), 64, 4, 16, 4) - 0.5) * 5.0


def dusk(w, h, gx, gy, u, v, m, hx, hy):
    cloud = drift(w, h, 11, 3.2)
    sky = P.ramp(np.clip(v * 1.35, 0, 1), [(0, (7, 11, 34)), (0.35, (18, 38, 92)), (0.62, (52, 96, 158)), (0.82, (138, 178, 210)), (1, (196, 214, 222))])
    sky = sky * (0.72 + 0.62 * cloud)[..., None]
    rng = np.random.default_rng(3)
    for _ in range(90):
        x, y, r = rng.uniform(0, w), rng.uniform(0, h * 0.5), rng.uniform(0.6, 1.9)
        d = np.hypot(gx[max(0, int(y) - 8): int(y) + 9, max(0, int(x) - 8): int(x) + 9] - x, gy[max(0, int(y) - 8): int(y) + 9, max(0, int(x) - 8): int(x) + 9] - y)
        part = sky[max(0, int(y) - 8): int(y) + 9, max(0, int(x) - 8): int(x) + 9]
        part += (255 - part) * (np.clip(r - d, 0, 1) * 0.8 + np.exp(-d / r) * 0.25)[..., None]
    disc = np.clip((69 - m) * S / 2, 0, 1)
    mare = A.noise(w, h, 15, 6, 5)
    moon = np.array((196, 216, 246), float) * (0.66 + 0.36 * mare)[..., None]
    sky = sky + np.array((96, 158, 226), float) * (np.exp(-np.maximum(m - 69, 0) / 17) * 0.75 * (1 - disc))[..., None]
    sky = sky + (moon - sky) * (disc * 0.94)[..., None]
    veil = np.clip((cloud - 0.55) * 4.2, 0, 1) * np.clip((v - 0.10) * 5, 0, 1)
    sky = sky + (np.array((40, 72, 128), float) - sky) * (veil * 0.62)[..., None]
    rng = np.random.default_rng(12)
    gw, gh = w / S, h / S
    layers = [((92, 132, 178), lambda d, k: None, 0.60, 0.070, 5), ((46, 78, 128), lambda d, k: (pagoda(d, k, 32 * S, 139 * S, 25 * S), pagoda(d, k, 176 * S, 142 * S, 17 * S, 2)), 0.665, 0.050, 6),
              ((18, 34, 72), lambda d, k: (torii(d, k, 150 * S, 156 * S, 26 * S), [cedar(d, k, a * S, b * S, c * S, rng) for a, b, c in ((14, 160, 58), (27, 163, 40), (183, 158, 44), (173, 163, 30), (43, 164, 28))]), 0.735, 0.035, 7),
              ((6, 11, 30), lambda d, k: [cedar(d, k, a * S, b * S, c * S, rng) for a, b, c in ((4, 178, 104), (17, 182, 70), (192, 178, 66), (31, 186, 44))], 0.82, 0.030, 8)]
    for i, (tone, extra, line, amp, seed) in enumerate(layers):
        ridge = line + amp * (P.fbm(u[:1] * (3 + i), np.full((1, w), 0.4), 40 + seed, 5, 8, 4)[0] - 0.5) * 2
        land = np.clip((v - ridge[None, :]) * h / 1.6, 0, 1)
        a = np.maximum(land, shape(w, h, extra))
        haze = np.clip((v - line + 0.02) * 6.0, 0, 1) * 0.55
        col = np.array(tone, float) + (np.array((150, 186, 214), float) - np.array(tone, float)) * (haze * (0.75 - 0.14 * i))[..., None]
        sky = sky + (col - sky) * a[..., None]
    for x, y in ((142.5, 150), (157.5, 150), (32, 128), (176, 134), (128, 160), (172, 161)):
        d = np.hypot(gx - x * S, gy - y * S) / S
        sky = sky + np.array((255, 190, 96), float) * (np.exp(-d / 2.6) * 0.95 + np.exp(-(d / 0.9) ** 2))[..., None]
    fog = np.clip((drift(w, h, 27, 5.0) - 0.46) * 3.4, 0, 1) * np.exp(-((v - 0.70) / 0.085) ** 2)
    sky = sky + (np.array((168, 200, 226), float) - sky) * (fog * 0.55)[..., None]
    img = P.rgba(sky, np.ones((h, w)))
    img.alpha_composite(strips(w, h, 6, [(24, 40, 8.5, 18), (40, 104, 6.0, -24), (17, 76, 5.4, -10), (174, 38, 7.4, -20), (171, 100, 6.2, 16), (182, 72, 4.6, 32), (62, 15, 4.8, 40), (135, 17, 5.0, -34)]))
    return img


def dread(w, h, gx, gy, u, v, m, hx, hy):
    cloud = drift(w, h, 51, 2.0)
    ring = np.exp(-((m - 88) / 46) ** 2)
    sky = P.ramp(np.clip(0.10 + v * 0.62 + (cloud - 0.5) * 1.15 + ring * 0.16, 0, 1), [(0, (8, 2, 8)), (0.3, (44, 6, 14)), (0.55, (118, 14, 18)), (0.78, (206, 52, 26)), (1, (255, 152, 74))])
    disc = np.clip((69 - m) * S / 2, 0, 1)
    pits = A.noise(w, h, 55, 6, 5)
    crack = np.exp(-(np.abs(P.fbm(gx / S / 26, gy / S / 26, 58, 5, 8, 9) - 0.5) / 0.012) ** 2)
    moon = P.ramp(np.clip(0.80 - m / 150 + (pits - 0.5) * 0.8, 0, 1), [(0, (54, 2, 6)), (0.35, (142, 12, 12)), (0.65, (222, 48, 24)), (1, (255, 150, 84))])
    moon = moon * (1 - 0.65 * crack)[..., None]
    sky = sky + np.array((236, 44, 20), float) * (np.exp(-np.maximum(m - 69, 0) / 15) * 0.80 * (1 - disc))[..., None]
    sky = sky + (moon - sky) * (disc * 0.96)[..., None]
    smoke = np.clip((cloud - 0.56) * 4.4, 0, 1)
    sky = sky + (np.array((16, 4, 10), float) - sky) * (smoke * 0.70)[..., None]
    rng = np.random.default_rng(23)

    def far(d, k):
        for x, y, s, a in ((72, 152, 24, 0.16), (130, 153, 27, -0.18)):
            grasp(d, k, x * S, y * S, s * S, a, rng, 1 if a > 0 else -1)

    def near(d, k):
        branch(d, k, 194 * S, 170 * S, -math.pi / 2 - 0.10, 44 * S, 6 * S, np.random.default_rng(12))
        branch(d, k, 28 * S, 172 * S, -math.pi / 2 + 0.05, 34 * S, 7 * S, np.random.default_rng(31))

    def front(d, k):
        for x, y, s, a in ((40, 163, 46, 0.24), (166, 162, 52, -0.24), (103, 178, 30, 0.12)):
            grasp(d, k, x * S, y * S, s * S, a, rng, 1 if a > 0 else -1)

    for i, (tone, extra, line, amp, seed) in enumerate((((132, 24, 20), far, 0.69, 0.06, 3), ((58, 8, 14), near, 0.75, 0.05, 4), ((14, 3, 8), front, 0.85, 0.05, 5))):
        ridge = line + amp * (P.fbm(u[:1] * (4 + i), np.full((1, w), 0.4), 80 + seed, 5, 8, 4)[0] - 0.5) * 2
        a = np.maximum(np.clip((v - ridge[None, :]) * h / 1.6, 0, 1), shape(w, h, extra))
        haze = np.clip((v - line + 0.10) * 4, 0, 1) * 0.5
        col = np.array(tone, float) + (np.array((170, 34, 22), float) - np.array(tone, float)) * (haze * (0.7 - 0.25 * i))[..., None]
        sky = sky + (col - sky) * a[..., None]
    img = P.rgba(sky, np.ones((h, w)))
    for x, y, s, deg in ((183, 26, 7.0, 14), (30, 28, 5.6, -12), (189, 60, 4.2, -30), (24, 118, 4.4, 20), (176, 116, 5.4, -8), (60, 13, 3.8, 6), (160, 14, 4.4, -16), (188, 92, 3.4, 40)):
        glare(img, gx / S, gy / S, x, y, s, deg)
    return img


def glare(img, gx, gy, cx, cy, s, deg):
    c, q = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    a, b = (gx - cx) * c + (gy - cy) * q, -(gx - cx) * q + (gy - cy) * c
    r = np.hypot(a, b)
    put(img, (4, 0, 4), np.clip(1.25 - r / (s * 1.9), 0, 1) ** 0.8 * 0.92)
    lid = np.abs(b) - 0.52 * s * np.clip(1 - (a / s) ** 2, 0, None)
    m = cover(np.maximum(lid, np.abs(a) - s), 0.5)
    put(img, (255, 60, 20), np.exp(-np.maximum(lid, np.abs(a) - s).clip(0) / 1.1) * 0.5)
    rgb = P.ramp(np.clip(1.1 - r / s * 1.15, 0, 1), [(0, (120, 0, 8)), (0.5, (255, 72, 20)), (0.85, (255, 210, 90)), (1, (255, 250, 210))])
    rgb = rgb * (1 - np.clip((0.14 * s * np.sqrt(np.clip(1 - (b / (0.5 * s)) ** 2, 0, 1)) - np.abs(a)) * 5 + 0.2, 0, 1))[..., None]
    put(img, rgb, m)
