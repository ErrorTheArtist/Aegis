import { H, answer, boot, check, command, done, items, mkPlayer, msgs, shown, tick, world } from "./harness.mjs";
import { FormCancelationReason } from "@minecraft/server-ui";

const reg = await boot();
const F = await import("./fruits.mjs");
const C = await import("./core.mjs");
const M = await import("./menu.mjs");

check("the fruit enum lists every fruit", JSON.stringify(reg.enums["truepiece:fruit"]) === JSON.stringify(Object.keys(F.FRUITS)));
const names = Object.keys(reg.commands).sort();
check("all commands are registered", JSON.stringify(names) === JSON.stringify(["truepiece:admin", "truepiece:fruit", "truepiece:givefruit", "truepiece:info", "truepiece:mastery", "truepiece:removefruit", "truepiece:setfruit"]), names);
check("only the menu is open to everyone", Object.values(reg.commands).every(({ def }) => (def.name === "truepiece:fruit") === (def.permissionLevel === 0)));
check("no command needs cheats", Object.values(reg.commands).every(({ def }) => def.cheatsRequired === false));

const op = mkPlayer("Admin", { x: 0, y: 64, z: 0 });
op.commandPermissionLevel = 2;
op.playerPermissionLevel = 2;
const user = mkPlayer("Usopp", { x: 5, y: 64, z: 0 });
const other = mkPlayer("Sanji", { x: 9, y: 64, z: 0 });

const n0 = shown.length;
await command(reg, "truepiece:fruit", user);
check("/truepiece:fruit opens the menu", shown.length === n0 + 1 && shown[n0].player === "Usopp");
check("without a fruit the menu explains fruits", /haven't eaten a Devil Fruit/.test(shown[n0].form._body));
check("players don't see the admin panel", !shown[n0].form.buttons.some((b) => /Admin/.test(b.text)));
await command(reg, "truepiece:fruit", op);
check("admins see the admin panel", shown[shown.length - 1].form.buttons.some((b) => /Admin panel/.test(b.text)));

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
check("/truepiece:info reports each player", r.status === 0 && /Usopp: .*Uo Uo no Mi.*mastery 55/.test(r.message) && /Sanji: no fruit/.test(r.message), r.message);

r = await command(reg, "truepiece:removefruit", op, [user]);
check("/truepiece:removefruit takes the power", r.status === 0 && F.fruitOf(user) === "" && !items(user).some((s) => /seiryu_bolo/.test(s)));

await command(reg, "truepiece:admin", user);
check("players can't open the admin panel", shown.every((s) => !(s.player === "Usopp" && /Admin/.test(s.form._title))));

const players = () => world.getAllPlayers().sort((a, b) => a.name.localeCompare(b.name));
const idx = (p) => players().indexOf(p);

answer({ selection: 0 }, "Admin");
answer({ formValues: [idx(other), 0] }, "Admin");
const before = items(other).length;
await M.openAdmin(op);
await tick(2);
check("the admin panel gives fruit items", items(other).length === before + 1, items(other));

answer({ selection: 1 }, "Admin");
answer({ formValues: [idx(other), 0, false] }, "Admin");
await M.openAdmin(op);
await tick(2);
check("the admin panel grants a fruit's power", F.fruitOf(other) === "seiryu");
answer({ selection: 1 }, "Admin");
answer({ formValues: [idx(other), 0, false] }, "Admin");
F.setLevel(other, 12);
await M.openAdmin(op);
await tick(2);
check("granting over a fruit needs the replace toggle", F.levelOf(other) === 12 && /Tick "Replace"/.test(msgs(op)));

answer({ selection: 2 }, "Admin");
answer({ formValues: [idx(other), 42] }, "Admin");
await M.openAdmin(op);
await tick(2);
check("the admin panel sets mastery", F.levelOf(other) === 42 && /mastery is now 42/.test(msgs(other)));

answer({ selection: 3 }, "Admin");
answer({ formValues: [idx(other), true] }, "Admin");
await M.openAdmin(op);
await tick(2);
check("the admin panel takes a fruit", F.fruitOf(other) === "");
check("and can drop it at their feet", H.entities.some((e) => e._valid && e.typeId === "truepiece:drop"));

answer({ selection: 4 }, "Admin");
answer(
  (form) => ({
    formValues: form.fields.filter((f) => f.type === "slider" || f.type === "toggle").map((f) => (f.label.startsWith("Mastery XP") ? 2.5 : f.label.startsWith("Lose your fruit") ? true : f.value)),
  }),
  "Admin",
);
await M.openAdmin(op);
await tick(2);
const settingsForm = shown[shown.length - 1].form;
check("settings show every option", settingsForm.fields.length === Object.keys(C.SETTINGS).length);
check("settings are saved", C.setting("xp_mult") === 2.5 && C.setting("lose_on_death") === true && C.setting("pvp_mult") === 0.6);
C.setSetting("lose_on_death", false);
C.setSetting("xp_mult", 1);
world.setDynamicProperty("tp:set_xp_mult", 99);
check("settings are clamped", C.setting("xp_mult") === 5);
world.setDynamicProperty("tp:set_xp_mult", undefined);

answer({ selection: 5 }, "Admin");
const n1 = shown.length;
await M.openAdmin(op);
await tick(2);
check("Back returns to the fruit menu", shown.length === n1 + 2 && shown[n1 + 1].form._title === "TruePiece");

answer({ cancelationReason: FormCancelationReason.UserBusy, canceled: true }, "Usopp");
answer({ selection: 0 }, "Usopp");
F.grantFruit(user, "seiryu");
const n2 = shown.length;
const opened = M.openFruitMenu(user);
await tick(8);
await opened;
check("a busy player gets the menu again a moment later", shown.length === n2 + 2);
check("the menu's first button puts skills on the hotbar", /Your skills are on your hotbar/.test(msgs(user)));

const own = Object.values(F.MOVES).filter((m) => m.fruit === F.fruitOf(user));
check("fruit menu body lists every skill of your fruit", own.length >= 8 && own.every((m) => M.fruitBody(user).includes(m.name)));
check("and no other fruit's skills", Object.values(F.MOVES).filter((m) => m.fruit !== F.fruitOf(user)).every((m) => !M.fruitBody(user).includes(m.name)));
check("no broken text in menus", shown.every((s) => !/undefined|NaN|\[object/.test(s.form._body + s.form.buttons.map((b) => b.text).join("|"))));

done();
