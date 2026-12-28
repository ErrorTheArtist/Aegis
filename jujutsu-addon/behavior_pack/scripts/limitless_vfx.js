import { add, dirt, ground, len, liquid, mul, rand, soil, sub, up } from "./core.js";
import { WHITE, fx, model, shake, sound } from "./vfx.js";
import { burst, quake } from "./mahoraga_vfx.js";

export const BLUE = [0.3, 0.62, 1.0];
export const RED = [1.0, 0.26, 0.18];
export const PURPLE = [0.8, 0.42, 1.0];
export const SPACE = [0.72, 0.82, 1.0];
export const TAIL = 5.2;
const DEEP = [0.08, 0.26, 1.0];
const VIOLET = [0.46, 0.08, 0.96];

export const angles = (d) => ({ yaw: Math.atan2(-d.x, d.z) * (180 / Math.PI), pitch: -Math.asin(Math.max(-1, Math.min(1, d.y))) * (180 / Math.PI) });

export function opened(dim, p) {
  const at = up(p.location, 0.95);
  model(dim, "shell", at, { size: 1.9, life: 22 });
  fx(dim, "ripple", up(p.location, 0.1), BLUE, { size: 3.4, life: 0.5 }, true);
  fx(dim, "mote", p.location, SPACE, { count: 12, time: 0.3, size: 1.3, speed: 1.6 });
  sound(dim, "open", at, 1.1, 1.1);
}

export function closed(dim, p, broken) {
  const at = up(p.location, 1);
  if (!broken) {
    fx(dim, "ripple", up(p.location, 0.1), BLUE, { size: 1.8, life: 0.4 });
    sound(dim, "close", at, 0.9, 1);
    return;
  }
  fx(dim, "shard", at, WHITE, { count: 26, size: 1.3, speed: 6 }, true);
  fx(dim, "halo", at, BLUE, { size: 3, life: 0.35 }, true);
  sound(dim, "shatter", at, 1.4, 1.2);
  shake(dim, at, 0.5, 0.25, 8);
}

export function touched(dim, mid, dir, size = 1, cracked = false) {
  const at = add(mid, mul(dir, 1.05));
  model(dim, "veil", at, { ...angles(dir), size, life: 12 });
  fx(dim, "spark", at, SPACE, { count: 6, size: 0.25, speed: 3 });
  sound(dim, "stop", at, 0.8, rand(0.9, 1.15));
  if (!cracked) return;
  fx(dim, "shard", at, WHITE, { count: 7, size: 0.5, speed: 4 });
  sound(dim, "tear", at, 0.7, 1.2);
}

export function stepped(dim, from, to, dir) {
  const mid = up(from, 1);
  const end = up(to, 1);
  fx(dim, "gather", mid, BLUE, { count: 18, time: 0.12, size: 2.2 }, true);
  fx(dim, "halo", mid, BLUE, { size: 1.8, life: 0.25 }, true);
  fx(dim, "flare", mid, DEEP, { size: 2.2, life: 0.3 });
  model(dim, "wake", end, { ...angles(dir), size: Math.min(2.2, Math.max(0.4, len(sub(to, from)) / TAIL)), tone: 0, life: 7 });
  fx(dim, "lance", mid, BLUE, { count: 14, size: 1.5, speed: 26, spread: 0.12, dx: dir.x, dy: dir.y, dz: dir.z }, true);
  fx(dim, "halo", end, SPACE, { size: 2.2, life: 0.3 }, true);
  fx(dim, "ripple", up(to, 0.1), BLUE, { size: 2.2, life: 0.4 }, true);
  fx(dim, "bolt", up(to, 0.3), BLUE, { count: 5, time: 0.2, size: 0.8 });
  const eye = up(to, 1.62);
  const front = add(eye, mul(dir, 4.5));
  fx(dim, "gather", front, SPACE, { count: 26, time: 0.14, size: 3.6 }, true);
  fx(dim, "halo", front, BLUE, { size: 3.4, life: 0.4 }, true);
  fx(dim, "halo", add(eye, mul(dir, 7)), SPACE, { size: 1.6, life: 0.28 });
  fx(dim, "bolt", add(eye, mul(dir, 3.4)), BLUE, { count: 6, time: 0.16, size: 1.5 });
  fx(dim, "swirl", up(to, 0.05), BLUE, { count: 12, time: 0.2, size: 1.7, height: 1.6 });
  sound(dim, "blink", mid, 0.9, 1);
  sound(dim, "blink", end, 1, 1.15);
}

export function pulling(dim, at, t, size) {
  if (t % 3 === 0) fx(dim, "gather", at, BLUE, { count: 16, time: 0.2, size: 3.4 * size }, true);
  if (t % 4 === 1) fx(dim, "bolt", at, SPACE, { count: 3, time: 0.15, size: 1.7 * size });
  if (t % 6 === 2) {
    const g = ground(dim, at, 0.5, 6);
    if (!g) return;
    const spot = { x: g.x, y: g.y, z: g.z };
    fx(dim, "swirl", spot, BLUE, { count: 12, time: 0.3, size: 2.6, height: Math.max(1.2, at.y - g.y + 0.5) });
    if (!liquid(g.block)) fx(dim, "grit", spot, dirt(soil(g.block)), { count: 6, size: 2.4, speed: 5 });
    fx(dim, "pool", up(spot, 0.1), DEEP, { size: 3.2, life: 0.4 });
  }
}

export function crushed(dim, at) {
  fx(dim, "gather", at, SPACE, { count: 34, time: 0.12, size: 5.5 }, true);
  burst(dim, { x: at.x, y: at.y - 0.8, z: at.z }, "lapse", 4.2, { ink: true });
  model(dim, "shell", at, { size: 3.2, life: 22 });
  quake(dim, at, "lapse", 4.6);
  sound(dim, "crash", at, 1.3, 1.25);
  sound(dim, "sever", at, 1, 1.35);
  shake(dim, at, 1.5, 0.4, 26);
}

export function kindled(dim, at, k) {
  fx(dim, "gather", at, RED, { count: 9, time: 0.15, size: 0.9 + k * 0.6 });
  fx(dim, "bolt", at, RED, { count: 3, time: 0.12, size: 0.5 + k * 0.6 });
}

export function fired(dim, at, dir) {
  const far = add(at, mul(dir, 2.4));
  fx(dim, "flare", far, RED, { size: 2.6, life: 0.22 }, true);
  fx(dim, "halo", far, RED, { size: 2.4, life: 0.3 }, true);
  fx(dim, "lance", far, RED, { count: 22, size: 1.3, speed: 22, spread: 0.6, dx: dir.x, dy: dir.y, dz: dir.z }, true);
  sound(dim, "repel", at, 1.5, 1.1);
  sound(dim, "beam", at, 0.8, 1.3);
  shake(dim, at, 0.8, 0.25, 10);
}

export function repelled(dim, at, dir) {
  burst(dim, { x: at.x, y: at.y - 0.9, z: at.z }, "reversal", 5.4);
  fx(dim, "blaze", at, RED, { count: 14, size: 3, speed: 9, dx: dir.x * 0.4, dy: 0.5, dz: dir.z * 0.4 }, true);
  quake(dim, at, "reversal", 5.2, { big: true, crater: 0.5, debris: 0.8 });
  sound(dim, "repel", at, 2, 0.8);
  sound(dim, "crash", at, 1.4, 1.05);
  shake(dim, at, 2, 0.45, 32);
}

export function merging(dim, at, t, k) {
  if (t % 3 === 0) {
    fx(dim, "gather", at, t % 2 ? BLUE : RED, { count: 14, time: 0.18, size: 2.4 + k * 2 });
    fx(dim, "bolt", at, PURPLE, { count: 4 + Math.round(k * 5), time: 0.15, size: 1.4 + k * 1.6 });
  }
}

export function joined(dim, at) {
  fx(dim, "ink", at, WHITE, { size: 1.6 }, true);
  fx(dim, "halo", at, PURPLE, { size: 2.4, life: 0.35 }, true);
  sound(dim, "gong", at, 1.4, 0.6);
  sound(dim, "merge", at, 1.6, 0.8);
  shake(dim, at, 0.9, 0.4, 16);
}

export function loosed(dim, at, dir) {
  const far = add(at, mul(dir, 3));
  fx(dim, "ink", far, WHITE, { size: 4.4 }, true);
  fx(dim, "flare", far, PURPLE, { size: 4.6, life: 0.25 }, true);
  fx(dim, "nova", far, VIOLET, { size: 4, life: 0.4 }, true);
  fx(dim, "lance", far, PURPLE, { count: 30, size: 2.2, speed: 26, spread: 0.7, dx: dir.x, dy: dir.y, dz: dir.z }, true);
  sound(dim, "erase", at, 2.4, 1);
  sound(dim, "sever", at, 1.4, 0.7);
  shake(dim, at, 2.6, 0.7, 40);
}

export function signed(dim, at) {
  fx(dim, "halo", at, SPACE, { size: 0.9, life: 0.4 }, true);
  fx(dim, "mote", at, SPACE, { count: 10, time: 0.6, size: 0.5, speed: 0.8 });
  sound(dim, "merge", at, 1.4, 0.7);
}

export function erasing(dim, at, dir, t) {
  fx(dim, "bolt", at, PURPLE, { count: 5, time: 0.1, size: 5.5 });
  if (t % 2 === 0) fx(dim, "gather", at, PURPLE, { count: 14, time: 0.12, size: 5 });
  if (t % 2) fx(dim, "blaze", at, VIOLET, { count: 6, size: 3.4, speed: 5, dx: -dir.x, dy: -dir.y, dz: -dir.z });
  if (t % 3 !== 0) return;
  const g = ground(dim, at, 1, 5.5);
  if (!g) return;
  const spot = { x: g.x, y: g.y, z: g.z };
  if (liquid(g.block)) {
    fx(dim, "plume", spot, [0.8, 0.93, 1.0], { count: 9, size: 3 });
    return;
  }
  const n = soil(g.block);
  model(dim, "rend", spot, { yaw: angles(dir).yaw, tone: n, size: rand(1.0, 1.2), life: 66 });
  fx(dim, "grit", spot, dirt(n), { count: 10, size: 3, speed: 9 });
  fx(dim, "crackle", up(spot, 0.1), PURPLE, { size: 3, life: 1.4, spin: rand(0, 360) }, true);
}

export function erased(dim, at) {
  burst(dim, { x: at.x, y: at.y - 1, z: at.z }, "hollow", 6.5);
  fx(dim, "shard", at, WHITE, { count: 24, size: 2.6, speed: 10 }, true);
  quake(dim, at, "hollow", 6.5, { big: true, debris: 1 });
  sound(dim, "crash", at, 1.8, 0.8);
  shake(dim, at, 2, 0.6, 36);
}

export function unfolded(dim, at, r) {
  fx(dim, "ripple", up(at, 0.2), SPACE, { size: r, life: 0.8 }, true);
  fx(dim, "flare", up(at, 3), SPACE, { size: 9, life: 0.6 }, true);
  sound(dim, "expanse", at, 2.4, 1);
  sound(dim, "judge", at, 1.4, 1.5);
  shake(dim, at, 1.4, 0.8, r + 10);
}

export function knowing(dim, at, r) {
  fx(dim, "mote", at, SPACE, { count: 24, time: 0.9, size: r * 0.8, speed: 1.2 });
}

export function flooded(dim, at) {
  fx(dim, "halo", at, SPACE, { size: 1.3, life: 0.4 });
  fx(dim, "gather", at, SPACE, { count: 10, time: 0.2, size: 1.6 });
}

export function folded(dim, at, r) {
  fx(dim, "shard", up(at, r * 0.45), WHITE, { count: 48, size: r * 0.8, speed: 5 }, true);
  fx(dim, "flare", up(at, 2), SPACE, { size: 8, life: 0.5 }, true);
  fx(dim, "ripple", up(at, 0.2), BLUE, { size: r, life: 0.5 }, true);
  sound(dim, "shatter", at, 2.2, 0.75);
  sound(dim, "tear", at, 1.6, 0.8);
  shake(dim, at, 1.2, 0.5, r + 8);
}
