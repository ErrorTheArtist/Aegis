#!/usr/bin/env python3
import json
import math
import random
import sys
from multiprocessing import Pool

import numpy as np
from PIL import Image

import gryphon_sculpt as GY
import haki_art as A
from coplanar import settle
from tp_kit import BP, ENTITY_FORMAT, RP, save, wjson

TEX = RP / "textures" / "entity" / "truepiece" / "haki"
T = "q.life_time"
SPAN = "q.property('truepiece:span')"
RC = "controller.render.truepiece.haki"
SLASH = {"w": 72.0, "d": 48.0, "front": -22.0, "y": 8.0}
DOME = {"r": 64.0, "life": 1.3}
WAVE = {"r": 64.0, "life": 1.15}
BOLT = {"h": 448.0, "w": 112.0, "life": 0.62}
REND = {"len": 80.0, "life": 3.2}
SKY = {"half": 560, "cell": 70, "gather": 0.55, "open": 0.95, "slide": 0.32, "hold": 3.1, "life": 4.0, "gap": 208, "drop": 21}
ROCKS = {"rise": 0.9}


class Fx:
    def __init__(self, gid, w, h, bounds, offset=(0, 0.5, 0)):
        self.gid, self.w, self.h, self.bounds, self.offset = gid, w, h, bounds, offset
        self.bones, self.by = [], {}

    def bone(self, name, parent=None, pivot=(0, 0, 0), rotation=None):
        b = {"name": name, "pivot": [round(v, 3) for v in pivot]}
        if parent:
            b["parent"] = parent
        if rotation:
            b["rotation"] = [round(v, 3) for v in rotation]
        b["cubes"] = []
        self.bones.append(b)
        self.by[name] = b
        return name

    def cube(self, bone, origin, size, faces, rotation=None, pivot=None):
        c = {"origin": [round(v, 3) for v in origin], "size": [round(v, 3) for v in size]}
        if rotation:
            c["pivot"] = [round(v, 3) for v in (pivot or [o + s / 2 for o, s in zip(origin, size)])]
            c["rotation"] = [round(v, 3) for v in rotation]
        c["uv"] = {f: {"uv": [round(u, 3), round(v, 3)], "uv_size": [round(w, 3), round(h, 3)]} for f, (u, v, w, h) in faces.items()}
        self.by[bone]["cubes"].append(c)

    def block(self, bone, origin, size, tile, rnd, dens=2.0, rotation=None, pivot=None, skip=()):
        u0, v0, tw, th = tile
        w, h, d = size
        faces = {}
        for f, (a, b) in {"north": (w, h), "south": (w, h), "west": (d, h), "east": (d, h), "up": (w, d), "down": (w, d)}.items():
            if f in skip:
                continue
            a, b = min(tw, a * dens), min(th, b * dens)
            faces[f] = (u0 + rnd.uniform(0, tw - a), v0 + rnd.uniform(0, th - b), a, b)
        self.cube(bone, origin, size, faces, rotation, pivot)

    def plane(self, bone, axis, origin, size, uv, rotation=None, pivot=None):
        u, v, w, h = uv
        a, b = size
        if axis == "z":
            self.cube(bone, origin, (a, b, 0), {"north": uv, "south": (u + w, v, -w, h)}, rotation, pivot)
        elif axis == "x":
            self.cube(bone, origin, (0, b, a), {"east": uv, "west": (u + w, v, -w, h)}, rotation, pivot)
        else:
            self.cube(bone, origin, (a, 0, b), {"up": (u, v + h, w, -h), "down": (u, v + h, w, -h)}, rotation, pivot)

    def json(self):
        bones = [{k: v for k, v in b.items() if k != "cubes" or v} for b in self.bones]
        return {"format_version": "1.16.0", "minecraft:geometry": [{
            "description": {"identifier": self.gid, "texture_width": self.w, "texture_height": self.h, "visible_bounds_width": self.bounds[0],
                            "visible_bounds_height": self.bounds[1], "visible_bounds_offset": list(self.offset)}, "bones": bones}]}


def sheet(w, h, *parts):
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    for p, at in parts:
        img.paste(p, at)
    return img


def curve(x):
    return SLASH["front"] + SLASH["d"] * (0.05 + 0.62 * (x / (SLASH["w"] / 2)) ** 2)


def slash_model():
    g = Fx("geometry.truepiece.haki_slash", 256, 256, (9, 6))
    y = SLASH["y"]
    g.bone("root", None, (0, y, 0))
    g.bone("arc", "root", (0, y, 0))
    n = 20
    for k in range(n):
        x0, x1 = (-0.94 + 1.88 * k / n) * SLASH["w"] / 2, (-0.94 + 1.88 * (k + 1) / n) * SLASH["w"] / 2
        z0, z1 = curve(x0), curve(x1)
        xm, zm = (x0 + x1) / 2, (z0 + z1) / 2
        s = max(0.05, 1 - (abs(xm) / (SLASH["w"] / 2)) ** 2) ** 0.7
        ln, turn = math.hypot(x1 - x0, z1 - z0) + 0.7, -math.degrees(math.atan2(z1 - z0, x1 - x0))
        wide, tall = 0.7 + 4.4 * s, 0.6 + 4.6 * s
        u = k * 256 / n
        faces = {f: (u, 212, 256 / n, 24) for f in ("up", "down", "north", "south")}
        g.cube("arc", (xm - ln / 2, y - tall / 2, zm + 0.5), (ln, tall, wide), faces, (0, turn, 0), (xm, y, zm + 0.5))
    for i, (tilt, lift) in enumerate(((0, 0), (7, 1.2), (-7, -1.2))):
        b = g.bone(f"lt_sheet{i}", "root", (0, y + lift, SLASH["front"]))
        g.plane(b, "y", (-SLASH["w"] / 2, y + lift, SLASH["front"]), (SLASH["w"], SLASH["d"]), (0, 0, 256, 170), (tilt, 0, 0), (0, y + lift, SLASH["front"]))
    for i, (x, turn, ln, tall, row) in enumerate(((0, 0, 46, 13, 0), (-13, 9, 40, 11, 1), (14, -10, 42, 12, 0), (-25, 17, 30, 9, 1), (26, -18, 31, 9, 0))):
        b = g.bone(f"lt_bolt{i}", "root", (x, y, curve(x)))
        z = curve(x)
        g.plane(b, "x", (x, y - tall / 2, z), (ln, tall), (0, 171 + row * 20, 256, 20), (0, turn, 0), (x, y, z))
    spin = {"root": {"rotation": ["0", "0", "q.property('truepiece:roll')"]},
            "arc": {"scale": [f"0.55 + math.min(1, {T} * 7) * 0.45 + {T} * 0.12", f"1 + math.sin({T} * 1500) * 0.09", f"1 + math.sin({T} * 1100) * 0.05"]}}
    for i in range(3):
        spin[f"lt_sheet{i}"] = {"rotation": [f"math.sin({T} * {700 + 160 * i} + {i * 120}) * 3", "0", f"math.sin({T} * {560 + 130 * i}) * 2"],
                                "scale": [f"0.55 + math.min(1, {T} * 7) * 0.45 + {T} * 0.12", "1", f"0.3 + math.min(1, {T} * 5) * 0.7 + math.sin({T} * 1000 + {i * 90}) * 0.06"]}
    for i in range(5):
        spin[f"lt_bolt{i}"] = {"rotation": ["0", "0", f"math.floor({T} * 15 + {i * 0.37}) * 137"],
                               "scale": f"math.mod(math.floor({T} * 15) + {i * 2}, 5) < 3 ? 1 : 0"}
    frames = f"math.mod(math.floor({T} * 15), 4)"
    return g, spin, frames, 4


def slash_paint(k):
    blade = A.over(A.crescent(256, 170, 5, k * 0.31), A.crescent_bolts(256, 170, 610 + k))
    return sheet(256, 256, (blade, (0, 0)), (A.strip(256, 20, 40 + k, 3.0, 5, reach=60, glow=0.5, halo=4.0, rim=0.9), (0, 171)),
                 (A.strip(256, 20, 60 + k, 2.6, 6, reach=60, glow=0.5, halo=4.0, rim=0.9), (0, 191)), (A.bar(256, 24, 9 + k), (0, 212)))


def dome_model():
    g = Fx("geometry.truepiece.haki_dome", 1024, 256, (46, 46), (0, 4, 0))
    g.bone("root", None, (0, 0, 0))
    b = g.bone("lt_dome", "root", (0, 0, 0))
    r, seg, rows = DOME["r"], 20, (-14, 4, 24, 44, 64, 80)
    for a0, a1 in zip(rows, rows[1:]):
        e0, e1 = math.radians(a0), math.radians(a1)
        em = (e0 + e1) / 2
        h = 2 * r * math.sin((e1 - e0) / 2)
        for k in range(seg):
            yaw = 360 / seg * (k + 0.5)
            w0, w1 = 2 * r * math.cos(e0) * math.sin(math.pi / seg), 2 * r * math.cos(e1) * math.sin(math.pi / seg)
            w = max(w0, w1) * 1.01
            d = r * math.cos((e1 - e0) / 2) * math.cos(math.pi / seg)
            v0, v1 = 256 * (1 - (a1 + 14) / 94), 256 * (1 - (a0 + 14) / 94)
            tilt = math.degrees(em)
            g.plane(b, "z", (-w / 2, -h / 2, -d), (w, h), (1024 / seg * k, v0, 1024 / seg, v1 - v0), (-tilt, -yaw, 0), (0, 0, 0))
    ease = f"(1 - math.pow(1 - math.min(1, {T} / {DOME['life']}), 3.2))"
    return g, {"lt_dome": {"rotation": ["0", f"{T} * 14", "0"], "scale": f"0.3 + 0.7 * {ease}"}}, f"math.min(7, math.floor({T} * {8 / DOME['life']:.4f}))", 8


def dome_paint(k):
    w, h = 1024, 256
    u, v = A.grid(w, h)
    n = A.fbm(u * 10, v * 3 + k * 0.4, 71, 4, 10)
    fog = A.rgba(A.lerp(A.CRIMSON, A.BLACK, A.smooth(0.42, 0.62, n)), (0.12 + 0.34 * A.smooth(0.4, 0.75, n)) * (0.45 + 0.55 * v))
    img = A.over(fog, A.web(w, h, 300 + k, 8, 4.4))
    arr = np.asarray(img, float).copy()
    eat = A.fbm(u * 24, v * 7, 83, 3, 24)
    keep = 1 - k / 7
    arr[..., 3] *= (keep ** 0.75) * A.smooth(0.72 - 0.6 * keep, 0.95 - 0.6 * keep, eat + 0.2)
    return Image.fromarray(np.round(np.clip(arr, 0, 255)).astype(np.uint8), "RGBA")


def wave_model():
    g = Fx("geometry.truepiece.haki_wave", 1024, 256, (46, 12), (0, 2, 0))
    g.bone("root", None, (0, 0, 0))
    r, seg = WAVE["r"], 24
    for name, rr, h, lean in (("lt_wall", r, 36, 12), ("lt_inner", r * 0.9, 26, -10)):
        b = g.bone(name, "root", (0, 0, 0))
        w = 2 * rr * math.tan(math.pi / seg)
        for k in range(seg):
            u = 1024 / 12 * (k % 12)
            turn = -360 / seg * k
            pv = (0, 0, 0)
            holder = g.bone(f"{name}_{k}", name, pv, (0, turn, 0))
            g.plane(holder, "z", (-w / 2, -1.5, -rr), (w, h), (u, 0, 1024 / 12, 256), (lean, 0, 0), (0, 0, -rr))
    ease = f"(1 - math.pow(1 - math.min(1, {T} / {WAVE['life']}), 2.6))"
    tall = f"math.min(1, {T} * 9) * (1 - 0.55 * math.min(1, {T} / {WAVE['life']}))"
    return g, {"lt_wall": {"scale": [f"0.3 + 0.7 * {ease}", tall, f"0.3 + 0.7 * {ease}"]},
               "lt_inner": {"rotation": ["0", f"{T} * -70", "0"], "scale": [f"0.26 + 0.68 * {ease}", tall, f"0.26 + 0.68 * {ease}"]}}, \
        f"math.min(7, math.floor({T} * {8 / WAVE['life']:.4f}))", 8


def wave_paint(k):
    img = A.over(A.wisps(1024, 256, 91, k * 0.16, 12, 2.4, 0.66, 0.85, 0.6, 1.9, 0.5), A.web(1024, 256, 420 + k, 9, 4.0))
    return A.fade(img, max(0.0, 1 - (k / 7) ** 1.8))


def bolt_model():
    g = Fx("geometry.truepiece.haki_bolt", 256, 512, (14, 30), (0, 14, 0))
    g.bone("root", None, (0, 0, 0))
    w, h = BOLT["w"], BOLT["h"]
    for i, (turn, u, flip) in enumerate(((0, 0, 0), (62, 128, 0), (121, 0, 1))):
        b = g.bone(f"lt_b{i}", "root", (0, 0, 0))
        uv = (u + 128, 0, -128, 512) if flip else (u, 0, 128, 512)
        g.plane(b, "z", (-w / 2, -6, 0), (w, h), uv, (0, turn, 0), (0, 0, 0))
    out = {"root": {"rotation": ["0", f"math.floor({T} * 14) * 47", "0"]}}
    for i in range(3):
        out[f"lt_b{i}"] = {"scale": [f"0.8 + math.sin(math.floor({T} * 20) * {97 + 40 * i}) * 0.25 + (1 - math.min(1, {T} * 8)) * 0.6", "1",
                                     f"0.8 + math.sin(math.floor({T} * 20) * {97 + 40 * i}) * 0.25 + (1 - math.min(1, {T} * 8)) * 0.6"]}
    return g, out, f"math.min(7, math.floor({T} * {8 / BOLT['life']:.4f}))", 8


def bolt_paint(k):
    wide = (8.5, 7.0, 8.0, 5.5, 6.0, 4.0, 3.0, 2.0)[k]
    keep = (1, 0.85, 1, 0.75, 0.9, 0.7, 0.5, 0.25)[k]
    return A.fade(sheet(256, 512, (A.pillar_bolt(128, 512, 500 + k // 2 * 2, wide), (0, 0)), (A.pillar_bolt(128, 512, 531 + k, wide * 0.8, 9), (128, 0))), keep)


def aura_model():
    g = Fx("geometry.truepiece.haki_aura", 256, 128, (7, 7), (0, 2, 0))
    g.bone("root", None, (0, 0, 0))
    for name, r, h, seg, lean in (("lt_out", 25, 46, 12, 11), ("lt_mid", 17, 32, 10, 6)):
        g.bone(name, "root", (0, 0, 0))
        w = 2 * r * math.tan(math.pi / seg) * 1.12
        for k in range(seg):
            holder = g.bone(f"{name}_{k}", name, (0, 0, 0), (0, -360 / seg * k, 0))
            step = 256 / 8
            g.plane(holder, "z", (-w / 2, -1, -r), (w, h), (step * (k % 8), 0, step, 88), (lean, 0, 0), (0, 0, -r))
    for i in range(6):
        turn = i * 60 + 17
        g.bone(f"lt_arc{i}", "root", (0, 0, 0), (0, turn, 0))
        y, ln, tall = 6 + (i * 17) % 30, 34, 9
        g.plane(f"lt_arc{i}", "z", (-ln / 2, y, -25), (ln, tall), (0, 88 + 20 * (i % 2), 256, 20), (0, 0, (i * 53) % 90 - 45), (0, y + tall / 2, -25))
    grow = f"math.min(1, {T} * 5)"
    gone = f"math.min(1, math.max(0, ({SPAN} - {T}) * 4))"
    near = "(q.distance_from_camera < 2.4 ? 0 : 1)"
    out = {"root": {"scale": [f"(0.7 + 0.3 * {grow}) * (1.25 - 0.25 * {gone})", f"{grow} * {gone}", f"(0.7 + 0.3 * {grow}) * (1.25 - 0.25 * {gone})"]},
           "lt_out": {"rotation": ["0", f"{T} * 46", "0"], "scale": [near, f"(1 + math.sin({T} * 900) * 0.1) * {near}", near]},
           "lt_mid": {"rotation": ["0", f"{T} * -74", "0"], "scale": [near, f"(1 + math.sin({T} * 1130 + 50) * 0.12) * {near}", near]}}
    for i in range(6):
        out[f"lt_arc{i}"] = {"rotation": ["0", f"math.floor({T} * 9 + {i / 6:.2f}) * 71", "0"], "scale": f"math.mod(math.floor({T} * 18) + {i * 3}, 7) < 3 ? {near} : 0"}
    return g, out, f"math.mod(math.floor({T} * 12), 6)", 6


def aura_paint(k):
    return sheet(256, 128, (A.sunk(A.wisps(256, 88, 33, k * 0.2, 14, 2.6, 0.62, 0.5, 0.34, 2.0, 0.6), 0.16, 0.82), (0, 0)), (A.strip(256, 20, 700 + k, 3.2, 5, reach=60, halo=4.0, rim=0.9), (0, 88)),
                 (A.strip(256, 20, 720 + k, 2.8, 6, reach=60, halo=4.0, rim=0.9), (0, 108)))


def rend_model():
    g = Fx("geometry.truepiece.haki_rend", 256, 256, (9, 9), (0, 2, 0))
    rnd = random.Random(77)
    ln = REND["len"]
    g.bone("root", None, (0, 0, 0))
    g.bone("lt_floor", "root", (0, 0, 0))
    g.plane("lt_floor", "y", (-26, 0.7, -ln / 2), (52, ln), (0, 0, 96, 160))
    out = {}
    push = f"math.min(1, {T} * 9)"
    sink = f"math.max(0, {T} - {REND['life'] - 0.7}) * 22"
    k = 0
    for side in (-1, 1):
        z = -ln / 2 + 2
        while z < ln / 2 - 5:
            d = rnd.uniform(8, 14)
            w, h = rnd.uniform(9, 15), rnd.uniform(8, 17)
            x = side * rnd.uniform(8, 12)
            b = g.bone(f"slab{k}", "root", (x + side * w / 2, -3, z + d / 2))
            tilt = side * rnd.uniform(24, 48)
            yaw = rnd.uniform(-14, 14)
            g.block(b, (x if side > 0 else x - w, -7, z), (w, h, d), (96, 0, 64, 64), rnd, 2.0, (rnd.uniform(-10, 10), yaw, -tilt), (x + side * w / 2, -3, z + d / 2))
            if rnd.random() < 0.6:
                s = rnd.uniform(3, 5.5)
                xx = x + side * (w + rnd.uniform(1, 6))
                g.block(b, (xx - s / 2, -1.5, z + rnd.uniform(0, d - s)), (s, s, s), (96, 0, 64, 64), rnd, 2.0, (rnd.uniform(0, 60), rnd.uniform(0, 60), rnd.uniform(0, 60)))
            over = f"math.sin(math.min(1, {T} * {7 + rnd.uniform(-1.5, 1.5):.2f}) * 130) * 1.18"
            out[b] = {"position": ["0", f"-15 + 15 * {over} - {sink}", "0"], "rotation": ["0", "0", f"{side * 16} * (1 - {push})"]}
            z += d * rnd.uniform(0.75, 0.98)
            k += 1
    for i, (x, lean) in enumerate(((0, 0), (-4, 13), (4, -13))):
        b = g.bone(f"lt_wall{i}", "root", (x, 0, 0))
        g.plane(b, "x", (x, -1, -ln / 2 - 4), (ln + 8, 54 - 10 * abs(i > 0)), (0, 160, 256, 96), (0, 0, lean), (x, 0, 0))
        wane = f"math.max(0, 1 - {T} / {REND['life'] * 0.6:.2f})"
        out[b] = {"scale": ["1", f"math.min(1, {T} * 10) * (0.25 + 0.75 * {wane}) * (1 + math.sin({T} * {820 + 190 * i}) * 0.1) * math.min(1, math.max(0, {REND['life'] - 0.4} - {T}) * 4)", "1"]}
    out["lt_floor"] = {"scale": [f"math.min(1, {T} * 8)", "1", f"0.6 + 0.4 * math.min(1, {T} * 8)"]}
    return g, out, f"{T} < {REND['life'] - 0.7} ? math.mod(math.floor({T} * 11), 4) : math.min(6, 4 + math.floor(({T} - {REND['life'] - 0.7}) * 5))", 7


def rend_paint(k):
    keep = (1, 1, 1, 1, 0.7, 0.4, 0.15)[k]
    p = k % 4
    img = sheet(256, 256, (A.fissure(96, 160, 811, p / 4), (0, 0)), (A.wisps(256, 96, 57, p * 0.24, 10, 2.4, 0.66, 0.85, 0.55, 1.8, 0.5), (0, 160)))
    img = A.over(img, sheet(256, 256, (A.web(256, 96, 860 + p, 6, 2.2), (0, 160))))
    return sheet(256, 256, (A.fade(img, keep), (0, 0)), (A.rock(64, 64, 5), (96, 0)))


def rocks_model():
    g = Fx("geometry.truepiece.haki_rocks", 64, 64, (16, 12), (0, 3, 0))
    rnd = random.Random(19)
    g.bone("root", None, (0, 0, 0))
    out = {}
    up = f"math.min(1, {T} / {ROCKS['rise']})"
    ease = f"(1 - math.pow(1 - {up}, 2.4))"
    for i in range(18):
        a = i / 18 * 2 * math.pi * 2.39996 * 2.9
        r = 38 + 70 * (i / 17) ** 0.8
        x, z, s = math.cos(a) * r, math.sin(a) * r, rnd.uniform(4, 11) * (0.8 + 0.4 * (i % 3 == 0))
        b = g.bone(f"rock{i}", "root", (x, 0, z))
        for j in range(3 if s > 7 else 2):
            q = s * (1 - 0.18 * j)
            o = [rnd.uniform(-0.16, 0.16) * s for _ in range(3)]
            g.block(b, (x - q / 2 + o[0], -q / 2 + o[1], z - q / 2 + o[2]), (q, q * rnd.uniform(0.7, 1.0), q * rnd.uniform(0.75, 1.1)), (0, 0, 64, 64), rnd, 2.0,
                    tuple(rnd.uniform(-45, 45) for _ in range(3)))
        high, wait = rnd.uniform(18, 70), rnd.uniform(0, 0.22)
        fall = f"math.pow(math.max(0, {T} - {SPAN} - {wait * 0.5:.2f}), 2) * 260"
        out[b] = {"position": ["0", f"-9 + {high + 9:.1f} * {ease.replace(T, f'math.max(0, {T} - {wait:.2f})')} + math.sin({T} * {rnd.uniform(130, 260):.0f} + {i * 40}) * 2.4 - {fall}", "0"],
                  "rotation": [f"{T} * {rnd.uniform(-90, 90):.0f}", f"{T} * {rnd.uniform(-120, 120):.0f}", f"{T} * {rnd.uniform(-60, 60):.0f}"]}
    return g, out, None, 1


def rocks_paint(_):
    return A.rock(64, 64, 14)


def sky_model():
    g = Fx("geometry.truepiece.haki_sky", 512, 512, (92, 60), (0, -8, 0))
    rnd = random.Random(23)
    g.bone("root", None, (0, 0, 0))
    half, cell = SKY["half"], SKY["cell"]
    n = half // cell
    dens = 256 / half
    span = cell * dens

    def cloud(name, x0, x1, low, top, z0, z1):
        u, v = min(max(x0, 0) * dens, 256 - span), min(max((z0 + half) * dens, 0), 512 - span)
        w, d = min(span, (x1 - x0) * dens), min(span, (z1 - z0) * dens)
        h = min(span, (top - low) * dens)
        wall = lambda k: (u, v, k, h)
        g.cube(name, (x0, low, z0), (x1 - x0, top - low, z1 - z0),
               {"down": (u, v + d, w, -d), "up": (u, v, w, d), "north": wall(w), "south": wall(w), "east": wall(d), "west": (u, v, min(8, d), h)})

    for side, name in ((1, "half_r"), (-1, "half_l")):
        g.bone(name, "root", (0, 0, 0), None if side > 0 else (0, 180, 0))
        for i in range(n):
            for j in range(-n, n):
                x, z = i * cell, j * cell
                r = math.hypot(x + cell / 2, z + cell / 2) / half
                if r > 0.98 + rnd.uniform(-0.14, 0.04):
                    continue
                deep = (1 - r) ** 0.7
                puff = 0.5 + 0.5 * math.cos(math.atan2(z, x + 1) * 4 + math.log(r + 0.08) * 5.2)
                low = -(10 + 58 * deep * puff + rnd.uniform(0, 26) * (0.3 + deep))
                grow = rnd.uniform(0, 7)
                cloud(name, x - (grow if i else 0), x + cell + grow, low, 8 + 30 * deep + rnd.uniform(0, 14), z - grow, z + cell + grow)
        for _ in range(34):
            t, r = rnd.uniform(-1.45, 1.45), rnd.uniform(0.5, 1.06) * half
            x, z, s = math.cos(t) * r, math.sin(t) * r, rnd.uniform(26, 62)
            deep = max(0.0, 1 - r / half)
            y = -rnd.uniform(4, 22) - 40 * deep
            cloud(name, max(3.0, x - s / 2), max(3.0, x - s / 2) + s, y - s * 0.34, y + s * 0.3, z - s / 2, z + s / 2)
    settle(g.bones, 1.0)
    drop, gap = SKY["drop"] * 16, SKY["gap"]
    rays = []
    for i, x in enumerate((-0.26, 0.22)):
        rays.append(b := g.bone(f"lt_ray{i}", "root", (x * gap, 0, 0)))
        g.plane(b, "x", (x * gap, -drop - 40, -half * 0.8), (half * 1.6, drop + 40), (256, 0, 256, 256), (0, 0, (-5, 5)[i]), (x * gap, 0, 0))
    for i, z in enumerate((-430, -270, -110, 60, 250)):
        rays.append(b := g.bone(f"lt_beam{i}", "root", (0, 0, z)))
        g.plane(b, "z", (-gap * 0.62, -drop - 40, z), (gap * 1.24, drop + 40), (512, 0, -256, 256) if i % 2 else (256, 0, 256, 256), (0, (i * 7) % 11 - 5, 0), (0, 0, z))
    gather = f"math.min(1, {T} / {SKY['gather']})"
    ease = f"(1 - math.pow(1 - {gather}, 2.5))"
    part = f"math.min(1, math.max(0, {T} - {SKY['open']}) / {SKY['slide']})"
    slid = f"(1 - math.pow(1 - {part}, 3))"
    drift = f"math.max(0, {T} - {SKY['open']}) * 9"
    out = {"root": {"scale": [f"0.25 + 0.75 * {ease}", f"0.2 + 0.8 * {ease}", f"0.25 + 0.75 * {ease}"], "rotation": ["0", f"(1 - {ease}) * -70", "0"]},
           "half_r": {"position": [f"{gap / 2} * {slid} + {drift}", f"{T} * 2", "0"], "rotation": ["0", "0", f"{slid} * -7"]},
           "half_l": {"position": [f"-{gap / 2} * {slid} - {drift}", f"{T} * 2", "0"], "rotation": ["0", "0", f"{slid} * 7"]}}
    for i, b in enumerate(rays):
        out[b] = {"scale": [f"{part} > 0 ? 1 : 0" if i < 2 else slid, f"math.min(1, math.max(0, {T} - {SKY['open']}) * 6)",
                            f"{slid} * (1 - 0.35 * math.max(0, {T} - {SKY['hold']}))" if i < 2 else "1"],
                  "position": [f"math.sin({T} * {60 + 23 * i} + {i * 80}) * 9", "0", f"math.sin({T} * {40 + 17 * i} + {i * 50}) * 14"]}
    flash = f"math.mod(math.floor({T} * 11), 6) == 2 ? 1 : 0"
    dying = f"math.min(6, 3 + math.floor(({T} - {SKY['hold']}) * {4 / (SKY['life'] - SKY['hold']):.3f}))"
    return g, out, f"{T} < {SKY['open']} ? ({flash}) : ({T} < {SKY['hold']} ? 2 : {dying})", 7


def sky_paint(k):
    flash = (0, 1, 0.55, 0.4, 0.3, 0.2, 0.1)[k]
    hole = (0, 0, 0, 0.36, 0.5, 0.64, 0.8)[k]
    power = (0, 0, 1, 0.8, 0.55, 0.3, 0.12)[k]
    return sheet(512, 512, (A.storm(256, 512, 3, flash, hole, k > 1), (0, 0)), (A.shafts(256, 256, 8, power), (256, 0)))


MODELS = {
    "haki_slash": (slash_model, slash_paint, {"lit": False}),
    "haki_dome": (dome_model, dome_paint, {"lit": False}),
    "haki_wave": (wave_model, wave_paint, {"lit": False}),
    "haki_bolt": (bolt_model, bolt_paint, {"lit": False}),
    "haki_aura": (aura_model, aura_paint, {"lit": False}),
    "haki_rend": (rend_model, rend_paint, {"lit": True}),
    "haki_rocks": (rocks_model, rocks_paint, {"lit": True}),
    "haki_sky": (sky_model, sky_paint, {"lit": False}),
}

LANG = [f"entity.truepiece:{name}.name=Haki" for name in MODELS]


def controllers(name, g, frames, count, lit):
    glow = [b["name"] for b in g.bones if b["name"].startswith("lt_")]
    solid = any(b["cubes"] for b in g.bones if not b["name"].startswith("lt_"))
    out = {}
    tex = {"textures": ["Texture.f0"]}
    if frames:
        tex = {"arrays": {"textures": {"Array.frames": [f"Texture.f{k}" for k in range(count)]}}, "textures": [f"Array.frames[{frames}]"]}
    if solid:
        out[f"{RC}_{name[5:]}"] = {**tex, "geometry": "Geometry.default", "materials": [{"*": "Material.default"}], "ignore_lighting": not lit,
                                   **({"part_visibility": [{"*": True}] + [{n: False} for n in glow]} if glow else {})}
    if glow:
        out[f"{RC}_{name[5:]}_glow"] = {**tex, "geometry": "Geometry.default", "materials": [{"*": "Material.glow"}], "ignore_lighting": True,
                                        **({"part_visibility": [{"*": False}] + [{b["name"]: True} for b in g.bones if b["name"].startswith("lt_")]} if solid else {})}
    return out


def entity_files(name, count, rcs):
    wjson(RP / "entity" / f"{name}.entity.json", {"format_version": "1.10.0", "minecraft:client_entity": {"description": {
        "identifier": f"truepiece:{name}",
        "materials": {"default": "entity_alphatest", "glow": "entity_alphablend"},
        "textures": {f"f{k}": f"textures/entity/truepiece/haki/{name[5:]}_{k}" for k in range(count)},
        "geometry": {"default": f"geometry.truepiece.{name}"},
        "animations": {"move": f"animation.truepiece.{name}"},
        "scripts": {"scale": "q.property('truepiece:size')", "animate": ["move"]},
        "render_controllers": list(rcs)}}})
    prop = lambda lo, hi, d: {"type": "float", "range": [lo, hi], "default": d, "client_sync": True}
    wjson(BP / "entities" / f"{name}.json", {"format_version": ENTITY_FORMAT, "minecraft:entity": {
        "description": {"identifier": f"truepiece:{name}", "is_spawnable": False, "is_summonable": True,
                        "properties": {"truepiece:size": prop(0.25, 8.0, 1.0), "truepiece:roll": prop(-180.0, 180.0, 0.0), "truepiece:span": prop(0.0, 30.0, 2.0)}},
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


def lighter(img):
    q = np.clip(np.round(np.array(img.convert("RGBA")) / 8.0) * 8, 0, 255).astype(np.uint8)
    q[q[..., 3] == 0] = 0
    return Image.fromarray(q)


def paint(job):
    name, k = job
    lighter(MODELS[name][1](k)).save(TEX / f"{name[5:]}_{k}.png", optimize=True)
    return name


EDGE = {"arcs": 4, "h": 19.6, "w": 7.4, "segs": 4}


def edge_model():
    g = Fx("geometry.truepiece.gryphon_haki", 256, 256, (6, 6), (0, 1, 0))
    g.bone("item", None, (0, 24, 0))
    g.by["item"]["binding"] = "q.item_slot_to_bone_name(c.item_slot)"
    g.bone("sword", "item", (0, GY.Y, 0))
    n, w = EDGE["segs"], EDGE["w"]
    for i in range(EDGE["arcs"]):
        b = g.bone(f"lt_arc{i}", "sword", (0, GY.Y + GY.BASE, 0))
        for k in range(n):
            s0, s1 = -1.2 + EDGE["h"] * k / n, -1.2 + EDGE["h"] * (k + 1) / n
            sm = (s0 + s1) / 2
            z, y = GY.centre(max(0, sm)), GY.Y + GY.BASE + sm
            ln, uv = s1 - s0 + 0.12, (i * 64, 256 - 256 * (k + 1) / n, 64, 256 / n)
            turn = (-GY.lean(max(0, sm)), 0, 0)
            if i % 2:
                g.plane(b, "z", (-w / 2, y - ln / 2, z), (w, ln), uv, turn, (0, y, z))
            else:
                x = 0.42 if i else -0.42
                g.plane(b, "x", (x, y - ln / 2, z - w / 2), (w, ln), uv, turn, (x, y, z))
    beat = lambda i: f"math.mod(math.floor({T} * 14) + {i * 5}, 11) < 3 && math.sin({T} * {70 + 13 * i} + {i * 95}) > -0.35 ? 1 : 0"
    move = {f"lt_arc{i}": {"scale": beat(i), "position": [f"math.sin({T} * {900 + 170 * i}) * 0.14", "0", f"math.sin({T} * {1100 + 130 * i}) * 0.14"]} for i in range(EDGE["arcs"])}
    return g, move


def edge_files():
    g, move = edge_model()
    wjson(RP / "models" / "entity" / "gryphon_haki.geo.json", g.json(), compact=True)
    img = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
    for i in range(EDGE["arcs"]):
        img.paste(A.strip(256, 64, 1210 + i, 3.4, 7, 0.06, 62, halo=5.0, rim=1.0).rotate(90, expand=True), (i * 64, 0))
    save(img, RP / "textures" / "models" / "truepiece" / "gryphon_haki.png")
    rc = {f"{RC}_edge": {"geometry": "Geometry.haki", "materials": [{"*": "Material.haki"}], "textures": ["Texture.haki"], "ignore_lighting": True}}
    return rc, {"animation.truepiece.sword.gryphon.haki": {"loop": True, "bones": move}}


def fog():
    air = {"fog_start": 4.0, "fog_end": 72.0, "fog_color": "#2B0610", "render_distance_type": "fixed"}
    wjson(RP / "fogs" / "truepiece_haki.json", {"format_version": "1.16.100", "minecraft:fog_settings": {
        "description": {"identifier": "truepiece:fog_haki"},
        "distance": {"air": air, "weather": air}}})


def data():
    body = {"dome": {"life": round(DOME["life"] * 20), "reach": DOME["r"] / 16}, "wave": {"life": round(WAVE["life"] * 20), "reach": WAVE["r"] / 16},
            "bolt": {"life": round(BOLT["life"] * 20)}, "rend": {"life": round(REND["life"] * 20), "len": REND["len"] / 16},
            "sky": {"life": round(SKY["life"] * 20), "open": round(SKY["open"] * 20), "up": SKY["drop"]}, "slash": {"lead": -SLASH["front"] / 16, "y": SLASH["y"] / 16}}
    (BP / "scripts" / "haki_data.js").write_text(f"export const HAKI = {json.dumps(body, separators=(',', ':'))};\n")


def main(only=None):
    rcs, anims, jobs = {}, {}, []
    for name, (model, _, o) in MODELS.items():
        g, anim, frames, count = model()
        mine = controllers(name, g, frames, count, o["lit"])
        rcs.update(mine)
        anims[f"animation.truepiece.{name}"] = {"loop": True, "bones": anim}
        wjson(RP / "models" / "entity" / f"{name}.geo.json", g.json(), compact=True)
        entity_files(name, count, mine)
        if not only or name in only:
            jobs += [(name, k) for k in range(count)]
        print(name, "cubes", sum(len(b["cubes"]) for b in g.bones), "faces", sum(len(c["uv"]) for b in g.bones for c in b["cubes"]))
    for own, more in zip((rcs, anims), edge_files()):
        own.update(more)
    wjson(RP / "render_controllers" / "haki.render_controllers.json", {"format_version": "1.10.0", "render_controllers": rcs})
    wjson(RP / "animations" / "haki.animation.json", {"format_version": "1.10.0", "animations": anims}, compact=True)
    fog()
    data()
    TEX.mkdir(parents=True, exist_ok=True)
    with Pool(4) as pool:
        list(pool.imap_unordered(paint, jobs))
    print("haki effects written")


if __name__ == "__main__":
    main(set(sys.argv[1].split(",")) if len(sys.argv) > 1 else None)
