#!/usr/bin/env python3
import math

from tp_kit import RP, wjson

BONES = ("root", "waist", "body", "head", "rightArm", "leftArm", "rightLeg", "leftLeg")
FPS = 20
EASE = {
    "lin": lambda u: u,
    "io": lambda u: 0.5 - 0.5 * math.cos(math.pi * u),
    "out": lambda u: 1 - (1 - u) ** 3,
    "in": lambda u: u ** 3,
}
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
JAB = {"body": (0, 24, 0), "rightArm": (-94, 16, 0), "leftArm": (26, 0, 6), "rightLeg": (-8, 0, 0), "leftLeg": (10, 0, 0)}
PUNCH_KEYS = [(0.0, "lin", {}), (0.08, "io", {"body": (0, -20, 0), "rightArm": (-24, 0, 14), "leftArm": (-36, 0, -6)}),
              (0.16, "out", JAB), (0.34, "lin", JAB), (0.55, "io", {})]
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


def value(pose, bone):
    return pose.get(bone, (0, 0, 0))


def sample(keys, t):
    for (t0, _, a), (t1, ease, b) in zip(keys, keys[1:]):
        if t0 <= t <= t1:
            u = EASE[ease]((t - t0) / (t1 - t0)) if t1 > t0 else 1
            out = {bone: tuple(x + (y - x) * u for x, y in zip(value(a, bone), value(b, bone))) for bone in BONES}
            out["drop"] = a.get("drop", 0) + (b.get("drop", 0) - a.get("drop", 0)) * u
            return out
    return {bone: value(keys[-1][2], bone) for bone in BONES} | {"drop": keys[-1][2].get("drop", 0)}


def build(keys, length, tremble=None):
    frames = [round(i / FPS, 3) for i in range(int(round(length * FPS)) + 1)]
    bones = {}
    for t in frames:
        pose = sample(keys, t)
        if tremble and tremble[0] <= t <= tremble[1]:
            b = pose["body"]
            pose["body"] = (b[0], b[1], b[2] + math.sin((t - tremble[0]) * tremble[2] * 2 * math.pi) * tremble[3])
        for bone in BONES:
            rot = [round(v, 2) for v in pose[bone]]
            bones.setdefault(bone, {"rotation": {}})["rotation"][str(t)] = rot
        bones["root"].setdefault("position", {})[str(t)] = [0, round(pose["drop"], 2), 0]
    for bone in list(bones):
        for ch in list(bones[bone]):
            if all(abs(v) < 0.01 for k in bones[bone][ch].values() for v in k):
                del bones[bone][ch]
        if not bones[bone]:
            del bones[bone]
    return {"animation_length": length, "blend_weight": "v.is_first_person ? 0.0 : 1.0", "bones": bones}


def main():
    wjson(RP / "animations" / "truepiece_player.animation.json", {"format_version": "1.10.0", "animations": {
        "animation.truepiece.player.roar": build(ROAR_KEYS, 1.65, TREMBLE),
        "animation.truepiece.player.heavy": build(HEAVY_KEYS, 1.45, HEAVY_TREMBLE),
        "animation.truepiece.player.punch": build(PUNCH_KEYS, 0.55),
        "animation.truepiece.player.palm": build(PALM_KEYS, 0.62),
        "animation.truepiece.player.cross": build(CROSS_KEYS, 0.58),
        "animation.truepiece.player.leap": build(LEAP_KEYS, 0.8)}})
    print("player animations written")


if __name__ == "__main__":
    main()
