import { GameMode, HudElement, ItemStack } from "@minecraft/server";
import { existsSync, readFileSync, readdirSync } from "node:fs";
import { join as pjoin } from "node:path";
import { bare, boot, buttonsOf, check, choose, command, done, factsOf, fill, fire, flush, iconsExist, join, lastBar, lastForm, look, mkPlayer, msgs, paint, pick, recharge, ROOT, spawn, tick, useSkill } from "./harness.mjs";

const reg = await boot();
const C = await import("./core.mjs");
const F = await import("./fruits.mjs");
const S = await import("./stats.mjs");
const U = await import("./hud.mjs");
const M = await import("./menu.mjs");
const A = await import("./admin.mjs");
const CI = await import("./cinematic.mjs");
const UI = await import("./ui.mjs");
const L = await import("./hud_line.mjs");
const { HUD } = L;

const json = (f) => JSON.parse(readFileSync(pjoin(ROOT, f), "utf8"));
const near = (a, b, eps = 1e-6) => typeof a === "number" && Math.abs(a - b) < eps;
const ORIGIN = { x: 7000.5, y: 64, z: 0.5 };
const at = (dx, dz) => ({ x: ORIGIN.x + dx, y: 64, z: ORIGIN.z + dz });
const home = (p, loc) => {
  p._loc = { ...loc };
  p._vel = { x: 0, y: 0, z: 0 };
  p._ground = true;
  p._peak = loc.y;
};
const still = (typeId, loc) => {
  const e = spawn(typeId, loc);
  e._physics = false;
  return e;
};
const lineOf = (p) => p._hudTitles.at(-1)?.[0];
const METERS = Object.keys(HUD.bars);
const hudOf = (p) => {
  const v = L.decode(lineOf(p));
  return v && { ...v, ...Object.fromEntries(METERS.map((k) => [k, L.read(k, v[k])])) };
};
const about = (m, share) => Math.abs(m.share - share) <= 0.02;
const sentSince = (p, n) => p._hudTitles.slice(n);
const worn = (p, slot) => p._equip[slot]?.typeId;
const blow = (p, by, amount, cause = "entityAttack") => {
  p._lastHurt = -99;
  p.applyDamage(amount, by ? { cause, damagingEntity: by } : { cause });
  return p._dmg.at(-1)?.applied;
};
const op = mkPlayer("Admin", at(-40, 0));
op.commandPermissionLevel = 2;
op.playerPermissionLevel = 2;

check("max HP and energy run from 100 at level 1 to 1100 at level 100", S.statMax(1) === 100 && S.statMax(100) === 1100 && S.statMax(50) === 595 &&
  S.STAT_CAP === 1100 && S.MAX_PLV === 100);
check("every level raises them and needs more XP", Array.from({ length: 99 }, (_, i) => i + 1).every((lv) => S.statMax(lv + 1) > S.statMax(lv) && S.pxpNeeded(lv + 1) > S.pxpNeeded(lv)));
check("the level settings are world settings", ["hud", "energy_cost", "energy_regen", "level_xp"].every((k) => C.SETTINGS[k]) &&
  C.SETTINGS.hud.def === true && C.SETTINGS.energy_cost.def === 1 && C.SETTINGS.energy_regen.def === 1 && C.SETTINGS.level_xp.def === 1);
check("costs follow the recharge and the unlock", S.baseCost(F.MOVES.seiryu_kaifu) === 25 && S.baseCost(F.MOVES.seiryu_bolo) === 30 &&
  S.baseCost(F.MOVES.seiryu_hybrid) === 120 && S.baseCost(F.MOVES.wado_lion) > 0 && Object.values(F.MOVES).every((m) => S.baseCost(m) > 0 && S.baseCost(m) <= 180));
check("Pika's flights pay as they fly", F.MOVES.pika_mirror.paid === true && F.MOVES.light_flight.paid === true);

const round = Object.fromEntries(HUD.fields.map(([k, w], i) => [k, "abcdefgh"[i % 8].repeat(Math.max(1, w - 2))]));
Object.assign(round, { show: "y", hp: L.bar("hp", 0.41, "p"), xp: 17, hpx: "HP 1012/1100", fdx: "Food 6", mc: "EN 150", c3: "88" });
for (const [k, w] of HUD.fields) if (!HUD.texts.includes(k) && !HUD.steps.includes(k)) round[k] = String(round[k]).slice(0, w);
const enc = L.encode(round);
const dec = L.decode(enc);
check("the HUD data is one fixed-width line", enc.length === HUD.length && enc.startsWith(HUD.tag) && /^[\x20-\x7e]+$/.test(enc), enc);
check("and reads back field by field", HUD.fields.every(([k]) => dec[k] === round[k]), [dec, round]);
const digits = [];
const noDigit = (line) => {
  let at = HUD.tag.length;
  for (const [k, w] of HUD.fields) {
    if (/\d/.test(line[at])) digits.push([k, line.substr(at, w)]);
    at += w;
  }
};
noDigit(enc);
const lengths = [];
for (const k of METERS) {
  const b = HUD.bars[k];
  for (let n = 0; n <= L.longest(k); n++) {
    const got = L.read(k, L.pixels(k, n, "x"));
    if (got.n !== n || got.tint !== (n ? "x" : "")) lengths.push([k, n, got]);
  }
  if (b.bits.reduce((x, y) => x + y, 0) < b.span - 1) lengths.push([k, "too short"]);
}
check("a bar's letters add up to every length, pixel by pixel", !lengths.length, lengths.slice(0, 4));
check("a bar is only empty at 0 and only full at the top", L.steps("hp", 0.0001) === 1 && L.steps("hp", 0.9999) === L.longest("hp") - 1 && L.steps("hp", 0) === 0 && L.steps("hp", 1) === L.longest("hp"));

const defs = json("resource_pack/ui/_ui_defs.json");
const ui = json("resource_pack/ui/truepiece_hud.json");
const screen = json("resource_pack/ui/hud_screen.json");
const added = (path) => screen[path]?.modifications?.find((m) => m.array_name === "controls");
const names = (path) => (added(path)?.value ?? []).map((c) => Object.keys(c)[0]);
const bottom = ui.hud.offset[1] + ui.hud.size[1];
check("the HUD's UI file is registered", defs.ui_defs.includes("ui/truepiece_hud.json") && ui.namespace === "truepiece_hud" && screen.namespace === "hud");
check("it sits in the top left corner", names("root_panel").includes("truepiece_hud@truepiece_hud.hud") && ui.hud.anchor_from === "top_left" && ui.hud.anchor_to === "top_left" &&
  ui.hud.offset.every((v) => v >= 0 && v <= 4) && Object.keys(ui.hud.controls[0])[0] === "tp_data@truepiece_hud.data", [names("root_panel"), ui.hud.offset]);
check("in every vanilla layout, hidden only with the game's own HUD", !ui.hud.bindings && !ui.skills.bindings);
check("coordinates and chat start below it", added("root_panel/chat_stack").operation === "insert_front" && names("root_panel/chat_stack").join() ===
  "tp_data@truepiece_hud.data,tp_gap@truepiece_hud.gap,tp_gap_rest@truepiece_hud.gap_rest" && ui.gap.size[1] + ui.gap_rest.controls[1].room.size[1] >= bottom, [ui.gap.size, ui.gap_rest.controls, bottom]);
check("the boss bar is left as the game draws it", !Object.keys(screen).some((k) => k.includes("boss")) && !Object.keys(ui).some((k) => k.includes("boss")));
const exprs = [...(JSON.stringify(ui) + JSON.stringify(screen)).matchAll(/"source_property_name":"((?:[^"\\]|\\.)*)"/g)].map((m) => JSON.parse(`"${m[1]}"`));
const nodes = [];
const visit = (c, name, up) => {
  nodes.push({ name, c, up });
  for (const entry of c.controls ?? []) for (const [k, kid] of Object.entries(entry)) if (!k.includes("@")) visit(kid, k, c);
};
for (const k of ["hud", "skills", "gap", "gap_rest", "doll"]) visit(ui[k], k);
const asks = nodes.flatMap(({ name, c, up }) => (c.bindings ?? []).filter((b) => b.source_control_name).map((b) => ({ name, b, up })));
check("every binding asks the data one question: no and, or, not or second comparison", asks.length > 200 && asks.every(({ b }) => !/\b(and|or|not)\b/.test(b.source_property_name) && (b.source_property_name.match(/ = /g) ?? []).length <= 1),
  asks.filter(({ b }) => /\b(and|or|not)\b/.test(b.source_property_name)).slice(0, 3));
check("no picture is chosen by a binding, which the game never loads", nodes.every(({ c }) => c.type !== "image" || /^textures\//.test(c.texture)) && !JSON.stringify([ui, screen]).includes('"#texture"'));
check("every binding has its own data control beside it", asks.every(({ b, up }) => !up || up.controls.some((e) => Object.keys(e)[0] === `${b.source_control_name}@truepiece_hud.data`)), asks.filter(({ b, up }) => up && !up.controls.some((e) => Object.keys(e)[0].startsWith(b.source_control_name))).slice(0, 2));
check("every binding is plain ASCII", exprs.every((e) => /^[\x20-\x7e]*$/.test(e)));
check("the paper doll moves below it", ui.doll.offset[1] >= bottom + 10 && ["centered_gui_elements", "not_centered_gui_elements"].every((g) =>
  names(g).join() === "tp_vanilla@truepiece_hud.data,tp_doll@truepiece_hud.doll") && screen.hud_player_renderer.bindings[0].source_property_name === `((#preserved_text - '${HUD.tag}y') = #preserved_text)`, ui.doll.offset);
check("the hearts, hunger, armour and effect icons are the game's own files", !["heart_renderer", "hunger_renderer", "armor_renderer", "root_panel/mob_effects_renderer"].some((k) => k in screen));
check("titles carrying the HUD data are never shown", ["title_frame/title", "title_frame/title_background", "subtitle_frame/subtitle", "subtitle_frame/subtitle_background"].every((k) =>
  JSON.stringify(screen[`hud_title_text/${k}`]).includes(`'${HUD.marker}'`)));
const reads = [...(JSON.stringify(ui) + JSON.stringify(screen)).matchAll(/\('%\.(\d+)s' \* \((#\w+) - \('%\.(\d+)s' \* \2\)\)\)/g)];
const fieldAt = (k) => {
  let at = HUD.tag.length;
  for (const [name, w] of HUD.fields) {
    if (k < at + w) return { name, w, in: k - at };
    at += w;
  }
  return {};
};
const whole = new Set(METERS.concat("mr", "mn"));
check("every binding reads a real field of the data line", reads.length > 200 && reads.every((m) => {
  const f = fieldAt(Number(m[3]));
  return whole.has(f.name) ? Number(m[1]) === 1 : f.in === 0 && Number(m[1]) === f.w;
}), reads.length);
const size = (f) => {
  const b = readFileSync(f);
  return [b.readUInt32BE(16), b.readUInt32BE(20)];
};
const wanted = new Set();
const badSize = [];
for (const { name, c } of nodes.filter((n) => n.c.type === "image")) {
  const reel = c.uv ? ui[c.uv.split(".")[1]] : undefined;
  const f = pjoin(ROOT, "resource_pack", `${c.texture}.png`);
  if (c.texture.includes("/hud/")) wanted.add(`${c.texture}.png`);
  if (!existsSync(f)) badSize.push([name, c.texture, "missing"]);
  else {
    const [w, h] = size(f);
    const [fw, fh] = c.uv_size ?? [w, h];
    if (w !== fw * (reel?.frame_count ?? 1) || h !== fh || (reel && reel.frame_step !== fw) || Math.abs(fw / fh - c.size[0] / c.size[1]) > 1e-6) badSize.push([name, c.texture, w, h]);
  }
}
check("every picture of the bars and the menu exists at its size", !badSize.length, badSize.slice(0, 5));
const HUD_TEX = "textures/ui/truepiece/hud";
const files = readdirSync(pjoin(ROOT, "resource_pack", HUD_TEX), { recursive: true }).map(String).filter((f) => f.endsWith(".png")).map((f) => `${HUD_TEX}/${f}`);
check("and none is left unused", files.length === wanted.size && files.every((f) => wanted.has(f)), files.filter((f) => !wanted.has(f)).slice(0, 5));

const nami = mkPlayer("Nami", at(0, 0));
home(nami, at(0, 0));
await join(nami);
await tick(10);
check("the HUD waits a moment after joining", nami._hudTitles.length === 0);
await tick(14);
let h = hudOf(nami);
check("then the HUD shows full bars", h?.show === "y" && h.hp.share === 1 && h.hpt.share === 1 && h.hpx === "HP 100/100" && h.en.share === 1 && h.enx === "EN 100/100" &&
  h.enk.n === 0 && h.fd.share === 1 && h.fdx === "Food 20" && h.lv === "Lv.1" && h.xp === 0 && h.ar === "" && h.arm === "n" && h.low === "n" && h.hp.tint === "n", h);
const HEARTS = [HudElement.Health, HudElement.Hunger, HudElement.Armor];
const hearts = (p) => HEARTS.filter((e) => !p._gone.has(e)).length;
check("and the game's own hearts, hunger and armour go away, nothing else", hearts(nami) === 0 && nami._gone.size === 3, [...nami._gone]);
const wide = (line, re, tint) => paint(line, "hud").filter((x) => re.test(x.texture) && (!tint || x.color?.join() === tint.join())).reduce((n, x) => n + x.w, 0);
const RED = ui.hud.controls.map((e) => e.hp_fill).find(Boolean).controls.map((e) => Object.entries(e)[0]).find(([k]) => k === "p64_n")[1].color;
const full = wide(lineOf(nami), /^hud\/hp\//, RED);
check("the UI draws that line as full bars, the wheel, the level and three labels", full >= HUD.bars.hp.span && ["hud/back", "hud/front", "hud/wheel", "hud/flag", "hud/sea"].every((t) => paint(lineOf(nami), "hud").filter((x) => x.texture === t).length === 1) &&
  ["Lv.1", "HP 100/100", "EN 100/100", "Food 20"].every((t) => paint(lineOf(nami), "hud").some((x) => x.text === t)) && !paint(lineOf(nami), "hud").some((x) => /shield|spin|low|absorb|flash/.test(x.texture)) && paint(lineOf(nami), "skills").length === 0,
  paint(lineOf(nami), "hud").map((x) => x.text || x.texture));
check("HUD data never lands in the visible titles", nami._titles.length === 0 && !nami._bars.some((b) => b.includes(HUD.marker)));
let n0 = nami._hudTitles.length;
await tick(30);
check("nothing is sent while nothing changes", nami._hudTitles.length === n0);

const zombie = still("minecraft:zombie", at(0, 6));
blow(nami, zombie, 10);
await tick(2);
h = hudOf(nami);
check("a hit drops the HP bar and leaves a trail", about(h.hp, 0.5) && h.hpt.share === 1 && h.hpx === "HP 50/100", h);
check("half the health is half the red", Math.abs(wide(lineOf(nami), /^hud\/hp\//, RED) / full - 0.5) < 0.03, wide(lineOf(nami), /^hud\/hp\//, RED));
await tick(60);
h = hudOf(nami);
check("the trail catches up", h.hpt.n === h.hp.n, h);
nami._hp = 4;
await tick(2);
check("low HP pulses", hudOf(nami).low === "y");
nami.addEffect("poison", 200, { amplifier: 0 });
await tick(2);
check("poison tints the bar", hudOf(nami).hp.tint === "p");
nami.addEffect("wither", 200, { amplifier: 0 });
await tick(2);
check("wither wins over poison", hudOf(nami).hp.tint === "w");
nami.removeEffect("poison");
nami.removeEffect("wither");
nami.addEffect("absorption", 200, { amplifier: 0 });
await tick(2);
check("absorption shows a golden rim", hudOf(nami).abs === "y");
nami.removeEffect("absorption");
nami._hp = 20;
nami._armor = 15;
nami._food = 6;
nami._sat = 2;
nami.addEffect("hunger", 200, { amplifier: 0 });
await tick(8);
h = hudOf(nami);
check("armour, hunger and saturation show", h.ar === "15" && h.arm === "y" && about(h.fd, 0.3) && about(h.sat, 0.1) && h.fdx === "Food 6" && h.fd.tint === "h", h);
nami.removeEffect("hunger");
nami._armor = 0;
nami._food = 20;
nami._sat = 5;
await tick(8);
check("no armour hides the armour badge", hudOf(nami).ar === "" && hudOf(nami).arm === "n");
nami._max = 40000;
nami._hp = 40000;
await tick(2);
check("a health number too long for its label drops the max", hudOf(nami).hpx === "HP 200000", hudOf(nami).hpx);
nami._max = 20;
nami._hp = 20;
await tick(2);

C.setSetting("energy_cost", 1);
F.grantFruit(nami, "seiryu");
await tick(4);
pick(nami, "seiryu_kaifu");
await tick(2);
h = hudOf(nami);
check("holding the power previews the picked skill's cost on the energy bar", h.enk.tint === "y" && h.enk.share === 1 && about(h.en, 0.75), h);
let e0 = S.energyOf(nami);
await useSkill(nami, "seiryu_kaifu");
check("casting spends the skill's energy", near(S.energyOf(nami), e0 - 25, 0.01), S.energyOf(nami));
S.drain(nami, S.energyOf(nami) - 5);
F.resetCooldowns(nami);
await tick(2);
h = hudOf(nami);
check("a skill you can't pay for flashes red", h.enk.tint === "x" && h.en.n === 0, h);
e0 = S.energyOf(nami);
await useSkill(nami, "seiryu_kaifu");
check("and is refused", /Not enough energy/.test(lastBar(nami)) && /25 needed, 5 left/.test(lastBar(nami)) && F.cooldownLeft(nami, "seiryu_kaifu") === 0 &&
  near(S.energyOf(nami), e0, 0.01), lastBar(nami));
e0 = S.energyOf(nami);
await tick(20);
check("energy comes back during a fight", near(S.energyOf(nami) - e0, 3.5, 0.75), S.energyOf(nami) - e0);
await tick(100);
e0 = S.energyOf(nami);
await tick(20);
check("twice as fast out of a fight", near(S.energyOf(nami) - e0, 7, 0.75), S.energyOf(nami) - e0);

F.setLevel(nami, 100);
await tick(4);
F.resetCooldowns(nami);
e0 = Math.floor(S.energyOf(nami));
await useSkill(nami, "seiryu_hybrid");
check("a form that costs more than your bar needs a full bar", F.formOf(nami) === "" && new RegExp(`100 needed, ${e0} left`).test(lastBar(nami)), lastBar(nami));
S.refill(nami);
await useSkill(nami, "seiryu_hybrid");
check("a full bar pays for it", F.formOf(nami) === "hybrid" && S.energyOf(nami) < 1, [F.formOf(nami), S.energyOf(nami)]);
await tick(22);
e0 = S.energyOf(nami);
await useSkill(nami, "seiryu_hybrid");
check("leaving a form is free", F.formOf(nami) === "" && near(S.energyOf(nami), e0, 0.01), [F.formOf(nami), e0, S.energyOf(nami)]);

nami.selectedSlotIndex = 5;
nami.setGameMode(GameMode.Creative);
await tick(4);
check("creative keeps the HUD, since skills still cost energy there", hudOf(nami).show === "y");
nami.setGameMode(GameMode.Spectator);
await tick(4);
check("spectator hides the HUD", hudOf(nami).show === "n" && METERS.every((k) => hudOf(nami)[k].n === 0) && paint(lineOf(nami), "hud").length === 0 && hearts(nami) === 3, paint(lineOf(nami), "hud"));
n0 = nami._hudTitles.length;
nami._hp = 10;
await tick(30);
check("and sends nothing more", nami._hudTitles.length === n0);
nami.setGameMode(GameMode.Survival);
nami._hp = 20;
await tick(4);
check("survival brings it back", hudOf(nami).show === "y" && hearts(nami) === 0);

C.pset(nami, "hud", false);
U.refreshHud(nami);
check("switching it off sends one last hidden line and gives the hearts back", hudOf(nami).show === "n" && hearts(nami) === 3);
n0 = nami._hudTitles.length;
blow(nami, zombie, 3);
await tick(30);
check("then nothing while it's off", nami._hudTitles.length === n0);
C.pset(nami, "hud", true);
U.refreshHud(nami);
check("switching it on shows it at once", hudOf(nami).show === "y" && hearts(nami) === 0);
C.setSetting("hud", false);
await tick(4);
check("the world setting hides it for everyone", hudOf(nami).show === "n" && !U.hudOn(nami) && hearts(nami) === 3);
C.setSetting("hud", true);
await tick(4);
check("and brings it back", hudOf(nami).show === "y");

const film = { name: "hud_test", length: 1.5, titles: [{ t: 0.5, text: "Hello", sub: "", stay: 0.3, fin: 0, fout: 0 }] };
n0 = nami._hudTitles.length;
check("a film starts", CI.playFilm(nami, film, {}));
check("the HUD hides the moment it starts", nami._hudTitles.length === n0 + 1 && hudOf(nami).show === "n");
blow(nami, zombie, 3);
await tick(25);
check("nothing interrupts the film's titles", nami._hudTitles.length === n0 + 1 && nami._titles.some(([t]) => t === "Hello"), nami._hudTitles.slice(n0));
await tick(10);
check("the film ended", !CI.watching(nami));
const n1 = nami._hudTitles.length;
await tick(10);
check("the HUD comes back a moment after the film", nami._hudTitles.length > n1 && hudOf(nami).show === "y" && hearts(nami) === 0 && nami._gone.size === 3, nami._hudTitles.slice(n1));

const kiza = mkPlayer("Kiza", at(20, 0));
home(kiza, at(20, 0));
await join(kiza);
await tick(12);
F.grantFruit(kiza, "pika");
F.setLevel(kiza, 5);
await tick(4);
look(kiza, { x: 0, y: 0.3, z: 1 });
await useSkill(kiza, "pika_mirror");
check("nothing is paid before the orb forms", S.energyOf(kiza) === 100);
await tick(5);
const start = S.costOf(F.MOVES.pika_mirror);
check("the orb forms and pays the start", worn(kiza, "Chest") === "truepiece:pika_orb" && near(S.energyOf(kiza), 100 - start, 1.5), [worn(kiza, "Chest"), S.energyOf(kiza)]);
e0 = S.energyOf(kiza);
await tick(40);
check("flying uses energy every second", S.energyOf(kiza) < e0 - 4 && near(S.flightDrain(kiza), 7), [e0, S.energyOf(kiza)]);
S.refill(kiza);
S.drain(kiza, 40);
e0 = S.energyOf(kiza);
await fire("w.itemStopUse", { source: kiza, itemStack: new ItemStack("truepiece:power_pika", 1), useDuration: 0 });
check("landing doesn't charge the flight again", worn(kiza, "Chest") !== "truepiece:pika_orb" && near(S.energyOf(kiza), e0, 1), [e0, S.energyOf(kiza)]);
for (let i = 0; i < 160 && !kiza._ground; i++) await tick(1);
await tick(70);
home(kiza, at(20, 0));
await useSkill(kiza, "pika_mirror");
await tick(5);
check("flying again", worn(kiza, "Chest") === "truepiece:pika_orb");
S.drain(kiza, S.energyOf(kiza) - 1);
await tick(22);
check("running out of energy lands you", worn(kiza, "Chest") !== "truepiece:pika_orb" && /ran out of energy/.test(msgs(kiza) + kiza._bars.join("\n")) &&
  recharge(kiza, "pika_mirror") === 60, [worn(kiza, "Chest"), recharge(kiza, "pika_mirror")]);

const usopp = mkPlayer("Usopp", at(40, 0));
home(usopp, at(40, 0));
await join(usopp);
await tick(25);
const zs = Array.from({ length: 8 }, (_, i) => still("minecraft:zombie", at(40 + i, 8)));
zs[0].applyDamage(6, { cause: "entityAttack", damagingEntity: usopp });
await flush();
check("levels stay put while level XP is off", S.pxpOf(usopp) === 0);
C.setSetting("level_xp", 1);
zs[1].applyDamage(6, { cause: "entityAttack", damagingEntity: usopp });
await flush();
check("hitting a mob gives level XP, fruit or not", near(S.pxpOf(usopp), 3), S.pxpOf(usopp));
for (const z of zs.slice(2)) z.applyDamage(12, { cause: "entityAttack", damagingEntity: usopp });
await flush();
check("up to a limit each second", near(S.pxpOf(usopp), 18), S.pxpOf(usopp));
await tick(21);
usopp._msgs.length = 0;
zs[2].applyDamage(100, { cause: "entityAttack", damagingEntity: usopp });
await flush();
await tick(1);
check("defeating a foe levels you up", S.plvOf(usopp) === 2 && /Level 2!/.test(msgs(usopp)) && S.maxEnergy(usopp) === 110 && near(S.energyOf(usopp), 110, 0.01),
  [S.plvOf(usopp), S.pxpOf(usopp), msgs(usopp)]);
await tick(2);
h = hudOf(usopp);
check("the level badge flashes and shows the new level", h.lv === "Lv.2" && h.lvf === "y" && h.xp === HUD.none && h.hpx === "HP 110/110" && paint(lineOf(usopp), "hud").some((x) => x.name === "wheel_spin"), h);
await tick(70);
check("then stops flashing", hudOf(usopp).lvf === "n");
C.setSetting("level_xp", 0);

S.setPlv(usopp, 100);
check("a level 100 player has 1100 HP and energy", S.hpOf(usopp).max === 1100 && S.hpOf(usopp).now === 1100 && S.maxEnergy(usopp) === 1100 && near(S.energyOf(usopp), 1100, 0.01));
const mob = blow(usopp, zs[3], 11);
check("mobs deal less to high levels", near(mob, 11 / Math.sqrt(11)), mob);
check("the HP number follows the scale", S.hpOf(usopp).now === Math.ceil(((20 - mob) * 1100) / 20 - 1e-6), S.hpOf(usopp));
const fall = blow(usopp, undefined, 4, "fall");
check("the world hurts everyone alike", near(fall, 4), fall);
usopp._hp = 20;
const sanji = mkPlayer("Sanji", at(44, 0));
home(sanji, at(44, 0));
await join(sanji);
await tick(2);
const low = blow(usopp, sanji, 6);
const high = blow(sanji, usopp, 3);
check("between players the higher level hits harder and takes less", near(low, 6 / Math.sqrt(11)) && near(high, 3 * Math.sqrt(11)), [low, high]);
S.setPlv(sanji, 100);
const even = blow(sanji, usopp, 3);
check("equal levels fight as before", near(even, 3), even);

await M.openHub(usopp);
const hub = lastForm("Usopp", /^TruePiece Logbook$/);
check("the Logbook shows level and HP", /Level 100 · HP [\d,]+ of 1,100/.test(bare(hub._body)), hub._body);
check("and a My Stats page", buttonsOf(hub).some((b) => /^My Stats\nLevel 100/.test(b.text)));
choose(/^My Stats/, "Usopp");
choose(/^Hide the bars/, "Usopp");
choose(/^Back/, "Usopp");
await M.openHub(usopp);
const stats = lastForm("Usopp", /^Level and Stats$/);
check("My Stats explains the numbers", /Mobs deal 30%/.test(bare(stats._body)) && factsOf(stats).Level === "100 of 100" && / of 1,100$/.test(factsOf(stats).Energy) && /a second$/.test(factsOf(stats).Recovery), [stats._body, factsOf(stats)]);
check("and switches the HUD", C.pget(usopp, "hud", true) === false && hudOf(usopp).show === "n");
choose(/^My Stats/, "Usopp");
choose(/^Show the bars/, "Usopp");
choose(/^Level and Stats\n/, "Usopp");
await M.openHub(usopp);
check("back on", C.pget(usopp, "hud", true) === true && hudOf(usopp).show === "y");
const guide = bare(lastForm("Usopp", /^Level and Stats$/)?._body);
check("the Guide explains levels", /1,100 at level 100/.test(guide) && /Levels don't change/.test(guide), guide);

choose(/^Settings/, "Usopp");
choose(/^TruePiece bars\nOn/, "Usopp");
await M.openHub(usopp);
await tick(2);
check("Settings has a switch for the bars", buttonsOf(lastForm("Usopp", /^Settings$/)).some((b) => /^TruePiece bars\nOff/.test(b.text)));
check("which hides them", C.pget(usopp, "hud", true) === false && hudOf(usopp).show === "n");
C.pset(usopp, "hud", true);
U.refreshHud(usopp);

choose(/^Skill Book/, "Nami");
choose(/Kaifu/, "Nami");
await M.openHub(nami);
const skill = lastForm("Nami", /^Kaifu$/);
check("a skill's page shows its energy cost", factsOf(skill).Energy === "25", factsOf(skill));

choose(/^Set level/, "Admin");
fill([50], "Admin");
await UI.nav(op, () => A.playerPage(op, usopp));
check("admins set levels from a player's page", S.plvOf(usopp) === 50 && /level 50/.test(msgs(op)) && /level is now 50/.test(msgs(usopp)), [S.plvOf(usopp), msgs(op)]);
let r = await command(reg, "truepiece:level", op, [usopp, sanji], 77);
check("/truepiece:level sets levels", r.status === 0 && S.plvOf(usopp) === 77 && S.plvOf(sanji) === 77 && S.maxEnergy(usopp) === S.statMax(77), r);
r = await command(reg, "truepiece:level", op, [usopp], 101);
check("only from 1 to 100", r.status === 1 && S.plvOf(usopp) === 77, r);
r = await command(reg, "truepiece:info", op, [usopp]);
check("/truepiece:info shows the level", /Usopp: level 77/.test(r.message), r.message);
check("every menu icon exists", iconsExist().length === 0, iconsExist());

for (const p of [nami, usopp, sanji, kiza]) for (const [line] of p._hudTitles) noDigit(line);
check("no field ever starts with a digit, which the game would read as a number", !digits.length, digits.slice(0, 5));

done();
