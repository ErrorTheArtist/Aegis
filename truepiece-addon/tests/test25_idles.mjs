import { readFileSync, readdirSync } from "node:fs";
import { join as pjoin } from "node:path";
import { H, ROOT, boot, check, done, fire, join, look, mkPlayer, spawn, steer, tick } from "./harness.mjs";

const seeded = (n) => () => {
  n = (n * 1103515245 + 12345) % 2147483648;
  return n / 2147483648;
};
Math.random = seeded(7);

await boot();
const F = await import("./fruits.mjs");
const C = await import("./core.mjs");
const K = await import("./kaido.mjs");
const P = await import("./pose_data.mjs");
const readJson = (...f) => JSON.parse(readFileSync(pjoin(ROOT, ...f), "utf8"));
const anims = {};
for (const f of readdirSync(pjoin(ROOT, "resource_pack", "animations"))) Object.assign(anims, readJson("resource_pack", "animations", f).animations ?? {});

const HYBRID_STOP = "!q.is_item_name_any('slot.armor.chest', 0, 'truepiece:seiryu_scales')";
const NAMES = Object.keys(P.IDLES.hybrid);
const p = mkPlayer("Zoro", { x: 0.5, y: 64, z: 0.5 });
const pal = mkPlayer("Pal", { x: 4.5, y: 64, z: 0.5 });
look(p, { x: 0, y: 0, z: 1 });
F.grantFruit(p, "seiryu");
F.setLevel(p, 60);
await tick(2);
const rows = (controller, from = 0) => H.played.slice(from).filter(([id, , , c]) => id === p.id && c === controller).map(([, n, at, , to, stop]) => ({ n: n.replace("animation.truepiece.player.", ""), at, to, stop }));
const stances = (from) => rows("truepiece_stance", from).filter((r) => r.n === "hybrid_stance");
const idles = (from) => rows("truepiece_idle", from).filter((r) => r.n !== "clear");

check("the hybrid has four gestures of its own", NAMES.length === 4 && NAMES.every((n) => P.IDLES.hybrid[n] > 40 && anims[`animation.truepiece.player.${n}`]), P.IDLES);
F.cast(p, "seiryu_hybrid");
await tick(14);
check("no stance while the hybrid still rises", !stances().length);
await tick(32);
check("then it takes its own standing pose", stances().length === 1 && stances()[0].stop === HYBRID_STOP && stances()[0].to.sort().join() === "Pal,Zoro", stances());
await tick(40);
check("which is sent once", stances().length === 1);
let n = H.played.length;
await tick(400);
const seen = idles(n);
check("standing still, it moves on its own", seen.length >= 2 && seen.every((r) => NAMES.includes(r.n)), seen);
check("never the same gesture twice in a row", seen.every((r, i) => !i || r.n !== seen[i - 1].n), seen);
check("one gesture ends before the next starts", seen.every((r, i) => !i || r.at - seen[i - 1].at >= P.IDLES.hybrid[seen[i - 1].n]), seen);
check("walking, sneaking or hitting cuts a gesture short", seen.every((r) => r.stop.startsWith(HYBRID_STOP) && /modified_move_speed/.test(r.stop) && /is_sneaking/.test(r.stop) && /attack_time/.test(r.stop)), seen[0]);

steer(p, 1, 0);
await tick(12);
n = H.played.length;
await tick(400);
check("no gestures on the move", !idles(n).length, idles(n));
steer(p, 0, 0);
await tick(80);
check("nor right after stopping", !idles(n).length, idles(n));
p._sneak = true;
await tick(20);
n = H.played.length;
await tick(300);
check("nor while sneaking", !idles(n).length, idles(n));
p._sneak = false;

n = H.played.length;
check("a skill", F.cast(p, "hybrid_kamaitachi"));
await tick(1);
check("puts the stance away", rows("truepiece_stance", n).some((r) => r.n === "clear") && !stances(n).length);
await tick(40);
check("and it comes back after the skill", stances(n).length === 1, stances(n));

n = H.played.length;
const late = mkPlayer("Late", { x: 300.5, y: 64, z: 0.5 });
await tick(20);
check("someone far away isn't sent it", !stances(n).length);
late._loc = { x: 8.5, y: 64, z: 0.5 };
await tick(12);
check("someone who comes near gets it alone", stances(n).length === 1 && stances(n)[0].to.join() === "Late", stances(n));
n = H.played.length;
F.cast(p, "seiryu_hybrid");
await tick(4);
check("leaving the form ends the pose", F.formOf(p) === "" && rows("truepiece_stance", n).some((r) => r.n === "clear"), rows("truepiece_stance", n));
n = H.played.length;
await tick(300);
check("human Zoro stands like any player", !stances(n).length && !idles(n).length);

const client = readJson("resource_pack", "entity", "kaido.entity.json")["minecraft:client_entity"].description;
const missing = Object.entries(client.animations).filter(([, id]) => id.startsWith("animation.") && !anims[id]);
check("every animation Kaido uses exists", !missing.length, missing);
const ac = readJson("resource_pack", "animation_controllers", "kaido.animation_controllers.json").animation_controllers;
const used = Object.values(ac).flatMap((c) => Object.values(c.states).flatMap((s) => (s.animations ?? []).flatMap((a) => (typeof a === "string" ? [a] : Object.keys(a)))));
check("and every one his controllers play", used.every((a) => client.animations[a]), used.filter((a) => !client.animations[a]));
check("both controllers run", client.scripts.animate.includes("forms") && client.scripts.animate.includes("idles") &&
  Object.values(client.animations).filter((a) => ac[a]).length === 2);
const human = ac["controller.animation.truepiece.kaido"].states.human.animations;
check("he has a relaxed stance, a fighting stance and his club on the shoulder", ["stand", "ready", "brace", "carry"].every((a) => human.includes(a)), human);
const waits = ac["controller.animation.truepiece.kaido_idle"].states;
const gestures = Object.keys(waits).filter((s) => s !== "default");
check("four gestures in every form", ["hy_", "dr_"].every((f) => gestures.filter((g) => g.startsWith(f)).length === 4) && gestures.length === 12, gestures);
check("every gesture can start and ends by itself or when he moves", gestures.every((g) => waits.default.transitions.some((t) => t[g]) &&
  waits[g].transitions.some((t) => /!v\.calm/.test(t.default) && /all_animations_finished/.test(t.default)) && !anims[client.animations[g]].loop));
check("his hybrid stands and stretches like the fruit's", NAMES.every((k) => Object.values(client.animations).includes(`animation.truepiece.player.${k}`)) &&
  client.animations.hy_stance === "animation.truepiece.player.hybrid_stance");
check("and his dragon floats like the fruit's", Object.keys(P.IDLES.dragon).every((k) => Object.values(client.animations).includes(`animation.truepiece.player.${k}`)) &&
  ac["controller.animation.truepiece.kaido"].states.dragon.animations.some((a) => a.dr_stance) && client.animations.dr_stance === "animation.truepiece.player.dragon_stance");

const O = { x: 5000.5, y: 64, z: 5000.5 };
const momo = mkPlayer("Momo", { ...O });
await join(momo);
await tick(6);
momo.setGameMode("Creative");
let k = momo.dimension.spawnEntity("truepiece:kaido", { x: O.x, y: 64, z: O.z + 10 });
await tick(30);
const alert = () => k._eprops["truepiece:alert"];
check("with nobody to fight he stands at ease", alert() === false);
momo.setGameMode("Survival");
await tick(12);
check("he takes his fighting stance when he sees a foe", alert() === true);
momo.setGameMode("Creative");
await tick(80);
check("and relaxes when the foe is gone", alert() === false);
momo.setGameMode("Survival");
await tick(12);
const saved = spawn("truepiece:kaido", { x: O.x + 400, y: 64, z: O.z });
saved._eprops["truepiece:alert"] = true;
await fire("w.entitySpawn", { entity: saved, cause: "Loaded" });
check("a saved Kaido loads at ease", saved._eprops["truepiece:alert"] === false && !!K.emperorOf(saved));

done();
