#!/usr/bin/env python3
import fruit_model as FM
from gen_items import FRUITS
from tp_kit import BP, ENTITY_FORMAT, RP, wjson

DROPS = list(FRUITS)
SCALE = 1.4


def main():
    for fid in DROPS:
        geo, _ = FM.drop_geometry(fid)
        wjson(RP / "models" / "entity" / f"drop_{fid}.geo.json", geo.json(), compact=True)
    wjson(RP / "entity" / "drop.entity.json", {"format_version": "1.10.0", "minecraft:client_entity": {"description": {
        "identifier": "truepiece:drop",
        "materials": {"default": "entity_alphatest"},
        "textures": {fid: f"textures/models/truepiece/{fid}" for fid in DROPS},
        "geometry": {fid: f"geometry.truepiece.drop_{fid}" for fid in DROPS},
        "animations": {"float": "animation.truepiece.drop.float", "stem": "animation.truepiece.fruit.stem"},
        "scripts": {"scale": str(SCALE), "animate": ["float", "stem"]},
        "render_controllers": ["controller.render.truepiece.drop"]}}})
    wjson(RP / "render_controllers" / "drop.render_controllers.json", {"format_version": "1.10.0", "render_controllers": {
        "controller.render.truepiece.drop": {
            "arrays": {"geometries": {"Array.geo": [f"Geometry.{fid}" for fid in DROPS]},
                       "textures": {"Array.tex": [f"Texture.{fid}" for fid in DROPS]}},
            "geometry": "Array.geo[q.property('truepiece:kind')]",
            "materials": [{"*": "Material.default"}],
            "textures": ["Array.tex[q.property('truepiece:kind')]"]}}})
    wjson(BP / "entities" / "drop.json", {"format_version": ENTITY_FORMAT, "minecraft:entity": {
        "description": {"identifier": "truepiece:drop", "is_spawnable": False, "is_summonable": True,
                        "properties": {"truepiece:kind": {"type": "int", "range": [0, 63], "default": 0, "client_sync": True}}},
        "component_groups": {"truepiece:gone": {"minecraft:instant_despawn": {}}},
        "events": {"truepiece:vanish": {"add": {"component_groups": ["truepiece:gone"]}}},
        "components": {
            "minecraft:type_family": {"family": ["truepiece_drop", "inanimate"]},
            "minecraft:collision_box": {"width": 0.5, "height": 0.5},
            "minecraft:physics": {"has_gravity": True, "has_collision": True},
            "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": True},
            "minecraft:damage_sensor": {"triggers": [{"deals_damage": "no"}]},
            "minecraft:health": {"value": 1, "max": 1},
            "minecraft:fire_immune": {},
            "minecraft:knockback_resistance": {"value": 1.0},
            "minecraft:breathable": {"breathes_air": True, "breathes_water": True, "suffocate_time": 0},
            "minecraft:buoyant": {"base_buoyancy": 1.0, "apply_gravity": True, "simulate_waves": False,
                                  "big_wave_probability": 0.0, "liquid_blocks": ["minecraft:water", "minecraft:flowing_water"]},
            "minecraft:nameable": {"always_show": False, "allow_name_tag_renaming": False},
            "minecraft:persistent": {},
        }}})
    js = "export const DROP_KINDS = [" + ", ".join(f'"truepiece:{fid}"' for fid in DROPS) + "];\n"
    (BP / "scripts" / "drop_kinds.js").write_text(js)
    print("drops written:", len(DROPS))


if __name__ == "__main__":
    main()
