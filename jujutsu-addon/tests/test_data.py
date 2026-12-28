import json
import re
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import view as V

BP, RP = ROOT / "behavior_pack", ROOT / "resource_pack"
UUIDS = {"bp": ["9d529644-98b4-4d3e-bd2f-3f14c797db74", "3340f41b-b430-4294-9593-7d9d8f524b9e"],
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
    ok(all(x["version"] == m["header"]["version"] for x in [*m["modules"], *m["dependencies"]]), f"{k}: modules and dependencies follow the version")
    ok("errorlegend_" in m["header"]["description"], f"{k}: the credit stays")
    ok(m["header"]["min_engine_version"] == [1, 26, 70], f"{k}: targets 1.26.70")
ok(man["bp"]["dependencies"][0]["uuid"] == UUIDS["rp"][0] and man["rp"]["dependencies"][0]["uuid"] == UUIDS["bp"][0], "the packs depend on each other")

PROPS = {}
servers = {}
for p, d in docs.items():
    if "entities" not in p.parts:
        continue
    e = d["minecraft:entity"]
    who = e["description"]["identifier"]
    servers[who] = e
    PROPS.update(e["description"].get("properties", {}))
    ok(d["format_version"] == "1.26.70", f"{who}: format 1.26.70")
    groups, events = e.get("component_groups", {}), e.get("events", {})
    text = json.dumps(e)
    for word in ("minecraft:pushable\"", "simulate_waves"):
        ok(word not in text, f"{who}: {word} is gone from the format")
    named = re.findall(r'"event": "([^"]+)"', text)
    ok(named and all(n in events for n in named), f"{who}: every event it calls exists")
    for n, ev in events.items():
        for part in ("add", "remove"):
            ok(all(g in groups for g in ev.get(part, {}).get("component_groups", [])), f"{who} {n}: its groups exist")
        for prop in ev.get("set_property", {}):
            ok(prop in e["description"]["properties"], f"{who} {n}: {prop} exists")
    ok(all(x in e["description"]["properties"] for x in re.findall(r'"domain": "([^"]+)"', text)), f"{who}: its filters test real properties")
    ok(f"entity.{who}.name" in lang and f"item.spawn_egg.entity.{who}.name" in lang, f"{who}: named, and so is its egg")

KNOWN = {"sin", "cos", "abs", "min", "max", "clamp", "lerp", "mod", "pow", "min_angle", "floor"}
QUERIES = {"life_time", "delta_time", "modified_move_speed", "modified_distance_moved", "target_x_rotation", "target_y_rotation", "has_target",
           "is_delayed_attacking", "all_animations_finished", "property", "last_hit_by_player"}


def molang(text, where):
    ok(text.count("(") == text.count(")"), f"{where}: brackets match in {text}")
    ok(set(re.findall(r"\bmath\.(\w+)", text)) <= KNOWN, f"{where}: known functions in {text}")
    ok(set(re.findall(r"\bq(?:uery)?\.(\w+)", text)) <= QUERIES, f"{where}: known queries in {text}")
    ok(all(n in PROPS and PROPS[n].get("client_sync") for n in re.findall(r"property\('([^']+)'\)", text)), f"{where}: synced properties in {text}")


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
    owner = f"geometry.jujutsu.{name.split('.')[2]}"
    bones = {b["name"] for b in geometry[owner]["bones"]}
    ok(set(a["bones"]) <= bones, f"{name}: bones {set(a['bones']) - bones} exist")
    for b, ch in a["bones"].items():
        for text in strings(ch):
            molang(text, f"{name} {b}")
    last = a.get("animation_length", 1e9)
    for t in [t for ch in a["bones"].values() for c in ch.values() if isinstance(c, dict) for t in c] + list(a.get("sound_effects", {})):
        ok(0 <= float(t) <= last + 1e-6, f"{name}: key {t} is inside the clip")

for p, d in docs.items():
    if "entity" not in p.parts or "models" in p.parts:
        continue
    c = d["minecraft:client_entity"]["description"]
    who = c["identifier"]
    ok(who in servers, f"{who}: has a behaviour")
    ok(all(v in geometry for v in c["geometry"].values()), f"{who}: its geometry exists")
    ok(all((RP / f"{v}.png").exists() for v in c["textures"].values()), f"{who}: its textures exist")
    ok(all(v in renders for v in c["render_controllers"]), f"{who}: its render controllers exist")
    for short, full in c["animations"].items():
        ok(full in animations or full in controllers, f"{who}: {full} exists")
    ok(all(n in c["animations"] for n in c["scripts"]["animate"]), f"{who}: it plays animations it has")
    ok(all(v in sounds for v in c["sound_effects"].values()), f"{who}: its sound effects exist")
    ok(c["spawn_egg"]["texture"] in atlas, f"{who}: its egg has an icon")
    for text in [*c["scripts"]["initialize"], *c["scripts"]["pre_animation"]]:
        molang(text, who)
    given = {m for t in c["scripts"]["initialize"] for m in re.findall(r"^v\.(\w+) =", t)}
    everything = json.dumps([animations[f] for f in c["animations"].values() if f in animations] + [controllers[f] for f in c["animations"].values() if f in controllers] + c["scripts"]["pre_animation"])
    ok(set(re.findall(r"\bv\.(\w+)", everything)) <= given, f"{who}: every variable starts with a value {set(re.findall(r'v[.](\w+)', everything)) - given}")
    for full in c["animations"].values():
        states = controllers.get(full, {}).get("states", {})
        ok(full not in controllers or controllers[full]["initial_state"] in states, f"{full}: starts in a real state")
        for s, st in states.items():
            for tr in st.get("transitions", []):
                for to, when in tr.items():
                    ok(to in states, f"{full} {s}: {to} exists")
                    molang(when, f"{full} {s}")
            ok(all(n in c["animations"] for n in st.get("animations", [])), f"{full} {s}: its clips exist")
            ok(all(x["effect"] in c["sound_effects"] for x in st.get("sound_effects", [])), f"{full} {s}: its sounds exist")
    for f in c["animations"].values():
        for cue in animations.get(f, {}).get("sound_effects", {}).values():
            ok(cue["effect"] in c["sound_effects"], f"{f}: {cue['effect']} is one of its sounds")

for who, e in docs[RP / "sounds.json"]["entity_sounds"]["entities"].items():
    ok(who in servers and all(v in sounds for v in e["events"].values()), f"{who}: its sound events exist")
for n, icon in atlas.items():
    ok(all((RP / f"{t}.png").exists() for t in icon["textures"]), f"{n}: its picture exists")

for gid, g in geometry.items():
    w, h = g["description"]["texture_width"], g["description"]["texture_height"]
    img = Image.open(RP / "textures" / "entity" / "jujutsu" / f"{gid.split('.')[-1]}.png")
    ok(img.size == (w, h), f"{gid}: the texture is {w}×{h}")
    names = [b["name"] for b in g["bones"]]
    ok(len(names) == len(set(names)), f"{gid}: bone names are unique")
    for i, b in enumerate(g["bones"]):
        ok("parent" not in b or b["parent"] in names[:i], f"{gid} {b['name']}: its parent comes first")
        for c in b.get("cubes", []):
            ok(c["uv"] and all(0 <= f["uv"][k] and f["uv"][k] + f["uv_size"][k] <= (w, h)[k] for f in c["uv"].values() for k in (0, 1)), f"{gid} {b['name']}: its faces are on the texture")
    ok({"root", "waist", "body", "head", "rightArm", "leftArm", "rightLeg", "leftLeg"} <= set(names), f"{gid}: has the player's bone names")

lib = {n.split(".")[-1]: a for n, a in animations.items() if ".mahoraga." in n}
bones, _ = V.load(RP / "models/entity/mahoraga.geo.json", RP / "textures/entity/jujutsu/mahoraga.png")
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

for p in [*ROOT.rglob("*.py"), *ROOT.rglob("*.sh")]:
    for i, line in enumerate(p.read_text().splitlines()):
        ok(not re.match(r"\s*#(?!!)", line) and not re.match(r'\s*("""|\'\'\')', line), f"{p.name}:{i + 1}: no comments")

print(f"data: {count} checks, {len(failed)} failed")
for f in failed[:30]:
    print("  ✗", f)
sys.exit(1 if failed else 0)
