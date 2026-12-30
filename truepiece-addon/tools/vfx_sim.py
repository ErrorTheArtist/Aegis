#!/usr/bin/env python3
import argparse
import json
import math
import random
import re

import numpy as np
from PIL import Image, ImageDraw

from tp_kit import RP

TOK = re.compile(r"\s*(?:(\d+\.\d*|\.\d+|\d+)|([A-Za-z_][A-Za-z_0-9]*(?:\.[A-Za-z_][A-Za-z_0-9]*)*)|(\?\?|&&|\|\||<=|>=|==|!=|[-+*/()?:,<>!]))")
RNG = random.Random(7)
FN = {
    "math.sin": lambda x: math.sin(math.radians(x)),
    "math.cos": lambda x: math.cos(math.radians(x)),
    "math.abs": abs,
    "math.sqrt": lambda x: math.sqrt(max(0.0, x)),
    "math.pow": lambda a, b: a ** b if a > 0 or float(b).is_integer() else 0.0,
    "math.exp": math.exp,
    "math.ln": lambda x: math.log(x) if x > 0 else -1e9,
    "math.floor": math.floor,
    "math.ceil": math.ceil,
    "math.round": round,
    "math.trunc": math.trunc,
    "math.clamp": lambda x, a, b: max(a, min(b, x)),
    "math.lerp": lambda a, b, t: a + (b - a) * t,
    "math.min": min,
    "math.max": max,
    "math.mod": math.fmod,
    "math.atan2": lambda y, x: math.degrees(math.atan2(y, x)),
    "math.random": lambda a, b: RNG.uniform(a, b),
    "math.random_integer": lambda a, b: RNG.randint(int(a), int(b)),
}
BIN = [("||",), ("&&",), ("==", "!="), ("<", ">", "<=", ">="), ("+", "-"), ("*", "/")]
OPS = {
    "||": lambda a, b: 1.0 if a or b else 0.0, "&&": lambda a, b: 1.0 if a and b else 0.0,
    "==": lambda a, b: 1.0 if a == b else 0.0, "!=": lambda a, b: 1.0 if a != b else 0.0,
    "<": lambda a, b: 1.0 if a < b else 0.0, ">": lambda a, b: 1.0 if a > b else 0.0,
    "<=": lambda a, b: 1.0 if a <= b else 0.0, ">=": lambda a, b: 1.0 if a >= b else 0.0,
    "+": lambda a, b: a + b, "-": lambda a, b: a - b, "*": lambda a, b: a * b,
    "/": lambda a, b: a / b if b else 0.0,
}


class Molang:
    def __init__(self, text):
        self.toks = []
        pos = 0
        while pos < len(text):
            m = TOK.match(text, pos)
            if not m or m.end() == pos:
                if not text[pos:].strip():
                    break
                raise ValueError(f"cannot read molang {text!r} at {text[pos:]!r}")
            num, name, op = m.groups()
            self.toks.append(("n", float(num)) if num else ("id", name.lower()) if name else ("op", op))
            pos = m.end()
        self.i = 0
        self.fn = self.ternary()
        if self.i != len(self.toks):
            raise ValueError(f"trailing molang in {text!r}")

    def peek(self):
        return self.toks[self.i] if self.i < len(self.toks) else (None, None)

    def take(self, want=None):
        t = self.peek()
        if want is not None and t[1] != want:
            raise ValueError(f"expected {want}, found {t}")
        self.i += 1
        return t

    def ternary(self):
        c = self.binary(0)
        if self.peek()[1] != "?":
            return c
        self.take("?")
        a = self.ternary()
        b = lambda ctx: 0.0
        if self.peek()[1] == ":":
            self.take(":")
            b = self.ternary()
        return lambda ctx: a(ctx) if c(ctx) else b(ctx)

    def binary(self, level):
        if level == len(BIN):
            return self.unary()
        left = self.binary(level + 1)
        while self.peek()[0] == "op" and self.peek()[1] in BIN[level]:
            op = OPS[self.take()[1]]
            right = self.binary(level + 1)
            left = (lambda f, l, r: lambda ctx: f(l(ctx), r(ctx)))(op, left, right)
        return left

    def unary(self):
        t = self.peek()
        if t == ("op", "-"):
            self.take()
            e = self.unary()
            return lambda ctx: -e(ctx)
        if t == ("op", "!"):
            self.take()
            e = self.unary()
            return lambda ctx: 0.0 if e(ctx) else 1.0
        if t == ("op", "+"):
            self.take()
            return self.unary()
        return self.primary()

    def primary(self):
        kind, val = self.take()
        if kind == "n":
            return lambda ctx: val
        if val == "(":
            e = self.ternary()
            self.take(")")
            return e
        if kind != "id":
            raise ValueError(f"unexpected {val}")
        if self.peek()[1] == "(":
            self.take("(")
            args = []
            while self.peek()[1] != ")":
                args.append(self.ternary())
                if self.peek()[1] == ",":
                    self.take(",")
            self.take(")")
            f = FN[val]
            return lambda ctx: float(f(*[a(ctx) for a in args]))
        if val == "math.pi":
            return lambda ctx: math.pi
        key = re.sub(r"^(v|variable|q|query|t|temp)\.", "", val)
        return lambda ctx: ctx.get(key, 0.0)


CACHE = {}


def M(expr):
    if isinstance(expr, (int, float)):
        v = float(expr)
        return lambda ctx: v
    if expr not in CACHE:
        CACHE[expr] = Molang(str(expr)).fn
    return CACHE[expr]


def V(vec):
    fs = [M(x) for x in vec]
    return lambda ctx: np.array([f(ctx) for f in fs])


def unit(v):
    n = float(np.linalg.norm(v))
    return v / n if n > 1e-9 else v * 0.0


def argb(h):
    h = h.lstrip("#")
    a, r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4, 6))
    return np.array([r, g, b, a])


TEXCACHE = {}


def texture(path):
    if path not in TEXCACHE:
        TEXCACHE[path] = np.asarray(Image.open(RP / f"{path}.png").convert("RGBA"), dtype=np.float32) / 255
    return TEXCACHE[path]


class Effect:
    def __init__(self, pid):
        j = json.loads((RP / "particles" / f"{pid}.particle.json").read_text())["particle_effect"]
        brp = j["description"]["basic_render_parameters"]
        self.material = brp["material"]
        self.tex = texture(brp["texture"])
        c = j["components"]
        g = c.get
        self.active = M(g("minecraft:emitter_lifetime_once", {}).get("active_time", 0.05))
        inst, steady = g("minecraft:emitter_rate_instant"), g("minecraft:emitter_rate_steady")
        self.instant = M(inst["num_particles"]) if inst else None
        self.rate = (M(steady["spawn_rate"]), M(steady["max_particles"])) if steady else None
        self.shape = next(((k.split("_")[-1], v) for k, v in c.items() if k.startswith("minecraft:emitter_shape_")), ("point", {}))
        self.life = M(g("minecraft:particle_lifetime_expression", {}).get("max_lifetime", 1))
        sp = g("minecraft:particle_initial_speed", 0)
        self.speed = V(sp) if isinstance(sp, list) else M(sp)
        spin = g("minecraft:particle_initial_spin", {})
        self.rot0, self.rate0 = M(spin.get("rotation", 0)), M(spin.get("rotation_rate", 0))
        dyn = g("minecraft:particle_motion_dynamic")
        self.dyn = dyn is not None
        dyn = dyn or {}
        self.acc = V(dyn.get("linear_acceleration", [0, 0, 0]))
        self.drag = M(dyn.get("linear_drag_coefficient", 0))
        self.racc, self.rdrag = M(dyn.get("rotation_acceleration", 0)), M(dyn.get("rotation_drag_coefficient", 0))
        par = g("minecraft:particle_motion_parametric") or {}
        self.rel = V(par["relative_position"]) if "relative_position" in par else None
        self.prot = M(par["rotation"]) if "rotation" in par else None
        col = g("minecraft:particle_motion_collision")
        self.col = (float(col.get("collision_radius", 0.1)), float(col.get("coefficient_of_restitution", 0)), float(col.get("collision_drag", 0))) if col else None
        b = c["minecraft:particle_appearance_billboard"]
        self.size = V(b["size"])
        self.mode = b.get("facing_camera_mode", "rotate_xyz")
        d = b.get("direction", {})
        self.dmode = d.get("mode", "derive_from_velocity")
        self.custom = V(d["custom_direction"]) if "custom_direction" in d else None
        self.minspeed = float(d.get("min_speed_threshold", 0.01))
        u = b["uv"]
        self.tw, self.th = u["texture_width"], u["texture_height"]
        self.flip = u.get("flipbook")
        self.uv = V(u.get("uv", [0, 0])) if not self.flip else None
        self.uvs = V(u.get("uv_size", [self.tw, self.th])) if not self.flip else None
        t = g("minecraft:particle_appearance_tinting")
        self.tint = None
        if t:
            col = t["color"]
            if isinstance(col, dict):
                stops = sorted((float(k), argb(v)) for k, v in col["gradient"].items())
                self.tint = ("grad", stops, M(col.get("interpolant", 0)))
            elif isinstance(col, list):
                self.tint = ("vec", V(col))
            else:
                self.tint = ("const", argb(col))
        self.lit = "minecraft:particle_appearance_lighting" in c

    def color(self, ctx):
        if not self.tint:
            return np.ones(4)
        if self.tint[0] == "const":
            return self.tint[1]
        if self.tint[0] == "vec":
            v = self.tint[1](ctx)
            return np.concatenate([v, [1.0]])[:4] if len(v) == 3 else v
        _, stops, f = self.tint
        x = f(ctx)
        if x <= stops[0][0]:
            return stops[0][1]
        for (a, ca), (b, cb) in zip(stops, stops[1:]):
            if x <= b:
                return ca + (cb - ca) * ((x - a) / (b - a) if b > a else 1)
        return stops[-1][1]


class Particle:
    __slots__ = ("pos", "vel", "age", "life", "rot", "rate", "ctx", "prev")


def shape_point(e, ctx, rng):
    kind, s = e.shape
    off = V(s.get("offset", [0, 0, 0]))(ctx)
    dspec = s.get("direction")
    if kind == "point":
        d = V(dspec)(ctx) if isinstance(dspec, list) else np.zeros(3)
        return off, d
    if kind == "sphere":
        r = M(s.get("radius", 1))(ctx)
        v = unit(np.array([rng.gauss(0, 1) for _ in range(3)]))
        p = v * (r if s.get("surface_only") else r * rng.random() ** (1 / 3))
    elif kind == "disc":
        r = M(s.get("radius", 1))(ctx)
        pn = s.get("plane_normal", "y")
        n = {"x": np.array([1.0, 0, 0]), "y": np.array([0, 1.0, 0]), "z": np.array([0, 0, 1.0])}[pn] if isinstance(pn, str) else unit(V(pn)(ctx))
        e1 = unit(np.cross(n, [0, 0, 1.0] if abs(n[2]) < 0.9 else [1.0, 0, 0]))
        e2 = np.cross(n, e1)
        a = rng.random() * 2 * math.pi
        rr = r if s.get("surface_only") else r * math.sqrt(rng.random())
        p = (e1 * math.cos(a) + e2 * math.sin(a)) * rr
    else:
        h = V(s.get("half_dimensions", [1, 1, 1]))(ctx)
        p = np.array([rng.uniform(-1, 1) for _ in range(3)]) * h
    if dspec == "outwards":
        d = unit(p)
    elif dspec == "inwards":
        d = -unit(p)
    elif isinstance(dspec, list):
        d = V(dspec)(ctx)
    else:
        d = unit(p)
    return off + p, d


def simulate(e, origin, var, times, rng, dt=1 / 40):
    ectx = dict(var)
    ectx.update({f"emitter_random_{i}": rng.random() for i in range(1, 5)}, emitter_age=0.0)
    active = e.active(ectx)
    ectx["emitter_lifetime"] = active
    alive, out, acc, t = [], {}, 0.0, 0.0
    want = sorted(times)
    wi = 0

    def spawn():
        p = Particle()
        ctx = dict(ectx)
        ctx.update({f"particle_random_{i}": rng.random() for i in range(1, 5)}, particle_age=0.0)
        p.life = e.life(ctx)
        ctx["particle_lifetime"] = p.life
        off, d = shape_point(e, ctx, rng)
        sp = e.speed(ctx)
        p.vel = sp if isinstance(sp, np.ndarray) else unit(d) * sp
        p.pos = origin + off
        p.prev = p.pos.copy()
        p.rot, p.rate, p.age, p.ctx = e.rot0(ctx), e.rate0(ctx), 0.0, ctx
        if e.rel is not None:
            p.pos = origin + e.rel(ctx)
        alive.append(p)

    if e.instant:
        for _ in range(int(e.instant(ectx))):
            spawn()
    while wi < len(want):
        if e.rate and t < active:
            acc += e.rate[0](ectx) * dt
            cap = int(e.rate[1](ectx))
            while acc >= 1:
                acc -= 1
                if len(alive) < cap:
                    spawn()
        t += dt
        ectx["emitter_age"] = t
        for p in list(alive):
            p.age += dt
            if p.age >= p.life:
                alive.remove(p)
                continue
            ctx = p.ctx
            ctx["particle_age"] = p.age
            ctx["emitter_age"] = t
            p.prev = p.pos.copy()
            if e.rel is not None:
                p.pos = origin + e.rel(ctx)
                p.vel = (p.pos - p.prev) / dt
            elif e.dyn:
                p.vel = p.vel + (e.acc(ctx) - e.drag(ctx) * p.vel) * dt
                p.pos = p.pos + p.vel * dt
            if e.prot is not None:
                p.rot = e.prot(ctx)
            else:
                p.rate += (e.racc(ctx) - e.rdrag(ctx) * p.rate) * dt
                p.rot += p.rate * dt
            if e.col and p.pos[1] - e.col[0] < 0:
                p.pos[1] = e.col[0]
                if p.vel[1] < 0:
                    p.vel[1] = -p.vel[1] * e.col[1]
                p.vel[0] *= max(0.0, 1 - e.col[2] * dt)
                p.vel[2] *= max(0.0, 1 - e.col[2] * dt)
        while wi < len(want) and t >= want[wi] - 1e-9:
            out[want[wi]] = [snapshot(e, p) for p in alive]
            wi += 1
    return out


def snapshot(e, p):
    ctx = p.ctx
    size = e.size(ctx)
    if e.custom is not None:
        d = unit(e.custom(ctx))
    else:
        d = unit(p.vel) if np.linalg.norm(p.vel) >= e.minspeed else np.array([1.0, 0, 0])
    if e.flip:
        f = e.flip
        n = int(M(f.get("max_frame", 1))(ctx))
        k = min(n - 1, int(p.age / p.life * n)) if f.get("stretch_to_lifetime") else min(n - 1, int(p.age * M(f.get("frames_per_second", 1))(ctx)))
        su = V(f["size_UV"])(ctx)
        uv = V(f["base_UV"])(ctx) + V(f["step_UV"])(ctx) * k
    else:
        uv, su = e.uv(ctx), e.uvs(ctx)
    return (p.pos.copy(), size, p.rot, d, uv, su, e.color(ctx))


class Camera:
    def __init__(self, pos, target, w=480, h=270, fov=70):
        self.pos = np.array(pos, dtype=float)
        f = unit(np.array(target, dtype=float) - self.pos)
        r = unit(np.cross(f, [0, 1.0, 0]))
        u = np.cross(r, f)
        self.f, self.r, self.u, self.w, self.h = f, r, u, w, h
        self.k = 1 / math.tan(math.radians(fov) / 2)
        xs = ((np.arange(w) + 0.5) / w * 2 - 1) * (w / h)
        ys = 1 - (np.arange(h) + 0.5) / h * 2
        X, Y = np.meshgrid(xs, ys)
        self.rays = f[None, None, :] * self.k + r[None, None, :] * X[..., None] + u[None, None, :] * Y[..., None]

    def project(self, p):
        v = p - self.pos
        z = v @ self.f
        if z <= 0.05:
            return None
        x = (v @ self.r) / z * self.k
        y = (v @ self.u) / z * self.k
        return ((x / (self.w / self.h) + 1) / 2 * self.w, (1 - y) / 2 * self.h)


def background(cam, night=False):
    D = cam.rays
    up = D[..., 1] / np.linalg.norm(D, axis=2)
    sky_top, sky_hor = (np.array([0.05, 0.07, 0.16]), np.array([0.16, 0.18, 0.3])) if night else (np.array([0.36, 0.56, 0.9]), np.array([0.74, 0.84, 0.96]))
    k = np.clip(up, 0, 1)[..., None] ** 0.6
    img = sky_hor * (1 - k) + sky_top * k
    depth = np.full(up.shape, np.inf)
    g = D[..., 1] < -1e-6
    t = np.where(g, -cam.pos[1] / np.where(g, D[..., 1], -1), np.inf)
    P = cam.pos[None, None, :] + D * np.where(g, t, 0)[..., None]
    chk = ((np.floor(P[..., 0]) + np.floor(P[..., 2])) % 2 == 0)
    base = np.array([0.2, 0.28, 0.14]) if night else np.array([0.4, 0.58, 0.27])
    gcol = np.where(chk[..., None], base, base * 0.92)
    fog = np.clip(t / 60, 0, 1)[..., None]
    gcol = gcol * (1 - fog) + sky_hor * fog
    img = np.where(g[..., None], gcol, img)
    depth = np.where(g, t, depth)
    return img.astype(np.float32), depth


def axes(mode, cam, pos, rot, d):
    up = np.array([0, 1.0, 0])
    if mode in ("rotate_xyz", "rotate_y"):
        r, u = cam.r, (cam.u if mode == "rotate_xyz" else up)
    elif mode == "lookat_xyz":
        n = unit(cam.pos - pos)
        r = unit(np.cross(up, n))
        u = np.cross(n, r)
    elif mode == "lookat_y":
        n = cam.pos - pos
        n[1] = 0
        r = unit(np.cross(up, unit(n)))
        u = up
    elif mode == "lookat_direction":
        r = d
        n = cam.pos - pos
        n = unit(n - (n @ r) * r)
        u = np.cross(n, r)
        return r, u
    elif mode.startswith("direction_"):
        r = unit(np.cross(up, d)) if abs(d[1]) < 0.99 else np.array([1.0, 0, 0])
        u = np.cross(d, r)
    elif mode == "emitter_transform_xz":
        r, u = np.array([1.0, 0, 0]), np.array([0, 0, -1.0])
    elif mode == "emitter_transform_yz":
        r, u = np.array([0, 0, -1.0]), up
    else:
        r, u = np.array([1.0, 0, 0]), up
    a = math.radians(rot)
    return r * math.cos(a) + u * math.sin(a), -r * math.sin(a) + u * math.cos(a)


def draw(img, depth, cam, e, snap):
    pos, size, rot, d, uv, su, col = snap
    if col[3] <= 0.003 or size[0] <= 1e-4 or size[1] <= 1e-4:
        return
    r, u = axes(e.mode, cam, pos, rot, d)
    ax, ay = r * size[0], u * size[1]
    pts = [cam.project(pos + sx * ax + sy * ay) for sx in (-1, 1) for sy in (-1, 1)]
    if all(p is None for p in pts):
        return
    if any(p is None for p in pts):
        x0, y0, x1, y1 = 0, 0, cam.w, cam.h
    else:
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        x0, x1 = max(0, int(min(xs))), min(cam.w, int(max(xs)) + 2)
        y0, y1 = max(0, int(min(ys))), min(cam.h, int(max(ys)) + 2)
    if x0 >= x1 or y0 >= y1:
        return
    D = cam.rays[y0:y1, x0:x1]
    n = np.cross(ax, ay)
    den = D @ n
    with np.errstate(divide="ignore", invalid="ignore"):
        t = ((pos - cam.pos) @ n) / den
    P = cam.pos + D * t[..., None]
    L = P - pos
    s = (L @ ax) / (ax @ ax)
    q = (L @ ay) / (ay @ ay)
    m = (t > 0) & (np.abs(s) <= 1) & (np.abs(q) <= 1) & (t < depth[y0:y1, x0:x1])
    if not m.any():
        return
    tex = e.tex
    th, tw = tex.shape[:2]
    sx, sy = tex.shape[1] / e.tw, tex.shape[0] / e.th
    fu = (uv[0] + (s + 1) / 2 * su[0]) * sx - 0.5
    fv = (uv[1] + (1 - q) / 2 * su[1]) * sy - 0.5
    lo_u, hi_u = uv[0] * sx, (uv[0] + su[0]) * sx - 1
    lo_v, hi_v = uv[1] * sy, (uv[1] + su[1]) * sy - 1
    fu, fv = np.clip(fu, lo_u, hi_u), np.clip(fv, lo_v, hi_v)
    iu, iv = np.floor(fu).astype(int), np.floor(fv).astype(int)
    wu, wv = (fu - iu)[..., None], (fv - iv)[..., None]
    iu1, iv1 = np.clip(iu + 1, 0, tw - 1), np.clip(iv + 1, 0, th - 1)
    iu, iv = np.clip(iu, 0, tw - 1), np.clip(iv, 0, th - 1)
    smp = (tex[iv, iu] * (1 - wu) * (1 - wv) + tex[iv, iu1] * wu * (1 - wv) + tex[iv1, iu] * (1 - wu) * wv + tex[iv1, iu1] * wu * wv)
    rgb = smp[..., :3] * col[:3] * (0.85 if e.lit else 1.0)
    a = smp[..., 3] * col[3] * m
    region = img[y0:y1, x0:x1]
    if e.material == "particles_add":
        region += rgb * a[..., None]
    elif e.material == "particles_alpha":
        cut = (a >= 0.5)[..., None]
        region[:] = np.where(cut, rgb, region)
    else:
        region[:] = region * (1 - a[..., None]) + rgb * a[..., None]


def tonemap(img):
    return (np.clip(img, 0, 1) ** (1 / 1.0) * 255).astype(np.uint8)


def caster(img, depth, cam, at):
    for lo, hi, col in (((-0.3, 0.0, -0.15), (0.3, 1.35, 0.15), (0.16, 0.2, 0.42)), ((-0.25, 1.35, -0.25), (0.25, 1.85, 0.25), (0.84, 0.66, 0.5))):
        lo, hi = np.array(lo) + at, np.array(hi) + at
        pts = [cam.project(np.array([x, y, z])) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]
        if any(p is None for p in pts):
            continue
        im = Image.new("L", (cam.w, cam.h))
        dr = ImageDraw.Draw(im)
        hull = convex([p for p in pts])
        dr.polygon(hull, fill=255)
        mk = np.asarray(im) > 0
        dist = np.linalg.norm(at - cam.pos)
        mk &= depth > dist * 0.9
        img[mk] = col
        depth[mk] = dist


def convex(pts):
    pts = sorted(set(pts))
    if len(pts) <= 2:
        return pts

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, hi = [], []
    for p in pts:
        while len(lo) >= 2 and cross(lo[-2], lo[-1], p) <= 0:
            lo.pop()
        lo.append(p)
    for p in reversed(pts):
        while len(hi) >= 2 and cross(hi[-2], hi[-1], p) <= 0:
            hi.pop()
        hi.append(p)
    return lo[:-1] + hi[:-1]


EFFECTS = {}


def effect(pid):
    if pid not in EFFECTS:
        EFFECTS[pid] = Effect(pid)
    return EFFECTS[pid]


def emitters(preset, theme, size=1.0, at=(0, 1.2, 0), direction=None, length=8.0, spin=40.0):
    from gen_vfx import CALM, DARK, LIFT, PRESETS, THEMES, reads
    th = THEMES[theme]
    d = unit(np.array(direction, dtype=float)) if direction is not None else None
    at = np.array(at, dtype=float)
    out = []
    for pid, where, k, var, core in PRESETS[preset]:
        ids = [pid] + ([DARK[pid]] if th.get("dark") and pid in DARK else [])
        if th.get("calm"):
            ids = [x for x in ids if x not in CALM]
        if where in ("d", "p") and d is None:
            continue
        for qid in ids:
            base = at.copy()
            if where in ("g", "b"):
                base[1] = LIFT.get(qid, 0.05)
            elif where == "u":
                base[1] = 1.0
            pts = [base]
            if where == "p":
                n = var.get("n", 3)
                pts = [base + d * (length * (i + 1) / (n + 1)) for i in range(n)]
            col = th.get("skin", th["c"]) if qid == "fists" else th["c"]
            vals = {"size": size * k, "r": col[0], "g": col[1], "b": col[2], "r2": th["d"][0], "g2": th["d"][1], "b2": th["d"][2],
                    "spin": spin, "len": length}
            if d is not None:
                vals.update(dx=d[0], dy=d[1], dz=d[2])
            vals.update({kk: vv for kk, vv in var.items() if kk != "n"})
            known = set(reads(qid))
            vals = {kk: vv for kk, vv in vals.items() if kk in known}
            for p in pts:
                out.append((qid, p, vals))
    return out


def render_preset(preset, theme, times, size=1.0, direction=None, length=8.0, cam=None, night=False, seed=3):
    cam = cam or Camera((4.8, 3.0, -8.0), (0.3, 1.5, 0), 440, 260)
    rng = random.Random(seed)
    RNG.seed(seed)
    sims = []
    for pid, p, vals in emitters(preset, theme, size, direction=direction, length=length):
        e = effect(pid)
        sims.append((e, simulate(e, p, vals, times, rng)))
    frames = []
    for t in times:
        img, depth = background(cam, night)
        caster(img, depth, cam, np.array([-2.2, 0, 0.6]))
        snaps = []
        for e, res in sims:
            for s in res.get(t, []):
                snaps.append((float(np.linalg.norm(s[0] - cam.pos)), e, s))
        snaps.sort(key=lambda x: -x[0])
        for _, e, s in snaps:
            draw(img, depth, cam, e, s)
        frames.append(Image.fromarray(tonemap(img)))
    return frames


SHOW = [("impact", "azure", 1.0, None), ("slam", "gold", 1.0, None), ("cataclysm", "haki", 1.0, None), ("strike", "storm", 1.0, None),
        ("transform", "light", 1.0, None), ("storm", "azure", 1.0, None), ("punch", "rubber", 1.0, (1, 0, 0)),
        ("beam", "light", 1.0, (1, 0.05, 0.4)), ("blaze", "flame", 1.0, (1, 0.1, 0.3)), ("fists", "haki", 1.0, (1, 0, 0.3)),
        ("roar", "gold", 1.0, (1, 0, 0.3)), ("charge", "sun", 1.0, None), ("flash", "light", 1.0, None), ("hit", "rose", 1.0, None),
        ("quakehit", "quake", 1.0, None), ("quakepunch", "quake", 1.0, (1, 0, 0.3)), ("quakeburst", "quake", 1.0, None), ("quakeslam", "quake", 1.0, None),
        ("quakesplash", "quake", 1.0, None), ("quakecharge", "quake", 1.0, None)]


def sheet(out, only=None, times=(0.05, 0.12, 0.25, 0.45, 0.8, 1.4), night=False):
    rows = [r for r in SHOW if not only or r[0] in only or f"{r[0]}:{r[1]}" in only]
    cw, ch = 440, 260
    img = Image.new("RGB", (cw * len(times) + 150, ch * len(rows)), (16, 18, 24))
    d = ImageDraw.Draw(img)
    for i, (preset, theme, size, direction) in enumerate(rows):
        frames = render_preset(preset, theme, list(times), size, direction, night=night)
        d.text((8, i * ch + 8), f"{preset}\n{theme}", fill=(240, 240, 240))
        for j, f in enumerate(frames):
            img.paste(f, (150 + j * cw, i * ch))
            d.text((150 + j * cw + 6, i * ch + 6), f"{times[j]:.2f}s", fill=(255, 255, 255))
        print(f"rendered {preset} {theme}")
    img.save(out)


def gif(out, preset, theme, size=1.0, direction=None, night=False):
    times = [round(0.05 * i, 3) for i in range(1, 41)]
    frames = render_preset(preset, theme, times, size, direction, night=night)
    frames[0].save(out, save_all=True, append_images=frames[1:], duration=50, loop=0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=["sheet", "gif"])
    ap.add_argument("-o", "--out", default="vfx.png")
    ap.add_argument("--only", default="")
    ap.add_argument("--preset", default="impact")
    ap.add_argument("--theme", default="azure")
    ap.add_argument("--night", action="store_true")
    a = ap.parse_args()
    if a.what == "sheet":
        sheet(a.out, [x for x in a.only.split(",") if x], night=a.night)
    else:
        row = next((r for r in SHOW if r[0] == a.preset), (a.preset, a.theme, 1.0, None))
        gif(a.out, a.preset, a.theme, row[2], row[3], a.night)


if __name__ == "__main__":
    main()
