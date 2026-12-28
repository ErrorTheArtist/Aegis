import { NOTCHES, PLUNGE, RELEASE, PALMS, TIPS } from "./mahoraga_data.js";
import { add, beside, chest, clamp, dirt, dist, flat, ground, mix, mul, players, rand, soil, sub, undead, unit, up, wallAhead } from "./core.js";
import { AMBER, DEEP, GOLD, HOLY, VOID, WHITE, fog, fx, gone, model, prop, ring, shake, sound } from "./vfx.js";
import { aura, burst, ignite, quake, rend, shatter, strike, trail, windRing } from "./mahoraga_vfx.js";
import { SCORCH, pathOf } from "./traits.js";

const tipOf = (c, t) => {
  const d = TIPS[c.name];
  const i = t - d.from;
  return i >= 0 && i < d.tip.length ? { tip: c.at(d.tip[i]), grip: c.at(d.grip[i]) } : undefined;
};
const blade = (c, t, k) => {
  const p = tipOf(c, t);
  return p && mix(p.grip, p.tip, k);
};
const between = (t, a, b, every = 1) => t >= a && t <= b && (t - a) % every === 0;

function hits(c, at, r, tall, dmg, opts = {}) {
  for (const e of c.foes(at, r + 1.5)) {
    const p = e.location;
    if (flat(p, at) > r + 0.4 || p.y > at.y + tall || p.y + 1.8 < at.y - 1.2) continue;
    c.hurt(e, typeof dmg === "function" ? dmg(flat(p, at), e) : dmg, { from: at, ...opts });
  }
}

export const SKILLS = {
  extermination: {
    title: "Sword of Extermination", tint: "§b", near: 0, far: 14, cd: 240, weight: 3, turn: [22, 14],
    step(c, t) {
      if (t === 0) c.sound("charge", 1.2, 0.8);
      if (t === 3) aura(c.dim, c.pos, "holy", 5.2, 1.3);
      if (between(t, 5, 10, 5)) fx(c.dim, "gather", blade(c, 10, 0.05), HOLY, { count: 30, time: 0.35, size: 4.5 });
      if (t === 11) {
        ignite(c.dim, blade(c, 12, 0.03), "holy", 1.1);
        c.sound("ignite", 1.3, 0.9);
        shake(c.dim, c.pos, 0.9, 0.5);
      }
      if (between(t, 12, 20, 2)) {
        fx(c.dim, "bolt", blade(c, t, rand(0.1, 0.9)), HOLY, { count: 5, time: 0.2, size: 3.2 });
        fx(c.dim, "flare", blade(c, t, 1), HOLY, { size: 3.2, life: 0.35 });
        fx(c.dim, "spark", blade(c, t, rand(0.2, 0.8)), DEEP, { count: 6, size: 0.4, speed: 5 });
      }
      if (t === 13) for (const f of [4.5, 9.5]) fx(c.dim, "warn", up(c.floor([f, 0, 0]), 0.09), HOLY, { size: 2.4, life: 0.72 }, true);
      if (t === 23) c.sound("swing", 1.5, 0.6);
      if (t === 25) for (const k of [0.5, 0.75, 1]) trail(c.dim, blade(c, 24, k), blade(c, 25, k), "holy", 1.6);
      if (t === 26) {
        const at = c.floor([7.5, 0, 0]);
        burst(c.dim, at, "holy", 7.5);
        quake(c.dim, at, "holy", 6.5, { big: true, debris: 0.8 });
        ring(c.dim, up(at, 0.1), "holy", 1.25, 24);
        ring(c.dim, up(at, 0.05), "dust", 1.6, 24);
        c.sound("cleave", 1.8, 0.8);
        c.sound("crash", 1.6, 0.7);
        shake(c.dim, at, 3.2, 0.7, 52);
        c.seen = new Set();
      }
      if (between(t, 26, 34)) {
        const f = 3 + (t - 26) * 2.45;
        const spot = rend(c.dim, c.at([f, rand(-0.25, 0.25), 0]), c.yaw + rand(-7, 7));
        if (spot) hits(c, spot, 2.5, 6, (d, e) => 26 * (undead(e) || pathOf(e) === "curse" ? SCORCH : 1), { seen: c.seen, push: 0.9, lift: 0.75 });
      }
      if (between(t, 28, 40, 4)) fx(c.dim, "mote", c.floor([5 + (t - 28), 0, 0]), HOLY, { count: 14, time: 0.4, size: 3.2, speed: 3 });
    },
  },
  severance: {
    title: "World-Severing Slash", tint: "§9", near: 6, far: 32, cd: 280, weight: 3, turn: [16, 16],
    step(c, t) {
      if (t === 0) {
        c.sound("hush", 1.3, 0.6);
        for (const p of players(c.dim, c.pos, 44)) fog(p, "sever", 1.7);
      }
      if (t === 2) windRing(c.dim, c.pos, "void", 3.2, 6);
      if (between(t, 3, 14, 3)) fx(c.dim, "cut", up(c.pos, 2.2), WHITE, { count: 7, time: 0.2, size: 4.4 }, true);
      if (between(t, 4, 12, 4)) fx(c.dim, "gather", blade(c, 7, 0), VOID, { count: 16, time: 0.25, size: 4 });
      if (t === 8) {
        ignite(c.dim, blade(c, 8, 0.1), "void", 0.8);
        c.sound("ignite", 1, 0.55);
      }
      if (t === 15) c.sound("sever", 1.8, 0.8);
      if (t === 17) {
        const from = c.at([2.6, 0, 3.3]);
        const aim = c.aim(from, 32);
        const pitch = clamp(-Math.asin(aim.y) * (180 / Math.PI), -30, 30);
        fx(c.dim, "ink", c.at([3.4, 0, 2.7]), WHITE, { size: 4.6 }, true);
        fx(c.dim, "flare", from, VOID, { size: 9, life: 0.4 }, true);
        fx(c.dim, "halo", from, WHITE, { size: 5, life: 0.3 });
        windRing(c.dim, c.pos, "void", 3, 14);
        quake(c.dim, c.floor([2.5, 0, 0]), "void", 3.2);
        shake(c.dim, c.pos, 1.8, 0.4, 40);
        slash(c, from, aim, pitch);
      }
    },
  },
  whirl: {
    title: "Revolving Blade", tint: "§3", near: 0, far: 9, cd: 200, weight: 3, turn: [8, 12],
    step(c, t) {
      if (t === 0) c.sound("charge", 1, 1.1);
      if (t === 2) {
        fx(c.dim, "warn", up(c.floor([0, 0, 0]), 0.09), HOLY, { size: 11.5, life: 0.5 }, true);
        windRing(c.dim, c.pos, "holy", 3.5, 7);
        fx(c.dim, "swirl", c.pos, HOLY, { count: 34, time: 0.5, size: 6.5, height: 3.5 });
      }
      if (t === 4) {
        ignite(c.dim, blade(c, 5, 0.05), "holy", 0.8);
        c.sound("ignite", 1, 1.15);
      }
      if (between(t, 10, 26, 2)) {
        fx(c.dim, "spark", blade(c, t, 0.95), HOLY, { count: 12, size: 0.55, speed: 8 });
        const g = c.floor([0, 0, 0]);
        const e = blade(c, t, 0.9);
        const s = ground(c.dim, { x: e.x, y: g.y, z: e.z }, 3, 5);
        if (s) {
          fx(c.dim, "dust", s, dirt(soil(s.block)), { count: 5, size: 2.6 });
          fx(c.dim, "grit", s, dirt(soil(s.block)), { count: 5, size: 2, speed: 7 });
        }
      }
      if (t === 11 || t === 21) {
        const g = c.floor([0, 0, 0]);
        ring(c.dim, up(g, 0.1), "holy", t === 11 ? 1.35 : 1.75, 22);
        fx(c.dim, "ripple", up(g, 0.14), HOLY, { size: 12, life: 0.5 }, true);
        fx(c.dim, "scar", up(g, 0.04), WHITE, { size: 5.5, life: 4, spin: rand(0, 360) });
        windRing(c.dim, g, "holy", 7.5, 11);
        c.sound("swing", 1.6, t === 11 ? 0.75 : 0.6);
        shake(c.dim, g, 1.5, 0.4, 32);
        hits(c, g, 11.6, 5, 15, { push: t === 11 ? 0.35 : 2.0, lift: t === 11 ? 0.25 : 0.65 });
      }
      if (t === 21) burst(c.dim, up(c.floor([0, 0, 0]), 0.6), "holy", 4.5, { ink: false });
    },
  },
  descent: {
    title: "Heaven's Fall", tint: "§6", near: 8, far: 30, cd: 280, weight: 3, turn: [30, 14], room: 11,
    step(c, t) {
      if (t === 0) c.sound("charge", 1.2, 0.6);
      if (t === 1) aura(c.dim, c.pos, "gilt", 3.6, 0.5, false);
      if (t === 6) quake(c.dim, c.pos, "gilt", 3);
      if (t === 8) {
        c.high = c.pos.y + 11;
        ring(c.dim, up(c.floor([0, 0, 0]), 0.05), "dust", 1.1, 22);
        quake(c.dim, c.pos, "gilt", 4.6, { crater: 0.55 });
        windRing(c.dim, c.pos, "gilt", 2.4, 20);
        c.sound("launch", 1.8, 0.7);
        shake(c.dim, c.pos, 1.8, 0.4, 34);
      }
      if (t >= 8 && t < 22) {
        const goal = c.targetAt() ?? c.pos;
        const over = mix(c.pos, goal, clamp((t - 7) / 22, 0, 0.5));
        const left = 22 - t;
        c.move({ x: (over.x - c.pos.x) * 0.3, y: ((c.high - c.pos.y) / left) * (1 + left * 0.055), z: (over.z - c.pos.z) * 0.3 });
        if (t % 2 === 0) fx(c.dim, "lance", up(c.pos, 0.5), GOLD, { count: 9, size: 1.5, speed: 4, spread: 0.12, dx: 0, dy: -1, dz: 0 });
      }
      if (t === 22) {
        const goal = c.targetAt() ?? c.pos;
        const g = ground(c.dim, goal, 2, 14) ?? { ...goal, y: goal.y };
        c.drop = { x: g.x, y: g.y, z: g.z };
        fx(c.dim, "warn", up(c.drop, 0.1), GOLD, { size: 7.6, life: 0.72 }, true);
        fx(c.dim, "closing", up(c.drop, 0.12), AMBER, { size: 7.6, life: 0.7 }, true);
        ignite(c.dim, blade(c, 24, 0.05), "gilt", 1.2);
        c.sound("ignite", 1.4, 0.8);
        c.face(c.drop, 180);
      }
      if (t >= 22 && t < 30) {
        c.move({ x: 0, y: 0.03, z: 0 });
        if (t % 2 === 0) fx(c.dim, "gather", up(c.pos, 3.5), GOLD, { count: 12, time: 0.12, size: 5 });
        if (t === 26) fx(c.dim, "halo", up(c.pos, 2.4), GOLD, { size: 6, life: 0.4 });
      }
      if (t >= 30 && t < 36) {
        const left = 36 - t;
        const d = sub(c.drop, c.pos);
        c.move(mul(d, 1 / left));
        const n = unit(d);
        fx(c.dim, "lance", up(c.pos, 2), GOLD, { count: 14, size: 2.6, speed: 6, spread: 0.45, dx: -n.x, dy: -n.y, dz: -n.z }, true);
        fx(c.dim, "blaze", up(c.pos, 1.5), AMBER, { count: 9, size: 2.6, speed: 7, dx: -n.x, dy: -n.y, dz: -n.z });
        if (t === 30) c.sound("dive", 1.8, 0.7);
      }
      if (t === 36) {
        c.settle(c.drop);
        const at = c.drop;
        burst(c.dim, at, "gilt", 9);
        quake(c.dim, at, "gilt", 8.5, { big: true, crater: 1.12, debris: 1.25 });
        ring(c.dim, up(at, 0.1), "gilt", 1.5, 24);
        ring(c.dim, up(at, 0.05), "dust", 2.1, 26);
        windRing(c.dim, at, "gilt", 6, 17);
        fx(c.dim, "strike", up(at, 9), GOLD, { len: 18, size: 1.8, dx: 0, dy: -1, dz: 0 }, true);
        c.sound("crash", 2.2, 0.55);
        c.sound("cleave", 1.4, 0.6);
        shake(c.dim, at, 4, 0.9, 60);
        hits(c, at, 8.2, 5, (d) => 26 - 17 * clamp((d - 1.5) / 6.7, 0, 1), { push: 1.9, lift: 0.85 });
      }
      if (t === 41) ring(c.dim, up(c.pos, 0.08), "dust", 2.4, 24);
      if (t === 42) quake(c.dim, c.pos, "gilt", 5);
    },
    end(c) {
      if (c.t >= 8 && c.t < 36) c.move({ x: 0, y: -0.4, z: 0 });
    },
  },
  uproot: {
    title: "Uproot", tint: "§e", near: 9, far: 34, cd: 240, weight: 2, turn: [28, 10],
    step(c, t) {
      if (t === 0) c.sound("grunt", 1.3, 0.75);
      if (t === 10) {
        const at = c.floor(PLUNGE);
        const q = quake(c.dim, at, "gilt", 3.4);
        c.soil = q?.soil ?? 1;
        c.hole = q?.at ?? at;
        prop(c.e, "soil", c.soil);
        c.sound("rip", 1.5, 0.7);
        shake(c.dim, at, 1.4, 0.4, 28);
      }
      if (between(t, 13, 21, 2)) {
        fx(c.dim, "grit", c.hole, dirt(c.soil), { count: 8, size: 3, speed: 6 });
        fx(c.dim, "dust", c.hole, dirt(c.soil), { count: 6, size: 3 });
        fx(c.dim, "crackle", up(c.hole, 0.08), AMBER, { size: 2 + (t - 13) * 0.22, life: 0.3, spin: 40 });
        shake(c.dim, c.hole, 0.7, 0.2, 24);
      }
      if (t === 21) {
        model(c.dim, "crater", c.hole, { size: 0.5, tone: c.soil, yaw: rand(-180, 180), life: 84 });
        model(c.dim, "debris", c.hole, { size: 0.6, tone: c.soil, yaw: rand(-180, 180), life: 76 });
        fx(c.dim, "plume", c.hole, dirt(c.soil), { count: 16, size: 4 }, true);
        fx(c.dim, "ripple", up(c.hole, 0.14), AMBER, { size: 5, life: 0.4 });
        ring(c.dim, up(c.hole, 0.05), "dust", 0.9, 22);
        c.sound("crash", 1.5, 0.9);
        shake(c.dim, c.hole, 2, 0.5, 34);
      }
      if (between(t, 23, 31, 2)) fx(c.dim, "grit", c.at([0.4, -3, 5.6]), dirt(c.soil), { count: 7, size: 5, speed: 2 });
      if (t === 29) c.sound("swing", 1.5, 0.5);
      if (t === 32) throwRock(c);
    },
  },
  judgement: {
    title: "Judgement of the Wheel", tint: "§6§l", near: 0, far: 30, cd: 960, weight: 9, turn: [140, 5], below: 0.5, sky: 9,
    step(c, t) {
      if (t === 0) {
        c.sound("omen", 2, 0.7);
        const goal = c.targetAt() ?? c.pos;
        const g = ground(c.dim, mix(c.pos, goal, 0.7), 4, 12) ?? mix(c.pos, goal, 0.7);
        c.mid = { x: g.x, y: g.y, z: g.z };
        c.high = clamp((wallAhead(c.dim, up(c.mid, 3), { x: 0, y: 1, z: 0 }, 22)?.d ?? 22) + 1.5, 9, 18);
        for (const p of players(c.dim, c.pos, 60)) fog(p, "judgement", 6.6);
      }
      if (t === 2) aura(c.dim, c.pos, "gilt", 6, 5.6);
      if (t === 9) {
        const sky = up(c.mid, c.high);
        c.wheel = model(c.dim, "wheel", sky, { size: 3.4, turn: 0, yaw: c.yaw, life: 134 });
        fx(c.dim, "flare", sky, GOLD, { size: 26, life: 0.9 }, true);
        fx(c.dim, "nova", sky, AMBER, { size: 22, life: 0.8 }, true);
        fx(c.dim, "halo", sky, GOLD, { size: 17, life: 0.6 }, true);
        c.sound("wheel", 2.4, 0.5);
        shake(c.dim, c.mid, 1.4, 1.0, 60);
      }
      if (t === 12) fx(c.dim, "shaft", c.mid, GOLD, { count: 34, time: 4.4, size: 11, height: c.high }, true);
      if (between(t, 14, 104, 15)) fx(c.dim, "mote", c.mid, GOLD, { count: 26, time: 0.7, size: 11, speed: 3 });
      if (between(t, 18, 108, 9)) for (const k of PALMS) fx(c.dim, "gather", c.at(k), GOLD, { count: 8, time: 0.3, size: 2 });
      const n = NOTCHES.indexOf(t);
      const soon = NOTCHES.indexOf(t + 16);
      if (soon >= 0) c.marks[soon] = mark(c, soon);
      if (n >= 0) {
        prop(c.wheel, "turn", n + 1);
        c.notch();
        c.sound("gong", 2, 0.62 + n * 0.045);
        for (const at of c.marks[n] ?? []) {
          strike(c.dim, at, "gilt", 1, 1.4);
          hits(c, at, 2.6, 30, 14, { push: 0.7, lift: 0.5 });
        }
      }
      if (t === 100) {
        c.end = ground(c.dim, c.targetAt() ?? c.mid, 3, 12) ?? c.mid;
        fx(c.dim, "warn", up(c.end, 0.1), AMBER, { size: 6.6, life: 0.92 }, true);
        fx(c.dim, "closing", up(c.end, 0.12), GOLD, { size: 6.6, life: 0.9 }, true);
        fx(c.dim, "seal", up(c.end, 0.08), GOLD, { size: 6.4, life: 1.1, spin: 0, rate: 220 }, true);
        c.sound("omen", 2, 1.0);
      }
      if (between(t, 102, 114, 3)) fx(c.dim, "gather", up(c.mid, c.high), GOLD, { count: 20, time: 0.25, size: 13 });
      if (t === 118) {
        const at = strike(c.dim, c.end, "gilt", 2.7, 2.4);
        burst(c.dim, up(at, 0.5), "gilt", 12);
        quake(c.dim, at, "gilt", 9.5, { big: true, crater: 1.2, debris: 1.4 });
        ring(c.dim, up(at, 0.1), "gilt", 2.2, 26);
        ring(c.dim, up(at, 0.05), "dust", 2.6, 26);
        c.sound("judge", 2.6, 0.6);
        c.sound("crash", 2.4, 0.5);
        shake(c.dim, at, 4, 1.2, 72);
        hits(c, at, 6.8, 30, 30, { push: 2.2, lift: 0.9 });
        const sky = up(c.mid, c.high);
        prop(c.wheel, "shut", true);
        fx(c.dim, "gilt", sky, GOLD, { count: 60, size: 10, speed: 4 }, true);
        fx(c.dim, "flare", sky, GOLD, { size: 30, life: 0.7 }, true);
        fx(c.dim, "halo", sky, WHITE, { size: 22, life: 0.6 }, true);
      }
      if (t === 128) gone(c.wheel);
    },
    end(c) {
      gone(c.wheel);
    },
  },
  adapt: {
    title: "Adaptation", tint: "§e", near: 0, far: 99, cd: 0, weight: 0, turn: [36, 8],
    step(c, t) {
      if (t === 0) c.sound("hush", 1.2, 0.9);
      if (between(t, 1, 7, 3)) fx(c.dim, "gather", c.at([-0.4, 0, 3.2]), GOLD, { count: 22, time: 0.2, size: 5 });
      if (t === 4) {
        c.wheel = model(c.dim, "wheel", c.at([-1.5, 0, 3.9]), { size: 0.74, pitch: 90, yaw: c.yaw, turn: 0, life: 40 });
        c.sound("wheel", 1.6, 0.8);
      }
      if (t === 10) {
        c.adapt?.();
        prop(c.wheel, "turn", 1);
        c.notch();
        const at = c.at([-1, 0, 3.3]);
        fx(c.dim, "nova", at, AMBER, { size: 7, life: 0.7 }, true);
        fx(c.dim, "flare", at, GOLD, { size: 9, life: 0.6 }, true);
        fx(c.dim, "halo", at, GOLD, { size: 6.5, life: 0.5 }, true);
        fx(c.dim, "gilt", at, GOLD, { count: 26, size: 2, speed: 6 });
        fx(c.dim, "spark", at, GOLD, { count: 26, size: 0.5, speed: 12 });
        fx(c.dim, "shaft", c.floor([0, 0, 0]), GOLD, { count: 14, time: 0.6, size: 4, height: 7 });
        fx(c.dim, "mote", c.floor([0, 0, 0]), GOLD, { count: 24, time: 0.6, size: 4, speed: 4 });
        fx(c.dim, "feather", up(at, 0.5), WHITE, { count: 14, size: 1.8, speed: 5 });
        fx(c.dim, "ripple", up(c.floor([0, 0, 0]), 0.14), GOLD, { size: 7, life: 0.6 }, true);
        ring(c.dim, up(c.floor([0, 0, 0]), 0.08), "gilt", 0.9, 22);
        c.sound("gong", 2, 0.7);
        c.sound("adapt", 1.4, 0.8);
        shake(c.dim, c.pos, 1.3, 0.5, 30);
      }
      if (t === 27) prop(c.wheel, "shut", true);
    },
    end(c) {
      gone(c.wheel);
    },
  },
};

function mark(c, n) {
  const out = [];
  const near = c.foes(c.mid, 16).filter((e) => e.typeId === "minecraft:player" || n % 2);
  for (const e of near.slice(0, 3)) {
    const v = e.getVelocity();
    out.push(add(e.location, { x: clamp(v.x * 9, -3, 3), y: 0, z: clamp(v.z * 9, -3, 3) }));
  }
  for (let i = 0; i < 2; i++) {
    const a = rand(0, Math.PI * 2);
    const r = rand(3.5, 11);
    out.push({ x: c.mid.x + Math.cos(a) * r, y: c.mid.y, z: c.mid.z + Math.sin(a) * r });
  }
  return out.map((p) => {
    const g = ground(c.dim, p, 6, 14);
    const at = g ? { x: g.x, y: g.y, z: g.z } : p;
    fx(c.dim, "warn", up(at, 0.1), GOLD, { size: 2.7, life: 0.82 }, true);
    fx(c.dim, "closing", up(at, 0.12), AMBER, { size: 2.7, life: 0.8 }, true);
    return at;
  });
}

function slash(c, from, aim, pitch) {
  const SPEED = 1.7;
  const REACH = 38;
  const yaw = c.yaw;
  const roll = -30;
  const { dim } = c;
  let way = aim;
  let spot = from;
  const rift = model(dim, "rift", from, { size: 1.2, pitch, roll, yaw, life: 40 });
  const side = beside(yaw);
  const seen = new Set();
  let went = 0;
  let torn = 0;
  const split = (at, size) => {
    torn++;
    model(dim, "tear", at, { size, pitch, roll, yaw, life: 28 });
    c.sound("tear", 1.7, 0.7, at);
    shake(dim, at, 1.4, 0.5, 34);
    c.later(23, () => {
      shatter(dim, at, 3.4 * size);
      c.sound("shatter", 1.6, 0.6, at);
    });
  };
  c.watch((t) => {
    const was = spot;
    const under = ground(dim, was, 0.5, 4);
    if (under && way.y < 0 && was.y - under.y < 1.7) way = unit({ x: way.x, y: 0.02, z: way.z });
    const wall = wallAhead(dim, was, way, SPEED + 0.6);
    const step = wall ? Math.max(0, wall.d - 0.5) : SPEED;
    went += step;
    const at = add(was, mul(way, step));
    spot = at;
    try {
      if (rift?.isValid) rift.teleport(at, { rotation: { x: 0, y: yaw } });
    } catch {}
    const low = ground(dim, at, 0.5, 5);
    if (low && t % 2 === 0) {
      fx(dim, "scar", up(low, 0.05), WHITE, { size: 1.7, life: 3.5, spin: rand(0, 360) });
      fx(dim, "grit", low, dirt(soil(low.block)), { count: 6, size: 3, speed: 7 });
      fx(dim, "dust", low, dirt(soil(low.block)), { count: 4, size: 2.8 });
    }
    fx(dim, "shard", at, WHITE, { count: 4, size: 4.5, speed: 2.5 });
    if (t % 3 === 0) fx(dim, "cut", at, WHITE, { count: 3, time: 0.1, size: 5 });
    for (const e of c.foes(at, 9.5)) {
      if (seen.has(e.id)) continue;
      const mid = chest(e);
      const d = sub(mid, was);
      const along = d.x * way.x + d.y * way.y + d.z * way.z;
      const across = d.x * side.x + d.z * side.z;
      const off = sub(d, add(mul(way, along), mul(side, across)));
      const tilt = off.y + across * Math.tan((roll * Math.PI) / 180);
      if (along < -1.6 || along > SPEED + 1.6 || Math.abs(across) > 7.6 || Math.min(Math.abs(off.y), Math.abs(tilt)) > 1.9) continue;
      seen.add(e.id);
      c.hurt(e, 22, { from: was, push: 1.3, lift: 0.4 });
      fx(dim, "ink", mid, WHITE, { size: 2.6 }, true);
      if (torn < 2) split(mid, 0.62);
    }
    if (wall || went >= REACH) {
      gone(rift);
      if (wall) {
        split(at, 0.85);
        burst(dim, at, "void", 5, { ink: true });
        quake(dim, at, "void", 4.5, { debris: 0.7 });
        c.sound("crash", 1.6, 0.7, at);
      }
      return false;
    }
    return true;
  }, 40);
}

function throwRock(c) {
  const { dim } = c;
  const from = c.at(RELEASE);
  const goal = c.lead(14) ?? c.at([16, 0, 1]);
  const flight = Math.round(clamp(dist(from, goal) / 1.55, 9, 24));
  const drop = 0.05;
  const v = { x: (goal.x - from.x) / flight, y: (goal.y - from.y) / flight + (drop * flight) / 2, z: (goal.z - from.z) / flight };
  const tone = c.soil ?? 1;
  const rock = model(dim, "boulder", from, { size: 1.25, tone, yaw: c.yaw, life: 60 });
  const mud = dirt(tone);
  c.sound("toss", 1.8, 0.6);
  fx(dim, "plume", from, mud, { count: 8, size: 2.6 });
  windRing(dim, c.pos, "gilt", 2.2, 10);
  shake(dim, c.pos, 1, 0.3, 26);
  let at = from;
  c.watch((t) => {
    const k = t + 1;
    const next = { x: from.x + v.x * k, y: from.y + v.y * k - (drop * k * k) / 2, z: from.z + v.z * k };
    const way = sub(next, at);
    const step = Math.hypot(way.x, way.y, way.z);
    const wall = wallAhead(dim, at, unit(way), step + 1.4);
    const struck = c.foes(next, 3.4).find((e) => dist(chest(e), next) < 3);
    if (wall || struck || k > 50) {
      const end = struck ? next : (wall?.at ?? next);
      gone(rock);
      const g = ground(dim, end, 2, 5);
      const spot = g ? { x: g.x, y: g.y, z: g.z } : end;
      burst(dim, up(end, 0.3), "gilt", 5, { ink: true, bolts: false });
      quake(dim, spot, "gilt", 5.6, { big: true, crater: 0.72, debris: 1.05 });
      model(dim, "debris", end, { size: 0.8, tone, yaw: rand(-180, 180), life: 76 });
      fx(dim, "plume", end, mud, { count: 16, size: 5 }, true);
      ring(dim, up(spot, 0.06), "dust", 1.5, 24);
      c.sound("crash", 2, 0.65, end);
      shake(dim, end, 2.6, 0.6, 44);
      hits(c, spot, 5, 5, (d) => (d < 2.8 ? 20 : 12), { push: 1.4, lift: 0.7 });
      return false;
    }
    at = next;
    try {
      if (rock?.isValid) rock.teleport(at, { rotation: { x: 0, y: c.yaw } });
    } catch {}
    fx(dim, "grit", at, mud, { count: 4, size: 5, speed: 2 });
    fx(dim, "dust", at, mud, { count: 3, size: 3.2 });
    return true;
  }, 60);
}

