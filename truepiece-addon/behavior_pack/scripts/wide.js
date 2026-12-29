import { EasingType, system, world } from "@minecraft/server";
import { add, mul, norm, pget, pset, rayBlock, sub, task, valid } from "./core.js";
import { filmHooks } from "./cinematic.js";
import { VIEW } from "./dragon_view.js";

const FREE = "minecraft:free";
const wide = new Map();
export const VIEWS = ["Far behind the dragon", "Far behind the dragon (backup camera)", "The game's own camera"];
export const viewOf = (p) => Math.min(VIEWS.length - 1, Math.max(0, Math.floor(Number(pget(p, "dragon_view", 0)) || 0)));
export const wideNow = (p) => wide.has(p?.id);

const pivotOf = (p) => add(p.location, { x: 0, y: VIEW.up, z: 0 });

function openRoom(dim, from, dir, far) {
  const hit = rayBlock(dim, from, dir, far);
  return hit ? Math.max(1, hit.dist - 0.6) : far;
}

function followFree(p, st) {
  const dir = p.getViewDirection();
  const base = p.location;
  const lift = openRoom(p.dimension, add(base, { x: 0, y: 1.6, z: 0 }), { x: 0, y: 1, z: 0 }, VIEW.up - 1.6) + 1.6;
  const pivot = add(base, { x: 0, y: lift, z: 0 });
  const room = openRoom(p.dimension, pivot, mul(dir, -1), VIEW.radius);
  st.far = st.far === undefined || room < st.far ? room : st.far + (room - st.far) * 0.15;
  p.camera.setCamera(FREE, {
    location: add(pivot, mul(dir, -st.far)),
    facingLocation: add(pivot, mul(dir, 4)),
    easeOptions: { easeTime: 0.1, easeType: EasingType.Linear },
  });
}

function start(p, st) {
  st.far = undefined;
  if (st.kind === 0) {
    try {
      p.camera.setCamera(VIEW.preset);
      return;
    } catch {
      st.kind = 1;
    }
  }
  task(() => {
    if (!valid(p) || wide.get(p.id) !== st) return false;
    try {
      followFree(p, st);
    } catch {}
  }, 20 * 3600);
}

export function openWide(p) {
  const kind = viewOf(p);
  if (kind === 2) return;
  const st = { kind };
  wide.set(p.id, st);
  pset(p, "wide", true);
  start(p, st);
}

export function closeWide(p) {
  const was = wide.delete(p.id);
  if (!valid(p) || (!was && !pget(p, "wide", false))) return;
  pset(p, "wide", undefined);
  try {
    p.camera.clear();
  } catch {}
}

export function setView(p, kind) {
  pset(p, "dragon_view", kind);
}

export function aimFrom(p, from, far = 48) {
  const dir = p.getViewDirection();
  if (!wide.has(p.id)) return dir;
  const pivot = pivotOf(p);
  const reach = rayBlock(p.dimension, pivot, dir, far)?.dist ?? far;
  return norm(sub(add(pivot, mul(dir, Math.max(reach, 12))), from));
}

filmHooks.start.push((p) => wide.delete(p.id));

world.afterEvents.playerSpawn.subscribe(({ player: p }) => {
  if (!wide.has(p.id)) closeWide(p);
});

world.afterEvents.playerDimensionChange.subscribe(({ player: p }) => {
  system.runTimeout(() => {
    const st = valid(p) ? wide.get(p.id) : undefined;
    if (st?.kind !== 0) return;
    try {
      p.camera.setCamera(VIEW.preset);
    } catch {}
  }, 20);
});

world.beforeEvents.playerLeave.subscribe(({ player: p }) => {
  wide.delete(p.id);
});
