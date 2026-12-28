#!/usr/bin/env python3
import argparse
import json
import math

import numpy as np

import gen_wheel as GW
import paint as P
import view as V
from effects_entity import controller
from planes import Planes, Sheet, picture
from sculpt import BP, FORMAT, NS, RP, num, wjson

DROP = f"{NS}:drop"
KINDS = {
    GW.SHORT: {"item": GW.ITEM, "name": "Mahoraga's Wheel", "from": GW.CENTRE, "to": (0.0, 9.0, 0.0), "size": 0.92, "tilt": 30.0},
}
KIND, SIZE = f"{NS}:kind", f"{NS}:size"
HAND = ("item", "float")
SHEET = Sheet(256, 128).spot("seal", 128, 128).spot("beam", 128, 128)


def moved(name, k):
    held = json.loads((RP / "models" / "entity" / f"{name}.geo.json").read_text())["minecraft:geometry"][0]
    spot = lambda p: [num((p[i] - k["from"][i]) * k["size"] + k["to"][i]) for i in range(3)]
    bones = [{"name": "turn", "pivot": list(k["to"])}, {"name": "tilt", "parent": "turn", "pivot": list(k["to"]), "rotation": [k["tilt"], 0, 0]}]
    for b in held["bones"]:
        if b["name"] in HAND:
            continue
        out = {**b, "pivot": spot(b["pivot"]), "parent": "tilt" if b.get("parent") in HAND else b["parent"]}
        if b["name"] == "cord":
            out["rotation"] = [-k["tilt"], 0, 0]
        out["cubes"] = [{**c, "origin": spot(c["origin"]), "size": [num(v * k["size"]) for v in c["size"]], **({"pivot": spot(c["pivot"])} if "pivot" in c else {})} for c in b.get("cubes", [])]
        bones.append(out)
    return {"format_version": "1.16.0", "minecraft:geometry": [{
        "description": {**held["description"], "identifier": f"geometry.{NS}.drop_{name}", "visible_bounds_width": 3, "visible_bounds_height": 3, "visible_bounds_offset": [0, 0.7, 0]}, "bones": bones}]}


def seal():
    n = 128
    a = P.sigil(n * 2).reshape(n, 2, n, 2).mean((1, 3))
    x, y = P.grid(n)
    r = np.hypot(x, y)
    k = np.clip(a * 1.25 + 0.34 * np.exp(-(r / 0.42) ** 2) + 0.16 * P.step(1.0, 0.7, r), 0, 1) * P.step(1.0, 0.94, r)
    return P.rgba(np.array((255, 206, 96), float) + (np.array((255, 246, 206), float) - (255, 206, 96)) * np.clip(a, 0, 1)[..., None], k * 0.86)


def beam():
    n = 128
    x, y = P.grid(n)
    up = np.clip((1 - y) / 2, 0, 1)
    ray = np.exp(-(x / 0.30) ** 2) + 0.55 * np.exp(-((x - 0.38) / 0.07) ** 2) + 0.45 * np.exp(-((x + 0.44) / 0.09) ** 2)
    k = np.clip(ray, 0, 1) * (1 - up) ** 1.7 * P.step(0.0, 0.03, up) * P.step(1.0, 0.72, np.abs(x))
    return P.rgba(np.broadcast_to(np.array((255, 220, 130), float), (n, n, 3)), k * 0.42)


def glow():
    g = Planes(f"geometry.{NS}.drop_glow", SHEET, (3, 3), (0, 0.7, 0))
    g.bone("seal")
    g.sheet_y("seal", -10.5, 0.45, -10.5, 21, 21, "seal")
    g.bone("beam")
    for a in (0, 60, 120):
        g.sheet_z("beam", -6.5, 0.5, 0, 13, 22, "beam", (0, a, 0), (0, 0, 0))
    return g


def animations():
    t = "q.life_time"
    return {
        f"animation.{NS}.drop.turn": {"loop": True, "bones": {"turn": {"rotation": [0, f"{t} * 42", 0], "position": [0, f"math.sin({t} * 110) * 0.9", 0]}}},
        f"animation.{NS}.drop.live": {"loop": True, "bones": {"spin": {"rotation": [0, GW.SPIN, 0]}, **GW.SWAY}},
        f"animation.{NS}.drop.glow": {"loop": True, "bones": {"seal": {"rotation": [0, f"{t} * -36", 0], "scale": [f"1 + math.sin({t} * 130) * 0.04"]},
                                                              "beam": {"rotation": [0, f"{t} * 20", 0], "scale": [1, f"0.92 + math.sin({t} * 90) * 0.08", 1]}}},
    }


def behaviour():
    return {"format_version": FORMAT, "minecraft:entity": {
        "description": {"identifier": DROP, "is_spawnable": False, "is_summonable": True, "properties": {
            KIND: {"type": "int", "range": [0, 63], "default": 0, "client_sync": True}, SIZE: {"type": "float", "range": [0.05, 4.0], "default": 1.0, "client_sync": True}}},
        "components": {
            "minecraft:type_family": {"family": ["jujutsu_drop", "inanimate"]},
            "minecraft:collision_box": {"width": 0.5, "height": 0.5},
            "minecraft:physics": {},
            "minecraft:pushable_by_block": {},
            "minecraft:damage_sensor": {"triggers": [{"deals_damage": "no"}]},
            "minecraft:health": {"value": 1, "max": 1},
            "minecraft:fire_immune": {},
            "minecraft:knockback_resistance": {"value": 1.0},
            "minecraft:breathable": {"breathes_air": True, "breathes_water": True, "suffocate_time": 0},
            "minecraft:buoyant": {"base_buoyancy": 1.0, "apply_gravity": True, "movement_type": "none",
                                  "liquid_blocks": ["minecraft:water", "minecraft:flowing_water", "minecraft:lava", "minecraft:flowing_lava"]},
            "minecraft:inventory": {"inventory_size": 1, "private": True},
            "minecraft:nameable": {"always_show": False, "allow_name_tag_renaming": False},
            "minecraft:persistent": {}},
        "events": {}}}


def client():
    return {"format_version": "1.10.0", "minecraft:client_entity": {"description": {
        "identifier": DROP,
        "materials": {"solid": "entity_alphatest", "glow": "entity_alphablend"},
        "textures": {**{n: f"textures/entity/{NS}/{n}" for n in KINDS}, "glow": f"textures/entity/{NS}/fx/drop_glow"},
        "geometry": {**{n: f"geometry.{NS}.drop_{n}" for n in KINDS}, "glow": f"geometry.{NS}.drop_glow"},
        "animations": {n: f"animation.{NS}.drop.{n}" for n in ("turn", "live", "glow")},
        "scripts": {"animate": ["turn", "live", "glow"], "scale": f"q.property('{SIZE}') * math.min(1, 0.05 + q.life_time * 5)"},
        "render_controllers": [f"controller.render.{NS}.drop", f"controller.render.{NS}.drop_glow"]}}}


def renders():
    kind = f"q.property('{KIND}')"
    return {f"controller.render.{NS}.drop": {
        "arrays": {"geometries": {"Array.shapes": [f"Geometry.{n}" for n in KINDS]}, "textures": {"Array.skins": [f"Texture.{n}" for n in KINDS]}},
        "geometry": f"Array.shapes[{kind}]", "materials": [{"*": "Material.solid"}], "textures": [f"Array.skins[{kind}]"]},
        **controller("drop_glow", "glow", "glow", ["glow"], None, True)}


def write():
    for n, k in KINDS.items():
        wjson(RP / "models" / "entity" / f"drop_{n}.geo.json", moved(n, k), compact=True)
    wjson(RP / "models" / "entity" / "drop_glow.geo.json", glow().json(), compact=True)
    picture("drop_glow", SHEET.paint({"seal": seal(), "beam": beam()}))
    wjson(RP / "animations" / "drop.animation.json", {"format_version": "1.8.0", "animations": animations()})
    wjson(RP / "render_controllers" / "drop.render_controllers.json", {"format_version": "1.10.0", "render_controllers": renders()})
    wjson(RP / "entity" / "drop.entity.json", client())
    wjson(BP / "entities" / "drop.json", behaviour())
    lines = ",\n".join(f"  {{ id: {json.dumps(k['item'])}, name: {json.dumps(k['name'])} }}" for k in KINDS.values())
    (BP / "scripts" / "drop_data.js").write_text(f"export const KINDS = [\n{lines},\n];\n")
    print(f"drops: {', '.join(KINDS)}")


def quads(kind, t, at=(0, 0, 0)):
    env = V.Env({"_q_life_time": t})
    lib = animations()
    posed = V.pose([(a, t, 1.0) for a in lib.values()], env)
    out = []
    for name, png in ((f"drop_{kind}", f"{kind}.png"), ("drop_glow", "fx/drop_glow.png")):
        bones, tex = V.load(RP / "models" / "entity" / f"{name}.geo.json", RP / "textures" / "entity" / NS / png)
        clear = name == "drop_glow"
        for q in V.faces(bones, V.bones_at(bones, posed), tex, 1.0, at):
            out.append((*q, "blend", (*at, 1), False) if clear else q)
    return out


def preview(path):
    size = (420, 380)
    frames = []
    for i, kind in enumerate(KINDS):
        for t in (0.6, 2.4, 4.4):
            frames.append((V.render(V.Camera((0.2, 1.5, -2.1), (0, 0.45, 0), *size, 44), quads(kind, t), ss=2), f"{kind} {t} s"))
    frames.append((V.render(V.Camera((0.6, 1.62, -3.2), (0, 0.3, 0), *size, 60), quads(GW.SHORT, 1.0), ss=2), "from a player's eyes"))
    frames.append((V.render(V.Camera((0, 3.4, -0.6), (0, 0, 0), *size, 40), quads(GW.SHORT, 1.0), ss=2), "from above"))
    V.sheet(frames, 4).save(path)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    a = ap.parse_args()
    write()
    if a.preview:
        preview(a.preview)
