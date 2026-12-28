from effects_entity import AIM, PITCH, SHUT, SIZE, T, TONE, client, controller, fx
from sculpt import BP, NS, RP, wjson

FACE = {"rotation": ["q.camera_rotation(0)", "q.camera_rotation(1)", 0]}
OPEN_INIT = ["v.open = 0;", "v.goal = 0;"]
SPAN = {"orb": 60, "void_dome": 24}


def opening(speed, close):
    return [f"v.goal = {T} < 0.03 || q.property('{SHUT}') ? 0 : 1;", f"v.open = math.lerp(v.open, v.goal, math.min(1, q.delta_time * (v.goal > 0.5 ? {speed} : {close})));"]


def animations():
    out = {
        "orb.face": {"back": {**FACE, "scale": f"1 + math.sin({T} * 520) * 0.05"}, "face": dict(FACE)},
        "orb.turn": {
            "root": {"scale": "v.open"},
            "rays": {"rotation": [0, 0, f"{T} * 40"], "scale": f"0.92 + math.sin({T} * 900) * 0.12"},
            "glow": {"rotation": [0, 0, f"-{T} * 70"]},
            "core": {"scale": f"1 + math.sin({T} * 1300) * 0.025"},
            "spinA": {"rotation": [0, f"-{T} * 420", 0], "scale": f"1 + math.sin({T} * 700) * 0.04"},
            "spinB": {"rotation": [0, f"-{T} * 260", 0], "scale": f"1 + math.sin({T} * 610 + 90) * 0.05"}},
        "wake.fly": {**AIM, "spin": {"rotation": [0, 0, f"{T} * 380"], "scale": [f"math.min(1, 0.3 + {T} * 6)", f"math.min(1, 0.3 + {T} * 6)", f"math.min(1, 0.08 + {T} * 4)"]}},
        "veil.aim": dict(AIM),
        "shell.burst": {"ball": {"rotation": [0, f"{T} * 24", 0], "scale": f"0.15 + 0.85 * (1 - math.pow(1 - math.min(1, {T} / 0.34), 3))"}},
        "void_dome.open": {"dome": {"scale": "v.open", "rotation": [0, f"math.sin({T} * 14) * 4", 0]}},
        "void_floor.open": {"disc": {"scale": ["v.open", 1, "v.open"], "rotation": [0, f"{T} * -5", 0]}},
    }
    return {k: {"loop": True, "bones": v} for k, v in out.items()}


def write(tones, frames, fade):
    wjson(RP / "animations" / "limitless.animation.json", {"format_version": "1.8.0", "animations": {f"animation.{NS}.{k}": v for k, v in animations().items()}})
    tone = f"q.property('{TONE}')"
    loop = f"math.mod(math.floor({T} * 14), {frames})"
    fading = lambda long: f"math.clamp(math.floor({T} / {long} * {fade}), 0, {fade - 1})"
    shades = lambda name, names: {f"{t}{f}": f"{name}_{t}_{f}" for t in names for f in range(frames)}
    steps = lambda name: {f"f{i}": f"{name}_{i}" for i in range(fade)}
    orb, wake = shades("orb", tones), shades("wake", tones[:3])
    rcs = {
        **controller("orb", "default", "glow", list(orb), f"{tone} * {frames} + {loop}", True),
        **controller("wake", "default", "glow", list(wake), f"{tone} * {frames} + {loop}", True),
        **controller("veil", "default", "glow", list(steps("veil")), fading(0.5), True),
        **controller("shell", "default", "glow", list(steps("shell")), fading(0.8), True),
        **controller("void_dome", "default", "solid", ["sky"], None, True),
        **controller("void_floor", "floor", "solid", ["floor"], None, True),
    }
    wjson(RP / "render_controllers" / "limitless.render_controllers.json", {"format_version": "1.10.0", "render_controllers": rcs})
    table = {
        "orb": ([SIZE, TONE, SHUT], SPAN["orb"], client("orb", {"default": "orb"}, orb, {"face": "orb.face", "turn": "orb.turn"}, ["orb"],
                {"initialize": OPEN_INIT, "pre_animation": opening(11, 18)})),
        "wake": ([SIZE, PITCH, TONE], 6, client("wake", {"default": "wake"}, wake, {"fly": "wake.fly"}, ["wake"])),
        "veil": ([SIZE, PITCH], 2, client("veil", {"default": "veil"}, steps("veil"), {"aim": "veil.aim"}, ["veil"])),
        "shell": ([SIZE], 2, client("shell", {"default": "shell"}, steps("shell"), {"burst": "shell.burst"}, ["shell"])),
        "void_dome": ([SIZE, SHUT], SPAN["void_dome"], client("void_dome", {"default": "void_dome", "floor": "void_floor"}, {"sky": "void_dome", "floor": "void_floor"},
                      {"open": "void_dome.open", "spread": "void_floor.open"}, ["void_dome", "void_floor"], {"initialize": OPEN_INIT, "pre_animation": opening(5, 20)})),
    }
    for name, (props, life, ce) in table.items():
        wjson(BP / "entities" / "fx" / f"{name}.json", fx(name, props, life))
        wjson(RP / "entity" / "fx" / f"{name}.entity.json", ce)
    print(f"{len(table)} Limitless entities")
