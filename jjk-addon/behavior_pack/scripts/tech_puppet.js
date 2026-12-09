// Puppet Manipulation & Cursed Corpses (Mechamaru's and Principal Yaga's arts) — of no clan.
//   Cursed Corpses                 two cursed corpses (stitched, stuffed fighters) fight beside you for 30 s.
//   Ultra Cannon                   a beam of cursed energy from your puppet's arm: 18 damage, 24 blocks.
//   Gorilla Core: Drumming Beat    (Grade 2) a two-handed blow whose shock goes straight through any guard: 22 damage
//                                  that ignores Infinity, and the target staggers.
//   Absolute Mode                  (Grade 1) Ultimate Mechamaru for 12 s: you hover, take less damage, and every
//                                  1.5 s a volley of cannon fire hits the four nearest enemies (9 each).

import { V, eye, look, fx, fxMust, sound, task, mid, anim, COLOR, ground, rayEnd, aimed, foes, knock, effect, alive, shake, bar } from "./core.js";
import { hurt, stun } from "./combat.js";
import { alongLine } from "./projectile.js";
import { summonShikigami } from "./summon.js";

const STEEL = [0.55, 0.62, 0.72];

function corpses(p) {
  anim(p, "summon");
  const dim = p.dimension;
  const f = V.flat(look(p));
  const side = { x: -f.z, y: 0, z: f.x };
  let n = 0;
  for (const s of [1, -1]) {
    const at = ground(dim, V.add(p.location, V.add(V.mul(side, 1.5 * s), V.mul(f, 1.2))));
    if (summonShikigami(p, "jjk:cursed_corpse", at, 30, "§fCursed Corpse")) n++;
    fx(dim, "jjk:ring", at, COLOR.ce, 0.8);
  }
  sound(dim, "random.anvil_use", p.location, 0.6, 1.4);
  return n > 0;
}

function ultraCannon(p) {
  anim(p, "point");
  const dim = p.dimension;
  const from = V.add(eye(p), V.mul(look(p), 0.8));
  const dir = look(p);
  const end = rayEnd(dim, from, dir, 24);
  fx(dim, "jjk:implode", from, COLOR.ce, 0.8, { radius: 1.5 });
  sound(dim, "beacon.power", from, 1, 1.8);
  task((age) => {
    if (!alive(p)) return false;
    if (age < 6) return true;
    fxMust(dim, "jjk:beam", from, COLOR.ce, 1.6, { dx: dir.x, dy: dir.y, dz: dir.z, len: end.d });
    for (const e of alongLine(p, from, end.at, 1.3)) {
      hurt(p, e, 18);
      fx(dim, "jjk:burst", mid(e), COLOR.ce, 0.9);
    }
    fx(dim, "jjk:burst", end.at, COLOR.ce, 1.2);
    sound(dim, "random.explode", end.at, 0.7, 1.6);
    return false;
  }, 10);
  return true;
}

function drumming(p) {
  const t = aimed(p, 5);
  if (!t) {
    bar(p, "§7No one in reach.");
    return false;
  }
  anim(p, "black_flash");
  const dim = p.dimension;
  hurt(p, t, 22, { pierce: true });
  stun(t, 12);
  const d = V.flat(V.sub(t.location, p.location));
  knock(t, d.x, d.z, 1.2, 0.25);
  // the beat: two rings of shock, one through the body, one behind it
  fx(dim, "jjk:ring", mid(t), COLOR.white, 1.2);
  fx(dim, "jjk:burst", V.add(mid(t), V.mul(d, 1.2)), COLOR.white, 1.1);
  fx(dim, "jjk:streak", mid(t), COLOR.white, 1, { dx: -d.x, dy: 0, dz: -d.z });
  sound(dim, "random.explode", t.location, 0.6, 1.4);
  sound(dim, "mob.ravager.stun", t.location, 1, 1.1);
  shake(dim, t.location, 0.35, 0.3, 10);
  return true;
}

function absoluteMode(p) {
  anim(p, "stance");
  const dim = p.dimension;
  fxMust(dim, "jjk:shell", mid(p), STEEL, 1.2, { radius: 2.5 });
  fxMust(dim, "jjk:pillar", p.location, COLOR.ce, 1.2);
  sound(dim, "random.anvil_use", p.location, 1, 0.6);
  sound(dim, "beacon.activate", p.location, 1, 1.4);
  bar(p, "§bUltimate Mechamaru: §fAbsolute Mode", 50);
  task((age) => {
    if (!alive(p)) return false;
    if (age % 20 === 0) {
      effect(p, "slow_falling", 30, 0);
      effect(p, "resistance", 30, 1);
      if (age < 60) effect(p, "levitation", 12, 0);
    }
    if (age % 4 === 0) fx(p.dimension, "jjk:spark", V.add(p.location, { x: 0, y: 0.2, z: 0 }), COLOR.ce, 0.5);
    if (age % 30 === 15) {
      const near = foes(p, p.location, 20).sort((a, b) => V.dist(a.location, p.location) - V.dist(b.location, p.location)).slice(0, 4);
      const from = V.add(p.location, { x: 0, y: 2.2, z: 0 });
      for (const e of near) {
        const to = mid(e);
        const dir = V.norm(V.sub(to, from));
        fx(p.dimension, "jjk:beam", from, COLOR.ce, 0.8, { dx: dir.x, dy: dir.y, dz: dir.z, len: V.dist(from, to) });
        hurt(p, e, 9);
        fx(p.dimension, "jjk:burst", to, COLOR.fire, 0.8);
      }
      if (near.length) sound(p.dimension, "random.explode", p.location, 0.5, 1.8);
    }
    return age < 240;
  }, 245);
  return true;
}

export const PUPPET = {
  puppet_corpses: { name: "Cursed Corpses", cost: 30, cd: 20, grade: 0, run: corpses, info: "Two cursed corpses fight beside you for 30 s." },
  puppet_ultra_cannon: { name: "Ultra Cannon", cost: 30, cd: 9, grade: 0, run: ultraCannon, info: "A cannon beam: 18 damage along 24 blocks." },
  puppet_drumming: { name: "Gorilla Core: Drumming Beat", cost: 55, cd: 20, grade: 2, run: drumming,
    info: "A blow that goes through any guard: 22 damage (through Infinity), and they stagger." },
  puppet_absolute: { name: "Ultimate Mechamaru: Absolute Mode", cost: 110, cd: 70, grade: 4, run: absoluteMode,
    info: "12 s: you hover and take less damage; every 1.5 s cannon fire hits the 4 nearest enemies (9 each)." },
};
