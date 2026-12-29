import { world, system, GameMode, HudElement, HudVisibility } from "@minecraft/server";
import { gameMode, pget, setting, valid } from "./core.js";
import { MOVES, drained, formOf, fruitOf } from "./fruits.js";
import { filmHooks, watching } from "./cinematic.js";
import { HUD, bar, encode, pixels, steps } from "./hud_line.js";
import { CLOSED, menuFields, pickOf } from "./skill_menu.js";
import { MAX_PLV, energyOf, hpOf, levelUpAt, maxEnergy, needOf, plvOf, pxpNeeded, pxpOf } from "./stats.js";

const WIDE = Object.fromEntries(HUD.fields);
const LAZY = new Set(["hpx", "enx", "fdx", "fd", "sat", "xp", "ar", "mb", "mm", "mq", "mw", "mc", ...HUD.fields.map(([k]) => k).filter((k) => /^c\d$/.test(k))]);
const URGENT = HUD.fields.map(([k]) => k).filter((k) => !LAZY.has(k));
const HEARTS = [HudElement.Health, HudElement.Hunger, HudElement.Armor];
const FOOD = 20;
const HOLD = 10;
const DECAY = 4;
const GAP = 6;
const BEAT = 200;
const FLASH = 60;
const LOW = 0.25;
const huds = new Map();

const OUT = {
  show: "n",
  low: "n",
  abs: "n",
  lvf: HUD.off,
  arm: "n",
  xp: 0,
  ...Object.fromEntries(Object.keys(HUD.bars).map((k) => [k, pixels(k, 0, HUD.off)])),
};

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
  const hpN = steps("hp", hp.frac);
  const max = maxEnergy(p);
  const en = energyOf(p);
  const enN = steps("en", en / max);
  const need = heldNeed(p);
  const enough = en + 1e-6 >= need;
  const left = need > 0 ? (enough ? steps("en", (en - need) / max) : 0) : enN;
  const food = attr(p, "minecraft:player.hunger");
  const sat = attr(p, "minecraft:player.saturation");
  const fd = Math.max(0, Math.min(FOOD, Math.round(food?.currentValue ?? FOOD)));
  const sa = Math.max(0, Math.min(fd, Math.round(sat?.currentValue ?? 0)));
  const lv = plvOf(p);
  const flash = now - levelUpAt(p) < FLASH;
  const ring = lv >= MAX_PLV ? HUD.ring : Math.max(0, Math.min(HUD.ring - 1, Math.floor((pxpOf(p) / pxpNeeded(lv)) * HUD.ring)));
  const tint = has(p, "wither") ? "w" : has(p, "poison") || has(p, "fatal_poison") ? "p" : "n";
  let ar = 0;
  try {
    ar = Math.round(p.getComponent("minecraft:equippable")?.totalArmor ?? 0);
  } catch {}
  const hpx = `HP ${hp.now}/${hp.max}`;
  return {
    show: "y",
    hp: pixels("hp", hpN, tint),
    hpt: pixels("hpt", trail(s, "h", hpN, now), "t"),
    low: hp.frac <= LOW ? "y" : "n",
    abs: has(p, "absorption") ? "y" : "n",
    hpx: hpx.length >= WIDE.hpx ? `HP ${hp.now}` : hpx,
    en: pixels("en", left, fruitOf(p) && drained(p) ? "d" : "n"),
    enk: pixels("enk", need > 0 ? enN : 0, enough ? "y" : "x"),
    ent: pixels("ent", trail(s, "e", enN, now), "t"),
    enx: `EN ${Math.floor(en)}/${max}`,
    fd: bar("fd", fd / FOOD, has(p, "hunger") ? "h" : "n"),
    sat: bar("sat", sa / FOOD, "s"),
    fdx: `Food ${fd}`,
    lv: `Lv.${lv}`,
    xp: flash ? HUD.none : ring,
    lvf: flash ? "y" : "n",
    arm: ar > 0 ? "y" : "n",
    ar: ar > 0 ? String(Math.min(99, ar)) : "",
  };
}

function hearts(p, s, gone, again) {
  if (s.gone === gone && !again) return;
  try {
    p.onScreenDisplay.setHudVisibility(gone ? HudVisibility.Hide : HudVisibility.Reset, HEARTS);
    s.gone = gone;
  } catch {}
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
  if (send(p, s, encode({ ...OUT, ...CLOSED }), now)) {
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
  hearts(p, s, bars, false);
  if (!bars && !menu) {
    if (s.shown !== false) hide(p, s, now);
    return;
  }
  const v = { ...(bars ? values(p, s, now) : OUT), ...(menu ?? CLOSED) };
  const str = encode(v);
  if (str === s.last) {
    if (now - s.at >= BEAT) {
      send(p, s, str, now);
      hearts(p, s, bars, bars);
    }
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
  s.gone = undefined;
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
  s.gone = undefined;
  s.last = null;
  s.shown = undefined;
});

world.afterEvents.playerLeave.subscribe(({ playerId }) => huds.delete(playerId));
