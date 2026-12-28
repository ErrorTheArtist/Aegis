import { MolangVariableMap, CameraShakeType, system } from "@minecraft/server";
import { READS } from "./vfx_data.js";
import { NS, players, task } from "./core.js";

export const HOLY = [0.42, 1.0, 0.88];
export const DEEP = [0.1, 0.72, 0.7];
export const GOLD = [1.0, 0.8, 0.32];
export const AMBER = [1.0, 0.52, 0.1];
export const VOID = [0.62, 0.7, 1.0];
export const WHITE = [1.0, 1.0, 1.0];
export const TONE = { holy: 0, gilt: 1, void: 2, dust: 3 };
export const TRAITS = { life: 0.6, count: 10, time: 0.3, size: 1, speed: 6, spin: 0, rate: 0, height: 6, spread: 0.5, len: 4, dx: 0, dy: 1, dz: 0 };
const NEAR = 96;
const BUDGET = 64;
let spent = 0;
let tick = -1;

export function fx(dim, id, at, col, v = {}, core = false) {
  if (!READS[id]) throw new Error(`no particle ${id}`);
  if (tick !== system.currentTick) {
    tick = system.currentTick;
    spent = 0;
  }
  if ((!core && spent >= BUDGET) || !players(dim, at, NEAR).length) return;
  spent++;
  const map = new MolangVariableMap();
  for (const k of READS[id]) {
    const i = "rgb".indexOf(k);
    map.setFloat(k, i >= 0 && k.length === 1 ? col[i] : k in v ? v[k] : TRAITS[k]);
  }
  try {
    dim.spawnParticle(NS + id, at, map);
  } catch {}
}

export function prop(e, k, v) {
  try {
    if (e.isValid) e.setProperty(NS + k, v);
  } catch {}
}

export function model(dim, id, at, { yaw = 0, life = 60, ...props } = {}) {
  let e;
  try {
    e = dim.spawnEntity(NS + id, at, { initialRotation: yaw });
  } catch {
    return undefined;
  }
  e.setRotation({ x: 0, y: yaw });
  for (const [k, v] of Object.entries(props)) prop(e, k, v);
  task((t) => t < life && e.isValid, life + 2, () => gone(e));
  return e;
}

export function gone(e) {
  try {
    if (e?.isValid) e.remove();
  } catch {}
}

export function sound(dim, id, at, volume = 1, pitch = 1) {
  try {
    dim.playSound(`jujutsu.fx.${id}`, at, { volume, pitch });
  } catch {}
}

export function shake(dim, at, power, secs, r = 40) {
  for (const p of players(dim, at, r)) {
    const d = Math.hypot(p.location.x - at.x, p.location.y - at.y, p.location.z - at.z);
    const k = power * Math.max(0, 1 - d / r);
    if (k < 0.04) continue;
    try {
      p.camera.addShake({ intensity: Math.min(4, k), duration: secs, type: CameraShakeType.Positional });
    } catch {}
  }
}

const fogged = new Map();

export function fog(p, name, secs) {
  const tag = `${NS}boss`;
  const id = `${NS}fog_${name}`;
  const until = system.currentTick + Math.round(secs * 20);
  const had = fogged.get(p.id);
  try {
    if (!had || had.id !== id) {
      if (had) p.fogSettings.remove(tag);
      p.fogSettings.push(id, tag);
    }
    fogged.set(p.id, { p, id, until });
  } catch {}
}

export function clearFog(p) {
  fogged.delete(p.id);
  try {
    p.fogSettings.remove(`${NS}boss`);
  } catch {}
}

export function tidyFog(all = false) {
  for (const { p, until } of [...fogged.values()]) {
    if (!p.isValid) fogged.delete(p.id);
    else if (all || system.currentTick >= until) clearFog(p);
  }
}

export function ring(dim, at, tone, size, life = 22, pitch = 0, yaw = 0) {
  return model(dim, "wave", at, { size, tone: TONE[tone], pitch, yaw, life });
}
