import math
import re

import numpy as np

TOKEN = re.compile(r"\s*(?:(\d+\.?\d*|\.\d+)f?|('[^']*')|([A-Za-z_][\w.]*)|(\|\||&&|==|!=|<=|>=|[-+*/()?:;,<>!=]))")
SHORT = {"v": "variable", "q": "query", "t": "temp", "c": "context"}


class Scalar:
    sin = staticmethod(lambda d: math.sin(math.radians(d)))
    cos = staticmethod(lambda d: math.cos(math.radians(d)))
    abs, floor, ceil, exp = abs, math.floor, math.ceil, math.exp
    min, max = min, max
    clamp = staticmethod(lambda x, a, b: max(a, min(b, x)))
    pow = staticmethod(lambda a, b: math.pow(max(a, 0.0) if b != int(b) else a, b))
    mod = staticmethod(lambda a, b: math.fmod(a, b))
    sqrt = staticmethod(lambda x: math.sqrt(max(0.0, x)))
    lerp = staticmethod(lambda a, b, u: a + (b - a) * u)
    round = staticmethod(lambda x: math.floor(x + 0.5))
    min_angle = staticmethod(lambda a: (a + 180) % 360 - 180)
    sel = staticmethod(lambda c, a, b: a if c else b)
    both = staticmethod(lambda a, b: 1.0 if a and b else 0.0)
    either = staticmethod(lambda a, b: 1.0 if a or b else 0.0)
    no = staticmethod(lambda a: 0.0 if a else 1.0)


class Vector:
    sin = staticmethod(lambda d: np.sin(np.radians(d)))
    cos = staticmethod(lambda d: np.cos(np.radians(d)))
    abs, floor, ceil, exp = np.abs, np.floor, np.ceil, np.exp
    min, max = np.minimum, np.maximum
    clamp = staticmethod(lambda x, a, b: np.maximum(a, np.minimum(b, x)))
    pow = staticmethod(lambda a, b: np.power(np.maximum(a, 0.0), b))
    mod = staticmethod(np.fmod)
    sqrt = staticmethod(lambda x: np.sqrt(np.maximum(0.0, x)))
    lerp = staticmethod(lambda a, b, u: a + (b - a) * u)
    round = staticmethod(lambda x: np.floor(np.add(x, 0.5)))
    min_angle = staticmethod(lambda a: np.mod(np.add(a, 180), 360) - 180)
    sel = staticmethod(np.where)
    both = staticmethod(lambda a, b: np.logical_and(a, b) * 1.0)
    either = staticmethod(lambda a, b: np.logical_or(a, b) * 1.0)
    no = staticmethod(lambda a: np.logical_not(a) * 1.0)


CALLS = {"sin": 1, "cos": 1, "abs": 1, "floor": 1, "ceil": 1, "exp": 1, "min": 2, "max": 2, "clamp": 3, "pow": 2, "mod": 2, "sqrt": 1, "lerp": 3, "round": 1, "min_angle": 1}


class Parser:
    def __init__(self, text):
        self.toks, i = [], 0
        text = text.strip()
        while i < len(text):
            m = TOKEN.match(text, i)
            if not m:
                raise SyntaxError(f"molang: {text[i:]!r}")
            self.toks.append(m.groups())
            i = m.end()
        self.i, self.vars, self.queries = 0, set(), set()

    def op(self, *want):
        if self.i < len(self.toks) and self.toks[self.i][3] in want and self.toks[self.i][3]:
            self.i += 1
            return self.toks[self.i - 1][3]
        return None

    def need(self, want):
        if not self.op(want):
            raise SyntaxError(f"molang: expected {want}")

    def program(self):
        out = []
        while self.i < len(self.toks):
            name = self.toks[self.i][2]
            after = self.toks[self.i + 1][3] if self.i + 1 < len(self.toks) else None
            if name and after == "=":
                root, _, key = name.partition(".")
                if SHORT.get(root, root) not in ("variable", "temp"):
                    raise SyntaxError(f"molang: can't assign {name}")
                self.i += 2
                out.append(("set", key, self.ternary()))
            else:
                out.append(("get", None, self.ternary()))
            if self.i < len(self.toks):
                self.need(";")
        return out

    def ternary(self):
        c = self.either()
        if self.op("?"):
            a = self.ternary()
            if self.op(":"):
                return f"F.sel({c}, {a}, {self.ternary()})"
            return f"F.sel({c}, {a}, 0.0)"
        return c

    def either(self):
        a = self.both()
        while self.op("||"):
            a = f"F.either({a}, {self.both()})"
        return a

    def both(self):
        a = self.compare()
        while self.op("&&"):
            a = f"F.both({a}, {self.compare()})"
        return a

    def compare(self):
        a = self.add()
        while o := self.op("==", "!=", "<=", ">=", "<", ">"):
            a = f"(({a}) {o} ({self.add()}))"
        return a

    def add(self):
        a = self.mul()
        while o := self.op("+", "-"):
            a = f"({a} {o} {self.mul()})"
        return a

    def mul(self):
        a = self.unary()
        while o := self.op("*", "/"):
            a = f"({a} {o} {self.unary()})"
        return a

    def unary(self):
        if self.op("-"):
            return f"(-{self.unary()})"
        if self.op("+"):
            return self.unary()
        if self.op("!"):
            return f"F.no({self.unary()})"
        return self.atom()

    def args(self):
        out = []
        if self.op("("):
            while not self.op(")"):
                if out:
                    self.need(",")
                out.append(self.ternary())
        return out

    def atom(self):
        if self.op("("):
            a = self.ternary()
            self.need(")")
            return f"({a})"
        if self.i >= len(self.toks):
            raise SyntaxError("molang: ended early")
        number, text, name, op = self.toks[self.i]
        self.i += 1
        if number:
            return repr(float(number))
        if text:
            return repr(text[1:-1])
        if not name:
            raise SyntaxError(f"molang: unexpected {op}")
        root, _, key = name.partition(".")
        root = SHORT.get(root, root)
        if name in ("true", "false"):
            return "1.0" if name == "true" else "0.0"
        if root == "math":
            if key == "pi":
                return repr(math.pi)
            a = self.args()
            if key not in CALLS or len(a) != CALLS[key]:
                raise SyntaxError(f"molang: math.{key} with {len(a)} arguments")
            return f"F.{key}({', '.join(a)})"
        if root in ("variable", "temp"):
            self.vars.add(key)
            return f"V[{key!r}]"
        if root == "query":
            a = self.args()
            self.queries.add((key, a[0].strip("'") if key == "property" and a else None))
            return f"Q({', '.join([repr(key), *a])})"
        if name == "this":
            return "V['this']"
        raise SyntaxError(f"molang: {name}")


CACHE = {}


def build(text):
    text = str(text)
    if text not in CACHE:
        p = Parser(text)
        steps = [(kind, key, compile(src, "<molang>", "eval")) for kind, key, src in p.program()]
        CACHE[text] = (steps, frozenset(p.vars), frozenset(p.queries), frozenset(k for kind, k, _ in steps if kind == "set"))
    return CACHE[text]


def run(text, variables, query, funcs=Scalar):
    if isinstance(text, bool):
        return float(text)
    if isinstance(text, (int, float)):
        return float(text)
    out = 0.0
    for kind, key, code in build(text)[0]:
        out = eval(code, {"F": funcs, "V": variables, "Q": query, "__builtins__": {}})
        if kind == "set":
            variables[key] = out
    return out
