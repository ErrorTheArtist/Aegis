import argparse
import re

from PIL import Image

import container_view as C
import hud_plan as Q
import screen_view as V

FEEDS = {
    "sorcerer": dict(path="s", hp=74, hpt=86, hpx="15/20", ce=62, cet=62, ces="o", cex="75/120", fd=84, fdx="17/20", fed=1, ar=15, lv=24, xp=31),
    "curse": dict(path="c", hp=22, hpt=34, low=1, hpx="4/20", ce=88, cet=99, ces="f", cex="106/120", fd=59, fdx="12/20", fed=0, ar="", lv=7, xp=12),
    "unsworn": dict(path="n", hp=99, hpt=99, abs=1, hpx="20/20", ce=0, cet=0, ces="s", cex="", fd=99, fdx="20/20", fed=1, ar=20, lv=0, xp=0),
    "film": dict(show=0, film="v"),
    "skip": dict(show=0, film="h"),
    "sick": dict(path="s", hp=50, hpt=50, hpc="p", hpx="10/20", ce=99, cet=99, ces="b", cex="220/220", fd=25, fdx="5/20", fed=0, fdc="h", ar=7, lv=112, xp=44),
}


def line(**v):
    v = {"v": Q.VERSION, "show": 1, "film": "n", "hpc": "n", "low": 0, "abs": 0, "fdc": "n", **v}
    out = Q.MARKER
    for name, wide in Q.FIELDS:
        s = str(v.get(name, ""))
        out += s.rjust(wide, "0")[-wide:] if name in Q.NUMS else s.ljust(wide, Q.PAD)[:wide]
    return out


def strip(names, right=False):
    def draw(img, n, k, view):
        x, y = n.rect[:2]
        for i, name in enumerate(names):
            pic = view.pack.texture(f"textures/ui/{name}")[0].resize((9 * k, 9 * k), Image.LANCZOS)
            at = x - 8 * i - 9 if right else x + 8 * i
            img.alpha_composite(pic, (round(at * k), round(y * k)))

    return draw


def slots(img, n, k, view):
    x, y = n.rect[:2]
    for i in range(9):
        pic = view.pack.texture(f"textures/ui/hotbar_{i}")[0].resize((20 * k, 22 * k), Image.LANCZOS)
        img.alpha_composite(pic, (round((x + 20 * i) * k), round(y * k)))


ROWS = {"heart_renderer": strip(["heart"] * 10), "hunger_renderer": strip(["hunger_full"] * 10, True), "armor_renderer": strip(["armor_full"] * 10), "bubbles_renderer": strip(["bubble"] * 7 + ["bubble_pop"], True),
        "horse_heart_renderer": strip(["horse_heart"] * 9 + ["horse_heart_half"], True), "hotbar_slots_renderer": slots}


def shot(pack, game, feed, touch, size, k, icons, boss, t, water):
    flags = {"#hud_visible_centered": not touch, "#hud_visible_not_centered": touch, "#hud_visible_centered_touch": False}
    data = {**C.facts(game), "#hud_title_text_string": line(**FEEDS[feed]) if feed else "", "#hud_visible": True, "#hud_visible_centered_gui_elements": not touch, "#show_survival_ui": True, "#is_armor_visible": True,
            "#hotbar_visible": feed not in ("film", "skip"), "#hotbar_with_xp_bar": True, "#exp_progress": 0.36, "#level_number": "24", "#boss_hud_touch_padding": touch, "#boss_grid_dimension": [1, 1], "#is_not_riding_bubbles": water,
            "#survival_horse_hearts": False, "#horse_hearts_touch": False, "#hotbar_grid_dimensions": [9, 1], "#exp_bar_size_x": 180, "#exp_bar_size_y": 5, "#paper_doll_visible": False, **flags}
    data["boss_bars", "#bar_visible"] = bool(boss)
    data["boss_bars", "#bossName"] = boss or ""
    data["boss_bars", "#progress_percentage"] = 0.38
    data["hotbar_items", "#slot_selected"] = lambda i: i == 2
    v = V.View(pack, size, data, {**C.TOUCH} if touch else {}, icons, t)
    for name, f in ROWS.items():
        icons[name] = lambda img, n, k_, f=f: f(img, n, k_, v)
    img = V.meadow(*size, k)
    v.draw(img, v.open("hud.root_panel"), k)
    return img, v


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("game")
    ap.add_argument("-o", default="hud.png")
    ap.add_argument("--only", default="sorcerer,curse,unsworn,sick")
    ap.add_argument("--size", default="427x240")
    ap.add_argument("--touch", action="store_true")
    ap.add_argument("--off", action="store_true")
    ap.add_argument("--water", action="store_true")
    ap.add_argument("--boss")
    ap.add_argument("--crop")
    ap.add_argument("--gif", type=int, default=0)
    ap.add_argument("-t", type=float, default=0.4)
    ap.add_argument("-k", type=int, default=3)
    ap.add_argument("--cols", type=int, default=2)
    ap.add_argument("--talk", action="store_true")
    a = ap.parse_args()
    game = V.game(a.game)
    pack, icons = V.Pack(game), C.Icons(game)
    icons.update({"hud_player_renderer": V.figure})
    size = tuple(int(v) for v in re.fullmatch(r"(\d+)x(\d+)", a.size).groups())
    box = tuple(int(v) * a.k for v in a.crop.split(",")) if a.crop else None

    def one(name, t):
        img, v = shot(pack, game, None if a.off else name, a.touch, size, a.k, icons, a.boss, t, a.water)
        if a.talk:
            print(name, "missing", v.missing, "unknown", sorted(v.unknown))
        return (img.crop(box) if box else img).convert("RGB")

    names = a.only.split(",")
    if a.gif:
        frames = [one(names[0], i / 12) for i in range(a.gif)]
        frames[0].save(a.o, save_all=True, append_images=frames[1:], duration=83, loop=0)
    else:
        shots = [one(n, a.t) for n in names]
        cols = min(a.cols, len(shots))
        w, h = shots[0].size
        sheet = Image.new("RGB", (cols * (w + 6) - 6, -(-len(shots) // cols) * (h + 6) - 6), (16, 16, 18))
        for i, s in enumerate(shots):
            sheet.paste(s, (i % cols * (w + 6), i // cols * (h + 6)))
        sheet.save(a.o)
    print("wrote", a.o)


if __name__ == "__main__":
    main()
