#!/usr/bin/env python3
import argparse
import json
import math
from multiprocessing import cpu_count, get_context

import numpy as np
from PIL import Image

import film_art as A
import film_plan as F
import paint as P
from effects_entity import T, client, controller, fx
from planes import Planes, Sheet, model, picture
from sculpt import BP, NS, RP, wjson

B = 16.0
VIEW = (150, 150)
EYE_W, EYE_H = 26.0, 14.22
IRIS_R = 5.6
SIDES = 14
WALLS = (("near", 9.0, 0.62), ("far", 13.0, 0.40))
REACH = 48.0
TILE = 16.0
RINGS, STREAKS = 9, 12
LOOP = 54.0
FLOCK, EACH = 7, 8
FLOOR = 2.6
PANE = (3.5, 2.275)
SHEETS = {
    "film_eye": Sheet(2048, 2048).spot("iris", 1024, 1024).spot("veil", 768, 768).spot("glint", 256, 256).spot("upper", 1024, 560).spot("lower", 1024, 560).spot("white", 768, 420).spot("deep", 384, 384).spot("ink", 16, 16),
    "film_tunnel": Sheet(768, 512).spot("near", 256, 256).spot("far", 256, 256).spot("gate", 256, 256).spot("cold", 32, 192).spot("warm", 32, 192).spot("white", 32, 192).spot("ink", 16, 16),
    "film_panes": Sheet(A.PANE[0] * 4, A.PANE[1] * 4),
}
for i in range(16):
    SHEETS["film_panes"].spot(f"p{i}", *A.PANE)
INK = Image.new("RGBA", (16, 16), (1, 1, 5, 255))
JOBS = {
    "film_eye": {"iris": (A.iris, 1024), "veil": (A.veil, 768), "white": (A.sclera, 768, 420), "upper": (A.lid, 1024, 560, True), "lower": (A.lid, 1024, 560, False), "glint": (A.glint, 256), "deep": (A.depths, 384)},
    "film_tunnel": {"near": (A.wall, 256, 256, 701, A.GLASS, 1.0), "far": (A.wall, 256, 256, 733, A.VIOLET, 1.1), "gate": (A.gate, 256), "cold": (A.dash, 32, 192, A.GLASS), "warm": (A.dash, 32, 192, A.VIOLET),
                    "white": (A.dash, 32, 192, [(0, (150, 190, 255)), (1, A.WHITE)])},
    "film_panes": {f"p{i}": (A.pane, i) for i in range(16)},
}


def run(job):
    f, *args = job
    return f(*args)


def paint():
    flat = [(name, key, job) for name, jobs in JOBS.items() for key, job in jobs.items()]
    with get_context("fork").Pool(min(4, cpu_count())) as pool:
        done = pool.map(run, [j for *_, j in flat], chunksize=1)
    for name in JOBS:
        images = {key: img for (n, key, _), img in zip(flat, done) if n == name}
        if "ink" in SHEETS[name].spots:
            images["ink"] = INK
        img = SHEETS[name].paint(images)
        picture(name, img)
        if name == "film_panes":
            low = np.asarray(P.shrink(img, 2), float)
            low[..., :3] *= np.array((0.42, 0.52, 0.80))
            low[..., 3] *= 0.42
            picture("film_panes_low", Image.fromarray(low.astype(np.uint8), "RGBA"))


def black(g, lo, hi):
    g.bone("black", "root")
    lo, hi = [v * B for v in lo], [v * B for v in hi]
    x, y, z = [b - a for a, b in zip(lo, hi)]
    g.box("black", lo, (x, y, 0), {"south": "ink"})
    g.box("black", (lo[0], lo[1], hi[2]), (x, y, 0), {"north": "ink"})
    g.box("black", lo, (0, y, z), {"east": "ink"})
    g.box("black", (hi[0], lo[1], lo[2]), (0, y, z), {"west": "ink"})
    g.box("black", lo, (x, 0, z), {"up": "ink"})
    g.box("black", (lo[0], hi[1], lo[2]), (x, 0, z), {"down": "ink"})


def eye():
    g = Planes(f"geometry.{NS}.film_eye", SHEETS["film_eye"], VIEW, (0, 0, 0))
    g.bone("root")
    black(g, (-19, -16, -18), (19, 16, 16))
    w, h = EYE_W * B, EYE_H * B
    g.bone("white", "root")
    g.sheet_z("white", -w / 2, -h / 2, 0, w, h, "white", faces=("south",))
    g.bone("iris", "root", (0, 0, 0.35 * B))
    r = IRIS_R * B
    g.sheet_z("iris", -r, -r, 0.35 * B, 2 * r, 2 * r, "iris", faces=("south",))
    return g


def veil():
    g = Planes(f"geometry.{NS}.film_veil", SHEETS["film_eye"], VIEW, (0, 0, 0))
    g.bone("root")
    for name, z, r, spec in (("deep0", -16.0, 11.0, "deep"), ("deep1", -7.0, 4.6, "deep"), ("veil0", 0.9, 5.7, "veil"), ("veil1", 1.4, 6.0, "veil"), ("glint", 2.0, 4.6, "glint")):
        g.bone(name, "root", (0, 0, z * B))
        g.sheet_z(name, -r * B, -r * B, z * B, 2 * r * B, 2 * r * B, spec, faces=("south",))
    w, h = EYE_W * B, EYE_H * B
    for name, flip in (("upper", 1), ("lower", -1)):
        g.bone(name, "root")
        g.sheet_z(name, -w / 2, -h / 2, 2.6 * B, w, h, name, faces=("south",))
        g.sheet_z(name, -18.5 * B, h / 2 if flip > 0 else -h / 2 - 12 * B, 2.6 * B, 37 * B, 12 * B, "ink", faces=("south",))
        for side in (-1, 1):
            g.sheet_z(name, side * w / 2 - (0 if side > 0 else 5.5 * B), -h / 2 if flip < 0 else 0, 2.6 * B, 5.5 * B, h / 2, "ink", faces=("south",))
    return g


def tunnel():
    g = Planes(f"geometry.{NS}.film_tunnel", SHEETS["film_tunnel"], VIEW, (0, 0, 0))
    g.bone("root")
    for name, r, _ in WALLS[::-1]:
        g.bone(name, "root")
        g.bone(f"{name}_run", name)
        wide = 2 * r * math.tan(math.pi / SIDES)
        for i in range(SIDES):
            for k in range(int(REACH / TILE) + 1):
                z = (-REACH + k * TILE) * B
                u = (i % 4) / 4
                g.box(f"{name}_run", (-wide / 2 * B, r * B, z), (wide * B, 0, TILE * B), {"down": (name, (u, 0, u + 0.25, 1))}, (0, 0, i * 360 / SIDES), (0, 0, 0))
    g.bone("gate", "root", (0, 0, -REACH * B))
    g.sheet_z("gate", -9 * B, -9 * B, -REACH * B, 18 * B, 18 * B, "gate", faces=("south",))
    rng = np.random.default_rng(77)
    for i in range(RINGS):
        g.bone(f"r{i}", "root")
        for k in range(STREAKS):
            a = 360 * (k + rng.uniform(-0.4, 0.4)) / STREAKS
            r, wide, long = rng.uniform(2.2, 8.0), rng.uniform(0.10, 0.26), rng.uniform(2.0, 4.6)
            tone = rng.choice(["cold", "cold", "warm", "white"])
            g.box(f"r{i}", (-wide / 2 * B, r * B, rng.uniform(-3, 3) * B), (wide * B, 0, long * B), {"down": str(tone)}, (0, 0, a), (0, 0, 0))
    return g


def shaft():
    g = Planes(f"geometry.{NS}.film_black", SHEETS["film_tunnel"], VIEW, (0, 0, 0))
    g.bone("root")
    black(g, (-15, -15, -52), (15, 15, 9))
    return g


def panes(low=False):
    k = 2 if low else 1
    sheet = SHEETS["film_panes"]
    if low:
        sheet = Sheet(A.PANE[0] * 2, A.PANE[1] * 2)
        for i in range(16):
            sheet.spot(f"p{i}", A.PANE[0] // k, A.PANE[1] // k)
    g = Planes(f"geometry.{NS}.film_panes{'_low' if low else ''}", sheet, VIEW, (0, 0, 0))
    g.bone("root")
    rng = np.random.default_rng(2027)
    order = [int(v) for v in np.concatenate([rng.permutation(16) for _ in range(5)])]
    for i in range(FLOCK):
        g.bone(f"f{i}", "root")
        for j in range(EACH):
            a = math.radians(-14 + 208 * (j + rng.uniform(0.15, 0.85)) / EACH)
            r = rng.uniform(3.6, 8.6)
            s = rng.uniform(0.72, 1.25) * (1 + (r - 3.6) * 0.06)
            x, y, z = math.cos(a) * r, max(math.sin(a) * r, -1.0) + 0.5, rng.uniform(-3.4, 3.4)
            w, h = PANE[0] * s, PANE[1] * s
            y = max(y, h / 2 - FLOOR + 0.25)
            rot = [rng.uniform(-9, 9) + math.sin(a) * 14, -math.cos(a) * rng.uniform(16, 38), rng.uniform(-9, 9)]
            pic = order.pop()
            if low:
                y, rot = -2 * FLOOR - y, [-rot[0], rot[1], -rot[2]]
            at = (x * B, y * B, z * B)
            g.box(f"f{i}", (at[0] - w * B / 2, at[1] - h * B / 2, at[2]), (w * B, h * B, 0), {"south": (f"p{pic}", (0, 1, 1, 0)) if low else f"p{pic}"}, rot, at)
    return g


SPEED = f"({T} * 7 + math.pow({T}, 3) * 1.9)"
WIND = f"({T} * 8 + math.pow({T}, 3) * 0.95)"


def loop(run, i, n, long, back):
    return f"({back} - {long} + math.mod({run} + {long * i / n:.3f}, {long}))"


def animations():
    eased = lambda t, a, b: f"math.clamp(({t} - {a}) / {b}, 0, 1)"
    late = 0.25
    lift = f"(1 - math.pow(1 - {eased(T, late, 0.62)}, 3))"
    shut = f"(1 - {lift})"
    blink = f"math.sin({eased(T, 1.05, 0.22)} * 180) * 0.16"
    close = f"({shut} + {blink})"
    wide = f"math.pow({eased(T, 1.3, 1.1)}, 3)"
    iris = f"1 + 0.16 * math.pow(1 - {eased(T, late, 1.0)}, 2) + math.sin({T} * 1300) * 0.004 + {wide} * 0.5"
    out = {
        "film_eye.open": {"loop": True, "bones": {
            "upper": {"position": [0, f"{close} * {-0.47 * EYE_H * B:.2f}", 0]},
            "lower": {"position": [0, f"{close} * {0.36 * EYE_H * B:.2f}", 0]},
            "iris": {"scale": [iris, iris, 1]},
            "deep0": {"rotation": [0, 0, f"{T} * 6"]}, "deep1": {"rotation": [0, 0, f"{T} * -11"]},
            "glint": {"scale": [f"1 + {wide} * 2", f"1 + {wide} * 2", 1]}}},
        "film_veil.turn": {"loop": True, "bones": {
            "veil0": {"rotation": [0, 0, f"{T} * 14"], "scale": [f"{iris} + math.sin({T} * 500) * 0.012"] * 2 + [1]},
            "veil1": {"rotation": [0, 0, f"{T} * -9"], "scale": [f"{iris} + 0.05 + {wide}"] * 2 + [1]}}},
        "film_tunnel.run": {"loop": True, "bones": {
            **{f"r{i}": {"position": [0, 0, f"{loop(SPEED, i, RINGS, REACH + 6, 6)} * 16"], "rotation": [0, 0, f"{T} * {(-1) ** i * (3 + i)}"], "scale": [1, 1, f"1 + math.min(5.5, {T} * {T} * 0.26)"]} for i in range(RINGS)},
            **{f"{n}_run": {"position": [0, 0, f"math.mod({SPEED} * {k}, {TILE}) * 16"]} for n, _, k in WALLS},
            "near": {"rotation": [0, 0, f"{T} * 7 + {T} * {T} * 2"]}, "far": {"rotation": [0, 0, f"{T} * -5 - {T} * {T} * 1.4"]},
            "gate": {"scale": [f"0.12 + math.pow({T} / 4.7, 4) * 1.45 + math.sin({T} * 700) * 0.01"] * 2 + [1]}}},
        "film_panes.run": {"loop": True, "bones": {
            f"f{i}": {"position": [0, 0, f"{loop(WIND, i, FLOCK, LOOP, 8)} * 16"], "rotation": [0, 0, f"math.sin({T} * 40 + {i * 53}) * 2.5"],
                      "scale": f"math.clamp(math.mod({WIND} + {LOOP * i / FLOCK:.3f}, {LOOP}) / 7, 0, 1) * math.min(1, {T} * 3)"} for i in range(FLOCK)}},
    }
    low = {f"f{i}": {k: v for k, v in out["film_panes.run"]["bones"][f"f{i}"].items() if k != "rotation"} for i in range(FLOCK)}
    out["film_panes.low"] = {"loop": True, "bones": low}
    return out


HALF = ("film_tunnel",)
CLOSE = {"film_eye": 15, "film_tunnel": 6}
ENTITIES = {
    "film_eye": ({"default": "film_eye", "veil": "film_veil"}, {"eye": "film_eye"}, {"open": "film_eye.open"},
                 {"film_eye": ("default", "solid", "eye"), "film_veil": ("veil", "glow", "eye")}),
    "film_tunnel": ({"default": "film_black", "tunnel": "film_tunnel"}, {"set": "film_tunnel"}, {"run": "film_tunnel.run"},
                    {"film_black": ("default", "solid", "set"), "film_tunnel": ("tunnel", "glow", "set")}),
    "film_panes": ({"default": "film_panes", "low": "film_panes_low"}, {"set": "film_panes", "deep": "film_panes_low"}, {"run": "film_panes.run"},
                   {"film_panes_low": ("low", "glow", "deep"), "film_panes": ("default", "glow", "set")}),
}


def entities():
    rcs = {}
    anims = animations()
    anims["film_eye.open"]["bones"].update(anims.pop("film_veil.turn")["bones"])
    anims.pop("film_panes.low")
    for name, (geo, tex, play, draws) in ENTITIES.items():
        for rc, (shape, material, pic) in draws.items():
            rcs.update(controller(rc, shape, material, [pic], None, True))
        ce = client(name, geo, tex, play, list(draws))
        d = ce["minecraft:client_entity"]["description"]
        d["scripts"].pop("scale")
        if name in HALF:
            d["scripts"]["scale"] = "0.5"
        if name in CLOSE:
            d["render_controllers"] = [{c: f"q.distance_from_camera < {CLOSE[name]}"} for c in d["render_controllers"]]
        wjson(RP / "entity" / "fx" / f"{name}.entity.json", ce)
        wjson(BP / "entities" / "fx" / f"{name}.json", fx(name, [], 12))
    wjson(RP / "render_controllers" / "film.render_controllers.json", {"format_version": "1.10.0", "render_controllers": rcs})
    wjson(RP / "animations" / "film.animation.json", {"format_version": "1.8.0", "animations": {f"animation.{NS}.{k}": v for k, v in anims.items()}})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="paint,models,entity,data")
    only = ap.parse_args().only.split(",")
    if "paint" in only:
        paint()
    if "models" in only:
        for name, g in (("film_eye", eye()), ("film_veil", veil()), ("film_black", shaft()), ("film_tunnel", tunnel()), ("film_panes", panes()), ("film_panes_low", panes(True))):
            model(name, g)
    if "entity" in only:
        entities()
    if "data" in only:
        (BP / "scripts" / "film_data.js").write_text("".join(f"export const {k} = {json.dumps(v, separators=(',', ':'))};\n" for k, v in F.data().items()))


if __name__ == "__main__":
    main()
