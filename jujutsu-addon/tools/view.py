import json
import math
import re
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from sculpt import rot_matrix, turn

LIGHT = np.array((0.35, 0.85, -0.4)) / np.linalg.norm((0.35, 0.85, -0.4))
SKY = ((118, 150, 188), (206, 220, 232))
FLOOR = (92, 104, 96)
MATH = {"max": max, "min": min, "abs": abs, "_sin": lambda d: math.sin(math.radians(d)), "_cos": lambda d: math.cos(math.radians(d)),
        "_clamp": lambda x, a, b: max(a, min(b, x)), "_pow": lambda a, b: math.pow(a, b), "_mod": lambda a, b: math.fmod(a, b),
        "_sqrt": lambda x: math.sqrt(max(0.0, x)), "_lerp": lambda a, b, t: a + (b - a) * t, "_floor": math.floor}


class Env(dict):
    def __missing__(self, key):
        return MATH.get(key, 0.0)


def molang(expr, env):
    if isinstance(expr, (int, float)):
        return float(expr)
    py = re.sub(r"\bmath\.(sin|cos|clamp|pow|mod|sqrt|lerp|floor)\(", r"_\1(", str(expr)).replace("math.", "")
    py = re.sub(r"\bthis\b", "_this", py)
    py = re.sub(r"\bv\.(\w+)", r"_v_\1", py)
    py = re.sub(r"\bq\.(\w+)", r"_q_\1", py)
    if "?" in py:
        cond, rest = py.split("?", 1)
        a, b = rest.split(":", 1)
        py = f"(({a}) if ({cond}) else ({b}))"
    py = re.sub(r"!(?!=)", " not ", py.replace("||", " or ").replace("&&", " and "))
    return float(eval(py, {"__builtins__": {}, **MATH}, env))


def channel(ch, t, env):
    vec = lambda v: v if isinstance(v, list) else [v, v, v]
    ev = lambda v: [molang(x, env) for x in vec(v)]
    if not isinstance(ch, dict):
        return ev(ch)
    keys = sorted((float(k), v) for k, v in ch.items())
    val = lambda v: v["post"] if isinstance(v, dict) and "post" in v else v
    smooth = lambda v: isinstance(v, dict) and v.get("lerp_mode") == "catmullrom"
    if t <= keys[0][0]:
        return ev(val(keys[0][1]))
    for i in range(len(keys) - 1):
        (t0, a), (t1, b) = keys[i], keys[i + 1]
        if t0 <= t <= t1:
            u = (t - t0) / (t1 - t0) if t1 > t0 else 1.0
            p1, p2 = ev(val(a)), ev(val(b))
            if smooth(a) or smooth(b):
                p0 = ev(val(keys[i - 1][1])) if i > 0 else p1
                p3 = ev(val(keys[i + 2][1])) if i + 2 < len(keys) else p2
                return [0.5 * (2 * q1 + (q2 - q0) * u + (2 * q0 - 5 * q1 + 4 * q2 - q3) * u * u + (3 * q1 - q0 - 3 * q2 + q3) * u ** 3)
                        for q0, q1, q2, q3 in zip(p0, p1, p2, p3)]
            return [x + (y - x) * u for x, y in zip(p1, p2)]
    return ev(val(keys[-1][1]))


def pose(anims, env):
    out = {}
    for anim, t, weight in anims:
        e = Env(env)
        e["_q_anim_time"] = t
        for bone, chs in anim.get("bones", {}).items():
            acc = out.setdefault(bone, {"rotation": [0.0] * 3, "position": [0.0] * 3, "scale": [1.0] * 3})
            for name in ("rotation", "position", "scale"):
                if name in chs:
                    v = channel(chs[name], t, e)
                    if name == "scale":
                        acc[name] = [a * (1 + (x - 1) * weight) for a, x in zip(acc[name], v)]
                    else:
                        acc[name] = [a + x * weight for a, x in zip(acc[name], v)]
    return out


def bones_at(bones, posed):
    xf = {}
    for b in bones:
        ch = posed.get(b["name"], {})
        r, p, s = ch.get("rotation", (0, 0, 0)), ch.get("position", (0, 0, 0)), ch.get("scale", (1, 1, 1))
        bind = b.get("rotation", (0, 0, 0))
        m = np.array(rot_matrix(r[0] + bind[0], r[1] + bind[1], r[2] + bind[2])) * np.array(s)[None, :]
        piv = np.array(b.get("pivot", (0, 0, 0)), float)
        full = np.eye(4)
        full[:3, :3] = m
        full[:3, 3] = piv + np.array((-p[0], p[1], p[2])) - m @ piv
        par = xf.get(b.get("parent"))
        xf[b["name"]] = par @ full if par is not None else full
    return xf


def corners(c):
    (ox, oy, oz), (w, h, d) = c["origin"], c["size"]
    at = {"north": ((ox, oy + h, oz), (w, 0, 0), (0, -h, 0)), "south": ((ox + w, oy + h, oz + d), (-w, 0, 0), (0, -h, 0)),
          "west": ((ox, oy + h, oz + d), (0, 0, -d), (0, -h, 0)), "east": ((ox + w, oy + h, oz), (0, 0, d), (0, -h, 0)),
          "up": ((ox, oy + h, oz + d), (w, 0, 0), (0, 0, -d)), "down": ((ox, oy, oz + d), (w, 0, 0), (0, 0, -d))}
    sign = {"north": (0, 0, -1), "south": (0, 0, 1), "west": (-1, 0, 0), "east": (1, 0, 0), "up": (0, 1, 0), "down": (0, -1, 0)}
    rot = np.eye(3)
    piv = np.zeros(3)
    if c.get("rotation"):
        rot, piv = np.array(rot_matrix(*c["rotation"])), np.array(c["pivot"], float)
    for f, spec in c["uv"].items():
        o, u, v = (np.array(k, float) for k in at[f])
        q = np.array([o, o + u, o + u + v, o + v])
        yield f, (q - piv) @ rot.T + piv, rot @ np.array(sign[f], float), spec["uv"] + spec["uv_size"]


def faces(bones, xf, tex, scale=1.0, shift=(0, 0, 0)):
    out = []
    for b in bones:
        m = xf[b["name"]]
        for c in b.get("cubes", []):
            for f, q, n, uv in corners(c):
                w = (q @ m[:3, :3].T + m[:3, 3]) / 16 * scale + np.array(shift)
                nn = m[:3, :3] @ n
                l = np.linalg.norm(nn)
                if l > 1e-6:
                    out.append((w, nn / l, uv, tex))
    return out


class Camera:
    def __init__(self, pos, look, w, h, fov):
        self.pos, self.w, self.h = np.array(pos, float), w, h
        f = np.array(look, float) - self.pos
        self.fwd = f / np.linalg.norm(f)
        r = np.cross((0, 1, 0), self.fwd)
        self.right = r / np.linalg.norm(r)
        self.up = np.cross(self.fwd, self.right)
        self.focal = (h / 2) / math.tan(math.radians(fov) / 2)

    def project(self, pts):
        d = pts - self.pos
        z = d @ self.fwd
        return np.stack([self.w / 2 + self.focal * (d @ self.right) / z, self.h / 2 - self.focal * (d @ self.up) / z, z], 1)


def render(cam, quads, ss=2, floor=True, sky=SKY):
    w, h = cam.w * ss, cam.h * ss
    big = Camera(cam.pos, cam.pos + cam.fwd, w, h, 2 * math.degrees(math.atan(cam.h / 2 / cam.focal)))
    k = (np.arange(h) / h)[:, None, None]
    img = np.repeat(np.array(sky[0], float) + (np.array(sky[1], float) - np.array(sky[0], float)) * k, w, axis=1)
    zb = np.zeros((h, w))
    if floor and cam.pos[1] > 0:
        gx, gy = np.meshgrid(np.arange(w) + 0.5, np.arange(h) + 0.5)
        ray = big.fwd + ((gx - w / 2) / big.focal)[..., None] * big.right - ((gy - h / 2) / big.focal)[..., None] * big.up
        with np.errstate(divide="ignore", invalid="ignore"):
            t = np.where(ray[..., 1] < -1e-9, -cam.pos[1] / ray[..., 1], np.inf)
        hit = t < 60
        px, pz = cam.pos[0] + np.where(hit, t, 0) * ray[..., 0], cam.pos[2] + np.where(hit, t, 0) * ray[..., 2]
        tone = np.where((np.floor(px) + np.floor(pz)) % 2 == 0, 0.93, 1.0)
        img[hit] = (np.array(FLOOR, float) * tone[..., None])[hit]
        zb[hit] = 1 / t[hit]
    for pts, n, (u, v, uw, vh), tex in quads:
        if n @ (pts.mean(0) - cam.pos) >= 0:
            continue
        p = big.project(pts)
        if (p[:, 2] < 0.08).any():
            continue
        x0, x1 = max(0, int(p[:, 0].min())), min(w - 1, int(math.ceil(p[:, 0].max())))
        y0, y1 = max(0, int(p[:, 1].min())), min(h - 1, int(math.ceil(p[:, 1].max())))
        if x0 > x1 or y0 > y1:
            continue
        e1, e2 = pts[1] - pts[0], pts[3] - pts[0]
        gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
        ray = big.fwd + ((gx - w / 2) / big.focal)[..., None] * big.right - ((gy - h / 2) / big.focal)[..., None] * big.up
        nn = np.cross(e1, e2)
        den = ray @ nn
        with np.errstate(divide="ignore", invalid="ignore"):
            t = ((pts[0] - cam.pos) @ nn) / den
        q = cam.pos + t[..., None] * ray - pts[0]
        l1, l2 = e1 @ e1, e2 @ e2
        if l1 < 1e-12 or l2 < 1e-12:
            continue
        a, b = (q @ e1) / l1, (q @ e2) / l2
        m = (a >= -1e-6) & (a <= 1 + 1e-6) & (b >= -1e-6) & (b <= 1 + 1e-6) & (t > 0)
        iz = np.where(m, 1 / np.where(m, t, 1), 0)
        sub = zb[y0:y1 + 1, x0:x1 + 1]
        m &= iz > sub
        if not m.any():
            continue
        tx = np.clip((u + np.clip(a, 0, 0.9999) * uw).astype(int), 0, tex.shape[1] - 1)
        ty = np.clip((v + np.clip(b, 0, 0.9999) * vh).astype(int), 0, tex.shape[0] - 1)
        col = tex[ty, tx]
        m &= col[..., 3] >= 128
        sub[m] = iz[m]
        img[y0:y1 + 1, x0:x1 + 1][m] = col[..., :3][m] * (0.66 + 0.34 * abs(n @ LIGHT))
    out = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))
    return out.resize((cam.w, cam.h), Image.BOX) if ss > 1 else out


def load(geo, png):
    g = json.loads(Path(geo).read_text())["minecraft:geometry"][0]
    return g["bones"], np.asarray(Image.open(png).convert("RGBA"))


def sheet(frames, cols, bar=16):
    w, h = frames[0][0].size
    rows = (len(frames) + cols - 1) // cols
    out = Image.new("RGB", (w * cols, (h + bar) * rows), (20, 20, 24))
    d = ImageDraw.Draw(out)
    for i, (img, text) in enumerate(frames):
        x, y = (i % cols) * w, (i // cols) * (h + bar)
        out.paste(img, (x, y + bar))
        d.text((x + 4, y + 2), text, fill=(230, 230, 230))
    return out
