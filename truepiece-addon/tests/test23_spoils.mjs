import { H, boot, check, done, fire, flush, items, join, mkPlayer, tick } from "./harness.mjs";
import { EnchantmentTypes, ItemStack, __wprops as wp } from "@minecraft/server";

await boot();
const C = await import("./core.mjs");
const D = await import("./drops.mjs");
const { BOSSES } = await import("./spoils.mjs");
const { SPOIL_NAMES } = await import("./spoil_data.mjs");
const { COAT_BASE, COAT_KINDS } = await import("./drop_kinds.mjs");

wp["tp:set_kizaru_fruit"] = 10;
wp["tp:set_kaido_fruit"] = 35;
wp["tp:set_kizaru_spawn"] = 10;
await fire("w.worldLoad", {});
check("a world that saved the old 10% gets the new default", C.setting("kizaru_fruit") === 100 && wp["tp:set_kizaru_fruit"] === undefined);
check("a chance an admin chose stays", C.setting("kaido_fruit") === 35);
check("other settings stay", C.setting("kizaru_spawn") === 10);
C.setSetting("kizaru_fruit", 10);
await fire("w.worldLoad", {});
check("it only happens once: 10% can be chosen again", C.setting("kizaru_fruit") === 10);

const drops = () => H.entities.filter((e) => e._valid && e.typeId === "truepiece:drop");
const p = mkPlayer("Zoro", { x: 10, y: 64, z: 10 });
await join(p);
await tick(12);
let x = 200;
for (const { coat } of Object.values(BOSSES)) {
  x += 20;
  const d = D.spawnDrop(H.dim(), { x, y: 64, z: 0 }, coat, 1);
  check(`${coat} lies on the ground in 3D with its name`, d?._eprops["truepiece:kind"] === COAT_BASE + COAT_KINDS.indexOf(coat) && d.nameTag.includes(SPOIL_NAMES[coat]), d?.nameTag);
  await tick(40);
  p._loc = { x, y: 64, z: 0 };
  await tick(4);
  check(`${coat} is picked up by walking into it`, !drops().length && items(p).some((i) => i.endsWith(coat.slice(10))), items(p));
}

const stack = new ItemStack("truepiece:kaido_coat", 1);
const tossed = H.dim().spawnItem(stack, { x: 400, y: 64, z: 0 });
await flush();
check("a coat thrown away becomes a 3D drop", !tossed._valid && drops().length === 1);
drops()[0].remove();

const fancy = new ItemStack("truepiece:kizaru_coat", 1);
fancy.nameTag = "Borrowed Justice";
fancy.getComponent("minecraft:enchantable").addEnchantment({ type: EnchantmentTypes.get("protection"), level: 4 });
fancy.getComponent("minecraft:enchantable").addEnchantment({ type: EnchantmentTypes.get("unbreaking"), level: 2 });
H.dim().spawnItem(fancy, { x: 440, y: 64, z: 0 });
await flush();
await tick(40);
for (let i = 0; i < 36; i++) p._inv.setItem(i, undefined);
p._loc = { ...drops()[0]._loc };
await tick(4);
const back = [...Array(36).keys()].map((i) => p._inv.getItem(i)).find((i) => i?.typeId === "truepiece:kizaru_coat");
const magic = back?.getComponent("minecraft:enchantable").getEnchantments().map((e) => `${e.type.id} ${e.level}`).sort().join();
check("an enchanted, renamed coat keeps both on the ground", back?.nameTag === "Borrowed Justice" && magic === "protection 4,unbreaking 2", [back?.nameTag, magic]);

done();
