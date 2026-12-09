// Shared by the techniques added in 1.7: a shikigami that fights for its summoner, an effect model flown along a path
// (a crow, an auspicious beast, Rika's reach), and a small "status" store for marks that last a few seconds.
//
//   summonShikigami(owner, typeId, loc, secs, label)  a real mob (family "shikigami") tamed to its owner: it fights what
//                                                    its owner fights, is never hit by its owner's techniques (owner
//                                                    property, see core.canHit) and leaves after `secs`
//   fly(dim, typeId, event, a, b, ticks, opts)       an effect model glides from a to b (eased, optional arc), facing
//                                                    where it flies; opts.trail(pos, age) every tick, opts.onArrive(b)
//   marks                                            mark(e, kind, ticks) / marked(e, kind) — rot, crow sight…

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
  } catch {
    /* ignore */
  }
  try {
    e.getComponent("minecraft:tameable")?.tame(owner);
  } catch {
    /* (an NPC owner can't tame: it still hunts curses and monsters) */
  }
  try {
    e.triggerEvent("jjk:tamed");
  } catch {
    /* ignore */
  }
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
    } catch {
      /* ignore */
    }
    if (u < 1) return true;
    try {
      opts.onArrive?.(b);
    } catch {
      /* ignore */
    }
    if (!opts.keep) removeFx(e);
    return false;
  }, ticks + 2);
  return e;
}

const markMap = new Map(); // "kind:id" -> tick until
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
