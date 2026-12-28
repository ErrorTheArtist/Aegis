import { world, system, ItemStack, GameMode } from "@minecraft/server";
import { DROP_KINDS, SHIP_BASE, SHIP_KINDS, SWORD_BASE, SWORD_KINDS } from "./drop_kinds.js";
import { fx, gameMode, sound, valid } from "./core.js";

const KIND = new Map([
  ...DROP_KINDS.map((id, i) => [id, i]),
  ...SWORD_KINDS.map((id, i) => [id, SWORD_BASE + i]),
  ...SHIP_KINDS.map((id, i) => [id, SHIP_BASE + i]),
]);
const PICKUP_DELAY = 30;
const LIFE_SECONDS = 600;
const REACH = 1.7;
const born = new Map();
export const NAMES = {};

export function isDropItem(typeId) {
  return KIND.has(typeId);
}

export function spawnDrop(dim, loc, typeId, amount = 1, velocity) {
  const kind = KIND.get(typeId);
  if (kind === undefined) return undefined;
  let d;
  try {
    d = dim.spawnEntity("truepiece:drop", loc);
  } catch {
    return undefined;
  }
  try {
    d.setProperty("truepiece:kind", kind);
    d.setDynamicProperty("tp:item", typeId);
    d.setDynamicProperty("tp:amount", amount);
    d.setDynamicProperty("tp:age", 0);
    d.nameTag = NAMES[typeId] ?? typeId;
    if (velocity) d.applyImpulse(velocity);
  } catch {}
  born.set(d.id, system.currentTick);
  return d;
}

world.afterEvents.entitySpawn.subscribe(({ entity }) => {
  if (entity.typeId !== "minecraft:item") return;
  let stack;
  try {
    stack = entity.getComponent("minecraft:item")?.itemStack;
  } catch {
    return;
  }
  if (!stack || !KIND.has(stack.typeId)) return;
  let vel;
  try {
    vel = entity.getVelocity();
  } catch {}
  const d = spawnDrop(entity.dimension, entity.location, stack.typeId, stack.amount, vel);
  if (d) {
    try {
      entity.remove();
    } catch {}
  }
});

function pickUp(d, p) {
  const typeId = d.getDynamicProperty("tp:item");
  const amount = d.getDynamicProperty("tp:amount") ?? 1;
  if (typeof typeId !== "string") {
    d.remove();
    return;
  }
  const inv = p.getComponent("minecraft:inventory")?.container;
  if (!inv) return;
  let left;
  try {
    left = inv.addItem(new ItemStack(typeId, amount));
  } catch {
    return;
  }
  if (left && left.amount >= amount) return;
  sound(p.dimension, "random.pop", p.location, 0.6, 1.2 + Math.random() * 0.4);
  if (left) d.setDynamicProperty("tp:amount", left.amount);
  else {
    born.delete(d.id);
    d.remove();
  }
}

const DIMS = ["minecraft:overworld", "minecraft:nether", "minecraft:the_end"];

system.runInterval(() => {
  const now = system.currentTick;
  const second = now % 20 === 0;
  for (const id of DIMS) {
    let dim, drops;
    try {
      dim = world.getDimension(id);
      drops = dim.getEntities({ type: "truepiece:drop" });
    } catch {
      continue;
    }
    for (const d of drops) {
      if (!valid(d)) continue;
      if (second) {
        const age = (d.getDynamicProperty("tp:age") ?? 0) + 1;
        if (age > LIFE_SECONDS) {
          fx(dim, "truepiece:aura", d.location);
          born.delete(d.id);
          d.remove();
          continue;
        }
        d.setDynamicProperty("tp:age", age);
        if (age % 3 === 0) fx(dim, "truepiece:aura", d.location);
      }
      if (now - (born.get(d.id) ?? -PICKUP_DELAY) < PICKUP_DELAY) continue;
      const near = dim.getPlayers({ location: d.location, maxDistance: REACH });
      const p = near.find((q) => gameMode(q) !== GameMode.Spectator && q.getComponent("minecraft:health")?.currentValue > 0);
      if (p) pickUp(d, p);
    }
  }
}, 4);
