import math

from sculpt import NS, RP, compose, euler, num, rot_matrix, turn, wjson

A = f"animation.{NS}.mahoraga"
C = f"controller.animation.{NS}.mahoraga"
FPS = 20
SCALE = 0.93
TAIL = 9
MIRROR = {"rightArm": "leftArm", "rFore": "lFore", "rHand": "lHand"}

STANCE = {
    "root": ((0, 0, 0), (0, -0.55, 0)),
    "waist": (2, 0, 0),
    "body": (11, 0, 0),
    "head": ((1, 0, 0), (0, -0.6, -1.6)),
    "rightArm": (-3, 0, 15), "rFore": (-15, 0, -8), "rHand": (-4, -34, -4),
    "leftArm": (6, 0, -16), "lFore": (-19, 0, 9), "lHand": (-4, 34, 4),
    "rightLeg": (5, 15, 5.5), "rShin": (4, 0, 0), "rFoot": (-11, 0, -5.5),
    "leftLeg": (-13, -13, -5.5), "lShin": (12, 0, 0), "lFoot": (-1, 0, 5.5),
    "sash0": (-9, 0, 0), "sash1": (5, 0, 0), "sash2": (4, 0, 0),
}
TAIL_REST = (30, -8, -11, -9, -7, -5, -4, -3, -2)

WALK = {
    "root": ((0, 0, 0), (0, "-math.abs(math.cos(v.g)) * 0.9 * v.move + 0.3 * v.move", 0)),
    "waist": (0, "math.cos(v.g) * -5 * v.move", "math.sin(v.g) * 2 * v.move"),
    "body": ("3 * v.move + math.cos(v.g * 2) * 1.2 * v.move", "math.cos(v.g) * 9 * v.move", "math.sin(v.g) * -2 * v.move"),
    "head": ("-3 * v.move", "math.cos(v.g) * -5 * v.move", 0),
    "rightLeg": ("math.cos(v.g) * 25 * v.move - 5 * v.move", "-9 * v.move", "-3 * v.move"),
    "rShin": ("(math.max(0, math.sin(v.g)) * 44 + 3) * v.move", 0, 0),
    "rFoot": ("(math.cos(v.g) * -14 - math.max(0, math.sin(v.g)) * 14 + 6) * v.move", 0, "3 * v.move"),
    "leftLeg": ("math.cos(v.g) * -25 * v.move + 13 * v.move", "8 * v.move", "3 * v.move"),
    "lShin": ("(math.max(0, -math.sin(v.g)) * 44 - 5) * v.move", 0, 0),
    "lFoot": ("(math.cos(v.g) * 14 - math.max(0, -math.sin(v.g)) * 14 - 4) * v.move", 0, "-3 * v.move"),
    "rightArm": ("math.cos(v.g) * -19 * v.move", 0, "-2 * v.move"),
    "rFore": ("math.min(0, -math.cos(v.g)) * 16 * v.move", 0, 0),
    "leftArm": ("math.cos(v.g) * 19 * v.move", 0, "2 * v.move"),
    "lFore": ("math.min(0, math.cos(v.g)) * 16 * v.move", 0, 0),
}
SASH = {
    "sash0": ("math.min(0, math.cos(v.g) * 25 - 4) * v.move + math.sin(q.life_time * 70) * 1.2", "math.sin(q.life_time * 53) * 1.5", "math.sin(v.g) * 3 * v.move"),
    "sash1": ("math.max(-4, math.cos(v.g - 50) * 12) * v.move + math.sin(q.life_time * 70 - 50) * 1.6", 0, "math.sin(v.g - 40) * 3 * v.move"),
    "sash2": ("math.max(-6, math.cos(v.g - 90) * 16) * v.move + math.sin(q.life_time * 70 - 100) * 2.2", 0, "math.sin(v.g - 80) * 4 * v.move"),
}
BREATHE = {
    "body": (("math.sin(q.life_time * 75) * 0.8", 0, 0), None, ("1 + math.sin(q.life_time * 75) * 0.008", 1, "1 + math.sin(q.life_time * 75) * 0.014")),
    "head": ("math.sin(q.life_time * 75 - 40) * -1.3", 0, "math.sin(q.life_time * 31) * 1.2"),
    "rightArm": ("math.sin(q.life_time * 75 - 30) * 1.2", 0, "math.sin(q.life_time * 75) * 1.2"),
    "leftArm": ("math.sin(q.life_time * 75 - 60) * 1.2", 0, "math.sin(q.life_time * 75) * -1.2"),
    "jaw": ("1.5 + math.sin(q.life_time * 75 - 60) * 1.5", 0, 0),
    **{f"{s}F{i}": (0, 0, f"math.sin(q.life_time * 62 - {i * 35}) * {3 if s == 'r' else -3}") for s in "rl" for i in range(4)},
    "rCuff": ("math.sin(v.g * 2) * 3 * v.move", 0, "math.sin(q.life_time * 75) * 1.0"),
    "lCuff": ("math.sin(v.g * 2 + 90) * 3 * v.move", 0, "math.sin(q.life_time * 75 + 60) * 1.0"),
}
LOOK = {
    "head": ("math.clamp(q.target_x_rotation, -50, 40) * 0.75", "math.clamp(q.target_y_rotation, -70, 70) * 0.62", 0),
    "body": ("math.clamp(q.target_x_rotation, -50, 40) * 0.12", "math.clamp(q.target_y_rotation, -70, 70) * 0.22", 0),
}
WHEEL = {
    "wheel": ((0, 0, 0), ("math.sin(q.life_time * 40) * 0.35", "math.sin(q.life_time * 58) * 0.7", "math.cos(q.life_time * 40) * 0.35")),
    "wheelTilt": ("math.sin(q.life_time * 46) * 2 - 10", 0, "math.cos(q.life_time * 37) * 2 - 8"),
    "wheelSpin": ((0, "v.wheel", 0), None, "1 + v.pulse * 0.10"),
}


def wings():
    out = {}
    for s, k in (("r", 1), ("l", -1)):
        for w, ph, amp in (("Up", 0, 2.6), ("Low", 70, 2.0)):
            out[f"{s}{w}0"] = (0, f"math.sin(q.life_time * 80 - {ph}) * {amp * k} + v.flare * {-7 * k}", f"math.sin(q.life_time * 80 - {ph}) * {amp * k} + v.flare * {9 * k}")
            out[f"{s}{w}1"] = (0, f"math.sin(q.life_time * 80 - {ph + 55}) * {amp * 1.5 * k}", f"math.sin(q.life_time * 80 - {ph + 55}) * {amp * 1.6 * k} + v.flare * {13 * k}")
    return out


def tail():
    out = {}
    for i in range(TAIL):
        lag = i * 26
        lift = [9, 4, 2, 0, 0, -1, -1, 0, 0][i]
        x = f"{TAIL_REST[i]} + math.sin(q.life_time * 48 - {lag}) * {num(0.8 + i * 0.35)} + {lift} * v.move"
        if i == 0:
            x += " - math.clamp(q.target_x_rotation, -50, 40) * 0.8"
        y = "math.clamp(q.target_y_rotation, -70, 70) * -0.45" if i == 0 else 0
        z = f"math.sin(q.life_time * 41 - {lag}) * {num(1.4 + i * 0.75)} + math.sin(v.g - {lag}) * {num(1.5 + i * 0.5)} * v.move"
        out[f"tail{i}"] = (x, y, z)
    return out


def ease(kind, u):
    if kind == "in":
        return u ** 3
    if kind == "out":
        return 1 - (1 - u) ** 3
    if kind == "io":
        return u * u * (3 - 2 * u)
    if kind == "back":
        c = 1.70158
        return 1 + (c + 1) * (u - 1) ** 3 + c * (u - 1) ** 2
    return u


def split(v):
    if v is None:
        return (0, 0, 0), (0, 0, 0)
    return v if isinstance(v[0], (tuple, list)) else (v, (0, 0, 0))


RIG = {}
ONE = ((1, 0, 0), (0, 1, 0), (0, 0, 1))
SOLES = ((0, -7.4), (0, 3.0))


def chain(bone, rot, pos):
    parent, piv, bind = RIG[bone]
    m, t = chain(parent, rot, pos) if parent else (ONE, (0, 0, 0))
    r, p = rot.get(bone, (0, 0, 0)), pos.get(bone, (0, 0, 0))
    at = turn(m, (piv[0] - p[0], piv[1] + p[1], piv[2] + p[2]))
    w = compose(m, rot_matrix(*(r[i] + bind[i] for i in range(3))))
    k = turn(w, piv)
    return w, tuple(at[i] + t[i] - k[i] for i in range(3))


def solve(rot, pos):
    rot, pos = dict(rot), dict(pos)
    pos["root"] = (pos.get("root", (0, 0, 0))[0], 0, pos.get("root", (0, 0, 0))[2])
    lows = []
    for r, n in (("r", "right"), ("l", "left")):
        m, _ = chain(f"{r}Shin", rot, pos)
        f = turn(m, (0, 0, -1))
        yaw = math.degrees(math.atan2(-f[0], -f[2]))
        inv = tuple(zip(*m))
        rot[f"{r}Foot"] = euler(compose(inv, rot_matrix(0, yaw, 0)))
        w, t = chain(f"{r}Foot", rot, pos)
        x = RIG[f"{r}Foot"][1][0]
        lows += [turn(w, (x, 0, z))[1] + t[1] for _, z in SOLES]
    pos["root"] = (pos["root"][0], -min(lows), pos["root"][2])
    neck, wheel = RIG["head"][1], RIG["wheel"][1]
    m, t = chain("body", rot, pos)
    at = tuple(a + b for a, b in zip(turn(m, neck), t))
    d = tuple(wheel[i] - neck[i] for i in range(3))
    e = turn(m, d)
    v = tuple(0.3 * e[i] + 0.7 * d[i] for i in range(3))
    k = math.sqrt(sum(c * c for c in d) / sum(c * c for c in v))
    goal = tuple(at[i] + v[i] * k for i in range(3))
    inv = tuple(zip(*m))
    off = turn(inv, tuple(goal[i] - t[i] for i in range(3)))
    pos["wheel"] = (-(off[0] - wheel[0]), off[1] - wheel[1], off[2] - wheel[2])
    lean = euler(m)
    rot["wheel"] = euler(compose(inv, rot_matrix(lean[0] * 0.3, lean[1] * 0.5, lean[2] * 0.3)))
    return rot, pos


def slerp(m, n, u):
    if u <= 0:
        return m
    if u >= 1:
        return n
    a, b = quat(m), quat(n)
    d = sum(x * y for x, y in zip(a, b))
    if d < 0:
        b, d = tuple(-v for v in b), -d
    w = math.acos(min(1.0, d))
    p, q = (1 - u, u) if w < 1e-4 else (math.sin((1 - u) * w) / math.sin(w), math.sin(u * w) / math.sin(w))
    x, y, z, k = (p * i + q * j for i, j in zip(a, b))
    return ((1 - 2 * (y * y + z * z), 2 * (x * y - z * k), 2 * (x * z + y * k)), (2 * (x * y + z * k), 1 - 2 * (x * x + z * z), 2 * (y * z - x * k)),
            (2 * (x * z - y * k), 2 * (y * z + x * k), 1 - 2 * (x * x + y * y)))


def quat(m):
    t = m[0][0] + m[1][1] + m[2][2]
    i = max(range(4), key=lambda k: t if k == 3 else m[k][k])
    if i == 3:
        s = 2 * math.sqrt(max(1e-12, 1 + t))
        return ((m[2][1] - m[1][2]) / s, (m[0][2] - m[2][0]) / s, (m[1][0] - m[0][1]) / s, s / 4)
    j, k = (i + 1) % 3, (i + 2) % 3
    s = 2 * math.sqrt(max(1e-12, 1 + m[i][i] - m[j][j] - m[k][k]))
    q = [0.0] * 4
    q[i], q[j], q[k], q[3] = s / 4, (m[j][i] + m[i][j]) / s, (m[k][i] + m[i][k]) / s, (m[k][j] - m[j][k]) / s
    return tuple(q)


def aimed(yaw, pitch, out, side):
    return compose(rot_matrix(0, 0, -out * side), compose(rot_matrix(0, yaw * side, 0), rot_matrix(-90 - pitch, 0, 0)))


def aim(rot, pos, side, spec):
    yaw, pitch, out, bend, weight = spec
    if weight <= 0:
        return
    upper, lower = ("rightArm", "rFore") if side > 0 else ("leftArm", "lFore")
    m, _ = chain("body", rot, pos)
    ub, lb = RIG[upper][2], RIG[lower][2]
    fore = rot_matrix(lb[0] - bend, lb[1], lb[2])
    arm = compose(tuple(zip(*m)), compose(aimed(yaw, pitch, out, side), tuple(zip(*fore))))
    was = [rot.get(b, (0, 0, 0)) for b in (upper, lower)]
    for b, bind, goal, old in ((upper, ub, arm, was[0]), (lower, lb, fore, was[1])):
        here = rot_matrix(*(old[i] + bind[i] for i in range(3)))
        e = euler(slerp(here, goal, weight))
        rot[b] = tuple(e[i] - bind[i] for i in range(3))


def near(e, was):
    best = None
    for x, y, z in (e, (e[0] + 180, 180 - e[1], e[2] + 180)):
        c = tuple(v - 360 * round((v - w) / 360) for v, w in zip((x, y, z), was))
        d = sum(abs(v - w) for v, w in zip(c, was))
        if best is None or d < best[0]:
            best = (d, c)
    return best[1]


def rigged(v):
    pairs = {b: split(p) for b, p in v.items()}
    return {b: p[0] for b, p in pairs.items()}, {b: p[1] for b, p in pairs.items()}


def plus(a, b, k=1):
    return {n: tuple(x + k * y for x, y in zip(a.get(n, (0, 0, 0)), b.get(n, (0, 0, 0)))) for n in {*a, *b}}


def stance():
    rot, pos = solve(*rigged(STANCE))
    return {b: (rot.get(b, (0, 0, 0)), pos.get(b, (0, 0, 0))) for b in sorted({*rot, *pos})}


REST_AIM = (0.0, -80.0, 0.0, 15.0, 0.0)


def aims(keys, i, t, tag):
    spec = lambda j: keys[j][2].get(tag)
    here = spec(i)
    if i + 1 >= len(keys):
        return here or REST_AIM
    there = spec(i + 1)
    if not here and not there:
        return REST_AIM
    a = (*here, 1.0) if here else (*there, 0.0)
    b = (*there, 1.0) if there else (*here, 0.0)
    u = ease(keys[i + 1][1], (t - keys[i][0]) / (keys[i + 1][0] - keys[i][0]))
    return tuple(x + (y - x) * u for x, y in zip(a, b))


def clip(length, keys, spin=None, extra=None):
    bones = sorted({b for _, _, p in keys for b in p if b[0] != "@"})
    last = {}
    base = stance()
    brot, bpos = {b: v[0] for b, v in base.items()}, {b: v[1] for b, v in base.items()}
    frames = []
    for k in range(int(round(length * FPS)) + 1):
        t = k / FPS
        i = max(j for j, key in enumerate(keys) if key[0] <= t + 1e-9)
        rot, pos = {}, {}
        for b in bones:
            here = split(keys[i][2].get(b))
            if i + 1 < len(keys):
                u = ease(keys[i + 1][1], (t - keys[i][0]) / (keys[i + 1][0] - keys[i][0]))
                there = split(keys[i + 1][2].get(b))
                here = tuple(tuple(x + (y - x) * u for x, y in zip(p, q)) for p, q in zip(here, there))
            rot[b], pos[b] = here
        lean = rot.get("waist", (0, 0, 0))[0] + rot.get("body", (0, 0, 0))[0]
        nod = rot.get("head", (0, 0, 0))[0]
        twist = rot.get("body", (0, 0, 0))[1] + rot.get("head", (0, 0, 0))[1] + rot.get("waist", (0, 0, 0))[1]
        rot["tail0"] = (-nod - lean * (0.1 if lean > 0 else 0.95), -twist * 0.8, 0)
        rot, pos = plus(brot, rot), plus(bpos, pos)
        for tag, side in (("@r", 1), ("@l", -1)):
            aim(rot, pos, side, aims(keys, i, t, tag))
        air = aims([(a, e, {"@": (p.get("@air", 0),)} if "@air" in p else {}) for a, e, p in keys], i, t, "@")
        full = solve(rot, pos)
        if air[-1] > 0 and len(air) == 2:
            for f in ("rFoot", "lFoot"):
                full[0][f] = tuple(v + ((38, 0, 0)[k] - v) * air[0] * air[1] for k, v in enumerate(full[0][f]))
        for b, e in list(full[0].items()):
            full[0][b] = last[b] = near(e, last.get(b, brot.get(b, (0, 0, 0))))
        frames.append((f"{t:.2f}", plus(full[0], brot, -1), plus(full[1], bpos, -1)))
    out = {}
    for b in sorted({n for f in frames for n in (*f[1], *f[2])}):
        ch = {}
        for name, which in (("rotation", 1), ("position", 2)):
            track = {f[0]: [num(round(v, 2)) for v in f[which].get(b, (0, 0, 0))] for f in frames}
            if any(any(abs(v) > 0.02 for v in t) for t in track.values()):
                names = list(track)
                ch[name] = {n: track[n] for j, n in enumerate(names) if j in (0, len(names) - 1)
                            or track[names[j - 1]] != track[n] or track[names[j + 1]] != track[n]}
        if ch:
            out[b] = ch
    if spin:
        turned = out.setdefault("root", {})
        start, stop, angle = spin
        track = {}
        for k in range(int(round(start * FPS)), int(round(stop * FPS)) + 1):
            u = (k / FPS - start) / (stop - start)
            track[f"{k / FPS:.2f}"] = [0, num(angle * (u + 0.12 * math.sin(2 * math.pi * u) * -1)), 0]
        track[f"{stop:.2f}"] = {"pre": [0, angle, 0], "post": [0, 0, 0]}
        turned["rotation"] = {"0.00": [0, 0, 0], **track, f"{length:.2f}": [0, 0, 0]}
    for b, ch in (extra or {}).items():
        out[b] = {n: {f"{t:.2f}": v for t, v in track} for n, track in ch.items()}
    return {"animation_length": length, "loop": False, "bones": out}


FIST = {**{f"lF{i}": (0, 0, 62) for i in range(4)}, **{f"lF{i}t": (0, 0, 70) for i in range(4)}, "lT": (10, 0, 34)}
GRIP = {**{f"rF{i}": (0, 0, -24) for i in range(4)}, **{f"rF{i}t": (0, 0, -20) for i in range(4)}}
CLAW = {**{f"{s}F{i}": (0, 0, -14 * k) for s, k in (("r", 1), ("l", -1)) for i in range(4)},
        **{f"{s}F{i}t": (0, 0, -30 * k) for s, k in (("r", 1), ("l", -1)) for i in range(4)}}

COCK = {"rightArm": (4, 112, 84), "rFore": (-52, 0, 0)}
LIFT = {"leftArm": (-4, -104, -96), "lFore": (-62, 0, 0)}


def clips():
    return {
        "slash_a": clip(1.0, [
            (0.0, "lin", {}),
            (0.30, "out", {"root": ((0, 0, 0), (0, -0.6, 1.4)), "waist": (0, 14, 0), "body": (-13, 34, 5), "head": (6, -30, 0), **COCK,
                           "rHand": (-10, 0, 0), "leftArm": (-34, 0, -14), "lFore": (-34, 0, 0), "rightLeg": (9, 0, 2),
                           "leftLeg": (-13, 0, 0), "lShin": (14, 0, 0), "jaw": (9, 0, 0), **GRIP}),
            (0.40, "lin", {"root": ((0, 0, 0), (0, -0.6, 1.6)), "waist": (0, 15, 0), "body": (-15, 36, 6), "head": (6, -31, 0), "rightArm": (8, 118, 90),
                           "rFore": (-60, 0, 0), "rHand": (-12, 0, 0), "leftArm": (-36, 0, -14), "lFore": (-36, 0, 0), "rightLeg": (9, 0, 2),
                           "leftLeg": (-14, 0, 0), "lShin": (15, 0, 0), "jaw": (12, 0, 0), **GRIP}),
            (0.47, "in", {"root": ((0, 0, 0), (0, 0, -1.6)), "waist": (2, -2, 0), "body": (8, -2, 0), "head": (-6, 4, 0), "rightArm": (-74, 40, 34), "rFore": (-30, 0, 0),
                          "leftArm": (4, 0, -16), "lFore": (-28, 0, 0), "rightLeg": (14, 0, 0), "rShin": (6, 0, 0), "leftLeg": (-18, 0, 0), "lShin": (22, 0, 0),
                          "jaw": (20, 0, 0), **GRIP}),
            (0.52, "lin", {"root": ((0, 0, 0), (0, -3.2, -3.4)), "waist": (4, -16, 0), "body": (24, -34, -6), "head": (-14, 34, 0), "rightArm": (-58, 0, -34),
                          "rFore": (-4, 0, 0), "rHand": (6, 0, 0), "leftArm": (38, 0, -18), "lFore": (-22, 0, 0), "rightLeg": (18, 0, 0),
                          "rShin": (10, 0, 0), "leftLeg": (-22, 0, 0), "lShin": (30, 0, 0), "lFoot": (-8, 0, 0), "jaw": (24, 0, 0), **GRIP}),
            (0.66, "out", {"root": ((0, 0, 0), (0, -3.4, -3.6)), "waist": (4, -18, 0), "body": (27, -39, -7), "head": (-16, 38, 0), "rightArm": (-22, 0, -44),
                           "rFore": (-6, 0, 0), "rHand": (8, 0, 0), "leftArm": (42, 0, -18), "lFore": (-24, 0, 0), "rightLeg": (18, 0, 0),
                           "rShin": (10, 0, 0), "leftLeg": (-23, 0, 0), "lShin": (31, 0, 0), "lFoot": (-8, 0, 0), "jaw": (18, 0, 0), **GRIP}),
            (1.0, "io", {})]),
        "slash_b": clip(1.0, [
            (0.0, "lin", {}),
            (0.32, "out", {"root": ((0, 0, 0), (0, -1.4, 0.8)), "waist": (0, -16, 0), "body": (8, -38, 0), "head": (-6, 40, 0), "rightArm": (-78, 0, -58),
                           "rFore": (-52, 0, 0), "rHand": (0, 0, 0), "leftArm": (22, 0, -16), "lFore": (-18, 0, 0), "rightLeg": (-6, 0, 0),
                           "leftLeg": (6, 0, 0), "jaw": (8, 0, 0), **GRIP}),
            (0.42, "lin", {"root": ((0, 0, 0), (0, -1.6, 1.0)), "waist": (0, -18, 0), "body": (9, -42, 0), "head": (-6, 43, 0), "rightArm": (-80, 0, -62),
                           "rFore": (-58, 0, 0), "rHand": (0, 0, 0), "leftArm": (24, 0, -16), "lFore": (-18, 0, 0), "rightLeg": (-6, 0, 0),
                           "leftLeg": (6, 0, 0), "jaw": (10, 0, 0), **GRIP}),
            (0.54, "in", {"root": ((0, 0, 0), (0, -2.0, -2.6)), "waist": (0, 18, 0), "body": (10, 30, 0), "head": (-8, -26, 0), "rightArm": (-84, 0, 30),
                          "rFore": (2, 0, 0), "rHand": (4, 0, 0), "leftArm": (-30, 0, -34), "lFore": (-30, 0, 0), "rightLeg": (-14, 0, 0),
                          "rShin": (18, 0, 0), "leftLeg": (12, 0, 0), "jaw": (24, 0, 0), **GRIP}),
            (0.68, "out", {"root": ((0, 0, 0), (0, -2.0, -2.8)), "waist": (0, 22, 0), "body": (8, 40, 0), "head": (-8, -38, 0), "rightArm": (-76, 0, 62),
                           "rFore": (0, 0, 0), "rHand": (4, 0, 0), "leftArm": (-34, 0, -38), "lFore": (-32, 0, 0), "rightLeg": (-14, 0, 0),
                           "rShin": (18, 0, 0), "leftLeg": (12, 0, 0), "jaw": (16, 0, 0), **GRIP}),
            (1.0, "io", {})]),
        "smash": clip(1.0, [
            (0.0, "lin", {}),
            (0.30, "out", {"root": ((0, 0, 0), (0, 0.4, 1.8)), "waist": (0, -10, 0), "body": (-20, -24, 0), "head": (12, 22, 0), **LIFT,
                           "rightArm": (18, 0, 18), "rFore": (-26, 0, 0), "leftLeg": (9, 0, 0), "rightLeg": (-6, 0, 0),
                           "jaw": (10, 0, 0), **FIST}),
            (0.40, "lin", {"root": ((0, 0, 0), (0, 0.6, 2.0)), "waist": (0, -11, 0), "body": (-23, -26, 0), "head": (13, 24, 0), "leftArm": (-8, -110, -102),
                           "lFore": (-70, 0, 0), "rightArm": (20, 0, 18), "rFore": (-28, 0, 0), "leftLeg": (10, 0, 0), "rightLeg": (-6, 0, 0),
                           "jaw": (12, 0, 0), **FIST}),
            (0.46, "in", {"root": ((0, 0, 0), (0, 0, -1.6)), "waist": (4, 0, 0), "body": (10, -2, 0), "head": (-8, 2, 0), "leftArm": (-104, -30, -30), "lFore": (-30, 0, 0),
                          "rightArm": (34, 0, 18), "rFore": (-28, 0, 0), "leftLeg": (16, 0, 0), "lShin": (8, 0, 0), "rightLeg": (-24, 0, 0), "rShin": (26, 0, 0),
                          "jaw": (22, 0, 0), **FIST}),
            (0.50, "lin", {"root": ((0, 0, 0), (0, -4.6, -4.0)), "waist": (8, 10, 0), "body": (38, 20, 0), "head": (-26, -18, 0), "leftArm": (-62, 0, 10),
                          "lFore": (-6, 0, 0), "rightArm": (44, 0, 20), "rFore": (-30, 0, 0), "leftLeg": (20, 0, 0), "lShin": (16, 0, 0), "rightLeg": (-40, 0, 0),
                          "rShin": (44, 0, 0), "rFoot": (-6, 0, 0), "jaw": (28, 0, 0), **FIST}),
            (0.70, "out", {"root": ((0, 0, 0), (0, -4.8, -4.0)), "waist": (8, 11, 0), "body": (41, 22, 0), "head": (-28, -20, 0), "leftArm": (-56, 0, 12),
                           "lFore": (-8, 0, 0), "rightArm": (46, 0, 20), "rFore": (-32, 0, 0), "leftLeg": (20, 0, 0), "lShin": (16, 0, 0), "rightLeg": (-40, 0, 0),
                           "rShin": (44, 0, 0), "rFoot": (-6, 0, 0), "jaw": (20, 0, 0), **FIST}),
            (1.0, "io", {})]),
        "roar": clip(2.2, [
            (0.0, "lin", {}),
            (0.45, "io", {"root": ((0, 0, 0), (0, -2.4, 0)), "body": (22, 0, 0), "head": (16, 0, 0), "rightArm": (-22, 0, -18), "rFore": (-46, 0, 0),
                          "leftArm": (-26, 0, 18), "lFore": (-46, 0, 0), "rightLeg": (-12, 0, 2), "rShin": (22, 0, 0), "rFoot": (-10, 0, 0),
                          "leftLeg": (-10, 0, -2), "lShin": (22, 0, 0), "lFoot": (-12, 0, 0), **CLAW}),
            (0.72, "back", {"root": ((0, 0, 0), (0, -0.8, 0)), "body": (-26, 0, 0), "head": (-26, 0, 0), "jaw": (34, 0, 0), "rightArm": (10, 0, 44),
                            "rFore": (-34, 0, 14), "rHand": (0, 0, 10), "leftArm": (4, 0, -44), "lFore": (-34, 0, -14), "lHand": (0, 0, -10),
                            "rightLeg": (0, 0, 4), "leftLeg": (0, 0, -4), **CLAW}),
            (1.65, "lin", {"root": ((0, 0, 0), (0, -0.9, 0)), "body": (-29, 0, 0), "head": (-30, 0, 0), "jaw": (37, 0, 0), "rightArm": (12, 0, 49),
                           "rFore": (-38, 0, 14), "rHand": (0, 0, 12), "leftArm": (6, 0, -49), "lFore": (-38, 0, -14), "lHand": (0, 0, -12),
                           "rightLeg": (0, 0, 4), "leftLeg": (0, 0, -4), **CLAW}),
            (2.2, "io", {})]),
    }


def channels(rig):
    out = {}
    for bone, v in rig.items():
        parts = v if isinstance(v[0], (tuple, list)) else (v,)
        ch = {}
        for name, val in zip(("rotation", "position", "scale"), parts):
            if val is not None and val != (0, 0, 0):
                ch[name] = [num(x) if isinstance(x, float) else x for x in val] if isinstance(val, (tuple, list)) else val
        out[bone] = ch
    return out


def loop(rig):
    return {"loop": True, "bones": channels(rig)}


def animations():
    skills = MS.clips()
    lib = {"stance": loop(stance()), "breathe": loop(BREATHE), "walk": loop(WALK), "look": loop(LOOK), "wheel": loop(WHEEL),
           "wings": loop(wings()), "tail": loop(tail()), "sash": loop(SASH), **clips(), **skills}
    for name, cues in CUES.items():
        lib[name]["sound_effects"] = {f"{t:.2f}": {"effect": e} for t, e in cues}
    return {f"{A}.{k}": v for k, v in lib.items()}


import mahoraga_skills as MS

PRE = [
    "v.move = math.lerp(v.move, math.clamp(q.modified_move_speed * 1.8, 0, 1), math.min(1, q.delta_time * 7));",
    "v.g = q.modified_distance_moved * 24;",
    f"v.goal = q.property('{NS}:turn') * 45;",
    "v.left = math.min_angle(v.goal - v.wheel);",
    "v.pulse = math.lerp(v.pulse, math.abs(v.left) > 3 ? 1 : 0, math.min(1, q.delta_time * 9));",
    "v.wheel = v.wheel + v.left * math.min(1, q.delta_time * 5);",
    *MS.SKILL_PRE,
    "v.flare = math.lerp(v.flare, v.cast > 0 ? 1 : v.anger, math.min(1, q.delta_time * 6));",
]
INIT = ["v.move = 0;", "v.g = 0;", "v.goal = 0;", f"v.wheel = q.property('{NS}:turn') * 45;", "v.left = 0;", "v.pulse = 0;", "v.flare = 0;", "v.anger = 0;", "v.quiet = 0;", "v.combo = 0;", *MS.SKILL_INIT]
CUES = {"slash_a": [(0.42, "slash")], "slash_b": [(0.44, "slash")], "smash": [(0.40, "heave"), (0.50, "smash")], "roar": [(0.55, "roar")]}
SWINGS = ("slash_a", "slash_b", "smash")


def controllers():
    n = len(SWINGS)
    states = {"ready": {"transitions": [{name: f"q.is_delayed_attacking && v.combo == {i} && v.cast == 0"} for i, name in enumerate(SWINGS)], "blend_transition": 0.15}}
    for i, name in enumerate(SWINGS):
        states[name] = {"animations": [name], "on_exit": [f"v.combo = {(i + 1) % n};"], "blend_transition": 0.12,
                        "transitions": [{"ready": "q.all_animations_finished || v.cast > 0"}]}
    mood = {
        "calm": {"on_entry": ["v.anger = 0;"], "transitions": [{"roar": "q.has_target && q.life_time >= v.quiet && v.cast == 0"}, {"fight": "q.has_target"}], "blend_transition": 0.2},
        "roar": {"animations": ["roar"], "on_entry": ["v.anger = 1;", "v.quiet = q.life_time + 25;"], "blend_transition": 0.25,
                 "transitions": [{"fight": "q.all_animations_finished || q.is_delayed_attacking || v.cast > 0"}]},
        "fight": {"on_entry": ["v.anger = 0.35;"], "transitions": [{"calm": "!q.has_target"}], "blend_transition": 0.3},
    }
    wheel = {
        "still": {"transitions": [{"turning": "math.abs(v.left) > 20"}]},
        "turning": {"sound_effects": [{"effect": "wheel"}], "transitions": [{"still": "math.abs(v.left) < 4"}]},
    }
    return {f"{C}.attack": {"initial_state": "ready", "states": states}, f"{C}.mood": {"initial_state": "calm", "states": mood},
            f"{C}.wheel": {"initial_state": "still", "states": wheel}, **MS.controller(C)}


def write(rig):
    RIG.update(rig)
    lib = animations()
    MS.arcs(short := {k.rsplit(".", 1)[1]: v for k, v in lib.items()})
    MS.write_data(short)
    wjson(RP / "animations" / "mahoraga.animation.json", {"format_version": "1.8.0", "animations": lib})
    wjson(RP / "animation_controllers" / "mahoraga.animation_controllers.json", {"format_version": "1.10.0", "animation_controllers": controllers()})
    return lib
