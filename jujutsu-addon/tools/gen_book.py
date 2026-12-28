import argparse
import math

import numpy as np
from PIL import Image

import paint as P
import record_art as A
import view as V
from sculpt import BP, NS, RP, euler, rot_matrix, wjson

BOOK = f"{NS}:record"
GRIP_Y, LIFT = 13.5, 2.9
HOLD_ROT, HOLD_POS = 65.0, [0.71, 2.98, -9.6]
UPRIGHT = -HOLD_ROT + 14.0
EYE = 25.92
ARM, ARM_ROT, ARM_POS = (-5.0, 22.0, 0.0), (95.0, -45.0, 115.0), (-13.5, -10.0, 12.0)
SEEN_AT, SEEN = (-9.5, EYE - 6.0, -17.0), (-12.0, 203.0, -4.0)
LOOK = (0.0, 58.0, 0.0)
W, H, T, C = 5.0, 6.75, 1.5, 0.25
D = 16
SIZE = 256
PIVOT = (-6.0, 15.0, 1.0)
G = f"geometry.{NS}.record"
AN = f"animation.{NS}.record"


def lacquer(w, h, seed):
    gx, gy = A.grid(w, h)
    n = A.noise(w, h, seed, 7, 5)
    rgb = np.array((38, 20, 27), float) * (0.82 + 0.5 * (1 - gy / h) + 0.5 * (n - 0.5))[..., None]
    rgb = rgb + 26 * np.exp(-(((gx / w + gy / h * 0.6) - 0.62) / 0.10) ** 2)[..., None]
    flecks = A.noise(w, h, seed + 4, 60, 2)
    return rgb + (np.array((226, 178, 82), float) - rgb) * (np.clip(flecks - 0.72, 0, 1) * 5).clip(0, 0.8)[..., None]


def framed(rgb, inset, k=0.7):
    h, w = rgb.shape[:2]
    gx, gy = A.grid(w, h)
    e = np.minimum(np.minimum(gx, w - gx), np.minimum(gy, h - gy))
    line = np.clip(1.4 - np.abs(e - inset) / 0.6, 0, 1) * k
    return rgb + (np.array((226, 178, 82), float) - rgb) * line[..., None]


def front():
    w, h = int(W * D), int(H * D)
    rgb = framed(lacquer(w, h, 3), 5)
    return A.layer(rgb, np.ones((h, w)))


def back():
    w, h = int(W * D), int(H * D)
    rgb = framed(lacquer(w, h, 7), 5)
    mark = A.glyphs("\u5370", A.BOKU, 40, w, h, w / 2, h / 2)
    rgb = rgb + (np.array((226, 178, 82), float) - rgb) * (A.brushed(mark, 4, 0.4) * 0.55)[..., None]
    return A.layer(rgb, np.ones((h, w)))


def label():
    w, h = 22, 72
    gx, gy = A.grid(w, h)
    rgb = np.array(A.PAPER, float) * (0.9 + 0.2 * (A.noise(w, h, 9, 6, 4) - 0.5))[..., None]
    e = np.minimum(np.minimum(gx, w - gx), np.minimum(gy, h - gy))
    rgb = rgb + (np.array(A.SHU, float) - rgb) * (np.clip(1.2 - np.abs(e - 2.6) / 0.6, 0, 1) * 0.8)[..., None]
    text = A.glyphs("\u546a\u8853\u9332", A.BOKU, 19, w, h, w / 2, h / 2, upright=True)
    rgb = rgb * (1 - text[..., None]) + np.array(A.SUMI, float) * text[..., None]
    return A.layer(rgb, np.ones((h, w)))


def pages(w, h, across):
    gx, gy = A.grid(w, h)
    rgb = np.array(A.PAPER, float) * (0.80 + 0.14 * np.sin((gx if across else gy) * 2.6) + 0.12 * (A.noise(w, h, 21, 9, 3) - 0.5))[..., None]
    return A.layer(rgb, np.ones((h, w)))


def cord():
    gx, gy = A.grid(16, 16)
    rgb = np.array((190, 40, 34), float) * (0.75 + 0.35 * (np.sin((gx + gy) * 1.6) > 0))[..., None]
    return A.layer(rgb, np.ones((16, 16)))


def gold(n):
    y, x = np.mgrid[0:n, 0:n] / n
    return A.layer(P.ramp(0.78 - 0.34 * (x + y) / 2 - 0.06 * np.sin((x + y) * 20), A.GOLD), np.ones((n, n)))


def wheel():
    n = 64
    img = A.wheel_frame(n * 4, 0.0, np.full((n * 8, n * 8), 0.5)).resize((n, n), Image.BOX)
    a = np.asarray(img, float).copy()
    a[..., 3] = np.where(a[..., 3] > 120, 255, 0)
    return Image.fromarray(a.astype(np.uint8), "RGBA")


def atlas():
    img = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    at = {}
    for name, art, x, y in (("front", front(), 0, 0), ("back", back(), 82, 0), ("wheel", wheel(), 164, 0), ("label", label(), 230, 0), ("side", pages(16, 108, True), 0, 110),
                            ("top", pages(80, 16, False), 18, 110), ("spine", A.layer(lacquer(24, 108, 11), np.ones((108, 24))), 100, 110), ("cord", cord(), 126, 110),
                            ("gold", gold(24), 144, 110), ("ink", A.layer(lacquer(24, 24, 13), np.ones((24, 24))), 170, 110)):
        img.paste(art, (x, y))
        at[name] = (x, y, art.width, art.height)
    return img, at


FACES = ("north", "south", "east", "west", "up", "down")


def cube(at, origin, size, skin, faces=None, **kw):
    uv = {}
    for f in FACES:
        s = (faces or {}).get(f, skin)
        if s is None:
            continue
        x, y, w, h = at[s]
        uw, uh = {"north": (0, 1), "south": (0, 1), "east": (2, 1), "west": (2, 1), "up": (0, 2), "down": (0, 2)}[f]
        full = s in ("front", "back", "wheel", "label", "side", "top", "spine")
        uv[f] = {"uv": [x, y], "uv_size": [w, h] if full else [min(w, max(1, round(size[uw] * D))), min(h, max(1, round(size[uh] * D)))]}
    return {"origin": [round(v, 3) for v in origin], "size": [round(v, 3) for v in size], "uv": uv, **kw}


def geometry(at):
    cx, cy = 0.0, GRIP_Y + LIFT
    x0, y0, z0 = cx - W / 2, cy - H / 2, -T / 2
    only = lambda f, s: {k: (s if k == f else None) for k in FACES}
    body = [cube(at, (x0, y0, z0), (W, H, C), "ink", {"north": "front"}), cube(at, (x0, y0, -z0 - C), (W, H, C), "ink", {"south": "back"}),
            cube(at, (x0 + 0.3, y0 + 0.16, z0 + C), (W - 0.46, H - 0.32, T - 2 * C), "side", {"north": None, "south": None, "up": "top", "down": "top", "west": None}),
            cube(at, (x0 - 0.02, y0 + 0.05, z0 + C - 0.02), (0.4, H - 0.1, T - 2 * C + 0.04), "spine", {"north": None, "south": None})]
    for k in range(4):
        y = y0 + 0.75 + k * (H - 1.5) / 3
        body.append(cube(at, (x0 - 0.09, y - 0.07, z0 - 0.07), (0.72, 0.14, T + 0.14), "cord"))
    body.append(cube(at, (x0 + 0.56, y0 + 0.02, z0 - 0.05), (0.1, H - 0.04, 0.05), "cord", {"south": None}))
    body.append(cube(at, (x0 + 0.56, y0 + 0.02, -z0), (0.1, H - 0.04, 0.05), "cord", {"north": None}))
    for sx in (0, 1):
        for sy in (0, 1):
            n = 0.8 if sx else 0.42
            body.append(cube(at, (x0 + W - n + 0.05 if sx else x0 - 0.05, y0 + H - 0.8 + 0.05 if sy else y0 - 0.05, z0 - 0.045), (n, 0.8, T + 0.09), "gold"))
    body.append(cube(at, (x0 + 1.0, y0 + H - 5.0, z0 - 0.1), (1.35, 4.4, 0.1), "label", only("north", "label")))
    ribbon = [cube(at, (0.3, y0 - 1.7, -0.05), (0.42, 1.9, 0.1), "cord"), cube(at, (0.22, y0 - 2.1, -0.13), (0.58, 0.42, 0.26), "gold"), cube(at, (0.27, y0 - 2.9, -0.08), (0.48, 0.8, 0.16), "cord")]
    mid = (x0 + 3.55, y0 + 2.0, z0 - 0.16)
    r = 1.45
    disc = [cube(at, (mid[0] - r, mid[1] - r, mid[2] - 0.12), (2 * r, 2 * r, 0), "wheel", only("north", "wheel")),
            cube(at, (mid[0] - 0.24, mid[1] - 0.24, mid[2] - 0.2), (0.48, 0.48, 0.36), "gold", {"south": None})]
    bones = [{"name": "item", "pivot": [0, 24, 0], "binding": "q.item_slot_to_bone_name(c.item_slot)"},
             {"name": "base", "parent": "item", "pivot": [cx, cy, 0]}, {"name": "tome", "parent": "base", "pivot": [cx, cy, 0], "cubes": body},
             {"name": "cord", "parent": "tome", "pivot": [0.5, y0 + 0.1, 0], "cubes": ribbon},
             {"name": "wheel", "parent": "tome", "pivot": [round(v, 3) for v in mid], "cubes": disc}]
    return {"format_version": "1.16.0", "minecraft:geometry": [{"description": {"identifier": G, "texture_width": SIZE, "texture_height": SIZE, "visible_bounds_width": 3,
                                                                                "visible_bounds_height": 3, "visible_bounds_offset": [0, 1, 0]}, "bones": bones}]}


SPIN = "-45 * (math.floor(q.life_time / 1.6) + math.clamp(math.mod(q.life_time, 1.6) * 2.2, 0, 1))"


def first_hold():
    arm, want = np.array(rot_matrix(*ARM_ROT)), np.array(rot_matrix(*SEEN))
    m = arm.T @ want
    at = arm.T @ (np.array(SEEN_AT) - ARM - np.array(ARM_POS)) + ARM
    pos = at - PIVOT - m @ np.array((0, GRIP_Y + LIFT - 24, 0))
    return [round(float(v), 3) for v in euler(m)], [round(float(v), 3) for v in (-pos[0], pos[1], pos[2])]


def animations():
    turn, move = first_hold()
    return {"format_version": "1.8.0", "animations": {
        f"{AN}.third": {"loop": True, "bones": {"item": {"position": HOLD_POS, "rotation": [HOLD_ROT, 0, 0]}, "base": {"rotation": [UPRIGHT, 0, 0]},
                                                "tome": {"position": [0.4, 0.3, -2.9], "rotation": [LOOK[0], f"math.sin(q.life_time * 60) * 5 + {LOOK[1]}", LOOK[2]]}}},
        f"{AN}.first": {"loop": True, "bones": {"item": {"position": move, "rotation": turn},
                                                "tome": {"rotation": ["math.sin(q.life_time * 70) * 1.5", "math.sin(q.life_time * 50) * 3", 0]}}},
        f"{AN}.live": {"loop": True, "bones": {"wheel": {"rotation": [0, 0, SPIN]}, "cord": {"rotation": ["math.sin(q.life_time * 110) * 7", 0, "math.sin(q.life_time * 85) * 6"]}}}}}


def icon():
    n = 32
    out = np.zeros((n, n, 4))

    def put(x, y, c):
        if 0 <= x < n and 0 <= y < n:
            out[y, x] = (*c, 255)

    def block(x0, y0, x1, y1, f):
        for y in range(y0, y1):
            for x in range(x0, x1):
                put(x, y, f(x, y))

    ink, red, gilt = [(66, 34, 46), (46, 24, 33), (32, 17, 24)], [(222, 66, 52), (176, 36, 32), (118, 22, 24)], [(255, 240, 168), (236, 192, 88), (178, 124, 44), (112, 68, 24)]
    block(8, 4, 27, 29, lambda x, y: (236, 222, 190) if (x + y) % 2 else (200, 180, 144))
    block(5, 2, 25, 27, lambda x, y: ink[0] if y < 4 or x + y < 16 else ink[1] if x + y < 38 else ink[2])
    block(5, 2, 8, 27, lambda x, y: red[0] if x == 5 else red[1] if x == 6 else red[2])
    for y in (5, 11, 17, 23):
        block(5, y, 10, y + 1, lambda x, y: (255, 232, 190))
    for cx, cy, sx, sy in ((24, 2, -1, 1), (24, 26, -1, -1), (8, 2, 1, 1), (8, 26, 1, -1)):
        for i in range(4):
            for j in range(4 - i):
                put(cx + sx * i, cy + sy * j, gilt[0] if i + j == 0 else gilt[1] if j < 2 else gilt[2])
    mx, my = 16, 14
    for dy in range(-7, 8):
        for dx in range(-7, 8):
            r, lit = math.hypot(dx, dy), -(dx * 0.6 + dy * 0.8) / max(math.hypot(dx, dy), 0.1)
            spoke = dx == 0 or dy == 0 or abs(dx) == abs(dy)
            tip = r == 7 or abs(dx) == abs(dy) == 5
            if tip or r < 1.5:
                put(mx + dx, my + dy, gilt[0] if lit > -0.5 else gilt[1])
            elif 3.9 < r < 5.1:
                put(mx + dx, my + dy, gilt[0] if lit > 0.75 else gilt[1] if lit > -0.45 else gilt[2])
            elif spoke and r < 6.5:
                put(mx + dx, my + dy, gilt[2])
    block(20, 27, 22, 31, lambda x, y: red[0] if x == 20 else red[1])
    solid = out[..., 3] > 0
    edge = np.zeros_like(solid)
    for ax, k in ((0, 1), (0, -1), (1, 1), (1, -1)):
        edge |= np.roll(solid, k, ax)
    out[edge & ~solid] = (18, 8, 10, 255)
    return Image.fromarray(out.astype(np.uint8), "RGBA")


def item():
    return {"format_version": "1.26.70", "minecraft:item": {"description": {"identifier": BOOK, "menu_category": {"category": "items"}}, "components": {
        "minecraft:icon": {"textures": {"default": f"{NS}_record"}}, "minecraft:display_name": {"value": f"item.{BOOK}.name"}, "minecraft:max_stack_size": 1,
        "minecraft:use_modifiers": {"use_duration": 0.25, "movement_modifier": 1.0}, "minecraft:cooldown": {"category": f"{NS}_record", "duration": 0.5},
        "minecraft:can_destroy_in_creative": False}}}


def attachable():
    return {"format_version": "1.10.0", "minecraft:attachable": {"description": {
        "identifier": BOOK, "materials": {"default": "entity_alphatest"}, "textures": {"default": f"textures/entity/{NS}/record"}, "geometry": {"default": G},
        "animations": {"third": f"{AN}.third", "first": f"{AN}.first", "live": f"{AN}.live"},
        "scripts": {"animate": [{"third": "!c.is_first_person"}, {"first": "c.is_first_person"}, "live"]}, "render_controllers": [f"controller.render.{NS}.record"]}}}


def write():
    img, at = atlas()
    img.save(RP / "textures" / "entity" / NS / "record.png", optimize=True)
    wjson(RP / "models" / "entity" / "record.geo.json", geometry(at), compact=True)
    wjson(RP / "animations" / "record.animation.json", animations())
    wjson(RP / "attachables" / "record.json", attachable())
    wjson(RP / "render_controllers" / "record.render_controllers.json", {"format_version": "1.8.0", "render_controllers": {
        f"controller.render.{NS}.record": {"geometry": "Geometry.default", "materials": [{"*": "Material.default"}], "textures": ["Texture.default"]}}})
    wjson(BP / "items" / "record.json", item())
    path = RP / "textures" / "items" / NS / "record.png"
    path.parent.mkdir(parents=True, exist_ok=True)
    icon().save(path)


SKIN = {"head": ((-4, 24, -4), (8, 8, 8), (206, 160, 130)), "body": ((-4, 12, -2), (8, 12, 4), (34, 32, 54)), "leftArm": ((4, 12, -2), (4, 12, 4), (40, 38, 64)),
        "rightLeg": ((-3.9, 0, -2), (4, 12, 4), (26, 24, 42)), "leftLeg": ((-0.1, 0, -2), (4, 12, 4), (24, 22, 38)), "rightArm": ((-8, 12, -2), (4, 12, 4), (40, 38, 64))}


def held(t, first=False):
    bones, tex = V.load(RP / "models" / "entity" / "record.geo.json", RP / "textures" / "entity" / NS / "record.png")
    lib = animations()["animations"]
    posed = V.pose([(lib[f"{AN}.{'first' if first else 'third'}"], t, 1.0), (lib[f"{AN}.live"], t, 1.0)], V.Env({"_q_life_time": t}))
    item = posed.pop("item")
    quads = V.faces(bones, V.bones_at(bones, posed), tex, 16)
    m, p = np.array(rot_matrix(*item["rotation"])), item["position"]
    arm, move = (np.array(rot_matrix(*ARM_ROT)), ARM_POS) if first else (np.array(rot_matrix(-20, 0, 0)), (0, 0, 0))
    out = []
    for q, n, uv, tx in quads:
        r = (q - (0, 24, 0)) @ m.T + (-p[0], p[1], p[2]) + np.array(PIVOT)
        out.append((((r - ARM) @ arm.T + ARM + move) / 16, arm @ m @ n, uv, tx))
    for name, (o, s, c) in SKIN.items():
        if first and name != "rightArm":
            continue
        flat = np.zeros((4, 4, 4), np.uint8)
        flat[...] = (*c, 255)
        b = {"name": name, "pivot": list(ARM), "cubes": [{"origin": o, "size": s, "uv": {f: {"uv": [0, 0], "uv_size": [4, 4]} for f in FACES}}]}
        put = {"rotation": ARM_ROT, "position": (-move[0], move[1], move[2])} if first else {"rotation": [-20, 0, 0]}
        out += V.faces([b], V.bones_at([b], {name: put} if name == "rightArm" else {}), flat)
    return out


def preview(path):
    views = [("in hand", (-1.5, 1.6, -2.6), (-0.3, 0.95, 0), 45), ("close", (-1.25, 1.25, -1.35), (-0.42, 0.85, -0.35), 36), ("side", (-2.7, 1.2, -0.4), (-0.3, 0.9, -0.2), 45),
             ("behind", (-1.5, 1.8, 2.2), (-0.3, 0.95, 0), 45), ("cover", (-1.5, 1.1, -0.9), (-0.42, 0.84, -0.35), 30)]
    frames = [(V.render(V.Camera(a, b, 420, 400, f), held(0.6), ss=2), n) for n, a, b, f in views]
    eye = (0, EYE / 16, 0)
    frames.append((V.render(V.Camera(eye, (0, eye[1], -1), 420, 400, 70), held(0.6, True), ss=2), "first person"))
    art = Image.open(RP / "textures" / "items" / NS / "record.png")
    pad = Image.new("RGB", (420, 400), (139, 139, 139))
    pad.paste(art.resize((384, 384), Image.NEAREST), (18, 8), art.resize((384, 384), Image.NEAREST))
    V.sheet([*frames, (pad, "icon")], 4).save(path)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    a = ap.parse_args()
    write()
    if a.preview:
        preview(a.preview)
