// Brain Transplant (Kenjaku's technique) — of no clan, and the rarest of them. You move from body to body, and keep
// the techniques of the bodies you've worn.
//   Anti-Gravity System    (a borrowed body's technique) everything in front of you (10 blocks) is thrown away and
//                          lifted: 8 damage.
//   Borrowed Body          for 60 s a spare body waits: the first blow that leaves you at a fifth of your health or
//                          less, you move into it — full health, and a moment untouchable. Once.
//   Gravity Crush          (Grade 2) gravity crushes the spot you look at (radius 5): 20 damage, and they're pinned
//                          (Slowness V for 3 s).
//   Womb Profusion         (Grade 1) Domain Expansion: a womb of curses. 3 damage a second; every 1.5 s a curse is
//                          born and strikes someone inside (10), and everyone is drawn towards its centre.

import { world } from "@minecraft/server";
import { V, eye, look, fx, fxMust, sound, task, mid, anim, COLOR, foes, inCone, knock, effect, alive, isPlayer, health, aimed, ground, rayEnd, shake, title, bar } from "./core.js";
import { hurt } from "./combat.js";
import { expand, registerDomain } from "./domains.js";
import { mark, marked, unmark } from "./summon.js";

const BRAIN = [0.86, 0.45, 0.62];
const GRAV = [0.55, 0.45, 0.95];

function antiGravity(p) {
  anim(p, "point");
  const dim = p.dimension;
  const dir = look(p);
  const from = V.add(eye(p), V.mul(dir, 0.8));
  for (let d = 2; d <= 10; d += 2.5) fx(dim, "jjk:implode", V.add(from, V.mul(dir, d)), GRAV, 0.6, { radius: 1.2 });
  for (const e of inCone(p, 10, 0.6)) {
    hurt(p, e, 8);
    knock(e, dir.x, dir.z, 1.8, 0.4);
    effect(e, "levitation", 20, 2);
  }
  sound(dim, "mob.shulker.shoot", from, 1, 0.6);
  return true;
}

function borrowed(p) {
  if (marked(p, "borrowed")) {
    bar(p, "§7A spare body is already waiting.");
    return false;
  }
  anim(p, "heal");
  mark(p, "borrowed", 1200);
  fx(p.dimension, "jjk:shell", mid(p), BRAIN, 0.8, { radius: 1.5 });
  sound(p.dimension, "mob.zombie.unfect", p.location, 0.6, 1.6);
  bar(p, "§dBorrowed Body: §fa spare body waits for 60 s", 40);
  return true;
}

function crush(p) {
  anim(p, "domain_sign");
  const dim = p.dimension;
  const t = aimed(p, 24);
  const spot = ground(dim, t ? t.location : rayEnd(dim, eye(p), look(p), 20).at, 10);
  sound(dim, "mob.wither.shoot", spot, 1, 0.5);
  task((age) => {
    if (age % 3 === 0) fx(dim, "jjk:implode", V.add(spot, { x: 0, y: 1.5, z: 0 }), GRAV, 1.2, { radius: 5 - age / 3 });
    if (age < 12) return true;
    for (const e of foes(p, spot, 5)) {
      hurt(p, e, 20);
      effect(e, "slowness", 60, 4);
      knock(e, 0, 0, 0, -1.2);
    }
    fxMust(dim, "jjk:ring", spot, GRAV, 2.6);
    fx(dim, "jjk:debris", spot, COLOR.grey, 1.6);
    sound(dim, "random.explode", spot, 1.2, 0.6);
    shake(dim, spot, 0.4, 0.4, 16);
    return false;
  }, 14);
  return true;
}

registerDomain("womb", { name: "Womb Profusion", tech: "brain_transplant", radius: 12, ticks: 180, color: BRAIN, dome: "womb" },
  (d, victims, every, k) => {
    if (every(20)) for (const e of victims) hurt(d.caster, e, 3 * k, { sure: true });
    if (every(10)) {
      for (const e of victims) {
        const to = V.sub(d.center, e.location);
        const l = Math.hypot(to.x, to.z);
        if (l > 2) knock(e, to.x / l, to.z / l, 0.35, 0.05);
      }
    }
    if (every(30) && victims.length) {
      const e = victims[Math.floor(Math.random() * victims.length)];
      hurt(d.caster, e, 10 * k, { sure: true });
      fx(d.dim, "jjk:vortex", mid(e), BRAIN, 1, { radius: 1.5 });
      fx(d.dim, "jjk:blood", mid(e), COLOR.blood, 0.8);
      sound(d.dim, "mob.zombie.say", e.location, 1, 0.5);
    }
    if (every(12)) {
      const a = Math.random() * Math.PI * 2;
      const r = Math.random() * d.def.radius;
      fx(d.dim, "jjk:smoke", { x: d.center.x + Math.cos(a) * r, y: d.center.y + 0.3, z: d.center.z + Math.sin(a) * r }, BRAIN, 0.8);
    }
  });

export const BRAIN_TRANSPLANT = {
  brain_anti_gravity: { name: "Anti-Gravity System", cost: 25, cd: 9, grade: 0, run: antiGravity,
    info: "Everything in front of you (10 blocks) is thrown away and lifted: 8 damage." },
  brain_borrowed: { name: "Borrowed Body", cost: 40, cd: 120, grade: 0, run: borrowed,
    info: "60 s: the first blow that leaves you at 20% health or less, you move into a spare body — full health. Once." },
  brain_gravity_crush: { name: "Gravity Crush", cost: 60, cd: 22, grade: 2, run: crush,
    info: "Gravity crushes where you look (radius 5): 20 damage, pinned 3 s." },
  womb_profusion: { name: "Domain Expansion: Womb Profusion", cost: "domain", cd: 90, grade: 4, run: (p) => expand(p, "womb"),
    info: "Radius 12, 9 s: 3 damage a second, a newborn curse strikes someone every 1.5 s (10), and everyone is drawn in." },
};

export function initBrain() {
  world.afterEvents.entityHurt.subscribe(({ hurtEntity }) => {
    try {
      if (!isPlayer(hurtEntity) || !marked(hurtEntity, "borrowed")) return;
      const h = health(hurtEntity);
      if (!h || h.currentValue <= 0 || h.currentValue > h.effectiveMax * 0.2) return;
      unmark(hurtEntity, "borrowed");
      h.setCurrentValue(h.effectiveMax);
      effect(hurtEntity, "resistance", 60, 4);
      fxMust(hurtEntity.dimension, "jjk:shell", mid(hurtEntity), BRAIN, 1.2, { radius: 2 });
      fx(hurtEntity.dimension, "jjk:smoke", hurtEntity.location, COLOR.dark, 1.4);
      sound(hurtEntity.dimension, "random.totem", hurtEntity.location, 0.6, 0.6);
      title(hurtEntity, "§d§lBORROWED BODY", "§7You moved into your spare body", 20);
    } catch {
      /* ignore */
    }
  });
  // (old marks are swept by summon.js)
}
