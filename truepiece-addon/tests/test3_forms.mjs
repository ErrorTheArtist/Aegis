import { H, boot, check, dismount, done, items, join, kill, lastBar, look, mkPlayer, msgs, respawn, setBlock, slotOf, spawn, tick, use, hp } from "./harness.mjs";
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

const d = mkPlayer("Yamato", { x: 100.5, y: 64, z: 0.5 });
look(d, { x: 0, y: 0, z: 1 });
F.grantFruit(d, "seiryu");
F.setLevel(d, 80);
await tick(2);
check("Dragon Form starts", F.cast(d, "seiryu_dragon") && F.formOf(d) === "dragon");
const dragon = H.entities.find((e) => e._valid && e.typeId === "truepiece:seiryu");
check("a dragon appears and you ride it", !!dragon && d._ridingOn === dragon);
check("the dragon knows its owner", dragon.getDynamicProperty("tp:owner") === d.id);
check("the dragon starts small with its jaws open", dragon._eprops["truepiece:grow"] < 0.5 && dragon._eprops["truepiece:breath"] === true, dragon._eprops);
check("a great storm rises with it", H.particles.some((x) => x.id === "truepiece:storm" && x.v["variable.radius"] === 6));
await tick(40);
check("the dragon grows to full size", dragon._eprops["truepiece:grow"] === 1, dragon._eprops["truepiece:grow"]);
check("its jaws close after the roar", dragon._eprops["truepiece:breath"] === false);
check("the dragon's roar shakes the rider", H.cmds.some(([id, c]) => id === d.id && /^camerashake add @s/.test(c)));
check("dragon speed follows mastery and the setting", Math.abs(dragon._comps.flying.value - 0.07 * 1.08) < 1e-9, dragon._comps.flying.value);
check("dragon skills replace the base ones",
  slotOf(d, "dragon_bolo") >= 0 && slotOf(d, "dragon_rajin") >= 0 && slotOf(d, "dragon_twister") >= 0 && slotOf(d, "seiryu_bolo") < 0, items(d));
check("the hybrid toggle is hidden in dragon form", slotOf(d, "seiryu_hybrid") < 0 && F.cast(d, "seiryu_hybrid") === false);

dragon.teleport({ x: 100.5, y: 80, z: 0.5 });
await tick(1);
check("you fly with the dragon", d._loc.y > 80, d._loc.y);
look(d, { x: 0, y: -0.3, z: 1 });
const target = spawn("minecraft:iron_golem", { x: 100.5, y: 72, z: 31.7 });
target._physics = false;
check("Full Power Bolo Breath casts", F.cast(d, "dragon_bolo"));
await tick(1);
check("the dragon opens its jaws", dragon._eprops["truepiece:breath"] === true);
await tick(45);
check("the beam reaches far", target._dmg.length >= 2, target._dmg.length);
check("the jaws close again", dragon._eprops["truepiece:breath"] === false);
target._valid && target.remove();

look(d, { x: 0, y: 0, z: 1 });
check("Kamaitachi Rajin casts", F.cast(d, "dragon_rajin"));
await tick(2);
const big = H.entities.filter((e) => e._valid && e.typeId === "truepiece:kaifu");
check("five giant blades", big.length === 5 && big.every((e) => e._eprops["truepiece:size"] === 2.2));
await tick(40);

const under = spawn("minecraft:iron_golem", { x: 100.5, y: 73, z: 0.5 });
under._physics = false;
check("Dragon Twister casts", F.cast(d, "dragon_twister"));
await tick(2);
const storm = H.entities.find((e) => e._valid && e.typeId === "truepiece:tatsumaki");
check("a storm swirls under the dragon", !!storm && Math.abs(storm._loc.y - 73) < 0.01, storm?._loc);
dragon.teleport({ x: 104.5, y: 80, z: 0.5 });
await tick(2);
check("the storm follows the dragon", Math.abs(storm._loc.x - 104.5) < 0.01);
await tick(30);
check("the storm hurts", under._dmg.length >= 2);
under._valid && under.remove();

const zombie = spawn("minecraft:zombie", { x: 101, y: 80, z: 2 });
const before = hp(d);
d._lastHurt = -99;
const took = dragon.applyDamage(10, { cause: "entityAttack", damagingEntity: zombie });
await tick(2);
check("the dragon itself takes no damage", !took && dragon._hp === 1000);
check("the rider takes part of it", Math.abs(before - hp(d) - 6) < 0.01, [before, hp(d)]);
d._lastHurt = -99;
const mid = hp(d);
dragon.applyDamage(10, { cause: "entityAttack", damagingEntity: d });
await tick(2);
check("you can't hurt yourself through your dragon", hp(d) === mid);
dragon.applyDamage(10, { cause: "fall" });
await tick(2);
check("other damage doesn't reach you", hp(d) === mid);
zombie._valid && zombie.remove();

await tick(40);
check("the sweeper leaves a ridden dragon alone", dragon._valid);
await dismount(d);
check("leaving the dragon makes it vanish", !dragon._valid);
await tick(10);
check("dismounting ends the form", F.formOf(d) === "");
check("you float down safely", !!d.getEffect("slow_falling"));
check("dragon skills are put away", slotOf(d, "dragon_bolo") < 0 && slotOf(d, "seiryu_bolo") >= 0, items(d));
check("leaving starts the dragon cooldown", d._cds.truepiece_seiryu_dragon?.ticks === 400);
const fallHp = hp(d);
await tick(300);
check("no fall damage after the dragon", hp(d) === fallHp && d._ground, [fallHp, hp(d)]);

await tick(400);
check("Dragon Form for a long flight", F.cast(d, "seiryu_dragon"));
const high = H.entities.find((e) => e._valid && e.typeId === "truepiece:seiryu");
high.teleport({ x: 100.5, y: 150, z: 0.5 });
await tick(2);
await dismount(d);
const highHp = hp(d);
let landedAt = 0;
for (let i = 0; i < 3000 && !landedAt; i++) {
  await tick(1);
  if (d._ground) landedAt = i;
}
check("even from high up you land safely", landedAt > 0 && hp(d) === highHp && d._loc.y === 64, [landedAt, highHp, hp(d), d._loc.y]);
await tick(40);
check("the floating stops once you land", !d.getEffect("slow_falling"));

await tick(400);
C.setSetting("dragon_time", 30);
C.setSetting("dragon_speed", 2);
F.setLevel(d, 100);
check("Dragon Form again", F.cast(d, "seiryu_dragon"));
const dragon2 = H.entities.find((e) => e._valid && e.typeId === "truepiece:seiryu");
check("speed setting and mastery speed up the dragon", Math.abs(dragon2._comps.flying.value - 0.07 * 2 * 1.16) < 1e-9, dragon2._comps.flying.value);
await tick(300);
check("a countdown is shown", d._bars.some((b) => /Dragon Form §7· \d+s/.test(b)));
await tick(320);
check("the time limit ends the form", F.formOf(d) === "" && !dragon2._valid && /fades/.test(d._bars.join("|")));
C.setSetting("dragon_time", 120);
C.setSetting("dragon_speed", 1);

await tick(400);
F.cast(d, "seiryu_dragon");
const dragon3 = H.entities.find((e) => e._valid && e.typeId === "truepiece:seiryu");
await join(d);
await tick(12);
check("rejoining ends the dragon form", F.formOf(d) === "" && !dragon3._valid);

const stray = H.dim().spawnEntity("truepiece:seiryu", { x: 200, y: 70, z: 0 });
await tick(40);
check("stray dragons are swept away", !stray._valid);
const fxLeft = H.dim().spawnEntity("truepiece:kaifu", { x: 200, y: 70, z: 0 });
await tick(40);
check("stray effect models are swept away", !fxLeft._valid);

await tick(400);
const boat = spawn("minecraft:cow", { x: 100.5, y: 64, z: 0.5 });
d._ridingOn = boat;
check("you can't become a dragon while riding", F.cast(d, "seiryu_dragon") === false && /Dismount first/.test(lastBar(d)));
d._ridingOn = undefined;
H.noRoom = true;
check("no room for the dragon is handled", F.cast(d, "seiryu_dragon") === false && /no room/.test(lastBar(d)));
check("and the failed dragon is removed", !H.entities.some((e) => e._valid && e.typeId === "truepiece:seiryu"));
H.noRoom = false;

await tick(10);
F.cast(d, "seiryu_dragon");
await kill(d);
await tick(2);
check("dying ends the dragon form", F.formOf(d) === "" && !H.entities.some((e) => e._valid && e.typeId === "truepiece:seiryu"));
await respawn(d);
await tick(12);
check("respawned with base skills", slotOf(d, "seiryu_bolo") >= 0 && slotOf(d, "dragon_bolo") < 0, items(d));
check("messages are friendly", !/undefined|NaN|\[object/.test(msgs(d) + d._bars.join("|") + msgs(p) + p._bars.join("|")));

done();
