import argparse
import json
from concurrent.futures import ProcessPoolExecutor

import path_art as T
import path_plan as Q
import path_poses as PP
import path_ui as V
import record_ui as U
from sculpt import BP, RP

HOME = RP / "textures" / "ui" / "jujutsu" / "path"


def pieces():
    out = {"void": (T.void,), "spark": (T.spark,), "plaque": (T.plaque,), "creed": (T.creed,), "eye": (T.wink,), "dust": (T.dust,), "flash": (T.flash,)}
    for w in Q.PATHS:
        out[f"crest_{w}"] = (T.sorcerer,) if w == "sorcerer" else (T.curse, Q.EMBLEM * Q.S, False)
        for n, f in (("scene", T.scene), ("fire", T.fire), ("halo", T.halo), ("page", T.page), ("lit", T.lit), ("name", T.name), ("head", T.heading)):
            out[f"{n}_{w}"] = (f, w)
        for s in ("default", "hover", "pressed"):
            out[f"vow_{w}_{s}"] = (T.vow, w, s)
        out[f"mark_{w}"] = (T.badge, w)
    for s in ("default", "hover"):
        out[f"back_{s}"] = (T.back, s)
    for k, c in codes().items():
        out[f"trait_{c}"] = (T.trait, k)
    return out


def codes():
    return {k: f"1{i + 1}" for i, k in enumerate(k for w in Q.PATHS for k in Q.TRAITS[w])}


def paint(job):
    name, (f, *args) = job
    img = f(*args)
    img.save(HOME / f"{name}.png", optimize=True)
    return name


def data():
    def table(name, obj):
        return f"export const {name} = {json.dumps(obj, ensure_ascii=True)};\n"

    out = table("MAGIC", V.MAGIC) + table("LAYOUT", {k: U.mark(v) for k, v in Q.LAYOUTS.items()}) + table("ZONE", {k: V.zone(k) + "\u00a7r" for k in Q.ZONES})
    out += table("NAMED", Q.NAMED) + table("NAMES", {k: v[1] for k, v in Q.SCROLLS.items()}) + table("KANJI", {k: v[0] for k, v in Q.SCROLLS.items()}) + table("TRAITS", Q.TRAITS)
    out += table("TRAIT", {k: V.zone("trait") + U.mark(c) + "\u00a7r" for k, c in codes().items()})
    out += table("ICON", {**{k: f"path/trait_{c}" for k, c in codes().items()}, **{w: f"path/mark_{w}" for w in Q.PATHS}})
    (BP / "scripts" / "path_data.js").write_text(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--screens", action="store_true")
    ap.add_argument("--only", default="")
    a = ap.parse_args()
    (RP / "ui" / "jujutsu_path.json").write_text(U.dump(V.path()))
    data()
    PP.write()
    if a.screens:
        return
    HOME.mkdir(parents=True, exist_ok=True)
    jobs = [j for j in pieces().items() if not a.only or any(j[0].startswith(n) for n in a.only.split(","))]
    with ProcessPoolExecutor(4) as pool:
        done = list(pool.map(paint, jobs))
    print("path:", len(done), "textures", sum(f.stat().st_size for f in HOME.glob("*.png")) // 1024, "KB")


if __name__ == "__main__":
    main()
