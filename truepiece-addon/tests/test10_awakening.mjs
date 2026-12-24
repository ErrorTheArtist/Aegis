import { H, OWN_SOUNDS, boot, check, done, fire, join, kill, lastBar, look, mkPlayer, msgs, setBlock, tick, hp } from "./harness.mjs";
import { ItemStack, system } from "@minecraft/server";

await boot();
const F = await import("./fruits.mjs");
const C = await import("./core.mjs");
const A = await import("./awakening.mjs");
const CI = await import("./cinematic.mjs");
const { AWAKENING } = await import("./awakening_shots.mjs");

const ORIGIN = { x: 900.5, y: 64, z: 0.5 };
const at = (dx, dz) => ({ x: ORIGIN.x + dx, y: 64, z: ORIGIN.z + dz });
const near = (a, b, eps = 0.05) => Math.hypot(a.x - b.x, a.y - b.y, a.z - b.z) < eps;
const head = (p) => p._equip.Head?.typeId;
const chest = (p) => p._equip.Chest?.typeId;
const played = (p, name, from = 0) => H.played.filter(([id, n, t]) => id === p.id && t >= from && n === `animation.truepiece.player.${name}`);
const cams = (p, from = 0) => p._cam.filter((c) => c.t >= from && c.at);
const locked = (p) => [1, 4, 6, 7, 8].every((c) => p._perm[c] === false);
const freed = (p) => [1, 4, 6, 7, 8].every((c) => p._perm[c] !== false);
const until = async (p, secs) => {
  const goal = CI.filmOf(p).t0 + Math.ceil(secs * 20);
  while (CI.watching(p) && system.currentTick < goal) await tick(1);
};

async function nika(name, loc, armour = false) {
  const p = mkPlayer(name, { ...loc });
  look(p, { x: 0, y: 0, z: 1 });
  await join(p);
  await tick(12);
  F.grantFruit(p, "nika");
  F.setLevel(p, 100);
  F.syncSkills(p, true);
  if (armour) {
    p._equip.Head = new ItemStack("minecraft:diamond_helmet", 1);
    p._equip.Chest = new ItemStack("minecraft:iron_chestplate", 1);
  }
  return p;
}

check("the shot list is in time order", ["moves", "shots", "fades", "titles", "poses", "gear", "fx", "shakes", "sounds"].every((k) =>
  AWAKENING[k].every((e, i, a) => i === 0 || a[i - 1].t <= e.t)));
check("it lasts as long as the score", AWAKENING.length === 121.2 && AWAKENING.shots.at(-1).t < AWAKENING.length);
check("every pose has an animation", AWAKENING.poses.every((x) => H.animNames.has(`animation.truepiece.player.${x.anim}`)
  && (!x.still || H.animNames.has(`animation.truepiece.player.${x.still}`))));
check("the score is a sound of the pack", OWN_SOUNDS.has("truepiece.awakening"));

const p = await nika("Luffy", ORIGIN, true);
const other = mkPlayer("Zoro", at(4, 4));
await join(other);
await tick(2);
check("Gear Fifth isn't awoken yet", !A.awoken(p) && C.setting("cutscenes") === true);
const t0 = system.currentTick;
const before = { ...p.location };
check("the first Gear Fifth plays the awakening instead", F.cast(p, "nika_gear5") === false && CI.watching(p) && F.formOf(p) === "");
check("no cooldown is spent on it", !p._cds.truepiece_nika_gear5 && F.cooldownLeft(p, "nika_gear5") === 0);
check("the score plays for the watcher alone", p._heard.some(([id]) => id === "truepiece.awakening")
  && !other._heard.some(([id]) => id === "truepiece.awakening") && p._music.some(([id]) => id === "stop"));
check("the camera is taken", cams(p).length >= 1 && locked(p) && p._hud === "hidden");
check("you lie down", played(p, "g5_lie").length === 1);
const fr = CI.filmOf(p).fr;
check("your body is centred where you lie", near(p.location, CI.spot(fr, [-0.85, 0, 0])), [p.location, before]);
await tick(3);
check("skills are refused while you watch", F.cast(p, "nika_pistol") === false && /Sneak to skip/.test(lastBar(p)));
const hp0 = hp(p);
p.applyDamage(6, { cause: "entityAttack", damagingEntity: other });
await tick(1);
check("you can't be hurt while you watch", hp(p) === hp0);
await until(p, 3.0);
check("the heart beats for players nearby", other._heard.filter(([id]) => id === "mob.warden.heartbeat").length >= 1
  && !p._heard.some(([id]) => id === "mob.warden.heartbeat"));
check("the camera shakes on the heartbeat", p._cam.some((c) => c.shake && c.t >= t0 + 40));
await until(p, 29.2);
check("the drums start at the drop", p._cam.some((c) => c.shake === 1 && Math.abs(c.t - t0 - 574) <= 1));
await until(p, 41.0);
check("the sleeping face shows", head(p) === "truepiece:nika_sun_sleep" && chest(p) === "minecraft:iron_chestplate");
check("your helmet is kept safe", p._inv._s.some((s) => s?.typeId === "minecraft:diamond_helmet"));
await until(p, 41.5);
check("the gear stays on while you watch", head(p) === "truepiece:nika_sun_sleep");
await until(p, 58.6);
check("then the grin", head(p) === "truepiece:nika_sun_grin");
await until(p, 66.5);
check("you sit up", played(p, "g5_rise").length === 1);
await until(p, 69.6);
check("you stand in the Sun God's clothes", chest(p) === "truepiece:nika_sun_body" && !p._equip.Legs && !p._equip.Feet
  && played(p, "g5_stand").length >= 1);
check("you stand where you started", near(p.location, before));
check("the moon rises", H.particles.some((x) => x.id === "truepiece:moon"));
await until(p, 79.7);
check("you walk out on open ground", played(p, "g5_walk").length === 1 && CI.filmOf(p).moving === true);
await until(p, 81.4);
check("the walk carries you forward", near(p.location, CI.spot(fr, [1.3 * (81.3 - 79.53), 0, 0]), 0.06));
await until(p, 83.1);
check("then you're back on your mark", near(p.location, before) && played(p, "g5_walk").length === 3);
await until(p, 86.0);
check("you stretch", played(p, "g5_stretch").length === 1);
await until(p, 89.5 + 13.3);
check("the letters spell GEAR", ["G", "E"].every((ch) => p._titles.some(([t]) => t.endsWith(ch))));
await until(p, 89.5 + 24.2);
check("you laugh", head(p) === "truepiece:nika_sun_laugh" && played(p, "g5_face").length >= 1);
await until(p, 89.5 + 30.0);
check("GEAR 5", p._titles.some(([t]) => t.includes("GEAR §d5")) && played(p, "g5_hero").length === 1);
const fades = p._cam.filter((c) => c.fade).length;
check("the screen flashes", fades >= 15, fades);
await until(p, 121.3);
await tick(2);
check("the cutscene ends", !CI.watching(p) && freed(p) && p._hud === "shown" && p._cam.at(-1)?.clear !== undefined);
check("Gear Fifth is awoken and starts", A.awoken(p) && F.formOf(p) === "sun");
check("without the usual entrance", played(p, "gear5").length === 0);
check("the Sun God's gear is worn", head(p) === "truepiece:nika_sun_head" && chest(p) === "truepiece:nika_sun_body");
check("the score is left to finish", !H.cmds.some(([id, c]) => id === p.id && c.startsWith("stopsound")));
check("the film's state is cleared", CI.filmOf(p) === undefined && !C.pget(p, "film", undefined));
F.cast(p, "nika_gear5");
await tick(2);
check("your armour comes back when Gear Fifth ends", F.formOf(p) === "" && head(p) === "minecraft:diamond_helmet"
  && chest(p) === "minecraft:iron_chestplate");
F.setCooldown(p, "nika_gear5", 1);
await tick(2);
check("Gear Fifth starts at once from then on", F.cast(p, "nika_gear5") && F.formOf(p) === "sun" && !CI.watching(p)
  && played(p, "gear5").length === 1);
F.cast(p, "nika_gear5");
await tick(2);

const q = await nika("Nami", at(20, 0));
q.isSneaking = true;
F.cast(q, "nika_gear5");
check("a second player starts theirs", CI.watching(q));
await tick(60);
check("a sneak held from before doesn't skip", CI.watching(q));
q.isSneaking = false;
await tick(3);
q.isSneaking = true;
await tick(2);
check("a fresh sneak skips", !CI.watching(q) && freed(q) && q._hud === "shown");
check("you're put back on your mark", near(q.location, at(20, 0)));
q.isSneaking = false;
check("the score stops on a skip", H.cmds.some(([id, c]) => id === q.id && c === "stopsound @s truepiece.awakening"));
check("and Gear Fifth starts", A.awoken(q) && F.formOf(q) === "sun");
F.cast(q, "nika_gear5");
await tick(2);

C.setSetting("cutscenes", false);
const r = await nika("Usopp", at(40, 0));
check("the world settings can switch it off", F.cast(r, "nika_gear5") && F.formOf(r) === "sun" && !CI.watching(r) && !A.awoken(r));
F.cast(r, "nika_gear5");
C.setSetting("cutscenes", true);
const s = await nika("Sanji", at(60, 0));
C.pset(s, "cine_off", true);
check("each player can switch it off", F.cast(s, "nika_gear5") && F.formOf(s) === "sun" && !CI.watching(s));
F.cast(s, "nika_gear5");
C.pset(s, "cine_off", false);

const u = await nika("Chopper", at(80, 0));
u._ground = false;
check("in the air Gear Fifth starts as usual", F.cast(u, "nika_gear5") && F.formOf(u) === "sun" && !CI.watching(u));
check("with a hint for later", /awakening plays when you use it/.test(msgs(u)));
F.cast(u, "nika_gear5");
u._ground = true;

const v = await nika("Robin", at(100, 0));
for (let dx = -2; dx <= 2; dx++) for (let dz = -2; dz <= 2; dz++) if (Math.abs(dx) === 2 || Math.abs(dz) === 2) {
  setBlock(Math.floor(v.location.x) + dx, 64, Math.floor(v.location.z) + dz, "minecraft:stone");
}
check("a cramped spot has no room to lie down", A.pickYaw(v) === undefined && /open, flat ground/.test(A.whyNot(v)));
check("so Gear Fifth starts as usual there", F.cast(v, "nika_gear5") && F.formOf(v) === "sun");
F.cast(v, "nika_gear5");

const w = await nika("Franky", at(120, 0), true);
const wb = { ...w.location };
F.cast(w, "nika_gear5");
await until(w, 41);
check("Franky is watching in the sleeping face", head(w) === "truepiece:nika_sun_sleep");
await fire("w.playerLeave", { playerId: w.id });
await tick(3);
check("leaving drops the cutscene", !CI.watching(w));
await join(w);
await tick(8);
check("rejoining gives everything back", freed(w) && w._hud === "shown" && head(w) === "minecraft:diamond_helmet"
  && !C.pget(w, "film", undefined) && !A.awoken(w));

const x = await nika("Brook", at(140, 0), true);
F.cast(x, "nika_gear5");
await until(x, 70);
await kill(x);
await tick(2);
check("dying ends the cutscene", !CI.watching(x) && freed(x) && !A.awoken(x));
check("and takes the gear off", ![x._equip.Head, x._equip.Chest].some((i) => i?.hasTag("truepiece:form")));

const y = await nika("Jinbe", at(160, 0));
C.pset(y, "awoken_sun", true);
const rows = F.menuHooks.extra.flatMap((f) => f(y));
check("the menu offers a replay and a switch", rows.length === 2 && /^Watch the awakening/.test(rows[0][0])
  && /^Awakening cutscene\n§2On/.test(rows[1][0]) && rows[0][2] === "film" && rows[1][2] === "on" && rows[1][3] === true);
rows[1][1]();
check("the switch turns it off for you", C.pget(y, "cine_off", false) === true && /switched off/.test(msgs(y)));
rows[0][1]();
await tick(2);
check("the replay plays", CI.watching(y));
await until(y, 121.3);
await tick(2);
check("a replay doesn't start Gear Fifth", !CI.watching(y) && F.formOf(y) === "" && !y._equip.Head);
check("not a Nika user, no menu rows", F.menuHooks.extra.flatMap((f) => f(other)).length === 0);

const z = await nika("Vivi", at(180, 0));
F.cast(z, "nika_gear5");
const st = CI.filmOf(z);
st.t0 -= 20 * 200;
await tick(2);
check("a film that runs late still ends", !CI.watching(z) && freed(z) && F.formOf(z) === "sun");
F.cast(z, "nika_gear5");

done();
