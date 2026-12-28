#!/usr/bin/env python3
import math
import random

from PIL import Image, ImageChops, ImageDraw, ImageFilter

import fruit_model as FM
import gen_blades as GB
import gen_daibutsu as GD
import gen_hito as GH
import gen_kizaru as GK
import gen_nika as GN
import gen_pika as GP
import gen_seiryu as GS
import gen_ship as GSH
from tp_kit import BP, ITEM_FORMAT, RP, bone_transforms, clamp, cube_face_points, mix, save, wjson

S = 128
ICONS = RP / "textures" / "items" / "truepiece"

FRUITS = {
    "fruit_seiryu": ("§bUo Uo no Mi§r\n§3Model: Seiryu\n§8Mythical Zoan · Devil Fruit", "seiryu"),
    "fruit_hito": ("§dHito Hito no Mi§r\n§5Model: Human\n§8Zoan · Devil Fruit", "hito"),
    "fruit_nika": ("§fHito Hito no Mi§r\n§eModel: Nika\n§8Mythical Zoan · Devil Fruit", "nika"),
    "fruit_daibutsu": ("§6Hito Hito no Mi§r\n§eModel: Daibutsu\n§8Mythical Zoan · Devil Fruit", "daibutsu"),
    "fruit_pika": ("§ePika Pika no Mi§r\n§6Light-Light Fruit\n§8Logia · Devil Fruit", "pika"),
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
    "hito_cross": ("§dKokutei Cross", "Cross your hooves and strike in an X"),
    "hito_guard": ("§6Guard Point", "Puff up into a ball of fur that bounces attacks back"),
    "hito_jump": ("§aJumping Point", "Spring high on reindeer legs and stomp down"),
    "hito_horn": ("§eHorn Point", "Charge with great antlers and toss your foe"),
    "hito_scope": ("§cBrain Point: Scope", "Mark your foes' weak points for extra damage"),
    "hito_rumble": ("§6Rumble Ball", "Faster skills and more power for 40 seconds"),
    "hito_heavy": ("§4Heavy Point", "Become a huge, strong reindeer-man"),
    "hito_walk": ("§2Walk Point", "Become a swift reindeer"),
    "hito_monster": ("§4Monster Point", "With a Rumble Ball, become a giant raging monster"),
    "heavy_gong": ("§6Heavy Gong", "Heavy Point · A crushing hoof punch"),
    "heavy_roseo": ("§dKokutei Roseo", "Heavy Point · Rush in with blossom-shaped hoof strikes"),
    "heavy_palme": ("§bKokutei Palme", "Heavy Point · A palm strike that blasts the air"),
    "walk_stampede": ("§2Stampede", "Walk Point · Charge and trample everything ahead"),
    "walk_quake": ("§6Hoof Quake", "Walk Point · Rear up and shake the ground"),
    "walk_toss": ("§eAntler Toss", "Walk Point · Hook a foe and fling it overhead"),
    "monster_smash": ("§6Monster Smash", "Monster Point · Slam the ground with both fists"),
    "monster_roar": ("§cMonster Roar", "Monster Point · A roar that blasts foes back"),
    "monster_rampage": ("§4Rampage", "Monster Point · Swing wildly at everything ahead"),
    "nika_pistol": ("§6Gomu Gomu no Pistol", "Stretch your arm into a long-range punch"),
    "nika_gatling": ("§eGomu Gomu no Gatling", "A storm of stretching punches"),
    "nika_rocket": ("§bGomu Gomu no Rocket", "Grab something far away and slingshot to it"),
    "nika_bazooka": ("§cGomu Gomu no Bazooka", "A double palm strike that blasts foes away"),
    "nika_gear2": ("§dGear Second", "Pump your blood for speed and power for 40 seconds"),
    "nika_elephant": ("§4Gear Third: Elephant Gun", "Blow up a giant arm and bring it crashing down"),
    "nika_gear4": ("§cGear Fourth: Boundman", "Coat your inflated body in haki and bounce"),
    "nika_gear5": ("§fGear Fifth", "Awaken the Sun God and fight with rubber freedom"),
    "bound_kong": ("§cKong Gun", "Boundman · A compressed haki fist that blasts out"),
    "bound_culverin": ("§4Culverin", "Boundman · A haki fist that chases its target"),
    "bound_leo": ("§6Leo Bazooka", "Boundman · A twin palm strike of hardened haki"),
    "nika_bajrang": ("§eBajrang Gun", "Gear Fifth · Grow a giant fist and drive it through"),
    "nika_thunder": ("§bThunder Grab", "Gear Fifth · Catch lightning and hurl it"),
    "nika_toon": ("§fRubber World", "Gear Fifth · Turn the ground to rubber and bounce your foes"),
    "dai_palm": ("§6Shockwave Palm", "Thrust a palm and blast a shockwave ahead"),
    "dai_clap": ("§eTemple Clap", "Clap your hands and ring a shockwave all around"),
    "dai_drop": ("§dHeaven's Descent", "Leap up and land in a golden shockwave"),
    "dai_wave": ("§bRolling Shockwave", "Send a shockwave rolling along the ground"),
    "dai_lotus": ("§aLotus Meditation", "Sit on a lotus to heal and keep foes away"),
    "dai_golden": ("§6Golden Buddha", "Turn golden: tougher, with mightier shockwaves"),
    "dai_great": ("§eGreat Buddha", "Become a towering golden Buddha"),
    "golden_palm": ("§6Buddha Palm", "Golden Buddha · A palm strike that echoes in a ring"),
    "golden_barrage": ("§eThousand Palms", "Golden Buddha · A flurry of shockwave palms"),
    "golden_roar": ("§cLion's Roar", "Golden Buddha · A roar that stuns and weakens foes"),
    "great_palm": ("§6Great Palm", "Great Buddha · A giant palm that flattens the field ahead"),
    "great_clap": ("§eHeavenly Clap", "Great Buddha · A thunderous clap that launches all around"),
    "great_press": ("§dGreat Seal", "Great Buddha · Press the earth and send rings rolling out"),
    "pika_beam": ("§ePika Beam", "Fire a laser from your fingertip that explodes"),
    "pika_kick": ("§6Light Kick", "Flash forward at the speed of light and kick"),
    "pika_mirror": ("§fYata no Kagami", "Hold to fly as an orb of light where you look"),
    "pika_jewels": ("§eYasakani no Magatama", "A barrage of exploding pearls of light"),
    "pika_flash": ("§fBlinding Flash", "A burst of light that blinds everyone around you"),
    "pika_light": ("§fPure Light", "Become a being of pure light"),
    "light_sword": ("§eAma no Murakumo", "Pure Light · Cut three times with a sword of light"),
    "light_flight": ("§6Speed of Light", "Pure Light · Hold to fly as light and ram your foes"),
    "light_sun": ("§6Amaterasu", "Pure Light · Hurl a small sun that burns and blinds"),
}

HOLD = ("pika_mirror", "light_flight")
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

NAVY = (16, 30, 58)
AZ = (62, 140, 204)
AZL = (140, 206, 244)
AZD = (24, 66, 120)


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


HP = (214, 92, 148)
HPL = (252, 182, 214)
HPD = (128, 30, 86)
FUR = (128, 80, 46)
FURL = (178, 126, 78)
FURD = (78, 46, 26)
CRM = (238, 224, 198)
HOOF = (54, 42, 38)
HOOFL = (100, 84, 74)
NOSE = (52, 92, 196)
NOSEL = (150, 190, 250)
ANT = (220, 198, 152)
ANTD = (140, 106, 68)
INKC = (18, 12, 10)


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


def draw_hoof(d, cx, cy, k, tilt=0):
    pts = [(-0.5, -0.55), (0.5, -0.55), (0.55, 0.35), (0.42, 0.6), (-0.42, 0.6), (-0.55, 0.35)]
    rot = math.radians(tilt)

    def R(x, y):
        return (cx + (x * math.cos(rot) - y * math.sin(rot)) * k, cy + (x * math.sin(rot) + y * math.cos(rot)) * k)
    d.polygon([R(x, y) for x, y in pts], fill=HOOF + (255,))
    d.polygon([R(x * 0.8, y * 0.8 - 0.08) for x, y in pts[:3]] + [R(-0.44, 0.2)], fill=HOOFL + (255,))
    d.line((R(0, 0.1), R(0, 0.6)), fill=INKC + (255,), width=max(2, int(k * 0.09)))
    d.rectangle((min(R(-0.55, -0.85)[0], R(0.55, -0.55)[0]), R(0, -0.95)[1], max(R(-0.55, -0.85)[0], R(0.55, -0.55)[0]),
                 R(0, -0.55)[1]), fill=FUR + (255,))


def draw_eye(d, x, y, r):
    d.ellipse((x - r, y - r, x + r, y + r), fill=INKC + (255,))
    d.ellipse((x - r * 0.35 - r * 0.3, y - r * 0.6, x + r * 0.1 - r * 0.3, y - r * 0.15), fill=(255, 255, 255, 255))


def draw_nose(d, x, y, w, h):
    d.ellipse((x - w, y - h, x + w, y + h), fill=NOSE + (255,))
    d.ellipse((x - w * 0.6, y - h * 0.75, x - w * 0.05, y - h * 0.2), fill=NOSEL + (255,))


def draw_reindeer_face(d, cx, cy, k):
    draw_antlers(d, cx, cy - 0.42 * k, k * 0.95, w=max(4, int(k * 0.12)))
    for side in (-1, 1):
        ex = cx + side * 0.62 * k
        d.polygon([(cx + side * 0.36 * k, cy - 0.3 * k), (ex + side * 0.3 * k, cy - 0.52 * k), (ex + side * 0.1 * k, cy - 0.16 * k)],
                  fill=FURL + (255,))
        d.polygon([(cx + side * 0.42 * k, cy - 0.3 * k), (ex + side * 0.2 * k, cy - 0.44 * k), (ex + side * 0.06 * k, cy - 0.22 * k)],
                  fill=(214, 150, 128, 255))
    d.rounded_rectangle((cx - 0.46 * k, cy - 0.5 * k, cx + 0.46 * k, cy + 0.36 * k), radius=0.18 * k, fill=FUR + (255,))
    d.rounded_rectangle((cx - 0.3 * k, cy + 0.02 * k, cx + 0.3 * k, cy + 0.56 * k), radius=0.14 * k, fill=(168, 120, 80, 255))
    for side in (-1, 1):
        draw_eye(d, cx + side * 0.24 * k, cy - 0.18 * k, 0.09 * k)
    draw_nose(d, cx, cy + 0.14 * k, 0.17 * k, 0.11 * k)
    d.line((cx - 0.16 * k, cy + 0.42 * k, cx + 0.16 * k, cy + 0.42 * k), fill=FURD + (255,), width=max(2, int(k * 0.05)))


def draw_reindeer_side(d, cx, cy, k):
    def P(pts, fill):
        d.polygon([(cx + x * k, cy + y * k) for x, y in pts], fill=fill + (255,))
    P([(-0.9, 0.1), (0.2, 0.05), (0.55, -0.3), (0.95, -0.22), (1.0, 0.0), (0.62, 0.12), (0.45, 0.38), (-0.9, 0.52)], FUR)
    P([(0.48, -0.05), (0.62, 0.12), (0.4, 0.42), (0.28, 0.38)], CRM)
    P([(0.82, -0.18), (1.0, -0.12), (1.0, 0.04), (0.86, 0.02)], (168, 120, 80))
    d.ellipse((cx + 0.94 * k - 5, cy - 0.12 * k - 4, cx + 0.94 * k + 5, cy - 0.12 * k + 4), fill=NOSE + (255,))
    draw_eye(d, cx + 0.66 * k, cy - 0.2 * k, 0.05 * k)
    for x0 in (-0.78, -0.5, 0.0, 0.22):
        P([(x0, 0.45), (x0 + 0.13, 0.45), (x0 + 0.13, 0.88), (x0, 0.88)], FURD)
        P([(x0 - 0.02, 0.86), (x0 + 0.15, 0.86), (x0 + 0.15, 0.96), (x0 - 0.02, 0.96)], HOOF)
    P([(-0.9, 0.12), (-1.02, 0.02), (-0.96, 0.26)], CRM)
    for i, (dx, dy) in enumerate(((0.0, -0.7), (0.28, -0.55))):
        x0, y0 = cx + 0.6 * k, cy - 0.28 * k
        d.line((x0, y0, x0 - 0.18 * k + dx * k * 0.4, y0 + dy * k), fill=ANTD + (255,), width=7)
        d.line((x0, y0, x0 - 0.18 * k + dx * k * 0.4, y0 + dy * k), fill=ANT + (255,), width=4)


def draw_blossom(d, cx, cy, r, col=(255, 156, 200), core=(255, 236, 160)):
    for i in range(5):
        a = math.radians(i * 72 - 90)
        px, py = cx + math.cos(a) * r * 0.55, cy + math.sin(a) * r * 0.55
        d.ellipse((px - r * 0.48, py - r * 0.48, px + r * 0.48, py + r * 0.48), fill=col + (255,))
    d.ellipse((cx - r * 0.24, cy - r * 0.24, cx + r * 0.24, cy + r * 0.24), fill=core + (255,))


def draw_fur_ball(d, cx, cy, r):
    for i in range(18):
        a = math.radians(i * 20)
        x, y = cx + math.cos(a) * r * 0.92, cy + math.sin(a) * r * 0.92
        d.ellipse((x - r * 0.2, y - r * 0.2, x + r * 0.2, y + r * 0.2), fill=FURD + (255,))
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=FUR + (255,))
    for i in range(14):
        a = math.radians(i * 26 + 8)
        x, y = cx + math.cos(a) * r * 0.62, cy + math.sin(a) * r * 0.62
        d.arc((x - r * 0.2, y - r * 0.2, x + r * 0.2, y + r * 0.2), 200, 340, fill=FURL + (255,), width=3)
    for side in (-1, 1):
        draw_eye(d, cx + side * r * 0.26, cy - r * 0.05, r * 0.11)
    draw_nose(d, cx, cy + r * 0.2, r * 0.14, r * 0.09)


def icon_hito_cross():
    img, d = badge(rim=HP, core=(60, 24, 48))
    for ang in (45, -45):
        a = math.radians(ang)
        dx, dy = math.cos(a) * 42, math.sin(a) * 42
        d.line((64 - dx, 64 - dy, 64 + dx, 64 + dy), fill=HPD + (255,), width=20)
        d.line((64 - dx, 64 - dy, 64 + dx, 64 + dy), fill=HPL + (255,), width=10)
    d.ellipse((50, 50, 78, 78), fill=(255, 255, 255, 255))
    draw_hoof(d, 34, 36, 18, -45)
    draw_hoof(d, 94, 36, 18, 45)
    return img


def icon_hito_guard():
    img, d = badge(rim=(220, 150, 80), core=(54, 36, 30))
    draw_fur_ball(d, 64, 64, 40)
    return img


def icon_hito_jump():
    img, d = badge(rim=(110, 200, 110), core=(28, 52, 36))
    for i, x in enumerate((40, 64, 88)):
        d.line((x, 84 - (i % 2) * 8, x, 40 - (i % 2) * 8), fill=(200, 255, 200, 255), width=5)
    d.polygon([(64, 20), (86, 46), (42, 46)], fill=(255, 255, 255, 255))
    for x, y, r in ((40, 100, 12), (64, 104, 14), (88, 100, 12)):
        d.ellipse((x - r, y - r * 0.6, x + r, y + r * 0.6), fill=(210, 190, 150, 255))
    draw_hoof(d, 64, 76, 22)
    return img


def icon_hito_horn():
    img, d = badge(rim=(236, 196, 80), core=(54, 40, 24))
    for i in range(4):
        y = 46 + i * 14
        d.line((14 + i * 3, y, 40 + i * 3, y), fill=(255, 236, 170, 255), width=4)
    draw_antlers(d, 74, 98, 62, w=8, spread=0.9)
    return img


def icon_hito_scope():
    img, d = badge(rim=(220, 60, 60), core=(36, 16, 20))
    d.ellipse((30, 30, 98, 98), outline=(255, 80, 80, 255), width=6)
    for a0, a1 in (((64, 18), (64, 44)), ((64, 84), (64, 110)), ((18, 64), (44, 64)), ((84, 64), (110, 64))):
        d.line((a0, a1), fill=(255, 80, 80, 255), width=6)
    d.ellipse((58, 58, 70, 70), fill=(255, 220, 220, 255))
    return img


def icon_hito_rumble():
    img, d = badge(rim=(250, 200, 60), core=(60, 40, 20))
    d.ellipse((30, 30, 98, 98), fill=(250, 196, 40, 255))
    d.ellipse((36, 34, 92, 88), fill=(255, 222, 90, 255))
    d.chord((30, 30, 98, 98), 160, 200, fill=(206, 120, 30, 255))
    d.chord((30, 30, 98, 98), 340, 20, fill=(206, 120, 30, 255))
    d.rectangle((30, 58, 98, 70), fill=(190, 96, 30, 255))
    d.ellipse((44, 40, 60, 52), fill=(255, 250, 220, 255))
    for x, y, r in ((100, 26, 8), (24, 98, 6)):
        d.polygon([(x, y - r), (x + r * 0.3, y - r * 0.3), (x + r, y), (x + r * 0.3, y + r * 0.3), (x, y + r),
                   (x - r * 0.3, y + r * 0.3), (x - r, y), (x - r * 0.3, y - r * 0.3)], fill=(255, 255, 220, 255))
    return img


def icon_hito_heavy():
    img, d = badge(rim=(190, 50, 50), core=(50, 24, 24))
    draw_reindeer_face(d, 64, 78, 56)
    return img


def icon_hito_walk():
    img, d = badge(rim=(70, 170, 90), core=(24, 48, 34))
    for i in range(3):
        y = 52 + i * 14
        d.line((12, y, 34, y), fill=(200, 255, 210, 255), width=4)
    draw_reindeer_side(d, 66, 62, 44)
    return img


def icon_heavy_gong():
    img, d = badge(rim=(240, 140, 50), core=(56, 30, 20))
    for r, w in ((46, 4), (36, 5)):
        d.ellipse((64 - r, 64 - r, 64 + r, 64 + r), outline=(255, 210, 120, 255), width=w)
    for i in range(10):
        a = math.radians(i * 36 + 18)
        d.line((64 + math.cos(a) * 30, 64 + math.sin(a) * 30, 64 + math.cos(a) * 50, 64 + math.sin(a) * 50),
               fill=(255, 240, 190, 255), width=4)
    draw_hoof(d, 64, 66, 34)
    return img


def icon_heavy_roseo():
    img, d = badge(rim=(240, 120, 180), core=(58, 24, 44))
    draw_blossom(d, 46, 48, 22)
    draw_blossom(d, 84, 58, 18, col=(255, 186, 218))
    draw_blossom(d, 58, 86, 16, col=(255, 130, 186))
    draw_hoof(d, 92, 94, 16, 30)
    return img


def icon_heavy_palme():
    img, d = badge(rim=(120, 200, 240), core=(20, 36, 60))
    for i, r in enumerate((24, 36, 48)):
        d.arc((70 - r, 64 - r, 70 + r, 64 + r), 300, 60, fill=mix((255, 255, 255), (140, 210, 250), i / 2) + (255,), width=7 - i)
    draw_hoof(d, 44, 64, 30, -90)
    return img


def icon_walk_stampede():
    img, d = badge(rim=(90, 180, 90), core=(36, 42, 26))
    for i, (x, y) in enumerate(((34, 88), (52, 70), (72, 84), (90, 64), (100, 40))):
        r = 8 + i
        d.ellipse((x - r - 6, y - r, x - 1, y + r * 0.6), fill=HOOF + (255,))
        d.ellipse((x + 1, y - r, x + r + 6, y + r * 0.6), fill=HOOF + (255,))
    for x, y, r in ((30, 104, 10), (54, 106, 12), (78, 102, 10)):
        d.ellipse((x - r, y - r * 0.6, x + r, y + r * 0.6), fill=(210, 190, 150, 255))
    return img


def icon_walk_quake():
    img, d = badge(rim=(200, 140, 70), core=(50, 34, 22))
    d.rectangle((18, 82, 110, 108), fill=(120, 92, 62, 255))
    for pts in (((64, 82), (54, 94), (60, 100), (48, 110)), ((64, 82), (78, 92), (72, 100), (86, 108)),
                ((64, 82), (40, 86), (26, 96)), ((64, 82), (92, 86), (104, 94))):
        d.line(pts, fill=(36, 24, 16, 255), width=4)
    for i in range(5):
        a = math.radians(200 + i * 35)
        d.line((64 + math.cos(a) * 30, 74 + math.sin(a) * 24, 64 + math.cos(a) * 46, 74 + math.sin(a) * 36),
               fill=(255, 220, 150, 255), width=4)
    draw_hoof(d, 64, 60, 26)
    return img


def icon_walk_toss():
    img, d = badge(rim=(236, 200, 80), core=(48, 40, 22))
    d.arc((30, 22, 110, 102), 200, 320, fill=(255, 240, 180, 255), width=6)
    d.polygon([(100, 30), (112, 44), (94, 46)], fill=(255, 240, 180, 255))
    draw_antlers(d, 50, 104, 46, w=7, spread=0.8)
    return img


def draw_monster_face(d, cx, cy, k):
    draw_antlers(d, cx, cy - 0.36 * k, k * 1.05, w=max(5, int(k * 0.14)), spread=1.35)
    for side in (-1, 1):
        d.polygon([(cx + side * 0.5 * k, cy - 0.44 * k), (cx + side * 0.95 * k, cy - 0.62 * k), (cx + side * 0.7 * k, cy - 0.16 * k)],
                  fill=FURD + (255,))
    d.rounded_rectangle((cx - 0.58 * k, cy - 0.52 * k, cx + 0.58 * k, cy + 0.42 * k), radius=0.16 * k, fill=FUR + (255,))
    for side in (-1, 1):
        for i in range(3):
            y = cy - 0.12 * k + i * 0.17 * k
            d.polygon([(cx + side * 0.54 * k, y), (cx + side * 0.76 * k, y + 0.08 * k), (cx + side * 0.54 * k, y + 0.16 * k)],
                      fill=FURD + (255,))
    d.rounded_rectangle((cx - 0.42 * k, cy - 0.02 * k, cx + 0.42 * k, cy + 0.62 * k), radius=0.14 * k, fill=(150, 104, 66, 255))
    d.rounded_rectangle((cx - 0.3 * k, cy + 0.3 * k, cx + 0.3 * k, cy + 0.56 * k), radius=0.08 * k, fill=(120, 24, 30, 255))
    for side in (-1, 1):
        x = cx + side * 0.2 * k
        d.polygon([(x - 0.06 * k, cy + 0.3 * k), (x + 0.06 * k, cy + 0.3 * k), (x, cy + 0.47 * k)], fill=(250, 246, 230, 255))
        x = cx + side * 0.1 * k
        d.polygon([(x - 0.05 * k, cy + 0.56 * k), (x + 0.05 * k, cy + 0.56 * k), (x, cy + 0.44 * k)], fill=(250, 246, 230, 255))
    for side in (-1, 1):
        ex, ey = cx + side * 0.27 * k, cy - 0.2 * k
        d.ellipse((ex - 0.13 * k, ey - 0.075 * k, ex + 0.13 * k, ey + 0.075 * k), fill=(250, 246, 236, 255))
        d.ellipse((ex - 0.045 * k, ey - 0.045 * k, ex + 0.045 * k, ey + 0.045 * k), fill=(210, 20, 30, 255))
        d.polygon([(ex - side * 0.17 * k, ey - 0.03 * k), (ex + side * 0.19 * k, ey - 0.17 * k), (ex + side * 0.19 * k, ey - 0.09 * k),
                   (ex - side * 0.17 * k, ey + 0.05 * k)], fill=INKC + (255,))
    draw_nose(d, cx, cy + 0.12 * k, 0.17 * k, 0.11 * k)


def icon_hito_monster():
    img, d = badge(rim=(206, 44, 40), core=(44, 14, 14))
    draw_monster_face(d, 64, 76, 46)
    return img


def icon_monster_smash():
    img, d = badge(rim=(240, 150, 60), core=(56, 30, 18))
    d.chord((17, 17, 111, 111), 25, 155, fill=(120, 92, 62, 255))
    star = []
    for i in range(16):
        a = math.radians(i * 22.5 - 90)
        r = 34 if i % 2 == 0 else 15
        star.append((64 + math.cos(a) * r, 92 + math.sin(a) * r * 0.55))
    d.polygon(star, fill=(255, 206, 80, 255))
    d.ellipse((50, 84, 78, 100), fill=(255, 246, 200, 255))
    for x0 in (30, 40, 50, 78, 88, 98):
        d.line((x0, 18 + (x0 % 20) // 4, x0, 34 + (x0 % 20) // 4), fill=(255, 236, 190, 255), width=3)
    draw_hoof(d, 44, 60, 22, -10)
    draw_hoof(d, 84, 60, 22, 10)
    return img


def icon_monster_roar():
    img, d = badge(rim=(226, 64, 56), core=(52, 16, 20))
    for side in (-1, 1):
        for i, r in enumerate((44, 52)):
            a0, a1 = (330, 30) if side > 0 else (150, 210)
            d.arc((64 - r, 66 - r, 64 + r, 66 + r), a0, a1, fill=(255, 220 - i * 40, 200 - i * 60, 255), width=5 - i)
    d.ellipse((30, 34, 98, 102), fill=FUR + (255,))
    d.ellipse((38, 44, 90, 96), fill=(118, 22, 30, 255))
    d.ellipse((48, 60, 80, 92), fill=(64, 8, 14, 255))
    d.ellipse((50, 78, 78, 94), fill=(226, 110, 120, 255))
    for x, h in ((46, 16), (56, 9), (72, 9), (82, 16)):
        d.polygon([(x - 5, 46), (x + 5, 46), (x, 46 + h)], fill=(250, 246, 230, 255))
    for x, h in ((50, 10), (60, 6), (68, 6), (78, 10)):
        d.polygon([(x - 4, 94), (x + 4, 94), (x, 94 - h)], fill=(250, 246, 230, 255))
    return img


def icon_monster_rampage():
    img, d = badge(rim=(196, 40, 60), core=(46, 14, 22))
    for cx, a0, a1 in ((118, 196, 256), (10, 284, 344)):
        for r in (46, 58, 70):
            d.arc((cx - r, 104 - r, cx + r, 104 + r), a0, a1, fill=(150, 20, 34, 255), width=9)
            d.arc((cx - r, 104 - r, cx + r, 104 + r), a0 + 4, a1 - 4, fill=(255, 210, 200, 255), width=3)
    draw_hoof(d, 36, 90, 18, -30)
    draw_hoof(d, 92, 90, 18, 30)
    return img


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


STM = (238, 238, 244)
HKR = (204, 38, 46)
SPARK = (255, 240, 150)
DIGITS = {"2": [".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"]}
NIKA = {}


def nika_parts():
    if not NIKA:
        ba = GN.bound_atlas()
        NIKA["bound"] = (ba.img, GN.bound_head(ba), GN.bound_body(ba))
        sa = GN.sun_atlas()
        NIKA["sun"] = (sa.img, GN.sun_head(sa), GN.sun_body(sa))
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


def composed(base, art, at=(16, 16), over=None):
    out = finish(base, None)
    out.alpha_composite(art, (at[0] - art.width // 2, at[1] - art.height // 2))
    if over:
        out.alpha_composite(finish(over, None))
    return out


def layer():
    img = canvas()
    return img, ImageDraw.Draw(img)


DAI = {}


def dai_parts():
    if not DAI:
        a = GD.golden_atlas()
        DAI["golden"] = (a.img, GD.buddha_head(a), GD.golden_body(a))
        DAI["great"] = GD.great_body(a)
        la = GD.fx_atlases()[1]
        DAI["lotus"] = (la.img, GD.lotus_geo(la))
        DAI["gold"] = GN.gomu_atlas(GD.PAL, 7750)
    return DAI


def limb(kind, skin, length, k=1.0, thick=1.0):
    fx = dai_parts()["gold"] if skin == "gold" else nika_parts()["fx"][0][skin]
    g = GN.Geo("geometry.icon", fx)
    g.bone("root", None, (0, 0, 0))
    g.bone("arm", "root", (0, 0, 0))
    w = 4.2 * thick
    if length > 0:
        GN.bx(g, "arm", (-w / 2, -w / 2, -length), (w, w, length), {"south": "cuff", "east": "arm", "west": "arm",
                                                                 "up": "arm", "down": "arm_dk"})
    g.bone("hand", "root", (0, 0, 0))
    sub = GN.Geo("geometry.icon_hand", fx)
    sub.bone("h", None, (0, 0, 0))
    (GN.fist_parts if kind == "fist" else GN.palm_parts)(sub, fx, "h")
    for c in sub.by["h"]["cubes"]:
        c = dict(c)
        c["origin"] = [c["origin"][0] * k, c["origin"][1] * k, c["origin"][2] * k - length]
        c["size"] = [v * k for v in c["size"]]
        if "pivot" in c:
            c["pivot"] = [c["pivot"][0] * k, c["pivot"][1] * k, c["pivot"][2] * k - length]
        g.by["hand"]["cubes"].append(c)
    return g, fx.img


def draw_digit(d, ch, x, y, k, fill, shadow):
    for dx, dy, c in ((k // 2 + 2, k // 2 + 2, shadow), (0, 0, fill)):
        for row, line in enumerate(DIGITS[ch]):
            for col, bit in enumerate(line):
                if bit == "#":
                    d.rectangle((x + col * k + dx, y + row * k + dy, x + col * k + k - 1 + dx, y + row * k + k - 1 + dy),
                                fill=c + (255,))


def draw_puff(d, cx, cy, r, col=STM, dark=(180, 180, 196)):
    for dx, dy, k in ((-0.55, 0.15, 0.62), (0.55, 0.15, 0.62), (0, -0.25, 0.75), (0, 0.25, 0.7)):
        d.ellipse((cx + dx * r - k * r, cy + dy * r - k * r + 2, cx + dx * r + k * r, cy + dy * r + k * r + 2), fill=dark + (255,))
    for dx, dy, k in ((-0.55, 0.15, 0.6), (0.55, 0.15, 0.6), (0, -0.25, 0.72), (0, 0.25, 0.66)):
        d.ellipse((cx + dx * r - k * r, cy + dy * r - k * r, cx + dx * r + k * r, cy + dy * r + k * r), fill=col + (255,))


def draw_bolt(d, x0, y0, x1, y1, w, col=SPARK, n=4, seed=1):
    rnd = random.Random(seed)
    pts = [(x0, y0)]
    for i in range(1, n):
        t = i / n
        off = (rnd.uniform(0.4, 1.0) * (1 if i % 2 else -1)) * w * 2.2
        nx, ny = -(y1 - y0), x1 - x0
        ln = math.hypot(nx, ny) or 1
        pts.append((x0 + (x1 - x0) * t + nx / ln * off, y0 + (y1 - y0) * t + ny / ln * off))
    pts.append((x1, y1))
    d.line(pts, fill=(20, 12, 20, 255), width=w + 4, joint="curve")
    d.line(pts, fill=col + (255,), width=w, joint="curve")


def shock(d, cx, cy, radii, col=(255, 255, 255), w=5, start=200, end=340):
    for r in radii:
        d.arc((cx - r, cy - r, cx + r, cy + r), start, end, fill=col + (255,), width=w)


def streaks(d, pts, col=(255, 236, 200), w=5):
    for x0, y0, x1, y1 in pts:
        d.line((x0, y0, x1, y1), fill=col + (255,), width=w)


def thick(g, k):
    for b in g.bones:
        for c in b.get("cubes", []):
            w = c["size"][0]
            c["origin"] = [c["origin"][0] - (w * k - w) / 2, c["origin"][1] - (w * k - w) / 2, c["origin"][2]]
            c["size"] = [w * k, w * k, c["size"][2]]
    return g


def icon_nika_pistol():
    img, d = badge(rim=(232, 120, 60), core=(58, 28, 22))
    streaks(d, ((18, 90, 46, 76), (26, 106, 54, 90), (34, 74, 54, 62)))
    g, tex = limb("fist", "rubber", 12, 1.4)
    art = crisp([(g, tex, {"root": {"rotation": [-32, 0, 0]}}, (), ())], 24, view=(-1.0, 0.3, -0.55), edge=0.58)
    return composed(img, art, (16, 15))


def icon_nika_gatling():
    img, d = badge(rim=(240, 190, 60), core=(62, 42, 20))
    for r in (44, 34):
        d.ellipse((64 - r, 64 - r, 64 + r, 64 + r), outline=(255, 214, 120, 255), width=4)
    parts = []
    for x, y, ln in ((-8.5, 6.5, 2), (8.5, 7.0, 4), (-8.5, -7.0, 6), (8.5, -6.5, 3), (0.0, 0.0, 9)):
        g, tex = limb("fist", "rubber", ln)
        parts.append((g, tex, {"root": {"position": [x, y, 0]}}, (), ()))
    return composed(img, crisp(parts, 25, view=(-0.55, 0.35, -1.0), edge=0.58), (16, 16))


def icon_nika_rocket():
    img, d = badge(rim=(80, 170, 230), core=(20, 40, 70))
    d.polygon([(64, 30), (84, 58), (72, 58), (72, 104), (56, 104), (56, 58), (44, 58)], fill=(206, 236, 255, 255))
    parts = []
    for sd in (-1, 1):
        g, tex = limb("palm", "rubber", 24, 1.2)
        parts.append((g, tex, {"root": {"position": [sd * 2.5, -12, 0], "rotation": [-80, 0, -30 * sd]}}, (), ()))
    return composed(img, crisp(parts, 26, view=(-0.1, 0.1, -1.0), edge=0.58), (16, 15))


def icon_nika_bazooka():
    img, d = badge(rim=(226, 70, 60), core=(56, 20, 20))
    star = []
    for i in range(20):
        a = math.radians(i * 18)
        r = 50 if i % 2 == 0 else 30
        star.append((64 + math.cos(a) * r, 64 + math.sin(a) * r))
    d.polygon(star, fill=(255, 196, 80, 255))
    d.ellipse((44, 44, 84, 84), fill=(255, 236, 170, 255))
    parts = []
    for sd in (-1, 1):
        g, tex = limb("palm", "rubber", 2)
        parts.append((g, tex, {"root": {"position": [sd * 4.4, 0, 0], "rotation": [0, 0, -12 * sd]}}, (), ()))
    return composed(img, crisp(parts, 20, view=(-0.15, 0.1, -1.0), edge=0.58), (16, 17))


def icon_nika_gear2():
    img, d = badge(rim=(244, 120, 160), core=(70, 24, 44))
    radial(img, 64, 70, 40, (255, 150, 180), (190, 60, 100))
    over, o = layer()
    for x, y, r in ((38, 30, 12), (64, 22, 14), (90, 30, 12)):
        draw_puff(o, x, y, r)
    draw_digit(o, "2", 86, 76, 6, (255, 255, 255), (110, 20, 50))
    g, tex = limb("fist", "rubber", 4, 1.2)
    art = crisp([(g, tex, {"root": {"rotation": [-70, 0, 0]}}, (), ())], 18, view=(-0.6, 0.3, -1.0), edge=0.58)
    return composed(img, art, (14, 18), over)


def icon_nika_elephant():
    img, d = badge(rim=(150, 40, 50), core=(120, 40, 30))
    radial(img, 64, 64, 46, (255, 176, 90), (150, 46, 34))
    over, o = layer()
    streaks(o, ((24, 104, 40, 94), (104, 104, 88, 94), (64, 114, 64, 104)), (255, 236, 200), 5)
    g, tex = limb("fist", "haki", 5, 2.0, 2.2)
    art = crisp([(g, tex, {"root": {"rotation": [62, 0, 0]}}, (), ())], 24, view=(-0.6, 0.3, -1.0), edge=0.58)
    return composed(img, art, (16, 14), over)


def icon_nika_gear4():
    img, d = badge(rim=(200, 40, 48), core=(46, 14, 20))
    radial(img, 64, 64, 46, (220, 60, 60), (46, 14, 20))
    tex, hg, _ = nika_parts()["bound"]
    return composed(img, crisp([(hg, tex, None, (), ())], 25, view=(-0.35, 0.12, -1.0)), (16, 16))


def icon_nika_gear5():
    img, d = badge(rim=(246, 214, 120), core=(70, 60, 96))
    for i in range(16):
        a = math.radians(i * 22.5 + 11)
        d.line((64 + math.cos(a) * 26, 64 + math.sin(a) * 26, 64 + math.cos(a) * 52, 64 + math.sin(a) * 52),
               fill=(255, 226, 140, 255), width=6)
    tex, hg, _ = nika_parts()["sun"]
    return composed(img, crisp([(hg, tex, None, ("laugh", "sleep"), ())], 25, view=(-0.35, 0.12, -1.0)), (16, 16))


def icon_bound_kong():
    img, d = badge(rim=(190, 30, 40), core=(40, 10, 14))
    radial(img, 64, 64, 46, (255, 120, 70), (60, 12, 16))
    shock(d, 64, 64, (42, 32), (255, 236, 220), 5, 0, 360)
    g, tex = limb("fist", "haki", 3, 1.0, 1.3)
    return composed(img, crisp([(g, tex, None, (), ())], 18, view=(-0.3, 0.25, -1.0), edge=0.58), (16, 16))


def icon_bound_culverin():
    img, d = badge(rim=(150, 20, 34), core=(36, 8, 12))
    radial(img, 64, 64, 46, (240, 110, 70), (60, 12, 16))
    trail = [(22, 106), (42, 90), (36, 66), (56, 52), (78, 50)]
    d.line(trail, fill=(16, 10, 14, 255), width=18, joint="curve")
    d.line(trail, fill=(110, 90, 130, 255), width=8, joint="curve")
    g, tex = limb("fist", "haki", 3, 1.3, 1.2)
    art = crisp([(g, tex, {"root": {"rotation": [-14, 0, 0]}}, (), ())], 17, view=(-1.0, 0.35, -0.75), edge=0.58)
    return composed(img, art, (21, 12))


def icon_bound_leo():
    img, d = badge(rim=(230, 120, 40), core=(48, 18, 12))
    radial(img, 64, 64, 46, (255, 230, 140), (210, 90, 30))
    parts = []
    for sd in (-1, 1):
        g, tex = limb("palm", "haki", 2)
        parts.append((g, tex, {"root": {"position": [sd * 4.4, 0, 0], "rotation": [0, 0, -12 * sd]}}, (), ()))
    return composed(img, crisp(parts, 22, view=(-0.15, 0.1, -1.0), edge=0.58), (16, 17))


def icon_nika_bajrang():
    img, d = badge(rim=(250, 210, 100), core=(54, 34, 90))
    radial(img, 64, 64, 46, (140, 90, 200), (40, 24, 70))
    over, o = layer()
    for i, (x0, y0, x1, y1) in enumerate(((16, 30, 38, 46), (116, 26, 94, 42), (114, 102, 92, 86), (14, 98, 36, 84))):
        draw_bolt(o, x0, y0, x1, y1, 5, SPARK, 3, i)
    g, tex = limb("fist", "nika", 2, 2.2, 2.0)
    return composed(img, crisp([(g, tex, None, (), ())], 22, view=(-0.5, 0.3, -1.0), edge=0.58), (16, 16), over)


def icon_nika_thunder():
    img, d = badge(rim=(110, 170, 255), core=(18, 26, 60))
    radial(img, 64, 64, 40, (120, 170, 255), (18, 26, 60))
    _, _, bolt = nika_parts()["fx"]
    g = thick(GN.thunder_geo(bolt), 1.9)
    art = crisp([(g, bolt.img, {"root": {"rotation": [0, 55, 0]}}, (), ())], 26, view=(0.2, 1.0, 0.02))
    return composed(img, art, (16, 16))


def icon_nika_toon():
    img, d = badge(rim=(236, 236, 250), core=(52, 56, 90))
    radial(img, 64, 64, 46, (120, 130, 200), (40, 44, 80))
    for i, (w, h, y) in enumerate(((92, 30, 88), (64, 20, 84), (36, 11, 80))):
        box = (64 - w / 2, y - h / 2, 64 + w / 2, y + h / 2)
        d.ellipse((box[0] - 4, box[1] - 4, box[2] + 4, box[3] + 6), fill=(14, 8, 16, 255))
        d.ellipse(box, fill=(255, 255, 255, 255) if i % 2 == 0 else (196, 204, 240, 255))
    d.ellipse((46, 22, 82, 58), fill=(14, 8, 16, 255))
    d.ellipse((50, 26, 78, 54), fill=(255, 255, 255, 255))
    d.ellipse((55, 31, 67, 43), fill=(226, 232, 255, 255))
    for x0, y0, x1, y1 in ((30, 44, 38, 54), (98, 44, 90, 54), (64, 8, 64, 16)):
        d.line((x0, y0, x1, y1), fill=(255, 255, 255, 255), width=5)
    return img

def icon_nika_bound_head():
    tex, hg, _ = nika_parts()["bound"]
    return crisp([(hg, tex, None, (), ())], 32, view=(-0.55, 0.2, -1.0), ink=False)


def icon_nika_bound_body():
    tex, _, bg = nika_parts()["bound"]
    return crisp([(bg, tex, None, (), ("steam", "rightLeg", "leftLeg"))], 32, view=(-0.5, 0.2, -1.0), ink=False)


def icon_nika_sun_head(mood="grin"):
    tex, hg, _ = nika_parts()["sun"]
    hide = tuple(b for b in ("laugh", "sleep") if b != mood)
    return crisp([(hg, tex, None, hide, ())], 32, view=(-0.55, 0.2, -1.0), ink=False)


def icon_nika_sun_body():
    tex, _, bg = nika_parts()["sun"]
    return crisp([(bg, tex, None, (), ("rightLeg", "leftLeg", "halo"))], 32, view=(-0.5, 0.2, -1.0), ink=False)


DAI_RIM = (246, 204, 92)
DAI_CORE = (84, 44, 14)
SHINEW = (255, 250, 226)


def burst(d, cx, cy, r0, r1, n, col):
    pts = []
    for i in range(n * 2):
        a = math.radians(i * 180 / n - 90)
        r = r0 if i % 2 == 0 else r1
        pts.append((cx + math.cos(a) * r, cy + math.sin(a) * r))
    d.polygon(pts, fill=col + (255,))


def palms(n=1, k=1.0, spread=2.6, yaw=0, length=0):
    parts = []
    for sd in ((0,) if n == 1 else (-1, 1)):
        g, tex = limb("palm", "gold", length, k)
        parts.append((g, tex, {"root": {"position": [sd * spread, 0, 0], "rotation": [0, -yaw * sd, 0]}}, (), ()))
    return parts


def icon_dai_palm():
    img, d = badge(rim=DAI_RIM, core=DAI_CORE)
    radial(img, 64, 64, 46, (255, 214, 120), (96, 52, 18))
    shock(d, 64, 64, (44, 35), SHINEW, 5, 0, 360)
    return composed(img, crisp(palms(), 15, view=(-0.2, 0.12, -1.0), edge=0.58), (16, 16))


def icon_dai_clap():
    img, d = badge(rim=(255, 226, 130), core=(96, 56, 20))
    burst(d, 64, 64, 50, 28, 12, (255, 222, 120))
    d.ellipse((42, 42, 86, 86), fill=SHINEW + (255,))
    return composed(img, crisp(palms(2, 1.0, 2.4, 48), 18, view=(-0.1, 0.12, -1.0), edge=0.58), (16, 16))


def icon_dai_drop():
    img, d = badge(rim=(226, 150, 226), core=(64, 26, 66))
    radial(img, 64, 70, 44, (236, 170, 236), (64, 26, 66))
    d.ellipse((20, 84, 108, 112), outline=(255, 226, 140, 255), width=7)
    d.ellipse((40, 92, 88, 106), outline=SHINEW + (255,), width=4)
    streaks(d, ((42, 14, 42, 34), (64, 8, 64, 28), (86, 14, 86, 34)), SHINEW, 5)
    g, tex = limb("palm", "gold", 2)
    art = crisp([(g, tex, {"root": {"rotation": [0, 0, 180]}}, (), ())], 14, view=(-0.2, 0.2, -1.0), edge=0.58)
    return composed(img, art, (16, 14))


def icon_dai_wave():
    img, d = badge(rim=(120, 190, 240), core=(22, 40, 72))
    radial(img, 64, 64, 46, (120, 170, 230), (22, 40, 72))
    for i, r in enumerate((26, 40, 54)):
        d.arc((40 - r, 64 - r, 40 + r, 64 + r), -52, 52, fill=((255, 230, 140) if i % 2 else SHINEW) + (255,), width=7)
    return composed(img, crisp(palms(1, 0.9), 12, view=(-0.2, 0.12, -1.0), edge=0.58), (11, 16))


def icon_dai_lotus():
    img, d = badge(rim=(244, 160, 196), core=(30, 66, 54))
    radial(img, 64, 64, 46, (110, 186, 150), (26, 62, 50))
    tex, g = dai_parts()["lotus"]
    pose = {f"q{k}_{i}": {"rotation": [ang, 0, 0]} for k, (count, _, _, _, ang, _) in enumerate(GD.LOTUS) for i in range(count)}
    return composed(img, crisp([(g, tex, pose, (), ())], 27, view=(-0.3, 0.8, -1.0), edge=0.62), (16, 17))


def icon_dai_golden():
    img, d = badge(rim=DAI_RIM, core=(110, 60, 20))
    radial(img, 64, 64, 46, (255, 230, 150), (120, 64, 20))
    tex, hg, _ = dai_parts()["golden"]
    return composed(img, crisp([(hg, tex, None, (), ())], 23, view=(-0.35, 0.12, -1.0)), (16, 17))


def icon_dai_great():
    img, d = badge(rim=(255, 232, 140), core=(120, 50, 20))
    radial(img, 64, 64, 46, (230, 110, 50), (90, 34, 14))
    tex, hg, _ = dai_parts()["golden"]
    art = crisp([(hg, tex, None, (), ()), (dai_parts()["great"], tex, None, (), ("rightLeg", "leftLeg"))], 27,
                view=(-0.3, 0.1, -1.0))
    return composed(img, art, (16, 16))


def icon_golden_palm():
    img, d = badge(rim=DAI_RIM, core=(100, 46, 14))
    radial(img, 64, 64, 46, (255, 190, 90), (100, 46, 14))
    d.ellipse((20, 20, 108, 108), outline=(255, 236, 160, 255), width=8)
    d.ellipse((33, 33, 95, 95), outline=(255, 206, 100, 255), width=3)
    return composed(img, crisp(palms(1, 1.25), 16, view=(-0.2, 0.12, -1.0), edge=0.58), (16, 16))


def icon_golden_barrage():
    img, d = badge(rim=(255, 220, 110), core=(80, 44, 14))
    for r in (46, 36):
        d.ellipse((64 - r, 64 - r, 64 + r, 64 + r), outline=(255, 226, 140, 255), width=4)
    parts = []
    for x, y, rz in ((-8.5, 6.5, 20), (8.5, 6.5, -20), (-8.5, -7.0, 34), (8.5, -7.0, -34), (0.0, 0.0, 0)):
        g, tex = limb("palm", "gold", 0, 0.8)
        parts.append((g, tex, {"root": {"position": [x, y, 0], "rotation": [0, 0, rz]}}, (), ()))
    return composed(img, crisp(parts, 23, view=(-0.2, 0.15, -1.0), edge=0.58), (16, 16))


def icon_golden_roar():
    img, d = badge(rim=(236, 96, 66), core=(72, 22, 14))
    radial(img, 64, 64, 46, (240, 120, 70), (72, 22, 14))
    for i, r in enumerate((30, 42, 54)):
        d.arc((48 - r, 64 - r, 48 + r, 64 + r), -46, 46, fill=(SHINEW if i % 2 else (255, 214, 120)) + (255,), width=6)
    tex, hg, _ = dai_parts()["golden"]
    return composed(img, crisp([(hg, tex, None, (), ())], 15, view=(-0.8, 0.12, -0.75)), (12, 16))


def icon_great_palm():
    img, d = badge(rim=(255, 200, 70), core=(86, 30, 10))
    radial(img, 64, 64, 46, (255, 170, 70), (86, 30, 10))
    streaks(d, ((18, 34, 34, 34), (14, 64, 30, 64), (18, 94, 34, 94), (94, 34, 110, 34), (98, 64, 114, 64),
                (94, 94, 110, 94)), SHINEW, 5)
    return composed(img, crisp(palms(1, 1.55), 19, view=(-0.2, 0.12, -1.0), edge=0.58), (16, 16))


def icon_great_clap():
    img, d = badge(rim=(255, 236, 150), core=(100, 56, 18))
    radial(img, 64, 64, 46, (255, 220, 120), (100, 56, 18))
    shock(d, 64, 64, (50, 40), SHINEW, 6, 0, 360)
    return composed(img, crisp(palms(2, 1.3, 3.0, 50), 21, view=(-0.1, 0.12, -1.0), edge=0.58), (16, 16))


def icon_great_press():
    img, d = badge(rim=(230, 150, 220), core=(70, 30, 70))
    radial(img, 64, 70, 46, (210, 140, 210), (70, 30, 70))
    for i, (w, h, y) in enumerate(((100, 30, 94), (70, 20, 92), (40, 11, 90))):
        d.ellipse((64 - w / 2, y - h / 2, 64 + w / 2, y + h / 2), outline=(SHINEW if i % 2 else (255, 214, 110)) + (255,),
                  width=5)
    g, tex = limb("palm", "gold", 0, 1.35)
    art = crisp([(g, tex, {"root": {"rotation": [90, 0, 0]}}, (), ())], 17, view=(-0.3, 0.75, -1.0), edge=0.58)
    return composed(img, art, (16, 13))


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


DRG = {}


def drg_parts():
    if not DRG:
        a = GS.dragon_atlas()
        DRG.update(tex=a.img, head=GS.dragon_head(a), body=GS.dragon_body(a))
    return DRG


def icon_dragon_head(roar=False):
    m = drg_parts()
    pose = {"jaw": {"rotation": [GS.ROAR_JAW, 0, 0]}} if roar else None
    return crisp([(m["head"], m["tex"], pose, (), ())], 32, view=(-0.6, 0.25, -1.0), ink=False)


def icon_dragon_body():
    m = drg_parts()
    coil = {f"b{i}": {"rotation": [0, 32 if i else 0, 0]} for i in range(len(GS.SEGMENTS))}
    return crisp([(m["body"], m["tex"], coil, ("body", "rightArm", "leftArm"), ("rightLeg", "leftLeg")),
                  (m["head"], m["tex"], None, (), ())], 32, view=(0.2, 1.0, -0.6), ink=False)


def icon_daibutsu_head():
    tex, hg, _ = dai_parts()["golden"]
    return crisp([(hg, tex, None, (), ())], 32, view=(-0.55, 0.2, -1.0), ink=False)


def icon_daibutsu_body():
    tex, _, bg = dai_parts()["golden"]
    return crisp([(bg, tex, None, (), ("rightLeg", "leftLeg"))], 32, view=(-0.5, 0.2, -1.0), ink=False)


def icon_daibutsu_great():
    tex = dai_parts()["golden"][0]
    return crisp([(dai_parts()["great"], tex, None, (), ("rightLeg", "leftLeg"))], 32, view=(-0.5, 0.2, -1.0), ink=False)


PK_RIM = (255, 214, 70)
PK_CORE = (74, 48, 8)
PK_GLOW = (255, 236, 140)
PK_WHITE = (255, 252, 232)
PK_AMBER = (214, 140, 20)
PK = {}


def pk_parts():
    if not PK:
        a = GP.light_atlas()
        PK["light"] = (a.img, GP.light_head(a), GP.light_body(a), GP.light_orb(a))
    return PK


def glow_line(d, pts, w, cols=(PK_AMBER, (255, 214, 80), PK_WHITE)):
    for k, c in zip((2.2, 1.5, 0.7), cols):
        d.line(pts, fill=c + (255,), width=max(1, int(round(w * k))), joint="curve")


def star(d, cx, cy, r, n=8, col=PK_WHITE, inner=0.38):
    burst(d, cx, cy, r, r * inner, n, col)


def pearl(d, cx, cy, r):
    d.ellipse((cx - r - 3, cy - r - 3, cx + r + 3, cy + r + 3), fill=PK_AMBER + (255,))
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=PK_GLOW + (255,))
    d.ellipse((cx - r * 0.6, cy - r * 0.7, cx + r * 0.05, cy - r * 0.05), fill=PK_WHITE + (255,))


def octagon(cx, cy, r, rot=22.5):
    return [(cx + math.cos(math.radians(rot + i * 45)) * r, cy + math.sin(math.radians(rot + i * 45)) * r) for i in range(8)]


def draw_kick(d, ox, oy, k=1.0):
    leg = [(ox + x * k, oy + y * k) for x, y in ((-34, -44), (-14, -52), (6, -6), (-14, 4))]
    foot = [(ox + x * k, oy + y * k) for x, y in ((-18, -8), (8, -10), (30, -4), (38, 4), (32, 12), (-20, 12))]
    for pts, w in ((leg, 6), (foot, 6)):
        d.polygon(pts, fill=PK_AMBER + (255,), outline=(122, 60, 8, 255), width=w)
    d.polygon([(ox + x * k, oy + y * k) for x, y in ((-30, -42), (-17, -47), (1, -8), (-10, -3))], fill=(255, 214, 80, 255))
    d.polygon([(ox + x * k, oy + y * k) for x, y in ((-14, -5), (8, -6), (28, -1), (33, 4), (-15, 4))], fill=(255, 226, 120, 255))
    d.line([(ox - 26 * k, oy - 36 * k), (ox - 4 * k, oy - 4 * k)], fill=PK_WHITE + (255,), width=max(2, int(4 * k)))


def icon_pika_beam():
    img, d = badge(rim=PK_RIM, core=PK_CORE)
    radial(img, 64, 64, 46, (150, 96, 20), PK_CORE)
    glow_line(d, [(26, 98), (86, 40)], 7)
    star(d, 90, 36, 28, 8, (255, 214, 80))
    star(d, 90, 36, 17, 8, PK_WHITE)
    d.ellipse((18, 90, 36, 108), fill=PK_WHITE + (255,))
    return img


def icon_pika_kick():
    img, d = badge(rim=(255, 190, 60), core=(80, 40, 10))
    radial(img, 64, 64, 46, (170, 100, 30), (80, 40, 10))
    for y, x0 in ((50, 14), (66, 10), (82, 16)):
        glow_line(d, [(x0, y), (x0 + 30, y)], 3)
    draw_kick(d, 62, 76)
    star(d, 102, 78, 15, 8, PK_WHITE)
    return img


def icon_pika_mirror():
    img, d = badge(rim=(255, 236, 150), core=(40, 36, 70))
    radial(img, 64, 64, 46, (90, 80, 150), (30, 26, 60))
    glow_line(d, [(14, 96), (114, 32)], 6)
    d.polygon(octagon(64, 64, 36), fill=(150, 96, 20, 255))
    d.polygon(octagon(64, 64, 31), fill=(255, 214, 80, 255))
    radial(img, 64, 64, 25, PK_WHITE, (255, 226, 120))
    d.line([(48, 54), (60, 44)], fill=(255, 255, 255, 255), width=5)
    return img


def icon_pika_jewels():
    img, d = badge(rim=PK_RIM, core=(60, 30, 70))
    radial(img, 64, 64, 46, (120, 70, 140), (50, 24, 60))
    for x, y, r in ((40, 42, 9), (72, 32, 8), (94, 56, 10), (56, 70, 11), (86, 88, 8), (34, 88, 8)):
        glow_line(d, [(x - 16, y + 12), (x, y)], 2)
        pearl(d, x, y, r)
    return img


def icon_pika_flash():
    img, d = badge(rim=(255, 248, 200), core=(120, 90, 20))
    radial(img, 64, 64, 46, (255, 230, 120), (120, 80, 16))
    star(d, 64, 64, 50, 12, (255, 200, 60), 0.45)
    star(d, 64, 64, 36, 12, PK_WHITE, 0.5)
    d.ellipse((50, 50, 78, 78), fill=(255, 255, 255, 255))
    return img


def icon_pika_light():
    img, d = badge(rim=(255, 250, 220), core=(120, 90, 30))
    radial(img, 64, 64, 46, (255, 244, 200), (130, 96, 30))
    tex, hg, _, _ = pk_parts()["light"]
    return composed(img, crisp([(hg, tex, None, (), ("lt_eyes",))], 24, view=(-0.35, 0.12, -1.0)), (16, 18))


def icon_light_sword():
    img, d = badge(rim=PK_RIM, core=(60, 40, 10))
    radial(img, 64, 64, 46, (130, 90, 20), (50, 30, 8))
    glow_line(d, [(40, 88), (102, 26)], 8)
    d.line([(26, 76), (52, 102)], fill=(150, 96, 20, 255), width=12)
    d.line([(26, 76), (52, 102)], fill=(255, 214, 80, 255), width=6)
    d.line([(38, 90), (22, 106)], fill=(122, 60, 8, 255), width=9)
    d.ellipse((12, 102, 26, 116), fill=(255, 214, 80, 255))
    return img


def icon_light_flight():
    img, d = badge(rim=(255, 220, 90), core=(70, 40, 10))
    radial(img, 64, 64, 46, (170, 110, 30), (60, 34, 8))
    for k, (dx, dy) in enumerate(((0, 0), (-6, 10), (6, -10))):
        glow_line(d, [(14 + dx, 104 + dy), (62 + dx, 62 + dy)], 5 - k)
    radial(img, 76, 50, 30, PK_WHITE, (255, 196, 40))
    star(d, 76, 50, 24, 8, PK_WHITE, 0.3)
    return img


def icon_light_sun():
    img, d = badge(rim=(255, 200, 60), core=(110, 40, 10))
    radial(img, 64, 64, 46, (230, 110, 30), (100, 30, 8))
    star(d, 64, 64, 50, 16, (255, 196, 60), 0.62)
    radial(img, 64, 64, 31, PK_WHITE, (255, 200, 70))
    return img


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


def lens(d, x0, x1, y, thick, cols, tilt=0.0):
    for c, f in cols:
        top, bot = [], []
        for i in range(25):
            t = i / 24
            x = x0 + (x1 - x0) * t
            w = thick * f * math.sin(math.pi * t) ** 0.8
            yy = y + (x - (x0 + x1) / 2) * tilt
            top.append((x, yy - w * 0.6))
            bot.append((x, yy + w * 0.4))
        d.polygon(top + bot[::-1], fill=c + (255,))


def icon_wado_lion():
    img, d = badge(rim=(226, 232, 244), core=(30, 38, 62))
    lens(d, 14, 116, 50, 22, (((110, 180, 236), 1.0), ((200, 232, 255), 0.66), ((255, 255, 255), 0.36)), tilt=-0.08)
    for y, x0, x1 in ((30, 34, 64), (68, 70, 104)):
        d.line((x0, y, x1, y), fill=(170, 210, 246, 255), width=4)
    katana(d, 22, 92, 110, 80, w=9)
    return img


def icon_wado_phoenix():
    img, d = badge(rim=(110, 196, 240), core=(22, 44, 78))
    for dx, c in ((-16, (90, 170, 230)), (-8, (150, 214, 250))):
        d.arc((30 + dx, 22 + dx * 0.4, 106 + dx, 98 + dx * 0.4), 290, 60, fill=c + (255,), width=6)
    outer, inner = [], []
    for i in range(21):
        a = math.radians(-70 + 130 * i / 20)
        f = math.sin(math.pi * i / 20)
        outer.append((64 + math.cos(a) * 38, 62 + math.sin(a) * 38))
        inner.append((64 + math.cos(a) * (34 - 12 * f) + 4 * f, 62 + math.sin(a) * (34 - 12 * f)))
    d.polygon(outer + inner[::-1], fill=(250, 254, 255, 255))
    for y in (40, 58, 76):
        d.line((22, y + 6, 54, y), fill=(160, 214, 246, 255), width=4)
    return img


def icon_wado_blaze():
    img, d = badge(rim=(232, 110, 44), core=(52, 20, 24))
    x0, y0, x1, y1 = 26, 102, 100, 28
    for i in range(6):
        t = 0.32 + 0.68 * i / 5
        draw_flame(d, x0 + (x1 - x0) * t - 4, y0 + (y1 - y0) * t - 4, 22 - 10 * t)
    katana(d, x0, y0, x1, y1, w=9, blade=(255, 222, 170), edge=(255, 250, 230))
    return img


SWORD_ICONS = {
    "wado_ichimonji": lambda: sword_pixels(GB.SWORDS["wado_ichimonji"]["icon"]),
    "wado_lion": icon_wado_lion, "wado_phoenix": icon_wado_phoenix, "wado_blaze": icon_wado_blaze,
}


DRAW = {
    "fruit_seiryu": lambda: FM.icon("fruit_seiryu"), "seiryu_bolo": icon_bolo, "seiryu_kaifu": icon_kaifu, "seiryu_clouds": icon_clouds,
    "seiryu_thunder": icon_thunder, "seiryu_hybrid": icon_hybrid, "seiryu_tatsumaki": icon_tatsumaki,
    "seiryu_dragon": icon_dragon, "seiryu_horns": icon_horns, "seiryu_scales": icon_scales,
    "seiryu_dragon_head": icon_dragon_head, "seiryu_dragon_roar": lambda: icon_dragon_head(True),
    "seiryu_dragon_body": icon_dragon_body,
    "hybrid_ragnaraku": icon_ragnaraku, "hybrid_kamaitachi": icon_kamaitachi, "hybrid_tail": icon_tail,
    "dragon_bolo": icon_dragon_bolo, "dragon_rajin": icon_rajin, "dragon_twister": icon_twister,
    "fruit_hito": lambda: FM.icon("fruit_hito"), "hito_cross": icon_hito_cross, "hito_guard": icon_hito_guard,
    "hito_jump": icon_hito_jump, "hito_horn": icon_hito_horn, "hito_scope": icon_hito_scope, "hito_rumble": icon_hito_rumble,
    "hito_heavy": icon_hito_heavy, "hito_walk": icon_hito_walk, "heavy_gong": icon_heavy_gong, "heavy_roseo": icon_heavy_roseo,
    "heavy_palme": icon_heavy_palme, "walk_stampede": icon_walk_stampede, "walk_quake": icon_walk_quake,
    "walk_toss": icon_walk_toss, "hito_antlers": icon_hito_antlers, "hito_fur": icon_hito_fur,
    "hito_monster": icon_hito_monster, "monster_smash": icon_monster_smash, "monster_roar": icon_monster_roar,
    "monster_rampage": icon_monster_rampage, "hito_monster_head": icon_hito_monster_head,
    "hito_monster_roar": lambda: icon_hito_monster_head(True), "hito_monster_body": icon_hito_monster_body,
    "fruit_nika": lambda: FM.icon("fruit_nika"), "nika_pistol": icon_nika_pistol, "nika_gatling": icon_nika_gatling,
    "nika_rocket": icon_nika_rocket, "nika_bazooka": icon_nika_bazooka, "nika_gear2": icon_nika_gear2,
    "nika_elephant": icon_nika_elephant, "nika_gear4": icon_nika_gear4, "nika_gear5": icon_nika_gear5,
    "bound_kong": icon_bound_kong, "bound_culverin": icon_bound_culverin, "bound_leo": icon_bound_leo,
    "nika_bajrang": icon_nika_bajrang, "nika_thunder": icon_nika_thunder, "nika_toon": icon_nika_toon,
    "nika_bound_head": icon_nika_bound_head, "nika_bound_body": icon_nika_bound_body,
    "nika_sun_head": icon_nika_sun_head, "nika_sun_body": icon_nika_sun_body,
    **{f"nika_sun_{mood}": (lambda mood=mood: icon_nika_sun_head(mood)) for mood in ("sleep", "grin", "laugh")},
    "fruit_daibutsu": lambda: FM.icon("fruit_daibutsu"), "dai_palm": icon_dai_palm, "dai_clap": icon_dai_clap,
    "dai_drop": icon_dai_drop, "dai_wave": icon_dai_wave, "dai_lotus": icon_dai_lotus, "dai_golden": icon_dai_golden,
    "dai_great": icon_dai_great, "golden_palm": icon_golden_palm, "golden_barrage": icon_golden_barrage,
    "golden_roar": icon_golden_roar, "great_palm": icon_great_palm, "great_clap": icon_great_clap,
    "great_press": icon_great_press, "daibutsu_head": icon_daibutsu_head, "daibutsu_body": icon_daibutsu_body,
    "daibutsu_great": icon_daibutsu_great,
    "fruit_pika": lambda: FM.icon("fruit_pika"), "pika_beam": icon_pika_beam, "pika_kick": icon_pika_kick,
    "pika_mirror": icon_pika_mirror, "pika_jewels": icon_pika_jewels, "pika_flash": icon_pika_flash,
    "pika_light": icon_pika_light, "light_sword": icon_light_sword, "light_flight": icon_light_flight,
    "light_sun": icon_light_sun, "pika_light_head": icon_pika_light_head, "pika_light_body": icon_pika_light_body,
    "pika_orb": icon_pika_orb,
    "logbook": icon_logbook,
    **SWORD_ICONS,
    GSH.ITEM: GSH.icon,
}


def item_json(iid, comps, category="none"):
    wjson(BP / "items" / f"{iid}.json", {"format_version": ITEM_FORMAT, "minecraft:item": {
        "description": {"identifier": f"truepiece:{iid}", "menu_category": {"category": category}},
        "components": {"minecraft:icon": {"textures": {"default": f"truepiece_{iid}"}}, **comps}}})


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
    for iid in MOVES:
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
        hold = iid in HOLD
        item_json(iid, {
            "minecraft:display_name": {"value": f"{name}§r\n§7{lore}\n§8{'Hold: fly' if hold else 'Use: cast'} · Sneak + use: Logbook"},
            "minecraft:max_stack_size": 1,
            "minecraft:use_modifiers": {"use_duration": HOLD_SECONDS if hold else 0.25, "movement_modifier": 1.0},
            "minecraft:cooldown": {"category": f"truepiece_{iid}", "duration": 0.1},
            "minecraft:can_destroy_in_creative": False,
            "minecraft:tags": {"tags": ["truepiece:move"]},
        })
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
            "entity.truepiece:sun.name=Amaterasu", "entity.truepiece:laser.name=Laser", *GB.LANG, *GK.LANG, *GSH.LANG]
    (RP / "texts" / "en_US.lang").write_text("\n".join(lang) + "\n")
    print("items written:", len(DRAW))


if __name__ == "__main__":
    main()
