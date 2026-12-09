import fs from "node:fs";
import path from "node:path";
import { H, mkPlayer, spawn, tick, use, melee, check, done, world, inv } from "./harness.mjs";
await import("./main.mjs");
world.setDynamicProperty("jjk:cinematics", false);
world.setDynamicProperty("jjk:auto_newcomer", false);
world.setDynamicProperty("jjk:auto_daily", false);
world.setDynamicProperty("jjk:curse_path", false);
const T = await import("./techniques.mjs");
const Gr = await import("./grades.mjs");
const C = await import("./combat.mjs");
const Cl = await import("./clans.mjs");
const Tl = await import("./tools.mjs");
const HV = await import("./tech_heavenly.mjs");
const S = await import("./sorcerers.mjs");

const ROOT = process.env.JJK_ROOT;
const json = (f) => JSON.parse(fs.readFileSync(path.join(ROOT, f), "utf8"));
const TOOLS = Object.keys(Tl.TOOL_KIND);

const tanims = json("resource_pack/animations/tools.animation.json").animations;
const panims = json("resource_pack/animations/player.animation.json").animations;
check("six cursed tools, every one a Heavenly Restriction move", TOOLS.length === 6 && TOOLS.every((t) => HV.HEAVENLY[t] && T.MOVES[t]?.tech === "heavenly"));
check("each has an item, a 3D model, an attachable and an icon",
  TOOLS.every((t) => fs.existsSync(path.join(ROOT, `behavior_pack/items/${t}.json`)) && fs.existsSync(path.join(ROOT, `resource_pack/models/entity/tool_${t}.geo.json`))
    && json(`resource_pack/attachables/tool_${t}.json`)["minecraft:attachable"].description.identifier === `jjk:${t}`
    && fs.existsSync(path.join(ROOT, `resource_pack/textures/items/jjk/${t}.png`))));
check("each is carried its own way at rest (a player animation that fades out for a swing)",
  TOOLS.every((t) => tanims[`animation.jjk.carry.${t}`]?.loop && String(tanims[`animation.jjk.carry.${t}`].blend_weight).includes("attack_time")
    && tanims[`animation.jjk.carry.${t}`].bones.rightItem) && !!tanims["animation.jjk.carry.clear"]);
check("each kind of weapon has three strikes; the shoulder carry tips the spear back, the knife turns over",
  ["blade", "staff", "spear", "chain", "dagger"].every((k) => [1, 2, 3].every((i) => panims[`animation.jjk.${k}_${i}`]))
    && tanims["animation.jjk.carry.inverted_spear_of_heaven"].bones.rightItem.rotation[0] < 0
    && tanims["animation.jjk.carry.slaughter_demon"].bones.rightItem.rotation[0] > 90);
check("every art has its animation", ["tool_slam", "tool_dash", "tool_lunge", "tool_iai", "tool_lash", "tool_sweep", "tool_flurry", "tool_backstab"]
  .every((a) => panims[`animation.jjk.${a}`]));
check("every tool has a second art", TOOLS.every((t) => HV.HEAVENLY[t].alt?.run && HV.HEAVENLY[t].alt.cd > 0 && HV.HEAVENLY[t].alt.name));

const b4 = HV.heavenlyBody(Gr.G.FOUR), b2 = HV.heavenlyBody(Gr.G.SEMI_ONE), b0 = HV.heavenlyBody(Gr.G.SPECIAL);
check("Heavenly body grows: Strength I -> II (Semi-Grade 1) -> III (Special), Speed II from Grade 1, Jump Boost II, Regeneration from Grade 3",
  b4.strength === 0 && b2.strength === 1 && b0.strength === 2 && b4.speed === 0 && HV.heavenlyBody(Gr.G.ONE).speed === 1
  && b4.jump_boost === 1 && b4.regeneration === -1 && HV.heavenlyBody(Gr.G.THREE).regeneration === 0 && b0.regeneration === 1);

const O = { x: 9000, y: 64, z: 9000 };
const at = (dx, dz, dy = 0) => ({ x: O.x + dx, y: O.y + dy, z: O.z + dz });
const p = mkPlayer("Toji", at(0, 0));
await tick(12);
T.setTechnique(p, "heavenly");
Gr.setXp(p, 15000);
T.syncItems(p);
await tick(2);
check("Grade 1: all six tools in hand", TOOLS.every((t) => inv(p).includes(`jjk:${t}`)), JSON.stringify(inv(p)));
const hold = (t) => { p.selectedSlotIndex = p._inv._slots.findIndex((s) => s?.typeId === `jjk:${t}`); };
const dummy = (dx, dz) => { const z = spawn("minecraft:zombie", at(dx, dz)); z._max = z._hp = 5000; return z; };
const reset = async () => { p.location = at(0, 0); p._view = { x: 0, y: 0, z: 1 }; p.isSneaking = false; T.resetCooldowns(p); await tick(1); };
const blow = async (z) => { z._lastHurt = -99; z._dmgLog.length = 0; await melee(p, z, 10); await tick(1); return z._dmgLog.at(-1)?.amount ?? 0; };

await reset();
hold("split_soul_katana");
const z1 = dummy(0, 2);
p._anims.length = 0;
const a1 = await blow(z1);
await tick(8);
const a2 = await blow(z1);
await tick(8);
const a3 = await blow(z1);
const mm = (1 + Gr.gradeOf(p) * 0.1) * Cl.clanMelee(p);
check("a tool's blow: +15% mastery for Heavenly Restriction", Math.abs(a1 - 10 * mm * Tl.MASTERY) < 0.05, `${a1} vs ${10 * mm * Tl.MASTERY}`);
check("…the second strike x1.1, the third (the finisher) x1.6", Math.abs(a2 / a1 - 1.1) < 0.01 && Math.abs(a3 / a1 - 1.6) < 0.01, `${a1} ${a2} ${a3}`);
check("…each strike swings its own way (blade 1, 2, 3)", ["blade_1", "blade_2", "blade_3"].every((a) => p._anims.includes(a)), JSON.stringify(p._anims));
check("…the blade's finisher slows them", !!z1.getEffect("slowness"));
await tick(30);
await blow(z1);
check("…a pause longer than 1.2 s starts the combo over", Tl.comboStep(p) === 1);
z1._valid = false;

const finisher = async (tool, dz = 2) => {
  await reset();
  hold(tool);
  const z = dummy(0, dz);
  p._anims.length = 0;
  for (let i = 0; i < 3; i++) {
    await blow(z);
    await tick(6);
  }
  return z;
};
let z = await finisher("slaughter_demon");
check("Slaughter Demon's finisher: they bleed (Wither); its strikes are a knife's", !!z.getEffect("wither") && p._anims.includes("dagger_3"));
z._valid = false;
z = await finisher("inverted_spear_of_heaven");
check("the Inverted Spear's finisher switches their Infinity off", C._state.infinityOff.has(z.id));
check("…with a spear's thrusts", p._anims.includes("spear_1") && p._anims.includes("spear_3"));
z._valid = false;
z = await finisher("playful_cloud");
check("Playful Cloud's finisher sends them flying and stuns them", z._kb.some((k) => k[2] >= 2) && C.stunned(z));
z._valid = false;
z = await finisher("chain_of_a_thousand_miles");
check("the chain's finisher drags them in and slows them", z._kb.some((k) => k[1] < 0) && !!z.getEffect("slowness"));
z._valid = false;

await reset();
hold("inverted_spear_of_heaven");
p._anims.length = 0;
await tick(32);
check("standing still with the spear: it's carried on the shoulder", p._anims.includes("carry.inverted_spear_of_heaven") && Tl.posing(p) === "inverted_spear_of_heaven");
p.location = at(1, 0);
await tick(4);
check("…moving ends it", !Tl.posing(p));
await tick(32);
check("…and standing still brings it back", Tl.posing(p) === "inverted_spear_of_heaven");
z = dummy(0, 2);
await blow(z);
check("…a strike clears it at once", !Tl.posing(p) && p._anims.includes("carry.clear"));
z._valid = false;
p.isSneaking = true;
p._anims.length = 0;
await tick(40);
check("…no carrying pose while sneaking", !p._anims.some((a) => a.startsWith("carry.")));
p.isSneaking = false;
p.selectedSlotIndex = p._inv._slots.findIndex((s) => !s);
await tick(40);
check("…nor with empty hands", !p._anims.some((a) => a.startsWith("carry.")));

const alt = async (tool) => {
  await reset();
  hold(tool);
  p.isSneaking = true;
  p._anims.length = 0;
  await use(p, `jjk:${tool}`);
  p.isSneaking = false;
};
await reset();
z = dummy(0, 2);
await alt("playful_cloud");
check("sneak + right-click: the tool's second art, on a cooldown of its own (the art's own stays ready)",
  T.cooldownLeft(p, "playful_cloud~alt") > 10 && T.cooldownLeft(p, "playful_cloud") === 0 && p._anims.includes("tool_slam"));
await tick(12);
check("Sky Splitter: the smash lands and stuns", z._hp < 5000 && C.stunned(z));
z._valid = false;
await reset();
z = dummy(0, 2);
p._anims.length = 0;
await use(p, "jjk:playful_cloud");
await tick(2);
check("…right-click alone is still the first art", T.cooldownLeft(p, "playful_cloud") > 5 && p._anims.includes("staff_1")
  && T.cooldownLeft(p, "playful_cloud~alt") === 0, `${T.cooldownLeft(p, "playful_cloud")} ${p._anims}`);
await tick(30);
z._valid = false;

z = dummy(0, 4);
await alt("dragon_bone");
await tick(8);
check("Jet Slash: a 7-block dash that cuts whoever it passes", p.location.z - O.z > 6 && z._hp < 5000, `${p.location.z - O.z} ${z._hp}`);
z._valid = false;

z = dummy(0, 3);
await alt("inverted_spear_of_heaven");
await tick(6);
check("Heaven's Lunge: through Infinity, down the line", z._hp < 5000 && C._state.infinityOff.has(z.id));
z._valid = false;

const za = dummy(-2, 3), zb = dummy(2, 3);
await alt("split_soul_katana");
await tick(10);
check("Soul Iai: one cut across everyone in front", za._hp < 5000 && zb._hp < 5000);
za._valid = zb._valid = false;

z = dummy(0, 12);
await alt("chain_of_a_thousand_miles");
await tick(14);
check("Chain Sweep only reaches 6 blocks", z._hp === 5000);
await reset();
await use(p, "jjk:chain_of_a_thousand_miles");
check("Endless Chain: 12 blocks away, hit and dragged in (it carries the spear: through Infinity)",
  z._hp < 5000 && z._kb.some((k) => k[1] < 0) && C._state.infinityOff.has(z.id) && p._anims.includes("tool_lash"));
z._valid = false;

z = dummy(0, 5);
await alt("slaughter_demon");
check("Demon Step: you appear behind them", p.location.z > z.location.z && Math.abs(p.location.z - z.location.z - 1.3) < 0.05, JSON.stringify(p.location));
await tick(6);
check("…and stab them: they bleed", z._hp < 5000 && !!z.getEffect("wither"));
z._valid = false;
await reset();
z = dummy(0, 2.5);
hold("slaughter_demon");
await use(p, "jjk:slaughter_demon");
await tick(14);
check("Flurry: four stabs, and they bleed", z._hp < 5000 && !!z.getEffect("wither") && p._anims.includes("tool_flurry"));
z._valid = false;

check("Toji fights with second arts too", S.CAST.toji.moves.some(([m]) => m.endsWith("~alt")) && S.CAST.maki.moves.some(([m]) => m.endsWith("~alt")));
done();
