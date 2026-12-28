import argparse
import shutil
from pathlib import Path

from fontTools import subset
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen

import record_plan as R

HERE = Path(__file__).parent / "fonts"
PURPLE, CROWN, FOOT = 0x8308, 0x82EB, 0x6B64


def strokes(font, code):
    pen = DecomposingRecordingPen(font.getGlyphSet())
    font.getGlyphSet()[font.getBestCmap()[code]].draw(pen)
    out = []
    for op, points in pen.value:
        if op == "moveTo":
            out.append([])
        out[-1].append((op, points))
    return out


def reach(parts, pick):
    return pick(p[1] for part in parts for _, points in part for p in points if p)


def purple(font):
    whole = strokes(font, CROWN)
    top, low = reach(whole, max), reach(whole, min)
    crown = [part for part in whole if reach([part], min) > low + (top - low) * 0.52]
    foot = strokes(font, FOOT)
    a, b = reach(foot, min), reach(foot, max)
    k = (low + (top - low) * 0.70 - low) / (b - a)
    name = font.getBestCmap()[CROWN]
    width = font["hmtx"][name][0]
    pen = TTGlyphPen(None)
    for part, how in [(p, (1, 0, 0, 1, 0, 0)) for p in crown] + [(p, (0.96, 0, 0, k, width * 0.02, low - a * k)) for p in foot]:
        out = TransformPen(pen, how)
        for op, points in part:
            getattr(out, op)(*points)
    drawn = pen.glyph()
    drawn.recalcBounds(font["glyf"])
    font["glyf"][name] = drawn
    font["hmtx"][name] = (width, drawn.xMin)
    for table in font["cmap"].tables:
        if CROWN in table.cmap:
            table.cmap[PURPLE] = name


ap = argparse.ArgumentParser()
ap.add_argument("boku")
ap.add_argument("antique")
a = ap.parse_args()
for src, out in ((a.boku, "YujiBoku"), (a.antique, "ZenAntique")):
    o = subset.Options()
    o.name_IDs = ["*"]
    font = subset.load_font(src, o)
    purple(font)
    s = subset.Subsetter(o)
    s.populate(text=R.letters())
    s.subset(font)
    subset.save_font(font, HERE / f"{out}.ttf", o)
    shutil.copy(Path(src).with_name("OFL.txt"), HERE / f"{out}-OFL.txt")
    print(out, (HERE / f"{out}.ttf").stat().st_size)
