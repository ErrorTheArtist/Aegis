import json
import re
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import gen_drops as GD
import mahoraga_anims as MA
import mahoraga_skills as MS
import molang as M
import view as V

BP, RP = ROOT / "behavior_pack", ROOT / "resource_pack"
UUIDS = {"bp": ["9d529644-98b4-4d3e-bd2f-3f14c797db74", "3340f41b-b430-4294-9593-7d9d8f524b9e", "9b6ac7d1-401b-4e26-93be-4a7500d924b3"],
         "rp": ["aecc9f1f-6e77-4ae8-8c43-188d75a9ab9f", "d550a645-d327-4955-a7c7-c50320830e83"]}
failed = []
count = 0


def ok(test, text):
    global count
    count += 1
    if not test:
        failed.append(text)


def load(path):
    try:
        return json.loads(path.read_text())
    except ValueError as e:
        ok(False, f"{path.relative_to(ROOT)}: {e}")
        return {}


docs = {p: load(p) for pack in (BP, RP) for p in sorted(pack.rglob("*.json"))}
ok(len(docs) > 10, "the packs hold their files")


def gather(folder, key):
    out = {}
    for p, d in docs.items():
        if folder in p.parts:
            out.update(d.get(key, {}))
    return out


animations, controllers = gather("animations", "animations"), gather("animation_controllers", "animation_controllers")
renders, sounds = gather("render_controllers", "render_controllers"), gather("sounds", "sound_definitions")
geometry = {g["description"]["identifier"]: g for p, d in docs.items() if "models" in p.parts for g in d["minecraft:geometry"]}
atlas = docs[RP / "textures" / "item_texture.json"]["texture_data"]
lang = dict(l.split("=", 1) for l in (RP / "texts" / "en_US.lang").read_text().splitlines() if "=" in l)

man = {"bp": docs[BP / "manifest.json"], "rp": docs[RP / "manifest.json"]}
for k, m in man.items():
    ok([m["header"]["uuid"], *(x["uuid"] for x in m["modules"])] == UUIDS[k], f"{k}: the UUIDs never change")
    ok(m["header"]["version"] == man["bp"]["header"]["version"], f"{k}: one version everywhere")
    ok(all(x["version"] == m["header"]["version"] for x in [*m["modules"], *m["dependencies"]] if "module_name" not in x), f"{k}: modules and dependencies follow the version")
    ok("made by Meric" in m["header"]["description"] and "alwaysmeric" in m["header"]["description"], f"{k}: the credit stays")
    ok(m["header"]["min_engine_version"] == [1, 26, 70], f"{k}: targets 1.26.70")
needs = lambda k: [d.get("uuid") for d in man[k]["dependencies"]]
ok(UUIDS["rp"][0] in needs("bp") and UUIDS["bp"][0] in needs("rp"), "the packs depend on each other")
ok({"module_name": "@minecraft/server", "version": "2.12.0"} in man["bp"]["dependencies"], "the scripts ask for @minecraft/server 2.12.0")
ok({"module_name": "@minecraft/server-ui", "version": "2.4.0"} in man["bp"]["dependencies"], "and for @minecraft/server-ui 2.4.0")
script = next(m for m in man["bp"]["modules"] if m["type"] == "script")
ok((BP / script["entry"]).exists(), "the script entry exists")

servers = {}
for p, d in docs.items():
    if "entities" not in p.parts or "loot_tables" in p.parts:
        continue
    e = d["minecraft:entity"]
    who = e["description"]["identifier"]
    servers[who] = e
    ok(d["format_version"] == "1.26.70", f"{who}: format 1.26.70")
    groups, events = e.get("component_groups", {}), e.get("events", {})
    text = json.dumps(e)
    for word in ("minecraft:pushable\"", "simulate_waves"):
        ok(word not in text, f"{who}: {word} is gone from the format")
    named = re.findall(r'"event": "([^"]+)"', text)
    ok(all(n in events for n in named), f"{who}: every event it calls exists")
    for n, ev in events.items():
        for part in ("add", "remove"):
            ok(all(g in groups for g in ev.get(part, {}).get("component_groups", [])), f"{who} {n}: its groups exist")
        for prop in ev.get("set_property", {}):
            ok(prop in e["description"]["properties"], f"{who} {n}: {prop} exists")
    ok(all(x in e["description"]["properties"] for x in re.findall(r'"domain": "([^"]+)"', text)), f"{who}: its filters test real properties")
    if "jujutsu_fx" in e["components"]["minecraft:type_family"]["family"]:
        ok(not e["description"]["is_spawnable"] and named, f"{who}: an effect has no egg and ends by itself")
        continue
    ok(f"entity.{who}.name" in lang and not e["description"]["is_spawnable"], f"{who}: it has a name, and no flat egg")
    table = e["components"].get("minecraft:loot", {}).get("table")
    ok(not table or (BP / table) in docs, f"{who}: its loot table exists")

QUERIES = {"life_time", "delta_time", "modified_move_speed", "modified_distance_moved", "target_x_rotation", "target_y_rotation", "has_target",
           "is_delayed_attacking", "all_animations_finished", "property", "last_hit_by_player", "anim_time", "cooldown_time_remaining", "is_sneaking", "is_swimming", "is_riding", "is_sleeping", "is_gliding", "camera_rotation", "distance_from_camera"}


def molang(text, where, props=()):
    if not isinstance(text, str):
        return set()
    try:
        _, names, asks, _ = M.build(text)
    except Exception as e:
        ok(False, f"{where}: {text}: {e}")
        return set()
    ok({n for n, *_ in asks} <= QUERIES, f"{where}: known queries in {text}")
    ok(all(n in props and props[n].get("client_sync") for n in re.findall(r"property\('([^']+)'\)", text)), f"{where}: synced properties in {text}")
    return set(names)


def strings(v):
    if isinstance(v, str):
        yield v
    elif isinstance(v, dict):
        for x in v.values():
            yield from strings(x)
    elif isinstance(v, list):
        for x in v:
            yield from strings(x)


for name, a in animations.items():
    ok(a.get("bones"), f"{name}: an animation needs bones")
    last = a.get("animation_length", 1e9)
    for t in [t for ch in a["bones"].values() for c in ch.values() if isinstance(c, dict) for t in c] + list(a.get("sound_effects", {})):
        ok(0 <= float(t) <= last + 1e-6, f"{name}: key {t} is inside the clip")

played = set()
pictures = {}
for p, d in docs.items():
    if "entity" not in p.parts or "models" in p.parts:
        continue
    c = d["minecraft:client_entity"]["description"]
    who = c["identifier"]
    ok(who in servers, f"{who}: has a behaviour")
    props = servers[who]["description"].get("properties", {})
    scripts = c.get("scripts", {})
    ok(all(v in geometry for v in c["geometry"].values()), f"{who}: its geometry exists")
    ok(all((RP / f"{v}.png").exists() for v in c["textures"].values()), f"{who}: its textures exist")
    bones = {b["name"] for v in c["geometry"].values() for b in geometry[v]["bones"]}
    names = set()
    ready = [*scripts.get("initialize", []), *scripts.get("pre_animation", []), scripts.get("scale")]
    for text in ready:
        names |= molang(text, who, props)
    for rc in c["render_controllers"]:
        (rc, when), = rc.items() if isinstance(rc, dict) else ((rc, 1),)
        names |= molang(when, f"{who} {rc}", props)
        ok(rc in renders, f"{who}: {rc} exists")
        r = renders[rc]
        shapes = r["geometry"]
        if shapes.startswith("Array."):
            key, index = shapes[:-1].split("[", 1)
            names |= molang(index, rc, props)
            shapes = r["arrays"]["geometries"][key]
        gids = [c["geometry"].get(x.split(".", 1)[1]) for x in ([shapes] if isinstance(shapes, str) else shapes)]
        gid = gids[0]
        ok(all(gids), f"{rc}: its geometry is named")
        ok(all(v.split(".", 1)[1] in c["materials"] for m in r["materials"] for v in m.values()), f"{rc}: its materials are named")
        arrays = r.get("arrays", {}).get("textures", {})
        for t in r["textures"]:
            if t.startswith("Array."):
                key, index = t[:-1].split("[", 1)
                names |= molang(index, rc, props)
                shorts = arrays[key]
            else:
                shorts = [t]
            ok(len(gids) in (1, len(shorts)), f"{rc}: a texture for every shape")
            for i, short in enumerate(shorts):
                short = short.split(".", 1)[1]
                ok(short in c["textures"], f"{rc}: {short} is named")
                pictures.setdefault(gids[i % len(gids)], set()).add(c["textures"][short])
        for part in r.get("part_visibility", []):
            for b, when in part.items():
                ok(b == "*" or b in {x["name"] for x in geometry[gid]["bones"]}, f"{rc}: {b} exists")
                names |= molang(when, rc, props) if isinstance(when, str) else set()
    for short, full in c["animations"].items():
        ok(full in animations or full in controllers, f"{who}: {full} exists")
        played.add(full)
        if full in animations:
            ok(set(animations[full]["bones"]) <= bones, f"{full}: bones {set(animations[full]['bones']) - bones} exist")
            for b, ch in animations[full]["bones"].items():
                for text in strings(ch):
                    names |= molang(text, f"{full} {b}", props)
    for n in scripts.get("animate", []):
        (n, w), = n.items() if isinstance(n, dict) else ((n, 1),)
        ok(n in c["animations"], f"{who}: it plays animations it has")
        names |= molang(w, f"{who} {n}", props)
    ok(all(v in sounds for v in c.get("sound_effects", {}).values()), f"{who}: its sound effects exist")
    if "spawn_egg" in c:
        ok(c["spawn_egg"]["texture"] in atlas, f"{who}: its egg has an icon")
    for full in c["animations"].values():
        states = controllers.get(full, {}).get("states", {})
        ok(full not in controllers or controllers[full]["initial_state"] in states, f"{full}: starts in a real state")
        for s, st in states.items():
            for tr in st.get("transitions", []):
                for to, when in tr.items():
                    ok(to in states, f"{full} {s}: {to} exists")
                    names |= molang(when, f"{full} {s}", props)
            ok(all(n in c["animations"] for n in st.get("animations", [])), f"{full} {s}: its clips exist")
            ok(all(x["effect"] in c["sound_effects"] for x in st.get("sound_effects", [])), f"{full} {s}: its sounds exist")
        for cue in animations.get(full, {}).get("sound_effects", {}).values():
            ok(cue["effect"] in c["sound_effects"], f"{full}: {cue['effect']} is one of its sounds")
    given = {m for t in scripts.get("initialize", []) for m in re.findall(r"^v\.(\w+) =", t)}
    ok(names <= given, f"{who}: every variable starts with a value {names - given}")
items = {d["minecraft:item"]["description"]["identifier"]: d for p, d in docs.items() if "items" in p.parts}
code = {p.name: p.read_text() for p in (BP / "scripts").glob("*.js")}
skills = {n for n, d in items.items() if "jujutsu:skill" in d["minecraft:item"]["components"].get("minecraft:tags", {}).get("tags", [])}
ok(len(skills) == 7 and all(items[n]["minecraft:item"]["description"]["menu_category"]["category"] == "none" for n in skills), "skills aren't in the creative menu")
ok(set(items) - {"jujutsu:record"} - skills == {k["item"] for k in GD.KINDS.values()}, "every item that can be dropped has a 3D drop")
ok(items["jujutsu:record"]["minecraft:item"]["description"]["menu_category"]["category"] == "none", "no loose copies of the Record in the creative menu")
ok(re.findall(r'id: "([^"]+)"', code["drop_data.js"]) == [k["item"] for k in GD.KINDS.values()], "the script knows the drops in the same order")
held = {d["minecraft:attachable"]["description"]["identifier"] for p, d in docs.items() if "attachables" in p.parts}
ok(held == set(items), "every item is 3D in the hand")
for p, d in docs.items():
    for pool in d.get("pools", []) if "loot_tables" in p.parts else []:
        ok(all(x["name"] in items for x in pool["entries"]), f"{p.name}: he leaves what exists")
for who, d in items.items():
    parts = d["minecraft:item"]["components"]
    ok(d["format_version"] == "1.26.70" and parts["minecraft:icon"]["textures"]["default"] in atlas, f"{who}: it has an icon")
    cd = parts.get("minecraft:cooldown")
    ok(not cd or cd["category"].startswith("jujutsu_") and cd["duration"] <= 1, f"{who}: a slip doesn't lock it for long")
    ok((parts["minecraft:display_name"]["value"] in lang or who in skills and parts["minecraft:display_name"]["value"].startswith("\u00a7b")) and parts["minecraft:max_stack_size"] == 1, f"{who}: it has a name")
for p, d in docs.items():
    if "attachables" not in p.parts:
        continue
    c = d["minecraft:attachable"]["description"]
    who = c["identifier"]
    ok(who in items, f"{who}: it is held by an item")
    gid = c["geometry"]["default"]
    ok(gid in geometry and all((RP / f"{v}.png").exists() for v in c["textures"].values()), f"{who}: its model and texture exist")
    pictures.setdefault(gid, set()).update(c["textures"].values())
    ok(all(r in renders for r in c["render_controllers"]), f"{who}: its render controller exists")
    bones = {b["name"] for b in geometry[gid]["bones"]}
    ok({n if isinstance(n, str) else next(iter(n)) for n in c.get("scripts", {}).get("animate", [])} == set(c.get("animations", {})), f"{who}: it plays every animation it has")
    for full in c.get("animations", {}).values():
        ok(full in animations and set(animations[full]["bones"]) <= bones, f"{who}: {full} moves bones it has")
        played.add(full)
        for text in strings(animations.get(full, {}).get("bones", {})):
            ok(not molang(text, full), f"{full}: it needs no variables")
def shaped(v):
    if isinstance(v, dict):
        return all(shaped(x) for x in (v.values() if not {"pre", "post"} & set(v) else [v[k] for k in ("pre", "post") if k in v]))
    return isinstance(v, (int, float, str)) or isinstance(v, list) and len(v) == 3 and all(isinstance(x, (int, float, str)) for x in v)


for full, a in animations.items():
    for b, ch in a["bones"].items():
        for k, v in ch.items():
            ok(k in ("rotation", "position", "scale", "relative_to") and (k == "relative_to" or shaped(v)), f"{full} {b}: {k} is one value or three")
for p, d in docs.items():
    if "minecraft:entity" in d:
        e = d["minecraft:entity"]
        for cs in (e["components"], *e.get("component_groups", {}).values()):
            t = cs.get("minecraft:timer")
            ok(t is None or isinstance(t.get("time"), dict) and set(t["time"]) == {"min", "max"} and 0 < t["time"]["min"] <= t["time"]["max"], f"{p.name}: a timer's time is a min and a max")
for ident, g in geometry.items():
    for b in g["bones"]:
        for c in b.get("cubes", []):
            for i, (one, two) in enumerate((("west", "east"), ("up", "down"), ("north", "south"))):
                if not c["size"][i] and isinstance(c["uv"], dict) and one in c["uv"] and two in c["uv"]:
                    u, v = c["uv"][one], c["uv"][two]
                    box = lambda q: [sorted((q["uv"][k], q["uv"][k] + q["uv_size"][k])) for k in (0, 1)]
                    ok(box(u) == box(v), f"{ident} {b['name']}: a flat plate shows one picture on both sides")

posed = {n: a for n, a in animations.items() if ".player." in n}
said = {w for text in code.values() for w in re.findall(r'"([\w.]+)"', text)}
for name in said:
    ok(not name.startswith("animation.") or name.endswith(".") or name in animations, f"{name}: the pose a script plays exists")
for full, a in posed.items():
    ok(full in said or full.replace("animation.jujutsu.player.", "").removesuffix(".fp") in said, f"{full}: the script plays it")
    ok(set(a["bones"]) <= {"root", "waist", "body", "head", "rightArm", "leftArm", "rightLeg", "leftLeg"}, f"{full}: it moves the player's bones")
    for text in strings(a):
        if text != "hold_on_last_frame":
            ok(not molang(text.replace("-this", "0").replace("v.is_first_person", "0"), full), f"{full}: it needs no variables")
played |= set(posed)
ok(set(animations) <= played, f"every animation is used {set(animations) - played}")
ok({v for d in docs.values() if isinstance(d, dict) for v in d.get("minecraft:client_entity", {}).get("description", {}).get("textures", {}).values()} | {f"textures/entity/jujutsu/{n}" for n in ("record", "empty", *GD.KINDS)} == {t for s in pictures.values() for t in s}, "every texture is drawn")

for p in sorted((RP / "particles").glob("*.json")):
    e = docs[p]["particle_effect"]
    who = e["description"]["identifier"]
    ok(who == f"jujutsu:{p.name.split('.')[0]}", f"{p.name}: named after its file")
    ok((RP / f"{e['description']['basic_render_parameters']['texture']}.png").exists(), f"{who}: its texture exists")
    for text in strings(e["components"]):
        if text not in ("inwards", "outwards", "custom", "x", "y", "z") and "_" not in text.split("(")[0].split(" ")[0].split(".")[0]:
            try:
                M.build(text)
            except Exception as x:
                ok(False, f"{who}: {text}: {x}")
for p in sorted((RP / "fogs").glob("*.json")):
    air = docs[p]["minecraft:fog_settings"]["distance"]["air"]
    ok(docs[p]["minecraft:fog_settings"]["description"]["identifier"] == f"jujutsu:fog_{p.stem}" and air["fog_end"] > 30, f"{p.name}: named after its file, and he stays visible")
heard = {m for t in code.values() for m in re.findall(r"(?:c\.sound\(|sound\([\w.]+, )\"(\w+)\"", t)}
ok(heard and all(f"jujutsu.fx.{n}" in sounds for n in heard), f"the scripts' sounds exist {[n for n in heard if f'jujutsu.fx.{n}' not in sounds]}")
ok(all(n.split(".")[-1] in heard for n in sounds if ".fx." in n), f"every effect sound is heard {[n for n in sounds if '.fx.' in n and n.split('.')[-1] not in heard]}")
guide = (ROOT / "README.md").read_text()
for title, near, far, cd, weight in re.findall(r'title: "([^"]+)", tint: "[^"]+", near: (\d+), far: (\d+), cd: (\d+), weight: (\d+)', code["mahoraga_skills.js"]):
    row = next((r for r in guide.splitlines() if r.startswith(f"| **{title}**")), "")
    ok(weight == "0" or (f"| {near}–{far} blocks |" in row and f"| {int(cd) // 20} s |" in row), f"{title}: the README has its reach and recharge")
arts = json.loads(re.search(r"SKILLS = (\{.*?\});\n", (BP / "scripts" / "limitless_data.js").read_text()).group(1))
for n, a in arts.items():
    row = next((r for r in guide.splitlines() if r.startswith(f"| **{a['title']}**")), "")
    cells = [c.strip() for c in row.split("|")]
    ok(len(cells) == 8 and cells[5].split(",")[0] == str(a["cost"]) and cells[6] == f"{a['cool'] // 20} s" and a["cool"] % 20 == 0, f"{n}: the README has its price and recharge")
ok(f"TrueJujutsu_v{'_'.join(map(str, man['bp']['header']['version']))}.mcaddon" in guide, "the README names this version's file")
for n, t in code.items():
    ok(not re.search(r"(^|\s)//|/\*", t), f"{n}: no comments")

for n, s in sounds.items():
    own = [x["name"] for x in s["sounds"] if isinstance(x, dict) and x["name"].startswith("sounds/jujutsu/")]
    for x in own:
        f = RP / f"{x}.ogg"
        ok(f.exists() and f.read_bytes()[:4] == b"OggS" and f.stat().st_size < 2e6, f"{n}: its music is there")
import film_plan
ok((BP / "scripts" / "film_data.js").read_text() == "".join(f"export const {k} = {json.dumps(v, separators=(',', ':'))};\n" for k, v in film_plan.data().items()), "the film follows its plan")
ok(film_plan.SHOTS == sorted(film_plan.SHOTS, key=lambda s: s[0]) and len({film_plan.ticks(s[0]) for s in film_plan.SHOTS}) == len(film_plan.SHOTS), "one shot at a time")
for who, e in docs[RP / "sounds.json"]["entity_sounds"]["entities"].items():
    ok(who in servers and all(v in sounds for v in e["events"].values()), f"{who}: its sound events exist")
for n, icon in atlas.items():
    ok(all((RP / f"{t}.png").exists() for t in icon["textures"]), f"{n}: its picture exists")

for gid, g in geometry.items():
    w, h = g["description"]["texture_width"], g["description"]["texture_height"]
    ok(gid in pictures, f"{gid}: something draws it")
    for t in pictures.get(gid, ()):
        ok(Image.open(RP / f"{t}.png").size == (w, h), f"{gid}: {t} is {w}×{h}")
    names = [b["name"] for b in g["bones"]]
    ok(len(names) == len(set(names)), f"{gid}: bone names are unique")
    for i, b in enumerate(g["bones"]):
        ok("parent" not in b or b["parent"] in names[:i], f"{gid} {b['name']}: its parent comes first")
        for c in b.get("cubes", []):
            ok(c["uv"] and all(0 <= f["uv"][k] and f["uv"][k] + f["uv_size"][k] <= (w, h)[k] for f in c["uv"].values() for k in (0, 1)), f"{gid} {b['name']}: its faces are on the texture")
rig = {b["name"]: b for b in geometry["geometry.jujutsu.mahoraga"]["bones"]}
ok({"root", "waist", "body", "head", "rightArm", "leftArm", "rightLeg", "leftLeg"} <= set(rig), "he has the player's bone names")
for layer in ("saber", "boulder"):
    for b in geometry[f"geometry.jujutsu.mahoraga_{layer}"]["bones"]:
        ok(b["name"] not in rig or all(b.get(k) == rig[b["name"]].get(k) for k in ("pivot", "rotation", "parent")), f"{layer}: {b['name']} follows his")

lib = {n.split(".")[-1]: a for n, a in animations.items() if ".mahoraga." in n}
bones, _ = V.load(RP / "models/entity/mahoraga.geo.json", RP / "textures/entity/jujutsu/mahoraga.png")
BY = {b["name"]: b for b in bones}
ALWAYS = [(lib[n], 0.0, 1.0) for n in ("stance", "breathe", "walk", "look", "wheel", "tail", "wings", "sash")]


def reach(xf, bone):
    pts = [q @ xf[bone][:3, :3].T + xf[bone][:3, 3] for b in bones if b["name"] == bone for c in b["cubes"] for _, q, _, _ in V.corners(c)]
    return min(p[:, 1].min() for p in pts), max(p[:, 1].max() for p in pts)


for clip in ("slash_a", "slash_b", "smash", "roar"):
    last = lib[clip]["animation_length"]
    for i in range(int(last * 10) + 1):
        xf = V.bones_at(bones, V.pose([*ALWAYS, (lib[clip], i / 10, 1.0)], V.Env({"_q_life_time": 1.3})))
        low = min(reach(xf, "rFoot")[0], reach(xf, "lFoot")[0])
        ok(-1.2 < low < 1.2, f"{clip} {i / 10}: his feet stay on the ground ({low:.2f})")
        ok(reach(xf, "wheelSpin")[0] > reach(xf, "head")[1] - 6, f"{clip} {i / 10}: the wheel stays above his head")
        ok(reach(xf, "blade")[0] > -3.0, f"{clip} {i / 10}: the blade stays out of the ground ({reach(xf, 'blade')[0]:.2f})")

still = [(lib[n], 0.0, 1.0) for n in ("stance", "breathe", "wheel", "tail", "wings", "sash")]
sweep = {b["name"]: b for b in geometry["geometry.jujutsu.mahoraga_sweep"]["bones"]}["sweep"]
data = dict(re.findall(r"export const (\w+) = (.*);", code["mahoraga_data.js"]))
tips = json.loads(data["TIPS"])
ok(json.loads(data["CASTS"]) == list(MS.CASTS) and json.loads(data["LONG"]) == {n: round(lib[n]["animation_length"] * 20) for n in MS.CASTS}, "the script's timings are the clips'")
for clip in MS.CASTS:
    last = lib[clip]["animation_length"]
    for i in range(int(last * 10) + 1):
        t = i / 10
        xf = V.bones_at(bones, V.pose([*still, (lib[clip], t, 1.0)], V.Env({"_q_life_time": 1.3})))
        low = min(reach(xf, "rFoot")[0], reach(xf, "lFoot")[0])
        flying = clip == "descent" and 0.4 < t < 1.86
        ok(flying or -1.2 < low < 1.2, f"{clip} {t}: his feet stay on the ground ({low:.2f})")
        ok(reach(xf, "wheelSpin")[0] > reach(xf, "head")[1] - 6, f"{clip} {t}: the wheel stays above his head")
        buried = clip == "descent" and 1.86 <= t < 2.6
        ok(flying or reach(xf, "blade")[0] > (-16.0 if buried else -5.0), f"{clip} {t}: the blade stays out of the ground ({reach(xf, 'blade')[0]:.2f})")
for clip, (start, stop, _, _) in MS.SWEEPS.items():
    for i in range(1, int((stop - start) * 20)):
        t = start + i / 20
        xf = V.bones_at([*bones, sweep], V.pose([*still, (lib[clip], t, 1.0)], V.Env({"_q_life_time": 1.3})))
        long = lib[clip]["bones"]["saber"]["scale"]
        keys = sorted((float(k), v[1]) for k, v in long.items())
        size = next((a[1] + (b[1] - a[1]) * (t - a[0]) / (b[0] - a[0]) for a, b in zip(keys, keys[1:]) if a[0] <= t <= b[0]), 0)
        px, py, pz = BY["blade"]["pivot"]
        tip = xf["blade"][:3, :3] @ (px, py - 4 - MS.BLADE * size, pz) + xf["blade"][:3, 3]
        sx, sy, sz = MS.SWEEP_AT
        edge = xf["sweep"][:3, :3] @ (sx, sy, sz + MS.SWEEP_R * MS.SWEEP_RIM) + xf["sweep"][:3, 3]
        gap = float(((tip - edge) ** 2).sum() ** 0.5) / 16
        ok(gap < 1.6, f"{clip} {t:.2f}: the arc's edge follows the blade ({gap:.2f} blocks off)")

for p in [*ROOT.rglob("*.py"), *ROOT.rglob("*.sh")]:
    for i, line in enumerate(p.read_text().splitlines()):
        ok(not re.match(r"\s*#(?!!)", line) and not re.match(r'\s*("""|\'\'\')', line), f"{p.name}:{i + 1}: no comments")

print(f"data: {count} checks, {len(failed)} failed")
for f in failed[:30]:
    print("  ✗", f)
sys.exit(1 if failed else 0)
