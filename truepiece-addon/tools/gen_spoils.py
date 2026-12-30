#!/usr/bin/env python3
import math
from functools import lru_cache

import numpy as np

import gen_kizaru as GK
import kaido_human as KH
import seiryu_dragon as SD
from gen_blades import FP_ARM_REST, FP_POS_REST, euler_of, mmul, transpose, view_point
from tp_kit import BP, ITEM_FORMAT, RP, bone_transforms, rot_matrix, save, wjson
from tp_sculpt import INDEX, Blob, Model, Sheet, col, ease, lerp, noise, portrait, tones

U = 0.25
PX = 1 / U
WAIST = 13.4
FLARE = 7.0
HANG = 3.0
OPEN = 48
HOOK = (0.0, 24.6, 2.6)
GRIP_AT = (-6.0, 12.0, 0.0)
HELD = 0.46
DROP = 0.6
DROP_SCALE = 1.0
DROP_LOW = 2.2
FP_SPOT, FP_TURN = (8.6, -1.0, 17.0), (0.0, 205.0, 0.0)
PROTECTION = 8
ENCHANT = 10
WHITE = GK.COAT
GOLD = GK.CUFF_GOLD
INNER = GK.LINING
SEI, GI = (3.9, 23.35), (3.9, 12.45)
GLYPH = 7.9

SPOILS = {
    "kizaru_coat": {"name": "§eAdmiral Kizaru's Coat", "title": "Admiral Kizaru's Coat", "from": "Admiral Kizaru"},
    "kaido_coat": {"name": "§5Kaido's Coat", "title": "Kaido's Coat", "from": "Kaido of the Beasts"},
}


def around(P):
    return np.arctan2(P[:, 0], P[:, 2] + 3.0)


def pleats(P, count, seed, bend=0.07):
    a = around(P)
    return np.mod(a * count + bend * np.sin(P[:, 1] * 0.12 + a * 4) + (noise(P, 11, seed) - 0.5) * 0.22, 1.0)


def cloth(pal, lining, seed, fold=0.55, count=2.6, inner=("north",)):
    def f(t):
        P = t.P
        s = pleats(P, count, seed)
        low = np.clip((52 - P[:, 1]) / 50, 0, 1)
        k = fold * (0.35 + 0.65 * low)
        c = lerp(np.tile(col(pal["base"]), (len(P), 1)), col(pal["shade"]), k * ease(np.abs(s - 0.5) * 2) ** 2)
        c = np.where((s > 0.93)[:, None], lerp(c, col(pal["deep"]), 0.55 * fold + 0.1), c)
        side = np.where((t.F == INDEX["east"]) | (t.F == INDEX["west"]), 0.95, 1.0)
        side = np.where(t.F == INDEX["down"], 0.8, side)
        c = c * (side * (1 + (noise(P, 1.6, seed + 1) - 0.5) * 0.03))[:, None]
        hid = np.isin(t.F, [INDEX[n] for n in inner])
        l = lerp(np.tile(col(lining["base"]), (len(P), 1)), col(lining["dark"]), 0.6 * ease(np.abs(s - 0.5) * 2) ** 2)
        return np.where(hid[:, None], l, c)
    return f


def inked(paint, name, spot):
    drop = GK.KANJI[name]
    x0, y1 = spot[0] * PX, spot[1] * PX
    size = GLYPH * PX

    def f(t):
        c = paint(t)
        on = t.F == INDEX["south"]
        u, v = (x0 - t.P[:, 0]) / size, (y1 - t.P[:, 1]) / size
        hit = np.zeros(len(u))
        for du in (-0.3, 0.0, 0.3):
            for dv in (-0.3, 0.0, 0.3):
                x, y = u + du / t.W * 44 / size, v + dv / t.H * 44 / size
                d = np.full(len(u), 9.0)
                for (ax, ay), (bx, by) in drop[2]:
                    ex, ey = bx - ax, by - ay
                    k = np.clip(((x - ax) * ex + (y - ay) * ey) / (ex * ex + ey * ey), 0, 1)
                    d = np.minimum(d, np.hypot(x - ax - k * ex, y - ay - k * ey))
                hit += d < drop[1]
        return np.where((on & (hit > 0))[:, None], lerp(c, col(GK.INK), np.minimum(1, hit / 6)), c)
    return f


def gold(t):
    y = np.mod(t.P[:, 1], 9.0)
    c = lerp(np.tile(col(GOLD["base"]), (len(y), 1)), col(GOLD["light"]), 0.6 * (t.F == INDEX["up"]) + 0.35 * noise(t.P, 5, 3))
    edge = (t.B < 0.12) | (t.B > 0.88)
    c = np.where((edge & (t.F < 4))[:, None], col(GOLD["dark"]), c)
    return np.where((t.F == INDEX["down"])[:, None], col(INNER["dark"]) * 0.8, c)


def fur(seed, ragged=False):
    pal = KH.PLUME

    def f(t):
        P = t.P
        s = np.mod((P[:, 0] + P[:, 2]) * 0.34 + 0.5 * np.sin(P[:, 1] * 0.5 + P[:, 0] * 0.3) + noise(P, 3.4, seed), 1.0)
        v = 0.62 - 0.3 * np.abs(s - 0.4) + 0.12 * (t.F == INDEX["up"]) - 0.2 * (t.F == INDEX["down"]) - 0.16 * t.B * (t.F < 4)
        c = tones(pal, v)
        c = np.where((s > 0.9)[:, None], lerp(c, col(pal["shade"]), 0.7), c)
        if not ragged:
            return c
        cut = (t.F < 4) & (t.B > 0.62 + 0.36 * np.abs(np.mod(s * 2, 1.0) - 0.5) * 2)
        return np.concatenate([c, np.where(cut, 0, 255)[:, None]], 1)
    return f


class Tailor:
    def __init__(self, g):
        self.g = g

    def box(self, bone, lo, hi, paint, dens=1.25, sx=-1, **kw):
        lo, hi = [v * PX for v in lo], [v * PX for v in hi]
        if sx > 0:
            lo[0], hi[0] = -hi[0], -lo[0]
        self.g.box(bone, lo, [b - a for a, b in zip(lo, hi)], paint, dens=dens, **kw)

    def pair(self, bone, lo, hi, paint, **kw):
        for sx, tag in ((-1, "r"), (1, "l")):
            self.box(bone.format(tag), lo, hi, paint, sx=sx, **kw)


def rig(ident):
    g = Model(ident, 1.25, (3.5, 3), (0, 1, 0))
    g.probe = 0.2
    up = lambda *v: tuple(x * PX for x in v)
    g.bone("body", None, up(0, 24, 0))
    g.bone("rightArm", None, up(-5, 22, 0))
    g.bone("leftArm", None, up(5, 22, 0))
    g.bone("shell", "body", up(0, 24, 0))
    g.bone("skirt", "shell", up(0, WAIST, 2.6), (HANG, 0, 0))
    g.bone("skirt_r", "skirt", up(-4.9, WAIST, 2.6), (0, 0, FLARE))
    g.bone("skirt_l", "skirt", up(4.9, WAIST, 2.6), (0, 0, -FLARE))
    g.bone("wing_r", "skirt_r", up(-5.0, WAIST, 2.6))
    g.bone("wing_l", "skirt_l", up(5.0, WAIST, 2.6))
    g.bone("sleeve_r", "rightArm", up(-5, 22, 0))
    g.bone("sleeve_l", "leftArm", up(5, 22, 0))
    return g, Tailor(g)


def shell(s, back, side, front, hem, low):
    s.box("shell", (-4.75, 13.2, 2.3), (4.75, 24.5, 2.95), back[0], dens=2.0)
    s.pair("shell", (-4.86, 13.25, -2.55), (-4.2, 24.4, 2.35), side)
    s.pair("shell", (-4.62, 13.42, -2.95), (front, 24.3, -2.3), side)
    s.box("skirt", (-5.0, hem, 2.5), (5.0, WAIST + 0.2, 3.1), back[1], dens=2.0)
    s.pair("wing_{}", (-5.25, hem + 0.35, -2.7), (-4.6, WAIST + 0.1, 2.55), low)
    s.pair("skirt_{}", (-5.2, hem + 0.3, 2.35), (-2.4, WAIST - 0.1, 2.9), low)


def kizaru_coat():
    g, s = rig("geometry.truepiece.spoil_kizaru_coat")
    outer = cloth(WHITE, INNER, 21)
    calm = cloth(WHITE, INNER, 22, 0.3, 2.2)
    side = cloth(WHITE, INNER, 23, 0.5, inner=())
    edge = cloth(WHITE, INNER, 24, 0.6, inner=("south",))
    lapel = cloth(INNER | {"shade": INNER["dark"], "deep": INNER["dark"]}, INNER, 25, 0.4, inner=())
    shell(s, (inked(calm, "coat_sei", SEI), inked(calm, "coat_gi", GI)), edge, -2.4, 2.2, outer)
    s.pair("wing_{}", (-5.2, 2.6, -3.1), (-3.5, WAIST, -2.55), edge)
    s.pair("shell", (-3.5, 20.1, -3.25), (-1.9, 24.6, -2.4), lapel)
    s.pair("shell", (-3.1, 16.2, -3.2), (-2.2, 20.2, -2.45), lapel)
    sleeves = cloth(WHITE, INNER, 26, 0.6, 3.4, inner=())
    s.pair("sleeve_{}", (-8.75, 15.3, -2.8), (-3.5, 24.75, 2.8), sleeves)
    s.pair("sleeve_{}", (-8.95, 15.4, -3.06), (-3.35, 18.7, 3.06), sleeves)
    s.pair("sleeve_{}", (-8.2, 24.6, -2.35), (-4.1, 25.3, 2.35), sleeves)
    s.pair("sleeve_{}", (-9.15, 13.55, -3.24), (-3.2, 15.6, 3.24), gold)
    return g


CAP = Blob((-24.6, 99.0, 0.6), (13.0, 6.2, 14.4), (0, 0, 14), tag="cap")
RUFF = [b for b in KH.RUFF if abs(b.c[0]) > 12.2 or b.c[2] > 0] + [Blob((sx * 13.2, 94.6, -8.6), (7.4, 5.4, 5.2), (0, 0, sx * 38), tag=f"end{sx}") for sx in (-1, 1)]
TRIM = Blob((-24.8, 69.6, 0), (14.8, 5.6, 15.4), tag="trim")


def kaido_coat():
    g, s = rig("geometry.truepiece.spoil_kaido_coat")
    lining = {"base": KH.LINING["base"], "dark": KH.LINING["shade"]}
    outer = cloth(KH.COAT, lining, 31, 0.9, 3.0)
    side = cloth(KH.COAT, lining, 32, 0.85, inner=("south",))
    shell(s, (outer, outer), side, -3.03, 2.9, outer)
    hem = fur(33, True)
    s.box("skirt", (-5.15, 1.2, 2.24), (5.15, 4.0, 3.32), hem, dens=1.6)
    s.pair("wing_{}", (-5.42, 1.55, -2.85), (-4.42, 4.2, 2.7), hem, dens=1.6)
    s.pair("skirt_{}", (-5.36, 1.5, 2.12), (-2.33, 4.12, 3.21), hem, dens=1.6)
    sleeves = cloth(KH.COAT, lining, 34, 0.9, 3.4, inner=())
    s.pair("sleeve_{}", (-8.81, 17.3, -2.55), (-3.56, 24.6, 2.55), sleeves)
    for sx, tag in ((-1, "r"), (1, "l")):
        cap, trim = (b if sx < 0 else b.mirror() for b in (CAP, TRIM))
        g.loft(f"sleeve_{tag}", [cap], 91, 107, KH.cloth(KH.COAT, [cap], 10, 0.5), step=2.6, cost=5.0, most=4, least=1.0, phase=0.166, **KH.FINE)
        g.loft(f"sleeve_{tag}", [trim], 64, 76, KH.plume_paint([trim]), step=2.6, cost=5.0, most=4, least=1.0, phase=0.083, **KH.FINE)
    g.loft("shell", RUFF, 88, 112, KH.plume_paint(RUFF), step=2.6, cost=5.0, most=5, least=1.0, phase=KH.PHASE["ruff"], **KH.FINE)
    for k, a in enumerate((-125, -105, -85, -65, 65, 85, 105, 125)):
        r = math.radians(a)
        y = float(np.interp(abs(a), list(KH.RUFF_ARC), list(KH.RUFF_ARC.values()))) + 1.2
        at = (24.0 * math.sin(r), y, 5.0 + 21.0 * math.cos(r))
        g.bone(f"plume{k}", "shell", at, (-40 + 10 * math.cos(r), a, 0))
        SD.card(g, f"plume{k}", at, 13, 0, 17, KH.PLUME_CARDS[k % 2], ("plume", k % 2), dens=1.6)
    return g


MAKERS = {"kizaru_coat": kizaru_coat, "kaido_coat": kaido_coat}
ARMS_OUT = {"rightArm": (0, 0, 9), "leftArm": (0, 0, -9)}


def replica(g, src, prefix, parent, k, at):
    spot = lambda p: [at[i] * PX + (p[i] - HOOK[i] * PX) * k for i in range(3)]
    for b in src.bones:
        g.bone(prefix + b["name"], prefix + b["parent"] if b.get("parent") else parent, spot(b["pivot"]), b.get("rotation") or ARMS_OUT.get(b["name"]))
    part = Model("part")
    part.items = [dict(it) for it in src.items]
    offset = [at[i] * PX - HOOK[i] * PX * k for i in range(3)]
    g.stamp(part, offset, k, names={b["name"]: prefix + b["name"] for b in src.bones})


def worn_model(sid):
    src = MAKERS[sid]()
    for i, it in enumerate(src.items):
        it["share"] = it["share"] or ("cut", i)
    g = Model(src.ident, src.dens, src.bounds, src.offset)
    g.probe = src.probe
    for b in src.bones:
        g.bone(b["name"], b.get("parent"), b["pivot"], b.get("rotation"))
    g.items = [dict(it) for it in src.items]
    g.bone("rightItem", None, (-6 * PX, 15 * PX, 1 * PX))
    g.bone("held", "rightItem", [v * PX for v in GRIP_AT])
    replica(g, src, "h_", "held", HELD, GRIP_AT)
    return src, g


def drop_model(sid, src):
    g = Model(f"geometry.truepiece.drop_{sid}", src.dens, (2, 2), (0, 0.5, 0))
    g.probe = src.probe
    top = DROP_LOW + (HOOK[1] - 2.0) * DROP
    g.bone("root", None, (0, 0, 0))
    g.bone("obj", "root", (0, top * PX * 0.5, 0))
    replica(g, src, "", "obj", DROP, (0.0, top, 0.8))
    return g


@lru_cache(maxsize=None)
def built(sid):
    src, worn = worn_model(sid)
    models = [m.shrunk(U) for m in (worn, drop_model(sid, src))]
    sheet = Sheet(((256, 256), (512, 256), (512, 512), (1024, 512))).add(*models).bake()
    return sheet, models[0], models[1]


WALK = "math.clamp(q.modified_move_speed, 0, 1)"
STRIDE = "math.abs(math.cos(q.modified_distance_moved * 38.17))"
HAND = "c.item_slot == 'main_hand'"


def first_person():
    arm = rot_matrix(*FP_ARM_REST)
    back = transpose(arm)
    pivot, shift = (-5.0, 22.0, 0.0), (-FP_POS_REST[0], FP_POS_REST[1], FP_POS_REST[2])
    want = view_point(FP_SPOT)
    d = [want[i] - pivot[i] - shift[i] for i in range(3)]
    at = [sum(back[i][j] * d[j] for j in range(3)) + pivot[i] for i in range(3)]
    off = [at[i] - GRIP_AT[i] for i in range(3)]
    return {"rotation": [round(v, 2) for v in euler_of(mmul(back, rot_matrix(*FP_TURN)))], "position": [round(-off[0], 2), round(off[1], 2), round(off[2], 2)]}


def animations():
    lift = f"{WALK} * (50 + {STRIDE} * 32) + q.is_riding * 45 + math.sin(q.life_time * 70) * 1.5"
    bones = {"skirt": {"rotation": [lift, 0, 0]}}
    for tag, k, at in (("r", 1, 0), ("l", -1, 40)):
        bones[f"wing_{tag}"] = {"rotation": [0, f"{k * OPEN} * {WALK}", 0]}
        bones[f"skirt_{tag}"] = {"rotation": [0, 0, f"{k} * ({WALK} * 5 + math.sin(q.life_time * 60 + {at}) * 1.4)"]}
    for k in range(8):
        bones[f"plume{k}"] = {"rotation": [f"{WALK} * 8 + math.sin(q.life_time * 150 + {k * 45}) * 2.5", 0, 0]}
    gone = {"scale": 0}
    out = {
        "animation.truepiece.spoil.worn": {"loop": True, "bones": {k: v for k, v in bones.items() if not k.startswith("plume")}},
        "animation.truepiece.spoil.plumes": {"loop": True, "bones": {k: v for k, v in bones.items() if k.startswith("plume")}},
        "animation.truepiece.spoil.stow": {"loop": True, "bones": {b: gone for b in ("shell", "sleeve_r", "sleeve_l")}},
        "animation.truepiece.spoil.empty": {"loop": True, "bones": {"held": gone}},
        "animation.truepiece.spoil.body_fp": {"loop": True, "bones": {"shell": gone}},
        "animation.truepiece.spoil.first": {"loop": True, "bones": {"held": first_person()}},
        "animation.truepiece.spoil.swing": {"loop": True, "bones": {"held": {"rotation": [f"math.sin(q.life_time * 80) * 3 + {WALK} * 8", 0, 0]}}},
    }
    return {"format_version": "1.10.0", "animations": out}


def attachable(sid):
    name = "animation.truepiece.spoil."
    plumes = sid == "kaido_coat"
    anims = {k: name + k for k in ("worn", "stow", "empty", "first", "swing")} | {"fp": name + "body_fp"} | ({"plumes": name + "plumes"} if plumes else {})
    animate = ["worn"] + (["plumes"] if plumes else []) + [
        {"stow": HAND}, {"empty": f"!({HAND})"}, {"swing": f"{HAND} && !c.is_first_person"}, {"first": f"{HAND} && c.is_first_person"},
        {"fp": f"!({HAND}) && c.is_first_person"}]
    return {"format_version": "1.10.0", "minecraft:attachable": {"description": {
        "identifier": f"truepiece:{sid}",
        "materials": {"default": "armor", "enchanted": "armor_enchanted"},
        "textures": {"default": f"textures/models/armor/truepiece/{sid}", "enchanted": "textures/misc/enchanted_item_glint"},
        "geometry": {"default": f"geometry.truepiece.spoil_{sid}"},
        "animations": anims,
        "scripts": {"animate": animate},
        "render_controllers": ["controller.render.armor"]}}}


def item(sid):
    sp = SPOILS[sid]
    return {"format_version": ITEM_FORMAT, "minecraft:item": {
        "description": {"identifier": f"truepiece:{sid}", "menu_category": {"category": "equipment"}},
        "components": {
            "minecraft:icon": {"textures": {"default": f"truepiece_{sid}"}},
            "minecraft:display_name": {"value": f"{sp['name']}§r\n§7Dropped by {sp['from']}"},
            "minecraft:max_stack_size": 1,
            "minecraft:wearable": {"slot": "slot.armor.chest", "protection": PROTECTION},
            "minecraft:enchantable": {"slot": "armor_torso", "value": ENCHANT},
            "minecraft:tags": {"tags": ["truepiece:spoil"]}}}}


VIEW = {"kizaru_coat": (0.55, 0.18, 1.0), "kaido_coat": (-0.5, 0.22, -1.0)}


def icon(sid, size=31):
    sheet, _, drop = built(sid)
    return portrait([(drop.bones, sheet.img, None)], size, VIEW[sid])


def main():
    for sid in SPOILS:
        sheet, worn, drop = built(sid)
        save(sheet.img, RP / "textures" / "models" / "armor" / "truepiece" / f"{sid}.png")
        wjson(RP / "models" / "entity" / f"spoil_{sid}.geo.json", sheet.json(worn), compact=True)
        wjson(RP / "models" / "entity" / f"drop_{sid}.geo.json", sheet.json(drop), compact=True)
        wjson(RP / "attachables" / f"{sid}.json", attachable(sid))
        wjson(BP / "items" / f"{sid}.json", item(sid))
        print(sid, "written:", sum(len(b["cubes"]) for b in worn.bones), "cubes", sheet.size)
    wjson(RP / "animations" / "spoils.animation.json", animations())
    rows = ", ".join(f'"truepiece:{sid}": "{sp["title"]}"' for sid, sp in SPOILS.items())
    (BP / "scripts" / "spoil_data.js").write_text(f"export const SPOIL_NAMES = {{ {rows} }};\n")


if __name__ == "__main__":
    main()
