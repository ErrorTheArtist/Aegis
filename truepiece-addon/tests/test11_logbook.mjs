import { ItemStack } from "@minecraft/server";
import { boot, check, choose, done, fill, hold, iconsExist, items, join, kill, lastForm, look, mkPlayer, msgs, offers, powerSlot, respawn, shown, slotOf, spawn, tick, use, useSkill, world } from "./harness.mjs";

await boot();
const F = await import("./fruits.mjs");
const C = await import("./core.mjs");
const R = await import("./records.mjs");
const M = await import("./menu.mjs");
const K = await import("./skill_menu.mjs");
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
check("and offers no skill pages", !hub.buttons.some((b) => /^(Skill Book|My Devil Fruit)/.test(b.text)) && hub.buttons.some((b) => /^Devil Fruits\n/.test(b.text)));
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
check("and has the skill pages", ["My Devil Fruit", "Skill Book"].every((t) => hub.buttons.some((b) => b.text.startsWith(t))));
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

check("the first skill of a list is picked by default", K.isPicked(luffy, "seiryu_bolo") && !K.isPicked(luffy, "seiryu_kaifu"));
choose(/^Skill Book/, "Luffy");
choose(/^Kaifu\n/, "Luffy");
choose(/^Pick it in the skill menu/, "Luffy");
await M.openHub(luffy);
check("the Skill Book can pick a skill", K.isPicked(luffy, "seiryu_kaifu") && /Kaifu is picked/.test(msgs(luffy)));
check("and tells how to use it", /Shift.*right-click/.test(msgs(luffy)) && /Shift/.test(lastForm("Luffy", /^Skill Book$/)._body));
choose(/^Skill Book/, "Luffy");
choose(/^Kaifu\n/, "Luffy");
await M.openHub(luffy);
check("its page then says so", lastForm("Luffy", /^Kaifu$/).buttons.some((b) => /^Picked in your skill menu/.test(b.text)));
choose(/^Skill Book/, "Luffy");
choose(/^Dragon Form\n/, "Luffy");
await M.openHub(luffy);
check("a locked skill can't be picked", !lastForm("Luffy", /^Dragon Form$/).buttons.some((b) => /Pick it/.test(b.text)) && !K.pickSkill(luffy, "seiryu_dragon"));
choose(/^Skill Book/, "Luffy");
choose(/^Ragnaraku\n/, "Luffy");
choose(/^Pick it in the skill menu|^Picked/, "Luffy");
await M.openHub(luffy);
check("a form's skills are picked in their own list", K.isPicked(luffy, "hybrid_ragnaraku") && K.isPicked(luffy, "seiryu_kaifu"));
luffy._inv.setItem(powerSlot(luffy), undefined);
choose(/^My Devil Fruit/, "Luffy");
choose(/^Put my power back/, "Luffy");
await M.openHub(luffy);
check("the fruit page puts a lost power back", powerSlot(luffy) >= 0 && /power of the Uo Uo.*is in your inventory/.test(msgs(luffy)), msgs(luffy));
choose(/^Guide/, "Luffy");
choose(/^The skill menu/, "Luffy");
await M.openHub(luffy);
const how = lastForm("Luffy", /^The skill menu$/)._body;
check("the Guide explains the skill menu on every device", /crouch and stand up/.test(how) && /hold the screen/.test(how) && /right-click/.test(how) && /left trigger/.test(how));

choose(/^Settings/, "Luffy");
fill([true, true], "Luffy");
await M.openHub(luffy);
n = shown.length;
luffy.isSneaking = true;
F.resetCooldowns(luffy);
await tick(20);
await useSkill(luffy, "seiryu_kaifu");
await tick(2);
check("using a power while crouching casts, it never opens the Logbook", shown.length === n && F.cooldownLeft(luffy, "seiryu_kaifu") > 0);
luffy.isSneaking = false;
choose(/^Settings/, "Luffy");
fill([false, true], "Luffy");
await M.openHub(luffy);
check("switching the Logbook off takes it away", book(luffy) < 0 && /\/truepiece:fruit/.test(msgs(luffy)));
await tick(100);
check("and it stays away", book(luffy) < 0);
choose(/^Settings/, "Luffy");
fill([true, true], "Luffy");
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
check("records are saved on the player", saved.used === 2 && saved.foes === 1 && saved.forms === 1 && saved.eaten === 1 && saved.dmg === 20, saved);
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
