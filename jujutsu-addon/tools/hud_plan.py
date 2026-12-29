S = 4
W, H = 134, 58
SPOT = (2, 2)
BELOW = SPOT[1] + H + 2
CREST = (27.5, 27.0)
RIM = 23.0
RING = (17.9, 20.6)
FACE = 18.0
FIRE = (76, 76)
HP = (46, 9, 72, 9)
CE = (49, 23, 62, 8)
SLANT = 0.119
FD = (54, 36, 50, 7)
MEAL = (45.6, 34.6, 10, 10)
ARMOR = (109, 34.8, 10, 10)
ARMOR_TEXT = (119, 36, 13, 9)
LEVEL = (15.5, 47.5, 24, 10)
HELD = 36
CREDIT = (108, 33)
CREDIT_SPOT = (-2, 2)
AWAY = 37
STEPS = 99
RINGS = 48
FLOW = 8
PAD = "~"
MARKER = "jjhud"
VERSION = "2"
FIELDS = [("v", 1), ("show", 1), ("path", 1), ("hp", 2), ("hpt", 2), ("hpc", 1), ("low", 1), ("abs", 1), ("hpx", 11), ("ce", 2), ("cet", 2), ("ces", 1), ("cex", 9), ("fd", 2), ("fdx", 5), ("fdc", 1), ("fed", 1), ("ar", 2),
          ("lv", 4), ("xp", 2), ("film", 1)]
NUMS = ["hp", "hpt", "ce", "cet", "fd", "xp"]
FILM = {"n": None, "b": None, "h": "hint", "d": "domain", "v": "void"}
BAR = 12
TITLES = {"domain": ("Domain Expansion", 190, 22), "void": ("Unlimited Void", 190, 22), "hint": ("Sneak to skip", 70, 12)}
LINES = ["This fan made addon belongs to", "Meric", "discord - alwaysmeric"]


def offsets():
    out, at = {}, len(MARKER)
    for name, wide in FIELDS:
        out[name] = (at, wide)
        at += wide
    return out, at


OFF, LONG = offsets()
