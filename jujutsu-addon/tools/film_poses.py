import film_plan as F

T = F.AT
START, DROP = 0.0, T["still"]
at = lambda name, base=0.0, more=0.0: round(T[name] - base + more, 2)
CALM = {"head": (11, 0, 0), "rightArm": (2, 0, 4), "leftArm": (2, 0, -4), "rightLeg": (0, 0, 2.4), "leftLeg": (0, 0, -2.4)}
COVER = {"rightArm": (-128, -41, 0), "leftArm": (2, 0, -5), "head": (12, 0, 0), "waist": (3, 0, 0), "body": (0, 5, 0), "rightLeg": (0, 0, 2.6), "leftLeg": (0, 0, -2.6)}
AWAY = {"rightArm": (-104, 34, 24), "leftArm": (2, 0, -7), "head": (-3, 0, 0), "waist": (-2, 0, 0), "body": (0, -8, 0), "rightLeg": (0, 0, 3), "leftLeg": (0, 0, -3)}
OPEN = {"rightArm": (-24, 6, 26), "leftArm": (0, 0, -9), "head": (-5, 0, 0), "waist": (-3, 0, 0), "body": (0, -4, 0), "rightLeg": (0, 0, 3), "leftLeg": (0, 0, -3)}
SIGN = {"rightArm": (-124, -34, 0), "leftArm": (6, 0, -8), "head": (5, 0, 0), "waist": (2, 0, 0), "body": (0, 0, 0), "rightLeg": (0, 0, 3), "leftLeg": (0, 0, -3), "drop": -0.1}
AFLOAT = {"rightLeg": (9, 0, 2), "leftLeg": (-5, 0, -2), "drop": 4.0}
MASTER = {**AFLOAT, "rightArm": (-120, -32, 0), "leftArm": (4, 0, -10), "head": (-6, 0, 0), "waist": (-3, 0, 0), "body": (0, 0, 0)}
WIDE = {**AFLOAT, "rightArm": (-16, 0, 62), "leftArm": (-16, 0, -62), "head": (-15, 0, 0), "waist": (-7, 0, 0), "body": (0, 0, 0), "drop": 5.5}
HELD = {**AFLOAT, "rightArm": (-22, 0, 80), "leftArm": (-22, 0, -80), "head": (-21, 0, 0), "waist": (-9, 0, 0), "body": (0, 0, 0), "drop": 6.5}
POINT = {**AFLOAT, "rightArm": (-84, -8, 0), "leftArm": (8, 0, -14), "head": (5, 0, 0), "waist": (2, 0, 0), "body": (0, 10, 0), "drop": 3.4}
HUSH = {**AFLOAT, "rightArm": (-118, -30, 0), "leftArm": (8, 0, -12), "head": (4, 5, 0), "waist": (0, 0, 0), "body": (0, 0, 0), "drop": 2.4}
REST = {n: (0, 0, 0) for n in ("rightArm", "leftArm", "head", "body", "waist", "rightLeg", "leftLeg")}

KEYS = {
    "void_raise": [
        (0.0, CALM), (at("veil", 0, -0.2), CALM), (at("veil", 0, 0.75), COVER), (at("bare"), {**COVER, "rightArm": (-130, -42, 0), "head": (14, 0, 0)}), (at("ignite"), AWAY), (at("ignite", 0, 0.7), OPEN),
        (at("sign", 0, -0.45), {**OPEN, "head": (-2, 0, 0)}), (at("sign"), SIGN), (at("press", 0, -0.05), {**SIGN, "rightArm": (-126, -35, 0), "head": (9, 0, 0)}), (at("press", 0, 0.1), {**SIGN, "rightArm": (-120, -32, 0), "head": (-4, 0, 0), "waist": (-4, 0, 0)}),
        (7.4, {**SIGN, "rightArm": (-120, -32, 0), "head": (-4, 0, 0), "waist": (-4, 0, 0)}),
    ],
    "void_master": [
        (0.0, {**MASTER, "drop": 0.0}), (at("drop", DROP), {**MASTER, "drop": 0.6}), (at("name", DROP), MASTER), (at("face", DROP), {**MASTER, "head": (-3, 0, 0)}), (at("hole", DROP, -0.4), {**MASTER, "head": (-4, 0, 0)}),
        (at("flood", DROP), MASTER), (at("flood", DROP, 0.9), WIDE), (at("torrent", DROP), HELD), (at("pale", DROP), {**HELD, "drop": 7.0}), (at("reign", DROP), {**POINT, "drop": 4.0}), (at("reign", DROP, 0.8), POINT),
        (at("lower", DROP, -0.4), POINT), (at("lower", DROP, 0.2), HUSH), (at("home", DROP, -0.1), HUSH), (round(F.LENGTH - DROP, 2), REST),
    ],
    "film_rest": [(0.0, REST), (0.1, REST)],
}
LONG = {n: k[-1][0] for n, k in KEYS.items()}
FAST = {"void_raise": {at("ignite"), at("sign"), at("press", 0, 0.1)}, "void_master": {at("flood", DROP, 0.9), at("lower", DROP, 0.2)}, "film_rest": set()}
SHAKES = {"void_raise": (at("sign"), at("press"), 0.8), "void_master": (at("flood", DROP, 0.9), at("pale", DROP), 0.6)}
