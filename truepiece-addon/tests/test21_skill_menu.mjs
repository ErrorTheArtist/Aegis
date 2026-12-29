import { GameMode, ItemStack } from "@minecraft/server";
import { H, board, boot, check, crouch, dismount, done, eat, fire, hold, items, join, kill, lastBar, look, mkPlayer, msgs, offers, paint, pick, powerSlot, press, respawn, slotOf, spawn, tick, use, useSkill } from "./harness.mjs";

await boot();
const F = await import("./fruits.mjs");
const C = await import("./core.mjs");
const S = await import("./stats.mjs");
const K = await import("./skill_menu.mjs");
const U = await import("./hud.mjs");
const W = await import("./swords.mjs");
const CI = await import("./cinematic.mjs");
const L = await import("./hud_line.mjs");
const { MENUS, PLAN } = await import("./skill_data.mjs");

const at = (n) => ({ x: 4000.5 + n * 60, y: 64, z: 0.5 });
const ui = (p) => L.decode(p._hudTitles.at(-1)[0]);
const drawn = (p) => paint(p._hudTitles.at(-1)[0], "skills");
const shown = (p, dir) => drawn(p).filter((x) => x.texture.startsWith(`skills/${dir}/`));
const only = (p, dir) => shown(p, dir).map((x) => x.texture.split("/").pop()).join();
const opened = (p) => ui(p).mh !== L.HUD.none;
const listed = (p, key) => opened(p) && ui(p).mh === MENUS[key].head && only(p, "list") === key.replace(/:$/, "").replace(":", "_");
const rows = (p) => {
  const v = ui(p);
  return Array.from({ length: PLAN.slots }, (_, k) => ({ state: v[`t${k}`], text: v[`c${k}`] }));
};
const picked = (p) => only(p, "pick");
const ROW_Y = 40;
const PITCH = 14;
const DEVICES = [
  ["Touch", "t", /hold the screen/, /Tap/],
  ["KeyboardAndMouse", "k", /right-click/, /Shift/],
  ["Gamepad", "g", /left trigger/, /crouch/],
  ["GamepadAndMouse", "g", /left trigger/, /crouch/],
  ["MotionController", "g", /left trigger/, /crouch/],
];

const p = mkPlayer("Luffy", at(0));
p._device = "Touch";
look(p, { x: 0, y: 0, z: 1 });
await join(p);
await tick(30);
check("without a power there's no menu", !opened(p) && drawn(p).length === 0 && rows(p).every((r) => r.state === PLAN.off));
hold(p, "truepiece:fruit_seiryu", 0);
await eat(p, "truepiece:fruit_seiryu");
await tick(4);
check("eating a fruit gives one power item", items(p).filter((s) => /power_/.test(s)).length === 1 && powerSlot(p) >= 0, items(p));
check("and tells how to use it on this device", /open your skill menu/.test(msgs(p)) && /hold the screen/.test(msgs(p)), msgs(p));
check("eating puts it in your hand, so the list opens at once", p.selectedSlotIndex === powerSlot(p) && opened(p), [p.selectedSlotIndex, powerSlot(p), ui(p).mh]);
p.selectedSlotIndex = powerSlot(p);
await tick(4);
let v = ui(p);
const base = MENUS["seiryu:"].skills;
check("holding it opens the list, one picture with every skill", listed(p, "seiryu:") && v.mt === MENUS["seiryu:"].tint, drawn(p));
check("with a state for each skill and none for the rows below", rows(p).every((r, k) => (r.state === PLAN.off) === k >= base.length), rows(p));
check("locked ones say so", rows(p).slice(0, base.length).every((r, k) => (r.state === PLAN.states.locked) === F.MOVES[base[k]].lv > 1), rows(p));
check("mastery and what the next one needs are shown", v.mm === "Mas. 1" && L.read("mb", v.mb).n === 0 && v.mq === "Next 36" && ["Mas. 1", "Next 36"].every((t) => drawn(p).some((x) => x.text === t)), v);
check("the first skill is lit", picked(p) === base[0], drawn(p));
C.setSetting("energy_cost", 1);
await tick(8);
check("and only it shows a cost", drawn(p).filter((x) => /^EN /.test(x.text)).map((x) => x.text).join() === `EN ${S.needOf(p, F.MOVES[base[0]])}`, drawn(p).filter((x) => x.text));
C.setSetting("energy_cost", 0);
{
  const [list] = shown(p, "list");
  const wide = 152;
  check("on touch the list keeps clear of the jump button", list.x === 0, list);
  p._device = "KeyboardAndMouse";
  await tick(4);
  check("elsewhere it sits at the edge", shown(p, "list")[0].x === wide - list.w, shown(p, "list")[0]);
  p._device = "Touch";
}
p.selectedSlotIndex = (powerSlot(p) + 1) % 9;
await tick(4);
check("putting it away closes the list", !opened(p));
p.selectedSlotIndex = powerSlot(p);
await tick(4);

F.setLevel(p, 100);
for (const [mode, code, useRe, crouchRe] of DEVICES) {
  p._device = mode;
  await tick(8);
  check(`${mode}: the hint row fits the device`, only(p, "hint") === code, only(p, "hint"));
  check(`${mode}: the text does too`, useRe.test(K.howTo(p)) && crouchRe.test(K.howTo(p)), K.howTo(p));
  const from = K.pickOf(p);
  await crouch(p);
  check(`${mode}: crouching picks the next skill`, K.pickOf(p) === base[(base.indexOf(from) + 1) % base.length] && picked(p) === K.pickOf(p), [from, K.pickOf(p), picked(p)]);
  check(`${mode}: the lit row lies over its place in the list`, shown(p, "pick")[0].y - shown(p, "list")[0].y === ROW_Y + PITCH * base.indexOf(K.pickOf(p)), [shown(p, "pick")[0], base.indexOf(K.pickOf(p))]);
  F.resetCooldowns(p);
  pick(p, "seiryu_kaifu");
  await tick(12);
  check(`${mode}: using the item casts the lit skill`, (await use(p, "truepiece:power_seiryu")) === "used" && F.cooldownLeft(p, "seiryu_kaifu") > 0 && F.cooldownLeft(p, "seiryu_bolo") === 0);
  await tick(20);
}
await tick(170);
check("the hint goes away after a while", only(p, "hint") === "");

p._device = "Touch";
pick(p, base[0]);
await press(p, "Sneak", "Pressed");
await press(p, "Sneak", "Released");
await tick(6);
check("a tap too short to crouch still counts", K.pickOf(p) === base[1], K.pickOf(p));
await crouch(p, 40);
check("a long crouch is one step", K.pickOf(p) === base[2], K.pickOf(p));
for (let i = 0; i < base.length; i++) await crouch(p, 2);
check("the list goes round", K.pickOf(p) === base[2], K.pickOf(p));
F.setLevel(p, 1);
pick(p, "seiryu_bolo");
await crouch(p);
const second = K.pickOf(p);
await crouch(p);
check("locked skills are skipped", F.MOVES[second].lv === 1 && second !== "seiryu_bolo" && K.pickOf(p) === "seiryu_bolo", [second, K.pickOf(p)]);
F.setLevel(p, 100);

F.resetCooldowns(p);
pick(p, "seiryu_kaifu");
await tick(12);
await use(p, "truepiece:power_seiryu");
await tick(4);
const row = rows(p)[base.indexOf("seiryu_kaifu")];
check("a used skill shows its recharge in seconds", row.state === PLAN.states.wait && /^\d+$/.test(row.text) && only(p, "pick_state") === "wait" && drawn(p).some((x) => x.text === row.text), row);
const bars = p._bars.length;
for (let i = 0; i < 6; i++) {
  await use(p, "truepiece:power_seiryu");
  await tick(5);
}
check("holding the screen while it recharges stays quiet", p._bars.length === bars && F.cooldownLeft(p, "seiryu_kaifu") > 0, p._bars.slice(bars));
await tick(12);
await use(p, "truepiece:power_seiryu");
check("a fresh press says when it's ready", /ready in/.test(lastBar(p)));
let casts = 0;
F.castHooks.push((q, m) => {
  if (q === p && m.id === "seiryu_bolo") casts++;
});
F.resetCooldowns(p);
pick(p, "seiryu_bolo");
for (let i = 0; i < 40; i++) {
  await use(p, "truepiece:power_seiryu");
  await tick(5);
}
check("keeping the screen held casts again after each recharge", casts === 2, casts);

F.resetCooldowns(p);
pick(p, "seiryu_hybrid");
await tick(12);
await use(p, "truepiece:power_seiryu");
await tick(3);
check("a form's skill transforms", F.formOf(p) === "hybrid");
for (let i = 0; i < 8; i++) {
  await use(p, "truepiece:power_seiryu");
  await tick(5);
}
check("one long hold only transforms, it casts nothing more", F.formOf(p) === "hybrid" && F.cooldownLeft(p, "hybrid_ragnaraku") === 0);
check("and the list changes to the form's", listed(p, "seiryu:hybrid"), ui(p));
check("with the way back lit as active", rows(p)[3].state === PLAN.states.active && only(p, "row_state") === "active" && picked(p) === "hybrid_ragnaraku", rows(p));
pick(p, "seiryu_hybrid");
await tick(12);
check("leaving is free and says so", ui(p).mc === "Leave" && ui(p).me === "y", ui(p));
await use(p, "truepiece:power_seiryu");
check("a new press does", F.formOf(p) === "");
await tick(4);
check("the list is the human one again, with its own pick", listed(p, "seiryu:") && K.pickOf(p) === "seiryu_hybrid");

p._mode = GameMode.Creative;
await tick(6);
check("in creative both the bars and the menu show", ui(p).show === "y" && opened(p));
p._mode = GameMode.Spectator;
await tick(6);
check("in spectator the bars hide but the menu stays", ui(p).show === "n" && opened(p));
p._mode = GameMode.Survival;
C.pset(p, "hud", false);
U.refreshHud(p);
await tick(6);
check("with the bars switched off too", ui(p).show === "n" && opened(p));
C.pset(p, "hud", true);
U.refreshHud(p);

const saved = K.pickOf(p);
await fire("w.playerLeave", { playerId: p.id, playerName: p.name });
await join(p);
await tick(30);
check("your pick is remembered after leaving", K.pickOf(p) === saved && JSON.parse(p.getDynamicProperty("tp:picks"))["seiryu:"] === saved);

const d = mkPlayer("Kaido", { ...at(2), y: 64 });
await join(d);
await tick(30);
F.grantFruit(d, "seiryu");
F.setLevel(d, 100);
await tick(4);
look(d, { x: 0, y: 0, z: 1 });
await useSkill(d, "seiryu_dragon");
await tick(40);
check("the dragon flies", F.formOf(d) === "dragon" && !d._ground);
press(d, "Jump", "Pressed");
await tick(20);
await press(d, "Jump", "Released");
await tick(20);
const dragon = MENUS["seiryu:dragon"].skills;
let y0 = d.location.y;
check("a quick crouch in the air is the next skill", K.pickOf(d) === dragon[0]);
await crouch(d, 4);
check("without sinking", K.pickOf(d) === dragon[1] && Math.abs(d.location.y - y0) < 1, [K.pickOf(d), y0, d.location.y]);
y0 = d.location.y;
d._sneak = true;
await press(d, "Sneak", "Pressed");
await tick(30);
const y1 = d.location.y;
d._sneak = false;
await press(d, "Sneak", "Released");
await tick(4);
check("holding it sinks and keeps the skill", y1 < y0 - 2 && K.pickOf(d) === dragon[1], [y0, y1, K.pickOf(d)]);
F.endForm(d);
await tick(60);

const c = mkPlayer("Chopper", at(4));
await join(c);
await tick(30);
F.grantFruit(c, "hito");
F.setLevel(c, 100);
await tick(4);
look(c, { x: 0, y: 0, z: 1 });
await useSkill(c, "hito_walk");
await tick(20);
const walk = MENUS["hito:walk"].skills;
check("Walk Point has its list", F.formOf(c) === "walk" && K.menuOf(c) === "hito:walk" && K.pickOf(c) === walk[0], [F.formOf(c), K.pickOf(c)]);
const deer = c._ridingOn;
for (let k = 1; k <= walk.length; k++) {
  c._sneak = true;
  await press(c, "Sneak", "Pressed");
  await dismount(c);
  await tick(3);
  c._sneak = false;
  await press(c, "Sneak", "Released");
  await tick(12);
  check(`the dismount button picks the next one (${k})`, F.formOf(c) === "walk" && c._ridingOn === deer && K.pickOf(c) === walk[k % walk.length], [F.formOf(c), K.pickOf(c)]);
}
pick(c, "hito_walk");
await use(c, "truepiece:power_hito");
await tick(4);
check("and its last row changes back", F.formOf(c) === "" && !c._ridingOn && !deer._valid);

const z = mkPlayer("Zoro", at(6));
z._device = "Gamepad";
await join(z);
await tick(30);
W.giveSword(z, "wado_ichimonji");
await tick(2);
z.selectedSlotIndex = (slotOf(z, "wado_ichimonji") + 1) % 9;
await tick(4);
check("a sword in the bag shows no list", !opened(z));
z.selectedSlotIndex = slotOf(z, "wado_ichimonji");
await tick(4);
const blade = MENUS["wado_ichimonji:"].skills;
v = ui(z);
check("holding it opens the sword's list", listed(z, "wado_ichimonji:") && picked(z) === blade[0], v);
check("with the grade's damage and power", /^DMG \d+$/.test(v.mm) && /^Power x[\d.]+$/.test(v.mq), v);
await crouch(z);
check("crouching works for swords", K.pickOf(z) === blade[1]);
look(z, { x: 0, y: 0, z: 1 });
await use(z, "truepiece:wado_ichimonji");
check("and using the sword casts", F.cooldownLeft(z, blade[1]) > 0 && F.cooldownLeft(z, blade[0]) === 0);
await tick(40);
F.grantFruit(z, "nika");
F.setLevel(z, 100);
C.setSetting("cutscenes", false);
await tick(4);
check("a fruit adds its own list", offers(z, "nika_pistol") && K.menuOf(z) === "wado_ichimonji:");
z.selectedSlotIndex = powerSlot(z);
await tick(4);
check("switching items switches lists", K.menuOf(z) === "nika:" && listed(z, "nika:"));
await useSkill(z, "nika_gear4");
await tick(4);
z.selectedSlotIndex = slotOf(z, "wado_ichimonji");
await tick(12);
check("in a form the sword has no list", K.menuOf(z) === "" && !opened(z));
await use(z, "truepiece:wado_ichimonji");
check("and says why", /Change back/.test(lastBar(z)), lastBar(z));
F.endForm(z);
await tick(4);

const film = { name: "menu_test", length: 2, titles: [] };
z.selectedSlotIndex = powerSlot(z);
await tick(30);
const kept = K.pickOf(z);
check("a film starts", CI.playFilm(z, film, {}));
await tick(10);
check("the list hides while it plays", !opened(z));
await tick(20);
await crouch(z, 4);
check("the crouch that skips it doesn't change the skill", K.pickOf(z) === kept && !CI.watching(z), [kept, K.pickOf(z)]);
await tick(12);
check("and the list is back", opened(z));

const ship = spawn("truepiece:ship_narwhal", at(6));
await board(z, ship);
await tick(4);
check("the list stays open on a ship", opened(z) && z._ridingOn === ship);
z._sneak = true;
await press(z, "Sneak", "Pressed");
await dismount(z);
await tick(3);
z._sneak = false;
await press(z, "Sneak", "Released");
await tick(4);
check("getting off a ship doesn't change the skill", !z._ridingOn && K.pickOf(z) === kept);

const old = mkPlayer("Nami", at(8));
F.grantFruit(old, "pika");
F.setLevel(old, 20);
old._inv.setItem(powerSlot(old), undefined);
["pika_beam", "pika_kick", "pika_mirror"].forEach((id, k) => old._inv.setItem(k + 1, new ItemStack(`truepiece:${id}`, 1)));
C.pjsonSet(old, "slots", { pika_beam: 1 });
C.pjsonSet(old, "hide", { pika_kick: 1 });
C.pset(old, "menu_sneak", false);
await join(old);
await tick(30);
check("a player from an older version gets the power where their first skill was", items(old).filter((s) => /pika/.test(s)).join() === "1:power_pika", items(old));
check("and the old layout is forgotten", ["slots", "hide", "menu_sneak"].every((k) => old.getDynamicProperty(`tp:${k}`) === undefined));
old.selectedSlotIndex = 1;
look(old, { x: 0, y: 0.3, z: 1 });
await useSkill(old, "pika_mirror");
await tick(8);
check("Pika flies while the power is held", old._equip.Chest?.typeId === "truepiece:pika_orb");
const mirror = K.pickOf(old);
await crouch(old, 3);
check("crouching mid-flight changes nothing", K.pickOf(old) === mirror && old._equip.Chest?.typeId === "truepiece:pika_orb", K.pickOf(old));
await fire("w.itemStopUse", { source: old, itemStack: new ItemStack("truepiece:power_pika", 1), useDuration: 0 });
await tick(3);
check("letting go lands", old._equip.Chest?.typeId !== "truepiece:pika_orb");
await kill(old);
await respawn(old);
await tick(20);
check("the power survives death", powerSlot(old) >= 0 && old._inv.getItem(powerSlot(old)).keepOnDeath === true);
old._inv.addItem(new ItemStack("truepiece:power_pika", 1));
await tick(110);
check("and there's only ever one", items(old).filter((s) => /power_/.test(s)).length === 1);
F.clearFruit(old);
await tick(4);
check("losing the fruit takes it away", powerSlot(old) < 0 && !opened(old));

const seen = new Set();
for (const key of Object.keys(MENUS)) {
  const m = MENUS[key];
  m.skills.forEach((id, k) => {
    const bits = (n) => PLAN.spaces.map((b) => (n & b ? "y" : "n")).join("");
    const line = L.encode({ ...K.CLOSED, show: "n", mh: m.head, mp: m.picks[k], mr: bits(k), mn: bits(m.skills.length), mi: "t", mt: m.tint });
    const art = paint(line, "skills").filter((x) => x.w > 60);
    const [list, pick] = ["list", "pick"].map((d) => art.filter((x) => x.texture.startsWith(`skills/${d}/`)));
    if (list.length === 1 && pick.length === 1 && pick[0].texture === `skills/pick/${id}` && pick[0].y === ROW_Y + PITCH * k && art.every((x) => x.y + x.h <= 191)) seen.add(`${key}${id}`);
  });
}
const total = Object.values(MENUS).reduce((n, m) => n + m.skills.length, 0);
check("every skill of every list lights up in its own place", seen.size === total, [seen.size, total]);

done();
