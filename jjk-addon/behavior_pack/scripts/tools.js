import { world, system } from "@minecraft/server";
import { V, now, anim, fx, sound, mid, COLOR, knock, effect, getProp, isPlayer, alive, shake } from "./core.js";
import { meleeMods, stun, suppressInfinity } from "./combat.js";

export const TOOL_KIND = {
  playful_cloud: "staff", dragon_bone: "blade", split_soul_katana: "blade", inverted_spear_of_heaven: "spear",
  chain_of_a_thousand_miles: "chain", slaughter_demon: "dagger",
};
export const COMBO_WINDOW = 24;
export const COMBO_MULT = [1, 1.1, 1.6];
export const MASTERY = 1.15;
export const POSE_STILL = 20;
const POSE_AFTER = 14;

const combo = new Map();
const posed = new Map();
const lastSwing = new Map();
const stillSince = new Map();
const lastPos = new Map();

export function heldTool(p) {
  try {
    const it = p.getComponent("minecraft:inventory")?.container?.getItem(p.selectedSlotIndex);
    const id = it?.typeId?.startsWith("jjk:") ? it.typeId.slice(4) : null;
    return id && TOOL_KIND[id] ? id : null;
  } catch {
    return null;
  }
}

export const FINISH = {
  staff(p, t, dir) {
    knock(t, dir.x, dir.z, 2.2, 0.45);
    stun(t, 10);
    fx(t.dimension, "jjk:burst", mid(t), COLOR.red, 1);
    shake(t.dimension, t.location, 0.25, 0.25, 8);
    sound(t.dimension, "random.anvil_land", t.location, 0.5, 1.4);
  },
  blade(p, t) {
    effect(t, "slowness", 30, 1);
    fx(t.dimension, "jjk:slash", mid(t), COLOR.white, 1.4);
    sound(t.dimension, "item.trident.hit", t.location, 1, 0.7);
  },
  spear(p, t) {
    suppressInfinity(t, 40);
    fx(t.dimension, "jjk:spark", mid(t), COLOR.white, 1.1);
    sound(t.dimension, "random.glass", t.location, 0.7, 1.2);
  },
  chain(p, t, dir) {
    knock(t, -dir.x, -dir.z, 0.9, 0.2);
    effect(t, "slowness", 40, 1);
    sound(t.dimension, "random.chestclosed", t.location, 0.8, 1.5);
  },
  dagger(p, t) {
    effect(t, "wither", 60, 0);
    fx(t.dimension, "jjk:spark", mid(t), COLOR.blood, 0.9);
    sound(t.dimension, "item.trident.hit", t.location, 0.8, 1.6);
  },
};

function onToolHit(p, target) {
  if (!isPlayer(p)) return 1;
  const tool = heldTool(p);
  if (!tool) return 1;
  const t = now();
  const c = combo.get(p.id);
  const step = c && c.tool === tool && t - c.tick <= COMBO_WINDOW ? (c.step % 3) + 1 : 1;
  combo.set(p.id, { step, tick: t, tool });
  clearPose(p);
  const kind = TOOL_KIND[tool];
  anim(p, `${kind}_${step}`);
  if (step === 3) {
    try {
      FINISH[kind](p, target, V.flat(V.sub(target.location, p.location)));
    } catch {}
  }
  return COMBO_MULT[step - 1] * (getProp(p, "technique") === "heavenly" ? MASTERY : 1);
}
export const comboStep = (p) => combo.get(p.id)?.step ?? 0;

export function clearPose(p) {
  if (!isPlayer(p)) return;
  lastSwing.set(p.id, now());
  if (!posed.delete(p.id)) return;
  try {
    p.playAnimation("animation.jjk.carry.clear", { controller: "jjk_tool_pose", blendOutTime: 0.1 });
  } catch {}
}
export const posing = (p) => posed.get(p.id);

function poseTick() {
  const t = now();
  for (const p of world.getAllPlayers()) {
    if (!alive(p)) continue;
    const tool = heldTool(p);
    const loc = p.location;
    const prev = lastPos.get(p.id);
    lastPos.set(p.id, { x: loc.x, y: loc.y, z: loc.z });
    const moved = !prev || Math.hypot(loc.x - prev.x, loc.z - prev.z) > 0.03 || Math.abs(loc.y - prev.y) > 0.05;
    if (!tool || moved || p.isSneaking) {
      posed.delete(p.id);
      stillSince.set(p.id, t);
      continue;
    }
    if (posed.get(p.id) === tool) continue;
    if (t - (stillSince.get(p.id) ?? t) < POSE_STILL || t - (lastSwing.get(p.id) ?? -1e9) < POSE_AFTER) continue;
    try {
      p.playAnimation(`animation.jjk.carry.${tool}`, {
        controller: "jjk_tool_pose", blendOutTime: 0.25,
        stopExpression: `q.is_moving || q.is_sneaking || !q.is_item_name_any('slot.weapon.mainhand', 0, 'jjk:${tool}')`,
      });
      posed.set(p.id, tool);
    } catch {}
  }
}

export function initTools() {
  meleeMods.push(onToolHit);
  system.runInterval(poseTick, 4);
  world.afterEvents.playerLeave?.subscribe?.(({ playerId }) => {
    for (const m of [combo, posed, lastSwing, stillSince, lastPos]) m.delete(playerId);
  });
  world.afterEvents.playerSpawn?.subscribe?.(({ player }) => posed.delete(player.id));
}
export const _tools = { combo, posed, lastSwing, stillSince };
