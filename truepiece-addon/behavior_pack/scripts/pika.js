import { world, system, EntityDamageCause, EquipmentSlot } from "@minecraft/server";
import {
  add,
  around,
  dist,
  dot,
  flat,
  fx,
  hurt,
  len,
  mul,
  noFall,
  norm,
  pget,
  prune,
  pset,
  rayBlock,
  safeLanding,
  say,
  setting,
  skillMark,
  sound,
  sub,
  task,
  valid,
} from "./core.js";
import {
  MOVES,
  castHooks,
  cooldownMods,
  drained,
  endForm,
  formOf,
  fruitOf,
  keepForm,
  levelOf,
  power,
  registerFruit,
  setCooldown,
} from "./fruits.js";
import { UP, aims, cone, killFx, ridingOn, shake, shed, spawnFx, unwear, wear, yawOf } from "./kit.js";
import { drain, flightDrain, needOf } from "./stats.js";
import { vfx } from "./vfx.js";

const RAD = Math.PI / 180;
const MID = { x: 0, y: 0.9, z: 0 };
const DOWN = { x: 0, y: -1, z: 0 };
const LOWER = [EquipmentSlot.Legs, EquipmentSlot.Feet];
const ORB = "truepiece:pika_orb";
const FORM = [[EquipmentSlot.Head, "truepiece:pika_light_head"], [EquipmentSlot.Chest, "truepiece:pika_light_body"],
  ...LOWER.map((s) => [s, null])];
const ORB_GEAR = [[EquipmentSlot.Head, null], [EquipmentSlot.Chest, ORB], ...LOWER.map((s) => [s, null])];
const BUFFS = [["speed", 1], ["strength", 1], ["resistance", 0]];
const EXHAUST_TICKS = 300;
const FLIGHT = { speed: 1.05, form: 1.45, ease: 0.3, gap: 0.8, max: 20 * 120, ram: 1.9, gesture: 3 };
const SWORD_CUTS = [[4, 9, 0.35], [14, 10, 0.35], [24, 15, 0.55]];
const SUN = { show: 6, launch: 23, step: 1.3, range: 32, radius: 5.5 };
const POWER = "truepiece:power_pika";
const orbs = new Map();
const started = new Map();
const spaced = new Map();
prune(spaced, (tick, now) => now - tick > 100);
export { aims };

function alive(e) {
  try {
    return valid(e) && e.getComponent("minecraft:health").currentValue > 0;
  } catch {
    return false;
  }
}

function play(p, name, controller, blendOutTime = 0.1) {
  try {
    p.playAnimation(`animation.truepiece.player.${name}`, { blendOutTime, controller });
  } catch {}
}

export function act(p, name) {
  play(p, name, "truepiece_form", 0.2);
  play(p, `${name}.fp`, "truepiece_fp", 0.1);
}

function after(p, delay, fn) {
  task((t) => {
    if (!alive(p)) return false;
    if (t < delay) return;
    fn();
    return false;
  }, delay + 2);
}

function look(p) {
  return aims.get(p.id)?.dir ?? p.getViewDirection();
}

function sizeOf(p) {
  return aims.get(p.id)?.size ?? 1;
}

function rightOf(p) {
  const aim = aims.get(p.id);
  if (aim) {
    const d = flat(aim.dir);
    return { x: -d.z, y: 0, z: d.x };
  }
  const a = p.getRotation().y * RAD;
  return { x: -Math.cos(a), y: 0, z: -Math.sin(a) };
}

const pitchOf = (dir) => -Math.asin(Math.max(-1, Math.min(1, dir.y))) / RAD;

function hand(p, side = 1) {
  const k = sizeOf(p);
  const base = add(p.getHeadLocation(), { x: 0, y: -0.35 * k, z: 0 });
  return add(add(base, mul(rightOf(p), 0.32 * side * k)), mul(look(p), 0.75 * k));
}

export function once(p, e, gap = 10) {
  const key = `${p.id}|${e.id}`;
  const now = system.currentTick;
  if (now - (spaced.get(key) ?? -999) < gap) return false;
  spaced.set(key, now);
  return true;
}

export function along(p, from, dir, reach, r) {
  const out = [];
  for (const e of around(p, add(from, mul(dir, reach / 2)), reach / 2 + r + 1)) {
    const c = add(e.location, MID);
    const t = dot(sub(c, from), dir);
    if (t < -0.5 || t > reach + r) continue;
    if (len(sub(c, add(from, mul(dir, Math.max(0, t))))) <= r) out.push({ e, t: Math.max(0, t) });
  }
  return out.sort((a, b) => a.t - b.t);
}

function laser(p, from, dir, reach, size) {
  const e = spawnFx(p.dimension, "truepiece:laser", from, size);
  if (!e) return;
  try {
    e.teleport(from, { rotation: { x: 0, y: yawOf(dir) } });
    e.setProperty("truepiece:pitch", Math.max(-90, Math.min(90, pitchOf(dir))));
    e.setProperty("truepiece:len", Math.max(0.5, Math.min(64, reach)));
  } catch {}
  task((t) => {
    if (t < 8) return;
    killFx(e);
    return false;
  }, 12);
}

export function beam(p, c) {
  act(p, "pika_beam");
  sound(c.dim, "mob.evocation_illager.cast_spell", c.eye, 0.7, 1.9);
  after(p, 5, () => {
    const dim = p.dimension;
    const dir = look(p);
    const from = hand(p);
    const wall = rayBlock(dim, from, dir, 40);
    let reach = wall ? wall.dist : 40;
    const first = along(p, from, dir, reach, 0.9)[0];
    if (first) reach = Math.max(0.5, first.t);
    const end = add(from, mul(dir, reach));
    laser(p, from, dir, reach, 0.7);
    fx(dim, "truepiece:lightbeam", from, { dx: dir.x, dy: dir.y, dz: dir.z, len: reach, size: 1 });
    fx(dim, "truepiece:lightburst", end, { size: 1.6 }, true);
    fx(dim, "truepiece:lightflash", end, { size: 1.2 }, true);
    vfx(dim, "beam", from, { theme: "light", dir, len: reach, size: 0.9 });
    vfx(dim, "impact", end, { theme: "light", size: 1.1 });
    sound(dim, "mob.blaze.shoot", from, 1, 1.9);
    sound(dim, "random.explode", end, 0.9, 1.6);
    if (first) hurt(p, first.e, 12 * c.pow, { push: { dir: flat(dir), h: 0.8, v: 0.25 } });
    for (const e of around(p, end, 2.6)) if (e.id !== first?.e.id) hurt(p, e, 6 * c.pow, { fire: 2 });
  });
}

function footing(dim, start, n, run, tall) {
  for (let s = run; s > 0.4; s -= 0.5) {
    for (const y of [0, 1]) {
      const at = add(start, add(mul(n, s), { x: 0, y, z: 0 }));
      if (!rayBlock(dim, add(at, { x: 0, y: tall, z: 0 }), DOWN, tall - 0.05)) return at;
    }
  }
  return start;
}

export function kick(p, c) {
  const dim = p.dimension;
  const start = p.location;
  const foe = cone(p, c.eye, c.dir, 16, 0.86).sort((a, b) => dist(a.location, start) - dist(b.location, start))[0];
  let to = foe ? sub(foe.location, mul(flat(sub(foe.location, start)), 1.3)) : add(start, mul(flat(c.dir), 10));
  const path = sub(to, start);
  const d = len(path);
  const n = d > 0.01 ? mul(path, 1 / d) : flat(c.dir);
  const tall = 1.75 * sizeOf(p);
  let run = d;
  for (const y of [1.05, tall]) {
    const wall = rayBlock(dim, add(start, { x: 0, y, z: 0 }), n, d);
    if (wall) run = Math.min(run, Math.max(0, wall.dist - 0.7));
  }
  to = footing(dim, start, n, run, tall);
  fx(dim, "truepiece:lighttrail", start, { dx: n.x, dy: n.y, dz: n.z, len: Math.max(1, run) }, true);
  fx(dim, "truepiece:lightflash", add(start, MID), { size: 1 }, true);
  vfx(dim, "hit", add(start, MID), { theme: "light", size: 1 });
  try {
    p.teleport(to, { rotation: { x: p.getRotation().x, y: yawOf(flat(n)) } });
  } catch {}
  noFall(p, 40);
  act(p, "pika_kick");
  sound(dim, "mob.phantom.swoop", to, 1, 1.8);
  after(p, 4, () => {
    const eye = p.getHeadLocation();
    const dir = look(p);
    const hits = new Map(cone(p, eye, dir, 3.4 * sizeOf(p), 0.3).map((e) => [e.id, e]));
    if (foe && alive(foe) && dist(foe.location, p.location) < 3.6) hits.set(foe.id, foe);
    for (const e of hits.values()) {
      hurt(p, e, 14 * c.pow, { push: { dir: flat(sub(e.location, p.location)), h: 2.6, v: 0.5 } });
      fx(p.dimension, "truepiece:lightburst", add(e.location, MID), { size: 1.4 }, true);
      vfx(p.dimension, "impact", add(e.location, MID), { theme: "light", size: 1 });
    }
    sound(p.dimension, "game.player.attack.strong", eye, 1, 1.2);
    if (hits.size) sound(p.dimension, "random.explode", eye, 0.5, 1.8);
  });
}

function pearl(p, from, dir, pow) {
  const dim = p.dimension;
  const wall = rayBlock(dim, from, dir, 28);
  let reach = wall ? wall.dist : 28;
  const first = along(p, from, dir, reach, 0.8)[0];
  if (first) reach = first.t;
  const ticks = Math.max(1, Math.ceil(reach / 2));
  fx(dim, "truepiece:lightpearl", from, { dx: dir.x, dy: dir.y, dz: dir.z, life: ticks / 20, speed: 40, size: 1 });
  const end = add(from, mul(dir, reach));
  task((t) => {
    if (!valid(p)) return false;
    if (t < ticks) return;
    fx(dim, "truepiece:lightburst", end, { size: 0.7 });
    vfx(dim, "hit", end, { theme: "light", size: 0.6 });
    for (const e of around(p, end, 1.8, dim)) if (once(p, e)) hurt(p, e, 5 * pow, { push: { dir: flat(dir), h: 0.25, v: 0.1 } });
    return false;
  }, ticks + 2);
}

export function jewels(p, c) {
  act(p, "pika_jewels");
  sound(c.dim, "beacon.activate", c.eye, 0.8, 1.6);
  let k = 0;
  task((t) => {
    if (!alive(p)) return false;
    if (t > 44) return false;
    if (t < 7 || t % 2) return;
    const dir = look(p);
    const side = k++ % 2 ? 1 : -1;
    const from = hand(p, side);
    const j = () => (Math.random() - 0.5) * 0.12;
    pearl(p, from, norm(add(dir, { x: j(), y: j() * 0.6, z: j() })), c.pow);
    if (t % 6 === 1) sound(p.dimension, "random.orb", from, 0.5, 1.6 + Math.random() * 0.4);
  }, 50);
}

export function flash(p, c) {
  act(p, "pika_flash");
  after(p, 6, () => {
    const dim = p.dimension;
    const eye = p.getHeadLocation();
    fx(dim, "truepiece:lightflash", eye, { size: 4 }, true);
    fx(dim, "truepiece:lightburst", eye, { size: 2.5 }, true);
    vfx(dim, "flash", eye, { theme: "light", size: 1.4 });
    sound(dim, "beacon.activate", eye, 1.2, 2);
    sound(dim, "random.explode", eye, 0.6, 1.8);
    for (const e of around(p, eye, 12)) {
      const to = sub(add(e.location, MID), eye);
      const d = len(to);
      if (d > 0.8 && rayBlock(dim, eye, mul(to, 1 / d), d - 0.6)) continue;
      hurt(p, e, 4 * c.pow);
      try {
        e.addEffect("blindness", 100, { amplifier: 0, showParticles: false });
        e.addEffect("slowness", 60, { amplifier: 1, showParticles: false });
      } catch {}
    }
  });
}

export function sword(p, c) {
  act(p, "light_sword");
  sound(c.dim, "item.trident.throw", c.eye, 0.8, 1.6);
  for (const [at, dmg, wide] of SWORD_CUTS) {
    after(p, at, () => {
      const dim = p.dimension;
      const eye = p.getHeadLocation();
      const dir = look(p);
      const last = at === SWORD_CUTS[SWORD_CUTS.length - 1][0];
      sound(dim, "game.player.attack.strong", eye, 1, last ? 0.9 : 1.4);
      fx(dim, "truepiece:lightbeam", add(eye, dir), { dx: dir.x, dy: dir.y, dz: dir.z, len: last ? 10 : 4.5, size: 0.8 });
      vfx(dim, last ? "beam" : "punch", add(eye, dir), { theme: "light", dir, len: 10, size: last ? 1.1 : 0.8 });
      const hit = new Set();
      for (const e of cone(p, eye, dir, 5.5 * sizeOf(p), wide)) {
        hit.add(e.id);
        hurt(p, e, dmg * c.pow, { push: { dir: flat(dir), h: last ? 1.4 : 0.6, v: 0.25 } });
        vfx(dim, "hit", add(e.location, MID), { theme: "light", size: 0.8 });
      }
      if (!last) return;
      shake(dim, eye, 0.35, 0.4, 12);
      for (const { e } of along(p, eye, dir, 10, 1.2)) {
        if (hit.has(e.id)) continue;
        hurt(p, e, 8 * c.pow, { push: { dir: flat(dir), h: 1, v: 0.2 } });
        fx(dim, "truepiece:lightburst", add(e.location, MID), { size: 1 });
      }
    });
  }
}

function aimAt(p, range) {
  const eye = p.getHeadLocation();
  const dir = look(p);
  const wall = rayBlock(p.dimension, eye, dir, range);
  const reach = wall ? wall.dist : range;
  const first = along(p, eye, dir, reach, 1)[0];
  return first ? add(first.e.location, MID) : add(eye, mul(dir, reach));
}

function blast(p, at, pow) {
  const dim = p.dimension;
  fx(dim, "truepiece:lightflash", at, { size: 5 }, true);
  fx(dim, "truepiece:lightburst", at, { size: 3 }, true);
  vfx(dim, "cataclysm", at, { theme: "light", size: 1.6 });
  vfx(dim, "flash", at, { theme: "light", size: 1.2 });
  sound(dim, "random.explode", at, 1.4, 0.9);
  shake(dim, at, 0.5, 0.6, 20);
  for (const e of around(p, at, SUN.radius, dim)) {
    hurt(p, e, 22 * pow, { fire: 5, push: { dir: flat(sub(e.location, at)), h: 1.4, v: 0.5 } });
    try {
      e.addEffect("blindness", 60, { amplifier: 0, showParticles: false });
    } catch {}
  }
}

export function sun(p, c) {
  act(p, "light_sun");
  const dim = p.dimension;
  const lift = 2.6 * sizeOf(p);
  const above = () => add(p.getHeadLocation(), { x: 0, y: lift, z: 0 });
  let orb;
  let pos;
  let dir;
  let flown = 0;
  task((t) => {
    if (t <= SUN.launch && (!alive(p) || p.dimension.id !== dim.id)) {
      killFx(orb);
      return false;
    }
    if (t === SUN.show) {
      orb = spawnFx(dim, "truepiece:sun", above(), 0.4);
      sound(dim, "beacon.activate", above(), 1, 0.8);
      fx(dim, "truepiece:lightflash", above(), { size: 2 }, true);
      vfx(dim, "charge", above(), { theme: "light", size: 1.2 });
    }
    if (t < SUN.launch) {
      if (!orb) return;
      try {
        orb.teleport(above());
        orb.setProperty("truepiece:size", 0.4 + (0.6 * (t - SUN.show)) / (SUN.launch - SUN.show));
      } catch {}
      if (t % 4 === 0) fx(dim, "truepiece:lightglint", above(), { size: 1.5 });
      return;
    }
    if (t === SUN.launch) {
      pos = above();
      dir = norm(sub(aimAt(p, SUN.range), pos));
      sound(dim, "mob.blaze.shoot", pos, 1.2, 0.6);
    }
    if (!valid(p)) {
      killFx(orb);
      return false;
    }
    const wall = rayBlock(dim, pos, dir, SUN.step);
    const next = add(pos, mul(dir, SUN.step));
    flown += SUN.step;
    if (wall || around(p, next, 1.8, dim).length || flown >= SUN.range) {
      blast(p, wall ? wall.at : next, c.pow);
      killFx(orb);
      return false;
    }
    pos = next;
    try {
      orb?.teleport(pos);
    } catch {}
    fx(dim, "truepiece:lighttrail", pos, { dx: -dir.x, dy: -dir.y, dz: -dir.z, len: 2.5 });
  }, SUN.launch + Math.ceil(SUN.range / SUN.step) + 4);
}

function heldId(p) {
  try {
    return p.getComponent("minecraft:inventory").container.getItem(p.selectedSlotIndex)?.typeId;
  } catch {
    return undefined;
  }
}

function gapBelow(p) {
  try {
    const hit = p.dimension.getBlockFromRay(add(p.location, { x: 0, y: 0.1, z: 0 }), { x: 0, y: -1, z: 0 },
      { maxDistance: 6, includeLiquidBlocks: true, includePassableBlocks: false });
    if (hit) return p.location.y - (hit.block.location.y + hit.faceLocation.y);
  } catch {}
  return Infinity;
}

function becomeOrb(p, st) {
  if (!wear(p, ORB_GEAR)) return false;
  st.on = true;
  pset(p, "orb", true);
  try {
    p.addEffect("invisibility", FLIGHT.max + 200, { amplifier: 0, showParticles: false });
  } catch {}
  fx(p.dimension, "truepiece:lightburst", add(p.location, MID), { size: 1.2 }, true);
  vfx(p.dimension, "flash", add(p.location, MID), { theme: "light", size: 0.5 });
  sound(p.dimension, "item.trident.riptide_3", p.location, 0.8, 1.8);
  return true;
}

function steer(p, st, t) {
  const dir = p.getViewDirection();
  const speed = (st.form ? FLIGHT.form : FLIGHT.speed) * (1 + (levelOf(p) - 1) * 0.0025);
  const want = mul(dir, speed);
  const below = gapBelow(p);
  if (want.y < 0 && below < FLIGHT.gap) want.y = Math.max(0, (FLIGHT.gap - below) * 0.3);
  if (want.y > 0 && rayBlock(p.dimension, add(p.location, { x: 0, y: 1.8, z: 0 }), UP, 0.9)) want.y = 0;
  st.v = add(st.v, mul(sub(want, st.v), FLIGHT.ease));
  noFall(p, 40);
  try {
    if (!p.getEffect("slow_falling")) p.addEffect("slow_falling", 60, { amplifier: 0, showParticles: false });
  } catch {}
  try {
    p.applyKnockback({ x: st.v.x, z: st.v.z }, st.v.y + 0.01);
  } catch {}
  const c = add(p.location, MID);
  const v = len(st.v) > 0.05 ? norm(st.v) : dir;
  fx(p.dimension, "truepiece:lighttrail", c, { dx: -v.x, dy: -v.y, dz: -v.z, len: 2.5 });
  if (t % 3 === 0) fx(p.dimension, "truepiece:lightglint", c, { size: 0.8 });
  if (!st.form) return;
  for (const e of around(p, c, FLIGHT.ram + 1)) {
    if (len(sub(add(e.location, MID), c)) > FLIGHT.ram || !once(p, e)) continue;
    hurt(p, e, 10 * power(p), { push: { dir: flat(v), h: 1.6, v: 0.4 } });
    fx(p.dimension, "truepiece:lightburst", add(e.location, MID), { size: 1 }, true);
    vfx(p.dimension, "hit", add(e.location, MID), { theme: "light", size: 1 });
  }
}

export const flying = (p) => orbs.has(p.id);

function fly(p, id) {
  if (orbs.has(p.id)) return false;
  if (ridingOn(p)) {
    say(p, "§7You can't fly as light while riding.");
    return false;
  }
  const st = { id, form: formOf(p) === "light", v: { x: 0, y: 0, z: 0 }, on: false, slot: p.selectedSlotIndex };
  orbs.set(p.id, st);
  act(p, "pika_mirror");
  fx(p.dimension, "truepiece:lightflash", hand(p), { size: 0.8 }, true);
  sound(p.dimension, "mob.evocation_illager.cast_spell", p.location, 0.7, 2);
  task((t) => {
    if (orbs.get(p.id) !== st) return false;
    if (!alive(p)) {
      land(p, "death");
      return false;
    }
    if (t < FLIGHT.gesture) return;
    if (!st.on) {
      if (!becomeOrb(p, st)) {
        orbs.delete(p.id);
        return false;
      }
      drain(p, needOf(p, MOVES[id]));
    } else if (t % 20 === 0 && !drain(p, flightDrain(p))) {
      say(p, "§9You ran out of energy.");
      land(p, "tired");
      return false;
    }
    if (p.selectedSlotIndex !== st.slot || heldId(p) !== POWER) {
      land(p, "release");
      return false;
    }
    if (ridingOn(p) || drained(p) || t > FLIGHT.max) {
      land(p, "stop");
      return false;
    }
    steer(p, st, t);
  }, FLIGHT.max + 40);
  return false;
}

function land(p, why) {
  const st = orbs.get(p.id);
  if (!st) return;
  orbs.delete(p.id);
  if (!st.on) return;
  pset(p, "orb", false);
  if (!valid(p)) return;
  try {
    p.removeEffect("invisibility");
  } catch {}
  if (why === "death") {
    if (formOf(p) !== "light") unwear(p, false);
    return;
  }
  if (why !== "form") {
    if (formOf(p) === "light") wear(p, FORM);
    else unwear(p, true);
  }
  noFall(p, 60);
  safeLanding(p);
  act(p, "pika_land");
  fx(p.dimension, "truepiece:lightburst", add(p.location, MID), { size: 1.4 }, true);
  vfx(p.dimension, "impact", add(p.location, UP), { theme: "light", size: 0.7 });
  sound(p.dimension, "random.fizz", p.location, 0.6, 1.8);
  const m = MOVES[st.id];
  if (!m) return;
  let ticks = m.cd * 20;
  for (const mod of cooldownMods) {
    try {
      ticks *= mod(p, m) ?? 1;
    } catch {}
  }
  setCooldown(p, st.id, Math.max(1, Math.round(ticks)));
  for (const h of castHooks) {
    try {
      h(p, m);
    } catch {}
  }
}

function buffs(p) {
  for (const [id, amplifier] of BUFFS) {
    try {
      p.addEffect(id, 60, { amplifier, showParticles: false });
    } catch {}
  }
}

const pureLight = {
  label: "Pure Light",
  power: 1.6,
  exitCooldown: 30,
  limit: "light_time",
  enter(p) {
    if (orbs.has(p.id)) land(p, "release");
    if (!wear(p, FORM)) return false;
    started.set(p.id, system.currentTick);
    buffs(p);
    act(p, "pika_glow");
    after(p, 10, () => {
      const at = add(p.location, MID);
      fx(p.dimension, "truepiece:lightflash", at, { size: 3 }, true);
      fx(p.dimension, "truepiece:lightburst", at, { size: 2.2 }, true);
      vfx(p.dimension, "transform", add(p.location, UP), { theme: "light", size: 1.3 });
      sound(p.dimension, "beacon.activate", at, 1.2, 1.4);
      shake(p.dimension, at, 0.3, 0.4, 10);
    });
    say(p, "§fPure Light! §7Use it again to return to flesh");
    return true;
  },
  tick(p, now) {
    const limit = setting("light_time");
    const age = (now - (started.get(p.id) ?? now)) / 20;
    if (limit > 0 && age >= limit) {
      endForm(p, "time");
      return;
    }
    const flying = orbs.get(p.id)?.on;
    if (limit > 0 && now % 20 < 10 && !flying) say(p, `§fPure Light §7· ${Math.ceil(limit - age)}s`);
    if (now % 40 < 10) {
      buffs(p);
      shed(p, LOWER, "§7Armour won't fit over a body of light.");
    }
    if (!flying) fx(p.dimension, "truepiece:lightglint", add(p.location, MID), { size: 1 });
  },
  exit(p, why) {
    if (orbs.has(p.id)) land(p, why === "death" ? "death" : "form");
    started.delete(p.id);
    unwear(p, why !== "death");
    for (const [id] of BUFFS) {
      try {
        p.removeEffect(id);
      } catch {}
    }
    if (why === "death" || !valid(p)) return;
    fx(p.dimension, "truepiece:lightburst", add(p.location, MID), { size: 1.6 }, true);
    sound(p.dimension, "random.fizz", p.location, 1, 1.4);
    if (!["toggle", "time", "sea"].includes(why)) return;
    try {
      p.addEffect("weakness", EXHAUST_TICKS, { amplifier: 1, showParticles: false });
      p.addEffect("slowness", EXHAUST_TICKS, { amplifier: 1, showParticles: false });
    } catch {}
    say(p, why === "time" ? "§7Your light fades. You are flesh again, and spent." : "§7You return to flesh, spent.");
  },
};

function stopped({ source: p, itemStack }) {
  const st = orbs.get(p?.id);
  if (!st) return;
  if (itemStack && itemStack.typeId !== POWER) return;
  land(p, "release");
}

world.afterEvents.itemStopUse.subscribe(stopped);
world.afterEvents.itemReleaseUse.subscribe(stopped);
world.afterEvents.itemCompleteUse.subscribe(stopped);

world.afterEvents.entityDie.subscribe(({ deadEntity: e }) => {
  let id;
  try {
    id = e.id;
  } catch {
    return;
  }
  if (orbs.has(id)) land(e, "death");
});

world.afterEvents.playerSpawn.subscribe(({ player: p }) => {
  system.runTimeout(() => {
    if (!valid(p) || orbs.has(p.id) || !pget(p, "orb", false)) return;
    pset(p, "orb", false);
    try {
      if ((p.getEffect("invisibility")?.duration ?? 0) > 20 * 30) p.removeEffect("invisibility");
    } catch {}
    if (!formOf(p)) unwear(p, true);
  }, 14);
});

keepForm.push((p) => !!orbs.get(p.id)?.on);

world.beforeEvents.entityHurt.subscribe(
  (ev) => {
    const p = ev.hurtEntity;
    if (skillMark.id === p.id && skillMark.tick === system.currentTick) return;
    if (fruitOf(p) !== "pika") return;
    const chance = orbs.get(p.id)?.on ? 1 : formOf(p) === "light" ? 0.55 : 0.12 + levelOf(p) * 0.0013;
    if (Math.random() >= chance) return;
    ev.cancel = true;
    const dim = p.dimension;
    const at = add(p.location, MID);
    system.run(() => {
      fx(dim, "truepiece:lightglint", at, { size: 1.4 });
      sound(dim, "random.fizz", at, 0.4, 1.9);
    });
  },
  { allowedDamageCauses: [EntityDamageCause.entityAttack, EntityDamageCause.projectile], entityFilter: { type: "minecraft:player" } },
);

world.beforeEvents.entityHurt.subscribe(
  (ev) => {
    const p = ev.hurtEntity;
    if (fruitOf(p) === "pika" && (formOf(p) === "light" || orbs.has(p.id))) ev.cancel = true;
  },
  { allowedDamageCauses: [EntityDamageCause.fall], entityFilter: { type: "minecraft:player" } },
);

registerFruit({
  id: "pika",
  item: "truepiece:fruit_pika",
  title: "§ePika Pika no Mi",
  kind: "Logia",
  lore: "The Light-Light Fruit. Your body is light: blows and arrows often pass straight through you, and while you hold Yata no Kagami you fly as an orb of light. Strike with lasers, kicks at the speed of light and storms of shining pearls, then become Pure Light to draw Ama no Murakumo and hurl a small sun.",
  forms: { light: pureLight },
  onEat(p) {
    sound(p.dimension, "beacon.activate", p.location, 1, 1.8);
    fx(p.dimension, "truepiece:lightburst", add(p.location, MID), { size: 1.5 }, true);
  },
  moves: {
    pika_beam: { name: "§ePika Beam", lv: 1, cd: 5, run: beam, info: "Fire a laser from your fingertip up to 40 blocks: it strikes the first foe and explodes." },
    pika_kick: { name: "§6Light Kick", lv: 1, cd: 6, run: kick, info: "Flash up to 16 blocks to the foe you look at, or 10 blocks ahead, and kick it far away." },
    pika_mirror: { paid: true, name: "§fYata no Kagami", lv: 5, cd: 3, run: (p) => fly(p, "pika_mirror"), info: "Hold to become an orb of light and fly where you look. Let go to land. Blows can't touch you while you fly." },
    pika_jewels: { name: "§eYasakani no Magatama", lv: 10, cd: 14, run: jewels, info: "For 2 seconds both hands fire a storm of pearls of light that burst on whatever they hit." },
    pika_flash: { name: "§fBlinding Flash", lv: 20, cd: 16, run: flash, info: "A burst of light that hurts and blinds every foe within 12 blocks who can see you." },
    pika_light: { name: "§fPure Light", lv: 50, cd: 1, toggle: "light", info: "Become a being of pure light: faster, stronger, harder to hit, with three new skills. It wears you out." },
    light_sword: { name: "§eAma no Murakumo", lv: 50, cd: 8, form: "light", run: sword, info: "Draw the sword of light and cut three times; the last cut sends a wave of light 10 blocks ahead." },
    light_flight: { paid: true, name: "§6Speed of Light", lv: 55, cd: 2, form: "light", run: (p) => fly(p, "light_flight"), info: "Hold to fly as light, faster than Yata no Kagami, ramming every foe in your path." },
    light_sun: { name: "§6Amaterasu", lv: 60, cd: 18, form: "light", run: sun, info: "Gather a small sun above your head and hurl it: it explodes, burning and blinding foes within 5 blocks." },
  },
});
