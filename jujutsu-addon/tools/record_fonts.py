import argparse
import shutil
from pathlib import Path

from fontTools import subset

import record_plan as R

HERE = Path(__file__).parent / "fonts"
ap = argparse.ArgumentParser()
ap.add_argument("boku")
ap.add_argument("antique")
a = ap.parse_args()
for src, out in ((a.boku, "YujiBoku"), (a.antique, "ZenAntique")):
    o = subset.Options()
    o.name_IDs = ["*"]
    font = subset.load_font(src, o)
    s = subset.Subsetter(o)
    s.populate(text=R.letters())
    s.subset(font)
    subset.save_font(font, HERE / f"{out}.ttf", o)
    shutil.copy(Path(src).with_name("OFL.txt"), HERE / f"{out}-OFL.txt")
    print(out, (HERE / f"{out}.ttf").stat().st_size)
