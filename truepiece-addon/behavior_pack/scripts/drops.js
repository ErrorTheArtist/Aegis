import { world, system, EnchantmentTypes, ItemStack, GameMode } from "@minecraft/server";
import { COAT_BASE, COAT_KINDS, DROP_KINDS, SHIP_BASE, SHIP_KINDS, SWORD_BASE, SWORD_KINDS } from "./drop_kinds.js";
import { fx, gameMode, sound, valid } from "./core.js";

const KIND = new Map([
  ...DROP_KINDS.map((id, i) => [id, i]),
  ...SWORD_KINDS.map((id, i) => [id, SWORD_BASE + i]),
  ...COAT_KINDS.map((id, i) => [id, COAT_BASE + i]),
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

function extrasOf(stack) {
  const out = {};
  if (stack.nameTag) out.name = stack.nameTag;
  try {
    const list = (stack.getComponent("minecraft:enchantable")?.getEnchantments() ?? []).map((e) => [e.type.id, e.level]);
    if (list.length) out.magic = list;
  } catch {}
  return Object.keys(out).length ? JSON.stringify(out) : undefined;
}

function rebuilt(d, typeId, amount) {
  const stack = new ItemStack(typeId, amount);
  const saved = d.getDynamicProperty("tp:extras");
  if (typeof saved !== "string") return stack;
  const { name, magic = [] } = JSON.parse(saved);
  if (name) stack.nameTag = name;
  const book = stack.getComponent("minecraft:enchantable");
  for (const [id, level] of magic) {
    try {
      const type = EnchantmentTypes.get(id);
      if (type) book?.addEnchantment({ type, level });
    } catch {}
  }
  return stack;
}

export function spawnDrop(dim, loc, typeId, amount = 1, velocity, extras) {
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
    if (extras) d.setDynamicProperty("tp:extras", extras);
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
  const d = spawnDrop(entity.dimension, entity.location, stack.typeId, stack.amount, vel, extrasOf(stack));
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
    return true;
  }
  const inv = p.getComponent("minecraft:inventory")?.container;
  if (!inv) return false;
  let left;
  try {
    left = inv.addItem(rebuilt(d, typeId, amount));
  } catch {
    return false;
  }
  if (left && left.amount >= amount) return false;
  sound(p.dimension, "random.pop", p.location, 0.6, 1.2 + Math.random() * 0.4);
  if (left) d.setDynamicProperty("tp:amount", left.amount);
  else {
    born.delete(d.id);
    d.remove();
  }
  return !left;
}

const DIMS = ["minecraft:overworld", "minecraft:nether", "minecraft:the_end"];

system.runInterval(() => {
  const now = system.currentTick;
  const second = now % 20 < 4;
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
      for (const p of near) {
        if (gameMode(p) === GameMode.Spectator || !(p.getComponent("minecraft:health")?.currentValue > 0)) continue;
        if (pickUp(d, p)) break;
      }
    }
  }
}, 4);
