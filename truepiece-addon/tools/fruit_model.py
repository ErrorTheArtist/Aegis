import math

from PIL import Image

from tp_kit import Atlas, Geo, geo_quads, jitter, mix, render_quads

GRIP_Y = 13.5
HOLD_ROT, HOLD_POS = 65.0, [0.71, 2.98, -9.6]
FIRST_ROT, FIRST_POS = [152.0, -9.0, 25.0], [-7.0, -3.0, -2.0]
UPRIGHT = -HOLD_ROT + 18.0
LIFT = 2.6
DROP_LIFT = 4.4
RADIUS = 3.2
CUTS = [-3.0, -2.1, -0.8, 0.8, 2.1, 3.0]

FRUITS = {
    "fruit_seiryu": {"skin": (62, 140, 204), "dark": (20, 58, 116), "light": (156, 218, 248), "stem": (58, 104, 46),
                     "leaf": (96, 176, 70), "vein": (60, 130, 50), "seed": 7301, "body": (2, 1, 20)},
    "fruit_hito": {"skin": (214, 92, 148), "dark": (128, 30, 86), "light": (252, 182, 214), "stem": (92, 70, 40),
                   "leaf": (104, 182, 76), "vein": (64, 132, 52), "seed": 7302, "body": (0, 1, 30)},
    "fruit_nika": {"skin": (138, 82, 184), "dark": (72, 34, 116), "light": (206, 164, 240), "stem": (92, 70, 40),
                   "leaf": (104, 182, 76), "vein": (64, 132, 52), "seed": 7303, "body": (2, 1, 30)},
    "fruit_daibutsu": {"skin": (232, 176, 52), "dark": (150, 92, 20), "light": (255, 232, 150), "stem": (92, 70, 40),
                       "leaf": (104, 182, 76), "vein": (64, 132, 52), "seed": 7304, "body": (0, 1, 26)},
    "fruit_pika": {"skin": (255, 242, 168), "dark": (226, 158, 26), "light": (255, 255, 236), "stem": (92, 70, 40),
                   "leaf": (104, 182, 76), "vein": (64, 132, 52), "seed": 7305, "body": (0, 2, -40, 140)},
    "fruit_gura": {"skin": (226, 236, 246), "dark": (26, 60, 118), "light": (255, 255, 255), "stem": (92, 70, 40),
                   "leaf": (104, 182, 76), "vein": (64, 132, 52), "seed": 7306, "body": (2, 0, 4)},
}


def paint_swirl(base, dark, light):
    def p(tile, rnd):
        n = tile.size[0]
        px = tile.load()
        for x in range(n):
            for y in range(n):
                px[x, y] = jitter(mix(light, base, 0.55 + 0.45 * y / n) + (255,), rnd, 0.03)
        step = 11
        for gy in range(-1, n // step + 2):
            for gx in range(-1, n // step + 2):
                cx = gx * step + (step // 2 if gy % 2 else 0) + rnd.uniform(-1.5, 1.5)
                cy = gy * step + rnd.uniform(-1.5, 1.5)
                turns = rnd.uniform(1.4, 1.9)
                spin = rnd.choice((-1, 1))
                start = rnd.uniform(0, 360)
                for i in range(160):
                    t = i / 159
                    ang = math.radians(start + spin * t * turns * 360)
                    rad = 0.6 + t * 4.6
                    x, y = int(round(cx + math.cos(ang) * rad)), int(round(cy + math.sin(ang) * rad))
                    if 0 <= x < n and 0 <= y < n:
                        px[x, y] = dark + (255,)
                    x2, y2 = int(round(cx + math.cos(ang) * (rad + 1))), int(round(cy + math.sin(ang) * (rad + 1)))
                    if 0 <= x2 < n and 0 <= y2 < n and px[x2, y2][:3] != dark:
                        px[x2, y2] = mix(px[x2, y2][:3], light, 0.5) + (255,)
    return p


def paint_stem(col):
    def p(tile, rnd):
        n = tile.size[0]
        px = tile.load()
        for x in range(n):
            for y in range(n):
                c = mix(col, (34, 58, 30), 0.35 if (x + y // 3) % 5 == 0 else 0)
                px[x, y] = jitter(c + (255,), rnd, 0.05)
    return p


def paint_leaf(col, vein):
    def p(tile, rnd):
        n = tile.size[0]
        px = tile.load()
        for x in range(n):
            for y in range(n):
                c = mix(col, (150, 214, 110), 0.25 * (1 - abs(y - n / 2) / (n / 2)))
                if abs(y - n / 2) < 1 or (x % 6 == 0 and abs(y - n / 2) < n / 2 - abs(x % 12 - 6)):
                    c = vein
                px[x, y] = jitter(c + (255,), rnd, 0.03)
    return p


def atlas_for(fid, soft=0.0):
    f = FRUITS[fid]
    a = Atlas(64, 32, f["seed"])
    dark = mix(f["dark"], f["skin"], soft)
    a.swatch("skin", paint_swirl(f["skin"], dark, f["light"]))
    a.swatch("skin2", paint_swirl(f["skin"], dark, f["light"]))
    a.swatch("stem", paint_stem(f["stem"]))
    a.swatch("leaf", paint_leaf(f["leaf"], f["vein"]))
    return a


class Placed:
    def __init__(self, geo, off, root):
        self.geo, self.off, self.root = geo, off, root

    def at(self, p):
        return (p[0] + self.off[0], p[1] + self.off[1], p[2] + self.off[2])

    def bone(self, name, parent, pivot, rotation=None):
        return self.geo.bone(name, parent or self.root, self.at(pivot), rotation)

    def box(self, bone, origin, size, sw, rotation=None, pivot=None, dens=4, faces=None):
        return self.geo.box(bone, self.at(origin), size, sw, faces=faces, rotation=rotation,
                            pivot=self.at(pivot) if pivot is not None else None, dens=dens)


def fruit_body(g):
    g.bone("obj", None, (0, 0, 0))
    for i, (y0, y1) in enumerate(zip(CUTS, CUTS[1:])):
        yc = (y0 + y1) / 2
        r = math.sqrt(max(0.5, RADIUS * RADIUS - yc * yc))
        n = r * 0.62
        g.box("obj", (-r, y0, -n), (2 * r, y1 - y0, 2 * n), "skin" if i % 2 else "skin2")
        g.box("obj", (-n, y0, -r), (2 * n, y1 - y0, 2 * r), "skin2" if i % 2 else "skin")
    g.bone("stem", "obj", (0, 2.8, 0))
    g.box("stem", (-0.35, 2.7, -0.35), (0.7, 1.4, 0.7), "stem", dens=2)
    for a in (200, 150, 100, 50, 0, -45):
        r = math.radians(a)
        x, y = 0.95 + 0.85 * math.cos(r), 4.5 + 0.85 * math.sin(r)
        g.box("stem", (x - 0.28, y - 0.28, -0.28), (0.56, 0.56, 0.56), "stem", rotation=(0, 0, a), pivot=(x, y, 0), dens=2)
    g.box("stem", (-3.1, 3.0, -0.8), (2.8, 0.24, 1.6), "leaf", rotation=(0, -18, 16), pivot=(-0.3, 3.1, 0), dens=4)


def held_geometry(fid):
    a = atlas_for(fid)
    geo = Geo(f"geometry.truepiece.held_{fid}", a, bounds=(3, 3), offset=(0, 1, 0))
    geo.bone("item", None, (0, 24, 0))
    geo.by["item"]["binding"] = "q.item_slot_to_bone_name(c.item_slot)"
    centre = (0, GRIP_Y + LIFT, 0)
    geo.bone("base", "item", centre)
    fruit_body(Placed(geo, centre, "base"))
    return geo, a


def drop_geometry(fid):
    a = atlas_for(fid)
    geo = Geo(f"geometry.truepiece.drop_{fid}", a, bounds=(1.5, 1.5), offset=(0, 0.5, 0))
    geo.bone("root", None, (0, 0, 0))
    centre = (0, DROP_LIFT, 0)
    geo.bone("base", "root", centre)
    fruit_body(Placed(geo, centre, "base"))
    return geo, a


SWIRLS = [(0.3, 0.32, 0.13), (0.66, 0.28, 0.12), (0.84, 0.56, 0.1), (0.24, 0.66, 0.12), (0.56, 0.62, 0.13),
          (0.42, 0.9, 0.1), (0.74, 0.86, 0.1)]


def icon(fid, size=128):
    f = FRUITS[fid]
    a = atlas_for(fid, soft=0.35)
    geo = Geo(f"geometry.truepiece.icon_{fid}", a)
    geo.bone("base", None, (0, 0, 0))
    fruit_body(Placed(geo, (0, 0, 0), "base"))
    quads = geo_quads(geo.json()["minecraft:geometry"][0]["bones"], a.img)
    quads = [(q, tuple(min(255, int(c * 1.08)) for c in col[:3]) + (255,)) for q, col in quads]
    img = render_quads(quads, 128, view=(1.0, 0.7, -1.35), pad=0.06)
    px = img.load()
    hi, lo, gap, *floor = f["body"]
    floor = floor[0] if floor else 0

    def on_body(c):
        return c[3] > 200 and c[hi] > c[lo] + gap and c[hi] >= floor
    body = [(x, y) for x in range(128) for y in range(128) if on_body(px[x, y])]
    x0, x1 = min(x for x, _ in body), max(x for x, _ in body)
    y0, y1 = min(y for _, y in body), max(y for _, y in body)
    w, h = x1 - x0, y1 - y0
    for k, (u, v, r) in enumerate(SWIRLS):
        cx, cy, rad = x0 + u * w, y0 + v * h, r * w
        spin = 1 if k % 2 else -1
        for i in range(400):
            t = i / 399
            ang = math.radians(k * 50 + spin * t * 1.7 * 360)
            rr = rad * (0.12 + 0.88 * t)
            for dx in range(-2, 3):
                for dy in range(-2, 3):
                    x, y = int(cx + math.cos(ang) * rr) + dx, int(cy + math.sin(ang) * rr) + dy
                    if 0 <= x < 128 and 0 <= y < 128 and dx * dx + dy * dy <= 4:
                        if on_body(px[x, y]):
                            px[x, y] = f["dark"] + (255,)
    return img if size == 128 else img.resize((size, size), Image.LANCZOS)


def held_animations():
    return {
        "animation.truepiece.held.third": {"loop": True, "bones": {
            "item": {"position": HOLD_POS, "rotation": [HOLD_ROT, 0.0, 0.0]},
            "base": {"rotation": [UPRIGHT, 0.0, 0.0]}}},
        "animation.truepiece.held.first": {"loop": True, "bones": {
            "item": {"position": FIRST_POS, "rotation": FIRST_ROT}}},
        "animation.truepiece.fruit.sway": {"loop": True, "bones": {
            "obj": {"rotation": ["math.sin(q.life_time * 70) * 4", "math.sin(q.life_time * 45) * 14", "0"]}}},
        "animation.truepiece.fruit.stem": {"loop": True, "bones": {
            "stem": {"rotation": ["math.sin(q.life_time * 110) * 5", "0", "math.sin(q.life_time * 150 + 40) * 7"]}}},
        "animation.truepiece.drop.float": {"loop": True, "bones": {
            "obj": {"rotation": ["0", "q.life_time * 80", "0"],
                    "position": ["0", "math.sin(q.life_time * 150) * 0.9", "0"]}}},
    }


def empty_geometry():
    return {"format_version": "1.16.0", "minecraft:geometry": [{
        "description": {"identifier": "geometry.truepiece.empty", "texture_width": 16, "texture_height": 16,
                        "visible_bounds_width": 1, "visible_bounds_height": 1, "visible_bounds_offset": [0, 0, 0]},
        "bones": [{"name": "item", "pivot": [0, 24, 0], "binding": "q.item_slot_to_bone_name(c.item_slot)"}]}]}


def empty_texture():
    return Image.new("RGBA", (16, 16), (0, 0, 0, 0))
