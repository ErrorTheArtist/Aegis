#!/usr/bin/env python3
import argparse
import json
import math
import os
import random
import re
import shutil
import subprocess
import tempfile
from multiprocessing import Pool
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import preview as PV
import skill_shots as SHOTS
import skill_stage as SS
import vfx_sim as VS

ROOT = Path(__file__).resolve().parent.parent
RP = PV.RP
SKILLS = {"gryphon_kamusari": ("gryphon", 56, (2, 9, 13, 16, 21, 27, 34, 38, 44)), "gryphon_haoshoku": ("gryphon", 66, (3, 8, 11, 14, 18, 24, 32, 42, 52)),
          "gryphon_heaven": ("gryphon", 96, (4, 8, 14, 20, 22, 25, 30, 38, 50, 66)), "wado_phoenix": ("wado_ichimonji", 30, (5, 8, 14, 22)),
          "gura_punch": ("gura", 32, (5, 8, 10, 13, 18, 24)), "gura_crack": ("gura", 44, (6, 9, 13, 17, 20, 28)), "gura_stomp": ("gura", 66, (7, 10, 13, 18, 26, 44)),
          "gura_kabuto": ("gura", 60, (6, 9, 11, 14, 20, 34)), "gura_shima": ("gura", 84, (9, 16, 22, 28, 33, 37, 40, 46, 60)),
          "gura_kaishin": ("gura", 100, (8, 15, 20, 26, 34, 44, 56, 72, 78)), "gura_world": ("gura", 110, (10, 20, 26, 32, 38, 40, 43, 48, 54, 63, 75, 90))}
VIEWS = {
    "side": ((-17, 6.5, 6), (0, 2.6, -6), 62), "wide": ((-30, 13, 16), (0, 5, -9), 66), "front": ((5.5, 1.6, -10.5), (0, 2.4, 0), 66), "behind": ((1.8, 3.2, 5.4), (0, 2.6, -10), 70),
    "pov": None, "foe": ((3.5, 1.62, -15), (0, 3.4, 0), 70), "close": ((-3.2, 1.9, -4.4), (0, 1.5, 0), 60), "far": ((-44, 24, 26), (0, 8, -12), 70), "near": ((-7.5, 3.4, 5.0), (0.4, 1.5, -3.2), 62)}
FOG = (4.0, 72.0, np.array([0x2B, 0x06, 0x10]) / 255)
TRACE = {}


def trace(skill):
    sid, span, _ = SKILLS[skill]
    tmp = Path(tempfile.mkdtemp())
    for m in ("server", "server-ui"):
        d = tmp / "node_modules" / "@minecraft" / m
        d.mkdir(parents=True)
        shutil.copy(ROOT / "tests" / "mock" / f"{m}.mjs", d / "index.mjs")
        (d / "package.json").write_text(json.dumps({"name": f"@minecraft/{m}", "type": "module", "exports": "./index.mjs"}))
    for f in (ROOT / "behavior_pack" / "scripts").glob("*.js"):
        text = re.sub(r'from "\./([a-z_0-9]+)\.js"', r'from "./\1.mjs"', f.read_text())
        (tmp / f"{f.stem}.mjs").write_text(re.sub(r'^import "\./([a-z_0-9]+)\.js";', r'import "./\1.mjs";', text, flags=re.M))
    for f in ("harness.mjs", "trace.mjs"):
        shutil.copy(ROOT / "tests" / f, tmp / f)
    r = subprocess.run(["node", "trace.mjs", skill, str(span), "out.json", sid], cwd=tmp, env={**os.environ, "TP_ROOT": str(ROOT)}, capture_output=True, text=True)
    if not (tmp / "out.json").exists():
        raise SystemExit(r.stdout[-2000:] + r.stderr[-3000:])
    out = json.loads((tmp / "out.json").read_text())
    shutil.rmtree(tmp)
    out["sword"] = sid in PV.GB.SWORDS
    if out["errors"]:
        raise SystemExit("\n".join(out["errors"][:5]))
    return out


def flip(v):
    return np.array([-v[0], v[1], -v[2]], float)


def pose_at(tr, tick):
    sword = tr["sword"]
    now = ("animation.truepiece.player.gryphon_stance" if sword else "animation.truepiece.player.clear", 0)
    for name, t, controller in tr["anims"]:
        if controller == ("truepiece_sword" if sword else "truepiece_form") and t <= tick and name in SS.anims():
            now = (name, t)
    return now[0].split(".")[-1], (tick - now[1]) / 20


def fogged(tr, tick):
    on = False
    for c, t in tr["cmds"]:
        if t <= tick and c.startswith("fog @s"):
            on = "push" in c
    return on


def render(job):
    skill, tick, view, size, fov = job
    tr = TRACE[skill]
    sid = SKILLS[skill][0]
    fr = tr["frames"][tick]
    me = flip(fr["loc"])
    if view == "pov":
        cam = VS.Camera(me + [0, 1.62, 0], me + [0, 1.62, -10], *size, fov or 70)
    else:
        pos, aim, ang = VIEWS[view]
        cam = VS.Camera(np.array(pos, float), aim, *size, fov or ang)
    img, depth = VS.background(cam)
    img = img.astype(np.float64)
    if view != "pov":
        name, t = pose_at(tr, tick)
        an = SS.anims().get(f"animation.truepiece.player.{name}", {})
        t = min(t, an.get("animation_length", t)) if an.get("loop") != True else t
        up = tuple(me)
        if tr["sword"]:
            body, xf, blade = SS.held([(name, t)], sid, SHOTS.CREW)
            faces = PV.zfaces(body, xf, PV.place(up)) + [([(p[0] + up[0], p[1] + up[1], p[2] + up[2]) for p in f[0]], *f[1:]) for f in blade]
        else:
            faces = [([(p[0] + up[0], p[1] + up[1], p[2] + up[2]) for p in f[0]], *f[1:]) for f in SS.cast(None, [(name, t)], SHOTS.CREW)]
        SS.raster(cam, faces, img, depth)
    for foe in fr["foes"]:
        VS.caster(img, depth, cam, flip(foe))
    solids, glows = [], []
    for e in fr["fx"]:
        props = {k.split(":")[1]: v for k, v in e["props"].items() if isinstance(v, (int, float))}
        s, g = SS.ghost(e["type"], tuple(flip(e["loc"])), -e["yaw"], max(0.0, (tick - e["born"]) / 20 + 0.02), props)
        solids += s
        glows += g
    for faces, flat in solids:
        SS.raster(cam, faces, img, depth, flat=flat)
    if fogged(tr, tick):
        d = depth * cam.k
        k = np.clip((np.where(np.isfinite(d), d, 1e9) - FOG[0]) / (FOG[1] - FOG[0]), 0, 1)[..., None]
        img[:] = img * (1 - k) + FOG[2] * k
    SS.raster(cam, [f for faces, _ in glows for f in faces], img, depth, glow=True)
    img = img.astype(np.float32)
    snaps = []
    for i, x in enumerate(tr["particles"]):
        age = (tick - x["t"]) / 20 + 0.025
        if not 0 <= age < 4:
            continue
        rng = random.Random(i)
        VS.RNG.seed(i)
        e = VS.effect(x["id"])
        v = {**x["v"], **{k: -x["v"][k] for k in ("dx", "dz") if k in x["v"]}}
        snaps += [(e, s) for s in VS.simulate(e, flip(x["loc"]), v, (age,), rng).get(age, [])]
    SS.spray(cam, img, depth, snaps)
    out = Image.fromarray(VS.tonemap(img))
    ImageDraw.Draw(out).text((5, 3), f"{skill} {tick / 20:.2f}s {view}", fill=(255, 255, 255), font=ImageFont.load_default(12), stroke_width=1, stroke_fill=(0, 0, 0))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("-o", dest="out", required=True)
    ap.add_argument("--only", default="gryphon_kamusari")
    ap.add_argument("--view", default="side")
    ap.add_argument("--ticks", default="")
    ap.add_argument("--size", default="520x320")
    ap.add_argument("--cols", type=int, default=3)
    ap.add_argument("--fov", type=float, default=0)
    ap.add_argument("--gif", action="store_true")
    a = ap.parse_args()
    size = tuple(int(v) for v in a.size.split("x"))
    jobs = []
    for skill in a.only.split(","):
        TRACE[skill] = trace(skill)
        ticks = [int(t) for t in a.ticks.split(",")] if a.ticks else SKILLS[skill][2]
        if a.gif:
            ticks = range(0, SKILLS[skill][1], 2)
        jobs += [(skill, t, v, size, a.fov) for v in a.view.split(",") for t in ticks]
    with Pool(4) as pool:
        shots = pool.map(render, jobs, chunksize=1)
    if a.gif:
        shots[0].save(a.out, save_all=True, append_images=shots[1:], duration=100, loop=0)
        return
    rows = math.ceil(len(shots) / a.cols)
    sheet = Image.new("RGB", (size[0] * a.cols, size[1] * rows), (16, 16, 20))
    for i, s in enumerate(shots):
        sheet.paste(s, (i % a.cols * size[0], i // a.cols * size[1]))
    sheet.save(a.out)
    print(a.out, sheet.size)


if __name__ == "__main__":
    main()
