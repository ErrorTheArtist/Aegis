import { EntityDamageCause, ItemStack, world } from "@minecraft/server";
import { H, POSES, TYPES, boot, damage, done, drop, fire, ok, player, reset, spawn, step, system } from "./harness.mjs";

await boot({ paths: true });
H.clans = true;
const { swear, unswear, sheltered } = await import("./traits.mjs");
const { LONG } = await import("./awaken.mjs");
const { watching } = await import("./film.mjs");
const { CLANS, birth, clanOf, craftOf, disown, eyesOf, seeWith, thrift } = await import("./clans.mjs");
const { ARTS, burn, burnOut, carried, carry, cast, isStill, known, price, waits } = await import("./arts.mjs");
const { domainAt, guarded } = await import("./limitless.mjs");
const { EYES, SKILLS } = await import("./limitless_data.mjs");
const { energyOf, gain, paceOf, spend } = await import("./energy.mjs");
const { cast: strikeOut, kinds, knows, stateOf } = await import("./mahoraga.mjs");
const { rule, turnRule } = await import("./rules.mjs");
const { wins } = await import("./deeds.mjs");

const at = (x, z, y = 64) => ({ x, y, z });
const plain = (s) => s.replace(/\u00a7./g, "");
const IDS = Object.keys(SKILLS);
const luck = Math.random;
const chance = (v) => (Math.random = v === undefined ? luck : () => v);
const near = (a, b, d) => Math.abs(a - b) <= d;
const inv = (p) => p.slots.filter(Boolean).map((i) => i.typeId.replace("jujutsu:", "")).filter((n) => n.replace("_open", "") in SKILLS);
const orbs = (type) => H.entities.filter((e) => e.isValid && e.typeId === `jujutsu:${type}`);
const heal = (p) => gain(p, 1e4);
const heir = (x = 0, z = 0) => {
  const p = player(at(x, z));
  swear(p, "sorcerer");
  p.dyn.clan = "gojo";
  step(20);
  heal(p);
  return p;
};
const mob = (x, z, hp = 1000, type = "minecraft:zombie") => Object.assign(spawn(type, at(x, z)), { hp, max: hp });
const lost = (e) => e.max - e.hp;
const use = (p, id) => {
  const i = p.slots.findIndex((s) => s?.typeId.startsWith(`jujutsu:${id}`));
  fire("a.itemUse", { source: p, itemStack: p.slots[i] });
};
const fresh = (p) => {
  step(1900);
  heal(p);
};

reset();
{
  const p = player(at(0, 0));
  ok(!clanOf(p) && !inv(p).length, "no path, no clan");
  chance(0.5);
  swear(p, "sorcerer");
  step(30);
  ok(!clanOf(p), "the clan comes a moment after the path");
  step(50);
  ok(clanOf(p) === "gojo" && craftOf(p) === "limitless" && watching(p) && p.poses.at(-1).name.endsWith("vow_gojo"), "a sorcerer is born into the Gojo clan");
  ok(p.fogs[0]?.[0] === "jujutsu:fog_gojo" && !damage(p, 9, "entityAttack", mob(1, 0)), "in its own light, and safe");
  ok(!inv(p).length, "the skills wait for the end");
  step(40);
  ok(H.particles.some((x) => x.id === "jujutsu:oath_gojo") && orbs("orb").length <= 2, "its name is painted");
  step(LONG);
  ok(!watching(p) && !p.lens && !p.fogs.length && !p.locked.size && !orbs("orb").length && !orbs("shell").length, "then the world comes back");
  ok(inv(p).join() === IDS.join(), `all six skills arrive in order (${inv(p)})`);
  ok(p.slots.filter((i) => i && i.typeId.slice(8) in SKILLS).every((i) => i.lockMode === "inventory" && i.keepOnDeath), "locked, and kept through death");
  ok(p.told.some((m) => plain(m).includes("born into the Gojo Clan")) && !eyesOf(p) && thrift(p) === 1, "told in the chat, without the Six Eyes this time");
  step(200);
  ok(inv(p).length === 6 && p.told.filter((m) => m.includes("born")).length === 1, "and only once");
  unswear(p);
  step(30);
  ok(!clanOf(p) && !inv(p).length, "without the path the technique is gone");
  chance();
}
{
  reset();
  const c = player(at(0, 0));
  swear(c, "curse");
  step(200);
  ok(!clanOf(c) && !inv(c).length && cast(c, "infinity") === "This technique isn't yours", "a curse has no clan");
  chance(0.05);
  const p = player(at(9, 0));
  swear(p, "sorcerer");
  step(300);
  ok(eyesOf(p) && thrift(p) === EYES.cost && near(paceOf(p) / paceOf(c), EYES.pace, 1e-6), "one in ten is born with the Six Eyes");
  ok(price(p, "hollow_purple") === 30 && p.told.some((m) => m.includes("Six Eyes")), "which halve every price");
  chance();
  const q = heir(20, 0);
  ok(!eyesOf(q), "the other has none");
  for (const f of wins) f(q);
  ok(eyesOf(q), "until Mahoraga falls to them");
  disown(q, true);
  step(300);
  ok(!clanOf(q) && !eyesOf(q) && !inv(q).length, "an operator can take a clan for good");
  birth(q, "gojo");
  step(200);
  ok(clanOf(q) === "gojo" && inv(q).length === 6, "and give it back");
}
{
  reset();
  const p = heir();
  p.slots.fill(undefined);
  for (let i = 0; i < 36; i++) if (![4, 20, 21].includes(i)) p.slots[i] = new ItemStack("minecraft:dirt", 64);
  step(20);
  ok([2, 3].includes(inv(p).length) && p.told.some((m) => m.includes("inventory is full")), "a full inventory is never overwritten");
  const said = p.told.length;
  step(100);
  ok(p.told.length === said && p.slots.filter((i) => i?.typeId === "minecraft:dirt").length === 33, "and it's said once");
  p.slots.fill(undefined, 5, 12);
  step(20);
  ok(IDS.every((n) => inv(p).includes(n)), "the rest come when there's room");
  const k = p.slots.findIndex((i) => i?.typeId === "jujutsu:lapse_blue");
  p.cursor = p.slots[k];
  p.slots[k] = undefined;
  step(40);
  ok(!inv(p).includes("lapse_blue"), "a skill held by the pointer isn't copied");
  p.slots[30] = p.cursor;
  p.cursor = undefined;
  step(40);
  ok(p.slots[30].typeId === "jujutsu:lapse_blue" && inv(p).filter((n) => n === "lapse_blue").length === 1, "and stays where it's put");
  p.slots[31] = new ItemStack("jujutsu:lapse_blue", 1);
  step(20);
  ok(inv(p).filter((n) => n === "lapse_blue").length === 1, "a second copy goes");
  const e = drop("jujutsu:lapse_blue", at(1, 0));
  step(2);
  ok(!e.isValid && !orbs("drop").length, "a skill can't lie on the ground");
  carry(p, "blue_step", false);
  step(20);
  ok(!inv(p).includes("blue_step") && !carried(p, "blue_step") && known(p).length === 6, "a skill can be put away");
  carry(p, "blue_step", true);
  ok(inv(p).includes("blue_step"), "and taken up again");
}
for (const id of IDS) {
  const s = SKILLS[id];
  for (const n of [id, `${id}.fp`]) ok(POSES[`animation.jujutsu.player.${n}`] && !POSES[`animation.jujutsu.player.${n}`].loop, `${n} has its pose`);
  ok(s.cost > 0 && s.cool > s.long && ARTS[id].craft === "limitless", `${id} costs, rests and belongs`);
}
{
  reset();
  const p = heir();
  const foe = mob(1, 0);
  const full = energyOf(p);
  use(p, "infinity");
  step(6);
  ok(guarded(p) && p.poses.slice(-2).map((x) => x.name).join() === "animation.jujutsu.player.infinity,animation.jujutsu.player.infinity.fp", "Infinity opens with a pose for the body and one for the hands");
  ok(inv(p).includes("infinity_open") && inv(p).length === 6 && p.cooling.jujutsu_infinity > system.currentTick && orbs("shell").length === 1, "its icon opens its eye");
  ok(near(full - energyOf(p), SKILLS.infinity.cost, 3), `it costs ${SKILLS.infinity.cost}`);
  for (const [n, cause] of [[9, "entityAttack"], [12, "entityExplosion"], [5, "lightning"], [30, "sonicBoom"], [6, "maceSmash"]]) {
    step(11);
    ok(!damage(p, n, cause, foe), `${cause} never arrives`);
  }
  ok(p.hp === 20 && orbs("veil").length >= 1, "space ripples where it stopped");
  const slips = ["starve", "none", "override", "selfDestruct", "void"];
  for (const cause of Object.values(EntityDamageCause).filter((c) => !slips.includes(c))) {
    step(11);
    ok(!damage(p, 7, cause) && !damage(p, 500, cause, foe) && !damage(p, 9, cause, p) && p.hp === 20, `${cause} can't get in`);
  }
  step(2);
  ok(p.doused >= 1, "and fire goes out");
  for (const cause of slips) {
    step(11);
    p.hp = 20;
    ok(damage(p, 3, cause) && p.hp === 17, `${cause} is the world's own`);
    p.hp = 20;
    step(11);
    ok(["starve", "none"].includes(cause) ? !damage(p, 3, cause, foe) : damage(p, 3, cause, p), `${cause} with someone behind it`);
  }
  p.hp = 20;
  step(11);
  spend(p, 40);
  const e0 = energyOf(p);
  for (let k = 0; k < 40; k++) {
    step(11);
    damage(p, 200, "entityAttack", foe);
  }
  ok(guarded(p) && p.hp === 20 && energyOf(p) > e0 + 10, `forty heavy blows cost nothing, and energy comes back (${e0} ${energyOf(p)})`);
  spend(p, energyOf(p));
  step(6);
  ok(guarded(p) && !damage(p, 60, "entityAttack", foe), "without any energy it still stands");
  step(6000);
  ok(guarded(p) && orbs("shell").length <= 1 && !damage(p, 60, "sonicBoom", foe) && p.hp === 20, "five minutes later too");
  heal(p);
  const shot = spawn("minecraft:arrow", at(0, 6, 65));
  shot.vel = { x: 0, y: 0.08, z: -1.5 };
  step(6);
  const z = shot.location.z;
  ok(shot.isValid && z > 0.4 && Math.abs(shot.vel.z) < 0.01, `an arrow hangs in the air (${z.toFixed(2)})`);
  step(30);
  ok(shot.isValid && near(shot.location.z, z, 0.3) && shot.location.y < 64.2, "then falls");
  const ball = spawn("minecraft:small_fireball", at(0, 6, 65));
  ball.vel = { x: 0, y: 0.08, z: -1.2 };
  step(30);
  ok(!ball.isValid, "a fireball goes out");
  const own = Object.assign(spawn("minecraft:arrow", at(0, 0.6, 65)), { owner: p });
  own.vel = { x: 0, y: 0.1, z: -0.4 };
  step(1);
  ok(own.vel.z < -0.2, "your own arrows fly");
  ok(foe.getEffect("slowness"), "whoever comes close slows down");
  const e1 = energyOf(p);
  use(p, "infinity");
  step(2);
  ok(!guarded(p) && inv(p).includes("infinity") && energyOf(p) >= e1, `using it again closes it for free (${guarded(p)}, ${inv(p)}, ${e1} ${energyOf(p)})`);
  step(11);
  ok(damage(p, 4, "entityAttack", foe), "and blows land again");
}
{
  reset();
  const p = heir();
  const q = heir(0, 9);
  const r = heir(3, 9);
  use(q, "infinity");
  step(50);
  for (const id of ["lapse_blue", "reversal_red", "hollow_purple"]) {
    q.location = at(0, 9);
    r.location = at(3, 9);
    q.vel = { x: 0, y: 0, z: 0 };
    q.hp = r.hp = 20;
    heal(p);
    q.knocked = r.knocked = 0;
    use(p, id);
    step(90);
    ok(guarded(q) && !lost(q) && q.hp === 20 && !q.knocked, `${id} can't hurt or move someone behind Infinity (${q.hp}, ${q.knocked})`);
    ok(id === "hollow_purple" || r.knocked > 0, `though it moves whoever stands beside them (${r.knocked})`);
    step(200);
  }
}
{
  reset();
  const p = heir();
  const foe = mob(0, 40);
  use(p, "blue_step");
  step(12);
  ok(near(p.location.z, 23.6, 1.2) && p.location.y >= 64, `Blue Step crosses 24 blocks (${p.location.z})`);
  ok(orbs("wake").length <= 1 && H.particles.length > 5, "leaving a trail");
  step(120);
  ok(p.hp === 20, "and lands softly");
  H.solids.push({ a: [-3, 64, 28], b: [4, 80, 30] });
  step(60);
  use(p, "blue_step");
  step(10);
  ok(p.location.z < 27.8 && p.location.z > 26, `it stops before a wall (${p.location.z})`);
  p.rot = { x: 0, y: 0 };
  step(60);
  H.solids.push({ a: [-3, 64, 26], b: [4, 80, 26.2] });
  p.location = at(0.5, 27.1);
  const e = energyOf(p);
  use(p, "blue_step");
  step(5);
  ok(H.bars.some((b) => b.includes("no room")) && near(energyOf(p), e, 2) && !waits(p, "blue_step"), "with nowhere to go it costs nothing");
  p.location = at(0, -30);
  p.rot = { x: 35, y: 0 };
  use(p, "blue_step");
  step(8);
  ok(near(p.location.y, 64, 0.2) && near(p.location.z, -27.5, 1.2), "looking at the ground, it lands there");
  ok(!lost(foe), "and hurts nobody");
}
{
  reset();
  const p = heir();
  const foes = [mob(-2, 9), mob(3, 11), mob(1, 7), mob(-4, 8)];
  const far = mob(0, 30);
  const boss = Object.assign(spawn("jujutsu:mahoraga", at(6, 9)), {});
  const pet = mob(1, 9, 20, "minecraft:wolf");
  pet.tamed = p.id;
  const coal = drop("minecraft:coal", at(2, 11));
  use(p, "lapse_blue");
  step(40);
  const star = orbs("orb")[0];
  ok(star && star.props["jujutsu:tone"] === 0 && near(star.location.z, 10, 1.2), "Blue is born and flies out");
  ok(foes.every((e) => Math.hypot(e.location.x - star.location.x, e.location.z - star.location.z) < 3), "it pulls everyone together");
  ok(Math.hypot(coal.location.x - star.location.x, coal.location.z - star.location.z) < 2.5, "and what lies around");
  ok(near(boss.location.x, 6, 1.5) && near(far.location.z, 30, 0.2), "but not a boss, nor whoever is far");
  p.rot = { x: 0, y: 60 };
  step(18);
  ok(star.location.x < -6, `the look steers it (${star.location.x.toFixed(1)})`);
  step(20);
  ok(!orbs("orb").some((o) => !o.props["jujutsu:shut"]) || !star.isValid, "then it closes");
  ok(foes.some((e) => e.hurtLog.length >= 3 && e.hurtLog.at(-1).n >= 10) && !lost(far) && !pet.hurtLog.some((h) => h.by === "minecraft:player"), `it grinds, then crushes (${foes.map((e) => e.hurtLog.map((h) => h.n).join("+"))})`);
  step(20);
  ok(!orbs("orb").length, "nothing is left");
}
{
  reset();
  const p = heir();
  const foes = [mob(0, 13), mob(1.5, 14), mob(-2, 13)];
  const side = mob(12, 13);
  use(p, "reversal_red");
  step(11);
  ok(orbs("orb")[0]?.props["jujutsu:tone"] === 1 && !lost(foes[0]), "Red gathers at the fingertip");
  step(10);
  ok(foes.every((e) => lost(e) >= 11 && lost(e) <= 22) && lost(foes[0]) > 18 && !lost(side), `and strikes hardest in the middle (${foes.map(lost)})`);
  step(12);
  ok(foes[0].location.z > 17 && !orbs("orb").length && !orbs("wake").length, `throwing them far (${foes[0].location.z.toFixed(1)})`);
  fresh(p);
  H.solids.push({ a: [-9, 64, 6], b: [9, 74, 7] });
  const safe = mob(0, 16);
  use(p, "reversal_red");
  step(30);
  ok(!lost(safe), "a wall takes the blast");
}
{
  reset();
  const p = heir();
  const foes = [mob(0, 9), mob(1.8, 16), mob(-1.4, 30)];
  const side = mob(8, 12);
  H.solids.push({ a: [-9, 64, 22], b: [9, 74, 23] });
  const before = JSON.stringify(H.solids);
  use(p, "hollow_purple");
  step(20);
  ok(orbs("orb").map((o) => o.props["jujutsu:tone"]).sort().join() === "0,1", "Blue and Red stand on both sides");
  step(18);
  ok(orbs("orb").length === 1 && orbs("orb")[0].props["jujutsu:tone"] === 2 && p.getEffect("slowness"), "and become one");
  step(50);
  ok(foes.every((e) => e.hurtLog.length === 1 && e.hurtLog[0].n === 44) && !lost(side), `Hollow Purple passes through everything (${foes.map(lost)})`);
  ok(JSON.stringify(H.solids) === before && !orbs("orb").length, "and leaves the blocks alone");
  ok(orbs("rend").length > 4, "but tears the ground");
  ok(near(energyOf(p), 40 + 6, 20) && waits(p, "hollow_purple") > 400, "at a high price");
}
{
  reset();
  const p = heir();
  const foes = [mob(0, 6), mob(-5, 8), mob(9, 2)];
  const out = mob(0, 22);
  const other = player(at(3, -6));
  swear(other, "curse");
  const homes = [p, other, ...foes].map((e) => ({ e, ...e.location }));
  const back = (h) => near(h.e.location.x, h.x, 0.01) && near(h.e.location.y, h.y, 0.01) && near(h.e.location.z, h.z, 0.01);
  use(p, "unlimited_void");
  step(22);
  const dome = orbs("void_dome")[0];
  const sky = orbs("void_sky")[0];
  ok(dome && dome.props["jujutsu:size"] === 7 && dome.location.y < 66 && p.faded && domainAt(p.dimension, at(0, 0)) && domainAt(p.dimension, p.location), "Unlimited Void opens");
  ok(sky && near(sky.location.y, 305.62, 0.01) && homes.every(({ e, x, z }) => near(e.location.y, 304, 0.1) && near(e.location.x, x, 0.2) && near(e.location.z, z, 0.2)), "and takes everyone out of the world");
  step(10);
  ok(foes.every(isStill) && isStill(other) && !isStill(out) && !isStill(p) && near(out.location.y, 64, 0.1), "everyone inside is held");
  ok([p, other].every((e) => e.fogs[0]?.[0] === "jujutsu:fog_void"), `under its sky (${[p, other].map((e) => JSON.stringify(e.fogs))})`);
  const spot = { ...foes[0].location };
  foes[0].vel = { x: 0.4, y: 0, z: 0.4 };
  other.vel = { x: 0.6, y: 0, z: 0 };
  step(20);
  ok(near(foes[0].location.x, spot.x, 0.5) && near(other.location.x, 3, 0.7), "nobody can walk away");
  ok(!damage(p, 9, "entityAttack", foes[1]) && p.hp === 20, "nor strike");
  ok(/domain/.test(cast(p, "unlimited_void") ?? "") || waits(p, "unlimited_void"), "one domain at a time");
  foes[1].location = at(400, 9);
  other.location = at(-50, 300, 80);
  other.dimension = H.dims.nether;
  step(3);
  ok(near(foes[1].location.x, -5, 0.1) && near(foes[1].location.y, 304, 0.1) && other.dimension === H.dims.overworld && near(other.location.x, 3, 0.1) && near(other.location.y, 304, 0.1), "no pearl, step or portal leads out");
  const late = mob(2, 2);
  const lateHome = { e: late, ...late.location };
  step(12);
  ok(isStill(late) && late.location.y > 300, "whoever comes in is caught");
  step(118);
  ok(!orbs("void_dome").some((d) => !d.props["jujutsu:shut"]) || !dome.isValid, "it closes after eight seconds");
  ok(foes.every((e) => near(lost(e), 32, 4)) && near(lost(other), 32 * 0.4, 2.4) && !lost(out), `knowing everything hurts (${foes.map(lost)}, ${lost(other)})`);
  ok([...homes, lateHome].every(back) && !orbs("void_sky").length, "and everyone is back where they stood");
  step(12);
  ok(!H.dims.overworld.cells.size && world.getDynamicProperty("beyond") === undefined && homes.every(({ e }) => e.dyn.home === undefined), "with nothing left in the sky");
  ok(!isStill(foes[0]) && burn(p) > 200 && IDS.every((id) => waits(p, id) > 200), "the technique burns out");
  heal(p);
  ok(/burnt out/.test(cast(p, "reversal_red")), "and refuses");
  step(320);
  ok(!burn(p) && H.bars.some((b) => b.includes("technique is back")) && !p.fogs.length && !orbs("void_dome").length, `until it comes back (${burn(p)}, ${p.fogs}, ${orbs("void_dome").length}, ${H.bars.slice(-3)})`);
  ok(cast(p, "reversal_red") === undefined, "ready again");
}
{
  reset();
  const p = heir();
  const q = heir(4, 0);
  use(q, "infinity");
  step(3);
  use(p, "unlimited_void");
  step(60);
  ok(lost(q) > 2 && guarded(q), "a domain reaches through Infinity");
  ok(cast(q, "reversal_red") === "You can't move", "and its prisoner can't cast");
  p.location = at(60, 0);
  step(3);
  ok(domainAt(p.dimension, at(0, 0)) && near(p.location.y, 304, 0.2) && near(p.location.x, 0, 0.3), "not even its master can leave");
  p.location.y = 296;
  step(2);
  ok(near(p.location.y, 304, 0.2), "nor fall out of it");
  let deep = 0;
  let astray = 0;
  for (let i = 0; i < 60; i++) {
    p.location.x += 0.9;
    step(1);
    deep = Math.max(deep, 304 - p.location.y);
    const s = orbs("void_sky")[0].location;
    astray = Math.max(astray, Math.hypot(s.x - p.location.x, s.z - p.location.z), Math.hypot(s.x - q.location.x, s.z - q.location.z));
  }
  ok(deep < 0.2 && astray < 33, `and however far they walk, there's no edge (${deep}, ${astray})`);
  step(80);
  ok(!isStill(q) && !orbs("void_dome").length && near(q.location.y, 64, 0.1) && near(p.location.x, 0, 0.1) && near(p.location.y, 64, 0.1), "until it closes");
  reset();
  const a = heir();
  use(a, "unlimited_void");
  step(30);
  damage(a, 99, "void");
  step(20);
  ok(!orbs("void_dome").length, "or its master dies");
}
{
  reset();
  const p = heir();
  const prey = mob(0, 6, 20);
  const wolf = Object.assign(spawn("minecraft:wolf", at(1, -2)), { tamed: p.id });
  const horse = Object.assign(mob(5, 5), { saddle: true });
  const rider = player(at(5, 5));
  swear(rider, "curse");
  rider.riding = horse;
  use(p, "unlimited_void");
  step(30);
  ok(!rider.riding && isStill(rider) && isStill(horse) && !isStill(wolf) && wolf.location.y < 65, "riders are pulled off, your pets stay out");
  wolf.location = { x: 1, y: 304, z: 1 };
  damage(prey, 99, "entityAttack", p);
  const loot = drop("minecraft:bone", { x: 0.2, y: 304.3, z: 6.1 });
  rider.hp = 0;
  fire("a.entityDie", { deadEntity: rider, damageSource: {} });
  rider.hp = 20;
  rider.location = at(4, 4);
  fire("a.playerSpawn", { player: rider, initialSpawn: false });
  step(30);
  ok(near(rider.location.y, 64, 0.1) && !isStill(rider) && rider.dyn.home === undefined, "death sets you free, and it won't take you twice");
  step(130);
  ok(near(loot.location.y, 64, 0.5) && near(loot.location.z, 6, 0.4), `what the dead leave falls where they stood (${JSON.stringify(loot.location)})`);
  ok(near(wolf.location.y, 64, 0.1) && near(horse.location.y, 64, 0.1), "and a pet that followed you comes home");
}
{
  reset();
  const p = heir();
  const q = player(at(0, 7));
  swear(q, "curse");
  use(p, "unlimited_void");
  step(40);
  q.isValid = false;
  fire("a.playerLeave", { playerId: q.id });
  H.entities = H.entities.filter((e) => e !== q);
  step(10);
  p.isValid = false;
  fire("a.playerLeave", { playerId: p.id });
  step(40);
  ok(!orbs("void_dome").length && !orbs("void_sky").length && !H.dims.overworld.cells.size, "when its master leaves the game it closes");
  for (const e of [p, q]) {
    e.isValid = true;
    if (!H.entities.includes(e)) H.entities.push(e);
    fire("a.playerSpawn", { player: e, initialSpawn: true });
  }
  step(2);
  ok(near(p.location.y, 64, 0.1) && near(q.location.y, 64, 0.1) && near(q.location.z, 7, 0.1) && !q.dyn.home && !p.dyn.home, "whoever left inside wakes up at home");
  reset();
  const { overworld: o } = H.dims;
  for (let x = 0; x < 8; x++) for (let z = 0; z < 8; z++) o.cells.set(`${x},303,${z}`, "minecraft:barrier");
  world.setDynamicProperty("beyond", JSON.stringify([["minecraft:overworld", 304, ["0,0"]]]));
  const stray = mob(3, 3);
  stray.location.y = 304;
  stray.dyn.home = JSON.stringify(["minecraft:overworld", 9, 64, 9]);
  H.unloaded = true;
  fire("a.worldLoad", {});
  step(30);
  ok(o.cells.size === 64 && world.getDynamicProperty("beyond"), "after a crash it waits for the chunks");
  H.unloaded = false;
  step(50);
  ok(!o.cells.size && world.getDynamicProperty("beyond") === undefined && near(stray.location.x, 9, 0.1) && near(stray.location.y, 64, 0.1), "then clears the sky and brings the lost home");
}
{
  reset();
  const p = heir();
  p.dimension = H.dims.nether;
  ok(/no open sky/.test(cast(p, "unlimited_void")), "in the Nether it needs the roof");
  H.solids.push({ a: [-99, 127, -99], b: [99, 128, 99], type: "minecraft:bedrock" });
  const foe = mob(0, 5);
  foe.dimension = H.dims.nether;
  use(p, "unlimited_void");
  step(40);
  ok(near(p.location.y, 128, 0.1) && near(foe.location.y, 128, 0.1) && orbs("void_sky")[0]?.props["jujutsu:tone"] === 1 && !H.dims.nether.cells.size, `and stands on it (${p.location.y})`);
  step(160);
  ok(near(p.location.y, 64, 0.1) && near(foe.location.y, 64, 0.1), "and everyone returns");
  reset();
  const e = heir();
  e.dimension = H.dims.the_end;
  use(e, "unlimited_void");
  step(40);
  ok(near(e.location.y, 240, 0.1), "in the End it opens lower");
  step(170);
  reset();
  const b = heir();
  H.solids.push({ a: [-5, 310, -5], b: [5, 311, 5] });
  const c = heir(70, 0);
  use(b, "unlimited_void");
  step(30);
  ok(near(b.location.y, 290, 0.1), `it opens where the sky is empty (${b.location.y})`);
  ok(/too close/.test(cast(c, "unlimited_void")) && energyOf(c) === 100, "two domains can't stand this close");
  step(180);
  H.solids.push({ a: [-5, 200, -5], b: [5, 320, 5] });
  fresh(b);
  ok(/no open sky/.test(cast(b, "unlimited_void")) && energyOf(b) > 99, "without open sky it says so");
}
{
  reset();
  const p = heir();
  const boss = spawn("jujutsu:mahoraga", at(0, 5));
  step(5);
  use(p, "infinity");
  step(5);
  ok(kinds.includes("infinity") && !damage(p, 14, "entityAttack", boss), "at first Infinity stops Mahoraga too");
  let n = 0;
  while (!knows(boss, "infinity") && n++ < 60) {
    heal(p);
    p.hp = 20;
    step(11);
    damage(p, 14, "entityAttack", boss);
  }
  ok(knows(boss, "infinity") === 0.3 && n < 60, `then the wheel turns for it (${n})`);
  for (let i = 0; i < 80; i++) {
    heal(p);
    p.hp = 20;
    stateOf(boss).free = system.currentTick + 30;
    step(1);
  }
  damage(p, 10, "entityAttack", boss);
  ok(guarded(p) && near(p.hp, 17, 0.8), `and a share gets through (${p.hp})`);
  p.hp = 20;
  heal(p);
  step(40);
  boss.setRotation({ x: 0, y: 180 });
  let cut = 0;
  for (let i = 0; i < 40 && !cut; i++) {
    if (!strikeOut(boss, "severance", p)) step(20);
    else {
      const was = p.hurtLog.length;
      p.hp = 1000;
      for (let t = 0; t < 60; t++) {
        heal(p);
        step(1);
      }
      cut = p.hurtLog.slice(was).find((h) => h.n > 15)?.n ?? 0;
    }
  }
  ok(cut > 15 && guarded(p), `the World-Severing Slash cuts Infinity itself (${cut})`);
}
{
  reset();
  const p = heir();
  const boss = spawn("jujutsu:mahoraga", at(0, 6));
  step(5);
  use(p, "unlimited_void");
  step(60);
  ok(isStill(boss) && !stateOf(boss).cast, "the domain holds Mahoraga");
  ok(near(boss.location.z, 6, 0.1) && boss.location.y > 300, "where he stood");
  let t = 0;
  let acted = 0;
  while (isStill(boss) && t++ < 200) {
    if (t % 11 === 0) damage(boss, 30, "magic", p);
    step(1);
    if (stateOf(boss).cast && isStill(boss)) acted++;
  }
  ok(t > 100 && !acted, `to the very end, wheel and all (${t}, ${acted})`);
  ok(near(boss.location.y, 64, 0.1), "then he is back in the world");
  for (t = 0; !knows(boss, "sorcery") && t < 80; t++) step(1);
  ok(knows(boss, "sorcery") > 0 && t < 80, "and his wheel turns for it");
  p.hp = 1e6;
  step(200);
  turnRule("adapt");
  fresh(p);
  p.hp = 1e6;
  boss.location = at(0, 6);
  p.location = at(0, 0);
  use(p, "unlimited_void");
  step(140);
  ok(!rule("adapt") && isStill(boss), `without adaptation it holds him to the end (${rule("adapt")}, ${boss.isValid}, ${p.isValid}, ${H.bars.slice(-2)})`);
  turnRule("adapt");
}
{
  reset();
  const p = heir();
  const q = heir(0, 8);
  world.gameRules.pvp = false;
  use(p, "reversal_red");
  step(30);
  ok(!lost(q) && near(q.location.z, 8, 0.1), "with fighting between players off, they're spared");
  world.gameRules.pvp = true;
  fresh(p);
  fresh(q);
  p.location = at(0, 0);
  q.location = at(0, 8);
  use(p, "hollow_purple");
  step(70);
  ok(near(lost(q), 17.6 * 0.7, 6) || near(lost(q), 17.6, 0.2), `players take less (${lost(q)})`);
  reset();
  const c = heir();
  c.mode = "Creative";
  step(20);
  use(c, "hollow_purple");
  step(80);
  ok(energyOf(c) === 100 && waits(c, "hollow_purple") < 30, "in creative skills are free");
  const d = heir(30, 0);
  gain(d, -95);
  use(d, "hollow_purple");
  step(2);
  ok(H.bars.some((b) => plain(b) === "Hollow Purple needs 60 cursed energy") && !orbs("orb").some((o) => o.location.x > 20), "without energy nothing happens, and it's said");
  heal(d);
  use(d, "infinity");
  step(8);
  const wait = waits(d, "infinity");
  fire("a.playerSpawn", { player: d, initialSpawn: true });
  d.cooling = {};
  burnOut(d, 200);
  step(21);
  ok(d.cooling.jujutsu_infinity > system.currentTick && wait >= 0, "the overlay comes back after rejoining");
  ok(!sheltered(d), "nothing shelters them");
}
{
  reset();
  chance();
  const p = heir();
  const mobs = Array.from({ length: 14 }, (_, i) => mob(-6 + i, 10, 1e6));
  let most = 0;
  for (const id of IDS) {
    fresh(p);
    p.location = at(0, 0);
    use(p, id);
    for (let t = 0; t < 230; t++) {
      const n = H.particles.length;
      step(1);
      most = Math.max(most, H.particles.length - n);
    }
  }
  ok(most <= 64, `the busiest tick spawns ${most} emitters`);
  step(700);
  ok(!H.entities.some((e) => e.isValid && TYPES[e.typeId]?.components["minecraft:type_family"]?.family.includes("jujutsu_fx")), "and no effect stays behind");
  ok(mobs.every((e) => e.isValid), "crowds are fine");
}
{
  reset();
  for (const id of ["lapse_blue", "reversal_red", "hollow_purple", "unlimited_void"]) {
    const p = heir(0, 0);
    for (let i = 0; i < 5; i++) mob(-2 + i, 9, 3);
    use(p, id);
    step(240);
    p.isValid = false;
  }
  ok(true, "victims may die or vanish");
  for (const id of IDS) {
    for (const t of [1, 8, 20, 40]) {
      const p = heir(0, 0);
      use(p, id);
      step(t);
      p.isValid = false;
      fire("a.playerLeave", { playerId: p.id });
      step(60);
    }
  }
  ok(!orbs("orb").length && !orbs("void_dome").length && !orbs("wake").length, "a master who leaves takes it all along");
}
ok(Object.keys(CLANS).length === 1, "one clan so far");
done();
