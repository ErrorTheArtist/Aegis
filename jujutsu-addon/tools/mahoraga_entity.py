import mahoraga_anims as MA
from sculpt import BP, FORMAT, NS, RP, wjson

ID = f"{NS}:mahoraga"
LIMBS = ("stance", "breathe", "walk", "look", "wheel", "tail", "wings", "sash")
CLIPS = (*MA.SWINGS, "roar")
WIDTH, HEIGHT = 1.4, 3.9
TURNS = 8
REST = 4


def behaviour():
    turn, ready = f"{NS}:turn", f"{NS}:ready"
    comp = {
        "type_family": {"family": ["mahoraga", "shikigami", "jujutsu_boss", "monster", "mob"]},
        "health": {"value": 800, "max": 800},
        "boss": {"hud_range": 48, "should_darken_sky": False},
        "collision_box": {"width": WIDTH, "height": HEIGHT},
        "movement": {"value": 0.3},
        "movement.basic": {},
        "navigation.walk": {"can_path_over_water": True, "avoid_damage_blocks": True, "can_sink": False},
        "jump.static": {},
        "variable_max_auto_step": {"base_value": 1.5625, "jump_prevented_value": 0.5625},
        "physics": {},
        "knockback_resistance": {"value": 1.0},
        "follow_range": {"value": 48, "max": 48},
        "attack": {"damage": 16},
        "behavior.float": {"priority": 0},
        "behavior.hurt_by_target": {"priority": 1},
        "behavior.nearest_attackable_target": {
            "priority": 2, "must_see": True, "within_radius": 32, "must_see_forget_duration": 10, "reselect_targets": True,
            "entity_types": [{"filters": {"test": "is_family", "subject": "other", "value": "player"}, "max_dist": 32}]},
        "behavior.delayed_attack": {
            "priority": 3, "attack_once": False, "track_target": True, "require_complete_path": False, "random_stop_interval": 0,
            "reach_multiplier": 2.2, "speed_multiplier": 1.15, "attack_duration": 0.9, "hit_delay_pct": 0.56},
        "behavior.random_stroll": {"priority": 6, "speed_multiplier": 0.6},
        "behavior.look_at_player": {"priority": 7, "look_distance": 16, "look_time": {"min": 2, "max": 4}},
        "behavior.random_look_around": {"priority": 8},
        "damage_sensor": {"triggers": [
            {"cause": "fall", "deals_damage": "no"},
            {"on_damage": {"filters": {"test": "bool_property", "subject": "self", "domain": ready, "value": True}, "event": f"{NS}:turn_wheel", "target": "self"},
             "deals_damage": "yes"}]},
        "breathable": {"total_supply": 15, "suffocate_time": 0},
        "hurt_on_condition": {"damage_conditions": [
            {"filters": {"test": "in_lava", "subject": "self", "operator": "==", "value": True}, "cause": "lava", "damage_per_tick": 4}]},
        "experience_reward": {"on_death": "q.last_hit_by_player ? 500 : 0"},
        "ambient_sound_interval": {"value": 8.0, "range": 12.0, "event_name": "ambient"},
        "nameable": {},
        "conditional_bandwidth_optimization": {},
        "pushable_by_block": {},
    }
    return {"format_version": FORMAT, "minecraft:entity": {
        "description": {"identifier": ID, "is_spawnable": True, "is_summonable": True, "properties": {
            turn: {"type": "int", "range": [0, TURNS - 1], "default": 0, "client_sync": True},
            ready: {"type": "bool", "default": True}}},
        "component_groups": {f"{NS}:turned": {"minecraft:timer": {"time": REST, "looping": False, "time_down_event": {"event": f"{NS}:wheel_ready", "target": "self"}}}},
        "components": {f"minecraft:{k}": v for k, v in comp.items()},
        "events": {
            f"{NS}:turn_wheel": {"add": {"component_groups": [f"{NS}:turned"]},
                                 "set_property": {turn: f"math.mod(q.property('{turn}') + 1, {TURNS})", ready: False}},
            f"{NS}:wheel_ready": {"remove": {"component_groups": [f"{NS}:turned"]}, "set_property": {ready: True}}}}}


def client():
    moods = ("attack", "mood", "wheel")
    return {"format_version": "1.10.0", "minecraft:client_entity": {"description": {
        "identifier": ID,
        "materials": {"default": "entity_alphatest"},
        "textures": {"default": f"textures/entity/{NS}/mahoraga"},
        "geometry": {"default": f"geometry.{NS}.mahoraga"},
        "animations": {**{n: f"{MA.A}.{n}" for n in (*LIMBS, *CLIPS)}, **{f"{n}_state": f"{MA.C}.{n}" for n in moods}},
        "scripts": {"initialize": MA.INIT, "pre_animation": MA.PRE, "animate": [*LIMBS, *(f"{n}_state" for n in moods)], "scale": str(MA.SCALE)},
        "sound_effects": {n: f"{NS}.mahoraga.{n}" for n in SOUNDS if n in ("slash", "heave", "smash", "roar", "wheel")},
        "render_controllers": [f"controller.render.{NS}.solid"],
        "spawn_egg": {"texture": f"{NS}_mahoraga_egg", "texture_index": 0},
        "enable_attachables": False}}}


def files(path, count, pitch, volume=1.0):
    return [{"name": path.format(i + 1), "pitch": pitch, "volume": volume} for i in range(count)]


SOUNDS = {
    "ambient": (files("sounds/mob/warden/idle_{}", 8, 0.8, 0.9), 24),
    "hurt": (files("sounds/mob/warden/hurt_{}", 4, 0.75), 24),
    "death": (files("sounds/mob/warden/death_{}", 2, 0.75, 1.2), 48),
    "step": (files("sounds/mob/irongolem/walk{}", 4, 0.6, 0.7), 20),
    "slash": (files("sounds/item/trident/throw{}", 2, 0.7), 24),
    "heave": (files("sounds/mob/warden/attack_impact_{}", 2, 0.6, 0.6), 24),
    "smash": (files("sounds/item/mace/smash_ground{}", 4, 0.7, 1.2), 32),
    "roar": (files("sounds/mob/warden/roar_{}", 5, 0.72, 1.4), 48),
    "wheel": (files("sounds/block/bell/bell_use0{}", 2, 0.55, 0.9), 32),
}


def sounds():
    wjson(RP / "sounds" / "sound_definitions.json", {"format_version": "1.14.0", "sound_definitions": {
        f"{NS}.mahoraga.{n}": {"category": "hostile", "min_distance": 4.0, "max_distance": float(far), "sounds": s} for n, (s, far) in SOUNDS.items()}})
    wjson(RP / "sounds.json", {"entity_sounds": {"entities": {ID: {
        "volume": 1.0, "pitch": [0.95, 1.05], "events": {n: f"{NS}.mahoraga.{n}" for n in ("ambient", "hurt", "death", "step")}}}}})


def write():
    wjson(BP / "entities" / "mahoraga.json", behaviour())
    wjson(RP / "entity" / "mahoraga.entity.json", client())
    wjson(RP / "render_controllers" / "solid.render_controllers.json", {"format_version": "1.10.0", "render_controllers": {
        f"controller.render.{NS}.solid": {"geometry": "Geometry.default", "materials": [{"*": "Material.default"}], "textures": ["Texture.default"]}}})
    sounds()
