import { world, system, ItemStack, ItemLockMode } from "@minecraft/server";
import { FRUIT_TAG, hitHooks, isPlayer, pget, pjson, pjsonSet, pset, setting, tell, valid } from "./core.js";
import { FRUITS, castHooks, eatHooks, formHooks, formOf, fruitByItem, fruitOf, killHooks, levelOf } from "./fruits.js";

export const LOGBOOK = "truepiece:logbook";
const BLANK = { used: 0, foes: 0, players: 0, admirals: 0, emperors: 0, dmg: 0, deaths: 0, forms: 0, ftime: 0, play: 0, best: 0, eaten: 0 };
const BEAT = 100;
const cache = new Map();
const dirty = new Set();

export function records(p) {
  let r = cache.get(p.id);
  if (!r) {
    r = { ...BLANK, ...pjson(p, "rec", {}) };
    cache.set(p.id, r);
  }
  return r;
}

export function bump(p, key, n = 1) {
  const r = records(p);
  r[key] = (r[key] ?? 0) + n;
  dirty.add(p.id);
}

export function saveRecords(p) {
  if (!dirty.delete(p.id)) return;
  const r = records(p);
  r.dmg = Math.round(r.dmg);
  pjsonSet(p, "rec", r);
}

export const dexOf = (p) => pjson(p, "dex", {});

export function see(p, fid, level = 1) {
  const f = FRUITS[fid];
  if (!f) return false;
  const dex = dexOf(p);
  if ((dex[fid] ?? 0) >= level) return false;
  const fresh = !dex[fid];
  dex[fid] = level;
  pjsonSet(p, "dex", dex);
  if (fresh && level === 1) tell(p, `§6✦ New Logbook page: ${f.title}§6. §7Open your Logbook to read it.`);
  return true;
}

function container(p) {
  try {
    return p.getComponent("minecraft:inventory")?.container;
  } catch {
    return undefined;
  }
}

export function logbookSlots(p) {
  const inv = container(p);
  const out = [];
  if (!inv) return out;
  for (let i = 0; i < inv.size; i++) if (inv.getItem(i)?.typeId === LOGBOOK) out.push(i);
  return out;
}

export const wantsLogbook = (p) => !!setting("logbook") && pget(p, "logbook", true) !== false;

export function giveLogbook(p) {
  const inv = container(p);
  if (!inv || logbookSlots(p).length) return false;
  const s = new ItemStack(LOGBOOK, 1);
  try {
    s.lockMode = ItemLockMode.inventory;
    s.keepOnDeath = true;
  } catch {}
  const free = [8, ...Array.from({ length: inv.size - 9 }, (_, i) => i + 9)].find((i) => !inv.getItem(i));
  if (free !== undefined) inv.setItem(free, s);
  else if (inv.addItem(s)) return false;
  if (pget(p, "logbook_seen", false) !== true) {
    pset(p, "logbook_seen", true);
    tell(p, "§6✦ You got a Logbook! §7Use it to open your TruePiece menu, or aim it at a player to see their card.");
  }
  return true;
}

export function takeLogbook(p, keep = 0) {
  const inv = container(p);
  if (!inv) return;
  for (const i of logbookSlots(p).slice(keep)) inv.setItem(i, undefined);
}

export function tidyLogbook(p) {
  if (wantsLogbook(p)) {
    takeLogbook(p, 1);
    giveLogbook(p);
  } else takeLogbook(p);
}

function alive(p) {
  try {
    return p.getComponent("minecraft:health")?.currentValue > 0;
  } catch {
    return false;
  }
}

function scan(p) {
  const inv = container(p);
  if (!inv) return;
  for (let i = 0; i < inv.size; i++) {
    const it = inv.getItem(i);
    if (!it?.hasTag(FRUIT_TAG)) continue;
    const fid = fruitByItem(it.typeId);
    if (fid) see(p, fid, 1);
  }
}

castHooks.push((p, m) => {
  if (!m.toggle) bump(p, "used");
});
formHooks.push((p) => bump(p, "forms"));
eatHooks.push((p, fid) => {
  bump(p, "eaten");
  see(p, fid, 2);
});
killHooks.push((killer, dead) => bump(killer, isPlayer(dead) ? "players" : "foes"));
hitHooks.push((src, e, dmg, dealt) => {
  if (isPlayer(src) && dealt > 0) bump(src, "dmg", dealt);
});

world.afterEvents.entityDie.subscribe(({ deadEntity: e }) => {
  if (isPlayer(e)) bump(e, "deaths");
});

world.afterEvents.playerSpawn.subscribe(({ player: p, initialSpawn }) => {
  if (initialSpawn) {
    cache.delete(p.id);
    dirty.delete(p.id);
  }
  system.runTimeout(() => {
    if (valid(p) && alive(p)) tidyLogbook(p);
  }, 20);
});

system.runInterval(() => {
  const sec = BEAT / 20;
  for (const p of world.getAllPlayers()) {
    bump(p, "play", sec);
    if (formOf(p)) bump(p, "ftime", sec);
    const fid = fruitOf(p);
    if (fid) {
      see(p, fid, 2);
      const r = records(p);
      if (levelOf(p) > r.best) r.best = levelOf(p);
    }
    if (alive(p)) {
      scan(p);
      tidyLogbook(p);
    }
    saveRecords(p);
  }
}, BEAT);
