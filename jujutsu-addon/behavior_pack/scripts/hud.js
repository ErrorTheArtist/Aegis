import { system, world } from "@minecraft/server";
import { HUD } from "./hud_data.js";
import { energyOf, mostOf, sparked, weary } from "./energy.js";
import { clamp, fighting } from "./core.js";
import { pathOf } from "./traits.js";
import { screen, watching } from "./film.js";

const WIDE = Object.fromEntries(HUD.fields);
const URGENT = ["show", "path", "hp", "hpt", "hpc", "low", "abs", "cet", "ces", "lv"];
const HOLD = 10;
const DECAY = 4;
const GAP = 6;
const BEAT = 200;
const WAIT = 10;
const LOW = 0.25;
const huds = new Map();

export function encode(v) {
  let out = HUD.marker;
  for (const [k, w] of HUD.fields) {
    const x = String(v[k] ?? "");
    out += HUD.nums.includes(k) ? x.padStart(w, "0").slice(-w) : x.padEnd(w, HUD.pad).slice(0, w);
  }
  return out;
}

export function decode(line) {
  if (typeof line !== "string" || !line.startsWith(HUD.marker)) return undefined;
  const out = {};
  let at = HUD.marker.length;
  for (const [k, w] of HUD.fields) {
    const x = line.slice(at, at + w);
    out[k] = HUD.nums.includes(k) ? Number(x) : x.split(HUD.pad).join("");
    at += w;
  }
  return out;
}

const steps = (k, n = HUD.steps) => (!(k > 0) ? 0 : k >= 1 ? n : clamp(Math.round(k * n), 1, n - 1));

function trail(s, k, cur, now) {
  const t = (s.trails[k] ??= { at: cur, last: cur, since: now });
  if (cur < t.last) t.since = now;
  t.last = cur;
  if (cur >= t.at) t.at = cur;
  else if (now - t.since >= HOLD) t.at = Math.max(cur, t.at - DECAY);
  return t.at;
}

const part = (p, id) => {
  try {
    return p.getComponent(id);
  } catch {
    return undefined;
  }
};

const has = (p, ...ids) => {
  try {
    return ids.some((id) => p.getEffect(id));
  } catch {
    return false;
  }
};

const fit = (k, now, max) => {
  const both = `${now}/${max}`;
  return both.length > WIDE[k] ? String(now).slice(0, WIDE[k]) : both;
};

function look(p, s, now) {
  const h = part(p, "minecraft:health");
  const max = h?.effectiveMax || 20;
  const hp = clamp(h?.currentValue ?? max, 0, max);
  const side = pathOf(p);
  const top = mostOf(p);
  const ce = side ? energyOf(p) : 0;
  const food = part(p, "minecraft:player.hunger");
  const full = food?.effectiveMax || 20;
  const fd = clamp(food?.currentValue ?? full, 0, full);
  const armor = Math.round(part(p, "minecraft:equippable")?.totalArmor ?? 0);
  const need = p.totalXpNeededForNextLevel || 1;
  const a = steps(hp / max);
  const b = steps(ce / top);
  return {
    v: HUD.version,
    show: "1",
    path: side ? side[0] : "n",
    hp: a,
    hpt: trail(s, "hp", a, now),
    hpc: has(p, "wither") ? "w" : has(p, "poison", "fatal_poison") ? "p" : "n",
    low: hp / max <= LOW ? "1" : "0",
    abs: has(p, "absorption") ? "1" : "0",
    hpx: fit("hpx", Math.ceil(hp), Math.round(max)),
    ce: b,
    cet: trail(s, "ce", b, now),
    ces: !side ? "s" : sparked(p) ? "f" : weary(p) ? "l" : ce >= top ? "b" : "o",
    cex: side ? fit("cex", Math.floor(ce), top) : "",
    fd: steps(fd / full),
    fdx: fit("fdx", Math.ceil(fd), full),
    fdc: has(p, "hunger") ? "h" : "n",
    fed: (part(p, "minecraft:player.saturation")?.currentValue ?? 0) > 0 ? "1" : "0",
    ar: armor > 0 ? Math.min(99, armor) : "",
    lv: Math.min(9999, p.level),
    film: "n",
    xp: clamp(Math.floor((p.xpEarnedAtCurrentLevel / need) * HUD.rings), 0, HUD.rings),
  };
}

const state = (p) => {
  if (!huds.has(p.id)) huds.set(p.id, { line: "", at: -BEAT, shown: undefined, hold: system.currentTick + WAIT, seen: {}, trails: {} });
  return huds.get(p.id);
};

function send(p, s, line, now) {
  try {
    p.onScreenDisplay.setTitle(line);
  } catch {
    return false;
  }
  s.line = line;
  s.at = now;
  return true;
}

function pass(p, now) {
  const s = state(p);
  if (now < s.hold) return;
  if (!fighting(p) || watching(p)) {
    const still = encode({ v: HUD.version, show: "0", film: screen(p) });
    if ((s.shown !== false || still !== s.line) && send(p, s, still, now)) s.shown = false;
    return;
  }
  const v = look(p, s, now);
  const line = encode(v);
  if (line === s.line) {
    if (now - s.at >= BEAT) send(p, s, line, now);
    return;
  }
  if (s.shown && now - s.at < GAP && URGENT.every((k) => v[k] === s.seen[k])) return;
  if (!send(p, s, line, now)) return;
  s.shown = true;
  s.seen = v;
}

system.runInterval(() => {
  for (const p of world.getAllPlayers()) if (p.isValid) pass(p, system.currentTick);
}, 2);

world.afterEvents.playerSpawn.subscribe(({ player }) => Object.assign(state(player), { line: "", shown: undefined, hold: system.currentTick + WAIT }));
world.afterEvents.playerLeave.subscribe(({ playerId }) => huds.delete(playerId));
