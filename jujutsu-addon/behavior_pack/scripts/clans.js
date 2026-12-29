import { system, world } from "@minecraft/server";
import { EYES } from "./limitless_data.js";
import { alive } from "./core.js";
import { awaken, colour } from "./awaken.js";
import { watching } from "./film.js";
import { pathOf, sheltered } from "./traits.js";
import { pace } from "./energy.js";
import { wins } from "./deeds.js";

export const CLANS = {
  gojo: { name: "Gojo Clan", technique: "limitless", craft: "Limitless", weight: 1, eyes: true },
};
const NONE = "none";
const CLAN = "clan";
const SIX = "eyes";
const DAY = "clan_day";
const SOON = 60;
const due = new Map();

const read = (p, key) => {
  try {
    return p.getDynamicProperty(key);
  } catch {
    return undefined;
  }
};

export function clanOf(p) {
  if (pathOf(p) !== "sorcerer") return undefined;
  const v = read(p, CLAN);
  return CLANS[v] ? v : undefined;
}

export const eyesOf = (p) => !!CLANS[clanOf(p)]?.eyes && read(p, SIX) === true;
export const craftOf = (p) => CLANS[clanOf(p)]?.technique;
export const bornOn = (p) => read(p, DAY);
export const thrift = (p) => (eyesOf(p) ? EYES.cost : 1);

function roll() {
  const all = Object.entries(CLANS);
  let r = Math.random() * all.reduce((n, [, c]) => n + c.weight, 0);
  return all.find(([, c]) => (r -= c.weight) <= 0)?.[0] ?? all[0][0];
}

const EYED = `\u00a7b\u2756 \u00a7lThe Six Eyes are open.\u00a7r \u00a77Your technique costs you half the cursed energy, and it comes back ${Math.round((EYES.pace - 1) * 100)}% faster.`;

export function birth(p, clan = roll()) {
  p.setDynamicProperty(CLAN, clan);
  p.setDynamicProperty(DAY, world.getDay() + 1);
  if (CLANS[clan].eyes && Math.random() * EYES.odds < 1) p.setDynamicProperty(SIX, true);
  awaken(p, clan, () => {
    p.sendMessage(`${colour(clan)}\u2756 You were born into the \u00a7l${CLANS[clan].name}\u00a7r${colour(clan)}. \u00a77Your technique is ${CLANS[clan].craft}. Its skills are in your inventory: hold one and use it. The Jujutsu Record explains each of them.`);
    if (eyesOf(p)) p.sendMessage(EYED);
  });
}

export function disown(p, forGood = false) {
  due.delete(p.id);
  p.setDynamicProperty(CLAN, forGood ? NONE : undefined);
  p.setDynamicProperty(SIX, undefined);
  p.setDynamicProperty(DAY, undefined);
}

export function seeWith(p, on) {
  p.setDynamicProperty(SIX, on ? true : undefined);
  if (on) p.sendMessage(EYED);
}

pace.push((p) => (eyesOf(p) ? EYES.pace : 1));
wins.push((p) => {
  if (CLANS[clanOf(p)]?.eyes && !eyesOf(p)) seeWith(p, true);
});

system.runInterval(() => {
  const now = system.currentTick;
  for (const p of world.getAllPlayers()) {
    if (pathOf(p) !== "sorcerer" || read(p, CLAN) !== undefined || watching(p) || sheltered(p) || !alive(p)) {
      due.delete(p.id);
      continue;
    }
    if (!due.has(p.id)) due.set(p.id, now + SOON);
    if (now < due.get(p.id)) continue;
    due.delete(p.id);
    birth(p);
  }
}, 10);

world.afterEvents.playerLeave.subscribe(({ playerId }) => due.delete(playerId));
