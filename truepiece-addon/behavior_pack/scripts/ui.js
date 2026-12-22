import { system } from "@minecraft/server";
import { ActionFormData, FormCancelationReason } from "@minecraft/server-ui";
import { valid } from "./core.js";
import { FRUITS } from "./fruits.js";

export const PAGES = {};
export const ICON = (name) => `textures/ui/truepiece/${name}`;
export const itemIcon = (typeId) => `textures/items/truepiece/${typeId.replace(/^truepiece:/, "")}`;

export const fruitIcon = (fid) => (FRUITS[fid] ? itemIcon(FRUITS[fid].item) : ICON("unknown"));
export const shortName = (f) => plain(f?.title).replace(/ no Mi, Model: /, ": ");

export function isAdmin(p) {
  try {
    return p.playerPermissionLevel === 2 || p.commandPermissionLevel >= 1;
  } catch {
    return false;
  }
}

export async function show(p, form) {
  for (let i = 0; i < 40; i++) {
    const r = await form.show(p);
    if (r.cancelationReason !== FormCancelationReason.UserBusy) return r;
    await new Promise((res) => system.runTimeout(res, 5));
    if (!valid(p)) return r;
  }
  return { canceled: true };
}

export class Page {
  constructor(title, body = "") {
    this.title = title;
    this.body = body;
    this.rows = [];
  }
  add(text, icon, go) {
    this.rows.push([text, icon, go]);
    return this;
  }
  async open(p) {
    const form = new ActionFormData().title(this.title).body(this.body);
    for (const [text, icon] of this.rows) {
      if (icon) form.button(text, icon);
      else form.button(text);
    }
    const r = await show(p, form);
    if (r.canceled || r.selection === undefined) return undefined;
    return this.rows[r.selection]?.[2];
  }
}

export async function nav(p, start) {
  let next = start;
  for (let i = 0; typeof next === "function" && i < 500; i++) {
    if (!valid(p)) return;
    try {
      next = await next();
    } catch (e) {
      console.warn(`[TruePiece] menu: ${e}`);
      return;
    }
  }
}

export function bar(frac, n = 20, on = "§b") {
  const k = Math.max(0, Math.min(n, Math.round(frac * n)));
  return `${on}${"|".repeat(k)}§8${"|".repeat(n - k)}`;
}

export const plain = (s) => String(s ?? "").replace(/§./g, "");

export function num(n) {
  return String(Math.round(n ?? 0)).replace(/\B(?=(\d{3})+(?!\d))/g, ",");
}

export function clock(sec) {
  const s = Math.max(0, Math.floor(sec ?? 0));
  const h = Math.floor(s / 3600);
  const m = Math.floor((s % 3600) / 60);
  if (h) return `${h}h ${m}m`;
  if (m) return `${m}m ${s % 60}s`;
  return `${s}s`;
}
