import { world, system, EntityDamageCause, EquipmentSlot, InputButton, ButtonState } from "@minecraft/server";
import {
  add,
  around,
  flat,
  fx,
  groundBelow,
  hurt,
  isPlayer,
  knock,
  len,
  mul,
  noFall,
  norm,
  rayBlock,
  rotY,
  safeLanding,
  say,
  setting,
  sound,
  sub,
  task,
  valid,
  TAP,
} from "./core.js";
import { drained, endForm, formOf, levelOf, registerFruit } from "./fruits.js";
import { groundAt, vfx } from "./vfx.js";
import { aimFrom, closeWide, openWide, setView, viewOf, wideNow } from "./wide.js";
import {
  UP,
  aims,
  cone,
  feet,
  forgetGiant,
  giant,
  hush,
  keepGiant,
  keepStance,
  killFx,
  look,
  offChest,
  pose,
  ridingOn,
  seenBy,
  shake,
  shed,
  spawnFx,
  unwear,
  wear,
  yawOf,
} from "./kit.js";

const clouds = new Map();
const DRAGON_HEAD = "truepiece:seiryu_dragon_head";
const DRAGON_ROAR = "truepiece:seiryu_dragon_roar";
const DRAGON_BODY = "truepiece:seiryu_dragon_body";
const DRAGON_STOP = offChest(DRAGON_BODY);
const DRAGON = [[EquipmentSlot.Head, DRAGON_ROAR], [EquipmentSlot.Chest, DRAGON_BODY], [EquipmentSlot.Legs, null], [EquipmentSlot.Feet, null]];
const DRAGON_BUFFS = [["resistance", 1], ["fire_resistance", 0], ["slow_falling", 0]];
const DRAGON_RISE = 30;
const HYBRID_BODY = "truepiece:seiryu_scales";
const HYBRID_STOP = offChest(HYBRID_BODY);
const HYBRID_RISE = 22;
const FLIGHT = { cruise: 0.75, hover: 6, low: 4.6, climb: 0.6, sink: 0.55, ease: 0.2, lift: 0.3, level: 0.25, look: 16 };
const NECK = 1.406;
const SNOUT = 5.1;
const JAW_DROP = 0.75;
const dragons = new Map();
const hybrids = new Map();
const jaws = new Map();
export const beasts = new Map();

function formNow(p) {
  try {
    const b = beasts.get(p.typeId);
    return b ? b.form(p) : formOf(p);
  } catch {
    return undefined;
  }
}

function leap(e, dir, h, v) {
  if (isPlayer(e)) return knock(e, dir, h, v);
  try {
    e.clearVelocity();
    e.applyImpulse({ x: dir.x * h, y: v, z: dir.z * h });
  } catch {}
}

function aimOut(p, from) {
  const a = aims.get(p.id);
  if (a?.at) return norm(sub(a.at, from));
  return a ? a.dir : aimFrom(p, from);
}

function blades(p, c, o) {
  const aim = o.dir ?? c.dir;
  const origin = o.from ?? add(c.eye, mul(aim, 1.2));
  vfx(p.dimension, "punch", origin, { theme: o.bolt ? "storm" : "azure", dir: aim, size: o.size * 0.8 });
  for (let i = 0; i < o.count; i++) {
    const dir = norm(rotY(aim, (i - (o.count - 1) / 2) * o.spread));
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
      vfx(dim, "hit", add(v.location, UP), { theme: o.bolt ? "storm" : "azure", size: Math.max(0.7, o.size * 0.6) });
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
      if (wall) vfx(dim, "impact", pos, { theme: o.bolt ? "storm" : "azure", size: o.size * 0.6 });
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
  vfx(dim, "strike", add(at, UP), { theme: "storm", size: r / 4.2 });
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
  const ground = groundAt(dim, add(o.centre(), UP), 8);
  task((t) => {
    const base = o.alive() && !(o.follow && p.dimension.id !== dim.id) ? o.centre() : undefined;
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
    if (t % 24 === 0) vfx(dim, "storm", add(base, UP), { theme: "azure", size: o.size * 1.4, ground: o.follow ? undefined : ground });
    if (t % 6 === 0) fx(dim, "truepiece:debris", base, { radius: o.radius * 0.5, height: o.height * 0.6 });
    if (t % 14 === 0) sound(dim, "mob.breeze.whirl", base, 1, o.pitch);
    const core = { x: base.x, y: base.y + o.height * 0.35, z: base.z };
    for (const e of around(p, core, o.radius, dim)) {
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
      vfx(dim, "impact", core, { theme: "azure", size: o.size * 1.2 });
      sound(dim, "breeze_wind_charge.burst", base, 1.4, 0.6);
      killFx(tor);
      return false;
    }
  }, o.ticks + 2);
}

export function boloBreath(p, c) {
  pose(p, "bolo");
  sound(c.dim, "mob.blaze.shoot", c.eye, 1, 0.6);
  sound(c.dim, "mob.enderdragon.growl", c.eye, 0.5, 1.5);
  task((t) => {
    if (!valid(p) || drained(p)) return false;
    const eye = p.getHeadLocation();
    const dir = look(p);
    const mouth = add(eye, mul(dir, 0.7));
    if (t % 2 === 0) fx(p.dimension, "truepiece:breath", mouth, { size: 1, dx: dir.x, dy: dir.y, dz: dir.z });
    if (t % 4 === 0) vfx(p.dimension, "blaze", mouth, { theme: "flame", dir, len: 6, size: 0.9 });
    if (t % 10 === 0) {
      sound(p.dimension, "fire.fire", mouth, 0.8, 1.1);
      const reach = Math.min(8, rayBlock(p.dimension, eye, dir, 8)?.dist ?? 8);
      for (const e of cone(p, eye, dir, reach, 0.8)) {
        hurt(p, e, 5 * c.pow, { fire: 4, push: { dir: flat(dir), h: 0.35, v: 0.12 } });
        vfx(p.dimension, "hit", add(e.location, UP), { theme: "flame", size: 0.7 });
      }
    }
    return t < 24;
  }, 26);
}

export function kaifu(p, c) {
  pose(p, "kaifu");
  sound(c.dim, "breeze_wind_charge.burst", c.eye, 1, 1.2);
  sound(c.dim, "mob.breeze.shoot", c.eye, 1, 0.9);
  blades(p, c, { count: 3, spread: 12, speed: 1.3, range: 26, dmg: 7, size: 1 });
}

function cloudPuff(p, size) {
  fx(p.dimension, "truepiece:cloud", feet(p), { size }, true);
  fx(p.dimension, "truepiece:ember", feet(p), { size: size * 0.8 });
  vfx(p.dimension, "blaze", feet(p), { theme: "flame", dir: { x: 0, y: -1, z: 0 }, len: 0.6, size: size * 0.5 });
}

export function flameClouds(p, c) {
  pose(p, "clouds");
  if (!isPlayer(p)) return cloudSteps(p, c);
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

function cloudSteps(p, c) {
  leap(p, { x: 0, z: 0 }, 0, 0.75);
  cloudPuff(p, 1.3);
  sound(c.dim, "fire.fire", c.eye, 1, 0.8);
  sound(c.dim, "breeze_wind_charge.burst", c.eye, 0.8, 1.4);
  task((t) => {
    if (!valid(p)) return false;
    if (t % 4 === 0 && !p.isOnGround) fx(p.dimension, "truepiece:cloud", feet(p), { size: 0.7 });
    if (t === 10 || t === 20 || t === 30) {
      const to = aims.get(p.id)?.at;
      leap(p, flat(to ? sub(to, p.location) : look(p)), 0.7, 0.55);
      cloudPuff(p, 1.1);
      sound(p.dimension, "breeze_wind_charge.burst", p.location, 0.6, 1.6);
    }
    return t < 40;
  }, 42);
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

export function thunderBagua(p, c) {
  pose(p, "bagua");
  const dir = flat(c.dir);
  leap(p, dir, 2.4, 0.3);
  noFall(p, 60);
  sound(c.dim, "item.trident.riptide_3", c.eye, 1, 1.1);
  task((t) => {
    if (!valid(p)) return false;
    fx(p.dimension, "truepiece:spark", add(p.location, UP), { size: 0.6 });
    const ahead = add(p.location, mul(dir, 1.5));
    if (t >= 9 || around(p, ahead, 2).length) {
      smash(p, ahead, c.pow, 4.2, 12);
      if (!isPlayer(p)) {
        try {
          p.clearVelocity();
        } catch {}
      }
      return false;
    }
  }, 12);
}

export function tatsumaki(p, c) {
  pose(p, "tatsumaki");
  const hit = rayBlock(c.dim, c.eye, c.dir, 22);
  let at = aims.get(p.id)?.at ?? (hit ? hit.at : add(c.eye, mul(c.dir, 22)));
  at = groundBelow(c.dim, at, 30) ?? at;
  whirl(p, c, { centre: () => at, alive: () => true, size: 1, radius: 6, height: 7, ticks: 100, dmg: 3, pitch: 1 });
}

export function ragnaraku(p, c) {
  pose(p, "ragna_rise");
  const dir = flat(c.dir);
  leap(p, dir, 0.45, 1.2);
  noFall(p, 100);
  sound(c.dim, "mob.ravager.roar", c.eye, 0.8, 1.3);
  task((t) => {
    if (!valid(p)) return false;
    if (t > 4 && t % 2 === 0) fx(p.dimension, "truepiece:ember", add(p.location, UP), { size: 0.8 });
    if (t === 12) leap(p, dir, 0.25, -1.6);
    if (t > 8 && (p.isOnGround || t >= 50)) {
      pose(p, "ragna_slam");
      const at = p.location;
      const dim = p.dimension;
      sound(dim, "random.explode", at, 1, 0.8);
      sound(dim, "item.trident.thunder", at, 0.6, 1.4);
      fx(dim, "truepiece:ring", add(at, { x: 0, y: 0.1, z: 0 }), { size: 2.2 }, true);
      fx(dim, "truepiece:blast", at, { size: 1.4 }, true);
      fx(dim, "truepiece:debris", at, { radius: 6, height: 3 });
      fx(dim, "truepiece:smoke", at, { size: 2 });
      vfx(dim, "cataclysm", add(at, UP), { theme: "storm", size: 1 });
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

export function kamaitachi(p, c) {
  pose(p, "kamaitachi");
  sound(c.dim, "breeze_wind_charge.burst", c.eye, 1.2, 0.9);
  sound(c.dim, "mob.phantom.swoop", c.eye, 1, 1.3);
  blades(p, c, { count: 7, spread: 12, speed: 1.4, range: 24, dmg: 6, size: 0.8 });
}

export function dragonTail(p, c) {
  pose(p, "tail_spin");
  const at = add(p.location, { x: 0, y: 0.8, z: 0 });
  sound(c.dim, "mob.phantom.swoop", at, 1, 0.7);
  sound(c.dim, "breeze_wind_charge.burst", at, 1, 0.8);
  fx(c.dim, "truepiece:ring", add(p.location, { x: 0, y: 0.15, z: 0 }), { size: 1.5 }, true);
  fx(c.dim, "truepiece:scales", at, { size: 1.1 });
  vfx(c.dim, "sweep", at, { theme: "azure", size: 1.2 });
  for (let i = 0; i < 8; i++) {
    const d = rotY({ x: 0, y: 0, z: 1 }, i * 45);
    fx(c.dim, "truepiece:wind", add(at, mul(d, 1.5)), { size: 0.9, dx: -d.z, dy: 0, dz: d.x });
  }
  for (const e of around(p, at, 4.6)) {
    hurt(p, e, 9 * c.pow, { push: { dir: flat(sub(e.location, p.location)), h: 1.8, v: 0.5 } });
  }
}

export function mouthOf(p) {
  const v = look(p);
  const h = Math.hypot(v.x, v.z);
  const fx = h > 1e-6 ? v.x / h : 0;
  const fz = h > 1e-6 ? v.z / h : 0;
  const pitch = Math.max(-70, Math.min(70, (Math.atan2(-v.y, h) * 180) / Math.PI));
  const sp = (pitch * 0.55 * Math.PI) / 180;
  const f = { x: fx * Math.cos(sp), y: -Math.sin(sp), z: fz * Math.cos(sp) };
  const u = { x: fx * Math.sin(sp), y: Math.cos(sp), z: fz * Math.sin(sp) };
  return add(add(p.location, { x: 0, y: NECK, z: 0 }), add(mul(f, SNOUT), mul(u, -JAW_DROP)));
}

export function hybridRise(p) {
  pose(p, "roar");
  const grow = isPlayer(p);
  const dim = p.dimension;
  const at = add(p.location, UP);
  fx(dim, "truepiece:storm", feet(p), { radius: 1.3, height: 2.8 }, true);
  fx(dim, "truepiece:scales", at, { size: 1.2 }, true);
  sound(dim, "mob.enderdragon.growl", at, 0.8, 1.6);
  sound(dim, "mob.evocation_illager.cast_spell", at, 0.8, 1.2);
  task((t) => {
    if (!valid(p) || formNow(p) !== "hybrid") return false;
    if (grow && t === 2) {
      giant(p, "hybrid_rise", HYBRID_STOP);
      seenBy(p);
    }
    if (t === HYBRID_RISE + 2) {
      if (grow) {
        giant(p, "hybrid", HYBRID_STOP);
        seenBy(p);
      }
      return false;
    }
    const here = feet(p);
    if (t === 7) {
      vfx(p.dimension, "transform", add(here, UP), { theme: "azure", size: 1 });
      fx(p.dimension, "truepiece:bolt", add(here, { x: 0, y: 2.6, z: 0 }), { size: 0.8 }, true);
      fx(p.dimension, "truepiece:ring", here, { size: 1.4 }, true);
      fx(p.dimension, "truepiece:cloud", here, { size: 1.6 }, true);
      sound(p.dimension, "item.trident.thunder", here, 0.7, 1.4);
      sound(p.dimension, "mob.ravager.roar", here, 0.9, 1.3);
      shake(p.dimension, here, 0.3, 0.5, 10);
    }
    if (t === 14) {
      fx(p.dimension, "truepiece:ring", here, { size: 2.4 }, true);
      fx(p.dimension, "truepiece:ember", add(here, UP), { size: 1.4 }, true);
      sound(p.dimension, "breeze_wind_charge.burst", here, 0.6, 0.8);
    }
  }, HYBRID_RISE + 4);
}

const dragonNow = (p) => valid(p) && formNow(p) === "dragon";

function jaw(p, open) {
  const b = beasts.get(p.typeId);
  if (b) b.jaw(p, open);
  else wear(p, [[EquipmentSlot.Head, open ? DRAGON_ROAR : DRAGON_HEAD]]);
}

export function roar(p, ticks, worn = false) {
  if (!worn && !dragonNow(p)) return;
  const now = system.currentTick;
  const was = jaws.get(p.id) ?? 0;
  jaws.set(p.id, Math.max(was, now + ticks));
  if (was <= now && !worn) jaw(p, true);
  task(() => {
    const until = jaws.get(p.id);
    if (until === undefined || !dragonNow(p)) return false;
    if (system.currentTick < until) return;
    jaws.delete(p.id);
    jaw(p, false);
    return false;
  }, ticks + 80);
}

function dragonBuffs(p) {
  for (const [id, amp] of DRAGON_BUFFS) {
    try {
      p.addEffect(id, 60, { amplifier: amp, showParticles: false });
    } catch {}
  }
}

function dragonRise(p) {
  giant(p, "dragon_rise", "0");
  seenBy(p);
  roar(p, 34, true);
  pose(p, "dragon_roar");
  riseFx(p, () => {
    giant(p, "dragon", DRAGON_STOP);
    seenBy(p);
  });
}

export function riseFx(p, done) {
  const dim = p.dimension;
  const l = p.location;
  fx(dim, "truepiece:storm", l, { radius: 6, height: 11 }, true);
  fx(dim, "truepiece:cloud", l, { size: 5.5 }, true);
  fx(dim, "truepiece:smoke", l, { size: 4.5 }, true);
  fx(dim, "truepiece:ring", add(l, { x: 0, y: 0.2, z: 0 }), { size: 4.5 }, true);
  vfx(dim, "transform", add(l, UP), { theme: "storm", size: 2.2 });
  sound(dim, "mob.enderdragon.growl", l, 3, 0.7);
  sound(dim, "mob.ravager.roar", l, 2, 0.6);
  sound(dim, "ambient.weather.thunder", l, 1.5, 0.9);
  shake(dim, l, 0.6, 1, 32);
  task((t) => {
    if (!dragonNow(p)) return false;
    const at = p.location;
    if (t === 2 || t === 8 || t === 14) {
      for (let i = 0; i < 2; i++) {
        const a = Math.random() * Math.PI * 2;
        const r = 4 + Math.random() * 7;
        fx(p.dimension, "truepiece:bolt", { x: at.x + Math.cos(a) * r, y: at.y + 3.5, z: at.z + Math.sin(a) * r }, { size: 1.6 }, true);
        if (i === 0) vfx(p.dimension, "strike", { x: at.x + Math.cos(a) * r, y: at.y + 1, z: at.z + Math.sin(a) * r }, { theme: "storm", size: 1.2 });
      }
      sound(p.dimension, "item.trident.thunder", at, 1.2, 0.8 + t * 0.02);
    }
    if (t === 10) {
      fx(p.dimension, "truepiece:scales", add(at, { x: 0, y: 1.5, z: 0 }), { size: 4 }, true);
      fx(p.dimension, "truepiece:ember", at, { size: 4 }, true);
    }
    if (t === 18) {
      fx(p.dimension, "truepiece:ring", at, { size: 6 }, true);
      sound(p.dimension, "mob.enderdragon.growl", at, 2.5, 0.9);
    }
    if (t >= DRAGON_RISE) {
      done?.();
      return false;
    }
  }, DRAGON_RISE + 2);
}

function inputOf(p) {
  let fwd = 0;
  let left = 0;
  let jump = false;
  try {
    const m = p.inputInfo.getMovementVector();
    fwd = m.y;
    left = m.x;
    jump = p.inputInfo.getButtonState(InputButton.Jump) === ButtonState.Pressed;
  } catch {}
  return { fwd, left, jump: jump || !!p.isJumping, sneak: !!p.isSneaking };
}

function clearance(p) {
  try {
    const hit = p.dimension.getBlockFromRay(add(p.location, { x: 0, y: 0.1, z: 0 }), { x: 0, y: -1, z: 0 },
      { maxDistance: FLIGHT.look, includeLiquidBlocks: true, includePassableBlocks: false });
    if (hit) return p.location.y - (hit.block.location.y + hit.faceLocation.y);
  } catch {}
  return Infinity;
}

function flightSpeed(p) {
  return FLIGHT.cruise * setting("dragon_speed") * (1 + (levelOf(p) - 60) * 0.004);
}

function fly(p, st) {
  const v = p.getViewDirection();
  const h = Math.hypot(v.x, v.z) || 1;
  const f = { x: v.x / h, z: v.z / h };
  const r = { x: -f.z, z: f.x };
  const io = inputOf(p);
  st.low = io.sneak ? st.low + 1 : 0;
  io.sneak = st.low > TAP;
  const speed = st.speed;
  let fw = io.fwd;
  let side = -io.left * 0.7;
  const k = Math.hypot(fw, side);
  if (k > 1) {
    fw /= k;
    side /= k;
  }
  const want = { x: (f.x * fw + r.x * side) * speed, y: 0, z: (f.z * fw + r.z * side) * speed };
  const y = p.location.y;
  if (io.jump) {
    want.y = FLIGHT.climb;
    st.alt = undefined;
  } else if (io.sneak) {
    want.y = -FLIGHT.sink;
    st.alt = undefined;
  } else if (fw > 0.1 && Math.abs(v.y) > FLIGHT.level) {
    want.y = v.y * speed * fw;
    st.alt = undefined;
  } else {
    if (st.alt === undefined) st.alt = y + (st.v.y * (1 - FLIGHT.lift)) / FLIGHT.lift;
    want.y = Math.max(-0.25, Math.min(0.25, (st.alt - y) * 0.05));
  }
  const gap = clearance(p);
  const floor = io.sneak ? FLIGHT.low : FLIGHT.hover;
  if (gap < floor) {
    want.y = Math.max(want.y, Math.min(0.5, (floor - gap) * 0.12));
    if (st.alt !== undefined) st.alt = Math.max(st.alt, y + floor - gap);
  }
  if ((want.y > 0 || st.v.y > 0) && rayBlock(p.dimension, add(p.location, { x: 0, y: 1.8, z: 0 }), UP, 1.2)) {
    want.y = Math.min(want.y, 0);
    st.v.y = Math.min(st.v.y, 0);
    if (st.alt !== undefined) st.alt = Math.min(st.alt, y);
  }
  const e = FLIGHT.ease;
  const l = FLIGHT.lift;
  st.v = { x: st.v.x + (want.x - st.v.x) * e, y: st.v.y + (want.y - st.v.y) * l, z: st.v.z + (want.z - st.v.z) * e };
  try {
    const now = p.getVelocity();
    if (Math.hypot(now.x, now.z) > speed * 2.5 + 0.5) return;
  } catch {}
  try {
    p.applyKnockback({ x: st.v.x, z: st.v.z }, st.v.y + 0.01);
  } catch {}
}

function startFlight(p) {
  const st = { v: { x: 0, y: 0, z: 0 }, alt: undefined, low: 0, speed: flightSpeed(p) };
  task((t) => {
    if (!dragonNow(p)) return false;
    if (t % 40 === 0) st.speed = flightSpeed(p);
    fly(p, st);
  }, Infinity);
}

export function fullBreath(p, c) {
  if (!dragonNow(p)) return false;
  roar(p, 44);
  pose(p, "dragon_breath");
  sound(c.dim, "mob.enderdragon.growl", c.eye, 2, 0.8);
  sound(c.dim, "mob.blaze.shoot", c.eye, 1.5, 0.5);
  task((t) => {
    if (!dragonNow(p)) return false;
    const dim = p.dimension;
    const mouth = mouthOf(p);
    const dir = aimOut(p, mouth);
    const hit = rayBlock(dim, mouth, dir, 48);
    const reach = hit ? hit.dist : 48;
    if (t % 2 === 0) fx(dim, "truepiece:beam", mouth, { dx: dir.x, dy: dir.y, dz: dir.z, len: reach, size: 2.2 });
    if (t % 4 === 0 && hit) fx(dim, "truepiece:blast", hit.at, { size: 1.9 });
    if (t % 4 === 0) vfx(dim, "blaze", mouth, { theme: "flame", dir, len: Math.min(reach, 14), size: 1.6 });
    if (t % 8 === 0) vfx(dim, "beam", mouth, { theme: "flame", dir, len: reach, size: 1.6 });
    if (t % 8 === 4 && hit) vfx(dim, "impact", hit.at, { theme: "flame", size: 1.6 });
    if (t % 10 === 0) sound(dim, "fire.fire", mouth, 1.2, 0.8);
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

export function rajin(p, c) {
  if (!dragonNow(p)) return false;
  roar(p, 12);
  pose(p, "dragon_rake");
  const mouth = mouthOf(p);
  sound(c.dim, "item.trident.thunder", mouth, 1.2, 1.1);
  sound(c.dim, "breeze_wind_charge.burst", mouth, 1.5, 0.7);
  fx(c.dim, "truepiece:bolt", add(mouth, { x: 0, y: 2.6, z: 0 }), { size: 1 });
  blades(p, c, { from: mouth, dir: aimOut(p, mouth), count: 5, spread: 14, speed: 1.8, range: 40, dmg: 14, size: 2.2, bolt: true, kb: 1.2 });
}

export function twister(p, c) {
  if (!dragonNow(p)) return false;
  roar(p, 20);
  pose(p, "dragon_whirl");
  sound(c.dim, "mob.enderdragon.growl", c.eye, 1.5, 0.9);
  whirl(p, c, {
    centre: () => add(p.location, { x: 0, y: -6, z: 0 }),
    alive: () => dragonNow(p),
    follow: true,
    size: 2.4,
    radius: 11,
    height: 15,
    ticks: 120,
    dmg: 5,
    pitch: 0.6,
  });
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
  label: "Hybrid",
  power: 1.2,
  exitCooldown: 3,
  enter(p) {
    if (!wear(p, [[EquipmentSlot.Head, "truepiece:seiryu_horns"], [EquipmentSlot.Chest, HYBRID_BODY],
      [EquipmentSlot.Legs, null], [EquipmentSlot.Feet, null]])) return false;
    hybrids.set(p.id, system.currentTick);
    hybridBuffs(p);
    hybridRise(p);
    say(p, "§3Hybrid Form");
    return true;
  },
  tick(p, now) {
    if (now % 40 < 10) {
      hybridBuffs(p);
      shed(p, [EquipmentSlot.Legs, EquipmentSlot.Feet], "§7Armour won't fit over dragon scales.");
    }
    if (now - (hybrids.get(p.id) ?? now) <= HYBRID_RISE + 2) return;
    keepGiant(p, "hybrid", HYBRID_STOP);
    keepStance(p, "hybrid_stance", HYBRID_STOP, "hybrid");
  },
  exit(p, why) {
    hybrids.delete(p.id);
    hush(p, 0);
    forgetGiant(p);
    if (!valid(p)) return;
    unwear(p, why !== "death");
    giant(p, "clear", HYBRID_STOP);
    for (const e of ["strength", "speed", "jump_boost", "fire_resistance"]) {
      try {
        p.removeEffect(e);
      } catch {}
    }
    if (why !== "death") fx(p.dimension, "truepiece:scales", add(p.location, UP), { size: 1 }, true);
  },
};

const dragonForm = {
  label: "Dragon",
  power: 1.35,
  exitCooldown: 20,
  limit: "dragon_time",
  enter(p) {
    if (ridingOn(p)) {
      say(p, "§cDismount first.");
      return false;
    }
    if (!wear(p, DRAGON)) return false;
    dragons.set(p.id, system.currentTick);
    dragonBuffs(p);
    dragonRise(p);
    openWide(p);
    startFlight(p);
    say(p, "§9Dragon Form! §7Move to fly where you look · jump to climb · hold sneak to sink");
    return true;
  },
  tick(p, now) {
    const limit = setting("dragon_time");
    const age = (now - (dragons.get(p.id) ?? now)) / 20;
    if (limit > 0 && age >= limit) {
      endForm(p, "time");
      return;
    }
    if (ridingOn(p)) {
      endForm(p, "ride");
      return;
    }
    if (limit > 0 && now % 20 < 10) say(p, `§9Dragon Form §7· ${Math.ceil(limit - age)}s`);
    if (now % 40 < 10) {
      dragonBuffs(p);
      shed(p, [EquipmentSlot.Legs, EquipmentSlot.Feet], "§7Armour won't fit the dragon.");
    }
    if (age * 20 >= DRAGON_RISE) {
      keepGiant(p, "dragon", DRAGON_STOP);
      keepStance(p, "dragon_stance", DRAGON_STOP, "dragon");
    }
    if (Math.random() < 0.35) fx(p.dimension, "truepiece:cloud", add(p.location, { x: 0, y: -1.5, z: 0 }), { size: 2.2 });
  },
  exit(p, why) {
    dragons.delete(p.id);
    jaws.delete(p.id);
    forgetGiant(p);
    closeWide(p);
    if (!valid(p)) return;
    unwear(p, why !== "death");
    giant(p, "clear", DRAGON_STOP);
    pose(p, "clear");
    for (const [id, amp] of DRAGON_BUFFS) {
      try {
        if (p.getEffect(id)?.amplifier === amp) p.removeEffect(id);
      } catch {}
    }
    if (why === "death") return;
    fx(p.dimension, "truepiece:scales", add(p.location, { x: 0, y: 1.2, z: 0 }), { size: 3.5 }, true);
    fx(p.dimension, "truepiece:smoke", p.location, { size: 3.5 }, true);
    noFall(p, 60);
    safeLanding(p);
    if (why === "time") say(p, "§9Your dragon form fades.");
  },
};

export function chooseView(p, kind) {
  if (viewOf(p) === kind) return;
  setView(p, kind);
  if (!dragonNow(p)) return;
  if (wideNow(p)) closeWide(p);
  openWide(p);
}

world.beforeEvents.entityHurt.subscribe(
  (ev) => {
    if (formOf(ev.hurtEntity) === "dragon") ev.cancel = true;
  },
  { allowedDamageCauses: [EntityDamageCause.fall], entityFilter: { type: "minecraft:player" } },
);

registerFruit({
  id: "seiryu",
  item: "truepiece:fruit_seiryu",
  title: "§bUo Uo no Mi, Model: Seiryu",
  kind: "Mythical Zoan",
  lore: "The Fish-Fish Fruit, Model: Azure Dragon. Breathe fire, call down thunder and the wind, and become a dragon of the skies.",
  forms: { hybrid: hybridForm, dragon: dragonForm },
  onEat(p) {
    sound(p.dimension, "mob.enderdragon.growl", p.location, 0.5, 1.6);
    fx(p.dimension, "truepiece:scales", add(p.location, UP), { size: 1.2 }, true);
  },
  moves: {
    seiryu_bolo: { name: "§6Bolo Breath", lv: 1, cd: 6, run: boloBreath, info: "A torrent of dragon fire in front of you. Sets foes ablaze." },
    seiryu_kaifu: { name: "§bKaifu", lv: 1, cd: 5, run: kaifu, info: "Three crescent blades of wind that cut through every foe in their path." },
    seiryu_clouds: { name: "§dFlame Clouds", lv: 10, cd: 14, run: flameClouds, info: "For 8 seconds, jump in mid-air to step on burning clouds (6 steps)." },
    seiryu_thunder: { name: "§eThunder Bagua", lv: 20, cd: 9, run: thunderBagua, info: "Dash forward and smash the ground with a thunderclap." },
    seiryu_hybrid: { name: "§3Hybrid Form", lv: 40, cd: 1, toggle: "hybrid", info: "Horns, scales and a dragon's tail. Stronger, faster, and three new skills." },
    seiryu_tatsumaki: { name: "§fTatsumaki", lv: 30, cd: 16, run: tatsumaki, info: "Raise a tornado where you look. It pulls foes in, lifts them, then flings them away." },
    seiryu_dragon: { name: "§9Dragon Form", lv: 60, cd: 1, toggle: "dragon", info: "Become the Azure Dragon and fly. Your scales take the edge off every blow." },
    hybrid_ragnaraku: { name: "§6Ragnaraku", lv: 40, cd: 8, form: "hybrid", run: ragnaraku, info: "Leap high and crash down in a shockwave." },
    hybrid_kamaitachi: { name: "§aKamaitachi", lv: 45, cd: 7, form: "hybrid", run: kamaitachi, info: "A wide fan of seven wind scythes." },
    hybrid_tail: { name: "§3Dragon Tail", lv: 50, cd: 6, form: "hybrid", run: dragonTail, info: "Sweep your tail around you and knock everything away." },
    dragon_bolo: { name: "§cBolo Breath: Full Power", lv: 60, cd: 10, form: "dragon", run: fullBreath, info: "A burning beam of dragon fire up to 48 blocks long." },
    dragon_rajin: { name: "§eKamaitachi Rajin", lv: 70, cd: 9, form: "dragon", run: rajin, info: "Five giant wind scythes charged with thunder." },
    dragon_twister: { name: "§bDragon Twister", lv: 80, cd: 18, form: "dragon", run: twister, info: "Spin into a storm that swallows everything around you." },
  },
});
