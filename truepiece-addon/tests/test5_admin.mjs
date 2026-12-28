import { H, answer, boot, check, choose, command, done, fill, iconsExist, items, lastForm, mkPlayer, msgs, shown, tick, world } from "./harness.mjs";
import { FormCancelationReason } from "@minecraft/server-ui";

const reg = await boot();
const F = await import("./fruits.mjs");
const C = await import("./core.mjs");
const M = await import("./menu.mjs");

check("the fruit enum lists every fruit", JSON.stringify(reg.enums["truepiece:fruit"]) === JSON.stringify(Object.keys(F.FRUITS)));
const names = Object.keys(reg.commands).sort();
check("all commands are registered", JSON.stringify(names) === JSON.stringify(["truepiece:admin", "truepiece:fruit", "truepiece:givefruit", "truepiece:giveship", "truepiece:givesword", "truepiece:info", "truepiece:level", "truepiece:logbook", "truepiece:mastery", "truepiece:removefruit", "truepiece:setfruit"]), names);
check("only the Logbook is open to everyone", Object.values(reg.commands).every(({ def }) => ["truepiece:fruit", "truepiece:logbook"].includes(def.name) === (def.permissionLevel === 0)));
check("no command needs cheats", Object.values(reg.commands).every(({ def }) => def.cheatsRequired === false));

const op = mkPlayer("Admin", { x: 0, y: 64, z: 0 });
op.commandPermissionLevel = 2;
op.playerPermissionLevel = 2;
const user = mkPlayer("Usopp", { x: 5, y: 64, z: 0 });
const other = mkPlayer("Sanji", { x: 9, y: 64, z: 0 });

const n0 = shown.length;
await command(reg, "truepiece:fruit", user);
check("/truepiece:fruit opens the Logbook", shown.length === n0 + 1 && shown[n0].player === "Usopp" && shown[n0].form._title === "TruePiece Logbook");
check("without a fruit the menu explains fruits", /haven't eaten a Devil Fruit/.test(shown[n0].form._body));
check("players don't see the admin panel", !shown[n0].form.buttons.some((b) => /Admin/.test(b.text)));
await command(reg, "truepiece:fruit", op);
check("admins see the admin panel", shown[shown.length - 1].form.buttons.some((b) => /^Admin Panel/.test(b.text)));
const n00 = shown.length;
await command(reg, "truepiece:logbook", user);
check("/truepiece:logbook opens it too", shown.length === n00 + 1 && shown[n00].form._title === "TruePiece Logbook");

check("players can't give fruits", (await command(reg, "truepiece:givefruit", user, [user], "seiryu")).status === 1);
check("nothing was given", !items(user).length);
let r = await command(reg, "truepiece:givefruit", op, [user, other], "seiryu");
check("/truepiece:givefruit gives the item", r.status === 0 && items(user).includes("0:fruit_seiryu") && items(other).includes("0:fruit_seiryu"), [r, items(user)]);
r = await command(reg, "truepiece:givefruit", op, [user], "gomu");
check("an unknown fruit fails", r.status === 1 && /Unknown fruit/.test(r.message));

r = await command(reg, "truepiece:setfruit", op, [user], "seiryu");
check("/truepiece:setfruit grants the power", r.status === 0 && F.fruitOf(user) === "seiryu" && items(user).some((s) => /seiryu_bolo/.test(s)));
F.setLevel(user, 33);
r = await command(reg, "truepiece:setfruit", op, [user], "seiryu");
check("setting a fruit again starts over", F.levelOf(user) === 1);

r = await command(reg, "truepiece:mastery", op, [user], 55);
check("/truepiece:mastery sets mastery", r.status === 0 && F.levelOf(user) === 55);
check("and the skills follow", items(user).some((s) => /seiryu_hybrid/.test(s)) && !items(user).some((s) => /seiryu_dragon/.test(s)));
r = await command(reg, "truepiece:mastery", op, [user], 0);
check("mastery 0 is refused", r.status === 1 && F.levelOf(user) === 55);
r = await command(reg, "truepiece:mastery", op, [user], 101);
check("mastery 101 is refused", r.status === 1);
r = await command(reg, "truepiece:mastery", op, [other], 20);
check("mastery skips players without a fruit", F.fruitOf(other) === "" && F.levelOf(other) === 1);

r = await command(reg, "truepiece:info", op, [user, other]);
check("/truepiece:info reports each player", r.status === 0 && /Usopp: .*Uo Uo no Mi.*mastery 55/.test(r.message) && /Sanji: level 1, no fruit/.test(r.message), r.message);

r = await command(reg, "truepiece:removefruit", op, [user]);
check("/truepiece:removefruit takes the power", r.status === 0 && F.fruitOf(user) === "" && !items(user).some((s) => /seiryu_bolo/.test(s)));

await command(reg, "truepiece:admin", user);
check("players can't open the admin panel", shown.every((s) => !(s.player === "Usopp" && /Admin/.test(s.form._title))));

const plain = (t) => t.replace(/§./g, "");
const fruitItems = (q) => items(q).filter((s) => /fruit_/.test(s)).length;
const [first, second] = Object.keys(F.FRUITS);
const toSanji = () => {
  choose(/^Players/, "Admin");
  choose(/^Sanji\n/, "Admin");
};

toSanji();
choose(/^Give a Devil Fruit/, "Admin");
fill([0], "Admin");
const before = fruitItems(other);
await M.openAdmin(op);
await tick(2);
check("the admin panel gives fruit items", fruitItems(other) === before + 1, items(other));
check("the player page is the admin's", lastForm("Admin")._title === "Admin · Sanji");

toSanji();
choose(/^Grant a power/, "Admin");
fill([0], "Admin");
await M.openAdmin(op);
await tick(2);
check("the admin panel grants a fruit's power", F.fruitOf(other) === first);

F.setLevel(other, 12);
toSanji();
choose(/^Swap their power/, "Admin");
fill([1], "Admin");
choose(/^Cancel/, "Admin");
await M.openAdmin(op);
await tick(2);
check("swapping a power asks first", F.fruitOf(other) === first && F.levelOf(other) === 12 && shown.some((s) => s.form._title === "Swap a power"));
toSanji();
choose(/^Swap their power/, "Admin");
fill([1], "Admin");
choose(/^Replace it/, "Admin");
await M.openAdmin(op);
await tick(2);
check("and swaps it once you confirm", F.fruitOf(other) === second && F.levelOf(other) === 1);

toSanji();
choose(/^Set mastery/, "Admin");
fill([42], "Admin");
await M.openAdmin(op);
await tick(2);
check("the admin panel sets mastery", F.levelOf(other) === 42 && /mastery is now 42/.test(msgs(other)));

const move = Object.keys(F.FRUITS[second].moves)[0];
F.setCooldown(other, move, 400);
toSanji();
choose(/^Reset recharges/, "Admin");
await M.openAdmin(op);
await tick(2);
check("the admin panel resets recharges", F.cooldownLeft(other, move) === 0 && other.getItemCooldown(`truepiece_${move}`) <= 1);

toSanji();
choose(/^Take their fruit/, "Admin");
choose(/^Take it and drop it/, "Admin");
await M.openAdmin(op);
await tick(2);
check("the admin panel takes a fruit", F.fruitOf(other) === "");
check("and can drop it at their feet", H.entities.some((e) => e._valid && e.typeId === "truepiece:drop"));
check("a player without a fruit has no fruit tools", !lastForm("Admin", /Sanji/).buttons.some((b) => /^(Set mastery|Take their fruit|Reset recharges)/.test(b.text)));

choose(/^Devil Fruits/, "Admin");
choose(new RegExp(`^${plain(F.FRUITS[first].title).replace(/ no Mi, Model: /, ": ")}\n`), "Admin");
choose(/^Give me this fruit/, "Admin");
const mine = fruitItems(op);
await M.openAdmin(op);
await tick(2);
check("admins can give themselves any fruit", fruitItems(op) === mine + 1);
check("the fruit page lists who holds it", /Users online: .*Usopp|Nobody online/.test(lastForm("Admin")._body));

choose(/^World settings/, "Admin");
fill((form) => form.fields.filter((f) => f.type === "slider" || f.type === "toggle").map((f) => (f.label.startsWith("Mastery XP") ? 2.5 : f.label.startsWith("Lose your fruit") ? true : f.value)), "Admin");
await M.openAdmin(op);
await tick(2);
const settingsForm = lastForm("Admin", /World settings/);
check("settings show every option", settingsForm.fields.length === Object.keys(C.SETTINGS).length);
check("settings are saved", C.setting("xp_mult") === 2.5 && C.setting("lose_on_death") === true && C.setting("pvp_mult") === 0.6);
C.setSetting("lose_on_death", false);
C.setSetting("xp_mult", 1);
world.setDynamicProperty("tp:set_xp_mult", 99);
check("settings are clamped", C.setting("xp_mult") === 5);
world.setDynamicProperty("tp:set_xp_mult", undefined);

choose(/^Back/, "Admin");
const n1 = shown.length;
await M.openAdmin(op);
await tick(2);
check("Back returns to the Logbook", shown.length === n1 + 2 && shown[n1 + 1].form._title === "TruePiece Logbook");

answer({ cancelationReason: FormCancelationReason.UserBusy, canceled: true }, "Usopp");
choose(/^My Devil Fruit/, "Usopp");
choose(/^Put my skills back/, "Usopp");
F.grantFruit(user, "seiryu");
user._msgs.length = 0;
const n2 = shown.length;
const opened = M.openFruitMenu(user);
await tick(8);
await opened;
check("a busy player gets the Logbook again a moment later", shown.length >= n2 + 3 && shown[n2 + 1].form._title === "TruePiece Logbook");
check("Put my skills back puts skills on the hotbar", /Your skills are on your hotbar/.test(msgs(user)));

choose(/^Skill Book/, "Usopp");
await M.openFruitMenu(user);
const book = lastForm("Usopp", /^Skill Book$/);
const own = Object.values(F.MOVES).filter((m) => m.fruit === F.fruitOf(user));
check("the Skill Book lists every skill of your fruit", own.length >= 8 && own.every((m) => book.buttons.some((b) => b.text.startsWith(`${plain(m.name)}\n`))));
check("and no other fruit's skills", Object.values(F.MOVES).filter((m) => m.fruit !== F.fruitOf(user)).every((m) => !book.buttons.some((b) => b.text.startsWith(`${plain(m.name)}\n`))));
check("no broken text in menus", shown.every((s) => !/undefined|NaN|\[object/.test(s.form._title + s.form._body + s.form.buttons.map((b) => b.text).join("|"))));
check("every button has an icon that exists", shown.every((s) => s.form.buttons.every((b) => b.icon)) && !iconsExist().length, iconsExist());
check("button labels use dark colours", shown.every((s) => s.form.buttons.every((b) => !/§[79a-f]/.test(b.text))), shown.flatMap((s) => s.form.buttons.map((b) => b.text)).filter((t) => /§[79a-f]/.test(t)));

done();
