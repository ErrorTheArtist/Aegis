#!/usr/bin/env python3
import json
import shutil
from multiprocessing import Pool, cpu_count

from PIL import Image

import skill_shots as SH
import skill_stage as ST
import fruit_model as FM
import gen_blades as GB
import gen_items as GI
import skill_paint as K
import skill_plan as P
from tp_kit import BP, RP

OUT = RP / "textures" / "ui" / "truepiece" / "skills"
BOOK = RP / "textures" / "ui" / "truepiece" / "skill"
DATA = BP / "scripts" / "skill_data.js"
NAMES = {**GI.MOVES, **{s: v[0] for sw in GB.SWORDS.values() for s, v in sw["skills"].items()}}
THEME = {s: SH.SHOTS[s]["th"] for s in P.ORDER}
COLORS = 160


def pack(img, n=COLORS):
    return img.quantize(n, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE) if img.mode == "RGBA" else img


def write(img, folder, name, n=COLORS):
    path = folder / f"{name}.png"
    path.parent.mkdir(parents=True, exist_ok=True)
    (pack(img, n) if n else img).save(path, optimize=True)


def emblem(key):
    who, form = key.split(":")
    if key in SH.HEADS:
        return SH.portrait(key)
    if f"fruit_{who}" in GI.FRUITS:
        return FM.icon(f"fruit_{who}", 96)
    return GI.SWORD_ICONS[who]().resize((96, 96), Image.Resampling.NEAREST)


def skill(sid):
    name, lv, code = GB.strip(NAMES[sid]), P.LEVEL[sid], P.CODE[sid]
    theme = ST.GV.THEMES[THEME[sid]]
    wide = SH.wide(sid)
    seed = P.ORDER.index(sid) + 11
    write(K.row(name, lv, wide, seed), OUT, f"row/_{code}")
    write(K.pick(name, lv, wide, theme, seed), OUT, f"pick/_{code}", 224)
    card = K.card(SH.picture(sid, (112, 112), 2))
    write(card, BOOK, sid)
    write(K.locked(card), BOOK, f"locked_{sid}", 96)


def head(key):
    m = P.MENU[key]
    write(K.sign(m["title"], m["sub"], emblem(key), ST.GV.THEMES[m["theme"]], list(P.MENU).index(key) + 3), OUT, f"sign/_{P.HEADS[key]}", 224)


def extras(_):
    blank = Image.new("RGBA", (1, 1), (0, 0, 0, 0))
    for folder in ("row", "pick", "sign"):
        write(blank, OUT, f"{folder}/_{P.EMPTY}", 0)
    for folder in ("row", "pick", "sign", "row_state", "pick_state", "xp", "halo"):
        write(blank, OUT, f"{folder}/_", 0)
    for folder in ("row_state", "pick_state"):
        write(blank, OUT, f"{folder}/_{P.STATES['ready']}", 0)
    for d, parts in P.HINTS.items():
        write(K.hint(parts), OUT, f"row/_{P.HINT}{d}")
        write(blank, OUT, f"pick/_{P.HINT}{d}", 0)
    write(K.xp_frame(), OUT, "bar", 0)
    for k in range(P.XP_STEPS + 1):
        write(K.xp_fill(k, P.XP_STEPS), OUT, f"xp/_{chr(97 + k // 10)}{chr(97 + k % 10)}", 0)
    for t in P.THEMES:
        write(K.halo(ST.GV.THEMES[t]), OUT, f"halo/_{P.TINT[t]}")
    for kind in ("locked", "wait", "active"):
        for picked in (False, True):
            write(K.state_plate(kind, picked), OUT, f"{'pick' if picked else 'row'}_state/_{P.STATES[kind]}")


def job(task):
    kind, arg = task
    {"skill": skill, "head": head, "extras": extras}[kind](arg)


def data_js():
    menus = {k: {"head": P.HEADS[k], "tint": P.TINT[m["theme"]], "skills": list(m["skills"])} for k, m in P.MENU.items()}
    plan = {"slots": P.SLOTS, "xp": P.XP_STEPS, "empty": P.EMPTY, "hint": P.HINT, "rows": P.ROWS, "states": P.STATES}
    DATA.write_text("export const PLAN = " + json.dumps(plan, separators=(",", ":")) + ";\n"
                    "export const CODES = " + json.dumps(P.CODE, separators=(",", ":")) + ";\n"
                    "export const MENUS = " + json.dumps(menus, separators=(",", ":")) + ";\n")


def main():
    for folder in (OUT, BOOK):
        shutil.rmtree(folder, ignore_errors=True)
    tasks = [("extras", 0)] + [("head", k) for k in P.MENU] + [("skill", s) for s in P.ORDER]
    with Pool(min(4, cpu_count())) as pool:
        pool.map(job, tasks, 1)
    data_js()
    files = [f for d in (OUT, BOOK) for f in d.rglob("*.png")]
    print(f"skill menu: {len(P.ORDER)} skills, {len(P.MENU)} lists, {len(files)} textures, {sum(f.stat().st_size for f in files) // 1024} KB")


if __name__ == "__main__":
    main()
