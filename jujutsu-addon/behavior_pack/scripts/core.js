import { world, system, GameMode } from "@minecraft/server";

export const NS = "jujutsu:";
const tasks = new Set();

system.runInterval(() => {
  for (const t of [...tasks]) {
    let keep = false;
    try {
      keep = t.f(t.age++) !== false && t.age <= t.max;
    } catch (e) {
      console.warn(`jujutsu: ${e}\n${e?.stack ?? ""}`);
    }
    if (!keep) {
      tasks.delete(t);
      t.end?.();
    }
  }
}, 1);

export function task(f, max = 1200, end = undefined) {
  tasks.add({ f, age: 0, max, end });
}

export function later(ticks, f) {
  task((t) => {
    if (t < ticks) return true;
    f();
    return false;
  }, ticks + 2);
}

export const add = (a, b) => ({ x: a.x + b.x, y: a.y + b.y, z: a.z + b.z });
export const sub = (a, b) => ({ x: a.x - b.x, y: a.y - b.y, z: a.z - b.z });
export const mul = (a, k) => ({ x: a.x * k, y: a.y * k, z: a.z * k });
export const mix = (a, b, k) => ({ x: a.x + (b.x - a.x) * k, y: a.y + (b.y - a.y) * k, z: a.z + (b.z - a.z) * k });
export const up = (a, h) => ({ x: a.x, y: a.y + h, z: a.z });
export const len = (a) => Math.hypot(a.x, a.y, a.z);
export const dist = (a, b) => len(sub(a, b));
export const flat = (a, b) => Math.hypot(a.x - b.x, a.z - b.z);
export const unit = (a) => {
  const n = len(a);
  return n > 1e-6 ? mul(a, 1 / n) : { x: 0, y: 0, z: 1 };
};
export const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
export const rand = (a, b) => a + Math.random() * (b - a);
export const RAD = Math.PI / 180;
export const wrap = (a) => ((((a + 180) % 360) + 360) % 360) - 180;
export const yawTo = (a, b) => Math.atan2(-(b.x - a.x), b.z - a.z) / RAD;
export const facing = (yaw) => ({ x: -Math.sin(yaw * RAD), y: 0, z: Math.cos(yaw * RAD) });
export const beside = (yaw) => ({ x: -Math.cos(yaw * RAD), y: 0, z: -Math.sin(yaw * RAD) });

export function place(origin, yaw, [f, r, h]) {
  const a = facing(yaw);
  const b = beside(yaw);
  return { x: origin.x + a.x * f + b.x * r, y: origin.y + h, z: origin.z + a.z * f + b.z * r };
}

export function players(dim, at = undefined, r = 96) {
  try {
    return dim.getPlayers(at ? { location: at, maxDistance: r } : {});
  } catch {
    return [];
  }
}

export function alive(e) {
  try {
    return !!e?.isValid && (e.getComponent("minecraft:health")?.currentValue ?? 0) > 0;
  } catch {
    return false;
  }
}

export function fighting(p) {
  if (p.typeId !== "minecraft:player") return true;
  const m = p.getGameMode();
  return m !== GameMode.Creative && m !== GameMode.Spectator;
}

export function undead(e) {
  try {
    return e.matches({ families: ["undead"] });
  } catch {
    return false;
  }
}

export const chest = (e) => {
  const h = e.getHeadLocation();
  return { x: h.x, y: (e.location.y + h.y) / 2 + 0.2, z: h.z };
};

export function sees(dim, from, to) {
  const d = sub(to, from);
  const n = len(d);
  if (n < 0.5) return true;
  try {
    return !dim.getBlockFromRay(from, unit(d), { maxDistance: n - 0.4, includePassableBlocks: false, includeLiquidBlocks: false });
  } catch {
    return false;
  }
}

export function wallAhead(dim, from, dir, far) {
  try {
    const hit = dim.getBlockFromRay(from, dir, { maxDistance: far, includePassableBlocks: false, includeLiquidBlocks: false });
    if (!hit) return undefined;
    const at = add(hit.block.location, hit.faceLocation);
    return { at, d: dist(from, at) };
  } catch {
    return undefined;
  }
}

export function ground(dim, at, above = 3, below = 9) {
  try {
    const from = up(at, above);
    const hit = dim.getBlockFromRay(from, { x: 0, y: -1, z: 0 }, { maxDistance: above + below, includePassableBlocks: false, includeLiquidBlocks: true });
    if (!hit || hit.block.typeId === "minecraft:barrier") return undefined;
    return { x: at.x, y: hit.block.location.y + hit.faceLocation.y, z: at.z, block: hit.block.typeId };
  } catch {
    return undefined;
  }
}

export const shields = [];
export const stopped = new Map();
const marks = new Map();
export const marked = (e) => (marks.get(e.id)?.tick === system.currentTick ? marks.get(e.id).name : undefined);

export function hit(e, name, amount, options) {
  if (marks.size > 300) marks.clear();
  marks.set(e.id, { name, tick: system.currentTick });
  try {
    return e.applyDamage(amount, options);
  } catch {
    return false;
  }
}

const SOIL = [
  [/deepslate|obsidian|bedrock|tuff|coal_block|sculk/, 6],
  [/snow|ice|calcite|quartz|diorite/, 3],
  [/nether|crimson|warped|magma|soul|basalt|blackstone|shroomlight|lava/, 4],
  [/end_|purpur|chorus/, 5],
  [/sand|gravel|suspicious/, 2],
  [/grass|dirt|podzol|mycelium|moss|farmland|mud|leaves|log|wood|planks|path|clay|roots|hay/, 0],
];
const DIRT = [
  [0.62, 0.5, 0.36],
  [0.62, 0.61, 0.6],
  [0.86, 0.78, 0.58],
  [0.93, 0.96, 1.0],
  [0.5, 0.24, 0.23],
  [0.88, 0.87, 0.66],
  [0.38, 0.38, 0.42],
];

export function soil(block) {
  const id = String(block ?? "");
  for (const [re, n] of SOIL) if (re.test(id)) return n;
  return 1;
}
export const liquid = (block) => /water|lava/.test(String(block ?? ""));
export const dirt = (n) => DIRT[n] ?? DIRT[1];

export function onLoad(f) {
  world.afterEvents.worldLoad.subscribe(() => system.run(f));
}
