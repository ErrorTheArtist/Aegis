#!/usr/bin/env python3
import math

import nika_bound as NB
import nika_sun as NS
import tp_form as TF
from tp_kit import BP, ENTITY_FORMAT, RP, Atlas, Geo, blend, jitter, mix, noise_fill, put, save, shade, smooth, wjson

SKIN = (226, 168, 124)
SKIN_LIGHT = (244, 198, 158)
SKIN_DARK = (178, 120, 86)
HAKI = (22, 18, 28)
HAKI_SHINE = (78, 70, 98)
HAKI_RED = (140, 22, 32)
WHITE = (244, 242, 246)
INK = (16, 12, 14)
LEFT_INSET = 0.1
SKULL = ((-4.75, 23.4, -4.75), (9.5, 9.5, 9.5))


def paint_skin(base=SKIN, light=SKIN_LIGHT, dark=SKIN_DARK, blot=0.1):
    def p(tile, rnd):
        n = tile.size[0]
        px = tile.load()
        for x in range(n):
            for y in range(n):
                put(px, x, y, jitter(mix(light, base, smooth(0.2 + 0.7 * y / (n - 1))) + (255,), rnd, 0.022))
        for _ in range(n // 3):
            cx, cy, r = rnd.uniform(0, n), rnd.uniform(0, n), rnd.uniform(2.5, 6)
            for x in range(n):
                for y in range(n):
                    d = math.hypot(x - cx, y - cy) / r
                    if d < 1:
                        blend(px, x, y, dark, blot * (1 - d))
    return p


def paint_haki(base=HAKI, shine=HAKI_SHINE, red=HAKI_RED, flames=5):
    def p(tile, rnd):
        n = tile.size[0]
        px = tile.load()
        noise_fill(tile, rnd, base, 0.1)
        for _ in range(3):
            y0, amp, ph = rnd.uniform(0, n), rnd.uniform(0.6, 2.2), rnd.uniform(0, 6.3)
            for x in range(n):
                y = int(round(y0 + math.sin(x * 0.33 + ph) * amp)) % n
                blend(px, x, y, shine, 0.6)
                blend(px, x, (y + 1) % n, shine, 0.25)
        for _ in range(flames):
            x0, y0 = rnd.uniform(0, n), rnd.uniform(n * 0.35, n)
            h, w = rnd.uniform(7, 15), rnd.uniform(2.2, 4.2)
            for i in range(int(h * 3)):
                t = i / (h * 3)
                x = x0 + math.sin(t * 6 + x0) * 1.4
                half = w * (1 - t)
                for dx in range(-4, 5):
                    blend(px, int(round(x + dx * half / 4)) % n, int(round(y0 - t * h)) % n, red, 0.5 * (1 - t))
    return p


def seg_d(x, y, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    t = max(0.0, min(1.0, ((x - a[0]) * dx + (y - a[1]) * dy) / (dx * dx + dy * dy)))
    return math.hypot(x - a[0] - t * dx, y - a[1] - t * dy)


def path_d(x, y, pts):
    return min(seg_d(x, y, pts[i], pts[i + 1]) for i in range(len(pts) - 1))


def along(pts, x):
    for a, b in zip(pts, pts[1:]):
        if a[0] <= x <= b[0]:
            return a[1] + (b[1] - a[1]) * (x - a[0]) / (b[0] - a[0])
    return pts[0][1] if x < pts[0][0] else pts[-1][1]


def half(x, y):
    return (x + 0.5 if x < 16 else 31.5 - x), y + 0.5


def paint_fist_front(base, light, dark):
    def p(tile, rnd):
        n = tile.size[0]
        px = tile.load()
        noise_fill(tile, rnd, base, 0.06)
        for x in range(n):
            for y in range(n):
                k = (x % 6) / 5
                if x % 6 == 0:
                    blend(px, x, y, dark, 0.75)
                elif k > 0.6:
                    blend(px, x, y, light, 0.2)
                if y in (n // 2, n // 2 + 1):
                    blend(px, x, y, dark, 0.55)
                if y < 3:
                    blend(px, x, y, light, 0.3)
    return p


def F(side, top=None, bottom=None, north=None, south=None, skip=()):
    d = {"east": side, "west": side, "north": north or side, "south": south or side, "up": top or side,
         "down": bottom or side}
    for f in skip:
        d[f] = None
    return d


def humanoid_bones(g):
    b = g.bone("body", None, (0, 24, 0))
    for name, piv in (("rightArm", (-5, 22, 0)), ("leftArm", (5, 22, 0)), ("rightLeg", (-1.9, 12, 0)),
                      ("leftLeg", (1.9, 12, 0))):
        g.bone(name, None, piv)
    return b


FACES = ("sleep", "grin", "laugh")


def sway(bone, i, x, z, still=1.0):
    return {bone: {"rotation": [f"q.modified_move_speed * {x} + math.sin(q.life_time * {110 + 23 * (i % 5)} + {i * 47}) * {still}", "0",
                                f"math.sin(q.life_time * {140 + 17 * (i % 7)} + {i * 71}) * {z}"]}}


def gear_animations():
    bound, bound_h = {}, {}
    for i in range(len(NB.STEAM)):
        u = f"math.mod(q.life_time * {0.42 + 0.07 * (i % 4):.2f} + {i * 0.37:.2f}, 1)"
        bound[f"st{i}"] = {"position": [f"math.sin({u} * 180 + {i * 50}) * 0.7", f"{u} * 3.4", f"{u} * 1.2"], "scale": f"0.45 + math.sin({u} * 180) * 0.7"}
    for i in range(2):
        bound[f"sash{i}"] = {"rotation": [f"q.modified_move_speed * {22 + 6 * i} + math.sin(q.life_time * {150 + 40 * i}) * 3", "0",
                                          f"math.sin(q.life_time * {120 + 30 * i}) * 3"]}
    for i in range(NB.LOCKS):
        bound_h.update(sway(f"hc{i}", i, -5, 1.0, 1.4))
        bound_h.update(sway(f"hc{i}b", i + 3, -9, 1.6, 2.6))
    hidden = {b: {"scale": 0} for b in ("body", "rightLeg", "leftLeg")}
    fp = {"rArmBig": {"scale": 0.55}, "lArmBig": {"scale": 0.55}, **hidden}
    sun_h = {}
    for i in range(NS.LOCKS):
        sun_h.update(sway(f"hc{i}", i, -5, 2.0, 2.0))
        sun_h.update(sway(f"hc{i}a", i + 2, -6, 3.0, 4.0))
        sun_h.update(sway(f"hc{i}b", i + 4, -9, 5.0, 7.0))
    sun_b = {"halo": {"rotation": ["0", "0", "math.sin(q.life_time * 35) * 4"], "position": ["0", "math.sin(q.life_time * 70) * 0.35", "0"]}}
    for i in range(NS.HALO_PUFFS):
        sun_b[f"hl{i}"] = {"position": ["0", f"math.sin(q.life_time * 140 + {i * 67}) * 0.35", "0"], "scale": f"1 + math.sin(q.life_time * 110 + {i * 41}) * 0.08"}
    for i in range(2):
        sun_b[f"sash{i}"] = {"rotation": [f"q.modified_move_speed * {20 + 6 * i} + math.sin(q.life_time * {150 + 40 * i}) * 4",
                                          "0", f"-q.modified_move_speed * {26 - 8 * i} - math.sin(q.life_time * {120 + 30 * i}) * 3"]}
    for tag in ("r", "l"):
        sun_b[f"skirt_{tag}"] = {"rotation": [f"q.modified_move_speed * 18 + math.sin(q.life_time * {160 if tag == 'r' else 175}) * 2", "0", "0"]}
    joke = "math.mod(q.life_time + 2.0, 6.0) < 1.4"
    faces = {None: {"laugh": {"scale": f"{joke} ? 1.0 : 0.0"}, "grin": {"scale": f"{joke} ? 0.0 : 1.0"}, "sleep": {"scale": 0}}}
    for mood in FACES:
        faces[mood] = {k: {"scale": 1 if k == mood else 0} for k in FACES}
    gone = {"head": {"scale": 0}}
    moods = {f"animation.truepiece.sun.{mood or 'head'}": {"loop": True, "bones": {**sun_h, **plates}} for mood, plates in faces.items()}
    return {"animation.truepiece.bound.body": {"loop": True, "bones": bound},
            "animation.truepiece.bound.head": {"loop": True, "bones": bound_h},
            "animation.truepiece.bound.first_person": {"loop": True, "bones": fp},
            "animation.truepiece.bound.head_fp": {"loop": True, "bones": gone},
            "animation.truepiece.sun.head_fp": {"loop": True, "bones": gone},
            "animation.truepiece.sun.body_fp": {"loop": True, "bones": hidden},
            **moods,
            "animation.truepiece.sun.body": {"loop": True, "bones": sun_b}}


def worn(kind):
    sheet, head, body = {"bound": NB, "sun": NS}[kind].built()
    return sheet.img, TF.Worn(sheet, head), TF.Worn(sheet, body)


def attachable(item, tex, geo, anim, fp):
    desc = {"identifier": f"truepiece:{item}",
            "materials": {"default": "armor", "enchanted": "armor_enchanted"},
            "textures": {"default": f"textures/models/armor/truepiece/{tex}", "enchanted": "textures/misc/enchanted_item_glint"},
            "geometry": {"default": f"geometry.truepiece.{geo}"},
            "animations": {"sway": f"animation.truepiece.{anim}", "fp": f"animation.truepiece.{fp}"},
            "scripts": {"animate": ["sway", {"fp": "c.is_first_person"}]},
            "render_controllers": ["controller.render.armor"]}
    wjson(RP / "attachables" / f"{item}.json", {"format_version": "1.10.0", "minecraft:attachable": {"description": desc}})


def gear_files():
    for kind in ("bound", "sun"):
        img, head, body = worn(kind)
        for g in (head, body):
            wjson(RP / "models" / "entity" / f"{g.ident.split('.')[-1]}.geo.json", g.json(), compact=True)
        save(img, RP / "textures" / "models" / "armor" / "truepiece" / f"nika_{kind}.png")
        attachable(f"nika_{kind}_head", f"nika_{kind}", f"{kind}_head", f"{kind}.head", f"{kind}.head_fp")
        attachable(f"nika_{kind}_body", f"nika_{kind}", f"{kind}_body", f"{kind}.body", "bound.first_person" if kind == "bound" else "sun.body_fp")
    for mood in FACES:
        attachable(f"nika_sun_{mood}", "nika_sun", "sun_head", f"sun.{mood}", "sun.head_fp")
    return gear_animations()


PALS = {
    "rubber": {"base": SKIN, "light": SKIN_LIGHT, "dark": SKIN_DARK, "line": shade(SKIN_DARK, 0.85), "cuff": SKIN_DARK},
    "haki": {"base": HAKI, "light": HAKI_SHINE, "dark": (6, 4, 8), "line": HAKI_RED, "cuff": HAKI_RED},
    "nika": {"base": mix(SKIN, (255, 236, 214), 0.3), "light": (255, 240, 222), "dark": SKIN, "line": (255, 214, 120),
             "cuff": WHITE},
}
SKINS = list(PALS)


def paint_arm(pal):
    def p(tile, rnd):
        if pal is PALS["haki"]:
            paint_haki(pal["base"], pal["light"], pal["line"], 4)(tile, rnd)
            return
        n = tile.size[0]
        px = tile.load()
        for x in range(n):
            for y in range(n):
                put(px, x, y, jitter(mix(pal["light"], pal["base"], 0.55) + (255,), rnd, 0.012))
    return p


def paint_cuff(pal):
    def p(tile, rnd):
        noise_fill(tile, rnd, pal["cuff"], 0.05)
    return p


def gomu_atlas(pal, seed=7410):
    a = Atlas(128, 32, seed)
    a.swatch("arm", paint_arm(pal))
    a.swatch("arm_dk", paint_arm({**pal, "light": pal["base"], "base": pal["dark"]}))
    a.swatch("fist", paint_skin(pal["base"], pal["light"], pal["dark"], 0.14) if pal is not PALS["haki"]
             else paint_haki(pal["base"], pal["light"], pal["line"], 3))
    a.swatch("fist_f", paint_fist_front(pal["base"], pal["light"], pal["dark"]))
    a.swatch("palm_f", paint_palm(pal))
    a.swatch("cuff", paint_cuff(pal))
    return a


def paint_palm(pal):
    def p(tile, rnd):
        n = tile.size[0]
        paint_skin(pal["base"], pal["light"], pal["dark"], 0.1)(tile, rnd)
        px = tile.load()
        for x in range(n):
            for y in range(n):
                for cy, k in ((n * 0.38, 0.12), (n * 0.55, -0.1), (n * 0.7, 0.05)):
                    if abs(y - cy - (x - n / 2) * k) < 0.7:
                        blend(px, x, y, pal["dark"], 0.6)
    return p


TOON_RINGS = 7


def paint_crest(tile, rnd):
    n = tile.size[0]
    px = tile.load()
    for x in range(n):
        for y in range(n):
            c = mix((255, 255, 255), (206, 212, 232), smooth(y / (n - 1)))
            if y < 4:
                c = INK
            put(px, x, y, jitter(c + (255,), rnd, 0.01))


def toon_geo(a):
    g = Geo("geometry.truepiece.toon", a, bounds=(26, 8), offset=(0, 0.5, 0))
    g.bone("root", None, (0, 0, 0))
    for k in range(TOON_RINGS):
        r = 20 + k * 24
        name = f"w{k}"
        g.bone(name, "root", (0, 0, 0))
        n = max(10, int(2 * math.pi * r / 9))
        wd = 2 * math.pi * r / n * 1.06
        side = a.fixed("crest", 0, 0, 32, 32)
        top = a.fixed("crest", 8, 10, 16, 10)
        for j in range(n):
            g.box(name, (-wd / 2, 0, -r - 1.5), (wd, 2.2, 3.0), "crest", rotation=(0, j * 360 / n, 0), pivot=(0, 0, 0),
                  faces={"north": side, "south": side, "up": top}, only=("north", "south", "up"))
    return g


def paint_bolt(tile, rnd):
    n = tile.size[0]
    px = tile.load()
    for x in range(n):
        for y in range(n):
            d = max(abs(x + 0.5 - n / 2), abs(y + 0.5 - n / 2)) / (n / 2)
            put(px, x, y, mix((255, 255, 240), (96, 176, 255), smooth(min(1, d * 1.25))) + (255,))


def thunder_geo(a):
    g = Geo("geometry.truepiece.thunder", a, bounds=(5, 5), offset=(0, 0, 0))
    g.bone("root", None, (0, 0, 0))
    g.bone("bolt", "root", (0, 0, 0))
    pts = [(0, 0, 10), (2.6, 1.2, 4), (-2.2, -0.8, -2), (2.4, 0.8, -8), (-1.8, -1.0, -14), (1.0, 0.4, -20)]
    for (x0, y0, z0), (x1, y1, z1) in zip(pts, pts[1:]):
        dx, dy, dz = x1 - x0, y1 - y0, z1 - z0
        ln = math.sqrt(dx * dx + dy * dy + dz * dz)
        yaw = math.degrees(math.atan2(-dx, -dz))
        pitch = math.degrees(math.asin(dy / ln))
        cx, cy, cz = (x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2
        w = 2.4
        along = a.fixed("core", 15, 0, 2, 32)
        across = a.fixed("core", 0, 15, 32, 2)
        g.box("bolt", (cx - w / 2, cy - w / 2, cz - ln / 2 - 0.4), (w, w, ln + 0.8), "core", rotation=(pitch, yaw, 0),
              pivot=(cx, cy, cz), faces={"east": along, "west": along, "up": across, "down": across,
                                         "north": a.fixed("core", 8, 8, 16, 16), "south": a.fixed("core", 8, 8, 16, 16)})
    return g


def fx_atlases():
    out = {}
    for k in SKINS:
        out[k] = gomu_atlas(PALS[k])
    ta = Atlas(32, 32, 7430)
    ta.swatch("crest", paint_crest)
    ba = Atlas(32, 32, 7431)
    ba.swatch("core", paint_bolt)
    return out, ta, ba


def toon_bones():
    bones = {}
    for k in range(TOON_RINGS):
        wave = f"(q.life_time * 400 - {k * 46})"
        rise = f"math.max(0, math.sin({wave})) * math.max(0, 1 - q.life_time / 2.6)"
        bones[f"w{k}"] = {"position": ["0", f"{rise} * 3", "0"],
                          "scale": [f"math.clamp({wave} / 40, 0, 1)", f"1 + {rise} * 7", f"math.clamp({wave} / 40, 0, 1)"]}
    return bones


def fx_entity(ident, props, groups=None, events=None):
    comps = {
        "minecraft:type_family": {"family": ["truepiece_fx", "inanimate"]},
        "minecraft:collision_box": {"width": 0.25, "height": 0.25},
        "minecraft:physics": {"has_gravity": False, "has_collision": False},
        "minecraft:damage_sensor": {"triggers": [{"deals_damage": "no"}]},
        "minecraft:health": {"value": 1, "max": 1},
        "minecraft:fire_immune": {},
        "minecraft:knockback_resistance": {"value": 1.0},
        "minecraft:breathable": {"breathes_air": True, "breathes_water": True, "suffocate_time": 0},
    }
    wjson(BP / "entities" / f"{ident}.json", {"format_version": ENTITY_FORMAT, "minecraft:entity": {
        "description": {"identifier": f"truepiece:{ident}", "is_spawnable": False, "is_summonable": True,
                        "properties": {"truepiece:size": {"type": "float", "range": [0.25, 8.0], "default": 1.0,
                                                          "client_sync": True}, **props}},
        "components": comps}})


def client(ident, tex, geo, anims, scripts, rc="controller.render.truepiece.default", material="entity_alphatest"):
    wjson(RP / "entity" / f"{ident}.entity.json", {"format_version": "1.10.0", "minecraft:client_entity": {"description": {
        "identifier": f"truepiece:{ident}",
        "materials": {"default": material},
        "textures": tex,
        "geometry": {"default": geo},
        "animations": anims,
        "scripts": scripts,
        "render_controllers": [rc]}}})


def fx_files():
    _, ta, ba = fx_atlases()
    wjson(RP / "models" / "entity" / "toon.geo.json", toon_geo(ta).json(), compact=True)
    wjson(RP / "models" / "entity" / "thunder.geo.json", thunder_geo(ba).json(), compact=True)
    save(ta.img, RP / "textures" / "entity" / "truepiece" / "toon.png")
    save(ba.img, RP / "textures" / "entity" / "truepiece" / "thunder.png")
    fx_entity("toon", {})
    fx_entity("thunder", {"truepiece:pitch": {"type": "float", "range": [-90.0, 90.0], "default": 0.0, "client_sync": True}})
    client("toon", {"default": "textures/entity/truepiece/toon"}, "geometry.truepiece.toon",
           {"ripple": "animation.truepiece.toon.ripple"}, {"scale": "q.property('truepiece:size')", "animate": ["ripple"]})
    client("thunder", {"default": "textures/entity/truepiece/thunder"}, "geometry.truepiece.thunder",
           {"crackle": "animation.truepiece.thunder.crackle"},
           {"scale": "q.property('truepiece:size')", "animate": ["crackle"]})
    return {
        "animation.truepiece.toon.ripple": {"loop": True, "bones": toon_bones()},
        "animation.truepiece.thunder.crackle": {"loop": True, "bones": {
            "root": {"rotation": ["q.property('truepiece:pitch')", "0", "0"]},
            "bolt": {"rotation": ["0", "0", "q.life_time * 720"],
                     "scale": ["1 + math.sin(q.life_time * 2400) * 0.18", "1 + math.cos(q.life_time * 2100) * 0.18",
                               "1 + math.sin(q.life_time * 1700) * 0.08"]}}},
    }


def main():
    anims = {}
    anims.update(gear_files())
    anims.update(fx_files())
    wjson(RP / "animations" / "nika.animation.json", {"format_version": "1.10.0", "animations": anims})
    print("nika models written")


if __name__ == "__main__":
    main()
