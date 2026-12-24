import { H, boot, check, done, look, mkPlayer, tick, use } from "./harness.mjs";

await boot();
const F = await import("./fruits.mjs");
const V = await import("./vfx.mjs");
const D = await import("./vfx_data.mjs");
const dim = H.dim();
const p = mkPlayer("Watcher", { x: 0.5, y: 64, z: 0.5 });
await tick(2);
const since = (n) => H.particles.slice(n);
const ids = (list) => list.map((q) => q.id.replace("truepiece:", ""));
const at = { x: 0.5, y: 65.2, z: 6.5 };
const ahead = { x: 0, y: 0, z: 1 };

let n0 = H.particles.length;
for (const preset of Object.keys(D.PRESETS)) {
  for (const theme of Object.keys(D.THEMES)) {
    V.vfx(dim, preset, at, { theme, dir: ahead, len: 6 });
    await tick(1);
  }
}
check("every heavy effect casts in every theme", H.particles.length - n0 > 1000, H.particles.length - n0);
check("every heavy particle is used", D.READS && Object.keys(D.READS).every((id) => H.particles.some((q) => q.id === `truepiece:${id}`)),
  Object.keys(D.READS).filter((id) => !H.particles.some((q) => q.id === `truepiece:${id}`)));

await tick(1);
n0 = H.particles.length;
V.vfx(dim, "slam", at, { theme: "gold" });
const crack = since(n0).find((q) => q.id === "truepiece:crack");
const wave = since(n0).find((q) => q.id === "truepiece:blastwave");
check("ground layers lie just above the ground", crack && Math.abs(crack.l.y - (64 + D.LIFT.crack)) < 0.1, crack?.l);
check("and the rings sit above the cracks, so they don't flicker", wave && wave.l.y > crack.l.y, [wave?.l.y, crack?.l.y]);
check("every effect of one cast shares the same crack turn", since(n0).filter((q) => "variable.spin" in q.v).every((q, i, a) => q.v["variable.spin"] === a[0].v["variable.spin"]));

await tick(1);
n0 = H.particles.length;
V.vfx(dim, "impact", { x: 0.5, y: 80, z: 6.5 }, { theme: "azure" });
const air = ids(since(n0));
check("in the air the ground layers are skipped", air.includes("flare") && !air.includes("crack") && !air.includes("rubble"), air);

await tick(1);
n0 = H.particles.length;
V.vfx(dim, "strike", { x: 0.5, y: 80, z: 6.5 }, { theme: "storm" });
const bolt = since(n0).find((q) => q.id === "truepiece:skybolt");
check("a bolt with no ground under it strikes the point itself", bolt && bolt.l.y === 80, bolt?.l);

await tick(1);
n0 = H.particles.length;
V.vfx(dim, "impact", at, { theme: "haki" });
const dark = ids(since(n0));
check("haki adds black lightning and a dark ring", dark.includes("darkarcs") && dark.includes("arcs") && dark.includes("darkwave"), dark);

await tick(1);
n0 = H.particles.length;
V.vfx(dim, "impact", at, { theme: "rubber" });
const calm = ids(since(n0));
check("rubber, blossoms and earth have no lightning", !calm.includes("arcs") && !calm.includes("darkarcs") && calm.includes("flare"), calm);

await tick(1);
n0 = H.particles.length;
V.vfx(dim, "fists", at, { theme: "haki", dir: ahead, len: 5 });
const fist = since(n0).find((q) => q.id === "truepiece:fists");
const rush = since(n0).find((q) => q.id === "truepiece:rush");
check("fists take the colour of the skin", fist && Math.abs(fist.v["variable.r"] - D.THEMES.haki.skin[0]) < 1e-6, fist?.v);
check("and the speed lines the colour of the theme", rush && Math.abs(rush.v["variable.r"] - D.THEMES.haki.c[0]) < 1e-6, rush?.v);
check("both fly the way of the punch", fist.v["variable.dz"] === 1 && rush.v["variable.dz"] === 1, fist.v);

await tick(1);
n0 = H.particles.length;
V.vfx(dim, "punch", at, { theme: "azure" });
const still = ids(since(n0));
check("a layer that needs a direction waits for one", still.includes("flare") && !still.includes("airring"), still);

await tick(1);
n0 = H.particles.length;
V.vfx(dim, "beam", { x: 0.5, y: 66, z: 0.5 }, { theme: "light", dir: ahead, len: 20 });
const rings = since(n0).filter((q) => q.id === "truepiece:airring").map((q) => q.l.z);
check("a beam's rings are spread along it", rings.length === 4 && Math.min(...rings) > 3 && Math.max(...rings) < 20.5, rings);

await tick(1);
n0 = H.particles.length;
for (let i = 0; i < 20; i++) V.vfx(dim, "cataclysm", at, { theme: "azure" });
const burst = ids(since(n0));
const count = (id) => burst.filter((x) => x === id).length;
check("in a busy tick every effect keeps its core", count("flare") === 20 && count("crack") === 20, [count("flare"), count("crack")]);
check("and the rest is capped", count("billow") < 20 && burst.length < 20 * 13, [count("billow"), burst.length]);

await tick(1);
p.teleport({ x: 400.5, y: 64, z: 400.5 });
await tick(1);
n0 = H.particles.length;
V.vfx(dim, "cataclysm", at, { theme: "azure" });
check("nothing is spawned where nobody can see it", H.particles.length === n0, H.particles.length - n0);
p.teleport({ x: 0.5, y: 64, z: 0.5 });
await tick(1);

const SKILLS = [
  ["seiryu", "seiryu_kaifu", ["airring", "flare"]],
  ["hito", "hito_cross", ["airring", "flare"]],
  ["nika", "nika_gatling", ["fists", "rush"]],
  ["daibutsu", "dai_palm", ["airring", "rays", "dustwave"]],
  ["pika", "pika_beam", ["airring", "flare", "rays"]],
];
let i = 0;
for (const [fid, skill, marks] of SKILLS) {
  const x = 0.5 + i * 60;
  const q = mkPlayer(`Caster${i}`, { x, y: 64, z: 40.5 });
  i++;
  look(q, ahead);
  F.grantFruit(q, fid);
  F.setLevel(q, 100);
  await tick(2);
  n0 = H.particles.length;
  check(`${skill} casts`, (await use(q, `truepiece:${skill}`)) === "used");
  await tick(40);
  const got = [...new Set(ids(since(n0).filter((r) => Math.abs(r.l.x - x) < 25)))];
  check(`${skill} shows heavy effects`, marks.every((m) => got.includes(m)), got);
}

done();
