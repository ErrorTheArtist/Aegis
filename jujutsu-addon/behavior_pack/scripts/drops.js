import { GameMode, ItemStack, system, world } from "@minecraft/server";
import { KINDS } from "./drop_data.js";
import { NS, alive, chest, later, mix, onLoad, players, task, up } from "./core.js";
import { GOLD, fx, gone, prop, sound } from "./vfx.js";

export const DROP = `${NS}drop`;
const PACE = 4;
const WAIT = 24;
const LIFE = 600;
const REACH = 1.8;
const FLIGHT = 5;
const known = new Map();

const kindOf = (id) => KINDS.findIndex((k) => k.id === id);

const box = (e) => {
  try {
    return e.getComponent("minecraft:inventory")?.container;
  } catch {
    return undefined;
  }
};

function fill(e, stack) {
  e.setDynamicProperty("item", stack?.typeId);
  e.setDynamicProperty("amount", stack?.amount);
  try {
    box(e)?.setItem(0, stack);
  } catch {}
}

function held(e) {
  const kept = box(e)?.getItem(0);
  if (kept) return kept;
  const id = e.getDynamicProperty("item");
  return typeof id === "string" && kindOf(id) >= 0 ? new ItemStack(id, e.getDynamicProperty("amount") ?? 1) : undefined;
}

function track(e, wait = 0) {
  if (known.has(e.id)) return;
  if (!held(e)) gone(e);
  else known.set(e.id, { e, ready: system.currentTick + wait, age: Number(e.getDynamicProperty("age") ?? 0) });
}

export function lay(dim, at, stack, speed = undefined) {
  const kind = kindOf(stack.typeId);
  if (kind < 0) return undefined;
  let e;
  try {
    e = dim.spawnEntity(DROP, at);
  } catch {
    return undefined;
  }
  fill(e, stack);
  prop(e, "kind", kind);
  e.nameTag = stack.nameTag ?? KINDS[kind].name;
  if (speed) {
    try {
      e.applyImpulse(speed);
    } catch {}
  }
  track(e, WAIT);
  return e;
}

function wrap(item) {
  let stack;
  let speed;
  try {
    stack = item.getComponent("minecraft:item")?.itemStack;
    speed = item.getVelocity();
  } catch {
    return;
  }
  if (stack && kindOf(stack.typeId) >= 0 && lay(item.dimension, item.location, stack, speed)) gone(item);
}

function meet(e, fresh) {
  if (!e?.isValid) return;
  if (e.typeId === "minecraft:item") wrap(e);
  else if (e.typeId === DROP) {
    if (fresh) later(2, () => e.isValid && track(e));
    else track(e);
  }
}

function fly(e, p) {
  const from = e.location;
  task(
    (t) => {
      if (!e.isValid || !p.isValid || e.dimension.id !== p.dimension.id) return false;
      const k = (t + 1) / FLIGHT;
      e.teleport(mix(from, up(chest(p), -0.5), k * k));
      prop(e, "size", 1 - 0.9 * k);
      return t + 1 < FLIGHT;
    },
    FLIGHT + 2,
    () => gone(e),
  );
}

function take(d, p) {
  const { e } = d;
  const stack = held(e);
  const bag = box(p);
  if (!stack || !bag) return;
  const left = bag.addItem(stack);
  if (left && left.amount >= stack.amount) return;
  sound(e.dimension, "take", e.location, 0.7, 0.9 + Math.random() * 0.3);
  if (left) {
    fill(e, left);
    return;
  }
  known.delete(e.id);
  fill(e, undefined);
  fx(e.dimension, "spark", up(e.location, 0.5), GOLD, { count: 10, size: 0.22, speed: 3 });
  fly(e, p);
}

const near = (e) => players(e.dimension, e.location, REACH).find((p) => alive(p) && p.getGameMode() !== GameMode.Spectator);

world.afterEvents.entitySpawn.subscribe(({ entity }) => meet(entity, true));
world.afterEvents.entityLoad.subscribe(({ entity }) => meet(entity, false));

system.runInterval(() => {
  for (const [id, d] of [...known]) {
    const { e } = d;
    if (!e.isValid) {
      known.delete(id);
      continue;
    }
    d.age += PACE / 20;
    if (d.age >= LIFE || e.location.y < e.dimension.heightRange.min - 8) {
      known.delete(id);
      fx(e.dimension, "mote", e.location, GOLD, { count: 12, time: 0.2, size: 0.8, speed: 2 });
      gone(e);
      continue;
    }
    if (Math.floor(d.age / 5) !== Math.floor((d.age - PACE / 20) / 5)) e.setDynamicProperty("age", d.age);
    if (system.currentTick < d.ready) continue;
    const p = near(e);
    if (p) take(d, p);
  }
}, PACE);

onLoad(() => {
  for (const id of ["overworld", "nether", "the_end"]) {
    const dim = world.getDimension(id);
    for (const type of [DROP, "minecraft:item"]) for (const e of dim.getEntities({ type })) meet(e, false);
  }
});
