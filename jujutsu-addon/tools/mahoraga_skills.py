import json
import math

from mahoraga_anims import CLAW, FIST, FPS, GRIP, RIG, SCALE, chain, clip, near
from sculpt import BP, NS, euler, num, turn

LEGS = lambda r=(0, 0, 0), rs=(0, 0, 0), l=(0, 0, 0), ls=(0, 0, 0): {"rightLeg": r, "rShin": rs, "leftLeg": l, "lShin": ls}
BLADE = 192.0
CASTS = ("extermination", "severance", "whirl", "descent", "uproot", "judgement", "adapt")
LONG = {"extermination": 3.0, "severance": 2.2, "whirl": 2.0, "descent": 3.0, "uproot": 2.8, "judgement": 7.0, "adapt": 1.8}
NOTCHES = [30 + 10 * i for i in range(8)]
SWEEPS = {"extermination": (1.19, 1.31, 1.62, "holy"), "severance": (0.82, 0.96, 1.26, "void"), "whirl": (0.52, 1.36, 1.62, "ring"), "descent": (1.57, 1.80, 2.10, "gilt")}
SABER = {"extermination": (0.50, 2.20, "holy"), "severance": (0.36, 1.40, "void"), "whirl": (0.16, 1.62, "holy"), "descent": (1.02, 2.44, "gilt")}
SWEEP_AT = (0.0, 40.0, 0.0)
SWEEP_R = 128.0
SWEEP_RIM = 0.94
HELD = (0.52, 1.60)
HELD_AT = (1.0, -34.0, -6.0)
HELD_OUT = 8.0


def flat(*track):
    return [(t, v if isinstance(v, list) else [v, v, v]) for t, v in track]


def shake(t, a):
    return [(t + 0.05 * i, "lin", a * (-1) ** i) for i in range(4)]


def pulses():
    out = []
    for i, k in enumerate(NOTCHES):
        t = k / FPS
        rise = 4 * i / 7
        out.append((t - 0.15, "io", {"root": ((0, 0, 0), (0, -0.6, 0.4)), "body": (-20 - rise, 0, 0), "head": (-24, 0, 0), "jaw": (12, 0, 0), "@r": (18, 72 + rise, 34, 14), "@l": (18, 72 + rise, 34, 14), **CLAW}))
        out.append((t + 0.05, "out", {"root": ((0, 0, 0), (0, -2.2, -0.4)), "body": (-10 - rise, 0, 0), "head": (-16, 0, 0), "jaw": (26, 0, 0), "@r": (14, 58 + rise, 40, 4), "@l": (14, 58 + rise, 40, 4),
                                      **LEGS((-4, 0, 2), (8, 0, 0), (-2, 0, -2), (8, 0, 0)), **CLAW}))
    return out


def clips():
    step = {"rightLeg": (24, 0, 0), "rShin": (18, 0, 0), "leftLeg": (-34, 0, 0), "lShin": (30, 0, 0)}
    low = {"rightLeg": (-34, 0, 5), "rShin": (62, 0, 0), "leftLeg": (-24, 0, -5), "lShin": (56, 0, 0)}
    return {
        "extermination": clip(LONG["extermination"], [
            (0.0, "lin", {}),
            (0.25, "io", {"root": ((0, 0, 0), (0, -1, 0)), "waist": (0, 6, 0), "body": (16, 14, 0), "head": (4, -12, 0), "@r": (18, -40, 14, 44), "leftArm": (18, 0, -10), "lFore": (-30, 0, 0),
                          **LEGS((-10, 0, 0), (20, 0, 0), (-10, 0, 0), (20, 0, 0)), **GRIP}),
            (0.60, "out", {"root": ((0, 0, 0), (0, 0, 0.8)), "body": (-14, 8, 0), "head": (-14, -4, 0), "jaw": (10, 0, 0), "@r": (0, 92, 30, 8), "leftArm": (-6, 0, -30), "lFore": (-34, 0, -10), **CLAW, **GRIP}),
            (1.02, "lin", {"root": ((0, 0, 0), (0, 0, 1.4)), "body": (-20, 14, 0), "head": (-14, -10, 0), "jaw": (16, 0, 0), "@r": (0, 98, 28, 12), "leftArm": (-20, 0, -34), "lFore": (-40, 0, -10), **CLAW, **GRIP}),
            (1.15, "out", {"root": ((0, 0, 0), (0, -0.4, 2.2)), "waist": (0, 8, 0), "body": (-28, 20, 0), "head": (-6, -18, 0), "jaw": (22, 0, 0), "@r": (0, 122, 30, 34), "leftArm": (-50, 0, -30), "lFore": (-30, 0, 0),
                           **LEGS((10, 0, 0), (8, 0, 0), (-18, 0, 0), (12, 0, 0)), **CLAW, **GRIP}),
            (1.22, "lin", {"root": ((0, 0, 0), (0, -1.2, 0)), "waist": (2, 0, 0), "body": (-4, 4, 0), "head": (-6, -4, 0), "jaw": (30, 0, 0), "@r": (0, 62, 14, 14), "leftArm": (-20, 0, -34), "lFore": (-30, 0, 0),
                           **LEGS((16, 0, 0), (14, 0, 0), (-28, 0, 0), (24, 0, 0)), **CLAW, **GRIP}),
            (1.30, "in", {"root": ((0, 0, 0), (0, -4, -3.4)), "waist": (6, -8, 0), "body": (30, -16, 0), "head": (-24, 16, 0), "jaw": (32, 0, 0), "@r": (0, -17, 0, 2), "leftArm": (46, 0, -34), "lFore": (-24, 0, 0), **step, **CLAW, **GRIP}),
            (1.42, "out", {"root": ((0, 0, 0), (0, -4.6, -3.6)), "waist": (7, -10, 0), "body": (34, -18, 0), "head": (-26, 18, 0), "jaw": (30, 0, 0), "@r": (0, -19, 0, 2), "leftArm": (52, 0, -36), "lFore": (-26, 0, 0), **step, **CLAW, **GRIP}),
            (2.05, "lin", {"root": ((0, 0, 0), (0, -4.4, -3.6)), "waist": (7, -10, 0), "body": (32, -18, 0), "head": (-22, 18, 0), "jaw": (14, 0, 0), "@r": (0, -20, 0, 4), "leftArm": (44, 0, -30), "lFore": (-26, 0, 0), **step, **GRIP}),
            (3.0, "io", {})],
            extra={"saber": {"scale": flat((0, 0), (0.50, [0.1, 0, 0.1]), (0.58, [2.0, 0.12, 2.0]), (0.70, [1.5, 0.66, 1.5]), (0.86, [0.85, 1.04, 0.85]), (1.0, 1), (1.20, [1.15, 1.02, 1.15]),
                                             (1.30, [2.1, 1.02, 2.1]), (1.45, [1.2, 1, 1.2]), (1.85, [0.8, 1, 0.8]), (2.10, [0.12, 1.0, 0.12]), (2.18, [0, 1, 0]), (3.0, 0))}}),
        "severance": clip(LONG["severance"], [
            (0.0, "lin", {}),
            (0.36, "out", {"root": ((0, 0, 0), (0, -4, 0.8)), "waist": (4, -18, 0), "body": (20, -36, 0), "head": (-14, 46, 0), "@r": (-84, -14, 0, 62), "leftArm": (-46, 0, 30), "lFore": (-52, 0, 0),
                           **LEGS((18, 0, 0), (14, 0, 0), (-34, 0, 0), (46, 0, 0)), **GRIP, **FIST}),
            (0.74, "lin", {"root": ((0, 0, 0), (0, -5, 1.6)), "waist": (6, -24, 0), "body": (24, -44, 0), "head": (-16, 58, 0), "jaw": (6, 0, 0), "@r": (-104, -20, 0, 66), "leftArm": (-46, 0, 34), "lFore": (-56, 0, 0),
                           **LEGS((22, 0, 0), (16, 0, 0), (-40, 0, 0), (56, 0, 0)), **GRIP, **FIST}),
            (0.85, "in", {"root": ((0, 0, 0), (0, -3.6, -2.4)), "waist": (2, 0, 0), "body": (10, 2, 0), "head": (-6, 4, 0), "jaw": (28, 0, 0), "@r": (-12, 14, 0, 8), "leftArm": (0, 0, -20), "lFore": (-40, 0, 0),
                          **LEGS((28, 0, 0), (16, 0, 0), (-36, 0, 0), (34, 0, 0)), **GRIP, **FIST}),
            (0.93, "lin", {"root": ((0, 0, 0), (0, -3.2, -3.4)), "waist": (0, 16, 0), "body": (2, 34, 0), "head": (-4, -34, 0), "jaw": (32, 0, 0), "@r": (76, 34, 0, 2), "leftArm": (34, 0, -30), "lFore": (-36, 0, 0),
                           **LEGS((30, 0, 0), (18, 0, 0), (-36, 0, 0), (32, 0, 0)), **GRIP, **FIST}),
            (1.12, "out", {"root": ((0, 0, 0), (0, -3.2, -3.6)), "waist": (0, 20, 0), "body": (-2, 42, 0), "head": (-2, -44, 0), "jaw": (20, 0, 0), "@r": (106, 44, 0, 4), "leftArm": (40, 0, -34), "lFore": (-38, 0, 0),
                           **LEGS((30, 0, 0), (18, 0, 0), (-36, 0, 0), (32, 0, 0)), **GRIP, **FIST}),
            (1.60, "lin", {"root": ((0, 0, 0), (0, -3.0, -3.4)), "waist": (0, 19, 0), "body": (-2, 40, 0), "head": (-2, -42, 0), "jaw": (6, 0, 0), "@r": (104, 40, 0, 8), "leftArm": (36, 0, -30), "lFore": (-38, 0, 0),
                           **LEGS((28, 0, 0), (18, 0, 0), (-34, 0, 0), (32, 0, 0)), **GRIP}),
            (2.2, "io", {})],
            extra={"saber": {"scale": flat((0, 0), (0.36, [0.2, 0, 0.2]), (0.50, [1.0, 0.36, 1.0]), (0.62, [0.7, 0.42, 0.7]), (0.80, [1.0, 0.62, 1.0]), (0.86, [1.6, 0.86, 1.6]), (1.0, [1.3, 0.86, 1.3]), (1.12, [0.8, 0.7, 0.8]),
                                             (1.30, [0.1, 0.4, 0.1]), (1.38, 0), (2.2, 0))}}),
        "whirl": clip(LONG["whirl"], [
            (0.0, "lin", {}),
            (0.30, "out", {"root": ((0, 0, 0), (0, -4, 0)), "waist": (4, 16, 0), "body": (16, 30, 0), "head": (-12, -36, 0), "jaw": (8, 0, 0), "@r": (118, -6, 0, 24), "@l": (20, -20, 0, 50), **LEGS((-20, 0, 4), (40, 0, 0), (-16, 0, -4), (36, 0, 0)), **GRIP}),
            (0.42, "lin", {"root": ((0, 0, 0), (0, -4.6, 0)), "waist": (4, 20, 0), "body": (18, 36, 0), "head": (-14, -42, 0), "jaw": (10, 0, 0), "@r": (128, -8, 0, 26), "@l": (10, -20, 0, 54), **LEGS((-22, 0, 4), (44, 0, 0), (-18, 0, -4), (40, 0, 0)), **GRIP}),
            (0.55, "in", {"root": ((0, 0, 0), (0, -3, 0)), "waist": (0, 6, 0), "body": (8, 8, 0), "head": (-6, -6, 0), "jaw": (26, 0, 0), "@r": (92, 4, 0, 0), "@l": (92, 2, 0, 6), **LEGS((-14, 0, 8), (30, 0, 0), (-10, 0, -8), (26, 0, 0)), **GRIP, **CLAW}),
            (1.35, "lin", {"root": ((0, 0, 0), (0, -3.4, 0)), "waist": (0, 4, 0), "body": (8, 6, 0), "head": (-6, -4, 0), "jaw": (28, 0, 0), "@r": (90, 1, 0, 0), "@l": (96, 4, 0, 6), **LEGS((-16, 0, 8), (32, 0, 0), (-12, 0, -8), (28, 0, 0)), **GRIP, **CLAW}),
            (1.52, "out", {"root": ((0, 0, 0), (0, -4, 0)), "waist": (2, -14, 0), "body": (14, -30, 0), "head": (-10, 34, 0), "jaw": (14, 0, 0), "@r": (10, -10, 0, 10), "leftArm": (34, 0, -30), "lFore": (-30, 0, 0), **LEGS((-20, 0, 6), (40, 0, 0), (-16, 0, -6), (36, 0, 0)), **GRIP}),
            (2.0, "io", {})], spin=(0.45, 1.35, -720),
            extra={"saber": {"scale": flat((0, 0), (0.16, [0.1, 0, 0.1]), (0.30, [1.4, 0.42, 1.4]), (0.44, [0.95, 0.66, 0.95]), (0.55, [1.35, 0.88, 1.35]), (1.30, [1.25, 0.88, 1.25]), (1.48, [0.6, 0.7, 0.6]), (1.60, [0, 0.5, 0]), (2.0, 0))}}),
        "descent": clip(LONG["descent"], [
            (0.0, "lin", {}),
            (0.30, "out", {"root": ((0, 0, 0), (0, -9, 1)), "body": (40, 0, 0), "head": (-26, 0, 0), "jaw": (6, 0, 0), "rightArm": (46, 0, 14), "rFore": (-10, 0, 0), "leftArm": (46, 0, -14), "lFore": (-10, 0, 0), "@air": 0,
                           **LEGS((-52, 0, 4), (92, 0, 0), (-46, 0, -4), (88, 0, 0)), **FIST}),
            (0.40, "lin", {"root": ((0, 0, 0), (0, -10, 1)), "body": (44, 0, 0), "head": (-30, 0, 0), "jaw": (8, 0, 0), "rightArm": (52, 0, 14), "rFore": (-10, 0, 0), "leftArm": (52, 0, -14), "lFore": (-10, 0, 0), "@air": 0,
                           **LEGS((-54, 0, 4), (96, 0, 0), (-48, 0, -4), (92, 0, 0)), **FIST}),
            (0.50, "out", {"body": (-6, 0, 0), "head": (-20, 0, 0), "jaw": (24, 0, 0), "rightArm": (22, 0, 20), "rFore": (-6, 0, 0), "leftArm": (22, 0, -20), "lFore": (-6, 0, 0), "@air": 1,
                           **LEGS((14, 0, 0), (6, 0, 0), (4, 0, 0), (10, 0, 0)), **FIST}),
            (1.02, "lin", {"body": (-10, 6, 0), "head": (-4, -4, 0), "jaw": (10, 0, 0), "rightArm": (30, 0, 36), "rFore": (-24, 0, 0), "leftArm": (26, 0, -36), "lFore": (-24, 0, 0), "@air": 1,
                           **LEGS((-30, 0, 2), (50, 0, 0), (4, 0, -2), (40, 0, 0)), **GRIP}),
            (1.22, "io", {"waist": (0, 8, 0), "body": (-24, 16, 0), "head": (22, -18, 0), "jaw": (14, 0, 0), "@r": (0, 112, 30, 40), "leftArm": (-70, 0, -20), "lFore": (-10, 0, 0), "@air": 1,
                          **LEGS((-58, 0, 4), (86, 0, 0), (-10, 0, -2), (66, 0, 0)), **GRIP, **CLAW}),
            (1.48, "lin", {"waist": (0, 10, 0), "body": (-30, 20, 0), "head": (28, -22, 0), "jaw": (26, 0, 0), "@r": (0, 122, 32, 50), "leftArm": (-80, 0, -20), "lFore": (-6, 0, 0), "@air": 1,
                           **LEGS((-66, 0, 4), (92, 0, 0), (-14, 0, -2), (74, 0, 0)), **GRIP, **CLAW}),
            (1.60, "in", {"waist": (4, 0, 0), "body": (26, 0, 0), "head": (-22, 0, 0), "jaw": (34, 0, 0), "@r": (0, 10, 10, 8), "leftArm": (30, 0, -40), "lFore": (-24, 0, 0), "@air": 1,
                          **LEGS((-20, 0, 2), (40, 0, 0), (20, 0, -2), (30, 0, 0)), **GRIP, **CLAW}),
            (1.78, "lin", {"waist": (6, 0, 0), "body": (36, 0, 0), "head": (-30, 0, 0), "jaw": (36, 0, 0), "@r": (0, -62, 6, 2), "leftArm": (60, 0, -44), "lFore": (-24, 0, 0), "@air": 0.4,
                           **LEGS((-30, 0, 2), (46, 0, 0), (14, 0, -2), (30, 0, 0)), **GRIP, **CLAW}),
            (1.85, "lin", {"root": ((0, 0, 0), (0, -9, -1)), "waist": (8, -6, 0), "body": (48, -8, 0), "head": (-38, 10, 0), "jaw": (36, 0, 0), "@r": (0, -64, 4, 4), "leftArm": (70, 0, -40), "lFore": (-30, 0, 0), "@air": 0,
                           **LEGS((-60, 0, 6), (96, 0, 0), (-8, 0, -4), (76, 0, 0)), **GRIP, **CLAW}),
            (2.35, "lin", {"root": ((0, 0, 0), (0, -8.6, -1)), "waist": (8, -6, 0), "body": (44, -8, 0), "head": (-34, 10, 0), "jaw": (16, 0, 0), "@r": (0, -62, 4, 4), "leftArm": (62, 0, -36), "lFore": (-30, 0, 0), "@air": 0,
                           **LEGS((-56, 0, 6), (90, 0, 0), (-8, 0, -4), (72, 0, 0)), **GRIP}),
            (3.0, "io", {})],
            extra={"saber": {"scale": flat((0, 0), (1.02, [0.1, 0, 0.1]), (1.16, [1.6, 0.5, 1.6]), (1.36, [0.9, 0.72, 0.9]), (1.60, [1.2, 0.75, 1.2]), (1.80, [2.0, 0.75, 2.0]), (2.0, [1, 0.75, 1]), (2.30, [0.1, 0.75, 0.1]), (2.40, 0), (3.0, 0))}}),
        "uproot": clip(LONG["uproot"], [
            (0.0, "lin", {}),
            (0.32, "out", {"root": ((0, 0, 0), (0, -0.4, 1)), "waist": (0, -8, 0), "body": (-14, -22, 0), "head": (6, 22, 0), "jaw": (8, 0, 0), "@l": (8, 70, 34, 44), "rightArm": (14, 0, 20), "rFore": (-24, 0, 0), **LEGS((-4, 0, 0), (8, 0, 0), (-8, 0, 0), (10, 0, 0)), **CLAW}),
            (0.52, "in", {"root": ((0, 0, 0), (0, -9, -2)), "waist": (12, 10, 0), "body": (56, 24, 0), "head": (-34, -16, 0), "jaw": (20, 0, 0), "@l": (4, -78, 0, 4), "rightArm": (44, 0, 30), "rFore": (-30, 0, 0), **low, **CLAW}),
            (0.70, "lin", {"root": ((0, 0, 0), (0, -9.6, -2)), "waist": (12, 12, 0), "body": (58, 26, 0), "head": (-36, -18, 0), "jaw": (8, 0, 0), "@l": (4, -80, 0, 8), "rightArm": (36, 0, 34), "rFore": (-40, 0, 0), **low, **CLAW}),
            (0.98, "lin", {"root": ((0, 0, 0), (0, -7, -1)), "waist": (8, 6, 0), "body": (46, 18, 0), "head": (-30, -12, 0), "jaw": (22, 0, 0), "@l": (8, -72, 6, 14), "rightArm": (28, 0, 40), "rFore": (-46, 0, 0), **low, **CLAW}),
            (1.24, "back", {"root": ((0, 0, 0), (0, -0.6, 1)), "waist": (0, -6, 0), "body": (-18, -20, 0), "head": (-2, 18, 0), "jaw": (30, 0, 0), "@l": (4, 88, 40, 8), "rightArm": (-20, 0, 44), "rFore": (-40, 0, 0), **LEGS((-6, 0, 4), (12, 0, 0), (-6, 0, -4), (10, 0, 0)), **CLAW}),
            (1.44, "out", {"root": ((0, 0, 0), (0, -1.4, 2.4)), "waist": (0, -12, 0), "body": (-28, -34, 0), "head": (6, 34, 0), "jaw": (20, 0, 0), "@l": (4, 112, 42, 26), "rightArm": (-48, 0, 30), "rFore": (-20, 0, 0), **LEGS((-20, 0, 0), (26, 0, 0), (14, 0, 0), (6, 0, 0)), **CLAW}),
            (1.60, "in", {"root": ((0, 0, 0), (0, -2.6, -2.8)), "waist": (4, 8, 0), "body": (22, 20, 0), "head": (-18, -16, 0), "jaw": (34, 0, 0), "@l": (0, 34, 14, 2), "rightArm": (34, 0, 30), "rFore": (-24, 0, 0), **LEGS((-34, 0, 0), (36, 0, 0), (26, 0, 0), (14, 0, 0)), **CLAW}),
            (1.72, "lin", {"root": ((0, 0, 0), (0, -4, -3.4)), "waist": (6, 14, 0), "body": (34, 34, 0), "head": (-26, -30, 0), "jaw": (28, 0, 0), "@l": (-24, -36, 0, 4), "rightArm": (50, 0, 30), "rFore": (-26, 0, 0), **LEGS((-38, 0, 0), (42, 0, 0), (28, 0, 0), (16, 0, 0)), **CLAW}),
            (2.05, "out", {"root": ((0, 0, 0), (0, -4, -3.4)), "waist": (6, 15, 0), "body": (35, 36, 0), "head": (-26, -32, 0), "jaw": (12, 0, 0), "@l": (-30, -46, 0, 8), "rightArm": (50, 0, 30), "rFore": (-26, 0, 0), **LEGS((-38, 0, 0), (42, 0, 0), (28, 0, 0), (16, 0, 0))}),
            (2.8, "io", {})],
            extra={"boulder": {"scale": flat((0, 0), (0.52, 0.5), (0.95, 0.80), (1.10, 1.32), (1.60, 1.32), (1.61, 0), (2.8, 0)), "position": [(0, [0, 0, 0]), (0.70, [0, 0, 0]), (1.10, [0, -HELD_OUT, 0]), (2.8, [0, -HELD_OUT, 0])], "rotation": [(0, [0, 0, 0]), (0.98, [0, 0, 0]), (1.24, [30, 20, -20]), (1.60, [-40, 20, 0]), (2.8, [0, 0, 0])]}}),
        "judgement": clip(LONG["judgement"], [
            (0.0, "lin", {}),
            (0.45, "io", {"root": ((0, 0, 0), (0, -4, 0)), "body": (34, 0, 0), "head": (24, 0, 0), "@r": (-30, -34, 0, 70), "@l": (-30, -34, 0, 70), **LEGS((-26, 0, 2), (46, 0, 0), (-20, 0, -2), (42, 0, 0)), **CLAW}),
            (0.90, "back", {"root": ((0, 0, 0), (0, -0.4, 0.6)), "body": (-20, 0, 0), "head": (-26, 0, 0), "jaw": (30, 0, 0), "@r": (18, 72, 34, 12), "@l": (18, 72, 34, 12), **CLAW}),
            *pulses(),
            (5.40, "io", {"root": ((0, 0, 0), (0, -0.2, 1.4)), "body": (-32, 0, 0), "head": (-22, 0, 0), "jaw": (36, 0, 0), "@r": (8, 100, 34, 20), "@l": (8, 100, 34, 20), **LEGS((4, 0, 3), (0, 0, 0), (4, 0, -3), (0, 0, 0)), **CLAW}),
            (5.72, "lin", {"root": ((0, 0, 0), (0, -0.2, 1.8)), "body": (-35, 0, 0), "head": (-22, 0, 0), "jaw": (40, 0, 0), "@r": (8, 106, 34, 26), "@l": (8, 106, 34, 26), **LEGS((4, 0, 3), (0, 0, 0), (4, 0, -3), (0, 0, 0)), **CLAW}),
            (5.90, "in", {"root": ((0, 0, 0), (0, -8, -2)), "waist": (8, 0, 0), "body": (42, 0, 0), "head": (-30, 0, 0), "jaw": (38, 0, 0), "@r": (24, -44, 0, 4), "@l": (24, -44, 0, 4), **low, **CLAW}),
            (6.40, "lin", {"root": ((0, 0, 0), (0, -7.6, -2)), "waist": (8, 0, 0), "body": (38, 0, 0), "head": (-26, 0, 0), "jaw": (12, 0, 0), "@r": (24, -46, 0, 6), "@l": (24, -46, 0, 6), **low}),
            (7.0, "io", {})]),
        "adapt": clip(LONG["adapt"], [
            (0.0, "lin", {}),
            (0.34, "out", {"root": ((0, 0, 0), (0, -3, 0.6)), "body": (26, 0, 0), "head": (24, 0, 0), "@r": (-34, -46, 0, 74), "@l": (-34, -46, 0, 74), **LEGS((-20, 0, 2), (36, 0, 0), (-14, 0, -2), (32, 0, 0)), **FIST}),
            (0.48, "lin", {"root": ((0, 0, 0), (0, -3.6, 0.6)), "body": (30, 0, 0), "head": (28, 0, 0), "@r": (-38, -48, 0, 78), "@l": (-38, -48, 0, 78), **LEGS((-22, 0, 2), (40, 0, 0), (-16, 0, -2), (36, 0, 0)), **FIST}),
            (0.62, "back", {"root": ((0, 0, 0), (0, -0.4, 0)), "body": (-24, 0, 0), "head": (-22, 0, 0), "jaw": (30, 0, 0), "@r": (62, -34, 0, 22), "@l": (62, -34, 0, 22), **CLAW}),
            (1.20, "lin", {"root": ((0, 0, 0), (0, -0.4, 0)), "body": (-26, 0, 0), "head": (-24, 0, 0), "jaw": (22, 0, 0), "@r": (66, -30, 0, 24), "@l": (66, -30, 0, 24), **CLAW}),
            (1.8, "io", {})]),
    }


def poses(lib, name, tick):
    from mahoraga_anims import plus, stance
    base = stance()
    rot, pos = {b: v[0] for b, v in base.items()}, {b: v[1] for b, v in base.items()}
    r, p = {}, {}
    for b, ch in lib[name]["bones"].items():
        for kind, out in (("rotation", r), ("position", p)):
            if kind in ch and b in RIG:
                out[b] = at(ch[kind], tick / FPS)
    return plus(rot, r), plus(pos, p)


def at(track, t):
    val = lambda v, k: v[k] if isinstance(v, dict) else v
    keys = [(float(k), v) for k, v in track.items()]
    if t <= keys[0][0]:
        return tuple(val(keys[0][1], "post"))
    for (a, x), (b, y) in zip(keys, keys[1:]):
        if a <= t < b:
            return tuple(i + (j - i) * (t - a) / (b - a) for i, j in zip(val(x, "post"), val(y, "pre")))
    return tuple(val(keys[-1][1], "post"))


def spot(lib, name, tick, bone, point):
    rot, pos = poses(lib, name, tick)
    m, t = chain(bone, rot, pos)
    p = turn(m, point)
    x, y, z = (p[i] + t[i] for i in range(3))
    k = SCALE / 16
    return [num(round(-z * k, 3)), num(round(-x * k, 3)), num(round(y * k, 3))]


def length(lib, name, t):
    track = lib[name]["bones"]["saber"]["scale"]
    return at(track, t)[1]


def blade(lib, name, t):
    rot, pos = poses(lib, name, t * FPS)
    m, k = chain("blade", rot, pos)
    grip = RIG["blade"][1]
    put = lambda p: tuple(v + w for v, w in zip(turn(m, p), k))
    tip = put((grip[0], grip[1] - 4 - BLADE * length(lib, name, t), grip[2]))
    if name == "whirl":
        return (0.0, put(grip)[1], 0.0), tip
    m, k = chain("rightArm", rot, pos)
    return tuple(v + w for v, w in zip(turn(m, RIG["rightArm"][1]), k)), tip


def unit(v):
    n = math.sqrt(sum(x * x for x in v)) or 1.0
    return tuple(x / n for x in v)


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def arcs(lib):
    for name, (start, stop, gone, _) in SWEEPS.items():
        tracks = {"rotation": {}, "position": {}, "scale": {}}
        way = lambda t: unit(tuple(b - a for a, b in zip(*blade(lib, name, t))))
        was, axis = (0, 0, 0), (0, 1, 0)
        n = int(round((stop - start) * 60))
        for i in range(n + 1):
            t = start + (stop - start) * i / n
            c, tip = blade(lib, name, t)
            lead = way(t)
            turned = cross(way(t - 0.035), way(t + 0.02))
            if sum(v * v for v in turned) > 1e-3:
                axis = unit(turned)
            ahead = unit(cross(axis, lead))
            x = tuple(-v for v in ahead)
            y = cross(lead, x)
            was = near(euler(tuple(zip(x, y, lead))), was)
            k = str(num(round(t, 4)))
            size = math.dist(c, tip) / (SWEEP_R * SWEEP_RIM)
            tracks["rotation"][k] = [num(round(v, 2)) for v in was]
            tracks["position"][k] = [num(round(v, 2)) for v in (SWEEP_AT[0] - c[0], c[1] - SWEEP_AT[1], c[2] - SWEEP_AT[2])]
            tracks["scale"][k] = [num(round(size, 3))] * 3
        k = str(num(gone))
        for ch in tracks.values():
            ch[k] = list(ch.values())[-1]
        tracks["scale"][k] = [num(round(size * 1.12, 3))] * 3
        lib[name]["bones"]["sweep"] = tracks


def data(lib):
    grip = RIG["blade"][1]
    tip = lambda n, tick, k: spot(lib, n, tick, "blade", (grip[0], grip[1] - 4 - BLADE * k, grip[2]))
    hand = lambda n, tick, k=0: spot(lib, n, tick, "rFore", (grip[0], grip[1] - 6, grip[2]))
    wrist = RIG["lHand"][1]
    rock = (wrist[0] + HELD_AT[0], wrist[1] + HELD_AT[1] - HELD_OUT, wrist[2] + HELD_AT[2])
    reach = {"extermination": (10, 42, None), "severance": (7, 24, None), "whirl": (3, 30, None), "descent": (20, 44, None)}
    return {
        "CASTS": list(CASTS), "LONG": {n: int(round(v * FPS)) for n, v in LONG.items()}, "NOTCHES": NOTCHES,
        "TIPS": {n: {"from": a, "tip": [tip(n, t, k or max(0.1, length(lib, n, t / FPS))) for t in range(a, b + 1)], "grip": [hand(n, t) for t in range(a, b + 1)]} for n, (a, b, k) in reach.items()},
        "PLUNGE": spot(lib, "uproot", 11, "lFore", rock), "RELEASE": spot(lib, "uproot", 32, "lFore", rock),
        "PALMS": [spot(lib, "judgement", 40, f, (RIG[f][1][0], RIG[f][1][1] - 8, RIG[f][1][2])) for f in ("rFore", "lFore")],
    }


def write_data(lib):
    path = BP / "scripts" / "mahoraga_data.js"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(f"export const {k} = {json.dumps(v, separators=(',', ':'))};\n" for k, v in data(lib).items()))


def window(table):
    return " || ".join(f"(v.cast == {CASTS.index(n) + 1} && v.t > {a:g} && v.t < {b:g})" for n, (a, b) in table.items())


SHOWS = {
    "saber": window({n: (a, b) for n, (a, b, _) in SABER.items()}),
    "sweep": window({n: (a, c) for n, (a, _, c, _) in SWEEPS.items()}),
    "boulder": window({"uproot": HELD}),
}
SKILL_PRE = [
    f"v.now = q.property('{NS}:cast');",
    "v.t = v.now != v.cast ? 0 : v.t + q.delta_time;",
    "v.cast = v.now;",
    "v.calm = math.lerp(v.calm, v.cast > 0 ? 0 : 1, math.min(1, q.delta_time * 8));",
]
SKILL_INIT = ["v.now = 0;", "v.t = 0;", "v.cast = 0;", "v.calm = 1;"]


def controller(prefix):
    states = {"none": {"transitions": [{n: f"v.cast == {i + 1}"} for i, n in enumerate(CASTS)], "blend_transition": 0.2}}
    for i, n in enumerate(CASTS):
        states[n] = {"animations": [n], "transitions": [{"none": f"v.cast != {i + 1}"}], "blend_transition": 0.12}
    return {f"{prefix}.cast": {"initial_state": "none", "states": states}}
