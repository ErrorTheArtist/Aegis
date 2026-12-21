#!/usr/bin/env python3
import argparse
import sys
from pathlib import Path

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent.parent / "shinobi-addon" / "tools"))
import cine_preview as CP  # noqa: E402
import gen_seiryu as GS  # noqa: E402

RP = HERE.parent / "resource_pack"


def place(off=(0, 0, 0), k=1.0):
    def f(q, scale):
        return (q[0] / 16 * scale * k + off[0], q[1] / 16 * scale * k + off[1], q[2] / 16 * scale * k + off[2])
    return f


def dragon_frame(cam, ph, bend=0.0, pitch=0.0, jaw=0.0, w=480, h=300):
    m = CP.load_geo(RP / "models/entity/seiryu.geo.json", RP / "textures/entity/truepiece/seiryu.png")
    rots = GS.eval_rotations(ph, bend, pitch, jaw)
    anim = {"bones": {b: {"rotation": r} for b, r in rots.items()}}
    quads = CP.model_quads(m, anim, 0, place((0, 3, 0)))
    c = CP.Camera(cam[0], cam[1], w, h, 60)
    return CP.render(c, [quads], sky=((120, 170, 220), (200, 225, 245)), ground=(70, 110, 70))


def sheet(frames, cols, label_h=16):
    w, h = frames[0][0].size
    rows = (len(frames) + cols - 1) // cols
    out = Image.new("RGB", (w * cols, (h + label_h) * rows), (20, 20, 24))
    d = ImageDraw.Draw(out)
    for i, (img, text) in enumerate(frames):
        x, y = (i % cols) * w, (i // cols) * (h + label_h)
        out.paste(img, (x, y + label_h))
        d.text((x + 4, y + 2), text, fill=(230, 230, 230))
    return out


def dragon_sheet(path):
    views = [
        ("side", ((24, 6, 9), (0, 3, 9))),
        ("front 3/4", ((-11, 7, -15), (0, 4, 3))),
        ("rider camera", ((0, 7.6, 10.5), (0, 4.8, -6))),
        ("top", ((0.5, 30, 10), (0, 3, 10))),
        ("head close", ((-6.5, 5.8, -6.5), (0, 4.6, 0.3))),
        ("behind", ((5, 10, 32), (0, 3, 6))),
    ]
    frames = []
    for name, cam in views:
        frames.append((dragon_frame(cam, 30), name))
    frames.append((dragon_frame(views[0][1], 200, bend=8, pitch=-18, jaw=34), "side: turning, climbing, breath"))
    frames.append((dragon_frame(views[3][1], 120, bend=-9), "top: turning"))
    frames.append((dragon_frame(views[4][1], 30, jaw=34), "head: breath"))
    sheet(frames, 3).save(path)


def hybrid_sheet(path, skin):
    body = CP.humanoid(skin)
    horns = CP.load_geo(RP / "models/entity/hybrid_horns.geo.json", RP / "textures/models/armor/truepiece/seiryu_hybrid.png")
    scales = CP.load_geo(RP / "models/entity/hybrid_scales.geo.json", RP / "textures/models/armor/truepiece/seiryu_hybrid.png")
    frames = []
    for name, cam in (("front", ((0.6, 1.4, -3.6), (0, 1.1, 0))), ("back", ((0.8, 1.6, 3.8), (0, 0.9, 0))),
                      ("side", ((3.8, 1.3, 0.4), (0, 1.0, 0.3))), ("3/4 back", ((-2.6, 2.2, 2.8), (0, 0.9, 0.2)))):
        layers = [CP.model_quads(body, None, 0, place()),
                  CP.model_quads(horns, None, 0, place()),
                  CP.model_quads(scales, None, 0, place())]
        c = CP.Camera(cam[0], cam[1], 320, 300, 55)
        frames.append((CP.render(c, [sum(layers, [])], sky=((120, 170, 220), (200, 225, 245)), ground=(70, 110, 70)), name))
    sheet(frames, 4).save(path)


def fx_sheet(path):
    t = CP.load_geo(RP / "models/entity/tatsumaki.geo.json", RP / "textures/entity/truepiece/tatsumaki.png")
    k = CP.load_geo(RP / "models/entity/kaifu.geo.json", RP / "textures/entity/truepiece/kaifu.png")
    frames = []
    for name, model, cam, sc in (("tatsumaki", t, ((9, 5, -9), (0, 3.5, 0)), 1.0),
                                 ("kaifu top", k, ((0.1, 4, 0.2), (0, 0.5, 0)), 1.0),
                                 ("kaifu front", k, ((1.2, 1.2, -3.2), (0, 0.5, 0)), 1.0)):
        quads = CP.model_quads(model, None, 0, place(k=sc))
        quads = [(p, c, f, max(a, 200)) for p, c, f, a in quads]
        c = CP.Camera(cam[0], cam[1], 320, 300, 60)
        frames.append((CP.render(c, [quads], sky=((60, 80, 110), (120, 140, 170)), ground=(70, 110, 70)), name))
    sheet(frames, 3).save(path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=["dragon", "hybrid", "fx"])
    ap.add_argument("-o", "--out", required=True)
    ap.add_argument("--skin", default=str(HERE.parent.parent / "shinobi-addon/resource_pack/textures/entity/aegis/npc/kakashi.png"))
    a = ap.parse_args()
    if a.what == "dragon":
        dragon_sheet(a.out)
    elif a.what == "hybrid":
        hybrid_sheet(a.out, a.skin)
    else:
        fx_sheet(a.out)
    print("wrote", a.out)


if __name__ == "__main__":
    main()
