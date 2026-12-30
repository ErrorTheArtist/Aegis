import math

import numpy as np

import tp_kit as TK

SIDES = {"east": (0, 1), "west": (0, 0), "up": (1, 1), "down": (1, 0), "south": (2, 1), "north": (2, 0)}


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


def settle(bones, gap=0.024, rounds=12):
    at = {b["name"]: b.get("cubes", []) for b in bones}
    for _ in range(rounds):
        fs, solids = faces(bones, "m")
        hits = zfight(fs, solids, tol=gap * 0.9)
        if not hits:
            return bones
        row = {f[0]: k for k, f in enumerate(fs)}
        n, d = np.array([f[2] for f in fs]), np.array([f[3] for f in fs])
        q = np.array([f[4] for f in fs])
        lo, hi = q.min(1) - 0.05, q.max(1) + 0.05
        for _, a, b in hits:
            if abs(d[row[a]] - d[row[b]]) > gap * 0.9:
                continue
            name = max((a, b), key=lambda x: row[x])
            k = row[name]
            near = (n @ n[k] > 0.9995) & np.all((lo <= hi[k]) & (hi >= lo[k]), axis=1)
            near[k] = False
            taken = d[near]
            step = next(m for m in (s * j for j in range(1, 99) for s in (1, -1)) if (np.abs(taken - d[k] - m * gap) > gap * 0.9).all()) * gap
            d[k] += step
            bone, rest = name.split(":", 1)[1].rsplit("#", 1)
            i, face = rest.split(":")
            c, (axis, far) = at[bone][int(i)], SIDES[face]
            c["size"][axis] = round(c["size"][axis] + step, 4)
            if not far:
                c["origin"][axis] = round(c["origin"][axis] - step, 4)
    raise SystemExit(f"{len(hits)} faces still share a plane: {hits[:4]}")
