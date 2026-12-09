// Copy (Yuta Okkotsu's technique) — the Sugawara clan's. Rika stores what you have seen, and you use it as your own.
//   Rika                          Rika manifests and fights beside you for 25 s.
//   Copy                          use the last technique anyone near you (24 blocks) used in the last 20 s — any move
//                                 but a domain, a ritual, a cursed tool or someone's universal art. What you copy is
//                                 remembered (up to 6).
//   Pure Love Beam                (Grade 2) Rika and you pour out pure love: a beam of 26 damage, 28 blocks long.
//   Authentic Mutual Love         (Grade 1) Domain Expansion: a field of katanas, each holding a technique you have
//                                 copied. Rika draws one and strikes whoever is inside, again and again.

import { V, eye, look, fx, fxMust, sound, task, mid, anim, COLOR, ground, rayEnd, bar, getProp, setProp, valid, now, shake, alive } from "./core.js";
import { hurt, stun } from "./combat.js";
import { expand, registerDomain } from "./domains.js";
import { alongLine } from "./projectile.js";
import { summonShikigami } from "./summon.js";

let MOVES = {};
let TECHS = {};
// (techniques.js hands over its tables: this module can't import it — techniques.js imports this one)
export function bindMoves(moves, techniques) {
  MOVES = moves;
  TECHS = techniques;
}

// Every move used by anyone, for a few seconds: what Copy can copy.
const seen = []; // { id, by, dim, loc, tick }
export function noteMove(caster, id) {
  try {
    seen.push({ id, by: caster.id, dim: caster.dimension.id, loc: { ...caster.location }, tick: now() });
  } catch {
    return;
  }
  while (seen.length > 40 || (seen.length && now() - seen[0].tick > 400)) seen.shift();
}
export function copyable(id) {
  const m = MOVES[id];
  if (!m || m.cost === "domain" || m.universal || m.curse || !m.tech) return false;
  return m.tech !== "copy" && m.tech !== "heavenly" && id !== "summon_mahoraga";
}
// The newest move someone else used near p (24 blocks, 20 s).
export function lastSeen(p) {
  for (let i = seen.length - 1; i >= 0; i--) {
    const s = seen[i];
    if (s.by === p.id || now() - s.tick > 400 || !copyable(s.id)) continue;
    try {
      if (s.dim !== p.dimension.id || V.dist(s.loc, p.location) > 24) continue;
    } catch {
      continue;
    }
    return s.id;
  }
  return undefined;
}
export const copiedOf = (p) => String(getProp(p, "copied", "")).split(",").filter((id) => copyable(id));

const rikas = new Map(); // owner id -> Rika
function rika(p) {
  const old = rikas.get(p.id);
  if (old && valid(old)) {
    bar(p, "§dRika is already here.");
    return false;
  }
  anim(p, "summon");
  const dim = p.dimension;
  const f = V.flat(look(p));
  const at = ground(dim, V.add(p.location, { x: -f.x * 1.5 + f.z * 1.2, y: 0, z: -f.z * 1.5 - f.x * 1.2 }));
  const e = summonShikigami(p, "jjk:rika", at, 25, "§fRika");
  if (!e) return false;
  rikas.set(p.id, e);
  fx(dim, "jjk:shell", V.add(at, { x: 0, y: 1.5, z: 0 }), COLOR.white, 1.2, { radius: 3 });
  fx(dim, "jjk:ring", at, [0.9, 0.85, 1], 1.4);
  sound(dim, "mob.warden.roar", at, 1, 1.25);
  shake(dim, at, 0.3, 0.4, 12);
  return true;
}

function copy(p) {
  const id = lastSeen(p);
  if (!id) {
    bar(p, "§7Nothing to copy — no one near you has used a technique lately.");
    return false;
  }
  const m = MOVES[id];
  let ok = false;
  try {
    ok = m.run(p) !== false;
  } catch {
    ok = false;
  }
  if (!ok) return false;
  const list = copiedOf(p).filter((x) => x !== id);
  list.unshift(id);
  setProp(p, "copied", list.slice(0, 6).join(","));
  const t = TECHS[m.tech];
  bar(p, `§dCopy: ${t?.c ?? "§f"}${m.name}`, 40);
  fx(p.dimension, "jjk:shell", mid(p), t?.rgb ?? COLOR.ce, 0.7, { radius: 1.6 });
  sound(p.dimension, "beacon.power", p.location, 0.6, 1.6);
  return true;
}

const LOVE = [1, 0.86, 0.95];
function pureLove(p) {
  anim(p, "purple");
  const dim = p.dimension;
  const from = V.add(eye(p), V.mul(look(p), 1));
  const dir = look(p);
  const end = rayEnd(dim, from, dir, 28);
  sound(dim, "mob.warden.sonic_charge", from, 1, 1.2);
  fxMust(dim, "jjk:flash", from, LOVE, 1.2);
  fx(dim, "jjk:shell", from, LOVE, 1, { radius: 2 });
  task((age) => {
    if (!alive(p)) return false;
    if (age < 10) {
      fx(dim, "jjk:implode", from, LOVE, 1, { radius: 2.5 });
      return true;
    }
    fxMust(dim, "jjk:beam", from, LOVE, 2.2, { dx: dir.x, dy: dir.y, dz: dir.z, len: end.d });
    fx(dim, "jjk:beam", from, COLOR.white, 1.2, { dx: dir.x, dy: dir.y, dz: dir.z, len: end.d });
    for (const e of alongLine(p, from, end.at, 1.6)) {
      hurt(p, e, 26, { pierce: true });
      fx(dim, "jjk:burst", mid(e), LOVE, 1.2);
    }
    fx(dim, "jjk:burst", end.at, LOVE, 2);
    sound(dim, "mob.warden.sonic_boom", from, 1.2, 1);
    shake(dim, from, 0.4, 0.5, 18);
    return false;
  }, 14);
  return true;
}

// Authentic Mutual Love: every 1.5 s Rika draws a katana from the field — one of your copied techniques — and strikes.
const DEFAULT_STRIKES = [["Dismantle", COLOR.red, "slash"], ["Blue", COLOR.blue, "pull"], ["Don't Move", COLOR.teal, "stun"], ["Ember Insects", COLOR.fire, "burst"]];
function strikesFor(p) {
  const list = copiedOf(p).map((id) => [MOVES[id].name, TECHS[MOVES[id].tech]?.rgb ?? COLOR.ce, ["slash", "pull", "stun", "burst"][id.length % 4]]);
  return list.length ? list : DEFAULT_STRIKES;
}
registerDomain("love", { name: "Authentic Mutual Love", tech: "copy", radius: 13, ticks: 200, color: LOVE, dome: "love" },
  (d, victims, every, k) => {
    if (every(20)) for (const e of victims) hurt(d.caster, e, 3 * k, { sure: true });
    if (every(30) && victims.length) {
      const e = victims[Math.floor(Math.random() * victims.length)];
      const list = strikesFor(d.caster);
      const [name, color, how] = list[Math.floor(Math.random() * list.length)];
      hurt(d.caster, e, 10 * k, { sure: true });
      if (how === "stun") stun(e, 20);
      else if (how === "pull") {
        const to = V.flat(V.sub(d.center, e.location));
        try {
          e.applyKnockback(to.x, to.z, 1.2, 0.2);
        } catch {
          /* ignore */
        }
      } else if (how === "burst") fx(d.dim, "jjk:burst", mid(e), color, 1.2);
      fx(d.dim, "jjk:slash", mid(e), color, 1.4);
      fx(d.dim, "jjk:pillar", e.location, color, 0.8);
      sound(d.dim, "item.trident.throw", e.location, 1, 1.3);
      bar(d.caster, `§dRika draws a katana: §f${name}`, 25);
    }
    if (every(8)) {
      // katanas standing in the ground, glinting
      const a = Math.random() * Math.PI * 2;
      const r = 2 + Math.random() * (d.def.radius - 2);
      fx(d.dim, "jjk:glyph", { x: d.center.x + Math.cos(a) * r, y: d.center.y + 0.6, z: d.center.z + Math.sin(a) * r }, COLOR.white, 0.7);
    }
  });

export const COPY = {
  copy_rika: { name: "Rika", cost: 40, cd: 30, grade: 0, run: rika, info: "Rika manifests and fights beside you for 25 s." },
  copy_mimic: { name: "Copy", cost: 30, cd: 12, grade: 0, run: copy,
    info: "Use the last technique anyone near you (24 blocks) used in the last 20 s. Not domains, rituals, cursed tools or universal arts." },
  copy_pure_love: { name: "Pure Love Beam", cost: 70, cd: 28, grade: 2, run: pureLove, info: "A beam of 26 damage (through Infinity), 28 blocks long." },
  copy_mutual_love: { name: "Domain Expansion: Authentic Mutual Love", cost: "domain", cd: 90, grade: 4, run: (p) => expand(p, "love"),
    info: "Radius 13, 10 s: 3 damage a second, and every 1.5 s Rika strikes someone inside with a technique you've copied (10)." },
};
export const _copy = { seen, rikas };
