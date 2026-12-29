#!/usr/bin/env python3
import math

from PIL import Image

import seiryu_dragon as SD
import seiryu_hybrid as SH
from tp_kit import (BP, RP, ENTITY_FORMAT, FACES6, Atlas, Geo, blend, bx, clamp01, fixed_flip, flip_x, jitter, mirror, mix,
                    paint_fur, paint_plates, paint_solid, put, r2, save, shade, smooth, solid, turned, wjson)

T = Image.Transpose

class Worn:
    def __init__(self, sheet, model):
        self.sheet, self.model = sheet, model

    def json(self):
        return self.sheet.json(self.model)


def dragon_parts():
    sheet, head, body = SD.built()
    return sheet.img, Worn(sheet, head), Worn(sheet, body)


CAMERA = {"radius": 42, "up": 9}


DRAGON_ITEMS = (("seiryu_dragon_head", "head", "head", SD.FLY_PRE), ("seiryu_dragon_roar", "head", "roar", SD.ROAR_PRE),
                ("seiryu_dragon_body", "body", "body", SD.BODY_PRE))


def view_files():
    wjson(BP / "cameras" / "presets" / "dragon_view.json", {"format_version": "1.21.0", "minecraft:camera_preset": {
        "identifier": "truepiece:dragon_view", "inherit_from": "minecraft:follow_orbit", "entity_offset": [0, CAMERA["up"], 0],
        "view_offset": [0, 0], "radius": CAMERA["radius"]}})
    (BP / "scripts" / "dragon_view.js").write_text(
        f'export const VIEW = {{ preset: "truepiece:dragon_view", radius: {CAMERA["radius"]}, up: {CAMERA["up"]} }};\n')


def dragon_files():
    img, head, body = dragon_parts()
    for g, name in ((head, "dragon_head"), (body, "dragon_body")):
        wjson(RP / "models" / "entity" / f"{name}.geo.json", g.json(), compact=True)
    save(img, RP / "textures" / "models" / "armor" / "truepiece" / "seiryu_dragon.png")
    wjson(RP / "animations" / "seiryu_dragon.animation.json", {"format_version": "1.10.0", "animations": SD.animations()})
    for item, part, anim, pre in DRAGON_ITEMS:
        anims = {"fly": f"animation.truepiece.dragon.{anim}", "fp": f"animation.truepiece.dragon.{part}_fp",
                 "ui": f"animation.truepiece.dragon.{part}_ui", "near": f"animation.truepiece.dragon.{part}_near"}
        desc = {"identifier": f"truepiece:{item}",
                "materials": {"default": "entity_alphatest"},
                "textures": {"default": "textures/models/armor/truepiece/seiryu_dragon"},
                "geometry": {"default": f"geometry.truepiece.dragon_{part}"},
                "animations": anims,
                "scripts": {"pre_animation": pre, "animate": ["fly", {"fp": "c.is_first_person"}, {"ui": "q.is_in_ui"}, {"near": SD.NEAR}]},
                "render_controllers": ["controller.render.truepiece.default"]}
        wjson(RP / "attachables" / f"{item}.json", {"format_version": "1.10.0", "minecraft:attachable": {"description": desc}})


HYBRID_ITEMS = (("seiryu_horns", "horns", "head"), ("seiryu_scales", "scales", "tail"))


def hybrid_parts():
    sheet, head, body = SH.built()
    return sheet.img, Worn(sheet, head), Worn(sheet, body)


def hybrid_files():
    img, horns, scales = hybrid_parts()
    for name, g in (("horns", horns), ("scales", scales)):
        wjson(RP / "models" / "entity" / f"hybrid_{name}.geo.json", g.json(), compact=True)
    save(img, RP / "textures" / "models" / "armor" / "truepiece" / "seiryu_hybrid.png")
    wjson(RP / "animations" / "hybrid.animation.json", {"format_version": "1.10.0", "animations": SH.animations()})
    for item, geo, anim in HYBRID_ITEMS:
        fp = "head_fp" if anim == "head" else "body_fp"
        desc = {"identifier": f"truepiece:{item}",
                "materials": {"default": "armor", "enchanted": "armor_enchanted"},
                "textures": {"default": "textures/models/armor/truepiece/seiryu_hybrid",
                             "enchanted": "textures/misc/enchanted_item_glint"},
                "geometry": {"default": f"geometry.truepiece.hybrid_{geo}"},
                "animations": {"sway": f"animation.truepiece.hybrid.{anim}", "fp": f"animation.truepiece.hybrid.{fp}"},
                "scripts": {"animate": ["sway", {"fp": "c.is_first_person"}]},
                "render_controllers": ["controller.render.armor"]}
        wjson(RP / "attachables" / f"{item}.json", {"format_version": "1.10.0", "minecraft:attachable": {"description": desc}})


def paint_wind(tile, rnd):
    px = tile.load()
    n = tile.size[0]
    for x in range(n):
        for y in range(n):
            px[x, y] = (220, 244, 255, 46)
    for _ in range(n * 2):
        x0, y0 = rnd.randrange(n), rnd.randrange(n)
        ln = rnd.randint(n // 4, n // 2)
        c = mix((255, 255, 255), (150, 214, 240), rnd.random())
        al = rnd.randint(90, 190)
        for i in range(ln):
            xx, yy = (x0 + i) % n, (y0 + i // 3) % n
            px[xx, yy] = c + (al,)


def paint_blade(tile, rnd):
    px = tile.load()
    n = tile.size[0]
    for x in range(n):
        for y in range(n):
            t = abs((y + 0.5) / n * 2 - 1)
            c = mix((255, 255, 255), (120, 210, 250), t)
            al = int(235 - 120 * t)
            if rnd.random() < 0.08:
                al = max(60, al - 80)
            px[x, y] = c + (al,)


def fx_files():
    wa = Atlas(64, 64, 6301)
    wa.swatch("wind", paint_wind)
    t = Geo("geometry.truepiece.tatsumaki", wa, bounds=(10, 10), offset=(0, 4, 0))
    t.bone("root", None, (0, 0, 0))
    for k in range(8):
        name = f"r{k}"
        y = k * 13.0
        t.bone(name, "root", (0, y, 0))
        r = 7 + 3.2 * k + 0.55 * k * k
        n = 8 + k
        w = 2 * math.pi * r / n * 1.04
        for j in range(n):
            ang = j * 360 / n + k * 11
            t.box(name, (-w / 2, y, -r - 0.25), (w, 15, 0.5), "wind", rotation=(0, ang, 0), pivot=(0, y, 0),
                  only=("north", "south"))
    wjson(RP / "models" / "entity" / "tatsumaki.geo.json", t.json(), compact=True)
    save(wa.img, RP / "textures" / "entity" / "truepiece" / "tatsumaki.png")
    ba = Atlas(32, 32, 6302)
    ba.swatch("blade", paint_blade)
    b = Geo("geometry.truepiece.kaifu", ba, bounds=(5, 3), offset=(0, 0.5, 0))
    b.bone("root", None, (0, 8, 0))
    for k in range(-6, 7):
        f = 1 - abs(k) / 7
        h = 0.6 + 2.6 * f
        d = 1.0 + 2.4 * f
        z = -12 + 0.42 * k * k
        b.box("root", (k * 4 - 2.4, 8 - h / 2, z - d / 2), (4.8, h, d), "blade")
    wjson(RP / "models" / "entity" / "kaifu.geo.json", b.json(), compact=True)
    save(ba.img, RP / "textures" / "entity" / "truepiece" / "kaifu.png")
    spin = {f"r{k}": {"rotation": ["0", f"q.life_time * {540 - k * 34} * {1 if k % 2 == 0 else 1.15}", "0"],
                      "position": [f"math.sin(q.life_time * 160 + {k * 47}) * {k * 0.45:.2f}", "0",
                                   f"math.cos(q.life_time * 140 + {k * 41}) * {k * 0.45:.2f}"]} for k in range(8)}
    wjson(RP / "animations" / "fx.animation.json", {"format_version": "1.10.0", "animations": {
        "animation.truepiece.tatsumaki.spin": {"loop": True, "bones": spin},
        "animation.truepiece.kaifu.shimmer": {"loop": True, "bones": {"root": {
            "rotation": ["0", "0", "math.sin(q.life_time * 900) * 4"],
            "scale": ["1 + math.sin(q.life_time * 1300) * 0.05", "1", "1 + math.sin(q.life_time * 1300) * 0.05"]}}}}})
    for ident, geo, anim, aname in (("tatsumaki", "geometry.truepiece.tatsumaki", "animation.truepiece.tatsumaki.spin", "spin"),
                                    ("kaifu", "geometry.truepiece.kaifu", "animation.truepiece.kaifu.shimmer", "shimmer")):
        wjson(RP / "entity" / f"{ident}.entity.json", {"format_version": "1.10.0", "minecraft:client_entity": {"description": {
            "identifier": f"truepiece:{ident}",
            "materials": {"default": "entity_alphablend"},
            "textures": {"default": f"textures/entity/truepiece/{ident}"},
            "geometry": {"default": geo},
            "animations": {aname: anim},
            "scripts": {"scale": "q.property('truepiece:size')", "animate": [aname]},
            "render_controllers": ["controller.render.truepiece.default"]}}})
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
        if ident == "tatsumaki":
            comps["minecraft:conditional_bandwidth_optimization"] = {}
        wjson(BP / "entities" / f"{ident}.json", {"format_version": ENTITY_FORMAT, "minecraft:entity": {
            "description": {"identifier": f"truepiece:{ident}", "is_spawnable": False, "is_summonable": True,
                            "properties": {"truepiece:size": {"type": "float", "range": [0.25, 8.0], "default": 1.0,
                                                              "client_sync": True}}},
            "components": comps}})


def render_controllers():
    wjson(RP / "render_controllers" / "truepiece.render_controllers.json", {"format_version": "1.10.0", "render_controllers": {
        "controller.render.truepiece.default": {"geometry": "Geometry.default", "materials": [{"*": "Material.default"}],
                                                "textures": ["Texture.default"]}}})


def main():
    dragon_files()
    view_files()
    hybrid_files()
    fx_files()
    render_controllers()
    print("seiryu models written")


if __name__ == "__main__":
    main()
