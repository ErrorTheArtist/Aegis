import { world, system, ItemStack, ItemLockMode, EquipmentSlot } from "@minecraft/server";
import {
  FORM_TAG,
  MOVE_TAG,
  fx,
  hitHooks,
  isPlayer,
  knock,
  lastHit,
  pget,
  prune,
  pset,
  say,
  setting,
  sound,
  tell,
  valid,
} from "./core.js";
import { NAMES, spawnDrop } from "./drops.js";

export const FRUITS = {};
export const MOVES = {};
const BY_ITEM = {};
export const powerMods = [];
export const cooldownMods = [];
export const castBlocks = [];
export const keepForm = [];
export const castHooks = [];
export const castGates = [];
export const formHooks = [];
export const eatHooks = [];
export const killHooks = [];
export const nextHooks = [];

function fire(list, ...args) {
  for (const h of list) {
    try {
      h(...args);
    } catch (e) {
      console.warn(`[TruePiece] hook: ${e}`);
    }
  }
}

export const pickNext = (p) => fire(nextHooks, p);

export function blocked(p) {
  for (const b of castBlocks) {
    try {
      const why = b(p);
      if (why) return why;
    } catch {}
  }
  return "";
}
export const MAX_LEVEL = 100;

export function registerFruit(def) {
  FRUITS[def.id] = def;
  BY_ITEM[def.item] = def.id;
  NAMES[def.item] = def.title;
  for (const [id, m] of Object.entries(def.moves)) MOVES[id] = { ...m, id, fruit: def.id };
}

export const fruitOf = (p) => pget(p, "fruit", "");
export const levelOf = (p) => pget(p, "lv", 1);
export const formOf = (p) => pget(p, "form", "");
export const xpOf = (p) => pget(p, "xp", 0);
export const xpNeeded = (lv) => 30 + 6 * lv;

export function power(p) {
  let k = (1 + (levelOf(p) - 1) * 0.01) * (FRUITS[fruitOf(p)]?.forms?.[formOf(p)]?.power ?? 1);
  for (const mod of powerMods) {
    try {
      k *= mod(p) ?? 1;
    } catch {}
  }
  return k;
}

export function formLabel(fid, form) {
  return form ? (FRUITS[fid]?.forms?.[form]?.label ?? form) : "Human";
}

export function fruitByItem(typeId) {
  return BY_ITEM[typeId];
}

export function drained(p) {
  if (!setting("sea_weakness")) return false;
  try {
    if (!p.isInWater) return false;
    const l = p.location;
    const b = p.dimension.getBlock({ x: l.x, y: l.y + 0.9, z: l.z });
    return !!b && (b.typeId === "minecraft:water" || b.typeId === "minecraft:flowing_water" || b.isWaterlogged);
  } catch {
    return false;
  }
}

function container(p) {
  try {
    return p.getComponent("minecraft:inventory")?.container;
  } catch {
    return undefined;
  }
}

export const powerItem = (fid) => `truepiece:power_${fid}`;

function powerStack(fid) {
  const s = new ItemStack(powerItem(fid), 1);
  try {
    s.lockMode = ItemLockMode.inventory;
    s.keepOnDeath = true;
  } catch {}
  return s;
}

export function formStack(typeId) {
  const s = new ItemStack(typeId, 1);
  try {
    s.lockMode = ItemLockMode.slot;
    s.keepOnDeath = true;
  } catch {}
  return s;
}

export function expectedSkills(p) {
  const f = FRUITS[fruitOf(p)];
  const out = [];
  if (f) {
    const lv = levelOf(p);
    const form = formOf(p);
    for (const [id, m] of Object.entries(f.moves)) {
      if (lv < m.lv) continue;
      if (m.toggle) {
        if (!form || form === m.toggle) out.push(id);
      } else if ((m.form ?? "") === form) out.push(id);
    }
  }
  return out;
}

export function syncPower(p, loud = false) {
  const inv = container(p);
  if (!inv) return true;
  const fid = fruitOf(p);
  const want = FRUITS[fid] ? powerItem(fid) : "";
  let have = false;
  let home;
  for (let i = 0; i < inv.size; i++) {
    const it = inv.getItem(i);
    if (!it?.hasTag(MOVE_TAG)) continue;
    if (it.typeId === want && !have) {
      have = true;
      continue;
    }
    home ??= i;
    inv.setItem(i, undefined);
  }
  if (!want || have) return true;
  const at = home ?? inv.firstEmptySlot();
  if (at === undefined) {
    if (loud) tell(p, `§cNo room for the power of ${FRUITS[fid].title}§c. Free a slot in your inventory.`);
    return false;
  }
  inv.setItem(at, powerStack(fid));
  return true;
}

export function stripFormItems(p) {
  try {
    const eq = p.getComponent("minecraft:equippable");
    for (const slot of [EquipmentSlot.Head, EquipmentSlot.Chest, EquipmentSlot.Legs, EquipmentSlot.Feet]) {
      if (eq?.getEquipment(slot)?.hasTag(FORM_TAG)) eq.setEquipment(slot, undefined);
    }
  } catch {}
  const inv = container(p);
  if (!inv) return;
  for (let i = 0; i < inv.size; i++) {
    if (inv.getItem(i)?.hasTag(FORM_TAG)) inv.setItem(i, undefined);
  }
}

export function grantFruit(p, fid) {
  const f = FRUITS[fid];
  if (!f) return false;
  if (formOf(p)) endForm(p, "removed");
  pset(p, "fruit", fid);
  pset(p, "lv", 1);
  pset(p, "xp", 0);
  pset(p, "form", "");
  syncPower(p, true);
  tell(p, `§b✦ You ate the ${f.title}§b! §7(${f.kind})`);
  fire(eatHooks, p, fid);
  sound(p.dimension, "beacon.activate", p.location, 1, 1.4);
  try {
    f.onEat?.(p);
  } catch (e) {
    console.warn(`[TruePiece] eating ${fid}: ${e}`);
  }
  return true;
}

export function clearFruit(p) {
  if (formOf(p)) endForm(p, "removed");
  pset(p, "fruit", undefined);
  pset(p, "lv", undefined);
  pset(p, "xp", undefined);
  pset(p, "form", undefined);
  syncPower(p);
  stripFormItems(p);
}

export function setLevel(p, lv) {
  pset(p, "lv", Math.max(1, Math.min(MAX_LEVEL, Math.floor(lv))));
  pset(p, "xp", 0);
}

const xpWindow = new Map();
prune(xpWindow, (w, now) => w.sec < Math.floor(now / 20));

export function addXp(p, amount) {
  if (!fruitOf(p)) return;
  let lv = levelOf(p);
  if (lv >= MAX_LEVEL) return;
  let xp = xpOf(p) + amount * setting("xp_mult");
  const was = lv;
  while (lv < MAX_LEVEL && xp >= xpNeeded(lv)) {
    xp -= xpNeeded(lv);
    lv++;
  }
  pset(p, "xp", lv >= MAX_LEVEL ? 0 : Math.round(xp * 10) / 10);
  pset(p, "lv", lv);
  if (lv === was) return;
  const unlocked = Object.values(MOVES).filter((m) => m.fruit === fruitOf(p) && m.lv > was && m.lv <= lv);
  tell(p, `§b✦ Mastery ${lv}!${unlocked.length ? ` §7Unlocked: ${unlocked.map((m) => m.name).join("§7, ")}` : ""}`);
  sound(p.dimension, "random.levelup", p.location, 0.8, 1.1);
}

hitHooks.push((src, e, dmg, dealt, o) => {
  if (o?.sword || !isPlayer(src) || !fruitOf(src)) return;
  const sec = Math.floor(system.currentTick / 20);
  const w = xpWindow.get(src.id);
  const used = w && w.sec === sec ? w.used : 0;
  const gain = Math.min(8, 1 + dmg / 3, 24 - used);
  if (gain <= 0) return;
  xpWindow.set(src.id, { sec, used: used + gain });
  addXp(src, gain);
});

const cds = new Map();
prune(cds, (until, now) => now >= until);

export function cooldownLeft(p, id) {
  return Math.max(0, (cds.get(`${p.id}|${id}`) ?? 0) - system.currentTick);
}

export function setCooldown(p, id, ticks) {
  cds.set(`${p.id}|${id}`, system.currentTick + ticks);
}

export function resetCooldowns(p) {
  let n = 0;
  for (const id of Object.keys(MOVES)) {
    if (cooldownLeft(p, id) <= 0) continue;
    cds.delete(`${p.id}|${id}`);
    n++;
  }
  return n;
}

function toggleFor(fid, form) {
  return Object.entries(FRUITS[fid]?.moves ?? {}).find(([, m]) => m.toggle === form)?.[0];
}

export function startForm(p, form) {
  const f = FRUITS[fruitOf(p)];
  const def = f?.forms?.[form];
  if (!def || formOf(p)) return false;
  if (def.enter(p) === false) return false;
  pset(p, "form", form);
  fire(formHooks, p, form);
  return true;
}

export function endForm(p, why = "toggle") {
  const form = formOf(p);
  if (!form) return;
  const fid = fruitOf(p);
  const def = FRUITS[fid]?.forms?.[form];
  pset(p, "form", "");
  try {
    def?.exit(p, why);
  } catch (e) {
    console.warn(`[TruePiece] leaving ${form}: ${e}`);
  }
  const toggle = toggleFor(fid, form);
  if (toggle && def?.exitCooldown && why !== "removed") setCooldown(p, toggle, def.exitCooldown * 20);
}

export function context(p) {
  return {
    pow: power(p),
    dim: p.dimension,
    eye: p.getHeadLocation(),
    dir: p.getViewDirection(),
    yaw: p.getRotation().y,
    lv: levelOf(p),
  };
}

export function cast(p, id) {
  const m = MOVES[id];
  if (!m) return false;
  const why = blocked(p);
  if (why) {
    say(p, why);
    return false;
  }
  if (m.own) {
    const no = m.own(p);
    if (no) {
      say(p, no);
      return false;
    }
  } else if (fruitOf(p) !== m.fruit) {
    say(p, "§cThat power isn't yours.");
    return false;
  }
  if (levelOf(p) < m.lv) {
    say(p, `§cUnlocks at mastery ${m.lv}.`);
    return false;
  }
  if (m.fruit && drained(p)) {
    say(p, "§9The sea drains your power...");
    return false;
  }
  const form = formOf(p);
  if (!m.toggle && (m.form ?? "") !== form) return false;
  const left = cooldownLeft(p, id);
  if (left > 0) {
    say(p, `${m.name}§r§7 is ready in ${(left / 20).toFixed(1)}s`);
    return false;
  }
  const leaving = !!m.toggle && form === m.toggle;
  for (const g of castGates) {
    let no;
    try {
      no = g(p, m, leaving);
    } catch {}
    if (no) {
      say(p, no);
      return false;
    }
  }
  let r;
  try {
    if (m.toggle) {
      if (form === m.toggle) {
        endForm(p, "toggle");
        return true;
      }
      r = startForm(p, m.toggle) ? 1 : false;
    } else r = m.run(p, context(p));
  } catch (e) {
    console.warn(`[TruePiece] ${id}: ${e}`);
    r = false;
  }
  if (r === false) return false;
  let ticks = (typeof r === "number" ? r : m.cd) * 20;
  if (!m.toggle && m.fruit) {
    for (const mod of cooldownMods) {
      try {
        ticks *= mod(p, m) ?? 1;
      } catch {}
    }
  }
  setCooldown(p, id, Math.max(1, Math.round(ticks)));
  fire(castHooks, p, m);
  return true;
}

world.beforeEvents.itemUse.subscribe((ev) => {
  const fid = BY_ITEM[ev.itemStack?.typeId];
  if (!fid || !isPlayer(ev.source)) return;
  const own = fruitOf(ev.source);
  if (!own) return;
  ev.cancel = true;
  const p = ev.source;
  system.run(() => tell(p, `§cYou already carry the ${FRUITS[own]?.title ?? "power of a fruit"}§c. A second fruit would tear your body apart.`));
});

function takeInHand(p, fid) {
  const inv = container(p);
  if (!valid(p) || !inv || fruitOf(p) !== fid) return;
  const id = powerItem(fid);
  let at = -1;
  for (let i = 0; i < inv.size && at < 0; i++) if (inv.getItem(i)?.typeId === id) at = i;
  if (at < 0) return;
  if (at > 8) {
    const to = p.selectedSlotIndex;
    if (inv.getItem(to)) return;
    inv.setItem(to, inv.getItem(at));
    inv.setItem(at, undefined);
    at = to;
  }
  p.selectedSlotIndex = at;
}

world.afterEvents.itemCompleteUse.subscribe(({ source: p, itemStack }) => {
  const fid = BY_ITEM[itemStack?.typeId];
  if (!fid || !isPlayer(p)) return;
  if (fruitOf(p)) {
    const left = container(p)?.addItem(new ItemStack(itemStack.typeId, 1));
    if (left) spawnDrop(p.dimension, p.location, left.typeId, 1);
    return;
  }
  if (grantFruit(p, fid)) system.runTimeout(() => takeInHand(p, fid), 2);
});

export const menuHooks = { extra: [] };

function onPlayerDeath(p) {
  if (formOf(p)) endForm(p, "death");
  const fid = fruitOf(p);
  if (!fid || !setting("lose_on_death")) return;
  const f = FRUITS[fid];
  spawnDrop(p.dimension, p.location, f.item, 1);
  clearFruit(p);
  tell(p, `§cThe power of the ${f.title}§c left you. The fruit lies where you fell.`);
}

world.afterEvents.entityDie.subscribe(({ deadEntity: e }) => {
  let id;
  try {
    id = e.id;
  } catch {
    return;
  }
  if (isPlayer(e)) onPlayerDeath(e);
  const h = lastHit.get(id);
  lastHit.delete(id);
  if (!h || system.currentTick - h.tick > 100) return;
  const killer = world.getEntity(h.by);
  if (!killer || !isPlayer(killer)) return;
  fire(killHooks, killer, e);
  if (fruitOf(killer) && !h.sword) addXp(killer, isPlayer(e) ? 40 : 12);
});

world.afterEvents.playerSpawn.subscribe(({ player: p, initialSpawn }) => {
  system.runTimeout(() => {
    if (!valid(p)) return;
    if (formOf(p)) endForm(p, initialSpawn ? "rejoin" : "respawn");
    stripFormItems(p);
    for (const old of ["slots", "hide", "menu_sneak"]) pset(p, old, undefined);
    syncPower(p);
  }, 10);
});

const wet = new Set();
let beat = 0;

system.runInterval(() => {
  const now = system.currentTick;
  beat++;
  for (const p of world.getAllPlayers()) {
    const fid = fruitOf(p);
    if (!fid) continue;
    if (drained(p)) {
      if (formOf(p)) endForm(p, "sea");
      try {
        p.addEffect("slowness", 30, { amplifier: 3, showParticles: false });
        p.addEffect("weakness", 30, { amplifier: 2, showParticles: false });
        p.addEffect("mining_fatigue", 30, { amplifier: 2, showParticles: false });
      } catch {}
      knock(p, { x: 0, z: 0 }, 0, -0.18);
      if (!wet.has(p.id)) {
        wet.add(p.id);
        say(p, "§9The sea drains your strength! Devil fruit users can't swim.");
      }
    } else wet.delete(p.id);
    const form = formOf(p);
    const def = FRUITS[fid]?.forms?.[form];
    if (def?.tick) {
      try {
        def.tick(p, now);
      } catch (e) {
        console.warn(`[TruePiece] ${form}: ${e}`);
      }
    }
  }
  if (beat % 10 === 0) {
    for (const p of world.getAllPlayers()) {
      if (!formOf(p) && !keepForm.some((k) => k(p))) stripFormItems(p);
      syncPower(p);
    }
    for (const [id, h] of lastHit) if (now - h.tick > 200) lastHit.delete(id);
  }
}, 10);
