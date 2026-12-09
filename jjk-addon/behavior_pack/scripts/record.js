// The Jujutsu Record (right-click it): your clan, technique, grade, cursed energy and fingers; every move with its cost,
// cooldown and unlock; the grade ladder; the clans; your Binding Vow; a short guide to fighting; settings; the credits;
// this server (its rules, the sanctuary, what's banned, the next event, your Daily Blessing, the Top Sorcerers) — and,
// for admins (tag jjk_admin), the Admin Panel. The credit line on its first page can't be switched off.

import { world, system } from "@minecraft/server";
import { ActionFormData, ModalFormData } from "@minecraft/server-ui";
import { show } from "./ui.js";
import { getProp, setProp, worldProp, setWorldProp, tell, valid } from "./core.js";
import { GRADES, gradeOf, gradeLabel, xpOf, nextGrade, fingersOf, maxCE, regenCE, setXp, MAX_FINGERS, dmgMult, applyStats } from "./grades.js";
import { getCE, setCE, isHeavenly } from "./energy.js";
import { TECHNIQUES, UNIVERSAL, CURSE_MOVES, rarityFor, techniqueOf, moveCost, moveBoost, setTechnique, resetCooldowns, syncItems, cooldownLeft } from "./techniques.js";
import { CLANS, OPEN, CURSE_POOL, clanOf, clanInfo, ensureClan, rollTechnique, canInherit, isCurse, syncPathTag } from "./clans.js";
import { confirmStartOver } from "./paths.js";
import { creditLine, creditPage } from "./credits.js";
import { bfChance } from "./combat.js";
import { spawnFingerBearer } from "./curses.js";
import { CAST, spawnSorcerer, nameOfCast } from "./sorcerers.js";
import { VOWS, vowOf, vowInfo, vowReadyIn, setVow } from "./vows.js";
import { spawnMahoraga } from "./mahoraga.js";
import { ADMIN_TAG, isAdmin, AUTO, on, setOn, sanctuary, setSanctuaryRadius, SANCT_R, protectedLeft, motd, nextDailyIn } from "./server.js";
import { GROUPS, groupOn, setGroup, bansLine, extraBans } from "./bans.js";
import { topSorcerers, eventInfo } from "./upkeep.js";

export { ADMIN_TAG, isAdmin };

function progress(frac, n = 20) {
  const k = Math.round(Math.max(0, Math.min(1, frac)) * n);
  return `§a${"|".repeat(k)}§8${"|".repeat(n - k)}`;
}

export async function openRecord(p) {
  const tech = TECHNIQUES[techniqueOf(p)];
  if (!tech) return tell(p, "§7Your technique hasn't awakened yet — give it a moment.");
  const g = gradeOf(p);
  const nx = nextGrade(p);
  const clan = clanInfo(p);
  const lines = [
    isCurse(p) ? `§fYou are a §4§lCursed Spirit§r §8(${clan.perk})` : `§fClan: ${clan.c}§l${clan.name}§r §8(${clan.perk})`,
    `§f${isCurse(p) ? "Disaster" : "Innate technique"}: ${tech.c}§l${tech.name}§r §8(${rarityFor(p, techniqueOf(p))}§8)`,
    `§fGrade: ${gradeLabel(p)} §7· ${xpOf(p)} XP`,
    nx.need ? `${progress(nx.frac)} §7${nx.need} XP to ${GRADES[g + 1].c}${GRADES[g + 1].name}` : "§6The strongest there is.",
    isHeavenly(p)
      ? "§fCursed energy: §enone §7(Heavenly Restriction)"
      : `§fCursed energy: §b${Math.floor(getCE(p))}/${maxCE(p)} §7(+${regenCE(p).toFixed(1)}/s · twice as fast sneaking still)`,
    `§fTechnique damage: §cx${dmgMult(p).toFixed(2)}`,
    `§fSukuna's Fingers: §4${fingersOf(p)}/${MAX_FINGERS}`,
    isHeavenly(p) ? "" : `§fBlack Flash chance: §c${Math.round(bfChance(p) * 100)}%§7 · landed ${getProp(p, "black_flashes", 0)}`,
    isCurse(p) ? `§fCurses consumed: §a${getProp(p, "exorcised", 0)} §7(devoured ${getProp(p, "devoured", 0)}) · sorcerers beaten: §a${getProp(p, "sorcerers_beaten", 0)}`
      : `§fCurses exorcised: §a${getProp(p, "exorcised", 0)} §7· sorcerers beaten: §a${getProp(p, "sorcerers_beaten", 0)}`,
    vowInfo(p) ? `§fBinding Vow: ${vowInfo(p).c}${vowInfo(p).name} §7(${vowInfo(p).gain}; ${vowInfo(p).cost})` : "§fBinding Vow: §7none",
    techniqueOf(p) === "ten_shadows" ? `§fMahoraga: ${getProp(p, "mahoraga", false) ? "§6tamed — it answers your call" : "§7untamed (the ritual is a Special Grade move)"}` : false,
    "",
    creditLine(),
  ].filter((l) => l !== false && l !== undefined);
  const pages = [
    ["§lTechnique & Moves\n§r§7costs, cooldowns, unlocks", () => movesPage(p)],
    ["§lGrades\n§r§7the road to Special Grade", () => gradesPage(p)],
    ["§lClans\n§r§7bloodlines and their techniques", () => clansPage(p)],
    ["§lBinding Vows\n§r§7give something up, get something back", () => vowsPage(p)],
    ["§lHow to Fight\n§r§7Black Flash, domains, curses", () => guidePage(p)],
    ["§lSettings", () => settingsPage(p)],
    ["§d§lCredits\n§r§7who made Jujutsu Legacy", () => back(p, "§dCredits", creditPage(), () => openRecord(p))],
    ["§lThis Server\n§r§7rules · sanctuary · events · top sorcerers", () => serverPage(p)],
  ];
  if (isAdmin(p)) pages.push(["§4§lAdmin Panel\n§r§7players · curses · server", () => adminMenu(p)]);
  const f = new ActionFormData().title("§5Jujutsu Record").body(lines.join("\n"));
  for (const [label] of pages) f.button(label);
  const r = await show(p, f);
  if (r.canceled || r.selection === undefined) return;
  return pages[r.selection]?.[1]();
}

async function back(p, title, body, then) {
  const r = await show(p, new ActionFormData().title(title).body(body).button("§l« Back"));
  if (!r.canceled) return then();
}

function moveLine(p, id, m) {
  const g = gradeOf(p);
  const cost = moveCost(p, m);
  const lock = g < m.grade ? ` §8[${GRADES[m.grade].name}]` : "";
  const parts = [];
  if (cost) parts.push(`${cost} CE`);
  if (m.hp) parts.push(`${m.hp} HP`);
  parts.push(`${m.cd}s`);
  const boost = moveBoost(m);
  if (boost > 1) parts.push(`§c×${boost} damage§7`); // (a strong move hits harder than its listed numbers)
  const cd = cooldownLeft(p, id);
  let line = `${g < m.grade ? "§8" : "§f"}${m.name}§7 — ${parts.join(" · ")}${lock}${cd > 0 ? ` §e(${cd.toFixed(0)}s)` : ""}\n§8  ${m.info}`;
  if (m.alt) { // a cursed tool's second art (sneak + right-click)
    const acd = cooldownLeft(p, `${id}~alt`);
    line += `\n§7  Sneak: §f${m.alt.name}§7 — ${m.alt.cd}s${acd > 0 ? ` §e(${acd.toFixed(0)}s)` : ""}\n§8  ${m.alt.info}`;
  }
  return line;
}

function movesPage(p) {
  const tech = TECHNIQUES[techniqueOf(p)];
  const lines = [`${tech.c}§l${tech.name}§r`, `§7${tech.blurb}`, ""];
  for (const [id, m] of Object.entries(tech.moves)) lines.push(moveLine(p, id, m));
  if (isCurse(p)) {
    lines.push("", "§4§lEvery curse");
    for (const [id, m] of Object.entries(CURSE_MOVES)) lines.push(moveLine(p, id, m));
    lines.push("§fRegeneration§7 — passive: your body heals itself, 0.5 health a second (+0.25 a grade) for 2 CE.",
      "§fBlack Flash§7 — passive: a melee hit can land as a Black Flash (x2.5, refills 30% CE).");
  } else if (!isHeavenly(p)) {
    lines.push("", "§d§lEvery sorcerer");
    for (const [id, m] of Object.entries(UNIVERSAL)) lines.push(moveLine(p, id, m));
    lines.push("§fBlack Flash§7 — passive: a melee hit can land as a Black Flash (x2.5, refills 30% CE).");
  } else {
    lines.push("", "§e§lYour body", "§7Strength (II at Grade 1), Speed, Resistance, Jump Boost; Regeneration at Semi-Grade 1.",
      "§7No domain's sure-hit can touch you. Cursed tools are weapons: hit with them, right-click for their art.");
  }
  lines.push("", "§7Grade 2 and Semi-Grade 1 moves hit 30% harder than the numbers above, Grade 1 and Special Grade moves 40%.",
    "§7Domains cost 60% of your max cursed energy and last 30% longer than listed; their sure-hit lands 60% harder. Inside your own domain your moves cost half, recharge twice as fast and hit everyone in it 25% harder. When it ends your technique burns out for 10 s.");
  return back(p, "§5Technique & Moves", lines.join("\n"), () => openRecord(p));
}

function gradesPage(p) {
  const g = gradeOf(p);
  const lines = GRADES.map((gr, i) => `${i === g ? "§l» " : "  "}${gr.c}${gr.name}§r§7 — ${gr.xp} XP`);
  lines.push("", "§fEach grade: §7+40 max cursed energy, +0.8 CE/s, +20% technique damage, +2 hearts.",
    "§fNew moves: §7third move at Grade 2 (with Simple Domain), Reverse Cursed Technique at Semi-Grade 1, your domain at Grade 1.",
    "§fSukuna's Fingers: §7+10 max CE and +2% damage each, up to 20. The Finger Bearer always drops one.",
    "", "§fXP: §7Grade 4 curse 10 · Grade 3 25 · Grade 2 60 · Grade 1 150 · Special Grade 1000 · another sorcerer 100 · any other monster 3.");
  return back(p, "§5Grades", lines.join("\n"), () => openRecord(p));
}

function clansPage(p) {
  const mine = clanOf(p);
  const lines = ["§7Your clan decides which techniques can awaken in you. The great clans' techniques run in their blood: no one born outside the clan can ever have them — and a technique's moves only work for the one who awakened it.", ""];
  for (const [id, c] of Object.entries(CLANS)) {
    if (c.curse) continue; // (the cursed aren't a clan: below)
    const techs = Object.entries(c.techniques).map(([t, pct]) => `${TECHNIQUES[t].c}${TECHNIQUES[t].name} §7${pct}%`).join("§7, ");
    lines.push(`${id === mine ? "§l» " : ""}${c.c}${c.name}§r${c.big ? " §6★ one of the Big Three" : ""} §8— born into: ${c.weight}%`);
    lines.push(`§7  ${techs || "§7no clan technique"} · §fperk: §7${c.perk}`);
  }
  const open = Object.entries(OPEN).map(([t, w]) => `${TECHNIQUES[t].c}${TECHNIQUES[t].name}§7 ${w}`).join("§7, ");
  lines.push("", `§fOtherwise (and for the clanless): §7a technique of no clan — ${open}.`);
  const disasters = Object.entries(CURSE_POOL).map(([t, w]) => `${TECHNIQUES[t].c}${TECHNIQUES[t].name}§7 ${w}`).join("§7, ");
  lines.push("", `§4Cursed Spirits§r §7(chosen on the first join, not born into) awaken a disaster — ${disasters}. Disaster Plants and Disaster Tides are theirs alone.`);
  return back(p, "§5Clans", lines.join("\n"), () => openRecord(p));
}

// Binding Vows: one at a time, changed (or broken) once every 10 minutes.
export async function vowsPage(p) {
  const mine = vowOf(p);
  const wait = vowReadyIn(p);
  const lines = ["§7A Binding Vow is a promise to yourself: give something up and get something back. You keep one at a time.",
    wait > 0 ? `§cYou can change your vow again in ${Math.ceil(wait / 60000)} min.` : "§7You can change it now — after that, not for 10 minutes.", ""];
  const ids = Object.keys(VOWS);
  for (const id of ids) {
    const v = VOWS[id];
    lines.push(`${id === mine ? "§l» " : ""}${v.c}${v.name}§r §a+ ${v.gain} §c- ${v.cost}`);
  }
  const f = new ActionFormData().title("§5Binding Vows").body(lines.join("\n"));
  for (const id of ids) f.button(`${id === mine ? "§l» " : ""}${VOWS[id].c}${VOWS[id].name}\n§r§8${VOWS[id].gain}`);
  f.button(mine ? "§lBreak your vow" : "§8(no vow)");
  f.button("§l« Back");
  const res = await show(p, f);
  if (res.canceled || res.selection === undefined) return;
  if (res.selection === ids.length + 1) return openRecord(p);
  const id = res.selection < ids.length ? ids[res.selection] : undefined;
  if (id === undefined && !mine) return vowsPage(p);
  const out = setVow(p, id);
  if (out === "wait") return tell(p, `§cA vow can't be changed again so soon — ${Math.ceil(vowReadyIn(p) / 60000)} min left.`);
  if (out === "same") return tell(p, "§7That's already your vow.");
  if (out !== "ok") return undefined;
  if (!id) return tell(p, "§7You broke your vow. §8(You can make a new one in 10 minutes.)");
  return tell(p, `§5✦ §fYou made a Binding Vow: ${VOWS[id].c}${VOWS[id].name}§f — §a${VOWS[id].gain}§f, §c${VOWS[id].cost}§f.`);
}

function guidePage(p) {
  const lines = [
    "§l§fUsing moves", "§7Right-click a move item. It costs cursed energy (CE) and recharges; the bar above your hotbar shows your CE.",
    "§7Sneak and stand still to focus: CE comes back twice as fast.", "",
    "§l§fBlack Flash", "§7Any punch or weapon hit can distort into a Black Flash: x2.5 damage, 30% of your CE back, and 30 s in the zone (+10% chance).", "",
    "§l§fDomain Expansion", "§7Grade 1. Everyone inside who isn't protected is hit by its sure-hit (60% harder than a technique) — Infinity included. Overlapping domains clash: the stronger sorcerer keeps theirs.",
    "§7Inside your own domain your technique is at its height: moves cost half as much, recharge twice as fast and hit everyone inside 25% harder. It lasts 30% longer than listed; afterwards your technique burns out for 10 s.",
    "§7Protection: Simple Domain (Grade 2), Heavenly Restriction, or your own domain. The Inverted Spear of Heaven breaks a domain by stabbing its caster.",
    "", "§l§4Cursed Spirits", "§7Players who chose the curse's path. Curses leave them alone — they grow by devouring them (Devour) and by beating sorcerers. Jujutsu High hunts them at night; Mahito, Jogo, Geto and Choso treat them as kin. Their body heals itself while it has cursed energy.",
    "§7Every domain, and Hollow Purple, opens with a cinematic of its own — for its caster and for every player it's done to: whoever is caught inside a domain (or walks in while it opens), whoever is near Hollow Purple (until it fires, so they can still dodge). You can't move or use moves while it plays. Switch it off in Settings.", "",
    "§l§fCurses", "§7Curses gather around sorcerers at night — the higher your grade, the stronger they come. At Grade 1 a Special Grade curse may come for you: the Finger Bearer. Bring friends.", "",
    "§l§fSukuna's Fingers & Cursed Wombs", "§7Eat a finger for permanent power. A Cursed Womb rerolls your innate technique — always into one your clan's blood allows.", "",
    "§l§fBinding Vows", "§7Give something up, get something back: more damage for more risk, faster moves for more CE... One vow at a time (this Record, Binding Vows).", "",
    "§l§fMahoraga", "§7At Special Grade the Ten Shadows can call the Divine General — and must beat it alone to tame it. It adapts to every kind of attack that hurts it: when its wheel turns, switch to something else.", "",
    "§l§fJujutsu High", "§7Gojo, Yuji, Megumi, Nobara, Maki, Inumaki, Panda, Nanami, Mei Mei, Todo, Yuta and Hakari fight curses, and sometimes come to help at night. Right-click one to talk — and to spar for XP (a spar can't kill you).", "",
    "§l§fVillains", "§7Sukuna, Toji, Geto, Mahito, Choso, Jogo and Naoya are bosses. At night one may come for a Grade 1 sorcerer (Sukuna only for the Special Grade — or whoever eats 15 of his fingers).",
  ];
  return back(p, "§5How to Fight", lines.join("\n"), () => openRecord(p));
}

async function settingsPage(p) {
  const f = new ModalFormData().title("§5Settings").toggle("Show the cursed energy bar", !getProp(p, "hud_off", false));
  const limitless = techniqueOf(p) === "limitless";
  if (limitless) f.toggle("Infinity (40% less damage, 2 CE a hit)", !getProp(p, "infinity_off", false));
  f.toggle("Cinematics (Hollow Purple and Domain Expansions take the camera)", !getProp(p, "cine_off", false));
  f.toggle(isCurse(p) ? "§bStart over as a Jujutsu Sorcerer§r (wipes your progress)" : "§4Start over as a Cursed Spirit§r (wipes your progress)", false);
  const r = await show(p, f);
  if (r.canceled || !r.formValues) return;
  const v = r.formValues;
  setProp(p, "hud_off", !v[0]);
  if (limitless) setProp(p, "infinity_off", !v[1]);
  const cine = v[limitless ? 2 : 1];
  if (cine !== undefined) setProp(p, "cine_off", !cine);
  tell(p, "§7Settings saved.");
  if (v[limitless ? 3 : 2] === true) await confirmStartOver(p);
}

// This server: what a player needs to know to play on it.
const span = (ms) => {
  const m = Math.ceil(ms / 60000);
  return m >= 60 ? `${Math.floor(m / 60)}h ${m % 60}m` : `${m}m`;
};
async function serverPage(p) {
  const lines = [];
  if (motd()) lines.push(`§d✦ ${motd()}`, "");
  const s = sanctuary();
  lines.push(s ? `§fSanctuary: §a${s.r} blocks around ${Math.round(s.x)}, ${Math.round(s.z)}§7 — nobody can be hurt or use a technique there, curses stay out, and you heal.`
    : "§fSanctuary: §7none");
  const b = bansLine();
  lines.push(`§fBanned: ${b ? `§c${b}` : "§anothing"}`);
  const left = protectedLeft(p);
  if (left > 0) lines.push(`§fYour newcomer protection: §a${Math.ceil(left / 60)} min left §7(no player can hurt you, or be hurt by you)`);
  if (on("daily")) lines.push(`§fDaily Blessing: §6day ${getProp(p, "daily_streak", 0)} in a row§7 · the next one in ${span(nextDailyIn())}`);
  const e = eventInfo();
  if (e) lines.push(`§fServer events: ${e}`);
  const top = topSorcerers(5);
  if (top.length) lines.push("", "§fTop Sorcerers:", ...top.map(([n, xp], i) => `§7${i + 1}. §f${n} §8· ${xp} XP`));
  return back(p, "§5This Server", lines.join("\n"), () => openRecord(p));
}

// ---------------------------------------------------------------------------
// Admin Panel
// ---------------------------------------------------------------------------
export async function adminMenu(p) {
  if (!isAdmin(p)) return tell(p, `§cAdmins only (tag ${ADMIN_TAG}).`);
  const f = new ActionFormData().title("§4Admin Panel").body("§7Jujutsu Legacy")
    .button("§lEdit a player\n§r§7clan · technique · grade · fingers")
    .button("§lSummon the Finger Bearer\n§r§7right here")
    .button("§lSummon a character\n§r§7Gojo, Sukuna, Yuji...")
    .button("§lServer settings\n§r§7curses · villains · terrain")
    .button("§lSummon Mahoraga\n§r§7a wild one (no ritual: it can't be tamed)")
    .button("§lServer automation\n§r§7bans · sanctuary · events · rewards")
    .button("§l« Back");
  const r = await show(p, f);
  if (r.canceled) return;
  if (r.selection === 0) return pickPlayer(p);
  if (r.selection === 1) {
    spawnFingerBearer(p, true);
    return tell(p, "§4The Finger Bearer has been summoned.");
  }
  if (r.selection === 2) return summonMenu(p);
  if (r.selection === 3) return serverSettings(p);
  if (r.selection === 4) {
    spawnMahoraga(p.dimension, { x: p.location.x + 4, y: p.location.y, z: p.location.z + 4 });
    return tell(p, "§6Mahoraga has been summoned.");
  }
  if (r.selection === 5) return automationPage(p);
  return openRecord(p);
}

async function summonMenu(p) {
  const ids = Object.keys(CAST);
  const f = new ActionFormData().title("§4Summon a character").body("§7Allies fight curses and spar; villains are bosses.");
  for (const id of ids) f.button(`${CAST[id].c}${nameOfCast(id)}\n§r§8${CAST[id].side === "ally" ? "Jujutsu High" : "villain"}`);
  const r = await show(p, f);
  if (r.canceled || r.selection === undefined) return;
  const who = ids[r.selection];
  const m = await show(p, new ModalFormData().title(`§4${nameOfCast(who)}`).toggle("Stay in place (for a hub)", false));
  if (m.canceled || !m.formValues) return;
  spawnSorcerer(p.dimension, who, { x: p.location.x + 2, y: p.location.y, z: p.location.z + 2 }, { stay: !!m.formValues[0] });
  tell(p, `§7Summoned ${nameOfCast(who)}.`);
}

async function pickPlayer(p) {
  const players = world.getAllPlayers().sort((a, b) => a.name.localeCompare(b.name));
  const f = new ActionFormData().title("§4Edit a player");
  for (const q of players) f.button(`${q.name}\n§7${clanInfo(q).name} · ${TECHNIQUES[techniqueOf(q)]?.name ?? "—"} · ${GRADES[gradeOf(q)].name}`);
  const r = await show(p, f);
  if (r.canceled || r.selection === undefined) return;
  return editPlayer(p, players[r.selection]);
}

const TECH_IDS = Object.keys(TECHNIQUES);
const CLAN_IDS = Object.keys(CLANS);
export async function editPlayer(p, q) {
  if (!valid(q)) return;
  const techNames = TECH_IDS.map((id) => `${TECHNIQUES[id].name}${TECHNIQUES[id].clan ? ` (${CLANS[TECHNIQUES[id].clan].name})` : ""}`);
  const f = new ModalFormData().title(`§4${q.name}`)
    .dropdown("Clan", CLAN_IDS.map((id) => CLANS[id].name), Math.max(0, CLAN_IDS.indexOf(ensureClan(q))))
    .dropdown("Innate technique (a clan technique also sets its clan)", techNames, Math.max(0, TECH_IDS.indexOf(techniqueOf(q))))
    .dropdown("Grade", GRADES.map((g) => g.name), gradeOf(q))
    .slider("Sukuna's Fingers", 0, MAX_FINGERS, 1, fingersOf(q))
    .toggle("Refill cursed energy and reset cooldowns", false)
    .toggle("Reroll their technique at random within their clan (overrides the choice above)", false);
  const r = await show(p, f);
  if (r.canceled || !r.formValues) return;
  const [ci, ti, gi, fingers, refill, reroll] = r.formValues;
  const clan = CLAN_IDS[ci];
  setProp(q, "clan", clan);
  let tech = reroll ? rollTechnique(clan, techniqueOf(q)) : TECH_IDS[ti];
  // a technique whose clan isn't theirs: the technique wins if it was just chosen, otherwise it's rerolled for the clan
  if (!canInherit(clan, tech) && tech === techniqueOf(q) && !reroll) tech = rollTechnique(clan, tech);
  if (tech !== techniqueOf(q)) setTechnique(q, tech, "reroll");
  else if (TECHNIQUES[tech].clan) setProp(q, "clan", TECHNIQUES[tech].clan);
  syncPathTag(q); // (a curse, or not)
  if (gi !== gradeOf(q)) setXp(q, GRADES[gi].xp);
  setProp(q, "fingers", Math.max(0, Math.min(MAX_FINGERS, Math.round(fingers))));
  if (refill) {
    setCE(q, maxCE(q));
    resetCooldowns(q);
  }
  applyStats(q);
  syncItems(q);
  tell(p, `§7Saved ${q.name}: ${clanInfo(q).name} clan, ${TECHNIQUES[techniqueOf(q)].name}, ${GRADES[gradeOf(q)].name}, ${fingersOf(q)} fingers.`);
}

async function serverSettings(p) {
  const f = new ModalFormData().title("§4Server settings")
    .toggle("Curses gather around sorcerers at night", worldProp("surges", true))
    .toggle("The Finger Bearer can appear on its own (Grade 1+)", worldProp("boss_spawns", true))
    .toggle("Hollow Purple destroys terrain", worldProp("terrain", false))
    .toggle("Villains appear at night near Grade 1 sorcerers", worldProp("villains", true))
    .toggle("Jujutsu High comes out at night (helps sorcerers, hunts Cursed Spirits)", worldProp("allies", true))
    .toggle("Cinematics for Hollow Purple and Domain Expansions", worldProp("cinematics", true) !== false)
    .toggle("Light effects (fewer particles, for slower devices)", worldProp("vfx_light", false) === true)
    .toggle("New players choose: Jujutsu Sorcerer or Cursed Spirit", worldProp("curse_path", true) !== false);
  const r = await show(p, f);
  if (r.canceled || !r.formValues) return;
  const v = r.formValues;
  setWorldProp("surges", !!v[0]);
  setWorldProp("boss_spawns", !!v[1]);
  setWorldProp("terrain", !!v[2]);
  setWorldProp("villains", !!v[3]);
  setWorldProp("allies", !!v[4]);
  if (v[5] !== undefined) setWorldProp("cinematics", !!v[5]);
  if (v[6] !== undefined) setWorldProp("vfx_light", !!v[6]);
  if (v[7] !== undefined) setWorldProp("curse_path", !!v[7]);
  tell(p, "§7Server settings saved.");
}

// Server automation: everything that runs the server by itself (bans.js, server.js, upkeep.js).
const AUTO_KEYS = Object.keys(AUTO);
async function automationPage(p) {
  if (!isAdmin(p)) return;
  const f = new ModalFormData().title("§4Server automation");
  for (const k of Object.keys(GROUPS)) f.toggle(`Ban ${GROUPS[k].name.toLowerCase()}`, groupOn(k));
  for (const k of AUTO_KEYS) f.toggle(AUTO[k], on(k));
  f.slider("Sanctuary radius (blocks)", 8, 64, 4, Math.max(8, Math.min(64, Number(worldProp("sanct_r", SANCT_R)) || SANCT_R)));
  f.slider("Minutes between server events", 10, 120, 5, Math.max(10, Math.min(120, Number(worldProp("events_every", 30)) || 30)));
  const r = await show(p, f);
  if (r.canceled || !r.formValues) return;
  const v = r.formValues;
  let i = 0;
  for (const k of Object.keys(GROUPS)) {
    if (v[i] !== undefined) setGroup(k, !!v[i]);
    i++;
  }
  for (const k of AUTO_KEYS) {
    if (v[i] !== undefined) setOn(k, !!v[i]);
    i++;
  }
  if (typeof v[i] === "number") setSanctuaryRadius(v[i]);
  if (typeof v[i + 1] === "number") setWorldProp("events_every", Math.round(v[i + 1]));
  tell(p, `§7Server automation saved. ${bansLine() ? `§c${bansLine()}§7.` : "§7Nothing is banned."}${extraBans().length ? ` §8(by hand: ${extraBans().join(", ")})` : ""}`);
}
