import math

from gen_anims import EASE, FPS, euler_of
from gen_blades import mat_of, qslerp, quat_of
from tp_kit import rot_matrix

BONES = ("root", "waist", "body", "head", "rightArm", "rFore", "rHand", "leftArm", "lFore", "lHand", "rightLeg", "leftLeg", "coat")
CARRY = {"rightArm": (-28, 8, 9), "rFore": (-112, 0, 0), "rHand": (-10, 0, 0)}

STAND = {"waist": (-2, 10, 3), "body": (-6, 4, 1), "head": (7, -10, -5), "leftArm": (14, 0, -24), "lFore": (-6, 0, 74), "lHand": (0, 0, 10),
         "rightLeg": (5, 18, 3), "leftLeg": (-13, -20, -7), "drop": -0.35}
FULL = {"body": (-9, 4, 1), "head": (9, -10, -5), "leftArm": (14, 0, -28), "lFore": (-6, 0, 78), "rightArm": (3, 0, 4), "drop": 0.0}
STAND_KEYS = [(0.0, "lin", {}), (1.9, "io", FULL), (2.3, "lin", FULL), (4.4, "io", {})]

READY_ARMS = {"rightArm": (-6, 0, 20), "rFore": (-26, 0, 0), "rHand": (-10, 180, 0), "leftArm": (-46, 14, -16), "lFore": (-52, 0, 0), "body": (8, 18, 0),
              "head": (-6, -14, 0)}
READY_LEGS = {"waist": (6, 14, 0), "head": (-6, -14, 0), "rightLeg": (18, 26, 6), "leftLeg": (-26, -6, -5), "drop": -1.6}
TENSE_ARMS = {"rightArm": (-3, 0, 23), "leftArm": (-50, 14, -19), "body": (5, 18, 0)}
TENSE_LEGS = {"drop": -1.1}

TAP_UP = {"rightArm": (-40, 8, 9), "rFore": (-92, 0, 0), "rHand": (-8, 0, 0), "head": (9, -14, 6)}
TAP_ON = {**CARRY, "rFore": (-114, 0, 0), "head": (7, -12, 8), "body": (-5, 4, 1)}
TAP_KEYS = [(0.0, "lin", {}), (0.45, "io", TAP_UP), (0.62, "in", TAP_ON), (0.95, "io", TAP_UP), (1.12, "in", TAP_ON), (1.7, "lin", TAP_ON), (2.3, "io", {})]

TILT = {"rightArm": (0, 0, 13), "leftArm": (0, 0, -13)}


def mat(r):
    return rot_matrix(*r)


def times(a, b):
    return tuple(tuple(sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)) for i in range(3))


def upright(pose):
    m = ((1, 0, 0), (0, 1, 0), (0, 0, 1))
    for bone in ("waist", "body", "rightArm", "rFore"):
        t = TILT.get(bone, (0, 0, 0))
        m = times(m, mat(tuple(a + b for a, b in zip(pose.get(bone, (0, 0, 0)), t))))
    want = ((-1, 0, 0), (0, 0, 1), (0, 1, 0))
    r = euler_of(times(tuple(zip(*m)), want))
    return {**pose, "rHand": tuple(round(x, 2) for x in r)}


LIFT = {"rightArm": (-104, 0, 16), "rFore": (-34, 0, 0), "rHand": (-6, 0, 0), "body": (-10, -6, 0), "head": (8, 0, 0)}
PLANT = upright({"rightArm": (-52, 14, 16), "rFore": (-34, 0, 0), "body": (4, -8, 0), "waist": (3, 4, 4), "head": (-3, 6, -6)})
LEAN = upright({**PLANT, "body": (7, -8, 2), "head": (4, 18, -8)})
SCAN = upright({**PLANT, "body": (7, -8, 2), "head": (2, -28, -4)})
PLANT_KEYS = [(0.0, "lin", {}), (0.5, "io", LIFT), (0.85, "in", PLANT), (1.5, "io", LEAN), (2.4, "lin", LEAN), (3.1, "io", SCAN), (4.0, "lin", SCAN),
              (4.5, "io", PLANT), (4.95, "io", LIFT), (5.5, "io", {})]

STROKE = {"leftArm": (-52, 46, -4), "lFore": (-84, 0, 10), "lHand": (0, 0, 0), "head": (12, 0, 5)}
STROKE_LOW = {"leftArm": (-36, 42, -4), "lFore": (-80, 0, 10), "lHand": (0, 0, 0), "head": (6, 4, 7)}
BEARD_KEYS = [(0.0, "lin", {}), (0.6, "io", STROKE), (1.15, "io", STROKE_LOW), (1.5, "io", STROKE), (2.05, "io", STROKE_LOW), (2.4, "io", STROKE),
              (2.95, "io", STROKE_LOW), (3.6, "io", {})]

ROAR_UP = {"waist": (-6, 10, 0), "body": (-14, 0, 0), "head": (-19, 0, 0), "leftArm": (8, 0, -44), "lFore": (-40, 0, 20), "lHand": (0, 0, 0)}
CHUCKLE = {"body": (4, 0, 0), "head": (14, -4, 0), "leftArm": (-20, 20, -14), "lFore": (-70, 0, 20), "lHand": (0, 0, 0)}
LAUGH_KEYS = [(0.0, "lin", {}), (0.4, "io", CHUCKLE), (0.9, "lin", CHUCKLE), (1.3, "out", ROAR_UP), (3.0, "lin", ROAR_UP), (3.7, "io", {})]
LAUGH_SHAKE = (0.4, 3.0, 5.0, 2.2)

LOOPS = {"stand": (STAND_KEYS, 4.4), "ready": ([(0.0, "lin", {}), (0.8, "io", TENSE_ARMS), (1.6, "io", {})], 1.6),
         "brace": ([(0.0, "lin", {}), (0.8, "io", TENSE_LEGS), (1.6, "io", {})], 1.6)}
BASE = {"stand": STAND, "ready": READY_ARMS, "brace": READY_LEGS}
GESTURES = {"tap": (TAP_KEYS, 2.3, None), "plant": (PLANT_KEYS, 5.5, None), "beard": (BEARD_KEYS, 3.6, None), "laugh": (LAUGH_KEYS, 3.7, LAUGH_SHAKE)}
NAMES = tuple(GESTURES)


def near(r, last):
    x, y, z = r
    best = None
    for c in ((x, y, z), (x + 180, 180 - y, z + 180)):
        c = tuple(v + 360 * round((w - v) / 360) for v, w in zip(c, last))
        d = sum(abs(v - w) for v, w in zip(c, last))
        if best is None or d < best[0]:
            best = (d, c)
    return best[1]


def turned(a, b, u, last):
    return near(euler_of(mat_of(qslerp(quat_of(mat(a)), quat_of(mat(b)), u))), last)


def full(pose, base):
    return {**base, **pose}


def bake(keys, length, base, minus=None, shake=None):
    minus = minus or {}
    keys = [(t, e, full(p, base)) for t, e, p in keys]
    bones = {}
    last = keys[0][2].get("rHand", (0, 0, 0))
    for i in range(int(round(length * FPS)) + 1):
        t = round(i / FPS, 3)
        for (t0, _, a), (t1, ease, b) in zip(keys, keys[1:]):
            if t0 <= t <= t1:
                u = EASE[ease]((t - t0) / (t1 - t0)) if t1 > t0 else 1.0
                break
        else:
            a = b = keys[-1][2]
            u = 1.0
        jolt = 0.0
        if shake and shake[0] <= t <= shake[1]:
            jolt = math.sin((t - shake[0]) * shake[2] * 2 * math.pi) * shake[3]
        for bone in BONES:
            v0, v1, m = a.get(bone, (0, 0, 0)), b.get(bone, (0, 0, 0)), minus.get(bone, (0, 0, 0))
            r = [v0[k] + (v1[k] - v0[k]) * u - m[k] for k in range(3)]
            if bone == "rHand" and v0 != v1:
                last = turned(v0, v1, u, last)
                r = [last[k] - m[k] for k in range(3)]
            if bone == "body":
                r[0] += jolt
            if bone == "head":
                r[0] -= jolt * 0.5
            bones.setdefault(bone, {}).setdefault("rotation", {})[str(t)] = [round(x, 2) for x in r]
        y = a.get("drop", 0) + (b.get("drop", 0) - a.get("drop", 0)) * u - minus.get("drop", 0)
        bones["root"].setdefault("position", {})[str(t)] = [0, round(y, 3), 0]
    for bone in list(bones):
        for ch in list(bones[bone]):
            vals = list(bones[bone][ch].values())
            if all(abs(x) < 0.005 for v in vals for x in v):
                del bones[bone][ch]
            elif all(v == vals[0] for v in vals):
                bones[bone][ch] = vals[0]
        if not bones[bone]:
            del bones[bone]
    return bones


WEIGHT = {"stand": "v.hold * v.rest * (1 - v.alert)", "ready": "v.hold * v.alert", "brace": "v.hold * v.rest * v.alert"}


def animations():
    out = {}
    for name, (keys, length) in LOOPS.items():
        out[f"animation.truepiece.kaido.{name}"] = {"loop": True, "blend_weight": WEIGHT[name], "animation_length": length, "bones": bake(keys, length, BASE[name])}
    rest = {**STAND, **CARRY}
    for name, (keys, length, shake) in GESTURES.items():
        out[f"animation.truepiece.kaido.{name}"] = {"animation_length": length, "bones": bake(keys, length, rest, rest, shake)}
    return out
