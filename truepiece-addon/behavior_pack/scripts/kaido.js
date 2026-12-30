import { world, system, EntityDamageCause, EntityInitializationCause, ItemStack } from "@minecraft/server";
import { add, canHit, dist, flat, fx, hitFilters, hitHooks, isPlayer, len, mul, norm, rayBlock, setting, sound, sub, valid } from "./core.js";
import { UP, aims, pose, shake, yawOf } from "./kit.js";
import {
  beasts,
  boloBreath,
  dragonTail,
  flameClouds,
  fullBreath,
  hybridRise,
  kaifu,
  kamaitachi,
  mouthOf,
  ragnaraku,
  rajin,
  riseFx,
  roar,
  tatsumaki,
  thunderBagua,
  twister,
} from "./seiryu.js";
import { bump } from "./records.js";
import { addPxp, mobScales, scaleOf } from "./stats.js";
import { vfx } from "./vfx.js";

export const KAIDO = "truepiece:kaido";
export const KAIDO_LEVEL = 70;
export const FORMS = ["human", "hybrid", "dragon"];
const MID = { x: 0, y: 1.8, z: 0 };
const SIGHT = 36;
const KEEP = 52;
const ALONE = 128;
const POW = 0.65;
const FORM_POW = { human: 1, hybrid: 1.2, dragon: 1.35 };
const HYBRID_AT = 0.7;
const DRAGON_AT = 0.4;
const DRAGON_TICKS = 800;
const DRAGON_AGAIN = 1200;
const SHIFT = 24;
const RISE = 30;
const BUFFS = { hybrid: [["strength", 0], ["speed", 0]], dragon: [["resistance", 1]] };
const BONUS_XP = 250;
const FOUGHT = 1200;
const FORGET = 600;
const TALK = 240;
const HEAR = 40;
const GAP = [20, 24];
const DIFF = { Peaceful: [0.5, 1.4], Easy: [0.75, 1.25], Normal: [1, 1], Hard: [1.25, 0.8] };
const SEIRYU = "truepiece:fruit_seiryu";
const FLY = { height: 8, ring: 15, over: 7, hover: 5, speed: 0.6, slow: 0.22, ease: 0.14, orbit: 1.4, turn: 12, look: 24, stuck: 30, room: 6 };

export const KAIDO_SKILLS = {
  seiryu_bolo: { min: 0, max: 7, cd: 120, busy: 26, w: 3, run: boloBreath, lag: 0.25 },
  seiryu_kaifu: { min: 4, max: 24, cd: 110, busy: 12, w: 3, run: kaifu },
  seiryu_clouds: { min: 9, max: 24, cd: 320, busy: 40, w: 1, run: flameClouds, free: true },
  seiryu_thunder: { min: 3, max: 10, cd: 180, busy: 14, w: 3, run: thunderBagua, free: true },
  seiryu_tatsumaki: { min: 6, max: 22, cd: 320, busy: 16, w: 2, run: tatsumaki },
  hybrid_ragnaraku: { min: 2, max: 10, cd: 200, busy: 40, w: 3, run: ragnaraku, free: true },
  hybrid_kamaitachi: { min: 4, max: 22, cd: 140, busy: 12, w: 3, run: kamaitachi },
  hybrid_tail: { min: 0, max: 4.5, cd: 120, busy: 14, w: 3, run: dragonTail },
  dragon_bolo: { min: 6, max: 40, cd: 220, busy: 44, w: 3, run: fullBreath, lag: 0.2 },
  dragon_rajin: { min: 6, max: 36, cd: 180, busy: 16, w: 3, run: rajin },
  dragon_twister: { min: 0, max: 30, cd: 420, busy: 22, w: 2, run: twister, over: 120 },
};
export const KAIDO_SETS = {
  human: ["seiryu_bolo", "seiryu_kaifu", "seiryu_clouds", "seiryu_thunder", "seiryu_tatsumaki"],
  hybrid: ["hybrid_ragnaraku", "hybrid_kamaitachi", "hybrid_tail", "seiryu_bolo", "seiryu_thunder"],
  dragon: ["dragon_bolo", "dragon_rajin", "dragon_twister"],
};

const SAY = {
  spot: ["Hmph. You came looking for a fight?", "You look sturdy enough. Let's find out.", "Don't bore me."],
  seiryu_bolo: ["Burn.", "Dragon fire!"],
  seiryu_kaifu: ["Out of my way.", "Feel the wind."],
  seiryu_clouds: ["Up here.", "You can't outrun the sky."],
  seiryu_thunder: ["Hold still.", "Thunder Bagua!"],
  seiryu_tatsumaki: ["Let the storm take you.", "Fly away."],
  hybrid: ["Heh... you actually hurt me.", "Fine. No more holding back."],
  hybrid_ragnaraku: ["Down you go!", "Ragnaraku!"],
  hybrid_kamaitachi: ["Cut them down.", "Kamaitachi!"],
  hybrid_tail: ["Back off!", "Too close."],
  dragon: ["Look up. This is a real dragon.", "Now the sky is mine."],
  dragon_bolo: ["Turn to ash!", "Full power!"],
  dragon_rajin: ["Thunder and wind!", "Rajin!"],
  dragon_twister: ["The storm swallows everything.", "Spin!"],
  land: ["Hmph. Still standing?", "We're not done yet."],
  kill: ["Too weak.", "Is that all you had?"],
  down: ["Heh... a good fight. Remember it.", "So... you're the strong one."],
};

const emperors = new Map();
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
  return POW * (DIFF[difficulty()]?.[0] ?? 1) * FORM_POW[st.form];
}

function cdMult() {
  return DIFF[difficulty()]?.[1] ?? 1;
}

function pick(list) {
  return list[Math.floor(Math.random() * list.length)];
}

function buffs(st) {
  const k = st.k;
  for (const [form, list] of Object.entries(BUFFS)) {
    for (const [id, amplifier] of list) {
      try {
        if (form === st.form) k.addEffect(id, 80, { amplifier, showParticles: false });
        else if (k.getEffect(id)?.amplifier === amplifier) k.removeEffect(id);
      } catch {}
    }
  }
}

function become(st, form) {
  st.form = form;
  try {
    st.k.triggerEvent(`truepiece:as_${form}`);
  } catch {}
  buffs(st);
}

function stateOf(k) {
  let st = emperors.get(k.id);
  if (!st) {
    let form = 0;
    try {
      form = k.getProperty("truepiece:form") ?? 0;
    } catch {}
    st = {
      k,
      form: FORMS[form] ?? "human",
      cds: {},
      free: system.currentTick + 20,
      dragonReady: 0,
      dragonEnd: 0,
      over: 0,
      foes: new Map(),
      hitters: new Map(),
      seen: new Set(),
      said: -TALK,
    };
    emperors.set(k.id, st);
    prop(k, "truepiece:cast", false);
    prop(k, "truepiece:jaw", false);
    if (st.form === "dragon") become(st, "hybrid");
  }
  st.k = k;
  try {
    st.at = k.location;
    st.dim = k.dimension;
  } catch {}
  return st;
}

export function emperorOf(k) {
  return emperors.get(k?.id);
}

function forget(st) {
  emperors.delete(st.k.id);
  aims.delete(st.k.id);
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
      p.sendMessage(`§5Kaido§7: §f${text}`);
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
  const goal = middle(t);
  const lag = KAIDO_SKILLS[st.casting]?.lag;
  let at = goal;
  if (lag && st.aimAt) {
    const gap = sub(goal, st.aimAt);
    const l = len(gap);
    if (l > lag) at = add(st.aimAt, mul(gap, lag / l));
  }
  st.aimAt = at;
  const from = st.form === "dragon" ? mouthOf(k) : eyeOf(k);
  const to = sub(at, from);
  const d = len(to);
  const dir = d > 0.01 ? mul(to, 1 / d) : flat(sub(t.location, k.location));
  aims.set(k.id, { dir, size: 1, at });
  return dir;
}

function pitchOf(dir) {
  return (-Math.asin(Math.max(-1, Math.min(1, dir.y))) * 180) / Math.PI;
}

function face(st) {
  const a = aims.get(st.k.id);
  if (!a) return;
  try {
    st.k.setRotation({ x: pitchOf(a.dir), y: yawOf(flat(a.dir)) });
  } catch {}
}

function steer(k, dir, turn) {
  try {
    const r = k.getRotation();
    const dy = Math.max(-turn, Math.min(turn, ((yawOf(flat(dir)) - r.y + 540) % 360) - 180));
    const dx = Math.max(-turn, Math.min(turn, pitchOf(dir) - r.x));
    k.setRotation({ x: r.x + dx, y: r.y + dy });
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
  for (const id of ids) sum += KAIDO_SKILLS[id].w;
  let r = Math.random() * sum;
  for (const id of ids) {
    r -= KAIDO_SKILLS[id].w;
    if (r < 0) return id;
  }
  return ids[ids.length - 1];
}

export function choices(st, d, now = system.currentTick) {
  return KAIDO_SETS[st.form].filter((id) => {
    const s = KAIDO_SKILLS[id];
    return (st.cds[id] ?? 0) <= now && d >= s.min && d <= s.max;
  });
}

export function castAs(k, id, t) {
  const st = stateOf(k);
  const s = KAIDO_SKILLS[id];
  if (!s || !alive(k) || !alive(t)) return false;
  const now = system.currentTick;
  st.cds[id] = now + Math.round(s.cd * cdMult());
  st.target = t.id;
  st.casting = id;
  st.cast = now + s.busy;
  st.aimAt = undefined;
  const dir = aim(st, t);
  if (st.form !== "dragon") face(st);
  if (Math.random() < 0.35) line(st, id);
  if (s.over) st.over = now + s.over;
  prop(k, "truepiece:cast", true);
  if (!s.free && st.form !== "dragon") hold(k, s.busy);
  try {
    s.run(k, { pow: powOf(st), dim: k.dimension, eye: eyeOf(k), dir, yaw: yawOf(flat(dir)), lv: KAIDO_LEVEL });
  } catch {}
  st.free = st.cast + GAP[0] + Math.floor(Math.random() * GAP[1]);
  return true;
}

function endCast(st) {
  const k = st.k;
  st.casting = undefined;
  st.cast = 0;
  st.aimAt = undefined;
  prop(k, "truepiece:cast", false);
  aims.delete(k.id);
  release(k);
}

function busy(st, ticks, t, what) {
  const now = system.currentTick;
  st.casting = what;
  st.cast = now + ticks;
  st.aimAt = undefined;
  if (t) aim(st, t);
  prop(st.k, "truepiece:cast", true);
  st.free = st.cast + 10;
}

function shift(st, t) {
  const k = st.k;
  become(st, "hybrid");
  busy(st, SHIFT, t, "hybrid");
  face(st);
  hold(k, SHIFT);
  hybridRise(k);
  line(st, "hybrid", true);
}

function room(k) {
  try {
    return !k.isInWater && !rayBlock(k.dimension, add(k.location, { x: 0, y: 3, z: 0 }), UP, FLY.room);
  } catch {
    return false;
  }
}

function ascend(st, t) {
  const k = st.k;
  const now = system.currentTick;
  release(k);
  become(st, "dragon");
  st.dragonEnd = now + DRAGON_TICKS;
  st.dragonReady = now + DRAGON_TICKS + DRAGON_AGAIN;
  st.over = 0;
  st.fly = { v: { x: 0, y: 0, z: 0 }, side: Math.random() < 0.5 ? -1 : 1, base: k.location.y, rise: now + RISE, still: 0 };
  prop(k, "truepiece:jaw", true);
  roar(k, 34, true);
  pose(k, "dragon_roar");
  riseFx(k);
  busy(st, RISE, t, "dragon");
  line(st, "dragon", true);
}

function descend(st) {
  const k = st.k;
  const at = k.location;
  const dim = k.dimension;
  if (st.casting) endCast(st);
  st.fly = undefined;
  st.over = 0;
  prop(k, "truepiece:jaw", false);
  become(st, "hybrid");
  pose(k, "clear");
  fx(dim, "truepiece:scales", add(at, { x: 0, y: 1.2, z: 0 }), { size: 3.5 }, true);
  fx(dim, "truepiece:smoke", at, { size: 3.5 }, true);
  vfx(dim, "transform", add(at, UP), { theme: "storm", size: 1.6 });
  sound(dim, "mob.enderdragon.growl", at, 1.2, 1.1);
  line(st, "land", true);
  st.free = system.currentTick + 30;
}

export function transform(k, form, t) {
  const st = stateOf(k);
  if (form === st.form) return false;
  if (form === "dragon") ascend(st, t);
  else if (form === "hybrid" && st.form === "dragon") descend(st);
  else if (form === "hybrid") shift(st, t);
  else {
    if (st.form === "dragon") descend(st);
    become(st, "human");
  }
  return true;
}

function clearance(k) {
  try {
    const hit = k.dimension.getBlockFromRay(add(k.location, { x: 0, y: 0.1, z: 0 }), { x: 0, y: -1, z: 0 },
      { maxDistance: FLY.look, includeLiquidBlocks: true, includePassableBlocks: false });
    if (hit) return k.location.y - (hit.block.location.y + hit.faceLocation.y);
  } catch {}
  return Infinity;
}

function flyTick(st, now) {
  const k = st.k;
  const f = (st.fly ??= { v: { x: 0, y: 0, z: 0 }, side: 1, base: k.location.y, rise: 0, still: 0 });
  const dim = k.dimension;
  const here = k.location;
  const t = st.target && world.getEntity(st.target);
  const live = !!t && alive(t) && fair(k, t);
  let goal = { x: here.x, y: here.y, z: here.z };
  if (now < f.rise) goal.y = f.base + FLY.height;
  else if (live) {
    const tl = t.location;
    if (now < st.over) goal = { x: tl.x, y: tl.y + FLY.over, z: tl.z };
    else {
      if (now % 200 === 0 && Math.random() < 0.4) f.side = -f.side;
      if (f.orbit === undefined) f.orbit = (Math.atan2(here.z - tl.z, here.x - tl.x) * 180) / Math.PI;
      f.orbit += FLY.orbit * f.side;
      const a = (f.orbit * Math.PI) / 180;
      goal = { x: tl.x + Math.cos(a) * FLY.ring, y: tl.y + FLY.height, z: tl.z + Math.sin(a) * FLY.ring };
    }
  }
  const gap = clearance(k);
  if (gap < FLY.hover) goal.y = Math.max(goal.y, here.y + FLY.hover - gap);
  const to = sub(goal, here);
  const d = len(to);
  const top = st.casting && now >= f.rise ? FLY.slow : FLY.speed;
  const want = d > 0.3 ? mul(to, Math.min(top, d * 0.12) / d) : { x: 0, y: 0, z: 0 };
  if (Math.hypot(want.x, want.z) > 0.05 && rayBlock(dim, add(here, { x: 0, y: 1.2, z: 0 }), flat(want), 4)) want.y = Math.max(want.y, 0.4);
  if (want.y > 0 && rayBlock(dim, add(here, { x: 0, y: 3.2, z: 0 }), UP, 1.6)) want.y = 0;
  const e = FLY.ease;
  f.v = { x: f.v.x + (want.x - f.v.x) * e, y: f.v.y + (want.y - f.v.y) * e, z: f.v.z + (want.z - f.v.z) * e };
  try {
    k.clearVelocity();
    k.applyImpulse(f.v);
  } catch {}
  const moved = f.last ? dist(here, f.last) : 1;
  f.last = here;
  f.still = len(f.v) > 0.15 && moved < 0.02 ? f.still + 1 : 0;
  if (f.still > FLY.stuck) {
    f.still = 0;
    try {
      k.teleport(add(here, { x: 0, y: 2, z: 0 }));
    } catch {}
  }
  const aimed = st.casting ? aims.get(k.id)?.dir : undefined;
  const fast = Math.hypot(f.v.x, f.v.z) > 0.12;
  const dir = aimed ?? (fast ? norm(f.v) : live ? norm(sub(middle(t), eyeOf(k))) : undefined);
  if (dir) steer(k, dir, FLY.turn);
  if (now % 6 === 0) fx(dim, "truepiece:cloud", add(here, { x: 0, y: -1.5, z: 0 }), { size: 2.2 });
}

function think(st, now) {
  const k = st.k;
  if (st.form === "dragon" && now >= st.dragonEnd && now >= (st.fly?.rise ?? 0)) {
    descend(st);
    return;
  }
  const t = targetOf(st, now);
  if (!t) return;
  if (isPlayer(t) && !st.seen.has(t.id)) {
    st.seen.add(t.id);
    line(st, "spot", true);
  }
  if (now < st.free || (st.form !== "dragon" && k.isInWater) || difficulty() === "Peaceful") return;
  const h = health(k);
  const left = h ? h.currentValue / h.effectiveMax : 1;
  if (st.form === "human" && left <= HYBRID_AT) {
    shift(st, t);
    return;
  }
  if (st.form === "hybrid" && left <= DRAGON_AT && now >= st.dragonReady && room(k)) {
    ascend(st, t);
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
      list = p.dimension.getEntities({ type: KAIDO, location: p.location, maxDistance: 160 });
    } catch {}
    for (const k of list) stateOf(k);
  }
}

system.runInterval(() => {
  const now = system.currentTick;
  if (now % 40 === 0) sweep();
  for (const st of [...emperors.values()]) {
    const k = st.k;
    if (!valid(k)) {
      st.gone ??= now;
      if (now - st.gone > 40) forget(st);
      continue;
    }
    st.gone = undefined;
    if (!alive(k)) continue;
    try {
      st.at = k.location;
      st.dim = k.dimension;
    } catch {}
    if (now % 40 === 0) buffs(st);
    if (st.form === "dragon") flyTick(st, now);
    if (st.casting) {
      if (now < st.cast) {
        const t = st.target && world.getEntity(st.target);
        if (t && alive(t)) aim(st, t);
        if (st.form !== "dragon") face(st);
        continue;
      }
      endCast(st);
    }
    if (now % 5 === 0) think(st, now);
  }
}, 1);

beasts.set(KAIDO, {
  form: (e) => emperors.get(e.id)?.form ?? FORMS[e.getProperty("truepiece:form") ?? 0] ?? "human",
  jaw: (e, open) => prop(e, "truepiece:jaw", open),
});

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
    if (crowd || Math.random() * 100 >= setting("kaido_spawn")) {
      try {
        k.remove();
      } catch {}
      return;
    }
  }
  stateOf(k);
  const at = k.location;
  fx(k.dimension, "truepiece:storm", at, { radius: 2, height: 4.5 }, true);
  vfx(k.dimension, "strike", at, { theme: "storm", size: 1.1 });
  sound(k.dimension, "item.trident.thunder", add(at, MID), 1, 0.8);
}

world.afterEvents.entitySpawn.subscribe(({ entity, cause }) => {
  try {
    if (entity.typeId !== KAIDO) return;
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
    if (entity.typeId === KAIDO) stateOf(entity);
  } catch {}
});

hitFilters.push((src, e) => {
  if (src?.typeId !== KAIDO) return undefined;
  if (e.typeId === KAIDO) return false;
  if (isPlayer(e)) return true;
  if (emperors.get(src.id)?.foes.has(e.id)) return true;
  try {
    if (e.getComponent("minecraft:tameable")?.isTamed) return true;
  } catch {}
  return false;
});

hitHooks.push((src, e) => {
  if (src?.typeId === KAIDO) skillHit.set(e.id, system.currentTick);
});

mobScales.push((a, def) => (a.typeId === KAIDO ? Math.min(def, scaleOf(KAIDO_LEVEL)) : undefined));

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
  if (type === KAIDO) {
    if (by === KAIDO) return;
    const st = emperors.get(e.id) ?? (valid(e) ? stateOf(e) : undefined);
    if (!st) return;
    st.foes.set(a.id, now);
    credit(st, a, now);
    if (!st.target || Math.random() < 0.3) st.target = a.id;
    return;
  }
  if (by !== KAIDO || src.cause !== EntityDamageCause.entityAttack || skillHit.get(e.id) === now || !valid(e)) return;
  const st = emperors.get(a.id);
  const at = middle(e);
  vfx(e.dimension, "hit", at, { theme: st?.form === "hybrid" ? "azure" : "storm", size: 0.9 });
  sound(e.dimension, "mob.irongolem.hit", at, 0.8, st?.form === "hybrid" ? 1.1 : 0.7);
});

function defeated(st) {
  st.dead = true;
  forget(st);
  const now = system.currentTick;
  const dim = st.dim;
  const at = st.at;
  if (!dim || !at) return;
  const mid = add(at, MID);
  fx(dim, "truepiece:scales", mid, { size: 3 }, true);
  fx(dim, "truepiece:storm", at, { radius: 3, height: 6 }, true);
  vfx(dim, "cataclysm", add(at, UP), { theme: "storm", size: 1.2 });
  sound(dim, "mob.enderdragon.growl", mid, 1.5, 0.6);
  sound(dim, "item.trident.thunder", mid, 1, 0.7);
  shake(dim, at, 0.5, 0.8, 24);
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
    bump(p, "emperors");
  }
  const names = fighters.map((p) => p.name).join("§7, §f");
  let dropped = false;
  if (Math.random() * 100 < setting("kaido_fruit")) {
    try {
      dim.spawnItem(new ItemStack(SEIRYU, 1), add(at, { x: 0, y: 0.6, z: 0 }));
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
      p?.sendMessage(`§5Kaido§7 was defeated by §f${names}§7!`);
      if (dropped) p?.sendMessage("§bHe dropped the Uo Uo no Mi, Model: Seiryu!");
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
  if (type === KAIDO) {
    const st = emperors.get(id);
    if (!st) return;
    try {
      st.at = e.location;
      st.dim = e.dimension;
    } catch {}
    defeated(st);
    return;
  }
  const a = src?.damagingEntity;
  if (!isPlayer(e) || a?.typeId !== KAIDO) return;
  const st = emperors.get(a.id);
  if (!st) return;
  line(st, "kill", true);
  if (st.target === id) st.target = undefined;
});
