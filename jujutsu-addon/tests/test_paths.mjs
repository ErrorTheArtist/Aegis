import fs from "node:fs";
import path from "node:path";
import { InputPermissionCategory, world } from "@minecraft/server";
import { answers, forms } from "@minecraft/server-ui";
import { H, POSES, boot, commands, damage, done, fire, ok, player, reset, spawn, step, system } from "./harness.mjs";

await boot({ paths: true });
const D = await import("./path_data.mjs");
const { GIFTS, chosen, night, pathOf, swear } = await import("./traits.mjs");
const { BEAT, LONG, awaken } = await import("./awaken.mjs");
const { watching } = await import("./film.mjs");
const { rule, turnRule } = await import("./rules.mjs");
const { PAGES } = await import("./record.mjs");
const { bytes } = await import("./leaf.mjs");
const { cast } = await import("./mahoraga.mjs");
const R = await import("./record_data.mjs");

const at = (x, z, y = 64) => ({ x, y, z });
const plain = (s) => s.replace(/\u00a7./g, "");
const settle = async (n = 6) => {
  for (let i = 0; i < n; i++) await new Promise((go) => setImmediate(go));
};
const run = async (ticks) => {
  for (let i = 0; i < ticks; i++) {
    step(1);
    await settle(3);
  }
};
const clear = () => {
  forms.length = 0;
  answers.length = 0;
};
const layout = (f) => Object.keys(D.LAYOUT).find((k) => f.heading.startsWith(`${D.MAGIC}${D.LAYOUT[k]}\u00a7r`));
const shown = () => forms.map(({ form }) => layout(form));
const free = (p) => !p.lens && !p.locked.size && !p.hidden && !p.fogs.length && !p.dyn.film && !watching(p);
const art = (name) => fs.existsSync(path.join(process.env.JJ_ROOT, "resource_pack", `${name}.png`));
const sworn = (where, side) => {
  const p = player(where);
  if (side) swear(p, side);
  return p;
};
const hit = (e, n, by, cause = "entityAttack", shot = undefined) => {
  step(11);
  damage(e, n, cause, by, shot);
  return e.hurtLog.at(-1)?.n;
};
const luck = Math.random;
const chance = (v) => (Math.random = v === undefined ? luck : () => v);

for (const side of ["sorcerer", "curse"]) {
  reset();
  clear();
  H.floor = 64;
  const p = player(at(0, 0));
  p.rot = { x: 0, y: 25 };
  await run(20);
  ok(!forms.length, `${side}: the world loads first`);
  let pick;
  answers.push(new Promise((go) => (pick = go)));
  await run(30);
  ok(shown().join() === "fork", `${side}: whoever arrives for the first time is asked (${shown()})`);
  const f = forms[0].form;
  ok(f.buttons.length === 2 && f.buttons[0].text.startsWith(D.ZONE.sorcerer) && f.buttons[1].text.startsWith(D.ZONE.curse), "the two sides are in their places");
  ok(f.buttons.every((b) => bytes(b.text.split("\n")[0]) === D.NAMED + bytes(D.ZONE.curse) && art(b.icon)), "with names, notes and emblems");
  ok(plain(f.heading) === "Choose your path" && /only once/.test(f.words), "and say that the choice is made once");
  ok(p.heard.includes("jujutsu.fx.cleave"), "the slash is heard as it lands");
  ok(!damage(p, 9, "entityAttack", spawn("minecraft:zombie", at(1, 0))) && !damage(p, 9, "fire") && p.hp === 20, "nothing can hurt you while you choose");
  answers.push(/^Become/);
  pick(side === "curse" ? /^Cursed/ : /^Jujutsu/);
  await settle();
  ok(shown().join() === `fork,${side}` && chosen(p) === side, `${side}: a second screen confirms it`);
  const v = forms[1].form;
  ok(v.buttons.length === 2 && v.buttons[0].text === `${D.ZONE.vow}Become a ${D.NAMES[side]}` && v.buttons[1].text.startsWith(D.ZONE.back), "with a way back");
  const lines = v.items.slice(2);
  ok(lines.length === 3 && lines.every((l, i) => l.kind === "label" && l.text.startsWith(D.TRAIT[D.TRAITS[side][i]])), `${side}: its three gifts are listed`);
  ok([...f.items, ...v.items].every((x) => !/server|undefined|NaN/i.test(x.text)) && v.words.length > 40, "everything reads well");
  H.sounds.length = 0;
  H.particles.length = 0;
  step(2);
  ok(p.poses.at(-1)?.name === `animation.jujutsu.player.vow_${side}` && p.poses.length === 1, `${side}: the whole body plays the awakening`);
  ok(watching(p) && p.lens && p.locked.size === 5 && p.locked.has(InputPermissionCategory.Camera) && p.hidden && p.fogs[0][0] === `jujutsu:fog_${side}`, "the camera steps in front, and the world waits");
  ok(p.faded && !damage(p, 9, "entityAttack", spawn("minecraft:zombie", at(1, 0))), "nobody can interrupt it");
  step(BEAT + 3);
  ok(H.particles.some((x) => x.id === `jujutsu:oath_${side}`) && H.particles.length > 25, "its name is painted behind the player");
  ok(H.bars.some((m) => plain(m).includes(D.NAMES[side])) && p.shaken, "and written below");
  step(LONG);
  ok(free(p), `${side}: then everything is given back`);
  const told = p.told.filter((m) => m.includes("You are a"));
  ok(told.length === 1 && D.TRAITS[side].every((k) => told[0].includes(GIFTS[k][0])) && plain(told[0]).includes(`You are a ${D.NAMES[side]}`), `${side}: a line says what it brings (${told})`);
  ok(world.getDay() + 1 === p.dyn.path_day && damage(p, 5, "fall"), "the day is kept, and the world is dangerous again");
  clear();
  fire("a.playerLeave", { playerId: p.id });
  fire("a.playerSpawn", { player: p, initialSpawn: true });
  await run(200);
  ok(!forms.length && chosen(p) === side, `${side}: and it is never asked again`);
}

{
  reset();
  clear();
  const p = player(at(0, 0));
  answers.push(/^Cursed/, /^Both/, /^Jujutsu/, undefined, /^Cursed/, /^Become/);
  await run(60);
  ok(shown().join() === "fork,curse,fork,sorcerer,fork,curse" && chosen(p) === "curse", `both sides can be read first (${shown()})`);
}

{
  reset();
  clear();
  const p = player(at(0, 0));
  p.told.length = 0;
  await run(60);
  ok(shown().join() === "fork" && !chosen(p) && p.told.filter((m) => m.includes("/jujutsu:path")).length === 1, "closing it chooses nothing, and says how to come back");
  ok(damage(p, 1, "fire"), "and the shelter ends with it");
  await run(400);
  ok(forms.length === 4 && p.told.filter((m) => m.includes("/jujutsu:path")).length === 1, `it comes back by itself, with no more messages (${forms.length})`);
  await run(1100);
  ok(forms.length === 4, "then it waits longer");
  answers.push(/^Jujutsu/, /^Become/);
  ok(commands["jujutsu:path"].f({ sourceEntity: p }).status === 0, "the command opens it at any time");
  await run(4);
  ok(chosen(p) === "sorcerer", "and the choice is made");
  const no = commands["jujutsu:path"].f({ sourceEntity: p });
  ok(no.status === 1 && /Jujutsu Sorcerer/.test(no.message) && commands["jujutsu:path"].f({}).status === 1, "once");
}

{
  reset();
  clear();
  const p = player(at(0, 0));
  answers.push(...Array(30).fill("busy"), /^Jujutsu/, /^Become/);
  await run(200);
  ok(forms.length === 32 && chosen(p) === "sorcerer", `a loading screen or an open chat only delays it (${forms.length})`);
}

{
  reset();
  clear();
  const p = player(at(0, 0));
  answers.push(new Promise(() => {}));
  await run(60);
  ok(forms.length === 1 && !damage(p, 1, "fire"), "an open choice shelters");
  await run(1200);
  ok(forms.length === 1, "and is only asked once at a time");
  step(1300);
  ok(damage(p, 1, "fire"), "but not forever");
  const q = player(at(5, 0));
  q.hp = 0;
  await run(100);
  ok(forms.length === 1, "the dead are not asked");
  q.hp = 20;
  answers.push(/^Cursed/, /^Become/);
  await run(20);
  ok(chosen(q) === "curse" && !chosen(p), "everyone chooses for themselves");
  fire("a.playerLeave", { playerId: p.id });
  p.isValid = false;
}

{
  reset();
  clear();
  H.solids = [
    { a: [-3, 60, -3], b: [3, 64, 3] }, { a: [-2, 64, -2], b: [2, 70, -1] }, { a: [-2, 64, 1], b: [2, 70, 2] }, { a: [-2, 64, -2], b: [-1, 70, 2] }, { a: [1, 64, -2], b: [2, 70, 2] },
  ];
  const p = sworn({ x: 0, y: 64, z: 0 }, "curse");
  awaken(p, "curse");
  step(3);
  ok(!p.lens && !p.locked.size && !p.hidden && p.poses.length === 1, "in a narrow shaft the view stays with the player");
  step(BEAT + 2);
  ok(H.particles.some((x) => x.id === "jujutsu:oath_curse"), "and the rest still happens");
  step(LONG);
  ok(free(p), "and ends");
}

{
  reset();
  H.solids = [{ a: [-9, 64, 2], b: [9, 80, 3] }, { a: [-9, 64, -9], b: [-1, 80, 9] }];
  const p = sworn(at(0.5, 0.5), "sorcerer");
  awaken(p, "sorcerer");
  const inside = [];
  step(LONG, () => {
    for (const [c] of p.lenses ?? []) if (H.solids.some((s) => c.x > s.a[0] && c.x < s.b[0] && c.y > s.a[1] && c.y < s.b[1] && c.z > s.a[2] && c.z < s.b[2]) || c.y < 64.1) inside.push(c);
  });
  ok(p.lenses.length === 4 && !inside.length, `the camera never sits inside a wall or the ground (${JSON.stringify(inside[0])})`);
  step(10);
  ok(free(p), "and lets go");
}

{
  reset();
  const p = sworn(at(0, 0), "sorcerer");
  awaken(p, "sorcerer");
  step(20);
  ok(!free(p) && p.dyn.film, "halfway through");
  p.isValid = false;
  fire("a.playerLeave", { playerId: p.id });
  step(5);
  p.isValid = true;
  p.fogs.length = 0;
  H.entities.push(p);
  fire("a.playerSpawn", { player: p, initialSpawn: true });
  ok(free(p), "leaving the game in the middle never leaves the controls locked");
  const wet = sworn(at(20, 0), "sorcerer");
  wet.wet = true;
  awaken(wet, "sorcerer");
  step(3);
  ok(!wet.lens && !wet.locked.size, "nor does it stop a swimmer");
}

{
  reset();
  clear();
  const s = sworn(at(0, 0), "sorcerer");
  const c = sworn(at(2, 0), "curse");
  const z = spawn("minecraft:zombie", at(0, 2));
  const cow = spawn("minecraft:cow", at(2, 2));
  for (const e of [s, c, z, cow]) Object.assign(e, { hp: 1e6, max: 1e6 });
  chance(0.9);
  ok(hit(s, 10, z) === 8 && hit(s, 10, z, "projectile", {}) === 10 && hit(s, 10, undefined, "fall") === 10, "Reinforced Body: blows hurt less, and only blows");
  ok(hit(c, 10, z) === 10, "a curse has no such body");
  ok(hit(z, 10, s) === 12.5 && hit(cow, 10, s) === 10 && hit(z, 10, s, "projectile", {}) === 10, "Exorcist: blows on the undead");
  ok(hit(z, 10, c) === 10, "a curse is no exorcist");
  chance(0.01);
  H.bars.length = 0;
  H.particles.length = 0;
  ok(hit(cow, 10, s) === 25, "Black Flash");
  step(2);
  ok(H.bars.some((m) => m.includes("Black Flash")) && H.particles.some((x) => x.id === "jujutsu:gloom"), "black lightning, and its name");
  ok(hit(cow, 10, c) === 10 && hit(cow, 10, z) === 10, "only sorcerers land it");
  chance(0.9);
  ok(hit(c, 10, s) === 10 && hit(s, 10, c) === 8, "a sorcerer and a curse, by day");
  H.time = 14000;
  ok(hit(cow, 10, c) === 12.5 && hit(s, 10, c) === 10 && night(H.dims.overworld), "Night Born: harder blows at night");
  step(40);
  ok(c.effects.night_vision && c.effects.speed?.amplifier === 0 && c.effects.speed.showParticles === false && !s.effects.speed, "and eyes and legs for it");
  c.dimension = H.dims.nether;
  ok(hit(cow, 10, c) === 10 && !night(c.dimension), "the Nether has no night");
  c.dimension = H.dims.overworld;
  H.time = 6000;
  c.effects = {};
  step(60);
  ok(!c.effects.speed, "nor has the day");
  chance();
}

{
  reset();
  const s = sworn(at(0, 0), "sorcerer");
  const c = sworn(at(2, 0), "curse");
  for (const p of [s, c]) damage(p, 10, "fire");
  step(95);
  ok(c.hp === 10, "Regrowth waits for calm");
  step(20);
  ok(c.hp === 12 && s.hp === 10, `then closes a wound, a curse's only (${c.hp})`);
  step(240);
  ok(c.hp === 18, `a heart every four seconds (${c.hp})`);
  damage(c, 2, "fire");
  step(90);
  ok(c.hp === 16, "and stops when hurt");
  step(400);
  ok(c.hp === 20, "it never goes past full health");
}

{
  reset();
  const b = spawn("jujutsu:mahoraga", at(0, 0));
  const s = Object.assign(sworn(at(0, 9), "sorcerer"), { hp: 1e6, max: 1e6 });
  const c = Object.assign(sworn(at(0.6, 9), "curse"), { hp: 1e6, max: 1e6 });
  b.setRotation({ x: 0, y: 0 });
  cast(b, "extermination", s);
  step(60);
  const total = (p) => p.hurtLog.reduce((a, h) => a + h.n, 0);
  ok(Math.abs(total(s) - 26 * 0.8) < 1e-6 && total(c) === 52, `the Sword of Extermination burns a curse twice as deeply (${total(s)}, ${total(c)})`);
}

{
  reset();
  clear();
  const p = Object.assign(sworn(at(0, 0), "sorcerer"), { name: "errorlegend", playerPermissionLevel: 2 });
  const q = Object.assign(sworn(at(4, 0), "curse"), { name: "Kasumi" });
  const last = () => forms.at(-1).form;
  const facts = () => last().items.filter((x) => x.kind === "label").map((x) => plain(x.text));
  await PAGES.record(p);
  const card = last().buttons.find((b) => /^Your path/.test(plain(b.text).slice(0)));
  ok(card && /Jujutsu Sorcerer/.test(card.text) && art(card.icon), "My Record opens on the path");
  answers.push(/^Your path/);
  await (await PAGES.record(p))();
  ok(last().heading.includes(R.HEAD.path) && last().heading.includes(R.PICTURE["still.sorcerer"]) && D.TRAITS.sorcerer.every((k) => last().words.includes(GIFTS[k][1])), "which has a page of its own");
  await PAGES.sorcerers(p);
  ok(facts().some((x) => /1 sorcerer, 1 curse/.test(x)) && last().buttons.some((b) => /Curse, /.test(b.text) && b.icon.endsWith("mark_curse")), "everyone's side shows in the list");
  await PAGES.person(p, q.id);
  ok(facts().some((x) => /Cursed Spirit/.test(x)), "and on their page");
  answers.push(/^Let them/);
  const next = await PAGES.person(p, q.id);
  answers.push(undefined);
  await next();
  ok(!chosen(q), "an operator can let someone choose again");
  answers.push(/^Jujutsu/, /^Become/);
  clear();
  answers.push(/^Jujutsu/, /^Become/);
  await run(40);
  ok(chosen(q) === "sorcerer" && forms.every((f) => f.player === q), "and they are asked");
  await PAGES.person(q, p.id);
  ok(!last().buttons.some((b) => /Let them/.test(b.text)), "nobody else can");
  step(LONG);
  answers.push(/^Choose again/);
  await (await PAGES.path(p))();
  ok(!chosen(p), "an operator can start over");
  await PAGES.path(p);
  ok(last().heading.includes(R.HEAD.record) && last().buttons.some((b) => /Choose your path/.test(plain(b.text))), "until then My Record offers the choice");
  clear();
  while (rule("path")) turnRule("path");
  await run(300);
  ok(!forms.length && !pathOf(q) && chosen(q) === "sorcerer", "with the rule off, nobody is asked and the paths rest");
  ok(commands["jujutsu:path"].f({ sourceEntity: p }).status === 1, "and the command says so");
  await PAGES.record(q);
  ok(!last().buttons.some((b) => /path/i.test(b.text)), "and the Record keeps quiet about them");
  while (!rule("path")) turnRule("path");
  ok(pathOf(q) === "sorcerer" && system.currentTick > 0, "and they are still there when it returns");
}

for (const side of ["sorcerer", "curse"]) {
  const a = POSES[`animation.jujutsu.player.vow_${side}`];
  ok(!a.loop && Math.round(a.animation_length * 20) === LONG && ["waist", "body", "head", "rightArm", "leftArm", "rightLeg", "leftLeg"].every((b) => a.bones[b]), `${side}: the pose moves the whole body and ends`);
}

done();
