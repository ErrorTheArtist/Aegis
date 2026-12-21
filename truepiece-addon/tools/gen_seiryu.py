#!/usr/bin/env python3
import math
import random

from PIL import Image, ImageDraw

from tp_kit import (BP, RP, ENTITY_FORMAT, Atlas, Geo, mix, paint_fur, paint_horn, paint_plates, paint_scales,
                    paint_solid, save, shade, wjson)

AZURE = (52, 128, 198)
AZURE_LIGHT = (132, 204, 242)
AZURE_DARK = (26, 70, 124)
BACK = (44, 110, 176)
BELLY = (238, 214, 150)
BELLY_LINE = (196, 166, 102)
MANE = (244, 240, 226)
MANE_LIGHT = (255, 253, 246)
MANE_DARK = (206, 196, 176)
HORN = (206, 160, 82)
HORN_TIP = (246, 226, 168)
HORN_RING = (150, 106, 50)
CLAW = (232, 228, 212)
TEETH = (250, 250, 244)
MOUTH = (118, 30, 42)
TONGUE = (196, 72, 92)
DARK = (18, 44, 84)
FIN = (104, 182, 232)

ZO = 19
HY = 30

SEGMENTS = [
    (24, 26, 24), (26, 30, 28), (28, 34, 30), (28, 34, 30), (28, 33, 29), (28, 32, 28), (28, 30, 27),
    (28, 29, 26), (28, 26, 24), (26, 22, 21), (26, 18, 17), (24, 14, 13), (22, 10, 10), (20, 7, 7),
]
BASE_X = [-14, -6, 6, 6, 5, 3, 0, 0, 0, 0, 2, 3, 4, 5]
LEGS = {0: (2, -1), 1: (2, 1), 2: (7, -1), 3: (7, 1)}
WHISKER_SEGS = 5


def whisker_rot(k, sx):
    return (-6 if k == 0 else -4, sx * (24 if k == 0 else 5), 0)


def amp_x(i):
    return 2.0 + i * 0.35


def amp_y(i):
    return 2.5 + i * 0.45


def bend_k(i):
    return 0.35 + i * 0.02


def paint_eye(tile, rnd):
    px = tile.load()
    n = tile.size[0]
    for x in range(n):
        for y in range(n):
            px[x, y] = MOUTH + (255,)
    w, h = 16, 10
    for x in range(w):
        for y in range(h):
            u = (x + 0.5) / w * 2 - 1
            v = (y + 0.5) / h * 2 - 1
            r = u * u + (v / (1 - 0.35 * u * u)) ** 2 if abs(u) < 1 else 9
            if r > 1:
                px[x, y] = shade(AZURE_DARK, 0.8) + (255,)
                continue
            c = mix((255, 226, 92), (236, 128, 26), (v + 1) / 2)
            if r > 0.72:
                c = (150, 28, 30)
            if abs(u - 0.05) < 0.16 and abs(v) < 0.85:
                c = (12, 8, 10)
            if -0.55 < u < -0.3 and -0.6 < v < -0.25:
                c = (255, 250, 220)
            px[x, y] = c + (255,)


def dragon_atlas():
    a = Atlas(256, 64, 4101)
    a.swatch("scales", paint_scales(AZURE, AZURE_LIGHT, AZURE_DARK, 8))
    a.swatch("back", paint_scales(BACK, AZURE, shade(AZURE_DARK, 0.85), 8))
    a.swatch("belly", paint_plates(BELLY, BELLY_LINE, 6))
    a.swatch("mane", paint_fur(MANE, MANE_LIGHT, MANE_DARK))
    a.swatch("horn", paint_horn(HORN, HORN_TIP, HORN_RING))
    a.swatch("claw", paint_horn(CLAW, (250, 250, 242), (190, 186, 172)))
    a.swatch("teeth", paint_solid(TEETH, 0.03))
    a.swatch("mouth", paint_solid(MOUTH, 0.08))
    a.swatch("eye", paint_eye)
    a.swatch("dark", paint_solid(DARK, 0.06))
    a.swatch("fin", paint_scales(FIN, AZURE_LIGHT, AZURE, 6))
    a.swatch("tongue", paint_solid(TONGUE, 0.07))
    a.swatch("brow", paint_scales(shade(AZURE, 0.8), AZURE, AZURE_DARK, 6))
    return a


def Z(z):
    return z + ZO


def body_box(g, bone, origin, size, top="back", bottom="belly", sides="scales", front=None, back=None):
    faces = {"up": top, "down": bottom, "east": sides, "west": sides, "north": front or sides, "south": back or sides}
    return g.box(bone, origin, size, sides, faces)


def build_dragon():
    a = dragon_atlas()
    g = Geo("geometry.truepiece.seiryu", a, bounds=(56, 24), offset=(0, 2, 0))
    g.bone("root", None, (0, HY, 0))
    g.bone("head", "root", (0, HY, 0))
    body_box(g, "head", (-19, 15, Z(-21)), (38, 31, 36), top="back", bottom="belly")
    g.box("head", (-13, 20, Z(-49)), (26, 17, 29), "scales", {"up": "back", "down": "mouth", "south": None})
    g.box("head", (-8, 37, Z(-45)), (16, 3, 25), "brow", {"south": None, "down": None})
    g.box("head", (-14, 22, Z(-53)), (28, 14, 4), "scales", {"north": "fin", "south": None, "down": "mouth"})
    for sx in (-1, 1):
        nx = -9 if sx < 0 else 5
        g.box("head", (nx, 31, Z(-53.3)), (4, 2.5, 0.3), "dark", only=("north",))
        bx = 15 if sx > 0 else -21
        g.box("head", (bx, 37, Z(-22)), (6, 3.5, 13), "brow")
        ex = 19 if sx > 0 else -19.5
        g.box("head", (ex, 30, Z(-19)), (0.5, 7, 10), None,
              {"east" if sx > 0 else "west": a.fixed("eye", 0, 0, 16, 10)}, only=("east" if sx > 0 else "west",))
        fx = 19 if sx > 0 else -21
        g.box("head", (fx, 32, Z(-5)), (2, 12, 16), "fin")
        cx = 19 if sx > 0 else -24
        g.box("head", (cx, 16, Z(-10)), (5, 16, 18), "mane")
        for k in range(5):
            g.box("head", (sx * 10.5 - 1, 17, Z(-46 + k * 6)), (2, 3.5, 2), "teeth", {"up": None})
        g.box("head", (sx * 8.5 - 1.3, 14, Z(-48)), (2.6, 6.5, 2.6), "teeth", {"up": None})
    g.box("head", (-17, 25, Z(11)), (34, 23, 14), "mane", {"north": None})
    g.box("head", (-11, 45, Z(-3)), (22, 6, 17), "mane", {"down": None})
    for sx in (-1, 1):
        build_horn(g, sx)
        build_whisker(g, sx)
    g.bone("jaw", "head", (0, 20, Z(-12)))
    g.box("jaw", (-11, 12, Z(-46)), (22, 8, 34), "scales", {"up": "mouth", "down": "belly", "south": None})
    g.box("jaw", (-6, 19.6, Z(-42)), (12, 0.8, 24), "tongue", only=("up",))
    for sx in (-1, 1):
        for k in range(5):
            g.box("jaw", (sx * 9 - 1, 20, Z(-44 + k * 6)), (2, 3, 2), "teeth", {"down": None})
        g.box("jaw", (sx * 7 - 1.2, 20, Z(-46)), (2.4, 5, 2.4), "teeth", {"down": None})
    g.box("jaw", (-7, 4, Z(-36)), (14, 9, 18), "mane", {"up": None})
    g.box("jaw", (-5, 0, Z(-31)), (10, 5, 10), "mane", {"up": None})
    parent, z0 = "root", Z(8)
    for i, (ln, w, h) in enumerate(SEGMENTS):
        name = f"b{i}"
        g.bone(name, parent, (0, HY, z0), (BASE_X[i], 0, 0))
        body_box(g, name, (-w / 2, HY - h / 2, z0 - 3), (w, h, ln + 3))
        if i <= 5:
            for t in range(3):
                tw = w * (0.34 - t * 0.04) * (1.15 if i == 0 else 1.0)
                th = (8 if i <= 1 else 6.5) - t * 1.2 - i * 0.4
                tl = ln * 0.36
                tz = z0 + t * ln * 0.31
                g.box(name, (-tw / 2, HY + h / 2 - 1.5, tz), (tw, th, tl), "mane", {"down": None})
            if i <= 1:
                for sx in (-1, 1):
                    mx = w / 2 - 1 if sx > 0 else -w / 2 - 4
                    g.box(name, (mx, HY - h * 0.1, z0 + 2), (5, h * 0.55, ln - 4), "mane")
        elif i < len(SEGMENTS) - 1:
            fh = max(2.5, 6.5 - (i - 6) * 0.5)
            g.box(name, (-1, HY + h / 2 - 1, z0 + ln * 0.2), (2, fh, ln * 0.55), "fin", {"down": None})
        else:
            g.box(name, (-8, HY - 7, z0 + ln - 4), (16, 14, 22), "mane")
            g.box(name, (-5, HY - 4.5, z0 + ln + 16), (10, 9, 10), "mane")
            g.box(name, (-0.8, HY + 6, z0 + ln - 2), (1.6, 8, 14), "fin")
        parent, z0 = name, z0 + ln
    zs = [Z(8)]
    for ln, _, _ in SEGMENTS:
        zs.append(zs[-1] + ln)
    for leg, (seg, side) in LEGS.items():
        ln, w, h = SEGMENTS[seg]
        build_leg(g, leg, f"b{seg}", side, w, h, zs[seg] + ln * 0.45)
    return g, a


def build_horn(g, sx):
    x, y, z = sx * 9.0, 43.0, float(Z(-6))
    thick = [6.4, 5.8, 5.1, 4.4, 3.7, 3.0, 2.4, 1.8]
    angles = [62, 54, 46, 38, 31, 25, 20, 16]
    seg = 7.0
    for k, (t, ang) in enumerate(zip(thick, angles)):
        rad = math.radians(ang)
        cy, cz = y + math.sin(rad) * seg / 2, z + math.cos(rad) * seg / 2
        cx = x + sx * 0.4
        g.box("head", (cx - t / 2, cy - t / 2, cz - seg / 2 - 0.6), (t, t, seg + 1.2), "horn",
              rotation=(ang, 0, 0), pivot=(cx, cy, cz))
        if k == 2:
            g.box("head", (cx - 1.3, cy, cz - 1.3), (2.6, 9, 2.6), "horn", rotation=(-18, 0, 0), pivot=(cx, cy, cz))
        x, y, z = x + sx * 0.8, y + math.sin(rad) * seg, z + math.cos(rad) * seg


def build_whisker(g, sx):
    parent = "head"
    px, py, pz = sx * 13.5, 26.0, float(Z(-44))
    for k in range(WHISKER_SEGS):
        name = f"whisker_{'l' if sx > 0 else 'r'}{k}"
        rot = whisker_rot(k, sx)
        g.bone(name, parent, (px, py, pz), rot)
        t = 1.7 - k * 0.22
        g.box(name, (px - t / 2, py - t / 2, pz), (t, t, 13), "mane")
        parent, pz = name, pz + 12.5


def build_leg(g, i, seg, side, w, h, z):
    px, py = side * (w / 2 - 3), HY - h / 2 + 4
    name = f"leg{i}"
    g.bone(name, seg, (px, py, z), (60, 0, side * -8))
    g.box(name, (px - 3.5, py - 13, z - 3.5), (7, 14, 7), "scales", {"down": None})
    g.bone(name + "k", name, (px, py - 11.5, z), (-55, 0, 0))
    g.box(name + "k", (px - 2.6, py - 22, z - 2.6), (5.2, 11, 5.2), "scales", {"up": None})
    g.box(name + "k", (px - 3.6, py - 25, z - 6), (7.2, 3.2, 8.6), "scales", {"down": "belly"})
    for c in range(3):
        g.box(name + "k", (px - 3.2 + c * 2.4, py - 25.6, z - 9.6), (1.4, 1.8, 4.2), "claw")


FREQ = {"wave": 1.0, "lat": 0.8, "head": 0.8, "leg": 1.3, "whisker": 1.6, "sway": 1.1, "jaw": 0.9, "roll": 0.5}


def dragon_bone_rotations():
    out = {"root": ["v.pitch", "0", f"math.sin(v.ph * {FREQ['roll']}) * 2 - v.bend * 0.4"],
           "head": [f"math.sin(v.ph + 40) * 2 - v.pitch * 0.25", f"math.sin(v.ph * {FREQ['head']} + 90) * 2 + v.bend * 0.6", "0"],
           "jaw": [f"v.jaw + math.sin(v.ph * {FREQ['jaw']}) * 1.5", "0", "0"]}
    for i in range(len(SEGMENTS)):
        out[f"b{i}"] = [f"{BASE_X[i]} + math.sin(v.ph - {i * 28}) * {amp_x(i):.2f}",
                        f"math.sin(v.ph * {FREQ['lat']} - {i * 24} + 60) * {amp_y(i):.2f} - v.bend * {bend_k(i):.2f}", "0"]
    for leg, (seg, side) in LEGS.items():
        ph = leg * 90
        out[f"leg{leg}"] = [f"60 + math.sin(v.ph * {FREQ['leg']} + {ph}) * 12", "0", f"{side * -8}"]
        out[f"leg{leg}k"] = [f"-55 + math.sin(v.ph * {FREQ['leg']} + {ph + 50}) * 10", "0", "0"]
    for sx, tag in ((1, "l"), (-1, "r")):
        for k in range(WHISKER_SEGS):
            bx, by, _ = whisker_rot(k, sx)
            out[f"whisker_{tag}{k}"] = [f"{bx} + math.sin(v.ph * {FREQ['whisker']} - {k * 40}) * 6",
                                        f"{by} + math.sin(v.ph * {FREQ['sway']} - {k * 30}) * 6", "0"]
    return out


PRE = [
    "v.spd = math.lerp(v.spd ?? 1, 1 + math.min(q.ground_speed, 24) * 0.06, math.min(1, q.delta_time * 3));",
    "v.ph = math.mod((v.ph ?? 0) + q.delta_time * 180 * v.spd, 7200);",
    "v.yaw = q.body_y_rotation;",
    "v.dy = v.yaw - (v.ly ?? v.yaw);",
    "v.dy = v.dy > 180 ? v.dy - 360 : (v.dy < -180 ? v.dy + 360 : v.dy);",
    "v.ly = v.yaw;",
    "v.rate = q.delta_time > 0 ? v.dy / q.delta_time : 0;",
    "v.bend = math.lerp(v.bend ?? 0, math.clamp(v.rate * 0.06, -9, 9), math.min(1, q.delta_time * 4));",
    "v.pitch = math.lerp(v.pitch ?? 0, math.clamp(-q.vertical_speed * 2.2, -32, 32), math.min(1, q.delta_time * 3));",
    "v.jaw = math.lerp(v.jaw ?? 0, q.property('truepiece:breath') ? 34 : 0, math.min(1, q.delta_time * 10));",
]


def eval_rotations(ph, bend=0.0, pitch=0.0, jaw=0.0):
    env = {"v.ph": ph, "v.bend": bend, "v.pitch": pitch, "v.jaw": jaw}
    out = {}
    for bone, exprs in dragon_bone_rotations().items():
        vals = []
        for e in exprs:
            s = e
            for k, v in env.items():
                s = s.replace(k, f"({v})")
            s = s.replace("math.sin(", "_sin(")
            vals.append(eval(s, {"_sin": lambda d: math.sin(math.radians(d))}))
        out[bone] = vals
    return out


def dragon_files():
    g, a = build_dragon()
    wjson(RP / "models" / "entity" / "seiryu.geo.json", g.json(), compact=True)
    save(a.img, RP / "textures" / "entity" / "truepiece" / "seiryu.png")
    wjson(RP / "animations" / "seiryu.animation.json", {"format_version": "1.10.0", "animations": {
        "animation.truepiece.seiryu.fly": {"loop": True, "bones": {
            b: {"rotation": r} for b, r in dragon_bone_rotations().items()}}}})
    wjson(RP / "entity" / "seiryu.entity.json", {"format_version": "1.10.0", "minecraft:client_entity": {"description": {
        "identifier": "truepiece:seiryu",
        "materials": {"default": "entity_alphatest"},
        "textures": {"default": "textures/entity/truepiece/seiryu"},
        "geometry": {"default": "geometry.truepiece.seiryu"},
        "animations": {"fly": "animation.truepiece.seiryu.fly"},
        "scripts": {"pre_animation": PRE, "animate": ["fly"], "should_update_bones_and_effects_offscreen": True},
        "render_controllers": ["controller.render.truepiece.default"],
        "enable_attachables": False}}})
    immune = ["fall", "suffocation", "fly_into_wall", "fire", "fire_tick", "lava", "drowning", "in_wall", "magma",
              "freezing", "lightning", "campfire", "soul_campfire"]
    wjson(BP / "entities" / "seiryu.json", {"format_version": ENTITY_FORMAT, "minecraft:entity": {
        "description": {"identifier": "truepiece:seiryu", "is_spawnable": False, "is_summonable": True,
                        "properties": {"truepiece:breath": {"type": "bool", "default": False, "client_sync": True}}},
        "component_groups": {"truepiece:gone": {"minecraft:instant_despawn": {}}},
        "events": {"truepiece:vanish": {"add": {"component_groups": ["truepiece:gone"]}}},
        "components": {
            "minecraft:type_family": {"family": ["truepiece_dragon"]},
            "minecraft:collision_box": {"width": 3.0, "height": 3.0},
            "minecraft:health": {"value": 1000, "max": 1000},
            "minecraft:physics": {"has_gravity": False},
            "minecraft:can_fly": {},
            "minecraft:jump.static": {},
            "minecraft:is_tamed": {},
            "minecraft:fire_immune": {},
            "minecraft:knockback_resistance": {"value": 1.0},
            "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": False},
            "minecraft:breathable": {"total_supply": 15, "suffocate_time": 0, "breathes_air": True, "breathes_water": True},
            "minecraft:movement": {"value": 0.07},
            "minecraft:flying_speed": {"value": 0.07},
            "minecraft:navigation.float": {"can_path_over_water": True, "avoid_water": False},
            "minecraft:body_rotation_always_follows_head": {},
            "minecraft:damage_sensor": {"triggers": [{"cause": c, "deals_damage": "no"} for c in immune]},
            "minecraft:rideable": {
                "seat_count": 1, "crouching_skip_interact": True, "pull_in_entities": False, "family_types": ["player"],
                "interact_text": "", "on_rider_exit_event": "truepiece:vanish",
                "seats": {"position": [0.0, 1.15, -1.0], "third_person_camera_radius": 10.0,
                          "camera_relax_distance_smoothing": 6.0}},
            "minecraft:free_camera_controlled": {"strafe_speed_modifier": 0.8, "backwards_movement_modifier": 0.5},
            "minecraft:vertical_movement_action": {"vertical_velocity": 0.6},
            "minecraft:behavior.player_ride_tamed": {"priority": 0},
        }}})


HY_SCALES = (70, 150, 214)
TAIL = 7


def hybrid_atlas():
    a = Atlas(128, 32, 5203)
    a.swatch("scales", paint_scales(HY_SCALES, AZURE_LIGHT, AZURE_DARK, 6))
    a.swatch("belly", paint_plates(BELLY, BELLY_LINE, 4))
    a.swatch("horn", paint_horn(HORN, HORN_TIP, HORN_RING))
    a.swatch("mane", paint_fur(MANE, MANE_LIGHT, MANE_DARK))
    a.swatch("claw", paint_horn(CLAW, (250, 250, 242), (190, 186, 172)))
    a.swatch("fin", paint_scales(FIN, AZURE_LIGHT, AZURE, 4))
    return a


def hybrid_horns(a):
    g = Geo("geometry.truepiece.hybrid_horns", a, bounds=(3, 3.5), offset=(0, 1.75, 0))
    g.bone("head", None, (0, 24, 0))
    for sx in (-1, 1):
        steps = [(4.2, 29.4, -2.0, 3.0), (5.8, 30.9, -1.1, 2.8), (7.0, 32.6, 0.0, 2.5), (7.9, 34.4, 1.2, 2.2),
                 (8.5, 36.2, 2.5, 1.8), (8.8, 37.8, 3.9, 1.4), (8.9, 39.1, 5.3, 1.0)]
        for x, y, z, t in steps:
            cx = sx * x
            g.box("head", (cx - t / 2, y - t / 2, z - t / 2), (t, t * 1.25, t * 1.1), "horn")
        g.box("head", (sx * 4.7 - 1, 25.2, -4.6), (2, 2, 0.8), "scales")
        g.box("head", (sx * 1.2 - 0.3, 24.1, -4.45), (0.6, 0.9, 0.4), "claw", only=("north", "east", "west"))
        wx = sx * 2.6 - 0.3
        g.box("head", (wx, 24.6, -4.7), (0.6, 0.6, 0.6), "mane")
        g.box("head", (wx + sx * 0.6, 23.4, -4.9), (0.6, 1.4, 0.6), "mane")
        g.box("head", (wx + sx * 1.2, 21.8, -4.8), (0.6, 1.8, 0.6), "mane")
    return g


def hybrid_scales(a):
    g = Geo("geometry.truepiece.hybrid_scales", a, bounds=(4, 4), offset=(0, 1.5, 0))
    g.bone("body", None, (0, 24, 0))
    g.bone("rightArm", None, (-5, 22, 0))
    g.bone("leftArm", None, (5, 22, 0))
    g.bone("rightLeg", None, (-1.9, 12, 0))
    g.bone("leftLeg", None, (1.9, 12, 0))
    g.box("body", (-4, 22, -2), (8, 2, 4), "scales", {"down": None}, inflate=0.55)
    for sx in (-1, 1):
        g.box("body", (sx * 2.4 - 1, 13, -2), (2, 8, 4), "scales", {"north": "belly"}, inflate=0.4,
              only=("north", "east" if sx > 0 else "west", "south"))
    g.box("body", (-1.6, 12.5, 2.3), (3.2, 11.5, 1.6), "mane", {"north": None})
    for k in range(5):
        g.box("body", (-0.4, 14 + k * 2.1, 3.9), (0.8, 1.6, 1.4 - k * 0.12), "fin")
    for arm, x0, sx in (("rightArm", -8, -1), ("leftArm", 4, 1)):
        g.box(arm, (x0, 12, -2), (4, 7, 4), "scales", {"up": None}, inflate=0.35)
        sh = -9.2 if sx < 0 else 4.2
        g.box(arm, (sh, 21.3, -2.6), (5, 2.6, 5.2), "scales")
        g.box(arm, (sh + (0.8 if sx < 0 else 1.2), 23.9, -1.4), (3, 1.4, 2.8), "fin")
        for c in range(3):
            g.box(arm, (x0 + 0.5 + c * 1.2, 10.8, -2.7), (0.8, 1.6, 1.1), "claw")
    for leg, x0 in (("rightLeg", -3.9), ("leftLeg", -0.1)):
        g.box(leg, (x0, 0, -2), (4, 6, 4), "scales", {"up": None, "down": None}, inflate=0.3)
    parent, z = "body", 2.6
    y = 12.4
    for k in range(TAIL):
        name = f"tail{k}"
        g.bone(name, parent, (0, y, z), (-30 if k == 0 else 6, 0, 0))
        t = 3.2 - k * 0.36
        g.box(name, (-t / 2, y - t / 2, z - 0.4), (t, t, 4.9), "scales", {"down": "belly"})
        if k >= 1:
            g.box(name, (-0.3, y + t / 2 - 0.2, z + 1), (0.6, 1.1, 2.8), "fin", {"down": None})
        parent, z = name, z + 4.5
    g.box(f"tail{TAIL - 1}", (-1.9, y - 1.8, z - 2.6), (3.8, 3.6, 5.2), "mane")
    return g


def hybrid_files():
    a = hybrid_atlas()
    horns, scales = hybrid_horns(a), hybrid_scales(a)
    wjson(RP / "models" / "entity" / "hybrid_horns.geo.json", horns.json(), compact=True)
    wjson(RP / "models" / "entity" / "hybrid_scales.geo.json", scales.json(), compact=True)
    save(a.img, RP / "textures" / "models" / "armor" / "truepiece" / "seiryu_hybrid.png")
    tail = {f"tail{k}": {"rotation": [f"{-30 if k == 0 else 6} + math.sin(q.life_time * 160 - {k * 38}) * {2 + k * 0.8:.1f}",
                                       f"math.sin(q.life_time * 120 - {k * 34}) * {3 + k * 1.6:.1f}", "0"]} for k in range(TAIL)}
    wjson(RP / "animations" / "hybrid.animation.json", {"format_version": "1.10.0", "animations": {
        "animation.truepiece.hybrid.tail": {"loop": True, "bones": tail}}})
    for item, geo, anim in (("seiryu_horns", "geometry.truepiece.hybrid_horns", None),
                            ("seiryu_scales", "geometry.truepiece.hybrid_scales", "animation.truepiece.hybrid.tail")):
        desc = {"identifier": f"truepiece:{item}",
                "materials": {"default": "armor", "enchanted": "armor_enchanted"},
                "textures": {"default": "textures/models/armor/truepiece/seiryu_hybrid",
                             "enchanted": "textures/misc/enchanted_item_glint"},
                "geometry": {"default": geo},
                "render_controllers": ["controller.render.armor"]}
        if anim:
            desc["animations"] = {"tail": anim}
            desc["scripts"] = {"animate": ["tail"]}
        wjson(RP / "attachables" / f"{item}.json", {"format_version": "1.10.0", "minecraft:attachable": {"description": desc}})


def paint_wind(tile, rnd):
    px = tile.load()
    n = tile.size[0]
    for x in range(n):
        for y in range(n):
            px[x, y] = (220, 244, 255, 46)
    for _ in range(n * 2):
        x0, y0 = rnd.randrange(n), rnd.randrange(n)
        ln = rnd.randint(n // 4, n // 2)
        c = mix((255, 255, 255), (150, 214, 240), rnd.random())
        al = rnd.randint(90, 190)
        for i in range(ln):
            xx, yy = (x0 + i) % n, (y0 + i // 3) % n
            px[xx, yy] = c + (al,)


def paint_blade(tile, rnd):
    px = tile.load()
    n = tile.size[0]
    for x in range(n):
        for y in range(n):
            t = abs((y + 0.5) / n * 2 - 1)
            c = mix((255, 255, 255), (120, 210, 250), t)
            al = int(235 - 120 * t)
            if rnd.random() < 0.08:
                al = max(60, al - 80)
            px[x, y] = c + (al,)


def fx_files():
    wa = Atlas(64, 64, 6301)
    wa.swatch("wind", paint_wind)
    t = Geo("geometry.truepiece.tatsumaki", wa, bounds=(10, 10), offset=(0, 4, 0))
    t.bone("root", None, (0, 0, 0))
    for k in range(8):
        name = f"r{k}"
        y = k * 13.0
        t.bone(name, "root", (0, y, 0))
        r = 7 + 3.2 * k + 0.55 * k * k
        n = 8 + k
        w = 2 * math.pi * r / n * 1.04
        for j in range(n):
            ang = j * 360 / n + k * 11
            t.box(name, (-w / 2, y, -r - 0.25), (w, 15, 0.5), "wind", rotation=(0, ang, 0), pivot=(0, y, 0),
                  only=("north", "south"))
    wjson(RP / "models" / "entity" / "tatsumaki.geo.json", t.json(), compact=True)
    save(wa.img, RP / "textures" / "entity" / "truepiece" / "tatsumaki.png")
    ba = Atlas(32, 32, 6302)
    ba.swatch("blade", paint_blade)
    b = Geo("geometry.truepiece.kaifu", ba, bounds=(5, 3), offset=(0, 0.5, 0))
    b.bone("root", None, (0, 8, 0))
    for k in range(-6, 7):
        f = 1 - abs(k) / 7
        h = 0.6 + 2.6 * f
        d = 1.0 + 2.4 * f
        z = -12 + 0.42 * k * k
        b.box("root", (k * 4 - 2.4, 8 - h / 2, z - d / 2), (4.8, h, d), "blade")
    wjson(RP / "models" / "entity" / "kaifu.geo.json", b.json(), compact=True)
    save(ba.img, RP / "textures" / "entity" / "truepiece" / "kaifu.png")
    spin = {f"r{k}": {"rotation": ["0", f"q.life_time * {540 - k * 34} * {1 if k % 2 == 0 else 1.15}", "0"],
                      "position": [f"math.sin(q.life_time * 160 + {k * 47}) * {k * 0.45:.2f}", "0",
                                   f"math.cos(q.life_time * 140 + {k * 41}) * {k * 0.45:.2f}"]} for k in range(8)}
    wjson(RP / "animations" / "fx.animation.json", {"format_version": "1.10.0", "animations": {
        "animation.truepiece.tatsumaki.spin": {"loop": True, "bones": spin},
        "animation.truepiece.kaifu.shimmer": {"loop": True, "bones": {"root": {
            "rotation": ["0", "0", "math.sin(q.life_time * 900) * 4"],
            "scale": ["1 + math.sin(q.life_time * 1300) * 0.05", "1", "1 + math.sin(q.life_time * 1300) * 0.05"]}}}}})
    for ident, geo, anim, aname in (("tatsumaki", "geometry.truepiece.tatsumaki", "animation.truepiece.tatsumaki.spin", "spin"),
                                    ("kaifu", "geometry.truepiece.kaifu", "animation.truepiece.kaifu.shimmer", "shimmer")):
        wjson(RP / "entity" / f"{ident}.entity.json", {"format_version": "1.10.0", "minecraft:client_entity": {"description": {
            "identifier": f"truepiece:{ident}",
            "materials": {"default": "entity_alphablend"},
            "textures": {"default": f"textures/entity/truepiece/{ident}"},
            "geometry": {"default": geo},
            "animations": {aname: anim},
            "scripts": {"scale": "q.property('truepiece:size')", "animate": [aname]},
            "render_controllers": ["controller.render.truepiece.default"]}}})
        comps = {
            "minecraft:type_family": {"family": ["truepiece_fx", "inanimate"]},
            "minecraft:collision_box": {"width": 0.25, "height": 0.25},
            "minecraft:physics": {"has_gravity": False, "has_collision": False},
            "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": False},
            "minecraft:damage_sensor": {"triggers": [{"deals_damage": "no"}]},
            "minecraft:health": {"value": 1, "max": 1},
            "minecraft:fire_immune": {},
            "minecraft:knockback_resistance": {"value": 1.0},
            "minecraft:breathable": {"breathes_air": True, "breathes_water": True, "suffocate_time": 0},
        }
        if ident == "tatsumaki":
            comps["minecraft:conditional_bandwidth_optimization"] = {}
        wjson(BP / "entities" / f"{ident}.json", {"format_version": ENTITY_FORMAT, "minecraft:entity": {
            "description": {"identifier": f"truepiece:{ident}", "is_spawnable": False, "is_summonable": True,
                            "properties": {"truepiece:size": {"type": "float", "range": [0.25, 8.0], "default": 1.0,
                                                              "client_sync": True}}},
            "components": comps}})


def render_controllers():
    wjson(RP / "render_controllers" / "truepiece.render_controllers.json", {"format_version": "1.10.0", "render_controllers": {
        "controller.render.truepiece.default": {"geometry": "Geometry.default", "materials": [{"*": "Material.default"}],
                                                "textures": ["Texture.default"]}}})


def main():
    dragon_files()
    hybrid_files()
    fx_files()
    render_controllers()
    print("seiryu models written")


if __name__ == "__main__":
    main()
