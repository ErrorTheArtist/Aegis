#!/usr/bin/env python3
from idle_kit import bake

BONES = ("root", "body", "neck", "head", "tail", "ear_l", "ear_r", "leg0", "leg0_k", "leg1", "leg1_k", "leg2", "leg2_k", "leg3", "leg3_k")
STAND = {"body": (0, 0, -2), "neck": (10, 6, 2), "head": (-4, 0, -3), "leg3": (-10, 0, 0), "leg3_k": (24, 0, 0), "leg0": (4, 0, 0), "leg1": (-5, 0, 0)}
SHIFT = {"body": (0, 0, 1), "neck": (4, -4, -2), "head": (0, 0, 3), "ear_l": (0, 0, -16)}
STAND_KEYS = [(0.0, "lin", {}), (2.2, "io", SHIFT), (3.2, "lin", SHIFT), (5.4, "io", {})]

G_DOWN = {"body": (12, 0, 0), "neck": (96, 0, 0), "head": (-14, 0, 0), "leg0": (-12, 0, 0), "leg1": (8, 0, 0)}
G_CHEW = {**G_DOWN, "neck": (92, 5, 0), "head": (-6, 0, 5)}
G_CHEW2 = {**G_DOWN, "neck": (98, -5, 0), "head": (-16, 0, -5)}
G_LIFT = {"neck": (-8, 0, 0), "head": (-6, 0, 0), "ear_l": (0, 0, -20), "ear_r": (0, 0, 20)}
GRAZE = [(0.0, "lin", {}), (0.9, "io", G_DOWN), (1.3, "io", G_CHEW), (1.65, "io", G_CHEW2), (2.0, "io", G_CHEW), (2.35, "io", G_CHEW2), (2.7, "io", G_CHEW), (3.1, "io", G_DOWN),
         (3.9, "io", G_LIFT), (4.5, "lin", G_LIFT), (5.2, "io", {})]

L_SIDE = {"neck": (4, 44, 8), "head": (-4, 34, 8), "ear_l": (0, 0, -24)}
L_BACK = {"neck": (2, -50, -8), "head": (-2, -38, -8), "ear_r": (0, 0, 24), "body": (0, 0, 2)}
LOOK = [(0.0, "lin", {}), (0.7, "io", L_SIDE), (1.7, "lin", L_SIDE), (2.6, "io", L_BACK), (3.6, "lin", L_BACK), (4.4, "io", {})]

P_UP = {"body": (3, 0, 2), "neck": (26, 0, 0), "head": (10, 0, 0), "leg1": (-46, 0, 0), "leg1_k": (62, 0, 0), "leg0": (6, 0, 0)}
P_FAR = {**P_UP, "leg1": (-34, 0, 0), "leg1_k": (14, 0, 0)}
P_DRAG = {**P_UP, "leg1": (26, 0, 0), "leg1_k": (22, 0, 0), "neck": (34, 0, 0)}
PAW = [(0.0, "lin", {}), (0.4, "io", P_UP), (0.6, "io", P_FAR), (0.85, "in", P_DRAG), (1.15, "io", P_UP), (1.35, "io", P_FAR), (1.6, "in", P_DRAG), (1.9, "io", P_UP), (2.1, "io", P_FAR),
       (2.35, "in", P_DRAG), (3.1, "io", {})]

S_LOW = {"neck": (20, 0, 0), "head": (8, 0, 0), "leg0": (0, 0, -4), "leg1": (0, 0, 4), "drop": -0.3}
S_L = {**S_LOW, "neck": (20, 10, 22), "head": (8, 0, 30), "body": (0, 0, 5), "ear_l": (0, 0, 50), "ear_r": (0, 0, 50), "tail": (20, 26, 0)}
S_R = {**S_LOW, "neck": (20, -10, -22), "head": (8, 0, -30), "body": (0, 0, -5), "ear_l": (0, 0, -50), "ear_r": (0, 0, -50), "tail": (20, -26, 0)}
SHAKE = [(0.0, "lin", {}), (0.45, "io", S_LOW)] + [(round(0.6 + 0.15 * i, 2), "io", (S_L, S_R)[i % 2]) for i in range(9)] + [(2.0, "io", S_LOW), (2.6, "io", {})]

GESTURES = {"graze": GRAZE, "look": LOOK, "paw": PAW, "shake": SHAKE}


def animations():
    out = {"animation.truepiece.reindeer.stand": {"loop": True, "blend_weight": "(1 - v.move) * (1 - v.air) * (1 - v.busy)", "animation_length": STAND_KEYS[-1][0],
                                                  "bones": bake(BONES, STAND_KEYS, STAND_KEYS[-1][0], STAND)}}
    for name, keys in GESTURES.items():
        out[f"animation.truepiece.reindeer.{name}"] = {"animation_length": keys[-1][0], "bones": bake(BONES, keys, keys[-1][0], STAND, STAND)}
    return out
