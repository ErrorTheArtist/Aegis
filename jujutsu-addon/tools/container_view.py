import argparse
import re
from pathlib import Path

from PIL import Image

import screen_view as V

INV = ["diamond_sword", "bow_standby", "iron_pickaxe", "bread", "ender_pearl", "apple_golden", "potion_bottle_drinkable", "arrow", "bucket_water", "", "iron_ingot", "gold_ingot", "diamond", "redstone_dust", "",
       "coal", "stick", "string", "book_enchanted", "emerald", "", "bone", "gunpowder", "leather", "wheat", "", "feather", "", "quartz", "paper", "sugar", "", "clay_ball", "flint", "", "netherite_ingot"]
MANY = {3: 12, 7: 38, 10: 27, 11: 5, 12: 9, 15: 64, 16: 33, 17: 7, 19: 14, 21: 6, 22: 11, 23: 8, 24: 20, 26: 3, 28: 16, 29: 9, 30: 4, 32: 22, 33: 5}
ARMOR = ["iron_helmet", "", "iron_leggings", "netherite_boots"]
CHEST = ["", "gold_ingot", "", "ruby", "", "", "book_enchanted", "", "", "bone", "", "", "emerald", "", "string", "", "", "diamond", "", "", "coal", "", "", "arrow", "", "bread", ""]
RECIPES = ["wood_pickaxe", "stone_axe", "iron_sword", "gold_shovel", "diamond_hoe", "iron_helmet", "iron_chestplate", "iron_leggings", "iron_boots", "bow_standby", "shears", "flint_and_steel", "bucket_empty",
           "minecart_normal", "compass_item", "clock_item", "book_normal", "paper", "bread", "cookie", "door_wood", "sign", "bed_red", "lead", "name_tag", "fishing_rod_uncast", "arrow", "ladder", "sugar"]
OURS = {8: "record", 5: "divine_wheel"}
ON = {"#container_item_background": 0, "#container_item_modifier": 0, "#construction_tab_visible": True, "#equipment_tab_visible": True, "#items_tab_visible": True, "#nature_tab_visible": True,
      "#is_creative_layout": False, "#is_creative_mode": False, "#close_button_visible": True, "#crafting_label_text": "Crafting", "#empty_armor_image_visible": lambda i: not ARMOR[i],
      "#empty_offhand_image_visible": True, "#allow_hide_armor": True, "#is_left_tab_inventory": False, "#is_right_tab_inventory": True, "#tab_label_text": "Equipment", "#is_left_tab_search": False, "#is_left_tab_construct": False, "#is_left_tab_items": False, "#is_left_tab_nature": False,
      "#is_left_tab_equipment": True,
      "#is_right_tab_armor": False, "#is_right_tab_crafting": False, "#upper_label": "Chest", "#lower_label": "Inventory", "#chest_label": "Chest"}


class Icons(dict):
    def __init__(self, game):
        super().__init__()
        self.game = game

    def get(self, key, other=None):
        if not key:
            return None
        if key not in self:
            for path in (V.RP / "textures" / "items" / "jujutsu" / f"{key}.png", V.RP / "textures" / "items" / f"{key}.png", self.game / "textures" / "items" / f"{key}.png"):
                if path.exists():
                    self[key] = Image.open(path).convert("RGBA").resize((64, 64), Image.NEAREST)
                    break
            else:
                self[key] = None
        return self[key]


def words(game):
    out = {}
    for line in (game / "texts" / "en_US.lang").read_text(encoding="utf-8-sig").splitlines():
        if "=" in line and not line.startswith("#"):
            k, v = line.split("=", 1)
            out["text", k] = v.split("\t#")[0].strip()
    return out


def facts(game):
    out = dict(ON)
    bags = {"inventory_items": INV[9:], "hotbar_items": [OURS.get(i, n) for i, n in enumerate(INV[:9])], "combined_hotbar_and_inventory_items": INV, "armor_items": ARMOR, "offhand_items": [""],
            "crafting_input_items": ["stick", "", "", "diamond"], "crafting_output_items": ["diamond_sword"], "container_items": CHEST * 2, "recipe_book": RECIPES * 2, "furnace_ingredient_items": ["coal"], "furnace_fuel_items": ["coal"], "furnace_output_items": ["iron_ingot"]}
    for name, bag in bags.items():
        first = 9 if name == "inventory_items" else 0
        out[name, "#item_renderer_data"] = lambda i, b=bag: b[i] if i < len(b) else ""
        out[name, "#inventory_stack_count"] = lambda i, a=first: str(MANY.get(i + a, "")) if name else ""
        out[name, "#stack_count_visible"] = lambda i, a=first, n=name: i + a in MANY and n in ("inventory_items", "hotbar_items", "combined_hotbar_and_inventory_items")
        out[name, "#collection_total_items"] = 27 if name in ("inventory_items", "container_items") else len(bag)
        out[name, "#recipe_book_total_items"] = out[name, "#collection_total_items"]
    out["recipe_book", "#container_item_background"] = lambda i: (1, 0, 0, 1, 0, 5, 0)[i % 7]
    out.update(words(game))
    return out


SCREENS = {
    "inventory": ("crafting.inventory_screen", {"#is_survival_layout": True, "#is_recipe_book_layout": False, "#is_left_tab_inventory": True, "#is_left_tab_equipment": False}, {}),
    "recipes": ("crafting.inventory_screen", {"#is_survival_layout": False, "#is_recipe_book_layout": True}, {}),
    "table": ("crafting.crafting_screen", {"#is_survival_layout": True, "#is_recipe_book_layout": False}, {}),
    "chest": ("chest.small_chest_screen", {}, {}),
    "furnace": ("furnace.furnace_screen", {}, {}),
}
TOUCH = {"$desktop_screen": False, "$pocket_screen": True, "$touch": True, "$is_pocket_mode": True}
POCKET = {"inventory": "crafting_pocket.inventory_screen_pocket", "recipes": "crafting_pocket.inventory_screen_pocket", "table": "crafting_pocket.crafting_screen_pocket"}


def shot(pack, game, name, touch, size, k, icons, talk=False):
    ref, data, env = SCREENS[name]
    if touch:
        ref = POCKET.get(name, ref)
        env = {**env, **TOUCH}
    v = V.View(pack, size, {**facts(game), **data}, env, icons)
    img = V.meadow(*size, k)
    v.draw(img, v.open(ref), k)
    if talk:
        print(name, "missing", v.missing, "unknown", sorted(v.unknown))
    return img


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("game")
    ap.add_argument("-o", default="screens.png")
    ap.add_argument("--only")
    ap.add_argument("--touch", action="store_true")
    ap.add_argument("--vanilla", action="store_true")
    ap.add_argument("--size", default="400x240")
    ap.add_argument("-k", type=int, default=3)
    ap.add_argument("--cols", type=int, default=2)
    ap.add_argument("--talk", action="store_true")
    a = ap.parse_args()
    game = V.game(a.game)
    pack = V.Pack(game, None if a.vanilla else V.RP)
    icons = Icons(game)
    icons.update({"live_player_renderer": V.figure, "paper_doll_renderer": V.figure, "hud_player_renderer": V.figure})
    size = tuple(int(v) for v in re.fullmatch(r"(\d+)x(\d+)", a.size).groups())
    names = a.only.split(",") if a.only else list(SCREENS)
    shots = []
    for n in names:
        try:
            shots.append(shot(pack, game, n, a.touch, size, a.k, icons, a.talk))
        except Exception as e:
            print(n, type(e).__name__, e)
    cols = min(a.cols, len(shots))
    w, h = shots[0].size
    sheet = Image.new("RGB", (cols * (w + 6) - 6, -(-len(shots) // cols) * (h + 6) - 6), (16, 16, 18))
    for i, s in enumerate(shots):
        sheet.paste(s.convert("RGB"), (i % cols * (w + 6), i // cols * (h + 6)))
    sheet.save(a.o)
    print("wrote", a.o, sheet.size)


if __name__ == "__main__":
    main()
