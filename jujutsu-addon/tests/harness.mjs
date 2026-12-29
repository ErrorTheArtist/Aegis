import fs from "node:fs";
import path from "node:path";
import { EasingType, InputPermissionCategory, ItemStack, __subs, system, world } from "@minecraft/server";

const ROOT = process.env.JJ_ROOT;
const read = (...p) => JSON.parse(fs.readFileSync(path.join(ROOT, ...p), "utf8"));
const walk = (d) => fs.readdirSync(d, { withFileTypes: true }).flatMap((f) => (f.isDirectory() ? walk(path.join(d, f.name)) : [path.join(d, f.name)]));

export const TYPES = {};
for (const f of walk(path.join(ROOT, "behavior_pack/entities"))) {
  const e = JSON.parse(fs.readFileSync(f, "utf8"))["minecraft:entity"];
  TYPES[e.description.identifier] = e;
}
export const PARTICLES = {};
for (const f of walk(path.join(ROOT, "resource_pack/particles"))) {
  const text = fs.readFileSync(f, "utf8");
  const id = JSON.parse(text).particle_effect.description.identifier;
  PARTICLES[id] = new Set([...text.matchAll(/\bvariable\.([a-z_0-9]+)/g)].map((m) => m[1]));
}
export const SOUNDS = new Set(Object.keys(read("resource_pack/sounds/sound_definitions.json").sound_definitions));
const FOGS = new Set(fs.readdirSync(path.join(ROOT, "resource_pack/fogs")).map((f) => read("resource_pack/fogs", f)["minecraft:fog_settings"].description.identifier));

const ITEMS = new Set(walk(path.join(ROOT, "behavior_pack")).filter((f) => f.includes(`${path.sep}items${path.sep}`)).map((f) => JSON.parse(fs.readFileSync(f, "utf8"))["minecraft:item"].description.identifier));
const CATEGORIES = new Set(walk(path.join(ROOT, "behavior_pack/items")).map((f) => JSON.parse(fs.readFileSync(f, "utf8"))["minecraft:item"].components["minecraft:cooldown"]?.category));
export const POSES = { ...read("resource_pack/animations/player.animation.json").animations, ...read("resource_pack/animations/player_path.animation.json").animations, ...read("resource_pack/animations/player_limitless.animation.json").animations };
const EFFECTS = new Set(["night_vision", "speed", "poison", "wither", "absorption", "hunger", "slowness", "weakness", "mining_fatigue"]);
const VANILLA_SOUNDS = new Set(["item.book.page_turn", "ui.cartography_table.take_result"]);

export const T = [];
export const errors = [];
let failed = 0;
let passed = 0;
export function ok(test, text) {
  if (test) passed++;
  else {
    failed++;
    console.log(`FAIL ${text}`);
  }
}
export function done() {
  for (const e of errors) console.log(`Error ${e}`);
  console.log(`${passed} checks`);
  console.log(failed || errors.length ? "FAILED" : "ALL OK");
}
console.warn = (m) => errors.push(String(m));

const H = (globalThis.H = { entities: [], dims: {}, difficulty: "Normal", floor: 64, block: "minecraft:grass_block", solids: [], trace: undefined, sounds: [], particles: [], bars: [], items: ITEMS, time: 6000, clans: false });
let ids = 1;
const fire = (n, ev) => {
  for (const { f } of __subs[n] ?? []) f(ev);
};

const blockAt = (dim, x, y, z) => dim.cells.get(`${x},${y},${z}`) ?? solidAt(x + 0.5, y + 0.5, z + 0.5, dim) ?? "minecraft:air";
const LOOSE = ["minecraft:air", "minecraft:light_block_15"];

const solidAt = (x, y, z, dim = undefined) => {
  for (const d of dim ? [dim] : Object.values(H.dims)) {
    const cell = d.cells.size && d.cells.get(`${Math.floor(x)},${Math.floor(y)},${Math.floor(z)}`);
    if (cell && !LOOSE.includes(cell)) return cell;
  }
  for (const s of H.solids) if (x >= s.a[0] && x < s.b[0] && y >= s.a[1] && y < s.b[1] && z >= s.a[2] && z < s.b[2]) return s.type ?? "minecraft:stone";
  if (y < H.floor && y >= H.floor - 60) return H.block;
  return undefined;
};

function ray(from, dir, far) {
  let cell = [Math.floor(from.x), Math.floor(from.y), Math.floor(from.z)];
  const o = [from.x, from.y, from.z];
  const d = [dir.x, dir.y, dir.z];
  const n = Math.hypot(...d);
  for (let i = 0; i < 3; i++) d[i] /= n;
  const step = d.map(Math.sign);
  const next = d.map((v, i) => (v ? ((v > 0 ? cell[i] + 1 : cell[i]) - o[i]) / v : Infinity));
  const gap = d.map((v) => (v ? Math.abs(1 / v) : Infinity));
  let t = 0;
  for (let k = 0; k < 400 && t <= far; k++) {
    const type = solidAt(cell[0] + 0.5, cell[1] + 0.5, cell[2] + 0.5);
    if (type) {
      const at = o.map((v, i) => v + d[i] * t);
      const loc = { x: cell[0], y: cell[1], z: cell[2] };
      return { block: { location: loc, typeId: type }, faceLocation: { x: at[0] - loc.x, y: at[1] - loc.y, z: at[2] - loc.z } };
    }
    const i = next.indexOf(Math.min(...next));
    t = next[i];
    next[i] += gap[i];
    cell[i] += step[i];
  }
  return undefined;
}

const picks = (f, id) => (f.includeTypes ? f.includeTypes.includes(id) : true) && !f.excludeTypes?.includes(id);

class Dim {
  constructor(id) {
    this.id = `minecraft:${id}`;
    this.heightRange = { overworld: { min: -64, max: 320 }, nether: { min: 0, max: 128 } }[id] ?? { min: 0, max: 256 };
    this.cells = new Map();
  }
  sweep(v, seen) {
    const lo = ["x", "y", "z"].map((k) => Math.min(v.from[k], v.to[k]));
    const hi = ["x", "y", "z"].map((k) => Math.max(v.from[k], v.to[k]));
    if (lo.reduce((a, n, i) => a * (hi[i] - n + 1), 1) > 32768) throw new Error("the volume is too big");
    if (lo[1] < this.heightRange.min || hi[1] >= this.heightRange.max) throw new Error("LocationOutOfWorldBoundariesError");
    if (H.unloaded) throw new Error("UnloadedChunksError");
    for (let x = lo[0]; x <= hi[0]; x++) for (let y = lo[1]; y <= hi[1]; y++) for (let z = lo[2]; z <= hi[2]; z++) if (seen(x, y, z, blockAt(this, x, y, z))) return true;
    return false;
  }
  containsBlock(v, f, loose = false) {
    if (loose && H.unloaded) return false;
    return this.sweep(v, (x, y, z, id) => picks(f, id));
  }
  fillBlocks(v, type, o = {}) {
    if (!["minecraft:air", "minecraft:barrier", "minecraft:light_block_15"].includes(type)) throw new Error(`unknown block ${type}`);
    this.sweep(v, (x, y, z, id) => {
      if (!picks(o.blockFilter ?? {}, id)) return;
      if (type === "minecraft:air") this.cells.delete(`${x},${y},${z}`);
      else this.cells.set(`${x},${y},${z}`, type);
    });
    H.fills = (H.fills ?? 0) + 1;
  }
  getBlock({ x, y, z }) {
    if (y < this.heightRange.min || y >= this.heightRange.max) throw new Error("LocationOutOfWorldBoundariesError");
    const typeId = blockAt(this, x, y, z);
    return { typeId, isAir: typeId === "minecraft:air" };
  }
  getBlockFromRay(from, dir, o = {}) {
    if (![from.x, from.y, from.z, dir.x, dir.y, dir.z].every(Number.isFinite)) throw new Error("bad ray");
    return ray(from, dir, o.maxDistance ?? 100);
  }
  getEntities(o = {}) {
    return H.entities.filter((e) => e.isValid && e.dimension === this && e.matches(o));
  }
  getPlayers(o = {}) {
    return this.getEntities(o).filter((e) => e.typeId === "minecraft:player");
  }
  spawnEntity(id, at, o = {}) {
    if (!TYPES[id] && !id.startsWith("minecraft:")) throw new Error(`unknown entity ${id}`);
    if (o.initialRotation !== undefined && typeof o.initialRotation !== "number") throw new Error("bad initialRotation");
    return spawn(id, at, this, o);
  }
  spawnParticle(id, at, map) {
    if (![at.x, at.y, at.z].every(Number.isFinite)) errors.push(`particle ${id} at ${JSON.stringify(at)}`);
    const want = PARTICLES[id];
    if (!want) errors.push(`unknown particle ${id}`);
    else {
      for (const k of want) if (!(k in map.v)) errors.push(`${id} lacks variable.${k}`);
      for (const k of Object.keys(map.v)) if (!want.has(k)) errors.push(`${id} doesn't read variable.${k}`);
    }
    H.particles.push({ id, tick: system.currentTick });
    H.trace?.now.particles.push({ id: id.split(":")[1], at: [at.x, at.y, at.z], v: { ...map.v } });
  }
  playSound(id, at, o) {
    if (!SOUNDS.has(id)) errors.push(`unknown sound ${id}`);
    H.sounds.push(id);
  }
}
for (const d of ["overworld", "nether", "the_end"]) H.dims[d] = new Dim(d);

const BOX = {
  "minecraft:iron_golem": [1.4, 2.9], "minecraft:player": [0.6, 1.8], "minecraft:zombie": [0.6, 1.9], "minecraft:wolf": [0.6, 0.8], "minecraft:cow": [0.9, 1.3], "minecraft:item": [0.25, 0.25], "minecraft:arrow": [0.25, 0.25], "minecraft:small_fireball": [0.3, 0.3] };
const FAMILY = {
  "minecraft:iron_golem": ["irongolem", "mob"], "minecraft:player": ["player"], "minecraft:zombie": ["zombie", "undead", "monster", "mob"], "minecraft:wolf": ["wolf", "mob"], "minecraft:cow": ["cow", "mob"], "minecraft:item": ["item"], "minecraft:arrow": ["arrow"], "minecraft:small_fireball": ["fireball"] };

export class Entity {
  constructor(id, at, dim) {
    this.typeId = id;
    this.id = String(-1000 - ids++);
    this.location = { ...at };
    this.dimension = dim;
    this.isValid = true;
    this.rot = { x: 0, y: 0 };
    this.vel = { x: 0, y: 0, z: 0 };
    this.born = system.currentTick;
    this.props = {};
    this.groups = new Set();
    this.dyn = {};
    this.tags = new Set();
    this.effects = {};
    this.def = TYPES[id];
    for (const [k, p] of Object.entries(this.def?.description.properties ?? {})) this.props[k] = p.default;
    const max = id === "minecraft:player" ? 20 : (this.def?.components["minecraft:health"].max ?? 20);
    this.hp = max;
    this.max = max;
    this.box = this.def ? [this.def.components["minecraft:collision_box"].width, this.def.components["minecraft:collision_box"].height] : BOX[id];
    this.families = this.def?.components["minecraft:type_family"].family ?? FAMILY[id];
    this.hurtLog = [];
    this.fogs = [];
    this.nameTag = "";
    const room = this.def?.components["minecraft:inventory"]?.inventory_size;
    if (room) this.slots = Array(room).fill(undefined);
    this.fogSettings = {
      push: (f, tag) => {
        if (!FOGS.has(f)) errors.push(`unknown fog ${f}`);
        this.fogs.push([f, tag]);
      },
      remove: (tag) => {
        this.fogs = this.fogs.filter((f) => f[1] !== tag);
      },
    };
    this.camera = {
      addShake: (o) => {
        if (!(o.intensity > 0 && o.intensity <= 4 && o.duration > 0)) errors.push(`bad shake ${JSON.stringify(o)}`);
        this.shaken = (this.shaken ?? 0) + 1;
      },
      setCamera: (id, o) => {
        this.check();
        if (id !== "minecraft:free") errors.push(`unknown camera ${id}`);
        const points = [o.location, o.facingLocation];
        if (!points.every((v) => v && [v.x, v.y, v.z].every(Number.isFinite))) errors.push(`bad camera ${JSON.stringify(o)}`);
        const e = o.easeOptions;
        if (e && !(e.easeTime > 0 && e.easeType in EasingType)) errors.push(`bad ease ${JSON.stringify(e)}`);
        const from = e && this.lens ? sight(this) : points;
        this.lens = { from, to: points, tick: system.currentTick, secs: e?.easeTime ?? 0, ease: e?.easeType };
        if (this.lensTick === system.currentTick) errors.push("two camera commands in one tick");
        this.lensTick = system.currentTick;
        this.lenses = [...(this.lenses ?? []), points];
      },
      clear: () => {
        this.lens = undefined;
      },
      fade: ({ fadeColor: c, fadeTime: t }) => {
        if (![c.red, c.green, c.blue].every((v) => v >= 0 && v <= 1) || ![t.fadeInTime, t.holdTime, t.fadeOutTime].every((v) => v >= 0 && v <= 10)) errors.push("bad fade");
        this.faded = { tick: system.currentTick, into: t.fadeInTime, hold: t.fadeInTime + t.holdTime, out: t.fadeOutTime, rgb: [c.red, c.green, c.blue] };
      },
    };
    this.locked = new Set();
    this.inputPermissions = {
      setPermissionCategory: (k, free) => {
        if (!Object.values(InputPermissionCategory).includes(k)) errors.push(`no input ${k}`);
        this.locked[free ? "delete" : "add"](k);
      },
    };
    this.told = [];
    this.titles = [];
    this.sendMessage = (m) => this.told.push(m);
    this.onScreenDisplay = { setActionBar: (m) => H.bars.push(m), setTitle: (m, o) => this.titles.push([system.currentTick, m, o]), setHudVisibility: (v, only) => void Object.assign(this, { hidden: v === 0, spared: only && v === 0 ? 13 - only.length : 0 }) };
    this.mode = "Survival";
    if (id !== "minecraft:player") return;
    this.name = `Player${ids}`;
    this.playerPermissionLevel = 1;
    this.isSneaking = false;
    this.inputInfo = { lastInputModeUsed: "KeyboardAndMouse" };
    this.stopMusic = () => (this.quiet = true);
    this.runCommand = (line) => {
      const [, name, id] = line.match(/^(stopsound) @s (\S+)$/) ?? [];
      if (!name || !SOUNDS.has(id)) errors.push(`bad command ${line}`);
      this.cutOff = [...(this.cutOff ?? []), id];
    };
    this.commandPermissionLevel = 0;
    this.heard = [];
    this.slots = Array(36).fill(undefined);
    this.selectedSlotIndex = 0;
    Object.assign(this, { food: 20, juice: 5, armor: 0, level: 0, xpEarnedAtCurrentLevel: 0, totalXpNeededForNextLevel: 7 });
    this.poses = [];
    this.playAnimation = (name, o = {}) => {
      const known = POSES[name];
      if (!known) errors.push(`unknown animation ${name}`);
      if (o.players?.some((q) => !(q instanceof Entity))) throw new Error("players takes Player objects");
      if (known?.loop && !o.stopExpression) errors.push(`${name} would never stop`);
      this.poses.push({ name, tick: system.currentTick, ...o });
    };
    this.cooling = {};
    this.startItemCooldown = (category, ticks) => {
      if (!CATEGORIES.has(category)) errors.push(`no cooldown ${category}`);
      this.cooling[category] = system.currentTick + ticks;
    };
    this.playSound = (sound, o = {}) => {
      if (!SOUNDS.has(sound) && !VANILLA_SOUNDS.has(sound)) errors.push(`unknown sound ${sound}`);
      this.heard.push(sound);
    };
  }
  addEffect(id, ticks, o = {}) {
    this.check();
    if (!EFFECTS.has(id) || !(ticks > 0)) errors.push(`bad effect ${id} ${ticks}`);
    this.effects[id] = { until: system.currentTick + ticks, ...o };
  }
  getEffect(id) {
    this.check();
    const e = this.effects[id];
    return e && e.until > system.currentTick ? { typeId: id, ...e } : undefined;
  }
  extinguishFire(useEffects) {
    this.check();
    if (useEffects !== undefined && typeof useEffects !== "boolean") throw new Error("extinguishFire takes a boolean");
    this.doused = (this.doused ?? 0) + 1;
    return true;
  }
  removeEffect(id) {
    delete this.effects[id];
  }
  check() {
    if (!this.isValid) throw new Error(`${this.typeId} is invalid`);
  }
  getGameMode() {
    return this.mode;
  }
  matches(o) {
    if (o.type && o.type !== this.typeId) return false;
    if (o.excludeTypes?.includes(this.typeId)) return false;
    if (o.families && !o.families.every((f) => this.families.includes(f))) return false;
    if (o.excludeFamilies && o.excludeFamilies.some((f) => this.families.includes(f))) return false;
    if (o.location && Math.hypot(o.location.x - this.location.x, o.location.y - this.location.y, o.location.z - this.location.z) > (o.maxDistance ?? 1e9)) return false;
    return true;
  }
  getHeadLocation() {
    this.check();
    return { x: this.location.x, y: this.location.y + this.box[1] * 0.9, z: this.location.z };
  }
  getViewDirection() {
    this.check();
    const a = (this.rot.x * Math.PI) / 180;
    const b = (this.rot.y * Math.PI) / 180;
    return { x: -Math.sin(b) * Math.cos(a), y: -Math.sin(a), z: Math.cos(b) * Math.cos(a) };
  }
  getRotation() {
    return { ...this.rot };
  }
  setRotation(r) {
    this.check();
    if (!Number.isFinite(r.y)) errors.push("bad rotation");
    this.rot = { ...r };
  }
  getVelocity() {
    return { ...this.vel };
  }
  clearVelocity() {
    this.check();
    this.vel = { x: 0, y: 0, z: 0 };
  }
  applyImpulse(v) {
    this.check();
    if (this.typeId === "minecraft:player") throw new Error("players take knockback, not impulses");
    if (![v.x, v.y, v.z].every(Number.isFinite)) errors.push("bad impulse");
    this.vel = { x: this.vel.x + v.x, y: this.vel.y + v.y, z: this.vel.z + v.z };
  }
  applyKnockback(h, v) {
    this.check();
    if (![h.x, h.z, v].every(Number.isFinite)) errors.push("bad knockback");
    this.vel = { x: h.x, y: v, z: h.z };
    this.knocked = (this.knocked ?? 0) + 1;
  }
  teleport(at, o = {}) {
    this.check();
    if (![at.x, at.y, at.z].every(Number.isFinite)) errors.push(`bad teleport ${JSON.stringify(at)}`);
    this.location = { x: at.x, y: at.y, z: at.z };
    if (o.rotation) this.rot = { ...o.rotation };
    if (o.dimension) this.dimension = o.dimension;
    if (o.keepVelocity !== true) this.vel = { x: 0, y: 0, z: 0 };
  }
  getProperty(k) {
    if (!(k in this.props)) throw new Error(`no property ${k}`);
    return this.props[k];
  }
  setProperty(k, v) {
    const p = this.def?.description.properties?.[k];
    if (!p) errors.push(`${this.typeId} has no property ${k}`);
    else if (p.type === "bool" ? typeof v !== "boolean" : !(typeof v === "number" && v >= p.range[0] && v <= p.range[1] && (p.type !== "int" || Number.isInteger(v)))) errors.push(`${this.typeId} ${k} = ${v}`);
    this.props[k] = v;
  }
  triggerEvent(n) {
    this.check();
    const ev = this.def?.events[n];
    if (!ev) return void errors.push(`${this.typeId} has no event ${n}`);
    for (const g of ev.remove?.component_groups ?? []) this.groups.delete(g);
    for (const g of ev.add?.component_groups ?? []) this.groups.add(g);
  }
  getDynamicProperty(k) {
    return this.dyn[k];
  }
  setDynamicProperty(k, v) {
    if (v !== undefined && !["string", "number", "boolean"].includes(typeof v)) throw new Error(`setDynamicProperty ${k}`);
    this.dyn[k] = v;
  }
  getComponent(n) {
    if (!this.isValid) return undefined;
    if (n === "minecraft:health") {
      const e = this;
      return {
        get currentValue() {
          return e.hp;
        },
        effectiveMax: e.max,
        setCurrentValue(v) {
          e.hp = v;
        },
      };
    }
    if (n === "minecraft:inventory" && this.slots) {
      const slots = this.slots;
      const addItem = (v) => {
        const i = slots.findIndex((s) => !s);
        if (i < 0) return v;
        slots[i] = v;
        return undefined;
      };
      return { container: { size: slots.length, getItem: (i) => slots[i], setItem: (i, v) => void (slots[i] = v), addItem } };
    }
    if (n === "minecraft:item" && this.typeId === n) return { itemStack: this.stack };
    if (n === "minecraft:equippable" && this.poses) return { totalArmor: this.armor, getEquipment: (slot) => (slot === "Mainhand" ? this.slots[this.selectedSlotIndex] : undefined) };
    if (n === "minecraft:player.hunger" && this.poses) return { currentValue: this.food, effectiveMax: 20 };
    if (n === "minecraft:player.saturation" && this.poses) return { currentValue: this.juice, effectiveMax: 20 };
    if (n === "minecraft:riding") return this.riding ? { entityRidingOn: this.riding } : undefined;
    if (n === "minecraft:rideable" && this.saddle) {
      const riders = () => H.entities.filter((e) => e.riding === this);
      return { ejectRider: (e) => void (e.riding = undefined), ejectRiders: () => riders().forEach((e) => (e.riding = undefined)) };
    }
    if (n === "minecraft:tameable") return this.tamed ? { isTamed: true, tamedToPlayerId: this.tamed === true ? undefined : this.tamed } : undefined;
    if (n === "minecraft:projectile" && ["minecraft:arrow", "minecraft:small_fireball"].includes(this.typeId)) return { owner: this.owner };
    if (n === "minecraft:cursor_inventory" && this.poses) return { item: this.cursor };
    return undefined;
  }
  get isOnGround() {
    return !!solidAt(this.location.x, this.location.y - 0.05, this.location.z);
  }
  get isInWater() {
    return !!this.wet;
  }
  applyDamage(n, o = {}) {
    this.check();
    return damage(this, n, o.cause ?? "none", o.damagingEntity);
  }
  remove() {
    this.check();
    this.isValid = false;
  }
}

export function damage(e, n, cause, by, damagingProjectile = undefined) {
  if (e.def?.components["minecraft:damage_sensor"]?.triggers.some((t) => t.deals_damage === "no" && !t.on_damage && (!t.cause || t.cause === cause))) return false;
  const ev = { hurtEntity: e, damage: n, damageSource: { cause, damagingEntity: by, damagingProjectile }, cancel: false };
  if (e.hitAt !== undefined && system.currentTick - e.hitAt < 10 && n <= e.lastHit) return false;
  fire("b.entityHurt", ev);
  if (ev.cancel) return false;
  e.hitAt = system.currentTick;
  e.lastHit = n;
  e.hp -= ev.damage;
  e.hurtLog.push({ n: ev.damage, tick: system.currentTick, by: by?.typeId });
  fire("a.entityHurt", { hurtEntity: e, damage: ev.damage, damageSource: ev.damageSource });
  if (e.hp <= 0) {
    fire("a.entityDie", { deadEntity: e, damageSource: ev.damageSource });
    e.isValid = false;
    const loot = e.def?.components["minecraft:loot"]?.table;
    if (loot) for (const pool of read("behavior_pack", loot).pools) for (const x of pool.entries) drop(x.name, e.location, e.dimension);
  }
  return true;
}

export function spawn(id, at, dim = H.dims.overworld, o = {}) {
  const e = new Entity(id, at, dim);
  if (o.initialRotation !== undefined) e.rot = { x: 0, y: o.initialRotation };
  H.entities.push(e);
  if (e.def?.events?.["minecraft:entity_spawned"]) e.triggerEvent("minecraft:entity_spawned");
  if (!o.quiet) fire("a.entitySpawn", { entity: e, cause: "Spawned" });
  return e;
}

export function drop(typeId, at, dim = H.dims.overworld, more = {}) {
  const e = spawn("minecraft:item", at, dim, { quiet: true });
  e.stack = Object.assign(new ItemStack(typeId, 1), more);
  e.vel = { x: 0.05, y: 0.2, z: 0 };
  fire("a.entitySpawn", { entity: e, cause: "Spawned" });
  return e;
}

function physics(e) {
  if (e.families.includes("jujutsu_fx")) return;
  const v = e.vel;
  const n = Math.max(1, Math.ceil(Math.max(Math.abs(v.x), Math.abs(v.y), Math.abs(v.z)) / 0.3));
  for (const k of ["y", "x", "z"]) {
    for (let i = 0; i < n; i++) {
      const next = { ...e.location, [k]: e.location[k] + v[k] / n };
      const lift = k === "y" ? 0 : 0.05;
      if (solidAt(next.x, next.y + lift, next.z) || solidAt(next.x, next.y + e.box[1] - 0.05, next.z)) {
        if (k === "y" && v.y < 0) e.location.y = Math.ceil(next.y - 1e-6);
        v[k] = 0;
        break;
      }
      e.location = next;
    }
  }
  const down = solidAt(e.location.x, e.location.y - 0.02, e.location.z);
  const slide = down ? 0.546 : 0.91;
  e.vel = { x: v.x * slide, y: down && v.y <= 0 ? 0 : (v.y - 0.08) * 0.98, z: v.z * slide };
}

const EASES = { InOutSine: (t) => (1 - Math.cos(Math.PI * t)) / 2, InCubic: (t) => t ** 3, InQuart: (t) => t ** 4, OutExpo: (t) => (t >= 1 ? 1 : 1 - 2 ** (-10 * t)) };

export function sight(p) {
  const { from, to, tick, secs, ease } = p.lens;
  const t = secs ? Math.min(1, (system.currentTick - tick) / 20 / secs) : 1;
  const k = EASES[ease]?.(t) ?? 1 - (1 - t) ** 3;
  return from.map((a, i) => ({ x: a.x + (to[i].x - a.x) * k, y: a.y + (to[i].y - a.y) * k, z: a.z + (to[i].z - a.z) * k }));
}

function lens() {
  const p = H.entities.find((e) => e.lens);
  if (!p) return undefined;
  const { tick = -99, into = 0, hold = 0, out = 0, rgb = [0, 0, 0] } = p.faded ?? {};
  const t = (system.currentTick - tick) / 20;
  return { eye: sight(p).map((v) => [v.x, v.y, v.z]), dark: t < into ? t / into : t < hold ? 1 : out ? Math.max(0, 1 - (t - hold) / out) : 0, rgb };
}

const posing = (e) => {
  const x = e.poses?.filter((q) => !q.name.endsWith(".fp")).at(-1);
  const posed = system.currentTick - (x?.tick ?? 0);
  return x && (x.stopExpression ? e.slots[e.selectedSlotIndex]?.typeId === "jujutsu:divine_wheel" : posed < POSES[x.name].animation_length * 20) ? { pose: x.name, posed } : {};
};

export function step(n = 1, each = undefined) {
  for (let i = 0; i < n; i++) {
    system.currentTick++;
    if (H.trace) H.trace.now = { particles: [] };
    for (const t of system._timeouts.filter((x) => x.at <= system.currentTick)) {
      system._timeouts.splice(system._timeouts.indexOf(t), 1);
      t.f();
    }
    for (const t of system._intervals) if (system.currentTick % t.per === 0) t.f();
    each?.(system.currentTick);
    for (const e of H.entities) if (e.isValid) physics(e);
    H.entities = H.entities.filter((e) => e.isValid);
    if (H.trace) {
      H.trace.ticks.push({
        particles: H.trace.now.particles,
        ents: H.entities.map((e) => ({ id: e.id, type: e.typeId, at: [e.location.x, e.location.y, e.location.z], yaw: e.rot.y, pitch: e.rot.x, props: { ...e.props }, age: system.currentTick - e.born, hp: e.hp, ...posing(e) })),
        fog: H.entities.find((e) => e.typeId === "minecraft:player")?.fogs.at(-1)?.[0],
        lens: lens(),
      });
    }
  }
}

export function record() {
  H.trace = { ticks: [], now: { particles: [] }, floor: H.floor, block: H.block, solids: H.solids };
}

export function player(at) {
  const p = spawn("minecraft:player", at, H.dims.overworld, { quiet: true });
  if (!H.clans) p.dyn.clan = "none";
  fire("a.playerSpawn", { player: p, initialSpawn: true });
  return p;
}

export function reset() {
  for (const e of H.entities) if (e.isValid) e.isValid = false;
  step(3);
  if (Object.values(H.dims).some((d) => d.cells.size)) step(30);
  for (const d of Object.values(H.dims)) if (d.cells.size) errors.push(`${d.cells.size} blocks left behind in ${d.id}`), d.cells.clear();
  Object.assign(H, { entities: [], solids: [], unloaded: false, difficulty: "Normal", block: "minecraft:grass_block", trace: undefined, sounds: [], particles: [], bars: [], time: 6000 });
}

export const commands = {};
export async function boot({ paths = false, film = false } = {}) {
  if (!film) world.setDynamicProperty("rule_film", 1);
  if (!paths) world.setDynamicProperty("rule_path", 1);
  await import("./main.mjs");
  fire("sb.startup", { customCommandRegistry: { registerCommand: (c, f) => (commands[c.name] = { ...c, f }) } });
  fire("a.worldLoad", {});
  step(2);
}
export { H, fire, system };
