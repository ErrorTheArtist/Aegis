import { BlockVolume, system, world } from "@minecraft/server";
import { flat, onLoad } from "./core.js";

const HOME = "home";
const SAVED = "beyond";
const AIR = "minecraft:air";
const FLOOR = "minecraft:barrier";
const LAMP = "minecraft:light_block_15";
const OURS = [FLOOR, LAMP];
const CELL = 8;
const TALL = 14;
const PACE = 8;
const ROOF = 128;
const WIDE = 90;
const LAMPS = [[2, 2], [5, 2], [2, 5], [5, 5]];
const places = new Set();

const save = () => world.setDynamicProperty(SAVED, places.size ? JSON.stringify([...places].filter((v) => v.tiles.size).map((v) => [v.dim.id, v.y, [...v.tiles]])) : undefined);

function empty(dim, at, y) {
  const x = Math.floor(at.x);
  const z = Math.floor(at.z);
  try {
    return !dim.containsBlock(new BlockVolume({ x: x - 20, y: y - 1, z: z - 20 }, { x: x + 20, y: y + TALL, z: z + 20 }), { excludeTypes: [AIR] }, true);
  } catch {
    return false;
  }
}

function firm(dim, at) {
  try {
    return dim.getBlock({ x: Math.floor(at.x), y: ROOF - 1, z: Math.floor(at.z) })?.isAir === false;
  } catch {
    return false;
  }
}

export function heaven(dim, at) {
  if (dim.id === "minecraft:nether") return firm(dim, at) ? ROOF : undefined;
  const { min, max } = dim.heightRange;
  for (let y = max - TALL - 2; y > max - 96 && y > min + 48; y -= TALL) if (empty(dim, at, y)) return y;
  return undefined;
}

export const crowded = (dim, at, far) => [...places].some((v) => v.dim.id === dim.id && flat(v.at, at) < far);
export const inside = (v, dim, at) => v.dim.id === dim.id && at.y > v.y - 2 && at.y < v.y + TALL && flat(v.at, at) < WIDE;

export function raise(dim, at, y) {
  const v = { dim, y, at: { x: at.x, y, z: at.z }, stone: dim.id === "minecraft:nether", tiles: new Set(), queue: [], over: false, wait: 0 };
  places.add(v);
  widen(v, at, 20);
  return v;
}

export function widen(v, at, r) {
  if (v.stone || v.over) return;
  const fresh = [];
  for (let x = Math.floor((at.x - r) / CELL); x <= Math.floor((at.x + r) / CELL); x++) {
    for (let z = Math.floor((at.z - r) / CELL); z <= Math.floor((at.z + r) / CELL); z++) {
      const key = `${x},${z}`;
      if (!v.tiles.has(key)) fresh.push([Math.hypot((x + 0.5) * CELL - at.x, (z + 0.5) * CELL - at.z), key]);
    }
  }
  if (!fresh.length) return;
  for (const [, key] of fresh.sort((a, b) => a[0] - b[0])) {
    v.tiles.add(key);
    v.queue.push(key);
  }
  save();
}

function block(v, key, y, h = 0) {
  const [x, z] = key.split(",").map((n) => Number(n) * CELL);
  return new BlockVolume({ x, y, z }, { x: x + CELL - 1, y: y + h, z: z + CELL - 1 });
}

function lay(v, key) {
  if (v.dim.containsBlock(block(v, key, v.y - 1, TALL + 1), { includeTypes: OURS })) {
    v.tiles.delete(key);
    return;
  }
  const only = { blockFilter: { includeTypes: [AIR] } };
  for (const y of [v.y - 1, v.y + TALL]) v.dim.fillBlocks(block(v, key, y), FLOOR, only);
  const { from } = block(v, key, v.y + 3);
  for (const [x, z] of LAMPS) {
    const at = { x: from.x + x, y: from.y, z: from.z + z };
    v.dim.fillBlocks(new BlockVolume(at, at), LAMP, only);
  }
}

function work(v) {
  const now = system.currentTick;
  if (now < v.wait) return;
  if (!v.over) {
    for (let i = 0; i < PACE && v.queue.length; i++) {
      const key = v.queue.shift();
      try {
        lay(v, key);
      } catch {
        v.queue.push(key);
        v.wait = now + 5;
        return;
      }
    }
    return;
  }
  let n = 0;
  for (const key of [...v.tiles]) {
    if (n++ >= PACE) break;
    try {
      v.dim.fillBlocks(block(v, key, v.y - 1, TALL + 1), AIR, { blockFilter: { includeTypes: OURS } });
      v.tiles.delete(key);
    } catch {
      v.tiles.delete(key);
      v.tiles.add(key);
      v.wait = now + 40;
    }
  }
  if (!v.tiles.size) places.delete(v);
  save();
}

export function fall(v, delay = 0) {
  v.over = true;
  v.queue = [];
  v.wait = system.currentTick + delay;
}

const read = (e) => {
  try {
    const [dim, x, y, z] = JSON.parse(String(e.getDynamicProperty(HOME)));
    return { dim: world.getDimension(dim), at: { x, y, z } };
  } catch {
    return undefined;
  }
};

function unseat(e) {
  try {
    e.getComponent("minecraft:riding")?.entityRidingOn.getComponent("minecraft:rideable")?.ejectRider(e);
  } catch {}
  try {
    e.getComponent("minecraft:rideable")?.ejectRiders();
  } catch {}
}

export function enter(v, e, mid) {
  const up = inside(v, e.dimension, e.location);
  const home = up ? mid : { ...e.location };
  const spot = { x: e.location.x, y: v.y, z: e.location.z };
  if (v.stone && !firm(v.dim, spot)) Object.assign(spot, { x: v.at.x, z: v.at.z });
  unseat(e);
  if (!read(e)) e.setDynamicProperty(HOME, JSON.stringify([v.dim.id, home.x, home.y, home.z]));
  if (!up) e.teleport(spot, { keepVelocity: false });
  return { spot: up ? { ...e.location } : spot, home };
}

export function leave(e) {
  const home = read(e);
  if (!home) return false;
  try {
    e.teleport(home.at, { dimension: home.dim, keepVelocity: false });
    e.setDynamicProperty(HOME, undefined);
    return true;
  } catch {
    return false;
  }
}

export function gather(v, to) {
  let all = [];
  try {
    all = v.dim.getEntities({ location: v.at, maxDistance: WIDE + TALL, excludeFamilies: ["jujutsu_fx"] });
  } catch {}
  for (const e of all) {
    if (!e.isValid || !inside(v, e.dimension, e.location) || leave(e) || e.typeId === "minecraft:player") continue;
    try {
      e.teleport(to(e.location), { keepVelocity: false });
    } catch {}
  }
}

const lost = (e) => read(e) && ![...places].some((v) => !v.over && inside(v, e.dimension, e.location));
const rescue = (e) => {
  try {
    if (lost(e)) leave(e);
  } catch {}
};

world.afterEvents.playerSpawn.subscribe(({ player, initialSpawn }) => {
  if (initialSpawn) leave(player);
  else player.setDynamicProperty(HOME, undefined);
});
world.afterEvents.entityLoad.subscribe(({ entity }) => rescue(entity));

system.runInterval(() => {
  for (const v of [...places]) work(v);
}, 1);

onLoad(() => {
  let old = [];
  try {
    old = JSON.parse(String(world.getDynamicProperty(SAVED) ?? "[]"));
  } catch {}
  for (const [dim, y, tiles] of old) {
    places.add({ dim: world.getDimension(dim), y, at: { x: 1e9, y, z: 1e9 }, tiles: new Set(tiles), queue: [], over: true, wait: 0 });
  }
  for (const d of ["overworld", "nether", "the_end"]) {
    try {
      for (const e of world.getDimension(d).getEntities()) rescue(e);
    } catch {}
  }
});
