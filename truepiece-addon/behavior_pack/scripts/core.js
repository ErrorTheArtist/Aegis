import { world, system, MolangVariableMap, EntityDamageCause, GameMode } from "@minecraft/server";

export const MOVE_TAG = "truepiece:move";
export const TAP = 10;
export const FORM_TAG = "truepiece:form";
export const FRUIT_TAG = "truepiece:devil_fruit";
export const SKIP_FAMILIES = ["inanimate", "truepiece_fx", "truepiece_drop", "truepiece_dragon", "truepiece_mount"];
export const SKIP_TYPES = ["minecraft:item", "minecraft:xp_orb", "minecraft:arrow", "minecraft:armor_stand"];
const FX_PER_TICK = 40;

const tasks = new Set();

export function task(fn, maxTicks = 200) {
  const t = { fn, left: maxTicks, age: 0 };
  tasks.add(t);
  return t;
}

export function stopTask(t) {
  tasks.delete(t);
}

const pruned = [];

export function prune(map, stale) {
  pruned.push([map, stale]);
}

system.runInterval(() => {
  const now = system.currentTick;
  for (const [map, stale] of pruned) {
    for (const [key, value] of map) if (stale(value, now)) map.delete(key);
  }
}, 1200);

system.runInterval(() => {
  for (const t of [...tasks]) {
    let keep;
    try {
      keep = t.fn(t.age++);
    } catch (e) {
      console.warn(`[TruePiece] task stopped: ${e}`);
      keep = false;
    }
    if (keep === false || --t.left <= 0) tasks.delete(t);
  }
}, 1);

export const add = (a, b) => ({ x: a.x + b.x, y: a.y + b.y, z: a.z + b.z });
export const sub = (a, b) => ({ x: a.x - b.x, y: a.y - b.y, z: a.z - b.z });
export const mul = (a, k) => ({ x: a.x * k, y: a.y * k, z: a.z * k });
export const len = (a) => Math.hypot(a.x, a.y, a.z);
export const dist = (a, b) => len(sub(a, b));
export const dot = (a, b) => a.x * b.x + a.y * b.y + a.z * b.z;

export function norm(a) {
  const l = len(a) || 1;
  return { x: a.x / l, y: a.y / l, z: a.z / l };
}

export function flat(a) {
  return norm({ x: a.x, y: 0, z: a.z });
}

export function rotY(v, deg) {
  const r = (deg * Math.PI) / 180;
  const c = Math.cos(r);
  const s = Math.sin(r);
  return { x: v.x * c - v.z * s, y: v.y, z: v.x * s + v.z * c };
}

export function valid(e) {
  try {
    return !!e && e.isValid;
  } catch {
    return false;
  }
}

let fxTick = -1;
let fxUsed = 0;

export function fx(dim, id, loc, vars = {}, must = false) {
  const t = system.currentTick;
  if (t !== fxTick) {
    fxTick = t;
    fxUsed = 0;
  }
  if (!must && fxUsed >= FX_PER_TICK) return;
  fxUsed++;
  try {
    const m = new MolangVariableMap();
    for (const [k, v] of Object.entries(vars)) m.setFloat(`variable.${k}`, v);
    dim.spawnParticle(id, loc, m);
  } catch {}
}

export function sound(dim, id, loc, volume = 1, pitch = 1) {
  try {
    dim.playSound(id, loc, { volume, pitch });
  } catch {}
}

export function say(p, text) {
  try {
    p.onScreenDisplay.setActionBar(text);
  } catch {}
}

export function tell(p, text) {
  try {
    p.sendMessage(text);
  } catch {}
}

const settings = {
  xp_mult: { label: "Mastery XP multiplier", def: 1, min: 0.5, max: 5, step: 0.5 },
  pvp_mult: { label: "Fruit damage against players", def: 0.6, min: 0, max: 1.5, step: 0.1 },
  dragon_speed: { label: "Dragon flight speed", def: 1, min: 0.5, max: 2, step: 0.1 },
  dragon_time: { label: "Dragon form time in seconds (0 = no limit)", def: 120, min: 0, max: 600, step: 30 },
  monster_time: { label: "Monster Point time in seconds (0 = no limit)", def: 45, min: 0, max: 300, step: 15 },
  gear_time: { label: "Gear Fourth and Fifth time in seconds (0 = no limit)", def: 60, min: 0, max: 300, step: 15 },
  buddha_time: { label: "Great Buddha time in seconds (0 = no limit)", def: 60, min: 0, max: 300, step: 15 },
  light_time: { label: "Pure Light time in seconds (0 = no limit)", def: 90, min: 0, max: 600, step: 30 },
  lose_on_death: { label: "Lose your fruit when you die", def: false },
  sea_weakness: { label: "The sea drains fruit users", def: true },
  fruit_pvp: { label: "Fruit moves can hurt players", def: true },
  cutscenes: { label: "Play the Gear Fifth awakening cutscene", def: true },
  logbook: { label: "Give every player a Logbook", def: true },
  hud: { label: "Show the TruePiece HUD (HP, energy and hunger bars)", def: true },
  energy_cost: { label: "Skill energy cost (0 = skills are free)", def: 1, min: 0, max: 2, step: 0.25 },
  energy_regen: { label: "Energy regeneration speed", def: 1, min: 0.5, max: 3, step: 0.25 },
  level_xp: { label: "Level XP multiplier (0 = levels never change)", def: 1, min: 0, max: 10, step: 0.5 },
  ship_speed: { label: "Ship speed", def: 1, min: 0.5, max: 2, step: 0.1 },
  kizaru_spawn: { label: "Admiral Kizaru's natural spawn chance in percent (0 = never)", def: 100, min: 0, max: 100, step: 10 },
  kizaru_fruit: { label: "Chance Admiral Kizaru drops the Pika Pika no Mi, in percent", def: 100, min: 0, max: 100, step: 5 },
  kaido_spawn: { label: "Kaido's natural spawn chance in percent (0 = never)", def: 100, min: 0, max: 100, step: 10 },
  kaido_fruit: { label: "Chance Kaido drops the Uo Uo no Mi, Model: Seiryu, in percent", def: 100, min: 0, max: 100, step: 5 },
};

export const SETTINGS = settings;

export function setting(key) {
  const s = settings[key];
  let v;
  try {
    v = world.getDynamicProperty(`tp:set_${key}`);
  } catch {}
  if (v === undefined) return s.def;
  if (typeof s.def === "boolean") return v === true;
  return typeof v === "number" ? Math.min(s.max, Math.max(s.min, v)) : s.def;
}

export function setSetting(key, value) {
  world.setDynamicProperty(`tp:set_${key}`, value);
}

export function pget(p, key, def) {
  let v;
  try {
    v = p.getDynamicProperty(`tp:${key}`);
  } catch {}
  return v === undefined ? def : v;
}

export function pset(p, key, value) {
  try {
    p.setDynamicProperty(`tp:${key}`, value);
  } catch {}
}

export function pjson(p, key, def) {
  const v = pget(p, key, undefined);
  if (typeof v !== "string") return def;
  try {
    return JSON.parse(v);
  } catch {
    return def;
  }
}

export function pjsonSet(p, key, value) {
  pset(p, key, value === undefined ? undefined : JSON.stringify(value));
}

export function isPlayer(e) {
  return e?.typeId === "minecraft:player";
}

export function gameMode(p) {
  try {
    return p.getGameMode();
  } catch {
    return GameMode.Survival;
  }
}

export const hitHooks = [];
export const hurtMods = [];
export const hitFilters = [];
export const lastHit = new Map();
export const skillMark = { id: "", tick: -1 };

export function canHit(src, e) {
  if (!valid(e) || e.id === src.id) return false;
  if (SKIP_TYPES.includes(e.typeId)) return false;
  let health;
  try {
    health = e.getComponent("minecraft:health");
  } catch {}
  if (!health || health.currentValue <= 0) return false;
  if (isPlayer(e)) {
    const gm = gameMode(e);
    if (gm === GameMode.Creative || gm === GameMode.Spectator) return false;
    if (isPlayer(src) && (!world.gameRules.pvp || !setting("fruit_pvp"))) return false;
  }
  try {
    const tame = e.getComponent("minecraft:tameable");
    if (tame?.isTamed && tame.tamedToPlayerId === src.id) return false;
  } catch {}
  for (const f of hitFilters) {
    try {
      if (f(src, e) === false) return false;
    } catch {}
  }
  return true;
}

export function around(src, loc, r, dim = src.dimension) {
  let list = [];
  try {
    list = dim.getEntities({ location: loc, maxDistance: r, excludeFamilies: SKIP_FAMILIES, excludeTypes: SKIP_TYPES });
  } catch {}
  return list.filter((e) => canHit(src, e));
}

export function hurt(src, e, amount, opts = {}) {
  if (!canHit(src, e)) return false;
  let dmg = amount * (opts.mult ?? 1);
  for (const mod of hurtMods) {
    try {
      dmg *= mod(src, e) ?? 1;
    } catch {}
  }
  if (isPlayer(e) && isPlayer(src)) dmg *= setting("pvp_mult");
  if (dmg <= 0) return false;
  let before = dmg;
  try {
    before = e.getComponent("minecraft:health")?.currentValue ?? dmg;
  } catch {}
  let done = false;
  skillMark.id = e.id;
  skillMark.tick = system.currentTick;
  try {
    done = e.applyDamage(Math.max(0.5, dmg), { cause: opts.cause ?? EntityDamageCause.entityAttack, damagingEntity: src });
  } catch {}
  if (opts.fire) {
    try {
      e.setOnFire(opts.fire, true);
    } catch {}
  }
  if (opts.push) knock(e, opts.push.dir, opts.push.h, opts.push.v);
  if (done) {
    lastHit.set(e.id, { by: src.id, tick: system.currentTick, sword: !!opts.sword });
    for (const h of hitHooks) {
      try {
        h(src, e, dmg, Math.min(dmg, before), opts);
      } catch {}
    }
  }
  return done;
}

export function knock(e, dir, h, v) {
  try {
    e.applyKnockback({ x: dir.x * h, z: dir.z * h }, v);
  } catch {
    try {
      e.applyImpulse({ x: dir.x * h * 0.5, y: v * 0.5, z: dir.z * h * 0.5 });
    } catch {}
  }
}

export function rayBlock(dim, from, dir, max) {
  try {
    const hit = dim.getBlockFromRay(from, dir, { maxDistance: max, includeLiquidBlocks: false, includePassableBlocks: false });
    if (hit) {
      const at = add(hit.block.location, hit.faceLocation);
      return { at, dist: dist(from, at), block: hit.block };
    }
  } catch {}
  return undefined;
}

export function groundBelow(dim, loc, depth = 24) {
  const hit = rayBlock(dim, add(loc, { x: 0, y: 0.5, z: 0 }), { x: 0, y: -1, z: 0 }, depth);
  return hit ? hit.at : undefined;
}

const nofall = new Map();
prune(nofall, (until, now) => now > until);

export function noFall(p, ticks) {
  nofall.set(p.id, Math.max(nofall.get(p.id) ?? 0, system.currentTick + ticks));
}

export function safeLanding(p, maxTicks = 3600) {
  task(() => {
    if (!valid(p) || p.isOnGround) return false;
    noFall(p, 30);
    try {
      if (!p.getEffect("slow_falling")) p.addEffect("slow_falling", 40, { amplifier: 0, showParticles: false });
    } catch {}
  }, maxTicks);
}

world.beforeEvents.entityHurt.subscribe(
  (ev) => {
    const until = nofall.get(ev.hurtEntity.id);
    if (until !== undefined && system.currentTick <= until) ev.cancel = true;
  },
  { allowedDamageCauses: [EntityDamageCause.fall], entityFilter: { type: "minecraft:player" } },
);
