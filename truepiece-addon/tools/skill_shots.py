import io
import math
import random

import numpy as np
from PIL import Image

import skill_stage as S

PV, VS, RP = S.PV, S.VS, S.RP
ART = (232, 212)

SKIN = {"skin": (222, 164, 122), "skin2": (196, 134, 98), "hair": (52, 38, 44), "hair2": (84, 60, 62), "cloth": (196, 44, 48), "cloth2": (236, 92, 78), "dot": (250, 232, 206),
        "coat": (38, 50, 92), "coat2": (58, 78, 134), "gold": (232, 180, 70), "shirt": (238, 230, 214), "shirt2": (204, 194, 182), "sash": (226, 150, 58), "sash2": (184, 108, 40),
        "pants": (92, 78, 74), "pants2": (70, 58, 60), "boot": (74, 46, 36), "boot2": (110, 70, 50), "white": (250, 248, 244), "eye": (54, 84, 130)}


def crew_skin():
    im = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    px = im.load()
    rng = random.Random(4)

    def fill(x, y, w, h, a, b=None, k=0.25):
        for j in range(h):
            for i in range(w):
                c = SKIN[b] if b and rng.random() < k else SKIN[a]
                px[x + i, y + j] = (*c, 255)

    def dots(pts, c):
        for x, y in pts:
            px[x, y] = (*SKIN[c], 255)

    fill(0, 8, 32, 8, "skin", "skin2", 0.08)
    fill(8, 0, 8, 8, "hair", "hair2")
    fill(16, 0, 8, 8, "skin2")
    fill(0, 8, 7, 5, "hair", "hair2")
    fill(17, 8, 7, 5, "hair", "hair2")
    fill(0, 13, 4, 2, "hair", "hair2")
    fill(20, 13, 4, 2, "hair", "hair2")
    fill(24, 8, 8, 8, "hair", "hair2")
    fill(8, 8, 8, 2, "hair", "hair2")
    dots([(9, 12), (14, 12)], "white")
    dots([(10, 12), (13, 12)], "eye")
    dots([(9, 11), (10, 11), (13, 11), (14, 11)], "hair")
    dots([(11, 14), (12, 14), (13, 14)], "skin2")
    dots([(11, 13), (12, 13)], "skin2")
    fill(32, 8, 32, 3, "cloth", "cloth2", 0.18)
    fill(40, 0, 8, 8, "cloth", "cloth2", 0.18)
    dots([(33, 9), (37, 10), (41, 9), (45, 9), (50, 10), (54, 9), (58, 9), (61, 10), (42, 2), (45, 5), (41, 6), (46, 1)], "dot")
    fill(59, 11, 2, 4, "cloth", "cloth2")
    fill(61, 11, 1, 3, "cloth2")
    fill(16, 16, 24, 16, "shirt", "shirt2", 0.15)
    fill(20, 27, 8, 2, "sash", "sash2")
    fill(16, 27, 4, 2, "sash", "sash2")
    fill(28, 27, 12, 2, "sash", "sash2")
    fill(16, 29, 24, 3, "pants", "pants2")
    fill(22, 20, 4, 2, "skin")
    dots([(23, 22), (24, 22)], "skin2")
    fill(16, 36, 24, 13 - 2, "coat", "coat2", 0.12)
    for y in range(36, 48):
        for x in range(22, 26):
            px[x, y] = (0, 0, 0, 0)
    dots([(21, 38), (26, 38), (21, 41), (26, 41), (21, 44), (26, 44)], "gold")
    for x in range(16, 40):
        if not 22 <= x < 26:
            px[x, 46] = (*SKIN["gold"], 255)
    for ox, oy in ((40, 16), (32, 48)):
        fill(ox, oy + 4, 16, 12, "skin", "skin2", 0.08)
        fill(ox + 4, oy, 8, 4, "skin")
    for ox, oy in ((40, 32), (48, 48)):
        fill(ox, oy + 4, 16, 5, "coat", "coat2", 0.12)
        fill(ox, oy + 8, 16, 1, "gold")
        fill(ox + 4, oy, 4, 4, "coat", "coat2", 0.12)
    for ox, oy in ((0, 16), (16, 48)):
        fill(ox, oy + 4, 16, 8, "pants", "pants2")
        fill(ox + 4, oy, 8, 4, "pants")
        fill(ox, oy + 11, 16, 5, "boot", "boot2", 0.15)
        fill(ox, oy + 11, 16, 1, "boot2")
    out = io.BytesIO()
    im.save(out, "PNG")
    out.seek(0)
    return out


CREW = crew_skin()
AHEAD = (0, 0, -1)
CAM = {"side": ((-3.7, 1.25, -1.9), (0.05, 1.25, -1.0)), "front": ((-1.9, 0.9, -4.1), (0.05, 1.2, -0.2)), "low": ((-2.4, 0.5, -3.7), (0.0, 1.35, -0.2)), "back": ((-2.4, 2.1, 3.2), (0.1, 1.3, -1.2)),
       "wide": ((-4.4, 2.0, -5.6), (0.0, 1.4, -0.4)), "hybrid": ((-3.2, 1.5, -5.4), (0, 1.9, 0)), "brute": ((-5.6, 2.2, -3.8), (0, 1.8, -1.2)), "giant": ((-6.5, 2.0, -11.5), (0, 3.4, 0)),
       "dragon": ((-13, 9, -17), (0, 7.6, -1)), "coil": ((-27, 13, -13), (0, 6.6, 9)), "beast": ((-3.0, 1.2, -4.2), (0, 1.35, -0.3)), "flank": ((-5.0, 1.4, -1.6), (0, 1.35, -0.4))}


def beast(state, up=0.0):
    m = S.model("reindeer", "textures/entity/truepiece/reindeer")
    env = {f"_v_{k}": 0.0 for k in ("g", "move", "rear", "toss", "charge", "air")}
    env["_lt"] = 1.3
    env.update({f"_v_{k}": float(v) for k, v in PV.BEAST_STATES[state].items()})
    return PV.zfaces(m, PV.bound_xforms(m, {"bones": PV.eval_bones(PV.GH.walk_bones(), env)}, 0), PV.place((0, up, 0)))


def orb(at, size=1.0):
    m = S.model("light_orb", "textures/models/armor/truepiece/pika_light")
    return PV.zfaces(m, PV.bound_xforms(m, None, 0), S.turn(20, 0, (at[0], at[1] - 1.2 * size, at[2]), size))


def dots(theme, points, size, pid="lightpearl"):
    e = VS.effect(pid)
    out = []
    for i, p in enumerate(points):
        v = {"size": size, "dx": 0, "dy": 0, "dz": -1, "life": 1.0, "speed": 0.0}
        out += [(e, s) for s in VS.simulate(e, np.array(p, float), v, (0.05,), random.Random(i)).get(0.05, [])]
    return out


def fan(n, at, spread, size, pitch=0.0):
    out = []
    for i in range(n):
        a = (i - (n - 1) / 2) * spread
        r = math.radians(a)
        out += S.prop("kaifu", (at[0] + math.sin(r) * at[2] * -1, at[1], at[2] * math.cos(r)), -a, pitch, size, 0.3)
    return out


E = S.emit
SHOTS = {
    "seiryu_bolo": dict(th="flame", p=[("bolo", 0.5)], cam="side", fx=[("blaze", (0, 1.5, -0.55), 0.85, AHEAD, 6, 0.32), ("blaze", (0, 1.5, -0.55), 0.6, AHEAD, 6, 0.16)]),
    "seiryu_kaifu": dict(th="azure", p=[("kaifu", 0.16)], cam=((-4.4, 3.7, -4.6), (0.0, 1.1, -1.3)), glow=lambda: fan(3, (0, 1.3, -1.9), 30, 0.95), fx=[("punch", (0, 1.3, -0.9), 0.5, AHEAD, 6, 0.15)]),
    "seiryu_clouds": dict(th="rose", p=[("clouds", 0.6)], cam=((-2.6, 0.9, -4.2), (0, 2.1, 0)), up=1.7, fx=[("blaze", (0.0, 1.9, 0.2), 0.7, (0.2, -1, 0.1), 2, 0.3), ("dust", (0, 1, 0), 1.0, None, 6, 0.4)]),
    "seiryu_thunder": dict(th="storm", p=[("bagua", 0.3)], cam=((-3.6, 1.1, -3.4), (0, 1.2, -0.9)), drop=("flare", "halo"), fx=[("impact", (0, 0.9, -2.0), 0.42, None, 6, 0.12)]),
    "seiryu_tatsumaki": dict(th="azure", p=[("tatsumaki", 0.24)], cam=((-3.2, 0.9, 3.6), (0.2, 2.2, -1.8)), glow=lambda: S.prop("tatsumaki", (0.5, 0, -3.6), size=0.9, t=0.4), fx=[("dust", (0.5, 1, -3.4), 1.0, None, 6, 0.4)]),
    "seiryu_hybrid": dict(th="azure", g="hybrid", p=[("roar", 0.7)], cam="hybrid", fx=[("transform", (0, 1, 0.8), 0.7, None, 6, 0.4)]),
    "seiryu_dragon": dict(th="storm", g="dragon", p=[("dragon_roar", 0.7)], cam="coil", up=6, env={"roar": 1, "fast": 0.2}, fx=[("strike", (-4, 1, 16), 1.6, None, 6, 0.12)]),
    "hybrid_ragnaraku": dict(th="storm", g="hybrid", p=[("ragna_slam", 0.1)], cam="hybrid", fx=[("strike", (0.2, 1, -1.8), 0.5, None, 6, 0.12)]),
    "hybrid_kamaitachi": dict(th="azure", g="hybrid", p=[("kamaitachi", 0.2)], cam=((-5.6, 4.6, -5.0), (0, 1.5, -1.6)), glow=lambda: fan(5, (0, 1.9, -2.7), 26, 1.0), fx=[]),
    "hybrid_tail": dict(th="azure", g="hybrid", p=[("tail_spin", 0.25)], cam=((4.6, 2.1, -4.6), (0, 1.6, 0)), fx=[("sweep", (0, 1, 0), 0.9, None, 6, 0.18)]),
    "dragon_bolo": dict(th="flame", g="dragon", p=[("dragon_breath", 0.6)], cam="dragon", up=6, env={"roar": 1}, fx=[("blaze", (0, 7.0, -4.6), 2.2, (0, -0.35, -1), 14, 0.32), ("beam", (0, 7.0, -4.6), 1.4, (0, -0.35, -1), 12, 0.2)]),
    "dragon_rajin": dict(th="storm", g="dragon", p=[("dragon_rake", 0.2)], cam=((-12, 6, -15), (0, 6.6, -1)), up=6, env={"roar": 1}, glow=lambda: fan(3, (0, 6.0, -6.4), 26, 2.4), fx=[("strike", (-3.0, 1, -6), 1.0, None, 6, 0.12)]),
    "dragon_twister": dict(th="azure", g="dragon", p=[("dragon_whirl", 0.35)], cam="coil", up=6, glow=lambda: S.prop("tatsumaki", (0, 0, 8), size=3.0, t=0.4), fx=[]),
    "hito_cross": dict(th="rose", p=[("cross", 0.12)], cam="front", fx=[("punch", (0, 1.3, -1.0), 0.55, AHEAD, 6, 0.14)]),
    "hito_guard": dict(th="rose", p=None, cam=((-2.4, 1.3, -4.0), (0, 1.15, 0)), solid=lambda: S.prop("furball"), fx=[("hit", (-1.2, 1.3, -1.2), 1.0, None, 6, 0.12)]),
    "hito_jump": dict(th="rose", p=[("leap", 0.22)], cam=((-2.7, 0.6, -3.7), (0, 1.9, 0)), up=1.3, fx=[("slam", (0, 1, 0), 0.6, None, 6, 0.2)]),
    "hito_horn": dict(th="earth", p=[("horn", 0.3)], cam="side", fx=[("dust", (0, 1, 0.8), 1.0, None, 6, 0.25), ("hit", (0, 1.0, -1.3), 0.8, None, 6, 0.12)]),
    "hito_scope": dict(th="rose", p=[("scope", 0.6)], cam=((-1.2, 1.5, -2.6), (0, 1.45, 0)), fx=[("charge", (0, 1.6, -0.5), 0.45, None, 6, 0.4)], mark=(0, 1.6, -0.9)),
    "hito_heavy": dict(th="rose", g="hito", p=[("heavy", 0.6)], cam="low", fx=[("transform", (0, 1, 0.8), 0.55, None, 6, 0.4)]),
    "hito_rumble": dict(th="rose", p=[("rumble", 0.7)], cam="front", fx=[("charge", (0, 1.0, 0.3), 0.8, None, 6, 0.4), ("transform", (0, 1, 0.9), 0.3, None, 6, 0.35)]),
    "hito_walk": dict(th="earth", p=None, cam="beast", solid=lambda: beast("idle"), fx=[("dust", (0, 1, 0.9), 1.0, None, 6, 0.3)]),
    "hito_monster": dict(th="rose", g="monster", p=[("monster_burst", 0.8)], jaw=36, cam="giant", fx=[("transform", (0, 1, 2.4), 1.3, None, 6, 0.4)]),
    "heavy_gong": dict(th="earth", g="hito", p=[("gong", 0.15)], cam="side", fx=[("punch", (-0.2, 1.3, -1.2), 0.8, AHEAD, 6, 0.12), ("impact", (-0.2, 1.3, -1.7), 0.35, None, 6, 0.12)]),
    "heavy_roseo": dict(th="rose", g="hito", p=[("roseo", 0.6)], cam="front", fx=[("hit", (-0.5, 1.5, -1.4), 0.9, None, 6, 0.1), ("hit", (0.6, 1.0, -1.3), 0.8, None, 6, 0.14), ("fists", (0, 1.3, -0.4), 0.55, AHEAD, 4, 0.12)]),
    "heavy_palme": dict(th="rose", g="hito", p=[("palm", 0.2)], cam="side", fx=[("roar", (0, 1.3, -1.0), 0.75, AHEAD, 5, 0.16)]),
    "walk_stampede": dict(th="earth", p=None, cam="beast", solid=lambda: beast("charge"), fx=[("dust", (0, 1, 1.0), 1.6, None, 6, 0.35), ("dust", (0.6, 1, 0.2), 1.0, None, 6, 0.25)]),
    "walk_quake": dict(th="earth", p=None, cam="flank", solid=lambda: beast("rear"), fx=[("slam", (0, 1, -0.9), 0.8, None, 6, 0.16)]),
    "walk_toss": dict(th="earth", p=None, cam="flank", solid=lambda: beast("toss"), fx=[("impact", (0, 2.4, -2.1), 0.5, None, 6, 0.12)]),
    "monster_smash": dict(th="earth", g="monster", p=[("monster_smash", 0.5)], jaw=30, cam="giant", fx=[("slam", (0, 1, -3.0), 1.3, None, 6, 0.18)]),
    "monster_roar": dict(th="rose", g="monster", p=[("monster_roar", 0.5)], jaw=36, cam="giant", fx=[("roar", (0, 4.2, -2.8), 1.7, AHEAD, 8, 0.2)]),
    "monster_rampage": dict(th="rose", g="monster", p=[("monster_rampage", 0.75)], jaw=36, cam="giant", fx=[("hit", (-2.4, 2.8, -3.2), 2.0, None, 6, 0.12), ("hit", (2.2, 2.0, -3.0), 1.7, None, 6, 0.16), ("dust", (0, 1, -2), 2.2, None, 6, 0.3)]),
    "nika_pistol": dict(th="rubber", p=[("pistol", 0.42), ("pistol.r5", 0.42)], cam=((-2.3, 1.1, -5.6), (0.1, 1.35, -2.0)), fx=[("punch", (-0.3, 1.5, -4.4), 0.55, AHEAD, 6, 0.14)]),
    "nika_gatling": dict(th="rubber", p=[("gatling", 0.3), ("gatling.r5", 0.3)], cam=((-2.6, 1.4, -5.4), (0.1, 1.35, -1.6)), fx=[("fists", (0, 1.5, -0.6), 0.75, AHEAD, 5, 0.12), ("fists", (0, 1.4, -0.6), 0.7, AHEAD, 5, 0.2)]),
    "nika_rocket": dict(th="rubber", p=[("rocket", 0.6), ("rocket.r6", 0.6)], cam=((-4.4, 1.9, -2.6), (0, 2.0, -0.6)), up=0.9, fx=[("punch", (0, 1.9, 1.0), 0.7, (0, 0.1, 1), 6, 0.16)]),
    "nika_bazooka": dict(th="rubber", p=[("bazooka", 0.4), ("bazooka.r4", 0.4)], cam=((-3.2, 1.6, -4.6), (0.1, 1.35, -1.8)), fx=[("roar", (0, 1.45, -3.6), 0.7, AHEAD, 5, 0.16)]),
    "nika_gear2": dict(th="rubber", p=[("gear2", 0.6)], cam="low", fx=[("charge", (0, 1, 0.3), 0.8, None, 6, 0.4), ("dust", (0, 1, 0.5), 1.4, None, 6, 0.5)]),
    "nika_elephant": dict(th="rubber", p=[("elephant", 0.62)], cam=((-4.6, 1.1, -4.6), (0.0, 1.5, -1.2)), fx=[("slam", (0, 1, -2.4), 0.6, None, 6, 0.16)]),
    "nika_gear4": dict(th="haki", g="bound", p=[("gear4", 1.0)], cam="low", fx=[("transform", (0, 1, 0.9), 0.55, None, 6, 0.4)]),
    "nika_gear5": dict(th="sun", g="sun", p=[("gear5", 1.0)], faces=("laugh",), cam="low", fx=[("transform", (0, 1, 0.9), 0.6, None, 6, 0.4)]),
    "bound_kong": dict(th="haki", g="bound", p=[("kong", 0.45), ("kong.r4", 0.45)], cam=((-3.0, 1.2, -5.0), (0.1, 1.4, -1.8)), fx=[("punch", (-0.2, 1.4, -4.0), 0.7, AHEAD, 6, 0.14)]),
    "bound_culverin": dict(th="haki", g="bound", p=[("culverin", 0.45), ("culverin.r7", 0.45)], cam=((-4.0, 1.7, -5.6), (0.2, 1.5, -2.6)), fx=[("impact", (0, 1.4, -6.6), 0.6, None, 6, 0.12)]),
    "bound_leo": dict(th="haki", g="bound", p=[("leo", 0.45), ("leo.r4", 0.45)], cam=((-3.4, 1.7, -4.8), (0.1, 1.4, -1.8)), fx=[("roar", (0, 1.45, -3.6), 0.8, AHEAD, 5, 0.16)]),
    "nika_bajrang": dict(th="sun", g="sun", p=[("bajrang", 0.86)], cam=((-4.6, 1.8, -5.4), (0, 1.7, -2.0)), near=44, drop=("flare",), fx=[("punch", (0, 1.4, -3.4), 1.0, AHEAD, 6, 0.14), ("charge", (0, 2.4, 0), 1.0, None, 6, 0.4)]),
    "nika_thunder": dict(th="sun", g="sun", p=[("thunder", 0.45)], cam=((-3.6, 0.9, -4.6), (0.0, 2.1, 0)), glow=lambda: S.prop("thunder", (-0.4, 3.0, -0.1), size=0.9, t=0.2), fx=[("flash", (-0.4, 3.4, 0), 0.4, None, 6, 0.2)]),
    "nika_toon": dict(th="sun", g="sun", p=[("toon", 0.4)], cam=((-3.4, 2.2, -4.6), (0, 0.9, 0)), glow=lambda: S.prop("toon", (0, 0.05, 0), size=1.0, t=0.35), fx=[("sweep", (0, 1, 0), 0.8, None, 6, 0.2)]),
    "dai_palm": dict(th="gold", p=[("dai_palm", 0.25)], cam="side", fx=[("roar", (0, 1.3, -1.0), 0.6, AHEAD, 5, 0.16)]),
    "dai_clap": dict(th="gold", p=[("dai_clap", 0.32)], cam="front", fx=[("hit", (0, 1.3, -0.7), 1.0, None, 6, 0.1), ("sweep", (0, 1, 0), 0.8, None, 6, 0.18)]),
    "dai_drop": dict(th="gold", p=[("dai_slam", 0.1)], cam="wide", fx=[("slam", (0, 1, -0.3), 0.8, None, 6, 0.18)]),
    "dai_wave": dict(th="gold", p=[("dai_wave", 0.35)], cam=((-4.2, 1.6, -4.2), (0.1, 1.1, -1.2)), glow=lambda: S.prop("shockwave", (0, 0.35, -2.4), size=0.9, t=0.12), fx=[("dust", (0, 1, -2.4), 1.0, None, 6, 0.25), ("hit", (0, 0.6, -2.4), 0.8, None, 6, 0.12)]),
    "dai_lotus": dict(th="gold", p=[("dai_lotus", 0.5)], cam=((-2.0, 1.7, -3.4), (0, 0.85, 0)), solid=lambda: S.prop("lotus", size=1.15, t=2.0), fx=[("charge", (0, 1.0, 0.4), 0.8, None, 6, 0.4)]),
    "dai_golden": dict(th="gold", g="daibutsu", p=[("golden", 1.2)], cam="low", fx=[("transform", (0, 1, 0.9), 0.55, None, 6, 0.4)]),
    "dai_great": dict(th="gold", g="great", p=[("great_pray", 1.2)], cam="giant", fx=[("transform", (0, 1, 2.6), 1.4, None, 6, 0.4)]),
    "golden_palm": dict(th="gold", g="daibutsu", p=[("dai_twin", 0.3)], cam="side", fx=[("roar", (0, 1.3, -1.2), 0.75, AHEAD, 5, 0.16)]),
    "golden_barrage": dict(th="gold", g="daibutsu", p=[("dai_barrage", 0.12)], cam="front", fx=[("fists", (0, 1.3, -0.5), 0.8, AHEAD, 4, 0.12), ("punch", (-0.5, 1.4, -1.4), 0.5, AHEAD, 5, 0.12), ("punch", (0.5, 1.1, -1.4), 0.5, AHEAD, 5, 0.16)]),
    "golden_roar": dict(th="gold", g="daibutsu", p=[("dai_roar", 0.7)], cam="wide", fx=[("roar", (0, 1.6, -0.9), 0.9, AHEAD, 7, 0.2)]),
    "great_palm": dict(th="gold", g="great", p=[("great_palm", 0.35)], cam=((-9.5, 2.4, -8.0), (0, 3.4, -1.6)), fx=[("roar", (0, 3.6, -3.4), 1.5, AHEAD, 8, 0.18)]),
    "great_clap": dict(th="gold", g="great", p=[("great_clap", 0.5)], cam="giant", fx=[("hit", (0, 3.8, -2.2), 2.6, None, 6, 0.1), ("sweep", (0, 1, 0), 2.0, None, 6, 0.18)]),
    "great_press": dict(th="gold", g="great", p=[("great_seal", 0.6)], cam="giant", fx=[("slam", (0, 1, -3.4), 1.6, None, 6, 0.18)]),
    "pika_beam": dict(th="light", p=[("pika_beam", 0.3)], cam=((-2.6, 1.3, -3.6), (0.0, 1.4, -1.4)), glow=lambda: S.prop("laser", (-0.3, 1.45, -0.9), t=0.05, props={"len": 9.0}), drop=("flare",), fx=[("flash", (-0.3, 1.45, -1.3), 0.22, None, 6, 0.16)]),
    "pika_kick": dict(th="light", p=[("pika_kick", 0.22)], cam="side", fx=[("impact", (0, 1.4, -1.4), 0.55, None, 6, 0.12)]),
    "pika_mirror": dict(th="light", p=None, cam=((-3.4, 1.0, -3.6), (0.0, 1.8, 0.2)), glow=lambda: orb((0, 1.9, 0), 1.5), fx=[("flash", (0, 1.9, 0), 0.3, None, 6, 0.2), ("rush", (0, 1.9, 0.5), 1.0, (0.2, -0.1, 1), 6, 0.2)]),
    "pika_jewels": dict(th="light", p=[("pika_jewels", 0.8)], cam="wide", snaps=lambda: dots("light", [(0.9 * math.sin(i * 1.9) * (0.6 + i * 0.13), 1.4 + 0.9 * math.cos(i * 2.3), -1.2 - i * 0.42) for i in range(14)], 0.75), fx=[("charge", (0, 1.5, -0.8), 0.6, None, 6, 0.3)]),
    "pika_flash": dict(th="light", p=[("pika_flash", 0.3)], cam="front", drop=("flare",), fx=[("flash", (0, 1.9, 0.5), 0.6, None, 6, 0.2)]),
    "pika_light": dict(th="light", g="light", p=[("pika_glow", 1.0)], cam="low", fx=[("transform", (0, 1, 0.9), 0.55, None, 6, 0.4)]),
    "light_sword": dict(th="light", g="light", p=[("light_sword", 0.2)], cam="wide", glow=lambda: S.prop("slash", (0, 0.9, -1.2), size=1.0, t=0.1, props={"roll": 30}), fx=[("punch", (0, 1.3, -1.4), 0.5, AHEAD, 6, 0.14)]),
    "light_flight": dict(th="light", p=None, cam=((-3.2, 1.0, -4.2), (0.2, 1.9, 0.6)), glow=lambda: orb((-0.2, 1.8, -0.6), 1.9), fx=[("rush", (-0.2, 1.8, 0.2), 1.6, (0.4, -0.1, 1), 8, 0.2), ("impact", (-0.4, 1.7, -1.6), 0.5, None, 6, 0.12)]),
    "light_sun": dict(th="light", g="light", p=[("light_sun", 0.9)], cam=((-4.4, 0.7, -5.4), (0, 2.6, 0)), glow=lambda: S.prop("sun", (0, 4.3, 0), size=1.25, t=1.0), fx=[("charge", (0, 4.3, 0), 1.0, None, 6, 0.4)]),
    "wado_lion": dict(th="blade", g="wado", p=[("wado_lion", 0.4)], cam=((-3.6, 0.9, -3.0), (0, 1.05, -0.5)), glow=lambda: S.prop("slash", (0, 0.7, -1.4), size=1.2, t=0.1, props={"roll": 8}), fx=[("rush", (0, 1.2, 0.6), 0.9, (0, 0, 1), 6, 0.15), ("punch", (0, 1.2, -1.2), 0.4, AHEAD, 6, 0.14)]),
    "wado_phoenix": dict(th="blade", g="wado", p=[("wado_phoenix", 0.4)], cam=((-3.9, 1.1, -3.9), (0.1, 1.2, -1.2)), glow=lambda: S.prop("slash", (0, 0.7, -2.6), size=1.5, t=0.1, props={"roll": 0}), fx=[("punch", (0, 1.3, -1.4), 0.45, AHEAD, 6, 0.14)]),
    "wado_blaze": dict(th="flame", g="wado", p=[("wado_blaze", 0.6)], cam="wide", up=0.4, fx=[("slam", (0, 1, -1.0), 0.6, None, 6, 0.18), ("blaze", (0, 1.4, -0.6), 0.7, (0, -0.4, -1), 4, 0.25)]),
}
SINGLE = {"rush"}


def one(pid, theme, at, size, direction, length, t, seed=3):
    th = S.GV.THEMES[theme]
    d = VS.unit(np.array(direction, float))
    v = {"size": size, "len": length, "dx": d[0], "dy": d[1], "dz": d[2], "count": 14}
    for a, b in (("", "c"), ("2", "d")):
        v.update({f"{k}{a}": th[b][i] for i, k in enumerate("rgb")})
    e = VS.effect(pid)
    return [(e, s) for s in VS.simulate(e, np.array(at, float), v, (t,), random.Random(seed)).get(t, [])]


def picture(sid, size=ART, ss=2, **over):
    o = {**SHOTS[sid], **over}
    cam = CAM[o["cam"]] if isinstance(o["cam"], str) else o["cam"]
    actors = S.cast(o.get("g"), o["p"], CREW, o.get("faces", ()), o.get("up", 0.0), o.get("jaw", 0.0), o.get("env")) if o["p"] is not None else []
    fx = [one(*((e[0], o["th"], *e[1:]))) if e[0] in SINGLE else E(e[0], o["th"], e[1], e[2], e[3], e[4], e[5], drop=o.get("drop", ())) for e in o.get("fx", ())]
    if "snaps" in o:
        fx.append(o["snaps"]())
    seed = 1 + sum(map(ord, sid)) % 97
    return S.shoot(size, cam, o["th"], actors, fx, seed, o.get("scene", "sky"), ss, o.get("fov", 50), o["solid"]() if "solid" in o else (), o["glow"]() if "glow" in o else ())


HEADS = {
    "seiryu:hybrid": dict(th="azure", g="hybrid", p=[], cam=((-1.7, 3.1, -3.6), (0, 2.95, 0)), fov=34),
    "seiryu:dragon": dict(th="storm", g="dragon", p=[], up=6, env={"roar": 1}, cam=((-8.5, 8.6, -10.0), (0, 7.4, -3.4)), fov=34),
    "hito:heavy": dict(th="rose", g="hito", p=[], cam=((-1.5, 1.9, -3.0), (0, 1.95, 0)), fov=36),
    "hito:walk": dict(th="earth", p=None, solid=lambda: beast("idle"), cam=((-2.0, 1.9, -3.4), (0, 1.85, -0.8)), fov=36),
    "hito:monster": dict(th="flame", g="monster", p=[], jaw=30, cam=((-4.4, 4.0, -8.0), (0, 4.0, -1.0)), fov=36),
    "nika:bound": dict(th="haki", g="bound", p=[], cam=((-1.3, 1.8, -2.4), (0, 1.75, 0)), fov=34),
    "nika:sun": dict(th="sun", g="sun", p=[], faces=("laugh",), cam=((-1.3, 1.8, -2.4), (0, 1.72, 0)), fov=34),
    "daibutsu:golden": dict(th="gold", g="daibutsu", p=[], cam=((-1.3, 1.8, -2.4), (0, 1.72, 0)), fov=34),
    "daibutsu:great": dict(th="gold", g="great", p=[], cam=((-5.0, 4.0, -9.5), (0, 4.2, 0)), fov=40),
    "pika:light": dict(th="light", g="light", p=[], cam=((-1.3, 1.8, -2.4), (0, 1.72, 0)), fov=34),
}


def portrait(key, size=(112, 112)):
    o = HEADS[key]
    actors = S.cast(o.get("g"), o["p"], CREW, o.get("faces", ()), o.get("up", 0.0), o.get("jaw", 0.0), o.get("env")) if o["p"] is not None else []
    return S.shoot(size, o["cam"], o["th"], actors, (), 7, "air", 3, o["fov"], o["solid"]() if "solid" in o else (), ink=3)


def burst(*parts):
    return lambda: [f for name, at, kw in parts for f in S.aura(name, at, **kw)]


def split(which, parts):
    out = []
    for name, at, kw in parts:
        kw = dict(kw)
        yaw, t = kw.pop("yaw", 0.0), kw.pop("t", 0.3)
        out += [f for faces, _ in S.ghost(name, at, yaw, t, kw)[which] for f in faces]
    return out


def quake(*parts):
    return dict(solid=lambda: split(0, parts), glow=lambda: split(1, parts))


def plates(r, n, size, t, soil=1):
    ring = [i / n * math.tau for i in range(n)]
    return [("gura_slab", (r * math.sin(a), 0, r * math.cos(a)), dict(size=size, t=t, soil=soil, yaw=math.degrees(a))) for a in ring]


SHOTS.update({
    "gryphon_kamusari": dict(th="haki", g="gryphon", p=[("gryphon_kamusari", 0.66)], cam=((6.2, 2.2, -3.0), (0.0, 1.2, -1.6)),
                             glow=burst(("haki_slash", (0, 0.9, -2.6), dict(size=0.8, roll=-62, t=0.12)), ("haki_aura", (0, 0, 0), dict(size=0.6, span=1.0, t=0.4))),
                             fx=[("hakihit", (0, 1.3, -2.6), 0.7, AHEAD, 6, 0.15)]),
    "gryphon_haoshoku": dict(th="haki", g="gryphon", p=[("gryphon_haoshoku", 0.9)], cam=((-3.2, 0.7, -4.4), (0, 1.6, 0)),
                             glow=burst(("haki_dome", (0, 0, 0), dict(size=0.62, t=0.45)), ("haki_aura", (0, 0, 0), dict(size=1.0, span=2.0, t=0.6)),
                                        ("haki_bolt", (2.4, 0, 3.4), dict(size=0.5, t=0.1)), ("haki_bolt", (-3.6, 0, 2.2), dict(size=0.5, t=0.16))),
                             fx=[("hakicharge", (0, 1.1, 0), 0.8, None, 6, 0.4)]),
    "gryphon_heaven": dict(th="haki", g="gryphon", p=[("gryphon_heaven", 0.5)], cam=((-3.3, 0.5, -4.4), (0.1, 2.0, 0)),
                           glow=burst(("haki_bolt", (1.7, 0.2, 2.6), dict(size=0.5, t=0.1)), ("haki_bolt", (-2.6, 0, 3.4), dict(size=0.5, t=0.18)),
                                      ("haki_aura", (0, 0, 0), dict(size=0.7, span=2.0, t=0.6))),
                           fx=[("hakihit", (0, 3.0, 0.3), 0.6, None, 6, 0.12)]),
})
SHOTS.update({
    "gura_punch": dict(th="quake", p=[("gura_punch", 0.42)], cam=((-4.0, 1.5, -4.2), (0.1, 1.35, -1.5)),
                       **quake(("gura_crack", (0.1, 1.45, -2.5), dict(size=0.62, t=0.34, span=0.6))), fx=[("quakepunch", (0, 1.4, -1.6), 0.45, AHEAD, 6, 0.14)]),
    "gura_crack": dict(th="quake", p=[("gura_crack", 0.5)], cam=((-4.4, 1.9, -5.2), (0.5, 1.3, -2.2)),
                       **quake(*[("gura_crack", (0.2, 1.5, -2.0 - i * 2.2), dict(size=0.4 + i * 0.1, t=0.4 - i * 0.05, span=0.6, roll=i * 50)) for i in range(4)]),
                       fx=[("quakehit", (0.75, 1.25, 0.1), 0.6, None, 6, 0.12)]),
    "gura_stomp": dict(th="quake", p=[("gura_stomp", 0.6)], cam=((-3.6, 2.5, -4.6), (0, 0.75, 0.1)),
                       **quake(("gura_ground", (-0.2, -0.62, -0.3), dict(size=1.0, t=0.5, soil=1)), *plates(6.4, 9, 0.6, 0.4), ("gura_crack", (-0.27, 0.12, -0.7), dict(size=0.55, t=0.36, span=0.6, pitch=90.0))),
                       fx=[("quakehit", (-0.27, 0.2, -0.6), 0.45, None, 6, 0.12)]),
    "gura_kabuto": dict(th="quake", p=[("gura_kabuto", 0.6)], cam=((-4.3, 1.9, -3.4), (0, 0.9, -0.8)),
                        **quake(("gura_crack", (-0.2, 0.75, -1.6), dict(size=0.5, t=0.36, span=0.6)), ("gura_crack", (-0.2, 0.3, -1.6), dict(size=0.6, t=0.36, span=0.6, pitch=90.0)),
                                ("gura_ground", (-0.2, -0.3, -1.7), dict(size=0.42, t=0.5, soil=0))), fx=[("quakehit", (-0.2, 0.6, -1.3), 0.3, None, 6, 0.12)]),
    "gura_shima": dict(th="quake", p=[("gura_shima", 0.42)], cam=((-1.9, 1.5, -5.2), (0, 1.25, 0)),
                       **quake(("gura_crack", (1.15, 1.35, -0.9), dict(size=0.3, t=0.4, span=0.6)), ("gura_crack", (-1.15, 1.35, -0.9), dict(size=0.3, t=0.4, span=0.6)),
                               *[("gura_slab", (x, 0.2, z), dict(size=0.9, t=0.28 + 0.04 * i, soil=1, yaw=90)) for i, (x, z) in enumerate(((6.4, 3.0), (3.2, 4.2), (-0.8, 4.6), (-4.8, 4.0), (5.0, 8.4), (0.6, 9.0), (-4.0, 8.6), (-8.4, 6.4)))])),
    "gura_kaishin": dict(th="quake", p=[("gura_kaishin", 0.9)], cam=((-1.6, 1.4, -6.6), (0, 1.9, 0)),
                         **quake(("gura_wave", (0, -0.4, 8.5), dict(size=0.8, t=0.9, span=30.0)), ("gura_crack", (-1.7, 1.45, 0.1), dict(size=0.5, t=0.4, span=0.6, yaw=65)),
                                    ("gura_crack", (1.7, 1.45, 0.1), dict(size=0.5, t=0.4, span=0.6, yaw=-65)))),
    "gura_world": dict(th="quake", p=[("gura_world", 1.5)], cam=((-3.6, 0.7, -3.9), (0.2, 2.0, 0)),
                       **quake(("gura_crack", (1.5, 3.6, 5.5), dict(size=2.1, t=0.7, span=0.6)), ("gura_crack", (-5.6, 3.0, 7.0), dict(size=1.0, t=0.35, span=0.6, roll=60)),
                                  ("gura_crack", (0.0, 1.45, -1.5), dict(size=0.42, t=0.36, span=0.6))), fx=[("quakehit", (0, 1.4, -1.3), 0.5, None, 6, 0.12)]),
})
RISE = {"gura_kaishin": 0.6, "gura_shima": 0.3, "gura_world": 0.7, "gura_stomp": 0.1, "gryphon_kamusari": 0.1, "gryphon_haoshoku": 0.45, "gryphon_heaven": 0.6, "seiryu_clouds": 0.75, "seiryu_tatsumaki": -0.7, "seiryu_hybrid": 0.7, "hybrid_tail": 0.7, "hybrid_kamaitachi": 0.5, "hito_jump": 0.75, "hito_scope": 0.12, "hito_rumble": 0.3,
        "hito_heavy": 0.3, "hito_walk": 0.35, "hito_monster": 1.0, "hito_cross": 0.2, "heavy_roseo": 0.35, "walk_quake": 0.55, "walk_toss": 0.2, "monster_smash": 0.5, "monster_roar": 1.0,
        "monster_rampage": 0.5, "nika_gear4": 0.3, "nika_gear5": 0.25, "nika_toon": 0.35, "nika_thunder": -0.3, "dai_golden": 0.3, "dai_great": 0.7, "dai_wave": 0.1, "great_clap": 0.4,
        "great_press": 0.4, "pika_flash": 0.35, "pika_light": 0.3, "light_sun": -0.55, "heavy_gong": 0.3, "heavy_palme": 0.3, "bound_kong": 0.15, "bound_leo": 0.15}


def wide(sid, size=(256, 96)):
    o = SHOTS[sid]
    at, to = CAM[o["cam"]] if isinstance(o["cam"], str) else o["cam"]
    k = RISE.get(sid, 0.0)
    return picture(sid, size, 2, fov=o.get("near", 30), cam=(at, (to[0], to[1] + k, to[2])))
