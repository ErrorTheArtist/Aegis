#!/usr/bin/env python3
import argparse
import json
import math
from multiprocessing import cpu_count, get_context
from pathlib import Path

import view as V
from gen_mahoraga import SCALE
from sculpt import NS, RP

SHOTS = {
    "reference": ({}, (-2.4, 6.2, -9.0), (-0.1, 2.55, 0), 36),
    "front": ({}, (0.0, 2.7, -9.2), (0, 2.6, 0), 40),
    "front 3/4": ({}, (-4.6, 3.6, -7.6), (0, 2.6, 0), 40),
    "right": ({}, (-9.2, 2.7, -0.3), (0, 2.6, 0), 40),
    "left": ({}, (9.2, 2.7, -0.3), (0, 2.6, 0), 40),
    "back": ({}, (0.0, 2.9, 9.2), (0, 2.6, 0), 40),
    "back 3/4": ({}, (5.0, 3.6, 7.2), (0, 2.6, 0), 40),
    "head": ({}, (-1.0, 4.0, -4.6), (0, 4.0, -0.5), 40),
    "head side": ({}, (-4.2, 4.3, -1.6), (0, 4.0, -0.4), 40),
    "chest": ({}, (-0.6, 3.0, -4.0), (0, 2.9, 0), 42),
    "feet": ({}, (-1.4, 1.4, -4.4), (0, 0.8, 0), 42),
    "above": ({}, (-2.6, 8.6, -5.6), (0, 3.4, 0), 42),
    "hand": ({}, (-3.2, 2.2, -3.4), (-0.9, 1.7, 0), 40),
}


SIDE, LEFT, FRONT, THREE = (-9.6, 2.8, -1.4), (9.6, 2.8, -1.4), (-1.2, 2.9, -9.8), (-6.4, 3.4, -7.2)
for clip, times, at in (("slash_a", (0.2, 0.4, 0.48, 0.54, 0.7, 0.85), THREE), ("slash_b", (0.2, 0.42, 0.5, 0.56, 0.7, 0.85), FRONT),
                        ("smash", (0.2, 0.4, 0.46, 0.52, 0.7, 0.85), LEFT), ("roar", (0.25, 0.45, 0.6, 0.75, 1.5, 2.0), THREE)):
    for t in times:
        SHOTS[f"{clip} {t}"] = ({"clip": (clip, t), "_v_flare": 1.0 if clip == "roar" else 0.35}, at, (0, 2.5, 0), 44)
for g in (0, 60, 120, 180, 240, 300):
    SHOTS[f"walk {g}"] = ({"_v_move": 1.0, "_v_g": float(g)}, SIDE, (0, 2.5, 0), 42)
    SHOTS[f"walk front {g}"] = ({"_v_move": 1.0, "_v_g": float(g)}, FRONT, (0, 2.5, 0), 42)
SHOTS["looks up"] = ({"_q_target_x_rotation": -40.0}, SIDE, (0, 2.6, 0), 42)
SHOTS["looks right"] = ({"_q_target_y_rotation": 60.0, "_q_target_x_rotation": 15.0}, FRONT, (0, 2.6, 0), 42)
GROUPS = {"looks": ["reference", "front", "front 3/4", "right", "left", "back", "back 3/4", "above"],
          "close": ["head", "head side", "chest", "hand", "feet", "looks up"],
          "attacks": [n for n in SHOTS if n.split()[0] in ("slash_a", "slash_b", "smash")], "roar": [n for n in SHOTS if n.startswith("roar")],
          "walk": [n for n in SHOTS if n.startswith("walk")]}


def shot(job):
    name, size, bind = job
    st, pos, look, fov = SHOTS[name]
    bones, tex = V.load(RP / "models/entity/mahoraga.geo.json", RP / f"textures/entity/{NS}/mahoraga.png")
    path = RP / "animations/mahoraga.animation.json"
    anims = []
    env = V.Env({"_q_life_time": 1.3, **{k: v for k, v in st.items() if k.startswith("_")}})
    if path.exists() and not bind:
        lib = json.loads(path.read_text())["animations"]
        base = ["stance", "breathe", "walk", "look", "wheel", "tail", "wings", "sash"]
        anims = [(lib[f"animation.{NS}.mahoraga.{n}"], 0.0, 1.0) for n in base]
        if "clip" in st:
            clip, t = st["clip"]
            anims.append((lib[f"animation.{NS}.mahoraga.{clip}"], t, 1.0))
    xf = V.bones_at(bones, V.pose(anims, env))
    cam = V.Camera(pos, look, size[0], size[1], fov)
    return V.render(cam, V.faces(bones, xf, tex, SCALE)), name


REEL = (("stand", 1.4), ("walk", 2.0), ("slash_a", 1.0), ("slash_b", 1.0), ("smash", 1.0), ("roar", 2.2))
RATE = 14


def reel():
    out, t = [], 0.0
    for name, length in REEL:
        for i in range(int(length * RATE)):
            k = i / RATE
            st = {"_q_life_time": t + k, "_v_wheel": 45.0 * min(1.0, max(0.0, t + k - 5.4) * 3), "_v_flare": 1.0 if name == "roar" else 0.3}
            if name == "walk":
                st |= {"_v_move": min(1.0, k * 4, (length - k) * 4), "_v_g": k * 190}
            elif name != "stand":
                st["clip"] = (name, k)
            a = -0.62 + 0.10 * (t + k)
            SHOTS[f"reel {len(out)}"] = (st, (9.4 * math.sin(a), 3.3, -9.4 * math.cos(a)), (0, 2.55, 0), 40)
            out.append(f"reel {len(out)}")
        t += length
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("-o", required=True)
    ap.add_argument("--only", default="")
    ap.add_argument("--size", default="420x620")
    ap.add_argument("--cols", type=int, default=4)
    ap.add_argument("--bind", action="store_true")
    ap.add_argument("--reel", action="store_true")
    a = ap.parse_args()
    names = [m for n in a.only.split(",") if n for m in GROUPS.get(n, [n])] or list(SHOTS)
    if a.reel:
        names = reel()
    size = tuple(int(v) for v in a.size.split("x"))
    with get_context("fork").Pool(min(4, cpu_count())) as pool:
        frames = pool.map(shot, [(n, size, a.bind) for n in names], chunksize=1)
    Path(a.o).parent.mkdir(parents=True, exist_ok=True)
    if a.reel:
        shots = [f.quantize(128, dither=0) for f, _ in frames]
        shots[0].save(a.o, save_all=True, append_images=shots[1:], duration=int(1000 / RATE), loop=0)
        return
    V.sheet(frames, a.cols).save(a.o)


if __name__ == "__main__":
    main()
