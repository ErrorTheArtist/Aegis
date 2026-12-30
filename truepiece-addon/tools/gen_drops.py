#!/usr/bin/env python3
import fruit_model as FM
import gen_blades as GB
import gen_ship as GSH
import gen_spoils as GSP
from gen_items import FRUITS
from tp_kit import BP, ENTITY_FORMAT, RP, wjson

DROPS = list(FRUITS)
SWORDS = list(GB.SWORDS)
SHIPS = [GSH.ITEM]
COATS = list(GSP.SPOILS)
SWORD_BASE, COAT_BASE, SHIP_BASE = 32, 64, 96
SCALE = 1.4
KIND = "q.property('truepiece:kind')"
IS_FRUIT = f"{KIND} < {SWORD_BASE}"
IS_SWORD = f"{KIND} >= {SWORD_BASE} && {KIND} < {COAT_BASE}"
IS_COAT = f"{KIND} >= {COAT_BASE} && {KIND} < {SHIP_BASE}"
IS_SHIP = f"{KIND} >= {SHIP_BASE}"


def controller(names, base):
    at = KIND + (f" - {base}" if base else "")
    return {"arrays": {"geometries": {"Array.geo": [f"Geometry.{n}" for n in names]},
                       "textures": {"Array.tex": [f"Texture.{n}" for n in names]}},
            "geometry": f"Array.geo[{at}]",
            "materials": [{"*": "Material.default"}],
            "textures": [f"Array.tex[{at}]"]}


def main():
    for fid in DROPS:
        geo, _ = FM.drop_geometry(fid)
        wjson(RP / "models" / "entity" / f"drop_{fid}.geo.json", geo.json(), compact=True)
    wjson(RP / "entity" / "drop.entity.json", {"format_version": "1.10.0", "minecraft:client_entity": {"description": {
        "identifier": "truepiece:drop",
        "materials": {"default": "entity_alphatest"},
        "textures": {**{fid: f"textures/models/truepiece/{fid}" for fid in DROPS},
                     **{sid: f"textures/models/truepiece/sword_{sid}" for sid in SWORDS},
                     **{sid: f"textures/models/armor/truepiece/{sid}" for sid in COATS},
                     **{sid: f"textures/models/truepiece/{sid}" for sid in SHIPS}},
        "geometry": {**{fid: f"geometry.truepiece.drop_{fid}" for fid in DROPS},
                     **{sid: f"geometry.truepiece.drop_{sid}" for sid in SWORDS + COATS + SHIPS}},
        "animations": {"float": "animation.truepiece.drop.float", "stem": "animation.truepiece.fruit.stem"},
        "scripts": {"scale": f"{IS_FRUIT} ? {SCALE} : ({IS_SHIP} ? {GSH.DROP_SCALE} : ({IS_COAT} ? {GSP.DROP_SCALE} : {GB.DROP_SCALE}))",
                    "animate": ["float", {"stem": IS_FRUIT}]},
        "render_controllers": [{"controller.render.truepiece.drop": IS_FRUIT},
                               {"controller.render.truepiece.drop_sword": IS_SWORD},
                               {"controller.render.truepiece.drop_coat": IS_COAT},
                               {"controller.render.truepiece.drop_ship": IS_SHIP}]}}})
    wjson(RP / "render_controllers" / "drop.render_controllers.json", {"format_version": "1.10.0", "render_controllers": {
        "controller.render.truepiece.drop": controller(DROPS, 0),
        "controller.render.truepiece.drop_sword": controller(SWORDS, SWORD_BASE),
        "controller.render.truepiece.drop_coat": controller(COATS, COAT_BASE),
        "controller.render.truepiece.drop_ship": controller(SHIPS, SHIP_BASE)}})
    wjson(BP / "entities" / "drop.json", {"format_version": ENTITY_FORMAT, "minecraft:entity": {
        "description": {"identifier": "truepiece:drop", "is_spawnable": False, "is_summonable": True,
                        "properties": {"truepiece:kind": {"type": "int", "range": [0, 127], "default": 0, "client_sync": True}}},
        "component_groups": {"truepiece:gone": {"minecraft:instant_despawn": {}}},
        "events": {"truepiece:vanish": {"add": {"component_groups": ["truepiece:gone"]}}},
        "components": {
            "minecraft:type_family": {"family": ["truepiece_drop", "inanimate"]},
            "minecraft:collision_box": {"width": 0.5, "height": 0.5},
            "minecraft:physics": {"has_gravity": True, "has_collision": True},
            "minecraft:pushable_by_block": {},
            "minecraft:damage_sensor": {"triggers": [{"deals_damage": "no"}]},
            "minecraft:health": {"value": 1, "max": 1},
            "minecraft:fire_immune": {},
            "minecraft:knockback_resistance": {"value": 1.0},
            "minecraft:breathable": {"breathes_air": True, "breathes_water": True, "suffocate_time": 0},
            "minecraft:buoyant": {"base_buoyancy": 1.0, "apply_gravity": True, "movement_type": "none",
                                  "liquid_blocks": ["minecraft:water", "minecraft:flowing_water"]},
            "minecraft:nameable": {"always_show": False, "allow_name_tag_renaming": False},
            "minecraft:persistent": {},
        }}})
    js = ("export const DROP_KINDS = [" + ", ".join(f'"truepiece:{fid}"' for fid in DROPS) + "];\n"
          + f"export const SWORD_BASE = {SWORD_BASE};\n"
          + "export const SWORD_KINDS = [" + ", ".join(f'"truepiece:{sid}"' for sid in SWORDS) + "];\n"
          + f"export const COAT_BASE = {COAT_BASE};\n"
          + "export const COAT_KINDS = [" + ", ".join(f'"truepiece:{sid}"' for sid in COATS) + "];\n"
          + f"export const SHIP_BASE = {SHIP_BASE};\n"
          + "export const SHIP_KINDS = [" + ", ".join(f'"truepiece:{sid}"' for sid in SHIPS) + "];\n")
    (BP / "scripts" / "drop_kinds.js").write_text(js)
    print("drops written:", len(DROPS))


if __name__ == "__main__":
    main()
