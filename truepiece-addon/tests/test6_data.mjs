import { H, EFFECTS, ROOT, SOUNDS, boot, check, done } from "./harness.mjs";
import { existsSync, readFileSync, readdirSync, statSync } from "node:fs";
import { join, relative } from "node:path";

await boot();
const F = await import("./fruits.mjs");
const S = await import("./stats.mjs");
const D = await import("./skill_data.mjs");
const SW = await import("./sword_data.mjs");
const { COAT_BASE, COAT_KINDS, DROP_KINDS, SHIP_BASE, SWORD_BASE, SWORD_KINDS } = await import("./drop_kinds.mjs");
const { BOSSES } = await import("./spoils.mjs");

const BP = join(ROOT, "behavior_pack");
const RP = join(ROOT, "resource_pack");
const json = (f) => JSON.parse(readFileSync(f, "utf8"));
const walk = (d) => readdirSync(d).flatMap((n) => (statSync(join(d, n)).isDirectory() ? walk(join(d, n)) : [join(d, n)]));

const bad = [];
for (const f of [...walk(BP), ...walk(RP)].filter((f) => f.endsWith(".json"))) {
  try {
    json(f);
  } catch (e) {
    bad.push(`${relative(ROOT, f)}: ${e.message}`);
  }
}
check("every JSON file parses", !bad.length, bad);

const geos = new Set();
for (const f of walk(join(RP, "models"))) for (const g of json(f)["minecraft:geometry"]) geos.add(g.description.identifier);
const anims = new Set();
for (const f of walk(join(RP, "animations"))) for (const k of Object.keys(json(f).animations)) anims.add(k);
const rcs = new Set(["controller.render.armor"]);
for (const f of walk(join(RP, "render_controllers"))) for (const k of Object.keys(json(f).render_controllers)) rcs.add(k);
const VANILLA_TEX = new Set(["textures/misc/enchanted_item_glint"]);
const png = (t) => VANILLA_TEX.has(t) || existsSync(join(RP, `${t}.png`));

const attach = {};
for (const f of walk(join(RP, "attachables"))) {
  const d = json(f)["minecraft:attachable"].description;
  attach[d.identifier] = d;
}
const clients = {};
for (const f of walk(join(RP, "entity"))) {
  const d = json(f)["minecraft:client_entity"].description;
  clients[d.identifier] = d;
}
const refs = [];
for (const [id, d] of [...Object.entries(attach), ...Object.entries(clients)]) {
  for (const g of Object.values(d.geometry ?? {})) if (!geos.has(g)) refs.push(`${id}: geometry ${g}`);
  for (const t of Object.values(d.textures ?? {})) if (!png(t)) refs.push(`${id}: texture ${t}`);
  for (const a of Object.values(d.animations ?? {})) if (!anims.has(a) && !a.startsWith("controller.")) refs.push(`${id}: animation ${a}`);
  for (const r of d.render_controllers ?? []) {
    const name = typeof r === "string" ? r : Object.keys(r)[0];
    if (!rcs.has(name)) refs.push(`${id}: render controller ${name}`);
  }
}
check("attachables and entities only use models, textures, animations and controllers that exist", !refs.length, refs);

const atlas = json(join(RP, "textures", "item_texture.json")).texture_data;
const items = {};
const retired = new Set();
for (const f of walk(join(BP, "items"))) {
  const d = json(f)["minecraft:item"];
  if (/[\\/]retired[\\/]/.test(f)) retired.add(d.description.identifier);
  items[d.description.identifier] = d.components;
}
const icons = [];
for (const [id, c] of Object.entries(items)) {
  const key = c["minecraft:icon"]?.textures?.default;
  const tex = atlas[key]?.textures;
  if (!tex || !png(tex)) icons.push(id);
  if (!attach[id] && !retired.has(id)) icons.push(`${id} has no attachable`);
}
check("every item has an icon and a held model", !icons.length, icons);

const moveIssues = [];
const menuIds = Object.values(D.MENUS).flatMap((m) => m.skills);
for (const [id, m] of Object.entries(F.MOVES)) {
  const old = items[`truepiece:${id}`];
  if (!old || !retired.has(`truepiece:${id}`)) moveIssues.push(`${id}: worlds from older versions would show an unknown item`);
  else if (!old["minecraft:tags"]?.tags.includes("truepiece:move")) moveIssues.push(`${id}: its old item is never swept`);
  if (attach[`truepiece:${id}`]) moveIssues.push(`${id}: still has a held model`);
  if (!menuIds.includes(id)) moveIssues.push(`${id}: in no list`);
  for (const t of [`skill/${id}`, `skill/locked_${id}`, `skills/pick/${id}`]) if (!png(`textures/ui/truepiece/${t}`) && !(m.sword && t.includes("locked_"))) moveIssues.push(`${id}: no texture ${t}`);
}
for (const id of [...retired, ...menuIds.map((x) => `truepiece:${x}`)]) if (!F.MOVES[id.slice(10)]) moveIssues.push(`${id}: no such skill`);
const codeOf = {};
for (const m of Object.values(D.MENUS)) m.skills.forEach((id, k) => (codeOf[id] ??= new Set()).add(m.picks[k]));
if (Object.values(codeOf).some((c) => c.size !== 1)) moveIssues.push("a skill has two codes");
if (new Set(Object.values(codeOf).flatMap((c) => [...c])).size !== Object.keys(codeOf).length) moveIssues.push("two skills share a code");
check("every skill is in the skill menu, with its pictures, and its old item is only there to be swept", !moveIssues.length, moveIssues);

const sent = Object.values(D.MENUS).flatMap((m) => [m.head, m.tint, ...m.picks]).concat(Object.values(D.PLAN.states), D.PLAN.off);
const hudUi = readFileSync(join(RP, "ui", "truepiece_hud.json"), "utf8");
const menuDir = join(RP, "textures", "ui", "truepiece", "skills");
const idle = walk(menuDir).map((f) => f.slice(menuDir.length + 1, -4).split("\\").join("/")).filter((t) => !hudUi.includes(`"textures/ui/truepiece/skills/${t}"`));
check("every code the skill menu sends is letters, and the UI uses each of its textures", sent.every((c) => /^[a-z]+$/.test(c)) && new Set(Object.values(D.MENUS).map((m) => m.head)).size === Object.keys(D.MENUS).length && !idle.length, [idle.slice(0, 5), sent.filter((c) => !/^[a-z]+$/.test(c))]);

const listIssues = [];
for (const [key, m] of Object.entries(D.MENUS)) {
  const [who, form] = key.split(":");
  const want = SW.SWORDS[who]
    ? SW.SWORDS[who].skills
    : Object.keys(F.FRUITS[who].moves).filter((id) => (form ? F.MOVES[id].form === form || F.MOVES[id].toggle === form : !F.MOVES[id].form));
  if (JSON.stringify([...want].sort()) !== JSON.stringify([...m.skills].sort())) listIssues.push(`${key}: ${m.skills} instead of ${want}`);
  if (m.skills.length > D.PLAN.slots) listIssues.push(`${key}: too long`);
  if (form && !F.MOVES[m.skills.at(-1)].toggle) listIssues.push(`${key}: the way back isn't last`);
}
for (const f of Object.values(F.FRUITS)) for (const form of ["", ...Object.keys(f.forms ?? {})]) if (!D.MENUS[`${f.id}:${form}`]) listIssues.push(`${f.id}:${form} has no list`);
for (const sid of Object.keys(SW.SWORDS)) if (!D.MENUS[`${sid}:`]) listIssues.push(`${sid} has no list`);
check("every fruit, form and sword has its own list with exactly its skills", !listIssues.length, listIssues);

const powerIssues = [];
for (const f of Object.values(F.FRUITS)) {
  const id = `truepiece:power_${f.id}`;
  const c = items[id];
  if (!c) powerIssues.push(`${id}: no item`);
  else {
    if (!c["minecraft:tags"]?.tags.includes("truepiece:move") || c["minecraft:max_stack_size"] !== 1) powerIssues.push(`${id}: tag or stack`);
    if (c["minecraft:use_modifiers"]?.movement_modifier !== 1 || (c["minecraft:use_modifiers"].use_duration >= 600) !== Object.values(f.moves).some((m) => m.paid)) powerIssues.push(`${id}: use time`);
    if (attach[id]?.geometry?.default !== "geometry.truepiece.empty") powerIssues.push(`${id}: the hand isn't empty`);
  }
}
check("every fruit has one power item, held as an empty hand", !powerIssues.length, powerIssues);

const fruitIssues = [];
const dropRc = json(join(RP, "render_controllers", "drop.render_controllers.json")).render_controllers["controller.render.truepiece.drop"];
for (const f of Object.values(F.FRUITS)) {
  const c = items[f.item];
  if (!c?.["minecraft:food"]?.can_always_eat) fruitIssues.push(`${f.id}: not edible`);
  if (!c?.["minecraft:tags"]?.tags.includes("truepiece:devil_fruit")) fruitIssues.push(`${f.id}: no fruit tag`);
  const held = attach[f.item];
  if (!held || !/^geometry\.truepiece\.held_/.test(held.geometry.default)) fruitIssues.push(`${f.id}: no 3D held model`);
  const k = DROP_KINDS.indexOf(f.item);
  const key = f.item.slice(10);
  if (k < 0) fruitIssues.push(`${f.id}: no 3D drop`);
  else if (dropRc.arrays.geometries["Array.geo"][k] !== `Geometry.${key}` || dropRc.arrays.textures["Array.tex"][k] !== `Texture.${key}`) fruitIssues.push(`${f.id}: drop model index`);
  if (!clients["truepiece:drop"].geometry[key]) fruitIssues.push(`${f.id}: drop geometry`);
  const moves = Object.values(f.moves);
  const base = moves.filter((m) => !m.form && !m.toggle).length;
  if (base < 5) fruitIssues.push(`${f.id}: only ${base} base skills`);
  for (const [form] of Object.entries(f.forms ?? {})) {
    const n = moves.filter((m) => m.form === form).length;
    if (n < 3) fruitIssues.push(`${f.id}: ${form} has ${n} skills`);
    if (!moves.some((m) => m.toggle === form)) fruitIssues.push(`${f.id}: ${form} has no toggle`);
  }
}
check("every fruit: edible, 3D in hand and on the ground, 5+ skills and 3+ per form", !fruitIssues.length, fruitIssues);
const dropBp = json(join(BP, "entities", "drop.json"))["minecraft:entity"].description.properties["truepiece:kind"];
check("the drop kind property covers every fruit", dropBp.range[1] >= DROP_KINDS.length - 1);

check("drop kinds never run into the next group", DROP_KINDS.length <= SWORD_BASE && SWORD_BASE + SWORD_KINDS.length <= COAT_BASE && COAT_BASE + COAT_KINDS.length <= SHIP_BASE);

const bossIssues = [];
const coatRc = json(join(RP, "render_controllers", "drop.render_controllers.json")).render_controllers["controller.render.truepiece.drop_coat"];
let bossCount = 0;
for (const f of walk(join(BP, "entities"))) {
  const e = json(f)["minecraft:entity"];
  if (!e.components?.["minecraft:type_family"]?.family.includes("truepiece_boss")) continue;
  bossCount++;
  const id = e.description.identifier;
  const b = BOSSES[id];
  if (!b) {
    bossIssues.push(`${id}: no spoils`);
    continue;
  }
  if (!Object.values(F.FRUITS).some((x) => x.item === b.fruit)) bossIssues.push(`${id}: no such fruit ${b.fruit}`);
  if (!(b.xp > 0)) bossIssues.push(`${id}: no level XP`);
  const key = b.coat.slice(10);
  const it = items[b.coat];
  if (it?.["minecraft:wearable"]?.slot !== "slot.armor.chest" || !(it["minecraft:wearable"].protection > 0)) bossIssues.push(`${id}: its coat can't be worn`);
  if (it?.["minecraft:max_stack_size"] !== 1) bossIssues.push(`${id}: its coat stacks`);
  if (!attach[b.coat]) bossIssues.push(`${id}: its coat has no 3D model`);
  const at = COAT_KINDS.indexOf(b.coat);
  if (at < 0 || coatRc.arrays.geometries["Array.geo"][at] !== `Geometry.${key}` || coatRc.arrays.textures["Array.tex"][at] !== `Texture.${key}`) bossIssues.push(`${id}: its coat's 3D drop`);
  const loot = json(join(BP, e.components["minecraft:loot"].table));
  if (loot.pools.length < 4) bossIssues.push(`${id}: poor treasure`);
}
check("every boss drops a Devil Fruit, a coat to wear and treasure", bossCount >= 2 && bossCount === Object.keys(BOSSES).length && !bossIssues.length, bossIssues);

const schemaBad = [];
const scan = (o, path, file) => {
  if (!o || typeof o !== "object") return;
  for (const [k, v] of Object.entries(o)) {
    if (k === "minecraft:pushable") schemaBad.push(`${file}: ${path}/${k} (use minecraft:pushable_by_block / _by_entity)`);
    if (k === "minecraft:buoyant" && v && "simulate_waves" in v) schemaBad.push(`${file}: ${path}/${k}/simulate_waves (use movement_type)`);
    if (k === "minecraft:rideable" && !(Array.isArray(v?.seats) && v.seats.length && v.seats.every((x) => Array.isArray(x?.position)))) {
      schemaBad.push(`${file}: ${path}/${k}/seats (must be an array of seats, each with a position)`);
    }
    scan(v, `${path}/${k}`, file);
  }
};
for (const f of walk(join(BP, "entities"))) scan(json(f), "", relative(ROOT, f));
for (const f of walk(join(RP, "animations"))) {
  for (const [k, a] of Object.entries(json(f).animations)) {
    if (!a.bones || !Object.keys(a.bones).length) schemaBad.push(`${relative(ROOT, f)}: ${k} has no bones`);
  }
}
check("entities and animations follow the 1.26.70 schema", !schemaBad.length, schemaBad);

const wild = [];
const beings = Object.fromEntries(walk(join(BP, "entities")).map((f) => [json(f)["minecraft:entity"].description.identifier, json(f)["minecraft:entity"]]));
for (const [id, e] of Object.entries(beings)) {
  for (const g of [e.components, ...Object.values(e.component_groups ?? {})]) {
    const table = g?.["minecraft:loot"]?.table;
    if (!table) continue;
    if (!existsSync(join(BP, table))) {
      wild.push(`${id}: no ${table}`);
      continue;
    }
    for (const x of json(join(BP, table)).pools.flatMap((l) => l.entries)) {
      if (x.type === "item" && !/^minecraft:/.test(x.name) && !items[x.name]) wild.push(`${id}: drops the unknown ${x.name}`);
    }
  }
}
for (const f of walk(join(BP, "spawn_rules"))) {
  const r = json(f)["minecraft:spawn_rules"];
  const e = beings[r.description.identifier];
  if (!e?.description.is_spawnable) wild.push(`${relative(ROOT, f)}: ${r.description.identifier} can't spawn`);
  for (const c of r.conditions) {
    const ev = c["minecraft:spawn_event"]?.event;
    if (ev && !e?.events?.[ev]) wild.push(`${relative(ROOT, f)}: no event ${ev}`);
    for (const k of Object.keys(e?.events?.[ev]?.set_property ?? {})) {
      if (!e.description.properties?.[k]) wild.push(`${relative(ROOT, f)}: ${ev} sets the unknown ${k}`);
    }
  }
}
check("every loot table and spawn rule points at things that exist", !wild.length, wild);

const hand = json(join(RP, "render_controllers", "player_hand.render_controllers.json")).render_controllers["controller.render.player.first_person"];
const vis = Object.assign({}, ...hand.part_visibility);
check("first person shows an empty hand for skills",
  vis["*"] === false && vis.rightArm.includes("q.equipped_item_any_tag('slot.weapon.mainhand', 'truepiece:move')") && vis.rightArm.startsWith("query.get_equipped_item_name(0, 1) == '' || v.mainhand_map_or_photo") && vis.rightArm === vis.rightSleeve);
check("the empty model has no cubes", JSON.stringify(json(join(RP, "models", "entity", "empty.geo.json"))).indexOf("cubes") < 0);

const lang = readFileSync(join(RP, "texts", "en_US.lang"), "utf8");
const missing = Object.keys(H.defs).filter((id) => !lang.includes(`entity.${id}.name=`));
check("every entity has a name", !missing.length, missing);

const src = Object.fromEntries(readdirSync(join(BP, "scripts")).map((f) => [f, readFileSync(join(BP, "scripts", f), "utf8")]));
const all = Object.values(src).join("\n");
const used = (re) => [...all.matchAll(re)].map((m) => m[1]);
const soundsBad = used(/sound\([^,]+,\s*"([^"]+)"/g).filter((s) => !SOUNDS.has(s));
check("scripts only play sounds that exist", !soundsBad.length, soundsBad);
const fxBad = used(/\bfx\([^,]+,\s*"([^"]+)"/g).filter((s) => !H.particleVars[s]);
check("scripts only spawn particles that exist", !fxBad.length, fxBad);
const V = await import("./vfx_data.mjs");
const presets = [...all.matchAll(/\bvfx\([^,]+,\s*((?:[a-z.]+ \? )?"[^"]+"(?: : "[^"]+")?)/g)].flatMap((m) => [...m[1].matchAll(/"([^"]+)"/g)].map((x) => x[1]));
check("scripts only cast heavy effects that exist", presets.length > 100 && presets.every((n) => V.PRESETS[n]), presets.filter((n) => !V.PRESETS[n]));
check("every heavy effect is cast by a skill", Object.keys(V.PRESETS).every((n) => presets.includes(n)), Object.keys(V.PRESETS).filter((n) => !presets.includes(n)));
const themes = used(/\btheme: "([^"]+)"/g).concat(["haki", "sun", "rubber"]);
check("scripts only use heavy effect themes that exist", themes.every((t) => V.THEMES[t]), themes.filter((t) => !V.THEMES[t]));
const layers = [...new Set(Object.values(V.PRESETS).flat().flatMap(([id]) => [id, V.DARK[id]].filter(Boolean)))];
check("every layer of a heavy effect is a particle", layers.every((id) => H.particleVars[`truepiece:${id}`]), layers.filter((id) => !H.particleVars[`truepiece:${id}`]));
const readsOf = (id) => [...new Set([...readFileSync(join(RP, "particles", `${id}.particle.json`), "utf8").matchAll(/\bvariable\.([a-z_0-9]+)/g)].map((m) => m[1]))].sort();
const readsBad = Object.keys(V.READS).filter((id) => JSON.stringify(readsOf(id)) !== JSON.stringify(V.READS[id]));
check("the heavy effects know which variables each particle reads", layers.every((id) => V.READS[id]) && !readsBad.length, readsBad);
const where = Object.values(V.PRESETS).flat().filter(([, w, k, vars, core]) => !"gbcdpu".includes(w) || !(k > 0) || typeof vars !== "object" || ![0, 1].includes(core));
check("every layer has a place, a size, its variables and a core flag", !where.length, where);
check("every preset has a core layer", Object.entries(V.PRESETS).every(([, l]) => l.some((x) => x[4] === 1)));
const effBad = used(/(?:addEffect|removeEffect)\("([^"]+)"/g).concat(used(/for \(const e of \[([^\]]+)\]\)/g).flatMap((s) => s.match(/"([^"]+)"/g).map((x) => x.slice(1, -1)))).filter((s) => !EFFECTS.has(s));
check("scripts only use effects that exist", !effBad.length, effBad);
const entBad = used(/spawnEntity\(\s*"([^"]+)"/g).concat(used(/spawnFx\(\s*[^,()]+,\s*"([^"]+)"/g)).filter((s) => !H.defs[s]);
check("scripts only spawn entities that exist", !entBad.length, entBad);
const imports = [...all.matchAll(/from "\.\/([a-z_]+)\.js"/g)].map((m) => `${m[1]}.js`).filter((f) => !src[f]);
check("every script import exists", !imports.length, imports);

const bm = json(join(BP, "manifest.json"));
const rm = json(join(RP, "manifest.json"));
check("pack UUIDs never change",
  bm.header.uuid === "92c9d6a5-c146-450e-9c70-024ef08b9641" && rm.header.uuid === "c5046409-7b15-4528-b86c-dbc92f5f517e"
  && bm.modules.some((m) => m.uuid === "f46e16e3-ce20-4687-be6a-3bbb576ef64d" && m.type === "data")
  && bm.modules.some((m) => m.uuid === "39302dea-5f67-43a7-8a2e-93c904a838d9" && m.type === "script" && m.entry === "scripts/main.js")
  && rm.modules.some((m) => m.uuid === "9477ffe2-7d38-4336-bfae-119400f37165"));
check("both manifests share one version", JSON.stringify(bm.header.version) === JSON.stringify(rm.header.version));
const dep = (n) => bm.dependencies.find((d) => d.module_name === n)?.version;
check("scripts target the latest API", dep("@minecraft/server") === "2.12.0" && dep("@minecraft/server-ui") === "2.4.0");
check("the behaviour pack needs the resource pack", bm.dependencies.some((d) => d.uuid === rm.header.uuid && JSON.stringify(d.version) === JSON.stringify(rm.header.version)));
check("made for Minecraft 1.26.70", JSON.stringify(bm.header.min_engine_version) === "[1,26,70]" && JSON.stringify(rm.header.min_engine_version) === "[1,26,70]");

const readme = readFileSync(join(ROOT, "README.md"), "utf8").split("\n");
const row = (label) => readme.find((l) => l.startsWith(`| ${label} |`));
const plain = (t) => t.replace(/§./g, "");
const docIssues = [];
for (const f of Object.values(F.FRUITS)) {
  for (const [id, m] of Object.entries(f.moves)) {
    const r = row(plain(m.name));
    const cd = m.toggle ? `| ${f.forms[m.toggle].exitCooldown} s after leaving |` : `| ${m.cd} s |`;
    const cost = m.paid ? `| ${S.baseCost(m)}, then per second |` : `| ${S.baseCost(m)} |`;
    if (!r) docIssues.push(`${id}: no README row`);
    else if (!r.includes(`| ${m.lv} |`) || !r.includes(`${cd.slice(0, -1)}${cost}`)) docIssues.push(`${id}: README says ${r.slice(0, 60)}`);
  }
}
const C = await import("./core.mjs");
for (const [k, s] of Object.entries(C.SETTINGS)) {
  const r = row(s.label);
  const def = typeof s.def === "boolean" ? (s.def ? "on" : "off") : String(s.def);
  if (!r || !r.includes(`| ${def} |`)) docIssues.push(`${k}: README default`);
  else if (typeof s.def === "number" && !r.includes(`${s.min} – ${s.max}`)) docIssues.push(`${k}: README range`);
}
for (const id of Object.keys(F.FRUITS)) if (!readme.some((l) => l.includes(`\`${id}\``))) docIssues.push(`${id}: fruit id not in README`);
for (const g of SW.GRADE_ORDER) {
  const { name, label, damage, power } = SW.GRADES[g];
  const r = row(name);
  if (!r || !r.includes(`| ${label} | ${damage} | ×${power} |`)) docIssues.push(`${g}: README grade row`);
}
for (const [sid, sw] of Object.entries(SW.SWORDS)) {
  if (!readme.some((l) => l.includes(`\`${sid}\``))) docIssues.push(`${sid}: sword id not in README`);
  if (!readme.some((l) => l === `### ${sw.name}`)) docIssues.push(`${sid}: no README section`);
  for (const id of sw.skills) {
    const r = row(plain(F.MOVES[id].name));
    if (!r || !r.includes(`| ${F.MOVES[id].cd} s | ${S.baseCost(F.MOVES[id])} |`)) docIssues.push(`${id}: README sword skill row`);
  }
}
check("the README matches the skills, swords, grades and settings", !docIssues.length, docIssues);

function stripStrings(s, py) {
  let out = "";
  let i = 0;
  const n = s.length;
  const keepLines = (a, b) => {
    out += " STRING " + "\n".repeat((s.slice(a, b).match(/\n/g) ?? []).length);
  };
  const quoted = (q) => {
    const a = i;
    i += q.length;
    while (i < n && !s.startsWith(q, i)) i += s[i] === "\\" ? 2 : 1;
    i += q.length;
    keepLines(a, i);
  };
  const template = () => {
    const a = i;
    i++;
    while (i < n && s[i] !== "`") {
      if (s[i] === "\\") i += 2;
      else if (s[i] === "$" && s[i + 1] === "{") {
        keepLines(a, i);
        i += 2;
        code(1);
        return template2();
      } else i++;
    }
    i++;
    keepLines(a, i);
  };
  const template2 = () => {
    const a = i;
    while (i < n && s[i] !== "`") {
      if (s[i] === "\\") i += 2;
      else if (s[i] === "$" && s[i + 1] === "{") {
        keepLines(a, i);
        i += 2;
        code(1);
        return template2();
      } else i++;
    }
    i++;
    keepLines(a, i);
  };
  const regex = () => {
    const a = i;
    i++;
    let cls = false;
    while (i < n && (cls || s[i] !== "/")) {
      if (s[i] === "\\") i++;
      else if (s[i] === "[") cls = true;
      else if (s[i] === "]") cls = false;
      i++;
    }
    i++;
    while (/[a-z]/.test(s[i] ?? "")) i++;
    keepLines(a, i);
  };
  const code = (depth) => {
    while (i < n) {
      const c = s[i];
      if (py) {
        const m = /^[rRbBfFuU]{0,2}("""|\'\'\'|"|')/.exec(s.slice(i, i + 5));
        if (m && (i === 0 || !/[A-Za-z0-9_]/.test(s[i - 1]))) {
          i += m[0].length - m[1].length;
          quoted(m[1]);
          continue;
        }
      } else {
        if (c === '"' || c === "'") {
          quoted(c);
          continue;
        }
        if (c === "`") {
          template();
          continue;
        }
        if (c === "/" && s[i + 1] !== "/" && s[i + 1] !== "*" && /(^|[(,=:[!&|?{};<>+\-*%~^\n]|return|typeof)\s*$/.test(out.slice(-12))) {
          regex();
          continue;
        }
        if (depth > 0 && c === "{") depth++;
        if (depth > 0 && c === "}" && --depth === 0) {
          i++;
          return;
        }
      }
      out += c;
      i++;
    }
  };
  code(0);
  return out;
}
const commented = [];
const files = [...walk(join(BP, "scripts")), ...walk(join(ROOT, "tools")).filter((f) => f.endsWith(".py")), ...walk(join(ROOT, "tests")).filter((f) => /\.(mjs|sh)$/.test(f)), join(ROOT, "build.sh")];
for (const f of files) {
  const text = readFileSync(f, "utf8");
  if (f.endsWith(".sh")) {
    text.split("\n").forEach((l, i) => {
      if (/^\s*#/.test(l) && !(i === 0 && l.startsWith("#!"))) commented.push(`${relative(ROOT, f)}:${i + 1}`);
    });
    continue;
  }
  const py = f.endsWith(".py");
  if (py && /(^|\n)\s*(def|class)\s[^\n]*:\s*\n\s*("""|''')/.test(text)) commented.push(`${relative(ROOT, f)}: docstring`);
  stripStrings(text, py).split("\n").forEach((l, i) => {
    if (i === 0 && l.startsWith("#!")) return;
    if (py ? /#/.test(l) : /\/\/|\/\*/.test(l)) commented.push(`${relative(ROOT, f)}:${i + 1}`);
  });
}
check("no comments anywhere in the add-on's code", !commented.length, commented.slice(0, 10));

done();
