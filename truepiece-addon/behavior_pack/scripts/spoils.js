import { world, system, ItemStack } from "@minecraft/server";
import { add, isPlayer, setting, valid } from "./core.js";
import { NAMES } from "./drops.js";
import { bump } from "./records.js";
import { addPxp } from "./stats.js";
import { SPOIL_NAMES } from "./spoil_data.js";

const TELL = 64;
const SPREAD = 0.8;
const LIFT = 0.6;
const OLD_CHANCE = 10;
const RAISED = "tp:spoils_raised";

export const BOSSES = {};

for (const [id, title] of Object.entries(SPOIL_NAMES)) NAMES[id] = title;

export function registerBoss(id, def) {
  BOSSES[id] = def;
}

export function spoilsText(id) {
  const b = BOSSES[id];
  const chance = setting(b.chance);
  const fruit = chance >= 100 ? ` and the §b${b.fruitName}§7` : chance > 0 ? ` and, §b${chance}%§7 of the time, the §b${b.fruitName}§7` : "";
  return `§7Beat him and he drops treasure, his coat to wear${fruit}. Everyone who fought him gets level XP.`;
}

function open(dim, at) {
  try {
    const b = dim.getBlock(at);
    return !!b && (b.isAir || b.isLiquid);
  } catch {
    return false;
  }
}

function leave(dim, at, item, side) {
  const mid = add(at, { x: 0, y: LIFT, z: 0 });
  const beside = add(mid, { x: side * SPREAD, y: 0, z: 0 });
  try {
    dim.spawnItem(new ItemStack(item, 1), open(dim, beside) ? beside : mid);
    return true;
  } catch {
    return false;
  }
}

export function reward(id, st, within) {
  const b = BOSSES[id];
  const now = system.currentTick;
  const { dim, at } = st;
  const fighters = [];
  for (const [who, tick] of st.hitters) {
    if (now - tick > within) continue;
    const p = world.getEntity(who);
    if (p && valid(p) && isPlayer(p)) fighters.push(p);
  }
  if (!fighters.length) return;
  for (const p of fighters) {
    addPxp(p, b.xp);
    bump(p, b.record);
  }
  const left = [];
  if (Math.random() * 100 < setting(b.chance) && leave(dim, at, b.fruit, 1)) left.push(`the ${b.fruitName}`);
  if (leave(dim, at, b.coat, -1)) left.push("his coat");
  let near = [];
  try {
    near = dim.getPlayers({ location: at, maxDistance: TELL });
  } catch {}
  const names = fighters.map((p) => p.name).join("§7, §f");
  for (const who of new Set([...fighters, ...near].map((p) => p.id))) {
    const p = world.getEntity(who);
    try {
      p?.sendMessage(`${b.name}§7 was defeated by §f${names}§7!`);
      if (left.length) p?.sendMessage(`${b.name.slice(0, 2)}He dropped ${left.join(" and ")}!`);
    } catch {}
  }
}

world.afterEvents.worldLoad.subscribe(() => {
  if (world.getDynamicProperty(RAISED)) return;
  for (const { chance } of Object.values(BOSSES)) {
    const key = `tp:set_${chance}`;
    if (world.getDynamicProperty(key) === OLD_CHANCE) world.setDynamicProperty(key, undefined);
  }
  world.setDynamicProperty(RAISED, true);
});
