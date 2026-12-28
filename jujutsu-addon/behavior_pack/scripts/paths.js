import { CommandPermissionLevel, CustomCommandStatus, system, world } from "@minecraft/server";
import { ActionFormData, FormCancelationReason } from "@minecraft/server-ui";
import { ICON, LAYOUT, MAGIC, NAMED, NAMES, TRAIT, TRAITS, ZONE } from "./path_data.js";
import { GIFTS, chosen, pathOf, spare, swear, unspare, unswear } from "./traits.js";
import { awaken, colour } from "./awaken.js";
import { alive, later } from "./core.js";
import { pad, pic } from "./leaf.js";
import { rule } from "./rules.js";
import { disown } from "./clans.js";

const SIDES = Object.keys(TRAITS);
const SAFE = 2400;
const SLAM = 11;
const TRIES = 240;
const FIRST = 30;
const SOON = 120;
const LATE = 1200;
const NOTES = { sorcerer: "Fights curses with cursed energy", curse: "Born of fear, and fed by it" };
const TALES = {
  sorcerer: "You were born with cursed energy, and you learned to master it. You stand between people and curses.",
  curse: "Human fear gave you a body. Your wounds close by themselves, and the night belongs to you.",
};
const due = new Map();
const busy = new Set();

const cue = (p, id, volume, pitch) => {
  try {
    p.playSound(`jujutsu.fx.${id}`, { volume, pitch });
  } catch {}
};
const heading = (name, words) => `${MAGIC}${LAYOUT[name]}\u00a7r${words}`;

function fork() {
  const form = new ActionFormData().title(heading("fork", "Choose your path")).body("You choose only once");
  for (const s of SIDES) form.button(`${ZONE[s]}${pad(NAMES[s], NAMED)}\n${NOTES[s]}`, pic(ICON[s]));
  return form;
}

function vow(side) {
  const form = new ActionFormData().title(heading(side, NAMES[side])).body(TALES[side]);
  form.button(`${ZONE.vow}Become a ${NAMES[side]}`, pic(ICON[side])).button(`${ZONE.back}Both paths`);
  for (const k of TRAITS[side]) form.label(`${TRAIT[k]}${pad(GIFTS[k][0], NAMED)}${GIFTS[k][1]}`);
  return form;
}

async function present(p, make, opened) {
  for (let i = 0; i < TRIES && p.isValid; i++) {
    let open = true;
    later(SLAM, () => open && p.isValid && opened());
    const r = await make().show(p);
    open = false;
    if (r.cancelationReason !== FormCancelationReason.UserBusy) return r;
    await new Promise((go) => system.runTimeout(go, 5));
  }
  return { canceled: true };
}

async function ask(p) {
  let side;
  while (p.isValid) {
    const r = side ? await present(p, () => vow(side), () => {}) : await present(p, fork, () => cue(p, "cleave", 0.8, 0.9));
    if (r.canceled || r.selection === undefined) {
      if (!side) return undefined;
      side = undefined;
    } else if (!side) {
      side = SIDES[r.selection];
      cue(p, side === "curse" ? "omen" : "charge", 0.7, 1.2);
    } else if (r.selection === 0) return side;
    else side = undefined;
  }
  return undefined;
}

function sworn(p, side) {
  swear(p, side);
  awaken(p, side, () => {
    const gifts = TRAITS[side].map((k) => GIFTS[k][0]);
    p.sendMessage(`${colour(side)}\u2756 You are a \u00a7l${NAMES[side]}\u00a7r${colour(side)}. \u00a77${gifts.slice(0, -1).join(", ")} and ${gifts.at(-1)} are yours now. Read about them in the Jujutsu Record, under My Record.`);
  });
}

function begin(p) {
  const { id } = p;
  busy.add(id);
  spare(p, SAFE);
  const shut = (side) => {
    busy.delete(id);
    unspare(id);
    if (!p.isValid) return;
    if (side) {
      due.delete(id);
      if (!chosen(p)) sworn(p, side);
      return;
    }
    const n = (due.get(id)?.n ?? 0) + 1;
    due.set(id, { at: system.currentTick + (n <= 3 ? SOON : LATE), n });
    if (n === 1) p.sendMessage("\u00a7c\u2756 \u00a77You haven't chosen a path yet. The choice will come back, or open it with \u00a7f/jujutsu:path\u00a77.");
  };
  ask(p).then(shut, (e) => {
    console.warn(`jujutsu: path ${e}\n${e?.stack ?? ""}`);
    shut();
  });
}

export function choose(p) {
  if (!rule("path") || chosen(p) || busy.has(p.id)) return false;
  begin(p);
  return true;
}

export function again(p) {
  unswear(p);
  disown(p);
  due.set(p.id, { at: system.currentTick + 20, n: 0 });
}

system.runInterval(() => {
  if (!rule("path")) return;
  const now = system.currentTick;
  for (const p of world.getAllPlayers()) {
    if (chosen(p) || busy.has(p.id)) continue;
    if (!due.has(p.id)) due.set(p.id, { at: now + FIRST, n: 0 });
    if (now >= due.get(p.id).at && alive(p)) begin(p);
  }
}, 10);

world.afterEvents.playerLeave.subscribe(({ playerId }) => {
  due.delete(playerId);
  busy.delete(playerId);
});

system.beforeEvents.startup.subscribe(({ customCommandRegistry }) => {
  customCommandRegistry.registerCommand(
    { name: "jujutsu:path", description: "Choose your path: Jujutsu Sorcerer or Cursed Spirit", permissionLevel: CommandPermissionLevel.Any, cheatsRequired: false },
    ({ sourceEntity: p }) => {
      const no = (message) => ({ status: CustomCommandStatus.Failure, message });
      if (p?.typeId !== "minecraft:player") return no("Only a player can choose a path.");
      if (!rule("path")) return no("Paths are switched off in this world.");
      if (pathOf(p)) return no(`You are a ${NAMES[pathOf(p)]}. The choice is made once.`);
      system.run(() => choose(p));
      return { status: CustomCommandStatus.Success };
    },
  );
});
