#!/usr/bin/env python3
import fruit_model as FM
import gen_blades as GB
from gen_items import FRUITS
from tp_kit import BP, ENTITY_FORMAT, RP, wjson

DROPS = list(FRUITS)
SWORDS = list(GB.SWORDS)
SWORD_BASE = 32
SCALE = 1.4
IS_SWORD = f"q.property('truepiece:kind') >= {SWORD_BASE}"


def main():
    for fid in DROPS:
        geo, _ = FM.drop_geometry(fid)
        wjson(RP / "models" / "entity" / f"drop_{fid}.geo.json", geo.json(), compact=True)
    wjson(RP / "entity" / "drop.entity.json", {"format_version": "1.10.0", "minecraft:client_entity": {"description": {
        "identifier": "truepiece:drop",
        "materials": {"default": "entity_alphatest"},
        "textures": {**{fid: f"textures/models/truepiece/{fid}" for fid in DROPS},
                     **{sid: f"textures/models/truepiece/sword_{sid}" for sid in SWORDS}},
        "geometry": {**{fid: f"geometry.truepiece.drop_{fid}" for fid in DROPS},
                     **{sid: f"geometry.truepiece.drop_{sid}" for sid in SWORDS}},
        "animations": {"float": "animation.truepiece.drop.float", "stem": "animation.truepiece.fruit.stem"},
        "scripts": {"scale": f"{IS_SWORD} ? {GB.DROP_SCALE} : {SCALE}", "animate": ["float", {"stem": f"!({IS_SWORD})"}]},
        "render_controllers": [{"controller.render.truepiece.drop": f"!({IS_SWORD})"},
                               {"controller.render.truepiece.drop_sword": IS_SWORD}]}}})
    wjson(RP / "render_controllers" / "drop.render_controllers.json", {"format_version": "1.10.0", "render_controllers": {
        "controller.render.truepiece.drop": {
            "arrays": {"geometries": {"Array.geo": [f"Geometry.{fid}" for fid in DROPS]},
                       "textures": {"Array.tex": [f"Texture.{fid}" for fid in DROPS]}},
            "geometry": "Array.geo[q.property('truepiece:kind')]",
            "materials": [{"*": "Material.default"}],
            "textures": ["Array.tex[q.property('truepiece:kind')]"]},
        "controller.render.truepiece.drop_sword": {
            "arrays": {"geometries": {"Array.geo": [f"Geometry.{sid}" for sid in SWORDS]},
                       "textures": {"Array.tex": [f"Texture.{sid}" for sid in SWORDS]}},
            "geometry": f"Array.geo[q.property('truepiece:kind') - {SWORD_BASE}]",
            "materials": [{"*": "Material.default"}],
            "textures": [f"Array.tex[q.property('truepiece:kind') - {SWORD_BASE}]"]}}})
    wjson(BP / "entities" / "drop.json", {"format_version": ENTITY_FORMAT, "minecraft:entity": {
        "description": {"identifier": "truepiece:drop", "is_spawnable": False, "is_summonable": True,
                        "properties": {"truepiece:kind": {"type": "int", "range": [0, 63], "default": 0, "client_sync": True}}},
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
          + "export const SWORD_KINDS = [" + ", ".join(f'"truepiece:{sid}"' for sid in SWORDS) + "];\n")
    (BP / "scripts" / "drop_kinds.js").write_text(js)
    print("drops written:", len(DROPS))


if __name__ == "__main__":
    main()
