#!/usr/bin/env python3
import argparse
import json
import math
import re

from PIL import Image, ImageDraw, ImageFont

import hud_art as art
import skill_plan as plan
from tp_kit import BP, RP, save, wjson

TEX = "textures/ui/truepiece/hud"
HUD = RP / "textures" / "ui" / "truepiece" / "hud"
UI = RP / "ui"
SKILLS = "textures/ui/truepiece/skills"
LAYOUT_JS = BP / "scripts" / "hud_layout.js"

MARKER = "tphud"
VERSION = "e"
TAG = MARKER + VERSION
PAD = "~"
LEAD = "§r"
OFF = "o"
NONE = "zz"
BITS = plan.BITS
TINTS = {"hp": "npw", "hpt": "t", "en": "nd", "enk": "yx", "ent": "t", "fd": "nh", "sat": "s"}
ART = {"hp": "hp", "hpt": "hp", "en": "en", "enk": "en", "ent": "en", "fd": "fd", "sat": "sat"}
SHAPE = {"hp": "hp", "en": "en", "fd": "fd", "sat": "fd"}


def bar_of(shape):
    left, right = art.SPANS[shape]
    x1 = art.bar_box(shape)[2]
    span = right - left
    return {"span": span, "bits": [n for n in BITS if n <= span], "cap": True, "end": x1 - right > 1}


BARS = {k: bar_of(SHAPE[ART[k]]) for k in TINTS} | {"mb": {"span": plan.XP_STEPS, "bits": list(BITS), "cap": False, "end": False}}


def parts(kind):
    b = BARS[kind]
    return ["left"] * b["cap"] + [str(n) for n in b["bits"]] + ["tip"] + ["right"] * b["end"]


FIELDS = [
    ("show", 1),
    *((k, len(parts(k))) for k in ("hp", "hpt")), ("low", 1), ("abs", 1), ("hpx", 13),
    *((k, len(parts(k))) for k in ("en", "enk", "ent")), ("enx", 13),
    *((k, len(parts(k))) for k in ("fd", "sat")), ("fdx", 9),
    ("lv", 7), ("xp", 2), ("lvf", 1), ("arm", 1), ("ar", 3),
    *plan.FIELDS,
]
RING_STEPS = 24

SPOT = (2, 2)
SIZE = (art.W, art.H)
BELOW = SPOT[1] + SIZE[1] + 1
POCKET_PAD = 32
DOLL = (15, 15)

COLORS = {
    "hp_n": (0.93, 0.26, 0.26),
    "hp_p": (0.52, 0.86, 0.26),
    "hp_w": (0.44, 0.4, 0.5),
    "hpt_t": (1.0, 0.93, 0.8),
    "en_n": (0.34, 0.73, 1.0),
    "en_d": (0.42, 0.5, 0.66),
    "ent_t": (0.82, 0.95, 1.0),
    "enk_y": (0.92, 0.99, 1.0),
    "enk_x": (1.0, 0.3, 0.3),
    "fd_n": (1.0, 0.62, 0.22),
    "fd_h": (0.62, 0.72, 0.22),
    "sat_s": (1.0, 0.9, 0.4),
}
WHITE = (1.0, 1.0, 1.0)
CREAM = (1.0, 0.92, 0.68)

GROUPS = ("centered_gui_elements", "not_centered_gui_elements")
FLAGS = ("#hud_visible_centered", "#hud_visible_centered_touch", "#hud_visible_not_centered")
POCKET = FLAGS[2]


def offsets():
    out = {}
    at = len(TAG)
    for name, width in FIELDS:
        out[name] = (at, width)
        at += width
    return out, at


PLACE, LENGTH = offsets()
STEPPED = ("xp",)
TEXTS = ("hpx", "enx", "fdx", "lv", "ar", "mm", "mq", "mc", "mw", *(f"c{k}" for k in range(plan.SLOTS)))
NUMBERS = ("ar", "mw", *(f"c{k}" for k in range(plan.SLOTS)))
SRC = "#preserved_text"
LEAD_BAG = "#tp_lead"


def fill(kind, n, letter):
    b = BARS[kind]
    top = b["span"] + b["cap"]
    n = max(0, min(top, round(n)))
    body = max(0, n - b["cap"])
    tip = 0 < body and n < top
    left = body - tip
    on = [n > 0] * b["cap"]
    for v in b["bits"]:
        on.append(left >= v)
        left -= v * on[-1]
    on += [tip] + [n == top] * b["end"]
    return "".join(letter if v else OFF for v in on)


def full(kind):
    return BARS[kind]["span"] + BARS[kind]["cap"]


def step(n):
    n = max(0, min(99, int(n)))
    return chr(97 + n // 10) + chr(97 + n % 10)


def fld(name, at=0, width=None):
    k, w = PLACE[name]
    return f"('%.{width or w}s' * ({SRC} - ('%.{k + at}s' * {SRC})))"


def eq(name, value):
    return f"({fld(name)} = '{value}')"


def bit(name, at, value):
    return f"({fld(name, at, 1)} = '{value}')"


SHOW = eq("show", "y")
HIDDEN = f"(({SRC} - '{TAG}y') = {SRC})"


def text_of(name):
    return f"(({LEAD_BAG} + {fld(name)}) - '{PAD}')"


def textures():
    out = {
        "back": art.back(),
        "glass": art.glass(),
        "front": art.front(),
        "wheel": art.wheel_cut(),
        "wheel_spin": art.spin(),
        "flag": art.flag_strip(),
        "sea": art.sea_strip(),
        "shield": art.crop(art.shield(), art.SHIELD_BOX),
        "low": art.low(),
        "absorb": art.absorb(),
        "flash": art.flash(),
    }
    for name, shape in SHAPE.items():
        for part, img in art.pieces(shape, 2 if name == "sat" else None).items():
            out[f"{name}/{part}"] = img
    for k in range(1, RING_STEPS + 1):
        out[f"ring/{k}"] = art.xp_ring(k, RING_STEPS)
    return out


def rect(box):
    return (box[0], box[1], box[2] - box[0], box[3] - box[1])


def image(name, where, texture, layer, visible, color=None, pulse=False, reel=None, smooth=False):
    return dict(kind="image", name=name, rect=where, texture=texture, layer=layer, visible=visible, color=color, pulse=pulse, reel=reel, smooth=smooth)


def label(name, where, field, color, visible, align="center", layer=12):
    return dict(kind="label", name=name, rect=where, field=field, color=color, visible=visible, layer=layer, align=align)


def meter(name, where, field, layer, folder, tints, alpha=None, pulse=False, smooth=False):
    return dict(kind="meter", name=name, rect=where, field=field, layer=layer, folder=folder, tints=tints, alpha=alpha, pulse=pulse, smooth=smooth)


FULL = (0, 0) + SIZE
HP, EN, FD = (rect(art.bar_box(k)) for k in ("hp", "en", "fd"))
REELS = {
    "flag_wave": (art.FLAG_FRAMES, art.FLAG_FPS),
    "sea_swell": (art.SEA_FRAMES, art.SEA_FPS),
    "wheel_turn": (art.SPIN_FRAMES, art.SPIN_FPS),
}


def tints(field):
    return {t: COLORS[f"{field}_{t}"] for t in TINTS[field]}


def bar(name, where, field, layer, **kw):
    return meter(name, where, field, layer, f"{TEX}/{ART[field]}", tints(field), **kw)


def elements():
    out = [
        image("back", FULL, f"{TEX}/back", 1, SHOW),
        bar("hp_trail", HP, "hpt", 2, alpha=0.8),
        bar("en_trail", EN, "ent", 2, alpha=0.7),
        bar("en_cost", EN, "enk", 3, pulse=True),
        bar("hp_fill", HP, "hp", 3),
        bar("en_fill", EN, "en", 4),
        bar("fd_fill", FD, "fd", 3),
        bar("fd_sat", FD, "sat", 4),
        image("glass", FULL, f"{TEX}/glass", 5, SHOW),
        image("flag", rect(art.FLAG), f"{TEX}/flag", 6, SHOW, reel="flag_wave"),
        image("sea", rect(art.SEA_BOX), f"{TEX}/sea", 6, SHOW, reel="sea_swell"),
        image("front", FULL, f"{TEX}/front", 7, SHOW),
        image("shield", rect(art.SHIELD_BOX), f"{TEX}/shield", 8, eq("arm", "y")),
        image("wheel", rect(art.WHEEL_BOX), f"{TEX}/wheel", 8, eq("lvf", "n")),
        image("wheel_spin", rect(art.WHEEL_BOX), f"{TEX}/wheel_spin", 8, eq("lvf", "y"), reel="wheel_turn"),
    ]
    out += [image(f"xp{k}", rect(art.RING_BOX), f"{TEX}/ring/{k}", 9, eq("xp", step(k))) for k in range(1, RING_STEPS + 1)]
    out += [
        image("absorb", FULL, f"{TEX}/absorb", 10, eq("abs", "y")),
        image("low", FULL, f"{TEX}/low", 11, eq("low", "y"), pulse=True),
        image("flash", FULL, f"{TEX}/flash", 11, eq("lvf", "y"), pulse=True),
        label("lv_text", art.TEXT["lv"], "lv", CREAM, SHOW),
        label("hp_text", art.TEXT["hp"], "hpx", WHITE, SHOW),
        label("en_text", art.TEXT["en"], "enx", WHITE, SHOW),
        label("fd_text", art.TEXT["fd"], "fdx", WHITE, SHOW),
        label("ar_text", art.TEXT["ar"], "ar", WHITE, eq("arm", "y")),
    ]
    return out


COST = (0.62, 0.9, 1.0)
SHORT = (1.0, 0.42, 0.38)
GILT = (1.0, 0.88, 0.56)


def shifted(box, y):
    return (box[0], box[1] + y, box[2], box[3])


def smooth(name, where, texture, layer, visible, **kw):
    return image(name, where, f"{SKILLS}/{texture}", layer, visible, smooth=True, **kw)


def list_elements():
    p = plan
    out = [smooth(f"list_{p.list_name(key)}", (0, 0, p.W, p.ROW_Y + p.PITCH * len(m["skills"])), f"list/{p.list_name(key)}", 1, eq("mh", p.HEADS[key])) for key, m in p.MENU.items()]
    out += [
        meter("mastery_fill", p.XP_BOX, "mb", 2, f"{SKILLS}/xp", {"y": None}, smooth=True),
        label("mastery", p.MASTERY, "mm", WHITE, None, "left", 3),
        label("amount", p.AMOUNT, "mq", WHITE, None, "right", 3),
    ]
    for k in range(p.SLOTS):
        y = p.ROW_Y + p.PITCH * k
        out += [smooth(f"{kind}{k}", (p.ROW_X, y, p.ROW_W, p.ROW_H), f"row_state/{kind}", 2, eq(f"t{k}", p.STATES[kind])) for kind in p.MARKS]
        out.append(label(f"secs{k}", shifted((p.ROW_X + p.SECS[0],) + p.SECS[1:], y), f"c{k}", GILT, eq(f"t{k}", p.STATES["wait"]), layer=3))
    return out


def pick_elements():
    p = plan
    pick = (0, p.GLOW, p.W, p.PICK_H)
    out = [smooth(f"halo_{t}", (0, 0, p.W, p.PICK_H + 2 * p.GLOW), f"halo/{t}", 1, eq("mt", c), pulse=True) for t, c in p.TINT.items()]
    out += [smooth(f"pick_{s}", pick, f"pick/{s}", 2, eq("mp", c)) for s, c in p.PICKS.items()]
    out += [smooth(f"picked_{kind}", pick, f"pick_state/{kind}", 3, eq("ms", p.STATES[kind])) for kind in p.MARKS]
    out += [
        label("pick_secs", shifted(p.PICK_SECS, p.GLOW), "mw", GILT, eq("ms", p.STATES["wait"]), layer=4),
        label("cost", shifted(p.COST, p.GLOW), "mc", COST, eq("me", "y"), "right", 4),
        label("short", shifted(p.COST, p.GLOW), "mc", SHORT, eq("me", "n"), "right", 4),
    ]
    return out


def hint_elements():
    p = plan
    return [smooth(f"hint_{d}", (p.ROW_X, 0, p.ROW_W, p.ROW_H), f"hint/{d}", 1, eq("md", d)) for d in p.HINTS]


def tidy(v):
    return int(v) if float(v).is_integer() else v


def view(expr, target, source="tp_data"):
    return {"binding_type": "view", "source_control_name": source, "resolve_sibling_scope": True, "source_property_name": expr, "target_property_name": target}


DATA = {"tp_data@truepiece_hud.data": {}}


def corner(size, offset=(0, 0), layer=None):
    c = {"anchor_from": "top_left", "anchor_to": "top_left", "offset": [tidy(v) for v in offset], "size": [tidy(v) for v in size]}
    return c | ({} if layer is None else {"layer": layer})


def piece(texture, size, visible, color=None):
    c = {"type": "image", "texture": texture, "size": [tidy(v) for v in size], "keep_ratio": False}
    if color:
        c["color"] = [round(v, 3) for v in color]
    c["bindings"] = [view(visible, "#visible")]
    return c


def meter_control(el):
    x, y, w, h = el["rect"]
    c = {"type": "stack_panel", "orientation": "horizontal", **corner((w, h), (x, y), el["layer"])}
    if el["pulse"]:
        c["alpha"] = "@truepiece_hud.pulse_in"
    elif el["alpha"] is not None:
        c["alpha"] = el["alpha"]
    if "alpha" in c:
        c["propagate_alpha"] = True
    kids = [DATA]
    for at, part in enumerate(parts(el["field"])):
        wide = width_of(el["field"], part)
        for t, color in el["tints"].items():
            kid = piece(f"{el['folder']}/{part}", (wide, h), bit(el["field"], at, t), color)
            if el["smooth"]:
                kid["bilinear"] = True
            kids.append({f"p{part}_{t}": kid})
    return c | {"controls": kids}


def width_of(field, part):
    if part.isdigit():
        return int(part)
    if part == "tip":
        return 1
    shape = SHAPE[ART[field]]
    x0, _, x1, _ = art.bar_box(shape)
    left, right = art.SPANS[shape]
    return left - x0 if part == "left" else x1 - right


def control(el):
    if el["kind"] == "meter":
        return {el["name"]: meter_control(el)}
    x, y, w, h = el["rect"]
    c = corner((w, h), (x, y), el["layer"])
    binds = [view(el["visible"], "#visible")] if el["visible"] else []
    if el["kind"] == "image":
        c |= {"type": "image", "texture": el["texture"]}
        if el["smooth"]:
            c["bilinear"] = True
        if el["color"]:
            c["color"] = [round(v, 3) for v in el["color"]]
        if el["reel"]:
            c["uv_size"] = [tidy(w * art.T), tidy(h * art.T)]
            c["uv"] = f"@truepiece_hud.{el['reel']}"
            c["disable_anim_fast_forward"] = True
        else:
            c["keep_ratio"] = False
        if el["pulse"]:
            c["alpha"] = "@truepiece_hud.pulse_in"
    else:
        c |= {"type": "label", "text": "#text", "color": [round(v, 3) for v in el["color"]], "shadow": True, "localize": False, "text_alignment": el["align"]}
        binds.append(view(text_of(el["field"]), "#text"))
    return {el["name"]: c | {"bindings": binds}}


def spacers(field, unit):
    return [{f"down{n}": {"type": "panel", "size": [1, unit * n], "bindings": [view(bit(field, i, "y"), "#visible")]}} for i, n in enumerate(plan.SPACES)]


def panel():
    return {"type": "panel", **corner(SIZE, SPOT, 2), "controls": [DATA] + [control(el) for el in elements()]}


def held(name, field, y, height, layer, inside):
    box = {"type": "panel", "size": [plan.W, height], "controls": [DATA] + [control(el) for el in inside]}
    return {name: {"type": "stack_panel", "orientation": "vertical", **corner((plan.W, plan.H - y), (0, y), layer), "controls": [DATA, *spacers(field, plan.PITCH), {"box": box}]}}


def menu_panel():
    p = plan
    inside = [DATA] + [control(el) for el in list_elements()]
    inside.append(held("hint", "mn", p.ROW_Y, p.ROW_H, 1, hint_elements()))
    inside.append(held("picked", "mr", p.ROW_Y - p.PICK_UP - p.GLOW, p.PICK_H + 2 * p.GLOW, 4, pick_elements()))
    return {
        "type": "stack_panel",
        "orientation": "horizontal",
        "anchor_from": "top_right",
        "anchor_to": "top_right",
        "offset": [-p.SPOT[0], p.SPOT[1]],
        "size": [p.W + p.DOCK, p.H],
        "layer": 2,
        "controls": [
            DATA,
            {"aside": {"type": "panel", "size": [p.DOCK, 1], "bindings": [view(eq("mi", "k"), "#visible")]}},
            {"list": {"type": "panel", "size": [p.W, p.H], "controls": inside}},
        ],
    }


def data_control():
    title = "#hud_title_text_string"
    return {
        "type": "panel",
        "size": [0, 0],
        "property_bag": {SRC: "", LEAD_BAG: LEAD},
        "bindings": [
            {"binding_name": title},
            {"binding_name": title, "binding_name_override": SRC, "binding_condition": "visibility_changed"},
            {"binding_type": "view", "source_property_name": f"(not ({title} = {SRC}) and not (({title} - '{TAG}') = {title}))", "target_property_name": "#visible"},
        ],
    }


def hud_ui():
    ui = {"namespace": "truepiece_hud", "data": data_control()}
    ui["pulse_in"] = {"anim_type": "alpha", "easing": "in_sine", "duration": 0.45, "from": 0.3, "to": 1.0, "next": "@truepiece_hud.pulse_out"}
    ui["pulse_out"] = {"anim_type": "alpha", "easing": "out_sine", "duration": 0.45, "from": 1.0, "to": 0.3, "next": "@truepiece_hud.pulse_in"}
    wide = {el["reel"]: el["rect"][2] for el in elements() if el["kind"] == "image" and el["reel"]}
    for name, (count, fps) in REELS.items():
        ui[name] = {"anim_type": "flip_book", "initial_uv": [0, 0], "frame_count": count, "frame_step": tidy(wide[name] * art.T), "fps": fps, "easing": "linear"}
    ui["gap"] = {"type": "panel", "size": ["100%", BELOW - POCKET_PAD], "bindings": [view(SHOW, "#visible")]}
    ui["gap_rest"] = {
        "type": "stack_panel",
        "orientation": "vertical",
        "size": ["100%", "100%c"],
        "bindings": [{"binding_name": POCKET, "binding_type": "global", "binding_condition": "always"}, {"binding_type": "view", "source_property_name": f"(not {POCKET})", "target_property_name": "#visible"}],
        "controls": [DATA, {"room": {"type": "panel", "size": ["100%", POCKET_PAD], "bindings": [view(SHOW, "#visible")]}}],
    }
    ui["doll"] = {
        "type": "panel",
        "size": [15, 15],
        "anchor_from": "top_left",
        "anchor_to": "top_left",
        "offset": [DOLL[0], DOLL[1] + BELOW],
        "controls": [{"hud_player": {"type": "custom", "renderer": "hud_player_renderer", "layer": 1, "bindings": [{"binding_name": "#paper_doll_visible", "binding_name_override": "#visible"}]}}],
        "bindings": [view(SHOW, "#visible", "tp_vanilla")],
    }
    ui["hud"] = panel()
    ui["skills"] = menu_panel()
    return ui


def hide_marked(prop):
    return {"binding_type": "view", "source_property_name": f"(({prop} - '{MARKER}') = {prop})", "target_property_name": "#visible"}


def insert(where, *controls):
    return {"modifications": [{"array_name": "controls", "operation": where, "value": list(controls)}]}


def screen_ui():
    title = "#hud_title_text_string"
    glob = {"binding_name": title, "binding_type": "global"}
    out = {
        "namespace": "hud",
        "root_panel": insert("insert_back", {"truepiece_hud@truepiece_hud.hud": {}}, {"truepiece_skills@truepiece_hud.skills": {}}),
        "root_panel/chat_stack": insert("insert_front", {"tp_data@truepiece_hud.data": {}}, {"tp_gap@truepiece_hud.gap": {}}, {"tp_gap_rest@truepiece_hud.gap_rest": {}}),
    }
    for group in GROUPS:
        out[group] = insert("insert_back", {"tp_vanilla@truepiece_hud.data": {}}, {"tp_doll@truepiece_hud.doll": {}})
    out["hud_player_renderer"] = {"bindings": [view(HIDDEN, "#visible", "tp_vanilla")]}
    out["hud_title_text/title_frame/title"] = {"modifications": [{"array_name": "bindings", "operation": "insert_back", "value": [hide_marked("#text")]}]}
    out["hud_title_text/subtitle_frame/subtitle"] = {"modifications": [{"array_name": "bindings", "operation": "insert_back", "value": [glob, hide_marked(title)]}]}
    out["hud_title_text/title_frame/title_background"] = {"bindings": [glob, hide_marked(title)]}
    out["hud_title_text/subtitle_frame/subtitle_background"] = {"bindings": [glob, hide_marked(title)]}
    return out


def layout_js():
    data = {"marker": MARKER, "tag": TAG, "pad": PAD, "fields": FIELDS, "steps": STEPPED, "texts": TEXTS, "bars": BARS, "off": OFF, "none": NONE, "ring": RING_STEPS, "length": LENGTH}
    return "export const HUD = " + json.dumps(data, separators=(",", ":")) + ";\n"


def write():
    want = {f"{name}.png": img for name, img in textures().items()}
    for old in HUD.rglob("*.png"):
        if str(old.relative_to(HUD)) not in want:
            old.unlink()
    for name, img in want.items():
        save(img, HUD / name)
    for folder in sorted(HUD.iterdir()):
        if folder.is_dir() and not any(folder.iterdir()):
            folder.rmdir()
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


class Unsafe(ValueError):
    pass


def safe_text(v, where):
    if isinstance(v, str) and v[:1].isdigit():
        raise Unsafe(f"{where} makes {v[:24]!r}, which the game reads as a number")
    return v


class Eval:
    def __init__(self, expr, props):
        self.t = tokens(expr)
        self.i = 0
        self.props = props
        self.joins = 0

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
        if self.joins > 1:
            raise Unsafe("more than one and/or in one binding")
        return v

    def logic(self, v, r, word):
        if not isinstance(v, bool) or not isinstance(r, bool):
            raise Unsafe(f"{word} between {v!r} and {r!r}")
        self.joins += 1
        return (v or r) if word == "or" else (v and r)

    def or_(self):
        v = self.and_()
        while self.peek() == ("word", "or"):
            self.take()
            v = self.logic(v, self.and_(), "or")
        return v

    def and_(self):
        v = self.not_()
        while self.peek() == ("word", "and"):
            self.take()
            v = self.logic(v, self.not_(), "and")
        return v

    def not_(self):
        if self.peek() == ("word", "not"):
            self.take()
            v = self.not_()
            if not isinstance(v, bool):
                raise Unsafe(f"not of {v!r}")
            return not v
        return self.cmp()

    def cmp(self):
        v = self.add()
        if self.peek() == ("op", "="):
            self.take()
            r = self.add()
            if type(v) is not type(r) or not isinstance(v, (str, bool)):
                raise Unsafe(f"{v!r} = {r!r} compares different kinds")
            return v == r
        return v

    def add(self):
        v = self.mul()
        while self.peek()[0] == "op" and self.peek()[1] in "+-":
            op = self.take()[1]
            r = self.mul()
            if not isinstance(v, str) or not isinstance(r, str):
                raise Unsafe(f"{op} between {v!r} and {r!r}")
            v = safe_text(v + r if op == "+" else v.replace(r, "") if r else v, op)
        return v

    def mul(self):
        v = self.atom()
        while self.peek() == ("op", "*"):
            self.take()
            r = self.atom()
            m = re.fullmatch(r"%\.(\d+)s", v) if isinstance(v, str) else None
            if not m or not isinstance(r, str):
                raise ValueError("only format slicing is used")
            safe_text(r, "a slice")
            v = safe_text(r.encode()[: int(m.group(1))].decode(errors="ignore"), "a slice")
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
        raise Unsafe(f"the number {val} in a binding")


def evaluate(expr, props):
    return Eval(expr, props).run()


def simple(b):
    expr = b["source_property_name"]
    words = [v for k, v in tokens(expr) if k == "word"]
    signs = sum(1 for k, v in tokens(expr) if (k, v) == ("op", "="))
    if b["target_property_name"] not in ("#visible", "#text"):
        raise Unsafe(f"{b['target_property_name']} can't be changed in game")
    if words or signs > 1:
        raise Unsafe("one binding asks more than one question")


def field(name, value, width):
    if name in STEPPED:
        return step(value or 0) if value != NONE else NONE
    text = PAD + str(value) if name in TEXTS else str(value)
    return text.ljust(width, PAD)[:width]


def level(kind, share, letter):
    top = full(kind)
    return fill(kind, 0 if share <= 0 else top if share >= 1 else max(1, min(top - 1, round(share * top))), letter)


def sample(**kw):
    vals = {"show": "y", "hp": (1, "n"), "hpt": (1, "t"), "low": "n", "abs": "n", "hpx": "HP 100/100",
            "en": (1, "n"), "enk": (0, "y"), "ent": (1, "t"), "enx": "EN 100/100",
            "fd": (1, "n"), "sat": (0.5, "s"), "fdx": "Food 20", "lv": "Lv.1", "xp": 0, "lvf": "n", "arm": "n", "ar": "", **CLOSED}
    vals.update(kw)
    if vals["show"] == "n":
        vals.update({k: (0, "n") for k in BARS if k != "mb"}, low="n", abs="n", lvf=OFF, arm="n", xp=0)
    if vals["ar"] and "arm" not in kw:
        vals["arm"] = "y"
    if vals["lvf"] == "y":
        vals["xp"] = NONE
    out = TAG + "".join(level(name, *vals[name]) if name in BARS else field(name, vals[name], width) for name, width in FIELDS)
    assert len(out) == LENGTH
    return out


CLOSED = {"mh": NONE, "mp": NONE, "mr": plan.spaces(0), "mn": plan.spaces(0), "md": OFF, "mi": OFF, "mt": OFF, "ms": OFF, "mw": "", "me": OFF, "mc": "", "mm": "", "mq": "", "mb": (0, "y"),
          **{f"t{k}": OFF for k in range(plan.SLOTS)}, **{f"c{k}": "" for k in range(plan.SLOTS)}}


def listed(key, picked, device="k", hint=False, level=1, mastery="Mas. 1", amount="Next 36", share=0.0, waits={}, active=(), cost="EN 50", enough=True):
    m = plan.MENU[key]
    states, secs = [], []
    for sid, need in m["skills"].items():
        kind = "active" if sid in active else "locked" if need > level else "wait" if sid in waits else "ready"
        states.append(plan.STATES[kind])
        secs.append(waits[sid] if kind == "wait" else "")
    out = CLOSED | {"mh": plan.HEADS[key], "mp": plan.PICKS[list(m["skills"])[picked]], "mr": plan.spaces(picked), "mn": plan.spaces(len(m["skills"])), "md": device if hint else OFF,
                    "mi": "t" if device == "t" else "k", "mt": plan.TINT[m["theme"]], "ms": states[picked], "mw": secs[picked], "me": "y" if enough else "n", "mc": cost,
                    "mm": mastery, "mq": amount, "mb": (share, "y")}
    return out | {f"t{k}": v for k, v in enumerate(states)} | {f"c{k}": v for k, v in enumerate(secs)}


GLYPHS = {
    "0": ["01110", "10001", "10011", "10101", "11001", "10001", "01110"],
    "1": ["00100", "01100", "00100", "00100", "00100", "00100", "11111"],
    "2": ["01110", "10001", "00001", "00110", "01000", "10001", "11111"],
    "3": ["01110", "10001", "00001", "00110", "00001", "10001", "01110"],
    "4": ["00011", "00101", "01001", "10001", "11111", "00001", "00001"],
    "5": ["11111", "10000", "11110", "00001", "00001", "10001", "01110"],
    "6": ["00110", "01000", "10000", "11110", "10001", "10001", "01110"],
    "7": ["11111", "10001", "00001", "00010", "00100", "00100", "00100"],
    "8": ["01110", "10001", "10001", "01110", "10001", "10001", "01110"],
    "9": ["01110", "10001", "10001", "01111", "00001", "00010", "01100"],
    "/": ["00001", "00010", "00010", "00100", "01000", "01000", "10000"],
    "H": ["10001", "10001", "11111", "10001", "10001", "10001", "10001"],
    "P": ["11110", "10001", "11110", "10000", "10000", "10000", "10000"],
    "E": ["11111", "10000", "11100", "10000", "10000", "10000", "11111"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "F": ["11111", "10000", "11100", "10000", "10000", "10000", "10000"],
    "G": ["01111", "10000", "10011", "10001", "10001", "10001", "01110"],
    "d": ["00001", "00001", "01101", "10011", "10001", "10001", "01111"],
    "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    "v": ["00000", "00000", "10001", "10001", "10001", "01010", "00100"],
    ".": ["0", "0", "0", "0", "0", "1", "1"],
    " ": ["000"] * 7,
    "M": ["10001", "11011", "10101", "10001", "10001", "10001", "10001"],
    "A": ["01110", "10001", "11111", "10001", "10001", "10001", "10001"],
    "X": ["10001", "01010", "00100", "00100", "01010", "10001", "10001"],
    "D": ["11110", "10001", "10001", "10001", "10001", "10001", "11110"],
    "a": ["00000", "00000", "01110", "00001", "01111", "10001", "01111"],
    "e": ["00000", "00000", "01110", "10001", "11111", "10000", "01111"],
    "g": ["00000", "00000", "01111", "10001", "01111", "00001", "11110"],
    "m": ["00000", "00000", "11010", "10101", "10101", "10001", "10001"],
    "o": ["00000", "00000", "01110", "10001", "10001", "10001", "01110"],
    "r": ["00000", "00000", "10110", "11001", "10000", "10000", "10000"],
    "s": ["00000", "00000", "01111", "10000", "01110", "00001", "11110"],
    "t": ["010", "010", "111", "010", "010", "010", "001"],
    "w": ["00000", "00000", "10001", "10001", "10101", "10101", "01111"],
    "x": ["00000", "00000", "10001", "01010", "00100", "01010", "10001"],
    "y": ["00000", "00000", "10001", "10001", "01111", "00001", "11110"],
}
LINE_TOP = 1


def text_width(text):
    return sum(len(GLYPHS[ch][0]) + 1 for ch in text) - 1


def draw_text(img, text, box, color, k, align="center"):
    if not text:
        return
    x, y, w, _ = box
    d = ImageDraw.Draw(img)
    left = x + (w - text_width(text)) * {"left": 0, "center": 0.5, "right": 1}[align]
    rgb = tuple(int(c * 255) for c in color)
    for off, col in ((1, tuple(c // 4 for c in rgb)), (0, rgb)):
        at = left + off
        for ch in text:
            rows = GLYPHS[ch]
            for j, row in enumerate(rows):
                for i, bit in enumerate(row):
                    if bit == "1":
                        px, py = round((at + i) * k), round((y + LINE_TOP + j + off) * k)
                        d.rectangle((px, py, px + k - 1, py + k - 1), fill=col + (255,))
            at += len(rows[0]) + 1


def tinted(img, color, alpha):
    r, g, b, a = img.split()
    if color:
        r, g, b = (band.point(lambda v, c=c: int(v * c)) for band, c in zip((r, g, b), color))
    if alpha < 1:
        a = a.point(lambda v: int(v * alpha))
    return Image.merge("RGBA", (r, g, b, a))


def bound(c, data, flags):
    props = {**flags, **c.get("property_bag", {})}
    out = {}
    for b in c.get("bindings", []):
        if b.get("binding_type") == "view":
            v = evaluate(b["source_property_name"], {LEAD_BAG: LEAD, SRC: data} if b.get("source_control_name") else props)
            to = b["target_property_name"]
        else:
            v = props[b["binding_name"]]
            to = b.get("binding_name_override", b["binding_name"])
        props[to] = out[to] = v
    return out


def pulse_at(ui, t):
    low, high, half = ui["pulse_in"]["from"], ui["pulse_in"]["to"], ui["pulse_in"]["duration"]
    return low + (high - low) * math.sin(math.pi / 2 * (1 - abs(t / half % 2 - 1)))


def picture(path, cache={}):
    if path not in cache:
        cache[path] = Image.open(RP / f"{path}.png").convert("RGBA")
    return cache[path]


def paste(img, art_img, x, y, w, h, k, smooth=False):
    img.alpha_composite(art_img.resize((round(w * k), round(h * k)), Image.BILINEAR if smooth else Image.NEAREST), (round(x * k), round(y * k)))


def shown_text(text):
    return text.replace(LEAD, "").replace(PAD, "")


def length(v, whole):
    return whole * float(v[:-1]) / 100 if isinstance(v, str) else v


def layout(c, data, flags, box, layer=0, alpha=None, out=None):
    out = [] if out is None else out
    vals = bound(c, data, flags)
    if not vals.get("#visible", True):
        return out
    layer += c.get("layer", 0)
    if c.get("propagate_alpha"):
        alpha = c["alpha"]
    if c["type"] in ("image", "label"):
        out.append((layer, len(out), c, vals, box, alpha if alpha is not None else c.get("alpha", 1.0)))
        return out
    x, y, w, h = box
    at = 0
    for entry in c.get("controls", []):
        (name, kid), = entry.items()
        if "@truepiece_hud.data" in name or kid["type"] == "custom":
            continue
        kw, kh = (length(v, r) for v, r in zip(kid["size"], (w, h)))
        if c["type"] == "stack_panel":
            if not bound(kid, data, flags).get("#visible", True):
                continue
            place = (x + at, y) if c["orientation"] == "horizontal" else (x, y + at)
            at += kw if c["orientation"] == "horizontal" else kh
        else:
            place = (x + kid.get("offset", (0, 0))[0], y + kid.get("offset", (0, 0))[1])
        layout(kid, data, flags, (*place, kw, kh), layer, alpha, out)
    return out


def on_screen(ui, panel, data, flags, wide):
    c = ui[panel]
    x = c["offset"][0] + (wide - c["size"][0] if c["anchor_from"] == "top_right" else 0)
    return sorted(layout(c, data, flags, (x, c["offset"][1], *c["size"])), key=lambda v: v[:2])


UI_CACHE = {}


def draw_hud(img, data, flags, t, k, panel="hud", inset=0):
    ui = UI_CACHE.setdefault("ui", hud_ui())
    for _, _, c, vals, (x, y, w, h), alpha in on_screen(ui, panel, data, flags, img.width / k - 2 * inset):
        x += inset
        if c["type"] == "label":
            draw_text(img, shown_text(vals["#text"]), (x, y, w, h), c["color"], k, c["text_alignment"])
            continue
        pic = picture(c["texture"])
        if "uv" in c:
            reel = ui[c["uv"].split(".")[1]]
            at = int(t * reel["fps"]) % reel["frame_count"] * reel["frame_step"]
            pic = pic.crop((at, 0, at + c["uv_size"][0], c["uv_size"][1]))
        paste(img, tinted(pic, c.get("color"), pulse_at(ui, t) if isinstance(alpha, str) else alpha), x, y, w, h, k, c.get("bilinear"))


def backdrop(w, h, k, night):
    img = Image.new("RGBA", (w * k, h * k))
    d = ImageDraw.Draw(img)
    sky = ((112, 158, 236), (178, 206, 246)) if not night else ((14, 18, 44), (40, 48, 84))
    for y in range(h):
        f = min(1.0, y / (h * 0.62))
        d.rectangle((0, y * k, w * k, y * k + k), fill=tuple(int(a + (b - a) * f) for a, b in zip(*sky)))
    line = int(h * 0.62)
    for i in range(w // 16 + 1):
        top = line - int(10 + 9 * math.sin(i * 0.7) + 6 * math.sin(i * 1.9))
        far, near = ((92, 138, 92), (104, 158, 72)) if not night else ((24, 40, 44), (30, 52, 38))
        d.rectangle((i * 16 * k, top * k, (i * 16 + 16) * k, h * k), fill=far)
        d.rectangle((i * 16 * k, (line + 12 + i % 3 * 4) * k, (i * 16 + 16) * k, h * k), fill=near)
    return img


SCREENS = {
    "ipad": ((546, 410), 2, 8),
    "phone": ((480, 222), 2, 0),
    "desktop": ((480, 270), 0, 0),
    "small window": ((427, 240), 0, 0),
}


def draw_screen(kind, data, t, k, bosses=0, doll=False, chat=(), effect=False, night=False):
    (w, h), mode, inset = SCREENS[kind]
    flags = {f: i == mode for i, f in enumerate(FLAGS)}
    ui = hud_ui()
    img = backdrop(w, h, k, night)
    d = ImageDraw.Draw(img, "RGBA")
    font = ImageFont.load_default(8.5 * k)

    def box(x, y, bw, bh, fill, line=None):
        patch = Image.new("RGBA", (round(bw * k), round(bh * k)), fill)
        if line:
            ImageDraw.Draw(patch).rectangle((0, 0, patch.width - 1, patch.height - 1), outline=line, width=max(1, k // 2))
        img.alpha_composite(patch, (round(x * k), round(y * k)))

    mid = w // 2
    d.rectangle(((mid - 4) * k, h // 2 * k, (mid + 5) * k, h // 2 * k + k - 1), fill=(255, 255, 255, 200))
    d.rectangle((mid * k, (h // 2 - 4) * k, mid * k + k - 1, (h // 2 + 5) * k), fill=(255, 255, 255, 200))
    box(mid - 91, h - 22, 182, 22, (30, 30, 34, 170), (12, 12, 12, 255))
    for i in range(9):
        box(mid - 90 + i * 20, h - 21, 20, 20, (90, 90, 96, 90), (150, 150, 150, 200))
    box(mid - 91, h - 29, 182, 5, (16, 34, 16, 220))
    box(mid - 91, h - 29, 70, 5, (128, 224, 64, 255))
    draw_hud(img, data, flags, t, k, "hud", inset)
    draw_hud(img, data, flags, t, k, "skills", inset)
    if effect:
        box(w - inset - 18, 20, 18, 18, (40, 40, 44, 220), (110, 110, 110, 255))
        box(w - inset - 14, 24, 10, 10, (226, 40, 40, 255))
    if mode == 2:
        for x, y, size in ((12, -69, 54), (67, -27, 56), (12, 13, 56)):
            box(w - x - size, h // 2 + y, size, size, (150, 150, 156, 96), (60, 66, 76, 190))
        box(34, h // 2 - 48, 136, 136, (150, 150, 156, 60), (60, 66, 76, 120))
        for i in range(3):
            box(mid - 29 + i * 20, 0, 18, 18, (24, 24, 28, 130), (220, 220, 220, 150))
    for i in range(bosses):
        y = (24 if mode else 2) + 17 * i
        name = "Admiral Kizaru"
        d.text(((mid - d.textlength(name, font=font) / k / 2) * k, y * k - k), name, font=font, fill=(255, 255, 255, 255))
        box(mid - 91, y + 10, 182, 5, (60, 20, 60, 255), (20, 8, 20, 255))
        box(mid - 90, y + 11, 120, 3, (226, 60, 214, 255))
    y = room(ui, data, flags)
    if doll:
        dx, dy = ui["doll"]["offset"] if bound(ui["doll"], data, flags)["#visible"] else DOLL
        for ox, oy, bw, bh, col in ((-4, -10, 8, 8, (198, 146, 110)), (-4, -2, 8, 12, (0, 160, 160)), (-8, -2, 4, 12, (184, 134, 100)), (4, -2, 4, 12, (184, 134, 100)), (-4, 10, 4, 12, (64, 60, 150)), (0, 10, 4, 12, (56, 52, 134))):
            box(inset + dx + ox + 7, dy + oy + 4, bw, bh, col + (255,))
        y += 50
    y += POCKET_PAD if mode == 2 else 0
    for line in chat:
        box(inset, y, d.textlength(line, font=font) / k + 6, 11, (0, 0, 0, 120))
        d.text(((inset + 3) * k, y * k), line, font=font, fill=(255, 255, 255, 255))
        y += 11
    return img


def room(ui, data, flags):
    high = ui["gap"]["size"][1] if bound(ui["gap"], data, flags)["#visible"] else 0
    rest = ui["gap_rest"]
    inner = rest["controls"][1]["room"]
    return high + (inner["size"][1] if bound(rest, data, flags)["#visible"] and bound(inner, data, flags)["#visible"] else 0)


STATES = {
    "new pirate": dict(hpx="HP 100/100", enx="EN 100/100", lv="Lv.1", xp=4),
    "hit, trail": dict(hp=(0.515, "n"), hpt=(0.84, "t"), hpx="HP 505/980", en=(0.76, "n"), ent=(0.89, "t"), enx="EN 745/980", fd=(0.7, "n"), sat=(0.15, "s"), fdx="Food 14", lv="Lv.87", xp=14, ar="15"),
    "skill cost": dict(hpx="HP 640/640", en=(0.48, "n"), enk=(0.7, "y"), ent=(0.7, "t"), enx="EN 450/640", fd=(0.9, "n"), sat=(0.9, "s"), fdx="Food 18", lv="Lv.55", lvf="y", ar="8"),
    "poison, low": dict(hp=(0.19, "p"), hpt=(0.19, "t"), low="y", hpx="HP 210/1100", en=(0.25, "n"), ent=(0.25, "t"), enx="EN 280/1100", fd=(0.3, "h"), sat=(0, "s"), fdx="Food 6", lv="Lv.100", xp=24, ar="20"),
    "too costly": dict(hp=(0.79, "n"), hpt=(0.79, "t"), abs="y", hpx="HP 420/530", en=(0, "d"), enk=(0.15, "x"), ent=(0.15, "t"), enx="EN 80/530", fd=(0.45, "n"), sat=(0.1, "s"), fdx="Food 9", lv="Lv.44", xp=7),
    "wither, low": dict(hp=(0.12, "w"), hpt=(0.2, "t"), low="y", hpx="HP 66/530", enx="EN 530/530", sat=(1, "s"), lv="Lv.44", xp=23, ar="11"),
}
LISTS = {
    "a new fruit, on a phone": listed("nika:", 0, "t", True),
    "picked, waiting and locked": listed("seiryu:", 3, level=34, mastery="Mas. 34", amount="Next 116", share=0.5, waits={"seiryu_bolo": 4, "seiryu_tatsumaki": 27}, cost="EN 85"),
    "in a form": listed("nika:sun", 1, "k", True, level=81, mastery="Mas. 81", amount="Next 114", share=0.78, active=("nika_gear5",), waits={"nika_bajrang": 12}, cost="EN 145", enough=False),
    "a sword, on a console": listed("wado_ichimonji:", 2, "g", True, level=100, mastery="DMG 8", amount="Power x1", share=1, waits={"wado_blaze": 9}, cost="EN 40"),
    "every slot": listed("hito:", 8, "t", True, level=100, mastery="Mas. 100", amount="MAX", share=1, active=("hito_monster",), waits={"hito_rumble": 88}, cost="Leave"),
}
COORDS = "Position: 128, 71, -340"


def preview(path, k=6):
    w, h = SIZE[0] + 2 * SPOT[0], SIZE[1] + 2 * SPOT[1]
    flags = {f: i == 0 for i, f in enumerate(FLAGS)}
    cells = []
    for i, st in enumerate(STATES.values()):
        img = backdrop(w, h * 2, k, i % 3 == 2).crop((0, 0, w * k, h * k))
        draw_hud(img, sample(**st), flags, 0.13 * i + 0.4, k)
        cells.append(img)
    sheet = Image.new("RGBA", (2 * w * k + 8, 3 * (h * k + 8) - 8), (20, 20, 24, 255))
    for i, c in enumerate(cells):
        sheet.paste(c, (i % 2 * (w * k + 8), i // 2 * (h * k + 8)))
    sheet.save(path)
    lists = [draw_list(sample(**v), 0.45 * i, k, i % 2 == 1) for i, v in enumerate(LISTS.values())]
    row = Image.new("RGBA", (sum(i.width + 8 for i in lists) - 8, lists[0].height), (20, 20, 24, 255))
    for i, im in enumerate(lists):
        row.paste(im, (i * (im.width + 8), 0))
    row.save(path.replace(".png", "_skills.png"))
    st, menus = list(STATES.values()), list(LISTS.values())
    shots = [
        draw_screen("ipad", sample(**{**st[2], **menus[4]}), 0.6, 2, bosses=2, chat=(COORDS, "<Nami> all hands on deck!"), effect=True),
        draw_screen("phone", sample(**{**st[0], **menus[0]}), 0.9, 2, chat=(COORDS,), effect=True),
        draw_screen("desktop", sample(**{**st[1], **menus[1]}), 0.3, 2, bosses=1, chat=(COORDS,), effect=True),
        draw_screen("small window", sample(**{**st[3], **menus[3]}), 1.2, 2, bosses=1, doll=True, chat=(COORDS,), effect=True, night=True),
    ]
    cw, ch = max(s.width for s in shots), max(s.height for s in shots)
    grid = Image.new("RGBA", (2 * cw + 8, 2 * ch + 8), (20, 20, 24, 255))
    for i, s in enumerate(shots):
        grid.paste(s, (i % 2 * (cw + 8), i // 2 * (ch + 8)))
    grid.save(path.replace(".png", "_screens.png"))
    print(f"wrote {path} {path.replace('.png', '_skills.png')} and {path.replace('.png', '_screens.png')}")


def draw_list(data, t, k, night):
    w, h = plan.W + plan.DOCK + plan.SPOT[0] + 3, plan.H + 2 * plan.SPOT[1]
    img = backdrop(w, h * 2, k, night).crop((0, 0, w * k, h * k))
    draw_hud(img, data, {f: i == 0 for i, f in enumerate(FLAGS)}, t, k, "skills")
    return img


def movie(path, k=5, fps=15):
    w, h = SIZE[0] + 2 * SPOT[0], SIZE[1] + 2 * SPOT[1]
    flags = {f: i == 0 for i, f in enumerate(FLAGS)}
    back = backdrop(w, h * 2, k, False).crop((0, 0, w * k, h * k))
    frames = []
    hp, hpt, en, ent, xp = 99.0, 99.0, 99.0, 99.0, 28.0
    for f in range(int(9 * fps)):
        t = f / fps
        if f in (fps, fps * 2):
            hp -= 26
        if f == fps * 4:
            en -= 30
        if t > 5:
            hp, en, xp = min(99, hp + 1.1), min(99, en + 0.9), min(40, xp + 0.45)
        hpt = max(hp, hpt - (1.8 if t % 1 > 0.5 else 0)) if hpt > hp else hp
        ent = max(en, ent - (1.8 if t % 1 > 0.5 else 0)) if ent > en else en
        up = 7 < t < 8.6
        data = sample(hp=(hp / 99, "n"), hpt=(hpt / 99, "t"), hpx=f"HP {round(608 * hp / 99)}/608", en=(en / 99, "n"), ent=(ent / 99, "t"), enx=f"EN {round(608 * en / 99)}/608", fd=(0.85, "n"), sat=(0.3, "s"), fdx="Food 17", lv="Lv.52" if t > 7 else "Lv.51", xp=1 if t > 7 else round(xp * RING_STEPS / 40), lvf="y" if up else "n", ar="12")
        img = back.copy()
        draw_hud(img, data, flags, t, k)
        frames.append(img.convert("RGB").quantize(128, dither=Image.Dither.NONE))
    frames[0].save(path, save_all=True, append_images=frames[1:], duration=round(1000 / fps), loop=0)
    print(f"wrote {path}")


def fail(text):
    raise SystemExit(f"hud check: {text}")


def lines():
    out = [sample(), sample(show="n"), sample(show="n", **listed("pika:", 2))]
    out += [sample(**st) for st in STATES.values()]
    out += [sample(**v) for v in LISTS.values()]
    out += [sample(**{**st, **v}) for st, v in zip(STATES.values(), LISTS.values())]
    return out


def walk(c, name="", up=()):
    yield name, c, up
    for entry in c.get("controls", []):
        (key, kid), = entry.items()
        if "@truepiece_hud.data" not in key:
            yield from walk(kid, key, (*up, c))


def check_shape(ui, panel):
    count = 0
    for name, c, up in walk(ui[panel], panel):
        views = [b for b in c.get("bindings", []) if b.get("source_control_name")]
        count += len(views)
        for b in views:
            try:
                simple(b)
            except Unsafe as e:
                fail(f"{name}: {e}")
            if DATA not in up[-1]["controls"]:
                fail(f"{name} has no data beside it")
        if up and up[-1]["type"] == "stack_panel" and ("offset" in c or "anchor_from" in c):
            fail(f"{name}: a stack places its children itself")
        if c["type"] == "image":
            if c["texture"].startswith("#"):
                fail(f"{name}: the game doesn't load pictures by binding")
            reel = ui[c["uv"].split(".")[1]] if "uv" in c else None
            scale = plan.T if c["texture"].startswith(SKILLS) else art.T
            want = (round(c["size"][0] * scale * (reel["frame_count"] if reel else 1)), round(c["size"][1] * scale))
            if picture(c["texture"]).size != want:
                fail(f"{name}: {c['texture']} is {picture(c['texture']).size}, not {want}")
    return count


def check_drawn(ui, panel, size, flags):
    for data in ("", *lines()):
        for _, _, c, vals, (x, y, w, h), _ in on_screen(ui, panel, data, flags, 480):
            x0 = ui[panel]["offset"][0] + (480 - ui[panel]["size"][0] if panel == "skills" else 0)
            if x < x0 - 1e-6 or y < ui[panel]["offset"][1] or x + w > x0 + size[0] + 1e-6 or y + h > ui[panel]["offset"][1] + size[1]:
                fail(f"{c.get('texture', 'a label')} leaves the panel")
            if c["type"] == "label" and text_width(shown_text(vals["#text"])) > w:
                fail(f"{shown_text(vals['#text'])} is too wide")


def drawn(ui, panel, data, flags):
    return [(c.get("texture", "").split("truepiece/")[-1], box) for _, _, c, vals, box, _ in on_screen(ui, panel, data, flags, 480) if c["type"] == "image" or shown_text(vals["#text"])]


def check_bars(ui, flags):
    for name, _, kind in ((el["name"], el["rect"], el["field"]) for el in elements() if el["kind"] == "meter"):
        stack = next(kid[name] for kid in ui["hud"]["controls"] if name in kid)
        head = width_of(kind, "left") + (width_of(kind, "right") if BARS[kind]["end"] else 0)
        for n in range(full(kind) + 1):
            for letter in TINTS[kind]:
                line = TAG + "".join(fill(kind, n, letter) if f == kind else OFF * w for f, w in FIELDS)
                got = sum(b[2] for *_, b, _ in layout(stack, line, flags, (0, 0, 0, 0)))
                want = 0 if n == 0 else head + BARS[kind]["span"] if n == full(kind) else width_of(kind, "left") + n - 1
                if abs(got - want) > 1e-6:
                    fail(f"{name} at {n} is {got} wide, not {want}")


def check_list(ui, flags):
    for data in ("", "other title", sample(), sample(show="n")):
        if drawn(ui, "skills", data, flags):
            fail(f"the skill menu shows with no list open: {drawn(ui, 'skills', data, flags)[:3]}")
    left = 480 - plan.SPOT[0] - plan.W
    for key, m in plan.MENU.items():
        for picked, sid in enumerate(m["skills"]):
            for device in plan.HINTS:
                seen = dict(drawn(ui, "skills", sample(show="n", **listed(key, picked, device, True)), flags))
                x = left - plan.DOCK * (device == "t")
                spot = seen.get(f"skills/pick/{sid}")
                if [t for t in seen if t.startswith("skills/list/")] != [f"skills/list/{plan.list_name(key)}"] or sum(t.startswith("skills/pick/") for t in seen) != 1:
                    fail(f"{key}: {list(seen)}")
                if not spot or spot[:2] != (x, plan.SPOT[1] + plan.ROW_Y + plan.PITCH * picked - plan.PICK_UP):
                    fail(f"{key}: {sid} is lit at {spot}")
                if seen.get(f"skills/hint/{device}", (0, 0))[1] != plan.SPOT[1] + plan.ROW_Y + plan.PITCH * len(m["skills"]):
                    fail(f"{key}: the hint is misplaced")


def check_line():
    for data in lines():
        for name, (start, width) in PLACE.items():
            if data[start].isdigit():
                fail(f"field {name} starts with a digit in {data!r}")
            if evaluate(fld(name), {SRC: data}) != data[start:start + width]:
                fail(f"field {name}")
            text = data[start:start + width].replace(PAD, "")
            if name in TEXTS and text[:1].isdigit() and not (name in NUMBERS and text.isdigit()):
                fail(f"{name} shows {text!r}, which the game cuts to its number")
        if not data.isascii():
            fail("the line must stay ASCII")


def check():
    ui, screen = hud_ui(), screen_ui()
    shown, off = sample(), sample(show="n")
    flags = {f: i == 0 for i, f in enumerate(FLAGS)}
    check_line()
    for expr in re.findall(r'"source_property_name": "((?:[^"\\]|\\.)*)"', json.dumps(ui, ensure_ascii=False) + json.dumps(screen, ensure_ascii=False)):
        if not expr.isascii():
            fail(f"a binding holds a character the game may not read: {expr[:60]}")
    count = check_shape(ui, "hud") + check_shape(ui, "skills")
    check_drawn(ui, "hud", SIZE, flags)
    check_drawn(ui, "skills", (plan.W + plan.DOCK, plan.H), flags)
    check_bars(ui, flags)
    check_list(ui, flags)
    for data in (off, "", "other title"):
        if drawn(ui, "hud", data, flags):
            fail(f"the bars show without data: {drawn(ui, 'hud', data, flags)[:3]}")
    for mode, pads in enumerate((BELOW, BELOW, BELOW - POCKET_PAD)):
        now = {f: i == mode for i, f in enumerate(FLAGS)}
        for data, want in ((shown, pads), (off, 0), ("", 0)):
            if room(ui, data, now) != want:
                fail(f"chat gap {room(ui, data, now)}, not {want}")
    if any("boss" in k for k in list(screen) + list(ui)):
        fail("the boss bar is the game's own")
    for data, want in ((shown, True), (off, False), ("", False)):
        if bound(ui["doll"], data, {})["#visible"] != want or bound(screen["hud_player_renderer"], data, {})["#visible"] == want:
            fail("paper doll")
    keep = ui["data"]["bindings"][-1]["source_property_name"]

    def takes(title, kept):
        return evaluate(keep, {"#hud_title_text_string": title, SRC: kept})

    for title, kept, want in ((shown, "", True), (off, shown, True), (shown, shown, False), ("", shown, False), ("Welcome aboard", shown, False),
                              (shown.replace(TAG, MARKER + "d"), "", False), ("", "", False)):
        if takes(title, kept) != want:
            fail(f"the data control takes {title[:12]!r} over {kept[:12]!r}: {not want}")
    for key in ("hud_title_text/title_frame/title_background", "hud_title_text/subtitle_frame/subtitle_background"):
        c = screen[key]
        for text, want in ((shown, False), ("Welcome aboard", True)):
            if bound(c, "", {"#hud_title_text_string": text})["#visible"] != want:
                fail(f"{key} for {text!r}")
    for name, text in (("lv", "Lv.100"), ("hp", "HP 1100/1100"), ("en", "EN 1100/1100"), ("fd", "Food 20"), ("ar", "99")):
        if text_width(text) > art.TEXT[name][2]:
            fail(f"{text} is too wide")
    for name in TEXTS:
        if PLACE[name][1] < 2:
            fail(f"{name} has no room for its lead")
    for img, box in [(art.wheel(a), art.WHEEL_BOX) for a in range(0, 45, 5)] + [(art.shield(), art.SHIELD_BOX)]:
        x0, y0, x1, y1 = img.getbbox()
        if x0 < box[0] * art.T or y0 < box[1] * art.T or x1 > box[2] * art.T or y1 > box[3] * art.T:
            fail(f"box {box} cuts {img.getbbox()}")
    print(f"{count} bindings evaluate the game's way; {len(FIELDS)} fields read back; every texture is there")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    ap.add_argument("--gif")
    a = ap.parse_args()
    write()
    check()
    if a.preview:
        preview(a.preview)
    if a.gif:
        movie(a.gif)


if __name__ == "__main__":
    main()
