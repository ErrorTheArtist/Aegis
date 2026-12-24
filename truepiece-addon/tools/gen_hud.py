#!/usr/bin/env python3
import argparse
import json
import math
import re

from PIL import Image, ImageDraw

from tp_kit import BP, RP, save, wjson

TEX = "textures/ui/truepiece/hud"
HUD = RP / "textures" / "ui" / "truepiece" / "hud"
UI = RP / "ui"
LAYOUT_JS = BP / "scripts" / "hud_layout.js"

MARKER = "tphud"
PAD = "~"
VERSION = "1"
FIELDS = [
    ("v", 1), ("show", 1),
    ("hp", 2), ("hpt", 2), ("hpc", 1), ("low", 1), ("abs", 1), ("hpx", 9),
    ("en", 2), ("enb", 2), ("ent", 2), ("enc", 1), ("enk", 1), ("enx", 9),
    ("fd", 2), ("sat", 2), ("fdc", 1), ("fdx", 2),
    ("lv", 3), ("xp", 2), ("lvf", 1), ("ar", 2),
]

BAR_W, BAR_H = 90, 9
FILL_W, FILL_H = 79, 7
FOOD_STEPS = 20
RING_STEPS = 40
BADGE_W, BADGE_H = 23, 19

EDGE = (16, 10, 6)
BRASS = (204, 158, 70)
BRASS_L = (244, 210, 132)
BRASS_D = (112, 76, 30)
GOLD = (255, 214, 92)
GOLD_L = (255, 244, 190)
NAVY_T = (8, 12, 20)
NAVY_B = (22, 32, 50)
STEEL = (196, 204, 214)
STEEL_L = (236, 240, 246)
STEEL_D = (98, 106, 120)
SLATE = (30, 36, 48)
SLATE_L = (54, 62, 80)

CELL = {
    "hp": ((70, 18, 22), (34, 8, 10)),
    "en": ((14, 44, 76), (6, 20, 38)),
    "fd": ((70, 42, 16), (34, 20, 8)),
}

ICONS = {
    "heart": (
        [".LL..MM.",
         "LWLMMMMD",
         "LLMMMMMD",
         "MMMMMMMD",
         ".MMMMMD.",
         "..MMMD..",
         "...MD..."],
        {"W": (255, 228, 228), "L": (255, 122, 128), "M": (228, 40, 54), "D": (134, 14, 26)},
    ),
    "bolt": (
        ["....WMD.",
         "...WMD..",
         "..WMD...",
         ".WWWMMD.",
         "...WMD..",
         "..WMD...",
         ".WD....."],
        {"W": (236, 252, 255), "M": (96, 206, 255), "D": (26, 108, 196)},
    ),
    "meat": (
        ["....LMM.",
         "...LMMMD",
         "...MMMMD",
         "..LMMMD.",
         ".BBDD...",
         "BBB.....",
         ".B......"],
        {"L": (240, 156, 98), "M": (198, 98, 46), "D": (118, 52, 20), "B": (244, 236, 214)},
    ),
}

COLORS = {
    "hp_n": (1.0, 0.27, 0.31),
    "hp_p": (0.52, 0.86, 0.26),
    "hp_w": (0.42, 0.38, 0.46),
    "hp_t": (1.0, 0.93, 0.8),
    "en_n": (0.3, 0.78, 1.0),
    "en_d": (0.42, 0.5, 0.66),
    "en_t": (0.82, 0.95, 1.0),
    "en_y": (0.9, 0.98, 1.0),
    "en_x": (1.0, 0.3, 0.3),
    "fd_n": (1.0, 0.62, 0.24),
    "fd_h": (0.62, 0.72, 0.22),
    "fd_s": (1.0, 0.86, 0.32),
}
TEXT = {"bar": (1.0, 1.0, 1.0), "lv": (1.0, 0.89, 0.55), "ar": (1.0, 1.0, 1.0)}

LAYOUTS = {
    "desktop": {"parent": "centered_gui_elements_at_bottom_middle", "dx": 0},
    "touch": {"parent": "centered_gui_elements_at_bottom_middle_touch", "dx": 10},
    "pocket": {"parent": "not_centered_gui_elements"},
}


def offsets():
    out = {}
    at = len(MARKER)
    for name, width in FIELDS:
        out[name] = (at, width)
        at += width
    return out, at


OFF, LENGTH = offsets()
NUMS = ("hp", "hpt", "en", "enb", "ent", "fd", "sat", "xp")
SRC = "#preserved_text"


def fld(name, src=SRC):
    k, w = OFF[name]
    return f"('%.{w}s' * ({src} - ('%.{k}s' * {src})))"


def eq(name, value, src=SRC):
    return f"({fld(name, src)} = '{value}')"


def ne(name, value):
    return f"(not ({fld(name)} = '{value}'))"


def both(*conds):
    return "(" + " and ".join(conds) + ")"


def showing(src=SRC):
    return both(eq("v", VERSION, src), eq("show", "1", src))


SHOW = showing()
VANILLA = {"heart_renderer": "#show_survival_ui", "hunger_renderer": "#show_survival_ui", "armor_renderer": "#is_armor_visible"}


def step_tex(folder, name):
    return f"('{TEX}/{folder}/' + {fld(name)})"


def text_of(name):
    return f"({fld(name)} - '{PAD}')"


def rgba(c, a=255):
    return tuple(c[:3]) + (a,)


def lerp(a, b, t):
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


def grey(v, a=255):
    g = max(0, min(255, int(round(v * 255))))
    return (g, g, g, a)


def bar_frame(kind, icon, mirror):
    img = Image.new("RGBA", (BAR_W, BAR_H), (0, 0, 0, 0))
    px = img.load()
    for y in range(BAR_H):
        for x in range(BAR_W):
            if (x in (0, BAR_W - 1)) and (y in (0, BAR_H - 1)):
                continue
            if y == 0:
                c = BRASS_L
            elif y == BAR_H - 1:
                c = BRASS_D
            elif x in (0, BAR_W - 1):
                c = lerp(BRASS_L, BRASS_D, y / (BAR_H - 1))
            else:
                c = None
            if c:
                px[x, y] = rgba(c)
    top, bottom = CELL[kind]
    cell = range(BAR_W - 9, BAR_W - 1) if mirror else range(1, 9)
    divider = BAR_W - 10 if mirror else 9
    fill = range(1, BAR_W - 10) if mirror else range(10, BAR_W - 1)
    for y in range(1, BAR_H - 1):
        t = (y - 1) / (BAR_H - 3)
        for x in cell:
            px[x, y] = rgba(lerp(top, bottom, t))
        px[divider, y] = rgba(lerp(BRASS, BRASS_D, t))
        for x in fill:
            c = lerp(NAVY_T, NAVY_B, t)
            if (x + y) % 4 == 0:
                c = lerp(c, (40, 56, 80), 0.25)
            px[x, y] = rgba(c)
    rows, pal = ICONS[icon]
    x0 = cell.start
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch != ".":
                px[x0 + i, 1 + j] = rgba(pal[ch])
    for x, y in ((1, 1), (BAR_W - 2, 1), (1, BAR_H - 2), (BAR_W - 2, BAR_H - 2)):
        r, g, b, a = px[x, y]
        px[x, y] = (r * 3 // 4, g * 3 // 4, b * 3 // 4, a)
    return img


def gloss(mirror):
    img = Image.new("RGBA", (FILL_W, FILL_H), (0, 0, 0, 0))
    px = img.load()
    for x in range(FILL_W):
        px[x, 0] = (255, 255, 255, 86)
        px[x, 1] = (255, 255, 255, 30)
        px[x, FILL_H - 2] = (0, 0, 0, 30)
        px[x, FILL_H - 1] = (0, 0, 0, 66)
    for i in range(1, 10):
        x = round(FILL_W * i / 10) - 1
        for y in range(1, FILL_H - 1):
            px[x, y] = (0, 0, 0, 52)
    return img.transpose(Image.FLIP_LEFT_RIGHT) if mirror else img


ROW_SHADE = [0.92, 0.88, 0.85, 0.82, 0.78, 0.72, 0.64]


def fill_frame(width, mirror, rows=range(FILL_H), shades=ROW_SHADE):
    img = Image.new("RGBA", (FILL_W, FILL_H), (0, 0, 0, 0))
    px = img.load()
    for i in range(width):
        x = FILL_W - 1 - i if mirror else i
        lead = i == width - 1
        for y in rows:
            v = shades[y]
            if (x + y) % 3 == 0:
                v *= 0.93
            if lead:
                v = min(1.0, v * 1.25)
            px[x, y] = grey(v)
    return img


def outline(color, inner_alpha):
    img = Image.new("RGBA", (BAR_W, BAR_H), (0, 0, 0, 0))
    px = img.load()
    for y in range(BAR_H):
        for x in range(BAR_W):
            corner = (x in (0, BAR_W - 1)) and (y in (0, BAR_H - 1))
            if corner:
                continue
            if x in (0, BAR_W - 1) or y in (0, BAR_H - 1):
                px[x, y] = rgba(color)
            elif x in (1, BAR_W - 2) or y in (1, BAR_H - 2):
                px[x, y] = rgba(color, inner_alpha)
    return img


def badge_mask():
    img = Image.new("L", (BADGE_W, BADGE_H), 0)
    ImageDraw.Draw(img).rounded_rectangle((0, 0, BADGE_W - 1, BADGE_H - 1), 6, fill=255)
    return img


def badge_layers():
    outer = badge_mask().load()
    rim = Image.new("L", (BADGE_W, BADGE_H), 0)
    ImageDraw.Draw(rim).rounded_rectangle((1, 1, BADGE_W - 2, BADGE_H - 2), 5, fill=255)
    core = Image.new("L", (BADGE_W, BADGE_H), 0)
    ImageDraw.Draw(core).rounded_rectangle((3, 3, BADGE_W - 4, BADGE_H - 4), 3, fill=255)
    return outer, rim.load(), core.load()


def ring_pixels():
    _, rim, core = badge_layers()
    cx, cy = (BADGE_W - 1) / 2, (BADGE_H - 1) / 2
    out = []
    for y in range(BADGE_H):
        for x in range(BADGE_W):
            if rim[x, y] and not core[x, y]:
                ang = math.atan2(x - cx, cy - y) % (2 * math.pi)
                out.append((ang, x, y))
    out.sort()
    return out


def level_badge():
    outer, rim, core = badge_layers()
    img = Image.new("RGBA", (BADGE_W, BADGE_H), (0, 0, 0, 0))
    px = img.load()
    for y in range(BADGE_H):
        t = y / (BADGE_H - 1)
        for x in range(BADGE_W):
            if not outer[x, y]:
                continue
            if core[x, y]:
                c = lerp(lerp(NAVY_B, (40, 58, 88), 0.5), NAVY_T, t)
                if (x + y) % 4 == 0:
                    c = lerp(c, (60, 80, 110), 0.2)
            elif rim[x, y]:
                c = lerp(BRASS_D, (70, 46, 18), t)
            else:
                c = EDGE
            px[x, y] = rgba(c)
    return img


def ring_frame(k):
    img = Image.new("RGBA", (BADGE_W, BADGE_H), (0, 0, 0, 0))
    px = img.load()
    pts = ring_pixels()
    lit = 2 * math.pi * k / RING_STEPS
    for ang, x, y in pts:
        if k > 0 and ang <= lit + 1e-9:
            front = abs(ang - lit) < 0.35 and k < RING_STEPS
            px[x, y] = rgba(GOLD_L if front else lerp(GOLD, BRASS_L, 0.35 if (x + y) % 2 else 0.0))
    return img


def level_flash():
    _, rim, core = badge_layers()
    img = Image.new("RGBA", (BADGE_W, BADGE_H), (0, 0, 0, 0))
    px = img.load()
    for y in range(BADGE_H):
        for x in range(BADGE_W):
            if rim[x, y] and not core[x, y]:
                px[x, y] = rgba(GOLD_L, 230)
            elif core[x, y]:
                px[x, y] = rgba(GOLD, 60)
    return img


SHIELD = [
    "..#######..",
    ".#########.",
    ".#########.",
    ".#########.",
    ".#########.",
    "..#######..",
    "...#####...",
    "....###....",
    ".....#.....",
]


def armor_badge():
    outer, rim, core = badge_layers()
    img = Image.new("RGBA", (BADGE_W, BADGE_H), (0, 0, 0, 0))
    px = img.load()
    for y in range(BADGE_H):
        t = y / (BADGE_H - 1)
        for x in range(BADGE_W):
            if not outer[x, y]:
                continue
            if core[x, y]:
                c = lerp(SLATE_L, SLATE, t)
            elif rim[x, y]:
                c = lerp(STEEL_L, STEEL_D, t)
            else:
                c = EDGE
            px[x, y] = rgba(c)
    x0 = (BADGE_W - len(SHIELD[0])) // 2
    y0 = (BADGE_H - len(SHIELD)) // 2
    for j, row in enumerate(SHIELD):
        for i, ch in enumerate(row):
            if ch == "#":
                c = px[x0 + i, y0 + j]
                px[x0 + i, y0 + j] = rgba(lerp(c, STEEL_D, 0.55))
    return img


def textures():
    out = {
        "hp_frame": bar_frame("hp", "heart", False),
        "en_frame": bar_frame("en", "bolt", False),
        "fd_frame": bar_frame("fd", "meat", True),
        "gloss": gloss(False),
        "gloss_food": gloss(True),
        "low": outline((255, 64, 64), 96),
        "absorb": outline(GOLD, 80),
        "lv_badge": level_badge(),
        "lv_flash": level_flash(),
        "ar_badge": armor_badge(),
    }
    for k in range(FILL_W + 1):
        out[f"bar/{k:02d}"] = fill_frame(k, False)
    for n in range(FOOD_STEPS + 1):
        w = round(n * FILL_W / FOOD_STEPS)
        out[f"food/{n:02d}"] = fill_frame(w, True)
        out[f"sat/{n:02d}"] = fill_frame(w, True, rows=range(FILL_H - 2, FILL_H), shades=[0] * (FILL_H - 2) + [1.0, 0.8])
    for k in range(RING_STEPS + 1):
        out[f"ring/{k:02d}"] = ring_frame(k)
    return out


def image(name, rect, texture, layer, visible, color=None, alpha=None, pulse=False):
    return dict(kind="image", name=name, rect=rect, texture=texture, layer=layer, visible=visible, color=color, alpha=alpha, pulse=pulse)


def label(name, rect, field, color, visible):
    return dict(kind="label", name=name, rect=rect, field=field, color=color, visible=visible, layer=8)


FULL = (0, 0, BAR_W, BAR_H)
FILL_L = (10, 1, FILL_W, FILL_H)
FILL_R = (1, 1, FILL_W, FILL_H)
TEXT_L = (10, 1, FILL_W, 8)
TEXT_R = (1, 1, FILL_W, 8)
BADGE = (0, 0, BADGE_W, BADGE_H)
BADGE_TEXT = (0, 6, BADGE_W, 8)


def groups():
    hp = [
        image("hp_frame", FULL, f"{TEX}/hp_frame", 1, SHOW),
        image("hp_trail", FILL_L, ("bar", "hpt"), 2, SHOW, COLORS["hp_t"], 0.75),
    ]
    for tint in "npw":
        hp.append(image(f"hp_fill_{tint}", FILL_L, ("bar", "hp"), 3, both(SHOW, eq("hpc", tint)), COLORS[f"hp_{tint}"]))
    hp += [
        image("hp_gloss", FILL_L, f"{TEX}/gloss", 5, SHOW),
        image("hp_absorb", FULL, f"{TEX}/absorb", 6, both(SHOW, eq("abs", "1"))),
        image("hp_low", FULL, f"{TEX}/low", 7, both(SHOW, eq("low", "1")), pulse=True),
        label("hp_text", TEXT_L, "hpx", TEXT["bar"], SHOW),
    ]
    en = [
        image("en_frame", FULL, f"{TEX}/en_frame", 1, SHOW),
        image("en_trail", FILL_L, ("bar", "ent"), 2, SHOW, COLORS["en_t"], 0.7),
        image("en_cost_y", FILL_L, ("bar", "en"), 3, both(SHOW, eq("enk", "y")), COLORS["en_y"], pulse=True),
        image("en_cost_x", FILL_L, ("bar", "en"), 3, both(SHOW, eq("enk", "x")), COLORS["en_x"], pulse=True),
    ]
    for tint in "nd":
        en.append(image(f"en_fill_{tint}", FILL_L, ("bar", "enb"), 4, both(SHOW, eq("enc", tint)), COLORS[f"en_{tint}"]))
    en += [
        image("en_gloss", FILL_L, f"{TEX}/gloss", 5, SHOW),
        label("en_text", TEXT_L, "enx", TEXT["bar"], SHOW),
    ]
    fd = [image("fd_frame", FULL, f"{TEX}/fd_frame", 1, SHOW)]
    for tint in "nh":
        fd.append(image(f"fd_fill_{tint}", FILL_R, ("food", "fd"), 3, both(SHOW, eq("fdc", tint)), COLORS[f"fd_{tint}"]))
    fd += [
        image("fd_sat", FILL_R, ("sat", "sat"), 4, SHOW, COLORS["fd_s"]),
        image("fd_gloss", FILL_R, f"{TEX}/gloss_food", 5, SHOW),
        label("fd_text", TEXT_R, "fdx", TEXT["bar"], SHOW),
    ]
    lv = [
        image("lv_badge", BADGE, f"{TEX}/lv_badge", 1, SHOW),
        image("lv_ring", BADGE, ("ring", "xp"), 2, SHOW),
        image("lv_flash", BADGE, f"{TEX}/lv_flash", 3, both(SHOW, eq("lvf", "1")), pulse=True),
        label("lv_text", BADGE_TEXT, "lv", TEXT["lv"], SHOW),
    ]
    armored = both(SHOW, ne("ar", PAD * 2))
    ar = [
        image("ar_badge", BADGE, f"{TEX}/ar_badge", 1, armored),
        label("ar_text", BADGE_TEXT, "ar", TEXT["ar"], armored),
    ]
    return {"hp": (hp, BAR_W), "en": (en, BAR_W), "fd": (fd, BAR_W), "lv": (lv, BADGE_W), "ar": (ar, BADGE_W)}


def placement(layout):
    if layout == "pocket":
        return {
            "lv": ("top_left", 2, 2),
            "hp": ("top_left", 27, 2),
            "en": ("top_left", 27, 12),
            "fd": ("top_right", -2, 2),
            "ar": ("top_right", -94, 2),
        }
    dx = LAYOUTS[layout]["dx"]
    return {
        "lv": ("bottom_left", -26 + dx, -50),
        "en": ("bottom_left", -1 + dx, -50),
        "hp": ("bottom_left", -1 + dx, -40),
        "fd": ("bottom_left", 91 + dx, -40),
        "ar": ("bottom_left", 183 + dx, -50),
    }


def element_offset(anchor, gx, gy, gw, rect):
    x, y, w, h = rect
    if anchor == "bottom_left":
        return [gx + x, gy + y + h]
    if anchor == "top_left":
        return [gx + x, gy + y]
    return [gx - (gw - x - w), gy + y]


def view(expr, target):
    return {"binding_type": "view", "source_control_name": "tp_data", "resolve_sibling_scope": True, "source_property_name": expr, "target_property_name": target}


def control(el, anchor, offset):
    x, y, w, h = el["rect"]
    c = {"anchor_from": anchor, "anchor_to": anchor, "offset": offset, "size": [w, h], "layer": el["layer"]}
    binds = [view(el["visible"], "#visible")]
    if el["kind"] == "image":
        c["type"] = "image"
        tex = el["texture"]
        if isinstance(tex, tuple):
            c["texture"] = f"{TEX}/{tex[0]}/00"
            binds.append(view(step_tex(*tex), "#texture"))
        else:
            c["texture"] = tex
        if el["color"]:
            c["color"] = [round(v, 3) for v in el["color"]]
        if el["pulse"]:
            c["alpha"] = "@truepiece_hud.pulse_in"
        elif el["alpha"] is not None:
            c["alpha"] = el["alpha"]
    else:
        c.update({"type": "label", "text": "#text", "color": [round(v, 3) for v in el["color"]], "shadow": True, "localize": False, "text_alignment": "center"})
        binds.append(view(text_of(el["field"]), "#text"))
    c["bindings"] = binds
    return {el["name"]: c}


def instance(layout):
    controls = [{"tp_data@truepiece_hud.data": {}}]
    place = placement(layout)
    for key, (els, gw) in groups().items():
        anchor, gx, gy = place[key]
        for el in els:
            controls.append(control(el, anchor, element_offset(anchor, gx, gy, gw, el["rect"])))
    return {"type": "panel", "size": ["100%", "100%"], "layer": 2, "controls": controls}


def data_control():
    title = "#hud_title_text_string"
    return {
        "type": "panel",
        "size": [0, 0],
        "property_bag": {SRC: ""},
        "bindings": [
            {"binding_name": title},
            {"binding_name": title, "binding_name_override": SRC, "binding_condition": "visibility_changed"},
            {"binding_type": "view", "source_property_name": f"(not ({title} = {SRC}) and not (({title} - '{MARKER}') = {title}))", "target_property_name": "#visible"},
        ],
    }


def hud_ui():
    ui = {"namespace": "truepiece_hud", "data": data_control()}
    ui["pulse_in"] = {"anim_type": "alpha", "easing": "in_sine", "duration": 0.45, "from": 0.3, "to": 1.0, "next": "@truepiece_hud.pulse_out"}
    ui["pulse_out"] = {"anim_type": "alpha", "easing": "out_sine", "duration": 0.45, "from": 1.0, "to": 0.3, "next": "@truepiece_hud.pulse_in"}
    for layout in LAYOUTS:
        ui[layout] = instance(layout)
    return ui


def hide_marked(prop):
    return {"binding_type": "view", "source_property_name": f"(({prop} - '{MARKER}') = {prop})", "target_property_name": "#visible"}


def screen_ui():
    title = "#hud_title_text_string"
    glob = {"binding_name": title, "binding_type": "global"}
    out = {"namespace": "hud"}
    for layout, spec in LAYOUTS.items():
        added = [{"tp_vanilla@truepiece_hud.data": {}}, {f"truepiece_hud_{layout}@truepiece_hud.{layout}": {}}]
        out[spec["parent"]] = {"modifications": [{"array_name": "controls", "operation": "insert_back", "value": added}]}
    for renderer, flag in VANILLA.items():
        out[renderer] = {
            "property_bag": {"#tp_text": ""},
            "modifications": [{"array_name": "bindings", "operation": "insert_back", "value": [
                {"binding_name": flag},
                {"binding_type": "view", "source_control_name": "tp_vanilla", "resolve_sibling_scope": True, "source_property_name": SRC, "target_property_name": "#tp_text"},
                {"binding_type": "view", "source_property_name": f"({flag} and not {showing('#tp_text')})", "target_property_name": "#visible"},
            ]}],
        }
    out["hud_title_text/title_frame/title"] = {"modifications": [{"array_name": "bindings", "operation": "insert_back", "value": [hide_marked("#text")]}]}
    out["hud_title_text/subtitle_frame/subtitle"] = {"modifications": [{"array_name": "bindings", "operation": "insert_back", "value": [glob, hide_marked(title)]}]}
    out["hud_title_text/title_frame/title_background"] = {"bindings": [glob, hide_marked(title)]}
    out["hud_title_text/subtitle_frame/subtitle_background"] = {"bindings": [glob, hide_marked(title)]}
    return out


def layout_js():
    data = {"marker": MARKER, "pad": PAD, "version": VERSION, "fields": FIELDS, "nums": NUMS, "fill": FILL_W, "food": FOOD_STEPS, "ring": RING_STEPS, "length": LENGTH}
    return "export const HUD = " + json.dumps(data, separators=(",", ":")) + ";\n"


def write():
    for name, img in textures().items():
        save(img, HUD / f"{name}.png")
    wjson(UI / "_ui_defs.json", {"ui_defs": ["ui/truepiece_hud.json"]})
    wjson(UI / "truepiece_hud.json", hud_ui())
    wjson(UI / "hud_screen.json", screen_ui())
    LAYOUT_JS.write_text(layout_js())


TOKEN = re.compile(r"\s*(?:(\()|(\))|('(?:[^']*)')|(#[a-z_]+)|(-?\d+(?:\.\d+)?)|(and\b|or\b|not\b)|([=+\-*/<>]))")


def tokens(expr):
    out = []
    i = 0
    while i < len(expr):
        if expr[i].isspace():
            i += 1
            continue
        m = TOKEN.match(expr, i)
        if not m or m.end() == i:
            raise ValueError(f"bad expression near {expr[i:i + 20]!r}")
        for kind, val in zip(("(", ")", "str", "prop", "num", "word", "op"), m.groups()):
            if val is not None:
                out.append((kind, val))
                break
        i = m.end()
    return out


class Eval:
    def __init__(self, expr, props):
        self.t = tokens(expr)
        self.i = 0
        self.props = props

    def peek(self):
        return self.t[self.i] if self.i < len(self.t) else (None, None)

    def take(self):
        tok = self.peek()
        self.i += 1
        return tok

    def run(self):
        v = self.or_()
        if self.i != len(self.t):
            raise ValueError("trailing tokens")
        return v

    def or_(self):
        v = self.and_()
        while self.peek() == ("word", "or"):
            self.take()
            r = self.and_()
            v = bool(v) or bool(r)
        return v

    def and_(self):
        v = self.not_()
        while self.peek() == ("word", "and"):
            self.take()
            r = self.not_()
            v = bool(v) and bool(r)
        return v

    def not_(self):
        if self.peek() == ("word", "not"):
            self.take()
            return not self.not_()
        return self.cmp()

    def cmp(self):
        v = self.add()
        if self.peek() == ("op", "="):
            self.take()
            return v == self.add()
        return v

    def add(self):
        v = self.mul()
        while self.peek()[0] == "op" and self.peek()[1] in "+-":
            op = self.take()[1]
            r = self.mul()
            if op == "+":
                v = str(v) + str(r) if isinstance(v, str) or isinstance(r, str) else v + r
            else:
                if isinstance(v, str):
                    v = v.replace(r, "") if r else v
                else:
                    v = v - r
        return v

    def mul(self):
        v = self.atom()
        while self.peek() == ("op", "*"):
            self.take()
            r = self.atom()
            m = re.fullmatch(r"%\.(\d+)s", v) if isinstance(v, str) else None
            if not m:
                raise ValueError("only format slicing is used")
            v = r.encode()[: int(m.group(1))].decode(errors="ignore")
        return v

    def atom(self):
        kind, val = self.take()
        if kind == "(":
            v = self.or_()
            if self.take()[0] != ")":
                raise ValueError("missing )")
            return v
        if kind == "str":
            return val[1:-1]
        if kind == "prop":
            return self.props[val]
        if kind == "num":
            return float(val)
        raise ValueError(f"unexpected {val!r}")


def evaluate(expr, props):
    return Eval(expr, props).run()


def sample(**kw):
    vals = {"v": VERSION, "show": "1", "hp": "79", "hpt": "79", "hpc": "n", "low": "0", "abs": "0", "hpx": "100/100",
            "en": "79", "enb": "79", "ent": "79", "enc": "n", "enk": "n", "enx": "100/100",
            "fd": "20", "sat": "10", "fdc": "n", "fdx": "20", "lv": "1", "xp": "00", "lvf": "0", "ar": ""}
    vals.update(kw)
    out = MARKER
    for name, width in FIELDS:
        v = str(vals[name])
        out += v.rjust(width, "0") if name in NUMS else v.ljust(width, PAD)[:width]
    assert len(out) == LENGTH
    return out


GLYPHS = {
    "0": ["01110", "10001", "10011", "10101", "11001", "10001", "01110"],
    "1": ["00100", "01100", "00100", "00100", "00100", "00100", "11111"],
    "2": ["01110", "10001", "00001", "00110", "01000", "10000", "11111"],
    "3": ["01110", "10001", "00001", "00110", "00001", "10001", "01110"],
    "4": ["00011", "00101", "01001", "10001", "11111", "00001", "00001"],
    "5": ["11111", "10000", "11110", "00001", "00001", "10001", "01110"],
    "6": ["00110", "01000", "10000", "11110", "10001", "10001", "01110"],
    "7": ["11111", "10001", "00010", "00100", "00100", "00100", "00100"],
    "8": ["01110", "10001", "10001", "01110", "10001", "10001", "01110"],
    "9": ["01110", "10001", "10001", "01111", "00001", "00010", "01100"],
    "/": ["00001", "00010", "00010", "00100", "01000", "01000", "10000"],
}


def draw_text(img, text, box, color):
    x, y, w, h = box
    width = sum(6 for _ in text) - 1
    cx = x + (w - width) // 2
    rgb = tuple(int(c * 255) for c in color)
    shadow = tuple(int(c * 255 * 0.25) for c in color)
    for off, col in (((1, 1), shadow), ((0, 0), rgb)):
        px = cx + off[0]
        for ch in text:
            g = GLYPHS.get(ch)
            if g:
                for j, row in enumerate(g):
                    for i, bit in enumerate(row):
                        if bit == "1":
                            xx, yy = px + i, y + j + off[1]
                            if 0 <= xx < img.width and 0 <= yy < img.height:
                                img.putpixel((xx, yy), col + (255,))
            px += 6


def tinted(tex, color, alpha):
    img = tex.copy()
    if color:
        r, g, b, a = img.split()
        r = r.point(lambda v: int(v * color[0]))
        g = g.point(lambda v: int(v * color[1]))
        b = b.point(lambda v: int(v * color[2]))
        img = Image.merge("RGBA", (r, g, b, a))
    if alpha is not None and alpha < 1:
        a = img.getchannel("A").point(lambda v: int(v * alpha))
        img.putalpha(a)
    return img


def anchor_point(anchor, w, h):
    return {"bottom_left": (0, h), "top_left": (0, 0), "top_right": (w, 0)}[anchor]


def render_instance(screen, layout, data, origin, size, missing):
    ui = hud_ui()[layout]
    props = {SRC: data}
    px0, py0 = origin
    pw, ph = size
    drawn = []
    for entry in ui["controls"]:
        (name, c), = entry.items()
        if name.startswith("tp_data"):
            continue
        binds = {b["target_property_name"]: evaluate(b["source_property_name"], props) for b in c["bindings"]}
        if not binds.get("#visible"):
            continue
        ax, ay = anchor_point(c["anchor_from"], pw, ph)
        w, h = c["size"]
        ox, oy = c["offset"]
        if c["anchor_from"] == "bottom_left":
            x, y = px0 + ax + ox, py0 + ay + oy - h
        elif c["anchor_from"] == "top_left":
            x, y = px0 + ax + ox, py0 + ay + oy
        else:
            x, y = px0 + ax + ox - w, py0 + ay + oy
        drawn.append((c["layer"], len(drawn), name, c, binds, x, y))
    for layer, _, name, c, binds, x, y in sorted(drawn):
        if c["type"] == "image":
            path = binds.get("#texture", c["texture"])
            f = RP / f"{path}.png"
            if not f.exists():
                missing.add(path)
                continue
            alpha = c.get("alpha")
            alpha = 1.0 if isinstance(alpha, str) else alpha
            img = tinted(Image.open(f).convert("RGBA"), c.get("color"), alpha)
            screen.alpha_composite(img, (x, y))
        else:
            draw_text(screen, binds["#text"], (x, y, *c["size"]), c["color"])


def mock_screen(w, h, sky=True):
    img = Image.new("RGBA", (w, h))
    d = ImageDraw.Draw(img)
    for y in range(h):
        t = y / h
        c = (int(120 + 60 * t), int(170 + 40 * t), int(230 - 20 * t)) if sky else (int(70 + 40 * t), int(110 + 30 * t), int(60 + 10 * t))
        d.line([(0, y), (w, y)], fill=c + (255,))
    d.rectangle((0, int(h * 0.62), w, h), fill=(88, 140, 64, 255) if sky else (40, 40, 44, 255))
    return img


def mock_hotbar(img, cx, bottom):
    d = ImageDraw.Draw(img)
    x0 = cx - 91
    d.rectangle((x0, bottom - 22, x0 + 181, bottom - 1), fill=(28, 28, 28, 220), outline=(10, 10, 10, 255))
    for i in range(9):
        d.rectangle((x0 + 1 + i * 20, bottom - 21, x0 + 20 + i * 20, bottom - 2), outline=(120, 120, 120, 255))
    d.rectangle((x0, bottom - 29, x0 + 181, bottom - 25), fill=(20, 50, 20, 255))
    d.rectangle((x0, bottom - 29, x0 + 120, bottom - 25), fill=(120, 220, 60, 255))


STATES = [
    ("full health", dict(hpx="100/100", enx="100/100", lv="1", xp="06")),
    ("hit, trail", dict(hp="41", hpt="66", hpx="512/980", en="60", enb="60", ent="70", enx="745/980", fd="14", sat="03", fdx="14", lv="87", xp="23", ar="15")),
    ("poison, low", dict(hp="15", hpt="15", hpc="p", low="1", hpx="210/1100", en="20", enb="20", ent="20", enx="280/1100", fd="06", sat="00", fdc="h", fdx="6", lv="100", xp="40", ar="20")),
    ("skill cost", dict(hp="79", hpt="79", hpx="640/640", en="55", enb="38", ent="55", enk="y", enx="450/640", fd="18", sat="18", fdx="18", lv="55", xp="31", lvf="1", ar="8")),
    ("not enough", dict(hp="62", hpt="62", abs="1", hpx="420/530", en="12", enb="00", ent="12", enk="x", enc="d", enx="80/530", fd="09", sat="02", fdx="9", lv="44", xp="12", ar="")),
]


def preview(path, scale=4):
    missing = set()
    panels = []
    for layout in LAYOUTS:
        for i, (title, st) in enumerate(STATES):
            data = sample(**st)
            if layout == "pocket":
                w, h = 330, 40
                img = mock_screen(w, h, sky=i % 2 == 0)
                render_instance(img, layout, data, (0, 0), (w, h), missing)
            else:
                w, h = 260, 64
                img = mock_screen(w, h, sky=i % 2 == 0)
                cx = w // 2
                pw = 180 if layout == "desktop" else 200
                mock_hotbar(img, cx, h)
                render_instance(img, layout, data, (cx - pw // 2, h - 50), (pw, 50), missing)
            panels.append(img.resize((img.width * scale, img.height * scale), Image.NEAREST))
    cols = len(STATES)
    rows = len(LAYOUTS)
    cw = max(p.width for p in panels)
    ch = max(p.height for p in panels)
    sheet = Image.new("RGBA", (cw * cols + 8 * (cols + 1), ch * rows + 8 * (rows + 1)), (20, 20, 24, 255))
    for k, p in enumerate(panels):
        r, c = divmod(k, cols)
        sheet.alpha_composite(p, (8 + c * (cw + 8), 8 + r * (ch + 8)))
    sheet.save(path)
    if missing:
        raise SystemExit(f"missing textures: {sorted(missing)}")
    print(f"wrote {path}")


def check():
    ui = hud_ui()
    data = sample()
    props = {SRC: data}
    count = 0
    for layout in LAYOUTS:
        for entry in ui[layout]["controls"]:
            (name, c), = entry.items()
            for b in c.get("bindings", []):
                if b.get("binding_type") == "view" and b.get("source_control_name") == "tp_data":
                    evaluate(b["source_property_name"], props)
                    count += 1
    screen = screen_ui()
    for renderer, flag in VANILLA.items():
        expr = screen[renderer]["modifications"][0]["value"][2]["source_property_name"]
        for text, want in ((data, False), (sample(show="0"), True), ("", True), ("other title", True)):
            got = evaluate(expr, {"#tp_text": text, flag: True})
            if got != want:
                raise SystemExit(f"{renderer} shows={got} for {text!r}")
        count += 1
    for k, (start, width) in OFF.items():
        got = evaluate(fld(k), props)
        want = data[start:start + width]
        if got != want:
            raise SystemExit(f"field {k}: {got!r} != {want!r}")
    print(f"{count} bindings evaluate; {len(FIELDS)} fields read back")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    a = ap.parse_args()
    write()
    check()
    if a.preview:
        preview(a.preview)


if __name__ == "__main__":
    main()
