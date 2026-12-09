// Construction (Mai Zen'in's technique) — the Zen'in clan's. You make matter out of nothing, at a price.
//   Constructed Bullet      a revolver round made on the spot: 15 damage, wherever you aim (40 blocks).
//   Barrier Plate           a plate of made matter: 8 extra health for 20 s, and a moment of toughness.
//   Six-Shot Barrage        (Grade 2) six rounds in a second: 8 each, at whoever you aim at.
//   Last Construction       (Grade 1) everything you have left: it costs a third of your health. You make one perfect
//                           blade and cut — 40 damage through Infinity — then hold it: Strength II for 20 s.

import { V, eye, look, fx, fxMust, sound, task, mid, anim, COLOR, aimed, effect, alive, health, bar, rayEnd, shake } from "./core.js";
import { hurt } from "./combat.js";
import { alongLine } from "./projectile.js";

const BRASS = [0.95, 0.75, 0.35];

// The first enemy along your aim (or the wall), as a hit-scan shot.
function shoot(p, dmg, width = 0.9) {
  const dim = p.dimension;
  const from = V.add(eye(p), V.mul(look(p), 0.6));
  const dir = look(p);
  const end = rayEnd(dim, from, dir, 40);
  const hits = alongLine(p, from, end.at, width).sort((a, b) => V.dist(mid(a), from) - V.dist(mid(b), from));
  const t = hits[0];
  const at = t ? mid(t) : end.at;
  fx(dim, "jjk:beam", from, BRASS, 0.35, { dx: dir.x, dy: dir.y, dz: dir.z, len: V.dist(from, at) });
  fx(dim, "jjk:spark", from, BRASS, 0.5);
  if (t) {
    hurt(p, t, dmg);
    fx(dim, "jjk:blood", at, COLOR.blood, 0.5);
  } else fx(dim, "jjk:debris", at, COLOR.grey, 0.4);
  sound(dim, "random.explode", from, 0.3, 2);
  return t;
}

function bullet(p) {
  anim(p, "point");
  fx(p.dimension, "jjk:glyph", V.add(eye(p), V.mul(look(p), 0.8)), BRASS, 0.5);
  shoot(p, 15);
  return true;
}

function plate(p) {
  anim(p, "stance");
  effect(p, "absorption", 400, 1);
  effect(p, "resistance", 80, 0);
  fx(p.dimension, "jjk:shell", mid(p), BRASS, 0.9, { radius: 1.4 });
  fx(p.dimension, "jjk:glyph", mid(p), BRASS, 0.8);
  sound(p.dimension, "random.anvil_land", p.location, 0.5, 1.6);
  return true;
}

function barrage(p) {
  anim(p, "point");
  let n = 0;
  task((age) => {
    if (!alive(p)) return false;
    if (age % 3 !== 0) return true;
    const t = aimed(p, 40);
    if (t) {
      try {
        p.teleport(p.location, { facingLocation: mid(t) });
      } catch {
        /* ignore */
      }
    }
    shoot(p, 8, 1.1);
    return ++n < 6;
  }, 22);
  return true;
}

function lastConstruction(p) {
  const h = health(p);
  if (!h || h.currentValue <= 9) {
    bar(p, "§cYou haven't the life left to construct anything.");
    return false;
  }
  const t = aimed(p, 6);
  if (!t) {
    bar(p, "§7No one in reach.");
    return false;
  }
  h.setCurrentValue(Math.max(1, h.currentValue - h.currentValue / 3));
  anim(p, "tool_spin");
  const dim = p.dimension;
  fxMust(dim, "jjk:pillar", p.location, BRASS, 1.4);
  fxMust(dim, "jjk:glyph", mid(p), COLOR.white, 1.4);
  hurt(p, t, 40, { pierce: true });
  fxMust(dim, "jjk:slash", mid(t), COLOR.white, 2);
  fx(dim, "jjk:slash", mid(t), BRASS, 1.4);
  fx(dim, "jjk:blood", mid(t), COLOR.blood, 1);
  effect(p, "strength", 400, 1);
  sound(dim, "item.trident.hit", t.location, 1, 0.5);
  sound(dim, "beacon.deactivate", p.location, 1, 0.8);
  shake(dim, t.location, 0.4, 0.4, 12);
  bar(p, "§6Last Construction §7— the blade is yours for 20 s", 50);
  return true;
}

export const CONSTRUCTION = {
  construct_bullet: { name: "Constructed Bullet", cost: 20, cd: 5, grade: 0, run: bullet, info: "A revolver round made on the spot: 15 damage where you aim (40 blocks)." },
  construct_plate: { name: "Barrier Plate", cost: 30, cd: 25, grade: 0, run: plate, info: "8 extra health for 20 s, and Resistance for 4 s." },
  construct_barrage: { name: "Six-Shot Barrage", cost: 55, cd: 18, grade: 2, run: barrage, info: "Six rounds in a second at whoever you aim at: 8 each." },
  construct_last_creation: { name: "Last Construction", cost: 100, cd: 120, grade: 4, run: lastConstruction,
    info: "Costs a third of your health: a perfect blade — 40 damage through Infinity — then Strength II for 20 s." },
};
