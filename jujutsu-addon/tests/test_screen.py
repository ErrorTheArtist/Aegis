import json
import re
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import path_plan as Q
import path_ui as W
import record_plan as R
import record_ui as U
import record_view as V

UI = ROOT / "resource_pack" / "ui"
failed = []
count = 0


def ok(test, text):
    global count
    count += 1
    if not test:
        failed.append(text)


book = json.loads((UI / "jujutsu_record.json").read_text())
form = json.loads((UI / "server_form.json").read_text())
listed = json.loads((UI / "_ui_defs.json").read_text())["ui_defs"]
paths = json.loads((UI / "jujutsu_path.json").read_text())
ok(listed[:2] == ["ui/jujutsu_record.json", "ui/jujutsu_path.json"], "the game is told of both screens")
ok(book == json.loads(U.dump(U.record())) and form == json.loads(U.dump(U.host(path=(f"fork@{W.NS}.screen", W.MAGIC)))) and paths == json.loads(U.dump(W.path())), "the screens are what the tool writes")
ok(set(form) == {"namespace", "main_screen_content", "jujutsu_host"}, "nothing else of the game's own screen changes")
text = json.dumps(form)
ok("@server_form.long_form" in text and "@server_form.custom_form" in text, "every other form keeps the game's look")

ok(W.MAGIC != U.MAGIC and not W.MAGIC.startswith(U.MAGIC) and not U.MAGIC.startswith(W.MAGIC), "each screen knows its own forms")
names = {"jujutsu_record": set(book), "jujutsu_path": set(paths)}
used = {n: set() for n in names}


def walk(v, where):
    if isinstance(v, dict):
        for k, x in v.items():
            for home, ref in re.findall(r"@(jujutsu_record|jujutsu_path)\.(\w+)", k):
                ok(ref in names[home], f"{where}: {home}.{ref} exists")
                used[home].add(ref)
            if k == "source_property_name":
                try:
                    V.evaluate(x, {q: "" for q in re.findall(r"#[a-z_]+", x)})
                except Exception as e:
                    ok(False, f"{where}: {x}: {e}")
                ok(x.count("(") == x.count(")"), f"{where}: {x} closes its brackets")
            if k == "texture" and str(x).startswith("textures/ui/jujutsu"):
                ok((ROOT / "resource_pack" / f"{x}.png").exists(), f"{where}: {x} exists")
            walk(x, k if "@" in k or isinstance(x, dict) else where)
    elif isinstance(v, list):
        for x in v:
            walk(x, where)
    elif isinstance(v, str):
        for home, ref in re.findall(r"^@?(jujutsu_record|jujutsu_path)\.(\w+)$", v):
            ok(ref in names[home], f"{where}: {home}.{ref} exists")
            used[home].add(ref)


walk(book, "record")
walk(paths, "path")
walk(form, "form")
for home in names:
    ok(names[home] - used[home] == {"namespace"}, f"{home}: every part is used {names[home] - used[home]}")
moves = {k: v for k, v in [*book.items(), *paths.items()] if isinstance(v, dict) and "anim_type" in v}
for k, v in moves.items():
    if v["anim_type"] in ("wait",) or "duration" in v:
        ok(v["duration"] > 0, f"{k}: it takes time")
    if v["anim_type"] == "flip_book":
        ok(v["fps"] > 0 and v["frame_count"] > 1 and v["frame_step"] > 0, f"{k}: it has frames")

pages = json.loads(Path(sys.argv[1]).read_text())
ok(len(pages) >= 20, "every page is drawn")
for em in (8.4, 9.4):
    V.EM[0] = em
    for name, f in pages.items():
        for size in ((427, 240), (390, 293), (640, 360)):
            s = V.Screen(f)
            s.layout(*size)
            shown = 0
            for n, x, y, clip in s.out:
                spec = n["spec"]
                if spec.get("type") == "label":
                    words = n["props"].get("#text") or spec.get("text", "")
                    words = n["props"].get(words, words)
                    ok(not n.get("cut"), f"{name} {size} {em}: {words!r} fits")
                    ok(not words.startswith("#"), f"{name}: {words} is filled in")
                    shown += 1
                elif spec.get("type") == "image":
                    t = n["props"].get("#texture") or spec.get("texture")
                    if t and t.startswith("textures/ui/jujutsu"):
                        ok((ROOT / "resource_pack" / f"{t}.png").exists(), f"{name}: {t} exists")
            ok(shown > 0 or name == "contents", f"{name} {size}: its text shows ({shown})")
V.EM[0] = 8.4

art = ROOT / "resource_pack" / "textures" / "ui" / "jujutsu"
drawn = sorted(p for p in art.rglob("*.png") if p.relative_to(art).parts[0] not in ("hud", "inventory"))
sizes = [p.stat().st_size for p in drawn]
ok(sum(sizes) < 14e6, f"the art stays under 14 MB ({sum(sizes) / 1e6:.1f})")
for p in drawn:
    w, h = Image.open(p).size
    ok(max(w, h) <= 4096 and w * h <= 5e6, f"{p.name}: {w}\u00d7{h} loads on a phone")
for name, code in R.PLATE_CODE.items():
    w, h, n = R.STRIP
    long, tall = Image.open(art / "plate" / f"{code}.png").size
    ok(long == w * n and tall == h, f"{name}: the print has its {n} frames")
for folder, codes in (("head", R.HEAD_CODE), ("still", R.STILL_CODE)):
    ok(all((art / folder / f"{c}.png").exists() for c in codes.values()), f"{folder}: every one is painted")

drawn = {n for n, f in pages.items() if f["title"].startswith(W.MAGIC)}
ok(drawn == {"fork", "become_sorcerer", "become_curse"}, f"the three pages of the choice are drawn {drawn}")

print(f"screen: {count} checks, {len(failed)} failed")
for f in failed[:30]:
    print("  \u2717", f)
sys.exit(1 if failed else 0)
