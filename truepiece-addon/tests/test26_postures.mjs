import { readFileSync, readdirSync } from "node:fs";
import { join as pjoin } from "node:path";
import { ItemStack } from "@minecraft/server";
import { H, ROOT, boot, check, done, fire, join, look, mkPlayer, spawn, steer, tick, useSkill } from "./harness.mjs";

let seed = 7;
Math.random = () => {
  seed = (seed * 1103515245 + 12345) % 2147483648;
  return seed / 2147483648;
};

await boot();
const F = await import("./fruits.mjs");
const C = await import("./core.mjs");
const P = await import("./pose_data.mjs");
const K = await import("./kizaru.mjs");
C.setSetting("cutscenes", false);
const readJson = (...f) => JSON.parse(readFileSync(pjoin(ROOT, ...f), "utf8"));
const anims = {};
for (const f of readdirSync(pjoin(ROOT, "resource_pack", "animations"))) Object.assign(anims, readJson("resource_pack", "animations", f).animations ?? {});
const acs = {};
for (const f of readdirSync(pjoin(ROOT, "resource_pack", "animation_controllers"))) Object.assign(acs, readJson("resource_pack", "animation_controllers", f).animation_controllers);

const short = (n) => n.replace("animation.truepiece.player.", "");
const rows = (p, controller, from) => H.played.slice(from).filter(([id, , , c]) => id === p.id && c === controller).map(([, n, at, , to, stop]) => ({ n: short(n), at, to, stop }));
const FORMS = [
  { kind: "heavy", fruit: "hito", cast: "hito_heavy", chest: "hito_fur", skill: "heavy_gong" },
  { kind: "monster", fruit: "hito", cast: "hito_monster", chest: "hito_monster_body", skill: "monster_roar", first: "hito_rumble" },
  { kind: "bound", fruit: "nika", cast: "nika_gear4", chest: "nika_bound_body" },
  { kind: "sun", fruit: "nika", cast: "nika_gear5", chest: "nika_sun_body" },
  { kind: "golden", fruit: "daibutsu", cast: "dai_golden", chest: "daibutsu_body" },
  { kind: "great", fruit: "daibutsu", cast: "dai_great", chest: "daibutsu_great", skill: "great_palm" },
  { kind: "light", fruit: "pika", cast: "pika_light", chest: "pika_light_body", skill: "light_sword" },
  { kind: "dragon", fruit: "seiryu", cast: "seiryu_dragon", chest: "seiryu_dragon_body" },
];

const kinds = Object.keys(P.IDLES).sort().join();
check("every worn form has a set of gestures", kinds === ["hybrid", ...FORMS.map((f) => f.kind)].sort().join(), kinds);
for (const [kind, list] of Object.entries(P.IDLES)) {
  const names = Object.keys(list);
  check(`${kind}: four gestures, each its own animation as long as the script thinks`, names.length === 4 &&
    names.every((n) => anims[`animation.truepiece.player.${n}`] && Math.abs(anims[`animation.truepiece.player.${n}`].animation_length * 20 - list[n]) <= 1.01), list);
  const a = anims[`animation.truepiece.player.${kind}_stance`];
  check(`${kind}: a standing pose that loops, never in first person`, a?.loop === true && /is_first_person/.test(a.blend_weight), a?.blend_weight);
}
const shapes = Object.keys(P.IDLES).map((k) => JSON.stringify(anims[`animation.truepiece.player.${k}_stance`].bones));
check("no two forms stand alike", new Set(shapes).size === shapes.length);

let x = 0;
for (const f of FORMS) {
  x += 400;
  const p = mkPlayer(`P_${f.kind}`, { x: x + 0.5, y: 64, z: 0.5 });
  look(p, { x: 0, y: 0, z: 1 });
  await join(p);
  await tick(8);
  F.grantFruit(p, f.fruit);
  F.setLevel(p, 100);
  await tick(2);
  if (f.first) {
    F.cast(p, f.first);
    await tick(2);
  }
  let n = H.played.length;
  check(`${f.kind}: the form starts`, F.cast(p, f.cast), F.formOf(p));
  await tick(60);
  const stance = `${f.kind}_stance`;
  const stood = rows(p, "truepiece_stance", n).filter((r) => r.n === stance);
  check(`${f.kind}: it takes its standing pose`, stood.length === 1 && stood[0].to.includes(p.name) && stood[0].stop.includes(`truepiece:${f.chest}`), stood);
  n = H.played.length;
  await tick(460);
  const seen = rows(p, "truepiece_idle", n).filter((r) => r.n !== "clear");
  check(`${f.kind}: standing still, it moves on its own`, seen.length >= 2 && seen.every((r) => r.n in P.IDLES[f.kind]) && F.formOf(p) !== "", [seen.map((r) => r.n), F.formOf(p)]);
  steer(p, 1, 0);
  await tick(12);
  n = H.played.length;
  await tick(260);
  check(`${f.kind}: no gestures on the move`, !rows(p, "truepiece_idle", n).some((r) => r.n !== "clear"), rows(p, "truepiece_idle", n));
  steer(p, 0, 0);
  if (f.skill) {
    n = H.played.length;
    check(`${f.kind}: a skill`, F.cast(p, f.skill), F.formOf(p));
    await tick(2);
    check(`${f.kind}: puts the pose away`, rows(p, "truepiece_stance", n)[0]?.n === "clear" && !rows(p, "truepiece_stance", n).some((r) => r.n === stance), rows(p, "truepiece_stance", n));
    await tick(80);
    check(`${f.kind}: which comes back after it`, rows(p, "truepiece_stance", n).at(-1)?.n === stance, rows(p, "truepiece_stance", n));
  }
  if (f.kind === "light") {
    n = H.played.length;
    check("light: flying as an orb", (await useSkill(p, "light_flight")) === "used");
    await tick(30);
    check("light: an orb has no standing pose", !rows(p, "truepiece_stance", n).some((r) => r.n === stance) && p._equip.Chest?.typeId === "truepiece:pika_orb", rows(p, "truepiece_stance", n));
    await fire("w.itemStopUse", { source: p, itemStack: new ItemStack("truepiece:power_pika", 1), useDuration: 0 });
    await tick(60);
    check("light: it stands again after landing", rows(p, "truepiece_stance", n).at(-1)?.n === stance, rows(p, "truepiece_stance", n));
  }
  n = H.played.length;
  F.endForm(p, "toggle");
  await tick(4);
  check(`${f.kind}: leaving the form ends the pose`, F.formOf(p) === "" && rows(p, "truepiece_stance", n).at(-1)?.n === "clear", rows(p, "truepiece_stance", n));
  n = H.played.length;
  await tick(260);
  check(`${f.kind}: and the gestures`, !rows(p, "truepiece_stance", n).some((r) => r.n === stance) && !rows(p, "truepiece_idle", n).some((r) => r.n !== "clear"));
}

const wired = (file, ac, count) => {
  const client = readJson("resource_pack", "entity", `${file}.entity.json`)["minecraft:client_entity"].description;
  const states = acs[ac].states;
  const gestures = Object.keys(states).filter((s) => s !== "default");
  check(`${file}: every animation it names exists`, Object.values(client.animations).every((id) => anims[id] || acs[id]), client.animations);
  check(`${file}: ${count} gestures, started and ended by its controller`, gestures.length === count && client.scripts.animate.includes("idles") && client.animations.idles === ac &&
    gestures.every((g) => client.animations[g] && !anims[client.animations[g]].loop && states.default.transitions.some((t) => t[g]) && /!v\.calm/.test(states[g].transitions[0].default)), gestures);
  const pre = client.scripts.pre_animation.join(" ");
  check(`${file}: it counts how long it stands still`, ["v.calm =", "v.still =", "v.beat =", "v.pick ="].every((v) => pre.includes(v)) && client.scripts.initialize.some((v) => v.startsWith("v.first =")));
  return client;
};
const deer = wired("reindeer", "controller.animation.truepiece.reindeer_idle", 4);
check("the reindeer has a standing pose that fades as it walks", deer.scripts.animate.includes("stand") && /v\.move/.test(anims["animation.truepiece.reindeer.stand"].blend_weight));
const kz = wired("kizaru", "controller.animation.truepiece.kizaru_idle", 6);
check("Kizaru stands at ease, on guard and as light", ["stand", "ready", "brace", "lit"].every((a) => kz.scripts.animate.includes(a) && anims[kz.animations[a]].loop));

const O = { x: 9000.5, y: 64, z: 9000.5 };
const borsa = mkPlayer("Borsa", { ...O });
await join(borsa);
await tick(6);
borsa.setGameMode("Creative");
const k = borsa.dimension.spawnEntity("truepiece:kizaru", { x: O.x, y: 64, z: O.z + 10 });
await tick(30);
const alert = () => k._eprops["truepiece:alert"];
check("with nobody to fight Kizaru keeps his hands in his pockets", alert() === false);
borsa.setGameMode("Survival");
await tick(12);
check("he raises a finger when he sees a foe", alert() === true);
borsa.setGameMode("Creative");
await tick(80);
check("and relaxes when the foe is gone", alert() === false);
const saved = spawn("truepiece:kizaru", { x: O.x + 400, y: 64, z: O.z });
saved._eprops["truepiece:alert"] = true;
await fire("w.entitySpawn", { entity: saved, cause: "Loaded" });
check("a saved Kizaru loads at ease", saved._eprops["truepiece:alert"] === false);

done();
