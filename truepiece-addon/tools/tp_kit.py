import json
import math
import random
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
BP = ROOT / "behavior_pack"
RP = ROOT / "resource_pack"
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

    def box(self, bone, origin, size, sw, faces=None, inflate=0, rotation=None, pivot=None, only=None):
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
                uv[f] = self.atlas.window(s, fw, fh)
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
