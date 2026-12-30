#!/usr/bin/env python3
import math

import buddha_sculpt as BS
import gen_nika as GN
import tp_form as TF
from tp_kit import Atlas, Geo, RP, blend, bx, fixed_flip, jitter, mix, put, save, smooth, wjson

F = GN.F
GOLD = (250, 216, 40)
GOLD_L = (255, 241, 128)
GOLD_D = (212, 168, 18)
GOLD_DEEP = (136, 108, 6)
SHINE = (255, 252, 212)
PETAL_A = (255, 232, 160)
PETAL_B = (255, 248, 238)
PETAL_C = (240, 140, 176)
RING_SEGS = 18
RING_R = 8.0
LOTUS = [(8, 4.0, 13.0, 5.4, 64, 0), (8, 3.0, 10.0, 4.6, 44, 22.5), (6, 1.8, 7.0, 3.6, 22, 15)]
PAL = {"base": GOLD, "light": GOLD_L, "dark": GOLD_D, "line": GOLD_DEEP, "cuff": GOLD_D}


def paint_gold(base=GOLD, light=GOLD_L, dark=GOLD_D, shine=0.4):
    def p(tile, rnd):
        n = tile.size[0]
        k = n / 32
        px = tile.load()
        for x in range(n):
            for y in range(n):
                put(px, x, y, jitter(mix(light, base, smooth(0.15 + 0.75 * y / (n - 1))) + (255,), rnd, 0.016))
        for _ in range(int(8 * k)):
            cx, cy, r = rnd.uniform(0, n), rnd.uniform(0, n), rnd.uniform(2, 5) * k
            for x in range(int(cx - r), int(cx + r) + 1):
                for y in range(int(cy - r), int(cy + r) + 1):
                    d = math.hypot(x - cx, y - cy) / r
                    if d < 1:
                        blend(px, x % n, y % n, dark, 0.13 * (1 - d))
        for _ in range(int(5 * k)):
            cx, cy, r = rnd.uniform(0, n), rnd.uniform(0, n), rnd.uniform(1.5, 3.5) * k
            for x in range(int(cx - 2 * r), int(cx + 2 * r) + 1):
                for y in range(int(cy - r), int(cy + r) + 1):
                    d = math.hypot((x - cx) * 0.5, y - cy) / r
                    if d < 1:
                        blend(px, x % n, y % n, SHINE, shine * (1 - d) ** 2)
    return p


def gear_animations():
    body = {"cape": {"rotation": ["3 + q.modified_move_speed * 46 + math.sin(q.life_time * 110) * 2.5", "0",
                                  "math.sin(q.life_time * 80) * 1.5"]}}
    great = {}
    for sx, tag in ((-1, "r"), (1, "l")):
        body[f"sleeve_{tag}"] = {"rotation": [f"math.sin(q.life_time * {130 + 20 * sx}) * 3", "0",
                                              f"{2 * sx} + math.sin(q.life_time * {95 + 15 * sx}) * {3 * sx}"]}
        great[f"coat_{tag}"] = {"rotation": [f"math.sin(q.life_time * {60 + 8 * sx}) * 2",
                                             f"{-sx} * (q.modified_move_speed * 12 - math.sin(q.life_time * 45) * 3)",
                                             f"{sx} * math.sin(q.life_time * 70 + 30) * 3"]}
        great[f"sleeve_{tag}"] = {"rotation": [f"math.sin(q.life_time * {55 + 6 * sx}) * 3", "0",
                                               f"{sx} * math.sin(q.life_time * 75) * 4"]}
        great[f"sleeve_{tag}2"] = {"rotation": ["0", "0", f"{sx} * math.sin(q.life_time * 90 + 40) * 6"]}
    for i in range(2):
        sway = {"rotation": [f"-q.modified_move_speed * {30 + 8 * i} + math.sin(q.life_time * {150 + 30 * i}) * 5", "0",
                             f"math.sin(q.life_time * {120 + 25 * i}) * 4"]}
        body[f"tail{i}"] = sway
        great[f"tail{i}"] = sway
    hang = {bone: {"rotation": [f"-q.modified_move_speed * 7 + math.sin(q.life_time * {90 + 25 * i} + {i * 70}) * 1.5", "0", "0"]}
            for i, bone in enumerate(("bangs", "bang_r", "bang_l"))}
    hide = {"scale": 0}
    return {"animation.truepiece.buddha.head": {"loop": True, "bones": hang},
            "animation.truepiece.buddha.body": {"loop": True, "bones": body},
            "animation.truepiece.buddha.great": {"loop": True, "bones": great},
            "animation.truepiece.buddha.head_fp": {"loop": True, "bones": {"head": hide}},
            "animation.truepiece.buddha.body_fp": {"loop": True, "bones": {b: hide for b in ("body", "rightLeg", "leftLeg")}}}


def worn():
    sheet, head, slim, giant, great = BS.built()
    return sheet.img, TF.Worn(sheet, head), TF.Worn(sheet, slim), giant.img, TF.Worn(giant, great)


def gear_files():
    golden, head, slim, giant, great = worn()
    for g in (head, slim, great):
        wjson(RP / "models" / "entity" / f"{g.ident.split('.')[-1]}.geo.json", g.json(), compact=True)
    save(golden, RP / "textures" / "models" / "armor" / "truepiece" / "daibutsu_golden.png")
    save(giant, RP / "textures" / "models" / "armor" / "truepiece" / "daibutsu_great.png")
    GN.attachable("daibutsu_head", "daibutsu_golden", "buddha_head", "buddha.head", "buddha.head_fp")
    GN.attachable("daibutsu_body", "daibutsu_golden", "buddha_body", "buddha.body", "buddha.body_fp")
    GN.attachable("daibutsu_great", "daibutsu_great", "buddha_great", "buddha.great", "buddha.body_fp")
    return gear_animations()


def paint_ring(tile, rnd):
    n = tile.size[0]
    px = tile.load()
    for x in range(n):
        for y in range(n):
            t = abs((y + 0.5) / n - 0.5) * 2
            c = mix((255, 255, 236), (255, 196, 72), smooth(t))
            put(px, x, y, jitter(c + (255,), rnd, 0.01))
            px[x, y] = px[x, y][:3] + (int(235 - 90 * t),)


def petal_shape(u, v):
    t = 1 - v
    if not 0 < t < 1:
        return 0.0
    hw = 0.47 * math.sin(math.pi * t ** 0.85) ** 0.7
    return hw - abs(u - 0.5)


def paint_petal(back=False):
    def p(tile, rnd):
        n = tile.size[0]
        px = tile.load()
        for x in range(n):
            for y in range(n):
                u, v = (x + 0.5) / n, (y + 0.5) / n
                e = petal_shape(u, v)
                if e <= 0:
                    px[x, y] = (0, 0, 0, 0)
                    continue
                t = 1 - v
                c = mix(PETAL_A, PETAL_B, smooth(t / 0.45)) if t < 0.45 else mix(PETAL_B, PETAL_C, smooth((t - 0.45) / 0.55))
                if back:
                    c = mix(c, PETAL_C, 0.25)
                c = jitter(c + (255,), rnd, 0.015)
                put(px, x, y, c)
                if abs(u - 0.5) < 0.025 or any(abs((u - 0.5) - k * 0.14 * t) < 0.018 for k in (-1, 1)):
                    blend(px, x, y, (226, 120, 150), 0.35)
                if e < 0.035:
                    blend(px, x, y, (214, 100, 140), 0.5)
    return p


def paint_pod(top):
    def p(tile, rnd):
        n = tile.size[0]
        paint_gold(GOLD_L, (255, 244, 190), GOLD, 0.3)(tile, rnd)
        if top:
            px = tile.load()
            for cx, cy in ((0.5, 0.5), (0.25, 0.3), (0.75, 0.3), (0.25, 0.7), (0.75, 0.7), (0.5, 0.18), (0.5, 0.82)):
                for x in range(n):
                    for y in range(n):
                        if math.hypot((x + 0.5) / n - cx, (y + 0.5) / n - cy) < 0.08:
                            blend(px, x, y, GOLD_DEEP, 0.7)
    return p


def fx_atlases():
    ra = Atlas(32, 32, 7740)
    ra.swatch("ring", paint_ring)
    la = Atlas(64, 32, 7741)
    la.swatch("petal", paint_petal())
    la.swatch("petal_b", paint_petal(True))
    la.swatch("pod", paint_pod(False))
    la.swatch("pod_top", paint_pod(True))
    return ra, la


def shock_geo(a):
    g = Geo("geometry.truepiece.shockwave", a, bounds=(10, 8), offset=(0, 0, 0))
    g.bone("root", None, (0, 0, 0))
    g.bone("ring", "root", (0, 0, 0))
    ln = 2 * math.pi * RING_R / RING_SEGS * 1.1
    for i in range(RING_SEGS):
        th = 360 * i / RING_SEGS
        t = math.radians(th)
        x, z = RING_R * math.sin(t), -RING_R * math.cos(t)
        y = 0.04 if i % 2 else -0.04
        g.box("ring", (x - ln / 2, y - 0.6, z - 0.4), (ln, 1.2, 0.8), None, {f: a.fixed("ring", 0, 0, 32, 32)
                                                                          for f in ("north", "south", "east", "west", "up", "down")},
              rotation=(0, -th, 0), pivot=(x, y, z))
    return g


def lotus_geo(a):
    g = Geo("geometry.truepiece.lotus", a, bounds=(4, 2), offset=(0, 0.5, 0))
    g.bone("root", None, (0, 0, 0))
    for layer, (count, r0, ln, w, _, off) in enumerate(LOTUS):
        y0 = 0.2 + layer * 0.6
        for i in range(count):
            th = 360 * i / count + off
            p, q = f"p{layer}_{i}", f"q{layer}_{i}"
            g.bone(p, "root", (0, 0, 0), (0, round(th, 3), 0))
            g.bone(q, p, (0, y0, -r0))
            bx(g, q, (-w / 2, y0, -r0 - 0.15 - layer * 0.02), (w, ln, 0.3),
               {"north": a.fixed("petal", 0, 0, 32, 32), "south": fixed_flip(a, "petal_b", 0, 0, 32, 32)},
               only=("north", "south"))
    bx(g, "root", (-2.4, 0.0, -2.4), (4.8, 1.9, 4.8), F("pod", "pod_top", "pod"))
    return g


def fx_files():
    ra, la = fx_atlases()
    wjson(RP / "models" / "entity" / "shockwave.geo.json", shock_geo(ra).json(), compact=True)
    wjson(RP / "models" / "entity" / "lotus.geo.json", lotus_geo(la).json(), compact=True)
    save(ra.img, RP / "textures" / "entity" / "truepiece" / "shockwave.png")
    save(la.img, RP / "textures" / "entity" / "truepiece" / "lotus.png")
    GN.fx_entity("shockwave", {"truepiece:pitch": {"type": "float", "range": [-90.0, 90.0], "default": 0.0,
                                                  "client_sync": True}})
    GN.fx_entity("lotus", {})
    GN.client("shockwave", {"default": "textures/entity/truepiece/shockwave"}, "geometry.truepiece.shockwave",
              {"burst": "animation.truepiece.shockwave.burst"}, {"scale": "q.property('truepiece:size')", "animate": ["burst"]},
              material="entity_alphablend")
    GN.client("lotus", {"default": "textures/entity/truepiece/lotus"}, "geometry.truepiece.lotus",
              {"bloom": "animation.truepiece.lotus.bloom"}, {"scale": "q.property('truepiece:size')", "animate": ["bloom"]})
    bloom = {"root": {"rotation": ["0", "q.life_time * 12", "0"]}}
    for layer, (count, _, _, _, ang, _) in enumerate(LOTUS):
        for i in range(count):
            bloom[f"q{layer}_{i}"] = {"rotation": [f"{8 + layer * 4} + {ang - 8 - layer * 4} * math.clamp(q.life_time / 0.9, 0, 1)"
                                                   f" * (2 - math.clamp(q.life_time / 0.9, 0, 1))"
                                                   f" + math.sin(q.life_time * 90 + {i * 47 + layer * 30}) * 2", "0", "0"]}
    return {
        "animation.truepiece.shockwave.burst": {"loop": True, "bones": {
            "root": {"rotation": ["q.property('truepiece:pitch')", "0", "0"]},
            "ring": {"scale": ["1 + q.life_time * 9", "math.max(0, 1.5 - q.life_time * 2.4)", "1 + q.life_time * 9"]}}},
        "animation.truepiece.lotus.bloom": {"loop": True, "bones": bloom},
    }


def main():
    anims = gear_files()
    anims.update(fx_files())
    wjson(RP / "animations" / "daibutsu.animation.json", {"format_version": "1.10.0", "animations": anims})
    print("daibutsu models written")


if __name__ == "__main__":
    main()
