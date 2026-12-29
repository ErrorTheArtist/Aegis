import hud_plan as Q

NS = "jujutsu_hud"
TEX = "textures/ui/jujutsu/hud"
TITLE = "#hud_title_text_string"
SRC = "#preserved_text"
DATA = "jj_data"
FLAGS = ("#hud_visible_centered", "#hud_visible_centered_touch", "#hud_visible_not_centered")
CREAM = [1.0, 0.94, 0.80]
WHITE = [1.0, 1.0, 1.0]
GONE = ("heart_renderer", "hunger_renderer", "armor_renderer")
GROUPS = {"centered_gui_elements": True, "centered_gui_elements_at_bottom_middle": False, "centered_gui_elements_at_bottom_middle_touch": False, "not_centered_gui_elements": True}
DOLL = (15, 15)
POCKET_PAD = 32


def tidy(v):
    return int(v) if float(v).is_integer() else round(v, 3)


def fld(name, src=SRC):
    at, wide = Q.OFF[name]
    return f"('%.{wide}s' * ({src} - ('%.{at}s' * {src})))"


def eq(name, value, src=SRC):
    return f"({fld(name, src)} = '{value}')"


def both(*conds):
    return "(" + " and ".join(conds) + ")"


def showing(src=SRC):
    return both(eq("v", Q.VERSION, src), eq("show", "1", src))


def words(name):
    return f"({fld(name)} - '{Q.PAD}')"



def view(expr, target, source=DATA):
    return {"binding_type": "view", "source_control_name": source, "resolve_sibling_scope": True, "source_property_name": expr, "target_property_name": target}


def at(x, y):
    return {"anchor_from": "top_left", "anchor_to": "top_left", "offset": [tidy(x), tidy(y)]}


def image(tex, box, layer, when=None, **more):
    x, y, w, h = box
    c = {"type": "image", "texture": f"{TEX}/{tex}", **at(x, y), "size": [tidy(w), tidy(h)], "layer": layer, "bilinear": True, **more}
    if when:
        c["bindings"] = [view(when, "#visible")]
    return c


def pick(folder, name, box, layer, when=None, **more):
    c = image(f"{folder}/00", box, layer, when, **more)
    c.setdefault("bindings", []).append(view(f"('{TEX}/{folder}/' + {fld(name)})", "#texture"))
    return c


def reel(tex, box, layer, anim, when=None, frame=None, **more):
    size = frame or [tidy(box[2] * Q.S), tidy(box[3] * Q.S)]
    return image(tex, box, layer, when, uv=f"@{NS}.{anim}", uv_size=size, disable_anim_fast_forward=True, **more)


def label(expr, box, color, scale=1.0, align="center", layer=12, when=None):
    x, y, w, h = box
    c = {"type": "label", "text": "#text", **at(x, y), "size": [tidy(w), tidy(h)], "color": color, "shadow": True, "localize": False, "text_alignment": align, "layer": layer, "bindings": [view(expr, "#text")]}
    if scale != 1.0:
        c["font_scale_factor"] = scale
    if when:
        c["bindings"].append(view(when, "#visible"))
    return c


def middle(cx, cy, w, h=None):
    h = h or w
    return (cx - w / 2, cy - h / 2, w, h)


def data():
    return {"type": "panel", "size": [0, 0], "property_bag": {SRC: ""}, "bindings": [
        {"binding_name": TITLE},
        {"binding_name": TITLE, "binding_name_override": SRC, "binding_condition": "visibility_changed"},
        {"binding_type": "view", "source_property_name": f"(not ({TITLE} = {SRC}) and not (({TITLE} - '{Q.MARKER}') = {TITLE}))", "target_property_name": "#visible"}]}


def path(which):
    return eq("path", which)


def controls():
    sealed = eq("ces", "s")
    out = []

    def add(name, c):
        out.append({name: c})

    fire = middle(Q.CREST[0], Q.CREST[1] - 1.5, *Q.FIRE)
    frame = [256, 256]
    for which, tex in (("s", "fire_sorcerer"), ("c", "fire_curse")):
        c = reel("back", fire, 0, "fire", both(path(which), f"(not {sealed})"), frame, alpha=0.85)
        c["texture"] = f"textures/ui/jujutsu/path/{tex}"
        add(f"fire_{which}", c)
    full = (0, 0, Q.W, Q.H)
    add("back", image("back", full, 1))
    for which, tex in (("n", "blood"), ("p", "venom"), ("w", "ash")):
        add(f"hp_{which}", reel(tex, Q.HP, 2, "ooze", eq("hpc", which)))
    for which, tex in (("s", "azure"), ("c", "violet")):
        add(f"ce_{which}", reel(tex, Q.CE, 2, "surge", both(path(which), f"(not {sealed})")))
    for bar, box, tone in (("hp", Q.HP, [1.0, 0.86, 0.70]), ("ce", Q.CE, [0.86, 0.93, 1.0])):
        add(f"{bar}_lost", pick("cover", bar, box, 3, color=tone))
        add(f"{bar}_empty", pick("cover", f"{bar}t", box, 4, color=[0.075, 0.045, 0.085]))
    face = middle(*Q.CREST, Q.FACE * 2)
    for which in "scn":
        add(f"crest_{which}", image(f"crest_{which}", face, 3, path(which)))
    add("ring", pick("ring", "xp", middle(*Q.CREST, 44), 4))
    add("front", image("front", full, 5))
    x, y, w, h = Q.CE
    add("sealed", image("sealed", (x - 4, y - 5, w + 8, 18), 6, sealed))
    for which, tex in (("n", "amber"), ("h", "venom")):
        add(f"fd_{which}", reel(tex, Q.FD, 2, "ooze", eq("fdc", which), [Q.HP[2] * Q.S, Q.HP[3] * Q.S]))
    add("fd_empty", pick("cover", "fd", Q.FD, 4, color=[0.075, 0.045, 0.085]))
    add("meal", image("meal", Q.MEAL, 6))
    add("fed", image("fed", full, 6, eq("fed", "1"), alpha=f"@{NS}.breathe"))
    armed = f"(not ({fld('ar')} = '{Q.PAD * 2}'))"
    add("plate", image("plate", Q.ARMOR, 6, armed))
    for which in "sc":
        add(f"full_{which}", image(f"brim_{which}", full, 6, both(path(which), eq("ces", "b")), alpha=f"@{NS}.breathe"))
    add("golden", image("golden", full, 7, eq("abs", "1"), alpha=f"@{NS}.breathe"))
    add("low", image("low", full, 7, eq("low", "1"), alpha=f"@{NS}.throb"))
    x, y = Q.CE[:2]
    add("flash", reel("flash", (x - 8, y - 9, Q.CE[2] + 18, 26), 9, "strike", eq("ces", "f")))
    x, y, w, h = Q.HP
    add("hp_text", label(words("hpx"), (x + 15, y + 0.4, w - 24, 9), WHITE, 0.95))
    x, y, w, h = Q.CE
    dry = eq("ces", "l")
    add("ce_text", label(words("cex"), (x + 14, y + 0.2, w - 22, 9), WHITE, 0.88, when=both(f"(not {sealed})", f"(not {dry})")))
    add("ce_dry", label(words("cex"), (x + 14, y + 0.2, w - 22, 9), [1.0, 0.42, 0.36], 0.88, when=dry))
    x, y, w, h = Q.FD
    add("fd_text", label(words("fdx"), (x + 5, y + 0.2, w - 14, 8), WHITE, 0.8))
    x, y, w, h = Q.LEVEL
    add("level", label(words("lv"), (x, y + 0.9, w, 9), CREAM))
    add("armor", label(words("ar"), Q.ARMOR_TEXT, CREAM, 0.95, "left", when=armed))
    return out


def shown(expr, *names):
    return [{"binding_name": n, "binding_type": "global", "binding_condition": "always"} for n in names] + [{"binding_type": "view", "source_property_name": expr, "target_property_name": "#visible"}]


def hud():
    show = {"live": {"type": "panel", "size": [Q.W, Q.H], "controls": [{f"{DATA}@{NS}.data": {}}, *controls()], "bindings": [view(showing(), "#visible")]}}
    return {"type": "panel", "anchor_from": "top_left", "anchor_to": "top_left", "offset": list(Q.SPOT), "size": [Q.W, Q.H], "layer": 2,
            "controls": [{f"{DATA}@{NS}.data": {}}, show], "bindings": shown("(" + " or ".join(FLAGS) + ")", *FLAGS)}


def bagged(rest, *binds):
    return {**rest, "property_bag": {"#jj_text": ""}, "bindings": [*binds]}


def gap(height, name, when):
    kind = "global" if name in FLAGS else None
    b = {"binding_name": name, "binding_condition": "always", **({"binding_type": kind} if kind else {})}
    return bagged({"type": "panel", "size": ["100%", height]}, b, view(SRC, "#jj_text"),
                  {"binding_type": "view", "source_property_name": f"({showing('#jj_text')} and {when})", "target_property_name": "#visible"})


def credit():
    w, h = Q.CREDIT
    return {"type": "panel", "anchor_from": "top_right", "anchor_to": "top_right", "offset": list(Q.CREDIT_SPOT), "size": [w, h], "layer": 3,
            "controls": [{"plaque": image("credit", (0, 0, w, h), 1)}, {"glow": image("credit_glow", (0, 0, w, h), 2, alpha=f"@{NS}.breathe")}]}


def film():
    bars = []
    for side in ("top", "bottom"):
        c = {"type": "image", "texture": f"{TEX}/film/ink", "size": ["100%", f"{Q.BAR}%"], "anchor_from": f"{side}_middle", "anchor_to": f"{side}_middle", "layer": 1}
        words_ = []
        if side == "bottom":
            for code, name in Q.FILM.items():
                if name:
                    _, w, h = Q.TITLES[name]
                    spot = {"anchor_from": "right_middle", "anchor_to": "right_middle", "offset": [-10, 0]} if name == "hint" else {}
                    words_.append({name: {"type": "image", "texture": f"{TEX}/film/{name}", "size": [w, h], **spot, "layer": 1, "bilinear": True, "alpha": f"@{NS}.appear", "disable_anim_fast_forward": True, "bindings": [view(eq("film", code), "#visible")]}})
        if words_:
            c["controls"] = [{f"{DATA}@{NS}.data": {}}, *words_]
        bars.append({side: c})
    return {"type": "panel", "size": ["100%", "100%"], "layer": 1, "controls": [{f"{DATA}@{NS}.data": {}}, {"bars": {
        "type": "panel", "size": ["100%", "100%"], "bindings": [view(f"({eq('v', Q.VERSION)} and (not {eq('film', 'n')}) and (not {eq('film', Q.PAD)}))", "#visible")], "controls": bars}}]}


def flips(frames, step, fps):
    return {"anim_type": "flip_book", "initial_uv": [0, 0], "frame_count": frames, "frame_step": tidy(step), "fps": fps, "easing": "linear"}


def pulse(out, name, low, high, secs):
    out[name] = {"anim_type": "alpha", "easing": "in_out_sine", "duration": secs, "from": low, "to": high, "next": f"@{NS}.{name}_back"}
    out[f"{name}_back"] = {"anim_type": "alpha", "easing": "in_out_sine", "duration": secs, "from": high, "to": low, "next": f"@{NS}.{name}"}


def library():
    out = {"namespace": NS, "data": data()}
    pulse(out, "breathe", 0.25, 0.9, 1.1)
    pulse(out, "throb", 0.15, 1.0, 0.4)
    out["fire"] = flips(16, 256, 14)
    out["ooze"] = flips(Q.FLOW, Q.HP[2] * Q.S, 6)
    out["surge"] = flips(Q.FLOW, Q.CE[2] * Q.S, 11)
    out["strike"] = flips(6, (Q.CE[2] + 18) * Q.S, 14)
    out["burn"] = flips(8, Q.HELD * Q.S, 12)
    out["appear"] = {"anim_type": "alpha", "easing": "out_sine", "duration": 0.7, "from": 0, "to": 1}
    out["film"] = film()
    out["hud"] = hud()
    out["credit"] = credit()
    out["gap"] = {"type": "panel", "size": ["100%", Q.BELOW - POCKET_PAD], "bindings": [view(showing(), "#visible")]}
    out["gap_rest"] = gap(POCKET_PAD, FLAGS[2], f"not {FLAGS[2]}")
    out["doll"] = {"type": "panel", "size": [15, 15], "anchor_from": "top_left", "anchor_to": "top_left", "offset": [DOLL[0], DOLL[1] + Q.BELOW], "bindings": [view(showing(), "#visible", "jj_vanilla")],
                   "controls": [{"figure": {"type": "custom", "renderer": "hud_player_renderer", "layer": 1, "bindings": [{"binding_name": "#paper_doll_visible", "binding_name_override": "#visible"}]}}]}
    return out


def insert(where, *controls_, array="controls"):
    return {"modifications": [{"array_name": array, "operation": where, "value": list(controls_)}]}


def unmarked(prop):
    return {"binding_type": "view", "source_property_name": f"(({prop} - '{Q.MARKER}') = {prop})", "target_property_name": "#visible"}


def screen():
    glob = {"binding_name": TITLE, "binding_type": "global"}
    out = {"namespace": "hud"}
    out["root_panel"] = insert("insert_back", {f"jujutsu_film@{NS}.film": {}}, {f"jujutsu_hud@{NS}.hud": {}}, {f"jujutsu_credit@{NS}.credit": {}})
    out["root_panel/chat_stack"] = insert("insert_front", {f"{DATA}@{NS}.data": {}}, {f"jj_gap@{NS}.gap": {}}, {f"jj_gap_rest@{NS}.gap_rest": {}})
    for group, doll in GROUPS.items():
        out[group] = insert("insert_front", {f"jj_vanilla@{NS}.data": {}}, *([{f"jj_doll@{NS}.doll": {}}] if doll else []))
    out["hud_player_renderer"] = {"bindings": [view(f"(not {showing()})", "#visible", "jj_vanilla")]}
    for renderer in GONE:
        out[renderer] = {"ignored": True, "visible": False, "bindings": []}
    for group, x in (("centered_gui_elements_at_bottom_middle", 180), ("centered_gui_elements_at_bottom_middle_touch", 200)):
        for name in ("horse_heart_rend_1", "bubbles_rend_0"):
            out[f"{group}/{name}"] = {"offset": [x, -40]}
    for name, drop in (("horse_heart_rend", 0), ("bubbles_rend_0", 0), ("bubbles_rend_1", 10)):
        out[f"not_centered_gui_elements/{name}"] = {"offset": [-2, Q.AWAY + drop]}
    out["hud_title_text/title_frame/title"] = insert("insert_back", unmarked("#text"), array="bindings")
    out["hud_title_text/subtitle_frame/subtitle"] = insert("insert_back", glob, unmarked(TITLE), array="bindings")
    out["hud_title_text/title_frame/title_background"] = {"bindings": [glob, unmarked(TITLE)]}
    out["hud_title_text/subtitle_frame/subtitle_background"] = {"bindings": [glob, unmarked(TITLE)]}
    out["hotbar_slot_selected_image"] = {"texture": f"{TEX}/held", "bilinear": True, "size": [Q.HELD, Q.HELD], "uv": f"@{NS}.burn", "uv_size": [Q.HELD * Q.S, Q.HELD * Q.S], "disable_anim_fast_forward": True}
    return out
