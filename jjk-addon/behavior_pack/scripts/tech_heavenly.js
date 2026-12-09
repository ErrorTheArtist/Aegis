// Heavenly Restriction (Toji / Maki): born with no cursed energy at all — and a body far beyond any sorcerer's.
//   Passive   Strength (II from Semi-Grade 1, III at Special Grade), Speed (II from Grade 1), Resistance,
//             Jump Boost II, Regeneration from Grade 3 (II from Grade 1). Tool mastery: +15% damage with a cursed
//             tool in hand, and every tool strikes in a three-hit combo (tools.js).
//             No cursed energy means no Black Flash and no domain — but a domain's sure-hit can't find you either.
//   Cursed tools (real weapons): right-click for their art, sneak + right-click for their second art.
//     Playful Cloud               Whirlwind: three crushing blows · Sky Splitter: an overhead smash that shakes the ground
//     Dragon-Bone                 Impact Release: give back what you took · Jet Slash: a dash that cuts everyone you pass
//     Slaughter Demon             Flurry: four stabs and a bleeding wound · Demon Step: appear behind them and stab
//     Chain of a Thousand Miles   (Grade 3) Endless Chain: lash them from 16 blocks and drag them in · Chain Sweep
//     Inverted Spear of Heaven    (Grade 2) Nullify: switches off Infinity, breaks their domain, strips their buffs
//                                 · Heaven's Lunge: through Infinity and everyone in the line
//     Split Soul Katana           (Grade 1) Soul Split: the tougher they are, the deeper · Soul Iai: one cut across everyone
// The tools are 3D models (tools/gen_tools.py): carried on the shoulder at rest, each with its own strikes.

import { world, system } from "@minecraft/server";
import {
  V, fx, sound, task, aimed, inCone, mid, knock, anim, COLOR, effect, bar, health, alive, getProp, clearEffect, isPlayer, tell, look,
  foes, solidAt, tp, shake, eye,
} from "./core.js";
import { hurt, recentDamage, stun, suppressInfinity } from "./combat.js";
import { breakDomain } from "./domains.js";
import { gradeOf, G } from "./grades.js";
import { clearPose } from "./tools.js";

const BUFFS = ["strength", "speed", "resistance", "regeneration", "absorption", "haste", "jump_boost"];
const reach = (p) => (bar(p, "§7No one in reach."), false);
// Whether a fighter has the Inverted Spear of Heaven with them (the chain carries it, as Toji used them). NPCs: yes.
function hasSpear(p) {
  if (!isPlayer(p)) return true;
  try {
    const inv = p.getComponent("minecraft:inventory")?.container;
    for (let i = 0; i < (inv?.size ?? 0); i++) if (inv.getItem(i)?.typeId === "jjk:inverted_spear_of_heaven") return true;
  } catch {
    /* ignore */
  }
  return false;
}
// A short dash along the ground (it stops at a wall): calls onStep(from, to) for each stretch.
function dash(p, blocks, step, onStep, done) {
  const dim = p.dimension;
  const dir = V.flat(look(p));
  let pos = { ...p.location };
  let gone = 0;
  task((age) => {
    if (!alive(p)) return false;
    const next = V.add(pos, V.mul(dir, step));
    if (solidAt(dim, V.add(next, { x: 0, y: 0.5, z: 0 })) || solidAt(dim, V.add(next, { x: 0, y: 1.5, z: 0 }))) {
      done?.(pos);
      return false;
    }
    onStep(pos, next, dir);
    pos = next;
    gone += step;
    tp(p, pos, { facingLocation: V.add(pos, V.add(dir, { x: 0, y: 1.6, z: 0 })) });
    if (gone + 1e-6 >= blocks) {
      done?.(pos);
      return false;
    }
    return age < 10;
  }, 12);
  return dir;
}

// ---------------------------------------------------------------------------
// Playful Cloud: pure force
// ---------------------------------------------------------------------------
function whirlwind(p) {
  if (!inCone(p, 4, 0.4).length) return reach(p);
  clearPose(p);
  let n = 0;
  task((age) => {
    if (!alive(p)) return false;
    if (age % 10 !== 0) return true;
    anim(p, `staff_${n + 1}`);
    for (const e of inCone(p, 4, 0.4)) {
      hurt(p, e, 7);
      const d = V.flat(V.sub(e.location, p.location));
      knock(e, d.x, d.z, 0.9, 0.3);
      fx(e.dimension, "jjk:spark", mid(e), COLOR.red, 0.8);
    }
    sound(p.dimension, "random.anvil_land", p.location, 0.3, 1.8);
    return ++n < 3;
  }, 35);
  return true;
}

function skySplitter(p) {
  clearPose(p);
  anim(p, "tool_slam");
  sound(p.dimension, "mob.ravager.roar", p.location, 0.5, 1.6);
  task((age) => {
    if (!alive(p)) return false;
    if (age < 10) return true;
    const dir = V.flat(look(p));
    const at = V.add(p.location, V.mul(dir, 2.2));
    for (const e of foes(p, at, 3.5)) {
      hurt(p, e, 14);
      knock(e, dir.x, dir.z, 0.4, 0.75);
      stun(e, 12);
    }
    fx(p.dimension, "jjk:burst", at, COLOR.red, 1.4);
    fx(p.dimension, "jjk:ring", at, COLOR.white, 1.6);
    fx(p.dimension, "jjk:smoke", at, COLOR.white, 1.2);
    shake(p.dimension, at, 0.5, 0.5, 14);
    sound(p.dimension, "random.explode", at, 0.8, 1.2);
    return false;
  }, 14);
  return true;
}

// ---------------------------------------------------------------------------
// Dragon-Bone: stores every blow you take
// ---------------------------------------------------------------------------
function impactRelease(p) {
  clearPose(p);
  const stored = recentDamage(p, 200);
  const bonus = Math.min(20, stored * 0.5);
  const dir = V.flat(look(p));
  anim(p, "blade_1");
  knock(p, dir.x, dir.z, 1.6, 0.12);
  fx(p.dimension, "jjk:streak", V.add(p.location, { x: 0, y: 1, z: 0 }), COLOR.white, 1, { dx: dir.x, dy: 0, dz: dir.z });
  task((age) => {
    if (age < 4) return true;
    const ts = inCone(p, 4, 0.4);
    for (const e of ts) {
      hurt(p, e, 8 + bonus);
      knock(e, dir.x, dir.z, 1.4, 0.35);
      fx(e.dimension, "jjk:burst", mid(e), bonus > 5 ? COLOR.red : COLOR.white, 0.8 + bonus / 20);
    }
    if (ts.length) recentDamage(p, 200, true); // released
    sound(p.dimension, "random.explode", p.location, 0.5, 1.5);
    fx(p.dimension, "jjk:ring", p.location, COLOR.white, 0.8);
    return false;
  }, 6);
  if (bonus >= 1) bar(p, `§eImpact released: §f+${Math.round(bonus)} damage`, 30);
  return true;
}

function jetSlash(p) {
  clearPose(p);
  anim(p, "tool_dash");
  const bonus = Math.min(8, recentDamage(p, 200) * 0.25); // (some of the stored impact, without spending it)
  const hit = new Set();
  sound(p.dimension, "mob.phantom.swoop", p.location, 1, 1.6);
  dash(p, 7, 3.5, (from, to, dir) => {
    for (const e of foes(p, V.mul(V.add(from, to), 0.5), 2.4)) {
      if (hit.has(e.id)) continue;
      hit.add(e.id);
      hurt(p, e, 9 + bonus);
      fx(e.dimension, "jjk:slash", mid(e), COLOR.white, 1.1);
    }
    fx(p.dimension, "jjk:streak", V.add(from, { x: 0, y: 1, z: 0 }), COLOR.white, 1, { dx: dir.x, dy: 0, dz: dir.z });
  });
  return true;
}

// ---------------------------------------------------------------------------
// Inverted Spear of Heaven: nullifies any technique it touches
// ---------------------------------------------------------------------------
function nullify(p) {
  const t = aimed(p, 5);
  if (!t) return reach(p);
  clearPose(p);
  anim(p, "spear_1");
  hurt(p, t, 10, { pierce: true });
  suppressInfinity(t, 60);
  const broke = breakDomain(t);
  if (isPlayer(t)) {
    for (const b of BUFFS) clearEffect(t, b);
    tell(t, broke ? "§cThe Inverted Spear of Heaven nullified your domain!" : "§cThe Inverted Spear of Heaven nullified your technique!");
  }
  fx(t.dimension, "jjk:spark", mid(t), COLOR.white, 1.2);
  fx(t.dimension, "jjk:ring", mid(t), COLOR.white, 0.8);
  sound(t.dimension, "random.glass", t.location, 1, 0.7);
  return true;
}

function heavensLunge(p) {
  clearPose(p);
  anim(p, "tool_lunge");
  const dir = V.flat(look(p));
  knock(p, dir.x, dir.z, 2.2, 0.1);
  sound(p.dimension, "item.trident.throw", p.location, 1, 0.8);
  task((age) => {
    if (!alive(p)) return false;
    if (age < 4) return true;
    const from = eye(p);
    const to = V.add(from, V.mul(look(p), 5));
    for (const e of foes(p, V.mul(V.add(from, to), 0.5), 3.5)) {
      if (V.segment(mid(e), from, to).d > 1.3) continue;
      hurt(p, e, 12, { pierce: true });
      suppressInfinity(e, 60);
      knock(e, dir.x, dir.z, 0.8, 0.2);
      fx(e.dimension, "jjk:spark", mid(e), COLOR.white, 1.1);
    }
    fx(p.dimension, "jjk:beam", from, COLOR.white, 0.5, { dx: dir.x, dy: 0, dz: dir.z, len: 5 });
    sound(p.dimension, "item.trident.hit", p.location, 1, 0.6);
    return false;
  }, 8);
  return true;
}

// ---------------------------------------------------------------------------
// Split Soul Katana: cuts the soul, not the body
// ---------------------------------------------------------------------------
const soulCut = (t, base, frac, cap) => base + Math.min(cap, (health(t)?.effectiveMax ?? 20) * frac);
function soulSplit(p) {
  const t = aimed(p, 6);
  if (!t) return reach(p);
  clearPose(p);
  anim(p, "blade_2");
  hurt(p, t, soulCut(t, 12, 0.1, 25));
  fx(t.dimension, "jjk:slash", mid(t), COLOR.water, 1.3);
  fx(t.dimension, "jjk:aura", t.location, COLOR.white, 1.4);
  sound(t.dimension, "item.trident.hit", t.location, 1, 0.5);
  return true;
}

function soulIai(p) {
  clearPose(p);
  anim(p, "tool_iai");
  sound(p.dimension, "random.click", p.location, 1, 0.6);
  task((age) => {
    if (!alive(p)) return false;
    if (age < 8) return true;
    for (const e of inCone(p, 6, 0.26)) {
      hurt(p, e, soulCut(e, 10, 0.06, 18));
      fx(e.dimension, "jjk:slash", mid(e), COLOR.water, 1.2);
    }
    fx(p.dimension, "jjk:slash", V.add(mid(p), V.mul(V.flat(look(p)), 2)), COLOR.white, 2.2);
    sound(p.dimension, "item.trident.riptide_1", p.location, 1, 1.4);
    return false;
  }, 10);
  return true;
}

// ---------------------------------------------------------------------------
// Chain of a Thousand Miles: it reaches as far as you need
// ---------------------------------------------------------------------------
function endlessChain(p) {
  const t = aimed(p, 16, 0.96);
  if (!t) return reach(p);
  clearPose(p);
  anim(p, "tool_lash");
  const spear = hasSpear(p); // (with the Inverted Spear of Heaven on the end, it nullifies)
  const from = eye(p);
  const to = mid(t);
  const d = V.sub(to, from);
  const len = V.len(d);
  const dir = V.norm(d);
  fx(p.dimension, "jjk:beam", from, COLOR.white, 0.35, { dx: dir.x, dy: dir.y, dz: dir.z, len });
  sound(p.dimension, "random.chestclosed", p.location, 1, 1.6);
  hurt(p, t, 9, spear ? { pierce: true } : {});
  if (spear) suppressInfinity(t, 40);
  const back = V.flat(V.sub(p.location, t.location));
  knock(t, back.x, back.z, Math.min(3, 0.3 + len * 0.16), 0.3); // dragged in
  effect(t, "slowness", 30, 1);
  fx(t.dimension, "jjk:spark", to, COLOR.white, 0.9);
  return true;
}

function chainSweep(p) {
  clearPose(p);
  anim(p, "tool_sweep");
  let n = 0;
  task((age) => {
    if (!alive(p)) return false;
    if (age % 6 !== 4) return true;
    for (const e of foes(p, p.location, 6)) {
      if (n > 0) continue; // (one hit each; the second turn is for show)
      hurt(p, e, 7);
      const d = V.flat(V.sub(e.location, p.location));
      knock(e, d.x, d.z, 1.3, 0.3);
      effect(e, "slowness", 40, 1);
    }
    fx(p.dimension, "jjk:ring", p.location, COLOR.white, 2.2);
    sound(p.dimension, "random.chestopen", p.location, 0.8, 1.8);
    return ++n < 2;
  }, 16);
  return true;
}

// ---------------------------------------------------------------------------
// Slaughter Demon: quick, and it bites deep
// ---------------------------------------------------------------------------
function bleed(e) {
  effect(e, "wither", 60, 0);
  fx(e.dimension, "jjk:spark", mid(e), COLOR.blood, 0.8);
}
function flurry(p) {
  const t = aimed(p, 4);
  if (!t) return reach(p);
  clearPose(p);
  anim(p, "tool_flurry");
  task((age) => {
    if (!alive(p) || !alive(t)) return false;
    if (age % 3 === 2) {
      fx(t.dimension, "jjk:slash", mid(t), COLOR.blood, 0.7);
      sound(t.dimension, "item.trident.hit", t.location, 0.6, 1.7);
    }
    if (age === 2) hurt(p, t, 5);
    if (age === 12) {
      hurt(p, t, 11);
      bleed(t);
      return false;
    }
    return true;
  }, 14);
  return true;
}

function demonStep(p) {
  const t = aimed(p, 8);
  if (!t) return reach(p);
  const toward = V.flat(V.sub(t.location, p.location));
  const behind = V.add(t.location, V.mul(toward, 1.3));
  const dim = p.dimension;
  if (solidAt(dim, V.add(behind, { x: 0, y: 0.5, z: 0 })) || solidAt(dim, V.add(behind, { x: 0, y: 1.5, z: 0 }))) {
    bar(p, "§7No room behind them.");
    return false;
  }
  clearPose(p);
  fx(dim, "jjk:smoke", p.location, COLOR.dark, 0.8);
  tp(p, behind, { facingLocation: mid(t) });
  anim(p, "tool_backstab");
  sound(dim, "mob.endermen.portal", behind, 0.6, 1.6);
  task((age) => {
    if (age < 4) return true;
    if (alive(t)) {
      hurt(p, t, 14);
      bleed(t);
      fx(t.dimension, "jjk:slash", mid(t), COLOR.blood, 1.1);
    }
    return false;
  }, 6);
  return true;
}

export const HEAVENLY = {
  playful_cloud: { name: "Playful Cloud", cost: 0, cd: 12, grade: G.FOUR, run: whirlwind, info: "Whirlwind: 3 blows of 7 damage in front of you.",
    alt: { name: "Sky Splitter", cd: 16, run: skySplitter, info: "An overhead smash: 14 damage around where it lands, and they're stunned." } },
  dragon_bone: { name: "Dragon-Bone", cost: 0, cd: 10, grade: G.FOUR, run: impactRelease,
    info: "Impact Release: lunge for 8 + half the damage you took in the last 10 s (up to +20).",
    alt: { name: "Jet Slash", cd: 14, run: jetSlash, info: "Dash 7 blocks: 9 damage (+ a quarter of your stored impact) to everyone you pass." } },
  slaughter_demon: { name: "Slaughter Demon", cost: 0, cd: 9, grade: G.FOUR, run: flurry, info: "Flurry: four stabs for 16 damage; they bleed.",
    alt: { name: "Demon Step", cd: 14, run: demonStep, info: "Appear behind who you aim at (8 blocks) and stab them for 14; they bleed." } },
  chain_of_a_thousand_miles: { name: "Chain of a Thousand Miles", cost: 0, cd: 12, grade: G.THREE, run: endlessChain,
    info: "Endless Chain: 9 damage from up to 16 blocks, and they're dragged to you. Carrying the Inverted Spear, it pierces Infinity.",
    alt: { name: "Chain Sweep", cd: 15, run: chainSweep, info: "Everyone within 6 blocks: 7 damage, thrown back and slowed." } },
  inverted_spear_of_heaven: { name: "Inverted Spear of Heaven", cost: 0, cd: 20, grade: G.TWO, run: nullify,
    info: "Nullify: 10 damage through Infinity; breaks their domain and strips their buffs.",
    alt: { name: "Heaven's Lunge", cd: 14, run: heavensLunge, info: "Lunge: 12 damage through Infinity to everyone in a 5-block line." } },
  split_soul_katana: { name: "Split Soul Katana", cost: 0, cd: 16, grade: G.ONE, run: soulSplit, info: "Soul Split: 12 + 10% of their max health (up to +25).",
    alt: { name: "Soul Iai", cd: 20, run: soulIai, info: "One cut across everyone in front of you (6 blocks): 10 + 6% of their max health." } },
};

// The body: refreshed every 2 seconds.
export function heavenlyBody(g) {
  return {
    strength: g >= G.SPECIAL ? 2 : g >= G.SEMI_ONE ? 1 : 0,
    speed: g >= G.ONE ? 1 : 0,
    resistance: 0,
    jump_boost: 1,
    regeneration: g >= G.ONE ? 1 : g >= G.THREE ? 0 : -1,
  };
}
export function initHeavenly() {
  system.runInterval(() => {
    for (const p of world.getAllPlayers()) {
      if (getProp(p, "technique") !== "heavenly" || !alive(p)) continue;
      for (const [id, amp] of Object.entries(heavenlyBody(gradeOf(p)))) if (amp >= 0) effect(p, id, 60, amp);
    }
  }, 40);
}
