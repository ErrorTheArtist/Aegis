import { readFileSync } from "node:fs";
import { join as pjoin } from "node:path";
import { H, ROOT, boot, check, choose, done, flush, hp, join, lastForm, look, mkPlayer, msgs, spawn, system, tick } from "./harness.mjs";

const seeded = (n) => () => {
  n = (n * 1103515245 + 12345) % 2147483648;
  return n / 2147483648;
};
Math.random = seeded(20261230);

await boot();
const C = await import("./core.mjs");
const K = await import("./kaido.mjs");
const S = await import("./stats.mjs");
const R = await import("./records.mjs");
const F = await import("./fruits.mjs");

const ID = "truepiece:kaido";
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
const O = { x: 7000.5, y: 64, z: 7000.5 };
const form = (k) => k._eprops["truepiece:form"];

const rule = readJson("behavior_pack", "spawn_rules", "kaido.json")["minecraft:spawn_rules"];
const cond = rule.conditions[0];
check("he spawns in the world like a monster", rule.description.identifier === ID && rule.description.population_control === "monster" &&
  !!cond["minecraft:spawns_on_surface"] && cond["minecraft:brightness_filter"].max === 15 && cond["minecraft:brightness_filter"].min === 0 &&
  cond["minecraft:weight"].default === 1 && cond["minecraft:density_limit"].surface === 1 && cond["minecraft:spawn_event"].event === "truepiece:natural");
const out = cond["minecraft:biome_filter"].filter((f) => f.operator === "not").map((f) => f.value);
check("never in the Nether, the End or the ocean", ["nether", "the_end", "ocean"].every((b) => out.includes(b)));
const ent = readJson("behavior_pack", "entities", "kaido.json")["minecraft:entity"];
check("he is a boss with a health bar", ent.components["minecraft:health"].max === 900 && !!ent.components["minecraft:boss"] && ent.description.is_spawnable);
check("which carries his name", ent.components["minecraft:boss"].name === "Kaido of the Beasts", ent.components["minecraft:boss"]);
check("he has a body for each form", ["human", "hybrid", "dragon"].every((f) => ent.component_groups[`truepiece:${f}`] && ent.events[`truepiece:as_${f}`]) &&
  ent.component_groups["truepiece:dragon"]["minecraft:physics"].has_gravity === false);
const loot = readJson("behavior_pack", "loot_tables", "entities", "kaido.json");
check("he drops treasure", JSON.stringify(loot).includes("minecraft:emerald") && JSON.stringify(loot).includes("minecraft:gold_ingot"));
check("his spawn settings are world settings", C.setting("kaido_spawn") === 100 && C.setting("kaido_fruit") === 100);

const client = readJson("resource_pack", "entity", "kaido.entity.json")["minecraft:client_entity"].description;
const bonesOf = (f) => Object.fromEntries(readJson("resource_pack", "models", "entity", `${f}.geo.json`)["minecraft:geometry"][0].bones.map((b) => [b.name, b]));
const same = (merged, parts) => {
  const m = bonesOf(merged);
  const mine = Object.values(m).flatMap((b) => (b.cubes ?? []).map((c) => [b.name, JSON.stringify(c)]));
  const theirs = new Set(parts.flatMap((part) => Object.values(bonesOf(part)).flatMap((b) => (b.cubes ?? []).map((c) => `${b.name}|${JSON.stringify(c)}`))));
  return mine.length > 500 && mine.every(([n, c]) => theirs.has(`${n}|${c}`));
};
check("his hybrid is the Seiryu fruit's own hybrid", client.textures.hybrid === "textures/models/armor/truepiece/seiryu_hybrid" &&
  same("kaido_hybrid", ["hybrid_scales", "hybrid_horns"]) && Object.values(client.animations).includes("animation.truepiece.hybrid.tail"));
check("his dragon is the Seiryu fruit's own Azure Dragon", client.textures.dragon === "textures/models/armor/truepiece/seiryu_dragon" &&
  same("kaido_dragon", ["dragon_body", "dragon_head"]) && Object.values(client.animations).includes("animation.truepiece.dragon.body"));
check("only his human form is his own sculpt", client.textures.default === "textures/entity/truepiece/kaido" && Object.keys(bonesOf("kaido")).includes("club"));

const readme = readFileSync(pjoin(ROOT, "README.md"), "utf8");
const at = readme.indexOf("\n## Kaido of the Beasts\n");
const about = at < 0 ? "" : readme.slice(at, readme.indexOf("\n## ", at + 5));
const named = Object.keys(K.KAIDO_SKILLS).filter((id) => !about.includes(`\n| ${F.MOVES[id].name.replace(/§./g, "")} |`));
check("the README tells how he fights, skill by skill", about.length > 1000 && !named.length, named);
check("every skill of the Uo Uo no Mi is his", Object.entries(F.MOVES).filter(([, m]) => m.fruit === "seiryu" && !m.toggle).every(([id]) => K.KAIDO_SKILLS[id]),
  Object.entries(F.MOVES).filter(([id, m]) => m.fruit === "seiryu" && !m.toggle && !K.KAIDO_SKILLS[id]).map(([id]) => id));

const p = mkPlayer("Momo", { ...O });
await join(p);
await tick(12);

const natural = (loc) => p.dimension.spawnEntity(ID, loc, { spawnEvent: "truepiece:natural" });

C.setSetting("kaido_spawn", 0);
let k = natural({ x: O.x + 200, y: 64, z: O.z });
await tick(4);
check("no natural spawns when the setting is 0", !k._valid);
C.setSetting("kaido_spawn", 100);
let f0 = H.particles.length;
const egg = p.dimension.spawnEntity(ID, { x: O.x + 60, y: 64, z: O.z });
await tick(4);
check("a spawn egg always works", egg._valid && !!K.emperorOf(egg) && form(egg) === 0 && egg._groups.includes("truepiece:human"));
check("he arrives in a storm", fxSince("truepiece:storm", f0) >= 1);
k = natural({ x: O.x + 120, y: 64, z: O.z });
await tick(4);
check("never two natural bosses close together", !k._valid);
const admiral = p.dimension.spawnEntity("truepiece:kizaru", { x: O.x + 400, y: 64, z: O.z });
await tick(4);
k = natural({ x: O.x + 440, y: 64, z: O.z });
await tick(4);
check("not even next to an admiral", !k._valid);
admiral.remove();
k = natural({ x: O.x + 700, y: 64, z: O.z });
await tick(4);
check("another can come far away", k._valid && !!K.emperorOf(k));
k.remove();
egg.remove();
await tick(50);
check("a gone emperor is forgotten", !K.emperorOf(k) && !K.emperorOf(egg));

const early = spawn(ID, { x: O.x + 20, y: 64, z: O.z });
await tick(45);
check("one that was already in the world is picked up", !!K.emperorOf(early));
early.remove();
await tick(50);

const saved = spawn(ID, { x: O.x + 20, y: 64, z: O.z });
saved.triggerEvent("truepiece:as_dragon");
Object.assign(saved._eprops, { "truepiece:natural": true, "truepiece:cast": true, "truepiece:jaw": true });
C.setSetting("kaido_spawn", 0);
f0 = H.particles.length;
H.queue.push(["w.entitySpawn", { entity: saved, cause: "Loaded" }]);
await tick(6);
check("one saved with the world stays when it loads, without arriving again", saved._valid && !!K.emperorOf(saved) && fxSince("truepiece:storm", f0) === 0);
check("one saved as the dragon comes back down as the hybrid", form(saved) === 1 && saved._eprops["truepiece:cast"] === false && saved._eprops["truepiece:jaw"] === false &&
  !saved._floats, saved._eprops);
C.setSetting("kaido_spawn", 100);
saved.remove();
await tick(50);

look(p, { x: 0, y: 0, z: 1 });
home(p, O);
k = p.dimension.spawnEntity(ID, { x: O.x, y: 64, z: O.z + 9 });
await tick(3);
const st = K.emperorOf(k);
const quiet = () => {
  st.free = 1e9;
};
quiet();
await tick(10);
check("he spots the player and says so", /Kaido/.test(msgs(p)) && K.emperorOf(k).target === p.id, msgs(p).slice(-200));

const settle = async () => {
  for (let i = 0; i < 160 && st.casting; i++) await tick(1);
  await tick(1);
};
const fight = async (id, dx, dz, after = 60) => {
  heal(p);
  heal(k);
  home(p, O);
  p._physics = false;
  if (st.form !== "dragon") home(k, { x: O.x + dx, y: O.y, z: O.z + dz });
  else {
    k._loc = { x: O.x + dx, y: O.y + 8, z: O.z + dz };
    k._vel = { x: 0, y: 0, z: 0 };
  }
  await tick(12);
  p._dmg = [];
  const n0 = H.played.length;
  const f = H.particles.length;
  const y0 = k._loc.y;
  const ok = K.castAs(k, id, p);
  quiet();
  await tick(1);
  const cast = k._eprops["truepiece:cast"];
  let top = k._loc.y;
  let near = Infinity;
  for (let i = 0; i < after; i++) {
    quiet();
    await tick(1);
    heal(p);
    heal(k);
    top = Math.max(top, k._loc.y);
    near = Math.min(near, Math.hypot(k._loc.x - O.x, k._loc.z - O.z));
  }
  await settle();
  p._physics = true;
  return {
    ok,
    cast,
    rise: top - y0,
    near,
    played: H.played.slice(n0).filter(([e]) => e === k.id).map(([, n]) => n.replace("animation.truepiece.player.", "")),
    fx: H.particles.slice(f),
    hits: hitsOn(p, k),
  };
};

let r = await fight("seiryu_bolo", 0, 4);
check("Bolo Breath burns the player in front of him", r.ok && r.hits.length >= 1 && Math.abs(r.hits[0].amount - 5 * 0.65) < 0.01, r.hits);
check("the player's own pose plays on him", r.played.includes("bolo") &&
  H.played.some(([id, n, , c]) => id === k.id && n === "animation.truepiece.player.bolo" && c === "truepiece_form"));
check("his stance gives way while he casts", r.cast === true && k._eprops["truepiece:cast"] === false);
check("he stands still while he breathes fire, and walks again after", !k.getEffect("slowness"));

r = await fight("seiryu_kaifu", 3, 14);
check("Kaifu's wind blades reach a player off to the side", r.hits.length >= 1 && r.played.includes("kaifu"), r.hits);

r = await fight("seiryu_thunder", 0, 8, 30);
check("Thunder Bagua dashes in and smashes", r.hits.length >= 1 && r.near < 5 && r.played.includes("bagua"), { hits: r.hits, near: r.near });

r = await fight("seiryu_clouds", 0, 16, 45);
check("Flame Clouds carry him through the air toward the player", r.rise > 1 && r.near < 12 && r.played.includes("clouds"), { rise: r.rise, near: r.near });

r = await fight("seiryu_tatsumaki", 2, 14, 80);
check("Tatsumaki rises where the player stands", r.hits.length >= 1 && r.played.includes("tatsumaki"), r.hits);

const pool = K.choices({ form: "human", cds: {} }, 8, 1e6);
check("he picks a skill that suits the distance", pool.includes("seiryu_kaifu") && pool.includes("seiryu_thunder") && !pool.includes("seiryu_clouds") && !pool.includes("hybrid_tail"), pool);
check("a used skill recharges", !K.choices({ form: "human", cds: { seiryu_kaifu: 100 } }, 8, 50).includes("seiryu_kaifu") &&
  K.choices({ form: "human", cds: { seiryu_kaifu: 100 } }, 8, 100).includes("seiryu_kaifu"));
check("each form has its own skills", Object.values(K.KAIDO_SETS).flat().length >= 11 && K.KAIDO_SETS.dragon.every((id) => id.startsWith("dragon_")) &&
  K.KAIDO_SETS.hybrid.filter((id) => id.startsWith("hybrid_")).length === 3);

heal(p);
heal(k);
home(k, { x: O.x, y: O.y, z: O.z + 9 });
st.free = 0;
st.cds = {};
f0 = H.particles.length;
let n0 = H.played.length;
k._hp = Math.floor(k._max * 0.6);
for (let i = 0; i < 12 && st.form === "human"; i++) await tick(1);
check("hurt, he takes his hybrid form", st.form === "hybrid" && form(k) === 1 && k._groups.includes("truepiece:hybrid") && !k._groups.includes("truepiece:human"));
check("with the hybrid's roar and its storm", plays(k, "roar", n0) === 1 && fxSince("truepiece:scales", f0) >= 1, H.played.slice(n0).filter(([id]) => id === k.id));
check("the hybrid is stronger and faster", !!k.getEffect("strength") && !!k.getEffect("speed"));
check("the player-only giant animations stay off him", H.played.slice(n0).every(([id, n]) => id !== k.id || !/hybrid_rise$|\.hybrid$/.test(n)));
await tick(30);
await settle();
quiet();

r = await fight("hybrid_ragnaraku", 0, 6, 50);
check("Ragnaraku leaps and crashes down", r.rise > 1.5 && r.hits.length >= 1 && Math.abs(r.hits[0].amount - 14 * 0.65 * 1.2) < 0.01 && r.played.includes("ragna_slam"),
  { rise: r.rise, hits: r.hits });
r = await fight("hybrid_kamaitachi", 0, 10);
check("Kamaitachi fans out its wind scythes", r.hits.length >= 1 && r.played.includes("kamaitachi"), r.hits);
r = await fight("hybrid_tail", 0, 3, 20);
check("Dragon Tail sweeps the player away", r.hits.length >= 1 && Math.abs(r.hits[0].amount - 9 * 0.65 * 1.2) < 0.01 && r.played.includes("tail_spin"), r.hits);

heal(p);
home(p, O);
home(k, { x: O.x, y: O.y, z: O.z + 9 });
st.free = 0;
st.cds = {};
st.dragonReady = 0;
f0 = H.particles.length;
n0 = H.played.length;
const ground = k._loc.y;
k._hp = Math.floor(k._max * 0.35);
for (let i = 0; i < 12 && st.form !== "dragon"; i++) await tick(1);
check("badly hurt, he becomes the Azure Dragon", st.form === "dragon" && form(k) === 2 && k._floats && k._groups.includes("truepiece:dragon"));
check("roaring, in a storm of lightning", k._eprops["truepiece:jaw"] === true && plays(k, "dragon_roar", n0) === 1 && fxSince("truepiece:storm", f0) >= 1);
for (let i = 0; i < 40; i++) {
  quiet();
  heal(k);
  heal(p);
  await tick(1);
}
check("and takes to the sky", k._loc.y - ground > 5, k._loc.y - ground);
check("the roar ends with his jaw closed", k._eprops["truepiece:jaw"] === false);
let low = Infinity;
let far = 0;
let close = Infinity;
for (let i = 0; i < 160; i++) {
  quiet();
  heal(k);
  heal(p);
  await tick(1);
  low = Math.min(low, k._loc.y - ground);
  const d = Math.hypot(k._loc.x - O.x, k._loc.z - O.z);
  far = Math.max(far, d);
  close = Math.min(close, d);
}
check("the dragon circles the player high above", low > 4 && far < 26 && close > 6, { low, far, close });
check("he keeps facing where he flies or looks", Number.isFinite(k._rot.x) && Number.isFinite(k._rot.y));

r = await fight("dragon_bolo", 4, 14, 60);
check("Bolo Breath at full power burns down from the sky", r.hits.length >= 1 && Math.abs(r.hits[0].amount - 10 * 0.65 * 1.35) < 0.01 && r.played.includes("dragon_breath"), r.hits);
r = await fight("dragon_rajin", 0, 16, 40);
check("Kamaitachi Rajin's thunder scythes find the player", r.hits.length >= 1 && r.played.includes("dragon_rake"), r.hits);
r = await fight("dragon_twister", 0, 12, 120);
check("the Dragon Twister swallows the player below", r.hits.length >= 3 && r.near < 6 && r.played.includes("dragon_whirl"), { hits: r.hits.length, near: r.near });
check("the dragon always roars to cast", plays(k, "dragon_roar") >= 1);

st.dragonEnd = 0;
n0 = H.played.length;
await tick(10);
check("the dragon comes back down as the hybrid after a while", st.form === "hybrid" && form(k) === 1 && !k._floats && !st.fly, { form: st.form, floats: k._floats });
check("he can't become the dragon again at once", st.dragonReady > system.currentTick + 600);
for (let i = 0; i < 60; i++) await tick(1);
check("and lands", k._ground && Math.abs(k._loc.y - ground) < 0.01, k._loc);

heal(p);
const cow = spawn("minecraft:cow", { x: O.x, y: 64, z: O.z + 6 });
const golem = spawn("minecraft:iron_golem", { x: O.x + 3, y: 64, z: O.z + 6 });
const wolf = spawn("minecraft:wolf", { x: O.x - 3, y: 64, z: O.z + 6 });
wolf._tamedTo = p.id;
const other = spawn(ID, { x: O.x + 3, y: 64, z: O.z + 12 });
const kz = spawn("truepiece:kizaru", { x: O.x - 3, y: 64, z: O.z + 12 });
check("he hurts players and their pets, not animals, golems or other bosses", C.canHit(k, p) && C.canHit(k, wolf) && !C.canHit(k, cow) && !C.canHit(k, golem) &&
  !C.canHit(k, other) && !C.canHit(k, kz));
k._lastHurt = -99;
Math.random = () => 0.99;
k.applyDamage(5, { cause: "entityAttack", damagingEntity: golem });
await tick(1);
check("whoever attacks him becomes his foe", C.canHit(k, golem));
[cow, golem, wolf, other, kz].forEach((e) => e.remove());

k._lastHurt = -99;
let h0 = hp(k);
for (const cause of ["fall", "lightning", "fire", "fireTick"]) {
  k._lastHurt = -99;
  k.applyDamage(8, { cause });
}
check("falls, lightning and fire don't hurt him", hp(k) === h0);
Math.random = seeded(7);

const levelled = mkPlayer("Yamato", { x: O.x + 40, y: 64, z: O.z });
await join(levelled);
S.setPlv(levelled, 100);
await tick(2);
const vet = S.scaleOf(100);
const boss = S.scaleOf(K.KAIDO_LEVEL);
levelled._lastHurt = -99;
levelled._dmg = [];
C.hurt(k, levelled, 10);
check("he fights as a level 70 against stronger players", Math.abs(levelled._dmg[0].applied - 10 * Math.sqrt(boss / vet)) < 0.02, levelled._dmg[0]);
p._lastHurt = -99;
p._dmg = [];
heal(p);
C.hurt(k, p, 10);
check("he hurts a new player as an equal", Math.abs(p._dmg[0].applied - 10) < 0.02);
levelled.remove();
H.players = H.players.filter((q) => q !== levelled);

H.difficulty = "Hard";
r = await fight("hybrid_tail", 0, 3, 20);
check("he hits harder on Hard", r.hits.length >= 1 && Math.abs(r.hits[0].amount - 9 * 0.65 * 1.25 * 1.2) < 0.01, r.hits);
H.difficulty = "Normal";

const castsFor = async (ticks) => {
  st.free = 0;
  st.cds = {};
  const a = H.played.length;
  await tick(ticks);
  return H.played.slice(a).filter(([id]) => id === k.id).length;
};
home(k, { x: O.x, y: O.y, z: O.z + 9 });
heal(p);
k._water = true;
check("he can't use his skills in water", (await castsFor(200)) === 0);
k._water = false;
H.difficulty = "Peaceful";
check("nor in Peaceful", (await castsFor(200)) === 0);
H.difficulty = "Normal";
p._mode = "Creative";
st.target = undefined;
check("he leaves creative players alone", (await castsFor(200)) === 0);
p._mode = "Survival";

k.remove();
await tick(50);

k = p.dimension.spawnEntity(ID, { x: O.x, y: 64, z: O.z + 9 });
await tick(3);
const st2 = K.emperorOf(k);
const used = new Set();
const forms = [];
const distances = [3, 6, 9, 14, 20, 26];
for (let i = 0; i < 240; i++) {
  if (i % 3 === 0) {
    heal(p);
    home(p, O);
    if (st2.form !== "dragon" && !st2.casting) home(k, { x: O.x, y: O.y, z: O.z + distances[(i / 3) % distances.length] });
  }
  if (i === 60) k._hp = Math.floor(k._max * 0.6);
  if (i === 120) {
    k._hp = Math.floor(k._max * 0.35);
    st2.dragonReady = 0;
  }
  if (i === 200) st2.dragonEnd = 0;
  const a = H.played.length;
  await tick(20);
  for (const [id, n] of H.played.slice(a)) if (id === k.id) used.add(n.replace("animation.truepiece.player.", ""));
  if (forms.at(-1) !== st2.form) forms.push(st2.form);
}
check("left to fight, he uses all of his human skills", ["bolo", "kaifu", "clouds", "bagua", "tatsumaki"].every((x) => used.has(x)), [...used]);
check("then all of his hybrid skills", ["ragna_rise", "kamaitachi", "tail_spin"].every((x) => used.has(x)), [...used]);
check("and all of the dragon's", ["dragon_breath", "dragon_rake", "dragon_whirl"].every((x) => used.has(x)), [...used]);
check("going through every form on his own, and back down from the sky", forms.join(">").startsWith("human>hybrid>dragon>hybrid"), forms);
k.remove();
await tick(50);

C.setSetting("level_xp", 1);
const q = mkPlayer("Luffy", { x: O.x + 4, y: 64, z: O.z });
await join(q);
await tick(12);
heal(p);
home(p, O);
k = p.dimension.spawnEntity(ID, { x: O.x, y: 64, z: O.z + 8 });
await tick(3);
K.emperorOf(k).free = 1e9;
Math.random = () => 0.99;
k._lastHurt = -99;
C.hurt(q, k, 5);
await tick(12);
const total = (e) => {
  let t = S.pxpOf(e);
  for (let l = 1; l < S.plvOf(e); l++) t += S.pxpNeeded(l);
  return t;
};
const t0 = [total(p), total(q)];
const items0 = live("minecraft:item").length;
const drops0 = live("truepiece:drop").length;
k._lastHurt = -99;
C.hurt(p, k, 50000);
await tick(4);
await flush();
check("he falls", !k._valid);
check("everyone who fought him gets level XP", total(p) - t0[0] >= 250 && total(q) - t0[1] >= 250, [total(p) - t0[0], total(q) - t0[1]]);
check("the record counts emperors", R.records(p).emperors === 1 && R.records(q).emperors === 1);
const left = live("truepiece:drop").slice(drops0);
const kinds = left.map((e) => e.getDynamicProperty("tp:item"));
check("he always drops the Uo Uo no Mi, Model: Seiryu and his coat, in 3D", live("minecraft:item").length === items0 && kinds.length === 2 &&
  kinds.includes("truepiece:fruit_seiryu") && kinds.includes("truepiece:kaido_coat"), kinds);
check("side by side, not one inside the other", Math.abs(left[0]._loc.x - left[1]._loc.x) > 1, left.map((e) => e._loc));
check("each drop shows its name", left.some((e) => /Coat/.test(e.nameTag)) && left.some((e) => /no Mi/.test(e.nameTag)), left.map((e) => e.nameTag));
check("the news names the fighters", /Kaido§7 was defeated by/.test(msgs(p)) && /He dropped the Uo Uo no Mi, Model: Seiryu and his coat!/.test(msgs(q)));

C.setSetting("kaido_fruit", 0);
k = p.dimension.spawnEntity(ID, { x: O.x, y: 64, z: O.z + 8 });
await tick(3);
K.emperorOf(k).free = 1e9;
const d0 = live("truepiece:drop").length;
k._lastHurt = -99;
C.hurt(p, k, 50000);
await tick(4);
await flush();
const only = live("truepiece:drop").slice(d0).map((e) => e.getDynamicProperty("tp:item"));
check("with the fruit switched off he still leaves his coat", only.length === 1 && only[0] === "truepiece:kaido_coat", only);
k = p.dimension.spawnEntity(ID, { x: O.x, y: 64, z: O.z + 8 });
await tick(3);
K.emperorOf(k).free = 1e9;
const g2 = spawn("minecraft:iron_golem", { x: O.x, y: 64, z: O.z + 10 });
const d1 = live("truepiece:drop").length;
const rec = R.records(p).emperors;
k._lastHurt = -99;
Math.random = () => 0.999;
k.applyDamage(50000, { cause: "entityAttack", damagingEntity: g2 });
await tick(4);
check("no reward when nobody fought him", !k._valid && R.records(p).emperors === rec && live("truepiece:drop").length === d1);
g2.remove();

const dog = spawn("minecraft:wolf", { x: O.x, y: 64, z: O.z + 9 });
dog._tamedTo = q.id;
k = p.dimension.spawnEntity(ID, { x: O.x, y: 64, z: O.z + 8 });
await tick(3);
K.emperorOf(k).free = 1e9;
k._lastHurt = -99;
k.applyDamage(50000, { cause: "entityAttack", damagingEntity: dog });
await tick(4);
check("a pet's owner is credited", R.records(q).emperors === 2 && R.records(p).emperors === rec, [R.records(q).emperors, R.records(p).emperors]);
dog.remove();
C.setSetting("level_xp", 0);
Math.random = seeded(99);

const M = await import("./menu.mjs");
choose(/^Guide/, "Momo");
choose(/^Kaido of the Beasts/, "Momo");
await M.openHub(p);
await tick(2);
const page = lastForm("Momo", /^Kaido of the Beasts$/)?._body ?? "";
check("the Guide explains him and his settings", /Azure Dragon/.test(page) && /spawn in this world: §b100%/.test(page) && /level 70/.test(page), page);
choose(/^Records/, "Momo");
await M.openHub(p);
await tick(2);
check("the Records count emperors", /Emperors defeated: §b2/.test(lastForm("Momo", /^Records$/)?._body ?? ""), lastForm("Momo", /^Records$/)?._body);
done();
