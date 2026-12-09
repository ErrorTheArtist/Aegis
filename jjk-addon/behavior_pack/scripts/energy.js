import { world, system } from "@minecraft/server";
import { getProp, setProp, now, barQuietUntil, health, alive } from "./core.js";
import { maxCE, regenCE, gradeOf, gradeLabel } from "./grades.js";
import { inCinematic } from "./cinematic.js";

const pool = new Map();
const still = new Map();
export const statusHooks = [];

export const isHeavenly = (p) => getProp(p, "technique") === "heavenly";
export function getCE(p) {
  if (!pool.has(p.id)) pool.set(p.id, Math.min(maxCE(p), getProp(p, "ce", maxCE(p))));
  return pool.get(p.id);
}
export function setCE(p, v) {
  pool.set(p.id, Math.max(0, Math.min(maxCE(p), v)));
}
export function addCE(p, n) {
  setCE(p, getCE(p) + n);
}
export function spendCE(p, n) {
  const c = getCE(p);
  if (c + 1e-6 < n) return false;
  setCE(p, c - n);
  return true;
}
function save(p) {
  setProp(p, "ce", Math.round(getCE(p) * 10) / 10);
}

function ceBar(cur, max) {
  const n = 20;
  const full = Math.round((cur / max) * n);
  return `§bCE ${"|".repeat(full)}§8${"|".repeat(n - full)} §f${Math.floor(cur)}§7/${max}`;
}

export function hudLine(p) {
  const h = health(p);
  const parts = [`§c❤ ${Math.ceil(h?.currentValue ?? 0)}/${Math.round(h?.effectiveMax ?? 20)}`];
  parts.push(isHeavenly(p) ? "§eHeavenly Restriction" : ceBar(getCE(p), maxCE(p)));
  parts.push(gradeLabel(p));
  for (const f of statusHooks) {
    try {
      const s = f(p);
      if (s) parts.push(s);
    } catch {}
  }
  return parts.join(" §8| ");
}

function focusing(p) {
  const l = p.location;
  const last = still.get(p.id);
  still.set(p.id, { x: l.x, y: l.y, z: l.z });
  return !!p.isSneaking && !!last && Math.hypot(l.x - last.x, l.z - last.z) < 0.15;
}

export function initEnergy() {
  system.runInterval(() => {
    for (const p of world.getAllPlayers()) {
      if (!alive(p) || isHeavenly(p) || !getProp(p, "technique")) continue;
      addCE(p, regenCE(p) * (focusing(p) ? 2 : 1));
    }
  }, 20);
  system.runInterval(() => {
    for (const p of world.getAllPlayers()) {
      if (!getProp(p, "technique") || getProp(p, "hud_off", false) || now() < barQuietUntil(p) || inCinematic(p)) continue;
      try {
        p.onScreenDisplay.setActionBar(hudLine(p));
      } catch {}
    }
  }, 10);
  system.runInterval(() => {
    for (const p of world.getAllPlayers()) save(p);
  }, 100);
  world.afterEvents.playerLeave?.subscribe?.(({ playerId }) => {
    pool.delete(playerId);
    still.delete(playerId);
  });
}
