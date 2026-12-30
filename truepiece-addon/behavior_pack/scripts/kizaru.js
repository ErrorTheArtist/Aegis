import { world, system, EntityDamageCause, EntityInitializationCause, ItemStack } from "@minecraft/server";
import {
  add,
  around,
  canHit,
  dist,
  flat,
  fx,
  hitFilters,
  hitHooks,
  hurt,
  isPlayer,
  len,
  mul,
  rayBlock,
  setting,
  skillMark,
  sound,
  sub,
  task,
  valid,
} from "./core.js";
import { act, aims, beam, flash, jewels, kick, once, sun, sword } from "./pika.js";
import { UP, shake, yawOf } from "./kit.js";
import { bump } from "./records.js";
import { addPxp, mobScales, scaleOf } from "./stats.js";
import { vfx } from "./vfx.js";

export const KIZARU = "truepiece:kizaru";
export const BOSS_LEVEL = 50;
const SIZE = 1.3;
const MID = { x: 0, y: 1.3, z: 0 };
const SIGHT = 32;
const KEEP = 44;
const ALONE = 128;
const POW = 0.6;
const LIGHT_POW = 1.4;
const LIGHT_AT = 0.55;
const LIGHT_TICKS = 800;
const LIGHT_AGAIN = 1200;
const GLOW_TICKS = 26;
const LIGHT_BUFFS = [["speed", 1], ["resistance", 0]];
const BONUS_XP = 150;
const FOUGHT = 1200;
const FORGET = 600;
const TALK = 240;
const HEAR = 40;
const DODGE = { human: 0.35, light: 0.55 };
const FLIGHT = { mirror: 1.05, light: 1.45, max: 70, near: 3.5, ram: 2.2, past: 4, gesture: 3 };
const GAP = [24, 24];
const DIFF = { Peaceful: [0.5, 1.4], Easy: [0.75, 1.25], Normal: [1, 1], Hard: [1.25, 0.8] };
const PIKA = "truepiece:fruit_pika";

export const KIZARU_SKILLS = {
  pika_beam: { min: 3, max: 36, cd: 100, busy: 17, w: 3, run: beam },
  pika_kick: { min: 4, max: 16, cd: 140, busy: 14, w: 3, run: kick },
  pika_mirror: { min: 18, max: 44, cd: 200, busy: 0, w: 2, fly: "mirror" },
  pika_jewels: { min: 5, max: 26, cd: 300, busy: 49, w: 2, run: jewels },
  pika_flash: { min: 0, max: 10, cd: 360, busy: 17, w: 2, run: flash },
  light_sword: { min: 0, max: 6, cd: 160, busy: 30, w: 4, run: sword, blade: true },
  light_flight: { min: 6, max: 44, cd: 160, busy: 0, w: 2, fly: "light" },
  light_sun: { min: 7, max: 32, cd: 400, busy: 26, w: 2, run: sun },
};
export const KIZARU_SETS = {
  human: ["pika_beam", "pika_kick", "pika_mirror", "pika_jewels", "pika_flash"],
  light: ["pika_beam", "pika_jewels", "light_sword", "light_flight", "light_sun"],
};

const SAY = {
  spot: ["Ohhh~ a pirate. How scaaary~", "Mmm~ you look like trouble, you know~", "My, my~ you'd best come quietly~"],
  pika_beam: ["Bright, isn't it~?", "Just a little light~"],
  pika_kick: ["Too slow~", "Light doesn't wait, you know~"],
  pika_mirror: ["Hold still~", "I'm already there~"],
  pika_jewels: ["Here comes a shower~", "Try dodging these~"],
  pika_flash: ["Don't look~", "Ohh~ too bright for you~?"],
  glow: ["Ohhh~ now you've done it~", "I suppose I'll get a little serious~"],
  light_sword: ["A sword of light, you know~", "Ama no Murakumo~"],
  light_flight: ["Can you see me~?", "Faster than you think~"],
  light_sun: ["Shall I light up the sky~?", "Amaterasu~"],
  kill: ["Justice, at the speed of light~", "Ahh~ that's that, then~"],
  down: ["Ohhh~ how scary... you're strong, you know~", "Mmm~ headquarters won't like this~"],
};

const admirals = new Map();
const skillHit = new Map();

function health(e) {
  try {
    return e.getComponent("minecraft:health");
  } catch {
    return undefined;
  }
}

function alive(e) {
  const h = valid(e) && health(e);
  return !!h && h.currentValue > 0;
}

function prop(k, key, v) {
  try {
    if (k.getProperty(key) !== v) k.setProperty(key, v);
  } catch {}
}

function difficulty() {
  try {
    return String(world.getDifficulty());
  } catch {
    return "Normal";
  }
}

function powOf(st) {
  return POW * (DIFF[difficulty()]?.[0] ?? 1) * (st.light ? LIGHT_POW : 1);
}

function cdMult() {
  return DIFF[difficulty()]?.[1] ?? 1;
}

function pick(list) {
  return list[Math.floor(Math.random() * list.length)];
}

function stateOf(k) {
  let st = admirals.get(k.id);
  if (!st) {
    st = { k, cds: {}, free: system.currentTick + 20, light: 0, lightReady: 0, foes: new Map(), hitters: new Map(), seen: new Set(), said: -TALK };
    admirals.set(k.id, st);
    prop(k, "truepiece:mode", 0);
    prop(k, "truepiece:cast", false);
    prop(k, "truepiece:blade", false);
  }
  st.k = k;
  try {
    st.at = k.location;
    st.dim = k.dimension;
  } catch {}
  return st;
}

export function admiralOf(k) {
  return admirals.get(k?.id);
}

function forget(st) {
  admirals.delete(st.k.id);
  aims.delete(st.k.id);
}

function later(k, delay, fn) {
  task((t) => {
    if (!alive(k)) return false;
    if (t < delay) return;
    fn();
    return false;
  }, delay + 2);
}

function line(st, key, force = false) {
  const now = system.currentTick;
  if (!force && now - st.said < TALK) return;
  const text = pick(SAY[key] ?? []);
  if (!text) return;
  st.said = now;
  let dim = st.dim;
  let at = st.at;
  try {
    if (valid(st.k)) {
      dim = st.k.dimension;
      at = st.k.location;
    }
  } catch {}
  let near = [];
  try {
    near = dim.getPlayers({ location: at, maxDistance: HEAR });
  } catch {}
  for (const p of near) {
    try {
      p.sendMessage(`§eAdmiral Kizaru§7: §f${text}`);
    } catch {}
  }
}

function eyeOf(e) {
  try {
    return e.getHeadLocation();
  } catch {
    return add(e.location, UP);
  }
}

function middle(e) {
  return isPlayer(e) ? add(e.location, { x: 0, y: 1.1, z: 0 }) : add(e.location, { x: 0, y: 0.9, z: 0 });
}

function sees(k, e) {
  const from = eyeOf(k);
  const to = sub(eyeOf(e), from);
  const d = len(to);
  if (d < 1) return true;
  return !rayBlock(k.dimension, from, mul(to, 1 / d), d - 0.5);
}

function fair(k, e) {
  try {
    return valid(e) && e.dimension.id === k.dimension.id && canHit(k, e);
  } catch {
    return false;
  }
}

function targetOf(st, now) {
  const k = st.k;
  const cur = st.target && world.getEntity(st.target);
  if (cur && fair(k, cur) && dist(cur.location, k.location) <= KEEP) return cur;
  st.target = undefined;
  let best;
  let near = Infinity;
  let players = [];
  try {
    players = k.dimension.getPlayers({ location: k.location, maxDistance: SIGHT });
  } catch {}
  for (const p of players) {
    if (!fair(k, p)) continue;
    const d = dist(p.location, k.location);
    if (d < near && (d < 6 || sees(k, p))) {
      best = p;
      near = d;
    }
  }
  for (const [id, tick] of st.foes) {
    if (now - tick > FORGET) {
      st.foes.delete(id);
      continue;
    }
    const e = world.getEntity(id);
    if (!e || !fair(k, e)) continue;
    const d = dist(e.location, k.location);
    if (d < near && d <= KEEP) {
      best = e;
      near = d;
    }
  }
  if (best) st.target = best.id;
  return best;
}

function aim(st, t) {
  const k = st.k;
  const to = sub(middle(t), eyeOf(k));
  const d = len(to);
  const dir = d > 0.01 ? mul(to, 1 / d) : flat(sub(t.location, k.location));
  aims.set(k.id, { dir, size: SIZE });
  return dir;
}

function face(st) {
  const a = aims.get(st.k.id);
  if (!a) return;
  try {
    st.k.setRotation({ x: (-Math.asin(Math.max(-1, Math.min(1, a.dir.y))) * 180) / Math.PI, y: yawOf(flat(a.dir)) });
  } catch {}
}

function hold(k, ticks) {
  try {
    k.addEffect("slowness", Math.max(1, ticks + 2), { amplifier: 6, showParticles: false });
  } catch {}
}

function release(k) {
  try {
    k.removeEffect("slowness");
  } catch {}
}

function weighted(ids) {
  let sum = 0;
  for (const id of ids) sum += KIZARU_SKILLS[id].w;
  let r = Math.random() * sum;
  for (const id of ids) {
    r -= KIZARU_SKILLS[id].w;
    if (r < 0) return id;
  }
  return ids[ids.length - 1];
}

export function choices(st, d, now = system.currentTick) {
  return KIZARU_SETS[st.light ? "light" : "human"].filter((id) => {
    const s = KIZARU_SKILLS[id];
    return (st.cds[id] ?? 0) <= now && d >= s.min && d <= s.max;
  });
}

export function castAs(k, id, t) {
  const st = stateOf(k);
  const s = KIZARU_SKILLS[id];
  if (!s || !alive(k) || !alive(t)) return false;
  const now = system.currentTick;
  st.cds[id] = now + Math.round(s.cd * cdMult());
  st.target = t.id;
  const dir = aim(st, t);
  face(st);
  if (Math.random() < 0.35) line(st, id);
  if (s.fly) {
    takeOff(st, s.fly);
    return true;
  }
  st.cast = now + s.busy;
  st.casting = id;
  prop(k, "truepiece:cast", true);
  if (s.blade) prop(k, "truepiece:blade", true);
  hold(k, s.busy);
  try {
    s.run(k, { dim: k.dimension, eye: eyeOf(k), dir, pow: powOf(st) });
  } catch {}
  st.free = st.cast + GAP[0] + Math.floor(Math.random() * GAP[1]);
  return true;
}

function endCast(st) {
  const k = st.k;
  st.casting = undefined;
  st.cast = 0;
  prop(k, "truepiece:cast", false);
  prop(k, "truepiece:blade", false);
  aims.delete(k.id);
  release(k);
}

function buffs(k, ticks) {
  for (const [id, amplifier] of LIGHT_BUFFS) {
    try {
      k.addEffect(id, ticks, { amplifier, showParticles: false });
    } catch {}
  }
}

export function glow(k) {
  const st = stateOf(k);
  const now = system.currentTick;
  st.light = now + LIGHT_TICKS;
  st.lightReady = now + LIGHT_TICKS + LIGHT_AGAIN;
  st.cast = now + GLOW_TICKS;
  st.casting = "pika_light";
  prop(k, "truepiece:mode", 1);
  prop(k, "truepiece:cast", true);
  hold(k, GLOW_TICKS);
  buffs(k, LIGHT_TICKS);
  act(k, "pika_glow");
  line(st, "glow", true);
  later(k, 10, () => {
    const at = add(k.location, MID);
    fx(k.dimension, "truepiece:lightflash", at, { size: 3.5 }, true);
    fx(k.dimension, "truepiece:lightburst", at, { size: 2.6 }, true);
    vfx(k.dimension, "transform", add(k.location, UP), { theme: "light", size: 1.5 });
    sound(k.dimension, "beacon.activate", at, 1.4, 1.3);
    shake(k.dimension, at, 0.35, 0.5, 16);
  });
  st.free = st.cast + 10;
}

function unlight(st) {
  const k = st.k;
  st.light = 0;
  prop(k, "truepiece:mode", st.fly?.on ? 2 : 0);
  for (const [id] of LIGHT_BUFFS) {
    try {
      k.removeEffect(id);
    } catch {}
  }
  fx(k.dimension, "truepiece:lightburst", add(k.location, MID), { size: 1.8 }, true);
  sound(k.dimension, "random.fizz", k.location, 1, 1.4);
}

function takeOff(st, kind) {
  const k = st.k;
  st.fly = { kind, t: 0, on: false };
  prop(k, "truepiece:cast", true);
  act(k, "pika_mirror");
  fx(k.dimension, "truepiece:lightflash", add(k.location, MID), { size: 1 }, true);
  sound(k.dimension, "mob.evocation_illager.cast_spell", k.location, 0.7, 2);
}

function land(st) {
  const k = st.k;
  const was = st.fly;
  st.fly = undefined;
  aims.delete(k.id);
  prop(k, "truepiece:mode", st.light ? 1 : 0);
  prop(k, "truepiece:cast", false);
  if (!was?.on || !valid(k)) return;
  act(k, "pika_land");
  fx(k.dimension, "truepiece:lightburst", add(k.location, MID), { size: 1.6 }, true);
  vfx(k.dimension, "impact", add(k.location, UP), { theme: "light", size: 0.8 });
  sound(k.dimension, "random.fizz", k.location, 0.7, 1.8);
  st.free = system.currentTick + 8;
}

function flyTick(st, now) {
  const k = st.k;
  const f = st.fly;
  f.t++;
  if (f.t < FLIGHT.gesture) return;
  const dim = k.dimension;
  if (!f.on) {
    f.on = true;
    prop(k, "truepiece:mode", 2);
    fx(dim, "truepiece:lightburst", add(k.location, MID), { size: 1.4 }, true);
    vfx(dim, "flash", add(k.location, MID), { theme: "light", size: 0.6 });
    sound(dim, "item.trident.riptide_3", k.location, 0.8, 1.8);
  }
  const t = st.target && world.getEntity(st.target);
  if (!t || !fair(k, t) || f.t > FLIGHT.max || k.isInWater) return land(st);
  const at = add(k.location, MID);
  const to = sub(middle(t), at);
  const d = len(to);
  const ram = f.kind === "light";
  if (ram && f.past === undefined && d < FLIGHT.ram) f.past = FLIGHT.past;
  if (ram ? f.past !== undefined && f.past-- <= 0 : d < FLIGHT.near) return land(st);
  const dir = f.past !== undefined && f.dir ? f.dir : d > 0.05 ? mul(to, 1 / d) : f.dir ?? flat(to);
  f.dir = dir;
  aims.set(k.id, { dir, size: SIZE });
  const step = ram ? FLIGHT.light : Math.min(FLIGHT.mirror, d - FLIGHT.near + 0.5);
  let move = mul(dir, step);
  if (rayBlock(dim, at, dir, step + 0.8)) {
    if (rayBlock(dim, add(k.location, { x: 0, y: 2.6, z: 0 }), UP, 1.2)) return land(st);
    move = { x: 0, y: Math.max(0.6, step), z: 0 };
  }
  try {
    k.teleport(add(k.location, move), { rotation: { x: 0, y: yawOf(flat(dir)) } });
  } catch {
    return land(st);
  }
  const c = add(k.location, MID);
  fx(dim, "truepiece:lighttrail", c, { dx: -dir.x, dy: -dir.y, dz: -dir.z, len: 3 });
  if (f.t % 3 === 0) fx(dim, "truepiece:lightglint", c, { size: 1 });
  if (!ram) return;
  for (const e of around(k, c, FLIGHT.ram + 1)) {
    if (len(sub(middle(e), c)) > FLIGHT.ram || !once(k, e)) continue;
    hurt(k, e, 10 * powOf(st), { push: { dir: flat(dir), h: 1.6, v: 0.4 } });
    fx(dim, "truepiece:lightburst", middle(e), { size: 1.1 }, true);
    vfx(dim, "hit", middle(e), { theme: "light", size: 1 });
  }
}

function think(st, now) {
  const k = st.k;
  if (st.light && now >= st.light) unlight(st);
  const t = targetOf(st, now);
  if (!t) return;
  if (isPlayer(t) && !st.seen.has(t.id)) {
    st.seen.add(t.id);
    line(st, "spot", true);
  }
  if (now < st.free || k.isInWater || difficulty() === "Peaceful") return;
  const h = health(k);
  if (!st.light && now >= st.lightReady && h && h.currentValue <= h.effectiveMax * LIGHT_AT) {
    aim(st, t);
    face(st);
    glow(k);
    return;
  }
  const d = dist(k.location, t.location);
  if (d > 4 && !sees(k, t)) return;
  const pool = choices(st, d, now);
  if (pool.length) castAs(k, weighted(pool), t);
}

function sweep() {
  for (const p of world.getAllPlayers()) {
    let list = [];
    try {
      list = p.dimension.getEntities({ type: KIZARU, location: p.location, maxDistance: 160 });
    } catch {}
    for (const k of list) stateOf(k);
  }
}

system.runInterval(() => {
  const now = system.currentTick;
  if (now % 40 === 0) sweep();
  for (const st of [...admirals.values()]) {
    const k = st.k;
    if (!valid(k)) {
      st.gone ??= now;
      if (now - st.gone > 40) forget(st);
      continue;
    }
    if (!alive(k)) continue;
    try {
      st.at = k.location;
      st.dim = k.dimension;
    } catch {}
    if (st.fly) {
      flyTick(st, now);
      continue;
    }
    if (st.casting) {
      if (now < st.cast) {
        const t = st.target && world.getEntity(st.target);
        if (t && alive(t)) aim(st, t);
        face(st);
        continue;
      }
      endCast(st);
    }
    if (now % 5 === 0) think(st, now);
  }
}, 1);

function arrived(k) {
  if (!valid(k)) return;
  let natural = false;
  try {
    natural = !!k.getProperty("truepiece:natural");
  } catch {}
  if (natural) {
    let crowd = false;
    try {
      crowd = k.dimension.getEntities({ families: ["truepiece_boss"], location: k.location, maxDistance: ALONE }).some((o) => o.id !== k.id);
    } catch {}
    if (crowd || Math.random() * 100 >= setting("kizaru_spawn")) {
      try {
        k.remove();
      } catch {}
      return;
    }
  }
  stateOf(k);
  const at = add(k.location, MID);
  fx(k.dimension, "truepiece:lightflash", at, { size: 2.5 }, true);
  vfx(k.dimension, "strike", k.location, { theme: "light", size: 1 });
  sound(k.dimension, "beacon.activate", at, 1, 1.6);
}

world.afterEvents.entitySpawn.subscribe(({ entity, cause }) => {
  try {
    if (entity.typeId !== KIZARU) return;
    if (cause === EntityInitializationCause.Loaded) {
      stateOf(entity);
      return;
    }
  } catch {
    return;
  }
  system.runTimeout(() => arrived(entity), 2);
});

world.afterEvents.entityLoad.subscribe(({ entity }) => {
  try {
    if (entity.typeId === KIZARU) stateOf(entity);
  } catch {}
});

hitFilters.push((src, e) => {
  if (src?.typeId !== KIZARU) return undefined;
  if (e.typeId === KIZARU) return false;
  if (isPlayer(e)) return true;
  if (admirals.get(src.id)?.foes.has(e.id)) return true;
  try {
    if (e.getComponent("minecraft:tameable")?.isTamed) return true;
  } catch {}
  return false;
});

hitHooks.push((src, e) => {
  if (src?.typeId === KIZARU) skillHit.set(e.id, system.currentTick);
});

mobScales.push((a, def) => (a.typeId === KIZARU ? Math.min(def, scaleOf(BOSS_LEVEL)) : undefined));

function credit(st, a, now) {
  if (isPlayer(a)) {
    st.hitters.set(a.id, now);
    return;
  }
  try {
    const tame = a.getComponent("minecraft:tameable");
    if (tame?.isTamed && tame.tamedToPlayerId) st.hitters.set(tame.tamedToPlayerId, now);
  } catch {}
}

world.afterEvents.entityHurt.subscribe(({ hurtEntity: e, damageSource: src }) => {
  const a = src?.damagingEntity;
  if (!a) return;
  let type;
  let by;
  try {
    type = e.typeId;
    by = a.typeId;
  } catch {
    return;
  }
  const now = system.currentTick;
  if (type === KIZARU) {
    if (by === KIZARU) return;
    const st = admirals.get(e.id) ?? (valid(e) ? stateOf(e) : undefined);
    if (!st) return;
    st.foes.set(a.id, now);
    credit(st, a, now);
    if (!st.target || Math.random() < 0.3) st.target = a.id;
    return;
  }
  if (by !== KIZARU || src.cause !== EntityDamageCause.entityAttack || skillHit.get(e.id) === now || !valid(e)) return;
  const at = middle(e);
  fx(e.dimension, "truepiece:lightburst", at, { size: 1 }, true);
  vfx(e.dimension, "hit", at, { theme: "light", size: 0.8 });
  sound(e.dimension, "random.orb", at, 0.6, 1.9);
});

world.beforeEvents.entityHurt.subscribe(
  (ev) => {
    const k = ev.hurtEntity;
    if (k.typeId !== KIZARU) return;
    if (skillMark.id === k.id && skillMark.tick === system.currentTick) return;
    const st = admirals.get(k.id);
    const chance = st?.fly?.on ? 1 : st?.light ? DODGE.light : DODGE.human;
    if (Math.random() >= chance) return;
    ev.cancel = true;
    const dim = k.dimension;
    const at = add(k.location, MID);
    system.run(() => {
      fx(dim, "truepiece:lightglint", at, { size: 1.6 });
      sound(dim, "random.fizz", at, 0.4, 1.9);
    });
  },
  { allowedDamageCauses: [EntityDamageCause.entityAttack, EntityDamageCause.projectile], entityFilter: { type: KIZARU } },
);

function defeated(st) {
  st.dead = true;
  forget(st);
  const now = system.currentTick;
  const dim = st.dim;
  const at = st.at;
  if (!dim || !at) return;
  const mid = add(at, MID);
  fx(dim, "truepiece:lightflash", mid, { size: 4 }, true);
  fx(dim, "truepiece:lightburst", mid, { size: 3 }, true);
  vfx(dim, "flash", mid, { theme: "light", size: 1.3 });
  sound(dim, "random.explode", mid, 0.8, 1.6);
  line(st, "down", true);
  const fighters = [];
  for (const [id, tick] of st.hitters) {
    if (now - tick > FOUGHT) continue;
    const p = world.getEntity(id);
    if (p && valid(p) && isPlayer(p)) fighters.push(p);
  }
  if (!fighters.length) return;
  for (const p of fighters) {
    addPxp(p, BONUS_XP);
    bump(p, "admirals");
  }
  const names = fighters.map((p) => p.name).join("§7, §f");
  let dropped = false;
  if (Math.random() * 100 < setting("kizaru_fruit")) {
    try {
      dim.spawnItem(new ItemStack(PIKA, 1), add(at, { x: 0, y: 0.6, z: 0 }));
      dropped = true;
    } catch {}
  }
  let near = [];
  try {
    near = dim.getPlayers({ location: at, maxDistance: 64 });
  } catch {}
  const told = new Set([...fighters, ...near].map((p) => p.id));
  for (const id of told) {
    const p = world.getEntity(id);
    try {
      p?.sendMessage(`§eAdmiral Kizaru§7 was defeated by §f${names}§7!`);
      if (dropped) p?.sendMessage("§eHe dropped the Pika Pika no Mi!");
    } catch {}
  }
}

world.afterEvents.entityDie.subscribe(({ deadEntity: e, damageSource: src }) => {
  let id;
  let type;
  try {
    id = e.id;
    type = e.typeId;
  } catch {
    return;
  }
  if (type === KIZARU) {
    const st = admirals.get(id);
    if (!st) return;
    try {
      st.at = e.location;
      st.dim = e.dimension;
    } catch {}
    defeated(st);
    return;
  }
  const a = src?.damagingEntity;
  if (!isPlayer(e) || a?.typeId !== KIZARU) return;
  const st = admirals.get(a.id);
  if (!st) return;
  line(st, "kill", true);
  if (st.target === id) st.target = undefined;
});
