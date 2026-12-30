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
const proxy = (pre) => new Proxy({}, { get: (_, k) => signal(pre + String(k)) });
export const __subs = subs;

const wprops = {};
export const __wprops = wprops;

function guard(what) {
  if (globalThis.H?.restricted) throw new Error(`${what} cannot be called in restricted execution`);
}
export const __guard = guard;

function checkValue(k, v) {
  if (v === undefined || typeof v === "string" || typeof v === "number" || typeof v === "boolean") return;
  if (v && typeof v.x === "number" && typeof v.y === "number" && typeof v.z === "number") return;
  throw new Error(`bad dynamic property value for ${k}: ${typeof v}`);
}
export const __checkValue = checkValue;

export const world = {
  afterEvents: proxy("w."),
  beforeEvents: proxy("wb."),
  gameRules: { pvp: true },
  getDifficulty: () => globalThis.H?.difficulty ?? "Normal",
  getAllPlayers: () => (globalThis.H?.players ?? []).filter((p) => p._valid),
  getDynamicProperty: (k) => wprops[k],
  getDynamicPropertyIds: () => Object.keys(wprops),
  setDynamicProperty(k, v) {
    guard("World.setDynamicProperty");
    checkValue(k, v);
    if (v === undefined) delete wprops[k];
    else wprops[k] = v;
  },
  getEntity: (id) => globalThis.H?.entities.find((e) => e.id === id && e._valid),
  getDimension(id) {
    const d = globalThis.H?.dim(id);
    if (!d) throw new Error(`unknown dimension ${id}`);
    return d;
  },
  sendMessage: (m) => globalThis.H?.worldMsgs.push(String(m)),
};

export const system = {
  currentTick: 1003,
  afterEvents: proxy("s."),
  beforeEvents: proxy("sb."),
  _intervals: [],
  _timeouts: [],
  _next: 1,
  runInterval(f, per = 1) {
    const id = this._next++;
    this._intervals.push({ id, f, per: Math.max(1, per || 1), from: this.currentTick });
    return id;
  },
  runTimeout(f, d = 1) {
    const id = this._next++;
    this._timeouts.push({ id, f, at: this.currentTick + Math.max(1, d || 1) });
    return id;
  },
  run(f) {
    return this.runTimeout(f, 1);
  },
  clearRun(id) {
    this._intervals = this._intervals.filter((i) => i.id !== id);
    this._timeouts = this._timeouts.filter((t) => t.id !== id);
  },
};

export const ItemLockMode = { inventory: "inventory", none: "none", slot: "slot" };
export const EquipmentSlot = { Chest: "Chest", Feet: "Feet", Head: "Head", Legs: "Legs", Mainhand: "Mainhand", Offhand: "Offhand" };
export const GameMode = { Adventure: "Adventure", Creative: "Creative", Spectator: "Spectator", Survival: "Survival" };
export const InputButton = { Jump: "Jump", Sneak: "Sneak" };
export const ButtonState = { Pressed: "Pressed", Released: "Released" };
export const CommandPermissionLevel = { Any: 0, GameDirectors: 1, Admin: 2, Host: 3, Owner: 4 };
export const CustomCommandStatus = { Success: 0, Failure: 1 };
export const CustomCommandParamType = {
  BlockType: "BlockType",
  Boolean: "Boolean",
  EntitySelector: "EntitySelector",
  EntityType: "EntityType",
  Enum: "Enum",
  Float: "Float",
  Integer: "Integer",
  ItemType: "ItemType",
  Location: "Location",
  PlayerSelector: "PlayerSelector",
  String: "String",
};
export const EntityInitializationCause = { Born: "Born", Event: "Event", Loaded: "Loaded", Spawned: "Spawned", Transformed: "Transformed" };
export const EntityDamageCause = Object.fromEntries(
  [
    "anvil", "blockExplosion", "campfire", "charging", "contact", "drowning", "entityAttack", "entityExplosion", "fall",
    "fallingBlock", "fire", "fireTick", "fireworks", "flyIntoWall", "freezing", "lava", "lightning", "maceSmash", "magic",
    "magma", "none", "override", "piston", "projectile", "ramAttack", "selfDestruct", "sonicBoom", "soulCampfire",
    "stalactite", "stalagmite", "starve", "suffocation", "temperature", "thorns", "void", "wither",
  ].map((k) => [k, k]),
);

export const EasingType = Object.fromEntries(
  [
    "InBack", "InBounce", "InCirc", "InCubic", "InElastic", "InExpo", "InOutBack", "InOutBounce", "InOutCirc", "InOutCubic",
    "InOutElastic", "InOutExpo", "InOutQuad", "InOutQuart", "InOutQuint", "InOutSine", "InQuad", "InQuart", "InQuint", "InSine",
    "Linear", "OutBack", "OutBounce", "OutCirc", "OutCubic", "OutElastic", "OutExpo", "OutQuad", "OutQuart", "OutQuint",
    "OutSine", "Spring",
  ].map((k) => [k, k]),
);
export const HudVisibility = { Hide: 0, Reset: 1 };
export const HudElement = { PaperDoll: 0, Armor: 1, ToolTips: 2, TouchControls: 3, Crosshair: 4, Hotbar: 5, Health: 6, ProgressBar: 7, Hunger: 8, AirBubbles: 9, HorseHealth: 10, StatusEffects: 11, ItemText: 12 };
export const InputPermissionCategory = {
  Camera: 1, Movement: 2, LateralMovement: 4, Sneak: 5, Jump: 6, Mount: 7, Dismount: 8, MoveForward: 9, MoveBackward: 10,
  MoveLeft: 11, MoveRight: 12,
};
export const CameraShakeType = { Positional: "Positional", Rotational: "Rotational" };

const ENCHANTMENTS = { protection: 4, unbreaking: 3, thorns: 3 };

export class EnchantmentType {
  constructor(id) {
    const name = id.replace("minecraft:", "");
    if (!(name in ENCHANTMENTS)) throw new Error(`unknown enchantment ${id}`);
    this.id = name;
    this.maxLevel = ENCHANTMENTS[name];
  }
}

export const EnchantmentTypes = {
  get: (id) => (id.replace("minecraft:", "") in ENCHANTMENTS ? new EnchantmentType(id) : undefined),
};

export class ItemStack {
  constructor(typeId, amount = 1) {
    const id = typeId.includes(":") ? typeId : `minecraft:${typeId}`;
    const known = globalThis.H?.items?.[id];
    if (id.startsWith("truepiece:") && !known) throw new Error(`unknown item ${id}`);
    const max = known?.max ?? 64;
    if (amount < 1 || amount > 255) throw new Error(`bad amount ${amount}`);
    this.typeId = id;
    this.amount = amount;
    this.maxAmount = max;
    this.lockMode = ItemLockMode.none;
    this.keepOnDeath = false;
    this.nameTag = undefined;
  }
  hasTag(tag) {
    return (globalThis.H?.items?.[this.typeId]?.tags ?? []).includes(tag);
  }
  getTags() {
    return [...(globalThis.H?.items?.[this.typeId]?.tags ?? [])];
  }
  isStackableWith(o) {
    return !!o && o.typeId === this.typeId && this.maxAmount > 1;
  }
  getComponent(name) {
    if (name !== "minecraft:enchantable" || !globalThis.H?.items?.[this.typeId]?.enchantable) return undefined;
    const list = (this._magic ??= []);
    return {
      getEnchantments: () => list.map((e) => ({ ...e })),
      addEnchantment({ type, level }) {
        guard("addEnchantment");
        if (!(type instanceof EnchantmentType)) throw new Error("addEnchantment needs an EnchantmentType");
        if (level < 1 || level > type.maxLevel) throw new Error(`bad enchantment level ${level}`);
        const old = list.find((e) => e.type.id === type.id);
        if (old) old.level = level;
        else list.push({ type, level });
      },
    };
  }
  clone() {
    const c = new ItemStack(this.typeId, this.amount);
    c.nameTag = this.nameTag;
    if (this._magic) c._magic = this._magic.map((e) => ({ ...e }));
    c.lockMode = this.lockMode;
    c.keepOnDeath = this.keepOnDeath;
    return c;
  }
}

export class MolangVariableMap {
  constructor() {
    this.v = {};
  }
  setFloat(k, x) {
    if (typeof x !== "number" || !Number.isFinite(x)) throw new Error(`setFloat ${k} ${x}`);
    this.v[k] = x;
  }
  setColorRGB(k, c) {
    this.v[k] = c;
  }
}
