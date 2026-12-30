#!/usr/bin/env python3
from idle_kit import WAIT, bake

BONES = ("root", "waist", "body", "head", "rightArm", "rFore", "rHand", "leftArm", "lFore", "lHand", "rightLeg", "leftLeg")
STAND = {"waist": (0, 6, 2), "body": (-3, 3, 1), "head": (-3, -9, 4), "rightLeg": (3, 12, 3), "leftLeg": (-11, -16, -5), "drop": -0.25}
SWAY = {"waist": (-2, 6, 3), "body": (-4, 3, 1), "head": (0, -11, 7), "drop": 0.0}
GLANCE = {"waist": (-1, 5, 1), "body": (-3, -2, 0), "head": (-5, 12, -3), "drop": -0.1}
STAND_KEYS = [(0.0, "lin", {}), (2.0, "io", SWAY), (2.6, "lin", SWAY), (4.4, "io", {}), (5.2, "io", GLANCE), (7.0, "lin", GLANCE), (8.2, "io", {})]

READY = {"rightArm": (-62, 8, 3), "rFore": (-35, 4, -9)}
TENSE = {"rightArm": (-66, 8, 4), "rFore": (-31, 4, -9)}
BRACE = {"waist": (-3, -18, 0), "head": (3, 18, 4), "rightLeg": (-16, 8, 2), "leftLeg": (8, -22, -5), "drop": -0.5}
BRACE_UP = {"waist": (-5, -18, 0), "drop": -0.2}

LIT = {"waist": (-4, 0, 0), "head": (4, 0, 0), "rightArm": (4, -10, 20), "rFore": (-34, 4, 0), "leftArm": (4, 10, -20), "lFore": (-34, -4, 0),
       "rightLeg": (8, 4, 3), "leftLeg": (-8, -4, -3), "drop": 2.4}
LIT_UP = {"waist": (-7, 0, 0), "head": (6, 0, 0), "rightArm": (2, -10, 25), "leftArm": (2, 10, -25), "rightLeg": (11, 4, 4), "leftLeg": (-4, -4, -4), "drop": 4.2}

G_UP = {"rightArm": (-74, 0, 14), "rFore": (-107, -11, 13), "head": (9, -4, 0), "body": (0, 3, 1)}
G_PUSH = {"rightArm": (-77, 0, 14), "rFore": (-109, -11, 13), "head": (2, -4, 0), "body": (-3, 3, 1)}
G_PEER = {**G_PUSH, "head": (4, 14, -4)}
GLASSES = [(0.0, "lin", {}), (0.65, "io", G_UP), (0.85, "lin", G_UP), (1.05, "in", G_PUSH), (1.4, "lin", G_PUSH), (1.9, "io", G_PEER), (2.5, "lin", G_PEER), (3.2, "io", {})]

C_HIGH = {"leftArm": (-44, 12, -19), "lFore": (-119, 21, -6), "head": (4, 6, 6), "body": (-3, 0, 0)}
C_LOW = {"leftArm": (-40, 12, -19), "lFore": (-111, 21, -6), "head": (0, 8, 8), "body": (-3, 0, 0)}
GOATEE = [(0.0, "lin", {}), (0.65, "io", C_HIGH), (1.1, "io", C_LOW), (1.45, "io", C_HIGH), (1.95, "io", C_LOW), (2.3, "io", C_HIGH), (2.8, "io", C_LOW), (3.6, "io", {})]

F_UP = {"leftArm": (-54, -2, -5), "lFore": (-97, 0, 6), "head": (2, -26, -4), "body": (-3, 0, 0)}
F_NEAR = {"leftArm": (-58, 4, -5), "lFore": (-101, 2, 6), "head": (6, -24, -8), "body": (-1, 0, 0)}
F_FLICK = {"leftArm": (-66, -8, -8), "lFore": (-36, 0, 4), "head": (-3, -10, 2), "body": (-3, 0, 0)}
GLINT = [(0.0, "lin", {}), (0.7, "io", F_UP), (1.2, "lin", F_UP), (1.9, "io", F_NEAR), (2.6, "io", F_UP), (2.8, "in", F_FLICK), (3.3, "lin", F_FLICK), (4.1, "io", {})]

Y_COVER = {"rightArm": (-93, 1, 24), "rFore": (-81, -34, -8), "head": (-6, 0, 0), "body": (-3, 0, 0)}
Y_WIDE = {"rightArm": (-98, 2, 25), "rFore": (-84, -34, -4), "head": (-13, 0, 3), "waist": (-8, 4, 1), "body": (-3, 0, 0), "rightLeg": (-3, 12, 3), "drop": 0.1}
Y_SAG = {"rightArm": (-20, 0, 18), "rFore": (-40, 0, 0), "head": (13, 0, 5), "body": (4, 0, 0), "drop": -0.6}
YAWN = [(0.0, "lin", {}), (0.7, "io", Y_COVER), (1.4, "io", Y_WIDE), (2.4, "lin", Y_WIDE), (3.0, "io", Y_SAG), (3.3, "lin", Y_SAG), (4.0, "io", {})]

P_OPEN = {"leftArm": (-41, -2, -4), "lFore": (-78, 14, -2), "head": (12, -16, -3), "drop": 3.0}
P_LIFT = {"leftArm": (-70, -6, -12), "lFore": (-60, 6, 0), "head": (-8, -14, 0), "waist": (-9, 0, 0), "drop": 5.0}
PALM = [(0.0, "lin", {}), (0.8, "io", P_OPEN), (1.8, "io", {**P_OPEN, "drop": 4.0, "head": (10, -14, 3)}), (2.6, "io", P_LIFT), (3.1, "lin", P_LIFT), (4.0, "io", {})]
A_WIDE = {"rightArm": (-10, -8, 58), "rFore": (-26, 0, 0), "leftArm": (-10, 8, -58), "lFore": (-26, 0, 0), "waist": (-12, 0, 0), "head": (-14, 0, 0), "rightLeg": (13, 4, 3),
          "leftLeg": (4, -4, -3), "drop": 7.0}
ASCEND = [(0.0, "lin", {}), (0.4, "io", {"waist": (2, 0, 0), "drop": 1.6}), (1.4, "io", A_WIDE), (2.9, "lin", {**A_WIDE, "drop": 8.0}), (4.2, "io", {})]

LOOPS = {"stand": (STAND, STAND_KEYS, "(1 - v.cast) * v.rest * (1 - v.alert) * (1 - v.lit)"),
         "ready": (READY, [(0.0, "lin", {}), (1.1, "io", TENSE), (2.2, "io", {})], "(1 - v.cast) * v.alert * (1 - v.lit)"),
         "brace": (BRACE, [(0.0, "lin", {}), (1.1, "io", BRACE_UP), (2.2, "io", {})], "(1 - v.cast) * v.rest * v.alert * (1 - v.lit)"),
         "lit": (LIT, [(0.0, "lin", {}), (1.9, "io", LIT_UP), (3.8, "io", {})], "(1 - v.cast) * v.lit * (1 - v.move * 0.7)")}
SHIVER = (1.4, 2.4, 4.0, 0.5)
GESTURES = {"glasses": (STAND, GLASSES, None, "r"), "goatee": (STAND, GOATEE, None, "l"), "glint": (STAND, GLINT, None, "l"), "yawn": (STAND, YAWN, SHIVER, "r"),
            "palm": (LIT, PALM, None, ""), "ascend": (LIT, ASCEND, None, "")}
HUMAN = [n for n, g in GESTURES.items() if g[3]]
LIGHT = [n for n, g in GESTURES.items() if not g[3]]


def animations():
    out = {}
    for name, (base, keys, weight) in LOOPS.items():
        out[f"animation.truepiece.kizaru.{name}"] = {"loop": True, "blend_weight": weight, "animation_length": keys[-1][0],
                                                     "bones": bake(BONES, keys, keys[-1][0], base)}
    for name, (base, keys, shake, _) in GESTURES.items():
        out[f"animation.truepiece.kizaru.{name}"] = {"animation_length": keys[-1][0], "bones": bake(BONES, keys, keys[-1][0], base, base, shake)}
    return out


def out_of_pocket(side):
    spans = [f"(v.pick == {k} && v.beat > {WAIT + 0.05} && v.beat < {round(WAIT + GESTURES[n][1][-1][0] - 0.35, 2)})"
             for k, n in enumerate(HUMAN) if GESTURES[n][3] == side]
    return "(v.calm && (" + " || ".join(spans) + "))"
