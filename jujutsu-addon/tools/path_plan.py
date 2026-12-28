W, H = 380, 228
S = 4
MAGIC = "cde"
LEFT = (4, 14, 202, 210)
RIGHT = (174, 14, 202, 210)
LEAN = 28
GAP = 3.0
HIT = {"sorcerer": (4, 14, 172, 210), "curse": (204, 14, 172, 210)}
HEART = {"sorcerer": (99, 83), "curse": (285, 83)}
EMBLEM = 112
FIRE = 168
FLIP = (256, 256, 16)
EYE = 48
WINK = (192, 192, 20)
NAMES = {"sorcerer": (15, 144, 158, 46), "curse": (201, 144, 158, 46)}
NOTES = {"sorcerer": (15, 191, 158, 11), "curse": (201, 191, 158, 11)}
SEAM = (166, 0, 48, 228)
SPARK = (96, 456, 12)
SCROLL = (256, 232)
PLAQUE = (117, 0, 146, 30)
CREED = (121, 212.5, 138, 15)
PAGE = {"sorcerer": RIGHT, "curse": LEFT}
TEXT = {"sorcerer": (208, 24, 160), "curse": (12, 24, 160)}
HEAD = (160, 32)
TRAIT = (160, 27)
ICON = 26
VOW = (160, 27)
BACK = (70, 14)

LAYOUTS = {"fork": "1", "sorcerer": "2", "curse": "3"}
ZONES = {"sorcerer": "1", "curse": "2", "trait": "3", "vow": "4", "back": "5"}
NAMED = 30
PATHS = {"sorcerer": ("\u546a\u8853\u5e2b", "Jujutsu Sorcerer"), "curse": ("\u546a\u970a", "Cursed Spirit")}
SCROLLS = {**PATHS, "gojo": ("\u4e94\u6761\u5bb6", "Gojo Clan")}
TRAITS = {
    "sorcerer": ("ward", "flash", "exorcist"),
    "curse": ("regrowth", "night", "light"),
}
SIGNS = "\u5c90\u8def\u8a93\u7d04"


def seam(y):
    x, top, w, h = LEFT
    return x + w - LEAN * (y - top) / h - GAP / 2
