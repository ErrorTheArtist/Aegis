#!/usr/bin/env python3
import argparse
import json
import math
import re
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

import book_plan as P
from gen_hud import evaluate
from tp_kit import RP

UI = RP / "ui"
CODES = {"0": (0, 0, 0), "1": (0, 0, 170), "2": (0, 170, 0), "3": (0, 170, 170), "4": (170, 0, 0), "5": (170, 0, 170), "6": (255, 170, 0), "7": (170, 170, 170), "8": (85, 85, 85),
         "9": (85, 85, 255), "a": (85, 255, 85), "b": (85, 255, 255), "c": (255, 85, 85), "d": (255, 85, 255), "e": (255, 255, 85), "f": (255, 255, 255), "g": (221, 214, 5), "h": (227, 212, 209),
         "i": (206, 202, 202), "j": (68, 58, 59), "m": (151, 22, 7), "n": (180, 104, 77), "p": (222, 177, 45), "q": (17, 160, 54), "s": (44, 186, 168), "t": (33, 73, 123), "u": (154, 92, 198),
         "v": (235, 114, 20)}
STYLE = {"font": None, "em": 8.4}
EASES = {"linear": lambda t: t, "in_quad": lambda t: t * t, "out_quad": lambda t: 1 - (1 - t) ** 2, "in_out_sine": lambda t: (1 - math.cos(math.pi * t)) / 2}
SHAPES = [r"\(\((#[a-z_]+) - ('[^']*')\) = \1\)", r"\(not \(\((#[a-z_]+) - ('[^']*')\) = \1\)\)", r"\('%\.\d+s' \* (#[a-z_]+)\)", r"\((#[a-z_]+) - \('%\.\d+s' \* \1\)\)"]


def follow(expr):
    if not any(re.fullmatch(s, expr) for s in SHAPES):
        raise ValueError(f"the game may not follow {expr}")


def filled(expr, names):
    return re.sub(r"\$[a-z_]+", lambda m: f"'{names[m.group(0)]}'", expr)


class Page:
    def __init__(self, form, t=6.0, state=None, scroll=0.0, touch=False):
        self.defs = json.loads((UI / "truepiece_book.json").read_text())
        self.short = {k.partition("@")[0]: k for k in self.defs}
        self.form, self.t, self.state, self.scroll, self.touch = form, t, state or {}, scroll, touch
        self.out, self.room, self.seen, self.cut = [], (0, 0), {}, []

    def spec(self, key, body):
        name, _, base = key.partition("@")
        if not base:
            return name, body
        ns, _, what = base.partition(".")
        if ns == "truepiece_book":
            full = self.short[what]
            _, up = self.spec(full, self.defs[full])
            return name, {**up, **body}
        if base in ("common.button", "common.scrolling_panel", "server_form.custom_form_panel"):
            return name, {"type": base, **body}
        raise KeyError(base)

    def anim(self, ref, kind):
        t, name = self.t, ref.partition(".")[2]
        for _ in range(4000):
            a = self.defs[name]
            long = a["duration"]
            if a["anim_type"] != kind:
                raise ValueError(f"{ref} is a {a['anim_type']} animation used as {kind}")
            if t < long or "next" not in a:
                k = EASES[a.get("easing", "linear")](min(1.0, t / long))
                lo, hi = a["from"], a["to"]
                return [p + (q - p) * k for p, q in zip(lo, hi)] if isinstance(lo, list) else lo + (hi - lo) * k
            t -= long
            name = a["next"].partition(".")[2]
        raise ValueError(ref)

    def value(self, v, kind):
        return self.anim(v, kind) if isinstance(v, str) and v.startswith("@") else v

    def bind(self, c, index, held):
        props = {}
        names = {k: v for k, v in c.items() if k.startswith("$")}
        for b in [*c.get("bindings", []), *c.get("$button_bindings", [])]:
            kind = b.get("binding_type", "global")
            if kind == "collection_details":
                if index is None or b["binding_collection_name"] != held:
                    raise ValueError("a button outside its list")
                continue
            if kind == "view":
                expr = filled(b["source_property_name"], names)
                follow(expr)
                props[b["target_property_name"]] = evaluate(expr, props)
                continue
            name, to = b["binding_name"], b.get("binding_name_override", b["binding_name"])
            if kind == "collection":
                if index is None or b["binding_collection_name"] != held:
                    raise ValueError(f"{name} outside its list")
                it = self.form["items"][index]
                props[to] = {"#form_button_text": it["text"], "#form_button_texture": it.get("icon") or "", "#form_button_texture_file_system": "InPack"}[name]
            else:
                props[to] = {"#title_text": self.form["title"], "#form_text": self.form.get("body", ""), "#form_button_contents": len(self.form["items"])}[name]
        return props

    def length(self, v, whole, kids, axis, words):
        if isinstance(v, (int, float)):
            return float(v)
        if v == "default":
            return words[axis]
        total = 0.0
        for sign, part in re.findall(r"([+-]?)\s*([\w.%]+)", v):
            k = -1 if sign == "-" else 1
            total += k * (float(part[:-2]) / 100 * kids[axis] if part.endswith("%c") else float(part[:-1]) / 100 * whole[axis] if part.endswith("%") else float(part.removesuffix("px")))
        return total

    def build(self, key, body, whole, layer, alpha, index, held):
        name, c = self.spec(key, body)
        kind = c["type"]
        index = c.get("collection_index", index)
        props = self.bind(c, index, held)
        if props.get("#visible") is False:
            return None
        held = c.get("collection_name", held)
        layer += c.get("layer", 0)
        node = dict(name=name, kind=kind, spec=c, props=props, layer=layer, alpha=self.value(c.get("alpha", 1.0), "alpha"), kids=[], offset=c.get("offset", [0, 0]), index=index,
                    anchor=(c.get("anchor_to", "center"), c.get("anchor_from", "center")), clip=kind == "common.scrolling_panel")
        size = self.value(c.get("size", ["100%", "100%"]), "size")
        words = [0.0, 0.0]
        if kind == "label":
            raw = c["text"]
            text = props.get(raw, {"#title_text": self.form["title"], "#form_text": self.form.get("body", "")}.get(raw, raw))
            wide = self.length(size[0], whole, [0, 0], 0, [0, 0])
            node["lines"] = wrap(text, wide, c.get("font_scale_factor", 1.0), tuple(int(v * 255) for v in c["color"]))
            if "max_size" in c:
                most = max(1, int(c["max_size"][1] / line_height(c) + 0.35))
                if len(node["lines"]) > most:
                    self.cut.append((name, plain(text)))
                node["lines"] = node["lines"][:most]
            words = [wide, len(node["lines"]) * line_height(c)]
        children = [(k, b, index) for ch in c.get("controls", []) for k, b in ch.items()]
        if kind == "common.button":
            now = self.state.get(index if index is not None else name, "default")
            children = [x for x in children if x[0] == now or x[0] not in ("default", "hover", "pressed")]
        if kind == "common.scrolling_panel":
            children = [(f"content@{c['$scrolling_content']}", {}, index)]
        if kind == "server_form.custom_form_panel":
            node["fields"] = True
        if "factory" in c:
            children += [(f"item{i}{c['factory']['control_ids']['button']}", {}, i) for i in range(len(self.form["items"]))]
        rough = [self.length(size[i], whole, [0, 0], i, words) if "%c" not in str(size[i]) else whole[i] for i in (0, 1)]
        node["kids"] = [k for k in (self.build(k, b, rough, layer, alpha, i, held) for k, b, i in children) if k]
        across = c.get("orientation") == "horizontal"
        sizes = [k["size"] for k in node["kids"]]
        if kind == "stack_panel":
            kids = [sum(s[0] for s in sizes), max([s[1] for s in sizes], default=0)] if across else [max([s[0] for s in sizes], default=0), sum(s[1] for s in sizes)]
        else:
            kids = [max([s[i] for s in sizes], default=0) for i in (0, 1)]
        node["size"] = [self.length(size[i], whole, kids, i, words) for i in (0, 1)]
        node["across"] = across
        return node

    def place(self, n, x, y, clip):
        w, h = n["size"]
        if n["clip"]:
            clip = (x, y, x + w, y + h)
        self.out.append((n, x, y, clip))
        run = 0.0
        for k in n["kids"]:
            kw, kh = k["size"]
            (fx, fy), (tx, ty) = spot(k["anchor"][1], w, h), spot(k["anchor"][0], kw, kh)
            kx, ky = x + fx - tx + k["offset"][0], y + fy - ty + k["offset"][1]
            if n["kind"] == "stack_panel":
                if n["across"]:
                    kx, run = x + run + k["offset"][0], run + kw
                else:
                    ky, run = y + run + k["offset"][1], run + kh
            if n["clip"]:
                self.room = (kh, h)
                kx, ky = x, y - min(self.scroll, max(0, kh - h))
            self.place(k, kx, ky, clip)

    def layout(self, w, h, which="screen"):
        root = self.build(which, self.defs[which], [w, h], 0, 1.0, None, None)
        self.out = []
        if root:
            self.place(root, (w - root["size"][0]) / 2, (h - root["size"][1]) / 2, None)
        return root

    def draw(self, w, h, k, back=None, which="screen"):
        self.layout(w, h, which)
        img = back.copy() if back else Image.new("RGB", (w * k, h * k), (52, 66, 52))
        for n, x, y, clip in sorted(self.out, key=lambda e: e[0]["layer"]):
            if n["alpha"] <= 0.002 or n["size"][0] < 0.05 or n["size"][1] < 0.05:
                continue
            if n["kind"] == "image":
                self.picture(img, n, x, y, clip, k)
            elif n["kind"] == "label":
                write(img, n, x, y, clip, k)
            elif n["clip"]:
                self.bar(img, n, x, y, k)
            elif n["kind"] == "custom":
                stand(img, x + n["size"][0] / 2, y + n["size"][1] / 2, n["size"][1], k)
            elif n.get("fields"):
                fields(img, self.form, x, y, n["size"][0], n["size"][1], k)
        return img

    def bar(self, img, n, x, y, k):
        whole, seen = self.room
        if whole <= seen + 0.5 or self.touch:
            return
        right = x + n["size"][0]
        for name, top, long in (("rail", 0, seen), ("knob", min(self.scroll, whole - seen) * seen / whole, seen * seen / whole)):
            art = self.defs[name]
            tex = texture(art["texture"]).resize((round(art["size"][0] * k), max(1, round(long * k))), Image.BOX)
            img.paste(tex, (round((right - art["size"][0]) * k), round((y + top) * k)), tex)

    def picture(self, img, n, x, y, clip, k):
        c = n["spec"]
        path = n["props"].get("#texture", c["texture"])
        tex = texture(path)
        if "uv" in c:
            u, v = c["uv"]
            tex = tex.crop((u, v, u + c["uv_size"][0], v + c["uv_size"][1]))
        w, h = n["size"]
        self.seen[path] = (tex.size, (w, h))
        x0, y0, x1, y1 = round(x * k), round(y * k), round((x + w) * k), round((y + h) * k)
        if x1 <= x0 or y1 <= y0:
            return
        top = tex.resize((x1 - x0, y1 - y0), Image.BILINEAR if tex.width < (x1 - x0) else Image.BOX)
        if n["alpha"] < 1:
            top.putalpha(top.getchannel("A").point(lambda v: int(v * n["alpha"])))
        paste(img, top, x0, y0, clip, k)


def paste(img, top, x, y, clip, k):
    if clip:
        a, b, c, d = (round(v * k) for v in clip)
        m = Image.new("L", top.size, 0)
        m.paste(255, (max(0, a - x), max(0, b - y), max(0, min(top.width, c - x)), max(0, min(top.height, d - y))))
        top = Image.composite(top, Image.new("RGBA", top.size, (0, 0, 0, 0)), m)
    img.paste(top, (x, y), top)


def texture(path, cache={}):
    if path not in cache:
        cache[path] = Image.open(RP / f"{path}.png").convert("RGBA")
    return cache[path]


def spot(anchor, w, h):
    y = {"top": 0, "bottom": h}.get(anchor.split("_")[0], h / 2)
    x = w if "right" in anchor else 0 if "left" in anchor else w / 2
    return x, y


def font(px, cache={}):
    if px not in cache:
        cache[px] = ImageFont.truetype(STYLE["font"], px) if STYLE["font"] else ImageFont.load_default(px)
    return cache[px]


def reach(ch, cache={}):
    if ch not in cache:
        cache[ch] = font(64).getlength(ch) / 64
    return cache[ch]


def line_height(c):
    return 10 * c.get("font_scale_factor", 1.0) + c.get("line_padding", 0)


def plain(text):
    return re.sub("§.", "", text)


def runs(text, color):
    out, now, bold, i = [], color, False, 0
    while i < len(text):
        if text[i] == P.FLAG and i + 1 < len(text):
            ch = text[i + 1]
            now, bold = (CODES[ch], bold) if ch in CODES else (color, False) if ch == "r" else (now, bold or ch == "l")
            i += 2
            continue
        out.append((text[i], now, bold))
        i += 1
    return out


def wide_of(run, scale):
    return sum(reach(ch) + (0.06 if b else 0) for ch, _, b in run) * STYLE["em"] * scale


def wrap(text, wide, scale, color):
    lines = []
    parts = [[]]
    for g in runs(text, color):
        if g[0] == "\n":
            parts.append([])
        else:
            parts[-1].append(g)
    for part in parts:
        line, word = [], []
        for g in [*part, (" ", color, False)]:
            if g[0] != " ":
                word.append(g)
                continue
            if line and wide_of(line + word, scale) > wide:
                lines.append(line)
                line = []
            line = line + word + [g]
            word = []
        lines.append(line[:-1])
    return lines


def write(img, n, x, y, clip, k):
    c = n["spec"]
    scale = c.get("font_scale_factor", 1.0)
    f = font(max(4, STYLE["em"] * scale * k))
    top = Image.new("RGBA", (max(1, round(n["size"][0] * k) + 8), max(1, round(len(n["lines"]) * line_height(c) * k) + 8)), (0, 0, 0, 0))
    d = ImageDraw.Draw(top)
    for i, line in enumerate(n["lines"]):
        while line and line[-1][0] == " ":
            line = line[:-1]
        long = wide_of(line, scale) * k
        at = {"left": 0, "center": (n["size"][0] * k - long) / 2, "right": n["size"][0] * k - long}[c.get("text_alignment", "left")]
        base = (i * line_height(c) + 8.0 * scale) * k
        for ch, col, bold in line:
            if c.get("shadow"):
                d.text((at + 0.9 * scale * k, base + 0.9 * scale * k), ch, font=f, fill=(*(v // 4 for v in col), 255), anchor="ls")
            d.text((at, base), ch, font=f, fill=(*col, 255), anchor="ls")
            if bold:
                d.text((at + 0.4 * k * scale, base), ch, font=f, fill=(*col, 255), anchor="ls")
            at += (reach(ch) + (0.06 if bold else 0)) * STYLE["em"] * scale * k
    paste(img, top, round(x * k), round(y * k), clip, k)


def stand(img, cx, cy, size, k):
    unit = size / 30 * 60 / 32 * k
    x0, y0 = cx * k, (cy - size / 30 * 16) * k
    d = ImageDraw.Draw(img)
    for x, y, w, h, c in ((-4, 0, 8, 8, (222, 164, 122)), (-4, 0, 8, 2.4, (52, 38, 44)), (-4, 0, 1, 4, (52, 38, 44)), (3, 0, 1, 4, (52, 38, 44)), (-4, 8, 8, 12, (238, 230, 214)), (-4, 17, 8, 2, (226, 150, 58)),
                          (-8, 8, 4, 12, (222, 164, 122)), (4, 8, 4, 12, (206, 146, 108)), (-4, 20, 4, 12, (92, 78, 74)), (0, 20, 4, 12, (78, 66, 62)), (-4, 28, 8, 4, (74, 46, 36)), (-2.6, 4, 1.6, 1, (250, 248, 244)),
                          (1, 4, 1.6, 1, (250, 248, 244)), (-1.8, 4, 0.8, 1, (54, 84, 130)), (1, 4, 0.8, 1, (54, 84, 130))):
        d.rectangle((x0 + x * unit, y0 + y * unit, x0 + (x + w) * unit - 1, y0 + (y + h) * unit - 1), fill=c)


def fields(img, form, x, y, w, h, k):
    d = ImageDraw.Draw(img)
    at = y + 3
    for f in form.get("fields", []):
        if at > y + h - 20:
            break
        lab = {"spec": {"font_scale_factor": 1.0, "color": [1, 1, 1], "shadow": False}, "size": [w - 30, 10], "lines": wrap(f["label"], w - 34, 1.0, (255, 255, 255))[:1]}
        write(img, lab, x + (30 if f["kind"] == "toggle" else 4), at + (3 if f["kind"] == "toggle" else 0), (x, y, x + w, y + h), k)
        if f["kind"] == "toggle":
            d.rectangle([v * k for v in (x + 4, at, x + 26, at + 13)], fill=(150, 150, 154), outline=(20, 20, 24))
            d.rectangle([v * k for v in ((x + 14 if f.get("value") else x + 4), at, (x + 26 if f.get("value") else x + 16), at + 13)], fill=(222, 222, 226), outline=(20, 20, 24))
            at += 18
        else:
            d.rectangle([v * k for v in (x + 4, at + 12, x + w - 8, at + 26)], fill=(60, 60, 64), outline=(180, 180, 184))
            at += 31


def scene(w, h, k):
    img = Image.new("RGB", (w * k, h * k))
    d = ImageDraw.Draw(img)
    for i in range(h * k):
        t = i / (h * k)
        c = (120 - 60 * t, 158 - 70 * t, 200 - 120 * t) if t < 0.55 else (86 - 40 * t, 118 - 50 * t, 60 - 20 * t)
        d.line((0, i, w * k, i), fill=tuple(int(v * 0.30) for v in c))
    return img


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("forms")
    ap.add_argument("-o", required=True)
    ap.add_argument("--only", default="")
    ap.add_argument("--size", default="427x240")
    ap.add_argument("--k", type=int, default=3)
    ap.add_argument("--cols", type=int, default=2)
    ap.add_argument("--t", type=float, default=6.0)
    ap.add_argument("--font", default="")
    ap.add_argument("--em", type=float, default=8.4)
    ap.add_argument("--touch", action="store_true")
    a = ap.parse_args()
    STYLE.update(font=a.font or None, em=a.em)
    w, h = map(int, a.size.split("x"))
    forms = json.loads(Path(a.forms).read_text())
    names = [n for n in a.only.split(",") if n] or list(forms)
    back = scene(w, h, a.k)
    shots = []
    for n in names:
        f = forms[n]
        page = Page(f, a.t, {int(i): v for i, v in f.get("state", {}).items()}, f.get("scroll", 0), a.touch)
        shots.append(page.draw(w, h, a.k, back, "desk" if "fields" in f else "screen"))
        if page.cut:
            print(n, "cut:", page.cut)
    rows = (len(shots) + a.cols - 1) // a.cols
    out = Image.new("RGB", (w * a.k * min(a.cols, len(shots)), h * a.k * rows))
    for i, s in enumerate(shots):
        out.paste(s, (i % a.cols * w * a.k, i // a.cols * h * a.k))
    out.save(a.o)
