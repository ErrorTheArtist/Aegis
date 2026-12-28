#!/usr/bin/env python3
import math
import random

from PIL import Image, ImageDraw

from tp_kit import RP, save, wjson

TEX = RP / "textures" / "particle" / "truepiece"
OUT = RP / "particles"


def tex(name, w, h, fn):
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    px = img.load()
    for x in range(w):
        for y in range(h):
            a = max(0.0, min(1.0, fn((x + 0.5) / w * 2 - 1, (y + 0.5) / h * 2 - 1)))
            px[x, y] = (255, 255, 255, int(a * 255))
    save(img, TEX / f"{name}.png")


rnd = random.Random(77)
NOISE = [[rnd.random() for _ in range(32)] for _ in range(32)]


def puff(x, y):
    i, j = int((x + 1) * 15.99), int((y + 1) * 15.99)
    return max(0.0, 1 - math.hypot(x, y)) ** 1.2 * (0.8 + 0.4 * NOISE[i][j]) * 1.5


BOLT = [(0.0, -1.0), (0.25, -0.72), (-0.15, -0.45), (0.3, -0.2), (-0.2, 0.08), (0.22, 0.36), (-0.12, 0.62), (0.1, 1.0)]


def bolt(x, y):
    best = 9
    for (ax, ay), (bx, by) in zip(BOLT, BOLT[1:]):
        dx, dy = bx - ax, by - ay
        u = max(0, min(1, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy)))
        best = min(best, math.hypot((x - ax - dx * u) * 1.0, (y - ay - dy * u) * 0.25))
    return max(1 - (best - 0.05) * 9, (1 - best * 3) * 0.45)


def blossom(x, y):
    r, th = math.hypot(x, y), math.atan2(y, x)
    edge = 0.42 + 0.52 * abs(math.cos(2.5 * th))
    return min((edge - r) * 9, 1.0) - (0.55 if r < 0.16 else 0.0)


def reticle(x, y):
    r = math.hypot(x, y)
    ring = 1 - abs(r - 0.72) * 14
    hx = (1 - abs(y) * 14) if 0.3 < abs(x) < 0.98 else 0
    hy = (1 - abs(x) * 14) if 0.3 < abs(y) < 0.98 else 0
    dot = 1 - r * 9
    return max(ring, hx, hy, dot)


def textures():
    tex("puff", 32, 32, puff)
    tex("orb", 32, 32, lambda x, y: max(0.0, 1 - math.hypot(x, y)) ** 1.6 * 1.4)
    tex("streak", 32, 32, lambda x, y: (1 - abs(y) * 9) * (1 - abs(x) ** 3))
    tex("bolt", 32, 128, bolt)
    tex("ring", 64, 64, lambda x, y: 1 - abs(math.hypot(x, y) - 0.82) * 8)
    tex("spark", 16, 16, lambda x, y: max((1 - abs(x) * 5) * (1 - abs(y)), (1 - abs(y) * 5) * (1 - abs(x))) * 1.4)
    tex("shard", 16, 16, lambda x, y: 1.2 if abs(x) * 1.5 + abs(y) < 0.9 else 0)
    tex("ember", 8, 8, lambda x, y: (1 - math.hypot(x, y)) * 2.2)
    tex("cross", 32, 32, lambda x, y: max(1 - abs(x - y) * 5, 1 - abs(x + y) * 5) * (1 - max(abs(x), abs(y)) ** 4) * 1.3)
    tex("blossom", 32, 32, blossom)
    tex("reticle", 32, 32, reticle)


SIZE = "(variable.size > 0 ? variable.size : 1)"
AGE = "v.particle_age / v.particle_lifetime"
FIRE = {"0.0": "#FFFFF6D0", "0.18": "#FFFFC040", "0.45": "#FFFF7020", "0.75": "#C8C02810", "1.0": "#00301010"}
CLOUD = {"0.0": "#FFFFE0C8", "0.4": "#E8FFA890", "0.8": "#90F07858", "1.0": "#00C05040"}
WIND = {"0.0": "#00FFFFFF", "0.15": "#D8F0FAFF", "0.7": "#90B4E6FA", "1.0": "#00A0DCF0"}
ELEC = {"0.0": "#FFFFFFFF", "0.5": "#FFB8ECFF", "1.0": "#0060B4FF"}
AZURE = {"0.0": "#FFBCE8FF", "0.6": "#FF5AA8E6", "1.0": "#00285C9C"}
SMOKE = {"0.0": "#B0504040", "1.0": "#00282020"}
STORM = {"0.0": "#00FFFFFF", "0.15": "#E8F4D8FF", "0.5": "#C8B07CF0", "0.85": "#80503CB0", "1.0": "#00302060"}
PINK = {"0.0": "#FFFFFFFF", "0.25": "#FFFFB4DC", "0.7": "#C0F070B4", "1.0": "#00C04080"}
BLOSSOM = {"0.0": "#FFFFE4F0", "0.5": "#FFFF9CC8", "1.0": "#00E0609C"}
FURC = {"0.0": "#FFB67E4E", "0.6": "#E0804E2C", "1.0": "#00502E1A"}
DUST = {"0.0": "#E0C8B48C", "0.6": "#A0A08C6C", "1.0": "#00786650"}
AIR = {"0.0": "#00FFFFFF", "0.12": "#E0FFFFFF", "0.6": "#80E8F0FF", "1.0": "#00DCE6FF"}
SCOPE = {"0.0": "#00FF3030", "0.2": "#FFFF3A3A", "0.8": "#E0FF2020", "1.0": "#00FF0000"}
GOLD = {"0.0": "#FFFFF8C8", "0.5": "#FFFFD040", "1.0": "#00FF8010"}


def uv(w, h):
    return {"texture_width": w, "texture_height": h, "uv": [0, 0], "uv_size": [w, h]}


def grad(g):
    return {"minecraft:particle_appearance_tinting": {"color": {"gradient": g, "interpolant": AGE}}}


def bill(size, w, h, mode="rotate_xyz", extra=None):
    b = {"size": size, "facing_camera_mode": mode, "uv": uv(w, h)}
    if extra:
        b.update(extra)
    return {"minecraft:particle_appearance_billboard": b}


def effect(pid, texture, material, comps):
    base = {"minecraft:emitter_lifetime_once": {"active_time": 0.05}}
    base.update(comps)
    wjson(OUT / f"{pid}.particle.json", {"format_version": "1.10.0", "particle_effect": {
        "description": {"identifier": f"truepiece:{pid}",
                        "basic_render_parameters": {"material": material, "texture": f"textures/particle/truepiece/{texture}"}},
        "components": base}})


def particles():
    effect("breath", "puff", "particles_add", {
        "minecraft:emitter_rate_instant": {"num_particles": f"math.clamp(14 * {SIZE}, 6, 40)"},
        "minecraft:emitter_shape_point": {"direction": ["variable.dx + math.random(-0.22, 0.22)",
                                                        "variable.dy + math.random(-0.22, 0.22)",
                                                        "variable.dz + math.random(-0.22, 0.22)"]},
        "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(0.45, 0.7)"},
        "minecraft:particle_initial_speed": f"math.random(14, 20) * math.sqrt({SIZE})",
        "minecraft:particle_motion_dynamic": {"linear_acceleration": [0, 2.5, 0], "linear_drag_coefficient": 2.2},
        "minecraft:particle_initial_spin": {"rotation": "math.random(0, 360)", "rotation_rate": "math.random(-90, 90)"},
        **bill([f"(0.25 + {AGE} * 1.5) * {SIZE}"] * 2, 32, 32), **grad(FIRE)})
    effect("beam", "puff", "particles_add", {
        "minecraft:emitter_rate_instant": {"num_particles": "math.clamp(variable.len * 1.6, 4, 60)"},
        "minecraft:emitter_shape_point": {"offset": [f"variable.dx * math.random(0, variable.len) + math.random(-0.4, 0.4) * {SIZE}",
                                                     f"variable.dy * math.random(0, variable.len) + math.random(-0.4, 0.4) * {SIZE}",
                                                     f"variable.dz * math.random(0, variable.len) + math.random(-0.4, 0.4) * {SIZE}"],
                                          "direction": ["math.random(-1, 1)", "math.random(-0.4, 1)", "math.random(-1, 1)"]},
        "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(0.25, 0.45)"},
        "minecraft:particle_initial_speed": "math.random(0.5, 2.5)",
        "minecraft:particle_motion_dynamic": {"linear_drag_coefficient": 1.5},
        "minecraft:particle_initial_spin": {"rotation": "math.random(0, 360)"},
        **bill([f"(0.9 + {AGE} * 1.2) * {SIZE}"] * 2, 32, 32), **grad(FIRE)})
    effect("blast", "puff", "particles_add", {
        "minecraft:emitter_rate_instant": {"num_particles": f"math.clamp(18 * {SIZE}, 10, 50)"},
        "minecraft:emitter_shape_sphere": {"radius": f"0.6 * {SIZE}", "direction": "outwards"},
        "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(0.5, 0.9)"},
        "minecraft:particle_initial_speed": f"math.random(3, 7) * {SIZE}",
        "minecraft:particle_motion_dynamic": {"linear_acceleration": [0, 3, 0], "linear_drag_coefficient": 3},
        "minecraft:particle_initial_spin": {"rotation": "math.random(0, 360)"},
        **bill([f"(0.6 + {AGE} * 1.6) * {SIZE}"] * 2, 32, 32), **grad(FIRE)})
    effect("smoke", "puff", "particles_alpha", {
        "minecraft:emitter_rate_instant": {"num_particles": f"math.clamp(8 * {SIZE}, 4, 24)"},
        "minecraft:emitter_shape_sphere": {"radius": f"0.5 * {SIZE}", "direction": "outwards"},
        "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(1.0, 1.6)"},
        "minecraft:particle_initial_speed": "math.random(0.5, 1.5)",
        "minecraft:particle_motion_dynamic": {"linear_acceleration": [0, 1.2, 0], "linear_drag_coefficient": 1},
        **bill([f"(0.5 + {AGE} * 1.4) * {SIZE}"] * 2, 32, 32), **grad(SMOKE)})
    effect("wind", "streak", "particles_blend", {
        "minecraft:emitter_rate_instant": {"num_particles": f"math.clamp(10 * {SIZE}, 4, 30)"},
        "minecraft:emitter_shape_sphere": {"radius": f"0.7 * {SIZE}",
                                           "direction": ["variable.dx + math.random(-0.3, 0.3)", "variable.dy + math.random(-0.3, 0.3)",
                                                         "variable.dz + math.random(-0.3, 0.3)"]},
        "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(0.2, 0.35)"},
        "minecraft:particle_initial_speed": "math.random(10, 18)",
        "minecraft:particle_motion_dynamic": {"linear_drag_coefficient": 2},
        **bill([f"(0.8 + v.particle_random_3 * 0.8) * {SIZE}", f"0.12 * {SIZE}"], 32, 32, "lookat_direction",
               {"direction": {"mode": "derive_from_velocity"}}), **grad(WIND)})
    effect("swirl", "streak", "particles_blend", {
        "minecraft:emitter_rate_instant": {"num_particles": "math.clamp(variable.radius * 6, 12, 48)"},
        "minecraft:emitter_shape_point": {},
        "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(0.5, 0.8)"},
        "minecraft:particle_initial_speed": 0,
        "minecraft:particle_motion_parametric": {"relative_position": [
            f"math.cos(v.particle_random_1 * 360 + v.particle_age * 600) * variable.radius * (0.25 + 0.75 * (v.particle_random_2 + {AGE} * 0.3))",
            f"(v.particle_random_2 + {AGE} * 0.35) * variable.height",
            f"math.sin(v.particle_random_1 * 360 + v.particle_age * 600) * variable.radius * (0.25 + 0.75 * (v.particle_random_2 + {AGE} * 0.3))"]},
        **bill(["0.8 + v.particle_random_3 * 0.8", "0.14"], 32, 32, "lookat_direction",
               {"direction": {"mode": "custom", "custom_direction": [
                   "-math.sin(v.particle_random_1 * 360 + v.particle_age * 600)", "0.15",
                   "math.cos(v.particle_random_1 * 360 + v.particle_age * 600)"]}}), **grad(WIND)})
    effect("debris", "shard", "particles_alpha", {
        "minecraft:emitter_rate_instant": {"num_particles": "math.clamp(variable.radius * 2, 6, 20)"},
        "minecraft:emitter_shape_point": {},
        "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(0.6, 1.0)"},
        "minecraft:particle_initial_speed": 0,
        "minecraft:particle_motion_parametric": {"relative_position": [
            "math.cos(v.particle_random_3 * 360 + v.particle_age * 420) * variable.radius * (0.4 + v.particle_random_2 * 0.7)",
            f"{AGE} * variable.height",
            "math.sin(v.particle_random_3 * 360 + v.particle_age * 420) * variable.radius * (0.4 + v.particle_random_2 * 0.7)"]},
        "minecraft:particle_initial_spin": {"rotation": "math.random(0, 360)", "rotation_rate": 400},
        **bill(["0.18", "0.18"], 16, 16), "minecraft:particle_appearance_tinting": {"color": [0.42, 0.36, 0.28, f"1 - {AGE}"]}})
    effect("storm", "puff", "particles_blend", {
        "minecraft:emitter_rate_instant": {"num_particles": "math.clamp(variable.radius * 12, 14, 40)"},
        "minecraft:emitter_shape_point": {},
        "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(0.8, 1.3)"},
        "minecraft:particle_initial_speed": 0,
        "minecraft:particle_motion_parametric": {"relative_position": [
            f"math.cos(v.particle_random_1 * 360 + v.particle_age * 320) * variable.radius * (0.55 + 0.6 * {AGE})",
            f"(v.particle_random_2 * 0.5 + {AGE}) * variable.height",
            f"math.sin(v.particle_random_1 * 360 + v.particle_age * 320) * variable.radius * (0.55 + 0.6 * {AGE})"]},
        "minecraft:particle_initial_spin": {"rotation": "math.random(0, 360)", "rotation_rate": "math.random(-120, 120)"},
        **bill([f"(0.5 + {AGE} * 0.9) * (0.5 + variable.radius * 0.4)"] * 2, 32, 32), **grad(STORM)})
    effect("cloud", "puff", "particles_blend", {
        "minecraft:emitter_rate_instant": {"num_particles": f"math.clamp(12 * {SIZE}, 6, 30)"},
        "minecraft:emitter_shape_disc": {"radius": f"0.8 * {SIZE}", "plane_normal": "y", "direction": "outwards"},
        "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(0.7, 1.2)"},
        "minecraft:particle_initial_speed": "math.random(0.6, 1.8)",
        "minecraft:particle_motion_dynamic": {"linear_acceleration": [0, -0.6, 0], "linear_drag_coefficient": 1.5},
        "minecraft:particle_initial_spin": {"rotation": "math.random(0, 360)"},
        **bill([f"(0.6 + {AGE} * 0.9) * {SIZE}"] * 2, 32, 32), **grad(CLOUD)})
    effect("ember", "ember", "particles_add", {
        "minecraft:emitter_rate_instant": {"num_particles": f"math.clamp(8 * {SIZE}, 4, 20)"},
        "minecraft:emitter_shape_sphere": {"radius": f"0.6 * {SIZE}"},
        "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(0.6, 1.1)"},
        "minecraft:particle_initial_speed": "math.random(0.2, 0.8)",
        "minecraft:particle_motion_dynamic": {"linear_acceleration": [0, 1.6, 0]},
        **bill(["0.08", "0.08"], 8, 8), **grad(FIRE)})
    effect("bolt", "bolt", "particles_add", {
        "minecraft:emitter_rate_instant": {"num_particles": 1},
        "minecraft:emitter_shape_point": {},
        "minecraft:particle_lifetime_expression": {"max_lifetime": 0.3},
        "minecraft:particle_initial_speed": 0,
        "minecraft:particle_motion_dynamic": {},
        **bill([f"1.4 * {SIZE}", f"5.5 * {SIZE}"], 32, 128, "lookat_y"),
        "minecraft:particle_appearance_tinting": {"color": [0.85, 0.95, 1.0, f"(1 - {AGE}) * (math.random(0, 1) > 0.25 ? 1 : 0.3)"]}})
    effect("spark", "spark", "particles_add", {
        "minecraft:emitter_rate_instant": {"num_particles": f"math.clamp(14 * {SIZE}, 6, 36)"},
        "minecraft:emitter_shape_sphere": {"radius": 0.3, "direction": "outwards"},
        "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(0.2, 0.45)"},
        "minecraft:particle_initial_speed": f"math.random(5, 11) * {SIZE}",
        "minecraft:particle_motion_dynamic": {"linear_drag_coefficient": 3},
        **bill(["0.07", f"0.5 * {SIZE}"], 16, 16, "lookat_direction", {"direction": {"mode": "derive_from_velocity"}}),
        **grad(ELEC)})
    effect("ring", "ring", "particles_add", {
        "minecraft:emitter_rate_instant": {"num_particles": 1},
        "minecraft:emitter_shape_point": {},
        "minecraft:particle_lifetime_expression": {"max_lifetime": 0.5},
        "minecraft:particle_initial_speed": 0,
        "minecraft:particle_motion_dynamic": {},
        **bill([f"(0.6 + {AGE} * 4.5) * {SIZE}"] * 2, 64, 64, "emitter_transform_xz"),
        "minecraft:particle_appearance_tinting": {"color": [0.75, 0.9, 1.0, f"1 - {AGE}"]}})
    effect("scales", "shard", "particles_alpha", {
        "minecraft:emitter_rate_instant": {"num_particles": f"math.clamp(24 * {SIZE}, 10, 60)"},
        "minecraft:emitter_shape_sphere": {"radius": f"0.8 * {SIZE}", "direction": "outwards"},
        "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(0.7, 1.3)"},
        "minecraft:particle_initial_speed": f"math.random(2, 6) * {SIZE}",
        "minecraft:particle_motion_dynamic": {"linear_acceleration": [0, -9, 0], "linear_drag_coefficient": 1.2},
        "minecraft:particle_initial_spin": {"rotation": "math.random(0, 360)", "rotation_rate": "math.random(-400, 400)"},
        **bill(["0.16", "0.16"], 16, 16), **grad(AZURE)})
    effect("aura", "orb", "particles_add", {
        "minecraft:emitter_rate_instant": {"num_particles": 6},
        "minecraft:emitter_shape_disc": {"radius": 0.55, "plane_normal": "y", "surface_only": True},
        "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(0.5, 0.9)"},
        "minecraft:particle_initial_speed": 0,
        "minecraft:particle_motion_dynamic": {"linear_acceleration": [0, 2.2, 0]},
        **bill(["0.12 + v.particle_random_1 * 0.1"] * 2, 32, 32), **grad(AZURE)})


def hito_particles():
    flash = {"minecraft:emitter_rate_instant": {"num_particles": 1}, "minecraft:emitter_shape_point": {},
             "minecraft:particle_initial_speed": 0, "minecraft:particle_motion_dynamic": {}}
    effect("cross", "cross", "particles_add", {
        **flash, "minecraft:particle_lifetime_expression": {"max_lifetime": 0.35},
        **bill([f"(0.8 + {AGE} * 1.4) * {SIZE}"] * 2, 32, 32), **grad(PINK)})
    effect("blossom", "blossom", "particles_alpha", {
        "minecraft:emitter_rate_instant": {"num_particles": f"math.clamp(6 * {SIZE}, 3, 16)"},
        "minecraft:emitter_shape_sphere": {"radius": f"0.5 * {SIZE}", "direction": "outwards"},
        "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(0.8, 1.3)"},
        "minecraft:particle_initial_speed": "math.random(0.4, 1.4)",
        "minecraft:particle_motion_dynamic": {"linear_acceleration": [0, -0.8, 0], "linear_drag_coefficient": 1.5},
        "minecraft:particle_initial_spin": {"rotation": "math.random(0, 360)", "rotation_rate": "math.random(-60, 60)"},
        **bill([f"(0.25 + v.particle_random_1 * 0.2) * {SIZE}"] * 2, 32, 32), **grad(BLOSSOM)})
    effect("fur", "puff", "particles_alpha", {
        "minecraft:emitter_rate_instant": {"num_particles": f"math.clamp(16 * {SIZE}, 8, 40)"},
        "minecraft:emitter_shape_sphere": {"radius": f"0.6 * {SIZE}", "direction": "outwards"},
        "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(0.6, 1.1)"},
        "minecraft:particle_initial_speed": f"math.random(2, 5) * {SIZE}",
        "minecraft:particle_motion_dynamic": {"linear_acceleration": [0, -4, 0], "linear_drag_coefficient": 2.5},
        "minecraft:particle_initial_spin": {"rotation": "math.random(0, 360)", "rotation_rate": "math.random(-200, 200)"},
        **bill([f"(0.18 + v.particle_random_1 * 0.14) * {SIZE}"] * 2, 32, 32), **grad(FURC)})
    effect("dust", "puff", "particles_alpha", {
        "minecraft:emitter_rate_instant": {"num_particles": f"math.clamp(18 * {SIZE}, 8, 40)"},
        "minecraft:emitter_shape_disc": {"radius": f"0.5 * {SIZE}", "plane_normal": "y", "direction": "outwards"},
        "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(0.7, 1.2)"},
        "minecraft:particle_initial_speed": f"math.random(3, 7) * {SIZE}",
        "minecraft:particle_motion_dynamic": {"linear_acceleration": [0, 1.0, 0], "linear_drag_coefficient": 3},
        "minecraft:particle_initial_spin": {"rotation": "math.random(0, 360)"},
        **bill([f"(0.5 + {AGE} * 1.2) * {SIZE}"] * 2, 32, 32), **grad(DUST)})
    effect("shock", "streak", "particles_blend", {
        "minecraft:emitter_rate_instant": {"num_particles": f"math.clamp(16 * {SIZE}, 8, 40)"},
        "minecraft:emitter_shape_point": {"direction": ["variable.dx + math.random(-0.3, 0.3)",
                                                        "variable.dy + math.random(-0.3, 0.3)",
                                                        "variable.dz + math.random(-0.3, 0.3)"]},
        "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(0.25, 0.4)"},
        "minecraft:particle_initial_speed": f"math.random(16, 26) * math.sqrt({SIZE})",
        "minecraft:particle_motion_dynamic": {"linear_drag_coefficient": 3},
        **bill([f"(0.8 + v.particle_random_1 * 0.8) * {SIZE}", f"0.16 * {SIZE}"], 32, 32, "lookat_direction",
               {"direction": {"mode": "derive_from_velocity"}}), **grad(AIR)})
    effect("scope", "reticle", "particles_add", {
        **flash, "minecraft:particle_lifetime_expression": {"max_lifetime": 0.55},
        "minecraft:particle_initial_spin": {"rotation": 0, "rotation_rate": 120},
        **bill([f"(1.4 - {AGE} * 0.5) * {SIZE}"] * 2, 32, 32), **grad(SCOPE)})
    effect("pulse", "orb", "particles_add", {
        "minecraft:emitter_rate_instant": {"num_particles": 10},
        "minecraft:emitter_shape_disc": {"radius": f"0.7 * {SIZE}", "plane_normal": "y", "surface_only": True},
        "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(0.6, 1.0)"},
        "minecraft:particle_initial_speed": 0,
        "minecraft:particle_motion_dynamic": {"linear_acceleration": [0, 3.0, 0]},
        **bill([f"(0.14 + v.particle_random_1 * 0.12) * {SIZE}"] * 2, 32, 32), **grad(GOLD)})


STEAMC = {"0.0": "#00FFFFFF", "0.15": "#E0F4F4F8", "0.6": "#A0E4E4EC", "1.0": "#00D0D0DC"}
POW = {"0.0": "#FFFFFFFF", "0.7": "#FFFFFFFF", "1.0": "#00FFFFFF"}


def pow_texture():
    n = 64
    img = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for r0, r1, col in ((31, 17, (14, 10, 12, 255)), (27, 14, (255, 255, 255, 255)), (12, 7, (255, 222, 90, 255))):
        pts = []
        for i in range(20):
            a = math.radians(i * 18 - 90)
            r = r0 if i % 2 == 0 else r1
            pts.append((n / 2 + math.cos(a) * r, n / 2 + math.sin(a) * r))
        d.polygon(pts, fill=col)
    save(img, TEX / "pow.png")


def nika_particles():
    effect("steam", "puff", "particles_alpha", {
        "minecraft:emitter_rate_instant": {"num_particles": f"math.clamp(8 * {SIZE}, 4, 24)"},
        "minecraft:emitter_shape_sphere": {"radius": f"0.45 * {SIZE}", "direction": "outwards"},
        "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(0.8, 1.4)"},
        "minecraft:particle_initial_speed": "math.random(0.2, 0.8)",
        "minecraft:particle_motion_dynamic": {"linear_acceleration": [0, 1.6, 0], "linear_drag_coefficient": 1.2},
        "minecraft:particle_initial_spin": {"rotation": "math.random(0, 360)", "rotation_rate": "math.random(-40, 40)"},
        **bill([f"(0.3 + {AGE} * 0.9) * {SIZE}"] * 2, 32, 32), **grad(STEAMC)})
    effect("pow", "pow", "particles_alpha", {
        "minecraft:emitter_rate_instant": {"num_particles": 1}, "minecraft:emitter_shape_point": {},
        "minecraft:particle_initial_speed": 0, "minecraft:particle_motion_dynamic": {},
        "minecraft:particle_lifetime_expression": {"max_lifetime": 0.3},
        "minecraft:particle_initial_spin": {"rotation": "math.random(-25, 25)"},
        **bill([f"(0.9 + math.min(1, {AGE} * 4) * 0.6) * {SIZE}"] * 2, 64, 64), **grad(POW)})


WISP = {"0.0": "#00FFFFFF", "0.12": "#F0FFFFFF", "0.7": "#B0F2F4FA", "1.0": "#00E6EAF4"}
TWINKLE = {"0.0": "#00FFFFFF", "0.3": "#FFFFF6D8", "1.0": "#00FFE090"}
MOONC = (246, 240, 214)


def moon_texture():
    n = 64
    img = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    px = img.load()
    craters = [(-0.32, -0.18, 0.2), (0.25, 0.22, 0.16), (0.12, -0.4, 0.1), (-0.15, 0.42, 0.12), (0.42, -0.1, 0.08)]
    for x in range(n):
        for y in range(n):
            u, v = (x + 0.5) / n * 2 - 1, (y + 0.5) / n * 2 - 1
            r = math.hypot(u, v)
            if r <= 0.8:
                k = 1.0 - 0.1 * NOISE[x % 32][y % 32]
                for cx, cy, cr in craters:
                    d = math.hypot(u - cx, v - cy) / cr
                    if d < 1:
                        k -= 0.12 * (1 - d * d)
                k *= 1 - 0.18 * max(0.0, r - 0.55) / 0.25
                px[x, y] = tuple(int(c * k) for c in MOONC) + (255,)
            elif r < 1:
                a = (1 - (r - 0.8) / 0.2) ** 2 * 0.55
                px[x, y] = MOONC + (int(a * 255),)
    save(img, TEX / "moon.png")


def awakening_particles():
    effect("wisp", "puff", "particles_blend", {
        "minecraft:emitter_rate_steady": {"spawn_rate": 16, "max_particles": 60},
        "minecraft:emitter_lifetime_once": {"active_time": "variable.time > 0 ? variable.time : 3"},
        "minecraft:emitter_shape_point": {},
        "minecraft:particle_lifetime_expression": {"max_lifetime": 2.6},
        "minecraft:particle_initial_speed": 0,
        "minecraft:particle_motion_parametric": {"relative_position": [
            "math.sin(v.particle_age * 150 + v.emitter_random_1 * 360) * (0.12 + v.particle_age * 0.22)",
            "v.particle_age * (1.0 + v.emitter_random_2 * 0.5)",
            "math.cos(v.particle_age * 115 + v.emitter_random_3 * 360) * (0.1 + v.particle_age * 0.18)"]},
        **bill([f"(0.24 - {AGE} * 0.12) * {SIZE}"] * 2, 32, 32), **grad(WISP)})
    effect("haki", "bolt", "particles_blend", {
        "minecraft:emitter_rate_instant": {"num_particles": "variable.count > 0 ? variable.count : 4"},
        "minecraft:emitter_shape_sphere": {"radius": f"1.1 * {SIZE}"},
        "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(0.12, 0.24)"},
        "minecraft:particle_initial_speed": 0,
        "minecraft:particle_motion_dynamic": {},
        "minecraft:particle_initial_spin": {"rotation": "math.random(0, 360)"},
        **bill([f"(0.35 + v.particle_random_1 * 0.3) * {SIZE}", f"(1.5 + v.particle_random_2 * 1.2) * {SIZE}"], 32, 128),
        "minecraft:particle_appearance_tinting": {"color": [
            "variable.gold > 0 ? 1.0 : 0.92", "variable.gold > 0 ? 0.8 : 0.08", "variable.gold > 0 ? 0.22 : 0.1",
            "math.random(0, 1) > 0.3 ? 1 : 0.4"]}})
    effect("moon", "moon", "particles_alpha", {
        "minecraft:emitter_rate_instant": {"num_particles": 1},
        "minecraft:emitter_shape_point": {},
        "minecraft:particle_lifetime_expression": {"max_lifetime": "variable.time > 0 ? variable.time : 10"},
        "minecraft:particle_initial_speed": 0,
        "minecraft:particle_motion_dynamic": {},
        **bill([SIZE] * 2, 64, 64),
        "minecraft:particle_appearance_tinting": {"color": [1, 1, 1, "math.clamp(v.particle_age * 2, 0, 1) * "
                                                            "math.clamp((v.particle_lifetime - v.particle_age) * 2, 0, 1)"]}})
    effect("twinkle", "spark", "particles_add", {
        "minecraft:emitter_rate_instant": {"num_particles": f"math.clamp(10 * {SIZE}, 4, 24)"},
        "minecraft:emitter_shape_sphere": {"radius": f"0.9 * {SIZE}"},
        "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(0.4, 0.8)"},
        "minecraft:particle_initial_speed": 0,
        "minecraft:particle_motion_dynamic": {"linear_acceleration": [0, 0.3, 0]},
        "minecraft:particle_initial_spin": {"rotation": "math.random(0, 90)", "rotation_rate": 90},
        **bill([f"0.16 * math.sin({AGE} * 180)"] * 2, 16, 16), **grad(TWINKLE)})


HALOC = {"0.0": "#FFFFFCE0", "0.35": "#FFFFDA60", "1.0": "#00FF9A20"}


def daibutsu_particles():
    effect("goldring", "ring", "particles_add", {
        "minecraft:emitter_rate_instant": {"num_particles": 2},
        "minecraft:emitter_shape_point": {},
        "minecraft:particle_lifetime_expression": {"max_lifetime": "0.55 + v.particle_random_1 * 0.2"},
        "minecraft:particle_initial_speed": 0,
        "minecraft:particle_motion_dynamic": {},
        **bill([f"(0.8 + {AGE} * (5.5 + v.particle_random_1 * 2)) * {SIZE}"] * 2, 64, 64, "emitter_transform_xz"),
        **grad(HALOC)})
    effect("goldshock", "streak", "particles_add", {
        "minecraft:emitter_rate_instant": {"num_particles": f"math.clamp(16 * {SIZE}, 8, 40)"},
        "minecraft:emitter_shape_point": {"direction": ["variable.dx + math.random(-0.35, 0.35)",
                                                        "variable.dy + math.random(-0.35, 0.35)",
                                                        "variable.dz + math.random(-0.35, 0.35)"]},
        "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(0.3, 0.45)"},
        "minecraft:particle_initial_speed": f"math.random(16, 26) * math.sqrt({SIZE})",
        "minecraft:particle_motion_dynamic": {"linear_drag_coefficient": 3},
        **bill([f"(0.9 + v.particle_random_1 * 0.9) * {SIZE}", f"0.18 * {SIZE}"], 32, 32, "lookat_direction",
               {"direction": {"mode": "derive_from_velocity"}}), **grad(HALOC)})


LIGHT = {"0.0": "#FFFFFFFF", "0.3": "#FFFFF4B0", "0.7": "#C0FFD040", "1.0": "#00FFA010"}
SHINE = {"0.0": "#FFFFFFFF", "0.45": "#E0FFF8D0", "1.0": "#00FFE080"}
PEARL = {"0.0": "#FFFFFFFF", "0.85": "#FFFFF0A0", "1.0": "#00FFD040"}


def pika_particles():
    effect("lightbeam", "orb", "particles_add", {
        "minecraft:emitter_rate_instant": {"num_particles": "math.clamp(variable.len * 2.2, 6, 70)"},
        "minecraft:emitter_shape_point": {"offset": ["variable.dx * math.random(0, variable.len)",
                                                     "variable.dy * math.random(0, variable.len)",
                                                     "variable.dz * math.random(0, variable.len)"],
                                          "direction": ["math.random(-1, 1)", "math.random(-1, 1)", "math.random(-1, 1)"]},
        "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(0.2, 0.4)"},
        "minecraft:particle_initial_speed": "math.random(0.2, 1.2)",
        "minecraft:particle_motion_dynamic": {"linear_drag_coefficient": 2},
        **bill([f"(0.35 - {AGE} * 0.25) * {SIZE}"] * 2, 32, 32), **grad(LIGHT)})
    effect("lightburst", "spark", "particles_add", {
        "minecraft:emitter_rate_instant": {"num_particles": f"math.clamp(18 * {SIZE}, 10, 48)"},
        "minecraft:emitter_shape_sphere": {"radius": f"0.3 * {SIZE}", "direction": "outwards"},
        "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(0.3, 0.55)"},
        "minecraft:particle_initial_speed": f"math.random(6, 12) * math.sqrt({SIZE})",
        "minecraft:particle_motion_dynamic": {"linear_drag_coefficient": 4},
        "minecraft:particle_initial_spin": {"rotation": "math.random(0, 360)", "rotation_rate": "math.random(-200, 200)"},
        **bill([f"(0.5 - {AGE} * 0.3) * {SIZE}"] * 2, 32, 32), **grad(LIGHT)})
    effect("lightflash", "orb", "particles_add", {
        "minecraft:emitter_rate_instant": {"num_particles": 1},
        "minecraft:emitter_shape_point": {},
        "minecraft:particle_lifetime_expression": {"max_lifetime": 0.35},
        "minecraft:particle_initial_speed": 0,
        "minecraft:particle_motion_dynamic": {},
        **bill([f"(1.0 + {AGE} * 5.0) * {SIZE}"] * 2, 32, 32), **grad(SHINE)})
    effect("lightglint", "spark", "particles_add", {
        "minecraft:emitter_rate_instant": {"num_particles": f"math.clamp(5 * {SIZE}, 3, 14)"},
        "minecraft:emitter_shape_box": {"half_dimensions": [f"0.45 * {SIZE}", f"0.95 * {SIZE}", f"0.45 * {SIZE}"],
                                        "direction": ["0", "1", "0"]},
        "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(0.35, 0.7)"},
        "minecraft:particle_initial_speed": "math.random(0.2, 0.8)",
        "minecraft:particle_motion_dynamic": {},
        "minecraft:particle_initial_spin": {"rotation": "math.random(0, 360)", "rotation_rate": "math.random(-120, 120)"},
        **bill([f"(0.12 + v.particle_random_1 * 0.12) * (1 - {AGE}) * {SIZE}"] * 2, 32, 32), **grad(LIGHT)})
    effect("lighttrail", "streak", "particles_add", {
        "minecraft:emitter_rate_instant": {"num_particles": "math.clamp(variable.len * 1.5, 6, 40)"},
        "minecraft:emitter_shape_point": {"offset": ["variable.dx * math.random(0, variable.len) + math.random(-0.3, 0.3)",
                                                     "variable.dy * math.random(0, variable.len) + math.random(0.2, 1.6)",
                                                     "variable.dz * math.random(0, variable.len) + math.random(-0.3, 0.3)"],
                                          "direction": ["variable.dx", "variable.dy", "variable.dz"]},
        "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(0.2, 0.4)"},
        "minecraft:particle_initial_speed": "math.random(1, 3)",
        "minecraft:particle_motion_dynamic": {"linear_drag_coefficient": 1},
        **bill(["1.2 + v.particle_random_1 * 1.2", "0.14"], 32, 32, "lookat_direction",
               {"direction": {"mode": "derive_from_velocity"}}), **grad(LIGHT)})
    effect("lightpearl", "orb", "particles_add", {
        "minecraft:emitter_rate_instant": {"num_particles": 1},
        "minecraft:emitter_shape_point": {"direction": ["variable.dx", "variable.dy", "variable.dz"]},
        "minecraft:particle_lifetime_expression": {"max_lifetime": "variable.life"},
        "minecraft:particle_initial_speed": "variable.speed",
        "minecraft:particle_motion_dynamic": {},
        **bill([f"0.45 * {SIZE}"] * 2, 32, 32), **grad(PEARL)})


FOAM = {"0.0": "#00FFFFFF", "0.1": "#E0FFFFFF", "0.5": "#98F2FBFF", "1.0": "#00E2F5FF"}
SPRAY = {"0.0": "#F0FFFFFF", "0.6": "#D0DDF3FF", "1.0": "#00BFE4FF"}


def foam_texture():
    cells = [(rnd.uniform(-1.1, 1.1), rnd.uniform(-1.1, 1.1)) for _ in range(64)]

    def noise(x, y, k):
        u, v = (x + 1) * k, (y + 1) * k
        i, j = int(u), int(v)
        fu, fv = u - i, v - j
        at = lambda a, b: NOISE[a % 32][b % 32]
        return (at(i, j) * (1 - fu) + at(i + 1, j) * fu) * (1 - fv) + (at(i, j + 1) * (1 - fu) + at(i + 1, j + 1) * fu) * fv

    def foam(x, y):
        near = sorted(math.hypot(x - a, y - b) for a, b in cells)
        lace = 1.15 - (near[1] - near[0]) * 9
        body = (noise(x, y, 2.6) * 0.65 + noise(x, y, 6.5) * 0.35 - 0.4) * 5
        edge = 1 - math.hypot(x, y) - 0.34 * noise(x + 0.3, y - 0.2, 3.1)
        return max(0.0, min(1.0, max(lace, body * 0.9))) * max(0.0, min(1.0, edge * 3.2))
    tex("foam", 64, 64, foam)


def ship_particles():
    foam_texture()
    effect("wake", "foam", "particles_blend", {
        "minecraft:emitter_rate_instant": {"num_particles": 2},
        "minecraft:emitter_shape_point": {"offset": [f"math.random(-0.35, 0.35) * {SIZE}", "math.random(0, 0.03)",
                                                     f"math.random(-0.35, 0.35) * {SIZE}"],
                                          "direction": ["variable.dx + math.random(-0.2, 0.2)", 0, "variable.dz + math.random(-0.2, 0.2)"]},
        "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(1.7, 2.6)"},
        "minecraft:particle_initial_speed": f"math.random(0.35, 0.75) * {SIZE}",
        "minecraft:particle_motion_dynamic": {"linear_drag_coefficient": 0.5},
        "minecraft:particle_initial_spin": {"rotation": "math.random(0, 360)", "rotation_rate": "math.random(-12, 12)"},
        "minecraft:particle_appearance_lighting": {},
        **bill([f"(0.42 + {AGE} * 0.75) * {SIZE}"] * 2, 64, 64, "emitter_transform_xz"), **grad(FOAM)})
    effect("spray", "ember", "particles_blend", {
        "minecraft:emitter_rate_instant": {"num_particles": f"math.clamp(9 * {SIZE}, 3, 22)"},
        "minecraft:emitter_shape_sphere": {"radius": f"0.16 * {SIZE}",
                                           "direction": ["variable.dx + math.random(-0.14, 0.14)", "variable.dy + math.random(-0.12, 0.2)",
                                                         "variable.dz + math.random(-0.14, 0.14)"]},
        "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(0.35, 0.7)"},
        "minecraft:particle_initial_speed": "variable.speed * math.random(0.75, 1.15)",
        "minecraft:particle_motion_dynamic": {"linear_acceleration": [0, -9, 0], "linear_drag_coefficient": 0.6},
        "minecraft:particle_appearance_lighting": {},
        **bill([f"0.05 + v.particle_random_1 * 0.075"] * 2, 8, 8), **grad(SPRAY)})


def main():
    textures()
    pow_texture()
    particles()
    hito_particles()
    nika_particles()
    moon_texture()
    awakening_particles()
    daibutsu_particles()
    pika_particles()
    ship_particles()
    print("particles written")


if __name__ == "__main__":
    main()
