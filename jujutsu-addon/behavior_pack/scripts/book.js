import { ItemLockMode, ItemStack, world } from "@minecraft/server";
import { alive, later, players } from "./core.js";
import { gone } from "./vfx.js";
import { pref, rule } from "./rules.js";

export const BOOK = "jujutsu:record";
const NEAR = 8;
const spots = new Map();

const bag = (p) => {
  try {
    return p.getComponent("minecraft:inventory")?.container;
  } catch {
    return undefined;
  }
};

const wants = (p) => rule("book") === 1 && pref(p, "book");

function bind(item) {
  item.lockMode = ItemLockMode.inventory;
  item.keepOnDeath = true;
  return item;
}

export function tidy(p) {
  const inv = bag(p);
  if (!inv) return;
  const held = [];
  for (let i = 0; i < inv.size; i++) if (inv.getItem(i)?.typeId === BOOK) held.push(i);
  const bound = held.find((i) => inv.getItem(i).lockMode === ItemLockMode.inventory);
  const keep = wants(p) ? bound ?? held[0] : undefined;
  for (const i of held) if (i !== keep) inv.setItem(i, undefined);
  if (!wants(p)) return;
  if (keep !== undefined) {
    spots.set(p.id, keep);
    const item = inv.getItem(keep);
    if (item.lockMode !== ItemLockMode.inventory || !item.keepOnDeath) inv.setItem(keep, bind(item));
    return;
  }
  const order = [spots.get(p.id) ?? 8, 8, 7, 6, 5, 4, 3, 2, 1, 0];
  for (let i = 9; i < inv.size; i++) order.push(i);
  const spot = order.find((i) => !inv.getItem(i));
  if (spot === undefined) return;
  inv.setItem(spot, bind(new ItemStack(BOOK, 1)));
  spots.set(p.id, spot);
  if (p.getDynamicProperty("met_book")) return;
  p.setDynamicProperty("met_book", true);
  p.sendMessage("\u00a7c\u2756 \u00a7lJujutsu Record\u00a7r \u00a77Hold the book and use it to open it.");
}

function lift(entity) {
  try {
    if (entity?.typeId !== "minecraft:item" || entity.getComponent("minecraft:item")?.itemStack.typeId !== BOOK) return;
  } catch {
    return;
  }
  const { dimension, location } = entity;
  gone(entity);
  later(1, () => players(dimension, location, NEAR).filter(alive).forEach(tidy));
}

world.afterEvents.entitySpawn.subscribe(({ entity }) => lift(entity));
world.afterEvents.entityLoad.subscribe(({ entity }) => lift(entity));
world.afterEvents.playerLeave.subscribe(({ playerId }) => spots.delete(playerId));
