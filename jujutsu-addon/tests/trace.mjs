import fs from "node:fs";
import { ItemStack } from "@minecraft/server";
import { H, boot, errors, player, record, reset, spawn, step } from "./harness.mjs";

const SETS = {
  extermination: { at: [[1.5, 9], [-2, 14]], wait: 40 },
  severance: { at: [[0, 14], [3, 26]], wait: 40 },
  whirl: { at: [[2, 4], [-4, -3], [5, 1]], wait: 30 },
  descent: { at: [[2, 17]], wait: 60, block: "minecraft:stone" },
  uproot: { at: [[-3, 21]], wait: 60, block: "minecraft:grass_block" },
  judgement: { at: [[1, 9], [-6, 5]], wait: 60 },
  adapt: { at: [[2, 8]], wait: 20 },
};

const seeded = (n) => () => {
  n = (n + 0x6d2b79f5) | 0;
  let t = Math.imul(n ^ (n >>> 15), 1 | n);
  t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
  return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
};

await boot();
const { cast } = await import("./mahoraga.mjs");
const { LONG } = await import("./mahoraga_data.mjs");
const { call } = await import("./wheel.mjs");
const { lay } = await import("./drops.mjs");
const { awaken } = await import("./awaken.mjs");
const { KINDS } = await import("./drop_data.mjs");
const out = {};
for (const [name, set] of Object.entries(SETS)) {
  reset();
  Math.random = seeded(7);
  H.block = set.block ?? "minecraft:grass_block";
  const boss = spawn("jujutsu:mahoraga", { x: 0, y: 64, z: 0 });
  if (name === "judgement") boss.hp = 350;
  const foes = set.at.map(([x, z]) => Object.assign(player({ x, y: 64, z }), { hp: 1e6, max: 1e6 }));
  boss.setRotation({ x: 0, y: 0 });
  record();
  const c = cast(boss, name, foes[0]);
  if (!c) throw new Error(`${name} won't cast`);
  step(LONG[name] + set.wait);
  out[name] = { floor: 64, block: H.block, ticks: [...H.trace.ticks], hits: foes.map((f) => f.hurtLog) };
}
const SCENES = {
  calling(p) {
    p.slots[0] = new ItemStack("jujutsu:divine_wheel", 1);
    p.mode = "Survival";
    if (call(p, true)) throw new Error("he can't be called");
    step(110);
  },
  sorcerer(p) {
    awaken(p, "sorcerer");
    step(100);
  },
  curse(p) {
    awaken(p, "curse");
    step(100);
  },
  treasure(p) {
    KINDS.forEach((k, i) => lay(H.dims.overworld, { x: i * 2.2, y: 65.2, z: 4 }, new ItemStack(k.id, 1), { x: 0, y: 0.25, z: 0 }));
    step(50);
    p.location = { x: 0, y: 64, z: 2.6 };
    step(12);
  },
};
for (const [name, run] of Object.entries(SCENES)) {
  reset();
  Math.random = seeded(7);
  const p = player({ x: 0, y: 64, z: 0 });
  p.setRotation({ x: 0, y: 0 });
  record();
  run(p);
  out[name] = { floor: 64, block: H.block, ticks: [...H.trace.ticks], hits: [] };
}
if (errors.length) console.log(errors.slice(0, 20).join("\n"));
fs.writeFileSync(process.env.JJ_TRACE, JSON.stringify(out));
console.log(Object.entries(out).map(([k, v]) => `${k}: ${v.ticks.reduce((a, t) => a + t.particles.length, 0)} emitters, most ${Math.max(...v.ticks.map((t) => t.particles.length))} a tick, hits ${v.hits.map((h) => h.map((x) => x.n.toFixed(0)).join("+") || "-").join(" / ")}`).join("\n"));
