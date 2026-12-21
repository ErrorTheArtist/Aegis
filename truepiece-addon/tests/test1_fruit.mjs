import { H, boot, check, done, eat, hold, items, join, mkPlayer, msgs, respawn, slotOf, tick, use, kill, spawn, system } from "./harness.mjs";
import { ItemStack, ItemLockMode } from "@minecraft/server";

await boot();
const F = await import("./fruits.mjs");
const C = await import("./core.mjs");

const a = mkPlayer("Ace");
await join(a);
await tick(12);
check("a new player has no skills", items(a).length === 0, items(a));

hold(a, "truepiece:fruit_seiryu", 4);
check("eating the fruit works", (await eat(a, "truepiece:fruit_seiryu")) === "eaten");
check("the fruit is gone from the hand", !a._inv.getItem(4));
check("the power is granted", F.fruitOf(a) === "seiryu" && F.levelOf(a) === 1 && F.formOf(a) === "");
check("level 1 skills are on the hotbar", slotOf(a, "seiryu_bolo") === 0 && slotOf(a, "seiryu_kaifu") === 1, items(a));
check("locked skills stay hidden", slotOf(a, "seiryu_clouds") < 0 && slotOf(a, "seiryu_hybrid") < 0 && slotOf(a, "seiryu_dragon") < 0);
const bolo = a._inv.getItem(0);
check("skill items are locked to the inventory and kept on death", bolo.lockMode === ItemLockMode.inventory && bolo.keepOnDeath === true);
check("the player is told", /You ate the/.test(msgs(a)) && /Sneak and use any skill/.test(msgs(a)));

a._inv.setItem(6, new ItemStack("truepiece:fruit_seiryu", 1));
a.selectedSlotIndex = 6;
check("a second fruit is refused before eating", (await use(a, "truepiece:fruit_seiryu")) === "cancelled");
await tick(2);
check("the refusal explains why", /A second fruit would tear your body apart/.test(msgs(a)));
check("the second fruit stays in the inventory", a._inv.getItem(6)?.typeId === "truepiece:fruit_seiryu");

await H.queue.push(["w.itemCompleteUse", { source: a, itemStack: new ItemStack("truepiece:fruit_seiryu", 1) }]);
a._inv.setItem(6, undefined);
await tick(1);
check("a fruit finished anyway is handed back", items(a).some((s) => s.endsWith("fruit_seiryu")), items(a));
for (let i = 0; i < 36; i++) if (a._inv.getItem(i)?.typeId === "truepiece:fruit_seiryu") a._inv.setItem(i, undefined);

check("xp needed grows with mastery", F.xpNeeded(1) === 36 && F.xpNeeded(50) === 330);
F.addXp(a, 36);
check("enough xp levels up", F.levelOf(a) === 2 && F.xpOf(a) === 0, [F.levelOf(a), F.xpOf(a)]);
a._msgs.length = 0;
F.addXp(a, F.xpNeeded(2) + F.xpNeeded(3) + F.xpNeeded(4) + F.xpNeeded(5) + F.xpNeeded(6) + F.xpNeeded(7) + F.xpNeeded(8) + F.xpNeeded(9) + 5);
check("one big gain climbs several levels", F.levelOf(a) === 10 && F.xpOf(a) === 5, [F.levelOf(a), F.xpOf(a)]);
check("level-ups name the unlocked skill", /Mastery 10!.*Flame Clouds/.test(msgs(a)), msgs(a));
check("an unlocked skill appears", slotOf(a, "seiryu_clouds") === 2, items(a));

C.setSetting("xp_mult", 2);
const before = F.xpOf(a);
F.addXp(a, 10);
check("the xp multiplier setting applies", F.xpOf(a) === before + 20, [before, F.xpOf(a)]);
C.setSetting("xp_mult", 1);

a._inv.setItem(0, undefined);
a._inv.setItem(0, new ItemStack("minecraft:dirt", 5));
a._inv.setItem(9, undefined);
F.syncSkills(a);
check("a lost skill comes back in a free slot", slotOf(a, "seiryu_bolo") >= 0 && slotOf(a, "seiryu_bolo") !== 0, items(a));
a._inv.setItem(0, undefined);
const moved = slotOf(a, "seiryu_bolo");
a._inv.setItem(20, a._inv.getItem(moved));
a._inv.setItem(moved, undefined);
F.syncSkills(a);
check("a skill the player moved stays where they put it", slotOf(a, "seiryu_bolo") === 20, items(a));
a._inv.setItem(21, new ItemStack("truepiece:seiryu_bolo", 1));
F.syncSkills(a);
check("duplicate skills are removed", a._inv._s.filter((s) => s?.typeId === "truepiece:seiryu_bolo").length === 1);
a._inv.setItem(22, new ItemStack("truepiece:dragon_rajin", 1));
F.syncSkills(a);
check("skills from the wrong form or level are removed", slotOf(a, "dragon_rajin") < 0);

F.setLevel(a, 40);
const want = F.expectedSkills(a).sort();
check(
  "mastery 40 shows the base skills and the hybrid toggle only",
  JSON.stringify(want) === JSON.stringify(["seiryu_bolo", "seiryu_clouds", "seiryu_hybrid", "seiryu_kaifu", "seiryu_tatsumaki", "seiryu_thunder"]),
  want,
);
F.setLevel(a, 60);
check("mastery 60 adds the dragon toggle", F.expectedSkills(a).includes("seiryu_dragon"));
F.setLevel(a, 500);
check("mastery is capped at 100", F.levelOf(a) === 100);
F.addXp(a, 1000);
check("no xp past the cap", F.levelOf(a) === 100 && F.xpOf(a) === 0);
F.setLevel(a, 0);
check("mastery never drops below 1", F.levelOf(a) === 1);
check("power grows with mastery", Math.abs(F.power(a) - 1) < 1e-9);
F.setLevel(a, 51);
check("power at mastery 51", Math.abs(F.power(a) - 1.5) < 1e-9, F.power(a));

const full = mkPlayer("Full", { x: 50, y: 64, z: 50 });
for (let i = 0; i < 36; i++) full._inv.setItem(i, new ItemStack("minecraft:dirt", 64));
F.grantFruit(full, "seiryu");
check("a full inventory warns instead of losing skills", /No room for/.test(msgs(full)), msgs(full));
full._inv.setItem(3, undefined);
full._inv.setItem(30, undefined);
await tick(100);
check("the periodic sync fills freed slots", slotOf(full, "seiryu_bolo") >= 0 && slotOf(full, "seiryu_kaifu") >= 0, items(full));

const z = spawn("minecraft:zombie", { x: 2, y: 64, z: 0 });
F.setLevel(a, 5);
const xp0 = F.xpOf(a);
C.hurt(a, z, 6);
check("hitting with a fruit gives xp", F.xpOf(a) > xp0, [xp0, F.xpOf(a)]);
const lv0 = F.levelOf(a);
const xp1 = F.xpOf(a);
await kill(z, a);
await tick(1);
check("killing with a fruit gives kill xp", F.levelOf(a) > lv0 || F.xpOf(a) >= xp1 + 12, [lv0, F.levelOf(a), xp1, F.xpOf(a)]);

const b = mkPlayer("Bonney", { x: 100, y: 64, z: 100 });
F.grantFruit(b, "seiryu");
check("lose-on-death is off by default", C.setting("lose_on_death") === false);
await kill(b);
await respawn(b);
await tick(12);
check("dying keeps the fruit by default", F.fruitOf(b) === "seiryu" && slotOf(b, "seiryu_bolo") >= 0, items(b));
C.setSetting("lose_on_death", true);
b._lastHurt = -99;
await kill(b);
check("with lose-on-death the fruit is lost", F.fruitOf(b) === "" && slotOf(b, "seiryu_bolo") < 0, [F.fruitOf(b), items(b)]);
const dropped = H.entities.filter((e) => e._valid && e.typeId === "truepiece:drop");
check("and it drops where they fell as a 3D fruit", dropped.length === 1 && dropped[0].getDynamicProperty("tp:item") === "truepiece:fruit_seiryu");
C.setSetting("lose_on_death", false);

F.clearFruit(a);
check("clearing a fruit removes every skill", !items(a).some((s) => /seiryu|hybrid|dragon/.test(s)), items(a));
check("clearing resets mastery", F.fruitOf(a) === "" && F.levelOf(a) === 1);
check("a cleared player can eat again", (await eat(a, "truepiece:fruit_seiryu")) === "eaten" && F.fruitOf(a) === "seiryu");

done();
