import { world, system, ItemStack } from "@minecraft/server";
import { ActionFormData, FormCancelationReason, ModalFormData } from "@minecraft/server-ui";
import { SETTINGS, setSetting, setting, tell, valid } from "./core.js";
import { spawnDrop } from "./drops.js";
import {
  FRUITS,
  MAX_LEVEL,
  clearFruit,
  cooldownLeft,
  formLabel,
  formOf,
  fruitOf,
  grantFruit,
  levelOf,
  menuHooks,
  setLevel,
  syncSkills,
  xpNeeded,
  xpOf,
} from "./fruits.js";

export function isAdmin(p) {
  try {
    return p.playerPermissionLevel === 2 || p.commandPermissionLevel >= 1;
  } catch {
    return false;
  }
}

async function show(p, form) {
  for (let i = 0; i < 40; i++) {
    const r = await form.show(p);
    if (r.cancelationReason !== FormCancelationReason.UserBusy) return r;
    await new Promise((res) => system.runTimeout(res, 5));
    if (!valid(p)) return r;
  }
  return { canceled: true };
}

function bar(frac, n = 20) {
  const k = Math.max(0, Math.min(n, Math.round(frac * n)));
  return `§b${"|".repeat(k)}§8${"|".repeat(n - k)}`;
}

export function fruitBody(p) {
  const f = FRUITS[fruitOf(p)];
  if (!f) return "§7You haven't eaten a Devil Fruit.\n\n§7A Devil Fruit grants a great power, but whoever eats one can never swim again.";
  const lv = levelOf(p);
  const need = xpNeeded(lv);
  const xp = xpOf(p);
  const lines = [
    f.title,
    `§7${f.kind}`,
    `§7${f.lore}`,
    "",
    `§fMastery §b${lv}§7/${MAX_LEVEL}  ${lv >= MAX_LEVEL ? "§6MAX" : `${bar(xp / need)} §7${Math.floor(xp)}/${need}`}`,
    `§fForm: §3${formLabel(f.id, formOf(p))}`,
    "",
    "§fSkills",
  ];
  for (const [id, m] of Object.entries(f.moves)) {
    const where = m.toggle ? "transformation" : `${formLabel(f.id, m.form ?? "")} form`;
    const left = cooldownLeft(p, id);
    const state = lv < m.lv ? `§8locked · mastery ${m.lv}` : left > 0 ? `§7${Math.ceil(left / 20)}s` : "§aready";
    lines.push(`${m.name}§r §8(${where}) §7· ${state}`, `§7  ${m.info}`);
  }
  return lines.join("\n");
}

export async function openFruitMenu(p) {
  const f = FRUITS[fruitOf(p)];
  const form = new ActionFormData().title("TruePiece").body(fruitBody(p));
  const actions = [];
  if (f) {
    form.button("Put my skills on the hotbar");
    actions.push(() => {
      if (!syncSkills(p, true).length) tell(p, "§bYour skills are on your hotbar.");
    });
  }
  for (const extra of menuHooks.extra) {
    let rows = [];
    try {
      rows = extra(p) ?? [];
    } catch {}
    for (const [label, act] of rows) {
      form.button(label);
      actions.push(act);
    }
  }
  if (isAdmin(p)) {
    form.button("§6Admin panel");
    actions.push(() => openAdmin(p));
  }
  form.button("Close");
  actions.push(() => {});
  const r = await show(p, form);
  if (r.canceled || r.selection === undefined) return;
  actions[r.selection]?.();
}

menuHooks.open = (p) => system.run(() => openFruitMenu(p));

function players() {
  return world.getAllPlayers().sort((a, b) => a.name.localeCompare(b.name));
}

function fruitIds() {
  return Object.keys(FRUITS);
}

export function giveFruitItem(target, fid) {
  const f = FRUITS[fid];
  if (!f) return false;
  const left = target.getComponent("minecraft:inventory")?.container?.addItem(new ItemStack(f.item, 1));
  if (left) spawnDrop(target.dimension, target.location, f.item, 1);
  tell(target, `§bYou received the ${f.title}§b.`);
  return true;
}

async function pickPlayerAndFruit(p, title, extra) {
  const list = players();
  const fruits = fruitIds();
  const form = new ModalFormData()
    .title(title)
    .dropdown("Player", list.map((q) => q.name))
    .dropdown("Devil Fruit", fruits.map((id) => FRUITS[id].title));
  if (extra) form.toggle(extra, { defaultValue: false });
  const r = await show(p, form);
  if (r.canceled || !r.formValues) return undefined;
  return { target: list[r.formValues[0]], fid: fruits[r.formValues[1]], flag: !!r.formValues[2] };
}

async function pickPlayer(p, title, slider, toggle) {
  const list = players();
  const form = new ModalFormData().title(title).dropdown("Player", list.map((q) => `${q.name} §7(${FRUITS[fruitOf(q)]?.title ?? "no fruit"}§7)`));
  if (slider) form.slider(slider.label, slider.min, slider.max, { defaultValue: slider.def, valueStep: 1 });
  if (toggle) form.toggle(toggle, { defaultValue: false });
  const r = await show(p, form);
  if (r.canceled || !r.formValues) return undefined;
  return { target: list[r.formValues[0]], value: r.formValues[1] };
}

export async function openAdmin(p) {
  if (!isAdmin(p)) return;
  const form = new ActionFormData()
    .title("TruePiece · Admin")
    .body("§7Tools for running Devil Fruits on your server.")
    .button("Give a Devil Fruit item")
    .button("Grant a fruit's power")
    .button("Set a player's mastery")
    .button("Take a player's fruit")
    .button("Settings")
    .button("Back");
  const r = await show(p, form);
  if (r.canceled || r.selection === undefined) return;
  if (r.selection === 0) {
    const pick = await pickPlayerAndFruit(p, "Give a Devil Fruit item");
    if (pick?.target && giveFruitItem(pick.target, pick.fid)) tell(p, `§aGave the ${FRUITS[pick.fid].title}§a to ${pick.target.name}.`);
  } else if (r.selection === 1) {
    const pick = await pickPlayerAndFruit(p, "Grant a fruit's power", "Replace the fruit they already have");
    if (!pick?.target) return;
    if (fruitOf(pick.target) && !pick.flag) {
      tell(p, `§c${pick.target.name} already has the ${FRUITS[fruitOf(pick.target)]?.title}§c. Tick "Replace" to swap it.`);
      return;
    }
    if (fruitOf(pick.target)) clearFruit(pick.target);
    grantFruit(pick.target, pick.fid);
    tell(p, `§a${pick.target.name} now has the ${FRUITS[pick.fid].title}§a.`);
  } else if (r.selection === 2) {
    const pick = await pickPlayer(p, "Set a player's mastery", { label: "Mastery", min: 1, max: MAX_LEVEL, def: 1 });
    if (!pick?.target) return;
    if (!fruitOf(pick.target)) {
      tell(p, `§c${pick.target.name} has no Devil Fruit.`);
      return;
    }
    setLevel(pick.target, pick.value);
    tell(p, `§a${pick.target.name}'s mastery is now ${levelOf(pick.target)}.`);
    tell(pick.target, `§bYour mastery is now ${levelOf(pick.target)}.`);
  } else if (r.selection === 3) {
    const pick = await pickPlayer(p, "Take a player's fruit", undefined, "Drop the fruit at their feet");
    if (!pick?.target) return;
    const fid = fruitOf(pick.target);
    if (!fid) {
      tell(p, `§c${pick.target.name} has no Devil Fruit.`);
      return;
    }
    clearFruit(pick.target);
    if (pick.value) spawnDrop(pick.target.dimension, pick.target.location, FRUITS[fid].item, 1);
    tell(p, `§aTook the ${FRUITS[fid].title}§a from ${pick.target.name}.`);
    tell(pick.target, `§cThe power of the ${FRUITS[fid].title}§c left you.`);
  } else if (r.selection === 4) await openSettings(p);
  else await openFruitMenu(p);
}

export async function openSettings(p) {
  const keys = Object.keys(SETTINGS);
  const form = new ModalFormData().title("TruePiece · Settings");
  for (const k of keys) {
    const s = SETTINGS[k];
    if (typeof s.def === "boolean") form.toggle(s.label, { defaultValue: setting(k) });
    else form.slider(s.label, s.min, s.max, { defaultValue: setting(k), valueStep: s.step });
  }
  const r = await show(p, form);
  if (r.canceled || !r.formValues) return;
  keys.forEach((k, i) => {
    const v = r.formValues[i];
    if (typeof SETTINGS[k].def === "boolean") setSetting(k, !!v);
    else if (typeof v === "number") setSetting(k, Math.round(v * 100) / 100);
  });
  tell(p, "§aTruePiece settings saved.");
}
