import { HudElement, HudVisibility, InputMode, InputPermissionCategory, world } from "@minecraft/server";
import { dist, facing, later, mix, onLoad, sub, unit, up, wallAhead } from "./core.js";

const FILM = "film";
const FAR = 6;
const NEED = 2.6;
const CLEAR = 1.4;
const TURNS = [0, 40, -40, 80, -80, 130, -130, 180];
const LOCK = [InputPermissionCategory.Camera, InputPermissionCategory.LateralMovement, InputPermissionCategory.Jump, InputPermissionCategory.Sneak, InputPermissionCategory.Mount];
const TOUCHED = Object.values(HudElement).filter((v) => typeof v === "number" && v !== HudElement.TouchControls);
const films = new Map();

export const watching = (p) => films.has(p.id);
export const screen = (p) => films.get(p.id) ?? "n";
export const show = (p, code) => films.has(p.id) && films.set(p.id, code);

function reach(dim, from, yaw, crowd) {
  const d = facing(yaw);
  const wall = wallAhead(dim, from, d, FAR)?.d ?? FAR;
  const near = crowd.map((e) => {
    const x = e.x - from.x;
    const z = e.z - from.z;
    const along = x * d.x + z * d.z;
    return along > 0 && along < 4.4 && Math.abs(x * d.z - z * d.x) < CLEAR ? Math.max(0, along - 1) : FAR;
  });
  return Math.min(wall, ...near);
}

export function stage(p, crowd = []) {
  if (!p.isOnGround || p.isInWater || p.getComponent("minecraft:riding")) return undefined;
  const from = up(p.location, 1.2);
  const yaw = p.getRotation().y;
  const find = (others) => {
    let best;
    for (const a of TURNS) {
      const d = reach(p.dimension, from, yaw + a, others);
      if (!best || d > best.d + 0.05) best = { d, yaw: yaw + a };
      if (d >= FAR - 0.2) break;
    }
    return best;
  };
  let best = find(crowd);
  if (best.d < NEED && crowd.length) best = find([]);
  if (best.d < NEED) return undefined;
  const beside = (a) => reach(p.dimension, up(p.location, 1.8), best.yaw + a, []);
  return { yaw: best.yaw, side: beside(-90) >= Math.min(NEED, beside(90)) ? 1 : -1 };
}

export function clearView(dim, cam, look) {
  const d = dist(look, cam);
  const wall = wallAhead(dim, look, unit(sub(cam, look)), d + 0.3);
  return wall ? mix(look, cam, Math.max(0.12, (wall.d - 0.35) / d)) : cam;
}

const touch = (p) => {
  try {
    return p.inputInfo.lastInputModeUsed === InputMode.Touch;
  } catch {
    return false;
  }
};

export function seize(p, { yaw, code = "n", sneak = false } = {}) {
  films.set(p.id, code);
  p.setDynamicProperty(FILM, true);
  if (yaw !== undefined) p.teleport(p.location, { rotation: { x: 0, y: yaw } });
  for (const k of LOCK) if (!sneak || k !== InputPermissionCategory.Sneak) p.inputPermissions.setPermissionCategory(k, false);
  if (sneak && touch(p)) p.onScreenDisplay.setHudVisibility(HudVisibility.Hide, TOUCHED);
  else p.onScreenDisplay.setHudVisibility(HudVisibility.Hide);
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

export const forget = (id) => films.delete(id);

const loose = (p) => {
  if (p.getDynamicProperty(FILM)) release(p);
};
world.afterEvents.playerSpawn.subscribe(({ player }) => {
  if (!films.has(player.id)) loose(player);
});
world.afterEvents.playerLeave.subscribe(({ playerId }) => films.delete(playerId));
onLoad(() => later(1, () => world.getAllPlayers().forEach(loose)));
