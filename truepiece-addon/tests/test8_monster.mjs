import { H, boot, check, done, items, join, kill, lastBar, look, mkPlayer, msgs, respawn, setBlock, slotOf, spawn, tick, hp } from "./harness.mjs";
import { ItemStack, system } from "@minecraft/server";

await boot();
const F = await import("./fruits.mjs");
const C = await import("./core.mjs");

const near = (a, b, eps = 1e-6) => typeof a === "number" && Math.abs(a - b) < eps;
const home = (e, loc) => {
  e._loc = { ...loc };
  e._vel = { x: 0, y: 0, z: 0 };
  e._ground = true;
  e._peak = loc.y;
};
const still = (typeId, loc) => {
  const e = spawn(typeId, loc);
  e._physics = false;
  return e;
};
const clear = (...es) => es.forEach((e) => e._valid && e.remove());
const fxSince = (id, from) => H.particles.slice(from).filter((x) => x.id === id);
const heard = (id, from) => H.sounds.slice(from).some((s) => s.id === id);
const shook = (e, from) => H.cmds.slice(from).some(([id, c]) => id === e.id && /^camerashake add @s/.test(c));
const GIANT = "truepiece_giant";
const giantPlays = (e, name, from = 0) => H.played.slice(from).filter(([id, n, , k]) => id === e.id && k === GIANT &&
  n === `animation.truepiece.player.${name}`);
const poses = (e, name, from = 0) => H.played.slice(from).filter(([id, n, , k]) => id === e.id && k === "truepiece_form" &&
  n === `animation.truepiece.player.${name}`);
const head = (e) => e._equip.Head?.typeId;
const snarling = (e) => head(e) === "truepiece:hito_monster_roar";
const calm = (e) => head(e) === "truepiece:hito_monster_head";
const monsters = () => H.entities.filter((e) => e._valid && e.typeId === "truepiece:monster");
const STOP = "!q.is_item_name_any('slot.armor.chest', 0, 'truepiece:hito_monster_body')";
const ORIGIN = { x: 300.5, y: 64, z: 0.5 };

const p = mkPlayer("Chopper", { ...ORIGIN });
look(p, { x: 0, y: 0, z: 1 });
await join(p);
await tick(12);
F.grantFruit(p, "hito");
F.setLevel(p, 84);
await tick(2);
check("Monster Point is hidden below mastery 85", slotOf(p, "hito_monster") < 0 && F.cast(p, "hito_monster") === false && /Unlocks at mastery 85/.test(lastBar(p)), lastBar(p));
F.setLevel(p, 95);
await tick(2);
check("Monster Point unlocks at mastery 85", slotOf(p, "hito_monster") >= 0, items(p));
check("its skills stay hidden outside the form", ["monster_smash", "monster_roar", "monster_rampage"].every((id) => slotOf(p, id) < 0) && F.cast(p, "monster_smash") === false);
check("the time limit is a server setting", C.setting("monster_time") === 45 && C.SETTINGS.monster_time.max === 300);

check("Monster Point needs a Rumble Ball", F.cast(p, "hito_monster") === false && /needs a Rumble Ball/.test(lastBar(p)), lastBar(p));
check("a refusal costs no cooldown", F.cooldownLeft(p, "hito_monster") === 0);

const pow0 = F.power(p);
check("Rumble Ball first", F.cast(p, "hito_rumble") && near(F.power(p), pow0 * 1.15) && !!p.getEffect("speed"));

const cow = spawn("minecraft:cow", { ...ORIGIN });
p._ridingOn = cow;
check("you can't become the monster while riding", F.cast(p, "hito_monster") === false && /Dismount first/.test(lastBar(p)), lastBar(p));
p._ridingOn = undefined;
clear(cow);

setBlock(300, 68, 0, "minecraft:stone");
check("the monster needs head room", F.cast(p, "hito_monster") === false && /no room for the monster/.test(lastBar(p)), lastBar(p));
check("a low ceiling keeps the Rumble Ball", near(F.power(p), pow0 * 1.15) && F.formOf(p) === "");
H.blocks.clear();

const helmet = new ItemStack("minecraft:diamond_helmet", 1);
const plate = new ItemStack("minecraft:iron_chestplate", 1);
p._equip.Head = helmet;
p._equip.Chest = plate;
const base = { cross: slotOf(p, "hito_cross"), guard: slotOf(p, "hito_guard"), jump: slotOf(p, "hito_jump") };
let f0 = H.particles.length;
let s0 = H.sounds.length;
let c0 = H.cmds.length;
let a0 = H.played.length;
const t0 = system.currentTick;
check("Monster Point starts", F.cast(p, "hito_monster") && F.formOf(p) === "monster");
check("you are transformed, not mounted", !p._ridingOn && monsters().length === 0 && !p.getEffect("invisibility"));
check("you wear the monster's head and body", calm(p) && p._equip.Chest?.typeId === "truepiece:hito_monster_body" &&
  !p._equip.Legs && !p._equip.Feet, [head(p), p._equip.Chest?.typeId, p._equip.Legs?.typeId]);
check("armour comes off and is kept", p._inv._s.includes(helmet) && p._inv._s.includes(plate));
check("the Rumble Ball is used up", near(F.power(p), 1.94 * 1.6), F.power(p));
check("Resistance III, Strength II, Speed I and Jump Boost II", p.getEffect("resistance")?.amplifier === 2 &&
  p.getEffect("strength")?.amplifier === 1 && p.getEffect("speed")?.amplifier === 0 && p.getEffect("jump_boost")?.amplifier === 1);
check("Monster Point skills take the base skills' slots",
  slotOf(p, "monster_smash") === base.cross && slotOf(p, "monster_roar") === base.guard && slotOf(p, "monster_rampage") === base.jump, items(p));
check("the other toggles are hidden", slotOf(p, "hito_heavy") < 0 && slotOf(p, "hito_walk") < 0 && slotOf(p, "hito_monster") >= 0, items(p));
check("base skills can't be cast as the monster", F.cast(p, "hito_cross") === false);
check("fur bursts out", fxSince("truepiece:fur", f0).length >= 1 && fxSince("truepiece:smoke", f0).length >= 1);
check("you don't grow before the body is on", giantPlays(p, "monster_rise", a0).length === 0);
await tick(3);
const rose = giantPlays(p, "monster_rise", a0);
check("then you grow into a giant", rose.length === 1 && rose[0][4] === undefined, rose);
check("the giant stops by itself once the body comes off", rose[0]?.[5] === STOP, rose[0]);
check("bursting out as you rise", poses(p, "monster_burst", a0).length === 1);
await tick(11);
check("then you bare your fangs", snarling(p), head(p));
check("and roar", heard("mob.warden.roar", s0) && heard("mob.ravager.roar", s0) && shook(p, c0));
await tick(20);
check("the jaw closes again", calm(p), head(p));
check("the ground rings at full height", fxSince("truepiece:ring", f0).length >= 2 && fxSince("truepiece:dust", f0).length >= 1);
await tick(10);
check("a countdown shows the time left", p._bars.some((b) => /Monster Point §7· 4\d+s/.test(b)), p._bars.slice(-3));
check("players who saw you rise aren't sent it again", giantPlays(p, "monster", a0).length === 0);
const late = mkPlayer("Dalton", { x: 330.5, y: 64, z: 30.5 });
await join(late);
a0 = H.played.length;
await tick(12);
const shown = giantPlays(p, "monster", a0);
check("a player who comes near sees you as a giant", shown.length === 1 && shown[0][4]?.length === 1 && shown[0][4][0] === "Dalton", shown);
await tick(12);
check("only once", giantPlays(p, "monster", a0).length === 1);
late._loc = { x: 700.5, y: 64, z: 0.5 };

const mpow = 1.94 * 1.6;
home(p, { ...ORIGIN });
const crushed = still("minecraft:iron_golem", { x: 300.5, y: 64, z: 4.5 });
const far = still("minecraft:iron_golem", { x: 300.5, y: 64, z: 11 });
const rear = still("minecraft:iron_golem", { x: 300.5, y: 64, z: -4.5 });
f0 = H.particles.length;
c0 = H.cmds.length;
a0 = H.played.length;
check("Monster Smash casts", F.cast(p, "monster_smash"));
check("both fists go up", poses(p, "monster_smash", a0).length === 1 && snarling(p));
await tick(8);
check("nothing is hit during the wind-up", crushed._dmg.length === 0);
await tick(3);
check("the fists crush the foe ahead", crushed._dmg.length === 1 && near(crushed._dmg[0].amount, 12 * mpow), crushed._dmg);
check("and launch it", crushed._kb[0]?.z > 0 && near(crushed._kb[0]?.v, 1), crushed._kb);
check("the slam only reaches around the impact", far._dmg.length === 0 && rear._dmg.length === 0);
check("the ground breaks", fxSince("truepiece:debris", f0).some((x) => x.v["variable.radius"] === 6) && fxSince("truepiece:ring", f0).length >= 1);
check("you feel it", shook(p, c0));
check("Monster Smash recharges in 9s", F.cooldownLeft(p, "monster_smash") > 160 && p._cds.truepiece_monster_smash?.ticks === 180, p._cds.truepiece_monster_smash);
await tick(10);
check("the snarl passes", calm(p), head(p));
clear(crushed, far, rear);

const ring = [0, 90, 180, 270].map((a) => still("minecraft:iron_golem",
  { x: 300.5 + 8 * Math.sin((a * Math.PI) / 180), y: 64, z: 0.5 + 8 * Math.cos((a * Math.PI) / 180) }));
const distant = still("minecraft:iron_golem", { x: 312.5, y: 64, z: 0.5 });
s0 = H.sounds.length;
a0 = H.played.length;
check("Monster Roar casts", F.cast(p, "monster_roar"));
check("you throw your arms up and roar", poses(p, "monster_roar", a0).length === 1 && snarling(p));
await tick(8);
check("the roar blasts every foe within 10 blocks", ring.every((g) => g._dmg.length === 1 && near(g._dmg[0].amount, 6 * mpow)), ring.map((g) => g._dmg));
check("and throws them back", ring.every((g) => g._kb[0].x * (g._loc.x - 300.5) + g._kb[0].z * (g._loc.z - 0.5) > 0 && near(g._kb[0].v, 0.5)));
check("leaving them weak and slow", ring.every((g) => g.getEffect("weakness")?.amplifier === 0 && g.getEffect("slowness")?.amplifier === 1));
check("but not beyond 10 blocks", distant._dmg.length === 0 && !distant.getEffect("weakness"));
check("the roar rumbles", heard("mob.warden.roar", s0) && heard("mob.ravager.roar", s0));
check("Monster Roar recharges in 14s", p._cds.truepiece_monster_roar?.ticks === 280, p._cds.truepiece_monster_roar);
clear(...ring, distant);
await tick(30);
check("the jaw shuts after the roar", calm(p), head(p));

home(p, { ...ORIGIN });
const front = still("minecraft:iron_golem", { x: 300.5, y: 64, z: 3.5 });
const back = still("minecraft:iron_golem", { x: 300.5, y: 64, z: -3.5 });
a0 = H.played.length;
check("Rampage casts", F.cast(p, "monster_rampage"));
check("you go wild", poses(p, "monster_rampage", a0).length === 1 && snarling(p));
await tick(50);
check("snarling all the way", snarling(p), head(p));
await tick(11);
check("Rampage swings six times", front._dmg.length === 6 && front._dmg.every((d) => near(d.amount, 5 * mpow)), front._dmg);
check("half a second apart", front._dmg.every((d, i) => i === 0 || d.tick - front._dmg[i - 1].tick === 10), front._dmg.map((d) => d.tick));
check("the arms swat left and right in turn", front._kb.length === 6 && front._kb.every((k, i) => (i % 2 === 0 ? k.x > 0 : k.x < 0)), front._kb);
check("nothing behind is touched", back._dmg.length === 0);
check("the rampage ends after 3 seconds", calm(p), head(p));
check("Rampage recharges in 12s", p._cds.truepiece_monster_rampage?.ticks === 240, p._cds.truepiece_monster_rampage);
clear(front, back);

home(p, { ...ORIGIN });
const underfoot = still("minecraft:zombie", { x: 301.5, y: 64, z: 1.5 });
p._physics = false;
p._vel = { x: 0, y: 0, z: 0.3 };
s0 = H.sounds.length;
await tick(21);
check("walking stomps the ground", heard("mob.ravager.step", s0));
check("and tramples foes underfoot", underfoot._dmg.length >= 1 && near(underfoot._dmg[0].amount, 2 * mpow) && underfoot._kb[0]?.x > 0, underfoot._dmg);
p._vel = { x: 0, y: 0, z: 0 };
p._physics = true;
clear(underfoot);
home(p, { ...ORIGIN });
await tick(10);

let hp0 = hp(p);
p.applyDamage(8, { cause: "fall" });
check("the giant takes no fall damage", hp(p) === hp0, [hp0, hp(p)]);
const biter = still("minecraft:zombie", { x: 302.5, y: 64, z: 1.5 });
p._lastHurt = -99;
p.applyDamage(4, { cause: "entityAttack", damagingEntity: biter });
check("but hits land on you, not on a mount", hp(p) < hp0, [hp0, hp(p)]);
clear(biter);
p._hp = p._max;

const greaves = new ItemStack("minecraft:chainmail_leggings", 1);
p._equip.Legs = greaves;
await tick(40);
check("armour won't fit the monster", !p._equip.Legs && p._inv._s.includes(greaves) && /won't fit the monster/.test(p._bars.join("|")));
for (let i = 0; i < 36; i++) if (p._inv.getItem(i) === greaves) p._inv.setItem(i, undefined);

check("still the monster before the time runs out", F.formOf(p) === "monster" && system.currentTick - t0 < 880);
a0 = H.played.length;
for (let i = 0; i < 1000 && F.formOf(p) === "monster"; i++) await tick(1);
const lasted = system.currentTick - t0;
check("Monster Point lasts 45 seconds", F.formOf(p) === "" && lasted >= 900 && lasted <= 912, lasted);
check("you shrink back to your own size", giantPlays(p, "clear", a0).length === 1 && poses(p, "clear", a0).length >= 1);
check("you are yourself again", p._equip.Head === helmet && p._equip.Chest === plate &&
  !p._inv._s.some((s) => s && /hito_monster_/.test(s.typeId)), [head(p), p._equip.Chest?.typeId, items(p)]);
check("the monster's buffs go", !p.getEffect("resistance") && !p.getEffect("strength") && !p.getEffect("jump_boost"));
check("it leaves you exhausted for 15 seconds", p.getEffect("weakness")?.amplifier === 1 && p.getEffect("slowness")?.amplifier === 1 &&
  p._effects.weakness.until - system.currentTick === 300, p._effects.weakness);
check("and says so", /Monster Point wears off/.test(p._bars.join("|")));
check("base skills come back to their slots",
  slotOf(p, "hito_cross") === base.cross && slotOf(p, "hito_guard") === base.guard && slotOf(p, "hito_jump") === base.jump, items(p));
check("leaving Monster Point starts a 60s cooldown", p._cds.truepiece_hito_monster?.ticks === 1200, p._cds.truepiece_hito_monster);
check("you can't change straight back", F.cast(p, "hito_monster") === false);
await tick(30);
check("you land safely", p._ground && hp(p) === p._max, [p._loc, hp(p)]);
for (let i = 0; i < 36; i++) if ([helmet, plate].includes(p._inv.getItem(i))) p._inv.setItem(i, undefined);

const z = mkPlayer("Rumble", { x: 400.5, y: 64, z: 0.5 });
look(z, { x: 0, y: 0, z: 1 });
await join(z);
await tick(12);
F.grantFruit(z, "hito");
F.setLevel(z, 85);
await tick(2);
const enter = async (who) => {
  home(who, { ...who.location, y: 64 });
  const ok = F.cast(who, "hito_rumble") && F.cast(who, "hito_monster");
  await tick(2);
  return ok && F.formOf(who) === "monster";
};
check("Monster Point at mastery 85", await enter(z));
check("only Monster Smash is unlocked yet", slotOf(z, "monster_smash") >= 0 && slotOf(z, "monster_roar") < 0 && slotOf(z, "monster_rampage") < 0, items(z));
await tick(21);
check("Monster Point ends on the toggle", F.cast(z, "hito_monster") && F.formOf(z) === "" && !z._equip.Chest);
check("changing back leaves you exhausted too", z.getEffect("weakness")?.amplifier === 1 && /exhausted/.test(lastBar(z)), lastBar(z));

await tick(1801);
z.addEffect("invisibility", 999999, { amplifier: 0, showParticles: false });
check("Monster Point again", await enter(z));
await tick(12);
const horse = spawn("minecraft:cow", { ...z.location });
z._ridingOn = horse;
await tick(12);
check("riding something ends Monster Point", F.formOf(z) === "" && z.getEffect("weakness")?.amplifier === 1, F.formOf(z));
check("an old Monster Point's endless invisibility is lifted", !z.getEffect("invisibility"));
z._ridingOn = undefined;
clear(horse);

await tick(1801);
z.addEffect("invisibility", 600, { amplifier: 0, showParticles: false });
check("Monster Point before a fall", await enter(z));
z._effects.weakness && z.removeEffect("weakness");
await kill(z);
await tick(2);
check("dying ends Monster Point", F.formOf(z) === "" && !z._inv._s.some((s) => s && /hito_monster_/.test(s.typeId)), [F.formOf(z), items(z)]);
check("the dead aren't left exhausted", !z.getEffect("weakness"));
await respawn(z);
await tick(12);
check("respawned with the base skills", slotOf(z, "hito_cross") >= 0 && slotOf(z, "monster_smash") < 0, items(z));

await tick(1801);
z.addEffect("invisibility", 600, { amplifier: 0, showParticles: false });
check("Monster Point into the sea", await enter(z));
setBlock(400, 64, 0, "minecraft:water");
setBlock(400, 65, 0, "minecraft:water");
z._water = true;
await tick(10);
check("the sea ends Monster Point", F.formOf(z) === "" && !z._equip.Chest, [F.formOf(z), z._equip.Chest?.typeId]);
check("a potion's invisibility is left alone", !!z.getEffect("invisibility"));
z._water = false;
H.blocks.clear();
check("messages are friendly", !/undefined|NaN|\[object/.test(msgs(p) + p._bars.join("|") + msgs(z) + z._bars.join("|")));

done();
