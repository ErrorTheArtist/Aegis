// Sound Amplification — of no clan. Your cursed energy rides on sound: you raise a voice, a clap or a note until it
// becomes a weapon.
//   Sonic Riff          a wave of sound in front of you (10 blocks): 8 damage, a push, and their heads spin.
//   Feedback Loop       a ring of noise around you (6 blocks): 6 damage, and everyone in it is stunned for half a
//                       second, deafened and slowed.
//   Resonant Burst      (Grade 2) a note set ringing where you look — it bursts a beat later: 16 damage within 5
//                       blocks, and a 1 s stun.
//   Maximum: Encore     (Grade 1) four pulses, each louder than the last (6, 8, 10, 14), within 10 blocks of you.

import { V, eye, look, fx, fxMust, sound, task, mid, anim, COLOR, ground, rayEnd, foes, inCone, knock, effect, alive, aimed, shake } from "./core.js";
import { hurt, stun } from "./combat.js";

const SOUND = [0.95, 0.6, 1];

function riff(p) {
  anim(p, "shout");
  const dim = p.dimension;
  const dir = look(p);
  const from = V.add(eye(p), V.mul(dir, 0.8));
  for (let d = 1.5; d <= 10; d += 2.5) fx(dim, "jjk:ring", V.add(from, V.mul(dir, d)), SOUND, 0.4 + d * 0.09);
  for (const e of inCone(p, 10, 0.65)) {
    hurt(p, e, 8);
    knock(e, dir.x, dir.z, 1, 0.25);
    effect(e, "nausea", 80, 0);
  }
  sound(dim, "note.pling", from, 1.4, 0.5);
  sound(dim, "mob.warden.sonic_boom", from, 0.4, 1.8);
  return true;
}

function feedback(p) {
  anim(p, "clap");
  const dim = p.dimension;
  fx(dim, "jjk:ring", p.location, SOUND, 2);
  fx(dim, "jjk:shell", mid(p), SOUND, 0.8, { radius: 6 });
  for (const e of foes(p, p.location, 6)) {
    hurt(p, e, 6);
    stun(e, 10);
    effect(e, "slowness", 80, 1);
    effect(e, "nausea", 100, 0);
  }
  sound(dim, "note.bass", p.location, 1.5, 0.5);
  sound(dim, "random.explode", p.location, 0.4, 2);
  return true;
}

function resonant(p) {
  anim(p, "point");
  const dim = p.dimension;
  const t = aimed(p, 24);
  const spot = t ? mid(t) : V.add(ground(dim, rayEnd(dim, eye(p), look(p), 20).at, 8), { x: 0, y: 1, z: 0 });
  sound(dim, "note.bell", spot, 1.5, 1.4);
  task((age) => {
    if (age % 4 === 0) fx(dim, "jjk:implode", spot, SOUND, 0.7, { radius: 2.5 - age / 10 });
    if (age < 16) return true;
    for (const e of foes(p, spot, 5)) {
      hurt(p, e, 16);
      stun(e, 20);
      const d = V.flat(V.sub(e.location, spot));
      knock(e, d.x, d.z, 1.2, 0.3);
    }
    fxMust(dim, "jjk:burst", spot, SOUND, 1.8);
    fx(dim, "jjk:ring", spot, SOUND, 2.4);
    sound(dim, "random.explode", spot, 1, 1.4);
    sound(dim, "note.pling", spot, 1.5, 2);
    shake(dim, spot, 0.3, 0.3, 12);
    return false;
  }, 20);
  return true;
}

function encore(p) {
  anim(p, "shout");
  const dim = p.dimension;
  const hits = [6, 8, 10, 14];
  let n = 0;
  task((age) => {
    if (!alive(p)) return false;
    if (age % 15 !== 0) return true;
    const dmg = hits[n];
    fxMust(dim, "jjk:ring", p.location, SOUND, 1.5 + n);
    fx(dim, "jjk:shell", mid(p), SOUND, 0.8 + n * 0.2, { radius: 4 + n * 2 });
    for (const e of foes(p, p.location, 10)) {
      hurt(p, e, dmg);
      const d = V.flat(V.sub(e.location, p.location));
      knock(e, d.x, d.z, 0.6 + n * 0.3, 0.2);
      if (n === 3) stun(e, 20);
    }
    sound(dim, n === 3 ? "mob.warden.sonic_boom" : "note.bass", p.location, 1.5, 0.6 + n * 0.25);
    shake(dim, p.location, 0.15 + n * 0.1, 0.3, 14);
    return ++n < 4;
  }, 50);
  return true;
}

export const SOUND_AMP = {
  sound_riff: { name: "Sonic Riff", cost: 20, cd: 6, grade: 0, run: riff, info: "A wave of sound (10 blocks): 8 damage, a push and nausea." },
  sound_feedback: { name: "Feedback Loop", cost: 25, cd: 12, grade: 0, run: feedback, info: "A ring of noise (6 blocks): 6 damage, a short stun, slowness." },
  sound_resonant: { name: "Resonant Burst", cost: 55, cd: 20, grade: 2, run: resonant, info: "A note bursts where you look: 16 damage within 5 blocks, 1 s stun." },
  sound_encore: { name: "Maximum: Encore", cost: 110, cd: 70, grade: 4, run: encore,
    info: "Four pulses within 10 blocks, each louder: 6, 8, 10 and 14 damage; the last stuns." },
};
