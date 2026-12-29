import { HUD } from "./hud_layout.js";

export { HUD };

const STEPS = new Set(HUD.steps);
const TEXTS = new Set(HUD.texts);

export function step(n) {
  const k = Math.max(0, Math.min(99, Math.round(Number(n) || 0)));
  return String.fromCharCode(97 + Math.floor(k / 10), 97 + (k % 10));
}

export function encode(v) {
  let s = HUD.tag;
  for (const [k, w] of HUD.fields) {
    const x = STEPS.has(k) && v[k] !== HUD.none ? step(v[k]) : (TEXTS.has(k) ? HUD.pad : "") + String(v[k] ?? "");
    s += x.padEnd(w, HUD.pad).slice(0, w);
  }
  return s;
}

export function decode(s) {
  if (typeof s !== "string" || !s.startsWith(HUD.tag)) return undefined;
  const out = {};
  let at = HUD.tag.length;
  for (const [k, w] of HUD.fields) {
    const x = s.slice(at, at + w);
    out[k] = STEPS.has(k) && x !== HUD.none ? (x.charCodeAt(0) - 97) * 10 + (x.charCodeAt(1) - 97) : x.split(HUD.pad).join("");
    at += w;
  }
  return out;
}

export const longest = (kind) => HUD.bars[kind].span + (HUD.bars[kind].cap ? 1 : 0);

export function steps(kind, share) {
  const top = longest(kind);
  if (!(share > 0)) return 0;
  if (share >= 1) return top;
  return Math.max(1, Math.min(top - 1, Math.round(share * top)));
}

export function pixels(kind, n, letter) {
  const b = HUD.bars[kind];
  const top = longest(kind);
  const body = Math.max(0, n - (b.cap ? 1 : 0));
  const tip = body > 0 && n < top;
  const on = b.cap ? [n > 0] : [];
  let left = body - (tip ? 1 : 0);
  for (const w of b.bits) {
    const lit = left >= w;
    if (lit) left -= w;
    on.push(lit);
  }
  on.push(tip);
  if (b.end) on.push(n === top);
  return on.map((x) => (x ? letter : HUD.off)).join("");
}

export const bar = (kind, share, letter) => pixels(kind, steps(kind, share), letter);

export function read(kind, s) {
  const b = HUD.bars[kind];
  const lit = [...s].map((c) => c !== HUD.off);
  let at = b.cap ? 1 : 0;
  let n = b.cap && lit[0] ? 1 : 0;
  for (const w of b.bits) if (lit[at++]) n += w;
  if (lit[at]) n += 1;
  return { n, share: n / longest(kind), tint: [...s].find((c) => c !== HUD.off) ?? "" };
}
