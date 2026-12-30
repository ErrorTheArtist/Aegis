import { world, ItemStack } from "@minecraft/server";
import { ModalFormData } from "@minecraft/server-ui";
import { SETTINGS, setSetting, setting, tell, valid } from "./core.js";
import { spawnDrop } from "./drops.js";
import {
  FRUITS,
  MAX_LEVEL,
  clearFruit,
  formLabel,
  formOf,
  fruitOf,
  grantFruit,
  levelOf,
  resetCooldowns,
  setLevel,
  xpNeeded,
  xpOf,
} from "./fruits.js";
import { dexOf, records } from "./records.js";
import { GRADES, SWORDS, carried, giveSword } from "./swords.js";
import { SHIPS, afloat, giveShip } from "./ships.js";
import { ICON, PAGES, Page, clock, fruitIcon, isAdmin, itemIcon, nav, num, plain, shortName, show } from "./ui.js";
import { MAX_PLV, energyOf, hpOf, maxEnergy, plvOf, pxpNeeded, pxpOf, setPlv } from "./stats.js";

const everyone = () => world.getAllPlayers().sort((a, b) => a.name.localeCompare(b.name));
const usersOf = (fid) => everyone().filter((q) => fruitOf(q) === fid);

export function giveFruitItem(target, fid) {
  const f = FRUITS[fid];
  if (!f) return false;
  const left = target.getComponent("minecraft:inventory")?.container?.addItem(new ItemStack(f.item, 1));
  if (left) spawnDrop(target.dimension, target.location, f.item, 1);
  tell(target, `§bYou received the ${f.title}§b.`);
  return true;
}

export async function openAdmin(p) {
  if (isAdmin(p)) await nav(p, () => adminHub(p));
}

export function adminHub(p) {
  if (!isAdmin(p)) return undefined;
  const list = everyone();
  const users = list.filter((q) => fruitOf(q)).length;
  const page = new Page(
    "TruePiece · Admin",
    ["§7Tools for running Devil Fruits in your world.", "", `§7Players online: §b${list.length}`, `§7Devil Fruit users online: §b${users}`].join("\n"),
  );
  page.add(`Players\n§8${list.length} online`, ICON("players"), () => playerList(p));
  page.add(`Devil Fruits\n§8${Object.keys(FRUITS).length} in the game`, ICON("fruits"), () => fruitList(p));
  page.add(`Swords\n§8${Object.keys(SWORDS).length} in the game`, ICON("swords"), () => swordList(p));
  page.add(`Ships\n§8${afloat().length} on the water near players`, ICON("ships"), () => shipList(p));
  page.add("World settings\n§8Rules for everyone", ICON("settings"), async () => {
    await openSettings(p);
    return () => adminHub(p);
  });
  page.add("Back", ICON("back"), () => PAGES.hub?.(p));
  return page.open(p);
}

function playerList(p) {
  const page = new Page("Admin · Players", "§7Pick a player to manage.");
  for (const q of everyone()) {
    const f = FRUITS[fruitOf(q)];
    page.add(`${q.name}\n§8${f ? `${shortName(f)} · mastery ${levelOf(q)}` : "No Devil Fruit"}`, f ? fruitIcon(f.id) : ICON("profile"), () => playerPage(p, q));
  }
  page.add("Back", ICON("back"), () => adminHub(p));
  return page.open(p);
}

function gone(p, back) {
  tell(p, "§cThat player left the game.");
  return back();
}

export function playerPage(p, q) {
  if (!isAdmin(p)) return undefined;
  if (!valid(q)) return gone(p, () => playerList(p));
  const fid = fruitOf(q);
  const f = FRUITS[fid];
  const r = records(q);
  const hp = hpOf(q);
  const lines = [
    `§l§f${q.name}§r`,
    `§7Level §6${plvOf(q)}§7/${MAX_PLV} §8(${Math.floor(pxpOf(q))}/${pxpNeeded(plvOf(q))} XP)`,
    `§7HP §c${hp.now}§7/${hp.max} §7· Energy §b${Math.floor(energyOf(q))}§7/${maxEnergy(q)}`,
    f ? `§7Devil Fruit: ${f.title}` : "§7No Devil Fruit",
  ];
  if (f) {
    lines.push(`§7Mastery §b${levelOf(q)}§7/${MAX_LEVEL} §8(${Math.floor(xpOf(q))}/${xpNeeded(levelOf(q))} XP)`, `§7Form: §3${formLabel(fid, formOf(q))}`);
  }
  lines.push(
    "",
    `§7Foes defeated: §b${num(r.foes)} §7· Players defeated: §b${num(r.players)}`,
    `§7Skills used: §b${num(r.used)} §7· Deaths: §b${num(r.deaths)}`,
    `§7Time played: §b${clock(r.play)}`,
    `§7Encyclopedia: §b${Object.keys(dexOf(q)).filter((k) => FRUITS[k]).length}§7/${Object.keys(FRUITS).length}`,
  );
  const blades = carried(q);
  if (blades.length) lines.push(`§7Swords: ${blades.map((sid) => SWORDS[sid].title).join("§7, ")}`);
  const page = new Page(`Admin · ${q.name}`, lines.join("\n"));
  const here = () => playerPage(p, q);
  const live = (step) => () => (valid(q) ? step() : gone(p, () => playerList(p)));
  page.add("Give a Devil Fruit\n§8As an item to eat", ICON("give"), live(async () => {
    const pick = await pickFruit(p, `Give ${q.name} a Devil Fruit`);
    if (pick && valid(q) && giveFruitItem(q, pick)) tell(p, `§aGave the ${FRUITS[pick].title}§a to ${q.name}.`);
    return here;
  }));
  page.add(f ? "Swap their power\n§8Replace their fruit" : "Grant a power\n§8No eating needed", ICON("grant"), live(async () => {
    const pick = await pickFruit(p, `Grant ${q.name} a power`);
    return pick ? () => grantPage(p, q, pick, here) : here;
  }));
  page.add("Give a sword\n§8As an item", ICON("swords"), live(async () => {
    const pick = await pickSword(p, `Give ${q.name} a sword`);
    if (pick && valid(q) && handSword(q, pick)) tell(p, `§aGave the ${SWORDS[pick].title}§a to ${q.name}.`);
    return here;
  }));
  page.add("Give a ship\n§8As an item", ICON("ships"), live(async () => {
    const pick = await pickShip(p, `Give ${q.name} a ship`);
    if (pick && valid(q) && handShip(q, pick)) tell(p, `§aGave the ${SHIPS[pick].title}§a to ${q.name}.`);
    return here;
  }));
  page.add(`Set level\n§8Now ${plvOf(q)}`, ICON("stats"), live(async () => {
    const form = new ModalFormData()
      .title(`${q.name}'s level`)
      .slider("Level", 1, MAX_PLV, { defaultValue: plvOf(q), valueStep: 1 })
      .submitButton("Set");
    const res = await show(p, form);
    if (res.canceled || !res.formValues || !valid(q)) return here;
    const lv = setPlv(q, Number(res.formValues[0]));
    tell(p, `§a${q.name} is now level ${lv}.`);
    tell(q, `§6Your level is now ${lv}. §7Max HP and energy: §f${maxEnergy(q)}`);
    return here;
  }));
  if (f || blades.length) {
    page.add("Reset recharges\n§8Every skill ready", ICON("hourglass"), live(() => {
      const n = resetCooldowns(q);
      tell(p, n ? `§aEvery skill of ${q.name} is ready again.` : `§7${q.name} had nothing recharging.`);
      return here;
    }));
  }
  if (f) {
    page.add(`Set mastery\n§8Now ${levelOf(q)}`, ICON("mastery"), live(async () => {
      const form = new ModalFormData()
        .title(`${q.name}'s mastery`)
        .slider("Mastery", 1, MAX_LEVEL, { defaultValue: levelOf(q), valueStep: 1 })
        .submitButton("Set");
      const res = await show(p, form);
      if (res.canceled || !res.formValues || !valid(q)) return here;
      if (!fruitOf(q)) {
        tell(p, `§c${q.name} has no Devil Fruit.`);
        return here;
      }
      setLevel(q, Number(res.formValues[0]));
      tell(p, `§a${q.name}'s mastery is now ${levelOf(q)}.`);
      tell(q, `§bYour mastery is now ${levelOf(q)}.`);
      return here;
    }));
    page.add("Take their fruit\n§8Remove the power", ICON("take"), live(() => takePage(p, q)));
  }
  page.add("Back", ICON("back"), () => playerList(p));
  return page.open(p);
}

async function pickFruit(p, title) {
  const ids = Object.keys(FRUITS);
  const form = new ModalFormData()
    .title(title)
    .dropdown("Devil Fruit", ids.map((id) => plain(FRUITS[id].title)))
    .submitButton("Choose");
  const r = await show(p, form);
  if (r.canceled || !r.formValues) return undefined;
  return ids[r.formValues[0]];
}

async function pickSword(p, title) {
  const ids = Object.keys(SWORDS);
  const form = new ModalFormData()
    .title(title)
    .dropdown("Sword", ids.map((id) => `${plain(SWORDS[id].title)} (${GRADES[SWORDS[id].grade].name})`))
    .submitButton("Choose");
  const r = await show(p, form);
  if (r.canceled || !r.formValues) return undefined;
  return ids[r.formValues[0]];
}

export function handSword(target, sid) {
  if (!giveSword(target, sid)) return false;
  tell(target, `§bYou received the ${SWORDS[sid].title}§b.`);
  return true;
}

function swordList(p) {
  const page = new Page("Swords", "§7Every sword in the game. A sword is an item: anyone who carries one gets its three skills.");
  for (const [sid, sw] of Object.entries(SWORDS)) {
    const n = everyone().filter((q) => carried(q).includes(sid)).length;
    page.add(`${plain(sw.title)}\n§8${GRADES[sw.grade].name}${n ? ` · ${n} carried` : ""}`, itemIcon(sid), () => swordAdmin(p, sid));
  }
  page.add("Back", ICON("back"), () => adminHub(p));
  return page.open(p);
}

function swordAdmin(p, sid) {
  const sw = SWORDS[sid];
  const holders = everyone().filter((q) => carried(q).includes(sid));
  const lines = [`§l${sw.title}§r`, `§6${GRADES[sw.grade].name} §8· ${GRADES[sw.grade].label}`, "", holders.length ? `§7Carried by: §f${holders.map((q) => q.name).join(", ")}` : "§7Nobody online carries it."];
  const page = new Page(plain(sw.title), lines.join("\n"));
  const here = () => swordAdmin(p, sid);
  page.add("Give me this sword\n§8As an item", ICON("give"), () => {
    handSword(p, sid);
    return here;
  });
  page.add("Give it to a player\n§8As an item", ICON("players"), async () => {
    const q = await pickPlayer(p, `Give the ${plain(sw.title)}`);
    if (q && valid(q) && handSword(q, sid)) tell(p, `§aGave the ${sw.title}§a to ${q.name}.`);
    return here;
  });
  page.add("Back", ICON("back"), () => swordList(p));
  return page.open(p);
}

async function pickShip(p, title) {
  const ids = Object.keys(SHIPS);
  if (ids.length === 1) return ids[0];
  const form = new ModalFormData().title(title).dropdown("Ship", ids.map((id) => SHIPS[id].name)).submitButton("Choose");
  const r = await show(p, form);
  if (r.canceled || !r.formValues) return undefined;
  return ids[r.formValues[0]];
}

export function handShip(target, type) {
  if (!giveShip(target, type)) return false;
  tell(target, `§bYou received the ${SHIPS[type].title}§b. §7Use it on open water to launch it.`);
  return true;
}

function shipList(p) {
  const page = new Page("Ships", "§7Every ship in the game. A ship is an item that launches on open water.");
  for (const [type, k] of Object.entries(SHIPS)) {
    page.add(`Give me the ${k.name}\n§8As an item`, itemIcon(k.item), () => {
      handShip(p, type);
      return () => shipList(p);
    });
    page.add(`Give the ${k.name} to a player\n§8As an item`, ICON("players"), async () => {
      const q = await pickPlayer(p, `Give the ${k.name}`);
      if (q && valid(q) && handShip(q, type)) tell(p, `§aGave the ${k.title}§a to ${q.name}.`);
      return () => shipList(p);
    });
  }
  page.add("Back", ICON("back"), () => adminHub(p));
  return page.open(p);
}

async function pickPlayer(p, title) {
  const list = everyone();
  const form = new ModalFormData()
    .title(title)
    .dropdown("Player", list.map((q) => `${q.name} (${FRUITS[fruitOf(q)] ? shortName(FRUITS[fruitOf(q)]) : "no fruit"})`))
    .submitButton("Choose");
  const r = await show(p, form);
  if (r.canceled || !r.formValues) return undefined;
  return list[r.formValues[0]];
}

function grant(p, q, fid) {
  if (!valid(q)) return false;
  if (fruitOf(q)) clearFruit(q);
  grantFruit(q, fid);
  tell(p, `§a${q.name} now has the ${FRUITS[fid].title}§a.`);
  return true;
}

function grantPage(p, q, fid, back) {
  if (!valid(q)) return gone(p, back);
  const had = FRUITS[fruitOf(q)];
  if (!had) {
    grant(p, q, fid);
    return back();
  }
  const page = new Page(
    "Swap a power",
    `§f${q.name}§7 has the ${had.title}§7 at mastery §b${levelOf(q)}§7.\n\n§7Replace it with the ${FRUITS[fid].title}§7? Their mastery starts over at 1.`,
  );
  page.add(`Replace it\n§8With ${shortName(FRUITS[fid])}`, ICON("grant"), () => {
    grant(p, q, fid);
    return back;
  });
  page.add("Cancel", ICON("back"), back);
  return page.open(p);
}

function takePage(p, q) {
  if (!valid(q)) return gone(p, () => playerList(p));
  const fid = fruitOf(q);
  const f = FRUITS[fid];
  if (!f) return playerPage(p, q);
  const take = (drop) => () => {
    if (!valid(q) || fruitOf(q) !== fid) return () => playerPage(p, q);
    clearFruit(q);
    if (drop) spawnDrop(q.dimension, q.location, f.item, 1);
    tell(p, `§aTook the ${f.title}§a from ${q.name}.`);
    tell(q, `§cThe power of the ${f.title}§c left you.`);
    return () => playerPage(p, q);
  };
  const page = new Page("Take a fruit", `§7Take the ${f.title}§7 from §f${q.name}§7?\n\n§7Their mastery (§b${levelOf(q)}§7) is lost.`);
  page.add("Take it\n§8The fruit is gone", ICON("take"), take(false));
  page.add("Take it and drop it\n§8The fruit lands at their feet", ICON("give"), take(true));
  page.add("Cancel", ICON("back"), () => playerPage(p, q));
  return page.open(p);
}

function fruitList(p) {
  const page = new Page("Admin · Devil Fruits", "§7Every Devil Fruit and who holds it right now.");
  for (const [fid, f] of Object.entries(FRUITS)) {
    const n = usersOf(fid).length;
    page.add(`${shortName(f)}\n§8${n ? `${n} user${n > 1 ? "s" : ""} online` : "Nobody online has it"}`, fruitIcon(fid), () => fruitPage(p, fid));
  }
  page.add("Back", ICON("back"), () => adminHub(p));
  return page.open(p);
}

function fruitPage(p, fid) {
  const f = FRUITS[fid];
  const users = usersOf(fid);
  const page = new Page(
    `Admin · ${shortName(f)}`,
    [
      f.title,
      `§7${f.kind}`,
      "",
      `§7${f.lore}`,
      "",
      users.length ? `§7Users online: §f${users.map((q) => `${q.name} §8(${levelOf(q)})§f`).join(", ")}` : "§7Nobody online has it.",
    ].join("\n"),
  );
  const here = () => fruitPage(p, fid);
  page.add("Give me this fruit\n§8As an item", ICON("give"), () => {
    giveFruitItem(p, fid);
    return here;
  });
  page.add("Give it to a player\n§8As an item", ICON("players"), async () => {
    const q = await pickPlayer(p, `Give the ${plain(f.title)}`);
    if (q && valid(q) && giveFruitItem(q, fid)) tell(p, `§aGave the ${f.title}§a to ${q.name}.`);
    return here;
  });
  page.add("Grant its power\n§8To a player", ICON("grant"), async () => {
    const q = await pickPlayer(p, `Grant the ${plain(f.title)}`);
    return q ? () => grantPage(p, q, fid, here) : here;
  });
  page.add("Back", ICON("back"), () => fruitList(p));
  return page.open(p);
}

export async function openSettings(p) {
  const keys = Object.keys(SETTINGS);
  const form = new ModalFormData().title("TruePiece · World settings");
  for (const k of keys) {
    const s = SETTINGS[k];
    if (typeof s.def === "boolean") form.toggle(s.label, { defaultValue: setting(k) });
    else form.slider(s.label, s.min, s.max, { defaultValue: setting(k), valueStep: s.step });
  }
  form.submitButton("Save");
  const r = await show(p, form);
  if (r.canceled || !r.formValues) return;
  keys.forEach((k, i) => {
    const v = r.formValues[i];
    if (typeof SETTINGS[k].def === "boolean") setSetting(k, !!v);
    else if (typeof v === "number") setSetting(k, Math.round(v * 100) / 100);
  });
  tell(p, "§aTruePiece settings saved.");
}
