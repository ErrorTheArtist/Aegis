import fs from "node:fs";
import path from "node:path";
import { world } from "@minecraft/server";
import { answers, forms } from "@minecraft/server-ui";
import { H, SOUNDS, boot, commands, damage, done, fire, ok, player, reset, spawn, step, system, drop } from "./harness.mjs";

await boot();
const { cast, stateOf, NEEDED } = await import("./mahoraga.mjs");
const { LONG } = await import("./mahoraga_data.mjs");
const { PAGES, clock, open } = await import("./record.mjs");
const { SEALS, SIX, deeds, earned } = await import("./deeds.mjs");
const { RULES, rule, turnRule } = await import("./rules.mjs");
const { bytes, fit, pad } = await import("./leaf.mjs");
const { swear } = await import("./traits.mjs");
const D = await import("./record_data.mjs");

const ID = "jujutsu:mahoraga";
const BOOK = "jujutsu:record";
const art = (name) => fs.existsSync(path.join(process.env.JJ_ROOT, "resource_pack", `${name}.png`));
const at = (x, z, y = 64) => ({ x, y, z });
const plain = (s) => s.replace(/\u00a7./g, "");
const settle = async (n = 8) => {
  for (let i = 0; i < n; i++) await new Promise((go) => setImmediate(go));
};
const tough = (p) => Object.assign(p, { hp: 1e6, max: 1e6 });
const quiet = (b) => {
  Object.defineProperty(stateOf(b), "free", { configurable: true, get: () => Infinity, set: () => {} });
  return b;
};
const boss = () => quiet(spawn(ID, at(0, 0)));
const books = (p) => p.slots.map((s, i) => (s?.typeId === BOOK ? i : -1)).filter((i) => i >= 0);
const use = (p) => fire("a.itemUse", { source: p, itemStack: { typeId: BOOK } });
const last = () => forms.at(-1).form;
const clear = () => {
  forms.length = 0;
  answers.length = 0;
};

ok(clock(20) === "1 s" && clock(4980) === "4 min 9 s", "times read well");
ok(bytes("a\u00e9\u5370\u{1f35c}") === 10 && fit("\u5370\u5370", 5) === "\u5370" && bytes(pad("\u5370a", 24)) === 24 && bytes(pad("x".repeat(60), 42)) === 42, "names are measured in bytes, never cut inside a letter");
ok(Object.keys(D.SEAL_NAMES).join() === Object.keys(SEALS).join() && Object.keys(SEALS).length === 12, "twelve seals, each with a name and a deed");
ok(SIX.every((n) => art(D.SKILL_ICON[n])), "every skill has its emblem");

{
  reset();
  const p = player(at(0, 40));
  step(61);
  ok(books(p).join() === "8" && p.slots[8].lockMode === "inventory" && p.slots[8].keepOnDeath, "everyone gets the Record in the last slot, and keeps it");
  ok(p.told.filter((m) => m.includes("Jujutsu Record")).length === 1, "and is told once");
  p.slots[3] = { typeId: BOOK };
  step(61);
  ok(books(p).join() === "8", "never two, and the one it had stays");
  p.slots.fill(undefined);
  p.slots[2] = { typeId: BOOK, lockMode: "none", keepOnDeath: false };
  step(61);
  ok(books(p).join() === "2" && p.slots[2].lockMode === "inventory" && p.slots[2].keepOnDeath, "a copy from a command is locked as well");
  const far = player(at(40, 40));
  step(61);
  far.slots.fill(undefined);
  p.slots[2] = undefined;
  const loose = drop(BOOK, at(0, 41));
  step(2);
  ok(!loose.isValid && books(p).join() === "2" && p.slots[2].lockMode === "inventory" && !H.entities.some((e) => e.isValid && /item|drop/.test(e.typeId)), "it can't be left on the ground: it is back in its slot at once");
  ok(books(far).length === 0, "and only its owner's hands are looked at");
  far.isValid = false;
  step(1);
  const old = drop(BOOK, at(300, 0));
  step(2);
  ok(!old.isValid && books(p).length === 1, "one lying about with nobody near is cleared");
  p.slots.fill({ typeId: "minecraft:stone" });
  p.slots[7] = undefined;
  step(61);
  ok(books(p).join() === "7", "it takes a free slot");
  p.slots.fill({ typeId: "minecraft:stone" });
  step(61);
  ok(books(p).length === 0 && p.slots.every((s) => s.typeId === "minecraft:stone"), "a full bag loses nothing");
  p.slots.fill(undefined);
  p.setDynamicProperty("pref_book", false);
  step(61);
  ok(books(p).length === 0, "whoever doesn't want it isn't given it");
  p.setDynamicProperty("pref_book", true);
  step(61);
  ok(books(p).length === 1 && p.told.filter((m) => m.includes("Jujutsu Record")).length === 1, "it comes back without another message");
}

{
  reset();
  clear();
  const p = player(at(0, 40));
  use(p);
  await settle();
  ok(forms.length === 1 && last().heading.startsWith(D.MAGIC + D.LAYOUT.cover + D.HEAD.contents) && last().heading.includes(D.FRESH), "using the book opens it on its contents");
  ok(p.heard.includes("item.book.page_turn"), "with the sound of a page");
  clear();
  answers.push("busy", "busy");
  use(p);
  use(p);
  await settle();
  for (let i = 0; i < 20; i++) {
    step(1);
    await settle(3);
  }
  ok(forms.length === 3, `a player with the chat open sees it afterwards, once (${forms.length})`);
  clear();
  answers.push(/^Guide/, /^The fight/, /^Next/, /^Back/, /^Mahoraga/);
  use(p);
  await settle(30);
  ok(forms.length === 6 && last().heading.includes(D.HEAD.mahoraga), "pages lead to pages, and the ribbons work everywhere");
  clear();
  const c = commands[BOOK];
  ok(c.permissionLevel === 0 && c.cheatsRequired === false, "anyone can use the command, without cheats");
  ok(c.f({ sourceEntity: p }).status === 0 && c.f({}).status === 1, "it is for players only");
  step(2);
  await settle();
  ok(forms.length === 1, "the command opens the Record");
}

const seen = new Map();
const zones = Object.entries(D.ZONE);
function inspect(f, who) {
  const h = f.heading;
  const name = plain(h) || h;
  const body = h.slice(D.MAGIC.length);
  const kind = Object.keys(D.LAYOUT).find((k) => body.startsWith(D.LAYOUT[k]));
  const codes = Object.values(D.HEAD);
  ok(h.startsWith(D.MAGIC) && kind && codes.includes(body.slice(2, 6)), `${who} ${name}: the title says how to draw the page`);
  const picture = body.slice(6, 10);
  ok(["cover", "portrait"].includes(kind) ? picture === "\u00a70\u00a70" : Object.entries(D.PICTURE).some(([k, v]) => k.startsWith(kind) && v === picture), `${who} ${name}: its picture exists`);
  const first = f.items.findIndex((x) => x.kind === "label");
  ok(first < 0 || f.items.slice(first).every((x) => x.kind === "label"), `${who} ${name}: buttons come before lines`);
  const count = {};
  for (const x of f.items) {
    const z = zones.find(([, code]) => x.text.startsWith(code))?.[0];
    ok(z && (x.kind === "label") === ["fact", "row"].includes(z), `${who} ${name}: "${plain(x.text)}" has a place`);
    count[z] = (count[z] ?? 0) + 1;
    const rest = x.text.slice(D.ZONE[z]?.length);
    if (z === "card") ok(bytes(rest.split("\n")[0]) === D.NAMED && rest.split("\n").length === 2, `${who} ${name}: "${plain(rest)}" is a name and a note`);
    if (x.kind === "label") ok(bytes(rest) > D.VALUE && plain(rest).trim().length > 2, `${who} ${name}: "${plain(rest)}" is a name and a value`);
    const tail = { tab: ["_tab"], here: ["_here"], hero: ["_wide"], tile1: ["_tile"], tile2: ["_tile"], tile3: ["_tile"] }[z] ?? [""];
    if (x.icon) for (const t of tail) ok(art(x.icon + t), `${who} ${name}: ${x.icon}${t} is painted`);
    else ok(["back", "act", "fact", "row"].includes(z), `${who} ${name}: "${plain(x.text)}" needs a picture`);
    ok(!/server/i.test(x.text) && !/undefined|NaN|null/.test(x.text), `${who} ${name}: "${plain(x.text)}" reads well`);
  }
  ok(!/server/i.test(f.words) && !/undefined|NaN|null/.test(f.words), `${who} ${name}: its text reads well`);
  ok((count.tab ?? 0) + (count.here ?? 0) === 7, `${who} ${name}: seven ribbons (${count.tab} and ${count.here ?? 0})`);
  ok((count.fact ?? 0) <= 5, `${who} ${name}: the lines fit under the picture`);
}

async function crawl(who, make) {
  const paths = [[]];
  const met = new Set();
  let doors = 0;
  while (paths.length) {
    const way = paths.shift();
    const p = make();
    clear();
    let next = () => PAGES.contents(p);
    let here;
    for (const i of [...way, undefined]) {
      if (typeof next !== "function") break;
      clear();
      if (i !== undefined) answers.push(i);
      const page = next;
      next = await page();
      here = forms.length ? last() : undefined;
    }
    if (!here) continue;
    const key = plain(here.heading) + here.heading + here.buttons.map((b) => b.text.split("\n")[0]).join();
    if (met.has(key)) continue;
    met.add(key);
    inspect(here, who);
    here.buttons.forEach((b, i) => {
      doors++;
      if (way.length < 5) paths.push([...way, i]);
    });
  }
  return [met.size, doors];
}

for (const [who, level, near, side] of [["guest", 1, false], ["guest by him", 1, true, "curse"], ["operator", 2, false, "sorcerer"], ["operator by him", 2, true, "curse"]]) {
  const [pages, doors] = await crawl(who, () => {
    reset();
    for (const k of Object.keys(RULES)) while (rule(k) !== RULES[k].steps[RULES[k].first][0]) turnRule(k);
    if (near) boss();
    const q = Object.assign(player(at(5, 40)), { name: "Kasumi" });
    const p = player(at(0, 40));
    if (side) for (const x of [p, q]) swear(x, x === p ? side : "sorcerer");
    return Object.assign(p, { name: "errorlegend", playerPermissionLevel: level });
  });
  seen.set(who, pages);
  ok(pages >= 35 && doors > 350, `${who}: ${pages} pages, ${doors} doors, all lead somewhere`);
}
while (rule("path")) turnRule("path");
ok(seen.get("operator by him") > seen.get("guest by him"), "operators have pages of their own");

{
  reset();
  clear();
  const p = player(at(0, 40));
  for (const n of ["operator", "command"]) {
    await PAGES[n](p);
    ok(last().heading.includes(D.HEAD.contents) && !last().buttons.some((b) => /Operator/.test(b.text)), `${n}: closed to everyone else`);
  }
  const b = boss();
  await PAGES.skill(p, "whirl");
  ok(!last().buttons.some((x) => /Make him/.test(x.text)), "nor can they command him");
  b.remove();
}

{
  reset();
  clear();
  const p = Object.assign(player(at(0, 40)), { playerPermissionLevel: 2 });
  const press = async (page, re, ...rest) => {
    clear();
    answers.push(re);
    const next = await PAGES[page](p, ...rest);
    return typeof next === "function" ? next() : next;
  };
  await press("operator", /^Summon/);
  step(70);
  const b = H.entities.find((e) => e.typeId === ID);
  ok(b && Math.abs(Math.hypot(b.location.x - p.location.x, b.location.z - p.location.z) - 9) < 0.01, "an operator summons him nine blocks ahead");
  quiet(b);
  const next = await press("command", /^Uproot/);
  ok(next === undefined && stateOf(b).cast?.name === "uproot", "and tells him what to do, and the Record closes");
  await press("operator", /^Make him/);
  answers.push(/^Revolving/);
  await (await PAGES.command(p))();
  ok(/already/.test(last().words), "one skill at a time");
  await press("operator", /^Send him/);
  ok(!b.isValid && /gone/.test(last().words), "and sends him away");
  H.floor = -200;
  await press("operator", /^Summon/);
  ok(/no ground/.test(last().words) && !H.entities.some((e) => e.isValid && e.typeId === ID), "he needs ground to stand on");
  H.floor = 64;
  await press("operator", /^Skill damage/);
  ok(rule("damage") === 1.5 && world.getDynamicProperty("rule_damage") === 2 && last().heading.includes(D.STAY), "rules change in place, without turning the page");
  await PAGES.skill(p, "extermination");
  ok(last().items.some((x) => /^Damage\s*39$/.test(plain(x.text))), "the skill pages follow the rule");
  await press("operator", /^Everyone has/);
  step(61);
  ok(books(p).length === 0, "the world can go without the book");
  await PAGES.settings(p);
  ok(!last().buttons.some((x) => /Carry/.test(x.text)), "then there is nothing to choose in Settings");
  turnRule("book");
  while (rule("damage") !== 1) turnRule("damage");
  await press("settings", /^Carry/);
  ok(books(p).length === 0 && p.getDynamicProperty("pref_book") === false, "a player can go without it");
}

{
  reset();
  const p = tough(player(at(0, 4)));
  const b = boss();
  const total = () => p.hurtLog.reduce((a, h) => a + h.n, 0);
  turnRule("damage");
  turnRule("damage");
  ok(rule("damage") === 2, "double damage");
  cast(b, "whirl", p);
  step(42);
  ok(Math.abs(total() - 60) < 1e-6, `skills hit twice as hard (${total()})`);
  while (rule("damage") !== 1) turnRule("damage");
  turnRule("adapt");
  for (let i = 0; i < 8; i++) {
    damage(b, 20, "entityAttack", p);
    step(11);
  }
  ok(b.hp === 800 - 160 && !stateOf(b).adapt.blows?.lv && !stateOf(b).wait.length, "with adaptation off, he learns nothing");
  await PAGES.wheel(p);
  ok(/switched off/.test(last().words), "and the Record says so");
  turnRule("adapt");
  p.setDynamicProperty("pref_names", false);
  H.bars.length = 0;
  cast(b, "whirl", p);
  step(42);
  ok(!H.bars.length, "skill names can be hidden");
}

{
  reset();
  clear();
  const p = tough(player(at(0, 4)));
  const b = boss();
  step(61);
  ok(deeds(p).seals.meeting, "standing near him earns First Meeting");
  ok(p.told.some((m) => m.includes("First Meeting")) && p.heard.includes("ui.cartography_table.take_result"), "with a word and a stamp");
  cast(b, "whirl", p);
  step(LONG.whirl + 3);
  ok(deeds(p).seen.whirl === 1 && deeds(p).struck.whirl === 1 && deeds(p).taken === 30, `one cast seen, once struck, 30 taken (${deeds(p).taken})`);
  const far = player(at(0, 100));
  p.location = at(0, 18);
  cast(b, "descent", p);
  step(24);
  p.location = at(0, 40);
  step(LONG.descent + 60);
  ok(deeds(p).seals.sky && !deeds(p).struck.descent, "leaving the ring earns Clear Sky");
  ok(!deeds(far).seen.descent && !earned(far).length, "someone far away saw nothing");
  b.location = at(0, 0);
  p.location = at(0, 14);
  cast(b, "severance", p);
  step(LONG.severance + 60);
  ok(deeds(p).struck.severance === 1 && !deeds(p).seals.sever, "being cut earns nothing");
  cast(b, "severance", p);
  step(20);
  p.location = at(14, 14);
  step(LONG.severance + 60);
  ok(deeds(p).seals.sever, "dodging the cut earns Unsevered");
  p.location = at(0, 9);
  cast(b, "judgement", p);
  step(LONG.judgement + 3);
  ok(deeds(p).seals.verdict, "living through the judgement earns Verdict");
  for (const n of ["extermination", "uproot"]) {
    ok(!deeds(p).seals.witness, "not yet six");
    cast(b, n, p);
    step(LONG[n] + 40);
  }
  ok(deeds(p).seals.witness && SIX.every((n) => deeds(p).seen[n]), "seeing all six earns Six Witnessed");
  const s = stateOf(b);
  const hit = (cause) => {
    damage(b, 20, cause, p);
    b.hp = 800;
    step(11);
  };
  while (!s.adapt.blows?.lv) {
    hit("entityAttack");
    if (s.wait.length) {
      Object.defineProperty(s, "free", { configurable: true, writable: true, value: 0 });
      step(LONG.adapt + 10);
      quiet(b);
    }
  }
  ok(deeds(p).seals.turn && deeds(p).turns === 1 && !deeds(p).seals.relearn, "making him adapt earns The Wheel Turns");
  while (!s.adapt.projectiles?.lv) {
    hit("projectile");
    if (s.wait.length) {
      Object.defineProperty(s, "free", { configurable: true, writable: true, value: 0 });
      step(LONG.adapt + 10);
      quiet(b);
    }
  }
  ok(deeds(p).seals.relearn && deeds(p).turns === 2, "making him forget earns Breaker");
  ok(deeds(p).seals.blood && !deeds(p).seals.power && deeds(p).best === 20 && deeds(p).hits > 8, "blows are counted");
  deeds(p).dealt = 9990;
  hit("fire");
  ok(deeds(p).seals.power, "ten thousand in all earns Ten Thousand");
  step(61);
  const kept = JSON.parse(p.dyn.deeds);
  ok(kept.turns === 2 && kept.seals.power && kept.dealt === deeds(p).dealt, "it is all saved with the player");
  fire("a.playerLeave", { playerId: p.id });
  ok(deeds(p).turns === 2 && deeds(p) !== undefined && earned(p).length === 9, `and is still there after leaving (${earned(p)})`);
}

{
  reset();
  const p = tough(player(at(0, 4)));
  const q = tough(player(at(3, 4)));
  let b = boss();
  damage(b, 20, "entityAttack", p);
  step(100);
  damage(b, 20, "entityAttack", q);
  b.hp = 10;
  step(20);
  damage(b, 20, "entityAttack", p);
  step(70);
  ok(deeds(p).wins === 1 && deeds(q).wins === 1 && deeds(p).seals.victory && !deeds(p).seals.alone && deeds(p).seals.swift, "both win, and quickly, but not alone");
  ok(deeds(p).quick === 120, `the fight is timed (${deeds(p).quick})`);
  b = boss();
  damage(b, 20, "entityAttack", p);
  for (let i = 0; i < 7; i++) {
    step(600);
    damage(b, 20, "entityAttack", p);
  }
  b.hp = 1;
  step(20);
  damage(b, 20, "entityAttack", p);
  ok(deeds(p).wins === 2 && deeds(p).solo === 1 && deeds(p).seals.alone && deeds(p).quick === 120, "alone and slowly: the best time stands");
  ok(deeds(q).wins === 1, "bystanders win nothing");
  b = boss();
  damage(b, 20, "entityAttack", q);
  step(1300);
  b.hp = 1;
  damage(b, 20, "entityAttack", p);
  ok(deeds(q).wins === 1 && deeds(p).wins === 3, "whoever left the fight long ago doesn't win it");
  b = boss();
  const r = player(at(0, 4));
  r.setDynamicProperty("pref_news", false);
  damage(r, 5, "entityAttack", b);
  damage(b, 5, "entityAttack", r);
  ok(deeds(r).taken === 5 && deeds(r).seals.blood && !r.told.some((m) => m.includes("New seal")), "seals can be earned in silence");
  step(11);
  damage(r, 50, "entityAttack", b);
  ok(deeds(r).falls === 1, "a fall is written down");
}

{
  reset();
  clear();
  const p = Object.assign(player(at(0, 40)), { name: "A".repeat(15) });
  const q = Object.assign(player(at(2, 40)), { name: "\u5370\u8853\u5e2b\u5370\u8853\u5e2b\u5370\u8853\u5e2b\u5370\u8853\u5e2b\u5370\u8853\u5e2b\u5370" });
  await PAGES.sorcerers(p);
  const names = last().buttons.filter((b) => b.text.startsWith(D.ZONE.card)).map((b) => plain(b.text.slice(D.ZONE.card.length)).split("\n"));
  ok(names.length === 2 && names.every(([n, note]) => n.trim() && /seals?, .*victor/.test(note)), `long names keep their notes (${names.map((n) => n[0])})`);
  q.isValid = false;
  await PAGES.person(p, q.id);
  ok(last().heading.includes(D.HEAD.sorcerers), "someone who left is no longer listed");
  ok(SOUNDS.size > 0 && system.currentTick > 0 && NEEDED === 90, "the world still turns");
  open(p);
  await settle();
}

{
  reset();
  clear();
  const { birth, clanOf, eyesOf } = await import("./clans.mjs");
  const { ARTS, carried, known } = await import("./arts.mjs");
  while (!rule("path")) turnRule("path");
  const born = (x, extra = {}) => {
    const p = Object.assign(player(at(x, 40)), extra);
    swear(p, "sorcerer", 1);
    birth(p, "gojo");
    step(200);
    return p;
  };
  const words = () => plain([last().words, ...last().items.map((i) => i.text)].join("|"));
  const press = async (page, label, p) => {
    const i = last().buttons.findIndex((b) => plain(b.text).includes(label));
    ok(i >= 0, `${page}: there is a button ${label}`);
    return last().buttons[i];
  };
  const p = born(0);
  p.setDynamicProperty("eyes", undefined);
  await PAGES.record(p);
  await press("My Record", "Your clan", p);
  await PAGES.clan(p);
  ok(last().heading.includes(D.HEAD.gojo) && known(p).length === 6, "the clan has a page");
  for (const id of known(p)) await press("The clan", ARTS[id].title, p);
  ok(!words().includes("Change the clan"), "a guest can't change clans");
  for (const id of known(p)) {
    await PAGES.art(p, id);
    ok(last().heading.includes(D.HEAD[id]) && last().heading.includes(D.PICTURE[`print.${id}`]), `${id}: its own heading and print`);
    ok(words().includes("Energy") && words().includes("Recharge") && words().includes("Hint") && !/undefined|NaN|null/.test(words()), `${id}: its price, recharge and a hint`);
    ok(art(`textures/items/jujutsu/${id}`), `${id}: its icon exists`);
  }
  ok(carried(p, "reversal_red"), "skills are carried at first");
  clear();
  answers.push(/Put this skill away/);
  const again = await PAGES.art(p, "reversal_red");
  if (typeof again === "function") await again();
  await settle();
  ok(!carried(p, "reversal_red") && words().includes("Carry this skill"), "a skill can be put away");
  clear();
  answers.push(/Carry this skill/);
  const back = await PAGES.art(p, "reversal_red");
  if (typeof back === "function") await back();
  await settle();
  ok(carried(p, "reversal_red"), "and carried again");
  clear();
  await PAGES.eyes(p);
  ok(last().heading.includes(D.HEAD.six_eyes) && /50%/.test(words()) && /25%/.test(words()) && /Closed/.test(words()), "the Six Eyes are explained");
  await PAGES.blood(p, p.id);
  ok(last().heading.includes(D.HEAD.contents), "a guest who reaches for the clan tools gets the contents");
  for (const k of ["clans", "domain"]) {
    await PAGES.topic(p, k);
    ok(!/undefined|NaN/.test(words()) && !words().includes("He sees you from"), `the guide's page on ${k}`);
  }
  const boss_ = Object.assign(player(at(4, 40)), { playerPermissionLevel: 2 });
  const curse = player(at(8, 40));
  swear(curse, "curse", 1);
  const doing = async (label, q) => {
    clear();
    answers.push(label);
    const next = await PAGES.blood(boss_, q.id);
    if (typeof next === "function") await next();
    await settle();
    step(8);
  };
  await PAGES.blood(boss_, curse.id);
  ok(words().includes("Only a Jujutsu Sorcerer") && !words().includes("Give the"), "a curse has no clan to be given");
  await PAGES.person(boss_, p.id);
  await press("A person", "Their clan", boss_);
  await doing(/Open the Six Eyes/, p);
  ok(eyesOf(p), "an operator opens the Six Eyes");
  await doing(/Close the Six Eyes/, p);
  ok(!eyesOf(p), "and closes them");
  await doing(/Take the clan away/, p);
  ok(!clanOf(p) && !known(p).length, "takes a clan away");
  await doing(/Give the Gojo Clan/, p);
  step(200);
  ok(clanOf(p) === "gojo" && known(p).length === 6, "and gives it back");
  while (rule("path")) turnRule("path");
}

done();
