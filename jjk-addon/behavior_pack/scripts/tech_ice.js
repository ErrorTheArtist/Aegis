// Ice Formation (Uraume's technique) — the Fujiwara clan's. Cold that served the King of Curses a thousand years ago.
//   Frost Calm             a freezing breath (9 blocks): 6 damage, and they're slowed to a crawl for 3 s.
//   Ice Fall               spikes of ice burst from the ground in a line (14 blocks): 9 damage, thrown up.
//   Icefall Spears         (Grade 2) five spears of ice at whoever you aim at: 7 each; the fifth freezes them solid
//                          (1.5 s).
//   Maximum: Absolute Zero (Grade 1) everything within 10 blocks freezes solid for 3 s (20 damage), then the ice
//                          shatters (10 more).

import { V, eye, look, fx, fxMust, sound, task, mid, anim, COLOR, foes, inCone, knock, effect, alive, valid, aimed, ground, shake } from "./core.js";
import { hurt, stun } from "./combat.js";
import { projectile } from "./projectile.js";

const ICE = [0.7, 0.92, 1];

export function freeze(e, ticks) {
  stun(e, ticks);
  try {
    e.extinguishFire?.();
  } catch {
    /* ignore */
  }
  fx(e.dimension, "jjk:frost", mid(e), ICE, 0.9);
  fx(e.dimension, "jjk:shard", e.location, ICE, 0.8);
}

function frostCalm(p) {
  anim(p, "shout");
  const dim = p.dimension;
  const dir = look(p);
  const from = V.add(eye(p), V.mul(dir, 0.8));
  for (let d = 1; d <= 9; d += 2) fx(dim, "jjk:frost", V.add(from, V.mul(dir, d)), ICE, 0.5 + d * 0.08);
  for (const e of inCone(p, 9, 0.6)) {
    hurt(p, e, 6);
    effect(e, "slowness", 60, 3);
    fx(dim, "jjk:frost", mid(e), ICE, 0.7);
  }
  sound(dim, "random.glass", from, 0.8, 1.6);
  sound(dim, "mob.polarbear.warning", from, 0.5, 1.8);
  return true;
}

function iceFall(p) {
  anim(p, "point");
  const dim = p.dimension;
  const dir = V.flat(look(p));
  let d = 1;
  const hit = new Set();
  task(() => {
    if (!alive(p)) return false;
    const at = ground(dim, V.add(p.location, V.mul(dir, d)), 6);
    fx(dim, "jjk:shard", at, ICE, 1.1);
    for (const e of foes(p, at, 1.8)) {
      if (hit.has(e.id)) continue;
      hit.add(e.id);
      hurt(p, e, 9);
      knock(e, dir.x, dir.z, 0.4, 0.7);
    }
    if (d % 4 === 1) sound(dim, "random.glass", at, 0.6, 0.8);
    d += 1.4;
    return d <= 14;
  }, 14);
  return true;
}

function spears(p) {
  anim(p, "point");
  const dim = p.dimension;
  const t = aimed(p, 30);
  let n = 0;
  task((age) => {
    if (!alive(p)) return false;
    if (age % 4 !== 0) return true;
    const last = n === 4;
    const f = V.flat(look(p));
    const from = V.add(eye(p), { x: -f.z * (n - 2) * 0.5, y: 0.6, z: f.x * (n - 2) * 0.5 });
    const dir = t && valid(t) ? V.norm(V.sub(mid(t), from)) : look(p);
    projectile(p, {
      from, dir, speed: 1.9, range: 30, radius: 1,
      trail: (pos) => fx(dim, "jjk:shard", pos, ICE, 0.35),
      onHit: (at, x) => {
        if (x) {
          hurt(p, x, 7);
          if (last) freeze(x, 30);
        }
        fx(dim, "jjk:frost", at, ICE, 0.6);
      },
    });
    sound(dim, "random.bow", from, 0.8, 1.6);
    return ++n < 5;
  }, 24);
  return true;
}

function absoluteZero(p) {
  anim(p, "domain_sign");
  const dim = p.dimension;
  const spot = { ...p.location };
  const caught = foes(p, spot, 10);
  for (const e of caught) {
    hurt(p, e, 20);
    freeze(e, 60);
  }
  fxMust(dim, "jjk:frost", V.add(spot, { x: 0, y: 1, z: 0 }), ICE, 2.6);
  fxMust(dim, "jjk:ring", spot, ICE, 3.3);
  fx(dim, "jjk:shell", V.add(spot, { x: 0, y: 1, z: 0 }), ICE, 1.2, { radius: 10 });
  sound(dim, "random.glass", spot, 1.5, 0.5);
  shake(dim, spot, 0.3, 0.4, 16);
  task((age) => {
    if (age < 60) {
      if (age % 10 === 0) for (const e of caught) if (valid(e)) fx(dim, "jjk:frost", mid(e), ICE, 0.8);
      return true;
    }
    for (const e of caught) {
      if (!valid(e)) continue;
      hurt(p, e, 10);
      fx(dim, "jjk:shard", mid(e), ICE, 1.2);
    }
    sound(dim, "random.glass", spot, 1.5, 1.4);
    return false;
  }, 62);
  return true;
}

export const ICE_FORMATION = {
  ice_frost_calm: { name: "Frost Calm", cost: 20, cd: 7, grade: 0, run: frostCalm, info: "A freezing breath (9 blocks): 6 damage and Slowness IV for 3 s." },
  ice_fall: { name: "Ice Fall", cost: 25, cd: 8, grade: 0, run: iceFall, info: "Ice spikes burst in a line (14 blocks): 9 damage, thrown up." },
  ice_spears: { name: "Icefall Spears", cost: 55, cd: 18, grade: 2, run: spears, info: "Five ice spears at who you aim at: 7 each; the last freezes them 1.5 s." },
  ice_absolute: { name: "Maximum: Absolute Zero", cost: 110, cd: 70, grade: 4, run: absoluteZero,
    info: "Everything within 10 blocks freezes 3 s (20 damage), then shatters (10 more)." },
};
