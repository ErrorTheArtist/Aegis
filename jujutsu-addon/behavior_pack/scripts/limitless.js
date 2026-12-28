import { EntityDamageCause as Cause, system, world } from "@minecraft/server";
import { DRAIN, SKILLS, STOP, STOP_MOST } from "./limitless_data.js";
import { add, alive, beside, chest, clamp, dist, facing, ground, len, marked, mix, mul, players, shields, stopped, sub, task, unit, up, wallAhead } from "./core.js";
import { around, along, burnOut, drag, free, going, heavy, holdStill, kit, letGo, owns, prey, quits, rest, root, shove, teach, wound, isStill } from "./arts.js";
import { thrift } from "./clans.js";
import { energyOf, pace, spend } from "./energy.js";
import { rule } from "./rules.js";
import { watching } from "./awaken.js";
import { clearFog, fog, gone, model, prop, sound } from "./vfx.js";
import { ID, hold, knows, strain, turnTo } from "./mahoraga.js";
import * as V from "./limitless_vfx.js";

const eye = (p) => p.getHeadLocation();
const gaze = (p) => p.getViewDirection();
const right = (p) => beside(p.getRotation().y);
const move = (e, at) => {
  try {
    e?.teleport(at);
  } catch {}
};

const STOPS = [Cause.entityAttack, Cause.projectile, Cause.entityExplosion, Cause.blockExplosion, Cause.thorns, Cause.maceSmash, Cause.ramAttack, Cause.sonicBoom, Cause.lightning,
  Cause.fireworks, Cause.fallingBlock, Cause.anvil, Cause.stalactite, Cause.charging, Cause.contact];
const CUTS = ["severance", "unlimited_void"];
const SHOTS = 4.5;
const CLOSE = 3.4;
const HANG = 14;
const BROKEN = 100;
const open = new Map();
const hung = new Map();
const soft = new Map();

export const guarded = (p) => open.has(p.id);

function shut(p, broken = false) {
  if (!open.delete(p.id) || !p.isValid) return;
  V.closed(p.dimension, p, broken);
  rest(p, "infinity", broken ? BROKEN : SKILLS.infinity.cool);
  if (broken) p.onScreenDisplay.setActionBar("\u00a7cYour Infinity has run out");
  kit(p);
}

const pay = (p, n) => free(p) || spend(p, n * thrift(p));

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
  if (!s || from?.id === p.id) return false;
  if (!STOPS.includes(cause) && !(cause === Cause.magic && from)) return false;
  if (CUTS.includes(marked(p))) return false;
  const through = from?.typeId === ID ? strain(from, "infinity", ev.damage, p) : 0;
  if (!pay(p, clamp(STOP + ev.damage * 0.35, STOP, STOP_MOST))) {
    if (!spend(p, energyOf(p)) || s.broken) return false;
    s.broken = true;
  }
  const mid = chest(p);
  const at = shot?.isValid ? shot.location : from?.isValid ? chest(from) : undefined;
  if (system.currentTick - s.rippled > 3) {
    s.rippled = system.currentTick;
    s.wave = { mid, dir: reached(p, at, mid), size: clamp(0.8 + ev.damage * 0.03, 0.8, 1.7), cracked: through > 0 };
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
    if (!pay(p, STOP)) return false;
    hung.set(e.id, { e, at: { ...e.location }, until: system.currentTick + HANG });
    V.touched(p.dimension, mid, reached(p, e.location, mid), 0.8);
  }
  return true;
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
    if (!alive(p) || watching(p) || !owns(p, "infinity")) {
      shut(p);
      continue;
    }
    if (s.broken || !halt(p) || (now % 10 === 0 && !pay(p, DRAIN / 2))) {
      shut(p, true);
      continue;
    }
    if (now % 10 === 0) slowed(p);
    if (now % 30 === 0) V.knowing(p.dimension, p.location, 0.9);
  }
}, 1);

pace.push((p) => (open.has(p.id) ? 0 : 1));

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
const HOLDS = 60;
const TIRED = 300;
const domains = new Map();
export const domainAt = (dim, at) => [...domains.values()].find((d) => d.dim.id === dim.id && dist(d.at, at) < ROUND + 1);

function capture(d, e) {
  const patience = e.typeId === ID && rule("adapt") ? Math.round(HOLDS * (1 - knows(e, "sorcery"))) : LASTS;
  const held = { e, at: { ...e.location }, until: system.currentTick + patience, free: false };
  d.caught.set(e.id, held);
  if (e.typeId === ID) hold(e, patience);
  if (e.typeId === "minecraft:player") e.onScreenDisplay.setActionBar("\u00a7bUnlimited Void \u00a77You know everything, and you can do nothing");
}

function bind(d, h) {
  const { e } = h;
  if (h.free || !alive(e) || e.dimension.id !== d.dim.id) return;
  if (e.typeId === ID && rule("adapt") && system.currentTick >= h.until && system.currentTick < d.until - 5) {
    h.free = true;
    letGo(e);
    turnTo(e, "sorcery", d.p);
    return;
  }
  holdStill(e, 6);
  if (system.currentTick % 2) return;
  try {
    e.clearVelocity();
    if (dist(e.location, h.at) > 0.12) e.teleport(h.at);
  } catch {}
  if (system.currentTick % 6) return;
  for (const [n, amplifier] of [["slowness", 9], ["weakness", 9], ["mining_fatigue", 9]]) {
    try {
      e.addEffect(n, 12, { amplifier, showParticles: false });
    } catch {}
  }
}

const dusk = (d) => players(d.dim, d.at, ROUND).forEach((o) => fog(o, "void", 1.6));

function collapse(d) {
  if (!domains.delete(d.id)) return;
  prop(d.dome, "shut", true);
  V.folded(d.dim, d.at, ROUND);
  players(d.dim, d.at, ROUND + 4).forEach(clearFog);
  for (const { e } of d.caught.values()) letGo(e);
  task((t) => t < 14, 15, () => gone(d.dome));
  if (!d.p.isValid) return;
  shut(d.p);
  if (free(d.p)) return;
  burnOut(d.p, TIRED);
  d.p.onScreenDisplay.setActionBar(`\u00a77Your domain closes. Your technique is burnt out for ${TIRED / 20} s`);
}

function reign(d) {
  const { p, dim, at } = d;
  const now = system.currentTick;
  if (now >= d.until || !p.isValid || !alive(p) || p.dimension.id !== dim.id || dist(p.location, at) > ROUND + 3) return false;
  if (now % 5 === 0) for (const e of around(p, dim, at, ROUND)) if (!d.caught.has(e.id)) capture(d, e);
  for (const h of d.caught.values()) bind(d, h);
  const age = now - d.born;
  if (age % EVERY === 10) {
    for (const h of d.caught.values()) {
      if (h.free || !prey(p, h.e)) continue;
      V.flooded(dim, up(chest(h.e), 0.5));
      wound(p, h.e, "unlimited_void", 4);
    }
  }
  if (age % EVERY === 0) {
    V.knowing(dim, at, ROUND);
    dusk(d);
  }
  if (age % 50 === 20) sound(dim, "drone", at, 1.5, 0.6);
  return true;
}

function darken(p) {
  try {
    p.camera.fade({ fadeColor: { red: 0.02, green: 0.02, blue: 0.07 }, fadeTime: { fadeInTime: 0.2, holdTime: 0.2, fadeOutTime: 0.6 } });
  } catch {}
}

const unlimitedVoid = {
  ready: (p) => (domainAt(p.dimension, p.location) ? "A domain already stands here" : undefined),
  run({ p, dim, art }) {
    root(p, art.open + 6);
    task((t) => {
      if (!going({ p, dim })) return false;
      const mid = chest(p);
      if (t === 0) sound(dim, "omen", mid, 1.4, 1.3);
      if (t === art.sign) V.signed(dim, add(eye(p), mul(gaze(p), 0.9)));
      if (t === art.open - 4) for (const o of players(dim, p.location, ROUND)) if (!watching(o)) darken(o);
      if (t < art.open) return true;
      const g = ground(dim, p.location, 1, 8);
      const at = { x: p.location.x, y: g?.y ?? p.location.y, z: p.location.z };
      const now = system.currentTick;
      const d = { p, id: p.id, dim, at, born: now, until: now + LASTS, caught: new Map() };
      d.dome = model(dim, "void_dome", up(at, 0.04), { size: SIZE, yaw: p.getRotation().y, life: LASTS + 40 });
      domains.set(d.id, d);
      V.unfolded(dim, at, ROUND);
      dusk(d);
      task(() => domains.has(d.id) && reign(d), LASTS + 5, () => collapse(d));
      return false;
    }, art.open + 2);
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
