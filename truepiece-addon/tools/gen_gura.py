#!/usr/bin/env python3
import json
import math
import random
import sys
from multiprocessing import Pool

from PIL import Image

import gura_art as Q
from coplanar import settle
from gen_haki import Fx, lighter, sheet
from tp_kit import BP, ENTITY_FORMAT, RP, wjson

TEX = RP / "textures" / "entity" / "truepiece" / "gura"
T = "q.life_time"
SPAN = "q.property('truepiece:span')"
PITCH = "q.property('truepiece:pitch')"
ROLL = "q.property('truepiece:roll')"
SOIL = "q.property('truepiece:soil')"
RC = "controller.render.truepiece.gura"
CRACK = {"r": 48.0, "grow": 0.2, "gone": 0.95, "web": 512, "seed": 5, "scale": 118}
SPHERE = {"r": 16.0, "out": 0.25}
DOME = {"r": 64.0, "life": 1.3}
GROUND = {"rings": ((20, 8), (44, 14), (68, 19)), "speed": 21.0, "life": 2.7}
SLAB = {"cell": 40.0, "life": 0.9}
WAVE = {"cols": 16, "w": 20.0, "h": 128.0, "rise": 0.4, "fall": 0.55}
PANE = Q.Pane(CRACK["seed"])
UNIT = [0, 0, 0]


def shards():
    keys = [k for k in PANE.cells() if k[1] > 0]
    x = y = row = 0
    out = {}
    for key in sorted(keys, key=lambda k: -Q.splinter(PANE, k, CRACK["scale"], 1)[0].height):
        img, box = Q.splinter(PANE, key, CRACK["scale"], 1)
        if x + img.width > 256:
            x, y, row = 0, y + row + 1, 0
        out[key] = ((x, y), img.size, box)
        x, row = x + img.width + 1, max(row, img.height)
    return out, y + row


SHARDS, SHARD_H = shards()
CRACK_H = max(CRACK["web"], SHARD_H + 40)


def crack_model():
    web, r = CRACK["web"], CRACK["r"]
    g = Fx("geometry.truepiece.gura_crack", web + 256, CRACK_H, (9, 9), (0, 0, 0))
    rnd = random.Random(12)
    g.bone("root", None, UNIT)
    g.bone("tilt", "root", UNIT)
    out = {"root": {"rotation": [PITCH, "0", "0"]}, "tilt": {"rotation": ["0", "0", ROLL]}}
    since = f"math.max(0, {T} - {SPAN})"
    live = f"({T} < {SPAN} ? 1 : 0)"
    grow = f"math.min(1, {T} / {CRACK['grow']})"
    for i, (x, y) in enumerate(((math.cos(a), math.sin(a)) for a in PANE.angles)):
        tip = math.hypot(*PANE.node[i][-1]) * r * 0.94
        h = g.bone(f"arm{i}", "tilt", UNIT, (0, 0, math.degrees(math.atan2(-y, x)) * -1))
        b = g.bone(f"lt_fin{i}", h, UNIT)
        deep = rnd.uniform(9, 17)
        g.cube(b, (2, 0, -deep), (tip - 2, 0, deep), {"up": (web, CRACK_H - 40, 256, 40), "down": (web, CRACK_H - 40, 256, 40)})
        out[b] = {"scale": [f"{grow} * {live}", "1", f"{live} * (0.55 + 0.45 * math.min(1, {T} * 4)) * (1 + math.sin({T} * {700 + 90 * i}) * 0.08)"]}
    for name, z, k, turn, dim in (("lt_deep", -9, 0.7, 34, 0.9), ("lt_back", -4.5, 0.88, 17, 0.95), ("lt_web", 0, 1.0, 0, 1.0)):
        b = g.bone(name, "tilt", UNIT, (0, 0, turn) if turn else None)
        g.plane(b, "z", (-r * k, -r * k, z), (2 * r * k, 2 * r * k), (0, 0, web, web))
        beat = f"(1 + math.sin({T} * {900 + 170 * z}) * 0.012 * {live})"
        out[b] = {"scale": [f"{beat} * (1 + {since} * 0.5)", f"{beat} * (1 + {since} * 0.5)", "1"]}
    fly = f"(1 - math.pow(1 - math.min(1, {since} / 0.9), 2.3))"
    for n, (key, ((u, v), (w, h), (x0, y0, x1, y1))) in enumerate(SHARDS.items()):
        cx, cy = (x0 + x1) / 2 * r, -(y0 + y1) / 2 * r
        a, far = math.atan2(cy, cx), math.hypot(cx, cy) / r
        b = g.bone(f"lt_s{n}", "tilt", (cx, cy, 0))
        ww, hh = w / CRACK["scale"] * r, h / CRACK["scale"] * r
        g.plane(b, "z", (cx - ww / 2, cy - hh / 2, 0.4), (ww, hh), (web + u, v, w, h))
        out_r, kick = rnd.uniform(14, 40) * (0.5 + far), rnd.uniform(-46, 30)
        spin = [rnd.uniform(200, 620) * rnd.choice((-1, 1)) for _ in range(3)]
        out[b] = {"position": [f"{math.cos(a) * out_r:.1f} * {fly}", f"{math.sin(a) * out_r:.1f} * {fly} - {rnd.uniform(38, 66):.0f} * {since} * {since}", f"{kick:.1f} * {fly}"],
                  "rotation": [f"{s:.0f} * {since}" for s in spin],
                  "scale": f"{T} < {SPAN} ? 0 : math.max(0, 1 - math.max(0, {since} - {rnd.uniform(0.3, 0.6):.2f}) * 2.8)"}
    frames = f"{T} < {CRACK['grow']} ? math.floor({T} * {3 / CRACK['grow']:.3f}) : ({T} < {SPAN} ? 3 + math.mod(math.floor({T} * 13), 2) : math.min(7, 5 + math.floor({since} * 9)))"
    return g, out, frames, 8


def crack_paint(k):
    web = CRACK["web"]
    img = Image.new("RGBA", (web + 256, CRACK_H), (0, 0, 0, 0))
    grown, wide, glass = ((0.34, 6.4, 0.4), (0.62, 5.8, 0.7), (0.86, 5.4, 0.9), (1.0, 5.2, 1.0), (1.0, 4.5, 0.86), (1.0, 5.6, 0.0), (1.0, 3.4, 0.0), (1.0, 2.0, 0.0))[k]
    pic = Q.web(web, PANE, wide, grown, glass)
    keep = (1, 1, 1, 1, 1, 1, 0.55, 0.2)[k]
    if keep < 1:
        pic.putalpha(pic.getchannel("A").point(lambda a: int(a * keep)))
    img.paste(pic, (0, 0))
    img.paste(Q.fin(256, 40, 6), (web, CRACK_H - 40))
    if k > 4:
        for key, ((u, v), _, _) in SHARDS.items():
            img.paste(Q.splinter(PANE, key, CRACK["scale"])[0], (web + u, v))
    return img


def globe(g, bone, r, rows, seg, tex, k=1.012):
    u0, v0, tw, th = tex
    lo, hi = rows[0], rows[-1]
    for a0, a1 in zip(rows, rows[1:]):
        e0, e1 = math.radians(a0), math.radians(a1)
        h = 2 * r * math.sin((e1 - e0) / 2) * k
        n = max(4, round(seg * max(0.35, math.cos((e0 + e1) / 2))))
        w = 2 * r * max(math.cos(e0), math.cos(e1)) * math.sin(math.pi / n) * k
        d = r * math.cos((e1 - e0) / 2) * math.cos(math.pi / n)
        for i in range(n):
            g.plane(bone, "z", (-w / 2, -h / 2, -d), (w, h), (u0 + tw / n * i, v0 + th * (hi - a1) / (hi - lo), tw / n, th * (a1 - a0) / (hi - lo)),
                    (-math.degrees((e0 + e1) / 2), -360 / n * (i + 0.5), 0), UNIT)


def sphere_model():
    r = SPHERE["r"]
    g = Fx("geometry.truepiece.gura_sphere", 256, 256, (4, 4), (0, 0, 0))
    g.bone("root", None, UNIT)
    out = {}
    age = f"math.max(0, {T} - {SPAN})"
    size = f"(0.25 + 0.75 * math.min(1, {T} * 6)) * (1 + {age} * 5)"
    live = f"math.max(0, 1 - {age} * {1 / SPHERE['out']:.2f})"
    out["root"] = {"scale": f"({size}) * ({live} > 0 ? 1 : 0)"}
    for i in range(6):
        b = g.bone(f"lt_vein{i}", "root", UNIT)
        turn = (i * 61 % 180 - 90, i * 73, 0)
        g.plane(b, "z", (-r * 0.8, -r * 0.8, -r * 0.35), (r * 1.6, r * 1.6), (128, 128, 128, 128), turn, UNIT)
        out[b] = {"rotation": ["0", f"math.floor({T} * 11 + {i / 6:.2f}) * 83", "0"], "scale": f"math.mod(math.floor({T} * 16) + {i * 2}, 6) < 2 ? 1 : 0"}
    b = g.bone("lt_core", "root", UNIT)
    globe(g, b, r * 0.62, (-75, -25, 25, 75), 7, (0, 0, 256, 128))
    out[b] = {"rotation": [f"{T} * 210", f"{T} * -340", "0"], "scale": f"1 + math.sin({T} * 1300) * 0.09"}
    b = g.bone("lt_shell", "root", UNIT)
    globe(g, b, r, (-90, -54, -18, 18, 54, 90), 12, (0, 0, 256, 128))
    out[b] = {"rotation": ["0", f"{T} * 130", f"{T} * 60"], "scale": [f"1 + math.sin({T} * {q} + {o}) * 0.045" for q, o in ((1500, 0), (1240, 90), (1710, 200))]}
    for i, turn in enumerate(((0, 0, 0), (0, 60, 0), (0, 120, 0), (90, 0, 0), (45, 30, 0))):
        b = g.bone(f"lt_hoop{i}", "root", UNIT, turn)
        g.plane(b, "z", (-r * 1.18, -r * 1.18, 0), (r * 2.36, r * 2.36), (0, 128, 128, 128))
        out[b] = {"rotation": ["0", "0", f"{T} * {(190, -230, 260, -170, 300)[i]}"], "scale": f"1 + math.sin({T} * {1100 + 160 * i}) * 0.04"}
    return g, out, f"math.mod(math.floor({T} * 14), 6)", 6


def sphere_paint(k):
    return sheet(256, 256, (Q.shell(256, 128, 3, k / 6, 12, 0.2), (0, 0)), (Q.hoop(128, 2 + k % 3), (0, 128)), (Q.star(128, 9 + k, 7, 3.4), (128, 128)))


def dome_model():
    g = Fx("geometry.truepiece.gura_dome", 1024, 256, (46, 46), (0, 4, 0))
    g.bone("root", None, UNIT)
    r, rows = DOME["r"], (-12, 6, 26, 46, 66, 90)
    ease = f"(1 - math.pow(1 - math.min(1, {T} / {DOME['life']}), 3.4))"
    out = {"root": {"rotation": [PITCH, "0", "0"]}}
    for name, k, turn in (("lt_in", 0.86, -26), ("lt_out", 1.0, 16)):
        g.bone(name, "root", UNIT)
        globe(g, name, r * k, rows, 20, (0, 0, 1024, 256))
        out[name] = {"rotation": ["0", f"{T} * {turn}", "0"], "scale": f"(0.16 + 0.84 * {ease})"}
    return g, out, f"math.min(7, math.floor({T} * {8 / DOME['life']:.4f}))", 8


def dome_paint(k):
    return Q.dome(1024, 256, 31, k)


def slab(g, name, x, z, size, rnd, turn):
    w, h, d = size
    b = g.bone(name, "root", (x, 0, z), (0, turn, 0))
    pick = lambda a, c, v: (v + rnd.uniform(0, 64 - min(64, a)), rnd.uniform(0, 64 - min(64, c)), min(64, a), min(64, c))
    side = lambda a: (64 + rnd.uniform(0, 64 - min(64, a)), 0, min(64, a), min(64, h * 1.7))
    inner = g.bone(f"{name}_t", b, (x, -h * 0.4, z))
    g.cube(inner, (x - w / 2, -h, z - d / 2), (w, h, d), {"up": pick(w * 1.6, d * 1.6, 0), "north": side(w * 1.6), "south": side(w * 1.6), "east": side(d * 1.6), "west": side(d * 1.6)})
    return inner


def ground_model():
    g = Fx("geometry.truepiece.gura_ground", 128, 64, (11, 5), (0, 1, 0))
    rnd = random.Random(31)
    g.bone("root", None, UNIT)
    out = {}
    sink = f"math.max(0, {T} - {GROUND['life'] - 0.7})"
    n = 0
    for j, (r, count) in enumerate(GROUND["rings"]):
        wide = 2 * r * math.tan(math.pi / count)
        for i in range(count):
            a = (i + rnd.uniform(-0.12, 0.12) + 0.5 * (j % 2)) / count * 360
            rr = r * rnd.uniform(0.95, 1.06)
            x, z = math.sin(math.radians(a)) * rr, -math.cos(math.radians(a)) * rr
            h, d = rnd.uniform(10, 16) * (1.2 - 0.15 * j), rnd.uniform(15, 23)
            b = slab(g, f"p{n}", x, z, (wide * rnd.uniform(0.8, 1.02), h, d), rnd, a)
            wait = r / 16 / GROUND["speed"] + rnd.uniform(0, 0.03)
            up, tilt = rnd.uniform(0.62, 1.0) * (15, 15, 10)[j], rnd.uniform(20, 38) * (1.1, 1, 0.7)[j]
            go = f"math.clamp(({T} - {wait:.3f}) * {rnd.uniform(4.2, 5.4):.2f}, 0, 1)"
            out[b] = {"position": ["0", f"-1.5 + {up:.1f} * math.sin({go} * 128) * 1.27 - {sink} * {rnd.uniform(40, 60):.0f}", "0"],
                      "rotation": [f"{tilt:.1f} * {go}", "0", f"{rnd.uniform(-7, 7):.1f} * {go}"]}
            n += 1
    settle(g.bones, 0.12)
    return g, out, None, 1


def slab_model():
    g = Fx("geometry.truepiece.gura_slab", 128, 64, (7, 4), (0, 1, 0))
    rnd = random.Random(47)
    g.bone("root", None, UNIT)
    out, c = {}, SLAB["cell"]
    for n, (i, j) in enumerate(((-0.5, -0.5), (0.5, -0.5), (-0.5, 0.5), (0.5, 0.5))):
        x, z = i * c + rnd.uniform(-3, 3), j * c + rnd.uniform(-3, 3)
        size = (c * rnd.uniform(0.86, 1.06), rnd.uniform(28, 38), c * rnd.uniform(0.86, 1.06))
        b = slab(g, f"p{n}", x, z, size, rnd, rnd.uniform(-16, 16))
        u = f"math.clamp(({T} - {(0.5 + j) * 0.12 + rnd.uniform(0, 0.03):.3f}) * {rnd.uniform(1.5, 1.64):.2f}, 0, 1)"
        out[b] = {"position": ["0", f"-1.5 + {rnd.uniform(26, 36):.1f} * math.sin({u} * 180) - 340 * math.max(0, {u} - 0.9)", "0"],
                  "rotation": [f"{rnd.uniform(20, 32):.1f} * math.sin({u} * 270)", "0", f"{rnd.uniform(-9, 9):.1f} * math.sin({u} * 180)"]}
    settle(g.bones, 0.12)
    return g, out, None, 1


def ground_paint(k):
    name = Q.SOILS[k]
    return sheet(128, 64, (Q.soil(64, 64, name, True, 40), (0, 0)), (Q.soil(64, 64, name, False, 60), (64, 0)))


def heave_model():
    g = Fx("geometry.truepiece.gura_heave", 128, 64, (32, 8), (0, 2, 0))
    rnd = random.Random(47)
    g.bone("root", None, UNIT)
    out = {}
    r, c = HEAVE["r"], HEAVE["cell"]
    half = int(r // c)
    n = 0
    for i in range(-half, half + 1):
        for j in range(-half, half + 1):
            x, z = i * c + rnd.uniform(-5, 5) + (c / 2 if j % 2 else 0), j * c * 0.98 + rnd.uniform(-5, 5)
            far = math.hypot(x, z) / r
            if far > 1.0 or math.hypot(x, z) < 22:
                continue
            size = (c * rnd.uniform(0.8, 1.04), rnd.uniform(18, 26), c * rnd.uniform(0.8, 1.04))
            b = slab(g, f"p{n}", x, z, size, rnd, rnd.uniform(-16, 16))
            wait = (x + r) / 16 / HEAVE["speed"] + rnd.uniform(0, 0.05)
            up = (24 - 10 * far) * rnd.uniform(0.75, 1.1)
            u = f"math.clamp(({T} - {wait:.3f}) * 1.05, 0, 1)"
            out[b] = {"position": ["0", f"-1.5 + {up:.1f} * math.sin({u} * 180) - 340 * math.max(0, {u} - 0.9)", "0"],
                      "rotation": [f"{rnd.uniform(-9, 9):.1f} * math.sin({u} * 180)", "0", f"{-rnd.uniform(20, 32):.1f} * math.sin({u} * 270)"]}
            n += 1
    settle(g.bones, 0.12)
    return g, out, None, 1


FACE = ((0.0, -30, 74), (0.09, -20, 68), (0.2, -9, 62), (0.33, 1, 55), (0.47, 7, 48), (0.6, 8, 41), (0.72, 4, 34), (0.83, -5, 26), (0.93, -18, 14))
CURL = {"z": -15.0, "y": 96.0, "r": 27.0, "from": -34.0, "step": 24.0, "n": 8}


def wave_model():
    g = Fx("geometry.truepiece.gura_wave", 512, 256, (26, 14), (0, 4, 0))
    rnd = random.Random(8)
    cols, w, h = WAVE["cols"], WAVE["w"], WAVE["h"]
    over = f"math.max(0, {T} - {SPAN})"
    up = f"(1 - math.pow(1 - math.min(1, {T} / {WAVE['rise']}), 2.4))"
    down = f"math.max(0, 1 - {over} / {WAVE['fall']})"
    g.bone("root", None, UNIT)
    out = {"root": {"scale": [f"0.5 + 0.5 * {up}", f"(0.05 + 0.95 * {up}) * (0.02 + 0.98 * math.pow({down}, 0.7))", f"1 + {over} * 0.9"]}}
    half = (cols - 1) / 2
    for i in range(cols):
        side = (i - half) / half
        tall = 1 - 0.42 * abs(side) ** 2.6 + rnd.uniform(-0.035, 0.035)
        back = 26 * abs(side) ** 2.2
        x = (i - half) * w
        c = g.bone(f"col{i}", "root", (x, 0, back))
        uw, u = 256 / cols, 256 / cols * i
        for (y0, z0, b0), (y1, z1, b1) in zip(FACE, FACE[1:]):
            ya, yb = y0 * h * tall, y1 * h * tall + 0.6
            za, zb = (z0 + z1) / 2 + back, (b0 + b1) / 2 + back
            v = 192 * (1 - y1)
            face = (u, v, uw, 192 * (y1 - y0))
            g.cube(c, (x - w / 2, ya, za), (w, yb - ya, zb - za), {"north": face, "south": (256 + u, *face[1:]), "up": (256 + u, v, uw, 5),
                                                                  "east": (256 + u, v, 14, face[3]), "west": (256 + u, v, 14, face[3])})
        fill = (u, 24, uw, 40)
        g.cube(c, (x - w / 2 + 0.4, h * tall * 0.74, -20 + back), (w - 0.8, h * tall * 0.16, 30), {"north": fill, "south": (256 + u, 24, uw, 40), "down": fill})
        lip = g.bone(f"lip{i}", c, (x, h * tall * 0.86, back))
        for k in range(CURL["n"]):
            f = k / (CURL["n"] - 1)
            deg = CURL["from"] + CURL["step"] * k + side * side * 10
            q = math.radians(deg)
            r = CURL["r"] * (1 - 0.3 * f)
            z, y = CURL["z"] - r * math.sin(q) + back, (CURL["y"] + r * math.cos(q)) * tall
            thick, deep, grown = 17 - 11.5 * f, 13.5 - 3 * f, 0.15 * (k + 1)
            at = 64 / CURL["n"]
            out_uv, in_uv = (320 + 128 / cols * i, 192 + at * k, 128 / cols, at), (u, 46 + 8 * k, uw, 12)
            g.cube(lip, (x - w / 2 - grown, y - thick / 2, z - deep / 2), (w + 2 * grown, thick, deep),
                   {"up": out_uv, "down": in_uv, "north": out_uv, "south": (256 + u, 2, uw, 16), "east": (256 + u, 2, 16, 16), "west": (256 + u, 2, 16, 16)}, (-deg, 0, 0))
        out[c] = {"position": ["0", f"math.sin({T} * 210 + {i * 47}) * 3.4", f"math.cos({T} * 170 + {i * 39}) * 4.6"]}
        out[lip] = {"rotation": [f"math.sin({T} * 260 + {i * 53}) * 5 - math.min(1, {T} * 1.4) * 8", "0", "0"]}
    for i in range(88):
        x = rnd.uniform(-1, 1) * (half + 0.4) * w
        side = x / (half * w)
        tall = 1 - 0.42 * min(1, abs(side)) ** 2.6
        back = 26 * min(1, abs(side)) ** 2.2
        low = i % 5 < 3
        s = rnd.uniform(4, 10.5) if low else rnd.uniform(3, 7)
        y, z = (rnd.uniform(0, 10), rnd.uniform(-54, -28)) if low else (h * tall * rnd.uniform(0.92, 1.0), rnd.uniform(-36, 6))
        b = g.bone(f"foam{i}", "root", (x, y, z + back))
        uv = lambda: (rnd.uniform(0, 64 - s), 192 + rnd.uniform(0, 64 - s), s, s)
        g.cube(b, (x - s / 2, y - s / 2, z + back - s / 2), (s, s * rnd.uniform(0.65, 0.95), s), {f: uv() for f in ("north", "south", "up", "down", "east", "west")},
               tuple(rnd.uniform(-40, 40) for _ in range(3)))
        out[b] = {"position": [f"math.sin({T} * {rnd.uniform(120, 260):.0f} + {i * 31}) * 4", f"math.abs(math.sin({T} * {rnd.uniform(220, 380):.0f} + {i * 57})) * {rnd.uniform(5, 14):.1f}",
                               f"math.sin({T} * {rnd.uniform(140, 240):.0f} + {i * 23}) * 7"],
                  "rotation": [f"{T} * -{rnd.uniform(60, 220):.0f}", "0", f"math.sin({T} * 200 + {i * 40}) * 20"]}
    for i, (z, y, tall, lean) in enumerate(((-56, -4, 46, -22), (-34, 88, 44, 26))):
        b = g.bone(f"lt_mist{i}", "root", (0, y, z))
        ww = cols * w * 1.02
        g.plane(b, "z", (-ww / 2, y, z), (ww, tall), (64, 192, 192, 48), (lean, 0, 0), (0, y, z))
        out[b] = {"position": [f"math.sin({T} * {150 + 60 * i}) * 9", f"math.sin({T} * 330) * 3", "0"], "scale": ["1", f"0.8 + math.sin({T} * {420 + 90 * i}) * 0.24", "1"]}
    settle([b for b in g.bones if not b["name"].startswith("lt_")], 0.15)
    return g, out, f"math.mod(math.floor({T} * 11), 6)", 6


def wave_paint(k):
    p = k / 6
    return sheet(512, 256, (Q.sea_front(256, 192, 4, p), (0, 0)), (Q.sea_back(256, 192, 8, p), (256, 0)), (Q.foam(64, 64, 9, p), (0, 192)),
                 (Q.spray_strip(192, 48, 4 + k), (64, 192)), (Q.sea_crest(128, 64, 14, p), (320, 192)))


MODELS = {
    "gura_crack": (crack_model, crack_paint, {"lit": False}),
    "gura_sphere": (sphere_model, sphere_paint, {"lit": False}),
    "gura_dome": (dome_model, dome_paint, {"lit": False}),
    "gura_ground": (ground_model, ground_paint, {"lit": True, "soil": True}),
    "gura_slab": (slab_model, ground_paint, {"lit": True, "soil": True}),
    "gura_wave": (wave_model, wave_paint, {"lit": True}),
}
FILE = {"gura_slab": "ground"}
POSES = ("gura_punch", "gura_crack", "gura_stomp", "gura_kabuto", "gura_shima", "gura_kaishin", "gura_world")
LANG = [f"entity.truepiece:{name}.name=Quake" for name in MODELS]


def controllers(name, g, frames, count, o):
    glow = [b["name"] for b in g.bones if b["name"].startswith("lt_")]
    solid = any(b["cubes"] for b in g.bones if not b["name"].startswith("lt_"))
    pick = SOIL if o.get("soil") else frames
    tex = {"arrays": {"textures": {"Array.frames": [f"Texture.f{k}" for k in range(count)]}}, "textures": [f"Array.frames[{pick}]"]}
    out = {}
    if solid:
        out[f"{RC}_{name[5:]}"] = {**tex, "geometry": "Geometry.default", "materials": [{"*": "Material.default"}], "ignore_lighting": not o["lit"],
                                   **({"part_visibility": [{"*": True}] + [{n: False} for n in glow]} if glow else {})}
    if glow:
        out[f"{RC}_{name[5:]}_glow"] = {**tex, "geometry": "Geometry.default", "materials": [{"*": "Material.glow"}], "ignore_lighting": True,
                                        **({"part_visibility": [{"*": False}] + [{n: True} for n in glow]} if solid else {})}
    return out


def entity_files(name, count, rcs):
    pic = FILE.get(name, name[5:])
    wjson(RP / "entity" / f"{name}.entity.json", {"format_version": "1.10.0", "minecraft:client_entity": {"description": {
        "identifier": f"truepiece:{name}",
        "materials": {"default": "entity_alphatest", "glow": "entity_alphablend"},
        "textures": {f"f{k}": f"textures/entity/truepiece/gura/{pic}_{k}" for k in range(count)},
        "geometry": {"default": f"geometry.truepiece.{name}"},
        "animations": {"move": f"animation.truepiece.{name}"},
        "scripts": {"scale": "q.property('truepiece:size')", "animate": ["move"]},
        "render_controllers": list(rcs)}}})
    prop = lambda lo, hi, d: {"type": "float", "range": [lo, hi], "default": d, "client_sync": True}
    wjson(BP / "entities" / f"{name}.json", {"format_version": ENTITY_FORMAT, "minecraft:entity": {
        "description": {"identifier": f"truepiece:{name}", "is_spawnable": False, "is_summonable": True,
                        "properties": {"truepiece:size": prop(0.25, 8.0, 1.0), "truepiece:pitch": prop(-90.0, 90.0, 0.0), "truepiece:roll": prop(-180.0, 180.0, 0.0),
                                       "truepiece:span": prop(0.0, 30.0, 0.5), "truepiece:soil": {"type": "int", "range": [0, len(Q.SOILS) - 1], "default": 0, "client_sync": True}}},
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


def paint(job):
    name, k = job
    lighter(MODELS[name][1](k)).save(TEX / f"{FILE.get(name, name[5:])}_{k}.png", optimize=True)
    return name


def fists():
    import preview as PV
    lib = json.loads((RP / "animations" / "truepiece_player.animation.json").read_text())["animations"]
    body = PV.rider_model(PV.SKIN_REF)
    out = {}
    for name in POSES:
        anim = lib[f"animation.truepiece.player.{name}"]
        rows = []
        for k in range(round(anim["animation_length"] * 20) + 1):
            xf = PV.bound_xforms(body, anim, k / 20)
            row = []
            for bone, x in (("rightArm", -6.0), ("leftArm", 6.0)):
                p = xf[bone]((x, 13.0, 0.0))
                row += [round(-p[0] * body.scale / 16, 2), round(p[1] * body.scale / 16, 2), round(-p[2] * body.scale / 16, 2)]
            rows.append(row)
        out[name] = rows
    return out


def data():
    ticks = lambda s: round(s * 20)
    body = {"crack": {"reach": CRACK["r"] / 16, "gone": ticks(CRACK["gone"])}, "sphere": {"gone": ticks(SPHERE["out"])}, "dome": {"life": ticks(DOME["life"]), "reach": DOME["r"] / 16},
            "ground": {"life": ticks(GROUND["life"]), "reach": 4.8}, "slab": {"life": ticks(SLAB["life"]), "wide": SLAB["cell"] * 2 / 16},
            "wave": {"wide": WAVE["cols"] * WAVE["w"] / 16, "tall": WAVE["h"] / 16, "front": 3.4, "gone": ticks(WAVE["fall"])}, "soils": list(Q.SOILS), "fists": fists()}
    (BP / "scripts" / "gura_data.js").write_text(f"export const QUAKE = {json.dumps(body, separators=(',', ':'))};\n")


def main(only=None):
    rcs, anims, jobs = {}, {}, []
    for name, (model, _, o) in MODELS.items():
        g, anim, frames, count = model()
        count = len(Q.SOILS) if o.get("soil") else count
        mine = controllers(name, g, frames, count, o)
        rcs.update(mine)
        anims[f"animation.truepiece.{name}"] = {"loop": True, "bones": anim}
        wjson(RP / "models" / "entity" / f"{name}.geo.json", g.json(), compact=True)
        entity_files(name, count, mine)
        if name not in FILE and (not only or name in only):
            jobs += [(name, k) for k in range(count)]
        print(name, "bones", len(g.bones), "cubes", sum(len(b["cubes"]) for b in g.bones), "faces", sum(len(c["uv"]) for b in g.bones for c in b["cubes"]))
    wjson(RP / "render_controllers" / "gura.render_controllers.json", {"format_version": "1.10.0", "render_controllers": rcs})
    wjson(RP / "animations" / "gura.animation.json", {"format_version": "1.10.0", "animations": anims}, compact=True)
    data()
    TEX.mkdir(parents=True, exist_ok=True)
    with Pool(4) as pool:
        list(pool.imap_unordered(paint, jobs))
    print("quake effects written")


if __name__ == "__main__":
    main(set(sys.argv[1].split(",")) if len(sys.argv) > 1 else None)
