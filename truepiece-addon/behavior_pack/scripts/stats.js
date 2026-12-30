import { world, system } from "@minecraft/server";
import { SKIP_TYPES, isPlayer, pget, pset, setting, sound, tell, valid } from "./core.js";
import { castGates, castHooks, drained, fruitOf } from "./fruits.js";

export const MAX_PLV = 100;
export const STAT_CAP = 1100;
const BASE = 100;
const PER_POINT = 5;
const COMBAT_TICKS = 100;
const HIT_XP = 18;
const KILL_XP = 100;
const COMBAT = new Set(["entityAttack", "projectile", "entityExplosion", "sonicBoom", "maceSmash", "ramAttack", "thorns", "fireworks"]);

const lvs = new Map();
const energy = new Map();
const dirty = new Set();
const fight = new Map();
const ups = new Map();
const hitWin = new Map();
const killWin = new Map();
export const levelHooks = [];

const clampLv = (lv) => Math.max(1, Math.min(MAX_PLV, Math.floor(Number(lv) || 1)));
export const statMax = (lv) => BASE + Math.round(((clampLv(lv) - 1) * (STAT_CAP - BASE)) / (MAX_PLV - 1));
export const scaleOf = (lv) => statMax(lv) / BASE;
export const pxpNeeded = (lv) => 15 + 5 * lv;

export function plvOf(p) {
  let lv = lvs.get(p.id);
  if (lv === undefined) {
    lv = clampLv(pget(p, "plv", 1));
    lvs.set(p.id, lv);
  }
  return lv;
}

export const pxpOf = (p) => pget(p, "pxp", 0);
export const maxEnergy = (p) => statMax(plvOf(p));
export const levelUpAt = (p) => ups.get(p.id) ?? -1e9;

function health(p) {
  try {
    return p.getComponent("minecraft:health");
  } catch {
    return undefined;
  }
}

export function hpOf(p) {
  const h = health(p);
  const cur = Math.max(0, h?.currentValue ?? 0);
  const max = Math.max(1, h?.effectiveMax ?? 20);
  const top = statMax(plvOf(p)) * PER_POINT;
  return { now: Math.ceil((cur * top) / BASE - 1e-6), max: Math.round((max * top) / BASE), frac: Math.min(1, cur / max) };
}

export function energyOf(p) {
  const max = maxEnergy(p);
  let v = energy.get(p.id);
  if (v === undefined) {
    const saved = pget(p, "en", undefined);
    v = typeof saved === "number" ? saved : max;
    energy.set(p.id, v);
  }
  return Math.max(0, Math.min(max, v));
}

function putEnergy(p, v) {
  energy.set(p.id, Math.max(0, Math.min(maxEnergy(p), v)));
  dirty.add(p.id);
}

export function busy(p) {
  fight.set(p.id, system.currentTick);
}

export const inCombat = (p) => system.currentTick - (fight.get(p.id) ?? -1e9) < COMBAT_TICKS;

export function drain(p, n) {
  const have = energyOf(p);
  putEnergy(p, have - n);
  busy(p);
  return have + 1e-6 >= n;
}

export function refill(p) {
  putEnergy(p, maxEnergy(p));
}

const round5 = (x) => Math.round(x / 5) * 5;

export function baseCost(m) {
  if (!m) return 0;
  if (typeof m.cost === "number") return m.cost;
  if (m.toggle) return 80 + (m.lv ?? 0);
  return Math.min(150, round5(10 + 3 * (m.cd ?? 0) + 0.4 * (m.lv ?? 0)));
}

export const costOf = (m) => Math.round(baseCost(m) * setting("energy_cost"));
export const needOf = (p, m) => Math.min(costOf(m), maxEnergy(p));
export const flightDrain = (p) => (4 + 0.03 * maxEnergy(p)) * setting("energy_cost");
export const regenOf = (p) => (2 + 0.015 * maxEnergy(p)) * setting("energy_regen") * (inCombat(p) ? 1 : 2);

castGates.push((p, m, leaving) => {
  if (leaving) return "";
  const need = needOf(p, m);
  const have = energyOf(p);
  if (need <= 0 || have + 1e-6 >= need) return "";
  return `§9Not enough energy §7(${need} needed, ${Math.floor(have)} left)`;
});

castHooks.push((p, m) => {
  busy(p);
  if (m.paid) return;
  const need = needOf(p, m);
  if (need > 0) putEnergy(p, energyOf(p) - need);
});

function levelled(p, lv, was) {
  ups.set(p.id, system.currentTick);
  refill(p);
  try {
    health(p)?.resetToMaxValue();
  } catch {}
  tell(p, `§6✦ Level ${lv}! §7Max HP and energy: §f${statMax(lv)}`);
  sound(p.dimension, "random.levelup", p.location, 1, 0.9);
  for (const h of levelHooks) {
    try {
      h(p, lv, was);
    } catch {}
  }
}

export function setPlv(p, lv) {
  const v = clampLv(lv);
  pset(p, "plv", v);
  pset(p, "pxp", 0);
  lvs.set(p.id, v);
  refill(p);
  try {
    health(p)?.resetToMaxValue();
  } catch {}
  return v;
}

export function addPxp(p, amount) {
  const k = setting("level_xp");
  if (!(k > 0) || !(amount > 0)) return;
  let lv = plvOf(p);
  if (lv >= MAX_PLV) return;
  let xp = pxpOf(p) + amount * k;
  const was = lv;
  while (lv < MAX_PLV && xp >= pxpNeeded(lv)) {
    xp -= pxpNeeded(lv);
    lv++;
  }
  pset(p, "pxp", lv >= MAX_PLV ? 0 : Math.round(xp * 10) / 10);
  if (lv === was) return;
  pset(p, "plv", lv);
  lvs.set(p.id, lv);
  levelled(p, lv, was);
}

function windowed(map, p, cap, amount) {
  const sec = Math.floor(system.currentTick / 20);
  const w = map.get(p.id);
  const used = w && w.sec === sec ? w.used : 0;
  const gain = Math.min(amount, cap - used);
  if (gain <= 0) return 0;
  map.set(p.id, { sec, used: used + gain });
  return gain;
}

function worth(a, e) {
  try {
    if (SKIP_TYPES.includes(e.typeId)) return false;
    const fam = e.getComponent("minecraft:type_family");
    if (fam?.hasTypeFamily("truepiece_fx") || fam?.hasTypeFamily("inanimate")) return false;
    const tame = e.getComponent("minecraft:tameable");
    if (tame?.isTamed && tame.tamedToPlayerId === a.id) return false;
  } catch {
    return false;
  }
  return true;
}

world.afterEvents.entityHurt.subscribe(({ hurtEntity: e, damageSource: src, damage }) => {
  try {
    if (isPlayer(e)) busy(e);
    const a = src?.damagingEntity;
    if (!isPlayer(a) || !valid(a) || a.id === e.id) return;
    busy(a);
    if (!(setting("level_xp") > 0) || !worth(a, e)) return;
    const gain = windowed(hitWin, a, HIT_XP, isPlayer(e) ? 3 : 1 + Math.min(4, damage / 3));
    if (gain > 0) addPxp(a, gain);
  } catch {}
});

world.afterEvents.entityDie.subscribe(({ deadEntity: e, damageSource: src }) => {
  try {
    const a = src?.damagingEntity;
    if (!isPlayer(a) || !valid(a) || a.id === e.id || SKIP_TYPES.includes(e.typeId) || !(setting("level_xp") > 0)) return;
    let max = 20;
    try {
      max = e.getComponent("minecraft:health")?.effectiveMax ?? 20;
    } catch {}
    const gain = windowed(killWin, a, KILL_XP, isPlayer(e) ? 30 : Math.min(50, 3 + max / 4));
    if (gain > 0) addPxp(a, gain);
  } catch {}
});

export const mobScales = [];

function mobScale(a, def) {
  if (!a) return 1;
  for (const f of mobScales) {
    try {
      const k = f(a, def);
      if (k > 0) return k;
    } catch {}
  }
  return 1;
}

world.beforeEvents.entityHurt.subscribe(
  (ev) => {
    const src = ev.damageSource;
    const a = src.damagingEntity;
    if (!a && !COMBAT.has(src.cause)) return;
    const def = scaleOf(lvs.get(ev.hurtEntity.id) ?? 1);
    const atk = a && isPlayer(a) ? scaleOf(lvs.get(a.id) ?? 1) : mobScale(a, def);
    if (atk !== def) ev.damage *= Math.sqrt(atk / def);
  },
  { entityFilter: { type: "minecraft:player" } },
);

function alive(p) {
  const h = health(p);
  return !!h && h.currentValue > 0;
}

system.runInterval(() => {
  for (const p of world.getAllPlayers()) {
    plvOf(p);
    const max = maxEnergy(p);
    const have = energyOf(p);
    if (have >= max || !alive(p) || (fruitOf(p) && drained(p))) continue;
    putEnergy(p, have + regenOf(p) / 5);
  }
}, 4);

system.runInterval(() => {
  for (const p of world.getAllPlayers()) {
    if (dirty.has(p.id)) pset(p, "en", Math.round(energyOf(p) * 10) / 10);
  }
  dirty.clear();
}, 100);

world.afterEvents.playerSpawn.subscribe(({ player: p, initialSpawn }) => {
  lvs.delete(p.id);
  plvOf(p);
  if (!initialSpawn) refill(p);
});

world.beforeEvents.playerLeave.subscribe(({ player: p }) => {
  if (dirty.has(p.id)) pset(p, "en", Math.round(energyOf(p) * 10) / 10);
});

world.afterEvents.playerLeave.subscribe(({ playerId }) => {
  for (const m of [lvs, energy, fight, ups, hitWin, killWin]) m.delete(playerId);
  dirty.delete(playerId);
});
