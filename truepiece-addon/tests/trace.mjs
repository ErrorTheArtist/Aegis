import { writeFileSync } from "node:fs";
import { H, boot, join, look, mkPlayer, spawn, tick, useSkill } from "./harness.mjs";

const [, , skill, span, out, sid] = process.argv;
await boot();
const S = await import("./swords.mjs");
const F = await import("./fruits.mjs");
const at = { x: 8000.5, y: 64, z: 0.5 };
const p = mkPlayer("Caster", { ...at });
look(p, { x: 0, y: 0, z: 1 });
await join(p);
await tick(30);
if (F.FRUITS[sid]) {
  F.grantFruit(p, sid);
  F.setLevel(p, 100);
  F.syncPower(p, true);
  await tick(60);
} else S.giveSword(p, sid);
await tick(4);
const foes = [skill === "gura_kabuto" ? [0.4, 4.2] : [-1.5, 7], [2.5, 11], [0.5, 18], [-6, 5], [7, -6], [0, 27]].map(([x, z]) => {
  const e = spawn("minecraft:zombie", { x: at.x + x, y: 64, z: at.z + z });
  e._hp = 400;
  return e;
});
const from = H.particles.length;
const seen = H.played.length;
await useSkill(p, skill);
const start = H.particles[from]?.t ?? 0;
const { system } = await import("@minecraft/server");
const zero = system.currentTick;
const frames = [];
const born = new Map();
const rel = (l) => [l.x - at.x, l.y - 64, l.z - at.z];
const shot = () => {
  const t = system.currentTick - zero;
  const fx = [];
  for (const e of H.entities) {
    if (!e._valid || !e.typeId.startsWith("truepiece:")) continue;
    if (!H.defs[e.typeId]?.families.includes("truepiece_fx")) continue;
    if (!born.has(e.id)) born.set(e.id, t);
    fx.push({ id: e.id, type: e.typeId.slice(10), loc: rel(e._loc), yaw: e._rot.y, props: e._eprops, born: born.get(e.id) });
  }
  frames.push({ t, loc: rel(p._loc), fx: JSON.parse(JSON.stringify(fx)), foes: foes.filter((e) => e._valid).map((e) => rel(e._loc)) });
};
shot();
for (let i = 0; i < +span; i++) {
  await tick(1);
  shot();
}
writeFileSync(out, JSON.stringify({
  frames,
  anims: H.played.slice(seen).filter(([id]) => id === p.id).map(([, name, t, controller]) => [name, t - zero, controller]),
  particles: H.particles.slice(from).map((x) => ({ id: x.id.slice(10), t: x.t - zero, loc: rel(x.l), v: Object.fromEntries(Object.entries(x.v).map(([k, v]) => [k.replace("variable.", ""), v])) })),
  cmds: H.cmds.filter(([id]) => id === p.id).map(([, c, t]) => [c, (t ?? 0) - zero]),
  errors: H.errors,
  hurt: foes.map((e) => e._dmg?.map((d) => [d.amount ?? d.dmg, (d.t ?? 0) - zero])),
}));
process.exit(0);
