import { readFileSync } from "node:fs";
import { join as pjoin } from "node:path";
import { bare, boot, check, choose, done, flush, H, hp, join, lastForm, look, mkPlayer, msgs, ROOT, spawn, system, tick } from "./harness.mjs";

const seeded = (n) => () => {
  n = (n * 1103515245 + 12345) % 2147483648;
  return n / 2147483648;
};
Math.random = seeded(20261224);

await boot();
const C = await import("./core.mjs");
const K = await import("./kizaru.mjs");
const P = await import("./pika.mjs");
const S = await import("./stats.mjs");
const R = await import("./records.mjs");

const ID = "truepiece:kizaru";
const readJson = (...f) => JSON.parse(readFileSync(pjoin(ROOT, ...f), "utf8"));
const live = (typeId) => H.entities.filter((e) => e._valid && e.typeId === typeId);
const plays = (e, name, from = 0) => H.played.slice(from).filter(([id, n]) => id === e.id && n === `animation.truepiece.player.${name}`).length;
const fxSince = (id, from) => H.particles.slice(from).filter((x) => x.id === id).length;
const hitsOn = (e, by) => e._dmg.filter((d) => d.by === by.id);
const home = (e, loc) => {
  e._loc = { ...loc };
  e._vel = { x: 0, y: 0, z: 0 };
  e._ground = true;
  e._peak = loc.y;
};
const heal = (e) => {
  e._hp = e._max;
  e._dead = false;
};
const settleCast = async (k) => {
  for (let i = 0; i < 160 && (K.admiralOf(k)?.fly || K.admiralOf(k)?.casting); i++) await tick(1);
  await tick(1);
};
const place = (k, dx, dz) => home(k, { x: O.x + dx, y: O.y, z: O.z + dz });
const O = { x: 3000.5, y: 64, z: 3000.5 };

const rule = readJson("behavior_pack", "spawn_rules", "kizaru.json")["minecraft:spawn_rules"];
const cond = rule.conditions[0];
check("he spawns in the world like a monster", rule.description.identifier === ID && rule.description.population_control === "monster" &&
  !!cond["minecraft:spawns_on_surface"] && cond["minecraft:brightness_filter"].max === 15 && cond["minecraft:brightness_filter"].min === 0 &&
  cond["minecraft:weight"].default === 1 && cond["minecraft:density_limit"].surface === 1 && cond["minecraft:spawn_event"].event === "truepiece:natural");
const out = cond["minecraft:biome_filter"].filter((f) => f.operator === "not").map((f) => f.value);
check("never in the Nether, the End or the ocean", ["nether", "the_end", "ocean"].every((b) => out.includes(b)));
const ent = readJson("behavior_pack", "entities", "kizaru.json")["minecraft:entity"];
check("he is a boss with a health bar", ent.components["minecraft:health"].max === 600 && !!ent.components["minecraft:boss"] && ent.description.is_spawnable);
check("which carries his name, not Unknown", ent.components["minecraft:boss"].name === "Admiral Kizaru", ent.components["minecraft:boss"]);
const loot = readJson("behavior_pack", "loot_tables", "entities", "kizaru.json");
check("he drops treasure", JSON.stringify(loot).includes("minecraft:emerald") && JSON.stringify(loot).includes("minecraft:gold_ingot"));
check("his spawn settings are world settings", C.setting("kizaru_spawn") === 100 && C.setting("kizaru_fruit") === 100);
const body = JSON.parse(readFileSync(pjoin(ROOT, "resource_pack/models/entity/kizaru.geo.json"), "utf8"))["minecraft:geometry"][0].bones;
const panel = (name) => body.find((b) => b.name === name).cubes.find((c) => c.uv.south.uv_size[0] === 128);
const [sei, gi] = [panel("coat"), panel("coat_low")];
check("Justice is written down his coat, one character above the other",
  sei && gi && sei.origin[0] === gi.origin[0] && sei.size[0] === gi.size[0] && sei.origin[1] > gi.origin[1] + 9 && sei.uv.south.uv[0] !== gi.uv.south.uv[0], [sei, gi]);
const readme = readFileSync(pjoin(ROOT, "README.md"), "utf8");
const about = readme.slice(readme.indexOf("\n## Admiral Kizaru\n"), readme.indexOf("\n## ", readme.indexOf("\n## Admiral Kizaru\n") + 5));
const F = await import("./fruits.mjs");
const named = Object.keys(K.KIZARU_SKILLS).filter((id) => !about.includes(`\n| ${F.MOVES[id].name.replace(/§./g, "")} |`));
check("the README tells how he fights, skill by skill", about.length > 1000 && !named.length, named);

const p = mkPlayer("Usopp", { ...O });
await join(p);
await tick(12);

const natural = (loc) => {
  const k = p.dimension.spawnEntity(ID, loc, { spawnEvent: "truepiece:natural" });
  return k;
};

C.setSetting("kizaru_spawn", 0);
let k = natural({ x: O.x + 200, y: 64, z: O.z });
await tick(4);
check("no natural spawns when the setting is 0", !k._valid);
C.setSetting("kizaru_spawn", 100);
let f0 = H.particles.length;
const egg = p.dimension.spawnEntity(ID, { x: O.x + 60, y: 64, z: O.z });
await tick(4);
check("a spawn egg always works", egg._valid && !!K.admiralOf(egg));
check("he arrives in a pillar of light", fxSince("truepiece:skybolt", f0) >= 1);
k = natural({ x: O.x + 120, y: 64, z: O.z });
await tick(4);
check("never two natural admirals close together", !k._valid);
k = natural({ x: O.x + 400, y: 64, z: O.z });
await tick(4);
check("another can come far away", k._valid && !!K.admiralOf(k));
k.remove();
egg.remove();
await tick(50);
check("a gone admiral is forgotten", !K.admiralOf(k) && !K.admiralOf(egg));

const early = spawn(ID, { x: O.x + 20, y: 64, z: O.z });
await tick(45);
check("one that was already in the world is picked up", !!K.admiralOf(early));
early.remove();
await tick(50);

const saved = spawn(ID, { x: O.x + 20, y: 64, z: O.z });
Object.assign(saved._eprops, { "truepiece:natural": true, "truepiece:mode": 2, "truepiece:cast": true, "truepiece:blade": true });
C.setSetting("kizaru_spawn", 0);
f0 = H.particles.length;
H.queue.push(["w.entitySpawn", { entity: saved, cause: "Loaded" }]);
await tick(6);
check("one saved with the world stays when it loads, without arriving again", saved._valid && !!K.admiralOf(saved) && fxSince("truepiece:skybolt", f0) === 0);
check("one saved in flight or in Pure Light loads as himself", saved._eprops["truepiece:mode"] === 0 && saved._eprops["truepiece:cast"] === false && saved._eprops["truepiece:blade"] === false, saved._eprops);
C.setSetting("kizaru_spawn", 100);
saved.remove();
await tick(50);

look(p, { x: 0, y: 0, z: 1 });
home(p, O);
k = p.dimension.spawnEntity(ID, { x: O.x, y: 64, z: O.z + 9 });
await tick(3);
const st = K.admiralOf(k);
const quiet = () => {
  st.free = 1e9;
};
quiet();
await tick(10);
check("he spots the player and says so", /Admiral Kizaru/.test(msgs(p)) && K.admiralOf(k).target === p.id, msgs(p).slice(-200));

const fight = async (id, dx, dz, after = 60, dy = 0) => {
  heal(p);
  heal(k);
  home(p, O);
  p._physics = false;
  home(k, { x: O.x + dx, y: O.y + dy, z: O.z + dz });
  k._ground = true;
  await tick(12);
  p._dmg = [];
  const n0 = H.played.length;
  const f = H.particles.length;
  const ok = K.castAs(k, id, p);
  quiet();
  await tick(1);
  const cast = k._eprops["truepiece:cast"];
  const blade = k._eprops["truepiece:blade"];
  let mode = k._eprops["truepiece:mode"];
  let orb = 0;
  for (let i = 0; i < after; i++) {
    quiet();
    await tick(1);
    heal(p);
    if (k._eprops["truepiece:mode"] === 2) orb++;
    mode = Math.max(mode, k._eprops["truepiece:mode"]);
  }
  await settleCast(k);
  p._physics = true;
  return { ok, cast, blade, orb, mode, played: H.played.slice(n0).filter(([e]) => e === k.id).map(([, n]) => n.replace("animation.truepiece.player.", "")), fx: H.particles.slice(f), hits: hitsOn(p, k) };
};

let r = await fight("pika_beam", 3, 9);
check("the beam hits a player off to the side", r.ok && r.hits.length >= 1 && Math.abs(r.hits[0].amount - 7.2) < 0.01, r.hits);
check("the beam's pose plays on him, on the player's controller", r.played.includes("pika_beam") &&
  H.played.some(([id, n, , c]) => id === k.id && n === "animation.truepiece.player.pika_beam" && c === "truepiece_form"));
check("his stance gives way to the pose while he casts", r.cast === true && k._eprops["truepiece:cast"] === false);
check("he stands still while he casts", !k.getEffect("slowness"));

r = await fight("pika_beam", 5, 12, 60, 6);
check("he aims up and down too", r.hits.length >= 1, r.hits);

r = await fight("pika_kick", 0, 12);
check("the kick flashes him next to the player", r.hits.length >= 1 && Math.hypot(k._loc.x - O.x, k._loc.z - O.z) < 6 && r.played.includes("pika_kick"), r.hits);

r = await fight("pika_jewels", 0, 14, 60);
check("the pearl storm lands several hits", r.hits.length >= 3 && r.hits.every((h) => h.amount <= 3.01) && r.played.includes("pika_jewels"), r.hits.length);

r = await fight("pika_flash", 0, 6);
check("the flash hurts and blinds", r.hits.length >= 1 && !!p._effects.blindness && r.played.includes("pika_flash"));

r = await fight("pika_mirror", 0, 30, 60);
check("he flies as an orb of light to the player", r.orb >= 15 && r.mode === 2 && Math.hypot(k._loc.x - O.x, k._loc.z - O.z) < 8, { orb: r.orb, at: k._loc });
check("he takes flight and lands with the player's poses", r.played.includes("pika_mirror") && r.played.includes("pika_land") && k._eprops["truepiece:mode"] === 0);
check("Yata no Kagami doesn't ram", r.hits.length === 0);

const pool = K.choices({ cds: {}, light: 0 }, 8, 1e6);
check("he picks a skill that suits the distance", pool.includes("pika_beam") && pool.includes("pika_kick") && pool.includes("pika_flash") && !pool.includes("pika_mirror"), pool);
check("a used skill recharges", !K.choices({ cds: { pika_beam: 100 }, light: 0 }, 8, 50).includes("pika_beam") && K.choices({ cds: { pika_beam: 100 }, light: 0 }, 8, 100).includes("pika_beam"));
check("every skill of the Pika Pika no Mi is in his sets", ["pika_beam", "pika_kick", "pika_mirror", "pika_jewels", "pika_flash", "light_sword", "light_flight", "light_sun"]
  .every((id) => Object.values(K.KIZARU_SETS).flat().includes(id)));

home(k, { x: O.x, y: O.y, z: O.z + 9 });
heal(p);
f0 = H.particles.length;
let n0 = H.played.length;
K.glow(k);
await tick(1);
check("Pure Light wraps him in light", k._eprops["truepiece:mode"] === 1 && plays(k, "pika_glow", n0) === 1 && !!k.getEffect("speed") && !!st.light);
await tick(14);
check("he transforms with a burst", fxSince("truepiece:lightflash", f0) >= 1 && fxSince("truepiece:pillar", f0) >= 1);
await settleCast(k);
quiet();
r = await fight("light_sword", 0, 4, 60);
check("Ama no Murakumo cuts three times", r.hits.length === 3 && r.blade === true && k._eprops["truepiece:blade"] === false && r.played.includes("light_sword"), r.hits);
check("Pure Light hits harder", Math.abs(r.hits[0].amount - 9 * 0.84) < 0.01, r.hits[0]);
r = await fight("light_flight", 0, 22, 60);
check("he rams the player at the speed of light", r.orb >= 5 && r.hits.length >= 1 && Math.abs(r.hits[0].amount - 8.4) < 0.01 && r.played.includes("pika_mirror"), { orb: r.orb, hits: r.hits });
r = await fight("light_sun", 0, 16, 80);
check("he hurls a small sun", r.fx.some((x) => x.id === "truepiece:lightflash") && r.hits.some((h) => Math.abs(h.amount - 22 * 0.84) < 0.01) && r.played.includes("light_sun"), r.hits);
st.light = 1;
await tick(6);
check("Pure Light fades after its time", !st.light && k._eprops["truepiece:mode"] === 0 && !k.getEffect("speed"));

heal(p);
const cow = spawn("minecraft:cow", { x: O.x, y: 64, z: O.z + 6 });
const golem = spawn("minecraft:iron_golem", { x: O.x + 3, y: 64, z: O.z + 6 });
const wolf = spawn("minecraft:wolf", { x: O.x - 3, y: 64, z: O.z + 6 });
wolf._tamedTo = p.id;
const other = spawn(ID, { x: O.x + 3, y: 64, z: O.z + 12 });
check("he hurts players and their pets, not animals, golems or another admiral", C.canHit(k, p) && C.canHit(k, wolf) && !C.canHit(k, cow) && !C.canHit(k, golem) && !C.canHit(k, other));
k._lastHurt = -99;
Math.random = () => 0.99;
k.applyDamage(5, { cause: "entityAttack", damagingEntity: golem });
await tick(1);
check("whoever attacks him becomes his foe", C.canHit(k, golem));
[cow, golem, wolf, other].forEach((e) => e.remove());

const blow = async (rnd) => {
  Math.random = () => rnd;
  k._lastHurt = -99;
  const h = hp(k);
  k.applyDamage(8, { cause: "entityAttack", damagingEntity: p });
  await tick(1);
  return h - hp(k);
};
heal(k);
check("a blow can pass through his body of light", (await blow(0.3)) === 0);
check("other blows land", (await blow(0.4)) === 8);
st.light = system.currentTick + 500;
check("Pure Light dodges more", (await blow(0.5)) === 0 && (await blow(0.6)) === 8);
st.light = 0;
st.fly = { kind: "mirror", t: 5, on: true };
Math.random = () => 0.999;
k._lastHurt = -99;
let h0 = hp(k);
k.applyDamage(8, { cause: "projectile", damagingEntity: p });
check("nothing touches him while he flies", hp(k) === h0);
Math.random = () => 0;
k._lastHurt = -99;
C.hurt(p, k, 10);
check("skills always land", h0 - hp(k) === 10, h0 - hp(k));
st.fly = undefined;
k._eprops["truepiece:mode"] = 0;
k._lastHurt = -99;
h0 = hp(k);
k.applyDamage(8, { cause: "fall" });
k.applyDamage(8, { cause: "lightning" });
check("falls and lightning don't hurt him", hp(k) === h0);
Math.random = seeded(7);

const levelled = mkPlayer("Zoro", { x: O.x + 40, y: 64, z: O.z });
await join(levelled);
S.setPlv(levelled, 100);
await tick(2);
const vet = S.scaleOf(100);
const boss = S.scaleOf(K.BOSS_LEVEL);
levelled._lastHurt = -99;
levelled._dmg = [];
C.hurt(k, levelled, 10);
check("he fights as a level 50 against stronger players", Math.abs(levelled._dmg[0].applied - 10 * Math.sqrt(boss / vet)) < 0.02, levelled._dmg[0]);
p._lastHurt = -99;
p._dmg = [];
heal(p);
C.hurt(k, p, 10);
check("he hurts a new player as an equal", Math.abs(p._dmg[0].applied - 10) < 0.02);
H.difficulty = "Hard";
heal(p);
heal(k);
home(p, O);
home(k, { x: O.x, y: O.y, z: O.z + 9 });
await tick(12);
p._dmg = [];
K.castAs(k, "pika_beam", p);
await tick(20);
await settleCast(k);
check("he hits harder on Hard", hitsOn(p, k).some((h) => Math.abs(h.amount - 12 * 0.75) < 0.01), hitsOn(p, k));
H.difficulty = "Normal";
levelled.remove();
H.players = H.players.filter((q) => q !== levelled);

const wet = async () => {
  k._water = true;
  st.free = 0;
  st.cds = {};
  const a = H.played.length;
  await tick(200);
  const cast = H.played.slice(a).filter(([id]) => id === k.id).length;
  k._water = false;
  return cast;
};
home(k, { x: O.x, y: O.y, z: O.z + 9 });
heal(p);
check("he can't use his skills in water", (await wet()) === 0);

st.free = 0;
st.cds = {};
st.light = 0;
st.lightReady = 0;
const used = new Set();
let sawLight = false;
const distances = [4, 7, 12, 20, 28, 34];
for (let i = 0; i < 150; i++) {
  if (i % 3 === 0) {
    heal(p);
    home(p, O);
    if (!st.fly && !st.casting) home(k, { x: O.x, y: O.y, z: O.z + distances[(i / 3) % distances.length] });
  }
  if (i === 40) k._hp = 200;
  if (i === 90) k._hp = 600;
  const a = H.played.length;
  await tick(20);
  for (const [id, n] of H.played.slice(a)) if (id === k.id) used.add(n.replace("animation.truepiece.player.", ""));
  if (k._eprops["truepiece:mode"] === 1) sawLight = true;
  if (st.fly?.on) used.add("flew");
}
check("left to fight, he uses all of his human skills", ["pika_beam", "pika_kick", "pika_jewels", "pika_flash", "pika_mirror"].every((x) => used.has(x)), [...used]);
check("badly hurt, he becomes Pure Light on his own", sawLight && used.has("pika_glow"));
check("and draws on every Pure Light skill", ["light_sword", "light_sun"].every((x) => used.has(x)) && used.has("flew"), [...used]);

p._mode = "Creative";
st.free = 0;
st.cds = {};
st.target = undefined;
home(k, { x: O.x, y: O.y, z: O.z + 9 });
n0 = H.played.length;
await tick(200);
check("he leaves creative players alone", H.played.slice(n0).filter(([id]) => id === k.id).length === 0);
p._mode = "Survival";

k.remove();
await tick(50);

C.setSetting("level_xp", 1);
const q = mkPlayer("Nami", { x: O.x + 4, y: 64, z: O.z });
await join(q);
await tick(12);
heal(p);
home(p, O);
k = p.dimension.spawnEntity(ID, { x: O.x, y: 64, z: O.z + 8 });
await tick(3);
K.admiralOf(k).free = 1e9;
Math.random = () => 0.99;
k._lastHurt = -99;
C.hurt(q, k, 5);
await tick(12);
const xp0 = [S.pxpOf(p), S.pxpOf(q)];
const lv0 = [S.plvOf(p), S.plvOf(q)];
const total = (e) => {
  let t = S.pxpOf(e);
  for (let l = 1; l < S.plvOf(e); l++) t += S.pxpNeeded(l);
  return t;
};
const t0 = [total(p), total(q)];
const items0 = live("minecraft:item").length;
const drops0 = live("truepiece:drop").length;
k._lastHurt = -99;
C.hurt(p, k, 5000);
await tick(4);
await flush();
check("he falls", !k._valid);
check("everyone who fought him gets level XP", total(p) - t0[0] >= 150 && total(q) - t0[1] >= 150, [total(p) - t0[0], total(q) - t0[1], xp0, lv0]);
check("the record counts admirals", R.records(p).admirals === 1 && R.records(q).admirals === 1);
const left = live("truepiece:drop").slice(drops0);
const kinds = left.map((e) => e.getDynamicProperty("tp:item"));
check("he always drops the Pika Pika no Mi and his coat, in 3D", live("minecraft:item").length === items0 && kinds.length === 2 &&
  kinds.includes("truepiece:fruit_pika") && kinds.includes("truepiece:kizaru_coat"), kinds);
check("side by side, not one inside the other", Math.abs(left[0]._loc.x - left[1]._loc.x) > 1, left.map((e) => e._loc));
check("each drop shows its name", left.some((e) => /Coat/.test(e.nameTag)) && left.some((e) => /no Mi/.test(e.nameTag)), left.map((e) => e.nameTag));
check("the news names the fighters", /was defeated by/.test(msgs(p)) && /He dropped the Pika Pika no Mi and his coat!/.test(msgs(q)));

C.setSetting("kizaru_fruit", 0);
k = p.dimension.spawnEntity(ID, { x: O.x, y: 64, z: O.z + 8 });
await tick(3);
K.admiralOf(k).free = 1e9;
const d0 = live("truepiece:drop").length;
k._lastHurt = -99;
C.hurt(p, k, 5000);
await tick(4);
await flush();
const only = live("truepiece:drop").slice(d0).map((e) => e.getDynamicProperty("tp:item"));
check("with the fruit switched off he still leaves his coat", only.length === 1 && only[0] === "truepiece:kizaru_coat", only);
k = p.dimension.spawnEntity(ID, { x: O.x, y: 64, z: O.z + 8 });
await tick(3);
K.admiralOf(k).free = 1e9;
const g2 = spawn("minecraft:iron_golem", { x: O.x, y: 64, z: O.z + 10 });
const d1 = live("truepiece:drop").length;
const rec = R.records(p).admirals;
k._lastHurt = -99;
Math.random = () => 0.999;
k.applyDamage(5000, { cause: "entityAttack", damagingEntity: g2 });
await tick(4);
check("no reward when nobody fought him", !k._valid && R.records(p).admirals === rec && live("truepiece:drop").length === d1);
g2.remove();

const dog = spawn("minecraft:wolf", { x: O.x, y: 64, z: O.z + 9 });
dog._tamedTo = q.id;
k = p.dimension.spawnEntity(ID, { x: O.x, y: 64, z: O.z + 8 });
await tick(3);
K.admiralOf(k).free = 1e9;
k._lastHurt = -99;
k.applyDamage(5000, { cause: "entityAttack", damagingEntity: dog });
await tick(4);
check("a pet's owner is credited", R.records(q).admirals === 2 && R.records(p).admirals === rec, [R.records(q).admirals, R.records(p).admirals]);
dog.remove();
C.setSetting("level_xp", 0);
Math.random = seeded(99);

const M = await import("./menu.mjs");
choose(/^Guide/, "Usopp");
choose(/^Admiral Kizaru/, "Usopp");
await M.openHub(p);
await tick(2);
const page = bare(lastForm("Usopp", /^Admiral Kizaru$/)?._body);
check("the Guide explains him and his settings", /Pure Light/.test(page) && /spawn in this world: 100%/.test(page) && /level 50/.test(page), page);
choose(/^Records/, "Usopp");
await M.openHub(p);
await tick(2);
check("the Records count admirals", /Admirals defeated: 2/.test(bare(lastForm("Usopp", /^Records$/)?._body)), lastForm("Usopp", /^Records$/)?._body);
done();
