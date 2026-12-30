import { world, system, EntityDamageCause } from "@minecraft/server";
import { FORM_TAG, add, around, dot, isPlayer, len, mul, pjson, pjsonSet, rayBlock, say, sub, task, valid } from "./core.js";
import { formStack, stripFormItems } from "./fruits.js";
import { IDLES, LASTS } from "./pose_data.js";

export const UP = { x: 0, y: 1, z: 0 };
export const DIMS = ["minecraft:overworld", "minecraft:nether", "minecraft:the_end"];
const liveFx = new Set();
const rides = new Map();
const rideTypes = new Set();
const held = new Map();

export const yawOf = (dir) => (Math.atan2(-dir.x, dir.z) * 180) / Math.PI;
export const feet = (e) => add(e.location, { x: 0, y: 0.1, z: 0 });
export const aims = new Map();
export const look = (e) => aims.get(e.id)?.dir ?? e.getViewDirection();

export function spawnFx(dim, id, loc, size = 1) {
  let e;
  try {
    e = dim.spawnEntity(id, loc);
  } catch {
    return undefined;
  }
  try {
    e.setProperty("truepiece:size", Math.min(8, Math.max(0.25, size)));
  } catch {}
  liveFx.add(e.id);
  return e;
}

export function killFx(e) {
  if (!e) return;
  liveFx.delete(e.id);
  try {
    if (e.isValid) e.remove();
  } catch {}
}

export function cone(p, eye, dir, reach, cosMin) {
  return around(p, add(eye, mul(dir, reach / 2)), reach / 2 + 2).filter((e) => {
    const to = sub(add(e.location, { x: 0, y: 0.9, z: 0 }), eye);
    const d = len(to);
    if (d < 0.6) return true;
    if (d > reach + 1) return false;
    const n = mul(to, 1 / d);
    if (dot(n, dir) < cosMin) return false;
    return !rayBlock(p.dimension, eye, n, d - 0.6);
  });
}

export function shake(dim, at, power, secs, r) {
  for (const q of dim.getPlayers({ location: at, maxDistance: r })) {
    const k = Math.max(0.15, 1 - len(sub(q.location, at)) / r);
    try {
      q.runCommand(`camerashake add @s ${(power * k).toFixed(2)} ${secs} positional`);
    } catch {}
  }
}

export function grow(e, from = 0.15, ticks = 16) {
  try {
    e.setProperty("truepiece:grow", from);
  } catch {}
  task((t) => {
    if (!valid(e)) return false;
    const k = Math.min(1, (t + 1) / ticks);
    try {
      e.setProperty("truepiece:grow", Math.min(1, from + (1 - from) * (1 - (1 - k) ** 3)));
    } catch {}
    if (k >= 1) return false;
  }, ticks + 4);
}

export function holdProp(e, key, value, rest, ticks) {
  const id = `${e.id}|${key}`;
  const until = system.currentTick + ticks;
  held.set(id, Math.max(held.get(id) ?? 0, until));
  try {
    e.setProperty(key, value);
  } catch {}
  task(() => {
    if (!valid(e)) {
      held.delete(id);
      return false;
    }
    if (system.currentTick < (held.get(id) ?? 0)) return;
    held.delete(id);
    try {
      e.setProperty(key, rest);
    } catch {}
    return false;
  }, ticks + 2);
}

const posed = new Map();
const quiet = new Map();
const stances = new Map();
const STANCE = "truepiece_stance";
const IDLE = "truepiece_idle";
const REST = 100;
const STILL = 0.02;
const DRIFT = 0.1;
const AFLOAT = new Set(["dragon"]);

export function offChest(id) {
  return `!q.is_item_name_any('slot.armor.chest', 0, '${id}')`;
}

function play(p, name, controller, options = {}) {
  try {
    p.playAnimation(`animation.truepiece.player.${name}`, { controller, ...options });
  } catch {}
}

export function hush(p, ticks) {
  quiet.set(p.id, system.currentTick + ticks);
  dropStance(p);
}

export function dropStance(p) {
  if (!stances.delete(p.id) || !valid(p)) return;
  play(p, "clear", STANCE, { blendOutTime: 0.15 });
  play(p, "clear", IDLE, { blendOutTime: 0.15 });
}

export function resting(p, afloat = false) {
  try {
    const v = p.getVelocity();
    const m = p.inputInfo.getMovementVector();
    return (afloat ? Math.abs(v.y) < DRIFT : p.isOnGround) && !p.isSneaking && !ridingOn(p) && Math.hypot(v.x, v.z) < STILL && Math.hypot(m.x, m.y) < STILL;
  } catch {
    return false;
  }
}

function fidget(p, s, near, stop, kind, now) {
  const idles = IDLES[kind];
  if (!resting(p, AFLOAT.has(kind))) {
    s.next = now + REST;
    return;
  }
  if (now < s.next || !near.length) return;
  const names = Object.keys(idles).filter((n) => n !== s.last);
  s.last = names[Math.floor(Math.random() * names.length)];
  s.next = now + idles[s.last] + REST + Math.floor(Math.random() * 80);
  play(p, s.last, IDLE, {
    blendOutTime: 0.3,
    stopExpression: `${stop} || q.modified_move_speed > 0.1 || q.is_sneaking || (v.attack_time ?? 0) > 0`,
  });
}

export function keepStance(p, name, stop, kind = "") {
  const now = system.currentTick;
  if (now < (quiet.get(p.id) ?? 0)) return;
  const near = audience(p);
  let s = stances.get(p.id);
  if (s?.name !== name || s.dim !== p.dimension.id) {
    s = { name, dim: p.dimension.id, ids: new Set(), next: now + REST };
    stances.set(p.id, s);
  }
  const fresh = near.filter((o) => !s.ids.has(o.id));
  if (fresh.length) play(p, name, STANCE, { blendOutTime: 0.3, stopExpression: stop, players: fresh });
  s.ids = new Set(near.map((o) => o.id));
  if (IDLES[kind]) fidget(p, s, near, stop, kind, now);
}

function forget(id) {
  posed.delete(id);
  quiet.delete(id);
  stances.delete(id);
  giants.delete(id);
}

world.afterEvents.playerLeave.subscribe(({ playerId }) => forget(playerId));

export function pose(p, name) {
  if (isPlayer(p)) {
    if (name === "clear") posed.delete(p.id);
    else posed.set(p.id, name);
    hush(p, name in LASTS ? LASTS[name] || Infinity : 0);
  }
  const hands = name === "clear" ? name : `${name}.fp`;
  for (const [anim, controller, blendOutTime] of [[name, "truepiece_form", 0.2], [hands, "truepiece_fp", 0.1]]) {
    play(p, anim, controller, { blendOutTime });
  }
}

export function unpose(p, name) {
  if (posed.get(p.id) === name) pose(p, "clear");
}

export function wear(p, pieces) {
  const eq = p.getComponent("minecraft:equippable");
  const inv = p.getComponent("minecraft:inventory")?.container;
  if (!eq || !inv) return false;
  const moving = pieces.filter(([slot]) => {
    const it = eq.getEquipment(slot);
    return it && !it.hasTag(FORM_TAG);
  });
  if (inv.emptySlotsCount < moving.length) {
    say(p, `§cFree ${moving.length} inventory slot${moving.length > 1 ? "s" : ""} for your armour first.`);
    return false;
  }
  const stash = pjson(p, "stash", {});
  for (const [slot, id] of pieces) {
    const cur = eq.getEquipment(slot);
    if (cur && !cur.hasTag(FORM_TAG)) {
      const at = inv.firstEmptySlot();
      inv.setItem(at, cur);
      if (!stash[slot]) stash[slot] = { at, id: cur.typeId };
    }
    eq.setEquipment(slot, id ? formStack(id) : undefined);
  }
  pjsonSet(p, "stash", stash);
  return true;
}

export function shed(p, slots, why) {
  const eq = p.getComponent("minecraft:equippable");
  const inv = p.getComponent("minecraft:inventory")?.container;
  if (!eq || !inv) return;
  const stash = pjson(p, "stash", {});
  let moved = false;
  for (const slot of slots) {
    const it = eq.getEquipment(slot);
    if (!it || it.hasTag(FORM_TAG)) continue;
    const at = inv.firstEmptySlot();
    if (at === undefined) continue;
    inv.setItem(at, it);
    eq.setEquipment(slot, undefined);
    if (!stash[slot]) stash[slot] = { at, id: it.typeId };
    moved = true;
  }
  if (moved) {
    pjsonSet(p, "stash", stash);
    say(p, why);
  }
}

export function unwear(p, restore) {
  stripFormItems(p);
  const stash = pjson(p, "stash", {});
  pjsonSet(p, "stash", undefined);
  if (!restore) return;
  const eq = p.getComponent("minecraft:equippable");
  const inv = p.getComponent("minecraft:inventory")?.container;
  if (!eq || !inv) return;
  for (const [slot, s] of Object.entries(stash)) {
    if (eq.getEquipment(slot)) continue;
    let at = inv.getItem(s.at)?.typeId === s.id ? s.at : undefined;
    for (let i = 0; at === undefined && i < inv.size; i++) if (inv.getItem(i)?.typeId === s.id) at = i;
    if (at === undefined) continue;
    eq.setEquipment(slot, inv.getItem(at));
    inv.setItem(at, undefined);
  }
}

const giants = new Map();
const SIGHT = 128;

export function giant(p, name, stop, to) {
  try {
    p.playAnimation(`animation.truepiece.player.${name}`, {
      blendOutTime: 0.35,
      controller: "truepiece_giant",
      stopExpression: stop,
      ...(to ? { players: to } : {}),
    });
  } catch {}
}

function audience(p) {
  try {
    return p.dimension.getPlayers({ location: p.location, maxDistance: SIGHT });
  } catch {
    return [];
  }
}

function remember(p, near) {
  giants.set(p.id, { dim: p.dimension.id, ids: new Set(near.map((o) => o.id)) });
}

export const seenBy = (p) => remember(p, audience(p));
export const forgetGiant = (p) => giants.delete(p.id);

export function keepGiant(p, name, stop) {
  const near = audience(p);
  const seen = giants.get(p.id);
  const fresh = seen && seen.dim === p.dimension.id ? near.filter((o) => !seen.ids.has(o.id)) : near;
  if (fresh.length) giant(p, name, stop, fresh);
  remember(p, near);
}

export function ridingOn(p) {
  try {
    return p.getComponent("minecraft:riding")?.entityRidingOn;
  } catch {
    return undefined;
  }
}

export function mount(p, typeId, at, setup) {
  let e;
  try {
    e = p.dimension.spawnEntity(typeId, at, { initialRotation: p.getRotation().y });
  } catch {
    return undefined;
  }
  try {
    e.setDynamicProperty("tp:owner", p.id);
    setup?.(e);
  } catch {}
  let ok = false;
  try {
    ok = e.getComponent("minecraft:rideable").addRider(p);
  } catch {}
  if (!ok) {
    try {
      e.remove();
    } catch {}
    return undefined;
  }
  rides.set(p.id, { e, id: e.id, since: system.currentTick });
  return e;
}

export function mountOf(p) {
  const r = rides.get(p.id);
  return valid(r?.e) ? r.e : undefined;
}

export function mountAge(p, now = system.currentTick) {
  return now - (rides.get(p.id)?.since ?? now);
}

export function onMount(p) {
  const d = mountOf(p);
  const on = ridingOn(p);
  return !!d && !!on && on.id === d.id;
}

export function remount(p) {
  try {
    return !!mountOf(p)?.getComponent("minecraft:rideable").addRider(p);
  } catch {
    return false;
  }
}

export function dismiss(p) {
  const r = rides.get(p.id);
  rides.delete(p.id);
  return valid(r?.e) ? r.e : undefined;
}

const SHARED_CAUSES = [
  EntityDamageCause.entityAttack,
  EntityDamageCause.projectile,
  EntityDamageCause.entityExplosion,
  EntityDamageCause.blockExplosion,
  EntityDamageCause.magic,
  EntityDamageCause.sonicBoom,
  EntityDamageCause.maceSmash,
  EntityDamageCause.ramAttack,
];

export function mountType(typeId, share) {
  rideTypes.add(typeId);
  world.beforeEvents.entityHurt.subscribe(
    (ev) => {
      ev.cancel = true;
      const src = ev.damageSource;
      const amount = ev.damage;
      let owner;
      try {
        owner = ev.hurtEntity.getDynamicProperty("tp:owner");
      } catch {}
      if (typeof owner !== "string") return;
      system.run(() => {
        const p = world.getEntity(owner);
        if (!valid(p) || src.damagingEntity?.id === p.id) return;
        try {
          p.applyDamage(amount * share, src.damagingEntity ? { cause: src.cause, damagingEntity: src.damagingEntity } : { cause: src.cause });
        } catch {}
      });
    },
    { entityFilter: { type: typeId }, allowedDamageCauses: SHARED_CAUSES },
  );
}

system.runInterval(() => {
  const now = system.currentTick;
  for (const id of DIMS) {
    let dim;
    try {
      dim = world.getDimension(id);
    } catch {
      continue;
    }
    for (const e of dim.getEntities({ families: ["truepiece_fx"] })) {
      if (!liveFx.has(e.id)) e.remove();
    }
    for (const type of rideTypes) {
      for (const d of dim.getEntities({ type })) {
        const owner = d.getDynamicProperty("tp:owner");
        const r = typeof owner === "string" ? rides.get(owner) : undefined;
        const mine = r?.id === d.id;
        if (mine && now - r.since < 40) continue;
        const riders = d.getComponent("minecraft:rideable")?.getRiders() ?? [];
        if (mine) r.bare = riders.length ? 0 : (r.bare ?? 0) + 1;
        if (!mine || r.bare > 1) d.remove();
      }
    }
  }
}, 40);
