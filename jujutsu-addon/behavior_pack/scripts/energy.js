import { system, world } from "@minecraft/server";
import { alive, clamp, later } from "./core.js";
import { rule } from "./rules.js";

const BASE = 100;
const PACE = 3;
const REST = 2;
const CALM = 100;
const EVERY = 10;
const SAVE = 100;
const LOW = 0.15;
const FULL = 0.25;
const KEY = "energy";

export const most = [() => BASE];
export const pace = [];
const pools = new Map();

const pool = (p) => {
  if (!pools.has(p.id)) {
    let v;
    try {
      v = p.getDynamicProperty(KEY);
    } catch {}
    pools.set(p.id, { v: typeof v === "number" ? v : Infinity, saved: v, busy: -CALM, sparked: -CALM, dry: false });
  }
  return pools.get(p.id);
};

export const mostOf = (p) => most.reduce((n, f) => n + f(p), 0);
export const paceOf = (p) => pace.reduce((k, f) => k * f(p), PACE * (system.currentTick - pool(p).busy < CALM ? 1 : REST));

export function energyOf(p) {
  const top = mostOf(p);
  return rule("energy") ? clamp(pool(p).v, 0, top) : top;
}

export function spend(p, n) {
  if (!rule("energy")) return true;
  const s = pool(p);
  const have = energyOf(p);
  if (have >= n) {
    s.v = have - n;
    return true;
  }
  if (!s.dry) {
    s.dry = true;
    later(1, () => p.isValid && p.onScreenDisplay.setActionBar("\u00a7cYour cursed energy has run out"));
  }
  return false;
}

export function gain(p, n) {
  const s = pool(p);
  s.v = clamp(energyOf(p) + n, 0, mostOf(p));
  if (s.v >= mostOf(p) * FULL) s.dry = false;
}

export const spark = (p) => void (pool(p).sparked = system.currentTick);
export const sparked = (p) => system.currentTick - pool(p).sparked < 14;
export const weary = (p) => energyOf(p) < mostOf(p) * LOW;

world.afterEvents.entityHurt.subscribe(({ hurtEntity, damageSource, damage }) => {
  if (!(damage > 0)) return;
  for (const e of [hurtEntity, damageSource.damagingEntity]) if (e?.typeId === "minecraft:player" && e.isValid) pool(e).busy = system.currentTick;
});

system.runInterval(() => {
  const now = system.currentTick;
  for (const p of world.getAllPlayers()) {
    if (!alive(p)) continue;
    const s = pool(p);
    if (energyOf(p) < mostOf(p)) gain(p, (paceOf(p) * EVERY) / 20);
    if (now % SAVE || !Number.isFinite(s.v) || Math.round(s.v) === s.saved) continue;
    s.saved = Math.round(s.v);
    try {
      p.setDynamicProperty(KEY, s.saved);
    } catch {}
  }
}, EVERY);

world.afterEvents.playerSpawn.subscribe(({ player, initialSpawn }) => {
  if (!initialSpawn) pool(player).v = Infinity;
});
world.afterEvents.playerLeave.subscribe(({ playerId }) => pools.delete(playerId));
