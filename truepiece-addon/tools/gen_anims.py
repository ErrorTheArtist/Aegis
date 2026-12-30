#!/usr/bin/env python3
import json
import math

import form_idles as FI
from tp_kit import BP, RP, apply, rot_matrix, wjson

BONES = ("root", "waist", "body", "head", "rightArm", "leftArm", "rightLeg", "leftLeg")
FPS = 20
SCALE = 0.9375
EASE = {
    "lin": lambda u: u,
    "io": lambda u: 0.5 - 0.5 * math.cos(math.pi * u),
    "out": lambda u: 1 - (1 - u) ** 3,
    "in": lambda u: u ** 3,
}
PIVOT = {"waist": (0, 12, 0), "body": (0, 24, 0), "rightArm": (-5, 22, 0), "leftArm": (5, 22, 0)}
SPEC = {"rightArm": "rs", "leftArm": "ls"}
SIDE = {"rightArm": -1, "leftArm": 1}
SOLID = ("body", "rightArm", "leftArm")
FP_ARM = (95, -45, 115)
BASE_ARM = (2.25, 10.25, 1.25)
GEAR_OF = {"bound": "bound_body", "sun": "sun_body"}
TP = "v.is_first_person ? 0.0 : 1.0"
FIRST = "v.is_first_person ? 1.0 : 0.0"

CROUCH = {"waist": (24, 0, 0), "head": (16, 0, 0), "rightArm": (-32, 0, -10), "leftArm": (-32, 0, 10),
          "rightLeg": (-16, 0, 0), "leftLeg": (-16, 0, 0), "drop": -1.4}
ROAR = {"waist": (0, 0, 0), "head": (-38, 0, 0), "rightArm": (-24, 0, 112), "leftArm": (-24, 0, -112),
        "rightLeg": (0, 0, 9), "leftLeg": (0, 0, -9), "drop": 0.0}
ROAR_KEYS = [(0.0, "lin", {}), (0.35, "io", CROUCH), (0.55, "out", ROAR), (1.25, "lin", ROAR), (1.65, "io", {})]
TREMBLE = (0.55, 1.25, 5.0, 2.0)
PUMP = {"waist": (18, 0, 0), "head": (24, 0, 0), "rightArm": (-62, -34, 0), "leftArm": (-62, 34, 0),
        "rightLeg": (-12, 0, 4), "leftLeg": (-12, 0, -4), "drop": -1.0}
SWELL = {"waist": (8, 0, 0), "head": (14, 0, 0), "rightArm": (-48, -22, 26), "leftArm": (-48, 22, -26),
         "rightLeg": (-8, 0, 6), "leftLeg": (-8, 0, -6), "drop": -0.6}
BURST = {"waist": (-6, 0, 0), "head": (-24, 0, 0), "rightArm": (-14, 0, 78), "leftArm": (-14, 0, -78),
         "rightLeg": (0, 0, 10), "leftLeg": (0, 0, -10), "drop": -0.2}
HEAVY_KEYS = [(0.0, "lin", {}), (0.3, "io", PUMP), (0.45, "io", SWELL), (0.6, "out", BURST), (1.1, "lin", BURST),
              (1.45, "io", {})]
HEAVY_TREMBLE = (0.3, 0.6, 7.0, 2.5)
SHOVE = {"body": (-4, 0, 0), "rightArm": (-90, 12, 0), "leftArm": (-90, -12, 0), "rightLeg": (-12, 0, 0), "leftLeg": (12, 0, 0)}
PALM_KEYS = [(0.0, "lin", {}), (0.1, "io", {"body": (8, 0, 0), "rightArm": (-36, 0, -12), "leftArm": (-36, 0, 12)}),
             (0.2, "out", SHOVE), (0.42, "lin", SHOVE), (0.62, "io", {})]
RAISED = {"rightArm": (-168, 0, -24), "leftArm": (-168, 0, 24), "body": (-6, 0, 0)}
CROSSED = {"rightArm": (-74, -38, 0), "leftArm": (-74, 38, 0), "body": (10, 0, 0), "rightLeg": (-10, 0, 0), "leftLeg": (8, 0, 0)}
CROSS_KEYS = [(0.0, "lin", {}), (0.12, "io", RAISED), (0.22, "out", CROSSED), (0.38, "lin", CROSSED), (0.58, "io", {})]
SPRING = {"waist": (-4, 0, 0), "rightArm": (-160, 0, -18), "leftArm": (-160, 0, 18), "rightLeg": (12, 0, 4),
          "leftLeg": (12, 0, -4), "drop": 0.0}
LEAP_KEYS = [(0.0, "lin", {}), (0.12, "io", {"waist": (22, 0, 0), "head": (-10, 0, 0), "rightArm": (34, 0, -8),
                                           "leftArm": (34, 0, 8), "rightLeg": (-22, 0, 0), "leftLeg": (-22, 0, 0), "drop": -1.3}),
             (0.22, "out", SPRING), (0.5, "lin", SPRING), (0.8, "io", {})]


class Aim:
    def __init__(self, at=None, follow=(1, 1)):
        self.at = at
        self.follow = follow


AIM = Aim()
BOTH = ("rightArm", "leftArm")
RIGHT = ("rightArm",)
THUNDER_UP = 7
THUNDER_OUT = (3, 7)
BAJRANG_LEN = 18
BAJRANG_OUT = (17, 20)

P_WIND = {"body": (0, 30, 0), "head": (-4, -30, 0), "waist": (4, 0, 0), "rightArm": (40, 0, 10), "leftArm": (-56, -12, -4),
          "rightLeg": (14, 0, 0), "leftLeg": (-16, 0, 0), "drop": -0.4}
P_SHOT = {"body": (0, -22, 0), "head": (-8, 22, 0), "waist": (8, 0, 0), "rightArm": AIM, "leftArm": (34, 0, -12),
          "rightLeg": (18, 0, 0), "leftLeg": (-20, 0, 0), "drop": -0.5}
PISTOL_KEYS = [(0.0, "lin", {}), (0.15, "io", P_WIND), (0.25, "out", P_SHOT), (0.7, "lin", P_SHOT), (0.9, "io", {})]
G_SET = {"waist": (12, 0, 0), "head": (-12, 0, 0), "rightArm": AIM, "leftArm": AIM, "rightLeg": (18, 0, 0),
         "leftLeg": (-16, 0, 0), "drop": -0.6}
GATLING_KEYS = [(0.0, "lin", {}), (0.15, "out", G_SET), (2.9, "lin", G_SET), (3.15, "io", {})]
GATLING_TWIST = (0.15, 2.9, 5.0, 10.0)
R_GRAB = {"waist": (10, 0, 0), "head": (-10, 0, 0), "rightArm": AIM, "leftArm": AIM, "rightLeg": (22, 0, 0),
          "leftLeg": (-14, 0, 0), "drop": -0.4}
R_FLY = {"waist": (10, 0, 0), "head": (-10, 0, 0), "rightArm": AIM, "leftArm": AIM, "rightLeg": (30, 0, 6),
         "leftLeg": (42, 0, -6), "drop": 0.0}
ROCKET_KEYS = [(0.0, "lin", {}), (0.1, "out", R_GRAB), (0.4, "lin", R_GRAB), (0.5, "out", R_FLY), (1.05, "lin", R_FLY),
               (1.25, "io", {})]
B_COIL = {"waist": (-8, 0, 0), "head": (8, 0, 0), "rightArm": (54, 0, 14), "leftArm": (54, 0, -14), "rightLeg": (-16, 0, 0),
          "leftLeg": (14, 0, 0), "drop": -0.8, "rs": (1, 2.4), "ls": (1, 2.4)}
B_SHOT = {"waist": (12, 0, 0), "head": (-12, 0, 0), "rightArm": AIM, "leftArm": AIM, "rightLeg": (24, 0, 0),
          "leftLeg": (-20, 0, 0), "drop": -0.5}
BAZOOKA_KEYS = [(0.0, "lin", {}), (0.2, "io", B_COIL), (0.25, "lin", B_COIL), (0.3, "out", B_SHOT), (0.7, "lin", B_SHOT),
                (0.9, "io", {})]
KNEES = {"waist": (26, 0, 0), "head": (14, 0, 0), "rightArm": (-44, 0, -12), "leftArm": (-44, 0, 12),
         "rightLeg": (-18, 0, 0), "leftLeg": (-18, 0, 0), "drop": -1.4}
STEAM_UP = {"waist": (-6, 0, 0), "head": (-12, 0, 0), "rightArm": (18, 0, 16), "leftArm": (18, 0, -16),
            "rightLeg": (0, 0, 6), "leftLeg": (0, 0, -6), "drop": 0.0}
GEAR2_KEYS = [(0.0, "lin", {}), (0.22, "io", KNEES), (0.7, "lin", KNEES), (0.9, "out", STEAM_UP), (1.15, "lin", STEAM_UP),
              (1.4, "io", {})]
GEAR2_TREMBLE = (0.22, 0.7, 9.0, 2.5)
E_RAISE = {"waist": (-10, 0, 0), "head": (-16, 0, 0), "rightArm": (-176, 0, -6), "leftArm": (-24, 0, -26), "drop": 0.0,
           "rs": (3.0, 3.0)}
E_SLAM = {"waist": (24, 0, 0), "head": (-14, 0, 0), "rightArm": Aim((0.0, 0.0, -4.5), (0, 1)), "leftArm": (18, 0, -16),
          "rightLeg": (-30, 0, 0), "leftLeg": (22, 0, 0), "drop": -1.3, "rs": (3.0, "reach")}
ELEPHANT_KEYS = [(0.0, "lin", {}), (0.25, "io", E_RAISE), (0.5, "lin", E_RAISE), (0.6, "in", E_SLAM), (0.9, "lin", E_SLAM),
                 (1.15, "io", {})]
ELEPHANT_TREMBLE = (0.25, 0.5, 8.0, 2.0)
BLOW = {"head": (12, 0, 0), "rightArm": (-122, -44, 0), "leftArm": (-20, 0, 18), "waist": (6, 0, 0), "drop": -0.3}
SWOLE = {"waist": (-8, 0, 0), "head": (-22, 0, 0), "rightArm": (-18, 0, 82), "leftArm": (-18, 0, -82),
         "rightLeg": (0, 0, 10), "leftLeg": (0, 0, -10), "drop": -0.4}
GEAR4_KEYS = [(0.0, "lin", {}), (0.25, "io", BLOW), (0.62, "lin", BLOW), (0.82, "out", SWOLE), (1.2, "lin", SWOLE),
              (1.5, "io", {})]
GEAR4_TREMBLE = (0.25, 0.62, 8.0, 3.0)
K_PULL = {"body": (0, 32, 0), "head": (-6, -32, 0), "waist": (6, 0, 0), "rightArm": (56, 0, 12), "leftArm": (-48, -14, -6),
          "rightLeg": (16, 0, 0), "leftLeg": (-20, 0, 0), "drop": -0.7, "rs": (1, 0.55)}
K_SHOT = {"body": (0, -24, 0), "head": (-10, 24, 0), "waist": (10, 0, 0), "rightArm": AIM, "leftArm": (32, 0, -10),
          "rightLeg": (20, 0, 0), "leftLeg": (-22, 0, 0), "drop": -0.6}
KONG_KEYS = [(0.0, "lin", {}), (0.3, "io", K_PULL), (0.35, "lin", K_PULL), (0.4, "out", K_SHOT), (0.85, "lin", K_SHOT),
             (1.05, "io", {})]
CULVERIN_KEYS = [(0.0, "lin", {}), (0.2, "io", K_PULL), (0.25, "out", K_SHOT), (1.1, "lin", K_SHOT), (1.4, "io", {})]
L_TWIST = {"body": (0, 36, 0), "head": (-6, -36, 0), "waist": (6, 0, 0), "rightArm": (46, 0, 14), "leftArm": (34, 18, -10),
           "rightLeg": (16, 0, 0), "leftLeg": (-16, 0, 0), "drop": -0.6, "rs": (1, 0.6), "ls": (1, 0.6)}
L_SHOT = {"body": (0, -6, 0), "head": (-10, 6, 0), "waist": (10, 0, 0), "rightArm": AIM, "leftArm": AIM,
          "rightLeg": (20, 0, 0), "leftLeg": (-18, 0, 0), "drop": -0.6}
LEO_KEYS = [(0.0, "lin", {}), (0.3, "io", L_TWIST), (0.35, "lin", L_TWIST), (0.4, "out", L_SHOT), (0.9, "lin", L_SHOT),
            (1.1, "io", {})]
HUDDLE = {"waist": (14, 0, 0), "head": (10, 0, 0), "rightArm": (-62, -20, 0), "leftArm": (-62, 20, 0),
          "rightLeg": (-12, 0, 0), "leftLeg": (-12, 0, 0), "drop": -0.9}
LAUGH = {"waist": (-10, 0, 0), "head": (-34, 0, 0), "rightArm": (-10, 0, 148), "leftArm": (-10, 0, -148),
         "rightLeg": (0, 0, 12), "leftLeg": (0, 0, -12), "drop": 0.0}
GEAR5_KEYS = [(0.0, "lin", {}), (0.3, "io", HUDDLE), (0.6, "out", LAUGH), (1.45, "lin", LAUGH), (1.8, "io", {})]
GEAR5_TREMBLE = (0.6, 1.45, 6.0, 3.5)
J_LIFT = {"waist": (-4, 0, 0), "head": (-14, 0, 0), "rightArm": (-130, 0, 0), "leftArm": (-14, 0, -20), "rs": (1.3, 1.15)}
J_HEAVE = {"waist": (-8, 0, 0), "head": (-26, 0, 0), "rightArm": (-180, 0, 0), "leftArm": (-20, 0, -30), "drop": 0.0,
           "rs": (3.4, 2.6)}
J_AIMED = {"body": (0, -18, 0), "head": (-14, 18, 0), "waist": (14, 0, 0), "rightArm": AIM, "leftArm": (26, 0, -10),
           "rightLeg": (26, 0, 0), "leftLeg": (-20, 0, 0), "drop": -1.0, "rs": (3.4, 2.6)}
J_SHOT = dict(J_AIMED, rs=(3.4, f"L{BAJRANG_LEN}"))
J_BACK = dict(J_AIMED, rs=(1, 1))
BAJRANG_KEYS = [(0.0, "lin", {}), (0.1, "io", J_LIFT), (0.75, "io", J_HEAVE), (0.85, "out", J_AIMED), (1.0, "out", J_SHOT),
                (1.4, "lin", J_SHOT), (1.7, "in", J_BACK), (1.8, "io", {})]
BAJRANG_TREMBLE = (0.35, 0.75, 7.0, 2.0)
T_UP = {"head": (-40, 0, 0), "rightArm": (-180, 0, 0), "leftArm": (-30, 0, -20), "drop": 0.0}
T_REACH = dict(T_UP, rs=(1, f"L{THUNDER_UP}"))
T_HURL = {"waist": (20, 0, 0), "head": (-16, 0, 0), "rightArm": (-40, 0, 0), "leftArm": (20, 0, -12), "rightLeg": (-24, 0, 0),
          "leftLeg": (18, 0, 0), "drop": -0.9}
THUNDER_KEYS = [(0.0, "lin", {}), (0.15, "out", T_UP), (0.35, "out", T_REACH), (0.55, "lin", T_REACH), (0.65, "in", T_HURL),
                (0.95, "lin", T_HURL), (1.2, "io", {})]
O_HOP = {"waist": (-6, 0, 0), "head": (-10, 0, 0), "rightArm": (-160, 0, -18), "leftArm": (-160, 0, 18), "drop": 0.4}
O_SLAP = {"waist": (42, 0, 0), "head": (-24, 0, 0), "rightArm": Aim((-0.35, 0.0, -1.7), (0, 0)),
          "leftArm": Aim((0.35, 0.0, -1.7), (0, 0)), "rightLeg": (-40, 0, 0), "leftLeg": (-40, 0, 0), "drop": -2.8,
          "rs": (1.2, "reach"), "ls": (1.2, "reach")}
TOON_KEYS = [(0.0, "lin", {}), (0.2, "io", O_HOP), (0.35, "in", O_SLAP), (0.75, "lin", O_SLAP), (1.1, "io", {})]
BOUND_LOW = {"waist": (10, 0, 0), "head": (-8, 0, 0), "rightArm": (-40, -12, 16), "leftArm": (-40, 12, -16),
             "rightLeg": (-8, 0, 4), "leftLeg": (-8, 0, -4), "drop": 0.0}
BOUND_HIGH = {"waist": (6, 0, 0), "head": (-5, 0, 0), "rightArm": (-50, -16, 22), "leftArm": (-50, 16, -22),
              "rightLeg": (-34, 0, 9), "leftLeg": (-34, 0, -9), "drop": 5.0}
BOUND_STANCE_KEYS = [(0.0, "lin", BOUND_LOW), (0.4, "out", BOUND_HIGH), (0.8, "in", BOUND_LOW)]
SUN_A = {"body": (0, 0, 3), "head": (0, 0, -5), "rightArm": (-6, 0, 12), "leftArm": (-10, 0, -8), "drop": 0.0}
SUN_B = {"body": (0, 0, 0), "head": (-6, 0, 0), "rightArm": (-12, 0, 16), "leftArm": (-12, 0, -16), "drop": 1.2}
SUN_C = {"body": (0, 0, -3), "head": (0, 0, 5), "rightArm": (-10, 0, 8), "leftArm": (-6, 0, -12), "drop": 0.0}
SUN_STANCE_KEYS = [(0.0, "lin", SUN_A), (0.6, "io", SUN_B), (1.2, "io", SUN_C), (1.8, "io", SUN_B), (2.4, "io", SUN_A)]
STANCE_BLEND = ("(v.is_first_person || q.is_sneaking || q.is_swimming || q.is_riding || q.is_sleeping || q.is_gliding)"
                " ? 0.0 : 1.0")
HY_REST = {"waist": (8, 12, 0), "body": (4, 4, 0), "head": (-13, -14, 4), "rightArm": (-14, -10, 9), "leftArm": (-30, 12, -13), "rightLeg": (14, 22, 5),
           "leftLeg": (-15, -14, -5), "drop": -1.2}
HY_FULL = {"waist": (4, 12, 0), "body": (-2, 4, 0), "head": (-4, -14, 4), "rightArm": (-8, -10, 15), "leftArm": (-24, 12, -19), "rightLeg": (14, 22, 5),
           "leftLeg": (-15, -14, -5), "drop": -0.6}
HYBRID_STANCE_KEYS = [(0.0, "lin", HY_REST), (1.6, "io", HY_FULL), (1.9, "lin", HY_FULL), (3.8, "io", HY_REST)]
STILL = "(1 - math.clamp(q.modified_move_speed * 4, 0, 1))"
IDLE_BLEND = STANCE_BLEND.replace(": 1.0", f": {STILL}")
HYBRID_IDLES = {
    "neck": ([(0.0, "lin", {}), (0.45, "io", {"head": (10, 6, 30), "rightArm": (0, 0, 10), "leftArm": (0, 0, -4)}),
              (0.85, "lin", {"head": (10, 6, 30), "rightArm": (0, 0, 10), "leftArm": (0, 0, -4)}),
              (1.4, "io", {"head": (14, 20, -28), "rightArm": (0, 0, 2), "leftArm": (0, 0, -12)}),
              (1.8, "lin", {"head": (14, 20, -28), "rightArm": (0, 0, 2), "leftArm": (0, 0, -12)}),
              (2.2, "io", {"body": (-6, 0, 0), "head": (-10, 10, 0), "rightArm": (10, 0, 14), "leftArm": (16, 0, -14)}), (2.9, "io", {})], 2.9, None),
    "claw": ([(0.0, "lin", {}), (0.6, "io", {"rightArm": (-74, -2, -6), "head": (14, 26, 6), "body": (0, -10, 0), "leftArm": (14, 0, 0)}),
              (1.9, "lin", {"rightArm": (-80, -2, -6), "head": (14, 28, 6), "body": (0, -10, 0), "leftArm": (14, 0, 0)}),
              (2.15, "in", {"rightArm": (26, 0, 12), "head": (6, 6, 0), "body": (4, 8, 0), "leftArm": (4, 0, 0)}),
              (2.5, "lin", {"rightArm": (26, 0, 12), "head": (6, 6, 0), "body": (4, 8, 0), "leftArm": (4, 0, 0)}), (3.2, "io", {})], 3.2,
             (0.8, 1.9, 7.0, 0.8)),
    "loom": ([(0.0, "lin", {}), (0.7, "io", {"waist": (14, 0, 0), "head": (-10, 34, 0), "rightArm": (-22, 0, 8), "leftArm": (-14, 0, -8), "drop": -0.6}),
              (1.2, "lin", {"waist": (14, 0, 0), "head": (-10, 34, 0), "rightArm": (-22, 0, 8), "leftArm": (-14, 0, -8), "drop": -0.6}),
              (2.4, "io", {"waist": (14, -6, 0), "head": (-10, -26, 0), "rightArm": (-18, 0, 10), "leftArm": (-20, 0, -10), "drop": -0.6}),
              (2.9, "lin", {"waist": (14, -6, 0), "head": (-10, -26, 0), "rightArm": (-18, 0, 10), "leftArm": (-20, 0, -10), "drop": -0.6}),
              (3.7, "io", {})], 3.7, None),
    "flare": ([(0.0, "lin", {}), (0.5, "io", {"waist": (8, 0, 0), "head": (12, 0, 0), "rightArm": (-20, 0, -4), "leftArm": (-12, 0, 4), "drop": -0.8}),
               (0.95, "out", {"waist": (-12, 0, 0), "head": (-22, 0, 0), "rightArm": (12, 0, 40), "leftArm": (26, 0, -40), "drop": 0.4}),
               (2.1, "lin", {"waist": (-12, 0, 0), "head": (-26, 0, 0), "rightArm": (12, 0, 44), "leftArm": (26, 0, -44), "drop": 0.4}),
               (2.9, "io", {})], 2.9, (0.95, 2.1, 6.0, 1.0)),
}

LIE_SHIFT = 0.85
SHIFTED = -16 * LIE_SHIFT / SCALE
LIE = {"root": (-90, 0, 0), "head": (6, 0, 12), "rightArm": (0, 0, 38), "leftArm": (0, 0, -24), "rightLeg": (0, 0, 8),
       "leftLeg": (0, 0, -12), "drop": 3.0, "fwd": SHIFTED}
SIT = {"root": (-90, 0, 0), "waist": (86, 0, 0), "head": (14, 0, 0), "rightArm": (32, 0, 16), "leftArm": (28, 0, -16),
       "rightLeg": (0, 0, 7), "leftLeg": (0, 0, -7), "drop": 2.25, "fwd": SHIFTED}
STAND_A = {"waist": (-5, 0, 0), "head": (-12, 0, 0), "rightArm": (-8, 0, 12), "leftArm": (-6, 0, -14),
           "rightLeg": (0, 0, 6), "leftLeg": (0, 0, -6)}
STAND_B = dict(STAND_A, waist=(-3, 0, 0), head=(-14, 0, 3), rightArm=(-4, 0, 16), leftArm=(-10, 0, -10), drop=0.3)
STRETCHED = {"waist": (-10, 0, 0), "head": (-26, 0, 0), "rightArm": (-176, 0, -12), "leftArm": (-176, 0, 12),
             "rightLeg": (0, 0, 10), "leftLeg": (0, 0, -10), "drop": 0.6, "rs": (0.9, 1.9), "ls": (0.9, 1.9)}
FACE = {"waist": (-14, 0, 0), "head": (-30, 0, 6), "rightArm": Aim((0.0, 1.62, -0.36), (0, 0)),
        "leftArm": Aim((0.06, 0.98, -0.3), (0, 0)), "rightLeg": (0, 0, 8), "leftLeg": (0, 0, -8)}
ROLL = {"root": (-90, 0, 0), "head": (-14, 0, 0), "rightArm": (-58, 0, -18), "leftArm": (-58, 0, 18),
        "rightLeg": (-84, 0, 12), "leftLeg": (-76, 0, -12), "drop": 3.0}
HERO = {"waist": (-8, 0, 0), "head": (-16, 0, 0), "rightArm": (-12, 0, 30), "leftArm": (-12, 0, -30),
        "rightLeg": (0, 0, 9), "leftLeg": (0, 0, -9)}
WALK_SPEED = 1.3
STEP = {"rightLeg": (-30, 0, 2), "leftLeg": (30, 0, -2), "rightArm": (24, 0, 8), "leftArm": (-24, 0, -8), "head": (-6, 0, 0),
        "waist": (-2, 0, 0)}
MID = {"rightLeg": (0, 0, 2), "leftLeg": (0, 0, -2), "rightArm": (0, 0, 8), "leftArm": (0, 0, -8), "head": (-6, 0, 0),
       "waist": (-2, 0, 0), "drop": 0.7}


def mirrored(pose):
    out = dict(pose)
    for a, b in (("rightLeg", "leftLeg"), ("rightArm", "leftArm")):
        ra, rb = pose[a], pose[b]
        out[a], out[b] = (rb[0], rb[1], -rb[2]), (ra[0], ra[1], -ra[2])
    return out


def walk_keys(length):
    keys, t, i = [], 0.0, 0
    cycle = (STEP, MID, mirrored(STEP), MID)
    while t <= length + 1e-6:
        keys.append((round(t, 3), "io" if i else "lin", cycle[i % 4]))
        t += 0.25
        i += 1
    return keys


def advance(speed):
    def mod(t, pose):
        pose["fwd"] = -16 * speed * t / SCALE
    return mod


def shake(t0, t1, hz, amp, bone="body", axis=2):
    def mod(t, pose):
        if t0 <= t <= t1:
            r = list(pose[bone])
            r[axis] += amp * math.sin(2 * math.pi * hz * (t - t0))
            pose[bone] = tuple(r)
    return mod


def kicks(t0, t1, hz, amp):
    def mod(t, pose):
        if t0 <= t <= t1:
            for bone, ph in (("rightLeg", 0.0), ("leftLeg", math.pi)):
                r = pose[bone]
                pose[bone] = (r[0] + amp * math.sin(2 * math.pi * hz * (t - t0) + ph), r[1], r[2])
    return mod


CINE = {
    "g5_lie": dict(keys=[(0.0, "lin", LIE), (1.0, "lin", LIE)], length=1.0, loop=True),
    "g5_rise": dict(keys=[(0.0, "lin", LIE), (0.4, "lin", LIE), (2.3, "io", SIT), (2.9, "lin", SIT)], length=2.9,
                    loop="hold"),
    "g5_sit": dict(keys=[(0.0, "lin", SIT), (1.0, "lin", SIT)], length=1.0, loop=True),
    "g5_stand": dict(keys=[(0.0, "lin", STAND_A), (1.2, "io", STAND_B), (2.4, "io", STAND_A)], length=2.4, loop=True),
    "g5_walk": dict(keys=walk_keys(3.5), length=3.5, loop="hold", mods=(advance(WALK_SPEED),)),
    "g5_march": dict(keys=walk_keys(3.5), length=3.5, loop="hold"),
    "g5_stretch": dict(keys=[(0.0, "lin", STAND_A), (0.14, "out", STRETCHED), (0.6, "lin", STRETCHED)], length=0.6,
                       loop="hold"),
    "g5_face": dict(keys=[(0.0, "lin", STAND_A), (0.2, "out", FACE), (1.6, "lin", FACE)], length=1.6, loop="hold",
                    mods=(shake(0.2, 1.6, 7.0, 3.0), shake(0.2, 1.6, 5.0, 4.0, "head", 0))),
    "g5_roll": dict(keys=[(0.0, "lin", ROLL), (2.4, "lin", ROLL)], length=2.4, loop=True,
                    mods=(kicks(0.0, 2.4, 2.5, 14.0), shake(0.0, 2.4, 6.0, 3.0, "head", 0))),
    "g5_hero": dict(keys=[(0.0, "lin", STAND_A), (0.25, "out", HERO), (3.0, "lin", HERO)], length=3.0, loop="hold"),
}
CINE_OVER = {
    "g5_beat": [(0.0, "lin", {}), (0.05, "out", {"waist": (5, 0, 0), "head": (5, 0, 0), "drop": 0.4}), (0.2, "io", {}),
                (0.37, "lin", {}), (0.42, "out", {"waist": (4, 0, 0), "head": (4, 0, 0), "drop": 0.3}), (0.6, "io", {}),
                (0.8, "lin", {})],
    "g5_twitch": [(0.0, "lin", {}), (0.06, "out", {"rightArm": (-14, 0, 5)}), (0.16, "io", {"rightArm": (-4, 0, 1)}),
                  (0.22, "out", {"rightArm": (-9, 0, 3)}), (0.45, "io", {}), (0.5, "lin", {})],
}


def cine_animations():
    out = {}
    for name, a in CINE.items():
        out[f"animation.truepiece.player.{name}"] = build(a["keys"], a["length"], loop=a.get("loop", False), blend=None,
                                                          mods=a.get("mods", ()), cine=True)
    for name, keys in CINE_OVER.items():
        out[f"animation.truepiece.player.{name}"] = build(keys, keys[-1][0], blend=None)
    return out


REACH = {
    "pistol": dict(arms=RIGHT, steps=list(range(2, 15)), out=(5, 8), hold=10, back=14, length=0.9),
    "gatling": dict(arms=BOTH, steps=[2, 3, 4, 5, 6], pump=(3, 58, 5.0), length=3.15),
    "rocket": dict(arms=BOTH, steps=list(range(3, 25)), out=(2, 5), launch=8, release=18,
                   back=21, length=1.25),
    "bazooka": dict(arms=BOTH, steps=[2, 3, 4, 5, 6, 7], out=(6, 8), hold=11, back=14, length=0.9),
    "kong": dict(arms=RIGHT, steps=list(range(2, 13)), out=(8, 10), hold=13, back=17, length=1.05),
    "culverin": dict(arms=RIGHT, steps=list(range(2, 25)), out=(5, 11), hold=15,
                     back=21, length=1.4),
    "leo": dict(arms=BOTH, steps=[2, 3, 4, 5, 6, 7, 8], out=(8, 10), hold=14, back=18, length=1.1),
}
GATLING_JITTER = {"rightArm": ((7.0, 1310.0, 0.0), (9.0, 970.0, 40.0)), "leftArm": ((7.0, 1170.0, 70.0), (9.0, 1040.0, 200.0))}


def arm_metric(geo=None):
    if geo is None:
        return BASE_ARM
    g = json.loads((RP / "models" / "entity" / f"{geo}.geo.json").read_text())["minecraft:geometry"][0]
    under = {"rightArm"}
    for b in g["bones"]:
        if b.get("parent") in under:
            under.add(b["name"])
    cubes = [c for b in g["bones"] if b["name"] in under for c in b.get("cubes", [])]
    top = max(c["origin"][1] + c["size"][1] + c.get("inflate", 0) for c in cubes)
    bottom = min(c["origin"][1] - c.get("inflate", 0) for c in cubes)
    inner = max(c["origin"][0] + c["size"][0] + c.get("inflate", 0) for c in cubes)
    return (max(BASE_ARM[0], top - 22), max(BASE_ARM[1], 22 - bottom), max(BASE_ARM[2], inner + 5))


def k_of(blocks, m=BASE_ARM):
    return (16 * blocks / SCALE + m[0]) / (m[1] + m[0])


def mat(a, b):
    return tuple(tuple(sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)) for i in range(3))


def turn(pose, bone, q):
    piv = PIVOT[bone]
    r = apply(rot_matrix(*pose.get(bone, (0, 0, 0))), (q[0] - piv[0], q[1] - piv[1], q[2] - piv[2]))
    return (r[0] + piv[0], r[1] + piv[1], r[2] + piv[2])


def shoulder(pose, arm):
    q = turn(pose, "waist", turn(pose, "body", PIVOT[arm]))
    return (q[0], q[1] + pose.get("drop", 0), q[2])


def aim_at(pose, arm, aim):
    far = None
    if aim.at is None:
        d = (0.0, 0.0, -1.0)
    else:
        s = shoulder(pose, arm)
        v = tuple(a * 16 / SCALE - b for a, b in zip(aim.at, s))
        far = math.sqrt(sum(c * c for c in v))
        d = tuple(c / far for c in v)
    m = mat(rot_matrix(*pose.get("waist", (0, 0, 0))), rot_matrix(*pose.get("body", (0, 0, 0))))
    u = tuple(-sum(m[k][i] * d[k] for k in range(3)) for i in range(3))
    rx = -math.degrees(math.acos(max(-1.0, min(1.0, u[1]))))
    ry = math.degrees(math.atan2(u[0], u[2])) if abs(u[0]) + abs(u[2]) > 1e-9 else 0.0
    return (rx, ry, 0.0), (far * SCALE / 16 if far else None)


def resolve(keys, m=BASE_ARM):
    out = []
    for t, ease, pose in keys:
        p = dict(pose)
        for arm, sk in SPEC.items():
            reach = None
            if isinstance(p.get(arm), Aim):
                aim = p[arm]
                p[arm], reach = aim_at(p, arm, aim)
                p[arm + "_f"] = aim.follow
            if sk in p:
                thick, k = p[sk]
                if k == "reach":
                    k = k_of(reach, m)
                elif isinstance(k, str):
                    k = k_of(float(k[1:]), m)
                p[sk] = (thick, k)
        out.append((t, ease, p))
    return out


DEFAULTS = {**{b: (0, 0, 0) for b in BONES}, "drop": 0.0, "fwd": 0.0, "rightArm_f": (0, 0), "leftArm_f": (0, 0),
            "rs": (1, 1), "ls": (1, 1)}


def mix(a, b, u):
    if isinstance(a, tuple):
        return tuple(x + (y - x) * u for x, y in zip(a, b))
    return a + (b - a) * u


def sample(keys, t):
    for (t0, _, a), (t1, ease, b) in zip(keys, keys[1:]):
        if t0 <= t <= t1:
            u = EASE[ease]((t - t0) / (t1 - t0)) if t1 > t0 else 1
            return {k: mix(a.get(k, d), b.get(k, d), u) for k, d in DEFAULTS.items()}
    return {k: keys[-1][2].get(k, d) for k, d in DEFAULTS.items()}


def rot_keys(rot, follow, solid):
    if not solid and not any(abs(w) > 1e-4 for w in follow):
        return [round(v, 2) for v in rot]
    out = []
    for i, v in enumerate(rot):
        e = ("-this" if solid else "") + f"{v:+.2f}"
        if i < 2 and abs(follow[i]) > 1e-4:
            e += f"{follow[i]:+.3f}*q.target_{'xy'[i]}_rotation"
        out.append(e.lstrip("+"))
    return out


def trig(v, w, axis):
    if abs(w) < 1e-4:
        r = math.radians(v)
        return math.sin(r), math.cos(r)
    a = f"({v:.2f}{w:+.3f}*q.target_{axis}_rotation)"
    return f"math.sin{a}", f"math.cos{a}"


def prod(*fs):
    c, parts = 1.0, []
    for x in fs:
        if isinstance(x, str):
            parts.append(x)
        else:
            c *= x
    return c, parts


def total(terms):
    num, text = 0.0, ""
    for c, parts in terms:
        if abs(c) < 1e-5:
            continue
        if parts:
            text += f"{c:+.4f}*" + "*".join(parts)
        else:
            num += c
    if not text:
        return round(num, 3)
    return (f"{num:.3f}" + text) if abs(num) > 1e-5 else text.lstrip("+")


def comp(rot, follow, ox, oy):
    rx, ry, rz = rot
    sx, cx = trig(rx, follow[0], "x")
    sy, cy = trig(ry, follow[1], "y")
    cz, sz = math.cos(math.radians(rz)), math.sin(math.radians(rz))
    return [total([prod(ox * cz, cy), prod(-oy * cz, sx, sy), prod(oy * sz, cx)]),
            total([prod(-ox * sz, cy), prod(oy * sz, sx, sy), prod(oy * cz, cx)]),
            total([prod(-ox, sy), prod(-oy, sx, cy)])]


def twist(t0, t1, hz, amp):
    def mod(t, pose):
        if t0 <= t <= t1:
            b = pose["body"]
            pose["body"] = (b[0], b[1] - amp * math.sin(2 * math.pi * hz * (t - t0)), b[2])
    return mod


def flat(ch, ident):
    return all(isinstance(v, (int, float)) and abs(v - ident) < 0.005 for vals in ch.values() for v in vals)


def entity_head(bones, t):
    r, w, b, h = (bones[n]["rotation"][t] for n in ("root", "waist", "body", "head"))
    pitch = r[0] + w[0] + b[0] + h[0]
    bones["head"]["rotation"][t] = [f"{pitch:.2f}-q.target_x_rotation", round(r[1] + w[1] + b[1] + h[1], 2),
                                    round(r[2] + w[2] + b[2] + h[2], 2)]
    bones["root"]["rotation"][t] = [r[0], f"q.target_y_rotation{r[1]:+.2f}", r[2]]


def walked(fwd):
    if abs(fwd) < 0.005:
        return [0, 0]
    return [f"{fwd:.2f}*math.sin(q.target_y_rotation)", f"{fwd:.2f}*math.cos(q.target_y_rotation)"]


def build(keys, length, tremble=None, loop=False, blend=TP, solid=False, mods=(), m=BASE_ARM, cine=False, drift=False):
    keys = resolve(keys, m)
    frames = [round(i / FPS, 3) for i in range(int(round(length * FPS)) + 1)]
    bones = {}
    for t in frames:
        pose = sample(keys, t)
        if tremble and tremble[0] <= t <= tremble[1]:
            b = pose["body"]
            pose["body"] = (b[0], b[1], b[2] + math.sin((t - tremble[0]) * tremble[2] * 2 * math.pi) * tremble[3])
        for mod in mods:
            mod(t, pose)
        for bone in BONES:
            follow = pose.get(bone + "_f", (0, 0))
            bones.setdefault(bone, {}).setdefault("rotation", {})[str(t)] = rot_keys(pose[bone], follow, solid and bone in SOLID)
        x, z = walked(pose["fwd"]) if cine else (0, round(-pose["fwd"], 2) if drift else 0)
        bones["root"].setdefault("position", {})[str(t)] = [x, round(pose["drop"], 2), z]
        if cine:
            entity_head(bones, str(t))
        for arm, sk in SPEC.items():
            thick, k = pose[sk]
            bones[arm].setdefault("scale", {})[str(t)] = [round(thick, 3), round(k, 3), round(thick, 3)]
            bones[arm].setdefault("position", {})[str(t)] = comp(pose[arm], pose[arm + "_f"], SIDE[arm] * m[2] * (thick - 1),
                                                                -m[0] * (k - 1))
    for bone in list(bones):
        for ch in list(bones[bone]):
            if flat(bones[bone][ch], 1 if ch == "scale" else 0):
                del bones[bone][ch]
        if not bones[bone]:
            del bones[bone]
    if cine:
        bones["head"]["relative_to"] = {"rotation": "entity"}
    out = {"animation_length": length, "bones": bones}
    if blend is not None:
        out["blend_weight"] = blend
    if loop:
        out["loop"] = "hold_on_last_frame" if loop == "hold" else True
    return out


def ramp(a, b):
    return f"math.clamp((q.anim_time-{a:.3f})/{b - a:.3f},0,1)"


def excess(r, step, arm, m):
    k1 = k_of(step, m) - 1
    if "pump" in r:
        a, z, hz = r["pump"][0] / FPS, r["pump"][1] / FPS, r["pump"][2]
        sign = "" if SIDE[arm] < 0 else "-"
        wave = f"math.pow(math.max(0,{sign}math.sin((q.anim_time-{a:.3f})*{360 * hz:.1f})),2)"
        return f"{k1:.3f}*{wave}*{ramp(a, a + 0.05)}*(1-{ramp(z, z + 0.1)})"
    a, b = r["out"][0] / FPS, r["out"][1] / FPS
    grow = f"(1-math.pow(1-{ramp(a, b)},2))"
    if "launch" in r:
        h = min(2.8, max(0.6, step / 10))
        c = 16 / (SCALE * (m[1] + m[0])) * h / 0.09
        lt, rel, back = r["launch"] / FPS, r["release"] / FPS, r["back"] / FPS
        pull = f"(1-math.pow(0.91,math.max(0,(q.anim_time-{lt:.3f})*20)))"
        return f"math.max(0,{k1:.3f}*{grow}-{c:.3f}*{pull})*(1-{ramp(rel, back)})"
    c, d = r["hold"] / FPS, r["back"] / FPS
    return f"{k1:.3f}*{grow}*(1-math.pow({ramp(c, d)},2))"


def times(u, e):
    if isinstance(u, str):
        return f"({u})*({e})"
    return 0 if abs(u) < 1e-4 else f"{u:.4f}*({e})"


def reach_anim(r, step, keys, m):
    at = (r["pump"][0] if "pump" in r else r["out"][1]) + 1
    pose = sample(resolve(keys, m), at / FPS)
    bones = {}
    for arm in r["arms"]:
        e = excess(r, step, arm, m)
        unit = comp(pose[arm], pose[arm + "_f"], 0, -m[0])
        bones[arm] = {"scale": [1, f"1+{e}", 1], "position": [times(u, e) for u in unit]}
        if "pump" in r:
            (ax, wx, px), (ay, wy, py) = GATLING_JITTER[arm]
            bones[arm]["rotation"] = [f"{ax}*math.sin(q.anim_time*{wx}+{px})", f"{ay}*math.sin(q.anim_time*{wy}+{py})", 0]
    return {"animation_length": r["length"], "blend_weight": TP, "bones": bones}


NIKA = {
    "pistol": dict(keys=PISTOL_KEYS, length=0.9),
    "gatling": dict(keys=GATLING_KEYS, length=3.15, mods=(twist(*GATLING_TWIST),)),
    "rocket": dict(keys=ROCKET_KEYS, length=1.25),
    "bazooka": dict(keys=BAZOOKA_KEYS, length=0.9),
    "gear2": dict(keys=GEAR2_KEYS, length=1.4, tremble=GEAR2_TREMBLE),
    "elephant": dict(keys=ELEPHANT_KEYS, length=1.15, tremble=ELEPHANT_TREMBLE),
    "gear4": dict(keys=GEAR4_KEYS, length=1.5, tremble=GEAR4_TREMBLE),
    "kong": dict(keys=KONG_KEYS, length=1.05, form="bound"),
    "culverin": dict(keys=CULVERIN_KEYS, length=1.4, form="bound"),
    "leo": dict(keys=LEO_KEYS, length=1.1, form="bound"),
    "gear5": dict(keys=GEAR5_KEYS, length=1.8, tremble=GEAR5_TREMBLE),
    "bajrang": dict(keys=BAJRANG_KEYS, length=1.8, tremble=BAJRANG_TREMBLE, form="sun"),
    "thunder": dict(keys=THUNDER_KEYS, length=1.2, form="sun"),
    "toon": dict(keys=TOON_KEYS, length=1.1, form="sun"),
}


def metric_of(name):
    return arm_metric(GEAR_OF.get(NIKA[name].get("form")))


def nika_animations():
    out = {}
    for name, a in NIKA.items():
        out[f"animation.truepiece.player.{name}"] = build(a["keys"], a["length"], a.get("tremble"), solid=True,
                                                          mods=a.get("mods", ()), m=metric_of(name))
    for name, r in REACH.items():
        for step in r["steps"]:
            out[f"animation.truepiece.player.{name}.r{step}"] = reach_anim(r, step, NIKA[name]["keys"], metric_of(name))
    return out


def reach_data():
    data = {}
    for name, r in REACH.items():
        d = {"steps": r["steps"]}
        for key in ("out", "pump", "launch"):
            if key in r:
                d[key] = list(r[key]) if isinstance(r[key], tuple) else r[key]
        data[name] = d
    data["thunder"] = {"len": THUNDER_UP, "out": list(THUNDER_OUT)}
    data["bajrang"] = {"len": BAJRANG_LEN, "out": list(BAJRANG_OUT)}
    return data


GASSHO = {"rightArm": (-74, -30, 0), "leftArm": (-74, 30, 0), "head": (14, 0, 0), "body": (4, 0, 0), "drop": -0.6}
BLESS = {"rightArm": (-22, 0, 72), "leftArm": (-22, 0, -72), "head": (-12, 0, 0), "body": (-6, 0, 0)}
GOLDEN_KEYS = [(0.0, "lin", {}), (0.25, "io", GASSHO), (0.75, "lin", GASSHO), (0.95, "out", BLESS), (1.35, "lin", BLESS),
               (1.65, "io", {})]
GOLDEN_TREMBLE = (0.25, 0.75, 6.0, 1.5)
HALF_PRAY = {"leftArm": (-64, 32, 0)}
DAI_WIND = {**HALF_PRAY, "body": (0, -18, 0), "rightArm": (-28, 0, 18)}
DAI_THRUST = {**HALF_PRAY, "body": (0, 20, 0), "rightArm": (-94, 12, 0), "rightLeg": (-10, 0, 0), "leftLeg": (12, 0, 0)}
DAI_PALM_KEYS = [(0.0, "lin", {}), (0.12, "io", DAI_WIND), (0.2, "out", DAI_THRUST), (0.45, "lin", DAI_THRUST),
                 (0.7, "io", {})]
WIDE = {"rightArm": (-20, 0, 96), "leftArm": (-20, 0, -96), "body": (-6, 0, 0), "head": (-8, 0, 0)}
CLAPPED = {"rightArm": (-88, -27, 0), "leftArm": (-88, 27, 0), "body": (6, 0, 0), "head": (6, 0, 0), "drop": -0.4}
DAI_CLAP_KEYS = [(0.0, "lin", {}), (0.2, "io", WIDE), (0.3, "out", CLAPPED), (0.55, "lin", CLAPPED), (0.8, "io", {})]
RISE = {"rightArm": (-172, 0, -12), "leftArm": (-172, 0, 12), "head": (-10, 0, 0), "rightLeg": (-28, 0, 0),
        "leftLeg": (-20, 0, 0), "drop": 0.0}
DAI_RISE_KEYS = [(0.0, "lin", {}), (0.1, "io", {**CROUCH, "rightArm": (20, 0, -8), "leftArm": (20, 0, 8)}),
                 (0.22, "out", RISE), (0.5, "lin", RISE)]
SLAM = {"rightArm": (-48, 0, -22), "leftArm": (-48, 0, 22), "waist": (22, 0, 0), "head": (-6, 0, 0),
        "rightLeg": (-14, 0, 6), "leftLeg": (-14, 0, -6), "drop": -1.6}
DAI_SLAM_KEYS = [(0.0, "lin", RISE), (0.08, "in", SLAM), (0.4, "lin", SLAM), (0.7, "io", {})]
GATHER = {"body": (0, -24, 0), "rightArm": (-22, 0, -8), "leftArm": (-46, -30, 0), "drop": -0.4}
SHOVE_LOW = {"body": (10, 16, 0), "rightArm": (-74, -12, 0), "leftArm": (-74, 12, 0), "rightLeg": (-16, 0, 0),
             "leftLeg": (14, 0, 0), "drop": -0.8}
DAI_WAVE_KEYS = [(0.0, "lin", {}), (0.15, "io", GATHER), (0.28, "out", SHOVE_LOW), (0.5, "lin", SHOVE_LOW), (0.8, "io", {})]
LOTUS = {"rightLeg": (-90, -22, 0), "leftLeg": (-90, 22, 0), "rightArm": (-40, -20, 0), "leftArm": (-40, 20, 0),
         "head": (10, 0, 0), "drop": -10.5}
DAI_LOTUS_KEYS = [(0.0, "lin", {}), (0.4, "io", LOTUS), (0.5, "lin", LOTUS)]
TWIN_WIND = {"rightArm": (32, 0, -12), "leftArm": (32, 0, 12), "body": (8, 0, 0), "drop": -0.6}
TWIN = {"rightArm": (-92, -9, 0), "leftArm": (-92, 9, 0), "body": (-4, 0, 0), "rightLeg": (-12, 0, 0), "leftLeg": (14, 0, 0)}
DAI_TWIN_KEYS = [(0.0, "lin", {}), (0.14, "io", TWIN_WIND), (0.24, "out", TWIN), (0.5, "lin", TWIN), (0.78, "io", {})]
R_PUSH = {"rightArm": (-94, 10, 0), "leftArm": (-36, 0, 12), "body": (0, 14, 0)}
L_PUSH = {"rightArm": (-36, 0, -12), "leftArm": (-94, -10, 0), "body": (0, -14, 0)}
MID = {"rightArm": (-64, 0, -4), "leftArm": (-64, 0, 4), "body": (0, 0, 0)}
DAI_BARRAGE_KEYS = [(0.0, "lin", R_PUSH), (0.125, "io", MID), (0.25, "io", L_PUSH), (0.375, "io", MID), (0.5, "io", R_PUSH)]
INHALE = {"head": (18, 0, 0), "body": (6, 0, 0), "rightArm": (22, 0, -20), "leftArm": (22, 0, 20), "drop": -0.6}
LION = {"head": (-30, 0, 0), "body": (-10, 0, 0), "rightArm": (24, 0, -42), "leftArm": (24, 0, 42), "rightLeg": (-6, 0, 8),
        "leftLeg": (6, 0, -8)}
DAI_ROAR_KEYS = [(0.0, "lin", {}), (0.25, "io", INHALE), (0.38, "out", LION), (1.1, "lin", LION), (1.4, "io", {})]
DAI_ROAR_TREMBLE = (0.38, 1.1, 6.0, 1.8)


def daibutsu_animations():
    sets = {"golden": (GOLDEN_KEYS, 1.65, GOLDEN_TREMBLE, False), "dai_palm": (DAI_PALM_KEYS, 0.7, None, False),
            "dai_clap": (DAI_CLAP_KEYS, 0.8, None, False), "dai_rise": (DAI_RISE_KEYS, 0.5, None, "hold"),
            "dai_slam": (DAI_SLAM_KEYS, 0.7, None, False), "dai_wave": (DAI_WAVE_KEYS, 0.8, None, False),
            "dai_lotus": (DAI_LOTUS_KEYS, 0.5, None, "hold"), "dai_twin": (DAI_TWIN_KEYS, 0.78, None, False),
            "dai_barrage": (DAI_BARRAGE_KEYS, 0.5, None, True), "dai_roar": (DAI_ROAR_KEYS, 1.4, DAI_ROAR_TREMBLE, False)}
    return {f"animation.truepiece.player.{k}": build(keys, ln, tr, loop=lp, solid=True) for k, (keys, ln, tr, lp) in sets.items()}


GIANT = 3.0
GIANT_HEAD = 0.85
GIANT_ARM = 17
GIANT_LEG = 8
GIANT_REACH = (-16, -9)
GIANT_RISE = 1.5
GIANT_BLEND = "(v.is_first_person || (v.is_paperdoll ?? 0.0)) ? 0.0 : 1.0"
SLOW = f"math.cos(q.modified_distance_moved * {38.17 / GIANT:.3f}) * q.modified_move_speed / v.gliding_speed_value * 57.3"


def giant_bones(k):
    def f(x):
        return x if k == "1" else f"({x}) * {k}"
    s, h = f"1 + {GIANT - 1:g} * {k}", f"1 - {1 - GIANT_HEAD:g} * {k}"
    return {"root": {"scale": [s, s, s]}, "head": {"scale": [h, h, h]},
            "rightArm": {"rotation": [f(f"{GIANT_REACH[0]} + v.tcos0 - 0.5 * {SLOW}"), 0, f(str(GIANT_ARM))]},
            "leftArm": {"rotation": [f(f"{GIANT_REACH[1]} + 0.5 * {SLOW} - v.tcos0"), 0, f(str(-GIANT_ARM))]},
            "rightLeg": {"rotation": [f(f"1.4 * {SLOW} - 1.4 * v.tcos0"), 0, f(str(GIANT_LEG))]},
            "leftLeg": {"rotation": [f(f"1.4 * v.tcos0 - 1.4 * {SLOW}"), 0, f(str(-GIANT_LEG))]}}


GIANT_TEMPO = 1.5
GIANT_BASE = {"rightArm": (GIANT_REACH[0], GIANT_ARM), "leftArm": (GIANT_REACH[1], -GIANT_ARM), "rightLeg": (0, GIANT_LEG),
              "leftLeg": (0, -GIANT_LEG)}
GREAT_SEAL_KEYS = [(0.0, "lin", {}), (0.1, "io", {**CROUCH, "rightArm": (20, 0, -8), "leftArm": (20, 0, 8)}),
                   (0.22, "out", RISE), (0.27, "lin", RISE), (0.34, "in", SLAM), (0.6, "lin", SLAM), (0.9, "io", {})]


def giant_pose(pose):
    out = dict(pose)
    for bone, (bx, bz) in GIANT_BASE.items():
        if bone in out:
            x, y, z = out[bone]
            out[bone] = (x - bx, y, z - bz)
    if "drop" in out:
        out["drop"] = out["drop"] * GIANT
    return out


def giant_keys(keys, tempo=GIANT_TEMPO):
    return [(round(t * tempo, 3), ease, giant_pose(p)) for t, ease, p in keys]


def giant_animations():
    k = f"(1 - math.pow(1 - math.min(q.anim_time / {GIANT_RISE}, 1), 3))"
    poses = {"great_pray": (giant_keys(GOLDEN_KEYS, 1.0), 1.65, GOLDEN_TREMBLE),
             "great_palm": (giant_keys(DAI_PALM_KEYS), round(0.7 * GIANT_TEMPO, 3), None),
             "great_clap": (giant_keys(DAI_CLAP_KEYS), round(0.8 * GIANT_TEMPO, 3), None),
             "great_seal": (giant_keys(GREAT_SEAL_KEYS), round(0.9 * GIANT_TEMPO, 3), None)}
    out = {f"animation.truepiece.player.{name}": build(keys, ln, tr, blend=GIANT_BLEND) for name, (keys, ln, tr) in poses.items()}
    out["animation.truepiece.player.great_rise"] = {"loop": "hold_on_last_frame", "animation_length": GIANT_RISE,
                                                    "blend_weight": GIANT_BLEND, "bones": giant_bones(k)}
    out["animation.truepiece.player.great"] = {"loop": True, "animation_length": 2.0, "blend_weight": GIANT_BLEND,
                                               "bones": giant_bones("1")}
    return out


MON = GIANT
MON_HEAD = 0.85
MON_HUNCH = 12
MON_NECK = (-1.4, -2.2)
MON_OUT = 4.4
MON_ARM = 9
MON_REACH = -24
MON_LEG = 6
MON_RISE = 1.5
MON_BASE = {"waist": (MON_HUNCH, 0, 0), "head": (-MON_HUNCH, 0, 0), "rightArm": (MON_REACH, 0, MON_ARM),
            "leftArm": (MON_REACH, 0, -MON_ARM), "rightLeg": (0, 0, MON_LEG), "leftLeg": (0, 0, -MON_LEG)}
M_CURL = {"waist": (30, 0, 0), "head": (-14, 0, 0), "rightArm": (-58, -28, -4), "leftArm": (-58, 28, 4),
          "rightLeg": (-12, 0, 8), "leftLeg": (-12, 0, -8), "drop": -0.6}
M_BELLOW = {"waist": (-6, 0, 0), "head": (-34, 0, 0), "rightArm": (-38, 0, 128), "leftArm": (-38, 0, -128),
            "rightLeg": (0, 0, 12), "leftLeg": (0, 0, -12), "drop": 0.0}
MON_BURST_KEYS = [(0.0, "lin", {}), (0.35, "io", M_CURL), (0.55, "out", M_BELLOW), (1.25, "lin", M_BELLOW), (1.6, "io", {})]
MON_BURST_TREMBLE = (0.55, 1.25, 6.0, 2.0)
M_UP = {"waist": (-8, 0, 0), "head": (-18, 0, 0), "rightArm": (-172, 0, -6), "leftArm": (-172, 0, 6), "drop": 0.2}
M_SLAM = {"waist": (30, 0, 0), "head": (-26, 0, 0), "rightArm": (-52, 0, -2), "leftArm": (-52, 0, 2), "rightLeg": (-10, 0, 8),
          "leftLeg": (-10, 0, -8), "drop": -0.8}
MON_SMASH_KEYS = [(0.0, "lin", {}), (0.28, "io", M_UP), (0.34, "lin", M_UP), (0.45, "in", M_SLAM), (0.72, "lin", M_SLAM),
                  (1.0, "io", {})]
M_INHALE = {"waist": (22, 0, 0), "head": (2, 0, 0), "rightArm": (14, 0, 14), "leftArm": (14, 0, -14), "drop": -0.4}
M_ROAR = {"waist": (-4, 0, 0), "head": (-30, 0, 0), "rightArm": (-44, 0, 124), "leftArm": (-44, 0, -124), "rightLeg": (0, 0, 11),
          "leftLeg": (0, 0, -11), "drop": 0.0}
MON_ROAR_KEYS = [(0.0, "lin", {}), (0.18, "io", M_INHALE), (0.3, "out", M_ROAR), (1.2, "lin", M_ROAR), (1.5, "io", {})]
MON_ROAR_TREMBLE = (0.3, 1.2, 7.0, 2.2)
R_COCK = {"body": (0, -32, 0), "waist": (16, 0, 0), "rightArm": (-44, 0, 82), "leftArm": (-30, 0, -16)}
R_SWAT = {"body": (0, 32, 0), "waist": (20, 0, 0), "rightArm": (-86, 0, -14), "leftArm": (-16, 0, -22)}


def swapped(pose):
    out = dict(pose)
    out["rightArm"], out["leftArm"] = ((x, -y, -z) for x, y, z in (pose["leftArm"], pose["rightArm"]))
    x, y, z = pose["body"]
    out["body"] = (x, -y, -z)
    return out


def rampage_keys():
    keys = [(0.0, "lin", {}), (0.12, "out", R_COCK)]
    for i in range(3):
        keys += [(i + 0.25, "in", R_SWAT), (i + 0.5, "io", swapped(R_COCK)), (i + 0.75, "in", swapped(R_SWAT))]
        if i < 2:
            keys.append((i + 1.0, "io", R_COCK))
    return keys + [(3.05, "io", {})]


def monster_pose(pose):
    out = dict(pose)
    for bone, base in MON_BASE.items():
        if bone in out:
            out[bone] = tuple(v - b for v, b in zip(out[bone], base))
    if "drop" in out:
        out["drop"] = out["drop"] * MON
    return out


def monster_stance(k):
    def f(x):
        return x if k == "1" else f"({x}) * {k}"
    s, h = f"1 + {MON - 1:g} * {k}", f"1 - {1 - MON_HEAD:g} * {k}"
    return {"root": {"scale": [s, s, s]}, "waist": {"rotation": [f(str(MON_HUNCH)), 0, 0]},
            "head": {"scale": [h, h, h], "rotation": [f(str(-MON_HUNCH)), 0, 0],
                     "position": [0, f(str(MON_NECK[0])), f(str(MON_NECK[1]))]},
            "rightArm": {"rotation": [f(f"{MON_REACH} + v.tcos0 - 0.5 * {SLOW}"), 0, f(str(MON_ARM))],
                         "position": [f(str(-MON_OUT)), 0, 0]},
            "leftArm": {"rotation": [f(f"{MON_REACH} + 0.5 * {SLOW} - v.tcos0"), 0, f(str(-MON_ARM))],
                        "position": [f(str(MON_OUT)), 0, 0]},
            "rightLeg": {"rotation": [f(f"1.4 * {SLOW} - 1.4 * v.tcos0"), 0, f(str(MON_LEG))]},
            "leftLeg": {"rotation": [f(f"1.4 * v.tcos0 - 1.4 * {SLOW}"), 0, f(str(-MON_LEG))]}}


BRUTE = {"root": (1.2, 1.34, 1.2), "lift": 8.95, "head": 0.62, "neck": (1.6, -1.4), "arm": (0.92, 1.08, 0.92), "leg": (0.86, 1.5, 0.86),
         "out": (2.6, 1.7), "tilt": (13, 7), "rise": 1.1}
HEAVY = "math.cos(q.modified_distance_moved * 21) * q.modified_move_speed / v.gliding_speed_value * 57.3"


def brute_bones(k):
    f = lambda x: x if k == "1" else f"({x}) * {k}"
    size = lambda v: [f"1 + {x - 1:.2f} * {k}" if k != "1" else x for x in v]
    b = BRUTE
    out = {"root": {"scale": size(b["root"]), "position": [0, f(f"{b['lift']} - {b['lift'] + 4:.2f} * q.is_riding"), 0]},
           "head": {"scale": size((b["head"],) * 3), "position": [0, f(str(b["neck"][0])), f(str(b["neck"][1]))]}}
    for side, arm, leg in ((-1, "rightArm", "rightLeg"), (1, "leftArm", "leftLeg")):
        sign = "-" if side > 0 else ""
        out_x = "-" if side < 0 else ""
        turn = "+" if side < 0 else "-"
        out[arm] = {"scale": size(b["arm"]), "position": [f(f"{out_x}{b['out'][0]}"), 0, 0],
                    "rotation": [f(f"0 {turn} (v.tcos0 - 0.8 * {HEAVY})"), 0, f(f"{sign}{b['tilt'][0]}")]}
        out[leg] = {"scale": size(b["leg"]), "position": [f(f"{out_x}{b['out'][1]}"), 0, 0],
                    "rotation": [f(f"0 {turn} (1.1 * {HEAVY} - 1.4 * v.tcos0)"), 0, f(f"{sign}{b['tilt'][1]}")]}
    return out


def brute_animations():
    k = f"(1 - math.pow(1 - math.min(q.anim_time / {BRUTE['rise']}, 1), 3))"
    return {"animation.truepiece.player.hybrid_rise": {"loop": "hold_on_last_frame", "animation_length": BRUTE["rise"],
                                                       "blend_weight": GIANT_BLEND, "bones": brute_bones(k)},
            "animation.truepiece.player.hybrid": {"loop": True, "animation_length": 2.0, "blend_weight": GIANT_BLEND,
                                                  "bones": brute_bones("1")}}


def monster_animations():
    k = f"(1 - math.pow(1 - math.min(q.anim_time / {MON_RISE}, 1), 3))"
    poses = {"monster_burst": (MON_BURST_KEYS, 1.6, MON_BURST_TREMBLE), "monster_smash": (MON_SMASH_KEYS, 1.0, None),
             "monster_roar": (MON_ROAR_KEYS, 1.5, MON_ROAR_TREMBLE), "monster_rampage": (rampage_keys(), 3.05, None)}
    out = {f"animation.truepiece.player.{name}": build([(t, e, monster_pose(p)) for t, e, p in keys], ln, tr, blend=GIANT_BLEND)
           for name, (keys, ln, tr) in poses.items()}
    out["animation.truepiece.player.monster_rise"] = {"loop": "hold_on_last_frame", "animation_length": MON_RISE,
                                                      "blend_weight": GIANT_BLEND, "bones": monster_stance(k)}
    out["animation.truepiece.player.monster"] = {"loop": True, "animation_length": 2.0, "blend_weight": GIANT_BLEND,
                                                 "bones": monster_stance("1")}
    return out


FP_EYE = 1.62 / SCALE * 16
FP_REST = {"rightArm": (FP_ARM, (13.5, -10.0, 12.0)), "leftArm": ((0, 0, 0), (0, 0, 0))}


def _norm(v):
    n = math.sqrt(sum(x * x for x in v))
    return tuple(x / n for x in v)


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def euler_of(m):
    ay = math.asin(max(-1.0, min(1.0, -m[2][0])))
    ax = math.atan2(m[2][1], m[2][2])
    az = math.atan2(m[1][0], m[0][0])
    return (-math.degrees(ax), math.degrees(ay), -math.degrees(az))


def fp_pose(arm, at, to, up=(0, 1, 0)):
    g = lambda v: (v[0], FP_EYE + v[1], v[2])
    p, t = g(at), g(to)
    d = _norm(tuple(t[i] - p[i] for i in range(3)))
    k = sum(up[i] * d[i] for i in range(3))
    f = _norm(tuple(up[i] - k * d[i] for i in range(3)))
    x = _cross(d, f)
    m = tuple(tuple((x, (-d[0], -d[1], -d[2]), (-f[0], -f[1], -f[2]))[j][i] for j in range(3)) for i in range(3))
    e = euler_of(m)
    piv = PIVOT[arm]
    pos = tuple(p[i] - piv[i] for i in range(3))
    br, bp = FP_REST[arm]
    return tuple(e[i] - br[i] for i in range(3)), tuple(pos[i] - bp[i] for i in range(3))


def unwrap(a, b):
    return tuple(b[i] + 360 * round((a[i] - b[i]) / 360) for i in range(3))


def fp_build(keys, length):
    arms = {"ra": "rightArm", "la": "leftArm"}
    poses = []
    for t, ease, pose in keys:
        poses.append((t, ease, {k: (fp_pose(arms[k], *pose[k]) if k in pose else ((0, 0, 0), (0, 0, 0))) for k in arms}))
    for i in range(1, len(poses)):
        for k in arms:
            (r0, _), (r1, p1) = poses[i - 1][2][k], poses[i][2][k]
            poses[i][2][k] = (unwrap(r0, r1), p1)
    frames = sorted({round(i / FPS, 3) for i in range(int(round(length * FPS)) + 1)} | {round(t, 3) for t, _, _ in keys})
    bones = {}
    for k, arm in arms.items():
        if not any(k in pose for _, _, pose in keys):
            continue
        rot, pos = {}, {}
        for t in frames:
            for (t0, _, a), (t1, ease, b) in zip(poses, poses[1:]):
                if t0 <= t <= t1:
                    u = EASE[ease]((t - t0) / (t1 - t0)) if t1 > t0 else 1.0
                    break
            else:
                a, b, u = poses[-1][2], poses[-1][2], 1.0
            r = [a[k][0][i] + (b[k][0][i] - a[k][0][i]) * u for i in range(3)]
            q = [a[k][1][i] + (b[k][1][i] - a[k][1][i]) * u for i in range(3)]
            rot[str(t)] = [round(v, 2) for v in r]
            pos[str(t)] = [round(v, 3) for v in q]
        bones[arm] = {"rotation": rot, "position": pos}
    return {"animation_length": length, "blend_weight": FIRST, "bones": bones}


PB_WIND = {"body": (0, 26, 0), "head": (-4, -26, 0), "rightArm": (-58, 0, 34), "leftArm": (-24, 0, -14)}
PB_SHOT = {"body": (0, -18, 0), "head": (-6, 18, 0), "waist": (4, 0, 0), "rightArm": AIM, "leftArm": (28, 0, -10)}
PIKA_BEAM_KEYS = [(0.0, "lin", {}), (0.15, "io", PB_WIND), (0.25, "out", PB_SHOT), (0.6, "lin", PB_SHOT), (0.85, "io", {})]
LK_COIL = {"waist": (16, 0, 0), "head": (-12, 0, 0), "rightArm": (30, 0, -10), "leftArm": (30, 0, 10), "rightLeg": (-34, 0, 0),
           "leftLeg": (8, 0, 0), "drop": -0.5}
LK_KICK = {"waist": (-16, 0, 0), "head": (8, 0, 0), "rightArm": (34, 0, -24), "leftArm": (-26, 0, 32), "rightLeg": (-104, 0, 4),
           "leftLeg": (18, 0, 0), "drop": 0.5}
PIKA_KICK_KEYS = [(0.0, "lin", {}), (0.12, "io", LK_COIL), (0.22, "out", LK_KICK), (0.45, "lin", LK_KICK), (0.7, "io", {})]
MIRROR = {"rightArm": (-84, -26, 0), "leftArm": (-84, 26, 0), "body": (6, 0, 0), "head": (4, 0, 0), "drop": -0.3}
PIKA_MIRROR_KEYS = [(0.0, "lin", {}), (0.15, "io", MIRROR), (0.3, "lin", MIRROR), (0.55, "io", {})]
JW_CROSS = {"rightArm": (-96, -38, 0), "leftArm": (-96, 38, 0), "body": (-4, 0, 0), "head": (-6, 0, 0), "drop": -0.3}
JW_FIRE = {"rightArm": Aim((-0.45, 1.3, -6.0)), "leftArm": Aim((0.45, 1.3, -6.0)), "waist": (6, 0, 0), "head": (-4, 0, 0),
           "rightLeg": (-14, 0, 0), "leftLeg": (12, 0, 0)}
PIKA_JEWELS_KEYS = [(0.0, "lin", {}), (0.2, "io", JW_CROSS), (0.35, "out", JW_FIRE), (2.2, "lin", JW_FIRE), (2.45, "io", {})]
PIKA_JEWELS_TREMBLE = (0.35, 2.2, 9.0, 1.4)
FL_GATHER = {"rightArm": (-168, 0, -20), "leftArm": (-168, 0, 20), "head": (-16, 0, 0), "body": (-4, 0, 0)}
FL_BURST = {"rightArm": (-28, 0, 112), "leftArm": (-28, 0, -112), "head": (-24, 0, 0), "waist": (-8, 0, 0), "rightLeg": (0, 0, 10),
            "leftLeg": (0, 0, -10), "drop": 0.2}
PIKA_FLASH_KEYS = [(0.0, "lin", {}), (0.18, "io", FL_GATHER), (0.3, "out", FL_BURST), (0.6, "lin", FL_BURST), (0.85, "io", {})]
GLOW_COIL = {"waist": (20, 0, 0), "head": (10, 0, 0), "rightArm": (-40, -30, 0), "leftArm": (-40, 30, 0), "drop": -0.6}
GLOW_OPEN = {"waist": (-8, 0, 0), "head": (-22, 0, 0), "rightArm": (-16, 0, 84), "leftArm": (-16, 0, -84), "rightLeg": (0, 0, 8),
             "leftLeg": (0, 0, -8)}
PIKA_GLOW_KEYS = [(0.0, "lin", {}), (0.3, "io", GLOW_COIL), (0.5, "out", GLOW_OPEN), (1.0, "lin", GLOW_OPEN), (1.3, "io", {})]
PIKA_GLOW_TREMBLE = (0.5, 1.0, 6.0, 1.6)
SW_UP = {"body": (0, -28, 0), "head": (-4, 28, 0), "rightArm": (-158, 0, 34), "leftArm": (-20, 0, -14)}
SW_CUT1 = {"body": (0, 34, 0), "head": (-4, -34, 0), "waist": (10, 0, 0), "rightArm": (-46, 0, -38), "leftArm": (24, 0, -20),
           "rightLeg": (-12, 0, 0), "leftLeg": (10, 0, 0)}
SW_LOW = {"body": (0, 30, 0), "head": (-4, -30, 0), "waist": (12, 0, 0), "rightArm": (-28, 0, -44), "leftArm": (20, 0, -18)}
SW_CUT2 = {"body": (0, -32, 0), "head": (-6, 32, 0), "waist": (2, 0, 0), "rightArm": (-128, 0, 62), "leftArm": (18, 0, -16),
           "rightLeg": (10, 0, 0), "leftLeg": (-12, 0, 0)}
SW_OVER = {"body": (-8, 0, 0), "head": (-14, 0, 0), "waist": (-6, 0, 0), "rightArm": (-176, 0, -4), "leftArm": (-176, 0, 4),
           "drop": 0.2}
SW_CHOP = {"head": (-12, 0, 0), "waist": (24, 0, 0), "rightArm": (-58, 0, -4), "leftArm": (-58, 0, 4), "rightLeg": (-16, 0, 0),
           "leftLeg": (14, 0, 0), "drop": -0.5}
LIGHT_SWORD_KEYS = [(0.0, "lin", {}), (0.12, "io", SW_UP), (0.2, "out", SW_CUT1), (0.4, "lin", SW_LOW), (0.55, "out", SW_CUT2),
                    (0.75, "io", SW_OVER), (0.95, "in", SW_CHOP), (1.2, "lin", SW_CHOP), (1.5, "io", {})]
AM_HOLD = {"rightArm": (-170, 0, -18), "leftArm": (-170, 0, 18), "head": (-28, 0, 0), "body": (-8, 0, 0), "waist": (-4, 0, 0)}
AM_THROW = {"rightArm": (-64, 0, -10), "leftArm": (-64, 0, 10), "head": (-10, 0, 0), "waist": (20, 0, 0), "rightLeg": (-16, 0, 0),
            "leftLeg": (14, 0, 0), "drop": -0.3}
LIGHT_SUN_KEYS = [(0.0, "lin", {}), (0.3, "io", AM_HOLD), (1.0, "lin", AM_HOLD), (1.15, "in", AM_THROW), (1.4, "lin", AM_THROW),
                 (1.7, "io", {})]
LIGHT_SUN_TREMBLE = (0.3, 1.0, 7.0, 1.2)
LAND = {"waist": (24, 0, 0), "head": (-12, 0, 0), "rightArm": (-26, 0, 38), "leftArm": (-26, 0, -38), "rightLeg": (-34, 0, 6),
        "leftLeg": (-8, 0, -6), "drop": -1.5}
PIKA_LAND_KEYS = [(0.0, "lin", {"drop": 0.4}), (0.07, "out", LAND), (0.3, "lin", LAND), (0.65, "io", {})]


def left(p):
    at, to, *up = p
    up = up[0] if up else (0, 1, 0)
    return ((-at[0], at[1], at[2]), (-to[0], to[1], to[2]), (-up[0], up[1], up[2]))


R_AIM = ((6, -8, 2), (0, 2, 60))
R_KICK = ((6, -8, 0), (0, 5, 60))
R_DRAW = ((13, -13, 5), (13, -6, 17))
R_GUARD = ((9, -8, 3), (3, 0, 16))
R_WHIP = ((14, -14, 2), (18, -34, 0))
R_JOIN = ((7, -10, 3), (-1.5, -1, 16))
R_SHIELD = ((7, -7, 2), (-6, 5, 11))
R_OUT = ((12, -6, 3), (26, -2, 8))
R_WIDE = ((11, -5, 6), (14, 12, 16))
R_HIGH = ((10, -2, 10), (5, 16, 20))
R_LOW = ((8, -10, 3), (1, -5, 15))
R_PUSH = ((6, -8, 1), (1.5, 2, 60))
R_PULL = ((7, -9, -1), (2.5, 0, 60))
R_SW_UP = ((12, -4, 6), (14, 10, 16), (-1, 0.6, -0.2))
R_SW_CUT1 = ((6, -7, 4), (-4, 0, 22), (-1, 0.1, 0))
R_SW_LOW = ((5, -10, 5), (-10, -9, 16), (-0.7, -0.3, 0.6))
R_SW_CUT2 = ((4, -8, 4), (-2, -2, 22), (1, 0.15, 0))
R_SW_OVER = ((8, -2, 4), (5, 14, 12), (0, 0.3, 1))
R_SW_CHOP = ((6, -7, 3), (1, -2, 30), (0, -1, 0.2))

PIKA_FP = {
    "pika_beam": ([(0.0, "lin", {}), (0.15, "io", {"ra": R_DRAW}), (0.25, "out", {"ra": R_AIM}), (0.29, "out", {"ra": R_KICK}),
                   (0.4, "io", {"ra": R_AIM}), (0.6, "lin", {"ra": R_AIM}), (0.85, "io", {})], 0.85),
    "pika_kick": ([(0.0, "lin", {}), (0.1, "io", {"ra": R_GUARD, "la": left(R_GUARD)}),
                   (0.15, "lin", {"ra": R_GUARD, "la": left(R_GUARD)}), (0.22, "out", {"ra": R_WHIP, "la": left(R_WHIP)}), (0.45, "lin", {"ra": R_WHIP, "la": left(R_WHIP)}),
                   (0.7, "io", {})], 0.7),
    "pika_mirror": ([(0.0, "lin", {}), (0.15, "io", {"ra": R_JOIN, "la": left(R_JOIN)}),
                     (0.3, "lin", {"ra": R_JOIN, "la": left(R_JOIN)}), (0.55, "io", {})], 0.55),
    "pika_land": ([(0.0, "lin", {}), (0.07, "out", {"ra": R_LOW, "la": left(R_LOW)}), (0.3, "lin", {"ra": R_LOW, "la": left(R_LOW)}),
                   (0.65, "io", {})], 0.65),
    "pika_flash": ([(0.0, "lin", {}), (0.18, "io", {"ra": R_SHIELD, "la": left(R_SHIELD)}),
                    (0.3, "out", {"ra": R_OUT, "la": left(R_OUT)}), (0.6, "lin", {"ra": R_OUT, "la": left(R_OUT)}),
                    (0.85, "io", {})], 0.85),
    "pika_glow": ([(0.0, "lin", {}), (0.3, "io", {"ra": R_LOW, "la": left(R_LOW)}), (0.5, "out", {"ra": R_WIDE, "la": left(R_WIDE)}),
                   (1.0, "lin", {"ra": R_WIDE, "la": left(R_WIDE)}), (1.3, "io", {})], 1.3),
    "light_sword": ([(0.0, "lin", {}), (0.12, "io", {"ra": R_SW_UP}), (0.2, "out", {"ra": R_SW_CUT1}), (0.4, "lin", {"ra": R_SW_LOW}),
                     (0.55, "out", {"ra": R_SW_CUT2}), (0.75, "io", {"ra": R_SW_OVER}), (0.95, "in", {"ra": R_SW_CHOP}),
                     (1.2, "lin", {"ra": R_SW_CHOP}), (1.5, "io", {})], 1.5),
    "light_sun": ([(0.0, "lin", {}), (0.3, "io", {"ra": R_HIGH, "la": left(R_HIGH)}), (1.0, "lin", {"ra": R_HIGH, "la": left(R_HIGH)}),
                   (1.15, "in", {"ra": R_PUSH, "la": left(R_PUSH)}), (1.4, "lin", {"ra": R_PUSH, "la": left(R_PUSH)}),
                   (1.7, "io", {})], 1.7),
}


def jewels_fp():
    keys = [(0.0, "lin", {}), (0.2, "io", {"ra": R_SHIELD, "la": left(R_SHIELD)}), (0.35, "out", {"ra": R_PUSH, "la": left(R_PUSH)})]
    t, k = 0.35, 0
    while t + 0.08 < 2.2:
        t += 0.08
        a, b = (R_PUSH, R_PULL) if k % 2 else (R_PULL, R_PUSH)
        keys.append((round(t, 3), "io", {"ra": a, "la": left(b)}))
        k += 1
    keys += [(2.2, "io", {"ra": R_PUSH, "la": left(R_PUSH)}), (2.45, "io", {})]
    return keys, 2.45


def pika_animations():
    sets = {"pika_beam": (PIKA_BEAM_KEYS, 0.85, None, ()), "pika_kick": (PIKA_KICK_KEYS, 0.7, None, ()),
            "pika_mirror": (PIKA_MIRROR_KEYS, 0.55, None, ()), "pika_land": (PIKA_LAND_KEYS, 0.65, None, ()),
            "pika_jewels": (PIKA_JEWELS_KEYS, 2.45, PIKA_JEWELS_TREMBLE, ()),
            "pika_flash": (PIKA_FLASH_KEYS, 0.85, None, ()), "pika_glow": (PIKA_GLOW_KEYS, 1.3, PIKA_GLOW_TREMBLE, ()),
            "light_sword": (LIGHT_SWORD_KEYS, 1.5, None, ()), "light_sun": (LIGHT_SUN_KEYS, 1.7, LIGHT_SUN_TREMBLE, ())}
    out = {f"animation.truepiece.player.{k}": build(keys, ln, tr, solid=True, mods=mods)
           for k, (keys, ln, tr, mods) in sets.items()}
    for k, (keys, ln) in list(PIKA_FP.items()) + [("pika_jewels", jewels_fp())]:
        out[f"animation.truepiece.player.{k}.fp"] = fp_build(keys, ln)
    return out


DRAGON_EYE = 1.62 / SCALE * 16
DRAGON_RISE = 1.5
DRAGON_FROM = 0.15


def dragon_bones(s):
    still = ["-this", "-this", "-this"]
    root = {"rotation": ["-this", 0, 0], "position": still}
    if s != "1":
        root["scale"] = [s, s, s]
        root["position"] = ["-this", f"-this + {DRAGON_EYE:.3f} * (1 - {s})", "-this"]
    gone = {"scale": 0}
    return {"root": root, "body": {"rotation": still, "position": still}, "head": {"position": still},
            **{limb: gone for limb in ("rightArm", "leftArm", "rightLeg", "leftLeg")}}


def dragon_animations():
    k = f"(1 - math.pow(1 - math.min(q.anim_time / {DRAGON_RISE}, 1), 3))"
    s = f"({DRAGON_FROM} + {1 - DRAGON_FROM:.2f} * {k})"
    return {"animation.truepiece.player.dragon_rise": {"loop": "hold_on_last_frame", "animation_length": DRAGON_RISE,
                                                       "blend_weight": GIANT_BLEND, "bones": dragon_bones(s)},
            "animation.truepiece.player.dragon": {"loop": True, "animation_length": 2.0, "blend_weight": GIANT_BLEND,
                                                  "bones": dragon_bones("1")}}


BO_INHALE = {"waist": (-10, 0, 0), "head": (-14, 0, 0), "rightArm": (-30, 0, 52), "leftArm": (-30, 0, -52), "drop": 0.2}
BO_BREATH = {"waist": (16, 0, 0), "head": (-16, 0, 0), "rightArm": (38, 0, 34), "leftArm": (38, 0, -34),
             "rightLeg": (-16, 0, 6), "leftLeg": (14, 0, -6), "drop": -0.7}
BOLO_KEYS = [(0.0, "lin", {}), (0.08, "io", BO_INHALE), (0.18, "out", BO_BREATH), (1.25, "lin", BO_BREATH), (1.5, "io", {})]
BOLO_TREMBLE = (0.18, 1.25, 8.0, 1.6)
KF_WIND = {"body": (0, 34, 0), "head": (-4, -34, 0), "rightArm": (-150, 0, 58), "leftArm": (-30, 0, -20)}
KF_CUT = {"body": (0, -30, 0), "head": (-4, 30, 0), "waist": (10, 0, 0), "rightArm": (-58, 0, -48), "leftArm": (22, 0, -26),
          "rightLeg": (-12, 0, 0), "leftLeg": (10, 0, 0)}
KAIFU_KEYS = [(0.0, "lin", {}), (0.06, "io", KF_WIND), (0.16, "out", KF_CUT), (0.42, "lin", KF_CUT), (0.68, "io", {})]
CL_CROUCH = {"waist": (20, 0, 0), "head": (-8, 0, 0), "rightArm": (24, 0, -10), "leftArm": (24, 0, 10), "rightLeg": (-24, 0, 0),
             "leftLeg": (-24, 0, 0), "drop": -1.2}
CL_SPRING = {"waist": (-6, 0, 0), "head": (-14, 0, 0), "rightArm": (30, 0, 36), "leftArm": (30, 0, -36), "rightLeg": (-46, 0, 4),
             "leftLeg": (-10, 0, -4), "drop": 0.3}
CL_FLOAT = {"waist": (4, 0, 0), "head": (-8, 0, 0), "rightArm": (-16, 0, 64), "leftArm": (-16, 0, -64), "rightLeg": (-24, 0, 6),
            "leftLeg": (8, 0, -6)}
CLOUDS_KEYS = [(0.0, "lin", {}), (0.06, "io", CL_CROUCH), (0.16, "out", CL_SPRING), (0.45, "io", CL_FLOAT),
               (0.9, "lin", CL_FLOAT), (1.2, "io", {})]
BG_RAISE = {"waist": (-8, 0, 0), "head": (-10, 0, 0), "rightArm": (-172, 0, -14), "leftArm": (-172, 0, 14)}
BG_DASH = {"waist": (20, 0, 0), "head": (-22, 0, 0), "rightArm": (-196, 0, -12), "leftArm": (-196, 0, 12),
           "rightLeg": (-30, 0, 0), "leftLeg": (24, 0, 0)}
BG_SMASH = {"waist": (34, 0, 0), "head": (-28, 0, 0), "rightArm": (-48, 0, -6), "leftArm": (-48, 0, 6), "rightLeg": (-22, 0, 6),
            "leftLeg": (16, 0, -6), "drop": -0.8}
BAGUA_KEYS = [(0.0, "lin", {}), (0.1, "io", BG_RAISE), (0.3, "io", BG_DASH), (0.42, "in", BG_SMASH), (0.75, "lin", BG_SMASH),
              (1.05, "io", {})]
TS_UP = {"body": (0, 20, 0), "head": (-6, -20, 0), "rightArm": (-176, 0, 20), "leftArm": (-20, 0, -18)}
TS_TURN = {"body": (0, 8, 0), "head": (-6, -8, 0), "rightArm": (-150, -30, 54), "leftArm": (-20, 0, -18)}
TS_POINT = {"body": (0, -20, 0), "head": (-6, 20, 0), "waist": (6, 0, 0), "rightArm": AIM, "leftArm": (28, 0, -14),
            "rightLeg": (-10, 0, 0), "leftLeg": (10, 0, 0)}
TATSUMAKI_KEYS = [(0.0, "lin", {}), (0.12, "io", TS_UP), (0.24, "io", TS_TURN), (0.36, "out", TS_POINT),
                  (0.9, "lin", TS_POINT), (1.2, "io", {})]
RG_CROUCH = {"waist": (24, 0, 0), "head": (-10, 0, 0), "rightArm": (30, 0, -12), "leftArm": (30, 0, 12),
             "rightLeg": (-26, 0, 0), "leftLeg": (-26, 0, 0), "drop": -1.4}
RG_UP = {"waist": (-10, 0, 0), "head": (-22, 0, 0), "rightArm": (-186, 0, -10), "leftArm": (-186, 0, 10),
         "rightLeg": (-40, 0, 6), "leftLeg": (-14, 0, -6)}
RG_SLAM = {"waist": (36, 0, 0), "head": (-30, 0, 0), "rightArm": (-40, 0, -14), "leftArm": (-40, 0, 14),
           "rightLeg": (-30, 0, 10), "leftLeg": (-6, 0, -10), "drop": -2.0}
RAGNA_RISE_KEYS = [(0.0, "lin", {}), (0.08, "io", RG_CROUCH), (0.2, "out", RG_UP), (0.6, "lin", RG_UP)]
RAGNA_SLAM_KEYS = [(0.0, "lin", RG_UP), (0.07, "in", RG_SLAM), (0.45, "lin", RG_SLAM), (0.8, "io", {})]
KM_CROSS = {"waist": (-4, 0, 0), "head": (-8, 0, 0), "rightArm": (-148, -34, 0), "leftArm": (-148, 34, 0)}
KM_CUT = {"waist": (14, 0, 0), "head": (-14, 0, 0), "rightArm": (-40, 0, 76), "leftArm": (-40, 0, -76),
          "rightLeg": (-12, 0, 6), "leftLeg": (10, 0, -6), "drop": -0.6}
KAMAITACHI_KEYS = [(0.0, "lin", {}), (0.07, "io", KM_CROSS), (0.17, "out", KM_CUT), (0.45, "lin", KM_CUT), (0.72, "io", {})]
DT_LEAN = {"waist": (12, 0, 0), "head": (-10, 0, 0), "rightArm": (-24, 0, 72), "leftArm": (-24, 0, -72),
           "rightLeg": (-10, 0, 4), "leftLeg": (6, 0, -4), "drop": -0.6}
SPIN_END = 0.45
TAIL_KEYS = [(0.0, "lin", {}), (0.06, "io", DT_LEAN), (SPIN_END, "io", {**DT_LEAN, "root": (0, 360, 0)}),
             (0.5, "lin", {**DT_LEAN, "root": (0, 360, 0)}), (0.75, "io", {"root": (0, 360, 0)})]
DRAGON_AXIS = 28
DRAGON_ROAR_KEYS = [(0.0, "lin", {}), (0.35, "io", {"turn": (7, 0, 0), "at": (0, -5, 12), "head": (12, 0, 0)}),
                    (0.6, "out", {"turn": (-9, 0, 0), "at": (0, 4, -12), "head": (-26, 0, 0)}),
                    (1.3, "lin", {"turn": (-9, 0, 0), "at": (0, 4, -10), "head": (-24, 0, 0)}), (1.6, "io", {})]
DRAGON_BREATH_KEYS = [(0.0, "lin", {}), (0.12, "out", {"turn": (4, 0, 0), "at": (0, 0, -10), "head": (3, 0, 0)}),
                      (2.0, "lin", {"turn": (4, 0, 0), "at": (0, 0, -7), "head": (3, 0, 0)}), (2.3, "io", {})]
DRAGON_RAKE_KEYS = [(0.0, "lin", {}), (0.08, "io", {"turn": (0, -26, 20), "at": (4, 2, 6), "head": (-6, -16, 14)}),
                    (0.2, "in", {"turn": (0, 34, -26), "at": (-4, -3, -12), "head": (8, 18, -16)}),
                    (0.45, "lin", {"turn": (0, 26, -18), "at": (-3, -2, -8), "head": (6, 12, -10)}), (0.7, "io", {})]
DRAGON_WHIRL_KEYS = [(0.0, "lin", {}), (0.12, "io", {"turn": (0, 0, -24), "at": (0, 0, 6)}), (0.85, "io", {"turn": (0, 0, 720), "at": (0, 0, -6)}),
                     (1.0, "io", {"turn": (0, 0, 720)})]


def wyrm(keys, length, tremble=None):
    turns, spots, heads = {}, {}, {}
    zero, spun = (0, 0, 0), False
    for i in range(int(round(length * FPS)) + 1):
        t = round(i / FPS, 3)
        k = next((n for n in range(1, len(keys)) if t <= keys[n][0] + 1e-6), len(keys) - 1)
        (t0, _, a), (t1, e, b) = keys[k - 1], keys[k]
        w = EASE[e](min(1.0, max(0.0, (t - t0) / (t1 - t0))))
        turn, at, head = ([u + (v - u) * w for u, v in zip(a.get(c, zero), b.get(c, zero))] for c in ("turn", "at", "head"))
        if tremble and tremble[0] <= t <= tremble[1]:
            shake = math.sin((t - tremble[0]) * tremble[2] * 2 * math.pi) * tremble[3]
            head[2] += shake
            at[0] += shake * 0.4
        m = rot_matrix(*turn)
        arm = DRAGON_AXIS - 12
        off = (-m[0][1] * arm, arm - m[1][1] * arm, -m[2][1] * arm)
        turns[str(t)] = [round(turn[0], 2), round(turn[1], 2), round(turn[2] % 360 if spun else turn[2], 2)]
        if not spun and abs(turn[2]) >= 360 and turn[2] == b.get("turn", zero)[2]:
            spun = True
            turns[str(t)] = {"pre": turns[str(t)], "post": [round(turn[0], 2), round(turn[1], 2), round(turn[2] % 360, 2)]}
        spots[str(t)] = [round(off[0] - at[0], 3), round(at[1] + off[1], 3), round(at[2] + off[2], 3)]
        heads[str(t)] = [round(v, 2) for v in head]
    bones = {"waist": {"rotation": turns, "position": spots}}
    if not flat(heads, 0):
        bones["head"] = {"rotation": heads}
    return {"animation_length": length, "blend_weight": GIANT_BLEND, "bones": bones}


GD_CURL = {"waist": (30, 0, 0), "head": (20, 0, 0), "rightArm": (-64, -42, 0), "leftArm": (-64, 42, 0),
           "rightLeg": (-34, 0, 4), "leftLeg": (-34, 0, -4), "drop": -2.4}
GUARD_KEYS = [(0.0, "lin", {}), (0.2, "out", GD_CURL), (0.4, "lin", GD_CURL)]
HN_CHARGE = {"waist": (36, 0, 0), "head": (24, 0, 0), "rightArm": (44, 0, -16), "leftArm": (44, 0, 16),
             "rightLeg": (-28, 0, 0), "leftLeg": (26, 0, 0), "drop": -1.0}
HORN_KEYS = [(0.0, "lin", {}), (0.08, "out", HN_CHARGE), (0.55, "lin", HN_CHARGE), (0.8, "io", {})]
SC_LOOK = {"head": (-6, 0, 0), "rightArm": (-132, -24, 0), "leftArm": (-10, 0, -24)}
SCOPE_KEYS = [(0.0, "lin", {}), (0.15, "out", SC_LOOK), (0.45, "io", {**SC_LOOK, "head": (-6, 14, 0)}),
              (0.75, "io", {**SC_LOOK, "head": (-6, -14, 0)}), (0.95, "io", SC_LOOK), (1.2, "io", {})]
RB_EAT = {"head": (-12, 0, 0), "rightArm": (-128, -34, 0), "leftArm": (-10, 0, -14)}
RB_GULP = {"head": (14, 0, 0), "waist": (10, 0, 0), "rightArm": (-20, 0, -8), "leftArm": (-20, 0, 8)}
RB_SURGE = {"head": (-26, 0, 0), "waist": (-8, 0, 0), "rightArm": (-30, 0, 64), "leftArm": (-30, 0, -64),
            "rightLeg": (0, 0, 8), "leftLeg": (0, 0, -8)}
RUMBLE_KEYS = [(0.0, "lin", {}), (0.15, "io", RB_EAT), (0.3, "lin", RB_EAT), (0.42, "io", RB_GULP), (0.6, "out", RB_SURGE),
               (1.1, "lin", RB_SURGE), (1.4, "io", {})]
RUMBLE_TREMBLE = (0.6, 1.1, 8.0, 2.0)
GG_WIND = {"body": (0, 32, 0), "head": (-4, -32, 0), "waist": (6, 0, 0), "rightArm": (36, 0, 18), "leftArm": (-50, -10, -6)}
GG_HIT = {"body": (0, -26, 0), "head": (-6, 26, 0), "waist": (12, 0, 0), "rightArm": AIM, "leftArm": (30, 0, -12),
          "rightLeg": (-16, 0, 0), "leftLeg": (14, 0, 0), "drop": -0.6}
GONG_KEYS = [(0.0, "lin", {}), (0.08, "io", GG_WIND), (0.15, "out", GG_HIT), (0.45, "lin", GG_HIT), (0.7, "io", {})]
RS_TURN = {"body": (0, -18, 0), "head": (-4, 18, 0), "waist": (8, 0, 0), "rightArm": (-40, 0, 10), "leftArm": (20, 0, -14)}
RS_LEFT = {"body": (0, 26, 0), "head": (-4, -26, 0), "waist": (10, 0, 0), "rightArm": (24, 0, 12), "leftArm": AIM,
           "rightLeg": (12, 0, 0), "leftLeg": (-14, 0, 0), "drop": -0.6}
RS_BLOOM = {"waist": (-6, 0, 0), "head": (-10, 0, 0), "rightArm": (-40, 0, 70), "leftArm": (-40, 0, -70)}
ROSEO_KEYS = [(0.0, "lin", {}), (0.07, "io", GG_WIND), (0.15, "out", GG_HIT), (0.45, "lin", GG_HIT), (0.6, "io", RS_TURN),
              (0.7, "out", RS_LEFT), (0.86, "lin", RS_LEFT), (0.95, "out", RS_BLOOM), (1.15, "lin", RS_BLOOM), (1.4, "io", {})]


def unspin(anim, cut):
    ch = anim["bones"]["root"]["rotation"]
    for k in list(ch):
        x, y, z = ch[k]
        if float(k) > cut + 1e-6:
            ch[k] = [x, round(y - 360, 2), z]
        elif abs(float(k) - cut) < 1e-6:
            ch[k] = {"pre": [x, y, z], "post": [x, round(y - 360, 2), z]}
    return anim


GIANT_IDLE = IDLE_BLEND.replace("(v.is_first_person", "(v.is_first_person || (v.is_paperdoll ?? 0.0)")
GIANT_SET = {"monster": (MON_BASE, MON), "great": ({bone: (x, 0, z) for bone, (x, z) in GIANT_BASE.items()}, GIANT)}


def scaled(kind, pose, base=False):
    if kind not in GIANT_SET:
        return pose
    stand, k = GIANT_SET[kind]
    out = dict(pose)
    for bone, b in stand.items() if base else ():
        if bone in out:
            out[bone] = tuple(v - w for v, w in zip(out[bone], b))
    if "drop" in out:
        out["drop"] = out["drop"] * k
    return out


def stance_animations():
    out = {}
    for kind, (keys, length) in FI.STANCES.items():
        out[f"{kind}_stance"] = build([(t, e, scaled(kind, p, True)) for t, e, p in keys], length, loop=True, blend=GIANT_IDLE if kind in GIANT_SET else IDLE_BLEND)
    for kind, set_ in FI.GESTURES.items():
        for name, g in set_.items():
            a = build([(t, e, scaled(kind, p)) for t, e, p in g["keys"]], g["length"], g["tremble"], blend=GIANT_IDLE if kind in GIANT_SET else IDLE_BLEND, drift=True)
            out[f"{kind}_{name}"] = unspin(a, g["spin"]) if g["spin"] else a
    keys, length = FI.DRAGON_STANCE
    out["dragon_stance"] = {"loop": True, **wyrm(keys, length), "blend_weight": GIANT_IDLE}
    for name, (keys, length, tremble) in FI.DRAGON_GESTURES.items():
        out[f"dragon_{name}"] = {**wyrm(keys, length, tremble), "blend_weight": GIANT_IDLE}
    return {f"animation.truepiece.player.{k}": v for k, v in out.items()}


def idle_lengths():
    sets = {"hybrid": {n: ln for n, (_, ln, _) in HYBRID_IDLES.items()}, **{k: {n: g["length"] for n, g in s.items()} for k, s in FI.GESTURES.items()},
            "dragon": {n: ln for n, (_, ln, _) in FI.DRAGON_GESTURES.items()}}
    return {k: {f"{k}_{n}": math.ceil(ln * 20) for n, ln in s.items()} for k, s in sets.items()}


GP_WIND = {"body": (0, 38, 0), "head": (-4, -38, 0), "waist": (8, 0, 0), "rightArm": (44, 0, 18), "leftArm": (-76, -16, 0),
           "rightLeg": (24, 0, 8), "leftLeg": (-24, 0, -6), "drop": -1.1}
GP_HIT = {"body": (0, -32, 0), "head": (-8, 32, 0), "waist": (14, 0, 0), "rightArm": AIM, "leftArm": (42, 0, -24),
          "rightLeg": (30, 0, 8), "leftLeg": (-32, 0, -4), "drop": -1.6}
GURA_PUNCH_KEYS = [(0.0, "lin", {}), (0.22, "io", GP_WIND), (0.28, "lin", GP_WIND), (0.35, "in", GP_HIT), (0.62, "lin", GP_HIT), (0.85, "io", {})]
GC_WIND = {"body": (0, -40, 0), "head": (-2, 40, 0), "waist": (8, 0, 0), "rightArm": (-84, -52, 0), "leftArm": (-24, 0, -26),
           "rightLeg": (-14, 0, 10), "leftLeg": (14, 0, -10), "drop": -0.8}
GC_HIT = {"body": (0, 34, 0), "head": (-6, -34, 0), "waist": (-2, 0, 6), "rightArm": (-92, 46, 0), "leftArm": (26, 0, -34),
          "rightLeg": (14, 0, 16), "leftLeg": (-14, 0, -14), "drop": -1.1}
GURA_CRACK_KEYS = [(0.0, "lin", {}), (0.22, "io", GC_WIND), (0.28, "lin", GC_WIND), (0.35, "in", GC_HIT), (0.7, "lin", GC_HIT), (0.95, "io", {})]
GS_RAISE = {"waist": (-16, 0, 0), "body": (0, 12, 0), "head": (2, -12, 0), "rightArm": (-176, 0, -10), "leftArm": (-46, 0, -34),
            "rightLeg": (14, 0, 4), "leftLeg": (-30, 0, -4), "drop": -0.6}
GS_HIT = {"waist": (56, 0, 0), "body": (0, -12, 0), "head": (-34, 10, 0), "rightArm": (-54, 0, 2), "leftArm": (22, 0, -46),
          "rightLeg": (46, 0, 10), "leftLeg": (-60, 0, -8), "drop": -5.0}
GURA_STOMP_KEYS = [(0.0, "lin", {}), (0.26, "io", GS_RAISE), (0.36, "lin", GS_RAISE), (0.45, "in", GS_HIT), (0.9, "lin", GS_HIT), (1.2, "io", {})]
GK_RAISE = {"waist": (-14, 0, 0), "body": (0, 24, 0), "head": (6, -24, 0), "rightArm": (-158, 0, 14), "leftArm": (-70, -10, 0),
            "rightLeg": (20, 0, 4), "leftLeg": (-24, 0, -4), "drop": -0.9}
GK_HIT = {"waist": (40, 0, 0), "body": (0, -26, 0), "head": (-22, 24, 0), "rightArm": (-82, 12, 0), "leftArm": (44, 0, -28),
          "rightLeg": (38, 0, 8), "leftLeg": (-44, 0, -4), "drop": -2.9}
GURA_KABUTO_KEYS = [(0.0, "lin", {}), (0.28, "io", GK_RAISE), (0.42, "lin", GK_RAISE), (0.5, "in", GK_HIT), (0.85, "lin", GK_HIT), (1.15, "io", {})]
GY_REACH = {"waist": (12, 0, 0), "head": (-12, 0, 0), "rightArm": (-98, 38, 0), "leftArm": (-98, -38, 0), "rightLeg": (6, 0, 16),
            "leftLeg": (-6, 0, -16), "drop": -0.9}
GY_PULL = {"waist": (10, 0, -20), "body": (0, -34, 0), "head": (-6, 26, 12), "rightArm": (-74, -40, 0), "leftArm": (-52, -46, -10),
           "rightLeg": (10, 0, 24), "leftLeg": (-8, 0, 4), "drop": -1.4}
GY_THROW = {"waist": (30, 0, 14), "body": (0, 30, 0), "head": (-24, -24, -8), "rightArm": (-44, 30, 0), "leftArm": (-62, 30, 0),
            "rightLeg": (-10, 0, 6), "leftLeg": (14, 0, -24), "drop": -2.2}
GURA_SHIMA_KEYS = [(0.0, "lin", {}), (0.26, "out", GY_REACH), (0.5, "lin", GY_REACH), (0.75, "io", GY_PULL), (1.4, "lin", GY_PULL),
                   (1.5, "in", GY_THROW), (1.85, "lin", GY_THROW), (2.15, "io", {})]
GURA_SHIMA_TREMBLE = (0.26, 0.55, 11.0, 2.2)
GQ_CROSS = {"waist": (14, 0, 0), "head": (6, 0, 0), "rightArm": (-88, -50, 0), "leftArm": (-74, 50, 0), "rightLeg": (0, 0, 16),
            "leftLeg": (0, 0, -16), "drop": -1.0}
GQ_OUT = {"waist": (-12, 0, 0), "head": (-10, 0, 0), "rightArm": (-16, 0, 92), "leftArm": (-16, 0, -92), "rightLeg": (4, 0, 20),
          "leftLeg": (-4, 0, -20), "drop": -1.3}
GURA_KAISHIN_KEYS = [(0.0, "lin", {}), (0.28, "io", GQ_CROSS), (0.6, "lin", GQ_CROSS), (0.7, "in", GQ_OUT), (1.35, "lin", GQ_OUT), (1.75, "io", {})]
GURA_KAISHIN_TREMBLE = (0.28, 0.6, 12.0, 2.0)
GW_COIL = {"waist": (18, 0, 0), "body": (0, 46, 0), "head": (-14, -46, 0), "rightArm": (40, 0, 22), "leftArm": (-34, -34, 0),
           "rightLeg": (30, 0, 12), "leftLeg": (-34, 0, -8), "drop": -2.2}
GW_HIT = {"waist": (18, 0, 0), "body": (0, -40, 0), "head": (-12, 40, 0), "rightArm": AIM, "leftArm": (50, 0, -30),
          "rightLeg": (42, 0, 10), "leftLeg": (-40, 0, -6), "drop": -2.9}
GURA_WORLD_KEYS = [(0.0, "lin", {}), (0.35, "io", GW_COIL), (1.17, "lin", GW_COIL), (1.25, "in", GW_HIT), (2.5, "lin", GW_HIT), (2.95, "io", {})]
GURA_WORLD_TREMBLE = (0.35, 1.15, 13.0, 2.4)
GURA = {"gura_punch": (GURA_PUNCH_KEYS, 0.85, None, False), "gura_crack": (GURA_CRACK_KEYS, 0.95, None, False), "gura_stomp": (GURA_STOMP_KEYS, 1.2, None, False),
        "gura_kabuto": (GURA_KABUTO_KEYS, 1.15, None, False), "gura_shima": (GURA_SHIMA_KEYS, 2.15, GURA_SHIMA_TREMBLE, False),
        "gura_kaishin": (GURA_KAISHIN_KEYS, 1.75, GURA_KAISHIN_TREMBLE, False), "gura_world": (GURA_WORLD_KEYS, 2.95, GURA_WORLD_TREMBLE, False)}


def skill_animations():
    solid = {**GURA, "bolo": (BOLO_KEYS, 1.5, BOLO_TREMBLE, False), "kaifu": (KAIFU_KEYS, 0.68, None, False),
             "clouds": (CLOUDS_KEYS, 1.2, None, False), "bagua": (BAGUA_KEYS, 1.05, None, False),
             "tatsumaki": (TATSUMAKI_KEYS, 1.2, None, False), "ragna_rise": (RAGNA_RISE_KEYS, 0.6, None, "hold"),
             "ragna_slam": (RAGNA_SLAM_KEYS, 0.8, None, False), "kamaitachi": (KAMAITACHI_KEYS, 0.72, None, False),
             "tail_spin": (TAIL_KEYS, 0.75, None, False), "guard": (GUARD_KEYS, 0.4, None, "hold"),
             "horn": (HORN_KEYS, 0.8, None, False), "scope": (SCOPE_KEYS, 1.2, None, False),
             "rumble": (RUMBLE_KEYS, 1.4, RUMBLE_TREMBLE, False), "gong": (GONG_KEYS, 0.7, None, False),
             "roseo": (ROSEO_KEYS, 1.4, None, False)}
    out = {f"animation.truepiece.player.{k}": build(keys, ln, tr, loop=lp, solid=True) for k, (keys, ln, tr, lp) in solid.items()}
    unspin(out["animation.truepiece.player.tail_spin"], SPIN_END)
    dragon = {"dragon_roar": (DRAGON_ROAR_KEYS, 1.6, (0.6, 1.3, 11, 3.0)), "dragon_breath": (DRAGON_BREATH_KEYS, 2.3, (0.12, 2.0, 9, 1.2)),
              "dragon_rake": (DRAGON_RAKE_KEYS, 0.7), "dragon_whirl": (DRAGON_WHIRL_KEYS, 1.0)}
    out.update({f"animation.truepiece.player.{k}": wyrm(*v) for k, v in dragon.items()})
    return out


R_FRAME = ((10, -9, 3), (12, 2, 22))
R_SLAM = ((6, -8, 4), (1, -9, 22))
R_TOP = ((8, -6, 2), (6, 30, 6))
R_SWING = ((12, -4, 6), (20, 12, 14))
R_ACROSS = ((5, -8, 4), (-12, -5, 16))
R_BAL = ((11, -8, 3), (17, -4, 16))
R_PRESS = ((10, -9, 3), (12, -24, 12))
R_CIRCLE = ((9, -4, 6), (-6, 14, 18))
R_XHIGH = ((8, -5, 5), (-8, 10, 14))
R_RAKE = ((10, -8, 4), (18, -13, 16))
R_X = ((7, -8, 3), (-6, 0, 14))
R_TUCK = ((9, -9, 2), (6, -6, 16))
R_SCOPE = ((9, -7, 2), (6, 8, 9))
R_MOUTH = ((5, -9, 1), (0, -4, 9))
R_BITE = ((7, -7, 3), (-10, -1, 9))
R_PRAY = ((6, -11, 3), (2, 0, 13))
R_LAP = ((7, -11, 3), (-1, -4, 14))
R_GATHER = ((11, -10, 2), (16, -14, 8))
R_SHOVE = ((6, -8, 3), (1, -3, 60))
R_PUNCH = ((4, -6, 6), (0, 1, 60))
R_PALM = ((5, -6, 6), (1.5, 3, 60))
R_BACK = ((9, -10, -3), (10, -2, 30))


def both(p):
    return {"ra": p, "la": left(p)}


def nudge(p, d):
    at, to, *up = p
    return (at, (to[0], to[1] + d, to[2]), *up)


def quiver(t0, t1, pose, amp=1.0, step=0.08):
    keys, t, k = [], t0 + step, 0
    while t < t1 - step / 2:
        keys.append((round(t, 3), "io", {a: nudge(v, amp if k % 2 else -amp) for a, v in pose.items()}))
        t, k = t + step, k + 1
    return keys


def slowed(keys, k):
    return [(round(t * k, 3), e, p) for t, e, p in keys]


def roomy(keys, d=4.6, low=1.5):
    def move(a, p):
        x = d if a == "ra" else -d
        return ((p[0][0] + x, p[0][1] - low, p[0][2]), (p[1][0] + x, p[1][1] - low, p[1][2]), *p[2:])
    return [(t, e, p if p == {} or not isinstance(p, dict) else {a: move(a, v) for a, v in p.items()}) for t, e, p in keys]


def held(t0, t1, pose, amp=1.0, step=0.08):
    return [*quiver(t0, t1, pose, amp, step), (t1, "io", pose)]


def rampage_fp():
    keys = [(0.0, "lin", {}), (0.12, "out", {"ra": R_SWING, "la": left(R_LOW)})]
    for i in range(3):
        keys += [(i + 0.25, "in", {"ra": R_ACROSS, "la": left(R_LOW)}), (i + 0.5, "io", {"ra": R_LOW, "la": left(R_SWING)}),
                 (i + 0.75, "in", {"ra": R_LOW, "la": left(R_ACROSS)})]
        if i < 2:
            keys.append((i + 1.0, "io", {"ra": R_SWING, "la": left(R_LOW)}))
    return keys + [(3.05, "io", {})]


DAI_PALM_FP = [(0.0, "lin", {}), (0.12, "io", {"ra": R_DRAW, "la": left(R_PRAY)}), (0.2, "out", {"ra": R_PALM, "la": left(R_PRAY)}),
               (0.45, "lin", {"ra": R_PALM, "la": left(R_PRAY)}), (0.7, "io", {})]
DAI_CLAP_FP = [(0.0, "lin", {}), (0.2, "io", both(R_WIDE)), (0.3, "out", both(R_JOIN)), (0.55, "lin", both(R_JOIN)), (0.8, "io", {})]
GOLDEN_FP = [(0.0, "lin", {}), (0.25, "io", both(R_JOIN)), *held(0.25, 0.75, both(R_JOIN), 0.6), (0.95, "out", both(R_WIDE)),
             (1.35, "lin", both(R_WIDE)), (1.65, "io", {})]
SEAL_FP = [(0.0, "lin", {}), (0.1, "io", both(R_LOW)), (0.22, "out", both(R_TOP)), (0.27, "lin", both(R_TOP)),
           (0.34, "in", both(R_SLAM)), (0.6, "lin", both(R_SLAM)), (0.9, "io", {})]
R_FLOOR = ((9, -3, 6), (2, -12, 18))
R_BURST = ((9, -8, 6), (19, 2, 21))
R_GRIP = ((9, -8, 3), (16, 2, 24))
R_HAUL = ((9, -7, 4), (-8, -3, 18))
R_FLING = ((9, -8, 6), (19, -5, 21))
R_COIL = ((14, -9, 4), (13, -2, 20))
R_CUP = ((10, -9, 5), (-6, -5, 18))
GURA_FP = {
    "gura_punch": ([(0.0, "lin", {}), (0.22, "io", {"ra": R_DRAW, "la": left(R_PRAY)}), (0.28, "lin", {"ra": R_DRAW, "la": left(R_PRAY)}),
                    (0.35, "in", {"ra": R_PUNCH, "la": left(R_LOW)}), *held(0.35, 0.62, {"ra": R_PUNCH, "la": left(R_LOW)}, 0.7, 0.06), (0.85, "io", {})], 0.85),
    "gura_crack": ([(0.0, "lin", {}), (0.22, "io", {"ra": R_ACROSS, "la": left(R_LOW)}), (0.28, "lin", {"ra": R_ACROSS, "la": left(R_LOW)}),
                    (0.35, "in", {"ra": R_BURST, "la": left(R_LOW)}), *held(0.35, 0.7, {"ra": R_BURST, "la": left(R_LOW)}, 0.8, 0.06), (0.95, "io", {})], 0.95),
    "gura_stomp": ([(0.0, "lin", {}), (0.26, "io", {"ra": R_TOP, "la": left(R_BAL)}), (0.36, "lin", {"ra": R_TOP, "la": left(R_BAL)}),
                    (0.45, "in", {"ra": R_FLOOR, "la": left(R_LOW)}), *held(0.45, 0.9, {"ra": R_FLOOR, "la": left(R_LOW)}, 0.6, 0.07), (1.2, "io", {})], 1.2),
    "gura_kabuto": ([(0.0, "lin", {}), (0.28, "io", {"ra": R_HIGH, "la": left(R_PRESS)}), (0.42, "lin", {"ra": R_HIGH, "la": left(R_PRESS)}),
                     (0.5, "in", {"ra": R_SLAM, "la": left(R_LOW)}), *held(0.5, 0.85, {"ra": R_SLAM, "la": left(R_LOW)}, 0.8, 0.06), (1.15, "io", {})], 1.15),
    "gura_shima": ([(0.0, "lin", {}), (0.26, "out", both(R_GRIP)), *held(0.26, 0.5, both(R_GRIP), 0.7, 0.06), (0.75, "io", {"ra": R_HAUL, "la": left(R_FLING)}),
                    *held(0.75, 1.4, {"ra": R_HAUL, "la": left(R_FLING)}, 0.5, 0.08), (1.5, "in", {"ra": R_FLING, "la": left(R_HAUL)}),
                    (1.85, "lin", {"ra": R_FLING, "la": left(R_HAUL)}), (2.15, "io", {})], 2.15),
    "gura_kaishin": ([(0.0, "lin", {}), (0.28, "io", both(R_X)), *held(0.28, 0.6, both(R_X), 0.8, 0.06), (0.7, "in", both(R_BURST)),
                      *held(0.7, 1.35, both(R_BURST), 0.8, 0.06), (1.75, "io", {})], 1.75),
    "gura_world": ([(0.0, "lin", {}), (0.35, "io", {"ra": R_COIL, "la": left(R_CUP)}), *held(0.35, 1.17, {"ra": R_COIL, "la": left(R_CUP)}, 0.9, 0.06),
                    (1.25, "in", {"ra": R_PUNCH, "la": left(R_LOW)}), *held(1.25, 2.5, {"ra": R_PUNCH, "la": left(R_LOW)}, 0.5, 0.07), (2.95, "io", {})], 2.95),
}
SKILL_FP = {
    **GURA_FP,
    "bolo": ([(0.0, "lin", {}), (0.08, "io", both(R_DRAW)), (0.18, "out", both(R_FRAME)), *held(0.18, 1.25, both(R_FRAME)),
              (1.5, "io", {})], 1.5),
    "kaifu": ([(0.0, "lin", {}), (0.06, "io", {"ra": R_SWING, "la": left(R_LOW)}), (0.16, "out", {"ra": R_ACROSS, "la": left(R_LOW)}),
               (0.42, "lin", {"ra": R_ACROSS, "la": left(R_LOW)}), (0.68, "io", {})], 0.68),
    "clouds": ([(0.0, "lin", {}), (0.06, "io", both(R_LOW)), (0.16, "out", both(R_PRESS)), (0.45, "io", both(R_BAL)),
                (0.9, "lin", both(R_BAL)), (1.2, "io", {})], 1.2),
    "bagua": ([(0.0, "lin", {}), (0.1, "io", both(R_HIGH)), (0.3, "io", both(R_TOP)), (0.42, "in", both(R_SLAM)),
               (0.75, "lin", both(R_SLAM)), (1.05, "io", {})], 1.05),
    "tatsumaki": ([(0.0, "lin", {}), (0.12, "io", {"ra": R_HIGH}), (0.24, "io", {"ra": R_CIRCLE}), (0.36, "out", {"ra": R_AIM}),
                   (0.9, "lin", {"ra": R_AIM}), (1.2, "io", {})], 1.2),
    "ragna_rise": ([(0.0, "lin", {}), (0.08, "io", both(R_LOW)), (0.2, "out", both(R_TOP)), (0.6, "lin", both(R_TOP))], 0.6, "hold"),
    "ragna_slam": ([(0.0, "lin", both(R_TOP)), (0.07, "in", both(R_SLAM)), (0.45, "lin", both(R_SLAM)), (0.8, "io", {})], 0.8),
    "kamaitachi": ([(0.0, "lin", {}), (0.07, "io", both(R_XHIGH)), (0.17, "out", both(R_RAKE)), (0.45, "lin", both(R_RAKE)),
                    (0.72, "io", {})], 0.72),
    "tail_spin": ([(0.0, "lin", {}), (0.06, "io", both(R_BAL)), (0.24, "io", {"ra": R_ACROSS, "la": left(R_OUT)}),
                   (0.42, "io", {"ra": R_OUT, "la": left(R_ACROSS)}), (0.48, "lin", both(R_BAL)), (0.75, "io", {})], 0.75),
    "roar": ([(0.0, "lin", {}), (0.35, "io", both(R_LOW)), (0.55, "out", both(R_WIDE)), *held(0.55, 1.25, both(R_WIDE), 1.4),
              (1.65, "io", {})], 1.65),
    "dragon_roar": ([(0.0, "lin", {}), (0.35, "io", both(R_LOW)), (0.6, "out", both(R_WIDE)), *held(0.6, 1.3, both(R_WIDE), 1.4),
                     (1.6, "io", {})], 1.6),
    "dragon_breath": ([(0.0, "lin", {}), (0.15, "out", both(R_FRAME)), *held(0.15, 2.0, both(R_FRAME)), (2.3, "io", {})], 2.3),
    "dragon_rake": ([(0.0, "lin", {}), (0.08, "io", both(R_HIGH)), (0.18, "in", both(R_SLAM)), (0.45, "lin", both(R_SLAM)),
                     (0.7, "io", {})], 0.7),
    "dragon_whirl": ([(0.0, "lin", {}), (0.15, "io", {"ra": R_WIDE, "la": left(R_LOW)}), (0.35, "io", {"ra": R_LOW, "la": left(R_WIDE)}),
                      (0.55, "io", {"ra": R_WIDE, "la": left(R_LOW)}), (0.75, "io", {"ra": R_LOW, "la": left(R_WIDE)}),
                      (1.0, "io", {})], 1.0),
    "cross": ([(0.0, "lin", {}), (0.12, "io", both(R_TOP)), (0.22, "out", both(R_X)), (0.38, "lin", both(R_X)), (0.58, "io", {})], 0.58),
    "guard": ([(0.0, "lin", {}), (0.2, "out", both(R_GUARD)), (0.4, "lin", both(R_GUARD))], 0.4, "hold"),
    "leap": ([(0.0, "lin", {}), (0.12, "io", both(R_LOW)), (0.22, "out", both(R_HIGH)), (0.5, "lin", both(R_HIGH)), (0.8, "io", {})], 0.8),
    "horn": ([(0.0, "lin", {}), (0.08, "out", both(R_TUCK)), (0.55, "lin", both(R_TUCK)), (0.8, "io", {})], 0.8),
    "scope": ([(0.0, "lin", {}), (0.15, "out", {"ra": R_SCOPE}), (0.9, "lin", {"ra": R_SCOPE}), (1.2, "io", {})], 1.2),
    "rumble": ([(0.0, "lin", {}), (0.15, "io", {"ra": R_MOUTH}), (0.3, "lin", {"ra": R_MOUTH}), (0.42, "io", both(R_LOW)),
                (0.6, "out", both(R_WIDE)), *held(0.6, 1.1, both(R_WIDE), 1.4), (1.4, "io", {})], 1.4),
    "heavy": ([(0.0, "lin", {}), (0.3, "io", both(R_GUARD)), (0.45, "io", both(R_JOIN)), (0.6, "out", both(R_WIDE)),
               *held(0.6, 1.1, both(R_WIDE), 1.4), (1.45, "io", {})], 1.45),
    "gong": ([(0.0, "lin", {}), (0.08, "io", {"ra": R_DRAW, "la": left(R_GUARD)}), (0.15, "out", {"ra": R_PUNCH, "la": left(R_DRAW)}),
              (0.45, "lin", {"ra": R_PUNCH, "la": left(R_DRAW)}), (0.7, "io", {})], 0.7),
    "roseo": ([(0.0, "lin", {}), (0.07, "io", {"ra": R_DRAW, "la": left(R_GUARD)}), (0.15, "out", {"ra": R_PUNCH, "la": left(R_DRAW)}),
               (0.45, "lin", {"ra": R_PUNCH, "la": left(R_DRAW)}), (0.6, "io", both(R_DRAW)), (0.7, "out", {"ra": R_DRAW, "la": left(R_PUNCH)}),
               (0.86, "lin", {"ra": R_DRAW, "la": left(R_PUNCH)}), (0.95, "out", both(R_WIDE)), (1.15, "lin", both(R_WIDE)),
               (1.4, "io", {})], 1.4),
    "palm": ([(0.0, "lin", {}), (0.1, "io", both(R_DRAW)), (0.2, "out", both(R_PALM)), (0.42, "lin", both(R_PALM)), (0.62, "io", {})], 0.62),
    "monster_burst": ([(0.0, "lin", {}), (0.35, "io", both(R_LOW)), (0.55, "out", both(R_WIDE)), *held(0.55, 1.25, both(R_WIDE), 1.4),
                       (1.6, "io", {})], 1.6),
    "monster_smash": ([(0.0, "lin", {}), (0.28, "io", both(R_TOP)), (0.34, "lin", both(R_TOP)), (0.45, "in", both(R_SLAM)),
                       (0.72, "lin", both(R_SLAM)), (1.0, "io", {})], 1.0),
    "monster_roar": ([(0.0, "lin", {}), (0.18, "io", both(R_LOW)), (0.3, "out", both(R_WIDE)), *held(0.3, 1.2, both(R_WIDE), 1.4),
                      (1.5, "io", {})], 1.5),
    "monster_rampage": (rampage_fp(), 3.05),
    "gear2": ([(0.0, "lin", {}), (0.22, "io", both(R_LOW)), *held(0.22, 0.7, both(R_LOW), 1.2), (0.9, "out", both(R_GUARD)),
               (1.15, "lin", both(R_GUARD)), (1.4, "io", {})], 1.4),
    "gear4": ([(0.0, "lin", {}), (0.25, "io", {"ra": R_BITE}), *held(0.25, 0.62, {"ra": R_BITE}), (0.82, "out", both(R_WIDE)),
               (1.2, "lin", both(R_WIDE)), (1.5, "io", {})], 1.5),
    "gear5": ([(0.0, "lin", {}), (0.3, "io", both(R_LAP)), (0.6, "out", both(R_WIDE)), *held(0.6, 1.45, both(R_WIDE), 2.0, 0.12),
               (1.8, "io", {})], 1.8),
    "dai_palm": (DAI_PALM_FP, 0.7),
    "dai_clap": (DAI_CLAP_FP, 0.8),
    "dai_rise": ([(0.0, "lin", {}), (0.1, "io", both(R_LOW)), (0.22, "out", both(R_TOP)), (0.5, "lin", both(R_TOP))], 0.5, "hold"),
    "dai_slam": ([(0.0, "lin", both(R_TOP)), (0.08, "in", both(R_SLAM)), (0.4, "lin", both(R_SLAM)), (0.7, "io", {})], 0.7),
    "dai_wave": ([(0.0, "lin", {}), (0.15, "io", {"ra": R_GATHER, "la": left(R_LOW)}), (0.28, "out", both(R_SHOVE)),
                  (0.5, "lin", both(R_SHOVE)), (0.8, "io", {})], 0.8),
    "dai_lotus": ([(0.0, "lin", {}), (0.4, "io", both(R_LAP)), (0.5, "lin", both(R_LAP))], 0.5, "hold"),
    "golden": (GOLDEN_FP, 1.65),
    "great_pray": (roomy(GOLDEN_FP), 1.65),
    "dai_twin": ([(0.0, "lin", {}), (0.14, "io", both(R_DRAW)), (0.24, "out", both(R_PALM)), (0.5, "lin", both(R_PALM)),
                  (0.78, "io", {})], 0.78),
    "dai_barrage": ([(0.0, "lin", {"ra": R_PALM, "la": left(R_BACK)}), (0.25, "io", {"ra": R_BACK, "la": left(R_PALM)}),
                     (0.5, "io", {"ra": R_PALM, "la": left(R_BACK)})], 0.5, True),
    "dai_roar": ([(0.0, "lin", {}), (0.25, "io", both(R_DRAW)), (0.38, "out", both(R_FRAME)), *held(0.38, 1.1, both(R_FRAME), 1.2),
                  (1.4, "io", {})], 1.4),
    "great_palm": (roomy(slowed(DAI_PALM_FP, GIANT_TEMPO)), round(0.7 * GIANT_TEMPO, 3)),
    "great_clap": (roomy(slowed(DAI_CLAP_FP, GIANT_TEMPO)), round(0.8 * GIANT_TEMPO, 3)),
    "great_seal": (roomy(slowed(SEAL_FP, GIANT_TEMPO), 1.4, 0.8), round(0.9 * GIANT_TEMPO, 3)),
}


def skill_fp():
    out = {}
    for name, (keys, ln, *loop) in SKILL_FP.items():
        a = fp_build(keys, ln)
        if loop:
            a["loop"] = "hold_on_last_frame" if loop[0] == "hold" else True
        out[f"animation.truepiece.player.{name}.fp"] = a
    return out


FP_BLOCK = 16 / SCALE
FP_CENTER = 1.0
FP_FORM_ANIM = {"bound": "animation.truepiece.bound.first_person", "sun": "animation.truepiece.sun.body_fp"}
SR, SL = (5, -7, 4), (-5, -7, 4)
SHORT = 8.0
FP_TOL = (0.05, 0.01, 0.002)


def fp_metric(form=None):
    if form is None:
        return BASE_ARM[:2]
    g = json.loads((RP / "models" / "entity" / f"{GEAR_OF[form]}.geo.json").read_text())["minecraft:geometry"][0]
    fp = json.loads((RP / "animations" / "nika.animation.json").read_text())["animations"][FP_FORM_ANIM[form]]["bones"]
    by = {b["name"]: b for b in g["bones"]}
    ys = []
    for b in g["bones"]:
        chain, n = [], b["name"]
        while n and n != "rightArm":
            chain.append(by[n])
            n = by[n].get("parent")
        if n != "rightArm":
            continue
        for c in b.get("cubes", []):
            for y in (c["origin"][1] - c.get("inflate", 0), c["origin"][1] + c["size"][1] + c.get("inflate", 0)):
                for bone in chain:
                    k = fp.get(bone["name"], {}).get("scale", 1)
                    k = k[1] if isinstance(k, list) else k
                    y = bone["pivot"][1] + (y - bone["pivot"][1]) * k
                ys.append(y)
    return (max(ys) - 22, 22 - min(ys))


def ahead(d, dx=0.0, dy=0.0):
    return (dx * FP_BLOCK, dy * FP_BLOCK, d * FP_BLOCK)


def ground(d, dx=0.0):
    return (dx * FP_BLOCK, -FP_EYE, d * FP_BLOCK)


def short(at, to, length=SHORT, s=1.0, up=(0, 1, 0)):
    return (at, to, length, s, up)


def reach(at, to, s=1.0, up=(0, 1, 0), extra=0.0):
    return (at, to, math.dist(at, to) + extra * FP_BLOCK, s, up)


def rest(p, s=1.0):
    at, to, *up = p
    return (at, to, "rest", s, up[0] if up else (0, 1, 0))


def flip(spec):
    at, to, length, s, up = spec
    return ((-at[0], at[1], at[2]), (-to[0], to[1], to[2]), length, s, (-up[0], up[1], up[2]))


def fp_solve(arm, spec, m):
    if spec is None:
        return (0.0, 0.0, 0.0), (0.0, 0.0, 0.0), 1.0, 1.0
    at, to, length, s, up = spec
    r, q = fp_pose(arm, at, to, up)
    k = 1.0 if length == "rest" else (length + m[0]) / (m[0] + m[1])
    return r, q, s, k


def thin(times, tracks):
    keep = [0]
    for i in range(1, len(times) - 1):
        a, b = keep[-1], i + 1
        for j in range(a + 1, b):
            u = (times[j] - times[a]) / (times[b] - times[a])
            if any(abs(tr[a][c] + (tr[b][c] - tr[a][c]) * u - tr[j][c]) > e for tr, e in zip(tracks, FP_TOL) for c in range(3)):
                keep.append(i)
                break
    return keep + [len(times) - 1]


def fp_track(arm, keys, length, m):
    poses = [(t, e, fp_solve(arm, spec, m)) for t, e, spec in keys]
    for i in range(1, len(poses)):
        r0 = poses[i - 1][2][0]
        r1, q1, s1, k1 = poses[i][2]
        poses[i] = (poses[i][0], poses[i][1], (unwrap(r0, r1), q1, s1, k1))
    times = sorted({round(i / FPS, 3) for i in range(int(round(length * FPS)) + 1)} | {round(t, 3) for t, _, _ in keys})
    rot, pos, scl = [], [], []
    for t in times:
        a = b = poses[-1][2]
        u = 1.0
        for (t0, _, pa), (t1, ease, pb) in zip(poses, poses[1:]):
            if t0 - 1e-6 <= t <= t1 + 1e-6:
                a, b = pa, pb
                u = EASE[ease](min(1.0, max(0.0, (t - t0) / (t1 - t0)))) if t1 > t0 else 1.0
                break
        r = [a[0][i] + (b[0][i] - a[0][i]) * u for i in range(3)]
        q = [a[1][i] + (b[1][i] - a[1][i]) * u for i in range(3)]
        sv, kv = a[2] + (b[2] - a[2]) * u, a[3] + (b[3] - a[3]) * u
        total = tuple(FP_REST[arm][0][i] + r[i] for i in range(3))
        off = comp(total, (0, 0), -SIDE[arm] * FP_CENTER * (sv - 1), -m[0] * (kv - 1))
        rot.append(r)
        pos.append([q[i] + off[i] for i in range(3)])
        scl.append([sv, kv, sv])
    keep = thin(times, (rot, pos, scl))
    return {"rotation": {str(times[i]): [round(v, 2) for v in rot[i]] for i in keep},
            "position": {str(times[i]): [round(v, 3) for v in pos[i]] for i in keep},
            "scale": {str(times[i]): [round(v, 3) for v in scl[i]] for i in keep}}


def fp_stretch(tracks, length, form=None):
    m = fp_metric(form)
    bones = {arm: fp_track(arm, keys, length, m) for arm, keys in tracks.items()}
    return {"animation_length": length, "blend_weight": FIRST, "bones": bones}


def guard_left(p=R_GUARD):
    return flip(rest(p))


def pistol_fp(d):
    r = REACH["pistol"]
    t = ahead(d, 0.0, 0.05)
    wind = short((10, -12, 1), (13, -5, 16), 13.0)
    g = guard_left()
    return {"rightArm": [(0.0, "lin", None), (0.12, "io", wind), (0.22, "io", short(SR, t)), (r["out"][0] / FPS, "lin", short(SR, t)),
                         (r["out"][1] / FPS, "out", reach(SR, t)), (0.45, "io", reach(SR, t, extra=0.35)),
                         (r["hold"] / FPS, "io", reach(SR, t)), (r["back"] / FPS, "in", short(SR, t, 9.0)), (0.9, "io", None)],
            "leftArm": [(0.0, "lin", None), (0.12, "io", g), (0.7, "lin", g), (0.9, "io", None)]}


def spray(i, spread):
    a = math.radians(137.508 * i)
    r = spread * math.sqrt(((i * 5) % 7 + 0.5) / 7)
    return r * math.cos(a), 0.7 * r * math.sin(a)


def gatling_fp(d):
    a, z, hz = REACH["gatling"]["pump"]
    t0, t1, per = a / FPS, z / FPS, 1 / hz
    out = {}
    for arm, sh, phase, sgn in (("rightArm", SR, 0.0, 1), ("leftArm", SL, 0.5, -1)):
        ready = short(sh, ahead(d, 0.12 * sgn, 0.0))
        keys = [(0.0, "lin", None), (t0, "out", ready)]
        t, i = t0 + phase * per, 0
        while t + per <= t1 + 1e-6:
            dx, dy = spray(2 * i + (sgn < 0), 0.38)
            aim = ahead(d * (0.86 + 0.14 * ((3 * i + (sgn < 0)) % 4) / 3), dx + 0.14 * sgn, dy)
            keys += [(t, "lin", short(sh, aim)), (t + 0.35 * per, "out", reach(sh, aim)), (t + 0.45 * per, "lin", reach(sh, aim)),
                     (t + 0.9 * per, "in", short(sh, aim))]
            t, i = t + per, i + 1
        keys += [(t1 + 0.05, "io", ready), (REACH["gatling"]["length"], "io", None)]
        out[arm] = keys
    return out


def rocket_fp(d):
    r = REACH["rocket"]
    o0, o1 = r["out"]
    lt, rel, back = r["launch"], r["release"], r["back"]
    h = min(2.8, max(0.6, d / 10))

    def anchor(sgn, tick):
        gone = h / 0.09 * (1 - 0.91 ** max(0, tick - lt))
        return ahead(max(1.0, d - gone), 0.42 * sgn, 0.3)

    out = {}
    for arm, sh, sgn in (("rightArm", SR, 1), ("leftArm", SL, -1)):
        a0 = anchor(sgn, 0)
        keys = [(0.0, "lin", None), (o0 / FPS, "io", short(sh, a0)), (o1 / FPS, "out", reach(sh, a0)), (lt / FPS, "lin", reach(sh, a0))]
        keys += [(tick / FPS, "lin", reach(sh, anchor(sgn, tick))) for tick in range(lt + 1, rel + 1)]
        keys += [(back / FPS, "out", short(sh, anchor(sgn, rel))), (r["length"], "io", None)]
        out[arm] = keys
    return out


def palms_fp(name, d, coil, spread, length):
    r = REACH[name]
    o0, o1 = r["out"]
    out = {}
    for arm, sh, sgn, c in (("rightArm", SR, 1, coil), ("leftArm", SL, -1, flip(coil))):
        t = ahead(d, spread * sgn, 0.0)
        keys = [(0.0, "lin", None), ((o0 - 2) / FPS, "io", c), ((o0 - 1) / FPS, "lin", c), (o0 / FPS, "io", short(sh, t)),
                (o1 / FPS, "out", reach(sh, t)), ((o1 + 1) / FPS, "io", reach(sh, t, extra=0.25)), (r["hold"] / FPS, "io", reach(sh, t)),
                (r["back"] / FPS, "in", short(sh, t, 9.0)), (length, "io", None)]
        out[arm] = keys
    return out


def bazooka_fp(d):
    return palms_fp("bazooka", d, short((8, -7, 2), (14, -2, 12), 7.0), 0.22, REACH["bazooka"]["length"])


def leo_fp(d):
    out = palms_fp("leo", d, short((9, -8, 1), (14, -4, 10), 6.5), 0.28, REACH["leo"]["length"])
    twist = short((-1, -8, 4), (7, -5, 13), 6.5)
    out["leftArm"][1:3] = [(out["leftArm"][1][0], "io", twist), (out["leftArm"][2][0], "lin", twist)]
    return out


def kong_fp(d):
    r = REACH["kong"]
    t = ahead(d, 0.0, 0.05)
    pull = short((10, -12, 1), (14, -5, 14), 11.0)
    g = flip(rest(R_LOW))
    o0, o1 = r["out"]
    return {"rightArm": [(0.0, "lin", None), (0.3, "io", pull), ((o0 - 1) / FPS, "lin", pull), (o0 / FPS, "io", short(SR, t)),
                         (o1 / FPS, "out", reach(SR, t)), ((o1 + 1) / FPS, "io", reach(SR, t, extra=0.45)),
                         (r["hold"] / FPS, "io", reach(SR, t)), (r["back"] / FPS, "in", short(SR, t, 9.0)), (r["length"], "io", None)],
            "leftArm": [(0.0, "lin", None), (0.3, "io", g), (r["back"] / FPS, "lin", g), (r["length"], "io", None)]}


def culverin_fp(d):
    r = REACH["culverin"]
    o0, o1 = r["out"]
    pull = short((10, -12, 1), (14, -5, 14), 11.0)
    g = flip(rest(R_LOW))

    def homing(u):
        return ahead(d, 0.9 * (1 - u) ** 2, 0.75 * (1 - u) ** 2)

    keys = [(0.0, "lin", None), (0.2, "io", pull), ((o0 - 1) / FPS, "lin", pull), (o0 / FPS, "io", short(SR, homing(0)))]
    for tick in range(o0 + 1, o1 + 1):
        u = (tick - o0) / (o1 - o0)
        g_u = 1 - (1 - u) ** 2
        aim = homing(u)
        keys.append((tick / FPS, "lin", short(SR, aim, SHORT + (math.dist(SR, aim) - SHORT) * g_u)))
    t = homing(1)
    keys += [(r["hold"] / FPS, "lin", reach(SR, t)), (r["back"] / FPS, "in", short(SR, t, 9.0)), (r["length"], "io", None)]
    return {"rightArm": keys, "leftArm": [(0.0, "lin", None), (0.2, "io", g), (r["back"] / FPS, "lin", g), (r["length"], "io", None)]}


def elephant_fp():
    hit = ground(4.5, 0.1)
    sh = (11, -11, 2)
    raised = [short(sh, (15 + (i % 2), 9 + (i % 2), 16), 15.0, 1.6 + 0.25 * i) for i in range(6)]
    low = flip(rest(R_LOW))
    return {"rightArm": [(0.0, "lin", None), *[(round(0.08 + 0.085 * i, 3), "io", r) for i, r in enumerate(raised)],
                         (0.55, "in", reach(sh, hit, 2.8)), (0.6, "io", reach(sh, hit, 2.8, extra=0.3)), (0.85, "io", reach(sh, hit, 2.8)),
                         (1.05, "in", short(sh, hit, 9.0)), (1.15, "io", None)],
            "leftArm": [(0.0, "lin", None), (0.25, "io", low), (0.9, "lin", low), (1.15, "io", None)]}


def bajrang_fp():
    o0, o1 = BAJRANG_OUT
    far = ahead(BAJRANG_LEN, 0.0, 0.1)
    sh = (13, -13, 1)
    low = flip(rest(R_LOW))
    heave = [(round(0.1 + 0.08 * i, 3), "io", short(sh, (17 + (i % 2), 16, 14), 17.0, 1.3 + 2.1 * min(1.0, i / 6)))
             for i in range(1, 9)]
    return {"rightArm": [(0.0, "lin", None), (0.1, "io", short(sh, (16, 10, 16), 14.0, 1.3)), *heave,
                         (0.8, "io", short(sh, (17, 16, 14), 17.0, 3.4)), (o0 / FPS, "io", short(sh, far, 14.0, 3.4)),
                         (o1 / FPS, "out", reach(sh, far, 3.4)), (1.4, "lin", reach(sh, far, 3.4)),
                         (1.7, "in", short(sh, far, 10.0, 1.0)), (1.8, "io", None)],
            "leftArm": [(0.0, "lin", None), (0.2, "io", low), (1.6, "lin", low), (1.8, "io", None)]}


def thunder_fp():
    sky = (7, 70, 34)
    o0, o1 = THUNDER_OUT
    low = flip(rest(R_LOW))
    at = (6, -5, 4)
    throw = ahead(10, 0.0, 0.1)
    return {"rightArm": [(0.0, "lin", None), (o0 / FPS, "out", short(at, sky, 12.0)),
                         (o1 / FPS, "out", short(at, sky, THUNDER_UP * FP_BLOCK)), (0.42, "io", short(at, (8, 70, 34), THUNDER_UP * FP_BLOCK)),
                         (0.5, "io", short(at, (6, 70, 34), THUNDER_UP * FP_BLOCK)), (0.55, "io", short(at, sky, THUNDER_UP * FP_BLOCK)),
                         (0.65, "in", short(SR, throw, 40.0)), (0.95, "lin", short(SR, throw, 40.0)), (1.2, "io", None)],
            "leftArm": [(0.0, "lin", None), (0.15, "io", low), (0.95, "lin", low), (1.2, "io", None)]}


def toon_fp():
    hop = rest(R_HIGH)
    out = {}
    for arm, sh, sgn, h in (("rightArm", (9, -11, 3), 1, hop), ("leftArm", (-9, -11, 3), -1, flip(hop))):
        slap = ground(3.0, 0.5 * sgn)
        out[arm] = [(0.0, "lin", None), (0.2, "io", h), (0.35, "in", reach(sh, slap)), (0.75, "lin", reach(sh, slap)),
                    (1.0, "in", short(sh, slap, 9.0)), (1.1, "io", None)]
    return out


FP_REACH = {"pistol": pistol_fp, "gatling": gatling_fp, "rocket": rocket_fp, "bazooka": bazooka_fp, "kong": kong_fp,
            "culverin": culverin_fp, "leo": leo_fp}
FP_FIXED = {"elephant": (elephant_fp, 1.15), "bajrang": (bajrang_fp, 1.8), "thunder": (thunder_fp, 1.2), "toon": (toon_fp, 1.1)}


def nika_fp():
    out = {}
    for name, fn in FP_REACH.items():
        r = REACH[name]
        form = NIKA[name].get("form")
        for step in r["steps"]:
            out[f"animation.truepiece.player.{name}.fp{step}"] = fp_stretch(fn(step), r["length"], form)
        out[f"animation.truepiece.player.{name}.fp"] = out[f"animation.truepiece.player.{name}.fp{r['steps'][-1]}"]
    for name, (fn, length) in FP_FIXED.items():
        out[f"animation.truepiece.player.{name}.fp"] = fp_stretch(fn(), length, NIKA[name].get("form"))
    return out


def pose_data(anims):
    pre = "animation.truepiece.player."
    lasts = {}
    for name, a in sorted(anims.items()):
        short = name.removeprefix(pre)
        if "." not in short and f"{name}.fp" in anims:
            lasts[short] = 0 if a.get("loop") else math.ceil(a["animation_length"] * 20)
    return (f"export const LASTS = {json.dumps(lasts, separators=(',', ':'))};\n"
            f"export const IDLES = {json.dumps(idle_lengths(), separators=(',', ':'))};\n")


def main():
    anims = player_animations()
    wjson(RP / "animations" / "truepiece_player.animation.json", {"format_version": "1.10.0", "animations": anims}, compact=True)
    (BP / "scripts" / "nika_reach.js").write_text("export const REACH = " + json.dumps(reach_data(), separators=(",", ":"))
                                                  + ";\n")
    (BP / "scripts" / "pose_data.js").write_text(pose_data(anims))
    print("player animations written")


def player_animations():
    return {
        "animation.truepiece.player.roar": build(ROAR_KEYS, 1.65, TREMBLE),
        "animation.truepiece.player.heavy": build(HEAVY_KEYS, 1.45, HEAVY_TREMBLE),
        "animation.truepiece.player.palm": build(PALM_KEYS, 0.62),
        "animation.truepiece.player.cross": build(CROSS_KEYS, 0.58),
        "animation.truepiece.player.leap": build(LEAP_KEYS, 0.8),
        **nika_animations(),
        **nika_fp(),
        **daibutsu_animations(),
        **giant_animations(),
        **monster_animations(),
        **brute_animations(),
        **dragon_animations(),
        **pika_animations(),
        **skill_animations(),
        **skill_fp(),
        "animation.truepiece.player.bound_stance": build(BOUND_STANCE_KEYS, 0.8, loop=True, blend=STANCE_BLEND),
        "animation.truepiece.player.sun_stance": build(SUN_STANCE_KEYS, 2.4, loop=True, blend=STANCE_BLEND),
        "animation.truepiece.player.hybrid_stance": build(HYBRID_STANCE_KEYS, 3.8, loop=True, blend=IDLE_BLEND),
        **{f"animation.truepiece.player.hybrid_{n}": build(k, ln, tr, blend=IDLE_BLEND) for n, (k, ln, tr) in HYBRID_IDLES.items()},
        **stance_animations(),
        **cine_animations(),
        "animation.truepiece.player.clear": {"animation_length": 0.05, "bones": {"root": {"position": [0, 0, 0]}}}}


if __name__ == "__main__":
    main()
