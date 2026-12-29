#!/usr/bin/env python3
import json
import math
import re
from multiprocessing import cpu_count, get_context

import numpy as np
from PIL import Image

import paint as P
import path_art as T
import film_plan as F
import path_plan as Q
from gen_effects import deep_space
from sculpt import BP, NS, RP, wjson

TEX = RP / "textures" / "particle" / NS
OUT = RP / "particles"
AGE = "(v.particle_age / v.particle_lifetime)"
OUTQ = f"(1 - math.pow(1 - {AGE}, 3))"
COL = ["variable.r", "variable.g", "variable.b"]
SIZE = "variable.size"
R1, R2, R3, R4 = (f"v.particle_random_{i}" for i in range(1, 5))


def flare():
    n = 256
    x, y = P.grid(n)
    r = np.hypot(x, y)
    star = np.exp(-(np.abs(y) / 0.016) ** 1.2) * np.exp(-(np.abs(x) / 0.42) ** 1.4) + np.exp(-(np.abs(x) / 0.012) ** 1.2) * np.exp(-(np.abs(y) / 0.30) ** 1.4)
    k = np.exp(-(r / 0.12) ** 1.6) + np.exp(-(r / 0.36) ** 1.5) * 0.55 + star * 0.85
    return P.white(np.clip(k, 0, 1) * P.step(1, 0.75, r))


def nova():
    n = 256
    x, y = P.grid(n)
    r, a = np.hypot(x, y), (np.arctan2(y, x) / P.TAU + 0.5)
    ray = P.ridge(P.fbm(a * 26, r * 0 + 0.5, 81, 2, 26, 1)) ** 3
    thin = P.ridge(P.fbm(a * 60, r * 0 + 0.5, 82, 1, 60, 1)) ** 6
    long = 0.45 + 0.5 * P.fbm(a * 18, r * 0 + 0.5, 83, 1, 18, 1)
    k = (ray * 0.9 + thin * 0.7) * np.exp(-(r / long) ** 2.2) * P.step(0.05, 0.20, r) + np.exp(-(r / 0.16) ** 2)
    return P.white(np.clip(k, 0, 1) * P.step(1, 0.8, r))


def halo():
    n = 256
    x, y = P.grid(n)
    r, a = np.hypot(x, y), (np.arctan2(y, x) / P.TAU + 0.5)
    w = P.fbm(a * 12, r * 0 + 0.5, 84, 3, 12, 1)
    k = np.exp(-((r - 0.86 + (w - 0.5) * 0.05) / (0.020 + 0.02 * w)) ** 2) + np.where(r < 0.86, np.exp(-(0.86 - r) / 0.13), 0) * (0.2 + 0.5 * w)
    return P.white(np.clip(k, 0, 1) * P.step(1, 0.93, r))


def ripple():
    n = 384
    x, y = P.grid(n)
    r, a = np.hypot(x, y), (np.arctan2(y, x) / P.TAU + 0.5)
    s = P.ridge(P.fbm(a * 48, r * 2.5, 85, 3, 48, 4)) ** 2
    w = P.fbm(a * 20, r * 4, 86, 4, 20, 8)
    k = np.exp(-((r - 0.90) / 0.028) ** 2) + np.where(r < 0.9, np.exp(-(0.9 - r) / 0.24), 0) * (0.10 + 0.75 * s) * (0.4 + w)
    return P.shrink(P.white(np.clip(k, 0, 1) * P.step(1, 0.94, r)), 1).resize((256, 256), Image.BOX)


def seal():
    n = 512
    a = P.sigil(n)
    x, y = P.grid(n)
    return P.white(P.bloom(a, (2.2, 0.8), (8, 0.8)) * P.step(1, 0.985, np.hypot(x, y)))


def warn():
    n = 256
    x, y = P.grid(n)
    r, a = np.hypot(x, y), (np.degrees(np.arctan2(y, x)) + 360) % 360
    ring = P.step(0.045, 0.030, np.abs(r - 0.90)) + P.step(0.018, 0.010, np.abs(r - 0.80)) * (np.mod(a, 15) < 9)
    tooth = (np.abs(np.mod(a + 22.5, 45) - 22.5) < 5 * (1.05 - r) / 0.30) * (r > 0.52) * (r < 0.80)
    fill = (r < 0.9) * (0.10 + 0.10 * r)
    return P.white(np.clip(P.bloom(np.clip(ring + tooth, 0, 1), (3, 0.7)) + fill, 0, 1) * P.step(1, 0.97, r))


def closing():
    n = 256
    x, y = P.grid(n)
    r = np.hypot(x, y)
    return P.white(np.clip(np.exp(-((r - 0.92) / 0.022) ** 2) + np.where(r > 0.92, 0, np.exp(-(0.92 - r) / 0.07)) * 0.5, 0, 1) * P.step(1, 0.97, r))


def crackle():
    a = P.cracks(1024, 5, 11, 0.97, 22, 4, 0.05)
    a = a.reshape(256, 4, 256, 4).mean((1, 3))
    x, y = P.grid(256)
    r = np.hypot(x, y)
    return P.white(np.clip(P.bloom(a, (1.5, 0.9), (5, 0.9), (12, 0.6)) + np.exp(-(r / 0.13) ** 2) * 0.8, 0, 1) * P.step(1, 0.93, r))


def scar():
    a = P.cracks(1024, 5, 11, 0.97, 26, 4, 0.05).reshape(256, 4, 256, 4).mean((1, 3))
    x, y = P.grid(256)
    r = np.hypot(x, y)
    n = P.fbm((x + 1) * 3, (y + 1) * 3, 88, 5, 8, 8)
    burn = np.clip((1 - r / 0.72) * 1.3 + (n - 0.5) * 1.1, 0, 1) * 0.55
    k = np.maximum(a * 0.95, burn)
    return P.rgba(np.stack([10 + 26 * n, 10 + 22 * n, 12 + 22 * n], -1), k * P.step(1, 0.94, r))


def streak():
    x, y = P.grid(128, 16)
    t = (x + 1) / 2
    return P.white(np.clip(np.exp(-(np.abs(y) / (0.22 + 0.35 * t)) ** 2) * t ** 1.5 * P.step(1, 0.93, t) * 1.4, 0, 1))


def mote():
    n = 64
    x, y = P.grid(n)
    r = np.hypot(x, y)
    star = np.exp(-np.abs(x) / 0.05) * np.exp(-np.abs(y) / 0.28) + np.exp(-np.abs(y) / 0.05) * np.exp(-np.abs(x) / 0.28)
    return P.white(np.clip(np.exp(-(r / 0.20) ** 1.5) + star * 0.6 + np.exp(-(r / 0.5) ** 2) * 0.22, 0, 1) * P.step(1, 0.8, r))


BOLTS = 6


def bolts():
    w, h = 512, 64
    out = Image.new("RGBA", (256, 32 * BOLTS))
    for i in range(BOLTS):
        rng = np.random.default_rng(90 + i)
        main = P.jag(rng, (4, h / 2), (w - 6, h / 2 + rng.uniform(-8, 8)), 0.040, 7, 1.42)
        main = [(x, min(h - 14, max(14, y))) for x, y in main]
        lines = [(main, 6.5, 2.2)]
        for _ in range(4):
            j = int(rng.uniform(0.15, 0.75) * len(main))
            b, n = rng.choice([-1, 1]) * rng.uniform(0.2, 0.55), rng.uniform(60, 150)
            sub = P.jag(rng, main[j], (min(w - 6, main[j][0] + math.cos(b) * n), main[j][1] + math.sin(b) * n), 0.07, 5, 1.4)
            lines.append(([(x, min(h - 8, max(8, y))) for x, y in sub], 3.6, 1.2))
        a = P.strokes(w, h, lines)
        x, y = P.grid(w, h)
        a = P.bloom(a, (2.5, 0.9), (7, 0.75)) * P.step(1, 0.75, np.abs(y)) * P.step(1, 0.95, np.abs(x))
        out.paste(P.shrink(P.white(a), 2), (0, 32 * i))
    return out


PUFFS = 8


def smoke():
    n = 128
    out = Image.new("RGBA", (n * 4, n * 2))
    for i, (shade, a) in enumerate(P.puffs(n, PUFFS, 7)):
        img = P.rgba(np.repeat((shade * 255)[..., None], 3, -1), a)
        out.paste(img, ((i % 4) * n, (i // 4) * n))
    return out


def blaze():
    n = 128
    out = Image.new("RGBA", (n * 4, n * 2))
    x, y = P.grid(n)
    up = (1 - y) / 2
    for i in range(8):
        t = i / 7
        f = P.fbm((x + 1) * 2.4, (y + 1) * 1.7 + t * 2.6, 95, 5, 8, 8)
        g = P.fbm((x + 1) * 5, (y + 1) * 3.4 + t * 4.4, 96, 4, 16, 16)
        body = 1 - (np.abs(x + (f - 0.5) * 0.55 * up) / (0.62 * (1 - up) ** 0.55 * np.clip(up * 6, 0, 1) ** 0.5 + 1e-3)) ** 1.6
        k = np.clip(body * 1.15 + (f - 0.5) * 1.5 + (g - 0.5) * 0.7 - t ** 1.5 * 1.25, 0, 1)
        out.paste(P.rgba(255 * (0.72 + 0.28 * np.repeat(P.step(0.2, 0.9, k)[..., None], 3, -1)), P.step(0.02, 0.45, k)), ((i % 4) * n, (i // 4) * n))
    return out


def chips(n, seed, paint):
    out = Image.new("RGBA", (n * 4, n * 2))
    k = 4
    x, y = P.grid(n * k)
    for i in range(8):
        rng = np.random.default_rng(seed + i)
        m = int(rng.integers(4, 7))
        a = (np.arange(m) + rng.uniform(-0.28, 0.28, m)) * P.TAU / m + rng.uniform(0, P.TAU)
        r = rng.uniform(0.62, 0.95, m)
        pts = np.stack([np.cos(a) * r, np.sin(a) * r], 1)
        d = np.full(x.shape, 9.0)
        for p, q in zip(pts, np.roll(pts, -1, 0)):
            e = q - p
            d = np.minimum(d, ((y - p[1]) * e[0] - (x - p[0]) * e[1]) / np.hypot(*e))
        out.paste(P.shrink(paint(x, y, d, rng), k), ((i % 4) * n, (i // 4) * n))
    return out


def rock_chip(x, y, d, rng):
    n = P.fbm((x + 1) * 3, (y + 1) * 3, int(rng.integers(999)), 4, 8, 8)
    cut = np.where((x * rng.uniform(-1, 1) + y * rng.uniform(0.3, 1) + rng.uniform(-0.2, 0.2)) > 0, 0.66, 1.0)
    return P.rgba(np.repeat((255 * np.clip(cut * (0.72 + 0.5 * n) * np.where(d < 0.09, 0.72, 1), 0, 1))[..., None], 3, -1), (d > 0) * 1.0)


def space_chip(x, y, d, rng):
    rgb = deep_space(x.shape[1], x.shape[0], int(rng.integers(999)))
    rim = P.step(0.12, 0.05, d)[..., None]
    return P.rgba(rgb * (1 - rim) + 255 * rim, (d > 0) * 1.0)


def gold_chip(x, y, d, rng):
    t = np.clip(0.5 + 0.35 * (-y + 0.4 * x) + (P.fbm((x + 1) * 3, (y + 1) * 3, int(rng.integers(999)), 3, 8, 8) - 0.5) * 0.7, 0, 1)
    rgb = P.ramp(t, [(0, (150, 88, 14)), (0.4, (232, 172, 52)), (0.7, (255, 224, 120)), (1, (255, 252, 226))])
    rim = P.step(0.12, 0.04, d)[..., None]
    return P.rgba(rgb * (1 - rim) + np.array((255, 250, 214)) * rim, (d > 0) * 1.0)


def cut():
    x, y = P.grid(512, 32)
    tip = np.clip(1 - np.abs(x) ** 2.4, 0, 1)
    d = np.abs(y) / (tip * 0.9 + 1e-3)
    ink, rim = P.step(0.34, 0.24, d), P.step(0.62, 0.42, d)
    a = np.clip(rim + np.exp(-(d / 0.9) ** 2) * 0.5, 0, 1) * (tip > 0.01)
    rgb = np.array((172, 190, 255)) * (1 - rim[..., None]) + 255 * rim[..., None]
    return P.shrink(P.rgba(rgb * (1 - ink[..., None]) + np.array((4, 4, 10)) * ink[..., None], a), 2)


def ink():
    n = 512
    out = Image.new("RGBA", (512, 256))
    x, y = P.grid(n)
    r, a = np.hypot(x, y), (np.arctan2(y, x) / P.TAU + 0.5)
    for i in range(2):
        spike = P.fbm(a * 34, r * 0 + 0.5, 101 + i, 1, 34, 1)
        fine = P.fbm(a * 90, r * 0 + 0.5, 103 + i, 1, 90, 1)
        edge = 0.24 + 0.74 * spike ** 2.6 + 0.08 * fine
        outer, inner = P.step(edge, edge - 0.02, r), P.step(edge * 0.72, edge * 0.72 - 0.02, r)
        c = inner if i == 0 else 1 - inner
        rgb = np.repeat((255 * c)[..., None], 3, -1)
        out.paste(P.shrink(P.rgba(rgb, outer), 2), (256 * i, 0))
    return out


def feather():
    w, h = 128, 256
    x, y = P.grid(w, h)
    t = (y + 1) / 2
    mid = 0.10 * np.sin(t * 3.0)
    wide = np.clip(np.sin(np.clip((t - 0.02) / 0.80, 0, 1) * math.pi) ** 0.7, 0, 1) * 0.62
    s = (x - mid) / np.maximum(wide, 1e-3)
    barb = P.fbm((t * 1.0 + np.abs(s) * -0.10) * 26, np.abs(s) * 1.5, 105, 2, 32, 4)
    a = P.step(1.0, 0.86, np.abs(s) + (barb - 0.5) * 0.55) * (wide > 0.02)
    quill = P.step(0.045, 0.02, np.abs(x - mid)) * (t > 0.04) * (t < 0.98)
    shade = 0.80 + 0.20 * barb - 0.10 * (s > 0)
    rgb = np.stack([shade * 250, shade * 253, shade * 255], -1)
    rgb = rgb * (1 - quill[..., None]) + np.array((206, 200, 176)) * quill[..., None]
    return P.shrink(P.rgba(rgb, np.clip(np.maximum(a, quill), 0, 1)), 2)


def shaft():
    x, y = P.grid(64, 256)
    n = P.tiled(64, 256, 107, 5, 2, 3)
    return P.white(np.exp(-(np.abs(x) / 0.38) ** 2) * (0.45 + 0.7 * n) * P.step(1, 0.6, np.abs(y)) * P.step(1, 0.85, np.abs(x)))


def pool():
    x, y = P.grid(128)
    r = np.hypot(x, y)
    return P.white(np.exp(-(r / 0.42) ** 1.7) * P.step(1, 0.7, r) * 0.9)


PICTURES = {"flare": flare, "nova": nova, "halo": halo, "ripple": ripple, "seal": seal, "warn": warn, "closing": closing, "crackle": crackle, "scar": scar,
            "streak": streak, "mote": mote, "bolts": bolts, "smoke": smoke, "blaze": blaze, "cut": cut, "ink": ink, "feather": feather, "shaft": shaft, "pool": pool,
            "rock": lambda: chips(32, 110, rock_chip), "space": lambda: chips(64, 130, space_chip), "gilt": lambda: chips(32, 150, gold_chip),
            **{f"oath_{w}": lambda w=w: T.column(w) for w in Q.SCROLLS}, **{f"oath_{w}": lambda k=k: T.column("gojo", k) for w, k in F.WORDS.items()}}


def paint_one(name):
    TEX.mkdir(parents=True, exist_ok=True)
    PICTURES[name]().save(TEX / f"{name}.png", optimize=True)


def bill(size, mode="rotate_xyz", tex=(1, 1), uv=None, **extra):
    size = size if isinstance(size, list) else [size, size]
    return {"minecraft:particle_appearance_billboard": {"size": size, "facing_camera_mode": mode, **extra,
            "uv": uv or {"texture_width": tex[0], "texture_height": tex[1], "uv": [0, 0], "uv_size": list(tex)}}}


def flip(w, h, cols, frames, column=False):
    if column:
        return {"texture_width": w, "texture_height": h * frames, "uv": [0, f"math.floor({R4} * {frames} * 0.999) * {h}"], "uv_size": [w, h]}
    return {"texture_width": w * cols, "texture_height": h * 2, "uv": [f"math.mod(math.floor({AGE} * {frames} * 0.999), {cols}) * {w}", f"math.floor({AGE} * {frames} * 0.999 / {cols}) * {h}"], "uv_size": [w, h]}


def pick(n):
    return {"texture_width": n * 4, "texture_height": n * 2, "uv": [f"math.floor({R3} * 3.999) * {n}", f"math.floor({R4} * 1.999) * {n}"], "uv_size": [n, n]}


def tint(alpha, k=1.0, col=None):
    return {"minecraft:particle_appearance_tinting": {"color": [f"{c} * {k}" if k != 1.0 else c for c in (col or COL)] + [alpha]}}


def burst(count):
    return {"minecraft:emitter_rate_instant": {"num_particles": count}}


def stream(rate, most, time):
    return {"minecraft:emitter_rate_steady": {"spawn_rate": rate, "max_particles": most}, "minecraft:emitter_lifetime_once": {"active_time": time}}


def life(v):
    return {"minecraft:particle_lifetime_expression": {"max_lifetime": v}}


def spin(rot, rate=0):
    return {"minecraft:particle_initial_spin": {"rotation": rot, "rotation_rate": rate}}


def point(direction=None, offset=(0, 0, 0)):
    return {"minecraft:emitter_shape_point": {"offset": list(offset), **({"direction": direction} if direction else {})}}


def disc(radius, direction="outwards", surface=False, offset=(0, 0, 0)):
    return {"minecraft:emitter_shape_disc": {"radius": radius, "plane_normal": "y", "surface_only": surface, "direction": direction, "offset": list(offset)}}


def ball(radius, direction="outwards", surface=False, offset=(0, 0, 0)):
    return {"minecraft:emitter_shape_sphere": {"radius": radius, "surface_only": surface, "direction": direction, "offset": list(offset)}}


def fly(speed, gravity=0.0, drag=0.0, turn=None):
    m = {"linear_acceleration": [0, -gravity if isinstance(gravity, (int, float)) else gravity, 0], "linear_drag_coefficient": drag}
    if turn is not None:
        m["rotation_drag_coefficient"] = turn
    return {"minecraft:particle_initial_speed": speed, "minecraft:particle_motion_dynamic": m}


def land(radius=0.08, bounce=0.25, drag=6):
    return {"minecraft:particle_motion_collision": {"collision_radius": radius, "coefficient_of_restitution": bounce, "collision_drag": drag}}


LIT = {"minecraft:particle_appearance_lighting": {}}
ALONG = {"direction": {"mode": "derive_from_velocity", "min_speed_threshold": 0.01}}
GIVEN = {"direction": {"mode": "custom", "custom_direction": ["variable.dx", "variable.dy", "variable.dz"]}}
FLAT = "emitter_transform_xz"


def fade(a, b=1.0):
    return f"math.clamp((1 - {AGE}) * {a}, 0, 1) * {b}"


def swell(a, b):
    return f"math.clamp({AGE} * {a}, 0, 1) * math.clamp((1 - {AGE}) * {b}, 0, 1)"


ADD, BLEND, ALPHA = "particles_add", "particles_blend", "particles_alpha"
PARTICLES = {
    "flare": ("flare", ADD, {**burst(1), **point(), **life("variable.life"), **bill(f"{SIZE} * (0.35 + 0.65 * math.pow(1 - {AGE}, 0.5)) * math.min(1, {AGE} * 9 + 0.35)", tex=(256, 256)),
                             **spin(f"{R1} * 20 - 10"), **tint(fade(1.6))}),
    "nova": ("nova", ADD, {**burst(3), **point(), **life(f"variable.life * (0.7 + {R1} * 0.6)"), **spin(f"{R2} * 360", f"({R3} - 0.5) * 60"),
                           **bill(f"{SIZE} * (0.5 + {R4} * 0.55) * (0.30 + 0.70 * {OUTQ})", tex=(256, 256)), **tint(fade(1.5, 0.85))}),
    "halo": ("halo", ADD, {**burst(1), **point(), **life("variable.life"), **spin(f"{R1} * 360"), **bill(f"{SIZE} * (0.08 + 0.92 * {OUTQ})", tex=(256, 256)), **tint(fade(1.4))}),
    "ripple": ("ripple", ADD, {**burst(1), **point(), **life("variable.life"), **spin(f"{R1} * 360"), **bill(f"{SIZE} * (0.06 + 0.94 * {OUTQ})", FLAT, (256, 256)), **tint(fade(1.4))}),
    "seal": ("seal", ADD, {**burst(1), **point(), **life("variable.life"), **spin("variable.spin", "variable.rate"),
                           **bill(f"{SIZE} * (1 - math.pow(1 - math.min(1, v.particle_age * 3.2), 3))", FLAT, (512, 512)),
                           **tint(f"math.min(1, v.particle_age * 5) * math.clamp((variable.life - v.particle_age) * 3, 0, 1) * (0.82 + 0.18 * math.sin(v.particle_age * 900))")}),
    "warn": ("warn", ADD, {**burst(1), **point(), **life("variable.life"), **spin(f"{R1} * 360", 70), **bill(f"{SIZE} * math.min(1, 0.6 + v.particle_age * 4)", FLAT, (256, 256)),
                           **tint(f"math.min(1, v.particle_age * 8) * math.clamp((variable.life - v.particle_age) * 12, 0, 1) * (0.65 + 0.35 * math.sin(v.particle_age * (700 + 900 * {AGE})))")}),
    "closing": ("closing", ADD, {**burst(1), **point(), **life("variable.life"), **bill(f"{SIZE} * (1.9 - 0.9 * {AGE})", FLAT, (256, 256)), **tint(f"math.min(1, {AGE} * 1.6)")}),
    "crackle": ("crackle", ADD, {**burst(1), **point(), **life("variable.life"), **spin("variable.spin"), **bill(f"{SIZE} * math.min(1, 0.45 + v.particle_age * 7)", FLAT, (256, 256)),
                                 **tint(fade(1.3))}),
    "scar": ("scar", BLEND, {**burst(1), **point(), **life("variable.life"), **spin("variable.spin"), **bill(f"{SIZE} * math.min(1, 0.45 + v.particle_age * 7)", FLAT, (256, 256)),
                             "minecraft:particle_appearance_tinting": {"color": [1, 1, 1, fade(3)]}}),
    "pool": ("pool", ADD, {**burst(1), **point(), **life("variable.life"), **bill(f"{SIZE} * (0.6 + 0.4 * {OUTQ})", FLAT, (128, 128)), **tint(f"math.min(1, {AGE} * 6) * {fade(1.4, 0.8)}")}),
    "gather": ("streak", ADD, {**stream("variable.count / variable.time", 80, "variable.time"), **ball(f"{SIZE} * (0.75 + {R1} * 0.35)", "inwards", True), **life(f"0.28 + {R2} * 0.22"),
                               **fly(f"{SIZE} * 2.5"), **bill([f"{SIZE} * 0.13 * (0.5 + {R3})", f"0.022 * {SIZE} * (0.4 + {R4} * 0.8)"], "lookat_direction", (128, 16), **ALONG),
                               **tint(swell(4, 5))}),
    "swirl": ("streak", ADD, {**stream("variable.count / variable.time", 80, "variable.time"), **point(), **life(f"0.45 + {R2} * 0.35"),
                              "minecraft:particle_motion_parametric": {"relative_position": [
                                  f"math.cos({R1} * 360 + {AGE} * 230) * {SIZE} * (1.05 - {AGE} * 0.75) * (0.6 + {R3} * 0.5)", f"{R4} * variable.height * 0.35 + {AGE} * variable.height * 0.65",
                                  f"math.sin({R1} * 360 + {AGE} * 230) * {SIZE} * (1.05 - {AGE} * 0.75) * (0.6 + {R3} * 0.5)"]},
                              **bill([f"{SIZE} * 0.15 * (0.5 + {R3})", f"0.024 * {SIZE}"], "lookat_direction", (128, 16), direction={"mode": "custom", "custom_direction": [
                                  f"math.sin({R1} * 360 + {AGE} * 230) * -1", "0.35", f"math.cos({R1} * 360 + {AGE} * 230)"]}), **tint(swell(4, 3))}),
    "spark": ("streak", ADD, {**burst("variable.count"), **ball("0.2"), **life(f"0.35 + {R1} * 0.55"), **fly(f"variable.speed * (0.35 + {R2} * 0.85)", 11, 1.4),
                              **bill([f"{SIZE} * (0.4 + {R3} * 0.8)", f"{SIZE} * 0.10"], "lookat_direction", (128, 16), **ALONG), **tint(fade(1.8)), **land(0.05, 0.35, 3)}),
    "lance": ("streak", ADD, {**burst("variable.count"), **point([f"variable.dx + ({R1} - 0.5) * variable.spread", f"variable.dy + ({R2} - 0.5) * variable.spread", f"variable.dz + ({R3} - 0.5) * variable.spread"]),
                              **life(f"0.18 + {R4} * 0.30"), **fly(f"variable.speed * (0.45 + {R2} * 0.75)", 0, 2.2),
                              **bill([f"{SIZE} * (0.5 + {R1})", f"{SIZE} * 0.07"], "lookat_direction", (128, 16), **ALONG), **tint(fade(2))}),
    "mote": ("mote", ADD, {**stream("variable.count / variable.time", 90, "variable.time"), **disc(SIZE, [f"({R1} - 0.5) * 0.4", 1, f"({R2} - 0.5) * 0.4"]), **life(f"0.9 + {R1} * 1.3"),
                           **fly(f"variable.speed * (0.4 + {R3} * 0.8)", -0.6, 0.5), **bill(f"(0.10 + {R4} * 0.20) * (1 - {AGE} * 0.6)", tex=(64, 64)), **spin(f"{R2} * 90", 60),
                           **tint(f"{swell(6, 2)} * (0.6 + 0.4 * math.sin(v.particle_age * 900 + {R1} * 360))")}),
    "bolt": ("bolts", ADD, {**stream("variable.count / variable.time", 60, "variable.time"), **ball(f"{SIZE} * 0.30", "outwards", True), **life(f"0.07 + {R1} * 0.11"), **fly("0.05"),
                            **bill([f"{SIZE} * (0.34 + {R2} * 0.42)", f"{SIZE} * 0.12"], "lookat_direction", uv=flip(256, 32, 1, BOLTS, True), **ALONG), **tint(f"0.65 + 0.35 * {R3}")}),
    "strike": ("bolts", ADD, {**burst(3), **point(), **life(f"0.08 + {R1} * 0.16"), **bill(["variable.len * 0.5", f"{SIZE} * (0.6 + {R2} * 0.6)"], "lookat_direction", uv=flip(256, 32, 1, BOLTS, True), **GIVEN),
                              **tint(f"0.6 + 0.4 * {R3}")}),
    "dust": ("smoke", BLEND, {**burst("variable.count"), **disc(f"{SIZE} * 0.22", "outwards", True, (0, 0.35, 0)), **life(f"0.7 + {R1} * 0.8"), **fly(f"{SIZE} * (1.5 + {R2} * 1.5)", -0.5, 2.6),
                              **bill(f"{SIZE} * (0.13 + {R3} * 0.11) * (0.55 + 0.75 * {OUTQ})", uv=flip(128, 128, 4, PUFFS)), **spin(f"{R4} * 360", f"({R1} - 0.5) * 70"),
                              **tint(fade(2.2, 0.92)), **LIT}),
    "plume": ("smoke", BLEND, {**burst("variable.count"), **ball(f"{SIZE} * 0.24", [f"({R1} - 0.5) * 1.5", f"0.35 + {R2}", f"({R3} - 0.5) * 1.5"], False, (0, 0.4, 0)), **life(f"0.9 + {R1} * 1.0"),
                               **fly(f"{SIZE} * (0.7 + {R4} * 1.3)", -0.3, 2.1), **bill(f"{SIZE} * (0.20 + {R3} * 0.16) * (0.5 + 0.8 * {OUTQ})", uv=flip(128, 128, 4, PUFFS)),
                               **spin(f"{R2} * 360", f"({R4} - 0.5) * 50"), **tint(fade(2.0, 0.90)), **LIT}),
    "haze": ("smoke", BLEND, {**burst("variable.count"), **disc(f"{SIZE} * 0.8", "outwards", False, (0, 0.7, 0)), **life(f"2.0 + {R1} * 1.6"), **fly(f"0.3 + {R2} * 0.6", -0.05, 0.3),
                              **bill(f"{SIZE} * (0.22 + {R3} * 0.14) * (0.8 + 0.5 * {AGE})", uv={"texture_width": 512, "texture_height": 256, "uv": [f"128 + math.floor({R4} * 1.99) * 128", 0], "uv_size": [128, 128]}),
                              **spin(f"{R4} * 360", f"({R1} - 0.5) * 16"), **tint(f"{swell(5, 1.4)} * 0.34"), **LIT}),
    "blaze": ("blaze", ADD, {**burst("variable.count"), **ball(f"{SIZE} * 0.22", [f"variable.dx + ({R1} - 0.5) * 0.7", f"variable.dy + ({R2} - 0.5) * 0.7", f"variable.dz + ({R3} - 0.5) * 0.7"]),
                             **life(f"0.25 + {R1} * 0.35"), **fly(f"variable.speed * (0.3 + {R4} * 0.7)", -2, 1.5), **bill(f"{SIZE} * (0.30 + {R3} * 0.30) * (0.6 + 0.6 * {AGE})", uv=flip(128, 128, 4, 8)),
                             **spin(f"({R4} - 0.5) * 60"), **tint(fade(2.5, 0.9))}),
    "grit": ("rock", ALPHA, {**burst("variable.count"), **ball(f"{SIZE} * 0.12", [f"({R1} - 0.5) * 1.8", f"0.55 + {R2} * 0.9", f"({R3} - 0.5) * 1.8"], False, (0, 0.3, 0)), **life(f"1.1 + {R1} * 1.2"),
                             **fly(f"variable.speed * (0.4 + {R4} * 0.8)", 19, 0.15, 0.4), **bill(f"(0.06 + {R3} * 0.16) * math.clamp((1 - {AGE}) * 5, 0, 1)", uv=pick(32)),
                             **spin(f"{R2} * 360", f"({R1} - 0.5) * 900"), **tint("1", 1.0), **LIT, **land(0.08, 0.3, 7)}),
    "shard": ("space", ALPHA, {**burst("variable.count"), **ball(f"{SIZE} * 0.5"), **life(f"0.6 + {R1} * 0.9"), **fly(f"variable.speed * (0.25 + {R2})", 3.5, 1.6, 0.3),
                               **bill([f"(0.12 + {R3} * 0.42) * math.clamp((1 - {AGE}) * 3, 0, 1)", f"(0.12 + {R3} * 0.42) * math.clamp((1 - {AGE}) * 3, 0, 1) * (0.25 + 0.75 * math.abs(math.cos(v.particle_age * 420 + {R4} * 360)))"], uv=pick(64)),
                               **spin(f"{R2} * 360", f"({R1} - 0.5) * 420")}),
    "gilt": ("gilt", ALPHA, {**burst("variable.count"), **ball(f"{SIZE}"), **life(f"1.3 + {R1} * 1.5"), **fly(f"variable.speed * (0.2 + {R2})", 5.5, 0.9, 0.2),
                             **bill([f"(0.10 + {R3} * 0.30) * math.clamp((1 - {AGE}) * 4, 0, 1)", f"(0.10 + {R3} * 0.30) * math.clamp((1 - {AGE}) * 4, 0, 1) * (0.15 + 0.85 * math.abs(math.cos(v.particle_age * 560 + {R4} * 360)))"], uv=pick(32)),
                             **spin(f"{R2} * 360", f"({R1} - 0.5) * 500")}),
    "cut": ("cut", BLEND, {**stream("variable.count / variable.time", 40, "variable.time"), **ball(f"{SIZE} * 0.45"), **life(f"0.10 + {R1} * 0.16"),
                           **bill([f"{SIZE} * (0.5 + {R2} * 0.8) * math.min(1, {AGE} * 5)", f"0.10 * (1 - {AGE})"], "lookat_direction", (256, 16), direction={"mode": "custom", "custom_direction": [
                               f"math.cos({R3} * 360)", f"({R4} - 0.5) * 0.8", f"math.sin({R3} * 360)"]}), "minecraft:particle_appearance_tinting": {"color": [1, 1, 1, fade(3)]}}),
    "ink": ("ink", BLEND, {**burst(1), **point(), **life("0.13"), **spin(f"{R1} * 360"), **bill(f"{SIZE} * (0.8 + 0.3 * {AGE})", uv={"texture_width": 512, "texture_height": 256, "uv": [f"{AGE} < 0.5 ? 0 : 256", 0], "uv_size": [256, 256]}),
                           "minecraft:particle_appearance_tinting": {"color": [1, 1, 1, 0.94]}}),
    "feather": ("feather", BLEND, {**burst("variable.count"), **ball(f"{SIZE}", "outwards", False), **life(f"2.2 + {R1} * 1.8"), **fly(f"variable.speed * {R2}", 1.1, 1.3, 0.6),
                                   **bill([f"(0.10 + {R3} * 0.12)", f"(0.20 + {R3} * 0.24)"], tex=(64, 128)), **spin(f"{R2} * 360", f"({R4} - 0.5) * 320"),
                                   "minecraft:particle_appearance_tinting": {"color": [1, 1, 1, swell(8, 3)]}}),
    "wind": ("streak", ADD, {**burst("variable.count"), **disc(f"{SIZE}", [0, 1, 0], True), **life(f"0.22 + {R1} * 0.30"), **fly(f"variable.speed * (0.5 + {R2} * 0.8)", 0, 0.6),
                             **bill([f"0.7 + {R3} * 1.6", "0.05"], "lookat_direction", (128, 16), **ALONG), **tint(swell(5, 2.5))}),
    "shaft": ("shaft", ADD, {**stream("variable.count / variable.time", 40, "variable.time"), **disc(f"{SIZE}", [0, 1, 0]), **life(f"0.7 + {R1} * 0.9"),
                             **bill([f"0.35 + {R2} * 0.9", "variable.height * 0.5"], "rotate_y", (64, 256)), **tint(f"{swell(3, 2)} * (0.14 + {R3} * 0.22)")}),
}


WRITING = "math.clamp(v.particle_age * 2.4, 0.02, 1)"


def oath(which, kanji=None):
    w, h = Q.SCROLL[0], Q.SCROLL[1] * len(kanji or Q.SCROLLS[which][0])
    return (f"oath_{which}", BLEND, {**burst(1), **point(), **life("variable.life"),
            "minecraft:particle_motion_parametric": {"relative_position": [0, f"{SIZE} * (1 - {WRITING}) + v.particle_age * 0.05", 0]},
            **bill([f"{SIZE} * {w / h:.4f}", f"{SIZE} * {WRITING}"], uv={"texture_width": w, "texture_height": h, "uv": [0, 0], "uv_size": [w, f"{h} * {WRITING}"]}),
            "minecraft:particle_appearance_tinting": {"color": [1, 1, 1, "math.clamp((variable.life - v.particle_age) * 2.2, 0, 1)"]}})


PARTICLES.update({f"oath_{w}": oath(w) for w in Q.SCROLLS})
PARTICLES.update({f"oath_{w}": oath(w, k) for w, k in F.WORDS.items()})
PARTICLES["gloom"] = ("bolts", BLEND, {**PARTICLES["bolt"][2], **bill([f"{SIZE} * (0.34 + {R2} * 0.42)", f"{SIZE} * 0.15"], "lookat_direction", uv=flip(256, 32, 1, BOLTS, True), **ALONG)})


def write(pid, texture, material, comps):
    base = {"minecraft:emitter_lifetime_once": {"active_time": 0.05}}
    base.update(comps)
    wjson(OUT / f"{pid}.particle.json", {"format_version": "1.10.0", "particle_effect": {
        "description": {"identifier": f"{NS}:{pid}", "basic_render_parameters": {"material": material, "texture": f"textures/particle/{NS}/{texture}"}}, "components": base}})


def reads(pid):
    text = (OUT / f"{pid}.particle.json").read_text()
    return sorted(set(re.findall(r"\bvariable\.([a-z_0-9]+)", text)))


FOGS = {
    "sever": {"air": ("#14152C", 8.0, 54.0), "weather": ("#14152C", 8.0, 54.0)},
    "sorcerer": {"air": ("#0B1E4E", 3.0, 44.0), "weather": ("#0B1E4E", 3.0, 44.0)},
    "curse": {"air": ("#3E0407", 3.0, 44.0), "weather": ("#3E0407", 3.0, 44.0)},
    "gojo": {"air": ("#0D0A3E", 3.0, 44.0), "weather": ("#0D0A3E", 3.0, 44.0)},
    "void": {"air": ("#02030E", 240.0, 320.0), "weather": ("#02030E", 240.0, 320.0)},
    "judgement": {"air": ("#6B4A12", 4.0, 74.0), "weather": ("#4A3410", 4.0, 74.0)},
}


def fogs():
    for name, spec in FOGS.items():
        wjson(RP / "fogs" / f"{name}.json", {"format_version": "1.16.100", "minecraft:fog_settings": {"description": {"identifier": f"{NS}:fog_{name}"}, "distance": {
            k: {"fog_start": a, "fog_end": b, "fog_color": c, "render_distance_type": "fixed"} for k, (c, a, b) in spec.items()}}})


def main():
    with get_context("fork").Pool(min(4, cpu_count())) as pool:
        pool.map(paint_one, list(PICTURES), chunksize=1)
    for pid, (texture, material, comps) in PARTICLES.items():
        write(pid, texture, material, comps)
    fogs()
    data = {"READS": {p: reads(p) for p in PARTICLES}}
    path = BP / "scripts" / "vfx_data.js"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(f"export const {k} = {json.dumps(v, separators=(',', ':'))};\n" for k, v in data.items()))
    print(f"{len(PARTICLES)} particles, {len(PICTURES)} textures, {len(FOGS)} fogs")


if __name__ == "__main__":
    main()
