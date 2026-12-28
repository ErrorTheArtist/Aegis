import { EntityDamageCause, system, world } from "@minecraft/server";
import { TRAITS } from "./path_data.js";
import { alive, chest, later, shields, undead } from "./core.js";
import { WHITE, fx, shake, sound } from "./vfx.js";
import { rule } from "./rules.js";
import { gain, pace, spark, spend } from "./energy.js";

const WARD = 0.8;
const EXORCISE = 1.25;
const LUCK = 0.05;
const FLASH = 2.5;
const NIGHT = 1.25;
const HEART = 2;
const EVERY = 80;
const CALM = 100;
export const SCORCH = 2;
export const PRICE = { ward: 4, exorcist: 3, regrowth: 10, night: 3 };
export const REFUND = 25;
export const DARK = 1.5;
const DUSK = 13000;
const DAWN = 23000;
const INK = [0.03, 0.0, 0.03];
export const CRIMSON = [1.0, 0.1, 0.14];
const CLOSE = [EntityDamageCause.entityAttack, EntityDamageCause.maceSmash, EntityDamageCause.ramAttack];
const LAWS = [EntityDamageCause.void, EntityDamageCause.override, EntityDamageCause.selfDestruct];
const PATH = "path";
const DAY = "path_day";

const pct = (k) => `${Math.round(Math.abs(k - 1) * 100)}%`;
export const GIFTS = {
  ward: ["Reinforced Body", `Blows hurt you ${pct(WARD)} less`],
  flash: ["Black Flash", `1 blow in ${Math.round(1 / LUCK)} lands ${FLASH} times as hard`],
  exorcist: ["Exorcist", `Your blows wound the undead ${pct(EXORCISE)} more`],
  regrowth: ["Regrowth", `Heal a heart every ${EVERY / 20} s once nothing has hurt you for ${CALM / 20} s`],
  night: ["Night Born", `At night: see in the dark, move faster and strike ${pct(NIGHT)} harder`],
  light: ["Burned by Light", "The Sword of Extermination wounds you twice as deeply"],
};

const heals = new Map();
const spared = new Map();

export function chosen(p) {
  try {
    const v = p.getDynamicProperty(PATH);
    return TRAITS[v] ? v : undefined;
  } catch {
    return undefined;
  }
}

export const pathOf = (e) => (e?.typeId === "minecraft:player" && rule("path") ? chosen(e) : undefined);
export const daySworn = (p) => p.getDynamicProperty(DAY);

export function swear(p, path) {
  p.setDynamicProperty(PATH, path);
  p.setDynamicProperty(DAY, world.getDay() + 1);
}

export function unswear(p) {
  p.setDynamicProperty(PATH, undefined);
  p.setDynamicProperty(DAY, undefined);
  for (const e of ["night_vision", "speed"]) {
    try {
      p.removeEffect(e);
    } catch {}
  }
}

export const spare = (p, ticks) => spared.set(p.id, system.currentTick + ticks);
export const unspare = (id) => spared.delete(id);
export const sheltered = (e) => (spared.get(e.id) ?? 0) > system.currentTick;

export const night = (dim) => {
  const t = world.getTimeOfDay();
  return dim.id === "minecraft:overworld" && t >= DUSK && t < DAWN;
};

pace.push((p) => (pathOf(p) === "curse" && night(p.dimension) ? DARK : 1));

export function flash(dim, at) {
  fx(dim, "ink", at, WHITE, { size: 1.7 }, true);
  fx(dim, "gloom", at, INK, { count: 12, time: 0.25, size: 3.6 }, true);
  fx(dim, "bolt", at, CRIMSON, { count: 11, time: 0.25, size: 4 }, true);
  fx(dim, "flare", at, CRIMSON, { size: 2.8, life: 0.3 });
  fx(dim, "halo", at, CRIMSON, { size: 2.5, life: 0.25 });
  fx(dim, "spark", at, CRIMSON, { count: 18, size: 0.45, speed: 9 });
  sound(dim, "sever", at, 1.2, 1.5);
  sound(dim, "crash", at, 0.9, 1.5);
  shake(dim, at, 0.9, 0.25, 9);
}

function told(p, e) {
  later(1, () => {
    if (!p.isValid) return;
    flash(e.isValid ? e.dimension : p.dimension, e.isValid ? chest(e) : chest(p));
    p.onScreenDisplay.setActionBar("\u00a74\u2726 \u00a7cBlack Flash \u00a74\u2726");
  });
}

function strikes(p, e) {
  const path = pathOf(p);
  if (path === "curse") return night(p.dimension) && spend(p, PRICE.night) ? NIGHT : 1;
  if (path !== "sorcerer") return 1;
  let k = undead(e) && spend(p, PRICE.exorcist) ? EXORCISE : 1;
  if (Math.random() < LUCK) {
    k *= FLASH;
    gain(p, REFUND);
    spark(p);
    told(p, e);
  }
  return k;
}

world.beforeEvents.entityHurt.subscribe((ev) => {
  const e = ev.hurtEntity;
  const { cause, damagingEntity: from, damagingProjectile } = ev.damageSource;
  if (LAWS.includes(cause)) return;
  if (sheltered(e)) {
    ev.cancel = true;
    return;
  }
  if (shields.some((f) => f(ev))) return;
  if (!from || from.id === e.id || damagingProjectile || !CLOSE.includes(cause)) return;
  if (from.typeId === "minecraft:player") ev.damage *= strikes(from, e);
  if (ev.damage > 0 && pathOf(e) === "sorcerer" && spend(e, PRICE.ward)) ev.damage *= WARD;
});

world.afterEvents.entityHurt.subscribe(({ hurtEntity, damage }) => {
  if (damage > 0 && hurtEntity.typeId === "minecraft:player") heals.set(hurtEntity.id, system.currentTick + CALM);
});

function regrow(p) {
  const now = system.currentTick;
  if (now < (heals.get(p.id) ?? 0)) return;
  const h = p.getComponent("minecraft:health");
  if (h.currentValue >= h.effectiveMax || !spend(p, PRICE.regrowth)) return;
  h.setCurrentValue(Math.min(h.effectiveMax, h.currentValue + HEART));
  heals.set(p.id, now + EVERY);
  fx(p.dimension, "mote", p.location, CRIMSON, { count: 5, time: 0.3, size: 0.5, speed: 1.6 });
}

let beat = 0;
system.runInterval(() => {
  beat++;
  for (const p of world.getAllPlayers()) {
    if (pathOf(p) !== "curse" || !alive(p)) continue;
    try {
      regrow(p);
      if (beat % 4 || !night(p.dimension)) continue;
      p.addEffect("night_vision", 320, { amplifier: 0, showParticles: false });
      p.addEffect("speed", 80, { amplifier: 0, showParticles: false });
    } catch {}
  }
}, 10);

world.afterEvents.playerLeave.subscribe(({ playerId }) => {
  heals.delete(playerId);
  spared.delete(playerId);
});
