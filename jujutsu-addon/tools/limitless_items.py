import json

from PIL import Image

import limitless_art as LA
import limitless_plan as LP
from sculpt import BP, FORMAT, NS, RP, wjson

SECTION = "\u00a7"
HAND = f"(q.equipped_item_any_tag('slot.weapon.mainhand', '{NS}:skill') && !q.is_invisible)"
CATEGORY = {"infinity_open": "infinity"}


def label(name):
    s = LP.SKILLS[CATEGORY.get(name, name)]
    lore = "Open. Use it again to let it close" if name in CATEGORY else s["note"]
    price = f"{LP.DRAIN} cursed energy a second" if name == "infinity" else f"{s['cost']} cursed energy"
    return f"{SECTION}b{s['title']}{SECTION}r\n{SECTION}7{lore}" + ("" if name in CATEGORY else f"\n{SECTION}9{price}")


def item(name):
    return {"format_version": FORMAT, "minecraft:item": {"description": {"identifier": f"{NS}:{name}", "menu_category": {"category": "none"}}, "components": {
        "minecraft:icon": {"textures": {"default": f"{NS}_{name}"}}, "minecraft:display_name": {"value": label(name)}, "minecraft:max_stack_size": 1,
        "minecraft:use_modifiers": {"use_duration": 0.25, "movement_modifier": 1.0}, "minecraft:cooldown": {"category": f"{NS}_{CATEGORY.get(name, name)}", "duration": 0.1},
        "minecraft:tags": {"tags": [f"{NS}:skill"]}, "minecraft:can_destroy_in_creative": False}}}


def attachable(name):
    return {"format_version": "1.10.0", "minecraft:attachable": {"description": {
        "identifier": f"{NS}:{name}", "materials": {"default": "entity_alphatest"}, "textures": {"default": f"textures/entity/{NS}/empty"},
        "geometry": {"default": f"geometry.{NS}.empty"}, "render_controllers": [f"controller.render.{NS}.record"]}}}


def hand():
    right = f"query.get_equipped_item_name(0, 1) == '' || v.mainhand_map_or_photo || {HAND}"
    left = ("v.two_handed_map || (!query.item_is_charged && (v.offhand_map_or_photo || "
            f"(variable.item_use_normalized > 0 && variable.item_use_normalized < 1.0))) || {HAND}")
    return {"format_version": "1.8.0", "render_controllers": {"controller.render.player.first_person": {
        "geometry": "Geometry.default", "materials": [{"*": "Material.default"}], "textures": ["Texture.default"],
        "part_visibility": [{"*": False}, {"rightArm": right}, {"rightSleeve": right}, {"leftArm": left}, {"leftSleeve": left}]}}}


def names():
    return list(LA.ICONS)


def write():
    for n in names():
        LA.icon(n).save(RP / "textures" / "items" / NS / f"{n}.png", optimize=True)
        wjson(BP / "items" / f"{n}.json", item(n))
        wjson(RP / "attachables" / f"{n}.json", attachable(n))
    bones = [{"name": "root", "pivot": [0, 0, 0]}, {"name": "rightItem", "parent": "root", "pivot": [0, 0, 0]}]
    wjson(RP / "models" / "entity" / "empty.geo.json", {"format_version": "1.12.0", "minecraft:geometry": [{
        "description": {"identifier": f"geometry.{NS}.empty", "texture_width": 16, "texture_height": 16}, "bones": bones}]})
    Image.new("RGBA", (16, 16), (0, 0, 0, 0)).save(RP / "textures" / "entity" / NS / "empty.png")
    wjson(RP / "render_controllers" / "player_hand.render_controllers.json", hand())
    data = {n: {"title": s["title"], "note": s["note"], "cost": s["cost"], "cool": LP.ticks(s["cool"]), "long": LP.ticks(s["long"]), **{k: LP.ticks(v) for k, v in s["beats"].items()}} for n, s in LP.SKILLS.items()}
    out = {"SKILLS": data, "DRAIN": LP.DRAIN, "STOP": LP.STOP, "STOP_MOST": LP.STOP_MOST, "EYES": LP.EYES}
    (BP / "scripts" / "limitless_data.js").write_text("".join(f"export const {k} = {json.dumps(v, ensure_ascii=True)};\n" for k, v in out.items()))
