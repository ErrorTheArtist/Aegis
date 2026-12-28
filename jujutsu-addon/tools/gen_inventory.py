import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import paint as P
import path_art as B
import record_art as A

ROOT = Path(__file__).resolve().parent.parent / "resource_pack"
UI = ROOT / "ui"
TEX = "textures/ui/jujutsu/inventory"
OUT = ROOT / TEX
S = 4
LACQUER = [(0, (6, 3, 7)), (0.40, (24, 12, 18)), (0.56, (52, 26, 32)), (0.74, (120, 66, 62)), (0.90, (214, 160, 138)), (1, (255, 238, 220))]
FACES = {"paper": A.PAPER, "dark": (44, 27, 35), "lit": (74, 40, 46), "bright": (250, 242, 220)}


def grain(w, h, seed):
    base = A.noise(w, h, seed, 7, 5)
    fine = A.noise(w, h, seed + 1, 70, 3)
    rng = np.random.default_rng(seed + 5)
    hair = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(hair)
    for _ in range(round(w * h / 3400)):
        x, y, a, long = rng.uniform(0, w), rng.uniform(0, h), rng.uniform(0, 6.3), rng.uniform(10, 40)
        pts = []
        for i in range(8):
            pts.append((x, y))
            x += math.cos(a) * long / 8
            y += math.sin(a) * long / 8
            a += rng.uniform(-0.35, 0.35)
        d.line(pts, fill=int(rng.uniform(70, 190)), width=1)
    hair = A.mask(hair.filter(ImageFilter.GaussianBlur(0.6)))
    return 0.945 + 0.085 * base + 0.03 * (fine - 0.5) + 0.05 * hair - 0.045 * np.roll(hair, (1, 1), (0, 1))


def inset(w, h, shut, r):
    far = 60
    l, t, rr, b = (0 if s else far for s in shut)
    x, y = A.grid(w, h)
    x, y = x / S, y / S
    gw, gh = w / S + l + rr, h / S + t + b
    qx, qy = np.abs(x + l - gw / 2) - gw / 2 + r, np.abs(y + t - gh / 2) - gh / 2 + r
    return -(np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - r)


def plate(gw, gh, face, shut=(1, 1, 1, 1), r=3.0, seed=3, gold=1.0, wash=True):
    w, h = round(gw * S), round(gh * S)
    e = inset(w, h, shut, r)
    n = A.noise(w, h, seed + 20, 30, 3)
    x, y = A.grid(w, h)
    paper = face in ("paper", "bright")
    rgb = np.array(FACES[face], float) * (grain(w, h, seed) if paper else 0.92 + 0.18 * A.noise(w, h, seed, 9, 4))[..., None]
    if not paper:
        rgb = rgb * (1.18 - 0.36 * y / h)[..., None]
    shade = np.exp(-np.clip(e - 4.2, 0, None) / 1.5)
    rgb = rgb * (1 - (np.array((0.36, 0.46, 0.58)) if paper else np.array((0.5, 0.5, 0.45))) * shade[..., None])
    rim = B.dome(e - 2.1, 1.75)
    lac = A.relief(rim * S * 0.8, LACQUER, 1.0, 0.50, n)
    rgb = np.where((e < 3.5)[..., None], lac, rgb)
    line = np.sqrt(np.clip(1 - ((e - 3.75) / 0.55) ** 2, 0, None))
    met = A.relief(line * 0.55 * S, A.GOLD, 1.0, 0.52, n)
    k = np.clip(line * 1.6, 0, 1)[..., None] * gold
    rgb = rgb * (1 - k) + met * k
    rgb = rgb * np.clip((e - 0.15) / 0.55, 0.10, 1)[..., None]
    return P.rgba(rgb, np.clip(e * S + 0.5, 0, 1))


def sidecar(name, base, nine):
    (OUT / f"{name}.json").write_text(json.dumps({"nineslice_size": nine, "base_size": base}, indent=2) + "\n")


def save(name, img, base=None, nine=None):
    img.save(OUT / f"{name}.png", optimize=True)
    if nine is not None:
        sidecar(name, base or [img.width // S, img.height // S], nine)


def slot(tone, rim=(150, 106, 50), edge=(40, 25, 28), glow=None, n=18):
    w = n * S
    e = inset(w, w, (1, 1, 1, 1), 1.3)
    x, y = P.grid(w)
    r = np.hypot(x, y)
    g = A.noise(w, w, 31, 12, 4)
    rgb = np.array(tone, float) * (1.20 - 0.46 * r + 0.16 * (g - 0.5))[..., None]
    dim = np.clip(np.exp(-np.clip(np.minimum(x + 1, y + 1) * n / 2 - 1.3, 0, None) / 1.3), 0, 1)
    rgb = rgb * (1 - 0.42 * dim)[..., None]
    if glow:
        k = np.exp(-np.clip(e - 1.2, 0, None) / 1.7) * 0.85
        rgb = rgb + (np.array(glow, float) - rgb) * k[..., None]
    line = np.exp(-((e - 1.15) / 0.30) ** 2)
    rgb = rgb + (np.array(rim, float) * (1.25 - 0.45 * (x + y + 2) / 4)[..., None] - rgb) * (line * 0.9)[..., None]
    rgb = np.where((e < 0.85)[..., None], np.array(edge, float) * (0.8 + 0.5 * g)[..., None], rgb)
    return P.rgba(rgb, np.clip(e * S + 0.5, 0, 1))


def button(tone, rim, down=False, gw=23, gh=16):
    w, h = gw * S, gh * S
    e = inset(w, h, (1, 1, 1, 1), 2.2)
    y = (np.arange(h) + 0.5)[:, None] / h
    g = A.noise(w, h, 9, 12, 4)
    rgb = np.array(tone, float) * ((0.86 + 0.30 * y if down else 1.16 - 0.34 * y) + 0.10 * (g - 0.5))[..., None]
    line = np.exp(-((e - 1.35) / 0.34) ** 2)
    rgb = rgb + (np.array(rim, float) - rgb) * (line * 0.9)[..., None]
    rgb = rgb * np.clip((e - 0.1) / 0.9, 0.12, 1)[..., None]
    return P.rgba(rgb, np.clip(e * S + 0.5, 0, 1))


def tile(w, h, k=6):
    x, y = A.grid(w, h)
    return x / S, y / S


def fold():
    gw, gh = 12, 160
    w, h = gw * S, gh * S
    x, y = A.grid(w, h)
    u, v = x / S - gw / 2, y / S
    n = A.noise(w, h, 5, 40, 4)
    rgb = A.relief(B.dome(u, 6.4) * S * 0.9, LACQUER, 1.0, 0.42, n)
    for at in np.arange(12, gh - 4, 17):
        d = np.abs(v - at - 0.35 * np.sin(u * 0.9))
        line = np.sqrt(np.clip(1 - (d / 0.85) ** 2, 0, None))
        met = A.relief(line * 0.85 * S + 0.25 * np.sin((u + v) * 5.4), A.GOLD, 1.0, 0.50, n)
        k = np.clip(line * 1.8, 0, 1)[..., None]
        rgb = rgb * (1 - 0.45 * np.exp(-((v - at - 1.1) / 0.9) ** 2)[..., None] * (1 - k)) * (1 - k) + met * k
    return P.rgba(rgb, np.ones((h, w)))


def scene(gw=54, gh=72):
    w, h = gw * S, gh * S
    x, y = A.grid(w, h)
    u, v = x / w * 2 - 1, y / h
    sky = P.ramp(np.clip(v * 0.95 + 0.06 * (A.noise(w, h, 4, 5, 5) - 0.5) * 3, 0, 1), [(0, (8, 8, 26)), (0.35, (22, 24, 62)), (0.62, (62, 48, 104)), (0.80, (126, 74, 112)), (1, (52, 30, 52))])
    rng = np.random.default_rng(12)
    stars = np.zeros((h, w))
    for _ in range(70):
        sx, sy, r = rng.uniform(0, w), rng.uniform(0, h * 0.55), rng.uniform(0.5, 1.4)
        stars = np.maximum(stars, np.exp(-np.hypot(x - sx, y - sy) / r) * rng.uniform(0.3, 1))
    rgb = sky + (255 - sky) * (stars * 0.8)[..., None]
    mr = np.hypot(x - w * 0.5, y - h * 0.34) / S
    halo = np.exp(-np.clip(mr - 17, 0, None) / 6.5)
    rgb = rgb + (np.array((214, 206, 246), float) - rgb) * (halo * 0.34)[..., None]
    moon = np.clip((17 - mr) * S / 1.5, 0, 1)
    face = np.array((236, 230, 246), float) * (0.84 + 0.20 * A.noise(w, h, 17, 7, 5))[..., None]
    rgb = rgb + (face - rgb) * (moon * 0.92)[..., None]
    ring = A.wheel_height((x - w * 0.5) / (24 * S), (y - h * 0.34) / (24 * S), 0.2)
    gold = A.relief(ring * 24 * S, A.GOLD, 1.0, 0.46)
    rgb = rgb + (gold - rgb) * ((ring > 0.004) * 0.60)[..., None]
    for k, (top, tone) in enumerate(((0.66, (58, 48, 92)), (0.74, (36, 28, 62)))):
        a = np.clip(A.hills(w, h, 5 + k, top) * 1.6, 0, 1)
        rgb = rgb + (np.array(tone, float) - rgb) * a[..., None]
    gate = B.shape(w, h, lambda d, k: B.torii(d, k, w * 0.5, h * 0.93, w * 0.62), 3)
    rgb = rgb + (np.array((132, 26, 30), float) * (0.7 + 0.5 * (1 - v))[..., None] - rgb) * (gate * 0.96)[..., None]
    trees = B.shape(w, h, lambda d, k: [B.cedar(d, k, w * cx, h * 1.0, h * s, np.random.default_rng(int(cx * 99) + 7)) for cx, s in ((0.03, 0.44), (0.14, 0.30), (0.98, 0.47), (0.87, 0.31))], 3)
    rgb = rgb + (np.array((12, 9, 24), float) - rgb) * trees[..., None]
    mist = np.clip((A.noise(w, h, 40, 4, 5, 2.4) - 0.40) * 2.6, 0, 1) * P.step(0.62, 0.92, v)
    rgb = rgb + (np.array((168, 150, 206), float) - rgb) * (mist * 0.55)[..., None]
    ground = P.step(0.915, 0.945, v)
    rgb = rgb + (np.array((26, 18, 34), float) - rgb) * (ground * 0.8)[..., None]
    rgb = rgb * (1 - 0.42 * np.clip(np.abs(u) - 0.55, 0, 1) / 0.45 * 0.9)[..., None]
    e = inset(w, h, (1, 1, 1, 1), 1.4)
    rgb = rgb * np.clip(0.45 + (e - 1.6) / 3.4, 0.45, 1)[..., None]
    line = np.sqrt(np.clip(1 - ((e - 1.05) / 0.62) ** 2, 0, None))
    met = A.relief(line * 0.62 * S, A.GOLD, 1.0, 0.52, A.noise(w, h, 3, 30, 3))
    k = np.clip(line * 1.7, 0, 1)[..., None]
    rgb = rgb * (1 - k) + met * k
    rgb = np.where((e < 0.5)[..., None], np.array((18, 9, 12), float), rgb)
    return P.rgba(rgb, np.clip(e * S + 0.5, 0, 1))


def sign():
    gw, gh = 74, 20
    img = B.board(gw, gh, 4.0, A.GOLD, (36, 16, 24))
    w, h = img.size
    k = A.brushed(A.glyphs("\u546a\u8853", A.BOKU, 11 * S, w, h, 17.5 * S, h * 0.475), 4, 0.16)
    e = A.glyphs("True Jujutsu", A.ANTIQUE, 6.1 * S, w, h, 48 * S, h * 0.475)
    for a, c in ((k, (255, 206, 112)), (e, (250, 236, 206))):
        B.put(img, (255, 132, 40), P.blur(a, 1.1 * S) * 0.40)
        B.put(img, c, a)
    return img


def cord():
    gw, gh = 9, 52
    w, h = gw * S, gh * S
    x, y = A.grid(w, h)
    u, v = x / S - gw / 2, y / S
    img = B.blank(w, h)
    n = A.noise(w, h, 8, 40, 3)
    red = [(0, (28, 2, 6)), (0.35, (104, 12, 18)), (0.58, (188, 34, 28)), (0.80, (246, 120, 84)), (1, (255, 226, 196))]
    rope = np.maximum(np.abs(u) - 0.8, v - 18)
    h1 = B.dome(u, 0.95) + 0.22 * np.sin(v * 3.4 + u * 2.2)
    B.put(img, A.relief(h1 * S, red, 1.0, 0.50, n), B.cover(rope, 0.3))
    knot = np.hypot(u / 2.7, (v - 18.6) / 2.5)
    B.put(img, A.relief(np.sqrt(np.clip(1 - knot ** 2, 0, None)) * 2.4 * S + 0.5 * np.sin((u - v) * 3.1), red, 1.0, 0.50, n), B.cover((knot - 1) * 2.5, 0.3))
    ring = np.maximum(np.abs(u) - 2.6, np.abs(v - 23.2) - 1.3)
    B.put(img, A.relief(B.dome(u, 3.0) * S + B.dome(v - 23.2, 1.6) * S * 0.5, A.GOLD, 1.0, 0.48, n), B.cover(ring, 0.3))
    wide = 2.5 + 0.055 * (v - 24)
    end = 49 + 1.6 * np.sin(u * 5.2) + 1.0 * np.sin(u * 11.7 + 1)
    silk = np.maximum(np.abs(u) - wide, np.maximum(24.3 - v, v - end))
    thread = B.dome(u, 3.9) + 0.30 * np.sin(u * 9.5 + 0.10 * v) + 0.12 * np.sin(u * 23)
    B.put(img, A.relief(thread * S, red, 0.9, 0.46, n) * (1.08 - 0.35 * P.step(24, 50, v))[..., None], B.cover(silk, 0.3))
    return A.shadow(img, 0.8 * S, 0.5, (0, S // 2))


def arrow(gw, gh, down=False):
    long, wide = (gh, gw) if down else (gw, gh)
    w, h = long * S, wide * S
    a = np.zeros((h, w))
    line = A.stroke(w, max(8, round(h * 0.52)), 12, 0.42, 0.55)
    top = (h - line.shape[0]) // 2
    a[top:top + line.shape[0]] = line
    pic, d = Image.new("L", (w * 2, h * 2), 0), None
    d = ImageDraw.Draw(pic)
    d.polygon([(w * 2 * p, h * 2 * q) for p, q in ((0.56, 0.06), (0.985, 0.50), (0.56, 0.95), (0.66, 0.50))], fill=255)
    head = A.brushed(A.mask(pic.resize((w, h), Image.BOX).filter(ImageFilter.GaussianBlur(0.8))), 5, 0.22)
    a = np.maximum(a * (np.arange(w)[None, :] < w * 0.80), head)
    img = P.rgba(A.SUMI, np.clip(a, 0, 1) * 0.92)
    return img.transpose(Image.ROTATE_270) if down else img


def toggle(on, lit):
    w, h = 27 * S, 15 * S
    img = B.blank(w, h)
    x, y = A.grid(w, h)
    x, y = x / S, y / S
    n = A.noise(w, h, 6, 20, 3)
    d = B.slab(x - 13.5, y - 7.5, 12.6, 5.2, 5.2)
    tone = (132, 28, 26) if on else (58, 40, 46)
    rgb = np.array(tone, float) * (0.70 + 0.05 * y)[..., None]
    line = np.exp(-((d + 0.8) / 0.32) ** 2)
    rgb = rgb + (np.array((214, 164, 78), float) - rgb) * (line * 0.9)[..., None]
    B.put(img, rgb, B.cover(d, 0.3))
    cx = 19.6 if on else 7.4
    r = np.hypot(x - cx, y - 7.5)
    B.drop(img, B.cover(r - 6.4, 0.3), 0.8 * S, 0.6, (0, S * 0.3))
    B.put(img, A.relief(np.sqrt(np.clip(1 - (r / 6.7) ** 2, 0, None)) * 3 * S, A.GOLD, 0.8, 0.50 + (0.10 if lit else 0), n), B.cover(r - 6.5, 0.3))
    mark = np.maximum(np.abs(x - cx), np.abs(y - 7.5))
    B.put(img, (64, 34, 14), B.cover(mark - 3.6, 0.3))
    for i in range(3):
        for j in range(3):
            q = np.maximum(np.abs(x - cx - (i - 1) * 2.2), np.abs(y - 7.5 - (j - 1) * 2.2))
            B.put(img, (244, 206, 132), B.cover(q - 0.78, 0.3))
    return img


def paint():
    OUT.mkdir(parents=True, exist_ok=True)
    save("paper", plate(176, 166, "paper", seed=3), nine=14)
    save("overlap", plate(176, 40, "paper", seed=8), nine=14)
    save("fold", fold(), nine=[0, 4, 0, 4])
    save("scene", scene())
    save("sign", sign())
    save("cord", cord())
    save("bar", plate(60, 34, "dark", seed=12), nine=9)
    for side, (gw, gh), shut in (("top", (25, 27), (1, 1, 1, 0)), ("left", (35, 29), (1, 1, 0, 1)), ("right", (35, 29), (0, 1, 1, 1))):
        for state, face in (("off", "dark"), ("off_hover", "lit"), ("on", "paper"), ("on_hover", "bright")):
            save(f"tab_{side}_{state}", plate(gw, gh, face, shut, 3.0, 14, 1.0 if state != "off" else 0.75))
    tones = {"slot": ((98, 85, 92),), "slot_good": ((116, 104, 92), (222, 170, 80)), "slot_open": ((124, 92, 56), (238, 190, 96)), "slot_in": ((84, 66, 58),),
             "slot_bad": ((150, 46, 42), (232, 120, 84)), "slot_on": ((66, 84, 150), (150, 206, 255), (30, 40, 86), (120, 186, 255))}
    for name, args in tones.items():
        save(name, slot(*args), nine=3)
    save("pane", P.rgba(np.array((70, 52, 50), float) * (0.9 + 0.2 * A.noise(128, 128, 51, 8, 4))[..., None], np.full((128, 128), 0.42)), [32, 32], 1)
    for name, tone, rim, down in (("button", (96, 54, 58), (196, 146, 70), False), ("button_lit", (136, 70, 66), (250, 206, 120), False), ("button_on", (186, 40, 32), (255, 214, 130), True), ("button_on_lit", (214, 62, 44), (255, 236, 180), True)):
        save(name, button(tone, rim, down), nine=4)
    save("rail", plate_strip((44, 27, 35), (150, 106, 50)), nine=[1, 2, 1, 2])
    save("thumb", plate_strip((214, 164, 78), (255, 226, 150)), nine=[1, 2, 1, 2])
    save("arrow", arrow(16, 13))
    save("arrow_down", arrow(20, 30, True))
    for on in (0, 1):
        for lit in (0, 1):
            save(f"craft_{'on' if on else 'off'}{'_lit' if lit else ''}", toggle(on, lit))
    c = A.corner(13 * S, 3)
    for i, name in enumerate(("tl", "tr", "br", "bl")):
        save(f"corner_{name}", A.shadow(c.rotate(-90 * i), 0.5 * S, 0.5))


def plate_strip(tone, rim):
    w, h = 4 * S, 16 * S
    e = inset(w, h, (1, 1, 1, 1), 1.0)
    rgb = np.repeat(np.repeat(np.array(tone, float)[None, None], h, 0), w, 1)
    rgb = rgb + (np.array(rim, float) - rgb) * (np.exp(-((e - 0.7) / 0.3) ** 2) * 0.8)[..., None]
    return P.rgba(rgb, np.clip(e * S + 0.5, 0, 1))


def T(name):
    return f"{TEX}/{name}"


def pic(name, **more):
    return {"type": "image", "texture": T(name), "bilinear": True, **more}


def cells(tones, scope, override=None):
    out = []
    for i, name in tones.items():
        out.append({f"cell_{i}": pic(name, size="$cell_image_size", **{"$cell_image_size|default": ["100%", "100%"]}, bindings=[{
            "binding_type": "view", "source_control_name": "$background_image_control_name", "resolve_sibling_scope": True,
            "source_property_name": f"(#container_item_background = {i})", "target_property_name": "#visible"}])})
    bind = {"binding_name": "#container_item_background", "binding_type": "collection", "binding_collection_name": "$item_collection_name", "binding_condition": scope}
    return {"type": "panel", "controls": out, "bindings": [bind]}


def tab(side):
    looks = {"off": "(not $is_checked_state and not $is_hover_state)", "off_hover": "(not $is_checked_state and $is_hover_state)", "on": "($is_checked_state and not $is_hover_state)",
             "on_hover": "($is_checked_state and $is_hover_state)"}
    return pic(f"tab_{side}_off", texture="$tab_skin", variables=[{"requires": need, "$tab_skin": T(f"tab_{side}_{k}")} for k, need in looks.items()], **{"$tab_skin|default": T(f"tab_{side}_off")})


def corners(at, n=13):
    out = []
    for name, spot, (sx, sy) in (("tl", "top_left", (1, 1)), ("tr", "top_right", (-1, 1)), ("bl", "bottom_left", (1, -1)), ("br", "bottom_right", (-1, -1))):
        out.append({f"corner_{name}": pic(f"corner_{name}", size=[n, n], anchor_from=spot, anchor_to=spot, offset=[at * sx, at * sy], layer=1)})
    return out


def library():
    ns = {"namespace": "jujutsu_inventory"}
    ns["paper"] = pic("paper", controls=corners(-1))
    ns["paper_left"] = pic("paper", controls=[*corners(-1), {"fold": pic("fold", size=[12, "100% - 6px"], anchor_from="right_middle", anchor_to="left_middle", offset=[-4, 0], layer=2)}])
    ns["paper_main"] = pic("paper", controls=[*corners(-1), {"sign": pic("sign", size=[74, 20], anchor_from="top_left", anchor_to="bottom_left", offset=[1, 3], layer=2)},
                                              {"cord": pic("cord", size=[9, 52], anchor_from="top_right", anchor_to="top_left", offset=[1, 6], layer=1)}])
    ns["paper_strip"] = pic("paper")
    plain = {0: "slot", 1: "slot_good", 2: "slot_in", 3: "slot_bad", 4: "slot_on", 7: "slot_in"}
    ns["cells"] = cells(plain, "visible")
    ns["cells_always"] = cells(plain, "always")
    ns["recipes"] = cells({0: "slot", 1: "slot_good", 2: "slot_open", 3: "slot_in", 4: "slot_on", 5: "slot_bad"}, "visible")
    ns["recipes"]["size"] = "$cell_image_size"
    ns["recipes"]["$cell_image_size|default"] = ["default", "default"]
    ns["worn"] = pic("slot")
    for side in ("top", "left", "right"):
        ns[f"tab_{side}"] = tab(side)
    ns["pane"] = pic("pane", layer=2)
    ns["thumb"] = pic("thumb")
    ns["rail"] = pic("rail", layer=1, anchor_from="top_left", anchor_to="top_left")
    ns["track"] = {"type": "panel", "layer": 1, "anchor_from": "top_right", "anchor_to": "top_right", "controls": [{"rails@jujutsu_inventory.rail": {"allow_clipping": False}}]}
    ns["view_toggle@common.layout_template_toggle"] = {"$default_texture": T("button"), "$hover_texture": T("button_on"), "$pressed_texture": T("button_lit"), "$pressed_no_hover_texture": T("button_on_lit"),
                                                      "$default_border_visible": False, "$hover_border_visible": False}
    return ns


CELLS, ALWAYS, WORN = "jujutsu_inventory.cells", "jujutsu_inventory.cells_always", "jujutsu_inventory.worn"


def classic():
    ns = {"namespace": "crafting"}
    ns["crafting_input_grid_item"] = {"$background_images": ALWAYS}
    ns["output_grid_3x3/work_bench_output"] = {"$background_images": ALWAYS}
    ns["output_grid_2x2/work_bench_output"] = {"$background_images": ALWAYS}
    ns["grid_item_for_recipe_book"] = {"$background_images": "jujutsu_inventory.recipes"}
    ns["player_inventory/common_panel"] = {"$dialog_background": "jujutsu_inventory.paper_main"}
    ns["player_inventory/inventory_panel_bottom_half"] = {"$background_images": CELLS}
    ns["player_inventory/hotbar_grid"] = {"$background_images": CELLS}
    ns["recipe_book/bg"] = {"$dialog_background": "jujutsu_inventory.paper_left"}
    ns["creative_hotbar_panel/creative_hotbar_background"] = {"texture": T("overlap"), "bilinear": True}
    ns["creative_hotbar_panel/creative_hotbar_background/hotbar_grid"] = {"$background_images": WORN}
    ns["player_armor_panel/player_preview_border"] = {"texture": T("scene"), "bilinear": True}
    ns["player_armor_panel/player_bg"] = {"texture": T("scene"), "bilinear": True, "size": [54, 72], "offset": [25, 7]}
    for part in ("head", "chest", "legs", "feet"):
        ns[f"player_armor_panel/armor_grid/{part}_grid_item"] = {"$background_images": WORN}
    ns["player_armor_panel/offhand_grid/offhand_grid_item"] = {"$background_images": WORN}
    ns["toolbar_panel/toolbar_background"] = {"texture": T("bar"), "bilinear": True}
    for name in ("creative", "recipe_book", "survival"):
        ns[f"{name}_layout_toggle"] = {"$template_toggle": "jujutsu_inventory.view_toggle"}
    ns["top_tab"] = {"$tab_image": "jujutsu_inventory.tab_top"}
    ns["crafting_arrow"] = {"texture": T("arrow"), "bilinear": True}
    ns["crafting_arrow_large"] = {"texture": T("arrow"), "bilinear": True}
    ns["scroll_panel"] = {"$scroll_background_image_control": "jujutsu_inventory.pane", "$scroll_track_image_control": "jujutsu_inventory.track", "$scroll_box_mouse_image_control": "jujutsu_inventory.thumb"}
    ns["filter_toggle"] = {"$default_texture": T("craft_off"), "$hover_texture": T("craft_on"), "$pressed_texture": T("craft_off_lit"), "$pressed_no_hover_texture": T("craft_on_lit"),
                           "$unchecked_locked_texture": T("craft_off"), "$checked_locked_texture": T("craft_on")}
    return ns


def touch():
    ns = {"namespace": "crafting_pocket"}
    ns["grid_item_for_inventory"] = {"$background_images": CELLS}
    ns["hotbar_grid_item"] = {"$background_images": CELLS}
    ns["crafting_input_grid_item"] = {"$background_images": ALWAYS}
    ns["output_grid/work_bench_output"] = {"$background_images": ALWAYS}
    ns["hotbar_panel/bg"] = {"$dialog_background": "jujutsu_inventory.paper_strip"}
    ns["left_panel/left_background"] = {"$dialog_background": "jujutsu_inventory.paper"}
    ns["right_panel/right_background"] = {"$dialog_background": "jujutsu_inventory.paper"}
    ns["both_panels/offset_panel/center_bg"] = {"texture": T("fold"), "bilinear": True}
    ns["left_tab"] = {"$tab_image": "jujutsu_inventory.tab_left"}
    ns["right_tab"] = {"$tab_image": "jujutsu_inventory.tab_right"}
    ns["right_tab_navigation_panel_pocket/content/close"] = {"texture": T("tab_right_off"), "bilinear": True}
    ns["crafting_arrow_down"] = {"texture": T("arrow_down"), "bilinear": True}
    worn = "pocket_armor_tab_content/equipment_and_renderer"
    for part in ("head", "chest", "legs", "feet"):
        ns[f"{worn}/equipment/armor_grid/{part}_grid_item"] = {"$background_images": WORN}
    ns[f"{worn}/equipment/offhand_grid/offhand_grid_item"] = {"$background_images": WORN}
    doll = f"{worn}/armor_panel/armor_and_player/player_preview_border"
    ns[doll] = {"texture": T("scene"), "bilinear": True}
    ns[f"{doll}/player_bg"] = {"texture": T("scene"), "bilinear": True, "size": ["100%", "100%"]}
    return ns


def dump(name, ns):
    (UI / f"{name}.json").write_text(json.dumps(ns, indent=2) + "\n")


def screens():
    dump("jujutsu_inventory", library())
    dump("inventory_screen", classic())
    dump("inventory_screen_pocket", touch())


def main():
    if "--screens" not in sys.argv:
        paint()
    screens()


if __name__ == "__main__":
    main()
