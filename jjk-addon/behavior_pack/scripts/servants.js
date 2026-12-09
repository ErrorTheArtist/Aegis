import { setProp, fx, COLOR, task, valid, removeFx, nameOf, sideOf } from "./core.js";

export function spawnServant(owner, typeId, loc, secs = 30) {
  let e;
  try {
    e = owner.dimension.spawnEntity(typeId, loc);
  } catch {
    return undefined;
  }
  const villain = sideOf(owner) === "villain";
  setProp(e, "owner", owner.id);
  try {
    e.nameTag = `§7${nameOf(owner)}§7's curse`;
    e.addTag(villain ? "jjk_minion" : "jjk_servant");
    if (!villain) e.triggerEvent("jjk:servant");
  } catch {}
  try {
    if (!villain) e.getComponent("minecraft:tameable")?.tame(owner);
  } catch {}
  fx(owner.dimension, "jjk:smoke", loc, COLOR.dark, 1.2);
  task((age) => {
    if (!valid(e)) return false;
    if (age < secs * 20) return true;
    fx(e.dimension, "jjk:smoke", e.location, COLOR.dark, 1.2);
    removeFx(e);
    return false;
  }, secs * 20 + 2);
  return e;
}
