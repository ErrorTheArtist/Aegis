#!/usr/bin/env python3
import json
import shutil
import sys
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
    name, lv = GB.strip(NAMES[sid]), P.LEVEL[sid]
    wide = SH.wide(sid)
    write(K.pick(name, lv, wide, ST.GV.THEMES[THEME[sid]], P.ORDER.index(sid) + 11), OUT, f"pick/{sid}", 224)
    card = K.card(SH.picture(sid, (112, 112), 2))
    write(card, BOOK, sid)
    write(K.locked(card), BOOK, f"locked_{sid}", 96)


def head(key):
    m = P.MENU[key]
    img = Image.new("RGBA", (P.W * P.T, (P.ROW_Y + P.PITCH * len(m["skills"])) * P.T), (0, 0, 0, 0))
    img.alpha_composite(K.sign(m["title"], m["sub"], emblem(key), ST.GV.THEMES[m["theme"]], list(P.MENU).index(key) + 3), (0, 0))
    img.alpha_composite(K.xp_frame(), (P.ROW_X * P.T, P.BAR_Y * P.T))
    for k, (sid, lv) in enumerate(m["skills"].items()):
        img.alpha_composite(K.row(GB.strip(NAMES[sid]), lv, SH.wide(sid), P.ORDER.index(sid) + 11), (P.ROW_X * P.T, (P.ROW_Y + P.PITCH * k) * P.T))
    write(img, OUT, f"list/{P.list_name(key)}", 256)


def extras(_):
    for d, parts in P.HINTS.items():
        write(K.hint(parts), OUT, f"hint/{d}")
    for name, img in K.xp_pieces().items():
        write(img, OUT, f"xp/{name}", 0)
    for t in P.THEMES:
        write(K.halo(ST.GV.THEMES[t]), OUT, f"halo/{t}")
    for kind in P.MARKS:
        for picked in (False, True):
            write(K.state_plate(kind, picked), OUT, f"{'pick' if picked else 'row'}_state/{kind}")


def job(task):
    kind, arg = task
    {"skill": skill, "head": head, "extras": extras}[kind](arg)


def data_js():
    menus = {k: {"head": P.HEADS[k], "tint": P.TINT[m["theme"]], "skills": list(m["skills"]), "picks": [P.PICKS[s] for s in m["skills"]]} for k, m in P.MENU.items()}
    plan = {"slots": P.SLOTS, "xp": P.XP_STEPS, "spaces": P.SPACES, "states": P.STATES, "off": P.OFF}
    DATA.write_text("export const PLAN = " + json.dumps(plan, separators=(",", ":")) + ";\n"
                    "export const MENUS = " + json.dumps(menus, separators=(",", ":")) + ";\n")


def main():
    only = sys.argv[1:]
    if not only:
        for folder in (OUT, BOOK):
            shutil.rmtree(folder, ignore_errors=True)
    tasks = [("extras", 0)] + [("head", k) for k in P.MENU] + [("skill", s) for s in P.ORDER]
    if only:
        tasks = [t for t in tasks if any(str(t[1]).startswith(o) for o in only)]
    with Pool(min(4, cpu_count())) as pool:
        pool.map(job, tasks, 1)
    data_js()
    files = [f for d in (OUT, BOOK) for f in d.rglob("*.png")]
    print(f"skill menu: {len(P.ORDER)} skills, {len(P.MENU)} lists, {len(files)} textures, {sum(f.stat().st_size for f in files) // 1024} KB")


if __name__ == "__main__":
    main()
