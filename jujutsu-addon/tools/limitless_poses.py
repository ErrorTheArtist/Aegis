#!/usr/bin/env python3
import argparse
import math

import numpy as np

import film_poses as FM
import gen_book as GB
import gen_wheel as GW
import limitless_plan as LP
import view as V
from sculpt import RP, euler, wjson

AT = {n: s["beats"] for n, s in LP.SKILLS.items()}
LONG = {n: s["long"] for n, s in LP.SKILLS.items()}
B, R, H, U = AT["lapse_blue"], AT["reversal_red"], AT["hollow_purple"], AT["unlimited_void"]
GUIDE = {"rightArm": (-90, -4, 0), "leftArm": (16, 0, -14), "head": (0, 0, 0), "body": (0, 12, 0), "waist": (3, 0, 0)}
SHOVE = {"rightArm": (-91, -2, 0), "leftArm": (34, 0, -24), "body": (0, 22, 0), "waist": (9, 0, 0), "head": (-6, 0, 0), "rightLeg": (26, 0, 4), "leftLeg": (-30, 0, -4), "drop": -1.5}
SIGN = {"rightArm": (-124, -34, 0), "leftArm": (6, 0, -8), "head": (4, 0, 0), "waist": (2, 0, 0), "rightLeg": (0, 0, 3), "leftLeg": (0, 0, -3), "drop": -0.1}
KEYS = {
    "infinity": [
        (0.00, {}),
        (0.12, {"rightArm": (-48, 14, 18), "body": (0, -6, 0), "waist": (3, 0, 0), "head": (2, 0, 0)}),
        (0.25, {"rightArm": (-94, -2, 0), "leftArm": (4, 0, -8), "body": (0, 10, 0), "waist": (-2, 0, 0), "head": (-3, 0, 0)}),
        (0.50, {"rightArm": (-95, -2, 0), "leftArm": (4, 0, -8), "body": (0, 10, 0), "waist": (-2, 0, 0), "head": (-3, 0, 0)}),
        (0.70, {}),
    ],
    "blue_step": [
        (0.00, {}),
        (0.10, {"rightArm": (34, 0, 26), "leftArm": (34, 0, -26), "waist": (22, 0, 0), "head": (-14, 0, 0), "rightLeg": (-30, 0, 2), "leftLeg": (34, 0, -2), "drop": -1.6}),
        (0.20, {"rightArm": (52, 0, 18), "leftArm": (52, 0, -18), "waist": (30, 0, 0), "head": (-22, 0, 0), "rightLeg": (-38, 0, 2), "leftLeg": (42, 0, -2), "drop": -2.2}),
        (0.35, {"rightArm": (-18, 0, 40), "leftArm": (-18, 0, -40), "waist": (-4, 0, 0), "head": (2, 0, 0), "rightLeg": (10, 0, 5), "leftLeg": (-12, 0, -5), "drop": -0.8}),
        (0.55, {}),
    ],
    "lapse_blue": [
        (0.00, {}),
        (0.15, {"rightArm": (-40, 16, 24), "leftArm": (6, 0, -10), "body": (0, -14, 0), "waist": (4, 0, 0)}),
        (B["born"], GUIDE),
        (B["crush"] - 0.10, GUIDE),
        (B["crush"], {**GUIDE, "rightArm": (-104, 8, 0), "body": (0, 4, 0), "waist": (-2, 0, 0)}),
        (B["crush"] + 0.15, {**GUIDE, "rightArm": (-58, -22, 0), "body": (0, 20, 0), "waist": (8, 0, 0)}),
        (LONG["lapse_blue"], {}),
    ],
    "reversal_red": [
        (0.00, {}),
        (0.20, {"rightArm": (-66, 34, 18), "leftArm": (-30, 0, -10), "body": (0, -26, 0), "waist": (4, 0, 0), "head": (0, 6, 0), "rightLeg": (-14, 0, 3), "leftLeg": (14, 0, -3), "drop": -0.4}),
        (R["fire"] - 0.10, {"rightArm": (-60, 42, 24), "leftArm": (-38, 0, -10), "body": (0, -32, 0), "waist": (6, 0, 0), "head": (0, 8, 0), "rightLeg": (-18, 0, 3), "leftLeg": (18, 0, -3), "drop": -0.7}),
        (R["fire"], SHOVE),
        (0.90, {**SHOVE, "rightArm": (-88, -2, 0), "waist": (7, 0, 0)}),
        (LONG["reversal_red"], {}),
    ],
    "hollow_purple": [
        (0.00, {}),
        (H["blue"], {"leftArm": (-24, 0, -88), "rightArm": (4, 0, 8), "head": (0, 20, 0), "body": (0, 6, 0), "rightLeg": (0, 0, 5), "leftLeg": (0, 0, -5), "drop": -0.2}),
        (H["red"], {"leftArm": (-26, 0, -90), "rightArm": (-26, 0, 90), "head": (-4, -8, 0), "rightLeg": (0, 0, 6), "leftLeg": (0, 0, -6), "drop": -0.3}),
        (H["join"], {"leftArm": (-28, 0, -92), "rightArm": (-28, 0, 92), "head": (-6, 0, 0), "waist": (-4, 0, 0), "rightLeg": (0, 0, 7), "leftLeg": (0, 0, -7), "drop": -0.4}),
        (H["one"], {"leftArm": (-88, 24, 0), "rightArm": (-88, -24, 0), "head": (2, 0, 0), "waist": (6, 0, 0), "rightLeg": (12, 0, 5), "leftLeg": (-14, 0, -5), "drop": -0.6}),
        (H["fire"] - 0.15, {"leftArm": (-92, 14, 0), "rightArm": (-62, 40, 14), "head": (2, 6, 0), "body": (0, -28, 0), "waist": (4, 0, 0), "rightLeg": (-16, 0, 5), "leftLeg": (18, 0, -5), "drop": -0.8}),
        (H["fire"], SHOVE),
        (2.70, {**SHOVE, "waist": (6, 0, 0)}),
        (LONG["hollow_purple"], {}),
    ],
    "unlimited_void": [
        (0.00, {}),
        (0.15, {"rightArm": (-70, -8, 10), "head": (6, 0, 0)}),
        (U["sign"], SIGN),
        (U["open"] - 0.05, {**SIGN, "rightArm": (-126, -35, 0), "head": (8, 0, 0)}),
        (U["open"], {**SIGN, "rightArm": (-120, -32, 0), "head": (-3, 0, 0), "waist": (-3, 0, 0)}),
        (1.65, {**SIGN, "rightArm": (-120, -32, 0), "head": (-3, 0, 0), "waist": (-3, 0, 0)}),
        (LONG["unlimited_void"], {}),
    ],
}
FAST = {"infinity": {0.25}, "blue_step": {0.10, 0.20}, "lapse_blue": {B["born"], B["crush"], B["crush"] + 0.15}, "reversal_red": {0.20, R["fire"]},
        "hollow_purple": {H["blue"], H["red"], H["fire"]}, "unlimited_void": {U["sign"], U["open"]}}
AIMED = {"infinity": (0.12, 0.25, 0.50, 0.70), "lapse_blue": (0.15, B["born"], B["crush"], B["crush"] + 0.15), "reversal_red": (R["fire"] - 0.10, R["fire"], 0.90, LONG["reversal_red"]),
         "hollow_purple": (H["fire"] - 0.15, H["fire"], 2.70, LONG["hollow_purple"])}
SHAKES = {"lapse_blue": (B["born"], B["crush"], 1.0), "reversal_red": (0.20, R["fire"] - 0.05, 1.6), "hollow_purple": (H["blue"], H["fire"] - 0.05, 1.2), "unlimited_void": (U["sign"], U["open"], 0.9)}

for book, more in ((KEYS, FM.KEYS), (LONG, FM.LONG), (FAST, FM.FAST), (SHAKES, FM.SHAKES)):
    book.update(more)

RESTS = {"rightArm": (np.array(GB.ARM_ROT, float), np.array(GB.ARM_POS, float), np.array((-5.0, 22.0, 0.0)), np.array((-6.0, 12.0, 0.0))),
         "leftArm": (np.zeros(3), np.zeros(3), np.array((5.0, 22.0, 0.0)), np.array((6.0, 12.0, 0.0)))}
PALM = ((3.6, -2.6, 24.0), (0.6, -0.4, 44.0))
TOUCH = ((2.6, -3.4, 21.0), (0.4, 1.0, 32.0))
left = lambda k: tuple((-x, y, z) for x, y, z in k)
FP = {
    "infinity": {"rightArm": [(0.0, None), (0.12, ((9.0, -6.0, 15.0), (6.0, 6.0, 19.0))), (0.25, ((5.4, -0.6, 21.0), (4.2, 11.0, 24.0))), (0.50, ((5.4, -0.4, 21.0), (4.2, 11.2, 24.0))), (0.70, None)]},
    "blue_step": {"rightArm": [(0.0, None), (0.10, ((9.0, -9.0, 15.0), (4.0, -8.0, 26.0))), (0.20, ((4.0, -4.4, 24.0), (0.0, -2.0, 38.0))), (0.35, ((8.0, -7.0, 17.0), (4.0, -3.0, 28.0))), (0.55, None)]},
    "lapse_blue": {"rightArm": [(0.0, None), (0.15, ((8.0, -6.0, 15.0), (5.0, 0.0, 26.0))), (B["born"], PALM), (B["crush"] - 0.10, PALM), (B["crush"], ((4.4, -2.0, 21.0), (2.0, 5.0, 32.0))),
                                (B["crush"] + 0.15, ((4.0, -5.0, 17.0), (0.0, -2.0, 25.0))), (LONG["lapse_blue"], None)]},
    "reversal_red": {"rightArm": [(0.0, None), (0.20, ((8.0, -3.4, 15.0), (3.0, 1.0, 24.0))), (R["fire"] - 0.10, ((8.8, -3.4, 13.0), (3.4, 0.6, 22.0))), (R["fire"], ((3.2, -2.6, 26.0), (0.6, -0.4, 46.0))),
                                  (0.90, ((3.6, -3.0, 24.0), (0.8, -0.8, 44.0))), (LONG["reversal_red"], None)]},
    "hollow_purple": {
        "leftArm": [(0.0, None), (H["blue"], left(((10.0, -5.0, 21.0), (8.0, 2.0, 32.0)))), (H["join"], left(((10.4, -4.6, 21.0), (8.6, 2.6, 32.0)))), (H["one"], left(TOUCH)), (H["fire"] - 0.15, left(TOUCH)),
                    (H["fire"], left(((9.0, -9.0, 14.0), (8.0, -14.0, 20.0)))), (2.70, left(((10.0, -12.0, 12.0), (9.0, -18.0, 16.0)))), (LONG["hollow_purple"], None)],
        "rightArm": [(0.0, None), (H["blue"], ((10.0, -9.0, 15.0), (8.0, -4.0, 26.0))), (H["red"], ((10.0, -5.0, 21.0), (8.0, 2.0, 32.0))), (H["join"], ((10.4, -4.6, 21.0), (8.6, 2.6, 32.0))), (H["one"], TOUCH),
                     (H["fire"] - 0.15, ((7.6, -4.0, 14.0), (3.0, 0.0, 26.0))), (H["fire"], PALM), (2.70, PALM), (LONG["hollow_purple"], None)]},
    "unlimited_void": {"rightArm": [(0.0, None), (0.15, ((7.0, -6.0, 15.0), (5.0, 4.0, 19.0))), (U["sign"], ((2.6, -2.2, 18.0), (0.8, 9.0, 20.4))), (U["open"] - 0.05, ((2.4, -2.0, 17.6), (0.6, 9.0, 20.0))),
                                    (U["open"], ((2.6, -1.4, 19.0), (0.8, 10.0, 21.4))), (1.65, ((2.6, -1.4, 19.0), (0.8, 10.0, 21.4))), (LONG["unlimited_void"], None)]},
}


def trembling(name):
    a, b, k = SHAKES.get(name, (0, 0, 0))

    def f(t):
        s = k if a < t < b else 0.0
        p, q = s * math.sin(t * 61), s * math.sin(t * 53 + 1)
        return {"rightArm": (p, 0, q), "leftArm": (q, 0, -p) if name in ("hollow_purple", "unlimited_void", "void_raise", "void_master") else (0, 0, 0)}
    return f


def aim_at(name, t):
    if name not in AIMED:
        return 0.0
    a, b, c, d = AIMED[name]
    return max(0.0, min(1.0, (t - a) / (b - a), (d - t) / (d - c)))


def third(name):
    parts, root = GW.baked(KEYS[name], LONG[name], fast=FAST[name], quiver=trembling(name))
    bones = {"root": {"position": root}}
    for n, ch in parts.items():
        if not any(n in k for _, k in KEYS[name]):
            continue
        rot = {t: GW.over(v) for t, v in ch.items()}
        if n == "rightArm":
            for t, v in rot.items():
                k = round(aim_at(name, float(t)), 3)
                if k:
                    v[0] += f" + q.target_x_rotation * {k}"
                    v[1] += f" + q.target_y_rotation * {k}"
        if n == "head":
            rot = {t: [round(a, 2) for a in v] for t, v in ch.items()}
        bones[n] = {"rotation": rot}
    return bones


def first(name, arm):
    keys = FP[name][arm]
    rest, away, pivot, fist = RESTS[arm]
    spots, was = [], rest
    for t, k in keys:
        if k is None:
            spots.append((t, np.zeros(3), np.zeros(3)))
            was = rest
            continue
        m, p = GW.view_arm(*k)
        e = np.array(euler(m), float)
        e += 360 * np.round((was - e) / 360)
        was = e
        move = p - m @ (fist - pivot) - pivot - away
        spots.append((t, e - rest, np.array((-move[0], move[1], move[2]))))
    a, b, much = SHAKES.get(name, (0, 0, 0))
    rot, pos = {}, {}
    for i in range(LP.ticks(LONG[name]) + 1):
        t = i / 20
        (t0, r0, p0), (t1, r1, p1) = next(((q, r) for q, r in zip(spots, spots[1:]) if q[0] <= t <= r[0] + 1e-9), (spots[-1], spots[-1]))
        u = GW.ease((t - t0) / (t1 - t0), t1 in FAST[name]) if t1 > t0 else 1.0
        s = 0.10 * much * math.sin(t * 61 + (1 if arm == "leftArm" else 0)) if a < t < b else 0.0
        rot[f"{t:.2f}"] = [round(float(v), 2) for v in r0 + (r1 - r0) * u]
        pos[f"{t:.2f}"] = [round(float(v) + s, 3) for v in p0 + (p1 - p0) * u]
    return {"rotation": rot, "position": pos}


def poses():
    out = {}
    for n in KEYS:
        out[f"{GW.BODY}.{n}"] = {"animation_length": LONG[n], "blend_weight": GW.THIRD, "bones": third(n)}
        if n not in FP:
            continue
        out[f"{GW.BODY}.{n}.fp"] = {"animation_length": LONG[n], "blend_weight": GW.FIRST, "bones": {arm: first(n, arm) for arm in FP[n]}}
    return out


def write():
    wjson(RP / "animations" / "player_limitless.animation.json", {"format_version": "1.8.0", "animations": poses()}, compact=True)


LIB = {}


def library():
    if not LIB:
        LIB.update(GW.plain(poses()))
    return LIB


def body(name, t, look=(0.0, 0.0)):
    env = V.Env({"_q_life_time": t, "_q_anim_time": t, "_q_target_x_rotation": look[0], "_q_target_y_rotation": look[1]})
    faces, _ = GW.figure(False, V.pose([(library()[f"{GW.BODY}.{name}"], t, 1.0)], env))
    return faces


def hands(name, t):
    env = V.Env({"_q_life_time": t, "_q_anim_time": t})
    rest = {"bones": {"rightArm": {"rotation": list(GB.ARM_ROT), "position": [-GB.ARM_POS[0], GB.ARM_POS[1], GB.ARM_POS[2]]}}}
    clips = [(rest, 0, 1.0)]
    if name:
        clips.append((library()[f"{GW.BODY}.{name}.fp"], t, 1.0))
    return GW.arms(V.pose(clips, env))


def preview(path):
    frames = []
    eye = (0, GB.EYE / 16, 0)
    ahead = V.Camera(eye, (0, eye[1], -1), 300, 260, 70)
    for n, s in LP.SKILLS.items():
        moments = sorted({*(round(t, 2) for t, _ in KEYS[n][1:-1])})[:7]
        for t in moments:
            frames.append((V.render(V.Camera((-2.6, 1.9, -3.4), (0, 1.0, -0.2), 300, 260, 42), body(n, t), ss=2), f"{n} {t:.2f}"))
        frames += [(frames[-1][0].copy().point(lambda v: 24), "")] * (7 - len(moments))
        for t in moments:
            frames.append((V.render(ahead, hands(n, t), ss=2), f"{n} {t:.2f} first person"))
        frames += [(frames[-1][0].copy().point(lambda v: 24), "")] * (7 - len(moments))
    V.sheet(frames, 7).save(path)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    a = ap.parse_args()
    write()
    if a.preview:
        preview(a.preview)
