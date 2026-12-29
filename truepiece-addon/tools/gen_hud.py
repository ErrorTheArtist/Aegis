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
PAD = "~"
VERSION = "3"
FIELDS = [
    ("v", 1), ("show", 1),
    ("hp", 2), ("hpt", 2), ("hpc", 1), ("low", 1), ("abs", 1), ("hpx", 12),
    ("en", 2), ("enb", 2), ("ent", 2), ("enc", 1), ("enk", 1), ("enx", 12),
    ("fd", 2), ("sat", 2), ("fdc", 1), ("fdx", 5),
    ("lv", 6), ("xp", 2), ("lvf", 1), ("ar", 2),
    *plan.FIELDS,
]
STEPS = 99
FOOD_STEPS = 20
RING_STEPS = 40

SPOT = (2, 2)
SIZE = (art.W, art.H)
BELOW = SPOT[1] + SIZE[1] + 1
POCKET_PAD = 32
BOSS_GAP = 30
BOSS_LAYER = 20
DOLL = (15, 15)

COLORS = {
    "hp_n": (0.93, 0.26, 0.26),
    "hp_p": (0.52, 0.86, 0.26),
    "hp_w": (0.44, 0.4, 0.5),
    "hp_t": (1.0, 0.93, 0.8),
    "en_n": (0.34, 0.73, 1.0),
    "en_d": (0.42, 0.5, 0.66),
    "en_t": (0.82, 0.95, 1.0),
    "en_y": (0.92, 0.99, 1.0),
    "en_x": (1.0, 0.3, 0.3),
    "fd_n": (1.0, 0.62, 0.22),
    "fd_h": (0.62, 0.72, 0.22),
    "fd_s": (1.0, 0.9, 0.4),
}
WHITE = (1.0, 1.0, 1.0)
CREAM = (1.0, 0.92, 0.68)

GROUPS = {
    "centered_gui_elements": True,
    "centered_gui_elements_at_bottom_middle": False,
    "centered_gui_elements_at_bottom_middle_touch": False,
    "not_centered_gui_elements": True,
}
FLAGS = ("#hud_visible_centered", "#hud_visible_centered_touch", "#hud_visible_not_centered")
BOSS_TOUCH = "#boss_hud_touch_padding"
EFFECTS = "#status_effects_visible"
EFFECTS_BY = plan.W + 2 * plan.SPOT[0]


def offsets():
    out = {}
    at = len(MARKER)
    for name, width in FIELDS:
        out[name] = (at, width)
        at += width
    return out, at


OFF, LENGTH = offsets()
NUMS = ("hp", "hpt", "en", "enb", "ent", "fd", "sat", "xp", "mb")
REST = {"mn": "0", "mh": "00", "mt": "a", "mg": PAD, "me": "y", **{f"s{k}": plan.EMPTY for k in range(plan.SLOTS)}, **{f"t{k}": "r" for k in range(plan.SLOTS)}}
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


def listing(src=SRC):
    return both(eq("v", VERSION, src), eq("mn", "1", src))


def showing(src=SRC):
    return both(eq("v", VERSION, src), eq("show", "1", src))


SHOW = showing()
HIDDEN = f"(not {SHOW})"
VANILLA = {"heart_renderer": "#show_survival_ui", "hunger_renderer": "#show_survival_ui", "armor_renderer": "#is_armor_visible"}


def step_tex(folder, name, base=TEX):
    return f"('{base}/{folder}/' + {fld(name)})"


def text_of(name):
    return f"({fld(name)} - '{PAD}')"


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
    for kind, steps in (("hp", STEPS), ("en", STEPS), ("fd", FOOD_STEPS)):
        for k, img in enumerate(art.fills(kind, steps)):
            out[f"{kind}/{k:02d}"] = img
    for k, img in enumerate(art.fills("fd", FOOD_STEPS, rows=2)):
        out[f"sat/{k:02d}"] = img
    for k in range(RING_STEPS + 1):
        out[f"ring/{k:02d}"] = art.xp_ring(k, RING_STEPS)
    return out


def rect(box):
    return (box[0], box[1], box[2] - box[0], box[3] - box[1])


def image(name, where, texture, layer, visible, color=None, alpha=None, pulse=False, reel=None, base=TEX, first="00"):
    return dict(kind="image", name=name, rect=where, texture=texture, layer=layer, visible=visible, color=color, alpha=alpha, pulse=pulse, reel=reel, base=base, first=first)


def label(name, where, field, color, visible, align="center", layer=12):
    return dict(kind="label", name=name, rect=where, field=field, color=color, visible=visible, layer=layer, align=align)


FULL = (0, 0) + SIZE
HP, EN, FD = (rect(art.bar_box(k)) for k in ("hp", "en", "fd"))
REELS = {
    "flag_wave": (art.FLAG_FRAMES, art.FLAG_FPS),
    "sea_swell": (art.SEA_FRAMES, art.SEA_FPS),
    "wheel_turn": (art.SPIN_FRAMES, art.SPIN_FPS),
}


def elements():
    level_up = both(SHOW, eq("lvf", "1"))
    steady = both(SHOW, ne("lvf", "1"))
    armored = both(SHOW, ne("ar", PAD * 2))
    out = [
        image("back", FULL, f"{TEX}/back", 1, SHOW),
        image("hp_trail", HP, ("hp", "hpt"), 2, SHOW, COLORS["hp_t"], 0.8),
        image("en_trail", EN, ("en", "ent"), 2, SHOW, COLORS["en_t"], 0.7),
        image("en_cost_y", EN, ("en", "en"), 3, both(SHOW, eq("enk", "y")), COLORS["en_y"], pulse=True),
        image("en_cost_x", EN, ("en", "en"), 3, both(SHOW, eq("enk", "x")), COLORS["en_x"], pulse=True),
    ]
    for tint in "npw":
        out.append(image(f"hp_fill_{tint}", HP, ("hp", "hp"), 3, both(SHOW, eq("hpc", tint)), COLORS[f"hp_{tint}"]))
    for tint in "nd":
        out.append(image(f"en_fill_{tint}", EN, ("en", "enb"), 4, both(SHOW, eq("enc", tint)), COLORS[f"en_{tint}"]))
    for tint in "nh":
        out.append(image(f"fd_fill_{tint}", FD, ("fd", "fd"), 3, both(SHOW, eq("fdc", tint)), COLORS[f"fd_{tint}"]))
    out += [
        image("fd_sat", FD, ("sat", "sat"), 4, SHOW, COLORS["fd_s"]),
        image("glass", FULL, f"{TEX}/glass", 5, SHOW),
        image("flag", rect(art.FLAG), f"{TEX}/flag", 6, SHOW, reel="flag_wave"),
        image("sea", rect(art.SEA_BOX), f"{TEX}/sea", 6, SHOW, reel="sea_swell"),
        image("front", FULL, f"{TEX}/front", 7, SHOW),
        image("shield", rect(art.SHIELD_BOX), f"{TEX}/shield", 8, armored),
        image("wheel", rect(art.WHEEL_BOX), f"{TEX}/wheel", 8, steady),
        image("wheel_spin", rect(art.WHEEL_BOX), f"{TEX}/wheel_spin", 8, level_up, reel="wheel_turn"),
        image("xp", rect(art.RING_BOX), ("ring", "xp"), 9, steady),
        image("absorb", FULL, f"{TEX}/absorb", 10, both(SHOW, eq("abs", "1"))),
        image("low", FULL, f"{TEX}/low", 11, both(SHOW, eq("low", "1")), pulse=True),
        image("flash", FULL, f"{TEX}/flash", 11, level_up, pulse=True),
        label("lv_text", art.TEXT["lv"], "lv", CREAM, SHOW),
        label("hp_text", art.TEXT["hp"], "hpx", WHITE, SHOW),
        label("en_text", art.TEXT["en"], "enx", WHITE, SHOW),
        label("fd_text", art.TEXT["fd"], "fdx", WHITE, SHOW),
        label("ar_text", art.TEXT["ar"], "ar", WHITE, armored),
    ]
    return out


MENU_ON = listing()
COST = (0.62, 0.9, 1.0)
SHORT = (1.0, 0.42, 0.38)
GILT = (1.0, 0.88, 0.56)


def shifted(box, y):
    return (box[0], box[1] + y, box[2], box[3])


def menu_elements():
    p = plan
    out = [
        image("sign", (0, 0, p.W, p.SIGN_H), ("sign", "mh"), 1, MENU_ON, base=SKILLS),
        image("bar", (p.ROW_X, p.BAR_Y, p.ROW_W, p.BAR_H), f"{SKILLS}/bar", 1, MENU_ON, base=SKILLS),
        image("mastery_fill", p.XP_BOX, ("xp", "mb"), 2, MENU_ON, base=SKILLS),
        label("mastery", p.MASTERY, "mm", WHITE, MENU_ON, "left", 3),
        label("amount", p.AMOUNT, "mq", WHITE, MENU_ON, "right", 3),
    ]
    for k in range(p.SLOTS):
        y = p.ROW_Y + p.PITCH * k
        up = y - p.PICK_UP
        there = both(MENU_ON, ne(f"s{k}", p.EMPTY))
        lit = both(MENU_ON, eq("mg", k))
        waits = eq(f"t{k}", p.STATES["wait"])
        busy = ne(f"t{k}", p.STATES["ready"])
        row = (p.ROW_X, y, p.ROW_W, p.ROW_H)
        pick = (0, up, p.W, p.PICK_H)
        out += [
            image(f"row{k}", row, ("row", f"s{k}"), 1, there, base=SKILLS, first=p.EMPTY),
            image(f"state{k}", row, ("row_state", f"t{k}"), 2, both(there, busy), base=SKILLS, first="l"),
            label(f"secs{k}", shifted((p.ROW_X + p.SECS[0],) + p.SECS[1:], y), f"c{k}", GILT, both(there, waits), layer=3),
            image(f"halo{k}", (0, up - 4, p.W, p.PICK_H + 8), ("halo", "mt"), 4, lit, pulse=True, base=SKILLS, first="a"),
            image(f"pick{k}", pick, ("pick", f"s{k}"), 5, lit, base=SKILLS, first=p.EMPTY),
            image(f"pick_state{k}", pick, ("pick_state", f"t{k}"), 6, both(lit, busy), base=SKILLS, first="l"),
            label(f"pick_secs{k}", shifted(p.PICK_SECS, up), f"c{k}", GILT, both(lit, waits), layer=7),
            label(f"cost{k}", shifted(p.COST, up), "mc", COST, both(lit, eq("me", "y")), "right", 7),
            label(f"short{k}", shifted(p.COST, up), "mc", SHORT, both(lit, eq("me", "n")), "right", 7),
        ]
    return out


def tidy(v):
    return int(v) if float(v).is_integer() else v


def view(expr, target, source="tp_data"):
    return {"binding_type": "view", "source_control_name": source, "resolve_sibling_scope": True, "source_property_name": expr, "target_property_name": target}


def control(el):
    x, y, w, h = (tidy(v) for v in el["rect"])
    c = {"anchor_from": "top_left", "anchor_to": "top_left", "offset": [x, y], "size": [w, h], "layer": el["layer"]}
    binds = [view(el["visible"], "#visible")]
    if el["kind"] == "image":
        c["type"] = "image"
        tex = el["texture"]
        if isinstance(tex, tuple):
            c["texture"] = f"{el['base']}/{tex[0]}/{el['first']}"
            binds.append(view(step_tex(*tex, el["base"]), "#texture"))
        else:
            c["texture"] = tex
        if el["base"] == SKILLS:
            c["bilinear"] = True
        if el["color"]:
            c["color"] = [round(v, 3) for v in el["color"]]
        if el["reel"]:
            c["uv_size"] = [tidy(w * art.T), tidy(h * art.T)]
            c["uv"] = f"@truepiece_hud.{el['reel']}"
            c["disable_anim_fast_forward"] = True
        if el["pulse"]:
            c["alpha"] = "@truepiece_hud.pulse_in"
        elif el["alpha"] is not None:
            c["alpha"] = el["alpha"]
    else:
        c.update({"type": "label", "text": "#text", "color": [round(v, 3) for v in el["color"]], "shadow": True, "localize": False, "text_alignment": el["align"]})
        binds.append(view(text_of(el["field"]), "#text"))
    c["bindings"] = binds
    return {el["name"]: c}


def flags(expr):
    return [{"binding_name": f, "binding_type": "global", "binding_condition": "always"} for f in FLAGS if f in expr] + [
        {"binding_type": "view", "source_property_name": expr, "target_property_name": "#visible"}]


ANY_LAYOUT = "(" + " or ".join(FLAGS) + ")"


def panel():
    return {
        "type": "panel",
        "anchor_from": "top_left",
        "anchor_to": "top_left",
        "offset": list(SPOT),
        "size": list(SIZE),
        "layer": 2,
        "controls": [{"tp_data@truepiece_hud.data": {}}] + [control(el) for el in elements()],
        "bindings": flags(ANY_LAYOUT),
    }


def menu_panel():
    x, y = plan.SPOT
    return {
        "type": "panel",
        "anchor_from": "top_right",
        "anchor_to": "top_right",
        "offset": [-x, y],
        "size": [plan.W, plan.H],
        "layer": 2,
        "controls": [{"tp_data@truepiece_hud.data": {}}] + [control(el) for el in menu_elements()],
        "bindings": flags(ANY_LAYOUT),
    }


def effects():
    return {
        "type": "panel",
        "size": ["100%", "75%"],
        "offset": [-EFFECTS_BY, 24],
        "bindings": [view(MENU_ON, "#visible", "tp_menu")],
        "controls": [{"icons@hud.mob_effects_renderer": {"size": ["100%", "100%"], "bindings": [{"binding_name": EFFECTS, "binding_name_override": "#visible"}]}}],
    }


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


def gap(height, flag, when):
    return {
        "type": "panel",
        "size": ["100%", height],
        "property_bag": {"#tp_text": ""},
        "bindings": [flag, view(SRC, "#tp_text"), {"binding_type": "view", "source_property_name": f"({showing('#tp_text')} and {when})", "target_property_name": "#visible"}],
    }


def hud_ui():
    ui = {"namespace": "truepiece_hud", "data": data_control()}
    ui["pulse_in"] = {"anim_type": "alpha", "easing": "in_sine", "duration": 0.45, "from": 0.3, "to": 1.0, "next": "@truepiece_hud.pulse_out"}
    ui["pulse_out"] = {"anim_type": "alpha", "easing": "out_sine", "duration": 0.45, "from": 1.0, "to": 0.3, "next": "@truepiece_hud.pulse_in"}
    wide = {el["reel"]: el["rect"][2] for el in elements() if el["kind"] == "image" and el["reel"]}
    for name, (count, fps) in REELS.items():
        ui[name] = {"anim_type": "flip_book", "initial_uv": [0, 0], "frame_count": count, "frame_step": tidy(wide[name] * art.T), "fps": fps, "easing": "linear"}
    ui["gap"] = {"type": "panel", "size": ["100%", BELOW - POCKET_PAD], "bindings": [view(SHOW, "#visible")]}
    ui["gap_rest"] = gap(POCKET_PAD, {"binding_name": FLAGS[2], "binding_type": "global", "binding_condition": "always"}, f"not {FLAGS[2]}")
    ui["boss_gap"] = gap(BOSS_GAP, {"binding_name": BOSS_TOUCH, "binding_condition": "always"}, BOSS_TOUCH)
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
    ui["effects"] = effects()
    return ui


def hide_marked(prop):
    return {"binding_type": "view", "source_property_name": f"(({prop} - '{MARKER}') = {prop})", "target_property_name": "#visible"}


def insert(where, *controls):
    return {"modifications": [{"array_name": "controls", "operation": where, "value": list(controls)}]}


def beside(flag, source, when):
    return {
        "property_bag": {"#tp_text": ""},
        "modifications": [{"array_name": "bindings", "operation": "insert_back", "value": [
            {"binding_name": flag},
            view(SRC, "#tp_text", source),
            {"binding_type": "view", "source_property_name": f"({flag} and not {when})", "target_property_name": "#visible"},
        ]}],
    }


def screen_ui():
    title = "#hud_title_text_string"
    glob = {"binding_name": title, "binding_type": "global"}
    out = {
        "namespace": "hud",
        "root_panel": insert("insert_back", {"truepiece_hud@truepiece_hud.hud": {}}, {"truepiece_skills@truepiece_hud.skills": {}}, {"tp_menu@truepiece_hud.data": {}}, {"truepiece_effects@truepiece_hud.effects": {}}),
        "root_panel/chat_stack": insert("insert_front", {"tp_data@truepiece_hud.data": {}}, {"tp_gap@truepiece_hud.gap": {}}, {"tp_gap_rest@truepiece_hud.gap_rest": {}}),
        "root_panel/boss_health_panel": {"layer": BOSS_LAYER, **insert("insert_front", {"tp_data@truepiece_hud.data": {}}, {"tp_boss_gap@truepiece_hud.boss_gap": {}})},
    }
    for group, doll in GROUPS.items():
        added = [{"tp_vanilla@truepiece_hud.data": {}}]
        if doll:
            added.append({"tp_doll@truepiece_hud.doll": {}})
        out[group] = insert("insert_back", *added)
    out["hud_player_renderer"] = {"bindings": [view(HIDDEN, "#visible", "tp_vanilla")]}
    for renderer, flag in VANILLA.items():
        out[renderer] = beside(flag, "tp_vanilla", showing("#tp_text"))
    out["root_panel/mob_effects_renderer"] = beside(EFFECTS, "tp_menu", listing("#tp_text"))
    out["hud_title_text/title_frame/title"] = {"modifications": [{"array_name": "bindings", "operation": "insert_back", "value": [hide_marked("#text")]}]}
    out["hud_title_text/subtitle_frame/subtitle"] = {"modifications": [{"array_name": "bindings", "operation": "insert_back", "value": [glob, hide_marked(title)]}]}
    out["hud_title_text/title_frame/title_background"] = {"bindings": [glob, hide_marked(title)]}
    out["hud_title_text/subtitle_frame/subtitle_background"] = {"bindings": [glob, hide_marked(title)]}
    return out


def layout_js():
    data = {"marker": MARKER, "pad": PAD, "version": VERSION, "fields": FIELDS, "nums": NUMS, "fill": STEPS, "food": FOOD_STEPS, "ring": RING_STEPS, "length": LENGTH}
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
    vals = {"v": VERSION, "show": "1", "hp": STEPS, "hpt": STEPS, "hpc": "n", "low": "0", "abs": "0", "hpx": "HP 100/100",
            "en": STEPS, "enb": STEPS, "ent": STEPS, "enc": "n", "enk": "n", "enx": "EN 100/100",
            "fd": 20, "sat": 10, "fdc": "n", "fdx": "20/20", "lv": "Lv.1", "xp": 0, "lvf": "0", "ar": "", "mb": 0, "mm": "", "mq": "", "mc": "", **REST, **{f"c{k}": "" for k in range(plan.SLOTS)}}
    vals.update(kw)
    out = MARKER
    for name, width in FIELDS:
        v = str(vals[name])
        out += v.rjust(width, "0") if name in NUMS else v.ljust(width, PAD)[:width]
    assert len(out) == LENGTH
    return out


def listed(key, picked, device=None, level=1, mastery="Mastery 1", amount="0/20", fill=0, waits={}, active=(), cost="EN 50", enough=True, **more):
    m = plan.MENU[key]
    out = {"mn": "1", "mh": plan.HEADS[key], "mt": plan.TINT[m["theme"]], "mg": str(picked), "mm": mastery, "mq": amount, "mb": fill, "mc": cost, "me": "y" if enough else "n", **more}
    for k, (sid, need) in enumerate(m["skills"].items()):
        kind = "active" if sid in active else "locked" if need > level else "wait" if sid in waits else "ready"
        out |= {f"s{k}": plan.CODE[sid], f"t{k}": plan.STATES[kind], f"c{k}": f"{waits[sid]}s" if kind == "wait" else ""}
    if device:
        out[f"s{len(m['skills'])}"] = f"H{device}"
    return out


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
            v = evaluate(b["source_property_name"], {SRC: data} if b.get("source_control_name") else props)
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


def draw_hud(img, data, flags, t, k, panel="hud"):
    ui = hud_ui()
    if not bound(ui[panel], data, flags)["#visible"]:
        return
    x0, y0 = ui[panel]["offset"]
    if ui[panel]["anchor_from"] == "top_right":
        x0 += img.width / k - ui[panel]["size"][0]
    drawn = []
    for entry in ui[panel]["controls"][1:]:
        (_, c), = entry.items()
        vals = bound(c, data, flags)
        if vals["#visible"]:
            drawn.append((c["layer"], len(drawn), c, vals))
    for _, _, c, vals in sorted(drawn, key=lambda v: v[:2]):
        (x, y), (w, h) = c["offset"], c["size"]
        if c["type"] == "label":
            draw_text(img, vals["#text"].replace(PAD, ""), (x0 + x, y0 + y, w, h), c["color"], k, c["text_alignment"])
            continue
        pic = picture(vals.get("#texture", c["texture"]))
        if "uv" in c:
            reel = ui[c["uv"].split(".")[1]]
            at = int(t * reel["fps"]) % reel["frame_count"] * reel["frame_step"]
            pic = pic.crop((at, 0, at + c["uv_size"][0], c["uv_size"][1]))
        alpha = c.get("alpha", 1.0)
        paste(img, tinted(pic, c.get("color"), pulse_at(ui, t) if isinstance(alpha, str) else alpha), x0 + x, y0 + y, w, h, k, c.get("bilinear"))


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
    "desktop": ((480, 270), 0),
    "tablet": ((390, 293), 1),
    "phone": ((480, 222), 2),
    "small window": ((427, 240), 0),
}


def draw_screen(kind, data, t, k, boss=False, doll=False, chat=(), night=False):
    (w, h), mode = SCREENS[kind]
    flags = {f: i == mode for i, f in enumerate(FLAGS)}
    flags[BOSS_TOUCH] = mode == 1
    ui = hud_ui()
    img = backdrop(w, h, k, night)
    d = ImageDraw.Draw(img, "RGBA")
    font = ImageFont.load_default(8.5 * k)

    def box(x, y, bw, bh, fill, line=None):
        d.rectangle((round(x * k), round(y * k), round((x + bw) * k) - 1, round((y + bh) * k) - 1), fill=fill, outline=line, width=max(1, k // 2))

    mid = w // 2
    d.rectangle(((mid - 4) * k, h // 2 * k, (mid + 5) * k, h // 2 * k + k - 1), fill=(255, 255, 255, 200))
    d.rectangle((mid * k, (h // 2 - 4) * k, mid * k + k - 1, (h // 2 + 5) * k), fill=(255, 255, 255, 200))
    box(mid - 91, h - 22, 182, 22, (30, 30, 34, 170), (12, 12, 12, 255))
    for i in range(9):
        box(mid - 90 + i * 20, h - 21, 20, 20, (90, 90, 96, 90), (150, 150, 150, 200))
    box(mid - 91, h - 29, 182, 5, (16, 34, 16, 220))
    box(mid - 91, h - 29, 70, 5, (128, 224, 64, 255))
    draw_hud(img, data, flags, t, k)
    draw_hud(img, data, flags, t, k, "skills")
    if mode == 1:
        for i in range(3):
            box(mid - 36 + i * 24, 2, 22, 22, (24, 24, 28, 130), (220, 220, 220, 150))
    if boss:
        y = (h * 0.15 if mode == 1 else 0) + (BOSS_GAP if bound(ui["boss_gap"], data, flags)["#visible"] else 0) + 2
        name = "Admiral Kizaru"
        d.text(((mid - d.textlength(name, font=font) / k / 2) * k, y * k - k), name, font=font, fill=(255, 255, 255, 255))
        box(mid - 91, y + 10, 182, 5, (60, 20, 60, 255), (20, 8, 20, 255))
        box(mid - 90, y + 11, 120, 3, (226, 60, 214, 255))
    y = sum(ui[g]["size"][1] for g in ("gap", "gap_rest") if bound(ui[g], data, flags)["#visible"])
    if doll:
        dx, dy = ui["doll"]["offset"] if bound(ui["doll"], data, flags)["#visible"] else DOLL
        for ox, oy, bw, bh, col in ((-4, -10, 8, 8, (198, 146, 110)), (-4, -2, 8, 12, (0, 160, 160)), (-8, -2, 4, 12, (184, 134, 100)), (4, -2, 4, 12, (184, 134, 100)), (-4, 10, 4, 12, (64, 60, 150)), (0, 10, 4, 12, (56, 52, 134))):
            box(dx + ox + 7, dy + oy + 4, bw, bh, col + (255,))
        y += 50
    y += POCKET_PAD if mode == 2 else 0
    for line in chat:
        box(0, y, d.textlength(line, font=font) / k + 6, 11, (0, 0, 0, 120))
        d.text((3 * k, y * k), line, font=font, fill=(255, 255, 255, 255))
        y += 11
    return img


STATES = {
    "new pirate": dict(hpx="HP 100/100", enx="EN 100/100", lv="Lv.1", xp=6),
    "hit, trail": dict(hp=51, hpt=83, hpx="HP 505/980", en=75, enb=75, ent=88, enx="EN 745/980", fd=14, sat=3, fdx="14/20", lv="Lv.87", xp=23, ar="15"),
    "skill cost": dict(hpx="HP 640/640", en=69, enb=48, ent=69, enk="y", enx="EN 450/640", fd=18, sat=18, fdx="18/20", lv="Lv.55", xp=31, lvf="1", ar="8"),
    "poison, low": dict(hp=19, hpt=19, hpc="p", low="1", hpx="HP 210/1100", en=25, enb=25, ent=25, enx="EN 280/1100", fd=6, sat=0, fdc="h", fdx="6/20", lv="Lv.100", xp=40, ar="20"),
    "too costly": dict(hp=78, hpt=78, abs="1", hpx="HP 420/530", en=15, enb=0, ent=15, enk="x", enc="d", enx="EN 80/530", fd=9, sat=2, fdx="9/20", lv="Lv.44", xp=12),
    "wither, low": dict(hp=12, hpt=20, hpc="w", low="1", hpx="HP 66/530", en=99, enb=99, ent=99, enx="EN 530/530", fd=20, sat=20, fdx="20/20", lv="Lv.44", xp=39, ar="11"),
}
LISTS = {
    "a new fruit, on a phone": listed("nika:", 0, "t"),
    "picked, waiting and locked": listed("seiryu:", 3, level=34, mastery="Mastery 34", amount="118/245", fill=29, waits={"seiryu_bolo": 4, "seiryu_tatsumaki": 27}, cost="EN 85"),
    "in a form": listed("nika:sun", 1, "k", level=81, mastery="Mastery 81", amount="402/560", fill=43, active=("nika_gear5",), waits={"nika_bajrang": 12}, cost="EN 145", enough=False),
    "a sword, on a console": listed("wado_ichimonji:", 2, "g", level=1, mastery="Damage 8", amount="Power x1", fill=60, waits={"wado_blaze": 9}, cost="EN 40"),
    "every slot": listed("hito:", 8, "k", level=100, mastery="Mastery 100", amount="MAX", fill=60, active=("hito_monster",), waits={"hito_rumble": 88}, cost="Leave"),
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
        draw_screen("desktop", sample(**{**st[1], **menus[1]}), 0.3, 2, boss=True, chat=(COORDS,)),
        draw_screen("tablet", sample(**{**st[2], **menus[2]}), 0.6, 2, boss=True, chat=(COORDS, "<Nami> all hands on deck!")),
        draw_screen("phone", sample(**{**st[0], **menus[0]}), 0.9, 2, doll=True, chat=(COORDS,)),
        draw_screen("small window", sample(**{**st[3], **menus[4]}), 1.2, 2, boss=True, doll=True, chat=(COORDS,), night=True),
    ]
    cw, ch = max(s.width for s in shots), max(s.height for s in shots)
    grid = Image.new("RGBA", (2 * cw + 8, 2 * ch + 8), (20, 20, 24, 255))
    for i, s in enumerate(shots):
        grid.paste(s, (i % 2 * (cw + 8), i // 2 * (ch + 8)))
    grid.save(path.replace(".png", "_screens.png"))
    print(f"wrote {path} {path.replace('.png', '_skills.png')} and {path.replace('.png', '_screens.png')}")


def draw_list(data, t, k, night):
    w, h = plan.W + 2 * plan.SPOT[0], plan.H + 2 * plan.SPOT[1]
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
        data = sample(hp=round(hp), hpt=round(hpt), hpx=f"HP {round(608 * hp / 99)}/608", en=round(en), enb=round(en), ent=round(ent), enx=f"EN {round(608 * en / 99)}/608", fd=17, sat=6, fdx="17/20", lv="Lv.52" if t > 7 else "Lv.51", xp=2 if t > 7 else round(xp), lvf="1" if up else "0", ar="12")
        img = back.copy()
        draw_hud(img, data, flags, t, k)
        frames.append(img.convert("RGB").quantize(128, dither=Image.Dither.NONE))
    frames[0].save(path, save_all=True, append_images=frames[1:], duration=round(1000 / fps), loop=0)
    print(f"wrote {path}")


def fail(text):
    raise SystemExit(f"hud check: {text}")


def check_list(ui, screen, flags):
    count = 0
    closed, bars_off = sample(), sample(show="0", **listed("pika:", 2))
    for entry in ui["skills"]["controls"][1:]:
        (name, c), = entry.items()
        for data in (closed, ""):
            if bound(c, data, flags)["#visible"]:
                fail(f"{name} shows with no list open")
        count += len(c["bindings"])
        (x, y), (w, h) = c["offset"], c["size"]
        if x < 0 or y < 0 or x + w > plan.W or y + h > plan.H:
            fail(f"{name} leaves the list")
        for data in LISTS.values():
            vals = bound(c, sample(**data), flags)
            if not vals["#visible"]:
                continue
            if c["type"] == "label":
                text = vals["#text"]
                if text_width(text) > w:
                    fail(f"{name}: {text} is too wide")
                continue
            pic = picture(vals.get("#texture", c["texture"]))
            if pic.size not in ((w * plan.T, h * plan.T), (1, 1)):
                fail(f"{name}: {vals.get('#texture')} is {pic.size}, not {(w * plan.T, h * plan.T)}")
    for sid, code in plan.CODE.items():
        for folder in ("row", "pick"):
            picture(f"{SKILLS}/{folder}/{code}")
    for key, code in plan.HEADS.items():
        picture(f"{SKILLS}/sign/{code}")
        if len(plan.MENU[key]["skills"]) + 1 > plan.SLOTS:
            fail(f"{key} has too many skills")
    for k in range(plan.XP_STEPS + 1):
        picture(f"{SKILLS}/xp/{k:02d}")
    for d in plan.HINTS:
        picture(f"{SKILLS}/row/H{d}")
    if not bound(ui["skills"]["controls"][1]["sign"], bars_off, flags)["#visible"] or evaluate(SHOW, {SRC: bars_off}):
        fail("the list needs the bars")
    icons = {"property_bag": screen["root_panel/mob_effects_renderer"]["property_bag"], "bindings": screen["root_panel/mob_effects_renderer"]["modifications"][0]["value"]}
    for data, open_ in ((bars_off, True), (closed, False), ("", False), ("other title", False)):
        for on in (True, False):
            if bound(icons, data, {EFFECTS: on})["#visible"] != (on and not open_) or bound(ui["effects"], data, {})["#visible"] != open_:
                fail(f"effect icons for {data!r}")
    return count


def check():
    ui, screen = hud_ui(), screen_ui()
    shown, off = sample(), sample(show="0")
    flags = {f: i == 0 for i, f in enumerate(FLAGS)}
    count = 0
    for entry in ui["hud"]["controls"][1:]:
        (name, c), = entry.items()
        for data in (shown, off, "", *(sample(**st) for st in STATES.values())):
            vals = bound(c, data, flags)
            if data in (off, "") and vals["#visible"]:
                fail(f"{name} shows without data")
        count += len(c["bindings"])
        (x, y), (w, h) = c["offset"], c["size"]
        if x < 0 or y < 0 or x + w > SIZE[0] or y + h > SIZE[1]:
            fail(f"{name} leaves the panel")
        if c["type"] == "image":
            pic = picture(c["texture"])
            reel = ui[c["uv"].split(".")[1]] if "uv" in c else None
            want = (w * art.T * (reel["frame_count"] if reel else 1), h * art.T)
            if pic.size != want:
                fail(f"{c['texture']} is {pic.size}, not {want}")
    count += check_list(ui, screen, flags)
    for folder, steps in (("hp", STEPS), ("en", STEPS), ("fd", FOOD_STEPS), ("sat", FOOD_STEPS), ("ring", RING_STEPS)):
        for k in range(steps + 1):
            picture(f"{TEX}/{folder}/{k:02d}")
    for f in FLAGS:
        if not bound(ui["hud"], "", {g: g == f for g in FLAGS})["#visible"]:
            fail(f"hidden with {f}")
    if bound(ui["hud"], "", dict.fromkeys(FLAGS, False))["#visible"]:
        fail("shown with no layout")
    for mode, pads in enumerate((BELOW, BELOW, BELOW - POCKET_PAD)):
        now = {f: i == mode for i, f in enumerate(FLAGS)}
        for data, want in ((shown, pads), (off, 0), ("", 0)):
            got = sum(ui[g]["size"][1] for g in ("gap", "gap_rest") if bound(ui[g], data, now)["#visible"])
            if got != want:
                fail(f"chat gap {got}, not {want}")
    for touch in (True, False):
        for data in (shown, off, ""):
            if bound(ui["boss_gap"], data, {BOSS_TOUCH: touch})["#visible"] != (touch and data == shown):
                fail("boss gap")
    for renderer, flag in VANILLA.items():
        c = {"property_bag": screen[renderer]["property_bag"], "bindings": screen[renderer]["modifications"][0]["value"]}
        for data, want in ((shown, False), (off, True), ("", True), ("other title", True)):
            for on in (True, False):
                if bound(c, data, {flag: on})["#visible"] != (want and on):
                    fail(f"{renderer} for {data!r}")
    for data, want in ((shown, True), (off, False), ("", False)):
        if bound(ui["doll"], data, {})["#visible"] != want or bound(screen["hud_player_renderer"], data, {})["#visible"] == want:
            fail("paper doll")
    for k, (start, width) in OFF.items():
        if evaluate(fld(k), {SRC: shown}) != shown[start:start + width]:
            fail(f"field {k}")
    for name, text in (("lv", "Lv.100"), ("hp", "HP 1100/1100"), ("en", "EN 1100/1100"), ("fd", "20/20"), ("ar", "99")):
        if text_width(text) > art.TEXT[name][2]:
            fail(f"{text} is too wide")
    for img, box in [(art.wheel(a), art.WHEEL_BOX) for a in range(0, 45, 5)] + [(art.shield(), art.SHIELD_BOX)]:
        x0, y0, x1, y1 = img.getbbox()
        if x0 < box[0] * art.T or y0 < box[1] * art.T or x1 > box[2] * art.T or y1 > box[3] * art.T:
            fail(f"box {box} cuts {img.getbbox()}")
    print(f"{count} bindings evaluate; {len(FIELDS)} fields read back; every texture is there")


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
