import fs from "node:fs";
import { forms, answers } from "@minecraft/server-ui";
import { world } from "@minecraft/server";
import { boot, commands, damage, player, spawn, step, H } from "./harness.mjs";

await boot({ paths: true });
const { PAGES } = await import("./record.mjs");
const { stateOf } = await import("./mahoraga.mjs");
const { swear } = await import("./traits.mjs");
const { choose } = await import("./paths.mjs");
const p = Object.assign(player({ x: 4, y: 64, z: 9 }), { name: "errorlegend", playerPermissionLevel: 2 });
const q = Object.assign(player({ x: -4, y: 64, z: 12 }), { name: "Kasumi" });
const b = spawn("jujutsu:mahoraga", { x: 0, y: 64, z: 0 });
Object.defineProperty(stateOf(b), "free", { get: () => Infinity, set: () => {} });
stateOf(b).adapt = { blows: { lv: 2, sum: 34 }, fire: { lv: 1, sum: 12 }, projectiles: { lv: 0, sum: 61 } };
b.hp = 512;
const say = (x, d) => x.setDynamicProperty("deeds", JSON.stringify(d));
say(p, { dealt: 6480, best: 31, taken: 512, hits: 688, wins: 3, solo: 1, quick: 4980, falls: 4, turns: 9, seen: { extermination: 14, severance: 9, whirl: 11, descent: 6, uproot: 8 }, struck: { extermination: 3, whirl: 5 }, seals: { meeting: 1, blood: 1, turn: 2, sever: 3, sky: 4, victory: 6, alone: 9 } });
say(q, { dealt: 1220, best: 14, taken: 900, hits: 102, wins: 1, solo: 0, quick: 9000, falls: 6, turns: 2, seen: { whirl: 3 }, struck: {}, seals: { meeting: 1, blood: 2, victory: 6 } });
const out = {};
const keep = (n) => {
  const f = forms.at(-1).form;
  out[n] = { title: f.heading, body: f.words, items: f.items };
};
for (const [n, picks] of [["fork", []], ["become_sorcerer", [/^Jujutsu/]], ["become_curse", [/^Cursed/]]]) {
  const r = player({ x: 60, y: 64, z: 60 });
  answers.length = 0;
  answers.push(...picks, new Promise(() => {}));
  choose(r);
  for (let i = 0; i < 8; i++) await new Promise((go) => setImmediate(go));
  keep(n);
  r.isValid = false;
}
answers.length = 0;
await PAGES.record(p);
keep("unsworn");
swear(p, "sorcerer");
swear(q, "curse");
if (world.getDay() + 1 !== p.dyn.path_day) throw new Error("the day is wrong");
p.dyn.clan = "gojo";
p.dyn.clan_day = 1;
const jobs = { contents: ["contents"], mahoraga: ["mahoraga"], adapt: ["adapt"], wheel: ["wheel"], record: ["record"], path: ["path"], clan: ["clan"], eyes: ["eyes"], blood: ["blood", p.id], clans: ["topic", "clans"], domain: ["topic", "domain"], paths: ["topic", "paths"], energy: ["topic", "energy"], bars: ["topic", "bars"], seals: ["seals"], seal: ["seal", "victory"], unseal: ["seal", "power"], sorcerers: ["sorcerers"],
  person: ["person", q.id], guide: ["guide"], topic: ["topic", "wheel"], settings: ["settings"], operator: ["operator"], command: ["command"], credits: ["credits"] };
for (const n of ["extermination", "severance", "whirl", "descent", "uproot", "judgement"]) jobs[n] = ["skill", n];
for (const n of ["infinity", "blue_step", "lapse_blue", "reversal_red", "hollow_purple", "unlimited_void"]) jobs[n] = ["art", n];
for (const [n, [page, ...rest]] of Object.entries(jobs)) {
  answers.length = 0;
  await PAGES[page](p, ...(["contents", "settings", "operator"].includes(page) ? [undefined, ...rest] : rest));
  keep(n);
}
await PAGES.path(q);
keep("path_curse");
fs.writeFileSync(process.argv[2], JSON.stringify(out));
