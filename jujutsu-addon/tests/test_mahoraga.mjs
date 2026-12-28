import { H, PARTICLES, T, TYPES, boot, damage, done, errors, fire, ok, player, reset, spawn, step, system } from "./harness.mjs";

await boot();
const { cast, stateOf, RESIST, NEEDED } = await import("./mahoraga.mjs");
const { SKILLS } = await import("./mahoraga_skills.mjs");
const { CASTS, LONG, NOTCHES } = await import("./mahoraga_data.mjs");
const { READS } = await import("./vfx_data.mjs");

const ID = "jujutsu:mahoraga";
const at = (x, z, y = 64) => ({ x, y, z });
const boss = () => spawn(ID, at(0, 0));
const tough = (p) => Object.assign(p, { hp: 1e6, max: 1e6 });
const total = (e) => e.hurtLog.reduce((a, h) => a + h.n, 0);
const fxLeft = () => H.entities.filter((e) => e.isValid && e.typeId !== ID && e.families.includes("jujutsu_fx"));
const quiet = (b) => {
  Object.defineProperty(stateOf(b), "free", { configurable: true, get: () => Infinity, set: () => {} });
  return b;
};

for (const [id, want] of Object.entries(PARTICLES)) ok([...want].every((k) => READS[id.slice(8)]?.includes(k)) && READS[id.slice(8)].length === want.size, `${id}: the script knows what it reads`);
ok(Object.keys(SKILLS).join() === CASTS.join(), "every cast has a script and an animation");

{
  reset();
  const b = boss();
  ok(b.groups.has("jujutsu:free") && !b.groups.has("jujutsu:casting"), "he spawns free to walk and fight");
  ok(stateOf(b), "the script knows him");
  const sum = TYPES[ID].component_groups;
  ok(sum["jujutsu:casting"]["minecraft:movement"].value === 0 && sum["jujutsu:free"]["minecraft:movement"].value > 0, "he stands still while casting");
}

const NEAR = { extermination: [0.5, 9], severance: [1, 14], whirl: [2, 4], descent: [2, 17], uproot: [-3, 21], judgement: [1, 9], adapt: [2, 8] };
const LEAST = { extermination: 26, severance: 22, whirl: 30, descent: 15, uproot: 12, judgement: 4 * 14 + 30, adapt: 0 };
for (const name of CASTS) {
  reset();
  const b = quiet(boss());
  const [x, z] = NEAR[name];
  const p = tough(player(at(x, z)));
  const far = tough(player(at(0, -60)));
  const maker = Object.assign(player(at(x, z)), { mode: "Creative" });
  const cow = tough(spawn("minecraft:cow", at(x, z)));
  const c = cast(b, name, p);
  ok(c && b.props["jujutsu:cast"] === CASTS.indexOf(name) + 1 && b.groups.has("jujutsu:casting") && !b.groups.has("jujutsu:free"), `${name}: he starts casting`);
  ok(!cast(b, "whirl", p), `${name}: one cast at a time`);
  let most = 0;
  let before = 0;
  let fogs = 0;
  step(LONG[name] + 2, () => {
    const n = H.particles.length - before;
    before = H.particles.length;
    most = Math.max(most, n);
    fogs = Math.max(fogs, p.fogs.length);
  });
  ok(H.particles.length > 10, `${name}: it has effects (${H.particles.length})`);
  ok(most <= 64, `${name}: at most 64 emitters a tick (${most})`);
  ok(total(p) >= LEAST[name], `${name}: hits its target for ${total(p)}`);
  ok(total(far) === 0 && total(maker) === 0 && total(cow) === 0, `${name}: spares the far, the creative and the animals`);
  ok(b.props["jujutsu:cast"] === 0 && b.groups.has("jujutsu:free") && !b.groups.has("jujutsu:casting"), `${name}: he goes back to fighting`);
  ok(name === "adapt" || H.bars.some((m) => m.includes(SKILLS[name].title)), `${name}: its name shows`);
  ok(fogs === (name === "severance" || name === "judgement" ? 1 : 0), `${name}: fog ${fogs}`);
  step(120);
  ok(p.fogs.length === 0 && far.fogs.length === 0, `${name}: the fog clears`);
  ok(fxLeft().length === 0, `${name}: no effect is left behind (${fxLeft().map((e) => e.typeId)})`);
  ok(Math.abs(b.location.y - 64) < 0.01, `${name}: he ends on the ground`);
}

{
  reset();
  const b = quiet(boss());
  const p = tough(player(at(0, 9)));
  const z = tough(spawn("minecraft:zombie", at(1, 7)));
  damage(b, 5, "entityAttack", z);
  cast(b, "extermination", p);
  step(LONG.extermination + 2);
  ok(total(z) === 2 * total(p) && total(p) > 0, `the light blade hurts the undead twice as much (${total(z)} and ${total(p)})`);
}

{
  reset();
  const b = quiet(boss());
  const golem = tough(spawn("minecraft:iron_golem", at(2, 4)));
  const dog = Object.assign(tough(spawn("minecraft:wolf", at(-2, 4))), { tamed: true });
  const stray = tough(spawn("minecraft:wolf", at(-3, 4)));
  cast(b, "whirl");
  step(42);
  ok(total(golem) === 0 && total(stray) === 0 && total(dog) > 0, "he fights tamed pets, not bystanders");
  damage(b, 5, "entityAttack", golem);
  cast(b, "whirl");
  step(42);
  ok(total(golem) > 0, "whoever hurts him becomes a target");
}

for (const [mode, k] of [["Peaceful", 0], ["Easy", 0.6], ["Hard", 1.4]]) {
  reset();
  H.difficulty = mode;
  const b = quiet(boss());
  const p = tough(player(at(0, 4)));
  cast(b, "whirl", p);
  step(42);
  ok(Math.abs(total(p) - 30 * k) < 1e-6, `${mode}: ${total(p)} damage`);
}

{
  reset();
  H.solids.push({ a: [-20, 64, 9], b: [20, 90, 11] });
  const b = quiet(boss());
  const p = tough(player(at(0, 20)));
  cast(b, "severance", p);
  step(80);
  ok(total(p) === 0, "a wall stops the flying cut");
  cast(b, "uproot", p);
  step(90);
  ok(total(p) === 0, "a wall stops the boulder");
  ok(!errors.length, "no errors at the wall");
  Object.defineProperty(stateOf(b), "free", { writable: true, value: 0 });
  step(200);
  ok(b.props["jujutsu:cast"] === 0 && total(p) === 0, "he doesn't cast at someone he can't see");
}

{
  reset();
  const b = quiet(boss());
  const p = tough(player(at(0, 14)));
  const q = tough(player(at(0.5, 30)));
  cast(b, "severance", p);
  step(70);
  ok(total(p) === 22 && total(q) === 22, `the cut passes through everyone in line (${total(p)}, ${total(q)})`);
  const r = tough(player(at(12, 14)));
  cast(b, "severance", p);
  step(70);
  ok(total(r) === 0, "stepping aside dodges it");
}

{
  reset();
  const b = quiet(boss());
  const p = tough(player(at(0, 18)));
  cast(b, "descent", p);
  let top = 0;
  step(22, () => (top = Math.max(top, b.location.y)));
  step(1, () => (top = Math.max(top, b.location.y)));
  ok(top > 73 && top < 77, `he leaps high (${(top - 64).toFixed(1)} blocks)`);
  p.location = at(0, 40);
  step(40);
  ok(total(p) === 0, "running out of the ring dodges the fall");
  ok(Math.abs(b.location.z - 18) < 1.5, `he lands where the ring was (${b.location.z.toFixed(1)})`);
}

{
  reset();
  const b = quiet(boss());
  b.hp = 300;
  const p = tough(player(at(0, 9)));
  const wheel0 = b.props["jujutsu:turn"];
  cast(b, "judgement", p);
  step(20);
  const sky = H.entities.find((e) => e.typeId === "jujutsu:wheel");
  ok(sky && sky.location.y > 72, "the great wheel hangs in the sky");
  let turns = 0;
  let last = 0;
  step(90, () => {
    const t = sky.isValid ? sky.props["jujutsu:turn"] : last;
    if (t !== last) turns++;
    last = t;
  });
  ok(turns === NOTCHES.length, `it turns ${turns} notches`);
  ok(b.props["jujutsu:turn"] === (wheel0 + 8) % 8, "his own wheel turned a full circle with it");
  p.hp = 0;
  b.hp = 0;
  p.location = at(0, 20);
  step(1);
  ok(fxLeft().every((e) => e.typeId !== "jujutsu:wheel"), "his death closes the wheel");
  ok(p.fogs.length === 0, "and lifts the fog");
}

{
  reset();
  H.solids.push({ a: [-30, 72, -30], b: [30, 74, 40] });
  const b = boss();
  b.hp = 200;
  const p = tough(player(at(0, 12)));
  const seen = new Set();
  step(2400, () => {
    seen.add(CASTS[b.props["jujutsu:cast"] - 1]);
    p.location = at(0, 12);
  });
  ok(!seen.has("descent") && !seen.has("judgement"), `under a low roof he keeps to ${[...seen].filter(Boolean)}`);
  ok(seen.has("extermination") && seen.has("severance"), "but still uses the rest");
}

{
  reset();
  const b = boss();
  const p = tough(player(at(0, 12)));
  const used = {};
  let last = 0;
  const watch = () => {
    const n = b.props["jujutsu:cast"];
    if (n && n !== last) used[CASTS[n - 1]] = (used[CASTS[n - 1]] ?? 0) + 1;
    last = n;
    p.location = at(Math.sin(system.currentTick / 90) * 3, 12 + Math.cos(system.currentTick / 200) * 10);
    if (!n) b.location = at(0, 0);
  };
  step(3600, watch);
  ok(["extermination", "severance", "whirl", "descent", "uproot"].every((n) => used[n]), `three minutes: ${JSON.stringify(used)}`);
  ok(!used.judgement, "no judgement while he is above half");
  b.hp = 300;
  step(2400, watch);
  ok(used.judgement >= 1, "judgement comes below half");
  p.location = at(0, 300);
  step(200);
  const idle = H.particles.length;
  step(300);
  ok(b.props["jujutsu:cast"] === 0 && H.particles.length === idle, "alone, he rests and draws nothing");
}

{
  reset();
  const b = boss();
  const s = stateOf(b);
  s.cd = Object.fromEntries(CASTS.map((n) => [n, Infinity]));
  const p = tough(player(at(0, 30)));
  const turn = b.props["jujutsu:turn"];
  const hit = (n, cause = "entityAttack") => {
    const hp = b.hp;
    step(11);
    damage(b, n, cause, p);
    return hp - b.hp;
  };
  ok(hit(20) === 20, "the first blows land in full");
  while (s.adapt.blows.sum < NEEDED && !s.wait.length) hit(20);
  b.hp = 500;
  step(16);
  ok(b.props["jujutsu:cast"] === CASTS.indexOf("adapt") + 1, "enough of one kind and he adapts");
  step(LONG.adapt + 4);
  ok(b.hp > 500, "turning the wheel heals him");
  ok(b.props["jujutsu:turn"] === (turn + 1) % 8, "the wheel turned one notch");
  ok(s.adapt.blows.lv === 1 && Math.abs(hit(20) - 20 * (1 - RESIST[1])) < 1e-6, "blows hurt less");
  ok(hit(20, "projectile") === 20, "arrows still land in full");
  ok(H.bars.some((m) => m.includes("adapts to blows")), "everyone nearby is told");
  for (let i = 0; i < 40; i++) hit(20);
  step(60);
  ok(s.adapt.blows.lv === RESIST.length - 1, `he adapts as far as he can (${s.adapt.blows.lv})`);
  b.hp = 700;
  ok(Math.abs(hit(20) - 20 * (1 - RESIST.at(-1))) < 1e-6, `then blows do ${Math.round((1 - RESIST.at(-1)) * 100)}%`);
  for (let i = 0; i < 6; i++) hit(20, "projectile");
  step(60);
  ok(s.adapt.projectiles.lv === 1 && s.adapt.blows.lv === RESIST.length - 2, "changing weapons wears the old adaptation down");
  ok(JSON.parse(b.dyn.adapt).projectiles.lv === 1, "it is saved with him");
  ok(hit(20, "void") === 20 && !s.adapt.undefined, "the world's own harm is not learnt");
  ok(!hit(20, "fall"), "and a fall never hurts him");
}

{
  reset();
  const b = quiet(boss());
  const p = tough(player(at(0, 9)));
  cast(b, "extermination", p);
  step(12);
  fire("a.entityHitEntity", { damagingEntity: b, hitEntity: p });
  const n = H.particles.length;
  b.hp = 0;
  step(2);
  ok(H.particles.length > n + 5 && !stateOf(b), "his fall is seen");
  step(60);
  ok(total(p) === 0, "a dead boss finishes nothing");
}

{
  reset();
  const b = boss();
  const p = tough(player(at(0, 9)));
  cast(b, "judgement", p);
  step(30);
  b.isValid = false;
  step(3);
  ok(p.fogs.length === 0 && fxLeft().every((e) => e.typeId !== "jujutsu:wheel"), "unloading him mid-cast cleans up");
  const c = spawn(ID, at(0, 0), H.dims.overworld, { quiet: true });
  c.props["jujutsu:cast"] = 6;
  c.groups = new Set(["jujutsu:casting"]);
  c.dyn.adapt = '{"fire":{"lv":2,"sum":10}}';
  fire("a.entityLoad", { entity: c });
  ok(c.props["jujutsu:cast"] === 0 && c.groups.has("jujutsu:free") && !c.groups.has("jujutsu:casting"), "one saved mid-cast loads ready to fight");
  ok(stateOf(c).adapt.fire.lv === 2, "and remembers what he adapted to");
}

{
  reset();
  H.block = "minecraft:water";
  const b = quiet(boss());
  const p = tough(player(at(0, 9)));
  const seen = new Set();
  for (const n of ["extermination", "judgement"]) {
    cast(b, n, p);
    step(LONG[n] + 5, () => H.entities.forEach((e) => seen.add(e.typeId)));
  }
  ok(!["jujutsu:crater", "jujutsu:rend", "jujutsu:debris"].some((n) => seen.has(n)), "no craters open on water");
}

{
  reset();
  const p = tough(player(at(0, 9)));
  const say = (message, sourceEntity = p) => fire("s.scriptEventReceive", { id: "jujutsu:skill", message, sourceEntity });
  say("judgement");
  ok(p.told.at(-1).includes("isn't near"), "the skill command needs him nearby");
  const b = quiet(boss());
  say("Judgement ");
  ok(b.props["jujutsu:cast"] === CASTS.indexOf("judgement") + 1, "the skill command makes him cast");
  say("whirl");
  ok(p.told.at(-1).includes("already"), "one at a time by command too");
  say("dance");
  ok(CASTS.every((n) => p.told.at(-1).includes(n)), "an unknown name lists the skills");
}

T.length = 0;
done();
