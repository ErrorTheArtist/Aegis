import argparse
from concurrent.futures import ProcessPoolExecutor

from PIL import Image

import path_art as T
import path_plan as Q
import path_ui as V
import record_art as A
import record_plan as R
import record_plates as PL
import record_ui as U
from sculpt import BP, RP

UI = RP / "textures" / "ui" / "jujutsu"


def pieces():
    out = {"book": (A.book,), "veil": (A.veil,), "wisp_cold": (A.wisp, 5, (70, 150, 176)), "wisp_dark": (A.wisp, 9, (96, 62, 132)), "embers": (A.embers, 4),
           "ribbon": (A.ribbon,), "aura": (A.aura,), "dial": (A.dial, R.DIAL[0], R.DIAL[2]), "title": (A.title,), "alcove": (A.alcove,), "frame": (A.frame,),
           "leaf_right": (A.leaf, True), "leaf_left": (A.leaf, False), "close_default": (A.close_button, "default"), "close_hover": (A.close_button, "hover"),
           "back_default": (A.back_button, "default"), "back_hover": (A.back_button, "hover"), "gleam": (A.gleam,), "ring": (A.ring,), "tag": (A.tag,), "rule": (A.rule,),
           "track": (A.track, "track"), "thumb": (A.track, "thumb")}
    for s in ("default", "hover", "pressed"):
        out[f"slip_{s}"] = (A.slip, *R.CARD, s)
        out[f"act_{s}"] = (A.act, s)
    for i, (n, (kanji, english)) in enumerate(R.HEADS.items()):
        out[f"head/{R.HEAD_CODE[n]}"] = (A.head, kanji, english, i * 3 + 1)
    for i, n in enumerate([*R.CHAPTERS, "credits"]):
        out[f"icon_{n}_tab"] = (A.tab, n, False)
        out[f"icon_{n}_here"] = (A.tab, n, True)
        if n != "mahoraga":
            out[f"icon_{n}_tile"] = (A.tile, n, *R.HEADS[n], R.TILE, "default", 30 + i)
    for i, (n, (kanji, _)) in enumerate(R.SEALS.items()):
        out[f"seal_{n}"] = (A.stamp, kanji, 32, 200 + i)
        out[f"seal_{n}_no"] = (A.stamp, kanji, 32, 200 + i, False, True)
        out[f"stamp/{R.SEAL_CODE[n]}"] = (A.stamp, kanji, R.STAMP[2], 200 + i)
        out[f"stamp/{int(R.SEAL_CODE[n], 16) + 16:02x}"] = (A.stamp, kanji, R.STAMP[2], 200 + i, False, True)
    return out


def paint(job):
    name, (f, *args) = job
    return name, f(*args)


def put(name, img):
    path = UI / f"{name}.png"
    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(path, optimize=True)


def store(job):
    put(*job)
    return job[0]


def art(pool):
    done = dict(pool.map(paint, pieces().items()))
    done.update(A.medals())
    return done


def prints():
    PL.setup()
    shots = PL.render([(n, i) for n in R.PLATES for i in range(PL.FRAMES)] + [(n, None) for n in ("banner", *PL.STILLS)])
    out = {}
    w, h, n = R.STRIP
    for name in R.PLATES:
        strip = Image.new("RGB", (w * n, h))
        for i in range(n):
            strip.paste(shots[name, i], (i * w, 0))
        out[f"plate/{R.PLATE_CODE[name]}"] = strip
    for name in R.STILLS:
        out[f"still/{R.STILL_CODE[name]}"] = shots[name, None] if name in PL.STILLS else T.still(name, (PL.SW, PL.SH))
    out["icon_mahoraga_wide"] = A.tile("mahoraga", *R.HEADS["mahoraga"], R.HERO, "default", 5, shots["banner", None])
    return out


def screens():
    ui = RP / "ui"
    ui.mkdir(exist_ok=True)
    (ui / "_ui_defs.json").write_text(U.dump({"ui_defs": ["ui/jujutsu_record.json", "ui/jujutsu_path.json", "ui/jujutsu_inventory.json", "ui/jujutsu_hud.json"]}))
    (ui / "jujutsu_record.json").write_text(U.dump(U.record()))
    (ui / "server_form.json").write_text(U.dump(U.host(path=(f"fork@{V.NS}.screen", V.MAGIC))))


def data():
    def table(name, obj):
        import json
        return f"export const {name} = {json.dumps(obj, ensure_ascii=True)};\n"

    skills = {n: f"{U.TEX}/skill_{n}" for n in A.SKILL_SIGN}
    out = table("MAGIC", U.MAGIC) + table("FRESH", U.FRESH) + table("STAY", U.STAY) + table("LAYOUT", {k: U.mark(v) for k, v in R.LAYOUTS.items()})
    out += table("ZONE", {k: U.zone(k) + "\u00a7r" for k in R.ZONES}) + table("NAMED", R.NAMED) + table("VALUE", R.VALUE)
    out += table("HEAD", {k: U.mark(v) for k, v in R.HEAD_CODE.items()})
    left = {**{f"print.{k}": U.mark(v) for k, v in R.PLATE_CODE.items()}, **{f"still.{k}": U.mark(v) for k, v in R.STILL_CODE.items()}}
    left.update({f"stamp.{k}": U.mark(v) for k, v in R.SEAL_CODE.items()})
    left.update({f"stamp.{k}.no": U.mark(f"{int(v, 16) + 16:02x}") for k, v in R.SEAL_CODE.items()})
    out += table("PICTURE", left) + table("CHAPTERS", R.CHAPTERS) + table("SEAL_NAMES", {k: v[1] for k, v in R.SEALS.items()})
    out += table("SKILL_ICON", skills) + table("TEX", U.TEX)
    (BP / "scripts" / "record_data.js").write_text(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--screens", action="store_true")
    ap.add_argument("--art", action="store_true")
    ap.add_argument("--prints", action="store_true")
    a = ap.parse_args()
    every = not (a.screens or a.art or a.prints)
    if a.screens or every:
        screens()
        data()
    if a.prints or every:
        with ProcessPoolExecutor(4) as pool:
            list(pool.map(store, prints().items()))
    if a.art or every:
        with ProcessPoolExecutor(4) as pool:
            list(pool.map(store, art(pool).items()))
    print("record:", len(list(UI.rglob("*.png"))), "textures", sum(f.stat().st_size for f in UI.rglob("*.png")) // 1024, "KB")


if __name__ == "__main__":
    main()
