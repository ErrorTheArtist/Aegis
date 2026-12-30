import { answer, boot, buttonsOf, check, choose, done, fire, fireBefore, flush, H, items, join, look, mkPlayer, msgs, respawn, setBlock, spawn, system, tick } from "./harness.mjs";
import { ItemStack } from "@minecraft/server";

await boot();
const C = await import("./core.mjs");
const F = await import("./fruits.mjs");
const D = await import("./drops.mjs");
const A = await import("./admin.mjs");
const S = await import("./stats.mjs");
const KZ = await import("./kizaru.mjs");
const KD = await import("./kaido.mjs");
const KIT = await import("./kit.mjs");
C.setSetting("cutscenes", false);

const NETHER = "minecraft:nether";
const live = (typeId) => H.entities.filter((e) => e._valid && e.typeId === typeId);
const still = (at, dim) => {
  const e = spawn("minecraft:iron_golem", at, dim);
  e._physics = false;
  e._hp = e._max = 100000;
  return e;
};
const user = async (name, x, fruit, lv = 100) => {
  const p = mkPlayer(name, { x: x + 0.5, y: 64, z: 0.5 });
  look(p, { x: 0, y: 0, z: 1 });
  F.grantFruit(p, fruit);
  F.setLevel(p, lv);
  await tick(2);
  return p;
};
const portal = async (p) => {
  const from = p._dim;
  p._dim = from === NETHER ? "minecraft:overworld" : NETHER;
  await fire("w.playerDimensionChange", { player: p, fromDimension: H.dim(from), toDimension: H.dim(p._dim), fromLocation: p._loc, toLocation: p._loc });
};
const go = (p, id) => {
  if (F.cast(p, id) === false) throw new Error(`${p.name} can't cast ${id}: ${p._bars.at(-1)}`);
};
const hits = (e, p) => e._dmg.filter((d) => d.by === p.id).length;

const wind = await user("Whirl", 0, "seiryu");
const over = still({ x: 0.5, y: 64, z: 23 });
const under = still({ x: 0.5, y: 64, z: 23 }, NETHER);
go(wind, "seiryu_tatsumaki");
await tick(15);
const before = hits(over, wind);
await portal(wind);
await tick(40);
check("Tatsumaki keeps turning in the world it was cast in", before > 0 && hits(over, wind) > before, [before, hits(over, wind)]);
check("and hurts nobody in the caster's new one", hits(under, wind) === 0, under._dmg);
await tick(80);

const drake = await user("Drake", 100, "seiryu");
go(drake, "seiryu_dragon");
await tick(60);
go(drake, "dragon_twister");
await tick(10);
const storms = live("truepiece:tatsumaki").length;
const away = still({ x: 100.5, y: 66, z: 0.5 }, NETHER);
await portal(drake);
await tick(4);
check("the Dragon Twister ends when the dragon leaves its world", storms === 1 && live("truepiece:tatsumaki").length === 0 && hits(away, drake) === 0, [storms, away._dmg]);
F.endForm(drake, "toggle");
await tick(5);

const monk = await user("Monk", 200, "daibutsu");
const near = still({ x: 200.5, y: 64, z: 10 });
const far = still({ x: 200.5, y: 64, z: 10 }, NETHER);
go(monk, "dai_wave");
await tick(7);
await portal(monk);
await tick(24);
check("Rolling Shockwave stays in its world", hits(near, monk) === 1 && hits(far, monk) === 0, [near._dmg, far._dmg]);
await portal(monk);
go(monk, "dai_golden");
await tick(40);
const echo = still({ x: 200.5, y: 64, z: 7.5 });
const ghost = still({ x: 200.5, y: 64, z: 7.5 }, NETHER);
go(monk, "golden_palm");
await tick(7);
const palm = hits(echo, monk);
await portal(monk);
await tick(14);
check("so does the Buddha Palm's echo", palm === 1 && hits(echo, monk) === 2 && hits(ghost, monk) === 0, [palm, echo._dmg, ghost._dmg]);
await portal(monk);
F.endForm(monk, "toggle");
await tick(5);
go(monk, "dai_great");
await tick(50);
const last = still({ x: 200.5, y: 64, z: 14 }, NETHER);
go(monk, "great_press");
await tick(14);
await portal(monk);
await tick(24);
check("the Great Seal breaks when its Buddha leaves", F.formOf(monk) === "great" && hits(last, monk) === 0, last._dmg);
F.endForm(monk, "toggle");

const luffy = await user("Luffy", 300, "nika");
go(luffy, "nika_gear5");
await tick(50);
const cloud = still({ x: 300.5, y: 64, z: 12 }, NETHER);
go(luffy, "nika_thunder");
await tick(5);
const bolts = live("truepiece:thunder").length;
await portal(luffy);
await tick(2);
check("a bolt in hand is lost with the world it was grabbed in", bolts === 1 && !live("truepiece:thunder").length);
await tick(30);
check("and never strikes the new one", hits(cloud, luffy) === 0, cloud._dmg);
await portal(luffy);
F.endForm(luffy, "toggle");
await tick(5);
F.resetCooldowns(luffy);
const plain = F.power(luffy);
go(luffy, "nika_gear2");
await tick(2);
const pumped = F.power(luffy);
F.grantFruit(luffy, "hito");
F.setLevel(luffy, 100);
await tick(12);
check("Gear Second is gone with the fruit", pumped > plain * 1.2 && Math.abs(F.power(luffy) - plain) < 1e-9 && !luffy.getEffect("speed"), [plain, pumped, F.power(luffy)]);
go(luffy, "hito_rumble");
await tick(2);
const rumbled = F.power(luffy);
F.grantFruit(luffy, "nika");
F.setLevel(luffy, 100);
await tick(12);
check("so is the Rumble Ball", rumbled > plain * 1.1 && Math.abs(F.power(luffy) - plain) < 1e-9 && !luffy.getEffect("speed"), [plain, rumbled, F.power(luffy)]);

const law = await user("Law", 400, "hito");
const chopper = await user("Chopper", 402, "hito");
const mark = still({ x: 401.5, y: 64, z: 6 });
look(law, { x: 0.15, y: 0, z: 1 });
look(chopper, { x: -0.15, y: 0, z: 1 });
go(law, "hito_scope");
go(chopper, "hito_scope");
await tick(2);
const boosted = (p) => {
  mark._dmg = [];
  mark._lastHurt = -99;
  C.hurt(p, mark, 10);
  return mark._dmg[0]?.amount;
};
check("two doctors can mark the same foe", Math.abs(boosted(law) - 14) < 1e-6 && Math.abs(boosted(chopper) - 14) < 1e-6, [boosted(law), boosted(chopper)]);

const lamp = await user("Lamp", 500, "pika");
go(lamp, "pika_light");
await tick(40);
go(lamp, "light_sun");
await tick(12);
const suns = live("truepiece:sun").length;
await portal(lamp);
await tick(3);
check("a sun being raised goes out when its owner leaves", suns === 1 && !live("truepiece:sun").length, suns);
await portal(lamp);
F.endForm(lamp, "toggle");
await tick(5);
F.resetCooldowns(lamp);

for (let z = 5; z <= 14; z++) setBlock(500, 65, z, "minecraft:stone");
lamp._loc = { x: 500.5, y: 64, z: 0.5 };
look(lamp, { x: 0, y: 0, z: 1 });
go(lamp, "pika_kick");
check("Light Kick stops at a gap too low to stand in", lamp._loc.z < 5 && lamp._loc.z > 3, lamp._loc);
await tick(10);
for (let z = 5; z <= 14; z++) {
  setBlock(500, 65, z, "minecraft:air");
  setBlock(500, 64, z, "minecraft:stone");
}
F.resetCooldowns(lamp);
lamp._loc = { x: 500.5, y: 64, z: 0.5 };
go(lamp, "pika_kick");
check("and lands on top of a step, not in it", lamp._loc.y === 65 && lamp._loc.z > 9, lamp._loc);
await tick(10);

const rich = mkPlayer("Rich", { x: 600.5, y: 64, z: 0.5 });
for (let i = 0; i < 36; i++) rich._inv.setItem(i, new ItemStack("minecraft:dirt", 64));
D.spawnDrop(H.dim(), { x: 600.5, y: 64, z: 0.5 }, "truepiece:fruit_nika", 1);
const poor = mkPlayer("Poor", { x: 600.5, y: 64, z: 1 });
await tick(40);
check("a full inventory doesn't keep a drop from the next player", items(poor).includes("0:fruit_nika") && !live("truepiece:drop").length, items(poor));
F.grantFruit(rich, "hito");
await tick(2);
for (let i = 0; i < 36; i++) if (!rich._inv.getItem(i)) rich._inv.setItem(i, new ItemStack("minecraft:dirt", 64));
rich._loc = { x: 620.5, y: 64, z: 0.5 };
await fire("w.itemCompleteUse", { source: rich, itemStack: new ItemStack("truepiece:fruit_pika", 1), useDuration: 0 });
check("a second fruit is never lost, even with a full inventory", live("truepiece:drop").length === 1 && live("truepiece:drop")[0].getDynamicProperty("tp:item") === "truepiece:fruit_pika");
live("truepiece:drop").forEach((e) => e.remove());

const saber = mkPlayer("Saber", { x: 700.5, y: 64, z: 0.5 });
const crew = mkPlayer("Crew", { x: 704.5, y: 64, z: 0.5 });
await tick(2);
saber._inv.setItem(0, new ItemStack("truepiece:wado_ichimonji", 1));
saber.selectedSlotIndex = 0;
await tick(50);
const stances = (from) => H.played.slice(from).filter(([id, n]) => id === saber.id && n === "animation.truepiece.player.wado_stance");
let n = H.played.length;
await portal(saber);
await portal(crew);
await tick(45);
check("a friend sees the sword stance on the other side of a portal", stances(n).some(([, , , , to]) => !to || to.includes("Crew")), stances(n));
n = H.played.length;
await respawn(saber);
await tick(12);
check("and after the swordsman respawns", stances(n).some(([, , , , to]) => !to || to.includes("Crew")), stances(n));

const prey = mkPlayer("Prey", { x: 900.5, y: 64, z: 12.5 });
await tick(2);
for (const [make, castAs, skill, name] of [["truepiece:kizaru", KZ.castAs, "pika_jewels", "Kizaru"], ["truepiece:kaido", KD.castAs, "seiryu_bolo", "Kaido"]]) {
  prey._loc = { x: 900.5, y: 64, z: 12.5 };
  prey._hp = prey._max;
  const boss = prey.dimension.spawnEntity(make, { x: 900.5, y: 64, z: 0.5 });
  await tick(4);
  castAs(boss, skill, prey);
  await tick(3);
  const aimed = { ...KIT.aims.get(boss.id).dir };
  prey._dim = NETHER;
  prey._loc = { x: 860.5, y: 64, z: 0.5 };
  await tick(3);
  const now = KIT.aims.get(boss.id)?.dir;
  check(`${name} doesn't follow someone who left his world`, !!now && now.x > -0.3 && aimed.z > 0.8, [aimed, now]);
  boss.remove();
  prey._dim = "minecraft:overworld";
  await tick(45);
}

const op = mkPlayer("Admin", { x: 1000.5, y: 64, z: 0.5 });
op.playerPermissionLevel = 2;
op.commandPermissionLevel = 4;
for (const row of [/^Set level/, /^Set mastery/, /^Give a sword/]) {
  const q = await user("Quitter", 1010, "nika");
  choose(/^Players/, "Admin");
  choose(/^Quitter\n/, "Admin");
  answer((form) => {
    q._valid = false;
    return { selection: buttonsOf(form).find((b) => row.test(b.text)).i };
  }, "Admin");
  choose(/^Back/, "Admin");
  choose(/^Close|^Back/, "Admin");
  const from = op._msgs.length;
  await A.openAdmin(op);
  check(`an admin is told when the player left: ${row.source.slice(1)}`, op._msgs.slice(from).some((m) => /left the game/.test(m)), op._msgs.slice(from));
}

C.setSetting("energy_cost", 1);
const quick = await user("Quick", 1100, "pika");
await tick(110);
const full = S.energyOf(quick);
go(quick, "pika_beam");
await tick(1);
const spent = S.energyOf(quick);
fireBefore("wb.playerLeave", { player: quick });
check("leaving right after a skill keeps its cost", spent < full - 5 && Math.abs(quick.getDynamicProperty("tp:en") - spent) < 0.2, [full, spent, quick.getDynamicProperty("tp:en")]);
C.setSetting("energy_cost", 0);

const book = new Map([["old", 5], ["new", system.currentTick + 5000]]);
C.prune(book, (until, now) => now >= until);
await tick(1200);
check("what has run out is cleared from memory", book.size === 1 && book.has("new"), [...book]);

C.setSetting("dragon_time", 0);
const long = await user("Long", 2000, "seiryu");
long._props["tp:dragon_view"] = 1;
go(long, "seiryu_dragon");
await tick(60);
const runner = system._intervals[0];
for (let i = 0; i < 73000; i++) runner.f();
long._cam.length = 0;
long._kb.length = 0;
await tick(3);
check("a dragon without a time limit still flies after an hour", F.formOf(long) === "dragon" && long._kb.length >= 3, long._kb.length);
check("and its backup camera still follows", long._cam.filter((c) => c.at).length >= 3, long._cam.length);

done();
