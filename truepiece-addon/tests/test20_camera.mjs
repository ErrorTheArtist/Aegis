import { H, boot, check, done, join, look, mkPlayer, setBlock, tick } from "./harness.mjs";

await boot();
const F = await import("./fruits.mjs");
const S = await import("./seiryu.mjs");
const W = await import("./wide.mjs");
const C = await import("./core.mjs");
const V = await import("./dragon_view.mjs");

const cams = (p) => p._cam.filter((c) => c.preset || c.at || c.clear);
const last = (p) => cams(p).at(-1);
const near = (a, b, tol) => Math.abs(a - b) <= tol;
const gap = (a, b) => Math.hypot(a.x - b.x, a.y - b.y, a.z - b.z);

async function dragon(name, x) {
  const p = mkPlayer(name, { x, y: 64, z: 0.5 });
  look(p, { x: 0, y: 0, z: 1 });
  F.grantFruit(p, "seiryu");
  F.setLevel(p, 90);
  await tick(2);
  return p;
}

const a = await dragon("Kaido", 0.5);
check("the wide camera is the first choice", W.viewOf(a) === 0 && W.VIEWS.length === 3);
check("Dragon Form", F.cast(a, "seiryu_dragon"));
await tick(60);
check("one camera command is enough for the preset", cams(a).length === 1 && last(a).preset === V.VIEW.preset, cams(a));
check("the camera is on", W.wideNow(a));

look(a, { x: 0, y: -0.2, z: 1 });
const from = { x: a._loc.x, y: a._loc.y, z: a._loc.z + 5 };
const dir = W.aimFrom(a, from, 48);
const v = a.getViewDirection();
const at = { x: a._loc.x + v.x * 48, y: a._loc.y + V.VIEW.up + v.y * 48, z: a._loc.z + v.z * 48 };
const want = { x: at.x - from.x, y: at.y - from.y, z: at.z - from.z };
const wl = Math.hypot(want.x, want.y, want.z);
check("shots go where the far camera looks", near(dir.x, want.x / wl, 0.02) && near(dir.y, want.y / wl, 0.02) && near(dir.z, want.z / wl, 0.02), [dir, want]);
look(a, { x: 0, y: 0, z: 1 });

S.chooseView(a, 2);
await tick(2);
check("the game's own camera can be chosen mid-flight", last(a).clear === true && !W.wideNow(a) && F.formOf(a) === "dragon");
const plain = W.aimFrom(a, from, 48);
check("and shots follow the plain view again", near(plain.z, 1, 1e-6));
S.chooseView(a, 1);
await tick(30);
const free = last(a);
check("the backup camera follows behind", !!free.at && near(gap(free.at, { x: a._loc.x, y: a._loc.y + V.VIEW.up, z: a._loc.z }), V.VIEW.radius, 1.5) && free.at.z < a._loc.z - 30, free);
check("it moves smoothly", free.ease === 0.1);
check("and looks the way you look", free.look.z > free.at.z && near(free.look.x, free.at.x, 0.01), free);
S.chooseView(a, 0);
await tick(5);
check("back to the first camera", last(a).preset === V.VIEW.preset);
const n = cams(a).length;
await tick(30);
check("the backup stops when it isn't used", cams(a).length === n, cams(a).slice(n));
a._water = true;
for (let y = 60; y < 76; y++) setBlock(Math.floor(a._loc.x), y, Math.floor(a._loc.z), "minecraft:water");
await tick(20);
check("the sea ends the form and the camera", F.formOf(a) === "" && last(a).clear === true, last(a));
a._water = false;
H.blocks.clear();
check("nothing is left behind", !C.pget(a, "wide", false) && !W.wideNow(a));

H.noPresets = true;
const b = await dragon("Yamato", 200.5);
check("Dragon Form without the preset", F.cast(b, "seiryu_dragon"));
await tick(50);
check("the backup takes over by itself", !!last(b).at && cams(b).length > 30 && !cams(b).some((c) => c.preset), last(b));
for (let y = 60; y < 100; y++) for (let x = 190; x < 212; x++) setBlock(x, y, Math.floor(b._loc.z) - 12, "minecraft:stone");
await tick(10);
check("it stays in front of a wall", last(b).at.z > Math.floor(b._loc.z) - 11.2, last(b).at);
H.blocks.clear();
await tick(60);
check("and pulls back again", b._loc.z - last(b).at.z > 38, [last(b).at, b._loc]);
check("leaving gives the camera back", F.cast(b, "seiryu_dragon") && last(b).clear === true);
const m = cams(b).length;
await tick(30);
check("and the backup stops", cams(b).length === m);
H.noPresets = false;

const c = await dragon("Momo", 400.5);
S.chooseView(c, 2);
check("Dragon Form with the game's own camera", F.cast(c, "seiryu_dragon"));
await tick(20);
check("leaves the camera alone", cams(c).length === 0, cams(c));
await tick(20);
F.cast(c, "seiryu_dragon");
check("start to end", cams(c).length === 0, cams(c));
S.chooseView(c, 0);
await tick(420);
F.cast(c, "seiryu_dragon");
await tick(5);
await join(c);
await tick(12);
check("a player who left as a dragon gets their camera back", last(c).clear === true && !C.pget(c, "wide", false), last(c));

done();
