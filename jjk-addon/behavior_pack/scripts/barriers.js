// Barrier techniques anyone can learn (sorcerers, not Heavenly Restriction or curses) — next to Simple Domain and
// Reverse Cursed Technique in techniques.js.
//   Curtain              (Grade 3) "Emerge from the darkness, blacker than black…" A black barrier (radius 16) for
//                        30 s: whoever is inside when it falls — or walks in — can't get out until it lifts.
//                        You see in the dark inside your own curtain.
//   New Shadow Style: Battō (Grade 3) a sword-drawing circle (radius 2.8) for 3 s — a simple domain of the New Shadow
//                        School: no sure-hit can touch you, and the first enemy to step in is cut on reflex (14).

import { world, system } from "@minecraft/server";
import { V, fx, fxMust, sound, task, mid, anim, COLOR, foes, knock, effect, alive, spawnFx, removeFx, ground, tp, bar, nameOf, tell, isPlayer, now } from "./core.js";
import { hurt } from "./combat.js";
import { sureShields } from "./domains.js";
import { mark, marked, unmark } from "./summon.js";
import { G } from "./grades.js";

export const CURTAIN_RADIUS = 16;
export const CURTAIN_TICKS = 600;
const curtains = []; // { caster, center, dim, until, dome, kept: Set of ids }
export const curtainOf = (p) => curtains.find((c) => c.caster.id === p.id);
export const activeCurtains = () => curtains;
const insideOf = (c, e) => e.dimension?.id === c.dim.id && V.dist(e.location, c.center) <= CURTAIN_RADIUS;

function curtain(p) {
  if (curtainOf(p)) {
    bar(p, "§7Your curtain is already down.");
    return false;
  }
  anim(p, "domain_sign");
  const dim = p.dimension;
  const center = ground(dim, p.location);
  const c = { caster: p, center, dim, until: now() + CURTAIN_TICKS, dome: spawnFx(dim, "jjk:domain_dome", center, "jjk:as_curtain"), kept: new Set() };
  curtains.push(c);
  fxMust(dim, "jjk:pillar", V.add(center, { x: 0, y: 10, z: 0 }), COLOR.black, 2);
  fx(dim, "jjk:shell", V.add(center, { x: 0, y: 1, z: 0 }), COLOR.black, 1.4, { radius: CURTAIN_RADIUS });
  sound(dim, "mob.wither.ambient", center, 0.6, 0.4);
  for (const q of world.getAllPlayers()) {
    if (q.id !== p.id && insideOf(c, q)) tell(q, `§8✦ ${nameOf(p)} lowered a Curtain around you. §7You can't leave until it lifts.`);
  }
  bar(p, "§8Curtain: §f30 s — no one inside can leave", 50);
  return true;
}

function lift(c) {
  const i = curtains.indexOf(c);
  if (i < 0) return;
  curtains.splice(i, 1);
  removeFx(c.dome);
  fx(c.dim, "jjk:smoke", V.add(c.center, { x: 0, y: 2, z: 0 }), COLOR.dark, 2);
  sound(c.dim, "random.glass", c.center, 0.7, 0.4);
}

function tickCurtain(c) {
  const p = c.caster;
  if (!alive(p) || p.dimension?.id !== c.dim.id || now() >= c.until) return lift(c);
  c.n = (c.n ?? 0) + 1;
  if (c.n % 4 === 1 && isPlayer(p) && insideOf(c, p)) effect(p, "night_vision", 260, 0);
  // whoever is inside stays inside: a step past the edge and the curtain throws them back
  // (a wide search: someone who got far past the edge in one go — a dash, a pearl — is still brought back)
  for (const e of foes(p, c.center, CURTAIN_RADIUS + 48, c.dim)) {
    const d = V.dist(e.location, c.center);
    if (d <= CURTAIN_RADIUS - 0.5) {
      c.kept.add(e.id);
      continue;
    }
    if (!c.kept.has(e.id)) continue;
    const to = V.flat(V.sub(c.center, e.location));
    if (d > CURTAIN_RADIUS + 1.5) {
      const back = V.add(c.center, V.mul(to, -(CURTAIN_RADIUS - 1.5)));
      tp(e, ground(c.dim, { x: back.x, y: e.location.y + 2, z: back.z }, 8));
    }
    else knock(e, to.x, to.z, 1.2, 0.2);
    fx(c.dim, "jjk:ring", e.location, COLOR.black, 0.8);
  }
}

// New Shadow Style: a little circle, and a draw quicker than thought.
function newShadow(p) {
  anim(p, "stance");
  const dim = p.dimension;
  mark(p, "nss", 60);
  effect(p, "slowness", 60, 1);
  fx(dim, "jjk:ring", p.location, COLOR.teal, 0.9);
  sound(dim, "item.shield.block", p.location, 1, 1.3);
  task((age) => {
    if (!alive(p) || !marked(p, "nss")) return false;
    if (age % 6 === 0) fx(p.dimension, "jjk:ring", p.location, COLOR.teal, 0.75);
    const near = foes(p, p.location, 2.8)[0];
    if (!near) return age < 60;
    unmark(p, "nss");
    try {
      p.removeEffect("slowness");
    } catch {
      /* ignore */
    }
    hurt(p, near, 14);
    const d = V.flat(V.sub(near.location, p.location));
    knock(near, d.x, d.z, 0.8, 0.2);
    fxMust(p.dimension, "jjk:slash", mid(near), COLOR.white, 1.4);
    fx(p.dimension, "jjk:streak", mid(near), COLOR.white, 0.9, { dx: d.x, dy: 0, dz: d.z });
    sound(p.dimension, "item.trident.hit", near.location, 1, 1.5);
    bar(p, "§3New Shadow Style: §fBattō!", 25);
    return false;
  }, 62);
  return true;
}
sureShields.push((e) => marked(e, "nss"));

export const BARRIERS = {
  curtain: { name: "Curtain", cost: 30, cd: 60, grade: G.THREE, universal: true, run: curtain,
    info: "A black barrier (radius 16) for 30 s: enemies inside — or who walk in — can't leave until it lifts." },
  new_shadow_style: { name: "New Shadow Style: Battō", cost: 20, cd: 14, grade: G.THREE, universal: true, run: newShadow,
    info: "3 s in a sword-drawing circle: no sure-hit touches you, and the first enemy to step in is cut (14)." },
};

export function initBarriers() {
  system.runInterval(() => {
    for (const c of [...curtains]) {
      try {
        tickCurtain(c);
      } catch {
        lift(c);
      }
    }
  }, 5);
  world.afterEvents.playerLeave?.subscribe?.(({ playerId }) => {
    for (const c of [...curtains]) if (c.caster.id === playerId) lift(c);
  });
}
export const _barriers = { curtains, lift };
