import { system } from "@minecraft/server";
import { add, around, dot, flat, hurt, isPlayer, knock, len, mul, noFall, rayBlock, rotY, say, sound, sub, task, valid } from "./core.js";
import { registerFruit } from "./fruits.js";
import { UP, aims, cone, killFx, look, pose, shake, spawnFx, yawOf } from "./kit.js";
import { QUAKE } from "./gura_data.js";
import { groundAt, vfx } from "./vfx.js";
import { watching } from "./cinematic.js";

const TH = "quake";
const RAD = Math.PI / 180;
const PUNCH = { hit: 7, reach: 9, cos: 0.5, dmg: 14, at: 2.6, size: 0.85, hold: 0.32 };
const CRACK = { hit: 7, range: 28, first: 2.6, step: 3.2, dmg: 17, blast: 4.5, hold: 0.35 };
const STOMP = { hit: 9, r: 10, dmg: 16, speed: 1.05, rings: [[6, 7], [9, 11]] };
const KABUTO = { hit: 10, reach: 6, cos: 0.55, dmg: 30, splash: 11, r: 3.6, daze: 60 };
const SHIMA = { grab: 5, pull: 14, slam: 30, r: 16, dmg: 11, slamDmg: 16, beat: 3, cell: 4.6 };
const KAISHIN = { hit: 14, wave: 18, ahead: 7, range: 42, speed: 0.75, size: 1.4, half: 14, tall: 10.5, dmg: 20, crash: 14, crashR: 8, climb: 3 };
const WORLD = { hit: 25, burst: 39, r: 22, dmg: 40, ahead: 8, size: 5, after: [51, 62, 73], afterDmg: 6, rings: [[8, 9], [13, 14], [18, 18]] };
const SOIL = [
  [/water/, "water"],
  [/snow|ice/, "snow"],
  [/end_|purpur|chorus/, "end"],
  [/nether|crimson|warped|soul|magma|basalt|blackstone|lava/, "nether"],
  [/sand|terracotta|clay/, "sand"],
  [/grass|dirt|podzol|mycelium|moss|mud|farmland|path|leaves|root/, "dirt"],
];

const STILL = { x: 0, y: 0, z: 0 };

const lift = (y) => ({ x: 0, y, z: 0 });
const chest = (e) => add(e.location, lift(1));
const pitchOf = (d) => -Math.asin(Math.max(-1, Math.min(1, d.y))) / RAD;
const sizeOf = (p) => aims.get(p.id)?.size ?? 1;

function alive(e) {
  try {
    return valid(e) && e.getComponent("minecraft:health").currentValue > 0;
  } catch {
    return false;
  }
}

function after(p, dim, delay, fn) {
  task((t) => {
    if (!alive(p) || p.dimension.id !== dim.id) return false;
    if (t < delay) return;
    fn();
    return false;
  }, delay + 2);
}

function away(e, at) {
  const d = flat(sub(e.location, at));
  return len(d) > 0 ? d : { x: 0, y: 0, z: 1 };
}

function rightOf(dir) {
  const d = flat(dir);
  return { x: -d.z, y: 0, z: d.x };
}

function local(p, r, h, f) {
  const d = flat(look(p));
  const k = sizeOf(p);
  return add(p.location, add(lift(h * k), add(mul(rightOf(d), r * k), mul(d, f * k))));
}

function set(e, key, value) {
  try {
    e.setProperty(`truepiece:${key}`, value);
  } catch {}
}

function show(dim, kind, at, o = {}) {
  const e = spawnFx(dim, `truepiece:gura_${kind}`, at, o.size ?? 1);
  if (!e) return undefined;
  for (const key of ["pitch", "roll", "span", "soil"]) if (o[key] !== undefined) set(e, key, o[key]);
  try {
    e.teleport(at, { rotation: { x: 0, y: o.yaw ?? 0 } });
  } catch {}
  if (o.life) system.runTimeout(() => killFx(e), o.life);
  return e;
}

function crack(dim, at, dir, size, hold, roll = Math.random() * 360 - 180) {
  return show(dim, "crack", at, { size, roll, span: hold, yaw: yawOf(dir), pitch: pitchOf(dir), life: Math.round(hold * 20) + QUAKE.crack.gone });
}

function floorOf(dim, at, depth = 8) {
  const y = groundAt(dim, at, depth);
  if (y === undefined) return undefined;
  let kind = "stone";
  try {
    const id = dim.getBlock({ x: at.x, y: y - 0.1, z: at.z })?.typeId ?? "";
    kind = SOIL.find(([re]) => re.test(id))?.[1] ?? "stone";
  } catch {}
  return { at: { x: at.x, y, z: at.z }, soil: QUAKE.soils.indexOf(kind) };
}

function plate(dim, near, yaw, size) {
  const g = floorOf(dim, add(near, lift(4)), 9);
  if (g) show(dim, "slab", g.at, { size, soil: g.soil, yaw, life: QUAKE.slab.life });
  return g;
}

function crater(dim, at, size) {
  const g = floorOf(dim, add(at, lift(1)), 6);
  if (g) show(dim, "ground", g.at, { size, soil: g.soil, yaw: Math.random() * 360, life: QUAKE.ground.life });
  return g;
}

function ringOfPlates(dim, at, r, n, size) {
  const turn = Math.random() * 360;
  for (let i = 0; i < n; i++) {
    const out = rotY({ x: 0, y: 0, z: 1 }, turn + (i / n) * 360);
    plate(dim, add(at, mul(out, r)), yawOf(out), size);
  }
}

function orb(p, dim, name, until, size, sides = [1], from = 0) {
  const path = QUAKE.fists[name];
  const balls = sides.map((side) => ({ side, e: show(dim, "sphere", p.location, { size, span: 30 }) }));
  task((t) => {
    const here = alive(p) && p.dimension.id === dim.id;
    if (t >= until || !here) {
      for (const { e } of balls) {
        if (!valid(e)) continue;
        set(e, "span", Math.min(30, (t + 1) / 20));
        system.runTimeout(() => killFx(e), QUAKE.sphere.gone);
      }
      return false;
    }
    const row = path[Math.min(path.length - 1, from + t + 1)];
    for (const { side, e } of balls) {
      const [r, h, f] = side > 0 ? row.slice(0, 3) : row.slice(3);
      try {
        e.teleport(local(p, r, h, f));
      } catch {}
    }
  }, until + 4);
}

function sway(dim, at, power, secs, r) {
  for (const q of dim.getPlayers({ location: at, maxDistance: r })) {
    try {
      q.runCommand(`camerashake add @s ${power.toFixed(2)} ${secs} rotational`);
    } catch {}
  }
}

function blink(dim, at, r, hold, out) {
  for (const q of dim.getPlayers({ location: at, maxDistance: r })) {
    if (watching(q)) continue;
    try {
      q.camera.fade({ fadeColor: { red: 0.94, green: 0.98, blue: 1 }, fadeTime: { fadeInTime: 0, holdTime: hold, fadeOutTime: out } });
    } catch {}
  }
}

function boom(dim, at, k = 1) {
  sound(dim, "random.explode", at, 1.2 * k, 0.75);
  sound(dim, "random.glass", at, 1.4 * k, 0.6);
  sound(dim, "mob.warden.sonic_boom", at, 0.7 * k, 1.3);
}

function hum(dim, at, k = 1) {
  sound(dim, "mob.warden.heartbeat", at, 1.2 * k, 1.4);
  sound(dim, "beacon.power", at, 0.7 * k, 0.5);
}

function strike(p, e, dmg, push) {
  const at = chest(e);
  const dim = e.dimension;
  if (hurt(p, e, dmg, push ? { push } : {})) vfx(dim, "quakehit", at, { theme: TH, size: 0.9 });
}

function punch(p, c) {
  const dim = p.dimension;
  pose(p, "gura_punch");
  orb(p, dim, "gura_punch", PUNCH.hit, 0.42);
  hum(dim, p.location);
  after(p, dim, PUNCH.hit, () => {
    const dir = look(p);
    const eye = p.getHeadLocation();
    const wall = rayBlock(dim, eye, dir, PUNCH.at + 0.4);
    const at = add(add(eye, mul(dir, wall ? Math.max(0.6, wall.dist - 0.2) : PUNCH.at)), lift(-0.15));
    crack(dim, at, dir, PUNCH.size, PUNCH.hold);
    vfx(dim, "quakepunch", add(at, mul(dir, 0.4)), { theme: TH, dir });
    boom(dim, at);
    shake(dim, at, 0.7, 0.4, 18);
    for (let i = 1; i <= 3 && !wall; i++) {
      after(p, dim, i, () => {
        const spot = add(eye, mul(dir, PUNCH.at + i * 2));
        vfx(dim, "quakewake", spot, { theme: TH, size: 0.7 + i * 0.15, depth: 4 });
      });
    }
    for (const e of cone(p, eye, dir, PUNCH.reach, PUNCH.cos)) strike(p, e, PUNCH.dmg * c.pow, { dir: flat(dir), h: 2.6, v: 0.5 });
  });
}

function nearestOn(p, from, dir, reach, r, dim) {
  let best;
  for (const e of around(p, add(from, mul(dir, reach / 2)), reach / 2 + r + 1, dim)) {
    const to = sub(chest(e), from);
    const t = dot(to, dir);
    if (t < 0.5 || t > reach || len(sub(to, mul(dir, t))) > r) continue;
    if (best === undefined || t < best) best = t;
  }
  return best;
}

function airCrack(p, c) {
  const dim = p.dimension;
  pose(p, "gura_crack");
  orb(p, dim, "gura_crack", CRACK.hit, 0.42);
  hum(dim, p.location);
  after(p, dim, CRACK.hit, () => {
    const dir = look(p);
    const eye = add(p.getHeadLocation(), lift(-0.2));
    const wall = rayBlock(dim, eye, dir, CRACK.range);
    const foe = nearestOn(p, eye, dir, wall?.dist ?? CRACK.range, 1.9, dim);
    const end = foe ?? (wall ? wall.dist - 0.3 : CRACK.range);
    boom(dim, eye, 0.7);
    vfx(dim, "quakehit", local(p, 0.9, 1.3, 0), { theme: TH, size: 1.2 });
    const steps = Math.max(0, Math.floor((end - CRACK.first) / CRACK.step));
    for (let i = 0; i <= steps; i++) {
      const at = add(eye, mul(dir, Math.min(end, CRACK.first + i * CRACK.step)));
      after(p, dim, i, () => {
        crack(dim, at, dir, 0.5 + i * 0.1, CRACK.hold);
        sound(dim, "random.glass", at, 0.8, 0.8 + i * 0.05);
        vfx(dim, "quakewake", at, { theme: TH, size: 0.8, depth: 3 });
      });
    }
    after(p, dim, steps + 1, () => {
      const at = add(eye, mul(dir, end));
      crack(dim, at, dir, 1.5, 0.2);
      show(dim, "dome", add(at, lift(-0.8)), { size: 1.1, life: QUAKE.dome.life });
      vfx(dim, "quakeburst", at, { theme: TH, size: 0.7 });
      boom(dim, at);
      shake(dim, at, 0.7, 0.4, 18);
      for (const e of around(p, at, CRACK.blast, dim)) strike(p, e, CRACK.dmg * c.pow, { dir: flat(dir), h: 1.7, v: 0.45 });
    });
  });
}

function stomp(p, c) {
  const dim = p.dimension;
  if (!floorOf(dim, p.location, 6)) {
    say(p, "§6You need ground under you to break it");
    return false;
  }
  pose(p, "gura_stomp");
  orb(p, dim, "gura_stomp", STOMP.hit, 0.45);
  hum(dim, p.location);
  after(p, dim, STOMP.hit, () => {
    const g = crater(dim, p.location, 1);
    const at = g?.at ?? p.location;
    show(dim, "dome", at, { size: 2.2, life: QUAKE.dome.life });
    vfx(dim, "quakeslam", at, { theme: TH, size: 1.1 });
    boom(dim, at, 1.3);
    shake(dim, at, 1, 0.8, 26);
    noFall(p, 30);
    for (const [r, n] of STOMP.rings) after(p, dim, Math.round(r / STOMP.speed), () => ringOfPlates(dim, at, r, n, 0.55));
    for (const e of around(p, at, STOMP.r, dim)) {
      const d = len(sub(e.location, at));
      after(p, dim, Math.round(d / STOMP.speed), () => valid(e) && strike(p, e, STOMP.dmg * c.pow * (1 - 0.4 * (d / STOMP.r)), { dir: away(e, at), h: 0.9, v: 0.75 }));
    }
  });
}

function kabuto(p, c) {
  const dim = p.dimension;
  const eye = p.getHeadLocation();
  const dir = look(p);
  const foe = cone(p, eye, dir, KABUTO.reach, KABUTO.cos).sort((a, b) => len(sub(a.location, p.location)) - len(sub(b.location, p.location)))[0];
  if (!foe) {
    say(p, "§6No foe within reach");
    return false;
  }
  pose(p, "gura_kabuto");
  orb(p, dim, "gura_kabuto", KABUTO.hit, 0.55);
  hum(dim, p.location, 1.2);
  let spot = foe.location;
  after(p, dim, 5, () => {
    if (valid(foe)) spot = foe.location;
    const way = sub(spot, p.location);
    if (len(way) > 2.2) knock(p, flat(way), Math.min(1.5, (len(way) - 1.7) / 4.4), 0.12);
  });
  after(p, dim, KABUTO.hit, () => {
    knock(p, STILL, 0, 0);
    if (valid(foe) && len(sub(foe.location, p.location)) < KABUTO.reach + 3) spot = foe.location;
    const top = add(spot, lift(1.7));
    crack(dim, top, { x: 0, y: -1, z: 0 }, 1.1, 0.4);
    crack(dim, add(spot, lift(1.1)), flat(sub(spot, p.location)), 0.8, 0.3);
    crater(dim, spot, 0.75);
    show(dim, "dome", spot, { size: 1.2, life: QUAKE.dome.life });
    vfx(dim, "quakeslam", add(spot, lift(0.5)), { theme: TH, size: 0.9 });
    vfx(dim, "quakehit", top, { theme: TH, size: 1.8 });
    boom(dim, spot, 1.2);
    shake(dim, spot, 0.95, 0.5, 20);
    for (const e of around(p, spot, KABUTO.r, dim)) {
      const main = e.id === foe.id;
      strike(p, e, (main ? KABUTO.dmg : KABUTO.splash) * c.pow, main ? { dir: STILL, h: 0, v: -0.6 } : { dir: away(e, spot), h: 1.1, v: 0.4 });
      if (main && valid(e)) {
        try {
          e.addEffect("slowness", KABUTO.daze, { amplifier: 3, showParticles: false });
          e.addEffect("weakness", KABUTO.daze, { amplifier: 0, showParticles: false });
        } catch {}
      }
    }
  });
}

function shima(p, c) {
  const dim = p.dimension;
  if (!floorOf(dim, p.location, 6)) {
    say(p, "§6You need ground under you to tilt it");
    return false;
  }
  pose(p, "gura_shima");
  hum(dim, p.location, 1.3);
  const ahead = flat(look(p));
  const side = mul(rightOf(ahead), -1);
  const at = p.location;
  after(p, dim, SHIMA.grab, () => {
    orb(p, dim, "gura_shima", SHIMA.slam - SHIMA.grab, 0.32, [1, -1], SHIMA.grab);
    for (const k of [1, -1]) {
      const grip = local(p, 0.95 * k, 1.35, 1.1);
      crack(dim, grip, ahead, 0.42, 0.55);
      vfx(dim, "quakehit", grip, { theme: TH, size: 0.7 });
    }
    sound(dim, "random.glass", at, 1.2, 0.5);
    shake(dim, at, 0.3, 0.5, 20);
  });
  after(p, dim, SHIMA.pull, () => {
    sway(dim, at, 0.9, 1.3, SHIMA.r + 8);
    shake(dim, at, 0.8, 1.4, SHIMA.r + 12);
    sound(dim, "random.explode", at, 2, 0.5);
    sound(dim, "ambient.weather.thunder", at, 1.5, 0.5);
    const n = Math.ceil(SHIMA.r / SHIMA.cell);
    for (let i = -n; i <= n; i++) {
      after(p, dim, (i + n) * SHIMA.beat, () => {
        for (let j = -n; j <= n; j++) {
          const spot = add(at, add(mul(side, i * SHIMA.cell), mul(ahead, j * SHIMA.cell + (i % 2 ? SHIMA.cell / 2 : 0))));
          const d = len(flatOff(spot, at));
          if (d > SHIMA.r || d < 3.4) continue;
          const g = plate(dim, spot, yawOf(side), 0.95);
          if (g && (i + j) % 3 === 0) vfx(dim, "quakewake", add(g.at, UP), { theme: TH, size: 1.1 });
        }
        sound(dim, "random.explode", add(at, mul(side, i * SHIMA.cell)), 0.8, 0.8);
      });
    }
    for (const e of around(p, at, SHIMA.r, dim)) {
      const row = dot(sub(e.location, at), side) / SHIMA.cell + n;
      after(p, dim, Math.max(0, Math.round(row * SHIMA.beat)), () => valid(e) && strike(p, e, SHIMA.dmg * c.pow, { dir: side, h: 2.2, v: 0.65 }));
    }
  });
  after(p, dim, SHIMA.slam + 6, () => {
    sway(dim, at, 0.7, 0.6, SHIMA.r + 8);
    crater(dim, add(at, mul(ahead, 6)), 1.2);
    show(dim, "dome", at, { size: 3.4, life: QUAKE.dome.life });
    vfx(dim, "quakeslam", add(at, mul(ahead, 6)), { theme: TH, size: 1.3 });
    boom(dim, at, 1.5);
    shake(dim, at, 1.2, 0.8, SHIMA.r + 14);
    for (const e of around(p, at, SHIMA.r + 5, dim)) strike(p, e, SHIMA.slamDmg * c.pow, { dir: mul(side, -1), h: 1.6, v: -0.4 });
  });
}

function flatOff(a, b) {
  return { x: a.x - b.x, y: 0, z: a.z - b.z };
}

function tide(p, c, dim, dir) {
  const side = rightOf(dir);
  const first = add(p.location, mul(dir, KAISHIN.ahead));
  const start = floorOf(dim, add(first, lift(3)), 9);
  if (!start || (rayBlock(dim, add(p.location, lift(1.4)), dir, KAISHIN.ahead + 1) && rayBlock(dim, add(p.location, lift(6)), dir, KAISHIN.ahead + 1))) return;
  let pos = start.at;
  let gone = 0;
  const yaw = yawOf(dir);
  const front = QUAKE.wave.front * KAISHIN.size;
  const e = show(dim, "wave", pos, { size: KAISHIN.size, span: 30, yaw });
  const swept = new Map();
  for (const k of [-1, 1]) vfx(dim, "quakesplash", add(pos, mul(side, k * KAISHIN.half * 0.8)), { theme: TH, size: 1.6 });
  sound(dim, "random.splash", pos, 2, 0.5);
  task((t) => {
    if (!alive(p) || p.dimension.id !== dim.id) {
      crash(undefined, 0, dim, pos, side, e, t);
      return false;
    }
    const next = add(pos, mul(dir, KAISHIN.speed));
    const low = rayBlock(dim, add(pos, lift(1.4)), dir, front + KAISHIN.speed);
    const high = rayBlock(dim, add(pos, lift(6)), dir, front + KAISHIN.speed);
    const g = groundAt(dim, add(next, lift(KAISHIN.climb)), KAISHIN.climb + 6);
    if ((low && high) || gone >= KAISHIN.range) {
      crash(p, KAISHIN.crash * c.pow, dim, add(pos, mul(dir, 2)), side, e, t);
      return false;
    }
    const y = g === undefined ? pos.y - 0.3 : pos.y + Math.max(-0.5, Math.min(0.5, g - pos.y));
    pos = { x: next.x, y, z: next.z };
    gone += KAISHIN.speed;
    try {
      e?.teleport(pos, { rotation: { x: 0, y: yaw } });
    } catch {}
    for (const v of around(p, add(pos, lift(2)), KAISHIN.half + 6, dim)) {
      const rel = sub(v.location, pos);
      const f = dot(rel, dir);
      if (Math.abs(dot(rel, side)) > KAISHIN.half || f < -2.5 || f > front + 1 || rel.y > KAISHIN.tall || rel.y < -3) continue;
      const last = swept.get(v.id);
      if (last === undefined) {
        swept.set(v.id, t);
        strike(p, v, KAISHIN.dmg * c.pow, { dir, h: 2.6, v: 0.5 });
      } else if (t - last >= 5) {
        swept.set(v.id, t);
        knock(v, dir, 2.4, 0.25);
      }
    }
    if (t % 2 === 0) {
      const k = ((t / 2) % 5) - 2;
      vfx(dim, "quakefoam", add(add(pos, mul(dir, front * 0.8)), add(mul(side, k * 5.6), lift(0.4))), { theme: TH, size: 1.4 });
      vfx(dim, "quakefoam", add(add(pos, mul(dir, 2)), add(mul(side, -k * 4), lift(9.8))), { theme: TH, size: 1.1 });
    }
    if (t % 6 === 0) {
      sound(dim, "random.splash", pos, 1.8, 0.45);
      shake(dim, pos, 0.5, 0.4, 24);
    }
  }, KAISHIN.range / KAISHIN.speed + 10);
}

function crash(p, dmg, dim, at, side, e, t) {
  if (valid(e)) {
    set(e, "span", Math.min(30, (t + 1) / 20));
    system.runTimeout(() => killFx(e), QUAKE.wave.gone);
  }
  for (const k of [-9, 0, 9]) vfx(dim, "quakesplash", add(at, add(mul(side, k), lift(1))), { theme: TH, size: 2 });
  sound(dim, "random.splash", at, 3, 0.35);
  sound(dim, "random.explode", at, 1.4, 0.6);
  shake(dim, at, 0.9, 0.6, 28);
  if (p) for (const v of around(p, at, KAISHIN.crashR, dim)) strike(p, v, dmg, { dir: away(v, at), h: 1.2, v: 0.5 });
}

function kaishin(p, c) {
  const dim = p.dimension;
  pose(p, "gura_kaishin");
  orb(p, dim, "gura_kaishin", KAISHIN.hit, 0.36, [1, -1]);
  hum(dim, p.location, 1.5);
  vfx(dim, "quakecharge", chest(p), { theme: TH, size: 1.1 });
  after(p, dim, KAISHIN.hit, () => {
    const dir = flat(look(p));
    const side = rightOf(dir);
    for (const k of [1, -1]) {
      const at = local(p, 2 * k, 1.5, 0);
      const out = mul(side, k);
      crack(dim, at, out, 1.35, 1);
      crack(dim, add(at, mul(out, 2.4)), out, 0.8, 0.8);
      vfx(dim, "quakepunch", at, { theme: TH, dir: out, size: 1.3 });
    }
    show(dim, "dome", p.location, { size: 1.9, life: QUAKE.dome.life });
    vfx(dim, "quakeslam", p.location, { theme: TH, size: 0.9 });
    boom(dim, p.location, 1.6);
    shake(dim, p.location, 1.1, 0.8, 32);
    after(p, dim, KAISHIN.wave - KAISHIN.hit, () => tide(p, c, dim, dir));
  });
}

function shatter(p, c, dim, at) {
  blink(dim, at, 48, 0.06, 0.4);
  show(dim, "dome", at, { size: WORLD.r / QUAKE.dome.reach, life: QUAKE.dome.life });
  crater(dim, at, 2.4);
  vfx(dim, "quakeburst", add(at, UP), { theme: TH, size: 1.9 });
  vfx(dim, "quakeslam", at, { theme: TH, size: 1.25 });
  boom(dim, at, 2.5);
  sound(dim, "ambient.weather.thunder", at, 3, 0.5);
  shake(dim, at, 1.7, 1.4, 52);
  sway(dim, at, 0.7, 1.2, 40);
  for (const [r, n] of WORLD.rings) after(p, dim, Math.round(r / 1.6), () => ringOfPlates(dim, at, r, n, 0.95));
  for (let i = 0; i < 7; i++) {
    after(p, dim, 2 + i * 2, () => {
      const spot = add(at, add(rotY({ x: 0, y: 0, z: 4 + ((i * 5) % 11) }, i * 137), lift(4 + ((i * 3) % 7))));
      vfx(dim, "quakehit", spot, { theme: TH, size: 2 });
      sound(dim, "random.glass", spot, 1.4, 0.6 + i * 0.07);
    });
  }
  for (const e of around(p, at, WORLD.r, dim)) {
    const d = len(sub(e.location, at));
    after(p, dim, Math.round(d / 3), () => {
      if (!valid(e)) return;
      strike(p, e, WORLD.dmg * c.pow * (1 - 0.45 * (d / WORLD.r)), { dir: away(e, p.location), h: 2.6, v: 0.85 });
      if (!valid(e)) return;
      try {
        e.addEffect("slowness", 80, { amplifier: 1, showParticles: false });
      } catch {}
    });
  }
}

function world(p, c) {
  const dim = p.dimension;
  pose(p, "gura_world");
  orb(p, dim, "gura_world", WORLD.hit, 0.6);
  for (const t of [0, 9, 17]) {
    after(p, dim, t, () => {
      hum(dim, p.location, 1.4 + t * 0.05);
      vfx(dim, "quakecharge", local(p, 0.2, 1, -0.4), { theme: TH, size: 1 + t * 0.05 });
      shake(dim, p.location, 0.25 + t * 0.02, 0.6, 26);
    });
  }
  after(p, dim, WORLD.hit, () => {
    const dir = look(p);
    const eye = p.getHeadLocation();
    const wall = rayBlock(dim, eye, dir, WORLD.ahead + 4);
    const far = wall ? Math.max(1.6, wall.dist - 0.5) : WORLD.ahead;
    const at = add(eye, mul(dir, far));
    const size = Math.max(1.4, WORLD.size * (far / WORLD.ahead));
    const hold = (WORLD.burst - WORLD.hit) / 20;
    crack(dim, at, dir, size, hold, 0);
    crack(dim, add(eye, mul(dir, Math.min(2.6, far))), dir, 0.9, hold);
    vfx(dim, "quakepunch", add(eye, mul(dir, Math.min(far, 4))), { theme: TH, dir, size: 1.5 });
    boom(dim, eye, 2);
    shake(dim, eye, 1.2, 0.35, 44);
    for (let i = 0; i < 6; i++) {
      after(p, dim, 2 + i * 2, () => {
        const turn = rotY(flat(dir), (i % 2 ? 1 : -1) * (32 + i * 13));
        const spot = add(add(eye, mul(turn, far * 0.9)), lift(((i * 5) % 7) - 1));
        crack(dim, spot, turn, size * (0.3 + (i % 3) * 0.1), hold - (2 + i * 2) / 20);
        sound(dim, "random.glass", spot, 1.6, 0.5 + i * 0.08);
      });
    }
    const ground = floorOf(dim, at, 14)?.at ?? at;
    after(p, dim, WORLD.burst - WORLD.hit, () => shatter(p, c, dim, ground));
    for (const t of WORLD.after) {
      after(p, dim, t - WORLD.hit, () => {
        shake(dim, ground, 0.6, 0.5, 40);
        sound(dim, "random.explode", ground, 1.6, 0.5);
        ringOfPlates(dim, ground, 4 + ((t * 7) % 12), 7, 0.8);
        for (const e of around(p, ground, WORLD.r, dim)) strike(p, e, WORLD.afterDmg * c.pow, { dir: away(e, ground), h: 0.3, v: 0.45 });
      });
    }
  });
}

registerFruit({
  id: "gura",
  item: "truepiece:fruit_gura",
  title: "§fGura Gura no Mi",
  kind: "Paramecia",
  lore: "The Tremor-Tremor Fruit. Your fists carry earthquakes: a blow cracks the air itself like glass. Split the sky, tear up the ground, tilt the land under your foes and call a tidal wave with nothing but your hands.",
  forms: {},
  onEat(p) {
    const dim = p.dimension;
    sound(dim, "random.glass", p.location, 1.4, 0.6);
    sound(dim, "random.explode", p.location, 0.8, 0.7);
    crack(dim, add(p.location, add(lift(1.3), mul(flat(look(p)), 1.6))), look(p), 0.7, 0.5);
    vfx(dim, "quakeburst", chest(p), { theme: TH, size: 0.7 });
    shake(dim, p.location, 0.8, 0.8, 20);
  },
  moves: {
    gura_punch: { name: "§fGekishin", lv: 1, cd: 6, run: punch, info: "Wrap a quake around your fist and punch: the air cracks like glass and the shock throws back everything up to 9 blocks ahead." },
    gura_crack: { name: "§bAir Crack", lv: 1, cd: 8, run: airCrack, info: "Strike the air beside you. The crack races up to 28 blocks along your look, until it meets a foe or a wall, and bursts there." },
    gura_stomp: { name: "§6Ground Breaker", lv: 10, cd: 12, run: stomp, info: "Drive your fist into the ground. It breaks up in waves around you and tosses every foe within 10 blocks." },
    gura_kabuto: { name: "§eKabutowari", lv: 20, cd: 14, run: kabuto, info: "Leap at a foe within 6 blocks and smash a quake down on its head: heavy damage, and it is left dazed." },
    gura_shima: { name: "§3Shima Yurashi", lv: 35, cd: 22, run: shima, info: "Grab the air with both hands and pull: the land heaves like a sea, throws foes within 16 blocks aside, then slams them down." },
    gura_kaishin: { name: "§9Kaishin", lv: 50, cd: 30, run: kaishin, info: "Strike both sides of the air. A tidal wave 28 blocks wide rises and sweeps foes up to 40 blocks away before it crashes." },
    gura_world: { name: "§fWorld Shatter", lv: 75, cd: 45, run: world, info: "Gather everything in one punch. The sky ahead cracks, holds its breath and shatters, and the ground within 22 blocks is torn apart." },
  },
});
