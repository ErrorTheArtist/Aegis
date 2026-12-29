import json
import shutil
import sys
import tempfile
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import gen_hud as G
import gen_inventory as I
import hud_plan as Q
import hud_ui as U
import screen_view as V

RP = ROOT / "resource_pack"
UI = RP / "ui"
failed = []
count = 0


def ok(test, text):
    global count
    count += 1
    if not test:
        failed.append(text)


def load(name):
    return json.loads((UI / f"{name}.json").read_text())


book, screen = load("jujutsu_hud"), load("hud_screen")
ok(book == json.loads(json.dumps(U.library())) and screen == json.loads(json.dumps(U.screen())), "the bars are what the tool writes")
ok(load("_ui_defs")["ui_defs"] == ["ui/jujutsu_record.json", "ui/jujutsu_path.json", "ui/jujutsu_inventory.json", "ui/jujutsu_hud.json"], "the game is told of every screen")
ok({p.name for p in UI.glob("*.json")} == {"_ui_defs.json", "server_form.json", "jujutsu_record.json", "jujutsu_path.json", "jujutsu_inventory.json", "jujutsu_hud.json", "hud_screen.json", "inventory_screen.json", "inventory_screen_pocket.json"}, "no other screen is touched")
ok("boss" not in json.dumps(screen).lower(), "the boss bar is the game's own")
for name in ("heart_renderer", "hunger_renderer", "armor_renderer"):
    ok(screen[name] == {"ignored": True, "visible": False, "bindings": []}, f"{name} never shows")
for p in (RP / "textures" / "ui").glob("*.png"):
    ok(p.name.startswith(("hotbar_", "selected_hotbar", "experience", "bubble", "horse_")), f"{p.name}: only the hotbar's own art is replaced")
credit = json.dumps(book["credit"])
ok("bindings" not in credit and book["credit"]["anchor_from"] == book["credit"]["anchor_to"] == "top_right", "the credit always shows in the top right corner")
ok(Q.LINES == ["This fan made addon belongs to", "Meric", "discord - alwaysmeric"], "the credit says what it must")
ok(any("jujutsu_credit@jujutsu_hud.credit" in c for c in screen["root_panel"]["modifications"][0]["value"]), "the credit is on the screen")
used = set()


def walk(v):
    if isinstance(v, dict):
        for k, x in v.items():
            if "@jujutsu_hud." in k:
                used.add(k.split("@jujutsu_hud.")[1])
            if k == "texture":
                ok((RP / f"{x}.png").exists(), f"{x} exists")
            if k == "source_property_name":
                ok(x.count("(") == x.count(")"), f"{x} closes its brackets")
            walk(x)
    elif isinstance(v, list):
        for x in v:
            walk(x)
    elif isinstance(v, str) and v.startswith("@jujutsu_hud."):
        used.add(v.split(".")[1])


walk(book)
walk(screen)
ok(set(book) - used == {"namespace"} and used <= set(book), f"every part is used {set(book) ^ used}")
for name, folder in ((Q.STEPS, "cover"), (Q.RINGS, "ring")):
    ok(sorted(p.stem for p in (G.OUT / folder).glob("*.png")) == [f"{i:02d}" for i in range(name + 1)], f"{folder}: every step is painted")
for name, art, frames in (("ooze", "blood", Q.FLOW), ("ooze", "amber", Q.FLOW), ("ooze", "venom", Q.FLOW), ("ooze", "ash", Q.FLOW), ("surge", "azure", Q.FLOW), ("surge", "violet", Q.FLOW), ("strike", "flash", 6), ("burn", "held", 8)):
    a = book[name]
    ok(a["frame_count"] == frames and Image.open(G.OUT / f"{art}.png").width == frames * a["frame_step"], f"{art}: the reel has its {frames} frames")
for folder in (G.OUT, RP / "textures" / "ui" / "jujutsu" / "inventory"):
    sizes = [p.stat().st_size for p in folder.rglob("*.png")]
    ok(sum(sizes) < 2.4e6, f"{folder.name}: light enough ({sum(sizes) / 1e6:.1f} MB)")
    for p in folder.rglob("*.png"):
        w, h = Image.open(p).size
        ok(max(w, h) <= 4096 and w * h <= 5e6, f"{p.name}: loads on a phone")
for p in [*(RP / "textures" / "ui").glob("*.json"), *(RP / "textures" / "ui" / "jujutsu" / "inventory").glob("*.json")]:
    side = json.loads(p.read_text())
    n = side["nineslice_size"]
    n = [n] * 4 if isinstance(n, (int, float)) else n
    w, h = side["base_size"]
    ok(p.with_suffix(".png").exists() and n[0] + n[2] < w + 1 and n[1] + n[3] < h + 1, f"{p.name}: its corners fit")

lines = json.loads(Path(sys.argv[1]).read_text())
with tempfile.TemporaryDirectory() as tmp:
    pack = Path(tmp)
    (pack / "ui").mkdir()
    shutil.copy(UI / "jujutsu_hud.json", pack / "ui")
    (pack / "textures").symlink_to(RP / "textures")
    shelf = V.Pack(None, pack)

    def show(line, part="hud", **more):
        data = {U.TITLE: line, "#hud_visible_centered": True, "#hud_visible_not_centered": False, "#hud_visible_centered_touch": False, **more}
        view = V.View(shelf, (427, 240), data, {}, {}, 0.3)
        root = view.open(f"jujutsu_hud.{part}")
        out = {n.name.split("@")[0]: n for *_, n, clip, alpha in ((*e[:2], e[2], e[3], e[4]) for e in view.listed(root)) if n.type in ("image", "label")}
        view.draw(Image.new("RGBA", (427 * 2, 240 * 2)), root, 2)
        ok(not view.missing and not view.unknown, f"missing {view.missing} {set(view.unknown)}")
        return out

    def fields(line):
        out, at = {}, len(Q.MARKER)
        for name, wide in Q.FIELDS:
            out[name] = line[at:at + wide].replace(Q.PAD, "")
            at += wide
        return out

    ok(len(lines) >= 9, f"the script sent its lines ({len(lines)})")
    for name, line in lines.items():
        f = fields(line)
        s = show(line)
        for part, tex in (("hp_lost", f"cover/{f['hp']}"), ("hp_empty", f"cover/{f['hpt']}"), ("ce_lost", f"cover/{f['ce']}"), ("ce_empty", f"cover/{f['cet']}"), ("fd_empty", f"cover/{f['fd']}"), ("ring", f"ring/{f['xp']}")):
            ok(s[part].props["#texture"] == f"{U.TEX}/{tex}", f"{name}: {part} is {tex}")
        for part, key in (("hp_text", "hpx"), ("fd_text", "fdx"), ("level", "lv")):
            ok(s[part].props["#text"] == f[key], f"{name}: {part} says {f[key]}")
            ok(V.View.wide(f[key]) * s[part].p.get("font_scale_factor", 1) <= s[part].rect[2] + 1, f"{name}: {f[key]} fits")
        ok(("ce_text" in s) == (f["ces"] not in "sl") and ("ce_dry" in s) == (f["ces"] == "l") and ("sealed" in s) == (f["ces"] == "s") and ("flash" in s) == (f["ces"] == "f"), f"{name}: the energy bar shows its state {f['ces']}")
        for k in ("hp_n", "hp_p", "hp_w"):
            ok((k in s) == (k[-1] == f["hpc"]), f"{name}: {k}")
        for k in ("fd_n", "fd_h"):
            ok((k in s) == (k[-1] == f["fdc"]), f"{name}: {k}")
        for k in "scn":
            ok((f"crest_{k}" in s) == (k == f["path"]), f"{name}: crest {k}")
        ok(("fire_s" in s, "fire_c" in s) == (f["path"] == "s", f["path"] == "c"), f"{name}: the flame of its path")
        ok(("low" in s) == (f["low"] == "1") and ("golden" in s) == (f["abs"] == "1") and ("fed" in s) == (f["fed"] == "1") and ("plate" in s) == ("armor" in s) == (f["ar"] != ""), f"{name}: the lights")
        for n in s.values():
            x, y, w, h = n.rect
            ok(w > 0 and h > 0 and x + w <= 176 and y + h <= 72, f"{name}: {n.name} stays in the corner")
    one = lines["fresh"]
    ok(not show("Welcome"), "another title draws nothing")
    ok(not show(one[:6] + "0" + one[7:]), "a hidden line hides them")
    ok(not show(one[:5] + "0" + one[6:]), "a line of another version is ignored")
    ok(not show(one, **{"#hud_visible_centered": False}), "they go with the rest of the screen")
    film = lambda code: show(Q.MARKER + "".join({"v": Q.VERSION, "show": "0", "film": code}.get(k, "0" if k in Q.NUMS else "").ljust(w, Q.PAD) for k, w in Q.FIELDS), "film")
    for code, word in Q.FILM.items():
        s = film(code)
        ok(("top" in s and "bottom" in s) == (code != "n"), f"film {code}: the bars")
        ok({k for k in Q.TITLES if k in s} == ({word} if word else set()), f"film {code}: its words")
        if code != "n":
            ok(all(s[k].rect[2] >= 427 and 24 <= s[k].rect[3] <= 32 for k in ("top", "bottom")), "the bars are as wide as the screen")
    ok(not show(one, "film"), "no bars while playing")
    order = json.dumps(screen["root_panel"])
    ok(order.index("jujutsu_film@") < order.index("jujutsu_credit@") and book["credit"].get("layer", 0) > book["film"]["layer"], "the credit stays above the bars")
    wide = Q.SPOT[0] + Q.HP[0] + Q.HP[2] + 3
    ok(wide <= (427 - 182) / 2 + 1, f"the bars end where the boss bar begins ({wide})")

print(f"hud: {count} checks, {len(failed)} failed")
for f in failed[:30]:
    print("  \u2717", f)
sys.exit(1 if failed else 0)
