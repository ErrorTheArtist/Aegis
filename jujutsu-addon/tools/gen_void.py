#!/usr/bin/env python3
import argparse
import math
from multiprocessing import cpu_count, get_context

import numpy as np
from PIL import Image

import paint as P
import void_art as A
from effects_entity import T, TONE, YAW, client, controller, fx
from planes import Planes, Sheet, model, picture, tiles
from sculpt import BP, NS, RP, rot_matrix, wjson

GROW = 19.2
SKY_R = 40.0
ROUND, HIGH = 24, 8
FINE, ROUGH = (128, 96), (64, 48)
FAR = 24.0
CORE = 4.02
EYES = 1.62
PLATES = (47.0, 12.0, 3.0)
RINGS = (("outer", 2.25, 3.60, 1024, 421, 5, 0.52, 0.95, 9), ("mid", 1.80, 2.75, 768, 431, 6, 0.44, 1.0, 16), ("inner", 1.42, 2.05, 512, 441, 7, 0.36, 1.15, 27))
BOW = (1.0, 1.75)


def patches():
    edges = [math.radians(v) for v in np.linspace(0, 90, HIGH + 1)]
    up = tiles(ROUND, edges[:-1], edges[1:], SKY_R)
    return [("sky", up, FINE), ("deep", [(-p, y, w, h) for p, y, w, h in up], ROUGH)]


def sky_sheet():
    s = Sheet(2048, 1440)
    for name, all_, (w, h) in patches():
        for i in range(len(all_)):
            s.spot(f"{name}{i}", w, h)
    return s


def paint_patch(job):
    name, (pitch, yaw, wide, tall), (w, h) = job
    k = 2 if name == "deep" else 1
    x, y = P.grid(w * k, h * k)
    p = np.stack([-x * wide / 2, -y * tall / 2, np.full_like(x, -SKY_R)], -1) @ np.array(rot_matrix(pitch, yaw, 0)).T
    p /= np.linalg.norm(p, axis=-1, keepdims=True)
    rgb = A.deep(p) if name == "deep" else A.sky(p)
    return P.rgba(rgb.reshape(h, k, w, k, 3).mean((1, 3)), np.ones((h, w)))


def paint_sky():
    jobs = [(name, t, size) for name, all_, size in patches() for t in all_]
    names = [f"{name}{i}" for name, all_, _ in patches() for i in range(len(all_))]
    with get_context("fork").Pool(min(4, cpu_count())) as pool:
        images = pool.map(paint_patch, jobs, chunksize=8)
    picture("void_sky", sky_sheet().paint(dict(zip(names, images))).convert("RGB"))


def sky_model():
    g = Planes(f"geometry.{NS}.void_sky", sky_sheet(), (180, 180), (0, 0, 0))
    g.bone("root")
    g.bone("turn", "root")
    for name, all_, _ in patches():
        for i, (pitch, yaw, wide, tall) in enumerate(all_):
            g.box("turn", (-wide / 2 - 0.03, -tall / 2 - 0.03, -SKY_R), (wide + 0.06, tall + 0.06, 0), {"south": f"{name}{i}"}, (pitch, yaw, 0), (0, 0, 0))
    return g


def hole_sheet(k=1):
    s = Sheet(1792 // k, 1792 // k)
    for name, spot in (("outer", (0, 0, 1024, 1024)), ("mid", (1024, 0, 768, 768)), ("inner", (1024, 768, 512, 512)), ("bow", (0, 1024, 768, 768))):
        s.spots[name] = tuple(v // k for v in spot)
    return s


def paint_hole():
    images = {n: A.disc(size, a, b, seed, arms, coil, much) for n, a, b, size, seed, arms, coil, much, _ in RINGS}
    images["bow"] = A.bow(768, *BOW)
    img = hole_sheet().paint(images)
    picture("void_hole", img)
    low = np.asarray(P.shrink(img, 2), float)
    low[..., :3] *= np.array((0.62, 0.70, 0.92))
    low[..., 3] *= 0.52
    picture("void_hole_deep", Image.fromarray(low.astype(np.uint8), "RGBA"))
    picture("void_core", A.core(256))


def hole_model(low=False):
    s = -1 if low else 1
    g = Planes(f"geometry.{NS}.void_hole{'_deep' if low else ''}", hole_sheet(2 if low else 1), (180, 180), (0, 0, 0))
    at = (0, A.HOLE[1] * FAR * s, A.HOLE[2] * FAR)
    g.bone("root")
    g.bone("turn", "root")
    g.bone("aim", "turn", at, (-A.RISE * s, 0, 0))
    g.bone("lean", "aim", at, (0, 0, A.LEAN * s))
    g.bone("tilt", "lean", at, (-A.INCLINE * s, 0, 0))
    for i, (name, _, b, *_) in enumerate(RINGS):
        g.bone(f"spin{i}", "tilt", at)
        g.sheet_y(f"spin{i}", at[0] - b * CORE, at[1] + (0.05 + i * 0.07) * s, at[2] - b * CORE, 2 * b * CORE, 2 * b * CORE, name, faces=("down",) if low else ("up",))
    g.bone("eye", "turn", at)
    r = BOW[1] * CORE
    g.sheet_z("eye", at[0] - r, at[1] - r, at[2], 2 * r, 2 * r, "bow", (0, 0, 180 - A.LEAN if low else A.LEAN), at, faces=("south",))
    return g


CORE_SHEET = Sheet(256, 256).spot("core", 256, 256)


def core_model():
    g = Planes(f"geometry.{NS}.void_core", CORE_SHEET, (180, 180), (0, 0, 0))
    g.bone("root")
    g.bone("turn", "root")
    for name, s in (("eye", 1), ("eye2", -1)):
        at = (0, A.HOLE[1] * FAR * s, A.HOLE[2] * FAR)
        g.bone(name, "turn", at)
        g.sheet_z(name, at[0] - CORE, at[1] - CORE, at[2] - 0.02, 2 * CORE, 2 * CORE, "core", faces=("south",))
    return g


PLATE_SHEET = Sheet(1536, 512).spot("p0", 512, 512).spot("p1", 512, 512).spot("p2", 512, 512)


def paint_plates():
    images = {}
    for i, half in enumerate(PLATES):
        x, y = P.grid(1024)
        d = np.stack([x * half, np.full_like(x, -EYES), -y * half], -1)
        d /= np.linalg.norm(d, axis=-1, keepdims=True)
        images[f"p{i}"] = P.rgba(A.deep(d).reshape(512, 2, 512, 2, 3).mean((1, 3)), np.ones((512, 512)))
    picture("void_floor", PLATE_SHEET.paint(images).convert("RGB"))


def plate_model():
    g = Planes(f"geometry.{NS}.void_floor", PLATE_SHEET, (180, 180), (0, 0, 0))
    g.bone("root")
    g.bone("turn", "root")
    k = 16 / GROW
    for i, half in enumerate(PLATES):
        g.sheet_y("turn", -half * k, (0.03 + i * 0.02 - EYES) * k, -half * k, 2 * half * k, 2 * half * k, f"p{i}", faces=("up",))
    return g


def animations():
    yaw = f"q.property('{YAW}')"
    face = {"rotation": ["q.camera_rotation(0)", f"q.camera_rotation(1) - {yaw}", 0]}
    return {
        "void_sky.turn": {"loop": True, "bones": {"turn": {"rotation": [0, yaw, 0]}}},
        "void_hole.face": {"loop": True, "bones": {"eye": face}},
        "void_core.face": {"loop": True, "bones": {"eye2": face}},
        "void_hole.spin": {"loop": True, "bones": {f"spin{i}": {"rotation": [0, f"{T} * -{r[-1]}", 0]} for i, r in enumerate(RINGS)}},
    }


def entity():
    inside = "q.distance_from_camera < 46"
    stone = f"q.property('{TONE}')"
    rcs = {
        **controller("void_sky", "default", "solid", ["sky"], None, True),
        **controller("void_floor", "floor", "solid", ["floor"], None, True),
        **controller("void_core", "core", "solid", ["core"], None, True),
        **controller("void_hole_deep", "low", "glow", ["low"], None, True),
        **controller("void_hole", "hole", "glow", ["hole"], None, True),
    }
    wjson(RP / "render_controllers" / "void.render_controllers.json", {"format_version": "1.10.0", "render_controllers": rcs})
    wjson(RP / "animations" / "void.animation.json", {"format_version": "1.8.0", "animations": {f"animation.{NS}.{k}": v for k, v in animations().items()}})
    ce = client("void_sky", {"default": "void_sky", "floor": "void_floor", "core": "void_core", "low": "void_hole_deep", "hole": "void_hole"},
                {"sky": "void_sky", "floor": "void_floor", "core": "void_core", "low": "void_hole_deep", "hole": "void_hole"},
                {"turn": "void_sky.turn", "face": "void_hole.face", "face2": "void_core.face", "spin": "void_hole.spin"},
                ["void_sky", "void_floor", "void_core", "void_hole_deep", "void_hole"])
    d = ce["minecraft:client_entity"]["description"]
    d["scripts"]["scale"] = str(GROW)
    d["render_controllers"] = [{c: f"{inside} && {stone} > 0.5" if c.endswith("floor") else inside} for c in d["render_controllers"]]
    wjson(RP / "entity" / "fx" / "void_sky.entity.json", ce)
    wjson(BP / "entities" / "fx" / "void_sky.json", fx("void_sky", [YAW, TONE], 60))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="sky,floor,hole,entity")
    a = ap.parse_args()
    only = a.only.split(",")
    if "sky" in only:
        paint_sky()
    if "hole" in only:
        paint_hole()
    if "floor" in only:
        paint_plates()
    for name, g in (("void_sky", sky_model()), ("void_floor", plate_model()), ("void_core", core_model()), ("void_hole", hole_model()), ("void_hole_deep", hole_model(True))):
        model(name, g)
    entity()


if __name__ == "__main__":
    main()
