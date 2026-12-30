#!/usr/bin/env python3
import json
import math
import sys
from multiprocessing import Pool, cpu_count

import numpy as np

import gen_daibutsu as GD
import gen_hito as GH
import gen_nika as GN
import gen_pika as GP
import gen_seiryu as GS
import tp_kit as TK

SKIN = {
    "head": ((-4.5, 23.5, -4.5), (9.0, 9.0, 9.0)),
    "body": ((-4.25, 11.75, -2.25), (8.5, 12.5, 4.5)),
    "rightArm": ((-8.25, 11.75, -2.25), (4.5, 12.5, 4.5)),
    "leftArm": ((3.75, 11.75, -2.25), (4.5, 12.5, 4.5)),
    "rightLeg": ((-4.15, -0.25, -2.25), (4.5, 12.5, 4.5)),
    "leftLeg": ((-0.35, -0.25, -2.25), (4.5, 12.5, 4.5)),
}


def bone_boxes(bones, name):
    out = []
    for b in bones:
        if b["name"] != name:
            continue
        for c in b.get("cubes", []):
            if not c.get("rotation"):
                (ox, oy, oz), (w, h, d) = c["origin"], c["size"]
                out.append(((ox, oy, oz), (ox + w, oy + h, oz + d)))
    return out


def uncovered(part, boxes, step=0.125, margin=0.02):
    (ox, oy, oz), size = SKIN[part]
    n = [int(round(v / step)) for v in size]
    bad = 0
    for i in range(n[0] + 1):
        for j in range(n[1] + 1):
            for k in range(n[2] + 1):
                if 0 < i < n[0] and 0 < j < n[1] and 0 < k < n[2]:
                    continue
                p = (ox + i * step, oy + j * step, oz + k * step)
                if not any(all(lo[a] + margin <= p[a] <= hi[a] - margin for a in range(3)) for lo, hi in boxes):
                    bad += 1
    return bad


def faces(bones, tag):
    xf = TK.bone_transforms(bones)
    out, solids = [], []
    for b in bones:
        f = xf[b["name"]]
        for i, c in enumerate(b.get("cubes", [])):
            pts = TK.cube_face_points(c)
            o = f(pts["north"](0, 1))
            axes = [[f(pts["north"](1, 1))[k] - o[k] for k in range(3)], [f(pts["north"](0, 0))[k] - o[k] for k in range(3)],
                    [f(pts["west"](0, 1))[k] - o[k] for k in range(3)]]
            key = (tag, b["name"], i)
            solids.append((key, o, axes))
            cen = [o[k] + sum(ax[k] for ax in axes) / 2 for k in range(3)]
            for face in c["uv"]:
                q = [f(pts[face](a, bb)) for a, bb in ((0, 0), (1, 0), (1, 1), (0, 1))]
                n = TK._cross([q[1][k] - q[0][k] for k in range(3)], [q[3][k] - q[0][k] for k in range(3)])
                ln = math.sqrt(sum(x * x for x in n))
                if ln < 1e-9:
                    continue
                n = [x / ln for x in n]
                mid = [sum(p[k] for p in q) / 4 for k in range(3)]
                if sum(n[k] * (mid[k] - cen[k]) for k in range(3)) < 0:
                    n = [-x for x in n]
                out.append((f"{tag}:{b['name']}#{i}:{face}", key, n, sum(n[k] * q[0][k] for k in range(3)), q))
    return out, solids


def inside(p, solid, eps=1e-4):
    _, o, axes = solid
    for e in axes:
        t = sum((p[k] - o[k]) * e[k] for k in range(3)) / sum(x * x for x in e)
        if not eps < t < 1 - eps:
            return False
    return True


def clip(poly, a, b):
    out = []
    side = lambda p: (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])
    for i in range(len(poly)):
        p, q = poly[i], poly[(i + 1) % len(poly)]
        sp, sq = side(p), side(q)
        if sp >= 0:
            out.append(p)
        if (sp >= 0) != (sq >= 0):
            t = sp / (sp - sq)
            out.append((p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1])))
    return out


def ccw(poly):
    s = sum(poly[i][0] * poly[(i + 1) % len(poly)][1] - poly[(i + 1) % len(poly)][0] * poly[i][1] for i in range(len(poly)))
    return poly if s > 0 else poly[::-1]


def shared(fa, fb):
    n = fa[2]
    u = TK._norm(TK._cross(n, (1, 0, 0) if abs(n[0]) < 0.9 else (0, 1, 0)))
    v = TK._cross(n, u)
    flat = lambda q: ccw([(TK._dot(p, u), TK._dot(p, v)) for p in q])
    poly, other = flat(fa[4]), flat(fb[4])
    for i in range(len(other)):
        if not poly:
            break
        poly = clip(poly, other[i], other[(i + 1) % len(other)])
    if len(poly) < 3:
        return 0.0, [], u, v
    area = abs(sum(poly[i][0] * poly[(i + 1) % len(poly)][1] - poly[(i + 1) % len(poly)][0] * poly[i][1]
                   for i in range(len(poly)))) / 2
    return area, poly, u, v


def pairs(all_faces, tol):
    n = np.array([f[2] for f in all_faces])
    d = np.array([f[3] for f in all_faces])
    q = np.array([f[4] for f in all_faces])
    lo, hi = q.min(1), q.max(1)
    for i in range(len(all_faces) - 1):
        k = slice(i + 1, None)
        near = (np.abs(d[k] - d[i]) <= tol) & (n[k] @ n[i] >= 0.9995) & np.all((lo[k] <= hi[i] + 0.05) & (hi[k] >= lo[i] - 0.05), axis=1)
        for j in np.nonzero(near)[0]:
            yield all_faces[i], all_faces[i + 1 + j]


def zfight(all_faces, solids, tol=0.02, min_area=0.02):
    hits = []
    keys = [s[0] for s in solids]
    base = np.array([s[1] for s in solids])
    axes = np.array([s[2] for s in solids])
    size = (axes ** 2).sum(2)
    for a, b in pairs(all_faces, tol):
        area, poly, u, v = shared(a, b)
        if area <= min_area:
            continue
        pts = np.array(poly + [(sum(p[0] for p in poly) / len(poly), sum(p[1] for p in poly) / len(poly))])
        at = (a[3] + 0.03) * np.array(a[2]) + pts[:, :1] * np.array(u) + pts[:, 1:] * np.array(v)
        t = np.einsum("psk,sak->psa", at[:, None] - base[None], axes) / size
        within = np.all((t > 1e-4) & (t < 1 - 1e-4), axis=2)
        for s in (a[1], b[1]):
            within[:, keys.index(s)] = False
        if not within.any(1).all():
            hits.append((round(area, 3), a[0], b[0]))
    return hits


def seiryu_gear():
    return GS.hybrid_parts()[1:]


def hito_gear():
    a = GH.heavy_atlas()
    return GH.heavy_head(a), GH.heavy_body(a)


def bound_gear():
    return GN.worn("bound")[1:]


def sun_gear():
    return GN.worn("sun")[1:]


def daibutsu_gear():
    return GD.worn()[1:3]


def great_gear():
    return GD.worn()[1], GD.worn()[4]


def dragon_gear():
    return GS.dragon_parts()[1:]


def monster_gear():
    a = GH.monster_atlas()
    return GH.monster_head(a), GH.monster_body(a)


def light_gear():
    a = GP.light_atlas()
    return GP.light_head(a), GP.light_body(a)


GEARS = {"seiryu": seiryu_gear, "hito": hito_gear, "bound": bound_gear, "sun": sun_gear, "daibutsu": daibutsu_gear,
         "great": great_gear, "monster": monster_gear, "dragon": dragon_gear,
         "light": light_gear}


MOODS = ("grin", "laugh", "sleep")


def clash(job):
    head, body, mood = job
    fh, sh = faces([b for b in head if b["name"] not in MOODS or b["name"] == mood], "head")
    fs, ss = faces(body, "body")
    return zfight(fh + fs, sh + ss)


def check(name):
    head, body = (g.json()["minecraft:geometry"][0]["bones"] for g in GEARS[name]())
    ok = True
    for part in SKIN:
        bad = uncovered(part, bone_boxes(head if part == "head" else body, part))
        ok &= bad == 0
        print(f"{name} skin {part}: {'enclosed' if bad == 0 else f'{bad} surface points uncovered'}")
    moods = [m for m in MOODS if any(b["name"] == m for b in head)] or [None]
    with Pool(min(len(moods), cpu_count())) as pool:
        hits = sorted({h for found in pool.map(clash, [(head, body, m) for m in moods]) for h in found}, reverse=True)
    for h in hits[:20]:
        print(name, "coplanar", h)
    print(f"{name} visible coplanar faces: {len(hits)}")
    return ok and not hits


CLOAK = {"coat": (2, 1), "coat_low": (2, 1), "coat_r": (2, 1), "coat_r2": (2, 1), "coat_l": (2, 1), "coat_l2": (2, 1),
         "wing_r": (0, -1), "wing_r2": (0, -1), "wing_l": (0, 1), "wing_l2": (0, 1)}
LIMBS = ("body", "rightArm", "leftArm", "rFore", "lFore", "rHand", "lHand", "rightLeg", "leftLeg")
SLEEVES = ("sleeve_r", "sleeve_l")
KZ_POSES = ("pika_beam", "pika_kick", "pika_mirror", "pika_land", "pika_jewels", "pika_flash", "pika_glow", "light_sword",
            "light_sun")
POKE = 0.05


def kizaru_states(P):
    import kizaru_idle as KZ
    lib = json.loads((P.RP / "animations/truepiece_player.animation.json").read_text())["animations"]
    out = [("standing", {"lt": i * 0.8, "t": i * 1.0}) for i in range(8)]
    out += [("walking", {"move": 1.0, "dist": i * 0.79, "lt": i * 0.9}) for i in range(12)]
    out += [(f"kicking{how}", {"attack": i / 8, "move": float(m), "dist": i * 1.1, **more}) for i in range(1, 8) for m in (0, 1)
            for how, more in (("", {}), (" on guard", {"alert": 1.0}), (" as light", {"mode": 1, "alert": 1.0}))]
    out += [("on guard", {"alert": 1.0, "move": float(m), "dist": i * 0.79, "lt": i * 0.9, "t": i * 0.27}) for i in range(8) for m in (0, 1)]
    out += [("a hand coming out", {"alert": k, "hr": k, "t": 0.0}) for k in (0.25, 0.5, 0.75)]
    out += [("shining", {"mode": 1, "move": float(m), "dist": i * 0.79, "lt": i * 0.9, "t": i * 0.47}) for i in range(8) for m in (0, 1)]
    for n, (_, keys, _, side) in KZ.GESTURES.items():
        end = keys[-1][0]
        for i in range(25):
            t = end * i / 24
            k = max(0.0, min(1.0, t / 0.3, (end - t) / 0.35))
            out.append((n, {"play": (n, t), "mode": 0 if side else 1, "t": t, "lt": t, **({f"h{side}": k} if side else {})}))
    for n in KZ_POSES:
        end = lib[f"animation.truepiece.player.{n}"]["animation_length"]
        out += [(n, {"cast": 1.0, "lt": i * 0.45, "pose": (n, end * i / 16)}) for i in range(17)]
    return out


def kizaru_pokes(job):
    import preview as P
    label, st = job
    model = P.CP.load_geo(P.KZ_GEO, P.KZ_TEX)
    anims, env = P.kizaru_layers(st)
    xf = P.bound_xforms(model, anims, 0.0, env=env)
    cubes = {b["name"]: b.get("cubes", []) for b in model.bones}

    def matrix(name):
        o = np.array(xf[name]((0, 0, 0)), float)
        return np.stack([np.array(xf[name](e), float) - o for e in ((1, 0, 0), (0, 1, 0), (0, 0, 1))], 1), o

    def cloud(name):
        pts = []
        for c in cubes[name]:
            if c.get("rotation"):
                continue
            axes = [np.linspace(0, w, max(2, int(w / 0.4) + 1)) + o for o, w in zip(c["origin"], c["size"])]
            pts.append(np.stack(np.meshgrid(*axes, indexing="ij"), -1).reshape(-1, 3))
        m, o = matrix(name)
        return np.concatenate(pts) @ m.T + o
    worst = {}
    clouds = {n: cloud(n) for n in LIMBS + SLEEVES}
    for panel, (axis, way) in CLOAK.items():
        m, o = matrix(panel)
        inv = np.linalg.inv(m)
        for c in cubes[panel]:
            lo = np.array(c["origin"], float)
            hi = lo + np.array(c["size"], float)
            flat = [k for k in range(3) if k != axis]
            for name, pts in clouds.items():
                if name in SLEEVES and axis == 0:
                    continue
                q = (pts - o) @ inv.T
                deep = (q[:, axis] - hi[axis]) if way > 0 else (lo[axis] - q[:, axis])
                hit = np.all((q[:, flat] > lo[flat]) & (q[:, flat] < hi[flat]), 1) & (deep > POKE)
                if hit.any():
                    worst[(name, panel)] = max(worst.get((name, panel), 0), round(float(deep[hit].max()), 2))
    return label, worst


def check_kizaru():
    import preview as P
    states = kizaru_states(P)
    with Pool(min(4, cpu_count())) as pool:
        found = pool.map(kizaru_pokes, states, chunksize=8)
    worst = {}
    for (label, st), (_, pokes) in zip(states, found):
        for (limb, panel), d in pokes.items():
            if d > worst.get((label, limb, panel), (0, 0))[0]:
                worst[(label, limb, panel)] = (d, st.get("pose", st.get("play", ("", st.get("t", 0))))[1])
    for (label, limb, panel), (d, t) in sorted(worst.items(), key=lambda z: -z[1][0]):
        print(f"kizaru {label} at {t:.2f} s: {limb} sticks {d} px out of {panel}")
    print(f"kizaru coat: {'nothing pokes through' if not worst else f'{len(worst)} pokes'} in {len(states)} poses")
    return not worst


PLAYER = 0.9375
SITTER = {"body": ((-4, 12, -2), (8, 12, 4)), "head": ((-4, 24, -4), (8, 8, 8)), "right thigh": ((-4.2, 10.2, -9), (4, 3.6, 8)),
          "left thigh": ((0.2, 10.2, -9), (4, 3.6, 8))}


def ship_overlaps(solids, seats, step=1.0):
    out = []
    for i, seat in enumerate(seats):
        x, y, z = (v * 16 for v in seat["position"])
        feet = (x, y - 0.35 * 16, -z)
        for part, (o, size) in SITTER.items():
            lo = [feet[k] + o[k] * PLAYER for k in range(3)]
            hi = [lo[k] + size[k] * PLAYER for k in range(3)]
            near = [s for s in solids if all(s[1][k] + sum(max(0, ax[k]) for ax in s[2]) > lo[k]
                                             and s[1][k] + sum(min(0, ax[k]) for ax in s[2]) < hi[k] for k in range(3))]
            span = [[lo[k] + 0.35 + j * step for j in range(int((hi[k] - lo[k] - 0.7) / step) + 1)] for k in range(3)]
            hit = {s[0][1] for s in near for px in span[0] for py in span[1] for pz in span[2] if inside((px, py, pz), s)}
            if hit:
                out.append(f"seat {i + 1}: {part} in {sorted(hit)}")
    return out


def check_ship():
    import gen_ship as SH
    g, _ = SH.ship()
    bones = [dict(b, rotation=[a + e for a, e in zip(b.get("rotation", (0, 0, 0)), SH.toy_turn(b["name"], 0.0))]) for b in g.bones]
    fs, solids = faces(bones, SH.SHIP)
    fights = zfight(fs, solids)
    seats = json.loads((TK.BP / "entities" / f"{SH.SHIP}.json").read_text())["minecraft:entity"]["components"]["minecraft:rideable"]["seats"]
    clash = ship_overlaps(solids, seats)
    print(f"ship: {len(fs)} faces, coplanar pairs {len(fights)} {fights[:4]}, {len(seats)} seats, riders in the ship's parts {clash[:6]}")
    return not fights and not clash


KAIDO = ("kaido", "kaido_hybrid", "kaido_dragon")


def kaido_fights(name):
    bones = json.loads((TK.RP / "models" / "entity" / f"{name}.geo.json").read_text())["minecraft:geometry"][0]["bones"]
    fs, solids = faces(bones, name)
    return name, len(fs), zfight(fs, solids)


def check_kaido():
    with Pool(min(3, cpu_count())) as pool:
        results = pool.map(kaido_fights, KAIDO)
    for name, n, hits in results:
        print(f"{name}: {n} faces, coplanar pairs {len(hits)} {hits[:6]}")
    return not any(hits for _, _, hits in results)


def check_spoils():
    import gen_spoils as GSP
    found = 0
    for sid in GSP.SPOILS:
        for kind in ("spoil", "drop"):
            bones = json.loads((TK.RP / "models" / "entity" / f"{kind}_{sid}.geo.json").read_text())["minecraft:geometry"][0]["bones"]
            fs, solids = faces([b for b in bones if not b["name"].startswith("h_")], sid)
            hits = zfight(fs, solids)
            found += len(hits)
            print(f"{kind}_{sid}: {len(fs)} faces, coplanar pairs {len(hits)} {hits[:8]}")
    return not found


def main():
    names = sys.argv[1:] or list(GEARS) + ["kizaru", "kaido", "ship", "spoils"]
    checks = {"kizaru": check_kizaru, "kaido": check_kaido, "ship": check_ship, "spoils": check_spoils}
    results = [checks[n]() if n in checks else check(n) for n in names]
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
