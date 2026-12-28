import argparse
import json
import math
import tempfile
from multiprocessing import cpu_count, get_context
from pathlib import Path

import numpy as np
from PIL import Image

import gen_wheel as GW
import mahoraga_anims as MA
import paint as P
import stage as S
import view as V
from sculpt import RP

W, H = 256, 172
FRAMES = 16
FPS = 9
INK = (20, 17, 26)

LIGHT = {"holy": ((9, 14, 22), (24, 58, 66), (206, 240, 232)), "void": ((8, 8, 18), (32, 34, 74), (196, 204, 255)),
         "gilt": ((18, 11, 12), (86, 50, 24), (255, 226, 160)), "rust": ((16, 11, 14), (92, 40, 30), (250, 206, 170)),
         "lapse": ((6, 10, 26), (18, 52, 116), (196, 226, 255)), "reversal": ((20, 7, 12), (104, 24, 30), (255, 206, 190)), "hollow": ((14, 7, 28), (66, 26, 112), (236, 208, 255))}


PLATES = {
    "extermination": dict(tone="holy", cam=((8.0, 9.6, 1.0), (2.9, 0, 4.4), 62), ticks=[3, 7, 11, 15, 19, 22, 24, 25, 26, 28, 30, 33, 37, 42, 48, 54], moon=(0.27, 0.27, 0.17)),
    "severance": dict(tone="void", cam=((8.6, 8.0, 1.2), (3.4, 0, 3.4), 60), ticks=[8, 11, 13, 14, 15, 16, 17, 18, 19, 20, 22, 25, 28, 32, 38, 44], moon=(0.24, 0.30, 0.20)),
    "whirl": dict(tone="holy", cam=((7.6, 5.4, 3.4), (0, 0, 2.3), 62), ticks=[3, 6, 9, 12, 14, 16, 18, 20, 22, 24, 26, 28, 30, 33, 37, 41], moon=(0.74, 0.20, 0.15)),
    "descent": dict(tone="gilt", cam=((10.4, 12.0, 1.2), (8.6, 0, 6.2), 66), ticks=[7, 10, 13, 17, 21, 25, 29, 33, 35, 36, 37, 39, 41, 44, 49, 56], moon=(0.50, 0.34, 0.24)),
    "uproot": dict(tone="rust", cam=((7.0, 8.8, 1.2), (3.6, 0, 3.7), 62), ticks=[9, 13, 17, 20, 23, 26, 29, 32, 34, 35, 36, 37, 39, 42, 46, 52], moon=(0.68, 0.30, 0.18)),
    "judgement": dict(tone="gilt", cam=((12.0, 3.6, 0.9), (0, 0.3, 6.8), 74), ticks=[12, 15, 18, 21, 24, 27, 31, 36, 44, 58, 61, 63, 66, 70, 76, 86], moon=(0.5, 0.3, 0.0)),
    "adapt": dict(tone="gilt", cam=((6.6, -1.6, 2.0), (0, -0.1, 2.9), 50), ticks=[2, 5, 8, 10, 12, 14, 16, 18, 20, 22, 24, 27, 30, 33, 37, 41], moon=(0.5, 0.36, 0.0)),
    "infinity": dict(tone="lapse", cam=((2.6, 3.5, 1.5), (0.55, 0, 1.15), 50), ticks=[2, 4, 5, 6, 7, 8, 10, 12, 15, 25, 26, 28, 30, 33, 36, 40], moon=(0.27, 0.30, 0.20)),
    "blue_step": dict(tone="lapse", cam=((23.5, 6.2, 1.5), (20.6, 0, 1.35), 62), ticks=[0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 15, 18], moon=(0.30, 0.30, 0.21)),
    "lapse_blue": dict(tone="lapse", cam=((2.0, 9.0, 1.7), (5.2, 0, 1.7), 60), ticks=[6, 9, 13, 18, 23, 28, 34, 40, 46, 52, 58, 64, 67, 69, 72, 77], moon=(0.26, 0.28, 0.17)),
    "reversal_red": dict(tone="reversal", cam=((3.0, 9.4, 1.5), (6.4, 0, 1.7), 64), ticks=[3, 5, 7, 9, 11, 12, 13, 14, 15, 16, 17, 18, 20, 22, 25, 30], moon=(0.25, 0.30, 0.19)),
    "hollow_purple": dict(tone="hollow", cam=((4.6, 7.6, 1.5), (4.0, 0, 1.9), 62), ticks=[5, 9, 14, 18, 22, 25, 28, 31, 34, 37, 41, 44, 46, 48, 51, 56], moon=(0.68, 0.28, 0.19)),
    "unlimited_void": dict(tone="void", cam=((-3.4, 5.2, 1.5), (3.0, -0.3, 3.0), 70), ticks=[6, 13, 19, 21, 24, 27, 30, 40, 50, 60, 75, 90, 110, 130, 150, 170], moon=(0.5, 0.3, 0.0)),
}


def backdrop(tone, moon, seed):
    low, high, glow = (np.array(c, float) for c in LIGHT[tone])
    x, y = np.meshgrid((np.arange(W) + 0.5) / W, (np.arange(H) + 0.5) / H)
    wash = P.fbm(x * 1.4, y * 2.4, seed, 5, 5, 5)
    img = low + (high - low) * (np.clip(y * 1.35, 0, 1) ** 1.4 * (0.75 + 0.5 * wash))[..., None]
    streak = np.clip(P.fbm(x * 0.7, y * 5.0, seed + 3, 4, 4, 6) - 0.52, 0, 1) * 2.6
    if moon[2]:
        d = np.hypot((x - moon[0]) * W / H, y - moon[1])
        disc = P.step(moon[2] + 0.012, moon[2] - 0.012, d)
        halo = np.exp(-np.maximum(0, d - moon[2]) * 9) * 0.34
        mark = 0.82 + 0.22 * P.fbm(x * 2, y * 2, seed + 9, 5, 6, 6)
        img = img + (glow - img) * (disc * mark * 0.92)[..., None] + glow * (halo * (1 - disc))[..., None]
    img = img * (1 - 0.72 * np.clip(streak, 0, 1)[..., None]) + low * 0.72 * np.clip(streak, 0, 1)[..., None]
    return img


def ground(tone, seed):
    low, high, _ = (np.array(c, float) for c in LIGHT[tone])

    def f(big, img, zb):
        far = np.where(zb > 0, 1 / np.maximum(zb, 1e-6), 1e3)
        ys, xs = np.nonzero(zb > 0)
        base = np.abs(img - np.array(MARK, float)).sum(-1) < 90
        base &= zb > 0
        n = P.fbm((np.arange(img.shape[1]) / img.shape[1])[None, :].repeat(img.shape[0], 0) * 3, (np.arange(img.shape[0]) / img.shape[0])[:, None].repeat(img.shape[1], 1) * 9, seed, 4, 5, 9)
        soil = np.array(INK, float) * 0.9 + (high * 0.55) * (0.35 + 0.9 * n)[..., None]
        k = np.clip((far - 14) / 42, 0, 1)[..., None]
        soil = soil * (1 - k) + (low * 0.35 + high * 0.8) * k
        img[base] = soil[base]
        sky = zb <= 0
        s = np.asarray(Image.fromarray(np.clip(SKYS[tone, seed], 0, 255).astype(np.uint8)).resize((img.shape[1], img.shape[0]), Image.BICUBIC), float)
        img[sky] = s[sky]

    return f


HAIR = (226, 231, 244)
EYES = (120, 214, 255)
HEIR = [("head", (-4, 24, -4), (8, 7, 8), (222, 182, 154)), ("hair", (-4.3, 28.4, -4.3), (8.6, 4.2, 8.6), HAIR), ("hair", (-4.3, 24.8, -1.6), (8.6, 4, 5.9), HAIR), ("hair", (-3.4, 32.4, -3.6), (6.8, 1.1, 6.8), HAIR),
        ("hair", (-2.9, 27.1, -4.12), (1.7, 0.9, 0.2), EYES), ("hair", (1.2, 27.1, -4.12), (1.7, 0.9, 0.2), EYES)]
MARK = (255, 0, 255)
SKYS = {}


def finish(img, tone, seed):
    a = np.asarray(img, float) / 255
    h, w = a.shape[:2]
    low, high, glow = (np.array(c, float) / 255 for c in LIGHT[tone])
    y = (a @ np.array((0.3, 0.55, 0.15)))[..., None]
    duo = np.where(y < 0.45, low * 0.6 + (high * 1.5 - low * 0.6) * (y / 0.45), high * 1.5 + (glow - high * 1.5) * ((y - 0.45) / 0.55))
    green = np.clip((a[..., 1] - np.maximum(a[..., 0], a[..., 2])) * 5, 0, 1)[..., None]
    a = a + (duo - a) * np.clip(0.30 + 0.62 * green, 0, 1)
    lum = a.max(-1, keepdims=True)
    hot = a * np.clip((lum - 0.62) / 0.38, 0, 1)
    g = sum(np.stack([P.blur(hot[..., c], r) for c in range(3)], -1) * k for r, k in ((3, 0.5), (9, 0.55)))
    a = 1 - (1 - np.clip(a, 0, 1)) * (1 - np.clip(g * 0.6, 0, 1))
    x, y = np.meshgrid((np.arange(w) + 0.5) / w - 0.5, (np.arange(h) + 0.5) / h - 0.5)
    v = 1 - 0.55 * np.clip(np.hypot(x * 1.5, y * 1.5) - 0.42, 0, 1) ** 1.5
    a = a * v[..., None]
    a = np.clip((a - 0.02) * 1.06, 0, 1) ** 0.94
    return Image.fromarray((np.round(a * 60) / 60 * 255).astype(np.uint8))


STILLS = {
    "seals": dict(trace="adapt", tick=16, tone="gilt", cam=((4.4, -2.0, 1.7), (0.0, -0.35, 4.05), 50), moon=(0.30, 0.34, 0.24)),
    "sorcerers": dict(trace="judgement", tick=16, tone="void", cam=((13.5, 5.8, 1.0), (0, -0.4, 3.0), 52), moon=(0.40, 0.36, 0.24)),
    "guide": dict(trace="severance", tick=12, tone="void", cam=((4.6, 3.1, 1.3), (0.5, 0.0, 2.5), 56), moon=(0.76, 0.27, 0.18)),
    "settings": dict(trace="extermination", tick=9, tone="holy", cam=((5.6, 3.4, 0.9), (0.6, 0, 4.3), 62), moon=(0.24, 0.30, 0.17)),
    "gojo": dict(trace="gojo", tick=25, tone="hollow", cam=((3.1, -0.5, 1.2), (0, 0.1, 1.62), 58), moon=(0.5, 0.34, 0.0)),
    "operator": dict(trace="uproot", tick=28, tone="rust", cam=((6.2, 3.6, 0.9), (0.9, 0.0, 3.9), 62), moon=(0.76, 0.26, 0.17)),
}
SW, SH = 512, 344
BANNER = dict(size=(600, 232), tone="void", cam=((-3.3, 3.2, -6.4), (-2.05, 3.05, 0.0), 34), moon=(0.70, 0.46, 0.33))
IDLE = dict(size=(W, H), tone="holy", cam=((-1.5, 2.3, -9.0), (0.0, 2.75, 0.0), 36), moon=(0.5, 0.40, 0.29))


def sky(tone, moon, seed):
    if (tone, seed) not in SKYS:
        SKYS[tone, seed] = backdrop(tone, moon, seed)


def idle(p, t, seed):
    bones, tex = V.load(RP / "models" / "entity" / "mahoraga.geo.json", RP / "textures" / "entity" / "jujutsu" / "mahoraga.png")
    lib = json.loads((RP / "animations" / "mahoraga.animation.json").read_text())["animations"]
    worn = [(lib[f"{MA.A}.{n}"], 0.0, 1.0) for n in ("stance", "look", "tail", "wings", "wheel")]
    env = V.Env({"_q_life_time": t, "_v_flare": 0.5 + 0.5 * math.sin(t * 3), "_q_target_x_rotation": 4.0, "_q_target_y_rotation": -10.0 + 7 * math.sin(t * 1.7)})
    quads = V.faces(bones, V.bones_at(bones, V.pose(worn, env)), tex, MA.SCALE)
    w, h = p["size"]
    cam = V.Camera(*p["cam"][:2], w, h, p["cam"][2])
    sky(p["tone"], p["moon"], seed)
    return finish(V.render(cam, quads, ss=2, ground=MARK, after=(ground(p["tone"], seed),)), p["tone"], seed)


def frame(job):
    name, i = job
    if name == "banner":
        return idle(BANNER, 1.3, 301)
    if name == "mahoraga":
        return idle(IDLE, 1.0 + 0.11 * min(i, FRAMES - i), 302)
    if i is None:
        p = STILLS[name]
        seed = sum(map(ord, name)) + 100
        sky(p["tone"], p["moon"], seed)
        return finish(S.scene(p["trace"], p["tick"], p["cam"], (SW, SH), ss=2, under=(ground(p["tone"], seed),)), p["tone"], seed)
    p = PLATES[name]
    seed = sum(map(ord, name))
    sky(p["tone"], p["moon"], seed)
    img = S.scene(name, p["ticks"][i], p["cam"], (W, H), ss=2, under=(ground(p["tone"], seed),))
    return finish(img, p["tone"], seed)


def setup():
    with tempfile.TemporaryDirectory() as t:
        S.TRACE.update(S.record(t))
    S.docs()
    S.FOG.clear()
    for k in list(S.GROUNDS):
        S.GROUNDS[k] = MARK
    GW.HEAD[:] = HEIR
    S.PEOPLE.update(leg=(24, 21, 32), body=(32, 28, 42), head=(40, 35, 48))


def render(jobs):
    with get_context("fork").Pool(min(4, cpu_count())) as pool:
        return dict(zip(jobs, pool.map(frame, jobs, chunksize=2)))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("-o", required=True)
    ap.add_argument("--only", default="")
    ap.add_argument("--step", type=int, default=5)
    a = ap.parse_args()
    setup()
    names = [n for n in a.only.split(",") if n] or ["mahoraga", *PLATES, "banner", *STILLS]
    stills = [n for n in names if n in STILLS or n == "banner"]
    plates = [n for n in names if n not in stills]
    picks = range(0, FRAMES, a.step)
    shots = render([(n, i) for n in plates for i in picks] + [(n, None) for n in stills])
    cols = max(1, SW * 4 // W if stills else len(picks))
    o = Image.new("RGB", (W * cols, H * len(plates) + SH * ((len(stills) + 3) // 4)))
    for y, n in enumerate(plates):
        for x, i in enumerate(picks):
            o.paste(shots[n, i], (x * W, y * H))
    for k, n in enumerate(stills):
        o.paste(shots[n, None], (k % 4 * SW, H * len(plates) + k // 4 * SH))
    o.save(a.o)
