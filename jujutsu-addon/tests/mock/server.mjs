const subs = {};
const signal = (n) => ({
  subscribe(f, opts) {
    (subs[n] ||= []).push({ f, opts });
    return f;
  },
  unsubscribe(f) {
    subs[n] = (subs[n] ?? []).filter((s) => s.f !== f);
  },
});
const proxy = (pre, names) =>
  Object.fromEntries(names.map((k) => [k, signal(pre + k)]));
export const __subs = subs;

export const world = {
  afterEvents: proxy("a.", ["entitySpawn", "entityLoad", "entityDie", "entityHurt", "entityHitEntity", "playerSpawn", "playerLeave", "playerDimensionChange", "worldLoad", "entityRemove", "itemUse", "playerHotbarSelectedSlotChange"]),
  beforeEvents: proxy("b.", ["entityHurt", "entityRemove", "playerLeave"]),
  gameRules: { pvp: true },
  _dyn: {},
  getDynamicProperty(k) {
    return this._dyn[k];
  },
  setDynamicProperty(k, v) {
    if (v !== undefined && !["string", "number", "boolean"].includes(typeof v)) throw new Error(`setDynamicProperty ${k}`);
    this._dyn[k] = v;
  },
  getTimeOfDay: () => globalThis.H.time,
  getDay: () => Math.floor(system.currentTick / 24000),
  getDifficulty: () => globalThis.H.difficulty,
  getAllPlayers: () => globalThis.H.entities.filter((e) => e.typeId === "minecraft:player" && e.isValid),
  getDimension: (id) => globalThis.H.dims[id.replace("minecraft:", "")],
};

export const system = {
  currentTick: 0,
  afterEvents: proxy("s.", ["scriptEventReceive"]),
  beforeEvents: proxy("sb.", ["startup"]),
  _intervals: [],
  _timeouts: [],
  runInterval(f, per = 1) {
    this._intervals.push({ f, per: Math.max(1, per) });
    return this._intervals.length;
  },
  runTimeout(f, d = 1) {
    this._timeouts.push({ f, at: this.currentTick + Math.max(1, d) });
  },
  run(f) {
    this.runTimeout(f, 1);
  },
};

export const GameMode = { Adventure: "Adventure", Creative: "Creative", Spectator: "Spectator", Survival: "Survival" };
export const CommandPermissionLevel = { Any: 0, GameDirectors: 1, Admin: 2, Host: 3, Owner: 4 };
export const CustomCommandStatus = { Success: 0, Failure: 1 };
export const EquipmentSlot = { Mainhand: "Mainhand", Offhand: "Offhand", Head: "Head", Chest: "Chest", Legs: "Legs", Feet: "Feet" };
export const ItemLockMode = { inventory: "inventory", none: "none", slot: "slot" };
export class ItemStack {
  constructor(typeId, amount = 1) {
    if (typeId.startsWith("jujutsu:") && !globalThis.H.items.has(typeId)) throw new Error(`unknown item ${typeId}`);
    this.typeId = typeId;
    this.amount = amount;
    this.lockMode = "none";
    this.keepOnDeath = false;
  }
}
export const EasingType = Object.fromEntries(["Linear", "Spring", "InOutSine", "OutCubic", "InCubic", "OutQuad", "InQuart", "OutExpo"].map((k) => [k, k]));
export const HudVisibility = { Hide: 0, Reset: 1 };
export const InputPermissionCategory = { Camera: 1, Movement: 2, LateralMovement: 4, Sneak: 5, Jump: 6, Mount: 7, Dismount: 8 };
export const HudElement = Object.fromEntries(["PaperDoll", "Armor", "ToolTips", "TouchControls", "Crosshair", "Hotbar", "Health", "ProgressBar", "Hunger", "AirBubbles", "HorseHealth", "StatusEffects", "ItemText"].flatMap((k, i) => [[k, i], [i, k]]));
export const InputMode = Object.fromEntries(["Gamepad", "KeyboardAndMouse", "Touch"].map((k) => [k, k]));
export const CameraShakeType = { Positional: "Positional", Rotational: "Rotational" };
export const EntityDamageCause = Object.fromEntries(
  [
    "anvil", "blockExplosion", "campfire", "charging", "contact", "drowning", "entityAttack", "entityExplosion", "fall", "fallingBlock", "fire", "fireTick",
    "fireworks", "flyIntoWall", "freezing", "lava", "lightning", "maceSmash", "magic", "magma", "none", "override", "piston", "projectile", "ramAttack",
    "selfDestruct", "sonicBoom", "soulCampfire", "stalactite", "stalagmite", "starve", "suffocation", "temperature", "thorns", "wither",
  ].map((k) => [k, k]),
);

export class MolangVariableMap {
  constructor() {
    this.v = {};
  }
  setFloat(k, x) {
    if (typeof x !== "number" || !Number.isFinite(x)) throw new Error(`setFloat ${k} ${x}`);
    this.v[k] = x;
  }
}
export class BlockVolume {
  constructor(from, to) {
    if (![from.x, from.y, from.z, to.x, to.y, to.z].every(Number.isInteger)) throw new Error("BlockVolume wants whole numbers");
    this.from = from;
    this.to = to;
  }
}
