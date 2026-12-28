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
  afterEvents: proxy("a.", ["entitySpawn", "entityLoad", "entityDie", "entityHurt", "entityHitEntity", "playerSpawn", "playerLeave", "playerDimensionChange", "worldLoad", "entityRemove"]),
  beforeEvents: proxy("b.", ["entityHurt", "entityRemove", "playerLeave"]),
  getDifficulty: () => globalThis.H.difficulty,
  getAllPlayers: () => globalThis.H.entities.filter((e) => e.typeId === "minecraft:player" && e.isValid),
  getDimension: (id) => globalThis.H.dims[id.replace("minecraft:", "")],
};

export const system = {
  currentTick: 0,
  afterEvents: proxy("s.", ["scriptEventReceive"]),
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
export const CameraShakeType = { Positional: "Positional", Rotational: "Rotational" };
export const EntityDamageCause = Object.fromEntries(
  [
    "anvil", "blockExplosion", "campfire", "charging", "contact", "drowning", "entityAttack", "entityExplosion", "fall", "fallingBlock", "fire", "fireTick",
    "fireworks", "flyIntoWall", "freezing", "lava", "lightning", "maceSmash", "magic", "magma", "none", "override", "piston", "projectile", "ramAttack",
    "selfDestruct", "sonicBoom", "soulCampfire", "stalactite", "stalagmite", "starve", "suffocation", "temperature", "thorns", "void", "wither",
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
