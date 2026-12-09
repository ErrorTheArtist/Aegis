// Tool Manipulation (Momo Nishimiya's technique) — of no clan. Cursed energy through a tool: her broom.
//   Broom Flight          ride your broom for 8 s, wherever you look (sneak to get off).
//   Wind Scythe           a crescent of wind flies out: 10 damage and a push.
//   Gale Burst            (Grade 2) a blast of wind in front of you: 14 damage, thrown far and lifted.
//   Maximum: Tempest      (Grade 1) a tornado where you look for 8 s: it drags everyone in, 3 damage every half
//                         second, and throws them all out for 18 at the end.

import { V, eye, look, fx, fxMust, sound, task, mid, anim, COLOR, ground, rayEnd, foes, inCone, knock, effect, alive, isPlayer, aimed, shake } from "./core.js";
import { hurt } from "./combat.js";
import { projectile } from "./projectile.js";

const WIND = [0.8, 0.95, 0.9];

function broom(p) {
  if (!isPlayer(p)) return false; // (the cast don't ride brooms)
  anim(p, "stance");
  const dim = p.dimension;
  sound(dim, "mob.phantom.flap", p.location, 1, 1.4);
  fx(dim, "jjk:ring", p.location, WIND, 1);
  task((age) => {
    if (!alive(p)) return false;
    if (age > 6 && p.isSneaking) {
      effect(p, "slow_falling", 60, 0);
      return false;
    }
    if (age % 3 === 0) {
      const d = look(p);
      const up = Math.max(-0.35, Math.min(0.55, d.y * 0.7 + 0.1));
      knock(p, d.x, d.z, 0.85, up);
      effect(p, "slow_falling", 20, 0);
    }
    if (age % 2 === 0) fx(dim, "jjk:streak", V.add(p.location, { x: 0, y: 0.4, z: 0 }), WIND, 0.6, { ...dxyz(look(p)) });
    if (age % 20 === 0) sound(dim, "mob.phantom.flap", p.location, 0.6, 1.5);
    return age < 160;
  }, 165);
  return true;
}
const dxyz = (d) => ({ dx: d.x, dy: d.y, dz: d.z });

function windScythe(p) {
  anim(p, "slash");
  const dim = p.dimension;
  const dir = look(p);
  const from = V.add(eye(p), V.mul(dir, 1));
  projectile(p, {
    from, dir, speed: 1.6, range: 22, radius: 1.6,
    trail: (pos) => fx(dim, "jjk:slash", pos, WIND, 0.9),
    onHit: (at, x) => {
      for (const e of x ? [x] : foes(p, at, 1.8)) {
        hurt(p, e, 10);
        knock(e, dir.x, dir.z, 1.1, 0.3);
      }
      fx(dim, "jjk:burst", at, WIND, 0.8);
    },
  });
  sound(dim, "mob.phantom.swoop", from, 1, 1.6);
  return true;
}

function gale(p) {
  anim(p, "point");
  const dim = p.dimension;
  const dir = look(p);
  const from = V.add(eye(p), V.mul(dir, 1));
  for (let d = 1; d <= 10; d += 2) fx(dim, "jjk:vortex", V.add(from, V.mul(dir, d)), WIND, 0.5 + d * 0.06, { radius: 0.6 + d * 0.15 });
  for (const e of inCone(p, 10, 0.6)) {
    hurt(p, e, 14);
    knock(e, dir.x, dir.z, 2.4, 0.6);
    effect(e, "levitation", 14, 1);
  }
  sound(dim, "mob.enderdragon.flap", from, 1.2, 1.2);
  shake(dim, from, 0.25, 0.3, 10);
  return true;
}

function tempest(p) {
  anim(p, "domain_sign");
  const dim = p.dimension;
  const t = aimed(p, 24);
  const spot = ground(dim, t ? t.location : rayEnd(dim, eye(p), look(p), 20).at, 12);
  sound(dim, "mob.enderdragon.growl", spot, 1, 1.4);
  task((age) => {
    if (!alive(p)) return false;
    if (age % 3 === 0) {
      fx(dim, "jjk:vortex", V.add(spot, { x: 0, y: 1, z: 0 }), WIND, 1.6, { radius: 3 });
      fx(dim, "jjk:vortex", V.add(spot, { x: 0, y: 4, z: 0 }), WIND, 2.2, { radius: 4.5 });
    }
    if (age % 6 === 0) fx(dim, "jjk:debris", spot, COLOR.grey, 1);
    for (const e of foes(p, spot, 9)) {
      const to = V.sub(spot, e.location);
      const d = V.len(to);
      if (age % 4 === 0 && d > 1.5) knock(e, to.x / d, to.z / d, 0.5, 0.18);
      if (age % 10 === 0 && d <= 5) {
        hurt(p, e, 3);
        effect(e, "levitation", 8, 0);
      }
    }
    if (age % 20 === 0) sound(dim, "mob.phantom.flap", spot, 1, 0.6);
    if (age < 160) return true;
    for (const e of foes(p, spot, 7)) {
      hurt(p, e, 18);
      const d = V.flat(V.sub(e.location, spot));
      knock(e, d.x, d.z, 2, 0.9);
    }
    fxMust(dim, "jjk:burst", V.add(spot, { x: 0, y: 2, z: 0 }), WIND, 2.4);
    fxMust(dim, "jjk:ring", spot, WIND, 3);
    sound(dim, "random.explode", spot, 1, 1.2);
    shake(dim, spot, 0.4, 0.4, 16);
    return false;
  }, 165);
  return true;
}

export const TOOL = {
  tool_broom: { name: "Broom Flight", cost: 25, cd: 16, grade: 0, run: broom, info: "Fly for 8 s wherever you look. Sneak to get off (you float down)." },
  tool_wind_scythe: { name: "Wind Scythe", cost: 20, cd: 6, grade: 0, run: windScythe, info: "A crescent of wind: 10 damage and a push (22 blocks)." },
  tool_gale: { name: "Gale Burst", cost: 50, cd: 18, grade: 2, run: gale, info: "A blast of wind (10 blocks): 14 damage, and they're thrown far and lifted." },
  tool_tempest: { name: "Maximum: Tempest", cost: 110, cd: 70, grade: 4, run: tempest,
    info: "A tornado where you look, 8 s: it drags enemies in, 3 damage every ½ s, and throws them out for 18." },
};
