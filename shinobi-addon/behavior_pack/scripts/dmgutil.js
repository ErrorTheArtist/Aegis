import { system } from "@minecraft/server";

const echoes = new Map();
export const TAILED_BEAST_IDS = new Set(["shukaku", "matatabi", "isobu", "son_goku", "kokuo", "saiken", "chomei", "gyuki", "kurama", "juubi"]
  .map((b) => `aegis:${b}`));
export const BEAST_HIT_CAP = 0.04;
export function capBeastHit(target, amount) {
  if (!TAILED_BEAST_IDS.has(target?.typeId)) return amount;
  try {
    const max = target.getComponent("minecraft:health")?.effectiveMax;
    return max > 0 ? Math.min(amount, max * BEAST_HIT_CAP) : amount;
  } catch {
    return amount;
  }
}
export const beastXp = (maxHp) => Math.max(2, Math.round(maxHp * 1.5));
const scripted = new Map();

export function markScripted(target, attacker, cause, kind) {
  if (target?.id) scripted.set(target.id, { tick: system.currentTick, by: attacker?.id, cause, kind });
}

export function scriptedHit(entity, damageSource) {
  const s = scripted.get(entity?.id);
  if (!s || system.currentTick - s.tick > 2) return undefined;
  if (s.cause !== damageSource?.cause || s.by !== damageSource?.damagingEntity?.id) return undefined;
  return s;
}

export function boostHit(target, base, total, attacker, cause = "entityAttack") {
  if (!(total > base + 0.01)) return false;
  echoes.set(target.id, { tick: system.currentTick, bonus: total - base, total });
  try {
    target.applyDamage(total, attacker ? { cause, damagingEntity: attacker } : { cause });
    return true;
  } catch {
    echoes.delete(target.id);
    return false;
  }
}

export function isEcho(entity, damage) {
  const e = echoes.get(entity?.id);
  if (!e || system.currentTick - e.tick > 3) return false;
  return Math.abs(damage - e.bonus) < 0.6 || Math.abs(damage - e.total) < 0.6;
}

export function healBack(entity, amount) {
  if (!(amount > 0)) return;
  try {
    const h = entity.getComponent("minecraft:health");
    if (!h || h.currentValue <= 0) return;
    h.setCurrentValue(Math.min(h.effectiveMax, h.currentValue + amount));
  } catch {}
}

export function drain(entity, amount) {
  if (!(amount > 0)) return;
  try {
    const h = entity.getComponent("minecraft:health");
    if (!h || h.currentValue <= 0) return;
    h.setCurrentValue(Math.max(Math.min(1, h.currentValue), h.currentValue - amount));
  } catch {}
}

system.runInterval(() => {
  const now = system.currentTick;
  for (const [id, e] of echoes) if (now - e.tick > 20) echoes.delete(id);
  for (const [id, e] of scripted) if (now - e.tick > 20) scripted.delete(id);
}, 200);
