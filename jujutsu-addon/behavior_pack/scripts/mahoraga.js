import { world, system, EntityDamageCause } from "@minecraft/server";
import { CASTS, LONG } from "./mahoraga_data.js";
import { SKILLS } from "./mahoraga_skills.js";
import { NS, RAD, alive, chest, clamp, dist, facing, fighting, flat, ground, hit, onLoad, place, players, rand, sees, stopped, sub, task, up, wallAhead, wrap, yawTo } from "./core.js";
import { blow, fall } from "./mahoraga_vfx.js";
import { clearFog, prop, sound, tidyFog } from "./vfx.js";
import { pref, rule } from "./rules.js";

export const ID = `${NS}mahoraga`;
const SIGHT = 40;
const THINK = 5;
const GAP = [55, 95];
const GRUDGE = 600;
const DIFF = { Peaceful: 0, Easy: 0.6, Normal: 1, Hard: 1.4 };
export const RESIST = [0, 0.3, 0.55, 0.8];
export const NEEDED = 90;
const HEAL = 0.05;
const KINDS = {
  blows: ["entityAttack", "contact", "thorns", "maceSmash", "ramAttack", "charging", "piston", "anvil", "fallingBlock", "stalactite", "stalagmite"],
  projectiles: ["projectile", "fireworks"],
  fire: ["fire", "fireTick", "lava", "magma", "campfire", "soulCampfire", "temperature"],
  explosions: ["blockExplosion", "entityExplosion"],
  sorcery: ["magic", "wither", "sonicBoom", "lightning", "freezing"],
  infinity: [],
};
const KIND = Object.fromEntries(Object.entries(KINDS).flatMap(([k, l]) => l.map((c) => [c, k])));
const TURNS = 8;

const states = new Map();
export const stateOf = (e) => states.get(e.id);
export const kinds = Object.keys(KINDS);
export const still = (e, ticks) => {
  const s = know(e);
  if (s) s.free = system.currentTick + ticks;
};
export const hooks = { cast: [], struck: [], over: [], learn: [] };

function tell(name, ...about) {
  for (const f of hooks[name]) {
    try {
      f(...about);
    } catch (err) {
      console.warn(`jujutsu: ${name} ${err}\n${err?.stack ?? ""}`);
    }
  }
}

export const everyone = () => [...states.values()].map((s) => s.e).filter(alive);

export function closest(p, r = 64) {
  const near = everyone().filter((e) => e.dimension.id === p.dimension.id && dist(e.location, p.location) < r);
  return near.sort((a, b) => dist(a.location, p.location) - dist(b.location, p.location))[0];
}

function know(e) {
  if (!e?.isValid || e.typeId !== ID) return undefined;
  if (states.has(e.id)) return states.get(e.id);
  const s = { e, cd: {}, free: system.currentTick + 40, cast: undefined, foes: new Map(), wait: [], adapt: {} };
  try {
    s.adapt = JSON.parse(String(e.getDynamicProperty("adapt") ?? "{}"));
  } catch {}
  states.set(e.id, s);
  prop(e, "cast", 0);
  try {
    e.triggerEvent(`${NS}cast_end`);
  } catch {}
  return s;
}

function hostile(s, e) {
  if (!e?.isValid || e.id === s.e.id || e.typeId === ID) return false;
  if (e.typeId === "minecraft:player") return fighting(e);
  if (e.getComponent("minecraft:tameable")?.isTamed || e.getComponent("minecraft:is_tamed")) return true;
  return (s.foes.get(e.id) ?? -1e9) > system.currentTick - GRUDGE;
}

function foes(s, at, r) {
  let near = [];
  try {
    near = s.e.dimension.getEntities({ location: at, maxDistance: r, excludeFamilies: ["jujutsu_fx", "inanimate", "mahoraga"] });
  } catch {}
  return near.filter((e) => hostile(s, e) && alive(e));
}

function target(s) {
  const at = s.e.location;
  const eye = s.e.getHeadLocation();
  let best;
  for (const e of foes(s, at, SIGHT)) {
    const d = dist(e.location, at) - (e.typeId === "minecraft:player" ? 6 : 0) - ((s.foes.get(e.id) ?? -1e9) > system.currentTick - 200 ? 4 : 0);
    if ((!best || d < best.d) && sees(s.e.dimension, eye, chest(e))) best = { e, d };
  }
  return best?.e;
}

function wound(s, e, name, amount, { from, push = 0, lift = 0, seen } = {}) {
  if (seen?.has(e.id)) return;
  seen?.add(e.id);
  const k = DIFF[world.getDifficulty()] ?? 1;
  if (!k || !e.isValid) return;
  hit(e, name, amount * k, { cause: EntityDamageCause.entityAttack, damagingEntity: s.e });
  if ((!push && !lift) || !e.isValid || system.currentTick - (stopped.get(e.id) ?? -99) < 10) return;
  const d = sub(e.location, from ?? s.e.location);
  const n = Math.hypot(d.x, d.z) || 1;
  try {
    e.applyKnockback({ x: (d.x / n) * push, z: (d.z / n) * push }, lift);
  } catch {}
}

const health = (e) => {
  try {
    return e.isValid ? (e.getComponent("minecraft:health")?.currentValue ?? 0) : 0;
  } catch {
    return 0;
  }
};

function say(at, dim, text, r = 48) {
  for (const p of players(dim, at, r)) {
    if (!pref(p, "names")) continue;
    try {
      p.onScreenDisplay.setActionBar(text);
    } catch {}
  }
}

class Cast {
  constructor(s, name, foe) {
    this.s = s;
    this.name = name;
    this.e = s.e;
    this.dim = s.e.dimension;
    this.foe = foe;
    this.yaw = foe ? yawTo(s.e.location, foe.location) : s.e.getRotation().y;
    this.t = 0;
    this.marks = {};
    this.struck = new Set();
    this.since = system.currentTick;
  }
  get pos() {
    return this.e.location;
  }
  at(k) {
    return place(this.pos, this.yaw, k);
  }
  floor(k) {
    const at = this.at(k);
    const g = ground(this.dim, at, 3, 9);
    return g ? { x: g.x, y: g.y, z: g.z } : at;
  }
  targetAt() {
    return this.foe?.isValid ? this.foe.location : undefined;
  }
  foes(at, r) {
    return foes(this.s, at, r);
  }
  hurt(e, dmg, o) {
    if (o?.seen?.has(e.id)) return;
    const before = health(e);
    wound(this.s, e, this.name, dmg * rule("damage"), o);
    if (health(e) >= before) return;
    if (!this.struck.has(e.id)) tell("struck", this, e);
    this.struck.add(e.id);
  }
  face(to, most) {
    this.yaw = wrap(this.yaw + clamp(wrap(yawTo(this.pos, to) - this.yaw), -most, most));
  }
  aim(from) {
    const flatAim = facing(this.yaw);
    if (!this.foe?.isValid) return flatAim;
    const d = sub(chest(this.foe), from);
    const tilt = clamp(Math.atan2(d.y, Math.hypot(d.x, d.z)), -30 * RAD, 30 * RAD);
    return { x: flatAim.x * Math.cos(tilt), y: Math.sin(tilt), z: flatAim.z * Math.cos(tilt) };
  }
  lead(ticks) {
    if (!this.foe?.isValid) return undefined;
    const v = this.foe.getVelocity();
    const at = this.foe.location;
    return { x: at.x + clamp(v.x * ticks, -6, 6), y: at.y + 0.6, z: at.z + clamp(v.z * ticks, -6, 6) };
  }
  sound(id, volume, pitch, at = this.pos) {
    sound(this.dim, id, at, volume, pitch);
  }
  later(n, f) {
    this.watch((t) => {
      if (t < n) return true;
      f();
      return false;
    }, n + 2);
  }
  watch(f, most) {
    task(f, most);
  }
  move(v) {
    try {
      this.e.clearVelocity();
      this.e.applyImpulse(v);
    } catch {}
  }
  settle(at) {
    try {
      this.e.clearVelocity();
      if (dist(this.pos, at) > 0.6) this.e.teleport(at, { rotation: { x: 0, y: this.yaw } });
    } catch {}
  }
  notch() {
    prop(this.e, "turn", (Number(this.e.getProperty(`${NS}turn`) ?? 0) + 1) % TURNS);
  }
}

function finish(s) {
  const c = s.cast;
  if (!c) return;
  s.cast = undefined;
  try {
    SKILLS[c.name].end?.(c);
  } catch {}
  s.cd[c.name] = system.currentTick + SKILLS[c.name].cd;
  const rage = s.e.isValid && share(s.e) < 0.5 ? 0.65 : 1;
  s.free = system.currentTick + (c.name === "adapt" ? 12 : rand(...GAP) * rage * rule("pace"));
  if (!s.e.isValid) return;
  prop(s.e, "cast", 0);
  try {
    s.e.triggerEvent(`${NS}cast_end`);
  } catch {}
}

export function cast(e, name, foe = undefined) {
  const s = know(e);
  const k = SKILLS[name];
  if (!s || !k || s.cast || !alive(e)) return undefined;
  const c = new Cast(s, name, foe ?? target(s));
  s.cast = c;
  prop(e, "cast", CASTS.indexOf(name) + 1);
  try {
    e.triggerEvent(`${NS}cast_start`);
  } catch {}
  if (name !== "adapt") say(e.location, e.dimension, `${k.tint}\u2726 ${k.title} \u2726`);
  tell("cast", c);
  return c;
}

function run(s) {
  const c = s.cast;
  const k = SKILLS[c.name];
  if (c.t > LONG[c.name]) {
    finish(s);
    return tell("over", c);
  }
  if (c.t <= k.turn[0] && c.foe?.isValid) c.face(c.foe.location, k.turn[1]);
  try {
    s.e.setRotation({ x: 0, y: c.yaw });
  } catch {}
  try {
    k.step(c, c.t);
  } catch (err) {
    console.warn(`jujutsu: ${c.name} ${err}\n${err?.stack ?? ""}`);
    return finish(s);
  }
  c.t++;
  return undefined;
}

const share = (e) => {
  const h = e.getComponent("minecraft:health");
  return h ? h.currentValue / h.effectiveMax : 0;
};

function fits(s, name, foe) {
  const k = SKILLS[name];
  const now = system.currentTick;
  if (!k.weight || (s.cd[name] ?? 0) > now) return false;
  if (k.below && share(s.e) > k.below) return false;
  const at = s.e.location;
  const d = flat(at, foe.location);
  if (d < k.near || d > k.far || Math.abs(at.y - foe.location.y) > 9) return false;
  const roof = (from) => wallAhead(s.e.dimension, from, { x: 0, y: 1, z: 0 }, 24)?.d ?? 24;
  if (k.room && (roof(up(at, 3.9)) < k.room || roof(up(foe.location, 1.9)) < k.room || !s.e.isOnGround)) return false;
  if (k.sky && roof(up(foe.location, 1)) < k.sky) return false;
  return true;
}

function think(s) {
  const now = system.currentTick;
  if (s.cast || now < s.free || now < (s.held ?? 0) || !DIFF[world.getDifficulty()] || s.e.isInWater) return;
  if (s.wait.length) {
    const kind = s.wait.shift();
    const c = cast(s.e, "adapt");
    if (c) c.adapt = () => learn(s, kind);
    return;
  }
  const foe = target(s);
  if (!foe) return;
  const list = Object.keys(SKILLS).filter((n) => fits(s, n, foe));
  const total = list.reduce((a, n) => a + SKILLS[n].weight * (n === s.last ? 0.35 : 1), 0);
  let r = Math.random() * total;
  for (const n of list) {
    r -= SKILLS[n].weight * (n === s.last ? 0.35 : 1);
    if (r <= 0) {
      s.last = n;
      cast(s.e, n, foe);
      return;
    }
  }
}

function learn(s, kind) {
  const a = (s.adapt[kind] ??= { lv: 0, sum: 0 });
  a.lv = Math.min(RESIST.length - 1, a.lv + 1);
  a.sum = 0;
  const lost = [];
  for (const [k, v] of Object.entries(s.adapt)) {
    if (k === kind) continue;
    if (v.lv) lost.push(k);
    v.lv = Math.max(0, v.lv - 1);
    v.sum = 0;
  }
  try {
    s.e.setDynamicProperty("adapt", JSON.stringify(s.adapt));
    const h = s.e.getComponent("minecraft:health");
    h.setCurrentValue(Math.min(h.effectiveMax, h.currentValue + h.effectiveMax * HEAL));
  } catch {}
  const pct = Math.round(RESIST[a.lv] * 100);
  say(s.e.location, s.e.dimension, `\u00a76\u2726 The wheel turns: Mahoraga adapts to ${kind} \u00a7e(${pct}%)`);
  tell("learn", { e: s.e, kind, lv: a.lv, by: world.getAllPlayers().find((p) => p.id === s.by?.[kind]), lost });
}

function strained(s, kind, amount) {
  const a = (s.adapt[kind] ??= { lv: 0, sum: 0 });
  a.sum += amount;
  if (a.sum >= NEEDED && a.lv < RESIST.length - 1 && !s.wait.includes(kind) && s.cast?.name !== "adapt") {
    a.sum = 0;
    s.wait.push(kind);
    s.free = Math.min(s.free, system.currentTick + 5);
  }
  return RESIST[a.lv];
}

export function strain(e, kind, amount, by) {
  const s = states.get(e.id);
  if (!s || !rule("adapt")) return 0;
  (s.by ??= {})[kind] = by.id;
  return strained(s, kind, amount);
}

export function hold(e, ticks) {
  const s = know(e);
  if (!s) return;
  finish(s);
  s.held = system.currentTick + ticks;
}

export function turnTo(e, kind, by) {
  const s = know(e);
  if (!s) return;
  (s.by ??= {})[kind] = by.id;
  s.wait = [kind];
  s.held = 0;
  s.free = system.currentTick;
}

export const knows = (e, kind) => (rule("adapt") ? RESIST[states.get(e.id)?.adapt[kind]?.lv ?? 0] : 0);

world.beforeEvents.entityHurt.subscribe((ev) => {
  const e = ev.hurtEntity;
  if (e.typeId !== ID) return;
  const s = states.get(e.id);
  if (!s) return;
  const from = ev.damageSource.damagingEntity;
  if (from && from.id !== e.id) s.foes.set(from.id, system.currentTick);
  const kind = KIND[ev.damageSource.cause];
  if (!kind || !rule("adapt")) return;
  if (from?.typeId === "minecraft:player") (s.by ??= {})[kind] = from.id;
  ev.damage *= 1 - strained(s, kind, ev.damage);
});

const lost = new Map();

function drop(id) {
  const s = states.get(id);
  if (!s) return;
  finish(s);
  states.delete(id);
  lost.set(id, s);
  if (!states.size) tidyFog(true);
}

function die(id) {
  drop(id);
  const s = lost.get(id);
  lost.delete(id);
  if (s?.at) fall(s.dim, s.at);
}

world.afterEvents.entitySpawn.subscribe(({ entity }) => {
  try {
    know(entity);
  } catch {}
});
world.afterEvents.entityLoad.subscribe(({ entity }) => know(entity));
world.afterEvents.entityDie.subscribe(({ deadEntity }) => {
  try {
    die(deadEntity.id);
  } catch {}
});
world.afterEvents.entityHitEntity.subscribe(({ damagingEntity, hitEntity }) => {
  try {
    if (!states.has(damagingEntity.id) || !hitEntity.isValid) return;
    blow(hitEntity.dimension, chest(hitEntity), share(damagingEntity) < 0.5);
  } catch {}
});
world.afterEvents.playerSpawn.subscribe(({ player }) => clearFog(player));
world.afterEvents.playerDimensionChange.subscribe(({ player }) => clearFog(player));

system.afterEvents.scriptEventReceive.subscribe(
  ({ id, message, sourceEntity }) => {
    if (id !== `${NS}skill`) return;
    const name = message.trim().toLowerCase();
    const answer = (m) => sourceEntity?.typeId === "minecraft:player" && sourceEntity.sendMessage(m);
    if (!SKILLS[name]) {
      answer(`\u00a7eSkills: ${CASTS.join(", ")}`);
      return;
    }
    const near = sourceEntity ? closest(sourceEntity) : everyone()[0];
    if (!near) answer("\u00a7eMahoraga isn't near you.");
    else if (!cast(near, name)) answer("\u00a7eHe is already using a skill.");
  },
  { namespaces: ["jujutsu"] },
);

system.runInterval(() => {
  for (const [id, s] of [...states]) {
    if (!alive(s.e)) {
      if (s.e.isValid) die(id);
      else drop(id);
      continue;
    }
    s.at = s.e.location;
    s.dim = s.e.dimension;
    if (s.cast) run(s);
    else if (system.currentTick % THINK === 0) think(s);
  }
  if (system.currentTick % 10 === 0) tidyFog();
  if (system.currentTick % 200 === 0) lost.clear();
}, 1);

onLoad(() => {
  for (const d of ["overworld", "nether", "the_end"]) {
    for (const e of world.getDimension(d).getEntities({ type: ID })) know(e);
  }
  for (const p of world.getAllPlayers()) clearFog(p);
});
