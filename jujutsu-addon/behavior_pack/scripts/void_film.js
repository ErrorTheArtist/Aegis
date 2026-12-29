import { EasingType } from "@minecraft/server";
import { AT, CODES, FADES, LONG, PLACES, POSES, SCORE, SETS, SHOTS } from "./film_data.js";
import { add, alive, dist, ground, mul, place, players, rand, task, up } from "./core.js";
import { clearView, release, seize, show, watching } from "./film.js";
import { spare, unspare } from "./traits.js";
import { WHITE, clearFog, fog, fx, gone, model } from "./vfx.js";
import { BLUE, SPACE, knowing } from "./limitless_vfx.js";

const SLACK = 600;
const FREE = 20;
const FOLD = 5;
const PAUSE = 30;
const LIFE = 240;
const POSE = "animation.jujutsu.player.";
const CONTROL = { controller: "jujutsu_pose", blendOutTime: 0.15 };
const ICE = [0.42, 0.78, 1.0];
const HALL = 40;

function strike(p, name) {
  try {
    p.playAnimation(POSE + name, CONTROL);
  } catch {}
}

function darken(v, [red, green, blue], [fadeInTime, holdTime, fadeOutTime]) {
  try {
    v.p.camera.fade({ fadeColor: { red, green, blue }, fadeTime: { fadeInTime, holdTime, fadeOutTime } });
  } catch {}
}

function bystand(c, id, at, volume, pitch) {
  for (const o of players(c.dim, at, HALL)) {
    if (watching(o)) continue;
    try {
      o.playSound(`jujutsu.fx.${id}`, { location: at, volume, pitch });
    } catch {}
  }
}

const near = (c, spot) => place(c.at, c.set.yaw, [spot[0], spot[1] * c.set.side, spot[2]]);
const sky = (c, spot, where = "sky") => place(c.sky, c.yaw, PLACES[where].map((n, i) => n + spot[i]));

function points(c, v, s) {
  if (s.in === "ground") {
    const look = near(c, s.look);
    return [clearView(c.dim, near(c, s.at), look), look];
  }
  if (s.in !== "own") return [sky(c, s.at, s.in), sky(c, s.look, s.in)];
  const cam = place(v.p.location, v.p.getRotation().y, s.at);
  const look = place(v.p.location, v.p.getRotation().y, s.look);
  return [cam, s.secs ? add(cam, mul(v.p.getViewDirection(), dist(cam, look))) : look];
}

function roll(c) {
  while (c.shot < SHOTS.length && SHOTS[c.shot].t <= c.T) {
    const s = SHOTS[c.shot++];
    for (const v of c.seats.values()) v.reel = s.secs ? [...v.reel, s] : [s];
  }
  for (const v of c.seats.values()) {
    const s = v.leaving === undefined && v.reel.shift();
    if (!s || (s.in !== "ground" && s.in !== "own" && !c.sky)) continue;
    const [location, facingLocation] = points(c, v, s);
    const late = Math.max(0, (c.T - s.t) / 20);
    const ease = s.secs ? { easeOptions: { easeTime: Math.max(0.1, s.secs - late), easeType: EasingType[s.ease ?? "Linear"] } } : {};
    try {
      v.p.camera.setCamera("minecraft:free", { location, facingLocation, ...ease });
    } catch {}
  }
}

function once(c, list, name, f) {
  c.marks[name] ??= 0;
  while (c.marks[name] < list.length && (list[c.marks[name]].t ?? list[c.marks[name]][0]) <= c.T) f(list[c.marks[name]++]);
}

function every(c, a, b, n, f) {
  if (c.T >= a && c.T < b && Math.floor((c.T - a) / n) !== Math.floor((c.was - a) / n)) f((c.T - a) / (b - a));
}

const hit = (c, t) => c.T >= t && c.was < t;

function floorLight(c) {
  const { dim, at } = c;
  const g = c.floor;
  const brow = (r) => near(c, [0.25, r, 1.64]);
  if (hit(c, 1)) bystand(c, "omen", at, 1.4, 1.3);
  if (hit(c, AT.veil)) bystand(c, "hush", at, 0.8, 1.3);
  every(c, 6, AT.ignite, 9, () => fx(dim, "mote", at, SPACE, { count: 6, time: 0.4, size: 2.4, speed: 0.7 }));
  if (hit(c, AT.ignite)) {
    for (const r of [-0.12, 0.12]) fx(dim, "flare", brow(r), ICE, { size: 0.34, life: 0.5 }, true);
    if (g) fx(dim, "ripple", up(g, 0.1), BLUE, { size: 5, life: 0.7 }, true);
    fx(dim, "wind", up(at, 0.2), SPACE, { count: 16, size: 1.6, speed: 7 });
    bystand(c, "open", at, 1.4, 0.8);
  }
  every(c, AT.ignite + 4, AT.sign - 6, 4, () => {
    for (const r of [-0.12, 0.12]) fx(dim, "flare", brow(r), ICE, { size: 0.26, life: 0.3 });
  });
  every(c, AT.ignite + 8, AT.dark, 5, (k) => {
    fx(dim, "swirl", up(at, 0.05), BLUE, { count: 7, time: 0.25, size: 1.2 + k, height: 2.4 });
    if (g) fx(dim, "pool", up(g, 0.1), BLUE, { size: 1.4 + 3 * k, life: 0.6 });
  });
  const hand = near(c, [0.36, -0.06, 1.52]);
  if (hit(c, AT.sign)) {
    fx(dim, "halo", hand, SPACE, { size: 0.7, life: 0.4 }, true);
    fx(dim, "flare", hand, ICE, { size: 0.9, life: 0.4 }, true);
    if (g) fx(dim, "ripple", up(g, 0.12), SPACE, { size: 8, life: 0.8 }, true);
    bystand(c, "merge", at, 1.4, 0.7);
  }
  if (hit(c, AT.sign + 3)) fx(dim, "oath_domain", near(c, [-0.5, 2.15, 1.75]), WHITE, { size: 1.85, life: 1.4 }, true);
  every(c, AT.sign + 6, AT.dark, 3, (k) => {
    fx(dim, "gather", hand, SPACE, { count: 7, time: 0.12, size: 0.8 + 1.6 * k });
    fx(dim, "bolt", up(at, 1), ICE, { count: 2, time: 0.1, size: 1.4 + k });
  });
  if (hit(c, AT.press)) {
    fx(dim, "flare", hand, WHITE, { size: 3.2, life: 0.35 }, true);
    bystand(c, "judge", at, 1.4, 1.5);
  }
}

function skyLight(c) {
  const { dim } = c;
  const spot = c.sky;
  if (hit(c, AT.drop)) {
    fx(dim, "ripple", up(spot, 0.1), SPACE, { size: 14, life: 1.5 }, true);
    fx(dim, "halo", sky(c, [0, 0, 1.5]), SPACE, { size: 3, life: 0.5 }, true);
    tremble(c, 0.5, 0.7);
  }
  if (hit(c, AT.drop + 8)) fx(dim, "ripple", up(spot, 0.1), BLUE, { size: 22, life: 1.8 }, true);
  if (hit(c, AT.name)) fx(dim, "oath_void", sky(c, [3.2, 7.4, 3.9]), WHITE, { size: 4.4, life: 3 }, true);
  every(c, AT.drop, LONG, 14, () => fx(dim, "mote", spot, SPACE, { count: 10, time: 0.6, size: 7, speed: 0.8 }));
  const brow = (r) => sky(c, [0.27, r, 1.86]);
  every(c, AT.face, AT.hole, 4, () => {
    for (const r of [-0.12, 0.12]) fx(dim, "flare", brow(r), ICE, { size: 0.24, life: 0.3 });
  });
  if (hit(c, AT.flood)) {
    fx(dim, "ripple", up(spot, 0.1), ICE, { size: 16, life: 1.2 }, true);
    tremble(c, 0.35, 0.5);
  }
  every(c, AT.flood, AT.pale, 7, (k) => fx(dim, "wind", sky(c, [rand(2, 7), rand(-4, 4), rand(0.5, 3)]), SPACE, { count: 5 + 8 * k, size: 2, speed: 5 }));
  if (hit(c, AT.reign)) knowing(dim, spot, 9);
  if (hit(c, AT.lower)) fx(dim, "ripple", up(spot, 0.1), SPACE, { size: 9, life: 1.2 }, true);
}

function tremble(c, intensity, duration) {
  for (const { p } of c.seats.values()) {
    try {
      p.camera.addShake({ intensity, duration, type: "Positional" });
    } catch {}
  }
}

function sit(c, p) {
  seize(p, { yaw: p === c.p ? c.set.yaw : undefined, code: "b", sneak: true });
  spare(p, LONG + SLACK);
  c.seats.set(p.id, { p, reel: [], held: p.isSneaking, leaving: undefined });
  fog(p, "gojo", (AT.lift + 10) / 20);
  try {
    p.stopMusic();
  } catch {}
  try {
    p.playSound(SCORE, { volume: 1, pitch: 1 });
  } catch {}
}

function leave(c, v, early) {
  c.seats.delete(v.p.id);
  unspare(v.p.id);
  if (!v.p.isValid) return;
  release(v.p);
  if (!early) return;
  try {
    v.p.runCommand(`stopsound @s ${SCORE}`);
  } catch {}
}

function exits(c) {
  for (const v of [...c.seats.values()]) {
    if (!v.p.isValid || !alive(v.p) || v.p.dimension.id !== c.dim.id) {
      leave(c, v, true);
      continue;
    }
    if (v.leaving !== undefined) {
      if (--v.leaving <= 0 && v.p !== c.p) leave(c, v, true);
      continue;
    }
    const sneak = v.p.isSneaking;
    if (sneak && !v.held && c.T >= FREE) {
      const all = v.p === c.p ? [...c.seats.values()] : [v];
      for (const o of all) {
        darken(o, [0, 0, 0], [0.15, 0.3, 0.5]);
        o.leaving = FOLD;
      }
    }
    v.held = sneak;
  }
}

function lift(c) {
  if (c.sky) return;
  c.sky = c.rise();
  for (const { p } of c.seats.values()) clearFog(p);
}

function over(c, how) {
  if (c.done) return;
  c.done = true;
  for (const e of c.props.values()) gone(e);
  for (const v of [...c.seats.values()]) leave(c, v, how !== "end");
  if (how !== "end" && c.p.isValid) strike(c.p, "film_rest");
  c.over(how);
}

function pass(c) {
  const wall = (Date.now() - c.start) / 50;
  c.was = c.T;
  if (wall - c.T > PAUSE) c.start = Date.now() - (c.T + 1) * 50;
  c.T += c.T < 0 || wall - c.T <= 2 ? 1 : 2;
}

function play(c) {
  if (c.done) return false;
  if (!c.p.isValid || !alive(c.p) || c.p.dimension.id !== c.dim.id || !c.valid()) return false;
  pass(c);
  exits(c);
  const lead = c.seats.get(c.p.id);
  if (!lead) return false;
  if (lead.leaving !== undefined) {
    c.tick(c.T);
    if (lead.leaving > 0) return true;
    lift(c);
    over(c, "skip");
    return false;
  }
  if (c.T >= AT.lift) lift(c);
  if (hit(c, AT.home - 2)) c.settle();
  once(c, POSES, "pose", ([, name]) => strike(c.p, name));
  once(c, CODES, "code", ([, code]) => c.seats.forEach(({ p }) => show(p, code)));
  once(c, FADES, "fade", ({ rgb, times }) => c.seats.forEach((v) => v.leaving === undefined && darken(v, rgb, times)));
  once(c, SETS, "set", (s) => c.props.set(s, model(c.dim, s.id, sky(c, [0, 0, 0], s.in), { yaw: c.yaw, life: LIFE })));
  for (const [s, e] of c.props) if (c.T >= s.off) gone(e);
  roll(c);
  if (c.sky) skyLight(c);
  else floorLight(c);
  c.tick(c.T);
  if (c.T < LONG) return true;
  over(c, "end");
  return false;
}

export function premiere(o) {
  const g = ground(o.dim, o.at, 1, 4);
  const c = { ...o, T: -1, was: -1, start: Date.now(), shot: 0, marks: {}, seats: new Map(), props: new Map(), floor: g && { x: g.x, y: g.y, z: g.z }, sky: undefined, done: false };
  for (const p of o.viewers) sit(c, p);
  task(() => play(c), LONG + SLACK, () => over(c, "lost"));
  return c;
}
