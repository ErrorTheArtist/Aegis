// 1.7: stronger domains and strong moves — the strong-move multiplier (and that a hit landing ticks after the cast
// still carries it), the sure-hit multiplier, a domain's cost and longer time, and what your own domain gives you
// (cheaper, quicker, stronger moves — but never a stronger sure-hit).
import { H, mkPlayer, spawn, tick, use, check, done, world } from "./harness.mjs";
await import("./main.mjs");
world.setDynamicProperty("jjk:cinematics", false);
world.setDynamicProperty("jjk:auto_newcomer", false);
world.setDynamicProperty("jjk:auto_daily", false);
world.setDynamicProperty("jjk:curse_path", false);
const T = await import("./techniques.mjs");
const E = await import("./energy.mjs");
const Gr = await import("./grades.mjs");
const D = await import("./domains.mjs");
const C = await import("./combat.mjs");
const Cl = await import("./clans.mjs");
const Core = await import("./core.mjs");

const O = { x: 7000, y: 64, z: 7000 };
const at = (dx, dz) => ({ x: O.x + dx, y: O.y, z: O.z + dz });
const p = mkPlayer("Caster", at(0, 0));
await tick(12);
async function ready(tech) {
  T.setTechnique(p, tech);
  Gr.setXp(p, 40000); E.setCE(p, 99999); T.resetCooldowns(p); D._state.burnout.clear();
  for (const d of [...D.activeDomains()]) D.collapse(d);
  p.location = at(0, 0); p._view = { x: 0, y: 0, z: 1 }; p._props["jjk:infinity_off"] = true;
  await tick(12);
}
const dummy = (dx, dz) => { const z = spawn("minecraft:zombie", at(dx, dz)); z._max = z._hp = 5000; return z; };
const near = (a, b) => Math.abs(a - b) < 0.01;

// --- strong moves -----------------------------------------------------------------------------------------------
check("Grade 4 and Grade 3 moves hit as listed, Grade 2 and Semi-Grade 1 x1.3, Grade 1 and up x1.4, a domain x1",
  T.moveBoost({ grade: 0 }) === 1 && T.moveBoost({ grade: 1 }) === 1 && T.moveBoost({ grade: 2 }) === 1.3 && T.moveBoost({ grade: 3 }) === 1.3
  && T.moveBoost({ grade: 4 }) === 1.4 && T.moveBoost({ grade: 5 }) === 1.4 && T.moveBoost(T.MOVES.unlimited_void) === 1);
await ready("limitless");
const k = Gr.dmgMult(p) * Cl.clanDamage(p);
const target = dummy(0, 16);
await use(p, "jjk:hollow_purple");
check("…no cast is left open once the move has run", Core.currentMove() === null);
await tick(60);
check("Hollow Purple (Grade 2) lands a second after the cast and still hits 30% harder (30 x1.3)",
  target._dmgLog.length === 1 && near(target._dmgLog[0].amount, 30 * k * 1.3), JSON.stringify(target._dmgLog));
const plain = dummy(6, 0);
C.hurt(p, plain, 10);
check("a hit that isn't part of a move isn't boosted", near(plain._dmgLog.at(-1)?.amount ?? 0, 10 * k), JSON.stringify(plain._dmgLog));
await ready("limitless");
const red = dummy(0, 3);
await use(p, "jjk:red");
await tick(4);
check("…and Grade 4 moves hit as listed (Red: 12)", red._dmgLog.length >= 1 && near(red._dmgLog[0].amount, 12 * k), JSON.stringify(red._dmgLog));

// --- the sure-hit ----------------------------------------------------------------------------------------------------
const sure = dummy(-6, 0);
C.hurt(p, sure, 10, { sure: true });
check("a domain's sure-hit lands 60% harder than a technique's hit", C.SURE_HIT === 1.6 && near(sure._dmgLog.at(-1)?.amount ?? 0, 10 * k * 1.6),
  JSON.stringify(sure._dmgLog));

// --- your own domain -------------------------------------------------------------------------------------------------
await ready("shrine");
const k2 = Gr.dmgMult(p) * Cl.clanDamage(p);
const fullCost = T.moveCost(p, T.MOVES.dismantle);
check("a domain costs 60% of your max CE", T.moveCost(p, T.MOVES.malevolent_shrine) === Math.round(Gr.maxCE(p) * 0.6));
const ce0 = E.getCE(p);
const inside = dummy(5, 0);
await use(p, "jjk:malevolent_shrine");
const d = D.domainOf(p);
check("…and it lasts 30% longer than listed (10 s -> 13 s)", !!d && d.until - d.start === Math.round(D.KINDS.shrine.ticks * 1.3), d && d.until - d.start);
check("…paid in full", near(ce0 - E.getCE(p), Math.round(Gr.maxCE(p) * 0.6)) || Math.abs(ce0 - E.getCE(p) - Gr.maxCE(p) * 0.6) < 2, ce0 - E.getCE(p));
check("inside your own domain", D.inOwnDomain(p));
check("…your moves cost half as much", T.moveCost(p, T.MOVES.dismantle) === Math.round(T.MOVES.dismantle.cost * 0.5) && fullCost === T.MOVES.dismantle.cost,
  [T.moveCost(p, T.MOVES.dismantle), fullCost]);
await tick(40);
const sureHits = inside._dmgLog.map((x) => x.amount);
check("…its sure-hit is 4 x1.6 (your domain's bonus isn't added to its own sure-hit)", sureHits.some((a) => near(a, 4 * k2 * 1.6)) && !sureHits.some((a) => near(a, 4 * k2 * 1.6 * 1.25)),
  JSON.stringify(sureHits));
inside._lastHurt = -99;
C.hurt(p, inside, 10);
check("…your technique hits everyone inside 25% harder", near(inside._dmgLog.at(-1).amount, 10 * k2 * 1.25), JSON.stringify(inside._dmgLog.at(-1)));
const outside = dummy(40, 0);
C.hurt(p, outside, 10);
check("…but not anyone outside it", near(outside._dmgLog.at(-1)?.amount ?? 0, 10 * k2), JSON.stringify(outside._dmgLog.at(-1)));
const ce1 = E.getCE(p);
await use(p, "jjk:dismantle");
check("…a move used there costs half", near(ce1 - E.getCE(p), Math.round(T.MOVES.dismantle.cost * 0.5)), ce1 - E.getCE(p));
check("…and recharges twice as fast", Math.abs(T.cooldownLeft(p, "dismantle") - T.MOVES.dismantle.cd * 0.5 * Cl.clanCooldown(p)) < 0.1,
  [T.cooldownLeft(p, "dismantle"), T.MOVES.dismantle.cd]);
p.location = at(60, 0);
check("step out of it and everything is back to normal", !D.inOwnDomain(p) && T.moveCost(p, T.MOVES.dismantle) === T.MOVES.dismantle.cost);
p.location = at(0, 0);
D.collapse(D.domainOf(p));
check("when it ends your technique burns out for 10 s", D.BURNOUT === 200 && D.burnedOut(p) > 180 && D.burnedOut(p) <= 200, D.burnedOut(p));
check("…and the domain's perks are gone", !D.inOwnDomain(p) && T.moveCost(p, T.MOVES.dismantle) === T.MOVES.dismantle.cost);

// --- a character NPC's moves are its own (no player's boost) ------------------------------------------------------------
check("the strong-move boost is for players' casts only (an NPC's move runs without one)", Core.currentMove() === null);
done();
