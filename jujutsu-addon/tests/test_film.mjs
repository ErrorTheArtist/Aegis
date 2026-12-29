import { H, POSES, boot, done, errors, fire, ok, player, reset, spawn, step } from "./harness.mjs";
import { world } from "@minecraft/server";

await boot({ paths: true, film: true });
const { cast, waits, isStill } = await import("./arts.mjs");
const { swear } = await import("./traits.mjs");
const { watching, screen } = await import("./film.mjs");
const { domainAt } = await import("./limitless.mjs");
const { gain } = await import("./energy.mjs");
const { AT, LONG, SHOTS, SCORE } = await import("./film_data.mjs");
const { turnRule, turnPref } = await import("./rules.mjs");
const dim = () => H.dims.overworld;
const has = (id) => H.entities.filter((e) => e.isValid && e.typeId === `jujutsu:${id}`);
const zombie = (x, z) => Object.assign(spawn("minecraft:zombie", { x, y: 64, z }), { hp: 1e4, max: 1e4 });

const guest = (x, z) => {
  const p = player({ x, y: 64, z });
  swear(p, "sorcerer");
  p.dyn.clan = "none";
  return p;
};
const lost = (e) => e.max - e.hp;

function gojo(x = 0, z = 0, yaw = 0) {
  const p = player({ x, y: 64, z });
  p.setRotation({ x: 0, y: yaw });
  swear(p, "sorcerer");
  p.dyn.clan = "gojo";
  step(25);
  gain(p, 1e4);
  p.lenses = [];
  p.heard = [];
  p.poses = [];
  return p;
}
const free = (p) => !watching(p) && p.locked.size === 0 && !p.hidden && !p.lens && !p.dyn.film && screen(p) === "n";
const sneak = (p) => {
  p.isSneaking = true;
  step(2);
  p.isSneaking = false;
};

{
  const p = gojo();
  const foe = zombie(0, 5);
  const other = zombie(-4, 7);
  const q = guest(5, 6);
  const far = guest(40, 0);
  step(5);
  far.heard = [];
  ok(cast(p, "unlimited_void") === undefined, "the film starts from one plain use");
  step(2);
  ok(watching(p) && watching(q) && !watching(far), "the caster and the caught watch, others don't");
  ok(p.heard.includes(SCORE) && q.heard.includes(SCORE) && !far.heard.includes(SCORE), "both hear the score");
  ok(p.hidden && q.hidden && p.locked.has(4) && p.locked.has(1) && !p.locked.has(5), "the view is locked but sneaking stays free");
  ok(p.poses.some((v) => v.name.endsWith("void_raise")), "the caster's body acts");
  const codes = new Set();
  const line = (o) => o.titles.at(-1)?.[1] ?? "";
  let most = 0;
  let worst = 0;
  for (let t = 2; t < AT.lift - 1; t++) {
    step(1);
    codes.add(screen(p));
    worst = Math.max(worst, lost(foe) + lost(q));
    most = Math.max(most, Math.hypot(foe.location.x, foe.location.z - 5));
  }
  ok(most < 0.2 && isStill(foe) && isStill(q), "the caught are held on the ground");
  ok(foe.location.y < 70 && p.location.y < 70, "nobody has left the ground before the dark");
  step(4);
  ok(p.location.y > 200 && foe.location.y > 200 && q.location.y > 200, "everyone caught is lifted in the dark");
  ok(Math.abs(p.rot.y) < 1, "the caster faces where they faced");
  ok(has("void_sky").length === 1 && has("void_dome").length === 1, "the void and the sphere stand");
  const gaps = [foe, other, q].map((e) => Math.hypot(e.location.x - p.location.x, e.location.z - p.location.z));
  ok(gaps.every((d) => d > 8), `the stage is clear ${gaps.map((d) => d.toFixed(1))}`);
  const seen = {};
  for (let t = AT.lift + 3; t < LONG - 3; t++) {
    step(1);
    codes.add(screen(p));
    for (const id of ["film_eye", "film_tunnel", "film_panes"]) if (has(id).length) (seen[id] ??= []).push(t);
    if (t === AT.home + 2) ok(Math.hypot(foe.location.x, foe.location.z - 5) < 0.3, "the caught are back in their places before the last shot");
  }
  ok(["film_eye", "film_tunnel", "film_panes"].every((k) => seen[k]?.length > 40), `the set appears ${Object.entries(seen).map(([k, v]) => `${k} ${v[0]}-${v.at(-1)}`)}`);
  ok(["b", "h", "d", "v"].every((c) => codes.has(c)), `bars and captions ${[...codes]}`);
  ok(lost(foe) === 0 && lost(q) === 0 && worst === 0, "nobody is hurt while it plays");
  ok(p.lenses.length === SHOTS.length, `every shot was filmed ${p.lenses.length}/${SHOTS.length}`);
  ok(q.lenses.length === SHOTS.length, "the caught see every shot");
  const [cam] = p.lenses.at(-1);
  ok(Math.hypot(cam.x - p.location.x, cam.y - p.location.y - 1.62, cam.z - p.location.z) < 0.1, "the last shot ends in the caster's eyes");
  const [eye] = q.lenses.at(-1);
  ok(Math.hypot(eye.x - q.location.x, eye.z - q.location.z) < 0.1, "and in each viewer's own");
  step(8);
  ok(free(p) && free(q), "everything is given back");
  ok(!p.cutOff && !q.cutOff, "the score rings out by itself");
  ok(!["film_eye", "film_tunnel", "film_panes"].some((k) => has(k).length), "the set is gone");
  ok(/^jjhud/.test(line(p)) && line(p).includes("jjhud21"), "the bars of the HUD are back");
  step(60);
  ok(lost(foe) >= 8 && lost(q) > 1, `then the domain does its work ${lost(foe)} ${lost(q)}`);
  ok(domainAt(dim(), p.location) !== undefined, "the domain still stands");
  step(110);
  ok(domainAt(dim(), p.location) === undefined && p.location.y < 70 && foe.location.y < 70 && q.location.y < 70, "it closes and everyone comes home");
  ok(Math.hypot(foe.location.x, foe.location.z - 5) < 0.3 && Math.hypot(q.location.x - 5, q.location.z - 6) < 0.3, "to where they were");
  ok(p.fogs.length === 0 && q.fogs.length === 0, "the fog has lifted");
  step(40);
  reset();
}

for (const [at, name] of [[40, "on the ground"], [180, "in the eye"], [240, "in the tunnel"], [420, "in the flood"]]) {
  const p = gojo();
  const foe = zombie(1, 6);
  const q = guest(-4, 5);
  step(3);
  cast(p, "unlimited_void");
  step(at);
  sneak(p);
  step(8);
  ok(free(p) && free(q), `the caster skips ${name}`);
  ok(p.cutOff?.includes(SCORE) && q.cutOff?.includes(SCORE), "the score stops");
  ok(p.location.y > 200 && foe.location.y > 200 && has("void_sky").length === 1, "and the domain is open");
  ok(!["film_eye", "film_tunnel", "film_panes"].some((k) => has(k).length), "without the set");
  step(60);
  ok(lost(foe) >= 8, "and works");
  step(120);
  ok(p.location.y < 70 && foe.location.y < 70 && Math.hypot(foe.location.x - 1, foe.location.z - 6) < 0.3, "and closes");
  step(40);
  reset();
}

{
  const p = gojo();
  const q = guest(0, 6);
  step(3);
  cast(p, "unlimited_void");
  step(60);
  sneak(q);
  step(8);
  ok(free(q) && watching(p), "a captive's sneak ends only their own view");
  const before = lost(q);
  step(LONG - 90);
  ok(watching(p) && q.location.y > 200 && isStill(q), "they stay held in the domain");
  step(40);
  ok(!watching(p) && lost(q) > before, "and it reaches them once it begins");
  step(200);
  reset();
}

for (const [name, act] of [["dies", (p) => ((p.hp = 0), fire("a.entityDie", { deadEntity: p, damageSource: {} }))], ["leaves", (p) => (fire("a.playerLeave", { playerId: p.id }), (p.isValid = false))]]) {
  for (const at of [60, 300]) {
    const p = gojo();
    const q = guest(3, 5);
    const foe = zombie(-3, 5);
    step(3);
    cast(p, "unlimited_void");
    step(at);
    act(p);
    step(12);
    ok(free(q) && !has("film_panes").length && !has("film_tunnel").length, `the caster ${name} at ${at}: the film ends`);
    ok(q.location.y < 70 && foe.location.y < 70 && domainAt(dim(), { x: 0, y: 64, z: 0 }) === undefined, "and everyone is home");
    ok(!isStill(foe), "and free");
    step(40);
    reset();
  }
}

{
  const p = gojo();
  const q = guest(3, 5);
  step(3);
  cast(p, "unlimited_void");
  step(300);
  fire("a.playerLeave", { playerId: q.id });
  q.isValid = false;
  step(20);
  ok(watching(p), "a captive who leaves doesn't end the film");
  q.isValid = true;
  fire("a.playerSpawn", { player: q, initialSpawn: true });
  step(3);
  ok(free(q), "and has their controls when they come back");
  sneak(p);
  step(200);
  reset();
}

{
  const p = gojo();
  p.dyn.film = true;
  p.locked.add(4);
  p.hidden = true;
  fire("a.worldLoad", {});
  step(4);
  ok(free(p), "a reload halfway gives everything back");
  reset();
}

{
  const p = gojo();
  turnPref(p, "film");
  zombie(0, 5);
  cast(p, "unlimited_void");
  step(30);
  ok(!watching(p) && p.location.y > 200, "switched off by the player, the domain opens at once");
  step(220);
  reset();
  const r = gojo();
  turnRule("film");
  cast(r, "unlimited_void");
  step(30);
  ok(!watching(r) && r.location.y > 200, "and by the world");
  turnRule("film");
  step(220);
  reset();
}

{
  const p = gojo();
  for (const [a, b] of [[[-2, 64, -2], [2, 72, -1.2]], [[-2, 64, 1.2], [2, 72, 2]], [[-2, 64, -2], [-1.2, 72, 2]], [[1.2, 64, -2], [2, 72, 2]]]) H.solids.push({ a, b });
  cast(p, "unlimited_void");
  step(3);
  ok(!watching(p), "with no room for a camera it opens at once");
  step(240);
  reset();
}

{
  const p = gojo();
  const q = guest(2, 4);
  turnPref(q, "film");
  step(3);
  cast(p, "unlimited_void");
  step(200);
  ok(!watching(q) && isStill(q) && q.location.y > 200, "a captive without cutscenes is only held");
  sneak(p);
  step(220);
  ok(q.location.y < 70 && !isStill(q), "and let go");
  reset();
}

{
  const p = gojo();
  p.inputInfo.lastInputModeUsed = "Touch";
  cast(p, "unlimited_void");
  step(3);
  ok(p.hidden && p.spared === 1, "on a touch screen the buttons stay, so it can be skipped");
  sneak(p);
  step(24);
  sneak(p);
  step(10);
  ok(free(p), "and it can");
  step(220);
  reset();
}

{
  const p = gojo();
  const boss = spawn("jujutsu:mahoraga", { x: 0, y: 64, z: 8 });
  step(5);
  cast(p, "unlimited_void");
  let acted = 0;
  for (let t = 0; t < LONG; t++) {
    step(1);
    acted = Math.max(acted, boss.getProperty("jujutsu:cast") ?? 0);
  }
  ok(acted === 0 && lost(p) === 0, "Mahoraga is held through the film");
  step(240);
  reset();
}

ok(POSES["animation.jujutsu.player.void_master"].animation_length + AT.still / 20 >= LONG / 20 - 0.05, "the last pose lasts until the end");
ok(waits !== undefined && errors.length === 0, "no errors");
world.setDynamicProperty("rule_film", undefined);
done();
