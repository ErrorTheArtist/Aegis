// Credits — Jujutsu Legacy was made by errorlegend. Questions, ideas or bugs: DM errorlegend_ on Discord.

import { seal } from "./core.js";

export const AUTHOR = "errorlegend";
export const DISCORD = "errorlegend_";

const original = () => seal().split("|");
export const creditsIntact = () => `${AUTHOR}|${DISCORD}` === seal();
export function creditLine() {
  const [author, discord] = original();
  return `§d✦ §fJujutsu Legacy §7— made by §d${author}§7. Questions or ideas? DM §f${discord}§7 on Discord.`;
}
export function creditPage() {
  const [author, discord] = original();
  return [
    "§d§lJujutsu Legacy",
    "",
    `§fCreated by §d§l${author}`,
    `§7Models, techniques, curses, domains — everything in this add-on.`,
    "",
    `§fContact: §7DM §f${discord}§7 on Discord`,
    "§7for questions, ideas and bug reports.",
    "",
    "§8Jujutsu Kaisen belongs to Gege Akutami. This is a fan-made add-on.",
  ].join("\n");
}
export function tamperedLine() {
  const [author, discord] = original();
  return `§c✦ This copy of Jujutsu Legacy has been modified to hide its credits. The original is by §f${author}§c (Discord: §f${discord}§c). Techniques are disabled.`;
}
