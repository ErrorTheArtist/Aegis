// Rot Technique (Eso's and Kechizu's, the Death Paintings) — of no clan, and a disaster a Cursed Spirit can awaken.
// Your blood rots whatever it touches: everyone it marks keeps rotting for 8 s.
//   Rotting Blood       a spray of blood in front of you (7 blocks): 6 damage, and they rot.
//   Wing King           blood darts from your wings at whoever you aim at: five of 5, and they rot.
//   Decay               (Grade 2) everything rotting within 20 blocks decays at once: 14 damage and Wither II; anyone
//                       near you who wasn't rotting takes 8.
//   Maximum: Corrosion  (Grade 1) a pool of rot (radius 8) for 8 s: everyone in it rots, and its bite grows every
//                       second (2, 3, 4…).

import { V, eye, look, fx, fxMust, sound, task, mid, anim, COLOR, aimed, foes, inCone, effect, alive, valid, shake } from "./core.js";
import { hurt } from "./combat.js";
import { projectile } from "./projectile.js";
import { mark, marked } from "./summon.js";

const ROT = [0.45, 0.62, 0.2];

export function rot(e, secs = 8) {
  mark(e, "rot", secs * 20);
  effect(e, "poison", secs * 20, 0);
  fx(e.dimension, "jjk:smoke", mid(e), ROT, 0.6);
}
export const rotting = (e) => marked(e, "rot");

function blood(p) {
  anim(p, "blood");
  const dim = p.dimension;
  const from = V.add(eye(p), V.mul(look(p), 0.8));
  for (let d = 1; d <= 7; d += 1.5) fx(dim, "jjk:blood", V.add(from, V.mul(look(p), d)), COLOR.blood, 0.6 + d * 0.08);
  fx(dim, "jjk:smoke", V.add(from, V.mul(look(p), 4)), ROT, 1);
  for (const e of inCone(p, 7, 0.6)) {
    hurt(p, e, 6);
    rot(e);
  }
  sound(dim, "mob.slime.big", from, 1, 0.6);
  return true;
}

function wingKing(p) {
  anim(p, "point");
  const dim = p.dimension;
  const t = aimed(p, 30);
  const base = V.add(eye(p), { x: 0, y: 0.4, z: 0 });
  let n = 0;
  task((age) => {
    if (!alive(p)) return false;
    if (age % 3 !== 0) return true;
    const f = V.flat(look(p));
    const off = { x: -f.z * (n % 2 ? 1 : -1) * 0.9, y: 0.2 * (n % 3), z: f.x * (n % 2 ? 1 : -1) * 0.9 };
    const from = V.add(base, off);
    const dir = t && valid(t) ? V.norm(V.sub(mid(t), from)) : look(p);
    projectile(p, {
      from, dir, speed: 1.8, range: 30, radius: 1,
      trail: (pos) => fx(dim, "jjk:orb", pos, COLOR.blood, 0.35),
      onHit: (at, x) => {
        if (x) {
          hurt(p, x, 5);
          rot(x);
          effect(x, "wither", 60, 0);
        }
        fx(dim, "jjk:blood", at, COLOR.blood, 0.5);
      },
    });
    sound(dim, "mob.phantom.swoop", from, 0.6, 1.8);
    return ++n < 5;
  }, 20);
  return true;
}

function decay(p) {
  anim(p, "domain_sign");
  const dim = p.dimension;
  for (const e of foes(p, p.location, 20)) {
    if (rotting(e)) {
      hurt(p, e, 14);
      effect(e, "wither", 120, 1);
      fx(dim, "jjk:burst", mid(e), ROT, 1);
      fx(dim, "jjk:blood", mid(e), COLOR.blood, 0.8);
    } else if (V.dist(e.location, p.location) <= 6) {
      hurt(p, e, 8);
      rot(e, 5);
    }
  }
  fx(dim, "jjk:ring", p.location, ROT, 2.4);
  sound(dim, "mob.zombie.unfect", p.location, 1, 0.6);
  return true;
}

function corrosion(p) {
  anim(p, "blood");
  const dim = p.dimension;
  const spot = { ...p.location };
  fxMust(dim, "jjk:ring", spot, ROT, 3);
  fxMust(dim, "jjk:shell", V.add(spot, { x: 0, y: 0.5, z: 0 }), ROT, 1.2, { radius: 8 });
  sound(dim, "mob.wither.ambient", spot, 1, 0.5);
  shake(dim, spot, 0.25, 0.4, 14);
  task((age) => {
    if (!alive(p)) return false;
    if (age % 8 === 0) {
      const a = Math.random() * Math.PI * 2;
      const r = Math.random() * 8;
      fx(dim, "jjk:smoke", { x: spot.x + Math.cos(a) * r, y: spot.y + 0.2, z: spot.z + Math.sin(a) * r }, ROT, 1);
      fx(dim, "jjk:blood", { x: spot.x - Math.cos(a) * r * 0.6, y: spot.y + 0.1, z: spot.z - Math.sin(a) * r * 0.6 }, COLOR.blood, 0.7);
    }
    if (age % 20 === 0) {
      const bite = 2 + age / 20;
      for (const e of foes(p, spot, 8)) {
        hurt(p, e, bite);
        rot(e, 3);
      }
      fx(dim, "jjk:ring", spot, ROT, 2.6);
    }
    return age < 160;
  }, 165);
  return true;
}

export const ROT_TECH = {
  rot_blood: { name: "Rotting Blood", cost: 20, cd: 7, grade: 0, run: blood, info: "A spray of blood (7 blocks): 6 damage, and they rot for 8 s (poison)." },
  rot_wing_king: { name: "Wing King", cost: 30, cd: 11, grade: 0, run: wingKing, info: "Five blood darts at who you aim at: 5 each, rot and wither." },
  rot_decay: { name: "Decay", cost: 55, cd: 22, grade: 2, run: decay,
    info: "Everyone rotting within 20 blocks decays: 14 damage and Wither II. Anyone near you who wasn't rotting: 8." },
  rot_corrosion: { name: "Maximum: Corrosion", cost: 110, cd: 70, grade: 4, run: corrosion,
    info: "A pool of rot (radius 8) for 8 s: everyone in it rots, and its bite grows each second (2, 3, 4… 9)." },
};
