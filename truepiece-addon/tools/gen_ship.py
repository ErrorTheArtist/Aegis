#!/usr/bin/env python3
import json
import math

from PIL import Image, ImageDraw

import fruit_model as FM
import ship_art as SA
from gen_anims import FP_EYE, FP_REST, PIVOT, euler_of
from tp_kit import BP, ENTITY_FORMAT, ITEM_FORMAT, RP, Geo, apply, r2, rot_matrix, save, wjson

BOW, STERN = -60.0, 56.0
D = 4
WATER = 9.0
DECK, FORE_DECK, AFT_DECK = 22.0, 27.0, 30.0
FORE_Z, AFT_Z = -30.0, 20.0
RAIL = [(-60.0, 2.4), (-56.5, 6.6), (-51.0, 10.9), (-43.0, 15.2), (-33.0, 18.6), (-20.0, 21.0), (-4.0, 22.0), (12.0, 22.0),
        (26.0, 21.4), (40.0, 19.9), (56.0, 17.6)]
LEVELS = [(-8.0, 0.4, 0.1, 0.3, 0.52, -45.0, 51.0), (-0.4, 7.4, 0.3, 0.5, 0.78, -51.0, 53.0), (6.6, 14.4, 0.5, 0.75, 0.91, -55.0, 54.5),
          (13.6, 21.8, 0.75, 1.0, 0.97, -58.0, 55.5), (21.4, 30.6, 1.0, 1.0, 1.0, BOW, STERN)]
MAIN = (0.0, 62.0, 1.0)
FORE = (0.0, 58.0, -36.0)
MAIN_FAN = SA.Fan([6, 21, 36, 51, 66, 81, 94], [55, 60, 63, 63, 62, 60, 56], D, mark=(24.0, 28.5, 15.5), seed=1)
FORE_FAN = SA.Fan([9, 24, 40, 56, 71, 85, 97], [30, 34, 40, 45, 47, 46, 43], D, seed=2, bands=(SA.CREAM, SA.SAFFRON))
CAPTAIN = (0.0, 36.0, 41.0)
CREW = [(-12.0, 28.0, 11.0), (12.0, 28.0, 11.0), (-12.0, 28.0, -12.0), (12.0, 28.0, -12.0)]
WHEEL = (0.0, 45.5, 28.0)
RUDDER = (0.0, 6.0, 57.0)
FRIEZE_H = 9.2


def lerp(a, b, t):
    return a + (b - a) * t


def table(rows, z):
    if z <= rows[0][0]:
        return rows[0][1]
    for (z0, b0), (z1, b1) in zip(rows, rows[1:]):
        if z <= z1:
            return lerp(b0, b1, (z - z0) / (z1 - z0))
    return rows[-1][1]


def sheer(z):
    if z < -10:
        return 8.0 * ((-10 - z) / 50.0) ** 2
    if z > 10:
        return 5.0 * ((z - 10) / 46.0) ** 2
    return 0.0


def side_x(z, f=1.0):
    return table(RAIL, z) * f


def aim(p, q):
    d = [q[i] - p[i] for i in range(3)]
    n = math.sqrt(sum(v * v for v in d))
    return math.degrees(math.asin(d[1] / n)), math.degrees(math.atan2(d[0], d[2])), n


def beam(g, bone, p, q, w, h, sw, dens=D, ext=0.0, faces=None, only=None, roll=0.0):
    rx, ry, n = aim(p, q)
    c = [(p[i] + q[i]) / 2 for i in range(3)]
    n += ext
    if faces is None and f"{sw}_v" in g.atlas.at:
        faces = {"up": f"{sw}_v", "down": f"{sw}_v"}
    return g.box(bone, (c[0] - w / 2, c[1] - h / 2, c[2] - n / 2), (w, h, n), sw, faces, rotation=(rx, ry, roll), pivot=c, only=only, dens=dens)


def octo(g, bone, at, r, n, sw, axis="y", dens=D, ends=(), shift=None):
    s = 2 * r * math.tan(math.radians(22.5))
    x, y, z = at
    for i in range(4):
        e = min(0.05, n / 12) * i
        turn = 45 * i
        if axis == "y":
            box, rot, pair = ((x - r, y + e, z - s / 2), (2 * r, n - 2 * e, s)), (0, turn, 0), ("east", "west")
        elif axis == "x":
            box, rot, pair = ((x + e, y - r, z - s / 2), (n - 2 * e, 2 * r, s)), (turn, 0, 0), ("up", "down")
        else:
            box, rot, pair = ((x - s / 2, y - r, z + e), (s, 2 * r, n - 2 * e)), (0, 0, turn), ("up", "down")
        faces = {}
        if shift:
            for j, f in enumerate(pair):
                k = (i + 4 * j) * shift[1]
                faces[f] = g.atlas.cut(sw, 0, (shift[0] + k) % 16, g.atlas.at[sw][2], n * dens)
        g.box(bone, box[0], box[1], sw, faces, rotation=rot if turn else None, pivot=at, dens=dens, only=list(pair) + list(ends))


def post(g, bone, x, z, y0, y1, w, sw="spar_v", dens=D, ends=()):
    octo(g, bone, (x, y0, z), w * 0.54, y1 - y0, sw, "y", dens, ends)


def disc_ring(g, bone, c, r, n, w, t, sw, axis="y", dens=D, start=0.0, faces=None, only=None):
    step = 360.0 / n
    chord = 2 * r * math.tan(math.radians(step / 2))
    for i in range(n):
        a = start + step * i
        v = w - (0.08 if i % 2 else 0.0)
        if axis == "y":
            g.box(bone, (c[0] - chord / 2, c[1] - v / 2, c[2] - r), (chord, v, t), sw, faces, rotation=(0, a, 0), pivot=c, dens=dens, only=only)
        else:
            g.box(bone, (c[0] - chord / 2, c[1] + r - t, c[2] - v / 2), (chord, t, v), sw, faces, rotation=(0, 0, a), pivot=c, dens=dens, only=only)


def sheet():
    s = SA.Sheet(1024, 7001)
    s.add("deck", 176, 464, SA.deck(20, 1, 464))
    s.add("frieze", 500, 37, SA.frieze)
    s.add("transom", 148, 164, SA.transom)
    s.add("bulkhead", 172, 32, SA.bulkhead)
    s.add("scroll", 112, 56, SA.scrolls)
    s.add("crest", 48, 30, SA.crest)
    s.add("inlay", 60, 60, SA.inlay)
    s.add("teal", 150, 128, SA.planks(SA.TEAL, 8, 16, [0.52, 0.46, 0.56, 0.5, 0.48, 0.55, 0.5, 0.45]))
    s.add("teal_in", 120, 40, SA.planks(SA.TEAL, 4, 10, [0.36, 0.42, 0.38, 0.34], nails=None))
    s.add("plates", 128, 66, SA.plates(16, 11))
    s.add("wood_d", 128, 64, SA.planks(SA.WOOD_D, 4, 16, nails=None))
    s.add("wood_l", 96, 48, SA.planks(SA.WOOD_L, 4, 12, nails=None))
    s.add("spar", 160, 24, SA.planks(SA.WOOD_D, 2, 12, [0.66, 0.6], nails=None))
    s.add("spar_v", 24, 200, vertical(SA.planks(SA.WOOD_D, 2, 12, [0.66, 0.6], nails=None)))
    s.add("copper", 96, 48, SA.metal(SA.COPPER, 0.56, deep=SA.PATINA))
    s.add("iron", 40, 32, SA.metal(SA.IRON, 0.5))
    s.add("gold", 40, 24, SA.metal(SA.GOLD, 0.6))
    s.add("rope", 96, 8, SA.cable(SA.ROPE))
    s.add("hide", 172, 80, SA.hide)
    s.add("hide_d", 24, 8, SA.metal(SA.HIDE, 0.2))
    s.add("tusk", 6, 64, SA.tusk)
    s.add("cushion", 44, 40, SA.cushion())
    s.add("pane", 14, 18, SA.pane)
    s.add("flame", 8, 8, SA.flame)
    s.add("halo", 32, 32, SA.halo)
    s.add("coins", 32, 22, SA.coins)
    s.add("shroud", 56, 252, SA.shroud)
    s.add("flag", 164, 104, SA.flag)
    s.add("pennant", 120, 26, SA.pennant(SA.SAFFRON, SA.TEAL))
    s.add("ensign", 100, 52, SA.pennant(SA.TEAL, SA.SAFFRON))
    s.add("bunt0", 20, 24, SA.bunting(SA.TEAL))
    s.add("bunt1", 20, 24, SA.bunting(SA.SAFFRON))
    s.add("bunt2", 20, 24, SA.bunting(SA.WINE))
    s.add("dark", 16, 16, dark)
    s.add("eye", 12, 12, whale_eye)
    for tag, fan in (("m", MAIN_FAN), ("f", FORE_FAN)):
        w, h = fan.size()
        for k in range(len(fan.angles) - 1):
            s.add(f"{tag}{k}", w, h, fan.gore(k))
    return s.pack()


def vertical(painter):
    def p(img, rnd):
        w, h = img.size
        tmp = SA.Image.new("RGBA", (h, w), (0, 0, 0, 0))
        painter(tmp, rnd)
        img.paste(tmp.transpose(SA.Image.ROTATE_90), (0, 0))
    return p


def dark(img, rnd):
    px = img.load()
    for y in range(img.size[1]):
        for x in range(img.size[0]):
            k = rnd.randint(0, 6)
            px[x, y] = (12 + k, 11 + k, 14 + k, 255)


def whale_eye(img, rnd):
    px = img.load()
    n = img.size[0]
    for y in range(n):
        for x in range(n):
            u, v = (x + 0.5) / n * 2 - 1, (y + 0.5) / n * 2 - 1
            q = math.hypot(u, v * 1.15)
            c = SA.COPPER[3]
            if q < 0.86:
                c = (14, 18, 26)
            if q < 0.62 and v > 0.1:
                c = (46, 92, 108)
            if math.hypot(u + 0.3, v + 0.36) < 0.27:
                c = (244, 250, 255)
            if q > 1.02:
                c = SA.HIDE[1]
            px[x, y] = tuple(c) + (255,)


def strakes(g, b):
    a = g.atlas
    teal = 0
    for k, (y0, y1, s0, s1, f, zb, zs) in enumerate(LEVELS):
        pts = []
        for z, x in RAIL:
            zz = zb + (z - BOW) * (zs - zb) / (STERN - BOW)
            lo, hi = y0 + s0 * sheer(zz), y1 + s1 * sheer(zz)
            if k == 0 and zz < -20:
                lo += 7.5 * ((-20 - zz) / 25.0) ** 2
            pts.append((max(1.5, x * f), lo, hi, zz))
        run = sum(math.dist((p[0], p[3]), (q[0], q[3])) for p, q in zip(pts, pts[1:]))
        for side in (-1, 1):
            at = 0.0
            for i, (p, q) in enumerate(zip(pts, pts[1:])):
                pm, qm = (p[1] + p[2]) / 2, (q[1] + q[2]) / 2
                P, Q = (side * p[0], pm, p[3]), (side * q[0], qm, q[3])
                rx, ry, n = aim(P, Q)
                h = (p[2] - p[1] + q[2] - q[1]) / 2
                t = 2.4
                nx, nz = math.cos(math.radians(ry)) * side, -math.sin(math.radians(ry)) * side
                out = 0.04 if i % 2 else 0.0
                c = [(P[j] + Q[j]) / 2 for j in range(3)]
                c[0] -= nx * (t / 2 - out)
                c[2] -= nz * (t / 2 - out)
                ext = 0.5
                face = "west" if side < 0 else "east"
                back = "east" if side < 0 else "west"
                faces = {face: None}
                if k < 2:
                    faces[face] = a.window("plates", n * D, h * D)
                elif k < 4:
                    faces[face] = a.row("teal", (teal + i) % 7 // 2, 32, n * D)
                    teal += 3
                else:
                    span = 500 * n / run
                    x = 500 - at * 500 / run - span
                    faces[face] = a.cut("frieze", x, 0, span, 37, flip=side > 0)
                    faces[back] = a.window("teal_in", n * D, 36)
                faces["down"] = "plates" if k < 2 else "teal_in"
                only = [face, "down"] + ([back] if k == 4 else [])
                g.box(b, (c[0] - t / 2, c[1] - h / 2 - out, c[2] - (n + ext) / 2), (t, h + out, n + ext), "teal", faces, rotation=(rx, ry, 0), pivot=c, only=only, dens=D)
                at += n


def rib(g, b, y, z0, z1, w, h, sw, out=0.0, f=1.0, top=None, lift=None, dens=D, ends=()):
    zs = sorted({z0, z1, *(z for z, _ in RAIL if z0 < z < z1)})
    for side in (-1, 1):
        for i, (p, q) in enumerate(zip(zs, zs[1:])):
            yp, yq = (y + (lift or sheer)(v) for v in (p, q))
            P, Q = (side * side_x(p, f), yp, p), (side * side_x(q, f), yq, q)
            rx, ry, n = aim(P, Q)
            c = [(P[j] + Q[j]) / 2 for j in range(3)]
            c[0] += math.cos(math.radians(ry)) * side * (out - w / 2)
            c[2] -= math.sin(math.radians(ry)) * side * (out - w / 2)
            k = 0.03 if i % 2 else 0.0
            faces = {"up": top or sw}
            skip = [s for s in ("north", "south") if s not in ends]
            g.box(b, (c[0] - w / 2 - k, c[1] - h / 2 - k, c[2] - n / 2 - 0.35), (w + 2 * k, h + 2 * k, n + 0.7), sw, faces,
                  rotation=(rx, ry, 0), pivot=c, dens=dens, only=[s for s in ("east", "west", "up", "down", "north", "south") if s not in skip])


def wall(g, b, y0, y1, z0, z1, sw, inner="teal_in", t=2.2, f=1.0, out=0.0):
    a = g.atlas
    zs = sorted({z0, z1, *(z for z, _ in RAIL if z0 < z < z1)})
    for side in (-1, 1):
        face, back = ("west", "east") if side < 0 else ("east", "west")
        for i, (p, q) in enumerate(zip(zs, zs[1:])):
            h = y1 - y0
            P = (side * (side_x(p, f) + out), (y0 + y1) / 2 + sheer(p), p)
            Q = (side * (side_x(q, f) + out), (y0 + y1) / 2 + sheer(q), q)
            rx, ry, n = aim(P, Q)
            c = [(P[j] + Q[j]) / 2 for j in range(3)]
            k = t / 2 + (0.1 if i % 2 else 0.14)
            c[0] -= math.cos(math.radians(ry)) * side * k
            c[2] += math.sin(math.radians(ry)) * side * k
            g.box(b, (c[0] - t / 2, c[1] - h / 2, c[2] - n / 2 - 0.25), (t, h, n + 0.5), sw,
                  {face: a.row(sw, i % 3, 32, n * D) if sw == "teal" else sw, back: inner}, rotation=(rx, ry, 0), pivot=c, dens=D,
                  only=[face, back, "north", "south"])


def slices(z0, z1, step=2.2, most=26.0):
    out, z = [z0], z0
    while z < z1 - 0.01:
        n = z
        while n < z1 and n - z < most and abs(side_x(min(z1, n + 0.5)) - side_x(z)) <= step:
            n = min(z1, n + 0.5)
        n = max(n, z + 0.5)
        if z1 - n < 2:
            n = z1
        out.append(n)
        z = n
    return out


def decks(g, b):
    a = g.atlas
    for y, z0, z1 in ((FORE_DECK, -58.0, FORE_Z), (DECK, FORE_Z, AFT_Z), (AFT_DECK, AFT_Z, 55.0)):
        cuts = slices(z0, z1)
        for p, q in zip(cuts, cuts[1:]):
            w = min(side_x(p), side_x(q)) - 0.7
            u = {"uv": None}
            u = a.cut("deck", (22 - w) * D, (STERN - q) * D, 2 * w * D, (q - p) * D)
            g.box(b, (-w, y - 1, p), (2 * w, 1, q - p), "deck", {"up": u}, only=["up"])
    a_w = side_x(AFT_Z) - 1.0
    g.box(b, (-a_w, DECK, AFT_Z), (2 * a_w, AFT_DECK - DECK - 0.02, 1.0), "bulkhead", {"north": a.full("bulkhead")}, only=["north"])
    g.box(b, (-a_w, AFT_DECK - 0.9, AFT_Z - 0.8), (2 * a_w, 1.1, 1.6), "copper", dens=D, only=["north", "up", "down"])
    f_w = side_x(FORE_Z) - 1.2
    g.box(b, (-f_w, DECK, FORE_Z - 1), (2 * f_w, FORE_DECK - DECK - 0.02, 1.0), "teal_in", dens=D, only=["south"])
    g.box(b, (-f_w, FORE_DECK - 0.9, FORE_Z - 0.8), (2 * f_w, 1.1, 1.6), "copper", dens=D, only=["south", "up", "down"])
    g.box(b, (-7.5, DECK, -19.5), (15, 0.12, 15), "inlay", {"up": a.full("inlay")}, only=["up"])


def keel(g, b):
    path = [(-8.6, 52.0), (-8.6, -26.0), (-6.0, -38.0), (0.0, -48.0), (8.0, -54.5), (17.0, -58.5), (27.0, -61.0), (39.5, -62.0)]
    for i, ((y0, z0), (y1, z1)) in enumerate(zip(path, path[1:])):
        w = 3.4 - (0.06 if i % 2 else 0)
        beam(g, b, (0, y1, z1), (0, y0, z0), w, 3.4, "copper" if y1 < 5 else "wood_d", ext=1.2, faces={}, dens=D)
    g.box(b, (-7.6, -7.7, -36.0), (15.2, 1, 24.0), "plates", only=["down"], dens=D)
    g.box(b, (-11.2, -8.1, -12.0), (22.4, 1, 63.0), "plates", only=["down"], dens=D)


def stern(g, b, lamps=True):
    a = g.atlas
    w, h = 37.0, 41.0
    g.box(b, (-w / 2, 6.0, STERN - 0.4), (w, h, 1.4), "transom", {"south": a.full("transom"), "north": a.full("transom", True)}, only=["south"])
    g.box(b, (-w / 2 + 1.2, 6.0, STERN - 0.8), (w - 2.4, h - 8.6, 0.6), "teal_in", only=["north"], dens=D)
    g.box(b, (-13.0, -7.6, 49.0), (26.0, 14.4, 4.0), "plates", only=["south", "down"], dens=D)
    g.bone("rudder", b, RUDDER)
    g.box("rudder", (-1.1, -8.6, 57.4), (2.2, 20.0, 6.5), "wood_d", {"west": "wood_d", "east": "wood_d"}, dens=D)
    g.box("rudder", (-1.4, -4.0, 57.0), (2.8, 1.4, 7.2), "copper", dens=D)
    g.box("rudder", (-1.4, 6.0, 57.0), (2.8, 1.4, 7.2), "copper", dens=D)
    beam(g, b, (0, 45.0, 56.8), (0, 66.0, 63.0), 1.1, 1.1, "spar")
    cloth(g, b, "ens", "ensign", (0, 64.4, 63.0), 25.0, 13.0, 4)
    if not lamps:
        return
    for x in (-13.6, 13.6):
        lantern(g, b, (x, 49.4, 57.4), "lamp_s" + ("r" if x < 0 else "l"), hang=False)
    g.bone("lt_win", b, (0, 28.0, 57.0))
    for s in (-1, 1):
        cx = 74 + s * 47.36
        g.box("lt_win", (-s * 11.84 - 2.75, 21.9, STERN + 1.02), (5.5, 12.0, 0.02), "transom", {"south": a.cut("transom", cx - 11, 52, 22, 48)}, only=["south"])


def cloth(g, parent, tag, sw, at, w, h, n):
    a = g.atlas
    _, _, tw, th = a.at[sw]
    seg = w / n
    last = parent
    for i in range(n):
        z = at[2] + seg * i
        g.bone(f"{tag}{i}", last, (at[0], at[1], z))
        last = f"{tag}{i}"
        x0 = tw * i / n
        g.box(last, (at[0] - 0.05, at[1] - h, z), (0.1, h, seg), sw,
              {"east": a.cut(sw, x0, 0, tw / n, th), "west": a.cut(sw, x0, 0, tw / n, th, flip=True)}, only=["east", "west"])


def lantern(g, parent, at, tag, hang=True, k=1.0):
    x, y, z = at
    g.bone(tag, parent, (x, y + (9.6 * k if hang else 0), z))
    b = tag
    if hang:
        beam(g, b, (x, y + 7.2 * k, z), (x, y + 9.8 * k, z), 0.5, 0.5, "iron")
    else:
        g.box(b, (x - 0.7, y - 5.4, z - 0.7), (1.4, 5.4, 1.4), "copper", dens=D)
    g.box(b, (x - 2.4 * k, y, z - 2.4 * k), (4.8 * k, 0.9 * k, 4.8 * k), "copper", dens=D)
    g.box(b, (x - 2.5 * k, y + 5.6 * k, z - 2.5 * k), (5.0 * k, 0.8 * k, 5.0 * k), "copper", dens=D)
    g.box(b, (x - 1.6 * k, y + 6.4 * k, z - 1.6 * k), (3.2 * k, 0.9 * k, 3.2 * k), "copper", dens=D)
    for sx in (-1, 1):
        for sz in (-1, 1):
            g.box(b, (x + sx * 1.85 * k - 0.3, y + 0.9 * k, z + sz * 1.85 * k - 0.3), (0.6, 4.7 * k, 0.6), "copper", dens=D, only=["north", "south", "east", "west"])
    glow = f"lt_{tag}"
    g.bone(glow, b, (x, y + 3.2 * k, z))
    pane = g.atlas.full("pane")
    g.box(glow, (x - 1.7 * k, y + 0.9 * k, z - 1.7 * k), (3.4 * k, 4.7 * k, 3.4 * k), "pane", {f: pane for f in ("north", "south", "east", "west")},
          only=["north", "south", "east", "west"])
    r, c = 7.5 * k, y + 3.2 * k
    h = g.atlas.full("halo")
    halo = f"{glow}_h"
    g.bone(halo, glow, (x, c, z))
    for turn in (45, -45):
        g.box(halo, (x - r, c - r, z - 0.02), (2 * r, 2 * r, 0.04), "halo", {"north": h, "south": h}, only=["north", "south"], rotation=(0, turn, 0), pivot=(x, c, z))
    g.box(halo, (x - r, c - 0.02, z - r), (2 * r, 0.04, 2 * r), "halo", {"up": h, "down": h}, only=["up", "down"])


WHALE = [(-49.0, -55.0, 7.3, 8.1, 22.2), (-55.0, -71.0, 8.1, 8.9, 22.8), (-71.0, -74.8, 7.6, 8.3, 23.0), (-74.8, -78.0, 6.7, 7.3, 23.0),
         (-78.0, -80.6, 5.5, 6.0, 22.8), (-80.6, -82.6, 4.1, 4.5, 22.5), (-82.6, -84.0, 2.5, 2.8, 22.3)]
WHALE_TOP = 32.0


def figurehead(g, b):
    a = g.atlas
    g.bone("whale", b, (0, 20.0, -55.0), rotation=(-20, 0, 0))
    w = "whale"

    def skin(o, s, only=None, rotation=None, pivot=None, bone=w):
        v = (WHALE_TOP - o[1] - s[1]) * D
        faces = {}
        for f in ("east", "west"):
            x = (o[2] + 86.0) * D if f == "east" else 172 - (o[2] + s[2] + 86.0) * D
            faces[f] = a.cut("hide", max(0, min(172 - s[2] * D, x)), v, s[2] * D, s[1] * D)
        for f in ("north", "south"):
            faces[f] = a.cut("hide", max(0, min(172 - s[0] * D, (o[0] + 10) * D)), v, s[0] * D, s[1] * D)
        faces["up"] = a.cut("hide", a.pick.randint(0, 40), 2, s[0] * D, min(40, s[2] * D))
        faces["down"] = a.cut("hide", a.pick.randint(0, 40), 62, s[0] * D, min(16, s[2] * D))
        g.box(bone, o, s, "hide", faces, only=only, rotation=rotation, pivot=pivot)
    for z1, z0, rx, ry, cy in WHALE:
        for j, (kx, ky) in enumerate(((1.0, 0.42), (0.86, 0.74), (0.56, 1.0))):
            e = 0.04 * j
            skin((-rx * kx, cy - ry * ky, z0 + e), (2 * rx * kx, 2 * ry * ky, z1 - z0 - 2 * e))
    eye = a.full("eye")
    for s in (-1, 1):
        out = "west" if s < 0 else "east"
        g.box(w, (s * 8.1 - 0.12, 22.4, -70.9), (0.24, 3.0, 3.0), "eye", {out: eye}, only=[out])
        g.box(w, (s * 7.7 - 0.8, 25.2, -71.6), (1.6, 0.9, 4.6), "hide_d", dens=D, rotation=(-10, 0, 0))
        for z1, z0, x, y in ((-70.8, -74.9, 6.54, 19.1), (-74.7, -78.1, 5.76, 18.7), (-77.9, -80.7, 4.73, 18.9)):
            g.box(w, (s * x - 0.14, y, z0), (0.28, 0.5, z1 - z0), "dark", dens=D, only=[out, "up", "down", "north"])
    g.box(w, (-1.3, 31.35, -68.0), (2.6, 0.4, 1.8), "dark", dens=D, only=["up", "east", "west", "north", "south"])
    tip = 22.6
    run = 0.0
    for z0, z1, r in ((-80.0, -91.0, 1.65), (-91.0, -101.0, 1.3), (-101.0, -110.5, 0.95), (-110.5, -119.0, 0.6)):
        octo(g, w, (0, tip, z1), r, z0 - z1, "tusk", "z", ends=("north",), shift=(run % 16, 2))
        run += (z0 - z1) * D
    disc_ring(g, w, (0, tip, -84.9), 2.5, 8, 1.6, 0.9, "copper", axis="z")
    disc_ring(g, w, (0, tip, -100.8), 1.75, 8, 1.0, 0.5, "copper", axis="z")
    for s, tag in ((-1, "fin_r"), (1, "fin_l")):
        g.bone(tag, w, (s * 6.8, 17.5, -61.0))
        for i in range(3):
            o = (s * (6.8 + 4.6 * i) - (0 if s > 0 else 4.8), 16.7 + i * 0.05, -63.2 + i * 1.5)
            q = (4.8, 1.7 - i * 0.35, 7.4 - i * 1.56)
            skin(o, q, rotation=(0, s * 18, s * 26), pivot=(s * 6.8, 17.5, -61.0), bone=tag)


def rail_caps(g, b):
    rib(g, b, 31.2, -36.0, AFT_Z, 3.4, 1.5, "wood_d", out=0.7, top="wood_d")
    rib(g, b, 30.35, -36.0, AFT_Z, 0.7, 0.8, "copper", out=0.9)
    rib(g, b, 21.6, -58.0, STERN, 1.7, 2.0, "copper", out=0.85)
    wall(g, b, 30.4, 36.4, BOW, -36.0, "teal")
    rib(g, b, 37.0, -58.6, -36.0, 3.4, 1.5, "wood_d", out=0.7, ends=("south",))
    rib(g, b, 36.1, -58.6, -36.0, 0.7, 0.8, "copper", out=0.9)
    rib(g, b, 30.7, -58.6, -36.0, 0.7, 1.0, "copper", out=0.6)
    wall(g, b, 30.4, 39.2, AFT_Z, STERN, "teal")
    rib(g, b, 39.8, AFT_Z - 0.6, STERN, 3.4, 1.5, "wood_d", out=0.7, ends=("north",))
    rib(g, b, 38.9, AFT_Z - 0.6, STERN, 0.7, 0.8, "copper", out=0.9)
    rib(g, b, 30.7, AFT_Z, STERN, 0.7, 1.0, "copper", out=0.6)
    for s in (-1, 1):
        for z, y0, y1 in ((-36.0, 31.0, 38.6), (AFT_Z, 31.0, 41.4)):
            x = s * (side_x(z) - 0.9)
            g.box(b, (x - 1.7, y0 + sheer(z), z - 1.7), (3.4, y1 - y0, 3.4), "wood_d", dens=D)
            g.box(b, (x - 2.0, y1 + sheer(z), z - 2.0), (4.0, 1.0, 4.0), "copper", dens=D)
            g.box(b, (x - 1.2, y1 + 1.0 + sheer(z), z - 1.2), (2.4, 2.0, 2.4), "copper", dens=D)


def carvings(g, b):
    a = g.atlas
    for s in (-1, 1):
        face = "west" if s < 0 else "east"
        for z0, z1, y, h, f, flip in ((-55.0, -37.5, 15.6, 9.0, 0.985, False), (30.0, 54.0, 35.0, 7.4, 1.0, True)):
            P = (s * (side_x(z0, f) + 0.35), y + sheer(z0) * (0.75 if f < 1 else 1), z0)
            Q = (s * (side_x(z1, f) + 0.35), y + sheer(z1) * (0.75 if f < 1 else 1), z1)
            rx, ry, n = aim(P, Q)
            c = [(P[j] + Q[j]) / 2 for j in range(3)]
            bulge = 1.05 if f < 1 else 0.25
            c[0] += s * bulge
            g.box(b, (c[0] - 0.1, c[1] - h / 2, c[2] - n / 2), (0.2, h, n), "scroll", {face: a.full("scroll", flip=(s > 0) != flip)}, only=[face], rotation=(rx, ry, 0), pivot=c)


def guns(g, b):
    for s in (-1, 1):
        for z in (-15.0, 2.0, 19.0):
            y = 17.4
            o = s * (side_x(z, 0.97) + 0.35)
            out = "west" if s < 0 else "east"
            for dy, dz, h, d in ((-3.7, -3.7, 1.1, 7.4), (2.6, -3.7, 1.1, 7.4), (-2.6, -3.7, 5.2, 1.1), (-2.6, 2.6, 5.2, 1.1)):
                g.box(b, (o - 0.5, y + dy, z + dz), (1.0, h, d), "copper", dens=D)
            g.box(b, (o + s * 0.1 - 0.05, y - 2.7, z - 2.7), (0.1, 5.4, 5.4), "dark", dens=D, only=[out])
            root = o if s > 0 else o - 6.0
            octo(g, b, (root, y, z), 1.5, 6.0, "iron", "x")
            octo(g, b, (o + 5.6 if s > 0 else o - 7.2, y, z), 2.0, 1.6, "copper", "x", ends=("east", "west"))
            octo(g, b, (o + 2.2 if s > 0 else o - 3.0, y, z), 1.8, 0.8, "copper", "x", ends=("east", "west"))
            tip = o + s * 7.2
            octo(g, b, (tip - (0.3 if s > 0 else 0.4), y, z), 1.25, 0.7, "dark", "x", ends=(out,))
            g.box(b, (o + s * 0.4 - (0 if s > 0 else 6.6), y + 3.7, z - 3.3), (6.6, 0.8, 6.6), "teal_in", {"up": "teal_in", "down": "wood_d"}, dens=D,
                  rotation=(0, 0, s * -28), pivot=(o + s * 0.4, y + 4.0, z))


def anchor(g, b):
    for s in (-1, 1):
        z = -28.5
        x = s * (side_x(z, 0.97) + 2.2)
        y = 15.0
        g.box(b, (x - 0.6, y - 2.0, z - 0.6), (1.2, 12.0, 1.2), "iron", dens=D)
        g.box(b, (x - 0.5, y + 6.6, z - 3.4), (1.0, 1.0, 6.8), "wood_d", dens=D)
        for d in (-1, 1):
            k = 0.5 + 0.05 * d
            g.box(b, (x - k, y - 2.6, z - (0 if d > 0 else 4.6)), (2 * k, 1.2, 4.6), "iron", dens=D, rotation=(d * 24, 0, 0), pivot=(x, y - 2.0, z))
            g.box(b, (x - 0.8, y - 1.2, z + d * 4.2 - 0.9), (1.6, 2.4, 1.8), "iron", dens=D, rotation=(d * 40, 0, 0))
        beam(g, b, (x, y + 10.0, z), (x - s * 0.6, y + 16.6, z + 0.8), 0.8, 0.8, "rope")


def seats(g, b):
    a = g.atlas
    for x, y, z in CREW:
        g.box(b, (x - 5.2, DECK, z - 6.0), (10.4, y - DECK - 1.6, 9.4), "wood_d", {"down": None}, dens=D)
        g.box(b, (x - 5.6, y - 2.3, z - 6.4), (11.2, 0.8, 10.2), "copper", dens=D)
        g.box(b, (x - 5.3, y - 1.5, z - 6.1), (10.6, 1.5, 9.6), "cushion", {"up": a.full("cushion"), "down": None}, dens=2)
        g.box(b, (x - 5.4, y - 1.4, z + 3.0), (10.8, 9.2, 1.4), "wood_d", {"south": a.full("crest"), "north": a.full("crest")}, dens=D)
        g.box(b, (x - 5.8, y + 7.8, z + 2.7), (11.6, 1.1, 2.0), "copper", dens=D)
    x, y, z = CAPTAIN
    g.box(b, (-6.6, AFT_DECK, z - 6.4), (13.2, y - AFT_DECK - 1.6, 11.4), "wood_d", {"down": None}, dens=D)
    g.box(b, (-7.0, y - 2.4, z - 6.8), (14.0, 0.9, 12.0), "copper", dens=D)
    g.box(b, (-5.6, y - 1.5, z - 6.4), (11.2, 1.5, 9.6), "cushion", {"up": a.full("cushion"), "down": None}, dens=2)
    g.box(b, (-7.0, y - 1.5, z + 3.0), (14.0, 15.6, 2.0), "wood_d", dens=D)
    g.box(b, (-5.6, y + 1.0, z + 2.7), (11.2, 7.0, 0.5), "cushion", {"north": a.full("cushion")}, only=["north"], dens=2)
    g.box(b, (-6.0, y + 8.2, z + 2.6), (12.0, 7.0, 2.8), "copper", {"north": a.full("crest"), "south": a.full("crest")}, dens=D)
    g.box(b, (-6.0, y + 0.4, z + 4.7), (12.0, 7.4, 0.5), "copper", {"south": a.full("crest")}, only=["south"], dens=D)
    for s in (-1, 1):
        g.box(b, (s * 7.2 - 1.0, y - 1.6, z + 2.4), (2.0, 17.7, 3.0), "copper", dens=D)
        g.box(b, (s * 7.2 - 1.3, y + 16.1, z + 2.1), (2.6, 2.6, 3.6), "gold", dens=D)
        g.box(b, (s * 6.7 - 0.9, y + 3.6, z - 5.4), (1.8, 1.2, 8.4), "wood_d", dens=D)
        g.box(b, (s * 6.7 - 1.0, y - 1.5, z - 5.6), (2.0, 6.6, 1.8), "copper", dens=D)


def helm(g, b):
    x, y, z = WHEEL
    g.box(b, (-2.6, AFT_DECK, z - 4.6), (5.2, 2.0, 4.6), "copper", dens=D)
    g.box(b, (-1.7, AFT_DECK + 2.0, z - 4.0), (3.4, y - AFT_DECK - 0.4, 2.8), "wood_d", dens=D)
    g.box(b, (-2.1, y + 1.4, z - 4.4), (4.2, 1.0, 3.6), "copper", dens=D)
    g.bone("wheel", b, WHEEL)
    g.box("wheel", (-1.5, y - 1.5, z - 1.6), (3.0, 3.0, 2.4), "copper", dens=D)
    g.box("wheel", (-0.8, y - 0.8, z + 0.8), (1.6, 1.6, 0.6), "gold", dens=D)
    disc_ring(g, "wheel", (x, y, z), 6.6, 12, 1.1, 1.2, "spar", axis="z", start=15)
    disc_ring(g, "wheel", (x, y, z), 6.2, 12, 1.4, 0.4, "copper", axis="z", start=15)
    for i in range(8):
        turn = {"rotation": (0, 0, 45 * i), "pivot": WHEEL}
        g.box("wheel", (-0.35, y + 1.3, z - 0.35), (0.7, 6.4, 0.7), "spar_v", dens=D, **turn)
        g.box("wheel", (-0.59, y + 6.6, z - 0.59), (1.18, 2.0, 1.18), "gold" if i == 0 else "wood_l", dens=D, **turn)
        g.box("wheel", (-0.35, y + 8.6, z - 0.35), (0.7, 0.4, 0.7), "copper", dens=D, **turn)


def mast(g, b, at, foot, top, w, nest=None):
    x, _, z = at
    mid = at[1] - 4
    post(g, b, x, z, foot, mid, w)
    post(g, b, x, z, mid, top, w * 0.78)
    for y, k in ((foot, 1.55), (foot + 2.2, 1.3)):
        g.box(b, (x - w * k / 2, y, z - w * k / 2), (w * k, 2.2, w * k), "copper", dens=D)
    for y in (foot + 14.0, mid - 1.0, (mid + top) / 2 + 6):
        r = w * (0.62 if y < mid - 2 else 0.52)
        disc_ring(g, b, (x, y, z), r + 0.35, 8, 1.6, 0.8, "copper")
    if nest:
        disc_ring(g, b, (x, nest + 3.4, z), 7.2, 8, 6.4, 1.0, "wood_d", faces={"up": "copper"})
        disc_ring(g, b, (x, nest + 6.4, z), 7.6, 8, 1.2, 1.6, "copper")
        g.box(b, (x - 5.6, nest, z - 5.6), (11.2, 1.0, 11.2), "wood_l", dens=D)
        g.box(b, (x - 5.6, nest + 0.05, z - 5.6), (11.2, 0.9, 11.2), "wood_l", dens=D, rotation=(0, 45, 0), pivot=(x, nest, z))
        g.box(b, (x - 2.6, nest - 3.0, z - 2.6), (5.2, 3.0, 5.2), "copper", dens=D)


def sail(g, b, tag, fan, at):
    a = g.atlas
    g.bone(f"sail_{tag}", b, at)
    n = len(fan.angles) - 1
    pz = at[2] + 1.4
    for k in range(n):
        name = f"s{tag}{k}"
        g.bone(name, f"sail_{tag}", (at[0], at[1], pz), rotation=(fan.angles[k], 0, 0))
        off = 0.1 * (k - n / 2)
        w, h = fan.size()
        g.box(name, (at[0] + off - 0.08, at[1], pz), (0.16, fan.height, fan.reach), f"{tag}{k}",
              {"east": a.full(f"{tag}{k}"), "west": a.full(f"{tag}{k}", True)}, only=["east", "west"])
        L = fan.lengths[k]
        t = 1.5 if k == 0 else 1.1
        g.box(name, (at[0] + off - t / 2, at[1] - t / 2, pz), (t, t, L), "spar", {"up": "spar_v", "down": "spar_v"}, dens=D)
        g.box(name, (at[0] + off - 0.8, at[1] - 0.8, pz + L - 0.4), (1.6, 1.6, 1.8), "copper", dens=D)
        if k == n - 1:
            gap = fan.angles[n] - fan.angles[k]
            L = fan.lengths[n]
            piv = (at[0], at[1], pz)
            g.box(name, (at[0] + off - t / 2, at[1] - t / 2, pz), (t, t, L), "spar", {"up": "spar_v", "down": "spar_v"}, dens=D, rotation=(gap, 0, 0), pivot=piv)
            g.box(name, (at[0] + off - 0.8, at[1] - 0.8, pz + L - 0.4), (1.6, 1.6, 1.8), "copper", dens=D, rotation=(gap, 0, 0), pivot=piv)
    disc_ring(g, f"sail_{tag}", (at[0], at[1], pz), 3.4, 10, 1.4, 1.0, "copper", axis="y")
    g.box(f"sail_{tag}", (at[0] - 1.2, at[1] - 3.0, pz - 3.0), (2.4, 6.0, 6.0), "copper", dens=D)


def rigging(g, b):
    a = g.atlas
    for x0, y0, z, x1, y1, w in ((21.2, 32.6, 1.0, 1.6, 92.0, 13.0), (17.6, 33.0, -36.0, 1.6, 84.0, 11.0)):
        for s in (-1, 1):
            n = math.hypot(x0 - x1, y1 - y0)
            tilt = math.degrees(math.atan2(x0 - x1, y1 - y0))
            c = (s * (x0 + x1) / 2, (y0 + y1) / 2, z)
            f = a.full("shroud")
            g.box(b, (c[0] - 0.05, c[1] - n / 2, z - w / 2), (0.1, n, w), "shroud", {"east": f, "west": f}, only=["east", "west"], rotation=(0, 0, -s * tilt), pivot=c)
    tip = (0.0, 44.4, -113.6)
    lines = [(tip, (0, 107.0, -36.5), 9), ((0, 106.0, -35.5), (0, 118.0, -1.0), 5)]
    i = 0
    for p, q, n in lines:
        pts = []
        sag = 5.0 if n > 6 else 3.0
        for k in range(9):
            t = k / 8
            pts.append(tuple(lerp(p[j], q[j], t) - (sag * 4 * t * (1 - t) if j == 1 else 0) for j in range(3)))
        for j, (u, v) in enumerate(zip(pts, pts[1:])):
            t = 0.5 if j % 2 else 0.42
            beam(g, b, u, v, t, t, "rope", ext=0.2, dens=2, faces={})
        for k in range(n):
            t = (k + 0.7) / (n + 0.4)
            c = [lerp(p[j], q[j], t) - (sag * 4 * t * (1 - t) if j == 1 else 0) for j in range(3)]
            g.bone(f"bunt{i}", b, c)
            f = a.full(f"bunt{i % 3}")
            g.box(f"bunt{i}", (c[0] - 0.04, c[1] - 6.0, c[2] - 2.5), (0.08, 6.0, 5.0), "bunt0", {"east": f, "west": f}, only=["east", "west"])
            i += 1


def cargo(g, b):
    a = g.atlas
    for x, z in ((-9.6, -44.0), (9.4, -44.6), (10.4, -36.4)):
        octo(g, b, (x, FORE_DECK, z), 2.8, 7.4, "spar_v", "y")
        octo(g, b, (x, FORE_DECK + 7.0, z), 2.6, 0.3, "wood_l", "y", ends=("up",))
        octo(g, b, (x, FORE_DECK + 2.4, z), 3.0, 2.6, "spar_v", "y", ends=("up", "down"))
        for y in (1.0, 5.6):
            disc_ring(g, b, (x, FORE_DECK + y + 0.4, z), 3.1, 8, 0.8, 0.5, "copper")
    x, z = -13.2, 48.0
    y = AFT_DECK
    g.box(b, (x - 4.6, y, z - 3.2), (9.2, 4.6, 6.4), "wood_d", {"down": None, "up": "coins"}, dens=D)
    g.box(b, (x - 3.9, y + 4.6, z - 2.5), (7.8, 0.9, 5.0), "coins", dens=D)
    g.box(b, (x - 2.2, y + 5.4, z - 1.5), (4.6, 0.8, 3.2), "coins", dens=D)
    g.box(b, (x - 4.6, y + 4.6, z + 3.2), (9.2, 4.4, 1.4), "wood_d", dens=D, rotation=(18, 0, 0), pivot=(x, y + 4.6, z + 3.2))
    for d in (-4.8, 3.6):
        g.box(b, (x + d, y - 0.02, z - 3.4), (1.2, 4.9, 6.8), "copper", dens=D)
    g.box(b, (x - 0.9, y + 2.8, z - 3.8), (1.8, 2.2, 0.7), "gold", dens=D)
    for i, r in enumerate((3.4, 2.5)):
        disc_ring(g, b, (13.0, AFT_DECK + 0.6 + i * 0.9, 48.6), r, 8, 1.0, 1.1, "rope", dens=2)


def ship(ident="geometry.truepiece.ship_narwhal", s=None):
    s = s or sheet()
    g = Geo(ident, s, bounds=(16, 14), offset=(0, 5, 0))
    g.bone("root", None, (0, 0, 0))
    g.bone("hull", "root", (0, WATER, 0))
    b = "hull"
    strakes(g, b)
    keel(g, b)
    decks(g, b)
    rail_caps(g, b)
    carvings(g, b)
    stern(g, b)
    guns(g, b)
    anchor(g, b)
    figurehead(g, b)
    seats(g, b)
    helm(g, b)
    mast(g, b, MAIN, DECK, 138.0, 5.0, nest=119.0)
    mast(g, b, FORE, FORE_DECK, 114.0, 4.4)
    sail(g, b, "m", MAIN_FAN, MAIN)
    sail(g, b, "f", FORE_FAN, FORE)
    rigging(g, b)
    cloth(g, b, "flag", "flag", (0.0, 137.4, 2.6), 38.0, 24.0, 5)
    beam(g, b, (0.0, 113.0, -36.0), (0.0, 123.4, -36.0), 0.9, 0.9, "spar_v", faces={})
    g.box(b, (-0.8, 123.2, -36.8), (1.6, 1.6, 1.6), "gold", dens=D)
    cloth(g, b, "pen", "pennant", (0.0, 122.6, -35.6), 26.0, 5.6, 4)
    lantern(g, b, (0.0, 29.7, -103.0), "lamp_b", hang=True)
    cargo(g, b)
    return g, s


def count(g):
    cubes = sum(len(b["cubes"]) for b in g.bones)
    return cubes, sum(len(c["uv"]) for b in g.bones for c in b["cubes"]), len(g.bones)


SHIP = "ship_narwhal"
ITEM = "copper_narwhal"
ID = f"truepiece:{SHIP}"
NAME, TITLE = "Copper Narwhal", "§3Copper Narwhal"
LORE = "A two-masted pirate ship with five seats"
TEX = f"textures/entity/truepiece/{SHIP}"
TOY_TEX = f"textures/models/truepiece/{ITEM}"
LOOT = f"loot_tables/entities/{SHIP}.json"
RC_MAIN, RC_GLOW = "controller.render.truepiece.ship", "controller.render.truepiece.ship_glow"
SEATS = [CAPTAIN] + CREW
BOX = (2.6, DECK / 16)
HIT_BOX = (4.2, 2.4)
CAMERA = 9.5
SINK = 0.236
HULL = [(3.7, 0.0), (2.6, 0.95), (1.2, 1.3), (-0.4, 1.4), (-2.0, 1.35), (-3.3, 1.1)]
CLOTHS = (("flag", 5, 13.0, 9.0), ("pen", 4, 15.0, 12.0), ("ens", 4, 13.0, 8.0))
LANG = [f"entity.{ID}.name={NAME}", f"action.hint.exit.{ID}=Tap sneak to leave the ship",
        f"action.hint.exit.scheme.{ID}=Tap dismount to leave the ship",
        f"action.hint.exit.console.{ID}=Press :_input_key.sneak: to leave the ship"]


def seat_at(seat):
    x, y, z = seat
    return [r2(x / 16), r2(y / 16 - SINK), r2(-z / 16)]


def wave(amp, speed, phase=0.0):
    return f"{r2(amp)} * math.sin(q.life_time * {r2(speed)} + {r2(phase)})"


def billow(fan, k, amp):
    n = len(fan.angles) - 1
    t0, t1 = (math.radians(fan.angles[j]) for j in (k, k + 1))
    b0, b1 = (amp * math.sin(math.pi * j / n) for j in (k, k + 1))
    det = math.cos(t0) * math.sin(t1) - math.sin(t0) * math.cos(t1)
    return (b0 * math.sin(t1) - b1 * math.sin(t0)) / det, (math.cos(t0) * b1 - math.cos(t1) * b0) / det


FANS = (("m", MAIN_FAN, 1), ("f", FORE_FAN, -1))
PRE = [
    "v.run = math.lerp(v.run ?? 0, q.property('truepiece:run'), math.min(1, q.delta_time * 1.2));",
    "v.helm = math.lerp(v.helm ?? 0, q.property('truepiece:helm'), math.min(1, q.delta_time * 3.5));",
    "v.open = math.lerp(v.open ?? q.property('truepiece:open'), q.property('truepiece:open'), math.min(1, q.delta_time * 2.4));",
    "v.grow = math.clamp(v.open * 2.4, 0, 1);",
    "v.sails = math.clamp(v.open * 1.5 - 0.5, 0, 1);",
    "v.fill = (4 + 6 * v.run + 0.6 * math.sin(q.life_time * 130)) * v.sails;",
    "v.trim = (14 + 36 * v.run + 1.5 * math.sin(q.life_time * 43)) * v.sails;",
    "v.night = math.clamp(math.abs(q.time_of_day - 0.5) * 8 - 1.2, 0, 1);",
]


def cloth_bones(run="v.run"):
    out = {}
    for tag, n, amp, droop in CLOTHS:
        for i in range(n):
            out[f"{tag}{i}"] = {"rotation": [f"-{r2(droop)} * (1 - {run})" if i == 0 else 0, wave(amp * (0.5 if i == 0 else 1.0), 344, -63 * i), 0]}
    return out


def animation(g):
    b = {"hull": {"rotation": [f"{wave(0.7, 52)} - 0.8 * v.run", 0, f"{wave(0.9, 37)} + 2.2 * v.helm * v.run"],
                  "position": [0, wave(0.3, 61), 0], "scale": "0.15 + 0.85 * v.grow"},
         "wheel": {"rotation": [0, 0, "-130 * v.helm"]},
         "rudder": {"rotation": [0, "-28 * v.helm", 0]},
         "fin_r": {"rotation": [0, 0, "(4 + 8 * v.run) * math.sin(q.life_time * 150)"]},
         "fin_l": {"rotation": [0, 0, "-(4 + 8 * v.run) * math.sin(q.life_time * 150)"]},
         "lamp_b": {"rotation": [f"{wave(5, 83)} + 5 * v.run", 0, f"{wave(6, 67)} - 2.2 * v.helm * v.run"]}}
    for tag, fan, sg in FANS:
        b[f"sail_{tag}"] = {"rotation": [0, f"{'v.trim' if sg > 0 else '-v.trim'} - 5 * v.helm * v.sails", 0]}
        for k in range(len(fan.angles) - 1):
            y, z = billow(fan, k, -sg)
            b[f"s{tag}{k}"] = {"rotation": [f"{r2(fan.angles[-1] - fan.angles[k] - 2)} * (1 - v.sails)", f"{r2(y)} * v.fill", f"{r2(z)} * v.fill"]}
    b.update(cloth_bones())
    i = 0
    while f"bunt{i}" in g.by:
        b[f"bunt{i}"] = {"rotation": [0, 0, f"(8 + 8 * v.run) * math.sin(q.life_time * 160 + {i * 47 % 360})"]}
        i += 1
    for j, name in enumerate(n for n in g.by if n.endswith("_h")):
        b[name] = {"scale": f"0.5 + 0.5 * v.night + {wave(0.04, 420, 90 * j)}"}
    missing = [n for n in b if n not in g.by]
    if missing:
        raise ValueError(f"no such bones: {missing}")
    return {"loop": True, "bones": b}


TOY_AT = (0.0, 65.0, -12.0)
HELD_K, DROP_K, DROP_SCALE = 0.062, 0.1, 0.9
KEEL, AFT = 73.5, 76.0
HAND = (0.0, FM.GRIP_Y + KEEL * HELD_K - 1.4, -AFT * HELD_K - 1.6)
ITEM_AT = (-6.0, 15.0, 1.0)
FIRST_AT, FIRST_BOW, FIRST_UP = (10.5, -6.0, 18.0), (-0.86, 0.0, 0.5), (0.05, 1.0, -0.28)


def toy():
    g = Geo("toy", sheet())
    b = g.bone("hull", None, (0, WATER, 0))
    strakes(g, b)
    keel(g, b)
    decks(g, b)
    rail_caps(g, b)
    stern(g, b, lamps=False)
    figurehead(g, b)
    mast(g, b, MAIN, DECK, 138.0, 5.0, nest=119.0)
    mast(g, b, FORE, FORE_DECK, 114.0, 4.4)
    sail(g, b, "m", MAIN_FAN, MAIN)
    sail(g, b, "f", FORE_FAN, FORE)
    cloth(g, b, "flag", "flag", (0.0, 137.4, 2.6), 38.0, 24.0, 5)
    return g


def toy_turn(name, run=0.7):
    for tag, fan, sg in FANS:
        if name == f"sail_{tag}":
            return (0, sg * (14 + 36 * run), 0)
        for k in range(len(fan.angles) - 1):
            if name == f"s{tag}{k}":
                return (0, *billow(fan, k, -sg * (4 + 6 * run)))
    return (0, 0, 0)


def shrunk(ident, stem, centre, k, bounds, offset):
    g = toy()
    at = lambda p: [round(centre[i] + (p[i] - TOY_AT[i]) * k, 4) for i in range(3)]
    bones = [dict(b) for b in stem]
    for b in g.bones:
        n = {"name": b["name"], "parent": b.get("parent", "obj"), "pivot": at(b["pivot"])}
        rot = [r2(a + e) for a, e in zip(b.get("rotation", (0, 0, 0)), toy_turn(b["name"]))]
        if any(rot):
            n["rotation"] = rot
        cubes = []
        for c in b["cubes"]:
            d = dict(c, origin=at(c["origin"]), size=[round(v * k, 4) for v in c["size"]])
            if "pivot" in c:
                d["pivot"] = at(c["pivot"])
            cubes.append(d)
        if cubes:
            n["cubes"] = cubes
        bones.append(n)
    return {"format_version": "1.16.0", "minecraft:geometry": [{
        "description": {"identifier": ident, "texture_width": g.atlas.size, "texture_height": g.atlas.size,
                        "visible_bounds_width": bounds[0], "visible_bounds_height": bounds[1], "visible_bounds_offset": list(offset)},
        "bones": bones}]}


def held_geometry():
    hand = [0, FM.GRIP_Y, 0]
    stem = [{"name": "item", "pivot": [0, 24, 0], "binding": "q.item_slot_to_bone_name(c.item_slot)"},
            {"name": "base", "parent": "item", "pivot": hand}, {"name": "obj", "parent": "base", "pivot": hand}]
    return shrunk(f"geometry.truepiece.held_{ITEM}", stem, HAND, HELD_K, (3, 3), (0, 1, 0))


def drop_geometry():
    c = [0, 1.4 + KEEL * DROP_K, 0]
    stem = [{"name": "root", "pivot": [0, 0, 0]}, {"name": "base", "parent": "root", "pivot": c}, {"name": "obj", "parent": "base", "pivot": c}]
    return shrunk(f"geometry.truepiece.drop_{ITEM}", stem, c, DROP_K, (2.5, 2), (0, 0.6, 0))


def toy_texture(s):
    return s.img.resize((s.size // 4, s.size // 4), Image.BOX)


def first_hold():
    dot = lambda a, b: sum(x * y for x, y in zip(a, b))
    norm = lambda v: tuple(x / math.sqrt(dot(v, v)) for x in v)
    cross = lambda a, b: (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
    turn = lambda m: tuple(zip(*m))
    arm_rot, p = FP_REST["rightArm"]
    arm, piv = rot_matrix(*arm_rot), PIVOT["rightArm"]
    see = lambda v: (-v[0], v[1], v[2])
    aft = tuple(-v for v in norm(see(FIRST_BOW)))
    up = see(FIRST_UP)
    up = norm(tuple(u - a * dot(up, aft) for u, a in zip(up, aft)))
    world = turn((cross(up, aft), up, aft))
    back = turn(arm)
    m = tuple(tuple(sum(back[i][k] * world[k][j] for k in range(3)) for j in range(3)) for i in range(3))
    want = (-FIRST_AT[0], FP_EYE + FIRST_AT[1], FIRST_AT[2])
    shift = (-p[0], p[1], p[2])
    q = apply(back, tuple(want[i] - piv[i] - shift[i] for i in range(3)))
    r = apply(m, (HAND[0], HAND[1] - 24, HAND[2]))
    at = tuple(q[i] + piv[i] - r[i] - ITEM_AT[i] for i in range(3))
    return [round(v, 2) for v in euler_of(m)], [round(-at[0], 2), round(at[1], 2), round(at[2], 2)]


def toy_animations():
    rot, pos = first_hold()
    waving = {k: v for k, v in cloth_bones("0.7").items() if k.startswith(("flag", "ens"))}
    return {
        "animation.truepiece.ship.toy": {"loop": True, "bones": {
            "obj": {"rotation": [wave(3, 70), 0, wave(5, 50)]}, **waving}},
        "animation.truepiece.ship.toy_first": {"loop": True, "bones": {"item": {"position": pos, "rotation": rot}}}}


PLAYER = 0.9375
RIDER_FEET = 9.4
GRIP, HOLD, TURN = 6.2, 48.0, 38.0
STEER = "v.is_first_person ? 0.0 : 1.0"


def arm_to(side, spread):
    x, y, z = CAPTAIN
    shoulder = (side * 5 * PLAYER, y - RIDER_FEET + 22 * PLAYER, z)
    a = math.radians(spread)
    d = [WHEEL[0] - GRIP * math.sin(a) - shoulder[0], WHEEL[1] + GRIP * math.cos(a) - shoulder[1], WHEEL[2] - shoulder[2]]
    n = math.sqrt(sum(v * v for v in d))
    return [r2(-math.degrees(math.acos(-d[1] / n))), r2(math.degrees(math.atan2(-d[0], -d[2]))), 0]


def helm_animations():
    out = {}
    held = lambda v, extra="": [f"-this + {a}{extra if i == 0 else ''}" for i, a in enumerate(v)]
    for name, turn in (("helm", 0.0), ("helm_right", TURN), ("helm_left", -TURN)):
        sway = f" + {wave(1.2, 90)}"
        out[f"animation.truepiece.player.{name}"] = {"loop": True, "blend_weight": STEER, "bones": {
            "body": {"rotation": held((4, r2(-turn * 0.12), 0))},
            "rightArm": {"rotation": held(arm_to(-1, HOLD + turn), sway)},
            "leftArm": {"rotation": held(arm_to(1, -HOLD + turn), sway)},
            "rightLeg": {"rotation": held((-78, 15, 0))},
            "leftLeg": {"rotation": held((-78, -15, 0))}}}
    return out


def client_entity():
    return {"format_version": "1.10.0", "minecraft:client_entity": {"description": {
        "identifier": ID,
        "materials": {"default": "entity_alphatest", "glow": "entity_alphablend"},
        "textures": {"default": TEX},
        "geometry": {"default": f"geometry.truepiece.{SHIP}"},
        "animations": {"sail": "animation.truepiece.ship.sail"},
        "scripts": {"pre_animation": PRE, "animate": ["sail"]},
        "render_controllers": [RC_MAIN, RC_GLOW],
        "enable_attachables": False}}}


def controllers():
    base = {"geometry": "Geometry.default", "textures": ["Texture.default"]}
    return {"format_version": "1.10.0", "render_controllers": {
        RC_MAIN: {**base, "materials": [{"*": "Material.default"}], "part_visibility": [{"*": True}, {"lt_*": False}]},
        RC_GLOW: {**base, "materials": [{"*": "Material.glow"}], "ignore_lighting": True,
                  "part_visibility": [{"*": False}, {"lt_*": True}]}}}


def behavior():
    synced = lambda lo, hi: {"type": "float", "range": [lo, hi], "default": 0.0, "client_sync": True}
    seats = [{"min_rider_count": i, "max_rider_count": len(SEATS), "position": seat_at(s),
              "third_person_camera_radius": CAMERA, "camera_relax_distance_smoothing": 6.0} for i, s in enumerate(SEATS)]
    return {"format_version": ENTITY_FORMAT, "minecraft:entity": {
        "description": {"identifier": ID, "is_spawnable": False, "is_summonable": True,
                        "properties": {"truepiece:run": synced(0.0, 1.0), "truepiece:helm": synced(-1.0, 1.0),
                                       "truepiece:open": synced(0.0, 1.0)}},
        "components": {
            "minecraft:type_family": {"family": ["truepiece_ship", "inanimate"]},
            "minecraft:collision_box": {"width": BOX[0], "height": BOX[1]},
            "minecraft:custom_hit_test": {"hitboxes": [{"width": HIT_BOX[0], "height": HIT_BOX[1], "pivot": [0, HIT_BOX[1] / 2, 0]}]},
            "minecraft:is_collidable": {},
            "minecraft:physics": {"has_gravity": False},
            "minecraft:health": {"value": 1, "max": 1},
            "minecraft:damage_sensor": {"triggers": [{"cause": "all", "deals_damage": "no"}]},
            "minecraft:knockback_resistance": {"value": 1.0},
            "minecraft:fire_immune": {},
            "minecraft:breathable": {"breathes_air": True, "breathes_water": True, "suffocate_time": 0},
            "minecraft:persistent": {},
            "minecraft:loot": {"table": LOOT},
            "minecraft:rideable": {"seat_count": len(SEATS), "family_types": ["player"], "crouching_skip_interact": True,
                                   "pull_in_entities": False, "dismount_mode": "on_top_center",
                                   "interact_text": "action.interact.ride.boat", "seats": seats}}}}


def loot():
    return {"pools": [{"rolls": 1, "entries": [{"type": "item", "name": f"truepiece:{ITEM}", "weight": 1}]}]}


def item():
    return {"format_version": ITEM_FORMAT, "minecraft:item": {
        "description": {"identifier": f"truepiece:{ITEM}", "menu_category": {"category": "items"}},
        "components": {
            "minecraft:icon": {"textures": {"default": f"truepiece_{ITEM}"}},
            "minecraft:display_name": {"value": f"{TITLE}§r\n§7{LORE}\n§8Use on water: launch · Sneak + hit the ship: pack it up"},
            "minecraft:max_stack_size": 1,
            "minecraft:use_modifiers": {"use_duration": 0.25, "movement_modifier": 1.0},
            "minecraft:cooldown": {"category": f"truepiece_{ITEM}", "duration": 0.5},
            "minecraft:can_destroy_in_creative": False,
            "minecraft:tags": {"tags": ["truepiece:ship"]}}}}


RECIPE = ["WNW", "CBC", "PPP"]
PARTS = {"W": {"tag": "minecraft:wool"}, "N": {"item": "minecraft:copper_lantern"}, "C": {"item": "minecraft:copper_block"},
         "B": {"item": "minecraft:oak_boat"}, "P": {"tag": "minecraft:planks"}}
PART_NAMES = {"W": "Wool", "N": "Copper Lantern", "C": "Block of Copper", "B": "Oak Boat", "P": "Planks"}


def recipe():
    return {"format_version": "1.20.10", "minecraft:recipe_shaped": {
        "description": {"identifier": f"truepiece:{ITEM}"},
        "tags": ["crafting_table"],
        "pattern": RECIPE, "key": PARTS,
        "unlock": [{"item": "minecraft:oak_boat"}, {"item": "minecraft:copper_lantern"}],
        "result": {"item": f"truepiece:{ITEM}", "count": 1}}}


def attachable():
    return {"format_version": "1.10.0", "minecraft:attachable": {"description": {
        "identifier": f"truepiece:{ITEM}",
        "materials": {"default": "entity_alphatest"},
        "textures": {"default": TOY_TEX},
        "geometry": {"default": f"geometry.truepiece.held_{ITEM}"},
        "animations": {"third": "animation.truepiece.held.third", "first": "animation.truepiece.ship.toy_first",
                       "toy": "animation.truepiece.ship.toy"},
        "scripts": {"animate": [{"third": "!c.is_first_person"}, {"first": "c.is_first_person"}, "toy"]},
        "render_controllers": ["controller.render.truepiece.default"]}}}


def outline():
    ring = [*HULL, *[(f, -r) for f, r in reversed(HULL) if r]]
    out = []
    for (f, r), (g, s) in zip(ring, ring[1:] + ring[:1]):
        n = math.ceil(math.hypot(g - f, s - r) / 0.95)
        out += [[r2(f + (g - f) * k / n), r2(r + (s - r) * k / n)] for k in range(n)]
    return out


def data_js():
    ship = {"name": NAME, "title": TITLE, "item": f"truepiece:{ITEM}", "lore": LORE, "recipe": [" · ".join(PART_NAMES[c] for c in row) for row in RECIPE], "seats": len(SEATS),
            "draught": WATER / 16, "hull": outline(), "deck": [[r2(f * 0.9), r] for f in range(-3, 4) for r in (-0.47, 0.47)],
            "heads": [[r2(-z / 16), r2(-x / 16)] for x, _, z in SEATS], "bow": [3.6, 0.3], "wake": [2.2, 1.15], "stern": -3.5}
    rows = ",\n".join(f"    {json.dumps(k)}: {json.dumps(v, ensure_ascii=False)}" for k, v in ship.items())
    (BP / "scripts" / "ship_data.js").write_text(f"export const SHIPS = {{\n  {json.dumps(ID)}: {{\n{rows},\n  }},\n}};\n")


def icon():
    img = Image.new("RGBA", (128, 128), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    c = lambda cols, i: tuple(cols[i]) + (255,)

    def fan(px, py, angles, lengths, cols):
        tip = lambda a, n: (px - math.cos(math.radians(a)) * n, py - math.sin(math.radians(a)) * n)
        for k, col in enumerate(cols):
            p, q = tip(angles[k], lengths[k]), tip(angles[k + 1], lengths[k + 1])
            d.polygon([(px, py), p, q], fill=col)
            r, t = tip(angles[k], lengths[k] - 6), tip(angles[k + 1], lengths[k + 1] - 6)
            d.polygon([p, q, t, r], fill=c(SA.TEAL, 3))
        for a, n in zip(angles, lengths):
            d.line([(px, py), tip(a, n)], fill=c(SA.WOOD_D, 1), width=3)
    d.line([(50, 92), (50, 8)], fill=c(SA.WOOD_D, 3), width=6)
    d.line([(84, 92), (84, 28)], fill=c(SA.WOOD_D, 3), width=5)
    fan(82, 72, [6, 34, 62, 90], [28, 36, 40, 38], [c(SA.CREAM, 2), c(SA.SAFFRON, 2), c(SA.CREAM, 2)])
    fan(48, 74, [4, 32, 62, 92], [38, 48, 52, 50], [c(SA.SAFFRON, 2), c(SA.CREAM, 2), c(SA.SAFFRON, 2)])
    d.polygon([(52, 6), (78, 10), (74, 16), (78, 23), (52, 20)], fill=c(SA.BLACK, 1))
    d.ellipse((58, 9, 67, 18), fill=SA.BONE + (255,))
    d.polygon([(10, 72), (28, 76), (30, 86), (60, 90), (92, 86), (106, 78), (104, 92), (92, 106), (80, 112), (32, 112), (18, 104)], fill=c(SA.TEAL, 2))
    d.polygon([(18, 100), (100, 98), (92, 106), (80, 112), (32, 112), (20, 106)], fill=c(SA.TEAL, 1))
    d.line([(10, 73), (28, 77), (30, 87), (60, 91), (92, 87), (106, 79)], fill=c(SA.COPPER, 4), width=6, joint="curve")
    d.line([(16, 97), (60, 101), (100, 96)], fill=c(SA.COPPER, 3), width=4, joint="curve")
    for x in (40, 56, 72):
        d.ellipse((x - 3, 103, x + 3, 109), fill=c(SA.IRON, 0))
    d.ellipse((92, 82, 114, 102), fill=c(SA.HIDE, 2))
    d.ellipse((94, 92, 112, 103), fill=c(SA.HIDE, 4))
    d.ellipse((103, 87, 108, 92), fill=(18, 22, 30, 255))
    d.line([(109, 88), (126, 68)], fill=c(SA.IVORY, 2), width=6)
    d.line([(114, 82), (117, 85)], fill=c(SA.COPPER, 3), width=4)
    d.line([(119, 76), (122, 79)], fill=c(SA.COPPER, 3), width=4)
    d.ellipse((8, 58, 20, 70), fill=(255, 210, 96, 255))
    d.line([(14, 70), (14, 76)], fill=c(SA.COPPER, 2), width=4)
    return img


def main():
    g, s = ship()
    models = RP / "models" / "entity"
    wjson(models / f"{SHIP}.geo.json", g.json(), compact=True)
    wjson(models / f"held_{ITEM}.geo.json", held_geometry(), compact=True)
    wjson(models / f"drop_{ITEM}.geo.json", drop_geometry(), compact=True)
    save(s.img, RP / f"{TEX}.png")
    save(toy_texture(s), RP / f"{TOY_TEX}.png")
    wjson(RP / "animations" / "truepiece_ship.animation.json", {"format_version": "1.10.0", "animations": {
        "animation.truepiece.ship.sail": animation(g), **toy_animations(), **helm_animations()}})
    wjson(RP / "render_controllers" / "truepiece_ship.render_controllers.json", controllers())
    wjson(RP / "entity" / f"{SHIP}.entity.json", client_entity())
    wjson(RP / "attachables" / f"{ITEM}.json", attachable())
    wjson(BP / "entities" / f"{SHIP}.json", behavior())
    wjson(BP / "items" / f"{ITEM}.json", item())
    wjson(BP / "recipes" / f"{ITEM}.json", recipe())
    wjson(BP / LOOT, loot())
    data_js()
    cubes, faces, bones = count(g)
    print(f"ship written: {cubes} cubes, {faces} faces, {bones} bones")


if __name__ == "__main__":
    main()
