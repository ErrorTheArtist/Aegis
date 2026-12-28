import { dirt, ground, liquid, rand, soil, up } from "./core.js";
import { AMBER, DEEP, GOLD, HOLY, VOID, WHITE, fx, model, ring, shake, sound } from "./vfx.js";

const SPRAY = [0.8, 0.93, 1.0];
const COL = { holy: [HOLY, DEEP], gilt: [GOLD, AMBER], void: [VOID, VOID], azure: [[0.36, 0.7, 1.0], [0.12, 0.36, 1.0]], blood: [[1.0, 0.2, 0.12], [0.62, 0.02, 0.05]], lapse: [[0.3, 0.62, 1.0], [0.08, 0.26, 1.0]], reversal: [[1.0, 0.26, 0.18], [0.85, 0.03, 0.1]], hollow: [[0.8, 0.42, 1.0], [0.46, 0.08, 0.96]], space: [[0.72, 0.82, 1.0], [0.3, 0.34, 0.95]] };
export const colour = (tone) => COL[tone][0];

export function ignite(dim, at, tone, size = 1) {
  const [c, d] = COL[tone];
  fx(dim, "flare", at, c, { size: 3.4 * size, life: 0.5 }, true);
  fx(dim, "nova", at, d, { size: 2.8 * size, life: 0.4 });
  fx(dim, "halo", at, c, { size: 2.6 * size, life: 0.35 });
  fx(dim, "spark", at, c, { count: 16, size: 0.45, speed: 8 });
}

export function burst(dim, at, tone, size, { ink = true, bolts = true } = {}) {
  const [c, d] = COL[tone];
  if (ink) fx(dim, "ink", up(at, size * 0.18), WHITE, { size: size * 0.8 }, true);
  fx(dim, "flare", up(at, size * 0.2), c, { size: size * 1.6, life: 0.55 }, true);
  fx(dim, "nova", up(at, size * 0.2), d, { size: size * 1.25, life: 0.6 }, true);
  fx(dim, "halo", up(at, size * 0.2), c, { size: size * 1.1, life: 0.45 });
  fx(dim, "spark", up(at, 0.5), c, { count: 26, size: 0.32 + size * 0.07, speed: 6 + size * 1.7 });
  if (bolts) fx(dim, "bolt", up(at, size * 0.3), c, { count: 14, time: 0.4, size: size * 1.0 });
}

export function quake(dim, at, tone, size, { big = false, crater = 0, debris = 0 } = {}) {
  const g = ground(dim, at);
  if (!g) return undefined;
  const [c] = COL[tone];
  const n = soil(g.block);
  const spot = { x: g.x, y: g.y, z: g.z };
  if (liquid(g.block)) {
    fx(dim, "ripple", up(spot, 0.14), c, { size: size * 1.35, life: 0.5 }, true);
    fx(dim, "dust", spot, SPRAY, { count: 18, size }, true);
    fx(dim, "plume", spot, SPRAY, { count: big ? 22 : 12, size: size * 1.1 });
    return { at: spot, soil: n };
  }
  const mud = dirt(n);
  const spin = rand(0, 360);
  fx(dim, "scar", up(spot, 0.05), WHITE, { size: size * 0.95, life: 5, spin }, true);
  fx(dim, "crackle", up(spot, 0.08), c, { size: size * 0.95, life: 1.5, spin }, true);
  fx(dim, "pool", up(spot, 0.11), c, { size: size * 1.2, life: 0.8 });
  fx(dim, "ripple", up(spot, 0.14), c, { size: size * 1.35, life: 0.5 }, true);
  fx(dim, "dust", spot, mud, { count: big ? 22 : 14, size }, true);
  fx(dim, "plume", spot, mud, { count: big ? 18 : 9, size: size * 0.95 });
  fx(dim, "grit", spot, mud, { count: big ? 34 : 18, size, speed: 5 + size * 0.75 });
  if (big) fx(dim, "haze", spot, mud, { count: 9, size });
  if (crater) model(dim, "crater", spot, { size: crater, tone: n, yaw: rand(-180, 180), life: 84 });
  if (debris) model(dim, "debris", spot, { size: debris, tone: n, yaw: rand(-180, 180), life: 76 });
  return { at: spot, soil: n };
}

export function aura(dim, at, tone, size, secs, seal = true) {
  const [c, d] = COL[tone];
  const g = ground(dim, at, 1, 4);
  const low = g ? { x: at.x, y: g.y + 0.07, z: at.z } : at;
  if (seal && g) fx(dim, "seal", low, c, { size, life: secs, spin: rand(0, 360), rate: 40 }, true);
  fx(dim, "swirl", low, c, { count: 34, time: secs * 0.8, size: size * 0.8, height: 5 });
  fx(dim, "shaft", low, d, { count: 12, time: secs * 0.8, size: size * 0.8, height: 5 });
  fx(dim, "mote", low, c, { count: 30, time: secs * 0.8, size: size * 0.9, speed: 2.4 });
}

export function rend(dim, at, yaw) {
  const g = ground(dim, at, 4, 7);
  if (!g) return undefined;
  const n = soil(g.block);
  const spot = { x: g.x, y: g.y, z: g.z };
  if (liquid(g.block)) {
    fx(dim, "plume", spot, SPRAY, { count: 12, size: 3.2 });
    fx(dim, "spark", up(spot, 0.6), HOLY, { count: 9, size: 0.4, speed: 12 });
    return spot;
  }
  model(dim, "rend", spot, { yaw, tone: n, size: rand(0.98, 1.16), life: 66 });
  fx(dim, "grit", spot, dirt(n), { count: 9, size: 2.5, speed: 9 });
  fx(dim, "dust", spot, dirt(n), { count: 5, size: 2.8 });
  fx(dim, "spark", up(spot, 0.6), HOLY, { count: 7, size: 0.4, speed: 12 });
  return spot;
}

export function strike(dim, at, tone, size, volume = 1) {
  const g = ground(dim, at, 6, 14);
  const spot = g ? { x: g.x, y: g.y, z: g.z } : at;
  const [c, d] = COL[tone];
  model(dim, "pillar", spot, { size, tone: tone === "gilt" ? 1 : 0, yaw: rand(-180, 180), life: 22 });
  fx(dim, "flare", up(spot, 1.2 * size), c, { size: 6.5 * size, life: 0.5 }, true);
  fx(dim, "nova", up(spot, 1.0 * size), d, { size: 4.6 * size, life: 0.5 });
  fx(dim, "ripple", up(spot, 0.14), c, { size: 5.2 * size, life: 0.5 }, true);
  const wet = g && liquid(g.block);
  if (g && !wet) {
    fx(dim, "crackle", up(spot, 0.08), c, { size: 3.4 * size, life: 1.2, spin: rand(0, 360) });
    fx(dim, "scar", up(spot, 0.05), WHITE, { size: 3.2 * size, life: 4, spin: rand(0, 360) });
  }
  fx(dim, "spark", up(spot, 0.5), c, { count: 20, size: 0.5, speed: 13 });
  fx(dim, "bolt", up(spot, 1.6 * size), c, { count: 9, time: 0.35, size: 4.5 * size });
  if (g) {
    fx(dim, "dust", spot, wet ? SPRAY : dirt(soil(g.block)), { count: 12, size: 3.6 * size });
    if (!wet) fx(dim, "grit", spot, dirt(soil(g.block)), { count: 14, size: 2.4 * size, speed: 10 });
  }
  sound(dim, "beam", spot, volume, rand(0.92, 1.1));
  shake(dim, spot, 0.7 * size, 0.35, 26);
  return spot;
}

export function shatter(dim, at, size) {
  fx(dim, "shard", at, WHITE, { count: 22, size, speed: 7 });
  fx(dim, "flare", at, VOID, { size: size * 2.2, life: 0.35 }, true);
  fx(dim, "halo", at, WHITE, { size: size * 1.7, life: 0.3 });
  fx(dim, "lance", at, VOID, { count: 16, size: 1.6, speed: 16, spread: 2.4, dx: 0, dy: 0.2, dz: 0 });
}

export function trail(dim, a, b, tone, size = 1) {
  const [c, d] = COL[tone];
  const way = { x: b.x - a.x, y: b.y - a.y, z: b.z - a.z };
  const n = Math.hypot(way.x, way.y, way.z) || 1;
  fx(dim, "lance", a, c, { count: 6, size: 0.9 * size, speed: 5, spread: 0.18, dx: way.x / n, dy: way.y / n, dz: way.z / n });
  fx(dim, "spark", b, d, { count: 8, size: 0.4 * size, speed: 6 });
}

export function windRing(dim, at, tone, size, speed = 9) {
  fx(dim, "wind", up(at, 0.2), colour(tone), { count: 16, size, speed });
}

export function blow(dim, at, heavy) {
  fx(dim, "flare", at, HOLY, { size: heavy ? 4.6 : 3.2, life: 0.3 }, true);
  fx(dim, "halo", at, WHITE, { size: heavy ? 3 : 2, life: 0.25 });
  fx(dim, "spark", at, HOLY, { count: heavy ? 18 : 10, size: 0.4, speed: 8 });
  fx(dim, "cut", at, WHITE, { count: 3, time: 0.05, size: 2.4 });
}

export function fall(dim, at) {
  const mid = up(at, 2.2);
  burst(dim, up(at, 1.2), "gilt", 7, { ink: false });
  ring(dim, up(at, 0.08), "gilt", 1.6, 26);
  fx(dim, "gilt", up(at, 4.2), GOLD, { count: 48, size: 2.4, speed: 8 }, true);
  fx(dim, "feather", mid, WHITE, { count: 34, size: 2.6, speed: 5 }, true);
  fx(dim, "shaft", at, GOLD, { count: 18, time: 1.2, size: 4, height: 9 }, true);
  sound(dim, "gong", at, 2, 0.5);
  sound(dim, "shatter", at, 2, 0.6);
  shake(dim, at, 2, 0.8, 44);
}
