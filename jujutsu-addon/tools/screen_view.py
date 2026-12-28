import json
import math
import re
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from sculpt import RP

ENV = {"$desktop_screen": True, "$pocket_screen": False, "$touch": False, "$education_edition": False, "$win10_edition": True, "$is_ps4": False, "$is_ps5": False, "$console_edition": False,
       "$pocket_edition": False, "$is_editor_mode_enabled": False, "$is_low_memory_device": False, "$fire_tv": False, "$ios": False, "$build_platform_UWP": False, "$xbox_one": False,
       "$is_holographic": False, "$apple_tv": False, "$gear_vr": False, "$oculus_rift": False, "$is_publish": True, "$is_settings_mode": False, "$is_ps": False, "$is_xbox": False,
       "$nx": False, "$ps4": False, "$trial": False, "$supports_mouse": True, "$store_disabled": False, "$is_berwick": False, "$mouse_supported": True}
SPOT = {"top_left": (0, 0), "top_middle": (0.5, 0), "top_right": (1, 0), "left_middle": (0, 0.5), "center": (0.5, 0.5), "right_middle": (1, 0.5), "bottom_left": (0, 1), "bottom_middle": (0.5, 1),
        "bottom_right": (1, 1)}
WIDE = {**dict.fromkeys("i.,'!:;|", 2), "l": 3, "`": 3, **dict.fromkeys('It[]" ', 4), **dict.fromkeys("fk(){}<>*", 5), "@": 7, "~": 7}
TOKEN = re.compile(r"\s*(?:'([^']*)'|([#$][A-Za-z0-9_|]+)|(\d+(?:\.\d+)?)|(not|and|or|true|false)\b|(>=|<=|[()=+\-*/<>%]))")
TERM = re.compile(r"([+-]?)\s*(\d+(?:\.\d+)?)\s*(%cm|%sm|%c|%x|%y|%|px)?")


def strip(text):
    out, i, n = [], 0, len(text)
    while i < n:
        c = text[i]
        if c == '"':
            j = i + 1
            while text[j] != '"':
                j += 2 if text[j] == "\\" else 1
            out.append(text[i:j + 1])
            i = j + 1
        elif text.startswith("//", i):
            i = text.find("\n", i)
            i = n if i < 0 else i
        elif text.startswith("/*", i):
            i = text.index("*/", i) + 2
        else:
            out.append(c)
            i += 1
    return re.sub(r"([}\]])(\s*[{\"])", r"\1,\2", re.sub(r",(\s*[\]}])", r"\1", "".join(out)))


def read(path):
    return json.loads(strip(path.read_text(encoding="utf-8-sig")), strict=False)


def tokens(expr):
    out, i = [], 0
    while i < len(expr):
        m = TOKEN.match(expr, i)
        if not m:
            if expr[i:].strip():
                raise ValueError(f"cannot read {expr[i:]!r} in {expr!r}")
            break
        s, name, num, word, op = m.groups()
        out.append(("str", s) if s is not None else ("name", name) if name else ("num", float(num)) if num else ("word", word) if word else ("op", op))
        i = m.end()
    return out


def evaluate(expr, look):
    if not isinstance(expr, str):
        return expr
    t, at = tokens(expr), [0]

    def peek():
        return t[at[0]] if at[0] < len(t) else (None, None)

    def take(*vals):
        if peek()[0] in ("op", "word") and peek()[1] in vals:
            at[0] += 1
            return t[at[0] - 1][1]
        return None

    def either():
        v = both()
        while take("or"):
            v = both() or v
        return v

    def both():
        v = negate()
        while take("and"):
            v = negate() and v
        return v

    def negate():
        return not negate() if take("not") else same()

    def same():
        v = total()
        op = take("=", "<", ">", "<=", ">=")
        if not op:
            return v
        r = total()
        if op == "=":
            return v == r
        v, r = v or 0, r or 0
        return {"<": v < r, ">": v > r, "<=": v <= r, ">=": v >= r}[op]

    def total():
        v = scaled()
        while True:
            op = take("+", "-")
            if not op:
                return v
            r = scaled()
            if isinstance(v, str) or isinstance(r, str):
                v, r = str(v if v is not None else ""), str(r if r is not None else "")
                v = v + r if op == "+" else v.replace(r, "") if r else v
            else:
                v = (v or 0) + (r or 0) if op == "+" else (v or 0) - (r or 0)

    def scaled():
        v = atom()
        while True:
            op = take("*", "/", "%")
            if not op:
                return v
            r = atom()
            cut = re.fullmatch(r"%\.(\d+)s", v) if isinstance(v, str) else None
            v = str(r or "").encode()[: int(cut.group(1))].decode(errors="ignore") if cut else (v or 0) * (r or 0) if op == "*" else (v or 0) / (r or 1)

    def atom():
        kind, val = peek()
        at[0] += 1
        if (kind, val) == ("op", "("):
            v = either()
            if not take(")"):
                raise ValueError(f"unclosed bracket in {expr}")
            return v
        if (kind, val) == ("op", "-"):
            return -atom()
        if kind == "name":
            return look(val)
        if kind == "word":
            return val == "true"
        if kind in ("str", "num"):
            return val
        raise ValueError(f"unexpected {val!r} in {expr}")

    v = either()
    if at[0] != len(t):
        raise ValueError(f"left over in {expr}")
    return v


def split(key):
    name, _, base = key.partition("@")
    return name, base


class Pack:
    def __init__(self, game, ours=RP):
        self.roots = [r for r in (ours, game) if r]
        self.defs, self.globals = {}, {}
        for root in (game, ours):
            if not root:
                continue
            ui = root / "ui"
            if (ui / "_global_variables.json").exists():
                self.globals.update(read(ui / "_global_variables.json"))
            listed = {root / p for p in read(ui / "_ui_defs.json")["ui_defs"]} if (ui / "_ui_defs.json").exists() else set()
            for path in sorted(listed | (set(ui.glob("*.json")) if root == ours else set())):
                if path.name.startswith("_") or not path.exists() or path.parent != ui:
                    continue
                body = read(path)
                ns = body.pop("namespace", None)
                if ns:
                    self.merge(ns, body)
        self.pics = {}

    def merge(self, ns, body):
        known = self.defs.setdefault(ns, {})
        for key, props in body.items():
            name, base = split(key)
            if "/" in name:
                self.patch(self.child(known, name.split("/")), props)
            elif name in known:
                old = known[name]
                self.patch(old[1], props)
                known[name] = (base or old[0], old[1])
            else:
                known[name] = (base, dict(props) if isinstance(props, dict) else props)

    @staticmethod
    def child(known, path):
        body = known[path[0]][1]
        for step in path[1:]:
            for entry in body["controls"]:
                (key, val), = entry.items()
                if split(key)[0] == step:
                    body = val
                    break
            else:
                raise KeyError("/".join(path))
        return body

    @staticmethod
    def patch(old, new):
        for k, v in new.items():
            if k != "modifications":
                old[k] = v
                continue
            for m in v:
                arr = old.setdefault(m["array_name"], [])
                val = m["value"] if isinstance(m["value"], list) else [m["value"]]
                op = m["operation"]
                if op == "insert_back":
                    arr.extend(val)
                elif op == "insert_front":
                    arr[:0] = val
                else:
                    raise ValueError(op)

    def full(self, ns, name):
        base, body = self.defs[ns][name]
        out = {}
        if base:
            bns, _, bname = base.rpartition(".")
            out = self.full(bns or ns, bname)
        for k, v in body.items():
            out[k] = (v, ns)
        return out

    def texture(self, name):
        if name in self.pics:
            return self.pics[name]
        stem = name[:-4] if name.endswith(".png") else name
        for root in self.roots:
            path = root / f"{stem}.png"
            if path.exists():
                side = root / f"{stem}.json"
                self.pics[name] = (Image.open(path).convert("RGBA"), read(side) if side.exists() else {}, root)
                return self.pics[name]
        self.pics[name] = None
        return None


class Node:
    __slots__ = ("name", "type", "p", "kids", "vars", "props", "rect", "path")


class View:
    def __init__(self, pack, size, data=None, env=None, items=None, t=0.0):
        self.pack, self.size, self.t = pack, size, t
        self.data = data or {}
        self.items = items or {}
        self.env = {**{k: v for k, v in pack.globals.items() if k.startswith("$")}, **ENV, **(env or {})}
        self.unknown, self.missing = {}, set()

    def var(self, scope, name):
        if name in scope:
            return scope[name]
        return self.env.get(name)

    def value(self, v, scope):
        if isinstance(v, str):
            if v.startswith("$") and re.fullmatch(r"\$[A-Za-z0-9_]+", v):
                return self.var(scope, v)
            if "$" in v and v.startswith("("):
                v = re.sub(r"\$[A-Za-z0-9_]+", lambda m: self.var(scope, m[0]) if str(self.var(scope, m[0])).startswith("#") else m[0], v)
            if "$" in v and "#" not in v and v.startswith("("):
                return evaluate(v, lambda n: self.var(scope, n))
            if v.startswith("(") and "#" not in v and re.match(r"\((not|true|false)\b", v):
                return evaluate(v, lambda n: self.var(scope, n))
            return v
        if isinstance(v, list):
            return [self.value(x, scope) for x in v]
        return v

    def scoped(self, merged, outer):
        scope = dict(outer)
        own = {k: v[0] for k, v in merged.items() if k.startswith("$")}
        for k, v in own.items():
            if k.endswith("|default") and k[:-8] not in own and k[:-8] not in outer:
                scope[k[:-8]] = self.value(v, scope)
        for k, v in own.items():
            if not k.endswith("|default"):
                scope[k] = self.value(v, outer if v == k else scope)
        for group in merged.get("variables", ([], ""))[0] if isinstance(merged.get("variables", ([], ""))[0], list) else [merged["variables"][0]]:
            need = group.get("requires")
            if need is None or evaluate(need, lambda n: self.var(scope, n)):
                for k, v in group.items():
                    if k.startswith("$"):
                        scope[k] = self.value(v, scope)
        return scope

    def prop(self, name, where):
        coll, index = where
        for key in ((coll, index, name), (coll, name), name):
            if key in self.data:
                v = self.data[key]
                return v(index) if callable(v) else v
        self.unknown[name] = self.unknown.get(name, 0) + 1
        return None

    def bind(self, merged, scope, where, siblings):
        out = dict(self.value(merged["property_bag"][0], scope)) if "property_bag" in merged else {}
        out = {k: self.value(v, scope) for k, v in out.items()}
        for b in self.value(merged.get("bindings", ([], ""))[0], scope) or []:
            b = {k: self.value(v, scope) for k, v in b.items()}
            if b.get("ignored") is True or b.get("binding_type") in ("collection_details", "none"):
                continue
            if b.get("binding_type") == "view":
                src = b.get("source_control_name")
                pool = siblings.get(src, {}) if src else out

                def look(n, pool=pool, src=src):
                    if n.startswith("$"):
                        return self.var(scope, n)
                    return pool[n] if n in pool else None if src else self.prop(n, where)

                out[b["target_property_name"]] = evaluate(b["source_property_name"], look)
                continue
            name = b.get("binding_name")
            if name in (None, ""):
                continue
            if isinstance(name, bool):
                out[b.get("binding_name_override") or "#visible"] = name
                continue
            coll = b.get("binding_collection_name")
            at = (coll or where[0], where[1]) if b.get("binding_type") == "collection" or coll else where
            v = evaluate(name, lambda n: self.var(scope, n) if n.startswith("$") else self.prop(n, at)) if name.startswith("(") else self.prop(name, at)
            if v is not None:
                out[b.get("binding_name_override") or name] = v
            elif b.get("binding_name_override"):
                out.setdefault(b["binding_name_override"], None)
        return out

    def build(self, key, props, ns, outer, where=(None, 0), siblings=None, path=""):
        name, base = split(key)
        if base.startswith("$"):
            base = self.var(outer, base)
            if not base:
                return None
        name = str(self.value(name, outer))
        merged = {}
        if base:
            bns, _, bname = base.rpartition(".")
            bns = bns or ns
            if bname not in self.pack.defs.get(bns, {}):
                raise KeyError(f"{base} from {path}")
            merged = self.pack.full(bns, bname)
        for k, v in (props or {}).items():
            merged[k] = (v, ns)
        scope = self.scoped(merged, outer)
        node = Node()
        node.name, node.path = name, f"{path}/{name}"
        node.p = {k: self.value(v[0], scope) for k, v in merged.items() if not k.startswith("$") and k not in ("controls", "bindings", "variables", "property_bag")}
        if node.p.get("ignored") is True:
            return None
        node.type = node.p.get("type", "panel")
        node.vars = scope
        if "collection_index" in node.p:
            where = (where[0], int(node.p["collection_index"]))
        if "collection_name" in node.p and node.type != "grid":
            where = (node.p["collection_name"], where[1])
        node.props = self.bind(merged, scope, where, siblings if siblings is not None else {})
        node.kids = []
        node.rect = None
        if self.visible(node) is False:
            return node
        kids, kns = merged.get("controls", ([], ns))
        near = {**(siblings or {}), node.name: node.props}
        for entry in self.value(kids, scope) if isinstance(kids, str) else kids or []:
            for k, v in entry.items():
                kid = self.build(k, v, kns, scope, where, near, node.path)
                if kid:
                    near[kid.name] = kid.props
                    if self.shown(node, kid):
                        node.kids.append(kid)
        if node.type == "grid" and node.p.get("grid_item_template"):
            dims = node.p.get("grid_dimensions") or node.props.get("#grid_dimensions") or self.prop(node.p.get("grid_dimension_binding") or "#none", (node.p.get("collection_name"), 0))
            many = node.props.get("#maximum_grid_items") or node.p.get("maximum_grid_items")
            if dims or many:
                tns, _, tname = node.p["grid_item_template"].rpartition(".")
                cols, rows = (int(v) for v in dims) if dims else (1, int(many))
                for i in range(cols * rows):
                    kid = self.build(f"{i}@{tns or ns}.{tname}", {}, ns, scope, (node.p.get("collection_name"), i), {}, node.path)
                    if kid:
                        if dims:
                            kid.p["grid_position"] = [i % cols, i // cols]
                        node.kids.append(kid)
        return node

    @staticmethod
    def visible(node):
        for v in (node.props.get("#visible", None), node.p.get("visible", None)):
            if v is False:
                return False
        return not ("#visible" in node.props and node.props["#visible"] is None)

    def shown(self, node, kid):
        if node.type == "button":
            states = [node.p.get(k) for k in ("default_control", "hover_control", "pressed_control", "locked_control")]
            if kid.name in states:
                return kid.name == states[0]
        if node.type == "toggle":
            on = bool(node.props.get("#toggle_state"))
            states = {k: node.p.get(k) for k in node.p if k.endswith("_control")}
            if kid.name in states.values():
                return kid.name == states.get("checked_control" if on else "unchecked_control")
        return True

    def length(self, node, ax, room, trail=0):
        size = node.p.get("size", ["default", "default"])
        if not isinstance(size, (list, tuple)) or len(size) != 2:
            size = ["default", "default"]
        spec = size[ax]
        bag = node.props.get("#size_binding_x" if ax == 0 else "#size_binding_y")
        if bag and node.p.get("use_anchored_offset"):
            spec = bag
        out = self.measure(node, spec, ax, room, trail)
        for k, f in (("max_size", min), ("min_size", max)):
            lim = node.p.get(k)
            if isinstance(lim, (list, tuple)) and len(lim) == 2 and lim[ax] not in ("default", None):
                got = self.measure(node, lim[ax], ax, room, trail)
                if got is not None:
                    out = f(out, got)
        return out

    def measure(self, node, spec, ax, room, trail=0):
        if isinstance(spec, (int, float)):
            return float(spec)
        if spec in ("default", None):
            if self.flows(node):
                cols, kw, kh = self.flow(node, trail if ax else room or 0)
                return room if ax == 0 else math.ceil(len(node.kids) / cols) * kh
            if node.type == "label":
                lines = self.lines(node, room if node.p.get("size") else None)
                k = node.p.get("font_scale_factor", 1.0) or 1.0
                return max((self.wide(s) for s in lines), default=0) * k if ax == 0 else 10 * len(lines) * k
            if node.type == "grid" or node.type == "stack_panel":
                return self.inside(node, ax, "%c")
            return room if room is not None else 0.0
        if spec == "fill":
            return room if room is not None else 0.0
        total = 0.0
        for sign, num, unit in TERM.findall(spec):
            n = float(num) * (-1 if sign == "-" else 1)
            if unit in ("", "px"):
                total += n
            elif unit == "%":
                total += (room or 0) * n / 100
            elif unit in ("%c", "%cm"):
                total += self.inside(node, ax, unit) * n / 100
            elif unit == "%y" and ax == 0:
                total += self.length(node, 1, trail) * n / 100
            elif unit == "%x" and ax == 1:
                total += self.length(node, 0, trail) * n / 100
            else:
                total += trail * n / 100
        return max(0.0, total)

    @staticmethod
    def flows(node):
        return node.type == "grid" and node.kids and "grid_position" not in node.kids[0].p

    def flow(self, node, w):
        kw, kh = self.length(node.kids[0], 0, w), self.length(node.kids[0], 1, w)
        return max(1, int((w + 0.01) // max(1, kw))), kw, kh

    def inside(self, node, ax, unit):
        if node.type == "label":
            return self.measure(node, "default", ax, None)
        sizes = []
        for kid in node.kids:
            if not self.visible(kid):
                continue
            size = kid.p.get("size", ["default", "default"])
            spec = size[ax] if isinstance(size, (list, tuple)) and len(size) == 2 else "default"
            if isinstance(spec, str) and re.search(r"%(?![cxys])", spec) and not re.search(r"px|\+|-", spec):
                continue
            sizes.append(self.length(kid, ax, None))
        if not sizes:
            return 0.0
        if self.flows(node):
            return sum(sizes) if ax else max(sizes)
        if node.type == "grid":
            cols = max(int(k.p.get("grid_position", [0, 0])[ax]) for k in node.kids) + 1
            return max(sizes) * cols
        along = 1 if node.p.get("orientation", "vertical") == "vertical" else 0
        return sum(sizes) if node.type == "stack_panel" and ax == along and unit == "%c" else max(sizes)

    @staticmethod
    def wide(text):
        return sum(WIDE.get(c, 6) for c in re.sub("\u00a7.", "", text))

    def text(self, node):
        text = node.p.get("text", "")
        if isinstance(text, str) and text.startswith("#"):
            text = node.props.get(text, node.props.get("#text"))
        text = "" if text is None else str(text)
        return self.data.get(("text", text), text)

    def lines(self, node, room):
        text = self.text(node)
        out = []
        k = node.p.get("font_scale_factor", 1.0) or 1.0
        for para in text.split("\n"):
            line = ""
            for word in para.split(" "):
                more = f"{line} {word}" if line else word
                if room and line and self.wide(more) * k > room + 1:
                    out.append(line)
                    line = word
                else:
                    line = more
            out.append(line)
        return out if text else []

    def place(self, node, x, y, w, h):
        node.rect = (x, y, w, h)
        kids = [k for k in node.kids if self.visible(k)]
        if node.type == "stack_panel":
            ax = 1 if node.p.get("orientation", "vertical") == "vertical" else 0
            room = (w, h)[ax]
            sizes, fills = [], 0
            for k in kids:
                spec = k.p.get("size", ["default", "default"])
                fill = isinstance(spec, (list, tuple)) and len(spec) == 2 and spec[ax] == "fill"
                fills += fill
                sizes.append(None if fill else self.length(k, ax, room, (h, w)[ax]))
            left = max(0.0, room - sum(s for s in sizes if s is not None))
            at = 0.0
            for k, s in zip(kids, sizes):
                s = left / fills if s is None else s
                cross = self.length(k, 1 - ax, (w, h)[1 - ax], s)
                kw, kh = (cross, s) if ax else (s, cross)
                af, to = self.anchors(k)
                ox, oy = self.offset(k, kw, kh, w, h)
                kx = x + (af[0] * w - to[0] * kw if ax else at) + ox
                ky = y + (at if ax else af[1] * h - to[1] * kh) + oy
                self.place(k, kx, ky, kw, kh)
                at += s
            return
        if self.flows(node):
            cols, kw, kh = self.flow(node, w)
            for i, k in enumerate(node.kids):
                self.place(k, x + i % cols * kw, y + i // cols * kh, kw, kh)
            return
        if node.type == "grid":
            cols = max((int(k.p["grid_position"][0]) for k in kids if "grid_position" in k.p), default=0) + 1
            rows = max((int(k.p["grid_position"][1]) for k in kids if "grid_position" in k.p), default=0) + 1
            for k in kids:
                if "grid_position" not in k.p:
                    continue
                cw, ch = w / cols, h / rows
                kw, kh = self.length(k, 0, cw, ch), self.length(k, 1, ch, cw)
                gx, gy = k.p["grid_position"]
                ox, oy = self.offset(k, kw, kh, cw, ch)
                self.place(k, x + gx * (kw or cw) + ox, y + gy * (kh or ch) + oy, kw, kh)
            return
        for k in kids:
            kh = self.length(k, 1, h, w)
            kw = self.length(k, 0, w, h)
            af, to = self.anchors(k)
            ox, oy = self.offset(k, kw, kh, w, h)
            self.place(k, x + af[0] * w - to[0] * kw + ox, y + af[1] * h - to[1] * kh + oy, kw, kh)

    @staticmethod
    def anchors(k):
        return SPOT[k.p.get("anchor_from", "center")], SPOT[k.p.get("anchor_to", "center")]

    def offset(self, k, w, h, pw, ph):
        off = k.props.get("#offset") or k.p.get("offset", [0, 0])
        if not isinstance(off, (list, tuple)):
            off = [0, 0]
        out = []
        for ax, v in enumerate(off):
            if isinstance(v, str) and v.startswith("@"):
                v = 0
            out.append(sum((-1 if s == "-" else 1) * float(n) * ((pw, ph)[ax] / 100 if u == "%" else 1) for s, n, u in TERM.findall(v)) if isinstance(v, str) else float(v))
        if k.p.get("use_anchored_offset"):
            out[1] += k.props.get("#anchored_offset_value_y") or 0
        return out

    def listed(self, node, z=0, clip=None, alpha=1.0, out=None):
        out = [] if out is None else out
        z += int(node.p.get("layer", 0) or 0)
        x, y, w, h = node.rect
        own = node.p.get("alpha", 1.0)
        own = own if isinstance(own, (int, float)) else 1.0
        own = node.props.get("#alpha") if isinstance(node.props.get("#alpha"), (int, float)) else own
        out.append((z, len(out), node, clip, alpha * own))
        if node.p.get("clips_children"):
            box = (x, y, x + w, y + h)
            clip = box if clip is None else (max(clip[0], box[0]), max(clip[1], box[1]), min(clip[2], box[2]), min(clip[3], box[3]))
        for k in node.kids:
            if k.rect:
                self.listed(k, z, clip, alpha * (own if node.p.get("propagate_alpha") else 1.0), out)
        return out

    def open(self, ref, props=None, root=None):
        ns, _, name = ref.rpartition(".")
        node = self.build(f"root@{ns}.{name}", props or {}, ns, {})
        w, h = self.size
        rw, rh = self.length(node, 0, w, h), self.length(node, 1, h, w)
        af, to = self.anchors(node)
        ox, oy = self.offset(node, rw, rh, w, h)
        self.place(node, af[0] * w - to[0] * rw + ox, af[1] * h - to[1] * rh + oy, rw, rh)
        return node

    def draw(self, img, node, k):
        for _, _, n, clip, alpha in sorted(self.listed(node), key=lambda v: v[:2]):
            if n.type not in ("image", "label", "custom") or alpha <= 0:
                continue
            x, y, w, h = n.rect
            if (w <= 0 or h <= 0) and n.type != "custom":
                continue
            art = Image.new("RGBA", img.size) if clip else img
            if n.type == "image":
                self.picture(art, n, k, alpha)
            elif n.type == "label":
                self.write(art, n, k, alpha)
            else:
                self.custom(art, n, k)
            if clip:
                hole = Image.new("RGBA", img.size)
                box = tuple(max(0, round(v * k)) for v in clip)
                if box[2] > box[0] and box[3] > box[1]:
                    hole.paste(art.crop(box), box[:2])
                img.alpha_composite(hole)

    def picture(self, img, n, k, alpha):
        name = n.props.get("#texture") or n.p.get("texture")
        if not name or not isinstance(name, str) or name.startswith("#"):
            return
        got = self.pack.texture(name)
        if got is None:
            self.missing.add(name)
            return
        pic, side, _ = got
        x, y, w, h = n.rect
        uv = n.p.get("uv")
        if isinstance(uv, str) and uv.startswith("@"):
            ns, _, a = uv[1:].rpartition(".")
            body = {k2: v[0] for k2, v in self.pack.full(ns, a).items()}
            f = int(self.t * body["fps"]) % body["frame_count"]
            uv = [body["initial_uv"][0] + f * body["frame_step"], body["initial_uv"][1]]
        if n.p.get("uv_size"):
            uv = uv or [0, 0]
            us = n.p["uv_size"]
            pic = pic.crop((uv[0], uv[1], uv[0] + us[0], uv[1] + us[1]))
        nine = n.p.get("nineslice_size", side.get("nineslice_size"))
        base = n.p.get("base_size", side.get("base_size")) or list(pic.size)
        box = [round(x * k), round(y * k), round((x + w) * k), round((y + h) * k)]
        if box[2] <= box[0] or box[3] <= box[1]:
            return
        size = (box[2] - box[0], box[3] - box[1])
        soft = Image.BICUBIC if n.p.get("bilinear") else Image.NEAREST
        if nine:
            nine = [nine] * 4 if isinstance(nine, (int, float)) else list(nine)
            art = self.sliced(pic, nine, base, size, k)
        elif n.p.get("tiled"):
            art = Image.new("RGBA", size)
            tw, th = max(1, round(base[0] * k)), max(1, round(base[1] * k))
            one = pic.resize((tw, size[1] if n.p["tiled"] == "x" else th), soft)
            for ty in range(0, size[1], one.height):
                for tx in range(0, size[0], tw):
                    art.paste(one, (tx, ty))
        else:
            art = pic.resize(size, soft)
        ratio = n.props.get("#clip_ratio", n.p.get("clip_ratio"))
        if ratio:
            way = n.p.get("clip_direction", "left")
            cw, ch = size
            keep = {"left": (0, 0, cw * (1 - ratio), ch), "right": (cw * ratio, 0, cw, ch), "up": (0, 0, cw, ch * (1 - ratio)), "down": (0, ch * ratio, cw, ch)}.get(way, (0, 0, cw, ch))
            keep = tuple(round(v) for v in keep)
            only = Image.new("RGBA", size)
            if keep[2] > keep[0] and keep[3] > keep[1]:
                only.paste(art.crop(keep), keep[:2])
            art = only
        color = n.props.get("#color") or n.p.get("color")
        img.alpha_composite(self.tint(art, color, alpha), (max(0, box[0]), max(0, box[1])), (max(0, -box[0]), max(0, -box[1])))

    @staticmethod
    def tint(art, color, alpha):
        if not isinstance(color, (list, tuple)) and alpha >= 1:
            return art
        bands = list(art.split())
        if isinstance(color, (list, tuple)):
            for i in range(3):
                bands[i] = bands[i].point(lambda v, c=color[i]: int(v * c))
        bands[3] = bands[3].point(lambda v: int(v * alpha))
        return Image.merge("RGBA", bands)

    @staticmethod
    def sliced(pic, nine, base, size, k):
        l, t, r, b = nine
        sx, sy = pic.width / base[0], pic.height / base[1]
        xs = [0, l * sx, pic.width - r * sx, pic.width]
        ys = [0, t * sy, pic.height - b * sy, pic.height]
        fx = min(1.0, size[0] / max(1, (l + r) * k))
        fy = min(1.0, size[1] / max(1, (t + b) * k))
        dx = [0, round(l * k * fx), size[0] - round(r * k * fx), size[0]]
        dy = [0, round(t * k * fy), size[1] - round(b * k * fy), size[1]]
        out = Image.new("RGBA", size)
        for j in range(3):
            for i in range(3):
                src = tuple(round(v) for v in (xs[i], ys[j], xs[i + 1], ys[j + 1]))
                w, h = dx[i + 1] - dx[i], dy[j + 1] - dy[j]
                if w > 0 and h > 0 and src[2] > src[0] and src[3] > src[1]:
                    out.paste(pic.crop(src).resize((w, h), Image.NEAREST), (dx[i], dy[j]))
        return out

    FONTS = {}

    @classmethod
    def font(cls, size):
        if size not in cls.FONTS:
            cls.FONTS[size] = ImageFont.load_default(size)
        return cls.FONTS[size]

    def write(self, img, n, k, alpha):
        x, y, w, h = n.rect
        s = n.p.get("font_scale_factor", 1.0) or 1.0
        lines = self.lines(n, w if n.p.get("size") else None)
        color = n.props.get("#color") or n.p.get("color") or [1, 1, 1]
        color = color if isinstance(color, (list, tuple)) else [1, 1, 1]
        rgb = tuple(int(c * 255) for c in color[:3])
        align = n.p.get("text_alignment")
        if align is None:
            align = {0: "left", 0.5: "center", 1: "right"}[SPOT[n.p.get("anchor_from", "center")][0]]
        d = ImageDraw.Draw(img)
        f = self.font(8.6 * k * s)
        for i, line in enumerate(lines):
            wide = self.wide(line) * s
            at = x + {"left": 0, "center": (w - wide) / 2, "right": w - wide}.get(align, 0)
            for off in ((s, (*(c // 4 for c in rgb), round(255 * alpha))), (0, (*rgb, round(255 * alpha)))) if n.p.get("shadow") else ((0, (*rgb, round(255 * alpha))),):
                px = at + off[0]
                for ch in re.sub("\u00a7.", "", line):
                    adv = WIDE.get(ch, 6) * s
                    d.text(((px + (adv - s) / 2) * k, (y + i * 10 * s + 7.6 * s + off[0]) * k), ch, font=f, fill=off[1], anchor="ms")
                    px += adv

    def custom(self, img, n, k):
        kind = n.p.get("renderer")
        x, y, w, h = n.rect
        if kind in ("inventory_item_renderer", "hotbar_renderer"):
            pic = self.items.get(n.props.get("#item_renderer_data"))
            if pic and w > 0 and h > 0:
                pic = pic.resize((round(w * k), round(h * k)), Image.NEAREST)
                img.alpha_composite(pic, (round(x * k), round(y * k)))
        elif kind in self.items:
            self.items[kind](img, n, k)
        elif kind == "progress_bar_renderer" and w > 0 and n.props.get("#progress_bar_current_amount"):
            d = ImageDraw.Draw(img)
            full = n.props["#progress_bar_current_amount"] / n.props["#progress_bar_total_amount"]
            d.rectangle([round(v * k) for v in (x, y, x + w + 1, y + 2)], fill=(0, 0, 0, 255))
            d.rectangle([round(v * k) for v in (x, y, x + w * full, y + 1)], fill=(int(255 * (1 - full)), int(255 * full), 0, 255))


def figure(img, n, k):
    x, y, w, h = n.rect
    d = ImageDraw.Draw(img)
    s = min(h / 34, w / 18)
    cx, top = x + w / 2, y + (h - 32 * s) / 2
    for ox, oy, bw, bh, col in ((-4, 0, 8, 8, (198, 146, 110)), (-4, 0, 8, 2, (60, 40, 24)), (-4, 8, 8, 12, (0, 150, 160)), (-8, 8, 4, 12, (184, 134, 100)), (4, 8, 4, 12, (184, 134, 100)), (-4, 20, 4, 12, (64, 60, 150)), (0, 20, 4, 12, (54, 50, 132))):
        d.rectangle([round(v * k) for v in (cx + ox * s, top + oy * s, cx + (ox + bw) * s, top + (oy + bh) * s)], fill=(*col, 255))


def meadow(w, h, k, night=False):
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


def game(path):
    root = Path(path)
    if not (root / "ui" / "_ui_defs.json").exists():
        raise SystemExit(f"{root} has no ui folder: give Mojang's bedrock-samples resource_pack")
    return root
