import { EntityDamageCause, GameMode, ItemLockMode, ItemStack, system, world } from "@minecraft/server";
import { NS, alive, chest, clamp, dist, fighting, hit, later, len, mul, sub, unit } from "./core.js";
import { clanOf, craftOf, thrift } from "./clans.js";
import { energyOf, spend } from "./energy.js";
import { sheltered } from "./traits.js";
import { watching } from "./awaken.js";
import { rule } from "./rules.js";
import { gone } from "./vfx.js";

const POSE = "animation.jujutsu.player.";
const CONTROL = "jujutsu_pose";
const AGAINST = 0.4;
const LEFT = "arts_left";
const HEAVY = ["minecraft:warden", "minecraft:wither", "minecraft:ender_dragon", "minecraft:elder_guardian", "minecraft:ravager", `${NS}mahoraga`];
const SKIP = ["minecraft:item", "minecraft:xp_orb", "minecraft:arrow", "minecraft:armor_stand", "minecraft:painting", "minecraft:npc", "minecraft:thrown_trident"];
export const ARTS = {};
const FACES = {};
const cools = new Map();
const busy = new Map();
const burnt = new Map();
const frozen = new Map();
const told = new Set();
export const quits = [];

export function teach(craft, table) {
  for (const [id, art] of Object.entries(table)) {
    ARTS[id] = { ...art, id, craft };
    for (const f of [id, ...(art.faces ?? [])]) FACES[NS + f] = id;
  }
}

export const known = (p) => {
  const craft = craftOf(p);
  return craft ? Object.keys(ARTS).filter((id) => ARTS[id].craft === craft) : [];
};
export const owns = (p, id) => ARTS[id]?.craft === craftOf(p) && !!craftOf(p);

function resting(p) {
  try {
    const v = JSON.parse(String(p.getDynamicProperty(LEFT) ?? "[]"));
    return Array.isArray(v) ? v : [];
  } catch {
    return [];
  }
}
export const carried = (p, id) => !resting(p).includes(id);
export function carry(p, id, on) {
  const rest = resting(p).filter((n) => n !== id);
  if (!on) rest.push(id);
  p.setDynamicProperty(LEFT, rest.length ? JSON.stringify(rest) : undefined);
  kit(p);
}

const bag = (p) => {
  try {
    return p.getComponent("minecraft:inventory")?.container;
  } catch {
    return undefined;
  }
};
const pointer = (p) => {
  try {
    return p.getComponent("minecraft:cursor_inventory")?.item?.typeId;
  } catch {
    return undefined;
  }
};

function bound(typeId) {
  const item = new ItemStack(typeId, 1);
  item.lockMode = ItemLockMode.inventory;
  item.keepOnDeath = true;
  return item;
}

export function kit(p) {
  const inv = bag(p);
  if (!inv) return;
  const want = known(p).filter((id) => carried(p, id));
  const seen = new Set([FACES[pointer(p)]]);
  for (let i = 0; i < inv.size; i++) {
    const item = inv.getItem(i);
    const id = FACES[item?.typeId];
    if (!id) continue;
    if (!want.includes(id) || seen.has(id)) {
      inv.setItem(i, undefined);
      continue;
    }
    seen.add(id);
    const face = NS + (ARTS[id].face?.(p) ?? id);
    if (item.typeId !== face || item.lockMode !== ItemLockMode.inventory || !item.keepOnDeath) inv.setItem(i, bound(face));
  }
  const lacks = want.filter((id) => !seen.has(id));
  for (const id of lacks) {
    let at;
    for (let i = 0; i < inv.size && at === undefined; i++) if (!inv.getItem(i)) at = i;
    if (at === undefined) {
      if (!told.has(p.id)) p.sendMessage("\u00a7c\u2756 \u00a77Your inventory is full. Make room, and the skills of your technique will appear in it.");
      told.add(p.id);
      return;
    }
    inv.setItem(at, bound(NS + (ARTS[id].face?.(p) ?? id)));
  }
  if (!lacks.length) told.delete(p.id);
}

export const free = (p) => p.getGameMode() === GameMode.Creative;
export const price = (p, id) => Math.ceil((ARTS[id].cost ?? 0) * thrift(p));
export const waits = (p, id) => Math.max(0, (cools.get(p.id)?.[id] ?? 0) - system.currentTick);
export const burn = (p) => Math.max(0, (burnt.get(p.id) ?? 0) - system.currentTick);
export const holdStill = (e, ticks) => frozen.set(e.id, system.currentTick + ticks);
export const letGo = (e) => frozen.delete(e.id);
export const isStill = (e) => (frozen.get(e.id) ?? 0) > system.currentTick;

export function rest(p, id, ticks) {
  if (!cools.has(p.id)) cools.set(p.id, {});
  cools.get(p.id)[id] = system.currentTick + ticks;
  try {
    p.startItemCooldown(`jujutsu_${id}`, ticks);
  } catch {}
}

export function burnOut(p, ticks) {
  burnt.set(p.id, system.currentTick + ticks);
  for (const id of known(p)) if (waits(p, id) < ticks) rest(p, id, ticks);
}

export function pose(p, name) {
  try {
    p.playAnimation(POSE + name, { controller: CONTROL, blendOutTime: 0.15 });
    p.playAnimation(`${POSE}${name}.fp`, { controller: `${CONTROL}_fp`, blendOutTime: 0.1 });
  } catch {}
}

export function root(p, ticks, much = 3) {
  try {
    p.addEffect("slowness", ticks, { amplifier: much, showParticles: false });
  } catch {}
}

const secs = (ticks) => `${Math.ceil(ticks / 20)} s`;

export function cast(p, id) {
  const art = ARTS[id];
  if (!art || !owns(p, id)) return "This technique isn't yours";
  if (!alive(p) || watching(p) || (busy.get(p.id) ?? 0) > system.currentTick) return "";
  if (isStill(p)) return "You can't move";
  if (burn(p)) return `Your technique is burnt out for ${secs(burn(p))}`;
  if (waits(p, id)) return `${art.title} comes back in ${secs(waits(p, id))}`;
  const no = art.ready?.(p);
  if (no) return no;
  const cost = free(p) || art.off?.(p) ? 0 : price(p, id);
  if (energyOf(p) < cost) return `${art.title} needs ${cost} cursed energy`;
  if (cost) spend(p, cost);
  busy.set(p.id, system.currentTick + (art.busy ?? art.long));
  pose(p, id);
  rest(p, id, free(p) ? Math.min(art.cool, art.long + 10) : art.cool);
  art.run({ p, id, art, dim: p.dimension });
  return undefined;
}

export const going = (c) => c.p.isValid && alive(c.p) && c.p.dimension.id === c.dim.id && !watching(c.p) && !isStill(c.p);

function mine(p, e) {
  for (const k of ["minecraft:tameable", "minecraft:tamemount", "minecraft:is_tamed"]) {
    try {
      if (e.getComponent(k)?.tamedToPlayerId === p.id) return true;
    } catch {}
  }
  return false;
}

export function prey(p, e) {
  if (!alive(e) || e.id === p.id || SKIP.includes(e.typeId)) return false;
  if (e.typeId === "minecraft:player") return world.gameRules.pvp && fighting(e) && !sheltered(e) && !watching(e);
  return !mine(p, e);
}

export function around(p, dim, at, r) {
  let all = [];
  try {
    all = dim.getEntities({ location: at, maxDistance: r + 3, excludeFamilies: ["jujutsu_fx", "inanimate"] });
  } catch {}
  return all.filter((e) => prey(p, e) && dist(chest(e), at) < r + girth(e));
}

const girth = (e) => (HEAVY.includes(e.typeId) ? 1.4 : 0.3);

export function along(p, dim, a, b, r) {
  const way = sub(b, a);
  const n = Math.max(0.01, len(way));
  const d = mul(way, 1 / n);
  const mid = { x: (a.x + b.x) / 2, y: (a.y + b.y) / 2, z: (a.z + b.z) / 2 };
  return around(p, dim, mid, n / 2 + r)
    .map((e) => {
      const to = sub(chest(e), a);
      const t = clamp(to.x * d.x + to.y * d.y + to.z * d.z, 0, n);
      return { e, t, d: Math.hypot(to.x - d.x * t, to.y - d.y * t, to.z - d.z * t) };
    })
    .filter((h) => h.d < r + girth(h.e))
    .sort((u, v) => u.t - v.t);
}

export function wound(p, e, name, amount) {
  const k = rule("damage") * (e.typeId === "minecraft:player" ? AGAINST : 1);
  return hit(e, name, amount * k, { cause: EntityDamageCause.magic, damagingEntity: p });
}

export const heavy = (e) => HEAVY.includes(e.typeId);

export const moors = [];

export function drag(e, v) {
  if (heavy(e) || moors.some((f) => f(e))) return;
  try {
    if (e.typeId === "minecraft:player") {
      e.applyKnockback({ x: v.x, z: v.z }, v.y);
      return;
    }
    e.clearVelocity();
    e.applyImpulse(v);
  } catch {}
}

export function shove(e, from, push, lift) {
  if (!e.isValid) return;
  const d = sub(chest(e), from);
  const w = unit({ x: d.x, y: 0, z: d.z });
  drag(e, { x: w.x * push, y: lift, z: w.z * push });
}

world.afterEvents.itemUse.subscribe(({ source, itemStack }) => {
  const id = FACES[itemStack?.typeId];
  if (!id || source?.typeId !== "minecraft:player") return;
  const why = cast(source, id);
  if (why) source.onScreenDisplay.setActionBar(`\u00a77${why}`);
});

function lift(entity) {
  try {
    if (entity?.typeId === "minecraft:item" && FACES[entity.getComponent("minecraft:item")?.itemStack.typeId]) gone(entity);
  } catch {}
}
world.afterEvents.entitySpawn.subscribe(({ entity }) => lift(entity));
world.afterEvents.entityLoad.subscribe(({ entity }) => lift(entity));

const clans = new Map();
system.runInterval(() => {
  const now = system.currentTick;
  for (const p of world.getAllPlayers()) {
    if (!alive(p)) continue;
    const c = clanOf(p);
    if (clans.has(p.id) && clans.get(p.id) !== c) for (const f of quits) f(p);
    clans.set(p.id, c);
    if (!watching(p)) kit(p);
  }
  for (const [id, until] of frozen) if (now > until) frozen.delete(id);
  for (const [id, until] of burnt) {
    if (now < until) continue;
    burnt.delete(id);
    const p = world.getAllPlayers().find((o) => o.id === id);
    if (p && known(p).length) p.onScreenDisplay.setActionBar("\u00a7bYour technique is back");
  }
  if (now % 1200 < 20) for (const [id, all] of cools) if (Object.values(all).every((t) => t < now)) cools.delete(id);
}, 20);

world.afterEvents.playerSpawn.subscribe(({ player, initialSpawn }) => {
  if (!initialSpawn) return;
  later(20, () => {
    if (!player.isValid) return;
    for (const id of known(player)) if (waits(player, id)) rest(player, id, waits(player, id));
  });
});
world.afterEvents.playerLeave.subscribe(({ playerId }) => {
  for (const m of [busy, clans]) m.delete(playerId);
  told.delete(playerId);
});
