import { world, system, ItemStack } from "@minecraft/server";
import { GRADES, GRADE_ORDER, SWORDS, SWORD_SKILLS } from "./sword_data.js";
import { add, around, dist, dot, flat, fx, hurt as strike, isPlayer, knock, len, mul, noFall, rayBlock, say, sound, sub, valid } from "./core.js";
import { MOVES, formOf } from "./fruits.js";
import { NAMES } from "./drops.js";
import { UP, cone, killFx, resting, ridingOn, shake, spawnFx, yawOf } from "./kit.js";
import { vfx } from "./vfx.js";

export { GRADES, GRADE_ORDER, SWORDS };

const BLADE_TAG = "truepiece:blade";
const COMBO = 20;
const GAP = 5;
const SIGHT = 96;
const RECHECK = 40;
const REST = 100;
const WATCH = 2;
const LION = { at: 6, range: 9, width: 1.7, dmg: 16, delay: 6 };
const PHOENIX = { at: 6, size: 1.5, speed: 1.4, range: 28, dmg: 12 };
const BLAZE = { leap: 3, cut: 11, radius: 3.5, dmg: 18, fire: 5 };

const anim = (name) => `animation.truepiece.player.${name}`;
export const hurt = (p, e, dmg, o = {}) => strike(p, e, dmg, { ...o, sword: true });
const itemId = (sid) => `truepiece:${sid}`;
const state = new Map();

export const gradeOf = (sid) => GRADES[SWORDS[sid]?.grade];
export const swordPower = (sid) => gradeOf(sid)?.power ?? 1;
export const gradeText = (sid) => {
  const g = gradeOf(sid);
  return g ? `§6${g.name} §8· ${g.label}` : "";
};

for (const [sid, sw] of Object.entries(SWORDS)) NAMES[itemId(sid)] = sw.title;

function inventory(p) {
  try {
    return p.getComponent("minecraft:inventory")?.container;
  } catch {
    return undefined;
  }
}

export function swordOfItem(it) {
  if (!it) return undefined;
  try {
    if (!it.hasTag(BLADE_TAG)) return undefined;
  } catch {
    return undefined;
  }
  const id = it.typeId.slice(10);
  return SWORDS[id] ? id : undefined;
}

export function carried(p) {
  const inv = inventory(p);
  if (!inv) return [];
  const out = [];
  for (let i = 0; i < inv.size; i++) {
    const id = inv.getItem(i)?.typeId;
    if (!id?.startsWith("truepiece:")) continue;
    const sid = id.slice(10);
    if (SWORDS[sid] && !out.includes(sid)) out.push(sid);
  }
  return out;
}

export const carries = (p, sid) => carried(p).includes(sid);

export function heldSword(p) {
  try {
    return swordOfItem(inventory(p)?.getItem(p.selectedSlotIndex));
  } catch {
    return undefined;
  }
}

export function giveSword(p, sid) {
  const inv = inventory(p);
  if (!inv || !SWORDS[sid]) return false;
  let left;
  try {
    left = inv.addItem(new ItemStack(itemId(sid), 1));
  } catch {
    return false;
  }
  if (left) {
    try {
      p.dimension.spawnItem(left, p.location);
    } catch {}
  }
  return true;
}

function st(p) {
  let s = state.get(p.id);
  if (!s) state.set(p.id, (s = { stance: "", n: 0, last: -99, until: 0, queued: "", dim: "", seen: new Set(), check: 0, calm: system.currentTick, idle: "", done: 0 }));
  return s;
}

function audience(p) {
  try {
    return p.dimension.getPlayers({ location: p.location, maxDistance: SIGHT });
  } catch {
    return [];
  }
}

function stopFor(sid) {
  return `!q.equipped_item_any_tag('slot.weapon.mainhand','${SWORDS[sid].tag}')`;
}

function play(p, name, sid, to) {
  const only = to ? { players: to } : {};
  for (const [a, controller] of [[name, "truepiece_sword"], [`${name}.fp`, "truepiece_sword_fp"]]) {
    try {
      p.playAnimation(anim(a), { controller, blendOutTime: 0.12, stopExpression: stopFor(sid), ...only });
    } catch {}
  }
}

function clearAnims(p) {
  for (const controller of ["truepiece_sword", "truepiece_sword_fp"]) {
    try {
      p.playAnimation(anim("clear"), { controller });
    } catch {}
  }
}

function stance(p, sid, now) {
  const s = st(p);
  const near = audience(p);
  if (s.stance === sid && s.dim === p.dimension.id) {
    const fresh = near.filter((o) => !s.seen.has(o.id));
    if (fresh.length) play(p, `${SWORDS[sid].anim}_stance`, sid, fresh);
  } else play(p, `${SWORDS[sid].anim}_stance`, sid);
  if (s.stance !== sid) s.calm = Math.max(s.calm, now);
  s.stance = sid;
  s.dim = p.dimension.id;
  s.seen = new Set(near.map((o) => o.id));
  s.check = now + RECHECK;
}

export function act(p, sid, name, ticks) {
  const s = st(p);
  s.stance = "";
  s.idle = "";
  s.calm = system.currentTick + ticks;
  s.until = system.currentTick + ticks;
  play(p, `${SWORDS[sid].anim}_${name}`, sid);
}

function busy(p) {
  return !!formOf(p) || !!ridingOn(p);
}

function gesture(p, sid, now) {
  const s = st(p);
  const idles = SWORDS[sid].idles;
  const names = Object.keys(idles).filter((n) => n !== s.was || Object.keys(idles).length < 2);
  if (!names.length) return false;
  s.idle = s.was = names[Math.floor(Math.random() * names.length)];
  s.done = now + idles[s.idle];
  play(p, `${SWORDS[sid].anim}_${s.idle}`, sid);
  return true;
}

function settle(p, sid, now) {
  const s = st(p);
  s.idle = "";
  s.stance = "";
  stance(p, sid, now);
}

system.runInterval(() => {
  const now = system.currentTick;
  for (const p of world.getAllPlayers()) {
    const s = state.get(p.id);
    if (!s?.stance || now < s.until) continue;
    const calm = resting(p);
    if (!calm) s.calm = now;
    if (s.idle && (!calm || now >= s.done)) {
      s.calm = now;
      if (heldSword(p) === s.stance) settle(p, s.stance, now);
      else s.idle = "";
    } else if (!s.idle && now - s.calm >= REST && heldSword(p) === s.stance) gesture(p, s.stance, now);
  }
}, WATCH);

system.runInterval(() => {
  const now = system.currentTick;
  for (const p of world.getAllPlayers()) {
    const s = st(p);
    const sid = busy(p) ? undefined : heldSword(p);
    if (!sid) {
      if (s.stance && formOf(p)) clearAnims(p);
      s.stance = "";
      s.idle = "";
      continue;
    }
    if (now < s.until || (s.idle && s.stance === sid)) continue;
    if (s.stance !== sid || s.dim !== p.dimension.id || now >= s.check) stance(p, sid, now);
  }
}, 4);

world.afterEvents.playerSpawn.subscribe(({ player }) => {
  state.delete(player.id);
  for (const s of state.values()) s.seen.delete(player.id);
});

world.afterEvents.playerLeave.subscribe(({ playerId }) => {
  state.delete(playerId);
  for (const s of state.values()) s.seen.delete(playerId);
});

world.afterEvents.playerHotbarSelectedSlotChange.subscribe(({ player }) => {
  st(player).stance = "";
});

world.afterEvents.playerInventoryItemChange.subscribe(({ player, slot }) => {
  if (slot === player.selectedSlotIndex) st(player).stance = "";
});

world.afterEvents.playerSwingStart.subscribe(({ player: p, heldItemStack, swingSource }) => {
  if (swingSource !== "Attack" || !isPlayer(p) || busy(p)) return;
  const sid = swordOfItem(heldItemStack) ?? heldSword(p);
  if (!sid) return;
  const s = st(p);
  if (system.currentTick - s.last < GAP) {
    s.queued = sid;
    return;
  }
  slash(p, sid);
});

function slash(p, sid) {
  const s = st(p);
  const sw = SWORDS[sid];
  const now = system.currentTick;
  s.n = now - s.last <= COMBO ? (s.n + 1) % sw.slashes.length : 0;
  s.last = now;
  const n = s.n;
  const def = sw.slashes[n];
  act(p, sid, `slash${n + 1}`, Math.round(def.len * 20));
  sound(p.dimension, "item.trident.throw", p.location, 0.6, 1.45 + n * 0.12);
  system.runTimeout(() => valid(p) && cut(p, sid, n), def.hit);
  system.runTimeout(() => {
    if (!valid(p) || !s.queued) return;
    const q = s.queued;
    s.queued = "";
    if (heldSword(p) === q && !busy(p)) slash(p, q);
  }, GAP);
}

function trail(p, look, at, yaw, roll, size, ticks) {
  const e = spawnFx(p.dimension, look.crescent, at, size);
  if (!e) return;
  try {
    e.setProperty("truepiece:roll", roll);
    e.teleport(at, { rotation: { x: 0, y: yaw } });
  } catch {}
  system.runTimeout(() => killFx(e), ticks);
}

function cut(p, sid, n) {
  const sw = SWORDS[sid];
  const fin = n === sw.slashes.length - 1;
  const dim = p.dimension;
  const eye = p.getHeadLocation();
  const dir = p.getViewDirection();
  const ahead = flat(dir);
  const fxs = sw.look;
  const size = (fin ? 1.0 : 0.75) * fxs.k;
  trail(p, fxs, add(p.location, { x: 0, y: 1.15 - 0.5 * size, z: 0 }), yawOf(ahead), sw.slashes[n].roll, size, fin ? 6 : 4);
  const dmg = (gradeOf(sid)?.damage ?? 6) * (fin ? 1.3 : 0.6);
  let hit = 0;
  for (const e of cone(p, eye, dir, fin ? 3.8 : 3.1, fin ? 0.35 : 0.5)) {
    const spot = add(e.location, UP);
    if (!hurt(p, e, dmg, fin ? { push: { dir: ahead, h: 1.1, v: 0.35 } } : {})) continue;
    hit++;
    vfx(dim, fxs.hit, spot, { theme: fxs.theme, size: fin ? 0.9 : 0.6 });
  }
  if (hit) sound(dim, "game.player.attack.strong", eye, 0.7, fin ? 0.8 : 1.1);
  if (fin) vfx(dim, fxs.end, add(eye, mul(dir, 2.6)), { theme: fxs.theme, dir, size: 0.8 });
}

function room(p, dir, max) {
  let best = max;
  for (const h of [0.3, 1.0, 1.7]) {
    const hit = rayBlock(p.dimension, add(p.location, { x: 0, y: h, z: 0 }), dir, max + 0.7);
    if (hit) best = Math.min(best, hit.dist - 0.7);
  }
  return Math.max(0, best);
}

function along(p, from, to, width) {
  const seg = sub(to, from);
  const L = len(seg);
  const mid = add(from, mul(seg, 0.5));
  return around(p, add(mid, { x: 0, y: 0.9, z: 0 }), L / 2 + width + 1).filter((e) => {
    const at = add(e.location, { x: 0, y: 0.9, z: 0 });
    const rel = sub(at, add(from, { x: 0, y: 0.9, z: 0 }));
    const k = L > 0 ? Math.max(0, Math.min(1, dot(rel, seg) / (L * L))) : 0;
    return dist(at, add(add(from, { x: 0, y: 0.9, z: 0 }), mul(seg, k))) <= width;
  });
}

function lion(p, sid) {
  const dim = p.dimension;
  const pw = swordPower(sid);
  act(p, sid, "lion", 20);
  sound(dim, "block.bell.hit", p.location, 0.35, 2);
  system.runTimeout(() => {
    if (!valid(p)) return;
    const dir = flat(p.getViewDirection());
    const from = p.location;
    const span = room(p, dir, LION.range);
    const to = add(from, mul(dir, span));
    const foes = along(p, from, to, LION.width);
    noFall(p, 40);
    try {
      p.teleport(to);
    } catch {}
    vfx(dim, "beam", add(from, { x: 0, y: 1, z: 0 }), { theme: "blade", dir, len: Math.max(1, span), size: 0.8 });
    for (let d = 1; d < span; d += 2) fx(dim, "truepiece:wind", add(add(from, mul(dir, d)), UP), { size: 1.1, dx: dir.x, dy: 0, dz: dir.z });
    sound(dim, "item.trident.riptide_3", to, 0.8, 1.4);
    system.runTimeout(() => {
      if (!valid(p)) return;
      for (const e of foes.filter(valid)) {
        const spot = add(e.location, UP);
        if (!hurt(p, e, LION.dmg * pw, { push: { dir, h: 0.5, v: 0.3 } })) continue;
        vfx(dim, "impact", spot, { theme: "blade", size: 0.7 });
      }
      if (foes.length) sound(dim, "game.player.attack.strong", p.location, 1, 0.7);
      sound(dim, "block.bell.hit", p.location, 0.45, 1.8);
      vfx(dim, "sweep", p.location, { theme: "blade", size: 0.7 });
    }, LION.delay);
  }, LION.at);
}

function flyingSlash(p, origin, dir, o) {
  const dim = p.dimension;
  const lift = 0.5 * o.size;
  const e = spawnFx(dim, "truepiece:slash", add(origin, { x: 0, y: -lift, z: 0 }), o.size);
  const yaw = yawOf(dir);
  try {
    e?.setProperty("truepiece:roll", o.roll ?? 0);
  } catch {}
  const hit = new Set();
  let pos = origin;
  let gone = 0;
  const lead = 1.15 * o.size;
  const stepper = (t) => {
    if (!valid(p)) {
      killFx(e);
      return false;
    }
    const wall = rayBlock(dim, add(pos, mul(dir, lead)), dir, o.speed);
    const next = wall ? sub(wall.at, mul(dir, lead)) : add(pos, mul(dir, o.speed));
    const front = add(next, mul(dir, lead));
    for (const v of around(p, front, 1.2 * o.size + 0.6, dim)) {
      if (hit.has(v.id)) continue;
      const spot = add(v.location, UP);
      hit.add(v.id);
      hurt(p, v, o.dmg, { push: { dir: flat(dir), h: 1.0, v: 0.3 } });
      vfx(dim, "hit", spot, { theme: "blade", size: 0.9 });
    }
    pos = next;
    gone += o.speed;
    if (valid(e)) {
      try {
        e.teleport(add(pos, { x: 0, y: -lift, z: 0 }), { rotation: { x: 0, y: yaw } });
      } catch {}
    }
    if (t % 2 === 0) fx(dim, "truepiece:wind", front, { size: o.size * 0.8, dx: dir.x, dy: dir.y, dz: dir.z });
    if (wall || gone >= o.range) {
      vfx(dim, wall ? "impact" : "hit", front, { theme: "blade", size: o.size * (wall ? 0.6 : 0.5) });
      killFx(e);
      return false;
    }
  };
  let t = 0;
  const id = system.runInterval(() => {
    if (stepper(t++) === false || t > Math.ceil(o.range / o.speed) + 5) system.clearRun(id);
  }, 1);
}

function phoenix(p, sid) {
  const dim = p.dimension;
  act(p, sid, "phoenix", 18);
  system.runTimeout(() => {
    if (!valid(p)) return;
    const dir = p.getViewDirection();
    const origin = add(p.getHeadLocation(), add(mul(dir, 0.6), { x: 0, y: -0.45, z: 0 }));
    flyingSlash(p, origin, dir, { size: PHOENIX.size, speed: PHOENIX.speed, range: PHOENIX.range, dmg: PHOENIX.dmg * swordPower(sid) });
    sound(dim, "mob.breeze.shoot", origin, 1, 0.75);
    sound(dim, "item.trident.throw", origin, 1, 0.6);
    vfx(dim, "punch", origin, { theme: "blade", dir, size: 0.8 });
  }, PHOENIX.at);
}

function blaze(p, sid) {
  const dim = p.dimension;
  const dir = flat(p.getViewDirection());
  act(p, sid, "blaze", 21);
  noFall(p, 100);
  system.runTimeout(() => {
    if (!valid(p)) return;
    knock(p, dir, 0.55, 0.95);
    sound(dim, "mob.blaze.shoot", p.location, 0.8, 1.1);
    vfx(dim, "dust", p.location, { theme: "flame", size: 0.7 });
  }, BLAZE.leap);
  system.runTimeout(() => {
    if (!valid(p)) return;
    knock(p, dir, 0.25, -1.6);
    sound(dim, "fire.fire", p.location, 1, 1.2);
    let t = 0;
    const id = system.runInterval(() => {
      t++;
      if (!valid(p)) return system.clearRun(id);
      if (p.isOnGround || t > 30) {
        system.clearRun(id);
        land(p, sid, dir);
        return;
      }
      fx(dim, "truepiece:ember", add(p.location, UP), { size: 0.9 });
    }, 1);
  }, BLAZE.cut);
}

function land(p, sid, dir) {
  const dim = p.dimension;
  const at = p.location;
  const pw = swordPower(sid);
  for (const e of around(p, at, BLAZE.radius)) {
    const away = flat(sub(e.location, at));
    hurt(p, e, BLAZE.dmg * pw, { fire: BLAZE.fire, push: { dir: len(away) > 0 ? away : dir, h: 0.9, v: 0.45 } });
  }
  vfx(dim, "slam", at, { theme: "flame", size: 0.9 });
  vfx(dim, "blaze", add(at, UP), { theme: "flame", dir, size: 1.0 });
  shake(dim, at, 0.6, 0.35, 12);
  sound(dim, "random.explode", at, 0.8, 1.2);
  sound(dim, "mob.blaze.shoot", at, 1, 0.7);
}

export function forge(skills) {
  for (const [sid, sw] of Object.entries(SWORDS)) {
    for (const id of sw.skills) {
      const d = skills[id];
      if (!d) continue;
      MOVES[id] = {
        id,
        sword: sid,
        name: SWORD_SKILLS[id].title,
        lv: 0,
        cd: d.cd,
        info: d.info,
        own: (p) => (carries(p, sid) ? "" : `§cCarry the ${sw.name} to use that.`),
        run: (p) => {
          if (ridingOn(p)) {
            say(p, "§cNot while riding.");
            return false;
          }
          return d.run(p, sid);
        },
      };
    }
  }
}

forge({
  wado_lion: { cd: 10, run: lion, info: "Draw and dash up to 9 blocks in a single cut. A moment later every foe you passed is cut down." },
  wado_phoenix: { cd: 8, run: phoenix, info: "Swing the blade so hard that a crescent of cutting air flies 28 blocks, slicing every foe on its way." },
  wado_blaze: { cd: 14, run: blaze, info: "Leap forward, then drive the blade down in a blazing arc that burns and throws back foes around you." },
});
