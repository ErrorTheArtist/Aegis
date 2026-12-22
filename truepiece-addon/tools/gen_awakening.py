#!/usr/bin/env python3
import json

from gen_anims import LIE_SHIFT, WALK_SPEED
from tp_kit import BP

LENGTH = 121.2
SPLIT = 89.5
BEATS = [2.30, 10.14, 17.32, 19.84, 22.77, 25.71]
ECHO = 0.37
DROP = 28.69
WALK = (79.53, 83.0, WALK_SPEED)

FACE = (-1.61, -0.06, 0.46)
HEAD = (-1.64, 0.0, 0.2)
CHEST = (-1.17, 0.0, 0.3)
BELLY = (-0.82, 0.0, 0.29)
MIDDLE = (-0.85, 0.0, 0.25)
RHAND = (-0.86, 0.7, 0.18)
SIT_FACE = (-0.45, 0.0, 1.02)
UP_FACE = (0.12, 0.0, 1.7)
UP_CHEST = (0.08, 0.0, 1.18)
MOON = (26.0, -8.0, 14.0)
BIG_MOON = (24.0, 2.0, 12.0)
RED = 0
GOLD = 1

moves, shots, fades, titles, poses, gear, fx, shakes, sounds = [], [], [], [], [], [], [], [], []


def W(t, p):
    return (p[0], p[1], p[2], round(t, 2))


def place(t, at):
    moves.append({"t": round(t, 2), "at": list(at)})


def shot(t, pos, look, to=None, ease=0.0, lin=False):
    s = {"t": round(t, 2), "pos": list(pos), "look": list(look)}
    if to:
        s["to"] = {"pos": list(to[0]), "look": list(to[1])}
        s["ease"] = round(ease, 2)
        if lin:
            s["lin"] = True
    shots.append(s)


def fade(t, fin, hold, fout, color=(0, 0, 0)):
    fades.append({"t": round(t, 2), "in": fin, "hold": hold, "out": fout, "color": list(color)})


def title(t, text, stay, sub="", fin=0.0, fout=0.1):
    titles.append({"t": round(t, 2), "text": text, "sub": sub, "stay": stay, "fin": fin, "fout": fout})


def pose(t, anim, over=False, still=None):
    poses.append({"t": round(t, 2), "anim": anim, **({"over": True} if over else {}), **({"still": still} if still else {})})


def wear(t, head=None, body=None):
    g = {"t": round(t, 2)}
    if head:
        g["head"] = head
    if body:
        g["body"] = True
    gear.append(g)


def effect(t, pid, at, **vars_):
    fx.append({"t": round(t, 2), "id": f"truepiece:{pid}", "at": list(at), **({"vars": vars_} if vars_ else {})})


def shake(t, power, secs):
    shakes.append({"t": round(t, 2), "power": power, "secs": secs})


def sound(t, sid, volume=1.0, pitch=1.0):
    sounds.append({"t": round(t, 2), "id": sid, "volume": volume, "pitch": pitch})


def bolts(times, at, spread=1.0):
    for i, (t, color) in enumerate(times):
        effect(t, "haki", at, gold=color, size=spread, count=5)
        if i % 2 == 0:
            sound(t, "ambient.weather.thunder", 0.35, 1.6)


def wisps(t0, t1, points, every=2.4):
    t = t0
    while t < t1:
        for p in points:
            effect(t, "wisp", p, time=min(every + 0.2, t1 - t + 0.2))
        t += every


def part_a():
    fade(0.0, 0.0, 0.3, 0.6)
    place(0.0, (-LIE_SHIFT, 0.0, 0.0))
    pose(0.0, "g5_lie")
    shot(0.0, (2.8, 4.2, 2.6), MIDDLE)
    for p in ((1.2, 2.0, 0.2), (-2.5, -1.8, 0.2), (0.4, -2.6, 0.2), (-3.2, 1.6, 0.2)):
        effect(0.05, "ember", p, size=2.0)
        effect(0.05, "smoke", p)
    fade(0.7, 0.0, 0.07, 0.03, (0.3, 0.42, 0.72))
    shot(0.77, (-1.67, -0.84, 1.25), (-0.9, -0.1, 0.2), to=((-1.53, -0.76, 1.08), (-0.9, -0.1, 0.2)), ease=4.65, lin=True)
    shot(5.47, (-1.35, -0.15, 1.45), FACE, to=((-1.45, -0.1, 1.2), FACE), ease=7.7, lin=True)
    fade(10.04, 0.0, 0.06, 0.04, (1, 1, 1))
    shot(13.2, (-1.45, -0.1, 1.2), FACE, to=((-0.8, 0.75, 0.8), RHAND), ease=1.95)
    shot(15.2, (-0.62, 0.95, 0.55), RHAND)
    pose(17.32, "g5_twitch", over=True)
    shot(17.77, (-1.38, -0.04, 0.95), FACE)
    shot(21.9, (-0.9, -1.6, 1.3), (-0.9, 0.0, 0.3))
    shot(24.53, (-0.85, 1.2, 9.0), MIDDLE)
    shot(27.17, (-0.85, -0.3, 1.0), (-1.0, 0.0, 0.3))
    for b in BEATS:
        if b != 17.32:
            pose(b, "g5_beat", over=True)
        shake(b, 0.4, 0.3)
        shake(b + ECHO, 0.28, 0.25)
        sound(b, "mob.warden.heartbeat", 0.8, 0.9)
    wisps(19.0, 28.6, [(-1.2, 0.1, 0.3), (-0.4, -0.2, 0.25)], 2.4)
    pose(DROP, "g5_beat", over=True)
    shake(DROP, 1.0, 0.7)
    effect(DROP, "steam", CHEST, size=2.5)
    effect(DROP, "ring", (-0.9, 0.0, 0.1), size=2.0)
    sound(DROP, "mob.warden.heartbeat", 1.0, 0.7)
    wisps(28.7, 64.0, [(-1.25, 0.15, 0.3), (-0.7, -0.15, 0.25), (-0.9, 0.7, 0.2), (-0.1, -0.2, 0.2)], 2.4)
    shot(30.0, (0.7, 0.1, 0.95), (-1.2, 0.0, 0.35), to=((0.45, 0.08, 0.85), (-1.2, 0.0, 0.35)), ease=3.0, lin=True)
    shot(33.03, (-1.0, 0.5, 1.3), CHEST)
    for t in (33.1, 34.6, 36.1):
        effect(t, "steam", (-1.0, 0.0, 0.4), size=1.4)
    shot(37.67, (-1.95, -0.06, 0.75), (-1.55, 0.0, 0.4), to=((-1.85, -0.06, 0.72), (-1.55, 0.0, 0.4)), ease=9.0, lin=True)
    shake(40.0, 0.4, 0.3)
    wear(40.6, head="sleep")
    effect(40.6, "steam", HEAD, size=2.0)
    effect(40.6, "twinkle", HEAD, size=1.2)
    shot(46.73, (-0.6, 0.05, 0.85), BELLY)
    fade(48.9, 0.03, 0.34, 0.04)
    title(48.92, "§a✦ §e✦ §a✦", 0.36, fin=0.0, fout=0.05)
    swirl = [(49.4, 0.3, (0.97, 0.45, 0.72)), (49.75, 0.25, (0.3, 0.5, 0.95)), (50.05, 0.25, (0.55, 0.32, 0.9)),
             (50.35, 0.1, (1.0, 0.85, 0.92)), (50.48, 0.08, (1.0, 0.9, 0.3)), (50.58, 0.16, (1.0, 0.62, 0.18)),
             (50.78, 0.24, (0.03, 0.02, 0.05)), (51.05, 0.17, (0.86, 0.2, 0.62))]
    for t, d, c in swirl:
        fade(t, 0.02, d, 0.03, c)
    title(50.8, "§d✦", 0.22)
    shot(51.3, (10.0, 3.0, 2.6), (-0.85, 0.0, 0.3), to=((9.2, 2.8, 2.4), (-0.85, 0.0, 0.3)), ease=3.9, lin=True)
    bolts([(53.6, RED), (53.85, RED), (54.6, GOLD), (55.0, RED)], MIDDLE, 2.2)
    shot(55.27, (-0.55, 1.05, 0.75), RHAND)
    bolts([(55.3, RED), (55.45, RED), (55.8, GOLD), (56.2, RED), (56.3, GOLD), (56.6, GOLD), (56.75, GOLD)], RHAND, 0.9)
    shot(58.23, (-0.6, 0.05, 0.85), BELLY)
    wear(58.27, head="grin")
    shot(59.1, (12.0, -3.0, 1.2), (-0.85, 0.0, 0.9))
    for p in ((-1.4, 0.4, 0.3), (-1.0, -0.4, 0.3), (-0.6, 0.6, 0.25), (-0.2, -0.3, 0.2), (0.1, 0.3, 0.2)):
        effect(59.12, "wisp", p, time=1.2)
    shot(60.07, (-1.5, -0.05, 1.05), FACE)
    shot(61.07, (8.0, -10.0, 6.0), MIDDLE, to=((7.0, -9.0, 5.4), MIDDLE), ease=3.3, lin=True)
    bolts([(64.4, RED)], MIDDLE, 1.6)
    shot(64.55, (-1.0, 0.35, 0.95), CHEST)
    bolts([(64.6, RED), (64.85, GOLD), (65.05, GOLD), (65.3, RED), (65.6, GOLD)], CHEST, 0.9)
    pose(65.8, "g5_rise")
    shot(65.8, (1.4, 1.6, 0.8), (-0.7, 0.0, 0.6), to=((1.2, 1.4, 1.2), (-0.6, 0.0, 0.9)), ease=2.8)
    for t in (65.85, 66.8, 67.8):
        effect(t, "swirl", (-0.7, 0.0, 0.1), radius=1.6, height=2.2)
        effect(t, "steam", (-0.7, 0.0, 0.3), size=1.6)
    shot(68.7, (0.6, 0.35, 1.15), SIT_FACE)
    pose(69.4, "g5_stand")
    place(69.4, (0.0, 0.0, 0.0))
    wear(69.4, body=True)
    shot(69.4, (-16.0, 5.0, 2.0), (0.0, 0.0, 1.5), to=((-14.5, 4.5, 2.0), (0.0, 0.0, 1.6)), ease=10.0, lin=True)
    effect(69.4, "moon", MOON, size=7.0, time=10.3)
    for t in (69.45, 71.5, 73.5, 75.5, 77.5):
        effect(t, "steam", (0.0, 0.0, 0.2), size=2.4)
        effect(t, "wisp", (0.3, 0.2, 0.2), time=2.2)
    start, end, speed = WALK
    for t in (start, 81.3, 82.0):
        pose(t, "g5_walk", still="g5_march")
        place(t, W(t, (0.0, 0.0, 0.0)))
    shot(start, W(start, (1.1, 0.14, 0.1)), W(start, (0.5, 0.14, 0.0)), to=(W(81.3, (0.45, 0.14, 0.1)), W(81.3, (-0.15, 0.14, 0.0))),
         ease=1.72, lin=True)
    cam = W(81.75, (0.0, 0.45, 0.1))
    shot(81.3, cam, W(81.3, (0.1, 0.0, 0.55)), to=(cam, W(81.95, (0.05, 0.0, 1.3))), ease=0.65)
    cam = W(82.0, (-0.6, 0.1, 0.12))
    shot(82.0, cam, W(82.0, (0.5, 0.0, 0.35)), to=(cam, W(82.95, (0.5, 0.0, 0.35))), ease=0.95, lin=True)
    pose(end, "g5_stand")
    place(end, (0.0, 0.0, 0.0))
    shot(83.0, (-1.1, -0.6, 0.15), (0.1, 0.0, 1.65), to=((-0.95, -0.5, 0.2), (0.1, 0.0, 1.65)), ease=2.5, lin=True)
    pose(85.5, "g5_stretch")
    shot(85.5, (1.2, 0.5, 0.3), (0.0, 0.0, 1.5))
    pose(86.07, "g5_stand")
    shot(86.07, (6.0, -4.0, 2.0), (0.0, 0.0, 1.0))
    shot(86.9, (9.0, 3.0, 1.2), (0.0, 0.0, 1.2))
    bolts([(86.9, RED), (87.05, GOLD), (87.2, RED), (87.35, RED), (87.7, GOLD)], (0.0, 0.0, 1.3), 2.6)
    shot(87.9, (0.45, 0.12, 1.72), (0.12, 0.08, 1.7))
    shot(88.0, (0.75, -0.05, 1.62), UP_FACE)
    bolts([(88.0, RED), (88.15, RED), (88.4, GOLD), (88.8, RED), (88.95, RED), (89.2, GOLD)], (0.3, 0.0, 1.7), 0.7)


LETTERS = [("G", "§e"), ("E", "§9"), ("A", "§a"), ("R", "§6"), ("5", "§d")]
ANGLES = [((1.6, 0.9, 1.6), UP_FACE), ((-1.8, -1.0, 2.2), (0.0, 0.0, 1.4)), ((2.6, -1.8, 0.6), (0.0, 0.0, 1.5)),
          ((0.7, 0.0, 1.7), UP_FACE), ((-0.9, 1.4, 0.4), (0.0, 0.0, 1.6)), ((3.4, 2.0, 3.0), (0.0, 0.0, 1.0)),
          ((0.9, -0.5, 1.0), UP_CHEST), ((-2.4, 0.2, 1.8), (0.0, 0.0, 1.7))]


def part_b():
    b = SPLIT
    shot(b + 0.0, (-12.0, 6.0, 1.4), (0.0, 0.0, 2.5))
    effect(b + 0.0, "moon", BIG_MOON, size=12.0, time=9.2)
    shot(b + 1.4, (-2.4, -0.6, 0.35), (1.5, -0.4, 2.0))
    shot(b + 3.8, (-1.9, 0.5, 1.2), (3.0, -0.6, 2.5))
    for t in (b + 3.85, b + 5.0):
        effect(t, "steam", (1.5, 0.0, 2.6), size=2.2)
    shot(b + 6.27, (5.0, 7.0, 0.5), (0.0, 0.0, 0.8))
    shot(b + 7.23, (0.3, 0.2, 6.0), (0.2, 0.0, 0.0))
    shot(b + 8.4, (-15.0, 4.0, 2.5), (0.0, 0.0, 2.8))
    shot(b + 8.97, (-2.0, 0.7, 1.4), (2.0, -0.3, 2.4))
    shot(b + 9.9, (-1.6, 0.5, 1.45), (2.0, -0.3, 2.3))
    bolts([(b + 9.9, RED), (b + 10.05, RED), (b + 10.2, RED)], (0.4, 0.0, 1.5), 1.0)
    shot(b + 10.4, (0.8, 0.4, 1.65), UP_FACE)
    effect(b + 10.42, "twinkle", (0.5, 0.0, 1.7), size=1.4)
    effect(b + 10.75, "twinkle", (0.5, 0.0, 1.7), size=1.4)
    shot(b + 11.0, (0.7, 0.0, 1.68), UP_FACE)
    fade(b + 11.35, 0.3, 0.1, 0.15, (1, 1, 1))
    shot(b + 11.8, (3.0, -2.0, 1.0), (0.0, 0.0, 1.2))
    letter_at = [(11.9, 13.1), (13.2, 14.6), (14.7, 16.0), (16.1, 17.4), (17.5, 18.8)]
    for (t0, t1), (ch, col) in zip(letter_at, LETTERS):
        title(b + t0, f"§l{col}{ch}", round(t1 - t0, 2), fin=0.0, fout=0.1)
    shot(b + 11.9, (0.5, 0.0, 2.0), (6.0, 0.0, 9.0))
    for p in ((5.0, -1.0, 8.0), (6.0, 2.0, 9.0), (4.0, 1.0, 7.0)):
        effect(b + 11.95, "steam", p, size=3.0)
    shot(b + 13.2, (0.75, 0.0, 1.66), UP_FACE)
    wear(b + 13.9, head="laugh")
    pose(b + 14.7, "g5_face")
    shot(b + 14.7, (0.8, -0.3, 1.7), (0.1, 0.0, 1.6))
    wear(b + 16.1, head="grin")
    pose(b + 16.1, "g5_stand")
    shot(b + 16.1, (0.3, 0.2, 3.2), (0.0, 0.0, 1.7))
    shot(b + 17.5, (0.0, 0.0, 3.0), (0.4, 0.2, 9.0))
    for p in ((0.0, 0.0, 4.5), (0.8, -0.6, 4.0), (-0.6, 0.7, 4.2)):
        effect(b + 17.52, "steam", p, size=3.0)
    t, d, i = b + 18.9, 0.28, 0
    while t < b + 22.8:
        ch, col = LETTERS[i % 4]
        title(t, f"§l{col}{ch}", round(d, 2), fin=0.0, fout=0.0)
        pos, look = ANGLES[i % len(ANGLES)]
        shot(t, pos, look)
        t += d
        d = max(0.1, d - 0.018)
        i += 1
    fade(b + 22.9, 0.0, 0.4, 0.05)
    title(b + 22.9, "§l§d5", 0.4)
    shot(b + 23.4, (0.85, 0.1, 1.6), UP_FACE)
    title(b + 23.4, "§l§d5", 0.5)
    wear(b + 24.0, head="laugh")
    pose(b + 24.0, "g5_face")
    shot(b + 24.0, (1.0, -0.3, 1.7), (0.1, 0.0, 1.6))
    shot(b + 24.8, (0.75, -0.45, 1.8), (0.1, 0.0, 1.6))
    shot(b + 25.7, (0.85, -0.2, 1.55), UP_FACE)
    shot(b + 25.8, (0.9, 0.3, 1.7), UP_FACE)
    pose(b + 26.0, "g5_roll")
    shot(b + 26.0, (0.15, 1.05, 1.21), (-0.9, 0.0, 0.35), to=((0.04, 0.9, 1.1), (-0.9, 0.0, 0.35)), ease=2.1, lin=True)
    effect(b + 26.05, "pow", (-0.4, 0.9, 1.4), size=1.2)
    effect(b + 27.0, "pow", (-0.8, -0.9, 1.3), size=1.0)
    fade(b + 28.2, 0.0, 0.12, 0.0, (1, 1, 1))
    title(b + 28.2, "§l§05", 0.14)
    fade(b + 28.35, 0.0, 0.12, 0.0)
    fade(b + 28.5, 0.0, 0.07, 0.0, (1, 1, 1))
    fade(b + 28.6, 0.0, 0.07, 0.0)
    fade(b + 28.7, 0.0, 0.07, 0.0, (1, 1, 1))
    fade(b + 28.8, 0.0, 0.1, 0.25, (1, 1, 1))
    wear(b + 28.4, head="grin")
    pose(b + 28.4, "g5_hero")
    shot(b + 28.45, (2.4, 0.9, 0.6), (0.0, 0.0, 1.5), to=((2.1, 0.8, 0.55), (0.0, 0.0, 1.55)), ease=2.7, lin=True)
    effect(b + 28.9, "steam", (0.0, 0.0, 0.3), size=2.6)
    title(b + 29.0, "§l§fGEAR", 0.75, fin=0.1, fout=0.0)
    title(b + 29.7, "§l§fGEAR §d5", 0.9, fin=0.0, fout=0.0)
    shake(b + 29.7, 0.7, 0.4)
    effect(b + 29.72, "twinkle", (0.6, 0.0, 1.6), size=2.0)
    rainbow = ["§c", "§6", "§e", "§a", "§b", "§d"]
    for k, t in enumerate((30.6, 30.7, 30.8, 30.9)):
        cols = [rainbow[(k + j) % 6] for j in range(5)]
        title(b + t, f"§l{cols[0]}G{cols[1]}E{cols[2]}A{cols[3]}R {cols[4]}5", 0.12, fin=0.0, fout=0.0)
    title(b + 31.0, "§l§fGEAR §d5", 0.5, fin=0.0, fout=0.3)
    fade(b + 31.35, 0.25, 0.15, 0.5)


def data():
    part_a()
    part_b()
    by_t = lambda x: x["t"]
    return {"length": LENGTH, "split": SPLIT, "beats": BEATS, "echo": ECHO, "drop": DROP,
            "walk": {"from": WALK[0], "to": WALK[1], "speed": WALK[2]},
            "moves": sorted(moves, key=by_t), "shots": sorted(shots, key=by_t), "fades": sorted(fades, key=by_t), "titles": sorted(titles, key=by_t),
            "poses": sorted(poses, key=by_t), "gear": sorted(gear, key=by_t), "fx": sorted(fx, key=by_t),
            "shakes": sorted(shakes, key=by_t), "sounds": sorted(sounds, key=by_t)}


def main():
    d = data()
    (BP / "scripts" / "awakening_shots.js").write_text("export const AWAKENING = " + json.dumps(d, separators=(",", ":"),
                                                                                                    ensure_ascii=False) + ";\n")
    print(f"awakening: {len(d['shots'])} shots, {len(d['titles'])} titles, {len(d['fx'])} effects")


if __name__ == "__main__":
    main()
