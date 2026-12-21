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
        "animation.truepiece.player.roar": build(ROAR_KEYS, 1.65, TREMBLE)}})
    print("player animations written")


if __name__ == "__main__":
    main()
