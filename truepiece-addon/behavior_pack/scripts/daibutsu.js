import { system, EquipmentSlot } from "@minecraft/server";
import {
  add,
  around,
  dist,
  flat,
  fx,
  groundBelow,
  hurt,
  knock,
  mul,
  noFall,
  rayBlock,
  say,
  setting,
  sound,
  sub,
  task,
  valid,
} from "./core.js";
import { castHooks, endForm, formOf, registerFruit } from "./fruits.js";
import { vfx } from "./vfx.js";
import {
  UP,
  cone,
  feet,
  forgetGiant,
  giant,
  hush,
  keepGiant,
  keepStance,
  killFx,
  offChest,
  pose,
  ridingOn,
  seenBy,
  shake,
  shed,
  spawnFx,
  unpose,
  unwear,
  wear,
  yawOf,
} from "./kit.js";

const seated = new Map();
const LOWER = [EquipmentSlot.Legs, EquipmentSlot.Feet];
const GOLDEN = [[EquipmentSlot.Head, "truepiece:daibutsu_head"], [EquipmentSlot.Chest, "truepiece:daibutsu_body"],
  ...LOWER.map((s) => [s, null])];
const GREAT_CHEST = "truepiece:daibutsu_great";
const GREAT = [[EquipmentSlot.Head, "truepiece:daibutsu_head"], [EquipmentSlot.Chest, GREAT_CHEST], ...LOWER.map((s) => [s, null])];
const GIANT_STOP = offChest(GREAT_CHEST);
const GOLDEN_STOP = offChest("truepiece:daibutsu_body");
const GREAT_BUFFS = [["resistance", 2], ["strength", 1]];
const CHEST = 3.6;
const RISE_TICKS = 30;
const started = new Map();
const LOW = { x: 0, y: 0.2, z: 0 };
const RING_TICKS = 14;
const LOTUS_TICKS = 80;
const EXHAUST_TICKS = 300;
const DEG = 180 / Math.PI;

function alive(e) {
  try {
    return valid(e) && e.getComponent("minecraft:health").currentValue > 0;
  } catch {
    return false;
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

function shockRing(dim, at, size, dir, speed = 0, ticks = RING_TICKS) {
  const r = spawnFx(dim, "truepiece:shockwave", at, size);
  if (!r) return undefined;
  const yaw = dir ? yawOf(dir) : 0;
  let pitch = dir ? 90 - Math.asin(Math.max(-1, Math.min(1, dir.y))) * DEG : 0;
  if (pitch > 90) pitch -= 180;
  try {
    r.setProperty("truepiece:pitch", pitch);
    r.teleport(at, { rotation: { x: 0, y: yaw } });
  } catch {}
  task((t) => {
    if (!valid(r)) return false;
    if (t >= ticks) {
      killFx(r);
      return false;
    }
    if (!dir || !speed) return;
    try {
      r.teleport(add(at, mul(dir, speed * (t + 1))), { rotation: { x: 0, y: yaw } });
    } catch {}
  }, ticks + 2);
  return r;
}

function bell(dim, at, pitch = 0.8, volume = 1) {
  sound(dim, "block.bell.hit", at, volume, pitch);
}

function shockwavePalm(p, c) {
  pose(p, "dai_palm");
  sound(c.dim, "game.player.attack.strong", c.eye, 1, 0.7);
  strike(p, 4, (eye, dir) => {
    const dim = p.dimension;
    const at = add(eye, mul(dir, 1.4));
    shockRing(dim, at, 0.9, dir, 0.45);
    fx(dim, "truepiece:goldshock", at, { size: 1.1, dx: dir.x, dy: dir.y, dz: dir.z }, true);
    vfx(dim, "roar", at, { theme: "gold", dir, len: 7, size: 1 });
    bell(dim, at, 0.9);
    sound(dim, "wind_charge.burst", at, 1, 0.8);
    for (const e of cone(p, eye, dir, 7, 0.75)) {
      hurt(p, e, 8 * c.pow, { push: { dir: flat(dir), h: 1.6, v: 0.4 } });
      vfx(dim, "hit", add(e.location, UP), { theme: "gold", size: 0.8 });
    }
  });
}

function templeClap(p, c) {
  pose(p, "dai_clap");
  sound(c.dim, "mob.evocation_illager.cast_spell", c.eye, 0.6, 1.4);
  strike(p, 6, () => {
    const dim = p.dimension;
    const here = feet(p);
    shockRing(dim, add(here, LOW), 1.6);
    fx(dim, "truepiece:goldring", add(here, LOW), { size: 1.4 }, true);
    fx(dim, "truepiece:pulse", here, { size: 1.6 }, true);
    vfx(dim, "sweep", add(here, UP), { theme: "gold", size: 1.6 });
    vfx(dim, "hit", add(here, { x: 0, y: 1.3, z: 0 }), { theme: "gold", size: 1 });
    bell(dim, here, 0.6, 1.5);
    sound(dim, "mob.warden.sonic_boom", here, 0.5, 1.5);
    shake(dim, here, 0.3, 0.5, 10);
    for (const e of around(p, here, 6)) hurt(p, e, 6 * c.pow, { push: { dir: flat(sub(e.location, here)), h: 1.4, v: 0.5 } });
  });
}

function landing(p, pow, r, dmg) {
  const at = feet(p);
  const dim = p.dimension;
  pose(p, "dai_slam");
  shockRing(dim, add(at, LOW), r / 3.6);
  fx(dim, "truepiece:goldring", add(at, LOW), { size: r / 4 }, true);
  fx(dim, "truepiece:dust", at, { size: 1.6 }, true);
  fx(dim, "truepiece:pulse", at, { size: 1.4 }, true);
  vfx(dim, "slam", add(at, UP), { theme: "gold", size: r / 5 });
  bell(dim, at, 0.5, 1.4);
  sound(dim, "random.explode", at, 0.8, 0.8);
  shake(dim, at, 0.5, 0.7, 14);
  for (const e of around(p, at, r)) hurt(p, e, dmg * pow, { push: { dir: flat(sub(e.location, at)), h: 1.3, v: 0.7 } });
}

function heavensDescent(p, c) {
  pose(p, "dai_rise");
  const dir = flat(c.dir);
  sound(c.dim, "beacon.activate", p.location, 0.8, 1.6);
  fx(c.dim, "truepiece:pulse", feet(p), { size: 1 }, true);
  noFall(p, 60);
  task((t) => {
    if (!alive(p)) return false;
    if (t === 2) knock(p, dir, 0.5, 1.3);
    if (t > 2 && !p.isOnGround) {
      noFall(p, 20);
      if (t % 3 === 0) fx(p.dimension, "truepiece:pulse", feet(p), { size: 0.5 });
      if (t === 11) {
        pose(p, "dai_slam");
        knock(p, dir, 0.2, -1.6);
        sound(p.dimension, "mob.phantom.swoop", p.location, 1, 0.7);
      }
    }
    if (t > 6 && p.isOnGround) {
      landing(p, c.pow, 7, 10);
      return false;
    }
  }, 120);
}

function rollingShockwave(p, c) {
  pose(p, "dai_wave");
  strike(p, 5, (eye, view) => {
    const dim = p.dimension;
    const dir = flat(view);
    let at = feet(p);
    const hit = new Set();
    sound(dim, "mob.warden.sonic_boom", at, 0.6, 1.2);
    task((t) => {
      if (!valid(p)) return false;
      const next = add(at, mul(dir, t === 0 ? 1.5 : 0.9));
      const ground = groundBelow(dim, add(next, { x: 0, y: 2.2, z: 0 }), 5.5);
      if (!ground || ground.y - at.y > 1.2) return false;
      at = { x: next.x, y: ground.y + 0.05, z: next.z };
      if (t % 2 === 0) fx(dim, "truepiece:goldring", add(at, LOW), { size: 0.8 });
      else fx(dim, "truepiece:dust", at, { size: 0.7 });
      if (t % 2 === 0) vfx(dim, "dust", add(at, UP), { theme: "gold", size: 0.9, ground: at.y });
      if (t % 6 === 0) vfx(dim, "hit", add(at, UP), { theme: "gold", size: 0.8 });
      if (t % 4 === 0) sound(dim, "random.explode", at, 0.35, 1.5);
      for (const e of around(p, at, 2.4, dim)) {
        if (hit.has(e.id)) continue;
        hit.add(e.id);
        hurt(p, e, 8 * c.pow, { push: { dir, h: 0.5, v: 1.05 } });
        vfx(dim, "hit", add(e.location, UP), { theme: "gold", size: 0.8 });
      }
      return t < 19;
    }, 22);
  });
}

function endLotus(p, keepPose = false) {
  const s = seated.get(p.id);
  if (!s) return;
  seated.delete(p.id);
  killFx(s.flower);
  if (!valid(p)) return;
  if (!keepPose && !formOf(p)) unpose(p, "dai_lotus");
  for (const id of ["regeneration", "resistance"]) {
    try {
      if (p.getEffect(id)?.amplifier === 1) p.removeEffect(id);
    } catch {}
  }
}

function lotusMeditation(p, c) {
  if (!p.isOnGround) {
    say(p, "§cSit down on solid ground.");
    return false;
  }
  endLotus(p);
  const here = feet(p);
  const flower = spawnFx(c.dim, "truepiece:lotus", add(here, { x: 0, y: -0.08, z: 0 }), 1.3);
  try {
    flower?.teleport(add(here, { x: 0, y: -0.08, z: 0 }), { rotation: { x: 0, y: c.yaw } });
  } catch {}
  const s = { flower, at: { ...p.location }, until: system.currentTick + LOTUS_TICKS };
  seated.set(p.id, s);
  pose(p, "dai_lotus");
  try {
    p.addEffect("regeneration", LOTUS_TICKS, { amplifier: 1, showParticles: false });
    p.addEffect("resistance", LOTUS_TICKS, { amplifier: 1, showParticles: false });
  } catch {}
  sound(c.dim, "beacon.activate", here, 1, 1.2);
  fx(c.dim, "truepiece:blossom", add(here, UP), { size: 1.4 }, true);
  vfx(c.dim, "transform", add(here, UP), { theme: "gold", size: 0.8 });
  say(p, "§aLotus Meditation §7· move to stand up");
  task((t) => {
    if (seated.get(p.id) !== s) return false;
    if (!alive(p) || formOf(p) || dist(p.location, s.at) > 0.8 || system.currentTick >= s.until) {
      endLotus(p);
      return false;
    }
    if (t % 10 !== 0) return;
    const at = feet(p);
    fx(p.dimension, "truepiece:pulse", at, { size: 1.2 });
    if (t % 20 === 0) fx(p.dimension, "truepiece:blossom", add(at, UP), { size: 0.8 });
    for (const e of around(p, at, 4)) knock(e, flat(sub(e.location, at)), 1.3, 0.3);
  }, LOTUS_TICKS + 4);
}

function goldenBuffs(p) {
  try {
    p.addEffect("resistance", 60, { amplifier: 1, showParticles: false });
    p.addEffect("strength", 60, { amplifier: 0, showParticles: false });
  } catch {}
}

function goldenRise(p) {
  pose(p, "golden");
  const dim = p.dimension;
  sound(dim, "beacon.activate", p.location, 1, 0.8);
  task((t) => {
    if (!valid(p) || formOf(p) !== "golden") return false;
    if (t === 5) bell(dim, p.location, 1.2, 0.8);
    if (t < 19) return;
    const here = feet(p);
    fx(p.dimension, "truepiece:goldring", add(here, LOW), { size: 1.6 }, true);
    fx(p.dimension, "truepiece:pulse", here, { size: 1.8 }, true);
    vfx(p.dimension, "transform", add(here, UP), { theme: "gold", size: 1.2 });
    bell(p.dimension, here, 0.7, 1.2);
    shockRing(p.dimension, add(here, LOW), 1.2);
    return false;
  }, 24);
}

function buddhaPalm(p, c) {
  pose(p, "dai_twin");
  sound(c.dim, "game.player.attack.strong", c.eye, 1, 0.6);
  strike(p, 5, (eye, dir) => {
    const dim = p.dimension;
    const at = add(eye, mul(dir, 1.5));
    shockRing(dim, at, 1.4, dir, 0.6);
    fx(dim, "truepiece:goldshock", at, { size: 1.5, dx: dir.x, dy: dir.y, dz: dir.z }, true);
    vfx(dim, "roar", at, { theme: "gold", dir, len: 10, size: 1.4 });
    bell(dim, at, 0.7, 1.3);
    sound(dim, "wind_charge.burst", at, 1, 0.6);
    for (const e of cone(p, eye, dir, 10, 0.78)) hurt(p, e, 13 * c.pow, { push: { dir: flat(dir), h: 1.9, v: 0.45 } });
    const far = add(eye, mul(dir, 7));
    const ground = groundBelow(dim, far, 8);
    if (!ground) return;
    task((t) => {
      if (!valid(p)) return false;
      if (t < 10) return;
      shockRing(dim, add(ground, LOW), 1.1);
      fx(dim, "truepiece:goldring", add(ground, LOW), { size: 1 }, true);
      vfx(dim, "slam", add(ground, UP), { theme: "gold", size: 1, ground: ground.y });
      bell(dim, ground, 1.1, 0.8);
      for (const e of around(p, ground, 3.5, dim)) hurt(p, e, 6 * c.pow, { push: { dir: flat(sub(e.location, ground)), h: 0.9, v: 0.6 } });
      return false;
    }, 12);
  });
}

function thousandPalms(p, c) {
  pose(p, "dai_barrage");
  task((t) => {
    if (!alive(p) || formOf(p) !== "golden") return false;
    if (t >= 4 && (t - 4) % 10 === 0) {
      const eye = p.getHeadLocation();
      const dir = p.getViewDirection();
      const k = (t - 4) / 10;
      const side = flat({ x: dir.z * (k % 2 ? -1 : 1), y: 0, z: -dir.x * (k % 2 ? -1 : 1) });
      const at = add(add(eye, mul(dir, 1.6)), mul(side, 0.5));
      const dim = p.dimension;
      shockRing(dim, at, 0.6, dir, 0.5, 10);
      fx(dim, "truepiece:goldshock", at, { size: 0.7, dx: dir.x, dy: dir.y, dz: dir.z });
      vfx(dim, "punch", at, { theme: "gold", dir, size: 0.9 });
      sound(dim, "game.player.attack.strong", at, 0.8, 1.1);
      bell(dim, at, 1.3 + k * 0.1, 0.6);
      for (const e of cone(p, eye, dir, 5.5, 0.6)) hurt(p, e, 5 * c.pow, { push: { dir: flat(dir), h: 0.5, v: 0.15 } });
    }
    if (t >= 40) {
      unpose(p, "dai_barrage");
      return false;
    }
  }, 42);
}

function lionsRoar(p, c) {
  pose(p, "dai_roar");
  strike(p, 8, (eye, dir) => {
    const dim = p.dimension;
    const at = add(eye, mul(dir, 1.2));
    sound(dim, "mob.ravager.roar", eye, 1.6, 1.2);
    sound(dim, "mob.warden.sonic_boom", eye, 0.8, 0.8);
    shockRing(dim, at, 1.2, dir, 0.7);
    fx(dim, "truepiece:goldshock", at, { size: 1.8, dx: dir.x, dy: dir.y, dz: dir.z }, true);
    vfx(dim, "roar", at, { theme: "gold", dir, len: 12, size: 1.6 });
    shake(dim, eye, 0.4, 0.8, 14);
    for (const e of cone(p, eye, dir, 12, 0.6)) {
      if (!hurt(p, e, 9 * c.pow, { push: { dir: flat(dir), h: 1.2, v: 0.3 } })) continue;
      try {
        e.addEffect("slowness", 80, { amplifier: 1, showParticles: true });
        e.addEffect("weakness", 80, { amplifier: 0, showParticles: true });
      } catch {}
    }
  });
}

function greatBuffs(p) {
  for (const [id, amp] of GREAT_BUFFS) {
    try {
      p.addEffect(id, 60, { amplifier: amp, showParticles: false });
    } catch {}
  }
}

const chestOf = (p) => add(p.location, { x: 0, y: CHEST, z: 0 });
const giantNow = (p) => alive(p) && formOf(p) === "great";

function greatRise(p) {
  const dim = p.dimension;
  const l = p.location;
  fx(dim, "truepiece:pulse", add(l, UP), { size: 3 }, true);
  fx(dim, "truepiece:goldring", add(l, LOW), { size: 2.6 }, true);
  vfx(dim, "transform", add(l, UP), { theme: "gold", size: 2.6 });
  sound(dim, "beacon.activate", l, 1.5, 0.6);
  shake(dim, l, 0.4, 1, 20);
  task((t) => {
    if (!giantNow(p)) return false;
    if (t === 2) {
      giant(p, "great_rise", GIANT_STOP);
      pose(p, "great_pray");
      seenBy(p);
    }
    if (t === 14) bell(p.dimension, p.location, 0.9, 1.2);
    if (t < RISE_TICKS) return;
    const at = p.location;
    shockRing(p.dimension, add(at, LOW), 3.2);
    fx(p.dimension, "truepiece:goldring", add(at, LOW), { size: 3.4 }, true);
    vfx(p.dimension, "slam", add(at, UP), { theme: "gold", size: 2.4 });
    bell(p.dimension, at, 0.5, 2);
    return false;
  }, RISE_TICKS + 2);
}

function greatPalm(p, c) {
  pose(p, "great_palm");
  sound(c.dim, "game.player.attack.strong", p.location, 1.2, 0.5);
  task((t) => {
    if (!giantNow(p)) return false;
    if (t < 6) return;
    const dir = flat(p.getViewDirection());
    const chest = chestOf(p);
    const at = add(chest, mul(dir, 3.5));
    const dim = p.dimension;
    shockRing(dim, at, 1.5, dir, 0.9);
    fx(dim, "truepiece:goldshock", at, { size: 2.6, dx: dir.x, dy: 0, dz: dir.z }, true);
    vfx(dim, "roar", at, { theme: "gold", dir, len: 16, size: 2.6 });
    vfx(dim, "cataclysm", add(add(p.location, mul(dir, 10)), UP), { theme: "gold", size: 1.6 });
    bell(dim, at, 0.45, 2);
    sound(dim, "mob.warden.sonic_boom", at, 1.2, 0.7);
    sound(dim, "random.explode", at, 0.8, 0.6);
    shake(dim, at, 0.6, 0.8, 22);
    const foes = new Map();
    for (const f of [...cone(p, chest, dir, 16, 0.8), ...cone(p, add(p.location, UP), dir, 14, 0.85)]) foes.set(f.id, f);
    for (const e of foes.values()) hurt(p, e, 18 * c.pow, { push: { dir, h: 2.2, v: 0.6 } });
    return false;
  }, 8);
}

function heavenlyClap(p, c) {
  pose(p, "great_clap");
  sound(c.dim, "mob.evocation_illager.cast_spell", p.location, 1, 0.8);
  task((t) => {
    if (!giantNow(p)) return false;
    if (t < 9) return;
    const at = p.location;
    const dim = p.dimension;
    const dir = flat(p.getViewDirection());
    shockRing(dim, add(at, LOW), 4);
    shockRing(dim, add(chestOf(p), mul(dir, 1.6)), 1.6, dir);
    fx(dim, "truepiece:goldring", add(at, LOW), { size: 3.6 }, true);
    fx(dim, "truepiece:pulse", chestOf(p), { size: 3 }, true);
    vfx(dim, "cataclysm", add(at, UP), { theme: "gold", size: 2.4 });
    vfx(dim, "flash", add(chestOf(p), mul(dir, 1.6)), { theme: "gold", size: 1.2 });
    bell(dim, at, 0.5, 2);
    sound(dim, "mob.warden.sonic_boom", at, 1.2, 0.9);
    shake(dim, at, 0.6, 1, 26);
    for (const e of around(p, at, 14)) hurt(p, e, 14 * c.pow, { push: { dir: flat(sub(e.location, at)), h: 1.5, v: 1.2 } });
    return false;
  }, 11);
}

function greatSeal(p, c) {
  pose(p, "great_seal");
  sound(c.dim, "beacon.activate", p.location, 1.2, 0.5);
  const hit = new Set();
  let center;
  task((t) => {
    if (!giantNow(p) || p.dimension.id !== c.dim.id) return false;
    if (t < 10 || (t - 10) % 10 !== 0) return t < 32;
    const k = (t - 10) / 10;
    const dim = p.dimension;
    if (!center) {
      const front = add(p.location, mul(flat(p.getViewDirection()), 4));
      center = groundBelow(dim, add(front, { x: 0, y: 2, z: 0 }), 8) ?? p.location;
      fx(dim, "truepiece:dust", center, { size: 2.4 }, true);
      sound(dim, "random.explode", center, 1, 0.6);
      sound(dim, "random.anvil_land", center, 0.6, 0.5);
    }
    const r = [4, 10, 16][k];
    shockRing(dim, add(center, LOW), r / 3.6 + 0.4);
    fx(dim, "truepiece:goldring", add(center, LOW), { size: r / 3 }, true);
    vfx(dim, "slam", add(center, UP), { theme: "gold", size: r / 6, ground: center.y });
    bell(dim, center, 0.5 + k * 0.15, 1.6);
    shake(dim, center, 0.5, 0.6, r + 8);
    for (const e of around(p, center, r + 1.5)) {
      if (hit.has(e.id) || dist(e.location, center) < r - 6.5) continue;
      hit.add(e.id);
      hurt(p, e, 12 * c.pow, { push: { dir: flat(sub(e.location, center)), h: 1.3, v: 0.9 } });
    }
    return k < 2;
  }, 34);
}

const goldenForm = {
  label: "Golden Buddha",
  power: 1.25,
  exitCooldown: 5,
  enter(p) {
    endLotus(p);
    if (!wear(p, GOLDEN)) return false;
    goldenBuffs(p);
    goldenRise(p);
    say(p, "§6Golden Buddha");
    return true;
  },
  tick(p, now) {
    if (now % 40 < 10) {
      goldenBuffs(p);
      shed(p, LOWER, "§7Armour won't fit under the robe.");
    }
    if (now % 30 < 10) fx(p.dimension, "truepiece:pulse", feet(p), { size: 0.5 });
    keepStance(p, "golden_stance", GOLDEN_STOP, "golden");
  },
  exit(p, why) {
    hush(p, 0);
    unwear(p, why !== "death");
    for (const [id, amp] of [["resistance", 1], ["strength", 0]]) {
      try {
        if (p.getEffect(id)?.amplifier === amp) p.removeEffect(id);
      } catch {}
    }
    if (why === "death" || !valid(p)) return;
    fx(p.dimension, "truepiece:pulse", feet(p), { size: 1.2 }, true);
    sound(p.dimension, "block.bell.hit", p.location, 0.6, 1.4);
  },
};

const greatForm = {
  label: "Great Buddha",
  power: 1.6,
  exitCooldown: 60,
  limit: "buddha_time",
  enter(p) {
    if (ridingOn(p)) {
      say(p, "§cDismount first.");
      return false;
    }
    if (rayBlock(p.dimension, add(p.location, UP), UP, 3.6)) {
      say(p, "§cThere's no room for the Great Buddha here.");
      return false;
    }
    endLotus(p);
    if (!wear(p, GREAT)) return false;
    started.set(p.id, system.currentTick);
    greatBuffs(p);
    greatRise(p);
    say(p, "§eGreat Buddha! §7Use it again to change back");
    return true;
  },
  tick(p, now) {
    const limit = setting("buddha_time");
    const age = (now - (started.get(p.id) ?? now)) / 20;
    if (limit > 0 && age >= limit) {
      endForm(p, "time");
      return;
    }
    if (ridingOn(p)) {
      endForm(p, "ride");
      return;
    }
    if (limit > 0 && now % 20 < 10) say(p, `§eGreat Buddha §7· ${Math.ceil(limit - age)}s`);
    if (now % 40 < 10) {
      greatBuffs(p);
      shed(p, LOWER, "§7Armour won't fit the Great Buddha.");
    }
    if (age * 20 >= RISE_TICKS) {
      keepGiant(p, "great", GIANT_STOP);
      keepStance(p, "great_stance", GIANT_STOP, "great");
    }
    let speed = 0;
    try {
      const v = p.getVelocity();
      speed = Math.hypot(v.x, v.z);
    } catch {}
    if (speed > 0.08 && p.isOnGround && now % 20 < 10) {
      sound(p.dimension, "mob.ravager.step", p.location, 1, 0.5);
      fx(p.dimension, "truepiece:dust", p.location, { size: 1 });
    }
  },
  exit(p, why) {
    started.delete(p.id);
    forgetGiant(p);
    unwear(p, why !== "death");
    giant(p, "clear", GIANT_STOP);
    pose(p, "clear");
    for (const [id, amp] of GREAT_BUFFS) {
      try {
        if (p.getEffect(id)?.amplifier === amp) p.removeEffect(id);
      } catch {}
    }
    if (why === "death" || !valid(p)) return;
    fx(p.dimension, "truepiece:pulse", chestOf(p), { size: 3 }, true);
    fx(p.dimension, "truepiece:goldring", add(p.location, LOW), { size: 2.4 }, true);
    sound(p.dimension, "block.bell.hit", p.location, 0.8, 0.6);
    if (!["toggle", "ride", "time", "sea"].includes(why)) return;
    try {
      p.addEffect("weakness", EXHAUST_TICKS, { amplifier: 1, showParticles: false });
      p.addEffect("slowness", EXHAUST_TICKS, { amplifier: 1, showParticles: false });
    } catch {}
    say(p, why === "time" ? "§eThe Great Buddha fades. §7You're exhausted." : "§7You shrink back, exhausted.");
  },
};

castHooks.push((p, m) => {
  if (m.run !== lotusMeditation) endLotus(p, true);
});

registerFruit({
  id: "daibutsu",
  item: "truepiece:fruit_daibutsu",
  title: "§6Hito Hito no Mi, Model: Daibutsu",
  kind: "Mythical Zoan",
  lore: "The Human-Human Fruit, Model: Great Buddha. Strike with golden shockwaves, turn into a Golden Buddha, and rise as a towering Great Buddha.",
  forms: { golden: goldenForm, great: greatForm },
  onEat(p) {
    sound(p.dimension, "block.bell.hit", p.location, 1, 0.7);
    fx(p.dimension, "truepiece:pulse", feet(p), { size: 1.2 }, true);
  },
  moves: {
    dai_palm: { name: "§6Shockwave Palm", lv: 1, cd: 5, run: shockwavePalm, info: "Thrust a palm forward and blast a shockwave that hurls back everything in front of you." },
    dai_clap: { name: "§eTemple Clap", lv: 1, cd: 10, run: templeClap, info: "Clap your hands and ring out a shockwave that pushes back everyone within 6 blocks." },
    dai_drop: { name: "§dHeaven's Descent", lv: 10, cd: 11, run: heavensDescent, info: "Leap up and come down hard, landing in a golden shockwave." },
    dai_wave: { name: "§bRolling Shockwave", lv: 20, cd: 13, run: rollingShockwave, info: "Send a shockwave rolling 18 blocks along the ground, throwing up every foe it passes." },
    dai_lotus: { name: "§aLotus Meditation", lv: 30, cd: 35, run: lotusMeditation, info: "Sit on a lotus for 4 seconds: you heal fast, take less damage, and foes are pushed away. Moving stands you up." },
    dai_golden: { name: "§6Golden Buddha", lv: 40, cd: 1, toggle: "golden", info: "Turn into a golden Buddha: tougher, stronger, and three new skills." },
    dai_great: { name: "§eGreat Buddha", lv: 70, cd: 1, toggle: "great", info: "Grow into a towering golden Buddha for a short time: Resistance III, Strength II and three giant skills. It leaves you exhausted." },
    golden_palm: { name: "§6Buddha Palm", lv: 40, cd: 6, form: "golden", run: buddhaPalm, info: "A two-handed palm strike that blasts far ahead, then echoes in a ring where it lands." },
    golden_barrage: { name: "§eThousand Palms", lv: 45, cd: 10, form: "golden", run: thousandPalms, info: "Strike four times in two seconds, each palm a small shockwave." },
    golden_roar: { name: "§cLion's Roar", lv: 50, cd: 14, form: "golden", run: lionsRoar, info: "A roar that blasts everything in front of you and leaves foes slow and weak." },
    great_palm: { name: "§6Great Palm", lv: 70, cd: 8, form: "great", run: greatPalm, info: "Thrust a giant palm and flatten everything up to 16 blocks ahead." },
    great_clap: { name: "§eHeavenly Clap", lv: 75, cd: 12, form: "great", run: heavenlyClap, info: "A thunderous clap that launches every foe within 14 blocks." },
    great_press: { name: "§dGreat Seal", lv: 80, cd: 14, form: "great", run: greatSeal, info: "Press the earth ahead and send three rings rolling out to 4, 10 and 16 blocks." },
  },
});
