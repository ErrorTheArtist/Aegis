G_IDLE = {"ra": ("dir", (-0.3, -0.92, -0.26)), "blade": (-0.2, -0.36, -0.91), "edge": (0, -1, 0), "la": (-15, 0, -3), "rightLeg": (-5, 0, 4), "leftLeg": (9, 0, -5),
          "body": (0, -9, 0), "head": (-3, 10, 0), "waist": (-3, 0, 0), "drop": -0.1}
G_WALK = {"ra": ("dir", (-0.3, -0.95, 0.12)), "blade": (-0.24, -0.34, 0.91), "edge": (0, -1, 0), "la": (-4, 0, -4)}
G_FP = {"hand": (7.5, -6.6, 11.5), "blade": (-0.7, 0.5, 0.52), "edge": (-0.35, -0.75, 0.55)}


def shiver(t0, t1, pose, amp=1.4, step=0.05, fp=False):
    out = []
    n = int(round((t1 - t0) / step))
    for i in range(1, n + 1):
        s = (1 if i % 2 else -1) * amp * (0.5 if i % 3 else 1.0) * (1 - 0.6 * i / n)
        p = dict(pose)
        if fp:
            x, y, z = p["hand"]
            p["hand"] = (x + s * 0.07, y + s * 0.1, z)
        else:
            p["body"] = tuple(v + d for v, d in zip(p.get("body", (0, 0, 0)), (0, s * 0.8, 0)))
            p["la"] = tuple(v + d for v, d in zip(p.get("la", (0, 0, 0)), (s, 0, 0)))
            p["waist"] = tuple(v + d for v, d in zip(p.get("waist", (0, 0, 0)), (s * 0.5, 0, 0)))
        out.append((round(t0 + i * step, 3), "lin", p))
    return out


S1_WIND = {"ra": ("dir", (-0.85, 0.12, 0.2)), "blade": (-0.55, 0.3, 0.78), "edge": (-1, 0, -0.6), "la": (-34, 0, -16), "body": (0, 34, 0), "head": (0, -34, 0), "waist": (4, 0, 0),
           "rightLeg": (12, 0, 5), "leftLeg": (-16, 0, -5), "drop": -0.6}
S1_CUT = {"ra": ("dir", (0.72, -0.12, -0.68)), "blade": (0.9, -0.08, -0.42), "edge": (0.42, 0, 0.9), "la": (30, 0, -26), "body": (0, -34, 0), "head": (0, 34, 0), "waist": (12, 0, 0),
          "rightLeg": (-28, 0, 4), "leftLeg": (20, 0, -4), "drop": -1.3}
S2_WIND = {"ra": ("dir", (0.62, -0.66, -0.42)), "blade": (0.7, -0.5, 0.5), "edge": (0.5, -0.2, -0.9), "la": (24, 0, -20), "body": (0, -30, 0), "head": (0, 30, 0), "waist": (14, 0, 0),
           "rightLeg": (-24, 0, 4), "leftLeg": (18, 0, -4), "drop": -1.4}
S2_CUT = {"ra": ("dir", (-0.72, 0.6, -0.4)), "blade": (-0.66, 0.74, -0.1), "edge": (-0.5, 0.45, 0.8), "la": (-20, 0, -30), "body": (0, 30, 0), "head": (0, -30, 0), "waist": (-8, 0, 0),
          "rightLeg": (-14, 0, 4), "leftLeg": (12, 0, -4), "drop": -0.4}
S3_WIND = {"ra": ("dir", (-0.12, 0.96, 0.14)), "blade": (0.1, 0.42, 0.9), "edge": (0, 0.9, -0.42), "la": (-52, 0, -10), "body": (0, 14, 0), "head": (0, -14, 0), "waist": (-12, 0, 0),
           "rightLeg": (10, 0, 4), "leftLeg": (-14, 0, -4), "drop": -0.4}
S3_CUT = {"ra": ("dir", (0.26, -0.42, -0.87)), "blade": (0.2, -0.06, -0.98), "edge": (0, -1, 0.06), "la": (34, 0, -22), "body": (0, -18, 0), "head": (0, 18, 0), "waist": (26, 0, 0),
          "rightLeg": (-38, 0, 4), "leftLeg": (30, 0, -4), "drop": -2.3}
S4_WIND = {"ra": ("dir", (0.55, -0.1, -0.8)), "blade": (0.86, 0.12, 0.48), "edge": (0.4, 0, -1), "la": (-30, 0, -40), "body": (0, -38, 0), "head": (0, 38, 0), "waist": (10, 0, 0),
           "rightLeg": (-20, 0, 6), "leftLeg": (18, 0, -6), "drop": -1.8}
S4_MID = {"ra": ("dir", (-0.75, 0.05, -0.65)), "blade": (-0.72, 0.06, -0.69), "edge": (-0.65, 0, 0.7), "la": (10, 0, -60), "root": (0, 170, 0), "body": (0, 10, 0), "waist": (8, 0, 0),
          "rightLeg": (-26, 0, 6), "leftLeg": (26, 0, -6), "drop": -2.0}
S4_CUT = {"ra": ("dir", (-0.95, 0.02, 0.1)), "blade": (-0.95, 0.12, 0.3), "edge": (0.3, 0, 1), "la": (20, 0, -58), "root": (0, 360, 0), "body": (0, 36, 0), "head": (0, -36, 0), "waist": (14, 0, 0),
          "rightLeg": (-34, 0, 8), "leftLeg": (30, 0, -8), "drop": -2.4}

K_WIND = {"ra": ("dir", (-0.6, -0.42, 0.7)), "blade": (-0.3, -0.12, 0.95), "edge": (-0.2, -1, 0), "la": (-66, 0, 18), "body": (0, 44, 0), "head": (-4, -44, 0), "waist": (24, 0, 0),
          "rightLeg": (30, 0, 8), "leftLeg": (-38, 0, -6), "drop": -2.9}
K_LOAD = {**K_WIND, "ra": ("dir", (-0.66, -0.2, 0.74)), "blade": (-0.34, 0.12, 0.93), "body": (0, 52, 0), "head": (-4, -52, 0), "waist": (28, 0, 0), "drop": -3.4}
K_CUT = {"ra": ("dir", (0.78, 0.08, -0.62)), "blade": (0.9, 0.2, -0.38), "edge": (0.36, 0.3, 0.88), "la": (46, 0, -34), "body": (0, -46, 0), "head": (0, 46, 0), "waist": (20, 0, 0),
         "rightLeg": (-46, 0, 6), "leftLeg": (38, 0, -6), "drop": -3.0}
H_BOW = {"ra": ("dir", (-0.34, -0.94, -0.06)), "blade": (-0.3, -0.38, -0.88), "edge": (0, -1, 0), "la": (0, 0, -4), "body": (0, 0, 0), "head": (26, 0, 0), "waist": (4, 0, 0),
         "rightLeg": (0, 0, 4), "leftLeg": (0, 0, -4), "drop": 0.0}
H_GLARE = {"ra": ("dir", (-0.82, -0.56, -0.12)), "blade": (-0.66, -0.36, -0.66), "edge": (0, -1, 0), "la": (-6, 0, -46), "body": (-10, 0, 0), "head": (-8, 0, 0), "waist": (-8, 0, 0),
           "rightLeg": (-6, 0, 11), "leftLeg": (6, 0, -11), "drop": -0.5}
T_CROUCH = {"ra": ("dir", (-0.3, -0.7, -0.6)), "blade": (-0.2, 0.5, -0.84), "edge": (0, -1, 0), "la": (-20, 0, -10), "waist": (18, 0, 0), "rightLeg": (-20, 0, 4), "leftLeg": (-10, 0, -4), "drop": -1.4}
T_UP = {"ra": ("dir", (0.06, 0.99, -0.1)), "blade": (0.0, 1.0, 0.04), "edge": (0, 0, -1), "la": (8, 0, -34), "body": (0, 12, 0), "head": (-26, -12, 0), "waist": (-9, 0, 0),
        "rightLeg": (-8, 0, 8), "leftLeg": (10, 0, -8), "drop": -0.5}
T_BACK = {**T_UP, "ra": ("dir", (-0.05, 0.93, 0.36)), "blade": (0.0, 0.5, 0.87), "edge": (0, 0.87, -0.5), "waist": (-18, 0, 0), "head": (-10, -12, 0)}
T_CUT = {"ra": ("dir", (0.3, -0.36, -0.88)), "blade": (0.1, 0.14, -0.98), "edge": (0, -0.98, -0.14), "la": (48, 0, -30), "body": (0, -22, 0), "head": (-14, 22, 0), "waist": (36, 0, 0),
         "rightLeg": (-48, 0, 5), "leftLeg": (40, 0, -5), "drop": -3.4}

R_UP = {**G_IDLE, "ra": ("dir", (-0.35, -0.2, -0.92)), "blade": (0.05, 0.86, -0.5), "edge": (0, -0.5, -0.86), "head": (-4, 14, 0)}
R_ON = {**G_IDLE, "ra": ("dir", (-0.22, -0.4, -0.89)), "blade": (0.0, 0.5, 0.87), "edge": (0, 0.87, -0.5), "body": (0, -4, 0), "head": (-2, 4, 0), "la": (-15, 0, -3), "rightLeg": (-2, 0, 5), "leftLeg": (4, 0, -5)}
V_UP = {**G_IDLE, "ra": ("dir", (0.42, -0.14, -0.9)), "blade": (0.02, 1.0, 0.02), "edge": (-0.3, 0, -1), "body": (0, 6, 0), "head": (0, -4, 0), "rightLeg": (0, 0, 2), "leftLeg": (0, 0, -2), "drop": 0.0}
V_DOWN = {**G_IDLE, "ra": ("dir", (-0.84, -0.5, -0.2)), "blade": (-0.86, -0.42, -0.3), "edge": (0.3, -0.6, -0.7), "body": (0, 10, 0), "head": (6, -8, 0), "la": (-15, 0, -3), "drop": -0.1}
C_SET = {**G_IDLE, "ra": ("dir", (0.18, -0.36, -0.92)), "blade": (0.0, -0.93, -0.36), "edge": (0, 0.36, -0.93), "waist": (4, 0, 0), "head": (0, 4, 0)}
C_ON = {"ra": ("dir", (0.4, -0.56, -0.74)), "blade": (0.02, -0.92, -0.39), "edge": (0, 0.39, -0.92), "two": 1.0, "la": (-50, 0, 20), "waist": (7, 0, 0), "body": (0, 0, 0), "head": (2, 0, 0),
        "rightLeg": (2, 0, 6), "leftLeg": (-2, 0, -6), "drop": -0.1}
M_OUT = {**G_IDLE, "ra": ("dir", (-0.62, -0.38, -0.68)), "blade": (-0.2, 0.0, -0.98), "edge": (0, -1, 0), "head": (2, 14, 0), "body": (0, 4, 0)}


def moulinet(t0, turn, pose, count, tilt=0.22):
    import math
    out = []
    for i in range(1, count * 4 + 1):
        a = math.radians(90 * i)
        d = (-tilt, -math.sin(a), -math.cos(a))
        e = (0, -math.cos(a), math.sin(a))
        out.append((round(t0 + turn * i / 4, 3), "lin", {**pose, "blade": d, "edge": e}))
    return out


def moulinet_fp(t0, turn, pose, count):
    import math
    x, y, z = pose["hand"]
    out = []
    for i in range(1, count * 4 + 1):
        a = math.radians(90 * i)
        d = (-0.34 * math.cos(a) - 0.12, -math.sin(a), math.cos(a) * 0.9 + 0.1)
        e = (0.1, -math.cos(a), -math.sin(a))
        out.append((round(t0 + turn * i / 4, 3), "lin", {"hand": (x, y + 0.5 * math.sin(a), z), "blade": d, "edge": e}))
    return out


F1_WIND = {"hand": (13, -3.5, 10), "blade": (0.5, 0.75, 0.42), "edge": (-0.8, 0.3, 0.5)}
F1_CUT = {"hand": (-3, -6, 12.5), "blade": (-0.9, 0.12, 0.42), "edge": (-0.4, 0, -0.9)}
F2_WIND = {"hand": (-2, -7.0, 13), "blade": (-0.8, 0.12, 0.58), "edge": (0.2, 0.95, 0.1)}
F2_CUT = {"hand": (12, -1, 11), "blade": (0.5, 0.82, 0.3), "edge": (0.7, 0.3, -0.6)}
F3_WIND = {"hand": (6, 1.5, 9), "blade": (0.12, 0.95, -0.25), "edge": (0, 0.25, 0.95)}
F3_CUT = {"hand": (5, -7, 13.5), "blade": (-0.5, 0.16, 0.85), "edge": (0, -1, 0.1)}
F4_WIND = {"hand": (-5, -5.5, 11), "blade": (-0.95, 0.12, 0.3), "edge": (0.4, 0, 0.9)}
F4_CUT = {"hand": (7.5, -4.8, 13.5), "blade": (0.62, 0.55, 0.56), "edge": (0.5, 0, -0.86)}
FK_WIND = {"hand": (9.5, -5.6, 11), "blade": (0.3, 0.72, 0.62), "edge": (-0.6, -0.4, 0.6)}
FK_CUT = {"hand": (-5, -3.5, 13), "blade": (-0.86, 0.42, 0.3), "edge": (-0.4, 0.2, -0.9)}
FH_LOW = {"hand": (9.5, -8.8, 12), "blade": (-0.5, 0.42, 0.76), "edge": (0, -0.9, 0.5)}
FH_OPEN = {"hand": (13, -6.5, 11.5), "blade": (0.1, 0.86, 0.5), "edge": (0, -0.5, 0.86)}
FT_LOW = {"hand": (8, -8.5, 12), "blade": (-0.45, 0.5, 0.74), "edge": (0, -0.8, 0.6)}
FT_UP = {"hand": (6.5, -0.5, 10.5), "blade": (-0.16, 0.98, 0.1), "edge": (0, -0.1, 1)}
FT_BACK = {"hand": (6, -1.0, 11), "blade": (-0.12, 0.97, 0.0), "edge": (0, 0, 1)}
FT_CUT = {"hand": (5, -7.0, 14), "blade": (-0.5, 0.2, 0.84), "edge": (0, -1, 0.2)}
FR_ON = {"hand": (9.5, -4.6, 10), "blade": (0.3, 0.94, 0.14), "edge": (-0.2, 0, 1)}
FV_UP = {"hand": (1.5, -6.5, 11.5), "blade": (-0.08, 0.99, 0.08), "edge": (-0.5, 0, 0.86)}
FC_ON = {"hand": (3, -5.0, 11.5), "blade": (-0.1, -0.9, 0.42), "edge": (0, 0.42, 0.9)}
FM_OUT = {"hand": (7, -5, 13.5), "blade": (-0.46, 0.0, 1.0), "edge": (0.1, -1, 0)}


def cut(wind, blow, t0, t1, rest, end, home, ease="out"):
    return [(0.0, "lin", home), (t0, "io", wind), (t1, ease, blow), (rest, "lin", blow), (end, "io", home)]


ANIMS = {
    "stance": (G_IDLE, G_WALK, G_FP),
    "slash1": (cut(S1_WIND, S1_CUT, 0.1, 0.2, 0.32, 0.5, G_IDLE), cut(F1_WIND, F1_CUT, 0.1, 0.2, 0.32, 0.5, G_FP), 0.5),
    "slash2": (cut(S2_WIND, S2_CUT, 0.1, 0.2, 0.32, 0.5, G_IDLE), cut(F2_WIND, F2_CUT, 0.1, 0.2, 0.32, 0.5, G_FP), 0.5),
    "slash3": (cut(S3_WIND, S3_CUT, 0.12, 0.22, 0.36, 0.55, G_IDLE), cut(F3_WIND, F3_CUT, 0.12, 0.22, 0.36, 0.55, G_FP), 0.55),
    "slash4": ([(0.0, "lin", G_IDLE), (0.12, "io", S4_WIND), (0.22, "in", S4_MID), (0.32, "out", S4_CUT), (0.56, "lin", S4_CUT), (0.8, "io", {**G_IDLE, "root": (0, 360, 0)})],
               [(0.0, "lin", G_FP), (0.12, "io", F4_WIND), (0.32, "out", F4_CUT), (0.56, "lin", F4_CUT), (0.8, "io", G_FP)], 0.8),
    "gryphon_kamusari": ([(0.0, "lin", G_IDLE), (0.2, "io", K_WIND), (0.35, "io", K_LOAD), *shiver(0.35, 0.5, K_LOAD, 1.6), (0.6, "out", K_CUT), *shiver(0.6, 1.0, K_CUT, 1.8), (1.5, "io", G_IDLE)],
                         [(0.0, "lin", G_FP), (0.2, "io", FK_WIND), *shiver(0.2, 0.5, FK_WIND, 2.0, fp=True), (0.6, "out", FK_CUT), *shiver(0.6, 1.0, FK_CUT, 2.0, fp=True), (1.5, "io", G_FP)], 1.5),
    "gryphon_haoshoku": ([(0.0, "lin", G_IDLE), (0.3, "io", H_BOW), (0.4, "lin", H_BOW), (0.5, "out", H_GLARE), *shiver(0.5, 2.0, H_GLARE, 1.8), (2.6, "io", G_IDLE)],
                         [(0.0, "lin", G_FP), (0.3, "io", FH_LOW), (0.4, "lin", FH_LOW), (0.5, "out", FH_OPEN), *shiver(0.5, 2.0, FH_OPEN, 2.2, fp=True), (2.6, "io", G_FP)], 2.6),
    "gryphon_heaven": ([(0.0, "lin", G_IDLE), (0.14, "io", T_CROUCH), (0.32, "out", T_UP), *shiver(0.32, 0.87, T_UP, 1.6), (0.97, "io", T_BACK), (1.07, "in", T_CUT), *shiver(1.07, 1.62, T_CUT, 1.8),
                        (2.2, "io", G_IDLE)],
                       [(0.0, "lin", G_FP), (0.14, "io", FT_LOW), (0.32, "out", FT_UP), *shiver(0.32, 0.87, FT_UP, 2.0, fp=True), (0.97, "io", FT_BACK), (1.07, "in", FT_CUT),
                        *shiver(1.07, 1.62, FT_CUT, 2.0, fp=True), (2.2, "io", G_FP)], 2.2),
}

IDLES = {
    "shoulder": ([(0.0, "lin", G_IDLE), (0.35, "io", R_UP), (0.65, "io", R_ON), (1.1, "io", {**R_ON, "head": (-4, 34, 0), "body": (0, 2, 0)}), (1.9, "lin", {**R_ON, "head": (-4, 36, 0), "body": (0, 2, 0)}),
                  (2.4, "io", {**R_ON, "head": (-6, -28, 0), "body": (0, -8, 0)}), (3.2, "lin", {**R_ON, "head": (-6, -30, 0), "body": (0, -8, 0)}), (3.6, "io", R_UP), (4.0, "io", G_IDLE)],
                 [(0.0, "lin", G_FP), (0.5, "io", FR_ON), (3.4, "lin", {**FR_ON, "hand": (9.5, -4.2, 10)}), (4.0, "io", G_FP)], 4.0),
    "salute": ([(0.0, "lin", G_IDLE), (0.5, "io", V_UP), (1.9, "lin", {**V_UP, "waist": (-2, 0, 0)}), (2.15, "out", V_DOWN), (2.7, "lin", V_DOWN), (3.2, "io", G_IDLE)],
               [(0.0, "lin", G_FP), (0.5, "io", FV_UP), (1.9, "lin", {**FV_UP, "hand": (1.5, -6.2, 11.5)}), (2.15, "out", F2_CUT), (2.7, "lin", F2_CUT), (3.2, "io", G_FP)], 3.2),
    "plant": ([(0.0, "lin", G_IDLE), (0.4, "io", {**C_SET, "ra": ("dir", (0.1, 0.4, -0.9))}), (0.55, "in", C_SET), (0.95, "io", C_ON), (2.0, "io", {**C_ON, "head": (2, 24, 0), "waist": (5, 0, 0)}),
               (2.6, "lin", {**C_ON, "head": (2, 25, 0), "waist": (5, 0, 0)}), (3.3, "io", {**C_ON, "head": (8, -10, 0)}), (3.9, "lin", C_ON), (4.2, "io", C_SET), (4.4, "io", {**C_SET, "ra": ("dir", (-0.1, 0.2, -0.95))}),
               (4.8, "io", G_IDLE)],
              [(0.0, "lin", G_FP), (0.55, "io", FC_ON), (4.3, "lin", {**FC_ON, "hand": (3, -4.7, 11.5)}), (4.8, "io", G_FP)], 4.8),
    "moulinet": ([(0.0, "lin", G_IDLE), (0.3, "io", M_OUT), *moulinet(0.3, 0.36, M_OUT, 3), (1.6, "lin", M_OUT), (2.0, "io", G_IDLE)],
                 [(0.0, "lin", G_FP), (0.3, "io", FM_OUT), *moulinet_fp(0.3, 0.36, FM_OUT, 3), (1.6, "lin", FM_OUT), (2.0, "io", G_FP)], 2.0),
}
SPINS = {"slash4": 0.6}
