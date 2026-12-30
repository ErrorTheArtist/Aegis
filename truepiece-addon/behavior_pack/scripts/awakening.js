import { system, EquipmentSlot, GameMode } from "@minecraft/server";
import { AWAKENING } from "./awakening_shots.js";
import { frameOf, onFilmLost, playFilm, spot, watching } from "./cinematic.js";
import { FORM_TAG, add, gameMode, groundBelow, mul, pget, pset, rayBlock, say, setting, tell, valid } from "./core.js";
import { castBlocks, formOf, fruitOf, keepForm, menuHooks, startForm } from "./fruits.js";
import { ridingOn, unwear, wear } from "./kit.js";

const FILM = { ...AWAKENING, name: "awakening", music: "truepiece.awakening" };
const HEADS = { sleep: "truepiece:nika_sun_sleep", grin: "truepiece:nika_sun_grin", laugh: "truepiece:nika_sun_laugh" };
const ARMOR = [EquipmentSlot.Head, EquipmentSlot.Chest, EquipmentSlot.Legs, EquipmentSlot.Feet];
const TURNS = [0, 45, -45, 90, -90, 135, -135, 180];
const quiet = new Set();

export const awoken = (p) => pget(p, "awoken_sun", false) === true;
export const cutscenesFor = (p) => !!setting("cutscenes") && pget(p, "cine_off", false) !== true;
export const quietRise = (p) => quiet.delete(p.id);

function clear(dim, from, dir, far) {
  return !rayBlock(dim, from, dir, far);
}

function flatAt(dim, at, y) {
  const g = groundBelow(dim, add(at, { x: 0, y: 0.6, z: 0 }), 3);
  return g !== undefined && Math.abs(g.y - y) <= 0.6;
}

function roomBehind(p, yaw) {
  const fr = frameOf(p, yaw);
  const back = mul(fr.f, -1);
  for (const [h, far] of [[0.25, 2.2], [0.7, 2.2], [1.5, 1.3]]) {
    if (!clear(p.dimension, spot(fr, [0, 0, h]), back, far)) return false;
  }
  return flatAt(p.dimension, spot(fr, [-1, 0, 0]), fr.base.y) && flatAt(p.dimension, spot(fr, [-1.8, 0, 0]), fr.base.y);
}

export function pickYaw(p) {
  const y0 = p.getRotation().y;
  for (const d of TURNS) if (roomBehind(p, y0 + d)) return y0 + d;
  return undefined;
}

function walkable(st) {
  const fr = st.fr;
  for (const h of [0.3, 1.5]) {
    if (!clear(st.dim, spot(fr, [0, 0, h]), fr.f, 5.2)) return false;
  }
  for (let d = 1; d <= 5; d++) if (!flatAt(st.dim, spot(fr, [d, 0, 0]), fr.base.y)) return false;
  return true;
}

function armourCount(p) {
  const eq = p.getComponent("minecraft:equippable");
  return ARMOR.filter((s) => {
    const it = eq?.getEquipment(s);
    return it && !it.hasTag(FORM_TAG);
  }).length;
}

export function whyNot(p) {
  if (!valid(p)) return "§cNot now.";
  if (watching(p)) return "§7You are already watching.";
  if (formOf(p)) return "§7Leave your transformation first.";
  if (ridingOn(p)) return "§7Get down first.";
  if (gameMode(p) === GameMode.Spectator) return "§7Not in spectator mode.";
  if (!p.isOnGround || p.isInWater) return "§7Stand still on solid ground.";
  const inv = p.getComponent("minecraft:inventory")?.container;
  const n = armourCount(p);
  if (inv && inv.emptySlotsCount < n) return `§cFree ${n} inventory slot${n > 1 ? "s" : ""} for your armour first.`;
  if (pickYaw(p) === undefined) return "§7Find open, flat ground first.";
  return "";
}

function dress(p, g) {
  if (g.head && HEADS[g.head]) wear(p, [[EquipmentSlot.Head, HEADS[g.head]]]);
  if (g.body) wear(p, [[EquipmentSlot.Chest, "truepiece:nika_sun_body"], [EquipmentSlot.Legs, null], [EquipmentSlot.Feet, null]]);
}

function done(p, why, replay) {
  if (!valid(p)) return;
  if (why === "death") {
    unwear(p, false);
    return;
  }
  if (replay) {
    unwear(p, true);
    return;
  }
  pset(p, "awoken_sun", true);
  if (fruitOf(p) === "nika" && !formOf(p)) {
    quiet.add(p.id);
    if (startForm(p, "sun")) return;
    quiet.delete(p.id);
  }
  unwear(p, true);
}

export function awaken(p, replay = false) {
  if (whyNot(p)) return false;
  return playFilm(p, FILM, {
    yaw: pickYaw,
    walkable,
    gear: dress,
    end: (q, why) => done(q, why, replay),
  });
}

onFilmLost("awakening", (p) => unwear(p, true));
castBlocks.push((p) => (watching(p) ? "§7Sneak to skip the cutscene." : ""));
keepForm.push((p) => watching(p));
menuHooks.extra.push((p) => {
  if (fruitOf(p) !== "nika") return [];
  const off = pget(p, "cine_off", false) === true;
  const rows = [];
  if (awoken(p)) {
    rows.push([
      "Watch the awakening",
      "§7Gear Fifth's cutscene",
      "film",
      () =>
        system.run(() => {
          const why = whyNot(p);
          if (why) say(p, why);
          else awaken(p, true);
        }),
      false,
    ]);
  }
  rows.push([
    "Awakening cutscene",
    off ? "§cOff" : "§aOn",
    off ? "off" : "on",
    () => {
      pset(p, "cine_off", !off);
      tell(p, off ? "§bThe Gear Fifth awakening will play." : "§7The Gear Fifth awakening is switched off for you.");
    },
    true,
  ]);
  return rows;
});
