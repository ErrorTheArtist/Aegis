import math

import numpy as np
from PIL import Image

from tp_kit import bone_transforms, cube_face_points

FACES = ("north", "south", "east", "west", "up", "down")
NORMAL = {"north": (0, 0, -1), "south": (0, 0, 1), "east": (1, 0, 0), "west": (-1, 0, 0), "up": (0, 1, 0), "down": (0, -1, 0)}
OTHER = {"north": "south", "south": "north", "east": "west", "west": "east", "up": "down", "down": "up"}
INDEX = {f: i for i, f in enumerate(FACES)}
NORMALS = np.array([NORMAL[f] for f in FACES], float)
GRID = 0.25
CLEAR = (0.0, 0.0, 0.0, 0.0)


def num(v):
    v = round(float(v), 4)
    return int(v) if v == int(v) else v


def snap(v, g=GRID):
    return round(v / g) * g


def ease(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def col(c):
    return np.array(c, float)


def lerp(a, b, t):
    a, b, t = np.asarray(a, float), np.asarray(b, float), np.asarray(t, float)
    return a + (b - a) * (t[..., None] if t.ndim else t)


def grain(P, step=0.25, seed=0):
    q = np.atleast_1d(np.floor(np.asarray(P) / step).astype(np.int64))
    h = (q[..., 0] * 73856093) ^ (q[..., 1] * 19349663) ^ (q[..., 2] * 83492791) ^ (seed * 2654435761)
    h = (h ^ (h >> 13)) * 1274126177
    return ((h ^ (h >> 16)) & 0xFFFF) / 65535.0


def hash1(i, seed=0):
    i = np.atleast_1d(np.asarray(i, float))
    return grain(np.stack([i, i * 0 + 3, i * 0 + 7], -1), 1.0, seed)


def noise(P, step, seed=0):
    q = np.asarray(P) / step
    i = np.floor(q)
    f = q - i
    f = f * f * (3 - 2 * f)
    out = 0.0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (f[..., 0] if dx else 1 - f[..., 0]) * (f[..., 1] if dy else 1 - f[..., 1]) * (f[..., 2] if dz else 1 - f[..., 2])
                out = out + w * grain(i + np.array([dx + 0.5, dy + 0.5, dz + 0.5]), 1.0, seed)
    return out


def rot_matrix(rx, ry, rz):
    ax, ay, az = math.radians(-rx), math.radians(ry), math.radians(-rz)
    cx, sx, cy, sy, cz, sz = math.cos(ax), math.sin(ax), math.cos(ay), math.sin(ay), math.cos(az), math.sin(az)
    a = np.array(((1, 0, 0), (0, cx, -sx), (0, sx, cx)))
    b = np.array(((cy, 0, sy), (0, 1, 0), (-sy, 0, cy)))
    c = np.array(((cz, -sz, 0), (sz, cz, 0), (0, 0, 1)))
    return c @ b @ a


class Blob:
    def __init__(self, c, r, rot=(0, 0, 0), tag=None, line=True):
        self.c, self.r, self.rot, self.line = np.array(c, float), np.array(r, float), tuple(rot), line
        self.tag = tag if tag is not None else id(self)
        self.m = rot_matrix(*rot)

    def mirror(self):
        rx, ry, rz = self.rot
        return Blob((-self.c[0], self.c[1], self.c[2]), self.r, (rx, -ry, -rz), ("m", self.tag), self.line)

    def moved(self, d):
        return Blob(self.c + np.array(d, float), self.r, self.rot, self.tag, self.line)

    def at(self, P):
        u = ((P - self.c) @ self.m) / self.r
        g = u / self.r
        k = np.linalg.norm(u, axis=-1)
        gl = np.maximum(np.linalg.norm(g, axis=-1), 1e-9)
        return k * (k - 1) / gl, (g / gl[..., None]) @ self.m.T

    def span(self, axis, P):
        o = (P - self.c) @ self.m
        d = self.m[axis]
        rr = self.r ** 2
        a = float(np.sum(d * d / rr))
        b = 2 * np.sum(o * d / rr, axis=-1)
        c = np.sum(o * o / rr, axis=-1) - 1
        disc = b * b - 4 * a * c
        s = np.sqrt(np.maximum(disc, 0))
        lo, hi = P[..., axis] + (-b - s) / (2 * a), P[..., axis] + (-b + s) / (2 * a)
        miss = disc <= 0
        return np.where(miss, np.inf, lo), np.where(miss, -np.inf, hi)


def both(blobs):
    return list(blobs) + [b.mirror() for b in blobs]


def flipped(blobs):
    return [b.mirror() for b in blobs]


def surface(blobs, P):
    q = np.array(P, float)
    tags = {t: i for i, t in enumerate(dict.fromkeys(b.tag for b in blobs))}
    for _ in range(2):
        best = np.full(len(q), np.inf)
        nn = np.zeros_like(q)
        for b in blobs:
            d, n = b.at(q)
            m = d < best
            best[m], nn[m] = d[m], n[m]
        q = q - nn * best[:, None]
    best = np.full(len(q), np.inf)
    second = np.full(len(q), np.inf)
    nn = np.zeros_like(q)
    who = np.full(len(q), -1)
    lined = np.zeros(len(q), bool)
    per = {}
    for b in blobs:
        d, n = b.at(q)
        m = d < best
        best[m], nn[m], who[m], lined[m] = d[m], n[m], tags[b.tag], b.line
        if b.line:
            k = tags[b.tag]
            per[k] = np.minimum(per[k], d) if k in per else d
    for k, d in per.items():
        m = (who != k) & (d < second)
        second[m] = d[m]
    gap = np.where(lined, second - best, 9.0)
    return nn, gap, who, q, tags


class Tex:
    def __init__(self, P, F, A, B, W, H, design):
        self.P, self.F, self.A, self.B, self.W, self.H, self.design = P, F, A, B, W, H, design

    @property
    def n(self):
        return NORMALS[self.F]


class Model:
    def __init__(self, ident, dens=2, bounds=(4, 4), offset=(0, 1, 0)):
        self.ident, self.dens, self.bounds, self.offset = ident, dens, bounds, offset
        self.bones, self.by, self.items = [], {}, []
        self.probe, self.cap = 0.3, 9999

    def bone(self, name, parent=None, pivot=(0, 0, 0), rot=None):
        b = {"name": name, "pivot": [num(p) for p in pivot]}
        if parent:
            b["parent"] = parent
        if rot and any(rot):
            b["rotation"] = [num(x) for x in rot]
        b["cubes"] = []
        self.bones.append(b)
        self.by[name] = b
        return name

    def box(self, bone, o, s, paint, rot=None, pivot=None, only=None, dens=None, keep=False, share=None, design=None, twin=False):
        self.items.append({"twin": twin, "bone": bone, "o": tuple(float(v) for v in o), "s": tuple(float(v) for v in s), "paint": paint, "rot": rot,
                           "pivot": pivot, "only": only or FACES, "dens": dens or self.dens, "keep": keep, "share": share,
                           "design": design})

    def loft(self, bone, blobs, lo, hi, paint, step=1.5, cost=0.5, axis=1, most=5, grow=0.0, least=0.5, phase=0.0, dens=None, clip=None,
             grid=GRID, lock=GRID):
        cross = 2 if axis == 1 else 1
        count = max(1, round((hi - lo) / step))
        cuts = [snap(lo + (hi - lo) * i / count, lock) + phase for i in range(count + 1)]
        x0 = min(b.c[0] - max(b.r) for b in blobs) - 1
        x1 = max(b.c[0] + max(b.r) for b in blobs) + 1
        cells = snap(x0, lock) + phase + grid * (np.arange(int((x1 - x0) / grid) + 1) + 0.5)
        for a, b in zip(cuts, cuts[1:]):
            if b - a < 1e-6:
                continue
            P = np.zeros((len(cells), 3))
            P[:, 0], P[:, axis] = cells, (a + b) / 2
            lows, highs = np.full(len(cells), np.inf), np.full(len(cells), -np.inf)
            for blob in blobs:
                s0, s1 = blob.span(cross, P)
                lows, highs = np.minimum(lows, s0), np.maximum(highs, s1)
            lows, highs = lows - grow, highs + grow
            if clip:
                lows, highs = np.maximum(lows, clip[0]), np.minimum(highs, clip[1])
            on = highs - lows > 1e-6
            i = 0
            while i < len(cells):
                if not on[i]:
                    i += 1
                    continue
                j = i
                while j < len(cells) and on[j]:
                    j += 1
                for u, v, l2, h2 in columns(lows[i:j], highs[i:j], cost, most, grid):
                    l2, h2 = snap(l2, lock) + phase, snap(h2, lock) + phase
                    if h2 - l2 < least:
                        continue
                    left, wide = cells[i + u] - grid / 2, (v - u) * grid
                    if axis == 1:
                        self.box(bone, (left, a, l2), (wide, b - a, h2 - l2), paint, dens=dens)
                    else:
                        self.box(bone, (left, l2, a), (wide, h2 - l2, b - a), paint, dens=dens)
                i = j

    def stamp(self, part, at, k=1.0, names=None, share=None):
        names = names or {}
        put = lambda p: tuple(at[i] + p[i] * k for i in range(3))
        for i, it in enumerate(part.items):
            c = dict(it, bone=names.get(it["bone"], it["bone"]), o=put(it["o"]), s=tuple(v * k for v in it["s"]), design=it["design"] or (it["o"], it["s"]),
                     share=(share, i) if share else it["share"])
            if it["rot"]:
                c["pivot"] = put(it["pivot"] or [it["o"][j] + it["s"][j] / 2 for j in range(3)])
            self.items.append(c)

    def shrunk(self, k):
        out = Model(self.ident, self.dens, self.bounds, self.offset)
        out.probe, out.cap = self.probe, self.cap
        for b in self.bones:
            out.bone(b["name"], b.get("parent"), [v * k for v in b["pivot"]], b.get("rotation"))
        out.stamp(self, (0, 0, 0), k)
        return out

    def cull(self):
        groups = {}
        for it in self.items:
            if not it["rot"]:
                groups.setdefault(it["bone"], []).append(it)
        for it in self.items:
            it["faces"] = list(it["only"])
            if it["rot"] or it["keep"]:
                continue
            others = [k for k in groups[it["bone"]] if k is not it and not k["keep"]
                      and all(k["o"][i] < it["o"][i] + it["s"][i] + 0.1 and k["o"][i] + k["s"][i] > it["o"][i] - 0.1 for i in range(3))]
            if not others:
                continue
            lo = np.array([k["o"] for k in others]) - 1e-6
            hi = lo + np.array([k["s"] for k in others]) + 2e-6
            kept = []
            for f in it["faces"]:
                n = NORMAL[f]
                ax = next(i for i in range(3) if n[i])
                u, v = [i for i in range(3) if i != ax]
                nu, nv = (min(self.cap, max(2, int(it["s"][w] / self.probe))) for w in (u, v))
                gu, gv = np.meshgrid(it["o"][u] + it["s"][u] * (np.arange(nu) + 0.5) / nu, it["o"][v] + it["s"][v] * (np.arange(nv) + 0.5) / nv)
                q = np.zeros((gu.size, 3))
                q[:, ax] = it["o"][ax] + (it["s"][ax] if n[ax] > 0 else 0) + self.probe / 15 * n[ax]
                q[:, u], q[:, v] = gu.ravel(), gv.ravel()
                inside = np.all((q[:, None, :] >= lo[None]) & (q[:, None, :] <= hi[None]), axis=2).any(axis=1)
                if not inside.all():
                    kept.append(f)
            it["faces"] = kept


def columns(lows, highs, cost, most, grid=GRID):
    n = len(lows)
    cap = max(1, n // 28)
    marks = sorted(set(list(range(0, n, cap)) + [n]))
    table = {}
    for i, u in enumerate(marks):
        for v in marks[i + 1:]:
            a, b = np.partition(lows[u:v], (v - u) // 2)[(v - u) // 2], np.partition(highs[u:v], (v - u) // 2)[(v - u) // 2]
            table[u, v] = (grid * float(np.abs(lows[u:v] - a).sum() + np.abs(highs[u:v] - b).sum()), float(a), float(b))
    layers = [{0: (0.0, [])}]
    for _ in range(most):
        nxt = {}
        for u, (c, segs) in layers[-1].items():
            for v in marks:
                if v <= u:
                    continue
                e, a, b = table[u, v]
                t = c + e + cost
                if v not in nxt or t < nxt[v][0]:
                    nxt[v] = (t, segs + [(u, v, a, b)])
        layers.append(nxt)
    return min((l[n] for l in layers if n in l), key=lambda x: x[0])[1]


def texels(it, face):
    (ox, oy, oz), (w, h, d) = it["design"] or (it["o"], it["s"])
    dims = {"north": (w, h), "south": (w, h), "east": (d, h), "west": (d, h), "up": (w, d), "down": (w, d)}[face]
    tw, th = (max(1, int(round(v * it["dens"]))) for v in dims)
    a, b = np.meshgrid((np.arange(tw) + 0.5) / tw, (np.arange(th) + 0.5) / th)
    a, b = a.ravel(), b.ravel()
    k = np.zeros_like(a)
    P = {"north": (ox + a * w, oy + h - b * h, k + oz), "south": (ox + w - a * w, oy + h - b * h, k + oz + d),
         "west": (k + ox, oy + h - b * h, oz + d - a * d), "east": (k + ox + w, oy + h - b * h, oz + a * d),
         "up": (ox + a * w, k + oy + h, oz + d - b * d), "down": (ox + a * w, k + oy, oz + d - b * d)}[face]
    return np.stack(P, -1), a, b, tw, th


class Sheet:
    def __init__(self, sizes=((512, 512), (1024, 512), (1024, 1024))):
        self.sizes, self.models = sizes, []

    def add(self, *models):
        self.models += models
        return self

    def bake(self):
        groups, spots, shared = {}, [], {}
        for g in self.models:
            g.cull()
            for it in g.items:
                it["uv"] = {}
                for f in it["faces"][:1] if it["twin"] else it["faces"]:
                    key = (it["share"], f) if it["share"] else None
                    if key in shared:
                        shared[key]["users"].append((it, f))
                        continue
                    P, a, b, tw, th = texels(it, f)
                    spot = {"size": (tw, th), "users": [(it, f)], "n": len(P)}
                    if key:
                        shared[key] = spot
                    groups.setdefault(id(it["paint"]), (it["paint"], []))[1].append((spot, P, INDEX[f], a, b))
                    spots.append(spot)
        for paint, rows in groups.values():
            P = np.concatenate([r[1] for r in rows])
            F = np.concatenate([np.full(len(r[1]), r[2]) for r in rows])
            A, B = np.concatenate([r[3] for r in rows]), np.concatenate([r[4] for r in rows])
            W = np.concatenate([np.full(len(r[1]), r[0]["size"][0]) for r in rows])
            H = np.concatenate([np.full(len(r[1]), r[0]["size"][1]) for r in rows])
            c = np.asarray(paint(Tex(P, F, A, B, W, H, rows)), float)
            if c.shape[1] == 3:
                c = np.concatenate([c, np.full((len(c), 1), 255.0)], 1)
            c = np.clip(np.round(c), 0, 255).astype(np.uint8)
            c[c[:, 3] < 128] = 0
            c[c[:, 3] >= 128, 3] = 255
            i = 0
            for spot, p, *_ in rows:
                w, h = spot["size"]
                spot["img"] = c[i:i + len(p)].reshape(h, w, 4)
                i += len(p)
        spots = [s for s in spots if s["img"][..., 3].any()]
        spots.sort(key=lambda s: (-s["size"][1], -s["size"][0]))
        for size in self.sizes:
            if self._pack(spots, size):
                break
        else:
            raise SystemExit(f"the texture doesn't fit: {sum(s['size'][0] * s['size'][1] for s in spots)} texels")
        for g in self.models:
            for it in g.items:
                if not it["uv"]:
                    continue
                c = {"origin": [num(v) for v in it["o"]], "size": [num(v) for v in it["s"]]}
                if it["rot"] and any(it["rot"]):
                    c["pivot"] = [num(v) for v in (it["pivot"] or [it["o"][i] + it["s"][i] / 2 for i in range(3)])]
                    c["rotation"] = [num(v) for v in it["rot"]]
                c["uv"] = it["uv"]
                g.by[it["bone"]]["cubes"].append(c)
        self.texels = sum(s["size"][0] * s["size"][1] for s in spots)
        return self

    def _pack(self, spots, size):
        img = np.zeros((size[1], size[0], 4), np.uint8)
        x = y = row = 0
        at = []
        for s in spots:
            w, h = s["size"][0] + 2, s["size"][1] + 2
            if x + w > size[0]:
                x, y, row = 0, y + row, 0
            if y + h > size[1]:
                return False
            at.append((x + 1, y + 1))
            x, row = x + w, max(row, h)
        for s, (u, v) in zip(spots, at):
            w, h = s["size"]
            img[v - 1:v + h + 1, u - 1:u + w + 1] = np.pad(s["img"], ((1, 1), (1, 1), (0, 0)), mode="edge")
            for it, f in s["users"]:
                it["uv"][f] = {"uv": [u, v], "uv_size": [w, h]}
                if it["twin"]:
                    o = OTHER[f]
                    it["uv"][o] = {"uv": [u, v], "uv_size": [w, h]} if o in ("up", "down") else {"uv": [u + w, v], "uv_size": [-w, h]}
        self.img, self.size = Image.fromarray(img, "RGBA"), size
        return True

    def json(self, g):
        bones = [{k: v for k, v in b.items() if k != "cubes" or v} for b in g.bones]
        return {"format_version": "1.16.0", "minecraft:geometry": [{
            "description": {"identifier": g.ident, "texture_width": self.size[0], "texture_height": self.size[1],
                            "visible_bounds_width": g.bounds[0], "visible_bounds_height": g.bounds[1],
                            "visible_bounds_offset": list(g.offset)},
            "bones": bones}]}


def tones(pal, t):
    out = np.zeros((len(t), 3))
    for lo, name in ((-9, "deep"), (0.24, "shade"), (0.46, "base"), (0.66, "light")):
        out[t > lo] = pal[name]
    return out


def toon(blobs, pal, line=0.15, soft=0.75, rough=0.03, extra=None, bias=0.0, up=0.83, contour=1.0):
    def f(t):
        n, gap, who, q, tags = surface(blobs, t.P)
        k = 1 + (grain(t.P) - 0.5) * rough
        k = np.where(t.F == INDEX["up"], k * (up + (1 - up) * np.clip(n[:, 1] * 1.15, 0, 1) ** 2), k)
        k = np.where(t.F == INDEX["down"], k * 1.10, k)
        v = 0.66 + 0.40 * n[:, 1] + 0.12 * np.abs(n[:, 2]) - 0.20 * np.abs(n[:, 0]) + bias
        v = np.where(gap < soft, v - (soft - gap) / soft * 0.24, v) + (noise(t.P, 2.2, 3) - 0.5) * 0.06
        c = tones(pal, v)
        ink = lerp(col(pal["line"]), col(pal["deep"]), 0.25 + np.clip(gap / line, 0, 1) * 0.6)
        c = np.where((gap < line)[:, None], lerp(c, ink, np.full(len(c), contour)), c)
        if extra:
            c = extra(t, n, c, gap, who, tags)
        return c * k[:, None]
    return f


def scale_field(u, v, reach=1.45):
    r0 = np.floor(v)
    out_t, out_e, out_c, out_r = np.zeros_like(u), np.ones_like(u), np.zeros_like(u), r0.copy()
    done = np.zeros(len(u), bool)
    for r in (r0 - 1, r0):
        dv = v - r
        off = np.where(np.mod(r, 2) > 0.5, 0.5, 0.0)
        c = np.round(u - off)
        du = np.abs(u - off - c)
        hw = 0.53 * np.clip(1 - np.clip(dv / reach, 0, 1) ** 2.4, 0, 1) ** 0.62
        m = ~done & (du < hw) & (dv < reach)
        out_t[m], out_c[m], out_r[m] = (dv / reach)[m], c[m], r[m]
        out_e[m] = np.minimum((hw - du) / 0.5, 1 - dv / reach)[m]
        done |= m
    return out_t, out_e, out_c, out_r


def hair(base, along, across, length, width, pal, seed=1, gap=2.6, wide=2.6, sway=2.0, short=0.45, taper=0.8, dense=3, curve=0.0,
         full=0.0, lean=0.0, crown=0.6, ink=0.55, bias=0.0):
    base, along, across = col(base), col(along), col(across)

    def f(t):
        q = t.P - base
        x, y = q @ along, q @ across + width / 2
        n = max(2, int(round(width / gap)))
        c = np.zeros((len(x), 4))
        for layer in range(dense):
            for i in range(n):
                r1, r2, r3 = (float(hash1(i * 7 + layer * 131 + k, seed)[0]) for k in (1, 2, 3))
                mid = 1 - abs((i + 0.5) / n * 2 - 1) ** 2.2 * crown
                ln = max(full, length * (short + (1 - short) * r1) * mid * (1 - layer * 0.17))
                y0 = (i + 0.5 + (layer % 2) * 0.5 - 0.25) * width / n
                s = np.clip(x / max(ln, 0.1), 0, 1)
                cy = (y0 + (r2 - 0.5) * sway * 2 * s ** 1.5 + math.copysign(1, r3 - 0.5) * sway * 0.45 * np.sin(s * 4.2 + r2 * 6) * s
                      + curve * s ** 2 + lean * x)
                hw = wide * 0.5 * (1.15 - 0.12 * layer) * np.clip(1 - s, 0, 1) ** taper + 0.02
                m = (x <= ln) & (np.abs(y - cy) < hw)
                if not m.any():
                    continue
                e = (y - cy)[m] / hw[m]
                k = tones(pal, 0.40 + 0.09 * layer + 0.16 * r3 - 0.30 * np.abs(e + 0.3) + 0.26 * s[m] + bias)
                k = np.where((np.abs(y - cy)[m] > hw[m] - ink)[:, None], col(pal["line"]), k)
                c[m, :3], c[m, 3] = k, 255
        c[:, :3] *= (1 + (grain(t.P, 0.5, seed) - 0.5) * 0.06)[:, None]
        return c
    return f


def plain(pal, rough=0.05, top=0.72, side=0.52, low=0.18):
    lift = np.array([side, side, side, side, top, low])

    def f(t):
        return tones(pal, lift[t.F] + (noise(t.P, 1.2, 5) - 0.5) * 0.16) * (1 + (grain(t.P) - 0.5) * rough)[:, None]
    return f


def flat(c, rough=0.06):
    return lambda t: col(c)[None, :] * (1 + (grain(t.P) - 0.5) * rough)[:, None]


def ring_card(g, bone, pivot, width, length, paint, dens, y=0.0, thick=0.1):
    x, yy, z = pivot
    g.box(bone, (x - width / 2, yy + y - thick / 2, z), (width, thick, length), paint, only=("up", "down"), dens=dens, keep=True)


def portrait(parts, size, view, pad=0.0, ss=8, light=(-0.45, 0.85, -0.55), box=None):
    unit = lambda v: np.asarray(v, float) / np.linalg.norm(v)
    fwd = unit([-v for v in view])
    right = unit(np.cross((0, 1, 0), fwd))
    M = np.stack([right, -np.cross(fwd, right), fwd])
    lt = unit(light)
    quads = []
    for bones, tex, pose in parts:
        art = np.asarray(tex.convert("RGBA"))
        xf = bone_transforms(bones, pose)
        for b in bones:
            f = xf[b["name"]]
            for c in b.get("cubes", []):
                pts = cube_face_points(c)
                for face, spec in c["uv"].items():
                    o, a, e = (np.array(f(pts[face](*q)), float) for q in ((0, 0), (1, 0), (0, 1)))
                    n = np.cross(a - o, e - o)
                    ln = np.linalg.norm(n)
                    if ln < 1e-9:
                        continue
                    quads.append((M @ o, M @ (a - o), M @ (e - o), abs(float(n @ lt)) / ln, spec, art))
    corners = np.array([o + a * i + e * j for o, a, e, *_ in quads for i in (0, 1) for j in (0, 1)])
    lo, hi = (corners[:, :2].min(0), corners[:, :2].max(0)) if box is None else (np.array(box[:2]), np.array(box[2:]))
    n = size * ss
    k = n * (1 - 2 * pad) / max(hi - lo)
    shift = n / 2 - (lo + hi) / 2 * k
    img, deep = np.zeros((n, n, 4)), np.full((n, n), np.inf)
    for o, a, e, lit, spec, art in quads:
        p, u, w = o[:2] * k + shift, a[:2] * k, e[:2] * k
        det = u[0] * w[1] - u[1] * w[0]
        if abs(det) < 1e-6:
            continue
        cs = np.array([p, p + u, p + w, p + u + w])
        x0, y0 = np.maximum(np.floor(cs.min(0)).astype(int), 0)
        x1, y1 = np.minimum(np.ceil(cs.max(0)).astype(int) + 1, n)
        if x0 >= x1 or y0 >= y1:
            continue
        X, Y = np.meshgrid(np.arange(x0, x1) + 0.5 - p[0], np.arange(y0, y1) + 0.5 - p[1])
        s, t = (X * w[1] - Y * w[0]) / det, (Y * u[0] - X * u[1]) / det
        z = o[2] + s * a[2] + t * e[2]
        ok = (s >= 0) & (s < 1) & (t >= 0) & (t < 1) & (z < deep[y0:y1, x0:x1])
        if not ok.any():
            continue
        (tu, tv), (tw, th) = spec["uv"], spec["uv_size"]
        tx = np.clip((tu + s * tw).astype(int), 0, art.shape[1] - 1)
        ty = np.clip((tv + t * th).astype(int), 0, art.shape[0] - 1)
        tex = art[ty, tx]
        ok &= tex[..., 3] > 100
        deep[y0:y1, x0:x1][ok] = z[ok]
        img[y0:y1, x0:x1][ok] = np.concatenate([np.clip(tex[ok][:, :3] * (0.55 + 0.45 * lit) * 1.1, 0, 255), np.full((ok.sum(), 1), 255.0)], 1)
    img = img.reshape(size, ss, size, ss, 4)
    mass = img[..., 3].sum((1, 3))
    rgb = (img[..., :3] * (img[..., 3:] / 255)).sum((1, 3)) / np.maximum(mass / 255, 1e-9)[..., None]
    return Image.fromarray(np.concatenate([rgb, mass[..., None] / ss ** 2], 2).round().astype(np.uint8), "RGBA")
