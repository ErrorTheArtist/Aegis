import { world, system } from "@minecraft/server";
import { initTasks, valid, isPlayer, health, tell } from "./core.js";
import { creditsIntact, creditLine, tamperedLine } from "./credits.js";
import { initEnergy, statusHooks } from "./energy.js";
import { initCombat } from "./combat.js";
import { initDomains } from "./domains.js";
import { initCinematics } from "./cinematic.js";
import { initTechniques, awaken, useMove, MOVES, syncItems, eatFinger, useWomb, techniqueOf } from "./techniques.js";
import { initHeavenly } from "./tech_heavenly.js";
import { initTools } from "./tools.js";
import { initCurses } from "./curses.js";
import { openRecord } from "./record.js";
import { initCommands } from "./commands.js";
import { initSorcerers } from "./sorcerers.js";
import { applyStats } from "./grades.js";
import { initMahoraga } from "./mahoraga.js";
import { needsPath, askPath } from "./paths.js";
import { syncPathTag, ensureClan } from "./clans.js";
import { initCursePowers } from "./curse_powers.js";
import { initBans } from "./bans.js";
import { initServer, joined, dailyBlessing } from "./server.js";
import { initUpkeep } from "./upkeep.js";
import { initMiracles } from "./tech_miracles.js";
import { initBeasts } from "./tech_beasts.js";
import { initBrain } from "./tech_brain.js";
import { initBarriers } from "./barriers.js";
import { initMarks } from "./summon.js";

initTasks();
initEnergy();
initCombat();
initDomains();
initCinematics();
initTechniques();
initHeavenly();
initTools();
initCurses();
initCommands();
initSorcerers();
initMahoraga();
initCursePowers();
initBans();
initServer();
initUpkeep();
initMarks();
initMiracles();
initBeasts();
initBrain();
initBarriers();

function ready(p, respawn) {
  if (!valid(p)) return;
  if (techniqueOf(p)) ensureClan(p);
  syncPathTag(p);
  if (!techniqueOf(p)) {
    if (needsPath(p)) askPath(p);
    else awaken(p);
  }
  applyStats(p);
  syncItems(p);
  if (respawn) {
    try {
      health(p)?.resetToMaxValue();
    } catch {}
  }
}

world.afterEvents.playerSpawn.subscribe(({ player, initialSpawn }) => {
  system.runTimeout(() => ready(player, !initialSpawn), initialSpawn ? 60 : 5);
  if (initialSpawn) {
    joined(player);
    system.runTimeout(() => valid(player) && dailyBlessing(player), 220);
  }
  if (initialSpawn) system.runTimeout(() => valid(player) && tell(player, creditsIntact() ? creditLine() : tamperedLine()), 100);
});
system.runInterval(() => {
  if (creditsIntact()) return;
  try {
    world.sendMessage(tamperedLine());
  } catch {}
}, 2400);
statusHooks.push(() => (creditsIntact() ? "" : "§cMODIFIED COPY"));
system.runTimeout(() => {
  for (const p of world.getAllPlayers()) ready(p, false);
}, 40);

world.afterEvents.itemUse.subscribe(({ source, itemStack }) => {
  if (!isPlayer(source) || !itemStack?.typeId?.startsWith("jjk:")) return;
  const id = itemStack.typeId.slice(4);
  try {
    if (id === "jujutsu_record") openRecord(source);
    else if (id === "sukuna_finger") eatFinger(source);
    else if (id === "cursed_womb") useWomb(source);
    else if (MOVES[id]) useMove(source, id, !!(source.isSneaking && MOVES[id].alt));
  } catch {}
});
