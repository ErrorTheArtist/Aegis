import { writeFileSync } from "node:fs";
import { ItemStack } from "@minecraft/server";
import { bare, boot, choose, join, mkPlayer, shown, tick } from "./harness.mjs";

const page = (form) => ({
  title: form._title,
  body: form._body,
  items: form.buttons.map((b) => ({ text: b.text, icon: b.icon })),
  ...(form.kind === "modal" ? { fields: form.fields.map((f) => ({ kind: f.type, label: f.type === "slider" ? `${f.label}: ${f.value}` : f.type === "dropdown" ? `${f.label}: ${f.items[f.value]}` : f.label, value: f.value })) } : {}),
});

export async function shelf() {
  await boot();
  const F = await import("./fruits.mjs");
  const M = await import("./menu.mjs");
  const S = await import("./stats.mjs");
  const R = await import("./records.mjs");
  const B = await import("./swords.mjs");
  const C = await import("./core.mjs");
  const { ROWS, SUBS } = await import("./book_data.mjs");
  C.setSetting("energy_cost", 1);
  C.setSetting("level_xp", 1);
  const out = {};
  const at = (x) => ({ x, y: 64, z: 4000 });
  const mk = async (name, x, fid, mastery, level, admin) => {
    const p = mkPlayer(name, at(x));
    if (admin) p.commandPermissionLevel = p.playerPermissionLevel = 2;
    await join(p);
    if (fid) {
      F.grantFruit(p, fid);
      F.setLevel(p, mastery);
    }
    S.setPlv(p, level);
    S.refill(p);
    return p;
  };
  const kid = await mk("Kid", 0, "", 1, 3);
  const nami = await mk("Navigator_Nami_99", 4, "seiryu", 47, 58);
  const luffy = await mk("Luffy", 8, "nika", 100, 100);
  const op = await mk("Captain", 12, "gura", 42, 34, true);
  const pika = await mk("Borsalino", 16, "pika", 71, 83);
  const zoro = await mk("Zoro", 20, "", 1, 66);
  const chopper = await mk("Chopper", 24, "hito", 100, 77);
  const sengoku = await mk("Sengoku", 28, "daibutsu", 90, 90);
  await tick(110);
  for (const [i, sid] of Object.keys(B.SWORDS).entries()) {
    zoro._inv.setItem(i, new ItemStack(`truepiece:${sid}`, 1));
    if (!i) op._inv.setItem(3, new ItemStack(`truepiece:${sid}`, 1));
  }
  await tick(4);
  F.setCooldown(op, "gura_kaishin", 260);
  F.setCooldown(nami, "seiryu_bolo", 60);
  const rec = R.records(op);
  Object.assign(rec, { used: 1284, foes: 312, players: 9, admirals: 2, emperors: 1, dmg: 48210, deaths: 17, forms: 0, ftime: 0, play: 73400, best: 42, eaten: 1 });
  for (const fid of ["seiryu", "nika", "hito"]) R.see(op, fid, 1);
  const visit = async (key, p, ...path) => {
    const before = shown.length;
    for (const re of path) choose(re, p.name);
    await M.openHub(p);
    const opened = shown.slice(before).filter((s) => s.player === p.name);
    if (opened.length < path.length + 1) throw new Error(`${key}: opened ${opened.map((s) => bare(s.form._title)).join(" > ")}`);
    out[key] = page(opened[path.length].form);
  };
  await visit("hub", op);
  await visit("hub_new", kid);
  await visit("hub_max", luffy);
  await visit("no_fruit", kid, /^Devil Fruit/);
  for (const [key, p] of Object.entries({ seiryu: nami, nika: luffy, gura: op, pika, hito: chopper, daibutsu: sengoku })) {
    await visit(`fruit_${key}`, p, /^Devil Fruit/);
    await visit(`skills_${key}`, p, /^Skill Book/);
    for (const form of Object.keys(F.FRUITS[key].forms)) await visit(`form_${key}_${form}`, p, /^Devil Fruit/, new RegExp(`^${ROWS[`form_${key}_${form}`]}\\n`));
  }
  await visit("back", op, /^Skill Book/, /^Back/);
  await visit("skill_ready", op, /^Skill Book/, /^Gekishin\n/);
  await visit("skill_wait", op, /^Skill Book/, /^Kaishin\n/);
  await visit("skill_locked", op, /^Skill Book/, /^World Shatter\n/);
  await visit("skill_form", nami, /^Skill Book/, /^Hybrid Form\n/);
  await visit("swords", zoro, /^Swords/);
  await visit("sword", zoro, /^Swords/, /^Gryphon\n/);
  await visit("sword_admin", op, /^Swords/, /^Gryphon\n/);
  await visit("sword_skill", zoro, /^Swords/, /^Wado Ichimonji\n/, /^Shishi Sonson\n/);
  await visit("ships", op, /^Ships/);
  await visit("ship", op, /^Ships/, /^Copper Narwhal\n/);
  await visit("stats", op, /^My Stats/);
  await visit("dex", op, /^Encyclopedia/);
  await visit("dex_page", op, /^Encyclopedia/, /^Uo Uo no Mi\n/);
  await visit("dex_form", op, /^Encyclopedia/, /^Uo Uo no Mi\n/, /^Dragon Form\n/);
  await visit("dex_blank", op, /^Encyclopedia/, /^Unknown Fruit\n/);
  await visit("records", op, /^Records/);
  await visit("crew", op, /^Crew/);
  await visit("card", op, /^Crew/, /^Luffy\n/);
  await visit("card_guest", kid, /^Crew/, /^Navigator_Nami_99\n/);
  await visit("guide", op, /^Guide/);
  for (const key of Object.keys(SUBS)) await visit(`guide_${key}`, op, /^Guide/, new RegExp(`^${ROWS[key]}\\n`));
  await visit("settings", op, /^Settings/);
  await visit("admin", op, /^Admin Panel/);
  await visit("admin_players", op, /^Admin Panel/, /^Players/);
  await visit("admin_player", op, /^Admin Panel/, /^Players/, /^Luffy\n/);
  await visit("admin_give", op, /^Admin Panel/, /^Players/, /^Kid\n/, /^Give a Devil Fruit/);
  await visit("admin_swap", op, /^Admin Panel/, /^Players/, /^Luffy\n/, /^Swap their power/, /^Pika Pika no Mi/);
  await visit("admin_take", op, /^Admin Panel/, /^Players/, /^Luffy\n/, /^Take their fruit/);
  await visit("admin_level", op, /^Admin Panel/, /^Players/, /^Luffy\n/, /^Set level/);
  await visit("admin_fruits", op, /^Admin Panel/, /^Devil Fruits/);
  await visit("admin_fruit", op, /^Admin Panel/, /^Devil Fruits/, /^Uo Uo no Mi/);
  await visit("admin_swords", op, /^Admin Panel/, /^Swords/);
  await visit("admin_sword", op, /^Admin Panel/, /^Swords/, /^Gryphon/);
  await visit("admin_ships", op, /^Admin Panel/, /^Ships/);
  await visit("admin_world", op, /^Admin Panel/, /^World settings/);
  return out;
}

if (process.argv[1]?.endsWith("shelf.mjs")) {
  const forms = await shelf();
  writeFileSync(process.argv[2], JSON.stringify(forms));
  console.log(`${Object.keys(forms).length} pages`);
  process.exit(0);
}
