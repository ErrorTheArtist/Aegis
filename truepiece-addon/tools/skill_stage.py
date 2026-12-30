import json
import math
import random

import numpy as np
from PIL import Image, ImageFilter

import gen_vfx as GV
import vfx_sim as VS
import preview as PV

RP = PV.RP
LIGHT = np.array([-0.42, 0.78, -0.46])
LIGHT = LIGHT / np.linalg.norm(LIGHT)
INK = np.array([0.07, 0.05, 0.09])
CACHE = {}
LIBRARY = {}
CONTROLLERS = {}


def files(path):
    if path not in CACHE:
        CACHE[path] = json.loads((RP / path).read_text())
    return CACHE[path]


def player_anims():
    return files("animations/truepiece_player.animation.json")["animations"]


def fbm(X, Y, seed, octaves=5):
    out, amp, tot = np.zeros(X.shape), 1.0, 0.0
    for o in range(octaves):
        rng = np.random.default_rng(seed * 101 + o)
        g = rng.random((64, 64))
        x, y = X * 2 ** o + o * 7.3, Y * 2 ** o + o * 3.1
        i, j = np.floor(x).astype(int), np.floor(y).astype(int)
        u, v = x - i, y - j
        u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v)
        i0, j0, i1, j1 = i % 64, j % 64, (i + 1) % 64, (j + 1) % 64
        out += amp * ((g[j0, i0] * (1 - u) + g[j0, i1] * u) * (1 - v) + (g[j1, i0] * (1 - u) + g[j1, i1] * u) * v)
        tot += amp
        amp *= 0.5
    return out / tot


def ramp(stops, t, bands=0):
    if bands:
        t = (np.floor(np.clip(t, 0, 0.9999) * bands) + 0.5) / bands
    xs = np.linspace(0, 1, len(stops))
    c = np.array(stops, float)
    return np.stack([np.interp(t, xs, c[:, k]) for k in range(3)], -1)


def tone(theme, k, dark=(0.04, 0.03, 0.08)):
    th = GV.THEMES[theme]
    c, d = np.array(th["c"]), np.array(th["d"])
    dk = np.array(dark)
    return {"deep": dk * 0.7 + d * 0.12, "low": dk * 0.6 + d * 0.32, "mid": d * 0.72 + dk * 0.2, "high": d * 0.45 + c * 0.55, "top": c * 0.8 + 0.2}[k]


def backdrop(cam, theme, seed, scene="sky", focus=(0.5, 0.45), night=0.0):
    D = cam.rays
    ln = np.linalg.norm(D, axis=2)
    up = D[..., 1] / ln
    az = np.arctan2(D[..., 0], D[..., 2])
    w, h = cam.w, cam.h
    X, Y = np.meshgrid((np.arange(w) + 0.5) / w, (np.arange(h) + 0.5) / h)
    stops = [tone(theme, k) for k in ("deep", "low", "mid", "high")]
    swirl = fbm(X * 2.6 + 1.5 * Y, Y * 3.4 - 0.6 * X, seed)
    r = np.hypot((X - focus[0]) * w / h, Y - focus[1])
    t = np.clip(0.95 - r * 1.05 + (swirl - 0.5) * 0.9, 0, 1) * (1 - night * 0.5)
    img = ramp(stops, t, 7)
    a = np.arctan2(Y - focus[1], (X - focus[0]) * w / h)
    rng = np.random.default_rng(seed + 5)
    beams = np.zeros_like(t)
    for _ in range(26):
        a0, wide, k = rng.uniform(-math.pi, math.pi), rng.uniform(0.006, 0.03), rng.uniform(0.3, 1)
        da = np.abs((a - a0 + math.pi) % (2 * math.pi) - math.pi)
        beams = np.maximum(beams, k * np.clip(1 - da / (wide * (0.4 + r)), 0, 1) * np.clip((r - 0.28) * 2.2, 0, 1))
    img = img * (1 - beams[..., None] * 0.32) + tone(theme, "top") * beams[..., None] * 0.32
    depth = np.full(up.shape, np.inf)
    if scene != "air":
        g = D[..., 1] < -1e-6
        tt = np.where(g, -cam.pos[1] / np.where(g, D[..., 1], -1), np.inf)
        P = cam.pos[None, None, :] + D * np.where(g, tt, 0)[..., None]
        P = np.clip(P, -4000, 4000)
        d = np.hypot(P[..., 0], P[..., 2])
        n = fbm(P[..., 0] * 0.55, P[..., 2] * 0.55, seed + 9)
        cr = np.abs(fbm(P[..., 0] * 0.8 + 9, P[..., 2] * 0.8, seed + 13, 3) - 0.5)
        lit = np.clip(0.72 - d / 14 + (n - 0.5) * 1.1, 0, 1)
        lit = np.where(cr < 0.012, lit * 0.35, lit)
        soil = [tone(theme, "deep", (0.03, 0.025, 0.05)) * 0.8, tone(theme, "low", (0.10, 0.07, 0.08)), tone(theme, "low", (0.30, 0.22, 0.2)) + 0.05]
        gc = ramp(soil, lit, 6)
        haze = np.clip(tt * cam.k / 34, 0, 1)[..., None]
        gc = gc * (1 - haze) + tone(theme, "mid") * haze
        img = np.where(g[..., None], gc, img)
        depth = np.where(g, tt, depth)
    return img.astype(np.float64), depth


def raster(cam, faces, img, depth, glow=False, tint=None, flat=False):
    w, h = cam.w, cam.h
    mask = np.zeros((h, w), bool)
    if not faces:
        return mask
    asp = w / h
    Q = np.array([[p for p in f[0]] for f in faces], float) - cam.pos
    z = Q @ cam.f
    px = (np.where(z > 0.05, (Q @ cam.r) / np.maximum(z, 0.05) * cam.k, 0) / asp + 1) / 2 * w
    py = (1 - np.where(z > 0.05, (Q @ cam.u) / np.maximum(z, 0.05) * cam.k, 0)) / 2 * h
    order = np.argsort(-z.mean(1)) if glow else range(len(faces))
    rim = np.ones(3) if tint is None else np.array(tint)
    for i in order:
        pts, n, uvr, tex = faces[i]
        if (z[i] <= 0.06).any():
            continue
        cen = Q[i].mean(0)
        if not glow and np.dot(n, cen) >= 0:
            continue
        nn = np.array(n, float)
        nn /= max(1e-9, np.linalg.norm(nn))
        s = float(nn @ LIGHT)
        shade = np.ones(3) if s > 0.45 else np.array([0.86, 0.86, 0.9]) if s > 0.0 else np.array([0.62, 0.6, 0.72]) if s > -0.6 else np.array([0.46, 0.44, 0.6])
        edge = float(nn @ -cen) / max(1e-9, np.linalg.norm(cen))
        lift = rim * 0.34 * max(0.0, 0.42 - edge) if not glow and not flat else 0
        if flat:
            shade = np.ones(3)
        for a, b, c in ((0, 1, 2), (0, 2, 3)):
            xs, ys, zs = px[i][[a, b, c]], py[i][[a, b, c]], z[i][[a, b, c]]
            x0, x1 = max(0, int(xs.min())), min(w - 1, int(xs.max()) + 1)
            y0, y1 = max(0, int(ys.min())), min(h - 1, int(ys.max()) + 1)
            if x0 > x1 or y0 > y1:
                continue
            ar = (xs[1] - xs[0]) * (ys[2] - ys[0]) - (ys[1] - ys[0]) * (xs[2] - xs[0])
            if abs(ar) < 1e-9:
                continue
            X, Y = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
            w0 = ((xs[1] - X) * (ys[2] - Y) - (ys[1] - Y) * (xs[2] - X)) / ar
            w1 = ((xs[2] - X) * (ys[0] - Y) - (ys[2] - Y) * (xs[0] - X)) / ar
            w2 = 1 - w0 - w1
            m = (w0 >= -1e-6) & (w1 >= -1e-6) & (w2 >= -1e-6)
            if not m.any():
                continue
            iz = w0 / zs[0] + w1 / zs[1] + w2 / zs[2]
            dd = 1 / np.maximum(iz, 1e-9) / cam.k
            sub = depth[y0:y1 + 1, x0:x1 + 1]
            m &= dd < sub
            if not m.any():
                continue
            A = ((0, 0), (1, 0), (1, 1), (0, 1))
            ua = (w0 * A[a][0] / zs[0] + w1 * A[b][0] / zs[1] + w2 * A[c][0] / zs[2]) / iz
            va = (w0 * A[a][1] / zs[0] + w1 * A[b][1] / zs[1] + w2 * A[c][1] / zs[2]) / iz
            u, v, uw, vh = uvr
            th, tw = tex.shape[:2]
            tx = np.clip(np.floor(u + np.clip(ua, 0, 0.99999) * uw).astype(int), 0, tw - 1)
            ty = np.clip(np.floor(v + np.clip(va, 0, 0.99999) * vh).astype(int), 0, th - 1)
            col = tex[ty, tx] / 255.0
            reg = img[y0:y1 + 1, x0:x1 + 1]
            if glow:
                al = col[..., 3:4] * m[..., None]
                reg[:] = reg * (1 - al) + col[..., :3] * al
            else:
                m &= col[..., 3] >= 0.16
                sub[m] = dd[m]
                reg[m] = np.clip(col[..., :3] * shade + lift, 0, 1)[m]
                mask[y0:y1 + 1, x0:x1 + 1][m] = True
    return mask


def outline(img, depth, mask, ink=INK, wide=2):
    d = np.where(mask, depth, 1e6)
    edge = np.zeros(mask.shape, bool)
    for dy, dx in ((0, 1), (1, 0), (1, 1), (1, -1)):
        a = np.roll(d, (dy, dx), (0, 1))
        jump = np.abs(a - d) > 0.09 * np.minimum(a, d)
        jump[:1], jump[-1:], jump[:, :1], jump[:, -1:] = False, False, False, False
        edge |= jump
    edge &= mask | np.roll(mask, 1, 0) | np.roll(mask, 1, 1) | np.roll(mask, -1, 0) | np.roll(mask, -1, 1)
    im = Image.fromarray((edge * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(2 * (wide // 2) + 1))
    k = np.asarray(im.filter(ImageFilter.GaussianBlur(0.6)), float)[..., None] / 255
    img[:] = img * (1 - k) + ink * k


def emit(preset, theme, at, size=1.0, direction=None, length=8.0, t=0.25, seed=3, drop=(), only=()):
    rng = random.Random(seed)
    VS.RNG.seed(seed)
    out = []
    for pid, p, vals in VS.emitters(preset, theme, size, at=at, direction=direction, length=length):
        if pid in drop or (only and pid not in only):
            continue
        e = VS.effect(pid)
        for s in VS.simulate(e, p, vals, (t,), rng).get(t, []):
            out.append((e, s))
    return out


def spray(cam, img, depth, snaps):
    for _, e, s in sorted(((float(np.linalg.norm(s[0] - cam.pos)), e, s) for e, s in snaps), key=lambda x: -x[0]):
        VS.draw(img, depth, cam, e, s)


def bloom(img, k=0.35, at=0.72):
    b = np.clip(img - at, 0, 1) / (1 - at)
    out = np.zeros_like(img)
    for r, w in ((5, 0.6), (14, 0.4)):
        im = Image.fromarray((np.clip(b, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r))
        out += np.asarray(im, float) / 255 * w
    return img + out * k


def turn(yaw=0.0, pitch=0.0, at=(0, 0, 0), k=1.0):
    a, b = math.radians(yaw), math.radians(pitch)
    ca, sa, cb, sb = math.cos(a), math.sin(a), math.cos(b), math.sin(b)

    def f(q, scale):
        x, y, z = (v / 16 * scale * k for v in q)
        y, z = y * cb - z * sb, y * sb + z * cb
        return (x * ca + z * sa + at[0], y + at[1], -x * sa + z * ca + at[2])
    return f


def model(geo, tex):
    return PV.CP.load_geo(RP / f"models/entity/{geo}.geo.json", RP / f"{tex}.png")


def prop(name, at=(0, 0, 0), yaw=0.0, pitch=0.0, size=1.0, t=0.3, props=None):
    d = files(f"entity/{name}.entity.json")["minecraft:client_entity"]["description"]
    m = model(name, d["textures"]["default"])
    props = {"size": 1.0, "pitch": 0.0, "roll": 0.0, "len": 8.0, **(props or {})}
    anims = {}
    for f in (RP / "animations").glob("*.json"):
        anims.update(files(f"animations/{f.name}")["animations"])
    poses = []
    for a in d.get("animations", {}).values():
        an = anims[a]
        bones = {b: {k: [PV.molang(PV.with_props(x, props), {"_lt": t, "_q_life_time": t}) for x in PV.vec3(v)] for k, v in ch.items() if k in ("rotation", "position", "scale")}
                 for b, ch in an.get("bones", {}).items()}
        poses.append(({"bones": bones}, 0))
    return PV.zfaces(m, PV.bound_xforms(m, poses, 0), turn(yaw, pitch, at, size))


def anims():
    if not LIBRARY:
        for f in (RP / "animations").glob("*.json"):
            LIBRARY.update(json.loads(f.read_text())["animations"])
    return LIBRARY


def controllers():
    if not CONTROLLERS:
        for f in (RP / "render_controllers").glob("*.json"):
            CONTROLLERS.update(json.loads(f.read_text())["render_controllers"])
    return CONTROLLERS


def ghost(name, at=(0, 0, 0), yaw=0.0, t=0.3, props=None):
    d = files(f"entity/{name}.entity.json")["minecraft:client_entity"]["description"]
    props = {"size": 1.0, "pitch": 0.0, "roll": 0.0, "len": 8.0, "span": 2.0, **(props or {})}

    def value(text):
        return VS.M(PV.with_props(text, props))({"life_time": t})
    poses = [({"bones": {b: {k: [value(x) for x in PV.vec3(v)] for k, v in ch.items() if k in ("rotation", "position", "scale")}
                         for b, ch in anims()[a].get("bones", {}).items()}}, 0) for a in d.get("animations", {}).values()]
    solid, glow = [], []
    for rc in d["render_controllers"]:
        r = controllers().get(rc, {})
        names = d["textures"]
        tex = names.get("default") or names["f0"]
        frames = r.get("arrays", {}).get("textures", {}).get("Array.frames")
        if frames:
            k = int(value(r["textures"][0].split("[", 1)[1].rsplit("]", 1)[0]))
            tex = names[frames[max(0, min(len(frames) - 1, k))].split(".")[1]]
        mat = d["materials"][list(r.get("materials", [{"*": "Material.default"}])[0].values())[0].split(".")[1]]
        rule = {}
        for part in r.get("part_visibility", []):
            rule.update(part)
        m = model(name, tex)
        xf = PV.bound_xforms(m, poses, 0)
        m.bones = [dict(b, cubes=b.get("cubes", []) if rule.get(b["name"], rule.get("*", True)) else []) for b in m.bones]
        (glow if "blend" in mat else solid).append((PV.zfaces(m, xf, turn(yaw, 0, at, props["size"])), r.get("ignore_lighting", False)))
    return solid, glow


def aura(name, at=(0, 0, 0), yaw=0.0, t=0.3, **props):
    solid, glow = ghost(name, at, yaw, t, props)
    return [f for faces, _ in solid + glow for f in faces]


def held(pose, sid="wado_ichimonji", skin=None):
    bones, tex, anims = PV.sword_files(sid)
    body = PV.rider_model(skin)
    if not any(b["name"] == "rightItem" for b in body.bones):
        body.bones.append({"name": "rightItem", "parent": "rightArm", "pivot": list(PV.ITEM_PIVOT), "cubes": []})
    xf = PV.bound_xforms(body, [(anims[f"animation.truepiece.player.{n}"], t) for n, t in pose], 0)
    sword = PV.CP.Model(bones, tex)
    sword.scale = 0.9375
    return body, xf, PV.zfaces(sword, PV.sword_xforms(sword.bones, xf, PV.GB.THIRD_HOLD), PV.place())


SWORDS = {sw["anim"]: sid for sid, sw in PV.GB.SWORDS.items()}
STANCE = {"hybrid": ("seiryu", "hybrid"), "monster": ("monster", "monster"), "great": ("great", "great")}


def cast(gear, pose, skin, faces=(), up=0.0, jaw=0.0, env=None, sway=1.3):
    lib = player_anims()
    env = {"_v_gliding_speed_value": 1.0, "_q_modified_move_speed": 0.0, "_q_modified_distance_moved": 0.0, "_lt": sway, "_v_tcos0": 0.0, **(env or {})}
    if gear in SWORDS:
        body, xf, blade = held(pose, SWORDS[gear], skin)
        return PV.zfaces(body, xf, PV.place((0, up, 0))) + [([(p[0], p[1] + up, p[2]) for p in f[0]], *f[1:]) for f in blade]
    if gear == "dragon":
        st = {"up": up, "fast": env.get("fast", 0.4), **{k: v for k, v in env.items() if not k.startswith("_") and k != "fast"}}
        if pose:
            st["skill"], st["at"] = pose[0]
        return PV.dragon_faces(st, skin, (0, up, 0))
    anims = [(lib[f"animation.truepiece.player.{n}"], t) for n, t in pose]
    key = gear
    if gear in STANCE:
        key, stance = STANCE[gear]
        anims.insert(0, (lib[f"animation.truepiece.player.{stance}"], 0))
    body = PV.rider_model(skin)
    xf = PV.bound_xforms(body, anims, 0, None, env)
    pl = PV.place((0, up, 0))
    out = PV.zfaces(body, xf, pl)
    if key:
        snarl = [({"bones": {"jaw": {"rotation": [jaw, 0, 0]}}}, 0)] if jaw else []
        for g in PV.gear_models(key):
            g.scale = body.scale
            g.bones = [dict(b, cubes=[]) if b["name"] in PV.off_faces(faces) else b for b in g.bones]
            out += PV.zfaces(g, PV.bound_xforms(g, anims + snarl, 0, xf, env, own=snarl), pl)
    return out


def shoot(size, cam, theme, actors, effects=(), seed=1, scene="sky", ss=2, fov=50, solid=(), glow=(), focus=None, night=0.0, ink=2, burn=0.35):
    w, h = size[0] * ss, size[1] * ss
    c = VS.Camera(cam[0], cam[1], w, h, fov)
    if focus is None:
        p = c.project(np.array(cam[1], float))
        focus = (p[0] / w, p[1] / h)
    img, depth = backdrop(c, theme, seed, scene, focus, night)
    rim = GV.THEMES[theme]["c"]
    mask = raster(c, list(actors) + list(solid), img, depth, tint=rim)
    if ink:
        outline(img, depth, mask, wide=ink)
    raster(c, list(glow), img, depth, glow=True)
    img = img.astype(np.float32)
    spray(c, img, depth, [s for e in effects for s in e])
    img = np.clip(bloom(img, burn), 0, 1)
    im = Image.fromarray((img * 255).astype(np.uint8))
    return im.resize(size, Image.Resampling.LANCZOS) if ss > 1 else im
