import argparse
import json
import math
import re
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import path_plan as Q
import record_plan as R
from sculpt import RP

UI = RP / "ui"
CODES = {"0": (0, 0, 0), "1": (0, 0, 170), "2": (0, 170, 0), "3": (0, 170, 170), "4": (170, 0, 0), "5": (170, 0, 170), "6": (255, 170, 0), "7": (170, 170, 170), "8": (85, 85, 85),
         "9": (85, 85, 255), "a": (85, 255, 85), "b": (85, 255, 255), "c": (255, 85, 85), "d": (255, 85, 255), "e": (255, 255, 85), "f": (255, 255, 255)}
EASE = {"linear": lambda t: t, "in_quad": lambda t: t * t, "out_quad": lambda t: 1 - (1 - t) ** 2, "in_cubic": lambda t: t ** 3, "out_cubic": lambda t: 1 - (1 - t) ** 3,
        "in_out_sine": lambda t: 0.5 - 0.5 * math.cos(math.pi * t)}
TOKEN = re.compile(r"\s*(?:'([^']*)'|(#[a-z_]+)|(\d+)|(not|and|or)\b|([()=+\-*]))")
FONT = {}
EM = [8.4]


def tokens(expr):
    out, i = [], 0
    while i < len(expr):
        m = TOKEN.match(expr, i)
        if not m:
            if expr[i:].strip():
                raise ValueError(f"cannot read {expr[i:]!r}")
            break
        s, prop, num, word, op = m.groups()
        out.append(("str", s) if s is not None else ("prop", prop) if prop else ("num", num) if num else ("word", word) if word else ("op", op))
        i = m.end()
    return out


def evaluate(expr, props):
    t, at = tokens(expr), [0]

    def peek():
        return t[at[0]] if at[0] < len(t) else (None, None)

    def take(kind, val):
        if peek() == (kind, val):
            at[0] += 1
            return True
        return False

    def either():
        v = both()
        while take("word", "or"):
            v = both() or v
        return v

    def both():
        v = negate()
        while take("word", "and"):
            v = negate() and v
        return v

    def negate():
        return not negate() if take("word", "not") else same()

    def same():
        v = total()
        return v == total() if take("op", "=") else v

    def total():
        v = scaled()
        while peek() in (("op", "+"), ("op", "-")):
            op = peek()[1]
            at[0] += 1
            r = scaled()
            v = v + r if op == "+" else v.replace(r, "") if r else v
        return v

    def scaled():
        v = atom()
        while take("op", "*"):
            r = atom()
            v = r.encode()[: int(re.fullmatch(r"%\.(\d+)s", v).group(1))].decode(errors="ignore")
        return v

    def atom():
        kind, val = peek()
        at[0] += 1
        if (kind, val) == ("op", "("):
            v = either()
            if not take("op", ")"):
                raise ValueError(f"unclosed bracket in {expr}")
            return v
        if kind == "prop":
            return props[val]
        if kind in ("str", "num"):
            return val
        raise ValueError(f"unexpected {val!r} in {expr}")

    v = either()
    if at[0] != len(t):
        raise ValueError(f"left over in {expr}")
    return v


def look(title):
    return "jujutsu_path.json" if title.startswith("".join(R.FLAG + c for c in Q.MAGIC)) else "jujutsu_record.json"


class Screen:
    def __init__(self, form, t=9.0, state=None, scroll=0.0):
        self.defs = json.loads((UI / look(form["title"])).read_text())
        self.ns = self.defs["namespace"]
        self.form, self.t, self.state, self.scroll = form, t, state or {}, scroll
        self.out = []
        self.seen = {}

    def spec(self, key, body):
        name, _, base = key.partition("@")
        if not base:
            return name, body
        ns, _, what = base.partition(".")
        if ns == self.ns:
            _, up = self.spec(what, self.defs[what]) if what in self.defs else (None, None)
            if up is None:
                raise KeyError(base)
            return name, {**up, **body}
        if base in ("common.button", "common.scrolling_panel"):
            return name, {"type": base, **body}
        raise KeyError(base)

    def anim(self, ref):
        t = self.t
        name = ref.partition(".")[2]
        for _ in range(4000):
            a = self.defs[name]
            if a["anim_type"] == "flip_book":
                f = int(t * a["fps"]) % a["frame_count"]
                return a["anim_type"], [a["initial_uv"][0] + f * a["frame_step"], a["initial_uv"][1]]
            long = a["duration"]
            if t < long or "next" not in a:
                k = EASE[a.get("easing", "linear")](min(1.0, t / long))
                lo, hi = a["from"], a["to"]
                return a["anim_type"], [p + (q - p) * k for p, q in zip(lo, hi)] if isinstance(lo, list) else lo + (hi - lo) * k
            t -= long
            name = a["next"].partition(".")[2]
        raise ValueError(ref)

    def value(self, v, kind):
        if isinstance(v, str) and v.startswith("@"):
            got, out = self.anim(v)
            if got != kind and not (kind == "uv" and got == "flip_book"):
                raise ValueError(f"{v} is a {got} animation used as {kind}")
            return out
        return v

    def bind(self, c, index):
        props = {}
        for b in c.get("bindings", []) + c.get("$button_bindings", []):
            kind = b.get("binding_type", "global")
            if kind == "collection_details":
                continue
            if kind == "view":
                props[b["target_property_name"]] = evaluate(b["source_property_name"], props)
                continue
            name, to = b["binding_name"], b.get("binding_name_override", b["binding_name"])
            if kind == "collection":
                if index is None:
                    raise ValueError(f"{name} outside a list")
                it = self.form["items"][index]
                props[to] = {"#form_button_text": it.get("text", ""), "#form_button_texture": it.get("icon", ""), "#form_button_texture_file_system": "InPack"}[name]
            else:
                props[to] = {"#title_text": self.form["title"], "#form_text": self.form["body"], "#form_button_contents": len(self.form["items"])}[name]
        return props

    def length(self, v, whole, kids, axis, words):
        if isinstance(v, (int, float)):
            return float(v)
        if v == "default":
            return words[axis]
        total = 0.0
        for sign, part in re.findall(r"([+-]?)\s*([\w.%]+)", v):
            k = -1 if sign == "-" else 1
            if part.endswith("%c"):
                total += k * float(part[:-2]) / 100 * kids[axis]
            elif part.endswith("%"):
                total += k * float(part[:-1]) / 100 * whole[axis]
            else:
                total += k * float(part.removesuffix("px"))
        return total

    def build(self, key, body, whole, layer, alpha, index):
        name, c = self.spec(key, body)
        kind = c["type"]
        props = self.bind(c, index)
        if props.get("#visible") is False or c.get("visible") is False:
            return None
        layer += c.get("layer", 0)
        a = c.get("alpha", 1.0)
        a = self.value(a, "alpha")
        node = dict(name=name, kind=kind, spec=c, props=props, layer=layer, alpha=a, kids=[], offset=self.value(c.get("offset", [0, 0]), "offset"),
                    anchor=(c.get("anchor_to", "center"), c.get("anchor_from", "center")), clip=False)
        size = self.value(c.get("size", ["100%", "100%"]), "size")
        words = [0.0, 0.0]
        if kind == "label":
            text = props.get("#text", props.get(c["text"], c["text"]))
            wide = self.length(size[0], whole, [0, 0], 0, [0, 0])
            node["lines"] = wrap(text, wide, c.get("font_scale_factor", 1.0), tuple(int(v * 255) for v in c["color"]))
            if "max_size" in c:
                node["cut"] = len(node["lines"]) > max(1, round(c["max_size"][1] / line_height(c)))
                node["lines"] = node["lines"][: max(1, int(c["max_size"][1] / line_height(c) + 0.35))]
            words = [wide, len(node["lines"]) * line_height(c)]
        children = []
        for ch in c.get("controls", []):
            (k, b), = ch.items()
            children.append((k, b, index))
        if kind == "common.button":
            state = self.state.get(index if index is not None else name, "default")
            keep = [x for x in children if x[0] == state] + [x for x in children if x[0] not in ("default", "hover", "pressed")]
            children = keep
        if kind == "common.scrolling_panel":
            children = [(f"content@{c['$scrolling_content']}", {}, index)]
            node["clip"] = True
        if "factory" in c:
            for i, it in enumerate(self.form["items"]):
                children.append((f"item{i}{c['factory']['control_ids'][it['kind']]}", {}, i))
        fixed = [0.0, 0.0]
        rough = [self.length(size[i], whole, [0, 0], i, words) if "%c" not in str(size[i]) else whole[i] for i in (0, 1)]
        for k, b, i in children:
            kid = self.build(k, b, rough, layer, alpha, i)
            if kid:
                node["kids"].append(kid)
        across = c.get("orientation") == "horizontal"
        if kind == "stack_panel":
            sizes = [k["size"] for k in node["kids"]]
            fixed = [sum(s[0] for s in sizes), max([s[1] for s in sizes], default=0)] if across else [max([s[0] for s in sizes], default=0), sum(s[1] for s in sizes)]
        else:
            fixed = [max([k["size"][i] for k in node["kids"]], default=0) for i in (0, 1)]
        node["size"] = [self.length(size[i], whole, fixed, i, words) for i in (0, 1)]
        node["across"] = across
        return node

    def place(self, n, x, y, clip):
        c = n["spec"]
        w, h = n["size"]
        if n["clip"]:
            box = (x, y, x + w, y + h)
            clip = box if clip is None else (max(clip[0], x), max(clip[1], y), min(clip[2], x + w), min(clip[3], y + h))
        self.out.append((n, x, y, clip))
        run = 0.0
        for k in n["kids"]:
            kw, kh = k["size"]
            fx, fy = spot(k["anchor"][1], w, h)
            tx, ty = spot(k["anchor"][0], kw, kh)
            kx, ky = x + fx - tx + k["offset"][0], y + fy - ty + k["offset"][1]
            if n["kind"] == "stack_panel":
                if n["across"]:
                    kx, run = x + run, run + kw
                else:
                    ky, run = y + run, run + kh
            if n["kind"] == "common.scrolling_panel":
                kx, ky = x, y - min(self.scroll, max(0, kh - h))
                self.room = (kh, h)
            self.place(k, kx, ky, clip)

    def layout(self, w, h):
        root = self.build("screen", self.defs["screen"], [w, h], 0, 1.0, None)
        self.out = []
        self.place(root, (w - root["size"][0]) / 2, (h - root["size"][1]) / 2, None)
        return root

    def draw(self, w, h, k, back=(96, 128, 84)):
        self.layout(w, h)
        img = Image.new("RGB", (w * k, h * k), back)
        for n, x, y, clip in sorted(self.out, key=lambda e: e[0]["layer"]):
            c = n["spec"]
            if n["alpha"] <= 0.002 or n["size"][0] < 0.05 or n["size"][1] < 0.05:
                continue
            if n["kind"] == "image":
                self.picture(img, n, x, y, clip, k)
            elif n["kind"] == "label":
                write(img, n, x, y, clip, k)
            elif n["kind"] == "common.scrolling_panel":
                self.bar(img, n, x, y, k)
            elif n["kind"] == "custom":
                stand(img, x + n["size"][0] / 2, y + n["size"][1] / 2, n["size"][1], k)
        return img

    def bar(self, img, n, x, y, k):
        whole, seen = self.room
        if whole <= seen + 0.5:
            return
        w = n["size"][0]
        for name, top, long in (("track", 0, seen), ("thumb", min(self.scroll, whole - seen) * seen / whole, seen * seen / whole)):
            art = self.defs[name]
            wide = art["size"][0]
            tex = texture(art["texture"]).resize((round(wide * k), max(1, round(long * k))), Image.BOX)
            paste(img, tex, round((x + w - 2 - wide / 2) * k), round((y + top) * k), None, k)

    def picture(self, img, n, x, y, clip, k):
        c = n["spec"]
        path = n["props"].get("#texture", c["texture"])
        tex = texture(path)
        if "uv" in c:
            u, v = self.value(c["uv"], "uv")
            uw, uh = c["uv_size"]
            tex = tex.crop((u, v, u + uw, v + uh))
        w, h = n["size"]
        self.seen[path] = (tex.size, (w, h))
        x0, y0, x1, y1 = round(x * k), round(y * k), round((x + w) * k), round((y + h) * k)
        if x1 <= x0 or y1 <= y0:
            return
        top = tex.resize((x1 - x0, y1 - y0), Image.BILINEAR if tex.width < (x1 - x0) else Image.BOX)
        if "color" in c:
            top = Image.merge("RGBA", [ch.point(lambda v, m=m: int(v * m)) for ch, m in zip(top.split(), (*c["color"], 1.0))])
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
    x = w if anchor.endswith("right") or anchor.startswith("right") else 0 if anchor.endswith("left") or anchor.startswith("left") else w / 2
    return x, y


def reach(ch, px):
    return font(px).getlength(ch)


def font(px):
    if px not in FONT:
        path = FONT.get("path")
        FONT[px] = ImageFont.truetype(path, px) if path else ImageFont.load_default(px)
    return FONT[px]


def line_height(c):
    return 10 * c.get("font_scale_factor", 1.0) + c.get("line_padding", 0)


def runs(text, color):
    out, now, bold, i = [], color, False, 0
    while i < len(text):
        if text[i] == R.FLAG and i + 1 < len(text):
            ch = text[i + 1]
            now, bold = (CODES[ch], False) if ch in CODES else (color, False) if ch == "r" else (now, bold or ch == "l")
            i += 2
            continue
        out.append((text[i], now, bold))
        i += 1
    return out


def wide_of(run, scale):
    return sum(reach(ch, 64) for ch, _, _ in run) / 64 * EM[0] * scale


def wrap(text, wide, scale, color):
    lines = []
    for part in split(runs(text, color)):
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


def split(run):
    out = [[]]
    for g in run:
        if g[0] == "\n":
            out.append([])
        else:
            out[-1].append(g)
    return out


def write(img, n, x, y, clip, k):
    c = n["spec"]
    scale = c.get("font_scale_factor", 1.0)
    f = font(max(4, EM[0] * scale * k))
    top = Image.new("RGBA", (max(1, round(n["size"][0] * k) + 8), max(1, round(len(n["lines"]) * line_height(c) * k) + 8)), (0, 0, 0, 0))
    d = ImageDraw.Draw(top)
    for i, line in enumerate(n["lines"]):
        long = sum(f.getlength(ch) for ch, _, _ in line)
        at = {"left": 0, "center": (n["size"][0] * k - long) / 2, "right": n["size"][0] * k - long}[c.get("text_alignment", "left")]
        base = (i * line_height(c) + 8.0 * scale) * k
        for ch, col, bold in line:
            d.text((at, base), ch, font=f, fill=(*col, 255), anchor="ls")
            if bold:
                d.text((at + 0.35 * k * scale, base), ch, font=f, fill=(*col, 255), anchor="ls")
            at += f.getlength(ch)
    paste(img, top, round(x * k), round(y * k), clip, k)


def stand(img, cx, cy, size, k):
    unit = size / 30 * 60 / 32 * k
    x0, y0 = cx * k, (cy - size / 30 * 16) * k
    d = ImageDraw.Draw(img)
    for x, y, w, h, c in ((-4, 0, 8, 8, (196, 148, 118)), (-4, 0, 8, 2.4, (62, 40, 28)), (-4, 8, 8, 12, (32, 30, 52)), (-8, 8, 4, 12, (38, 36, 62)), (4, 8, 4, 12, (26, 24, 44)),
                          (-4, 20, 4, 12, (24, 22, 38)), (0, 20, 4, 12, (18, 17, 30)), (-2.6, 4, 1.6, 1, (240, 240, 250)), (1, 4, 1.6, 1, (240, 240, 250)), (-0.5, 9, 1, 2, (232, 190, 80))):
        d.rectangle((x0 + x * unit, y0 + y * unit, x0 + (x + w) * unit - 1, y0 + (y + h) * unit - 1), fill=c)


def pages(path):
    return json.loads(Path(path).read_text())


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("forms")
    ap.add_argument("-o", required=True)
    ap.add_argument("--only", default="")
    ap.add_argument("--size", default="427x240")
    ap.add_argument("--k", type=int, default=3)
    ap.add_argument("--cols", type=int, default=2)
    ap.add_argument("--t", type=float, default=4.4)
    ap.add_argument("--font", default="")
    ap.add_argument("--em", type=float, default=8.4)
    a = ap.parse_args()
    EM[0] = a.em
    if a.font:
        FONT["path"] = a.font
    w, h = map(int, a.size.split("x"))
    forms = pages(a.forms)
    names = [n for n in a.only.split(",") if n] or list(forms)
    shots = [Screen(forms[n], a.t, {int(k): v for k, v in forms[n].get("state", {}).items()}).draw(w, h, a.k) for n in names]
    rows = (len(shots) + a.cols - 1) // a.cols
    o = Image.new("RGB", (w * a.k * min(a.cols, len(shots)), h * a.k * rows))
    for i, s in enumerate(shots):
        o.paste(s, (i % a.cols * w * a.k, i // a.cols * h * a.k))
    o.save(a.o)
