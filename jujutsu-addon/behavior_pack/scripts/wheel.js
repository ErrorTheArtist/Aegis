import { EquipmentSlot, GameMode, ItemStack, system, world } from "@minecraft/server";
import { COOL, CROWN, LEAVES, LONG, STRIKES } from "./wheel_data.js";
import { NS, chest, facing, ground, mix, place, players, sees, task, up, wallAhead } from "./core.js";
import { AMBER, GOLD, fx, gone, model, prop, ring, shake, sound } from "./vfx.js";
import { aura, burst, quake, strike } from "./mahoraga_vfx.js";
import { ID, still } from "./mahoraga.js";
import { lay } from "./drops.js";

export const WHEEL = `${NS}divine_wheel`;
const POSE = "animation.jujutsu.player.";
const CONTROL = "jujutsu_pose";
const STOP = `!q.equipped_item_any_tag('slot.weapon.mainhand', '${NS}wheel')`;
const SIGHT = 96;
const STAND = 4.8;
const HIGH = 7;
const SMALL = 0.16;
const BIG = 0.9;
const NOTCH = [14, 21, 28, 35, 40, 44, 47];
const holds = new Map();
const calling = new Set();

function pose(p, name, controller, more) {
  try {
    p.playAnimation(POSE + name, { controller, blendOutTime: 0.15, ...more });
  } catch {}
}

function room(p) {
  const f = facing(p.getRotation().y);
  const eye = p.getHeadLocation();
  let floor = false;
  for (const d of [9, 7, 5]) {
    const g = ground(p.dimension, { x: p.location.x + f.x * d, y: p.location.y, z: p.location.z + f.z * d }, 4, 12);
    if (!g) continue;
    floor = true;
    const at = { x: g.x, y: g.y, z: g.z };
    if (!wallAhead(p.dimension, up(at, 0.1), { x: 0, y: 1, z: 0 }, STAND) && sees(p.dimension, eye, up(at, 2))) return { at };
  }
  return { why: floor ? "There isn't enough room in front of you for him to stand." : "There is no ground in front of you to stand him on." };
}

function spend(p) {
  if (p.getGameMode() === GameMode.Creative) return true;
  const bag = p.getComponent("minecraft:inventory")?.container;
  if (!bag) return false;
  const at = [p.selectedSlotIndex, ...Array(bag.size).keys()].find((i) => bag.getItem(i)?.typeId === WHEEL);
  if (at === undefined) return false;
  const stack = bag.getItem(at);
  if (stack.amount > 1) {
    stack.amount -= 1;
    bag.setItem(at, stack);
  } else bag.setItem(at, undefined);
  return true;
}

function arrive(r) {
  const { dim, at, yaw } = r;
  let e;
  try {
    e = dim.spawnEntity(ID, up(at, 0.05), { initialRotation: yaw + 180 });
  } catch {
    return false;
  }
  e.setRotation({ x: 0, y: yaw + 180 });
  still(e, 50);
  strike(dim, at, "gilt", 1.7, 2);
  burst(dim, up(at, 1), "gilt", 6, { ink: false });
  quake(dim, at, "gilt", 6, { big: true, crater: 0.85, debris: 1.2 });
  ring(dim, up(at, 0.3), "gilt", 2.2, 24);
  sound(dim, "judge", at, 1.6, 1.25);
  sound(dim, "crash", at, 1.6, 0.9);
  shake(dim, at, 2.2, 0.8, 44);
  return true;
}

function rite(r, t) {
  const { p, dim, at, yaw, paid } = r;
  if (t === 0) {
    sound(dim, "omen", at, 1.6, 1.1);
    aura(dim, p.location, "gilt", 2.2, 2.4);
    return true;
  }
  if (t < LEAVES) return p.isValid;
  if (t === LEAVES) {
    if (!p.isValid || p.dimension.id !== dim.id || (paid && !spend(p))) return false;
    r.from = place(p.location, p.getRotation().y, [0.2, 0.4, 2.5]);
    r.wheel = model(dim, "wheel", r.from, { size: SMALL, turn: 0, yaw, life: STRIKES + 24 });
    fx(dim, "flare", up(r.from, 0.3), GOLD, { size: 1.3, life: 0.25 }, true);
    sound(dim, "launch", r.from, 1, 1.3);
    aura(dim, at, "gilt", 5.5, (STRIKES - t) / 20);
  }
  const top = up(at, HIGH);
  const rise = STRIKES - 22;
  if (t <= rise) {
    const k = (t - LEAVES) / (rise - LEAVES);
    const u = k * k * (3 - 2 * k);
    const bend = up(mix(r.from, top, 0.5), 3.2);
    r.now = mix(mix(r.from, bend, u), mix(bend, top, u), u);
    r.wheel?.isValid && r.wheel.teleport(r.now);
    prop(r.wheel, "size", SMALL + (BIG - SMALL) * u);
    if (t % 2 === 0) fx(dim, "mote", r.now, GOLD, { count: 7, time: 0.1, size: 0.6 + u * 2, speed: 1.4 });
  }
  const n = NOTCH.indexOf(t);
  if (n >= 0) {
    prop(r.wheel, "turn", n + 1);
    sound(dim, "gong", r.now, 1.1 + n * 0.1, 0.8 + n * 0.07);
    fx(dim, "halo", r.now, n % 2 ? AMBER : GOLD, { size: 2 + n * 0.8, life: 0.3 });
    fx(dim, "gather", up(at, 1.4), GOLD, { count: 10, time: 0.3, size: 2.6 });
  }
  if (t === rise + 2) fx(dim, "shaft", at, GOLD, { count: 26, time: 0.9, size: 4.5, height: HIGH }, true);
  if (t === STRIKES && !arrive(r)) {
    if (paid) back(r);
    return false;
  }
  if (t > STRIKES) {
    const k = Math.min(1, (t - STRIKES) / 12);
    r.wheel?.isValid && r.wheel.teleport(mix(top, up(at, CROWN), k * k));
    prop(r.wheel, "size", BIG + (0.22 - BIG) * k);
    if (t === STRIKES + 12) {
      fx(dim, "flare", up(at, CROWN), GOLD, { size: 5, life: 0.4 }, true);
      sound(dim, "wheel", at, 1.8, 0.6);
      return false;
    }
  }
  return true;
}

function back(r) {
  const one = new ItemStack(WHEEL, 1);
  if (lay(r.dim, up(r.at, 0.5), one)) return;
  try {
    r.p.getComponent("minecraft:inventory")?.container?.addItem(one);
  } catch {}
}

export function call(p, paid = false) {
  if (calling.has(p.id)) return "The wheel is already turning.";
  const { at, why } = room(p);
  if (!at) return why;
  const id = p.id;
  calling.add(id);
  holds.set(id, { until: system.currentTick + LONG, seen: new Set() });
  pose(p, "wheel_call", CONTROL);
  pose(p, "wheel_call.fp", `${CONTROL}_fp`);
  const r = { p, dim: p.dimension, at, yaw: p.getRotation().y, paid };
  task(
    (t) => rite(r, t),
    STRIKES + 30,
    () => {
      calling.delete(id);
      gone(r.wheel);
    },
  );
  return "";
}

const carries = (p) => {
  try {
    return p.getComponent("minecraft:equippable")?.getEquipment(EquipmentSlot.Mainhand)?.typeId === WHEEL;
  } catch {
    return false;
  }
};

system.runInterval(() => {
  const now = system.currentTick;
  for (const p of world.getAllPlayers()) {
    const h = holds.get(p.id);
    if (h && now < h.until) continue;
    if (!carries(p)) {
      holds.delete(p.id);
      continue;
    }
    const seen = h?.seen ?? new Set();
    const around = players(p.dimension, p.location, SIGHT);
    const fresh = around.filter((o) => !seen.has(o.id));
    if (fresh.length) pose(p, "wheel_hold", CONTROL, { stopExpression: STOP, players: fresh });
    holds.set(p.id, { until: now, seen: new Set(around.map((o) => o.id)) });
  }
}, 4);

world.afterEvents.playerHotbarSelectedSlotChange.subscribe(({ player }) => {
  const h = holds.get(player.id);
  if (h && system.currentTick >= h.until) holds.delete(player.id);
});
world.afterEvents.playerSpawn.subscribe(({ player }) => {
  holds.delete(player.id);
  for (const h of holds.values()) h.seen.delete(player.id);
});
world.afterEvents.playerLeave.subscribe(({ playerId }) => {
  holds.delete(playerId);
  for (const h of holds.values()) h.seen.delete(playerId);
});
world.afterEvents.itemUse.subscribe(({ source, itemStack }) => {
  if (itemStack?.typeId !== WHEEL || source?.typeId !== "minecraft:player") return;
  const why = call(source, true);
  if (why) source.onScreenDisplay.setActionBar(`\u00a76${why}`);
  else source.startItemCooldown("jujutsu_wheel", COOL);
});
