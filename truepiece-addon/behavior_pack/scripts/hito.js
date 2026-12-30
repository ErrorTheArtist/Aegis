import { world, system, EntityDamageCause, EquipmentSlot } from "@minecraft/server";
import {
  add,
  around,
  dist,
  flat,
  fx,
  hurt,
  hurtMods,
  knock,
  mul,
  noFall,
  norm,
  rayBlock,
  safeLanding,
  say,
  setting,
  sound,
  sub,
  task,
  valid,
} from "./core.js";
import { cooldownMods, drained, endForm, formOf, fruitOf, pickNext, power, powerMods, registerFruit } from "./fruits.js";
import { vfx } from "./vfx.js";
import {
  UP,
  cone,
  dismiss,
  feet,
  forgetGiant,
  giant,
  grow,
  holdProp,
  hush,
  keepGiant,
  keepStance,
  killFx,
  mount,
  mountOf,
  mountType,
  offChest,
  onMount,
  pose,
  remount,
  ridingOn,
  seenBy,
  shake,
  shed,
  spawnFx,
  unpose,
  unwear,
  wear,
} from "./kit.js";

const guards = new Map();
const marks = new Map();
const rumbles = new Map();
const ALL_SLOTS = [EquipmentSlot.Head, EquipmentSlot.Chest, EquipmentSlot.Legs, EquipmentSlot.Feet];
const GUARD_TICKS = 100;
const SCOPE_TICKS = 200;
const RUMBLE_TICKS = 800;
const EXHAUST_TICKS = 300;
const LOWER = [EquipmentSlot.Legs, EquipmentSlot.Feet];
const MONSTER_HEAD = "truepiece:hito_monster_head";
const MONSTER_SNARL = "truepiece:hito_monster_roar";
const MONSTER_CHEST = "truepiece:hito_monster_body";
const MONSTER = [[EquipmentSlot.Head, MONSTER_HEAD], [EquipmentSlot.Chest, MONSTER_CHEST], ...LOWER.map((s) => [s, null])];
const MONSTER_STOP = offChest(MONSTER_CHEST);
const HEAVY_STOP = offChest("truepiece:hito_fur");
const MONSTER_BUFFS = [["resistance", 2], ["strength", 1], ["speed", 0], ["jump_boost", 1]];
const MONSTER_RISE = 30;
const MOUTH = 4.2;
const monsters = new Map();
const snarls = new Map();

function alive(e) {
  try {
    return valid(e) && e.getComponent("minecraft:health").currentValue > 0;
  } catch {
    return false;
  }
}

function headOf(e) {
  try {
    return e.getHeadLocation();
  } catch {
    return add(e.location, { x: 0, y: 1.6, z: 0 });
  }
}

function strike(p, delay, fn) {
  task((t) => {
    if (!alive(p)) return false;
    if (t < delay) return;
    fn(p.getHeadLocation(), p.getViewDirection());
    return false;
  }, delay + 2);
}

function kokuteiCross(p, c) {
  pose(p, "cross");
  sound(c.dim, "game.player.attack.strong", c.eye, 1, 0.8);
  strike(p, 4, (eye, dir) => {
    const at = add(eye, mul(dir, 2.2));
    fx(p.dimension, "truepiece:cross", at, { size: 1.3 }, true);
    vfx(p.dimension, "punch", at, { theme: "rose", dir, size: 1 });
    sound(p.dimension, "mob.irongolem.hit", at, 1, 1.2);
    for (const e of cone(p, eye, dir, 3.8, 0.55)) hurt(p, e, 8 * c.pow, { push: { dir: flat(dir), h: 0.9, v: 0.3 } });
  });
}

function endGuard(p) {
  const g = guards.get(p.id);
  if (!g) return;
  guards.delete(p.id);
  if (valid(g.ball)) fx(g.ball.dimension, "truepiece:fur", add(g.ball.location, { x: 0, y: 1.2, z: 0 }), { size: 1.6 }, true);
  killFx(g.ball);
  if (!valid(p)) return;
  unpose(p, "guard");
  for (const [id, amp] of [["resistance", 3], ["slowness", 2]]) {
    try {
      if (p.getEffect(id)?.amplifier === amp) p.removeEffect(id);
    } catch {}
  }
}

function guardPoint(p, c) {
  endGuard(p);
  pose(p, "guard");
  const ball = spawnFx(c.dim, "truepiece:furball", p.location, 0.4);
  const g = { ball, pow: c.pow, until: system.currentTick + GUARD_TICKS, bounced: new Map() };
  guards.set(p.id, g);
  try {
    p.addEffect("resistance", GUARD_TICKS, { amplifier: 3, showParticles: false });
    p.addEffect("slowness", GUARD_TICKS, { amplifier: 2, showParticles: false });
  } catch {}
  fx(c.dim, "truepiece:fur", add(p.location, UP), { size: 1.4 }, true);
  vfx(c.dim, "hit", add(p.location, UP), { theme: "rose", size: 1.3 });
  sound(c.dim, "mob.wolf.shake", p.location, 1, 0.7);
  sound(c.dim, "mob.slime.big", p.location, 1, 0.6);
  say(p, "§6Guard Point §7· attacks bounce off your fur");
  task((t) => {
    if (guards.get(p.id) !== g) return false;
    if (!alive(p) || formOf(p) || system.currentTick >= g.until) {
      endGuard(p);
      return false;
    }
    if (!valid(ball)) return;
    try {
      ball.teleport(p.location, { rotation: { x: 0, y: p.getRotation().y } });
      if (t < 6) ball.setProperty("truepiece:size", 0.4 + (0.6 * (t + 1)) / 6);
    } catch {}
  }, GUARD_TICKS + 4);
}

world.afterEvents.entityHurt.subscribe(
  ({ hurtEntity: v, damageSource: s }) => {
    let g;
    try {
      g = guards.get(v.id);
    } catch {
      return;
    }
    const a = s?.damagingEntity;
    if (!g || !valid(a) || a.id === v.id) return;
    if (dist(a.location, v.location) > 5) return;
    const now = system.currentTick;
    if (now - (g.bounced.get(a.id) ?? -99) < 10) return;
    g.bounced.set(a.id, now);
    knock(a, flat(sub(a.location, v.location)), 1.6, 0.45);
    hurt(v, a, 3 * g.pow);
    fx(v.dimension, "truepiece:fur", add(a.location, { x: 0, y: 1, z: 0 }), { size: 0.8 });
    vfx(v.dimension, "hit", add(a.location, UP), { theme: "rose", size: 0.6 });
    sound(v.dimension, "mob.slime.big", v.location, 1, 1.2);
  },
  { entityFilter: { type: "minecraft:player" } },
);

function jumpingPoint(p, c) {
  pose(p, "leap");
  const dir = flat(c.dir);
  sound(c.dim, "mob.irongolem.throw", p.location, 1, 0.8);
  fx(c.dim, "truepiece:dust", feet(p), { size: 1 }, true);
  noFall(p, 40);
  task((t) => {
    if (!alive(p)) return false;
    if (t === 3) {
      knock(p, dir, 0.8, 1.25);
      sound(p.dimension, "mob.horse.jump", p.location, 1, 1);
    }
    if (t > 3 && !p.isOnGround) {
      noFall(p, 20);
      if (t % 3 === 0) fx(p.dimension, "truepiece:fur", feet(p), { size: 0.4 });
    }
    if (t > 8 && p.isOnGround) {
      const at = p.location;
      const dim = p.dimension;
      sound(dim, "mob.horse.land", at, 1.2, 0.7);
      sound(dim, "random.anvil_land", at, 0.5, 0.6);
      fx(dim, "truepiece:dust", add(at, { x: 0, y: 0.1, z: 0 }), { size: 1.6 }, true);
      fx(dim, "truepiece:ring", add(at, { x: 0, y: 0.1, z: 0 }), { size: 1.2 }, true);
      vfx(dim, "slam", add(at, UP), { theme: "earth", size: 0.8 });
      for (const e of around(p, at, 3.5)) hurt(p, e, 6 * c.pow, { push: { dir: flat(sub(e.location, at)), h: 0.9, v: 0.5 } });
      return false;
    }
  }, 120);
}

function hornPoint(p, c) {
  pose(p, "horn");
  const dir = flat(c.dir);
  knock(p, dir, 2.2, 0.2);
  noFall(p, 40);
  sound(c.dim, "mob.horse.angry", c.eye, 1, 0.8);
  sound(c.dim, "item.trident.riptide_3", c.eye, 0.8, 1.3);
  vfx(c.dim, "sweep", add(p.location, UP), { theme: "earth", size: 0.7 });
  const hit = new Set();
  task((t) => {
    if (!alive(p)) return false;
    if (t % 2 === 0) fx(p.dimension, "truepiece:dust", feet(p), { size: 0.6 });
    if (t % 4 === 0) vfx(p.dimension, "dust", add(p.location, UP), { theme: "earth", size: 0.8 });
    const front = add(add(p.location, UP), mul(dir, 1.2));
    for (const e of around(p, front, 1.9)) {
      if (hit.has(e.id)) continue;
      hit.add(e.id);
      hurt(p, e, 10 * c.pow, { push: { dir, h: 0.5, v: 1.1 } });
      fx(p.dimension, "truepiece:fur", e.location, { size: 0.8 });
      vfx(p.dimension, "hit", add(e.location, UP), { theme: "earth", size: 0.9 });
      sound(p.dimension, "mob.irongolem.throw", e.location, 1, 1.1);
    }
    if (t === 5) knock(p, dir, 1.6, 0.1);
    return t < 10;
  }, 12);
}

function brainScope(p, c) {
  const found = cone(p, c.eye, c.dir, 24, 0.85);
  if (!found.length) {
    say(p, "§cNo foes in sight.");
    return false;
  }
  pose(p, "scope");
  const until = system.currentTick + SCOPE_TICKS;
  for (const e of found) {
    marks.set(`${p.id}|${e.id}`, { until, e });
    fx(c.dim, "truepiece:scope", add(headOf(e), { x: 0, y: 0.6, z: 0 }), { size: 1.2 }, true);
  }
  sound(c.dim, "random.orb", c.eye, 1, 0.6);
  say(p, `§cBrain Point: Scope §7· ${found.length} weak point${found.length > 1 ? "s" : ""} marked`);
}

hurtMods.push((src, e) => {
  const m = marks.get(`${src.id}|${e.id}`);
  return m && system.currentTick < m.until ? 1.4 : 1;
});

const rumbling = (p) => (rumbles.get(p.id) ?? 0) > system.currentTick && fruitOf(p) === "hito";

function rumbleBall(p, c) {
  pose(p, "rumble");
  rumbles.set(p.id, system.currentTick + RUMBLE_TICKS);
  try {
    p.addEffect("speed", RUMBLE_TICKS, { amplifier: 0, showParticles: false });
  } catch {}
  sound(c.dim, "random.eat", p.location, 1, 1);
  sound(c.dim, "random.burp", p.location, 0.8, 1.2);
  fx(c.dim, "truepiece:pulse", feet(p), { size: 1.4 }, true);
  vfx(c.dim, "charge", add(p.location, UP), { theme: "rose", size: 0.8 });
  say(p, "§6Rumble Ball! §7Skills recharge twice as fast for 40s");
}

function endRumble(p) {
  rumbles.delete(p.id);
  try {
    if (p.getEffect("speed")?.amplifier === 0) p.removeEffect("speed");
  } catch {}
}

powerMods.push((p) => (rumbling(p) ? 1.15 : 1));
cooldownMods.push((p, m) => (rumbling(p) && m.id !== "hito_rumble" ? 0.5 : 1));

system.runInterval(() => {
  const now = system.currentTick;
  for (const [id, m] of marks) {
    if (now >= m.until || !alive(m.e)) {
      marks.delete(id);
      continue;
    }
    fx(m.e.dimension, "truepiece:scope", add(headOf(m.e), { x: 0, y: 0.6, z: 0 }), { size: 0.8 });
  }
  for (const [id, until] of rumbles) {
    const p = world.getEntity(id);
    if (!p || now >= until) {
      rumbles.delete(id);
      if (p) say(p, "§6The Rumble Ball wears off.");
      continue;
    }
    if (fruitOf(p) !== "hito") {
      endRumble(p);
      continue;
    }
    fx(p.dimension, "truepiece:pulse", feet(p), { size: 0.8 });
  }
}, 10);

world.afterEvents.entityDie.subscribe(({ deadEntity: e }) => {
  let id;
  try {
    id = e.id;
  } catch {
    return;
  }
  rumbles.delete(id);
  if (guards.has(id)) endGuard(e);
});

function heavyBuffs(p) {
  try {
    p.addEffect("strength", 60, { amplifier: 1, showParticles: false });
    p.addEffect("resistance", 60, { amplifier: 0, showParticles: false });
  } catch {}
}

function heavyRise(p) {
  pose(p, "heavy");
  const dim = p.dimension;
  sound(dim, "mob.polarbear.warning", p.location, 1, 0.8);
  sound(dim, "armor.equip_leather", p.location, 1, 0.7);
  fx(dim, "truepiece:fur", add(p.location, UP), { size: 1.2 }, true);
  task((t) => {
    if (!valid(p) || formOf(p) !== "heavy") return false;
    if (t < 12) return;
    const here = feet(p);
    fx(p.dimension, "truepiece:fur", add(here, UP), { size: 1.8 }, true);
    fx(p.dimension, "truepiece:dust", here, { size: 1.4 }, true);
    fx(p.dimension, "truepiece:ring", here, { size: 1.3 }, true);
    vfx(p.dimension, "transform", add(here, UP), { theme: "earth", size: 1 });
    sound(p.dimension, "mob.ravager.roar", here, 0.7, 1.4);
    shake(p.dimension, here, 0.25, 0.4, 8);
    return false;
  }, 14);
}

function heavyGong(p, c) {
  pose(p, "gong");
  strike(p, 3, (eye, dir) => {
    const at = add(eye, mul(dir, 2));
    sound(p.dimension, "block.bell.hit", at, 1.2, 0.6);
    sound(p.dimension, "random.anvil_land", at, 0.5, 0.5);
    fx(p.dimension, "truepiece:shock", at, { size: 1.2, dx: dir.x, dy: dir.y, dz: dir.z }, true);
    vfx(p.dimension, "punch", at, { theme: "earth", dir, size: 1.5 });
    for (const e of cone(p, eye, dir, 4.4, 0.6)) {
      hurt(p, e, 15 * c.pow, { push: { dir: flat(dir), h: 1.7, v: 0.45 } });
      vfx(p.dimension, "impact", add(e.location, UP), { theme: "earth", size: 0.8 });
      fx(p.dimension, "truepiece:ring", add(e.location, UP), { size: 0.7 });
    }
  });
}

function roseoHit(p, e, pow, last) {
  hurt(p, e, 10 * pow, last ? { push: { dir: flat(sub(e.location, p.location)), h: 1.2, v: 0.4 } } : {});
  fx(e.dimension, "truepiece:blossom", add(e.location, { x: 0, y: 1.2, z: 0 }), { size: last ? 1.4 : 1 }, true);
  vfx(e.dimension, "hit", add(e.location, { x: 0, y: 1.2, z: 0 }), { theme: "rose", size: last ? 1.3 : 0.8 });
  sound(e.dimension, "mob.irongolem.hit", e.location, 1, last ? 0.9 : 1.3);
  try {
    e.addEffect("slowness", 40, { amplifier: 1, showParticles: false });
  } catch {}
}

function kokuteiRoseo(p, c) {
  pose(p, "roseo");
  const dir = flat(c.dir);
  knock(p, dir, 1.7, 0.15);
  sound(c.dim, "mob.horse.angry", c.eye, 0.8, 1.2);
  const struck = new Map();
  task((t) => {
    if (!alive(p)) return false;
    if (t <= 8) {
      const front = add(add(p.location, UP), mul(dir, 1.4));
      for (const e of around(p, front, 2.2)) {
        if (struck.has(e.id)) continue;
        struck.set(e.id, e);
        roseoHit(p, e, c.pow, false);
      }
    }
    if (t >= 18) {
      for (const e of struck.values()) if (alive(e)) roseoHit(p, e, c.pow, true);
      return false;
    }
  }, 20);
}

function kokuteiPalme(p, c) {
  pose(p, "palm");
  strike(p, 4, (eye, dir) => {
    sound(p.dimension, "wind_charge.burst", eye, 1.2, 0.7);
    sound(p.dimension, "game.player.attack.strong", eye, 1, 0.6);
    fx(p.dimension, "truepiece:shock", add(eye, dir), { size: 1.8, dx: dir.x, dy: dir.y, dz: dir.z }, true);
    fx(p.dimension, "truepiece:wind", add(eye, mul(dir, 3)), { size: 1.4, dx: dir.x, dy: dir.y, dz: dir.z });
    vfx(p.dimension, "roar", add(eye, dir), { theme: "rose", dir, len: 6, size: 1.1 });
    for (const e of cone(p, eye, dir, 6.5, 0.75)) hurt(p, e, 9 * c.pow, { push: { dir: flat(dir), h: 2.6, v: 0.5 } });
  });
}

function steedOf(p) {
  const d = mountOf(p);
  return d && onMount(p) ? d : undefined;
}

function walkRise(d) {
  grow(d);
  holdProp(d, "truepiece:act", 1, 0, 14);
  const l = d.location;
  fx(d.dimension, "truepiece:fur", add(l, UP), { size: 1.8 }, true);
  fx(d.dimension, "truepiece:dust", l, { size: 1.4 }, true);
  vfx(d.dimension, "transform", add(l, UP), { theme: "earth", size: 1 });
  sound(d.dimension, "mob.horse.angry", l, 1, 0.9);
  sound(d.dimension, "armor.equip_leather", l, 1, 0.6);
}

function stampede(p, c) {
  const d = steedOf(p);
  if (!d) return false;
  holdProp(d, "truepiece:act", 3, 0, 40);
  try {
    d.addEffect("speed", 40, { amplifier: 3, showParticles: false });
  } catch {}
  sound(c.dim, "mob.horse.angry", d.location, 1.2, 0.7);
  const last = new Map();
  task((t) => {
    const r = steedOf(p);
    if (!alive(p) || !r) return false;
    const dir = flat(p.getViewDirection());
    const front = add(add(r.location, { x: 0, y: 0.8, z: 0 }), mul(dir, 1.5));
    if (t % 2 === 0) fx(r.dimension, "truepiece:dust", r.location, { size: 0.8 });
    if (t % 4 === 0) vfx(r.dimension, "dust", add(r.location, UP), { theme: "earth", size: 1 });
    if (t % 5 === 0) sound(r.dimension, "mob.horse.gallop", r.location, 1, 0.9);
    for (const e of around(p, front, 2.2)) {
      if (t - (last.get(e.id) ?? -99) < 10) continue;
      last.set(e.id, t);
      const side = flat(sub(e.location, r.location));
      hurt(p, e, 8 * c.pow, { push: { dir: norm(add(dir, side)), h: 1.3, v: 0.6 } });
      vfx(r.dimension, "hit", add(e.location, UP), { theme: "earth", size: 0.9 });
    }
    return t < 40;
  }, 42);
}

function hoofQuake(p, c) {
  const d = steedOf(p);
  if (!d) return false;
  holdProp(d, "truepiece:act", 1, 0, 14);
  sound(c.dim, "mob.horse.angry", d.location, 1.3, 0.8);
  task((t) => {
    const r = steedOf(p);
    if (!alive(p) || !r) return false;
    if (t < 14) return;
    const at = r.location;
    const dim = r.dimension;
    sound(dim, "random.explode", at, 0.8, 0.9);
    sound(dim, "mob.ravager.stun", at, 1, 0.8);
    fx(dim, "truepiece:ring", add(at, { x: 0, y: 0.15, z: 0 }), { size: 2.4 }, true);
    fx(dim, "truepiece:dust", at, { size: 2.2 }, true);
    fx(dim, "truepiece:debris", at, { radius: 7, height: 2 });
    vfx(dim, "slam", add(at, UP), { theme: "earth", size: 1.6 });
    shake(dim, at, 0.4, 0.6, 14);
    for (const e of around(p, at, 7)) hurt(p, e, 12 * c.pow, { push: { dir: flat(sub(e.location, at)), h: 0.9, v: 0.8 } });
    return false;
  }, 16);
}

function antlerToss(p, c) {
  const d = steedOf(p);
  if (!d) return false;
  holdProp(d, "truepiece:act", 2, 0, 6);
  sound(c.dim, "mob.horse.angry", d.location, 1, 1.1);
  task((t) => {
    const r = steedOf(p);
    if (!alive(p) || !r) return false;
    if (t < 6) return;
    const dir = flat(p.getViewDirection());
    const head = add(add(r.location, UP), mul(dir, 1.6));
    const foes = around(p, head, 2.6).sort((a, b) => dist(a.location, head) - dist(b.location, head));
    if (!foes.length) {
      sound(r.dimension, "mob.horse.breathe", r.location, 1, 1);
      return false;
    }
    const e = foes[0];
    hurt(p, e, 14 * c.pow, { push: { dir: mul(dir, -1), h: 0.9, v: 1.3 } });
    fx(r.dimension, "truepiece:fur", e.location, { size: 1 }, true);
    vfx(r.dimension, "impact", add(e.location, UP), { theme: "earth", size: 0.8 });
    sound(r.dimension, "mob.irongolem.throw", e.location, 1.2, 0.8);
    return false;
  }, 8);
}

const monsterNow = (p) => alive(p) && formOf(p) === "monster";

function snarl(p, ticks) {
  if (!monsterNow(p)) return;
  const now = system.currentTick;
  const was = snarls.get(p.id) ?? 0;
  snarls.set(p.id, Math.max(was, now + ticks));
  if (was <= now) wear(p, [[EquipmentSlot.Head, MONSTER_SNARL]]);
  task(() => {
    const until = snarls.get(p.id);
    if (until === undefined || !monsterNow(p)) return false;
    if (system.currentTick < until) return;
    snarls.delete(p.id);
    wear(p, [[EquipmentSlot.Head, MONSTER_HEAD]]);
    return false;
  }, ticks + 80);
}

function monsterBuffs(p) {
  for (const [id, amp] of MONSTER_BUFFS) {
    try {
      p.addEffect(id, 60, { amplifier: amp, showParticles: false });
    } catch {}
  }
}

function monsterRise(p) {
  const dim = p.dimension;
  const l = p.location;
  fx(dim, "truepiece:fur", add(l, { x: 0, y: 2.5, z: 0 }), { size: 3 }, true);
  fx(dim, "truepiece:smoke", l, { size: 3 }, true);
  vfx(dim, "transform", add(l, UP), { theme: "rose", size: 2.4 });
  sound(dim, "mob.ravager.roar", l, 1.2, 0.7);
  shake(dim, l, 0.4, 1, 20);
  task((t) => {
    if (!monsterNow(p)) return false;
    if (t === 2) {
      giant(p, "monster_rise", MONSTER_STOP);
      pose(p, "monster_burst");
      seenBy(p);
    }
    if (t === 12) snarl(p, 18);
    if (t === 13) {
      const at = add(p.location, { x: 0, y: MOUTH, z: 0 });
      sound(p.dimension, "mob.ravager.roar", at, 1.5, 0.5);
      sound(p.dimension, "mob.warden.roar", at, 1, 0.9);
      fx(p.dimension, "truepiece:ring", at, { size: 3 }, true);
      vfx(p.dimension, "roar", at, { theme: "rose", dir: flat(p.getViewDirection()), len: 10, size: 2.2 });
      shake(p.dimension, at, 0.5, 1, 24);
    }
    if (t < MONSTER_RISE) return;
    const at = p.location;
    fx(p.dimension, "truepiece:ring", add(at, { x: 0, y: 0.15, z: 0 }), { size: 2.6 }, true);
    fx(p.dimension, "truepiece:dust", at, { size: 2.2 }, true);
    vfx(p.dimension, "slam", add(at, UP), { theme: "earth", size: 1.8 });
    sound(p.dimension, "mob.ravager.stun", at, 1, 0.6);
    return false;
  }, MONSTER_RISE + 2);
}

function monsterSmash(p, c) {
  if (!monsterNow(p)) return false;
  pose(p, "monster_smash");
  snarl(p, 20);
  sound(c.dim, "mob.ravager.roar", p.location, 1, 1.1);
  task((t) => {
    if (!monsterNow(p)) return false;
    if (t < 9) return;
    const at = add(p.location, mul(flat(p.getViewDirection()), 3));
    const dim = p.dimension;
    sound(dim, "random.explode", at, 1, 0.7);
    sound(dim, "mob.ravager.stun", at, 1, 0.6);
    sound(dim, "random.anvil_land", at, 0.6, 0.5);
    fx(dim, "truepiece:ring", add(at, { x: 0, y: 0.15, z: 0 }), { size: 3 }, true);
    fx(dim, "truepiece:dust", at, { size: 2.6 }, true);
    fx(dim, "truepiece:debris", at, { radius: 6, height: 2.5 });
    vfx(dim, "cataclysm", add(at, UP), { theme: "earth", size: 1.3 });
    shake(dim, at, 0.6, 0.8, 18);
    for (const e of around(p, at, 5.5)) hurt(p, e, 12 * c.pow, { push: { dir: flat(sub(e.location, at)), h: 1.1, v: 1 } });
    return false;
  }, 12);
}

function monsterRoar(p, c) {
  if (!monsterNow(p)) return false;
  pose(p, "monster_roar");
  snarl(p, 30);
  task((t) => {
    if (!monsterNow(p)) return false;
    if (t < 6) return;
    const dir = flat(p.getViewDirection());
    const at = p.location;
    const head = add(at, { x: dir.x * 1.6, y: MOUTH, z: dir.z * 1.6 });
    const dim = p.dimension;
    sound(dim, "mob.ravager.roar", head, 2, 0.5);
    sound(dim, "mob.warden.roar", head, 1.5, 0.8);
    fx(dim, "truepiece:ring", head, { size: 3.4 }, true);
    fx(dim, "truepiece:wind", add(head, mul(dir, 2)), { size: 2.2, dx: dir.x, dy: 0, dz: dir.z }, true);
    vfx(dim, "roar", head, { theme: "rose", dir, len: 10, size: 2.4 });
    shake(dim, head, 0.5, 1.2, 24);
    for (const e of around(p, at, 10)) {
      if (!hurt(p, e, 6 * c.pow, { push: { dir: flat(sub(e.location, at)), h: 1.6, v: 0.5 } })) continue;
      try {
        e.addEffect("weakness", 120, { amplifier: 0, showParticles: true });
        e.addEffect("slowness", 120, { amplifier: 1, showParticles: true });
      } catch {}
    }
    return false;
  }, 8);
}

function rampage(p, c) {
  if (!monsterNow(p)) return false;
  pose(p, "monster_rampage");
  snarl(p, 60);
  sound(c.dim, "mob.ravager.roar", p.location, 1.2, 0.9);
  task((t) => {
    if (!monsterNow(p)) return false;
    if (t >= 5 && (t - 5) % 10 === 0) {
      const dir = flat(p.getViewDirection());
      const side = ((t - 5) / 10) % 2 === 0 ? { x: dir.z, y: 0, z: -dir.x } : { x: -dir.z, y: 0, z: dir.x };
      const o = add(p.location, { x: 0, y: 2, z: 0 });
      const dim = p.dimension;
      sound(dim, "mob.ravager.bite", o, 1, 0.7);
      sound(dim, "game.player.attack.strong", o, 1, 0.6);
      fx(dim, "truepiece:wind", add(o, mul(dir, 3)), { size: 1.8, dx: side.x, dy: 0, dz: side.z }, true);
      vfx(dim, "hit", add(o, mul(dir, 3)), { theme: "rose", size: 1.3 });
      vfx(dim, "dust", add(o, mul(dir, 3)), { theme: "earth", size: 1.2 });
      const push = norm(add(side, mul(dir, 0.5)));
      for (const e of cone(p, o, dir, 6.5, 0)) hurt(p, e, 5 * c.pow, { push: { dir: push, h: 1.4, v: 0.6 } });
    }
    return t < 56;
  }, 60);
}

function trample(p) {
  const at = p.location;
  const foes = around(p, at, 2.6);
  if (!foes.length) return;
  const pow = power(p);
  for (const e of foes) hurt(p, e, 2 * pow, { push: { dir: flat(sub(e.location, at)), h: 0.8, v: 0.35 } });
}

world.beforeEvents.entityHurt.subscribe(
  (ev) => {
    if (formOf(ev.hurtEntity) === "monster") ev.cancel = true;
  },
  { allowedDamageCauses: [EntityDamageCause.fall], entityFilter: { type: "minecraft:player" } },
);

const heavyForm = {
  label: "Heavy Point",
  power: 1.2,
  exitCooldown: 3,
  enter(p) {
    endGuard(p);
    if (!wear(p, [[EquipmentSlot.Head, "truepiece:hito_antlers"], [EquipmentSlot.Chest, "truepiece:hito_fur"],
      [EquipmentSlot.Legs, null], [EquipmentSlot.Feet, null]])) return false;
    heavyBuffs(p);
    heavyRise(p);
    say(p, "§4Heavy Point");
    return true;
  },
  tick(p, now) {
    if (now % 40 < 10) {
      heavyBuffs(p);
      shed(p, [EquipmentSlot.Legs, EquipmentSlot.Feet], "§7Armour won't fit over Heavy Point fur.");
    }
    keepStance(p, "heavy_stance", HEAVY_STOP, "heavy");
  },
  exit(p, why) {
    hush(p, 0);
    unwear(p, why !== "death");
    for (const e of ["strength", "resistance"]) {
      try {
        p.removeEffect(e);
      } catch {}
    }
    if (why !== "death") fx(p.dimension, "truepiece:fur", add(p.location, UP), { size: 1.2 }, true);
  },
};

const walkers = new Map();

function saddle(id, w, now) {
  const p = world.getEntity(id);
  if (!valid(p) || formOf(p) !== "walk") return walkers.delete(id);
  if (onMount(p)) {
    w.off = 0;
    return;
  }
  if (now < w.grace) return;
  if (mountOf(p) && !ridingOn(p) && !drained(p) && alive(p) && now - w.back > 5) {
    if (remount(p)) {
      w.back = now;
      pickNext(p);
      return;
    }
    if (++w.off < 5) return;
  }
  walkers.delete(id);
  endForm(p, "dismount");
}

system.runInterval(() => {
  const now = system.currentTick;
  for (const [id, w] of [...walkers]) saddle(id, w, now);
}, 1);

const walkForm = {
  label: "Walk Point",
  power: 1.3,
  exitCooldown: 20,
  enter(p) {
    if (ridingOn(p)) {
      say(p, "§cDismount first.");
      return false;
    }
    endGuard(p);
    if (!wear(p, ALL_SLOTS.map((s) => [s, null]))) return false;
    const l = p.location;
    const d = mount(p, "truepiece:reindeer", { x: l.x, y: l.y + 0.1, z: l.z });
    if (!d) {
      unwear(p, true);
      say(p, "§cThere's no room for a reindeer here.");
      return false;
    }
    try {
      p.addEffect("invisibility", 999999, { amplifier: 0, showParticles: false });
    } catch {}
    walkRise(d);
    walkers.set(p.id, { off: 0, back: -99, grace: system.currentTick + 10 });
    say(p, "§2Walk Point! §7Move to run · jump to leap · pick Walk Point to change back");
    return true;
  },
  tick(p, now) {
    const d = mountOf(p);
    if (!d) {
      endForm(p, "dismount");
      return;
    }
    if (now % 40 < 10) shed(p, ALL_SLOTS, "§7Armour won't fit a reindeer.");
    let speed = 0;
    try {
      const v = d.getVelocity();
      speed = Math.hypot(v.x, v.z);
    } catch {}
    if (speed > 0.15) sound(d.dimension, "mob.horse.gallop", d.location, 0.6, 1.2);
  },
  exit(p, why) {
    const d = dismiss(p);
    if (d) {
      fx(d.dimension, "truepiece:fur", add(d.location, UP), { size: 1.6 }, true);
      fx(d.dimension, "truepiece:dust", d.location, { size: 1.2 }, true);
      try {
        d.remove();
      } catch {}
    }
    if (!valid(p)) return;
    try {
      p.removeEffect("invisibility");
    } catch {}
    unwear(p, why !== "death");
    if (why !== "death") noFall(p, 40);
  },
};

const monsterForm = {
  label: "Monster Point",
  power: 1.6,
  exitCooldown: 60,
  limit: "monster_time",
  enter(p) {
    if (!rumbling(p)) {
      say(p, "§cMonster Point needs a Rumble Ball in your system.");
      return false;
    }
    if (ridingOn(p)) {
      say(p, "§cDismount first.");
      return false;
    }
    if (rayBlock(p.dimension, add(p.location, UP), UP, 3.6)) {
      say(p, "§cThere's no room for the monster here.");
      return false;
    }
    endGuard(p);
    if (!wear(p, MONSTER)) return false;
    endRumble(p);
    monsters.set(p.id, system.currentTick);
    monsterBuffs(p);
    monsterRise(p);
    say(p, "§4Monster Point! §7Use it again to change back");
    return true;
  },
  tick(p, now) {
    const limit = setting("monster_time");
    const age = (now - (monsters.get(p.id) ?? now)) / 20;
    if (limit > 0 && age >= limit) {
      endForm(p, "time");
      return;
    }
    if (ridingOn(p)) {
      endForm(p, "ride");
      return;
    }
    if (limit > 0 && now % 20 < 10) say(p, `§4Monster Point §7· ${Math.ceil(limit - age)}s`);
    if (now % 40 < 10) {
      monsterBuffs(p);
      shed(p, LOWER, "§7Armour won't fit the monster.");
    }
    if (age * 20 >= MONSTER_RISE) {
      keepGiant(p, "monster", MONSTER_STOP);
      keepStance(p, "monster_stance", MONSTER_STOP, "monster");
    }
    let speed = 0;
    try {
      const v = p.getVelocity();
      speed = Math.hypot(v.x, v.z);
    } catch {}
    if (speed > 0.08 && p.isOnGround) {
      if (now % 20 < 10) {
        sound(p.dimension, "mob.ravager.step", p.location, 1, 0.6);
        fx(p.dimension, "truepiece:dust", p.location, { size: 1.2 });
      }
      trample(p);
    }
  },
  exit(p, why) {
    monsters.delete(p.id);
    snarls.delete(p.id);
    forgetGiant(p);
    if (!valid(p)) return;
    unwear(p, why !== "death");
    giant(p, "clear", MONSTER_STOP);
    pose(p, "clear");
    for (const [id, amp] of MONSTER_BUFFS) {
      try {
        if (p.getEffect(id)?.amplifier === amp) p.removeEffect(id);
      } catch {}
    }
    try {
      if ((p.getEffect("invisibility")?.duration ?? 0) > 100000) p.removeEffect("invisibility");
    } catch {}
    if (why === "death") return;
    fx(p.dimension, "truepiece:fur", add(p.location, { x: 0, y: 2.5, z: 0 }), { size: 3 }, true);
    fx(p.dimension, "truepiece:smoke", p.location, { size: 3 }, true);
    noFall(p, 60);
    safeLanding(p);
    if (!["toggle", "ride", "time", "sea"].includes(why)) return;
    try {
      p.addEffect("weakness", EXHAUST_TICKS, { amplifier: 1, showParticles: false });
      p.addEffect("slowness", EXHAUST_TICKS, { amplifier: 1, showParticles: false });
    } catch {}
    say(p, why === "time" ? "§4Monster Point wears off. §7You're exhausted." : "§7You shrink back, exhausted.");
  },
};

mountType("truepiece:reindeer", 0.75);

registerFruit({
  id: "hito",
  item: "truepiece:fruit_hito",
  title: "§dHito Hito no Mi, Model: Human",
  kind: "Zoan",
  lore: "The Human-Human Fruit. Grow a reindeer's strength, antlers, hooves and fur, change between Heavy Point and Walk Point, and with a Rumble Ball become the giant Monster Point.",
  forms: { heavy: heavyForm, walk: walkForm, monster: monsterForm },
  onEat(p) {
    sound(p.dimension, "mob.wolf.shake", p.location, 0.8, 0.9);
    fx(p.dimension, "truepiece:fur", add(p.location, UP), { size: 1.2 }, true);
  },
  moves: {
    hito_cross: { name: "§dKokutei Cross", lv: 1, cd: 5, run: kokuteiCross, info: "Cross your hooves and strike everything in front of you in an X." },
    hito_guard: { name: "§6Guard Point", lv: 1, cd: 14, run: guardPoint, info: "For 5 seconds, puff up into a ball of fur: you take far less damage and attackers bounce off." },
    hito_jump: { name: "§aJumping Point", lv: 10, cd: 10, run: jumpingPoint, info: "Spring high into the air and stomp down where you land." },
    hito_horn: { name: "§eHorn Point", lv: 20, cd: 9, run: hornPoint, info: "Charge forward antlers first and toss every foe you hit into the air." },
    hito_scope: { name: "§cBrain Point: Scope", lv: 30, cd: 18, run: brainScope, info: "Mark the foes you look at for 10 seconds. Your skills deal 40% more damage to them." },
    hito_heavy: { name: "§4Heavy Point", lv: 40, cd: 1, toggle: "heavy", info: "Become a huge reindeer-man: stronger, tougher, and three new skills." },
    hito_rumble: { name: "§6Rumble Ball", lv: 50, cd: 90, run: rumbleBall, info: "For 40 seconds your skills recharge twice as fast and hit 15% harder. Monster Point needs one." },
    hito_walk: { name: "§2Walk Point", lv: 60, cd: 1, toggle: "walk", info: "Become a swift reindeer. Damage to the reindeer reaches you weakened." },
    hito_monster: { name: "§4Monster Point", lv: 85, cd: 1, toggle: "monster", info: "With a Rumble Ball in your system, grow into a giant raging monster for a short time: Resistance III, Strength II, Speed and higher jumps, and no fall damage. It uses up the Rumble Ball and leaves you exhausted." },
    heavy_gong: { name: "§6Heavy Gong", lv: 40, cd: 7, form: "heavy", run: heavyGong, info: "A crushing hoof punch that rings like a gong and sends foes flying." },
    heavy_roseo: { name: "§dKokutei Roseo", lv: 45, cd: 9, form: "heavy", run: kokuteiRoseo, info: "Rush in and strike twice, leaving blossom-shaped hoof marks that slow foes." },
    heavy_palme: { name: "§bKokutei Palme", lv: 50, cd: 8, form: "heavy", run: kokuteiPalme, info: "A palm strike that blasts the air and pushes everything in front far away." },
    walk_stampede: { name: "§2Stampede", lv: 60, cd: 8, form: "walk", run: stampede, info: "Charge for 2 seconds, trampling and tossing aside every foe in your way." },
    walk_quake: { name: "§6Hoof Quake", lv: 70, cd: 10, form: "walk", run: hoofQuake, info: "Rear up and stamp down, shaking the ground all around you." },
    walk_toss: { name: "§eAntler Toss", lv: 80, cd: 12, form: "walk", run: antlerToss, info: "Hook the nearest foe in front on your antlers and fling it over your back." },
    monster_smash: { name: "§6Monster Smash", lv: 85, cd: 9, form: "monster", run: monsterSmash, info: "Raise both fists and slam the ground ahead, launching everything nearby." },
    monster_roar: { name: "§cMonster Roar", lv: 90, cd: 14, form: "monster", run: monsterRoar, info: "A roar that blasts back every foe within 10 blocks and leaves them weak and slow." },
    monster_rampage: { name: "§4Rampage", lv: 95, cd: 12, form: "monster", run: rampage, info: "Swing both arms wildly for 3 seconds, swatting aside everything in front." },
  },
});
