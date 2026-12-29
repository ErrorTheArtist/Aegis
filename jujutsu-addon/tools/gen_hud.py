import json
import sys
from pathlib import Path

import hud_art as H
import hud_plan as Q
import hud_ui as U

ROOT = Path(__file__).resolve().parent.parent
RP = ROOT / "resource_pack"
UI = RP / "textures" / "ui"
OUT = UI / "jujutsu" / "hud"
JS = ROOT / "behavior_pack" / "scripts" / "hud_data.js"


def ours():
    out = {"back": H.back(), "front": H.front(), "low": H.low(), "golden": H.golden(), "sealed": H.sealed(), "flash": H.flash(), "plate": H.plate(), "meal": H.rice(), "fed": H.fed(), "held": H.held(8),
           "credit": H.credit(), "credit_glow": H.credit_glow()}
    for name, ramp in (("blood", H.CRIMSON), ("venom", H.VENOM), ("ash", H.ASH), ("amber", H.AMBER)):
        out[name] = H.flow(ramp, *Q.HP[2:], 3, "blood")
    for name, ramp in (("azure", H.B.BLUE), ("violet", H.VIOLET)):
        out[name] = H.flow(ramp, *Q.CE[2:], 9, "energy")
    for which in "scn":
        out[f"crest_{which}"] = H.crest(which)
    for which in "sc":
        out[f"brim_{which}"] = H.brim(which)
    for i, img in enumerate(H.covers()):
        out[f"cover/{i:02d}"] = img
    for i in range(Q.RINGS + 1):
        out[f"ring/{i:02d}"] = H.ring(i)
    out["film/ink"] = H.Image.new("RGB", (4, 4), (0, 0, 0))
    for name in Q.TITLES:
        out[f"film/{name}"] = H.caption(name)
    return out


def vanilla():
    out = {}
    for part in ("", "_half", "_flash", "_flash_half"):
        out[f"horse_heart{part}"] = H.heart(H.SUN, "half" in part, "flash" in part)
    out["bubble"], out["bubble_empty"], out["bubble_pop"] = H.bubble("full"), H.bubble("empty"), H.bubble("pop")
    for i in range(9):
        out[f"hotbar_{i}"] = H.slot()
    out["hotbar_start_cap"] = out["hotbar_end_cap"] = H.cap()
    out["selected_hotbar_slot"] = H.held_still()
    out["experiencebarempty"], out["experiencebarfull"], out["experiencenub"] = H.trough(13, 5), H.level_fill(13, 5), H.nib()
    out["horse_jump_empty"], out["horse_jump_full"] = H.trough(182, 5), H.level_fill(182, 5, H.B.BLUE)
    return out


SIDES = {"hotbar_start_cap": ([0, 1, 0, 1], [1, 22]), "hotbar_end_cap": ([0, 1, 0, 1], [1, 22]), "experiencebarempty": ([3, 0, 3, 0], [13, 5]), "experiencebarfull": ([3, 0, 3, 0], [13, 5])}


def paint():
    want = {OUT / f"{n}.png": img for n, img in ours().items()}
    for old in OUT.rglob("*.png"):
        if old not in want:
            old.unlink()
    want |= {UI / f"{n}.png": img for n, img in vanilla().items()}
    for path, img in want.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        img.save(path, optimize=True)
    for name, (nine, base) in SIDES.items():
        (UI / f"{name}.json").write_text(json.dumps({"nineslice_size": nine, "base_size": base}, indent=2) + "\n")


def screens():
    for name, body in (("jujutsu_hud", U.library()), ("hud_screen", U.screen())):
        (RP / "ui" / f"{name}.json").write_text(json.dumps(body, indent=1) + "\n")
    out = {"marker": Q.MARKER, "pad": Q.PAD, "version": Q.VERSION, "fields": Q.FIELDS, "nums": Q.NUMS, "steps": Q.STEPS, "rings": Q.RINGS, "long": Q.LONG}
    JS.write_text(f"export const HUD = {json.dumps(out, separators=(',', ':'))};\n")


if __name__ == "__main__":
    if "--screens" not in sys.argv:
        paint()
    screens()
