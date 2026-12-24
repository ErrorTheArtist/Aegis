import { H, boot, check, dmgFrom, done, eat, hold, items, join, kill, lastBar, look, mkPlayer, msgs, respawn, setBlock, slotOf, spawn, tick, hp } from "./harness.mjs";
import { ItemStack, ItemLockMode } from "@minecraft/server";

await boot();
const F = await import("./fruits.mjs");
const C = await import("./core.mjs");
C.setSetting("cutscenes", false);

const near = (a, b, eps = 1e-6) => typeof a === "number" && Math.abs(a - b) < eps;
const still = (typeId, loc) => {
  const e = spawn(typeId, loc);
  e._physics = false;
  return e;
};
const home = (e, loc) => {
  e._loc = { ...loc };
  e._vel = { x: 0, y: 0, z: 0 };
  e._ground = true;
  e._peak = loc.y;
};
const clear = (...es) => es.forEach((e) => e._valid && e.remove());
const fxSince = (id, from) => H.particles.slice(from).filter((x) => x.id === id);
const heard = (id, from) => H.sounds.slice(from).filter((s) => s.id === id).length;
const plays = (e, name) => H.played.filter(([id, n]) => id === e.id && n === `animation.truepiece.player.${name}`).length;
const shook = (e, from) => H.cmds.slice(from).some(([id, c]) => id === e.id && /^camerashake add @s/.test(c));
const live = (typeId) => H.entities.filter((e) => e._valid && e.typeId === typeId);
const ctl = (e, name) => H.played.filter(([id, n]) => id === e.id && n === `animation.truepiece.player.${name}`).at(-1)?.[3];
const clearsOn = (e, c) => H.played.filter(([id, n, , k]) => id === e.id && n === "animation.truepiece.player.clear" && k === c).length;
const stretched = (e, skill) => H.played.filter(([id, n]) => id === e.id && n.startsWith(`animation.truepiece.player.${skill}.r`)).map(([, n]) => n.split(".").pop());
const fxCount = () => H.entities.filter((e) => e._valid && e.typeId.startsWith("truepiece:") && e.typeId !== "truepiece:drop").length;
const hitsOn = (e, p) => e._dmg.filter((d) => d.by === p.id);
const ORIGIN = { x: 600.5, y: 64, z: 0.5 };
const at = (dx, dz) => ({ x: ORIGIN.x + dx, y: 64, z: ORIGIN.z + dz });
const BX = Math.floor(ORIGIN.x);
let golem;
const target = (dx, dz) => {
  if (golem?._valid) golem.remove();
  golem = still("minecraft:iron_golem", at(dx, dz));
  return golem;
};

const { REACH } = await import("./nika_reach.mjs");
check("every reach the script can pick has an animation", Object.entries(REACH).every(([k, r]) =>
  (r.steps ?? []).every((s) => H.animNames.has(`animation.truepiece.player.${k}.r${s}`))));
check("the steps are a block apart so the fist lands on its target", Object.values(REACH).every((r) =>
  (r.steps ?? []).every((s, i, a) => i === 0 || s - a[i - 1] === 1)));
check("the skills have first-person stretches", ["pistol", "gatling", "rocket", "bazooka", "elephant", "kong", "culverin", "leo",
  "bajrang", "thunder", "toon"].every((k) => H.animNames.has(`animation.truepiece.player.${k}.fp`)));
check("and a first-person stretch for every reach, so the fist lands on its target in first person too", Object.entries(REACH).every(([k, r]) =>
  (r.steps ?? []).every((s) => H.animNames.has(`animation.truepiece.player.${k}.fp${s}`))));
check("no effect arms are left in the packs", !H.animNames.has("animation.truepiece.gomu.stretch"));

const p = mkPlayer("Luffy", { ...ORIGIN });
look(p, { x: 0, y: 0, z: 1 });
await join(p);
await tick(12);
hold(p, "truepiece:fruit_nika", 4);
let f0 = H.particles.length;
check("the Nika fruit can be eaten", (await eat(p, "truepiece:fruit_nika")) === "eaten");
check("its power is granted", F.fruitOf(p) === "nika" && F.levelOf(p) === 1 && F.formOf(p) === "");
check("the fruit is named", /Hito Hito no Mi, Model: Nika/.test(msgs(p)) && /Mythical Zoan/.test(msgs(p)), msgs(p));
check("the eater puffs into a cloud", fxSince("truepiece:cloud", f0).length === 1);
check("level 1 skills are on the hotbar", slotOf(p, "nika_pistol") >= 0 && slotOf(p, "nika_gatling") >= 0, items(p));
check("locked skills stay hidden",
  ["nika_rocket", "nika_bazooka", "nika_gear2", "nika_elephant", "nika_gear4", "nika_gear5"].every((id) => slotOf(p, id) < 0), items(p));
check("locked skills say when they unlock", F.cast(p, "nika_gear5") === false && /Unlocks at mastery 75/.test(lastBar(p)), lastBar(p));
check("skill items are locked to the inventory", p._inv.getItem(slotOf(p, "nika_pistol")).lockMode === ItemLockMode.inventory);

target(0, 9);
let s0 = H.sounds.length;
let e0 = fxCount();
check("Gomu Gomu no Pistol casts", F.cast(p, "nika_pistol"));
check("it plays the pistol pose", plays(p, "pistol") === 1 && ctl(p, "pistol") === "truepiece_form" && heard("random.bow", s0) === 1);
check("your own arm stretches to the golem", stretched(p, "pistol").join() === "r8" && ctl(p, "pistol.r8") === "truepiece_reach",
  stretched(p, "pistol"));
check("and in first person too, to the same spot", ctl(p, "pistol.fp8") === "truepiece_fp" && plays(p, "pistol.fp") === 0);
check("no separate arm is spawned", fxCount() === e0);
check("Pistol has a 4s cooldown", p._cds.truepiece_nika_pistol?.ticks === 80, p._cds.truepiece_nika_pistol);
await tick(5);
check("the fist is still on its way", hitsOn(golem, p).length === 0);
await tick(4);
check("the punch lands 9 blocks away", hitsOn(golem, p).length === 1 && near(hitsOn(golem, p)[0].amount, 7 * F.power(p), 1e-3) && golem._kb.length === 1,
  hitsOn(golem, p));
await tick(20);

setBlock(BX, 65, 5, "minecraft:stone");
await tick(80);
target(0, 9);
check("Pistol again", F.cast(p, "nika_pistol"));
await tick(12);
check("a wall stops the arm", stretched(p, "pistol").at(-1) === "r4" && hitsOn(golem, p).length === 0, stretched(p, "pistol"));
await tick(20);
H.blocks.clear();

target(0, 4);
f0 = H.particles.length;
check("Gomu Gomu no Gatling casts", F.cast(p, "nika_gatling"));
await tick(2);
check("both your arms pump out a storm of fists", plays(p, "gatling") === 1 && stretched(p, "gatling").join() === "r3" && ctl(p, "gatling.fp3") === "truepiece_fp",
  stretched(p, "gatling"));
await tick(62);
const ticks = hitsOn(golem, p).map((d) => d.tick);
check("it hits again and again", ticks.length >= 5, ticks);
check("never faster than the hurt window", ticks.every((t, i) => i === 0 || t - ticks[i - 1] >= 10), ticks);
check("each blow sends a pow", fxSince("truepiece:pow", f0).length >= 5);

F.setLevel(p, 10);
await tick(2);
look(p, { x: 0, y: 1, z: 0.2 });
check("Rocket needs something to grab", F.cast(p, "nika_rocket") === false && /Nothing to grab/.test(lastBar(p)) && F.cooldownLeft(p, "nika_rocket") === 0,
  lastBar(p));
look(p, { x: 0, y: 0, z: 1 });
for (let y = 64; y < 68; y++) setBlock(BX, y, 16, "minecraft:stone");
target(0, 7);
check("Gomu Gomu no Rocket grabs the wall", F.cast(p, "nika_rocket"));
check("both arms reach 15 blocks for it", stretched(p, "rocket").join() === "r15", stretched(p, "rocket"));
await tick(10);
check("and fling you at it", p._kb.length > 0 && p._kb.at(-1).z > 0.6 && Math.abs(p._kb.at(-1).x) < 1e-6, p._kb.at(-1));
await tick(12);
check("you ram foes on the way", hitsOn(golem, p).length === 1, hitsOn(golem, p));
await tick(30);
H.blocks.clear();
home(p, { ...ORIGIN });

F.setLevel(p, 20);
await tick(2);
target(0, 4);
check("Gomu Gomu no Bazooka casts", F.cast(p, "nika_bazooka"));
check("both palms shoot out to the golem", stretched(p, "bazooka").join() === "r3", stretched(p, "bazooka"));
await tick(7);
check("they land together", golem._kb.length === 0);
await tick(3);
check("and blast the golem away", golem._kb.length === 1 && golem._kb[0].z > 3 && near(hitsOn(golem, p)[0]?.amount, 12 * F.power(p), 1e-3), golem._kb);
await tick(20);

F.setLevel(p, 30);
await tick(2);
const pow0 = F.power(p);
f0 = H.particles.length;
s0 = H.sounds.length;
check("Gear Second casts", F.cast(p, "nika_gear2"));
check("your blood pumps", near(F.power(p), pow0 * 1.25) && p.getEffect("speed")?.amplifier === 1 && heard("mob.warden.heartbeat", s0) === 1);
await tick(20);
check("steam pours off you", fxSince("truepiece:steam", f0).length >= 2 && plays(p, "gear2") === 1);
await tick(80);
check("other skills recharge faster", F.cast(p, "nika_pistol") && p._cds.truepiece_nika_pistol?.ticks === 64, p._cds.truepiece_nika_pistol);
check("Gear Second itself doesn't", p._cds.truepiece_nika_gear2?.ticks === 1800, p._cds.truepiece_nika_gear2);
await tick(720);
check("Gear Second wears off after 40s", near(F.power(p), pow0) && !p.getEffect("speed") && /Gear Second wears off/.test(p._bars.join("|")));

F.setLevel(p, 40);
await tick(2);
target(0, 4.5);
let c0 = H.cmds.length;
check("Elephant Gun casts", F.cast(p, "nika_elephant"));
check("your own arm blows up", plays(p, "elephant") === 1 && ctl(p, "elephant.fp") === "truepiece_fp" && ctl(p, "clear") === "truepiece_reach");
await tick(11);
check("it is still rising", hitsOn(golem, p).length === 0);
await tick(3);
check("and comes crashing down", hitsOn(golem, p).length === 1 && near(hitsOn(golem, p)[0].amount, 16 * F.power(p), 1e-3) && shook(p, c0), hitsOn(golem, p));
await tick(20);

const q = mkPlayer("Usopp", at(3, 0));
await join(q);
await tick(12);
const hp0 = hp(p);
p.applyDamage(6, { cause: "lightning" });
p.applyDamage(6, { cause: "fall" });
check("a rubber body shrugs off lightning and falls", hp(p) === hp0, hp(p));
q.applyDamage(4, { cause: "lightning" });
check("other players still get hurt", hp(q) < 20);
home(q, at(-200, -200));

F.setLevel(p, 60);
F.setCooldown(p, "nika_gear2", 0);
await tick(2);
const base = { pistol: slotOf(p, "nika_pistol"), gatling: slotOf(p, "nika_gatling"), rocket: slotOf(p, "nika_rocket") };
const helmet = new ItemStack("minecraft:iron_helmet", 1);
const boots = new ItemStack("minecraft:iron_boots", 1);
p._equip.Head = helmet;
p._equip.Feet = boots;
check("Gear Second before Gear Fourth", F.cast(p, "nika_gear2") && near(F.power(p), (1 + 59 * 0.01) * 1.25));
s0 = H.sounds.length;
check("Gear Fourth starts", F.cast(p, "nika_gear4") && F.formOf(p) === "bound");
check("Boundman's head and body are worn", p._equip.Head?.typeId === "truepiece:nika_bound_head" && p._equip.Chest?.typeId === "truepiece:nika_bound_body");
check("the legs and feet are bare", !p._equip.Legs && !p._equip.Feet && p._inv._s.includes(helmet) && p._inv._s.includes(boots));
check("the pieces are locked", p._equip.Head.lockMode === ItemLockMode.slot);
check("it ends Gear Second", !p.getEffect("speed") && near(F.power(p), (1 + 59 * 0.01) * 1.5), F.power(p));
check("you blow up with haki", plays(p, "gear4") === 1 && heard("mob.warden.heartbeat", s0) === 1);
check("you bounce and toughen", p.getEffect("jump_boost")?.amplifier === 2 && p.getEffect("resistance")?.amplifier === 1);
check("three skills take the first three slots",
  slotOf(p, "bound_kong") === base.pistol && slotOf(p, "bound_culverin") === base.gatling && slotOf(p, "bound_leo") === base.rocket, items(p));
check("base skills are put away", ["nika_pistol", "nika_gear2", "nika_elephant"].every((id) => slotOf(p, id) < 0) && F.cast(p, "nika_pistol") === false);
await tick(40);
check("you settle into a bouncing stance", plays(p, "bound_stance") === 1, H.played.filter(([id]) => id === p.id).map(([, n]) => n));

target(0, 10);
const clears = clearsOn(p, "truepiece_stance");
check("Kong Gun casts", F.cast(p, "bound_kong"));
check("it pauses the stance", clearsOn(p, "truepiece_stance") === clears + 1 && plays(p, "kong") === 1);
check("Boundman's own haki arm stretches", stretched(p, "kong").join() === "r9" && ctl(p, "kong.fp9") === "truepiece_fp", stretched(p, "kong"));
await tick(12);
check("a haki fist blasts out 10 blocks", hitsOn(golem, p).length === 1 && near(hitsOn(golem, p)[0].amount, 18 * F.power(p), 1e-3), hitsOn(golem, p));
await tick(30);
check("then the stance comes back", plays(p, "bound_stance") === 2);

look(p, { x: 1, y: 0, z: 0 });
check("Culverin needs a foe in sight", F.cast(p, "bound_culverin") === false && /No foe in sight/.test(lastBar(p)) && F.cooldownLeft(p, "bound_culverin") === 0);
look(p, { x: 0, y: 0, z: 1 });
target(5, 14);
const seat = still("minecraft:armor_stand", at(0, -3));
p._ridingOn = seat;
const yaw0 = p._rot.y;
check("Culverin casts from a mount", F.cast(p, "bound_culverin"));
check("without turning you out of the saddle", p._rot.y === yaw0 && p._ridingOn === seat, p._rot);
p._ridingOn = undefined;
clear(seat);
await tick(30);
F.setCooldown(p, "bound_culverin", 0);
look(p, { x: 0, y: 0, z: 1 });
target(5, 14);
check("Culverin casts", F.cast(p, "bound_culverin"));
check("you turn to chase its target", p._rot.y < -10 && p._view.x > 0.3, p._rot);
check("and your arm reaches 14 blocks for it", stretched(p, "culverin").at(-1) === "r14", stretched(p, "culverin"));
await tick(16);
check("and catches it", hitsOn(golem, p).length === 1, hitsOn(golem, p));
await tick(20);
look(p, { x: 0, y: 0, z: 1 });

target(0, 5);
check("Leo Bazooka casts", F.cast(p, "bound_leo"));
await tick(10);
check("two haki palms blast foes away", golem._kb.length === 1 && golem._kb[0].z > 3.5 && stretched(p, "leo").join() === "r4", golem._kb);
await tick(20);

check("the gear time is a world setting", C.setting("gear_time") === 60 && C.SETTINGS.gear_time.max === 300);
await tick(1100);
check("Gear Fourth runs out", F.formOf(p) === "" && /runs out/.test(p._bars.join("|")), p._bars.slice(-3));
check("and leaves you exhausted", p.getEffect("weakness")?.amplifier === 1 && p.getEffect("slowness")?.amplifier === 1);
check("your armour goes back on", p._equip.Head === helmet && p._equip.Feet === boots && !p._equip.Chest);
check("the base skills are back", slotOf(p, "nika_pistol") === base.pistol && slotOf(p, "bound_kong") < 0, items(p));
check("the stance is cleared", plays(p, "clear") >= clears + 2);
check("leaving starts a 30s cooldown", p._cds.truepiece_nika_gear4?.ticks === 600, p._cds.truepiece_nika_gear4);

F.setLevel(p, 85);
await tick(2);
p._effects = {};
s0 = H.sounds.length;
check("Gear Fifth starts", F.cast(p, "nika_gear5") && F.formOf(p) === "sun");
await tick(20);
check("the drums of liberation beat", heard("note.bd", s0) >= 5 && plays(p, "gear5") === 1, heard("note.bd", s0));
check("the Sun God's head and coat are worn", p._equip.Head?.typeId === "truepiece:nika_sun_head" && p._equip.Chest?.typeId === "truepiece:nika_sun_body");
check("the Gear Fourth toggle is hidden", slotOf(p, "nika_gear4") < 0 && F.cast(p, "nika_gear4") === false);
check("Gear Fifth is the strongest", near(F.power(p), (1 + 84 * 0.01) * 1.8) && p.getEffect("speed")?.amplifier === 1);
await tick(30);
check("you sway in a loose stance", plays(p, "sun_stance") === 1);

target(0, 14);
check("Bajrang Gun casts", F.cast(p, "nika_bajrang"));
check("your arm grows colossal", plays(p, "bajrang") === 1 && ctl(p, "bajrang.fp") === "truepiece_fp");
await tick(10);
check("and is held back", hitsOn(golem, p).length === 0);
await tick(12);
check("then driven 14 blocks", hitsOn(golem, p).length === 1 && near(hitsOn(golem, p)[0].amount, 26 * F.power(p), 1e-3), hitsOn(golem, p));
await tick(20);

target(0, 12);
s0 = H.sounds.length;
check("Thunder Grab casts", F.cast(p, "nika_thunder"));
await tick(6);
check("you catch a bolt over your head", live("truepiece:thunder").length === 1 && live("truepiece:thunder")[0]._loc.y > ORIGIN.y + 2);
await tick(16);
check("it strikes where it lands", hitsOn(golem, p).length === 1 && hitsOn(golem, p)[0].cause === "lightning" && heard("ambient.weather.lightning.impact", s0) === 1,
  hitsOn(golem, p));
check("the bolt is gone", live("truepiece:thunder").length === 0);
await tick(20);

clear(golem);
const z1 = still("minecraft:iron_golem", at(4, 2));
const z2 = still("minecraft:iron_golem", at(-6, 3));
const far = still("minecraft:iron_golem", at(0, 15));
check("Rubber World casts", F.cast(p, "nika_toon"));
await tick(10);
check("the ground ripples like rubber", live("truepiece:toon").length === 1);
await tick(56);
check("foes bounce three times", z1._kb.length === 3 && z2._kb.length === 3 && z1._kb.every((k) => k.v > 1), [z1._kb.length, z2._kb.length]);
check("foes beyond 10 blocks don't", far._kb.length === 0);
check("the ripple fades", live("truepiece:toon").length === 0);
clear(z1, z2, far);

check("Gear Fifth ends on the toggle", F.cast(p, "nika_gear5") && F.formOf(p) === "");
check("you deflate, exhausted", p.getEffect("weakness")?.amplifier === 1 && /deflate/.test(p._bars.slice(-3).join("|")), p._bars.slice(-3));
check("leaving starts a 60s cooldown", p._cds.truepiece_nika_gear5?.ticks === 1200);

await tick(1200);
p._effects = {};
check("Gear Fifth again", F.cast(p, "nika_gear5"));
await tick(4);
await kill(p);
check("dying ends Gear Fifth without exhaustion", F.formOf(p) === "" && !p.getEffect("weakness"));
await respawn(p);
await tick(14);
check("after respawning the base skills are back", slotOf(p, "nika_pistol") >= 0 && slotOf(p, "nika_bajrang") < 0, items(p));
check("still made of rubber", (p.applyDamage(5, { cause: "lightning" }), hp(p)) === p._max);

done();
