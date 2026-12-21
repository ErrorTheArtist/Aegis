import { world, system, EquipmentSlot, EntityDamageCause, InputButton, ButtonState } from "@minecraft/server";
import {
  FORM_TAG,
  add,
  around,
  dot,
  flat,
  fx,
  groundBelow,
  hurt,
  knock,
  len,
  mul,
  noFall,
  norm,
  pjson,
  pjsonSet,
  rayBlock,
  rotY,
  safeLanding,
  say,
  setting,
  sound,
  sub,
  task,
  valid,
} from "./core.js";
import { drained, endForm, formOf, formStack, levelOf, registerFruit, stripFormItems } from "./fruits.js";

const UP = { x: 0, y: 1, z: 0 };
const DIMS = ["minecraft:overworld", "minecraft:nether", "minecraft:the_end"];
const liveFx = new Set();
const dragons = new Map();
const dragonStart = new Map();
const clouds = new Map();
const jaws = new Map();

const yawOf = (dir) => (Math.atan2(-dir.x, dir.z) * 180) / Math.PI;
const feet = (e) => add(e.location, { x: 0, y: 0.1, z: 0 });

function spawnFx(dim, id, loc, size = 1) {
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

function killFx(e) {
  if (!e) return;
  liveFx.delete(e.id);
  try {
    if (e.isValid) e.remove();
  } catch {}
}

function dragonOf(p) {
  const d = dragons.get(p.id);
  return valid(d) ? d : undefined;
}

function cone(p, eye, dir, reach, cosMin) {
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

function blades(p, c, o) {
  const origin = o.from ?? add(c.eye, mul(c.dir, 1.2));
  for (let i = 0; i < o.count; i++) {
    const dir = norm(rotY(c.dir, (i - (o.count - 1) / 2) * o.spread));
    launch(p, c, origin, dir, o);
  }
}

function launch(p, c, origin, dir, o) {
  const dim = p.dimension;
  const e = spawnFx(dim, "truepiece:kaifu", origin, o.size);
  const yaw = yawOf(dir);
  const hit = new Set();
  let pos = origin;
  let gone = 0;
  task((t) => {
    if (!valid(p)) {
      killFx(e);
      return false;
    }
    const wall = rayBlock(dim, pos, dir, o.speed);
    const next = wall ? wall.at : add(pos, mul(dir, o.speed));
    for (const v of around(p, add(next, { x: 0, y: -0.8, z: 0 }), 1.3 * o.size + 0.8, dim)) {
      if (hit.has(v.id)) continue;
      hit.add(v.id);
      hurt(p, v, o.dmg * c.pow, { push: { dir: flat(dir), h: o.kb ?? 0.8, v: 0.25 } });
      if (o.bolt) fx(dim, "truepiece:bolt", add(v.location, { x: 0, y: 2.6, z: 0 }), { size: 0.7 });
    }
    pos = next;
    gone += o.speed;
    if (valid(e)) {
      try {
        e.teleport(pos, { rotation: { x: 0, y: yaw } });
      } catch {}
    }
    if (t % 2 === 0) fx(dim, "truepiece:wind", pos, { size: o.size * 0.8, dx: dir.x, dy: dir.y, dz: dir.z });
    if (o.bolt && t % 3 === 0) fx(dim, "truepiece:spark", pos, { size: o.size * 0.5 });
    if (wall || gone >= o.range) {
      fx(dim, "truepiece:wind", pos, { size: o.size * 1.4, dx: -dir.x, dy: 0.3, dz: -dir.z });
      if (o.bolt) fx(dim, "truepiece:bolt", add(pos, { x: 0, y: 2.6, z: 0 }), { size: 1 });
      killFx(e);
      return false;
    }
  }, Math.ceil(o.range / o.speed) + 5);
}

function smash(p, at, pow, r, dmg) {
  const dim = p.dimension;
  sound(dim, "item.trident.thunder", at, 1, 1.2);
  sound(dim, "random.explode", at, 0.6, 1.3);
  fx(dim, "truepiece:ring", add(at, { x: 0, y: 0.1, z: 0 }), { size: r / 3 }, true);
  fx(dim, "truepiece:spark", add(at, UP), { size: 1.4 });
  for (let i = 0; i < 3; i++) {
    fx(dim, "truepiece:bolt", add(at, { x: (Math.random() - 0.5) * r, y: 2.6, z: (Math.random() - 0.5) * r }), { size: 0.8 });
  }
  for (const e of around(p, at, r)) {
    hurt(p, e, dmg * pow, { push: { dir: flat(sub(e.location, p.location)), h: 1.1, v: 0.55 } });
  }
}

function whirl(p, c, o) {
  const dim = p.dimension;
  const tor = spawnFx(dim, "truepiece:tatsumaki", o.centre(), o.size);
  const touched = new Map();
  sound(dim, "mob.breeze.whirl", o.centre(), 1.5, o.pitch);
  sound(dim, "wind_charge.burst", o.centre(), 1, 0.7);
  task((t) => {
    const base = o.alive() ? o.centre() : undefined;
    if (!valid(p) || !base) {
      killFx(tor);
      return false;
    }
    if (o.follow && valid(tor)) {
      try {
        tor.teleport(base);
      } catch {}
    }
    if (t % 3 === 0) fx(dim, "truepiece:swirl", base, { radius: o.radius * 0.6, height: o.height });
    if (t % 6 === 0) fx(dim, "truepiece:debris", base, { radius: o.radius * 0.5, height: o.height * 0.6 });
    if (t % 14 === 0) sound(dim, "mob.breeze.whirl", base, 1, o.pitch);
    const core = { x: base.x, y: base.y + o.height * 0.35, z: base.z };
    for (const e of around(p, core, o.radius)) {
      touched.set(e.id, e);
      const to = sub(base, e.location);
      const d = Math.hypot(to.x, to.z) || 1;
      const inward = { x: to.x / d, y: 0, z: to.z / d };
      const spin = { x: -inward.z, y: 0, z: inward.x };
      const pull = add(mul(inward, Math.min(0.5, d * 0.09)), mul(spin, 0.35));
      const lift = e.location.y < base.y + o.height * 0.6 ? 0.22 : 0.02;
      if (t % 2 === 0) knock(e, norm(pull), len(pull), lift);
      if (t % 10 === 0 && t < o.ticks) hurt(p, e, o.dmg * c.pow);
    }
    if (t >= o.ticks) {
      for (const e of touched.values()) {
        if (!valid(e)) continue;
        knock(e, flat(sub(e.location, base)), 1.4, 0.9);
        hurt(p, e, o.dmg * 2 * c.pow);
      }
      fx(dim, "truepiece:wind", add(base, UP), { size: 2, dx: 0, dy: 1, dz: 0 }, true);
      sound(dim, "breeze_wind_charge.burst", base, 1.4, 0.6);
      killFx(tor);
      return false;
    }
  }, o.ticks + 2);
}

function boloBreath(p, c) {
  sound(c.dim, "mob.blaze.shoot", c.eye, 1, 0.6);
  sound(c.dim, "mob.enderdragon.growl", c.eye, 0.5, 1.5);
  task((t) => {
    if (!valid(p) || drained(p)) return false;
    const eye = p.getHeadLocation();
    const dir = p.getViewDirection();
    const mouth = add(eye, mul(dir, 0.7));
    if (t % 2 === 0) fx(p.dimension, "truepiece:breath", mouth, { size: 1, dx: dir.x, dy: dir.y, dz: dir.z });
    if (t % 10 === 0) {
      sound(p.dimension, "fire.fire", mouth, 0.8, 1.1);
      const reach = Math.min(8, rayBlock(p.dimension, eye, dir, 8)?.dist ?? 8);
      for (const e of cone(p, eye, dir, reach, 0.8)) hurt(p, e, 5 * c.pow, { fire: 4, push: { dir: flat(dir), h: 0.35, v: 0.12 } });
    }
    return t < 24;
  }, 26);
}

function kaifu(p, c) {
  sound(c.dim, "breeze_wind_charge.burst", c.eye, 1, 1.2);
  sound(c.dim, "mob.breeze.shoot", c.eye, 1, 0.9);
  blades(p, c, { count: 3, spread: 12, speed: 1.3, range: 26, dmg: 7, size: 1 });
}

function cloudPuff(p, size) {
  fx(p.dimension, "truepiece:cloud", feet(p), { size }, true);
  fx(p.dimension, "truepiece:ember", feet(p), { size: size * 0.8 });
}

function flameClouds(p, c) {
  clouds.set(p.id, { until: system.currentTick + 160, steps: 6 });
  try {
    p.addEffect("slow_falling", 160, { amplifier: 0, showParticles: false });
  } catch {}
  noFall(p, 220);
  knock(p, { x: 0, z: 0 }, 0, 0.75);
  cloudPuff(p, 1.3);
  sound(c.dim, "fire.fire", c.eye, 1, 0.8);
  sound(c.dim, "breeze_wind_charge.burst", c.eye, 0.8, 1.4);
  say(p, "§dFlame Clouds §7· jump in the air to step on the clouds");
  task((t) => {
    const s = clouds.get(p.id);
    if (!valid(p) || !s || system.currentTick > s.until) {
      clouds.delete(p.id);
      if (valid(p)) safeLanding(p);
      return false;
    }
    if (t % 4 === 0 && !p.isOnGround) fx(p.dimension, "truepiece:cloud", feet(p), { size: 0.7 });
  }, 170);
}

world.afterEvents.playerButtonInput.subscribe(
  ({ player: p }) => {
    const s = clouds.get(p.id);
    if (!s || system.currentTick > s.until || s.steps <= 0) return;
    if (p.isOnGround || formOf(p) === "dragon") return;
    s.steps--;
    knock(p, flat(p.getViewDirection()), 0.5, 0.8);
    noFall(p, 120);
    cloudPuff(p, 1.1);
    sound(p.dimension, "breeze_wind_charge.burst", p.location, 0.6, 1.6);
    say(p, `§dFlame Clouds §7· ${s.steps} steps left`);
  },
  { buttons: [InputButton.Jump], state: ButtonState.Pressed },
);

function thunderBagua(p, c) {
  const dir = flat(c.dir);
  knock(p, dir, 2.4, 0.3);
  noFall(p, 60);
  sound(c.dim, "item.trident.riptide_3", c.eye, 1, 1.1);
  task((t) => {
    if (!valid(p)) return false;
    fx(p.dimension, "truepiece:spark", add(p.location, UP), { size: 0.6 });
    const ahead = add(p.location, mul(dir, 1.5));
    if (t >= 9 || around(p, ahead, 2).length) {
      smash(p, ahead, c.pow, 4.2, 12);
      return false;
    }
  }, 12);
}

function tatsumaki(p, c) {
  const hit = rayBlock(c.dim, c.eye, c.dir, 22);
  let at = hit ? hit.at : add(c.eye, mul(c.dir, 22));
  at = groundBelow(c.dim, at, 30) ?? at;
  whirl(p, c, { centre: () => at, alive: () => true, size: 1, radius: 6, height: 7, ticks: 100, dmg: 3, pitch: 1 });
}

function ragnaraku(p, c) {
  const dir = flat(c.dir);
  knock(p, dir, 0.45, 1.2);
  noFall(p, 100);
  sound(c.dim, "mob.ravager.roar", c.eye, 0.8, 1.3);
  task((t) => {
    if (!valid(p)) return false;
    if (t > 4 && t % 2 === 0) fx(p.dimension, "truepiece:ember", add(p.location, UP), { size: 0.8 });
    if (t === 12) knock(p, dir, 0.25, -1.6);
    if (t > 8 && (p.isOnGround || t >= 50)) {
      const at = p.location;
      const dim = p.dimension;
      sound(dim, "random.explode", at, 1, 0.8);
      sound(dim, "item.trident.thunder", at, 0.6, 1.4);
      fx(dim, "truepiece:ring", add(at, { x: 0, y: 0.1, z: 0 }), { size: 2.2 }, true);
      fx(dim, "truepiece:blast", at, { size: 1.4 }, true);
      fx(dim, "truepiece:debris", at, { radius: 6, height: 3 });
      fx(dim, "truepiece:smoke", at, { size: 2 });
      for (const e of around(p, at, 6)) {
        hurt(p, e, 14 * c.pow, { push: { dir: flat(sub(e.location, at)), h: 1.4, v: 0.7 } });
      }
      try {
        for (const q of dim.getPlayers({ location: at, maxDistance: 12 })) q.runCommand("camerashake add @s 0.35 0.4 positional");
      } catch {}
      return false;
    }
  }, 60);
}

function kamaitachi(p, c) {
  sound(c.dim, "breeze_wind_charge.burst", c.eye, 1.2, 0.9);
  sound(c.dim, "mob.phantom.swoop", c.eye, 1, 1.3);
  blades(p, c, { count: 7, spread: 12, speed: 1.4, range: 24, dmg: 6, size: 0.8 });
}

function dragonTail(p, c) {
  const at = add(p.location, { x: 0, y: 0.8, z: 0 });
  sound(c.dim, "mob.phantom.swoop", at, 1, 0.7);
  sound(c.dim, "breeze_wind_charge.burst", at, 1, 0.8);
  fx(c.dim, "truepiece:ring", add(p.location, { x: 0, y: 0.15, z: 0 }), { size: 1.5 }, true);
  fx(c.dim, "truepiece:scales", at, { size: 1.1 });
  for (let i = 0; i < 8; i++) {
    const d = rotY({ x: 0, y: 0, z: 1 }, i * 45);
    fx(c.dim, "truepiece:wind", add(at, mul(d, 1.5)), { size: 0.9, dx: -d.z, dy: 0, dz: d.x });
  }
  for (const e of around(p, at, 4.6)) {
    hurt(p, e, 9 * c.pow, { push: { dir: flat(sub(e.location, p.location)), h: 1.8, v: 0.5 } });
  }
}

function mouthOf(p) {
  return add(add(p.getHeadLocation(), { x: 0, y: -1.2, z: 0 }), mul(p.getViewDirection(), 5));
}

function openJaw(d, ticks) {
  const id = d.id;
  jaws.set(id, Math.max(jaws.get(id) ?? 0, system.currentTick + ticks));
  try {
    d.setProperty("truepiece:breath", true);
  } catch {}
  task(() => {
    if (!valid(d)) {
      jaws.delete(id);
      return false;
    }
    if (system.currentTick < (jaws.get(id) ?? 0)) return;
    jaws.delete(id);
    try {
      d.setProperty("truepiece:breath", false);
    } catch {}
    return false;
  }, ticks + 2);
}

function shake(dim, at, power, secs, r) {
  for (const q of dim.getPlayers({ location: at, maxDistance: r })) {
    const k = Math.max(0.15, 1 - len(sub(q.location, at)) / r);
    try {
      q.runCommand(`camerashake add @s ${(power * k).toFixed(2)} ${secs} positional`);
    } catch {}
  }
}

function hybridRise(p) {
  try {
    p.playAnimation("animation.truepiece.player.roar", { blendOutTime: 0.25, controller: "truepiece_form" });
  } catch {}
  const dim = p.dimension;
  const at = add(p.location, UP);
  fx(dim, "truepiece:storm", feet(p), { radius: 1.3, height: 2.8 }, true);
  fx(dim, "truepiece:scales", at, { size: 1.2 }, true);
  sound(dim, "mob.enderdragon.growl", at, 0.8, 1.6);
  sound(dim, "mob.evocation_illager.cast_spell", at, 0.8, 1.2);
  task((t) => {
    if (!valid(p) || formOf(p) !== "hybrid") return false;
    const here = feet(p);
    if (t === 7) {
      fx(p.dimension, "truepiece:bolt", add(here, { x: 0, y: 2.6, z: 0 }), { size: 0.8 }, true);
      fx(p.dimension, "truepiece:ring", here, { size: 1.4 }, true);
      fx(p.dimension, "truepiece:cloud", here, { size: 1.6 }, true);
      sound(p.dimension, "item.trident.thunder", here, 0.7, 1.4);
      sound(p.dimension, "mob.ravager.roar", here, 0.9, 1.3);
      shake(p.dimension, here, 0.3, 0.5, 10);
    }
    if (t >= 14) {
      fx(p.dimension, "truepiece:ring", here, { size: 2 }, true);
      fx(p.dimension, "truepiece:ember", add(here, UP), { size: 1.4 }, true);
      sound(p.dimension, "breeze_wind_charge.burst", here, 0.6, 0.8);
      return false;
    }
  }, 16);
}

function grow(d) {
  try {
    d.setProperty("truepiece:grow", 0.15);
  } catch {}
  task((t) => {
    if (!valid(d)) return false;
    const k = Math.min(1, (t + 1) / 16);
    try {
      d.setProperty("truepiece:grow", Math.min(1, 0.15 + 0.85 * (1 - (1 - k) ** 3)));
    } catch {}
    if (k >= 1) return false;
  }, 20);
}

function dragonRise(d) {
  const dim = d.dimension;
  const l = d.location;
  openJaw(d, 34);
  grow(d);
  fx(dim, "truepiece:storm", l, { radius: 6, height: 11 }, true);
  fx(dim, "truepiece:cloud", l, { size: 5.5 }, true);
  fx(dim, "truepiece:smoke", l, { size: 4.5 }, true);
  fx(dim, "truepiece:ring", add(l, { x: 0, y: 0.2, z: 0 }), { size: 4.5 }, true);
  sound(dim, "mob.enderdragon.growl", l, 3, 0.7);
  sound(dim, "mob.ravager.roar", l, 2, 0.6);
  sound(dim, "ambient.weather.thunder", l, 1.5, 0.9);
  shake(dim, l, 0.6, 1, 32);
  task((t) => {
    if (!valid(d)) return false;
    const at = d.location;
    if (t === 2 || t === 8 || t === 14) {
      for (let i = 0; i < 2; i++) {
        const a = Math.random() * Math.PI * 2;
        const r = 4 + Math.random() * 7;
        fx(d.dimension, "truepiece:bolt", { x: at.x + Math.cos(a) * r, y: at.y + 3.5, z: at.z + Math.sin(a) * r }, { size: 1.6 }, true);
      }
      sound(d.dimension, "item.trident.thunder", at, 1.2, 0.8 + t * 0.02);
    }
    if (t === 10) {
      fx(d.dimension, "truepiece:scales", add(at, { x: 0, y: 3, z: 0 }), { size: 4 }, true);
      fx(d.dimension, "truepiece:ember", add(at, { x: 0, y: 1.6, z: 0 }), { size: 4 }, true);
    }
    if (t >= 18) {
      fx(d.dimension, "truepiece:ring", at, { size: 6 }, true);
      sound(d.dimension, "mob.enderdragon.growl", at, 2.5, 0.9);
      return false;
    }
  }, 20);
}

function fullBreath(p, c) {
  const d = dragonOf(p);
  if (!d) return false;
  openJaw(d, 42);
  sound(c.dim, "mob.enderdragon.growl", c.eye, 2, 0.8);
  sound(c.dim, "mob.blaze.shoot", c.eye, 1.5, 0.5);
  task((t) => {
    const dd = dragonOf(p);
    if (!valid(p) || !dd) return false;
    const dir = p.getViewDirection();
    const mouth = mouthOf(p);
    const hit = rayBlock(dd.dimension, mouth, dir, 48);
    const reach = hit ? hit.dist : 48;
    if (t % 2 === 0) fx(dd.dimension, "truepiece:beam", mouth, { dx: dir.x, dy: dir.y, dz: dir.z, len: reach, size: 2.2 });
    if (t % 4 === 0 && hit) fx(dd.dimension, "truepiece:blast", hit.at, { size: 1.9 });
    if (t % 10 === 0) sound(dd.dimension, "fire.fire", mouth, 1.2, 0.8);
    if (t % 10 === 0) {
      const seen = new Set();
      for (let s = 2; s <= reach; s += 3) {
        for (const e of around(p, add(mouth, mul(dir, s)), 3)) {
          if (seen.has(e.id)) continue;
          seen.add(e.id);
          hurt(p, e, 10 * c.pow, { fire: 5 });
        }
      }
    }
    if (t >= 40) return false;
  }, 42);
}

function rajin(p, c) {
  if (!dragonOf(p)) return false;
  const mouth = mouthOf(p);
  sound(c.dim, "item.trident.thunder", mouth, 1.2, 1.1);
  sound(c.dim, "breeze_wind_charge.burst", mouth, 1.5, 0.7);
  fx(c.dim, "truepiece:bolt", add(mouth, { x: 0, y: 2.6, z: 0 }), { size: 1 });
  blades(p, c, { from: mouth, count: 5, spread: 14, speed: 1.8, range: 40, dmg: 14, size: 2.2, bolt: true, kb: 1.2 });
}

function twister(p, c) {
  if (!dragonOf(p)) return false;
  sound(c.dim, "mob.enderdragon.growl", c.eye, 1.5, 0.9);
  whirl(p, c, {
    centre: () => add(dragonOf(p).location, { x: 0, y: -7, z: 0 }),
    alive: () => !!dragonOf(p),
    follow: true,
    size: 2.4,
    radius: 11,
    height: 15,
    ticks: 120,
    dmg: 5,
    pitch: 0.6,
  });
}

function wear(p, pieces) {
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
  const stash = {};
  for (const [slot, id] of pieces) {
    const cur = eq.getEquipment(slot);
    if (cur && !cur.hasTag(FORM_TAG)) {
      const at = inv.firstEmptySlot();
      inv.setItem(at, cur);
      stash[slot] = { at, id: cur.typeId };
    }
    eq.setEquipment(slot, id ? formStack(id) : undefined);
  }
  pjsonSet(p, "stash", stash);
  return true;
}

function shed(p, slots) {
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
    say(p, "§7Armour won't fit over dragon scales.");
  }
}

function unwear(p, restore) {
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

function hybridBuffs(p) {
  try {
    p.addEffect("strength", 60, { amplifier: 0, showParticles: false });
    p.addEffect("speed", 60, { amplifier: 0, showParticles: false });
    p.addEffect("jump_boost", 60, { amplifier: 1, showParticles: false });
    p.addEffect("fire_resistance", 60, { amplifier: 0, showParticles: false });
  } catch {}
}

const hybridForm = {
  exitCooldown: 3,
  enter(p) {
    if (!wear(p, [[EquipmentSlot.Head, "truepiece:seiryu_horns"], [EquipmentSlot.Chest, "truepiece:seiryu_scales"],
      [EquipmentSlot.Legs, null], [EquipmentSlot.Feet, null]])) return false;
    hybridBuffs(p);
    hybridRise(p);
    say(p, "§3Hybrid Form");
    return true;
  },
  tick(p, now) {
    if (now % 40 < 10) {
      hybridBuffs(p);
      shed(p, [EquipmentSlot.Legs, EquipmentSlot.Feet]);
    }
  },
  exit(p, why) {
    unwear(p, why !== "death");
    for (const e of ["strength", "speed", "jump_boost", "fire_resistance"]) {
      try {
        p.removeEffect(e);
      } catch {}
    }
    if (why !== "death") fx(p.dimension, "truepiece:scales", add(p.location, UP), { size: 1 }, true);
  },
};

const dragonForm = {
  exitCooldown: 20,
  enter(p) {
    if (p.getComponent("minecraft:riding")?.entityRidingOn) {
      say(p, "§cDismount first.");
      return false;
    }
    const dim = p.dimension;
    const l = p.location;
    let d;
    try {
      d = dim.spawnEntity("truepiece:seiryu", { x: l.x, y: l.y + 0.2, z: l.z }, { initialRotation: p.getRotation().y });
    } catch {
      return false;
    }
    try {
      d.setDynamicProperty("tp:owner", p.id);
      d.getComponent("minecraft:flying_speed").value = 0.07 * setting("dragon_speed") * (1 + (levelOf(p) - 60) * 0.004);
    } catch {}
    let ok = false;
    try {
      ok = d.getComponent("minecraft:rideable").addRider(p);
    } catch {}
    if (!ok) {
      d.remove();
      say(p, "§cThere's no room for the dragon here.");
      return false;
    }
    dragons.set(p.id, d);
    dragonStart.set(p.id, system.currentTick);
    try {
      p.addEffect("fire_resistance", 999999, { amplifier: 0, showParticles: false });
    } catch {}
    dragonRise(d);
    say(p, "§9Dragon Form! §7Look to steer · jump to climb · sneak to land");
    return true;
  },
  tick(p, now) {
    const d = dragonOf(p);
    const on = p.getComponent("minecraft:riding")?.entityRidingOn;
    if (!d || !on || on.id !== d.id) {
      endForm(p, "dismount");
      return;
    }
    const limit = setting("dragon_time");
    const age = (now - (dragonStart.get(p.id) ?? now)) / 20;
    if (limit > 0 && age >= limit) {
      endForm(p, "time");
      return;
    }
    if (limit > 0 && now % 20 < 10) say(p, `§9Dragon Form §7· ${Math.ceil(limit - age)}s`);
    if (Math.random() < 0.35) fx(d.dimension, "truepiece:cloud", add(d.location, { x: 0, y: -0.5, z: 0 }), { size: 2.2 });
  },
  exit(p, why) {
    const d = dragons.get(p.id);
    dragons.delete(p.id);
    dragonStart.delete(p.id);
    if (valid(d)) {
      fx(d.dimension, "truepiece:scales", add(d.location, { x: 0, y: 2.4, z: 0 }), { size: 3.5 }, true);
      fx(d.dimension, "truepiece:smoke", d.location, { size: 3.5 }, true);
      try {
        d.remove();
      } catch {}
    }
    if (why === "death" || !valid(p)) return;
    try {
      p.removeEffect("fire_resistance");
    } catch {}
    noFall(p, 40);
    safeLanding(p);
    if (why === "time") say(p, "§9Your dragon form fades.");
  },
};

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
        p.applyDamage(amount * 0.6, src.damagingEntity ? { cause: src.cause, damagingEntity: src.damagingEntity } : { cause: src.cause });
      } catch {}
    });
  },
  {
    entityFilter: { type: "truepiece:seiryu" },
    allowedDamageCauses: [
      EntityDamageCause.entityAttack,
      EntityDamageCause.projectile,
      EntityDamageCause.entityExplosion,
      EntityDamageCause.blockExplosion,
      EntityDamageCause.magic,
      EntityDamageCause.sonicBoom,
      EntityDamageCause.maceSmash,
      EntityDamageCause.ramAttack,
    ],
  },
);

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
    for (const d of dim.getEntities({ type: "truepiece:seiryu" })) {
      const owner = d.getDynamicProperty("tp:owner");
      const mine = typeof owner === "string" && dragons.get(owner)?.id === d.id;
      if (mine && now - (dragonStart.get(owner) ?? now) < 40) continue;
      const riders = d.getComponent("minecraft:rideable")?.getRiders() ?? [];
      if (!mine || !riders.length) d.remove();
    }
  }
}, 40);

registerFruit({
  id: "seiryu",
  item: "truepiece:fruit_seiryu",
  title: "§bUo Uo no Mi, Model: Seiryu",
  kind: "Mythical Zoan",
  lore: "The Fish-Fish Fruit, Model: Azure Dragon. Breathe fire, call down thunder and the wind, and become a dragon of the skies.",
  forms: { hybrid: hybridForm, dragon: dragonForm },
  moves: {
    seiryu_bolo: { name: "§6Bolo Breath", lv: 1, cd: 6, run: boloBreath, info: "A torrent of dragon fire in front of you. Sets foes ablaze." },
    seiryu_kaifu: { name: "§bKaifu", lv: 1, cd: 5, run: kaifu, info: "Three crescent blades of wind that cut through every foe in their path." },
    seiryu_clouds: { name: "§dFlame Clouds", lv: 10, cd: 14, run: flameClouds, info: "For 8 seconds, jump in mid-air to step on burning clouds (6 steps)." },
    seiryu_thunder: { name: "§eThunder Bagua", lv: 20, cd: 9, run: thunderBagua, info: "Dash forward and smash the ground with a thunderclap." },
    seiryu_hybrid: { name: "§3Hybrid Form", lv: 40, cd: 1, toggle: "hybrid", info: "Horns, scales and a dragon's tail. Stronger, faster, and three new skills." },
    seiryu_tatsumaki: { name: "§fTatsumaki", lv: 30, cd: 16, run: tatsumaki, info: "Raise a tornado where you look. It pulls foes in, lifts them, then flings them away." },
    seiryu_dragon: { name: "§9Dragon Form", lv: 60, cd: 1, toggle: "dragon", info: "Become the Azure Dragon and fly. Damage to the dragon reaches you weakened." },
    hybrid_ragnaraku: { name: "§6Ragnaraku", lv: 40, cd: 8, form: "hybrid", slotOf: "seiryu_bolo", run: ragnaraku, info: "Leap high and crash down in a shockwave." },
    hybrid_kamaitachi: { name: "§aKamaitachi", lv: 45, cd: 7, form: "hybrid", slotOf: "seiryu_kaifu", run: kamaitachi, info: "A wide fan of seven wind scythes." },
    hybrid_tail: { name: "§3Dragon Tail", lv: 50, cd: 6, form: "hybrid", slotOf: "seiryu_clouds", run: dragonTail, info: "Sweep your tail around you and knock everything away." },
    dragon_bolo: { name: "§cBolo Breath: Full Power", lv: 60, cd: 10, form: "dragon", slotOf: "seiryu_bolo", run: fullBreath, info: "A burning beam of dragon fire up to 48 blocks long." },
    dragon_rajin: { name: "§eKamaitachi Rajin", lv: 70, cd: 9, form: "dragon", slotOf: "seiryu_kaifu", run: rajin, info: "Five giant wind scythes charged with thunder." },
    dragon_twister: { name: "§bDragon Twister", lv: 80, cd: 18, form: "dragon", slotOf: "seiryu_clouds", run: twister, info: "Spin into a storm that swallows everything around you." },
  },
});
