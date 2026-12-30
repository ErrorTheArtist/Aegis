#!/usr/bin/env python3
import math

from gen_anims import EASE, FPS, euler_of
from gen_blades import mat_of, qslerp, quat_of
from tp_kit import rot_matrix

WAIT = 5
EVERY = 12
SETS = 4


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
    return near(euler_of(mat_of(qslerp(quat_of(rot_matrix(*a)), quat_of(rot_matrix(*b)), u))), last)


def bake(bones, keys, length, base, minus=None, shake=None, arcs=()):
    minus = minus or {}
    keys = [(t, e, {**base, **p}) for t, e, p in keys]
    out = {}
    last = {b: keys[0][2].get(b, (0, 0, 0)) for b in arcs}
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
        for bone in bones:
            v0, v1, m = a.get(bone, (0, 0, 0)), b.get(bone, (0, 0, 0)), minus.get(bone, (0, 0, 0))
            r = [v0[k] + (v1[k] - v0[k]) * u - m[k] for k in range(3)]
            if bone in arcs and v0 != v1:
                last[bone] = turned(v0, v1, u, last[bone])
                r = [last[bone][k] - m[k] for k in range(3)]
            if bone == "body":
                r[0] += jolt
            if bone == "head":
                r[0] -= jolt * 0.5
            out.setdefault(bone, {}).setdefault("rotation", {})[str(t)] = [round(x, 2) for x in r]
        y = a.get("drop", 0) + (b.get("drop", 0) - a.get("drop", 0)) * u - minus.get("drop", 0)
        out["root"].setdefault("position", {})[str(t)] = [0, round(y, 3), 0]
    for bone in list(out):
        for ch in list(out[bone]):
            vals = list(out[bone][ch].values())
            if all(abs(x) < 0.005 for v in vals for x in v):
                del out[bone][ch]
            elif all(v == vals[0] for v in vals):
                out[bone][ch] = vals[0]
        if not out[bone]:
            del out[bone]
    return out


def clock(calm):
    return [f"v.calm = {calm};",
            "v.still = v.calm ? (v.still ?? 0) + q.delta_time : 0;",
            f"v.beat = math.mod(v.still, {EVERY});",
            f"v.pick = math.mod(math.floor(v.still / {EVERY}) + v.first, {SETS});"]


FIRST = f"v.first = math.random_integer(0, {SETS - 1});"


def controller(groups):
    out = "!v.calm || q.all_animations_finished"
    states = {"default": {"blend_transition": 0.35, "transitions": []}}
    for when, names in groups:
        for k in range(SETS):
            name = names[k % len(names)]
            states["default"]["transitions"].append({name: f"v.calm && {when}v.beat > {WAIT} && v.beat < {WAIT + 0.5} && v.pick == {k}"})
            states[name] = {"animations": [name], "blend_transition": 0.35, "transitions": [{"default": out}]}
    return {"initial_state": "default", "states": states}
