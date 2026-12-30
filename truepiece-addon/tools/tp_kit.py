import json
import math
import random
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
BP = ROOT / "behavior_pack"
RP = ROOT / "resource_pack"
UI_FILES = ["ui/truepiece_hud.json", "ui/truepiece_book.json"]
NS = "truepiece"
ENTITY_FORMAT = "1.26.70"
ITEM_FORMAT = "1.26.70"


def wjson(path, obj, compact=False):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if compact:
        text = json.dumps(obj, separators=(",", ":"))
    else:
        text = json.dumps(obj, indent=2, ensure_ascii=False)
    path.write_text(text + "\n")


def r2(v):
    v = round(float(v), 3)
    return int(v) if v == int(v) else v


def clamp(v, a=0, b=255):
    return max(a, min(b, v))


def mix(a, b, t):
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(len(a)))


def shade(c, k):
    return tuple(clamp(int(round(ch * k))) for ch in c[:3]) + tuple(c[3:])


def jitter(c, rnd, amt):
    d = rnd.uniform(-amt, amt)
    return tuple(clamp(int(round(ch * (1 + d)))) for ch in c[:3]) + tuple(c[3:])


class Atlas:
    def __init__(self, size, tile, seed):
        self.size = size
        self.tile = tile
        self.img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        self.slots = {}
        self.rnd = random.Random(seed)
        self.pick = random.Random(seed + 1)

    def swatch(self, name, painter):
        i = len(self.slots)
        cols = self.size // self.tile
        x0, y0 = (i % cols) * self.tile, (i // cols) * self.tile
        if y0 >= self.size:
            raise ValueError("atlas full")
        tile = Image.new("RGBA", (self.tile, self.tile), (0, 0, 0, 0))
        painter(tile, self.rnd)
        self.img.paste(tile, (x0, y0))
        self.slots[name] = (x0, y0)
        return name

    def window(self, name, w, h):
        x0, y0 = self.slots[name]
        w = max(1, min(self.tile, int(round(w))))
        h = max(1, min(self.tile, int(round(h))))
        u = x0 + self.pick.randint(0, self.tile - w)
        v = y0 + self.pick.randint(0, self.tile - h)
        return {"uv": [u, v], "uv_size": [w, h]}

    def fixed(self, name, x, y, w, h):
        x0, y0 = self.slots[name]
        return {"uv": [x0 + x, y0 + y], "uv_size": [w, h]}


FACES = ("north", "south", "east", "west", "up", "down")
FACES6 = FACES


def face_dims(size):
    w, h, d = size
    return {"north": (w, h), "south": (w, h), "east": (d, h), "west": (d, h), "up": (w, d), "down": (w, d)}


class Geo:
    def __init__(self, ident, atlas, bounds=(4, 4), offset=(0, 1, 0)):
        self.ident = ident
        self.atlas = atlas
        self.bounds = bounds
        self.offset = offset
        self.bones = []
        self.by = {}

    def bone(self, name, parent=None, pivot=(0, 0, 0), rotation=None):
        b = {"name": name, "pivot": [r2(p) for p in pivot]}
        if parent:
            b["parent"] = parent
        if rotation:
            b["rotation"] = [r2(x) for x in rotation]
        b["cubes"] = []
        self.bones.append(b)
        self.by[name] = b
        return name

    def box(self, bone, origin, size, sw, faces=None, inflate=0, rotation=None, pivot=None, only=None, dens=1):
        faces = faces or {}
        dims = face_dims(size)
        uv = {}
        for f in FACES:
            if only is not None and f not in only:
                continue
            s = faces.get(f, sw)
            if s is None:
                continue
            if isinstance(s, dict):
                uv[f] = s
            else:
                fw, fh = dims[f]
                uv[f] = self.atlas.window(s, fw * dens, fh * dens)
        c = {"origin": [r2(o) for o in origin], "size": [r2(s) for s in size], "uv": uv}
        if inflate:
            c["inflate"] = r2(inflate)
        if rotation:
            c["rotation"] = [r2(x) for x in rotation]
            c["pivot"] = [r2(p) for p in (pivot if pivot is not None else
                                          (origin[0] + size[0] / 2, origin[1] + size[1] / 2, origin[2] + size[2] / 2))]
        self.by[bone]["cubes"].append(c)
        return c

    def json(self):
        bones = []
        for b in self.bones:
            b = dict(b)
            if not b["cubes"]:
                del b["cubes"]
            bones.append(b)
        return {"format_version": "1.16.0", "minecraft:geometry": [{
            "description": {"identifier": self.ident, "texture_width": self.atlas.size, "texture_height": self.atlas.size,
                            "visible_bounds_width": self.bounds[0], "visible_bounds_height": self.bounds[1],
                            "visible_bounds_offset": list(self.offset)},
            "bones": bones}]}


def noise_fill(tile, rnd, base, amt=0.06):
    px = tile.load()
    n = tile.size[0]
    for x in range(n):
        for y in range(n):
            px[x, y] = jitter(base + (255,) if len(base) == 3 else base, rnd, amt)


def paint_scales(base, light, dark, size=8, rows=None):
    def p(tile, rnd):
        n = tile.size[0]
        px = tile.load()
        noise_fill(tile, rnd, shade(base, 0.82), 0.04)
        rh = max(3, int(size * 0.62))
        for row in range(-1, n // rh + 2):
            off = (size // 2) if row % 2 else 0
            cy = row * rh
            for col in range(-1, n // size + 2):
                cx = col * size + off
                tone = rnd.uniform(-0.06, 0.06)
                for dx in range(-size // 2, size // 2 + 1):
                    for dy in range(0, rh + 2):
                        x, y = cx + dx, cy + dy
                        if not (0 <= x < n and 0 <= y < n):
                            continue
                        r = math.hypot(dx / (size / 2), (dy - rh * 0.15) / (rh + 1.2))
                        if r > 1.0:
                            continue
                        t = dy / (rh + 1.0)
                        c = mix(light, base, min(1.0, t * 1.4 + 0.15))
                        if r > 0.82:
                            c = dark
                        elif dx < -size * 0.12 and t < 0.45:
                            c = mix(c, light, 0.35)
                        px[x, y] = shade(c, 1 + tone) + (255,)
    return p


def paint_plates(base, line, band=6):
    def p(tile, rnd):
        n = tile.size[0]
        px = tile.load()
        for y in range(n):
            k = (y % band) / band
            for x in range(n):
                c = mix(shade(base, 1.08), shade(base, 0.9), k)
                if y % band == band - 1:
                    c = line
                px[x, y] = jitter(c + (255,), rnd, 0.035)
    return p


def paint_fur(base, light, dark):
    def p(tile, rnd):
        n = tile.size[0]
        px = tile.load()
        noise_fill(tile, rnd, base, 0.05)
        for _ in range(n * 3):
            x = rnd.randrange(n)
            y0 = rnd.randrange(n)
            ln = rnd.randint(5, 16)
            c = light if rnd.random() < 0.55 else dark
            drift = rnd.uniform(-0.25, 0.25)
            for i in range(ln):
                xx = int(round(x + drift * i)) % n
                yy = (y0 + i) % n
                px[xx, yy] = mix(px[xx, yy][:3], c, 0.75) + (255,)
    return p


def paint_horn(base, tip, ring):
    def p(tile, rnd):
        n = tile.size[0]
        px = tile.load()
        for y in range(n):
            t = y / (n - 1)
            for x in range(n):
                c = mix(tip, base, t)
                if y % 7 in (0, 1) and rnd.random() < 0.8:
                    c = mix(c, ring, 0.55)
                px[x, y] = jitter(c + (255,), rnd, 0.03)
    return p


def paint_solid(base, amt=0.05):
    def p(tile, rnd):
        noise_fill(tile, rnd, base, amt)
    return p


def save(img, path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(path)


def rot_matrix(rx, ry, rz):
    ax, ay, az = math.radians(-rx), math.radians(ry), math.radians(-rz)
    cx, sx, cy, sy, cz, sz = math.cos(ax), math.sin(ax), math.cos(ay), math.sin(ay), math.cos(az), math.sin(az)
    rxm = ((1, 0, 0), (0, cx, -sx), (0, sx, cx))
    rym = ((cy, 0, sy), (0, 1, 0), (-sy, 0, cy))
    rzm = ((cz, -sz, 0), (sz, cz, 0), (0, 0, 1))
    mm = lambda a, b: tuple(tuple(sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)) for i in range(3))
    return mm(rzm, mm(rym, rxm))


def apply(m, p):
    return tuple(sum(m[i][k] * p[k] for k in range(3)) for i in range(3))


def cube_face_points(c):
    (ox, oy, oz), (w, h, d) = c["origin"], c["size"]
    inf = c.get("inflate", 0)
    ox, oy, oz, w, h, d = ox - inf, oy - inf, oz - inf, w + 2 * inf, h + 2 * inf, d + 2 * inf
    geo = {
        "north": lambda a, b: (ox + a * w, oy + h - b * h, oz),
        "south": lambda a, b: (ox + w - a * w, oy + h - b * h, oz + d),
        "west": lambda a, b: (ox, oy + h - b * h, oz + d - a * d),
        "east": lambda a, b: (ox + w, oy + h - b * h, oz + a * d),
        "up": lambda a, b: (ox + a * w, oy + h, oz + d - b * d),
        "down": lambda a, b: (ox + a * w, oy, oz + d - b * d),
    }
    if c.get("rotation"):
        m, piv = rot_matrix(*c["rotation"]), c.get("pivot", [ox + w / 2, oy + h / 2, oz + d / 2])
        for k, fn in list(geo.items()):
            def turned(a, b, fn=fn):
                q = fn(a, b)
                r = apply(m, (q[0] - piv[0], q[1] - piv[1], q[2] - piv[2]))
                return (r[0] + piv[0], r[1] + piv[1], r[2] + piv[2])
            geo[k] = turned
    return geo


def bone_transforms(bones, pose=None):
    pose = pose or {}
    xf = {}
    for b in bones:
        ex = pose.get(b["name"], {})
        rot = [a + e for a, e in zip(b.get("rotation", [0, 0, 0]), ex.get("rotation", [0, 0, 0]))]
        pos = ex.get("position", [0, 0, 0])
        m, piv, par = rot_matrix(*rot), b.get("pivot", [0, 0, 0]), xf.get(b.get("parent"))

        def f(q, m=m, piv=piv, pos=pos, par=par):
            r = apply(m, (q[0] - piv[0], q[1] - piv[1], q[2] - piv[2]))
            q2 = (r[0] + piv[0] - pos[0], r[1] + piv[1] + pos[1], r[2] + piv[2] + pos[2])
            return par(q2) if par else q2
        xf[b["name"]] = f
    return xf


def geo_quads(bones, tex, pose=None, xform=None):
    px = tex.convert("RGBA").load()
    tw, th = tex.size
    xf = bone_transforms(bones, pose)
    out = []
    for b in bones:
        f = xf[b["name"]]
        for c in b.get("cubes", []):
            pts = cube_face_points(c)
            for face, spec in c["uv"].items():
                (u, v), (uw, vh) = spec["uv"], spec["uv_size"]
                nu, nv = max(1, int(round(abs(uw)))), max(1, int(round(abs(vh))))
                at = pts[face]
                for i in range(nu):
                    for j in range(nv):
                        tx, ty = int(u + (i + 0.5) * uw / nu), int(v + (j + 0.5) * vh / nv)
                        if not (0 <= tx < tw and 0 <= ty < th):
                            continue
                        col = px[tx, ty]
                        if col[3] == 0:
                            continue
                        quad = [f(at(a_, b_)) for a_, b_ in ((i / nu, j / nv), ((i + 1) / nu, j / nv),
                                                             ((i + 1) / nu, (j + 1) / nv), (i / nu, (j + 1) / nv))]
                        if xform:
                            quad = [xform(q) for q in quad]
                        out.append((quad, col))
    return out


def _norm(a):
    n = math.sqrt(a[0] * a[0] + a[1] * a[1] + a[2] * a[2]) or 1
    return (a[0] / n, a[1] / n, a[2] / n)


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def render_quads(quads, size, view=(1.0, 0.75, -1.25), pad=0.1, light=(-0.45, 0.85, -0.55), ss=4, emissive=False):
    fwd = _norm((-view[0], -view[1], -view[2]))
    right = _norm(_cross((0, 1, 0), fwd))
    up = _cross(fwd, right)
    lt = _norm(light)
    proj = []
    for quad, col in quads:
        pts = [(_dot(q, right), -_dot(q, up), _dot(q, fwd)) for q in quad]
        n = _norm(_cross(tuple(quad[1][i] - quad[0][i] for i in range(3)), tuple(quad[3][i] - quad[0][i] for i in range(3))))
        proj.append((pts, col, n))
    if not proj:
        return Image.new("RGBA", (size, size), (0, 0, 0, 0))
    xs = [p[0] for pts, _, _ in proj for p in pts]
    ys = [p[1] for pts, _, _ in proj for p in pts]
    span = max(max(xs) - min(xs), max(ys) - min(ys)) or 1
    k = size * ss * (1 - 2 * pad) / span
    cx, cy = (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2
    big = Image.new("RGBA", (size * ss, size * ss), (0, 0, 0, 0))
    from PIL import ImageDraw
    dr = ImageDraw.Draw(big)
    proj.sort(key=lambda t: -sum(p[2] for p in t[0]) / 4)
    for pts, col, n in proj:
        lit = 0.55 + 0.45 * abs(_dot(n, lt))
        if emissive and col[3] < 255:
            lit = 1.0
        c = tuple(clamp(int(col[i] * lit)) for i in range(3)) + (255,)
        dr.polygon([((p[0] - cx) * k + size * ss / 2, (p[1] - cy) * k + size * ss / 2) for p in pts], fill=c)
    return big.resize((size, size), Image.LANCZOS)


def clamp01(v):
    return max(0.0, min(1.0, v))


def turned(painter, op):
    def p(tile, rnd):
        tmp = Image.new("RGBA", tile.size, (0, 0, 0, 0))
        painter(tmp, rnd)
        tile.paste(tmp.transpose(op), (0, 0))
    return p


def solid(name, skip=()):
    return {f: (None if f in skip else name) for f in FACES6}


def bx(g, bone, origin, size, faces, dens=2, **kw):
    return g.box(bone, origin, size, None, faces, dens=dens, **kw)


def smooth(t):
    t = clamp01(t)
    return t * t * (3 - 2 * t)


def put(px, u, v, c):
    px[u, v] = tuple(c[:3]) + (255,)


def blend(px, u, v, c, k):
    put(px, u, v, mix(px[u, v][:3], c, k))


def mirror(o, s):
    return (-o[0] - s[0], o[1], o[2])


def flip_x(o):
    return (-o[0], o[1], o[2])


def fixed_flip(a, name, x, y, w, h):
    d = a.fixed(name, x, y, w, h)
    return {"uv": [d["uv"][0] + w, d["uv"][1]], "uv_size": [-w, h]}
