import { world, system, GameMode } from "@minecraft/server";
import { gameMode, pget, setting, valid } from "./core.js";
import { MOVES, drained, formOf, fruitOf } from "./fruits.js";
import { filmHooks, watching } from "./cinematic.js";
import { HUD } from "./hud_layout.js";
import { CLOSED, menuFields, pickOf } from "./skill_menu.js";
import { MAX_PLV, energyOf, hpOf, levelUpAt, maxEnergy, needOf, plvOf, pxpNeeded, pxpOf } from "./stats.js";

const STEPS = new Set(HUD.steps);
const TEXTS = new Set(HUD.texts);
const WIDE = Object.fromEntries(HUD.fields);
const URGENT = ["show", "hp", "hpt", "hpc", "low", "abs", "en", "enb", "ent", "enk", "enc", "lvf", "lv", "arm", "mn", "mh", "mg", "mt", "me", ...HUD.fields.map(([k]) => k).filter((k) => /^[st]\d$/.test(k))];
const HOLD = 10;
const DECAY = 4;
const GAP = 6;
const BEAT = 200;
const FLASH = 60;
const LOW = 0.25;
const huds = new Map();

export function step(n) {
  const k = Math.max(0, Math.min(99, Math.round(Number(n) || 0)));
  return String.fromCharCode(97 + Math.floor(k / 10), 97 + (k % 10));
}

export function encode(v) {
  let s = HUD.tag;
  for (const [k, w] of HUD.fields) {
    const x = STEPS.has(k) ? step(v[k]) : (TEXTS.has(k) ? HUD.pad : "") + String(v[k] ?? "");
    s += x.padEnd(w, HUD.pad).slice(0, w);
  }
  return s;
}

export function decode(s) {
  if (typeof s !== "string" || !s.startsWith(HUD.tag)) return undefined;
  const out = {};
  let at = HUD.tag.length;
  for (const [k, w] of HUD.fields) {
    const x = s.slice(at, at + w);
    out[k] = STEPS.has(k) ? (x.charCodeAt(0) - 97) * 10 + (x.charCodeAt(1) - 97) : x.split(HUD.pad).join("");
    at += w;
  }
  return out;
}

function steps(frac, n) {
  if (!(frac > 0)) return 0;
  if (frac >= 1) return n;
  return Math.max(1, Math.min(n - 1, Math.round(frac * n)));
}

function trail(s, k, cur, now) {
  const t = s.trail[k];
  if (t === undefined || cur >= t) {
    s.trail[k] = cur;
    s.trail[`${k}p`] = cur;
    return cur;
  }
  if (cur < s.trail[`${k}p`]) s.trail[`${k}h`] = now;
  s.trail[`${k}p`] = cur;
  if (now - (s.trail[`${k}h`] ?? now) >= HOLD) s.trail[k] = Math.max(cur, t - DECAY);
  return s.trail[k];
}

function has(p, id) {
  try {
    return !!p.getEffect(id);
  } catch {
    return false;
  }
}

function attr(p, id) {
  try {
    return p.getComponent(id);
  } catch {
    return undefined;
  }
}

function heldNeed(p) {
  const m = MOVES[pickOf(p)];
  if (!m || (m.toggle && formOf(p) === m.toggle)) return 0;
  return needOf(p, m);
}

function state(p) {
  let s = huds.get(p.id);
  if (!s) {
    s = { last: null, at: -1e9, shown: undefined, hold: system.currentTick + 20, v: {}, trail: {} };
    huds.set(p.id, s);
  }
  return s;
}

export function hudOn(p) {
  if (!setting("hud") || pget(p, "hud", true) === false) return false;
  return gameMode(p) !== GameMode.Spectator;
}

function values(p, s, now) {
  const hp = hpOf(p);
  const hpS = steps(hp.frac, HUD.fill);
  const max = maxEnergy(p);
  const en = energyOf(p);
  const enS = steps(en / max, HUD.fill);
  const need = heldNeed(p);
  let enk = "n";
  let enb = enS;
  if (need > 0) {
    if (en + 1e-6 >= need) {
      enk = "y";
      enb = steps((en - need) / max, HUD.fill);
    } else {
      enk = "x";
      enb = 0;
    }
  }
  const food = attr(p, "minecraft:player.hunger");
  const sat = attr(p, "minecraft:player.saturation");
  const fd = Math.max(0, Math.min(HUD.food, Math.round(food?.currentValue ?? HUD.food)));
  const sa = Math.max(0, Math.min(HUD.food, Math.round(sat?.currentValue ?? 0)));
  const lv = plvOf(p);
  const ring = lv >= MAX_PLV ? HUD.ring : Math.max(0, Math.min(HUD.ring - 1, Math.floor((pxpOf(p) / pxpNeeded(lv)) * HUD.ring)));
  let ar = 0;
  try {
    ar = Math.round(p.getComponent("minecraft:equippable")?.totalArmor ?? 0);
  } catch {}
  const hpx = `HP ${hp.now}/${hp.max}`;
  return {
    show: "y",
    hp: hpS,
    hpt: trail(s, "h", hpS, now),
    hpc: has(p, "wither") ? "w" : has(p, "poison") || has(p, "fatal_poison") ? "p" : "n",
    low: hp.frac <= LOW ? "y" : "n",
    abs: has(p, "absorption") ? "y" : "n",
    hpx: hpx.length >= WIDE.hpx ? `HP ${hp.now}` : hpx,
    en: enS,
    enb,
    ent: trail(s, "e", enS, now),
    enc: fruitOf(p) && drained(p) ? "d" : "n",
    enk,
    enx: `EN ${Math.floor(en)}/${max}`,
    fd,
    sat: Math.min(sa, fd),
    fdc: has(p, "hunger") ? "h" : "n",
    fdx: `${fd}/${HUD.food}`,
    lv: `Lv.${lv}`,
    xp: ring,
    lvf: now - levelUpAt(p) < FLASH ? "y" : "n",
    arm: ar > 0 ? "y" : "n",
    ar: ar > 0 ? String(Math.min(99, ar)) : "",
  };
}

function send(p, s, str, now) {
  try {
    p.onScreenDisplay.setTitle(str);
  } catch {
    return false;
  }
  s.last = str;
  s.at = now;
  return true;
}

function hide(p, s, now) {
  if (send(p, s, encode({ ...CLOSED, show: "n" }), now)) {
    s.shown = false;
    s.v = {};
  }
}

function pass(p, now) {
  if (!valid(p) || watching(p)) return;
  const s = state(p);
  if (now < s.hold) return;
  const bars = hudOn(p);
  const menu = menuFields(p, now);
  if (!bars && !menu) {
    if (s.shown !== false) hide(p, s, now);
    return;
  }
  const v = { ...(bars ? values(p, s, now) : { show: "n" }), ...(menu ?? CLOSED) };
  const str = encode(v);
  if (str === s.last) {
    if (now - s.at >= BEAT) send(p, s, str, now);
    return;
  }
  const urgent = s.shown !== true || URGENT.some((k) => v[k] !== s.v[k]);
  if (!urgent && now - s.at < GAP) return;
  if (!send(p, s, str, now)) return;
  s.shown = true;
  s.v = v;
}

export function refreshHud(p) {
  const s = state(p);
  s.last = null;
  s.shown = undefined;
  s.hold = 0;
  pass(p, system.currentTick);
}

filmHooks.start.push((p) => hide(p, state(p), system.currentTick));

filmHooks.end.push((p) => {
  const s = state(p);
  s.hold = system.currentTick + 6;
  s.last = null;
  s.shown = undefined;
});

system.runInterval(() => {
  const now = system.currentTick;
  for (const p of world.getAllPlayers()) pass(p, now);
}, 2);

world.afterEvents.playerSpawn.subscribe(({ player: p }) => {
  const s = state(p);
  s.hold = system.currentTick + 20;
  s.last = null;
  s.shown = undefined;
});

world.afterEvents.playerLeave.subscribe(({ playerId }) => huds.delete(playerId));
