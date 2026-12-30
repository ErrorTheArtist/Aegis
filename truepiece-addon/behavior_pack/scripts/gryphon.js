import { world, system } from "@minecraft/server";
import { add, around, dist, dot, flat, groundBelow, isPlayer, knock, len, mul, noFall, pget, pset, rayBlock, rotY, sound, sub, task, valid } from "./core.js";
import { UP, killFx, shake, spawnFx, yawOf } from "./kit.js";
import { act, forge, hurt, swordPower } from "./swords.js";
import { HAKI } from "./haki_data.js";
import { plvOf } from "./stats.js";
import { vfx } from "./vfx.js";
import { watching } from "./cinematic.js";

const TH = "haki";
const FOG = "truepiece:fog_haki";
const FOG_TAG = "truepiece_haki";
const KAMUSARI = { cut: 12, size: 2.8, speed: 1.9, range: 40, half: 5.6, tall: 2.4, dmg: 22, blast: 6, blastDmg: 12 };
const HAOSHOKU = { burst: 10, radius: 20, dmg: 8, bolts: 12, weak: 40, faint: 160, daze: 100 };
const HEAVEN = { sky: 2, up: 6, cut: 21, size: 4.2, speed: 2, range: 34, half: 2.2, tall: 9, dmg: 18, bolts: 8, boltDmg: 8, boltR: 3 };
const SIGHT = 64;

const fogs = new Map();

const lift = (y) => ({ x: 0, y, z: 0 });
const chest = (p) => add(p.location, lift(1.1));
const later = (ticks, fn) => system.runTimeout(fn, ticks);

function command(p, text) {
  try {
    p.runCommand(text);
  } catch {}
}

function clearFog(p) {
  fogs.delete(p.id);
  command(p, `fog @s remove ${FOG_TAG}`);
  pset(p, "haki_fog", undefined);
}

function fog(p, ticks) {
  if (watching(p)) return;
  const until = system.currentTick + ticks;
  if (!fogs.has(p.id)) {
    command(p, `fog @s push ${FOG} ${FOG_TAG}`);
    pset(p, "haki_fog", true);
  }
  fogs.set(p.id, Math.max(fogs.get(p.id) ?? 0, until));
}

function crowd(dim, at, r) {
  try {
    return dim.getPlayers({ location: at, maxDistance: r });
  } catch {
    return [];
  }
}

function gloom(dim, at, r, ticks) {
  for (const p of crowd(dim, at, r)) fog(p, ticks);
}

function blink(dim, at, r, color, hold = 0.05, out = 0.35) {
  for (const p of crowd(dim, at, r)) {
    if (watching(p)) continue;
    try {
      p.camera.fade({ fadeColor: color, fadeTime: { fadeInTime: 0, holdTime: hold, fadeOutTime: out } });
    } catch {}
  }
}

const RED = { red: 0.55, green: 0.02, blue: 0.05 };
const GOLD = { red: 1, green: 0.86, blue: 0.62 };

function show(dim, kind, at, o = {}) {
  const e = spawnFx(dim, `truepiece:haki_${kind}`, at, o.size ?? 1);
  if (!e) return undefined;
  try {
    if (o.roll !== undefined) e.setProperty("truepiece:roll", o.roll);
    if (o.span !== undefined) e.setProperty("truepiece:span", o.span);
    e.teleport(at, { rotation: { x: 0, y: o.yaw ?? 0 } });
  } catch {}
  if (o.life) later(o.life, () => killFx(e));
  return e;
}

function aura(p, size, ticks) {
  const e = show(p.dimension, "aura", p.location, { size, span: ticks / 20 });
  const dim = p.dimension.id;
  task((t) => {
    if (!valid(e)) return false;
    if (t > ticks || !valid(p) || p.dimension.id !== dim) {
      killFx(e);
      return false;
    }
    try {
      e.teleport(p.location);
    } catch {}
  }, ticks + 6);
}

const head = (dim, at, max) => rayBlock(dim, at, UP, max)?.dist ?? max;

function bolt(dim, at, o = {}) {
  const high = head(dim, add(at, lift(0.4)), 26);
  const size = Math.max(0.25, Math.min(o.size ?? 1, (high + 0.4) / 26));
  show(dim, "bolt", at, { size, yaw: Math.random() * 360, life: HAKI.bolt.life });
  vfx(dim, "hakibolt", add(at, lift(0.5)), { theme: TH, size: 0.55 + size * 0.45 });
  sound(dim, "ambient.weather.lightning.impact", at, 1.1, 0.75 + Math.random() * 0.3);
}

function sees(dim, from, to) {
  const way = sub(to, from);
  const d = len(way);
  return d < 0.6 || !rayBlock(dim, from, mul(way, 1 / d), d - 0.5);
}

function great(p, dim, origin, dir, o) {
  const e = show(dim, "slash", add(origin, lift(-HAKI.slash.y * o.size)), { size: o.size, roll: o.roll, yaw: yawOf(dir) });
  const hit = new Set();
  const lead = HAKI.slash.lead * o.size;
  const side = flat({ x: -dir.z, y: 0, z: dir.x });
  const rise = { x: side.y * dir.z - side.z * dir.y, y: side.z * dir.x - side.x * dir.z, z: side.x * dir.y - side.y * dir.x };
  const up = rise.y < 0 ? mul(rise, -1) : rise;
  let pos = origin;
  let gone = 0;
  task((t) => {
    if (!valid(p)) {
      killFx(e);
      return false;
    }
    const front = add(pos, mul(dir, lead));
    const wall = rayBlock(dim, add(pos, mul(dir, 0.6)), dir, lead + o.speed);
    const step = wall ? Math.max(0, wall.dist + 0.6 - lead) : o.speed;
    const next = add(pos, mul(dir, step));
    const tip = add(next, mul(dir, lead));
    for (const v of around(p, add(pos, mul(dir, lead * 0.5)), Math.max(o.half, o.tall) + lead + 2, dim)) {
      if (hit.has(v.id)) continue;
      const rel = sub(add(v.location, lift(0.9)), pos);
      const f = dot(rel, dir);
      if (f < (gone ? -1 : 0) || f > lead + step + 1 || Math.abs(dot(rel, side)) > o.half + 0.6 || Math.abs(dot(rel, up)) > o.tall + 0.9) continue;
      if (!sees(dim, add(p.getHeadLocation(), lift(-0.2)), add(v.location, lift(0.9))) && !sees(dim, add(pos, mul(dir, Math.min(f, 0.5))), add(v.location, lift(0.9)))) continue;
      const spot = add(v.location, UP);
      hit.add(v.id);
      hurt(p, v, o.dmg, { push: { dir: flat(dir), h: 1.5, v: 0.45 } });
      vfx(dim, "hakihit", spot, { theme: TH, size: 1.2 });
    }
    pos = next;
    gone += step;
    if (valid(e)) {
      try {
        e.teleport(add(pos, lift(-HAKI.slash.y * o.size)), { rotation: { x: 0, y: yawOf(dir) } });
      } catch {}
    }
    o.wake?.(t, tip, front, gone);
    if (wall || gone >= o.range) {
      killFx(e);
      o.end?.(tip, !!wall, hit);
      return false;
    }
  }, Math.ceil(o.range / o.speed) + 6);
}

function kamusari(p, sid) {
  const dim = p.dimension;
  const pw = swordPower(sid);
  act(p, sid, "kamusari", 30);
  aura(p, 0.9, 20);
  show(dim, "rocks", p.location, { size: 0.95, span: 0.5, life: 26 });
  vfx(dim, "hakicharge", chest(p), { theme: TH, size: 0.9 });
  sound(dim, "mob.warden.heartbeat", p.location, 1.5, 0.7);
  sound(dim, "ambient.weather.thunder", p.location, 0.6, 1.5);
  shake(dim, p.location, 0.25, 0.55, 14);
  later(6, () => valid(p) && vfx(p.dimension, "hakicharge", chest(p), { theme: TH, size: 0.6 }));
  later(KAMUSARI.cut, () => {
    if (!valid(p) || p.dimension.id !== dim.id) return;
    const dir = p.getViewDirection();
    const eye = p.getHeadLocation();
    const origin = add(add(eye, mul(dir, 0.9)), lift(-0.35));
    if (p.isOnGround) knock(p, flat(dir), 0.7, 0.08);
    vfx(dim, "hakihit", add(origin, mul(dir, 2.8)), { theme: TH, size: 1.6 });
    vfx(dim, "sweep", p.location, { theme: TH, size: 1.3 });
    show(dim, "wave", p.location, { size: 1.4, life: HAKI.wave.life });
    sound(dim, "mob.warden.sonic_boom", eye, 1.4, 0.8);
    sound(dim, "item.trident.thunder", eye, 1.4, 0.7);
    sound(dim, "mob.enderdragon.flap", eye, 1.5, 0.5);
    shake(dim, eye, 0.9, 0.5, 26);
    great(p, dim, origin, dir, {
      size: KAMUSARI.size, speed: KAMUSARI.speed, range: KAMUSARI.range, half: KAMUSARI.half, tall: KAMUSARI.tall, roll: -24, dmg: KAMUSARI.dmg * pw,
      wake: (t, tip) => {
        if (t % 2 === 0) vfx(dim, "hakiwake", tip, { theme: TH, size: 1.5, depth: 7 });
        if (t % 5 === 2) sound(dim, "item.trident.thunder", tip, 0.8, 1.1);
      },
      end: (tip) => departure(p, dim, tip, pw),
    });
  });
}

function departure(p, dim, at, pw) {
  const ground = groundBelow(dim, at, 5);
  vfx(dim, "hakiend", at, { theme: TH, size: 1.35 });
  show(dim, "dome", ground ?? at, { size: 1.9, life: HAKI.dome.life });
  show(dim, "wave", ground ?? at, { size: 2.2, life: HAKI.wave.life });
  sound(dim, "random.explode", at, 2, 0.6);
  sound(dim, "ambient.weather.thunder", at, 2, 0.8);
  shake(dim, at, 1.1, 0.7, 34);
  if (valid(p)) for (const e of around(p, at, KAMUSARI.blast, dim)) hurt(p, e, KAMUSARI.blastDmg * pw, { push: { dir: away(e, at), h: 1.2, v: 0.5 } });
  for (let i = 0; i < 4; i++) {
    later(2 + i * 3, () => {
      const spot = add(at, rotY({ x: 0, y: 0, z: 1.5 + i * 1.3 }, i * 137));
      const g = groundBelow(dim, add(spot, lift(2)), 8);
      if (g) bolt(dim, g);
    });
  }
}

function away(e, at) {
  const d = flat(sub(e.location, at));
  return len(d) > 0 ? d : { x: 0, y: 0, z: 1 };
}

function maxHealth(e) {
  try {
    return e.getComponent("minecraft:health")?.effectiveMax ?? 20;
  } catch {
    return 20;
  }
}

function boss(e) {
  try {
    return e.matches({ families: ["truepiece_boss"] }) || ["minecraft:ender_dragon", "minecraft:wither", "minecraft:warden", "minecraft:elder_guardian"].includes(e.typeId);
  } catch {
    return false;
  }
}

function curse(e, id, ticks, amplifier) {
  try {
    e.addEffect(id, ticks, { amplifier, showParticles: false });
  } catch {}
}

function crush(p, e, at, pw) {
  vfx(e.dimension, "hakihit", add(e.location, UP), { theme: TH, size: 1.0 });
  hurt(p, e, HAOSHOKU.dmg * pw, { push: { dir: away(e, at), h: 1.1, v: 0.3 } });
  if (!valid(e)) return;
  if (isPlayer(e)) {
    if (plvOf(e) >= plvOf(p)) return;
    curse(e, "slowness", HAOSHOKU.daze, 2);
    curse(e, "weakness", HAOSHOKU.daze, 1);
    curse(e, "darkness", HAOSHOKU.daze, 0);
  } else if (!boss(e) && maxHealth(e) <= HAOSHOKU.weak) {
    curse(e, "slowness", HAOSHOKU.faint, 9);
    curse(e, "weakness", HAOSHOKU.faint, 9);
  } else {
    curse(e, "slowness", HAOSHOKU.daze, 1);
    curse(e, "weakness", HAOSHOKU.daze, 0);
  }
}

function haoshoku(p, sid) {
  const dim = p.dimension;
  const pw = swordPower(sid);
  const at = p.location;
  act(p, sid, "haoshoku", 52);
  aura(p, 1.15, 46);
  gloom(dim, at, 40, 70);
  show(dim, "rocks", at, { size: 1.5, span: 1.7, life: 52 });
  vfx(dim, "hakicharge", chest(p), { theme: TH, size: 1.7 });
  sound(dim, "mob.warden.heartbeat", at, 2, 0.6);
  shake(dim, at, 0.2, 0.5, 24);
  later(HAOSHOKU.burst, () => {
    if (!valid(p) || p.dimension.id !== dim.id) return;
    const here = p.location;
    blink(dim, here, 30, RED);
    show(dim, "dome", here, { size: HAOSHOKU.radius / HAKI.dome.reach, life: HAKI.dome.life });
    vfx(dim, "hakiburst", chest(p), { theme: TH, size: 1.6 });
    sound(dim, "mob.warden.sonic_boom", here, 3, 0.55);
    sound(dim, "random.explode", here, 2, 0.5);
    sound(dim, "ambient.weather.thunder", here, 3, 0.7);
    shake(dim, here, 1.4, 1.1, 44);
    for (const [wait, size] of [[0, 5], [6, 5], [13, 4.4]]) {
      later(wait, () => {
        show(dim, "wave", here, { size, life: HAKI.wave.life });
        if (wait) sound(dim, "wind_charge.burst", here, 2, 0.5);
        if (wait) shake(dim, here, 0.7, 0.5, 34);
      });
    }
    for (const e of around(p, here, HAOSHOKU.radius, dim)) {
      later(Math.floor((dist(e.location, here) / HAOSHOKU.radius) * 7), () => valid(p) && valid(e) && crush(p, e, here, pw));
    }
    const turn = Math.random() * 360;
    for (let i = 0; i < HAOSHOKU.bolts; i++) {
      later(3 + i * 3, () => {
        const spot = add(here, rotY({ x: 0, y: 0, z: 5 + ((i * 7) % 13) }, turn + i * 137.5));
        const g = groundBelow(dim, add(spot, lift(4)), 14);
        if (g) bolt(dim, g);
      });
    }
    later(12, () => valid(p) && vfx(p.dimension, "hakicharge", chest(p), { theme: TH, size: 1.4 }));
    later(24, () => valid(p) && vfx(p.dimension, "hakihit", chest(p), { theme: TH, size: 1.8 }));
  });
}

function heaven(p, sid) {
  const dim = p.dimension;
  const pw = swordPower(sid);
  act(p, sid, "heaven", 44);
  aura(p, 1.0, 30);
  gloom(dim, p.location, 48, 90);
  vfx(dim, "hakicharge", chest(p), { theme: TH, size: 1.3 });
  sound(dim, "ambient.weather.thunder", p.location, 2, 0.6);
  noFall(p, 50);
  later(HEAVEN.sky, () => {
    if (!valid(p)) return;
    const dir = flat(p.getViewDirection());
    const over = add(p.location, mul(dir, 18));
    if (head(dim, p.getHeadLocation(), 40) < 40 || head(dim, add(over, lift(2)), 40) < 40) return;
    show(dim, "sky", add(over, lift(HAKI.sky.up)), { size: 1, yaw: yawOf(dir), life: HAKI.sky.life });
  });
  for (const t of [HEAVEN.up, HEAVEN.up + 5, HEAVEN.up + 10]) {
    later(t, () => {
      if (!valid(p) || p.dimension.id !== dim.id) return;
      const tip = add(p.location, lift(2.4));
      const size = Math.min(1, head(dim, tip, 26) / 26);
      if (size > 0.12) show(dim, "bolt", tip, { size: Math.max(0.25, size), yaw: Math.random() * 360, life: HAKI.bolt.life });
      vfx(dim, "hakihit", add(p.location, lift(3.6)), { theme: TH, size: 1.5 });
      sound(dim, "ambient.weather.lightning.impact", tip, 1.2, 0.7);
      shake(dim, tip, 0.5, 0.3, 24);
    });
  }
  later(HEAVEN.cut, () => {
    if (!valid(p) || p.dimension.id !== dim.id) return;
    const dir = flat(p.getViewDirection());
    const from = p.location;
    blink(dim, from, 40, GOLD, 0.04, 0.4);
    vfx(dim, "hakiburst", add(chest(p), mul(dir, 3)), { theme: TH, dir, size: 0.9 });
    show(dim, "wave", from, { size: 1.8, life: HAKI.wave.life });
    sound(dim, "mob.warden.sonic_boom", from, 3, 0.6);
    sound(dim, "random.explode", from, 2.5, 0.5);
    sound(dim, "item.trident.thunder", from, 2.5, 0.6);
    shake(dim, from, 1.5, 0.9, 48);
    const line = [];
    let floor = from.y;
    let laid = -1;
    great(p, dim, add(from, add(mul(dir, 1.2), lift(1.4))), dir, {
      size: HEAVEN.size, speed: HEAVEN.speed, range: HEAVEN.range, half: HEAVEN.half, tall: HEAVEN.tall, roll: 90, dmg: HEAVEN.dmg * pw,
      wake: (t, tip, _, gone) => {
        const seg = Math.floor((gone + 1) / HAKI.rend.len);
        if (seg > laid) {
          laid = seg;
          const mid = add(from, mul(dir, 3 + (seg + 0.5) * HAKI.rend.len));
          const g = groundBelow(dim, { x: mid.x, y: floor + 3, z: mid.z }, 8);
          if (g) {
            floor = g.y;
            line.push(g);
            show(dim, "rend", g, { yaw: yawOf(dir), life: HAKI.rend.life });
            vfx(dim, "hakiwake", add(g, UP), { theme: TH, size: 1.9 });
          }
        }
        if (t % 4 === 0) sound(dim, "random.explode", tip, 0.8, 0.9);
      },
      end: (tip) => {
        vfx(dim, "hakiend", tip, { theme: TH, size: 1.3 });
        sound(dim, "random.explode", tip, 2, 0.6);
      },
    });
    for (let i = 0; i < HEAVEN.bolts; i++) {
      later(14 + i * 4, () => {
        const spot = line[(i * 3) % Math.max(1, line.length)];
        if (!spot) return;
        const g = add(spot, rotY({ x: 0, y: 0, z: 1.6 }, i * 100));
        const at = groundBelow(dim, add(g, lift(2)), 6) ?? spot;
        bolt(dim, at, { size: 1 });
        shake(dim, at, 0.5, 0.3, 20);
        if (valid(p)) for (const e of around(p, at, HEAVEN.boltR, dim)) hurt(p, e, HEAVEN.boltDmg * pw, { push: { dir: away(e, at), h: 0.5, v: 0.3 } });
      });
    }
  });
}

system.runInterval(() => {
  const now = system.currentTick;
  for (const [id, until] of fogs) {
    if (now < until) continue;
    const p = world.getEntity(id);
    if (p) clearFog(p);
    else fogs.delete(id);
  }
}, 5);

world.afterEvents.playerSpawn.subscribe(({ player }) => {
  if (fogs.has(player.id) || pget(player, "haki_fog", false)) clearFog(player);
});

world.afterEvents.playerDimensionChange.subscribe(({ player }) => {
  if (fogs.has(player.id)) clearFog(player);
});

world.afterEvents.entityDie.subscribe(({ deadEntity }) => {
  if (isPlayer(deadEntity) && fogs.has(deadEntity.id)) clearFog(deadEntity);
});

world.afterEvents.playerLeave.subscribe(({ playerId }) => fogs.delete(playerId));

system.run(() => {
  for (const p of world.getAllPlayers()) if (pget(p, "haki_fog", false)) clearFog(p);
});

forge({
  gryphon_kamusari: {
    cd: 16,
    run: kamusari,
    info: "Gather Conqueror's Haki in the blade and let it go in one swing: a black and red crescent 12 blocks wide tears 40 blocks ahead, and bursts where it stops.",
  },
  gryphon_haoshoku: {
    cd: 24,
    run: haoshoku,
    info: "Your will bursts out 20 blocks around you under raining black lightning. Weak creatures collapse for 8 seconds, stronger foes and players of a lower level are left reeling.",
  },
  gryphon_heaven: {
    cd: 32,
    run: heaven,
    info: "Raise Gryphon and call the storm, then split the sky and the ground 34 blocks ahead with one cut. Black lightning rains along the wound.",
  },
});
