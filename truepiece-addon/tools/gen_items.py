#!/usr/bin/env python3
import math
import random

from PIL import Image, ImageDraw, ImageFilter

import fruit_model as FM
from tp_kit import BP, ITEM_FORMAT, RP, mix, save, wjson

S = 128
ICONS = RP / "textures" / "items" / "truepiece"

FRUITS = {
    "fruit_seiryu": ("§bUo Uo no Mi§r\n§3Model: Seiryu\n§8Mythical Zoan · Devil Fruit", "seiryu"),
}

MOVES = {
    "seiryu_bolo": ("§6Bolo Breath", "Breathe a torrent of dragon fire"),
    "seiryu_kaifu": ("§bKaifu", "Fire crescent blades of wind"),
    "seiryu_clouds": ("§dFlame Clouds", "Walk on burning clouds in mid-air"),
    "seiryu_thunder": ("§eThunder Bagua", "Dash in and smash with thunder"),
    "seiryu_hybrid": ("§3Hybrid Form", "Horns, scales and a dragon's tail"),
    "seiryu_tatsumaki": ("§fTatsumaki", "Raise a tornado that lifts your foes"),
    "seiryu_dragon": ("§9Dragon Form", "Become the Azure Dragon and fly"),
    "hybrid_ragnaraku": ("§6Ragnaraku", "Hybrid · Leap and crash down in a shockwave"),
    "hybrid_kamaitachi": ("§aKamaitachi", "Hybrid · A wide fan of wind scythes"),
    "hybrid_tail": ("§3Dragon Tail", "Hybrid · Sweep everything around you away"),
    "dragon_bolo": ("§cBolo Breath: Full Power", "Dragon · A burning beam of dragon fire"),
    "dragon_rajin": ("§eKamaitachi Rajin", "Dragon · Giant wind scythes charged with thunder"),
    "dragon_twister": ("§bDragon Twister", "Dragon · Spin into a storm that swallows your foes"),
}

WEAR = {
    "seiryu_horns": ("§bSeiryu Horns", "slot.armor.head", 4),
    "seiryu_scales": ("§bSeiryu Scales", "slot.armor.chest", 9),
}

NAVY = (16, 30, 58)
AZ = (62, 140, 204)
AZL = (140, 206, 244)
AZD = (24, 66, 120)


def canvas():
    return Image.new("RGBA", (S, S), (0, 0, 0, 0))


def finish(img, outline=(10, 16, 30), size=32):
    small = img.resize((size, size), Image.LANCZOS)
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


def radial(img, cx, cy, r, inner, outer, mask_fn=None):
    px = img.load()
    for x in range(max(0, int(cx - r)), min(S, int(cx + r) + 1)):
        for y in range(max(0, int(cy - r)), min(S, int(cy + r) + 1)):
            d = math.hypot(x - cx, y - cy) / r
            if d <= 1 and (mask_fn is None or mask_fn(x, y)):
                px[x, y] = mix(inner, outer, d) + (255,)


def poly(d, pts, cx, cy, k, fill):
    d.polygon([(cx + x * k, cy + y * k) for x, y in pts], fill=fill)


def badge(rim=AZ, core=(26, 44, 82), edge=(8, 16, 34)):
    img = canvas()
    d = ImageDraw.Draw(img)
    d.ellipse((4, 4, 124, 124), fill=edge + (255,))
    d.ellipse((9, 9, 119, 119), fill=rim + (255,))
    d.ellipse((13, 13, 115, 115), fill=mix(rim, (255, 255, 255), 0.35) + (255,))
    d.ellipse((17, 17, 111, 111), fill=edge + (255,))
    radial(img, 64, 58, 46, mix(core, (255, 255, 255), 0.12), core)
    return img, d


FLAME = [(0, -1.0), (0.18, -0.55), (0.45, -0.78), (0.4, -0.28), (0.64, -0.12), (0.56, 0.34), (0.34, 0.68), (0, 0.8),
         (-0.34, 0.68), (-0.56, 0.34), (-0.62, -0.06), (-0.4, -0.32), (-0.5, -0.72), (-0.16, -0.46)]


def draw_flame(d, cx, cy, k, cols=((214, 60, 26), (250, 136, 36), (255, 210, 80), (255, 248, 214))):
    for scale, c in zip((1.0, 0.74, 0.5, 0.26), cols):
        poly(d, FLAME, cx, cy + (1 - scale) * k * 0.45, k * scale, c + (255,))


def icon_bolo():
    img, d = badge(rim=(216, 92, 40))
    draw_flame(d, 64, 66, 44)
    return img


def icon_kaifu():
    img, d = badge(rim=(120, 200, 240))
    for i, (r, c) in enumerate(((44, (150, 220, 250)), (33, (210, 244, 255)), (22, (255, 255, 255)))):
        box = (64 - r - 6 + i * 6, 64 - r, 64 + r - 6 + i * 6, 64 + r)
        d.arc(box, 205, 335, fill=c + (255,), width=9 - i)
    return img


def icon_clouds():
    img, d = badge(rim=(232, 120, 150))
    for x, y, r in ((44, 74, 18), (64, 64, 22), (86, 72, 18), (62, 80, 18)):
        d.ellipse((x - r, y - r, x + r, y + r), fill=(250, 176, 150, 255))
    for x, y, r in ((50, 66, 9), (66, 56, 11), (84, 64, 8)):
        d.ellipse((x - r, y - r, x + r, y + r), fill=(255, 226, 210, 255))
    for x in (46, 64, 82):
        draw_flame(d, x, 40 + (8 if x != 64 else 0), 12)
    return img


BOLT = [(-0.05, -1.0), (0.42, -1.0), (0.12, -0.18), (0.46, -0.18), (-0.3, 1.0), (-0.06, 0.1), (-0.42, 0.1)]


def icon_thunder():
    img, d = badge(rim=(240, 200, 60))
    poly(d, BOLT, 66, 64, 46, (255, 214, 50, 255))
    poly(d, BOLT, 66, 64, 30, (255, 250, 210, 255))
    return img


def horn_pts(side, cx, cy, k):
    pts = []
    for i in range(11):
        t = i / 10
        x = side * (0.25 + 0.55 * t - 0.25 * t * t)
        y = 0.35 - 1.25 * t + 0.2 * t * t * t
        w = 0.22 * (1 - t) + 0.03
        pts.append((x - side * w, y))
    for i in range(10, -1, -1):
        t = i / 10
        x = side * (0.25 + 0.55 * t - 0.25 * t * t)
        y = 0.35 - 1.25 * t + 0.2 * t * t * t
        w = 0.22 * (1 - t) + 0.03
        pts.append((x + side * w, y + 0.06))
    return [(cx + x * k, cy + y * k) for x, y in pts]


def draw_horns(d, cx, cy, k):
    for side in (-1, 1):
        d.polygon(horn_pts(side, cx, cy, k), fill=(206, 160, 82, 255))
        d.polygon(horn_pts(side, cx + side * 3, cy + 2, k * 0.86), fill=(246, 226, 168, 255))


def icon_hybrid():
    img, d = badge(rim=(70, 160, 220))
    draw_horns(d, 64, 76, 46)
    for i in range(4):
        y = 84 + (i % 2) * 6
        x = 40 + i * 16
        d.pieslice((x - 9, y - 9, x + 9, y + 9), 0, 180, fill=AZL + (255,))
    return img


def icon_tatsumaki():
    img, d = badge(rim=(180, 224, 244))
    for i in range(7):
        w = 42 - i * 5.5
        y = 34 + i * 9
        c = mix((255, 255, 255), (130, 206, 240), i / 6)
        d.arc((64 - w + (i % 2) * 4, y - 6, 64 + w + (i % 2) * 4, y + 6), 0, 360, fill=c + (255,), width=5)
    return img


def draw_dragon_head(d, cx, cy, k, face=1):
    def P(pts, fill):
        d.polygon([(cx + face * x * k, cy + y * k) for x, y in pts], fill=fill + (255,))
    P([(-0.7, -0.35), (-0.2, -0.55), (0.35, -0.45), (0.9, -0.22), (0.95, 0.02), (0.4, 0.05), (0.2, 0.25),
       (-0.3, 0.42), (-0.72, 0.3)], AZ)
    P([(0.2, 0.08), (0.88, 0.08), (0.75, 0.28), (0.25, 0.32)], (236, 214, 150))
    P([(-0.25, -0.5), (-0.62, -1.0), (-0.5, -0.98), (-0.08, -0.52)], (236, 216, 156))
    P([(-0.05, -0.5), (-0.3, -0.95), (-0.18, -0.95), (0.1, -0.48)], (252, 244, 214))
    P([(-0.72, -0.3), (-1.0, -0.45), (-0.98, 0.1), (-0.8, 0.45), (-0.62, 0.3)], (244, 240, 226))
    P([(0.85, 0.0), (1.05, 0.3), (0.95, 0.32), (0.78, 0.06)], (244, 240, 226))
    d.ellipse((cx + face * 0.12 * k - 5, cy - 0.3 * k - 4, cx + face * 0.12 * k + 5, cy - 0.3 * k + 4), fill=(255, 200, 60, 255))
    d.ellipse((cx + face * 0.14 * k - 1.5, cy - 0.3 * k - 4, cx + face * 0.14 * k + 1.5, cy - 0.3 * k + 4), fill=(10, 8, 10, 255))


def icon_dragon():
    img, d = badge(rim=(46, 110, 200))
    draw_dragon_head(d, 60, 70, 44)
    return img


def icon_ragnaraku():
    img, d = badge(rim=(226, 150, 60))
    for i in range(12):
        a = i / 12 * math.pi * 2
        d.line((64, 78, 64 + math.cos(a) * 40, 78 + math.sin(a) * 22), fill=(255, 196, 80, 255), width=4)
    d.ellipse((30, 62, 98, 94), outline=(255, 236, 170, 255), width=5)
    d.polygon([(52, 22), (76, 22), (72, 60), (56, 60)], fill=(120, 84, 60, 255))
    d.polygon([(48, 18), (80, 18), (78, 30), (50, 30)], fill=(150, 110, 80, 255))
    poly(d, BOLT, 88, 42, 16, (255, 230, 90, 255))
    return img


def icon_kamaitachi():
    img, d = badge(rim=(110, 200, 130))
    for i, (cx, cy) in enumerate(((48, 52), (64, 66), (80, 80))):
        r = 30
        d.arc((cx - r, cy - r, cx + r, cy + r), 200, 300, fill=(214, 255, 220, 255), width=8)
        d.arc((cx - r + 5, cy - r + 5, cx + r - 5, cy + r - 5), 210, 290, fill=(110, 214, 140, 255), width=3)
    return img


def icon_tail():
    img, d = badge(rim=(60, 170, 200))
    pts = []
    for i in range(30):
        t = i / 29
        a = math.pi * (0.15 + 1.35 * t)
        r = 40 - 18 * t
        pts.append((64 + math.cos(a) * r, 64 + math.sin(a) * r))
    for i, (x, y) in enumerate(pts):
        w = 11 - i * 0.28
        d.ellipse((x - w, y - w, x + w, y + w), fill=(AZ if i % 2 else AZL) + (255,))
    x, y = pts[-1]
    d.ellipse((x - 9, y - 9, x + 9, y + 9), fill=(244, 240, 226, 255))
    for a in range(0, 360, 45):
        d.line((64 + math.cos(math.radians(a)) * 44, 64 + math.sin(math.radians(a)) * 44,
                64 + math.cos(math.radians(a)) * 52, 64 + math.sin(math.radians(a)) * 52), fill=(255, 255, 255, 255), width=3)
    return img


def icon_dragon_bolo():
    img, d = badge(rim=(200, 60, 40), core=(40, 20, 30))
    d.polygon([(40, 52), (122, 40), (122, 88), (40, 76)], fill=(250, 120, 40, 255))
    d.polygon([(40, 58), (122, 52), (122, 76), (40, 70)], fill=(255, 220, 110, 255))
    d.polygon([(40, 62), (122, 60), (122, 68), (40, 66)], fill=(255, 252, 230, 255))
    draw_dragon_head(d, 34, 66, 26)
    return img


def icon_rajin():
    img, d = badge(rim=(240, 210, 70), core=(30, 30, 60))
    for i, r in enumerate((44, 32)):
        d.arc((64 - r - 8, 64 - r, 64 + r - 8, 64 + r), 210, 330, fill=((255, 255, 255) if i else (150, 220, 255)) + (255,), width=9)
    poly(d, BOLT, 70, 70, 30, (255, 220, 60, 255))
    poly(d, BOLT, 70, 70, 18, (255, 250, 220, 255))
    return img


def icon_twister():
    img, d = badge(rim=(90, 150, 230))
    for i in range(6):
        w = 40 - i * 5
        y = 36 + i * 11
        d.arc((64 - w, y - 7, 64 + w, y + 7), 0, 360, fill=mix((255, 255, 255), (140, 200, 240), i / 5) + (255,), width=5)
    for i in range(16):
        a = i / 16 * math.pi * 2.2
        x, y = 64 + math.cos(a) * (44 - i), 40 + i * 4.4
        d.ellipse((x - 5, y - 5, x + 5, y + 5), fill=(AZ if i % 2 else AZL) + (255,))
    return img


def icon_horns():
    img = canvas()
    d = ImageDraw.Draw(img)
    draw_horns(d, 64, 96, 74)
    return img


def icon_scales():
    img = canvas()
    d = ImageDraw.Draw(img)
    d.polygon([(26, 20), (50, 14), (78, 14), (102, 20), (110, 60), (96, 112), (32, 112), (18, 60)], fill=AZD + (255,))
    for row in range(7):
        for col in range(6):
            x = 30 + col * 14 + (7 if row % 2 else 0)
            y = 26 + row * 12
            if 22 <= x <= 106:
                d.pieslice((x - 8, y - 8, x + 8, y + 8), 0, 180, fill=(AZL if (row + col) % 3 == 0 else AZ) + (255,))
    d.polygon([(52, 14), (76, 14), (72, 112), (56, 112)], fill=(236, 214, 150, 255))
    for y in range(22, 110, 10):
        d.line((54, y, 74, y), fill=(196, 166, 102, 255), width=2)
    return img


FONT = {
    "T": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    "R": ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
    "U": ["#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "E": ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
    "P": ["####.", "#...#", "#...#", "####.", "#....", "#....", "#...."],
    "I": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "#####"],
    "C": [".####", "#....", "#....", "#....", "#....", "#....", ".####"],
}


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
    for i in range(120):
        ang = i / 120 * math.pi * 2
        r = 92 + math.sin(ang * 3) * 6
        x, y = 128 + math.cos(ang) * r, 112 + math.sin(ang) * r * 0.82
        s = 15 - abs(math.sin(ang * 0.5)) * 6
        col = AZL if i % 3 == 0 else AZ
        d.ellipse((x - s, y - s, x + s, y + s), fill=col + (255,), outline=AZD + (255,), width=2)
    fruit = FM.icon("fruit_seiryu", 150)
    img.alpha_composite(fruit, (53, 30))
    head = canvas()
    draw_dragon_head(ImageDraw.Draw(head), 64, 64, 50, face=-1)
    img.alpha_composite(head.resize((96, 96), Image.LANCZOS), (150, 8))
    text(d, "TRUEPIECE", 20, 214, 4, (255, 236, 150), (40, 20, 10))
    for _ in range(40):
        x, y = rnd.randrange(n), rnd.randrange(200)
        d.point((x, y), fill=(255, 255, 255, 180))
    return img


DRAW = {
    "fruit_seiryu": lambda: FM.icon("fruit_seiryu"), "seiryu_bolo": icon_bolo, "seiryu_kaifu": icon_kaifu, "seiryu_clouds": icon_clouds,
    "seiryu_thunder": icon_thunder, "seiryu_hybrid": icon_hybrid, "seiryu_tatsumaki": icon_tatsumaki,
    "seiryu_dragon": icon_dragon, "seiryu_horns": icon_horns, "seiryu_scales": icon_scales,
    "hybrid_ragnaraku": icon_ragnaraku, "hybrid_kamaitachi": icon_kamaitachi, "hybrid_tail": icon_tail,
    "dragon_bolo": icon_dragon_bolo, "dragon_rajin": icon_rajin, "dragon_twister": icon_twister,
}


def item_json(iid, comps, category="none"):
    wjson(BP / "items" / f"{iid}.json", {"format_version": ITEM_FORMAT, "minecraft:item": {
        "description": {"identifier": f"truepiece:{iid}", "menu_category": {"category": category}},
        "components": {"minecraft:icon": {"textures": {"default": f"truepiece_{iid}"}}, **comps}}})


FIRST_PERSON_HAND = "q.equipped_item_any_tag('slot.weapon.mainhand', 'truepiece:move')"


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
    for iid in MOVES:
        wjson(RP / "attachables" / f"{iid}.json", {"format_version": "1.10.0", "minecraft:attachable": {"description": {
            "identifier": f"truepiece:{iid}",
            "materials": {"default": "entity_alphatest"},
            "textures": {"default": "textures/models/truepiece/empty"},
            "geometry": {"default": "geometry.truepiece.empty"},
            "render_controllers": ["controller.render.truepiece.default"]}}})
    shown = f"query.get_equipped_item_name(0, 1) == '' || v.mainhand_map_or_photo || {FIRST_PERSON_HAND}"
    off = ("v.two_handed_map || (!query.item_is_charged && (v.offhand_map_or_photo || "
           "(variable.item_use_normalized > 0 && variable.item_use_normalized < 1.0)))")
    wjson(RP / "render_controllers" / "player_hand.render_controllers.json", {"format_version": "1.8.0", "render_controllers": {
        "controller.render.player.first_person": {
            "geometry": "Geometry.default", "materials": [{"*": "Material.default"}], "textures": ["Texture.default"],
            "part_visibility": [{"*": False}, {"rightArm": shown}, {"rightSleeve": shown}, {"leftArm": off}, {"leftSleeve": off}]}}})


def main():
    held_files()
    textures = {}
    for iid, fn in DRAW.items():
        save(finish(fn()), ICONS / f"{iid}.png")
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
    for iid, (name, lore) in MOVES.items():
        item_json(iid, {
            "minecraft:display_name": {"value": f"{name}§r\n§7{lore}\n§8Use: cast · Sneak + use: fruit menu"},
            "minecraft:max_stack_size": 1,
            "minecraft:use_modifiers": {"use_duration": 0.25, "movement_modifier": 1.0},
            "minecraft:cooldown": {"category": f"truepiece_{iid}", "duration": 0.1},
            "minecraft:can_destroy_in_creative": False,
            "minecraft:tags": {"tags": ["truepiece:move"]},
        })
    for iid, (name, slot, prot) in WEAR.items():
        item_json(iid, {
            "minecraft:display_name": {"value": f"{name}§r\n§7Hybrid Form"},
            "minecraft:max_stack_size": 1,
            "minecraft:wearable": {"slot": slot, "protection": prot},
            "minecraft:can_destroy_in_creative": False,
            "minecraft:tags": {"tags": ["truepiece:form"]},
        })
    icon = pack_icon()
    save(icon, BP / "pack_icon.png")
    save(icon, RP / "pack_icon.png")
    lang = ["entity.truepiece:seiryu.name=Seiryu", "entity.truepiece:tatsumaki.name=Tatsumaki",
            "entity.truepiece:kaifu.name=Kaifu", "entity.truepiece:drop.name=Devil Fruit"]
    (RP / "texts" / "en_US.lang").write_text("\n".join(lang) + "\n")
    print("items written:", len(DRAW))


if __name__ == "__main__":
    main()
