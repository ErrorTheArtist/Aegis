#!/usr/bin/env python3
import copy
import json

import gen_anims as GA
import kaido_human as KH
import kaido_idle as KI
import seiryu_dragon as SD
from tp_kit import BP, ENTITY_FORMAT, RP, save, wjson

ID = "truepiece:kaido"
NAME = "Kaido of the Beasts"
GEO = {"human": "geometry.truepiece.kaido", "hybrid": "geometry.truepiece.kaido_hybrid", "dragon": "geometry.truepiece.kaido_dragon"}
TEX = {"human": "textures/entity/truepiece/kaido", "hybrid": "textures/models/armor/truepiece/seiryu_hybrid",
       "dragon": "textures/models/armor/truepiece/seiryu_dragon"}
SLOT = {"human": "default", "hybrid": "hybrid", "dragon": "dragon"}
FORMS = ("human", "hybrid", "dragon")
GEAR = {"hybrid": ("hybrid_scales", "hybrid_horns"), "dragon": ("dragon_body", "dragon_head")}
COVERS = {"hybrid": (), "dragon": ("head", "body", "rightArm", "leftArm", "rightLeg", "leftLeg")}
BOUNDS = {"hybrid": (7, 7, (0, 2.5, 0)), "dragon": (100, 60, (0, 0, 0))}
RC = {f: f"controller.render.truepiece.kaido_{f}" for f in FORMS}
AC = "controller.animation.truepiece.kaido"
IDLE_AC = "controller.animation.truepiece.kaido_idle"
LOOT = "loot_tables/entities/kaido.json"
HP = 900
SPEED = {"human": 0.27, "hybrid": 0.31, "dragon": 0.3}
SIZE = {"human": 1.1, "hybrid": 1.1, "dragon": 0.9375}
BOX = {"human": (1.1, 3.1), "hybrid": (1.1, 3.0), "dragon": (3.4, 3.4)}
HIT = {"human": 9, "hybrid": 11, "dragon": 0}
FORM_OF = "q.property('truepiece:form')"
JAW = "q.property('truepiece:jaw')"
CARRY = KI.CARRY
IDLE_WAIT = 5
IDLE_EVERY = 12
LEFT_BEND = -14
LOOK = ("math.clamp(q.target_x_rotation, -45, 45)", "math.clamp(q.target_y_rotation, -60, 60)")
UP = "math.sin(math.clamp(v.at / 0.4, 0, 1) * 90)"
DOWN = "math.sin(math.clamp((v.at - 0.4) / 0.2, 0, 1) * 90)"
BACK = "(1 - math.clamp((v.at - 0.7) / 0.3, 0, 1))"
LANG = [f"entity.{ID}.name={NAME}", f"item.spawn_egg.entity.{ID}.name={NAME}"]


def merged(form):
    bones, desc = [], None
    for part in GEAR[form]:
        g = json.load(open(RP / "models" / "entity" / f"{part}.geo.json"))["minecraft:geometry"][0]
        desc = desc or copy.deepcopy(g["description"])
        for b in g["bones"]:
            b = copy.deepcopy(b)
            if b["name"] in COVERS[form] or not b.get("cubes"):
                b.pop("cubes", None)
            bones.append(b)
    names = {b["name"] for b in bones}
    for limb, pivot in (("head", (0, 24, 0)), ("body", (0, 24, 0)), ("rightArm", (-5, 22, 0)), ("leftArm", (5, 22, 0)),
                        ("rightLeg", (-1.9, 12, 0)), ("leftLeg", (1.9, 12, 0))):
        if limb not in names:
            bones.append({"name": limb, "pivot": list(pivot)})
    parent = {"body": "waist", "head": "body", "rightArm": "body", "leftArm": "body", "rightLeg": "root", "leftLeg": "root"}
    for b in bones:
        if b["name"] in parent:
            b["parent"] = parent[b["name"]]
    w, h, off = BOUNDS[form]
    desc.update({"identifier": GEO[form], "visible_bounds_width": w, "visible_bounds_height": h, "visible_bounds_offset": list(off)})
    skeleton = [{"name": "root", "pivot": [0, 0, 0]}, {"name": "waist", "parent": "root", "pivot": [0, 12, 0]}]
    return {"format_version": "1.16.0", "minecraft:geometry": [{"description": desc, "bones": skeleton + bones}]}


def brute(form):
    b = GA.BRUTE
    out = {"root": {"scale": list(b["root"]), "position": [0, b["lift"], 0]},
           "head": {"position": [0, b["neck"][0], b["neck"][1]]}}
    for side, arm, leg in ((-1, "rightArm", "rightLeg"), (1, "leftArm", "leftLeg")):
        k = 1 if side < 0 else -1
        swing = f"{-k * 0.8} * {GA.HEAVY}"
        if arm == "rightArm":
            swing = f"({swing}) * (1 - v.hold)"
        out[arm] = {"scale": list(b["arm"]), "position": [k * b["out"][0], 0, 0], "rotation": [swing, 0, k * b["tilt"][0]]}
        out[leg] = {"scale": list(b["leg"]), "position": [k * b["out"][1], 0, 0],
                    "rotation": [f"{k * 1.1} * {GA.HEAVY}", 0, k * b["tilt"][1]]}
    out["lFore"] = {"rotation": [LEFT_BEND, 0, 0]}
    return out


def sway():
    bones = {"coat": {"rotation": ["3 + v.move * 16 + v.cast * 8 + math.sin(q.life_time * 70) * 1.5", 0, 0]},
             "beard": {"rotation": ["math.clamp(-q.target_x_rotation * 0.7, -30, 30) + math.sin(q.life_time * 90) * 1.5", 0, 0]}}
    for k in range(2):
        bones[f"stache{k}"] = {"rotation": [f"math.clamp(-q.target_x_rotation * 0.7, -30, 30) + math.sin(q.life_time * 90 + {k * 60 + 30}) * 2", 0,
                                            f"math.sin(q.life_time * 70 + {k * 140}) * 1.5"]}
    for k in range(len(KH.MANE)):
        bones[f"mane{k}"] = {"rotation": [f"v.move * 10 + math.sin(q.life_time * 80 + {k * 37}) * 3", 0, 0]}
        bones[f"mane{k}t"] = {"rotation": [f"v.move * 8 + math.sin(q.life_time * 80 + {k * 37 - 50}) * 3", 0, 0]}
    for k in range(4):
        bones[f"shide{k}"] = {"rotation": [f"v.move * 12 + math.sin(q.life_time * 210 + {k * 70}) * 4", 0, 0]}
    for k in range(len(KH.SIDE_LOCKS)):
        bones[f"lock{k}"] = {"rotation": [f"math.clamp(-q.target_x_rotation * 0.6, -25, 25) + math.sin(q.life_time * 85 + {k * 50}) * 2", 0, 0]}
    for k in range(8):
        bones[f"plume{k}"] = {"rotation": [f"math.sin(q.life_time * 150 + {k * 45}) * 2.5", 0, 0]}
    return bones


def animations():
    A = {}
    A["animation.truepiece.kaido.build"] = {"loop": True, "bones": brute("human")}
    A["animation.truepiece.kaido.carry"] = {"loop": True, "blend_weight": "v.hold * (1 - v.alert)",
                                            "bones": {b: {"rotation": list(r)} for b, r in CARRY.items()}}
    A["animation.truepiece.kaido.look"] = {"loop": True, "bones": {"head": {"rotation": [LOOK[0], LOOK[1], 0]}}}
    A["animation.truepiece.kaido.gaze"] = {"loop": True, "bones": {"head": {"rotation": ["q.target_x_rotation", "q.target_y_rotation", 0]}}}
    A["animation.truepiece.kaido.smash"] = {"loop": True, "bones": {
        "rightArm": {"rotation": [f"(-150 * {UP} + 175 * {DOWN}) * {BACK}", 0, f"(-6 * {UP}) * {BACK}"]},
        "rFore": {"rotation": [f"(-42 * {UP} + 34 * {DOWN}) * {BACK}", 0, 0]},
        "leftArm": {"rotation": [f"(-24 * {UP} + 40 * {DOWN}) * {BACK}", 0, 0]},
        "body": {"rotation": [f"(-10 * {UP} + 24 * {DOWN}) * {BACK}", f"(14 * {UP} - 14 * {DOWN}) * {BACK}", 0]},
        "head": {"rotation": [f"(6 * {UP} - 14 * {DOWN}) * {BACK}", 0, 0]}}}
    A["animation.truepiece.kaido.claw"] = {"loop": True, "bones": {
        "rightArm": {"rotation": [f"(-120 * {UP} + 150 * {DOWN}) * {BACK}", 0, f"(20 * {UP} - 40 * {DOWN}) * {BACK}"]},
        "leftArm": {"rotation": [f"(-30 * {UP} + 30 * {DOWN}) * {BACK}", 0, 0]},
        "body": {"rotation": [f"(-8 * {UP} + 18 * {DOWN}) * {BACK}", f"(18 * {UP} - 22 * {DOWN}) * {BACK}", 0]}}}
    A.update(KI.animations())
    A["animation.truepiece.kaido.sway"] = {"loop": True, "bones": sway()}
    return {"format_version": "1.10.0", "animations": A}


ANIMS = {"build": "animation.truepiece.kaido.build", "carry": "animation.truepiece.kaido.carry", "look": "animation.truepiece.kaido.look",
         "gaze": "animation.truepiece.kaido.gaze", "smash": "animation.truepiece.kaido.smash", "claw": "animation.truepiece.kaido.claw",
         "sway": "animation.truepiece.kaido.sway", "brute": "animation.truepiece.player.hybrid", "tail": "animation.truepiece.hybrid.tail",
         "mane": "animation.truepiece.hybrid.head", "rise": "animation.truepiece.player.dragon_rise", "fly": "animation.truepiece.dragon.head",
         "roar": "animation.truepiece.dragon.roar", "trail": "animation.truepiece.dragon.body", "forms": AC, "idles": IDLE_AC,
         **{n: f"animation.truepiece.kaido.{n}" for n in (*KI.LOOPS, *KI.GESTURES)},
         **{f"hy_{n}": f"animation.truepiece.player.hybrid_{n}" for n in ("stance", *GA.HYBRID_IDLES)}}
STATES = {"human": ["build", "carry", "stand", "ready", "brace", "look", "smash", "sway"],
          "hybrid": ["brute", {"hy_stance": "v.hold"}, "tail", "mane", "look", "claw"],
          "dragon": ["rise", "gaze", {"fly": "1 - v.jaw"}, {"roar": "v.jaw"}, "trail"]}


def controller():
    states = {"default": {"transitions": [{f: f"v.form == {i}"} for i, f in enumerate(FORMS)]}}
    for i, f in enumerate(FORMS):
        states[f] = {"animations": STATES[f], "blend_transition": 0.15,
                     "transitions": [{g: f"v.form == {j}"} for j, g in enumerate(FORMS) if g != f]}
    return {"format_version": "1.10.0", "animation_controllers": {
        AC: {"initial_state": "default", "states": states}, IDLE_AC: idle_controller()}}


def idle_controller():
    sets = {"human": list(KI.GESTURES), "hybrid": [f"hy_{n}" for n in GA.HYBRID_IDLES]}
    out = "!v.calm || q.all_animations_finished"
    states = {"default": {"blend_transition": 0.35, "transitions": []}}
    for i, form in enumerate(("human", "hybrid")):
        for k, name in enumerate(sets[form]):
            states["default"]["transitions"].append(
                {name: f"v.calm && v.form == {i} && v.beat > {IDLE_WAIT} && v.beat < {IDLE_WAIT + 0.5} && v.pick == {k}"})
            states[name] = {"animations": [name], "blend_transition": 0.35, "transitions": [{"default": out}]}
    return {"initial_state": "default", "states": states}


def pre_animation():
    rage = [line.replace(SD.RAGE, "v.jaw") for line in SD.BODY_PRE]
    return ["v.form = " + FORM_OF + ";",
            "v.is_first_person = 0.0;",
            "v.is_paperdoll = 0.0;",
            "v.gliding_speed_value = 1.0;",
            "v.tcos0 = 0.0;",
            "v.jaw = " + JAW + " ? 1 : 0;",
            "v.open = v.jaw ? math.min(1, (v.open ?? 0) + q.delta_time * 7) : 0;",
            "v.cast = math.lerp(v.cast ?? 0, q.property('truepiece:cast') ? 1 : 0, math.min(1, q.delta_time * 10));",
            "v.move = math.lerp(v.move ?? 0, math.clamp(q.modified_move_speed * 2, 0, 1), math.min(1, q.delta_time * 6));",
            "v.at = math.clamp(v.attack_time ?? 0, 0, 1);",
            "v.swing = math.lerp(v.swing ?? 0, v.at > 0 ? 1 : 0, math.min(1, q.delta_time * 14));",
            "v.hold = (1 - v.cast) * (1 - v.swing);",
            "v.rest = 1 - v.move;",
            "v.alert = math.lerp(v.alert ?? 0, q.property('truepiece:alert') ? 1 : 0, math.min(1, q.delta_time * 5));",
            "v.calm = v.alert < 0.05 && v.move < 0.1 && v.hold > 0.9;",
            "v.still = v.calm ? (v.still ?? 0) + q.delta_time : 0;",
            f"v.beat = math.mod(v.still, {IDLE_EVERY});",
            f"v.pick = math.mod(math.floor(v.still / {IDLE_EVERY}) + v.first, 4);",
            *rage]


def client_entity():
    return {"format_version": "1.10.0", "minecraft:client_entity": {"description": {
        "identifier": ID,
        "materials": {"default": "entity_alphatest"},
        "textures": {SLOT[f]: TEX[f] for f in FORMS},
        "geometry": {SLOT[f]: GEO[f] for f in FORMS},
        "animations": ANIMS,
        "scripts": {"initialize": ["v.first = math.random_integer(0, 3);"], "pre_animation": pre_animation(), "animate": ["forms", "idles"]},
        "render_controllers": [{RC[f]: f"{FORM_OF} == {i}"} for i, f in enumerate(FORMS)],
        "spawn_egg": {"base_color": "#3A2C6E", "overlay_color": "#E6DCC4"},
        "enable_attachables": False}}}


def render_controllers():
    return {"format_version": "1.10.0", "render_controllers": {
        RC[f]: {"geometry": f"Geometry.{SLOT[f]}", "materials": [{"*": "Material.default"}], "textures": [f"Texture.{SLOT[f]}"]}
        for f in FORMS}}


def group(form):
    c = {"minecraft:scale": {"value": SIZE[form]},
         "minecraft:collision_box": {"width": BOX[form][0], "height": BOX[form][1]},
         "minecraft:movement": {"value": SPEED[form]}}
    if form == "dragon":
        c["minecraft:physics"] = {"has_gravity": False}
        return c
    c.update({"minecraft:physics": {},
              "minecraft:movement.basic": {},
              "minecraft:navigation.walk": {"can_path_over_water": True, "avoid_water": True, "can_pass_doors": True},
              "minecraft:jump.static": {},
              "minecraft:attack": {"damage": HIT[form]},
              "minecraft:behavior.melee_box_attack": {"priority": 3, "track_target": True, "speed_multiplier": 1.1},
              "minecraft:behavior.random_stroll": {"priority": 7, "speed_multiplier": 0.8},
              "minecraft:behavior.look_at_player": {"priority": 8, "look_distance": 14, "look_time": {"min": 2, "max": 4}},
              "minecraft:behavior.random_look_around": {"priority": 9}})
    return c


def become(form):
    i = FORMS.index(form)
    return {"remove": {"component_groups": [f"truepiece:{f}" for f in FORMS if f != form]},
            "add": {"component_groups": [f"truepiece:{form}"]},
            "set_property": {"truepiece:form": i}}


def behavior():
    props = {"truepiece:form": {"type": "int", "range": [0, 2], "default": 0, "client_sync": True},
             "truepiece:cast": {"type": "bool", "default": False, "client_sync": True},
             "truepiece:jaw": {"type": "bool", "default": False, "client_sync": True},
             "truepiece:alert": {"type": "bool", "default": False, "client_sync": True},
             "truepiece:natural": {"type": "bool", "default": False}}
    comps = {
        "minecraft:type_family": {"family": ["kaido", "emperor", "pirate", "truepiece_boss", "monster", "mob"]},
        "minecraft:health": {"value": HP, "max": HP},
        "minecraft:boss": {"name": NAME, "hud_range": 64, "should_darken_sky": False},
        "minecraft:knockback_resistance": {"value": 0.9},
        "minecraft:follow_range": {"value": 56, "max": 56},
        "minecraft:behavior.hurt_by_target": {"priority": 1},
        "minecraft:behavior.nearest_attackable_target": {
            "priority": 2, "must_see": True, "within_radius": 28, "must_see_forget_duration": 8, "reselect_targets": True,
            "entity_types": [{"filters": {"test": "is_family", "subject": "other", "value": "player"}, "max_dist": 28}]},
        "minecraft:behavior.float": {"priority": 0},
        "minecraft:damage_sensor": {"triggers": [{"cause": c, "deals_damage": "no"}
                                                 for c in ("fall", "lightning", "freezing", "fire", "fire_tick")]},
        "minecraft:fire_immune": {},
        "minecraft:breathable": {"total_supply": 15, "suffocate_time": 0},
        "minecraft:despawn": {"filters": {"all_of": [{"test": "is_persistent", "value": False},
                                                     {"test": "distance_to_nearest_player", "operator": ">", "value": 64}]}},
        "minecraft:experience_reward": {"on_death": "q.last_hit_by_player ? 400 : 0"},
        "minecraft:loot": {"table": LOOT},
        "minecraft:nameable": {},
        "minecraft:is_hidden_when_invisible": {},
        "minecraft:conditional_bandwidth_optimization": {},
    }
    events = {"minecraft:entity_spawned": {"add": {"component_groups": ["truepiece:human"]}},
              "truepiece:natural": {"add": {"component_groups": ["truepiece:human"]}, "set_property": {"truepiece:natural": True}},
              **{f"truepiece:as_{f}": become(f) for f in FORMS}}
    return {"format_version": ENTITY_FORMAT, "minecraft:entity": {
        "description": {"identifier": ID, "is_spawnable": True, "is_summonable": True, "properties": props},
        "component_groups": {f"truepiece:{f}": group(f) for f in FORMS},
        "components": comps,
        "events": events}}


def spawn_rule():
    return {"format_version": ENTITY_FORMAT, "minecraft:spawn_rules": {
        "description": {"identifier": ID, "population_control": "monster"},
        "conditions": [{
            "minecraft:spawns_on_surface": {},
            "minecraft:brightness_filter": {"min": 0, "max": 15, "adjust_for_weather": True},
            "minecraft:spawn_event": {"event": "truepiece:natural"},
            "minecraft:difficulty_filter": {"min": "easy", "max": "hard"},
            "minecraft:weight": {"default": 1},
            "minecraft:herd": {"min_size": 1, "max_size": 1},
            "minecraft:density_limit": {"surface": 1},
            "minecraft:biome_filter": [{"test": "has_biome_tag", "value": "monster"}] +
                                      [{"test": "has_biome_tag", "operator": "not", "value": t}
                                       for t in ("nether", "the_end", "ocean", "mooshroom_island")]}]}}


def loot():
    def pool(item, lo, hi, player=True):
        p = {"rolls": 1, "entries": [{"type": "item", "name": item, "weight": 1,
                                      "functions": [{"function": "set_count", "count": {"min": lo, "max": hi}}]}]}
        if player:
            p["conditions"] = [{"condition": "killed_by_player_or_pets"}]
        return p
    return {"pools": [pool("minecraft:emerald", 14, 26), pool("minecraft:gold_ingot", 6, 12), pool("minecraft:diamond", 3, 6),
                      pool("minecraft:netherite_scrap", 1, 2), pool("minecraft:golden_apple", 1, 3), pool("minecraft:blaze_rod", 3, 6, False)]}


def main():
    sheet, g = KH.built()
    geo = sheet.json(g)
    save(sheet.img, RP / f"{TEX['human']}.png")
    wjson(RP / "models" / "entity" / "kaido.geo.json", geo, compact=True)
    for form in ("hybrid", "dragon"):
        wjson(RP / "models" / "entity" / f"kaido_{form}.geo.json", merged(form), compact=True)
    wjson(RP / "animations" / "kaido.animation.json", animations())
    wjson(RP / "animation_controllers" / "kaido.animation_controllers.json", controller())
    wjson(RP / "entity" / "kaido.entity.json", client_entity())
    wjson(RP / "render_controllers" / "kaido.render_controllers.json", render_controllers())
    wjson(BP / "entities" / "kaido.json", behavior())
    wjson(BP / "spawn_rules" / "kaido.json", spawn_rule())
    wjson(BP / LOOT, loot())
    print("kaido written:", sum(len(b.get("cubes", [])) for b in geo["minecraft:geometry"][0]["bones"]), "cubes")


if __name__ == "__main__":
    main()
