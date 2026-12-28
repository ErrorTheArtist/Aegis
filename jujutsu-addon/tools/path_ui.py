import path_plan as Q
import record_ui as U

NS = "jujutsu_path"
MAGIC = U.mark(Q.MAGIC)
DIR = "path"
CREAM = [1.0, 0.95, 0.86]
SOFT = {"sorcerer": [0.74, 0.86, 1.0], "curse": [1.0, 0.76, 0.68]}
NAME = {"sorcerer": [1.0, 0.86, 0.52], "curse": [1.0, 0.66, 0.46]}
SLAM = 0.5
TURN = 0.34


def layout(name):
    return U.has(U.TITLE, MAGIC + U.mark(Q.LAYOUTS[name]))


def zone(name):
    return U.mark("0", Q.ZONES[name])


def move(name):
    return f"@{NS}.{name}"


def art(name, box, layer=1, **kw):
    return U.image(f"{DIR}/{name}", box, layer, **kw)


def corner(x, y):
    return U.anchor(x, y)


def middle(rect):
    x, y, w, h = rect
    return x + w / 2, y + h / 2


def around(centre, size, origin):
    return corner(centre[0] - size / 2 - origin[0], centre[1] - size / 2 - origin[1])


def flip(name, frame, box, anim, layer, **kw):
    return {**art(name, box, layer), "uv": move(anim), "uv_size": list(frame), "disable_anim_fast_forward": True, **kw}


def zoned(box, kinds, **kw):
    out = U.stack(box, False, kinds=kinds, **kw)
    out["factory"]["control_ids"] = {k: f"@{NS}.{kinds.get(k, 'none')}" for k in ("button", "label", "header", "divider")}
    return out


def emblem(which, origin):
    at = Q.HEART[which]
    parts = [{"halo": {**art(f"halo_{which}", (Q.EMBLEM + 44,) * 2, 1, alpha=move("pulse")), **around(at, Q.EMBLEM + 44, origin)}},
             {"fire": {**flip(f"fire_{which}", Q.FLIP[:2], (Q.FIRE,) * 2, "burn", 2), **around((at[0], at[1] - 6), Q.FIRE, origin)}},
             {"crest": {**art(f"crest_{which}", (Q.EMBLEM,) * 2, 3), **around(at, Q.EMBLEM, origin)}}]
    if which == "curse":
        parts.append({"eye": {**flip("eye", Q.WINK[:2], (Q.EYE,) * 2, "wink", 4), **around((at[0], at[1] + 0.03 * Q.EMBLEM), Q.EYE, origin)}})
    return {"float": {**U.panel((10, 10), parts, layer=2), "anchor_from": "top_left", "anchor_to": "top_left", "offset": move("float")}}


def picture(which, origin):
    x, y, w, h = Q.LEFT if which == "sorcerer" else Q.RIGHT
    nx, ny, nw, nh = Q.NAMES[which]
    return [{"scene": {**art(f"scene_{which}", (w, h), 1), **corner(x - origin[0], y - origin[1])}}, emblem(which, origin),
            {"name": {**art(f"name_{which}", (nw, nh), 8), **corner(nx - origin[0], ny - origin[1])}}]


def side(which):
    x, y, w, h = Q.HIT[which]
    sx, sy, sw, sh = Q.LEFT if which == "sorcerer" else Q.RIGHT
    nx, ny, nw, nh = Q.NOTES[which]
    text = U.TEXT

    def faces(state):
        if state == "default":
            return []
        glow = {**art(f"lit_{which}", (sw, sh), 7, **({"alpha": move("glow")} if state == "hover" else {})), **corner(sx - x, sy - y)}
        return [{"lit": glow}]

    note = U.label((nw, nh), SOFT[which], 0.85, "center", **corner(nx - x, ny - y), text="#text", layer=9, max_size=[nw, nh],
                   bindings=U.written(f"({text} - ('%.{U.FLAG_LONG + Q.NAMED + 1}s' * {text}))"))
    slide = {**U.panel((w, h), [*picture(which, (x, y)), {"note": note}]), "anchor_from": "top_left", "anchor_to": "top_left", "offset": move(f"slam_{which}")}
    out = U.item("back", (w, h), faces, [{"slide": slide}])
    out["bindings"] = [U.each(text), U.view(U.has(text, zone(which)), "#visible")]
    return out


def shown(name, controls, layer=4):
    return U.panel((Q.W, Q.H), controls, layer=layer, bindings=U.titled(U.view(layout(name), "#visible")))


def spark(name, layer):
    x, y, w, h = Q.SEAM
    return {**flip("spark", Q.SPARK[:2], (w, h), "arc", layer), **corner(x, y), "alpha": move(name)}


def words(rect, color, scale, align="left", **kw):
    x, y, w, h = rect
    return U.label((w, h), color, scale, align, **corner(x, y), text="#form_text", layer=4, bindings=[{"binding_name": "#form_text"}], **kw)


def fork():
    px, py, pw, ph = Q.PLAQUE
    cx, cy, cw, ch = Q.CREED
    parts = []
    for i, which in enumerate(Q.PATHS):
        x, y, w, h = Q.HIT[which]
        parts.append({f"zone_{which}": {**zoned((w, h), {"button": f"side_{which}"}, layer=2 + i), **corner(x, y)}})
    parts += [{"spark": spark("strike", 60)},
              {"clash": {**U.panel((10, 10), [{"flash": art("flash", (30, 30), 1, anchor_from="center", anchor_to="center", size=move("clash"), alpha=move("clash_wait"))}], layer=62),
                         **corner(Q.W / 2 - 5, Q.H / 2 - 20)}},
              {"top": {**U.panel((pw, ph), [{"board": art("plaque", (pw, ph), 1)}], layer=64), "anchor_from": "top_left", "anchor_to": "top_left", "offset": move("hang")}},
              {"creed": {**U.panel((cw, ch), [{"board": art("creed", (cw, ch), 1)}, {"words": words((4, 3.3, cw - 8, 9), CREAM, 0.72, "center", max_size=[cw - 8, 9])}], layer=64), "anchor_from": "top_left",
                         "anchor_to": "top_left", "offset": move("rise")}}]
    return shown("fork", parts)


def vow(which):
    x, y, w, h = Q.PAGE[which]
    tx, ty, tw = Q.TEXT[which]
    hw, hh = Q.HEAD
    top = ty - y
    left = tx - x
    page = [{"sheet": {**art(f"page_{which}", (w, h), 1), **corner(0, 0)}}, {"head": {**art(f"head_{which}", (hw, hh), 3), **corner(left, top)}},
            {"words": words((left + 1, top + 36, tw - 2, 30), CREAM, 0.82, line_padding=0.6)},
            {"traits": {**zoned((tw, Q.TRAIT[1] * 3), {"label": f"trait_{which}"}, layer=5), **corner(left, top + 65)}},
            {"vow": {**zoned(Q.VOW, {"button": f"vow_{which}"}, layer=6), **corner(left, top + 147.5)}},
            {"back": {**zoned(Q.BACK, {"button": "back"}, layer=6), **corner(left + (tw - Q.BACK[0]) / 2, top + 176.5)}}]
    slide = {**U.panel((w, h), page, layer=2), "anchor_from": "top_left", "anchor_to": "top_left", "offset": move(f"turn_{which}")}
    still = {**U.panel((Q.W, Q.H), picture(which, (0, 0)), layer=20), **corner(0, 0)}
    return shown(which, [{"page": slide}, {"picture": still}, {"spark": spark("strike_soon", 60)}])


def trait(which):
    w, h = Q.TRAIT
    text = U.TEXT
    start = U.FLAG_LONG + 6
    icon = {**art("trait_11", (Q.ICON,) * 2, 2), **corner(0, 0.5), "bindings": [U.each(text), U.view(f"('{U.TEX}/{DIR}/trait_' + ({U.cut(text, 6, 12)} - '{U.F}'))", "#texture")]}
    return U.panel((w, h), [{"icon": icon},
                            {"name": U.label((w - 31, 10), NAME[which], 0.95, **corner(30, 1.4), text="#text", layer=2, max_size=[w - 31, 10],
                                             bindings=U.written(f"(('%.{start + Q.NAMED}s' * {text}) - ('%.{start}s' * {text}))"))},
                            {"note": U.label((w - 31, "default"), CREAM, 0.72, **corner(30, 11.4), text="#text", layer=2, max_size=[w - 31, 15],
                                             bindings=U.written(f"({text} - ('%.{start + Q.NAMED}s' * {text}))"))}],
                   bindings=[U.each(text), U.view(U.has(text, zone("trait")), "#visible")])


def pressed(name, size, faces, lie):
    out = U.item("back", size, faces)
    out["bindings"] = [U.each(U.TEXT), U.view(U.has(U.TEXT, zone(lie)), "#visible")]
    return {name: out}


def vow_faces(which):
    w, h = Q.VOW

    def faces(state):
        out = [{"plate": art(f"vow_{which}_{state}", (w, h), 1)}, {"word": U.label((w - 34, 11), CREAM, 1.05, "center", offset=[0, -0.8], text="#text", layer=4, max_size=[w - 34, 11], bindings=U.written(U.TEXT))}]
        if state == "hover":
            out.append({"glow": art(f"vow_{which}_hover", (w, h), 2, alpha=move("glow"))})
        return out

    return faces


def back_faces(state):
    return [{"mark": art("back_default" if state == "default" else "back_hover", Q.BACK, 2)}]


WISPS = {"cold0": ("wisp_cold", (250, 125), [-270, -70], [-60, -92], 13, None), "cold1": ("wisp_cold", (220, 110), [-70, 78], [-260, 98], 17, None),
         "warm0": ("wisp_dark", (260, 130), [270, 66], [70, 88], 15, [1.0, 0.22, 0.14]), "warm1": ("wisp_dark", (230, 115), [60, -92], [270, -70], 19, [1.0, 0.25, 0.16])}
MOTES = {"spirit": ([-104, 120], [-92, -110], 11, [0.55, 0.82, 1.0]), "ash": ([104, 120], [92, -110], 9, [1.0, 0.42, 0.2])}


def weather(back):
    if back:
        out = []
        for n, (tex, size, _, _, _, tone) in WISPS.items():
            out.append({n: U.image(tex, size, 2, anchor_from="center", anchor_to="center", offset=move(f"{n}_a"), alpha=move(f"{n}_in"), **({"color": tone} if tone else {}))})
        return out
    return shown("fork", [{n: art("dust", (190, 220), 1, anchor_from="center", anchor_to="center", offset=move(f"{n}_a"), alpha=move(f"{n}_in"), color=tone)} for n, (_, _, _, tone) in MOTES.items()], 58)


def drift(name, x0, x1, secs):
    out = {}
    for k, a in U.drift(name, x0, x1, secs).items():
        out[k] = {**a, "next": a["next"].replace(U.NS, NS)}
    return out


def held(name, kind, value, secs, after):
    return {name: {"anim_type": kind, "duration": secs, "from": value, "to": value, "next": move(after)}}


def anims():
    def book(strip, fps):
        return {"anim_type": "flip_book", "initial_uv": [0, 0], "frame_count": strip[2], "frame_step": strip[0], "fps": fps, "easing": "linear"}

    def swing(name, kind, a, b, secs):
        return {name: {"anim_type": kind, "duration": secs, "easing": "in_out_sine", "from": a, "to": b, "next": move(f"{name}_back")},
                f"{name}_back": {"anim_type": kind, "duration": secs, "easing": "in_out_sine", "from": b, "to": a, "next": move(name)}}

    out = {"burn": book(Q.FLIP, 11), "wink": book(Q.WINK, 5), "arc": book(Q.SPARK, 13)}
    out.update(swing("pulse", "alpha", 0.45, 1.0, 1.4))
    out.update(swing("glow", "alpha", 0.55, 1.0, 0.45))
    out.update(swing("float", "offset", [0, -1.4], [0, 1.4], 1.9))
    out["slam_sorcerer"] = {"anim_type": "offset", "duration": SLAM, "easing": "in_cubic", "from": [-240, 0], "to": [0, 0]}
    out["slam_curse"] = {"anim_type": "offset", "duration": SLAM, "easing": "in_cubic", "from": [240, 0], "to": [0, 0]}
    out["turn_sorcerer"] = {"anim_type": "offset", "duration": TURN, "easing": "out_cubic", "from": [Q.PAGE["sorcerer"][0] + 230, Q.PAGE["sorcerer"][1]], "to": list(Q.PAGE["sorcerer"][:2])}
    out["turn_curse"] = {"anim_type": "offset", "duration": TURN, "easing": "out_cubic", "from": [Q.PAGE["curse"][0] - 230, Q.PAGE["curse"][1]], "to": list(Q.PAGE["curse"][:2])}
    out.update(held("strike", "alpha", 0.0, SLAM, "strike_on"))
    out["strike_on"] = {"anim_type": "alpha", "duration": 0.12, "easing": "out_quad", "from": 0.0, "to": 1.0}
    out.update(held("strike_soon", "alpha", 0.0, TURN * 0.7, "strike_on"))
    out.update(held("clash", "size", [30, 30], SLAM, "clash_grow"))
    out["clash_grow"] = {"anim_type": "size", "duration": 0.65, "easing": "out_cubic", "from": [60, 60], "to": [760, 760]}
    out.update(held("clash_wait", "alpha", 0.0, SLAM, "clash_fade"))
    out["clash_fade"] = {"anim_type": "alpha", "duration": 0.65, "easing": "in_quad", "from": 1.0, "to": 0.0}
    px, py = Q.PLAQUE[:2]
    out.update(held("hang", "offset", [px, py - 90], SLAM, "hang_drop"))
    out["hang_drop"] = {"anim_type": "offset", "duration": 0.3, "easing": "out_cubic", "from": [px, py - 90], "to": [px, py]}
    cx, cy = Q.CREED[:2]
    out.update(held("rise", "offset", [cx, cy + 80], SLAM, "rise_up"))
    out["rise_up"] = {"anim_type": "offset", "duration": 0.3, "easing": "out_cubic", "from": [cx, cy + 80], "to": [cx, cy]}
    for n, (_, _, a, b, secs, _) in WISPS.items():
        out.update(drift(n, a, b, secs))
    for n, (a, b, secs, _) in MOTES.items():
        out.update(drift(n, a, b, secs))
    return out


def screen():
    controls = [{"night": art("void", (1280, 800), 1, anchor_from="center", anchor_to="center")}, *weather(True), {"fork": {**fork(), "layer": 4}},
                *[{f"oath_{w}": {**vow(w), "layer": 4}} for w in Q.PATHS], {"motes": weather(False)}]
    return U.panel((Q.W, Q.H), controls, anchor_from="center", anchor_to="center", layer=2)


def path():
    out = {"namespace": NS, "screen": screen(), "none": {"type": "panel", "size": [0, 0]}}
    for w in Q.PATHS:
        out[f"side_{w}"] = side(w)
        out[f"trait_{w}"] = trait(w)
        out.update(pressed(f"vow_{w}", Q.VOW, vow_faces(w), "vow"))
    out.update(pressed("back", Q.BACK, back_faces, "back"))
    out.update(anims())
    return out
