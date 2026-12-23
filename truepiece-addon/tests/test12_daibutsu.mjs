import { H, boot, check, done, eat, hold, items, join, kill, lastBar, look, mkPlayer, msgs, respawn, setBlock, slotOf, spawn, tick, hp } from "./harness.mjs";
import { ItemStack, system } from "@minecraft/server";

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
const clears = (e) => H.played.filter(([id, n, , k]) => id === e.id && n === "animation.truepiece.player.clear" && k === "truepiece_form").length;
const shook = (e, from) => H.cmds.slice(from).some(([id, c]) => id === e.id && /^camerashake add @s/.test(c));
const live = (typeId) => H.entities.filter((e) => e._valid && e.typeId === typeId);
const hitsOn = (e, p) => e._dmg.filter((d) => d.by === p.id);
const ORIGIN = { x: 1200.5, y: 64, z: 0.5 };
const at = (dx, dz) => ({ x: ORIGIN.x + dx, y: 64, z: ORIGIN.z + dz });
const BX = Math.floor(ORIGIN.x);
const around = (r, n = 4) => Array.from({ length: n }, (_, i) => {
  const a = (i * 2 * Math.PI) / n;
  return still("minecraft:iron_golem", at(r * Math.sin(a), r * Math.cos(a)));
});

check("the Great Buddha's time is a server setting", C.setting("buddha_time") === 60 && C.SETTINGS.buddha_time.max === 300 &&
  C.SETTINGS.buddha_time.min === 0);

const p = mkPlayer("Sengoku", { ...ORIGIN });
look(p, { x: 0, y: 0, z: 1 });
await join(p);
await tick(12);
hold(p, "truepiece:fruit_daibutsu", 4);
let f0 = H.particles.length;
let s0 = H.sounds.length;
check("the Daibutsu fruit can be eaten", (await eat(p, "truepiece:fruit_daibutsu")) === "eaten");
check("its power is granted", F.fruitOf(p) === "daibutsu" && F.levelOf(p) === 1 && F.formOf(p) === "");
check("the fruit is named", /Hito Hito no Mi, Model: Daibutsu/.test(msgs(p)) && /Mythical Zoan/.test(msgs(p)), msgs(p));
check("a bell rings and gold motes rise", heard("block.bell.hit", s0) >= 1 && fxSince("truepiece:pulse", f0).length >= 1);
check("level 1 skills are on the hotbar", slotOf(p, "dai_palm") >= 0 && slotOf(p, "dai_clap") >= 0, items(p));
check("locked skills stay hidden", ["dai_drop", "dai_wave", "dai_lotus", "dai_golden", "dai_great"].every((id) => slotOf(p, id) < 0), items(p));
check("locked skills say when they unlock", F.cast(p, "dai_great") === false && /Unlocks at mastery 70/.test(lastBar(p)), lastBar(p));
check("form skills stay hidden outside their forms",
  ["golden_palm", "golden_barrage", "golden_roar", "great_palm", "great_clap", "great_press"].every((id) => slotOf(p, id) < 0));

let pow = F.power(p);
let front = still("minecraft:iron_golem", at(0, 5));
let back = still("minecraft:iron_golem", at(0, -5));
let far = still("minecraft:iron_golem", at(0, 11));
f0 = H.particles.length;
s0 = H.sounds.length;
check("Shockwave Palm casts", F.cast(p, "dai_palm"));
check("it plays the palm thrust", plays(p, "dai_palm") === 1 && ctl(p, "dai_palm") === "truepiece_form");
check("Shockwave Palm recharges in 5s", p._cds.truepiece_dai_palm?.ticks === 100, p._cds.truepiece_dai_palm);
await tick(2);
check("nothing is hit during the wind-up", hitsOn(front, p).length === 0);
await tick(4);
check("the shockwave hits the foe in front", hitsOn(front, p).length === 1 && near(hitsOn(front, p)[0].amount, 8 * pow), front._dmg);
check("and hurls it back", front._kb[0]?.z > 0 && near(front._kb[0]?.x, 0) && near(front._kb[0]?.v, 0.4), front._kb);
check("it misses what is behind or out of reach", hitsOn(back, p).length === 0 && hitsOn(far, p).length === 0);
let ring = live("truepiece:shockwave");
check("an upright shockwave ring flies out", ring.length === 1 && near(ring[0]._eprops["truepiece:pitch"], 90) &&
  near(ring[0]._eprops["truepiece:size"], 0.9) && ring[0].location.z > ORIGIN.z + 1.5, ring.map((r) => [r._eprops, r.location]));
check("with golden streaks and a bell", fxSince("truepiece:goldshock", f0).length === 1 && heard("block.bell.hit", s0) === 1);
await tick(16);
check("the ring fades away", live("truepiece:shockwave").length === 0);
clear(front, back, far);

let golems = around(5);
let distant = still("minecraft:iron_golem", at(9, 0));
f0 = H.particles.length;
check("Temple Clap casts", F.cast(p, "dai_clap") && plays(p, "dai_clap") === 1);
await tick(4);
check("the hands haven't met yet", golems.every((g) => g._dmg.length === 0));
await tick(4);
check("the clap rings out all around", golems.every((g) => hitsOn(g, p).length === 1 && near(hitsOn(g, p)[0].amount, 6 * pow)), golems.map((g) => g._dmg));
check("pushing every foe outward", golems.every((g) => g._kb[0].x * (g._loc.x - ORIGIN.x) + g._kb[0].z * (g._loc.z - ORIGIN.z) > 0));
check("but only within 6 blocks", hitsOn(distant, p).length === 0);
ring = live("truepiece:shockwave");
check("a flat ring spreads on the ground", ring.length === 1 && near(ring[0]._eprops["truepiece:pitch"], 0) && ring[0].location.y < 64.5,
  ring.map((r) => [r._eprops, r.location]));
check("with a golden ripple", fxSince("truepiece:goldring", f0).length === 1);
check("Temple Clap recharges in 10s", p._cds.truepiece_dai_clap?.ticks === 200);
clear(...golems, distant);
await tick(20);

F.setLevel(p, 10);
await tick(2);
home(p, { ...ORIGIN });
check("Heaven's Descent unlocks at mastery 10", slotOf(p, "dai_drop") >= 0, items(p));
const hp0 = hp(p);
const landing = still("minecraft:iron_golem", at(0, 4));
const away = still("minecraft:iron_golem", at(0, 15));
pow = F.power(p);
check("Heaven's Descent casts", F.cast(p, "dai_drop") && plays(p, "dai_rise") === 1);
let peak = p._loc.y;
for (let i = 0; i < 60 && (i < 4 || !p._ground); i++) {
  await tick(1);
  peak = Math.max(peak, p._loc.y);
}
check("you leap into the air", peak > 65.5, peak);
check("and come down in a slam", plays(p, "dai_slam") >= 1);
await tick(2);
check("landing sends out a golden shockwave", hitsOn(landing, p).length === 1 && near(hitsOn(landing, p)[0].amount, 10 * pow), landing._dmg);
check("that reaches 7 blocks and no further", hitsOn(away, p).length === 0);
check("you take no fall damage", hp(p) === hp0, [hp0, hp(p)]);
clear(landing, away);

F.setLevel(p, 20);
await tick(30);
home(p, { ...ORIGIN });
const g1 = still("minecraft:iron_golem", at(0, 6));
const g2 = still("minecraft:iron_golem", at(0, 16));
const g3 = still("minecraft:iron_golem", at(0, 24));
pow = F.power(p);
f0 = H.particles.length;
check("Rolling Shockwave casts", F.cast(p, "dai_wave") && plays(p, "dai_wave") === 1);
await tick(12);
check("the wave rolls out along the ground", hitsOn(g1, p).length === 1 && near(hitsOn(g1, p)[0].amount, 8 * pow) && hitsOn(g2, p).length === 0,
  [g1._dmg, g2._dmg]);
check("and throws foes up", near(g1._kb[0]?.v, 1.05), g1._kb);
await tick(18);
check("it rolls on to 18 blocks", hitsOn(g2, p).length === 1 && hitsOn(g1, p).length === 1, g2._dmg);
check("but no further", hitsOn(g3, p).length === 0);
check("it ripples and kicks up dust", fxSince("truepiece:goldring", f0).length >= 5 && fxSince("truepiece:dust", f0).length >= 5);
clear(g1, g2, g3);
F.resetCooldowns(p);
setBlock(BX, 64, 9, "minecraft:stone");
setBlock(BX, 65, 9, "minecraft:stone");
const shielded = still("minecraft:iron_golem", at(0, 12));
check("Rolling Shockwave again", F.cast(p, "dai_wave"));
await tick(30);
check("a wall stops the wave", hitsOn(shielded, p).length === 0);
H.blocks.clear();
clear(shielded);

F.setLevel(p, 30);
await tick(2);
home(p, { ...ORIGIN });
p._ground = false;
check("Lotus Meditation needs the ground", F.cast(p, "dai_lotus") === false && /solid ground/.test(lastBar(p)) &&
  F.cooldownLeft(p, "dai_lotus") === 0, lastBar(p));
p._ground = true;
const pest = still("minecraft:zombie", at(1.5, 1.5));
s0 = H.sounds.length;
check("Lotus Meditation casts", F.cast(p, "dai_lotus"));
let lotus = live("truepiece:lotus");
check("you sit on a blooming lotus", lotus.length === 1 && near(lotus[0]._eprops["truepiece:size"], 1.3) && plays(p, "dai_lotus") === 1 &&
  ctl(p, "dai_lotus") === "truepiece_form", lotus.map((l) => l._eprops));
check("and heal while you meditate", p.getEffect("regeneration")?.amplifier === 1 && p.getEffect("resistance")?.amplifier === 1);
check("a beacon hums", heard("beacon.activate", s0) >= 1);
await tick(12);
check("foes nearby are pushed away", pest._kb.length >= 1 && pest._kb[0].x > 0 && pest._kb[0].z > 0 && pest._dmg.length === 0, [pest._kb, pest._dmg]);
const cleared = clears(p);
await tick(72);
check("after 4 seconds you stand up", live("truepiece:lotus").length === 0 && clears(p) === cleared + 1);
check("Lotus Meditation recharges in 35s", p._cds.truepiece_dai_lotus?.ticks === 700, p._cds.truepiece_dai_lotus);
F.resetCooldowns(p);
check("meditate again", F.cast(p, "dai_lotus") && live("truepiece:lotus").length === 1);
await tick(3);
home(p, at(2, 0));
await tick(2);
check("moving stands you up early", live("truepiece:lotus").length === 0 && !p.getEffect("regeneration") && !p.getEffect("resistance"));
F.resetCooldowns(p);
home(p, { ...ORIGIN });
check("and meditate once more", F.cast(p, "dai_lotus") && live("truepiece:lotus").length === 1);
await tick(3);
const kept = clears(p);
check("another skill can be cast from the lotus", F.cast(p, "dai_palm"));
check("it stands you up but keeps its own pose", live("truepiece:lotus").length === 0 && !p.getEffect("regeneration") && clears(p) === kept &&
  ctl(p, "dai_palm") === "truepiece_form");
await tick(10);
clear(pest);
home(p, { ...ORIGIN });

F.setLevel(p, 50);
await tick(2);
check("Golden Buddha unlocks at mastery 40", slotOf(p, "dai_golden") >= 0 && slotOf(p, "dai_great") < 0, items(p));
const helmet = new ItemStack("minecraft:diamond_helmet", 1);
const boots = new ItemStack("minecraft:iron_boots", 1);
p._equip.Head = helmet;
p._equip.Feet = boots;
const base = { palm: slotOf(p, "dai_palm"), clap: slotOf(p, "dai_clap"), drop: slotOf(p, "dai_drop") };
const pow0 = F.power(p);
s0 = H.sounds.length;
check("Golden Buddha starts", F.cast(p, "dai_golden") && F.formOf(p) === "golden");
check("you wear the Buddha's head and robe", p._equip.Head?.typeId === "truepiece:daibutsu_head" && p._equip.Chest?.typeId === "truepiece:daibutsu_body" &&
  !p._equip.Feet, [p._equip.Head?.typeId, p._equip.Chest?.typeId]);
check("your armour is kept", p._inv._s.includes(helmet) && p._inv._s.includes(boots));
check("you join your hands in prayer", plays(p, "golden") === 1 && heard("beacon.activate", s0) >= 1);
check("tougher and stronger", p.getEffect("resistance")?.amplifier === 1 && p.getEffect("strength")?.amplifier === 0);
check("and your skills hit harder", near(F.power(p), pow0 * 1.25), [pow0, F.power(p)]);
check("its skills take the base skills' slots",
  slotOf(p, "golden_palm") === base.palm && slotOf(p, "golden_barrage") === base.clap && slotOf(p, "golden_roar") === base.drop, items(p));
check("base skills can't be cast in the form", F.cast(p, "dai_wave") === false);
await tick(24);
check("the form opens with a golden ring", live("truepiece:shockwave").length >= 1 || fxSince("truepiece:goldring", f0).length >= 1);
await tick(20);

pow = F.power(p);
front = still("minecraft:iron_golem", at(0, 6.5));
f0 = H.particles.length;
check("Buddha Palm casts", F.cast(p, "golden_palm") && plays(p, "dai_twin") === 1);
await tick(7);
check("both palms blast far ahead", hitsOn(front, p).length === 1 && near(hitsOn(front, p)[0].amount, 13 * pow), front._dmg);
await tick(12);
check("then the blow echoes where it lands", hitsOn(front, p).length === 2 && near(hitsOn(front, p)[1].amount, 6 * pow), front._dmg);
check("ten ticks later, outside the hurt window", front._dmg[1].tick - front._dmg[0].tick >= 10, front._dmg.map((d) => d.tick));
check("Buddha Palm recharges in 6s", p._cds.truepiece_golden_palm?.ticks === 120);
clear(front);
await tick(10);

front = still("minecraft:iron_golem", at(0, 3));
check("Thousand Palms casts", F.cast(p, "golden_barrage") && plays(p, "dai_barrage") === 1);
const before = clears(p);
await tick(44);
const blows = hitsOn(front, p);
check("four palms strike", blows.length === 4 && blows.every((d) => near(d.amount, 5 * pow)), blows);
check("never faster than the hurt window", blows.every((d, i) => i === 0 || d.tick - blows[i - 1].tick === 10), blows.map((d) => d.tick));
check("then the flurry ends", clears(p) === before + 1);
clear(front);

const roared = still("minecraft:iron_golem", at(0, 9));
const beside = still("minecraft:iron_golem", at(9, 0));
s0 = H.sounds.length;
check("Lion's Roar casts", F.cast(p, "golden_roar") && plays(p, "dai_roar") === 1);
await tick(10);
check("the roar blasts the foe ahead", hitsOn(roared, p).length === 1 && near(hitsOn(roared, p)[0].amount, 9 * pow), roared._dmg);
check("leaving it slow and weak", roared.getEffect("slowness")?.amplifier === 1 && roared.getEffect("weakness")?.amplifier === 0);
check("not what stands beside you", hitsOn(beside, p).length === 0);
check("the roar is heard", heard("mob.ravager.roar", s0) === 1);
check("Lion's Roar recharges in 14s", p._cds.truepiece_golden_roar?.ticks === 280);
clear(roared, beside);

const greaves = new ItemStack("minecraft:chainmail_leggings", 1);
p._equip.Legs = greaves;
await tick(40);
check("armour won't fit under the robe", !p._equip.Legs && p._inv._s.includes(greaves) && /under the robe/.test(p._bars.join("|")));
for (let i = 0; i < 36; i++) if (p._inv.getItem(i) === greaves) p._inv.setItem(i, undefined);
check("Golden Buddha ends on toggle", F.cast(p, "dai_golden") && F.formOf(p) === "");
check("your armour comes back", p._equip.Head === helmet && p._equip.Feet === boots && !p._equip.Chest);
check("the golden buffs go", !p.getEffect("resistance") && !p.getEffect("strength"));
check("leaving starts a 5s cooldown", p._cds.truepiece_dai_golden?.ticks === 100, p._cds.truepiece_dai_golden);
check("base skills come back", slotOf(p, "dai_palm") === base.palm && slotOf(p, "dai_clap") === base.clap, items(p));
p._equip.Head = undefined;
p._equip.Feet = undefined;
for (let i = 0; i < 36; i++) if ([helmet, boots].includes(p._inv.getItem(i))) p._inv.setItem(i, undefined);
await tick(110);

const GIANT = "truepiece_giant";
const giantPlays = (e, name, from = 0) => H.played.slice(from).filter(([id, n, , k]) => id === e.id && k === GIANT &&
  n === `animation.truepiece.player.${name}`);
const rides = () => live("truepiece:great_buddha").length;
F.setLevel(p, 80);
await tick(2);
check("Great Buddha unlocks at mastery 70", slotOf(p, "dai_great") >= 0, items(p));
const cow = spawn("minecraft:cow", { ...ORIGIN });
p._ridingOn = cow;
check("you can't become the Great Buddha while riding", F.cast(p, "dai_great") === false && /Dismount first/.test(lastBar(p)));
p._ridingOn = undefined;
clear(cow);
setBlock(BX, 67, 0, "minecraft:stone");
check("the Great Buddha needs head room", F.cast(p, "dai_great") === false && /no room for the Great Buddha/.test(lastBar(p)), lastBar(p));
H.blocks.clear();
check("a refusal costs no cooldown", F.cooldownLeft(p, "dai_great") === 0);

const plate = new ItemStack("minecraft:iron_chestplate", 1);
const greaves2 = new ItemStack("minecraft:iron_leggings", 1);
p._equip.Chest = plate;
p._equip.Legs = greaves2;
const t0 = system.currentTick;
s0 = H.sounds.length;
f0 = H.particles.length;
let a0 = H.played.length;
check("Great Buddha starts", F.cast(p, "dai_great") && F.formOf(p) === "great");
check("you are transformed, not mounted", !p._ridingOn && rides() === 0 && !p.getEffect("invisibility"));
check("you wear the Great Buddha's head and body", p._equip.Head?.typeId === "truepiece:daibutsu_head" &&
  p._equip.Chest?.typeId === "truepiece:daibutsu_great" && !p._equip.Legs && !p._equip.Feet,
  [p._equip.Head?.typeId, p._equip.Chest?.typeId, p._equip.Legs?.typeId]);
check("your armour is kept", p._inv._s.includes(plate) && p._inv._s.includes(greaves2));
check("Resistance III and Strength II", p.getEffect("resistance")?.amplifier === 2 && p.getEffect("strength")?.amplifier === 1);
check("its skills take the base skills' slots",
  slotOf(p, "great_palm") === base.palm && slotOf(p, "great_clap") === base.clap && slotOf(p, "great_press") === base.drop, items(p));
check("Golden Buddha is hidden while you're giant", slotOf(p, "dai_golden") < 0 && slotOf(p, "dai_great") >= 0, items(p));
check("you don't grow before the body is on", giantPlays(p, "great_rise", a0).length === 0);
await tick(3);
const rose = giantPlays(p, "great_rise", a0);
check("then you grow into a giant", rose.length === 1 && rose[0][4] === undefined, rose);
check("the giant stops by itself once the body comes off",
  rose[0][5] === "!q.is_item_name_any('slot.armor.chest', 0, 'truepiece:daibutsu_great')", rose[0]);
check("praying as you rise", plays(p, "great_pray") === 1 && ctl(p, "great_pray") === "truepiece_form");
await tick(32);
check("a bell tolls", heard("block.bell.hit", s0) >= 1);
check("a golden ring spreads at full height", fxSince("truepiece:goldring", f0).length >= 2);
check("a countdown shows the time left", p._bars.some((b) => /Great Buddha §7· \d+s/.test(b)), p._bars.slice(-3));
check("players who saw you rise aren't sent it again", giantPlays(p, "great", a0).length === 0);
const late = mkPlayer("Garp", at(30, 30));
await join(late);
a0 = H.played.length;
await tick(12);
const shown = giantPlays(p, "great", a0);
check("a player who comes near sees you as a giant", shown.length === 1 && shown[0][4]?.length === 1 && shown[0][4][0] === "Garp", shown);
await tick(12);
check("only once", giantPlays(p, "great", a0).length === 1);
late._loc = at(400, 0);
await tick(12);
late._loc = at(20, 0);
a0 = H.played.length;
await tick(12);
check("and again when they come back", giantPlays(p, "great", a0).length === 1 && giantPlays(p, "great", a0)[0][4][0] === "Garp");
late._loc = at(600, 0);

pow = F.power(p);
check("the Great Buddha is strong", near(pow, 1.79 * 1.6), pow);
home(p, { ...ORIGIN });
front = still("minecraft:iron_golem", at(0, 12));
back = still("minecraft:iron_golem", at(0, -8));
f0 = H.particles.length;
let c0 = H.cmds.length;
check("Great Palm casts", F.cast(p, "great_palm") && plays(p, "great_palm") === 1 && ctl(p, "great_palm") === "truepiece_form");
await tick(4);
check("the palm is still drawing back", hitsOn(front, p).length === 0);
await tick(4);
check("the giant palm flattens what is ahead", hitsOn(front, p).length === 1 && near(hitsOn(front, p)[0].amount, 18 * pow), front._dmg);
check("hitting it only once", front._kb.length === 1, front._kb);
check("not what is behind", hitsOn(back, p).length === 0);
check("the shockwave starts at the giant's chest", fxSince("truepiece:goldshock", f0).some((x) => x.l.y > ORIGIN.y + 3),
  fxSince("truepiece:goldshock", f0).map((x) => x.l));
check("you feel it", shook(p, c0));
check("Great Palm recharges in 8s", p._cds.truepiece_great_palm?.ticks === 160);
clear(front, back);
await tick(10);

golems = around(12);
distant = still("minecraft:iron_golem", at(0, -17));
check("Heavenly Clap casts", F.cast(p, "great_clap") && plays(p, "great_clap") === 1);
await tick(7);
check("the hands are still apart", golems.every((g) => g._dmg.length === 0));
await tick(4);
check("the clap launches every foe within 14 blocks", golems.every((g) => hitsOn(g, p).length === 1 && near(hitsOn(g, p)[0].amount, 14 * pow) &&
  near(g._kb[0].v, 1.2)), golems.map((g) => g._dmg));
check("but not beyond", hitsOn(distant, p).length === 0);
check("Heavenly Clap recharges in 12s", p._cds.truepiece_great_clap?.ticks === 240);
clear(...golems, distant);
await tick(20);

home(p, { ...ORIGIN });
const near1 = still("minecraft:iron_golem", at(0, 6));
const mid1 = still("minecraft:iron_golem", at(0, 12));
const far1 = still("minecraft:iron_golem", at(0, 18));
const out1 = still("minecraft:iron_golem", at(0, 24));
check("Great Seal casts", F.cast(p, "great_press") && plays(p, "great_seal") === 1);
await tick(12);
check("the first ring catches what is close", hitsOn(near1, p).length === 1 && hitsOn(mid1, p).length === 0, [near1._dmg, mid1._dmg]);
await tick(10);
check("the second ring rolls further", hitsOn(mid1, p).length === 1 && hitsOn(far1, p).length === 0, [mid1._dmg, far1._dmg]);
await tick(10);
check("the third ring reaches 16 blocks", hitsOn(far1, p).length === 1 && hitsOn(out1, p).length === 0, [far1._dmg, out1._dmg]);
check("each foe is struck once", [near1, mid1, far1].every((g) => hitsOn(g, p).length === 1 && near(hitsOn(g, p)[0].amount, 12 * pow)));
check("the rings follow each other half a second apart", hitsOn(mid1, p)[0].tick - hitsOn(near1, p)[0].tick === 10 &&
  hitsOn(far1, p)[0].tick - hitsOn(mid1, p)[0].tick === 10);
check("Great Seal recharges in 14s", p._cds.truepiece_great_press?.ticks === 280);
clear(near1, mid1, far1, out1);
await tick(10);

s0 = H.sounds.length;
p._vel = { x: 0.2, y: 0, z: 0 };
p._ground = true;
p._physics = false;
await tick(20);
check("the ground shakes under your steps", heard("mob.ravager.step", s0) >= 1);
p._vel = { x: 0, y: 0, z: 0 };
p._physics = true;
home(p, { ...ORIGIN });
p._equip.Legs = greaves2;
for (let i = 0; i < 36; i++) if (p._inv.getItem(i) === greaves2) p._inv.setItem(i, undefined);
await tick(40);
check("armour won't fit the Great Buddha", !p._equip.Legs && p._inv._s.includes(greaves2) && /fit the Great Buddha/.test(p._bars.join("|")));

check("still the Great Buddha before the time runs out", F.formOf(p) === "great" && system.currentTick - t0 < 1180);
a0 = H.played.length;
for (let i = 0; i < 1300 && F.formOf(p) === "great"; i++) await tick(1);
const lasted = system.currentTick - t0;
check("the Great Buddha lasts 60 seconds", F.formOf(p) === "" && lasted >= 1200 && lasted <= 1212, lasted);
check("you shrink back to your own size", giantPlays(p, "clear", a0).length === 1);
check("you are yourself again", p._equip.Chest === plate && p._equip.Legs === greaves2 && !p._equip.Head &&
  !p._inv._s.some((s) => s && /daibutsu_/.test(s.typeId)), [p._equip.Chest?.typeId, items(p)]);
check("the giant's buffs go", !p.getEffect("resistance") && !p.getEffect("strength"));
check("it leaves you exhausted", p.getEffect("weakness")?.amplifier === 1 && p.getEffect("slowness")?.amplifier === 1);
check("and says so", /The Great Buddha fades/.test(p._bars.join("|")));
check("leaving starts a 60s cooldown", p._cds.truepiece_dai_great?.ticks === 1200, p._cds.truepiece_dai_great);
p._equip.Chest = undefined;
p._equip.Legs = undefined;
for (let i = 0; i < 36; i++) if ([plate, greaves2].includes(p._inv.getItem(i))) p._inv.setItem(i, undefined);

F.resetCooldowns(p);
p._effects = {};
check("Great Buddha again", F.cast(p, "dai_great") && F.formOf(p) === "great");
await tick(12);
const horse = spawn("minecraft:cow", { ...ORIGIN });
p._ridingOn = horse;
await tick(12);
check("riding something ends it", F.formOf(p) === "" && p.getEffect("weakness")?.amplifier === 1, F.formOf(p));
p._ridingOn = undefined;
clear(horse);

C.setSetting("buddha_time", 15);
F.resetCooldowns(p);
p._effects = {};
check("Great Buddha once again", F.cast(p, "dai_great") && F.formOf(p) === "great");
const t1 = system.currentTick;
for (let i = 0; i < 400 && F.formOf(p) === "great"; i++) await tick(1);
check("the time limit follows the setting", F.formOf(p) === "" && system.currentTick - t1 <= 312 && system.currentTick - t1 >= 300, system.currentTick - t1);
C.setSetting("buddha_time", 60);

F.resetCooldowns(p);
p._effects = {};
await tick(2);
check("Great Buddha once more", F.cast(p, "dai_great") && F.formOf(p) === "great");
await tick(5);
await kill(p);
await tick(2);
check("dying ends the form", F.formOf(p) === "");
await respawn(p);
await tick(5);
check("you come back as yourself", p._equip.Chest?.typeId !== "truepiece:daibutsu_great" && !p._ridingOn && rides() === 0 &&
  F.fruitOf(p) === "daibutsu");

F.resetCooldowns(p);
home(p, { ...ORIGIN });
check("Golden Buddha once more", F.cast(p, "dai_golden") && F.formOf(p) === "golden");
await kill(p);
await tick(2);
check("dying ends the golden form too", F.formOf(p) === "");
await respawn(p);
await tick(5);
check("and the robe is gone", p._equip.Head?.typeId !== "truepiece:daibutsu_head" && p._equip.Chest?.typeId !== "truepiece:daibutsu_body");
check("no form pieces are left in the inventory", !p._inv._s.some((s) => s && /daibutsu_/.test(s.typeId)), items(p));
check("no effect models are left behind", live("truepiece:shockwave").length === 0 && live("truepiece:lotus").length === 0);

done();
