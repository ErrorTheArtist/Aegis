import json
import math

import numpy as np
from PIL import Image, ImageChops, ImageFilter

import book_plan as P
import fruit_model as FM
import gen_items as GI
import hud_art as HA
import skill_paint as K
import skill_shots as SH
import skill_stage as S

PV, RP = S.PV, S.RP
FORMS = {k: v for k, v in SH.HEADS.items()}
FRUITS = {fid.removeprefix("fruit_"): fid for fid in GI.FRUITS}
SWORDS = list(PV.GB.SWORDS)
FRUIT_THEME = {"seiryu": "azure", "hito": "rose", "nika": "sun", "daibutsu": "gold", "pika": "light", "gura": "quake"}
SAMPLE = ("seiryu_thunder", "gura_punch", "pika_beam")
SWORD_THEME = {"wado_ichimonji": "blade", "gryphon": "haki"}


def moved(faces, at=(0, 0, 0), yaw=0.0, k=1.0):
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))

    def f(p):
        return (p[0] * c + p[2] * s, p[1], -p[0] * s + p[2] * c)

    def g(p):
        x, y, z = f(p)
        return (x * k + at[0], y * k + at[1], z * k + at[2])
    return [([g(p) for p in pts], f(n), uv, tex) for pts, n, uv, tex in faces]


def crew(gear=None, pose=(), at=(0, 0, 0), yaw=0.0, **kw):
    return moved(S.cast(gear, list(pose), SH.CREW, **kw), at, yaw)


def boss(name, at=(0, 0, 0), yaw=0.0, **st):
    if name == "kizaru":
        full = PV.CP.load_geo(PV.KZ_GEO, PV.KZ_TEX)
        anims, env = PV.kizaru_layers(st)
        lit = st.get("mode", 0) == 1
        solid = PV.kizaru_parts(full, lambda n: not n.startswith("lt_"))
        glow = PV.kizaru_parts(full, lambda n: (n.startswith("lt_aura") and lit) or (n.startswith("lt_blade") and st.get("blade", 0)))
        xf = PV.bound_xforms(solid, anims, 0.0, env=env)
        return moved(PV.zfaces(solid, xf, PV.place()), at, yaw), moved(PV.zfaces(glow, xf, PV.place()), at, yaw)
    import gen_kaido as GKD
    full = PV.CP.load_geo(RP / "models/entity/kaido.geo.json", RP / PV.KD_FORMS[0][1])
    m = PV.CP.Model(full.bones, full.tex, scale=GKD.SIZE["human"])
    lib = PV.kaido_lib()
    cast, swing = float(st.get("cast", 0)), 1.0 if st.get("attack") else 0.0
    env = {"_v_cast": cast, "_v_move": 0.0, "_v_at": st.get("attack", 0.0), "_v_swing": swing, "_v_hold": (1 - cast) * (1 - swing), "_v_jaw": 0.0, "_v_rest": 1.0,
           "_v_alert": float(st.get("alert", 0)), "_v_form": 0.0, "_v_gliding_speed_value": 1.0, "_v_tcos0": 0.0, "_lt": 1.3, "_q_modified_distance_moved": 0.0,
           "_q_modified_move_speed": 0.0, "_tx": 0.0, "_ty": 0.0}
    anims = []
    for entry in GKD.STATES["human"]:
        short, w = (entry, None) if isinstance(entry, str) else next(iter(entry.items()))
        a = lib[GKD.ANIMS[short]]
        anims.append((dict(a, blend_weight=a.get("blend_weight", "1"), also=w) if w else a, 0.0))
    if "pose" in st:
        anims.append((lib[f"animation.truepiece.player.{st['pose'][0]}"], st["pose"][1]))
    for name, t in st.get("play", ()):
        anims.append((lib[f"animation.truepiece.{name}"], t))
    return moved(PV.zfaces(m, PV.bound_xforms(m, anims, 0.0, env=env), PV.place()), at, yaw), []


def stage(size, theme, cam, actors=(), fx=(), glow=(), scene="sky", seed=5, fov=44, ss=2, ink=2, **kw):
    fx = [S.emit(*e[:1], e[1] if isinstance(e[1], str) else theme, *e[2:]) for e in fx]
    return S.shoot(size, cam, theme, actors, fx, seed, scene, ss, fov, (), glow, ink=ink, **kw)


def spark(preset, theme, at, k, direction=None, long=6, t=0.2):
    return (preset, theme, at, k, direction, long, t)


def pasted(back, pic, at, wide, glow=None, shade=0.55):
    img = back.convert("RGBA")
    pic = pic.convert("RGBA")
    pic = pic.crop(pic.getbbox())
    pic = pic.resize((int(wide), max(1, int(pic.height * wide / pic.width))), Image.Resampling.LANCZOS)
    x, y = int(at[0] - pic.width / 2), int(at[1] - pic.height / 2)
    full = Image.new("RGBA", img.size, (0, 0, 0, 0))
    full.paste(pic, (x, y), pic)
    a = full.getchannel("A")
    if glow:
        img.alpha_composite(K.tint(glow, a.filter(ImageFilter.GaussianBlur(wide * 0.09)).point(lambda v: min(255, int(v * 1.1)))))
    if shade:
        img.alpha_composite(K.tint((6, 4, 8), ImageChops.offset(a, int(wide * 0.03), int(wide * 0.05)).filter(ImageFilter.GaussianBlur(wide * 0.03)).point(lambda v: int(v * shade))))
    img.alpha_composite(full)
    return img


def backdrop(size, theme, seed=5, scene="air", cam=((0, 1.6, -5), (0, 1.6, 0)), focus=(0.5, 0.48)):
    return S.shoot(size, cam, theme, (), (), seed, scene, 2, 50, focus=focus)


def bright(theme, k=1.0):
    return tuple(int(min(1, c * k + 0.12) * 255) for c in S.GV.THEMES[theme]["c"])


def fruit(name, size):
    w, h = size
    theme = FRUIT_THEME.get(name, "rose")
    return pasted(backdrop(size, theme, 3 + len(name)), FM.icon(FRUITS[name], 384), (w * 0.5, h * 0.44), h * 0.62, bright(theme))


def unknown(size):
    w, h = size
    dark = FM.icon("fruit_hito", 384)
    dark = K.tint((22, 26, 48), dark.getchannel("A").point(lambda v: 255 if v > 90 else 0))
    img = pasted(K.graded(backdrop(size, "quake", 9), 0.5, 0.62), dark, (w * 0.5, h * 0.44), h * 0.62, (150, 170, 220))
    K.write(img, "?", (w * 0.5, h * 0.56), int(h * 0.36), ((236, 240, 255), (150, 164, 210)), anchor="m", rim=2.4)
    return img


def found(size):
    w, h = size
    img = backdrop(size, "gold", 14)
    names = list(FRUITS)
    dark = FM.icon("fruit_hito", 256)
    dark = K.tint((40, 24, 22), dark.getchannel("A").point(lambda v: 255 if v > 90 else 0))
    cols = max(3, (len(names) + 2) // 2)
    for i in range(cols * 2):
        x, y = w * ((i % cols + 0.5 + (0.0 if i < cols else 0.0)) / cols * 0.92 + 0.04), h * (0.24 if i < cols else 0.66)
        pic = FM.icon(FRUITS[names[i]], 256) if i < len(names) else dark
        img = pasted(img, pic, (x, y), h * 0.33, bright(FRUIT_THEME.get(names[i], "rose")) if i < len(names) else (120, 80, 50), 0.6)
        if i >= len(names):
            K.write(img, "?", (x, y + h * 0.065), int(h * 0.2), ((255, 240, 206), (220, 170, 110)), anchor="m", rim=1.8)
    return img


def fruits(size):
    w, h = size
    img = backdrop(size, "gold", 12)
    names = list(FRUITS)
    k = min(h * 0.40, w / len(names) * 1.32)
    for i, n in sorted(enumerate(names), key=lambda e: -abs(e[0] - (len(names) - 1) / 2)):
        u = (i - (len(names) - 1) / 2) / ((len(names) - 1) / 2)
        img = pasted(img, FM.icon(FRUITS[n], 256), (w * (0.5 + u * 0.40), h * (0.40 + abs(u) ** 1.6 * 0.08)), k * (1.16 - abs(u) * 0.24), bright(FRUIT_THEME.get(n, "rose")), 0.7)
    return img


def about(faces, axis, deg):
    k = np.array(axis, float) / np.linalg.norm(axis)
    c, q = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    K_ = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    R = np.eye(3) * c + K_ * q + np.outer(k, k) * (1 - c)
    return [([tuple(R @ np.array(p)) for p in pts], tuple(R @ np.array(n)), uv, tex) for pts, n, uv, tex in faces]


def blade(sid, size, lean=34, fov=30, fill=0.93, foot=0.0):
    tex = Image.open(RP / "textures/models/truepiece" / f"sword_{sid}.png").convert("RGBA")
    bones = json.loads((RP / f"models/entity/drop_{sid}.geo.json").read_text())["minecraft:geometry"][0]["bones"]
    m = PV.CP.Model(bones, tex)
    raw = PV.zfaces(m, PV.bound_xforms(m, None, 0), PV.place())
    pts = np.array([p for f in raw for p in f[0]])
    faces = moved(raw, tuple(-(pts.min(0) + pts.max(0)) / 2))
    look = np.array([0.58, -0.30, 0.76])
    look /= np.linalg.norm(look)
    right = np.cross([0, 1, 0], look)
    right /= np.linalg.norm(right)
    up = np.cross(look, right)
    pts = np.array([p for f in faces for p in f[0]])
    axis = np.linalg.svd(pts - pts.mean(0), full_matrices=False)[2][0]
    now = math.degrees(math.atan2(axis @ up, axis @ right))
    faces = about(faces, look, (now - lean + 90) % 180 - 90)
    pts = np.array([p for f in faces for p in f[0]])
    x, y = pts @ right, pts @ up
    t = math.tan(math.radians(fov / 2))
    d = max((x.max() - x.min()) / 2 / (t * size[0] / size[1]), (y.max() - y.min()) / 2 / (t * (1 - foot))) / fill + 0.3
    mid = right * (x.max() + x.min()) / 2 + up * ((y.max() + y.min()) / 2 - d * t * foot)
    pos = mid - look * d
    return stage(size, SWORD_THEME.get(sid, "blade"), (tuple(pos), tuple(mid)), faces, scene="air", fov=fov, seed=8 + len(sid))


def sailing(st):
    bones, tex, anims, pre, seats = PV.ship_files()
    env = PV.ship_env(st, pre)
    lit = lambda b: b["name"].startswith("lt_")
    solid = PV.CP.Model([dict(b, cubes=[] if lit(b) else b.get("cubes", [])) for b in bones], tex)
    glow = PV.CP.Model([b if lit(b) else dict(b, cubes=[]) for b in bones], tex)
    sway = [(anims["animation.truepiece.ship.sail"], 0)]
    pl = PV.place((0, -PV.SH.WATER / 16, 0))
    faces = PV.zfaces(solid, PV.bound_xforms(solid, sway, 0, env=env), pl)
    side = "helm" + ("_right" if st.get("helm", 0) > 0.4 else "")
    for i, seat in enumerate(seats):
        if i == st.get("me"):
            continue
        body = PV.rider_model(SH.CREW)
        pose = [(PV.SHIP_RIDE, 0)] + ([(anims[f"animation.truepiece.player.{side}"], 0)] if i == 0 else [])
        x, y, z = seat["position"]
        faces += PV.zfaces(body, PV.bound_xforms(body, pose, 0, env=env), PV.place((x, y - 0.35 - PV.SH.WATER / 16, -z)))
    return faces, PV.zfaces(glow, PV.bound_xforms(glow, sway, 0, env=env), pl)


def water(cam, img, depth, seed, sun):
    D = cam.rays
    down = D[..., 1] < -1e-6
    t = np.where(down, -cam.pos[1] / np.where(down, D[..., 1], -1), 0)
    P = np.clip(cam.pos[None, None, :] + D * t[..., None], -900, 900)
    far = np.hypot(P[..., 0] - cam.pos[0], P[..., 2] - cam.pos[2])
    fine = np.clip(1.25 - far / 46, 0.12, 1)
    a = S.fbm(P[..., 0] * 0.34, P[..., 2] * 0.62, seed, 4) - 0.5
    b = S.fbm(P[..., 0] * 1.3 + 4, P[..., 2] * 2.1, seed + 3, 3) - 0.5
    k = 0.34 + (a * 1.2 + b * 0.55) * fine + np.clip(far / 90, 0, 0.3)
    sea = S.ramp([(0.02, 0.09, 0.19), (0.03, 0.18, 0.32), (0.05, 0.31, 0.46), (0.12, 0.47, 0.60), (0.36, 0.70, 0.78), (0.86, 0.97, 0.98)], k, 9)
    ang = np.arctan2(D[..., 0], D[..., 2])
    path = np.exp(-(((ang - sun + math.pi) % (2 * math.pi) - math.pi) / 0.16) ** 2) * np.clip(far / 14, 0, 1)
    glint = np.clip(path * (0.35 + (a + b) * 3.2), 0, 1)[..., None]
    sea = sea * (1 - glint * 0.8) + np.array([1.0, 0.86, 0.52]) * glint * 0.8
    haze = np.clip(far / 130, 0, 1)[..., None] ** 1.5
    img[:] = np.where(down[..., None], sea * (1 - haze * 0.6) + np.array([0.98, 0.72, 0.42]) * haze * 0.6, img)
    depth[:] = np.where(down, t, depth)


def heaven(cam, seed, sun):
    D = cam.rays
    ln = np.linalg.norm(D, axis=2)
    up = D[..., 1] / ln
    ang = np.arctan2(D[..., 0], D[..., 2])
    da = (ang - sun + math.pi) % (2 * math.pi) - math.pi
    cloud = S.fbm(ang * 3.4 + 9, up * 13, seed, 5)
    img = S.ramp([(1.0, 0.80, 0.48), (0.98, 0.60, 0.36), (0.74, 0.40, 0.42), (0.36, 0.28, 0.50), (0.14, 0.18, 0.42), (0.07, 0.10, 0.28)], np.clip(up * 1.5 + np.abs(da) * 0.10, 0, 1), 11)
    puff = np.clip((cloud - 0.54 - np.abs(up - 0.20) * 0.5) * 9, 0, 1)[..., None]
    rim = np.clip((cloud - 0.50 - np.abs(up - 0.20) * 0.5) * 12, 0, 1)[..., None] - puff
    img = img * (1 - puff * 0.62) + np.array([0.42, 0.25, 0.40]) * puff * 0.62 + np.array([1.0, 0.74, 0.44]) * np.clip(rim, 0, 1) * 0.34
    disc = np.hypot(da, up - 0.10)
    img = img + np.exp(-(disc / 0.26) ** 2)[..., None] * np.array([0.42, 0.26, 0.08])
    return np.where(disc[..., None] < 0.085, np.array([1.0, 0.97, 0.80]), img)


def voyage(size, cam, st=None, fov=44, seed=5, sun=None):
    w, h = size[0] * 2, size[1] * 2
    c = S.VS.Camera(cam[0], cam[1], w, h, fov)
    if sun is None:
        sun = math.atan2(cam[1][0] - cam[0][0], cam[1][2] - cam[0][2]) + 0.24
    img = np.clip(heaven(c, seed, sun), 0, 1)
    depth = np.full(img.shape[:2], np.inf)
    water(c, img, depth, seed, sun)
    faces, glow = sailing({"run": 0.7, **(st or {})})
    mask = S.raster(c, faces, img, depth, tint=(1.0, 0.72, 0.42))
    S.outline(img, depth, mask, wide=2)
    S.raster(c, glow, img, depth, glow=True)
    img = np.clip(S.bloom(img.astype(np.float32), 0.30), 0, 1)
    return Image.fromarray((img * 255).astype(np.uint8)).resize(size, Image.Resampling.LANCZOS)


def ship(size):
    return voyage(size, ((8.6, 4.4, -11.4), (0.1, 3.7, -0.5)), fov=45)


def triptych(size, pics, lean=0.16, gap=0.012):
    w, h = size
    n = len(pics)
    out = Image.new("RGBA", size, (10, 7, 10, 255))
    step = (1 + lean) / n
    for i, pic in enumerate(pics):
        x0, x1 = (i * step - lean / 2) * w, ((i + 1) * step - lean / 2) * w
        a, b = (x0 if i else -w), (x1 if i < n - 1 else 2 * w)
        off = lean * w / 2
        g = gap * w / 2
        m = K.shape(size, [(a + off + g, 0), (b + off - g, 0), (b - off - g, h), (a - off + g, h)], 3)
        cx = (max(0, x0) + min(w, x1)) / 2
        layer = Image.new("RGBA", size, (0, 0, 0, 0))
        p = pic.convert("RGBA")
        layer.paste(p, (int(cx - p.width / 2), (h - p.height) // 2))
        out.alpha_composite(K.clip(layer, m))
        edge = K.ring(m, 2)
        out.alpha_composite(K.tint((255, 226, 150), edge.point(lambda v: int(v * 0.55))))
    return out


def part(size, n):
    return (int(size[0] / n * 1.55), size[1])


def bosses(size):
    s = part(size, 2)
    a, glow = boss("kizaru", yaw=-18, cast=1, pose=("pika_beam", 0.3))
    one = stage(s, "light", ((-2.4, 2.4, -4.6), (0.1, 2.15, 0)), a, [spark("flash", "light", (0.7, 2.6, -1.0), 0.3)], glow, fov=46, seed=4)
    b, _ = boss("kaido", yaw=14, alert=1)
    two = stage(s, "azure", ((2.0, 2.2, -6.2), (0.0, 2.35, 0)), b, [spark("strike", "storm", (-1.6, 1, 1.8), 0.6, t=0.12)], fov=44, seed=6)
    return triptych(size, [one, two])


def wheel(size):
    keep = HA.T
    HA.T = 6
    try:
        art = HA.crop(HA.wheel(0.12), (0, 18, 44, 63))
    finally:
        HA.T = keep
    back = voyage(size, ((0, 2.87, 2.5), (0, 2.6, -6)), {"run": 0.6, "me": 0}, 70)
    back = K.graded(back.filter(ImageFilter.GaussianBlur(2.6)), 0.95, 0.70)
    return pasted(back, art, (size[0] * 0.5, size[1] * 0.47), size[1] * 0.80, (255, 214, 130))


def crown(size):
    w, h = size
    img = backdrop(size, "haki", 15).convert("RGBA")
    cx, cy, r = w * 0.5, h * 0.44, h * 0.34
    pts = [(-1.0, 0.62), (-1.16, -0.46), (-0.60, 0.06), (-0.40, -0.66), (-0.14, -0.02), (0.0, -0.92), (0.14, -0.02), (0.40, -0.66), (0.60, 0.06), (1.16, -0.46), (1.0, 0.62)]
    body = K.shape(size, [(cx + x * r, cy + y * r) for x, y in pts])
    band = K.shape(size, [(cx - r * 1.04, cy + r * 0.50), (cx + r * 1.04, cy + r * 0.50), (cx + r * 0.98, cy + r * 0.88), (cx - r * 0.98, cy + r * 0.88)])
    whole = ImageChops.lighter(body, band)
    img.alpha_composite(K.tint((255, 196, 92), whole.filter(ImageFilter.GaussianBlur(17))))
    img.alpha_composite(K.tint(K.INK, K.grown(whole, 3)))
    img.alpha_composite(K.relief(body, K.GOLD, 15, 1.05))
    img.alpha_composite(K.tint(K.INK, K.grown(band, 2)))
    img.alpha_composite(K.relief(band, K.GOLD, 9, 1.1))
    red = [(70, 8, 20), (122, 16, 30), (176, 30, 40), (222, 62, 58), (250, 130, 112), (255, 214, 196)]
    blue = [(10, 26, 74), (18, 52, 122), (34, 92, 176), (70, 146, 222), (140, 204, 246), (226, 246, 255)]
    for x, y, q, col in ((-1.16, -0.50, 0.12, K.GOLD), (-0.40, -0.70, 0.11, K.GOLD), (0.0, -0.98, 0.14, red), (0.40, -0.70, 0.11, K.GOLD), (1.16, -0.50, 0.12, K.GOLD), (-0.62, 0.69, 0.13, blue), (0.0, 0.69, 0.15, red),
                         (0.62, 0.69, 0.13, blue)):
        gem = K.disc(size, cx + x * r, cy + y * r, q * r)
        img.alpha_composite(K.tint(K.INK, K.grown(gem, 2)))
        img.alpha_composite(K.relief(gem, col, int(q * r * 0.9), 1.0))
    return img


def compass(size):
    w, h = size
    img = backdrop(size, "earth", 21).convert("RGBA")
    cx, cy, r = w * 0.5, h * 0.46, h * 0.38
    img.alpha_composite(K.tint((6, 4, 6), K.disc(size, cx + 4, cy + 8, r + 3).filter(ImageFilter.GaussianBlur(9))))
    img.alpha_composite(K.tint(K.INK, K.disc(size, cx, cy, r + 2)))
    img.alpha_composite(K.relief(K.disc(size, cx, cy, r), K.GOLD, 14, 1.1))
    img.alpha_composite(K.tint(K.INK, K.disc(size, cx, cy, r * 0.86)))
    X, Y = np.meshgrid(np.arange(w), np.arange(h))
    k = np.clip(1.15 - np.hypot(X - cx + r * 0.25, Y - cy + r * 0.3) / r, 0, 1)[..., None]
    dial = Image.fromarray(np.dstack([(np.array([206, 176, 122]) * (1 - k) + np.array([250, 238, 206]) * k).astype(np.uint8), np.full((h, w), 255, np.uint8)]))
    img.alpha_composite(K.clip(dial, K.disc(size, cx, cy, r * 0.82)))
    import book_art as A
    img.alpha_composite(A.rose(size, cx, cy, r * 0.74, (92, 54, 30), 0.85))
    for a, col in ((38, (196, 44, 36)), (218, (52, 60, 88))):
        t = math.radians(a - 90)
        n = (math.cos(t + math.pi / 2), math.sin(t + math.pi / 2))
        tip = (cx + math.cos(t) * r * 0.7, cy + math.sin(t) * r * 0.7)
        pts = [(cx + n[0] * r * 0.09, cy + n[1] * r * 0.09), tip, (cx - n[0] * r * 0.09, cy - n[1] * r * 0.09)]
        m = K.shape(size, pts)
        img.alpha_composite(K.tint(K.INK, K.grown(m, 2)))
        img.alpha_composite(K.relief(m, [tuple(int(c * q) for c in col) for q in (0.6, 0.8, 1.0, 1.15)], 5))
    K.nail(img, cx, cy, r * 0.09)
    gleam = ImageChops.subtract(K.disc(size, cx, cy, r * 0.8), K.disc(size, cx + r * 0.10, cy + r * 0.14, r * 0.8))
    img.alpha_composite(K.tint((255, 255, 255), gleam.point(lambda v: int(v * 0.35))))
    return img


def star(size):
    w, h = size
    img = backdrop(size, "gold", 27).convert("RGBA")
    cx, cy = w * 0.5, h * 0.44
    for r, col in ((h * 0.36, K.GOLD),):
        pts = []
        for i in range(10):
            a = math.radians(i * 36 - 90)
            q = r if i % 2 == 0 else r * 0.46
            pts.append((cx + math.cos(a) * q, cy + math.sin(a) * q))
        m = K.shape(size, pts)
        img.alpha_composite(K.tint((255, 220, 130), m.filter(ImageFilter.GaussianBlur(16))))
        img.alpha_composite(K.tint(K.INK, K.grown(m, 3)))
        img.alpha_composite(K.relief(m, col, 26, 1.0))
    return img


def departure(size):
    return voyage(size, ((-3.6, 4.0, -1.4), (0.35, 2.5, 2.2)), {"run": 0.6, "helm": 0.7}, 56)


def shipped(path, wide=None):
    img = Image.open(RP / f"textures/ui/truepiece/{path}.png").convert("RGBA")
    return img if wide is None else img.resize((wide, int(img.height * wide / img.width)), Image.Resampling.LANCZOS)


def menu(size):
    w, h = size
    img = K.graded(SH.picture("seiryu_dragon", size, 2), 0.8, 0.55)
    lists = shipped("skills/list/seiryu", int(w * 0.62))
    img = pasted(img, lists.crop((0, 0, lists.width, min(lists.height, int(h * 0.64)))), (w * 0.52, h * 0.35), w * 0.62, (120, 190, 255), 0.8)
    lit = shipped("skills/pick/seiryu_kaifu", int(w * 0.66))
    return pasted(img, lit, (w * 0.51, h * 0.60), w * 0.68, (255, 224, 140), 0.9)


def duel(size):
    a = crew(None, [("cross", 0.12)], (0.9, 0, 0.25), 90)
    b = crew("wado", [("wado_lion", 0.4)], (-1.25, 0, -0.1), -90)
    return stage(size, "flame", ((0.0, 1.35, -5.4), (0.0, 1.05, 0)), a + b, [spark("impact", "flame", (-0.05, 1.3, -0.1), 0.45, t=0.12)], fov=42, seed=11)


def growth(size):
    return stage(size, "flame", ((-1.6, 0.7, -4.0), (0, 1.15, 0)), crew(None, [("gear2", 0.6)]), [spark("charge", "flame", (0, 1, 0.3), 0.9, t=0.4), spark("transform", "gold", (0, 1, 0.9), 0.4, t=0.35)], fov=44, seed=13)


def arsenal(size):
    a = crew("wado", [("wado_stance", 0.0)], (0.95, 0, 0.0), 12)
    b = crew("gryphon", [("gryphon_stance", 0.0)], (-0.95, 0, 0.0), -10)
    return stage(size, "blade", ((0.0, 1.2, -4.7), (0.0, 1.12, 0)), a + b, [spark("strike", "haki", (-1.2, 1, 1.8), 0.4, t=0.12)], fov=42, seed=17)


def strips(size, sids, scale=1.0):
    s = part(size, len(sids))
    return triptych(size, [SH.picture(x, s, 2) for x in sids])


def shapes(size):
    s = part(size, 3)
    return triptych(size, [form(k, s) for k in ("seiryu:hybrid", "nika:sun", "daibutsu:golden")])


def form(key, size):
    o = FORMS[key]
    actors = S.cast(o.get("g"), o["p"], SH.CREW, o.get("faces", ()), o.get("up", 0.0), o.get("jaw", 0.0), o.get("env")) if o["p"] is not None else []
    wide = size[0] / size[1]
    fov = o["fov"] + (9 if wide > 1.2 else 5)
    return S.shoot(size, o["cam"], o["th"], actors, (), 7, "air", 2, fov, o["solid"]() if "solid" in o else ())


def command(size):
    w, h = size
    img = backdrop(size, "earth", 41).convert("RGBA")
    for i, text in enumerate(("/truepiece:logbook", "/truepiece:fruit")):
        x0, x1, y0, y1 = w * (0.07 + i * 0.05), w * (0.88 + i * 0.05), h * (0.16 + i * 0.33), h * (0.42 + i * 0.33)
        tip = h * 0.11
        pts = [(x0, y0), (x1, y0), (x1 + tip, (y0 + y1) / 2), (x1, y1), (x0, y1)] if i == 0 else [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0 - tip, (y0 + y1) / 2)]
        body = K.shape(size, [(min(w - 6, max(6, x)), y) for x, y in pts])
        img.alpha_composite(K.tint((6, 4, 6), ImageChops.offset(body, 3, 6).filter(ImageFilter.GaussianBlur(5))))
        img.alpha_composite(K.tint(K.INK, K.grown(body, 2)))
        img.alpha_composite(K.clip(K.planks(size, 7 + i, joints=(int((y0 + y1) / 2),)), body))
        frame = K.ring(body, 4)
        img.alpha_composite(K.clip(K.relief(frame, K.GOLD, 3, 1.2), frame))
        K.write(img, text, (w * 0.5, y0 + (y1 - y0) * 0.66), int(h * 0.125), wide=int(w * 0.72), anchor="m", rim=2.0)
        for x in (x0 + 12, x1 - 12):
            K.nail(img, x, y0 + 13, 3.6)
            K.nail(img, x, y1 - 13, 3.6)
    return img


def tide(size):
    return SH.picture("gura_kaishin", size, 2)


def light_man(size):
    a, glow = boss("kizaru", yaw=-14, cast=1, mode=1, pose=("pika_glow", 0.8))
    return stage(size, "light", ((-2.6, 2.3, -5.2), (0.0, 2.15, 0)), a, [spark("transform", "light", (0, 1, 1.6), 0.7, t=0.4)], glow, fov=44, seed=19)


def beast_king(size):
    a, _ = boss("kaido", yaw=8, alert=1)
    return stage(size, "azure", ((-2.6, 2.0, -6.0), (0, 2.4, 0)), a, [spark("strike", "storm", (2.2, 1, 2.6), 0.8, t=0.12), spark("strike", "storm", (-2.6, 1, 2.8), 0.7, t=0.16)], fov=44, seed=23)


def deck(size):
    return K.graded(voyage(size, ((0, 2.87, 2.5), (0, 2.9, -6)), {"run": 0.6, "me": 0}, 66, seed=11), 0.95, 0.8)


def mates(size):
    return voyage(size, ((-3.3, 3.2, -3.5), (0.25, 1.85, 0.4)), {"run": 0.4}, 56, seed=9)


SCENES = {
    "fruit": fruits, "dex": found, "skills": lambda s: strips(s, SAMPLE), "swords": arsenal, "ships": ship, "stats": growth, "records": bosses,
    "players": mates, "guide": compass, "settings": wheel, "admin": crown, "panel": crown, "card": deck, "start": departure, "menu": menu, "mastery": star, "forms": shapes, "kizaru": light_man, "kaido": beast_king,
    "sea": tide, "pvp": duel, "commands": command,
}


def picture(key, size):
    kind, _, name = key.partition("/")
    if not name:
        return SCENES[key](size)
    if kind == "skill":
        return SH.picture(name, size, 2)
    if kind == "form":
        return form(name, size)
    if kind == "fruit":
        return unknown(size) if name == "unknown" else fruit(name, size)
    if kind == "sword":
        return blade(name, size, foot=0.16)
    return ship(size)


EMBLEMS = ("admin", "panel", "guide", "mastery", "settings")
FACES = {}


def crop(pic, size, at=0.5):
    w, h = size
    pic = pic.convert("RGBA")
    k = max(w / pic.width, h / pic.height)
    pic = pic.resize((max(w, round(pic.width * k)), max(h, round(pic.height * k))), Image.Resampling.LANCZOS)
    x, y = (pic.width - w) // 2, int((pic.height - h) * at)
    return pic.crop((x, y, x + w, y + h))


def band(key, size):
    w, h = size
    kind, _, name = key.partition("/")
    if kind == "skill":
        return crop(SH.wide(name), size)
    if kind == "form":
        return crop(form(name, (w, int(w * 0.62))), size, FACES.get(name, 0.46))
    if kind == "fruit" and name:
        theme = FRUIT_THEME.get(name, "quake")
        icon = FM.icon(FRUITS.get(name, "fruit_hito"), 256)
        if name not in FRUITS:
            icon = K.tint((22, 26, 48), icon.getchannel("A").point(lambda v: 255 if v > 90 else 0))
        img = pasted(backdrop(size, theme, 3 + len(name), focus=(0.7, 0.5)), icon, (w * 0.70, h * 0.52), h * 0.96, bright(theme, 0.8), 0.6)
        if name not in FRUITS:
            K.write(img, "?", (w * 0.70, h * 0.76), int(h * 0.56), ((236, 240, 255), (150, 164, 210)), anchor="m", rim=2.0)
        return img
    if kind == "sword":
        return blade(name, size, lean=8, fov=13, fill=0.98)
    if kind == "ship":
        return crop(voyage((w, int(w * 0.66)), ((8.6, 4.4, -11.4), (0.1, 3.7, -0.5)), fov=34), size, 0.42)
    if key in EMBLEMS:
        return crop(SCENES[key]((w, int(h * 1.12))), size, 0.4)
    return crop(SCENES[key]((w, int(w * 0.66))), size, {"menu": 0.62, "commands": 0.2, "stats": 0.34, "pvp": 0.42, "swords": 0.3, "kaido": 0.3, "kizaru": 0.3, "forms": 0.3}.get(key, 0.45))


if __name__ == "__main__":
    import sys
    from multiprocessing import Pool

    keys = sys.argv[2:] or list(SCENES) + ["fruit/seiryu", "fruit/unknown", "sword/gryphon", "sword/wado_ichimonji", "form/hito:monster", "skill/gura_world"]
    size = (400, 265)
    with Pool(4) as pool:
        pics = pool.starmap(picture, [(k, size) for k in keys], 1)
    cols = 5
    out = Image.new("RGB", (size[0] * cols, size[1] * ((len(pics) + cols - 1) // cols)))
    for i, p in enumerate(pics):
        out.paste(p.convert("RGB"), (i % cols * size[0], i // cols * size[1]))
    out.save(sys.argv[1])
