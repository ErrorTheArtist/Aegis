import { world, system, EntityDamageCause, EquipmentSlot } from "@minecraft/server";
import {
  add,
  around,
  dist,
  dot,
  flat,
  fx,
  hurt,
  knock,
  mul,
  norm,
  rayBlock,
  say,
  setting,
  sound,
  sub,
  task,
  tell,
  valid,
} from "./core.js";
import { awaken, awoken, cutscenesFor, quietRise, whyNot } from "./awakening.js";
import { cooldownMods, endForm, formOf, fruitOf, powerMods, registerFruit } from "./fruits.js";
import { UP, cone, feet, killFx, ridingOn, shake, shed, spawnFx, unwear, wear, yawOf } from "./kit.js";
import { REACH } from "./nika_reach.js";
import { vfx } from "./vfx.js";

const pumps = new Map();
const busy = new Map();
const stanced = new Map();
const started = new Map();
const hinted = new Set();
const RAD = Math.PI / 180;
const PUMP_TICKS = 800;
const EXHAUST_TICKS = 300;
const MID = { x: 0, y: 0.9, z: 0 };
const LOWER = [EquipmentSlot.Legs, EquipmentSlot.Feet];
const CHEST = { bound: "truepiece:nika_bound_body", sun: "truepiece:nika_sun_body" };
const GEAR = {
  bound: [[EquipmentSlot.Head, "truepiece:nika_bound_head"], [EquipmentSlot.Chest, CHEST.bound], ...LOWER.map((s) => [s, null])],
  sun: [[EquipmentSlot.Head, "truepiece:nika_sun_head"], [EquipmentSlot.Chest, CHEST.sun], ...LOWER.map((s) => [s, null])],
};
const BUFFS = {
  bound: [["jump_boost", 2], ["resistance", 1], ["strength", 1]],
  sun: [["jump_boost", 1], ["resistance", 1], ["speed", 1], ["strength", 1]],
};

const look = (p) => (formOf(p) === "bound" ? "haki" : formOf(p) === "sun" ? "sun" : "rubber");
const bulk = (p) => (formOf(p) === "bound" ? 1.3 : formOf(p) === "sun" ? 1.2 : 1);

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

function stance(p, form) {
  try {
    p.playAnimation(`animation.truepiece.player.${form}_stance`, {
      blendOutTime: 0.3,
      controller: "truepiece_stance",
      stopExpression: `!q.is_item_name_any('slot.armor.chest', 0, '${CHEST[form]}')`,
    });
    stanced.set(p.id, form);
  } catch {}
}

function unstance(p) {
  if (!stanced.delete(p.id)) return;
  play(p, "clear", "truepiece_stance");
}

function act(p, name, ticks, step = 0) {
  unstance(p);
  busy.set(p.id, system.currentTick + ticks);
  play(p, name, "truepiece_form", 0.2);
  play(p, step ? `${name}.r${step}` : "clear", "truepiece_reach");
  play(p, step ? `${name}.fp${step}` : `${name}.fp`, "truepiece_fp");
}

function keepStance(p, form) {
  if (stanced.get(p.id) === form || system.currentTick < (busy.get(p.id) ?? 0)) return;
  stance(p, form);
}

function after(p, delay, fn) {
  task((t) => {
    if (!alive(p)) return false;
    if (t < delay) return;
    fn();
    return false;
  }, delay + 2);
}

function rightOf(p) {
  const a = p.getRotation().y * RAD;
  return { x: -Math.cos(a), y: 0, z: -Math.sin(a) };
}

function facing(p) {
  const a = p.getRotation().y * RAD;
  return { x: -Math.sin(a), y: 0, z: Math.cos(a) };
}

function shoulder(p, side = 1) {
  return add(add(p.getHeadLocation(), { x: 0, y: -0.4, z: 0 }), mul(rightOf(p), 0.36 * side));
}

const pitchOf = (dir) => -Math.asin(Math.max(-1, Math.min(1, dir.y))) / RAD;

function place(e, at, dir, pitch = pitchOf(dir)) {
  try {
    e.teleport(at, { rotation: { x: 0, y: yawOf(dir) } });
  } catch {}
  try {
    e.setProperty("truepiece:pitch", Math.max(-90, Math.min(90, pitch)));
  } catch {}
}

function turnTo(p, at) {
  if (ridingOn(p)) return;
  const dir = norm(sub(at, p.getHeadLocation()));
  try {
    p.teleport(p.location, { rotation: { x: pitchOf(dir), y: yawOf(dir) } });
  } catch {}
}

function sweep(p, from, dir, a, b, r) {
  const found = new Map();
  for (let k = a; ; k = Math.min(b, k + 0.8)) {
    const at = add(from, mul(dir, k));
    for (const e of around(p, add(at, { x: 0, y: -0.9, z: 0 }), r)) found.set(e.id, e);
    if (k >= b) break;
  }
  return [...found.values()];
}

function clearance(p, max) {
  const eye = p.getHeadLocation();
  const dir = p.getViewDirection();
  const wall = rayBlock(p.dimension, eye, dir, max);
  let d = wall ? Math.max(0.5, wall.dist - 0.2) : max;
  for (const v of sweep(p, eye, dir, 0, d, 1.2)) {
    const along = dot(sub(add(v.location, MID), eye), dir) - 0.4;
    if (along > 0) d = Math.min(d, along);
  }
  return d;
}

function stepOf(name, d) {
  let best = REACH[name].steps[0];
  for (const s of REACH[name].steps) if (s <= d + 0.05) best = s;
  return best;
}

const ease = (out, t) => {
  const u = Math.max(0, Math.min(1, (t + 1 - out[0]) / (out[1] - out[0])));
  return 1 - (1 - u) ** 2;
};

function extend(p, o, onHit) {
  const hit = new Set();
  let last = 0.4;
  task((t) => {
    if (!alive(p)) return false;
    if (t + 1 <= o.out[0]) return;
    const from = shoulder(p, o.side ?? 1);
    const dir = o.aim?.(from) ?? p.getViewDirection();
    const to = typeof o.to === "function" ? o.to(from) : o.to;
    const now = Math.max(last, 0.4 + (to - 0.4) * ease(o.out, t));
    for (const v of sweep(p, from, dir, last, now, o.r ?? 1.4)) {
      if (hit.has(v.id)) continue;
      hit.add(v.id);
      const along = Math.max(0.4, Math.min(now, dot(sub(add(v.location, MID), from), dir)));
      onHit(v, add(from, mul(dir, along)), dir);
      if (!o.pierce) return false;
    }
    last = now;
    return t + 1 < o.out[1];
  }, o.out[1] + 2);
}

function pistol(p, c) {
  const d = clearance(p, 14);
  act(p, "pistol", 18, stepOf("pistol", d));
  sound(c.dim, "random.bow", c.eye, 1, 0.6);
  extend(p, { out: REACH.pistol.out, to: d, r: 1.4 }, (e, at, dir) => {
    hurt(p, e, 7 * c.pow, { push: { dir: flat(dir), h: 1.4, v: 0.35 } });
    fx(p.dimension, "truepiece:pow", at, { size: 0.9 });
    vfx(p.dimension, "punch", at, { theme: look(p), dir, size: 0.9 * bulk(p) });
    sound(p.dimension, "game.player.attack.strong", at, 1, 1.1);
  });
}

function gatling(p, c) {
  const d = clearance(p, 6);
  const range = Math.min(6.5, d + 1.2);
  act(p, "gatling", 63, stepOf("gatling", d));
  const last = new Map();
  sound(c.dim, "random.bow", c.eye, 1, 0.8);
  task((t) => {
    if (!alive(p) || t >= REACH.gatling.pump[1]) return false;
    if (t < REACH.gatling.pump[0] || t % 2) return;
    const dir = p.getViewDirection();
    const eye = p.getHeadLocation();
    if (t % 4 === 0) sound(p.dimension, "game.player.attack.strong", add(eye, mul(dir, 3)), 0.6, 1.2 + (t % 12) * 0.03);
    if (t % 4 === 0) vfx(p.dimension, "fists", add(eye, dir), { theme: look(p), dir, len: range, size: 0.8 * bulk(p) });
    for (const e of cone(p, eye, dir, range, 0.6)) {
      if (t - (last.get(e.id) ?? -99) < 10) continue;
      last.set(e.id, t);
      const l = e.location;
      hurt(p, e, 3 * c.pow, { push: { dir: flat(dir), h: 0.35, v: 0.12 } });
      fx(p.dimension, "truepiece:pow", add(l, { x: 0, y: 1.1, z: 0 }), { size: 0.7 });
      vfx(p.dimension, "hit", add(l, { x: 0, y: 1.1, z: 0 }), { theme: look(p), size: 0.7 });
    }
  }, 62);
}

function rocket(p, c) {
  const wall = rayBlock(c.dim, c.eye, c.dir, 24);
  if (!wall || wall.dist < 3) {
    say(p, "§cNothing to grab within 24 blocks.");
    return false;
  }
  act(p, "rocket", 25, stepOf("rocket", wall.dist));
  const target = wall.at;
  const launch = REACH.rocket.launch - 1;
  sound(c.dim, "random.bow", c.eye, 1, 0.5);
  after(p, REACH.rocket.out[1] - 1, () => {
    sound(p.dimension, "random.anvil_land", target, 0.5, 1.6);
    vfx(p.dimension, "hit", target, { theme: look(p), size: 0.8 });
  });
  const rammed = new Set();
  let away;
  task((t) => {
    if (!alive(p)) return false;
    if (t === launch) {
      const to = sub(target, p.location);
      const h = Math.hypot(to.x, to.z);
      away = flat(to);
      knock(p, away, Math.min(2.8, Math.max(0.6, h / 10)), Math.min(1.5, Math.max(0.3, 0.42 + to.y * 0.07)));
      sound(p.dimension, "item.trident.riptide_3", p.location, 1, 1.2);
      fx(p.dimension, "truepiece:wind", add(p.location, UP), { size: 1.2, dx: away.x, dy: 0, dz: away.z });
      vfx(p.dimension, "punch", add(p.location, UP), { theme: look(p), dir: away, size: bulk(p) });
    }
    if (t > launch) {
      for (const e of around(p, p.location, 2.6)) {
        if (rammed.has(e.id)) continue;
        rammed.add(e.id);
        const l = e.location;
        hurt(p, e, 6 * c.pow, { push: { dir: away, h: 1.4, v: 0.5 } });
        fx(p.dimension, "truepiece:pow", add(l, UP), { size: 0.8 });
        vfx(p.dimension, "hit", add(l, UP), { theme: look(p), size: 0.8 });
      }
    }
    return t < 30;
  }, 34);
}

function bazooka(p, c) {
  const step = stepOf("bazooka", clearance(p, 7));
  act(p, "bazooka", 18, step);
  sound(c.dim, "random.bow", c.eye, 1, 0.7);
  after(p, REACH.bazooka.out[1] - 1, () => {
    const eye = p.getHeadLocation();
    const dir = p.getViewDirection();
    sound(p.dimension, "wind_charge.burst", eye, 1.2, 0.8);
    sound(p.dimension, "mob.irongolem.hit", eye, 1, 0.7);
    fx(p.dimension, "truepiece:shock", add(eye, mul(dir, Math.min(step, 4))), { size: 1.6, dx: dir.x, dy: dir.y, dz: dir.z }, true);
    vfx(p.dimension, "roar", add(eye, mul(dir, Math.min(step, 4))), { theme: look(p), dir, len: 7, size: 1.2 * bulk(p) });
    for (const e of cone(p, eye, dir, 7, 0.7)) {
      const l = e.location;
      hurt(p, e, 12 * c.pow, { push: { dir: flat(dir), h: 3.2, v: 0.55 } });
      fx(p.dimension, "truepiece:pow", add(l, UP), { size: 1 });
      vfx(p.dimension, "impact", add(l, UP), { theme: look(p), size: 0.8 });
    }
  });
}

const pumping = (p) => (pumps.get(p.id) ?? 0) > system.currentTick;

function endPump(p) {
  if (!pumps.delete(p.id)) return;
  try {
    if (p.getEffect("speed")?.amplifier === 1) p.removeEffect("speed");
  } catch {}
}

function gearSecond(p, c) {
  act(p, "gear2", 28);
  pumps.set(p.id, system.currentTick + PUMP_TICKS);
  try {
    p.addEffect("speed", PUMP_TICKS, { amplifier: 1, showParticles: false });
  } catch {}
  sound(c.dim, "mob.warden.heartbeat", p.location, 1.2, 1.3);
  after(p, 18, () => {
    fx(p.dimension, "truepiece:steam", add(p.location, UP), { size: 1.6 }, true);
    vfx(p.dimension, "charge", add(p.location, UP), { theme: "rubber", size: 0.9 });
    sound(p.dimension, "random.fizz", p.location, 1, 0.8);
  });
  say(p, "§dGear Second! §7Faster, 25% stronger and quicker to recharge for 40s");
}

powerMods.push((p) => (pumping(p) ? 1.25 : 1));
cooldownMods.push((p, m) => (pumping(p) && m.id !== "nika_gear2" ? 0.8 : 1));

function elephantGun(p, c) {
  act(p, "elephant", 24);
  sound(c.dim, "mob.warden.heartbeat", c.eye, 1, 0.6);
  sound(c.dim, "random.bow", c.eye, 1, 0.4);
  after(p, 4, () => fx(p.dimension, "truepiece:steam", add(shoulder(p, 1), { x: 0, y: 1.2, z: 0 }), { size: 1.2 }));
  after(p, 11, () => {
    const dim = p.dimension;
    const at = add(p.location, mul(facing(p), 4.5));
    sound(dim, "random.explode", at, 1, 0.7);
    sound(dim, "random.anvil_land", at, 0.6, 0.5);
    fx(dim, "truepiece:dust", at, { size: 2 }, true);
    fx(dim, "truepiece:ring", add(at, { x: 0, y: 0.1, z: 0 }), { size: 1.6 }, true);
    fx(dim, "truepiece:debris", at, { radius: 3, height: 1.5 }, true);
    vfx(dim, "cataclysm", add(at, UP), { theme: look(p), size: 1.1 * bulk(p) });
    shake(dim, at, 0.45, 0.5, 14);
    for (const v of around(p, at, 4.2)) hurt(p, v, 16 * c.pow, { push: { dir: flat(sub(v.location, at)), h: 1.4, v: 0.75 } });
  });
}

function kongGun(p, c) {
  const d = clearance(p, 12);
  act(p, "kong", 21, stepOf("kong", d));
  sound(c.dim, "mob.irongolem.throw", c.eye, 1, 0.6);
  after(p, REACH.kong.out[0] - 1, () => sound(p.dimension, "random.explode", p.getHeadLocation(), 0.7, 1.4));
  extend(p, { out: REACH.kong.out, to: d, r: 1.8 }, (e, at, dir) => {
    hurt(p, e, 18 * c.pow, { push: { dir: flat(dir), h: 3.2, v: 0.5 } });
    fx(p.dimension, "truepiece:shock", at, { size: 1.6, dx: dir.x, dy: dir.y, dz: dir.z }, true);
    fx(p.dimension, "truepiece:pow", at, { size: 1.3 }, true);
    vfx(p.dimension, "impact", at, { theme: "haki", size: 1.2 });
    vfx(p.dimension, "punch", at, { theme: "haki", dir, size: 1.5 });
    sound(p.dimension, "mob.irongolem.hit", at, 1.2, 0.6);
    shake(p.dimension, at, 0.3, 0.3, 10);
  });
}

function culverin(p, c) {
  const foes = cone(p, c.eye, c.dir, 22, 0.7);
  if (!foes.length) {
    say(p, "§cNo foe in sight to chase.");
    return false;
  }
  const foe = foes.reduce((a, b) => (dist(a.location, c.eye) <= dist(b.location, c.eye) ? a : b));
  const mid = () => add(foe.location, MID);
  turnTo(p, mid());
  const d = Math.min(24, dist(c.eye, mid()) - 0.4);
  act(p, "culverin", 28, stepOf("culverin", d));
  sound(c.dim, "mob.irongolem.throw", c.eye, 1, 0.5);
  after(p, REACH.culverin.out[0] - 1, () => alive(foe) && turnTo(p, mid()));
  extend(
    p,
    {
      out: REACH.culverin.out,
      r: 1.6,
      aim: (from) => (alive(foe) ? norm(sub(mid(), from)) : undefined),
      to: (from) => (alive(foe) ? Math.min(24, dist(from, mid()) + 0.6) : d),
    },
    (e, at, dir) => {
      hurt(p, e, 14 * c.pow, { push: { dir: flat(dir), h: 2.2, v: 0.6 } });
      fx(p.dimension, "truepiece:shock", at, { size: 1.3, dx: dir.x, dy: dir.y, dz: dir.z }, true);
      vfx(p.dimension, "impact", at, { theme: "haki", size: 1 });
      sound(p.dimension, "mob.irongolem.hit", at, 1.2, 0.7);
    },
  );
}

function leoBazooka(p, c) {
  const step = stepOf("leo", clearance(p, 8));
  act(p, "leo", 22, step);
  sound(c.dim, "mob.irongolem.throw", c.eye, 1, 0.5);
  after(p, REACH.leo.out[1] - 1, () => {
    const eye = p.getHeadLocation();
    const dir = p.getViewDirection();
    const dim = p.dimension;
    sound(dim, "wind_charge.burst", eye, 1.4, 0.6);
    sound(dim, "random.explode", eye, 0.8, 1.1);
    fx(dim, "truepiece:shock", add(eye, mul(dir, Math.min(step, 2.5))), { size: 2.2, dx: dir.x, dy: dir.y, dz: dir.z }, true);
    fx(dim, "truepiece:wind", add(eye, mul(dir, 4)), { size: 1.8, dx: dir.x, dy: dir.y, dz: dir.z });
    vfx(dim, "roar", add(eye, mul(dir, Math.min(step, 2.5))), { theme: "haki", dir, len: 8, size: 1.5 });
    shake(dim, eye, 0.35, 0.4, 10);
    for (const e of cone(p, eye, dir, 8, 0.65)) {
      hurt(p, e, 20 * c.pow, { push: { dir: flat(dir), h: 3.8, v: 0.8 } });
      vfx(dim, "impact", add(e.location, UP), { theme: "haki", size: 1 });
    }
  });
}

function bajrang(p, c) {
  act(p, "bajrang", 36);
  sound(c.dim, "mob.warden.heartbeat", c.eye, 1.2, 0.7);
  after(p, 14, () => sound(p.dimension, "random.explode", shoulder(p, 1), 0.8, 0.6));
  after(p, 6, () => fx(p.dimension, "truepiece:cloud", add(shoulder(p, 1), { x: 0, y: 2, z: 0 }), { size: 1.4 }));
  extend(p, { out: REACH.bajrang.out, to: REACH.bajrang.len, r: 3.2, pierce: true }, (v, at) => {
    const l = v.location;
    hurt(p, v, 26 * c.pow, { push: { dir: flat(p.getViewDirection()), h: 3, v: 0.9 } });
    fx(p.dimension, "truepiece:pow", add(l, UP), { size: 1.6 }, true);
    vfx(p.dimension, "impact", add(l, UP), { theme: "sun", size: 1.4 });
    sound(p.dimension, "mob.irongolem.hit", at, 1.2, 0.5);
  });
  after(p, REACH.bajrang.out[1] - 1, () => {
    const dir = p.getViewDirection();
    shake(p.dimension, add(shoulder(p, 1), mul(dir, 9)), 0.45, 0.5, 16);
    vfx(p.dimension, "cataclysm", add(shoulder(p, 1), mul(dir, clearance(p, REACH.bajrang.len))), { theme: "sun", size: 1.6 });
  });
}

function strikeAt(p, at, pow) {
  const dim = p.dimension;
  sound(dim, "ambient.weather.lightning.impact", at, 1.2, 1);
  sound(dim, "ambient.weather.thunder", at, 1, 0.9);
  fx(dim, "truepiece:bolt", at, { size: 1.6 }, true);
  fx(dim, "truepiece:blast", at, { size: 1.4 }, true);
  fx(dim, "truepiece:ring", at, { size: 1.4 }, true);
  vfx(dim, "strike", at, { theme: "sun", size: 1.4 });
  vfx(dim, "impact", at, { theme: "sun", size: 1.2 });
  shake(dim, at, 0.4, 0.4, 14);
  for (const e of around(p, at, 4)) {
    hurt(p, e, 22 * pow, { cause: EntityDamageCause.lightning, push: { dir: flat(sub(e.location, at)), h: 1.2, v: 0.7 } });
  }
}

function landing(p, max) {
  const eye = p.getHeadLocation();
  const dir = p.getViewDirection();
  const wall = rayBlock(p.dimension, eye, dir, max);
  let d = wall ? wall.dist : max;
  for (const v of sweep(p, eye, dir, 0, d, 1.6)) {
    const along = dot(sub(add(v.location, MID), eye), dir);
    if (along > 0) d = Math.min(d, along);
  }
  return add(eye, mul(dir, d));
}

function thunderGrab(p, c) {
  act(p, "thunder", 24);
  const out = REACH.thunder.out;
  const hand = (t) => add(shoulder(p, 1), { x: 0, y: 0.6 + (REACH.thunder.len - 0.6) * ease(out, t), z: 0 });
  const bolt = spawnFx(c.dim, "truepiece:thunder", hand(0), 1.4);
  sound(c.dim, "ambient.weather.thunder", c.eye, 0.8, 1.3);
  const THROW = 12;
  let from;
  let to;
  let flight = 1;
  task((t) => {
    if (!alive(p)) {
      killFx(bolt);
      return false;
    }
    if (t < THROW) {
      if (valid(bolt)) place(bolt, hand(t), p.getViewDirection(), -80);
      if (t % 3 === 0) fx(p.dimension, "truepiece:spark", hand(t), { size: 0.8 });
      if (t === 8) vfx(p.dimension, "flash", hand(t), { theme: "sun", size: 0.8 });
      return;
    }
    if (t === THROW) {
      from = hand(t);
      to = landing(p, 26);
      flight = Math.max(2, Math.ceil(dist(from, to) / 2.5));
      sound(p.dimension, "item.trident.thunder", from, 1, 1.3);
    }
    const k = Math.min(1, (t - THROW + 1) / flight);
    if (valid(bolt)) place(bolt, add(from, mul(sub(to, from), k)), norm(sub(to, from)));
    if (k < 1) return;
    strikeAt(p, to, c.pow);
    killFx(bolt);
    return false;
  }, 40);
}

function rubberWorld(p, c) {
  act(p, "toon", 22);
  after(p, 6, () => {
    const dim = p.dimension;
    const at = feet(p);
    const ring = spawnFx(dim, "truepiece:toon", at, 1);
    sound(dim, "mob.slime.big", at, 1.4, 0.5);
    vfx(dim, "sweep", add(at, UP), { theme: "sun", size: 2.2 });
    shake(dim, at, 0.3, 0.6, 12);
    const foes = around(p, at, 10);
    let n = 0;
    task((t) => {
      if (t % 18 === 0 && n < 3) {
        n++;
        for (const e of foes) {
          if (!alive(e) || dist(e.location, at) > 14) continue;
          const l = feet(e);
          hurt(p, e, 6 * c.pow, { push: { dir: flat(sub(l, at)), h: 0.4, v: 1.1 } });
          fx(dim, "truepiece:ring", l, { size: 0.8 });
          vfx(dim, "hit", add(l, UP), { theme: "sun", size: 0.9 });
        }
        sound(dim, "mob.slime.big", at, 1, 0.6 + n * 0.15);
      }
      if (t >= 54) {
        killFx(ring);
        return false;
      }
    }, 60);
  });
}

function buffs(p, form) {
  for (const [id, amp] of BUFFS[form]) {
    try {
      p.addEffect(id, 60, { amplifier: amp, showParticles: false });
    } catch {}
  }
}

function boundRise(p) {
  act(p, "gear4", 30);
  const dim = p.dimension;
  sound(dim, "mob.warden.heartbeat", p.location, 1.2, 0.9);
  sound(dim, "random.bow", p.location, 1, 0.3);
  task((t) => {
    if (!valid(p) || formOf(p) !== "bound") return false;
    if (t === 5) {
      fx(p.dimension, "truepiece:steam", add(p.location, UP), { size: 1.4 }, true);
      sound(p.dimension, "random.fizz", p.location, 1, 0.7);
    }
    if (t < 16) return;
    const here = feet(p);
    fx(p.dimension, "truepiece:steam", add(here, { x: 0, y: 1.6, z: 0 }), { size: 2 }, true);
    fx(p.dimension, "truepiece:shock", add(here, UP), { size: 1.6, dx: 0, dy: 1, dz: 0 }, true);
    fx(p.dimension, "truepiece:ring", here, { size: 1.3 }, true);
    vfx(p.dimension, "transform", add(here, UP), { theme: "haki", size: 1.1 });
    sound(p.dimension, "mob.ravager.roar", here, 0.7, 1.3);
    shake(p.dimension, here, 0.25, 0.4, 8);
    return false;
  }, 18);
}

const DRUMS = [0, 5, 10, 13, 16];

function sunRise(p) {
  act(p, "gear5", 36);
  task((t) => {
    if (!valid(p) || formOf(p) !== "sun") return false;
    const dim = p.dimension;
    if (DRUMS.includes(t)) sound(dim, "note.bd", p.location, 1.4, t >= 13 ? 0.7 : 0.55);
    if (t === 2) sound(dim, "mob.warden.heartbeat", p.location, 1.2, 0.7);
    if (t !== 12) return t < 16;
    const head = add(p.location, { x: 0, y: 2.1, z: 0 });
    fx(dim, "truepiece:cloud", head, { size: 1.8 }, true);
    fx(dim, "truepiece:ring", feet(p), { size: 1.6 }, true);
    fx(dim, "truepiece:blast", head, { size: 1.2 }, true);
    vfx(dim, "transform", add(feet(p), UP), { theme: "sun", size: 1.5 });
    vfx(dim, "flash", head, { theme: "sun", size: 0.7 });
    sound(dim, "random.levelup", head, 1, 0.6);
    sound(dim, "ambient.weather.thunder", head, 0.5, 1.6);
    shake(dim, head, 0.2, 0.5, 10);
  }, 18);
}

function aura(p, form, now) {
  const dim = p.dimension;
  if (form === "bound") {
    if (now % 40 < 10) fx(dim, "truepiece:steam", add(p.location, { x: 0, y: 1.7, z: 0 }), { size: 0.7 });
    return;
  }
  if (now % 20 < 10) fx(dim, "truepiece:cloud", add(p.location, { x: 0, y: 2, z: 0 }), { size: 0.6 });
  if (now % 60 < 10) {
    sound(dim, "note.bd", p.location, 0.45, 0.55);
    system.runTimeout(() => valid(p) && sound(p.dimension, "note.bd", p.location, 0.45, 0.55), 5);
  }
}

function gearForm(form, label, power, exitCooldown, rise, hello) {
  return {
    label,
    power,
    exitCooldown,
    limit: "gear_time",
    enter(p) {
      if (form === "sun" && !awoken(p) && cutscenesFor(p)) {
        if (!whyNot(p) && awaken(p)) return false;
        if (!hinted.has(p.id)) tell(p, "§7Your Gear Fifth awakening plays when you use it standing still on open, flat ground.");
        hinted.add(p.id);
      }
      if (!wear(p, GEAR[form])) return false;
      endPump(p);
      started.set(p.id, system.currentTick);
      buffs(p, form);
      if (!(form === "sun" && quietRise(p))) rise(p);
      say(p, hello);
      return true;
    },
    tick(p, now) {
      const limit = setting("gear_time");
      const age = (now - (started.get(p.id) ?? now)) / 20;
      if (limit > 0 && age >= limit) {
        endForm(p, "time");
        return;
      }
      if (limit > 0 && now % 20 < 10) say(p, `${form === "bound" ? "§cBoundman" : "§fGear Fifth"} §7· ${Math.ceil(limit - age)}s`);
      if (now % 40 < 10) {
        buffs(p, form);
        shed(p, LOWER, "§7Armour won't fit over the gear.");
      }
      aura(p, form, now);
      keepStance(p, form);
    },
    exit(p, why) {
      started.delete(p.id);
      busy.delete(p.id);
      unstance(p);
      unwear(p, why !== "death");
      for (const [id] of BUFFS[form]) {
        try {
          p.removeEffect(id);
        } catch {}
      }
      if (why === "death" || !valid(p)) return;
      fx(p.dimension, "truepiece:steam", add(p.location, UP), { size: 1.8 }, true);
      sound(p.dimension, "random.fizz", p.location, 1, 0.6);
      if (!["toggle", "time", "sea"].includes(why)) return;
      try {
        p.addEffect("weakness", EXHAUST_TICKS, { amplifier: 1, showParticles: false });
        p.addEffect("slowness", EXHAUST_TICKS, { amplifier: 1, showParticles: false });
      } catch {}
      say(p, why === "time" ? `§7${label} runs out. You shrink back, exhausted.` : "§7You deflate, exhausted.");
    },
  };
}

world.beforeEvents.entityHurt.subscribe(
  (ev) => {
    if (fruitOf(ev.hurtEntity) === "nika") ev.cancel = true;
  },
  { allowedDamageCauses: [EntityDamageCause.lightning, EntityDamageCause.fall], entityFilter: { type: "minecraft:player" } },
);

system.runInterval(() => {
  const now = system.currentTick;
  for (const [id, until] of pumps) {
    const p = world.getEntity(id);
    if (!p || now >= until) {
      pumps.delete(id);
      if (p) say(p, "§dGear Second wears off.");
      continue;
    }
    fx(p.dimension, "truepiece:steam", add(p.location, { x: 0, y: 1.2, z: 0 }), { size: 0.6 });
  }
}, 10);

world.afterEvents.entityDie.subscribe(({ deadEntity: e }) => {
  let id;
  try {
    id = e.id;
  } catch {
    return;
  }
  pumps.delete(id);
  busy.delete(id);
  stanced.delete(id);
});

world.afterEvents.playerLeave.subscribe(({ playerId }) => {
  pumps.delete(playerId);
  busy.delete(playerId);
  stanced.delete(playerId);
  started.delete(playerId);
});

registerFruit({
  id: "nika",
  item: "truepiece:fruit_nika",
  title: "§fHito Hito no Mi, Model: Nika",
  kind: "Mythical Zoan",
  lore: "The fruit of the Sun God. Your body turns to rubber: you stretch, bounce and shrug off falls and lightning. Pump up into Gear Second, blow up a giant arm, harden into Gear Fourth's Boundman, and awaken Gear Fifth to fight with a cartoon's freedom.",
  forms: {
    bound: gearForm("bound", "Gear Fourth: Boundman", 1.5, 30, boundRise, "§cGear Fourth: Boundman! §7Use the gear again to deflate"),
    sun: gearForm("sun", "Gear Fifth", 1.8, 60, sunRise, "§fGear Fifth! §7The drums of liberation are beating"),
  },
  onEat(p) {
    sound(p.dimension, "mob.slime.big", p.location, 1, 0.7);
    fx(p.dimension, "truepiece:cloud", add(p.location, UP), { size: 1 }, true);
  },
  moves: {
    nika_pistol: { name: "§6Gomu Gomu no Pistol", lv: 1, cd: 4, run: pistol, info: "Stretch your arm up to 14 blocks into a punch that knocks the first foe back." },
    nika_gatling: { name: "§eGomu Gomu no Gatling", lv: 1, cd: 12, run: gatling, info: "For 3 seconds, both arms pump out a storm of stretching punches at everything in front of you." },
    nika_rocket: { name: "§bGomu Gomu no Rocket", lv: 10, cd: 8, run: rocket, info: "Grab a block up to 24 blocks away and slingshot yourself to it, ramming foes on the way." },
    nika_bazooka: { name: "§cGomu Gomu no Bazooka", lv: 20, cd: 10, run: bazooka, info: "Slam both palms forward and blast every foe in front of you far away." },
    nika_gear2: { name: "§dGear Second", lv: 30, cd: 90, run: gearSecond, info: "For 40 seconds you run faster, hit 25% harder and your other skills recharge 20% faster." },
    nika_elephant: { name: "§4Gear Third: Elephant Gun", lv: 40, cd: 14, run: elephantGun, info: "Blow your arm up to a giant size and bring it crashing down on the ground ahead." },
    nika_gear4: { name: "§cGear Fourth: Boundman", lv: 50, cd: 1, toggle: "bound", info: "Coat your swollen body in haki and bounce: tougher, stronger, three new skills. It wears you out." },
    nika_gear5: { name: "§fGear Fifth", lv: 75, cd: 1, toggle: "sun", info: "Awaken the Sun God: the strongest form, with three cartoon-wild skills. It wears you out." },
    bound_kong: { name: "§cKong Gun", lv: 50, cd: 6, form: "bound", slotOf: "nika_pistol", run: kongGun, info: "Pull your fist into your arm and blast it out 12 blocks with crushing force." },
    bound_culverin: { name: "§4Culverin", lv: 55, cd: 9, form: "bound", slotOf: "nika_gatling", run: culverin, info: "Lock on to the nearest foe in sight, up to 22 blocks away, and chase it with your fist." },
    bound_leo: { name: "§6Leo Bazooka", lv: 60, cd: 10, form: "bound", slotOf: "nika_rocket", run: leoBazooka, info: "A twin palm strike of hardened haki that blasts everything in front far away." },
    nika_bajrang: { name: "§eBajrang Gun", lv: 75, cd: 12, form: "sun", slotOf: "nika_pistol", run: bajrang, info: "Your arm grows colossal, then you drive it 18 blocks forward through everything in its way." },
    nika_thunder: { name: "§bThunder Grab", lv: 80, cd: 10, form: "sun", slotOf: "nika_gatling", run: thunderGrab, info: "Stretch your arm into the sky, catch a bolt of lightning and hurl it where you aim." },
    nika_toon: { name: "§fRubber World", lv: 85, cd: 14, form: "sun", slotOf: "nika_rocket", run: rubberWorld, info: "Slap the ground into rubber: foes within 10 blocks bounce three times." },
  },
});
