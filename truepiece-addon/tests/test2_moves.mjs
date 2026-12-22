import { H, boot, check, choose, dmgFrom, done, hold, hp, items, lastBar, look, mkPlayer, press, setBlock, shown, slotOf, spawn, tick, use, world } from "./harness.mjs";
import { GameMode } from "@minecraft/server";

await boot();
const F = await import("./fruits.mjs");
const C = await import("./core.mjs");

const p = mkPlayer("Kaido", { x: 0.5, y: 64, z: 0.5 });
look(p, { x: 0, y: 0, z: 1 });
F.grantFruit(p, "seiryu");
F.setLevel(p, 30);
await tick(2);
const pow = F.power(p);
const fresh = () => H.entities.filter((e) => e._valid && e.typeId !== "minecraft:player").forEach((e) => e.remove());
const cd = (id) => p._cds[`truepiece_${id}`]?.ticks;

const front = spawn("minecraft:zombie", { x: 0.5, y: 64, z: 4.5 });
const behind = spawn("minecraft:zombie", { x: 0.5, y: 64, z: -4.5 });
const hidden = spawn("minecraft:zombie", { x: 3.5, y: 64, z: 6.5 });
for (let y = 64; y < 68; y++) for (let x = 2; x < 6; x++) setBlock(x, y, 5, "minecraft:stone");
look(p, { x: 0.35, y: -0.1, z: 1 });
check("Bolo Breath casts", (await use(p, "truepiece:seiryu_bolo")) === "used");
look(p, { x: 0, y: -0.1, z: 1 });
await tick(30);
check("Bolo Breath burns what is in front", hp(front) <= 20 - 15 * pow + 0.01 && front._fire === 4, [hp(front), front._fire]);
check("Bolo Breath lands all three hits", front._dmg.length === 3, front._dmg.length);
check("Bolo Breath misses what is behind", hp(behind) === 20);
check("Bolo Breath doesn't go through walls", hp(hidden) === 20, hp(hidden));
check("Bolo Breath goes on cooldown", cd("seiryu_bolo") === 120, cd("seiryu_bolo"));
check("a skill on cooldown is blocked by the item", (await use(p, "truepiece:seiryu_bolo")) === "cooling");
p._cds = {};
check("the script keeps its own cooldown too", F.cast(p, "seiryu_bolo") === false && /ready in/.test(lastBar(p)), lastBar(p));
await tick(100);
check("after the cooldown it casts again", F.cast(p, "seiryu_bolo") === true);
await tick(30);
fresh();
H.blocks.clear();

const near = spawn("minecraft:zombie", { x: 0.5, y: 64, z: 8.5 });
const far = spawn("minecraft:zombie", { x: 0.5, y: 64, z: 20.5 });
const out = spawn("minecraft:zombie", { x: 0.5, y: 64, z: 40.5 });
look(p, { x: 0, y: 0, z: 1 });
check("Kaifu casts", F.cast(p, "seiryu_kaifu"));
await tick(2);
check("Kaifu sends three wind blades", H.entities.filter((e) => e._valid && e.typeId === "truepiece:kaifu").length === 3);
await tick(30);
check("Kaifu cuts every foe in its path once", near._dmg.length === 1 && far._dmg.length === 1, [near._dmg.length, far._dmg.length]);
check("Kaifu stops at its range", out._dmg.length === 0);
check("the blades vanish afterwards", H.entities.filter((e) => e._valid && e.typeId === "truepiece:kaifu").length === 0);
check("Kaifu knocks foes back", near._kb.length >= 1 && near._kb[0].z > 0);
fresh();

for (let y = 64; y < 70; y++) for (let x = -3; x < 4; x++) setBlock(x, y, 10, "minecraft:stone");
const walled = spawn("minecraft:zombie", { x: 0.5, y: 64, z: 14.5 });
p._cds = {};
await tick(120);
F.cast(p, "seiryu_kaifu");
await tick(40);
check("Kaifu blades stop at walls", walled._dmg.length === 0);
check("a blade that hits a wall is cleaned up", H.entities.filter((e) => e._valid && e.typeId === "truepiece:kaifu").length === 0);
H.blocks.clear();
fresh();

check("Flame Clouds casts", F.cast(p, "seiryu_clouds"));
await tick(1);
check("Flame Clouds lifts you and slows your fall", p._vel.y > 0.3 && !!p.getEffect("slow_falling"), [p._vel.y]);
await tick(6);
const y0 = p._loc.y;
await press(p, "Jump");
check("jumping in mid-air steps on a cloud", p._vel.y > 0.5 && /5 steps left/.test(lastBar(p)), [p._vel.y, lastBar(p)]);
for (let i = 0; i < 5; i++) {
  await tick(3);
  await press(p, "Jump");
}
await tick(3);
const y1 = p._loc.y;
const v1 = p._vel.y;
await press(p, "Jump");
check("only six cloud steps", /0 steps left/.test(p._bars.filter((b) => /steps left/.test(b)).pop()) && p._vel.y === v1, [p._bars.slice(-3), v1, p._vel.y]);
check("the steps climb", y1 > y0 + 2, [y0, y1]);
const hp0 = hp(p);
p._effects = {};
await tick(200);
check("you land without fall damage", hp(p) === hp0 && p._ground, [hp0, hp(p), p._loc.y]);
await press(p, "Jump");
check("cloud steps end with the skill", !/steps left/.test(lastBar(p)) || p._ground);

p._loc = { x: 0.5, y: 64, z: 0.5 };
p._vel = { x: 0, y: 0, z: 0 };
const ahead = spawn("minecraft:zombie", { x: 0.5, y: 64, z: 3.5 });
const side = spawn("minecraft:zombie", { x: 3.6, y: 64, z: 3.5 });
look(p, { x: 0, y: 0, z: 1 });
check("Thunder Bagua casts", F.cast(p, "seiryu_thunder"));
await tick(14);
check("Thunder Bagua dashes forward", p._loc.z > 1.5, p._loc.z);
check("Thunder Bagua smashes foes ahead", ahead._dmg.length === 1 && Math.abs(ahead._dmg[0].applied - 12 * pow) < 0.01, ahead._dmg);
check("the thunderclap reaches nearby foes", side._dmg.length === 1);
fresh();

p._loc = { x: 0.5, y: 64, z: 0.5 };
p._vel = { x: 0, y: 0, z: 0 };
look(p, { x: 0, y: -0.25, z: 1 });
const caught = spawn("minecraft:iron_golem", { x: 0.5, y: 64, z: 7.5 });
const z0 = caught._loc.z;
check("Tatsumaki casts", F.cast(p, "seiryu_tatsumaki"));
await tick(2);
const tor = H.entities.find((e) => e._valid && e.typeId === "truepiece:tatsumaki");
check("Tatsumaki raises a tornado where you look", !!tor && Math.abs(tor._loc.y - 64) < 0.2 && tor._loc.z > 4, tor && tor._loc);
check("the tornado has its size set", tor?._eprops["truepiece:size"] === 1);
await tick(50);
check("the tornado pulls and lifts", caught._kb.length > 10 && caught._kb.some((k) => k.v > 0.1));
check("the tornado hurts every half second", caught._dmg.length >= 4, caught._dmg.length);
await tick(60);
check("the tornado ends and flings", !tor._valid && caught._kb[caught._kb.length - 1].v === 0.9, caught._kb.slice(-1));
check("the final fling hits hard", caught._dmg[caught._dmg.length - 1]?.applied >= 6 * pow - 0.01, caught._dmg.slice(-2));
fresh();

const low = mkPlayer("Rookie", { x: 300, y: 64, z: 300 });
F.grantFruit(low, "seiryu");
await tick(2);
check("a locked skill says when it unlocks", F.cast(low, "seiryu_clouds") === false && /Unlocks at mastery 10/.test(lastBar(low)), lastBar(low));
check("a toggle above your mastery is refused", F.cast(low, "seiryu_dragon") === false);

const thief = mkPlayer("Thief", { x: 310, y: 64, z: 300 });
hold(thief, "truepiece:seiryu_bolo", 0);
await use(thief, "truepiece:seiryu_bolo");
check("someone else's skill item doesn't work", /isn't yours/.test(lastBar(thief)));
check("and is taken away", items(thief).length === 0, items(thief));

for (const y of [64, 65]) setBlock(300, y, 300, "minecraft:water");
low._water = true;
check("the sea blocks your skills", F.cast(low, "seiryu_bolo") === false && /sea drains/.test(lastBar(low)), lastBar(low));
await tick(10);
check("the sea weakens you", !!low.getEffect("slowness") && !!low.getEffect("weakness") && !!low.getEffect("mining_fatigue"));
check("and you sink", low._kb.some((k) => k.v < 0));
check("with a warning once", low._bars.filter((b) => /can't swim/.test(b)).length === 1);
C.setSetting("sea_weakness", false);
check("the sea setting can be switched off", F.cast(low, "seiryu_bolo") === true);
C.setSetting("sea_weakness", true);
low._water = false;
H.blocks.clear();
await tick(30);

const other = mkPlayer("Luffy", { x: 0.5, y: 64, z: 3.5 });
p._loc = { x: 0.5, y: 64, z: 0.5 };
p._vel = { x: 0, y: 0, z: 0 };
look(p, { x: 0, y: -0.1, z: 1 });
p._cds = {};
await tick(200);
F.cast(p, "seiryu_bolo");
await tick(30);
check("fruit moves hurt players weaker", Math.abs(dmgFrom(other, p) - 15 * pow * C.setting("pvp_mult")) < 0.05, dmgFrom(other, p));
other._dmg = [];
other._hp = 20;
C.setSetting("fruit_pvp", false);
await tick(130);
F.cast(p, "seiryu_bolo");
await tick(30);
check("the fruit PvP setting protects players", other._dmg.length === 0);
C.setSetting("fruit_pvp", true);
world.gameRules.pvp = false;
await tick(130);
F.cast(p, "seiryu_bolo");
await tick(30);
check("the pvp game rule protects players", other._dmg.length === 0);
world.gameRules.pvp = true;
other.setGameMode(GameMode.Creative);
await tick(130);
F.cast(p, "seiryu_bolo");
await tick(30);
check("creative players are never hit", other._dmg.length === 0);
other.remove();

const pet = spawn("minecraft:wolf", { x: 0.5, y: 64, z: 3.5 });
pet._tamedTo = p.id;
await tick(130);
F.cast(p, "seiryu_bolo");
await tick(30);
check("your own pets are spared", pet._dmg.length === 0);
pet.remove();

const n = shown.length;
p.isSneaking = true;
choose(/^Skill Book/);
hold(p, "truepiece:seiryu_kaifu", 1);
await use(p, "truepiece:seiryu_kaifu");
await tick(3);
check("sneak + use opens the Logbook instead of casting", shown.length === n + 2 && shown[n].form._title === "TruePiece Logbook");
check("the Logbook shows your mastery", /Mastery/.test(shown[n].form._body) && /Uo Uo no Mi/.test(shown[n].form._body));
const book = shown[n + 1].form;
check("the Skill Book shows each skill and when it unlocks", book._title === "Skill Book" && book.buttons.some((b) => /^Kaifu\n/.test(b.text))
  && book.buttons.some((b) => /^Hybrid Form\n§8Unlocks at mastery 40/.test(b.text)), book.buttons.map((b) => b.text));
p.isSneaking = false;

check("particles get their variables", H.particles.every((x) => Object.values(x.v).every(Number.isFinite)));
check("effects are spawned", H.particles.length > 50 && H.sounds.length > 10);

done();
