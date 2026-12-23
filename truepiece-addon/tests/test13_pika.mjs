import { H, boot, check, done, eat, fire, hold, items, join, kill, lastBar, look, mkPlayer, msgs, respawn, setBlock, slotOf, spawn, tick, hp, use } from "./harness.mjs";
import { ItemStack } from "@minecraft/server";

await boot();
const F = await import("./fruits.mjs");
const C = await import("./core.mjs");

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
const ctl = (e, name) => H.played.filter(([id, n]) => id === e.id && n === `animation.truepiece.player.${name}`).at(-1)?.[3];
const live = (typeId) => H.entities.filter((e) => e._valid && e.typeId === typeId);
const hitsOn = (e, p) => e._dmg.filter((d) => d.by === p.id);
const worn = (p, slot) => p._equip[slot]?.typeId;
const bag = (p, re) => items(p).some((s) => re.test(s));
const GOLEM = "minecraft:iron_golem";
const ORIGIN = { x: 1400.5, y: 64, z: 0.5 };
const at = (dx, dz) => ({ x: ORIGIN.x + dx, y: 64, z: ORIGIN.z + dz });
const BX = Math.floor(ORIGIN.x);
const realRandom = Math.random;
const fixRandom = (v) => {
  Math.random = () => v;
};
const holdUse = (p, id) => {
  p.selectedSlotIndex = slotOf(p, id);
  return use(p, `truepiece:${id}`);
};
const letGo = (p, id) => fire("w.itemStopUse", { source: p, itemStack: new ItemStack(`truepiece:${id}`, 1), useDuration: 0 });
const blow = (p, by, amount = 4) => {
  p._lastHurt = -99;
  p.applyDamage(amount, { cause: "entityAttack", damagingEntity: by });
};
const fallTo = async (p, max = 160) => {
  for (let i = 0; i < max && !p._ground; i++) await tick(1);
  await tick(2);
};

check("Pure Light's time is a server setting", C.setting("light_time") === 90 && C.SETTINGS.light_time.max === 600 &&
  C.SETTINGS.light_time.min === 0);

const p = mkPlayer("Hikari", { ...ORIGIN });
look(p, { x: 0, y: 0, z: 1 });
await join(p);
await tick(12);
hold(p, "truepiece:fruit_pika", 4);
let f0 = H.particles.length;
let s0 = H.sounds.length;
check("the Pika fruit can be eaten", (await eat(p, "truepiece:fruit_pika")) === "eaten");
check("its power is granted", F.fruitOf(p) === "pika" && F.levelOf(p) === 1 && F.formOf(p) === "");
check("the fruit is named", /Pika Pika no Mi/.test(msgs(p)) && /Logia/.test(msgs(p)), msgs(p));
check("a flash of light", heard("beacon.activate", s0) >= 1 && fxSince("truepiece:lightburst", f0).length >= 1);
check("level 1 skills are on the hotbar", slotOf(p, "pika_beam") >= 0 && slotOf(p, "pika_kick") >= 0, items(p));
check("locked skills stay hidden", ["pika_mirror", "pika_jewels", "pika_flash", "pika_light"].every((id) => slotOf(p, id) < 0), items(p));
check("locked skills say when they unlock", F.cast(p, "pika_light") === false && /Unlocks at mastery 50/.test(lastBar(p)), lastBar(p));
check("form skills stay hidden outside the form", ["light_sword", "light_flight", "light_sun"].every((id) => slotOf(p, id) < 0));

let pow = F.power(p);
const front = still(GOLEM, at(0, 8));
const behind = still(GOLEM, at(0, 14));
const aside = still(GOLEM, at(6, 4));
f0 = H.particles.length;
s0 = H.sounds.length;
check("Pika Beam casts", F.cast(p, "pika_beam"));
check("it plays the pointing pose and its first-person hand", plays(p, "pika_beam") === 1 && ctl(p, "pika_beam") === "truepiece_form" &&
  plays(p, "pika_beam.fp") === 1 && ctl(p, "pika_beam.fp") === "truepiece_fp");
check("Pika Beam recharges in 5s", p._cds.truepiece_pika_beam?.ticks === 100, p._cds.truepiece_pika_beam);
await tick(4);
check("nothing is hit while the finger aims", hitsOn(front, p).length === 0);
await tick(2);
check("the laser strikes the first foe in line", hitsOn(front, p).length === 1 && near(hitsOn(front, p)[0].amount, 12 * pow), front._dmg);
check("and stops there", hitsOn(behind, p).length === 0 && hitsOn(aside, p).length === 0, [behind._dmg, aside._dmg]);
const beams = live("truepiece:laser");
check("a laser of light reaches the foe", beams.length === 1 && near(beams[0]._eprops["truepiece:pitch"], 0, 3) &&
  beams[0]._eprops["truepiece:len"] > 6 && beams[0]._eprops["truepiece:len"] < 8, beams.map((b) => b._eprops));
check("bursting where it lands", fxSince("truepiece:lightburst", f0).length >= 1 && fxSince("truepiece:lightbeam", f0).length === 1 &&
  heard("random.explode", s0) === 1);
await tick(10);
check("the laser fades", live("truepiece:laser").length === 0);
clear(front, behind, aside);

home(p, { ...ORIGIN });
const kicked = still(GOLEM, at(0, 10));
f0 = H.particles.length;
check("Light Kick casts", F.cast(p, "pika_kick"));
check("you flash to the foe in a streak of light", p.location.z > ORIGIN.z + 8 && p.location.z < ORIGIN.z + 9.6 &&
  fxSince("truepiece:lighttrail", f0).length === 1, p.location);
check("it plays the kick", plays(p, "pika_kick") === 1 && plays(p, "pika_kick.fp") === 1);
await tick(3);
check("the kick hasn't landed yet", hitsOn(kicked, p).length === 0);
await tick(3);
check("the kick lands", hitsOn(kicked, p).length === 1 && near(hitsOn(kicked, p)[0].amount, 14 * pow), kicked._dmg);
check("and sends the foe flying", kicked._kb.at(-1)?.z > 2 && near(kicked._kb.at(-1)?.x, 0), kicked._kb);
check("Light Kick recharges in 6s", p._cds.truepiece_pika_kick?.ticks === 120);
clear(kicked);

F.setLevel(p, 5);
await tick(2);
home(p, { ...ORIGIN });
check("Yata no Kagami unlocks at mastery 5", slotOf(p, "pika_mirror") >= 0, items(p));
const plate = new ItemStack("minecraft:iron_chestplate", 1);
const helmet = new ItemStack("minecraft:iron_helmet", 1);
p._equip.Chest = plate;
p._equip.Head = helmet;
look(p, { x: 0, y: 0.3, z: 1 });
f0 = H.particles.length;
check("holding Yata no Kagami starts the flight", (await holdUse(p, "pika_mirror")) === "used" && plays(p, "pika_mirror") === 1 &&
  plays(p, "pika_mirror.fp") === 1);
check("nothing recharges while you hold it", !p._cds.truepiece_pika_mirror, p._cds.truepiece_pika_mirror);
await tick(5);
check("you become an orb of light", worn(p, "Chest") === "truepiece:pika_orb" && !worn(p, "Head") && !!p.getEffect("invisibility"),
  [worn(p, "Head"), worn(p, "Chest")]);
check("your armour waits in your bag", bag(p, /iron_chestplate/) && bag(p, /iron_helmet/), items(p));
const z0 = p.location.z;
const y0 = p.location.y;
await tick(20);
check("the orb flies where you look", p.location.z > z0 + 12 && p.location.y > y0 + 2, [z0, y0, p.location]);
check("trailing light", fxSince("truepiece:lighttrail", f0).length > 10);
const zombie = still("minecraft:zombie", at(0, 40));
let h0 = hp(p);
fixRandom(0.99);
blow(p, zombie);
Math.random = realRandom;
await tick(1);
check("blows pass straight through the orb", hp(p) === h0, [h0, hp(p)]);
f0 = H.particles.length;
await letGo(p, "pika_mirror");
check("letting go turns you back", worn(p, "Chest") === "minecraft:iron_chestplate" && worn(p, "Head") === "minecraft:iron_helmet" &&
  !p.getEffect("invisibility"), [worn(p, "Head"), worn(p, "Chest")]);
check("with a landing pose and a burst of light", plays(p, "pika_land") === 1 && plays(p, "pika_land.fp") === 1 &&
  fxSince("truepiece:lightburst", f0).length === 1);
check("Yata no Kagami recharges in 3s once you land", p._cds.truepiece_pika_mirror?.ticks === 60, p._cds.truepiece_pika_mirror);
h0 = hp(p);
await fallTo(p);
check("you float down and take no fall damage", p._ground && hp(p) === h0, [p._ground, h0, hp(p)]);
check("no orb is left in your bag", !bag(p, /pika_orb/), items(p));

await tick(65);
home(p, { ...ORIGIN });
look(p, { x: 0, y: 0.2, z: 1 });
check("flying again", (await holdUse(p, "pika_mirror")) === "used");
await tick(5);
check("as an orb", worn(p, "Chest") === "truepiece:pika_orb");
p.selectedSlotIndex = (p.selectedSlotIndex + 1) % 9;
await tick(2);
check("putting the mirror away lands you too", worn(p, "Chest") === "minecraft:iron_chestplate" && !p.getEffect("invisibility"),
  worn(p, "Chest"));
await fallTo(p);

await tick(65);
home(p, { ...ORIGIN });
check("one more flight", (await holdUse(p, "pika_mirror")) === "used");
await tick(5);
check("still an orb", worn(p, "Chest") === "truepiece:pika_orb");
await kill(p);
check("dying ends the flight", worn(p, "Chest") !== "truepiece:pika_orb" && !bag(p, /pika_orb/), [worn(p, "Chest"), items(p)]);
await respawn(p);
await tick(20);
check("nothing of the orb survives a respawn", worn(p, "Chest") !== "truepiece:pika_orb" && !bag(p, /pika_orb/) &&
  !p.getEffect("invisibility"), items(p));
p._equip.Chest = plate;
p._equip.Head = helmet;

home(p, { ...ORIGIN });
look(p, { x: 0, y: 0, z: 1 });
fixRandom(0.05);
h0 = hp(p);
blow(p, zombie);
await tick(1);
check("a body of light lets some blows pass", hp(p) === h0, [h0, hp(p)]);
fixRandom(0.99);
blow(p, zombie);
await tick(1);
check("but not all of them", hp(p) < h0, [h0, hp(p)]);
const rival = mkPlayer("Rival", at(3, 0));
fixRandom(0.05);
h0 = hp(p);
p._lastHurt = -99;
C.hurt(rival, p, 3);
Math.random = realRandom;
await tick(1);
check("skills always hit a body of light", hp(p) < h0, [h0, hp(p)]);
clear(zombie);
rival._valid && rival.remove();
await tick(20);

F.setLevel(p, 10);
await tick(2);
home(p, { ...ORIGIN });
look(p, { x: 0, y: 0, z: 1 });
pow = F.power(p);
const target = still(GOLEM, at(0, 9));
f0 = H.particles.length;
fixRandom(0.5);
check("Yasakani no Magatama casts", F.cast(p, "pika_jewels") && plays(p, "pika_jewels") === 1 && plays(p, "pika_jewels.fp") === 1);
await tick(50);
Math.random = realRandom;
const pearls = fxSince("truepiece:lightpearl", f0);
check("both hands fire a storm of pearls", pearls.length >= 15 && pearls.some((x) => x.l.x < ORIGIN.x) && pearls.some((x) => x.l.x > ORIGIN.x),
  pearls.length);
const jh = hitsOn(target, p);
check("the pearls batter the foe again and again", jh.length >= 3 && jh.every((d) => near(d.amount, 5 * pow)), target._dmg);
check("never faster than the game takes hits", jh.every((d, i) => i === 0 || d.tick - jh[i - 1].tick >= 10), jh.map((d) => d.tick));
check("Yasakani no Magatama recharges in 14s", p._cds.truepiece_pika_jewels?.ticks === 280);
clear(target);

F.setLevel(p, 20);
await tick(2);
home(p, { ...ORIGIN });
pow = F.power(p);
const seen = [still(GOLEM, at(4, 0)), still(GOLEM, at(-6, 3)), still(GOLEM, at(0, -9))];
const far = still(GOLEM, at(0, 15));
const hidden = still(GOLEM, at(-8, -4));
for (let y = 64; y <= 67; y++) for (let z = -5; z <= -2; z++) setBlock(BX - 4, y, z, "minecraft:stone");
f0 = H.particles.length;
check("Blinding Flash casts", F.cast(p, "pika_flash") && plays(p, "pika_flash") === 1 && plays(p, "pika_flash.fp") === 1);
await tick(5);
check("the light gathers first", seen.every((g) => g._dmg.length === 0));
await tick(2);
check("a blinding burst hits every foe that can see you", seen.every((g) => hitsOn(g, p).length === 1 && near(hitsOn(g, p)[0].amount, 4 * pow)),
  seen.map((g) => g._dmg));
check("and blinds them", seen.every((g) => g.getEffect("blindness") && g.getEffect("slowness")));
check("but not those out of reach or behind a wall", hitsOn(far, p).length === 0 && hitsOn(hidden, p).length === 0,
  [far._dmg, hidden._dmg]);
check("with a great flash", fxSince("truepiece:lightflash", f0).length >= 1);
check("Blinding Flash recharges in 16s", p._cds.truepiece_pika_flash?.ticks === 320);
clear(...seen, far, hidden);
H.blocks.clear();

F.setLevel(p, 60);
await tick(2);
home(p, { ...ORIGIN });
check("Pure Light unlocks at mastery 50", slotOf(p, "pika_light") >= 0, items(p));
const base = { kick: slotOf(p, "pika_kick"), mirror: slotOf(p, "pika_mirror"), flash: slotOf(p, "pika_flash") };
f0 = H.particles.length;
check("Pure Light starts", F.cast(p, "pika_light") && F.formOf(p) === "light");
check("your body turns to light", worn(p, "Head") === "truepiece:pika_light_head" && worn(p, "Chest") === "truepiece:pika_light_body" &&
  !worn(p, "Legs") && !worn(p, "Feet"), [worn(p, "Head"), worn(p, "Chest")]);
check("your armour waits in your bag", bag(p, /iron_chestplate/) && bag(p, /iron_helmet/), items(p));
check("it plays the glow", plays(p, "pika_glow") === 1 && plays(p, "pika_glow.fp") === 1);
check("faster, stronger and tougher", p.getEffect("speed")?.amplifier === 1 && p.getEffect("strength")?.amplifier === 1 &&
  p.getEffect("resistance")?.amplifier === 0);
await tick(12);
check("with a flash", fxSince("truepiece:lightflash", f0).length >= 1);
check("the form's skills take the base slots", slotOf(p, "light_sword") === base.kick && slotOf(p, "light_flight") === base.mirror &&
  slotOf(p, "light_sun") === base.flash, [base, items(p)]);
await tick(20);
check("a countdown shows the time left", /Pure Light §7· \d+s/.test(lastBar(p)), lastBar(p));

const zombie2 = still("minecraft:zombie", at(0, -30));
fixRandom(0.5);
h0 = hp(p);
blow(p, zombie2);
await tick(1);
check("in Pure Light most blows pass through", hp(p) === h0, [h0, hp(p)]);
fixRandom(0.6);
blow(p, zombie2);
Math.random = realRandom;
await tick(1);
check("not every one", hp(p) < h0, [h0, hp(p)]);
clear(zombie2);
p._hp = p._max;

home(p, { ...ORIGIN });
look(p, { x: 0, y: 0, z: 1 });
pow = F.power(p);
const close = still(GOLEM, at(0, 3));
const wave = still(GOLEM, at(0, 9));
check("Ama no Murakumo casts", F.cast(p, "light_sword") && plays(p, "light_sword") === 1 && plays(p, "light_sword.fp") === 1);
await tick(30);
const cuts = hitsOn(close, p);
check("three cuts land on the foe in front", cuts.length === 3 && near(cuts[0].amount, 9 * pow) && near(cuts[1].amount, 10 * pow) &&
  near(cuts[2].amount, 15 * pow), close._dmg);
check("the last cut sends a wave of light", hitsOn(wave, p).length === 1 && near(hitsOn(wave, p)[0].amount, 8 * pow), wave._dmg);
check("Ama no Murakumo recharges in 8s", p._cds.truepiece_light_sword?.ticks === 160);
clear(close, wave);

home(p, { ...ORIGIN });
look(p, { x: 0, y: 0, z: 1 });
const rammed = still(GOLEM, at(0, 8));
check("Speed of Light takes flight", (await holdUse(p, "light_flight")) === "used");
await tick(5);
check("as an orb too", worn(p, "Chest") === "truepiece:pika_orb" && !worn(p, "Head"));
for (let i = 0; i < 20 && !hitsOn(rammed, p).length; i++) await tick(1);
check("ramming foes in your path", hitsOn(rammed, p).length === 1 && near(hitsOn(rammed, p)[0].amount, 10 * pow), rammed._dmg);
await letGo(p, "light_flight");
check("letting go brings back the body of light", worn(p, "Head") === "truepiece:pika_light_head" &&
  worn(p, "Chest") === "truepiece:pika_light_body" && F.formOf(p) === "light", [worn(p, "Head"), worn(p, "Chest")]);
check("Speed of Light recharges in 2s", p._cds.truepiece_light_flight?.ticks === 40);
await fallTo(p);
clear(rammed);

await tick(40);
home(p, { ...ORIGIN });
look(p, { x: 0, y: 0, z: 1 });
pow = F.power(p);
const aim = still(GOLEM, at(0, 12));
const nearby = still(GOLEM, at(3, 13));
const safe = still(GOLEM, at(0, -8));
s0 = H.sounds.length;
check("Amaterasu casts", F.cast(p, "light_sun") && plays(p, "light_sun") === 1 && plays(p, "light_sun.fp") === 1);
await tick(8);
const suns = live("truepiece:sun");
check("a small sun gathers above your head", suns.length === 1 && suns[0].location.y > 67.5, suns.map((x) => x.location));
await tick(15);
check("and grows", suns[0]._eprops["truepiece:size"] > 0.9, suns[0]._eprops);
check("nothing is hit before it's thrown", hitsOn(aim, p).length === 0);
await tick(16);
check("the sun flies to the foe you aim at and explodes", hitsOn(aim, p).length === 1 && near(hitsOn(aim, p)[0].amount, 22 * pow), aim._dmg);
check("burning everything near it", hitsOn(nearby, p).length === 1 && hitsOn(safe, p).length === 0, [nearby._dmg, safe._dmg]);
check("the sun is spent", live("truepiece:sun").length === 0 && heard("random.explode", s0) >= 1);
check("Amaterasu recharges in 18s", p._cds.truepiece_light_sun?.ticks === 360);
clear(aim, nearby, safe);

await tick(20);
check("Pure Light ends when used again", F.cast(p, "pika_light") && F.formOf(p) === "");
check("your armour comes back", worn(p, "Head") === "minecraft:iron_helmet" && worn(p, "Chest") === "minecraft:iron_chestplate",
  [worn(p, "Head"), worn(p, "Chest")]);
check("and the light leaves you spent", p.getEffect("weakness")?.amplifier === 1 && p.getEffect("slowness")?.amplifier === 1);
check("the base skills come back", slotOf(p, "pika_kick") === base.kick && slotOf(p, "light_sword") < 0, items(p));
check("Pure Light needs 30s to recharge", F.cast(p, "pika_light") === false && F.formOf(p) === "");

F.resetCooldowns(p);
C.setSetting("light_time", 30);
home(p, { ...ORIGIN });
check("Pure Light starts again", F.cast(p, "pika_light") && F.formOf(p) === "light");
check("taking flight in it", (await holdUse(p, "light_flight")) === "used");
await tick(5);
check("as an orb", worn(p, "Chest") === "truepiece:pika_orb");
await tick(20 * 30);
check("Pure Light ends on its own when its time runs out", F.formOf(p) === "" && !!p.getEffect("weakness"));
check("and the flight with it", worn(p, "Chest") === "minecraft:iron_chestplate" && worn(p, "Head") === "minecraft:iron_helmet" &&
  !p.getEffect("invisibility") && !bag(p, /pika_orb|pika_light_/), [worn(p, "Head"), worn(p, "Chest"), items(p)]);
await fallTo(p, 400);
C.setSetting("light_time", 90);

done();
