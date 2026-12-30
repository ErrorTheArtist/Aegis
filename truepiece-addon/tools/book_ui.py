import json

import book_plan as P

NS = "truepiece_book"
TEX = P.FOLDER
TEXT = "#form_button_text"
ICON = "#form_button_texture"
WHERE = "#form_button_texture_file_system"
TITLE = "#title_text"
BODY = "#form_text"
FORM = "form_buttons"
INK = [0.216, 0.114, 0.055]
CREAM = [0.98, 0.91, 0.76]
SOFT = [0.90, 0.81, 0.64]
TURN = 0.15
LEAF_R = (205, 13, 176, 212)
LEAF_L = (19, 13, 178, 212)
STAND = 38


def view(expr, target="#visible"):
    return {"binding_type": "view", "source_property_name": expr, "target_property_name": target}


def each(name, to=None):
    out = {"binding_name": name, "binding_type": "collection", "binding_collection_name": FORM}
    if to:
        out["binding_name_override"] = to
    return out


def lacks(prop, token):
    return f"(({prop} - {token}) = {prop})"


def has(prop, token):
    return f"(not {lacks(prop, token)})"


def titled(code, shown=True):
    return {"$mark": code, "bindings": [{"binding_name": TITLE}, view((has if shown else lacks)(TITLE, "$mark"))]}


def unless(part):
    return titled(P.hide(part), False)


def corner(x, y):
    return {"anchor_from": "top_left", "anchor_to": "top_left", "offset": [x, y]}


def box(rect):
    return {**corner(*rect[:2]), "size": list(rect[2:])}


def image(name, size, layer=1, **kw):
    return {"type": "image", "texture": f"{TEX}/{name}", "size": list(size), "layer": layer, "bilinear": True, **kw}


def bound(size, layer=1, **kw):
    return {**image("fix/none", size, layer, **kw), "bindings": [each(ICON, "#texture"), each(WHERE, "#texture_file_system")]}


def panel(size, controls=(), **kw):
    return {"type": "panel", "size": list(size), **({"controls": list(controls)} if controls else {}), **kw}


def label(rect, text, color, scale=0.85, align="left", layer=3, **kw):
    x, y, w, h = rect
    return {"type": "label", **corner(x, y), "size": [w, h], "text": text, "color": color, "font_type": "smooth", "font_scale_factor": scale, "text_alignment": align, "shadow": False, "localize": False,
            "layer": layer, **kw}


def one_line(rect, *a, **kw):
    return label(rect, *a, max_size=[rect[2], rect[3]], **kw)


def after(n, prop=TEXT):
    return f"({prop} - ('%.{n}s' * {prop}))"


def before(n, prop=TEXT):
    return f"('%.{n}s' * {prop})"


def pressable(size, glow, press, over, act="button.form_button_click"):
    return {"size": list(size), "$pressed_button_name": act, "$button_tts_name": TEXT, "sound_name": "item.book.page_turn", "sound_volume": 1.0, "sound_pitch": 1.0,
            "$button_bindings": [each(TEXT), {"binding_type": "collection_details", "binding_collection_name": FORM}],
            "controls": [{"default": panel(size)}, {"hover": image(glow, size, 6)}, {"pressed": image(press, size, 6)}, *over]}


def slot(index, rect, name):
    return {"type": "stack_panel", "orientation": "horizontal", **box(rect), "collection_name": FORM, "controls": [{f"it@{NS}.{name}": {"collection_index": index}}]}


def note(rect, n, color=SOFT, scale=0.76):
    return {**one_line(rect, "#text", color, scale), "bindings": [each(TEXT), view(after(n), "#text")]}


def sign(state):
    word = P.STATES[state]
    return {state: image(f"over_{state}", P.ROW, 2, bindings=[each(TEXT), view(has(TEXT, f"'{word}'"))])}


def painted():
    w, h = P.ROW
    row = pressable(P.ROW, "glow_row", "press_row", [{"art": bound(P.ROW, 1)}, *(sign(s) for s in P.STATES), {"note": note(P.NOTE_AT, P.NAME + 1)}])
    return panel(P.ROW, [{"press@common.button": {**row, **corner(0, 0)}}], **corner(0, 0), bindings=[each(ICON), view(has(ICON, f"'{P.DRAWN}'"))])


def plain():
    x, y, w, h = P.PLAIN_AT
    row = pressable(P.ROW, "glow_row", "press_row", [{"art": image("plain", P.ROW, 1)}, {"icon": {**bound(P.ICON_AT[2:], 2), **corner(*P.ICON_AT[:2])}},
                                                     {"words": {**label((x, y, w, h), TEXT, CREAM, 0.84, max_size=[w, h]), "line_padding": 0.6, "bindings": [each(TEXT)]}}])
    return panel(P.ROW, [{"press@common.button": {**row, **corner(0, 0)}}], **corner(0, 0), bindings=[each(ICON), view(lacks(ICON, f"'{P.DRAWN}'"))])


def entry():
    return panel((P.ROW[0], P.PITCH), [{"painted": painted()}, {"plain": plain()}], bindings=[each(ICON), view(lacks(ICON, f"'{P.FIXED}'"))])


def content():
    w = P.ROW[0]
    text = label((2, 1, P.TEXT_W, "default"), BODY, INK, 0.88, line_padding=1.4)
    return {"type": "stack_panel", "orientation": "vertical", "size": [w, "100%c"], **corner(0, 0), "controls": [
        {"words": panel((w, "100%c + 4px"), [{"body": text}])},
        {"rows": {"type": "stack_panel", "orientation": "vertical", "size": [w, "100%c"], "collection_name": FORM,
                  "factory": {"name": "buttons", "control_ids": {"button": f"@{NS}.entry", "label": f"@{NS}.nothing", "header": f"@{NS}.nothing", "divider": f"@{NS}.nothing"}},
                  "bindings": [{"binding_name": "#form_button_contents", "binding_name_override": "#collection_length"}]}},
        {"foot": panel((w, 3))}]}


def tile(size, glow, press, at=None):
    over = [{"art": bound(size, 1)}]
    if at:
        over.append({"note": note(at, P.NAME + 1, SOFT, 0.66)})
    return pressable(size, glow, press, over)


def cover():
    x, y, w, h = P.WINDOW
    model = {"type": "custom", "renderer": "live_player_renderer", "property_bag": {"#look_at_cursor": True}, "layer": 4, "anchor_from": "center", "anchor_to": "center"}
    parts = [{"poster": {**image("poster", P.POSTER[2:], 1), **corner(*P.POSTER[:2])}},
             {"captain": panel((STAND, STAND), [{"model": model}], **corner(x + w * 0.36 - STAND / 2, y + h / 2 - 17 - STAND / 2), layer=2)},
             {"who": {**one_line(P.WHO, "#text", INK, 1.1, "center"), "bindings": [{"binding_name": BODY}, view(before(P.NAME, BODY), "#text")]}},
             {"about": {**label((*P.ABOUT[:3], "default"), "#text", INK, 0.82, "center"), "line_padding": 1.2, "bindings": [{"binding_name": BODY}, view(after(P.NAME + 1, BODY), "#text")]}},
             {"heading": {**image("heading", P.HEADING[2:], 1), **corner(*P.HEADING[:2])}},
             {"flourish": {**image("flourish", P.WIDE, 1), **corner(*P.tile_at(P.TILES.index("admin"))[:2])}}]
    for i, name in enumerate(P.TILES):
        if name == "admin":
            parts.append({"tile_admin": panel(P.CANVAS, [{"spot": slot(i, P.tile_at(i), "wide")}], **corner(0, 0), layer=2, **unless("admin"))})
        else:
            parts.append({f"tile_{name}": {**slot(i, P.tile_at(i), "tile"), "layer": 2}})
    return panel(P.CANVAS, parts, layer=2, **titled(P.mark(P.MAGIC, P.COVER)))


def spread():
    ax, ay, aw, ah = P.AREA
    s = P.SLOTS
    facts = [{f"fact{k}": slot(s["facts"] + k, (*P.FACT_AT[k], *P.FACT), "fact")} for k in range(P.FACTS)]
    scroll = {**box(P.AREA), "layer": 3, "$show_background": False, "$scrolling_content": f"{NS}.content", "$allow_scrolling_even_when_content_fits": False, "$scroll_size": [5, "100%"],
              "$scrolling_pane_size": ["100%", "100%"], "$scroll_bar_left_padding_size": [1, 0], "$scroll_bar_right_padding_size": [0, 0], "$scroll_track_image_control": f"{NS}.rail",
              "$scroll_box_mouse_image_control": f"{NS}.knob"}
    name = {**one_line(P.NAMED_AT, TITLE, [1.0, 0.95, 0.82], 1.25, "center", 4), "shadow": True}
    parts = [{"plate": {**slot(s["plate"], P.PLATE, "plate"), "layer": 1}}, {"frame": {**image("frame", P.FRAME[2:], 2), **corner(*P.FRAME[:2])}},
             {"named": panel(P.CANVAS, [{"name": name}], **corner(0, 0), layer=1, **unless("name"))},
             {"facts": panel(P.CANVAS, facts, **corner(0, 0), layer=2, **unless("facts"))},
             {"bar": panel(P.CANVAS, [{"spot": slot(s["bar"], P.BAR, "bar")}], **corner(0, 0), layer=2, **unless("bar"))},
             {"act": panel(P.CANVAS, [{"spot": slot(s["act"], P.ACT, "act")}], **corner(0, 0), layer=2, **unless("act"))},
             {"back": {**slot(s["back"], P.BACK, "back"), "layer": 2}}, {"scroll@common.scrolling_panel": scroll}]
    return panel(P.CANVAS, parts, layer=2, **titled(P.mark(P.MAGIC, P.SPREAD)))


def leaf(rect, size, alpha, hinge):
    x, y, w, h = rect
    side = {"anchor_from": "top_left", "anchor_to": f"top_{hinge}", "offset": [x if hinge == "left" else x + w, y]}
    return {**image("open", (w, h), 1), **side, "uv": [x * P.T, y * P.T], "uv_size": [w * P.T, h * P.T], "size": f"@{NS}.{size}", "alpha": f"@{NS}.{alpha}"}


def turning():
    ahead = [{"lift": leaf(LEAF_R, "lift_r", "lifted", "left")}, {"lay": leaf(LEAF_L, "wait_l", "laid", "right")}]
    behind = [{"lift": leaf(LEAF_L, "lift_l", "lifted", "right")}, {"lay": leaf(LEAF_R, "wait_r", "laid", "left")}]
    return [{"ahead": panel(P.CANVAS, ahead, layer=30, **unless("ahead"))}, {"behind": panel(P.CANVAS, behind, layer=30, **unless("behind"))}]


def moves():
    out = {"lifted": {"anim_type": "alpha", "duration": TURN, "from": 1.0, "to": 1.0, "next": f"@{NS}.gone"},
           "gone": {"anim_type": "alpha", "duration": 0.02, "from": 0.0, "to": 0.0},
           "laid": {"anim_type": "alpha", "duration": TURN * 2, "from": 1.0, "to": 1.0, "next": f"@{NS}.fade"},
           "fade": {"anim_type": "alpha", "duration": 0.12, "easing": "out_quad", "from": 1.0, "to": 0.0, "next": f"@{NS}.gone"},
           "lamp_up": {"anim_type": "alpha", "duration": 2.3, "easing": "in_out_sine", "from": 0.25, "to": 0.85, "next": f"@{NS}.lamp_down"},
           "lamp_down": {"anim_type": "alpha", "duration": 1.7, "easing": "in_out_sine", "from": 0.85, "to": 0.25, "next": f"@{NS}.lamp_up"}}
    for k, (_, _, w, h) in (("r", LEAF_R), ("l", LEAF_L)):
        out[f"lift_{k}"] = {"anim_type": "size", "duration": TURN, "easing": "in_quad", "from": [w, h], "to": [0, h]}
        out[f"wait_{k}"] = {"anim_type": "size", "duration": TURN, "from": [0, h], "to": [0, h], "next": f"@{NS}.lay_{k}"}
        out[f"lay_{k}"] = {"anim_type": "size", "duration": TURN, "easing": "out_quad", "from": [0, h], "to": [w, h]}
    return out


def shut(rect):
    size = rect[2:]
    return {"close@common.button": {**box(rect), "layer": 40, "$pressed_button_name": "button.menu_exit", "$button_tts_name": "accessibility.button.close",
                                    "controls": [{"default": image("close", size, 1)}, {"hover": image("close_hover", size, 1)}, {"pressed": image("close_hover", size, 1)}]}}


def screen():
    parts = [{"book": image("open", P.CANVAS, 1)}, {"cover": cover()}, {"spread": spread()}, {"lamp": image("lamp", P.CANVAS, 1, alpha=f"@{NS}.lamp_up")}, *turning(), shut(P.CLOSE)]
    return panel(P.CANVAS, parts, anchor_from="center", anchor_to="center", layer=2, **titled(P.mark(P.MAGIC)))


def desk():
    w, h = P.BOARD
    x, y, fw, fh = P.FORM
    name = {**one_line((30, 13, w - 60, 12), TITLE, [1.0, 0.88, 0.60], 1.1, "center", 2), "shadow": True}
    parts = [{"wood": image("desk", P.BOARD, 1)}, {"name": name}, {"form": panel((fw, fh), [{"fields@server_form.custom_form_panel": {}}], **corner(x, y), layer=2)}, shut((w - 26, 4, 23, 23))]
    return panel(P.BOARD, parts, anchor_from="center", anchor_to="center", layer=2, **titled(P.mark(P.MAGIC)))


def book():
    out = {"namespace": NS, "screen": screen(), "desk": desk(), "content": content(), "entry": entry(), "nothing": {"type": "panel", "size": [0, 0]}}
    out["plate"] = bound(P.PLATE[2:], 1)
    out["bar"] = panel(P.BAR[2:], [{"art": bound(P.BAR[2:], 1)}, {"words": {**one_line((4, 1.4, P.BAR[2] - 8, 9), TEXT, [1.0, 0.95, 0.84], 0.72, "center"), "shadow": True, "bindings": [each(TEXT)]}}])
    out["fact"] = panel(P.FACT, [{"art": bound(P.FACT, 1)}, {"value": note(P.VALUE_AT, P.NAME + 1, INK, 0.84)}])
    out["back@common.button"] = pressable(P.BACK[2:], "glow_back", "press_back", [{"art": bound(P.BACK[2:], 1)}])
    out["act@common.button"] = pressable(P.ACT[2:], "glow_act", "press_act", [{"art": bound(P.ACT[2:], 1)}])
    out["tile@common.button"] = tile(P.TILE, "glow_tile", "press_tile", P.TILE_NOTE)
    out["wide@common.button"] = tile(P.WIDE, "glow_wide", "press_wide")
    out["rail"] = image("rail", (5, "100%"), 1)
    out["knob"] = image("knob", (5, "100%"), 2)
    out.update(moves())
    return out


def forms():
    look = {"$title_panel": "common_dialogs.standard_title_label", "$title_size": ["100% - 15px", 10], "$title_max_size": ["100% - 15px", 10], "size": [225, 200], "$text_name": "#title_text",
            "$title_text_binding_type": "none", "layer": 2}
    other = titled(P.mark(P.MAGIC), False)
    out = {"namespace": "server_form"}
    for kind, ours in (("long_form", "screen"), ("custom_form", "desk")):
        name = f"truepiece_plain_{kind}"
        out[kind] = {"type": "panel", "size": [0, 0], "controls": [{f"plain@server_form.{name}": {}}, {f"book@{NS}.{ours}": {}}]}
        out[f"{name}@common_dialogs.main_panel_no_buttons"] = {**look, "$child_control": f"server_form.{kind}_panel", **other}
    return out


def dump(data):
    def tidy(v):
        if isinstance(v, dict):
            return {k: tidy(x) for k, x in v.items()}
        if isinstance(v, (list, tuple)):
            return [tidy(x) for x in v]
        if isinstance(v, float):
            return int(v) if v.is_integer() else round(v, 3)
        return v

    return json.dumps(tidy(data), indent=1, ensure_ascii=True) + "\n"
