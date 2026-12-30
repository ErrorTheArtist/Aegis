import { world, ItemStack } from "@minecraft/server";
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
import { ICON, PAGES, Page, board, clock, fruitIcon, isAdmin, itemIcon, nav, num, plain, shortName, show } from "./ui.js";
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
  const here = () => adminHub(p);
  const page = new Page("admin", ["Tools for running TruePiece in your world."])
    .fact("online", `${list.length}`)
    .fact("users", `${list.filter((q) => fruitOf(q)).length}`)
    .back(() => PAGES.hub?.(p));
  page.add("Players", "§7Powers, levels and gifts", ICON("players"), () => playerList(p), "ahead");
  page.add("Devil Fruits", "§7Who holds which", ICON("fruits"), () => fruitList(p), "ahead");
  page.add("Swords", "§7Give a sword", ICON("swords"), () => swordList(p), "ahead");
  page.add("Ships", `§7${afloat().length} near players now`, ICON("ships"), () => shipList(p), "ahead");
  page.add("World settings", "§7Rules for everyone", ICON("settings"), async () => {
    await openSettings(p);
    return here;
  });
  return page.open(p);
}

function gone(p, back) {
  tell(p, "§cThat player left the game.");
  return back();
}

function people(p, title, text, then, back) {
  const page = new Page("panel", [text], title).back(back);
  for (const q of everyone()) {
    const f = FRUITS[fruitOf(q)];
    page.add(q.name, `§7${f ? `${shortName(f)} · mastery ${levelOf(q)}` : "No Devil Fruit"}`, f ? fruitIcon(f.id) : ICON("profile"), () => (valid(q) ? then(q) : gone(p, back)), "ahead");
  }
  return page.open(p);
}

function fruits(p, title, text, then, back) {
  const page = new Page("panel", [text], title).back(back);
  for (const [fid, f] of Object.entries(FRUITS)) {
    const n = usersOf(fid).length;
    page.row(`fruit_${fid}`, `§7${/Model/.test(f.title) ? plain(f.title).replace(/^.*, /, "") : f.kind}${n ? ` · ${n} online` : ""}`, () => then(fid));
  }
  return page.open(p);
}

function swords(p, title, text, then, back) {
  const page = new Page("panel", [text], title).back(back);
  for (const [sid, sw] of Object.entries(SWORDS)) {
    const n = everyone().filter((q) => carried(q).includes(sid)).length;
    page.row(`sword_${sid}`, `§7${GRADES[sw.grade].name}${n ? ` · ${n} carried` : ""}`, () => then(sid));
  }
  return page.open(p);
}

const playerList = (p) => people(p, "Players", "Pick a player to manage.", (q) => playerPage(p, q), () => adminHub(p));

export function playerPage(p, q) {
  if (!isAdmin(p)) return undefined;
  const list = () => playerList(p);
  if (!valid(q)) return gone(p, list);
  const fid = fruitOf(q);
  const f = FRUITS[fid];
  const r = records(q);
  const hp = hpOf(q);
  const blades = carried(q);
  const mark = (t) => `§t${t}§r`;
  const lines = [
    f ? `${mark(plain(f.title))}\nForm: ${plain(formLabel(fid, formOf(q)))}\nMastery XP: ${Math.floor(xpOf(q))} of ${xpNeeded(levelOf(q))}` : "No Devil Fruit",
    `Level XP: ${Math.floor(pxpOf(q))} of ${pxpNeeded(plvOf(q))}`,
    `Energy: ${Math.floor(energyOf(q))} of ${maxEnergy(q)}`,
    "",
    `Foes defeated: ${mark(num(r.foes))}`,
    `Players defeated: ${mark(num(r.players))}`,
    `Deaths: ${mark(num(r.deaths))}`,
    `Skills used: ${mark(num(r.used))}`,
    `Fruits found: ${mark(Object.keys(dexOf(q)).filter((k) => FRUITS[k]).length)} of ${Object.keys(FRUITS).length}`,
    `Time played: ${mark(clock(r.play))}`,
  ];
  if (blades.length) lines.push(`Swords: ${blades.map((sid) => mark(SWORDS[sid].name)).join(", ")}`);
  const here = () => playerPage(p, q);
  const live = (step) => () => (valid(q) ? step() : gone(p, list));
  const page = new Page("card", lines, q.name)
    .fact("level", `${plvOf(q)} of ${MAX_PLV}`)
    .fact("health", `${num(hp.now)} of ${num(hp.max)}`)
    .fact("fruit", f ? plain(f.title).replace(/^.*Model: | no Mi$/g, "") : "None")
    .fact("mastery", f ? `${levelOf(q)} of ${MAX_LEVEL}` : "None")
    .back(list);
  const add = (name, note, icon, step, turn) => page.add(name, `§7${note}`, ICON(icon), live(step), turn);
  add("Give a Devil Fruit", "As an item to eat", "give", () => fruits(p, "Give a fruit", `Which Devil Fruit should ${q.name} get?`, (id) => {
    if (!valid(q)) return gone(p, list);
    if (giveFruitItem(q, id)) tell(p, `§aGave the ${FRUITS[id].title}§a to ${q.name}.`);
    return here;
  }, here), "ahead");
  add(f ? "Swap their power" : "Grant a power", f ? "Replace their fruit" : "No eating needed", "grant", () => fruits(p, "Grant a power", `Which power should ${q.name} get?`, (id) => grantPage(p, q, id, here), here), "ahead");
  add("Give a sword", "As an item", "swords", () => swords(p, "Give a sword", `Which sword should ${q.name} get?`, (sid) => {
    if (!valid(q)) return gone(p, list);
    if (handSword(q, sid)) tell(p, `§aGave the ${SWORDS[sid].title}§a to ${q.name}.`);
    return here;
  }, here), "ahead");
  add("Give a ship", "As an item", "ships", async () => {
    const pick = await pickShip(p, `Give ${q.name} a ship`);
    if (pick && valid(q) && handShip(q, pick)) tell(p, `§aGave the ${SHIPS[pick].title}§a to ${q.name}.`);
    return here;
  });
  add("Set level", `Now ${plvOf(q)}`, "stats", async () => {
    const lv = await number(p, `${q.name}'s level`, "Level", MAX_PLV, plvOf(q));
    if (!lv || !valid(q)) return here;
    const now = setPlv(q, lv);
    tell(p, `§a${q.name} is now level ${now}.`);
    tell(q, `§6Your level is now ${now}. §7Max HP and energy: §f${maxEnergy(q)}`);
    return here;
  });
  if (f || blades.length) {
    add("Reset recharges", "Every skill ready", "hourglass", () => {
      const n = resetCooldowns(q);
      tell(p, n ? `§aEvery skill of ${q.name} is ready again.` : `§7${q.name} had nothing recharging.`);
      return here;
    });
  }
  if (f) {
    add("Set mastery", `Now ${levelOf(q)}`, "mastery", async () => {
      const lv = await number(p, `${q.name}'s mastery`, "Mastery", MAX_LEVEL, levelOf(q));
      if (!lv || !valid(q)) return here;
      if (!fruitOf(q)) {
        tell(p, `§c${q.name} has no Devil Fruit.`);
        return here;
      }
      setLevel(q, lv);
      tell(p, `§a${q.name}'s mastery is now ${levelOf(q)}.`);
      tell(q, `§bYour mastery is now ${levelOf(q)}.`);
      return here;
    });
    add("Take their fruit", "Remove the power", "take", () => takePage(p, q), "ahead");
  }
  return page.open(p);
}

async function number(p, title, label, max, now) {
  const r = await show(p, board(title).slider(label, 1, max, { defaultValue: now, valueStep: 1 }).submitButton("Set"));
  return r.canceled || !r.formValues ? 0 : Number(r.formValues[0]) || 0;
}

export function handSword(target, sid) {
  if (!giveSword(target, sid)) return false;
  tell(target, `§bYou received the ${SWORDS[sid].title}§b.`);
  return true;
}

const swordList = (p) => swords(p, "Swords", "Every sword in the game. Anyone who carries one gets its three skills.", (sid) => swordAdmin(p, sid), () => adminHub(p));

function swordAdmin(p, sid) {
  const sw = SWORDS[sid];
  const holders = everyone().filter((q) => carried(q).includes(sid));
  const here = () => swordAdmin(p, sid);
  const page = new Page(`sword_${sid}`, [`§l§4${GRADES[sw.grade].name}§r`, GRADES[sw.grade].label, "", holders.length ? `Carried by: §t${holders.map((q) => q.name).join(", ")}` : "Nobody online carries it."])
    .fact("carried", `${holders.length}`)
    .fact("damage", `${GRADES[sw.grade].damage} a hit`)
    .act("take", () => {
      handSword(p, sid);
      return here;
    })
    .back(() => swordList(p));
  page.add("Give it to a player", "§7As an item", ICON("players"), () => people(p, "Give a sword", `Who gets the ${plain(sw.title)}?`, (q) => {
    if (handSword(q, sid)) tell(p, `§aGave the ${sw.title}§a to ${q.name}.`);
    return here;
  }, here), "ahead");
  return page.open(p);
}

async function pickShip(p, title) {
  const ids = Object.keys(SHIPS);
  if (ids.length === 1) return ids[0];
  const r = await show(p, board(title).dropdown("Ship", ids.map((id) => SHIPS[id].name)).submitButton("Choose"));
  return r.canceled || !r.formValues ? undefined : ids[r.formValues[0]];
}

export function handShip(target, type) {
  if (!giveShip(target, type)) return false;
  tell(target, `§bYou received the ${SHIPS[type].title}§b. §7Use it on open water to launch it.`);
  return true;
}

function shipList(p) {
  const here = () => shipList(p);
  const page = new Page("ships", ["Every ship in the game. A ship is an item that launches on open water."]).fact("sea", `${afloat().length} near players`).back(() => adminHub(p));
  for (const [type, k] of Object.entries(SHIPS)) {
    page.add(`Take the ${k.name}`, "§7For yourself", itemIcon(k.item), () => {
      handShip(p, type);
      return here;
    });
    page.add(`Give the ${k.name}`, "§7To a player", ICON("players"), () => people(p, "Give a ship", `Who gets the ${k.name}?`, (q) => {
      if (handShip(q, type)) tell(p, `§aGave the ${k.title}§a to ${q.name}.`);
      return here;
    }, here), "ahead");
  }
  return page.open(p);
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
    return back;
  }
  const page = new Page(
    `fruit_${fid}`,
    [`§t${q.name}§r has the §t${plain(had.title)}§r at mastery ${levelOf(q)}.`, "", `Replace it with the §t${plain(FRUITS[fid].title)}§r? Their mastery starts over at 1.`],
    "Swap a power",
  ).back(back);
  page.add("Replace it", `§7With the ${shortName(FRUITS[fid])}`, ICON("grant"), () => {
    grant(p, q, fid);
    return back;
  });
  page.add("Cancel", "§7Keep their power", ICON("back"), back, "behind");
  return page.open(p);
}

function takePage(p, q) {
  if (!valid(q)) return gone(p, () => playerList(p));
  const fid = fruitOf(q);
  const f = FRUITS[fid];
  const back = () => playerPage(p, q);
  if (!f) return back();
  const take = (drop) => () => {
    if (!valid(q) || fruitOf(q) !== fid) return back;
    clearFruit(q);
    if (drop) spawnDrop(q.dimension, q.location, f.item, 1);
    tell(p, `§aTook the ${f.title}§a from ${q.name}.`);
    tell(q, `§cThe power of the ${f.title}§c left you.`);
    return back;
  };
  const page = new Page(`fruit_${fid}`, [`Take the §t${plain(f.title)}§r from §t${q.name}§r?`, "", `Their mastery (${levelOf(q)}) is lost.`], "Take a fruit").back(back);
  page.add("Take it", "§7The fruit is gone", ICON("take"), take(false));
  page.add("Take it and drop it", "§7It lands at their feet", ICON("give"), take(true));
  page.add("Cancel", "§7Keep their power", ICON("back"), back, "behind");
  return page.open(p);
}

const fruitList = (p) => fruits(p, "Devil Fruits", "Every Devil Fruit and who holds it right now.", (fid) => fruitPage(p, fid), () => adminHub(p));

function fruitPage(p, fid) {
  const f = FRUITS[fid];
  const users = usersOf(fid);
  const here = () => fruitPage(p, fid);
  const page = new Page(
    `fruit_${fid}`,
    [`§l§4${f.kind}§r`, f.lore, "", users.length ? `Users online: §t${users.map((q) => `${q.name} (${levelOf(q)})`).join(", ")}` : "Nobody online has it."],
    plain(f.title),
  )
    .fact("users", `${users.length}`)
    .fact("skills", `${Object.keys(f.moves).length}`)
    .act("take", () => {
      giveFruitItem(p, fid);
      return here;
    })
    .back(() => fruitList(p));
  page.add("Give it to a player", "§7As an item to eat", ICON("give"), () => people(p, "Give a fruit", `Who gets the ${plain(f.title)}?`, (q) => {
    if (giveFruitItem(q, fid)) tell(p, `§aGave the ${f.title}§a to ${q.name}.`);
    return here;
  }, here), "ahead");
  page.add("Grant its power", "§7No eating needed", ICON("grant"), () => people(p, "Grant a power", `Who gets the power of the ${plain(f.title)}?`, (q) => grantPage(p, q, fid, here), here), "ahead");
  return page.open(p);
}

export async function openSettings(p) {
  const keys = Object.keys(SETTINGS);
  const form = board("World settings");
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
