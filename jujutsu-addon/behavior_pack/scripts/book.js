import { ItemLockMode, ItemStack } from "@minecraft/server";
import { pref, rule } from "./rules.js";

export const BOOK = "jujutsu:record";

const bag = (p) => {
  try {
    return p.getComponent("minecraft:inventory")?.container;
  } catch {
    return undefined;
  }
};

const wants = (p) => rule("book") === 1 && pref(p, "book");

export function tidy(p) {
  const inv = bag(p);
  if (!inv) return;
  const held = [];
  for (let i = 0; i < inv.size; i++) if (inv.getItem(i)?.typeId === BOOK) held.push(i);
  const keep = wants(p) ? 1 : 0;
  for (const i of held.slice(keep)) inv.setItem(i, undefined);
  if (!keep || held.length) return;
  const item = new ItemStack(BOOK, 1);
  item.lockMode = ItemLockMode.inventory;
  item.keepOnDeath = true;
  const order = [8, 7, 6, 5, 4, 3, 2, 1, 0];
  for (let i = 9; i < inv.size; i++) order.push(i);
  const spot = order.find((i) => !inv.getItem(i));
  if (spot === undefined) return;
  inv.setItem(spot, item);
  if (p.getDynamicProperty("met_book")) return;
  p.setDynamicProperty("met_book", true);
  p.sendMessage("\u00a7c\u2756 \u00a7lJujutsu Record\u00a7r \u00a77Hold the book and use it to open it.");
}
