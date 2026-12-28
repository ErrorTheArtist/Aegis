import { system, CommandPermissionLevel, CustomCommandParamType, CustomCommandStatus } from "@minecraft/server";
import { isPlayer } from "./core.js";
import { FRUITS, MAX_LEVEL, clearFruit, fruitOf, grantFruit, levelOf, setLevel } from "./fruits.js";
import { giveFruitItem, handShip, handSword, openAdmin } from "./admin.js";
import { openHub } from "./menu.js";
import { SWORDS } from "./swords.js";
import { SHIP_IDS } from "./ships.js";
import { MAX_PLV, plvOf, setPlv } from "./stats.js";

const OK = CustomCommandStatus.Success;
const FAIL = CustomCommandStatus.Failure;
const FRUIT_ENUM = "truepiece:fruit";
const SWORD_ENUM = "truepiece:sword";
const SHIP_ENUM = "truepiece:ship";

function caller(origin) {
  const e = origin.sourceEntity ?? origin.initiator;
  return isPlayer(e) ? e : undefined;
}

function each(targets, fn) {
  const list = (targets ?? []).filter(isPlayer);
  system.run(() => list.forEach(fn));
  return list.length;
}

export function registerCommands(reg) {
  reg.registerEnum(FRUIT_ENUM, Object.keys(FRUITS));
  reg.registerEnum(SWORD_ENUM, Object.keys(SWORDS));
  reg.registerEnum(SHIP_ENUM, Object.keys(SHIP_IDS));
  for (const [name, description] of [
    ["truepiece:fruit", "Open your TruePiece Logbook"],
    ["truepiece:logbook", "Open your TruePiece Logbook"],
  ]) {
    reg.registerCommand({ name, description, permissionLevel: CommandPermissionLevel.Any, cheatsRequired: false }, (origin) => {
      const p = caller(origin);
      if (!p) return { status: FAIL, message: "Only a player can open the Logbook." };
      system.run(() => openHub(p));
      return { status: OK };
    });
  }
  reg.registerCommand(
    { name: "truepiece:admin", description: "Open the TruePiece admin panel", permissionLevel: CommandPermissionLevel.GameDirectors, cheatsRequired: false },
    (origin) => {
      const p = caller(origin);
      if (!p) return { status: FAIL, message: "Only a player can open the admin panel." };
      system.run(() => openAdmin(p));
      return { status: OK };
    },
  );
  reg.registerCommand(
    {
      name: "truepiece:givefruit",
      description: "Give players a Devil Fruit item",
      permissionLevel: CommandPermissionLevel.GameDirectors,
      cheatsRequired: false,
      mandatoryParameters: [
        { name: "players", type: CustomCommandParamType.PlayerSelector },
        { name: FRUIT_ENUM, type: CustomCommandParamType.Enum },
      ],
    },
    (origin, targets, fid) => {
      if (!FRUITS[fid]) return { status: FAIL, message: `Unknown fruit: ${fid}` };
      const n = each(targets, (q) => giveFruitItem(q, fid));
      return { status: n ? OK : FAIL, message: `Gave the fruit to ${n} player(s).` };
    },
  );
  reg.registerCommand(
    {
      name: "truepiece:givesword",
      description: "Give players a sword",
      permissionLevel: CommandPermissionLevel.GameDirectors,
      cheatsRequired: false,
      mandatoryParameters: [
        { name: "players", type: CustomCommandParamType.PlayerSelector },
        { name: SWORD_ENUM, type: CustomCommandParamType.Enum },
      ],
    },
    (origin, targets, sid) => {
      if (!SWORDS[sid]) return { status: FAIL, message: `Unknown sword: ${sid}` };
      const n = each(targets, (q) => handSword(q, sid));
      return { status: n ? OK : FAIL, message: `Gave the sword to ${n} player(s).` };
    },
  );
  reg.registerCommand(
    {
      name: "truepiece:giveship",
      description: "Give players a ship",
      permissionLevel: CommandPermissionLevel.GameDirectors,
      cheatsRequired: false,
      mandatoryParameters: [
        { name: "players", type: CustomCommandParamType.PlayerSelector },
        { name: SHIP_ENUM, type: CustomCommandParamType.Enum },
      ],
    },
    (origin, targets, id) => {
      if (!SHIP_IDS[id]) return { status: FAIL, message: `Unknown ship: ${id}` };
      const n = each(targets, (q) => handShip(q, SHIP_IDS[id]));
      return { status: n ? OK : FAIL, message: `Gave the ship to ${n} player(s).` };
    },
  );
  reg.registerCommand(
    {
      name: "truepiece:setfruit",
      description: "Give players a Devil Fruit's power directly",
      permissionLevel: CommandPermissionLevel.GameDirectors,
      cheatsRequired: false,
      mandatoryParameters: [
        { name: "players", type: CustomCommandParamType.PlayerSelector },
        { name: FRUIT_ENUM, type: CustomCommandParamType.Enum },
      ],
    },
    (origin, targets, fid) => {
      if (!FRUITS[fid]) return { status: FAIL, message: `Unknown fruit: ${fid}` };
      const n = each(targets, (q) => {
        if (fruitOf(q)) clearFruit(q);
        grantFruit(q, fid);
      });
      return { status: n ? OK : FAIL, message: `${n} player(s) now have the fruit.` };
    },
  );
  reg.registerCommand(
    {
      name: "truepiece:mastery",
      description: "Set players' Devil Fruit mastery (1-100)",
      permissionLevel: CommandPermissionLevel.GameDirectors,
      cheatsRequired: false,
      mandatoryParameters: [
        { name: "players", type: CustomCommandParamType.PlayerSelector },
        { name: "level", type: CustomCommandParamType.Integer },
      ],
    },
    (origin, targets, level) => {
      if (!(level >= 1 && level <= MAX_LEVEL)) return { status: FAIL, message: `Mastery must be between 1 and ${MAX_LEVEL}.` };
      const n = each(targets, (q) => {
        if (fruitOf(q)) setLevel(q, level);
      });
      return { status: n ? OK : FAIL, message: `Mastery set to ${level} for ${n} player(s) with a fruit.` };
    },
  );
  reg.registerCommand(
    {
      name: "truepiece:level",
      description: "Set players' level (1-100), which sets their max HP and energy",
      permissionLevel: CommandPermissionLevel.GameDirectors,
      cheatsRequired: false,
      mandatoryParameters: [
        { name: "players", type: CustomCommandParamType.PlayerSelector },
        { name: "level", type: CustomCommandParamType.Integer },
      ],
    },
    (origin, targets, level) => {
      if (!(level >= 1 && level <= MAX_PLV)) return { status: FAIL, message: `Level must be between 1 and ${MAX_PLV}.` };
      const n = each(targets, (q) => setPlv(q, level));
      return { status: n ? OK : FAIL, message: `Level set to ${level} for ${n} player(s).` };
    },
  );
  reg.registerCommand(
    {
      name: "truepiece:removefruit",
      description: "Take away players' Devil Fruit power",
      permissionLevel: CommandPermissionLevel.GameDirectors,
      cheatsRequired: false,
      mandatoryParameters: [{ name: "players", type: CustomCommandParamType.PlayerSelector }],
    },
    (origin, targets) => {
      const n = each(targets, (q) => clearFruit(q));
      return { status: n ? OK : FAIL, message: `Removed the fruit from ${n} player(s).` };
    },
  );
  reg.registerCommand(
    {
      name: "truepiece:info",
      description: "Show players' Devil Fruit and mastery",
      permissionLevel: CommandPermissionLevel.GameDirectors,
      cheatsRequired: false,
      mandatoryParameters: [{ name: "players", type: CustomCommandParamType.PlayerSelector }],
    },
    (origin, targets) => {
      const list = (targets ?? []).filter(isPlayer);
      const lines = list.map((q) => `${q.name}: level ${plvOf(q)}, ${FRUITS[fruitOf(q)]?.title ?? "no fruit"}§r, mastery ${fruitOf(q) ? levelOf(q) : "-"}`);
      return { status: list.length ? OK : FAIL, message: lines.join("\n") || "No players found." };
    },
  );
}

system.beforeEvents.startup.subscribe(({ customCommandRegistry }) => registerCommands(customCommandRegistry));
