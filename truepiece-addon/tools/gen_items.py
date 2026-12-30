#!/usr/bin/env python3
import math
import random
from multiprocessing import Pool, cpu_count

from PIL import Image, ImageChops, ImageDraw, ImageFilter

import fruit_model as FM
import gen_blades as GB
import gen_daibutsu as GD
import gen_gura as GG
import gen_haki as GHK
import gen_hito as GH
import gen_kizaru as GK
import gen_kaido as GKD
import gen_nika as GN
import gen_pika as GP
import gen_seiryu as GS
import gen_ship as GSH
import gen_spoils as GSP
import gen_vfx as GV
import skill_paint as K
import skill_plan as P
from tp_sculpt import portrait
from tp_kit import BP, ITEM_FORMAT, RP, bone_transforms, clamp, cube_face_points, mix, save, wjson

S = 128
ICONS = RP / "textures" / "items" / "truepiece"

FRUITS = {
    "fruit_seiryu": ("§bUo Uo no Mi§r\n§3Model: Seiryu\n§8Mythical Zoan · Devil Fruit", "seiryu"),
    "fruit_hito": ("§dHito Hito no Mi§r\n§5Model: Human\n§8Zoan · Devil Fruit", "hito"),
    "fruit_nika": ("§fHito Hito no Mi§r\n§eModel: Nika\n§8Mythical Zoan · Devil Fruit", "nika"),
    "fruit_daibutsu": ("§6Hito Hito no Mi§r\n§eModel: Daibutsu\n§8Mythical Zoan · Devil Fruit", "daibutsu"),
    "fruit_pika": ("§ePika Pika no Mi§r\n§6Light-Light Fruit\n§8Logia · Devil Fruit", "pika"),
    "fruit_gura": ("§fGura Gura no Mi§r\n§bTremor-Tremor Fruit\n§8Paramecia · Devil Fruit", "gura"),
}

MOVES = {
    "seiryu_bolo": "§6Bolo Breath",
    "seiryu_kaifu": "§bKaifu",
    "seiryu_clouds": "§dFlame Clouds",
    "seiryu_thunder": "§eThunder Bagua",
    "seiryu_hybrid": "§3Hybrid Form",
    "seiryu_tatsumaki": "§fTatsumaki",
    "seiryu_dragon": "§9Dragon Form",
    "hybrid_ragnaraku": "§6Ragnaraku",
    "hybrid_kamaitachi": "§aKamaitachi",
    "hybrid_tail": "§3Dragon Tail",
    "dragon_bolo": "§cBolo Breath: Full Power",
    "dragon_rajin": "§eKamaitachi Rajin",
    "dragon_twister": "§bDragon Twister",
    "hito_cross": "§dKokutei Cross",
    "hito_guard": "§6Guard Point",
    "hito_jump": "§aJumping Point",
    "hito_horn": "§eHorn Point",
    "hito_scope": "§cBrain Point: Scope",
    "hito_rumble": "§6Rumble Ball",
    "hito_heavy": "§4Heavy Point",
    "hito_walk": "§2Walk Point",
    "hito_monster": "§4Monster Point",
    "heavy_gong": "§6Heavy Gong",
    "heavy_roseo": "§dKokutei Roseo",
    "heavy_palme": "§bKokutei Palme",
    "walk_stampede": "§2Stampede",
    "walk_quake": "§6Hoof Quake",
    "walk_toss": "§eAntler Toss",
    "monster_smash": "§6Monster Smash",
    "monster_roar": "§cMonster Roar",
    "monster_rampage": "§4Rampage",
    "nika_pistol": "§6Gomu Gomu no Pistol",
    "nika_gatling": "§eGomu Gomu no Gatling",
    "nika_rocket": "§bGomu Gomu no Rocket",
    "nika_bazooka": "§cGomu Gomu no Bazooka",
    "nika_gear2": "§dGear Second",
    "nika_elephant": "§4Gear Third: Elephant Gun",
    "nika_gear4": "§cGear Fourth: Boundman",
    "nika_gear5": "§fGear Fifth",
    "bound_kong": "§cKong Gun",
    "bound_culverin": "§4Culverin",
    "bound_leo": "§6Leo Bazooka",
    "nika_bajrang": "§eBajrang Gun",
    "nika_thunder": "§bThunder Grab",
    "nika_toon": "§fRubber World",
    "dai_palm": "§6Shockwave Palm",
    "dai_clap": "§eTemple Clap",
    "dai_drop": "§dHeaven's Descent",
    "dai_wave": "§bRolling Shockwave",
    "dai_lotus": "§aLotus Meditation",
    "dai_golden": "§6Golden Buddha",
    "dai_great": "§eGreat Buddha",
    "golden_palm": "§6Buddha Palm",
    "golden_barrage": "§eThousand Palms",
    "golden_roar": "§cLion's Roar",
    "great_palm": "§6Great Palm",
    "great_clap": "§eHeavenly Clap",
    "great_press": "§dGreat Seal",
    "pika_beam": "§ePika Beam",
    "pika_kick": "§6Light Kick",
    "pika_mirror": "§fYata no Kagami",
    "pika_jewels": "§eYasakani no Magatama",
    "pika_flash": "§fBlinding Flash",
    "pika_light": "§fPure Light",
    "light_sword": "§eAma no Murakumo",
    "light_flight": "§6Speed of Light",
    "light_sun": "§6Amaterasu",
    "gura_punch": "§fGekishin",
    "gura_crack": "§bAir Crack",
    "gura_stomp": "§6Ground Breaker",
    "gura_kabuto": "§eKabutowari",
    "gura_shima": "§3Shima Yurashi",
    "gura_kaishin": "§9Kaishin",
    "gura_world": "§fWorld Shatter",
}

HOLD = ("pika",)
HOLD_SECONDS = 600
WEAR = {
    "seiryu_horns": ("§bSeiryu Horns", "slot.armor.head", 4, "Hybrid Form"),
    "seiryu_scales": ("§bSeiryu Scales", "slot.armor.chest", 9, "Hybrid Form"),
    "seiryu_dragon_head": ("§9Azure Dragon Head", "slot.armor.head", 4, "Dragon Form"),
    "seiryu_dragon_roar": ("§9Azure Dragon Head", "slot.armor.head", 4, "Dragon Form"),
    "seiryu_dragon_body": ("§9Azure Dragon Body", "slot.armor.chest", 9, "Dragon Form"),
    "hito_antlers": ("§6Heavy Point Antlers", "slot.armor.head", 4, "Heavy Point"),
    "hito_fur": ("§6Heavy Point Fur", "slot.armor.chest", 9, "Heavy Point"),
    "hito_monster_head": ("§4Monster Point Head", "slot.armor.head", 4, "Monster Point"),
    "hito_monster_roar": ("§4Monster Point Head", "slot.armor.head", 4, "Monster Point"),
    "hito_monster_body": ("§4Monster Point Body", "slot.armor.chest", 9, "Monster Point"),
    "nika_bound_head": ("§cBoundman Head", "slot.armor.head", 4, "Gear Fourth"),
    "nika_bound_body": ("§cBoundman Body", "slot.armor.chest", 9, "Gear Fourth"),
    "nika_sun_head": ("§fSun God Hair", "slot.armor.head", 4, "Gear Fifth"),
    "nika_sun_body": ("§fSun God Garb", "slot.armor.chest", 9, "Gear Fifth"),
    "nika_sun_sleep": ("§fSun God Hair", "slot.armor.head", 4, "Gear Fifth"),
    "nika_sun_grin": ("§fSun God Hair", "slot.armor.head", 4, "Gear Fifth"),
    "nika_sun_laugh": ("§fSun God Hair", "slot.armor.head", 4, "Gear Fifth"),
    "daibutsu_head": ("§6Buddha Head", "slot.armor.head", 4, "Golden Buddha · Great Buddha"),
    "daibutsu_body": ("§6Golden Buddha Body", "slot.armor.chest", 9, "Golden Buddha"),
    "daibutsu_great": ("§eGreat Buddha Body", "slot.armor.chest", 9, "Great Buddha"),
    "pika_light_head": ("§fPure Light Head", "slot.armor.head", 4, "Pure Light"),
    "pika_light_body": ("§fPure Light Body", "slot.armor.chest", 9, "Pure Light"),
    "pika_orb": ("§eOrb of Light", "slot.armor.chest", 9, "Yata no Kagami"),
}


def canvas():
    return Image.new("RGBA", (S, S), (0, 0, 0, 0))


def finish(img, outline=(10, 16, 30), size=32):
    small = img.copy() if img.size == (size, size) else img.resize((size, size), Image.LANCZOS)
    px = small.load()
    for x in range(size):
        for y in range(size):
            r, g, b, a = px[x, y]
            px[x, y] = (r, g, b, 255) if a >= 110 else (0, 0, 0, 0)
    if outline:
        out = small.copy()
        op = out.load()
        for x in range(size):
            for y in range(size):
                if px[x, y][3]:
                    continue
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    xx, yy = x + dx, y + dy
                    if 0 <= xx < size and 0 <= yy < size and px[xx, yy][3]:
                        op[x, y] = outline + (255,)
                        break
        small = out
    return small


FUR = (128, 80, 46)
FURL = (178, 126, 78)
FURD = (78, 46, 26)
CRM = (238, 224, 198)
ANT = (220, 198, 152)
ANTD = (140, 106, 68)


def draw_antlers(d, cx, cy, k, w=7, spread=1.0):
    for side in (-1, 1):
        beam = []
        for i in range(13):
            t = i / 12
            beam.append((cx + side * (0.1 + 0.62 * t * spread - 0.2 * t * t) * k, cy - (1.0 * t - 0.08 * t * t * t) * k))
        tines = []
        for t0, dx, dy in ((0.2, 0.32, -0.12), (0.5, -0.18, -0.34), (0.75, 0.24, -0.3), (0.95, -0.12, -0.26)):
            x0, y0 = beam[int(t0 * 12)]
            tines.append(((x0, y0), (x0 + side * dx * k * spread, y0 + dy * k)))
        for col, ww in ((ANTD, w + 4), (ANT, w)):
            d.line(beam, fill=col + (255,), width=ww, joint="curve")
            for a0, a1 in tines:
                d.line((a0, a1), fill=col + (255,), width=max(2, ww - 2))
        tip = beam[-1]
        d.ellipse((tip[0] - w / 2, tip[1] - w / 2, tip[0] + w / 2, tip[1] + w / 2), fill=ANT + (255,))


def icon_hito_antlers():
    img = canvas()
    d = ImageDraw.Draw(img)
    draw_antlers(d, 64, 112, 100, w=11)
    return img


def icon_hito_fur():
    img = canvas()
    d = ImageDraw.Draw(img)
    d.polygon([(24, 22), (50, 14), (78, 14), (104, 22), (110, 64), (100, 98), (28, 98), (18, 64)], fill=FUR + (255,))
    for i in range(26):
        x = 22 + (i * 37) % 86
        y = 20 + (i * 53) % 76
        d.line((x, y, x + 2, y + 9), fill=(FURL if i % 2 else FURD) + (255,), width=2)
    d.polygon([(40, 18), (88, 18), (80, 34), (48, 34)], fill=CRM + (255,))
    d.rounded_rectangle((44, 52, 84, 86), radius=6, fill=CRM + (255,))
    d.line((64, 54, 64, 84), fill=(196, 174, 142, 255), width=2)
    d.line((46, 69, 82, 69), fill=(196, 174, 142, 255), width=2)
    d.rectangle((26, 96, 102, 114), fill=(172, 46, 54, 255))
    d.rectangle((58, 98, 70, 108), fill=(196, 174, 142, 255))
    return img


NIKA = {}


def nika_parts():
    if not NIKA:
        NIKA["bound"], NIKA["sun"] = GN.worn("bound"), GN.worn("sun")
        NIKA["fx"] = GN.fx_atlases()
    return NIKA


def bones_of(g, hide=(), cut=()):
    gone = set(cut)
    out = []
    for b in g.json()["minecraft:geometry"][0]["bones"]:
        if b["name"] in gone or b.get("parent") in gone:
            gone.add(b["name"])
            out.append(dict(b, cubes=[]))
        else:
            out.append(dict(b, cubes=[]) if b["name"] in hide else b)
    return out


def inked(img, col=(14, 8, 16)):
    solid = img.getchannel("A").point(lambda v: 255 if v > 100 else 0)
    out = Image.new("RGBA", img.size, col + (0,))
    out.putalpha(ImageChops.subtract(solid.filter(ImageFilter.MaxFilter(3)), solid))
    body = img.copy()
    body.putalpha(solid)
    out.alpha_composite(body)
    return out


def unit(a):
    n = math.sqrt(sum(v * v for v in a)) or 1
    return tuple(v / n for v in a)


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def faces_of(bones, tex, pose=None):
    px = tex.convert("RGBA").load()
    tw, th = tex.size
    xf = bone_transforms(bones, pose)
    corners = ((0, 0), (1, 0), (1, 1), (0, 1))
    out = []
    for b in bones:
        f = xf[b["name"]]
        for c in b.get("cubes", []):
            pts = cube_face_points(c)
            for face, spec in c["uv"].items():
                (u, v), (uw, vh) = spec["uv"], spec["uv_size"]
                nu, nv = max(1, int(round(abs(uw)))), max(1, int(round(abs(vh))))
                at = pts[face]
                texels = []
                for i in range(nu):
                    for j in range(nv):
                        tx, ty = int(u + (i + 0.5) * uw / nu), int(v + (j + 0.5) * vh / nv)
                        if 0 <= tx < tw and 0 <= ty < th and px[tx, ty][3]:
                            texels.append(([f(at((i + a) / nu, (j + e) / nv)) for a, e in corners], px[tx, ty]))
                if texels:
                    out.append(([f(at(a, e)) for a, e in corners], texels))
    return out


def edge_of(avg, edge):
    if sum(avg) / 3 < 70:
        return mix(avg, (176, 156, 210), 0.6)
    return tuple(int(v * edge) for v in avg)


def render_faces(faces, size, view, pad=0.0, edge=None, light=(-0.45, 0.85, -0.55)):
    ss = 2 if edge else 1
    fwd = unit(tuple(-v for v in view))
    right = unit(cross((0, 1, 0), fwd))
    up = cross(fwd, right)
    lt = unit(light)
    proj = []
    for cs, texels in faces:
        n = unit(cross(tuple(cs[1][i] - cs[0][i] for i in range(3)), tuple(cs[3][i] - cs[0][i] for i in range(3))))
        to = lambda q: (dot(q, right), -dot(q, up), dot(q, fwd))
        proj.append(([to(q) for q in cs], [([to(q) for q in quad], col) for quad, col in texels], n))
    if not proj:
        return Image.new("RGBA", (size, size), (0, 0, 0, 0))
    xs = [p[0] for cs, _, _ in proj for p in cs]
    ys = [p[1] for cs, _, _ in proj for p in cs]
    k = size * ss * (1 - 2 * pad) / (max(max(xs) - min(xs), max(ys) - min(ys)) or 1)
    cx, cy = (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2
    img = Image.new("RGBA", (size * ss, size * ss), (0, 0, 0, 0))
    dr = ImageDraw.Draw(img)
    at = lambda p: ((p[0] - cx) * k + size * ss / 2, (p[1] - cy) * k + size * ss / 2)
    proj.sort(key=lambda t: -sum(p[2] for p in t[0]) / 4)
    for cs, texels, n in proj:
        lit = 0.55 + 0.45 * abs(dot(n, lt))
        total = [0, 0, 0]
        for quad, col in texels:
            c = tuple(clamp(int(col[i] * lit * 1.1)) for i in range(3))
            total = [t + v for t, v in zip(total, c)]
            dr.polygon([at(p) for p in quad], fill=c + (255,))
        if edge:
            line = edge_of(tuple(int(t / len(texels)) for t in total), edge)
            dr.line([at(p) for p in cs + [cs[0]]], fill=line + (255,), width=ss)
    return img.resize((size, size), Image.LANCZOS) if ss > 1 else img


def crisp(parts, size, view, pad=0.0, ink=True, edge=None):
    faces = []
    for g, tex, pose, hide, cut in parts:
        faces += faces_of(bones_of(g, hide, cut), tex, pose)
    img = render_faces(faces, size, view, pad, edge)
    return inked(img) if ink else img


DAI = {}


def dai_parts():
    if not DAI:
        parts = GD.worn()
        DAI["golden"], DAI["great"] = parts[:3], parts[3:]
        la = GD.fx_atlases()[1]
        DAI["lotus"] = (la.img, GD.lotus_geo(la))
        DAI["gold"] = GN.gomu_atlas(GD.PAL, 7750)
    return DAI


def bust(parts, view, cut=(), hide=()):
    tex, g = parts
    return inked(portrait([(bones_of(g, hide, cut), tex, None)], 31, view))


def icon_nika_bound_head():
    return bust(nika_parts()["bound"][:2], (-0.55, 0.15, -1.0))


def icon_nika_bound_body():
    return bust(nika_parts()["bound"][::2], (-0.45, 0.15, -1.0), ("steam", "rightLeg", "leftLeg"))


def icon_nika_sun_head(mood="grin"):
    return bust(nika_parts()["sun"][:2], (-0.55, 0.15, -1.0), hide=tuple(b for b in GN.FACES if b != mood))


def icon_nika_sun_body():
    return bust(nika_parts()["sun"][::2], (-0.45, 0.15, -1.0), ("rightLeg", "leftLeg", "halo"))


MON = {}


def mon_parts():
    if not MON:
        a = GH.monster_atlas()
        MON.update(tex=a.img, head=GH.monster_head(a), body=GH.monster_body(a))
    return MON


def icon_hito_monster_head(snarl=False):
    m = mon_parts()
    pose = {"jaw": {"rotation": [36, 0, 0]}} if snarl else None
    return crisp([(m["head"], m["tex"], pose, (), ())], 32, view=(-0.55, 0.2, -1.0), ink=False)


def icon_hito_monster_body():
    m = mon_parts()
    return crisp([(m["body"], m["tex"], None, (), ("rightLeg", "leftLeg"))], 32, view=(-0.5, 0.2, -1.0), ink=False)


KAIDO = {}


def kaido(kind):
    if kind not in KAIDO:
        KAIDO[kind] = GS.hybrid_parts() if kind == "hybrid" else GS.dragon_parts()
    return KAIDO[kind]


def kaido_art(kind, size, view, head=True, body=False, cut=(), pose=None, **o):
    img, hg, bg = kaido(kind)
    return portrait([(bones_of(g, (), cut), img, pose) for g, on in ((hg, head), (bg, body)) if on], size, view, **o)


BARE = ("wh_l0", "wh_r0", "beard")


def icon_horns():
    return inked(kaido_art("hybrid", 31, (-0.45, 0.12, -1.0), cut=BARE))


def icon_scales():
    return inked(kaido_art("hybrid", 31, (-0.45, 0.12, -1.0), head=False, body=True, cut=("tail0", "rightLeg", "leftLeg")))


def icon_dragon_head(roar=False):
    pose = {"jaw": {"rotation": [GS.SD.ROAR_JAW, 0, 0]}} if roar else None
    return inked(kaido_art("dragon", 31, (-1.0, 0.18, -0.75), pose=pose))


def icon_dragon_body():
    coil = {f"b{i}": {"rotation": [0, 17 if i else 0, 0]} for i in range(GS.SD.COUNT)}
    return inked(kaido_art("dragon", 31, (0.2, 1.0, -0.6), body=True, cut=("rightLeg", "leftLeg", "rightArm", "leftArm"), pose=coil))


def icon_daibutsu_head():
    return bust(dai_parts()["golden"][:2], (-0.55, 0.15, -1.0))


def icon_daibutsu_body():
    return bust(dai_parts()["golden"][::2], (-0.45, 0.15, -1.0), ("rightLeg", "leftLeg"))


def icon_daibutsu_great():
    return bust(dai_parts()["great"], (-0.35, 0.15, -1.0), ("rightLeg", "leftLeg"))


PK = {}


def pk_parts():
    if not PK:
        a = GP.light_atlas()
        PK["light"] = (a.img, GP.light_head(a), GP.light_body(a), GP.light_orb(a))
    return PK


def icon_pika_light_head():
    tex, hg, _, _ = pk_parts()["light"]
    return crisp([(hg, tex, None, (), ("lt_eyes",))], 32, view=(-0.55, 0.2, -1.0), ink=False)


def icon_pika_light_body():
    tex, _, bg, _ = pk_parts()["light"]
    return crisp([(bg, tex, None, (), ("rightLeg", "leftLeg", "sword", "lt_aureole"))], 32, view=(-0.5, 0.2, -1.0), ink=False)


def icon_pika_orb():
    tex, _, _, og = pk_parts()["light"]
    return crisp([(og, tex, None, (), ("lt_halo",))], 32, view=(-0.4, 0.3, -1.0), ink=False)


FONT = {
    "T": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    "R": ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
    "U": ["#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "E": ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
    "P": ["####.", "#...#", "#...#", "####.", "#....", "#....", "#...."],
    "I": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "#####"],
    "C": [".####", "#....", "#....", "#....", "#....", "#....", ".####"],
}


LOGBOOK_ID = "truepiece:logbook"
LEATHER = (124, 66, 36)
LEATHERL = (166, 100, 54)
LEATHERD = (72, 36, 20)
GOLD = (236, 184, 70)
GOLDL = (255, 230, 146)
GOLDD = (150, 98, 30)
PAGE = (242, 230, 198)
PAGED = (198, 178, 138)
RED = (204, 52, 42)


def draw_compass(d, cx, cy, r, ring=True, main=GOLD, light=GOLDL, dark=GOLDD, north=RED):
    if ring:
        w = max(3, int(r * 0.18))
        d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=dark + (255,), width=w)
        d.ellipse((cx - r + w, cy - r + w, cx + r - w, cy + r - w), outline=light + (255,), width=max(1, w // 2))
    tip = r * (0.92 if ring else 1.0)
    side = r * 0.26
    for ang, col in ((-90, north), (90, main), (0, main), (180, main), (-45, light), (45, light), (135, light), (-135, light)):
        a = math.radians(ang)
        k = tip if ang % 90 == 0 else tip * 0.55
        ex, ey = cx + math.cos(a) * k, cy + math.sin(a) * k
        px, py = -math.sin(a) * side, math.cos(a) * side
        if ang % 90 != 0:
            px, py = px * 0.6, py * 0.6
        d.polygon([(ex, ey), (cx + px, cy + py), (cx, cy)], fill=col + (255,))
        d.polygon([(ex, ey), (cx - px, cy - py), (cx, cy)], fill=mix(col, (0, 0, 0), 0.32) + (255,))
    d.ellipse((cx - r * 0.12, cy - r * 0.12, cx + r * 0.12, cy + r * 0.12), fill=dark + (255,))


def icon_logbook():
    img = canvas()
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((30, 20, 110, 116), 9, fill=PAGED + (255,))
    d.rounded_rectangle((30, 16, 106, 110), 9, fill=PAGE + (255,))
    for y in range(26, 106, 7):
        d.line((98, y, 106, y), fill=PAGED + (255,), width=2)
    d.rounded_rectangle((18, 10, 98, 106), 11, fill=LEATHER + (255,))
    d.rounded_rectangle((24, 14, 98, 102), 9, fill=LEATHERL + (255,))
    d.rounded_rectangle((28, 18, 98, 102), 8, fill=LEATHER + (255,))
    d.rounded_rectangle((18, 10, 36, 106), 9, fill=LEATHERD + (255,))
    for y in (24, 54, 84):
        d.rectangle((18, y, 36, y + 5), fill=GOLD + (255,))
    d.rounded_rectangle((44, 22, 90, 94), 7, outline=LEATHERD + (255,), width=3)
    for cy in (10, 106):
        sy = 1 if cy == 10 else -1
        d.polygon([(98, cy), (98 - 16, cy), (98, cy + 16 * sy)], fill=GOLD + (255,))
        d.polygon([(98, cy), (98 - 9, cy), (98, cy + 9 * sy)], fill=GOLDL + (255,))
    draw_compass(d, 67, 58, 22)
    d.polygon([(72, 100), (84, 100), (84, 124), (78, 118), (72, 124)], fill=RED + (255,))
    d.polygon([(72, 100), (76, 100), (76, 120), (72, 124)], fill=mix(RED, (0, 0, 0), 0.3) + (255,))
    return img


def text(d, s, x, y, k, fill, shadow):
    for dx, dy, c in ((k // 2 + 1, k // 2 + 1, shadow), (0, 0, fill)):
        cx = x
        for ch in s:
            for row, line in enumerate(FONT[ch]):
                for col, bit in enumerate(line):
                    if bit == "#":
                        d.rectangle((cx + col * k + dx, y + row * k + dy, cx + col * k + k - 1 + dx, y + row * k + k - 1 + dy), fill=c)
            cx += 6 * k


def pack_icon():
    n = 256
    img = Image.new("RGBA", (n, n), (0, 0, 0, 255))
    px = img.load()
    for y in range(n):
        for x in range(n):
            t = y / n
            c = mix((22, 70, 130), (8, 20, 46), t)
            wave = math.sin(x / 14 + y / 30) * 0.04
            px[x, y] = tuple(min(255, int(ch * (1 + wave))) for ch in c) + (255,)
    d = ImageDraw.Draw(img)
    rnd = random.Random(9)
    for _ in range(60):
        x, y = rnd.randrange(n), rnd.randrange(200)
        d.point((x, y), fill=(255, 255, 255, 180))
    ring = {f"b{i}": {"rotation": [-21 if i else -10, 5, 0]} for i in range(GS.SD.COUNT)}
    limbs = ("rightLeg", "leftLeg", "rightArm", "leftArm")
    img.alpha_composite(kaido_art("dragon", 212, (-0.9, 0.7, -0.5), body=True, cut=limbs, pose=ring, ss=4), (24, 2))
    img.alpha_composite(FM.icon("fruit_seiryu", 88), (40, 114))
    text(d, "TRUEPIECE", 20, 214, 4, (255, 236, 150), (40, 20, 10))
    return img


def sword_pixels(pal, p0=(3.5, 28.5), p1=(28.6, 3.4), sori=1.1, grip=8.2, guard=2.7):
    img = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    px = img.load()
    L = math.dist(p0, p1)
    d = ((p1[0] - p0[0]) / L, (p1[1] - p0[1]) / L)
    n = (-d[1], d[0])
    cap, tsuka = 1.3, 1.3 + grip
    tsuba, habaki = tsuka + 1.6, tsuka + 2.7
    mid = (tsuka + tsuba) / 2
    for y in range(32):
        for x in range(32):
            q = (x + 0.5 - p0[0], y + 0.5 - p0[1])
            u = q[0] * d[0] + q[1] * d[1]
            v = q[0] * n[0] + q[1] * n[1]
            r = math.hypot(u - mid, v)
            col = None
            if r <= guard:
                col = pal["guard_dark"] if r > guard - 0.85 else (pal["guard_hi"] if (u - mid) - v < -0.6 else pal["guard"])
            elif -0.2 <= u < cap and abs(v) <= 1.25:
                col = pal["cap"]
            elif cap <= u < tsuka and abs(v) <= 1.2:
                col = pal["pattern"] if math.floor(u + v) % 2 == 0 and abs(v) < 0.9 else pal["wrap"]
            elif tsuba <= u < habaki and abs(v) <= 1.3:
                col = pal["habaki"]
            elif habaki <= u <= L:
                t = (u - habaki) / (L - habaki)
                vv = v + sori * t * t
                w_spine, w_edge = 1.05 - 0.25 * t, 1.25 - 0.3 * t
                if t > 0.82:
                    w_edge *= max(0.0, 1 - (t - 0.82) / 0.18) ** 0.7
                if -w_spine <= vv <= w_edge:
                    col = pal["edge"] if vv > 0.35 else (pal["spine"] if vv < -0.45 else pal["body"])
            if col:
                px[x, y] = col + (255,)
    return img


GRYPHON_ART = [
    "...............................h",
    "..............................hs",
    ".............................hse",
    "............................hse.",
    "..........................hsre..",
    ".........................hsre...",
    "......................hsrse.....",
    ".....................hsrse......",
    "....................hsrse.......",
    "...................hsrse........",
    "..................hsrse.........",
    ".................hsrse..........",
    "................hsrse...........",
    "...............hsrse............",
    "....f.f.......hsrse.............",
    "....yfyf.f...hsrse..............",
    ".....yyfyfy.hsrse...............",
    "......dyyfyygsre................",
    ".......ddyyyyye.................",
    ".........dyrRyy.................",
    "........wkyRryyy................",
    ".......wkw.yyyyfy...............",
    "......wkw..gdyyyfy..............",
    ".....wkw..gg.dyfyff.............",
    "....wkw..gg...yyfyy.............",
    "...wkw..gg....dyyff.............",
    "..wkw..gg......dyy..............",
    ".gyw.ggg........d...............",
    "gyyyggg.........................",
    "bygyy...........................",
    "b.gy............................",
    "................................",
]


def gryphon_pixels():
    pal = {"h": (250, 252, 255), "s": (186, 194, 212), "e": (120, 128, 152), "r": (196, 24, 44), "R": (255, 96, 104), "f": (255, 240, 176), "y": (240, 190, 70),
           "g": (198, 142, 42), "d": (134, 86, 26), "w": (44, 36, 46), "k": (92, 76, 88), "b": (28, 22, 28)}
    img = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    for y, row in enumerate(GRYPHON_ART):
        for x, c in enumerate(row):
            if c != ".":
                img.putpixel((x, y), pal[c] + (255,))
    return img


def katana(d, x0, y0, x1, y1, w=7, blade=(222, 228, 240), edge=(255, 255, 255), wrap=(240, 240, 236), guard=(232, 186, 70)):
    L = math.hypot(x1 - x0, y1 - y0)
    ux, uy = (x1 - x0) / L, (y1 - y0) / L
    nx, ny = -uy, ux

    def P(a, b):
        return (x0 + ux * a + nx * b, y0 + uy * a + ny * b)
    g = L * 0.3
    d.polygon([P(0, -w * 0.55), P(g, -w * 0.55), P(g, w * 0.55), P(0, w * 0.55)], fill=wrap + (255,))
    for k in range(4):
        a = g * (0.12 + 0.22 * k)
        d.polygon([P(a, 0), P(a + g * 0.08, -w * 0.45), P(a + g * 0.16, 0), P(a + g * 0.08, w * 0.45)], fill=(60, 64, 84, 255))
    cx, cy = P(g, 0)
    d.ellipse((cx - w * 1.25, cy - w * 1.25, cx + w * 1.25, cy + w * 1.25), fill=guard + (255,))
    d.ellipse((cx - w * 0.7, cy - w * 0.7, cx + w * 0.7, cy + w * 0.7), fill=mix(guard, (255, 255, 255), 0.4) + (255,))
    top, bot = [], []
    for i in range(13):
        t = i / 12
        a = g + w * 0.9 + (L - g - w * 0.9) * t
        c = -w * 0.5 * t * t
        hw = w * (0.5 - 0.12 * t) * (1 if t < 0.88 else max(0.0, (1 - t) / 0.12))
        top.append(P(a, c - w * 0.42))
        bot.append(P(a, c + hw))
    d.polygon(top + bot[::-1], fill=blade + (255,))
    d.line(bot, fill=edge + (255,), width=max(2, int(w * 0.3)))


SWORD_ICONS = {
    "wado_ichimonji": lambda: sword_pixels(GB.SWORDS["wado_ichimonji"]["icon"]),
    "gryphon": gryphon_pixels,
}


def power_icon(fid):
    theme = GV.THEMES[P.MENU[f"{fid}:"]["theme"]]
    return K.medal((S, S), S / 2, S / 2, S / 2 - 3, FM.icon(f"fruit_{fid}", S), theme)


DRAW = {
    **{iid: (lambda iid=iid: FM.icon(iid)) for iid in FRUITS},
    **{f"power_{fid}": (lambda fid=fid: power_icon(fid)) for _, fid in FRUITS.values()},
    "seiryu_horns": icon_horns,
    "seiryu_scales": icon_scales,
    "seiryu_dragon_head": icon_dragon_head,
    "seiryu_dragon_roar": lambda: icon_dragon_head(True),
    "seiryu_dragon_body": icon_dragon_body,
    "hito_antlers": icon_hito_antlers,
    "hito_fur": icon_hito_fur,
    "hito_monster_head": icon_hito_monster_head,
    "hito_monster_roar": lambda: icon_hito_monster_head(True),
    "hito_monster_body": icon_hito_monster_body,
    "nika_bound_head": icon_nika_bound_head,
    "nika_bound_body": icon_nika_bound_body,
    "nika_sun_head": icon_nika_sun_head,
    "nika_sun_body": icon_nika_sun_body,
    "daibutsu_head": icon_daibutsu_head,
    "daibutsu_body": icon_daibutsu_body,
    "daibutsu_great": icon_daibutsu_great,
    "pika_light_head": icon_pika_light_head,
    "pika_light_body": icon_pika_light_body,
    "pika_orb": icon_pika_orb,
    **{f"nika_sun_{mood}": (lambda mood=mood: icon_nika_sun_head(mood)) for mood in ("sleep", "grin", "laugh")},
    "logbook": icon_logbook,
    **SWORD_ICONS,
    GSH.ITEM: GSH.icon,
    **{sid: (lambda sid=sid: inked(GSP.icon(sid))) for sid in GSP.SPOILS},
}


def item_json(iid, comps, category="none", folder="items", icon=None):
    wjson(BP / folder / f"{iid}.json", {"format_version": ITEM_FORMAT, "minecraft:item": {
        "description": {"identifier": f"truepiece:{iid}", "menu_category": {"category": category}},
        "components": {"minecraft:icon": {"textures": {"default": f"truepiece_{icon or iid}"}}, **comps}}})


def retired():
    names = {**MOVES, **{iid: v[0] for sw in GB.SWORDS.values() for iid, v in sw["skills"].items()}}
    for iid, name in names.items():
        item_json(iid, {
            "minecraft:display_name": {"value": name},
            "minecraft:max_stack_size": 1,
            "minecraft:tags": {"tags": ["truepiece:move"]},
        }, folder="items/retired", icon="logbook")


FIRST_PERSON_HAND = "(q.equipped_item_any_tag('slot.weapon.mainhand', 'truepiece:move') && !q.is_invisible)"
BLADE_HAND = "(q.equipped_item_any_tag('slot.weapon.mainhand', 'truepiece:blade') && !q.is_invisible)"


def held_files():
    wjson(RP / "animations" / "held.animation.json", {"format_version": "1.10.0", "animations": FM.held_animations()})
    wjson(RP / "models" / "entity" / "empty.geo.json", FM.empty_geometry())
    save(FM.empty_texture(), RP / "textures" / "models" / "truepiece" / "empty.png")
    for fid in FRUITS:
        geo, a = FM.held_geometry(fid)
        wjson(RP / "models" / "entity" / f"held_{fid}.geo.json", geo.json(), compact=True)
        save(a.img, RP / "textures" / "models" / "truepiece" / f"{fid}.png")
        wjson(RP / "attachables" / f"{fid}.json", {"format_version": "1.10.0", "minecraft:attachable": {"description": {
            "identifier": f"truepiece:{fid}",
            "materials": {"default": "entity_alphatest"},
            "textures": {"default": f"textures/models/truepiece/{fid}"},
            "geometry": {"default": f"geometry.truepiece.held_{fid}"},
            "animations": {"third": "animation.truepiece.held.third", "first": "animation.truepiece.held.first",
                           "sway": "animation.truepiece.fruit.sway", "stem": "animation.truepiece.fruit.stem"},
            "scripts": {"animate": [{"third": "!c.is_first_person"}, {"first": "c.is_first_person"}, "sway", "stem"]},
            "render_controllers": ["controller.render.truepiece.default"]}}})
    for _, fid in FRUITS.values():
        iid = f"power_{fid}"
        wjson(RP / "attachables" / f"{iid}.json", {"format_version": "1.10.0", "minecraft:attachable": {"description": {
            "identifier": f"truepiece:{iid}",
            "materials": {"default": "entity_alphatest"},
            "textures": {"default": "textures/models/truepiece/empty"},
            "geometry": {"default": "geometry.truepiece.empty"},
            "render_controllers": ["controller.render.truepiece.default"]}}})
    shown = f"query.get_equipped_item_name(0, 1) == '' || v.mainhand_map_or_photo || {FIRST_PERSON_HAND} || {BLADE_HAND}"
    off = ("v.two_handed_map || (!query.item_is_charged && (v.offhand_map_or_photo || "
           f"(variable.item_use_normalized > 0 && variable.item_use_normalized < 1.0))) || {FIRST_PERSON_HAND}")
    wjson(RP / "render_controllers" / "player_hand.render_controllers.json", {"format_version": "1.8.0", "render_controllers": {
        "controller.render.player.first_person": {
            "geometry": "Geometry.default", "materials": [{"*": "Material.default"}], "textures": ["Texture.default"],
            "part_visibility": [{"*": False}, {"rightArm": shown}, {"rightSleeve": shown}, {"leftArm": off}, {"leftSleeve": off}]}}})


FAMILIES = (("nika_", "bound_", "sun_"), ("dai_", "golden_", "great_", "daibutsu_"), ("hito_", "heavy_", "walk_", "monster_"), ("seiryu_", "hybrid_", "dragon_"))


def family(iid):
    return next((i for i, names in enumerate(FAMILIES) if iid.startswith(names)), len(FAMILIES))


def draw_icons(kind):
    return {iid: finish(fn()) for iid, fn in DRAW.items() if family(iid) == kind}


def main():
    held_files()
    textures = {}
    with Pool(min(4, cpu_count())) as pool:
        drawn = {k: v for d in pool.imap_unordered(draw_icons, range(len(FAMILIES) + 1)) for k, v in d.items()}
    for iid in DRAW:
        save(drawn[iid], ICONS / f"{iid}.png")
        textures[f"truepiece_{iid}"] = {"textures": f"textures/items/truepiece/{iid}"}
    wjson(RP / "textures" / "item_texture.json", {"resource_pack_name": "truepiece", "texture_name": "atlas.items",
                                                   "texture_data": textures})
    for iid, (name, _) in FRUITS.items():
        item_json(iid, {
            "minecraft:display_name": {"value": name},
            "minecraft:max_stack_size": 1,
            "minecraft:food": {"nutrition": 0, "saturation_modifier": 0, "can_always_eat": True},
            "minecraft:use_modifiers": {"use_duration": 1.6, "movement_modifier": 0.35},
            "minecraft:use_animation": "eat",
            "minecraft:glint": True,
            "minecraft:tags": {"tags": ["truepiece:devil_fruit"]},
        }, category="items")
    for iid, (name, fid) in FRUITS.items():
        title, model = name.split("\n")[:2]
        item_json(f"power_{fid}", {
            "minecraft:display_name": {"value": f"{title[:2]}Power of the {title[2:]}\n{model}\n§7Hold it to open your skill menu\n§8Crouch: next skill · Use: cast it"},
            "minecraft:max_stack_size": 1,
            "minecraft:use_modifiers": {"use_duration": HOLD_SECONDS if fid in HOLD else 0.25, "movement_modifier": 1.0},
            "minecraft:can_destroy_in_creative": False,
            "minecraft:tags": {"tags": ["truepiece:move"]},
        })
    retired()
    item_json("logbook", {
        "minecraft:display_name": {"value": "§6Logbook§r\n§7Your TruePiece journal\n§8Use: open · Aim at a player: their card"},
        "minecraft:max_stack_size": 1,
        "minecraft:use_modifiers": {"use_duration": 0.25, "movement_modifier": 1.0},
        "minecraft:cooldown": {"category": "truepiece_logbook", "duration": 0.5},
        "minecraft:can_destroy_in_creative": False,
        "minecraft:tags": {"tags": ["truepiece:logbook"]},
    }, category="items")
    for iid, (name, slot, prot, form) in WEAR.items():
        item_json(iid, {
            "minecraft:display_name": {"value": f"{name}§r\n§7{form}"},
            "minecraft:max_stack_size": 1,
            "minecraft:wearable": {"slot": slot, "protection": prot},
            "minecraft:can_destroy_in_creative": False,
            "minecraft:tags": {"tags": ["truepiece:form"]},
        })
    icon = pack_icon()
    save(icon, BP / "pack_icon.png")
    save(icon, RP / "pack_icon.png")
    lang = ["entity.truepiece:tatsumaki.name=Tatsumaki",
            "entity.truepiece:kaifu.name=Kaifu", "entity.truepiece:drop.name=Devil Fruit",
            "entity.truepiece:reindeer.name=Reindeer", "entity.truepiece:furball.name=Fur Ball",
            "entity.truepiece:toon.name=Rubber Ground",
            "entity.truepiece:thunder.name=Thunder",
            "entity.truepiece:shockwave.name=Shockwave", "entity.truepiece:lotus.name=Lotus",
            "entity.truepiece:sun.name=Amaterasu", "entity.truepiece:laser.name=Laser", *GB.LANG, *GK.LANG, *GKD.LANG, *GSH.LANG, *GHK.LANG, *GG.LANG]
    (RP / "texts" / "en_US.lang").write_text("\n".join(lang) + "\n")
    print("items written:", len(DRAW))


if __name__ == "__main__":
    main()
