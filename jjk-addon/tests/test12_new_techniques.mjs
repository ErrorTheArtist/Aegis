// 1.7: the clans Fujiwara, Abe and Sugawara, the twelve new techniques, Curtains and New Shadow Style — and every new
// move's item, icon and effect model.
import { H, mkPlayer, spawn, tick, fire, use, check, done, world, hp } from "./harness.mjs";
import { readFileSync, existsSync } from "node:fs";
await import("./main.mjs");
world.setDynamicProperty("jjk:cinematics", false);
world.setDynamicProperty("jjk:auto_newcomer", false);
world.setDynamicProperty("jjk:auto_daily", false);
world.setDynamicProperty("jjk:curse_path", false);
const T = await import("./techniques.mjs");
const E = await import("./energy.mjs");
const Gr = await import("./grades.mjs");
const D = await import("./domains.mjs");
const C = await import("./combat.mjs");
const Cl = await import("./clans.mjs");
const Core = await import("./core.mjs");
const Copy = await import("./tech_copy.mjs");
const Mir = await import("./tech_miracles.mjs");
const Rot = await import("./tech_rot.mjs");
const B = await import("./barriers.mjs");
const Sum = await import("./summon.mjs");
const S = await import("./sorcerers.mjs");
const N = await import("./npc_moves.mjs");

const ROOT = process.env.JJK_ROOT;
const json = (rel) => JSON.parse(readFileSync(`${ROOT}/${rel}`, "utf8"));

// --- the clans ---------------------------------------------------------------------------------------------------
check("the Big Three are Gojo, Zen'in and Kamo", JSON.stringify([...Cl.BIG_THREE].sort()) === JSON.stringify(["gojo", "kamo", "zenin"]));
check("Inumaki, Fujiwara, Abe and Sugawara are clans", ["inumaki", "fujiwara", "abe", "sugawara"].every((c) => Cl.CLANS[c]?.weight > 0));
const rolls = (clan, n = 600) => { const out = {}; for (let i = 0; i < n; i++) { const t = Cl.rollTechnique(clan); out[t] = (out[t] ?? 0) + 1; } return out; };
const fuji = rolls("fujiwara");
check("Fujiwara blood carries Ice Formation", (fuji.ice_formation ?? 0) > 200, JSON.stringify(fuji));
check("…and never another clan's technique", Object.keys(fuji).every((t) => !Cl.BOUND[t] || Cl.BOUND[t] === "fujiwara"));
const abe = rolls("abe");
check("Abe blood carries Séance and the Auspicious Beasts", (abe.seance ?? 0) > 100 && (abe.auspicious_beasts ?? 0) > 100, JSON.stringify(abe));
check("Sugawara blood carries Copy", (rolls("sugawara").copy ?? 0) > 150);
check("Zen'in blood can carry Construction", (rolls("zenin", 1000).construction ?? 0) > 80);
check("no one outside the clan inherits a clan technique", !Cl.canInherit("gojo", "ice_formation") && !Cl.canInherit("clanless", "copy") && Cl.canInherit("abe", "seance"));
check("Rot can awaken in a sorcerer or a curse", Cl.canInherit("clanless", "rot") && Cl.canInherit("cursed", "rot"));

const p = mkPlayer("Yuta");
await fire("w.playerSpawn", { player: p, initialSpawn: true });
await tick(61);
T.setTechnique(p, "ice_formation");
check("given Ice Formation, you're of the Fujiwara", Cl.clanOf(p) === "fujiwara");
T.setTechnique(p, "seance");
check("given Séance, you're of the Abe", Cl.clanOf(p) === "abe");
T.setTechnique(p, "construction");
check("given Construction, you're a Zen'in", Cl.clanOf(p) === "zenin");
T.setTechnique(p, "copy");
check("given Copy, you're a Sugawara", Cl.clanOf(p) === "sugawara");
check("the Sugawara's perk: +10% cursed energy", Math.abs(Cl.clanMaxCE(p) - 1.1) < 1e-9);
T.setTechnique(p, "ice_formation");
check("the Fujiwara's perk: +10% technique damage", Math.abs(Cl.clanDamage(p) - 1.1) < 1e-9);
T.setTechnique(p, "seance");
check("the Abe's perk: curses hurt them 15% less", Math.abs(Cl.clanWard(p) - 0.85) < 1e-9);
const curse = spawn("jjk:lanky_curse", { x: 4, y: 64, z: 0 });
p._max = 400; p._hp = 400;
C.hurt(curse, p, 20);
const abeTook = 400 - p._hp;
const other = mkPlayer("Other");
await fire("w.playerSpawn", { player: other, initialSpawn: true });
await tick(2);
T.setTechnique(other, "blood");
other._max = 400; other._hp = 400;
C.hurt(curse, other, 20);
check("…a curse's technique hits an Abe for 15% less", abeTook > 0 && Math.abs(abeTook / (400 - other._hp) - 0.85) < 0.02, `${abeTook} vs ${400 - other._hp}`);
curse._valid = false;
other.location = { x: 900, y: 64, z: 900 }; // (out of the way: moves below would find them first)

// --- a technique per move: every new move is an item with an icon --------------------------------------------------------
const tex = json("resource_pack/textures/item_texture.json").texture_data;
const NEW_TECH = ["copy", "puppet", "tool_manipulation", "construction", "rot", "sound_amplification", "black_bird", "seance", "miracles",
  "auspicious_beasts", "ice_formation", "brain_transplant"];
check("twelve new techniques", NEW_TECH.every((t) => T.TECHNIQUES[t] && Object.keys(T.TECHNIQUES[t].moves).length === 4));
let missing = [];
for (const id of Object.keys(T.MOVES)) {
  if (!existsSync(`${ROOT}/behavior_pack/items/${id}.json`) || !existsSync(`${ROOT}/resource_pack/textures/items/jjk/${id}.png`) || !tex[`jjk_${id}`]) missing.push(id);
}
check("every move has an item, an icon and an atlas entry", missing.length === 0, missing.join(","));
check("no move id is also a technique id", Object.keys(T.MOVES).every((id) => !T.TECHNIQUES[id]));
check("every new technique has a Grade 1 finisher", NEW_TECH.every((t) => Object.values(T.TECHNIQUES[t].moves).some((m) => m.grade >= Gr.G.ONE)));

// --- effect models and their events --------------------------------------------------------------------------------------
const events = (id) => Object.keys(json(`behavior_pack/entities/${id}.json`)["minecraft:entity"].events);
check("every effect model is an entity", [...Core.FX_IDS].every((id) => existsSync(`${ROOT}/behavior_pack/entities/${id.slice(4)}.json`)));
check("the crow can dive (jjk:as_strike)", events("crow").includes("jjk:as_strike"));
check("the four auspicious beasts", ["kaichi", "reiki", "kirin", "ryu"].every((b) => events("beast").includes(`jjk:as_${b}`)));
const beastRp = json("resource_pack/entity/beast.entity.json")["minecraft:client_entity"].description;
check("…each with its own model and texture", Object.keys(beastRp.geometry).length === 4 && Object.keys(beastRp.textures).length === 4);
check("a cursed corpse can be a dead sorcerer (jjk:as_dead)", events("cursed_corpse").includes("jjk:as_dead"));
check("Rika and the cursed corpses are shikigami", ["rika", "cursed_corpse"].every((id) => events(id).includes("jjk:tamed")));
const domeEv = events("domain_dome");
check("every domain has its barrier (Malevolent Shrine has none) and its fog", Object.entries(D.KINDS).every(([k, d]) => (!d.dome || domeEv.includes(`jjk:as_${d.dome}`))
  && existsSync(`${ROOT}/resource_pack/fogs/jjk_${k}.json`)));
check("the Curtain has a barrier of its own", domeEv.includes("jjk:as_curtain"));
const rc = json("resource_pack/render_controllers/jjk.render_controllers.json").render_controllers;
check("render controllers for the beasts and the dead", !!rc["controller.render.jjk.beast"] && !!rc["controller.render.jjk.cursed_corpse"]);

// --- moves ------------------------------------------------------------------------------------------------------------------
async function ready(tech, xp = 40000) {
  await tick(12); // (past the last hit's hurt cooldown, and the action bar's)
  T.setTechnique(p, tech);
  Gr.setXp(p, xp);
  T.resetCooldowns(p);
  E.setCE(p, Gr.maxCE(p));
  p.location = { x: 0, y: 64, z: 0 }; p._view = { x: 1, y: 0, z: 0 };
  p._max = 40; p._hp = 40;
  p.removeEffect("resistance"); // (a miracle or a spare body leaves you untouchable for a moment)
}
const zombie = (x, z = 0) => { const e = spawn("minecraft:zombie", { x, y: 64, z }); e._max = 400; e._hp = 400; return e; };
const clear = () => { for (const e of H.entities) if (e !== p && e !== other) e._valid = false; };

// Copy: what someone near you just used, you use
await ready("copy");
const caster = mkPlayer("Nobara");
caster.location = { x: 6, y: 64, z: 0 };
Copy.noteMove(caster, "red");
check("Copy sees the last technique used near you", Copy.lastSeen(p) === "red");
let z = zombie(4);
await use(p, "jjk:copy_mimic");
await tick(2);
check("…and uses it as its own", Copy.copiedOf(p)[0] === "red" && z._dmgLog.length > 0);
Copy.noteMove(caster, "unlimited_void");
check("domains can't be copied", Copy.lastSeen(p) !== "unlimited_void");
await use(p, "jjk:copy_rika");
const rika = H.entities.find((e) => e.typeId === "jjk:rika" && e._valid);
check("Rika manifests for her owner", !!rika && rika._props["jjk:owner"] === p.id && rika._events.includes("jjk:tamed"));
T.resetCooldowns(p);
E.setCE(p, Gr.maxCE(p));
const ce = E.getCE(p);
await use(p, "jjk:copy_rika");
check("…only one Rika at a time (and that costs nothing)", H.entities.filter((e) => e.typeId === "jjk:rika" && e._valid).length === 1 && E.getCE(p) === ce);
clear();

// Miracles: stored, and spent by themselves to save you
await ready("miracles");
Mir.setMiracles(p, 0);
await use(p, "jjk:miracle_blessings");
check("Counting Blessings stores a miracle", Mir.miraclesOf(p) === 1);
p._hp = 40;
p.applyDamage(34, { cause: "entityAttack" });
await tick(1);
check("a miracle saves you at a quarter of your health", p._hp >= 20 && Mir.miraclesOf(p) === 0, `${p._hp}`);
clear();

// Borrowed Body: one blow that would leave you near death — and you're in a spare body
await ready("brain_transplant");
await use(p, "jjk:brain_borrowed");
p.applyDamage(36, { cause: "entityAttack" });
await tick(1);
check("Borrowed Body: back to full health", p._hp === p.getComponent("minecraft:health").effectiveMax, `${p._hp}`);
await tick(12);
p.removeEffect("resistance");
p._hp = 40;
p.applyDamage(36, { cause: "entityAttack" });
await tick(1);
check("…once", p._hp < 10, `${p._hp}`);
clear();

// Rot: the blood marks them, Decay finds everyone rotting
await ready("rot");
z = zombie(3);
await use(p, "jjk:rot_blood");
check("Rotting Blood: they rot", Rot.rotting(z) && !!z.getEffect("poison"));
T.resetCooldowns(p); E.setCE(p, Gr.maxCE(p));
const far = zombie(15);
Rot.rot(far, 8);
const before = hp(far);
await use(p, "jjk:rot_decay");
check("Decay reaches the rotting far away", hp(far) < before && !!far.getEffect("wither"));
clear();

// Ice: Absolute Zero freezes everything near
await ready("ice_formation");
z = zombie(5);
await use(p, "jjk:ice_absolute");
check("Absolute Zero: frozen solid", C.stunned(z) && z._dmgLog.length > 0);
clear();

// The puppets and the dead fight for you
await ready("puppet");
await use(p, "jjk:puppet_corpses");
const corpses = H.entities.filter((e) => e.typeId === "jjk:cursed_corpse" && e._valid);
check("two cursed corpses, owned by you", corpses.length === 2 && corpses.every((e) => e._props["jjk:owner"] === p.id));
clear();
await ready("seance");
await use(p, "jjk:seance_dead_army");
const dead = H.entities.filter((e) => e.typeId === "jjk:cursed_corpse" && e._valid);
check("Army of the Dead: three dead sorcerers rise", dead.length === 3 && dead.every((e) => e._events.includes("jjk:as_dead")));
clear();
await ready("seance");
await use(p, "jjk:seance_descent");
check("Heavenly Descent: no sure-hit can find you", D.sureShields.some((f) => f(p)));
clear();

// Black birds: Crow's Eye marks them, and you hit the marked harder
await ready("black_bird");
z = zombie(6);
await use(p, "jjk:bird_eye");
await tick(2); // (the crows find them)
const plain = zombie(6, 3);
const a0 = hp(z), b0 = hp(plain);
C.hurt(p, z, 10);
C.hurt(p, plain, 10);
check("Crow's Eye: +25% on the marked", Math.abs((a0 - hp(z)) / (b0 - hp(plain)) - 1.25) < 0.02, `${a0 - hp(z)} vs ${b0 - hp(plain)}`);
clear();

// Curtain: whoever was inside can't leave until it lifts
await ready("blood", 600);
z = zombie(6);
await use(p, "jjk:curtain");
check("Curtain (Grade 3): a black barrier falls", H.entities.some((e) => e.typeId === "jjk:domain_dome" && e._valid && e._events.includes("jjk:as_curtain")));
await tick(6);
z.location = { x: 30, y: 64, z: 0 };
await tick(6);
check("…and whoever was inside is thrown back in", Math.hypot(z.location.x, z.location.z) <= B.CURTAIN_RADIUS, JSON.stringify(z.location));
const outsider = zombie(40);
await tick(6);
check("…but no one outside is pulled in", outsider.location.x === 40);
T.resetCooldowns(p); E.setCE(p, Gr.maxCE(p));
await use(p, "jjk:curtain");
check("…one curtain at a time", B.activeCurtains().length === 1);
await tick(B.CURTAIN_TICKS);
check("…and it lifts after 30 s", B.activeCurtains().length === 0 && !H.entities.some((e) => e.typeId === "jjk:domain_dome" && e._valid));
clear();

// New Shadow Style: a little circle no sure-hit enters, and the first to step in is cut
await ready("blood", 600);
await use(p, "jjk:new_shadow_style");
check("New Shadow Style: no sure-hit can touch you", Sum.marked(p, "nss") && D.sureShields.some((f) => f(p)));
z = zombie(2);
await tick(2);
check("…and the first enemy to step in is cut", z._dmgLog.length === 1 && !Sum.marked(p, "nss"));
clear();
await ready("blood", 0);
p._bars.length = 0;
await use(p, "jjk:curtain");
check("the barrier arts unlock at Grade 3", p._bars.some((x) => x.includes("unlocks at")));
await ready("heavenly");
p._bars.length = 0;
await use(p, "jjk:new_shadow_style");
check("Heavenly Restriction has no cursed energy for them", p._bars.some((x) => x.includes("Heavenly Restriction")));
check("the barrier arts are universal", ["curtain", "new_shadow_style"].every((id) => T.MOVES[id].universal && id in T.UNIVERSAL));

// --- the cast uses them -----------------------------------------------------------------------------------------------------
const cast = S.CAST;
check("Yuta fights with Copy and Rika", cast.yuta.tech === "copy" && cast.yuta.clan === "sugawara" && cast.yuta.moves.some(([m]) => m === "copy_pure_love"));
check("Mei Mei fights with her crows", cast.mei_mei.tech === "black_bird" && cast.mei_mei.moves.some(([m]) => m === "bird_dive"));
const unknown = Object.values(cast).flatMap((c) => c.moves.map(([m]) => m))
  .filter((m) => !T.MOVES[m] && !N.NPC_MOVES[m] && !(m.endsWith("~alt") && T.MOVES[m.slice(0, -4)]?.alt)); // (~alt: a tool's second art)
check("every move the cast uses exists", unknown.length === 0, unknown.join(","));
done();
