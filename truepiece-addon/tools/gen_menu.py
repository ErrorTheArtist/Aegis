#!/usr/bin/env python3
import math
import sys

from PIL import Image, ImageDraw

import fruit_model as FM
import gen_items as G
import gen_ship as GSH
from gen_items import GOLD, GOLDD, GOLDL, LEATHER, LEATHERD, LEATHERL, PAGE, PAGED, RED, canvas, draw_compass, finish, mix
from tp_kit import RP, Atlas, Geo, jitter, noise_fill, save, wjson

UI = RP / "textures" / "ui" / "truepiece"
BRASS = (204, 158, 70)
SEA = (26, 62, 84)
SEAD = (12, 32, 48)
EDGE = (16, 10, 6)
CREAM = (240, 228, 198)
CREAMD = (190, 172, 136)
SKIN = (232, 190, 146)
COAT = (176, 48, 40)
COATD = (110, 26, 22)
HAIR = (34, 26, 22)
GREEN = (78, 186, 74)
GREEND = (34, 110, 36)
WOOD = (150, 94, 48)
WOODD = (92, 54, 26)
STEEL = (196, 204, 214)
STEELD = (110, 118, 132)
WAVE = (90, 170, 220)
WAVEL = (180, 226, 250)
QMARK = [".###.", "#...#", "....#", "...#.", "..#..", ".....", "..#.."]


def rgba(c, a=255):
    return c + (a,)


def plaque(rim=BRASS, core=SEA, deep=SEAD):
    img = canvas()
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((4, 4, 124, 124), 28, fill=rgba(EDGE))
    d.rounded_rectangle((9, 9, 119, 119), 24, fill=rgba(rim))
    d.rounded_rectangle((13, 13, 115, 115), 21, fill=rgba(mix(rim, (255, 255, 255), 0.4)))
    d.rounded_rectangle((17, 17, 111, 111), 18, fill=rgba(EDGE))
    inner = Image.new("RGBA", img.size, (0, 0, 0, 0))
    px = inner.load()
    for y in range(21, 108):
        c = mix(mix(core, (255, 255, 255), 0.14), deep, (y - 21) / 87)
        for x in range(21, 108):
            px[x, y] = rgba(c)
    mask = Image.new("L", img.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((21, 21, 107, 107), 15, fill=255)
    img.paste(inner, (0, 0), mask)
    return img, ImageDraw.Draw(img)


def fruit_on(img, fid, cx, cy, size):
    f = FM.icon(fid, size)
    img.alpha_composite(f, (int(cx - size / 2), int(cy - size / 2)))


def bust(d, cx, cy, k=1.0, coat=COAT, coatd=COATD, skin=SKIN, hair=HAIR):
    d.rounded_rectangle((cx - 30 * k, cy + 14 * k, cx + 30 * k, cy + 52 * k), int(16 * k), fill=rgba(coat))
    d.polygon([(cx - 10 * k, cy + 14 * k), (cx + 10 * k, cy + 14 * k), (cx, cy + 32 * k)], fill=rgba(skin))
    d.rounded_rectangle((cx - 30 * k, cy + 36 * k, cx + 30 * k, cy + 52 * k), int(10 * k), fill=rgba(coatd))
    d.ellipse((cx - 17 * k, cy - 22 * k, cx + 17 * k, cy + 14 * k), fill=rgba(skin))
    d.ellipse((cx - 17 * k, cy - 4 * k, cx + 17 * k, cy + 14 * k), fill=rgba(skind_of(skin)))
    d.ellipse((cx - 15 * k, cy - 20 * k, cx + 15 * k, cy + 10 * k), fill=rgba(skin))
    d.pieslice((cx - 19 * k, cy - 26 * k, cx + 19 * k, cy + 6 * k), 180, 360, fill=rgba(hair))


def skind_of(c):
    return mix(c, (0, 0, 0), 0.22)


def open_book(d, cx, cy, w=44, h=40, cover=LEATHER, page=PAGE, paged=PAGED):
    d.polygon([(cx - w - 6, cy - h / 2 + 6), (cx, cy - h / 2 + 12), (cx + w + 6, cy - h / 2 + 6),
               (cx + w + 6, cy + h / 2 + 8), (cx, cy + h / 2 + 14), (cx - w - 6, cy + h / 2 + 8)], fill=rgba(cover))
    d.polygon([(cx - w, cy - h / 2), (cx - 2, cy - h / 2 + 6), (cx - 2, cy + h / 2 + 6), (cx - w, cy + h / 2)], fill=rgba(page))
    d.polygon([(cx + 2, cy - h / 2 + 6), (cx + w, cy - h / 2), (cx + w, cy + h / 2), (cx + 2, cy + h / 2 + 6)], fill=rgba(page))
    d.line((cx, cy - h / 2 + 6, cx, cy + h / 2 + 8), fill=rgba(paged), width=3)
    return (cx - w, cy - h / 2, cx + w, cy + h / 2)


def lines_on(d, x0, x1, y0, n, gap, slope=0.0, col=PAGED):
    for i in range(n):
        y = y0 + i * gap
        d.line((x0, y + slope * 0, x1, y + slope * (x1 - x0)), fill=rgba(col), width=3)


def star(d, cx, cy, r, inner=0.45, points=5, fill=GOLD, shade=GOLDD, turn=-90):
    pts = []
    for i in range(points * 2):
        a = math.radians(turn + i * 180 / points)
        k = r if i % 2 == 0 else r * inner
        pts.append((cx + math.cos(a) * k, cy + math.sin(a) * k))
    d.polygon(pts, fill=rgba(fill))
    for i in range(0, points * 2, 2):
        a, b = pts[i], pts[(i + 1) % (points * 2)]
        d.polygon([a, b, (cx, cy)], fill=rgba(shade))


def sparkle(d, cx, cy, r, col=GOLDL):
    d.polygon([(cx, cy - r), (cx + r * 0.22, cy - r * 0.22), (cx + r, cy), (cx + r * 0.22, cy + r * 0.22),
               (cx, cy + r), (cx - r * 0.22, cy + r * 0.22), (cx - r, cy), (cx - r * 0.22, cy - r * 0.22)], fill=rgba(col))


def plus(d, cx, cy, r, col=GREEN, dark=GREEND):
    t = r * 0.38
    d.rounded_rectangle((cx - r - 3, cy - t - 3, cx + r + 3, cy + t + 3), 5, fill=rgba(dark))
    d.rounded_rectangle((cx - t - 3, cy - r - 3, cx + t + 3, cy + r + 3), 5, fill=rgba(dark))
    d.rounded_rectangle((cx - r, cy - t, cx + r, cy + t), 4, fill=rgba(col))
    d.rounded_rectangle((cx - t, cy - r, cx + t, cy + r), 4, fill=rgba(col))


def minus(d, cx, cy, r, col=(214, 62, 50), dark=(110, 20, 16)):
    t = r * 0.38
    d.rounded_rectangle((cx - r - 3, cy - t - 3, cx + r + 3, cy + t + 3), 5, fill=rgba(dark))
    d.rounded_rectangle((cx - r, cy - t, cx + r, cy + t), 4, fill=rgba(col))


def arrow_up(d, cx, cy, r, col=GREEN, dark=GREEND):
    pts = [(cx, cy - r), (cx + r, cy), (cx + r * 0.42, cy), (cx + r * 0.42, cy + r), (cx - r * 0.42, cy + r), (cx - r * 0.42, cy), (cx - r, cy)]
    d.polygon([(x + 3, y + 3) for x, y in pts], fill=rgba(dark))
    d.polygon(pts, fill=rgba(col))


def m_profile():
    img, d = plaque()
    bust(d, 64, 58, 1.0)
    return img


def m_players():
    img, d = plaque()
    bust(d, 80, 50, 0.78, coat=(48, 92, 160), coatd=(26, 52, 100))
    bust(d, 52, 60, 0.92)
    return img


def m_skills():
    img, d = plaque()
    x0, y0, x1, y1 = open_book(d, 64, 72, 38, 34)
    lines_on(d, x0 + 6, 58, y0 + 10, 3, 8)
    lines_on(d, 70, x1 - 6, y0 + 10, 3, 8)
    sparkle(d, 64, 38, 22, (255, 214, 92))
    sparkle(d, 64, 38, 11, (255, 250, 220))
    return img


def m_dex():
    img, d = plaque(core=(46, 40, 86), deep=(20, 16, 44))
    x0, y0, x1, y1 = open_book(d, 64, 66, 40, 44)
    lines_on(d, x0 + 6, 58, y0 + 10, 4, 8)
    fruit_on(img, "fruit_nika", 86, 64, 40)
    return img


def m_hotbar():
    img, d = plaque()
    for i, x in enumerate((26, 53, 80)):
        frame = (250, 250, 250) if i == 1 else (120, 124, 132)
        d.rectangle((x - 2, 58, x + 24, 84), fill=rgba(EDGE))
        d.rectangle((x, 60, x + 22, 82), fill=rgba(frame))
        d.rectangle((x + 3, 63, x + 19, 79), fill=rgba((54, 56, 62)))
    d.ellipse((32, 66, 42, 76), fill=rgba((230, 96, 60)))
    d.ellipse((59, 66, 69, 76), fill=rgba((110, 200, 240)))
    d.ellipse((86, 66, 96, 76), fill=rgba((150, 220, 90)))
    d.arc((30, 24, 98, 76), 200, 340, fill=rgba(GOLD), width=7)
    d.polygon([(90, 30), (104, 44), (86, 48)], fill=rgba(GOLD))
    return img


def m_records():
    img, d = plaque()
    d.polygon([(40, 22), (56, 22), (72, 62), (58, 66)], fill=rgba((188, 40, 36)))
    d.polygon([(88, 22), (72, 22), (56, 62), (70, 66)], fill=rgba((44, 84, 170)))
    d.ellipse((38, 52, 90, 104), fill=rgba(GOLDD))
    d.ellipse((42, 56, 86, 100), fill=rgba(GOLD))
    d.ellipse((48, 62, 80, 94), fill=rgba(mix(GOLD, GOLDD, 0.4)))
    star(d, 64, 78, 14, fill=GOLDL, shade=GOLD)
    return img


def m_guide():
    img, d = plaque()
    d.ellipse((24, 22, 104, 102), fill=rgba(GOLDD))
    d.ellipse((29, 27, 99, 97), fill=rgba(CREAM))
    d.ellipse((34, 32, 94, 92), fill=rgba(mix(CREAM, CREAMD, 0.5)))
    draw_compass(d, 64, 62, 30, ring=False, main=(60, 70, 96), light=(150, 160, 180), dark=(30, 34, 48))
    return img


def m_settings():
    img, d = plaque()
    cx, cy = 64, 62
    for i in range(8):
        a = math.radians(i * 45 + 22.5)
        ex, ey = cx + math.cos(a) * 44, cy + math.sin(a) * 44
        d.line((cx, cy, ex, ey), fill=rgba(WOODD), width=9)
        d.line((cx, cy, ex, ey), fill=rgba(WOOD), width=5)
        d.ellipse((ex - 6, ey - 6, ex + 6, ey + 6), fill=rgba(WOOD), outline=rgba(WOODD), width=2)
    d.ellipse((cx - 30, cy - 30, cx + 30, cy + 30), outline=rgba(WOODD), width=11)
    d.ellipse((cx - 28, cy - 28, cx + 28, cy + 28), outline=rgba(WOOD), width=6)
    d.ellipse((cx - 11, cy - 11, cx + 11, cy + 11), fill=rgba(GOLD), outline=rgba(GOLDD), width=3)
    return img


def m_admin():
    img, d = plaque(rim=(222, 186, 90), core=(70, 28, 30), deep=(34, 10, 12))
    gold, dark = (246, 200, 84), GOLDD
    d.ellipse((54, 18, 74, 38), outline=rgba(dark), width=8)
    d.ellipse((55, 19, 73, 37), outline=rgba(gold), width=5)
    d.rectangle((58, 36, 70, 96), fill=rgba(dark))
    d.rectangle((60, 36, 68, 94), fill=rgba(gold))
    d.rounded_rectangle((38, 44, 90, 54), 4, fill=rgba(dark))
    d.rounded_rectangle((40, 46, 88, 52), 3, fill=rgba(gold))
    d.arc((30, 52, 98, 104), 15, 165, fill=rgba(dark), width=12)
    d.arc((32, 54, 96, 102), 15, 165, fill=rgba(gold), width=7)
    for sx in (-1, 1):
        x = 64 + sx * 33
        d.polygon([(x, 68), (x + sx * 9, 82), (x - sx * 8, 80)], fill=rgba(gold))
    star(d, 64, 31, 6, fill=(255, 240, 180), shade=gold)
    return img


def m_back():
    img, d = plaque()
    pts = [(26, 62), (58, 32), (58, 50), (100, 50), (100, 74), (58, 74), (58, 92)]
    d.polygon([(x + 3, y + 4) for x, y in pts], fill=rgba(EDGE))
    d.polygon(pts, fill=rgba(CREAM))
    d.polygon([(58, 62), (100, 62), (100, 74), (58, 74), (58, 92), (26, 62)], fill=rgba(CREAMD))
    return img


def m_close():
    img, d = plaque(core=(70, 26, 24), deep=(34, 10, 10))
    for a in (45, -45):
        r = math.radians(a)
        dx, dy = math.cos(r) * 34, math.sin(r) * 34
        d.line((64 - dx, 62 - dy, 64 + dx, 62 + dy), fill=rgba(EDGE), width=20)
        d.line((64 - dx, 62 - dy, 64 + dx, 62 + dy), fill=rgba((226, 72, 58)), width=13)
    return img


def m_fruit_mark(mark):
    def make():
        img, d = plaque()
        fruit_on(img, "fruit_hito", 58, 66, 66)
        d = ImageDraw.Draw(img)
        if mark == "give":
            plus(d, 90, 40, 14)
        elif mark == "take":
            minus(d, 90, 40, 14)
        else:
            for i in range(10):
                a = math.radians(i * 36)
                d.line((58 + math.cos(a) * 30, 66 + math.sin(a) * 30, 58 + math.cos(a) * 44, 66 + math.sin(a) * 44), fill=rgba(GOLDL), width=5)
            img2 = canvas()
            img2.alpha_composite(img)
            fruit_on(img2, "fruit_hito", 58, 66, 66)
            d = ImageDraw.Draw(img2)
            sparkle(d, 92, 34, 14, (255, 250, 210))
            return img2
        return img
    return make


def m_mastery():
    img, d = plaque()
    star(d, 58, 64, 34, fill=GOLD, shade=GOLDD)
    star(d, 58, 64, 18, fill=GOLDL, shade=GOLD)
    arrow_up(d, 92, 78, 16)
    return img


def m_hourglass():
    img, d = plaque()
    d.rectangle((38, 22, 90, 30), fill=rgba(WOODD))
    d.rectangle((38, 96, 90, 104), fill=rgba(WOODD))
    d.polygon([(44, 30), (84, 30), (66, 62), (84, 96), (44, 96), (62, 62)], fill=rgba((200, 230, 246)))
    d.polygon([(52, 38), (76, 38), (64, 56)], fill=rgba((236, 196, 96)))
    d.polygon([(64, 70), (80, 92), (48, 92)], fill=rgba((236, 196, 96)))
    d.line((64, 56, 64, 90), fill=rgba((236, 196, 96)), width=3)
    for x in (40, 88):
        d.line((x, 30, x, 96), fill=rgba(WOOD), width=5)
    return img


def m_film():
    img, d = plaque()
    d.rectangle((28, 52, 100, 100), fill=rgba((34, 34, 40)))
    d.rectangle((32, 56, 96, 96), fill=rgba((54, 54, 62)))
    d.polygon([(54, 62), (54, 90), (80, 76)], fill=rgba(CREAM))
    d.polygon([(26, 36), (98, 26), (100, 42), (28, 52)], fill=rgba((34, 34, 40)))
    for i in range(4):
        x = 34 + i * 17
        d.polygon([(x, 35), (x + 8, 34), (x + 12, 48), (x + 4, 49)], fill=rgba(CREAM))
    return img


def m_switch(on):
    def make():
        img, d = plaque()
        body = GREEN if on else (120, 124, 132)
        dark = GREEND if on else (60, 62, 70)
        d.rounded_rectangle((26, 46, 102, 82), 18, fill=rgba(dark))
        d.rounded_rectangle((29, 49, 99, 79), 15, fill=rgba(body))
        kx = 84 if on else 44
        d.ellipse((kx - 17, 47, kx + 17, 81), fill=rgba(EDGE))
        d.ellipse((kx - 14, 50, kx + 14, 78), fill=rgba(CREAM))
        return img
    return make


def m_sea():
    img, d = plaque()
    for i, y in enumerate((44, 64, 84)):
        col = WAVEL if i == 0 else WAVE if i == 1 else (40, 110, 170)
        for x in range(24, 104, 26):
            d.arc((x, y - 10, x + 26, y + 10), 200, 340, fill=rgba(col), width=7)
    return img


def m_pvp():
    img, d = plaque(core=(70, 26, 24), deep=(34, 10, 10))
    for sx in (-1, 1):
        x0, x1 = 64 - sx * 34, 64 + sx * 30
        d.line((x0, 92, x1, 28), fill=rgba(STEELD), width=11)
        d.line((x0, 92, x1, 28), fill=rgba(STEEL), width=6)
        gx, gy = 64 - sx * 22, 74
        d.line((gx - 12, gy - 6 * sx * -1, gx + 12, gy + 6 * sx * -1), fill=rgba(GOLD), width=7)
        d.ellipse((x0 - 6, 86, x0 + 6, 98), fill=rgba(GOLDD))
    return img


def m_forms():
    img, d = plaque()
    d.arc((26, 24, 102, 100), 200, 330, fill=rgba(GOLD), width=9)
    d.arc((26, 24, 102, 100), 20, 150, fill=rgba((110, 200, 240)), width=9)
    d.polygon([(96, 44), (104, 64), (84, 58)], fill=rgba(GOLD))
    d.polygon([(32, 80), (24, 60), (44, 66)], fill=rgba((110, 200, 240)))
    bust(d, 64, 54, 0.62)
    return img


def m_commands():
    img, d = plaque()
    d.rounded_rectangle((24, 30, 104, 96), 8, fill=rgba((22, 24, 30)))
    d.rectangle((24, 30, 104, 42), fill=rgba((70, 74, 86)))
    for i, c in enumerate(((230, 80, 70), (240, 200, 80), (110, 200, 90))):
        d.ellipse((30 + i * 10, 33, 36 + i * 10, 39), fill=rgba(c))
    d.line((40, 82, 56, 52), fill=rgba(GREEN), width=7)
    d.rectangle((62, 76, 86, 82), fill=rgba(CREAM))
    return img


def m_logbook():
    img, d = plaque()
    book = G.icon_logbook().resize((84, 84), Image.LANCZOS)
    img.alpha_composite(book, (22, 22))
    return img


def m_fruit_book():
    img, d = plaque(core=(46, 40, 86), deep=(20, 16, 44))
    fruit_on(img, "fruit_seiryu", 64, 64, 78)
    return img


def m_swords():
    img, d = plaque(core=(40, 52, 78), deep=(14, 20, 36))
    G.katana(d, 34, 96, 98, 30, w=8)
    G.katana(d, 94, 96, 30, 30, w=8, guard=(200, 70, 60))
    return img


def m_ships():
    img, d = plaque(core=(96, 150, 190), deep=(24, 62, 96))
    for y, col in ((98, (38, 92, 134)), (102, (28, 74, 112))):
        d.rectangle((23, y, 105, 106), fill=rgba(col))
    ship = GSH.icon().resize((86, 86), Image.LANCZOS)
    img.alpha_composite(ship, (21, 21))
    for x in (26, 46, 66, 86):
        d.arc((x, 96, x + 16, 106), 200, 340, fill=rgba((214, 238, 250)), width=3)
    return img


def m_grades():
    img, d = plaque(core=(70, 46, 30), deep=(30, 18, 10))
    for i, h in enumerate((18, 30, 42, 56)):
        x = 30 + i * 18
        d.rectangle((x, 96 - h, x + 12, 96), fill=rgba(mix(GOLD, (255, 255, 255), 0.1 * i)))
        d.rectangle((x, 96 - h, x + 12, 99 - h), fill=rgba(GOLDL))
    star(d, 87, 34, 13)
    return img


def m_stats():
    img, d = plaque()
    rows = [((228, 40, 54), (255, 140, 146), 0.8), ((30, 150, 230), (150, 222, 255), 0.56), ((222, 128, 40), (252, 186, 110), 0.9)]
    for i, (col, light, frac) in enumerate(rows):
        y = 33 + i * 22
        d.rounded_rectangle((28, y, 100, y + 16), 6, fill=rgba(EDGE))
        d.rounded_rectangle((32, y + 4, 96, y + 12), 3, fill=rgba((12, 22, 36)))
        w = int(64 * frac)
        d.rounded_rectangle((32, y + 4, 32 + w, y + 12), 3, fill=rgba(col))
        d.line((34, y + 5, 30 + w, y + 5), fill=rgba(light), width=2)
    star(d, 96, 92, 13, fill=GOLD, shade=GOLDD)
    return img


def m_kizaru():
    img, d = plaque(core=(122, 92, 34), deep=(44, 30, 12))
    for i in range(12):
        a = math.radians(i * 30 + 15)
        b = math.radians(i * 30 + 21)
        d.polygon([(64, 50), (64 + math.cos(a) * 42, 50 + math.sin(a) * 42), (64 + math.cos(b) * 42, 50 + math.sin(b) * 42)], fill=rgba((255, 226, 120), 150))
    white, shade, suit, suitd = (244, 246, 250), (188, 196, 214), (248, 206, 46), (206, 150, 28)
    skin, skind, hair = (190, 128, 86), (142, 90, 58), (26, 24, 30)
    d.polygon([(22, 107), (26, 82), (44, 72), (84, 72), (102, 82), (106, 107)], fill=rgba(white))
    d.polygon([(22, 107), (26, 82), (38, 75), (36, 107)], fill=rgba(shade))
    d.polygon([(106, 107), (102, 82), (90, 75), (92, 107)], fill=rgba(shade))
    d.polygon([(42, 107), (46, 74), (82, 74), (86, 107)], fill=rgba(suit))
    for x in (50, 56, 72, 78):
        d.line((x, 78, x - 1 if x < 64 else x + 1, 107), fill=rgba(suitd), width=2)
    d.polygon([(54, 73), (74, 73), (64, 96)], fill=rgba((22, 96, 104)))
    d.polygon([(61, 76), (67, 76), (69, 92), (64, 98), (59, 92)], fill=rgba((112, 60, 164)))
    d.polygon([(46, 74), (55, 72), (64, 98), (56, 95)], fill=rgba(suitd))
    d.polygon([(82, 74), (73, 72), (64, 98), (72, 95)], fill=rgba(suitd))
    d.rectangle((57, 62, 71, 76), fill=rgba(skind))
    d.rounded_rectangle((47, 30, 81, 70), 13, fill=rgba(skin))
    d.pieslice((45, 24, 83, 58), 180, 360, fill=rgba(hair))
    d.rectangle((45, 40, 49, 52), fill=rgba(hair))
    d.rectangle((79, 40, 83, 52), fill=rgba(hair))
    d.line((49, 43, 60, 45), fill=rgba(hair), width=3)
    d.line((68, 45, 79, 43), fill=rgba(hair), width=3)
    for cx in (55, 73):
        d.ellipse((cx - 8, 44, cx + 8, 58), fill=rgba(EDGE))
        d.ellipse((cx - 6, 46, cx + 6, 56), fill=rgba((150, 82, 46)))
        d.line((cx - 3, 48, cx + 1, 48), fill=rgba((240, 190, 140)), width=2)
    d.line((62, 49, 66, 49), fill=rgba(EDGE), width=3)
    d.line((56, 62, 72, 62), fill=rgba(hair), width=3)
    d.line((60, 66, 68, 66), fill=rgba(skind), width=2)
    d.polygon([(60, 68), (68, 68), (64, 74)], fill=rgba(hair))
    sparkle(d, 94, 34, 11, (255, 246, 190))
    return img


def m_kaido():
    img, d = plaque(core=(70, 56, 134), deep=(20, 14, 42))
    bolt = (226, 232, 255)
    for pts in (((30, 24), (38, 36), (33, 38), (42, 52)), ((98, 22), (90, 34), (96, 36), (86, 50))):
        d.line(pts, fill=rgba(bolt, 190), width=3, joint="curve")
    jet, jetl = (30, 30, 44), (64, 66, 96)
    mane = [(64, 22), (72, 30), (82, 24), (86, 34), (98, 32), (96, 44), (106, 50), (98, 58), (106, 70), (96, 74), (102, 88),
            (88, 86), (40, 86), (26, 88), (32, 74), (22, 70), (30, 58), (22, 50), (32, 44), (30, 32), (42, 34), (46, 24), (56, 30)]
    d.polygon(mane, fill=rgba(jet))
    for x0, y0, x1, y1 in ((34, 48, 42, 60), (94, 48, 86, 60), (30, 66, 40, 76), (98, 66, 88, 76)):
        d.line((x0, y0, x1, y1), fill=rgba(jetl), width=2)
    coat, coatd, plume, plumed = (88, 68, 156), (52, 38, 104), (232, 226, 246), (176, 164, 214)
    d.polygon([(20, 107), (26, 88), (44, 80), (84, 80), (102, 88), (108, 107)], fill=rgba(coat))
    d.polygon([(20, 107), (26, 88), (38, 84), (36, 107)], fill=rgba(coatd))
    d.polygon([(108, 107), (102, 88), (90, 84), (92, 107)], fill=rgba(coatd))
    for i, cx in enumerate(range(36, 96, 8)):
        cy = 84 + (2 if i % 2 else 0)
        d.ellipse((cx - 7, cy - 6, cx + 7, cy + 6), fill=rgba(plumed))
        d.ellipse((cx - 6, cy - 6, cx + 5, cy + 4), fill=rgba(plume))
    skin, skins, skind = (218, 166, 120), (184, 130, 92), (120, 78, 54)
    d.rectangle((56, 68, 72, 82), fill=rgba(skins))
    d.rounded_rectangle((45, 36, 83, 76), 12, fill=rgba(skin))
    d.rounded_rectangle((45, 36, 51, 72), 4, fill=rgba(skins))
    d.rounded_rectangle((77, 36, 83, 72), 4, fill=rgba(skins))
    d.polygon([(46, 38), (56, 30), (64, 34), (72, 30), (82, 38), (82, 44), (72, 40), (64, 44), (56, 40), (46, 44)], fill=rgba(jet))
    horn, hornd = (236, 230, 214), (150, 140, 122)
    spine = ((16, 47), (21, 38), (26, 31), (30, 26), (33, 23))
    for sx in (-1, 1):
        for col, grow in ((hornd, 1.2), (horn, 0.0)):
            left, right = [], []
            for i, (x, y) in enumerate(spine):
                nx, ny = spine[min(i + 1, len(spine) - 1)]
                px, py = spine[max(i - 1, 0)]
                tx, ty = nx - px, ny - py
                n = math.hypot(tx, ty) or 1.0
                w = 3.6 * (1 - i / (len(spine) - 1)) + 0.6 + grow
                left.append((64 + sx * (x - ty / n * w), y + tx / n * w))
                right.append((64 + sx * (x + ty / n * w), y - tx / n * w))
            d.polygon(left + right[::-1], fill=rgba(col))
    d.line((49, 47, 61, 52), fill=rgba(EDGE), width=4)
    d.line((67, 52, 79, 47), fill=rgba(EDGE), width=4)
    for cx in (55, 73):
        d.ellipse((cx - 5, 53, cx + 5, 59), fill=rgba((222, 208, 182)))
        d.ellipse((cx - 2, 54, cx + 2, 58), fill=rgba((58, 34, 22)))
    d.line((64, 54, 63, 62), fill=rgba(skind), width=2)
    d.line((60, 63, 67, 63), fill=rgba(skind), width=2)
    d.polygon([(64, 64), (54, 66), (46, 72), (52, 74), (58, 69), (64, 68), (70, 69), (76, 74), (82, 72), (74, 66)], fill=rgba(jet))
    d.line((58, 71, 70, 71), fill=rgba((96, 40, 36)), width=2)
    d.polygon([(56, 73), (72, 73), (70, 86), (64, 100), (58, 86)], fill=rgba(jet))
    d.line((64, 76, 64, 96), fill=rgba(jetl), width=1)
    sparkle(d, 100, 100, 7, (226, 232, 255))
    return img


MENU = {
    "profile": m_profile, "players": m_players, "skills": m_skills, "dex": m_dex, "hotbar": m_hotbar,
    "records": m_records, "guide": m_guide, "settings": m_settings, "admin": m_admin, "back": m_back,
    "close": m_close, "give": m_fruit_mark("give"), "take": m_fruit_mark("take"), "grant": m_fruit_mark("grant"),
    "mastery": m_mastery, "hourglass": m_hourglass, "film": m_film, "on": m_switch(True), "off": m_switch(False),
    "sea": m_sea, "pvp": m_pvp, "forms": m_forms, "commands": m_commands, "logbook": m_logbook, "fruits": m_fruit_book,
    "swords": m_swords, "ships": m_ships, "grades": m_grades, "stats": m_stats, "kizaru": m_kizaru,
    "kaido": m_kaido,
}


def glyph(img, rows, x, y, col):
    px = img.load()
    for r, line in enumerate(rows):
        for c, ch in enumerate(line):
            if ch == "#":
                px[x + c, y + r] = rgba(col)


def unknown(src):
    out = Image.new("RGBA", src.size, (0, 0, 0, 0))
    sp, op = src.load(), out.load()
    w, h = src.size
    for x in range(w):
        for y in range(h):
            if sp[x, y][3]:
                edge = any(not (0 <= x + dx < w and 0 <= y + dy < h) or not sp[x + dx, y + dy][3]
                           for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
                op[x, y] = (12, 14, 26, 255) if edge else (40, 44, 70, 255)
    glyph(out, QMARK, w // 2 - 2, h // 2 - 2, (210, 214, 230))
    return out


def paint_leather(base, grain):
    def p(tile, rnd):
        noise_fill(tile, rnd, base, 0.05)
        px = tile.load()
        n = tile.size[0]
        for _ in range(n):
            x, y = rnd.randrange(n), rnd.randrange(n)
            px[x, y] = grain + (255,)
    return p


def paint_spine(tile, rnd):
    noise_fill(tile, rnd, LEATHERD, 0.05)
    px = tile.load()
    n = tile.size[0]
    for y0 in (2, 7, 12):
        for x in range(n):
            px[x, y0] = GOLD + (255,)
            px[x, y0 + 1] = GOLDD + (255,)


def paint_pages(tile, rnd):
    px = tile.load()
    n = tile.size[0]
    for y in range(n):
        c = PAGED if y % 2 else PAGE
        for x in range(n):
            px[x, y] = jitter(c + (255,), rnd, 0.03)


def paint_gold(tile, rnd):
    noise_fill(tile, rnd, GOLD, 0.08)
    px = tile.load()
    n = tile.size[0]
    for i in range(n):
        px[i, 0] = GOLDL + (255,)
        px[0, i] = GOLDL + (255,)


def paint_compass(tile, rnd):
    big = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    draw_compass(ImageDraw.Draw(big), 32, 32, 29)
    small = big.resize(tile.size, Image.NEAREST)
    tile.paste(small, (0, 0))


def paint_ribbon(tile, rnd):
    noise_fill(tile, rnd, RED, 0.06)


def book_atlas():
    a = Atlas(64, 16, 9100)
    a.swatch("cover", paint_leather(LEATHER, LEATHERL))
    a.swatch("spine", paint_spine)
    a.swatch("pages", paint_pages)
    a.swatch("gold", paint_gold)
    a.swatch("compass", paint_compass)
    a.swatch("ribbon", paint_ribbon)
    return a


def book_body(g, a):
    g.bone("obj", None, (0, 0, 0))
    w, h, t, c = 2.5, 3.2, 0.9, 0.3
    g.box("obj", (-w, -h, -t), (2 * w, 2 * h, c), "cover", dens=3)
    g.box("obj", (-w, -h, t - c), (2 * w, 2 * h, c), "cover", dens=3)
    g.box("obj", (-w + 0.2, -h + 0.2, -t + c), (2 * w - 0.35, 2 * h - 0.4, 2 * (t - c)), "pages", faces={"north": None, "south": None}, dens=3)
    g.box("obj", (-w - 0.3, -h, -t), (0.3, 2 * h, 2 * t), "spine", dens=3)
    for sx in (-1, 1):
        for sy in (-1, 1):
            x = w - 0.7 if sx > 0 else -w
            y = h - 0.7 if sy > 0 else -h
            g.box("obj", (x, y, -t - 0.08), (0.7, 0.7, 0.08), "gold", faces={"south": None}, dens=4)
    g.box("obj", (-1.15, -0.9, -t - 0.06), (2.3, 2.3, 0.06), "compass", faces={"north": a.fixed("compass", 0, 0, 16, 16), "south": None,
                                                                         "east": None, "west": None, "up": None, "down": None})
    g.box("obj", (w - 0.25, -0.45, -t - 0.1), (0.5, 0.9, 2 * t + 0.2), "gold", faces={"west": None}, dens=4)
    g.box("obj", (0.45, -h - 1.3, -0.05), (0.5, 1.5, 0.1), "ribbon", dens=4)


def book_geometry():
    a = book_atlas()
    geo = Geo("geometry.truepiece.held_logbook", a, bounds=(3, 3), offset=(0, 1, 0))
    geo.bone("item", None, (0, 24, 0))
    geo.by["item"]["binding"] = "q.item_slot_to_bone_name(c.item_slot)"
    centre = (0, FM.GRIP_Y + FM.LIFT, 0)
    geo.bone("base", "item", centre)
    book_body(FM.Placed(geo, centre, "base"), a)
    return geo, a


def book_files():
    geo, a = book_geometry()
    wjson(RP / "models" / "entity" / "held_logbook.geo.json", geo.json(), compact=True)
    save(a.img, RP / "textures" / "models" / "truepiece" / "logbook.png")
    wjson(RP / "attachables" / "logbook.json", {"format_version": "1.10.0", "minecraft:attachable": {"description": {
        "identifier": G.LOGBOOK_ID,
        "materials": {"default": "entity_alphatest"},
        "textures": {"default": "textures/models/truepiece/logbook"},
        "geometry": {"default": "geometry.truepiece.held_logbook"},
        "animations": {"third": "animation.truepiece.held.third", "first": "animation.truepiece.held.first",
                       "tilt": "animation.truepiece.logbook.tilt"},
        "scripts": {"animate": [{"third": "!c.is_first_person"}, {"first": "c.is_first_person"}, "tilt"]},
        "render_controllers": ["controller.render.truepiece.default"]}}})
    wjson(RP / "animations" / "logbook.animation.json", {"format_version": "1.10.0", "animations": {
        "animation.truepiece.logbook.tilt": {"loop": True, "bones": {
            "obj": {"rotation": [BOOK_TILT[0], "math.sin(q.life_time * 60) * 5 + " + str(BOOK_TILT[1]), BOOK_TILT[2]]}}}}})


BOOK_TILT = (0.0, -70.0, 0.0)


def main():
    UI.mkdir(parents=True, exist_ok=True)
    n = 0
    for name, fn in MENU.items():
        save(finish(fn()), UI / f"{name}.png")
        n += 1
    for iid, (_, fid) in G.FRUITS.items():
        src = Image.open(G.ICONS / f"{iid}.png").convert("RGBA")
        save(unknown(src), UI / f"unknown_{fid}.png")
        n += 1
    save(unknown(Image.open(G.ICONS / "fruit_hito.png").convert("RGBA")), UI / "unknown.png")
    book_files()
    print("menu icons written:", n + 1)


def sheet(path):
    files = sorted(UI.glob("*.png"))
    cols, cell = 10, 84
    rows = (len(files) + cols - 1) // cols
    img = Image.new("RGBA", (cols * cell, rows * (cell + 14)), (60, 62, 68, 255))
    d = ImageDraw.Draw(img)
    for i, f in enumerate(files):
        im = Image.open(f).convert("RGBA").resize((64, 64), Image.NEAREST)
        x, y = (i % cols) * cell, (i // cols) * (cell + 14)
        img.alpha_composite(im, (x + 10, y + 4))
        d.text((x + 4, y + 72), f.stem[:13], fill=(230, 230, 230))
    img.save(path)


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "--sheet":
        sheet(sys.argv[2])
    else:
        main()
