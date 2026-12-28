import { EasingType, HudVisibility, InputPermissionCategory, world } from "@minecraft/server";
import { KANJI, NAMES } from "./path_data.js";
import { RAD, dirt, facing, ground, later, onLoad, place, soil, sub, task, unit, up, dist, mix, wallAhead } from "./core.js";
import { WHITE, clearFog, fog, fx, gone, model, prop, shake, sound } from "./vfx.js";
import { aura, burst } from "./mahoraga_vfx.js";
import { spare } from "./traits.js";

export const BEAT = 31;
export const LONG = 84;
const FILM = "film";
const FAR = 6;
const NEED = 2.6;
const TURNS = [0, 40, -40, 80, -80, 130, -130, 180];
const LOCK = [InputPermissionCategory.Camera, InputPermissionCategory.LateralMovement, InputPermissionCategory.Jump, InputPermissionCategory.Sneak, InputPermissionCategory.Mount];
const SHOTS = [
  { t: 0, at: [2.2, 1.1, 1.95], look: [0, 0, 1.4], to: { at: [2.9, 0.3, 1.6], look: [0, 0, 1.3] }, secs: 1.45, ease: EasingType.InOutSine },
  { t: BEAT, at: [2.3, 0.9, 0.5], look: [0, -0.2, 1.45], to: { at: [3.7, 0.35, 0.8], look: [0, -0.82, 1.5] }, secs: 2.4, ease: EasingType.OutCubic },
];

function orbit(c, t) {
  const { dim, at } = c;
  if (t === 2) c.stars = [0, 1].map((tone) => model(dim, "orb", up(at, 1), { size: 0.1, tone, life: BEAT + 2 }));
  if (t > 2 && t < BEAT) {
    const k = (t - 2) / (BEAT - 2);
    const r = 1.7 * (1 - k * k) + 0.1;
    const turn = t * (9 + 16 * k);
    c.stars.forEach((e, i) => {
      const a = (turn + i * 180) * RAD;
      const spot = { x: at.x + Math.cos(a) * r, y: at.y + 1 + k * 1.5, z: at.z + Math.sin(a) * r };
      try {
        e?.teleport(spot);
      } catch {}
      prop(e, "size", 0.14 + 0.26 * Math.min(1, k * 2));
      if (t % 3 === 0) fx(dim, "flare", spot, i ? [1.0, 0.24, 0.18] : [0.3, 0.62, 1.0], { size: 0.9, life: 0.25 });
    });
  }
  if (t === BEAT) {
    c.stars?.forEach(gone);
    model(dim, "shell", up(at, 1), { size: 2.2, life: 24 });
    fx(dim, "flare", up(at, 2.4), [0.8, 0.42, 1.0], { size: 3.2, life: 0.5 }, true);
  }
}

const LOOKS = {
  sorcerer: {
    pose: "animation.jujutsu.player.vow_sorcerer", tone: "azure", hue: [0.36, 0.7, 1.0], bolt: "bolt", spark: [0.75, 0.92, 1.0], size: 1.7, code: "\u00a7b",
    first: [["hush", 1, 0.9], ["charge", 1.1, 1.15]], main: [["ignite", 1.3, 1.1], ["judge", 1, 1.35], ["gong", 1, 1.1]], brush: [3, 8, 13], stroke: ["swing", 0.8, 1.4],
  },
  curse: {
    pose: "animation.jujutsu.player.vow_curse", tone: "blood", hue: [1.0, 0.16, 0.1], bolt: "gloom", spark: [0.03, 0.0, 0.03], size: 1.5, code: "\u00a7c", smoke: [0.12, 0.02, 0.05],
    first: [["omen", 1.2, 0.8], ["grunt", 0.9, 0.7]], main: [["tear", 1.2, 0.7], ["crash", 1, 0.8], ["grunt", 1.4, 0.5]], brush: [3, 9], stroke: ["cleave", 0.7, 1.3],
  },
  gojo: {
    pose: "animation.jujutsu.player.vow_gojo", tone: "hollow", hue: [0.62, 0.42, 1.0], bolt: "bolt", spark: [0.8, 0.86, 1.0], size: 2.0, code: "\u00a7d", show: orbit,
    first: [["hush", 1, 0.8], ["merge", 1, 1.2]], main: [["open", 1.4, 0.8], ["erase", 0.9, 1.3], ["gong", 1, 0.8]], brush: [3, 9, 15], stroke: ["swing", 0.8, 1.3],
  },
};
const films = new Set();

export const watching = (p) => films.has(p.id);
export const caption = (path) => `${LOOKS[path].code}${KANJI[path]}  \u00a7f\u00a7l${NAMES[path]}`;
export const colour = (path) => LOOKS[path].code;

function reach(dim, from, yaw) {
  return wallAhead(dim, from, facing(yaw), FAR)?.d ?? FAR;
}

function stage(p) {
  if (!p.isOnGround || p.isInWater || p.getComponent("minecraft:riding")) return undefined;
  const from = up(p.location, 1.2);
  const yaw = p.getRotation().y;
  let best;
  for (const a of TURNS) {
    const d = reach(p.dimension, from, yaw + a);
    if (!best || d > best.d + 0.05) best = { d, yaw: yaw + a };
    if (d >= FAR - 0.2) break;
  }
  if (best.d < NEED) return undefined;
  const side = reach(p.dimension, up(p.location, 1.8), best.yaw - 90) >= Math.min(NEED, reach(p.dimension, up(p.location, 1.8), best.yaw + 90)) ? 1 : -1;
  return { yaw: best.yaw, side };
}

function view(c, spot) {
  const [f, r, h] = spot;
  return place(c.at, c.yaw, [f, r * c.side, h]);
}

function aim(c, shot, more) {
  const look = view(c, shot.look);
  let cam = view(c, shot.at);
  const d = dist(look, cam);
  const wall = wallAhead(c.dim, look, unit(sub(cam, look)), d + 0.3);
  if (wall) cam = mix(look, cam, Math.max(0.12, (wall.d - 0.35) / d));
  c.p.camera.setCamera("minecraft:free", { location: cam, facingLocation: look, ...more });
}

function film(c, t) {
  for (const s of SHOTS) {
    if (t === s.t) aim(c, s);
    if (t === s.t + 1) aim(c, s.to, { easeOptions: { easeTime: s.secs, easeType: s.ease } });
  }
}

export function release(p) {
  films.delete(p.id);
  try {
    p.setDynamicProperty(FILM, undefined);
  } catch {}
  try {
    p.camera.clear();
  } catch {}
  for (const k of LOCK) {
    try {
      p.inputPermissions.setPermissionCategory(k, true);
    } catch {}
  }
  try {
    p.onScreenDisplay.setHudVisibility(HudVisibility.Reset);
  } catch {}
}

function seize(c) {
  const { p } = c;
  films.add(p.id);
  p.setDynamicProperty(FILM, true);
  p.teleport(p.location, { rotation: { x: 0, y: c.yaw } });
  for (const k of LOCK) p.inputPermissions.setPermissionCategory(k, false);
  p.onScreenDisplay.setHudVisibility(HudVisibility.Hide);
  p.camera.fade({ fadeColor: { red: 0, green: 0, blue: 0 }, fadeTime: { fadeInTime: 0, holdTime: 0.15, fadeOutTime: 0.55 } });
  fog(p, c.path, LONG / 20);
}

function split({ dim, at, yaw, look: k }) {
  const g = ground(dim, at, 1, 4);
  if (!g) return;
  const spot = { x: g.x, y: g.y, z: g.z };
  const mud = dirt(soil(g.block));
  fx(dim, "scar", up(spot, 0.05), WHITE, { size: 2.8, life: 5, spin: yaw }, true);
  fx(dim, "crackle", up(spot, 0.08), k.hue, { size: 2.8, life: 2.2, spin: yaw }, true);
  fx(dim, "pool", up(spot, 0.11), k.hue, { size: 3.4, life: 1.6 });
  fx(dim, "ripple", up(spot, 0.14), k.hue, { size: 4.2, life: 0.6 }, true);
  fx(dim, "grit", spot, mud, { count: 22, size: 2.2, speed: 8 });
  fx(dim, "dust", spot, mud, { count: 12, size: 2.4 });
}

function light(c, t) {
  const { dim, at, look: k } = c;
  k.show?.(c, t);
  const mid = up(at, 1.25);
  if (t === 1) {
    aura(dim, at, k.tone, 2.4, 1.7);
    for (const [id, v, pitch] of k.first) sound(dim, id, at, v, pitch);
  }
  if (t >= 3 && t < BEAT - 2 && (t - 3) % 4 === 0) {
    fx(dim, "gather", mid, k.hue, { count: 12, time: 0.2, size: 1.5 + t * 0.06 });
    if (t > 12) fx(dim, k.bolt, mid, k.spark, { count: 3, time: 0.15, size: 1.7 });
  }
  if (t === BEAT) {
    if (c.film) burst(dim, up(at, 0.7), k.tone, 2.3, { ink: false });
    else fx(dim, "halo", mid, k.hue, { size: 3, life: 0.5 }, true);
    split(c);
    fx(dim, "shaft", at, k.hue, { count: 16, time: 1.6, size: 1.5, height: 7 }, true);
    fx(dim, "wind", up(at, 0.2), k.hue, { count: 18, size: 1.4, speed: 9 });
    if (k.smoke) fx(dim, "plume", at, k.smoke, { count: 10, size: 1.7 });
    for (const [id, v, pitch] of k.main) sound(dim, id, at, v, pitch);
    shake(dim, at, 0.9, 0.5, 20);
  }
  if (t === BEAT + 2) fx(dim, `oath_${c.path}`, c.film ? place(at, c.yaw, [-0.6, -2.0 * c.side, 1.95]) : place(at, c.yaw, [3, 0, 1.9]), WHITE, { size: k.size, life: 2.35 }, true);
  if (k.brush.includes(t - BEAT)) sound(dim, k.stroke[0], at, k.stroke[1], k.stroke[2] + (t - BEAT) * 0.02);
  if (t > BEAT && t < LONG - 10 && (t - BEAT) % 3 === 0) {
    fx(dim, "blaze", up(at, 0.15), k.hue, { count: 3, size: 1.5, speed: 3.4, dx: 0, dy: 1, dz: 0 });
    if (t % 2) fx(dim, k.bolt, up(at, 1), k.spark, { count: 2, time: 0.1, size: 2.2 });
    if (k.smoke && t % 2) fx(dim, "haze", at, k.smoke, { count: 2, size: 1.4 });
    if (t % 9 === 4) fx(dim, "mote", at, k.hue, { count: 9, time: 0.3, size: 1.5, speed: 2.4 });
  }
}

export function awaken(p, path, then = undefined) {
  if (films.has(p.id)) return;
  const id = p.id;
  const set = stage(p);
  const c = { p, path, film: !!set, dim: p.dimension, at: { ...p.location }, yaw: set?.yaw ?? p.getRotation().y, side: set?.side ?? 1, look: LOOKS[path] };
  spare(p, LONG + 20);
  task(
    (t) => {
      if (!p.isValid) return false;
      if (t === 0) {
        if (c.film) seize(c);
        try {
          p.playAnimation(c.look.pose, { controller: "jujutsu_pose", blendOutTime: 0.2 });
        } catch {}
      }
      light(c, t);
      if (c.film) film(c, t);
      if (t === BEAT + 4) p.onScreenDisplay.setActionBar(caption(path));
      return t < LONG;
    },
    LONG + 5,
    () => {
      films.delete(id);
      if (!p.isValid) return;
      if (c.film) {
        release(p);
        clearFog(p);
      }
      p.onScreenDisplay.setActionBar(caption(path));
      then?.();
    },
  );
}

const loose = (p) => {
  if (p.getDynamicProperty(FILM)) release(p);
};
world.afterEvents.playerSpawn.subscribe(({ player }) => {
  if (!films.has(player.id)) loose(player);
});
world.afterEvents.playerLeave.subscribe(({ playerId }) => films.delete(playerId));
onLoad(() => later(1, () => world.getAllPlayers().forEach(loose)));
