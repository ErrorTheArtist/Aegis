STANCES, GESTURES, RESTS = {}, {}, {}


def over(base, pose):
    out = {}
    for k, v in pose.items():
        b = base.get(k)
        if b is None:
            out[k] = v
        elif isinstance(v, tuple):
            out[k] = tuple(round(x - y, 2) for x, y in zip(v, b))
        else:
            out[k] = round(v - b, 3)
    return out


def flip(pose):
    out = {k: v for k, v in pose.items() if not isinstance(v, tuple)}
    swap = {"rightArm": "leftArm", "leftArm": "rightArm", "rightLeg": "leftLeg", "leftLeg": "rightLeg"}
    for k, v in pose.items():
        if isinstance(v, tuple):
            out[swap.get(k, k)] = (v[0], -v[1], -v[2])
    return out


def stance(kind, rest, full, length, hold=0.3):
    up = round(length * 0.42, 2)
    top = {**rest, **full}
    RESTS[kind] = rest
    STANCES[kind] = ([(0.0, "lin", rest), (up, "io", top), (round(up + hold, 2), "lin", top), (length, "io", rest)], length)


def gesture(kind, name, length, keys, tremble=None, spin=None):
    base = RESTS.get(kind, {})
    steps = [(0.0, "lin", {})] + [(t, e, over(base, p)) for t, e, p in keys] + [(length, "io", {} if spin is None else {"root": (0, 360, 0)})]
    GESTURES.setdefault(kind, {})[name] = {"keys": steps, "length": length, "tremble": tremble, "spin": spin}


HEAVY = {"waist": (6, 10, 0), "body": (5, 6, 0), "head": (-9, -14, 0), "rightArm": (-24, -12, 18), "leftArm": (-46, 14, -16), "rightLeg": (12, 14, 6),
         "leftLeg": (-14, -12, -6), "drop": -0.9}
stance("heavy", HEAVY, {"waist": (3, 10, 0), "body": (-2, 6, 0), "head": (-3, -14, 0), "rightArm": (-19, -12, 25), "leftArm": (-41, 14, -23), "drop": -0.4}, 3.4)
H_OPEN = {"waist": (6, 0, 0), "body": (4, 0, 0), "head": (-2, 0, 0), "rightArm": (-66, -6, 16), "leftArm": (-66, 6, -16), "drop": -0.9}
H_KNOCK = {**H_OPEN, "rightArm": (-66, -36, 6), "leftArm": (-66, 36, -6), "head": (4, 0, 0)}
gesture("heavy", "knuckles", 2.4, [(0.4, "io", H_OPEN), (0.55, "in", H_KNOCK), (0.95, "io", H_OPEN), (1.1, "in", H_KNOCK), (1.7, "lin", H_KNOCK)])
H_NOSE = {"waist": (4, 6, 0), "body": (0, 4, 0), "head": (-24, 26, 4), "rightArm": (-10, -8, 16), "leftArm": (-18, 10, -16)}
H_NOSE2 = {**H_NOSE, "head": (-30, 30, 4)}
H_OTHER = {**H_NOSE, "waist": (4, 14, 0), "head": (-22, -34, -4)}
H_OTHER2 = {**H_OTHER, "head": (-28, -38, -4)}
gesture("heavy", "sniff", 3.6, [(0.5, "io", H_NOSE), (0.7, "io", H_NOSE2), (0.9, "io", H_NOSE), (1.1, "io", H_NOSE2), (1.3, "io", H_NOSE), (1.9, "io", H_OTHER),
                               (2.1, "io", H_OTHER2), (2.3, "io", H_OTHER), (2.5, "io", H_OTHER2), (2.9, "lin", H_OTHER)])
H_SCRUB = {"waist": (4, 8, 0), "body": (2, 4, -4), "head": (8, -10, -18), "rightArm": (-164, 10, -14), "leftArm": (-14, 8, -14)}
H_SCRUB2 = {**H_SCRUB, "rightArm": (-150, 16, -10), "head": (10, -12, -14)}
gesture("heavy", "scratch", 3.0, [(0.5, "io", H_SCRUB)] + [(round(0.68 + 0.18 * i, 2), "io", (H_SCRUB2, H_SCRUB)[i % 2]) for i in range(8)] + [(2.2, "lin", H_SCRUB)])
H_FLEX = {"waist": (-4, 0, 0), "body": (-8, 0, 0), "head": (-6, -34, 0), "rightArm": (-10, 0, 112), "leftArm": (-10, 0, -112), "rightLeg": (0, 14, 9),
          "leftLeg": (0, -14, -9), "drop": -0.3}
H_FLEX2 = {**H_FLEX, "body": (-8, -14, 0), "head": (-6, -30, -6), "rightArm": (-34, 0, 132), "leftArm": (-4, 0, -128)}
H_FLEX3 = {**H_FLEX, "body": (-8, 14, 0), "head": (-6, 30, 6), "rightArm": (-4, 0, 128), "leftArm": (-34, 0, -132)}
gesture("heavy", "flex", 3.4, [(0.5, "io", H_FLEX), (0.9, "out", H_FLEX2), (1.5, "lin", H_FLEX2), (1.9, "io", H_FLEX3), (2.6, "lin", H_FLEX3)], (0.9, 2.6, 7.0, 0.8))

MON = {"waist": (14, 0, 0), "head": (-14, 0, 0), "rightArm": (-28, 0, 9), "leftArm": (-20, 0, -9), "rightLeg": (6, 6, 8), "leftLeg": (-6, -6, -8), "drop": -0.35}
stance("monster", MON, {"waist": (9, 0, 0), "head": (-8, 0, 0), "rightArm": (-24, 0, 15), "leftArm": (-16, 0, -15), "drop": 0.0}, 4.2, 0.4)
M_LOW = {"waist": (30, 0, 0), "head": (6, 0, 0), "rightArm": (-52, 0, 12), "leftArm": (-52, 0, -12), "drop": -0.6}
gesture("monster", "sniff", 4.4, [(0.7, "io", M_LOW), (1.0, "io", {**M_LOW, "waist": (30, 14, 0), "head": (2, 12, 0)}), (1.2, "io", {**M_LOW, "waist": (31, 16, 0), "head": (8, 14, 0)}),
                                  (1.4, "io", {**M_LOW, "waist": (30, 18, 0), "head": (2, 14, 0)}), (2.2, "io", {**M_LOW, "waist": (30, -16, 0), "head": (2, -12, 0)}),
                                  (2.4, "io", {**M_LOW, "waist": (31, -18, 0), "head": (8, -14, 0)}), (2.6, "io", {**M_LOW, "waist": (30, -18, 0), "head": (2, -14, 0)}),
                                  (3.4, "io", {"waist": (6, 0, 0), "head": (-26, 0, 0), "rightArm": (-20, 0, 14), "leftArm": (-14, 0, -14)})])
M_HIGH = {"waist": (16, -8, 0), "head": (-14, 8, 0), "rightArm": (-84, 0, 14), "leftArm": (-26, 0, -14), "drop": -0.3}
M_HIT = {"waist": (22, 6, 0), "head": (-18, -6, 0), "rightArm": (-34, 0, 8), "leftArm": (-26, 0, -14), "drop": -0.6}
gesture("monster", "drum", 3.2, [(0.4, "io", M_HIGH), (0.58, "in", M_HIT), (0.95, "io", flip(M_HIGH)), (1.13, "in", flip(M_HIT)), (1.5, "io", M_HIGH), (1.68, "in", M_HIT),
                                 (2.05, "io", flip(M_HIGH)), (2.23, "in", flip(M_HIT)), (2.6, "lin", flip(M_HIT))])
M_REACH = {"waist": (22, -14, 0), "head": (-12, 10, 0), "rightArm": (-62, -6, 10), "leftArm": (-24, 0, -14), "drop": -0.5}
M_DRAG = {"waist": (24, 16, 0), "head": (-14, -10, 0), "rightArm": (10, 0, 14), "leftArm": (-34, 0, -14), "drop": -0.5}
gesture("monster", "claw", 3.0, [(0.45, "io", M_REACH), (0.85, "in", M_DRAG), (1.25, "io", M_REACH), (1.65, "in", M_DRAG), (2.2, "lin", M_DRAG)])
M_YAWN = {"waist": (-6, 0, 0), "head": (-30, 0, 0), "rightArm": (-20, 0, 78), "leftArm": (-20, 0, -78), "drop": 0.1}
gesture("monster", "stretch", 4.0, [(0.6, "io", {"waist": (20, 0, 0), "head": (6, 0, 0), "rightArm": (-40, -10, 4), "leftArm": (-40, 10, -4), "drop": -0.6}), (1.5, "io", M_YAWN),
                                    (2.5, "lin", {**M_YAWN, "head": (-34, 0, 0), "rightArm": (-20, 0, 84), "leftArm": (-20, 0, -84)}), (3.1, "io", {"waist": (16, 0, 0), "head": (0, 16, 0)}),
                                    (3.3, "io", {"waist": (16, 0, 0), "head": (0, -16, 0)}), (3.5, "io", {"waist": (16, 0, 0), "head": (0, 10, 0)})], (1.5, 2.5, 5.0, 0.8))

B_BASE = {"waist": (8, 0, 0), "head": (-7, 0, 0), "rightArm": (-45, -14, 19), "leftArm": (-45, 14, -19)}
RESTS["bound"] = B_BASE
B_GUARD = {"waist": (12, 0, 0), "head": (-6, 0, 0), "rightArm": (-70, -16, 10), "leftArm": (-70, 16, -10)}
B_JAB = {"waist": (14, 0, 0), "body": (0, -20, 0), "head": (-10, 20, 0), "rightArm": (-94, -4, 4), "leftArm": (-46, 14, -14)}
gesture("bound", "spar", 2.8, [(0.3, "io", B_GUARD), (0.42, "out", B_JAB), (0.62, "io", B_GUARD), (0.74, "out", flip(B_JAB)), (0.94, "io", B_GUARD), (1.06, "out", B_JAB),
                               (1.3, "io", B_GUARD), (1.6, "io", {**B_GUARD, "body": (0, 26, 0), "head": (-6, -26, 0), "leftArm": (-60, 16, -10), "rightArm": (-30, -10, 26)}),
                               (1.76, "out", {**B_JAB, "rightArm": (-106, -4, 4), "waist": (20, 0, 0)}), (2.2, "lin", {**B_JAB, "rightArm": (-104, -4, 4), "waist": (18, 0, 0)})])
B_FOLD = {"waist": (-4, 0, 0), "head": (6, 0, 0), "rightArm": (-58, -40, 2), "leftArm": (-46, 40, -2)}
gesture("bound", "fold", 3.6, [(0.5, "io", B_FOLD), (1.2, "lin", B_FOLD), (1.5, "io", {**B_FOLD, "head": (-10, 0, 0)}), (1.8, "io", {**B_FOLD, "head": (8, 0, 0)}),
                               (2.1, "io", {**B_FOLD, "head": (-8, 22, 0)}), (2.9, "lin", {**B_FOLD, "head": (-8, 24, 0)})])
gesture("bound", "roll", 3.0, [(0.45, "io", {"head": (14, 0, 26), "rightArm": (-28, 0, 26), "leftArm": (-28, 0, -26)}), (0.9, "io", {"head": (22, 0, 0), "rightArm": (-18, 0, 30), "leftArm": (-18, 0, -30)}),
                               (1.35, "io", {"head": (14, 0, -26), "rightArm": (-28, 0, 26), "leftArm": (-28, 0, -26)}), (1.8, "io", {"head": (-24, 0, 0), "rightArm": (4, 0, 44), "leftArm": (4, 0, -44), "waist": (-6, 0, 0)}),
                               (2.3, "lin", {"head": (-26, 0, 0), "rightArm": (4, 0, 48), "leftArm": (4, 0, -48), "waist": (-7, 0, 0)})])
gesture("bound", "puff", 2.8, [(0.7, "io", {"waist": (-10, 0, 0), "head": (-18, 0, 0), "rightArm": (6, 0, 48), "leftArm": (6, 0, -48)}),
                               (0.95, "lin", {"waist": (-11, 0, 0), "head": (-20, 0, 0), "rightArm": (6, 0, 50), "leftArm": (6, 0, -50)}),
                               (1.2, "out", {"waist": (22, 0, 0), "head": (-8, 0, 0), "rightArm": (-4, 0, 22), "leftArm": (-4, 0, -22)}),
                               (2.1, "lin", {"waist": (24, 0, 0), "head": (-6, 0, 0), "rightArm": (-4, 0, 20), "leftArm": (-4, 0, -20)})], (1.2, 2.1, 8.0, 0.9))

S_BASE = {"rightArm": (-9, 0, 12), "leftArm": (-9, 0, -12), "drop": 0.6}
RESTS["sun"] = S_BASE
S_CLUTCH = {"waist": (-8, 0, 0), "head": (-26, 0, 0), "rightArm": (-40, -40, 0), "leftArm": (-40, 40, 0), "drop": 0.0}
S_FOLD = {"waist": (30, 0, 0), "head": (4, 0, 0), "rightArm": (-44, -40, 0), "leftArm": (-44, 40, 0), "rightLeg": (-6, 0, 6), "leftLeg": (-6, 0, -6), "drop": -1.0}
S_SLAP = {**S_FOLD, "rightArm": (-14, 0, 6)}
gesture("sun", "laugh", 3.6, [(0.35, "io", S_CLUTCH), (1.2, "lin", S_CLUTCH), (1.55, "io", S_FOLD), (1.75, "in", S_SLAP), (1.95, "io", S_FOLD), (2.15, "in", S_SLAP), (2.5, "io", S_FOLD),
                              (2.9, "io", S_CLUTCH)], (0.35, 2.9, 5.0, 2.4))
S_BEAT = {"waist": (4, 0, 8), "body": (0, 12, 0), "head": (-10, -12, -10), "rightArm": (-20, 0, 128), "leftArm": (-30, 0, -46), "rightLeg": (-32, 0, 12), "leftLeg": (4, 0, -4), "drop": 0.8}
S_DIP = {"waist": (10, 0, 0), "head": (-4, 0, 0), "rightArm": (-60, 0, 40), "leftArm": (-60, 0, -40), "rightLeg": (-6, 0, 10), "leftLeg": (-6, 0, -10), "drop": -1.0}
gesture("sun", "dance", 3.4, [(0.25, "io", S_DIP)] + [(round(0.5 + 0.25 * i, 2), "io", (S_BEAT, S_DIP, flip(S_BEAT), S_DIP)[i % 4]) for i in range(10)] +
        [(3.0, "io", {"head": (-20, 0, 0), "rightArm": (-10, 0, 140), "leftArm": (-10, 0, -140), "rightLeg": (0, 0, 10), "leftLeg": (0, 0, -10), "drop": 0.0})])
S_LIE = {"root": (-58, 0, 0), "waist": (6, 0, 0), "head": (24, 0, 6), "rightArm": (-168, -24, 0), "leftArm": (-168, 24, 0), "rightLeg": (-6, 0, 2), "leftLeg": (-26, 0, 10), "drop": 9.0, "fwd": 10.0}
S_LIE2 = {**S_LIE, "head": (20, 0, -6), "drop": 10.6, "leftLeg": (-16, 0, 10)}
gesture("sun", "lounge", 5.6, [(0.35, "io", {"waist": (14, 0, 0), "rightLeg": (-10, 0, 0), "leftLeg": (-10, 0, 0), "rightArm": (30, 0, 10), "leftArm": (30, 0, -10), "drop": -1.2}), (1.0, "io", S_LIE),
                               (1.9, "io", S_LIE2), (2.8, "io", S_LIE), (3.7, "io", S_LIE2), (4.5, "io", S_LIE)])
S_TUCK = {"waist": (18, 0, 0), "rightArm": (-50, 0, -40), "leftArm": (-50, 0, 40), "rightLeg": (-8, 0, 0), "leftLeg": (-8, 0, 0), "drop": -1.6}
S_TOP = {"head": (-8, 0, 0), "rightArm": (-10, 0, 96), "leftArm": (-10, 0, -96), "rightLeg": (-20, 0, 4), "leftLeg": (10, 0, -4)}
gesture("sun", "twirl", 2.6, [(0.4, "io", S_TUCK), (0.75, "out", {**S_TOP, "root": (0, 90, 0), "drop": 7.0}), (1.2, "lin", {**S_TOP, "root": (0, 250, 0), "drop": 8.0}),
                              (1.6, "in", {**S_TUCK, "root": (0, 360, 0)}), (1.95, "out", {"root": (0, 360, 0), "head": (-16, 0, 0), "rightArm": (-20, 0, 118), "leftArm": (-20, 0, -118), "drop": 0.6}),
                              (2.2, "lin", {"root": (0, 360, 0), "head": (-16, 0, 0), "rightArm": (-20, 0, 122), "leftArm": (-20, 0, -122), "drop": 0.6})], None, 1.6)

GOLD = {"body": (-2, 0, 0), "head": (6, 0, 0), "rightArm": (-16, 0, 12), "leftArm": (-66, 32, 0), "rightLeg": (0, 8, 3), "leftLeg": (0, -8, -3), "drop": 0.0}
stance("golden", GOLD, {"body": (-6, 0, 0), "head": (2, 0, 0), "rightArm": (-13, 0, 17), "leftArm": (-69, 32, 0)}, 4.6, 0.5)
G_PRAY = {"rightArm": (-74, -30, 0), "leftArm": (-74, 30, 0), "head": (4, 0, 0), "body": (0, 0, 0)}
G_BOW = {**G_PRAY, "waist": (28, 0, 0), "head": (16, 0, 0), "drop": -0.4}
gesture("golden", "bow", 4.0, [(0.6, "io", G_PRAY), (1.0, "lin", G_PRAY), (1.6, "io", G_BOW), (2.4, "lin", G_BOW), (3.0, "io", G_PRAY), (3.3, "lin", G_PRAY)])
G_LOAD = {"body": (0, 20, 0), "head": (2, -20, 0), "rightArm": (-20, 0, 22), "leftArm": (-70, 26, 0), "rightLeg": (14, 12, 5), "leftLeg": (-14, -8, -5), "drop": -0.9}
G_PUSH = {"body": (0, -22, 0), "head": (2, 22, 0), "rightArm": (-90, 4, 0), "leftArm": (-24, 0, -20), "rightLeg": (-16, 8, 5), "leftLeg": (16, -12, -5), "drop": -1.1}
gesture("golden", "form", 5.4, [(0.8, "io", G_LOAD), (1.7, "io", G_PUSH), (2.1, "lin", G_PUSH), (2.9, "io", flip(G_LOAD)), (3.8, "io", flip(G_PUSH)), (4.3, "lin", flip(G_PUSH))])
G_SIT = {"rightLeg": (-88, -24, 0), "leftLeg": (-88, 24, 0), "rightArm": (-40, -18, 6), "leftArm": (-40, 18, -6), "head": (10, 0, 0), "body": (0, 0, 0), "drop": -3.0}
G_SIT2 = {**G_SIT, "drop": -1.4, "head": (6, 0, 0)}
gesture("golden", "float", 6.6, [(0.5, "io", {"waist": (8, 0, 0), "rightLeg": (-10, 0, 3), "leftLeg": (-10, 0, -3), "rightArm": (-30, 0, 10), "leftArm": (-30, 0, -10), "drop": -0.8}), (1.3, "io", G_SIT2),
                                 (2.4, "io", G_SIT), (3.5, "io", G_SIT2), (4.6, "io", G_SIT), (5.6, "io", G_SIT2)])
G_BLESS = {"body": (0, 26, 0), "head": (10, 20, 0), "rightArm": (-82, 0, 14), "leftArm": (-66, 32, 0)}
gesture("golden", "bless", 4.2, [(0.7, "io", G_BLESS), (2.9, "io", {"body": (0, -30, 0), "head": (10, -14, 0), "rightArm": (-82, 0, -4), "leftArm": (-66, 32, 0)}),
                                 (3.3, "lin", {"body": (0, -30, 0), "head": (4, -14, 0), "rightArm": (-82, 0, -4), "leftArm": (-66, 32, 0)})])

GREAT = {"body": (-2, 0, 0), "head": (4, 0, 0), "rightArm": (-46, -6, 14), "leftArm": (-8, 0, -26), "rightLeg": (4, 6, 8), "leftLeg": (-4, -6, -8), "drop": 0.0}
stance("great", GREAT, {"body": (-6, 0, 0), "head": (0, 0, 0), "rightArm": (-49, -6, 18), "leftArm": (-5, 0, -31)}, 5.2, 0.6)
T_BELLY = {"waist": (-6, 0, 0), "body": (-4, 0, 0), "head": (-16, 0, 0), "rightArm": (-52, -30, 6), "leftArm": (-20, 0, -34)}
T_PAT = {**T_BELLY, "rightArm": (-66, -20, 14)}
gesture("great", "laugh", 4.4, [(0.6, "io", T_BELLY), (0.95, "io", T_PAT), (1.15, "in", T_BELLY), (1.5, "io", T_PAT), (1.7, "in", T_BELLY), (2.05, "io", T_PAT), (2.25, "in", T_BELLY),
                                (3.5, "lin", {**T_BELLY, "head": (-22, 0, 0), "waist": (-8, 0, 0)})], (0.6, 3.5, 3.2, 1.6))
T_PRAY = {"rightArm": (-76, -28, 0), "leftArm": (-76, 28, 0), "head": (4, 0, 0), "body": (0, 0, 0)}
T_BOW = {**T_PRAY, "waist": (20, 0, 0), "head": (14, 0, 0)}
gesture("great", "bow", 5.0, [(0.9, "io", T_PRAY), (1.4, "lin", T_PRAY), (2.2, "io", T_BOW), (3.1, "lin", T_BOW), (3.9, "io", T_PRAY), (4.2, "lin", T_PRAY)])
T_SHOW = {"body": (0, 18, 0), "head": (0, 18, 0), "rightArm": (-84, 14, 12), "leftArm": (-6, 0, -30)}
T_SHOW2 = {"body": (0, -18, 0), "head": (0, -14, 0), "rightArm": (-84, -12, -4), "leftArm": (-6, 0, -30)}
gesture("great", "watch", 5.4, [(0.9, "io", T_SHOW), (1.4, "lin", T_SHOW), (3.6, "io", T_SHOW2), (4.3, "lin", {**T_SHOW2, "head": (-6, -14, 0)})])
T_OPEN = {"rightArm": (-62, 0, 16), "leftArm": (-62, 0, -40), "head": (2, 0, 0), "body": (0, 10, 0)}
T_SMACK = {"rightArm": (-66, -24, 6), "leftArm": (-66, 26, -6), "head": (6, 0, 0), "body": (4, -4, 0)}
gesture("great", "fist", 3.8, [(0.6, "io", T_OPEN), (0.85, "in", T_SMACK), (1.4, "io", T_OPEN), (1.65, "in", T_SMACK), (2.2, "io", {**T_SMACK, "body": (4, 6, 0)}), (2.6, "io", {**T_SMACK, "body": (4, -10, 0)}),
                               (3.0, "io", T_SMACK)])

LIGHT = {"waist": (0, 10, 0), "body": (-3, 4, 0), "head": (2, -14, 0), "rightArm": (-6, 0, 22), "leftArm": (-22, 14, -10), "rightLeg": (10, 6, 3), "leftLeg": (-8, -4, -4), "drop": 1.4}
stance("light", LIGHT, {"body": (-6, 4, 0), "head": (-2, -14, 0), "rightArm": (-2, 0, 27), "leftArm": (-18, 14, -15), "rightLeg": (14, 6, 4), "leftLeg": (-4, -4, -5), "drop": 3.0}, 4.0, 0.2)
L_FACE = {"waist": (0, 0, 0), "body": (-2, 0, 0), "head": (4, 0, 0), "rightArm": (-94, -40, 0), "leftArm": (-10, 0, -20)}
L_CUT = {"waist": (0, 0, 0), "body": (0, -14, 0), "head": (0, 10, 0), "rightArm": (-20, 0, 44), "leftArm": (-10, 0, -20)}
gesture("light", "salute", 3.4, [(0.7, "io", L_FACE), (1.7, "lin", L_FACE), (1.95, "out", L_CUT), (2.6, "lin", L_CUT)])
gesture("light", "flourish", 3.0, [(0.4, "io", {"body": (0, 18, 0), "head": (0, -18, 0), "rightArm": (-60, 0, 60), "leftArm": (-14, 0, -30)}), (0.7, "io", {"body": (0, 4, 0), "head": (0, -4, 0), "rightArm": (-150, 0, 30), "leftArm": (-14, 0, -34)}),
                                   (1.0, "io", {"body": (0, -20, 0), "head": (0, 20, 0), "rightArm": (-100, -40, -10), "leftArm": (-14, 0, -40)}), (1.3, "io", {"body": (0, -10, 0), "head": (0, 10, 0), "rightArm": (-20, -20, 0), "leftArm": (-14, 0, -40)}),
                                   (1.6, "io", {"body": (0, 14, 0), "head": (0, -14, 0), "rightArm": (-40, 0, 80), "leftArm": (-14, 0, -30)}), (1.95, "out", {"body": (0, -6, 0), "head": (-4, 6, 0), "rightArm": (-92, 0, 6), "leftArm": (-14, 0, -34)}),
                                   (2.4, "lin", {"body": (0, -6, 0), "head": (-4, 6, 0), "rightArm": (-92, 0, 6), "leftArm": (-14, 0, -34)})])
L_PALM = {"waist": (0, 0, 0), "body": (0, 0, 0), "head": (16, -18, 0), "leftArm": (-72, 10, 0), "rightArm": (0, 0, 16)}
gesture("light", "gaze", 4.0, [(0.7, "io", L_PALM), (1.6, "io", {**L_PALM, "leftArm": (-78, 6, 0), "head": (12, -16, 4)}), (2.5, "io", L_PALM), (3.1, "io", {**L_PALM, "leftArm": (-96, 0, -14), "head": (-8, -10, 0)})])
L_OPEN = {"waist": (0, 0, 0), "body": (-8, 0, 0), "head": (-18, 0, 0), "rightArm": (-8, 0, 74), "leftArm": (-8, 0, -74), "rightLeg": (16, 0, 3), "leftLeg": (6, 0, -3)}
gesture("light", "drift", 5.0, [(0.7, "io", {**L_OPEN, "drop": 6.0, "root": (0, 30, 0)}), (3.6, "io", {**L_OPEN, "drop": 7.0, "root": (0, 360, 0)}), (4.2, "io", {"root": (0, 360, 0), "drop": 3.0})], None, 3.6)

DRAGON_STANCE = ([(0.0, "lin", {}), (1.5, "io", {"turn": (-3, 4, 5), "at": (2, 4, 0), "head": (3, 4, -4)}), (3.0, "io", {"turn": (2, 0, 0), "at": (0, -2, 3), "head": (-2, 0, 0)}),
                  (4.5, "io", {"turn": (-3, -4, -5), "at": (-2, 4, 0), "head": (3, -4, 4)}), (6.0, "io", {})], 6.0)
D_LOOK = {"turn": (0, 14, 6), "at": (0, 2, 0), "head": (-4, 34, 8)}
DRAGON_GESTURES = {
    "gaze": ([(0.0, "lin", {}), (0.9, "io", D_LOOK), (1.8, "lin", D_LOOK), (3.0, "io", {"turn": (0, -14, -6), "at": (0, 2, 0), "head": (-4, -34, -8)}),
              (3.9, "lin", {"turn": (0, -14, -6), "at": (0, 2, 0), "head": (-4, -34, -8)}), (4.8, "io", {})], 4.8, None),
    "rear": ([(0.0, "lin", {}), (0.6, "io", {"turn": (8, 0, 0), "at": (0, -6, -4), "head": (10, 0, 0)}), (1.5, "io", {"turn": (-26, 0, 0), "at": (0, 10, 8), "head": (12, 0, 0)}),
              (2.6, "lin", {"turn": (-28, 0, 0), "at": (0, 11, 8), "head": (10, 0, 0)}), (3.6, "io", {})], 3.6, (1.5, 2.6, 4.0, 7.0)),
    "coil": ([(0.0, "lin", {}), (0.5, "io", {"turn": (0, 0, -16), "at": (0, 0, 3)}), (3.4, "io", {"turn": (0, 0, 360), "at": (0, 2, 0)}), (4.0, "io", {"turn": (0, 0, 360)})], 4.0, None),
    "dip": ([(0.0, "lin", {}), (0.8, "io", {"turn": (18, 6, -8), "at": (0, -14, -8), "head": (-10, 0, 6)}), (1.8, "io", {"turn": (-16, 0, 0), "at": (0, 6, -4), "head": (6, 0, 0)}),
             (2.7, "io", {"turn": (10, -6, 8), "at": (0, -4, 0), "head": (-6, 0, -6)}), (3.6, "io", {})], 3.6, None),
}
