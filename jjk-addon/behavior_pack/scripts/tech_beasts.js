// Auspicious Beasts Summon (Takuma Ino's technique) — the Abe clan's. Four sacred beasts, called through a mask.
//   Kaichi             the horned beast charges along your gaze (14 blocks): 10 damage and a push.
//   Reiki              the black tortoise guards you: 8 extra health for 15 s, 6 health back, and the water around
//                      you slows enemies (6 blocks).
//   Kirin              (Grade 2) the kirin floods you with painkilling brain chemicals: 15 s of Strength, Speed II
//                      and Regeneration, and slowness can't hold you.
//   Maximum: Ryu       (Grade 1) the dragon falls from the sky along your gaze: 30 damage to everyone in a 30-block
//                      line, and a wave of water.

import { world, system } from "@minecraft/server";
import { V, look, fx, fxMust, sound, mid, anim, COLOR, foes, knock, effect, alive, health, rayEnd, shake, bar, clearEffect } from "./core.js";
import { hurt } from "./combat.js";
import { alongLine } from "./projectile.js";
import { fly, mark, marked } from "./summon.js";

const JADE = [0.4, 0.95, 0.75];

function kaichi(p) {
  anim(p, "summon");
  const dim = p.dimension;
  const dir = V.flat(look(p));
  const from = V.add(p.location, V.add(V.mul(dir, 1), { x: 0, y: 0.2, z: 0 }));
  const end = rayEnd(dim, V.add(from, { x: 0, y: 0.8, z: 0 }), dir, 14);
  const to = V.add(end.at, { x: 0, y: -0.8, z: 0 });
  sound(dim, "mob.ravager.roar", from, 0.8, 1.4);
  const hit = new Set();
  fly(dim, "jjk:beast", "jjk:as_kaichi", from, to, 10, {
    linear: true,
    trail: (pos) => {
      fx(dim, "jjk:debris", pos, COLOR.grey, 0.5);
      for (const e of foes(p, pos, 1.8)) {
        if (hit.has(e.id)) continue;
        hit.add(e.id);
        hurt(p, e, 10);
        knock(e, dir.x, dir.z, 1.6, 0.4);
        fx(dim, "jjk:burst", mid(e), JADE, 0.8);
      }
    },
    onArrive: (at) => fx(dim, "jjk:smoke", at, COLOR.grey, 1),
  });
  return true;
}

function reiki(p) {
  anim(p, "summon");
  const dim = p.dimension;
  const at = V.add(p.location, V.mul(V.flat(look(p)), -1.5));
  fly(dim, "jjk:beast", "jjk:as_reiki", V.add(at, { x: 0, y: -1, z: 0 }), at, 20, { keep: false });
  effect(p, "absorption", 300, 1);
  const h = health(p);
  if (h) h.setCurrentValue(Math.min(h.effectiveMax, h.currentValue + 6));
  for (const e of foes(p, p.location, 6)) effect(e, "slowness", 100, 2);
  fx(dim, "jjk:ring", p.location, COLOR.water, 2);
  fx(dim, "jjk:wave", p.location, COLOR.water, 1.2, { radius: 6 });
  sound(dim, "random.splash", p.location, 1, 0.7);
  return true;
}

function kirin(p) {
  anim(p, "summon");
  const dim = p.dimension;
  fly(dim, "jjk:beast", "jjk:as_kirin", V.add(p.location, { x: 0, y: 4, z: 0 }), V.add(p.location, { x: 0, y: 1.5, z: 0 }), 16);
  effect(p, "strength", 300, 0);
  effect(p, "speed", 300, 1);
  effect(p, "regeneration", 300, 0);
  mark(p, "kirin", 300);
  fxMust(dim, "jjk:pillar", p.location, COLOR.gold, 1.1);
  fx(dim, "jjk:spark", mid(p), COLOR.gold, 1.2);
  sound(dim, "beacon.power", p.location, 1, 1.4);
  bar(p, "§eKirin: §fthe pain is gone (15 s)", 40);
  return true;
}

function ryu(p) {
  anim(p, "domain_sign");
  const dim = p.dimension;
  const dir = V.flat(look(p));
  const base = V.add(p.location, V.mul(dir, 2));
  const end = V.add(base, V.mul(dir, 30));
  const from = V.add(base, { x: 0, y: 14, z: 0 });
  sound(dim, "mob.enderdragon.growl", base, 1.2, 1.1);
  fxMust(dim, "jjk:shell", V.add(p.location, { x: 0, y: 3, z: 0 }), JADE, 1.2, { radius: 3 });
  fly(dim, "jjk:beast", "jjk:as_ryu", from, V.add(end, { x: 0, y: 1, z: 0 }), 26, {
    arc: -6,
    trail: (pos, age) => {
      if (age % 2 === 0) fx(dim, "jjk:wave", pos, COLOR.water, 0.9, { radius: 2 });
    },
  });
  // the line it sweeps, as it lands
  system.runTimeout(() => {
    if (!alive(p)) return;
    for (const e of alongLine(p, V.add(base, { x: 0, y: 1, z: 0 }), V.add(end, { x: 0, y: 1, z: 0 }), 2.6)) {
      hurt(p, e, 30);
      knock(e, dir.x, dir.z, 1.4, 0.6);
      fx(dim, "jjk:burst", mid(e), COLOR.water, 1.2);
    }
    for (let d = 0; d <= 30; d += 5) fx(dim, "jjk:wave", V.add(base, V.mul(dir, d)), COLOR.water, 1.4, { radius: 3 });
    sound(dim, "random.splash", base, 1.5, 0.5);
    sound(dim, "random.explode", base, 1, 0.8);
    shake(dim, base, 0.45, 0.5, 20);
  }, 14);
  return true;
}

export const AUSPICIOUS = {
  beast_kaichi: { name: "Kaichi", cost: 25, cd: 8, grade: 0, run: kaichi, info: "The horned beast charges (14 blocks): 10 damage and a push." },
  beast_reiki: { name: "Reiki", cost: 25, cd: 18, grade: 0, run: reiki, info: "8 extra health for 15 s, 6 health back; enemies within 6 blocks are slowed." },
  beast_kirin: { name: "Kirin", cost: 50, cd: 40, grade: 2, run: kirin,
    info: "15 s: Strength, Speed II and Regeneration, and slowness can't hold you." },
  beast_ryu: { name: "Maximum: Ryu", cost: 110, cd: 70, grade: 4, run: ryu, info: "The dragon falls along your gaze: 30 damage in a 30-block line." },
};

// Kirin: slowness can't hold you
export function initBeasts() {
  system.runInterval(() => {
    for (const p of world.getAllPlayers()) if (marked(p, "kirin")) clearEffect(p, "slowness");
  }, 10);
}
