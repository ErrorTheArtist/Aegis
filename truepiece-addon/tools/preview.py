#!/usr/bin/env python3
import argparse
import json
import math
import sys
from functools import lru_cache
from multiprocessing import Pool, cpu_count
from pathlib import Path

import re

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import fruit_model as FM
import gen_menu as MN
import gen_blades as GB
import gen_hito as GH
import gen_seiryu as GS
import gen_ship as SH
import tp_kit as TK

sys.path.insert(0, str(HERE.parent.parent / "shinobi-addon" / "tools"))
import cine_preview as CP
import anim_preview as AP

RP = HERE.parent / "resource_pack"


def place(off=(0, 0, 0), k=1.0):
    def f(q, scale):
        return (q[0] / 16 * scale * k + off[0], q[1] / 16 * scale * k + off[1], q[2] / 16 * scale * k + off[2])
    return f


def sheet(frames, cols, label_h=16):
    w, h = frames[0][0].size
    rows = (len(frames) + cols - 1) // cols
    out = Image.new("RGB", (w * cols, (h + label_h) * rows), (20, 20, 24))
    d = ImageDraw.Draw(out)
    for i, (img, text) in enumerate(frames):
        x, y = (i % cols) * w, (i // cols) * (h + label_h)
        out.paste(img, (x, y + label_h))
        d.text((x + 4, y + 2), text, fill=(230, 230, 230))
    return out


SKY = ((120, 170, 220), (200, 225, 245))
GROUND = (70, 110, 70)
HOVER = 6.0


def anim_list(anim, t):
    if anim is None:
        return []
    if isinstance(anim, list):
        return anim
    return [(anim, t)]


def bound_xforms(model, anim, t, bound=None, env=None, own=None):
    bound = bound or {}
    pose = anim_pose(anim_list(anim, t), env)
    mine = pose if own is None else anim_pose(anim_list(own, t), env)
    xf = {}
    for b in model.bones:
        if b["name"] in bound:
            base = bound[b["name"]]
            sc = mine.get(b["name"], {}).get("scale")
            sc = (sc, sc, sc) if isinstance(sc, (int, float)) else sc
            if sc and tuple(sc) != (1, 1, 1):
                piv = b.get("pivot", [0, 0, 0])

                def h(q, base=base, piv=piv, sc=sc):
                    return base(tuple(piv[i] + (q[i] - piv[i]) * sc[i] for i in range(3)))
                h.scale = tuple(getattr(base, "scale", (1, 1, 1))[i] * sc[i] for i in range(3))
                xf[b["name"]] = h
            else:
                xf[b["name"]] = base
            continue
        ch = pose.get(b["name"], {})
        r = ch.get("rotation", (0, 0, 0))
        p = ch.get("position", (0, 0, 0))
        sc = ch.get("scale", (1, 1, 1))
        bind = b.get("rotation", [0, 0, 0])
        M = AP.rot_matrix(r[0] + bind[0], r[1] + bind[1], r[2] + bind[2])
        piv = b.get("pivot", [0, 0, 0])
        par0 = xf.get(b.get("parent"))
        psc = getattr(par0, "scale", (1, 1, 1))
        tot = tuple(psc[i] * sc[i] for i in range(3))

        def f(q, M=M, piv=piv, sc=sc, off=tuple(p), par=par0):
            loc = AP.apply(M, ((q[0] - piv[0]) * sc[0], (q[1] - piv[1]) * sc[1], (q[2] - piv[2]) * sc[2]))
            q2 = (loc[0] + piv[0] + off[0], loc[1] + piv[1] + off[1], loc[2] + piv[2] + off[2])
            return par(q2) if par else q2

        def g(q, M=M, piv=piv, sc=tot, off=tuple(p), par=par0):
            loc = AP.apply(M, ((q[0] - piv[0]) * sc[0], (q[1] - piv[1]) * sc[1], (q[2] - piv[2]) * sc[2]))
            base = (piv[0] + off[0], piv[1] + off[1], piv[2] + off[2])
            base = par(base) if par else base
            return (base[0] + loc[0], base[1] + loc[1], base[2] + loc[2])
        fn = g if ch.get("entity") else f
        fn.scale = tot
        xf[b["name"]] = fn
    return xf


def fast_quads(model, xf, pl, step=1, tint=None, hide=()):
    out = []
    tw, th = model.tex.size
    sc = model.scale
    parent = {b["name"]: b.get("parent") for b in model.bones}

    def hidden(n):
        while n:
            if n in hide:
                return True
            n = parent.get(n)
        return False
    for b in model.bones:
        if hide and hidden(b["name"]):
            continue
        f = xf[b["name"]]
        for c in b.get("cubes", []):
            for face, at, (u, v, uw, vh) in CP.cube_faces(c):
                c0, cu, cv = (pl(f(at(*k)), sc) for k in ((0, 0), (1, 0), (0, 1)))
                du, dv = CP.sub(cu, c0), CP.sub(cv, c0)
                n = CP.cross(du, dv)
                if face == "down":
                    n = (-n[0], -n[1], -n[2])
                nu, nv = max(1, round(abs(uw) / step)), max(1, round(abs(vh) / step))
                grid = [[(c0[0] + du[0] * i / nu + dv[0] * j / nv, c0[1] + du[1] * i / nu + dv[1] * j / nv,
                          c0[2] + du[2] * i / nu + dv[2] * j / nv) for j in range(nv + 1)] for i in range(nu + 1)]
                for i in range(nu):
                    for j in range(nv):
                        tx, ty = int(u + (i + 0.5) * uw / nu), int(v + (j + 0.5) * vh / nv)
                        if not (0 <= tx < tw and 0 <= ty < th):
                            continue
                        r, g, bl, al = model.px[tx, ty]
                        if al < 40:
                            continue
                        if tint:
                            r, g, bl = (int(r * tint[0]), int(g * tint[1]), int(bl * tint[2]))
                        out.append(([grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1]], (r, g, bl), n, al))
    return out


def culled(qs, eye):
    keep = []
    for q in qs:
        n, p = q[2], q[0][0]
        if CP.dot(n, (eye[0] - p[0], eye[1] - p[1], eye[2] - p[2])) > 0 or n == (0, 0, 0):
            keep.append(q)
    return keep


@lru_cache(maxsize=None)
def dragon_gear():
    tex = RP / "textures/models/armor/truepiece/seiryu_dragon.png"
    return (CP.load_geo(RP / "models/entity/dragon_head.geo.json", tex),
            CP.load_geo(RP / "models/entity/dragon_body.geo.json", tex))


@lru_cache(maxsize=None)
def rider_model(skin):
    return CP.humanoid(skin)


@lru_cache(maxsize=None)
def dragon_anims():
    gear = json.loads((RP / "animations/seiryu_dragon.animation.json").read_text())["animations"]
    player = json.loads((RP / "animations/truepiece_player.animation.json").read_text())["animations"]
    return gear, player


def dragon_env(st):
    env = {"_v_ph": st.get("ph", 30), "_v_fast": st.get("fast", 0), "_v_bend": st.get("bend", 0),
           "_v_pitch": st.get("pitch", 0), "_v_open": 1 if st.get("roar") else 0, "_tx": st.get("tx", 0),
           "_ty": st.get("ty", 0), "_lt": 1.3}
    for k, w in (("ax", GS.SD.PITCH), ("ay", GS.SD.YAW)):
        env[f"_v_{k}"] = w["hover"] - env["_v_fast"] * (w["hover"] - w["fast"])
    lag = st.get("lag")
    for i in range(GS.SD.LAGS):
        env[f"_v_f{i}"] = env["_v_pitch"] if lag is None else lag[i]
    return env


def dragon_faces(st, skin, at, near=False):
    gear, player = dragon_anims()
    env = dragon_env(st)
    body = shell_model() if skin == "shell" else rider_model(skin)
    look = {"bones": {"head": {"rotation": [env["_tx"], env["_ty"], 0], "relative_to": {"rotation": "entity"}}}}
    pose = [(look, 0), (POSES[st["pose"]] and {"bones": POSES[st["pose"]]}, 0)] if st.get("pose") else [(look, 0)]
    if not st.get("bare"):
        pose.append((player["animation.truepiece.player.dragon_rise"], st["rise"]) if "rise" in st else
                    (player["animation.truepiece.player.dragon"], 0))
    if "skill" in st:
        pose.append((player[f"animation.truepiece.player.{st['skill']}"], st["at"]))
    xf = bound_xforms(body, pose, 0, None, env)
    pl = place(at)
    fs = zfaces(body, xf, pl)
    for g, name in zip(dragon_gear(), ("roar" if st.get("roar") else "head", "body")):
        g.scale = body.scale
        anims = [(gear[f"animation.truepiece.dragon.{name}"], 0)]
        if near:
            anims.append((gear[f"animation.truepiece.dragon.{'body' if name == 'body' else 'head'}_near"], 0))
        fs += zfaces(g, bound_xforms(g, anims, 0, xf, env), pl)
    return fs


def wearer_camera(st, at):
    p = math.radians(st["tx"])
    eye = (0, at[1] + 1.62, 0)
    pos = (0, eye[1] + 4 * math.sin(p), 4 * math.cos(p))
    return (pos, eye, 70), math.dist(pos, at) < 6


def dragon_job(job):
    name, cam, st, skin, size = job
    at = (0, st.get("up", HOVER), 0)
    near = False
    if "wearer" in st:
        cam, near = wearer_camera(st, at)
    if "pulled" in st:
        cam = pulled_camera(st, at)
    fs = dragon_faces(st, skin, at, near)
    if name.startswith("next to"):
        fs += zfaces(rider_model(skin), bound_xforms(rider_model(skin), None, 0), place((4.0, 0, -4.0)))
    c = CP.Camera(cam[0], cam[1], size[0], size[1], cam[2] if len(cam) > 2 else 55)
    return zrender(c, fs, clip=True), name


def lagged(pitch, k):
    return [pitch * max(0.0, 1 - i * k) for i in range(GS.SD.LAGS)]


def pulled_camera(st, at):
    p = math.radians(st["tx"])
    c = GS.CAMERA
    eye = (0, at[1] + c["up"], 0)
    return (0, eye[1] + c["radius"] * math.sin(p), c["radius"] * math.cos(p)), eye, 70


def dragon_sheet(path, skin):
    side = ((-34, 14, 15), (0, 6, 15), 60)
    top = ((0.5, 50, 15), (0, 0, 15), 65)
    head = ((-10, 11, -11), (0, 7.6, -1.5), 60)
    full = {"fast": 1}
    jobs = [("your camera: hovering", None, {"pulled": 1, "tx": 0}), ("your camera: hovering, later", None, {"pulled": 1, "tx": 8, "ph": 200}),
            ("your camera: flying", None, {"pulled": 1, "tx": 0, **full}), ("your camera: looking down 30", None, {"pulled": 1, "tx": 30, **full}),
            ("your camera: looking up 20", None, {"pulled": 1, "tx": -20, **full}),
            ("your camera: diving", None, {"pulled": 1, "tx": 25, "pitch": 28, "lag": lagged(28, 0.05), **full}),
            ("side, hovering", side, {}), ("side, hovering, later", side, {"ph": 200}), ("side, flying fast", side, full),
            ("top, hovering", top, {}), ("top, flying fast", top, full), ("front 3/4", ((-17, 14, -20), (0, 6, 2), 60), {"fast": 0.5}),
            ("head", head, {}), ("head: roar", head, {"roar": 1}),
            ("climbing: the body follows", side, {"pitch": -28, "lag": lagged(-28, 0.09), "tx": -28, **full}),
            ("fast right turn", ((-14, 36, 26), (0, 4, 12), 60), {"bend": 8, **full}),
            ("next to a player", ((-9, 7.5, -19), (1.5, 5.5, 0), 55), {}), ("rise 0.2 s", ((-12, 8, -16), (0, 6, 2), 60), {"rise": 0.2}),
            ("rise 0.7 s", ((-17, 11, -20), (0, 6, 4), 60), {"rise": 0.7}), ("lowest hover, side", side, {"up": 4.6, "ph": 120})]
    jobs = [j + (skin, (480, 320)) for j in jobs]
    with Pool(min(4, cpu_count())) as pool:
        frames = pool.map(dragon_job, jobs)
    sheet(frames, 4).save(path)


DRAGON_LEAK_VIEWS = {"front": ((1, 4, -16), (0, 4, 0)), "back": ((1, 6, 16), (0, 4, 0)), "left": ((16, 4.5, 0.5), (0, 4, 0)),
                     "right": ((-16, 4.5, 0.5), (0, 4, 0)), "above": ((1, 18, -3), (0, 4, 0)),
                     "below": ((1.5, 0.3, -10), (0, 4, 0)), "front 3/4": ((-11, 6, -11), (0, 4, 0)),
                     "back 3/4": ((11, 7, 11), (0, 4, 0))}
DRAGON_LEAK_STATES = {"rest": {}, "look down 90": {"tx": 90}, "look up 90": {"tx": -90}, "turn head 70": {"ty": 70},
                      "look down 60, turned 40": {"tx": 60, "ty": 40}, "attack": {"pose": "attack"},
                      "walk": {"pose": "walk"}, "arms up": {"pose": "arms up"}, "sneak, no stance": {"pose": "sneak", "bare": 1},
                      "rise 0.2 s": {"rise": 0.2}, "rise 0.9 s": {"rise": 0.9}}


def dragon_leaks(path):
    jobs = [(f"{state} / {view}", cam + (50,), dict(st), "shell", (220, 220)) for state, st in DRAGON_LEAK_STATES.items()
            for view, cam in DRAGON_LEAK_VIEWS.items()]
    with Pool(min(4, cpu_count())) as pool:
        frames = pool.map(dragon_job, jobs)
    worst = sorted(((leak_pixels(img), name, img) for img, name in frames), key=lambda w: -w[0])
    worst = [w for w in worst if w[0]]
    for n, name, _ in worst:
        print(f"{n:6d}  {name}")
    print(f"views with skin showing: {len(worst)} of {len(frames)}")
    if worst:
        sheet([(img, f"{n} {name}") for n, name, img in worst[:16]], 4).save(path)


GEAR = {"seiryu": ("hybrid_horns", "hybrid_scales", "seiryu_hybrid", "animation.truepiece.player.roar",
                   [("roar 0.35 s crouch", 0.35), ("roar 0.55 s", 0.55), ("roar 1.0 s hold", 1.0)]),
        "hito": ("heavy_head", "heavy_body", "hito_heavy", "animation.truepiece.player.heavy",
                 [("pump 0.3 s", 0.3), ("burst 0.6 s", 0.6), ("flex 1.0 s", 1.0)]),
        "bound": ("bound_head", "bound_body", "nika_bound", "animation.truepiece.player.gear4",
                  [("blow 0.4 s", 0.4), ("swell 0.82 s", 0.82), ("flex 1.1 s", 1.1)]),
        "sun": ("sun_head", "sun_body", "nika_sun", "animation.truepiece.player.gear5",
                [("huddle 0.3 s", 0.3), ("laugh 0.6 s", 0.6), ("laugh 1.2 s", 1.2)]),
        "daibutsu": ("buddha_head", "buddha_body", "daibutsu_golden", "animation.truepiece.player.golden",
                     [("pray 0.5 s", 0.5), ("bless 1.0 s", 1.0), ("bless 1.3 s", 1.3)]),
        "great": ("buddha_head", "buddha_great", ("daibutsu_golden", "daibutsu_great"), "animation.truepiece.player.golden",
                  [("pray 0.5 s", 0.5), ("bless 1.0 s", 1.0), ("bless 1.3 s", 1.3)]),
        "monster": ("monster_head", "monster_body", "hito_monster", "animation.truepiece.player.monster_burst",
                    [("curl 0.35 s", 0.35), ("bellow 0.55 s", 0.55), ("bellow 1.0 s", 1.0)]),
        "light": ("light_head", "light_body", "pika_light", "animation.truepiece.player.pika_glow",
                  [("coil 0.3 s", 0.3), ("open 0.6 s", 0.6), ("shine 1.0 s", 1.0)]),
        "light_sword": ("light_head", "light_body", "pika_light", "animation.truepiece.player.light_sword",
                        [("cut 0.2 s", 0.2), ("backhand 0.55 s", 0.55), ("chop 0.95 s", 0.95)])}
FRUIT_OF = {"bound": "nika", "sun": "nika", "great": "daibutsu", "monster": "hito", "light": "pika", "light_sword": "pika"}
HIDE = {}


def subtree(bones, roots):
    names = set(roots)
    grew = True
    while grew:
        grew = False
        for b in bones:
            if b.get("parent") in names and b["name"] not in names:
                names.add(b["name"])
                grew = True
    return names
PLATES = ("grin", "laugh", "sleep")


def off_faces(shown=()):
    mood = next((m for m in ("laugh", "sleep") if m in shown), "grin")
    return [m for m in PLATES if m != mood]


def gear_models(fruit):
    head, body, tex, _, _ = GEAR[fruit]
    skins = [RP / f"textures/models/armor/truepiece/{t}.png" for t in ((tex, tex) if isinstance(tex, str) else tex)]
    return tuple(CP.load_geo(RP / f"models/entity/{geo}.geo.json", skin) for geo, skin in zip((head, body), skins))


POSES = {
    "walk": {"rightLeg": {"rotation": [32, 0, 0]}, "leftLeg": {"rotation": [-32, 0, 0]},
             "rightArm": {"rotation": [-30, 0, 0]}, "leftArm": {"rotation": [30, 0, 0]},
             "tail0": {"rotation": [14, 0, 0]}, "tail1": {"rotation": [12, 0, 0]}, "tail2": {"rotation": [6, 0, 0]}},
    "attack": {"rightArm": {"rotation": [-115, 12, 0]}, "body": {"rotation": [0, 18, 0]},
               "head": {"rotation": [8, -10, 0]}},
    "look down": {"head": {"rotation": [40, 0, 0]}, "beard": {"rotation": [-28, 0, 0]},
                  "wh_l0": {"rotation": [-34, 0, 0]}, "wh_r0": {"rotation": [-34, 0, 0]},
                  **{f"hs{j}": {"rotation": [-30, 0, 0]} for j in range(5)}},
    "look up": {"head": {"rotation": [-35, 0, 0]}, "beard": {"rotation": [24.5, 0, 0]},
                "wh_l0": {"rotation": [30, 0, 0]}, "wh_r0": {"rotation": [30, 0, 0]},
                **{f"hs{j}": {"rotation": [26, 0, 0]} for j in range(5)}},
    "turn head": {"head": {"rotation": [0, 55, 0]}},
    "sneak": {"root": {"rotation": [28, 0, 0], "position": [0, 1.25, 9]}, "body": {"position": [0, -2, 0]},
              "head": {"position": [0, -1, 0]}, "rightArm": {"rotation": [-5.7, 0, 0]},
              "leftArm": {"rotation": [-5.7, 0, 0]}, "rightLeg": {"rotation": [-28, 0, 0]},
              "leftLeg": {"rotation": [-28, 0, 0]}, "tail0": {"rotation": [-28, 0, 0]}},
    "arms up": {"rightArm": {"rotation": [0, 0, 110]}, "leftArm": {"rotation": [0, 0, -110]}},
}


def shell_model():
    inflate = {"head": 0.5, "body": 0.25, "rightArm": 0.25, "leftArm": 0.25, "rightLeg": 0.25, "leftLeg": 0.25}
    bones = []
    for name in AP.ORDER:
        parent, piv, cubes = AP.BONES[name]
        cs = []
        for o, sz, uv in cubes:
            cs.append({"origin": list(o), "size": list(sz), "uv": [0, 0]})
            cs.append({"origin": list(o), "size": list(sz), "uv": [0, 0], "inflate": inflate[name]})
        bones.append({"name": name, "parent": parent, "pivot": list(piv), "cubes": cs})
    return CP.Model(bones, Image.new("RGBA", (64, 64), (255, 0, 255, 255)), scale=0.9375)


def hybrid_job(job):
    name, cam, t, skin, step, size, fruit = job
    body = shell_model() if skin == "shell" else rider_model(skin)
    anim = None
    if isinstance(t, str):
        anim, t = {"bones": POSES[t]}, 0
    elif t is not None:
        anim = json.loads((RP / "animations/truepiece_player.animation.json").read_text())["animations"][GEAR[fruit][3]]
    xf = bound_xforms(body, anim, t or 0)
    pl = place()
    fs = zfaces(body, xf, pl)
    for g in gear_models(fruit):
        g.scale = body.scale
        hidden = subtree(g.bones, HIDE.get(fruit, ()))
        g.bones = [dict(b, cubes=[]) if b["name"] in off_faces([m for m in PLATES if m in name]) or b["name"] in hidden else b
                   for b in g.bones]
        fs += zfaces(g, bound_xforms(g, anim, t or 0, xf, own=[]), pl)
    if name.startswith("next to"):
        fs += zfaces(body, bound_xforms(body, None, 0), place((1.4, 0, 0)))
    c = CP.Camera(cam[0], cam[1], size[0], size[1], 55)
    return zrender(c, fs), name


def zfaces(model, xf, pl):
    tex = np.asarray(model.tex.convert("RGBA"))
    out = []
    for b in model.bones:
        f = xf[b["name"]]
        for c in b.get("cubes", []):
            for face, at, uvr in CP.cube_faces(c):
                pts = [pl(f(at(a, bb)), model.scale) for a, bb in ((0, 0), (1, 0), (1, 1), (0, 1))]
                n = CP.cross(CP.sub(pts[1], pts[0]), CP.sub(pts[3], pts[0]))
                if face == "down":
                    n = (-n[0], -n[1], -n[2])
                out.append((pts, n, uvr, tex))
    return out


def ztri(img, zb, P, Z, A, uvr, tex, shade):
    h, w = zb.shape
    xs, ys = [p[0] for p in P], [p[1] for p in P]
    x0, x1 = max(0, int(math.floor(min(xs)))), min(w - 1, int(math.ceil(max(xs))))
    y0, y1 = max(0, int(math.floor(min(ys)))), min(h - 1, int(math.ceil(max(ys))))
    if x0 > x1 or y0 > y1:
        return
    (ax, ay), (bx, by), (cx, cy) = P
    area = (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)
    if abs(area) < 1e-9:
        return
    X, Y = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
    w0 = ((bx - X) * (cy - Y) - (by - Y) * (cx - X)) / area
    w1 = ((cx - X) * (ay - Y) - (cy - Y) * (ax - X)) / area
    w2 = 1.0 - w0 - w1
    m = (w0 >= -1e-7) & (w1 >= -1e-7) & (w2 >= -1e-7)
    if not m.any():
        return
    iz = w0 / Z[0] + w1 / Z[1] + w2 / Z[2]
    sub = zb[y0:y1 + 1, x0:x1 + 1]
    m &= iz > sub
    if not m.any():
        return
    a = np.clip((w0 * A[0][0] / Z[0] + w1 * A[1][0] / Z[1] + w2 * A[2][0] / Z[2]) / iz, 0, 0.99999)
    b = np.clip((w0 * A[0][1] / Z[0] + w1 * A[1][1] / Z[1] + w2 * A[2][1] / Z[2]) / iz, 0, 0.99999)
    u, v, uw, vh = uvr
    th, tw = tex.shape[:2]
    tx = np.clip(np.floor(u + a * uw).astype(int), 0, tw - 1)
    ty = np.clip(np.floor(v + b * vh).astype(int), 0, th - 1)
    col = tex[ty, tx]
    m &= col[..., 3] >= 40
    sub[m] = iz[m]
    img[y0:y1 + 1, x0:x1 + 1][m] = col[..., :3][m] * shade


def near_clip(cam, pts, near=0.081):
    corners = [(p, a, CP.dot(CP.sub(p, cam.pos), cam.fwd)) for p, a in zip(pts, ((0, 0), (1, 0), (1, 1), (0, 1)))]
    out = []
    for i in range(4):
        p, a, z = corners[i]
        q, b, zq = corners[(i + 1) % 4]
        if z >= near:
            out.append((p, a))
        if (z >= near) != (zq >= near):
            t = (near - z) / (zq - z)
            out.append((tuple(p[k] + t * (q[k] - p[k]) for k in range(3)), (a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1]))))
    return out


def zrender(cam, faces, sky=SKY, ground=GROUND, clip=False, depth=False):
    w, h = cam.w, cam.h
    t = (np.arange(h) / h)[:, None, None]
    img = np.repeat(np.array(sky[0], float)[None, None, :] + (np.array(sky[1], float) - np.array(sky[0], float))[None, None, :] * t, w, axis=1)
    zb = np.zeros((h, w))
    X, Y = np.meshgrid(np.arange(w) + 0.5, np.arange(h) + 0.5)
    sx, sy = (X - w / 2) / cam.focal, -(Y - h / 2) / cam.focal
    d = [cam.fwd[k] + sx * cam.right[k] + sy * cam.up[k] for k in range(3)]
    if cam.pos[1] > 0:
        with np.errstate(divide="ignore", invalid="ignore"):
            tg = np.where(d[1] < -1e-9, -cam.pos[1] / d[1], np.inf)
        hit = np.isfinite(tg) & (tg < 60)
        tg = np.where(hit, tg, 0.0)
        gx, gz = cam.pos[0] + tg * d[0], cam.pos[2] + tg * d[2]
        k = np.where((np.floor(gx) + np.floor(gz)) % 2 == 0, 0.9, 1.0)
        img[hit] = (np.array(ground, float)[None, :] * k[hit][:, None])
        zb[hit] = 1.0 / tg[hit]
    for pts, n, uvr, tex in faces:
        cen = [sum(p[k] for p in pts) / 4 for k in range(3)]
        if CP.dot(n, CP.sub(cen, cam.pos)) >= 0:
            continue
        shade = 0.62 + 0.38 * abs(CP.dot(CP.norm(n), CP.LIGHT))
        if clip:
            poly = near_clip(cam, pts)
            if len(poly) < 3:
                continue
            pp = [cam.project(p) for p, _ in poly]
            if any(p is None for p in pp):
                continue
            for i in range(1, len(poly) - 1):
                ztri(img, zb, [pp[0][:2], pp[i][:2], pp[i + 1][:2]], [pp[0][2], pp[i][2], pp[i + 1][2]],
                     [poly[0][1], poly[i][1], poly[i + 1][1]], uvr, tex, shade)
            continue
        pp = [cam.project(p) for p in pts]
        if any(p is None for p in pp):
            continue
        A = ((0, 0), (1, 0), (1, 1), (0, 1))
        for i, j, k2 in ((0, 1, 2), (0, 2, 3)):
            ztri(img, zb, [pp[i][:2], pp[j][:2], pp[k2][:2]], [pp[i][2], pp[j][2], pp[k2][2]], [A[i], A[j], A[k2]],
                 uvr, tex, shade)
    out = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))
    return (out, zb) if depth else out


def gtri(img, zb, P, Z, A, uvr, tex):
    h, w = zb.shape
    xs, ys = [p[0] for p in P], [p[1] for p in P]
    x0, x1 = max(0, int(math.floor(min(xs)))), min(w - 1, int(math.ceil(max(xs))))
    y0, y1 = max(0, int(math.floor(min(ys)))), min(h - 1, int(math.ceil(max(ys))))
    if x0 > x1 or y0 > y1:
        return
    (ax, ay), (bx, by), (cx, cy) = P
    area = (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)
    if abs(area) < 1e-9:
        return
    X, Y = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
    w0 = ((bx - X) * (cy - Y) - (by - Y) * (cx - X)) / area
    w1 = ((cx - X) * (ay - Y) - (cy - Y) * (ax - X)) / area
    w2 = 1.0 - w0 - w1
    m = (w0 >= -1e-7) & (w1 >= -1e-7) & (w2 >= -1e-7)
    iz = w0 / Z[0] + w1 / Z[1] + w2 / Z[2]
    m &= iz > zb[y0:y1 + 1, x0:x1 + 1]
    if not m.any():
        return
    a = np.clip((w0 * A[0][0] / Z[0] + w1 * A[1][0] / Z[1] + w2 * A[2][0] / Z[2]) / iz, 0, 0.99999)
    b = np.clip((w0 * A[0][1] / Z[0] + w1 * A[1][1] / Z[1] + w2 * A[2][1] / Z[2]) / iz, 0, 0.99999)
    u, v, uw, vh = uvr
    th, tw = tex.shape[:2]
    col = tex[np.clip(np.floor(v + b * vh).astype(int), 0, th - 1), np.clip(np.floor(u + a * uw).astype(int), 0, tw - 1)]
    al = col[..., 3:4] / 255.0
    reg = img[y0:y1 + 1, x0:x1 + 1]
    mix_ = reg * (1 - al) + col[..., :3] * al
    reg[m] = mix_[m]


def zglow(base, zb, cam, faces):
    img = np.asarray(base, float).copy()
    order = []
    for pts, n, uvr, tex in faces:
        cen = [sum(p[k] for p in pts) / 4 for k in range(3)]
        order.append((CP.dot(CP.sub(cen, cam.pos), cam.fwd), pts, uvr, tex))
    A = ((0, 0), (1, 0), (1, 1), (0, 1))
    for _, pts, uvr, tex in sorted(order, key=lambda o: -o[0]):
        pp = [cam.project(p) for p in pts]
        if any(p is None for p in pp):
            continue
        for i, j, k2 in ((0, 1, 2), (0, 2, 3)):
            gtri(img, zb, [pp[i][:2], pp[j][:2], pp[k2][:2]], [pp[i][2], pp[j][2], pp[k2][2]], [A[i], A[j], A[k2]], uvr, tex)
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))


def leak_pixels(img):
    px = img.convert("RGB").load()
    w, h = img.size
    return sum(1 for x in range(w) for y in range(h) if px[x, y][0] > 120 and px[x, y][2] > 120 and px[x, y][1] < 60)


LEAK_VIEWS = {"front": ((0.3, 1.2, -3.2), (0, 1.0, 0)), "back": ((0.3, 1.3, 3.4), (0, 1.0, 0)),
              "left": ((3.4, 1.2, 0.2), (0, 1.0, 0)), "right": ((-3.4, 1.2, 0.2), (0, 1.0, 0)),
              "above": ((0.4, 4.2, -1.2), (0, 1.0, 0)), "below": ((0.5, 0.15, -2.6), (0, 1.2, 0)),
              "front 3/4": ((-2.3, 1.5, -2.3), (0, 1.0, 0)), "back 3/4": ((2.3, 1.6, 2.3), (0, 1.0, 0))}
LEAK_POSES = [None, "walk", "attack", "look down", "look up", "turn head", "sneak", "arms up"]


def leak_check(path, step=1, fruit="seiryu"):
    poses = LEAK_POSES + [t for _, t in GEAR[fruit][4]]
    jobs = [(f"{pose} / {view}", cam, pose, "shell", step, (220, 220), fruit) for pose in poses
            for view, cam in LEAK_VIEWS.items()]
    with Pool(min(4, cpu_count())) as pool:
        frames = pool.map(hybrid_job, jobs)
    worst = []
    for (img, name) in frames:
        n = leak_pixels(img)
        if n:
            worst.append((n, name, img))
    worst.sort(key=lambda w: -w[0])
    for n, name, _ in worst:
        print(f"{n:6d}  {name}")
    print(f"views with skin showing: {len(worst)} of {len(frames)}")
    if worst:
        sheet([(img, f"{n} {name}") for n, name, img in worst[:16]], 4).save(path)


def hybrid_sheet(path, skin, step=1, fruit="seiryu"):
    front, back = ((0.6, 1.4, -3.6), (0, 1.1, 0)), ((0.8, 1.6, 3.8), (0, 0.9, 0))
    side, three = ((3.8, 1.3, 0.4), (0, 1.0, 0.3)), ((-2.6, 2.2, 2.8), (0, 0.9, 0.2))
    face = ((0.35, 1.75, -1.5), (0, 1.62, 0))
    roar = ((1.6, 1.6, -3.4), (0, 1.0, 0))
    jobs = [("front", front, None), ("back", back, None), ("side", side, None), ("3/4 back", three, None),
            ("face", face, None), ("face 3/4", ((-1.0, 1.8, -1.2), (0, 1.62, 0)), None),
            ("front 3/4", ((-2.4, 1.6, -2.6), (0, 1.0, 0)), None), ("from above", ((0.6, 4.0, -1.6), (0, 1.0, 0)), None),
            *[(label, roar, t) for label, t in GEAR[fruit][4]], ("walking", ((-2.8, 1.5, -2.6), (0, 1.0, 0)), "walk"),
            ("attacking", ((-2.4, 1.7, -3.0), (0, 1.1, 0)), "attack"), ("looking down", side, "look down"),
            ("sneaking", ((3.6, 1.4, -1.2), (0, 0.9, 0.3)), "sneak"),
            ("next to a player", ((0.7, 1.6, -4.6), (0.7, 1.1, 0)), None)]
    if fruit == "sun":
        jobs.insert(6, ("face laughing", face, None))
    jobs = [j + (skin, step, (320, 300), fruit) for j in jobs]
    with Pool(min(4, cpu_count())) as pool:
        frames = pool.map(hybrid_job, jobs)
    sheet(frames, 4).save(path)


def fx_sheet(path):
    t = CP.load_geo(RP / "models/entity/tatsumaki.geo.json", RP / "textures/entity/truepiece/tatsumaki.png")
    k = CP.load_geo(RP / "models/entity/kaifu.geo.json", RP / "textures/entity/truepiece/kaifu.png")
    frames = []
    for name, model, cam, sc in (("tatsumaki", t, ((9, 5, -9), (0, 3.5, 0)), 1.0),
                                 ("kaifu top", k, ((0.1, 4, 0.2), (0, 0.5, 0)), 1.0),
                                 ("kaifu front", k, ((1.2, 1.2, -3.2), (0, 0.5, 0)), 1.0)):
        quads = CP.model_quads(model, None, 0, place(k=sc))
        quads = [(p, c, f, max(a, 200)) for p, c, f, a in quads]
        c = CP.Camera(cam[0], cam[1], 320, 300, 60)
        frames.append((CP.render(c, [quads], sky=((60, 80, 110), (120, 140, 170)), ground=(70, 110, 70)), name))
    sheet(frames, 3).save(path)


ITEM_PIVOT = (-6.0, 15.0, 1.0)


def held_quads(fid, arm_xf, place, scale):
    geo, a = MN.book_geometry() if fid == "logbook" else FM.held_geometry(fid)
    bones = geo.json()["minecraft:geometry"][0]["bones"]
    hold = FM.held_animations()["animation.truepiece.held.third"]["bones"]
    rot, pos = hold["item"]["rotation"], hold["item"]["position"]
    m = AP.rot_matrix(*rot)

    def to_world(q):
        r = AP.apply(m, (q[0], q[1] - 24, q[2]))
        return arm_xf((r[0] - pos[0] + ITEM_PIVOT[0], r[1] + pos[1] + ITEM_PIVOT[1], r[2] + pos[2] + ITEM_PIVOT[2]))
    pose = {"base": {"rotation": hold["base"]["rotation"]}}
    if fid == "logbook":
        pose["obj"] = {"rotation": list(MN.BOOK_TILT)}
    out = []
    for quad, col in TK.geo_quads(bones, a.img, pose=pose, xform=to_world):
        out.append(([place(q, scale) for q in quad], col[:3], "north", 255))
    return out


def fruit_sheet(path, skin, fid="fruit_seiryu"):
    body = CP.humanoid(skin)
    body.bones.append({"name": "rightItem", "parent": "rightArm", "pivot": list(ITEM_PIVOT), "cubes": []})
    anim = {"bones": {"rightArm": {"rotation": [-18.0, 0.0, 0.0]}}}
    xf = CP.bone_xforms(body, anim, 0)
    pl = place()
    layers = CP.model_quads(body, anim, 0, pl) + held_quads(fid, xf["rightItem"], pl, body.scale)
    frames = []
    for name, cam in (("front 3/4", ((-1.4, 1.5, -2.6), (-0.25, 0.85, 0))), ("right side", ((-3.0, 1.1, -0.2), (-0.3, 0.8, -0.2))),
                      ("hand close", ((-1.1, 1.05, -1.3), (-0.38, 0.7, -0.2))), ("back 3/4", ((-1.6, 1.6, 2.4), (-0.3, 0.8, 0)))):
        c = CP.Camera(cam[0], cam[1], 300, 300, 50)
        frames.append((CP.render(c, [layers], sky=((120, 170, 220), (200, 225, 245)), ground=(70, 110, 70)), name))
    if fid == "logbook":
        sheet(frames, 2).save(path)
        return
    geo, a = FM.drop_geometry(fid)
    bones = geo.json()["minecraft:geometry"][0]["bones"]
    for name, t, cam in (("drop", 0.0, ((1.2, 0.9, -1.6), (0, 0.3, 0))), ("drop, later", 0.9, ((1.2, 0.9, -1.6), (0, 0.3, 0)))):
        fl = FM.held_animations()["animation.truepiece.drop.float"]["bones"]["obj"]
        pose = {"obj": {"rotation": [0, t * 80, 0], "position": [0, __import__("math").sin(__import__("math").radians(t * 150)) * 0.9, 0]}}
        dq = [([pl(q, 1.4) for q in quad], col[:3], "north", 255) for quad, col in TK.geo_quads(bones, a.img, pose=pose)]
        c = CP.Camera(cam[0], cam[1], 300, 300, 50)
        frames.append((CP.render(c, [dq], sky=((120, 170, 220), (200, 225, 245)), ground=(70, 110, 70)), name))
    sheet(frames, 3).save(path)


def drops_sheet(path):
    from gen_drops import SCALE
    from gen_items import FRUITS

    def shadow(cx, cz, r, n=20):
        return [([(cx, 0.002, cz), (cx + r * math.cos(2 * math.pi * i / n), 0.002, cz + r * math.sin(2 * math.pi * i / n)),
                  (cx + r * math.cos(2 * math.pi * (i + 1) / n), 0.002, cz + r * math.sin(2 * math.pi * (i + 1) / n)),
                  (cx, 0.002, cz)], (20, 20, 20), "up", 120) for i in range(n)]

    def drop(fid, x, t):
        geo, a = FM.drop_geometry(fid)
        bones = geo.json()["minecraft:geometry"][0]["bones"]
        pose = {"obj": {"rotation": [0, t * 80, 0], "position": [0, math.sin(math.radians(t * 150)) * 0.9, 0]}}
        k = SCALE / 16.0
        return shadow(x, 0, 0.3) + [([(x + q[0] * k, q[1] * k, q[2] * k) for q in quad], col[:3], "north", 255)
                                    for quad, col in TK.geo_quads(bones, a.img, pose=pose)]
    sky, ground = ((120, 170, 220), (200, 225, 245)), (150, 150, 150)
    frames = []
    for fid in FRUITS:
        c = CP.Camera((0.8, 1.05, -1.15), (0, 0.25, 0), 300, 300, 50)
        frames.append((CP.render(c, [drop(fid, 0, 0.4)], sky=sky, ground=ground), fid))
    row = [q for i, fid in enumerate(FRUITS) for q in drop(fid, (i - (len(FRUITS) - 1) / 2) * 0.9, 0.3 * i)]
    c = CP.Camera((0, 2.4, -3.6), (0, 0.2, 0), 300, 300, 62)
    frames.append((CP.render(c, [row], sky=sky, ground=ground), "side by side"))
    sheet(frames, 3).save(path)


MOLANG = {"max": max, "min": min, "abs": abs, "_sin": lambda d: math.sin(math.radians(d)),
          "_cos": lambda d: math.cos(math.radians(d)), "_clamp": lambda x, a, b: max(a, min(b, x)),
          "_pow": lambda a, b: math.pow(a, b), "_mod": lambda a, b: math.fmod(a, b), "_sqrt": lambda x: math.sqrt(max(0.0, x)),
          "_floor": math.floor, "_exp": math.exp}


class Env(dict):
    def __missing__(self, key):
        return MOLANG.get(key, 0.0)


def molang(expr, env):
    if isinstance(expr, (int, float)):
        return float(expr)
    py = str(expr)
    for k, v in (("math.sin(", "_sin("), ("math.cos(", "_cos("), ("math.max(", "max("), ("math.min(", "min("),
                 ("math.abs(", "abs("), ("math.clamp(", "_clamp("), ("math.pow(", "_pow("), ("math.mod(", "_mod("),
                 ("math.sqrt(", "_sqrt("), ("math.floor(", "_floor("), ("math.exp(", "_exp("), ("q.life_time", "_lt"),
                 ("q.anim_time", "_at"), ("q.target_x_rotation", "_tx"), ("q.target_y_rotation", "_ty")):
        py = py.replace(k, v)
    py = py.replace("??", " or ")
    py = re.sub(r"\bthis\b", "_this", py)
    py = re.sub(r"\bv\.(\w+)", r"_v_\1", py)
    py = re.sub(r"\bq\.(\w+)", r"_q_\1", py)
    if "?" in py:
        cond, rest = py.split("?", 1)
        a, b = rest.split(":", 1)
        py = f"(({a}) if ({cond}) else ({b}))"
    py = re.sub(r"!(?!=)", " not ", py.replace("||", " or ").replace("&&", " and "))
    return float(eval(py, {"__builtins__": {}, **MOLANG}, env if isinstance(env, Env) else Env(env)))


def vec3(v):
    return v if isinstance(v, list) else [v, v, v]


def eval_chan(ch, t, env, base):
    def ev(vals):
        out = []
        for i, x in enumerate(vec3(vals)):
            env["_this"] = base[i]
            out.append(molang(x, env))
        return out
    if not isinstance(ch, dict):
        return ev(ch)
    keys = sorted((float(k), v) for k, v in ch.items())

    def side(v, s):
        return v[s] if isinstance(v, dict) else v
    if t <= keys[0][0]:
        return ev(side(keys[0][1], "post"))
    for (t0, a), (t1, b) in zip(keys, keys[1:]):
        if t0 <= t <= t1:
            u = (t - t0) / (t1 - t0) if t1 > t0 else 1
            return [x + (y - x) * u for x, y in zip(ev(side(a, "post")), ev(side(b, "pre")))]
    return ev(side(keys[-1][1], "post"))


def anim_pose(anims, env=None):
    pose = {}
    for anim, t in anims:
        if not anim:
            continue
        e = Env(env or {})
        e["_at"] = t
        w = molang(anim["blend_weight"], e) if "blend_weight" in anim else 1.0
        w *= molang(anim["also"], e) if "also" in anim else 1.0
        for bone, chs in anim.get("bones", {}).items():
            acc = pose.setdefault(bone, {"rotation": [0.0] * 3, "position": [0.0] * 3, "scale": [1.0] * 3})
            if chs.get("relative_to", {}).get("rotation") == "entity" and w > 0:
                acc["entity"] = True
            for name in ("rotation", "position", "scale"):
                if name not in chs:
                    continue
                vals = eval_chan(chs[name], t, e, acc[name])
                if name == "scale":
                    acc[name] = [a * (1 + (v - 1) * w) for a, v in zip(acc[name], vals)]
                else:
                    acc[name] = [a + v * w for a, v in zip(acc[name], vals)]
    return pose


def eval_bones(bones, env):
    return {b: {k: [molang(x, env) for x in v] for k, v in ch.items() if k in ("rotation", "position")}
            for b, ch in bones.items()}


BEAST_STATES = {"idle": {}, "walk 0": {"move": 1, "g": 0}, "walk 90": {"move": 1, "g": 90},
                "walk 180": {"move": 1, "g": 180}, "walk 270": {"move": 1, "g": 270}, "rear": {"rear": 1},
                "toss": {"toss": 1}, "charge": {"charge": 1, "move": 1, "g": 60}, "jump": {"air": 1}}


def beast_job(job):
    label, state, cam, size = job
    m = CP.load_geo(RP / "models/entity/reindeer.geo.json", RP / "textures/entity/truepiece/reindeer.png")
    env = {f"_v_{k}": 0.0 for k in ("g", "move", "rear", "toss", "charge", "air", "busy")}
    env["_lt"] = 1.3
    name, _, at = state.partition("@")
    env.update({f"_v_{k}": float(v) for k, v in BEAST_STATES.get(state, {}).items()})
    env["_v_busy"] = max(env["_v_rear"], env["_v_toss"], env["_v_charge"])
    poses = GH.BI.animations()
    anims = [({"loop": True, "bones": GH.walk_bones()}, 0.0), (poses["animation.truepiece.reindeer.stand"], 0.0)]
    if at:
        anims.append((poses[f"animation.truepiece.reindeer.{name}"], float(at)))
    fs = zfaces(m, bound_xforms(m, anims, 0, env=env), place())
    fs += zfaces(rider_model(SKIN_REF), bound_xforms(rider_model(SKIN_REF), None, 0), place((2.2, 0, 0))) if label.startswith("next to") else []
    c = CP.Camera(cam[0], cam[1], size[0], size[1], 50)
    return zrender(c, fs), label


SKIN_REF = str(HERE.parent.parent / "shinobi-addon/resource_pack/textures/entity/aegis/npc/chunin.png")


def furball_job(job):
    label, cam, size = job
    m = CP.load_geo(RP / "models/entity/furball.geo.json", RP / "textures/entity/truepiece/reindeer.png")
    fs = zfaces(m, bound_xforms(m, None, 0), place())
    if label.startswith("next to"):
        body = rider_model(SKIN_REF)
        fs += zfaces(body, bound_xforms(body, None, 0), place((2.6, 0, 0)))
    c = CP.Camera(cam[0], cam[1], size[0], size[1], 50)
    return zrender(c, fs), label


def beast_sheet(path):
    side, front, back = ((5.2, 1.6, -0.4), (0, 1.2, -0.3)), ((-3.0, 2.0, -4.2), (0, 1.3, -0.4)), ((3.2, 2.2, 4.4), (0, 1.3, 0))
    jobs = [("side, idle", "idle", side), ("front 3/4, idle", "idle", front), ("back 3/4", "idle", back),
            ("face", "idle", ((-1.2, 2.0, -3.2), (0, 1.7, -1.1))), ("walk 0", "walk 0", side), ("walk 90", "walk 90", side),
            ("walk 180", "walk 180", side), ("walk 270", "walk 270", side), ("rear (Hoof Quake)", "rear", side),
            ("toss (Antler Toss)", "toss", side), ("charge (Stampede)", "charge", front), ("jump", "jump", side),
            ("idle graze", "graze@1.3", side), ("idle graze, up", "graze@4.0", side), ("idle look", "look@1.0", front), ("idle look back", "look@3.0", front),
            ("idle paw, lift", "paw@0.4", side), ("idle paw, drag", "paw@0.85", side), ("idle shake", "shake@0.75", front), ("idle shake 2", "shake@0.9", front),
            ("from above", "idle", ((1.0, 5.4, -1.6), (0, 0.8, -0.2))), ("next to a player", "idle", ((1.2, 1.8, -5.6), (1.1, 1.2, 0)))]
    jobs = [j + ((320, 300),) for j in jobs]
    with Pool(min(4, cpu_count())) as pool:
        frames = pool.map(beast_job, jobs)
        frames += pool.map(furball_job, [("fur ball front", ((0.6, 1.6, -4.6), (0, 1.2, 0)), (320, 300)),
                                         ("fur ball 3/4 back", ((3.4, 2.4, 3.4), (0, 1.2, 0)), (320, 300)),
                                         ("next to a player", ((1.4, 1.8, -6.0), (1.3, 1.2, 0)), (320, 300))])
    sheet(frames, 4).save(path)


FP_EYE = 1.62
FP_VANILLA = {"bones": {"rightArm": {"position": [13.5, -10.0, 12.0], "rotation": [95.0, -45.0, 115.0]}}}
FP_GEAR = {"light": ("light_body", "pika_light", "pika", "animation.truepiece.light.body_fp"),
           "hybrid": ("hybrid_scales", "seiryu_hybrid", "hybrid", "animation.truepiece.hybrid.body_fp"),
           "dragon": ("dragon_body", "seiryu_dragon", "seiryu_dragon", "animation.truepiece.dragon.body_fp"),
           "heavy": ("heavy_body", "hito_heavy", None, None),
           "monster": ("monster_body", "hito_monster", "hito", "animation.truepiece.monster.body_fp"),
           "bound": ("bound_body", "nika_bound", "nika", "animation.truepiece.bound.first_person"),
           "sun": ("sun_body", "nika_sun", "nika", "animation.truepiece.sun.body_fp"),
           "golden": ("buddha_body", "daibutsu_golden", "daibutsu", "animation.truepiece.buddha.body_fp"),
           "great": ("buddha_great", "daibutsu_great", "daibutsu", "animation.truepiece.buddha.body_fp")}


def fp_job(job):
    label, names, t, fruit, size, left = job
    lib = json.loads((RP / "animations/truepiece_player.animation.json").read_text())["animations"]
    env = {"_v_is_first_person": 1.0}
    anims = [(FP_VANILLA, 0)] + [(lib[n] if isinstance(n, str) else n, t) for n in names]
    body = rider_model(SKIN_REF)
    arms = ("rightArm", "leftArm") if left else ("rightArm",)
    xf = bound_xforms(body, anims, 0, env=env)
    body.bones = [b if b["name"] in arms else dict(b, cubes=[]) for b in body.bones]
    pl = place()
    fs = zfaces(body, xf, pl)
    if fruit in FP_GEAR:
        geo, tex, file, fp = FP_GEAR[fruit]
        g = CP.load_geo(RP / f"models/entity/{geo}.geo.json", RP / f"textures/models/armor/truepiece/{tex}.png")
        g.scale = body.scale
        extra = [(json.loads((RP / f"animations/{file}.animation.json").read_text())["animations"][fp], 0)] if fp else []
        gx = bound_xforms(g, anims + extra, 0, xf, env, own=extra)
        fs += zfaces(g, gx, pl)
    c = CP.Camera((0, FP_EYE, 0), (0, FP_EYE, 1), size[0], size[1], 70)
    return zrender(c, fs, clip=True), label


FP_SETS = {
    "gura": [("gura_punch", (0.22, 0.32, 0.4), None), ("gura_crack", (0.22, 0.32, 0.45), None), ("gura_stomp", (0.3, 0.41, 0.6), None), ("gura_kabuto", (0.35, 0.46, 0.6), None),
             ("gura_shima", (0.35, 0.62, 1.0, 1.6), None), ("gura_kaishin", (0.4, 0.65, 0.9), None), ("gura_world", (0.7, 1.21, 1.5), None)],
    "pika": [("pika_beam", (0.15, 0.25, 0.29, 0.5), None), ("pika_kick", (0.1, 0.15, 0.22), None), ("pika_mirror", (0.15,), None),
             ("pika_land", (0.07,), None), ("pika_jewels", (0.2, 0.43, 0.51, 1.2), None), ("pika_flash", (0.18, 0.3), None),
             ("pika_glow", (0.3, 0.6), None), ("light_sword", (0.12, 0.17, 0.2, 0.4, 0.5, 0.55, 0.75, 0.85, 0.95), "light"),
             ("light_sun", (0.3, 1.1, 1.15), "light")],
    "seiryu": [("bolo", (0.08, 0.18, 0.7), None), ("kaifu", (0.06, 0.16), None), ("clouds", (0.06, 0.16, 0.6), None),
               ("bagua", (0.1, 0.3, 0.45), None), ("tatsumaki", (0.12, 0.24, 0.5), None), ("roar", (0.35, 0.7), "hybrid"),
               ("ragna_rise", (0.08, 0.3), "hybrid"), ("ragna_slam", (0.07,), "hybrid"), ("kamaitachi", (0.07, 0.17), "hybrid"),
               ("tail_spin", (0.06, 0.24, 0.42), "hybrid"), ("dragon_roar", (0.35, 0.7), "dragon"), ("dragon_breath", (0.5,), "dragon"),
               ("dragon_rake", (0.08, 0.2), "dragon"), ("dragon_whirl", (0.15, 0.35), "dragon")],
    "hito": [("cross", (0.12, 0.22), None), ("guard", (0.4,), None), ("leap", (0.12, 0.22), None), ("horn", (0.3,), None),
             ("scope", (0.5,), None), ("rumble", (0.15, 0.42, 0.7), None), ("heavy", (0.3, 0.45, 0.7), "heavy"),
             ("gong", (0.08, 0.15), "heavy"), ("roseo", (0.15, 0.7, 1.0), "heavy"), ("palm", (0.1, 0.2), "heavy"),
             ("monster_burst", (0.35, 0.7), "monster"), ("monster_smash", (0.3, 0.45), "monster"), ("monster_roar", (0.5,), "monster"),
             ("monster_rampage", (0.12, 0.25, 0.5, 0.75), "monster")],
    "nika": [("pistol.fp14", (0.12, 0.3, 0.4, 0.6), None), ("pistol.fp4", (0.4,), None), ("gatling.fp6", (0.2, 0.25, 0.3, 0.35), None),
             ("gatling.fp3", (0.2, 0.3), None), ("rocket.fp16", (0.25, 0.6, 0.85), None), ("bazooka.fp7", (0.2, 0.4), None),
             ("elephant", (0.4, 0.6), None), ("gear2", (0.4, 1.0), None), ("gear4", (0.4, 1.0), "bound"),
             ("kong.fp12", (0.3, 0.5), "bound"), ("culverin.fp16", (0.3, 0.45, 0.55), "bound"), ("leo.fp8", (0.3, 0.5), "bound"),
             ("gear5", (0.3, 0.8), "sun"), ("bajrang", (0.6, 0.9, 1.1), "sun"), ("thunder", (0.25, 0.45, 0.7), "sun"),
             ("toon", (0.2, 0.4), "sun")],
    "daibutsu": [("dai_palm", (0.12, 0.2), None), ("dai_clap", (0.2, 0.3), None), ("dai_rise", (0.3,), None), ("dai_slam", (0.08,), None),
                 ("dai_wave", (0.15, 0.28), None), ("dai_lotus", (0.5,), None), ("golden", (0.4, 1.1), "golden"),
                 ("dai_twin", (0.14, 0.24), "golden"), ("dai_barrage", (0.0, 0.25), "golden"), ("dai_roar", (0.25, 0.6), "golden"),
                 ("great_pray", (0.4,), "great"), ("great_palm", (0.3,), "great"), ("great_clap", (0.45,), "great"),
                 ("great_seal", (0.4, 0.55), "great")],
}


def fp_skills(path, fruit):
    jobs = [(f"{k} {t:.2f} s", [f"animation.truepiece.player.{k if '.fp' in k else k + '.fp'}"], t, gear, (400, 225), True)
            for k, ts, gear in FP_SETS[fruit] for t in ts]
    fp_sheet(path, jobs, 4)


def fp_sheet(path, jobs, cols=4):
    with Pool(min(4, cpu_count())) as pool:
        frames = pool.map(fp_job, jobs)
    sheet(frames, cols).save(path)


def anim_job(job):
    label, name, t, fruit, cam = job
    body = rider_model(SKIN_REF)
    anim = json.loads((RP / "animations/truepiece_player.animation.json").read_text())["animations"][name]
    xf = bound_xforms(body, anim, t)
    fs = zfaces(body, xf, place())
    if fruit:
        for g in gear_models(fruit):
            g.scale = body.scale
            shown = ("laugh",) if label.startswith("gear5") else ()
            g.bones = [dict(b, cubes=[]) if b["name"] in off_faces(shown) else b for b in g.bones]
            fs += zfaces(g, bound_xforms(g, anim, t, xf, own=[]), place())
    c = CP.Camera(cam[0], cam[1], 260, 260, 55)
    return zrender(c, fs), label


ANIM_SETS = {
    "gura": [("gura_punch", (0.22, 0.4)), ("gura_crack", (0.22, 0.45)), ("gura_stomp", (0.3, 0.6)), ("gura_kabuto", (0.35, 0.6)), ("gura_shima", (0.35, 1.0, 1.6)),
             ("gura_kaishin", (0.4, 0.9)), ("gura_world", (0.7, 1.5))],
    "seiryu": [("bolo", (0.08, 0.5)), ("kaifu", (0.06, 0.16)), ("clouds", (0.06, 0.16, 0.6)), ("bagua", (0.1, 0.3, 0.45)),
               ("tatsumaki", (0.12, 0.24, 0.5))],
    "hybrid": [("roar", (0.35, 0.7)), ("ragna_rise", (0.08, 0.3)), ("ragna_slam", (0.1,)), ("kamaitachi", (0.07, 0.2)),
               ("tail_spin", (0.15, 0.25, 0.35, 0.5))],
    "dragon": [("dragon_roar", (0.0, 0.35, 0.7, 1.0)), ("dragon_breath", (0.5, 0.6)), ("dragon_rake", (0.08, 0.2)),
               ("dragon_whirl", (0.12, 0.35, 0.45, 0.55))],
    "hito": [("cross", (0.12, 0.22)), ("leap", (0.12, 0.22)), ("guard", (0.4,)), ("horn", (0.3,)), ("scope", (0.3, 0.6)),
             ("rumble", (0.2, 0.42, 0.7))],
    "heavy": [("heavy", (0.3, 0.6)), ("gong", (0.08, 0.15)), ("roseo", (0.15, 0.6, 0.7, 1.0)), ("palm", (0.1, 0.2))],
    "nika": [("pistol", (0.12, 0.3)), ("gatling", (0.25, 0.35)), ("rocket", (0.2, 0.6)), ("bazooka", (0.16, 0.4)),
             ("gear2", (0.5, 1.0)), ("elephant", (0.4, 0.75))],
    "bound": [("bound_stance", (0.0, 0.4)), ("gear4", (0.4, 1.0)), ("kong", (0.3, 0.6)), ("culverin", (0.14, 0.6)),
              ("leo", (0.3, 0.6))],
    "sun": [("sun_stance", (0.0, 0.6, 1.2)), ("gear5", (0.3, 1.0)), ("bajrang", (0.6, 1.1)), ("thunder", (0.4, 0.75)),
            ("toon", (0.2, 0.5))],
    "daibutsu": [("golden", (0.5, 1.2)), ("dai_palm", (0.12, 0.3)), ("dai_clap", (0.2, 0.4)), ("dai_rise", (0.1, 0.5)),
                 ("dai_slam", (0.2,)), ("dai_wave", (0.15, 0.35)), ("dai_lotus", (0.5,)), ("dai_twin", (0.14, 0.35)),
                 ("dai_barrage", (0.0, 0.25)), ("dai_roar", (0.25, 0.7))],
}


ANIM_GEAR = {"seiryu": None, "hito": None, "gura": None, "heavy": "hito"}


def dragon_acts(path):
    side = ((-34, 14, 6), (0, 6, 9), 60)
    jobs = [(f"{k} {t} s", side, {"skill": k, "at": t, "fast": 0.3, "roar": k != "dragon_whirl"}, SKIN_REF, (480, 320))
            for k, ts in ANIM_SETS["dragon"] for t in ts]
    with Pool(min(4, cpu_count())) as pool:
        frames = pool.map(dragon_job, jobs)
    sheet(frames, 4).save(path)


def anim_sheet(path, fruit):
    if fruit == "hybrid":
        brute_sheet(path)
        return
    if fruit == "dragon":
        dragon_acts(path)
        return
    cam = ((-2.6, 1.6, -2.6), (0, 1.0, 0))
    side = ((-3.4, 1.4, 0.2), (0, 1.0, 0))
    gear = ANIM_GEAR[fruit] if fruit in ANIM_GEAR else fruit if fruit in GEAR else None
    jobs = []
    for short, times in ANIM_SETS.get(fruit, ANIM_SETS["hito"]):
        for t in times:
            jobs.append((f"{short} {t}s", f"animation.truepiece.player.{short}", t, gear,
                         side if short in ("leap", "rocket") else cam))
    with Pool(min(4, cpu_count())) as pool:
        frames = pool.map(anim_job, jobs)
    sheet(frames, 4).save(path)


def marker():
    bones = [{"name": "m", "pivot": [0, 0, 0], "cubes": [{"origin": [-1.5, -1.5, -1.5], "size": [3, 3, 3], "uv": [0, 0]}]}]
    return CP.Model(bones, Image.new("RGBA", (16, 16), (235, 40, 40, 255)), scale=1.0)


REACH_SETS = {
    "nika": [("pistol", 8, 8, (0.15, 0.3, 0.45, 0.62, 0.8)), ("pistol", 14, 14, (0.45,)), ("gatling", 5, 5, (0.2, 0.25, 0.3)),
             ("rocket", 12, 12, (0.2, 0.4, 0.6, 0.8)), ("bazooka", 5, 5, (0.2, 0.32, 0.45)), ("elephant", 0, 5, (0.3, 0.62, 0.85))],
    "bound": [("kong", 10, 10, (0.3, 0.45, 0.6)), ("culverin", 16, 16, (0.2, 0.45, 0.65)), ("leo", 6, 6, (0.3, 0.45, 0.6))],
    "sun": [("bajrang", 0, 4, (0.3, 0.5, 0.8, 0.9)), ("bajrang", 0, 18, (1.05, 1.3, 1.6)), ("thunder", 0, 0, (0.2, 0.45, 0.62)),
            ("toon", 0, 2, (0.2, 0.4, 0.6))],
}


def reach_cam(view, ext):
    if view == "top":
        return ((-1.2, ext * 0.75 + 4, -ext / 2 + 1.5), (0, 0.8, -ext / 2))
    if view == "34":
        return ((-3.2, 2.4, 2.8), (0, 1.3, -ext / 2))
    if view == "up":
        return ((-7.5, 4.6, -1.5), (0, 4.6, 0))
    if view == "close":
        return ((-1.6, 2.6, 1.6), (-0.3, 1.3, -0.6))
    return ((-(ext * 0.75 + 3.5), 1.8, -ext / 2 + 0.5), (0, 1.3, -ext / 2 + 0.5))


def reach_job(job):
    label, name, step, t, fruit, cam, look = job
    lib = json.loads((RP / "animations/truepiece_player.animation.json").read_text())["animations"]
    anims = [(lib[f"animation.truepiece.player.{name}"], t)]
    if step:
        anims.append((lib[f"animation.truepiece.player.{name}.r{step}"], t))
    env = Env({"_tx": look})
    body = rider_model(SKIN_REF)
    xf = bound_xforms(body, anims, t, env=env)
    fs = zfaces(body, xf, place())
    if fruit in GEAR:
        for g in gear_models(fruit):
            g.scale = body.scale
            g.bones = [dict(b, cubes=[]) if b["name"] in off_faces() else b for b in g.bones]
            fs += zfaces(g, bound_xforms(g, anims, t, xf, env, own=[]), place())
    if step:
        a = math.radians(look)
        m = marker()
        fs += zfaces(m, bound_xforms(m, None, 0), place((0, 1.62 - math.sin(a) * step, -math.cos(a) * step)))
    c = CP.Camera(cam[0], cam[1], 260, 260, 60)
    return zrender(c, fs), label


def reach_sheet(path, fruit):
    import gen_anims as GA
    jobs = []
    for name, step, ext, times in REACH_SETS.get(fruit, REACH_SETS["nika"]):
        side = "up" if name == "thunder" else "side"
        for t in times:
            jobs.append((f"{name} {'r' + str(step) + ' ' if step else ''}{t}s", name, step, t, fruit, reach_cam(side, ext), 0))
        if step:
            r = GA.REACH[name]
            hold = ((r["pump"][0] + 2) if "pump" in r else r["out"][1] + 1) / 20
            jobs.append((f"{name} r{step} top", name, step, hold, fruit, reach_cam("top", ext), 0))
            jobs.append((f"{name} r{step} behind", name, step, hold, fruit, reach_cam("34", ext), 0))
            jobs.append((f"{name} r{step} look up 30", name, step, hold, fruit, reach_cam("side", ext), -30))
            jobs.append((f"{name} r{step} shoulder", name, step, hold, fruit, reach_cam("close", ext), 0))
    with Pool(min(4, cpu_count())) as pool:
        frames = pool.map(reach_job, jobs)
    sheet(frames, 4).save(path)


@lru_cache(maxsize=None)
def film():
    s = (HERE.parent / "behavior_pack/scripts/awakening_shots.js").read_text()
    return json.loads(s[s.index("{"):s.rindex("}") + 1])


@lru_cache(maxsize=None)
def anim_lib(name):
    return json.loads((RP / f"animations/{name}.animation.json").read_text())["animations"]


def walked(wt):
    w = film()["walk"]
    return w["speed"] * min(w["to"] - w["from"], max(0.0, wt - w["from"]))


def cine_pt(v):
    f = v[0] + (walked(v[3]) if len(v) > 3 else 0.0)
    return (-v[1], v[2], -f)


def last(evs, t, pred=lambda e: True):
    found = [e for e in evs if e["t"] <= t + 1e-9 and pred(e)]
    return found[-1] if found else None


def cine_cam(t, size):
    s = last(film()["shots"], t)
    pos, look = cine_pt(s["pos"]), cine_pt(s["look"])
    if "to" in s:
        u = min(1.0, max(0.0, (t - s["t"] - 0.05) / max(0.05, s["ease"] - 0.05)))
        if not s.get("lin"):
            u = (1 - math.cos(math.pi * u)) / 2
        p1, l1 = cine_pt(s["to"]["pos"]), cine_pt(s["to"]["look"])
        pos = tuple(a + (b - a) * u for a, b in zip(pos, p1))
        look = tuple(a + (b - a) * u for a, b in zip(look, l1))
    return CP.Camera(pos, look, size[0], size[1], 60)


def cine_anims(t):
    lib = anim_lib("truepiece_player")
    base = last(film()["poses"], t, lambda e: not e.get("over"))
    a = lib[f"animation.truepiece.player.{base['anim']}"]
    at = t - base["t"]
    if a.get("loop") is True:
        at %= a["animation_length"]
    out = [(a, at)]
    over = last(film()["poses"], t, lambda e: e.get("over"))
    if over:
        o = lib[f"animation.truepiece.player.{over['anim']}"]
        if t - over["t"] <= o["animation_length"]:
            out.append((o, t - over["t"]))
    return out, base["anim"]


CINE_FX = {"wisp": ((235, 225, 255), 0.12, 1.0), "haki": ((190, 25, 40), 0.25, 0.8), "steam": ((245, 245, 245), 0.35, 1.2),
           "ember": ((255, 150, 40), 0.15, 1.0), "smoke": ((110, 110, 115), 0.5, 1.5), "twinkle": ((255, 240, 150), 0.12, 1.0),
           "swirl": ((255, 140, 200), 0.8, 1.0), "moon": ((250, 245, 215), 0.5, 0.0), "pow": ((255, 230, 90), 0.9, 0.5),
           "ring": ((255, 255, 255), 1.2, 0.8)}


def cine_overlay(img, cam, t):
    d = ImageDraw.Draw(img, "RGBA")
    for e in film()["fx"]:
        col, rad, life = CINE_FX.get(e["id"].split(":")[1], ((255, 0, 255), 0.2, 1.0))
        vars_ = e.get("vars", {})
        if e["id"].endswith("moon"):
            life, rad = vars_.get("time", 9.0), vars_.get("size", 7.0)
        else:
            rad *= vars_.get("size", 1.0)
        if not e["t"] <= t <= e["t"] + life:
            continue
        pr = cam.project(cine_pt(e["at"]))
        if not pr:
            continue
        x, y, z = pr
        r = max(1.5, rad * cam.focal / z)
        a = 230 if e["id"].endswith("moon") else int(200 * (1 - (t - e["t"]) / max(life, 0.01)))
        d.ellipse((x - r, y - r, x + r, y + r), fill=col + (a,))
    for f in film()["fades"]:
        k = t - f["t"]
        if k < 0 or k > f["in"] + f["hold"] + f["out"]:
            continue
        a = k / f["in"] if k < f["in"] else 1.0 if k < f["in"] + f["hold"] else 1 - (k - f["in"] - f["hold"]) / max(f["out"], 1e-6)
        d.rectangle((0, 0, img.width, img.height), fill=tuple(int(c * 255) for c in f["color"]) + (int(255 * max(0, min(1, a))),))
    for ti in film()["titles"]:
        if ti["t"] <= t <= ti["t"] + ti["fin"] + ti["stay"] + ti["fout"]:
            text = re.sub("§.", "", ti["text"])
            font = cine_font(int(img.height * 0.22))
            w = d.textlength(text, font=font)
            d.text(((img.width - w) / 2, img.height * 0.3), text, font=font, fill=(255, 235, 120, 255), stroke_width=2, stroke_fill=(40, 20, 10, 255))
            if ti["sub"]:
                sub = re.sub("§.", "", ti["sub"])
                f2 = cine_font(int(img.height * 0.09))
                d.text(((img.width - d.textlength(sub, font=f2)) / 2, img.height * 0.58), sub, font=f2, fill=(255, 255, 255, 255))
    return img


@lru_cache(maxsize=None)
def cine_font(px):
    from PIL import ImageFont
    try:
        return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", px)
    except OSError:
        return ImageFont.load_default()


def cine_job(job):
    t, label, size = job
    body = rider_model(SKIN_REF)
    anims, name = cine_anims(t)
    env = Env({"_tx": 0.0, "_ty": 0.0, "_lt": t})
    xf = bound_xforms(body, anims, 0, env=env)
    pl = place(cine_pt(last(film()["moves"], t)["at"]))
    fs = zfaces(body, xf, pl)
    mood = last(film()["gear"], t, lambda e: "head" in e)
    dressed = last(film()["gear"], t, lambda e: e.get("body"))
    head, coat = gear_models("sun")
    lib = anim_lib("nika")
    for g, on, gan in ((head, mood, f"animation.truepiece.sun.{mood['head'] if mood else 'grin'}"), (coat, dressed, "animation.truepiece.sun.body")):
        if not on:
            continue
        g.scale = body.scale
        fs += zfaces(g, bound_xforms(g, [(lib[gan], t)], t, xf, env), pl)
    cam = cine_cam(t, size)
    img = cine_overlay(zrender(cam, fs), cam, t)
    return img, f"{label} {name}"


def cine_times(part):
    d = film()
    shots = d["shots"]
    out = []
    for i, s in enumerate(shots):
        end = shots[i + 1]["t"] if i + 1 < len(shots) else d["length"]
        if (s["t"] < d["split"]) != (part == "a"):
            continue
        out.append((min(s["t"] + 0.12, (s["t"] + end) / 2), f"#{i} {s['t']:.2f}"))
        if "to" in s and min(s["t"] + s["ease"], end - 0.05) - s["t"] > 0.6:
            out.append((min(s["t"] + s["ease"], end - 0.05), f"#{i}> {min(s['t'] + s['ease'], end - 0.05):.2f}"))
    return out


def cine_sheet(path, times=None, size=(320, 180)):
    jobs = []
    for part, suffix in (("a", ""), ("b", "_b")):
        ts = times if times is not None else cine_times(part)
        jobs.append(([(t, label, size) for t, label in ts], str(path).replace(".png", f"{suffix}.png")))
        if times is not None:
            break
    with Pool(min(4, cpu_count())) as pool:
        for js, out in jobs:
            sheet(pool.map(cine_job, js), 6).save(out)


WALK = {"bones": {"rightArm": {"rotation": ["-v.tcos0", 0, 0]}, "leftArm": {"rotation": ["v.tcos0", 0, 0]},
                  "rightLeg": {"rotation": ["v.tcos0 * 1.4", 0, 0]}, "leftLeg": {"rotation": ["v.tcos0 * -1.4", 0, 0]}}}
GIANTS = {"great": ("great_rise", "great", {"palm": "great_palm", "clap": "great_clap", "press": "great_seal",
                                            "rise": "great_pray"}),
          "monster": ("monster_rise", "monster", {"smash": "monster_smash", "roar": "monster_roar",
                                                  "rampage": "monster_rampage", "rise": "monster_burst"}),
          "seiryu": ("hybrid_rise", "hybrid", {"rise": "roar", **{k: k for k in ("roar", "ragna_rise", "ragna_slam", "kamaitachi", "tail_spin")}})}
SNARL = {"bones": {"jaw": {"rotation": [36, 0, 0]}}}


def giant_anims(kind, t, which="great"):
    rise, stance, poses = GIANTS[which]
    anims = json.loads((RP / "animations/truepiece_player.animation.json").read_text())["animations"]
    env = {"_v_gliding_speed_value": 1.0, "_q_modified_move_speed": 0.0, "_q_modified_distance_moved": 0.0, "_lt": 1.3}
    if kind == "walk":
        env.update(_q_modified_move_speed=0.6, _q_modified_distance_moved=t / (38.17 / 3))
    env["_v_tcos0"] = math.cos(math.radians(env["_q_modified_distance_moved"] * 38.17)) * env["_q_modified_move_speed"] * 57.3
    out = [(WALK, 0)]
    out.append((anims[f"animation.truepiece.player.{rise}"], t) if kind == "rise" else
               (anims[f"animation.truepiece.player.{stance}"], 0))
    if kind in poses:
        out.append((anims[f"animation.truepiece.player.{poses[kind]}"], t))
    return out, env


def giant_job(job):
    label, kind, t, cam, size, which = job
    body = rider_model(SKIN_REF)
    anims, env = giant_anims(kind, t, which)
    xf = bound_xforms(body, anims, 0, None, env)
    pl = place()
    fs = zfaces(body, xf, pl)
    snarl = [(SNARL, 0)] if which == "monster" and kind in GIANTS[which][2] else []
    for g in gear_models(which):
        g.scale = body.scale
        fs += zfaces(g, bound_xforms(g, anims + snarl, 0, xf, env, own=snarl), pl)
    if label.startswith("next to"):
        fs += zfaces(body, bound_xforms(body, None, 0), place((3.2 if which != "seiryu" else 2.2, 0, -1.0)))
    c = CP.Camera(cam[0], cam[1], size[0], size[1], 50)
    return zrender(c, fs), label


IDLE_GEAR = {"heavy": "hito", "bound": "bound", "sun": "sun", "golden": "daibutsu", "light": "light", "monster": "monster", "great": "great", "hybrid": "seiryu"}
IDLE_BUILD = {"monster": "monster", "great": "great", "hybrid": "hybrid"}
IDLE_CAMS = {"monster": (((-7.6, 4.4, -11.6), (0, 3.0, 0)), 50), "great": (((-7.8, 4.6, -12.0), (0, 3.3, 0)), 50), "hybrid": (((-4.0, 2.3, -5.6), (0, 1.7, 0)), 50)}


def idle_job(job):
    label, kind, name, t, cam, size = job
    lib = json.loads((RP / "animations/truepiece_player.animation.json").read_text())["animations"]
    env = {"_v_gliding_speed_value": 1.0, "_q_modified_move_speed": 0.0, "_q_modified_distance_moved": 0.0, "_lt": 1.3, "_v_tcos0": 0.0}
    names = ([(IDLE_BUILD[kind], 0)] if kind in IDLE_BUILD else []) + ([(f"{kind}_stance", 0)] if name != "stance" else []) + [(f"{kind}_{name}", t)]
    anims = [(lib[f"animation.truepiece.player.{n}"], at) for n, at in names]
    body = rider_model(SKIN_REF)
    xf = bound_xforms(body, anims, 0, None, env)
    fs = zfaces(body, xf, place())
    for g in gear_models(IDLE_GEAR[kind]):
        g.scale = body.scale
        shown = ("laugh",) if name in ("laugh", "dance") else ()
        g.bones = [dict(b, cubes=[]) if b["name"] in off_faces(shown) else b for b in g.bones]
        fs += zfaces(g, bound_xforms(g, anims, 0, xf, env, own=[]), place())
    c = CP.Camera(cam[0][0], cam[0][1], size[0], size[1], cam[1])
    return zrender(c, fs), label


def idle_moments(kind):
    GA = __import__("gen_anims")
    if kind == "hybrid":
        sets = {n: (ks, ln) for n, (ks, ln, _) in GA.HYBRID_IDLES.items()}
        rows = [("stance", 0.0), ("stance", 1.7)]
    elif kind == "dragon":
        sets = {n: (ks, ln) for n, (ks, ln, _) in GA.FI.DRAGON_GESTURES.items()}
        rows = [("stance", t) for t in (0.0, 1.5, 3.0, 4.5)]
    else:
        sets = {n: (g["keys"], g["length"]) for n, g in GA.FI.GESTURES[kind].items()}
        rows = [("stance", 0.0), ("stance", GA.FI.STANCES[kind][0][1][0] if kind in GA.FI.STANCES else 0.4)]
    for n, (ks, ln) in sets.items():
        last = None
        for t, _, p in ks[1:-1]:
            if p != last:
                rows.append((n, t))
            last = p
    return rows


def idle_sheet(path, kind, only=""):
    cam = IDLE_CAMS.get(kind, (((-2.5, 1.7, -3.0), (0, 1.05, 0)), 55))
    rows = [(n, t) for n, t in idle_moments(kind) if not only or n in only.split(",")]
    with Pool(min(4, cpu_count())) as pool:
        if kind == "dragon":
            side = ((-34, 14, 6), (0, 6, 9), 60)
            frames = pool.map(dragon_job, [(f"{n} {t} s", side, {"skill": f"dragon_{n}", "at": t, "fast": 0}, SKIN_REF, (420, 280)) for n, t in rows])
        else:
            frames = pool.map(idle_job, [(f"{n} {t} s", kind, n, t, cam, (230, 250)) for n, t in rows])
    sheet(frames, 4 if kind == "dragon" else 7).save(path)


def buddha_sheet(path):
    front = ((0.0, 4.0, -15.0), (0, 3.4, 0))
    three = ((-8.0, 4.6, -12.5), (0, 3.4, 0))
    side = ((-15.0, 4.0, 0.6), (0, 3.4, 0.2))
    jobs = [("front", "idle", 0, front), ("front 3/4", "idle", 0, three), ("side", "idle", 0, side),
            ("back", "idle", 0, ((0.0, 5.0, 15.0), (0, 3.6, 0))), ("back 3/4", "idle", 0, ((8.5, 5.5, 11.5), (0, 3.6, 0))),
            ("face", "idle", 0, ((-1.2, 5.0, -6.0), (0, 4.8, -1.0))), ("from above", "idle", 0, ((2.0, 13.0, -6.0), (0, 3.0, 0))),
            ("next to a player", "idle", 0, ((-2.0, 3.2, -14.0), (1.2, 3.0, 0))),
            ("rise 0.2 s", "rise", 0.2, three), ("rise 0.5 s", "rise", 0.5, three), ("rise 0.9 s", "rise", 0.9, three),
            ("rise 1.5 s", "rise", 1.5, three), ("walk 0", "walk", 0, side), ("walk 90", "walk", 90, side),
            ("walk 180", "walk", 180, three), ("walk 270", "walk", 270, front),
            ("palm wind-up", "palm", 0.18, three), ("palm push", "palm", 0.35, three), ("palm, side", "palm", 0.35, side),
            ("clap open", "clap", 0.3, front), ("clap", "clap", 0.5, three), ("press lift", "press", 0.38, side),
            ("press", "press", 0.6, side), ("press, front", "press", 0.6, front)]
    with Pool(min(4, cpu_count())) as pool:
        frames = pool.map(giant_job, [j + ((320, 300), "great") for j in jobs])
    sheet(frames, 4).save(path)


def brute_sheet(path):
    front, three = ((0.0, 1.9, -7.0), (0, 1.8, 0)), ((-4.0, 2.3, -5.6), (0, 1.7, 0))
    side, back = ((-7.0, 2.0, 0.6), (0, 1.7, 0.5)), ((2.2, 2.6, 7.0), (0, 1.6, 0.4))
    jobs = [("front", "idle", 0, front), ("front 3/4", "idle", 0, three), ("side", "idle", 0, side), ("back", "idle", 0, back),
            ("face", "idle", 0, ((-0.9, 2.95, -2.4), (0, 2.75, 0))), ("chest", "idle", 0, ((-1.4, 2.2, -3.4), (0, 2.0, 0))),
            ("feet", "idle", 0, ((-1.8, 1.0, -2.8), (0, 0.5, 0))), ("tail", "idle", 0, ((4.2, 2.0, 4.6), (0, 0.9, 1.4))),
            ("rise 0.15 s", "rise", 0.15, three), ("rise 0.35 s", "rise", 0.35, three), ("rise 0.7 s", "rise", 0.7, front),
            ("next to a player", "idle", 0, ((-1.5, 1.9, -7.2), (1.0, 1.7, 0))), ("walk 0", "walk", 0, side), ("walk 90", "walk", 90, side),
            ("walk 180", "walk", 180, three), ("walk 270", "walk", 270, front)]
    jobs += [(f"{k} {t} s", k, t, three) for k, ts in ANIM_SETS["hybrid"] for t in ts]
    with Pool(min(4, cpu_count())) as pool:
        frames = pool.map(giant_job, [j + ((400, 400), "seiryu") for j in jobs])
    sheet(frames, 6).save(path)


def monster_sheet(path):
    front = ((0.0, 4.0, -15.0), (0, 3.2, 0))
    three = ((-8.0, 4.6, -12.5), (0, 3.2, 0))
    side = ((-15.0, 4.0, 0.6), (0, 3.2, 0.2))
    jobs = [("front", "idle", 0, front), ("front 3/4", "idle", 0, three), ("side", "idle", 0, side),
            ("back", "idle", 0, ((0.0, 5.0, 15.0), (0, 3.4, 0))), ("back 3/4", "idle", 0, ((8.5, 5.5, 11.5), (0, 3.4, 0))),
            ("face", "idle", 0, ((-1.4, 4.7, -7.5), (0, 4.4, -1.2))), ("from above", "idle", 0, ((2.0, 13.0, -6.0), (0, 3.0, 0))),
            ("next to a player", "idle", 0, ((-2.0, 3.2, -14.0), (1.2, 3.0, 0))),
            ("rise 0.2 s", "rise", 0.2, three), ("rise 0.5 s", "rise", 0.5, three), ("rise 0.9 s", "rise", 0.9, three),
            ("rise 1.5 s", "rise", 1.5, three), ("walk 0", "walk", 0, side), ("walk 90", "walk", 90, side),
            ("walk 180", "walk", 180, three), ("walk 270", "walk", 270, front),
            ("smash: fists up", "smash", 0.31, side), ("smash: slam", "smash", 0.5, side), ("smash, front", "smash", 0.5, front),
            ("roar: inhale", "roar", 0.18, three), ("roar", "roar", 0.6, front), ("roar, side", "roar", 0.6, side),
            ("rampage: right swat", "rampage", 0.25, front), ("rampage: left swat", "rampage", 0.75, front)]
    with Pool(min(4, cpu_count())) as pool:
        frames = pool.map(giant_job, [j + ((320, 300), "monster") for j in jobs])
    sheet(frames, 4).save(path)


def dai_fx_job(job):
    label, which, t, pitch, cam = job
    if which == "ring":
        m = CP.load_geo(RP / "models/entity/shockwave.geo.json", RP / "textures/entity/truepiece/shockwave.png")
        bones = {"root": {"rotation": [pitch, 0, 0]},
                 "ring": {"scale": [1 + t * 9, max(0.0, 1.5 - t * 2.4), 1 + t * 9]}}
    else:
        m = CP.load_geo(RP / "models/entity/lotus.geo.json", RP / "textures/entity/truepiece/lotus.png")
        anims = json.loads((RP / "animations/daibutsu.animation.json").read_text())["animations"]
        bones = eval_bones(anims["animation.truepiece.lotus.bloom"]["bones"], {"_lt": t})
    fs = zfaces(m, bound_xforms(m, {"bones": bones}, 0), place((0, 0.6 if which == "ring" else 0, 0), 1.0))
    if label.endswith("with a player"):
        body = rider_model(SKIN_REF)
        fs += zfaces(body, bound_xforms(body, None, 0), place((1.4, 0, 0)))
    c = CP.Camera(cam[0], cam[1], 300, 260, 55)
    return zrender(c, fs), label


def dai_fx_sheet(path):
    slant = ((-2.6, 2.4, -3.0), (0, 0.4, 0))
    jobs = [(f"ground ring {t}s", "ring", t, 0, ((-4.0, 4.0, -5.0), (0, 0.4, 0))) for t in (0.0, 0.15, 0.35)]
    jobs += [(f"palm ring {t}s", "ring", t, 90, ((-3.6, 1.6, -4.6), (0, 0.6, 0))) for t in (0.05, 0.25)]
    jobs += [("palm ring from behind", "ring", 0.2, 90, ((0.6, 1.2, 4.0), (0, 0.6, 0)))]
    jobs += [(f"lotus {t}s", "lotus", t, 0, slant) for t in (0.0, 0.3, 0.9, 2.0)]
    jobs += [("lotus from above", "lotus", 2.0, 0, ((0.2, 3.6, -0.6), (0, 0, 0))),
             ("lotus with a player", "lotus", 2.0, 0, ((-3.0, 2.0, -4.0), (0.6, 0.6, 0)))]
    with Pool(min(4, cpu_count())) as pool:
        frames = pool.map(dai_fx_job, jobs)
    sheet(frames, 4).save(path)


def with_props(expr, props):
    if isinstance(expr, str):
        for k, v in props.items():
            expr = expr.replace(f"q.property('truepiece:{k}')", f"({v})")
    return expr


PIKA_FX = {"sun": "animation.truepiece.sun.blaze", "laser": "animation.truepiece.laser.fire"}


def pika_fx_job(job):
    label, which, t, props, cam = job
    anims = json.loads((RP / "animations/pika.animation.json").read_text())["animations"]
    m = CP.load_geo(RP / f"models/entity/{which}.geo.json", RP / "textures/entity/truepiece/pika_fx.png")
    bones = {b: {k: [molang(with_props(x, props), {"_lt": t}) for x in vec3(v)] for k, v in ch.items()}
             for b, ch in anims[PIKA_FX[which]]["bones"].items()}
    fs = zfaces(m, bound_xforms(m, {"bones": bones}, 0), place((0, 1.3, 0), props["size"]))
    if label.endswith("player"):
        body = rider_model(SKIN_REF)
        fs += zfaces(body, bound_xforms(body, None, 0), place((1.6, 0, 0.6)))
    c = CP.Camera(cam[0], cam[1], 300, 260, 55)
    return zrender(c, fs), label


def pika_fx_sheet(path):
    side = ((-5.0, 2.4, -5.5), (0, 1.3, 0))
    sun = {"size": 1.5}
    beam = {"size": 1.0, "pitch": 0.0, "len": 8.0}
    jobs = [(f"sun {t}s", "sun", t, sun, side) for t in (0.05, 0.15, 0.4, 1.2)]
    jobs += [("sun from above", "sun", 1.0, sun, ((0.4, 7.0, -1.6), (0, 1.3, 0))),
             ("sun with a player", "sun", 1.0, sun, ((-6.0, 2.6, -7.0), (0.8, 1.2, 0)))]
    jobs += [(f"laser {t}s", "laser", t, beam, ((-5.0, 2.2, -2.0), (0, 1.3, -4.0))) for t in (0.02, 0.15, 0.3)]
    jobs += [("laser aimed up 30", "laser", 0.05, dict(beam, pitch=-30.0), ((-6.0, 2.2, -2.0), (0, 2.5, -4.0))),
             ("laser down the barrel", "laser", 0.05, beam, ((0.8, 1.6, 1.8), (0, 1.3, -4.0))),
             ("laser with a player", "laser", 0.05, beam, ((-5.5, 2.4, -1.0), (0.8, 1.2, -3.0)))]
    with Pool(min(4, cpu_count())) as pool:
        frames = pool.map(pika_fx_job, jobs)
    sheet(frames, 4).save(path)


SWORD_CAMS = (("front", ((-2.2, 1.7, -3.2), (-0.1, 1.0, -0.4))), ("side", ((-3.8, 1.3, -0.6), (0.0, 0.9, -0.6))))
SWORD_RP = HERE.parent / "resource_pack"


@lru_cache(maxsize=None)
def sword_files(sid):
    bones = json.loads((SWORD_RP / "models/entity" / f"sword_{sid}.geo.json").read_text())["minecraft:geometry"][0]["bones"]
    tex = Image.open(SWORD_RP / "textures/models/truepiece" / f"sword_{sid}.png").convert("RGBA")
    anims = json.loads((SWORD_RP / "animations/truepiece_sword.animation.json").read_text())["animations"]
    return bones, tex, anims


def sword_glow(sid, t):
    path = SWORD_RP / "models/entity" / f"{sid}_haki.geo.json"
    if not path.exists():
        return None
    arcs = [b for b in json.loads(path.read_text())["minecraft:geometry"][0]["bones"]]
    on = {f"lt_arc{(int(t * 14) + k) % 4}" for k in (0, 1)}
    m = CP.Model([b if b["name"] in on else dict(b, cubes=[]) for b in arcs], Image.open(SWORD_RP / "textures/models/truepiece" / f"{sid}_haki.png").convert("RGBA"))
    m.scale = 0.9375
    return m


def sword_xforms(bones, body_xf, hold):
    rot, pos = hold
    m = AP.rot_matrix(*rot)

    def root(q):
        r = AP.apply(m, (q[0], q[1] - 24, q[2]))
        return body_xf["rightItem"]((r[0] + pos[0] + ITEM_PIVOT[0], r[1] + pos[1] + ITEM_PIVOT[1], r[2] + pos[2] + ITEM_PIVOT[2]))

    xf = {}
    for b in bones:
        n = b["name"]
        if n == "item":
            xf[n] = root
        elif n == "body":
            xf[n] = body_xf["body"]
        else:
            turn, piv, par = AP.rot_matrix(*b.get("rotation", [0, 0, 0])), b["pivot"], xf[b["parent"]]

            def child(q, turn=turn, piv=piv, par=par):
                r = AP.apply(turn, (q[0] - piv[0], q[1] - piv[1], q[2] - piv[2]))
                return par((r[0] + piv[0], r[1] + piv[1], r[2] + piv[2]))

            xf[n] = child
    return xf


def sword_job(job):
    sid, key, t, view = job
    bones, tex, anims = sword_files(sid)
    body = rider_model(SKIN_REF)
    if not any(b["name"] == "rightItem" for b in body.bones):
        body.bones.append({"name": "rightItem", "parent": "rightArm", "pivot": list(ITEM_PIVOT), "cubes": []})
    pl = place()
    fp = view == "fp"
    if fp:
        xf = bound_xforms(body, [(FP_VANILLA, 0), (anims[f"animation.truepiece.player.{key}.fp"], t)], 0, env={"_v_is_first_person": 1.0})
        body.bones = [b if b["name"] in ("rightArm", "leftArm") else dict(b, cubes=[]) for b in body.bones]
    else:
        xf = bound_xforms(body, [(anims[f"animation.truepiece.player.{key}"], t)], 0)
    sword = CP.Model([dict(b, cubes=[]) if b["name"] == "saya" and fp else b for b in bones], tex)
    sword.scale = 0.9375
    faces = zfaces(body, xf, pl) + zfaces(sword, sword_xforms(sword.bones, xf, GB.FP_HOLDS[sid] if fp else GB.THIRD_HOLD), pl)
    glow = sword_glow(sid, t)

    def shot(cam, **o):
        if not glow:
            return zrender(cam, faces, **o)
        img, zb = zrender(cam, faces, depth=True, **o)
        return zglow(img, zb, cam, zfaces(glow, sword_xforms(glow.bones, xf, GB.FP_HOLDS[sid] if fp else GB.THIRD_HOLD), pl))

    if fp:
        return shot(CP.Camera((0, FP_EYE, 0), (0, FP_EYE, 1), 320, 180, 70), clip=True), f"{key}.fp {t:.2f}"
    pos, at = dict(SWORD_CAMS)[view]
    return shot(CP.Camera(pos, at, 260, 260, 50)), f"{key} {t:.2f} {view}"


def sword_times(sid, only=None):
    sw = GB.SWORDS[sid]
    rows = [(f"{sw['anim']}_stance", 0.0)] if not only or "stance" in only else []
    for name, val in {**GB.ANIMS[sid], **GB.IDLES.get(sid, {})}.items():
        if name == "stance" or (only and name not in only):
            continue
        keys, _, length = val
        key = name if name.startswith(sw["anim"] + "_") else f"{sw['anim']}_{name}"
        for (t0, _, _), (t1, ease, _) in zip(keys, keys[1:]):
            if ease in ("out", "in"):
                rows.append((key, round((t0 + t1) / 2, 3)))
            if 0 < t1 < length and (ease != "lin" or t1 - t0 > 0.07):
                rows.append((key, t1))
    return rows


def sword_drop(sid):
    frames = []
    for geo, png, views in ((f"drop_{sid}", f"models/truepiece/sword_{sid}", ((1, 0.25, 0.0), (0.6, 0.5, -1), (0, 0, -1))),
                            ("slash", "entity/truepiece/slash", ((0, 1, 0.01), (0.5, 0.6, -1), (0, 0.15, -1)))):
        bones = json.loads((SWORD_RP / "models/entity" / f"{geo}.geo.json").read_text())["minecraft:geometry"][0]["bones"]
        quads = TK.geo_quads(bones, Image.open(SWORD_RP / "textures" / f"{png}.png").convert("RGBA"))
        for v in views:
            im = TK.render_quads(quads, 300, view=v, pad=0.05, ss=3)
            bg = Image.new("RGBA", im.size, (40, 44, 52, 255))
            bg.alpha_composite(im)
            frames.append((bg.convert("RGB"), f"{geo} {v}"))
    return frames


def sword_sheet(path, sid, only=None):
    rows = sword_times(sid, only)
    with Pool(min(4, cpu_count())) as pool:
        third = pool.map(sword_job, [(sid, k, t, v) for k, t in rows for v, _ in SWORD_CAMS])
        first = pool.map(sword_job, [(sid, k, t, "fp") for k, t in rows])
    out = Path(path)
    sheet(third, 8).save(out)
    sheet(first, 4).save(out.with_name(out.stem + "_fp" + out.suffix))
    sheet(sword_drop(sid), 3).save(out.with_name(out.stem + "_drop" + out.suffix))


KZ_GEO = RP / "models/entity/kizaru.geo.json"
KZ_TEX = RP / "textures/entity/truepiece/kizaru.png"
KZ_SCALE = 1.3
KZ_FRONT = ((0.5, 1.8, -5.6), (0, 1.45, 0))
KZ_SHOTS = [
    ("front", {}, KZ_FRONT),
    ("front 3/4", {}, ((-3.6, 2.0, -4.3), (0, 1.45, 0))),
    ("right side", {}, ((-5.6, 1.6, -0.2), (0, 1.45, 0))),
    ("left side", {}, ((5.6, 1.6, 0.3), (0, 1.45, 0))),
    ("back", {}, ((0.4, 1.9, 5.6), (0, 1.5, 0))),
    ("back 3/4", {}, ((3.8, 2.2, 4.2), (0, 1.5, 0))),
    ("face", {}, ((-0.9, 2.75, -2.2), (0, 2.6, 0))),
    ("face side", {}, ((-2.4, 2.7, -0.9), (0, 2.6, 0))),
    ("walk a", {"move": 1, "dist": 0.0}, KZ_FRONT),
    ("walk b, side", {"move": 1, "dist": 2.36}, ((-5.6, 1.6, -0.2), (0, 1.45, 0))),
    ("walk b, back", {"move": 1, "dist": 2.36}, ((0.4, 1.9, 5.6), (0, 1.5, 0))),
    ("kick", {"attack": 0.3}, ((-5.0, 1.6, -2.2), (0, 1.35, 0))),
    ("looks up 30", {"tx": -30}, ((-3.6, 2.0, -4.3), (0, 1.45, 0))),
    ("ready", {"alert": 1}, KZ_FRONT),
    ("ready 3/4", {"alert": 1}, ((-3.6, 2.0, -4.3), (0, 1.45, 0))),
    ("ready, walking", {"alert": 1, "move": 1, "dist": 2.36}, ((-3.6, 2.0, -4.3), (0, 1.45, 0))),
    ("ready, back", {"alert": 1}, ((3.8, 2.2, 4.2), (0, 1.5, 0))),
    ("idle glance", {"t": 6.0}, KZ_FRONT),
    ("idle glasses 1.2", {"play": ("glasses", 1.2)}, KZ_FRONT),
    ("idle glasses, side", {"play": ("glasses", 1.2)}, ((-5.0, 2.0, -2.2), (0, 1.6, 0))),
    ("idle goatee 0.65", {"play": ("goatee", 0.65)}, ((3.6, 2.0, -4.3), (0, 1.45, 0))),
    ("idle goatee 1.1", {"play": ("goatee", 1.1)}, KZ_FRONT),
    ("idle glint 1.0", {"play": ("glint", 1.0)}, KZ_FRONT),
    ("idle glint 1.9", {"play": ("glint", 1.9)}, ((3.6, 2.0, -4.3), (0, 1.45, 0))),
    ("idle glint 3.0", {"play": ("glint", 3.0)}, ((3.6, 2.0, -4.3), (0, 1.45, 0))),
    ("idle yawn 1.9", {"play": ("yawn", 1.9)}, KZ_FRONT),
    ("idle yawn 3.1", {"play": ("yawn", 3.1)}, ((-3.6, 2.0, -4.3), (0, 1.45, 0))),
    ("Pure Light, palm 1.0", {"mode": 1, "play": ("palm", 1.0)}, KZ_FRONT),
    ("Pure Light, palm 2.8", {"mode": 1, "play": ("palm", 2.8)}, ((3.6, 2.0, -4.3), (0, 1.45, 0))),
    ("Pure Light, ascend 2.0", {"mode": 1, "play": ("ascend", 2.0)}, KZ_FRONT),
    ("Pure Light", {"mode": 1}, ((-3.6, 2.0, -4.3), (0, 1.45, 0))),
    ("Pure Light, back", {"mode": 1}, ((3.8, 2.2, 4.2), (0, 1.5, 0))),
    ("orb", {"mode": 2}, ((-3.0, 1.8, -3.6), (0, 1.3, 0))),
    ("next to a player", {}, ((1.0, 1.8, -6.4), (0.9, 1.3, 0))),
    ("pika_beam 0.45", {"cast": 1, "pose": ("pika_beam", 0.45)}, ((-3.6, 2.0, -4.3), (0, 1.45, 0))),
    ("pika_jewels 1.0", {"cast": 1, "pose": ("pika_jewels", 1.0)}, ((-3.6, 2.0, -4.3), (0, 1.45, 0))),
    ("pika_flash 0.4", {"cast": 1, "pose": ("pika_flash", 0.4)}, ((-3.6, 2.0, -4.3), (0, 1.45, 0))),
    ("pika_kick 0.35", {"cast": 1, "pose": ("pika_kick", 0.35)}, ((-5.0, 1.6, -2.2), (0, 1.35, 0))),
    ("pika_mirror 0.3", {"cast": 1, "pose": ("pika_mirror", 0.3)}, ((-3.6, 2.0, -4.3), (0, 1.45, 0))),
    ("pika_glow 0.8", {"cast": 1, "mode": 1, "pose": ("pika_glow", 0.8)}, ((-3.6, 2.0, -4.3), (0, 1.45, 0))),
    ("light_sword 0.25", {"cast": 1, "mode": 1, "blade": 1, "pose": ("light_sword", 0.25)}, ((4.4, 2.2, -4.0), (0, 1.6, 0))),
    ("light_sword 0.75", {"cast": 1, "mode": 1, "blade": 1, "pose": ("light_sword", 0.75)}, ((4.4, 2.2, -4.0), (0, 1.6, 0))),
    ("light_sword 1.25", {"cast": 1, "mode": 1, "blade": 1, "pose": ("light_sword", 1.25)}, ((-4.4, 2.2, -4.0), (0, 1.6, 0))),
    ("light_sun 1.2", {"cast": 1, "mode": 1, "pose": ("light_sun", 1.2)}, ((-3.6, 2.0, -4.3), (0, 1.6, 0))),
]


def kizaru_parts(model, keep):
    m = CP.Model(model.bones, model.tex, scale=KZ_SCALE)
    m.bones = [b if keep(b["name"]) else dict(b, cubes=[]) for b in model.bones]
    return m


def kizaru_layers(st):
    import gen_kizaru as GKZ
    own = json.loads((RP / "animations/kizaru.animation.json").read_text())["animations"]
    cast, move, alert = float(st.get("cast", 0)), float(st.get("move", 0)), float(st.get("alert", 0))
    lit = 1.0 if st.get("mode") == 1 else 0.0
    side = GKZ.KZ.GESTURES[st["play"][0]][3] if "play" in st else ""
    hr, hl = float(st.get("hr", max(alert, lit, side == "r"))), float(st.get("hl", max(lit, side == "l")))
    env = {"_v_cast": cast, "_v_move": move, "_v_rest": 1 - move, "_v_alert": alert, "_v_lit": lit, "_v_hr": hr, "_v_hl": hl,
           "_v_pr": (1 - cast) * (1 - hr), "_v_pl": (1 - cast) * (1 - hl), "_lt": st.get("lt", 1.3),
           "_q_modified_distance_moved": st.get("dist", 0.0), "_v_attack_time": st.get("attack", 0.0),
           "_tx": float(st.get("tx", 0)), "_ty": float(st.get("ty", 0))}
    anims = [(own[f"animation.truepiece.kizaru.{n}"], st.get("t", 0.0) if n in GKZ.KZ.LOOPS else 0.0) for n in GKZ.LAYERS]
    if "play" in st:
        anims.append((own[f"animation.truepiece.kizaru.{st['play'][0]}"], st["play"][1]))
    if "pose" in st:
        lib = json.loads((RP / "animations/truepiece_player.animation.json").read_text())["animations"]
        anims.append((lib[f"animation.truepiece.player.{st['pose'][0]}"], st["pose"][1]))
    return anims, env


def kizaru_job(job):
    label, st, cam = job
    full = CP.load_geo(KZ_GEO, KZ_TEX)
    anims, env = kizaru_layers(st)
    mode, blade = st.get("mode", 0), st.get("blade", 0)
    solid = kizaru_parts(full, lambda n: not n.startswith("lt_") and mode != 2)
    glow = kizaru_parts(full, lambda n: (n.startswith("lt_aura") and mode == 1) or (n.startswith("lt_blade") and blade)
                        or (n.startswith("lt_orb") and mode == 2))
    xf = bound_xforms(solid, anims, 0.0, env=env)
    fs = zfaces(solid, xf, place())
    if label == "next to a player":
        body = rider_model(SKIN_REF)
        fs += zfaces(body, bound_xforms(body, None, 0), place((1.8, 0, 0)))
    c = CP.Camera(cam[0], cam[1], 300, 340, 50)
    img, zb = zrender(c, fs, depth=True)
    return zglow(img, zb, c, zfaces(glow, xf, place())), label


def kizaru_sheet(path, only=""):
    names = [n for n in only.split(",") if n]
    jobs = [j for j in KZ_SHOTS if not names or any(n in j[0] for n in names)]
    with Pool(min(4, cpu_count())) as pool:
        frames = pool.map(kizaru_job, jobs)
    sheet(frames, 4).save(path)


KD_FORMS = (("kaido", "textures/entity/truepiece/kaido.png"), ("kaido_hybrid", "textures/models/armor/truepiece/seiryu_hybrid.png"),
            ("kaido_dragon", "textures/models/armor/truepiece/seiryu_dragon.png"))
KD_FRONT = ((0.6, 2.3, -7.4), (0, 1.95, 0))
KD_34 = ((-4.8, 2.6, -5.6), (0, 1.95, 0))
KD_SIDE = ((-7.4, 2.1, -0.2), (0, 1.95, 0))
KD_BACK = ((0.5, 2.5, 7.4), (0, 1.95, 0))
KD_NEXT = ((1.3, 2.1, -8.6), (1.1, 1.7, 0))
KD_SKY = (0, 6.0, 0)
KD_DSIDE = ((-30, 9, 2), (0, 5.5, 7))
KD_D34 = ((-17, 10, -17), (0, 6, 3))
KD_SHOTS = [
    ("front", {}, KD_FRONT), ("front 3/4", {}, KD_34), ("right side", {}, KD_SIDE), ("back", {}, KD_BACK),
    ("face", {}, ((-0.9, 3.45, -2.3), (0, 3.3, 0))), ("walk a", {"move": 1, "dist": 0.0}, KD_34),
    ("walk b, side", {"move": 1, "dist": 2.36}, KD_SIDE), ("club raised", {"attack": 0.38}, KD_SIDE),
    ("club slam", {"attack": 0.6}, KD_34), ("looks down 30", {"tx": 30}, KD_34), ("next to a player", {}, KD_NEXT),
    ("ready", {"alert": 1}, KD_34), ("ready, side", {"alert": 1}, KD_SIDE), ("ready, running", {"alert": 1, "move": 1, "dist": 1.18}, KD_34),
    ("idle tap", {"play": [("kaido.tap", 0.45)]}, KD_34), ("idle plant", {"play": [("kaido.plant", 2.0)]}, KD_34),
    ("idle plant, scan", {"play": [("kaido.plant", 3.5)]}, KD_FRONT), ("idle beard", {"play": [("kaido.beard", 0.6)]}, KD_FRONT),
    ("idle laugh", {"play": [("kaido.laugh", 2.0)]}, KD_34),
    ("bolo 0.6", {"cast": 1, "pose": ("bolo", 0.6)}, KD_34), ("kaifu 0.2", {"cast": 1, "pose": ("kaifu", 0.2)}, KD_34),
    ("clouds 0.5", {"cast": 1, "pose": ("clouds", 0.5)}, KD_34), ("bagua 0.45", {"cast": 1, "pose": ("bagua", 0.45)}, KD_SIDE),
    ("tatsumaki 0.6", {"cast": 1, "pose": ("tatsumaki", 0.6)}, KD_34),
    ("hybrid", {"form": 1}, KD_FRONT), ("hybrid 3/4", {"form": 1}, KD_34), ("hybrid side", {"form": 1}, KD_SIDE),
    ("hybrid back", {"form": 1}, KD_BACK), ("hybrid walk", {"form": 1, "move": 1, "dist": 1.18}, KD_34),
    ("hybrid claw", {"form": 1, "attack": 0.55}, KD_34),
    *((f"hybrid idle {n}", {"form": 1, "play": [(f"player.hybrid_{n}", t)]}, KD_34)
      for n, t in (("neck", 0.6), ("claw", 1.4), ("loom", 2.6), ("flare", 1.4))), ("hybrid next to a player", {"form": 1}, KD_NEXT),
    ("ragna_slam 0.4", {"form": 1, "cast": 1, "pose": ("ragna_slam", 0.4)}, KD_34),
    ("kamaitachi 0.3", {"form": 1, "cast": 1, "pose": ("kamaitachi", 0.3)}, KD_34),
    ("tail_spin 0.4", {"form": 1, "cast": 1, "pose": ("tail_spin", 0.4)}, KD_34),
    ("dragon, side", {"form": 2, "at": KD_SKY}, KD_DSIDE), ("dragon, front 3/4", {"form": 2, "at": KD_SKY}, KD_D34),
    ("dragon idle rear", {"form": 2, "at": KD_SKY, "play": [("player.dragon_rear", 2.0)]}, KD_DSIDE),
    ("dragon idle gaze", {"form": 2, "at": KD_SKY, "play": [("player.dragon_gaze", 1.4)]}, KD_D34),
    ("dragon roar", {"form": 2, "jaw": 1, "at": KD_SKY}, ((-10, 8.5, -11), (0, 7.4, 0))),
    ("dragon rise 0.3", {"form": 2, "rise": 0.3, "at": KD_SKY}, KD_D34),
    ("dragon next to a player", {"form": 2, "at": KD_SKY, "next": (6, 0, -6)}, ((-6, 7, -26), (2, 4, 0))),
    ("dragon_breath 0.5", {"form": 2, "cast": 1, "jaw": 1, "pose": ("dragon_breath", 0.5), "at": KD_SKY}, KD_D34),
]


@lru_cache(maxsize=None)
def kaido_lib():
    lib = {}
    for f in ("kaido", "truepiece_player", "hybrid", "seiryu_dragon"):
        lib.update(json.loads((RP / f"animations/{f}.animation.json").read_text())["animations"])
    return lib


def kaido_job(job):
    import gen_kaido as GKD
    label, st, cam = job
    form = st.get("form", 0)
    geo, tex = KD_FORMS[form]
    full = CP.load_geo(RP / f"models/entity/{geo}.geo.json", RP / tex)
    m = CP.Model(full.bones, full.tex, scale=GKD.SIZE[GKD.FORMS[form]])
    lib = kaido_lib()
    move, cast, jaw = float(st.get("move", 0)), float(st.get("cast", 0)), float(st.get("jaw", 0))
    at = float(st.get("attack", 0.0))
    swing = 1.0 if at > 0 else 0.0
    env = {"_v_cast": cast, "_v_move": move, "_v_at": at, "_v_swing": swing, "_v_hold": (1 - cast) * (1 - swing), "_v_jaw": jaw, "_v_rest": 1 - move, "_v_alert": float(st.get("alert", 0)),
           "_v_form": float(form), "_v_gliding_speed_value": 1.0, "_v_tcos0": 0.0, "_lt": 1.3,
           "_q_modified_distance_moved": st.get("dist", 0.0), "_q_modified_move_speed": 0.6 * move,
           "_tx": float(st.get("tx", 0)), "_ty": float(st.get("ty", 0))}
    if form == 2:
        env.update(dragon_env(dict(st, roar=jaw)))
    anims = []
    for entry in GKD.STATES[GKD.FORMS[form]]:
        short, w = (entry, None) if isinstance(entry, str) else next(iter(entry.items()))
        a = lib[GKD.ANIMS[short]]
        if w:
            a = dict(a, blend_weight=a.get("blend_weight", "1"), also=w)
        anims.append((a, st.get("rise", 9.0) if short == "rise" else 0.0))
    if "pose" in st:
        name, t = st["pose"]
        anims.append((lib[f"animation.truepiece.player.{name}"], t))
    for name, t in st.get("play", ()):
        anims.append((lib[f"animation.truepiece.{name}"], t))
    xf = bound_xforms(m, anims, 0.0, env=env)
    fs = zfaces(m, xf, place(st.get("at", (0, 0, 0))))
    if "next to" in label:
        body = rider_model(SKIN_REF)
        fs += zfaces(body, bound_xforms(body, None, 0), place(st.get("next", (2.0, 0, 0))))
    c = CP.Camera(cam[0], cam[1], 320, 360, 50)
    return zrender(c, fs, clip=form == 2), label


def kaido_sheet(path, only=""):
    names = [n for n in only.split(",") if n]
    jobs = [j for j in KD_SHOTS if not names or any(n in j[0] for n in names)]
    with Pool(min(4, cpu_count())) as pool:
        frames = pool.map(kaido_job, jobs, chunksize=1)
    sheet(frames, 4).save(path)


SEA = (38, 96, 132)
SHIP_RIDE = {"bones": {"rightArm": {"rotation": [-36, 0, 0]}, "leftArm": {"rotation": [-36, 0, 0]},
                       "rightLeg": {"rotation": [-81, 18, 0]}, "leftLeg": {"rotation": [-81, -18, 0]}}}
SHIP_BIG = (640, 440)
SHIP_SHOTS = [
    ("starboard side", {}, ((-15.0, 3.6, -0.5), (0, 3.3, -0.8), 45)),
    ("port bow, sailing", {"run": 0.7}, ((9.5, 5.0, -12.5), (0, 3.0, -0.6), 48)),
    ("from behind, turning right", {"run": 1.0, "helm": 0.8}, ((0.8, 5.6, 14.5), (0, 3.3, 0), 48)),
    ("front, full speed", {"run": 1.0, "t": 2.3}, ((-1.5, 3.4, -16.5), (0, 3.6, 0), 45)),
    ("the captain's view", {"run": 0.6, "me": 0}, ((0, 2.87, 2.5), (0, 2.6, -6), 70)),
    ("the captain's camera", {"run": 1.0}, ((0, 5.0, 11.8), (0, 2.9, 2.5), 70)),
    ("captain at the wheel", {"run": 0.5}, ((-2.9, 3.4, -0.2), (0, 2.3, 2.6), 60)),
    ("captain turning right", {"run": 0.7, "helm": 1.0}, ((2.6, 3.5, -0.1), (0, 2.3, 2.6), 60)),
    ("a crew member's view", {"run": 0.6, "me": 1}, ((-0.75, 2.4, 0.7), (0.6, 2.6, -6), 70)),
    ("the crew", {}, ((-3.8, 3.4, -3.2), (0.2, 1.7, 0.6), 60)),
    ("engravings", {"empty": 1}, ((-4.6, 1.7, 0.4), (0, 1.0, 0.2), 55)),
    ("the narwhal", {"empty": 1}, ((-4.4, 2.2, -8.4), (0, 1.3, -4.6), 50)),
    ("the stern", {}, ((1.4, 2.4, 7.6), (0, 1.6, 2.6), 55)),
    ("at night", {"run": 0.4, "day": 0.0}, ((8.6, 4.2, -11.5), (0, 2.8, -0.6), 48)),
    ("sails opening 30%", {"open": 0.3, "empty": 1}, ((-12.0, 4.6, -8.0), (0, 2.8, -0.6), 48)),
    ("sails opening 65%", {"open": 0.65, "empty": 1}, ((-12.0, 4.6, -8.0), (0, 2.8, -0.6), 48)),
]


@lru_cache(maxsize=None)
def ship_files():
    bones = json.loads((RP / f"models/entity/{SH.SHIP}.geo.json").read_text())["minecraft:geometry"][0]["bones"]
    tex = Image.open(RP / f"{SH.TEX}.png").convert("RGBA")
    anims = json.loads((RP / "animations/truepiece_ship.animation.json").read_text())["animations"]
    client = json.loads((RP / f"entity/{SH.SHIP}.entity.json").read_text())["minecraft:client_entity"]["description"]
    ride = json.loads((RP.parent / f"behavior_pack/entities/{SH.SHIP}.json").read_text())["minecraft:entity"]["components"]["minecraft:rideable"]
    return bones, tex, anims, client["scripts"]["pre_animation"], ride["seats"]


def ship_env(st, pre):
    env = Env({"_lt": float(st.get("t", 1.0)), "_q_time_of_day": float(st.get("day", 0.5)), "_v_is_first_person": 0.0})
    for line in pre:
        name, expr = line.rstrip(";").split(" = ", 1)
        key = name.replace("v.", "_v_")
        env[key] = float(st.get(name[2:], 1.0 if name == "v.open" else 0.0)) if "??" in expr else molang(expr, env)
    return env


def ship_job(job):
    label, st, (pos, at, fov), size = job
    bones, tex, anims, pre, seats = ship_files()
    env = ship_env(st, pre)
    lit = lambda b: b["name"].startswith("lt_")
    solid = CP.Model([dict(b, cubes=[] if lit(b) else b.get("cubes", [])) for b in bones], tex)
    glow = CP.Model([b if lit(b) else dict(b, cubes=[]) for b in bones], tex)
    sway = [(anims["animation.truepiece.ship.sail"], 0)]
    lift = -SH.WATER / 16
    pl = place((0, lift, 0))
    fs = zfaces(solid, bound_xforms(solid, sway, 0, env=env), pl)
    side = "helm" + ("_right" if st.get("helm", 0) > 0.4 else "_left" if st.get("helm", 0) < -0.4 else "")
    for i, seat in enumerate([] if st.get("empty") else seats):
        if i == st.get("me"):
            continue
        body = rider_model(SKIN_REF)
        pose = [(SHIP_RIDE, 0)] + ([(anims[f"animation.truepiece.player.{side}"], 0)] if i == 0 else [])
        x, y, z = seat["position"]
        fs += zfaces(body, bound_xforms(body, pose, 0, env=env), place((x, lift + y - 0.35, -z)))
    cam = CP.Camera(pos, at, size[0], size[1], fov)
    night = env["_v_night"]
    sky = tuple(tuple(int(c * (1 - 0.86 * night)) for c in s) for s in SKY)
    img, zb = zrender(cam, fs, sky=sky, ground=SEA, clip=True, depth=True)
    if night > 0:
        img = Image.fromarray((np.asarray(img, float) * (1 - 0.62 * night)).astype(np.uint8))
    return zglow(img, zb, cam, zfaces(glow, bound_xforms(glow, sway, 0, env=env), pl)), label


def ship_toy():
    tex = Image.open(RP / f"{SH.TOY_TEX}.png").convert("RGBA")
    big = tex.resize((tex.width * 4, tex.height * 4), Image.NEAREST)
    anims = json.loads((RP / "animations/truepiece_ship.animation.json").read_text())["animations"]
    env = Env({"_lt": 1.0})
    out = []
    bones = json.loads((RP / f"models/entity/held_{SH.ITEM}.geo.json").read_text())["minecraft:geometry"][0]["bones"]
    toy = CP.Model(bones, big)
    toy.scale = 0.9375
    for label, hold, cams in (("in hand", "third", (((-2.0, 1.5, -2.6), (-0.3, 0.95, -0.3), 45), ((-3.2, 1.6, 0.2), (-0.3, 0.95, -0.4), 40))),
                              ("in hand, first person", "first", (((0, FP_EYE, 0), (0, FP_EYE, 1), 70),))):
        fp = hold == "first"
        body = rider_model(SKIN_REF)
        body.bones.append({"name": "rightItem", "parent": "rightArm", "pivot": list(ITEM_PIVOT), "cubes": []})
        xf = bound_xforms(body, [(FP_VANILLA, 0)] if fp else [({"bones": {"rightArm": {"rotation": [-18, 0, 0]}}}, 0)], 0,
                          env={"_v_is_first_person": float(fp)})
        grip = anims["animation.truepiece.ship.toy_first"] if fp else FM.held_animations()["animation.truepiece.held.third"]
        rot, at = grip["bones"]["item"]["rotation"], grip["bones"]["item"]["position"]
        own = [(anims["animation.truepiece.ship.toy"], 0)] + ([] if fp else [(grip, 0)])
        m = AP.rot_matrix(*rot)

        def root(q, m=m, at=at, xf=xf):
            r = AP.apply(m, (q[0], q[1] - 24, q[2]))
            return xf["rightItem"]((r[0] + at[0] + ITEM_PIVOT[0], r[1] + at[1] + ITEM_PIVOT[1], r[2] + at[2] + ITEM_PIVOT[2]))
        if fp:
            body.bones = [b if b["name"] == "rightArm" else dict(b, cubes=[]) for b in body.bones]
        fs = zfaces(body, xf, place()) + zfaces(toy, bound_xforms(toy, own, 0, {"item": root}, env), place())
        for i, (pos, look, fov) in enumerate(cams):
            img = zrender(CP.Camera(pos, look, *SHIP_BIG, fov), fs, clip=True)
            out.append((img, label + ("" if not i else ", side")))
    bones = json.loads((RP / f"models/entity/drop_{SH.ITEM}.geo.json").read_text())["minecraft:geometry"][0]["bones"]
    drop = CP.Model(bones, big)
    fs = zfaces(drop, bound_xforms(drop, [(anims["animation.truepiece.ship.toy"], 0)], 0, env=env), place())
    out.append((zrender(CP.Camera((-1.5, 1.1, -1.7), (0, 0.42, 0), *SHIP_BIG, 45), fs), "dropped"))
    icon = Image.new("RGB", SHIP_BIG, (139, 139, 139))
    art = Image.open(RP / f"textures/items/truepiece/{SH.ITEM}.png").convert("RGBA") if (RP / f"textures/items/truepiece/{SH.ITEM}.png").exists() else None
    if art:
        for k, x in ((10, 30), (4, 380), (2, 540)):
            icon.paste(art.resize((32 * k, 32 * k), Image.NEAREST), (x, 60), art.resize((32 * k, 32 * k), Image.NEAREST))
    out.append((icon, "icon"))
    return out


def ship_sheet(path, only=""):
    names = [n for n in only.split(",") if n]
    jobs = [(label, st, cam, SHIP_BIG) for label, st, cam in SHIP_SHOTS if not names or any(n in label for n in names)]
    with Pool(min(4, cpu_count())) as pool:
        frames = pool.map(ship_job, jobs, chunksize=1)
    if not names or "toy" in names:
        frames += ship_toy()
    sheet(frames, 2 if names else 4).save(path)


SPOIL_CAMS = {"front": ((0.5, 1.4, -3.5), (0, 1.0, 0)), "back": ((-0.5, 1.5, 3.5), (0, 0.95, 0)), "side": ((-3.4, 1.3, 0.5), (0, 0.95, 0.2)),
              "front 3/4": ((-2.3, 1.6, -2.5), (0, 0.95, 0)), "back 3/4": ((2.3, 1.7, 2.5), (0, 0.9, 0.1)), "above": ((0.6, 3.6, 1.8), (0, 1.0, 0)),
              "hand": ((-1.9, 1.2, -1.9), (-0.35, 0.55, -0.1))}
SPOIL_SHOTS = [("front", "", {}), ("back", "", {}), ("side", "", {}), ("front 3/4", "", {}), ("back 3/4", "", {}), ("above", "", {}),
               ("side", "walk", {"move": 0.5, "g": 0}), ("back 3/4", "run", {"move": 1.0, "g": 0}), ("side", "run", {"move": 1.0, "g": 90}),
               ("back 3/4", "attack", {}), ("side", "sneak", {}), ("front", "arms up", {}), ("hand", "held", {}), ("side", "held", {}),
               ("fp", "held", {}), ("fp", "worn", {})]


def spoil_job(job):
    sid, view, state, st, t = job
    lib = json.loads((RP / "animations/spoils.animation.json").read_text())["animations"]
    own = lambda *names: [(lib[f"animation.truepiece.spoil.{n}"], t) for n in names]
    env = {"_q_modified_move_speed": st.get("move", 0.0), "_q_modified_distance_moved": st.get("g", 0) / 38.17, "_lt": t}
    body = rider_model(SKIN_REF)
    body = CP.Model([b for b in body.bones if b["name"] != "rightItem"] + [{"name": "rightItem", "parent": "rightArm", "pivot": list(ITEM_PIVOT), "cubes": []}],
                    body.tex, scale=body.scale)
    held, fp = state == "held", view == "fp"
    if state in ("walk", "run"):
        k = st["move"] * 57.3 * math.cos(math.radians(st["g"]))
        pose = {"rightArm": {"rotation": [-k, 0, 0]}, "leftArm": {"rotation": [k, 0, 0]}, "rightLeg": {"rotation": [k * 1.4, 0, 0]},
                "leftLeg": {"rotation": [-k * 1.4, 0, 0]}}
    else:
        pose = {"rightArm": {"rotation": [-18, 0, 0]}} if held else POSES.get(state, {})
    stance = [(FP_VANILLA, 0)] if fp else [({"bones": pose}, 0)]
    xf = bound_xforms(body, stance, 0)
    if fp:
        body.bones = [b if b["name"] == "rightArm" and not held else dict(b, cubes=[]) for b in body.bones]
    anims = own("worn", "plumes", *(("stow", "first" if fp else "swing") if held else ("empty",) + (("body_fp",) if fp else ())))
    g = CP.load_geo(RP / f"models/entity/spoil_{sid}.geo.json", RP / f"textures/models/armor/truepiece/{sid}.png")
    g.scale = body.scale
    pl = place()
    fs = zfaces(body, xf, pl) + zfaces(g, bound_xforms(g, anims, 0, xf, env=env, own=[]), pl)
    if fp:
        return zrender(CP.Camera((0, FP_EYE, 0), (0, FP_EYE, 1), 320, 200, 70), fs, clip=True), f"first person, {state}"
    cam = SPOIL_CAMS[view]
    return zrender(CP.Camera(cam[0], cam[1], 320, 300, 50), fs), f"{state or 'worn'}, {view}"


def spoil_drop(sid):
    from gen_spoils import DROP_SCALE, icon
    g = CP.load_geo(RP / f"models/entity/drop_{sid}.geo.json", RP / f"textures/models/armor/truepiece/{sid}.png")
    g.scale = DROP_SCALE
    frames = []
    for turn in (0, 160):
        fs = zfaces(g, bound_xforms(g, {"bones": {"obj": {"rotation": [0, turn, 0]}}}, 0), place())
        frames.append((zrender(CP.Camera((0.9, 1.1, -1.7), (0, 0.5, 0), 320, 300, 50), fs), f"dropped, {turn} degrees"))
    pic = Image.new("RGBA", (320, 300), (139, 139, 139, 255))
    im = icon(sid)
    pic.alpha_composite(im.resize((im.width * 8, im.height * 8), Image.NEAREST), (20, 10))
    return frames + [(pic.convert("RGB"), "icon")]


def spoil_sheet(path, only=""):
    from gen_spoils import SPOILS
    ids = [s for s in SPOILS if not only or s in only.split(",")]
    with Pool(min(4, cpu_count())) as pool:
        shots = pool.map(spoil_job, [(sid, v, s, st, 0.8) for sid in ids for v, s, st in SPOIL_SHOTS], chunksize=2)
    n = len(SPOIL_SHOTS)
    for i, sid in enumerate(ids):
        out = Path(path)
        sheet(shots[i * n:(i + 1) * n] + spoil_drop(sid), 5).save(out.with_name(f"{out.stem}_{sid}{out.suffix}"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=["dragon", "hybrid", "leaks", "fx", "fruit", "drops", "beast", "monster", "anims", "reach", "cine",
                                    "buddha", "daifx", "pikafx", "fp", "swords", "kizaru", "kaido", "ship", "spoils", "idles"])
    ap.add_argument("-o", "--out", required=True)
    ap.add_argument("--step", type=int, default=0)
    ap.add_argument("--times", default="")
    ap.add_argument("--only", default="")
    ap.add_argument("--fruit", choices=list(GEAR) + ["nika", "logbook", "dragon", "pika", "hybrid", "heavy", "golden", "gura"], default="seiryu")
    ap.add_argument("--sword", choices=list(GB.SWORDS), default="wado_ichimonji")
    ap.add_argument("--skin", default=str(HERE.parent.parent / "shinobi-addon/resource_pack/textures/entity/aegis/npc/chunin.png"))
    a = ap.parse_args()
    if a.what == "dragon":
        dragon_sheet(a.out, a.skin)
    elif a.what == "hybrid" and a.fruit == "seiryu":
        brute_sheet(a.out)
    elif a.what == "hybrid":
        hybrid_sheet(a.out, a.skin, a.step or 1, a.fruit)
    elif a.what == "leaks" and a.fruit == "dragon":
        dragon_leaks(a.out)
    elif a.what == "leaks":
        leak_check(a.out, a.step or 1, a.fruit)
    elif a.what == "beast":
        beast_sheet(a.out)
    elif a.what == "monster":
        monster_sheet(a.out)
    elif a.what == "buddha":
        buddha_sheet(a.out)
    elif a.what == "daifx":
        dai_fx_sheet(a.out)
    elif a.what == "fp":
        fp_skills(a.out, a.fruit)
    elif a.what == "pikafx":
        pika_fx_sheet(a.out)
    elif a.what == "anims":
        anim_sheet(a.out, a.fruit)
    elif a.what == "reach":
        reach_sheet(a.out, a.fruit)
    elif a.what == "cine":
        cine_sheet(a.out, [(float(t), f"{float(t):.2f}") for t in a.times.split(",")] if a.times else None)
    elif a.what == "drops":
        drops_sheet(a.out)
    elif a.what == "swords":
        sword_sheet(a.out, a.sword, a.only.split(",") if a.only else None)
    elif a.what == "kizaru":
        kizaru_sheet(a.out, a.only)
    elif a.what == "kaido":
        kaido_sheet(a.out, a.only)
    elif a.what == "ship":
        ship_sheet(a.out, a.only)
    elif a.what == "spoils":
        spoil_sheet(a.out, a.only)
    elif a.what == "idles":
        idle_sheet(a.out, a.fruit, a.only)
    elif a.what == "fruit":
        fruit_sheet(a.out, a.skin, "logbook" if a.fruit == "logbook" else f"fruit_{FRUIT_OF.get(a.fruit, a.fruit)}")
    else:
        fx_sheet(a.out)
    print("wrote", a.out)


if __name__ == "__main__":
    main()
