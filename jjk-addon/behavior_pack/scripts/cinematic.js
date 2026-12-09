import { world, system } from "@minecraft/server";
import { CINE } from "./cine_shots.js";
import { now, V, valid, isPlayer, getProp, setProp, worldProp, gameMode, title, effect, fxMust, sound, task, look, cmd, shake } from "./core.js";

const TAG = "jjk_cine";
const busy = new Map();
export const inCinematic = (p) => busy.has(p?.id);
export const cinematicsOn = (p) => worldProp("cinematics", true) !== false && !getProp(p, "cine_off", false);
const f3 = (v) => `${v.x.toFixed(2)} ${v.y.toFixed(2)} ${v.z.toFixed(2)}`;
const rgb = (c) => c.map((v) => Math.round(Math.max(0, Math.min(1, v)) * 255)).join(" ");

export function framer(subject, dir) {
  const base = { ...subject.location };
  const fwd = V.flat(dir ?? look(subject));
  const right = { x: -fwd.z, y: 0, z: fwd.x };
  let k = 1;
  if (!isPlayer(subject)) {
    try {
      k = Math.max(0.8, Math.min(1.6, (1.72 * (subject.getComponent("minecraft:scale")?.value ?? 1)) / 1.62));
    } catch {}
  }
  return (f, r, h) => ({ x: base.x + fwd.x * f + right.x * r, y: base.y + h * k, z: base.z + fwd.z * f + right.z * r });
}

const timelines = {};
function timeline(kind) {
  if (timelines[kind]) return timelines[kind];
  const c = CINE[kind];
  const T = Array.from({ length: c.length + 1 }, () => ({ shots: [], text: [], fades: [], fx: [], sounds: [], shakes: [] }));
  for (const key of ["text", "fades", "fx", "sounds", "shakes"]) {
    for (const x of c[key] ?? []) if (x.t >= 0 && x.t <= c.length) T[x.t][key].push(x);
  }
  const shots = [...(c.shots ?? [])].sort((a, b) => a.t - b.t);
  shots.forEach((s, i) => {
    if (!(s.t >= 0 && s.t <= c.length)) return;
    const room = Math.max(0, ((shots[i + 1]?.t ?? c.length) - s.t - 1) / 20);
    T[s.t].shots.push(s.ease > room ? { ...s, ease: Math.round(room * 100) / 100 } : s);
  });
  return (timelines[kind] = T);
}
export const _timeline = timeline;

function lock(p, film, until) {
  busy.set(p.id, { film, until });
  setProp(p, "cine", true);
  cmd(p, "inputpermission set @s movement disabled");
  cmd(p, "inputpermission set @s camera disabled");
  cmd(p, "hud @s hide all");
}
export function release(p) {
  busy.delete(p?.id);
  if (!valid(p)) return;
  setProp(p, "cine", undefined);
  cmd(p, "camera @s clear");
  cmd(p, "inputpermission set @s movement enabled");
  cmd(p, "inputpermission set @s camera enabled");
  cmd(p, "hud @s reset");
  cmd(p, `fog @s remove ${TAG}`);
}
const shotLine = (s, at, cut) =>
  `camera @s set minecraft:free${!cut && s.ease > 0 ? ` ease ${s.ease} in_out_sine` : ""} pos ${f3(at(...s.pos))} facing ${f3(at(...s.look))}`;
const fadeLine = (f, color) => `camera @s fade time ${f.in} ${f.hold} ${f.out} color ${rgb(color)}`;

export function play(kind, subject, opts = {}) {
  const c = CINE[kind];
  if (!c || !valid(subject)) return false;
  const T = timeline(kind);
  const dim = subject.dimension;
  const at = framer(subject, opts.dir);
  const center = at(0, 0, 1);
  const film = {};
  const viewers = new Map();
  const seen = new Set();
  const victimEnd = Math.min(c.length, c.victimEnd ?? c.length);
  const join = (p, age, cast) => {
    if (!isPlayer(p) || !valid(p) || seen.has(p.id) || busy.has(p.id) || !cinematicsOn(p)) return;
    if (!cast && gameMode(p).includes("spectator")) return;
    const end = cast ? c.length : victimEnd;
    if (end - age < 4) return;
    seen.add(p.id);
    lock(p, film, now() + (end - age) + 20);
    const v = { p, end, q: [] };
    viewers.set(p.id, v);
    if (age > 0) {
      let s;
      for (const x of c.shots) if (x.t < age) s = x;
      let fade;
      for (const x of c.fades ?? []) if (x.t < age) fade = x;
      v.q.push(`camera @s fade time 0 0.15 0.45 color ${rgb(fade?.color ?? c.color)}`);
      if (s) v.q.push(shotLine(s, at, true));
      if (c.fog && age > (c.fogAt ?? 0)) cmd(p, `fog @s push jjk:fog_${c.fog} ${TAG}`);
    }
  };
  const end = () => {
    for (const v of viewers.values()) if (busy.get(v.p.id)?.film === film) release(v.p);
    viewers.clear();
  };
  if (isPlayer(subject)) {
    join(subject, 0, true);
    if (viewers.has(subject.id)) effect(subject, "resistance", c.length + 5, 2);
  }
  const filmed = viewers.has(subject.id);
  const lastJoin = victimEnd - 12;
  task((age) => {
    try {
      if (opts.until && !opts.until()) return end(), false;
      if (opts.victims && c.victim != null && age >= c.victim && (age === c.victim || (age <= lastJoin && (age - c.victim) % 4 === 0))) {
        for (const p of opts.victims()) join(p, age, false);
      }
      const b = T[Math.min(age, c.length)];
      for (const [id, v] of [...viewers]) {
        const p = v.p;
        if (!valid(p) || busy.get(id)?.film !== film) {
          viewers.delete(id);
          continue;
        }
        if (age >= v.end && v.end < c.length) {
          release(p);
          viewers.delete(id);
          continue;
        }
        for (const f of b.fades) v.q.push(fadeLine(f, f.color ?? c.color));
        for (const s of b.shots) v.q.push(shotLine(s, at, false));
        const line = v.q.shift();
        if (line) cmd(p, line);
        for (const x of b.text) title(p, x.title, x.sub ?? "", x.stay ?? 30);
        if (c.fog && age === (c.fogAt ?? 0)) cmd(p, `fog @s push jjk:fog_${c.fog} ${TAG}`);
      }
      for (const x of b.fx) fxMust(dim, `jjk:${x.id}`, at(...x.at), x.color ?? c.color, x.size ?? 1, x.vars);
      for (const x of b.sounds) sound(dim, x.id, center, x.volume ?? 1, x.pitch ?? 1);
      for (const x of b.shakes) shake(dim, center, x.power, x.secs, opts.radius ?? 16);
      if (age >= c.length) return end(), false;
      return true;
    } catch {
      end();
      return false;
    }
  }, c.length + 5);
  return filmed;
}

export function initCinematics() {
  const fresh = (p) => {
    if (busy.has(p.id) || getProp(p, "cine", false)) release(p);
  };
  world.afterEvents.entityDie.subscribe(({ deadEntity }) => {
    if (isPlayer(deadEntity) && busy.has(deadEntity.id)) release(deadEntity);
  });
  world.afterEvents.playerSpawn.subscribe(({ player }) => fresh(player));
  world.afterEvents.playerLeave?.subscribe?.(({ playerId }) => busy.delete(playerId));
  system.runInterval(() => {
    if (!busy.size) return;
    for (const p of world.getAllPlayers()) if ((busy.get(p.id)?.until ?? Infinity) < now()) release(p);
  }, 20);
  system.runTimeout(() => {
    for (const p of world.getAllPlayers()) if (!busy.has(p.id) && getProp(p, "cine", false)) release(p);
  }, 20);
}
export const _cine = { busy };
