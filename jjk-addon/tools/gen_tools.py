#!/usr/bin/env python3
import json
import math
import random
import sys
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
BP, RP = ROOT / "behavior_pack", ROOT / "resource_pack"
TILE, ATLAS = 32, 128
GRIP_Y = 13.5
HOLD_ROT, HOLD_POS = 65.0, [0.71, 2.98, -9.6]
FIRST_POS, FIRST_ROT = [-7.0, -3.0, -2.0], [152.0, -9.0, 25.0]
PIVOT_TO_GRIP = 24 - GRIP_Y


def w(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def clamp(c):
    return tuple(max(0, min(255, int(round(v)))) for v in c)


def mix(a, b, t):
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))


def tile(kind, base, seed, accent=None):
    rnd = random.Random(seed)
    img = Image.new("RGBA", (TILE, TILE))
    px = img.load()
    light, dark = mix(base, (255, 255, 255), 0.35), mix(base, (0, 0, 0), 0.45)
    streak = [rnd.uniform(-1, 1) for _ in range(TILE)]
    for y in range(TILE):
        for x in range(TILE):
            n = rnd.uniform(-1, 1)
            if kind == "metal":
                c = mix(base, light if streak[y] > 0 else dark, abs(streak[y]) * 0.16)
                c = tuple(v + n * 7 for v in c)
            elif kind == "edge":
                c = mix(base, (255, 255, 255), 0.25 + 0.2 * math.sin(x * 0.55 + y * 0.12) ** 2)
                c = tuple(v + n * 5 for v in c)
            elif kind == "lacquer":
                band = math.cos((y % 16) / 16 * math.pi * 2)
                c = mix(base, light if band > 0 else dark, abs(band) * 0.32)
                c = tuple(v + n * 4 for v in c)
            elif kind == "wrap":
                u, v = (x + y) % 8, (x - y) % 8
                cord = min(u, 8 - u) <= 1 or min(v, 8 - v) <= 1
                c = mix(base, (0, 0, 0), 0.25) if cord else (accent or light)
                c = tuple(cc + n * 6 for cc in c)
            elif kind == "bone":
                c = mix(base, dark, 0.25 * (math.sin(y * 0.9 + streak[x] * 2) > 0.85) + (0.3 if rnd.random() < 0.02 else 0))
                c = tuple(v + n * 6 for v in c)
            elif kind == "chain":
                u = (y % 6)
                c = dark if u == 0 else (light if u in (1, 5) else base)
                c = tuple(v + n * 8 for v in c)
            elif kind == "glow":
                c = mix(base, (255, 255, 255), 0.35 + 0.35 * math.sin(x * 0.4 + y * 0.3) ** 2)
            elif kind == "cursed":
                vein = math.sin(x * 0.7 + math.sin(y * 0.5) * 2.5)
                c = mix(dark, accent or light, max(0, vein) ** 3)
                c = tuple(v + n * 5 for v in c)
            else:
                c = tuple(v + n * 6 for v in base)
            px[x, y] = clamp(c) + (255,)
    return img


def box(o, s, m):
    return {"o": [float(v) for v in o], "s": [float(v) for v in s], "m": m}


def ring_yz(z0, r, t, th, m):
    return [box((-th / 2, r - t, z0), (th, t, 2 * r), m), box((-th / 2, -r, z0), (th, t, 2 * r), m),
            box((-th / 2, -r, z0 + 2 * r - t), (th, 2 * r, t), m)]


def playful_cloud():
    out = []
    z = 4.0
    for i in range(3):
        z0 = z - 12.0
        out += [box((-0.85, -0.85, z0), (1.7, 1.7, 12), "lacquer"),
                box((-1.05, -1.05, z0 - 0.3), (2.1, 2.1, 0.9), "gold"), box((-1.05, -1.05, z - 0.6), (2.1, 2.1, 0.9), "gold"),
                box((-0.95, -0.95, z0 + 5.4), (1.9, 1.9, 1.2), "dark")]
        if i == 0:
            out.append(box((-0.95, -0.95, -1.6), (1.9, 1.9, 4.2), "wrap"))
        if i < 2:
            out += [box((-0.25, -0.55, z0 - 1.5), (0.5, 1.1, 1.4), "chain"), box((-0.55, -0.25, z0 - 2.5), (1.1, 0.5, 1.4), "chain")]
        z = z0 - 2.8
    return out


def dragon_bone():
    out = [box((-0.8, -0.8, -1.5), (1.6, 1.6, 9), "wrap"), box((-1.1, -1.1, 7.3), (2.2, 2.2, 1.3), "bone"),
           box((-1.2, -2.7, -3.0), (2.4, 5.8, 1.5), "bone"), box((-1.0, 3.0, -2.8), (2.0, 0.9, 1.1), "bone"),
           box((-1.0, -3.5, -2.8), (2.0, 0.9, 1.1), "bone"),
           box((-0.45, -1.0, -27), (0.9, 2.6, 24), "steel"), box((-0.3, -2.3, -26), (0.6, 1.3, 23), "edge"),
           box((-0.5, 0.2, -24), (1.0, 0.5, 19), "dark"),
           box((-0.4, -2.0, -29), (0.8, 2.8, 2.0), "edge"), box((-0.3, -1.5, -30.4), (0.6, 1.6, 1.4), "edge")]
    for i in range(6):
        z0 = -5.0 - i * 3.7
        out.append(box((-0.6, 1.5, z0 - 2.5), (1.2, 1.1, 2.5), "bone"))
        out.append(box((-0.35, 2.6, z0 - 1.8), (0.7, 0.8 if i % 2 else 1.2, 1.1), "bone"))
    return out


def inverted_spear():
    out = [box((-0.75, -0.75, -1.6), (1.5, 1.5, 9.5), "wrap"), box((-0.85, -0.85, 7.6), (1.7, 1.7, 0.8), "steel")]
    out += ring_yz(8.4, 1.3, 0.45, 0.7, "steel")
    out += [box((-0.9, -0.9, -2.3), (1.8, 1.8, 0.8), "dark"),
            box((-0.5, -1.4, -3.1), (1.0, 5.0, 0.9), "steel"),
            box((-0.45, 2.9, -5.3), (0.9, 0.7, 2.3), "steel"), box((-0.4, 2.2, -6.7), (0.8, 0.8, 1.5), "steel"),
            box((-0.35, 1.6, -7.5), (0.7, 0.7, 0.9), "edge"),
            box((-0.45, -2.2, -4.3), (0.9, 0.9, 1.4), "steel"),
            box((-0.35, -0.5, -19.2), (0.7, 1.0, 16.1), "steel"),
            box((-0.2, -1.15, -18.2), (0.4, 2.3, 15.1), "edge"),
            box((-0.25, -0.7, -20.3), (0.5, 1.4, 1.2), "edge"), box((-0.18, -0.3, -21.3), (0.36, 0.6, 1.0), "edge"),
            box((-0.38, -0.25, -11), (0.76, 0.5, 5), "cursed")]
    return out


def split_soul_katana():
    return [box((-0.8, -0.9, -1.5), (1.6, 1.8, 8.5), "wrap"), box((-0.9, -1.0, 7.0), (1.8, 2.0, 0.8), "dark"),
            box((-0.9, -1.0, -1.9), (1.8, 2.0, 0.5), "gold"), box((-1.6, -2.1, -2.5), (3.2, 4.2, 0.6), "dark"),
            box((-0.45, -0.9, -3.3), (0.9, 1.8, 0.9), "gold"),
            box((-0.3, 0.0, -30), (0.6, 0.95, 26.8), "steel"), box((-0.22, -0.95, -30), (0.44, 0.95, 26.8), "edge"),
            box((-0.34, 0.25, -28), (0.68, 0.3, 22), "glow"),
            box((-0.28, -0.6, -31.5), (0.56, 1.4, 1.5), "edge"), box((-0.22, -0.1, -32.6), (0.44, 0.8, 1.1), "edge")]


def chain_of_a_thousand_miles():
    out = [box((-0.7, -0.7, -2.0), (1.4, 1.4, 4.0), "wrap"),
           box((-1.2, 0.6, -1.6), (2.4, 0.5, 3.2), "chain"), box((-1.2, -1.1, -1.6), (2.4, 0.5, 3.2), "chain"),
           box((-1.3, -1.1, 1.4), (2.6, 2.2, 0.5), "chain")]
    y = -0.9
    for i in range(6):
        out.append(box((-0.25, y - 1.7, -0.55), (0.5, 1.7, 1.1), "chain") if i % 2 == 0 else
                   box((-0.55, y - 1.7, -0.25), (1.1, 1.7, 0.5), "chain"))
        y -= 1.35
    out += [box((-0.75, y - 2.6, -0.75), (1.5, 2.6, 1.5), "steel"), box((-0.45, y - 4.0, -0.45), (0.9, 1.4, 0.9), "edge"),
            box((-0.9, y - 0.4, -0.9), (1.8, 0.5, 1.8), "dark")]
    return out


def slaughter_demon():
    out = [box((-0.65, -0.7, -1.2), (1.3, 1.4, 6.0), "wrap"), box((-0.75, -0.8, 4.6), (1.5, 1.6, 0.7), "dark")]
    out += ring_yz(5.3, 1.1, 0.4, 0.6, "steel")
    out += [box((-1.3, -1.3, -2.0), (2.6, 2.6, 0.7), "dark"),
            box((-0.25, -0.8, -12.0), (0.5, 1.9, 10.0), "steel"), box((-0.18, -1.35, -11.4), (0.36, 0.6, 9.4), "edge"),
            box((-0.22, -1.0, -13.3), (0.44, 1.5, 1.3), "edge"), box((-0.16, -0.9, -14.4), (0.32, 0.9, 1.1), "edge"),
            box((-0.3, -0.1, -8.0), (0.6, 0.5, 3.0), "cursed")]
    for z in (-4.2, -6.2, -8.2):
        out.append(box((-0.2, 1.1, z), (0.4, 0.45, 0.8), "steel"))
    return out


TOOLS = {
    "playful_cloud": dict(name="Playful Cloud", damage=9, lore="A three-section staff: pure physical force", carry="shoulder", rest=26,
                          mats={"lacquer": ("lacquer", (168, 30, 36)), "gold": ("metal", (214, 170, 74)), "dark": ("metal", (54, 44, 44)),
                                "wrap": ("wrap", (34, 18, 20), (130, 40, 44)), "chain": ("chain", (118, 118, 126))},
                          cubes=playful_cloud),
    "dragon_bone": dict(name="Dragon-Bone", damage=8, lore="Stores the impact of every blow you take", carry="shoulder", rest=30,
                        mats={"steel": ("metal", (120, 126, 136)), "edge": ("edge", (206, 214, 224)), "bone": ("bone", (228, 216, 188)),
                              "dark": ("metal", (44, 46, 54)), "wrap": ("wrap", (60, 40, 28), (150, 112, 70))},
                        cubes=dragon_bone),
    "inverted_spear_of_heaven": dict(name="Inverted Spear of Heaven", damage=8, lore="Forcibly nullifies any cursed technique it touches",
                                     carry="shoulder", rest=30,
                                     mats={"steel": ("metal", (150, 156, 168)), "edge": ("edge", (222, 228, 238)), "dark": ("metal", (38, 36, 46)),
                                           "wrap": ("wrap", (26, 24, 40), (206, 200, 226)), "cursed": ("cursed", (70, 40, 110), (190, 120, 255))},
                                     cubes=inverted_spear),
    "split_soul_katana": dict(name="Split Soul Katana", damage=11, lore="Cuts the soul directly, ignoring the body's toughness", carry="shoulder", rest=30,
                              mats={"steel": ("metal", (178, 184, 196)), "edge": ("edge", (230, 236, 246)), "glow": ("glow", (130, 210, 255)),
                                    "dark": ("metal", (28, 26, 34)), "wrap": ("wrap", (24, 24, 40), (226, 226, 236)), "gold": ("metal", (196, 160, 82))},
                              cubes=split_soul_katana),
    "chain_of_a_thousand_miles": dict(name="Chain of a Thousand Miles", damage=7, lore="A chain with no end: it reaches as far as you need",
                                      carry="chain", rest=90,
                                      mats={"chain": ("chain", (122, 124, 134)), "steel": ("metal", (150, 154, 166)), "edge": ("edge", (220, 226, 234)),
                                            "dark": ("metal", (40, 40, 48)), "wrap": ("wrap", (52, 38, 30), (140, 110, 80))},
                                      cubes=chain_of_a_thousand_miles),
    "slaughter_demon": dict(name="Slaughter Demon", damage=8, lore="A cursed knife: quick, and it bites deep", carry="low", rest=240,
                            mats={"steel": ("metal", (156, 160, 170)), "edge": ("edge", (224, 228, 236)), "dark": ("metal", (32, 28, 34)),
                                  "wrap": ("wrap", (110, 22, 30), (36, 20, 24)), "cursed": ("cursed", (60, 20, 50), (220, 60, 120))},
                            cubes=slaughter_demon),
}
CARRY_ANIM = {"shoulder": "carry_shoulder", "chain": "carry_chain", "low": "carry_low"}


def held(c):
    ox, oy, oz = c["o"]
    sx, sy, sz = c["s"]
    return [round(ox, 3), round(GRIP_Y - oz - sz, 3), round(oy, 3)], [round(sx, 3), round(sz, 3), round(sy, 3)]


def face_dims(size):
    sx, sy, sz = size
    return {"north": (sx, sy), "south": (sx, sy), "east": (sz, sy), "west": (sz, sy), "up": (sx, sz), "down": (sx, sz)}


def build(tid):
    t = TOOLS[tid]
    rnd = random.Random(f"tool-{tid}")
    tex = Image.new("RGBA", (ATLAS, ATLAS), (0, 0, 0, 0))
    slots = {}
    for i, (name, spec) in enumerate(t["mats"].items()):
        kind, base = spec[0], spec[1]
        accent = spec[2] if len(spec) > 2 else None
        u, v = (i % 4) * TILE, (i // 4) * TILE
        tex.paste(tile(kind, base, f"{tid}-{name}", accent), (u, v))
        slots[name] = (u, v)
    cubes = []
    for c in t["cubes"]():
        origin, size = held(c)
        u0, v0 = slots[c["m"]]
        uv = {}
        for face, (fw, fh) in face_dims(size).items():
            fw, fh = min(fw, TILE), min(fh, TILE)
            du = rnd.randint(0, max(0, int(TILE - math.ceil(fw))))
            dv = rnd.randint(0, max(0, int(TILE - math.ceil(fh))))
            uv[face] = {"uv": [u0 + du, v0 + dv], "uv_size": [round(fw, 3), round(fh, 3)]}
        cubes.append({"origin": origin, "size": size, "uv": uv, "m": c["m"]})
    return tex, cubes


def geometry(tid, cubes):
    return {"format_version": "1.16.0", "minecraft:geometry": [{
        "description": {"identifier": f"geometry.jjk.tool_{tid}", "texture_width": ATLAS, "texture_height": ATLAS,
                        "visible_bounds_width": 6, "visible_bounds_height": 6, "visible_bounds_offset": [0, 1.5, 0]},
        "bones": [{"name": "tool", "pivot": [0, 24, 0], "binding": "q.item_slot_to_bone_name(c.item_slot)",
                   "cubes": [{k: c[k] for k in ("origin", "size", "uv")} for c in cubes]}]}]}


def hold_pose(rot_x):
    c0, s0 = math.cos(math.radians(HOLD_ROT)), math.sin(math.radians(HOLD_ROT))
    grip = [HOLD_POS[0], 24 - PIVOT_TO_GRIP * c0 + HOLD_POS[1], PIVOT_TO_GRIP * s0 + HOLD_POS[2]]
    c, s = math.cos(math.radians(rot_x)), math.sin(math.radians(rot_x))
    return {"position": [round(grip[0], 3), round(grip[1] - 24 + PIVOT_TO_GRIP * c, 3), round(grip[2] - PIVOT_TO_GRIP * s, 3)],
            "rotation": [rot_x, 0.0, 0.0]}


def sway_pose(rot_x, amp, speed):
    c0, s0 = math.cos(math.radians(HOLD_ROT)), math.sin(math.radians(HOLD_ROT))
    grip = [HOLD_POS[0], 24 - PIVOT_TO_GRIP * c0 + HOLD_POS[1], PIVOT_TO_GRIP * s0 + HOLD_POS[2]]
    a = f"({rot_x} + {amp} * math.sin(q.anim_time * {speed}))"
    return {"position": [round(grip[0], 3), f"{grip[1] - 24:.3f} + {PIVOT_TO_GRIP} * math.cos{a}",
                         f"{grip[2]:.3f} - {PIVOT_TO_GRIP} * math.sin{a}"],
            "rotation": [a, 0.0, f"{amp * 0.4} * math.cos(q.anim_time * {speed * 0.8})"]}


def hold_of(tid):
    return hold_pose(90.0) if TOOLS[tid]["carry"] == "chain" else hold_pose(HOLD_ROT)


def rot_x(deg, p):
    c, s_ = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return (p[0], p[1] * c + p[2] * s_, -p[1] * s_ + p[2] * c)


GRIP_AT = (-HOLD_POS[0], -PIVOT_TO_GRIP * math.cos(math.radians(HOLD_ROT)) + HOLD_POS[1],
           PIVOT_TO_GRIP * math.sin(math.radians(HOLD_ROT)) + HOLD_POS[2])


SWING_FADE = "v.is_first_person ? 0.0 : 1.0 - math.clamp(v.attack_time * 6.0, 0.0, 1.0)"
BREATH = "math.sin(q.anim_time * 120.0)"
CARRY = {
    "shoulder": {"rightArm": [-70, -8, 0], "leftArm": [3, 0, -5], "head": [2, -8, 0], "body": [0, -6, 0]},
    "chain": {"rightArm": [-16, 0, 7], "leftArm": [4, 0, -5], "head": [4, 4, 0]},
    "low": {"rightArm": [-26, 12, 14], "leftArm": [-24, -12, -10], "body": [0, -8, 0], "head": [-2, 8, 0]},
}


def tilt_of(tid):
    t = TOOLS[tid]
    return 0.0 if t["carry"] == "chain" else float(t["rest"]) - HOLD_ROT


def carry_anim(tid):
    t = TOOLS[tid]
    bones = {}
    for bone, (x, y, z) in CARRY[t["carry"]].items():
        b = 1.5 if bone in ("rightArm", "leftArm") else 0.6
        bones[bone] = {"rotation": [f"{x} + {b} * {BREATH}", y, z]}
    if t["carry"] == "chain":
        bones["rightItem"] = {"rotation": ["9.0 * math.sin(q.anim_time * 160.0)", 0.0, "3.6 * math.cos(q.anim_time * 128.0)"]}
    else:
        tilt = tilt_of(tid)
        moved = rot_x(tilt, GRIP_AT)
        d = [GRIP_AT[i] - moved[i] for i in range(3)]
        bones["rightItem"] = {"rotation": [round(tilt, 2), 0.0, 0.0], "position": [round(-d[0], 3), round(d[1], 3), round(d[2], 3)]}
    return {"loop": True, "blend_weight": SWING_FADE, "bones": bones}


def animations():
    A = {"animation.jjk.tool.first_person": {"loop": True, "bones": {"tool": {"position": FIRST_POS, "rotation": FIRST_ROT}}},
         "animation.jjk.carry.clear": {"animation_length": 0.05, "bones": {"rightArm": {"rotation": [0, 0, 0]}}}}
    for tid in TOOLS:
        A[f"animation.jjk.tool.{tid}.hold"] = {"loop": True, "bones": {"tool": hold_of(tid)}}
        A[f"animation.jjk.carry.{tid}"] = carry_anim(tid)
    return {"format_version": "1.10.0", "animations": A}


def attachable(tid):
    return {"format_version": "1.10.0", "minecraft:attachable": {"description": {
        "identifier": f"jjk:{tid}",
        "materials": {"default": "entity_alphatest", "enchanted": "entity_alphatest_glint"},
        "textures": {"default": f"textures/models/jjk/tools/{tid}", "enchanted": "textures/misc/enchanted_item_glint"},
        "geometry": {"default": f"geometry.jjk.tool_{tid}"},
        "animations": {"hold": f"animation.jjk.tool.{tid}.hold", "first": "animation.jjk.tool.first_person"},
        "scripts": {"animate": [{"hold": "!c.is_first_person && c.item_slot == 'main_hand'"},
                                {"first": "c.is_first_person && c.item_slot == 'main_hand'"}]},
        "render_controllers": ["controller.render.item_default"]}}}


def icon(tid, tex, cubes, size=32, ss=4):
    S = size * ss
    px = tex.load()
    rects = []
    for c in cubes:
        (ox, oy, oz), (sx, sy, sz) = c["origin"], c["size"]
        dz0, dz1 = GRIP_Y - (oy + sy), GRIP_Y - oy
        dy0, dy1 = oz, oz + sz
        rects.append((ox + sx, sx, dy0, dy1, dz0, dz1, c["uv"]["east"]))
    proj = lambda y, z: ((-z - y) / math.sqrt(2), (z - y) / math.sqrt(2))
    pts = [proj(y, z) for (_, _, y0, y1, z0, z1, _) in rects for y in (y0, y1) for z in (z0, z1)]
    minx, maxx = min(p[0] for p in pts), max(p[0] for p in pts)
    miny, maxy = min(p[1] for p in pts), max(p[1] for p in pts)
    k = (size - 3) * ss / max(maxx - minx, maxy - miny)
    cx, cy = (minx + maxx) / 2, (miny + maxy) / 2
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    out = img.load()
    for (xmax, sx, y0, y1, z0, z1, uv) in sorted(rects, key=lambda r: (r[0], -r[1])):
        corners = [proj(y, z) for y in (y0, y1) for z in (z0, z1)]
        bx0 = int((min(p[0] for p in corners) - cx) * k + S / 2) - 1
        bx1 = int((max(p[0] for p in corners) - cx) * k + S / 2) + 2
        by0 = int((min(p[1] for p in corners) - cy) * k + S / 2) - 1
        by1 = int((max(p[1] for p in corners) - cy) * k + S / 2) + 2
        (u, v), (uw, vh) = uv["uv"], uv["uv_size"]
        for X in range(max(0, bx0), min(S, bx1)):
            for Y in range(max(0, by0), min(S, by1)):
                a = (X + 0.5 - S / 2) / k + cx
                b = (Y + 0.5 - S / 2) / k + cy
                y = -(a + b) / math.sqrt(2)
                z = (b - a) / math.sqrt(2)
                if not (y0 <= y <= y1 and z0 <= z <= z1):
                    continue
                tu = u + min(uw - 1e-3, (y - y0) / max(1e-6, y1 - y0) * uw) if uw > 0 else u
                tv = v + min(vh - 1e-3, (z - z0) / max(1e-6, z1 - z0) * vh) if vh > 0 else v
                r, g, bb, _ = px[min(ATLAS - 1, int(tu)), min(ATLAS - 1, int(tv))]
                shade = 1.08 if sx < 0.7 else 1.0
                out[X, Y] = clamp((r * shade, g * shade, bb * shade)) + (255,)
    small = img.resize((size, size), Image.BOX)
    sp = small.load()
    for x in range(size):
        for y in range(size):
            r, g, b, a = sp[x, y]
            sp[x, y] = (r, g, b, 255) if a > 100 else (0, 0, 0, 0)
    res = small.copy()
    rp = res.load()
    for x in range(size):
        for y in range(size):
            if sp[x, y][3] == 0 and any(0 <= x + dx < size and 0 <= y + dy < size and sp[x + dx, y + dy][3] > 0
                                        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                rp[x, y] = (16, 14, 22, 255)
    return res


def item_json(tid):
    t = TOOLS[tid]
    return {"format_version": "1.21.60", "minecraft:item": {
        "description": {"identifier": f"jjk:{tid}", "menu_category": {"category": "equipment"}},
        "components": {
            "minecraft:icon": {"textures": {"default": f"jjk_{tid}"}},
            "minecraft:display_name": {"value": f"§e{t['name']}§r\n§8Cursed Tool\n§7{t['lore']}\n§8Right-click: its art · Sneak + right-click: its second art"},
            "minecraft:max_stack_size": 1, "minecraft:can_destroy_in_creative": False,
            "minecraft:use_modifiers": {"use_duration": 0.25, "movement_modifier": 1.0}, "minecraft:use_animation": "none",
            "minecraft:hand_equipped": True, "minecraft:damage": t["damage"],
            "minecraft:durability": {"max_durability": 9999},
            "minecraft:enchantable": {"slot": "sword", "value": 14},
            "minecraft:cooldown": {"category": f"jjk_{tid}", "duration": 0.1}}}}


def main():
    built = {}
    for tid in TOOLS:
        tex, cubes = build(tid)
        built[tid] = (tex, cubes)
        (RP / "textures" / "models" / "jjk" / "tools").mkdir(parents=True, exist_ok=True)
        tex.save(RP / "textures" / "models" / "jjk" / "tools" / f"{tid}.png")
        w(RP / "models" / "entity" / f"tool_{tid}.geo.json", geometry(tid, cubes))
        w(RP / "attachables" / f"tool_{tid}.json", attachable(tid))
        w(BP / "items" / f"{tid}.json", item_json(tid))
        icon(tid, tex, cubes).save(RP / "textures" / "items" / "jjk" / f"{tid}.png")
    w(RP / "animations" / "tools.animation.json", animations())
    (RP / "animation_controllers" / "tools.animation_controllers.json").unlink(missing_ok=True)
    print(f"Cursed tools: {len(TOOLS)} models, attachables, items and icons.")
    return built


if __name__ == "__main__":
    main()
    if "--preview" in sys.argv:
        import tool_preview
        tool_preview.main(sys.argv[sys.argv.index("--preview") + 1])
