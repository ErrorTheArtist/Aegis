import { H, Ent, boot, check, done, flush, items, mkPlayer, spawn, tick } from "./harness.mjs";
import { ItemStack, GameMode } from "@minecraft/server";

await boot();
const D = await import("./drops.mjs");
const M = await import("./menu.mjs");

function toss(typeId, loc, amount = 1, dimId = "minecraft:overworld") {
  const e = new Ent("minecraft:item", loc, dimId);
  e._item = new ItemStack(typeId, amount);
  e._vel = { x: 0.1, y: 0.2, z: 0 };
  H.entities.push(e);
  H.queue.push(["w.entitySpawn", { entity: e, cause: "Spawned" }]);
  return e;
}
const drops = () => H.entities.filter((e) => e._valid && e.typeId === "truepiece:drop");

const thrown = toss("truepiece:fruit_seiryu", { x: 10, y: 64, z: 10 });
await flush();
check("a dropped fruit becomes a 3D fruit", !thrown._valid && drops().length === 1);
const d = drops()[0];
check("the 3D fruit knows which fruit it is", d._eprops["truepiece:kind"] === 0 && d.getDynamicProperty("tp:item") === "truepiece:fruit_seiryu" && d.getDynamicProperty("tp:amount") === 1);
check("the 3D fruit shows the fruit's name", /Uo Uo no Mi/.test(d.nameTag), d.nameTag);
check("it keeps the throw's motion", d._vel.x > 0 && d._vel.y > 0);

const dirt = toss("minecraft:dirt", { x: 12, y: 64, z: 10 });
await flush();
check("other items stay normal items", dirt._valid && drops().length === 1);
dirt.remove();

const p = mkPlayer("Nami", { x: 10, y: 64, z: 10 });
await tick(4);
check("it isn't picked up straight away", drops().length === 1 && !items(p).length);
const spec = mkPlayer("Ghost", { x: 10, y: 64, z: 10 });
spec.setGameMode(GameMode.Spectator);
p._loc = { x: 30, y: 64, z: 30 };
await tick(40);
check("spectators don't pick it up", drops().length === 1);
p._loc = { ...d._loc };
await tick(4);
check("walking into it picks it up", drops().length === 0 && items(p).includes("0:fruit_seiryu"), items(p));
check("with a pop", H.sounds.some((s) => s.id === "random.pop"));

const full = mkPlayer("Full", { x: 50, y: 64, z: 50 });
for (let i = 0; i < 36; i++) full._inv.setItem(i, new ItemStack("minecraft:dirt", 64));
D.spawnDrop(H.dim(), { x: 50, y: 64, z: 50 }, "truepiece:fruit_seiryu", 1);
await tick(40);
check("a full inventory leaves it on the ground", drops().length === 1);
full._inv.setItem(7, undefined);
await tick(4);
check("it's picked up once there's room", drops().length === 0 && full._inv.getItem(7)?.typeId === "truepiece:fruit_seiryu");

const dead = mkPlayer("Dead", { x: 70, y: 64, z: 70 });
dead._hp = 0;
D.spawnDrop(H.dim(), { x: 70, y: 64, z: 70 }, "truepiece:fruit_seiryu", 1);
await tick(40);
check("the dead don't pick it up", drops().length === 1 && !items(dead).length);
drops().forEach((e) => e.remove());

const nether = toss("truepiece:fruit_seiryu", { x: 0, y: 64, z: 0 }, 1, "minecraft:nether");
await flush();
check("it works in other dimensions", !nether._valid && drops().length === 1 && drops()[0]._dim === "minecraft:nether");
const old = drops()[0];
old.setDynamicProperty("tp:age", 598);
await tick(20);
check("it ages each second", old.getDynamicProperty("tp:age") === 599);
await tick(40);
check("after ten minutes it's gone", !old._valid);

check("spawnDrop refuses non-fruits", D.spawnDrop(H.dim(), { x: 0, y: 64, z: 0 }, "minecraft:dirt", 1) === undefined);
check("isDropItem", D.isDropItem("truepiece:fruit_seiryu") && !D.isDropItem("truepiece:seiryu_bolo"));

const giftee = mkPlayer("Robin", { x: 90, y: 64, z: 90 });
for (let i = 0; i < 36; i++) giftee._inv.setItem(i, new ItemStack("minecraft:dirt", 64));
M.giveFruitItem(giftee, "seiryu");
await flush();
check("a fruit given to a full inventory lands at their feet", drops().length === 1 && drops()[0]._loc.x === 90);

done();
