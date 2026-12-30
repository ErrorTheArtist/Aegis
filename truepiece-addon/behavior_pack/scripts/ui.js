import { system } from "@minecraft/server";
import { ActionFormData, FormCancelationReason, ModalFormData } from "@minecraft/server-ui";
import { valid } from "./core.js";
import { FRUITS } from "./fruits.js";
import { BOOK, PLATES, ROWS } from "./book_data.js";

export const PAGES = {};
export const ICON = (name) => `textures/ui/truepiece/${name}`;
export const itemIcon = (typeId) => `textures/items/truepiece/${typeId.replace(/^truepiece:/, "")}`;
export const fruitIcon = (fid) => (FRUITS[fid] ? itemIcon(FRUITS[fid].item) : ICON("unknown"));
export const shortName = (f) => plain(f?.title).replace(/ no Mi, Model: /, ": ");
export const modelName = (f) => plain(f?.title).replace(/^.* no Mi, Model: /, "Model: ");

const art = (name) => BOOK.folder + name;
const BLANK = [" ", art("fix/none")];
const OPEN = ["panel", "card"];
const turns = new Map();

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

const bytesOf = (ch) => {
  const c = ch.codePointAt(0);
  return c < 0x80 ? 1 : c < 0x800 ? 2 : c < 0x10000 ? 3 : 4;
};

export function fit(text, n) {
  let out = "";
  let left = n;
  for (const ch of text) {
    const b = bytesOf(ch);
    if (b > left) break;
    out += ch;
    left -= b;
  }
  return out + "§r".repeat(Math.floor(left / 3)) + " ".repeat(left % 3);
}

const named = (name, note) => `${fit(name, BOOK.name)}\n${note}`;

async function ask(p, title, body, entries) {
  const form = new ActionFormData().title(title).body(body);
  for (const [text, icon] of entries) form.button(text, icon);
  const r = await show(p, form);
  return r.canceled ? undefined : entries[r.selection];
}

function hidden(p, parts) {
  const turn = turns.get(p.id);
  turns.delete(p.id);
  const on = { ...parts, ahead: turn === "ahead", behind: turn === "behind" };
  return Object.keys(on)
    .filter((k) => !on[k])
    .map((k) => BOOK.hide[k])
    .join("");
}

function follow(p, entry) {
  if (!entry) return undefined;
  if (entry[3]) turns.set(p.id, entry[3]);
  return entry[2];
}

export class Page {
  constructor(plate, body, title) {
    this.plate = plate;
    this.body = Array.isArray(body) ? body.join("\n") : (body ?? "");
    this.title = title || PLATES[plate];
    this.facts = [];
    this.rows = [];
  }
  fact(kind, value) {
    this.facts.push([named(BOOK.captions[kind], `§r${value}`), art(`fix/fact_${kind}`)]);
    return this;
  }
  bar(share, text) {
    const n = Math.max(share > 0 ? 1 : 0, Math.min(BOOK.steps, Math.floor(share * BOOK.steps)));
    this.gauge = [text, art(`fix/bar_${n}`)];
    return this;
  }
  act(kind, step, turn) {
    this.deed = [BOOK.acts[kind], art(`fix/act_${kind}`), step, turn];
    return this;
  }
  row(key, note, step) {
    this.rows.push([named(ROWS[key], note), art(`row/${key}`), step, "ahead"]);
    return this;
  }
  add(name, note, icon, step, turn) {
    this.rows.push([`§l${name}§r\n${note}`, icon, step, turn]);
    return this;
  }
  back(step) {
    this.home = step;
    return this;
  }
  async open(p) {
    const stay = () => this.open(p);
    const fixed = [[this.title, art(`fix/plate_${this.plate}`), stay], ["Back", art("fix/back"), this.home, "behind"]];
    for (let i = 0; i < BOOK.facts; i++) fixed.push([...(this.facts[i] ?? BLANK), stay]);
    fixed.push(this.deed ?? [...BLANK, stay], [...(this.gauge ?? BLANK), stay]);
    const entries = [...fixed, ...this.rows];
    while (entries.length < BOOK.tiles.length + 1) entries.push([...BLANK, stay]);
    const hide = hidden(p, { facts: this.facts.length, act: this.deed, bar: this.gauge, name: OPEN.includes(this.plate) });
    return follow(p, await ask(p, `${BOOK.magic}${BOOK.spread}${hide}§r${this.title}`, this.body, entries));
  }
}

export async function openCover(p, name, lines, tiles) {
  const stay = () => openCover(p, name, lines, tiles);
  const entries = BOOK.tiles.map((id) => {
    const t = tiles[id];
    return t ? [named(BOOK.names[id], `§r${t.note}`), art(`fix/tile_${t.art ?? id}`), t.step, "ahead"] : [...BLANK, stay];
  });
  entries.push(["Close", art("fix/none"), undefined]);
  const title = `${BOOK.magic}${BOOK.cover}${hidden(p, { admin: tiles.admin })}§rTruePiece Logbook`;
  return follow(p, await ask(p, title, named(`§r${name}`, lines.join("\n")), entries));
}

export const board = (title) => new ModalFormData().title(`${BOOK.magic}${BOOK.board}§r${title}`);

export async function nav(p, start) {
  const id = p.id;
  turns.delete(id);
  let next = start;
  for (let i = 0; typeof next === "function" && i < 500; i++) {
    if (!valid(p)) break;
    try {
      next = await next();
    } catch (e) {
      console.warn(`[TruePiece] menu: ${e}`);
      break;
    }
  }
  turns.delete(id);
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
