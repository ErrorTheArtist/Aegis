import { world, system } from "@minecraft/server";
import { getRyo } from "./currency.js";

const BUCKETS = 50;
const titles = new Map();
const lastSent = new Map();
let api;

const code = (b) => String.fromCharCode(97 + Math.floor(b / 26)) + String.fromCharCode(97 + (b % 26));
const bucket = (cur, max) => code(Math.max(0, Math.min(BUCKETS, Math.round((cur / Math.max(1, max)) * BUCKETS))));

export function showTitle(player, text, opts = {}) {
  if (!player) return;
  const fadeIn = opts.fadeInDuration ?? 10;
  const stay = opts.stayDuration ?? 70;
  const fadeOut = opts.fadeOutDuration ?? 20;
  titles.set(player.id, { text: String(text), subtitle: opts.subtitle ?? "", until: system.currentTick + fadeIn + stay + fadeOut, fadeIn, stay, fadeOut });
  try {
    player.onScreenDisplay.setTitle(String(text), { subtitle: opts.subtitle ?? "", fadeInDuration: fadeIn, stayDuration: stay, fadeOutDuration: fadeOut });
  } catch {}
  lastSent.delete(player.id);
}

function encode(player) {
  let hp = 20;
  let hpMax = 20;
  try {
    const h = player.getComponent("minecraft:health");
    hp = Math.max(0, Math.ceil(h.currentValue));
    hpMax = Math.max(1, Math.round(h.effectiveMax));
  } catch {}
  const ck = Math.floor(api.getChakra(player));
  const ckMax = Math.round(api.getMaxChakra(player));
  const { xp, need, points } = api.xpInfo(player);
  const xpCode = need > 0 ? bucket(xp, need) : code(BUCKETS);
  return {
    title: "AEG" + bucket(hp, hpMax) + xpCode + "§f" + `HP ${hp}/${hpMax}`,
    subtitle: "AEC" + bucket(ck, ckMax) + "§f" + `CK ${ck}/${ckMax}\n§eLevel ${api.getLevel(player)}\n§f${need > 0 ? `${xp}/${need} XP` : "MAX"}\n§6Points ${points}\n§6Ryō ${getRyo(player).toLocaleString("en-US")}` +
      `\n§cBounty ${Math.floor(api.getBounty?.(player) ?? 0).toLocaleString("en-US")}\n§eHonor ${Math.floor(api.getHonor?.(player) ?? 0).toLocaleString("en-US")}`,
  };
}

function send(player, force = false) {
  const t = titles.get(player.id);
  if (t && system.currentTick <= t.until) return;
  if (t) titles.delete(player.id);
  const { title, subtitle } = encode(player);
  const str = title + "|" + subtitle;
  const last = lastSent.get(player.id);
  const now = system.currentTick;
  if (!force && last && last.str === str && now - last.tick < 40) return;
  try {
    player.onScreenDisplay.setTitle(title, { subtitle, fadeInDuration: 0, stayDuration: 100, fadeOutDuration: 0 });
    lastSent.set(player.id, { str, tick: now });
  } catch {}
}

export function initHud(helpers) {
  api = helpers;
  system.runInterval(() => {
    for (const player of world.getAllPlayers()) send(player);
  }, 3);
  world.afterEvents.playerSpawn.subscribe(({ player }) => send(player, true));
}
