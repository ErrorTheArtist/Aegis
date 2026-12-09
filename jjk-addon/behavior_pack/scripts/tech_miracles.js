// Miracles (Haruta Shigemo's technique) — of no clan. Little strokes of luck in your everyday life are stored up, and
// spent when your life is on the line.
//   Passive              you store a miracle every 60 s (3 at most). When a blow leaves you at a quarter of your
//                        health or less, a stored miracle saves you: back to half health and a moment untouchable.
//   Stroke of Luck       a coincidence strikes who you aim at (16 blocks): 8 to 14 damage — with a miracle in store,
//                        always the best roll, and they're stunned.
//   Counting Blessings   store a miracle right now, and heal 4.
//   Small Miracle        (Grade 2) spend a miracle: cleansed, healed 40%, and nothing touches you for 3 s.
//   Maximum: Grand Miracle (Grade 1) spend every stored miracle at once: each one strikes everyone within 12 blocks
//                        for 12, and heals you a quarter of your health.

import { world, system } from "@minecraft/server";
import { V, fx, fxMust, sound, mid, anim, COLOR, aimed, foes, effect, alive, health, getProp, setProp, bar, isPlayer, shake, title, now } from "./core.js";
import { hurt, stun } from "./combat.js";
import { statusHooks } from "./energy.js";

export const MAX_MIRACLES = 3;
const LUCK = [1, 0.92, 0.45];
const DEBUFFS = ["poison", "wither", "slowness", "weakness", "blindness", "nausea", "mining_fatigue", "fatal_poison", "levitation"];

export const miraclesOf = (p) => getProp(p, "miracles", 0);
export function setMiracles(p, n) {
  setProp(p, "miracles", Math.max(0, Math.min(MAX_MIRACLES, n)));
}

function luck(p) {
  const t = aimed(p, 16);
  if (!t) {
    bar(p, "§7No one to be unlucky.");
    return false;
  }
  anim(p, "point");
  const dim = p.dimension;
  const blessed = miraclesOf(p) > 0;
  const roll = blessed ? 1 : Math.random();
  hurt(p, t, 8 + Math.round(roll * 6));
  if (roll > 0.7) stun(t, 20);
  fx(dim, "jjk:stars", V.add(mid(t), { x: 0, y: 1, z: 0 }), LUCK, 0.8, { radius: 1.2 });
  fx(dim, roll > 0.7 ? "jjk:bolt" : "jjk:spark", mid(t), LUCK, 0.8);
  sound(dim, roll > 0.7 ? "random.anvil_land" : "random.orb", t.location, 1, 1.2);
  return true;
}

function blessings(p) {
  if (miraclesOf(p) >= MAX_MIRACLES) {
    bar(p, `§eYou already have ${MAX_MIRACLES} miracles in store.`);
    return false;
  }
  anim(p, "heal");
  setMiracles(p, miraclesOf(p) + 1);
  const h = health(p);
  if (h) h.setCurrentValue(Math.min(h.effectiveMax, h.currentValue + 4));
  fx(p.dimension, "jjk:stars", mid(p), LUCK, 0.9, { radius: 1.4 });
  sound(p.dimension, "random.levelup", p.location, 0.6, 1.6);
  bar(p, `§eMiracles: §f${miraclesOf(p)}/${MAX_MIRACLES}`, 30);
  return true;
}

// A miracle happens to p (spent): the danger simply misses.
export function miracle(p, healTo = 0.5) {
  const h = health(p);
  if (h) h.setCurrentValue(Math.max(h.currentValue, h.effectiveMax * healTo));
  for (const d of DEBUFFS) {
    try {
      p.removeEffect(d);
    } catch {
      /* ignore */
    }
  }
  effect(p, "resistance", 60, 4);
  fxMust(p.dimension, "jjk:stars", mid(p), LUCK, 1.3, { radius: 2 });
  fx(p.dimension, "jjk:ring", p.location, LUCK, 1.4);
  sound(p.dimension, "random.totem", p.location, 0.7, 1.4);
}

function small(p) {
  if (miraclesOf(p) < 1) {
    bar(p, "§7You have no miracle in store.");
    return false;
  }
  anim(p, "heal");
  setMiracles(p, miraclesOf(p) - 1);
  const h = health(p);
  if (h) h.setCurrentValue(Math.min(h.effectiveMax, h.currentValue + h.effectiveMax * 0.4));
  miracle(p, 0);
  bar(p, "§eA small miracle §7— nothing touches you for 3 s", 40);
  return true;
}

function grand(p) {
  const n = miraclesOf(p);
  if (n < 1) {
    bar(p, "§7You have no miracle in store.");
    return false;
  }
  anim(p, "domain_sign");
  const dim = p.dimension;
  setMiracles(p, 0);
  for (let i = 0; i < n; i++) {
    for (const e of foes(p, p.location, 12)) {
      hurt(p, e, 12);
      fx(dim, "jjk:bolt", mid(e), LUCK, 0.9);
    }
  }
  const h = health(p);
  if (h) h.setCurrentValue(Math.min(h.effectiveMax, h.currentValue + h.effectiveMax * 0.25 * n));
  fxMust(dim, "jjk:stars", V.add(p.location, { x: 0, y: 2, z: 0 }), LUCK, 2, { radius: 12 });
  fxMust(dim, "jjk:ring", p.location, LUCK, 3);
  sound(dim, "random.totem", p.location, 1, 0.8);
  shake(dim, p.location, 0.3, 0.4, 16);
  if (isPlayer(p)) title(p, "§e§lGRAND MIRACLE", `§7${n} miracle${n > 1 ? "s" : ""} at once`, 30);
  return true;
}

export const MIRACLES = {
  miracle_luck: { name: "Stroke of Luck", cost: 20, cd: 8, grade: 0, run: luck,
    info: "A coincidence strikes who you aim at: 8-14 damage (always 14 and a stun with a miracle in store)." },
  miracle_blessings: { name: "Counting Blessings", cost: 25, cd: 30, grade: 0, run: blessings, info: "Store a miracle now (3 at most), and heal 4." },
  miracle_small: { name: "Small Miracle", cost: 45, cd: 25, grade: 2, run: small, info: "Spend a miracle: cleansed, healed 40%, untouchable for 3 s." },
  miracle_grand: { name: "Maximum: Grand Miracle", cost: 100, cd: 80, grade: 4, run: grand,
    info: "Spend every miracle: each hits everyone within 12 blocks for 12 and heals you 25%." },
};

// The passive: a miracle stored every 60 s, and spent by itself to save your life.
const saved = new Map(); // player id -> tick of the last save (one save every 2 s at most)
export function initMiracles() {
  system.runInterval(() => {
    for (const p of world.getAllPlayers()) {
      if (getProp(p, "technique") !== "miracles" || !alive(p)) continue;
      if (miraclesOf(p) < MAX_MIRACLES) {
        setMiracles(p, miraclesOf(p) + 1);
        bar(p, `§e✦ A miracle is stored §7(${miraclesOf(p)}/${MAX_MIRACLES})`, 30);
      }
    }
  }, 1200);
  world.afterEvents.entityHurt.subscribe(({ hurtEntity }) => {
    try {
      if (!isPlayer(hurtEntity) || getProp(hurtEntity, "technique") !== "miracles" || miraclesOf(hurtEntity) < 1) return;
      const h = health(hurtEntity);
      if (!h || h.currentValue <= 0 || h.currentValue > h.effectiveMax * 0.25) return;
      if (now() - (saved.get(hurtEntity.id) ?? -99) < 40) return;
      saved.set(hurtEntity.id, now());
      setMiracles(hurtEntity, miraclesOf(hurtEntity) - 1);
      miracle(hurtEntity);
      title(hurtEntity, "§e§lA MIRACLE!", `§7${miraclesOf(hurtEntity)} left in store`, 20);
    } catch {
      /* ignore */
    }
  });
  statusHooks.push((p) => (getProp(p, "technique") === "miracles" ? `§e✦${miraclesOf(p)}` : ""));
  world.afterEvents.playerLeave?.subscribe?.(({ playerId }) => saved.delete(playerId));
}
export const _miracles = { saved };
