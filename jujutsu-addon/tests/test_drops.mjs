import { ItemStack, world } from "@minecraft/server";
import { H, boot, damage, done, drop, errors, fire, ok, player, reset, spawn, step, system } from "./harness.mjs";

await boot();
const { KINDS } = await import("./drop_data.mjs");
const { DROP, lay } = await import("./drops.mjs");
const { WHEEL, call } = await import("./wheel.mjs");
const { stateOf } = await import("./mahoraga.mjs");
const { COOL, CROWN, LEAVES, LONG, STRIKES } = await import("./wheel_data.mjs");

const ID = "jujutsu:mahoraga";
const at = (x, z, y = 64) => ({ x, y, z });
const all = (type) => H.entities.filter((e) => e.isValid && e.typeId === type);
const count = (p, id = WHEEL) => p.slots.filter((s) => s?.typeId === id).length;
const hold = (p, slot = 0) => {
  p.slots[slot] = new ItemStack(WHEEL, 1);
  p.selectedSlotIndex = slot;
  return p;
};
const use = (p) => fire("a.itemUse", { source: p, itemStack: p.slots[p.selectedSlotIndex] });
const bars = () => H.bars.splice(0);

const { SKILLS } = await import("./limitless_data.mjs");
const kept = new Set(["jujutsu:record", "jujutsu:infinity_open", ...Object.keys(SKILLS).map((n) => `jujutsu:${n}`)]);
ok([...H.items].every((id) => kept.has(id) !== KINDS.some((k) => k.id === id)) && KINDS.length === H.items.size - kept.size, "every item that can be dropped has a 3D drop");

for (const [i, k] of KINDS.entries()) {
  reset();
  const flat = drop(k.id, at(0, 0, 66));
  const d = all(DROP)[0];
  ok(!flat.isValid && d && d.props["jujutsu:kind"] === i && d.nameTag === k.name, `${k.name}: lands in 3D`);
  ok(d.slots[0]?.typeId === k.id && d.vel.y === 0.2, `${k.name}: the item is inside it, and it keeps its speed`);
  step(30);
  ok(d.isValid && Math.abs(d.location.y - 64) < 0.05, `${k.name}: it rests on the ground (${d.location.y})`);
  ok(d.hp === 1 && !damage(d, 0, "none"), `${k.name}: it is there to be taken`);
}

{
  reset();
  drop("minecraft:stone", at(0, 0, 66));
  ok(all("minecraft:item").length === 1 && !all(DROP).length, "other items are left alone");
}

{
  reset();
  const p = player(at(3, 0));
  const d = lay(H.dims.overworld, at(0, 0), new ItemStack(WHEEL, 1));
  step(40);
  ok(d.isValid && !count(p), "it waits to be walked into");
  p.location = at(1, 0);
  step(4);
  ok(count(p) === 1 && H.sounds.includes("jujutsu.fx.take") && d.isValid, "walking into it takes it");
  const far = Math.hypot(d.location.x - p.location.x, d.location.z - p.location.z);
  ok(far < 1 && d.props["jujutsu:size"] < 1, "it flies to the hand and shrinks");
  step(8);
  ok(!d.isValid && count(p) === 1, "and is gone, once");
}

{
  reset();
  const p = player(at(0, 0));
  const d = drop(WHEEL, at(0, 0), H.dims.overworld, { nameTag: "My wheel" });
  ok(all(DROP)[0].nameTag === "My wheel" && !d.isValid, "a renamed item keeps its name on the ground");
  step(20);
  ok(!count(p), "what you throw doesn't jump straight back");
  p.slots.fill({ typeId: "minecraft:stone" });
  step(20);
  ok(all(DROP).length === 1, "a full bag leaves it");
  p.slots[5] = undefined;
  p.mode = "Spectator";
  step(8);
  ok(all(DROP).length === 1, "a spectator can't take it");
  p.mode = "Survival";
  step(12);
  ok(p.slots[5]?.nameTag === "My wheel" && !all(DROP).length, "then it is taken, with its name");
}

{
  reset();
  const a = player(at(0.5, 0));
  const b = player(at(-0.5, 0));
  lay(H.dims.overworld, at(0, 0), new ItemStack(WHEEL, 1));
  step(60);
  ok(count(a) + count(b) === 1, "two players never get two of it");
}

{
  reset();
  const d = lay(H.dims.overworld, at(0, 0), new ItemStack(WHEEL, 1));
  d.slots[0] = undefined;
  const p = player(at(0, 0));
  step(40);
  ok(count(p) === 1, "a drop that lost its slot still knows what it is");
  const empty = spawn(DROP, at(20, 0));
  step(5);
  ok(!empty.isValid, "an empty one is removed");
  const old = spawn("minecraft:item", at(30, 0), H.dims.overworld, { quiet: true });
  old.stack = new ItemStack(WHEEL, 1);
  fire("a.entityLoad", { entity: old });
  ok(!old.isValid && all(DROP).length === 1, "flat ones from an older version turn 3D when their place loads");
  const deep = lay(H.dims.overworld, at(40, 0, -80), new ItemStack(WHEEL, 1));
  step(5);
  ok(!deep.isValid, "nothing keeps falling through the void");
}

{
  reset();
  player(at(60, 0));
  const d = lay(H.dims.overworld, at(0, 0), new ItemStack(WHEEL, 1));
  step(20 * 598);
  ok(d.isValid && d.dyn.age > 590, "it lies there for ten minutes");
  step(20 * 4);
  ok(!d.isValid, "and then it is gone");
}

{
  reset();
  const p = player(at(0, 6));
  const b = spawn(ID, at(0, 0));
  damage(b, 5000, "entityAttack", p);
  step(3);
  const d = all(DROP)[0];
  ok(!all("minecraft:item").length && d?.props["jujutsu:kind"] === KINDS.findIndex((k) => k.id === WHEEL), "he leaves his wheel behind, in 3D");
  p.location = { ...d.location };
  step(40);
  ok(count(p) === 1, "and it can be taken");
}

for (const mode of ["Survival", "Creative"]) {
  reset();
  const p = hold(player(at(0, 0)));
  p.mode = mode;
  p.rot = { x: 0, y: 90 };
  use(p);
  ok(p.poses.some((x) => x.name.endsWith("wheel_call")) && p.poses.some((x) => x.name.endsWith("wheel_call.fp")), `${mode}: the whole body calls him, and the hand in first person`);
  ok(p.cooling.jujutsu_wheel === system.currentTick + COOL, `${mode}: the wheel rests afterwards`);
  step(LEAVES);
  ok(count(p) === 1, `${mode}: the wheel is still in the hand`);
  step(2);
  const w = all("jujutsu:wheel")[0];
  ok(count(p) === (mode === "Creative" ? 1 : 0) && w && w.props["jujutsu:size"] < 0.3, `${mode}: it leaves the hand, small`);
  use(p);
  let high = 0;
  let turns = 0;
  step(STRIKES - LEAVES - 4, () => {
    high = Math.max(high, w.location.y - 64);
    turns = Math.max(turns, w.props["jujutsu:turn"]);
  });
  ok(!all(ID).length && all("jujutsu:wheel").length === 1, `${mode}: one wheel, and he isn't here yet`);
  ok(high > 6.5 && turns === 7 && w.props["jujutsu:size"] > 0.85, `${mode}: it rises over the spot, grows and turns seven notches (${high.toFixed(1)}, ${turns})`);
  step(6);
  const b = all(ID)[0];
  ok(b && Math.abs(b.location.x + 9) < 0.01 && Math.abs(b.location.z) < 0.01 && Math.abs(((b.rot.y % 360) + 360) % 360 - 270) < 0.01, `${mode}: he stands nine blocks ahead and faces his caller`);
  ok(stateOf(b).free > system.currentTick + 30, `${mode}: he gives them a moment`);
  step(10);
  ok(Math.abs(w.location.y - 64 - CROWN) < 0.6 && w.props["jujutsu:size"] < 0.4, `${mode}: the great wheel comes down to his own`);
  step(6);
  ok(!w.isValid && all(ID).length === 1, `${mode}: and becomes it`);
  const most = Math.max(...Object.values(H.particles.reduce((a, x) => ({ ...a, [x.tick]: (a[x.tick] ?? 0) + 1 }), {})));
  ok(most <= 64, `${mode}: within the particle budget (${most})`);
}

{
  reset();
  bars();
  const p = hold(player(at(0, 0)));
  H.solids = [{ a: [-20, 67, -20], b: [20, 68, 14] }];
  use(p);
  ok(/room/.test(bars().join()) && count(p) === 1 && !p.cooling.jujutsu_wheel && !p.poses.some((x) => /call/.test(x.name)), "not under a low roof, and the wheel stays ready");
  H.solids = [{ a: [-20, 64, 3], b: [20, 74, 4] }];
  use(p);
  ok(/room/.test(bars().join()), "not behind a wall");
  H.solids = [{ a: [-20, 64, 8], b: [20, 74, 9] }];
  use(p);
  step(60);
  ok(all(ID).length === 1 && Math.abs(all(ID)[0].location.z - 7) < 0.01, "closer, if there is a wall further on");
  reset();
  H.floor = -200;
  const q = hold(player(at(0, 0)));
  use(q);
  ok(/no ground/.test(bars().join()), "not over nothing");
  H.floor = 64;
}

{
  reset();
  const p = hold(player(at(0, 0)));
  use(p);
  step(3);
  p.slots[0] = undefined;
  step(80);
  ok(!all(ID).length && !all("jujutsu:wheel").length, "throwing it away in the first moment stops it");
  const q = hold(player(at(0, 40)));
  use(q);
  step(3);
  q.slots[7] = q.slots[0];
  q.slots[0] = undefined;
  step(10);
  ok(!count(q) && all("jujutsu:wheel").length === 1, "moving it to another slot doesn't make it free");
  q.isValid = false;
  step(60);
  ok(all(ID).length === 1, "he still comes when his caller has left");
}

{
  reset();
  const p = hold(player(at(0, 0)));
  use(p);
  step(20);
  const real = H.dims.overworld.spawnEntity;
  H.dims.overworld.spawnEntity = function (id, ...rest) {
    if (id === ID) throw new Error("not loaded");
    return real.call(this, id, ...rest);
  };
  step(50);
  delete H.dims.overworld.spawnEntity;
  ok(!all(ID).length && all(DROP).length === 1 && !all("jujutsu:wheel").length, "if he can't come, the wheel comes back");
  use(p);
  step(3);
  ok(call(p) === "The wheel is already turning." || !count(p), "one call at a time");
}

{
  reset();
  const p = player(at(0, 0));
  const near = player(at(5, 5));
  const far = player(at(300, 0));
  step(8);
  ok(!p.poses.length, "no pose with empty hands");
  hold(p);
  step(5);
  const first = p.poses.at(-1);
  ok(first?.name.endsWith("wheel_hold") && first.players.includes(near) && first.players.includes(p) && !first.players.includes(far) && /wheel/.test(first.stopExpression), "holding it raises the arm, for everyone near");
  const n = p.poses.length;
  step(40);
  ok(p.poses.length === n, "sent once");
  far.location = at(10, 0);
  step(5);
  ok(p.poses.length === n + 1 && p.poses.at(-1).players.length === 1 && p.poses.at(-1).players[0] === far, "and to those who come later");
  p.selectedSlotIndex = 4;
  fire("a.playerHotbarSelectedSlotChange", { player: p });
  p.selectedSlotIndex = 0;
  step(5);
  ok(p.poses.length === n + 2, "again after another slot");
  use(p);
  const called = system.currentTick;
  step(LONG + 8);
  ok(!p.poses.some((x) => x.name.endsWith("wheel_hold") && x.tick > called && x.tick < called + LONG), "it doesn't cut the calling short");
}

ok(world.getAllPlayers().length > 0 && !errors.length, "nothing complained");
done();
