#!/usr/bin/env python3
import argparse
import json
import math

import numpy as np
from PIL import Image

import gen_book as GB
import mahoraga_anims as MA
import view as V
from sculpt import BP, FORMAT, NS, RP, Model, dim, euler, grain, mix, noise, rot_matrix, wjson

ITEM = f"{NS}:divine_wheel"
SHORT = "divine_wheel"
G = f"geometry.{NS}.{SHORT}"
AN = f"animation.{NS}.{SHORT}"
BODY = f"animation.{NS}.player"
CENTRE = (0.0, 24.0, 0.0)
CD = 8.0
GOLD = ((66, 36, 16), (132, 80, 26), (200, 140, 42), (242, 190, 70), (255, 232, 142))
RED = ((64, 8, 14), (112, 16, 22), (164, 28, 30), (208, 48, 42), (240, 96, 72))
LIFT = {"up": 0.80, "north": 0.58, "south": 0.44, "east": 0.5, "west": 0.5, "down": 0.22}
RIM, THICK, HIGH, SEGS = 5.2, 0.66, 0.84, 32
TIP = 7.55
PAPERS = (22.5, 112.5, 202.5, 292.5)


def at(a, r, y=0.0):
    a = math.radians(a)
    return (CENTRE[0] + r * math.sin(a), CENTRE[1] + y, CENTRE[2] - r * math.cos(a))


def tone(pal, t, k=1.0):
    t = min(0.9999, max(0.0, t)) * (len(pal) - 1)
    return dim(mix(pal[int(t)], pal[int(t) + 1], t - int(t)), k)


def round_paint(c, r):
    way = (-0.34, 0.86, -0.38)

    def f(p, face, a, b):
        d = [p[i] - c[i] for i in range(3)]
        l = math.sqrt(sum(v * v for v in d)) or 1
        k = sum(d[i] / l * way[i] for i in range(3))
        return tone(GOLD, 0.56 + 0.34 * k + (0.22 if k > 0.90 else 0), 1 + (grain(p, 0.12) - 0.5) * 0.05)
    return f


def metal(extra=None, seed=0):
    def f(p, face, a, b):
        t = LIFT[face] + (noise(p, 0.7, seed) - 0.5) * 0.20
        q = (p[0] - CENTRE[0], p[1] - CENTRE[1], p[2] - CENTRE[2])
        if face in ("north", "south"):
            t += 0.16 if b < 0.16 else -0.22 if b > 0.86 else 0
        mark = extra(q, face, a, b) if extra else 0
        return tone(GOLD, t + mark, 1 + (grain(p, 0.12, seed) - 0.5) * 0.07)
    return f


def engraved(i):
    def f(q, face, a, b):
        x, d = q[0], -q[2] - RIM
        if face == "up":
            if abs(d) > THICK / 2 - 0.11:
                return 0.18
            if i % 2:
                return -0.62 if abs(abs(x) * 1.15 + abs(d) * 2.3 - 0.42) < 0.10 else 0.14 if abs(x) < 0.12 and abs(d) < 0.08 else 0
            return -0.58 if abs(d - 0.10 * math.sin(x * 6.0)) < 0.05 else 0
        if face == "north":
            y = q[1]
            if abs(y) > 0.30:
                return 0
            if i % 4 == 0:
                return 0.34 if math.hypot(x, y) < 0.15 else -0.55 if math.hypot(x, y) < 0.24 else 0
            return -0.5 if abs(abs(y) - 0.17) < 0.045 or (abs(x + 0.25) < 0.05 or abs(x - 0.25) < 0.05) and abs(y) < 0.17 else 0
        return 0
    return f


def hoop(g, bone, r, thick, high, n, paint, y=0.0, faces=("north", "south", "up", "down")):
    long = 2 * (r + thick / 2) * math.tan(math.pi / n)
    for i in range(n):
        h = high + (0.024 if i % 2 else 0.0)
        g.box(bone, (CENTRE[0] - long / 2, CENTRE[1] + y - h / 2, CENTRE[2] - r - thick / 2), (long, h, thick), paint(i), rot=(0, -360 * i / n, 0), pivot=CENTRE, only=faces)


def strands(p, face, a, b):
    x = p[0] if face in ("north", "south") else p[2]
    y = p[1] - CENTRE[1]
    t = 0.56 + 0.22 * math.sin(x * 26 + 0.6 * math.sin(y * 3)) + (0.18 if y > -4.5 else -0.12 if y < -5.6 else 0)
    return tone(RED, t, 1 + (grain(p, 0.1, 5) - 0.5) * 0.12)


def twine(p, face, a, b):
    return tone(RED, 0.74 if math.sin((p[0] + p[1] * 1.4 + p[2]) * 13) > 0 else 0.42, 1.0)


def paper(mid):
    def f(p, face, a, b):
        x, y = p[0] - mid[0], (mid[1] - p[1]) / 2.4
        if y < 0.10:
            return (196, 44, 38) if abs(x) < 0.10 else None
        k = min(2, int((y - 0.10) / 0.30))
        left = -0.42 + 0.22 * k
        if not left < x < left + 0.42:
            return None
        edge = min(x - left, left + 0.42 - x) < 0.045
        fold = (y - 0.10) - 0.30 * k
        c = (252, 249, 240) if fold > 0.05 else (206, 200, 190)
        return dim(c, 0.86 if edge else 1.0 if k != 1 else 0.95)
    return f


def build():
    g = Model(G, dens=12, bounds=(4, 4), offset=(0, 1.5, 0))
    g.bone("item", None, (0, 24, 0))
    g.by["item"]["binding"] = "q.item_slot_to_bone_name(c.item_slot)"
    g.bone("float", "item", CENTRE)
    g.bone("spin", "float", CENTRE)
    hoop(g, "spin", RIM, THICK, HIGH, SEGS, lambda i: metal(engraved(i), 1))
    hoop(g, "spin", RIM + 0.44, 0.24, 0.46, SEGS, lambda i: metal(None, 2))
    hoop(g, "spin", RIM - 0.42, 0.20, 0.46, SEGS, lambda i: metal(None, 3))
    hoop(g, "spin", 2.15, 0.46, 0.92, 16, lambda i: metal(lambda q, face, a, b: -0.55 if face == "up" and abs(q[0]) < 0.07 else 0, 4))
    g.ball("spin", CENTRE, 1.62, round_paint(CENTRE, 1.62))
    ridge = metal(lambda q, face, a, b: 0.12 if abs(q[0]) < 0.05 else -0.20 if abs(q[0]) > 0.19 and face == "up" else 0, 6)
    for i in range(8):
        turn = (0, -45 * i, 0)
        g.box("spin", (CENTRE[0] - 0.26, CENTRE[1] - 0.24, CENTRE[2] - 6.55), (0.52, 0.48, 4.6), ridge, rot=turn, pivot=CENTRE, only=("east", "west", "up", "down"))
        g.box("spin", (CENTRE[0] - 0.46, CENTRE[1] - 0.42, CENTRE[2] - 6.50), (0.92, 0.84, 0.34), metal(None, 7), rot=turn, pivot=CENTRE)
        e = at(45 * i, 3.62)
        g.box("spin", (e[0] - 0.40, e[1] - 0.36, e[2] - 0.40), (0.80, 0.72, 0.80), metal(None, 8), rot=(0, 45 - 45 * i, 0), pivot=e)
        c = at(45 * i, TIP)
        g.ball("spin", c, 1.02, round_paint(c, 1.02))
        n = at(45 * i, 8.66)
        g.box("spin", (n[0] - 0.21, n[1] - 0.21, n[2] - 0.21), (0.42, 0.42, 0.42), metal(None, 9), rot=turn, pivot=n)
        q = at(45 * i + 22.5, 1.72, 0.62)
        g.box("spin", (q[0] - 0.24, q[1] - 0.16, q[2] - 0.34), (0.48, 0.24, 0.68), metal(None, 10), rot=(-24, -45 * i - 22.5, 0), pivot=q)
    for i, a in enumerate(PAPERS):
        m = at(a, RIM, -HIGH / 2 + 0.06)
        g.bone(f"shide{i}", "spin", m, (0, -a, 0))
        g.box(f"shide{i}", (m[0] - 0.5, m[1] - 2.4, m[2] - 0.02), (1.0, 2.4, 0.04), paper(m), only=("north", "south"), dens=16)
    x, y, z = CENTRE
    g.bone("cord", "float", (x, y - 1.5, z))
    g.ball("cord", (x, y - 1.95, z), 0.52, round_paint((x, y - 1.95, z), 0.52))
    g.box("cord", (x - 0.14, y - 3.2, z - 0.14), (0.28, 0.95, 0.28), twine)
    g.box("cord", (x - 0.42, y - 3.82, z - 0.42), (0.84, 0.66, 0.84), twine)
    g.box("cord", (x - 0.33, y - 4.12, z - 0.33), (0.66, 0.32, 0.66), metal(None, 11))
    g.box("cord", (x - 0.42, y - 6.1, z - 0.42), (0.84, 2.0, 0.84), strands)
    return g


CLICK = 1.5
SPIN = f"-45 * (math.floor(q.life_time / {CLICK}) + math.min(1, math.mod(q.life_time, {CLICK}) * 3.2) + math.sin(math.min(1, math.mod(q.life_time, {CLICK}) * 1.6) * 360) * 0.06)"
SWAY = {**{f"shide{i}": {"rotation": [f"math.sin(q.life_time * 95 + {i * 70}) * 9", 0, f"math.sin(q.life_time * 70 + {i * 40}) * 4"]} for i in range(4)},
        "cord": {"rotation": ["math.sin(q.life_time * 80) * 5", 0, "math.sin(q.life_time * 63 + 40) * 5"]}}
LEFT = f"q.cooldown_time_remaining('{NS}_wheel')"
SHOWN = f"{LEFT} > {CD - 0.3} ? 1 : 1 - math.clamp(({LEFT} - 0.6) * 2.5, 0, 1)"

HOLD = {"rightArm": (-60, 26, 0), "leftArm": (-6, 0, -5), "head": (0, 0, 0)}
KEYS = [
    (0.00, HOLD),
    (0.16, {"rightArm": (-38, 10, 8), "leftArm": (-30, 0, -14), "body": (0, 14, 0), "waist": (12, 0, 0), "head": (6, -12, 0), "rightLeg": (12, 0, 3), "leftLeg": (-18, 0, -2), "drop": -0.7}),
    (0.32, {"rightArm": (-172, 0, 6), "leftArm": (22, 0, -34), "body": (0, -10, 0), "waist": (-9, 0, 0), "head": (-32, 8, 0), "rightLeg": (-10, 0, 5), "leftLeg": (12, 0, -5), "drop": 0.3}),
    (1.40, {"rightArm": (-178, 0, 9), "leftArm": (26, 0, -40), "body": (0, -14, 0), "waist": (-11, 0, 0), "head": (-36, 10, 0), "rightLeg": (-12, 0, 6), "leftLeg": (14, 0, -6), "drop": 0.2}),
    (2.42, {"rightArm": (-186, 0, 14), "leftArm": (32, 0, -46), "body": (0, -20, 0), "waist": (-15, 0, 0), "head": (-34, 14, 0), "rightLeg": (-14, 0, 6), "leftLeg": (16, 0, -6), "drop": 0.0}),
    (2.58, {"rightArm": (-58, 0, -8), "leftArm": (34, 0, -26), "body": (0, 18, 0), "waist": (24, 0, 0), "head": (-16, -14, 0), "rightLeg": (24, 0, 4), "leftLeg": (-30, 0, -4), "drop": -1.9}),
    (3.10, {"rightArm": (-62, 0, -6), "leftArm": (30, 0, -24), "body": (0, 16, 0), "waist": (21, 0, 0), "head": (-14, -12, 0), "rightLeg": (22, 0, 4), "leftLeg": (-28, 0, -4), "drop": -1.7}),
    (3.50, {}),
]
FAST = {2.58, 0.32}
CALL_LONG = 3.5
LEAVES, STRIKES = 6, 52
FP_KEYS = [
    (0.00, ((7.0, -6.0, 13.0), (5.4, 2.4, 19.0))),
    (0.16, ((8.0, -9.0, 12.0), (6.0, -1.0, 18.0))),
    (0.32, ((6.4, 2.2, 15.0), (4.2, 12.0, 18.0))),
    (1.40, ((6.0, 2.8, 15.0), (3.8, 12.6, 18.0))),
    (2.42, ((6.6, 4.0, 13.6), (5.0, 14.0, 14.6))),
    (2.58, ((3.6, -2.8, 19.0), (0.6, -1.0, 28.0))),
    (3.10, ((3.9, -3.1, 18.4), (0.8, -1.0, 28.0))),
    (3.50, None),
]
ARMS = {"rightArm": (-5.0, 22.0, 0.0)}
STAND = "(v.is_first_person || q.is_sneaking || q.is_swimming || q.is_riding || q.is_sleeping || q.is_gliding) ? 0.0 : 1.0"
THIRD, FIRST = "v.is_first_person ? 0.0 : 1.0", "v.is_first_person ? 1.0 : 0.0"
PARTS = ("waist", "body", "head", "rightArm", "leftArm", "rightLeg", "leftLeg")


def over(v):
    return [f"-this{x:+.2f}" for x in v]


def ease(u, fast):
    return 1 - (1 - u) ** 3 if fast else u * u * (3 - 2 * u)


def baked(keys, long, fps=20, fast=None, quiver=None):
    fast = FAST if fast is None else fast
    quiver = quiver or (lambda t: {"rightArm": (0, 0, 1.4 * math.sin(t * 61) if 0.4 < t < 2.4 else 0.0)})
    out = {b: {} for b in PARTS}
    root = {}
    for i in range(int(round(long * fps)) + 1):
        t = i / fps
        (t0, a), (t1, b) = next(((p, q) for p, q in zip(keys, keys[1:]) if p[0] <= t <= q[0] + 1e-9), (keys[-1], keys[-1]))
        u = ease((t - t0) / (t1 - t0), t1 in fast) if t1 > t0 else 1.0
        blend = lambda n: [x + (y - x) * u for x, y in zip(a.get(n, (0, 0, 0)), b.get(n, (0, 0, 0)))]
        shake = quiver(t)
        for n in PARTS:
            out[n][f"{t:.2f}"] = [x + d for x, d in zip(blend(n), shake.get(n, (0, 0, 0)))]
        root[f"{t:.2f}"] = [0, round(a.get("drop", 0) + (b.get("drop", 0) - a.get("drop", 0)) * u, 3), 0]
    return out, root


def view_arm(hand, to):
    point = lambda v: np.array((-v[0], GB.EYE + v[1], -v[2]))
    p, t = point(hand), point(to)
    d = (t - p) / np.linalg.norm(t - p)
    side = np.cross(d, (0, 1, 0))
    side /= np.linalg.norm(side)
    front = np.cross(side, d)
    m = np.column_stack((side, -d, front))
    if np.linalg.det(m) < 0:
        m[:, 0] *= -1
    return m, p


def fp_arm():
    rest = np.array(GB.ARM_ROT)
    spots, was = [], None
    for t, k in FP_KEYS:
        if k is None:
            spots.append((t, [0.0] * 3, [0.0] * 3))
            continue
        m, p = view_arm(*k)
        e = np.array(euler(m), float)
        if was is not None:
            e += 360 * np.round((was - e) / 360)
        else:
            e += 360 * np.round((rest - e) / 360)
        was = e
        move = p - m @ (np.array((-6.0, 12.0, 0.0)) - GB.ARM) - GB.ARM
        move = np.array((-move[0], move[1], move[2])) - np.array((-GB.ARM_POS[0], GB.ARM_POS[1], GB.ARM_POS[2]))
        spots.append((t, list(e - rest), list(move)))
    rot, pos = {}, {}
    for i in range(int(CALL_LONG * 20) + 1):
        t = i / 20
        (t0, r0, p0), (t1, r1, p1) = next(((a, b) for a, b in zip(spots, spots[1:]) if a[0] <= t <= b[0] + 1e-9), (spots[-1], spots[-1]))
        u = ease((t - t0) / (t1 - t0), t1 in FAST) if t1 > t0 else 1.0
        shake = 0.12 * math.sin(t * 61) if 0.4 < t < 2.4 else 0.0
        rot[f"{t:.2f}"] = [round(a + (b - a) * u, 2) for a, b in zip(r0, r1)]
        pos[f"{t:.2f}"] = [round(a + (b - a) * u + shake, 3) for a, b in zip(p0, p1)]
    return {"rotation": rot, "position": pos}


def poses():
    call, root = baked(KEYS, CALL_LONG)
    hold = {n: {"rotation": over(v)} for n, v in HOLD.items() if n != "head"}
    hold["rightArm"]["rotation"][0] = f"-this{HOLD['rightArm'][0]:+.2f} + math.sin(q.life_time * 110) * 1.6"
    return {
        f"{BODY}.wheel_hold": {"loop": True, "blend_weight": STAND, "bones": hold},
        f"{BODY}.wheel_call": {"animation_length": CALL_LONG, "blend_weight": THIRD, "bones": {
            "root": {"position": root}, **{n: {"rotation": {t: over(v) for t, v in ch.items()}} for n, ch in call.items()}}},
        f"{BODY}.wheel_call.fp": {"animation_length": CALL_LONG, "blend_weight": FIRST, "bones": {"rightArm": fp_arm()}},
    }


SEEN_AT, SEEN = (-7.6, GB.EYE - 5.8, -21.5), (-24.0, 0.0, -6.0)
WORLD_UP, WORLD_TILT = 6.6, (10.0, 0.0, 0.0)


def mount(arm, move, spot, tilt):
    a = np.array(rot_matrix(*arm))
    m = a.T @ np.array(rot_matrix(*tilt))
    p = a.T @ (np.array(spot) - GB.ARM - np.array(move)) + GB.ARM - GB.PIVOT
    return {"rotation": [round(float(v), 3) for v in euler(m)], "position": [round(float(v), 3) for v in (-p[0], p[1], p[2])]}


def third():
    a = np.array(rot_matrix(*HOLD["rightArm"]))
    palm = a @ (np.array((-6.0, 12.2, 0.0)) - GB.ARM) + GB.ARM
    return mount(HOLD["rightArm"], (0, 0, 0), palm + np.array((0, WORLD_UP, -0.6)), WORLD_TILT)


def animations():
    live = {"float": {"position": [0, "math.sin(q.life_time * 100) * 0.35", 0], "scale": SHOWN}, "spin": {"rotation": [0, SPIN, 0]}, **SWAY}
    return {f"{AN}.third": {"loop": True, "bones": {"item": third()}}, f"{AN}.first": {"loop": True, "bones": {"item": mount(GB.ARM_ROT, GB.ARM_POS, SEEN_AT, SEEN)}},
            f"{AN}.live": {"loop": True, "bones": live}}


def item():
    return {"format_version": FORMAT, "minecraft:item": {"description": {"identifier": ITEM, "menu_category": {"category": "items"}}, "components": {
        "minecraft:icon": {"textures": {"default": f"{NS}_{SHORT}"}}, "minecraft:display_name": {"value": f"item.{ITEM}.name"}, "minecraft:max_stack_size": 1,
        "minecraft:use_modifiers": {"use_duration": 0.25, "movement_modifier": 1.0}, "minecraft:cooldown": {"category": f"{NS}_wheel", "duration": 0.5},
        "minecraft:tags": {"tags": [f"{NS}:wheel"]}, "minecraft:rarity": "epic", "minecraft:can_destroy_in_creative": False}}}


def attachable():
    return {"format_version": "1.10.0", "minecraft:attachable": {"description": {
        "identifier": ITEM, "materials": {"default": "entity_alphatest"}, "textures": {"default": f"textures/entity/{NS}/{SHORT}"}, "geometry": {"default": G},
        "animations": {n: f"{AN}.{n}" for n in ("third", "first", "live")},
        "scripts": {"animate": [{"third": "!c.is_first_person"}, {"first": "c.is_first_person"}, "live"]}, "render_controllers": [f"controller.render.{NS}.record"]}}}


def icon(n=64):
    bones, tex = V.load(RP / "models" / "entity" / f"{SHORT}.geo.json", RP / "textures" / "entity" / NS / f"{SHORT}.png")
    posed = {"float": {"rotation": (0, 0, 0)}, "spin": {"rotation": (0, 11, 0)}}
    quads = V.faces(bones, V.bones_at(bones, posed), tex)
    mid = np.array(CENTRE) / 16
    way = np.array((0.30, 0.86, -0.92))
    cam = V.Camera(mid + way / np.linalg.norm(way) * 6.0, mid + np.array((0, -0.05, 0)), n, n, 10.6)
    a, b = (np.asarray(V.render(cam, quads, ss=6, floor=False, sky=(s, s)), float) for s in ((0, 0, 0), (255, 255, 255)))
    alpha = np.clip(255 - (b - a).mean(2), 0, 255)
    solid = alpha > 110
    rgb = np.clip(a / np.maximum(alpha, 1)[..., None] * 255 * 1.10, 0, 255)
    out = np.zeros((n, n, 4))
    ring = np.zeros_like(solid)
    for ax, k in ((0, 1), (0, -1), (1, 1), (1, -1)):
        ring |= np.roll(solid, k, ax)
    out[ring & ~solid] = (44, 24, 10, 255)
    out[solid] = np.dstack([rgb, np.full((n, n), 255)])[solid]
    return Image.fromarray(out.astype(np.uint8), "RGBA")


def write():
    g = build()
    g.bake(((256, 256), (512, 256), (512, 512)))
    g.img.save(RP / "textures" / "entity" / NS / f"{SHORT}.png", optimize=True)
    wjson(RP / "models" / "entity" / f"{SHORT}.geo.json", g.json(), compact=True)
    wjson(RP / "animations" / f"{SHORT}.animation.json", {"format_version": "1.8.0", "animations": animations()})
    wjson(RP / "animations" / "player.animation.json", {"format_version": "1.8.0", "animations": poses()})
    wjson(RP / "attachables" / f"{SHORT}.json", attachable())
    wjson(BP / "items" / f"{SHORT}.json", item())
    him = json.loads((RP / "models" / "entity" / "mahoraga.geo.json").read_text())["minecraft:geometry"][0]
    crown = next(b["pivot"][1] for b in him["bones"] if b["name"] == "wheel") * MA.SCALE / 16
    values = {"LEAVES": LEAVES, "STRIKES": STRIKES, "LONG": round(CALL_LONG * 20), "COOL": round(CD * 20), "CROWN": round(crown, 2)}
    (BP / "scripts" / "wheel_data.js").write_text("".join(f"export const {k} = {v};\n" for k, v in values.items()))
    icon().save(RP / "textures" / "items" / NS / f"{SHORT}.png")
    print(f"{SHORT}: {sum(len(i['uv']) for i in g.items)} faces, {g.size} texture")


def plain(v):
    if isinstance(v, str):
        return v.replace("-this", "0")
    return {k: plain(x) for k, x in v.items()} if isinstance(v, dict) else [plain(x) for x in v] if isinstance(v, list) else v


HEAD = [("head", (-4, 24, -4), (8, 8, 8), (206, 160, 130)), ("hair", (-4.2, 27.5, -4.2), (8.4, 4.8, 8.4), (28, 24, 34))]


def arms(pose):
    both = figure(False, pose)[1]
    out = []
    for n in ("rightArm", "leftArm"):
        o, s, c = GB.SKIN["rightArm"]
        if n == "leftArm":
            o = (-o[0] - s[0], o[1], o[2])
        tex = np.array([[(*c, 255)]], np.uint8)
        b = {"name": n, "cubes": [{"origin": o, "size": s, "uv": {f: {"uv": [0, 0], "uv_size": [1, 1]} for f in GB.FACES}}]}
        out += V.faces([b], both, tex)
    return out


def figure(first, pose):
    out = []
    pivots = {"head": (0, 24, 0), "hair": (0, 24, 0), "body": (0, 24, 0), "rightArm": (-5, 22, 0), "leftArm": (5, 22, 0), "rightLeg": (-1.9, 12, 0), "leftLeg": (1.9, 12, 0)}
    bones = [{"name": "root", "pivot": [0, 0, 0]}, {"name": "waist", "parent": "root", "pivot": [0, 12, 0]}]
    parts = [*((n, o, s, c) for n, (o, s, c) in GB.SKIN.items() if n != "head"), *HEAD]
    tex = np.zeros((1, len(parts), 4), np.uint8)
    for i, (n, o, s, c) in enumerate(parts):
        tex[0, i] = (*c, 255)
        if first and n != "rightArm":
            continue
        bones.append({"name": n, "parent": "root" if "Leg" in n else "waist", "pivot": list(pivots[n]),
                      "cubes": [{"origin": o, "size": s, "uv": {f: {"uv": [i, 0], "uv_size": [1, 1]} for f in GB.FACES}}]})
    if "head" in pose:
        pose = {**pose, "hair": pose["head"]}
    xf = V.bones_at(bones, pose)
    return V.faces(bones, xf, tex), xf


def held(t, clip="hold", first=False, wheel=True):
    env = V.Env({"_q_life_time": t, "_q_anim_time": t})
    lib = plain(poses())
    rest = {"bones": {"rightArm": {"rotation": list(GB.ARM_ROT), "position": [-GB.ARM_POS[0], GB.ARM_POS[1], GB.ARM_POS[2]]}}}
    clips = [(rest, 0, 1.0)] if first else []
    if clip == "call":
        clips.append((lib[f"{BODY}.wheel_call{'.fp' if first else ''}"], t, 1.0))
    elif not first:
        clips.append((lib[f"{BODY}.wheel_hold"], t, 1.0))
    body, xf = figure(first, V.pose(clips, env))
    out = [] if first and wheel else body
    if wheel:
        bones, tex = V.load(RP / "models" / "entity" / f"{SHORT}.geo.json", RP / "textures" / "entity" / NS / f"{SHORT}.png")
        mine = animations()
        posed = V.pose([(mine[f"{AN}.{'first' if first else 'third'}"], t, 1.0), (mine[f"{AN}.live"], t, 1.0)], env)
        hand = posed.pop("item")
        m, p = np.array(rot_matrix(*hand["rotation"])), hand["position"]
        arm = xf["rightArm"]
        for q, n, uv, tx in V.faces(bones, V.bones_at(bones, posed), tex, 16):
            r = (q - (0, 24, 0)) @ m.T + (-p[0], p[1], p[2]) + np.array(GB.PIVOT)
            out.append(((r @ arm[:3, :3].T + arm[:3, 3]) / 16, arm[:3, :3] @ m @ n, uv, tx))
    return out


def preview(path):
    size = (400, 380)
    views = [("front", (-1.3, 2.3, -3.4), (-0.15, 1.15, -0.2), 42), ("side", (-3.4, 1.9, -0.8), (-0.2, 1.2, -0.3), 42), ("behind, as you see it", (0.0, 2.5, 3.8), (-0.1, 1.2, 0), 42),
             ("close", (-1.5, 2.35, -2.0), (-0.42, 1.55, -0.62), 34)]
    frames = [(V.render(V.Camera(a, b, *size, f), held(0.9), ss=2), n) for n, a, b, f in views]
    eye = (0, GB.EYE / 16, 0)
    ahead = V.Camera(eye, (0, eye[1], -1), *size, 70)
    frames.append((V.render(ahead, held(0.9, first=True), ss=2), "first person"))
    for t in (0.0, 0.16, 0.32, 1.4, 2.42, 2.6, 3.1):
        frames.append((V.render(V.Camera((-2.8, 1.9, -3.2), (0, 1.2, 0), *size, 44), held(t, "call", wheel=t < 0.3), ss=2), f"calling {t:.2f} s"))
    for t in (0.16, 0.32, 1.4, 2.42, 2.6, 3.1):
        frames.append((V.render(ahead, held(t, "call", first=True, wheel=False), ss=2), f"calling {t:.2f} s, first person"))
    art = Image.open(RP / "textures" / "items" / NS / f"{SHORT}.png")
    pad = Image.new("RGB", size, (139, 139, 139))
    pad.paste(art.resize((320, 320), Image.NEAREST), (10, 30), art.resize((320, 320), Image.NEAREST))
    small = art.resize((32, 32), Image.BOX)
    pad.paste(small, (350, 40), small)
    frames.append((pad, "icon"))
    V.sheet(frames, 5).save(path)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    a = ap.parse_args()
    write()
    if a.preview:
        preview(a.preview)
