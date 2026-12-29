import { world, system, ButtonState, InputButton } from "@minecraft/server";
import { MENUS, PLAN } from "./skill_data.js";
import { HUD, bar } from "./hud_line.js";
import { TAP, isPlayer, pjson, pjsonSet, say, tell, valid } from "./core.js";
import { FRUITS, MAX_LEVEL, MOVES, blocked, cast, cooldownLeft, eatHooks, formOf, fruitOf, levelOf, nextHooks, powerItem, syncPower, xpNeeded, xpOf } from "./fruits.js";
import { GRADES, SWORDS, heldSword } from "./swords.js";
import { energyOf, needOf } from "./stats.js";
import { ridingOn } from "./kit.js";
import { flying } from "./pika.js";

const HINT = 160;
const HELD = 10;
const LANDED = 6;
const HOW = {
  t: "§7Tap §fcrouch§7 for the next skill, §fhold the screen§7 to use it.",
  k: "§7Press §fShift§7 for the next skill, §fright-click§7 to use it.",
  g: "§7Press §fcrouch§7 for the next skill, pull the §fleft trigger§7 to use it.",
};
const state = new Map();

function st(p) {
  let s = state.get(p.id);
  if (!s) {
    s = { picks: pjson(p, "picks", {}), open: "", hint: 0, device: "", down: !!p.isSneaking, flip: -99, busy: -99, tap: 0, press: 0, used: -99, wait: false };
    state.set(p.id, s);
  }
  return s;
}

function heldId(p) {
  try {
    return p.getComponent("minecraft:inventory").container.getItem(p.selectedSlotIndex)?.typeId;
  } catch {
    return undefined;
  }
}

export function deviceOf(p) {
  let mode = "";
  try {
    mode = String(p.inputInfo.lastInputModeUsed ?? "");
  } catch {}
  if (mode.startsWith("Touch")) return "t";
  return mode.startsWith("Gamepad") || mode.startsWith("Motion") ? "g" : "k";
}

export const howTo = (p) => HOW[deviceOf(p)];

export function menuOf(p) {
  const fid = fruitOf(p);
  let key = "";
  if (fid && heldId(p) === powerItem(fid)) key = `${fid}:${formOf(p)}`;
  else if (!formOf(p)) {
    const sid = heldSword(p);
    if (sid) key = `${sid}:`;
  }
  return MENUS[key] ? key : "";
}

const open = (p, id) => !!MOVES[id] && (!MOVES[id].fruit || levelOf(p) >= MOVES[id].lv);

export function pickedIn(p, key) {
  const list = MENUS[key]?.skills ?? [];
  const id = st(p).picks[key];
  return list.includes(id) && open(p, id) ? id : (list.find((s) => open(p, s)) ?? list[0]);
}

export function pickOf(p) {
  const key = menuOf(p);
  return key ? pickedIn(p, key) : "";
}

function choose(p, key, id) {
  const s = st(p);
  s.picks[key] = id;
  pjsonSet(p, "picks", s.picks);
}

function keyFor(p, id) {
  const m = MOVES[id];
  const here = `${m.sword ?? m.fruit}:${m.sword ? "" : formOf(p)}`;
  return MENUS[here]?.skills.includes(id) ? here : `${m.sword ?? m.fruit}:${m.form ?? ""}`;
}

export const isPicked = (p, id) => pickedIn(p, keyFor(p, id)) === id;

export function pickSkill(p, id) {
  const key = keyFor(p, id);
  if (!MENUS[key]?.skills.includes(id) || !open(p, id)) return false;
  choose(p, key, id);
  return true;
}

export function nextSkill(p) {
  const key = menuOf(p);
  if (!key) return false;
  const list = MENUS[key].skills;
  const from = list.indexOf(pickedIn(p, key));
  for (let i = 1; i < list.length; i++) {
    const id = list[(from + i) % list.length];
    if (!open(p, id)) continue;
    choose(p, key, id);
    try {
      p.playSound("random.click", { volume: 0.35, pitch: 1.5 });
    } catch {}
    return true;
  }
  return false;
}

nextHooks.push(nextSkill);

const spaces = (n) => PLAN.spaces.map((b) => (n & b ? "y" : "n")).join("");

function slots(fill) {
  const v = {};
  for (let k = 0; k < PLAN.slots; k++) fill(v, k);
  return v;
}

export const CLOSED = {
  mh: HUD.none,
  mp: HUD.none,
  mr: spaces(0),
  mn: spaces(0),
  mb: bar("mb", 0, "y"),
  ...Object.fromEntries(["md", "mi", "mt", "ms", "me"].map((k) => [k, HUD.off])),
  ...slots((v, k) => {
    v[`t${k}`] = HUD.off;
  }),
};

function stateOf(p, id, left) {
  if (!open(p, id)) return "locked";
  if (left > 0) return "wait";
  const m = MOVES[id];
  return m.toggle && formOf(p) === m.toggle ? "active" : "ready";
}

export function menuFields(p, now) {
  const s = st(p);
  const key = menuOf(p);
  if (!key) {
    s.open = "";
    return undefined;
  }
  const m = MENUS[key];
  const device = deviceOf(p);
  if (!s.open || s.device !== device) s.hint = now + HINT;
  s.open = key;
  s.device = device;
  const pick = pickedIn(p, key);
  const at = m.skills.indexOf(pick);
  const move = MOVES[pick];
  const leaving = !!move.toggle && formOf(p) === move.toggle;
  const need = leaving ? 0 : needOf(p, move);
  const sword = SWORDS[key.split(":")[0]];
  const lv = levelOf(p);
  const max = lv >= MAX_LEVEL;
  const next = xpNeeded(lv);
  const v = {
    mh: m.head,
    mp: m.picks[at],
    mr: spaces(at),
    mn: spaces(m.skills.length),
    md: now < s.hint ? device : HUD.off,
    mi: device === "t" ? "t" : "k",
    mt: m.tint,
    me: energyOf(p) + 1e-6 >= need ? "y" : "n",
    mc: leaving ? "Leave" : need > 0 ? `EN ${Math.ceil(need)}` : "",
    mm: sword ? `DMG ${GRADES[sword.grade].damage}` : `Mas. ${lv}`,
    mq: sword ? `Power x${GRADES[sword.grade].power}` : max ? "MAX" : `Next ${Math.max(1, Math.ceil(next - xpOf(p)))}`,
    mb: bar("mb", sword || max ? 1 : xpOf(p) / next, "y"),
  };
  Object.assign(
    v,
    slots((o, k) => {
      const id = m.skills[k];
      const left = id ? cooldownLeft(p, id) : 0;
      const kind = id ? stateOf(p, id, left) : "";
      o[`t${k}`] = PLAN.states[kind] ?? HUD.off;
      o[`c${k}`] = kind === "wait" ? Math.ceil(left / 20) : "";
    }),
  );
  v.ms = v[`t${at}`];
  v.mw = v[`c${at}`];
  return v;
}

function press(p, id) {
  const now = system.currentTick;
  const s = st(p);
  const held = now - s.used <= HELD;
  s.used = now;
  if (!held) s.wait = false;
  if (blocked(p) || flying(p)) return;
  const key = menuOf(p);
  if (!key) {
    if (SWORDS[id.slice(10)]) say(p, "§7Change back to use your sword's skills.");
    else syncPower(p);
    return;
  }
  const pick = pickedIn(p, key);
  if (s.wait || (held && cooldownLeft(p, pick) > 0)) return;
  s.wait = cast(p, pick) !== false && !!MOVES[pick].toggle;
}

world.afterEvents.itemUse.subscribe(({ source: p, itemStack }) => {
  const id = itemStack?.typeId ?? "";
  if (isPlayer(p) && (id.startsWith("truepiece:power_") || (id.startsWith("truepiece:") && SWORDS[id.slice(10)]))) press(p, id);
});

function floating(p) {
  return formOf(p) === "dragon" || p.isFlying || p.isGliding || p.isInWater;
}

function follow(p, now) {
  const s = st(p);
  const was = s.down;
  s.down = !!p.isSneaking;
  if (s.down !== was) s.flip = now;
  if (ridingOn(p) || flying(p) || blocked(p)) s.busy = now;
  const edge = s.down !== was;
  const late = s.press && now - s.press > 2;
  if (!edge && !late) return;
  const mute = late && s.flip < s.press - 1;
  if (late) s.press = 0;
  if (now - s.busy < LANDED || !menuOf(p)) {
    s.tap = 0;
    return;
  }
  if (mute) nextSkill(p);
  else if (edge && s.down) {
    if (floating(p)) s.tap = now;
    else nextSkill(p);
  } else if (edge && s.tap) {
    if (now - s.tap <= TAP) nextSkill(p);
    s.tap = 0;
  }
}

system.runInterval(() => {
  const now = system.currentTick;
  for (const p of world.getAllPlayers()) if (valid(p)) follow(p, now);
}, 1);

world.afterEvents.playerButtonInput.subscribe(({ player: p, button, newButtonState }) => {
  if (button === InputButton.Sneak && newButtonState === ButtonState.Pressed) st(p).press = system.currentTick;
});

world.afterEvents.playerSpawn.subscribe(({ player: p, initialSpawn }) => {
  if (initialSpawn) state.delete(p.id);
});

world.afterEvents.playerLeave.subscribe(({ playerId }) => state.delete(playerId));

eatHooks.push((p, fid) => {
  tell(p, `§7Hold the §fpower of ${FRUITS[fid].title}§7 to open your skill menu.`);
  tell(p, howTo(p));
});
