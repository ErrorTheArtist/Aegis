#!/usr/bin/env python3
import json
import shutil
import sys
from multiprocessing import Pool, cpu_count

import numpy as np
from PIL import Image

import book_art as A
import book_plan as P
import book_scenes as B
import book_ui as U
import gen_blades as GB
import gen_items as GI
import gen_ship as GSH
import skill_plan as SP
import skill_shots as SH
import skill_stage as ST
from tp_kit import BP, RP, UI_FILES, wjson

OUT = RP / "textures" / "ui" / "truepiece" / "book"
UI = RP / "ui"
DATA = BP / "scripts" / "book_data.js"
THEMES = ST.GV.THEMES
NAMES = {**GI.MOVES, **{s: v[0] for sw in GB.SWORDS.values() for s, v in sw["skills"].items()}}
LISTS = {s: k for k, m in reversed(SP.MENU.items()) for s in m["skills"]}
ART = {"open": A.spread, "frame": A.frame, "heading": A.heading, "flourish": A.flourish, "desk": A.desk, "plain": lambda: A.plain((P.ROW[0] * P.T, P.ROW[1] * P.T)),
       "rail": A.rail, "knob": A.knob, "lamp": A.lamp, "close": A.close, "close_hover": lambda: A.close(True)}
LIT = {"row": (P.ROW, 7), "tile": (P.TILE, 7), "wide": (P.WIDE, 7), "act": (P.ACT[2:], 9), "back": (P.BACK[2:], 0)}


def pack(img, n):
    first = img.quantize(n, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE)
    px = np.asarray(img.convert("RGBA"), np.float32)
    flat = px.reshape(-1, 4)
    flat = np.concatenate([flat[:, :3] * flat[:, 3:] / 255, flat[:, 3:]], 1)
    kinds = int(np.asarray(first).max()) + 1
    pal = np.zeros((n, 4), np.float32)
    index = np.asarray(first).reshape(-1)
    some = np.random.default_rng(5).permutation(len(flat))[:14000]
    near = lambda pts: np.argmin((pts ** 2).sum(1)[:, None] - 2 * pts @ pal.T + (pal ** 2).sum(1)[None], 1)
    for k in range(kinds):
        got = flat[index == k]
        pal[k] = got.mean(0) if len(got) else flat[some[k]]
    pal[kinds:] = flat[some[kinds:n]]
    for _ in range(7):
        got = near(flat[some])
        count = np.bincount(got, minlength=n)
        for c in range(4):
            total = np.bincount(got, flat[some][:, c], n)
            pal[:, c] = np.where(count > 0, total / np.maximum(count, 1), pal[:, c])
    index = np.concatenate([near(flat[i: i + 40000]) for i in range(0, len(flat), 40000)])
    alpha = np.where(pal[:, 3] < 3, 0, np.where(pal[:, 3] > 251, 255, pal[:, 3]))
    rgb = np.where(alpha[:, None] > 0, pal[:, :3] * 255 / np.maximum(alpha[:, None], 1), 0)
    out = Image.fromarray(index.reshape(px.shape[:2]).astype(np.uint8), "P")
    out.putpalette(np.clip(np.concatenate([rgb, alpha[:, None]], 1).round(), 0, 255).astype(np.uint8).tobytes(), "RGBA")
    return out


def write(img, name, n=200):
    path = OUT / f"{name}.png"
    path.parent.mkdir(parents=True, exist_ok=True)
    pack(img, n).save(path, optimize=True)


def words(key):
    kind, _, name = key.partition("/")
    if kind == "skill":
        return GB.strip(NAMES[name]), SP.MENU[LISTS[name]]["title"], SH.SHOTS[name]["th"]
    if kind == "form":
        m = SP.MENU[name]
        return m["title"], m["sub"], m["theme"]
    if key == "fruit/unknown":
        return "Unknown Fruit", "Still out there", "quake"
    if kind == "fruit" and name:
        m = SP.MENU[f"{name}:"]
        return m["title"], m["sub"], m["theme"]
    if kind == "sword":
        m = SP.MENU[f"{name}:"]
        return m["title"], m["sub"], m["theme"]
    if kind == "ship":
        return GSH.NAME, "Five seats, one captain", "azure"
    title, sub = {**P.PAGES, **P.TOPICS}[key]
    return title, sub, P.THEME[key]


THINGS = [f"skill/{s}" for s in P.SKILLS] + [f"form/{k}" for k in SP.MENU if not k.endswith(":")] + [f"fruit/{f}" for f in [*B.FRUITS, "unknown"]] + [f"sword/{s}" for s in B.SWORDS] + ["ship/narwhal"]
PLATES = THINGS + list(P.PAGES) + list(P.TOPICS)
ROWS = THINGS + ["fruit", "stats", "swords", "ships", "records", "skills", "dex"] + list(P.TOPICS)


def flat(key):
    return key.replace("/", "_").replace(":", "_")


def plate(key):
    title, sub, theme = words(key)
    size = (int(P.PLATE[2] * P.PLATE_T), int(P.PLATE[3] * P.PLATE_T))
    write(A.titled(B.picture(key, size), title, sub, THEMES[theme]), f"fix/plate_{flat(key)}", 224)


def row(key):
    title, _, theme = words(key)
    size = (P.ROW[0] * P.T, P.ROW[1] * P.T)
    pic = B.band(key, (int(size[0] * 0.58), size[1]))
    write(A.banner(size, pic, THEMES[theme], title, tall=30, room=0.90 if len(title) > 15 else 0.70), f"row/{flat(key)}", 192)


def tile(key):
    name, _, own = key.partition("/")
    size = tuple(v * P.T for v in (P.WIDE if name == "admin" else P.TILE))
    pic = B.band(f"fruit/{own}" if own else name, (int(size[0] * (0.5 if name == "admin" else 0.66)), size[1]))
    theme = THEMES[B.FRUIT_THEME[own] if own else P.THEME[name]]
    at = (8, 13.4) if name == "admin" else (6, 12.4)
    write(A.banner(size, pic, theme, P.TILE_NAMES[name], tall=32 if name == "admin" else 27, at=at, room=0.95), f"fix/tile_{flat(key)}", 192)


def art(name):
    if name in ART:
        write(ART[name](), name, 256)
    elif name.startswith("fact_"):
        write(A.fact(name[5:]), f"fix/{name}", 160)
    elif name.startswith("act_"):
        write(A.act(name[4:]), f"fix/{name}", 160)
    elif name.startswith("bar_"):
        write(A.bar(int(name[4:])), f"fix/{name}", 96)
    elif name.startswith("over_"):
        write(A.over(name[5:]), name, 128)
    elif name.startswith(("glow_", "press_")):
        kind, _, what = name.partition("_")
        (w, h), cut = LIT[what]
        size = (w * P.T, h * P.T)
        shape = A.back_shape(size) if what == "back" else None
        write(A.lit(size, cut, shape=shape) if kind == "glow" else A.pushed(size, cut, shape), name, 96)
    elif name == "fix_back":
        write(A.back(), "fix/back", 160)
    elif name == "fix_none":
        write(A.blank((6, 6)), "fix/none", 4)
    else:
        view = B.voyage((P.WINDOW[2] * P.T, P.WINDOW[3] * P.T), ((9.6, 4.2, -11.0), (3.4, 3.6, 1.2)), fov=44, sun=2.62)
        write(A.poster(view), "poster", 256)


ARTS = [*ART, "poster", "fix_back", "fix_none", *(f"fact_{k}" for k in P.CAPTIONS), *(f"act_{k}" for k in P.ACTS), *(f"bar_{n}" for n in range(P.BAR_STEPS + 1)),
        *(f"over_{k}" for k in P.STATES), *(f"{g}_{k}" for g in ("glow", "press") for k in LIT)]
TILES = [*P.TILES, *(f"fruit/{f}" for f in B.FRUITS)]
JOBS = [("plate", k) for k in PLATES] + [("row", k) for k in ROWS] + [("tile", k) for k in TILES] + [("art", k) for k in ARTS]


def job(task):
    kind, key = task
    {"plate": plate, "row": row, "tile": tile, "art": art}[kind](key)


def screens():
    wjson(UI / "_ui_defs.json", {"ui_defs": UI_FILES})
    (UI / "truepiece_book.json").write_text(U.dump(U.book()))
    (UI / "server_form.json").write_text(U.dump(U.forms()))
    data = {"magic": P.mark(P.MAGIC), "cover": P.mark(P.COVER), "spread": P.mark(P.SPREAD), "board": P.mark(P.BOARDS), "hide": {k: P.hide(k) for k in P.HIDE}, "folder": P.FOLDER + "/", "name": P.NAME,
            "facts": P.FACTS, "steps": P.BAR_STEPS, "tiles": list(P.TILES), "names": P.TILE_NAMES, "captions": P.CAPTIONS, "acts": P.ACTS}
    DATA.write_text("export const BOOK = " + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";\n"
                    "export const PLATES = " + json.dumps({flat(k): words(k)[0] for k in PLATES}, ensure_ascii=False, separators=(",", ":")) + ";\n"
                    "export const SUBS = " + json.dumps({k: words(k)[1] for k in [*P.TOPICS, "fruit", "stats", "swords", "ships"]}, ensure_ascii=False, separators=(",", ":")) + ";\n"
                    "export const ROWS = " + json.dumps({flat(k): words(k)[0] for k in ROWS}, ensure_ascii=False, separators=(",", ":")) + ";\n")


def main():
    args = sys.argv[1:]
    screens()
    if "--screens" in args:
        return
    only = [a for a in args if not a.startswith("--")]
    tasks = JOBS
    if only:
        tasks = [t for t in JOBS if any(f"{t[0]}/{t[1]}".startswith(o) for o in only)]
    else:
        shutil.rmtree(OUT, ignore_errors=True)
    with Pool(min(4, cpu_count())) as pool:
        pool.map(job, tasks, 1)
    files = list(OUT.rglob("*.png"))
    sizes = {d: sum(f.stat().st_size for f in files if str(f.relative_to(OUT)).startswith(d)) // 1024 for d in ("fix/plate", "row", "fix/tile")}
    print(f"book: {len(tasks)} drawn, {len(files)} textures, {sum(f.stat().st_size for f in files) // 1024} KB {sizes}")


if __name__ == "__main__":
    main()
