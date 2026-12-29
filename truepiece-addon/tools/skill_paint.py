import io
import math
from functools import lru_cache

import numpy as np
from fontTools.ttLib import TTFont
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

import skill_plan as P
from hud_art import GOLD, INK, NAVY, RED
from tp_kit import ROOT

T = P.T
FONTS = [ROOT / "tools" / "fonts" / "sancreek" / f"sancreek-{part}.woff2" for part in ("latin", "latin-ext")]
WOOD = [(24, 12, 9), (40, 21, 14), (58, 32, 20), (78, 45, 27), (100, 60, 35), (126, 79, 46), (154, 102, 60)]
CREAM = (250, 236, 204)
DULL = (150, 134, 116)
AMBER = (255, 214, 112)
LIGHT = np.array([-0.5, -0.72, 0.62])
LIGHT = LIGHT / np.linalg.norm(LIGHT)


@lru_cache(maxsize=None)
def face(part):
    t = TTFont(FONTS[part])
    chars = frozenset(t.getBestCmap())
    t.flavor = None
    out = io.BytesIO()
    t.save(out)
    return out.getvalue(), chars


@lru_cache(maxsize=None)
def font(part, size):
    return ImageFont.truetype(io.BytesIO(face(part)[0]), size)


def runs(text):
    out = []
    for ch in text:
        part = 0 if ord(ch) in face(0)[1] else 1
        if out and out[-1][0] == part:
            out[-1][1] += ch
        else:
            out.append([part, ch])
    return out


def measure(text, size, track=0):
    return sum(font(p, size).getlength(s) + track * len(s) for p, s in runs(text)) - track


def lettering(text, size, wide=None, track=0):
    w = math.ceil(measure(text, size, track)) + 8
    img = Image.new("L", (w, int(size * 1.5)), 0)
    d = ImageDraw.Draw(img)
    x = 4.0
    base = int(size * 1.05)
    for p, s in runs(text):
        for ch in s:
            d.text((x, base), ch, font=font(p, size), fill=255, anchor="ls")
            x += font(p, size).getlength(ch) + track
    if wide and w > wide:
        img = img.resize((int(wide), img.height), Image.Resampling.LANCZOS)
    return img, base


def write(img, text, at, size, colors=(CREAM, (222, 196, 150)), wide=None, anchor="l", ink=INK, rim=1.6, track=0, shade=True):
    mask, base = lettering(text, size, wide, track)
    x, y = at
    x -= {"l": 4, "r": mask.width - 4, "m": mask.width / 2}[anchor]
    x, y = round(x), round(y - base)
    big = Image.new("L", img.size, 0)
    big.paste(mask, (x, y))
    r = int(math.ceil(rim))
    edge = big.filter(ImageFilter.MaxFilter(2 * r + 1)).filter(ImageFilter.GaussianBlur(0.7))
    if shade:
        drop = ImageChops.offset(edge, 0, r)
        edge = ImageChops.lighter(edge, drop)
    img.alpha_composite(tint(ink, edge))
    top, low = colors
    a = np.zeros((img.height, img.width, 4), np.uint8)
    h0, h1 = y + base - size * 0.72, y + base
    k = np.clip((np.arange(img.height) - h0) / max(1, h1 - h0), 0, 1)[:, None, None]
    a[..., :3] = np.array(top) * (1 - k) + np.array(low) * k
    a[..., 3] = np.asarray(big)
    img.alpha_composite(Image.fromarray(a))
    return mask.width - 8


def tint(color, mask):
    out = Image.new("RGBA", mask.size, tuple(color) + (0,))
    out.putalpha(mask)
    return out


def shape(size, pts, ss=4):
    img = Image.new("L", (size[0] * ss, size[1] * ss), 0)
    ImageDraw.Draw(img).polygon([(x * ss, y * ss) for x, y in pts], fill=255)
    return img.resize(size, Image.Resampling.LANCZOS)


def disc(size, cx, cy, r, ss=4):
    img = Image.new("L", (size[0] * ss, size[1] * ss), 0)
    ImageDraw.Draw(img).ellipse(((cx - r) * ss, (cy - r) * ss, (cx + r) * ss, (cy + r) * ss), fill=255)
    return img.resize(size, Image.Resampling.LANCZOS)


def grown(mask, n):
    for _ in range(abs(n)):
        mask = mask.filter(ImageFilter.MaxFilter(3) if n > 0 else ImageFilter.MinFilter(3))
    return mask


def depth(mask, n):
    img = Image.new("L", (mask.width + 2 * n + 2, mask.height + 2 * n + 2), 0)
    img.paste(mask, (n + 1, n + 1))
    out = np.zeros((img.height, img.width))
    for k in range(n):
        out += np.asarray(img, float) / 255
        img = img.filter(ImageFilter.MinFilter(3)) if k % 2 else ImageChops.darker(ImageChops.darker(ImageChops.offset(img, 1, 0), ImageChops.offset(img, -1, 0)), ImageChops.darker(ImageChops.offset(img, 0, 1), ImageChops.offset(img, 0, -1)))
    return out[n + 1:-n - 1, n + 1:-n - 1]


def relief(mask, ramp, r=6, up=1.0, noise=0.0, seed=1, lift=0.0):
    h = depth(mask, r)
    h = np.sqrt(np.clip(1 - (1 - np.clip(h / r, 0, 1)) ** 2, 0, 1)) * r * up
    if noise:
        g = np.random.default_rng(seed).random(h.shape)
        h = h + np.asarray(Image.fromarray((g * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2)), float) / 255 * noise
    gy, gx = np.gradient(h)
    n = np.stack([-gx, -gy, np.ones_like(h)], -1)
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    s = np.clip(n @ LIGHT * 0.5 + 0.42 + lift, 0, 0.999)
    pal = np.array(ramp, float)
    col = pal[np.clip((s * len(ramp)).astype(int), 0, len(ramp) - 1)]
    out = np.zeros((*h.shape, 4), np.uint8)
    out[..., :3] = col
    out[..., 3] = np.asarray(mask)
    return Image.fromarray(out)


def planks(size, seed, ramp=WOOD, joints=(), dark=0.0):
    w, h = size
    rng = np.random.default_rng(seed)
    y = np.arange(h)[:, None]
    x = np.arange(w)[None, :]
    lines = np.asarray(Image.fromarray((rng.random((h, 9)) * 255).astype(np.uint8)).resize((w, h), Image.Resampling.BICUBIC), float) / 255
    wave = np.sin(x / 37 + rng.random() * 6) * 1.6 + np.sin(x / 11 + rng.random() * 6) * 0.5
    grain = np.sin((y + wave) * 1.35 + lines * 5) * 0.5 + 0.5
    t = 0.30 + 0.22 * grain + 0.22 * (lines - 0.5) - dark
    t = t + 0.10 * (1 - np.clip(y / max(1, h), 0, 1))
    for jy in joints:
        t = np.where(np.abs(y - jy) < 1.0, t - 0.32, t)
        t = np.where((y - jy >= 1.0) & (y - jy < 2.2), t + 0.12, t)
    pal = np.array(ramp, float)
    col = pal[np.clip((t * len(ramp)).astype(int), 0, len(ramp) - 1)]
    return Image.fromarray(np.dstack([col.astype(np.uint8), np.full((h, w), 255, np.uint8)]))


def clip(img, mask):
    out = img.copy()
    out.putalpha(ImageChops.multiply(img.getchannel("A"), mask))
    return out


def ring(mask, wide):
    return ImageChops.subtract(mask, grown(mask, -wide))


def board(size, box, cut):
    x0, y0, x1, y1 = box
    c = cut
    return shape(size, [(x0 + c, y0), (x1 - c, y0), (x1, y0 + c), (x1, y1 - c), (x1 - c, y1), (x0 + c, y1), (x0, y1 - c), (x0, y0 + c)])


def nail(img, x, y, r=3.2):
    img.alpha_composite(tint(INK, disc(img.size, x, y, r + 1.2)))
    img.alpha_composite(relief(disc(img.size, x, y, r), GOLD, 4))


def fade(size, x0, x1, top=255):
    w, h = size
    k = np.clip((np.arange(w) - x0) / max(1, x1 - x0), 0, 1)
    k = k * k * (3 - 2 * k)
    return Image.fromarray(np.repeat((k * top).astype(np.uint8)[None, :], h, 0))


def graded(pic, sat, bright, wash=(24, 16, 20), k=0.0):
    a = np.asarray(pic.convert("RGB"), float)
    g = a.mean(2, keepdims=True)
    a = (g + (a - g) * sat) * bright
    a = a * (1 - k) + np.array(wash) * k
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert("RGBA")


def strip(pic, size, wide, push, sat, bright):
    w, h = size
    band = pic.resize((wide, int(pic.height * wide / pic.width)), Image.Resampling.LANCZOS)
    top = max(0, (band.height - h) // 2)
    out = Image.new("RGBA", size, (0, 0, 0, 0))
    out.paste(graded(band.crop((0, top, wide, top + h)), sat, bright), (w - wide + push, 0))
    return out


def row(name, level, pic, seed):
    size = (P.ROW_W * T, P.ROW_H * T)
    w, h = size
    img = Image.new("RGBA", size, (0, 0, 0, 0))
    body = board(size, (1, 1, w - 1, h - 1), 7)
    img.alpha_composite(tint(INK, body))
    inner = grown(body, -2)
    face_ = planks(size, seed, dark=0.10)
    pw = int(w * 0.52)
    face_.alpha_composite(clip(strip(pic, size, pw, 0, 0.62, 0.66), fade(size, w - pw, w - pw * 0.42)))
    shadow = Image.new("RGBA", size, (10, 6, 8, 255))
    shadow.putalpha(fade(size, w, w * 0.2, 120))
    face_.alpha_composite(shadow)
    img.alpha_composite(clip(face_, inner))
    img.alpha_composite(clip(relief(ring(inner, 2), GOLD[:5], 2, lift=-0.1), ring(inner, 2)))
    if level:
        tw = write(img, f"Mas. {level}", (w - 11, h * 0.66), 21, (AMBER, (226, 160, 60)), anchor="r", rim=1.5)
    else:
        tw = 0
    write(img, name, (13, h * 0.69), 31, wide=w - 26 - (tw + 12 if tw else 0), rim=1.8)
    return img


def arrow_plate(size):
    w, h = size
    x0 = P.ROW_X * T - 6
    c = 9
    return shape(size, [(x0, 1), (w - 1 - c, 1), (w - 1, 1 + c), (w - 1, h - 1 - c), (w - 1 - c, h - 1), (x0, h - 1), (x0 - 16, h * 0.5)])


def pointer(size):
    h = size[1]
    return shape(size, [(3, h * 0.5 - 15), (27, h * 0.5), (3, h * 0.5 + 15), (10, h * 0.5)])


def pick(name, level, pic, theme, seed):
    size = (P.W * T, P.PICK_H * T)
    w, h = size
    img = Image.new("RGBA", size, (0, 0, 0, 0))
    body = arrow_plate(size)
    img.alpha_composite(tint(INK, body))
    inner = grown(body, -2)
    c = np.array(theme["c"]) * 255
    d = np.array(theme["d"]) * 255
    y, x = np.mgrid[0:h, 0:w]
    k = np.clip(0.62 - x / w * 0.35 + (0.5 - y / h) * 0.24, 0, 1)
    k = np.floor(k * 9) / 9
    base = np.array([16, 10, 18]) * (1 - k[..., None]) + (d * 0.55 + c * 0.12) * k[..., None]
    face_ = Image.fromarray(np.dstack([np.clip(base, 0, 255).astype(np.uint8), np.full((h, w), 255, np.uint8)]))
    pw = int(w * 0.6)
    push = int(w * 0.1)
    face_.alpha_composite(clip(strip(pic, size, pw, push, 1.12, 1.08), fade(size, w - pw + push, w - pw * 0.42)))
    foot = Image.new("RGBA", size, (8, 5, 10, 255))
    foot.putalpha(Image.fromarray(np.repeat((np.clip((np.arange(h) - h * 0.55) / (h * 0.45), 0, 1) * 170).astype(np.uint8)[:, None], w, 1)))
    face_.alpha_composite(foot)
    img.alpha_composite(clip(face_, inner))
    frame = ring(inner, 5)
    img.alpha_composite(tint(INK, ring(inner, 7)))
    img.alpha_composite(clip(relief(frame, GOLD, 3, 1.3), frame))
    tip = pointer(size)
    img.alpha_composite(tint(INK, grown(tip, 2)))
    img.alpha_composite(relief(tip, GOLD, 6, 1.2))
    x0 = P.ROW_X * T
    write(img, name, (x0 + 5, h * 0.52), 33, ((255, 255, 250), AMBER), wide=w - x0 - 16, rim=2.4)
    if level:
        write(img, f"Mas. {level}", (x0 + 6, h * 0.875), 20, (AMBER, (232, 170, 70)), rim=1.6)
    return img


def rope(size, x, y0, y1, r=3.4):
    w, h = size
    yy, xx = np.mgrid[0:h, 0:w]
    m = (np.abs(xx + 0.5 - x) <= r) & (yy >= y0) & (yy < y1)
    tw = ((yy + (xx - x) * 1.1) % 9) / 9
    s = np.clip(1 - np.abs(xx + 0.5 - x) / (r + 0.6), 0, 1) * 0.7 + tw * 0.3
    pal = np.array([(66, 36, 14), (104, 62, 26), (146, 94, 42), (184, 128, 62), (216, 164, 88), (242, 202, 128)], float)
    col = pal[np.clip((s * 6).astype(int), 0, 5)]
    img = np.zeros((h, w, 4), np.uint8)
    img[..., :3] = col
    img[..., 3] = m * 255
    out = Image.fromarray(img)
    back = Image.new("RGBA", size, (0, 0, 0, 0))
    back.alpha_composite(tint(INK, grown(out.getchannel("A"), 2)))
    back.alpha_composite(out)
    return back


def medal(size, cx, cy, r, emblem, theme):
    w, h = size
    img = Image.new("RGBA", size, (0, 0, 0, 0))
    img.alpha_composite(tint(INK, disc(size, cx, cy, r)))
    img.alpha_composite(relief(disc(size, cx, cy, r - 2), GOLD, 9, 1.1))
    img.alpha_composite(tint(INK, disc(size, cx, cy, r - 9)))
    hole = disc(size, cx, cy, r - 11)
    c, d = np.array(theme["c"]) * 255, np.array(theme["d"]) * 255
    yy, xx = np.mgrid[0:h, 0:w]
    k = np.clip(1.05 - np.hypot(xx - cx + 10, yy - cy + 12) / (r - 6), 0, 1)
    k = np.floor(k * 7) / 7
    col = d * 0.32 * (1 - k[..., None]) + (d * 0.4 + c * 0.6) * k[..., None]
    img.alpha_composite(clip(Image.fromarray(np.dstack([np.clip(col, 0, 255).astype(np.uint8), np.full((h, w), 255, np.uint8)])), hole))
    pic = Image.new("RGBA", size, (0, 0, 0, 0))
    e = emblem.copy().convert("RGBA")
    e.thumbnail((2 * r - 20, 2 * r - 20), Image.Resampling.LANCZOS)
    pic.alpha_composite(e, (int(cx - e.width / 2), int(cy - e.height / 2)))
    img.alpha_composite(clip(pic, hole))
    glint = ImageChops.subtract(disc(size, cx, cy, r - 13), disc(size, cx + 5, cy + 6, r - 13))
    img.alpha_composite(tint((255, 255, 255), ImageChops.multiply(glint, Image.new("L", size, 120))))
    for a in (45, 135, 225, 315):
        nail(img, cx + math.cos(math.radians(a)) * (r - 5.5), cy + math.sin(math.radians(a)) * (r - 5.5), 2.4)
    return img


def sign(title, sub, emblem, theme, seed):
    size = (P.W * T, P.SIGN_H * T)
    w, h = size
    img = Image.new("RGBA", size, (0, 0, 0, 0))
    ropes = (P.ROW_X * T + 74, w - 30)
    for x in ropes:
        img.alpha_composite(rope(size, x, 0, 26))
    y0 = 18
    x0 = P.ROW_X * T + 16
    body = shape(size, [(x0, y0), (w - 12, y0), (w - 2, y0 + 10), (w - 10, (y0 + h) / 2), (w - 2, h - 12), (w - 12, h - 2), (x0, h - 2)])
    img.alpha_composite(tint(INK, body))
    inner = grown(body, -2)
    img.alpha_composite(clip(planks(size, seed, joints=((y0 + h) / 2 + 2,)), inner))
    frame = ring(inner, 5)
    img.alpha_composite(tint(INK, ring(inner, 7)))
    img.alpha_composite(clip(relief(frame, GOLD, 3, 1.2), frame))
    for x in ropes:
        nail(img, x, y0 + 7, 3.6)
    cx, r = 54, 51
    img.alpha_composite(medal(size, cx, h / 2 + 2, r, emblem, theme))
    left = cx + r + 9
    write(img, title, (left, h * 0.64), 43, ((255, 246, 214), (246, 186, 74)), wide=w - 18 - left, rim=2.6)
    write(img, sub, (left + 1, h * 0.895), 22, (CREAM, (226, 206, 168)), wide=w - 18 - left, rim=1.6)
    return img


def xp_frame():
    size = (P.ROW_W * T, P.BAR_H * T)
    w, h = size
    img = Image.new("RGBA", size, (0, 0, 0, 0))
    body = board(size, (1, 1, w - 1, h - 1), 10)
    img.alpha_composite(tint(INK, body))
    inner = grown(body, -2)
    img.alpha_composite(clip(relief(ring(inner, 5), GOLD, 3, 1.3), ring(inner, 5)))
    hole = grown(inner, -5)
    img.alpha_composite(tint(NAVY[1], hole))
    return img


def xp_pieces():
    h = P.XP_BOX[3] * T
    y = np.arange(h)
    val = (np.floor(np.clip(1 - np.abs(y / h - 0.32) * 1.7, 0, 1) * 5) / 5 * 5).astype(int)
    ramp = np.array([(140, 64, 14), (176, 90, 20), (206, 122, 30), (228, 152, 46), (242, 178, 68), (250, 202, 104)], float)
    column = np.dstack([ramp[val][:, None, :].astype(np.uint8), np.full((h, 1), 255, np.uint8)])
    bright = np.dstack([np.clip(ramp[val] * 1.12 + 26, 0, 255)[:, None, :].astype(np.uint8), np.full((h, 1), 255, np.uint8)])
    out = {str(n): Image.fromarray(np.repeat(column, n * T, 1)) for n in P.BITS}
    out["tip"] = Image.fromarray(np.repeat(bright, T, 1))
    return out


def state_plate(kind, picked):
    size = (P.W * T, P.PICK_H * T) if picked else (P.ROW_W * T, P.ROW_H * T)
    w, h = size
    img = Image.new("RGBA", size, (0, 0, 0, 0))
    inner = grown(arrow_plate(size) if picked else board(size, (1, 1, w - 1, h - 1), 7), -8 if picked else -3)
    if kind == "active":
        glow = ring(inner, 9).filter(ImageFilter.GaussianBlur(4))
        img.alpha_composite(tint((255, 150, 60), ImageChops.multiply(glow, inner)))
        x = w - (112 if picked else 94)
        flag(img, x, picked, RED)
        write(img, "Active", (w - 54, 29) if picked else (w - 45, h * 0.66), 22 if picked else 21, ((255, 250, 240), (255, 220, 190)), anchor="m", rim=1.2, shade=False)
        return img
    img.alpha_composite(tint((12, 9, 14), ImageChops.multiply(inner, Image.new("L", size, 172 if kind == "locked" else 138))))
    if kind == "locked":
        lock(img, w - 40 if picked else w - 98, h * 0.4 if picked else h * 0.5, 1.0 if picked else 0.8)
    else:
        x = w - (158 if picked else 144)
        flag(img, x, picked, NAVY)
        glass(img, x + 30, 21 if picked else h / 2, 0.8 if picked else 1.05)
    return img


def flag(img, x, picked, ramp):
    w, h = img.size
    y0, y1, end = (9, 38, w - 9) if picked else (4, h - 4, w - 5)
    tag = shape(img.size, [(x, y0), (end, y0), (end, y1), (x + 13, y1)])
    img.alpha_composite(tint(INK, grown(tag, 2)))
    img.alpha_composite(relief(tag, ramp, 4, 0.7))


def glass(img, cx, cy, k):
    size = img.size
    body = shape(size, [(cx - 9 * k, cy - 13 * k), (cx + 9 * k, cy - 13 * k), (cx + 2 * k, cy), (cx + 9 * k, cy + 13 * k), (cx - 9 * k, cy + 13 * k), (cx - 2 * k, cy)])
    caps = ImageChops.lighter(shape(size, [(cx - 12 * k, cy - 17 * k), (cx + 12 * k, cy - 17 * k), (cx + 12 * k, cy - 12 * k), (cx - 12 * k, cy - 12 * k)]),
                              shape(size, [(cx - 12 * k, cy + 12 * k), (cx + 12 * k, cy + 12 * k), (cx + 12 * k, cy + 17 * k), (cx - 12 * k, cy + 17 * k)]))
    img.alpha_composite(tint(INK, grown(ImageChops.lighter(body, caps), 2)))
    img.alpha_composite(tint((176, 214, 236), body))
    img.alpha_composite(tint((246, 190, 84), shape(size, [(cx - 5 * k, cy - 6 * k), (cx + 5 * k, cy - 6 * k), (cx + 1 * k, cy), (cx + 8 * k, cy + 12 * k), (cx - 8 * k, cy + 12 * k), (cx - 1 * k, cy)])))
    img.alpha_composite(relief(caps, GOLD, 3))


def lock(img, cx, cy, k):
    size = img.size
    bow = ImageChops.subtract(disc(size, cx, cy - 6 * k, 10 * k), disc(size, cx, cy - 6 * k, 5.6 * k))
    case = shape(size, [(cx - 13 * k, cy - 4 * k), (cx + 13 * k, cy - 4 * k), (cx + 13 * k, cy + 15 * k), (cx - 13 * k, cy + 15 * k)])
    whole = ImageChops.lighter(bow, case)
    img.alpha_composite(tint(INK, grown(whole, 2)))
    img.alpha_composite(relief(bow, [(66, 74, 92), (102, 112, 132), (146, 156, 174), (190, 198, 212), (226, 232, 240)], 3))
    img.alpha_composite(relief(case, GOLD, 5))
    hole = ImageChops.lighter(disc(size, cx, cy + 3 * k, 3.4 * k), shape(size, [(cx - 1.6 * k, cy + 3 * k), (cx + 1.6 * k, cy + 3 * k), (cx + 2.4 * k, cy + 11 * k), (cx - 2.4 * k, cy + 11 * k)]))
    img.alpha_composite(tint(INK, hole))


def halo(theme):
    size = (P.W * T, (P.PICK_H + 8) * T)
    w, h = size
    core = Image.new("L", size, 0)
    core.paste(arrow_plate((w, P.PICK_H * T)), (0, 4 * T))
    out = core.filter(ImageFilter.GaussianBlur(9))
    out = ImageChops.subtract(out.point(lambda v: min(255, int(v * 1.5))), grown(core, -3))
    c = np.array(theme["c"]) * 255
    return tint(tuple(int(v) for v in c), out)


def key(img, x, text, size=20):
    w = measure(text, size) + 14
    h = img.height
    cap = board(img.size, (x, 3, x + w, h - 4), 5)
    img.alpha_composite(tint(INK, grown(cap, 1)))
    img.alpha_composite(relief(cap, [(196, 178, 146), (222, 206, 172), (240, 228, 198), (252, 244, 222)], 4))
    write(img, text, (x + 7, h * 0.66), size, ((66, 34, 22), (40, 20, 14)), ink=(240, 228, 198), rim=0.6, shade=False)
    return x + w


def hint(parts):
    img = Image.new("RGBA", (P.ROW_W * T, 11 * T), (0, 0, 0, 0))
    a, b, c, d = parts
    size = 20
    y = img.height * 0.66
    x = img.width - sum(measure(t, size) for t in parts) - 62
    x = key(img, x, a, size) + 6
    x += write(img, b, (x, y), size, rim=1.6) + 14
    x = key(img, x, c, size) + 6
    write(img, d, (x, y), size, rim=1.6)
    out = Image.new("RGBA", (P.ROW_W * T, P.ROW_H * T), (0, 0, 0, 0))
    out.alpha_composite(img, (0, 2 * T))
    return out


def card(pic):
    size = (72, 72)
    img = Image.new("RGBA", size, (0, 0, 0, 0))
    body = board(size, (1, 1, 71, 71), 8)
    img.alpha_composite(tint(INK, body))
    inner = grown(body, -2)
    img.alpha_composite(clip(pic.convert("RGBA").resize(size, Image.Resampling.LANCZOS), inner))
    frame = ring(inner, 4)
    img.alpha_composite(tint(INK, ring(inner, 5)))
    img.alpha_composite(clip(relief(frame, GOLD, 2, 1.3), frame))
    return img


def locked(img):
    out = clip(graded(img, 0.25, 0.42, (14, 11, 18), 0.25), img.getchannel("A"))
    lock(out, img.width / 2, img.height / 2, 1.3)
    return out
