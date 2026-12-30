import { ItemStack } from "@minecraft/server";
import { readFileSync } from "node:fs";
import { join as pjoin } from "node:path";
import { bare, board, boot, buttonsOf, check, choose, command, dismount, done, factsOf, fire, flush, H, hit, hold, iconsExist, items, join, lastBar, lastForm, look, mkPlayer, msgs, ROOT, setBlock, slotOf, spawn, steer, tick, use } from "./harness.mjs";

const reg = await boot();
const F = await import("./fruits.mjs");
const C = await import("./core.mjs");
const S = await import("./ships.mjs");
const M = await import("./menu.mjs");
const { SHIP_BASE, SHIP_KINDS } = await import("./drop_kinds.mjs");

const TYPE = "truepiece:ship_narwhal";
const ITEM = "truepiece:copper_narwhal";
const kind = S.SHIPS[TYPE];
const json = (f) => JSON.parse(readFileSync(pjoin(ROOT, f), "utf8"));
const near = (a, b, eps = 1e-6) => typeof a === "number" && Math.abs(a - b) < eps;
const live = () => H.entities.filter((e) => e._valid && e.typeId === TYPE);
const rad = (d) => (d * Math.PI) / 180;
const wrap = (d) => ((((d + 180) % 360) + 360) % 360) - 180;
const speedOf = (a, b, n = 1) => Math.hypot(a.x - b.x, a.z - b.z) / n;
const played = (e, name, from = 0) => H.played.slice(from).filter(([id, n]) => id === e.id && n === `animation.truepiece.player.${name}`);
const fxSince = (id, from) => H.particles.slice(from).filter((x) => x.id === id);
const heard = (id, from) => H.sounds.slice(from).filter((s) => s.id === id).length;
const place = (p, x, y, z, dx = 0, dz = 1) => {
  p._loc = { x, y, z };
  p._vel = { x: 0, y: 0, z: 0 };
  p._ground = true;
  p._peak = y;
  look(p, { x: dx, y: 0, z: dz });
};
const X = 9000;
const fillBlocks = (x0, x1, y0, y1, z0, z1, id) => {
  for (let x = x0; x <= x1; x++) for (let y = y0; y <= y1; y++) for (let z = z0; z <= z1; z++) setBlock(x, y, z, id);
};
const water = (x0, x1, z0, z1) => fillBlocks(x0, x1, 62, 63, z0, z1, "minecraft:water");
const hullOf = (e) => {
  const y = rad(e._rot.y);
  return kind.hull.map(([f, r]) => ({ x: e._loc.x - Math.sin(y) * f - Math.cos(y) * r, z: e._loc.z + Math.cos(y) * f - Math.sin(y) * r }));
};
const solid = (x, y, z) => {
  const b = H.dim("minecraft:overworld").getBlock({ x, y, z });
  return !b.isAir && !b.isLiquid && !/leaves|waterlily/.test(b.typeId);
};
const aground = (e) => hullOf(e).filter((q) => solid(q.x, 63, q.z) || solid(q.x, 64, q.z)).length;
const LINE = 63.89;

water(X - 60, X + 60, 0, 120);

const bp = json("behavior_pack/entities/ship_narwhal.json")["minecraft:entity"];
const ride = bp.components["minecraft:rideable"];
check("the ship seats five players, one seat per rider", ride.seat_count === 5 && ride.seats.length === 5 && kind.seats === 5 && ride.family_types.join() === "player" &&
  ride.seats.every((s, i) => s.min_rider_count === i && s.max_rider_count === 5));
check("it can't be hurt, pushed or lost", bp.components["minecraft:damage_sensor"].triggers.some((t) => t.cause === "all" && t.deals_damage === "no") && !!bp.components["minecraft:persistent"] &&
  !Object.keys(bp.components).some((k) => /pushable|despawn/.test(k)));
const recipe = json("behavior_pack/recipes/copper_narwhal.json")["minecraft:recipe_shaped"];
check("it is crafted at a crafting table and its recipe unlocks", recipe.result.item === ITEM && recipe.tags.includes("crafting_table") && recipe.unlock.length > 0 && recipe.pattern.every((r) => r.length === 3) &&
  [...recipe.pattern.join("")].every((c) => recipe.key[c]));
const own = json("resource_pack/animations/truepiece_ship.animation.json").animations;
check("the captain has a pose for the wheel straight, right and left", ["helm", "helm_right", "helm_left"].every((n) => own[`animation.truepiece.player.${n}`]?.loop === true));

const nami = mkPlayer("Nami", { x: X + 0.5, y: 64, z: -20 });
await join(nami);
look(nami, { x: 0, y: 0, z: 1 });
hold(nami, ITEM);
await use(nami, ITEM);
await tick(1);
check("away from water the ship stays in the bag", !live().length && slotOf(nami, "copper_narwhal") >= 0 && /Face the water/.test(lastBar(nami)), lastBar(nami));

water(X - 101, X - 99, 0, 4);
place(nami, X - 99.5, 64, -1.5);
await tick(12);
await use(nami, ITEM);
await tick(1);
check("a puddle is too small", !live().length && /No room/.test(lastBar(nami)), lastBar(nami));

place(nami, X + 0.5, 64, -1.5);
await tick(12);
let fx0 = H.particles.length;
let snd = H.sounds.length;
await use(nami, ITEM);
let ship = live()[0];
check("at the water's edge it launches", live().length === 1 && slotOf(nami, "copper_narwhal") < 0);
check("the bow points where the player looks and the stern is clear of them", near(ship._rot.y, 0) && ship._loc.z - 3.5 > nami._loc.z + 1 && ship._loc.z - nami._loc.z < 9, ship._loc);
check("it floats at its waterline with every part of the hull on water", near(ship._loc.y, LINE - kind.draught) && !aground(ship));
check("it splashes in with its bell", fxSince("truepiece:spray", fx0).length >= 8 && heard("random.splash", snd) > 0 && heard("block.bell.hit", snd) > 0);
check("the hint says to board", /Board it/.test(lastBar(nami)));
check("it starts folded, then opens its sails", ship._eprops["truepiece:open"] === 0);
await tick(4);
check("and the sails are open", ship._eprops["truepiece:open"] === 1);
check("the ship remembers its owner", ship.getDynamicProperty("tp:owner") === nami.id);
const seen0 = S.fleet(nami);
check("and the Logbook knows where it is", seen0.length === 1 && seen0[0].type === TYPE && seen0[0].close && near(seen0[0].at.z, ship._loc.z, 0.6));
await tick(20);
const rest = { ...ship._loc };
check("it glides a little way out and stops", rest.z - (nami._loc.z + 5) > 0.2 && rest.z - (nami._loc.z + 5) < 0.6, rest.z);
await tick(60);
check("an empty ship stays where it is", speedOf(ship._loc, rest) < 1e-6 && near(ship._loc.y, rest.y));
H.current = { x: 0.014, z: 0 };
await tick(200);
check("moored, it holds against a current", speedOf(ship._loc, rest) < 0.1, speedOf(ship._loc, rest));
H.current = undefined;
ship.applyImpulse({ x: 0.6, y: 0, z: 0 });
await tick(40);
check("and comes back after a blast", speedOf(ship._loc, rest) < 0.06, speedOf(ship._loc, rest));

const crew = [nami];
for (const n of ["Usopp", "Robin", "Franky", "Brook"]) {
  const p = mkPlayer(n, { x: X + 3, y: 64, z: -1.5 });
  await join(p);
  crew.push(p);
}
const extra = mkPlayer("Jinbe", { x: X + 4, y: 64, z: -1.5 });
await join(extra);
const [, usopp, robin, franky, brook] = crew;
let a0 = H.played.length;
check("five can board", (await board(nami, ship)) && (await board(usopp, ship)) && (await board(robin, ship)) && (await board(franky, ship)) && (await board(brook, ship)));
check("a sixth can't", !(await board(extra, ship)) && !extra._ridingOn);
await tick(5);
check("the first aboard has the wheel, the others are told who has it", /You have the wheel/.test(nami._bars.join("\n")) && crew.slice(1).every((p) => /Aboard!.*Nami has the wheel/.test(p._bars.join("\n"))), crew.map(lastBar));
const spots = crew.map((p) => ({ x: p._loc.x - ship._loc.x, y: p._loc.y - ship._loc.y, z: p._loc.z - ship._loc.z }));
check("everyone sits on their own seat, the captain at the back", spots.every((a, i) => spots.every((b, j) => i === j || Math.hypot(a.x - b.x, a.z - b.z) > 1)) && spots.every((s, i) => i === 0 || s.z > spots[0].z + 1), spots);
check("nobody's feet are in the water", crew.every((p) => p._loc.y > LINE + 0.3));
check("the captain's hands go to the wheel, nobody else's", played(nami, "helm", a0).length === 1 && crew.slice(1).every((p) => !played(p, "helm", a0).length));
const pose = H.played.slice(a0).find(([id, n]) => id === nami.id && /helm$/.test(n));
check("on their own controller, ended by getting off", pose[3] === "truepiece_ship" && pose[5] === "!q.is_riding");

fx0 = H.particles.length;
snd = H.sounds.length;
steer(nami, 1, 0);
let from = { ...ship._loc };
await tick(10);
const slow = speedOf(ship._loc, from, 10);
await tick(50);
from = { ...ship._loc };
await tick(20);
const fast = speedOf(ship._loc, from, 20);
check("pushing forward gathers speed", slow > 0.02 && slow < 0.12 && near(fast, 0.5, 0.01), { slow, fast });
check("it sails straight where the captain looks", near(ship._loc.x, X + 0.5, 0.05) && near(ship._rot.y, 0, 0.01), [ship._loc, ship._rot]);
check("its sails fill", ship._eprops["truepiece:run"] === 1 && heard("armor.equip_leather", snd) === 1);
check("it leaves a wake and throws spray", fxSince("truepiece:wake", fx0).length > 40 && fxSince("truepiece:spray", fx0).length > 30);
const spray = fxSince("truepiece:spray", fx0).at(-1);
check("the spray flies with the ship", spray.v["variable.dz"] > 0.7 && spray.v["variable.speed"] > 8, spray);
check("the crew sails along", crew.every((p) => Math.hypot(p._loc.x - ship._loc.x, p._loc.z - ship._loc.z) < 3.2), crew.map((p) => [p._loc.x - ship._loc.x, p._loc.z - ship._loc.z]));
check("nobody is drained by the sea aboard", crew.every((p) => !F.blocked(p)));

a0 = H.played.length;
look(nami, { x: 1, y: 0, z: 0 });
let turned = 0;
let widest = 0;
for (let i = 0; i < 60 && Math.abs(wrap(ship._rot.y + 90)) > 2; i++) {
  await tick(1);
  turned++;
  widest = Math.min(widest, ship._eprops["truepiece:helm"]);
}
check("looking left turns it left", turned > 20 && turned < 60, { turned, yaw: ship._rot.y });
check("the wheel turns with it", widest <= -0.9 && played(nami, "helm_left", a0).length === 1, widest);
await tick(25);
check("then it settles on the new course", near(wrap(ship._rot.y + 90), 0, 0.5) && near(ship._eprops["truepiece:helm"], 0, 0.05) && played(nami, "helm", a0).length === 1, { yaw: ship._rot.y, helm: ship._eprops["truepiece:helm"] });
from = { ...ship._loc };
await tick(10);
check("and sails east", ship._loc.x - from.x > 4.5 && Math.abs(ship._loc.z - from.z) < 0.2);

const ring = [];
for (let i = 0; i < 160; i++) {
  look(nami, { x: -Math.sin(rad(ship._rot.y + 90)), y: 0, z: Math.cos(rad(ship._rot.y + 90)) });
  await tick(1);
  if (i > 40) ring.push({ ...ship._loc });
}
const wide = Math.max(...ring.map((p) => p.x)) - Math.min(...ring.map((p) => p.x));
check("its tightest circle is about three ship lengths", wide > 6 && wide < 22, wide);

steer(nami, 0, 0);
let coast = 0;
while (coast < 200 && ship._eprops["truepiece:run"] > 0) {
  await tick(1);
  coast++;
}
check("letting go lets it glide to a stop", coast > 25 && coast < 110, coast);
await tick(5);
from = { ...ship._loc };
await tick(20);
check("and it lies still", speedOf(ship._loc, from) < 1e-6 && ship._eprops["truepiece:helm"] === 0);

look(nami, { x: -Math.sin(rad(ship._rot.y)), y: 0, z: Math.cos(rad(ship._rot.y)) });
const heading = ship._rot.y;
from = { ...ship._loc };
steer(nami, -1, 0);
await tick(40);
const back = (ship._loc.x - from.x) * -Math.sin(rad(heading)) + (ship._loc.z - from.z) * Math.cos(rad(heading));
check("pulling back backs it up without turning", back < -2 && back > -7 && near(ship._rot.y, heading, 0.01), back);
look(nami, { x: Math.sin(rad(heading)), y: 0, z: -Math.cos(rad(heading)) });
await tick(20);
check("wherever the captain looks", near(ship._rot.y, heading, 0.01));
steer(nami, 0, 0);
await tick(60);

ship._loc = { x: X + 0.5, y: LINE - kind.draught, z: 60 };
await tick(2);
steer(nami, 0, 1);
look(nami, { x: 0, y: 0, z: 1 });
await tick(90);
check("pushing left of the look sails left of the look", near(wrap(ship._rot.y + 90), 0, 1), ship._rot.y);
steer(nami, 0, 0);
await tick(80);

water(X - 60, X + 60, 0, 120);
ship._loc = { x: X + 0.5, y: LINE - kind.draught, z: 60 };
look(nami, { x: 0, y: 0, z: -1 });
steer(nami, 1, 0);
let worst = 0;
snd = H.sounds.length;
for (let i = 0; i < 260; i++) {
  await tick(1);
  worst = Math.max(worst, aground(ship));
}
check("it never runs onto the land", worst === 0 && ship._loc.z > 3.3 && ship._loc.z < 8, { worst, z: ship._loc.z });
check("it bumps the shore", heard("dig.wood", snd) >= 1 && ship._eprops["truepiece:run"] < 0.3, { bumps: heard("dig.wood", snd), run: ship._eprops["truepiece:run"] });
from = { ...ship._loc };
look(nami, { x: 1, y: 0, z: -1 });
await tick(120);
check("and slides along it", ship._loc.x - from.x > 8 && !aground(ship), ship._loc.x - from.x);
steer(nami, 0, 0);
await tick(80);

for (let i = 0; i < 40; i++) fillBlocks(X - 30 + i, X - 30 + i, 62, 63, 20 + i, 60, "minecraft:stone");
ship._loc = { x: X + 20.5, y: LINE - kind.draught, z: 40 };
ship._rot.y = 0;
look(nami, { x: -1, y: 0, z: 0.4 });
steer(nami, 1, 0);
worst = 0;
for (let i = 0; i < 260; i++) {
  await tick(1);
  worst = Math.max(worst, aground(ship));
}
check("a stepped shore stops it too", worst === 0, worst);
steer(nami, 0, 0);
await tick(80);
water(X - 60, X + 60, 0, 120);

fillBlocks(X - 60, X + 60, 66, 66, 80, 80, "minecraft:oak_planks");
ship._loc = { x: X + 0.5, y: LINE - kind.draught, z: 60 };
look(nami, { x: 0, y: 0, z: 1 });
steer(nami, 1, 0);
await tick(160);
check("a bridge too low for the crew stops it", ship._loc.z < 80 && ship._loc.z > 70, ship._loc.z);
fillBlocks(X - 60, X + 60, 66, 66, 80, 80, "minecraft:oak_leaves");
await tick(60);
check("leaves don't", ship._loc.z > 82, ship._loc.z);
fillBlocks(X - 60, X + 60, 66, 66, 80, 80, "minecraft:air");
steer(nami, 0, 0);
await tick(80);

fillBlocks(X - 10, X + 10, 64, 64, 30, 34, "minecraft:waterlily");
ship._loc = { x: X + 0.5, y: LINE - kind.draught, z: 20 };
steer(nami, 1, 0);
await tick(110);
const pads = [...H.blocks].filter(([k, id]) => id === "minecraft:waterlily" && Math.abs(Number(k.split(",")[0]) - X) <= 0);
check("lily pads break under the bow", ship._loc.z > 40 && !pads.length && H.cmds.some(([, c]) => /setblock .* air destroy/.test(c)), { z: ship._loc.z, left: pads.length });
fillBlocks(X - 10, X + 10, 64, 64, 30, 34, "minecraft:air");
steer(nami, 0, 0);
await tick(80);

a0 = H.played.length;
await dismount(nami);
await tick(6);
check("when the captain leaves, the next in line takes the wheel", /You have the wheel/.test(usopp._bars.join("\n")) && played(usopp, "helm", a0).length === 1);
check("and the old captain lets go of it", played(nami, "clear", a0).some((x) => x[3] === "truepiece_ship"));
ship._loc = { x: X + 0.5, y: LINE - kind.draught, z: 60 };
look(usopp, { x: 0, y: 0, z: 1 });
steer(usopp, 1, 0);
from = { ...ship._loc };
await tick(40);
check("the new captain sails", ship._loc.z - from.z > 5);
steer(usopp, 0, 0);
await tick(80);

a0 = H.played.length;
const far = mkPlayer("Vivi", { x: X + 0.5, y: 64, z: 400 });
await join(far);
await tick(50);
check("someone out of sight isn't sent the pose", !H.played.slice(a0).some(([id, n]) => id === usopp.id && /helm/.test(n)));
place(far, ship._loc.x + 20, 64, ship._loc.z);
await tick(45);
const late = H.played.slice(a0).filter(([id, n]) => id === usopp.id && /helm$/.test(n));
check("someone who comes near later gets it, alone", late.length === 1 && JSON.stringify(late[0][4]) === JSON.stringify(["Vivi"]), late);

a0 = H.played.length;
await fire("w.playerSwingStart", { player: usopp, swingSource: "Attack", heldItemStack: undefined });
await tick(2);
check("a blow takes the captain's hands off the wheel", played(usopp, "clear", a0).some((x) => x[3] === "truepiece_ship") && !played(usopp, "helm", a0).length);
await tick(16);
check("then they go back", played(usopp, "helm", a0).length === 1);
F.grantFruit(usopp, "seiryu");
F.grantFruit(robin, "seiryu");
await tick(5);
const cow = spawn("minecraft:cow", { x: ship._loc.x, y: 64, z: ship._loc.z + 12 });
cow._physics = false;
a0 = H.played.length;
const base = Object.keys(F.FRUITS.seiryu.moves).find((id) => !F.MOVES[id].form && !F.MOVES[id].toggle && F.MOVES[id].lv <= 1);
look(usopp, { x: 0, y: 0, z: 1 });
look(robin, { x: 0, y: 0, z: 1 });
check("the captain can use a skill aboard", F.cast(usopp, base) === true, base);
check("and the crew from their benches", F.cast(robin, base) === true);
await tick(2);
check("the captain lets go of the wheel for it", played(usopp, "clear", a0).some((x) => x[3] === "truepiece_ship"));
await tick(40);
check("skills never hit the ship", ship._valid && !ship._dmg.length);
cow.remove();

const rival = mkPlayer("Buggy", { x: X, y: 64, z: 0 });
await join(rival);
place(rival, ship._loc.x + 3, 64, ship._loc.z);
rival._sneak = true;
await hit(rival, ship);
check("nobody else can pack it up", ship._valid && ship._eprops["truepiece:open"] === 1 && /Only Nami/.test(lastBar(rival)), lastBar(rival));
place(nami, ship._loc.x + 3, 64, ship._loc.z);
nami._sneak = true;
await hit(nami, ship);
check("the owner can't while anyone is aboard", ship._valid && ship._eprops["truepiece:open"] === 1 && /get off/.test(lastBar(nami)), lastBar(nami));
for (const p of [usopp, robin, franky, brook]) await dismount(p);
await tick(6);
nami._sneak = false;
await hit(nami, ship);
check("a plain hit only tells how", ship._valid && /Sneak and hit/.test(lastBar(nami)));
nami._sneak = true;
await hit(nami, ship);
check("sneak and hit folds the sails", ship._valid && ship._eprops["truepiece:open"] === 0);
await tick(10);
check("someone who boards meanwhile keeps it", (await board(brook, ship)) && true);
await tick(5);
check("and the sails open again", ship._valid && ship._eprops["truepiece:open"] === 1 && slotOf(nami, "copper_narwhal") < 0);
await dismount(brook);
await tick(6);
await hit(nami, ship);
await tick(30);
check("then it goes back into the owner's bag", !ship._valid && slotOf(nami, "copper_narwhal") >= 0 && /Packed up/.test(lastBar(nami)));
check("and leaves the Logbook's list", !S.fleet(nami).length && !S.afloat().length);
nami._sneak = false;

place(nami, X + 0.5, 64, -1.5);
hold(nami, ITEM, slotOf(nami, "copper_narwhal"));
await tick(12);
await use(nami, ITEM);
await tick(4);
ship = live()[0];
check("it launches again", !!ship);
hold(rival, ITEM);
place(rival, X + 0.5, 64, -1.5);
rival._sneak = false;
await use(rival, ITEM);
await tick(4);
const other = live().find((e) => e !== ship);
const apart = other ? speedOf(ship._loc, other._loc) : 0;
check("a second ship finds its own berth", !!other && apart > 2.8, [apart, lastBar(rival), items(rival), rival._loc, ship._loc, ship._rot.y]);
check("each with its own owner", S.fleet(nami).length === 1 && S.fleet(rival).length === 1);

ship._loc = { x: X + 0.5, y: LINE - kind.draught, z: 40 };
other._loc = { x: X + 0.5, y: LINE - kind.draught, z: 60 };
other._rot.y = 90;
await tick(6);
await board(nami, ship);
look(nami, { x: 0, y: 0, z: 1 });
steer(nami, 1, 0);
let closest = 99;
for (let i = 0; i < 120; i++) {
  await tick(1);
  closest = Math.min(closest, speedOf(ship._loc, other._loc));
}
check("ships don't sail through each other", closest > 4 && ship._loc.z < 60, closest);
steer(nami, 0, 0);
await tick(60);
other._loc = { x: X + 40, y: LINE - kind.draught, z: 100 };
await tick(6);

ship._loc = { x: X + 0.5, y: LINE - kind.draught, z: 20 };
ship._rot.y = 0;
C.setSetting("ship_speed", 2);
steer(nami, 1, 0);
await tick(70);
from = { ...ship._loc };
await tick(10);
check("the world's ship speed doubles it", near(speedOf(ship._loc, from, 10), 1, 0.02), speedOf(ship._loc, from, 10));
C.setSetting("ship_speed", undefined);
steer(nami, 0, 0);
await tick(80);

setBlock(X, 64, 50, "minecraft:oak_fence");
setBlock(X, 63, 50, "minecraft:oak_fence");
let through = 0;
for (const [x, dx] of [[-0.9, 0], [-0.5, 0], [0, 0], [0.4, 0], [0.8, 0], [1.3, 0], [-4, 1], [5, -1]]) {
  ship._loc = { x: X + 0.5 + x, y: LINE - kind.draught, z: dx ? 47 : 40 };
  ship._rot.y = 0;
  await tick(4);
  look(nami, { x: dx * 0.6, y: 0, z: 1 });
  steer(nami, 1, 0);
  for (let i = 0; i < 80; i++) {
    await tick(1);
    const y = rad(ship._rot.y);
    const inside = kind.deck.some(([f, r]) => Math.floor(ship._loc.x - Math.sin(y) * f - Math.cos(y) * r) === X && Math.floor(ship._loc.z + Math.cos(y) * f - Math.sin(y) * r) === 50);
    if (inside) through++;
  }
  steer(nami, 0, 0);
  await tick(70);
}
check("not even a single post gets through the hull", through === 0, through);
setBlock(X, 64, 50, "minecraft:air");
setBlock(X, 63, 50, "minecraft:water");

ship._loc = { x: X + 0.5, y: LINE - kind.draught, z: 20 };
ship._rot.y = 0;
await tick(5);
H.becalmed = true;
look(nami, { x: 1, y: 0, z: 1 });
steer(nami, 1, 0);
from = { ...ship._loc };
await tick(80);
check("if pushes don't move it, it is moved directly", speedOf(ship._loc, from) > 15 && near(wrap(ship._rot.y + 45), 0, 1) && ship._riders.includes(nami), speedOf(ship._loc, from));
H.becalmed = false;
steer(nami, 0, 0);
await tick(80);

ship._loc = { x: X + 0.5, y: LINE - kind.draught, z: 40 };
await tick(5);
fillBlocks(X - 60, X + 60, 63, 63, 0, 120, "minecraft:air");
await tick(30);
check("the ship sinks with the water", near(ship._loc.y, LINE - 1 - kind.draught, 0.01), ship._loc.y);
fillBlocks(X - 60, X + 60, 62, 62, 0, 120, "minecraft:stone");
fillBlocks(X - 60, X + 60, 62, 62, 0, 120, "minecraft:air");
await tick(60);
const dry = ship._loc.y;
steer(nami, 1, 0);
from = { ...ship._loc };
await tick(40);
check("without water it lies on the ground and can't sail", near(dry, 62, 0.35) && speedOf(ship._loc, from) < 1e-6, { dry });
steer(nami, 0, 0);
water(X - 60, X + 60, 0, 120);
await tick(80);
check("and it rises with the water", near(ship._loc.y, LINE - kind.draught, 0.02), ship._loc.y);

await dismount(nami);
await tick(6);
const parked = { ...ship._loc };
const saved = S.fleet(nami)[0];
check("getting off notes where it lies", near(saved.at.x, parked.x, 0.6) && near(saved.at.z, parked.z, 0.6));

const old = spawn(TYPE, { x: X - 30.5, y: LINE - kind.draught, z: 30 });
old._eprops["truepiece:run"] = 0.7;
old._eprops["truepiece:helm"] = -0.5;
await tick(25);
check("a ship from a saved world opens its sails and stops", old._eprops["truepiece:open"] === 1 && old._eprops["truepiece:run"] === 0 && old._eprops["truepiece:helm"] === 0);
check("one nobody owns can be packed by anyone", S.mayPack(rival, S.afloat().find((s) => s.e === old)));
await fire("w.entityDie", { deadEntity: old, damageSource: { cause: "selfDestruct" } });
old.remove();
await tick(2);
check("a killed ship drops itself", bp.components["minecraft:loot"].table === "loot_tables/entities/ship_narwhal.json" && json("behavior_pack/loot_tables/entities/ship_narwhal.json").pools[0].entries[0].name === ITEM);
await fire("w.entityDie", { deadEntity: other, damageSource: { cause: "selfDestruct" } });
other.remove();
await tick(2);
check("and leaves its owner's list", !S.fleet(rival).length);

const chef = mkPlayer("Sanji", { x: X + 0.5, y: 64, z: -1.5 });
await join(chef);
chef._mode = "Creative";
place(chef, X + 30.5, 64, -1.5);
hold(chef, ITEM);
await use(chef, ITEM);
await tick(4);
check("in creative the item stays", live().length === 2 && slotOf(chef, "copper_narwhal") >= 0);
const dinghy = live().find((e) => e !== ship);
await board(chef, dinghy);
await use(chef, ITEM);
await tick(1);
check("nobody launches a ship from a ship", live().length === 2 && /Get off/.test(lastBar(chef)));
await dismount(chef);
chef._sneak = true;
await hit(chef, dinghy);
await tick(30);
check("packing it in creative doesn't pile up copies", !dinghy._valid && items(chef).filter((x) => x.includes("copper_narwhal")).length === 1);
chef._sneak = false;

const fullBag = S.afloat().find((s) => s.e === ship);
place(nami, ship._loc.x + 3, 64, ship._loc.z);
for (let i = 0; i < 36; i++) if (!nami._inv.getItem(i)) nami._inv.setItem(i, new ItemStack("minecraft:stick", 64));
S.packUp(nami, fullBag);
await tick(30);
let drop = H.entities.find((e) => e._valid && e.typeId === "truepiece:drop");
check("with a full bag the ship lands on the ground in 3D", !ship._valid && drop?._eprops["truepiece:kind"] === SHIP_BASE + SHIP_KINDS.indexOf(ITEM) && /Copper Narwhal/.test(drop.nameTag), drop?._eprops);
for (let i = 0; i < 36; i++) if (nami._inv.getItem(i)?.typeId === "minecraft:stick") nami._inv.setItem(i, undefined);
place(nami, drop._loc.x, drop._loc.y, drop._loc.z);
await tick(40);
check("walking into it picks it up", !drop._valid && slotOf(nami, "copper_narwhal") >= 0);

place(nami, X + 0.5, 64, -1.5);
hold(nami, ITEM, slotOf(nami, "copper_narwhal"));
await tick(12);
await use(nami, ITEM);
await tick(4);
ship = live()[0];
choose(/^Ships/, nami.name);
choose(/^Copper Narwhal/, nami.name);
choose(/^Pack it up/, nami.name);
await M.openHub(nami);
const hub = lastForm("Nami", /TruePiece Logbook/);
check("the hub counts your ships", buttonsOf(hub).some((b) => /^Ships\n1 at sea/.test(b.text)), buttonsOf(hub).map((b) => b.text));
const ships = lastForm("Nami", /^Ships$/);
check("the Ships page shows yours", factsOf(ships)["At sea"] === "1 ship" && factsOf(ships).Speed === "×1" && buttonsOf(ships).some((b) => /^Copper Narwhal\n1 ship on the water/.test(b.text)), factsOf(ships));
const page = lastForm("Nami", /^Copper Narwhal$/);
check("a ship's page shows its recipe and where yours is", kind.recipe.every((r) => r.split(" · ").every((x) => page._body.includes(x))) && /blocks away, at/.test(bare(page._body)) && !buttonsOf(page).some((b) => /^Take one|^Give me/.test(b.text)), page._body);
await tick(30);
check("and packs it up from there", !ship._valid && slotOf(nami, "copper_narwhal") >= 0);

hold(nami, ITEM, slotOf(nami, "copper_narwhal"));
await use(nami, ITEM);
await tick(4);
ship = live()[0];
place(nami, X + 0.5, 64, -300);
choose(/^Ships/, nami.name);
choose(/^Copper Narwhal/, nami.name);
await M.openHub(nami);
const away = lastForm("Nami", /^Copper Narwhal$/);
check("from afar it says where to look instead", /Get closer/.test(away._body) && !buttonsOf(away).some((b) => /^Pack/.test(b.text)), away._body);
ship._valid = false;
await tick(25);
check("a ship out of loaded range keeps its place on the list", S.fleet(nami).length === 1 && !S.fleet(nami)[0].live);
ship._valid = true;
await tick(25);
choose(/^Guide/, nami.name);
choose(/^Ships/, nami.name);
await M.openHub(nami);
const sail = lastForm("Nami", /^Ships$/)._body;
check("the Guide explains launching, sailing and packing up", ["on open water to launch it", "board it like any boat", "takes the wheel", "pull back", "sneak to get off", "Nothing can sink a ship", "only you can pack it up"].every((t) => sail.includes(t)), sail);
check("every menu icon exists", !iconsExist().length, iconsExist());

const op = mkPlayer("Dragon", { x: X, y: 64, z: -40 });
op.commandPermissionLevel = 2;
op.playerPermissionLevel = 2;
await join(op);
check("the ship enum lists every ship", JSON.stringify(reg.enums["truepiece:ship"]) === JSON.stringify(["copper_narwhal"]));
let r = await command(reg, "truepiece:giveship", op, [robin, franky], "copper_narwhal");
check("/truepiece:giveship hands ships out", r.status === 0 && [robin, franky].every((p) => slotOf(p, "copper_narwhal") >= 0 && /You received the/.test(msgs(p))));
check("it refuses an unknown ship", (await command(reg, "truepiece:giveship", op, [robin], "raft")).status !== 0);
check("players can't run it", (await command(reg, "truepiece:giveship", usopp, [usopp], "copper_narwhal")).message === "permission denied");
choose(/^Admin Panel/, op.name);
choose(/^Ships/, op.name);
choose(/^Take the Copper Narwhal/, op.name);
await M.openHub(op);
check("an admin can take one from the panel", slotOf(op, "copper_narwhal") >= 0);
choose(/^Admin Panel/, op.name);
choose(/^Players/, op.name);
choose(/^Brook/, op.name);
choose(/^Give a ship/, op.name);
await M.openHub(op);
check("or hand one to a player", slotOf(brook, "copper_narwhal") >= 0 && /Gave the .*Copper Narwhal.* to Brook/.test(msgs(op)));

const counted = H.dim("minecraft:overworld").getBlock;
let calls = 0;
H.dim("minecraft:overworld").getBlock = function (l) {
  calls++;
  return counted.call(this, l);
};
await board(brook, ship);
look(brook, { x: 0.3, y: 0, z: 1 });
steer(brook, 1, 0);
calls = 0;
await tick(40);
const perTick = calls / 40;
steer(brook, 0, 0);
await dismount(brook);
await tick(100);
calls = 0;
await tick(40);
check("a sailing ship looks at few blocks, a resting one hardly any", perTick < 70 && calls / 40 < 4, { perTick, resting: calls / 40 });
delete H.dim("minecraft:overworld").getBlock;
await flush();

done();
