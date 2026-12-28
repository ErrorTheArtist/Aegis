import { system } from "@minecraft/server";
import { ActionFormData, FormCancelationReason } from "@minecraft/server-ui";
import { FRESH, HEAD, LAYOUT, MAGIC, NAMED, PICTURE, STAY, TEX, VALUE, ZONE } from "./record_data.js";

const END = "\u00a7r";
const EMPTY = "\u00a70\u00a70";
const PAGE_TURN = "item.book.page_turn";

export const pic = (name) => `${TEX}/${name}`;
export const plain = (s) => String(s ?? "").replace(/\u00a7./g, "");

const weight = (ch) => {
  const c = ch.codePointAt(0);
  return c < 0x80 ? 1 : c < 0x800 ? 2 : c < 0x10000 ? 3 : 4;
};

export function bytes(s) {
  let n = 0;
  for (const ch of s) n += weight(ch);
  return n;
}

export function fit(s, most) {
  let n = 0;
  let out = "";
  for (const ch of s) {
    n += weight(ch);
    if (n > most) break;
    out += ch;
  }
  return out;
}

export function pad(s, long) {
  const text = fit(s, long);
  const gap = long - bytes(text);
  return text + " ".repeat(gap % 3) + END.repeat(Math.floor(gap / 3));
}

export async function show(p, form) {
  for (let i = 0; i < 40; i++) {
    const r = await form.show(p);
    if (r.cancelationReason !== FormCancelationReason.UserBusy) return r;
    await new Promise((go) => system.runTimeout(go, 5));
    if (!p.isValid) return r;
  }
  return { canceled: true };
}

export class Leaf {
  constructor(head, title, picture = undefined, body = "") {
    this.head = head;
    this.title = title;
    this.picture = picture;
    this.body = body;
    this.buttons = [];
    this.labels = [];
  }
  get layout() {
    return this.picture ? this.picture.split(".")[0] : "cover";
  }
  put(zone, text, icon, go) {
    this.buttons.push({ zone, text: ZONE[zone] + text, icon, go });
    return this;
  }
  fact(name, value) {
    this.labels.push(`${ZONE.fact}${pad(`${name} `, VALUE)}${value}`);
    return this;
  }
  row(name, value) {
    this.labels.push(`${ZONE.row}${pad(`${name} `, VALUE)}${value}`);
    return this;
  }
  card(name, note, icon, go) {
    return this.put("card", `${pad(plain(name), NAMED)}\n${note}`, icon, go);
  }
  act(text, go) {
    return this.put("act", text, undefined, go);
  }
  back(go) {
    return this.put("back", "Back", undefined, go);
  }
  heading(fresh, still) {
    const left = this.layout === "portrait" ? EMPTY : (PICTURE[this.picture] ?? EMPTY);
    return `${MAGIC}${LAYOUT[this.layout]}${HEAD[this.head]}${left}${fresh ? FRESH : ""}${still ? STAY : ""}${END}${this.title}`;
  }
  async open(p, { fresh = false, quiet = false, still = false } = {}) {
    const form = new ActionFormData().title(this.heading(fresh, still)).body(this.body);
    for (const b of this.buttons) {
      if (b.icon) form.button(b.text, b.icon);
      else form.button(b.text);
    }
    for (const l of this.labels) form.label(l);
    if (!quiet) {
      try {
        p.playSound(PAGE_TURN, { volume: 0.7, pitch: fresh ? 0.8 : 1 });
      } catch {}
    }
    const r = await show(p, form);
    if (r.canceled || r.selection === undefined) return undefined;
    return this.buttons[r.selection]?.go;
  }
}

export async function follow(p, first) {
  let next = first;
  for (let i = 0; typeof next === "function" && i < 500; i++) {
    if (!p.isValid) return;
    try {
      next = await next();
    } catch (e) {
      console.warn(`jujutsu: record ${e}\n${e?.stack ?? ""}`);
      return;
    }
  }
}
