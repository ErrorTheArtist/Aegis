import { world } from "@minecraft/server";

export const RULES = {
  damage: { title: "Skill damage", steps: [[0.5, "Half"], [1, "Normal"], [1.5, "Heavy"], [2, "Double"]], first: 1 },
  pace: { title: "Skill pace", steps: [[1.6, "Slow"], [1, "Normal"], [0.6, "Fast"]], first: 1 },
  adapt: { title: "Adaptation", steps: [[1, "On"], [0, "Off"]], first: 0 },
  path: { title: "Sorcerers and curses", steps: [[1, "On"], [0, "Off"]], first: 0 },
  energy: { title: "Gifts and skills use energy", steps: [[1, "On"], [0, "Off"]], first: 0 },
  film: { title: "The Unlimited Void film", steps: [[1, "On"], [0, "Off"]], first: 0 },
  book: { title: "Everyone has the Record", steps: [[1, "On"], [0, "Off"]], first: 0 },
};
export const PREFS = {
  book: { title: "Carry the Record", on: "It stays in your inventory", off: "Open it with /jujutsu:record" },
  names: { title: "Skill names", on: "Shown above the hotbar", off: "Hidden" },
  film: { title: "Cutscenes", on: "Unlimited Void plays as a film", off: "Your domain opens at once" },
  news: { title: "Seal announcements", on: "A message for each new seal", off: "Earned in silence" },
};

const now = new Map();

export function step(key) {
  if (!now.has(key)) {
    let i;
    try {
      i = world.getDynamicProperty(`rule_${key}`);
    } catch {
      return RULES[key].first;
    }
    now.set(key, Number.isInteger(i) && RULES[key].steps[i] ? i : RULES[key].first);
  }
  return now.get(key);
}

export const rule = (key) => RULES[key].steps[step(key)][0];
export const ruleName = (key) => RULES[key].steps[step(key)][1];

export function turnRule(key) {
  const i = (step(key) + 1) % RULES[key].steps.length;
  now.set(key, i);
  world.setDynamicProperty(`rule_${key}`, i);
}

export function pref(p, key) {
  try {
    return p.getDynamicProperty(`pref_${key}`) !== false;
  } catch {
    return true;
  }
}

export function turnPref(p, key) {
  p.setDynamicProperty(`pref_${key}`, !pref(p, key));
}

export function operator(p) {
  try {
    return p.playerPermissionLevel === 2 || p.commandPermissionLevel >= 1;
  } catch {
    return false;
  }
}
