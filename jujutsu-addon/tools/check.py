import json
import sys
from collections import defaultdict

import numpy as np

import view as V
from sculpt import NS, RP

GAP = 0.02
LEAST = 0.05
ALLOWED = 1.5


def quads(bones, xf):
    names, pts, out = [], [], []
    for b in bones:
        m = xf[b["name"]]
        for c in b.get("cubes", []):
            for _, q, n, _ in V.corners(c):
                names.append(b["name"])
                pts.append(q @ m[:3, :3].T + m[:3, 3])
                out.append(m[:3, :3] @ n)
    return names, np.array(pts, float), np.array(out, float)


def overlap(p, q):
    def clip(poly, a, b):
        out = []
        n = len(poly)
        for i in range(n):
            u, v = poly[i], poly[(i + 1) % n]
            su, sv = ((b[0] - a[0]) * (w[1] - a[1]) - (b[1] - a[1]) * (w[0] - a[0]) for w in (u, v))
            if su >= 0:
                out.append(u)
            if (su > 0 > sv) or (su < 0 < sv):
                k = su / (su - sv)
                out.append((u[0] + (v[0] - u[0]) * k, u[1] + (v[1] - u[1]) * k))
        return out

    def area(poly):
        return sum(poly[i][0] * poly[(i + 1) % len(poly)][1] - poly[(i + 1) % len(poly)][0] * poly[i][1] for i in range(len(poly))) / 2

    p, q = ([tuple(v) for v in w] for w in (p, q))
    p = p if area(p) > 0 else p[::-1]
    q = q if area(q) > 0 else q[::-1]
    for i in range(4):
        p = clip(p, q[i], q[(i + 1) % 4])
        if len(p) < 3:
            return 0, []
    mid = tuple(sum(v[k] for v in p) / len(p) for k in range(2))
    return abs(area(p)), [mid] + [tuple(mid[k] + (v[k] - mid[k]) * 0.8 for k in range(2)) for v in p]


def solids(bones, xf):
    out = []
    for b in bones:
        m = xf[b["name"]]
        for c in b.get("cubes", []):
            box = np.array([q for _, q, _, _ in V.corners(c)]).reshape(-1, 3)
            if not c.get("rotation"):
                out.append((m, box.min(0), box.max(0)))
    return np.array([np.linalg.inv(m) for m, _, _ in out]), np.array([a for _, a, _ in out]), np.array([b for _, _, b in out])


def buried(p, boxes):
    inv, lo, hi = boxes
    q = np.einsum("nij,j->ni", inv[:, :3, :3], p) + inv[:, :3, 3]
    return bool(((q > lo - 1e-4) & (q < hi + 1e-4)).all(1).any())


def fights(names, pts, n, boxes):
    size = np.linalg.norm(np.cross(pts[:, 1] - pts[:, 0], pts[:, 3] - pts[:, 0]), axis=1)
    n = n / np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None]
    d = (n * pts[:, 0]).sum(1)
    groups = defaultdict(list)
    for i in range(len(pts)):
        if size[i] > LEAST:
            groups[tuple(np.round(n[i], 2) + 0.0)].append(i)
    bad = []
    for ids in groups.values():
        ids.sort(key=lambda i: d[i])
        for a, i in enumerate(ids):
            for j in ids[a + 1:]:
                if d[j] - d[i] > GAP:
                    break
                k = int(np.argmax(np.abs(n[i])))
                keep = [c for c in range(3) if c != k]
                s, spots = overlap(pts[i][:, keep], pts[j][:, keep])
                s /= max(abs(n[i][k]), 1e-6)
                if s <= LEAST:
                    continue
                seen = False
                for v in spots:
                    p = np.zeros(3)
                    p[keep] = v
                    p[k] = (d[i] - n[i][keep] @ np.array(v)) / n[i][k]
                    seen = seen or not buried(p + n[i] * 0.06, boxes)
                if seen:
                    bad.append((s, names[i], names[j], pts[i].mean(0).round(2).tolist()))
    return sorted(bad, reverse=True)


def main():
    name = "mahoraga"
    bones, _ = V.load(RP / "models" / "entity" / f"{name}.geo.json", RP / "textures" / "entity" / NS / f"{name}.png")
    lib = json.loads((RP / "animations" / f"{name}.animation.json").read_text())["animations"]
    worn = [(lib[f"animation.{NS}.{name}.{n}"], 0.0, 1.0) for n in ("stance", "walk", "look", "wheel", "tail", "wings", "sash")]
    xf = V.bones_at(bones, V.pose(worn, V.Env({"_q_life_time": 1.3})))
    names, pts, out = quads(bones, xf)
    bad = fights(names, pts, out, solids(bones, xf))
    big = [v for v in bad if v[0] > ALLOWED]
    for s, a, b, at in bad[:6]:
        print(f"  {a} / {b}: {s:.2f} px² at {at}")
    print(f"{name}: {len(pts)} faces, {len(bad)} pairs share a plane, {len(big)} of them over {ALLOWED} px²")
    sys.exit(1 if big else 0)


if __name__ == "__main__":
    main()
