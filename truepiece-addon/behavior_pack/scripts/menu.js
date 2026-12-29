import { world, system } from "@minecraft/server";
import { ModalFormData } from "@minecraft/server-ui";
import { isPlayer, pget, pjson, pjsonSet, pset, setting, tell, valid } from "./core.js";
import {
  FRUITS,
  MAX_LEVEL,
  MOVES,
  arrange,
  blocked,
  cast,
  cooldownLeft,
  expectedSkills,
  formLabel,
  formOf,
  fruitOf,
  hiddenSkills,
  levelOf,
  menuHooks,
  power,
  skillSlot,
  syncSkills,
  xpNeeded,
  xpOf,
} from "./fruits.js";
import { LOGBOOK, dexOf, records, see, tidyLogbook } from "./records.js";
import { GRADES, GRADE_ORDER, SWORDS, carried, carries, giveSword, gradeText } from "./swords.js";
import { ICON, PAGES, Page, bar, clock, fruitIcon, isAdmin, itemIcon, nav, num, plain, shortName, show } from "./ui.js";
import { adminHub, playerPage } from "./admin.js";
import { MAX_PLV, STAT_CAP, costOf, energyOf, hpOf, maxEnergy, plvOf, pxpNeeded, pxpOf, regenOf, scaleOf, statMax } from "./stats.js";
import { hudOn, refreshHud } from "./hud.js";
import { BOSS_LEVEL } from "./kizaru.js";
import { chooseView } from "./seiryu.js";
import { VIEWS, viewOf } from "./wide.js";
import { SHIPS, fleet, giveShip, packUp } from "./ships.js";

export { giveFruitItem, openAdmin, openSettings } from "./admin.js";

const TITLE = "TruePiece Logbook";
const PLACES = ["Slot 1", "Slot 2", "Slot 3", "Slot 4", "Slot 5", "Slot 6", "Slot 7", "Slot 8", "Slot 9", "Inventory", "Don't carry"];
const AIM = 8;
const WORLDS = { "minecraft:overworld": "the Overworld", "minecraft:nether": "the Nether", "minecraft:the_end": "the End" };

const movesOf = (fid) => Object.keys(FRUITS[fid]?.moves ?? {}).map((id) => MOVES[id]);
const unlocked = (p, id) => levelOf(p) >= MOVES[id].lv;
const skillIcon = (p, id) => (unlocked(p, id) ? itemIcon(id) : ICON(`locked_${id}`));
const everyone = () => world.getAllPlayers();

export async function openHub(p) {
  await nav(p, () => hub(p));
}

export const openFruitMenu = openHub;

export async function openCard(p, q) {
  await nav(p, () => card(p, q, undefined));
}

function skillSets(fid) {
  const f = FRUITS[fid];
  if (!f) return [];
  const all = movesOf(fid);
  const sets = [{ key: "", label: "Human", ids: all.filter((m) => !m.form).map((m) => m.id) }];
  for (const form of Object.keys(f.forms ?? {})) {
    const toggle = all.find((m) => m.toggle === form)?.id;
    sets.push({ key: form, label: formLabel(fid, form), toggle, ids: all.filter((m) => m.form === form).map((m) => m.id) });
  }
  return sets;
}

function setOf(id) {
  return skillSets(MOVES[id].fruit).find((s) => s.ids.includes(id));
}

function masteryLine(p) {
  const lv = levelOf(p);
  if (lv >= MAX_LEVEL) return `§7Mastery §b${lv}§7/${MAX_LEVEL}  §6MAX`;
  const need = xpNeeded(lv);
  const xp = xpOf(p);
  return `§7Mastery §b${lv}§7/${MAX_LEVEL}  ${bar(xp / need)} §7${Math.floor(xp)}/${need}`;
}

function levelLine(p) {
  const lv = plvOf(p);
  if (lv >= MAX_PLV) return `§7Level §6${lv}§7/${MAX_PLV}  §6MAX`;
  const need = pxpNeeded(lv);
  const xp = pxpOf(p);
  return `§7Level §6${lv}§7/${MAX_PLV}  ${bar(xp / need)} §7${Math.floor(xp)}/${need}`;
}

function vitalsLine(p) {
  const hp = hpOf(p);
  return `§7HP §c${hp.now}§7/${hp.max} §7· Energy §b${Math.floor(energyOf(p))}§7/${maxEnergy(p)}`;
}

function costLine(p, m) {
  const cost = costOf(m);
  if (cost <= 0) return "§7Energy: §bfree";
  const full = cost > maxEnergy(p) ? " §8(a full bar pays for it)" : "";
  return `§7Energy${m.toggle ? " to transform" : ""}: §b${cost}${full}`;
}

function formLine(p) {
  return `§7Form: §3${formLabel(fruitOf(p), formOf(p))} §7· Power §b×${power(p).toFixed(2)}`;
}

function whereOf(m) {
  if (m.toggle) return `Turns you into ${formLabel(m.fruit, m.toggle)}`;
  return m.form ? `${formLabel(m.fruit, m.form)} skill` : "Human skill";
}

function stateOf(p, id) {
  const m = MOVES[id];
  if (!unlocked(p, id)) return `§8Unlocks at mastery ${m.lv}`;
  if (hiddenSkills(p).has(id)) return "§8Not carried";
  const form = formOf(p);
  if (m.toggle && form === m.toggle) return "§1Active now";
  const left = cooldownLeft(p, id);
  if (left > 0) return `§4Recharging · ${Math.ceil(left / 20)}s`;
  if (m.toggle && form) return "§8Leave your form first";
  if (!m.toggle && (m.form ?? "") !== form) return `§8For ${m.form ? formLabel(m.fruit, m.form) : "your Human"} form`;
  return "§2Ready";
}

function carriedOf(p, id) {
  if (hiddenSkills(p).has(id)) return "§8not carried";
  const at = skillSlot(p, id);
  if (at < 0) return "§8put away until it can be used";
  return at <= 8 ? `§bhotbar slot ${at + 1}` : "§binventory";
}

function tip() {
  const tips = [
    "Sneak and use any skill to open your Logbook.",
    "Aim your Logbook at a player to see their card.",
    "Hotbar Layout puts every skill on the slot you choose.",
    "Each mastery level makes your skills 1% stronger.",
    "A form swaps your skills for three of its own.",
    "A fruit's page fills in when you hold one or see a user's card.",
    "Use a ship on open water to launch it. Five can sail together.",
  ];
  if (setting("sea_weakness")) tips.push("Devil Fruit users sink in deep water.");
  return tips[Math.floor(Math.random() * tips.length)];
}

function hub(p) {
  const fid = fruitOf(p);
  const f = FRUITS[fid];
  const dex = dexOf(p);
  const ids = Object.keys(FRUITS);
  const lines = [`§l§f${p.name}§r`, levelLine(p), vitalsLine(p)];
  if (f) {
    const hidden = hiddenSkills(p);
    const mine = expectedSkills(p).filter((id) => MOVES[id].fruit && !hidden.has(id));
    const ready = mine.filter((id) => cooldownLeft(p, id) <= 0).length;
    lines.push(`§7Devil Fruit: ${f.title}`, masteryLine(p), formLine(p), `§7Skills ready: §a${ready}§7/${mine.length}`);
  } else {
    lines.push("§7You haven't eaten a Devil Fruit.", "§7Find one and eat it to gain its power. Whoever eats one can never swim again.");
  }
  lines.push(`§7Encyclopedia: §b${ids.filter((id) => dex[id]).length}§7/${ids.length} fruits`, "", `§8Tip: ${tip()}`);
  const page = new Page(TITLE, lines.join("\n"));
  if (f) {
    const all = movesOf(fid);
    page.add(`My Devil Fruit\n§8${shortName(f)}`, fruitIcon(fid), () => fruitPage(p));
    page.add(`Skill Book\n§8${all.filter((m) => unlocked(p, m.id)).length} of ${all.length} unlocked`, ICON("skills"), () => skillBook(p));
    page.add("Hotbar Layout\n§8Choose each skill's slot", ICON("hotbar"), () => layout(p));
  } else page.add("Devil Fruits\n§8What they are", ICON("fruits"), () => topic(p, "fruits", () => hub(p)));
  const blades = carried(p);
  page.add(`Swords\n§8${blades.length ? `${blades.length} carried` : "Graded blades and their skills"}`, ICON("swords"), () => swordsPage(p));
  const mine = fleet(p).length;
  page.add(`Ships\n§8${mine ? `${mine} of yours on the water` : "Sail with a crew of five"}`, ICON("ships"), () => shipsPage(p));
  page.add(`My Stats\n§8Level ${plvOf(p)} · HP and energy`, ICON("stats"), () => statsPage(p));
  page.add("Fruit Encyclopedia\n§8Every fruit you've found", ICON("dex"), () => dexPage(p));
  page.add("Records\n§8Your journey so far", ICON("records"), () => recordsPage(p));
  page.add(`Players Online\n§8${everyone().length} in this world`, ICON("players"), () => crew(p));
  page.add("Guide\n§8How everything works", ICON("guide"), () => guide(p));
  page.add("Settings\n§8Your own options", ICON("settings"), () => settingsPage(p));
  if (isAdmin(p)) page.add("Admin Panel\n§8Run Devil Fruits here", ICON("admin"), () => adminHub(p));
  page.add("Close", ICON("close"), undefined);
  return page.open(p);
}

PAGES.hub = hub;

function formState(p, set) {
  const id = set.toggle;
  if (!unlocked(p, id)) return `§8Unlocks at mastery ${MOVES[id].lv}`;
  if (formOf(p) === set.key) return "§1Active now";
  const left = cooldownLeft(p, id);
  if (left > 0) return `§4Recharging · ${Math.ceil(left / 20)}s`;
  if (formOf(p)) return "§8Leave your form first";
  return "§2Ready";
}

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
  const lv = levelOf(p);
  const next = movesOf(fid)
    .filter((m) => m.lv > lv)
    .sort((a, b) => a.lv - b.lv)[0];
  const lines = [
    f.title,
    `§7${f.kind}`,
    "",
    `§f${f.lore}`,
    "",
    masteryLine(p),
    next ? `§7Next unlock: ${next.name}§r §7at mastery §b${next.lv}` : "§6Every skill is unlocked!",
    formLine(p),
  ];
  const page = new Page(shortName(f), lines.join("\n"));
  for (const set of skillSets(fid).slice(1)) {
    if (set.toggle) page.add(`${set.label}\n${formState(p, set)}`, skillIcon(p, set.toggle), () => formPage(p, set.key));
  }
  for (const [label, act, icon, stay] of extraRows(p)) {
    page.add(label, ICON(icon ?? "film"), () => {
      act();
      return stay ? () => fruitPage(p) : undefined;
    });
  }
  page.add("Put my skills back\n§8On their slots", ICON("hotbar"), () => {
    if (!syncSkills(p, true).length) tell(p, "§bYour skills are on your hotbar.");
    return () => fruitPage(p);
  });
  page.add("Back", ICON("back"), () => hub(p));
  return page.open(p);
}

function formPage(p, form) {
  const fid = fruitOf(p);
  const def = FRUITS[fid]?.forms?.[form];
  const set = skillSets(fid).find((s) => s.key === form);
  if (!def || !set?.toggle) return fruitPage(p);
  const tog = MOVES[set.toggle];
  const lines = [`§l${tog.name}§r`, formState(p, set).replace(/^§[0-9a-f]/, "§7"), "", `§f${tog.info}`, "", `§7Power: §b×${def.power}`, `§7Unlocks at mastery §b${tog.lv}`];
  if (def.exitCooldown) lines.push(`§7Recharge after leaving: §b${def.exitCooldown}s`);
  if (def.limit) lines.push(`§7Lasts: §b${setting(def.limit) > 0 ? `${setting(def.limit)}s` : "no limit"}`);
  lines.push("", "§fIts skills");
  for (const id of set.ids) {
    const m = MOVES[id];
    lines.push(`${m.name}§r §8· mastery ${m.lv}`, `§7  ${m.info}`);
  }
  const page = new Page(plain(def.label), lines.join("\n"));
  if (unlocked(p, set.toggle)) {
    const active = formOf(p) === form;
    page.add(active ? `Leave ${plain(def.label)}\n§8Back to Human` : `Transform\n§8Into ${plain(def.label)}`, skillIcon(p, set.toggle), () => {
      cast(p, set.toggle);
      return undefined;
    });
  }
  page.add("Back", ICON("back"), () => fruitPage(p));
  return page.open(p);
}

function skillBook(p) {
  const fid = fruitOf(p);
  const f = FRUITS[fid];
  if (!f) return hub(p);
  const all = movesOf(fid);
  const page = new Page(
    "Skill Book",
    [f.title, `§7Skills unlocked: §b${all.filter((m) => unlocked(p, m.id)).length}§7/${all.length}`, "", "§7Pick a skill to read about it or change where you carry it."].join("\n"),
  );
  for (const set of skillSets(fid)) {
    for (const id of set.ids) page.add(`${plain(MOVES[id].name)}\n${stateOf(p, id)}`, skillIcon(p, id), () => skillPage(p, id));
  }
  page.add("Back", ICON("back"), () => hub(p));
  return page.open(p);
}

function carryRows(page, p, id, here) {
  const m = MOVES[id];
  const hidden = hiddenSkills(p);
  if (hidden.has(id)) {
    page.add("Carry it again\n§8Back on its slot", ICON("on"), () => {
      hidden.delete(id);
      pjsonSet(p, "hide", [...hidden]);
      syncSkills(p, true);
      tell(p, `§b${plain(m.name)} is back in your inventory.`);
      return here;
    });
  } else {
    page.add("Stop carrying it\n§8Frees its slot", ICON("off"), () => {
      hidden.add(id);
      pjsonSet(p, "hide", [...hidden]);
      syncSkills(p);
      tell(p, `§7${plain(m.name)} is put away. Carry it again from ${m.sword ? "the sword's page" : "the Skill Book or Hotbar Layout"}.`);
      return here;
    });
  }
}

function skillPage(p, id) {
  const m = MOVES[id];
  if (!m || fruitOf(p) !== m.fruit) return skillBook(p);
  const lv = levelOf(p);
  const lines = [`§l${m.name}§r`, `§7${whereOf(m)}`, "", `§f${m.info}`, "", `§7Mastery needed: §b${m.lv}${lv < m.lv ? ` §8(you're at ${lv})` : ""}`];
  if (m.toggle) {
    const def = FRUITS[m.fruit].forms?.[m.toggle];
    if (def?.exitCooldown) lines.push(`§7Recharge after leaving: §b${def.exitCooldown}s`);
  } else lines.push(`§7Recharge: §b${m.cd}s`);
  lines.push(costLine(p, m));
  if (lv >= m.lv) lines.push(`§7Carried: ${carriedOf(p, id)}`);
  lines.push(`§7Now: ${stateOf(p, id).replace(/^§[0-9a-f]/, "§f")}`);
  const page = new Page(plain(m.name), lines.join("\n"));
  const here = () => skillPage(p, id);
  if (lv >= m.lv && !m.toggle) carryRows(page, p, id, here);
  if (lv >= m.lv) page.add("Change its slot\n§8Hotbar Layout", ICON("hotbar"), () => layoutSet(p, setOf(id), here));
  page.add("Back", ICON("back"), () => skillBook(p));
  return page.open(p);
}

function hotbarLines(p) {
  let inv;
  try {
    inv = p.getComponent("minecraft:inventory")?.container;
  } catch {}
  if (!inv) return [];
  const out = [];
  for (let i = 0; i < 9; i++) {
    const it = inv.getItem(i);
    const id = it?.typeId?.startsWith("truepiece:") ? it.typeId.slice(10) : "";
    const name = MOVES[id] ? MOVES[id].name : SWORDS[id] ? SWORDS[id].title : it?.typeId === LOGBOOK ? "§6Logbook" : it ? "§8(another item)" : "§8(empty)";
    out.push(`§7${i + 1}  ${name}`);
  }
  return out;
}

function layout(p) {
  const fid = fruitOf(p);
  if (!FRUITS[fid]) return hub(p);
  const sets = skillSets(fid).filter((s) => !s.key || (s.toggle && unlocked(p, s.toggle)));
  const page = new Page(
    "Hotbar Layout",
    [
      "§7Choose where each skill goes: a hotbar slot, your inventory, or not carried at all.",
      "§7Each form has its own layout: its skills take their slots while you're transformed.",
      "",
      "§fYour hotbar now",
      ...hotbarLines(p),
    ].join("\n"),
  );
  for (const set of sets) {
    const n = set.ids.filter((id) => unlocked(p, id)).length;
    page.add(`${set.label} skills\n§8${n} unlocked`, set.key ? skillIcon(p, set.toggle) : ICON("profile"), () => layoutSet(p, set, () => layout(p)));
  }
  page.add("Reset the layout\n§8Every skill in its first place", ICON("hourglass"), () => {
    pjsonSet(p, "slots", undefined);
    pjsonSet(p, "hide", undefined);
    arrange(p, {});
    tell(p, "§bYour skills are back in their first places.");
    return () => layout(p);
  });
  page.add("Back", ICON("back"), () => hub(p));
  return page.open(p);
}

function placeIndex(p, id, hidden, slots) {
  if (hidden.has(id)) return 10;
  const at = skillSlot(p, id);
  const m = MOVES[id];
  const s = at >= 0 ? at : (slots[id] ?? (m.slotOf ? slots[m.slotOf] : undefined));
  if (typeof s !== "number") return 9;
  return s >= 0 && s <= 8 ? s : 9;
}

async function layoutSet(p, set, back) {
  const ids = (set?.ids ?? []).filter((id) => unlocked(p, id));
  if (!ids.length) {
    tell(p, "§7No skills are unlocked there yet.");
    return back;
  }
  const hidden = hiddenSkills(p);
  const slots = pjson(p, "slots", {});
  const form = new ModalFormData().title(`${set.label} skills`);
  for (const id of ids) {
    const m = MOVES[id];
    form.dropdown(plain(m.name), m.toggle ? PLACES.slice(0, 10) : PLACES, { defaultValueIndex: placeIndex(p, id, hidden, slots) });
  }
  form.submitButton("Save");
  const r = await show(p, form);
  if (r.canceled || !r.formValues || !valid(p)) return back;
  const plan = {};
  ids.forEach((id, i) => {
    const v = Number(r.formValues[i]);
    plan[id] = v < 9 ? v : v === 9 ? "bag" : "hide";
  });
  const reserved = {};
  if (set.key && set.toggle) {
    const at = placeIndex(p, set.toggle, hidden, slots);
    if (at < 9) reserved[at] = set.toggle;
  }
  const { clashes, blocked: full } = arrange(p, plan, reserved);
  for (const [id, other] of clashes) {
    tell(p, `§e${plain(MOVES[id].name)} and ${plain(MOVES[other].name)} picked the same slot, so ${plain(MOVES[id].name)} went to your inventory.`);
  }
  for (const id of full) tell(p, `§eYour inventory had no room to clear ${plain(MOVES[id].name)}'s slot, so it went to a free one.`);
  if (!clashes.length && !full.length) tell(p, "§bHotbar layout saved.");
  return back;
}

const swordSet = (sid) => ({ key: "", label: SWORDS[sid].name, ids: SWORDS[sid].skills });

function swordState(p, id) {
  const m = MOVES[id];
  if (!carries(p, m.sword)) return "§8Carry the sword to use it";
  if (hiddenSkills(p).has(id)) return "§8Not carried";
  if (formOf(p)) return "§8Leave your form first";
  const left = cooldownLeft(p, id);
  if (left > 0) return `§4Recharging · ${Math.ceil(left / 20)}s`;
  return "§2Ready";
}

function swordsPage(p) {
  const have = carried(p);
  const lines = [
    "§fEvery sword has a grade.",
    "§7A finer grade cuts harder and makes the sword's three skills stronger.",
    "",
    "§7Carry a sword anywhere in your inventory and its three skills join your hotbar. A form puts them away until you change back.",
    "§7Hold it to take its stance. Hit to slash: three hits in a row end in a finishing cut that also strikes the foes beside your target.",
    "",
    "§fGrades",
    ...GRADE_ORDER.map((g) => `§6${GRADES[g].name} §8(${GRADES[g].label}) §7hits for §f${GRADES[g].damage}§7, skills §f×${GRADES[g].power}`),
  ];
  const page = new Page("Swords", lines.join("\n"));
  for (const [sid, sw] of Object.entries(SWORDS)) {
    page.add(`${plain(sw.title)}\n${have.includes(sid) ? "§2Carried" : `§8${GRADES[sw.grade].name}`}`, itemIcon(sid), () => swordPage(p, sid));
  }
  page.add("Back", ICON("back"), () => hub(p));
  return page.open(p);
}

function swordPage(p, sid) {
  const sw = SWORDS[sid];
  const g = GRADES[sw.grade];
  const has = carries(p, sid);
  const lines = [
    `§l${sw.title}§r`,
    gradeText(sid),
    "",
    `§f${sw.lore}.`,
    "",
    `§7Each hit: §b${g.damage}§7 damage. The third hit in a row is a finishing cut.`,
    `§7Skill power: §b×${g.power}`,
    has ? "§7You carry it, so its skills are in your inventory." : "§7You don't carry it.",
    "",
    "§fIts skills",
  ];
  for (const id of sw.skills) lines.push(`${MOVES[id].name}§r §8· recharge ${MOVES[id].cd}s · energy ${costOf(MOVES[id])}`, `§7  ${MOVES[id].info}`);
  const page = new Page(plain(sw.title), lines.join("\n"));
  for (const id of sw.skills) page.add(`${plain(MOVES[id].name)}\n${swordState(p, id)}`, itemIcon(id), () => swordSkill(p, id));
  if (has) page.add("Change their slots\n§8Hotbar Layout", ICON("hotbar"), () => layoutSet(p, swordSet(sid), () => swordPage(p, sid)));
  if (isAdmin(p)) {
    page.add("Give me this sword\n§8Admin", ICON("give"), () => {
      if (giveSword(p, sid)) tell(p, `§bYou now carry the ${sw.title}§b.`);
      return () => swordPage(p, sid);
    });
  }
  page.add("Back", ICON("back"), () => swordsPage(p));
  return page.open(p);
}

function swordSkill(p, id) {
  const m = MOVES[id];
  const sid = m.sword;
  const has = carries(p, sid);
  const lines = [`§l${m.name}§r`, `§7${SWORDS[sid].name} skill · ${gradeText(sid)}`, "", `§f${m.info}`, "", `§7Recharge: §b${m.cd}s`, costLine(p, m)];
  if (has) lines.push(`§7Carried: ${carriedOf(p, id)}`);
  lines.push(`§7Now: ${swordState(p, id).replace(/^§[0-9a-f]/, "§f")}`);
  const page = new Page(plain(m.name), lines.join("\n"));
  const here = () => swordSkill(p, id);
  if (has) {
    carryRows(page, p, id, here);
    page.add("Change its slot\n§8Hotbar Layout", ICON("hotbar"), () => layoutSet(p, swordSet(sid), here));
  }
  page.add("Back", ICON("back"), () => swordPage(p, sid));
  return page.open(p);
}

function shipLines() {
  return [
    "§fA ship is an item until you launch it.",
    "",
    "§7Face open water and use the ship to launch it, then board it like any boat. The first aboard takes the wheel. The others sit on the benches and can still use their skills.",
    "",
    "§7At the wheel, push forward to sail where you look and pull back to back up. Sneak to get off. If the captain leaves, the next in line takes the wheel.",
    "",
    "§7Nothing can sink a ship. Sneak and hit yours when it's empty to pack it up. Others may sail it, but only you can pack it up.",
    "",
    `§7Ship speed in this world: §b×${setting("ship_speed")}`,
  ];
}

function shipPlace(o) {
  const at = `${Math.round(o.at.x)} ${Math.round(o.at.y)} ${Math.round(o.at.z)}`;
  return o.far === undefined ? `in ${WORLDS[o.dim]} at ${at}` : `${num(o.far)} block${o.far === 1 ? "" : "s"} away at ${at}`;
}

function shipsPage(p) {
  const mine = fleet(p);
  const page = new Page("Ships", shipLines().join("\n"));
  for (const [type, k] of Object.entries(SHIPS)) {
    const n = mine.filter((o) => o.type === type).length;
    page.add(`${k.name}\n${n ? `§2${n} on the water` : `§8${k.seats} seats`}`, itemIcon(k.item), () => shipPage(p, type));
  }
  page.add("Back", ICON("back"), () => hub(p));
  return page.open(p);
}

function shipPage(p, type) {
  const k = SHIPS[type];
  const mine = fleet(p).filter((o) => o.type === type);
  const lines = [`§l${k.title}§r`, `§f${k.lore}.`, "", "§fCraft it at a crafting table", ...k.recipe.map((row) => `§7  ${row}`), "", "§fYours"];
  if (!mine.length) lines.push("§7  None on the water");
  for (const o of mine) lines.push(`§7  ${shipPlace(o)}${o.close ? "" : " §8· get closer to pack it up"}`);
  const page = new Page(k.name, lines.join("\n"));
  const here = () => shipPage(p, type);
  for (const o of mine) {
    if (!o.close) continue;
    page.add(`Pack it up\n§8${o.far} block${o.far === 1 ? "" : "s"} away`, ICON("ships"), () => {
      const why = packUp(p, o.live);
      if (!why) return undefined;
      tell(p, why);
      return here;
    });
  }
  if (isAdmin(p)) {
    page.add("Give me this ship\n§8Admin", ICON("give"), () => {
      if (giveShip(p, type)) tell(p, `§bYou now carry the ${k.title}§b.`);
      return here;
    });
  }
  page.add("Back", ICON("back"), () => shipsPage(p));
  return page.open(p);
}

function dexPage(p) {
  const dex = dexOf(p);
  const ids = Object.keys(FRUITS);
  const page = new Page(
    "Fruit Encyclopedia",
    [
      `§7Pages filled: §b${ids.filter((id) => dex[id]).length}§7/${ids.length}`,
      "",
      "§7A fruit's page fills in when you hold one, eat one, or see the card of a player who has it.",
    ].join("\n"),
  );
  for (const fid of ids) {
    const f = FRUITS[fid];
    if (dex[fid]) page.add(`${shortName(f)}\n§8${f.kind}${dex[fid] >= 2 ? " · eaten" : ""}`, fruitIcon(fid), () => dexEntry(p, fid));
    else page.add(`???\n§8An unknown ${f.kind} fruit`, ICON(`unknown_${fid}`), () => dexEntry(p, fid));
  }
  page.add("Back", ICON("back"), () => hub(p));
  return page.open(p);
}

function dexEntry(p, fid) {
  const f = FRUITS[fid];
  const back = () => dexPage(p);
  if (!dexOf(p)[fid]) {
    const page = new Page("???", `§8This page is still blank.\n\n§7An unknown ${f.kind} fruit. Hold one, eat one, or see the card of a player who has it to fill in this page.`);
    page.add("Back", ICON("back"), back);
    return page.open(p);
  }
  const lines = [f.title, `§7${f.kind}`, "", `§f${f.lore}`, "", "§fForms"];
  const sets = skillSets(fid).filter((s) => s.key && s.toggle);
  if (!sets.length) lines.push("§7  None");
  for (const set of sets) lines.push(`§7  ${set.label} §8· mastery ${MOVES[set.toggle].lv}`);
  lines.push("", "§fSkills");
  for (const m of movesOf(fid)) {
    if (!m.toggle) lines.push(`${m.name}§r §8· mastery ${m.lv}${m.form ? ` · ${formLabel(fid, m.form)}` : ""}`);
  }
  const users = everyone().filter((q) => fruitOf(q) === fid);
  lines.push("", users.length ? `§7Users online: §f${users.map((q) => q.name).join(", ")}` : "§7Nobody online has it.");
  const page = new Page(shortName(f), lines.join("\n"));
  page.add("Back", ICON("back"), back);
  return page.open(p);
}

function recordsPage(p) {
  const r = records(p);
  const page = new Page(
    "Records",
    [
      "§fYour journey so far",
      "",
      `§7Skills used: §b${num(r.used)}`,
      `§7Skill damage dealt: §b${num(r.dmg)}`,
      `§7Foes defeated: §b${num(r.foes)}`,
      `§7Players defeated: §b${num(r.players)}`,
      `§7Admirals defeated: §b${num(r.admirals)}`,
      `§7Transformations: §b${num(r.forms)}`,
      `§7Time transformed: §b${clock(r.ftime)}`,
      `§7Highest mastery: §b${r.best || "-"}`,
      `§7Devil Fruits eaten: §b${num(r.eaten)}`,
      `§7Deaths: §b${num(r.deaths)}`,
      `§7Time played: §b${clock(r.play)}`,
    ].join("\n"),
  );
  page.add("Players Online\n§8Compare with others", ICON("players"), () => crew(p));
  page.add("Back", ICON("back"), () => hub(p));
  return page.open(p);
}

function crew(p) {
  const dex = dexOf(p);
  const rank = (q) => plvOf(q) * 1000 + (fruitOf(q) ? levelOf(q) : 0);
  const list = everyone().sort((a, b) => rank(b) - rank(a) || a.name.localeCompare(b.name));
  const page = new Page("Players Online", "§7Everyone in the world now, the strongest first. Pick a player to see their card.");
  for (const q of list) {
    const fid = fruitOf(q);
    const f = FRUITS[fid];
    let line = `§8Level ${plvOf(q)} · no Devil Fruit`;
    let icon = ICON("profile");
    if (f && (dex[fid] || q.id === p.id)) {
      line = `§8Level ${plvOf(q)} · ${shortName(f)} · mastery ${levelOf(q)}`;
      icon = fruitIcon(fid);
    } else if (f) {
      line = `§8Level ${plvOf(q)} · a Devil Fruit user`;
      icon = ICON("unknown");
    }
    page.add(`${q.name}${q.id === p.id ? " (you)" : ""}\n${line}`, icon, () => card(p, q, () => crew(p)));
  }
  page.add("Back", ICON("back"), () => hub(p));
  return page.open(p);
}

function card(p, q, back) {
  if (!valid(q)) {
    tell(p, "§cThat player left the game.");
    return back?.();
  }
  const fid = fruitOf(q);
  const f = FRUITS[fid];
  if (f && q.id !== p.id) see(p, fid, 1);
  const r = records(q);
  const lines = [`§l§f${q.name}§r`, `§7Level §6${plvOf(q)}§7/${MAX_PLV}`, vitalsLine(q), f ? `§7Devil Fruit: ${f.title}` : "§7No Devil Fruit"];
  if (f) lines.push(`§7Mastery §b${levelOf(q)}§7/${MAX_LEVEL}`, `§7Form: §3${formLabel(fid, formOf(q))}`);
  const blades = carried(q);
  if (blades.length) lines.push(`§7Swords: ${blades.map((sid) => SWORDS[sid].title).join("§7, ")}`);
  lines.push("", `§7Foes defeated: §b${num(r.foes)}`, `§7Players defeated: §b${num(r.players)}`, `§7Admirals defeated: §b${num(r.admirals)}`, `§7Highest mastery: §b${r.best || "-"}`, `§7Time played: §b${clock(r.play)}`);
  const page = new Page(`${q.name}'s card`, lines.join("\n"));
  if (isAdmin(p)) page.add("Manage this player\n§8Admin tools", ICON("admin"), () => playerPage(p, q));
  if (back) page.add("Back", ICON("back"), back);
  else page.add("Close", ICON("close"), undefined);
  return page.open(p);
}

function statsPage(p) {
  const lv = plvOf(p);
  const hp = hpOf(p);
  const mob = Math.round(100 / Math.sqrt(scaleOf(lv)));
  const lines = [
    "§l§fLevel, HP and energy§r",
    "",
    levelLine(p),
    `§7HP: §c${hp.now}§7/${hp.max}`,
    `§7Energy: §b${Math.floor(energyOf(p))}§7/${maxEnergy(p)} §8(+${regenOf(p).toFixed(1)} a second now)`,
  ];
  if (lv < MAX_PLV) lines.push(`§7Next level: §f${statMax(lv + 1)}§7 HP and energy`);
  lines.push(
    "",
    `§7Mobs deal §b${mob}%§7 of their damage to you.`,
    "§7Between players, the higher level hits harder and takes less.",
    "",
    `§7HUD: ${hudOn(p) ? "§2on" : setting("hud") ? "§4off" : "§4switched off in this world"}`,
  );
  const page = new Page("My Stats", lines.join("\n"));
  if (setting("hud")) {
    const on = pget(p, "hud", true) !== false;
    page.add(on ? "Hide the HUD\n§8Bring back the vanilla bars" : "Show the HUD\n§8HP, energy and hunger bars", ICON(on ? "off" : "on"), () => {
      pset(p, "hud", !on);
      refreshHud(p);
      return () => statsPage(p);
    });
  }
  page.add("How levels work\n§8Guide", ICON("guide"), () => topic(p, "stats", () => statsPage(p)));
  page.add("Back", ICON("back"), () => hub(p));
  return page.open(p);
}

const TOPICS = {
  start: ["Getting started", "logbook"],
  fruits: ["Devil Fruits", "fruits"],
  stats: ["Level, HP and energy", "stats"],
  mastery: ["Mastery", "mastery"],
  forms: ["Transformations", "forms"],
  swords: ["Swords and grades", "grades"],
  ships: ["Ships", "ships"],
  kizaru: ["Admiral Kizaru", "kizaru"],
  sea: ["The sea", "sea"],
  pvp: ["Fighting players", "pvp"],
  commands: ["Commands", "commands"],
};

function topicText(p, key) {
  const on = (k) => !!setting(k);
  const time = (k) => (setting(k) > 0 ? `${setting(k)} seconds` : "no limit");
  if (key === "start") {
    return [
      "§fDevil Fruits are rare fruits that each grant one great power.",
      "",
      "§7Hold use to eat one. Its skills appear in your inventory as items: use a skill to cast it. Skills can't be dropped and stay with you when you die.",
      "",
      "§7Open this Logbook by using it, by sneaking and using any skill, or with §f/truepiece:fruit§7.",
      "",
      `§7Aim the Logbook at a player up to ${AIM} blocks away to see their card.`,
    ];
  }
  if (key === "fruits") {
    return [
      "§fOne fruit, one power.",
      "",
      "§7You can hold only one Devil Fruit's power. Trying to eat a second fruit is refused: it would tear your body apart.",
      "",
      "§7A dropped fruit floats over the ground in 3D. Walk into it to pick it up. It lasts 10 minutes.",
      "",
      on("lose_on_death") ? "§cIn this world you lose your fruit when you die§7, and it drops where you fell." : "§7In this world you keep your fruit when you die.",
    ];
  }
  if (key === "stats") {
    const lines = [
      "§fYour level grows with every fight, with or without a Devil Fruit.",
      "",
      `§7Hitting and defeating foes gives level XP. Each level raises your HP and energy, from ${statMax(1)} at level 1 to ${STAT_CAP} at level ${MAX_PLV}. Leveling up fills both.`,
      "",
      "§7Energy pays for skills. It comes back over time, twice as fast out of a fight, and fills up when you respawn. A skill's page shows its cost, and holding a skill shows it on your energy bar. A transformation costs energy to start, and flying as light uses it every second.",
      "",
      "§7Mobs hurt you less as your level grows. Between players, the higher level hits harder and takes less.",
      "",
      setting("hud")
        ? "§7The HUD in the top left corner shows your level, HP, energy, hunger and armour. Its ship's wheel fills with your level XP. If another pack replaces the HUD, hide it in My Stats or Settings and the vanilla bars come back."
        : "§7The TruePiece HUD is switched off in this world, so you see the vanilla bars.",
      "",
    ];
    const cost = setting("energy_cost");
    lines.push(cost > 0 ? `§7Skill energy cost in this world: §b×${cost}` : "§7Skills cost no energy in this world.");
    lines.push(`§7Energy regeneration: §b×${setting("energy_regen")}`);
    lines.push(setting("level_xp") > 0 ? `§7Level XP: §b×${setting("level_xp")}` : "§7Levels don't change in this world.");
    return lines;
  }
  if (key === "mastery") {
    return [
      "§fMastery grows as you fight.",
      "",
      "§7Hitting foes with your skills gives mastery XP, up to a limit each second. Defeating a foe with a skill gives 12 XP, a player 40.",
      "",
      `§7Every level makes your skills 1% stronger, up to mastery ${MAX_LEVEL}, and new skills and forms unlock along the way. The Skill Book shows when.`,
      "",
      `§7Mastery XP in this world: §b×${setting("xp_mult")}`,
    ];
  }
  if (key === "forms") {
    return [
      "§fTransformations change your body.",
      "",
      "§7Use a form's skill to transform and again to change back. While transformed, three skills of the form take the slots of your base skills.",
      "",
      "§7Leaving a form starts its recharge. Some forms wear you out when they end.",
      "",
      `§7The dragon lasts ${time("dragon_time")}, Monster Point ${time("monster_time")}, the Great Buddha ${time("buddha_time")}, Gear Fourth and Gear Fifth ${time("gear_time")}, Pure Light ${time("light_time")}.`,
    ];
  }
  if (key === "swords") {
    return [
      "§fA sword is a weapon anyone can carry, with or without a Devil Fruit.",
      "",
      "§7Every sword has a grade, from the finest down:",
      ...GRADE_ORDER.map((g) => `§6  ${GRADES[g].name} §8(${GRADES[g].label})`),
      "",
      "§7Carry a sword and its three skills join your inventory. Use them like fruit skills: use casts, sneak + use opens this Logbook. A form puts them away until you change back.",
      "",
      "§7Hold the sword to take its stance and hit to slash. Three hits in a row end in a finishing cut. Sword hits don't count toward your fruit's mastery.",
      "",
      "§7Dropped swords float over the ground in 3D, like fruits.",
    ];
  }
  if (key === "ships") return shipLines();
  if (key === "kizaru") {
    const spawn = setting("kizaru_spawn");
    const fruit = setting("kizaru_fruit");
    return [
      "§fAdmiral Kizaru roams this world.",
      "",
      "§7He appears on the surface at any hour, never two close together, and hunts the players he sees. He fights with every skill of the Pika Pika no Mi: lasers, kicks at the speed of light, storms of pearls, blinding flashes and flight as an orb of light. Hurt him badly and he becomes Pure Light, draws Ama no Murakumo and hurls a small sun.",
      "",
      "§7His body is light: many blows pass straight through him, and all of them while he flies. Skills always land. He can't use his skills in water.",
      "",
      `§7He fights as a level ${BOSS_LEVEL}: below that level he hurts you as if you were his equal.`,
      "",
      `§7Beat him for treasure, and everyone who fought him gets level XP${fruit > 0 ? `. He drops the Pika Pika no Mi §b${fruit}%§7 of the time` : ""}.`,
      "",
      spawn > 0 ? `§7Chance of a natural spawn in this world: §b${spawn}%` : "§7He doesn't appear on his own in this world.",
    ];
  }
  if (key === "sea") {
    return on("sea_weakness")
      ? ["§fThe sea hates Devil Fruit users.", "", "§7In deep water you sink, grow weak and can't use your skills, and any form ends. Stay out of the sea, or sail on a ship."]
      : ["§fThe sea is calm here.", "", "§7In this world the sea doesn't drain Devil Fruit users."];
  }
  if (key === "pvp") {
    return on("fruit_pvp") && world.gameRules.pvp
      ? ["§fFruit skills can hurt players here.", "", `§7They deal §b${Math.round(setting("pvp_mult") * 100)}%§7 of their damage to players. Players in creative can't be hurt.`]
      : ["§fFruit skills can't hurt players here.", "", "§7Fights between players are switched off for Devil Fruits in this world."];
  }
  const lines = ["§f/truepiece:fruit §7or §f/truepiece:logbook", "§7  Open this Logbook."];
  if (isAdmin(p)) {
    lines.push(
      "",
      "§f/truepiece:admin §7· the admin panel",
      "§f/truepiece:givefruit <players> <fruit> §7· give fruit items",
      "§f/truepiece:setfruit <players> <fruit> §7· grant a power",
      "§f/truepiece:givesword <players> <sword> §7· give a sword",
      "§f/truepiece:giveship <players> <ship> §7· give a ship",
      "§f/truepiece:mastery <players> <level> §7· set mastery",
      "§f/truepiece:level <players> <level> §7· set level",
      "§f/truepiece:removefruit <players> §7· take a power",
      "§f/truepiece:info <players> §7· see who has what",
    );
  }
  return lines;
}

function guide(p) {
  const page = new Page("Guide", "§7Everything about Devil Fruits in this world. Pick a topic.");
  for (const [key, [label, icon]] of Object.entries(TOPICS)) page.add(label, ICON(icon), () => topic(p, key, () => guide(p)));
  page.add("Back", ICON("back"), () => hub(p));
  return page.open(p);
}

function topic(p, key, back) {
  const page = new Page(TOPICS[key][0], topicText(p, key).join("\n"));
  page.add("Back", ICON("back"), back);
  return page.open(p);
}

async function settingsPage(p) {
  const note = (k) => (setting(k) ? "" : " (switched off in this world)");
  const form = new ModalFormData()
    .title("Settings")
    .toggle(`Carry a Logbook in my inventory${note("logbook")}`, { defaultValue: pget(p, "logbook", true) !== false })
    .toggle("Sneak + use a skill opens the Logbook", { defaultValue: pget(p, "menu_sneak", true) !== false })
    .toggle(`Play awakening cutscenes${note("cutscenes")}`, { defaultValue: pget(p, "cine_off", false) !== true })
    .toggle(`Show the TruePiece HUD (HP, energy and hunger bars)${note("hud")}`, { defaultValue: pget(p, "hud", true) !== false })
    .dropdown("Camera in the Azure Dragon form", VIEWS, { defaultValueIndex: viewOf(p) })
    .submitButton("Save");
  const r = await show(p, form);
  if (r.canceled || !r.formValues || !valid(p)) return () => hub(p);
  const [book, sneak, cine, hud, view] = r.formValues;
  pset(p, "logbook", !!book);
  pset(p, "menu_sneak", !!sneak);
  pset(p, "cine_off", !cine);
  pset(p, "hud", !!hud);
  chooseView(p, Number(view) || 0);
  refreshHud(p);
  tidyLogbook(p);
  tell(p, "§aYour settings are saved.");
  if (!book) tell(p, "§7Open the Logbook any time with /truepiece:fruit.");
  return () => hub(p);
}

menuHooks.open = (p) => {
  if (pget(p, "menu_sneak", true) === false) return false;
  system.run(() => openHub(p));
  return true;
};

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
