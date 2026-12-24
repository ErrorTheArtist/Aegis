import { ItemStack } from "@minecraft/server";
import { H, boot, check, choose, done, fill, hold, iconsExist, items, join, kill, lastForm, look, mkPlayer, msgs, respawn, shown, slotOf, spawn, tick, use, world } from "./harness.mjs";

await boot();
const F = await import("./fruits.mjs");
const C = await import("./core.mjs");
const R = await import("./records.mjs");
const M = await import("./menu.mjs");
const FRUIT_COUNT = Object.keys(F.FRUITS).length;

const plain = (t) => t.replace(/§./g, "");
const at = (x) => ({ x, y: 64, z: 9000 });
const book = (p) => slotOf(p, "logbook");

const nami = mkPlayer("Nami", at(0));
await join(nami);
await tick(25);
check("a new player gets a Logbook on the last hotbar slot", book(nami) === 8, items(nami));
const stack = nami._inv.getItem(8);
check("it can't leave the inventory and stays on death", stack.lockMode === "inventory" && stack.keepOnDeath === true);
check("they're told what it is", /You got a Logbook/.test(msgs(nami)));
nami._inv.setItem(20, new ItemStack("truepiece:logbook", 1));
await tick(100);
check("a second Logbook is taken away", nami._inv._s.filter((s) => s?.typeId === "truepiece:logbook").length === 1);
nami._inv.setItem(8, undefined);
await tick(100);
check("a lost Logbook comes back", book(nami) >= 0);

let n = shown.length;
await use(nami, "truepiece:logbook");
await tick(2);
let hub = shown[n]?.form;
check("using the Logbook opens it", hub?._title === "TruePiece Logbook" && shown[n].player === "Nami");
check("without a fruit it explains fruits", /haven't eaten a Devil Fruit/.test(hub._body) && hub._body.includes(`Encyclopedia: §b0§7/${FRUIT_COUNT}`), hub._body);
check("and offers no skill pages", !hub.buttons.some((b) => /^(Skill Book|Hotbar Layout|My Devil Fruit)/.test(b.text)) && hub.buttons.some((b) => /^Devil Fruits\n/.test(b.text)));
check("players get no admin panel", !hub.buttons.some((b) => /Admin/.test(b.text)));

choose(/^Fruit Encyclopedia/, "Nami");
choose(/^\?\?\?/, "Nami");
await M.openHub(nami);
const dex0 = lastForm("Nami", /Encyclopedia/);
check("unfound fruits are blank pages", dex0.buttons.filter((b) => /^\?\?\?\n/.test(b.text)).length === FRUIT_COUNT && dex0.buttons.every((b) => !/Uo Uo|Hito|Pika/.test(b.text)));
check("with a silhouette for an icon", dex0.buttons.filter((b) => /^\?\?\?/.test(b.text)).every((b) => /ui\/truepiece\/unknown_/.test(b.icon)));
check("a blank page says how to fill it", /still blank/.test(lastForm("Nami", /^\?\?\?$/)._body));

nami._inv.setItem(3, new ItemStack("truepiece:fruit_hito", 1));
await tick(100);
check("holding a fruit fills its page", R.dexOf(nami).hito === 1 && /New Logbook page/.test(msgs(nami)));
choose(/^Fruit Encyclopedia/, "Nami");
choose(/^Hito Hito: Human\n/, "Nami");
await M.openHub(nami);
const entry = lastForm("Nami", /^Hito Hito: Human$/);
check("a filled page shows its forms and skills", /Heavy Point/.test(entry._body) && /Kokutei Cross/.test(entry._body) && /mastery 85/.test(entry._body));
nami._inv.setItem(3, undefined);

const zoro = mkPlayer("Zoro", at(4));
F.grantFruit(zoro, "seiryu");
F.setLevel(zoro, 33);
look(nami, { x: 1, y: 0, z: 0 });
n = shown.length;
await use(nami, "truepiece:logbook");
await tick(2);
const zcard = shown[n]?.form;
check("aiming the Logbook at a player shows their card", zcard?._title === "Zoro's card" && /Uo Uo no Mi/.test(zcard._body) && /Mastery §b33/.test(zcard._body), zcard?._title);
check("and fills in their fruit's page", R.dexOf(nami).seiryu === 1);
look(nami, { x: -1, y: 0, z: 0 });
n = shown.length;
await use(nami, "truepiece:logbook");
await tick(2);
check("aiming at nobody opens the Logbook", shown[n]?.form._title === "TruePiece Logbook");

const robin = mkPlayer("Robin", at(-30));
F.grantFruit(robin, "nika");
choose(/^Players Online/, "Nami");
await M.openHub(nami);
const crew = lastForm("Nami", /^Players Online$/);
check("the strongest player is listed first", /^Zoro\n/.test(crew.buttons[0].text), crew.buttons.map((b) => b.text));
check("an unknown fruit stays a secret", crew.buttons.some((b) => /^Robin\n§8Level 1 · a Devil Fruit user/.test(b.text)) && crew.buttons.some((b) => /^Zoro\n§8Level 1 · Uo Uo: Seiryu · mastery 33/.test(b.text)));

const luffy = mkPlayer("Luffy", at(40));
F.grantFruit(luffy, "seiryu");
await tick(5);
check("eating a fruit fills its page", R.dexOf(luffy).seiryu === 2 && R.records(luffy).eaten === 1);
choose(/^My Devil Fruit/, "Luffy");
await M.openHub(luffy);
hub = lastForm("Luffy", /Logbook/);
check("with a fruit the Logbook shows mastery and form", /Mastery §b1/.test(hub._body) && /Form: §3Human/.test(hub._body) && /Skills ready: §a2§7\/2/.test(hub._body), hub._body);
check("and has the skill pages", ["My Devil Fruit", "Skill Book", "Hotbar Layout"].every((t) => hub.buttons.some((b) => b.text.startsWith(t))));
const fpage = lastForm("Luffy", /^Uo Uo: Seiryu$/);
check("the fruit page tells the next unlock", /Next unlock: .*Flame Clouds.*mastery §b10/.test(fpage._body));
check("forms are listed with their state", fpage.buttons.some((b) => /^Hybrid\n§8Unlocks at mastery 40/.test(b.text)) && fpage.buttons.some((b) => /^Dragon\n§8Unlocks at mastery 60/.test(b.text)));

F.setLevel(luffy, 45);
choose(/^My Devil Fruit/, "Luffy");
choose(/^Hybrid\n§2Ready/, "Luffy");
choose(/^Transform/, "Luffy");
await M.openHub(luffy);
await tick(2);
check("a form page can transform you", F.formOf(luffy) === "hybrid");
check("and tells its skills", /Ragnaraku/.test(lastForm("Luffy", /^Hybrid$/)._body));
check("transforming counts", R.records(luffy).forms === 1);
F.endForm(luffy);
await tick(2);

const z = spawn("minecraft:zombie", at(43));
C.hurt(luffy, z, 1000);
await tick(2);
check("defeating a foe with a skill counts", R.records(luffy).foes === 1 && R.records(luffy).dmg === 20, R.records(luffy));
F.setCooldown(luffy, "seiryu_bolo", 0);
look(luffy, { x: 1, y: 0, z: 0 });
F.cast(luffy, "seiryu_bolo");
check("casting a skill counts", R.records(luffy).used === 1);

choose(/^Skill Book/, "Luffy");
choose(/^Bolo Breath\n/, "Luffy");
choose(/^Stop carrying it/, "Luffy");
await M.openHub(luffy);
check("a skill can be put away", slotOf(luffy, "seiryu_bolo") < 0 && F.hiddenSkills(luffy).has("seiryu_bolo"));
await tick(100);
check("and stays away", slotOf(luffy, "seiryu_bolo") < 0);
check("the Skill Book says so", /Not carried/.test(lastForm("Luffy", /^Bolo Breath$/)._body));
choose(/^Skill Book/, "Luffy");
choose(/^Bolo Breath\n/, "Luffy");
choose(/^Carry it again/, "Luffy");
await M.openHub(luffy);
check("and carried again", slotOf(luffy, "seiryu_bolo") >= 0 && !F.hiddenSkills(luffy).has("seiryu_bolo"));

luffy._inv.setItem(4, new ItemStack("minecraft:dirt", 3));
const human = ["seiryu_bolo", "seiryu_kaifu", "seiryu_clouds", "seiryu_thunder", "seiryu_hybrid", "seiryu_tatsumaki"];
choose(/^Hotbar Layout/, "Luffy");
choose(/^Human skills/, "Luffy");
fill((form) => {
  const v = { "Bolo Breath": 4, Kaifu: 9, "Flame Clouds": 10, "Thunder Bagua": 0, "Hybrid Form": 7, Tatsumaki: 1 };
  return form.fields.map((f) => v[f.label]);
}, "Luffy");
await M.openHub(luffy);
const lay = lastForm("Luffy", /^Human skills$/);
check("the layout lists the unlocked skills of a set", JSON.stringify(lay.fields.map((f) => f.label)) === JSON.stringify(human.map((id) => plain(F.MOVES[id].name))), lay.fields.map((f) => f.label));
check("a form's toggle can't be left behind", lay.fields.find((f) => f.label === "Hybrid Form").items.length === 10 && lay.fields.find((f) => f.label === "Kaifu").items.length === 11);
check("skills go where you put them", slotOf(luffy, "seiryu_bolo") === 4 && slotOf(luffy, "seiryu_thunder") === 0 && slotOf(luffy, "seiryu_tatsumaki") === 1 && slotOf(luffy, "seiryu_hybrid") === 7, items(luffy));
check("an inventory skill stays off the hotbar", slotOf(luffy, "seiryu_kaifu") >= 9);
check("a skill you don't carry is gone", slotOf(luffy, "seiryu_clouds") < 0);
check("what was in the way moves to the inventory", luffy._inv._s.findIndex((s) => s?.typeId === "minecraft:dirt") >= 9);
check("the layout is saved", /Hotbar layout saved/.test(msgs(luffy)));
await tick(100);
check("the layout holds on the next sync", slotOf(luffy, "seiryu_bolo") === 4 && slotOf(luffy, "seiryu_kaifu") >= 9 && slotOf(luffy, "seiryu_clouds") < 0);

choose(/^Hotbar Layout/, "Luffy");
choose(/^Hybrid skills/, "Luffy");
fill((form) => form.fields.map((f, i) => [2, 7, 3][i]), "Luffy");
await M.openHub(luffy);
check("a form's skill can't take its toggle's slot", /Kamaitachi and Hybrid Form picked the same slot/.test(msgs(luffy)), msgs(luffy));
check("locked form skills aren't in its layout", lastForm("Luffy", /^Hybrid skills$/).fields.length === 2);
F.cast(luffy, "seiryu_hybrid");
await tick(2);
check("form skills go to their own layout", slotOf(luffy, "hybrid_ragnaraku") === 2 && slotOf(luffy, "seiryu_hybrid") === 7 && slotOf(luffy, "hybrid_tail") < 0, items(luffy));
check("the clashing one waits in the inventory", slotOf(luffy, "hybrid_kamaitachi") >= 9, items(luffy));
F.endForm(luffy);
await tick(2);
check("and the human layout comes back", slotOf(luffy, "seiryu_bolo") === 4 && slotOf(luffy, "seiryu_thunder") === 0);

choose(/^Hotbar Layout/, "Luffy");
choose(/^Reset the layout/, "Luffy");
await M.openHub(luffy);
check("resetting brings every skill back", slotOf(luffy, "seiryu_clouds") >= 0 && !F.hiddenSkills(luffy).size && slotOf(luffy, "seiryu_bolo") <= 8);
check("the layout page shows the hotbar", /Your hotbar now/.test(lastForm("Luffy", /^Hotbar Layout$/)._body) && /Logbook/.test(lastForm("Luffy", /^Hotbar Layout$/)._body));

choose(/^Settings/, "Luffy");
fill([true, false, true], "Luffy");
await M.openHub(luffy);
luffy.isSneaking = true;
n = shown.length;
F.setCooldown(luffy, "seiryu_kaifu", 0);
hold(luffy, "truepiece:seiryu_kaifu", slotOf(luffy, "seiryu_kaifu"));
await use(luffy, "truepiece:seiryu_kaifu");
await tick(2);
check("with sneak-open off, sneak + use casts", shown.length === n && F.cooldownLeft(luffy, "seiryu_kaifu") > 0);
luffy.isSneaking = false;
choose(/^Settings/, "Luffy");
fill([false, true, true], "Luffy");
await M.openHub(luffy);
check("switching the Logbook off takes it away", book(luffy) < 0 && /\/truepiece:fruit/.test(msgs(luffy)));
await tick(100);
check("and it stays away", book(luffy) < 0);
choose(/^Settings/, "Luffy");
fill([true, true, true], "Luffy");
await M.openHub(luffy);
check("switching it back on brings it", book(luffy) >= 0);

C.setSetting("logbook", false);
await tick(100);
check("the world setting takes every Logbook away", [nami, zoro, luffy].every((p) => book(p) < 0));
C.setSetting("logbook", true);
await tick(100);
check("and gives them back", [nami, zoro, luffy].every((p) => book(p) >= 0));

const before = R.records(luffy).play;
await tick(200);
check("time played is counted", R.records(luffy).play >= before + 10);
const saved = JSON.parse(luffy.getDynamicProperty("tp:rec"));
check("records are saved on the player", saved.used === 2 && saved.foes === 1 && saved.forms === 2 && saved.eaten === 1 && saved.dmg === 20, saved);
await kill(luffy);
await tick(2);
check("deaths are counted", R.records(luffy).deaths === 1);
await respawn(luffy);
await tick(30);
check("the Logbook survives death", book(luffy) >= 0);
choose(/^Records/, "Luffy");
await M.openHub(luffy);
const rec = lastForm("Luffy", /^Records$/);
check("the records page shows it all", /Skills used: §b2/.test(rec._body) && /Foes defeated: §b1/.test(rec._body) && /Deaths: §b1/.test(rec._body) && /Highest mastery: §b45/.test(rec._body), rec._body);

const op = mkPlayer("Admin", at(80));
op.commandPermissionLevel = 2;
op.playerPermissionLevel = 2;
look(op, { x: -1, y: 0, z: 0 });
luffy.teleport(at(76));
choose(/^Manage this player/, "Admin");
n = shown.length;
await use(op, "truepiece:logbook");
await tick(2);
check("admins can manage a player from their card", shown[n]?.form._title === "Luffy's card" && shown[n + 1]?.form._title === "Admin · Luffy");

for (const key of ["start", "fruits", "mastery", "forms", "sea", "pvp", "commands"]) {
  choose(/^Guide/, "Admin");
  choose(new RegExp(`^${{ start: "Getting started", fruits: "Devil Fruits", mastery: "Mastery", forms: "Transformations", sea: "The sea", pvp: "Fighting players", commands: "Commands" }[key]}$`), "Admin");
  await M.openHub(op);
}
const guide = shown.filter((s) => s.player === "Admin").map((s) => s.form._body).join("\n");
check("the guide tells this world's rules", /keep your fruit when you die/.test(guide) && /60%/.test(guide) && /The dragon lasts 120 seconds/.test(guide));
check("admins see their commands in the guide", /truepiece:setfruit/.test(guide));

check("no broken text in menus", shown.every((s) => !/undefined|NaN|\[object/.test(s.form._title + s.form._body + s.form.buttons.map((b) => b.text).join("|") + s.form.fields.map((f) => f.label).join("|"))));
check("every button has an icon that exists", shown.every((s) => s.form.buttons.every((b) => b.icon)) && !iconsExist().length, iconsExist());
check("button labels use dark colours", shown.every((s) => s.form.buttons.every((b) => !/§[79a-f]/.test(b.text))), shown.flatMap((s) => s.form.buttons.map((b) => b.text)).filter((t) => /§[79a-f]/.test(t)));
check("no form mixes labels into its buttons", shown.every((s) => s.form.kind !== "action" || !s.form.fields.length));

done();
