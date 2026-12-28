import json

import record_plan as R

NS = "jujutsu_record"
TEX = "textures/ui/jujutsu"
F = R.FLAG
TEXT = "#form_button_text"
TITLE = "#title_text"
FORM = "form_buttons"
INK = [0.118, 0.086, 0.102]
RUST = [0.44, 0.13, 0.09]
CREAM = [1.0, 0.93, 0.79]
LEAF = 0.17


def mark(*chars):
    return "".join(F + c for c in "".join(chars))


MAGIC = mark(R.MAGIC)
FRESH = mark("ee")
STAY = mark("bb")
MOVES = f"((#title_text - '{STAY}') = #title_text)"


def zone(name):
    return mark("0", R.ZONES[name])


def has(prop, code):
    return f"(not (({prop} - '{code}') = {prop}))"


def cut(prop, a, b):
    return f"(('%.{b}s' * {prop}) - ('%.{a}s' * {prop}))"


HEAD_AT = len(MAGIC.encode()) + 3
FLAG_LONG = 9


def layout(name):
    return has(TITLE, MAGIC + mark(R.LAYOUTS[name]))


def view(expr, target):
    return {"binding_type": "view", "source_property_name": expr, "target_property_name": target}


def each(name, target=None):
    out = {"binding_name": name, "binding_type": "collection", "binding_collection_name": FORM}
    if target:
        out["binding_name_override"] = target
    return out


def titled(*views):
    return [{"binding_name": TITLE}, *views]


def at(rect, origin=(0, 0)):
    x, y, w, h = rect
    return {"anchor_from": "top_left", "anchor_to": "top_left", "offset": [x - origin[0], y - origin[1]], "size": [w, h]}


def image(texture, box, layer=1, **kw):
    return {"type": "image", "texture": f"{TEX}/{texture}", "size": list(box), "layer": layer, "bilinear": True, **kw}


def panel(box, controls, **kw):
    return {"type": "panel", "size": list(box), "controls": controls, **kw}


def label(box, color, scale=1.0, align="left", **kw):
    return {"type": "label", "size": list(box), "color": color, "font_type": "smooth", "font_scale_factor": scale, "text_alignment": align, "shadow": False,
            "localize": False, **kw}


def written(expr):
    return [each(TEXT), view(expr, "#text")]


def flip(texture, frame, rect, anim, layer, origin=(0, 0), **kw):
    return {**image(texture, rect[2:], layer), **at(rect, origin), "uv": f"@{NS}.{anim}", "uv_size": list(frame), "disable_anim_fast_forward": True, **kw}


def button(size, faces, over=()):
    controls = []
    for i, state in enumerate(("default", "hover", "pressed")):
        extra = {"offset": [0, 0.6]} if state == "pressed" else {}
        controls.append({state: panel(size, faces(state), layer=i + 1, **extra)})
    return {"size": list(size), "$pressed_button_name": "button.form_button_click", "$button_tts_name": TEXT,
            "$button_bindings": [each(TEXT), {"binding_type": "collection_details", "binding_collection_name": FORM}], "controls": [*controls, *over]}


def item(name, size, faces, over=()):
    return panel(size, [{f"press@common.button": button(size, faces, over)}], bindings=[each(TEXT), view(has(TEXT, zone(name)), "#visible")])


def suffixed(tail):
    return [each("#form_button_texture"), view(f"(#form_button_texture + '{tail}')", "#texture")]


def icon(size, rect, layer=4):
    return {**image("icon_mahoraga", size, layer), **at(rect),
            "bindings": [each("#form_button_texture", "#texture"), each("#form_button_texture_file_system", "#texture_file_system"),
                         view("(not ((#texture = '') or (#texture = 'loading')))", "#visible")]}


def gleam(size):
    return {"gleam": image("gleam", size, 3, alpha=f"@{NS}.breathe")}


def baked(tail, size):
    def faces(state):
        out = [{"art": image(("icon_mahoraga" if tail == "_wide" else "icon_record") + tail, size, 2, bindings=suffixed(tail))}]
        if state == "hover":
            out.append(gleam(size))
        return out

    return faces


def card_faces(state):
    w, h = R.CARD
    return [{"slip": image(f"slip_{state}", (w, h), 1)}, {"icon": icon((22, 22), (4, 2, 22, 22))},
            {"name": label((w - 32, 11), INK, 0.96, **anchor(30, 3), text="#text", layer=4, max_size=[w - 32, 11], bindings=written(f"('%.{FLAG_LONG + R.NAMED}s' * {TEXT})"))},
            {"note": label((w - 34, 10), RUST if state != "hover" else [0.72, 0.13, 0.09], 0.75, **anchor(30, 14.5), text="#text", layer=4, max_size=[w - 34, 10],
                           bindings=written(f"({TEXT} - ('%.{FLAG_LONG + R.NAMED + 1}s' * {TEXT}))"))}]


def anchor(x, y):
    return {"anchor_from": "top_left", "anchor_to": "top_left", "offset": [x, y]}


def act_faces(state):
    w, h = R.CARD[0], 20
    return [{"plate": image(f"act_{state}", (w, h), 1)},
            {"word": label((w - 12, 11), CREAM, 1.0, "center", offset=[0, -0.6], text="#text", layer=4, max_size=[w - 12, 11], bindings=written(TEXT))}]


def seal_faces(state):
    w, h = R.SEAL
    out = [{"mark": icon((32, 32), (2, 0, 32, 32))},
           {"name": label((w + 1, "default"), INK if state == "default" else [0.72, 0.13, 0.09], 0.6, "center", anchor_from="top_middle", anchor_to="top_middle", offset=[0, 32.6], text="#text",
                          layer=4, max_size=[w + 1, 16], bindings=written(TEXT))}]
    if state == "hover":
        out.append({"ring": {**image("ring", (36, 36), 5), **anchor(0, -2)}})
    return out


def tab_faces(here):
    def faces(state):
        name = "_here" if here else "_tab"
        x = 0 if here or state == "default" else 2.5
        out = [{"silk": {**image("icon_mahoraga" + name, R.TAB, 2, bindings=suffixed(name)), **anchor(x, 0)}}]
        if state == "hover":
            out.append({"tag": {**image("tag", (58, 15), 6), "anchor_from": "left_middle", "anchor_to": "right_middle", "offset": [3, 0],
                                "controls": [{"word": label((52, 10), CREAM, 0.85, "center", text="#text", layer=2, max_size=[52, 10], bindings=written(TEXT))}]}})
        return out

    return faces


def back_faces(state):
    return [{"mark": image("back_default" if state == "default" else "back_hover", R.BACK[2:], 2)}]


def stack(box, across, controls=None, kinds=None, **kw):
    out = {"type": "stack_panel", "size": list(box), "orientation": "horizontal" if across else "vertical", "anchor_from": "top_left", "anchor_to": "top_left", **kw}
    if controls is not None:
        out["controls"] = controls
    if kinds:
        out["factory"] = {"name": "buttons", "control_ids": {k: f"@{NS}.{kinds.get(k, 'none')}" for k in ("button", "label", "header", "divider")}}
        out["collection_name"] = FORM
        out["bindings"] = [{"binding_name": "#form_button_contents", "binding_name_override": "#collection_length"}]
    return out


def fact():
    w = R.FACTS[2]
    return panel((w, 11.5), [{"rule": {**image("rule", (w, 2), 1), "anchor_from": "bottom_middle", "anchor_to": "bottom_middle"}}, *pair(w, 0.8, 1.2)],
                 bindings=[each(TEXT), view(has(TEXT, zone("fact")), "#visible")])


def row():
    w = R.CARD[0]
    return panel((w, 14), [{"rule": {**image("rule", (w, 2), 1), "anchor_from": "bottom_middle", "anchor_to": "bottom_middle"}}, *pair(w, 0.9, 1.8)],
                 bindings=[each(TEXT), view(has(TEXT, zone("row")), "#visible")])


def pair(w, scale, y):
    k = FLAG_LONG + R.VALUE
    return [{"name": label((w - 4, 10), INK, scale, **anchor(2, y), text="#text", layer=2, max_size=[w - 4, 10], bindings=written(f"('%.{k}s' * {TEXT})"))},
            {"value": label((w - 4, 10), RUST, scale, "right", **anchor(2, y), text="#text", layer=2, max_size=[w - 4, 10], bindings=written(f"({TEXT} - ('%.{k}s' * {TEXT}))"))}]


def drift(name, x0, x1, secs):
    return {f"{name}_a": {"anim_type": "offset", "duration": secs, "from": x0, "to": x1, "next": f"@{NS}.{name}_b"},
            f"{name}_b": {"anim_type": "offset", "duration": 0.05, "from": x0, "to": x0, "next": f"@{NS}.{name}_a"},
            f"{name}_in": {"anim_type": "alpha", "duration": secs / 2, "easing": "in_out_sine", "from": 0.0, "to": 0.75, "next": f"@{NS}.{name}_out"},
            f"{name}_out": {"anim_type": "alpha", "duration": secs / 2, "easing": "in_out_sine", "from": 0.75, "to": 0.0, "next": f"@{NS}.{name}_rest"},
            f"{name}_rest": {"anim_type": "alpha", "duration": 0.05, "from": 0.0, "to": 0.0, "next": f"@{NS}.{name}_in"}}


WISPS = {"wisp0": ("wisp_cold", (230, 115), [-250, -92], [150, -108], 17), "wisp1": ("wisp_dark", (260, 130), [230, 96], [-190, 82], 23),
         "ember0": ("embers", (230, 230), [-120, 130], [-96, -130], 14), "ember1": ("embers", (230, 230), [150, 150], [128, -120], 19)}


def wisps():
    return [{n: image(tex, size, 2, anchor_from="center", anchor_to="center", offset=f"@{NS}.{n}_a", alpha=f"@{NS}.{n}_in")} for n, (tex, size, _, _, _) in WISPS.items()]


def anims():
    pw, ph = R.LEFT[2:]
    out = {"plate_flip": {"anim_type": "flip_book", "initial_uv": [0, 0], "frame_count": R.STRIP[2], "frame_step": R.STRIP[0], "fps": 9, "easing": "linear"},
           "dial_turn": {"anim_type": "flip_book", "initial_uv": [0, 0], "frame_count": R.DIAL[2], "frame_step": R.DIAL[0], "fps": 9, "easing": "linear"},
           "breathe": {"anim_type": "alpha", "duration": 0.55, "easing": "in_out_sine", "from": 0.45, "to": 1.0, "next": f"@{NS}.breathe_out"},
           "breathe_out": {"anim_type": "alpha", "duration": 0.55, "easing": "in_out_sine", "from": 1.0, "to": 0.45, "next": f"@{NS}.breathe"},
           "aura": {"anim_type": "alpha", "duration": 1.8, "easing": "in_out_sine", "from": 0.25, "to": 0.75, "next": f"@{NS}.aura_out"},
           "aura_out": {"anim_type": "alpha", "duration": 1.8, "easing": "in_out_sine", "from": 0.75, "to": 0.25, "next": f"@{NS}.aura"},
           "leaf_lift": {"anim_type": "size", "duration": LEAF, "easing": "in_quad", "from": [pw, ph], "to": [0, ph]},
           "leaf_wait": {"anim_type": "size", "duration": LEAF, "from": [0, ph], "to": [0, ph], "next": f"@{NS}.leaf_lay"},
           "leaf_lay": {"anim_type": "size", "duration": LEAF, "easing": "out_quad", "from": [0, ph], "to": [pw, ph]},
           "leaf_stay": {"anim_type": "alpha", "duration": LEAF * 2 + 0.02, "from": 1.0, "to": 1.0, "next": f"@{NS}.leaf_fade"},
           "leaf_fade": {"anim_type": "alpha", "duration": 0.16, "easing": "out_quad", "from": 1.0, "to": 0.0},
           "burst": {"anim_type": "size", "duration": 0.7, "easing": "out_cubic", "from": [30, 30], "to": [620, 620]},
           "burst_fade": {"anim_type": "alpha", "duration": 0.7, "easing": "in_quad", "from": 0.95, "to": 0.0},
           "stamped": {"anim_type": "size", "duration": 0.22, "easing": "in_cubic", "from": [R.STAMP[2] * 1.7, R.STAMP[3] * 1.7], "to": [R.STAMP[2], R.STAMP[3]]},
           "stamped_in": {"anim_type": "alpha", "duration": 0.22, "easing": "in_quad", "from": 0.0, "to": 1.0}}
    for n, (_, _, a, b, secs) in WISPS.items():
        out.update(drift(n, a, b, secs))
    return out


def framed(anim):
    pic = {"picture": flip("plate/01", R.STRIP[:2], R.PLATE, "plate_flip", 1, R.FRAME) if anim else {**image("still/01", R.PLATE[2:], 1), **at(R.PLATE, R.FRAME)}}
    folder = "plate" if anim else "still"
    pic["picture"]["bindings"] = titled(view(code(folder, HEAD_AT + 6), "#texture"))
    return panel(R.FRAME[2:], [pic, {"mount": image("frame", R.FRAME[2:], 3)}], **{k: v for k, v in at(R.FRAME).items() if k != "size"}, layer=4,
                 bindings=titled(view(layout("print" if anim else "still"), "#visible")))


def code(folder, start):
    return f"('{TEX}/{folder}/' + ({cut(TITLE, start, start + 6)} - '{F}'))"


def shown(name, controls):
    return panel((R.W, R.H), controls, layer=4, bindings=titled(view(layout(name), "#visible")))


def cover():
    x, y, w, h = R.WHEEL
    return shown("cover", [{"aura": {**image("aura", (w + 30, h + 30), 1, alpha=f"@{NS}.aura"), **anchor(x - 15, y - 15)}},
                           {"wheel": flip("dial", R.DIAL[:2], R.WHEEL, "dial_turn", 2)}, {"name": {**image("title", R.TITLE[2:], 3), **at(R.TITLE)}}])


def portrait():
    x, y, w, h = R.PORTRAIT
    model = {"type": "custom", "renderer": "live_player_renderer", "property_bag": {"#look_at_cursor": True}, "layer": 6, "anchor_from": "center", "anchor_to": "center"}
    return shown("portrait", [{"alcove": {**image("alcove", (w, h), 1), **at(R.PORTRAIT)}},
                              {"stand": {**panel((42, 42), [{"model": model}]), **anchor(x + w / 2 - 21, y + h / 2 - 19 - 21), "layer": 2}}])


def stamped():
    x, y, w, h = R.STAMP
    big = image("stamp/01", (w, h), 2, anchor_from="center", anchor_to="center", alpha=f"@{NS}.stamped_in", bindings=titled(view(code("stamp", HEAD_AT + 6), "#texture")))
    big["size"] = f"@{NS}.stamped"
    return shown("stamp", [{"desk": {**panel((w, h), [{"mark": big}]), **anchor(x, y)}}])


def screen():
    ax, ay, aw, ah = R.AREA
    tab_zone = stack(R.TABS[2:], False, kinds={"button": "tabs"}, layer=3)
    tab_zone["offset"] = list(R.TABS[:2])
    fact_zone = stack(R.FACTS[2:], False, kinds={"label": "fact"}, layer=5)
    fact_zone["offset"] = list(R.FACTS[:2])
    back_zone = stack(R.BACK[2:], False, kinds={"button": "back"}, layer=6)
    back_zone["offset"] = list(R.BACK[:2])
    scroll = {"$show_background": False, "size": [aw, ah], "anchor_from": "top_left", "anchor_to": "top_left", "offset": [ax, ay], "layer": 5,
              "$scrolling_content": f"{NS}.content", "$allow_scrolling_even_when_content_fits": False, "$scroll_size": [4, "100%"], "$scrolling_pane_size": ["100%", "100%"], "$scroll_bar_left_padding_size": [1, 0],
              "$scroll_bar_right_padding_size": [0, 0], "$scroll_track_image_control": f"{NS}.track", "$scroll_box_mouse_image_control": f"{NS}.thumb"}
    controls = [{"night": image("veil", (1280, 800), 1, anchor_from="center", anchor_to="center")},
                *wisps(),
                {"book": {**image("book", (R.W, R.H), 4), "controls": []}},
                {"ribbon": {**image("ribbon", (14, 34), 6), **anchor(R.SPINE - 7, R.H - 34)}},
                {"tabs": tab_zone},
                {"cover": {**cover(), "layer": 6}}, {"print": {**framed(True), "layer": 6}}, {"still": {**framed(False), "layer": 6}},
                {"portrait": {**portrait(), "layer": 6}}, {"stamp": {**stamped(), "layer": 6}},
                {"heading": {**image("head/01", R.HEAD[2:], 6), **at(R.HEAD), "bindings": titled(view(code("head", HEAD_AT), "#texture"))}},
                {"facts": {**fact_zone, "layer": 7}}, {"back": {**back_zone, "layer": 8}},
                {"scroll@common.scrolling_panel": {**scroll, "layer": 7}},
                {"leaf_right": {**image("leaf_right", R.RIGHT[2:], 80), **anchor(*R.RIGHT[:2]), "size": f"@{NS}.leaf_lift", "bindings": titled(view(MOVES, "#visible"))}},
                {"leaf_left": {**image("leaf_left", R.LEFT[2:], 80), "anchor_from": "top_left", "anchor_to": "top_right", "offset": [R.LEFT[0] + R.LEFT[2], R.LEFT[1]],
                               "size": f"@{NS}.leaf_wait", "alpha": f"@{NS}.leaf_stay", "bindings": titled(view(MOVES, "#visible"))}},
                {"opening": panel((R.W, R.H), [{"flash": image("aura", (30, 30), 1, anchor_from="center", anchor_to="center", size=f"@{NS}.burst", alpha=f"@{NS}.burst_fade")}],
                                  layer=90, bindings=titled(view(has(TITLE, FRESH), "#visible")))},
                {"close@common.button": {**at(R.CLOSE), "layer": 60, "$pressed_button_name": "button.menu_exit", "$button_tts_name": "accessibility.button.close",
                                         "controls": [{s: image("close_default" if s == "default" else "close_hover", R.CLOSE[2:], i + 1)} for i, s in enumerate(("default", "hover", "pressed"))]}}]
    return panel((R.W, R.H), controls, anchor_from="center", anchor_to="center", layer=2)


def wrap(name, across, size, kinds):
    return {name: stack(size, across, kinds=kinds)}


def content():
    w = R.CARD[0]
    body = {"type": "label", "size": [w - 5, "default"], "color": INK, "font_type": "smooth", "font_scale_factor": 0.85, "line_padding": 1, "shadow": False, "text": "#form_text",
            "layer": 2, **anchor(1, 1), "bindings": [{"binding_name": "#form_text"}]}
    parts = [{"words": panel((w, "100%c + 5px"), [{"body": body}], bindings=[{"binding_name": "#form_text"}, view("(not (#form_text = ''))", "#visible")])}]
    parts.append(wrap("hero_zone", False, (w, "100%c"), {"button": "hero"}))
    for k in "123":
        parts.append(wrap(f"tile_zone_{k}", True, (w, "100%c"), {"button": f"tile{k}"}))
    for k in "123":
        parts.append(wrap(f"seal_zone_{k}", True, (w, "100%c"), {"button": f"seal{k}"}))
    parts.append(wrap("row_zone", False, (w, "100%c"), {"label": "row"}))
    parts.append(wrap("card_zone", False, (w, "100%c"), {"button": "card"}))
    parts.append(wrap("act_zone", False, (w, "100%c"), {"button": "act"}))
    parts.append({"foot": panel((w, 1.5), [])})
    return stack((w, "100%c"), False, parts)


def record():
    w, h = R.CARD
    gap = 1.5
    out = {"namespace": NS, "screen": screen(), "content": content(), "none": {"type": "panel", "size": [0, 0]},
           "track": image("track", (3, 1), 3, size=[3, "100%"]), "thumb": image("thumb", (4, 1), 4, size=[4, "100%"])}
    spaced = {"hero": (R.HERO, "_wide", 0), "tile1": (R.TILE, "_tile", 2), "tile2": (R.TILE, "_tile", 2), "tile3": (R.TILE, "_tile", 2)}
    for n, (size, tail, right) in spaced.items():
        out[n] = item(n, (size[0] + right, size[1] + gap), baked(tail, size))
        press = out[n]["controls"][0]["press@common.button"]
        press.update(at((0, 0, *size)))
    for n in ("seal1", "seal2", "seal3"):
        out[n] = item(n, (R.SEAL[0] + 1.5, R.SEAL[1]), seal_faces)
        out[n]["controls"][0]["press@common.button"].update(at((0, 0, *R.SEAL)))
        for f in out[n]["controls"][0]["press@common.button"]["controls"]:
            next(iter(f.values()))["size"] = list(R.SEAL)
    out["card"] = item("card", (w, h + gap - 1), card_faces)
    out["card"]["controls"][0]["press@common.button"].update(at((0, 0, w, h)))
    out["act"] = item("act", (w, 21), act_faces)
    out["act"]["controls"][0]["press@common.button"].update(at((0, 0, w, 20)))
    tw, th = R.TAB
    tabs = {}
    for n, here in (("tab", False), ("here", True)):
        tabs[n] = item(n, (tw, th), tab_faces(here))
    out["tabs"] = panel((tw, th + 1), [{n: {**t, **anchor(0, 0)}} for n, t in tabs.items()],
                        bindings=[each(TEXT), view(f"({has(TEXT, zone('tab'))} or {has(TEXT, zone('here'))})", "#visible")])
    out["back"] = item("back", R.BACK[2:], back_faces)
    out["fact"], out["row"] = fact(), row()
    out.update(anims())
    return out


def host(**screens):
    looks = {"record": (f"book@{NS}.screen", MAGIC), **screens}
    theirs = " and ".join(f"(({TITLE} - '{m}') = {TITLE})" for _, m in looks.values())
    parts = [{"plain": {"type": "panel", "size": [0, 0], "controls": [{"form@server_form.long_form": {}}], "bindings": titled(view(f"({theirs})", "#visible"))}}]
    parts += [{n: {"type": "panel", "size": [0, 0], "controls": [{ref: {}}], "bindings": titled(view(has(TITLE, m), "#visible"))}} for n, (ref, m) in looks.items()]
    return {"namespace": "server_form",
            "main_screen_content": {"type": "panel", "size": [0, 0], "controls": [{"server_form_factory": {"type": "factory", "control_ids": {
                "long_form": "@server_form.jujutsu_host", "custom_form": "@server_form.custom_form"}}}]},
            "jujutsu_host": {"type": "panel", "size": [0, 0], "anchor_from": "center", "anchor_to": "center", "controls": parts}}


def dump(data):
    def tidy(v):
        if isinstance(v, dict):
            return {k: tidy(x) for k, x in v.items()}
        if isinstance(v, (list, tuple)):
            return [tidy(x) for x in v]
        if isinstance(v, float) and v.is_integer():
            return int(v)
        return round(v, 3) if isinstance(v, float) else v

    return json.dumps(tidy(data), indent=1, ensure_ascii=True) + "\n"
