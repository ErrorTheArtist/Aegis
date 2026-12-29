from sculpt import BP, FORMAT, NS, RP, num, wjson

T = "q.life_time"
SIZE, PITCH, ROLL, TONE, SPIN, SHUT, YAW = (f"{NS}:{n}" for n in ("size", "pitch", "roll", "tone", "turn", "shut", "yaw"))
PROP = {SIZE: ("float", 0.05, 24.0, 1.0), PITCH: ("float", -90.0, 90.0, 0.0), ROLL: ("float", -180.0, 180.0, 0.0), TONE: ("int", 0, 7, 0), SPIN: ("int", 0, 63, 0),
        YAW: ("float", -180.0, 180.0, 0.0)}
AIM = {"aim": {"rotation": [f"q.property('{PITCH}')", 0, 0]}}
TILT = {**AIM, "roll": {"rotation": [0, 0, f"q.property('{ROLL}')"]}}


def keyed(**tracks):
    return {k: {f"{t:.3f}": v for t, v in track} for k, track in tracks.items()}


def grow(track):
    return {"scale": {f"{t:.3f}": v if isinstance(v, list) else [v, v, v] for t, v in track}}


def animations(extra):
    hold = {"loop": "hold_on_last_frame"}
    wide = lambda track: {"scale": {f"{t:.3f}": [v, 1, v] for t, v in track}}
    return {
        "pillar.strike": {**hold, "animation_length": 1.1, "bones": {
            "core": wide([(0, 0.05), (0.06, 0.12), (0.12, 1.5), (0.24, 1.0), (0.62, 0.8), (0.86, 0.12), (1.0, 0.0)]),
            "tube": wide([(0, 0.0), (0.06, 0.05), (0.13, 1.35), (0.26, 1.0), (0.62, 0.92), (0.88, 0.25), (1.0, 0.0)]),
            "halo": wide([(0, 0.05), (0.06, 0.10), (0.14, 1.6), (0.30, 1.1), (0.62, 1.0), (0.92, 0.30), (1.04, 0.0)]),
            "disc": wide([(0, 0.0), (0.06, 0.2), (0.16, 1.5), (0.34, 1.15), (0.66, 1.0), (1.0, 0.0)])}},
        "pillar.turn": {"loop": True, "bones": {"tube": {"rotation": [0, f"{T} * 130", 0]}, "halo": {"rotation": [0, f"{T} * -40", 0]}, "disc": {"rotation": [0, f"{T} * 90", 0]}}},
        "rift.fly": {"loop": True, "bones": {**TILT, "roll": {**TILT["roll"], "scale": [f"math.min(1, 0.25 + {T} * 5)", f"1 + math.sin({T} * 1400) * 0.08", f"math.min(1, 0.25 + {T} * 5)"]}}},
        "tear.open": {**hold, "animation_length": 1.5, "bones": {"roll": {"scale": {
            "0.000": [0.04, 0.02, 1], "0.070": [0.95, 0.05, 1], "0.160": [1.08, 1.25, 1], "0.260": [1, 0.92, 1], "0.900": [1.02, 1.04, 1],
            "1.050": [1.0, 0.72, 1], "1.180": [0.98, 0.06, 1], "1.260": [0.2, 0.02, 1], "1.300": [0, 0, 0]}}}},
        "tear.aim": {"loop": True, "bones": TILT},
        "wave.burst": {"loop": True, "bones": {**AIM, "ring": {"rotation": [0, f"{T} * 35", 0], "scale": [
            f"0.12 + 3.6 * (1 - math.pow(1 - math.min(1, {T} / 0.62), 2.4))", f"math.max(0, 1.5 - {T} * 2.0)",
            f"0.12 + 3.6 * (1 - math.pow(1 - math.min(1, {T} / 0.62), 2.4))"]}}},
        "rend.rise": extra["rend"],
        "rend.glow": {**hold, "animation_length": 2.6, "bones": {
            "crack": {"scale": {"0.000": [0, 1, 0.2], "0.060": [1.6, 1, 1.05], "0.300": [1.0, 1, 1], "1.700": [0.75, 1, 1], "2.500": [0, 1, 1]}},
            "veil": {"scale": {"0.000": [1, 0, 0.4], "0.080": [1, 1.25, 1], "0.220": [1, 1.0, 1], "0.620": [1, 0.55, 1], "0.760": [1, 0, 1]}}}},
        "crater.rise": extra["crater"],
        "debris.fly": extra["debris"],
        "boulder.tumble": {"loop": True, "bones": {"rock": {"rotation": [f"{T} * -330", 0, f"{T} * 60"]}}},
        "wheel.aim": {"loop": True, "bones": AIM},
        "wheel.turn": {"loop": True, "bones": {"spin": {"rotation": [0, "v.angle", 0], "scale": ["v.open", "v.open", "v.open"]}}},
        "wheel.seal": {"loop": True, "bones": {
            "seal": {"rotation": [0, f"v.angle * 0.5 - {T} * 14", 0], "scale": f"v.open * (1 + v.pulse * 0.10 + math.sin({T} * 90) * 0.01)"},
            "seal2": {"rotation": [0, f"{T} * 32 - v.angle", 0], "scale": "v.open * (0.9 + v.pulse * 0.25)"}}},
    }


WHEEL_PRE = [
    "v.want = " + f"q.property('{SPIN}') * 45;",
    "v.pulse = math.lerp(v.pulse, v.want > v.angle + 3 ? 1 : 0, math.min(1, q.delta_time * 10));",
    "v.angle = math.lerp(v.angle, v.want, math.min(1, q.delta_time * 9));",
    f"v.goal = {T} < 0.05 || q.property('{SHUT}') ? 0 : 1;",
    "v.open = math.lerp(v.open, v.goal, math.min(1, q.delta_time * (v.goal > 0.5 ? 6 : 14)));",
]
WHEEL_INIT = ["v.want = 0;", "v.pulse = 0;", "v.angle = -200;", "v.goal = 0;", "v.open = 0;"]


def fx(name, props, life, box=0.25):
    out = {}
    for p in props:
        if p == SHUT:
            out[p] = {"type": "bool", "default": False, "client_sync": True}
        else:
            kind, lo, hi, base = PROP[p]
            out[p] = {"type": kind, "range": [lo, hi], "default": base, "client_sync": True}
    return {"format_version": FORMAT, "minecraft:entity": {
        "description": {"identifier": f"{NS}:{name}", "is_spawnable": False, "is_summonable": True, "properties": out},
        "component_groups": {f"{NS}:gone": {"minecraft:instant_despawn": {}}},
        "components": {
            "minecraft:type_family": {"family": ["jujutsu_fx", "inanimate"]},
            "minecraft:collision_box": {"width": box, "height": box},
            "minecraft:physics": {"has_gravity": False, "has_collision": False},
            "minecraft:damage_sensor": {"triggers": [{"deals_damage": "no"}]},
            "minecraft:health": {"value": 1, "max": 1},
            "minecraft:fire_immune": {},
            "minecraft:knockback_resistance": {"value": 1.0},
            "minecraft:breathable": {"breathes_air": True, "breathes_water": True, "suffocate_time": 0},
            "minecraft:transient": {},
            "minecraft:timer": {"time": {"min": life, "max": life}, "looping": False, "time_down_event": {"event": f"{NS}:vanish", "target": "self"}}},
        "events": {f"{NS}:vanish": {"add": {"component_groups": [f"{NS}:gone"]}}}}}


def controller(name, geometry, material, textures, pick=None, unlit=False):
    c = {}
    if len(textures) > 1:
        c["arrays"] = {"textures": {"Array.frames": [f"Texture.{t}" for t in textures]}}
        c["textures"] = [f"Array.frames[{pick}]"]
    else:
        c["textures"] = [f"Texture.{textures[0]}"]
    c = {"geometry": f"Geometry.{geometry}", "materials": [{"*": f"Material.{material}"}], **c}
    if unlit:
        c["ignore_lighting"] = True
    return {f"controller.render.{NS}.{name}": c}


def client(name, geometry, textures, anims, controllers, scripts=None, glow=False):
    s = {**(scripts or {}), "animate": list(anims), "scale": f"q.property('{SIZE}')"}
    return {"format_version": "1.10.0", "minecraft:client_entity": {"description": {
        "identifier": f"{NS}:{name}",
        "materials": {"solid": "entity_alphatest", "glow": "entity_alphablend"},
        "textures": {t: f"textures/entity/{NS}/fx/{p}" for t, p in textures.items()},
        "geometry": {k: f"geometry.{NS}.{v}" for k, v in geometry.items()},
        "animations": {k: f"animation.{NS}.{v}" for k, v in anims.items()},
        "scripts": s,
        "render_controllers": [f"controller.render.{NS}.{c}" for c in controllers]}}}


def write(extra, soils, tones, flicker, fade):
    lib = animations(extra)
    wjson(RP / "animations" / "effects.animation.json", {"format_version": "1.8.0", "animations": {f"animation.{NS}.{k}": v for k, v in lib.items()}})
    tone = f"q.property('{TONE}')"
    loop = f"math.mod(math.floor({T} * 16), {{}})"
    fading = lambda start, long: f"math.clamp(math.floor(({T} - {start}) / {long} * {fade}), 0, {fade - 1})"
    ground = {s: s for s in soils}
    shades = lambda name, names, n: {f"{t}{f}": f"{name}_{t}_{f}" for t in names for f in range(n)}
    pillar = shades("pillar", ("holy", "gilt"), flicker)
    wave = shades("wave", tones, fade)
    rend = {f"g{f}": f"rend_{f}" for f in range(fade)}
    rcs = {
        **controller("pillar", "default", "glow", list(pillar), f"{tone} * {flicker} + {loop.format(flicker)}", True),
        **controller("rift", "default", "glow", ["f0", "f1", "f2"], loop.format(3), True),
        **controller("tear", "default", "glow", ["f0", "f1", "f2"], f"math.mod(math.floor({T} * 11), 3)", True),
        **controller("wave", "default", "glow", list(wave), f"{tone} * {fade} + {fading(0.04, 0.6)}", True),
        **controller("soil", "default", "solid", soils, tone),
        **controller("rend_glow", "glow", "glow", list(rend), fading(0.10, 0.66), True),
        **controller("wheel", "default", "solid", ["gold"], None, True),
        **controller("wheel_glow", "glow", "glow", ["sigil"], None, True),
    }
    wjson(RP / "render_controllers" / "effects.render_controllers.json", {"format_version": "1.10.0", "render_controllers": rcs})
    frames = lambda n: {f"f{i}": f"{n}_{i}" for i in range(3)}
    dirt = lambda n: {s: f"{n}_{s}" for s in soils}
    table = {
        "pillar": ([SIZE, TONE], 4, client("pillar", {"default": "pillar"}, pillar, {"strike": "pillar.strike", "turn": "pillar.turn"}, ["pillar"])),
        "rift": ([SIZE, PITCH, ROLL], 4, client("rift", {"default": "rift"}, frames("rift"), {"fly": "rift.fly"}, ["rift"])),
        "tear": ([SIZE, PITCH, ROLL], 4, client("tear", {"default": "tear"}, frames("tear"), {"aim": "tear.aim", "open": "tear.open"}, ["tear"])),
        "wave": ([SIZE, PITCH, TONE], 3, client("wave", {"default": "wave"}, wave, {"burst": "wave.burst"}, ["wave"])),
        "crater": ([SIZE, TONE], 6, client("crater", {"default": "crater"}, dirt("crater"), {"rise": "crater.rise"}, ["soil"])),
        "debris": ([SIZE, TONE], 6, client("debris", {"default": "debris"}, dirt("debris"), {"fly": "debris.fly"}, ["soil"])),
        "boulder": ([SIZE, TONE], 6, client("boulder", {"default": "boulder"}, dirt("boulder"), {"tumble": "boulder.tumble"}, ["soil"])),
        "rend": ([SIZE, TONE], 5, client("rend", {"default": "rend", "glow": "rend_glow"}, {**dirt("rend"), **rend}, {"rise": "rend.rise", "glow": "rend.glow"}, ["soil", "rend_glow"])),
        "wheel": ([SIZE, PITCH, SPIN, SHUT], 14, client("wheel", {"default": "wheel", "glow": "wheel_glow"}, {"gold": "wheel", "sigil": "sigil"},
                  {"aim": "wheel.aim", "turn": "wheel.turn", "seal": "wheel.seal"}, ["wheel", "wheel_glow"], {"initialize": WHEEL_INIT, "pre_animation": WHEEL_PRE})),
    }
    for name, (props, life, ce) in table.items():
        wjson(BP / "entities" / "fx" / f"{name}.json", fx(name, props, life))
        wjson(RP / "entity" / "fx" / f"{name}.entity.json", ce)
    print(f"{len(table)} effect entities")
