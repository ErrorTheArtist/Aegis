import { world, system, GameMode, ItemStack } from "@minecraft/server";
import { SHIPS } from "./ship_data.js";
import { add, fx, gameMode, isPlayer, len, mul, rayBlock, say, setting, sound, sub, task, valid } from "./core.js";
import { castHooks } from "./fruits.js";
import { NAMES } from "./drops.js";
import { DIMS, ridingOn, shake } from "./kit.js";
import { isAdmin } from "./ui.js";

export { SHIPS };

const FAMILY = "truepiece_ship";
const KEY = "tp:ship_";
const SAIL = { top: 0.5, gain: 0.012, coast: 0.008, brake: 0.022, astern: 0.3, turn: 1.6, run: 2 };
const SURFACE = 0.89;
const FOLD = 22;
const SIGHT = 96;
const RECHECK = 40;
const NEAR = 64;
const STUCK = 8;
const RAD = Math.PI / 180;
const KEEL = [2.3, 0, -2.3];
const RIM = [-1.45, -0.48, 0.48, 1.45].flatMap((a) => [[a, 1.45], [a, -1.45], [1.45, a], [-1.45, a]]);
const BERTHS = [
  ...[5, 5.8, 6.6, 7.4, 8.2].map((d) => [d, 0, 0]),
  ...[3.4, 4.2, 5, 5.8, 6.6].flatMap((d) => [[d, 90, 0], [d, -90, 0]]),
  ...[4.6, 5.4, 6.2, 7].flatMap((d) => [[d, 45, 0], [d, -45, 0]]),
  ...[5, 6.6].flatMap((d) => [3.4, -3.4, 6.8, -6.8].map((side) => [d, 0, side])),
];
const WATER = /^minecraft:((flowing_)?water|(tall_)?seagrass|kelp|bubble_column)$/;
const PADS = /^minecraft:(waterlily|frog_spawn)$/;
const SOFT = /^minecraft:(waterlily|frog_spawn|sea_pickle|web|trip_wire|tripwire_hook|lever|reeds|structure_void|hanging_roots|pale_hanging_moss|spore_blossom|glow_lichen|sculk_vein|mangrove_propagule|light_block.*|.*vines?(_.*)?|.*coral(_fan.*|_wall_fan)?|.*torch|.*sign|.*banner|.*button|.*rail)$/;

const ITEMS = new Map(Object.entries(SHIPS).map(([type, k]) => [k.item, type]));
export const SHIP_IDS = Object.fromEntries(Object.entries(SHIPS).map(([type, k]) => [k.item.slice(10), type]));
const ships = new Map();
const natures = new Map();

for (const k of Object.values(SHIPS)) NAMES[k.item] = k.title;

const clamp = (v, lo, hi) => Math.min(hi, Math.max(lo, v));
const toward = (a, b, k) => a + clamp(b - a, -k, k);
const wrap = (d) => ((((d + 180) % 360) + 360) % 360) - 180;
const ahead = (yaw) => ({ x: -Math.sin(yaw * RAD), z: Math.cos(yaw * RAD) });

function spot(x, z, yaw, f, r) {
  const a = ahead(yaw);
  return { x: x + a.x * f - a.z * r, z: z + a.z * f + a.x * r };
}

function nature(b) {
  if (!b) return 0;
  const id = b.typeId;
  let n = natures.get(id);
  if (n === undefined) natures.set(id, (n = WATER.test(id) ? 3 : b.isAir || SOFT.test(id) ? 2 : /leaves/.test(id) ? 1 : 0));
  return n;
}

const wet = (b) => nature(b) === 3 || (nature(b) === 2 && b.isWaterlogged);
const open = (b) => nature(b) >= 2;

function lookout(dim) {
  const seen = new Map();
  return (x, y, z) => {
    const l = { x: Math.floor(x), y, z: Math.floor(z) };
    const k = `${l.x} ${y} ${l.z}`;
    let b = seen.get(k);
    if (b === undefined) {
      try {
        b = dim.getBlock(l) ?? null;
      } catch {
        b = null;
      }
      seen.set(k, b);
    }
    return b;
  };
}

function waterline(look, x, y, z, up, down) {
  let k = Math.floor(y) + up;
  for (let i = 0; i < 24 && wet(look(x, k, z)); i++) k++;
  for (; k >= Math.floor(y) - down; k--) {
    const b = look(x, k, z);
    if (wet(b)) return k + SURFACE;
    if (!open(b)) return undefined;
  }
  return undefined;
}

function lineAt(look, kind, at, yaw) {
  for (const f of [0, 2.4, -2.4]) {
    const q = spot(at.x, at.z, yaw, f, 0);
    const line = waterline(look, q.x, at.y + kind.draught, q.z, 1, 2);
    if (line !== undefined) return line;
  }
  return undefined;
}

function crowd(id, dim, x, y, z, yaw) {
  let n = 0;
  for (const o of ships.values()) {
    if (o.id === id || o.dim !== dim || !valid(o.e)) continue;
    if (Math.abs(o.at.x - x) > 9 || Math.abs(o.at.z - z) > 9 || Math.abs(o.at.y - y) > 3) continue;
    for (const a of KEEL) {
      const p = spot(x, z, yaw, a, 0);
      for (const b of KEEL) {
        const q = spot(o.at.x, o.at.z, o.yaw, b, 0);
        if (Math.hypot(p.x - q.x, p.z - q.z) < 2.9) n++;
      }
    }
  }
  return n;
}

function snags(look, s, x, y, z, yaw, wy) {
  const { hull, heads } = s.kind;
  const at = new Set();
  hull.forEach(([f, r], i) => {
    const q = spot(x, z, yaw, f, r);
    if (!open(look(q.x, wy, q.z)) || !open(look(q.x, wy + 1, q.z))) at.add(i);
  });
  heads.forEach(([f, r], i) => {
    const q = spot(x, z, yaw, f, r);
    if (!nature(look(q.x, wy + 2, q.z)) || !nature(look(q.x, wy + 3, q.z))) at.add(hull.length + i);
  });
  return { at, near: crowd(s.id, s.dim, x, y, z, yaw) };
}

function pilot(look, s, at, wy) {
  let now;
  return ([x, z, turn = 0]) => {
    now ??= snags(look, s, at.x, at.y, at.z, s.yaw, wy);
    const then = snags(look, s, at.x + x, at.y, at.z + z, s.yaw + turn, wy);
    return then.near <= now.near && [...then.at].every((i) => now.at.has(i));
  };
}

function crewOf(e) {
  try {
    return e.getComponent("minecraft:rideable")?.getRiders().filter(isPlayer) ?? [];
  } catch {
    return [];
  }
}

function read(e, key) {
  try {
    const v = e.getDynamicProperty(key);
    return typeof v === "string" ? v : "";
  } catch {
    return "";
  }
}

const ownerOf = (e) => read(e, "tp:owner");

function put(s, key, v) {
  const was = s.sent[key];
  if (was === v || (was !== undefined && Math.abs(was - v) < 0.04 && v !== 0 && Math.abs(v) !== 1)) return;
  try {
    s.e.setProperty(`truepiece:${key}`, v);
    s.sent[key] = v;
  } catch {}
}

function note(s) {
  const owner = ownerOf(s.e);
  if (!owner) return;
  const l = s.e.location;
  world.setDynamicProperty(KEY + s.id, JSON.stringify([owner, s.type, s.e.dimension.id, Math.round(l.x), Math.round(l.y), Math.round(l.z)]));
}

function forget(id) {
  ships.delete(id);
  world.setDynamicProperty(KEY + id, undefined);
}

function adopt(e) {
  const known = ships.get(e.id);
  if (known) return known;
  const s = {
    e,
    id: e.id,
    type: e.typeId,
    kind: SHIPS[e.typeId],
    dim: e.dimension.id,
    at: e.location,
    yaw: e.getRotation().y,
    v: 0,
    spin: 0,
    helm: 0,
    awake: true,
    tick: 0,
    jam: 0,
    push: 0,
    stir: 10,
    moor: undefined,
    thud: 0,
    crew: [],
    captain: "",
    pose: "",
    seen: new Set(),
    check: 0,
    hush: 0,
    folding: false,
    wind: false,
    sent: {},
  };
  ships.set(s.id, s);
  put(s, "run", 0);
  put(s, "helm", 0);
  return s;
}

function find() {
  for (const [id, s] of ships) if (!valid(s.e)) ships.delete(id);
  for (const id of DIMS) {
    let list = [];
    try {
      list = world.getDimension(id).getEntities({ families: [FAMILY] });
    } catch {}
    for (const e of list) {
      if (ships.has(e.id) || !SHIPS[e.typeId]) continue;
      const s = adopt(e);
      put(s, "open", 1);
      note(s);
    }
  }
}

function play(p, name, to) {
  try {
    p.playAnimation(`animation.truepiece.player.${name}`, {
      controller: "truepiece_ship",
      blendOutTime: 0.25,
      stopExpression: "!q.is_riding",
      ...(to ? { players: to } : {}),
    });
  } catch {}
}

function handsOff(s) {
  const p = s.pose ? world.getEntity(s.captain) : undefined;
  s.pose = "";
  if (valid(p)) play(p, "clear");
}

function handsOn(s, p, now) {
  if (now < s.hush) return;
  const at = (side) => (s.pose === side ? 0.2 : 0.4);
  const pose = s.helm > at("helm_right") ? "helm_right" : s.helm < -at("helm_left") ? "helm_left" : "helm";
  if (s.pose === pose && now < s.check) return;
  let near = [];
  try {
    near = p.dimension.getPlayers({ location: p.location, maxDistance: SIGHT });
  } catch {}
  if (s.pose !== pose) play(p, pose);
  else {
    const fresh = near.filter((o) => !s.seen.has(o.id));
    if (fresh.length) play(p, pose, fresh);
  }
  s.pose = pose;
  s.seen = new Set(near.map((o) => o.id));
  s.check = now + RECHECK;
}

function rest(p, ticks) {
  for (const s of ships.values()) {
    if (s.captain !== p.id) continue;
    s.hush = Math.max(s.hush, system.currentTick + ticks);
    if (s.pose) handsOff(s);
  }
}

castHooks.push((p) => rest(p, 30));
world.afterEvents.playerSwingStart.subscribe(({ player, swingSource }) => {
  if (swingSource === "Attack") rest(player, 14);
});

function muster(s, crew) {
  const p = crew[0];
  if (s.captain && s.captain !== p?.id) handsOff(s);
  for (const r of crew) {
    const wheel = r.id === p.id;
    if (s.crew.includes(r.id) && !(wheel && s.captain !== r.id)) continue;
    say(
      r,
      wheel
        ? `${s.kind.title} §8· §fYou have the wheel. §7Push forward to sail where you look, pull back to back up.`
        : `${s.kind.title} §8· §fAboard! §7${p.name} has the wheel.`,
    );
  }
  const left = s.crew.length && !crew.length;
  s.crew = crew.map((r) => r.id);
  s.captain = p?.id ?? "";
  if (left) note(s);
}

function stick(p) {
  let m;
  try {
    m = p.inputInfo.getMovementVector();
  } catch {
    return undefined;
  }
  const push = Math.min(1, Math.hypot(m.x, m.y));
  return push < 0.15 ? undefined : { x: m.x, y: m.y, push };
}

function steer(s, p, rate) {
  const top = SAIL.top * rate;
  const most = SAIL.turn + SAIL.run * Math.min(1, Math.abs(s.v) / top);
  const m = p ? stick(p) : undefined;
  let want = 0;
  let spin = 0;
  if (m && m.y < -0.5 * m.push) {
    want = -SAIL.astern * top * m.push;
    spin = clamp(-m.x / m.push, -1, 1) * most * 0.5;
  } else if (m) {
    const off = wrap(p.getRotation().y - Math.atan2(m.x, m.y) / RAD - s.yaw);
    want = top * m.push * (1 - 0.6 * Math.min(1, Math.abs(off) / 100));
    spin = clamp(off * 0.12, -most, most);
  }
  s.spin += (spin - s.spin) * 0.25;
  if (!spin && Math.abs(s.spin) < 0.05) s.spin = 0;
  s.helm = clamp(s.spin / most, -1, 1);
  const ease = want * s.v < 0 ? SAIL.brake : Math.abs(want) > Math.abs(s.v) ? SAIL.gain : SAIL.coast;
  s.v = toward(s.v, want, ease * rate);
}

function course(s, at, free) {
  const a = ahead(s.yaw + s.spin);
  const dx = a.x * s.v;
  const dz = a.z * s.v;
  if (!dx && !dz && !s.spin) return [0, 0, 0];
  const least = Math.abs(s.v) * 0.15;
  const sx = Math.abs(dx) > least ? dx : 0;
  const sz = Math.abs(dz) > least ? dz : 0;
  const tries = [[dx, dz, s.spin], [dx, dz, 0], [sx, 0, s.spin], [0, sz, s.spin], [sx, 0, 0], [0, sz, 0], [0, 0, s.spin]];
  const go = tries.find((c) => (c[0] || c[1] || c[2]) && free(c)) ?? [0, 0, 0];
  if (go[0] === dx && go[1] === dz) return go;
  if (!go[0] && !go[1] && Math.abs(s.v) > 0.15 && system.currentTick >= s.thud) {
    s.thud = system.currentTick + 30;
    sound(s.e.dimension, "dig.wood", at, 0.9, 0.6);
    shake(s.e.dimension, at, 0.25, 0.25, 8);
  }
  s.v *= go[0] || go[1] ? 0.94 : 0.5;
  return go;
}

function clearPads(s, dim, look, at, wy) {
  const done = new Set();
  const a = ahead(s.yaw);
  const hull = s.kind.hull.map(([f, r]) => spot(at.x, at.z, s.yaw, f, r));
  const rim = RIM.map(([x, z]) => ({ x: at.x + x + a.x * s.v, z: at.z + z + a.z * s.v }));
  for (const q of [...hull, ...rim]) {
    const b = look(q.x, wy + 1, q.z);
    if (!b || !PADS.test(b.typeId)) continue;
    const { x, y, z } = b.location;
    const cmd = `setblock ${x} ${y} ${z} air destroy`;
    if (done.has(cmd)) continue;
    done.add(cmd);
    try {
      dim.runCommand(cmd);
    } catch {}
  }
}

function foam(s, dim, at, line, now) {
  const pace = Math.min(1, Math.abs(s.v) * 2);
  if (pace < 0.12) return;
  const a = ahead(s.yaw);
  const y = line + 0.05;
  const size = 0.6 + 0.6 * pace;
  if (now % 3 === 0) {
    for (const side of [1, -1]) {
      const q = spot(at.x, at.z, s.yaw, s.kind.wake[0], s.kind.wake[1] * side);
      const out = spot(0, 0, s.yaw, 0, side);
      fx(dim, "truepiece:wake", { x: q.x, y, z: q.z }, { size, dx: out.x, dz: out.z });
    }
    const q = spot(at.x, at.z, s.yaw, s.kind.stern, 0);
    fx(dim, "truepiece:wake", { x: q.x, y, z: q.z }, { size, dx: 0.01, dz: 0.01 });
  }
  if (now % 2 === 0 && s.v > 0 && pace > 0.3) {
    for (const side of [1, -1]) {
      const q = spot(at.x, at.z, s.yaw, s.kind.bow[0], s.kind.bow[1] * side);
      const out = spot(0, 0, s.yaw, 0, side);
      splash(dim, { x: q.x, y: y + 0.05, z: q.z }, { x: out.x * 3.4 + a.x * s.v * 16, y: 2.4, z: out.z * 3.4 + a.z * s.v * 16 }, 0.35 + 0.75 * pace);
    }
  }
  if (now % 26 === 0) sound(dim, "random.splash", at, 0.1 + 0.15 * pace, 0.55 + Math.random() * 0.15);
}

function splash(dim, at, v, size) {
  const speed = len(v);
  fx(dim, "truepiece:spray", at, { size, dx: v.x / speed, dy: v.y / speed, dz: v.z / speed, speed });
}

function burst(s, line) {
  const { dimension: dim, location: at } = s.e;
  for (const [f, r] of s.kind.hull) {
    const q = spot(at.x, at.z, s.yaw, f, r);
    const out = spot(0, 0, s.yaw, f * 0.5, r);
    const k = 3.2 / (Math.hypot(out.x, out.z) || 1);
    splash(dim, { x: q.x, y: line + 0.1, z: q.z }, { x: out.x * k, y: 4, z: out.z * k }, 1);
    fx(dim, "truepiece:wake", { x: q.x, y: line + 0.05, z: q.z }, { size: 1.1, dx: out.x * k, dz: out.z * k });
  }
}

function holdFast(s, at) {
  s.moor ??= { x: at.x, z: at.z };
  const dx = s.moor.x - at.x;
  const dz = s.moor.z - at.z;
  const far = Math.hypot(dx, dz);
  if (far > 1.5) s.moor = { x: at.x, z: at.z };
  return far > 1.5 || far < 0.03 ? [0, 0] : [dx * 0.5, dz * 0.5];
}

function shift(s, at, move, vy, now, free) {
  const { e } = s;
  const under = !!s.v && !!(move[0] || move[1]);
  if (s.push && s.tick === now - 1) s.jam = Math.hypot(at.x - s.at.x, at.z - s.at.z) < s.push * 0.25 ? s.jam + 1 : 0;
  if (under) s.moor = undefined;
  else {
    const back = holdFast(s, at);
    if (s.jam >= STUCK || ((back[0] || back[1]) && !free([...back, move[2]]))) s.moor = undefined;
    else [move[0], move[1]] = back;
    if (move[2]) s.stir = 2;
    if (s.stir > 0) {
      const a = ahead(s.yaw + move[2]);
      const k = s.stir-- % 2 ? -0.004 : 0.004;
      const nudge = [k, -k].map((n) => [move[0] + a.x * n, move[1] + a.z * n, move[2]]).find(free);
      if (nudge) [move[0], move[1]] = nudge;
    }
  }
  const far = Math.hypot(move[0], move[1]);
  if (far <= 0.03) s.jam = 0;
  const tow = under && s.jam >= STUCK;
  s.push = far > 0.03 && !tow ? far : 0;
  s.yaw = wrap(s.yaw + move[2]);
  const rotation = { x: 0, y: s.yaw };
  if (tow) e.teleport({ x: at.x + move[0], y: at.y + vy, z: at.z + move[1] }, { rotation });
  else {
    if (far || vy || s.awake) e.clearVelocity();
    if (far || vy) e.applyImpulse({ x: move[0], y: vy, z: move[1] });
    if (move[2] || Math.abs(wrap(e.getRotation().y - s.yaw)) > 0.5) e.setRotation(rotation);
  }
  return !!far || s.stir > 0;
}

function sail(s, now) {
  const { e, kind } = s;
  const dim = e.dimension;
  const at = e.location;
  const crew = crewOf(e);
  muster(s, crew);
  s.dim = dim.id;
  const look = lookout(dim);
  if (!look(at.x, Math.floor(at.y), at.z)) return;
  const line = lineAt(look, kind, at, s.yaw);
  const afloat = line !== undefined;
  const rate = setting("ship_speed");
  let move = [0, 0, 0];
  let vy = -0.3;
  let free = () => true;
  if (afloat) {
    const wy = Math.floor(line);
    free = pilot(look, s, at, wy);
    steer(s, s.folding ? undefined : crew[0], rate);
    move = course(s, at, free);
    vy = clamp((line - kind.draught - at.y) * 0.3, -0.25, 0.2);
    if (Math.abs(vy) < 0.003) vy = 0;
    if (s.v) clearPads(s, dim, look, at, wy);
  } else {
    s.v = 0;
    s.spin = 0;
    s.helm = 0;
  }
  const fell = Math.abs(at.y - s.at.y) > 0.001;
  const moving = shift(s, at, move, vy, now, free);
  put(s, "run", Math.round(clamp(s.v / (SAIL.top * rate), 0, 1) * 100) / 100);
  put(s, "helm", Math.round(s.helm * 100) / 100);
  if (crew.length) handsOn(s, crew[0], now);
  const wind = s.v > 0.06;
  if (wind && !s.wind) sound(dim, "armor.equip_leather", at, 0.8, 0.5);
  s.wind = wind;
  if (afloat && s.v) foam(s, dim, at, line, now);
  if (s.v && now % 200 === 0) note(s);
  s.at = at;
  s.tick = now;
  s.awake = moving || !!crew.length || !!s.v || !!s.spin || (afloat ? !!vy : fell);
}

system.runInterval(() => {
  const now = system.currentTick;
  if (now % 20 === 0) find();
  for (const s of [...ships.values()]) {
    if (!valid(s.e)) ships.delete(s.id);
    else if (s.awake || now % 5 === 0) {
      try {
        sail(s, now);
      } catch (err) {
        console.warn(`[TruePiece] ship: ${err}`);
        s.awake = false;
      }
    }
  }
}, 1);

function pack(p) {
  try {
    return p.getComponent("minecraft:inventory")?.container;
  } catch {
    return undefined;
  }
}

function slotOf(p, typeId) {
  const inv = pack(p);
  if (!inv) return -1;
  if (inv.getItem(p.selectedSlotIndex)?.typeId === typeId) return p.selectedSlotIndex;
  for (let i = 0; i < inv.size; i++) if (inv.getItem(i)?.typeId === typeId) return i;
  return -1;
}

export function giveShip(p, type) {
  const kind = SHIPS[type];
  const inv = pack(p);
  if (!kind || !inv) return false;
  let left;
  try {
    left = inv.addItem(new ItemStack(kind.item, 1));
  } catch {
    return false;
  }
  if (left) {
    try {
      p.dimension.spawnItem(left, p.location);
    } catch {}
  }
  return true;
}

function berth(p, kind) {
  const dim = p.dimension;
  const look = lookout(dim);
  const o = p.location;
  const yaw = p.getRotation().y;
  const eye = p.getHeadLocation();
  const trial = { id: "", dim: dim.id, kind };
  let water = false;
  for (const [d, turn, side] of BERTHS) {
    const at = spot(o.x, o.z, yaw, d, side);
    const line = waterline(look, at.x, o.y, at.z, 1, 8);
    if (line === undefined) continue;
    water = true;
    const wy = Math.floor(line);
    const face = wrap(yaw + turn);
    const floats = [...kind.hull, ...kind.deck].every(([f, r]) => {
      const q = spot(at.x, at.z, face, f, r);
      return wet(look(q.x, wy, q.z));
    });
    if (!floats) continue;
    const bad = snags(look, trial, at.x, line - kind.draught, at.z, face, wy);
    if (bad.at.size || bad.near) continue;
    const to = sub({ x: at.x, y: line + 1, z: at.z }, eye);
    const far = len(to);
    if (rayBlock(dim, eye, mul(to, 1 / far), far)) continue;
    return { ...at, y: line - kind.draught, yaw: face, line };
  }
  return water ? "§cNo room for the ship here. §7Stand at the edge of open water, 8 blocks long and 3 wide." : "§cFace the water to launch your ship.";
}

export function launch(p, type) {
  const kind = SHIPS[type];
  const free = gameMode(p) === GameMode.Creative;
  const slot = slotOf(p, kind.item);
  if (slot < 0 && !free) return undefined;
  if (ridingOn(p)) {
    say(p, "§cGet off first, then launch your ship.");
    return undefined;
  }
  const b = berth(p, kind);
  if (typeof b === "string") {
    say(p, b);
    return undefined;
  }
  let e;
  try {
    e = p.dimension.spawnEntity(type, { x: b.x, y: b.y, z: b.z }, { initialRotation: b.yaw });
    e.setRotation({ x: 0, y: b.yaw });
    e.setDynamicProperty("tp:owner", p.id);
    e.setDynamicProperty("tp:owner_name", p.name);
  } catch {
    if (valid(e)) e.remove();
    say(p, "§cThe ship can't be launched here.");
    return undefined;
  }
  if (!free) pack(p).setItem(slot, undefined);
  const s = adopt(e);
  s.yaw = b.yaw;
  s.v = 0.08;
  clearPads(s, p.dimension, lookout(p.dimension), b, Math.floor(b.line));
  note(s);
  sound(p.dimension, "random.splash", b, 0.9, 0.6);
  sound(p.dimension, "block.bell.hit", b, 0.7, 1.1);
  burst(s, b.line);
  system.runTimeout(() => {
    if (valid(e)) put(s, "open", 1);
  }, 3);
  say(p, `${kind.title} §8· §7Board it to take the wheel.`);
  return s;
}

world.afterEvents.itemUse.subscribe(({ source: p, itemStack }) => {
  const type = ITEMS.get(itemStack?.typeId);
  if (type && isPlayer(p)) launch(p, type);
});

export function mayPack(p, s) {
  const owner = ownerOf(s.e);
  return !owner || owner === p.id || gameMode(p) === GameMode.Creative || isAdmin(p);
}

function stow(s, p) {
  const { e, type, kind } = s;
  const dim = e.dimension;
  const at = e.location;
  burst(s, at.y + kind.draught);
  sound(dim, "random.pop", at, 0.8, 0.7);
  e.remove();
  forget(s.id);
  if (!valid(p)) {
    try {
      dim.spawnItem(new ItemStack(kind.item, 1), add(at, { x: 0, y: 1, z: 0 }));
    } catch {}
    return;
  }
  if (gameMode(p) !== GameMode.Creative || slotOf(p, kind.item) < 0) giveShip(p, type);
  say(p, `${kind.title} §8· §7Packed up.`);
}

export function packUp(p, s) {
  if (!valid(s?.e) || s.folding) return "";
  if (!mayPack(p, s)) return `§cOnly ${read(s.e, "tp:owner_name") || "its owner"} can pack up this ship.`;
  if (crewOf(s.e).length) return "§cEveryone has to get off the ship first.";
  s.folding = true;
  s.awake = true;
  put(s, "open", 0);
  sound(s.e.dimension, "armor.equip_leather", s.e.location, 1, 0.6);
  task((t) => {
    if (!valid(s.e)) return false;
    if (crewOf(s.e).length) {
      s.folding = false;
      put(s, "open", 1);
      return false;
    }
    if (t < FOLD) return;
    stow(s, p);
    return false;
  }, FOLD + 5);
  return "";
}

world.afterEvents.entityHitEntity.subscribe(({ damagingEntity: p, hitEntity: e }) => {
  if (!isPlayer(p) || !valid(e) || !SHIPS[e.typeId]) return;
  const s = adopt(e);
  const why = p.isSneaking ? packUp(p, s) : mayPack(p, s) && !crewOf(e).length ? "§7Sneak and hit the ship to pack it up." : "";
  if (why) say(p, why);
});

world.afterEvents.entityDie.subscribe(({ deadEntity }) => {
  try {
    if (SHIPS[deadEntity.typeId]) forget(deadEntity.id);
  } catch {}
});

export function fleet(p) {
  const out = [];
  for (const k of world.getDynamicPropertyIds()) {
    if (!k.startsWith(KEY)) continue;
    let o;
    try {
      o = JSON.parse(world.getDynamicProperty(k));
    } catch {
      continue;
    }
    if (!Array.isArray(o) || o[0] !== p.id || !SHIPS[o[1]]) continue;
    const s = ships.get(k.slice(KEY.length));
    const live = s && valid(s.e) ? s : undefined;
    const dim = live ? live.e.dimension.id : o[2];
    const at = live ? live.e.location : { x: o[3], y: o[4], z: o[5] };
    const far = dim === p.dimension.id ? Math.round(len(sub(at, p.location))) : undefined;
    out.push({ type: o[1], dim, at, far, live, close: !!live && far !== undefined && far <= NEAR });
  }
  return out;
}

export const afloat = () => [...ships.values()].filter((s) => valid(s.e));
export const captainOf = (s) => s.captain;
