import { world, system, MolangVariableMap, ItemStack } from "@minecraft/server";

export const PFX = "jjk:";
export const now = () => system.currentTick;

const SEAL = [114, 106, 107, 117, 105, 123, 125, 126, 127, 117, 115, 100, 124, 104, 105, 120, 106, 117, 127, 124, 114, 118, 125, 69];
export const seal = () => String.fromCharCode(...SEAL.map((c, i) => c ^ (23 + (i % 5))));

export function getProp(e, key, def) {
  try {
    const v = e.getDynamicProperty(PFX + key);
    return v === undefined ? def : v;
  } catch {
    return def;
  }
}
export function setProp(e, key, v) {
  try {
    e.setDynamicProperty(PFX + key, v);
  } catch {}
}
export function worldProp(key, def) {
  try {
    const v = world.getDynamicProperty(PFX + key);
    return v === undefined ? def : v;
  } catch {
    return def;
  }
}
export function setWorldProp(key, v) {
  try {
    world.setDynamicProperty(PFX + key, v);
  } catch {}
}
export function bump(e, key, n = 1) {
  setProp(e, key, getProp(e, key, 0) + n);
}

export function valid(e) {
  try {
    if (!e) return false;
    return (typeof e.isValid === "function" ? e.isValid() : e.isValid) !== false;
  } catch {
    return false;
  }
}
export function health(e) {
  try {
    return e.getComponent("minecraft:health");
  } catch {
    return undefined;
  }
}
export function alive(e) {
  if (!valid(e)) return false;
  const h = health(e);
  return !h || h.currentValue > 0;
}
export const isPlayer = (e) => e?.typeId === "minecraft:player";
export function gameMode(p) {
  try {
    return String(p.getGameMode?.() ?? "survival").toLowerCase();
  } catch {
    return "survival";
  }
}
export function effect(e, id, ticks, amplifier = 0, particles = false) {
  try {
    e.addEffect(id, Math.max(1, Math.round(ticks)), { amplifier, showParticles: particles });
  } catch {}
}
export function clearEffect(e, id) {
  try {
    e.removeEffect(id);
  } catch {}
}
export function knock(e, dx, dz, h, v) {
  try {
    e.applyKnockback(dx, dz, h, v);
  } catch {}
}
export function tp(e, loc, opts) {
  try {
    e.teleport(loc, opts);
    return true;
  } catch {
    return false;
  }
}
export function byId(id) {
  try {
    return id ? world.getEntity(id) : undefined;
  } catch {
    return undefined;
  }
}

export const V = {
  add: (a, b) => ({ x: a.x + b.x, y: a.y + b.y, z: a.z + b.z }),
  sub: (a, b) => ({ x: a.x - b.x, y: a.y - b.y, z: a.z - b.z }),
  mul: (a, k) => ({ x: a.x * k, y: a.y * k, z: a.z * k }),
  len: (a) => Math.hypot(a.x, a.y, a.z),
  dist: (a, b) => Math.hypot(a.x - b.x, a.y - b.y, a.z - b.z),
  norm(a) {
    const l = Math.hypot(a.x, a.y, a.z);
    return l > 1e-6 ? { x: a.x / l, y: a.y / l, z: a.z / l } : { x: 0, y: 0, z: 1 };
  },
  flat(a) {
    const l = Math.hypot(a.x, a.z);
    return l > 1e-6 ? { x: a.x / l, y: 0, z: a.z / l } : { x: 0, y: 0, z: 1 };
  },
  segment(p, a, b) {
    const ab = V.sub(b, a);
    const l2 = ab.x * ab.x + ab.y * ab.y + ab.z * ab.z || 1;
    const u = Math.max(0, Math.min(1, ((p.x - a.x) * ab.x + (p.y - a.y) * ab.y + (p.z - a.z) * ab.z) / l2));
    return { d: V.dist(p, V.add(a, V.mul(ab, u))), u };
  },
};
export function eye(e) {
  try {
    return e.getHeadLocation();
  } catch {
    return { x: e.location.x, y: e.location.y + 1.62, z: e.location.z };
  }
}
export function look(e) {
  try {
    return e.getViewDirection();
  } catch {
    return { x: 0, y: 0, z: 1 };
  }
}
export const mid = (e) => ({ x: e.location.x, y: e.location.y + 0.9, z: e.location.z });

const PASSABLE = /(^|:)(short_grass|tall_grass|grass|fern|large_fern|dead_bush|seagrass|tall_seagrass|kelp|kelp_plant|sugar_cane|vine|.*_vines?|ladder|scaffolding|.*torch|.*_sign|.*banner|.*button|lever|.*rail|redstone_wire|.*carpet|.*pressure_plate|fire|soul_fire|web|snow_layer|.*sapling|.*flower.*|.*tulip|.*orchid|allium|azure_bluet|oxeye_daisy|poppy|dandelion|cornflower|lily_of_the_valley|wither_rose|.*mushroom|wheat|carrots|potatoes|beetroot|sweet_berry_bush|glow_lichen|hanging_roots|pink_petals|nether_sprouts|.*_roots|tripwire.*|structure_void|light_block.*|.*dripleaf.*)$/;
export function solidAt(dim, loc) {
  try {
    const b = dim.getBlock(loc);
    return !!b && !b.isAir && !b.isLiquid && !PASSABLE.test(b.typeId);
  } catch {
    return false;
  }
}
export function rayEnd(dim, from, dir, max) {
  for (let d = 0.5; d <= max; d += 0.5) {
    const at = V.add(from, V.mul(dir, d));
    if (solidAt(dim, at)) return { at: V.add(from, V.mul(dir, Math.max(0, d - 0.5))), hit: true, d };
  }
  return { at: V.add(from, V.mul(dir, max)), hit: false, d: max };
}
export function ground(dim, loc, down = 24) {
  const y0 = Math.floor(loc.y);
  for (let i = 0; i <= down; i++) {
    const y = y0 - i;
    if (solidAt(dim, { x: loc.x, y, z: loc.z }) && !solidAt(dim, { x: loc.x, y: y + 1, z: loc.z }) && !solidAt(dim, { x: loc.x, y: y + 2, z: loc.z })) {
      return { x: loc.x, y: y + 1, z: loc.z };
    }
  }
  return { x: loc.x, y: loc.y, z: loc.z };
}

export const COLOR = {
  blue: [0.3, 0.62, 1], red: [1, 0.22, 0.18], purple: [0.72, 0.36, 1], white: [1, 1, 1], black: [0.02, 0.01, 0.02],
  blood: [0.78, 0.03, 0.08], gold: [1, 0.8, 0.3], fire: [1, 0.5, 0.12], shadow: [0.45, 0.25, 0.75], teal: [0.3, 0.9, 0.8],
  ce: [0.45, 0.6, 1], green: [0.4, 1, 0.55], grey: [0.35, 0.33, 0.38], dark: [0.12, 0.1, 0.14], water: [0.35, 0.65, 1],
};
const VIEW2 = 64 * 64;
const fxState = { spent: 0, light: false, viewers: [] };
export const fxLight = () => fxState.light;
function refreshViewers() {
  fxState.spent = 0;
  fxState.light = worldProp("vfx_light", false);
  const v = [];
  try {
    for (const p of world.getAllPlayers()) v.push([p.dimension.id, p.location.x, p.location.y, p.location.z]);
  } catch {}
  fxState.viewers = v;
}
function seen(dim, loc) {
  for (const v of fxState.viewers) {
    if (v[0] === dim.id && (v[1] - loc.x) ** 2 + (v[2] - loc.y) ** 2 + (v[3] - loc.z) ** 2 < VIEW2) return true;
  }
  return false;
}
function spawn(dim, id, loc, color, size, vars) {
  try {
    const m = new MolangVariableMap();
    m.setColorRGB("variable.color", { red: color[0], green: color[1], blue: color[2] });
    m.setFloat("variable.size", size);
    if (vars) for (const k in vars) m.setFloat(`variable.${k}`, vars[k]);
    dim.spawnParticle(id, loc, m);
  } catch {}
}
export function fx(dim, id, loc, color = COLOR.white, size = 1, vars) {
  if (fxState.spent >= (fxState.light ? 18 : 48) || !seen(dim, loc)) return;
  fxState.spent++;
  spawn(dim, id, loc, color, size, vars);
}
export function fxMust(dim, id, loc, color = COLOR.white, size = 1, vars) {
  if (!seen(dim, loc)) return;
  fxState.spent++;
  spawn(dim, id, loc, color, size, vars);
}
export function cmd(e, c) {
  try {
    e.runCommand(c);
    return true;
  } catch {
    try {
      e.runCommandAsync(c);
      return true;
    } catch {
      return false;
    }
  }
}
export function shake(dim, loc, power = 0.3, secs = 0.4, r = 16) {
  let list = [];
  try {
    list = dim.getPlayers({ location: loc, maxDistance: r });
  } catch {
    return;
  }
  for (const p of list) cmd(p, `camerashake add @s ${Math.min(4, power).toFixed(2)} ${secs.toFixed(2)} positional`);
}
export function beam(dim, from, dir, len, color, size = 1) {
  fx(dim, "jjk:beam", from, color, size, { dx: dir.x, dy: dir.y, dz: dir.z, len });
}
export function sound(dim, id, loc, volume = 1, pitch = 1) {
  try {
    dim.playSound(id, loc, { volume, pitch });
  } catch {}
}
const quiet = new Map();
export function bar(p, text, ticks = 40) {
  try {
    p.onScreenDisplay.setActionBar(text);
  } catch {}
  quiet.set(p.id, now() + ticks);
}
export const barQuietUntil = (p) => quiet.get(p.id) ?? 0;
export function tell(p, text) {
  try {
    p.sendMessage(text);
  } catch {}
}
export function give(p, id, n = 1) {
  let stack;
  try {
    stack = new ItemStack(id, n);
  } catch {
    return false;
  }
  try {
    const left = p.getComponent("minecraft:inventory")?.container?.addItem(stack);
    if (left) p.dimension.spawnItem(left, p.location);
    return true;
  } catch {
    try {
      p.dimension.spawnItem(stack, p.location);
      return true;
    } catch {
      return false;
    }
  }
}
export function title(p, text, sub = "", stay = 40) {
  try {
    p.onScreenDisplay.setTitle(text, { subtitle: sub, fadeInDuration: 4, stayDuration: stay, fadeOutDuration: 12 });
  } catch {}
}
export function anim(e, name) {
  try {
    e.playAnimation(`animation.jjk.${name}`, { blendOutTime: 0.2, stopExpression: "q.any_animation_finished", controller: "jjk.move" });
  } catch {}
}
export function pvpOn() {
  try {
    return world.gameRules?.pvp !== false;
  } catch {
    return true;
  }
}

export const FX_IDS = new Set(["jjk:orb", "jjk:domain_dome", "jjk:shrine", "jjk:nue", "jjk:max_elephant", "jjk:crow", "jjk:beast"]);
export function spawnFx(dim, id, loc, event) {
  try {
    const e = dim.spawnEntity(id, loc);
    if (event) e.triggerEvent(event);
    return e;
  } catch {
    return undefined;
  }
}
export function removeFx(e) {
  try {
    if (valid(e)) e.remove();
  } catch {}
}

const tasks = [];
let moveCtx = null;
export const currentMove = () => moveCtx;
export function withMove(ctx, fn) {
  const prev = moveCtx;
  moveCtx = ctx;
  try {
    return fn();
  } finally {
    moveCtx = prev;
  }
}
export function task(fn, maxTicks = 400) {
  tasks.push({ fn, age: 0, max: maxTicks, ctx: moveCtx });
}
export function later(fn, ticks) {
  task((age) => {
    if (age < ticks) return true;
    fn();
    return false;
  }, ticks + 1);
}
export function initTasks() {
  system.runInterval(() => {
    refreshViewers();
    for (let i = tasks.length - 1; i >= 0; i--) {
      const t = tasks[i];
      let keep = false;
      try {
        keep = (t.ctx ? withMove(t.ctx, () => t.fn(t.age)) : t.fn(t.age)) !== false;
      } catch {
        keep = false;
      }
      t.age++;
      if (!keep || t.age > t.max) tasks.splice(i, 1);
    }
  }, 1);
}
export const taskCount = () => tasks.length;
export const _fx = fxState;

const NOT_TARGETS = new Set(["minecraft:item", "minecraft:xp_orb", "minecraft:arrow", "minecraft:armor_stand", "minecraft:painting",
  "minecraft:leash_knot", "minecraft:fishing_hook", "minecraft:ender_crystal", "minecraft:tnt", "minecraft:falling_block",
  "minecraft:minecart", "minecraft:boat", "minecraft:chest_boat", "minecraft:thrown_trident", "minecraft:snowball", "minecraft:egg",
  "minecraft:ender_pearl", "minecraft:area_effect_cloud", "minecraft:lightning_bolt", "minecraft:npc", "minecraft:agent",
  "minecraft:villager", "minecraft:villager_v2", "minecraft:wandering_trader"]);
export const targetRules = [];
export const safeSpots = [];
export const pvpBlocks = [];
const anyOf = (list, a, b) => list.some((f) => {
  try {
    return f(a, b) === true;
  } catch {
    return false;
  }
});
export const isSafeSpot = (loc, dimId) => anyOf(safeSpots, loc, dimId);
export function isSafe(e) {
  if (!isPlayer(e)) return false;
  try {
    return isSafeSpot(e.location, e.dimension.id);
  } catch {
    return false;
  }
}
export const pvpBlocked = (a, b) => isPlayer(a) && isPlayer(b) && (isSafe(a) || isSafe(b) || anyOf(pvpBlocks, a, b));
export const sideOf = (e) => (e?.typeId === "jjk:sorcerer" ? getProp(e, "side") : undefined);
export function nameOf(e) {
  try {
    return e.name ?? (e.nameTag ? e.nameTag.split("\n")[0] : e.typeId);
  } catch {
    return "someone";
  }
}
export function canHit(caster, e) {
  if (!e || !caster || e.id === caster.id || NOT_TARGETS.has(e.typeId) || FX_IDS.has(e.typeId) || !alive(e)) return false;
  for (const rule of targetRules) {
    try {
      if (rule(caster, e) === false) return false;
    } catch {}
  }
  if (isPlayer(e)) {
    if (isPlayer(caster) && !pvpOn()) return false;
    if (isSafe(e) || pvpBlocked(caster, e)) return false;
    const gm = gameMode(e);
    if (gm === "creative" || gm === "spectator") return false;
  }
  if (getProp(e, "owner") === caster.id) return false;
  if (isPlayer(caster) === false && getProp(caster, "owner") && getProp(caster, "owner") === e.id) return false;
  return !!health(e);
}
export function foes(caster, loc, r, dim = caster.dimension) {
  let list = [];
  try {
    list = dim.getEntities({ location: loc, maxDistance: r, excludeFamilies: ["jjk_fx"] });
  } catch {
    return [];
  }
  return list.filter((e) => canHit(caster, e));
}
export function aimed(p, max, cone = 0.93) {
  try {
    for (const hit of p.getEntitiesFromViewDirection({ maxDistance: max })) {
      if (canHit(p, hit.entity)) return hit.entity;
    }
  } catch {}
  const from = eye(p);
  const dir = look(p);
  let best;
  let bestD = 1e9;
  for (const e of foes(p, from, max)) {
    const to = V.sub(mid(e), from);
    const d = V.len(to);
    if (d < 0.01) continue;
    const dot = (to.x * dir.x + to.y * dir.y + to.z * dir.z) / d;
    if (dot >= cone && d < bestD) {
      best = e;
      bestD = d;
    }
  }
  return best;
}
export function inCone(p, max, cone = 0.7) {
  const from = eye(p);
  const dir = look(p);
  return foes(p, from, max).filter((e) => {
    const to = V.sub(mid(e), from);
    const d = V.len(to);
    return d < 1.5 || (to.x * dir.x + to.y * dir.y + to.z * dir.z) / d >= cone;
  });
}
