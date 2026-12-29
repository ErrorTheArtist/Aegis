import effects_entity as FE
import mahoraga_anims as MA
import mahoraga_skills as MS
from sculpt import BP, FORMAT, NS, RP, wjson

ID = f"{NS}:mahoraga"
LOOT = "loot_tables/entities/mahoraga.json"
LIMBS = ("stance", "breathe", "walk", "look", "wheel", "tail", "wings", "sash")
CLIPS = (*MA.SWINGS, "roar", *MS.CASTS)
WIDTH, HEIGHT = 1.4, 3.9
SPEED = 0.3
TURNS = 8
FRAMES, FADE = 4, 6
SOILS = ("grass", "stone", "sand", "snow", "nether", "end", "slate")


def behaviour():
    turn, cast = f"{NS}:turn", f"{NS}:cast"
    free, casting = f"{NS}:free", f"{NS}:casting"
    comp = {
        "type_family": {"family": ["mahoraga", "shikigami", "jujutsu_boss", "monster", "mob"]},
        "health": {"value": 800, "max": 800},
        "boss": {"hud_range": 48, "should_darken_sky": False},
        "collision_box": {"width": WIDTH, "height": HEIGHT},
        "movement": {"value": SPEED},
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
        "damage_sensor": {"triggers": [{"cause": "fall", "deals_damage": "no"}, {"cause": "suffocation", "deals_damage": "no"}]},
        "breathable": {"total_supply": 15, "suffocate_time": 0},
        "hurt_on_condition": {"damage_conditions": [
            {"filters": {"test": "in_lava", "subject": "self", "operator": "==", "value": True}, "cause": "lava", "damage_per_tick": 4}]},
        "experience_reward": {"on_death": "q.last_hit_by_player ? 500 : 0"},
        "ambient_sound_interval": {"value": 8.0, "range": 12.0, "event_name": "ambient"},
        "nameable": {},
        "loot": {"table": LOOT},
        "conditional_bandwidth_optimization": {},
        "pushable_by_block": {},
    }
    roam = {
        "movement": {"value": SPEED},
        "behavior.delayed_attack": {
            "priority": 3, "attack_once": False, "track_target": True, "require_complete_path": False, "random_stop_interval": 0,
            "reach_multiplier": 2.2, "speed_multiplier": 1.15, "attack_duration": 0.9, "hit_delay_pct": 0.56},
        "behavior.random_stroll": {"priority": 6, "speed_multiplier": 0.6},
        "behavior.look_at_player": {"priority": 7, "look_distance": 16, "look_time": {"min": 2, "max": 4}},
        "behavior.random_look_around": {"priority": 8},
    }
    held = {"movement": {"value": 0.0}, "body_rotation_always_follows_head": {}}
    full = lambda d: {f"minecraft:{k}": v for k, v in d.items()}
    swap = lambda on, off: {"remove": {"component_groups": [off]}, "add": {"component_groups": [on]}}
    return {"format_version": FORMAT, "minecraft:entity": {
        "description": {"identifier": ID, "is_spawnable": False, "is_summonable": True, "properties": {
            turn: {"type": "int", "range": [0, TURNS - 1], "default": 0, "client_sync": True},
            cast: {"type": "int", "range": [0, len(MS.CASTS)], "default": 0, "client_sync": True},
            f"{NS}:soil": {"type": "int", "range": [0, len(SOILS) - 1], "default": 1, "client_sync": True}}},
        "component_groups": {free: full(roam), casting: full(held)},
        "components": full(comp),
        "events": {"minecraft:entity_spawned": {"add": {"component_groups": [free]}}, f"{NS}:cast_start": swap(casting, free), f"{NS}:cast_end": swap(free, casting)}}}


def pick(table):
    out = "0"
    for n, value in table.items():
        out = f"(v.cast == {MS.CASTS.index(n) + 1} ? {value} : {out})"
    return out


def layers():
    fx = f"textures/entity/{NS}/fx"
    tones = ("holy", "void", "gilt")
    kinds = (*tones, "ring")
    blade = {f"saber_{t}{f}": f"{fx}/saber_{t}_{f}" for t in tones for f in range(FRAMES)}
    arc = {f"sweep_{t}{f}": f"{fx}/sweep_{t}_{f}" for t in kinds for f in range(FADE)}
    rock = {f"rock_{s}": f"{fx}/boulder_{s}" for s in SOILS}
    tone = pick({n: str(tones.index(t) * FRAMES) for n, (_, _, t) in MS.SABER.items()})
    fade = pick({n: f"{kinds.index(k) * FADE} + (v.t < {b:g} ? math.mod(math.floor(v.t * 20), 2) : math.clamp(1 + math.floor((v.t - {b:g}) * {(FADE - 1) / (c - b):g}), 1, {FADE - 1}))"
                 for n, (a, b, c, k) in MS.SWEEPS.items()})
    out = {
        **FE.controller("solid", "default", "default", ["default"]),
        **FE.controller("mahoraga_saber", "saber", "glow", list(blade), f"{tone} + math.mod(math.floor(q.life_time * 18), {FRAMES})", True),
        **FE.controller("mahoraga_sweep", "sweep", "glow", list(arc), fade, True),
        **FE.controller("mahoraga_boulder", "boulder", "default", list(rock), f"q.property('{NS}:soil')"),
    }
    shown = [f"controller.render.{NS}.solid", *({f"controller.render.{NS}.mahoraga_{n}": MS.SHOWS[n]} for n in ("boulder", "saber", "sweep"))]
    return out, shown, {**blade, **arc, **rock}


def client():
    moods = ("attack", "mood", "wheel", "cast")
    _, shown, extra = layers()
    limbs = [{n: "v.calm"} if n in ("look", "walk") else n for n in LIMBS]
    return {"format_version": "1.10.0", "minecraft:client_entity": {"description": {
        "identifier": ID,
        "materials": {"default": "entity_alphatest", "glow": "entity_alphablend"},
        "textures": {"default": f"textures/entity/{NS}/mahoraga", **extra},
        "geometry": {"default": f"geometry.{NS}.mahoraga", **{n: f"geometry.{NS}.mahoraga_{n}" for n in ("saber", "sweep", "boulder")}},
        "animations": {**{n: f"{MA.A}.{n}" for n in (*LIMBS, *CLIPS)}, **{f"{n}_state": f"{MA.C}.{n}" for n in moods}},
        "scripts": {"initialize": MA.INIT, "pre_animation": MA.PRE, "animate": [*limbs, *(f"{n}_state" for n in moods)], "scale": str(MA.SCALE)},
        "sound_effects": {n: f"{NS}.mahoraga.{n}" for n in SOUNDS if n in ("slash", "heave", "smash", "roar", "wheel")},
        "render_controllers": shown,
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


ALIKE = {
    "charge": (files("sounds/mob/warden/sonic_charge{}", 4, 0.8), 48),
    "ignite": (files("sounds/block/beacon/power{}", 3, 0.8, 1.2) + files("sounds/item/trident/thunder{}", 2, 1.3, 0.5), 48),
    "swing": (files("sounds/item/trident/riptide_mono{}", 3, 0.8), 48),
    "cleave": (files("sounds/item/trident/thunder{}", 2, 0.75, 1.3), 80),
    "crash": ([{"name": "sounds/item/mace/smash_ground_heavy", "pitch": 0.8, "volume": 1.4}] + files("sounds/random/explode{}", 4, 0.75, 1.0), 80),
    "hush": (files("sounds/block/respawn_anchor/deplete{}", 2, 0.6), 48),
    "sever": (files("sounds/mob/warden/sonic_boom{}", 4, 0.9, 1.3), 80),
    "tear": (files("sounds/block/end_portal/eyeplace{}", 3, 0.5, 1.3), 64),
    "shatter": (files("sounds/block/amethyst_cluster/break{}", 4, 0.7, 1.4), 64),
    "launch": (files("sounds/item/wind_charge/wind_burst{}", 3, 0.7, 1.4), 64),
    "dive": (files("sounds/item/trident/riptide_mono{}", 3, 0.6, 1.4), 80),
    "grunt": (files("sounds/mob/warden/angry_{}", 6, 0.7, 1.2), 48),
    "rip": ([{"name": "sounds/mob/warden/dig", "pitch": 1.4, "volume": 1.2}], 48),
    "toss": (files("sounds/item/mace/smash_air{}", 3, 0.6, 1.3), 64),
    "omen": ([{"name": "sounds/block/end_portal/endportal", "pitch": 0.8, "volume": 0.9}], 96),
    "wheel": (files("sounds/block/respawn_anchor/charge{}", 3, 0.6, 1.4), 96),
    "gong": (files("sounds/block/bell/bell_use0{}", 2, 0.7, 1.6), 96),
    "beam": (files("sounds/item/trident/thunder{}", 2, 1.15, 1.0), 72),
    "judge": ([{"name": "sounds/mob/wither/spawn", "pitch": 1.1, "volume": 1.0}], 128),
    "adapt": ([{"name": "sounds/random/use_totem", "pitch": 0.7, "volume": 0.9}], 64),
    "open": ([{"name": "sounds/block/beacon/activate", "pitch": 1.5, "volume": 0.8}, {"name": "sounds/block/conduit/activate", "pitch": 1.3, "volume": 0.9}], 32),
    "close": ([{"name": "sounds/block/beacon/deactivate", "pitch": 1.5, "volume": 0.7}], 32),
    "stop": (files("sounds/block/amethyst/resonate{}", 4, 1.35, 1.2), 24),
    "pull": (files("sounds/mob/breeze/inhale{}", 2, 0.55, 1.4), 48),
    "drone": (files("sounds/block/respawn_anchor/ambient{}", 3, 0.7, 1.1), 32),
    "repel": (files("sounds/mob/breeze/wind_burst{}", 3, 0.6, 1.4) + files("sounds/random/explode{}", 4, 1.35, 0.9), 72),
    "merge": (files("sounds/block/respawn_anchor/set_spawn{}", 3, 0.55, 1.4), 64),
    "erase": (files("sounds/mob/warden/sonic_boom{}", 4, 0.6, 1.5), 96),
    "blink": ([{"name": "sounds/mob/endermen/portal", "pitch": 1.7, "volume": 0.8}, {"name": "sounds/mob/endermen/portal2", "pitch": 1.7, "volume": 0.8}], 32),
    "expanse": ([{"name": "sounds/block/end_portal/endportal", "pitch": 0.55, "volume": 1.2}], 96),
    "take": ([{"name": "sounds/random/pop", "pitch": 1.0, "volume": 0.5}, {"name": "sounds/random/orb", "pitch": 0.7, "volume": 0.35}], 16),
}


def sounds():
    wjson(RP / "sounds" / "sound_definitions.json", {"format_version": "1.14.0", "sound_definitions": {
        f"{NS}.{group}.{n}": {"category": "hostile", "min_distance": 4.0, "max_distance": float(far), "sounds": s}
        for group, table in (("mahoraga", SOUNDS), ("fx", ALIKE)) for n, (s, far) in table.items()} | {
        f"{NS}.score.unlimited_void": {"category": "ui", "sounds": [{"name": f"sounds/{NS}/unlimited_void", "stream": True, "is3D": False, "volume": 1.0, "load_on_low_memory": True}]}}})
    wjson(RP / "sounds.json", {"entity_sounds": {"entities": {ID: {
        "volume": 1.0, "pitch": [0.95, 1.05], "events": {n: f"{NS}.mahoraga.{n}" for n in ("ambient", "hurt", "death", "step")}}}}})


def write():
    wjson(BP / "entities" / "mahoraga.json", behaviour())
    wjson(BP / LOOT, {"pools": [{"rolls": 1, "entries": [{"type": "item", "name": f"{NS}:divine_wheel", "weight": 1}]}]})
    wjson(RP / "entity" / "mahoraga.entity.json", client())
    wjson(RP / "render_controllers" / "mahoraga.render_controllers.json", {"format_version": "1.10.0", "render_controllers": layers()[0]})
    sounds()
