import { EntityDamageCause as Cause, system, world } from "@minecraft/server";
import { SKILLS } from "./limitless_data.js";
import { add, alive, beside, chest, clamp, dist, facing, flat, ground, len, marked, mix, mul, players, shields, stopped, sub, task, unit, up, wallAhead, wrap } from "./core.js";
import { crowded, enter, fall, gather, heaven, inside, leave, raise, widen } from "./beyond.js";
import { around, along, burnOut, drag, free, going, heavy, holdStill, kit, letGo, owns, prey, quits, rest, root, shove, teach, wound, isStill, moors } from "./arts.js";
import { pref, rule } from "./rules.js";
import { stage, watching } from "./film.js";
import { LONG } from "./film_data.js";
import { premiere } from "./void_film.js";
import { clearFog, fog, gone, model, prop, sound } from "./vfx.js";
import { ID, hold, strain, turnTo } from "./mahoraga.js";
import * as V from "./limitless_vfx.js";

const eye = (p) => p.getHeadLocation();
const gaze = (p) => p.getViewDirection();
const right = (p) => beside(p.getRotation().y);
const move = (e, at) => {
  try {
    e?.teleport(at);
  } catch {}
};

const PASSES = [Cause.starve, Cause.none, Cause.override, Cause.selfDestruct, "void"];
const CALM = [Cause.fire, Cause.fireTick, Cause.lava, Cause.magma, Cause.campfire, Cause.soulCampfire, Cause.temperature, Cause.freezing, Cause.drowning, Cause.suffocation, Cause.wither];
const BURNS = [Cause.fire, Cause.fireTick, Cause.lava];
const CUTS = ["severance", "unlimited_void"];
const SHOTS = 4.5;
const CLOSE = 3.4;
const HANG = 14;
const open = new Map();
const hung = new Map();
const soft = new Map();

export const guarded = (p) => open.has(p.id);

function shut(p) {
  if (!open.delete(p.id) || !p.isValid) return;
  V.closed(p.dimension, p);
  rest(p, "infinity", SKILLS.infinity.cool);
  kit(p);
}

function outside(p, cause, from) {
  if (from && from.id !== p.id) return false;
  return PASSES.includes(cause) || p.location.y < p.dimension.heightRange.min;
}

function reached(p, from, mid) {
  const to = from ? unit(sub(from, mid)) : { x: 0, y: 1, z: 0 };
  return len(to) > 0.5 ? to : { x: 0, y: 1, z: 0 };
}

shields.push((ev) => {
  const p = ev.hurtEntity;
  const { cause, damagingEntity: from, damagingProjectile: shot } = ev.damageSource;
  if (from && isStill(from)) {
    ev.cancel = true;
    return true;
  }
  if (cause === Cause.fall && (soft.get(p.id) ?? 0) > system.currentTick) {
    soft.delete(p.id);
    ev.cancel = true;
    return true;
  }
  const s = open.get(p.id);
  if (!s || outside(p, cause, from) || CUTS.includes(marked(p))) return false;
  const through = from?.typeId === ID ? strain(from, "infinity", ev.damage, p) : 0;
  const mid = chest(p);
  const at = shot?.isValid ? shot.location : from?.isValid ? chest(from) : undefined;
  if (BURNS.includes(cause)) s.douse = true;
  const calm = !from && !shot && (cause === Cause.magic || CALM.includes(cause));
  if (!calm && system.currentTick - s.rippled > 3) {
    s.rippled = system.currentTick;
    s.wave = { mid, dir: cause === Cause.fall ? { x: 0, y: -1, z: 0 } : reached(p, at, mid), size: clamp(0.8 + ev.damage * 0.03, 0.8, 1.7), cracked: through > 0 };
  }
  if (through > 0) {
    ev.damage *= through;
    return false;
  }
  if (stopped.size > 300) stopped.clear();
  stopped.set(p.id, system.currentTick);
  ev.cancel = true;
  return true;
});

function halt(p) {
  const mid = chest(p);
  let near = [];
  try {
    near = p.dimension.getEntities({ location: mid, maxDistance: SHOTS, excludeTypes: ["minecraft:player", "minecraft:item", "minecraft:xp_orb"], excludeFamilies: ["mob", "monster", "jujutsu_fx", "inanimate"] });
  } catch {}
  for (const e of near) {
    const shot = e.getComponent("minecraft:projectile");
    if (!shot || hung.has(e.id) || shot.owner?.id === p.id) continue;
    const v = e.getVelocity();
    const way = sub(mid, e.location);
    if (len(v) < 0.12 || v.x * way.x + v.y * way.y + v.z * way.z <= 0) continue;
    if (dist(e.location, mid) > 1.5 + len(v) * 1.6) continue;
    hung.set(e.id, { e, at: { ...e.location }, until: system.currentTick + HANG });
    V.touched(p.dimension, mid, reached(p, e.location, mid), 0.8);
  }
}

function hang() {
  const now = system.currentTick;
  for (const [id, h] of hung) {
    if (!h.e.isValid) {
      hung.delete(id);
      continue;
    }
    if (now < h.until) {
      try {
        h.e.clearVelocity();
      } catch {}
      continue;
    }
    if (now === h.until && !["minecraft:arrow", "minecraft:thrown_trident"].includes(h.e.typeId)) gone(h.e);
    if (now > h.until + 100) hung.delete(id);
  }
}

function slowed(p) {
  let near = [];
  try {
    near = p.dimension.getEntities({ location: p.location, maxDistance: CLOSE, families: ["monster"] });
  } catch {}
  for (const e of near) {
    if (!prey(p, e)) continue;
    try {
      e.addEffect("slowness", 14, { amplifier: heavy(e) ? 1 : 4, showParticles: false });
    } catch {}
  }
}

system.runInterval(() => {
  hang();
  const now = system.currentTick;
  for (const [id, s] of open) {
    const { p } = s;
    if (!p.isValid) {
      open.delete(id);
      continue;
    }
    if (s.wave) {
      V.touched(p.dimension, s.wave.mid, s.wave.dir, s.wave.size, s.wave.cracked);
      s.wave = undefined;
    }
    if (!alive(p) || !owns(p, "infinity")) {
      shut(p);
      continue;
    }
    if (s.douse) {
      s.douse = false;
      try {
        p.extinguishFire(false);
      } catch {}
    }
    halt(p);
    if (now % 10 === 0) slowed(p);
    if (now % 30 === 0) V.knowing(p.dimension, p.location, 0.9);
  }
}, 1);

moors.push(guarded);

const infinity = {
  faces: ["infinity_open"],
  face: (p) => (open.has(p.id) ? "infinity_open" : "infinity"),
  off: (p) => open.has(p.id),
  busy: 5,
  run({ p, dim, art }) {
    if (open.has(p.id)) {
      shut(p);
      return;
    }
    open.set(p.id, { p, rippled: 0 });
    kit(p);
    task((t) => {
      if (t < art.open) return p.isValid && open.has(p.id);
      V.opened(dim, p);
      return false;
    }, art.open + 2);
  },
};

const FAR = 24;

function landing(p) {
  const { dimension: dim } = p;
  const from = eye(p);
  const way = gaze(p);
  const most = Math.min(FAR, (wallAhead(dim, from, way, FAR + 1)?.d ?? FAR + 1) - 0.4);
  for (let d = most; d > 1.4; d -= 0.6) {
    const c = add(from, mul(way, d));
    const low = wallAhead(dim, c, { x: 0, y: -1, z: 0 }, 1.7);
    const at = { x: c.x, y: low ? low.at.y + 0.02 : c.y - 1.6, z: c.z };
    if (wallAhead(dim, up(at, 0.1), { x: 0, y: 1, z: 0 }, 1.85)) continue;
    const tight = [0.15, 1.0, 1.7].some((h) => [0, 90, 180, 270].some((a) => wallAhead(dim, up(at, h), facing(a), 0.34)));
    if (!tight) return at;
  }
  return undefined;
}

const blueStep = {
  ready: (p) => (p.getComponent("minecraft:riding") ? "Get off first" : landing(p) ? undefined : "There is no room there"),
  run({ p, dim, art }) {
    task((t) => {
      if (!going({ p, dim })) return false;
      if (t < art.leave) return true;
      const to = landing(p);
      if (!to) return false;
      const from = { ...p.location };
      soft.set(p.id, system.currentTick + 120);
      try {
        p.teleport(to, { keepVelocity: false });
      } catch {
        return false;
      }
      V.stepped(dim, from, to, unit(sub(to, from)));
      return false;
    }, art.leave + 2);
  },
};

const PULL = 8;
const LEASH = 10;
const PACE = 0.8;

function loose(dim, at) {
  let all = [];
  try {
    all = dim.getEntities({ type: "minecraft:item", location: at, maxDistance: PULL });
  } catch {}
  for (const e of all.slice(0, 12)) drag(e, mul(unit(sub(at, e.location)), 0.4));
}

const lapseBlue = {
  run({ p, id, dim, art }) {
    let at;
    let star;
    const c = { p, dim };
    task(
      (t) => {
        if (!going(c)) return false;
        const from = eye(p);
        const way = gaze(p);
        const hand = add(add(from, mul(way, 1.2)), mul(right(p), 0.3));
        if (t < art.born) {
          if (t === 0) sound(dim, "charge", from, 0.9, 1.4);
          if (t % 2 === 0) V.pulling(dim, hand, 0, 0.35);
          return true;
        }
        const far = Math.min(LEASH, (wallAhead(dim, from, way, LEASH + 1)?.d ?? LEASH + 1) - 0.9);
        const goal = add(from, mul(way, Math.max(1.8, far)));
        if (t === art.born) {
          at = hand;
          star = model(dim, "orb", at, { size: 0.3, tone: 0, life: art.crush + 30 });
          sound(dim, "pull", at, 1.4, 1);
        }
        const step = sub(goal, at);
        const n = len(step);
        at = n > PACE ? add(at, mul(step, PACE / n)) : goal;
        const size = 0.3 + 1.4 * Math.min(1, (t - art.born) / 12);
        move(star, at);
        prop(star, "size", size);
        V.pulling(dim, at, t, size);
        if ((t - art.born) % 26 === 20) {
          sound(dim, "pull", at, 1.2, 0.9);
          sound(dim, "drone", at, 1, 1);
        }
        const foes = t % 2 ? [] : around(p, dim, at, PULL);
        for (const e of foes) {
          const to = sub(at, chest(e));
          drag(e, mul(unit(to), clamp(len(to) * 0.16, 0.05, 0.75)));
        }
        if (t % 4 === 0) loose(dim, at);
        if ((t - art.born) % 10 === 8 && t < art.crush - 6) for (const e of around(p, dim, at, 2.4)) wound(p, e, id, 3);
        if (t < art.crush) return true;
        V.crushed(dim, at);
        for (const e of around(p, dim, at, 3.8)) {
          wound(p, e, id, 12);
          shove(e, at, 0.5, 0.35);
        }
        return false;
      },
      art.crush + 2,
      () => {
        prop(star, "shut", true);
        task((t) => t < 8, 9, () => gone(star));
      },
    );
  },
};

const BOLT = 2.4;
const REACH = 34;
const BLAST = 5;

const reversalRed = {
  run({ p, id, dim, art }) {
    let at;
    let way;
    let star;
    let tail;
    let flown = 0;
    const c = { p, dim };
    root(p, art.fire + 4, 1);
    const boom = (spot) => {
      V.repelled(dim, spot, way);
      for (const e of around(p, dim, spot, BLAST)) {
        const near = 1 - clamp(dist(chest(e), spot) / BLAST, 0, 1);
        wound(p, e, id, 11 + 11 * Math.min(1, near * 1.6));
        if (stopped.get(e.id) !== system.currentTick) shove(e, sub(spot, mul(way, 1.2)), 1.5 + near * 1.3, 0.45);
      }
      return false;
    };
    task(
      (t) => {
        if (t <= art.fire) {
          if (!going(c)) return false;
          const from = eye(p);
          const d = gaze(p);
          at = add(add(from, mul(d, 1.35)), add(mul(right(p), 0.28), { x: 0, y: -0.16, z: 0 }));
          if (t === 0) sound(dim, "charge", from, 0.9, 1.7);
          if (t === art.born) star = model(dim, "orb", at, { size: 0.12, tone: 1, life: 60 });
          if (t >= art.born) {
            move(star, at);
            prop(star, "size", 0.12 + 0.3 * ((t - art.born) / (art.fire - art.born)));
            if (t % 3 === 0) V.kindled(dim, at, (t - art.born) / (art.fire - art.born));
          }
          if (t < art.fire) return true;
          way = d;
          at = add(from, mul(d, 1.2));
          prop(star, "size", 0.75);
          tail = model(dim, "wake", at, { ...V.angles(way), size: 0.3, tone: 1, life: 40 });
          V.fired(dim, at, way);
          return true;
        }
        if (!p.isValid) return false;
        const wall = wallAhead(dim, at, way, BOLT);
        const to = wall ? sub(wall.at, mul(way, 0.2)) : add(at, mul(way, BOLT));
        const struck = along(p, dim, at, to, 1.1)[0];
        if (struck) return boom(add(at, mul(way, struck.t)));
        if (wall) return boom(to);
        at = to;
        flown += BOLT;
        move(star, at);
        move(tail, at);
        prop(tail, "size", clamp(flown / V.TAIL, 0.3, 1.6));
        return flown < REACH ? true : boom(at);
      },
      60,
      () => {
        gone(star);
        gone(tail);
      },
    );
  },
};

const RUN = 1.7;
const PATH = 42;
const WIDE = 3;

const hollowPurple = {
  run({ p, id, dim, art }) {
    const stars = [];
    const struck = new Set();
    const c = { p, dim };
    let at;
    let way;
    let done = 0;
    root(p, art.fire + 6);
    task(
      (t) => {
        if (t <= art.fire) {
          if (!going(c)) return false;
          const from = eye(p);
          const d = gaze(p);
          const r = right(p);
          const f = facing(p.getRotation().y);
          const front = add(from, add(mul(d, 1.9), { x: 0, y: -0.12, z: 0 }));
          const k = clamp((t - art.join) / (art.one - art.join), 0, 1);
          const bend = k * k * (3 - 2 * k);
          const side = (s) => mix(add(from, add(mul(f, 0.95), add(mul(r, s * 1.05), { x: 0, y: -0.16, z: 0 }))), front, bend);
          if (t === 0) sound(dim, "hush", from, 1, 0.8);
          for (const [i, beat, s] of [[0, art.blue, -1], [1, art.red, 1]]) {
            if (t === beat) {
              stars[i] = model(dim, "orb", side(s), { size: 0.1, tone: i, life: art.fire + 60 });
              sound(dim, i ? "ignite" : "pull", from, 1.1, i ? 1.5 : 1.3);
            }
            if (t > beat && t < art.one) {
              move(stars[i], side(s));
              prop(stars[i], "size", 0.1 + 0.34 * Math.min(1, (t - beat) / 8));
            }
          }
          if (t >= art.join && t < art.one) V.merging(dim, front, t, k);
          if (t === art.one) {
            stars.forEach(gone);
            stars[2] = model(dim, "orb", front, { size: 0.3, tone: 2, life: art.fire + 60 });
            V.joined(dim, front);
          }
          if (t > art.one) {
            move(stars[2], front);
            prop(stars[2], "size", 0.3 + 0.55 * ((t - art.one) / (art.fire - art.one)));
            V.merging(dim, front, t, 1);
          }
          if (t < art.fire) return true;
          way = d;
          at = add(from, mul(d, 2.6));
          V.loosed(dim, at, way);
          stars[3] = model(dim, "wake", at, { ...V.angles(way), size: 0.3, tone: 2, life: 60 });
          return true;
        }
        if (!p.isValid) return false;
        const to = add(at, mul(way, RUN));
        for (const { e } of along(p, dim, at, to, WIDE)) {
          if (struck.has(e.id)) continue;
          struck.add(e.id);
          wound(p, e, id, 44);
          if (stopped.get(e.id) !== system.currentTick) drag(e, add(mul(way, 0.9), { x: 0, y: 0.3, z: 0 }));
        }
        at = to;
        done += RUN;
        move(stars[2], at);
        move(stars[3], at);
        prop(stars[3], "size", clamp(done / V.TAIL, 0.3, 4));
        prop(stars[2], "size", Math.min(3.9, 0.85 + done * 0.42));
        V.erasing(dim, at, way, t);
        if (done < PATH) return true;
        V.erased(dim, at);
        return false;
      },
      art.fire + 40,
      () => stars.forEach(gone),
    );
  },
};

const ROUND = 13.4;
const SIZE = 7;
const LASTS = 160;
const EVERY = 20;
const TIRED = 300;
const SLOW = 600;
const APART = 120;
const FOLLOW = 28;
const LIMIT = 56;
const EYES = 1.62;
const STILL = [["slowness", 9], ["weakness", 9], ["mining_fatigue", 9]];
const domains = new Map();
export const domainAt = (dim, at) => [...domains.values()].find((d) => (d.dim.id === dim.id && dist(d.at, at) < ROUND + 1) || inside(d.v, dim, at));
const within = (d, r = LIMIT + ROUND) => players(d.dim, d.v.at, r + 20).filter((o) => inside(d.v, o.dimension, o.location));

function capture(d, e) {
  if (e.typeId === "minecraft:ender_dragon" || d.gone.has(e.id)) return;
  const { spot, home } = enter(d.v, e, d.at);
  d.caught.set(e.id, { e, at: spot, home });
  if (e.typeId === ID) hold(e, d.film ? LONG + LASTS : d.until - system.currentTick + 5);
  if (e.typeId === "minecraft:player" && !d.film) overwhelm(e);
}

function overwhelm(e) {
  fog(e, "void", 1.6);
  e.onScreenDisplay.setActionBar("\u00a7bUnlimited Void \u00a77You know everything, and you can do nothing");
}

function seize(d) {
  const { p, dim, at, v } = d;
  const strays = around(p, dim, v.at, LIMIT).filter((e) => inside(v, e.dimension, e.location));
  for (const e of [...around(p, dim, at, ROUND), ...strays]) if (!d.caught.has(e.id)) capture(d, e);
}

function bind(d, h) {
  const { e } = h;
  if (!alive(e)) return;
  holdStill(e, 6);
  if (system.currentTick % 2) return;
  try {
    if (e.dimension.id !== d.dim.id) e.teleport(h.at, { dimension: d.dim, keepVelocity: false });
    else {
      e.clearVelocity();
      if (dist(e.location, h.at) > 0.12) e.teleport(h.at);
    }
  } catch {}
  if (system.currentTick % 6) return;
  for (const [n, amplifier] of STILL) {
    try {
      e.addEffect(n, 12, { amplifier, showParticles: false });
    } catch {}
  }
}

function keep(d) {
  const { p, v } = d;
  const at = { ...p.location };
  const far = flat(v.at, at);
  if (!inside(v, p.dimension, at)) p.teleport(d.last, { dimension: d.dim, keepVelocity: false });
  else if (far > LIMIT) {
    const k = ROUND / far;
    d.last = { x: v.at.x + (at.x - v.at.x) * k, y: v.y, z: v.at.z + (at.z - v.at.z) * k };
    p.teleport(d.last, { keepVelocity: false });
  } else {
    d.last = { x: at.x, y: Math.max(v.y, at.y), z: at.z };
    if (at.y < v.y - 0.5) p.teleport(d.last, { keepVelocity: false });
  }
  widen(v, d.last, 14);
  const k = Math.min(1, FOLLOW / Math.max(1e-6, flat(v.at, d.last)));
  move(d.sky, { x: v.at.x + (d.last.x - v.at.x) * k, y: v.y + EYES, z: v.at.z + (d.last.z - v.at.z) * k });
}

function collapse(d) {
  if (!domains.delete(d.id)) return;
  const all = within(d);
  gone(d.sky);
  prop(d.dome, "shut", true);
  for (const { e } of d.caught.values()) {
    letGo(e);
    if (!alive(e)) continue;
    leave(e);
    if (e.typeId === ID && rule("adapt")) turnTo(e, "sorcery", d.p);
  }
  if (alive(d.p)) leave(d.p);
  gather(d.v, (at) => d.graves.map((g) => [flat(g.at, at), g.home]).sort((a, b) => a[0] - b[0])[0]?.[1] ?? d.at);
  fall(d.v, 6);
  for (const o of all) {
    clearFog(o);
    soft.set(o.id, system.currentTick + 60);
  }
  V.folded(d.dim, d.at, ROUND);
  task((t) => t < 14, 15, () => gone(d.dome));
  if (!d.p.isValid) return;
  shut(d.p);
  if (free(d.p)) return;
  burnOut(d.p, TIRED);
  d.p.onScreenDisplay.setActionBar(`\u00a77Your domain closes. Your technique is burnt out for ${TIRED / 20} s`);
}

function reign(d) {
  const { p, dim } = d;
  const now = system.currentTick;
  if (now >= d.until || !p.isValid || !alive(p)) return false;
  keep(d);
  if (now % 5 === 0) seize(d);
  for (const h of d.caught.values()) bind(d, h);
  if (d.film) {
    if (now % EVERY === 0) for (const o of within(d)) if (!watching(o) || d.film.T >= 280) fog(o, "void", 1.6);
    return true;
  }
  const age = now - d.born;
  if (age % EVERY === 10) {
    for (const h of d.caught.values()) {
      if (!prey(p, h.e)) continue;
      V.flooded(dim, up(chest(h.e), 0.5));
      wound(p, h.e, "unlimited_void", 4);
    }
  }
  if (age % EVERY === 0) {
    V.knowing(dim, d.last, ROUND);
    for (const o of within(d)) fog(o, "void", 1.6);
  }
  if (age % 50 === 20) sound(dim, "drone", d.last, 1.5, 0.6);
  if (now === d.until - 4) for (const o of within(d)) darken(o);
  return true;
}

function darken(p) {
  try {
    p.camera.fade({ fadeColor: { red: 0.0, green: 0.0, blue: 0.02 }, fadeTime: { fadeInTime: 0.2, holdTime: 0.2, fadeOutTime: 0.6 } });
  } catch {}
}

world.afterEvents.entityDie.subscribe(({ deadEntity: e }) => {
  for (const d of domains.values()) {
    const h = d.caught.get(e.id);
    if (h) d.graves.push(h);
    if (!d.caught.delete(e.id)) continue;
    d.gone.add(e.id);
    letGo(e);
  }
});

function unfold(p, dim, v, lasts) {
  const g = ground(dim, p.location, 1, 8);
  const at = { x: p.location.x, y: g?.y ?? p.location.y, z: p.location.z };
  const now = system.currentTick;
  const yaw = p.getRotation().y;
  const { spot } = enter(v, p, at);
  const d = { p, id: p.id, dim, at, v, last: spot, born: now, until: now + lasts, caught: new Map(), graves: [], gone: new Set() };
  d.graves.push({ at: spot, home: at });
  d.dome = model(dim, "void_dome", up(at, 0.04), { size: SIZE, yaw, life: lasts + 40 });
  d.sky = model(dim, "void_sky", up(spot, EYES), { tone: v.stone ? 1 : 0, life: lasts + 40 });
  domains.set(d.id, d);
  V.unfolded(dim, at, ROUND);
  task(() => domains.has(d.id) && reign(d), lasts + 5, () => collapse(d));
  return d;
}

function turn(e, y) {
  try {
    e.teleport(e.location, { rotation: { x: 0, y }, keepVelocity: false });
  } catch {}
}

function arrange(d, yaw) {
  let i = 0;
  for (const h of d.caught.values()) {
    const ring = Math.floor(i / 10);
    const side = i % 2 ? -1 : 1;
    const a = yaw + side * (18 + 15 * Math.floor((i % 10) / 2));
    i++;
    h.real = h.at;
    h.yaw = h.e.getRotation().y;
    h.at = add(d.last, mul(facing(a), 8.5 + ring * 2.4));
    try {
      h.e.teleport(h.at, { rotation: { x: 0, y: wrap(a + 180) }, keepVelocity: false });
    } catch {}
  }
}

function settle(d) {
  for (const h of d.caught.values()) {
    if (!h.real) continue;
    h.at = h.real;
    h.real = undefined;
    try {
      h.e.teleport(h.at, { rotation: { x: 0, y: h.yaw }, keepVelocity: false });
    } catch {}
  }
}

function screened(p, dim, v, art) {
  if (!rule("film") || !pref(p, "film")) return false;
  const near = around(p, dim, p.location, ROUND).filter((e) => e.typeId !== "minecraft:ender_dragon");
  const set = stage(p, near.map((e) => e.location));
  if (!set) return false;
  const yaw = p.getRotation().y;
  const from = { ...p.location };
  const held = near.map((e) => ({ e, at: { ...e.location } }));
  for (const { e } of held) if (e.typeId === ID) hold(e, LONG);
  let d;
  premiere({
    p,
    dim,
    set,
    yaw,
    at: from,
    viewers: [p, ...near.filter((e) => e.typeId === "minecraft:player" && pref(e, "film") && !watching(e))],
    valid: () => (d ? domains.has(d.id) && d.until > system.currentTick : owns(p, "unlimited_void") && dist(p.location, from) < 8),
    tick: () => d ?? held.forEach((h) => bind({ dim }, h)),
    rise() {
      turn(p, yaw);
      d = unfold(p, dim, v, LONG + SLOW + LASTS);
      d.film = this;
      prop(d.sky, "yaw", wrap(yaw));
      for (const { e } of held) if (alive(e) && e.dimension.id === dim.id) capture(d, e);
      seize(d);
      arrange(d, yaw);
      for (const { e } of d.caught.values()) if (e.typeId === "minecraft:player" && !watching(e)) darken(e);
      return d.last;
    },
    settle: () => d && settle(d),
    over(how) {
      if (!d) {
        held.forEach(({ e }) => letGo(e));
        fall(v);
        return;
      }
      d.film = undefined;
      settle(d);
      d.born = system.currentTick;
      d.until = how === "lost" ? 0 : d.born + LASTS;
      for (const { e } of d.caught.values()) {
        if (!alive(e)) continue;
        if (e.typeId === ID) hold(e, LASTS + 5);
        if (e.typeId === "minecraft:player") overwhelm(e);
      }
      if (p.isValid && !free(p)) rest(p, "unlimited_void", art.cool);
    },
  });
  return true;
}

const unlimitedVoid = {
  ready(p) {
    if (crowded(p.dimension, p.location, APART)) return "Another domain stands too close";
    return heaven(p.dimension, p.location) === undefined ? "There is no open sky above you for a domain" : undefined;
  },
  run({ p, dim, art }) {
    const v = raise(dim, p.location, heaven(dim, p.location));
    if (screened(p, dim, v, art)) return;
    root(p, art.open + 6);
    let d;
    sound(dim, "omen", chest(p), 1.4, 1.3);
    task((t) => {
      if (!going({ p, dim })) return false;
      if (t === art.sign) V.signed(dim, add(eye(p), mul(gaze(p), 0.9)));
      if (t === art.open - 4) for (const o of players(dim, p.location, ROUND)) if (!watching(o)) darken(o);
      if (t < art.open) return true;
      const yaw = p.getRotation().y;
      d = unfold(p, dim, v, LASTS);
      prop(d.sky, "yaw", wrap(yaw));
      V.boundless(dim, d.last);
      fog(p, "void", 1.6);
      seize(d);
      return false;
    }, art.open + 2, () => d || fall(v));
  },
};

const RUNS = { infinity, blue_step: blueStep, lapse_blue: lapseBlue, reversal_red: reversalRed, hollow_purple: hollowPurple, unlimited_void: unlimitedVoid };
teach("limitless", Object.fromEntries(Object.entries(SKILLS).map(([id, s]) => [id, { ...s, ...RUNS[id] }])));

quits.push((p) => {
  shut(p);
  const d = domains.get(p.id);
  if (d) d.until = 0;
});
world.afterEvents.playerLeave.subscribe(({ playerId }) => {
  open.delete(playerId);
  soft.delete(playerId);
});
