import { H, boot, check, done, join, look, mkPlayer, setBlock, spawn, tick } from "./harness.mjs";
import { readFileSync, readdirSync } from "node:fs";

await boot();
const F = await import("./fruits.mjs");
const C = await import("./core.mjs");

const ROOT = process.env.TP_ROOT;
const P = "animation.truepiece.player.";
const ANIMS = JSON.parse(readFileSync(`${ROOT}/resource_pack/animations/truepiece_player.animation.json`, "utf8")).animations;
const FIRST = "v.is_first_person ? 1.0 : 0.0";
const has = (n) => !!ANIMS[P + n];
const SCRIPTS = `${ROOT}/behavior_pack/scripts`;

const named = new Set();
for (const f of readdirSync(SCRIPTS).filter((f) => f.endsWith(".js"))) {
  for (const [, n] of readFileSync(`${SCRIPTS}/${f}`, "utf8").matchAll(/\b(?:pose|act)\(p, "([a-z_0-9]+)"/g)) {
    if (n !== "clear") named.add(n);
  }
}
const all = [...named];
check("the scripts name over 60 skill poses", all.length >= 60, all.length);
check("every one has a body pose and first-person hands", all.every((n) => has(n) && has(`${n}.fp`)),
  all.filter((n) => !has(n) || !has(`${n}.fp`)));
check("the hands play only in first person and move only the arms", all.every((n) => {
  const a = ANIMS[`${P}${n}.fp`];
  return a?.blend_weight === FIRST && Object.keys(a.bones).every((b) => b === "rightArm" || b === "leftArm");
}));
check("the body poses never play in first person", all.every((n) => /v\.is_first_person/.test(ANIMS[P + n]?.blend_weight ?? "")),
  all.filter((n) => !/v\.is_first_person/.test(ANIMS[P + n]?.blend_weight ?? "")));
check("held poses hold on their last frame", ["guard", "dai_lotus", "ragna_rise"].every((n) =>
  ANIMS[P + n].loop === "hold_on_last_frame" && ANIMS[`${P}${n}.fp`].loop === "hold_on_last_frame"));
check("the Dragon Tail spin unwinds without spinning back", JSON.stringify(ANIMS[`${P}tail_spin`].bones.root.rotation["0.45"]) ===
  JSON.stringify({ pre: [0, 360, 0], post: [0, 0, 0] }), ANIMS[`${P}tail_spin`].bones.root.rotation["0.45"]);

const ORIGIN = { x: 1600.5, y: 64, z: 0.5 };
const home = (e) => {
  e._loc = { ...ORIGIN };
  e._vel = { x: 0, y: 0, z: 0 };
  e._ground = true;
  e._peak = ORIGIN.y;
};
let golem;
const freshGolem = () => {
  if (golem?._valid) golem.remove();
  golem = spawn("minecraft:iron_golem", { x: ORIGIN.x, y: 64, z: ORIGIN.z + 4 });
  golem._physics = false;
};

C.setSetting("cutscenes", false);
for (let x = -2; x <= 2; x++) for (let y = 64; y <= 67; y++) setBlock(Math.floor(ORIGIN.x) + x, y, Math.floor(ORIGIN.z) + 12, "minecraft:stone");
const WAIT = { hybrid_ragnaraku: 70 };
const p = mkPlayer("Poser", { ...ORIGIN });
look(p, { x: 0, y: 0, z: 1 });
await join(p);
await tick(12);

const since = (from, k) => H.played.slice(from).filter(([id, , , c]) => id === p.id && c === k).map(([, n]) => n.slice(P.length));
async function cast(id, wait = 40) {
  home(p);
  look(p, { x: 0, y: 0, z: 1 });
  freshGolem();
  F.resetCooldowns(p);
  const from = H.played.length;
  const ok = F.cast(p, id);
  await tick(wait);
  return { ok, body: since(from, "truepiece_form"), hands: since(from, "truepiece_fp") };
}

const seen = {};
for (const fid of ["seiryu", "hito", "nika", "daibutsu"]) {
  F.grantFruit(p, fid);
  F.setLevel(p, 100);
  await tick(2);
  const moves = Object.entries(F.MOVES).filter(([, m]) => m.fruit === fid);
  const bad = [];
  const run = async (id) => {
    const r = await cast(id, WAIT[id]);
    const body = r.body.filter((n) => n !== "clear");
    seen[id] = body;
    if (!r.ok || !body.length || !body.every((n) => r.hands.some((h) => new RegExp(`^${n}\\.fp\\d*$`).test(h)))) bad.push([id, r.ok, r.body.join(), r.hands.join()]);
  };
  for (const [id, m] of moves) if (!m.form && !m.toggle) await run(id);
  for (const [tid, t] of moves) {
    if (!t.toggle || t.toggle === "walk") continue;
    if (t.toggle === "monster") await cast("hito_rumble", 2);
    await run(tid);
    for (const [id, m] of moves) if (m.form === t.toggle) await run(id);
    if (F.formOf(p)) F.endForm(p, "toggle");
    await tick(20);
  }
  const count = moves.filter(([, m]) => m.toggle !== "walk" && m.form !== "walk").length;
  check(`all ${count} ${fid} skills play a body pose and first-person hands`, bad.length === 0 && moves.every(([id, m]) =>
    m.toggle === "walk" || m.form === "walk" || seen[id]), JSON.stringify(bad));
}

check("each Seiryu skill has its own pose", ["bolo", "kaifu", "clouds", "bagua", "tatsumaki", "roar", "dragon_roar", "kamaitachi", "tail_spin",
  "dragon_breath", "dragon_rake", "dragon_whirl"].every((n) => Object.values(seen).some((b) => b.includes(n))));
check("Ragnaraku leaps, then slams down on landing", seen.hybrid_ragnaraku.join() === "ragna_rise,ragna_slam", seen.hybrid_ragnaraku);
check("Heavy Gong throws its own hoof punch", seen.heavy_gong.join() === "gong", seen.heavy_gong);
check("Kokutei Roseo is one flowing pose", seen.heavy_roseo.join() === "roseo", seen.heavy_roseo);
check("Brain Point, Rumble Ball and Horn Point have poses", seen.hito_scope.join() === "scope" && seen.hito_rumble.join() === "rumble" &&
  seen.hito_horn.join() === "horn");
check("every Gear's skills move the hands too", ["nika_gear2", "nika_gear4", "nika_gear5", "nika_toon"].every((id) => seen[id].length));

F.grantFruit(p, "hito");
F.setLevel(p, 100);
await tick(2);
let r = await cast("hito_guard", 110);
check("Guard Point curls up, then lets go when it ends", r.body.join() === "guard,clear" && r.hands.join() === "guard.fp,clear", r);
await cast("hito_guard", 10);
r = await cast("hito_cross", 100);
check("a skill cast during Guard Point keeps its own pose when the guard ends", r.body.join() === "cross" && r.hands.join() === "cross.fp", r);

done();
