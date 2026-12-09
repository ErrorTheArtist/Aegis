import { system } from "@minecraft/server";
import { setProp, nameOf, fx, COLOR, task, valid, removeFx, tp, V, alive, spawnFx, now } from "./core.js";

export function summonShikigami(owner, typeId, loc, secs, label) {
  let e;
  try {
    e = owner.dimension.spawnEntity(typeId, loc);
  } catch {
    return undefined;
  }
  setProp(e, "owner", owner.id);
  try {
    e.nameTag = `§7${nameOf(owner)}'s ${label}`;
  } catch {}
  try {
    e.getComponent("minecraft:tameable")?.tame(owner);
  } catch {}
  try {
    e.triggerEvent("jjk:tamed");
  } catch {}
  fx(owner.dimension, "jjk:smoke", loc, COLOR.dark, 1.2);
  task((age) => {
    if (!valid(e)) return false;
    if (age < secs * 20 && alive(owner)) return true;
    fx(e.dimension, "jjk:smoke", e.location, COLOR.dark, 1.2);
    removeFx(e);
    return false;
  }, secs * 20 + 2);
  return e;
}

export function fly(dim, typeId, event, a, b, ticks, opts = {}) {
  const e = typeId ? spawnFx(dim, typeId, a, event) : undefined;
  const dir = V.sub(b, a);
  task((age) => {
    const u = Math.min(1, (age + 1) / ticks);
    const s = opts.linear ? u : u * u * (3 - 2 * u);
    const pos = V.add(V.add(a, V.mul(dir, s)), { x: 0, y: Math.sin(s * Math.PI) * (opts.arc ?? 0), z: 0 });
    if (e && valid(e)) tp(e, pos, { facingLocation: V.add(pos, dir) });
    try {
      opts.trail?.(pos, age);
    } catch {}
    if (u < 1) return true;
    try {
      opts.onArrive?.(b);
    } catch {}
    if (!opts.keep) removeFx(e);
    return false;
  }, ticks + 2);
  return e;
}

const markMap = new Map();
export function mark(e, kind, ticks) {
  if (!e?.id) return;
  const k = `${kind}:${e.id}`;
  markMap.set(k, Math.max(markMap.get(k) ?? 0, now() + ticks));
}
export const marked = (e, kind) => (markMap.get(`${kind}:${e?.id}`) ?? 0) > now();
export function unmark(e, kind) {
  markMap.delete(`${kind}:${e?.id}`);
}
export function sweepMarks() {
  const t = now();
  for (const [k, until] of markMap) if (until < t) markMap.delete(k);
}
export const _marks = markMap;
export function initMarks() {
  system.runInterval(sweepMarks, 600);
}
