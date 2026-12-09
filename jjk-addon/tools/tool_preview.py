#!/usr/bin/env python3
"""Preview the cursed tools in the hand (gen_tools.py --preview out.png, or python3 tools/tool_preview.py out.png):
for each tool, the carrying pose at rest from three sides, the plain grip, and the strike frame of its first combo hit.

How the game puts an attachable in the hand: its bone's pivot (0, 24, 0) sits on the player's item locator
(rightItem, pivot (-6, 15, 1), a child of the right arm), its grip pose turns it about that pivot (a position's x is
mirrored, as everywhere in the game), then the locator's own pose and the arm's carry it. The vanilla "holding"
animation raises the arm 18 degrees whenever something is in the hand; it's added here too.
"""
import json
import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT.parent / "shinobi-addon" / "tools"))
sys.path.insert(0, str(HERE))
import anim_preview as AP  # noqa: E402
import cine_preview as CP  # noqa: E402
import gen_sorcerers as GS  # noqa: E402
import gen_tools as GT  # noqa: E402

RP = ROOT / "resource_pack"
ITEM_PIVOT = (-6.0, 15.0, 1.0)
HOLDING = -18.0   # vanilla: the arm comes up this much while it holds something
# (animation, wind-up time, strike time) shown for each tool: a combo strike and its art
STRIKES = {"playful_cloud": [("staff_3", 0.16, 0.26), ("tool_slam", 0.2, 0.52)],
           "dragon_bone": [("blade_1", 0.08, 0.16), ("blade_3", 0.12, 0.22)],
           "inverted_spear_of_heaven": [("spear_1", 0.1, 0.17), ("tool_lunge", 0.12, 0.22)],
           "split_soul_katana": [("blade_2", 0.08, 0.16), ("tool_iai", 0.18, 0.4)],
           "chain_of_a_thousand_miles": [("chain_1", 0.12, 0.2), ("tool_lash", 0.14, 0.22)],
           "slaughter_demon": [("dagger_1", 0.06, 0.12), ("tool_backstab", 0.1, 0.22)]}


def molang(v, t):
    if isinstance(v, (int, float)):
        return float(v)
    s = str(v).replace("q.anim_time", str(t)).replace("q.life_time", str(t)).replace("math.", "")
    return float(eval(s, {"__builtins__": {}}, {"sin": lambda d: math.sin(math.radians(d)), "cos": lambda d: math.cos(math.radians(d)),
                                                "clamp": lambda x, a, b: max(a, min(b, x))}))


def numeric(anim, t):
    """The animation's pose at time t as constant channels (keyframes sampled, Molang evaluated)."""
    out = {}
    for bone, chans in (anim or {}).get("bones", {}).items():
        nb = {}
        for ch in ("rotation", "position"):
            val = chans.get(ch)
            if val is None:
                continue
            if isinstance(val, dict):
                nb[ch] = list(AP.sample({k: ([molang(c, t) for c in v] if isinstance(v, list) else
                                             {kk: [molang(c, t) for c in vv] for kk, vv in v.items()}) for k, v in val.items()}, t))
            else:
                nb[ch] = [molang(c, t) for c in val]
        out[bone] = nb
    return out


def merged(*poses):
    out = {}
    for pose in poses:
        for bone, chans in pose.items():
            for ch, v in chans.items():
                cur = out.setdefault(bone, {}).get(ch, [0.0, 0.0, 0.0])
                out[bone][ch] = [a + b for a, b in zip(cur, v)]
    return {"bones": out}


def tool_quads(tid, hold, xf, place):
    model = CP.load_geo(RP / "models" / "entity" / f"tool_{tid}.geo.json", RP / "textures" / "models" / "jjk" / "tools" / f"{tid}.png")
    rot, pos = hold["rotation"], hold["position"]
    M = AP.rot_matrix(*rot)
    loc = xf["rightItem"]

    def f(q):
        r = AP.apply(M, (q[0], q[1] - 24, q[2]))
        return loc((r[0] - pos[0] + ITEM_PIVOT[0], r[1] + pos[1] + ITEM_PIVOT[1], r[2] + pos[2] + ITEM_PIVOT[2]))
    out = []
    tw, th = model.tex.size
    for b in model.bones:
        for c in b.get("cubes", []):
            for face, at, (u, v, uw, vh) in CP.cube_faces(c):
                nu, nv = max(1, int(round(abs(uw)))), max(1, int(round(abs(vh))))
                for i in range(nu):
                    for j in range(nv):
                        tx, ty = int(u + (i + 0.5) * uw / nu), int(v + (j + 0.5) * vh / nv)
                        if not (0 <= tx < tw and 0 <= ty < th):
                            continue
                        r, g, bl, a = model.px[tx, ty]
                        if a < 40:
                            continue
                        pts = [place(f(at(a_, b_)), 1.0) for a_, b_ in
                               ((i / nu, j / nv), ((i + 1) / nu, j / nv), ((i + 1) / nu, (j + 1) / nv), (i / nu, (j + 1) / nv))]
                        out.append((pts, (r, g, bl), face, 255))
    return out


def scene(tid, pose, body, skin, gear, scale=0.9375):
    place = lambda q, s_: (q[0] * CP.PX * scale, q[1] * CP.PX * scale, q[2] * CP.PX * scale)
    holding = {"rightArm": {"rotation": [HOLDING, 0.0, 0.0]}}
    anim = merged(holding, pose)
    m = CP.Model(body, skin)
    xf = CP.bone_xforms(m, anim, 0)
    quads = CP.model_quads(m, anim, 0, place)
    if gear is not None:
        quads += CP.model_quads(CP.Model(gear.json()["minecraft:geometry"][0]["bones"], gear.tex), anim, 0, place)
    hold = GT.hold_of(tid)
    return quads + tool_quads(tid, {"rotation": [molang(c, 0) for c in hold["rotation"]],
                                    "position": [molang(c, 0) for c in hold["position"]]}, xf, place)


def main(out, cw=210, ch=230, only=None):
    body = GS.body_geometry()["minecraft:geometry"][0]["bones"]
    skin, gear = GS.ROSTER["toji"][3]()
    anims = json.loads((RP / "animations" / "tools.animation.json").read_text())["animations"]
    player = json.loads((RP / "animations" / "player.animation.json").read_text())["animations"]
    front, side, back = ((2.6, 1.6, 1.5), 1.2), ((0.0, 3.2, 1.4), 1.2), ((-2.5, 1.7, 1.7), 1.25)
    tools = [t for t in GT.TOOLS if not only or t in only]
    cols = 7
    img = Image.new("RGB", (cw * cols, ch * len(tools)), (24, 22, 28))
    d = ImageDraw.Draw(img)
    for k, tid in enumerate(tools):
        carry = scene(tid, numeric(anims[f"animation.jjk.carry.{tid}"], 0.0), body, skin, gear)
        shots = [("carry, front", carry, front), ("carry, right side", carry, side), ("carry, back", carry, back),
                 ("grip, right side", scene(tid, {}, body, skin, gear), side)]
        for name, t0, t1 in STRIKES[tid]:
            for label, t in (("wind-up", t0), ("strike", t1)):
                if len(shots) < cols:
                    shots.append((f"{name} {label}", scene(tid, numeric(player[f"animation.jjk.{name}"], t), body, skin, gear),
                                  ((2.3, 2.2, 1.6), 1.1)))
        for vi, (label, quads, ((f, r, h), lh)) in enumerate(shots):
            cam = CP.Camera(CP.scene_pt(f, r, h), CP.scene_pt(0, 0, lh), cw, ch, fov=52)
            img.paste(CP.render(cam, [quads], sky=((44, 42, 54), (82, 78, 94))), (vi * cw, k * ch))
            d.text((vi * cw + 5, k * ch + 4), f"{GT.TOOLS[tid]['name']}", fill=(255, 255, 255))
            d.text((vi * cw + 5, k * ch + 16), label, fill=(255, 230, 160))
    img.save(out)
    print(f"wrote {out}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "tools_preview.png", only=sys.argv[2].split(",") if len(sys.argv) > 2 else None)
