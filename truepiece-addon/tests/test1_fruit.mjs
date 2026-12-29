import { H, boot, check, done, eat, hold, items, join, kill, mkPlayer, msgs, offers, powerSlot, respawn, spawn, tick, use } from "./harness.mjs";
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
check("level 1 skills are in the skill menu", offers(a, "seiryu_bolo") && offers(a, "seiryu_kaifu"), items(a));
check("locked skills can't be used yet", !offers(a, "seiryu_clouds") && !offers(a, "seiryu_hybrid") && !offers(a, "seiryu_dragon"));
const bolo = a._inv.getItem(0);
check("the power item is locked to the inventory and kept on death", bolo.lockMode === ItemLockMode.inventory && bolo.keepOnDeath === true);
check("the player is told", /You ate the/.test(msgs(a)) && /open your skill menu/.test(msgs(a)));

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
check("an unlocked skill appears", offers(a, "seiryu_clouds"), items(a));

C.setSetting("xp_mult", 2);
const before = F.xpOf(a);
F.addXp(a, 10);
check("the xp multiplier setting applies", F.xpOf(a) === before + 20, [before, F.xpOf(a)]);
C.setSetting("xp_mult", 1);

a._inv.setItem(powerSlot(a), undefined);
a._inv.setItem(0, new ItemStack("minecraft:dirt", 5));
F.syncPower(a);
check("a lost power comes back in a free slot", powerSlot(a) > 0 && offers(a, "seiryu_bolo"), items(a));
const moved = powerSlot(a);
a._inv.setItem(20, a._inv.getItem(moved));
a._inv.setItem(moved, undefined);
F.syncPower(a);
check("a power the player moved stays where they put it", powerSlot(a) === 20, items(a));
a._inv.setItem(21, new ItemStack("truepiece:power_seiryu", 1));
F.syncPower(a);
check("there is only ever one", a._inv._s.filter((s) => s?.typeId === "truepiece:power_seiryu").length === 1);
a._inv.setItem(22, new ItemStack("truepiece:dragon_rajin", 1));
a._inv.setItem(23, new ItemStack("truepiece:power_nika", 1));
F.syncPower(a);
check("old skill items and other powers are removed", !items(a).some((s) => /dragon_rajin|power_nika/.test(s)), items(a));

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
check("a full inventory warns instead of losing the power", /No room for/.test(msgs(full)), msgs(full));
full._inv.setItem(3, undefined);
full._inv.setItem(30, undefined);
await tick(100);
check("the periodic sync puts it in a freed slot", offers(full, "seiryu_bolo") && offers(full, "seiryu_kaifu"), items(full));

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
check("dying keeps the fruit by default", F.fruitOf(b) === "seiryu" && offers(b, "seiryu_bolo"), items(b));
C.setSetting("lose_on_death", true);
b._lastHurt = -99;
await kill(b);
check("with lose-on-death the fruit is lost", F.fruitOf(b) === "" && !offers(b, "seiryu_bolo"), [F.fruitOf(b), items(b)]);
const dropped = H.entities.filter((e) => e._valid && e.typeId === "truepiece:drop");
check("and it drops where they fell as a 3D fruit", dropped.length === 1 && dropped[0].getDynamicProperty("tp:item") === "truepiece:fruit_seiryu");
C.setSetting("lose_on_death", false);

F.clearFruit(a);
check("clearing a fruit removes every skill", powerSlot(a) < 0 && !offers(a, "seiryu_bolo"), items(a));
check("clearing resets mastery", F.fruitOf(a) === "" && F.levelOf(a) === 1);
check("a cleared player can eat again", (await eat(a, "truepiece:fruit_seiryu")) === "eaten" && F.fruitOf(a) === "seiryu");

done();
