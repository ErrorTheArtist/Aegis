import { system, MolangVariableMap } from "@minecraft/server";
import { THEMES, PRESETS, DARK, CALM, LIFT, READS } from "./vfx_data.js";

const BUDGET = 72;
const SIGHT = 96;
let tick = -1;
let used = 0;
let turn = 0;

function room(core) {
  const t = system.currentTick;
  if (t !== tick) {
    tick = t;
    used = 0;
  }
  if (!core && used >= BUDGET) return false;
  used++;
  return true;
}

function watched(dim, loc) {
  try {
    return dim.getPlayers({ location: loc, maxDistance: SIGHT }).length > 0;
  } catch {
    return false;
  }
}

export function groundAt(dim, loc, depth = 6) {
  try {
    const hit = dim.getBlockFromRay({ x: loc.x, y: loc.y + 0.2, z: loc.z }, { x: 0, y: -1, z: 0 }, {
      maxDistance: depth + 0.2,
      includeLiquidBlocks: true,
      includePassableBlocks: false,
    });
    if (!hit) return undefined;
    return hit.block.location.y + hit.faceLocation.y;
  } catch {
    return undefined;
  }
}

function emit(dim, id, loc, vars, core) {
  if (!room(core)) return;
  try {
    const m = new MolangVariableMap();
    for (const k of READS[id]) if (vars[k] !== undefined) m.setFloat(`variable.${k}`, vars[k]);
    dim.spawnParticle(`truepiece:${id}`, loc, m);
  } catch {}
}

function unit(d) {
  const l = Math.hypot(d.x, d.y, d.z);
  return l > 1e-6 ? { x: d.x / l, y: d.y / l, z: d.z / l } : undefined;
}

export function vfx(dim, preset, loc, o = {}) {
  const layers = PRESETS[preset];
  if (!layers || !dim || !loc || !watched(dim, loc)) return;
  const th = THEMES[o.theme] ?? THEMES.azure;
  const size = o.size ?? 1;
  const len = o.len ?? 8;
  const dir = o.dir ? unit(o.dir) : undefined;
  const ground = o.ground ?? groundAt(dim, loc, o.depth ?? 6);
  turn = (turn + 137.5) % 360;
  for (const [pid, where, k, extra, core] of layers) {
    if ((where === "d" || where === "p") && !dir) continue;
    if (where === "g" && ground === undefined) continue;
    let ids = th.dark && DARK[pid] ? [pid, DARK[pid]] : [pid];
    if (th.calm) ids = ids.filter((x) => !CALM.includes(x));
    for (const id of ids) {
      const col = id === "fists" && th.skin ? th.skin : th.c;
      const vars = { size: size * k, r: col[0], g: col[1], b: col[2], r2: th.d[0], g2: th.d[1], b2: th.d[2], spin: turn, len, ...extra };
      if (dir) Object.assign(vars, { dx: dir.x, dy: dir.y, dz: dir.z });
      let at = loc;
      if ((where === "g" || where === "b") && ground !== undefined) at = { x: loc.x, y: ground + (LIFT[id] ?? 0.05), z: loc.z };
      else if (where === "u" && ground !== undefined) at = { x: loc.x, y: ground + 1, z: loc.z };
      if (where === "p") {
        const n = extra.n ?? 3;
        for (let i = 1; i <= n; i++) {
          const f = (len * i) / (n + 1);
          emit(dim, id, { x: at.x + dir.x * f, y: at.y + dir.y * f, z: at.z + dir.z * f }, vars, core);
        }
      } else emit(dim, id, at, vars, core);
    }
  }
}

export function vfxAt(e, preset, o = {}) {
  try {
    const l = e.location;
    vfx(e.dimension, preset, { x: l.x, y: l.y + (o.up ?? 1), z: l.z }, o);
  } catch {}
}
