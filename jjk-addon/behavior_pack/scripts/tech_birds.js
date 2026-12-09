// Black Bird Manipulation (Mei Mei's technique) — of no clan. You command crows and see through their eyes.
//   Crows                   three crows fly at the nearest enemies (20 blocks) and peck: 6 damage each, twice.
//   Crow's Eye              for 15 s you see through your crows: enemies within 32 blocks are marked, and your
//                           techniques and blows hit marked enemies 25% harder. You see in the dark.
//   Bird Strike             (Grade 2) a binding vow forces a crow to dive with everything it has: 30 damage that
//                           ignores Infinity, and a burst around it. The crow doesn't come back.
//   Maximum: Murder of Crows (Grade 1) a flock of crows (16 blocks) for 6 s: every second 4 damage, slowness and
//                           blindness to everyone in it, then they all dive (12 each).

import { V, eye, look, fx, fxMust, sound, task, mid, anim, COLOR, foes, effect, alive, valid, aimed, rayEnd, shake } from "./core.js";
import { hurt, dmgHooks } from "./combat.js";
import { fly, mark, marked } from "./summon.js";

const CROW = [0.08, 0.07, 0.1];

function crows(p) {
  const near = foes(p, p.location, 20).sort((a, b) => V.dist(a.location, p.location) - V.dist(b.location, p.location)).slice(0, 3);
  if (!near.length) {
    fx(p.dimension, "jjk:smoke", V.add(p.location, { x: 0, y: 2, z: 0 }), CROW, 0.8);
    return false;
  }
  anim(p, "point");
  const dim = p.dimension;
  const from = V.add(eye(p), { x: 0, y: 0.8, z: 0 });
  near.forEach((t, i) => {
    let hits = 0;
    const go = (a) => fly(dim, "jjk:crow", undefined, a, mid(t), 10 + i * 2, {
      arc: 1.2,
      trail: (pos, age) => age % 2 === 0 && fx(dim, "jjk:feather", pos, CROW, 0.4),
      onArrive: () => {
        if (!valid(t)) return;
        hurt(p, t, 6);
        fx(dim, "jjk:feather", mid(t), CROW, 0.8);
        sound(dim, "mob.parrot.hurt", mid(t), 0.6, 0.6);
        if (++hits < 2) go(V.add(mid(t), { x: 1.5, y: 1.5, z: 0 }));
      },
    });
    go(from);
  });
  sound(dim, "mob.parrot.fly", from, 1, 0.6);
  return true;
}

function crowEye(p) {
  anim(p, "point");
  const dim = p.dimension;
  effect(p, "night_vision", 340, 0);
  mark(p, "crow_eye", 300);
  sound(dim, "mob.parrot.idle", p.location, 1, 0.5);
  fx(dim, "jjk:feather", V.add(p.location, { x: 0, y: 2, z: 0 }), CROW, 1.2);
  task((age) => {
    if (!alive(p) || !marked(p, "crow_eye")) return false;
    if (age % 20 === 0) {
      for (const e of foes(p, p.location, 32)) {
        mark(e, `crow_${p.id}`, 30);
        fx(e.dimension, "jjk:feather", V.add(e.location, { x: 0, y: 2.4, z: 0 }), CROW, 0.5);
      }
    }
    return true;
  }, 305);
  return true;
}
// +25% from the crows' master to whoever their eyes are on
dmgHooks.push((caster, target) => (marked(target, `crow_${caster?.id}`) ? 1.25 : 1));

function birdDive(p) {
  anim(p, "point");
  const dim = p.dimension;
  const t = aimed(p, 32);
  const from = V.add(eye(p), { x: 0, y: 2.5, z: 0 });
  const to = t ? mid(t) : rayEnd(dim, eye(p), look(p), 30).at;
  sound(dim, "mob.phantom.swoop", from, 1.2, 1.5);
  fly(dim, "jjk:crow", "jjk:as_strike", from, to, Math.max(6, Math.round(V.dist(from, to) / 2.2)), {
    linear: true,
    trail: (pos) => {
      fx(dim, "jjk:streak", pos, COLOR.gold, 0.6, { dx: to.x - from.x, dy: to.y - from.y, dz: to.z - from.z });
      fx(dim, "jjk:feather", pos, CROW, 0.4);
    },
    onArrive: (at) => {
      if (t && valid(t)) hurt(p, t, 30, { pierce: true });
      for (const e of foes(p, at, 3.5)) if (!t || e.id !== t.id) hurt(p, e, 12);
      fxMust(dim, "jjk:burst", at, COLOR.dark, 1.8);
      fx(dim, "jjk:spark", at, COLOR.gold, 1.2);
      fx(dim, "jjk:feather", at, CROW, 1.4);
      sound(dim, "random.explode", at, 1, 1.2);
      shake(dim, at, 0.3, 0.3, 12);
    },
  });
  return true;
}

function murder(p) {
  anim(p, "domain_sign");
  const dim = p.dimension;
  const spot = { ...p.location };
  fxMust(dim, "jjk:feather", V.add(spot, { x: 0, y: 3, z: 0 }), CROW, 2.5);
  sound(dim, "mob.parrot.fly", spot, 1.5, 0.5);
  task((age) => {
    if (!alive(p)) return false;
    if (age % 3 === 0) {
      const a = (age / 6) % (Math.PI * 2);
      for (let i = 0; i < 3; i++) {
        const r = 4 + i * 5;
        const b = a * (i % 2 ? -1 : 1) + i;
        fx(dim, "jjk:feather", { x: spot.x + Math.cos(b) * r, y: spot.y + 2 + i, z: spot.z + Math.sin(b) * r }, CROW, 0.9);
      }
    }
    if (age % 20 === 0 && age < 120) {
      for (const e of foes(p, spot, 16)) {
        hurt(p, e, 4);
        effect(e, "slowness", 30, 1);
        effect(e, "blindness", 40, 0);
      }
      sound(dim, "mob.parrot.hurt", spot, 1, 0.5);
    }
    if (age < 120) return true;
    for (const e of foes(p, spot, 16)) {
      hurt(p, e, 12);
      fx(dim, "jjk:feather", mid(e), CROW, 1);
      fx(dim, "jjk:burst", mid(e), COLOR.dark, 0.9);
    }
    sound(dim, "random.explode", spot, 1, 1);
    shake(dim, spot, 0.35, 0.4, 18);
    return false;
  }, 125);
  return true;
}

export const BLACK_BIRD = {
  bird_crows: { name: "Crows", cost: 25, cd: 10, grade: 0, run: crows, info: "Three crows peck the nearest enemies (20 blocks): 6 damage, twice each." },
  bird_eye: { name: "Crow's Eye", cost: 20, cd: 25, grade: 0, run: crowEye,
    info: "15 s: enemies within 32 blocks are marked and take +25% from you; you see in the dark." },
  bird_dive: { name: "Bird Strike", cost: 55, cd: 20, grade: 2, run: birdDive,
    info: "A crow dives with everything it has: 30 damage (through Infinity) and 12 to anyone near." },
  bird_murder: { name: "Maximum: Murder of Crows", cost: 110, cd: 70, grade: 4, run: murder,
    info: "A flock (16 blocks), 6 s: 4 damage a second, slowness, blindness — then they all dive (12)." },
};
