import { existsSync, readFileSync } from "node:fs";
import { join as path } from "node:path";
import { bare, bindings, bookFile, buttonsOf, check, done, factsOf, H, leaf, RP, shown, textWidth } from "./harness.mjs";
import { shelf } from "./shelf.mjs";

const pages = await shelf();
const { BOOK, PLATES, ROWS } = await import("./book_data.mjs");
const forms = shown.map((s) => ({ ...s.form, who: s.player }));
const books = forms.filter((f) => f.kind === "action");
const covers = books.filter((f) => f._title.startsWith(BOOK.magic + BOOK.cover));
const spreads = books.filter((f) => f._title.startsWith(BOOK.magic + BOOK.spread));
const boards = forms.filter((f) => f.kind === "modal");
const bad = (list, test, show) => list.filter((x) => !test(x)).map(show ?? ((f) => bare(f._title))).slice(0, 6);
const none = `${BOOK.folder}fix/none`;

check("every page of the Logbook opens", Object.keys(pages).length >= 74 && covers.length + spreads.length === books.length && books.length > 150, [Object.keys(pages).length, books.length]);
check("option boards wear the same look", boards.length >= 2 && boards.every((f) => f._title.startsWith(BOOK.magic + BOOK.board)));

const flags = Object.values(BOOK.hide).join("|");
const heads = bad(forms, (f) => new RegExp(`^${BOOK.magic}(${BOOK.cover}|${BOOK.spread}|${BOOK.board})(${flags})*§r.+$`, "s").test(f._title), (f) => f._title);
check("every title starts with its codes", !heads.length, heads);

const slots = bad(spreads, (f) => {
  const icon = (i) => f.buttons[i]?.icon?.replace(BOOK.folder, "") ?? "";
  return f.buttons.length >= 12 && /^fix\/plate_/.test(icon(0)) && icon(1) === "fix/back" && [2, 3, 4, 5].every((i) => /^fix\/(fact_|none)/.test(icon(i))) && /^fix\/(act_|none)/.test(icon(6)) && /^fix\/(bar_|none)/.test(icon(7))
    && f.buttons.slice(8).every((b) => !b.icon.includes("/book/fix/") || b.icon === none);
});
check("the left page's parts sit in their slots", !slots.length, slots);
const tiles = bad(covers, (f) => f.buttons.length === BOOK.tiles.length + 1 && BOOK.tiles.every((id, i) => bare(f.buttons[i].text).startsWith(BOOK.names[id]) || id === "admin"));
check("so do the cover's tiles", !tiles.length, tiles);
const lost = [...new Set(books.flatMap((f) => f.buttons.map((b) => b.icon)))].filter((t) => !t || !existsSync(path(RP, `${t}.png`)));
check("every picture exists", !lost.length, lost);

const seen = new Map(forms.map((f) => [f, leaf(f)]));
const twice = [];
const mute = [];
for (const f of books) {
  const view = seen.get(f);
  f.buttons.forEach((b, i) => {
    if (b.icon === none) return;
    const shots = view.filter((x) => x.index === i && x.texture === b.icon).length;
    if (shots !== 1) twice.push([bare(f._title), bare(b.text), shots]);
    const [name, note] = b.text.split("\n");
    if (note === undefined || /tile_admin/.test(b.icon)) return;
    const words = view.filter((x) => x.index === i && x.text).map((x) => x.text);
    if (words.length !== 1 || words[0] !== (Buffer.byteLength(name) === BOOK.name ? note : b.text)) mute.push([bare(f._title), bare(b.text), words]);
  });
}
check("the screen draws every tile, slip, button and row exactly once", !twice.length, twice.slice(0, 5));
check("with its own words", !mute.length, mute.slice(0, 5));

const wide = [];
for (const [f, view] of seen) {
  for (const t of view.filter((x) => x.text !== undefined && Array.isArray(x.size))) {
    if (t.size[1] === "default") {
      for (const w of t.text.split(/\s/)) if (textWidth(w, t.scale) > t.size[0]) wide.push([bare(f._title), w]);
      continue;
    }
    const shown = t.name === "name" ? [bare(t.text)] : t.text.split("\n");
    if (shown.length > t.lines || shown.some((line) => textWidth(line, t.scale) > t.size[0])) wide.push([bare(f._title), t.name, bare(t.text), shown.map((line) => Math.round(textWidth(line, t.scale))), t.size]);
  }
}
check("no line is too long for its place", !wide.length, wide.slice(0, 6));

const painted = books.flatMap((f) => f.buttons).filter((b) => b.icon?.includes("/book/row/"));
const misnamed = painted.filter((b) => bare(b.text.split("\n")[0]) !== ROWS[b.icon.split("/book/row/")[1]]).map((b) => bare(b.text));
check("a painted row's hidden name is the painted one", painted.length > 300 && !misnamed.length, misnamed.slice(0, 5));
const untitled = bad(spreads, (f) => {
  const key = f.buttons[0].icon.split("plate_")[1];
  const own = PLATES[key] === "";
  return own === !f._title.includes(BOOK.hide.name) && seen.get(f).some((x) => x.name === "name") === own;
});
check("only a plate without painted letters shows its title", !untitled.length, untitled);

const faint = bad(books, (f) => !/§[^lr2348t]/.test(f._body), (f) => [bare(f._title), f._body.match(/§[^lr2348t]/)?.[0]]);
check("words on parchment use dark ink", !faint.length, faint);
const dim = books.flatMap((f) => f.buttons.slice(f._title.includes(BOOK.magic + BOOK.spread) ? 8 : 0)).filter((b) => /§[0-58t]/.test(b.text)).map((b) => b.text);
check("words on dark wood use light ink", !dim.length, dim.slice(0, 5));
const broken = forms.filter((f) => /undefined|NaN|\[object/.test(f._title + f._body + f.buttons.map((b) => b.text).join("|") + f.fields.map((x) => x.label).join("|"))).map((f) => bare(f._title));
check("no page has broken text", !broken.length, broken);

const overs = { "over_locked": "Unlocks", "over_wait": "Recharging", "over_active": "Active" };
const signs = [];
for (const f of spreads) {
  for (const b of buttonsOf(f)) {
    const row = b.icon.includes("/book/row/");
    for (const [t, word] of Object.entries(overs)) if (seen.get(f).some((x) => x.index === b.i && x.texture === BOOK.folder + t) !== (row && b.raw.includes(word))) signs.push([bare(f._title), b.text, t]);
  }
}
check("locked, recharging and active skills wear their sign", !signs.length && ["Unlocks", "Recharging"].every((w) => painted.some((b) => b.text.includes(w))), signs.slice(0, 5));

const turn = (f, way) => !f._title.includes(BOOK.hide[way]);
const op = forms.filter((f) => f.who === "Captain");
const first = op.findIndex((f) => /^Skill Book$/.test(bare(f._title)));
check("the page turns ahead when you go on and behind when you go back", !turn(op[0], "ahead") && !turn(op[0], "behind") && turn(op[first], "ahead") && !turn(op[first], "behind")
  && op.some((f, i) => i && /TruePiece Logbook/.test(f._title) && turn(f, "behind") && bare(op[i - 1]._title) === "Skill Book"));
check("a cover shows the player", covers.every((f) => seen.get(f).some((x) => x.name === "model") && seen.get(f).some((x) => x.name === "who" && bare(x.text) === f.who)));
check("only admins see the crown", covers.every((f) => seen.get(f).some((x) => /tile_admin$/.test(x.texture ?? "")) === (f.who === "Captain")));

const ui = bookFile();
const other = { kind: "action", _title: "Another add-on's menu", _body: "Hello", buttons: [{ text: "Yes" }] };
check("another add-on's menu isn't drawn as the book", !leaf(other).length && !leaf({ ...other, kind: "modal" }).length);
const server = JSON.parse(readFileSync(path(RP, "ui", "server_form.json"), "utf8"));
const kinds = ["long_form", "custom_form"];
check("the game's own forms stay for everyone else", kinds.every((k) => {
  const [, plain] = Object.entries(server).find(([key]) => key.startsWith(`truepiece_plain_${k}@`)) ?? [];
  const used = JSON.stringify(server[k].controls);
  return plain?.$child_control === `server_form.${k}_panel` && bindings(plain, other)["#visible"] === true && [covers[0], spreads[0], boards[0]].every((f) => bindings(plain, f)["#visible"] === false) && used.includes(`server_form.truepiece_plain_${k}`) && used.includes("truepiece_book.");
}) && Object.keys(server).every((k) => k === "namespace" || kinds.some((x) => k.split("@")[0].endsWith(x))));
const textures = [...new Set(JSON.stringify(ui).match(/textures\/ui\/truepiece\/[a-z0-9_/]+/g))];
check("every texture the screen names exists", textures.length > 15 && textures.every((t) => existsSync(path(RP, `${t}.png`))), textures.filter((t) => !existsSync(path(RP, `${t}.png`))));
const calls = [...new Set(JSON.stringify(ui).match(/@truepiece_book\.[a-z_]+/g))].map((t) => t.slice(16));
const names = Object.keys(ui).map((k) => k.split("@")[0]);
check("and every part it calls", calls.every((c) => names.includes(c)), calls.filter((c) => !names.includes(c)));
const defs = JSON.parse(readFileSync(path(RP, "ui", "_ui_defs.json"), "utf8")).ui_defs;
check("both of the pack's screens are registered", ["ui/truepiece_hud.json", "ui/truepiece_book.json"].every((f) => defs.includes(f) && existsSync(path(RP, f))), defs);
check("the cards tell the truth", factsOf({ buttons: pages.card.items.map((x) => ({ text: x.text, icon: x.icon })) }).Level === "100 of 100");
check("no script errors", !H.errors.length, H.errors.slice(0, 5));
done();
