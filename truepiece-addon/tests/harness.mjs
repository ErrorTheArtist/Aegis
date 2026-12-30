import {
  system,
  world,
  __subs,
  __guard,
  __checkValue,
  __wprops,
  CameraShakeType,
  EasingType,
  GameMode,
  HudElement,
  HudVisibility,
  InputButton,
  InputPermissionCategory,
  ItemStack,
} from "@minecraft/server";
import { answers, shown } from "@minecraft/server-ui";
import { existsSync, readFileSync, readdirSync } from "node:fs";
import { join as pjoin } from "node:path";

export const ROOT = process.env.TP_ROOT;
const BP = pjoin(ROOT, "behavior_pack");
export const RP = pjoin(ROOT, "resource_pack");
const readJson = (f) => JSON.parse(readFileSync(f, "utf8"));

let lib;

export const H = (globalThis.H = {
  players: [],
  entities: [],
  worldMsgs: [],
  particles: [],
  sounds: [],
  cmds: [],
  blocks: new Map(),
  dims: {},
  queue: [],
  restricted: false,
  items: {},
  defs: {},
  particleVars: {},
  animNames: new Set(),
  played: [],
  cooldownCats: new Set(),
  errors: [],
  noRoom: false,
});

for (const f of readdirSync(pjoin(BP, "items"), { recursive: true }).filter((x) => x.endsWith(".json"))) {
  const d = readJson(pjoin(BP, "items", f))["minecraft:item"];
  const c = d.components;
  H.items[d.description.identifier] = {
    tags: c["minecraft:tags"]?.tags ?? [],
    max: c["minecraft:max_stack_size"] ?? 64,
    cooldown: c["minecraft:cooldown"]?.category,
    wearable: c["minecraft:wearable"]?.slot,
    food: !!c["minecraft:food"],
    enchantable: !!c["minecraft:enchantable"],
  };
  if (c["minecraft:cooldown"]) H.cooldownCats.add(c["minecraft:cooldown"].category);
}
for (const [id, slot] of [["minecraft:diamond_helmet", "slot.armor.head"], ["minecraft:iron_chestplate", "slot.armor.chest"]]) {
  H.items[id] = { tags: [], max: 1, wearable: slot };
}
for (const f of readdirSync(pjoin(BP, "entities"))) {
  const d = readJson(pjoin(BP, "entities", f))["minecraft:entity"];
  H.defs[d.description.identifier] = {
    props: d.description.properties ?? {},
    events: d.events ?? {},
    families: d.components["minecraft:type_family"]?.family ?? [],
    comps: d.components,
    groups: d.component_groups ?? {},
  };
}
for (const f of readdirSync(pjoin(RP, "particles"))) {
  const txt = readFileSync(pjoin(RP, "particles", f), "utf8");
  const id = JSON.parse(txt).particle_effect.description.identifier;
  H.particleVars[id] = new Set([...txt.matchAll(/\b(?:variable|v)\.([a-z_0-9]+)/g)].map((m) => m[1]));
}

const CAMERAS = new Set();
for (const f of readdirSync(pjoin(BP, "cameras", "presets"))) {
  CAMERAS.add(readJson(pjoin(BP, "cameras", "presets", f))["minecraft:camera_preset"].identifier);
}
for (const f of readdirSync(pjoin(RP, "animations"))) {
  for (const k of Object.keys(readJson(pjoin(RP, "animations", f)).animations ?? {})) H.animNames.add(k);
}

export const SOUNDS = new Set([
  "random.click",
  "mob.enderdragon.growl", "mob.enderdragon.flap", "mob.blaze.shoot", "fire.fire", "mob.ghast.fireball", "wind_charge.burst",
  "breeze_wind_charge.burst", "mob.breeze.shoot", "mob.breeze.whirl", "ambient.weather.thunder", "ambient.weather.lightning.impact",
  "random.explode", "item.trident.thunder", "item.trident.riptide_3", "item.trident.throw", "mob.ravager.roar", "random.levelup",
  "random.orb", "mob.phantom.swoop", "elytra.loop", "mob.warden.sonic_boom", "random.fizz", "mob.evocation_illager.cast_spell",
  "beacon.activate", "random.pop", "game.player.attack.strong", "mob.irongolem.hit", "mob.irongolem.throw", "mob.wolf.shake",
  "mob.slime.big", "mob.horse.jump", "mob.horse.land", "mob.horse.angry", "mob.horse.gallop", "mob.horse.breathe",
  "random.anvil_land", "random.eat", "random.burp", "mob.polarbear.warning", "armor.equip_leather", "block.bell.hit",
  "mob.ravager.stun", "mob.ravager.step", "mob.ravager.bite", "mob.warden.roar", "random.bow", "mob.warden.heartbeat", "note.bd",
  "random.splash", "dig.wood", "random.glass", "beacon.power",
]);
export const OWN_SOUNDS = new Set();
const SOUND_DEFS = pjoin(RP, "sounds", "sound_definitions.json");
if (existsSync(SOUND_DEFS)) {
  for (const [k, d] of Object.entries(readJson(SOUND_DEFS).sound_definitions ?? {})) {
    for (const s of d.sounds ?? []) {
      const name = typeof s === "string" ? s : s.name;
      if (![".ogg", ".wav", ".fsb"].some((x) => existsSync(pjoin(RP, name + x)))) fail(`sound ${k} has no file ${name}`);
    }
    OWN_SOUNDS.add(k);
    SOUNDS.add(k);
  }
}
export const EFFECTS = new Set([
  "speed", "slowness", "haste", "mining_fatigue", "strength", "instant_health", "instant_damage", "jump_boost", "nausea",
  "regeneration", "resistance", "fire_resistance", "water_breathing", "invisibility", "blindness", "night_vision", "hunger",
  "weakness", "poison", "wither", "health_boost", "absorption", "saturation", "levitation", "fatal_poison", "conduit_power",
  "slow_falling", "bad_omen", "village_hero", "darkness", "trial_omen", "wind_charged", "weaving", "oozing", "infested", "raid_omen",
]);
const VANILLA = {
  "minecraft:player": { hp: 20, fam: ["player", "mob"], head: 1.62 },
  "minecraft:zombie": { hp: 20, fam: ["zombie", "undead", "monster", "mob"], head: 1.62 },
  "minecraft:cow": { hp: 10, fam: ["cow", "mob"], head: 1.2 },
  "minecraft:wolf": { hp: 40, fam: ["wolf", "mob"], head: 0.7 },
  "minecraft:iron_golem": { hp: 100, fam: ["irongolem", "mob"], head: 2.4 },
  "minecraft:item": { hp: 5, fam: ["inanimate"], head: 0.2 },
  "minecraft:armor_stand": { hp: 6, fam: ["armor_stand", "inanimate", "mob"], head: 1.6 },
};
const DIM_IDS = ["minecraft:overworld", "minecraft:nether", "minecraft:the_end"];

const now = () => system.currentTick;
const vlen = (a) => Math.hypot(a.x, a.y, a.z);
const vdist = (a, b) => Math.hypot(a.x - b.x, a.y - b.y, a.z - b.z);
function compsOf(e) {
  const def = H.defs[e.typeId];
  if (!def) return {};
  const out = { ...def.comps };
  for (const g of e._groups ?? []) Object.assign(out, def.groups[g] ?? {});
  return out;
}
function bossHead(def, comps) {
  if (!def?.families.includes("truepiece_boss")) return undefined;
  const box = comps["minecraft:collision_box"];
  return box ? box.height * (comps["minecraft:scale"]?.value ?? 1) * 0.9 : undefined;
}
const finite = (v) => v && Number.isFinite(v.x) && Number.isFinite(v.y) && Number.isFinite(v.z);
let nid = 0;

const origWarn = console.warn;
console.warn = (...a) => {
  H.errors.push(a.join(" "));
  origWarn("WARN", ...a);
};

function fail(msg) {
  H.errors.push(msg);
  throw new Error(msg);
}

export class Ent {
  constructor(typeId, loc, dimId = "minecraft:overworld") {
    const v = VANILLA[typeId];
    const def = H.defs[typeId];
    if (!v && !def) fail(`unknown entity ${typeId}`);
    if (!finite(loc)) fail(`bad spawn location for ${typeId}`);
    this.id = String(-4294967295 - ++nid * 7);
    this.typeId = typeId;
    this._loc = { ...loc };
    this._dim = dimId;
    this._valid = true;
    this._props = {};
    this._eprops = {};
    for (const [k, p] of Object.entries(def?.props ?? {})) this._eprops[k] = p.default;
    this._families = def ? [...def.families] : [...v.fam];
    const hc = def?.comps["minecraft:health"];
    this._hp = hc?.value ?? v?.hp ?? 20;
    this._max = hc?.max ?? this._hp;
    this._effects = {};
    this._vel = { x: 0, y: 0, z: 0 };
    this._rot = { x: 0, y: 0 };
    this._view = { x: 0, y: 0, z: 1 };
    this._kb = [];
    this._dmg = [];
    this._events = [];
    this._cmds = [];
    this._anims = [];
    this._fire = 0;
    this._lastHurt = -99;
    this._lastDmg = 0;
    this._riders = [];
    this._ridingOn = undefined;
    this._groups = [];
    this._sneak = false;
    this._ground = true;
    this._water = false;
    this._peak = loc.y;
    this._sync();
    this._comps = {};
    if (def?.comps["minecraft:flying_speed"]) this._comps.flying = { value: def.comps["minecraft:flying_speed"].value };
    this.nameTag = "";
  }
  _alive(what) {
    if (!this._valid) throw new Error(`InvalidEntityError: ${what} on removed ${this.typeId}`);
  }
  _sync() {
    const def = H.defs[this.typeId];
    const c = compsOf(this);
    this._head = VANILLA[this.typeId]?.head ?? bossHead(def, c) ?? 0.9;
    this._physics = !def || (!!c["minecraft:physics"] && c["minecraft:physics"].has_gravity !== false);
    this._floats = c["minecraft:physics"]?.has_gravity === false;
  }
  get isValid() {
    return this._valid;
  }
  get location() {
    this._alive("location");
    return { ...this._loc };
  }
  get dimension() {
    this._alive("dimension");
    return H.dim(this._dim);
  }
  get isOnGround() {
    return this._ground;
  }
  get isInWater() {
    return this._water;
  }
  get isSneaking() {
    return this._sneak;
  }
  get isJumping() {
    return this._buttons?.Jump === "Pressed";
  }
  set isSneaking(v) {
    this._sneak = !!v;
  }
  get isFalling() {
    return !this._ground && this._vel.y < 0;
  }
  get isSwimming() {
    return false;
  }
  getComponent(name) {
    this._alive("getComponent");
    const n = name.startsWith("minecraft:") ? name : `minecraft:${name}`;
    const e = this;
    if (n === "minecraft:health") {
      return {
        get currentValue() {
          return e._hp;
        },
        get effectiveMax() {
          return e._max;
        },
        get defaultValue() {
          return e._max;
        },
        setCurrentValue(v) {
          __guard("setCurrentValue");
          e._hp = Math.max(0, Math.min(e._max, v));
          return true;
        },
        resetToMaxValue() {
          e._hp = e._max;
        },
      };
    }
    if (n === "minecraft:type_family") return { hasTypeFamily: (f) => e._families.includes(f), getTypeFamilies: () => [...e._families] };
    if (n === "minecraft:item" && e._item) return { itemStack: e._item };
    if (n === "minecraft:tameable" && (e.typeId === "minecraft:wolf" || e._tamedTo)) {
      return { isTamed: !!e._tamedTo, tamedToPlayerId: e._tamedTo };
    }
    if (n === "minecraft:riding") return e._ridingOn && e._ridingOn._valid ? { entityRidingOn: e._ridingOn } : undefined;
    if (n === "minecraft:rideable" && H.defs[e.typeId]?.comps["minecraft:rideable"]) {
      const ride = H.defs[e.typeId].comps["minecraft:rideable"];
      const seats = ride.seat_count ?? 1;
      return {
        seatCount: seats,
        controllingSeat: ride.controlling_seat ?? 0,
        crouchingSkipInteract: ride.crouching_skip_interact ?? true,
        addRider(r) {
          __guard("addRider");
          if (H.noRoom || e._riders.length >= seats || !r._families.some((f) => ride.family_types.includes(f))) return false;
          if (r._ridingOn) r._ridingOn._riders = r._ridingOn._riders.filter((o) => o !== r);
          r._ridingOn = e;
          e._riders.push(r);
          return true;
        },
        getRiders: () => e._riders.filter((r) => r._valid),
        ejectRider(r) {
          __guard("ejectRider");
          r._ridingOn = undefined;
          e._riders = e._riders.filter((o) => o !== r);
        },
        ejectRiders() {
          for (const r of e._riders) r._ridingOn = undefined;
          e._riders = [];
        },
      };
    }
    if (n === "minecraft:flying_speed" && e._comps.flying) return e._comps.flying;
    return undefined;
  }
  getDynamicProperty(k) {
    this._alive("getDynamicProperty");
    return this._props[k];
  }
  setDynamicProperty(k, v) {
    this._alive("setDynamicProperty");
    __checkValue(k, v);
    if (v === undefined) delete this._props[k];
    else this._props[k] = v;
  }
  getProperty(k) {
    this._alive("getProperty");
    const def = H.defs[this.typeId]?.props[k];
    if (!def) fail(`${this.typeId} has no property ${k}`);
    return this._eprops[k];
  }
  setProperty(k, v) {
    this._alive("setProperty");
    __guard("setProperty");
    const def = H.defs[this.typeId]?.props[k];
    if (!def) fail(`${this.typeId} has no property ${k}`);
    if (def.type === "bool" && typeof v !== "boolean") fail(`${k} needs a bool`);
    if (def.type === "int" && !(Number.isInteger(v) && v >= def.range[0] && v <= def.range[1])) fail(`${k}=${v} out of range`);
    if (def.type === "float" && !(typeof v === "number" && v >= def.range[0] && v <= def.range[1])) fail(`${k}=${v} out of range`);
    this._eprops[k] = v;
  }
  triggerEvent(x) {
    this._alive("triggerEvent");
    __guard("triggerEvent");
    if (H.defs[this.typeId] && !H.defs[this.typeId].events[x]) fail(`${this.typeId} has no event ${x}`);
    this._events.push(x);
    for (const [k, v] of Object.entries(H.defs[this.typeId]?.events[x]?.set_property ?? {})) this._eprops[k] = v;
    const ev = H.defs[this.typeId]?.events[x];
    if (!ev) return;
    for (const g of ev.remove?.component_groups ?? []) this._groups = this._groups.filter((n) => n !== g);
    for (const g of ev.add?.component_groups ?? []) {
      if (!H.defs[this.typeId].groups[g]) fail(`${this.typeId} has no component group ${g}`);
      if (!this._groups.includes(g)) this._groups.push(g);
    }
    this._sync();
  }
  addEffect(id, duration, o = {}) {
    this._alive("addEffect");
    __guard("addEffect");
    if (!EFFECTS.has(id)) fail(`unknown effect ${id}`);
    if (!Number.isInteger(duration) || duration < 1 || duration > 20000000) fail(`bad effect duration ${duration}`);
    const amp = o.amplifier ?? 0;
    if (!Number.isInteger(amp) || amp < 0 || amp > 255) fail(`bad amplifier ${amp}`);
    this._effects[id] = { amplifier: amp, until: now() + duration, showParticles: o.showParticles ?? true };
  }
  getEffect(id) {
    const x = this._effects[id];
    return x && x.until > now() ? { typeId: id, amplifier: x.amplifier, duration: x.until - now() } : undefined;
  }
  getEffects() {
    return Object.keys(this._effects).map((k) => this.getEffect(k)).filter(Boolean);
  }
  removeEffect(id) {
    this._alive("removeEffect");
    __guard("removeEffect");
    if (!EFFECTS.has(id)) fail(`unknown effect ${id}`);
    const had = !!this.getEffect(id);
    delete this._effects[id];
    return had;
  }
  setOnFire(seconds) {
    this._alive("setOnFire");
    __guard("setOnFire");
    this._fire = seconds;
    return true;
  }
  extinguishFire() {
    this._fire = 0;
    return true;
  }
  _immune(cause) {
    const t = H.defs[this.typeId]?.comps["minecraft:damage_sensor"]?.triggers ?? [];
    return [t].flat().some((x) => x.cause && x.cause.replace(/_([a-z])/g, (m, c) => c.toUpperCase()) === cause && x.deals_damage === "no");
  }
  setRotation(r) {
    this._alive("setRotation");
    __guard("setRotation");
    if (!Number.isFinite(r?.x) || !Number.isFinite(r?.y)) fail("bad rotation");
    this._rot = { x: r.x, y: r.y };
    const a = (r.x * Math.PI) / 180;
    const b = (r.y * Math.PI) / 180;
    this._view = { x: -Math.sin(b) * Math.cos(a), y: -Math.sin(a), z: Math.cos(b) * Math.cos(a) };
  }
  lookAt(l) {
    if (!finite(l)) fail("bad lookAt");
    const h = this.getHeadLocation();
    const d = vdist(l, h) || 1;
    const dir = { x: (l.x - h.x) / d, y: (l.y - h.y) / d, z: (l.z - h.z) / d };
    this.setRotation({ x: (-Math.asin(dir.y) * 180) / Math.PI, y: (Math.atan2(-dir.x, dir.z) * 180) / Math.PI });
  }
  applyDamage(amount, opts = {}) {
    this._alive("applyDamage");
    __guard("applyDamage");
    if (!(amount >= 0) || !Number.isFinite(amount)) fail(`bad damage ${amount}`);
    if (this._hp <= 0 || this._immune(opts.cause)) return false;
    const src = { cause: opts.cause ?? "none", damagingEntity: opts.damagingEntity };
    const ev = fireBefore("wb.entityHurt", { hurtEntity: this, damageSource: src, damage: amount, cancel: false });
    if (ev.cancel) return false;
    let a = ev.damage;
    const r = this.getEffect("resistance");
    if (r) a *= Math.max(0, 1 - 0.2 * (r.amplifier + 1));
    let applied = a;
    if (now() - this._lastHurt < 10) {
      if (a <= this._lastDmg) return false;
      applied = a - this._lastDmg;
      this._lastDmg = a;
    } else {
      this._lastHurt = now();
      this._lastDmg = a;
    }
    this._hp = Math.max(0, this._hp - applied);
    this._dmg.push({ amount, applied, by: opts.damagingEntity?.id, cause: src.cause, tick: now() });
    H.queue.push(["w.entityHurt", { hurtEntity: this, damageSource: src, damage: applied }]);
    if (this._hp <= 0) {
      H.queue.push(["w.entityDie", { deadEntity: this, damageSource: src }]);
      this._die();
    }
    return true;
  }
  _die() {
    this.remove();
  }
  applyKnockback(h, v) {
    this._alive("applyKnockback");
    __guard("applyKnockback");
    if (typeof h !== "object" || !Number.isFinite(h.x) || !Number.isFinite(h.z) || !Number.isFinite(v)) fail("applyKnockback takes ({x, z}, vertical)");
    this._kb.push({ x: h.x, z: h.z, v, tick: now() });
    this._vel = { x: h.x, y: v, z: h.z };
  }
  applyImpulse(i) {
    this._alive("applyImpulse");
    __guard("applyImpulse");
    if (!finite(i)) fail("bad impulse");
    this._vel = { x: this._vel.x + i.x, y: this._vel.y + i.y, z: this._vel.z + i.z };
  }
  getVelocity() {
    this._alive("getVelocity");
    return { ...this._vel };
  }
  clearVelocity() {
    this._vel = { x: 0, y: 0, z: 0 };
  }
  teleport(loc, o = {}) {
    this._alive("teleport");
    __guard("teleport");
    if (!finite(loc)) fail(`bad teleport for ${this.typeId}`);
    this._loc = { ...loc };
    if (o.rotation) {
      if (!Number.isFinite(o.rotation.x) || !Number.isFinite(o.rotation.y)) fail("bad rotation");
      this._rot = { ...o.rotation };
      const a = (o.rotation.x * Math.PI) / 180;
      const b = (o.rotation.y * Math.PI) / 180;
      this._view = { x: -Math.sin(b) * Math.cos(a), y: -Math.sin(a), z: Math.cos(b) * Math.cos(a) };
    }
    if (o.dimension) this._dim = o.dimension.id;
  }
  remove() {
    __guard("remove");
    if (!this._valid) throw new Error(`InvalidEntityError: remove on removed ${this.typeId}`);
    this._valid = false;
    for (const r of this._riders) r._ridingOn = undefined;
    this._riders = [];
    if (this._ridingOn) {
      this._ridingOn._riders = this._ridingOn._riders.filter((r) => r !== this);
      this._ridingOn = undefined;
    }
  }
  runCommand(c) {
    this._alive("runCommand");
    __guard("runCommand");
    this._cmds.push(c);
    H.cmds.push([this.id, c, now()]);
    return { successCount: 1 };
  }
  playAnimation(name, opts = {}) {
    this._alive("playAnimation");
    __guard("playAnimation");
    if (!H.animNames.has(name)) fail(`unknown animation ${name}`);
    for (const k of Object.keys(opts)) {
      if (!["blendOutTime", "controller", "nextState", "players", "stopExpression"].includes(k)) fail(`bad playAnimation option ${k}`);
    }
    if (opts.players !== undefined && !(Array.isArray(opts.players) && opts.players.every((o) => o instanceof PlayerEnt))) {
      fail("playAnimation players must be a list of players");
    }
    if (opts.stopExpression !== undefined && typeof opts.stopExpression !== "string") fail("bad stopExpression");
    this._anims.push([name, now()]);
    H.played.push([this.id, name, now(), opts.controller, opts.players?.map((o) => o.name), opts.stopExpression]);
  }
  getHeadLocation() {
    this._alive("getHeadLocation");
    return { x: this._loc.x, y: this._loc.y + this._head, z: this._loc.z };
  }
  getViewDirection() {
    this._alive("getViewDirection");
    return { ...this._view };
  }
  getRotation() {
    this._alive("getRotation");
    return { ...this._rot };
  }
  getEntitiesFromViewDirection(o = {}) {
    this._alive("getEntitiesFromViewDirection");
    const allowed = ["maxDistance", "type", "families", "excludeTypes", "excludeFamilies", "ignoreBlockCollision", "includeLiquidBlocks", "includePassableBlocks"];
    for (const k of Object.keys(o)) if (!allowed.includes(k)) fail(`bad raycast option ${k}`);
    const from = this.getHeadLocation();
    const d = this._view;
    const max = o.maxDistance ?? 64;
    const dim = H.dim(this._dim);
    const out = [];
    for (const e of H.entities) {
      if (e === this || !dim._match(e, o)) continue;
      const mid = { x: e._loc.x, y: e._loc.y + e._head * 0.6, z: e._loc.z };
      const rel = { x: mid.x - from.x, y: mid.y - from.y, z: mid.z - from.z };
      const along = rel.x * d.x + rel.y * d.y + rel.z * d.z;
      if (along < 0 || along > max) continue;
      const off = Math.hypot(rel.x - d.x * along, rel.y - d.y * along, rel.z - d.z * along);
      if (off <= Math.max(0.5, e._head * 0.6)) out.push({ entity: e, distance: along });
    }
    return out.sort((a, b) => a.distance - b.distance);
  }
  hasTag() {
    return false;
  }
}

class Container {
  constructor(size) {
    this.size = size;
    this._s = Array(size).fill(undefined);
  }
  _i(i) {
    if (!Number.isInteger(i) || i < 0 || i >= this.size) throw new Error(`slot ${i} out of range`);
  }
  getItem(i) {
    this._i(i);
    return this._s[i];
  }
  setItem(i, item) {
    this._i(i);
    __guard("setItem");
    this._s[i] = item;
  }
  addItem(item) {
    __guard("addItem");
    let left = item.amount;
    for (let i = 0; i < this.size && left > 0; i++) {
      const s = this._s[i];
      if (s && s.typeId === item.typeId && s.maxAmount > 1 && s.amount < s.maxAmount) {
        const k = Math.min(left, s.maxAmount - s.amount);
        s.amount += k;
        left -= k;
      }
    }
    for (let i = 0; i < this.size && left > 0; i++) {
      if (this._s[i]) continue;
      const c = item.clone();
      c.amount = Math.min(left, item.maxAmount);
      this._s[i] = c;
      left -= c.amount;
    }
    if (left <= 0) return undefined;
    const rest = item.clone();
    rest.amount = left;
    return rest;
  }
  firstEmptySlot() {
    const i = this._s.findIndex((s) => !s);
    return i < 0 ? undefined : i;
  }
  get emptySlotsCount() {
    return this._s.filter((s) => !s).length;
  }
}

const ARMOR_SLOT = { Head: "slot.armor.head", Chest: "slot.armor.chest", Legs: "slot.armor.legs", Feet: "slot.armor.feet" };

export class PlayerEnt extends Ent {
  constructor(name, loc) {
    super("minecraft:player", loc);
    this._name = name;
    this._mode = GameMode.Survival;
    this._msgs = [];
    this._bars = [];
    this._cds = {};
    this.selectedSlotIndex = 0;
    this.playerPermissionLevel = 1;
    this.commandPermissionLevel = 0;
    this._inv = new Container(36);
    this._equip = {};
    const self = this;
    this._hud = "shown";
    this._gone = new Set();
    this._titles = [];
    this._hudTitles = [];
    this._food = 20;
    this._sat = 5;
    this._armor = 0;
    this._perm = {};
    this._cam = [];
    this._music = [];
    this._heard = [];
    this._move = { x: 0, y: 0 };
    this._buttons = {};
    this._device = "KeyboardAndMouse";
    this.inputInfo = {
      getMovementVector() {
        return { ...self._move };
      },
      get lastInputModeUsed() {
        return self._device;
      },
      getButtonState(b) {
        if (!Object.values(InputButton).includes(b)) fail(`bad input button ${b}`);
        return self._buttons[b] ?? "Released";
      },
    };
    this.onScreenDisplay = {
      setActionBar(t) {
        __guard("setActionBar");
        self._bars.push(String(t));
      },
      setTitle(t, o) {
        __guard("setTitle");
        if (o !== undefined) {
          for (const k of ["fadeInDuration", "stayDuration", "fadeOutDuration"]) {
            if (!Number.isInteger(o[k]) || o[k] < 0) fail(`setTitle ${k} must be whole ticks, got ${o[k]}`);
          }
          for (const k of Object.keys(o)) {
            if (!["fadeInDuration", "stayDuration", "fadeOutDuration", "subtitle"].includes(k)) fail(`bad setTitle option ${k}`);
          }
        }
        if (String(t).startsWith("tphud")) {
          if (o !== undefined) fail("the HUD title must not change title times");
          if (!/^[\x20-\x7e]+$/.test(String(t))) fail(`the HUD title must be plain ASCII: ${t}`);
          self._hudTitles.push([String(t), now()]);
          return;
        }
        self._titles.push([String(t), now()]);
        self._bars.push(`TITLE ${t}`);
      },
      setHudVisibility(v, parts) {
        __guard("setHudVisibility");
        if (!Object.values(HudVisibility).includes(v)) fail(`bad hud visibility ${v}`);
        const all = Object.values(HudElement);
        if (parts !== undefined && !(Array.isArray(parts) && parts.length && parts.every((e) => all.includes(e)))) fail(`bad hud elements ${parts}`);
        for (const e of parts ?? all) v === HudVisibility.Hide ? self._gone.add(e) : self._gone.delete(e);
        if (!parts) self._hud = v === HudVisibility.Hide ? "hidden" : "shown";
      },
    };
    this.inputPermissions = {
      setPermissionCategory(c, on) {
        __guard("setPermissionCategory");
        if (!Object.values(InputPermissionCategory).includes(c)) fail(`bad input category ${c}`);
        if (typeof on !== "boolean") fail("input permission must be a boolean");
        self._perm[c] = on;
      },
      isPermissionCategoryEnabled(c) {
        return self._perm[c] !== false;
      },
    };
    const vec = (v, what) => {
      if (!finite(v)) fail(`bad camera ${what}`);
    };
    this.camera = {
      isValid: true,
      setCamera(preset, o = {}) {
        __guard("setCamera");
        if (preset === "truepiece:dragon_view") {
          if (H.noPresets) throw new Error("Invalid camera preset");
          if (!CAMERAS.has(preset)) fail(`unknown camera preset ${preset}`);
          self._cam.push({ t: now(), preset });
          return;
        }
        if (preset !== "minecraft:free") fail(`unexpected camera preset ${preset}`);
        vec(o.location, "location");
        vec(o.facingLocation, "facingLocation");
        if (o.easeOptions) {
          const e = o.easeOptions;
          if (!(e.easeTime > 0 && e.easeTime <= 60)) fail(`bad ease time ${e.easeTime}`);
          if (!Object.values(EasingType).includes(e.easeType)) fail(`bad ease type ${e.easeType}`);
        }
        self._cam.push({ t: now(), at: { ...o.location }, look: { ...o.facingLocation }, ease: o.easeOptions?.easeTime ?? 0 });
      },
      fade(o) {
        __guard("fade");
        const f = o?.fadeTime;
        for (const k of ["fadeInTime", "holdTime", "fadeOutTime"]) {
          if (!(f && f[k] >= 0 && f[k] <= 10)) fail(`bad fade ${k}`);
        }
        const c = o.fadeColor;
        for (const k of ["red", "green", "blue"]) if (!(c && c[k] >= 0 && c[k] <= 1)) fail(`bad fade colour ${k}`);
        self._cam.push({ t: now(), fade: { ...f } });
      },
      addShake(o) {
        __guard("addShake");
        if (!(o.duration > 0) || !(o.intensity > 0 && o.intensity <= 4)) fail(`bad shake ${JSON.stringify(o)}`);
        if (!Object.values(CameraShakeType).includes(o.type)) fail(`bad shake type ${o.type}`);
        self._cam.push({ t: now(), shake: o.intensity });
      },
      stopShaking() {},
      clear() {
        __guard("camera.clear");
        self._cam.push({ t: now(), clear: true });
      },
    };
  }
  get name() {
    this._alive("name");
    return this._name;
  }
  playSound(id, o = {}) {
    __guard("playSound");
    if (!SOUNDS.has(id)) fail(`unknown sound ${id}`);
    for (const k of Object.keys(o)) if (!["location", "pitch", "volume"].includes(k)) fail(`bad playSound option ${k}`);
    if (o.location && !finite(o.location)) fail(`bad sound location for ${id}`);
    this._heard.push([id, now()]);
  }
  playMusic(id, o = {}) {
    __guard("playMusic");
    if (!OWN_SOUNDS.has(id)) fail(`unknown music track ${id}`);
    for (const k of Object.keys(o)) if (!["fade", "loop", "volume"].includes(k)) fail(`bad playMusic option ${k}`);
    this._music.push([id, now()]);
  }
  stopMusic() {
    __guard("stopMusic");
    this._music.push(["stop", now()]);
  }
  _immune(cause) {
    return (this._mode === GameMode.Creative || this._mode === GameMode.Spectator) && cause !== "void";
  }
  _die() {
    this._dead = true;
  }
  getComponent(name) {
    const n = name.startsWith("minecraft:") ? name : `minecraft:${name}`;
    if (n === "minecraft:inventory") return { container: this._inv };
    if (n === "minecraft:player.hunger" || n === "minecraft:player.saturation") {
      const p = this;
      const key = n.endsWith("hunger") ? "_food" : "_sat";
      return {
        get currentValue() {
          return p[key];
        },
        effectiveMax: 20,
        effectiveMin: 0,
        defaultValue: key === "_food" ? 20 : 5,
        setCurrentValue(v) {
          __guard("setCurrentValue");
          p[key] = Math.max(0, Math.min(20, v));
          return true;
        },
      };
    }
    if (n === "minecraft:equippable") {
      const p = this;
      return {
        get totalArmor() {
          return p._armor;
        },
        totalToughness: 0,
        getEquipment(slot) {
          if (slot === "Mainhand") return p._inv.getItem(p.selectedSlotIndex);
          if (!(slot in ARMOR_SLOT) && slot !== "Offhand") throw new Error(`bad equipment slot ${slot}`);
          return p._equip[slot];
        },
        setEquipment(slot, item) {
          __guard("setEquipment");
          if (slot === "Mainhand") return p._inv.setItem(p.selectedSlotIndex, item);
          if (!(slot in ARMOR_SLOT) && slot !== "Offhand") throw new Error(`bad equipment slot ${slot}`);
          const w = item && H.items[item.typeId]?.wearable;
          if (item && ARMOR_SLOT[slot] && w && w !== ARMOR_SLOT[slot]) fail(`${item.typeId} can't be worn in ${slot}`);
          if (item) p._equip[slot] = item;
          else delete p._equip[slot];
          return true;
        },
      };
    }
    return super.getComponent(name);
  }
  sendMessage(m) {
    __guard("sendMessage");
    this._msgs.push(typeof m === "string" ? m : JSON.stringify(m));
  }
  getGameMode() {
    return this._mode;
  }
  setGameMode(m) {
    this._mode = m;
  }
  startItemCooldown(cat, ticks) {
    __guard("startItemCooldown");
    if (!H.cooldownCats.has(cat)) fail(`no item has cooldown category ${cat}`);
    this._cds[cat] = { ticks, at: now() };
  }
  getItemCooldown(cat) {
    const c = this._cds[cat];
    return c ? Math.max(0, c.at + c.ticks - now()) : 0;
  }
}

class Dim {
  spawnItem(stack, loc) {
    __guard("spawnItem");
    if (!stack?.typeId || !finite(loc)) fail("bad spawnItem");
    const e = new Ent("minecraft:item", loc, this.id);
    e._item = stack;
    H.entities.push(e);
    H.queue.push(["w.entitySpawn", { entity: e, cause: "Spawned" }]);
    return e;
  }
  constructor(id) {
    this.id = id;
  }
  _match(e, q) {
    if (!e._valid || e._dim !== this.id) return false;
    if (q.location && q.maxDistance !== undefined && vdist(e._loc, q.location) > q.maxDistance) return false;
    if (q.type && q.type !== e.typeId) return false;
    if (q.excludeTypes && q.excludeTypes.includes(e.typeId)) return false;
    if (q.families && !q.families.every((f) => e._families.includes(f))) return false;
    if (q.excludeFamilies && q.excludeFamilies.some((f) => e._families.includes(f))) return false;
    return true;
  }
  getEntities(q = {}) {
    return H.entities.filter((e) => this._match(e, q));
  }
  getPlayers(q = {}) {
    return H.players.filter((e) => this._match(e, q));
  }
  spawnEntity(id, loc, o = {}) {
    __guard("spawnEntity");
    const e = new Ent(id, loc, this.id);
    if (o.initialRotation !== undefined) {
      if (!Number.isFinite(o.initialRotation)) fail("bad initialRotation");
      e._rot = { x: 0, y: o.initialRotation };
    }
    if (o.spawnEvent) e.triggerEvent(o.spawnEvent);
    else if (H.defs[id]?.events["minecraft:entity_spawned"]) e.triggerEvent("minecraft:entity_spawned");
    H.entities.push(e);
    H.queue.push(["w.entitySpawn", { entity: e, cause: "Spawned" }]);
    return e;
  }
  spawnParticle(id, loc, vars) {
    const known = H.particleVars[id];
    if (!known) fail(`unknown particle ${id}`);
    if (!finite(loc)) fail(`bad particle location for ${id}`);
    for (const k of Object.keys(vars?.v ?? {})) {
      const name = k.replace(/^variable\./, "");
      if (!known.has(name)) fail(`particle ${id} never reads variable.${name}`);
    }
    H.particles.push({ id, l: { ...loc }, v: { ...(vars?.v ?? {}) }, t: now() });
  }
  runCommand(c) {
    __guard("Dimension.runCommand");
    H.cmds.push([this.id, c, now()]);
    const set = /^setblock (-?\d+) (-?\d+) (-?\d+) ([a-z_:]+)( destroy)?$/.exec(c);
    if (set) H.blocks.set(`${set[1]},${set[2]},${set[3]}`, set[4].includes(":") ? set[4] : `minecraft:${set[4]}`);
    return { successCount: 1 };
  }
  playSound(id, loc, o = {}) {
    if (!SOUNDS.has(id)) fail(`unknown sound ${id}`);
    if (!finite(loc)) fail(`bad sound location for ${id}`);
    H.sounds.push({ id, l: { ...loc }, ...o });
  }
  _block(x, y, z) {
    const k = `${x},${y},${z}`;
    const t = H.blocks.get(k) ?? (y < 64 ? "minecraft:stone" : "minecraft:air");
    return {
      typeId: t,
      location: { x, y, z },
      isAir: t === "minecraft:air",
      isLiquid: /water|lava/.test(t),
      isWaterlogged: false,
      dimension: this,
    };
  }
  getBlock(l) {
    if (!finite(l)) fail("bad block location");
    return this._block(Math.floor(l.x), Math.floor(l.y), Math.floor(l.z));
  }
  getBlockFromRay(from, dir, o = {}) {
    if (!finite(from) || !finite(dir)) fail("bad ray");
    const l = vlen(dir) || 1;
    const d = { x: dir.x / l, y: dir.y / l, z: dir.z / l };
    const max = o.maxDistance ?? 64;
    for (let s = 0; s <= max; s += 0.05) {
      const p = { x: from.x + d.x * s, y: from.y + d.y * s, z: from.z + d.z * s };
      const b = this.getBlock(p);
      if (b.isAir) continue;
      if (b.isLiquid && !o.includeLiquidBlocks) continue;
      return { block: b, face: "Up", faceLocation: { x: p.x - b.location.x, y: p.y - b.location.y, z: p.z - b.location.z } };
    }
    return undefined;
  }
}

H.dim = (id = "minecraft:overworld") => (DIM_IDS.includes(id) ? (H.dims[id] ||= new Dim(id)) : undefined);

export function setBlock(x, y, z, t) {
  H.blocks.set(`${x},${y},${z}`, t);
}

function solidAt(d, x, y, z) {
  const b = d._block(x, y, z);
  return !b.isAir && !b.isLiquid;
}

function floorBetween(e, fromY, toY) {
  const d = H.dim(e._dim);
  const x = Math.floor(e._loc.x);
  const z = Math.floor(e._loc.z);
  for (let k = Math.floor(fromY + 1e-6); k >= toY - 1e-6; k--) if (solidAt(d, x, k - 1, z)) return k;
  return undefined;
}

const PASSABLE = /vine|sign|torch|seagrass|kelp|bubble_column|light_block|reeds|coral$/;

function boxed(e, l) {
  const box = compsOf(e)["minecraft:collision_box"] ?? { width: 0.6, height: 1.8 };
  const d = H.dim(e._dim);
  const h = box.width / 2 - 1e-6;
  for (let x = Math.floor(l.x - h); x <= Math.floor(l.x + h); x++) {
    for (let y = Math.floor(l.y + 1e-6); y <= Math.floor(l.y + box.height - 1e-6); y++) {
      for (let z = Math.floor(l.z - h); z <= Math.floor(l.z + h); z++) if (solidAt(d, x, y, z) && !PASSABLE.test(d._block(x, y, z).typeId)) return true;
    }
  }
  return false;
}

function drift(e) {
  if (H.current && H.dim(e._dim).getBlock({ x: Math.floor(e._loc.x), y: Math.floor(e._loc.y), z: Math.floor(e._loc.z) }).isLiquid) {
    e._vel.x += H.current.x;
    e._vel.z += H.current.z;
  }
  if (H.becalmed || !(e._vel.x || e._vel.y || e._vel.z)) return;
  for (const k of ["y", "x", "z"]) {
    const next = { ...e._loc, [k]: e._loc[k] + e._vel[k] };
    if (boxed(e, next)) e._vel[k] = 0;
    else e._loc = next;
  }
  e._vel = { x: e._vel.x * 0.91, y: e._vel.y * 0.98, z: e._vel.z * 0.91 };
}

function seated(m, r) {
  const seats = H.defs[m.typeId]?.comps["minecraft:rideable"]?.seats ?? [];
  if (seats.length < 2) return { x: m._loc.x, y: m._loc.y + 1.15, z: m._loc.z };
  const [x, y, z] = seats[m._riders.indexOf(r)].position;
  const a = (m._rot.y * Math.PI) / 180;
  return { x: m._loc.x - Math.sin(a) * z + Math.cos(a) * x, y: m._loc.y + y - 0.35, z: m._loc.z + Math.cos(a) * z + Math.sin(a) * x };
}

function physics() {
  for (const e of H.entities) {
    if (!e._valid) continue;
    if (e._ridingOn) {
      if (!e._ridingOn._valid) e._ridingOn = undefined;
      else {
        e._loc = seated(e._ridingOn, e);
        e._ground = false;
        e._peak = e._loc.y;
        continue;
      }
    }
    if (e._floats) drift(e);
    if (!e._physics || e._dead) continue;
    if (!(e._vel.x || e._vel.y || e._vel.z || !e._ground)) continue;
    const fromY = e._loc.y;
    e._loc = { x: e._loc.x + e._vel.x, y: e._loc.y + e._vel.y, z: e._loc.z + e._vel.z };
    const g = e._vel.y <= 0 ? floorBetween(e, fromY, e._loc.y) : undefined;
    if (g !== undefined) {
      e._loc.y = g;
      const fell = e._peak - g;
      e._vel = { x: e._vel.x * 0.5, y: 0, z: e._vel.z * 0.5 };
      if (Math.abs(e._vel.x) < 0.01) e._vel.x = 0;
      if (Math.abs(e._vel.z) < 0.01) e._vel.z = 0;
      const was = e._ground;
      e._ground = true;
      e._peak = g;
      if (!was && fell > 3.5 && !e.getEffect("slow_falling") && e._hp > 0) {
        e.applyDamage(Math.floor(fell - 3), { cause: "fall" });
      }
    } else {
      e._ground = false;
      e._peak = Math.max(e._peak, e._loc.y);
      const slow = e.getEffect("slow_falling");
      e._vel = { x: e._vel.x * 0.91, y: slow && e._vel.y <= 0 ? Math.max(e._vel.y - 0.01, -0.06) : (e._vel.y - 0.08) * 0.98, z: e._vel.z * 0.91 };
    }
  }
}

function passes(name, opts, ev) {
  if (!opts) return true;
  if (name.endsWith("entityHurt")) {
    if (opts.allowedDamageCauses && !opts.allowedDamageCauses.includes(ev.damageSource.cause)) return false;
    const f = opts.entityFilter;
    const e = ev.hurtEntity;
    if (f?.type && f.type !== e.typeId) return false;
    if (f?.families && !f.families.every((x) => e._families.includes(x))) return false;
  }
  if (name.endsWith("playerButtonInput")) {
    if (opts.buttons && !opts.buttons.includes(ev.button)) return false;
    if (opts.state && opts.state !== ev.newButtonState) return false;
  }
  return true;
}

function call(name, s, ev) {
  try {
    s.f(ev);
  } catch (e) {
    H.errors.push(`${name}: ${e.stack ?? e}`);
    origWarn("ERROR in", name, e);
  }
}

export function fireBefore(name, ev) {
  const was = H.restricted;
  H.restricted = true;
  try {
    for (const s of __subs[name] ?? []) if (passes(name, s.opts, ev)) call(name, s, ev);
  } finally {
    H.restricted = was;
  }
  return ev;
}

export async function settle() {
  for (let i = 0; i < 6; i++) await new Promise((r) => setImmediate(r));
}

export async function flush() {
  for (let guard = 0; H.queue.length && guard < 10000; guard++) {
    const [n, ev] = H.queue.shift();
    for (const s of __subs[n] ?? []) if (passes(n, s.opts, ev)) call(n, s, ev);
  }
}

export async function fire(name, ev) {
  for (const s of __subs[name] ?? []) if (passes(name, s.opts, ev)) call(name, s, ev);
  await flush();
  await settle();
}

const charges = new Map();
function sample() {
  if (!lib) return;
  for (const p of H.players) {
    for (const id of Object.keys(lib.F.MOVES)) {
      const left = lib.F.cooldownLeft(p, id);
      if (left <= 0) continue;
      const key = `${p.id} ${id}`;
      if (charges.get(key)?.until !== now() + left) charges.set(key, { until: now() + left, ticks: left });
    }
  }
}

export function recharge(p, id) {
  sample();
  return charges.get(`${p.id} ${id}`)?.ticks;
}

export async function tick(n = 1) {
  for (let i = 0; i < n; i++) {
    sample();
    system.currentTick++;
    physics();
    for (const it of [...system._intervals]) {
      if ((system.currentTick - it.from) % it.per !== 0) continue;
      try {
        it.f();
      } catch (e) {
        H.errors.push(`interval: ${e.stack ?? e}`);
        origWarn("ERROR in interval", e);
      }
    }
    const due = system._timeouts.filter((t) => t.at <= system.currentTick);
    system._timeouts = system._timeouts.filter((t) => t.at > system.currentTick);
    for (const t of due) {
      try {
        t.f();
      } catch (e) {
        H.errors.push(`timeout: ${e.stack ?? e}`);
        origWarn("ERROR in timeout", e);
      }
    }
    await flush();
    await settle();
  }
}

export function mkPlayer(name, loc = { x: 0, y: 64, z: 0 }) {
  const p = new PlayerEnt(name, loc);
  H.players.push(p);
  H.entities.push(p);
  return p;
}

export function spawn(typeId, loc, dimId = "minecraft:overworld") {
  const e = new Ent(typeId, loc, dimId);
  H.entities.push(e);
  return e;
}

export function look(p, dir) {
  const l = vlen(dir) || 1;
  p._view = { x: dir.x / l, y: dir.y / l, z: dir.z / l };
  p._rot = { x: (-Math.asin(p._view.y) * 180) / Math.PI, y: (Math.atan2(-p._view.x, p._view.z) * 180) / Math.PI };
}

export function hold(p, typeId, slot = p.selectedSlotIndex) {
  p._inv.setItem(slot, new ItemStack(typeId, 1));
  p.selectedSlotIndex = slot;
}

export async function use(p, typeId) {
  const stack = new ItemStack(typeId, 1);
  const cat = H.items[typeId]?.cooldown;
  if (cat && p.getItemCooldown(cat) > 0) return "cooling";
  const ev = fireBefore("wb.itemUse", { source: p, itemStack: stack, cancel: false });
  if (ev.cancel) {
    await flush();
    await settle();
    return "cancelled";
  }
  await fire("w.itemUse", { source: p, itemStack: stack });
  return "used";
}

export async function eat(p, typeId) {
  const r = await use(p, typeId);
  if (r !== "used") return r;
  for (let i = 0; i < p._inv.size; i++) {
    const s = p._inv.getItem(i);
    if (s?.typeId === typeId) {
      if (s.amount > 1) s.amount--;
      else p._inv.setItem(i, undefined);
      break;
    }
  }
  await fire("w.itemCompleteUse", { source: p, itemStack: new ItemStack(typeId, 1), useDuration: 0 });
  return "eaten";
}

export async function press(p, button = "Jump", state = "Pressed") {
  p._buttons[button] = state;
  await fire("w.playerButtonInput", { player: p, button, newButtonState: state });
}

export function steer(p, forward = 0, left = 0) {
  p._move = { x: left, y: forward };
}

export async function board(p, e) {
  if (!e.getComponent("minecraft:rideable").addRider(p)) return false;
  await tick(1);
  return true;
}

export async function hit(p, e) {
  await fire("w.playerSwingStart", { player: p, swingSource: "Attack", heldItemStack: p._inv.getItem(p.selectedSlotIndex) });
  await fire("w.entityHitEntity", { damagingEntity: p, hitEntity: e });
}

export async function dismount(p) {
  const m = p._ridingOn;
  if (!m) return;
  m._riders = m._riders.filter((r) => r !== p);
  p._ridingOn = undefined;
  const exit = H.defs[m.typeId]?.comps["minecraft:rideable"]?.on_rider_exit_event;
  if (exit && m._valid) m.triggerEvent(exit);
  await flush();
}

export async function kill(e, by) {
  e._lastHurt = -99;
  e.applyDamage(100000, by ? { cause: "entityAttack", damagingEntity: by } : { cause: "override" });
  await flush();
  await settle();
}

export async function respawn(p) {
  p._dead = false;
  p._hp = p._max;
  p._effects = {};
  await fire("w.playerSpawn", { player: p, initialSpawn: false });
}

export async function join(p) {
  await fire("w.playerSpawn", { player: p, initialSpawn: true });
}

export async function startup() {
  const reg = { enums: {}, commands: {} };
  const registry = {
    registerEnum(name, values) {
      if (!/^[a-z0-9_]+:[a-z0-9_]+$/.test(name)) fail(`bad enum name ${name}`);
      if (!values.length) fail(`enum ${name} is empty`);
      reg.enums[name] = values;
    },
    registerCommand(def, cb) {
      if (!/^[a-z0-9_]+:[a-z0-9_]+$/.test(def.name)) fail(`bad command name ${def.name}`);
      if (reg.commands[def.name]) fail(`command ${def.name} registered twice`);
      for (const p of [...(def.mandatoryParameters ?? []), ...(def.optionalParameters ?? [])]) {
        if (p.type === "Enum" && !reg.enums[p.name]) fail(`command ${def.name} uses unregistered enum ${p.name}`);
      }
      reg.commands[def.name] = { def, cb };
    },
  };
  await fire("sb.startup", { customCommandRegistry: registry });
  return reg;
}

export async function command(reg, name, source, ...args) {
  const c = reg.commands[name];
  if (!c) fail(`no command ${name}`);
  const level = source?.commandPermissionLevel ?? 4;
  if ((c.def.permissionLevel ?? 0) > level) return { status: 1, message: "permission denied" };
  H.restricted = true;
  let r;
  try {
    r = c.cb({ sourceEntity: source, initiator: undefined, sourceType: "Entity" }, ...args);
  } finally {
    H.restricted = false;
  }
  await tick(2);
  return r;
}

export function answer(reply, player) {
  answers.push({ reply, player });
}

export const bare = (t) => String(t ?? "").replace(/§./g, "").replace(/ +(?=\n|$)/g, "");
const still = (b) => /\/book\/fix\/(plate_|fact_|bar_|none$)/.test(b.icon ?? "");
export const buttonsOf = (form) => form.buttons.map((b, i) => ({ i, text: bare(b.text), raw: b.text, icon: b.icon })).filter((b) => !still(b));
export const factsOf = (form) => Object.fromEntries(form.buttons.filter((b) => /\/book\/fix\/fact_/.test(b.icon ?? "")).map((b) => bare(b.text).split("\n")));

export function choose(re, player) {
  answers.push({
    player,
    reply: (form) => {
      const b = buttonsOf(form).find((x) => re.test(x.text));
      if (!b) fail(`no button ${re} on "${bare(form._title)}": ${buttonsOf(form).map((x) => x.text.split("\n")[0]).join(" | ")}`);
      return { selection: b.i };
    },
  });
}

export function fill(values, player) {
  answers.push({ player, reply: (form) => ({ formValues: typeof values === "function" ? values(form) : values }) });
}

export const lastForm = (name, title) => [...shown].reverse().find((s) => s.player === name && (!title || title.test(bare(s.form._title))))?.form;

export function iconsExist() {
  const bad = [];
  for (const s of shown) {
    for (const b of s.form.buttons) {
      if (b.icon && !existsSync(pjoin(RP, `${b.icon}.png`))) bad.push(b.icon);
    }
  }
  return [...new Set(bad)];
}

export { answers, shown };

export const items = (p) => p._inv._s.map((s, i) => (s ? `${i}:${s.typeId.replace("truepiece:", "")}` : null)).filter(Boolean);
export const slotOf = (p, id) => p._inv._s.findIndex((s) => s?.typeId === `truepiece:${id}`);
export const powerSlot = (p) => p._inv._s.findIndex((s) => s?.typeId.startsWith("truepiece:power_"));

const keysOf = (p) => {
  const fid = lib.F.fruitOf(p);
  const form = lib.F.formOf(p);
  const power = fid && p._inv._s.filter((s) => s?.typeId === `truepiece:power_${fid}`).length === 1;
  const swords = form ? [] : Object.keys(lib.B.SWORDS).filter((sid) => slotOf(p, sid) >= 0);
  return [...(power ? [`${fid}:${form}`] : []), ...swords.map((sid) => `${sid}:`)];
};

export const offers = (p, id) => {
  const m = lib.F.MOVES[id];
  return !!m && keysOf(p).some((k) => lib.D.MENUS[k]?.skills.includes(id)) && (!m.fruit || lib.F.levelOf(p) >= m.lv);
};

export function pick(p, id) {
  const m = lib.F.MOVES[id];
  const slot = m.sword ? slotOf(p, m.sword) : powerSlot(p);
  if (slot < 0) fail(`${p.name} holds nothing to use ${id} with`);
  p.selectedSlotIndex = slot;
  return lib.M.pickSkill(p, id);
}

export async function useSkill(p, id) {
  if (!pick(p, id)) return "locked";
  return use(p, p._inv.getItem(p.selectedSlotIndex).typeId);
}

export async function crouch(p, ticks = 4) {
  p._sneak = true;
  await press(p, "Sneak", "Pressed");
  await tick(ticks);
  p._sneak = false;
  await press(p, "Sneak", "Released");
  await tick(4);
}

export const hp = (e) => Math.round(e._hp * 100) / 100;
export const dmgFrom = (e, p) => e._dmg.filter((d) => d.by === p.id).reduce((a, d) => a + d.applied, 0);
export const lastBar = (p) => p._bars[p._bars.length - 1] ?? "";
export const msgs = (p) => p._msgs.join("\n");

let fails = 0;
export function check(label, cond, extra = "") {
  if (cond) console.log("ok  ", label);
  else {
    fails++;
    console.log("FAIL", label, typeof extra === "string" ? extra : JSON.stringify(extra));
  }
}

export function done() {
  check("no script errors or warnings", H.errors.length === 0, H.errors.slice(0, 5).join("\n"));
  console.log(fails ? `${fails} FAILED` : "ALL OK");
  process.exitCode = fails ? 1 : 0;
}

export async function boot() {
  __wprops["tp:set_energy_cost"] = 0;
  __wprops["tp:set_level_xp"] = 0;
  await import("./main.mjs");
  lib = {
    F: await import("./fruits.mjs"),
    B: await import("./swords.mjs"),
    D: await import("./skill_data.mjs"),
    M: await import("./skill_menu.mjs"),
  };
  return startup();
}

export function resetWorld() {
  for (const k of Object.keys(__wprops)) delete __wprops[k];
}

export { system, world };

let hudUi;
const SLICE = "'%\\.(\\d+)s' \\* \\(#preserved_text - \\('%\\.(\\d+)s' \\* #preserved_text\\)\\)";
const ASKS = new RegExp(`^\\(\\(${SLICE}\\) = '([a-z]+)'\\)$`);
const TELLS = new RegExp(`^\\(\\(#tp_lead \\+ \\(${SLICE}\\)\\) - '~'\\)$`);

export function hudFile() {
  hudUi ??= readJson(pjoin(RP, "ui", "truepiece_hud.json"));
  return hudUi;
}

export function paint(line, panel) {
  const out = [];
  const read = (c) => {
    const v = { visible: true, text: "" };
    for (const b of c.bindings ?? []) {
      const ask = ASKS.exec(b.source_property_name);
      const tell = TELLS.exec(b.source_property_name);
      if (b.target_property_name === "#visible" && ask) v.visible = line.substr(Number(ask[2]), Number(ask[1])) === ask[3];
      else if (b.target_property_name === "#text" && tell) v.text = line.substr(Number(tell[2]), Number(tell[1])).split("~").join("");
      else fail(`a binding the game may not follow: ${JSON.stringify(b)}`);
    }
    return v;
  };
  const visit = (name, c, x, y) => {
    const v = read(c);
    if (!v.visible) return false;
    const [w, h] = c.size;
    if (c.type === "image" || v.text) out.push({ name, texture: (c.texture ?? "").replace("textures/ui/truepiece/", ""), text: v.text, x, y, w, h, color: c.color });
    let at = 0;
    for (const entry of c.controls ?? []) {
      const [key, kid] = Object.entries(entry)[0];
      if (key.includes("@")) continue;
      const [ox, oy] = kid.offset ?? [0, 0];
      const place = c.type !== "stack_panel" ? [x + ox, y + oy] : c.orientation === "horizontal" ? [x + at, y] : [x, y + at];
      if (visit(key, kid, ...place) && c.type === "stack_panel") at += kid.size[c.orientation === "horizontal" ? 0 : 1];
    }
    return true;
  };
  visit(panel, hudFile()[panel], 0, 0);
  return out;
}

let bookUi;
const ASK = "(#[a-z_]+) - ('[^']*'|\\$[a-z_]+)";
const LACKS = new RegExp(`^\\(\\(${ASK}\\) = \\1\\)$`);
const HAS = new RegExp(`^\\(not \\(\\(${ASK}\\) = \\1\\)\\)$`);
const FIRST = /^\('%\.(\d+)s' \* (#[a-z_]+)\)$/;
const REST = /^\((#[a-z_]+) - \('%\.(\d+)s' \* \1\)\)$/;
const PARENTS = ["common.button", "common.scrolling_panel", "server_form.custom_form_panel", "common_dialogs.main_panel_no_buttons"];

export function bookFile() {
  bookUi ??= readJson(pjoin(RP, "ui", "truepiece_book.json"));
  return bookUi;
}

export function bindings(c, form, index, held) {
  const props = {};
  const from = { "#title_text": form._title, "#form_text": form._body ?? "", "#form_button_contents": form.buttons.length };
  const it = form.buttons[index];
  const lists = it && { "#form_button_text": it.text, "#form_button_texture": it.icon ?? "", "#form_button_texture_file_system": "InPack" };
  const word = (w) => (w.startsWith("$") ? c[w] : w.slice(1, -1));
  const cut = (text, n) => Buffer.from(String(text)).subarray(0, n).toString();
  const answer = (e) => {
    let m = LACKS.exec(e);
    if (m) return !props[m[1]].includes(word(m[2]));
    if ((m = HAS.exec(e))) return props[m[1]].includes(word(m[2]));
    const text = (m = FIRST.exec(e)) ? cut(props[m[2]], Number(m[1])) : (m = REST.exec(e)) ? props[m[1]].split(cut(props[m[1]], Number(m[2]))).join("") : fail(`a binding the game may not follow: ${e}`);
    return /^\d/.test(text) ? fail(`the game would read this as a number: ${text}`) : text;
  };
  for (const b of [...(c.bindings ?? []), ...(c.$button_bindings ?? [])]) {
    if (b.binding_type === "view") props[b.target_property_name] = answer(b.source_property_name);
    else if (b.binding_collection_name && (b.binding_collection_name !== held || !it)) fail(`${b.binding_name ?? b.binding_type} outside its list`);
    else if (b.binding_type !== "collection_details") {
      const value = (b.binding_type === "collection" ? lists : from)?.[b.binding_name];
      if (value === undefined) fail(`no such binding: ${b.binding_name}`);
      props[b.binding_name_override ?? b.binding_name] = value;
    }
  }
  return props;
}

export function leaf(form) {
  const ui = bookFile();
  const full = Object.fromEntries(Object.keys(ui).map((k) => [k.split("@")[0], k]));
  const out = [];
  const spec = (key, body) => {
    const base = key.split("@")[1];
    if (!base) return body;
    if (PARENTS.includes(base)) return { type: base, ...body };
    const up = full[base.replace("truepiece_book.", "")];
    return up ? { ...spec(up, ui[up]), ...body } : fail(`no such control: ${base}`);
  };
  const visit = (key, body, index, held) => {
    const c = spec(key, body);
    const at = c.collection_index ?? index;
    const props = bindings(c, form, at, held);
    if (props["#visible"] === false) return;
    const name = key.split("@")[0];
    const list = c.collection_name ?? held;
    if (c.type === "label") out.push({ name, index: at, text: c.text.startsWith("#") ? (props[c.text] ?? { "#title_text": form._title, "#form_text": form._body }[c.text]) : c.text, size: c.size, scale: c.font_scale_factor, lines: c.max_size ? Math.max(1, Math.round(c.max_size[1] / (10 * c.font_scale_factor + (c.line_padding ?? 0)))) : 99 });
    if (c.type === "image") out.push({ name, index: at, texture: props["#texture"] ?? c.texture });
    if (c.type === "custom" || c.type === "server_form.custom_form_panel") out.push({ name });
    const kids = (c.controls ?? []).flatMap((e) => Object.entries(e)).filter(([k]) => c.type !== "common.button" || (k !== "hover" && k !== "pressed"));
    if (c.type === "common.scrolling_panel") kids.push([`content@${c.$scrolling_content}`, {}]);
    for (const [k, b] of kids) visit(k, b, at, list);
    if (c.factory) form.buttons.forEach((_, i) => visit(`item${c.factory.control_ids.button}`, {}, i, list));
  };
  const root = form.kind === "modal" ? "desk" : "screen";
  visit(root, ui[root]);
  return out;
}

const EMS = { 22: "'", 26: " ijl", 27: "!,.:;J·", 28: "`", 30: "()", 32: "-", 33: "[]", 34: "If", 36: "t", 37: "/\\", 38: "{}", 41: "\"r", 43: "?", 44: "_", 47: "z", 48: "cs", 51: "vy", 52: "FL", 53: "kx", 55: "*S|",
  56: "ETaeé", 59: "X", 60: "PVoō", 62: "KRbdghnpquūñ", 63: "C", 64: "A", 65: "#B", 73: "&DGUŪ", 74: "H", 76: "N", 78: "OQŌ", 79: "w", 83: "%", 90: "@", 91: "M", 93: "W", 94: "m" };
const WIDE = Object.fromEntries(Object.entries(EMS).flatMap(([w, t]) => [...t].map((ch) => [ch, w / 100])));

export function textWidth(text, scale = 1) {
  let w = 0;
  let bold = false;
  for (let i = 0; i < text.length; i++) {
    if (text[i] === "§") {
      i++;
      if (text[i] === "l") bold = true;
      if (text[i] === "r") bold = false;
    } else w += (WIDE[text[i]] ?? 0.57) + (bold ? 0.06 : 0);
  }
  return w * 8.4 * scale;
}
