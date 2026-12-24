import { GameMode, ItemStack } from "@minecraft/server";
import { existsSync, readFileSync } from "node:fs";
import { join as pjoin } from "node:path";
import { H, ROOT, boot, check, choose, command, done, fill, fire, flush, iconsExist, join, lastBar, lastForm, look, mkPlayer, msgs, slotOf, spawn, tick, use } from "./harness.mjs";

const reg = await boot();
const C = await import("./core.mjs");
const F = await import("./fruits.mjs");
const S = await import("./stats.mjs");
const U = await import("./hud.mjs");
const M = await import("./menu.mjs");
const A = await import("./admin.mjs");
const CI = await import("./cinematic.mjs");
const UI = await import("./ui.mjs");
const { HUD } = await import("./hud_layout.mjs");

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
const hudOf = (p) => U.decode(p._hudTitles.at(-1)?.[0]);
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

const round = { marker: HUD.marker, v: HUD.version, show: "1", hp: 41, hpt: 66, hpc: "p", low: "1", abs: "0", hpx: "512/1100", en: 7, enb: 3, ent: 9,
  enc: "n", enk: "y", enx: "80/1100", fd: 6, sat: 2, fdc: "h", fdx: "6", lv: "100", xp: 40, lvf: "1", ar: "15" };
const enc = U.encode(round);
const dec = U.decode(enc);
check("the HUD data is one fixed-width line", enc.length === HUD.length && enc.startsWith(HUD.marker) && /^[\x20-\x7e]+$/.test(enc), enc);
check("and reads back field by field", HUD.fields.every(([k]) => dec[k] === round[k]), dec);

const defs = json("resource_pack/ui/_ui_defs.json");
const ui = json("resource_pack/ui/truepiece_hud.json");
const screen = json("resource_pack/ui/hud_screen.json");
const PARENTS = { desktop: "centered_gui_elements_at_bottom_middle", touch: "centered_gui_elements_at_bottom_middle_touch", pocket: "not_centered_gui_elements" };
check("the HUD's UI file is registered", defs.ui_defs.includes("ui/truepiece_hud.json") && ui.namespace === "truepiece_hud" && screen.namespace === "hud");
check("it is drawn in every vanilla layout, with its data beside it", Object.entries(PARENTS).every(([k, parent]) => {
  const added = screen[parent]?.modifications?.[0];
  const names = (added?.value ?? []).map((c) => Object.keys(c)[0]);
  return added?.operation === "insert_back" && names.includes(`truepiece_hud_${k}@truepiece_hud.${k}`) && names.includes("tp_vanilla@truepiece_hud.data") && ui[k];
}));
check("the vanilla hearts, hunger and armour hide only while the HUD shows", ["heart_renderer", "hunger_renderer", "armor_renderer"].every((r) => {
  const b = screen[r]?.modifications?.[0]?.value ?? [];
  return b.some((x) => x.source_control_name === "tp_vanilla" && x.resolve_sibling_scope) && b.some((x) => x.target_property_name === "#visible" && /^\(#\w+ and not /.test(x.source_property_name));
}));
check("titles carrying the HUD data are never shown", ["hud_title_text/title_frame/title", "hud_title_text/subtitle_frame/subtitle"].every((k) => JSON.stringify(screen[k]).includes(`'${HUD.marker}'`)));
const offs = new Map();
{
  let k = HUD.marker.length;
  for (const [, w] of HUD.fields) {
    offs.set(`${w}@${k}`, true);
    k += w;
  }
}
const uiText = JSON.stringify(ui);
const reads = [...uiText.matchAll(/\('%\.(\d+)s' \* \(#preserved_text - \('%\.(\d+)s' \* #preserved_text\)\)\)/g)];
check("every binding reads a real field of the data line", reads.length > 100 && reads.every((m) => offs.has(`${m[1]}@${m[2]}`)), reads.length);
const steps = { bar: HUD.fill, food: HUD.food, sat: HUD.food, ring: HUD.ring };
const missingTex = [];
for (const layout of Object.keys(PARENTS)) {
  for (const entry of ui[layout].controls) {
    const [, c] = Object.entries(entry)[0];
    if (c.texture && !existsSync(pjoin(ROOT, "resource_pack", `${c.texture}.png`))) missingTex.push(c.texture);
    for (const b of c.bindings ?? []) {
      const m = b.target_property_name === "#texture" && /^\('(textures\/ui\/truepiece\/hud\/(\w+)\/)' \+/.exec(b.source_property_name);
      if (!m) continue;
      for (let i = 0; i <= steps[m[2]]; i++) {
        const f = `${m[1]}${String(i).padStart(2, "0")}`;
        if (!existsSync(pjoin(ROOT, "resource_pack", `${f}.png`))) missingTex.push(f);
      }
    }
  }
}
check("every texture and every step of every bar exists", !missingTex.length, [...new Set(missingTex)].slice(0, 5));

const nami = mkPlayer("Nami", at(0, 0));
home(nami, at(0, 0));
await join(nami);
await tick(10);
check("the HUD waits a moment after joining", nami._hudTitles.length === 0);
await tick(14);
let h = hudOf(nami);
check("then the HUD shows full bars", h?.show === "1" && h.hp === HUD.fill && h.hpt === HUD.fill && h.hpx === "100/100" && h.en === HUD.fill && h.enx === "100/100" &&
  h.enk === "n" && h.fd === 20 && h.fdx === "20" && h.lv === "1" && h.xp === 0 && h.ar === "" && h.low === "0" && h.hpc === "n", h);
check("HUD data never lands in the visible titles", nami._titles.length === 0 && !nami._bars.some((b) => b.includes(HUD.marker)));
let n0 = nami._hudTitles.length;
await tick(30);
check("nothing is sent while nothing changes", nami._hudTitles.length === n0);

const zombie = still("minecraft:zombie", at(0, 6));
blow(nami, zombie, 10);
await tick(2);
h = hudOf(nami);
check("a hit drops the HP bar and leaves a trail", h.hp === Math.round(HUD.fill / 2) && h.hpt === HUD.fill && h.hpx === "50/100", h);
await tick(60);
h = hudOf(nami);
check("the trail catches up", h.hpt === h.hp, h);
nami._hp = 4;
await tick(2);
check("low HP pulses", hudOf(nami).low === "1");
nami.addEffect("poison", 200, { amplifier: 0 });
await tick(2);
check("poison tints the bar", hudOf(nami).hpc === "p");
nami.addEffect("wither", 200, { amplifier: 0 });
await tick(2);
check("wither wins over poison", hudOf(nami).hpc === "w");
nami.removeEffect("poison");
nami.removeEffect("wither");
nami.addEffect("absorption", 200, { amplifier: 0 });
await tick(2);
check("absorption shows a golden rim", hudOf(nami).abs === "1");
nami.removeEffect("absorption");
nami._hp = 20;
nami._armor = 15;
nami._food = 6;
nami._sat = 2;
nami.addEffect("hunger", 200, { amplifier: 0 });
await tick(8);
h = hudOf(nami);
check("armour, hunger and saturation show", h.ar === "15" && h.fd === 6 && h.sat === 2 && h.fdx === "6" && h.fdc === "h", h);
nami.removeEffect("hunger");
nami._armor = 0;
nami._food = 20;
nami._sat = 5;
await tick(8);
check("no armour hides the armour badge", hudOf(nami).ar === "");

C.setSetting("energy_cost", 1);
F.grantFruit(nami, "seiryu");
await tick(4);
nami.selectedSlotIndex = slotOf(nami, "seiryu_kaifu");
await tick(2);
h = hudOf(nami);
check("holding a skill previews its cost on the energy bar", h.enk === "y" && h.en === HUD.fill && h.enb === Math.round(HUD.fill * 0.75), h);
let e0 = S.energyOf(nami);
await use(nami, "truepiece:seiryu_kaifu");
check("casting spends the skill's energy", near(S.energyOf(nami), e0 - 25, 0.01), S.energyOf(nami));
S.drain(nami, S.energyOf(nami) - 5);
F.resetCooldowns(nami);
await tick(2);
h = hudOf(nami);
check("a skill you can't pay for flashes red", h.enk === "x" && h.enb === 0, h);
e0 = S.energyOf(nami);
await use(nami, "truepiece:seiryu_kaifu");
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
await use(nami, "truepiece:seiryu_hybrid");
check("a form that costs more than your bar needs a full bar", F.formOf(nami) === "" && new RegExp(`100 needed, ${e0} left`).test(lastBar(nami)), lastBar(nami));
S.refill(nami);
await use(nami, "truepiece:seiryu_hybrid");
check("a full bar pays for it", F.formOf(nami) === "hybrid" && S.energyOf(nami) < 1, [F.formOf(nami), S.energyOf(nami)]);
await tick(22);
e0 = S.energyOf(nami);
await use(nami, "truepiece:seiryu_hybrid");
check("leaving a form is free", F.formOf(nami) === "" && near(S.energyOf(nami), e0, 0.01), [F.formOf(nami), e0, S.energyOf(nami)]);

nami.setGameMode(GameMode.Creative);
await tick(4);
check("creative hides the HUD", hudOf(nami).show === "0");
n0 = nami._hudTitles.length;
nami._hp = 10;
await tick(30);
check("and sends nothing more", nami._hudTitles.length === n0);
nami.setGameMode(GameMode.Survival);
nami._hp = 20;
await tick(4);
check("survival brings it back", hudOf(nami).show === "1");

C.pset(nami, "hud", false);
U.refreshHud(nami);
check("switching it off sends one last hidden line", hudOf(nami).show === "0");
n0 = nami._hudTitles.length;
blow(nami, zombie, 3);
await tick(30);
check("then nothing while it's off", nami._hudTitles.length === n0);
C.pset(nami, "hud", true);
U.refreshHud(nami);
check("switching it on shows it at once", hudOf(nami).show === "1");
C.setSetting("hud", false);
await tick(4);
check("the world setting hides it for everyone", hudOf(nami).show === "0" && !U.hudOn(nami));
C.setSetting("hud", true);
await tick(4);
check("and brings it back", hudOf(nami).show === "1");

const film = { name: "hud_test", length: 1.5, titles: [{ t: 0.5, text: "Hello", sub: "", stay: 0.3, fin: 0, fout: 0 }] };
n0 = nami._hudTitles.length;
check("a film starts", CI.playFilm(nami, film, {}));
check("the HUD hides the moment it starts", nami._hudTitles.length === n0 + 1 && hudOf(nami).show === "0");
blow(nami, zombie, 3);
await tick(25);
check("nothing interrupts the film's titles", nami._hudTitles.length === n0 + 1 && nami._titles.some(([t]) => t === "Hello"), nami._hudTitles.slice(n0));
await tick(10);
check("the film ended", !CI.watching(nami));
const n1 = nami._hudTitles.length;
await tick(10);
check("the HUD comes back a moment after the film", nami._hudTitles.length > n1 && hudOf(nami).show === "1", nami._hudTitles.slice(n1));

const kiza = mkPlayer("Kiza", at(20, 0));
home(kiza, at(20, 0));
await join(kiza);
await tick(12);
F.grantFruit(kiza, "pika");
F.setLevel(kiza, 5);
await tick(4);
look(kiza, { x: 0, y: 0.3, z: 1 });
kiza.selectedSlotIndex = slotOf(kiza, "pika_mirror");
await use(kiza, "truepiece:pika_mirror");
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
await fire("w.itemStopUse", { source: kiza, itemStack: new ItemStack("truepiece:pika_mirror", 1), useDuration: 0 });
check("landing doesn't charge the flight again", worn(kiza, "Chest") !== "truepiece:pika_orb" && near(S.energyOf(kiza), e0, 1), [e0, S.energyOf(kiza)]);
for (let i = 0; i < 160 && !kiza._ground; i++) await tick(1);
await tick(70);
home(kiza, at(20, 0));
await use(kiza, "truepiece:pika_mirror");
await tick(5);
check("flying again", worn(kiza, "Chest") === "truepiece:pika_orb");
S.drain(kiza, S.energyOf(kiza) - 1);
await tick(22);
check("running out of energy lands you", worn(kiza, "Chest") !== "truepiece:pika_orb" && /ran out of energy/.test(msgs(kiza) + kiza._bars.join("\n")) &&
  kiza._cds.truepiece_pika_mirror?.ticks === 60, [worn(kiza, "Chest"), kiza._cds.truepiece_pika_mirror]);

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
check("the level badge flashes and shows the new level", h.lv === "2" && h.lvf === "1" && h.hpx === "110/110", h);
await tick(70);
check("then stops flashing", hudOf(usopp).lvf === "0");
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
check("the Logbook shows level, HP and energy", /Level §6100§7\/100/.test(hub._body) && /HP §c\d+§7\/1100/.test(hub._body) && /Energy §b\d+§7\/1100/.test(hub._body), hub._body);
check("and a My Stats page", hub.buttons.some((b) => /^My Stats\n§8Level 100/.test(b.text)));
choose(/^My Stats/, "Usopp");
choose(/^Hide the HUD/, "Usopp");
choose(/^Back/, "Usopp");
await M.openHub(usopp);
const stats = lastForm("Usopp", /^My Stats$/);
check("My Stats explains the numbers", /Mobs deal §b30%/.test(stats._body) && /Energy: §b/.test(stats._body), stats._body);
check("and switches the HUD", C.pget(usopp, "hud", true) === false && hudOf(usopp).show === "0");
choose(/^My Stats/, "Usopp");
choose(/^Show the HUD/, "Usopp");
choose(/^How levels work/, "Usopp");
await M.openHub(usopp);
check("back on", C.pget(usopp, "hud", true) === true && hudOf(usopp).show === "1");
const guide = lastForm("Usopp", /^Level, HP and energy$/);
check("the Guide explains levels", /1100 at level 100/.test(guide?._body ?? "") && /Levels don't change in this world/.test(guide?._body ?? ""), guide?._body);

choose(/^Settings/, "Usopp");
fill((form) => {
  check("Settings has a HUD switch", form.fields.length === 4 && /TruePiece HUD/.test(form.fields[3].label) && form.fields[3].value === true, form.fields);
  return [true, true, true, false];
}, "Usopp");
await M.openHub(usopp);
await tick(2);
check("which hides it", C.pget(usopp, "hud", true) === false && hudOf(usopp).show === "0");
C.pset(usopp, "hud", true);
U.refreshHud(usopp);

choose(/^Skill Book/, "Nami");
choose(/Kaifu/, "Nami");
await M.openHub(nami);
const skill = lastForm("Nami", /^Kaifu$/);
check("a skill's page shows its energy cost", /Energy: §b25/.test(skill?._body ?? ""), skill?._body);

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

done();
