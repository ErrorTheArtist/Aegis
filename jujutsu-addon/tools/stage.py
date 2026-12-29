#!/usr/bin/env python3
import argparse
import json
import math
import os
import subprocess
import tempfile
import zlib
from multiprocessing import cpu_count, get_context
from pathlib import Path

import numpy as np
from PIL import Image

import gen_wheel as GW
import limitless_poses as LQ
import molang as M
import path_poses as PP
import view as V
from sculpt import NS, ROOT, RP

DT = 1 / 20
GROUNDS = {"minecraft:grass_block": (104, 146, 74), "minecraft:stone": (126, 126, 130), "minecraft:sand": (214, 200, 152)}
SKY = ((96, 142, 206), (190, 214, 236))
FOG = {}
LENS = [0.0, 0.0]
EYE = [0.0, 0.0, 0.0]
TRACE = {}
TEX, GEO, DOCS, PARTICLE = {}, {}, {}, {}


def picture(path):
    if path not in TEX:
        TEX[path] = np.asarray(Image.open(RP / f"{path}.png").convert("RGBA"))
    return TEX[path]


def docs():
    if DOCS:
        return DOCS
    DOCS.update(client={}, geo={}, anim={}, render={}, controller={})
    for p in (RP / "entity").rglob("*.json"):
        d = json.loads(p.read_text())["minecraft:client_entity"]["description"]
        DOCS["client"][d["identifier"]] = d
    for p in (RP / "models").rglob("*.json"):
        for g in json.loads(p.read_text())["minecraft:geometry"]:
            DOCS["geo"][g["description"]["identifier"]] = g
    for folder, kind, key in (("animations", "anim", "animations"), ("render_controllers", "render", "render_controllers"), ("animation_controllers", "controller", "animation_controllers")):
        for p in (RP / folder).rglob("*.json"):
            DOCS[kind].update(json.loads(p.read_text())[key])
    for p in (RP / "fogs").rglob("*.json"):
        f = json.loads(p.read_text())["minecraft:fog_settings"]
        FOG[f["description"]["identifier"]] = f["distance"]["air"]
    return DOCS


class Actor:
    def __init__(self, doc):
        self.doc, self.vars, self.flags = doc, V.Vars(), {}
        self.states = {}
        self.queries = {}
        self.run(doc["scripts"].get("initialize", []))

    def ask(self, name, *args):
        if name == "property":
            v = self.props[args[0]]
            return float(v) if not isinstance(v, bool) else (1.0 if v else 0.0)
        if name == "camera_rotation":
            return LENS[int(args[0])]
        if name == "distance_from_camera":
            return math.dist(self.at, EYE)
        return self.queries.get(name, 0.0)

    props = {}
    at = (0, 0, 0)

    def run(self, lines):
        for line in lines:
            if "property" in line and not self.props:
                continue
            M.run(line, self.vars, self.ask)

    def value(self, text):
        return M.run(text, self.vars, self.ask)

    def tick(self, ent):
        self.props, self.at = ent["props"], ent["at"]
        self.queries = {"life_time": ent["age"] * DT, "delta_time": DT, "has_target": 1.0, "anim_time": 0.0}
        self.run(self.doc["scripts"].get("pre_animation", []))


def matrix(ent):
    a = math.radians(ent["yaw"])
    c, s = math.cos(a), math.sin(a)
    m = np.array(((c, 0, s), (0, 1, 0), (-s, 0, c)))
    return m, np.array((ent["at"][0], ent["at"][1], -ent["at"][2]))


def quads(ent, actor):
    d = docs()
    doc = actor.doc
    env = V.Env({"vars": actor.vars})
    env.ask = actor.ask
    clips = []
    for a in doc["scripts"]["animate"]:
        (name, w), = a.items() if isinstance(a, dict) else ((a, 1),)
        full = doc["animations"][name]
        w = actor.value(w)
        if full in d["anim"]:
            anim = d["anim"][full]
            t = ent["age"] * DT
            clips.append((anim, min(t, anim.get("animation_length", 1e9)) if anim.get("loop") == "hold_on_last_frame" else t, w))
        elif full.endswith(".cast") and actor.vars["cast"] > 0:
            for n, st in d["controller"][full]["states"].items():
                if any(actor.value(k) for tr in d["controller"][full]["states"]["none"]["transitions"] for to, k in tr.items() if to == n):
                    anim = d["anim"][doc["animations"][st["animations"][0]]]
                    if actor.vars["t"] <= anim["animation_length"]:
                        clips.append((anim, actor.vars["t"], 1.0))
    scale = actor.value(doc["scripts"].get("scale", 1))
    turn, at = matrix(ent)
    out = []
    pose = None
    for rc in doc["render_controllers"]:
        (name, when), = rc.items() if isinstance(rc, dict) else ((rc, 1),)
        if not actor.value(when):
            continue
        r = d["render"][name]
        shape, tex = r["geometry"], r["textures"][0]
        if shape.startswith("Array."):
            array, index = shape.split("[", 1)
            names = r["arrays"]["geometries"][array]
            shape = names[int(actor.value(index[:-1])) % len(names)]
        geo = d["geo"][doc["geometry"][shape.split(".", 1)[1]]]
        if tex.startswith("Array."):
            array, index = tex.split("[", 1)
            names = r["arrays"]["textures"][array]
            tex = names[int(actor.value(index[:-1])) % len(names)]
        img = picture(doc["textures"][tex.split(".", 1)[1]])
        glow = doc["materials"][r["materials"][0]["*"].split(".", 1)[1]] == "entity_alphablend"
        pose = pose or V.pose(clips, env)
        shown = {}
        for part in r.get("part_visibility", []):
            for b, k in part.items():
                shown[b] = bool(actor.value(k)) if isinstance(k, str) else k
        bones = [b for b in geo["bones"] if shown.get(b["name"], shown.get("*", True))]
        xf = V.bones_at(geo["bones"], pose)
        for q, n, uv, t in V.faces(bones, xf, img, scale):
            w = q @ turn.T + at
            out.append((w, turn @ n, uv, t, "blend" if glow else "cut", (*at, id(r)), not r.get("ignore_lighting", False)))
    return out


def unit(v):
    n = np.linalg.norm(v, axis=-1, keepdims=True)
    return v / np.maximum(n, 1e-9)


class Effect:
    def __init__(self, pid):
        p = json.loads((RP / "particles" / f"{pid}.particle.json").read_text())["particle_effect"]
        self.c = p["components"]
        self.material = p["description"]["basic_render_parameters"]["material"]
        self.tex = picture(p["description"]["basic_render_parameters"]["texture"])

    def get(self, name, default=None):
        return self.c.get(f"minecraft:{name}", default)


def simulate(e, spec, age, seed):
    rng = np.random.default_rng(seed)
    base = V.Vars(spec["v"])
    ask = lambda *a: 0.0
    one = lambda x: M.run(x, base, ask)
    active = one(e.get("emitter_lifetime_once")["active_time"])
    if e.get("emitter_rate_instant"):
        births = np.zeros(int(one(e.get("emitter_rate_instant")["num_particles"])))
    else:
        rate = one(e.get("emitter_rate_steady")["spawn_rate"])
        births = np.arange(1, int(active * rate) + 1) / rate
    n = len(births)
    if not n:
        return None
    v = V.Vars({**base, **{f"particle_random_{i}": rng.random(n) for i in range(1, 5)}, "particle_age": np.zeros(n)})
    v["emitter_age"] = 0.0
    vec = lambda x: np.broadcast_to(np.asarray(M.run(x, v, ask, M.Vector), float), (n,)).copy()
    row = lambda xs: np.stack([vec(x) for x in xs], 1)
    life = vec(e.get("particle_lifetime_expression")["max_lifetime"])
    v["particle_lifetime"] = life
    kind = next(k for k in e.c if "emitter_shape" in k)
    s = e.c[kind]
    off = row(s.get("offset", [0, 0, 0]))
    r = vec(s.get("radius", 0))
    if kind.endswith("sphere"):
        d = unit(rng.normal(size=(n, 3)))
        p = d * (r if s.get("surface_only") else r * rng.random(n) ** (1 / 3))[:, None]
    elif kind.endswith("disc"):
        a = rng.random(n) * 2 * math.pi
        rr = r if s.get("surface_only") else r * np.sqrt(rng.random(n))
        p = np.stack([np.cos(a) * rr, np.zeros(n), np.sin(a) * rr], 1)
        d = unit(p)
    else:
        p, d = np.zeros((n, 3)), np.zeros((n, 3))
    way = s.get("direction", "outwards")
    d = -d if way == "inwards" else unit(row(way)) if isinstance(way, list) else d
    speed = e.get("particle_initial_speed", 0)
    vel = d * vec(speed)[:, None]
    p = p + off
    m, par = e.get("particle_motion_dynamic"), e.get("particle_motion_parametric")
    spin = e.get("particle_initial_spin", {})
    rot, rate = vec(spin.get("rotation", 0)), vec(spin.get("rotation_rate", 0))
    hit = e.get("particle_motion_collision")
    low = spec["floor"] - spec["at"][1]
    ages = age - births
    steps = int(round(max(0.0, ages.max()) / DT))
    for k in range(steps):
        on = (ages - (steps - k) * DT >= -DT - 1e-9)[:, None]
        v["particle_age"] = np.maximum(0, ages - (steps - k - 1) * DT)
        if m:
            acc = row(m["linear_acceleration"]) - vec(m.get("linear_drag_coefficient", 0))[:, None] * vel
            vel = vel + acc * DT * on
            p = p + vel * DT * on
            if hit:
                under = p[:, 1] < low + hit["collision_radius"]
                p[:, 1] = np.where(under, low + hit["collision_radius"], p[:, 1])
                vel[:, 1] = np.where(under & (vel[:, 1] < 0), -vel[:, 1] * hit["coefficient_of_restitution"], vel[:, 1])
                slow = np.where(under, max(0.0, 1 - hit["collision_drag"] * DT), 1.0)
                vel[:, 0] *= slow
                vel[:, 2] *= slow
        rate = rate * (1 - vec(m.get("rotation_drag_coefficient", 0)) * DT) if m else rate
        rot = rot + rate * DT * on[:, 0]
    v["particle_age"] = ages
    if par:
        p = row(par["relative_position"])
    live = (ages >= 0) & (ages < life)
    if not live.any():
        return None
    b = e.get("particle_appearance_billboard")
    size = row(b["size"])
    u = b["uv"]
    uv = np.concatenate([row(u["uv"]), row(u["uv_size"])], 1) * np.array([e.tex.shape[1] / u["texture_width"], e.tex.shape[0] / u["texture_height"]] * 2)
    t = e.get("particle_appearance_tinting")
    col = np.clip(row(t["color"]), 0, 1) if t else np.ones((n, 4))
    look = b.get("direction", {})
    d = unit(row(look["custom_direction"])) if look.get("mode") == "custom" else unit(vel)
    world = p + np.array(spec["at"])
    flip = np.array((1, 1, -1))
    return b["facing_camera_mode"], (world * flip)[live], (d * flip)[live], size[live], rot[live], uv[live], col[live]


def sprites(cam, seen):
    out = []
    for e, (mode, at, d, size, rot, uv, col) in seen:
        k = {"particles_add": "add", "particles_blend": "mix", "particles_alpha": "mix"}[e.material]
        for i in range(len(at)):
            if col[i, 3] < 0.004 or min(size[i]) < 1e-4:
                continue
            if mode == "lookat_direction":
                r = d[i]
                n = cam.pos - at[i]
                n = unit(n - (n @ r) * r)
                u = np.cross(r, n)
                u = u if u @ cam.up >= 0 else -u
            elif mode == "emitter_transform_xz":
                r, u = np.array((1.0, 0, 0)), np.array((0, 0, 1.0))
            elif mode == "rotate_y":
                r, u = unit(np.array((cam.right[0], 0, cam.right[2]))), np.array((0, 1.0, 0))
            else:
                r, u = cam.right, cam.up
            if mode != "lookat_direction":
                a = math.radians(rot[i])
                r, u = r * math.cos(a) + u * math.sin(a), u * math.cos(a) - r * math.sin(a)
            r, u = r * size[i, 0], u * size[i, 1]
            c = at[i]
            out.append((np.array((c - r + u, c + r + u, c + r - u, c - r - u)), None, uv[i], e.tex, k, None, False, col[i]))
    order = lambda q: -float((q[0].mean(0) - cam.pos) @ cam.fwd)
    return sorted((q for q in out if q[4] == "mix"), key=order) + [q for q in out if q[4] == "add"]


PEOPLE = {"leg": (58, 66, 120), "body": (60, 150, 156), "head": (196, 148, 118)}


def block(o, s, tint, turn, at):
    img = np.full((1, 1, 4), 255, np.uint8)
    img[0, 0, :3] = tint
    c = {"origin": o, "size": s, "uv": {f: {"uv": [0, 0], "uv_size": [1, 1]} for f in ("north", "south", "east", "west", "up", "down")}}
    return [((q / 16) @ turn.T + at, turn @ n, uv, img) for _, q, n, uv in V.corners(c)]


def skill(ent):
    name = ent.get("pose", "").rsplit(".", 1)[-1]
    return name if name in LQ.KEYS else None


ARROW = (("shaft", (-0.5, -0.5, -7), (1, 1, 14), (132, 98, 60)), ("tip", (-1.2, -0.6, -9), (2.4, 1.2, 2.5), (190, 194, 200)), ("fletching", (-1.6, -1.6, 5), (3.2, 3.2, 3), (232, 232, 236)))


def people(ent, heir=False):
    turn, at = matrix(ent)
    out = []
    if ent["type"].endswith("arrow"):
        for _, o, s, tint in ARROW:
            out += block(o, s, tint, turn, at)
        return out
    if ent.get("pose"):
        t = ent["posed"] * DT
        if ".vow_" in ent["pose"]:
            return [(q @ turn.T + at, turn @ n, uv, img) for q, n, uv, img in PP.body(ent["pose"], t)]
        if skill(ent):
            return [(q @ turn.T + at, turn @ n, uv, img) for q, n, uv, img in LQ.body(skill(ent), t, (ent["pitch"], 0.0))]
        body = GW.held(t, "call", wheel=t < GW.LEAVES * DT) if ent["pose"].endswith("wheel_call") else GW.held(t)
        return [(q @ turn.T + at, turn @ n, uv, img) for q, n, uv, img in body]
    if heir and ent["type"].endswith(":player"):
        return [(q @ turn.T + at, turn @ n, uv, img) for q, n, uv, img in GW.figure(False, {})[0]]
    for name, o, s in (("leg", (-4, 0, -2), (8, 12, 4)), ("body", (-8, 12, -2), (16, 12, 4)), ("head", (-4, 24, -4), (8, 8, 8))):
        out += block(o, s, PEOPLE[name], turn, at)
    return out


def scene(name, tick, cam_spec, size, ss=1, under=()):
    tr = TRACE[name]
    d = docs()
    ticks = tr["ticks"]
    actors = {}
    for k in range(tick + 1):
        for ent in ticks[k]["ents"]:
            if ent["type"] in d["client"]:
                if ent["id"] not in actors:
                    actors[ent["id"]] = Actor(d["client"][ent["type"]])
                actors[ent["id"]].tick(ent)
    lead = lambda ents: next((e for e in ents if e["type"] == f"{NS}:mahoraga"), ents[0])
    first = lead(ticks[0]["ents"])
    boss = lead(ticks[tick]["ents"])
    pos, look, fov = cam_spec[:3]
    home = boss if len(cam_spec) > 3 and cam_spec[3] == "follow" else first
    a = math.radians(first["yaw"])
    f, r = np.array((-math.sin(a), 0, math.cos(a))), np.array((-math.cos(a), 0, -math.sin(a)))
    spot = lambda k: (np.array(home["at"]) + f * k[0] + r * k[1] + np.array((0, k[2], 0))) * np.array((1, 1, -1))
    mode = cam_spec[3] if len(cam_spec) > 3 else ""
    lens = ticks[tick].get("lens") if len(cam_spec) > 3 and cam_spec[3] == "film" else None
    if lens:
        pos, look = (np.array(v) * (1, 1, -1) for v in lens["eye"])
    elif mode == "eyes":
        a, b = math.radians(boss["yaw"]), math.radians(boss["pitch"])
        pos = np.array(boss["at"]) * (1, 1, -1) + (0, 1.62, 0)
        look = pos + np.array((-math.sin(a) * math.cos(b), -math.sin(b), -math.cos(a) * math.cos(b)))
    else:
        pos, look = spot(pos), spot(look)
    cam = V.Camera(pos, look, size[0], size[1], fov)
    EYE[:] = cam.pos[0], cam.pos[1], -cam.pos[2]
    LENS[:] = math.degrees(math.asin(-cam.fwd[1])), math.degrees(math.atan2(-cam.fwd[0], -cam.fwd[2]))
    body = []
    for ent in ticks[tick]["ents"]:
        if ent["type"] in d["client"]:
            body += quads(ent, actors[ent["id"]])
        elif math.dist(cam.pos, np.array(ent["at"]) * (1, 1, -1) + (0, 1.62, 0)) > 0.3:
            body += people(ent, name in LQ.KEYS)
        elif not lens and skill(ent) or (mode == "eyes" and not ent.get("pose")):
            turn, at = matrix(ent)
            a = math.radians(ent["pitch"])
            nod = np.array(((1, 0, 0), (0, math.cos(a), math.sin(a)), (0, -math.sin(a), math.cos(a))))
            eye = np.array((0, 1.62, 0))
            body += [(((q - eye) @ nod.T + eye) @ turn.T + at, turn @ nod @ n, uv, img) for q, n, uv, img in LQ.hands(skill(ent), ent.get("posed", 0) * DT)]
        elif ent.get("pose", "").endswith("wheel_call"):
            turn, at = matrix(ent)
            body += [((q @ turn.T) + at, turn @ n, uv, img) for q, n, uv, img in GW.held(ent["posed"] * DT, "call", first=True, wheel=ent["posed"] < GW.LEAVES)]
    seen = []
    for k in range(max(0, tick - 110), tick + 1):
        for j, p in enumerate(ticks[k]["particles"]):
            e = PARTICLE.setdefault(p["id"], None) or PARTICLE.__setitem__(p["id"], Effect(p["id"])) or PARTICLE[p["id"]]
            s = simulate(e, {**p, "floor": tr["floor"]}, (tick - k) * DT + DT * 0.6, zlib.crc32(f"{name} {k} {j}".encode()))
            if s:
                seen.append((e, s))
    haze = FOG.get(ticks[tick].get("fog"))

    def mist(big, img, zb):
        if haze:
            far = np.where(zb > 0, 1 / np.maximum(zb, 1e-6), 1e3)
            k = np.clip((far - haze["fog_start"]) / (haze["fog_end"] - haze["fog_start"]), 0, 1)[..., None]
            c = np.array([int(haze["fog_color"][i:i + 2], 16) for i in (1, 3, 5)], float)
            img[:] = img * (1 - k) + c * k

    lit = sprites(cam, seen)

    def particles(big, img, zb):
        for q in lit:
            V.draw(big, img, zb, q)
        over = np.maximum(img - 255, 0)
        img[:] = np.minimum(img, 255) + over.sum(-1, keepdims=True) * 0.16

    cut = [q for q in body if len(q) < 5 or q[4] == "cut"]
    glow = [q for q in body if len(q) > 4 and q[4] != "cut"]
    keys = sorted(dict.fromkeys(q[5] for q in glow), key=lambda k: -math.dist(k[:3], cam.pos))
    glow = [q for k in keys for q in glow if q[5] == k]

    def clear(big, img, zb):
        for q in glow:
            V.draw(big, img, zb, q)

    def dark(big, img, zb):
        k = lens["dark"] if lens else 0
        img[...] = img * (1 - k) + np.array(lens.get("rgb") or (0, 0, 0) if lens else (0, 0, 0), float) * 255 * k

    return V.render(cam, cut, ss=ss, sky=SKY, base=tr["floor"], ground=GROUNDS.get(tr["block"], (120, 120, 120)), after=(*under, mist, clear, particles, dark))


SIDE = ((6.5, 15.5, 5.0), (5.5, 0, 3.0), 60)
VIEWS = {
    "extermination": {"cam": ((5.5, 19.0, 6.5), (4.5, 0, 5.2), 62), "ticks": (6, 11, 16, 22, 24, 26, 27, 29, 32, 36, 42, 50), "pov": ((15.0, -2.6, 1.7), (0, 0, 4.4), 74)},
    "severance": {"cam": ((9.0, 20.0, 9.0), (9.5, 0, 1.6), 62), "ticks": (4, 9, 14, 16, 17, 18, 20, 22, 25, 30, 38, 42), "pov": ((22.0, 1.5, 1.8), (0, 0, 2.8), 64)},
    "whirl": {"cam": ((7.0, 12.0, 8.5), (0, 0, 2.0), 60), "ticks": (3, 6, 9, 11, 12, 14, 17, 20, 21, 23, 26, 31), "pov": ((8.5, -1.0, 1.7), (0, 0, 2.6), 78)},
    "descent": {"cam": ((9.0, 23.0, 6.0), (8.0, 0, 5.4), 62), "ticks": (6, 8, 10, 16, 23, 28, 31, 34, 36, 38, 42, 52), "pov": ((20.0, 8.5, 2.6), (13.0, 0, 3.6), 74)},
    "uproot": {"cam": ((8.5, 17.0, 5.5), (7.5, 0, 3.2), 66), "ticks": (8, 11, 18, 21, 25, 30, 32, 35, 40, 45, 47, 52), "pov": ((24.0, 6.0, 2.4), (10.0, 0, 3.4), 74)},
    "judgement": {"cam": ((-6.0, 22.0, 6.0), (6.0, 0, 9.0), 78), "ticks": (8, 12, 20, 30, 33, 52, 80, 101, 114, 118, 121, 128), "pov": ((15.0, 7.0, 1.7), (3.0, 0, 8.5), 84)},
    "calling": {"cam": ((-3.5, 8.5, 3.2), (5.6, 0, 3.4), 62), "ticks": (1, 4, 6, 10, 16, 24, 32, 44, 52, 54, 58, 70), "pov": ((0, 0, 1.62), (9.0, 0, 3.6), 84)},
    "treasure": {"cam": ((0.6, -1.4, 1.7), (4.0, 0, 0.5), 56), "ticks": (4, 10, 20, 30, 44, 52, 54, 56), "pov": ((0, 0, 1.62), (4.0, 0, 0.4), 70)},
    "sorcerer": {"cam": ((0, 0, 1.62), (3.0, 0, 1.5), 66, "film"), "ticks": (2, 6, 14, 24, 30, 31, 33, 36, 40, 48, 60, 80), "pov": ((8.0, 6.0, 1.7), (0, 0, 1.6), 60)},
    "curse": {"cam": ((0, 0, 1.62), (3.0, 0, 1.5), 66, "film"), "ticks": (2, 6, 14, 24, 30, 31, 33, 36, 40, 48, 60, 80), "pov": ((8.0, 6.0, 1.7), (0, 0, 1.6), 60)},
    "gojo": {"cam": ((0, 0, 1.62), (3.0, 0, 1.5), 66, "film"), "ticks": (2, 6, 14, 24, 30, 31, 33, 36, 40, 48, 60, 80), "pov": ((8.0, 6.0, 1.7), (0, 0, 1.6), 60)},
    "infinity": {"cam": ((3.4, 4.6, 2.3), (0.4, 0, 1.1), 50), "ticks": (3, 5, 6, 8, 12, 24, 26, 28, 33, 37, 49, 62), "pov": ((0, 0, 1.62), (1, 0, 1.62), 70, "eyes")},
    "blue_step": {"cam": ((10.0, 17.0, 4.0), (11.0, 0, 1.2), 74), "ticks": (1, 2, 3, 4, 5, 6, 8, 12), "pov": ((0, 0, 1.62), (1, 0, 1.62), 70, "eyes")},
    "lapse_blue": {"cam": ((7.0, 14.0, 5.0), (6.0, 0, 1.6), 60), "ticks": (4, 7, 12, 20, 30, 42, 54, 62, 66, 67, 69, 74), "pov": ((0, 0, 1.62), (1, 0, 1.62), 74, "eyes")},
    "reversal_red": {"cam": ((6.5, 14.0, 4.5), (6.5, 0, 1.6), 64), "ticks": (4, 8, 11, 12, 13, 14, 16, 17, 18, 20, 24, 30), "pov": ((0, 0, 1.62), (1, 0, 1.62), 74, "eyes")},
    "hollow_purple": {"cam": ((9.0, 19.0, 6.0), (9.5, 0, 2.0), 66), "ticks": (8, 18, 28, 33, 36, 44, 46, 49, 53, 58, 66, 74), "pov": ((0, 0, 1.62), (1, 0, 1.62), 74, "eyes")},
    "void_film": {"cam": ((0, 0, 1.62), (3.0, 0, 1.5), 68, "film"), "ticks": (10, 40, 52, 74, 90, 110, 124, 134, 150, 168, 182, 189, 200, 240, 276, 290, 300, 322, 338, 352, 362, 376, 390, 410, 428, 440, 462, 470, 484, 510, 530, 545, 555, 572)},
    "unlimited_void": {"cam": ((-3.4, 4.2, 2.3), (4.0, 0, 2.2), 78, "follow"), "ticks": (6, 14, 19, 21, 24, 30, 45, 70, 120, 178, 181, 188), "pov": ((0, 0, 1.62), (1, 0, 1.62), 80, "eyes"),
                       "out": ((-16.0, 17.0, 3.4), (3.0, 0, 4.4), 74)},
    "adapt": {"cam": ((9.0, -5.0, 3.2), (0, 0, 3.0), 52), "ticks": (3, 6, 9, 10, 12, 14, 18, 28), "pov": ((8.0, 3.0, 1.8), (0, 0, 3.0), 62)},
}


def shot(job):
    name, tick, view, size = job
    v = VIEWS[name]
    cam = v[view]
    n = len(TRACE[name]["ticks"])
    return scene(name, min(tick, n - 1), cam, size), f"{name} {tick}  {tick * DT:.2f} s"


def record(folder):
    path = Path(folder) / "trace.json"
    subprocess.run([str(ROOT / "tests" / "stage.sh"), str(folder)], check=True)
    env = {**os.environ, "JJ_ROOT": str(ROOT), "JJ_TRACE": str(path)}
    print(subprocess.run(["node", "trace.mjs"], cwd=folder, env=env, check=True, capture_output=True, text=True).stdout, end="")
    return json.loads(path.read_text())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("-o", required=True)
    ap.add_argument("--only", default="")
    ap.add_argument("--ticks", default="")
    ap.add_argument("--view", default="cam")
    ap.add_argument("--size", default="480x320")
    ap.add_argument("--cols", type=int, default=4)
    ap.add_argument("--gif", action="store_true")
    ap.add_argument("--rate", type=int, default=2)
    a = ap.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        TRACE.update(record(tmp))
    docs()
    names = [n for n in a.only.split(",") if n] or list(VIEWS)
    size = tuple(int(v) for v in a.size.split("x"))
    span = lambda n: range(0, len(TRACE[n]["ticks"]), a.rate) if a.gif else [int(t) for t in a.ticks.split(",") if t] or VIEWS[n]["ticks"]
    jobs = [(n, t, a.view, size) for n in names for t in span(n)]
    with get_context("fork").Pool(min(4, cpu_count())) as pool:
        frames = pool.map(shot, jobs, chunksize=1)
    Path(a.o).parent.mkdir(parents=True, exist_ok=True)
    if a.gif:
        shots = [f.quantize(160, dither=0) for f, _ in frames]
        shots[0].save(a.o, save_all=True, append_images=shots[1:], duration=int(1000 * DT * a.rate), loop=0)
    else:
        V.sheet(frames, a.cols).save(a.o)


if __name__ == "__main__":
    main()
