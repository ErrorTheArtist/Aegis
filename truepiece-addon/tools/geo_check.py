#!/usr/bin/env python3
import math
import sys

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


def zfight(all_faces, solids, tol=0.02, min_area=0.02):
    hits = []
    for i, a in enumerate(all_faces):
        for b in all_faces[i + 1:]:
            if sum(a[2][k] * b[2][k] for k in range(3)) < 0.9995 or abs(a[3] - b[3]) > tol:
                continue
            area, poly, u, v = shared(a, b)
            if area <= min_area:
                continue
            pts = poly + [(sum(p[0] for p in poly) / len(poly), sum(p[1] for p in poly) / len(poly))]
            buried = 0
            for pu, pv in pts:
                p = [a[3] * a[2][k] + pu * u[k] + pv * v[k] + 0.03 * a[2][k] for k in range(3)]
                if any(inside(p, s) for s in solids if s[0] not in (a[1], b[1])):
                    buried += 1
            if buried < len(pts):
                hits.append((round(area, 3), a[0], b[0]))
    return hits


def seiryu_gear():
    a = GS.hybrid_atlas()
    return GS.hybrid_horns(a), GS.hybrid_scales(a)


def hito_gear():
    a = GH.heavy_atlas()
    return GH.heavy_head(a), GH.heavy_body(a)


def bound_gear():
    a = GN.bound_atlas()
    return GN.bound_head(a), GN.bound_body(a)


def sun_gear():
    a = GN.sun_atlas()
    return GN.sun_head(a), GN.sun_body(a)


def daibutsu_gear():
    a = GD.golden_atlas()
    return GD.buddha_head(a), GD.golden_body(a)


def great_gear():
    a = GD.golden_atlas()
    return GD.buddha_head(a), GD.great_body(a)


def dragon_gear():
    a = GS.dragon_atlas()
    return GS.dragon_head(a), GS.dragon_body(a)


def monster_gear():
    a = GH.monster_atlas()
    return GH.monster_head(a), GH.monster_body(a)


def light_gear():
    a = GP.light_atlas()
    return GP.light_head(a), GP.light_body(a)


GEARS = {"seiryu": seiryu_gear, "hito": hito_gear, "bound": bound_gear, "sun": sun_gear, "daibutsu": daibutsu_gear,
         "great": great_gear, "monster": monster_gear, "dragon": dragon_gear,
         "light": light_gear}


def check(name):
    head, body = (g.json()["minecraft:geometry"][0]["bones"] for g in GEARS[name]())
    ok = True
    for part in SKIN:
        bad = uncovered(part, bone_boxes(head if part == "head" else body, part))
        ok &= bad == 0
        print(f"{name} skin {part}: {'enclosed' if bad == 0 else f'{bad} surface points uncovered'}")
    fh, sh = faces(head, "head")
    fs, ss = faces(body, "body")
    hits = zfight(fh + fs, sh + ss)
    for h in hits:
        print(name, "coplanar", h)
    print(f"{name} visible coplanar faces: {len(hits)}")
    return ok and not hits


def main():
    results = [check(n) for n in (sys.argv[1:] or list(GEARS))]
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
