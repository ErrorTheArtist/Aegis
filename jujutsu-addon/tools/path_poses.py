import argparse
import math

import gen_wheel as GW
import view as V
from sculpt import RP, wjson

LONG, BEAT, STANCE = 4.2, 1.55, 2.75
FAST = {BEAT}
KEYS = {
    "sorcerer": [
        (0.00, {"drop": 0}),
        (0.45, {"rightArm": (-72, -38, 0), "leftArm": (-72, 38, 0), "head": (24, 0, 0), "waist": (4, 0, 0), "rightLeg": (0, 0, 2), "leftLeg": (0, 0, -2), "drop": -0.1}),
        (1.40, {"rightArm": (-82, -40, 0), "leftArm": (-82, 40, 0), "head": (14, 0, 0), "waist": (2, 0, 0), "rightLeg": (0, 0, 3), "leftLeg": (0, 0, -3), "drop": -0.1}),
        (BEAT, {"rightArm": (24, 0, 46), "leftArm": (24, 0, -46), "head": (-24, 0, 0), "waist": (-10, 0, 0), "rightLeg": (-6, 0, 11), "leftLeg": (8, 0, -11), "drop": -0.3}),
        (2.35, {"rightArm": (18, 0, 38), "leftArm": (18, 0, -38), "head": (-16, 0, 0), "waist": (-7, 0, 0), "rightLeg": (-5, 0, 10), "leftLeg": (7, 0, -10), "drop": -0.3}),
        (STANCE, {"rightArm": (-44, 16, 14), "leftArm": (-86, 10, 0), "head": (-2, 22, 0), "waist": (8, 0, 0), "body": (0, -26, 0), "rightLeg": (27, 0, 5), "leftLeg": (-29, 0, -5), "drop": -1.4}),
        (3.80, {"rightArm": (-46, 16, 14), "leftArm": (-88, 10, 0), "head": (-2, 22, 0), "waist": (9, 0, 0), "body": (0, -27, 0), "rightLeg": (28, 0, 5), "leftLeg": (-30, 0, -5), "drop": -1.5}),
        (LONG, {"drop": 0}),
    ],
    "curse": [
        (0.00, {"drop": 0}),
        (0.40, {"rightArm": (-148, -16, 0), "leftArm": (-148, 16, 0), "head": (30, 0, 0), "waist": (30, 0, 0), "rightLeg": (-12, 0, 5), "leftLeg": (10, 0, -5), "drop": -0.5}),
        (1.40, {"rightArm": (-156, -20, 0), "leftArm": (-156, 20, 0), "head": (36, 0, 0), "waist": (42, 0, 0), "rightLeg": (-16, 0, 7), "leftLeg": (14, 0, -7), "drop": -0.8}),
        (BEAT, {"rightArm": (-18, 0, 96), "leftArm": (-18, 0, -96), "head": (-38, 0, 0), "waist": (-22, 0, 0), "rightLeg": (-8, 0, 13), "leftLeg": (8, 0, -13), "drop": -0.4}),
        (2.40, {"rightArm": (-10, 0, 104), "leftArm": (-10, 0, -104), "head": (-42, 0, 0), "waist": (-26, 0, 0), "rightLeg": (-10, 0, 13), "leftLeg": (10, 0, -13), "drop": -0.4}),
        (STANCE + 0.1, {"rightArm": (-62, 0, 30), "leftArm": (-30, 0, -34), "head": (-34, 8, 0), "waist": (44, 0, 0), "body": (0, 10, 0), "rightLeg": (30, 0, 10), "leftLeg": (-34, 0, -10), "drop": -2.0}),
        (3.80, {"rightArm": (-66, 0, 32), "leftArm": (-34, 0, -36), "head": (-36, 8, 0), "waist": (46, 0, 0), "body": (0, 10, 0), "rightLeg": (31, 0, 10), "leftLeg": (-35, 0, -10), "drop": -2.1}),
        (LONG, {"drop": 0}),
    ],
    "gojo": [
        (0.00, {"drop": 0}),
        (0.45, {"rightArm": (-132, -34, 0), "leftArm": (4, 0, -6), "head": (20, 0, 0), "waist": (3, 0, 0), "rightLeg": (0, 0, 2), "leftLeg": (0, 0, -2), "drop": -0.1}),
        (1.40, {"rightArm": (-138, -36, 0), "leftArm": (6, 0, -8), "head": (26, 0, 0), "waist": (5, 0, 0), "rightLeg": (0, 0, 3), "leftLeg": (0, 0, -3), "drop": -0.1}),
        (BEAT, {"rightArm": (-38, 20, 78), "leftArm": (14, 0, -30), "head": (-16, 0, 0), "waist": (-7, 0, 0), "rightLeg": (-5, 0, 8), "leftLeg": (6, 0, -8), "drop": -0.2}),
        (2.35, {"rightArm": (-30, 16, 70), "leftArm": (12, 0, -26), "head": (-12, 0, 0), "waist": (-5, 0, 0), "rightLeg": (-4, 0, 8), "leftLeg": (5, 0, -8), "drop": -0.2}),
        (STANCE, {"rightArm": (-104, -8, 0), "leftArm": (10, 0, -12), "head": (-4, 14, 0), "waist": (2, 0, 0), "body": (0, -14, 0), "rightLeg": (12, 0, 4), "leftLeg": (-14, 0, -4), "drop": -0.35}),
        (3.80, {"rightArm": (-108, -8, 0), "leftArm": (12, 0, -13), "head": (-5, 14, 0), "waist": (2, 0, 0), "body": (0, -15, 0), "rightLeg": (12, 0, 4), "leftLeg": (-14, 0, -4), "drop": -0.35}),
        (LONG, {"drop": 0}),
    ],
}


def quiver(which):
    def f(t):
        k = (2.6 if which == "curse" else 1.1) * min(1.0, t / 1.2) if 0.35 < t < 1.45 else (2.2 if which == "curse" else 1.0) if BEAT < t < 2.35 else 0.0
        a, b = k * math.sin(t * 63), k * math.sin(t * 57 + 1)
        return {"rightArm": (a, 0, b), "leftArm": (b, 0, -a), "head": (0, 0, a * 0.6 if which == "curse" else 0)}
    return f


def poses():
    out = {}
    for which, keys in KEYS.items():
        parts, root = GW.baked(keys, LONG, fast=FAST, quiver=quiver(which))
        out[f"{GW.BODY}.vow_{which}"] = {"animation_length": LONG, "blend_weight": GW.THIRD, "bones": {
            "root": {"position": root}, **{n: {"rotation": {t: GW.over(v) for t, v in ch.items()}} for n, ch in parts.items()}}}
    return out


def write():
    wjson(RP / "animations" / "player_path.animation.json", {"format_version": "1.8.0", "animations": poses()})


def body(name, t):
    lib = GW.plain(poses())
    faces, _ = GW.figure(False, V.pose([(lib[name], t, 1.0)], V.Env({"_q_life_time": t, "_q_anim_time": t})))
    return faces


def preview(path):
    frames = []
    for which in KEYS:
        for t in (0.2, 0.45, 1.3, 1.6, 2.3, 2.6, 3.2):
            faces = body(f"{GW.BODY}.vow_{which}", t)
            for n, at in (("front", (-1.6, 1.5, -3.6)), ("side", (-3.9, 1.5, -0.3))):
                frames.append((V.render(V.Camera(at, (0, 1.0, 0), 300, 320, 42), faces, ss=2), f"{which} {t:.2f} {n}"))
    V.sheet(frames, 7).save(path)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    a = ap.parse_args()
    write()
    if a.preview:
        preview(a.preview)
