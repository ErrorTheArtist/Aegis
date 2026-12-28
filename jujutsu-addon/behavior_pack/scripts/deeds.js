import { world, system } from "@minecraft/server";
import { SEAL_NAMES } from "./record_data.js";
import { ID, closest, everyone, hooks } from "./mahoraga.js";
import { SKILLS } from "./mahoraga_skills.js";
import { alive, dist, later, players } from "./core.js";
import { pref } from "./rules.js";
import { most } from "./energy.js";

export const SIX = Object.keys(SKILLS).filter((n) => n !== "adapt");
export const wins = [];
const REST = 1200;
const SWIFT = 3600;
const POWER = 10000;
const MEET = 24;
const WATCH = 48;
const KEY = "deeds";

export const SEALS = {
  meeting: `Stand within ${MEET} blocks of Mahoraga.`,
  blood: "Wound Mahoraga.",
  turn: "Hurt him the same way until his wheel turns and he adapts to you.",
  relearn: "Change weapons. Make him learn something new and forget part of what he knew.",
  sever: "Be the target of World-Severing Slash, and let it cut nothing of yours.",
  sky: "Be the target of Heaven's Fall, and leave the ring unharmed.",
  verdict: "Live through the whole Judgement of the Wheel.",
  witness: "See all six of his skills with your own eyes.",
  victory: "Defeat Mahoraga.",
  alone: "Defeat Mahoraga with no other player wounding him.",
  swift: "Defeat Mahoraga within three minutes of the first blow.",
  power: "Deal 10,000 damage to Mahoraga, over all your battles.",
};

const BLANK = () => ({ dealt: 0, best: 0, taken: 0, hits: 0, wins: 0, solo: 0, quick: 0, falls: 0, turns: 0, seen: {}, struck: {}, seals: {} });
const cache = new Map();
const stale = new Set();

export function deeds(p) {
  if (!cache.has(p.id)) {
    let old = {};
    try {
      old = JSON.parse(String(p.getDynamicProperty(KEY) ?? "{}"));
    } catch {}
    cache.set(p.id, { ...BLANK(), ...old });
  }
  return cache.get(p.id);
}

function save(p) {
  if (!stale.delete(p.id)) return;
  try {
    p.setDynamicProperty(KEY, JSON.stringify(deeds(p)));
  } catch {}
}

function note(p, f) {
  f(deeds(p));
  stale.add(p.id);
}

export const earned = (p) => Object.keys(SEALS).filter((k) => deeds(p).seals[k]);

export const BLESSING = 10;
most.push((p) => BLESSING * earned(p).length);

export function award(p, key) {
  if (deeds(p).seals[key]) return;
  note(p, (d) => (d.seals[key] = world.getDay() + 1));
  save(p);
  if (!pref(p, "news")) return;
  try {
    p.playSound("ui.cartography_table.take_result", { volume: 1, pitch: 0.7 });
    p.sendMessage(`\u00a7c\u2756 New seal: \u00a7l${SEAL_NAMES[key]}\u00a7r \u00a77It is stamped in your Jujutsu Record.`);
  } catch {}
}

const person = (e) => e?.typeId === "minecraft:player" && e.isValid;
const fights = new Map();
const fell = new Map();

function wounded(boss, p, amount) {
  const now = system.currentTick;
  let f = fights.get(boss.id);
  if (!f || now - f.last > REST) fights.set(boss.id, (f = { first: now, by: new Map() }));
  f.last = now;
  f.by.set(p.id, now);
  note(p, (d) => {
    d.dealt += amount;
    d.hits += 1;
    d.best = Math.max(d.best, amount);
  });
  award(p, "blood");
  if (deeds(p).dealt >= POWER) award(p, "power");
}

world.afterEvents.entityHurt.subscribe(({ hurtEntity, damageSource, damage }) => {
  try {
    const from = damageSource.damagingEntity;
    if (!from || !(damage > 0)) return;
    if (hurtEntity.typeId === ID && person(from)) wounded(hurtEntity, from, damage);
    else if (from.typeId === ID && person(hurtEntity)) note(hurtEntity, (d) => (d.taken += damage));
  } catch {}
});

function beaten(id) {
  const f = fights.get(id);
  fights.delete(id);
  if (!f) return;
  const now = system.currentTick;
  const long = now - f.first;
  for (const p of world.getAllPlayers()) {
    if (!f.by.has(p.id) || now - f.by.get(p.id) > REST) continue;
    const alone = f.by.size === 1;
    note(p, (d) => {
      d.wins += 1;
      if (alone) d.solo += 1;
      d.quick = d.quick ? Math.min(d.quick, long) : Math.max(1, long);
    });
    award(p, "victory");
    if (alone) award(p, "alone");
    if (long <= SWIFT) award(p, "swift");
    save(p);
    for (const f of wins) f(p);
  }
}

world.afterEvents.entityDie.subscribe(({ deadEntity, damageSource }) => {
  try {
    if (deadEntity.typeId === ID) return beaten(deadEntity.id);
    if (deadEntity.typeId !== "minecraft:player") return undefined;
    fell.set(deadEntity.id, system.currentTick);
    if (damageSource.damagingEntity?.typeId === ID) note(deadEntity, (d) => (d.falls += 1));
  } catch {}
  return undefined;
});

const count = (box, key) => (box[key] = (box[key] ?? 0) + 1);

hooks.cast.push((c) => {
  c.near = players(c.dim, c.pos, 30);
  if (c.name === "adapt") return;
  for (const p of players(c.dim, c.pos, WATCH)) {
    note(p, (d) => count(d.seen, c.name));
    if (SIX.every((n) => deeds(p).seen[n])) award(p, "witness");
  }
});

hooks.struck.push((c, e) => {
  if (person(e)) note(e, (d) => count(d.struck, c.name));
});

const safe = (p, since) => person(p) && alive(p) && (fell.get(p.id) ?? -1) < since;

hooks.over.push((c) => {
  if (c.name === "severance" || c.name === "descent") {
    later(50, () => {
      if (safe(c.foe, c.since) && !c.struck.has(c.foe.id)) award(c.foe, c.name === "severance" ? "sever" : "sky");
    });
  } else if (c.name === "judgement") {
    for (const p of c.near) if (safe(p, c.since) && p.dimension.id === c.dim.id && dist(p.location, c.pos) < WATCH) award(p, "verdict");
  }
});

hooks.learn.push(({ by, lost }) => {
  if (!person(by)) return;
  note(by, (d) => (d.turns += 1));
  award(by, "turn");
  if (lost.length) award(by, "relearn");
});

world.afterEvents.playerLeave.subscribe(({ playerId }) => {
  cache.delete(playerId);
  stale.delete(playerId);
  fell.delete(playerId);
});

system.runInterval(() => {
  for (const e of everyone()) for (const p of players(e.dimension, e.location, MEET)) if (closest(p, MEET)) award(p, "meeting");
  for (const p of world.getAllPlayers()) save(p);
  for (const [id, f] of fights) if (system.currentTick - f.last > REST * 2) fights.delete(id);
}, 60);
