// Séance (Granny Ogami's technique) — the Abe clan's. You call the dead and let them borrow a body.
//   Possession           a dead sorcerer's body over yours for 15 s: Strength, Speed, and your blows land 20% harder.
//   Spirit Hand          the dead reach up from the ground under whoever you aim at: 10 damage, and they're held
//                        (Slowness IV for 3 s).
//   Heavenly Descent     (Grade 2) the body of a man with no cursed energy at all, for 15 s: Strength II, Speed II,
//                        Resistance, and — like Heavenly Restriction — no domain's sure-hit can find you.
//   Maximum: Army of the Dead (Grade 1) three dead sorcerers rise and fight for you for 30 s; everyone within 8
//                        blocks of you is chilled by the grave (Wither, 10 damage).

import { V, eye, look, fx, fxMust, sound, task, mid, anim, COLOR, aimed, foes, effect, alive, ground, rayEnd, isPlayer, shake, bar } from "./core.js";
import { hurt, dmgHooks } from "./combat.js";
import { sureShields } from "./domains.js";
import { summonShikigami, mark, marked } from "./summon.js";

const GHOST = [0.62, 0.82, 0.78];

function possession(p) {
  anim(p, "summon");
  const dim = p.dimension;
  effect(p, "strength", 300, 0);
  effect(p, "speed", 300, 0);
  mark(p, "seance_body", 300);
  fxMust(dim, "jjk:pillar", p.location, GHOST, 1);
  fx(dim, "jjk:shell", mid(p), GHOST, 0.9, { radius: 1.6 });
  sound(dim, "mob.evocation_illager.prepare_summon", p.location, 1, 0.8);
  task((age) => {
    if (!alive(p) || !marked(p, "seance_body")) return false;
    if (age % 10 === 0) fx(p.dimension, "jjk:wisp", V.add(p.location, { x: 0, y: 1, z: 0 }), GHOST, 0.6);
    return true;
  }, 305);
  bar(p, "§3Séance: §fa dead sorcerer's body is yours for 15 s", 40);
  return true;
}
// a borrowed body hits harder
dmgHooks.push((caster) => (marked(caster, "seance_body") ? 1.2 : 1));

function spiritHand(p) {
  anim(p, "point");
  const dim = p.dimension;
  const t = aimed(p, 16);
  const spot = ground(dim, t ? t.location : rayEnd(dim, eye(p), look(p), 14).at, 8);
  fx(dim, "jjk:ring", spot, GHOST, 1);
  sound(dim, "mob.zombie.say", spot, 1, 0.5);
  task((age) => {
    if (age % 2 === 0) fx(dim, "jjk:wisp", V.add(spot, { x: (Math.random() - 0.5) * 1.5, y: age / 10, z: (Math.random() - 0.5) * 1.5 }), GHOST, 0.6);
    if (age < 8) return true;
    for (const e of foes(p, spot, 2.4)) {
      hurt(p, e, 10);
      effect(e, "slowness", 60, 3);
      fx(dim, "jjk:wisp", mid(e), GHOST, 1);
    }
    fx(dim, "jjk:smoke", spot, COLOR.dark, 1);
    return false;
  }, 12);
  return true;
}

function descent(p) {
  anim(p, "stance");
  const dim = p.dimension;
  for (const [id, lvl] of [["strength", 1], ["speed", 1], ["resistance", 0], ["jump_boost", 0]]) effect(p, id, 300, lvl);
  mark(p, "heavenly_body", 300);
  mark(p, "seance_body", 300);
  fxMust(dim, "jjk:pillar", p.location, COLOR.gold, 1.4);
  fxMust(dim, "jjk:shell", mid(p), COLOR.gold, 1.2, { radius: 2.2 });
  sound(dim, "mob.wither.spawn", p.location, 0.4, 1.4);
  shake(dim, p.location, 0.25, 0.3, 10);
  bar(p, "§eHeavenly Descent: §fno cursed energy — no sure-hit can find you (15 s)", 50);
  return true;
}
// (a body with no cursed energy: domains can't lock on to it)
sureShields.push((e) => marked(e, "heavenly_body"));

function deadArmy(p) {
  anim(p, "domain_sign");
  const dim = p.dimension;
  const f = V.flat(look(p));
  let n = 0;
  for (const a of [-0.9, 0, 0.9]) {
    const dir = { x: f.x * Math.cos(a) - f.z * Math.sin(a), y: 0, z: f.x * Math.sin(a) + f.z * Math.cos(a) };
    const at = ground(dim, V.add(p.location, V.mul(dir, 2.5)));
    const e = summonShikigami(p, "jjk:cursed_corpse", at, 30, "§3Dead Sorcerer");
    if (e) {
      n++;
      try {
        e.triggerEvent("jjk:as_dead");
      } catch {
        /* ignore */
      }
    }
    fx(dim, "jjk:wisp", V.add(at, { x: 0, y: 1, z: 0 }), GHOST, 1.2);
  }
  for (const e of foes(p, p.location, 8)) {
    hurt(p, e, 10);
    effect(e, "wither", 80, 0);
  }
  fxMust(dim, "jjk:ring", p.location, GHOST, 2.6);
  sound(dim, "mob.evocation_illager.cast_spell", p.location, 1, 0.6);
  return n > 0 || !isPlayer(p);
}

export const SEANCE = {
  seance_possession: { name: "Séance: Possession", cost: 35, cd: 25, grade: 0, run: possession,
    info: "15 s: Strength, Speed, and +20% damage from you." },
  seance_spirit_hand: { name: "Spirit Hand", cost: 20, cd: 8, grade: 0, run: spiritHand, info: "The dead grab who you aim at (16 blocks): 10 damage, held 3 s." },
  seance_descent: { name: "Heavenly Descent", cost: 70, cd: 60, grade: 2, run: descent,
    info: "15 s: Strength II, Speed II, Resistance — and no domain's sure-hit can find you." },
  seance_dead_army: { name: "Maximum: Army of the Dead", cost: 110, cd: 80, grade: 4, run: deadArmy,
    info: "Three dead sorcerers fight for you for 30 s; everyone within 8 blocks takes 10 and withers." },
};
