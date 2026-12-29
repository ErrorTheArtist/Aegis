import math

from PIL import Image

from sculpt import NS, RP, num, wjson

OPP = {"north": "south", "south": "north", "east": "west", "west": "east", "up": "down", "down": "up"}


class Sheet:
    def __init__(self, w, h):
        self.size, self.spots, self.x, self.y, self.row = (w, h), {}, 0, 0, 0

    def spot(self, name, w, h):
        if self.x + w > self.size[0]:
            self.x, self.y, self.row = 0, self.y + self.row, 0
        if self.y + h > self.size[1] or w > self.size[0]:
            raise SystemExit(f"{name} doesn't fit on the sheet")
        self.spots[name] = (self.x, self.y, w, h)
        self.x, self.row = self.x + w, max(self.row, h)
        return self

    def paint(self, images):
        out = Image.new("RGBA", self.size, (0, 0, 0, 0))
        for name, img in images.items():
            x, y, w, h = self.spots[name]
            if img.size != (w, h):
                raise SystemExit(f"{name} is {img.size}, not {(w, h)}")
            out.paste(img, (x, y))
        return out

    def uv(self, spec):
        name, *rest = spec if isinstance(spec, tuple) else (spec,)
        x, y, w, h = self.spots[name]
        a, b, c, d = rest[0] if rest else (0, 0, 1, 1)
        return {"uv": [num(x + a * w), num(y + b * h)], "uv_size": [num((c - a) * w), num((d - b) * h)]}


class Planes:
    def __init__(self, ident, sheet, bounds, offset=(0, 1, 0)):
        self.ident, self.sheet, self.bounds, self.offset = ident, sheet, bounds, offset
        self.bones, self.by = [], {}

    def bone(self, name, parent=None, pivot=(0, 0, 0), rot=None):
        b = {"name": name, "pivot": [num(v) for v in pivot]}
        if parent:
            b["parent"] = parent
        if rot:
            b["rotation"] = [num(v) for v in rot]
        b["cubes"] = []
        self.bones.append(b)
        self.by[name] = b
        return name

    def follow(self, rig, names):
        for n in names:
            b = rig[n]
            self.bone(n, b.get("parent"), b["pivot"], b.get("rotation"))

    def box(self, bone, o, s, faces, rot=None, pivot=None):
        c = {"origin": [num(v) for v in o], "size": [num(v) for v in s]}
        if rot:
            c["pivot"] = [num(v) for v in (pivot or [o[i] + s[i] / 2 for i in range(3)])]
            c["rotation"] = [num(v) for v in rot]
        c["uv"] = {f: self.sheet.uv(v) for f, v in faces.items()}
        self.by[bone]["cubes"].append(c)

    def sheet_x(self, bone, x, y, z, h, d, spec, rot=None, pivot=None, gap=0.0, faces=("east", "west")):
        self.box(bone, (x - gap, y, z), (2 * gap, h, d), {f: spec for f in faces}, rot, pivot)

    def sheet_y(self, bone, x, y, z, w, d, spec, rot=None, pivot=None, gap=0.0, faces=("up", "down")):
        self.box(bone, (x, y - gap, z), (w, 2 * gap, d), {f: spec for f in faces}, rot, pivot)

    def sheet_z(self, bone, x, y, z, w, h, spec, rot=None, pivot=None, gap=0.0, faces=("north", "south")):
        self.box(bone, (x, y, z - gap), (w, h, 2 * gap), {f: spec for f in faces}, rot, pivot)

    def json(self):
        w, h = self.sheet.size
        return {"format_version": "1.16.0", "minecraft:geometry": [{
            "description": {"identifier": self.ident, "texture_width": w, "texture_height": h, "visible_bounds_width": self.bounds[0],
                            "visible_bounds_height": self.bounds[1], "visible_bounds_offset": list(self.offset)},
            "bones": [{k: v for k, v in b.items() if k != "cubes" or v} for b in self.bones]}]}


def model(name, geo):
    wjson(RP / "models" / "entity" / f"{name}.geo.json", geo.json(), compact=True)


def picture(name, img):
    path = RP / "textures" / "entity" / NS / "fx" / f"{name}.png"
    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(path, optimize=True)
    return f"textures/entity/{NS}/fx/{name}"


def tiles(round_, low, high, r):
    out = []
    for j in range(len(low)):
        a, b = low[j], high[j]
        mid = (a + b) / 2
        tall = 2 * r * math.tan((b - a) / 2)
        wide = 2 * r * math.tan(math.pi / round_) * max(math.cos(a), math.cos(b), math.cos(mid) if a * b < 0 else 0)
        for i in range(round_):
            out.append((-math.degrees(mid), i * 360 / round_, wide, tall))
    return out
