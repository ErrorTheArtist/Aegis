import {
  world,
  system,
  CameraShakeType,
  EasingType,
  EntityDamageCause,
  HudVisibility,
  InputPermissionCategory,
} from "@minecraft/server";
import { add, fx, len, mul, norm, pget, pset, rayBlock, sub, task, valid } from "./core.js";

const LOCK = [
  InputPermissionCategory.Camera,
  InputPermissionCategory.LateralMovement,
  InputPermissionCategory.Jump,
  InputPermissionCategory.Mount,
  InputPermissionCategory.Dismount,
];
const KINDS = ["moves", "shots", "fades", "titles", "poses", "gear", "fx", "shakes", "sounds"];
const CONTROLLERS = ["truepiece_cine", "truepiece_cine2"];
const SAFE_CAUSES = [EntityDamageCause.void, EntityDamageCause.override, EntityDamageCause.selfDestruct];
const films = new Map();
const lost = {};

export const filmHooks = { start: [], end: [] };
export const watching = (p) => films.has(p?.id);
export const filmOf = (p) => films.get(p?.id);

export function onFilmLost(name, fn) {
  lost[name] = fn;
}

export function frameOf(p, yaw) {
  const a = (yaw * Math.PI) / 180;
  const f = { x: -Math.sin(a), y: 0, z: Math.cos(a) };
  return { base: { ...p.location }, f, r: { x: -f.z, y: 0, z: f.x }, yaw };
}

export function spot(fr, v, walk = 0) {
  const fw = v[0] + walk;
  return {
    x: fr.base.x + fr.f.x * fw + fr.r.x * v[1],
    y: fr.base.y + v[2],
    z: fr.base.z + fr.f.z * fw + fr.r.z * v[1],
  };
}

export function elapsed(st) {
  return Math.max((system.currentTick - st.t0) / 20, (Date.now() - st.w0) / 1000);
}

function walked(st, t) {
  const w = st.film.walk;
  if (!w || !st.moving) return 0;
  return w.speed * Math.min(w.to - w.from, Math.max(0, t - w.from));
}

const at = (st, v) => spot(st.fr, v, v.length > 3 ? walked(st, v[3]) : 0);

function seen(st, look, cam) {
  const from = { x: look.x, y: Math.max(look.y, st.fr.base.y + 0.6), z: look.z };
  const d = sub(cam, from);
  const far = len(d);
  if (far < 0.05) return cam;
  const dir = norm(d);
  const hit = rayBlock(st.dim, from, dir, far);
  return hit ? add(from, mul(dir, Math.max(0.2, hit.dist - 0.25))) : cam;
}

function setCam(p, cam, look, ease, lin) {
  const opts = { location: cam, facingLocation: look };
  if (ease > 0) opts.easeOptions = { easeTime: ease, easeType: lin ? EasingType.Linear : EasingType.InOutSine };
  p.camera.setCamera("minecraft:free", opts);
}

const ticks = (s) => Math.max(0, Math.round(s * 20));

function fire(st, kind, ev, e) {
  const p = st.p;
  if (kind === "moves") {
    p.teleport(at(st, ev.at), { rotation: { x: 0, y: st.fr.yaw } });
  } else if (kind === "shots") {
    st.q = [];
    const look = at(st, ev.look);
    const cam = seen(st, look, at(st, ev.pos));
    st.q.push(() => setCam(p, cam, look));
    if (ev.to) {
      const look2 = at(st, ev.to.look);
      const cam2 = seen(st, look2, at(st, ev.to.pos));
      const left = ev.t + ev.ease - e - 0.05;
      if (left > 0.05) st.q.push(() => setCam(p, cam2, look2, left, ev.lin));
    }
  } else if (kind === "fades") {
    p.camera.fade({
      fadeTime: { fadeInTime: ev.in, holdTime: ev.hold, fadeOutTime: ev.out },
      fadeColor: { red: ev.color[0], green: ev.color[1], blue: ev.color[2] },
    });
  } else if (kind === "titles") {
    const o = { fadeInDuration: ticks(ev.fin), stayDuration: Math.max(1, ticks(ev.stay)), fadeOutDuration: ticks(ev.fout) };
    if (ev.sub) o.subtitle = ev.sub;
    p.onScreenDisplay.setTitle(ev.text, o);
  } else if (kind === "poses") {
    const name = ev.still && !st.moving ? ev.still : ev.anim;
    p.playAnimation(`animation.truepiece.player.${name}`, { controller: CONTROLLERS[ev.over ? 1 : 0], blendOutTime: 0 });
  } else if (kind === "gear") {
    st.hooks.gear?.(p, ev);
  } else if (kind === "fx") {
    fx(st.dim, ev.id, at(st, ev.at), ev.vars ?? {}, true);
  } else if (kind === "shakes") {
    p.camera.addShake({ duration: ev.secs, intensity: ev.power, type: CameraShakeType.Rotational });
  } else if (kind === "sounds") {
    for (const o of st.dim.getPlayers({ location: st.fr.base, maxDistance: 32 })) {
      if (o.id !== p.id && !films.has(o.id)) o.playSound(ev.id, { location: st.fr.base, volume: ev.volume, pitch: ev.pitch });
    }
  }
}

function step(st) {
  const p = st.p;
  if (films.get(p.id) !== st) return false;
  if (!valid(p)) {
    films.delete(p.id);
    return false;
  }
  try {
    const e = elapsed(st);
    if (p.isSneaking) {
      if (st.armed && e > 1) {
        finish(st, "skip");
        return false;
      }
    } else st.armed = true;
    const w = st.film.walk;
    if (w && st.moving === undefined && e >= w.from) st.moving = !!st.hooks.walkable?.(st);
    for (const kind of KINDS) {
      const list = st.film[kind] ?? [];
      while (st.i[kind] < list.length && list[st.i[kind]].t <= e) {
        try {
          fire(st, kind, list[st.i[kind]], e);
        } catch (err) {
          console.warn(`[TruePiece] film ${st.film.name} ${kind}: ${err}`);
        }
        st.i[kind]++;
      }
    }
    const op = st.q.shift();
    if (op) {
      try {
        op();
      } catch {}
    }
    if (e >= st.film.length) {
      finish(st, "end");
      return false;
    }
  } catch (err) {
    console.warn(`[TruePiece] film ${st.film.name}: ${err}`);
    finish(st, "stop");
    return false;
  }
  return true;
}

export function release(p, track) {
  pset(p, "film", undefined);
  try {
    p.camera.clear();
  } catch {}
  try {
    p.camera.stopShaking();
  } catch {}
  for (const c of LOCK) {
    try {
      p.inputPermissions.setPermissionCategory(c, true);
    } catch {}
  }
  try {
    p.onScreenDisplay.setHudVisibility(HudVisibility.Reset);
  } catch {}
  try {
    p.runCommand("title @s clear");
  } catch {}
  if (track) {
    try {
      p.runCommand(`stopsound @s ${track}`);
    } catch {}
  }
  for (const c of CONTROLLERS) {
    try {
      p.playAnimation("animation.truepiece.player.clear", { controller: c });
    } catch {}
  }
  for (const h of filmHooks.end) {
    try {
      h(p);
    } catch {}
  }
}

function finish(st, why) {
  const p = st.p;
  if (films.get(p.id) === st) films.delete(p.id);
  if (valid(p)) {
    release(p, why === "end" ? undefined : st.film.music);
    if (why !== "death") {
      try {
        p.teleport(st.fr.base, { rotation: { x: 0, y: st.fr.yaw } });
      } catch {}
    }
  }
  try {
    st.hooks.end?.(p, why);
  } catch (err) {
    console.warn(`[TruePiece] film ${st.film.name} end: ${err}`);
  }
}

export function stopFilm(p, why = "stop") {
  const st = films.get(p?.id);
  if (st) finish(st, why);
}

export function playFilm(p, film, hooks = {}) {
  if (!valid(p) || films.has(p.id)) return false;
  const yaw = hooks.yaw ? hooks.yaw(p) : p.getRotation().y;
  if (yaw === undefined) return false;
  try {
    p.teleport(p.location, { rotation: { x: 0, y: yaw } });
  } catch {}
  try {
    p.clearVelocity();
  } catch {}
  const st = {
    p,
    film,
    hooks,
    fr: frameOf(p, yaw),
    dim: p.dimension,
    t0: system.currentTick,
    w0: Date.now(),
    i: Object.fromEntries(KINDS.map((k) => [k, 0])),
    q: [],
    armed: !p.isSneaking,
    moving: undefined,
  };
  films.set(p.id, st);
  pset(p, "film", film.name);
  for (const h of filmHooks.start) {
    try {
      h(p);
    } catch {}
  }
  for (const c of LOCK) {
    try {
      p.inputPermissions.setPermissionCategory(c, false);
    } catch {}
  }
  try {
    p.onScreenDisplay.setHudVisibility(HudVisibility.Hide);
  } catch {}
  if (film.music) {
    try {
      p.stopMusic();
    } catch {}
    try {
      p.playSound(film.music, { volume: 1 });
    } catch {}
  }
  step(st);
  task(() => step(st), Math.ceil(film.length * 20) + 200);
  return true;
}

function recover(p) {
  const name = pget(p, "film", undefined);
  if (!name || films.has(p.id)) return;
  release(p);
  try {
    lost[name]?.(p);
  } catch {}
}

world.beforeEvents.entityHurt.subscribe(
  (ev) => {
    if (films.has(ev.hurtEntity.id) && !SAFE_CAUSES.includes(ev.damageSource.cause)) ev.cancel = true;
  },
  { entityFilter: { type: "minecraft:player" } },
);

world.afterEvents.entityDie.subscribe(({ deadEntity: e }) => {
  let id;
  try {
    id = e.id;
  } catch {
    return;
  }
  const st = films.get(id);
  if (st) finish(st, "death");
});

world.afterEvents.playerLeave.subscribe(({ playerId }) => films.delete(playerId));

world.afterEvents.playerSpawn.subscribe(({ player: p }) => {
  system.runTimeout(() => valid(p) && recover(p), 5);
});

system.runInterval(() => {
  for (const p of world.getAllPlayers()) recover(p);
}, 100);
