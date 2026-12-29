import { world, system, CommandPermissionLevel, CustomCommandStatus } from "@minecraft/server";
import { CHAPTERS, SEAL_NAMES, SKILL_ICON } from "./record_data.js";
import { Leaf, follow, pic } from "./leaf.js";
import { NEEDED, RESIST, cast, closest, everyone, kinds, stateOf } from "./mahoraga.js";
import { SKILLS } from "./mahoraga_skills.js";
import { BLESSING, SEALS, SIX, deeds, earned } from "./deeds.js";
import { PREFS, RULES, operator, pref, rule, ruleName, turnPref, turnRule } from "./rules.js";
import { alive, dist, later } from "./core.js";
import { BOOK, tidy } from "./book.js";
import { call } from "./wheel.js";
import { ICON, NAMES as PATHS, TRAITS } from "./path_data.js";
import { GIFTS, PRICE, REFUND, daySworn, pathOf } from "./traits.js";
import { energyOf, mostOf } from "./energy.js";
import { again, choose } from "./paths.js";
import { CLANS, birth, bornOn, clanOf, craftOf, disown, eyesOf, seeWith } from "./clans.js";
import { ARTS, burn, carried, carry, known, price, waits } from "./arts.js";
import { EYES } from "./limitless_data.js";

const NAMES = { mahoraga: "Mahoraga", record: "My Record", seals: "Seals", sorcerers: "Sorcerers", guide: "Guide", settings: "Settings", operator: "Operator", credits: "Credits" };
const NOTES = {
  mahoraga: "The Divine General and his six skills",
  record: "Your battles in numbers",
  seals: "Twelve deeds to earn",
  sorcerers: "Everyone in this world",
  guide: "How to fight, and how to win",
  settings: "The Record, your way",
  operator: "Rules of this world",
  credits: "Who made this",
};
export const PAGES = {};
const ALL = Object.keys(SEALS);

const num = (n) => String(Math.round(n ?? 0)).replace(/\B(?=(\d{3})+(?!\d))/g, ",");
const times = (n) => (!n ? "Never" : n === 1 ? "once" : n === 2 ? "twice" : `${num(n)} times`);
const many = (n, one, more = `${one}s`) => `${num(n)} ${n === 1 ? one : more}`;
export function clock(ticks) {
  const s = Math.max(1, Math.round(ticks / 20));
  return s < 60 ? `${s} s` : `${Math.floor(s / 60)} min ${s % 60} s`;
}

const chapters = (p) => (operator(p) ? CHAPTERS : [...CHAPTERS.slice(0, -1), "credits"]);
const icon = (name) => pic(`icon_${name}`);
const art = (id) => `textures/items/jujutsu/${id}`;
const go = (p, name, ...rest) => () => PAGES[name](p, ...rest);

function leaf(p, chapter, head, title, picture, body) {
  const out = new Leaf(head, title, picture, body);
  out.chapter = chapter;
  return out;
}

function turn(p, page, back, how) {
  for (const n of chapters(p)) page.put(n === page.chapter ? "here" : "tab", NAMES[n], icon(n), go(p, n));
  if (back) page.back(back);
  return page.open(p, how);
}

PAGES.contents = (p, how) => {
  const page = leaf(p, "contents", "contents", "Jujutsu Record");
  const [first, ...rest] = chapters(p);
  page.put("hero", `${NAMES[first]}\n${NOTES[first]}`, icon(first), go(p, first));
  rest.forEach((n, i) => page.put(`tile${1 + Math.floor(i / 2)}`, `${NAMES[n]}\n${NOTES[n]}`, icon(n), go(p, n)));
  return turn(p, page, undefined, how);
};

const SKILL_PAGES = {
  extermination: {
    note: "A blade of holy light",
    facts: [["Damage", "26"], ["Reach", "Up to 14 blocks"], ["Recharge", "12 s"]],
    text: "The blade on his arm ignites, grows over eleven blocks long and comes down, splitting the ground in a line. The undead and Cursed Spirits take twice the damage.",
    dodge: "Step to the side of the line.",
  },
  severance: {
    note: "A cut that tears space",
    facts: [["Damage", "22"], ["Reach", "6 to 32 blocks"], ["Recharge", "14 s"]],
    text: "The sky goes dark, and he throws a cut that tears space open as it flies.",
    dodge: "Step aside, or put a wall between you.",
  },
  whirl: {
    note: "Two turns and a wall of wind",
    facts: [["Damage", "15 a turn"], ["Reach", "Up to 9 blocks"], ["Recharge", "10 s"]],
    text: "He spins twice with a blade of light, and the wind throws back whatever it reaches.",
    dodge: "Run out of the ring on the ground.",
  },
  descent: {
    note: "He falls out of the sky",
    facts: [["Damage", "26, 9 at the edge"], ["Reach", "8 to 30 blocks"], ["Recharge", "14 s"]],
    text: "He leaps some ten blocks up, then falls blade first onto the golden ring. He leaves this skill out under a low roof.",
    dodge: "Leave the ring before he lands.",
  },
  uproot: {
    note: "A boulder, thrown at you",
    facts: [["Damage", "20, 12 near it"], ["Reach", "9 to 34 blocks"], ["Recharge", "12 s"]],
    text: "He tears a boulder out of the ground and throws it at the spot you are heading for.",
    dodge: "Change direction, or put a wall between you.",
  },
  judgement: {
    note: "The wheel opens in the sky",
    facts: [["Damage", "14, 30 at the end"], ["Reach", "Up to 30 blocks"], ["Recharge", "48 s"]],
    text: "Only below half health. At each of the eight notches of a golden wheel, pillars of light fall. Then all of its light comes down at once.",
    dodge: "Watch the rings on the ground and keep moving.",
  },
};

PAGES.mahoraga = (p) => {
  const d = deeds(p);
  const near = closest(p);
  const page = leaf(p, "mahoraga", "mahoraga", "Mahoraga", "print.mahoraga",
    "The Divine General. A golden wheel turns above him, and with each turn he learns what hurt him. Nothing works on him for long.");
  const h = near?.getComponent("minecraft:health");
  page.fact("Health", h ? `${num(h.currentValue)} of ${num(h.effectiveMax)} now` : "800").fact("Blow", "16 before armour").fact("Reward", "500 experience");
  page.fact("Skills you saw", `${SIX.filter((n) => d.seen[n]).length} of 6`);
  if (near) page.card("The wheel now", "What he has learned so far", icon("turn"), go(p, "wheel"));
  for (const n of SIX) page.card(SKILLS[n].title, SKILL_PAGES[n].note, SKILL_ICON[n], go(p, "skill", n));
  page.card("Adaptation", "How the wheel learns", SKILL_ICON.adapt, go(p, "adapt"));
  return turn(p, page, go(p, "contents"));
};

PAGES.skill = (p, name) => {
  const k = SKILL_PAGES[name];
  const d = deeds(p);
  const page = leaf(p, "mahoraga", name, SKILLS[name].title, `print.${name}`, `${k.text}\n\n\u00a74\u00a7lTo escape\u00a7r\n${k.dodge}`);
  for (const [what, how] of k.facts) page.fact(what, what === "Damage" ? how.replace(/\d+/g, (n) => num(n * rule("damage"))) : how);
  page.fact("You saw it", d.seen[name] ? times(d.seen[name]) : "Not yet").fact("It hit you", times(d.struck[name]));
  if (operator(p) && closest(p)) page.act("Make him use it", () => command(p, name));
  const next = SIX[(SIX.indexOf(name) + 1) % SIX.length];
  page.act("Next skill", go(p, "skill", next));
  return turn(p, page, go(p, "mahoraga"));
};

PAGES.adapt = (p) => {
  const page = leaf(p, "mahoraga", "adapt", "Adaptation", "print.adapt",
    `He sorts everything that hurts him into kinds: blows, projectiles, fire, explosions and sorcery. Infinity, which stops his own blows, is one more.\n\nAfter ${NEEDED} damage of one kind he stops, and the wheel turns. Each turn also heals him and makes him forget part of the other kinds.\n\n\u00a74\u00a7lTo win\u00a7r\nChange weapons.`);
  page.fact("First turn", `${pct(1)} less damage`).fact("Second turn", `${pct(2)} less damage`).fact("Third turn", `${pct(3)} less damage`).fact("Each turn", "heals him 5%");
  page.fact("Learned from you", times(deeds(p).turns));
  if (closest(p)) page.act("The wheel now", go(p, "wheel"));
  return turn(p, page, go(p, "mahoraga"));
};

const pct = (lv) => `${Math.round(RESIST[lv] * 100)}%`;
const KIND_NAMES = { blows: "Blows", projectiles: "Projectiles", fire: "Fire", explosions: "Explosions", sorcery: "Sorcery", infinity: "Infinity" };

PAGES.wheel = (p) => {
  const near = closest(p);
  if (!near) return PAGES.mahoraga(p);
  const s = stateOf(near);
  const page = leaf(p, "mahoraga", "adapt", "The wheel now", "print.adapt", "What the one near you has learned, and how close he is to learning more.");
  for (const k of kinds) {
    const a = s?.adapt[k] ?? { lv: 0, sum: 0 };
    page.row(KIND_NAMES[k], a.lv >= RESIST.length - 1 ? `${pct(a.lv)} less, all he can` : `${a.lv ? `${pct(a.lv)} less, ` : ""}${Math.floor(a.sum)}/${NEEDED}`);
  }
  const h = near.getComponent("minecraft:health");
  page.fact("Health", `${num(h.currentValue)} of ${num(h.effectiveMax)}`).fact("Learned from you", times(deeds(p).turns));
  if (!rule("adapt")) page.body = "Adaptation is switched off in this world.";
  page.act("Look again", go(p, "wheel"));
  return turn(p, page, go(p, "mahoraga"));
};

function numbers(page, d) {
  page.row("Damage dealt", num(d.dealt)).row("Hardest blow", num(d.best)).row("Blows landed", num(d.hits)).row("Damage taken", num(d.taken));
  page.row("Victories", num(d.wins)).row("Won alone", num(d.solo)).row("Fastest victory", d.quick ? clock(d.quick) : "None yet").row("Defeats", num(d.falls)).row("Turns of the wheel", num(d.turns));
}

PAGES.record = (p) => {
  const d = deeds(p);
  const page = leaf(p, "record", "record", p.name, "portrait");
  if (rule("path")) {
    const side = pathOf(p);
    if (side) page.card("Your path", PATHS[side], pic(ICON[side]), go(p, "path"));
    if (craftOf(p)) page.card("Your clan", `${CLANS[clanOf(p)].name}, ${CLANS[clanOf(p)].craft}`, art("infinity_open"), go(p, "clan"));
    if (!side) page.card("Choose your path", "Jujutsu Sorcerer or Cursed Spirit", pic(ICON.sorcerer), () => void later(5, () => choose(p)));
  }
  numbers(page, d);
  page.fact("Name", p.name).fact("Seals", `${earned(p).length} of ${ALL.length}`).fact("Skills seen", `${SIX.filter((n) => d.seen[n]).length} of 6`);
  return turn(p, page, go(p, "contents"));
};

PAGES.path = (p) => {
  const side = pathOf(p);
  if (!side) return PAGES.record(p);
  const text = TRAITS[side].map((k) => `\u00a74\u00a7l${GIFTS[k][0]}\u00a7r\n${GIFTS[k][1]}.`).join("\n\n");
  const page = leaf(p, "record", "path", PATHS[side], `still.${side}`, text);
  page.fact("Cursed energy", `${num(Math.floor(energyOf(p)))} of ${num(mostOf(p))}`).fact("You are a", PATHS[side]).fact("Since", `Day ${num(daySworn(p) ?? 1)}`);
  if (craftOf(p)) page.act("Your clan", go(p, "clan"));
  if (operator(p)) {
    page.act("Choose again", () => {
      again(p);
      return undefined;
    });
  }
  return turn(p, page, go(p, "record"));
};

const ART_PAGES = {
  infinity: {
    facts: [["Lasts", "Until you close it"]],
    text: "The space between you and everything else never ends. Blows, skills, arrows, explosions, falls, fire, water and poison all stop before they touch you, and monsters that come close slow down.\n\nIt never runs out and costs nothing more once it is open. Use it again to close it.",
    tip: "Only three powers pass it: a domain, Mahoraga's World-Severing Slash, and Mahoraga once his wheel has turned for Infinity.",
  },
  blue_step: {
    facts: [["Reach", "Up to 24 blocks"]],
    text: "The space ahead folds, and you stand where you were looking. You land softly.",
    tip: "Look at the ground or a wall to stop there.",
  },
  lapse_blue: {
    facts: [["Damage", "3 at a time, then 12"], ["Pulls from", "8 blocks"], ["Lasts", "3 s"]],
    text: "A star of pure attraction. It drags in everyone around it, and what lies on the ground, then collapses.",
    tip: "It follows your eyes. Sweep it through a crowd.",
  },
  reversal_red: {
    facts: [["Damage", "22, 11 at the edge"], ["Reach", "Up to 34 blocks"]],
    text: "The opposite of Blue: a bolt at your fingertip that throws away whatever it meets.",
    tip: "The closer they are to the middle, the farther they fly.",
  },
  hollow_purple: {
    facts: [["Damage", "44"], ["Reach", "42 blocks"]],
    text: "Blue in one hand, Red in the other. Joined, they erase what stands in their way. It passes through walls and never breaks a block.",
    tip: "It takes two seconds and slows you down. Keep your aim.",
  },
  unlimited_void: {
    facts: [["Damage", "4 a second"], ["Lasts", "8 s, 13 blocks around"]],
    text: "Your domain. It has no end and no way out. Everyone inside is given all there is to know, and can't move, strike or use a skill. Not even Infinity shields them.\n\nWhen it closes, your technique is burnt out for 15 s.",
    tip: "Sneak to skip its film. Only you can move inside. Not even Mahoraga breaks out, but his wheel turns for it afterwards.",
  },
};

PAGES.clan = (p) => {
  const clan = CLANS[clanOf(p)];
  if (!clan) return PAGES.record(p);
  const seer = eyesOf(p);
  const page = leaf(p, "record", clanOf(p), clan.name, `still.${clanOf(p)}`);
  for (const id of known(p)) page.card(ARTS[id].title, `${price(p, id)} energy${carried(p, id) ? "" : ", put away"}`, art(id), go(p, "art", id));
  if (clan.eyes) page.card("The Six Eyes", seer ? "Open" : "Closed", art("infinity_open"), go(p, "eyes"));
  page.fact("Technique", clan.craft).fact("Six Eyes", seer ? "Open" : "Closed").fact("Born", `Day ${num(bornOn(p) ?? 1)}`);
  page.fact("Burnt out", burn(p) ? `for ${clock(burn(p))}` : "No");
  if (operator(p)) page.act("Change the clan", go(p, "blood", p.id));
  return turn(p, page, go(p, "record"));
};

PAGES.art = (p, id, how) => {
  if (!known(p).includes(id)) return PAGES.clan(p);
  const k = ART_PAGES[id];
  const a = ARTS[id];
  const page = leaf(p, "record", id, a.title, `print.${id}`, `${k.text}\n\n\u00a74\u00a7lHint\u00a7r\n${k.tip}`);
  page.fact("Energy", `${price(p, id)}`).fact("Recharge", waits(p, id) ? `${clock(a.cool)}, ${clock(waits(p, id))} left` : clock(a.cool));
  for (const [what, says] of k.facts) page.fact(what, what === "Damage" ? says.replace(/\d+/g, (n) => num(n * rule("damage"))) : says);
  page.act(carried(p, id) ? "Put this skill away" : "Carry this skill", () => {
    carry(p, id, !carried(p, id));
    return PAGES.art(p, id, STILL);
  });
  const all = known(p);
  page.act("Next skill", go(p, "art", all[(all.indexOf(id) + 1) % all.length]));
  return turn(p, page, go(p, "clan"), how);
};

PAGES.eyes = (p) => {
  const clan = CLANS[clanOf(p)];
  if (!clan?.eyes) return PAGES.record(p);
  const page = leaf(p, "record", "six_eyes", "The Six Eyes", `still.${clanOf(p)}`,
    `Eyes that see cursed energy down to its smallest grain. With them nothing is wasted.\n\nYour skills cost ${EYES.cost * 100}% of their energy, and it comes back ${Math.round((EYES.pace - 1) * 100)}% faster.\n\n\u00a74\u00a7lTo open them\u00a7r\nOne in ${EYES.odds} is born with them. The others open them by defeating Mahoraga.`);
  page.fact("Your eyes", eyesOf(p) ? "Open" : "Closed").fact("Skills cost", eyesOf(p) ? "Half" : "In full").fact("Your victories", num(deeds(p).wins));
  return turn(p, page, go(p, "clan"));
};

PAGES.blood = (p, id, how) => {
  const q = world.getAllPlayers().find((x) => x.id === id);
  if (!operator(p) || !q) return PAGES.contents(p);
  const back = id === p.id ? go(p, "record") : go(p, "person", id);
  const c = clanOf(q);
  const page = leaf(p, "operator", "operator", "Clan", "still.operator", pathOf(q) === "sorcerer" ? "" : "Only a Jujutsu Sorcerer can belong to a clan.");
  page.fact("Name", q.name).fact("Path", pathOf(q) ? PATHS[pathOf(q)] : "None yet").fact("Clan", c ? CLANS[c].name : "None").fact("Six Eyes", eyesOf(q) ? "Open" : "Closed");
  const change = (f) => () => {
    if (operator(p) && q.isValid) f();
    return PAGES.blood(p, id, STILL);
  };
  if (pathOf(q) === "sorcerer") {
    for (const [k, clan] of Object.entries(CLANS)) if (k !== c) page.card(`Give the ${clan.name}`, clan.craft, art("infinity_open"), () => {
      if (operator(p) && q.isValid) later(5, () => q.isValid && birth(q, k));
      return undefined;
    });
    if (CLANS[c]?.eyes) page.card(eyesOf(q) ? "Close the Six Eyes" : "Open the Six Eyes", eyesOf(q) ? "Skills cost in full" : "Skills cost half", pic(eyesOf(q) ? "switch_on" : "switch_off"), change(() => seeWith(q, !eyesOf(q))));
    if (c) page.card("Take the clan away", "Its technique goes with it", icon("operator"), change(() => disown(q, true)));
  }
  return turn(p, page, back, how);
};

PAGES.seals = (p) => {
  const d = deeds(p);
  const page = leaf(p, "seals", "seals", "Seals", "still.seals");
  ALL.forEach((k, i) => page.put(`seal${1 + Math.floor(i / 4)}`, SEAL_NAMES[k], pic(d.seals[k] ? `seal_${k}` : `seal_${k}_no`), go(p, "seal", k)));
  const n = earned(p).length;
  page.fact("Earned", `${n} of ${ALL.length}`);
  const last = ALL.filter((k) => d.seals[k]).sort((a, b) => d.seals[b] - d.seals[a])[0];
  page.fact("Latest", last ? SEAL_NAMES[last] : "None yet");
  const left = ALL.find((k) => !d.seals[k]);
  page.fact("Next to try", left ? SEAL_NAMES[left] : "All earned");
  return turn(p, page, go(p, "contents"));
};

const PROGRESS = {
  witness: (d) => `${SIX.filter((n) => d.seen[n]).length} of 6`,
  power: (d) => `${num(Math.min(10000, d.dealt))} of 10,000`,
  swift: (d) => (d.quick ? `Best: ${clock(d.quick)}` : "No victory yet"),
};

PAGES.seal = (p, key) => {
  const d = deeds(p);
  const day = d.seals[key];
  const page = leaf(p, "seals", "seals", SEAL_NAMES[key], day ? `stamp.${key}` : `stamp.${key}.no`, `\u00a7l${SEAL_NAMES[key]}\u00a7r\n\n${SEALS[key]}`);
  page.fact("Seal", SEAL_NAMES[key]).fact("Stamped", day ? `Day ${num(day)}` : "Not yet");
  if (PROGRESS[key]) page.fact("Progress", PROGRESS[key](d));
  const i = ALL.indexOf(key);
  page.act("Next seal", go(p, "seal", ALL[(i + 1) % ALL.length]));
  page.act("Previous seal", go(p, "seal", ALL[(i + ALL.length - 1) % ALL.length]));
  return turn(p, page, go(p, "seals"));
};

const kin = (q) => (clanOf(q) ? `${CLANS[clanOf(q)].name}, ` : (({ sorcerer: "Sorcerer, ", curse: "Curse, " })[pathOf(q)] ?? ""));
const summary = (q) => `${kin(q)}${many(earned(q).length, "seal")}, ${many(deeds(q).wins, "victory", "victories")}`;

const crowd = (all) => {
  const curses = all.filter((q) => pathOf(q) === "curse").length;
  const rest = all.length - curses;
  return [rest && many(rest, "sorcerer"), curses && many(curses, "curse")].filter(Boolean).join(", ");
};

PAGES.sorcerers = (p) => {
  const all = world.getAllPlayers().sort((a, b) => earned(b).length - earned(a).length || deeds(b).dealt - deeds(a).dealt);
  const page = leaf(p, "sorcerers", "sorcerers", "Sorcerers", "still.sorcerers");
  for (const q of all) page.card(q.id === p.id ? `${q.name} (you)` : q.name, summary(q), pathOf(q) ? pic(ICON[pathOf(q)]) : icon("person"), q.id === p.id ? go(p, "record") : go(p, "person", q.id));
  page.fact("Here now", crowd(all)).fact("Most seals", all[0]?.name ?? "Nobody");
  const strong = [...all].sort((a, b) => deeds(b).dealt - deeds(a).dealt)[0];
  page.fact("Most damage", strong?.name ?? "Nobody");
  return turn(p, page, go(p, "contents"));
};

PAGES.person = (p, id) => {
  const q = world.getAllPlayers().find((x) => x.id === id);
  if (!q) return PAGES.sorcerers(p);
  const page = leaf(p, "sorcerers", "sorcerers", q.name, "still.sorcerers");
  numbers(page, deeds(q));
  page.fact("Name", q.name);
  if (pathOf(q)) {
    page.fact("Path", PATHS[pathOf(q)]);
    if (operator(p)) {
      page.act("Let them choose again", () => {
        if (operator(p) && q.isValid) again(q);
        return PAGES.person(p, id);
      });
      if (pathOf(q) === "sorcerer") page.act("Their clan", go(p, "blood", id));
    }
  }
  page.fact("Seals", `${earned(q).length} of ${ALL.length}`).fact("Skills seen", `${SIX.filter((n) => deeds(q).seen[n]).length} of 6`);
  return turn(p, page, go(p, "sorcerers"));
};

const TOPICS = {
  meet: ["Meeting him", "Where Mahoraga comes from",
    "He comes when his wheel calls him. Hold Mahoraga's Wheel and use it on open ground.\n\nWhen he falls he leaves a wheel behind, so you can call him again. The first one is in the creative inventory.\n\nHe sees you from 32 blocks away."],
  fight: ["The fight", "His blows, and when they land",
    "Up close he attacks in a cycle of three: a slash from above, a wide backhand and a ground smash. Each winds up for half a second. Step back in that moment.\n\nHe can't be knocked back, and falls don't hurt him."],
  skills: ["His skills", "Read the ground, not the blade",
    "He picks the skill that suits the distance between you, every few seconds, and faster below half health.\n\nMost of them mark the ground first. Leave the mark, or put a wall between you."],
  wheel: ["Beating the wheel", "Why your sword stops working",
    `After ${NEEDED} damage of one kind he adapts to it. Carry a sword, a bow and something that burns or explodes, and change before the wheel turns.`],
  paths: ["The two paths", "Jujutsu Sorcerer or Cursed Spirit",
    `Everyone chooses a path when they first arrive.\n\n\u00a74\u00a7lJujutsu Sorcerer\u00a7r\n${TRAITS.sorcerer.map((k) => GIFTS[k][0]).join(", ")}.\n\n\u00a74\u00a7lCursed Spirit\u00a7r\n${TRAITS.curse.map((k) => GIFTS[k][0]).join(", ")}.\n\nThe choice is made once. Yours is under My Record.`],
  energy: ["Cursed energy", "What your gifts run on",
    `The blue or violet bar. Gifts take from it:\n${GIFTS.ward[0]}: ${PRICE.ward} a blow\n${GIFTS.exorcist[0]}: ${PRICE.exorcist} a blow\n${GIFTS.regrowth[0]}: ${PRICE.regrowth} a heart\n${GIFTS.night[0]}: ${PRICE.night} a blow\n\nSkills show their price in the Record. When it is empty they all rest. It comes back by itself, twice as fast out of a fight. A ${GIFTS.flash[0]} returns ${REFUND}.\n\nEach seal you earn adds ${BLESSING} to your limit.`],
  clans: ["The clans", "Born into a technique",
    `A Jujutsu Sorcerer is born into a clan, and its technique is in their blood.\n\n\u00a74\u00a7l${CLANS.gojo.name}\u00a7r\n${CLANS.gojo.craft}: Infinity, Blue Step, Blue, Red, Hollow Purple and Unlimited Void. Some are born with the Six Eyes.\n\nThe skills come to your inventory. Hold one and use it. Your clan is under My Record, where you can also put skills away.`],
  domain: ["Domains", "The peak of a technique",
    "A domain closes a space around its master. What happens inside can't be missed or stopped, and nobody leaves until it closes or they die.\n\nUnlimited Void opens as a film, for you and everyone caught. Sneak to skip it, or switch it off in Settings.\n\nIt falls when its master dies, and it burns out their technique: for a while no skill of theirs works.\n\nIt needs open sky far above, and no other domain nearby."],
  bars: ["Your bars", "What the corner shows",
    "Red is health: green while poisoned, grey while withering, with a golden rim while absorption shields you. Below it are cursed energy, hunger and armour.\n\nThe ring around your emblem fills toward your next level.\n\nA sealed bar means you have no path yet."],
  seals: ["Seals", "Twelve deeds, twelve stamps",
    "Each seal is a deed against Mahoraga. Pale seals are still to be earned. Choose one to read what it asks.\n\nYour seals and numbers stay with you in this world."],
  book: ["This Record", "Opening it, and keeping it",
    "Hold the Record and use it to open it. It can't be dropped, and it stays with you when you die.\n\nYou can also open it with\n\u00a74/jujutsu:record\u00a7r\n\nIn Settings you can choose not to carry it."],
};

const basics = (page) => page.fact("Health", "800").fact("He sees you from", "32 blocks").fact("A blow lands after", "half a second");

const MARKS = { energy: "flash", bars: "ward" };
const CRAFTS = { clans: "infinity_open", domain: "unlimited_void" };

PAGES.guide = (p) => {
  const page = leaf(p, "guide", "guide", "Guide", "still.guide");
  for (const [k, [name, note]] of Object.entries(TOPICS)) page.card(name, note, CRAFTS[k] ? art(CRAFTS[k]) : MARKS[k] ? pic(ICON[MARKS[k]]) : icon({ meet: "mahoraga", fight: "record", skills: "mahoraga", wheel: "turn", paths: "person", seals: "seals", book: "guide" }[k]), go(p, "topic", k));
  if (operator(p)) page.card("Credits", NOTES.credits, icon("credits"), go(p, "credits"));
  basics(page);
  return turn(p, page, go(p, "contents"));
};

PAGES.topic = (p, key) => {
  const [name, , text] = TOPICS[key];
  const page = leaf(p, "guide", "guide", name, key === "clans" ? "still.gojo" : key === "domain" ? "print.unlimited_void" : "still.guide", `\u00a7l${name}\u00a7r\n\n${text}`);
  if (key === "clans") page.fact("Clans", num(Object.keys(CLANS).length)).fact("Techniques", CLANS.gojo.craft).fact("Born with the Six Eyes", `1 in ${EYES.odds}`);
  else if (key === "domain") page.fact("Unlimited Void", "8 s").fact("Burnt out for", "15 s").fact("Way out", "None");
  else basics(page);
  const list = Object.keys(TOPICS);
  const next = list[(list.indexOf(key) + 1) % list.length];
  page.act(`Next: ${TOPICS[next][0]}`, go(p, "topic", next));
  return turn(p, page, go(p, "guide"));
};

const STILL = { still: true, quiet: true };

PAGES.settings = (p, how) => {
  const page = leaf(p, "settings", "settings", "Settings", "still.settings");
  for (const [k, r] of Object.entries(PREFS)) {
    if (k === "book" && !rule("book")) continue;
    const on = pref(p, k);
    page.card(r.title, on ? r.on : r.off, pic(on ? "switch_on" : "switch_off"), () => {
      turnPref(p, k);
      if (k === "book") tidy(p);
      return PAGES.settings(p, STILL);
    });
  }
  page.fact("Open it with", "/jujutsu:record").fact("Your settings", "in this world");
  return turn(p, page, go(p, "contents"), how);
};

function summon(p) {
  const why = call(p);
  return why ? PAGES.operator(p, STILL, why) : undefined;
}

function dismiss(p) {
  const near = closest(p);
  if (!near) return PAGES.operator(p, STILL, "No Mahoraga is near you.");
  near.remove();
  return PAGES.operator(p, STILL, "He is gone.");
}

function command(p, name) {
  const near = closest(p);
  if (!near) return PAGES.operator(p, STILL, "No Mahoraga is near you.");
  if (!cast(near, name)) return PAGES.operator(p, STILL, "He is already using a skill. Try again in a moment.");
  return undefined;
}

PAGES.command = (p) => {
  if (!operator(p)) return PAGES.contents(p);
  const page = leaf(p, "operator", "operator", "Choose a skill", "still.operator", "The nearest Mahoraga uses the one you choose, and the Record closes so you can watch.");
  for (const n of [...SIX, "adapt"]) page.card(SKILLS[n].title, SKILL_PAGES[n]?.note ?? "The wheel turns", SKILL_ICON[n], () => command(p, n));
  const near = closest(p);
  page.fact("Nearest", near ? `${Math.round(dist(near.location, p.location))} blocks away` : "None near you");
  return turn(p, page, go(p, "operator"));
};

PAGES.operator = (p, how, word = "") => {
  if (!operator(p)) return PAGES.contents(p);
  const near = closest(p);
  const page = leaf(p, "operator", "operator", "Operator", "still.operator", word);
  page.card("Summon Mahoraga", "He appears in front of you", icon("mahoraga"), () => summon(p));
  if (near) {
    page.card("Make him use a skill", "Choose one and watch", icon("turn"), go(p, "command"));
    page.card("Send him away", "Removes the nearest one", icon("operator"), () => dismiss(p));
  }
  for (const [k, r] of Object.entries(RULES)) {
    const plain = r.steps.length === 2;
    page.card(r.title, plain ? ruleName(k) : `${ruleName(k)} (press to change)`, plain ? pic(rule(k) ? "switch_on" : "switch_off") : icon("settings"), () => {
      if (!operator(p)) return undefined;
      turnRule(k);
      if (k === "book") for (const q of world.getAllPlayers()) tidy(q);
      return PAGES.operator(p, STILL);
    });
  }
  page.fact("Mahoragas awake", num(everyone().length)).fact("Skill damage", ruleName("damage")).fact("Skill pace", ruleName("pace"));
  return turn(p, page, go(p, "contents"), how);
};

PAGES.credits = (p) => {
  const page = leaf(p, "credits", "credits", "Credits", "cover",
    "\u00a7lTrue Jujutsu\u00a7r\nMade by \u00a74\u00a7lMeric\u00a7r\nDiscord: \u00a74alwaysmeric\u00a7r\n\nAn original add-on: its models, prints, brushwork, effects, scripts and the music of its film were made for it.\n\nThe lettering uses Yuji Boku and Zen Antique, under the SIL Open Font License.\n\nJujutsu Kaisen belongs to its creator, Gege Akutami, and its publishers. This is a fan work.");
  return turn(p, page, go(p, "contents"));
};

const reading = new Set();

export function open(p, start = "contents") {
  if (reading.has(p.id)) return;
  reading.add(p.id);
  const id = p.id;
  const shut = () => reading.delete(id);
  follow(p, () => PAGES[start](p, { fresh: true })).then(shut, shut);
}

world.afterEvents.itemUse.subscribe(({ source, itemStack }) => {
  if (itemStack?.typeId === BOOK && source?.typeId === "minecraft:player") open(source);
});

system.beforeEvents.startup.subscribe(({ customCommandRegistry }) => {
  customCommandRegistry.registerCommand(
    { name: BOOK, description: "Open your Jujutsu Record", permissionLevel: CommandPermissionLevel.Any, cheatsRequired: false },
    ({ sourceEntity }) => {
      if (sourceEntity?.typeId !== "minecraft:player") return { status: CustomCommandStatus.Failure, message: "Only a player can open the Record." };
      system.run(() => open(sourceEntity));
      return { status: CustomCommandStatus.Success };
    },
  );
});

system.runInterval(() => {
  for (const p of world.getAllPlayers()) if (alive(p)) tidy(p);
}, 60);
