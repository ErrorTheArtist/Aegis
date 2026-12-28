import json
import math
from multiprocessing import cpu_count, get_context
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
BP = ROOT / "behavior_pack"
RP = ROOT / "resource_pack"
NS = "jujutsu"
FORMAT = "1.26.70"
FACES = ("north", "south", "east", "west", "up", "down")
NORMAL = {"north": (0, 0, -1), "south": (0, 0, 1), "east": (1, 0, 0), "west": (-1, 0, 0), "up": (0, 1, 0), "down": (0, -1, 0)}
GRID = 0.25
WORK = None


def wjson(path, obj, compact=False):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(obj, separators=(",", ":")) if compact else json.dumps(obj, indent=2, ensure_ascii=False)
    path.write_text(text + "\n")


def num(v):
    v = round(float(v), 4)
    return int(v) if v == int(v) else v


def clamp(v, a=0.0, b=1.0):
    return max(a, min(b, v))


def snap(v, g=GRID):
    return round(v / g) * g


def mix(a, b, t):
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))


def dim(c, k):
    return tuple(ch * k for ch in c[:3])


def grain(p, step=0.25, seed=0):
    x, y, z = (int(math.floor(v / step)) for v in p)
    h = (x * 73856093) ^ (y * 19349663) ^ (z * 83492791) ^ (seed * 2654435761)
    h = (h ^ (h >> 13)) * 1274126177
    return ((h ^ (h >> 16)) & 0xFFFF) / 65535.0


def noise(p, step, seed=0):
    q = [v / step for v in p]
    i = [math.floor(v) for v in q]
    f = [v - k for v, k in zip(q, i)]
    f = [v * v * (3 - 2 * v) for v in f]
    out = 0.0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (f[0] if dx else 1 - f[0]) * (f[1] if dy else 1 - f[1]) * (f[2] if dz else 1 - f[2])
                out += w * grain((i[0] + dx + 0.5, i[1] + dy + 0.5, i[2] + dz + 0.5), 1.0, seed)
    return out


def rot_matrix(rx, ry, rz):
    ax, ay, az = math.radians(-rx), math.radians(ry), math.radians(-rz)
    cx, sx, cy, sy, cz, sz = math.cos(ax), math.sin(ax), math.cos(ay), math.sin(ay), math.cos(az), math.sin(az)
    a = ((1, 0, 0), (0, cx, -sx), (0, sx, cx))
    b = ((cy, 0, sy), (0, 1, 0), (-sy, 0, cy))
    c = ((cz, -sz, 0), (sz, cz, 0), (0, 0, 1))
    mm = lambda m, n: tuple(tuple(sum(m[i][k] * n[k][j] for k in range(3)) for j in range(3)) for i in range(3))
    return mm(c, mm(b, a))


def turn(m, p):
    return tuple(sum(m[i][k] * p[k] for k in range(3)) for i in range(3))


def paint_item(i):
    return WORK._paint(WORK.items[i])


def compose(m, n):
    return tuple(tuple(sum(m[i][k] * n[k][j] for k in range(3)) for j in range(3)) for i in range(3))


def euler(m):
    ay = math.asin(clamp(-m[2][0], -1, 1))
    return (-math.degrees(math.atan2(m[2][1], m[2][2])), math.degrees(ay), -math.degrees(math.atan2(m[1][0], m[0][0])))


class Blob:
    def __init__(self, c, r, rot=(0, 0, 0), tag=None, line=True):
        self.c, self.r, self.rot, self.line = tuple(c), tuple(r), tuple(rot), line
        self.tag = tag if tag is not None else id(self)
        self.m = rot_matrix(*rot)
        self.t = tuple(zip(*self.m))

    def mirror(self):
        rx, ry, rz = self.rot
        b = Blob((-self.c[0], self.c[1], self.c[2]), self.r, (rx, -ry, -rz), None, self.line)
        b.tag = ("m", self.tag)
        return b

    def at(self, p):
        q = turn(self.t, (p[0] - self.c[0], p[1] - self.c[1], p[2] - self.c[2]))
        u = [q[i] / self.r[i] for i in range(3)]
        g = [u[i] / self.r[i] for i in range(3)]
        k = math.sqrt(u[0] * u[0] + u[1] * u[1] + u[2] * u[2])
        gl = math.sqrt(g[0] * g[0] + g[1] * g[1] + g[2] * g[2])
        if gl < 1e-9:
            return -min(self.r), (0, 1, 0)
        n = turn(self.m, (g[0] / gl, g[1] / gl, g[2] / gl))
        return k * (k - 1) / gl, n

    def span(self, axis, p):
        o = turn(self.t, tuple(p[i] - self.c[i] for i in range(3)))
        d = self.t[0][axis], self.t[1][axis], self.t[2][axis]
        a = sum((d[i] / self.r[i]) ** 2 for i in range(3))
        b = 2 * sum(o[i] * d[i] / self.r[i] ** 2 for i in range(3))
        c = sum((o[i] / self.r[i]) ** 2 for i in range(3)) - 1
        disc = b * b - 4 * a * c
        if disc <= 0:
            return None
        s = math.sqrt(disc)
        return p[axis] + (-b - s) / (2 * a), p[axis] + (-b + s) / (2 * a)


def both(blobs):
    return list(blobs) + [b.mirror() for b in blobs]


def flipped(blobs):
    return [b.mirror() for b in blobs]


def surface(blobs, p):
    for _ in range(2):
        d, n = min((b.at(p) for b in blobs), key=lambda t: t[0])
        p = (p[0] - n[0] * d, p[1] - n[1] * d, p[2] - n[2] * d)
    best = second = None
    for b in blobs:
        d, n = b.at(p)
        if best is None or d < best[0]:
            if best is not None and best[2].tag != b.tag and b.line and best[2].line:
                second = best if second is None or best[0] < second[0] else second
            best = (d, n, b)
        elif b.tag != best[2].tag and b.line and best[2].line and (second is None or d < second[0]):
            second = (d, n, b)
    gap = second[0] - best[0] if second is not None and second[2].tag != best[2].tag else 9.0
    return best[1], gap, best[2], (second[1] if second else None), p


class Model:
    def __init__(self, ident, dens=4, bounds=(4, 4), offset=(0, 1, 0), tall=1.0, neck=0.0):
        self.tall, self.neck = tall, neck
        self.ident, self.dens, self.bounds, self.offset = ident, dens, bounds, offset
        self.bones, self.by, self.items = [], {}, []
        self.img = None

    def lift(self, y):
        return y * self.tall if y <= self.neck else y + self.neck * (self.tall - 1)

    def bone(self, name, parent=None, pivot=(0, 0, 0), rot=None):
        pivot = (pivot[0], self.lift(pivot[1]), pivot[2])
        b = {"name": name, "pivot": [num(p) for p in pivot]}
        if parent:
            b["parent"] = parent
        if rot:
            b["rotation"] = [num(x) for x in rot]
        b["cubes"] = []
        self.bones.append(b)
        self.by[name] = b
        return name

    def box(self, bone, o, s, paint, rot=None, pivot=None, only=None, dens=None, keep=False):
        self.items.append({"bone": bone, "o": tuple(o), "s": tuple(s), "paint": paint, "rot": rot, "pivot": pivot,
                           "only": only or FACES, "dens": dens or self.dens, "keep": keep})

    def loft(self, bone, blobs, lo, hi, paint, step=1.5, cost=0.5, axis=1, most=5, grow=0.0, least=0.5, phase=0.0):
        cross = 2 if axis == 1 else 1
        count = max(1, round((hi - lo) / step))
        cuts = [snap(lo + (hi - lo) * i / count) + phase for i in range(count + 1)]
        x0 = min(b.c[0] - max(b.r) for b in blobs) - 1
        x1 = max(b.c[0] + max(b.r) for b in blobs) + 1
        cells = [snap(x0) + phase + GRID * (i + 0.5) for i in range(int((x1 - x0) / GRID) + 1)]
        for a, b in zip(cuts, cuts[1:]):
            if b - a < 1e-6:
                continue
            rows = []
            for x in cells:
                p = [x, 0.0, 0.0]
                p[axis] = (a + b) / 2
                hit = [s for s in (blob.span(cross, p) for blob in blobs) if s]
                rows.append((min(s[0] for s in hit) - grow, max(s[1] for s in hit) + grow) if hit else None)
            i = 0
            while i < len(rows):
                if rows[i] is None:
                    i += 1
                    continue
                j = i
                while j < len(rows) and rows[j] is not None:
                    j += 1
                for u, v, lo2, hi2 in self._columns(rows[i:j], cost, most):
                    lo2, hi2 = snap(lo2) + phase, snap(hi2) + phase
                    if hi2 - lo2 < least:
                        continue
                    left, wide = cells[i + u] - GRID / 2, (v - u) * GRID
                    if axis == 1:
                        self.box(bone, (left, a, lo2), (wide, b - a, hi2 - lo2), paint)
                    else:
                        self.box(bone, (left, lo2, a), (wide, hi2 - lo2, b - a), paint)
                i = j

    @staticmethod
    def _columns(rows, cost, most):
        n = len(rows)
        best = [[(0.0, 0, None)] + [None] * n]

        def fit(u, v):
            lows, highs = sorted(r[0] for r in rows[u:v]), sorted(r[1] for r in rows[u:v])
            a, b = lows[(v - u) // 2], highs[(v - u) // 2]
            return GRID * (sum(abs(r - a) for r in lows) + sum(abs(r - b) for r in highs)), a, b
        table = {}
        for u in range(n):
            for v in range(u + 1, n + 1):
                table[u, v] = fit(u, v)
        layers = [{0: (0.0, [])}]
        for _ in range(most):
            nxt = {}
            for u, (c, segs) in layers[-1].items():
                for v in range(u + 1, n + 1):
                    e, a, b = table[u, v]
                    t = c + e + cost
                    if v not in nxt or t < nxt[v][0]:
                        nxt[v] = (t, segs + [(u, v, a, b)])
            layers.append(nxt)
        return min((l[n] for l in layers if n in l), key=lambda x: x[0])[1]

    def ring(self, bone, c, rx, rz, thick, paint, n=12, high=None):
        high = high or thick
        for i in range(n):
            a = 2 * math.pi * i / n
            x, z = rx * math.sin(a), -rz * math.cos(a)
            b = 2 * math.pi * (i + 0.5) / n
            e = 2 * math.pi * (i - 0.5) / n
            dx, dz = rx * (math.sin(b) - math.sin(e)), -rz * (math.cos(b) - math.cos(e))
            chord = math.hypot(dx, dz) + thick * math.tan(math.pi / n)
            yaw = -math.degrees(math.atan2(dz, dx))
            at = (c[0] + x, c[1], c[2] + z)
            self.box(bone, (at[0] - chord / 2, at[1] - high / 2, at[2] - thick / 2), (chord, high, thick), paint, rot=(0, yaw, 0), pivot=at,
                     only=("north", "south", "up", "down"))

    def ball(self, bone, c, r, paint):
        for a, b, d in ((0.98, 0.44, 0.44), (0.44, 0.98, 0.44), (0.44, 0.44, 0.98), (0.79, 0.79, 0.33), (0.79, 0.33, 0.79), (0.33, 0.79, 0.79), (0.63, 0.63, 0.63)):
            s = (2 * r * a, 2 * r * b, 2 * r * d)
            self.box(bone, tuple(c[i] - s[i] / 2 for i in range(3)), s, paint)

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
            kept = []
            for f in it["faces"]:
                n = NORMAL[f]
                ax = next(i for i in range(3) if n[i])
                u, v = [i for i in range(3) if i != ax]
                q = [0.0, 0.0, 0.0]
                q[ax] = it["o"][ax] + (it["s"][ax] if n[ax] > 0 else 0) + 0.02 * n[ax]
                nu, nv = max(2, int(it["s"][u] / 0.2)), max(2, int(it["s"][v] / 0.2))
                hidden = True
                for i in range(nu):
                    for j in range(nv):
                        q[u] = it["o"][u] + it["s"][u] * (i + 0.5) / nu
                        q[v] = it["o"][v] + it["s"][v] * (j + 0.5) / nv
                        if not any(all(k["o"][m] - 1e-6 <= q[m] <= k["o"][m] + k["s"][m] + 1e-6 for m in range(3)) for k in others):
                            hidden = False
                            break
                    if not hidden:
                        break
                if not hidden:
                    kept.append(f)
            it["faces"] = kept

    def _paint(self, it):
        (ox, oy, oz), (w, h, d) = it["o"], it["s"]
        real = self.lift(oy + h) - self.lift(oy)
        at = {"north": lambda a, b: (ox + a * w, oy + h - b * h, oz), "south": lambda a, b: (ox + w - a * w, oy + h - b * h, oz + d),
              "west": lambda a, b: (ox, oy + h - b * h, oz + d - a * d), "east": lambda a, b: (ox + w, oy + h - b * h, oz + a * d),
              "up": lambda a, b: (ox + a * w, oy + h, oz + d - b * d), "down": lambda a, b: (ox + a * w, oy, oz + d - b * d)}
        dims = {"north": (w, real), "south": (w, real), "east": (d, real), "west": (d, real), "up": (w, d), "down": (w, d)}
        out = []
        for f in it["faces"]:
            tw, th = (max(1, int(round(v * it["dens"]))) for v in dims[f])
            data = bytearray()
            solid = False
            for j in range(th):
                for i in range(tw):
                    a, b = (i + 0.5) / tw, (j + 0.5) / th
                    c = it["paint"](at[f](a, b), f, a, b)
                    if c is None:
                        data += b"\0\0\0\0"
                    else:
                        solid = True
                        data += bytes([int(clamp(round(v), 0, 255)) for v in c[:3]] + [255])
            if solid:
                out.append((f, (tw, th), bytes(data)))
        return out

    def bake(self, sizes=((512, 512), (1024, 512), (1024, 1024))):
        global WORK
        self.cull()
        WORK = self
        with get_context("fork").Pool(min(4, cpu_count())) as pool:
            painted = pool.map(paint_item, range(len(self.items)), chunksize=8)
        tiles = []
        for it, faces in zip(self.items, painted):
            it["uv"] = {}
            tiles += [(Image.frombytes("RGBA", size, data), it, f) for f, size, data in faces]
        tiles.sort(key=lambda t: (-t[0].size[1], -t[0].size[0]))
        for size in sizes:
            if self._pack(tiles, size):
                break
        else:
            raise SystemExit("the texture doesn't fit")
        for it in self.items:
            if not it["uv"]:
                continue
            (ox, oy, oz), (w, h, d) = it["o"], it["s"]
            low = self.lift(oy)
            c = {"origin": [num(ox), num(low), num(oz)], "size": [num(w), num(self.lift(oy + h) - low), num(d)]}
            if it["rot"]:
                px, py, pz = it["pivot"] or [it["o"][i] + it["s"][i] / 2 for i in range(3)]
                c["pivot"] = [num(px), num(self.lift(py)), num(pz)]
                c["rotation"] = [num(v) for v in it["rot"]]
            c["uv"] = it["uv"]
            self.by[it["bone"]]["cubes"].append(c)
        self.texels = sum(t[0].size[0] * t[0].size[1] for t in tiles)

    def _pack(self, tiles, size):
        img = Image.new("RGBA", size, (0, 0, 0, 0))
        x = y = row = 0
        spots = []
        for t, it, f in tiles:
            w, h = t.size[0] + 2, t.size[1] + 2
            if x + w > size[0]:
                x, y, row = 0, y + row, 0
            if y + h > size[1]:
                return False
            spots.append((x + 1, y + 1))
            x, row = x + w, max(row, h)
        for (t, it, f), (u, v) in zip(tiles, spots):
            w, h = t.size
            for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                img.paste(t, (u + dx, v + dy))
            img.paste(t, (u, v))
            it["uv"][f] = {"uv": [u, v], "uv_size": [w, h]}
        self.img, self.size = img, size
        return True

    def json(self):
        bones = [{k: v for k, v in b.items() if k != "cubes" or v} for b in self.bones]
        return {"format_version": "1.16.0", "minecraft:geometry": [{
            "description": {"identifier": self.ident, "texture_width": self.size[0], "texture_height": self.size[1],
                            "visible_bounds_width": self.bounds[0], "visible_bounds_height": self.bounds[1],
                            "visible_bounds_offset": list(self.offset)},
            "bones": bones}]}
