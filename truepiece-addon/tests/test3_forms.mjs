import { H, boot, check, done, items, join, kill, lastBar, look, mkPlayer, msgs, press, respawn, setBlock, slotOf, spawn, steer, tick, use, hp } from "./harness.mjs";
import { ItemStack, ItemLockMode } from "@minecraft/server";

await boot();
const F = await import("./fruits.mjs");
const C = await import("./core.mjs");

const p = mkPlayer("Zoro", { x: 0.5, y: 64, z: 0.5 });
look(p, { x: 0, y: 0, z: 1 });
F.grantFruit(p, "seiryu");
F.setLevel(p, 50);
await tick(2);
const helmet = new ItemStack("minecraft:diamond_helmet", 1);
const plate = new ItemStack("minecraft:iron_chestplate", 1);
const legs = new ItemStack("minecraft:iron_leggings", 1);
const boots = new ItemStack("minecraft:iron_boots", 1);
p._equip.Head = helmet;
p._equip.Chest = plate;
p._equip.Legs = legs;
p._equip.Feet = boots;
const base = { bolo: slotOf(p, "seiryu_bolo"), kaifu: slotOf(p, "seiryu_kaifu"), clouds: slotOf(p, "seiryu_clouds") };

check("Hybrid Form starts", F.cast(p, "seiryu_hybrid") && F.formOf(p) === "hybrid");
check("horns and scales are worn", p._equip.Head?.typeId === "truepiece:seiryu_horns" && p._equip.Chest?.typeId === "truepiece:seiryu_scales");
check("legs and feet are bare for the scales", !p._equip.Legs && !p._equip.Feet);
check("the change roars", H.played.some(([id, n]) => id === p.id && n === "animation.truepiece.player.roar"));
check("a storm swirls up around you", H.particles.some((x) => x.id === "truepiece:storm" && x.v["variable.radius"] === 1.3));
check("form pieces are locked in their slots", p._equip.Head.lockMode === ItemLockMode.slot && p._equip.Head.keepOnDeath);
check("your own armour is kept in the inventory", [helmet, plate, legs, boots].every((a) => p._inv._s.includes(a)));
await tick(4);
const HYBRID_STOP = "!q.is_item_name_any('slot.armor.chest', 0, 'truepiece:seiryu_scales')";
const brute = (name) => H.played.filter(([id, n, , k]) => id === p.id && k === "truepiece_giant" && n === `animation.truepiece.player.${name}`);
check("you swell into the brawler's build", brute("hybrid_rise").length === 1 && brute("hybrid_rise")[0][5] === HYBRID_STOP, brute("hybrid_rise"));
await tick(24);
check("and keep it while the scales are on", brute("hybrid").length === 1 && brute("hybrid")[0][5] === HYBRID_STOP, brute("hybrid"));
check("hybrid buffs", ["strength", "speed", "jump_boost", "fire_resistance"].every((e) => p.getEffect(e)));
check("hybrid skills take the base skills' slots",
  slotOf(p, "hybrid_ragnaraku") === base.bolo && slotOf(p, "hybrid_kamaitachi") === base.kaifu && slotOf(p, "hybrid_tail") === base.clouds, items(p));
check("base skills are put away", slotOf(p, "seiryu_bolo") < 0 && slotOf(p, "seiryu_thunder") < 0 && slotOf(p, "seiryu_tatsumaki") < 0, items(p));
check("the hybrid toggle stays to leave the form", slotOf(p, "seiryu_hybrid") >= 0);
check("hybrid power is stronger", Math.abs(F.power(p) - 1.49 * 1.2) < 1e-9, F.power(p));
check("base skills can't be cast in hybrid form", F.cast(p, "seiryu_bolo") === false);
await tick(70);
check("buffs are kept up", !!p.getEffect("strength"));
check("the roar shakes your camera", H.cmds.some(([id, c]) => id === p.id && /^camerashake add @s [\d.]+ 0\.5 positional$/.test(c)));
const chain = new ItemStack("minecraft:chainmail_leggings", 1);
p._equip.Legs = chain;
await tick(40);
check("armour put on during the form comes off", !p._equip.Legs && p._inv._s.includes(chain) && /won't fit/.test(p._bars.join("|")), p._equip.Legs?.typeId);

const ring = [0, 90, 180, 270].map((a) => spawn("minecraft:zombie", { x: 0.5 + 3 * Math.sin((a * Math.PI) / 180), y: 64, z: 0.5 + 3 * Math.cos((a * Math.PI) / 180) }));
check("Dragon Tail casts", F.cast(p, "hybrid_tail"));
check("Dragon Tail hits all around", ring.every((z) => z._dmg.length === 1 && z._kb.length === 1));
ring.forEach((z) => z._valid && z.remove());

const landing = spawn("minecraft:iron_golem", { x: 0.5, y: 64, z: 4 });
const hp0 = hp(p);
const cmd0 = H.cmds.length;
check("Ragnaraku casts", F.cast(p, "hybrid_ragnaraku"));
await tick(5);
check("Ragnaraku leaps", p._loc.y > 66, p._loc.y);
await tick(60);
check("Ragnaraku crashes down", p._ground && landing._dmg.length === 1, [p._loc, landing._dmg]);
check("the crash doesn't hurt you", hp(p) === hp0, [hp0, hp(p)]);
check("the crash shakes nearby cameras", H.cmds.slice(cmd0).some(([, c]) => /^camerashake add @s/.test(c)));
landing._valid && landing.remove();

check("Kamaitachi casts", F.cast(p, "hybrid_kamaitachi"));
await tick(2);
check("Kamaitachi fans seven blades", H.entities.filter((e) => e._valid && e.typeId === "truepiece:kaifu").length === 7);
await tick(30);

await tick(20);
check("Hybrid Form ends on the toggle", F.cast(p, "seiryu_hybrid") && F.formOf(p) === "");
check("the build goes with it", H.played.some(([id, n, , k]) => id === p.id && k === "truepiece_giant" && n === "animation.truepiece.player.clear"));
check("your armour goes back on", p._equip.Head === helmet && p._equip.Chest === plate && p._equip.Legs === legs && p._equip.Feet === boots);
check("armour that didn't fit stays in the inventory", p._inv._s.includes(chain));
for (let i = 0; i < 36; i++) if (p._inv.getItem(i) === chain) p._inv.setItem(i, undefined);
check("form pieces are gone", !p._inv._s.some((s) => s?.hasTag("truepiece:form")));
check("buffs are removed", !p.getEffect("strength"));
check("base skills come back to their slots",
  slotOf(p, "seiryu_bolo") === base.bolo && slotOf(p, "seiryu_kaifu") === base.kaifu && slotOf(p, "seiryu_clouds") === base.clouds, items(p));
check("hybrid skills are put away", slotOf(p, "hybrid_tail") < 0);
check("leaving starts the toggle's cooldown", p._cds.truepiece_seiryu_hybrid?.ticks === 60);
check("you can't switch straight back", F.cast(p, "seiryu_hybrid") === false);

await tick(61);
const keep = [];
for (let i = 0; i < 36; i++) if (!p._inv.getItem(i)) {
  p._inv.setItem(i, new ItemStack("minecraft:dirt", 64));
  keep.push(i);
}
check("a full inventory blocks the hybrid form while armour is worn", F.cast(p, "seiryu_hybrid") === false && /Free 4 inventory slots/.test(lastBar(p)), lastBar(p));
check("nothing changes", p._equip.Head === helmet && F.formOf(p) === "");
keep.forEach((i) => p._inv.setItem(i, undefined));

check("Hybrid Form again", F.cast(p, "seiryu_hybrid"));
await kill(p);
check("dying ends the form", F.formOf(p) === "" && !p._equip.Head);
await respawn(p);
await tick(12);
check("after respawning the skills are back", slotOf(p, "seiryu_bolo") >= 0 && slotOf(p, "hybrid_tail") < 0, items(p));
check("your armour is in the inventory", p._inv._s.includes(helmet));
check("and so are your leggings and boots", p._inv._s.includes(legs) && p._inv._s.includes(boots));
for (let i = 0; i < 36; i++) if ([helmet, plate, legs, boots].includes(p._inv.getItem(i))) p._inv.setItem(i, undefined);

p._inv.setItem(30, new ItemStack("truepiece:seiryu_horns", 1));
await tick(100);
check("stray form pieces are cleaned up", !p._inv.getItem(30));

p._lastHurt = -99;
await tick(70);
check("Hybrid Form once more", F.cast(p, "seiryu_hybrid"));
await join(p);
await tick(12);
check("rejoining ends the form", F.formOf(p) === "" && !p._equip.Head);

await tick(70);
p._loc = { x: 0.5, y: 64, z: 0.5 };
p._vel = { x: 0, y: 0, z: 0 };
F.cast(p, "seiryu_hybrid");
setBlock(0, 64, 0, "minecraft:water");
setBlock(0, 65, 0, "minecraft:water");
p._water = true;
await tick(10);
check("the sea ends a form", F.formOf(p) === "");
p._water = false;
H.blocks.clear();

const GIANT = "truepiece_giant";
const STOP = "!q.is_item_name_any('slot.armor.chest', 0, 'truepiece:seiryu_dragon_body')";
const giantPlays = (e, name, from = 0) => H.played.slice(from).filter(([id, n, , k]) => id === e.id && k === GIANT &&
  n === `animation.truepiece.player.${name}`);
const head = (e) => e._equip.Head?.typeId;
const roaring = (e) => head(e) === "truepiece:seiryu_dragon_roar";
const calm = (e) => head(e) === "truepiece:seiryu_dragon_head";
const near = (a, b, tol) => Math.abs(a - b) <= tol;
const HOVER = 64 + 6;

const camsOf = (e) => e._cam.filter((c) => c.preset || c.at || c.clear);

const d = mkPlayer("Yamato", { x: 100.5, y: 64, z: 0.5 });
look(d, { x: 0, y: 0, z: 1 });
F.grantFruit(d, "seiryu");
F.setLevel(d, 80);
await tick(2);
const cap = new ItemStack("minecraft:golden_helmet", 1);
const shirt = new ItemStack("minecraft:leather_chestplate", 1);
d._equip.Head = cap;
d._equip.Chest = shirt;
let a0 = H.played.length;
const f0 = H.particles.length;
check("Dragon Form starts", F.cast(d, "seiryu_dragon") && F.formOf(d) === "dragon");
check("you become the dragon instead of riding one", !d._ridingOn && !H.defs["truepiece:seiryu"] &&
  !H.entities.some((e) => e._valid && e.typeId === "truepiece:seiryu"));
check("you wear the dragon, jaws open as it roars", roaring(d) && d._equip.Chest?.typeId === "truepiece:seiryu_dragon_body" &&
  !d._equip.Legs && !d._equip.Feet, [head(d), d._equip.Chest?.typeId]);
check("your own armour is kept", d._inv._s.includes(cap) && d._inv._s.includes(shirt));
const rose = giantPlays(d, "dragon_rise", a0);
check("you grow into the dragon at once", rose.length === 1 && rose[0][5] === "0" && rose[0][4] === undefined, rose);
check("a great storm rises with you", H.particles.slice(f0).some((x) => x.id === "truepiece:storm" && x.v["variable.radius"] === 6));
check("scales: Resistance II, Fire Resistance and Slow Falling", d.getEffect("resistance")?.amplifier === 1 &&
  !!d.getEffect("fire_resistance") && !!d.getEffect("slow_falling"));
check("dragon skills replace the base ones",
  slotOf(d, "dragon_bolo") >= 0 && slotOf(d, "dragon_rajin") >= 0 && slotOf(d, "dragon_twister") >= 0 && slotOf(d, "seiryu_bolo") < 0, items(d));
check("the hybrid toggle is hidden in dragon form", slotOf(d, "seiryu_hybrid") < 0 && F.cast(d, "seiryu_hybrid") === false);
await tick(31);
check("the camera pulls far back to show the whole dragon", camsOf(d).at(-1)?.preset === "truepiece:dragon_view", camsOf(d));
check("the dragon lifts you to its flying height", near(d._loc.y, HOVER, 1.2), d._loc.y);
const stance = giantPlays(d, "dragon", a0);
check("then holds its stance until the body comes off", stance.length === 1 && stance[0][5] === STOP, stance);
check("the roar shakes the camera", H.cmds.some(([id, c]) => id === d.id && /^camerashake add @s/.test(c)));
await tick(6);
check("the jaws close after the roar", calm(d), head(d));
await tick(80);
check("and it hovers there", near(d._loc.y, HOVER, 0.25), d._loc.y);

const speed = 0.75 * 1.08;
let z0 = d._loc.z;
steer(d, 1, 0);
await tick(30);
check("flying forward where you look", d._loc.z - z0 > speed * 20, d._loc.z - z0);
check("at the dragon's speed", near(d.getVelocity().z, speed, 0.02), d.getVelocity());
check("level flight keeps its height", near(d._loc.y, HOVER, 0.3), d._loc.y);
steer(d, 0, 1);
const x0 = d._loc.x;
await tick(20);
check("strafing to the left", d._loc.x - x0 > 4, d._loc.x - x0);
steer(d, 0, 0);
await tick(30);
check("letting go glides to a stop", Math.hypot(d.getVelocity().x, d.getVelocity().z) < 0.05, d.getVelocity());
await press(d, "Jump");
let y0 = d._loc.y;
await tick(20);
check("jump climbs", d._loc.y - y0 > 8, d._loc.y - y0);
await press(d, "Jump", "Released");
await tick(15);
const y1 = d._loc.y;
await tick(40);
check("letting go holds the new height", near(d._loc.y, y1, 0.3) && d._loc.y > HOVER + 8, [y1, d._loc.y]);
look(d, { x: 0, y: -0.7, z: 0.7 });
steer(d, 1, 0);
await tick(60);
check("diving where you look stops at the flying height", near(d._loc.y, HOVER, 0.6), d._loc.y);
steer(d, 0, 0);
look(d, { x: 0, y: 0, z: 1 });
d.isSneaking = true;
await tick(40);
check("sneaking dips lower", near(d._loc.y, 64 + 4.6, 0.5), d._loc.y);
d.isSneaking = false;
await tick(80);
check("and the dragon rises back up", near(d._loc.y, HOVER, 0.4), d._loc.y);
const cx = Math.floor(d._loc.x);
const cz = Math.floor(d._loc.z);
for (let x = cx - 1; x <= cx + 1; x++) for (let z = cz - 1; z <= cz + 1; z++) setBlock(x, 74, z, "minecraft:stone");
await press(d, "Jump");
await tick(30);
check("a ceiling stops the climb", d._loc.y + 1.8 < 74, d._loc.y);
await press(d, "Jump", "Released");
H.blocks.clear();
await tick(60);
for (let x = cx - 2; x <= cx + 2; x++) for (let z = cz - 2; z <= cz + 2; z++) {
  setBlock(x, 64, z, "minecraft:water");
  setBlock(x, 65, z, "minecraft:water");
}
await tick(60);
check("it flies over water without touching it", F.formOf(d) === "dragon" && near(d._loc.y, 66 + 6, 0.6), d._loc.y);
H.blocks.clear();
await tick(60);

const late = mkPlayer("Kaido", { x: d._loc.x + 30, y: 64, z: d._loc.z });
await join(late);
a0 = H.played.length;
await tick(12);
const resent = giantPlays(d, "dragon", a0);
check("players who arrive later see the dragon too", resent.length === 1 && resent[0][4]?.join() === "Kaido" && resent[0][5] === STOP, resent);
late.remove();

const fallHp0 = hp(d);
d._lastHurt = -99;
d.applyDamage(8, { cause: "fall" });
await tick(1);
check("falls can't hurt the dragon", hp(d) === fallHp0);

look(d, { x: 0, y: -0.3, z: 1 });
const v = d.getViewDirection();
const vl = Math.hypot(v.x, v.y, v.z);
const sp0 = Math.atan2(0.3, 1) * 0.55;
const mouth = { x: d._loc.x, y: d._loc.y + 1.406 - Math.sin(sp0) * 5.1 - Math.cos(sp0) * 0.75, z: d._loc.z + Math.cos(sp0) * 5.1 - Math.sin(sp0) * 0.75 };
const seen = { x: d._loc.x + (v.x / vl) * 48, y: d._loc.y + 9 + (v.y / vl) * 48, z: d._loc.z + (v.z / vl) * 48 };
const gap = Math.hypot(seen.x - mouth.x, seen.y - mouth.y, seen.z - mouth.z);
const tgt = { x: mouth.x + ((seen.x - mouth.x) / gap) * 12, y: mouth.y + ((seen.y - mouth.y) / gap) * 12 - 1, z: mouth.z + ((seen.z - mouth.z) / gap) * 12 };
const target = spawn("minecraft:iron_golem", tgt);
target._physics = false;
const f1 = H.particles.length;
check("Full Power Bolo Breath casts", F.cast(d, "dragon_bolo"));
await tick(1);
check("the dragon opens its jaws", roaring(d), head(d));
const beam = H.particles.slice(f1).find((x) => x.id === "truepiece:beam");
check("the beam pours from the dragon's mouth", !!beam && Math.hypot(beam.l.x - mouth.x, beam.l.y - mouth.y, beam.l.z - mouth.z) < 0.6, [beam?.l, mouth]);
await tick(45);
check("the beam reaches far", target._dmg.length >= 2, target._dmg.length);
check("the jaws close again", calm(d), head(d));
target._valid && target.remove();

look(d, { x: 0, y: 0, z: 1 });
check("Kamaitachi Rajin casts", F.cast(d, "dragon_rajin"));
await tick(2);
const big = H.entities.filter((e) => e._valid && e.typeId === "truepiece:kaifu");
check("five giant blades", big.length === 5 && big.every((e) => e._eprops["truepiece:size"] === 2.2));
await tick(40);

const under = spawn("minecraft:iron_golem", { x: d._loc.x, y: 64, z: d._loc.z });
under._physics = false;
check("Dragon Twister casts", F.cast(d, "dragon_twister"));
await tick(2);
const storm = H.entities.find((e) => e._valid && e.typeId === "truepiece:tatsumaki");
check("a storm swirls under the dragon", !!storm && near(storm._loc.y, d._loc.y - 6, 0.7), [storm?._loc, d._loc]);
steer(d, 1, 0);
await tick(20);
steer(d, 0, 0);
check("the storm follows the dragon", near(storm._loc.z, d._loc.z, 1.5), [storm._loc.z, d._loc.z]);
await tick(30);
check("the storm hurts", under._dmg.length >= 2, under._dmg.length);
under._valid && under.remove();
await tick(60);

check("using the toggle again changes you back", F.cast(d, "seiryu_dragon") && F.formOf(d) === "");
await tick(2);
check("you are yourself again", d._equip.Head === cap && d._equip.Chest === shirt, [head(d), d._equip.Chest?.typeId]);
check("the camera comes back", camsOf(d).at(-1)?.clear === true, camsOf(d).at(-1));
check("the stance is cleared", H.played.slice(-4).some(([id, n, , k]) => id === d.id && k === GIANT && n === "animation.truepiece.player.clear"));
check("you float down safely", !!d.getEffect("slow_falling"));
check("dragon skills are put away", slotOf(d, "dragon_bolo") < 0 && slotOf(d, "seiryu_bolo") >= 0, items(d));
check("leaving starts the dragon cooldown", d._cds.truepiece_seiryu_dragon?.ticks === 400);
const fallHp = hp(d);
await tick(300);
check("no fall damage after the dragon", hp(d) === fallHp && d._ground, [fallHp, hp(d)]);
check("the floating stops once you land", !d.getEffect("slow_falling") && d.getEffect("resistance") === undefined);

await tick(150);
d._equip.Head = undefined;
d._equip.Chest = undefined;
d._inv._s = d._inv._s.map((x) => (x === cap || x === shirt ? undefined : x));
check("Dragon Form for a long flight", F.cast(d, "seiryu_dragon"));
await tick(40);
d.teleport({ x: d._loc.x, y: 150, z: d._loc.z });
await tick(2);
F.cast(d, "seiryu_dragon");
const highHp = hp(d);
let landedAt = 0;
for (let i = 0; i < 3000 && !landedAt; i++) {
  await tick(1);
  if (d._ground) landedAt = i;
}
check("even from high up you land safely", landedAt > 0 && hp(d) === highHp && d._loc.y === 64, [landedAt, highHp, hp(d), d._loc.y]);

await tick(400);
C.setSetting("dragon_time", 30);
C.setSetting("dragon_speed", 2);
F.setLevel(d, 100);
check("Dragon Form again", F.cast(d, "seiryu_dragon"));
await tick(40);
steer(d, 1, 0);
await tick(40);
steer(d, 0, 0);
check("the speed setting and mastery speed up the flight", near(d.getVelocity().z, 0.75 * 2 * 1.16, 0.03), d.getVelocity());
await tick(260);
check("a countdown is shown", d._bars.some((b) => /Dragon Form §7· \d+s/.test(b)));
await tick(320);
check("the time limit ends the form", F.formOf(d) === "" && !head(d) && /fades/.test(d._bars.join("|")));
C.setSetting("dragon_time", 120);
C.setSetting("dragon_speed", 1);

await tick(400);
F.cast(d, "seiryu_dragon");
await join(d);
await tick(12);
check("rejoining ends the dragon form", F.formOf(d) === "" && !head(d) && !d._equip.Chest);
check("and gives the camera back", camsOf(d).at(-1)?.clear === true, camsOf(d).at(-1));

await tick(400);
F.cast(d, "seiryu_dragon");
await tick(4);
const cow = spawn("minecraft:cow", { x: d._loc.x, y: 64, z: d._loc.z });
d._ridingOn = cow;
await tick(12);
check("riding something ends the dragon form", F.formOf(d) === "" && !head(d));
await tick(400);
check("you can't become a dragon while riding", F.cast(d, "seiryu_dragon") === false && /Dismount first/.test(lastBar(d)));
d._ridingOn = undefined;
cow.remove();

const fxLeft = H.dim().spawnEntity("truepiece:kaifu", { x: 200, y: 70, z: 0 });
await tick(40);
check("stray effect models are swept away", !fxLeft._valid);

await tick(10);
F.cast(d, "seiryu_dragon");
await tick(4);
await kill(d);
await tick(2);
check("dying ends the dragon form", F.formOf(d) === "" && !head(d));
check("death gives the camera back", camsOf(d).at(-1)?.clear === true, camsOf(d).at(-1));
await respawn(d);
await tick(12);
check("respawned with base skills", slotOf(d, "seiryu_bolo") >= 0 && slotOf(d, "dragon_bolo") < 0, items(d));
check("messages are friendly", !/undefined|NaN|\[object/.test(msgs(d) + d._bars.join("|") + msgs(p) + p._bars.join("|")));

done();
