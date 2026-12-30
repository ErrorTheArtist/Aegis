import { world, system } from "@minecraft/server";
import { isPlayer, pget, pset, setting, tell, valid } from "./core.js";
import {
  FRUITS,
  MAX_LEVEL,
  MOVES,
  blocked,
  cast,
  cooldownLeft,
  expectedSkills,
  formLabel,
  formOf,
  fruitOf,
  levelOf,
  menuHooks,
  power,
  syncPower,
  xpNeeded,
  xpOf,
} from "./fruits.js";
import { LOGBOOK, dexOf, records, see, tidyLogbook } from "./records.js";
import { ROWS, SUBS } from "./book_data.js";
import { GRADES, GRADE_ORDER, SWORDS, carried, carries, giveSword } from "./swords.js";
import { ICON, PAGES, Page, clock, fruitIcon, isAdmin, modelName, nav, num, openCover, plain, shortName } from "./ui.js";
import { adminHub, playerPage } from "./admin.js";
import { MAX_PLV, STAT_CAP, costOf, energyOf, hpOf, maxEnergy, plvOf, pxpNeeded, pxpOf, regenOf, scaleOf, statMax } from "./stats.js";
import { hudOn, refreshHud } from "./hud.js";
import { howTo, isPicked, pickSkill } from "./skill_menu.js";
import { BOSS_LEVEL, KIZARU } from "./kizaru.js";
import { KAIDO, KAIDO_LEVEL } from "./kaido.js";
import { spoilsText } from "./spoils.js";
import { chooseView } from "./seiryu.js";
import { VIEWS, viewOf } from "./wide.js";
import { SHIPS, fleet, giveShip, packUp } from "./ships.js";

export { giveFruitItem, openAdmin, openSettings } from "./admin.js";

const AIM = 8;
const WORLDS = { "minecraft:overworld": "the Overworld", "minecraft:nether": "the Nether", "minecraft:the_end": "the End" };
const VERDICT = { ready: "Ready", active: "Active", locked: "Locked", away: "Not carried", busy: "Leave your form" };

const movesOf = (fid) => Object.keys(FRUITS[fid]?.moves ?? {}).map((id) => MOVES[id]);
const everyone = () => world.getAllPlayers();
const some = (n, one, many = `${one}s`) => `${num(n)} ${n === 1 ? one : many}`;
const head = (t) => `§l§4${t}§r`;
const mark = (t) => `§t${t}§r`;
const formArt = (fid, form) => `form_${fid}_${form}`;
const shipArt = (type) => type.replace("truepiece:", "");

export async function openHub(p) {
  await nav(p, () => hub(p));
}

export const openFruitMenu = openHub;

export async function openCard(p, q) {
  await nav(p, () => card(p, q, () => hub(p)));
}

function setsOf(fid) {
  const all = movesOf(fid);
  const sets = [{ key: "", label: "Human", ids: all.filter((m) => !m.form).map((m) => m.id) }];
  for (const form of Object.keys(FRUITS[fid]?.forms ?? {})) {
    const toggle = all.find((m) => m.toggle === form)?.id;
    sets.push({ key: form, label: plain(formLabel(fid, form)), toggle, ids: all.filter((m) => m.form === form).map((m) => m.id) });
  }
  return sets;
}

function masteryBar(p, page) {
  const lv = levelOf(p);
  if (lv >= MAX_LEVEL) return page.bar(1, "Mastery is at its peak");
  const need = xpNeeded(lv);
  const xp = Math.floor(xpOf(p));
  return page.bar(xp / need, `Mastery XP ${num(xp)} of ${num(need)}`);
}

function levelBar(p, page) {
  const lv = plvOf(p);
  if (lv >= MAX_PLV) return page.bar(1, "The highest level");
  const need = pxpNeeded(lv);
  const xp = Math.floor(pxpOf(p));
  return page.bar(xp / need, `Level XP ${num(xp)} of ${num(need)}`);
}

function skillState(p, id) {
  const m = MOVES[id];
  if (m.sword) {
    if (!carries(p, m.sword)) return { kind: "away", note: "§7Carry the sword to use it" };
  } else if (levelOf(p) < m.lv) return { kind: "locked", note: `§7Unlocks at mastery ${m.lv}` };
  const form = formOf(p);
  if (m.toggle && form === m.toggle) return { kind: "active", note: "§bActive now" };
  const left = Math.ceil(cooldownLeft(p, id) / 20);
  if (left > 0) return { kind: "wait", note: `§6Recharging · ${left} s`, left };
  if ((m.sword || m.toggle) && form) return { kind: "busy", note: "§7Leave your form first" };
  if (!m.sword && !m.toggle && (m.form ?? "") !== form) return { kind: "other", note: m.form ? `§7For ${ROWS[formArt(m.fruit, m.form)]}` : "§7For your human form" };
  return { kind: "ready", note: "§aReady" };
}

function verdict(p, id) {
  const s = skillState(p, id);
  if (s.kind === "wait") return `§4${s.left} s`;
  if (s.kind === "other") return plain(formLabel(MOVES[id].fruit, MOVES[id].form));
  return `${s.kind === "ready" || s.kind === "active" ? "§2" : ""}${VERDICT[s.kind]}`;
}

function hub(p) {
  const fid = fruitOf(p);
  const f = FRUITS[fid];
  const dex = dexOf(p);
  const ids = Object.keys(FRUITS);
  const hp = hpOf(p);
  const lines = [`§4Level ${plvOf(p)}§r · HP ${num(hp.now)} of ${num(hp.max)}`];
  let fruit = { note: "What they are", step: () => topic(p, "fruit", () => hub(p)) };
  let skills = { note: "How they work", step: () => topic(p, "menu", () => hub(p)) };
  if (f) {
    const all = movesOf(fid);
    const mine = expectedSkills(p);
    const ready = mine.filter((id) => cooldownLeft(p, id) <= 0).length;
    lines.push(mark(plain(f.title)), `Mastery ${levelOf(p)} · ${plain(formLabel(fid, formOf(p)))}`, `Skills ready: ${ready === mine.length ? "§2all" : `${ready} of ${mine.length}`}`);
    fruit = { note: modelName(f), step: () => fruitPage(p), art: `fruit_${fid}` };
    skills = { note: `${all.filter((m) => levelOf(p) >= m.lv).length} of ${all.length} open`, step: () => skillBook(p) };
  } else lines.push("No Devil Fruit yet", "Find one and eat it to gain its power.");
  const blades = carried(p).length;
  const ships = fleet(p).length;
  return openCover(p, p.name, lines, {
    fruit,
    skills,
    swords: { note: blades ? `${blades} carried` : "Graded blades", step: () => swordsPage(p) },
    ships: { note: ships ? `${ships} at sea` : "A crew of five", step: () => shipsPage(p) },
    stats: { note: `Level ${plvOf(p)}`, step: () => statsPage(p) },
    dex: { note: `${ids.filter((id) => dex[id]).length} of ${ids.length} found`, step: () => dexPage(p) },
    records: { note: "Your journey", step: () => recordsPage(p) },
    players: { note: `${everyone().length} online`, step: () => crew(p) },
    guide: { note: "How it works", step: () => guide(p) },
    settings: { note: "Your options", step: () => settingsPage(p) },
    ...(isAdmin(p) ? { admin: { note: "", step: () => adminHub(p) } } : {}),
  });
}

PAGES.hub = hub;

function extraRows(p) {
  const rows = [];
  for (const extra of menuHooks.extra) {
    try {
      rows.push(...(extra(p) ?? []));
    } catch {}
  }
  return rows;
}

function fruitPage(p) {
  const fid = fruitOf(p);
  const f = FRUITS[fid];
  if (!f) return hub(p);
  const here = () => fruitPage(p);
  const lv = levelOf(p);
  const all = movesOf(fid);
  const next = all.filter((m) => m.lv > lv).sort((a, b) => a.lv - b.lv)[0];
  const page = new Page(
    `fruit_${fid}`,
    [head(f.kind), f.lore, "", next ? `Next unlock: ${mark(plain(next.name))} at mastery ${next.lv}.` : "§2Every skill is unlocked."],
    plain(f.title),
  )
    .fact("mastery", `${lv} of ${MAX_LEVEL}`)
    .fact("form", plain(formLabel(fid, formOf(p))))
    .fact("power", `×${power(p).toFixed(2)}`)
    .fact("skills", `${all.filter((m) => lv >= m.lv).length} of ${all.length}`)
    .act("power", () => {
      if (syncPower(p, true)) tell(p, `§bThe power of the ${plain(f.title)} is in your inventory. ${howTo(p)}`);
      return here;
    })
    .back(() => hub(p));
  masteryBar(p, page);
  const sets = setsOf(fid);
  if (sets.length < 2) for (const id of sets[0].ids) page.row(`skill_${id}`, skillState(p, id).note, () => skillPage(p, id, here));
  for (const set of sets) if (set.toggle) page.row(formArt(fid, set.key), skillState(p, set.toggle).note, () => formPage(p, fid, set.key, here));
  if (sets.length > 1) page.row("skills", "§7Read about each one", () => skillBook(p));
  for (const [name, note, icon, act, stay] of extraRows(p)) {
    page.add(name, note, ICON(icon), () => {
      act();
      return stay ? here : undefined;
    });
  }
  return page.open(p);
}

function formPage(p, fid, form, back) {
  const def = FRUITS[fid]?.forms?.[form];
  const set = setsOf(fid).find((s) => s.key === form);
  if (!def || !set?.toggle) return back();
  const here = () => formPage(p, fid, form, back);
  const m = MOVES[set.toggle];
  const mine = fruitOf(p) === fid;
  const text = [head(m.name.replace(/§./g, "")), m.info];
  if (def.exitCooldown) text.push("", `Recharges for ${mark(`${def.exitCooldown} s`)} once you leave it.`);
  text.push("", mark("Its skills"));
  const limit = def.limit ? setting(def.limit) : 0;
  const page = new Page(formArt(fid, form), text)
    .fact("power", `×${def.power}`)
    .fact("clock", limit > 0 ? `${limit} s` : "No limit")
    .fact("energy", costOf(m) || "Free")
    .fact(...(mine ? ["state", verdict(p, set.toggle)] : ["mastery", m.lv]))
    .back(back);
  if (mine && levelOf(p) >= m.lv) {
    page.act(formOf(p) === form ? "leave" : "transform", () => {
      cast(p, set.toggle);
      return undefined;
    });
  }
  for (const id of set.ids) page.row(`skill_${id}`, mine ? skillState(p, id).note : `§7Mastery ${MOVES[id].lv}`, () => skillPage(p, id, here));
  return page.open(p);
}

function skillBook(p) {
  const fid = fruitOf(p);
  if (!FRUITS[fid]) return hub(p);
  const all = movesOf(fid);
  const lv = levelOf(p);
  const page = new Page("skills", [plain(howTo(p)), "", "Open a skill to read about it."])
    .fact("skills", `${all.filter((m) => lv >= m.lv).length} of ${all.length}`)
    .fact("mastery", `${lv} of ${MAX_LEVEL}`)
    .back(() => hub(p));
  masteryBar(p, page);
  for (const set of setsOf(fid)) for (const id of set.ids) page.row(`skill_${id}`, skillState(p, id).note, () => skillPage(p, id, () => skillBook(p)));
  return page.open(p);
}

function skillPage(p, id, back) {
  const m = MOVES[id];
  if (!m) return back();
  const here = () => skillPage(p, id, back);
  const sword = SWORDS[m.sword];
  const mine = sword ? carries(p, m.sword) : fruitOf(p) === m.fruit;
  const kin = sword ? sword.skills : setsOf(m.fruit).find((s) => s.ids.includes(id)).ids;
  const cost = costOf(m);
  const from = sword ? `${sword.name} skill` : m.toggle ? "Transformation" : `${plain(formLabel(m.fruit, m.form))} skill`;
  const text = [head(from), m.info];
  if (mine && !sword && levelOf(p) < m.lv) text.push("", `Unlocks at mastery ${mark(m.lv)}. You're at ${levelOf(p)}.`);
  if (m.toggle) text.push("", "It recharges once you leave the form.");
  if (mine && cost > maxEnergy(p)) text.push("", "It costs more than your energy bar holds, so a full bar pays for it.");
  text.push("", mark(sword ? "The sword's other skills" : m.form ? "This form's other skills" : "Your fruit's other skills"));
  const rest = m.toggle ? (FRUITS[m.fruit].forms?.[m.toggle]?.exitCooldown ?? 0) : m.cd;
  const page = new Page(`skill_${id}`, text)
    .fact("energy", cost || "Free")
    .fact("recharge", `${rest} s`)
    .fact(...(sword ? ["power", `×${GRADES[sword.grade].power}`] : ["mastery", m.lv]))
    .fact(...(mine || sword ? ["state", verdict(p, id)] : ["form", plain(formLabel(m.fruit, m.form ?? ""))]))
    .back(back);
  if (mine && (sword || levelOf(p) >= m.lv)) {
    const picked = isPicked(p, id);
    page.act(picked ? "picked" : "pick", () => {
      if (!picked && pickSkill(p, id)) tell(p, `§b${plain(m.name)} is picked. ${howTo(p)}`);
      return here;
    });
  }
  for (const other of kin) if (other !== id) page.row(`skill_${other}`, mine ? skillState(p, other).note : sword ? "§7Read about it" : `§7Mastery ${MOVES[other].lv}`, () => skillPage(p, other, back));
  return page.open(p);
}

const gradeWord = (g) => GRADES[g].label.replace(/ ?Grade$/, "") || "Graded";

function gradeLines() {
  return GRADE_ORDER.map((g) => `${mark(GRADES[g].name)}\n  ${gradeWord(g)}: hits for ${GRADES[g].damage}, skills ×${GRADES[g].power}`);
}

function swordsPage(p) {
  const have = carried(p);
  const page = new Page("swords", [
    "A sword is for anyone, with or without a Devil Fruit. Hold it to take its stance and open its three skills.",
    "",
    "Hits in a row end in a finishing cut that also strikes the foes beside your target.",
  ])
    .fact("carried", have.length ? some(have.length, "sword") : "None")
    .fact("skills", "Three each")
    .back(() => hub(p));
  for (const [sid, sw] of Object.entries(SWORDS)) page.row(`sword_${sid}`, `${have.includes(sid) ? "§aCarried · " : "§7"}${GRADES[sw.grade].name}`, () => swordPage(p, sid));
  page.row("swords", "§7The grades, finest first", () => topic(p, "swords", () => swordsPage(p)));
  return page.open(p);
}

function swordPage(p, sid) {
  const sw = SWORDS[sid];
  const g = GRADES[sw.grade];
  const has = carries(p, sid);
  const here = () => swordPage(p, sid);
  const page = new Page(`sword_${sid}`, [head(g.name), g.label, "", `${sw.lore}.`, "", has ? "You carry it. Hold it to open its skill menu." : "You don't carry it.", "", mark("Its skills")])
    .fact("damage", `${g.damage} a hit`)
    .fact("power", `×${g.power}`)
    .fact("grade", gradeWord(sw.grade))
    .fact("carried", has ? "§2Yes" : "No")
    .back(() => swordsPage(p));
  if (isAdmin(p)) {
    page.act("take", () => {
      if (giveSword(p, sid)) tell(p, `§bYou now carry the ${sw.title}§b.`);
      return here;
    });
  }
  for (const id of sw.skills) page.row(`skill_${id}`, skillState(p, id).note, () => skillPage(p, id, here));
  return page.open(p);
}

const shipText = () => [
  "Use a ship on open water to launch it, then board it like any boat. The first aboard takes the wheel. The others sit on the benches and can still use their skills.",
  "",
  "Push forward to sail where you look, pull back to back up and sneak to get off. If the captain leaves, the next in line takes the wheel.",
  "",
  "Nothing can sink a ship. Sneak and hit yours when it's empty to pack it up. Others may sail it, but only you can pack it up.",
];

function shipsPage(p) {
  const mine = fleet(p);
  const page = new Page("ships", ["A ship is an item until you launch it on open water. Anyone can sail along."])
    .fact("sea", mine.length ? some(mine.length, "ship") : "None yet")
    .fact("speed", `×${setting("ship_speed")}`)
    .back(() => hub(p));
  for (const [type, k] of Object.entries(SHIPS)) {
    const n = mine.filter((o) => o.type === type).length;
    page.row(shipArt(type), n ? `§a${some(n, "ship")} on the water` : `§7Seats ${k.seats}`, () => shipPage(p, type));
  }
  page.row("ships", "§7How to sail", () => topic(p, "ships", () => shipsPage(p)));
  return page.open(p);
}

function shipPlace(o) {
  const at = `${Math.round(o.at.x)} ${Math.round(o.at.y)} ${Math.round(o.at.z)}`;
  return o.far === undefined ? `In ${WORLDS[o.dim]} at ${at}` : `${o.far === 1 ? "One block" : `§r${num(o.far)} blocks`} away, at ${at}`;
}

function shipPage(p, type) {
  const k = SHIPS[type];
  const mine = fleet(p).filter((o) => o.type === type);
  const here = () => shipPage(p, type);
  const text = [`${k.lore}.`, "", mark("Yours")];
  if (!mine.length) text.push("None on the water.");
  for (const o of mine) text.push(`${shipPlace(o)}.${o.close ? "" : " Get closer to pack it up."}`);
  text.push("", mark("Build it at a crafting table"), ...k.recipe.map((row, i) => `${["Top", "Middle", "Bottom"][i]}: ${row.split(" · ").join(", ")}`));
  const page = new Page(shipArt(type), text)
    .fact("seats", `${k.seats}`)
    .fact("speed", `×${setting("ship_speed")}`)
    .back(() => shipsPage(p));
  const close = mine.filter((o) => o.close);
  const pack = (o) => () => {
    const why = packUp(p, o.live);
    if (!why) return undefined;
    tell(p, why);
    return here;
  };
  if (close.length) page.act("pack", pack(close[0]));
  else if (isAdmin(p)) page.act("take", () => take(p, type, here));
  for (const o of close.slice(1)) page.add("Pack this one up", `§7${o.far} blocks away`, ICON("ships"), pack(o));
  if (close.length && isAdmin(p)) page.add("Give me another", "§7Admin", ICON("give"), () => take(p, type, here));
  return page.open(p);
}

function take(p, type, here) {
  if (giveShip(p, type)) tell(p, `§bYou now carry the ${SHIPS[type].title}§b.`);
  return here;
}

function dexPage(p) {
  const dex = dexOf(p);
  const ids = Object.keys(FRUITS);
  const found = ids.filter((id) => dex[id]).length;
  const page = new Page("dex", ["A fruit's page fills in when you hold one, eat one, or see the card of a player who has it."])
    .fact("found", `${found} of ${ids.length}`)
    .fact("fruit", FRUITS[fruitOf(p)] ? "One eaten" : "None yet")
    .bar(found / ids.length, found === ids.length ? "Every page is filled" : `Pages filled: ${found} of ${ids.length}`)
    .back(() => hub(p));
  for (const fid of ids) {
    const f = FRUITS[fid];
    if (dex[fid]) page.row(`fruit_${fid}`, `§7${/Model/.test(f.title) ? modelName(f) : f.kind}${dex[fid] >= 2 ? " · §aeaten" : ""}`, () => dexEntry(p, fid));
    else page.row("fruit_unknown", `§7${f.kind}`, () => dexEntry(p, fid));
  }
  return page.open(p);
}

function dexEntry(p, fid) {
  const f = FRUITS[fid];
  const back = () => dexPage(p);
  const here = () => dexEntry(p, fid);
  if (!dexOf(p)[fid]) return new Page("fruit_unknown", [head(f.kind), "This page is still blank.", "", "Hold this fruit, eat it, or see the card of a player who has it to fill it in."]).back(back).open(p);
  const sets = setsOf(fid);
  const users = everyone().filter((q) => fruitOf(q) === fid);
  const forms = sets.filter((s) => s.toggle);
  const page = new Page(
    `fruit_${fid}`,
    [head(f.kind), f.lore, "", users.length ? `Users online: ${users.map((q) => mark(q.name)).join(", ")}` : "Nobody online has it."],
    plain(f.title),
  )
    .fact("skills", `${movesOf(fid).filter((m) => !m.toggle).length}`)
    .fact("form", forms.length ? some(forms.length, "form") : "No forms")
    .back(back);
  for (const s of forms) page.row(formArt(fid, s.key), `§7Mastery ${MOVES[s.toggle].lv}`, () => formPage(p, fid, s.key, here));
  for (const id of sets[0].ids) if (!MOVES[id].toggle) page.row(`skill_${id}`, `§7Mastery ${MOVES[id].lv}`, () => skillPage(p, id, here));
  return page.open(p);
}

function deeds(r) {
  const line = (name, n) => `${name}: ${mark(n)}`;
  return [
    head("Battles"),
    line("Foes defeated", num(r.foes)),
    line("Players defeated", num(r.players)),
    line("Admirals defeated", num(r.admirals)),
    line("Emperors defeated", num(r.emperors)),
    line("Deaths", num(r.deaths)),
    "",
    head("Power"),
    line("Highest mastery", r.best || "none yet"),
    line("Skills used", num(r.used)),
    line("Skill damage dealt", num(r.dmg)),
    line("Devil Fruits eaten", num(r.eaten)),
    line("Transformations", num(r.forms)),
    line("Time transformed", clock(r.ftime)),
    "",
    head("Journey"),
    line("Time played", clock(r.play)),
  ];
}

function recordsPage(p) {
  const r = records(p);
  const page = new Page("records", [...deeds(r), "", mark("Compare with others")])
    .fact("foes", num(r.foes + r.players + r.admirals + r.emperors))
    .fact("deaths", num(r.deaths))
    .fact("best", r.best || "None yet")
    .fact("played", clock(r.play))
    .back(() => hub(p));
  page.add("Everyone here", `§7${some(everyone().length, "player")} online`, ICON("players"), () => crew(p), "ahead");
  return page.open(p);
}

function crew(p) {
  const dex = dexOf(p);
  const rank = (q) => plvOf(q) * 1000 + (fruitOf(q) ? levelOf(q) : 0);
  const list = everyone().sort((a, b) => rank(b) - rank(a) || a.name.localeCompare(b.name));
  const page = new Page("players", ["Everyone in the world now, the strongest first."])
    .fact("online", `${list.length}`)
    .fact("users", `${list.filter((q) => fruitOf(q)).length}`)
    .back(() => hub(p));
  for (const q of list) {
    const fid = fruitOf(q);
    const f = FRUITS[fid];
    const known = f && (dex[fid] || q.id === p.id);
    const note = !f ? "no fruit" : known ? shortName(f) : "a fruit user";
    page.add(`${q.name}${q.id === p.id ? " (you)" : ""}`, `§7Level ${plvOf(q)} · ${note}`, known ? fruitIcon(fid) : ICON(f ? "unknown" : "profile"), () => card(p, q, () => crew(p)), "ahead");
  }
  return page.open(p);
}

function card(p, q, back) {
  if (!valid(q)) {
    tell(p, "§cThat player left the game.");
    return back();
  }
  const fid = fruitOf(q);
  const f = FRUITS[fid];
  if (f && q.id !== p.id) see(p, fid, 1);
  const hp = hpOf(q);
  const text = [f ? `${mark(plain(f.title))}\nMastery ${levelOf(q)} · ${plain(formLabel(fid, formOf(q)))}` : "No Devil Fruit"];
  const blades = carried(q);
  if (blades.length) text.push("", `Swords: ${blades.map((sid) => mark(SWORDS[sid].name)).join(", ")}`);
  const page = new Page("card", [...text, "", ...deeds(records(q))], q.name)
    .fact("level", `${plvOf(q)} of ${MAX_PLV}`)
    .fact("health", `${num(hp.now)} of ${num(hp.max)}`)
    .fact("mastery", f ? `${levelOf(q)}` : "None")
    .fact("carried", blades.length ? some(blades.length, "sword") : "No sword")
    .back(back);
  if (isAdmin(p)) page.act("manage", () => playerPage(p, q), "ahead");
  return page.open(p);
}

function statsPage(p) {
  const here = () => statsPage(p);
  const lv = plvOf(p);
  const hp = hpOf(p);
  const on = pget(p, "hud", true) !== false;
  const text = ["Fighting raises your level, and each level raises your HP and energy."];
  if (lv < MAX_PLV) text.push("", `Next level: ${mark(num(statMax(lv + 1)))} HP and energy.`);
  text.push("", `Mobs deal ${mark(`${Math.round(100 / Math.sqrt(scaleOf(lv)))}%`)} of their damage to you. Between players, the higher level hits harder and takes less.`);
  text.push("", `TruePiece bars: ${hudOn(p) ? "§2on" : !setting("hud") ? "§4switched off in this world" : on ? "hidden in spectator" : "§4off"}`);
  const page = new Page("stats", text)
    .fact("level", `${lv} of ${MAX_PLV}`)
    .fact("health", `${num(hp.now)} of ${num(hp.max)}`)
    .fact("energy", `${num(Math.floor(energyOf(p)))} of ${num(maxEnergy(p))}`)
    .fact("regen", `+${regenOf(p).toFixed(1)} a second`)
    .back(() => hub(p));
  levelBar(p, page);
  if (setting("hud")) {
    page.act(on ? "nobars" : "bars", () => {
      pset(p, "hud", !on);
      refreshHud(p);
      return here;
    });
  }
  page.row("stats", "§7How levels work", () => topic(p, "stats", here));
  return page.open(p);
}

const TOPICS = ["start", "menu", "fruit", "stats", "mastery", "forms", "swords", "ships", "kizaru", "kaido", "sea", "pvp", "commands"];

function bossText(id, level, chance, about) {
  const spawn = setting(chance);
  return [
    ...about,
    "",
    "He can't use his skills in water.",
    "",
    `He fights as a level ${mark(level)}: below that level he hurts you as if you were his equal.`,
    "",
    spoilsText(id),
    "",
    spawn > 0 ? `Chance of a natural spawn in this world: ${mark(`${spawn}%`)}.` : "He doesn't appear on his own in this world.",
  ];
}

function topicText(p, key) {
  const time = (k) => mark(setting(k) > 0 ? `${setting(k)} s` : "no limit");
  if (key === "start") {
    return [
      head("Welcome aboard"),
      "Devil Fruits are rare fruits that each grant one great power. Hold use to eat one. Its power joins your inventory as an item that can't be dropped and stays with you when you die.",
      "",
      head("This Logbook"),
      `Open it by using it, or with ${mark("/truepiece:fruit")}. Aim it at a player up to ${AIM} blocks away to see their card.`,
    ];
  }
  if (key === "menu") {
    return [
      "Hold your fruit's power or a sword and its skills open in a list on the right side of the screen. The lit skill is the picked one, with its energy cost.",
      "",
      head("Next skill"),
      "Crouch and stand up. That's the crouch button on a phone or tablet, Shift on a PC and the crouch button on a controller.",
      "",
      head("Use it"),
      "Hold the screen on a phone or tablet, right-click on a PC, pull the left trigger on a console.",
      "",
      head("Good to know"),
      "A dark row with a padlock unlocks at a higher mastery. One with an hourglass is recharging. In a form the list changes to the form's skills, and its last row changes you back.",
      "",
      "As the Azure Dragon, tap crouch quickly for the next skill and hold it to sink. As a reindeer, the dismount button picks the next skill. On a ship or a mount, pick a skill from the Skill Book instead.",
      "",
      "Each list remembers your last pick.",
    ];
  }
  if (key === "fruit") {
    return [
      "You can hold only one Devil Fruit's power. Eating a second fruit is refused: it would tear your body apart.",
      "",
      "A dropped fruit floats over the ground. Walk into it to pick it up. It lasts 10 minutes.",
      "",
      setting("lose_on_death") ? "§4In this world you lose your fruit when you die§r, and it drops where you fell." : "In this world you keep your fruit when you die.",
      "",
      "Whoever eats a fruit can never swim again.",
    ];
  }
  if (key === "stats") {
    const cost = setting("energy_cost");
    return [
      head("Level"),
      `Hitting and defeating foes gives level XP, with or without a Devil Fruit. Your HP and energy grow from ${mark(statMax(1))} at level 1 to ${mark(num(STAT_CAP))} at level ${MAX_PLV}. Leveling up fills both.`,
      "",
      head("Energy"),
      "Energy pays for skills. It comes back over time, twice as fast out of a fight, and fills up when you respawn. A transformation costs energy to start, and flying as light uses it every second.",
      "",
      head("Damage"),
      "Mobs hurt you less as your level grows. Between players, the higher level hits harder and takes less.",
      "",
      head("The bars"),
      setting("hud")
        ? "The top left corner shows your level, HP, energy, hunger and armour. The ship's wheel fills with your level XP. If another pack replaces the bars, hide them on the My Stats page."
        : "The TruePiece bars are switched off in this world, so you see the vanilla ones.",
      "",
      head("In this world"),
      cost > 0 ? `Skill energy cost: ${mark(`×${cost}`)}` : "Skills cost no energy.",
      `Energy regeneration: ${mark(`×${setting("energy_regen")}`)}`,
      setting("level_xp") > 0 ? `Level XP: ${mark(`×${setting("level_xp")}`)}` : "Levels don't change.",
    ];
  }
  if (key === "mastery") {
    return [
      "Mastery is how well you know your fruit. It grows as you fight.",
      "",
      `Hitting foes with your skills gives mastery XP, up to a limit each second. Defeating a foe with a skill gives ${mark("12 XP")}, a player ${mark("40 XP")}.`,
      "",
      `Every level makes your skills 1% stronger, up to mastery ${MAX_LEVEL}, and new skills and forms unlock along the way. The Skill Book shows when.`,
      "",
      `Mastery XP in this world: ${mark(`×${setting("xp_mult")}`)}`,
    ];
  }
  if (key === "forms") {
    return [
      "Use a form's skill to transform. While transformed, your skill menu holds the form's three skills, and its last row changes you back.",
      "",
      "Leaving a form starts its recharge. Some forms wear you out when they end.",
      "",
      head("How long they last"),
      `The dragon: ${time("dragon_time")}`,
      `Monster Point: ${time("monster_time")}`,
      `The Great Buddha: ${time("buddha_time")}`,
      `Gear Fourth and Fifth: ${time("gear_time")}`,
      `Pure Light: ${time("light_time")}`,
    ];
  }
  if (key === "swords") {
    return [
      "A sword is a weapon anyone can carry. Hold it and its three skills open in the skill menu, just like a fruit's. A form puts them away until you change back.",
      "",
      head("Grades, finest first"),
      ...gradeLines(),
      "",
      "Sword hits don't count toward your fruit's mastery. Dropped swords float over the ground, like fruits.",
    ];
  }
  if (key === "ships") return shipText();
  if (key === "kizaru") {
    return bossText(KIZARU, BOSS_LEVEL, "kizaru_spawn", [
      "He appears on the surface at any hour, never two close together, and hunts the players he sees. He fights with every skill of the Pika Pika no Mi. Hurt him badly and he becomes Pure Light, draws Ama no Murakumo and hurls a small sun.",
      "",
      "His body is light: many blows pass straight through him, and all of them while he flies. Skills always land.",
    ]);
  }
  if (key === "kaido") {
    return bossText(KAIDO, KAIDO_LEVEL, "kaido_spawn", [
      "He appears on the surface at any hour, never close to another boss, and hunts the players he sees. He fights with every skill of the Uo Uo no Mi, Model: Seiryu, and with his great club.",
      "",
      "Hurt him and he takes his hybrid form. Hurt him badly and he becomes the Azure Dragon and takes to the sky. The dragon comes back down after a while.",
    ]);
  }
  if (key === "sea") {
    return setting("sea_weakness")
      ? ["In deep water a Devil Fruit user sinks, grows weak and can't use skills, and any form ends.", "", "Stay out of the sea, or sail on a ship."]
      : ["In this world the sea is calm: it doesn't drain Devil Fruit users."];
  }
  if (key === "pvp") {
    return setting("fruit_pvp") && world.gameRules.pvp
      ? [`Skills can hurt players here. They deal ${mark(`${Math.round(setting("pvp_mult") * 100)}%`)} of their damage.`, "", "Players in creative can't be hurt."]
      : ["Skills can't hurt players here. Fights between players are switched off in this world."];
  }
  const lines = [head("Everyone"), mark("/truepiece:fruit"), mark("/truepiece:logbook"), "  Open this Logbook"];
  if (isAdmin(p)) {
    const list = [
      ["admin", "Open the admin panel"],
      ["givefruit <players> <fruit>", "Give fruit items"],
      ["setfruit <players> <fruit>", "Grant a power"],
      ["removefruit <players>", "Take a power"],
      ["mastery <players> <level>", "Set mastery"],
      ["level <players> <level>", "Set level"],
      ["givesword <players> <sword>", "Give a sword"],
      ["giveship <players> <ship>", "Give a ship"],
      ["info <players>", "See who has what"],
    ];
    lines.push("", head("Admins"), ...list.flatMap(([c, what]) => [mark(`/truepiece:${c}`), `  ${what}`]));
  }
  return lines;
}

function guide(p) {
  const page = new Page("guide", ["Everything about TruePiece in this world. Pick a topic."]).back(() => hub(p));
  for (const key of TOPICS) page.row(key, `§7${SUBS[key]}`, () => topic(p, key, () => guide(p)));
  return page.open(p);
}

function topic(p, key, back) {
  return new Page(key, topicText(p, key)).back(back).open(p);
}

function settingsPage(p) {
  const here = () => settingsPage(p);
  const page = new Page("settings", ["Your own options. Pick one to change it."]).back(() => hub(p));
  const toggle = (name, world, now, set) => {
    const off = !setting(world);
    page.add(name, off ? "§cOff in this world" : now ? "§aOn" : "§cOff", ICON(now && !off ? "on" : "off"), () => {
      set(!now);
      return here;
    });
  };
  toggle("Logbook in inventory", "logbook", pget(p, "logbook", true) !== false, (v) => {
    pset(p, "logbook", v);
    tidyLogbook(p);
    if (!v) tell(p, "§7Open the Logbook any time with /truepiece:fruit.");
  });
  toggle("Awakening cutscenes", "cutscenes", pget(p, "cine_off", false) !== true, (v) => pset(p, "cine_off", !v));
  toggle("TruePiece bars", "hud", pget(p, "hud", true) !== false, (v) => {
    pset(p, "hud", v);
    refreshHud(p);
  });
  const view = viewOf(p);
  page.add("Dragon form camera", `§b${VIEWS[view]}`, ICON("film"), () => {
    chooseView(p, (view + 1) % VIEWS.length);
    return here;
  });
  return page.open(p);
}

function aimedPlayer(p) {
  try {
    for (const hit of p.getEntitiesFromViewDirection({ maxDistance: AIM })) {
      if (isPlayer(hit.entity) && hit.entity.id !== p.id) return hit.entity;
    }
  } catch {}
  return undefined;
}

world.afterEvents.itemUse.subscribe(({ source: p, itemStack }) => {
  if (!isPlayer(p) || itemStack?.typeId !== LOGBOOK || blocked(p)) return;
  const q = aimedPlayer(p);
  system.run(() => (q ? openCard(p, q) : openHub(p)));
});
