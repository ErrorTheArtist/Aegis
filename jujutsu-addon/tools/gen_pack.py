#!/usr/bin/env python3
import json
import math
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import mahoraga_anims as MA
import view as V
from gen_drops import KINDS
from limitless_items import names
from sculpt import BP, NS, RP, wjson

GOLD = ((255, 240, 160), (232, 196, 84), (176, 134, 40), (104, 74, 22))
INK = (14, 18, 24)
SKILLS = names()


def portrait(size):
    bones, tex = V.load(RP / "models" / "entity" / "mahoraga.geo.json", RP / "textures" / "entity" / NS / "mahoraga.png")
    lib = json.loads((RP / "animations" / "mahoraga.animation.json").read_text())["animations"]
    worn = [(lib[f"{MA.A}.{n}"], 0.0, 1.0) for n in ("stance", "look", "tail", "wings", "wheel")]
    env = V.Env({"_q_life_time": 1.3, "_v_flare": 0.6, "_q_target_x_rotation": 6.0, "_q_target_y_rotation": -14.0})
    quads = V.faces(bones, V.bones_at(bones, V.pose(worn, env)), tex, MA.SCALE)
    cam = V.Camera((-1.7, 3.6, -6.6), (0.0, 3.7, -0.3), size, size, 34)
    a, b = (np.asarray(V.render(cam, quads, ss=3, floor=False, sky=((v,) * 3, (v,) * 3)).convert("RGB"), float) for v in (0, 255))
    alpha = np.clip(255 - (b - a).mean(2), 0, 255)
    rgb = np.clip(a / np.maximum(alpha, 1)[..., None] * 255, 0, 255)
    return Image.fromarray(np.dstack([rgb, alpha]).astype("uint8"), "RGBA")


def backdrop(size):
    k = 2
    n = size * k
    y, x = np.mgrid[0:n, 0:n] / n
    r = np.hypot(x - 0.5, y - 0.42)
    t = np.clip(1 - r * 1.35, 0, 1)[..., None] ** 1.4
    img = Image.fromarray((np.array(INK) * (1 - t) + np.array((38, 74, 78)) * t).astype("uint8"), "RGB").convert("RGBA")
    glow = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    d = ImageDraw.Draw(glow)
    rng = random.Random(8)
    for i in range(40):
        a = 2 * math.pi * i / 40 + rng.uniform(-0.05, 0.05)
        w, long = rng.uniform(0.010, 0.032), rng.uniform(0.52, 0.86)
        c = (0.5 * n, 0.42 * n)
        d.polygon([(c[0] + math.cos(a) * 0.18 * n, c[1] + math.sin(a) * 0.18 * n)] + [(c[0] + math.cos(a + s * w) * long * n, c[1] + math.sin(a + s * w) * long * n) for s in (-1, 1)],
                  fill=(226, 196, 96, 34))
    img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(1.5 * k)))
    return img.resize((size, size), Image.LANCZOS)


def pack_icon(size=256):
    img = backdrop(size)
    him = portrait(size)
    halo = Image.new("RGBA", (size, size), (222, 238, 240, 0))
    halo.putalpha(him.getchannel("A").filter(ImageFilter.GaussianBlur(7)).point(lambda v: int(v * 0.55)))
    img.alpha_composite(halo)
    img.alpha_composite(him)
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, size - 1, size - 1), outline=(*GOLD[3], 255), width=5)
    d.rectangle((3, 3, size - 4, size - 4), outline=(*GOLD[1], 255), width=2)
    return img.convert("RGB")


def main():
    wjson(RP / "textures" / "item_texture.json", {"resource_pack_name": NS, "texture_name": "atlas.items", "texture_data": {
        f"{NS}_{n}": {"textures": [f"textures/items/{NS}/{n}"]} for n in ("record", *KINDS, *SKILLS)}})
    icon = pack_icon()
    for pack in (BP, RP):
        pack.mkdir(parents=True, exist_ok=True)
        icon.save(pack / "pack_icon.png")
    texts = {
        f"entity.{NS}:mahoraga.name": "Divine General Mahoraga",
        f"entity.{NS}:drop.name": "Treasure",
        f"item.{NS}:record.name": "Jujutsu Record",
        **{f"item.{k['item']}.name": k["name"] for k in KINDS.values()},
    }
    (RP / "texts").mkdir(parents=True, exist_ok=True)
    wjson(RP / "texts" / "languages.json", ["en_US"])
    (RP / "texts" / "en_US.lang").write_text("".join(f"{k}={v}\n" for k, v in texts.items()))


if __name__ == "__main__":
    main()
