# Way of The Shinobi — notes for Claude Code

A Naruto add-on for Minecraft Bedrock, in `shinobi-addon/`. This file explains **how the 3D models are made and wired
into the game**: Tailed Beasts and other big bosses, humanoid NPCs and legends, swords (held items), armour, summons
and effect models. Read it before adding or changing any model.

## No comments in the add-ons

The user's rule, for every add-on here (Naruto, Jujutsu Legacy and the One Piece packs): **no comments and no
docstrings** in scripts, tools, tests or build scripts, and generators must not write comment headers into the files
they produce. Explanations belong in this file or the README, never in the code. The only comments allowed are the
credit/licence notices (the Jujutsu Legacy authorship line in `credits.js`, the One Piece packs' original-author and
no-redistribution notices).

## The one rule: models are generated, never hand-edited

Every model, texture, attachable, client entity and most entity/item JSON is **written by a Python generator in
`shinobi-addon/tools/`**. To change a model, change the generator and re-run it. Edits made directly to the generated
`.geo.json` / `.png` / entity files are lost the next time the generator runs.

- Run generators from `shinobi-addon/`: `python3 tools/gen_swords.py` (they use paths relative to the repo).
- Generators are deterministic (seeded randomness), so a re-run should only change what you touched. Check with
  `git status` / `git diff --stat` and investigate any unexpected changes.
- **`gen_npcs.py` and `gen_bijuu.py` rewrite `resource_pack/texts/en_US.lang` and can reorder it.** Back the file
  up first, then compare sorted lines afterwards. If only the order changed, restore the backup.
- Python needs only Pillow (and numpy for `gen_jinchuriki.py`).

| Generator | Makes |
|---|---|
| `gen_bijuu.py` | The nine Tailed Beasts and the Ten-Tails: geometry, textures, idle and roar animations, BP and RP entities, loot |
| `gen_npc_gear.py` + `gen_npc_models.py` | Humanoid NPC skins and their 3D **gear** layer (Akatsuki, legends, village NPCs, Kages…) |
| `gen_npcs.py` | NPC entities (BP and client), the skin list, render controllers, summon animals (toad, slug, snake, hound, hawk) |
| `gen_swords.py` | Swords and other held weapons: held model (attachable), icon, item JSON, the back-sling and carry animations |
| `gen_armor.py` | Wearable armour and clothing: attachable, model, palette texture, icon, item JSON |
| `gen_jinchuriki.py` | Tailed Beast cloaks (worn chest pieces with tails, glow layer, form animation) and the jutsu orb's Bijuudama stages |
| `gen_titles.py` | Title-of-legend scrolls, tools and some hand-drawn icons |
| `gen_fun.py` | Mystery Scroll, Contest Ramen, A Thousand Years of Death scroll and the Treasure Toad (reuses the toad model) |
| `gen_player_anims.py` | Player animations (jutsu poses, emotes, the M1 combo, wall run, flips) |
| `gen_icons.py` | 2D item icons (scrolls, eyes, headbands…); its helpers are imported by other generators |

## Units and orientation (all models)

- **16 pixels = 1 block.** Cube `origin` and `size` are in pixels; `pivot` too.
- **The model's front is −Z.** A face that should look forward goes on the `north` face.
- For humanoids, the character's **right side is −X** (the right arm spans x −8…−4) and their left is +X.
- Rotations are degrees `[x, y, z]` about the bone's pivot. When a rotated part's direction matters (a slanted
  headband, a cape), check it in a preview. A stepped stack of unrotated cubes avoids any doubt about direction.
- Humanoid bones (vanilla `geometry.humanoid` names): `root`, `waist`, `body`, `head`, `rightArm`, `leftArm`,
  `rightLeg`, `leftLeg`, with pivots `head`/`body` (0, 24, 0), `rightArm` (−5, 22, 0), `leftArm` (5, 22, 0),
  `rightLeg` (−1.9, 12, 0), `leftLeg` (1.9, 12, 0). Gear and armour reuse these names so the body's animations move them.
- `visible_bounds_*` must cover the whole model, or it vanishes when its origin leaves the screen. Big models need big
  bounds. For example, the beasts use 14×10, and giant summons get 16×14.

## Tailed Beasts and big creature bosses — `tools/gen_bijuu.py`

Each beast is built from a small **creature kit** (`class Kit`) in code:

- **Texture:** one 256×256 atlas made of 64×64 painted **swatches** (`TILES`: main, under, accent, dark, belly,
  pattern, ivory, mouth, glow…). Every cube face samples a random window of its swatch, so large surfaces get texture
  instead of flat colour. `LOOKS` picks each swatch's style (fur, skin, stripes, plates, flames, suckers) and the eyes.
- **Parts:**
  - `K.box(origin, size, sw, under, top, front)` is a cube whose underside automatically uses the shaded swatch.
  - `K.leg(parent, x, z, hip_y, upper, lower, paw, claws)` makes a jointed leg: bone `leg<i>`, knee bone `leg<i>_l`.
  - `K.tail(parent, base, segs, w0, w1, seg_len, lift, yaw, curl)` makes a chain of tapering segments, bones
    `tail<i>_<k>`.
  - Also `jaw()`, `upper_teeth()` and `K.eye()` for painted eyes.
- **One builder per beast:** `m_shukaku`, `m_kurama`, `m_juubi`… registered in `MODELS`. Sizes and colours live in
  `BEASTS` (W/H/L body size, legH, head, snout, ears, tail, colours, spawn egg).
- **Animation:** `build_animation()` writes `animation.aegis.<id>.idle` from Molang. The legs walk from
  `q.modified_distance_moved`, a wave travels down each tail, the jaw opens on attack, and wings flap. It animates only
  the bones the beast actually has. The roar is `animation.aegis.bijuu_roar`.
- **Entity:** health, attack, collision box (derived from the model's size), boss bar (`minecraft:boss`), targeting
  (skips players tagged `aegis_grace`) and loot are all written here. Balance numbers live here too (v1.61: health ×4,
  attack ×1.5).
- **Behaviour (attacks, Bijuudama, specials)** is script, not JSON: `behavior_pack/scripts/bijuu.js` and `juubi.js`.
  `dmgutil.js` caps any single hit at 4% of a beast's health.

To add a creature boss, add an entry to `BEASTS`, write an `m_<id>(K, b)` builder, register it in `MODELS` (and
`LOOKS` if it needs special swatches), re-run, and add its behaviour in a script.

## Humanoid NPCs, legends and Akatsuki — skin + 3D gear

Humanoids are **two layers**:

1. **The skin:** a normal 64×64 player-style skin, both layers, painted in code (`Skin` class in `gen_npc_gear.py`;
   hand-made skins can sit in `tools/skins/`). It's drawn on `geometry.humanoid.custom`.
2. **The gear:** a second geometry `geometry.aegis.gear_<name>` (64×64 texture `gear_<name>.png`) for everything that
   sticks out in 3D: hats, hair, capes, collars, weapons on the back, pouches. It's built with the `Gear` class in
   `gen_npc_gear.py`:
   - `g.bone(name, parent, pivot)` and `g.cube(bone, origin, size, uv(...), inflate, rotation, pivot)`.
   - `uv(north=(x, y, w, h), …, rest="none")` sets each face's texture rectangle. `"none"` points at a transparent
     corner. `ring(region)` makes a band.
   - The gear's bones are named like the body's, so the walk, look and attack animations move it. Extra swaying bones
     (`g_ties`, `g_scarf_*`, `g_tail`, ponytails, lanterns) are animated by `animation.aegis.npc_gear.flutter`. Each
     model's swaying bones are added to the `FLUTTER` dict.
- **Register a model** in `gen_npc_models.py`: `MODELS[name] = (skin_fn, gear_fn)`. Then add the name to `SKINS` in
  `gen_npcs.py`. Its position in that list is the **skin index**.
- **How the right gear is drawn:** the NPC client entities (`client_humanoid()` in `gen_npcs.py`) list every gear
  geometry and texture, with a render controller per gear (`controller.render.aegis.npc_gear_<name>`) that is
  active only when `q.property('aegis:skin') == <index>`. The script sets that property:
  - `setupNpc()` in `npcs.js`, using `NPC_TYPES[...].skin`
  - `LEGENDS[id].skin` in `legends.js`
  - `AKATSUKI` in `npcs.js`
- **Order:** run `gen_npc_gear.py` (skins and gear) **then** `gen_npcs.py` (client entities, which only include gear
  files that exist).
- **Legends** share one entity, `aegis:legend`. Each has a component group `aegis:legend_<id>` and a health value in
  `LEGEND_HP`. What a legend holds in hand is set with `LEGEND_EQUIP` (an item id, for example
  `aegis:kusanagi_drawn`). Fight moves, phases and Susanoo are in `legends.js`. A legend waits in a calm state until
  challenged: script tags whose names start with `aegis_q_` make it spawn already fighting.
- **Preview:** `python3 tools/gen_npc_gear.py --preview out.png --only <name>` renders the NPC front and back with
  its gear.

## Swords and held weapons — `tools/gen_swords.py`

- **Design space:** each weapon is a list of `box(offset, size, swatch)` cubes **relative to the grip** (`G`), with the
  **blade pointing −Z** and width along +Y.
- **Texture:** a 64×64 palette of 8×8 swatches (`SW`: steel, edge, dark, wrap, accent, accent2, light, red, sheath)
  filled from the weapon's `colors`.
- **Defining a weapon:** `SWORDS[id] = dict(name, damage, durability, owner, colors, slash, recipe=None, cubes)`.
  - `slash` is the colour of the weapon's slash particles; it's written to `tools/sword_colors.json`.
  - An optional `sheath` list gives a scabbard bone, which the drawn form can hide.
- **Held model:** `held_cube()` converts design space into the vanilla **trident's** pole space (blade along +Y,
  gripped at y 13.5), so the hand lands on the handle. The attachable binds the model to the hand with the
  `HOLD_ROT` / `HOLD_POS` pose.
  - Standing still swings the blade onto the shoulder ("carry", `controller.animation.aegis.sword_carry`).
  - In the off hand, a second copy is drawn on the **back** (`back_bone()`, following the body bone).
  - Samehada and the Kusanagi use a player carrying pose (`POSED`).
- **Item JSON:** written here, with `minecraft:use_modifiers` so right-click counts as a "use" and the special fires.
- **Icon:** rendered automatically from the same cubes (a side view turned 45°). In the icon, **thicker cubes are
  drawn first**, so a decoration only shows on the icon if it's thinner than what it sits on. Put crests and trims as
  0.1-thick plates on the faces (see `gunbai_v2`).
- **Behaviour:**
  - Right-click specials are in `swords.js` (`SWORDS` there) or, for title weapons, `titles.js` / `legend_titles.js`
    (`SPECIALS`).
  - The M1 combo treats an item as a blade if its id matches `BLADES` in `m1.js`. Add new weapon ids there.
- Swords are never craftable (any old recipe file is deleted). They come from shops, drops or titles.

## Armour and clothing — `tools/gen_armor.py`

- **Defining a piece:** `ARMOR[id] = dict(name, slot, prot, dur, colors, bones={bone: [cubes]}, recipe=None)`.
  - Slots: `head`, `chest`, `legs`, `feet`.
  - Sets are grouped in dicts (`SANNIN`, `VILLAGE_GEAR`, `ROGUE_GEAR`, `TITLE_GEAR`…) merged into `ARMOR`.
- **Cubes:** `c(origin, size, swatch, inflate)` in **player model space**, using the bone names `head`, `body`,
  `rightArm`, `leftArm`, `rightLeg`, `leftLeg`.
  - Helpers: `BODY(inflate, sw)`, `RARM`/`LARM`/`RLEG`/`LLEG`, `SHOULDER_R`/`SHOULDER_L`.
  - `rotz(o, s, sw, deg, pivot)` makes a z-rotated cube.
  - A **chest item may also put cubes on the legs and arms** (coats, robes, the jumpsuit).
- **Texture:** a 64×64 palette from `SW` = base, dark, light, accent, accent2, metal, red, white, gold, black.
- **Output:** an attachable using `controller.render.armor` with the `armor` / `armor_enchanted` materials, the
  geometry `geometry.aegis.armor_<id>`, and an item with `minecraft:wearable` (slot and protection).
- **Icon:** rendered from the model, unless the id is in `DRAWN_ICONS` (then it's drawn in `gen_titles.py` or
  `gen_icons.py`, which suits flat things like masks and headbands).
- **Behaviour:** set bonuses, Kage and Sannin sets, perks are in `armor.js` (`SETS`, `KAGE_VILLAGES`, `SANNIN_SETS`).
- **Preview:** load `armor_<id>.geo.json` with its palette texture in `tools/cine_preview.py` on top of a humanoid
  skin (its bones line up with the body's), and check the generated icon.

## Summons and giant summons — `tools/gen_npcs.py` (`ANIMALS`)

- Each animal has a builder (`toad()`, `slug()`, `snake()`, `hound()`, `hawk()`), texture colours, health, damage,
  speed, collision box and spawn egg. The idle animation is generated in the same loop.
- **Giant forms** (Gamabunta, Katsuyu) reuse the same model through a `GIANT` component group, `aegis:giant`
  (`minecraft:scale`, more health and attack, a bigger collision box, a 40 s timer), triggered by script
  (`legend_titles.js`). Scaling an entity up is the cheapest way to make a "big" version of an existing model.
  Remember to enlarge `visible_bounds`.
- The Treasure Toad (`gen_fun.py`) reuses `geometry.aegis.summon_toad` with a recoloured texture and
  `minecraft:scale` 0.6.

## Effect models (Susanoo, jutsu orbs, dragons, the Rasenshuriken…)

- These are small **entities that only exist to be seen**: `aegis:jutsu_orb`, `aegis:susanoo`, `aegis:fire_dragon`,
  `aegis:water_shark`, `aegis:edo_coffin` and others.
- Scripts spawn them with `spawnFx(dim, id, event, loc)` and move them every tick with `follow(entity, posFn, ticks,
  rotFn)` (both in `main.js`).
- Variants are chosen with events, for example the orb's `aegis:as_rasengan` / `aegis:as_bijuudama` /
  `aegis:as_fireball`, which set a render-controller texture or geometry array.
- **Every effect model must be listed in `FX_MODELS` in `main.js`**, or jutsu will hit their own visuals.

## Player animations — `tools/gen_player_anims.py`

- Pose-to-pose keys:
  ```
  A["animation.aegis.<name>"] = anim(length, [(time, ease, {bone: rot | (rot, pos)}), …], plant=True, loop=False)
  ```
  - Bone aliases: `rt` root, `w` waist (`HIPS(lean, twist, side, drop, fwd)`), `b` body, `h` head, `ra`/`la` arms,
    `rl`/`ll` legs.
  - Easings include `lin`, `io`, `snap`, `back`, `out` and `in`. The string `REST` returns every bone to zero.
  - `plant=True` lowers the model so a foot stays on the ground. Use `plant=False` for jumps and flips.
  - A 360° spin needs a `"cut"` key at the same time to unwind it.
- Scripts play them with `api.anim(entity, "animation.aegis.<name>", controller, stopExpression)`.
- **Preview:** `python3 tools/anim_preview.py sheet animation.aegis.<name> -o out.png` (or `gif`).

## Previewing before you ship

Always look at a new or changed model before committing:

- `tools/anim_preview.py` renders player animations as a contact sheet or GIF.
- `tools/gen_npc_gear.py --preview` renders NPCs with their gear.
- `tools/jin_preview.py` renders the Jinchūriki cloaks.
- `tools/cine_preview.py` is a small software renderer for any `.geo.json` with its texture:
  `CP.load_geo(geo, png)`, `CP.model_quads(model, anim, t, place)`, `CP.Camera(...)`, `CP.render(...)`.
  Use it for beasts, summons and anything else.
- Item icons are PNGs in `resource_pack/textures/items/aegis/`. Put them on a contact sheet scaled ×4 with
  `Image.NEAREST` to judge them.

## Checklist for a new model

1. Add it in the right generator (never in the output files) and re-run that generator (for NPCs, `gen_npc_gear.py`
   then `gen_npcs.py`).
2. Check `git status`: only your files should change. Restore `en_US.lang` if it was only reordered.
3. Preview it: front and back for wearables and NPCs, the icon for items, the animation for anything that moves.
4. Wire the behaviour in `behavior_pack/scripts/`. New items need an icon in `item_texture.json`, which the
   generators add.
5. Run the mock tests and the build (`./build.sh`). Bump the version in **both** manifests and **never change the
   pack UUIDs** (players' data depends on them).

## Other gotchas

- Scripts target `@minecraft/server` **1.16.0**. Not available there: `Block.isSolid`, `applyImpulse` on players
  (use `applyKnockback`). Available: `Player.isJumping`.
- `node --check file.js` does **not** catch syntax errors in these ES modules (Node 22 detection). Check the `.mjs`
  copies used by the mock tests instead.
- Bedrock's chat and UI font can't draw emoji outside the basic Unicode range (🥇, 🍜…). Use symbols like ✦ ⚔ ⚑ ★.
- Python heredocs that build JS strings turn `\n` into real line breaks. Write `\\n` inside double-quoted JS
  strings.

---

# Jujutsu Legacy — `jjk-addon/`

A second, separate add-on in the same repository: Jujutsu Kaisen. It has its own packs, UUIDs, version and
`./build.sh`, which writes `dist/JujutsuLegacy.mcaddon`. Never change its UUIDs either: BP
`7f8cd698-a213-4623-959f-1e378063fcd3`, RP `11784616-951b-49fd-a5c1-7fa8114a573a`. Its `README.md` is the player
and admin guide; the move and cast tables in it are generated from the scripts' own data.

**Credits — never remove or weaken them.** The author is **errorlegend** (Discord: **errorlegend_**). The credit
appears in these places:
- `credits.js`
- a sealed second copy, `SEAL` in `core.js`
- the join message, the Record's first page and its Credits page, the awakening message, `/scriptevent jjk:credits`
- both manifests' descriptions, the pack icons (`gen_items.py`), the Record item's name, and the README

There is no setting to hide it, on purpose. If `credits.js` and the seal disagree, techniques stop working
(`creditsIntact()`). `test5_clans.mjs` checks this.

The same rule applies: **everything visual is generated by Python in `jjk-addon/tools/`** (run them from
`jjk-addon/`). The generators are deterministic and self-contained (Pillow only), so they don't import the Naruto
tools.

| Generator | Makes |
|---|---|
| `gen_entities.py` | Curses, shikigami (Mahoraga too) and effect models: geometry, textures, idle animations, BP/RP entities, spawn rules, entity names in `en_US.lang` (it keeps the cast's lines) |
| `gen_sorcerers.py` | The cast (Gojo, Sukuna, Yuji… 19 characters): 128×128 painted skins + 3D gear, their body geometry, the `jjk:sorcerer` entity, render controllers, `scripts/roster_ids.js`. Its painting and modelling helpers are in `sorcerer_kit.py` |
| `gen_items.py` | Every item: 32×32 icons drawn in code, item JSON, `item_texture.json`, pack icons |
| `gen_particles.py` | `jjk:` particles + their white textures, and the fogs (`resource_pack/fogs/jjk_<name>.json`, ids `jjk:fog_<name>`) |
| `cine_board.py` | Not a generator: storyboards of the cinematics, rendered from `cine_shots.js` (see Cinematics below) |
| `gen_anims.py` | Player animations `animation.jjk.*` (the same pose-to-pose rig as `gen_player_anims.py`) |
| `gen_tools.py` | Heavenly Restriction's six cursed tools: 3D models, textures, attachables, icons, item JSON, and the carrying poses `animation.jjk.carry.<tool>` (see Cursed tools below) |
| `tool_preview.py` | Not a generator: renders Toji with each tool carried, gripped and mid-strike (`python3 tools/gen_tools.py --preview out.png`) |

## Models (`gen_entities.py`)

- **Kit:** a small creature kit like the beasts' one, on a **128×128 atlas of 32×32 tiles**.
  - Tiles: skin, dark, light, accent, mouth, teeth, eye, pupil, wing, bone, mark, under, claw, steel.
  - `paint(pal, seed, curse=...)`: curses get veins and bloodshot eyes; shikigami are painted clean.
  - Each face samples a random window of its tile.
  - Parts: `k.bone(name, parent, pivot)`, `k.box(bone, origin, size, tile, …)`, `k.eye(bone, x, y, z, size, pupil)`.
  - Each tile's colour comes from the creature's `pal` dict.
- **Adding a creature:**
  1. Write `m_<id>(k)` and add an entry to `CREATURES`. Its keys:
     - `name`, `model`, `hp`, `dmg`, `speed`, `box`, `bounds`, `pal`, `egg`
     - `grade` and `spawn`/`herd` for curses
     - `shikigami=True` for summons
     - `fx=True` for effect models
  2. Animation: `anim()` writes `animation.jjk.<geo>.idle` from Molang for whichever standard bones the model has:
     - `leg<i>`, `arm0`/`arm1`, `head`, `jaw`, `tail`, `wing<i>`
     - the special cases (fly_head, nue, max_elephant)
- **Curses:**
  - Families `curse`, `monster`, `grade<n>` (or `special_grade`).
  - They target players and `shikigami`.
  - The XP for killing one lives in `curses.js` (`CURSE_XP`).
- **Shikigami:** family `shikigami`. The script sets dynamic property `jjk:owner` and tames them, so they fight for
  their summoner and are never hit by the summoner's techniques.
- **Effect models** (family `jjk_fx`, no AI, no collision, can't be hurt):
  - **`jjk:orb`:** Blue/Red/Purple, chosen by events `jjk:as_blue|red|purple`. Each sets `minecraft:variant` and
    `minecraft:scale` (Purple is ×5).
  - **`jjk:domain_dome`:** a radius-12 dome of plates plus a floor. Both faces of every plate are drawn, so it works
    from inside. Variants: `jjk:as_void`, `jjk:as_garden`.
  - **`jjk:shrine`** and the shikigami models.
  - All of them are listed in `FX_IDS` in `core.js`, so techniques never target them. Add new ones there.
  - **A new domain barrier:** paint it in `dome_texture()` and add its name to `DOMES` (the variant index is its place
    there; the event is `jjk:as_<name>`).
- **Mahoraga** (`jjk:mahoraga`) has its own behaviour file (`mahoraga_bp()`):
  - It is wild (a boss bar, hostile) from its spawn event; the `jjk:tamed` event makes it fight for its owner.
  - Its int property `jjk:turn` turns the wheel. The client eases to it in a `pre_animation` script (`v.wheel`).
- **Preview:** `cine_preview.py` from the Naruto tools renders these too:
  `CP.load_geo("jjk-addon/resource_pack/models/entity/<geo>.geo.json", "jjk-addon/resource_pack/textures/entity/jjk/<id>.png")`.

## The cast (`gen_sorcerers.py`)

- **Hair is PLAIN, painted on the skin. No spikes and no blocks of hair.** This is the user's rule: 3D spikes looked like
  "french fries" and a 3D hair shell looked like a helmet. `hair_skin()` paints the hair strand by strand on the head's
  two layers, with outlines given as rows per column: `front`, `fringe` (the bangs, on the outer layer), `side` and
  `side_hat`, `back` and `back_hat`, plus `under` (an undercut or dark roots) and `part` (a parting). Long hair down
  the back is `hair_on(s, c, "body", "back", rows)`. Only small smooth shapes may stick out, where a character needs
  one: Maki's ponytail, Geto's and Todo's buns, Choso's pigtails, Mei Mei's braid (`plain_tail`, `plain_bun`).
- **Twice the usual detail:**
  - The skins are 128×128 on the cast's own body, `geometry.jjk.sorcerer_body` (`body_geometry()` in the kit). It has
    the vanilla humanoid's bones and per-face UVs, so the vanilla animations work.
  - A face is 16×16. `face(s, c, eyes=, brows=, mouth=, extra=)` draws it from the `EYES`, `BROWS` and `MOUTHS`
    templates (left eye mirrored, highlight kept on one side); `extra` adds marks, scars and stitches (`stitches()`).
  - Painting functions get texel coordinates: the body's front is 16×24, an arm or leg face 8×24.
- **Gear** (`Gear`, a second geometry for collars, coats, props, extra arms, weapons; 128×128 texture):
  - `g.plain(name, colour)` / `g.swatch(name, w, h, fn)` paint a patch of texture.
  - `g.box(bone, origin, size, swatch, faces={face: swatch or None})` samples a fresh window of the swatch for every
    face at 2 texels per pixel, so nothing is stretched or repeated.
  - Helpers: `collar`, `high_collar`, `hem`, `cuffs`, `soles`, `muscles`, `glasses`, `coat_skirt`, `wide_legs`,
    `lapels`, `earrings`, `on_back`.
- **Cube origins in a geometry are absolute model coordinates.** They are not relative to their bone's pivot.
  `on_back()` shifts its parts onto the spine. Forgetting this hung weapons down to the floor.
- **One entity for everyone:** `jjk:sorcerer`.
  - Its int property `jjk:npc` is the character's index in `ROSTER`. The generator writes these indices to
    `scripts/roster_ids.js`; don't hand-edit it.
  - The event `jjk:as_<id>` sets the property and adds `jjk:c_<id>` (health, damage, speed, scale, a boss bar for
    villains) and `jjk:ally` / `jjk:villain` (family and targeting).
  - The render controller array picks the skin, and one gear controller per character is gated on the property.
- **Spawn eggs:** `minecraft:entity_spawned` rolls the int property `jjk:roll` (1-99). The script turns it into a random
  ally (`setupSorcerer`). `/summon jjk:sorcerer ~ ~ ~ jjk:as_<id>` skips the roll.
- **Adding a character:**
  1. Write `<id>()` returning `(skin image, Gear)`: `head_base()`, `face()`, `hair_skin()`, `outfit()` (with
     `jjh_uniform()`, `sneakers()`, `sandals()` or `boots()`), `bake()`, then the gear.
  2. Add it to the END of `ROSTER` (an index is stored on every NPC in a world), and to `STATS`; any swaying bones to `SWAY`.
  3. Re-run the generator.
  4. Add a `CAST` entry in `sorcerers.js`: title, side, clan, technique, grade, power, moves `[[id, range]]`, spar XP
     or xp and drops, lines.
- **Preview:** `python3 tools/gen_sorcerers.py --preview out.png --only gojo,sukuna` (front, back and a close-up of
  the face). It imports `cine_preview.py` from `../shinobi-addon/tools`. Look at every face close up before shipping.

## Items (`gen_items.py`)

- **Kinds:**
  - `MOVES`: technique moves. These are round seal badges in the technique's colour.
  - The cursed tools are made by `gen_tools.py` (`TOOLS` there); `gen_items.py` imports it only to add their icons
    to the atlas.
  - `MISC`: the Record, Sukuna's Finger, the Cursed Womb.
- **Behaviour:** every item has `minecraft:use_modifiers`, so right-click fires `itemUse`. Moves also get a
  `minecraft:cooldown` category `jjk_<id>`, which the script starts for the hotbar overlay.
- **Item ids** must match the script move tables: `tech_<technique>.js` exports `{ <item id>: { name, cost, hp?, cd,
  grade, run, info } }`. `cost: "domain"` means 70% of max CE. `run(p)` returning `false` refunds the move and skips
  its cooldown. An item id must not be the same as a technique id.

## Cursed tools (`gen_tools.py`, `tools.js`, `tech_heavenly.js`)

- **Models:** each tool is a list of cubes in a design space (pixels from the grip, the business end −Z, the width
  +Y), on a 128×128 texture of painted 32×32 tiles. `held()` turns it into the vanilla trident's pole space, gripped at
  y 13.5, and the attachable holds it with the trident's pose (`HOLD_ROT`/`HOLD_POS`; the chain hangs, `hold_of()`).
  The icon is rendered from the same cubes.
- **Carrying pose at rest** is a *player* animation, not an attachable one: `animation.jjk.carry.<tool>` raises the arm
  (`CARRY` per style: `shoulder`, `chain`, `low`) and tilts the player's `rightItem` bone, which carries the
  attachable, by `rest − HOLD_ROT` around the grip (`GRIP_AT`), so the fist stays on the handle. Its blend weight
  fades it out while swinging (`v.attack_time`) and in first person. `tools.js` plays it on controller
  `jjk_tool_pose` after a second standing still, and `animation.jjk.carry.clear` on that controller ends it (moving,
  sneaking, a strike, an art).
- **Strikes:** the combo and art animations live in `gen_anims.py`; their `ri` key tilts `rightItem` too, so blades
  point along the swing (`RI(t)`: t = 115 lays the tool along the forearm, lower tips it up, negative back over the
  shoulder). Preview them with `tool_preview.py` (its `STRIKES`).
- **Script:** `tools.js` adds a `meleeMods` hook (`combat.js`): blows within `COMBO_WINDOW` chain ×1, ×1.1, ×1.6 with
  the kind's animation `<kind>_<n>` and a finisher on the third (`FINISH`: staff, blade, spear, chain, dagger);
  Heavenly Restriction gets `MASTERY` (+15%). The arts are `HEAVENLY` in `tech_heavenly.js`; each has a second art
  under `alt`.
- **Second arts:** any move may have `alt: { name, cd, run, info }`. Sneak + right-click runs it (`useMove(p, id,
  true)`) with its own cooldown key `<id>~alt` (no item-cooldown overlay); NPCs use it as the move id `"<id>~alt"` in
  `CAST[...].moves`; the Record lists it under the move.
- **The body:** `heavenlyBody(grade)` (Strength, Speed, Jump Boost, Regeneration by grade) is refreshed every 2 s.

## Scripts (`jjk-addon/behavior_pack/scripts/`)

- **Clans** (`clans.js`): clan techniques are bound to their clan's blood (`BOUND`). `rollTechnique(clan, except)`
  never returns another clan's technique, and `setTechnique` moves a player into the clan of a clan technique they're
  given. Moves refuse anyone who didn't awaken their technique.
  - A technique's rarity text is worked out from the tables (`techChance`, `rarityOf`): change the weights, not the text.
- **A new technique:** a `tech_<id>.js` move table, an entry in `TECHNIQUES` (`techniques.js`), a weight in a clan or
  `OPEN` (`clans.js`) — or, for a curse's disaster, in `CURSE_POOL` (and `CLANS.cursed.techniques` if it's curses'
  alone) — its icons in `gen_items.py` (`TECH_RIM`, `TECH_COL`, `TECH_NAME`, `MOVES`), and a test.
  - A new domain barrier goes at the END of `DOMES` in `gen_entities.py` (its index is the variant), with a fog
    (`FOGS`) and a cinematic (`CINE`).
  - Its domain: `registerDomain(kind, def, tick, end)` from `domains.js`. `tick(d, victims, every, k, age)` runs each
    tick (`k` is 0.5 for an NPC caster); `end(d, why)` runs when it closes (`why` is empty when it ran its full course).
    Set `d.noBurnout` to close it without burnout. `shielded(d, e)` says who a sure-hit can't touch.
- **The two paths** (`paths.js`): a brand-new player (no clan, no technique) chooses **Jujutsu Sorcerer** or **Cursed
  Spirit** before anything awakens (`needsPath` / `askPath` from `ready()` in `main.js`; world prop `curse_path` off =
  everyone a sorcerer). Tests that don't test the choice set `jjk:curse_path` false; test11 tests it.
  - A curse's "clan" is the origin `cursed` (`CLANS.cursed`, weight 0: never rolled). `isCurse(p)` is
    `clanOf(p) === "cursed"`. Its disasters and weights are `CURSE_POOL`; `rollTechnique("cursed")` draws from it, and
    `canInherit("cursed", t)` allows only those. Disaster Plants and Disaster Tides are bound to it
    (`CLANS.cursed.techniques`), so giving one to anyone makes them a curse, like a clan technique.
  - Curse players carry the tag `jjk_curse` (`syncPathTag`): the entity files filter on it — curse mobs skip them
    (`CURSE_TARGETS` in `gen_entities.py`), Jujutsu High targets them (`ally_group`), and kin villains
    (`KIN` in `gen_sorcerers.py`: their events add `jjk:villain_kin`) skip them. The scripts mirror this in
    `sorcerers.js` (`targetRules`, `targetOf`, `CAST[...].kin`, `hunterNight`).
  - A curse gets `CURSE_MOVES` (`curse_powers.js`, `curse: true`) instead of the sorcerer's universal moves
    (`universal: true`); `useMove` refuses the other side's. Show grades with `gradeLabel(p)` ("Grade 2 Curse").
  - Starting over (`startOver`, Record → Settings' last toggle) wipes the `WIPE` keys; `/scriptevent jjk:path` keeps
    the grade (`setPath`).
- **Servant curses** (`servants.js`, `spawnServant(owner, typeId, loc, secs)`):
  - A player's or ally's: the curse's `jjk:servant` event tames it, tag `jjk_servant`.
  - A villain's stays hostile, tag `jjk_minion`; it spares its master (owner property).
  - Neither gives XP. `sorcerers.js` and `curses.js` know which side each is on.
- **Mahoraga** (`mahoraga.js`): the Ten Shadows' Special Grade ritual. Beat it alone to tame it (player property
  `mahoraga`).
  - Adaptation is counted per kind of attack. `combat.js` records each hit's kind in `lastHit` (technique, sure-hit,
    melee), and Mahoraga heals back the part it has adapted to.
- **Binding Vows** (`vows.js`): one vow per player, changed once every 10 minutes. `vowMult(p, key)` is read in
  `combat.js` (damage, damage taken, Black Flash, melee), `grades.js` (regeneration) and `techniques.js` (cost,
  cooldown, health, Revealed Technique's explanation).
- **The cast** (`sorcerers.js`):
  - Allies and villains use the players' move functions (`MOVES[id].run(npc)`) plus `npc_moves.js`.
  - `core.targetRules` keeps the teams apart.
  - `combat.dmgCaps` makes spars harmless.
  - Allies never target Mahoraga: a ritual is the summoner's alone.
  - Any message that names a caster must use `nameOf(e)`, because NPCs have no `.name`.
- **Damage:** every technique hit goes through `hurt()` in `combat.js`. It applies the grade multiplier, ×0.6
  against players, and the 6% boss cap, and it marks the hit so the melee listener doesn't treat it as a punch.
  Bonus melee damage uses `boostHit()`, the same hurt-cooldown trick as the Naruto `dmgutil.js`.
- **Timers:** per-tick work uses `task(fn, maxTicks)` from `core.js` (one runner for everything). Return `false`
  to stop.
- **Particles:** `fx(dim, "jjk:<id>", loc, COLOR.x, size, vars)` passes the colour and size, which every particle
  needs. The beam, shell, implode, vortex and stars particles also read `dx/dy/dz/len` or `radius`; streak reads
  `dx/dy/dz` (its lines fly the other way, behind a dash).
  - **Budget (keep lag low):** each effect is ONE emitter with capped counts, and `fx()` spawns at most 48 a tick
    (18 with the server's "light effects"), never where no player is within 64 blocks. `fxMust()` skips the budget
    (a cinematic's beats, a domain opening or closing) but not the distance. Don't spawn particles in loops of loops.
  - `shake(dim, loc, power, secs, r)` shakes the camera of every player within r blocks; `cmd(e, "...")` runs a
    command as an entity (camera, fog, hud, inputpermission need no cheats from script).
  - Never put a flash right in a player's own face: `combat.js` skips it when the target is a player.
- **Cinematics** (`cinematic.js` plays them; `cine_shots.js` is the pure data, one per domain kind + `purple`):
  - Shots are `[f, r, h]` relative to the caster at the cast (in front, to the right, above the feet; framed on a
    player's eyes at 1.62 — an NPC's heights are scaled to its own). `t` in ticks; `ease: 0` cuts, `ease > 0` glides
    (put a glide at least a tick after the cut it starts from). Also `text`, `fades`, `shakes`, `fx`, `sounds`,
    `fog`/`fogAt`, and `victim` (the tick players caught inside a domain join).
  - `play(kind, subject, { until, victims, radius, dir })`: the caster watches from 0, victims from `victim`; it locks
    movement and camera input, hides the HUD, pushes the fog (tag `jjk_cine`) and releases everything at the end, when
    `until()` fails, on death, on respawn (the `jjk:cine` player property survives leaving the game) and from a
    watchdog. Players in creative/spectator and anyone already watching are skipped. `useMove` refuses moves
    while you watch. The world's side (fx, sounds, shakes) plays once for everyone.
  - A domain's fog for everyone inside (tag `jjk_domain`) is pushed by `domains.js` from `REVEAL` until they leave or
    it closes. A new domain kind needs a `CINE` entry and a fog (`FOGS` in `gen_particles.py`).
  - Never put the camera where something big is: Hollow Purple's orbs are 1.6 blocks in front of the caster's eyes;
    the hand sign covers the face head-on (frame it three-quarters).
  - **Preview every change:** `python3 tools/cine_board.py -o board.png [--only void,purple]` renders every shot with
    the real models, barrier, fog, fades, titles and a sketch of the particles; `--gif void` animates one.
  - Off switches: player property `cine_off` (Record → Settings), world property `cinematics` (Server settings,
    `/scriptevent jjk:cinematics off`). `/scriptevent jjk:cinematic <kind>` plays one without casting.
  - Tests that fire moves back to back (test2, test7) switch cinematics off; test9 tests them.
- **Running a server** (all automatic, all on by default; each part switches off in Admin Panel → Server automation):
  - `bans.js`: vanilla armour, redstone and bundles (`GROUPS`, world props `ban_<group>`) plus items banned by hand
    (`bans_extra`). Swept from survival inventories and armour slots every 2 s, use/placement cancelled, dropped ones
    removed on spawn. Never ban `jjk:` items. Rules are read once a tick (`rules()`).
  - `server.js`: `AUTO` lists every part; `on(k)` / `setOn(k)` (world props `auto_<k>`). The welcome + starter kit +
    MOTD (`joined()` on first join), the spawn **sanctuary** (`sanctuary()`, `inSanctuary()`), newcomer protection
    (player prop `newcomer`, seconds of play left), 5 s respawn protection, the Daily Blessing (`dailyBlessing()`),
    grade tags (player `nameTag`), tips.
  - `upkeep.js`: dropped-item clears, the Top Sorcerers sidebar (scoreboard objective `jjk_top`, fake-player names),
    server events (`startEvent(kind)`: outbreak, hunt, raid; `xpHooks` / `deathHooks` in `curses.js` for outbreaks).
    It reads the scoreboard enums through `import * as MC` — a named import that the game's API lacks would stop the
    whole pack from loading.
  - **The sanctuary is a safe spot** (`core.safeSpots`, `isSafeSpot(loc, dim)`, `isSafe(player)`): `canHit` refuses
    hits on a player in it, `useMove` refuses moves in it, curses/bosses never spawn into it (`spawnAround`,
    `findBossSpot`), domains don't take its players as victims, Hollow Purple never carves it. Anything new that hurts
    players, spawns hostiles near them or changes blocks must respect it too.
  - `core.pvpBlocks` / `pvpBlocked(a, b)`: players who may not fight (the sanctuary, newcomers). `canHit` and the melee
    bonus check it; `server.js` undoes a blocked melee hit. Melee bonuses never apply to your own summons.
  - Record pages: This Server is index 7, the Admin Panel 8; the Admin Panel's Server automation button is 5.
  - Tests: the mock world spawn is at (5000, 64, 5000), far from the other tests; tests that would trip over the
    Daily Blessing or newcomer protection switch them off (`auto_daily`, `auto_newcomer`). test10 tests all of it.
- **Coexisting with other add-ons:**
  - No `player.json`. Extra health is an endless Health Boost effect.
  - The CE bar uses the action bar and pauses whenever `bar()` shows a message there.
- **Tests:** `jjk-addon/tests/run.sh` runs the mock tests (mock modules in `tests/mock/`, world in
  `tests/harness.mjs`, tests `tests/test*.mjs`). Add a check for every new move or rule.

---

# TruePiece — `truepiece-addon/`

An original One Piece add-on, public edition only. It shares **nothing** with the older Asa-based One Piece packs
(SeaPiece, True Piece, Project Piece). Those are never committed here and keep their own names. TruePiece uses only
the `truepiece:` namespace. Its `README.md` is the player and admin guide.

- **Never change its UUIDs:**
  - BP header `92c9d6a5-c146-450e-9c70-024ef08b9641`, data module `f46e16e3-ce20-4687-be6a-3bbb576ef64d`, script
    module `39302dea-5f67-43a7-8a2e-93c904a838d9`
  - RP header `c5046409-7b15-4528-b86c-dbc92f5f517e`, resources module `9477ffe2-7d38-4336-bfae-119400f37165`
- **It targets the latest game:** Minecraft 1.26.70, `@minecraft/server` **2.12.0** and `@minecraft/server-ui`
  **2.4.0**.
  - Entity and item JSON use format `1.26.70`.
  - The Naruto and JJK notes about API 1.16.0 don't apply here. `Entity.isValid` is a property,
    `applyKnockback({x, z}, vertical)` takes a vector, enums are capitalised (`GameMode.Survival`,
    `EquipmentSlot.Head`), and commands are custom commands (`system.beforeEvents.startup`).
  - `playAnimation`'s `players` option takes `Player` objects, not names. Names throw, and a `catch` hides it.
  - Before-event and command callbacks run in restricted mode: do world changes in `system.run`.
  - **Entity and animation JSON must follow the current schema**, or the game refuses the whole file and logs it in
    the content log. From format 1.26.30, `minecraft:pushable` is gone: `minecraft:pushable_by_block: {}` lets
    pistons push an entity and `minecraft:pushable_by_entity` lets mobs push it; leave both out for an entity nothing
    pushes. `minecraft:buoyant` takes `movement_type` (`"waves"`, `"none"`) instead of `simulate_waves`. From format
    1.26.70, `minecraft:rideable`'s `seats` must be an array (`[{"min_rider_count", "max_rider_count", "position",
    …}]`), even for one seat; a single object fails the whole entity (it broke Walk Point's reindeer). An animation's
    `bones` can't be empty (`clear` keeps a `root` key). Check new components against Mojang's `bedrock-samples`
    entity files of the **same** format version: older samples still show older shapes (their single seats are
    objects), which their own format version allows.
- The manifests credit errorlegend. Bump the version in **both** manifests, and the BP's dependency on the RP.
- **It is a public add-on**, played in single-player worlds and realms as much as on servers. The user's rule: player
  text says "world" (world settings, everyone in the world), never "server".

## Generators (`truepiece-addon/tools/`, run from `tools/`)

Pillow and numpy; `gen_sounds.py` also needs ffmpeg with libvorbis.

Run them in this order: `gen_seiryu.py`, `gen_hito.py`, `gen_nika.py`, `gen_daibutsu.py`, `gen_pika.py`, `gen_kizaru.py`,
`gen_kaido.py`, `gen_spoils.py`, `gen_particles.py`, `gen_vfx.py`, `gen_anims.py`, `gen_awakening.py`, `gen_sounds.py`, `gen_blades.py`, `gen_ship.py`,
`gen_haki.py`, `gen_gura.py`, `gen_items.py`, `gen_drops.py`, `gen_menu.py`, `gen_skills.py`, `gen_hud.py`, `gen_book.py`. (`gen_items.py` adds Kizaru's and Kaido's names from
`gen_kizaru.LANG` and `gen_kaido.LANG` to the lang file. `gen_kaido.py` reads the Seiryu gear's shipped geometry, so run it after
`gen_seiryu.py`.)

| File | Makes |
|---|---|
| `tp_kit.py` | Shared kit: atlas of painted tiles (`Atlas`), geometry builder (`Geo.box`, `dens` for finer texture windows), painters, JSON writers, a small renderer (`geo_quads`, `render_quads`) for icons, and the modelling helpers both fruits use (`bx`, `smooth`, `mirror`, `turned`, `fixed_flip`…) |
| `gen_seiryu.py` | The files of the Azure Dragon and the hybrid (it calls the two sculpts below), the dragon's camera (`cameras/presets/dragon_view.json` and `scripts/dragon_view.js`), the tornado and wind-blade effect models, `controller.render.truepiece.default` |
| `seiryu_dragon.py`, `seiryu_hybrid.py` | Not generators: the sculpts of the Azure Dragon and of the hybrid, with their paint and animations, imported by `gen_seiryu.py` |
| `tp_sculpt.py` | Not a generator: the sculpting kit (numpy). `Blob` (a rotated ellipsoid), `Model` (`box`, `loft`, `stamp`, `shrunk`), `Sheet` (packs and paints every face from a function of its 3D point), hair cards, and `portrait()`, a fast renderer for icons |
| `tp_form.py` | Not a generator: what the sculpted faces and forms share: painted strokes and hair locks (`stroke`, `comb`, `tufts`, `fringe`, `peaks`), `Face` (a height map cut into boxes with one painted front view across them) and `Worn` (a sculpted model with its sheet) |
| `nika_face.py`, `nika_bound.py`, `nika_sun.py` | Not generators: the sculpts of Nika's Gears: the four faces (`fury` for Boundman; `grin`, `laugh` and `sleep` for Gear Fifth), Boundman and Gear Fifth. `built()` returns `(sheet, head, body)`. Imported by `gen_nika.py` |
| `buddha_face.py`, `buddha_sculpt.py` | Not generators: the sculpts of the Buddha's head, the Golden Buddha and the Great Buddha, imported by `gen_daibutsu.py` |
| `gen_hito.py` | The Hito Hito no Mi: Heavy Point gear (antlers on the Head slot, fur body on the Chest slot), the Walk Point reindeer (model, animation, ridden entity), the Monster Point suit (a head, a snarling head and a body attachable), the Guard Point fur ball, `animations/hito.animation.json` |
| `gen_nika.py` | The Hito Hito no Mi, Model: Nika: the Gear Fourth (Boundman) and Gear Fifth gear (head and chest attachables, `animations/nika.animation.json`), the effect entities `toon` and `thunder`, and the fist, palm and arm textures the skill icons are drawn with |
| `gen_daibutsu.py` | The Hito Hito no Mi, Model: Daibutsu: the Golden Buddha and Great Buddha gear (one head and two chest attachables), the effect entities `shockwave` and `lotus`, `animations/daibutsu.animation.json` |
| `gen_pika.py` | The Pika Pika no Mi: the Pure Light gear (a head and a body attachable), the orb of light worn while flying, the effect entities `laser` and `sun`, `animations/pika.animation.json` and the glow layer's `render_controllers/light.render_controllers.json` |
| `gen_kizaru.py` | Admiral Kizaru (see Admiral Kizaru below): his model, texture, animations, client entity and render controllers, and his behaviour entity, spawn rules and loot table |
| `gen_kaido.py` | Kaido of the Beasts (see Kaido below): his three geometries (the human sculpt, and the hybrid and dragon merged from the Seiryu gear), his texture, animations, animation controller, client entity and render controllers, and his behaviour entity, spawn rules and loot table |
| `kaido_human.py` | Not a generator: the sculpt of Kaido's human form (`built()`: the body, coat, mane, beard, horns and club, with its paint), imported by `gen_kaido.py` |
| `kaido_face.py` | Not a generator: the front of Kaido's human head (skull, face relief and paint, ears, brows, moustache, beard, swept-back hair), imported by `kaido_human.py` |
| `kaido_idle.py` | Not a generator: Kaido's human standing poses (`stand`, `ready`, `brace`) and idle gestures (`tap`, `plant`, `beard`, `laugh`), keyed pose to pose and baked at 20 fps, imported by `gen_kaido.py` |
| `gen_spoils.py` | The bosses' coats (see What bosses drop below): worn, held and drop models, textures, attachables, items, `animations/spoils.animation.json` and `scripts/spoil_data.js`. It imports `gen_kizaru.py`'s and `kaido_human.py`'s paint, and `gen_items.py` (icons) and `gen_drops.py` (drop kinds) import it |
| `gen_particles.py` | `truepiece:` particles and their textures |
| `gen_vfx.py` | The heavy effects (see Heavy effects below): 25 `truepiece:` particles, their textures in `textures/particle/truepiece/` (lightning, ground cracks, a vortex, shockwave rings, a flame flipbook, smoke, rubble, a cartoon fist…) and `scripts/vfx_data.js` (`THEMES`, `PRESETS`, `DARK`, `CALM`, `LIFT`, `READS`). It imports `gen_particles.py`'s helpers, so run it after |
| `vfx_sim.py` | Not a generator (needs numpy). A particle simulator: it reads the shipped particle JSON, evaluates its Molang and renders the particles over a daytime scene. `python3 vfx_sim.py sheet -o out.png [--only impact,slam] [--night]` renders every preset at 0.05 to 1.4 s (`SHOW` lists the rows), `python3 vfx_sim.py gif --preset impact --theme azure -o out.gif` animates one |
| `form_idles.py` | Not a generator: the standing pose and four idle gestures of every worn form but the hybrid, as key poses (see Standing poses below), imported by `gen_anims.py` |
| `idle_kit.py` | Not a generator: `bake()` (keys to 20 fps), and the clock and animation controller that play idle gestures on mobs. Kaido, Kizaru and the reindeer use it |
| `kizaru_idle.py`, `beast_idle.py` | Not generators: the standing poses and idle gestures of Kizaru and of the Walk Point reindeer, imported by `gen_kizaru.py` and `gen_hito.py` |
| `gen_anims.py` | Player animations `animation.truepiece.player.*`, keyed pose to pose: a body pose and first-person hands for every skill of every fruit (see Skill poses below), the Nika skills (`pistol` … `toon`) with their arm stretches (`<skill>.r<n>`, `<skill>.fp`), the stance and idle gestures of every form, `scripts/nika_reach.js`, `scripts/pose_data.js` (`LASTS`: each pose's length in ticks, 0 for one that holds or loops; `IDLES`: the idle gestures per form and their lengths), the giants and the cutscene poses. Scripts play the poses on the controller `truepiece_form` and the hands on `truepiece_fp`. The Gear stances (`bound_stance`, `sun_stance`) loop on `truepiece_stance`, and `clear` ends whatever a controller plays |
| `gen_awakening.py` | The Gear Fifth awakening cutscene as data: `scripts/awakening_shots.js` (`AWAKENING`) |
| `gen_sounds.py` | The cutscene's original score, synthesised with numpy on the same beat map (drums, flute, bass, pads, brass): `sounds/truepiece/awakening.ogg` and `sounds/sound_definitions.json`. `--wav out.wav` writes a WAV to listen to instead |
| `fruit_model.py` | Devil Fruit models: the 3D fruit (stacked round slices, swirl texture, curly stem and leaf), its held and dropped geometry, its icon, the held animations, and the empty model |
| `gen_blades.py` | Swords (see Swords below): `GRADES` and `SWORDS`, each sword's 3D model with its scabbard and its 3D drop model, the hold, stance, slash and skill animations (`animations/truepiece_sword.animation.json`), the sword item and its attachable, the `truepiece:slash` crescent (entity, model, texture, animation) and `scripts/sword_data.js`. `gen_items.py` (the icons, `SWORD_ICONS`) and `gen_drops.py` (the drop kinds) import it, so run it before them |
| `gryphon_sculpt.py`, `gryphon_anims.py` | Not generators: Gryphon's sculpt (`tp_sculpt.py`) and its poses, imported by `gen_blades.py` |
| `gen_haki.py` | Conqueror's haki (see Haki below): eight effect entities with their models and flip-book textures, the crackle on a held blade, the red fog and `scripts/haki_data.js`. `python3 gen_haki.py haki_dome,haki_aura` paints only those textures, `haki_none` none |
| `gen_gura.py` | The Gura Gura no Mi's effects (see The Gura Gura no Mi below): six effect entities with their models, animations and flip-book textures, and `scripts/gura_data.js` (reaches, lifetimes, soils and where the fists are at every tick, read from the shipped poses, so run it after `gen_anims.py`). `python3 gen_gura.py gura_wave` paints only that texture, `none` none |
| `gura_art.py` | Not a generator: the fruit's painting (cracks, glass, shells, broken ground, the sea, mist), imported by `gen_gura.py` and `gen_vfx.py` |
| `haki_art.py` | Not a generator: haki's painting (lightning, ink, cracks, rings), imported by `gen_haki.py` and `gen_vfx.py` |
| `coplanar.py` | Not a generator: finds visible faces that share a plane (`zfight`) and nudges them apart (`settle(bones, gap)`). `geo_check.py`, `gen_blades.py` and `gen_haki.py` use it |
| `stage.py` | Not a generator (needs numpy and node). It plays a sword's or the Gura fruit's real skill in the mock world and renders what happens: poses, sword, effect models, particles, fog. `python3 stage.py -o out.png --only gryphon_heaven --view pov,wide,far [--ticks 12,20] [--gif]` (`SKILLS`, `VIEWS`) |
| `gen_ship.py` | The Copper Narwhal (see Ships below): the ship's model, texture, animations, render controllers and entities, its item, recipe, loot table and icon, the toy ship held in hand and its 3D drop, the captain's poses (`animation.truepiece.player.helm`…) and `scripts/ship_data.js`. `gen_items.py`, `gen_drops.py` and `gen_menu.py` import it, so run it before them |
| `ship_art.py` | Not a generator: the ship's painted textures (planks, engravings, sails, flags), imported by `gen_ship.py` |
| `gen_items.py` | Every item (fruits, the power items, form pieces, the retired skill ids), icons, `item_texture.json`, attachables, the first-person hand override, the lang file, pack icons |
| `gen_drops.py` | The 3D dropped fruit: `truepiece:drop` (BP and RP), its render controller, `scripts/drop_kinds.js` |
| `gen_menu.py` | The small icons in `textures/ui/truepiece/` for rows made from live data (players, gifts, switches) and the 3D Logbook held in hand (model, texture, attachable, the `tilt` sway). It imports `gen_items.py` and reads its icons, so run it after. `--sheet out.png` draws every icon on one sheet |
| `gen_skills.py` | The skill menu's art (see The skill menu below): `textures/ui/truepiece/skills/` (one picture per list, the lit row per skill, states, XP bar pieces, halos, hints) and `scripts/skill_data.js`. It takes about 20 s and must run before `gen_hud.py` |
| `skill_plan.py`, `skill_paint.py`, `skill_stage.py`, `skill_shots.py` | Not generators: the menu's measures, lists and codes; its painting and lettering (`fonts/sancreek/`, SIL Open Font License); the renderer that films a skill from the shipped models, poses and particles; and one shot per skill (`SHOTS`) |
| `gen_hud.py` | The HUD (see Level, HP, energy and the HUD below): `ui/_ui_defs.json`, `ui/truepiece_hud.json`, `ui/hud_screen.json`, the textures in `textures/ui/truepiece/hud/` and `scripts/hud_layout.js`. Every run checks that every binding keeps to what the game really follows (`simple`, `check_shape`…), evaluates it with its own JSON UI expression evaluator (`Eval`, `check()`) and reads every field back. `--preview out.png` renders six states close up, `<out>_skills.png` the skill menu in five states, and `<out>_screens.png` shows both on four mock screens (desktop, tablet, phone, small window). `--gif out.gif` animates it |
| `hud_art.py` | Not a generator: the HUD's drawings, imported by `gen_hud.py` (see The HUD's look below) |
| `gen_book.py` | The Logbook's screen (see The Logbook below): its art in `textures/ui/truepiece/book/` (about 350 textures), `ui/truepiece_book.json`, `ui/server_form.json` and `scripts/book_data.js`. All of it takes about 3 minutes; `--screens` writes only the JSON UI and the data (instant), and prefixes redraw parts: `python3 gen_book.py plate/skill row/form tile/ art/fact` |
| `book_plan.py`, `book_ui.py`, `book_art.py`, `book_scenes.py` | Not generators: the Logbook's measures, codes and words; its JSON UI; its paper, leather, gold and lettering; and its pictures, rendered from the shipped models, poses and effects |
| `book_view.py` | Not a generator: draws the shipped JSON UI (see The Logbook below) |
| `preview.py` | Not a generator (needs numpy too). `python3 preview.py {dragon,hybrid,leaks,fx,fruit,drops,beast,anims,monster,reach,cine,buddha,daifx,pikafx,fp,swords,kizaru,kaido,ship,spoils,idles} [--fruit <name>] -o out.png` renders the models (`fruit --fruit logbook` shows the Logbook in hand; `kizaru` renders Admiral Kizaru from every side, walking, kicking, in Pure Light, as the orb, beside a player and in every Pika skill pose, `KZ_SHOTS`; `kaido` renders Kaido's three forms from their shipped files with each form's own animations, his club swings, and every Seiryu skill pose on the form that casts it, `KD_SHOTS`) (it borrows the Naruto tools' `cine_preview.py`). `hybrid`, `leaks` and `anims` take `--fruit` (`seiryu`, `hito`, `bound`, `sun`, `daibutsu`, `great`, `monster`, `light`; `leaks` also `dragon`) and use its own z-buffer renderer (`zfaces`, `zrender`): `cine_preview.render` sorts whole faces and shows gaps that aren't there. `leaks` paints the skin magenta and renders 88 views in 11 poses; it must report 0 views with skin showing. `dragon` renders the Azure Dragon worn by the player by evaluating its Molang: hovering and flying fast from the side and above, the rise, the roar, a turn, and what its owner's third-person camera sees (`dragon_sheet`). `beast` renders the reindeer's poses by evaluating its Molang, its idle gestures, and the fur ball. `idles --fruit heavy|monster|bound|sun|golden|great|light|dragon|hybrid [--only stance,flex]` renders a form's standing pose and gestures at every key; `kizaru` and `kaido` take `--only` too. `anims` renders the skill poses: `--fruit seiryu` (base skills), `hybrid` (on the hybrid gear), `dragon` (on the dragon's limbs), `hito` (base skills) and `heavy` (on the Heavy Point gear) (`ANIM_SETS`, `ANIM_GEAR`). `fp --fruit seiryu|hito|nika|daibutsu|pika` renders the first-person hands of every skill at its key moments, each form's on its gear (`FP_SETS`, `FP_GEAR`). `ship [--only <labels>]` renders the Copper Narwhal from its shipped files with five riders: every side, the captain's and the crew's views, the engravings, at night, the sails opening, the toy in hand, the drop and the icon (`SHIP_SHOTS`). `spoils [--only <id>]` renders each boss's coat from its shipped files: worn from every side, walking, running, sneaking, attacking, in hand, in first person, as a drop, and its icon (one sheet per coat, `<out>_<id>.png`). `monster` renders the Monster Point giant like `buddha` renders the Great Buddha: its views, the rise, the walk and the skill poses (`GIANTS`, `giant_job`). `swords [--sword <id>]` renders a sword from its shipped files: its stance, slashes and skills from the front and the side at every key and the middle of every fast cut (`sword_times`) in `<out>.png`, the first-person hands at the same moments in `<out>_fp.png`, and the dropped sword and the slash crescent in `<out>_drop.png`. `reach --fruit nika` (or `bound`, `sun`) renders the Nika skills with their arms stretched to a red target marker, from the side, from above, from behind and looking up. `cine` renders the awakening's storyboard: every shot from its own camera with the posed
player, the gear, a sketch of the particles, the fades and the titles (`<out>.png` for part one, `<out>_b.png` for part
two; `--times 12.5,40.6` renders chosen moments). Its animation sampler evaluates Molang, stacks several animations and
applies bone scale |
| `geo_check.py` | Not a generator. `python3 geo_check.py [seiryu] [dragon] [hito] [monster] [bound] [sun] [daibutsu] [great] [light] [kizaru] [kaido] [ship] [spoils] [swords]` proves each worn gear covers the skin's outer layer on every bone and that no two visible faces are coplanar (they z-fight in game). `kizaru` proves nothing pokes through his coat in any pose (it needs numpy). `kaido` proves none of Kaido's three geometries has coplanar faces. `spoils` proves the same of the bosses' coats, worn and dropped. `ship` proves the ship has no coplanar faces and no rider sits inside one of its parts. `swords` finds faces of the swords, their drops, the haki models and the Gura ground and wave that share a plane and show different colours. Exit code 0 means it passed |

## How the items look

- **Fruits are 3D in hand.** Their attachable uses the trident pole pose that the swords use (`HOLD_ROT`/`HOLD_POS`,
  grip at y 13.5). A `base` bone counter-rotates the fruit upright in third person. The fruit sways and its stem
  bobs.
- **A fruit's power is invisible in hand.** `truepiece:power_<fid>` has an attachable with `geometry.truepiece.empty`
  (bones, no cubes), so the hotbar shows its medallion but the hand looks empty. It casts the skill picked in the skill
  menu.
  - First person: vanilla hides the arm whenever an item is held. The RP overrides
    `controller.render.player.first_person` by identifier and shows the right arm when the held item has the tag
    `truepiece:move` or `truepiece:blade` (`BLADE_HAND`) and the player isn't invisible (so Walk Point's hidden rider
    shows no human arm).
  - Keep that controller identical to vanilla apart from those conditions. Another pack that overrides it wins
    or loses by pack order.
- **The Logbook is a 3D book in hand** (`gen_menu.py`). It is held like a fruit (the trident pole pose, the `base` bone
  upright) and sways a little (`animation.truepiece.logbook.tilt`).
- **Dropped fruits are 3D.** `drops.js` turns every `minecraft:item` entity holding a fruit into a `truepiece:drop`:
  - it spins and bobs, floats, and shows its name on look;
  - players pick it up by walking into it;
  - it lasts 10 minutes.
  - If `truepiece:drop` fails to load (a schema error in `drop.json`), the spawn throws and the fruit stays a flat
    vanilla item. A flat dropped fruit in game means: read the content log.
  - Each fruit's colours are in `FRUITS` in `fruit_model.py`. Keep every fruit easy to tell apart on the ground:
    `python3 preview.py drops -o d.png` renders every drop with its shadow, alone and side by side.
  - Its int property `truepiece:kind` is the fruit's index in `DROP_KINDS`, which follows the order of `FRUITS` in
    `gen_items.py`. Drops in players' worlds store that index, so **add new fruits at the end of `FRUITS`**.
  - Dropped swords are drops too: their kind is `SWORD_BASE` (32) plus the sword's index in `SWORD_KINDS`, which
    follows the order of `SWORDS` in `gen_blades.py`. **Add new swords at the end of `SWORDS`**, and keep fruits below
    32. The bosses' coats start at `COAT_BASE` (64), in the order of `COAT_KINDS`, which follows `SPOILS` in
    `gen_spoils.py`, so keep swords below 64. Ships start at `SHIP_BASE` (96), in the order of `SHIP_KINDS`, so keep coats
    below 96 (the property's range is 0–127).
  - A drop only stores the item's id and amount, plus its enchantments and custom name in `tp:extras` (`extrasOf`,
    `rebuilt`). Anything else an item may carry must be added there, or it's lost on the ground.

## The Seiryu forms (`seiryu_hybrid.py`, `seiryu_dragon.py`, `gen_anims.py`, `seiryu.js`, `wide.js`)

- **Both are sculpted** with `tp_sculpt.py`: a part is a list of blobs, `Model.loft()` slices them into slabs of boxes, and
  the paint is a function of the 3D point, so scales and shading run across the boxes without seams.
  - Lofts on one bone that overlap need different phases (`PHASE` in the hybrid), and never a phase that lands on the
    grid of another (`FINE`): faces 0.02 px apart flicker.
  - The hybrid is designed in units of a quarter pixel (`U`) and shrunk onto the player by `Model.shrunk()`.
  - **Rules every sculpted form follows:** hand-placed core boxes (the ones that enclose the skin) are `keep=True`, or culling drops them
    and the skin shows; and they stay off the loft phases' planes (twelfths of a unit), or faces share a plane. `g.cap` (130 for
    heads, 90 for bodies) limits how many points are tested along each side of a face. When `geo_check.py` finds a pair, move one part by 0.1 to 0.3 units.
  - Both hybrid models set `g.probe = 0.06`, like Kaido's human form. The default (0.3) culled faces that still showed, which left hairline
    cracks between the scales.
- **The hybrid form is gear worn over the player's own skin**, like armour. The look follows the user's reference: periwinkle
  scales, a tan muscled chest, two great horns from the sides of the head and four on the crown, yellow slit eyes, whiskers, a black
  mane and goatee, spiked bands, a teal sash, indigo trousers, clawed feet and a tail with a black tuft.
  - The horns (Head slot) and the scales (Chest slot) are attachables. Their bones have the player's bone names, so
    the vanilla walk, attack, sneak and look animations move them. There is no `player.json`.
  - The scales also draw the legs and feet (bones `rightLeg`/`leftLeg`). So the form empties the Legs and Feet slots
    too (`wear()` with `null`), and `shed()` moves any armour put there mid-form to the inventory every 2 s.
  - **Its build is a player animation**, like the giants: `hybrid_rise` (1.1 s) and `hybrid` (loops) in `gen_anims.py` (`BRUTE`)
    stretch the root and the legs, shrink the head and spread the arms, with a slow stride. `seiryu.js` plays them on
    `truepiece_giant` with `keepGiant()` until the scales come off (`HYBRID_STOP`). The gear still encloses the skin at its normal
    size.
- **The hybrid's stance and gestures** (`HYBRID_STANCE_KEYS`, `HYBRID_IDLES` in `gen_anims.py`: `neck`, `claw`, `loom`, `flare`) add to
  the build and fade with `STILL` as the player moves. `keepStance(p, "hybrid_stance", HYBRID_STOP, "hybrid")` plays them (see `kit.js`).
  Kaido's hybrid plays the same animations. Keep the waist nearly upright in them, like the roar's.
- **Every gear part must enclose the skin's outer layer on its own bone.** Since gear and skin move together, this
  means no skin shows in any pose. The layers are:
  - head ±4.5, y 23.5–32.5;
  - body ±4.25, y 11.75–24.25, z ±2.25;
  - right arm x −8.25…−3.75, y 11.75–24.25;
  - right leg x −4.15…0.35, y −0.25…12.25, z ±2.25;
  - the left limbs are mirrored.
  `geo_check.py` checks it.
- Rules that came out of the checks:
  - Stacked sections overlap by 0.25 px. An exact seam lets the skin show through the crack.
  - The feet sink to y −0.45, below the leg layer's bottom (−0.25).
  - The two legs' gear overlaps in the middle, so the left leg is inset by `LEFT_INSET` (0.1) to keep their faces apart.
  - Two faces in the same plane facing the same way z-fight. Offset or inset one of them.
- **Hybrid animation** (`animations()` in `seiryu_hybrid.py`):
  - The tail is a chain `tail0`…`tail11` on the body with its tuft (`ttuft*`). It lifts with `q.modified_move_speed`, wags with the
    walk, tucks up while sneaking and rises while riding.
  - Whiskers (`wh_*`), hair (`hs*`) and the goatee turn against `q.target_x_rotation`, so they keep hanging down when the player
    looks up or down.
  - In first person `hybrid.head_fp` hides the head and `hybrid.body_fp` the body and legs, so only the arms show.
- **The roar** (`gen_anims.py`, `ROAR`) keeps the waist upright. Attachables can't see a pose played by script, so an
  arched waist pushed the body's tail into the legs and the ground.
- **The Dragon Form is a transformation, like the giants** (the user's rule: "we don't ride transformations"). Nothing
  is summoned or ridden: the player wears the dragon and flies.
  - **The gear** is worn like the hybrid: `truepiece:seiryu_dragon_head` (`geometry.truepiece.dragon_head`),
    `truepiece:seiryu_dragon_roar` (the same geometry, the jaw open) and `truepiece:seiryu_dragon_body`
    (`geometry.truepiece.dragon_body`). The body piece encloses the player's body, arms and legs (`covers()`) and carries the
    body segments `b0`…`b31` (`COUNT`) from the `neck` bone, with a crest, belly plates, four clawed legs and the tail's plumes.
  - The head is at the player's eyes. The skull follows the look at 55% (`LOOK_X`, clamped to ±70°). The neck turns with
    `q.target_y_rotation` and the first segments unwind that turn (`NECK_FOLLOW`), so the body trails behind the head.
  - Its flight is Molang (`FLY_PRE`, `BODY_PRE`):
    - a wave travels down the body, faster with `q.ground_speed`. Each segment turns by the difference between its wave
      and the previous segment's, so the body snakes along a curve. Adding each segment's full wave to its parent's
      whipped the tail many blocks up and down;
    - it bends into turns from the yaw rate, pitches as it climbs or dives with the pitch following down the body, coils
      when hovering and stretches out when fast. It arches more while the roaring head is worn (`RAGE`).
  - `NEAR` hides the mane and the first segments for a camera close behind the head (the game's own third person). First person
    hides the head, body and legs (`head_fp`, `body_fp`), leaving the clawed arms. The paperdoll hides it all.
  - **The player animations** (`gen_anims.py`, `dragon_bones()`): `dragon_rise` (1.5 s, holds its last frame) grows
    the root from `DRAGON_FROM` (0.15) about the eyes, and `dragon` (loops) holds the full size. Both cancel the walk's root,
    body and head motion, so the gear's own Molang drives the body, and both use `GIANT_BLEND`.
    - The skills move the whole dragon: `wyrm()` poses `dragon_roar`, `dragon_breath`, `dragon_rake` and `dragon_whirl` on the
      player's `waist` and `head`, which carry everything.
  - **The camera that shows all of it** (`wide.js`) is the user's rule: "i can see the whole dragon in third person".
    - `openWide(p)` sets our own camera preset, `truepiece:dragon_view` (it inherits `minecraft:follow_orbit`; `CAMERA` in
      `gen_seiryu.py` holds its radius 42 and its height 9). If the game refuses it, the backup moves `minecraft:free` every tick
      (`followFree`), in front of walls.
    - The player chooses between the preset, the backup and the game's own camera in the Logbook's Settings (`VIEWS`,
      `chooseView`; player property `dragon_view`).
    - `closeWide(p)` gives the camera back when the form ends, on death, and after leaving the game (player property `wide`).
    - Shots leave the mouth but must hit what the far camera looks at: aim them with `aimFrom(p, from)`, not the view direction.
  - **The script** (`seiryu.js`, `dragonForm`) plays them on `truepiece_giant` (`giant()`, `seenBy()`, `keepGiant()`
    with `DRAGON_STOP`), the rise as soon as the suit goes on (it starts with the roaring head). `roar(p, ticks)`
    swaps the head to the roaring piece and back with `wear()`, like Monster Point's `snarl()`.
    - **Flight** (`startFlight`, `fly`, `FLIGHT`): every tick it eases the player's velocity toward a target and sets
      it with `applyKnockback`. The movement vector (`p.inputInfo.getMovementVector()`) moves the player along the
      look; flying forward while looking more than a little up or down follows the look's pitch; jump climbs
      (`p.inputInfo.getButtonState(InputButton.Jump)`, with `isJumping` as a fallback); sneak held longer than `TAP` ticks sinks to `FLIGHT.low` (a quick tap picks the next
      skill);
      otherwise it holds its height (`st.alt`). It never sinks below `FLIGHT.hover` over the ground or water
      (`clearance()` rays down, liquids included) and stops climbing under a ceiling. Slow Falling keeps gravity small
      between ticks. The speed is `flightSpeed(p)` (the `dragon_speed` setting and mastery), read every 2 s.
    - `DRAGON_BUFFS` (Resistance II, Fire Resistance, Slow Falling) are refreshed every 2 s, and a
      `beforeEvents.entityHurt` subscription cancels fall damage in the form. Riding anything ends it (`why`
      `"ride"`). It lasts `setting("dragon_time")` seconds, and ends with `noFall` and `safeLanding`.
    - Breath and blades start at `mouthOf(p)`: `NECK` blocks above the feet, then `SNOUT` along the skull's pitch and
      `JAW_DROP` below it, where the jaws are.
  - Only the look changes. The hitbox, the first-person camera and the name tag stay the player's. Bedrock may stop
    drawing the dragon for other players once the player's own position leaves their screen.
- **Check before shipping:** `python3 geo_check.py seiryu dragon`, `python3 preview.py leaks -o leaks.png` (and
  `--fruit dragon`), `python3 preview.py hybrid -o hybrid.png` and `python3 preview.py dragon -o dragon.png`.

## The Hito forms (`gen_hito.py`, `hito.js`)

- **Heavy Point** is worn gear, built and checked exactly like the Seiryu hybrid: `truepiece:hito_antlers` (Head,
  `geometry.truepiece.heavy_head`) and `truepiece:hito_fur` (Chest, `geometry.truepiece.heavy_body`, which also draws
  the legs and feet). Run `python3 geo_check.py hito` and `python3 preview.py leaks --fruit hito -o leaks.png`.
  - The antlers are chains of bones: `antler(g, a, parent, base, sx, tag, beam, tines, f0)` with per-segment
    `(width, length, rotation)` lists (`HEAVY_BEAM`, `HEAVY_TINES`; the reindeer's are `WALK_BEAM`, `WALK_TINES`).
- **Walk Point** is a ridden entity, `truepiece:reindeer`:
  - int property `truepiece:act` picks a pose: 0 normal, 1 rear, 2 toss, 3 charge. Skills set it with
    `holdProp(d, "truepiece:act", n, 0, ticks)`. The client eases into each pose in `WALK_PRE`.
  - float property `truepiece:grow` (0–1, `grow()`).
  - It stands with a hind leg at rest and has four gestures (`graze`, `look`, `paw`, `shake`; `beast_idle.py`), played by
    `controller.animation.truepiece.reindeer_idle` like Kaido's.
  - The trot comes from `q.modified_distance_moved`; it lifts its legs in the air and when rearing (`walk_bones()`).
  - The rider is made invisible and its armour slots are emptied, so only the reindeer shows.
  - `mountType("truepiece:reindeer", 0.75)`: hits on the reindeer reach the rider at 75%.
  - The dismount button picks the next skill: the entity has no rider-exit event, `hito.js` calls `pickNext(p)` and seats
    the rider again (`remount`). The form ends with its own skill, death or the sea.
  - Its atlas uses 48-px tiles: `Atlas.window()` clamps a face's texture window to the tile size, and the big boxes
    need the room.
- **Guard Point** is an effect entity, `truepiece:furball`, that follows the player for 5 s (`truepiece:size` grows
  from 0.4). Bouncing attackers back is an `entityHurt` after-event filtered to players.
- **Brain Point: Scope** marks foes with a `hurtMods` entry. **Rumble Ball** uses `powerMods` and `cooldownMods`
  (it doesn't halve its own cooldown) and ends on death.
- **Monster Point is a transformation, like the Great Buddha**: the player's own model grows. Nothing is summoned or
  ridden.
  - **The suit** is worn gear, built and checked like the Seiryu hybrid on the old monster's 512×512 atlas
    (`monster_atlas()`, boxes at `MON_DENS` 4): `truepiece:hito_monster_head` (`geometry.truepiece.monster_head`,
    `monster_head()`) and `truepiece:hito_monster_body` (`geometry.truepiece.monster_body`, `monster_body()`, which
    also draws the legs and hooves). Run `python3 geo_check.py monster`, `python3 preview.py leaks --fruit monster`
    and `python3 preview.py hybrid --fruit monster`.
    - The arms are long, like a gorilla's: the upper arm and the top of the forearm sit on the arm bone and enclose the
      skin; the rest of the forearm, the cream cuff and the hoof hang from a child bone (`rFore`/`lFore`) down to the
      ground. In first person `body_fp` lifts that bone by `FP_LIFT` so the hoof sits near the hand, and hides the body
      and legs; `head_fp` hides the head.
    - At rest the arms are tucked inside the bulk of the chest and shoulders. The stance pushes them out (`MON_OUT`).
    - The jaw opens with a second head item, `truepiece:hito_monster_roar` (the same geometry, its own animation).
      `snarl(p, ticks)` in `hito.js` swaps the head to it and back with `wear()`, which replaces a form piece
      without stashing anything. Attachables can't see poses played by script, so this is how the face follows the
      skills.
  - **The giant** (`gen_anims.py`): `monster_rise` (1.5 s, holds its last frame) and `monster` (loops) scale the root
    by `MON` (3) and the head by `MON_HEAD`, hunch the waist (`MON_HUNCH`) and push the head down and forward
    (`MON_NECK`), reach the arms forward (`MON_REACH`) and push them out (`MON_OUT`, `MON_ARM`), spread the legs
    (`MON_LEG`) and replace the walk swing with the Great Buddha's slow stride (`SLOW`). Both use `GIANT_BLEND`.
  - **The poses** are offsets from the stance (`monster_pose()` subtracts `MON_BASE`; `drop` is multiplied by `MON`):
    `monster_burst` (the rise's roar: a curl at 0.35 s, the bellow from 0.55 to 1.25 s), `monster_smash` (fists up at
    0.28 s, the slam at 0.45 s), `monster_roar` (the bellow at 0.3 s) and `monster_rampage` (swats at 0.25, 0.75 …
    2.75 s, the body twisting with them).
  - **The script** (`hito.js`) mirrors the Great Buddha's: `giant()`, `seenBy()` and `keepGiant()` from `kit.js` on the
    controller `truepiece_giant`, with `MONSTER_STOP` ending the stance once the chest piece is off; the rise starts
    2 ticks after the suit goes on.
    - Entering needs the Rumble Ball's effect (`rumbling(p)`) and uses it up (`endRumble`), and needs head room
      (`rayBlock` up 3.6 blocks from the player's waist).
    - `MONSTER_BUFFS` (Resistance III, Strength II, Speed I, Jump Boost II) are refreshed every 2 s, and a
      `beforeEvents.entityHurt` subscription cancels fall damage in the form.
    - The impacts match the poses: the smash lands on tick 9, the roar on tick 6 (from `MOUTH`, 4.2 blocks up) and
      the rampage's swipes on ticks 5, 15, 25…
    - It lasts `setting("monster_time")` seconds. Riding anything ends it (`why` `"ride"`), and leaving it any way but
      death leaves Weakness II and Slowness II (`EXHAUST_TICKS`). Walking into foes tramples them from the form's
      `tick` (`trample()`).
    - Its exit also lifts an endless invisibility left by the old ridden form (any invisibility longer than 100000
      ticks).

## The Nika forms (`gen_nika.py`, `nika.js`)

- **Gear Fourth: Boundman** (`truepiece:nika_bound_head`, `truepiece:nika_bound_body`) and **Gear Fifth**
  (`truepiece:nika_sun_head`, `truepiece:nika_sun_body`) are worn gear, built and checked like the Seiryu hybrid:
  `python3 geo_check.py bound sun`, `python3 preview.py leaks --fruit bound` (and `sun`), `python3 preview.py hybrid
  --fruit bound`.
  - **Both are sculpted** with `tp_sculpt.py` since 1.24 (`nika_bound.py`, `nika_sun.py`), like the hybrid and Kaido, in quarter pixels (`U`).
    `gen_nika.py`'s `worn(kind)` gives the sheet and the two models to everything that draws them (`geo_check.py`, the icons).
  - Boundman's swollen arms are extra bones `rArmBig`/`lArmBig` under the arms, and its steam puffs `st0`…`st7` (`STEAM`) rise on
    a loop. In first person the big arms shrink to 0.55 and the head, the body and the legs hide (Gear Fifth
    hides its body, legs and cloud ring too), so they don't fill the view.
  - Gear Fifth's cloud ring is `halo` (`hl0`…`hl16`, `HALO_PUFFS`) on the body. A puff is one small
    sculpt (`puff()`) stamped many times: keep it coarse, or the ring alone costs half the model's faces. The sash and the skirt flaps sway with
    `q.modified_move_speed`.
  - Gear Fifth's head carries three whole faces on the bones `grin`, `laugh` and `sleep`, and its animations show exactly one:
    `sun.head` grins and laughs for 1.4 s in every 6, the mood items hold one face. A new animation for that head must hide the
    other two. The previews show the grin unless a frame asks for another (`off_faces()`), and `geo_check.py` checks each mood alone.
- **Spiky hair is never chains of boxes** (the user's rule, for every model). It is drawn on hair cards, planes cut out by the texture's
  alpha, in chains of three that sway (`locks()`, bones `hc<n>`, `hc<n>a`, `hc<n>b`, their roots in `CREST`), over a sculpted mop
  (`shell()`) painted lock by lock.
- **Faces are sculpted** (`nika_face.py`): one height map per mood (`height(mood)`: brow ridge, eye sockets, cheekbones, nose, lips, chin)
  which `Face` cuts into boxes, all sampling one painted front view (`front(mood)`), so the paint runs across the steps. Boundman scowls
  with gritted teeth and red eyes; Gear Fifth has round pink ringed eyes and a grin from ear to ear.
- **Stances:** `nika.js` keeps `bound_stance` or `sun_stance` on `truepiece_stance` from the form's `tick`, with `keepStance()` from
  `kit.js`. Every skill pose clears it for the pose's length (`hush()` in `act()`), and its `stopExpression` ends it once the chest piece is
  off. `STANCE_BLEND` zeroes it in first person, sneaking, swimming, riding, sleeping and gliding.
- **The stretching arms are the player's own** (the user's rule: no arm entity may come out of the body). Each skill
  stretches the player's `rightArm`/`leftArm` bones with scale, so worn gear stretches with them (Boundman's big arms
  are children of the arm bones). `gen_anims.py` writes three animations per stretching skill:
  - `<skill>` on `truepiece_form`: the whole-body pose. Its body and arm rotations are `-this + value`, so they replace
    the walk swing, the bob and the attack swing instead of adding to them. Arms that aim (`Aim` in the keys) add
    `q.target_x_rotation`/`q.target_y_rotation`, so they follow the look while the pose holds. Fixed stretches (`rs`/`ls`
    in a key: thickness, then length or `"reach"`/`"L<blocks>"`) are baked frame by frame.
  - `<skill>.r<n>` on `truepiece_reach`: the arm stretched so the fist lands `n` blocks from the shoulder (`REACH`:
    steps one block apart, the `out` ticks, `hold`, `back`; Gatling pumps, Rocket shortens as you fly). It writes
    only arm scale and position, as Molang of `q.anim_time`, while the arm holds a constant aimed rotation.
  - `<skill>.fp<n>` on `truepiece_fp`: the first-person arm stretched along its own axis so the fist reaches the same
    `n` blocks (`nika_fp()`, `FP_REACH`, `fp_stretch`, `fp_track`). `act()` plays it with `<skill>.r<n>`. `<skill>.fp`
    is the longest step, or the fixed stretch of the skills without steps (`FP_FIXED`). The user couldn't see Gatling's
    arms in first person before this; keep every stretching skill visible there.
  - `preview.py` renders gear bound to the player's bones with `bound_xforms(..., own=<the gear's own animations>)`:
    the player animation's arm scale is already in the bound bone, so reading it again would stretch the gear twice.
  - The position channel keeps the shoulder still: scaling about the pivot moves the arm's top and inner edge, and
    the offset puts them back, turned by the arm's (Molang) rotation (`comp()`). `arm_metric()` reads the form's gear
    arm (`GEAR_OF`), so Boundman's longer arms keep their own shoulders and land their own fists on the target.
  - Third-person animations have blend weight `v.is_first_person ? 0.0 : 1.0`, the first-person ones the opposite.
  - Check every change with `python3 preview.py reach --fruit nika -o r.png` (and `bound`, `sun`).
- **Effect models** (family `truepiece_fx`, pointed by teleport rotation like the wind blades): `truepiece:toon`
  (Rubber World's rings, which spread with `q.life_time`) and `truepiece:thunder` (the bolt, scaled by
  `truepiece:size`).
- **Script:**
  - `act(p, name, ticks, step)` plays the pose, the reach variant (or `clear`) and the first-person stretch (or
    `clear`). `clearance(p, max)` measures the first wall or foe along the look, `stepOf(skill, d)` picks the reach,
    and `extend(p, o, onHit)` sweeps hits along the arm on the same timing (`o.out`, `o.to`, `o.pierce`, `o.aim`).
    The generated `nika_reach.js` holds the steps and timings, so the script and the animations agree.
  - Culverin turns the player's camera to its target (`turnTo`, a teleport with rotation) and chases it.
  - Thunder Grab's bolt rides the top of the stretched arm (`hand(t)`), then flies to `landing()`.
  - Gear Second is `pumps`: `powerMods` ×1.25 and `cooldownMods` ×0.8 for 40 s. A Gear form ends it.
  - The rubber body: a `beforeEvents.entityHurt` subscription for fall and lightning damage cancels it on Nika players.
  - Both Gears come from `gearForm()`: `setting("gear_time")` with a countdown, buffs refreshed every 2 s, and Weakness
    II and Slowness II for 15 s when they end by toggle, time or the sea.

## The Daibutsu forms (`gen_daibutsu.py`, `daibutsu.js`)

The look follows a reference the user sent: lemon-yellow gold with dark olive cel shading, a ring of curls around dark
hair, fierce brows, gritted teeth, long earlobes, a rope sash, dark trousers, and a coat whose empty sleeves rise behind
the shoulders.

- **Both forms are worn gear** over the player's own skin, sculpted with `tp_sculpt.py` since 1.24 (`buddha_sculpt.py`, `buddha_face.py`) in
  quarter pixels and built like the Seiryu hybrid. Two textures: `daibutsu_golden.png` (the head and the Golden Buddha) and
  `daibutsu_great.png` (the Great Buddha's body). `gen_daibutsu.py`'s `worn()` gives sheets and models to everything that draws them.
  - `truepiece:daibutsu_head` (Head, `geometry.truepiece.buddha_head`, `head_model()`) is shared by both forms.
    - **The face is sculpted, not painted flat.** The user found the flat painted face looked like "a copy paste sheet
      in the head". `height(x, y)` is its height map (slanted brow ridges with their knot, cheekbones, nose, muzzle, lips around
      recessed teeth, chin), cut into boxes that all sample one painted front view (`front`), like Kaido's and Nika's.
    - About 290 snail curls (`curl`) are stamped over the hair by `curls()`, each lifted a little differently so no two lie in one plane.
      Dark bangs hang on cards (`bangs()`, bones `bangs`, `bang_l`, `bang_r`, swaying in `buddha.head`), and the long lobes are `lobe()`.
  - `truepiece:daibutsu_body` (Chest, `geometry.truepiece.buddha_body`, `golden_model()`) is the Golden Buddha: a muscled chest, a
    twisted rope sash with hanging ends, trousers and shoes, and a coat on the shoulders (bone `cape`) carrying its sleeves.
  - `truepiece:daibutsu_great` (Chest, `geometry.truepiece.buddha_great`, `great_model()`) is the Great Buddha's body at
    player size:
    - a round belly with the reference's dark markings (`huge_marks`) and rope wraps that follow it (`wraps()`);
    - the coat's blades are curved strips (`wing()`, painted by `wing_paint()`) on `coat_r` and `coat_l`;
    - the empty sleeves are horns in two bones (`horn()`: `sleeve_r`, `sleeve_r2`…);
    - the right hand is open (`open_hand()`, palm forward, fingers down, sized by `PALM_K` so it stays off the ground), the left is a fist.
  - Run `python3 geo_check.py daibutsu great`, `python3 preview.py leaks --fruit daibutsu` (and `great`) and
    `python3 preview.py hybrid --fruit daibutsu` (and `great`).
  - In first person `animation.truepiece.buddha.head_fp` hides the head and `body_fp` the body and legs, so the coat
    and sleeves don't fill the view. The arm bones have no parent, so the gold arms stay.
  - The Great Buddha's arms are so thick that the Golden Buddha's hand poses ran them into each other in first person, so its hands
    are spread by `roomy()` in `gen_anims.py`.
  - `animation.truepiece.buddha.body` and `.great` sway the coats, the sleeves and the sash ends.
- **The Great Buddha is a transformation, not a mount.** This is the user's rule for every form: "we don't ride
  transformations, we should be transformed". The player's own model grows. `gen_anims.py` scales the player's `root`
  bone, and worn gear follows the player's bones, so the skin and the suit grow together.
  - `great_rise` (1.5 s, holds its last frame) and `great` (loops) do the following:
    - scale the root by `GIANT` (3) and the head by `GIANT_HEAD`;
    - spread the arms (`GIANT_ARM`) and reach them forward a little (`GIANT_REACH`), and spread the legs (`GIANT_LEG`);
    - replace the vanilla walk swing with a slow, long stride (`SLOW`).
  - `GIANT_BLEND` turns both off in first person and in the paperdoll.
  - The skill poses `great_palm`, `great_clap` and `great_seal`, and the rise's `great_pray`, are the Golden Buddha's
    poses slowed by `GIANT_TEMPO` and written as offsets from the giant stance (`giant_pose()`).
    - They add to the stance instead of replacing it (no `-this`), so they look the same whatever order the game
      applies the two controllers in.
    - A pose's `drop` is multiplied by `GIANT`.
  - `daibutsu.js` plays the giant animations on the controller `truepiece_giant` (`giant()` from `kit.js`), with a
    `stopExpression` that ends them once the chest piece is off.
    - The rise starts 2 ticks after the suit goes on, so the client already has the chest piece when it first checks
      that expression.
    - A played animation isn't replayed for clients that load the player later. So players who come within `SIGHT`
      (128 blocks) afterwards get `great` sent to them alone (`keepGiant()` in `kit.js`, the `players` option).
  - Only the look grows. The hitbox, the first-person camera (eye height 1.62) and the name tag stay player-sized, and
    in third person the giant fills the view. Sneaking bows the whole giant.
  - Skills strike from `chestOf(p)`, 3.6 blocks up. The impacts match the poses: the palm lands on tick 6, the clap on
    tick 9, and the seal's rings on ticks 10, 20 and 30.
  - The form gives Resistance III and Strength II (`GREAT_BUFFS`), refreshed every 2 s. Riding anything ends it (`why`
    `"ride"`). Its time is `setting("buddha_time")`. Leaving it any way but death leaves Weakness II and Slowness II
    (`EXHAUST_TICKS`).
  - `python3 preview.py buddha -o b.png` renders the giant: its views, the rise, the walk and the skill poses.
- **Effect models** (family `truepiece_fx`):
  - `truepiece:shockwave` is a ring of 18 plates. Its float property `truepiece:pitch` stands it up: 90 is upright,
    facing the way it is turned, and 0 lies flat. `animation.truepiece.shockwave.burst` spreads it.
    `shockRing(dim, at, size, dir, speed, ticks)` spawns, points and moves one.
  - `truepiece:lotus` has three layers of petals that open over 0.9 s.
  - `python3 preview.py daifx -o fx.png` renders both.
- **Particles:** `truepiece:goldring` (a ring spreading on the ground, reads `size`) and `truepiece:goldshock`
  (streaks along `dx/dy/dz`).
- **Script:**
  - Rolling Shockwave walks a point along the ground (`groundBelow`) and stops at a rise of more than 1.2 blocks.
  - Lotus Meditation (`seated`, `endLotus`) ends on moving 0.8 blocks, on death, on entering a form and on casting any
    other skill (a `castHooks` entry, which keeps that skill's pose).

## The Pika Pika no Mi (`gen_pika.py`, `pika.js`)

- **Every skill casts with a plain use.** The user's rule: "to cast skills we only have to hold the screen not do
  anything else". No sneak or jump combinations and no second arts; aiming is by the look.
- **The light body (Logia):** a `beforeEvents.entityHurt` subscription (entityAttack and projectile damage on players)
  lets a share of blows pass through: 12% + 0.13% per mastery level in human form, 55% in Pure Light, all of them while
  flying as an orb. Skill hits always land: `hurt()` in `core.js` sets `skillMark` (the target's id and the tick) before
  `applyDamage`, and the dodge skips a marked hit.
- **Flying as an orb of light** (`fly`, `steer`, `land`, `FLIGHT`):
  - `pika_mirror` and `light_flight` are held skills, so Pika's power item has a use duration of 600 s (`HOLD` in `gen_items.py`). `itemUse`
    starts the flight; `run` returns `false`, so nothing recharges yet.
  - After `FLIGHT.gesture` ticks the player wears the orb (`truepiece:pika_orb` on the Chest slot, the other slots
    emptied; in Pure Light only the head and chest change) and turns invisible.
  - Every tick eases the velocity toward the look (`applyKnockback`), keeps `FLIGHT.gap` above the ground
    (`gapBelow`), stops climbing under a ceiling and, in Pure Light, rams foes within `FLIGHT.ram` of the orb's centre.
  - `itemStopUse`, `itemReleaseUse` or `itemCompleteUse`, another selected slot or item, the sea, riding, death or
    `FLIGHT.max` end it (`land`): the armour or the form gear goes back on, `noFall` and `safeLanding`, the `pika_land`
    pose, and only then the cooldown (`setCooldown`) and `castHooks`.
  - The player property `orb` cleans up after a rejoin; a `keepForm` hook keeps the sweeper from taking the orb
    mid-flight.
- **Pure Light is worn gear**, built and checked like the Seiryu hybrid: `truepiece:pika_light_head` and
  `truepiece:pika_light_body` on one 512×512 atlas of 64-px tiles (`light_atlas()`).
  - **The look is our own design, not any character's:** a golden body of light, a sculpted glowing face (no glasses,
    no beard), flame-like hair on hair cards, a sun disc turning slowly behind the head (`lt_aureole`, `AUREOLE`, on the
    body), a sash with a sun emblem (`lt_emblem`), swirls on the arms and a straight sword of light in the right hand
    (`sword`, the sun-burst guard `lt_guard`, the blade `lt_blade`). Keep it that way.
  - **Glow:** bones whose names start with `lt_` are drawn a second time, unlit and alpha-blended, by
    `controller.render.truepiece.light_glow`; `controller.render.truepiece.light` hides them on the first pass
    (materials `entity_alphatest` and `entity_alphablend`). The glow bones are read from the geometry (`glow_bones()`),
    so a new glowing part only needs an `lt_` name.
  - In first person `light.head_fp` hides the head and `light.body_fp` the body and legs (the sun disc with it), leaving
    the glowing arms. `light.head` and `light.body` sway the hair cards, the sash flaps, the emblem, the guard, the blade
    and the sun disc.
  - Check with `python3 geo_check.py light`, `python3 preview.py leaks --fruit light` and
    `python3 preview.py hybrid --fruit light`.
- **The orb** (`light_orb()`, `geometry.truepiece.light_orb`) is a chest item: bones `body` → `orb` → `core`, with
  `lt_orb`, `lt_halo` and the spinning sparkles `lt_spin`.
- **Hand and body animations:** every skill has a third-person pose (`<skill>` on `truepiece_form`) and a first-person
  one (`<skill>.fp` on `truepiece_fp`), written by `pika_animations()` in `gen_anims.py`; `act(p, name)` plays both.
  - The first-person hands are posed in view space: `fp_pose(arm, at, to, up)` aims an arm from the shoulder at a
    point in front of the eye (right, up and depth in pixels from it), and `fp_build()` bakes the keys at 20 fps plus
    every key time, as offsets from vanilla's first-person rest (`FP_REST`).
  - Check them with `python3 preview.py fp --fruit pika -o fp.png`: the first-person view of every skill at its key
    moments (`FP_SETS`).
- **Effect models** (family `truepiece_fx`): `truepiece:laser` (float properties `truepiece:pitch` and `truepiece:len`:
  the beam is `len` blocks along the way it faces) and `truepiece:sun` (it grows; scaled by `truepiece:size`).
- **Particles:** `lightbeam` (`dx/dy/dz`, `len`, `size`), `lightburst`, `lightflash` and `lightglint` (`size`),
  `lighttrail` (`dx/dy/dz`, `len`) and `lightpearl` (`dx/dy/dz`, `life`, `speed`, `size`).
- **Script:**
  - The laser stops at the first foe in line (`along()`). Light Kick teleports to the foe in the look cone and kicks 4
    ticks later.
  - The pearls are spaced per target (`once()`, 10 ticks) because of the game's hurt window.
  - Amaterasu's sun flies from above the head to the point under the crosshair (`aimAt()`).
  - Pure Light: `setting("light_time")` with a countdown, Speed II, Strength II and Resistance I refreshed every 2 s,
    no fall damage, and Weakness II and Slowness II for 15 s when it ends by toggle, time or the sea.

## The Gura Gura no Mi (`gen_gura.py`, `gura_art.py`, `gura.js`)

A Paramecia with seven skills and **no transformation**: the fruit has none in the story. Four skills carry Whitebeard's technique
names (Kaishin, Gekishin, Kabutowari, Shima Yurashi); Air Crack, Ground Breaker and World Shatter are our names. The README says so.

- **Effect entities** (family `truepiece_fx`, no AI, no collision; floats `truepiece:size`, `pitch`, `roll`, `span`, int `soil`):
  - `gura_crack`: a pane of cracked air. It grows, hangs for `span` seconds, then its shards fly. 3 blocks of reach at size 1.
  - `gura_sphere`: the quake on a fist. It pops after `span`.
  - `gura_dome`: the shell of a shock (4 blocks at size 1).
  - `gura_ground`: a crater's rings of broken ground. `gura_slab`: a patch of four plates that heave once and sink. Both wear the
    texture of the ground they rise from: `floorOf()` maps the block to one of `QUAKE.soils`. Keep that order the same in both files.
  - `gura_wave`: the tidal wave, 20 blocks wide at size 1, its front at −Z.
- **A slab patch is small on purpose.** Each one is placed on the ground under it, so the rolling land follows hills. A single huge disc
  floated over slopes. Patches never spawn within 3.4 blocks of the caster, or they'd fill the first-person view.
- **No skill changes a block and no real water is placed.**
- **The sphere follows the fist:** `orb()` walks `QUAKE.fists[<pose>]` tick by tick. Re-run `gen_gura.py none` after changing a Gura pose.
- **Timing:** the `hit` ticks in `gura.js` are the moments the poses strike. Change them together.
- **The wave** (`tide()`) steps along the ground, climbs `climb` blocks at most, and breaks on a wall that is there at both 1.4 and 6 blocks up.
  It ends with `crash()` when its caster dies, leaves or changes dimension.
- **Look at every change:** `python3 stage.py -o g.png --only gura_world --view near,pov --cols 4` (also `wide`, `side`),
  `python3 preview.py anims --fruit gura`, `python3 preview.py fp --fruit gura`, then `tests/run.sh test28_gura`.

## The Gear Fifth awakening (`gen_awakening.py`, `gen_sounds.py`, `cinematic.js`, `awakening.js`)

- **What it is:** the first time a player turns on Gear Fifth, a 121 s cutscene plays instead (part one 0–89.5 s, part
  two after `SPLIT`). It follows the shot cuts and beats of a reference edit the user sent (`BEATS`, `DROP`, the cut
  times). Its music is an original score: **never ship the anime's audio or frames.** Reference frames used to check
  the framing stay in the scratchpad.
- **The film is data** (`gen_awakening.py` → `awakening_shots.js`), time-sorted lists: `moves` (teleports), `shots`
  (camera cuts, with an optional eased move `to` over `ease` s, `lin` for linear), `fades`, `titles`, `poses`, `gear`
  (the head's mood, then the coat), `fx`, `shakes` and `sounds` (heard only by other players nearby).
  - Points are `(f, r, h)` in blocks from where the player stood: forward, right, up, facing the yaw `pickYaw` chose.
  - A fourth value adds how far the walker has walked by then (`W(t, p)`), but only when the walk's path is clear
    (`walkable`); otherwise the player marches on the spot (`still`).
- **Culling:** Bedrock may skip drawing an entity whose origin is off screen, so the model must stay near the
  player's real position. The lying poses carry `fwd = LIE_SHIFT` (0.85 blocks) and the player is teleported 0.85
  blocks back while lying; the walk teleports the player to the walker's spot at every cut.
- **The engine (`cinematic.js`):** `playFilm(p, film, hooks)`.
  - Time is `max(ticks, wall clock)`, so the film stays on the music even when the game lags.
  - At most one camera command a tick: a cut, then its eased move on the next tick. Camera spots are ray-checked from
    what they look at and pulled in front of walls.
  - It locks the camera, movement, jumping and mounting, but not sneaking: a fresh sneak after the first second skips.
    It hides the HUD and cancels damage.
  - The score plays with `playSound` (category `ui`, 2D, streamed) after `stopMusic()`. A skip or a death stops it
    with `stopsound`.
  - `release()` undoes everything. A player who dies is released at once (their armour stays in their inventory).
    One who leaves or sits through a `/reload` is released when the script next sees them (the `film` player property
    survives), and `onFilmLost` hooks put their armour back on.
- **Poses** are the player animations `g5_*` from `gen_anims.py` on the controller `truepiece_cine` (overlays such as
  the heartbeat on `truepiece_cine2`). Their heads are written in the entity's frame, so they don't follow the look.
- **Gear:** the head's moods are their own items, `truepiece:nika_sun_sleep`, `_grin` and `_laugh` (one geometry; the
  mood animation shows the sleeping or laughing face plate).
- **`awakening.js`:** `whyNot(p)` (on the ground, out of water, no form, not riding, room in the inventory, a yaw with
  room to lie down behind), `awaken(p, replay)`, and the Logbook's fruit page rows (`menuHooks.extra`: watch again,
  switch off). `fruits.js` asks `castBlocks` before any skill and `keepForm` before taking form pieces away. When it ends,
  Gear Fifth starts without its usual rise (`quietRise`).
- **Switches:** the world setting `cutscenes`, the player property `cine_off`. `awoken_sun` marks it seen.
- **Check every change:** `python3 preview.py cine -o board.png`, then `tests/run.sh` (`test10_awakening` plays the
  whole film in the mock). After changing the timing, re-run `gen_sounds.py` so the music still lands on it.

## Swords (`gen_blades.py`, `swords.js`)

The user's rules: every sword has a grade from One Piece and three skills, and every sword has its own 3D model,
holding position, idle stance, slashes and attack animations. The first is the **Wado Ichimonji**, an Ō Wazamono. The
second is **Gryphon**, a Saijō Ō Wazamono (its grade was never published: the README says it is our choice).

- **Grades** (`GRADES`, finest first in `GRADE_ORDER`): `saijo` Saijō Ō Wazamono, `o` Ō Wazamono, `ryo` Ryō Wazamono,
  `waza` Wazamono. Each is `(name, label, damage, power)`: `damage` is the item's hit (9, 8, 7, 6) and `power`
  multiplies the sword's skills (×1.25, ×1, ×0.85, ×0.7, `swordPower`).
- **A sword** is `SWORDS[sid]` in `gen_blades.py`: `name`, `color`, `grade`, `lore`, `anim` (the prefix of its player
  animations), `icon` (the colours `gen_items.py` paints its pixel-art icon with), `slashes` (one `{len, hit}` per
  combo slash: its length in seconds and the tick its cut lands) and `skills` (`{id: (title, lore)}`, three of them).
    Optional: `idles` (`{gesture: length in ticks}`, four of them) and `look` (`theme`, `crescent` and its scale `k`, the
    presets `hit` and `end`: how its combo looks). A slash may also give its crescent's `roll`.
  - **The model** is built in design space on its own atlas, or sculpted (Gryphon, `gryphon_sculpt.py`). Wado's atlas is `wado_atlas()` (256 px of 64-px tiles, the
    blade painted as one strip along its length at `BLADE_DENS`), `wado_sword()` (blade, habaki, guard, hilt) and
    `wado_saya()`. `sword_geometry(sid)` makes `geometry.truepiece.sword_<sid>`: the bone `item` (bound to the item
    slot), `sword` (gripped at `GRIP_Y`) and `body` → `saya`, the scabbard at the left hip (`SAYA_AT`, `SAYA_TILT`).
    A new sword needs its own builders.
  - **The hold:** the attachable plays `animation.truepiece.sword.<sid>.third` (`THIRD_HOLD`, the trident pole pose)
    or `.first` (`FP_HOLD`, `first_hold(blade, edge)`) on `item`, and `animation.truepiece.sword.saya_hide` hides the
    scabbard in first person and in the off hand.
  - **The drop model** (`drop_geometry(sid)`, `geometry.truepiece.drop_<sid>`) tilts the sword by `DROP_TILT` and
    centres it on `DROP_AT`, so it spins about its middle.
- **Animations** (`ANIMS[sid]`, Wado's `WADO_ANIMS`): `stance` is `(idle, walk, first person)`; every slash and skill
  is `(third-person keys, first-person keys, length)`, keys `(t, ease, pose)`.
  - A third-person pose gives the sword, not the arms: `blade` and `edge` (directions in the player's frame), `ra`
    (`("both", dir)` for two hands, `("dir", dir)` for one), `two` (1 puts the left hand on the hilt, 0 frees it to
    `la`), and `body`, `head`, `waist`, `rightLeg`, `leftLeg` rotations and `drop`. The solver (`solve`, `aim_arm`,
    `both_hands`, `left_on_hilt`, `refine`) turns it into arm rotations that keep the fist on the grip and the left
    hand on the hilt, and `sword_anim()` bakes them at 20 fps (slerped between keys). `sword_animations(..., report)`
    collects how far the solver missed.
  - A first-person pose is `hand` (where the fist sits in view space, pixels from the eye), `blade` and `edge`
    (`sword_fp()`, `fp_hand`). Keep the blade on screen in every frame.
  - The stance (`stance_anim`) blends idle into walk with `q.modified_move_speed` (`STANCE_K`) and breathes; its
    `STANCE_BLEND` zeroes it in first person, swimming, riding, sleeping and gliding.
  - Names: `animation.truepiece.player.<anim>_stance`, `<anim>_slash<n>` and `<skill id>`, each with a `.fp` twin.
    Third-person ones blend `v.is_first_person ? 0.0 : 1.0`, the `.fp` ones the opposite.
  - **Idle gestures** (`<anim>_<gesture>`, the user's rule "custom idle , still postures"): `swords.js` plays one after
    `REST` (100) ticks of standing still (`resting(p)` in `kit.js`), never the same one twice in a row, and goes back to the
    stance when it ends or the player moves.
- **Items:** `truepiece:<sid>` (the grade's damage, `hand_equipped`, the tags `truepiece:sword`, `truepiece:blade`
  and `truepiece:sword_<sid>`, the grade under the name). Using it casts the skill picked in the
  skill menu. Swords are never craftable.
- **`sword_data.js`** (written by `data_js()`): `GRADES`, `GRADE_ORDER`, `SWORDS` (name, title, grade, anim, tag,
  lore, skills, slashes) and `SWORD_SKILLS`.
- **The crescent** `truepiece:slash` (`slash_fx()`, family `truepiece_fx`) is a glowing arc of segments turned along
  its tangent (a dotted arc came from unturned boxes). Float properties `truepiece:size` and `truepiece:roll` (the
  arc's tilt, `ROLL` per combo slash in `swords.js`).
- **Script (`swords.js`):**
  - Holding a sword opens its list in the skill menu, unless the player is in a form. No fruit is needed.
  - Its skills are `MOVES` entries with `sword: sid`, `lv: 0`, no `fruit`, and `own(p)`, which returns why the player
    can't (not carrying the sword). `cast()` asks `own` instead of the fruit, and skips the sea drain and
    `cooldownMods` for them. A sword's own file hands its skills to `forge(skills)` (`gryphon.js`; Wado's are in
    `swords.js`): `cd`, `run`, `info`. Hits use `power` from the grade.
  - Take a target's place before `hurt()`: the blow may have removed it.
  - Every sword hit passes `sword: true` to `hurt()`; `lastHit` and `hitHooks` (`o.sword`) carry it, and sword hits
    and kills give no fruit mastery.
  - **The stance** plays `<anim>_stance` on `truepiece_sword` and `.fp` on `truepiece_sword_fp` (checked every 4
    ticks) while the sword is held. Its `stopExpression` is the sword's tag in the main hand, so
    the client ends it. Players who come within `SIGHT` (96 blocks) later get it sent to them alone (`players`,
    re-checked every 40 ticks), like `keepGiant`. A slash or skill pose pauses it (`act`).
  - **The combo:** `world.afterEvents.playerSwingStart` with `swingSource === "Attack"` swings slash 1, 2, 3… (Wado three, Gryphon four) within
    `COMBO` (20 ticks) of the last, at most one every `GAP` (5) ticks; a swing too soon is queued. The cut lands on the
    slash's `hit` tick (`cut()`): a crescent, and 60% of the grade's damage to everything within 3.1 blocks in a 60°
    cone; the last slash hits 130% within 3.8 blocks in a wider cone, throws foes back and casts `punch`. Vanilla's own
    hit lands too; the 10-tick hurt window keeps the target from taking both in full.
  - Wado's skills: Shishi Sonson (`lion`: a dash of up to 9 blocks along the flat look, cut short by walls (`room`
    rays at three heights), every foe within 1.7 blocks of the path cut 6 ticks later), Sanjūroku Pondo Hō
    (`phoenix`: a flying crescent, 28 blocks, piercing, stopped by walls) and Hiryū Kaen (`blaze`: a leap at tick 3,
    a dive at tick 11, a burning cut within 3.5 blocks on landing, no fall damage).
- **Effects:** cuts and Wado's first two skills use the `blade` theme (white steel and blue); Hiryū Kaen uses `flame`.
- **The Logbook:** the hub's Swords page (`swordsPage`: the grades and every sword), a sword's page (`swordPage`: grade,
  damage, power, skills) and its skills' pages (`swordSkill`). The Guide's
  topic `swords`. Admins: `swordList`/`swordAdmin`, "Give a sword" on a player's page (`handSword`) and
  `/truepiece:givesword <players> <sword>` (enum `truepiece:sword`).
- **Haki** (`gen_haki.py`, `haki_art.py`, `gryphon.js`). The user's words: "haki will be fully vfx and big". Black
  lightning rimmed in crimson, never plain white or blue.
  - **Effect entities** (family `truepiece_fx`, float `truepiece:size`, flip-book textures): `haki_slash` (the crescent),
    `haki_dome`, `haki_wave` (a wall of ink on the ground), `haki_bolt`, `haki_aura` (hidden within 2.4 blocks of the camera,
    so the caster sees), `haki_rend` (the torn ground), `haki_rocks` and `haki_sky` (two halves of a storm that part).
    `haki_data.js` holds their lifetimes and reaches. Only models: skills never change a block.
  - **Particles** in `gen_vfx.py`: `hakiarcs`, `hakicrack`, `hakiring`, `hakiswirl`, `gloom`, `motes`, `pebbles`, and the
    presets `hakihit`, `hakicharge`, `hakiburst`, `hakibolt`, `hakiwake`, `hakiend`.
  - **The crackle on the held blade** is a second geometry on the sword's attachable (`HAKI` in `gen_blades.py`,
    `edge_files()`), blended and unlit.
  - **The red fog** (`truepiece:fog_haki`, tag `truepiece_haki`) must lift on expiry, death, respawn, a change of dimension and
    leaving.
  - Gryphon's skills: Kamusari (a crescent 40 blocks far, a burst where it stops), Haoshoku Haki (20 blocks around; weak
    creatures collapse, bosses and players of the caster's level or higher stand firm) and Heaven Splitter (a cut 34 blocks
    long under a parting sky, with lightning along it). Numbers: `KAMUSARI`, `HAOSHOKU`, `HEAVEN`.
- **A new sword:** an entry at the END of `SWORDS` and `ANIMS`, its builders, its icon colours, its three skills in
  a file of its own (`forge`), its idle gestures, its list in `MENU` (`skill_plan.py`) and three `SHOTS`, a README section with its skill table (test6 checks it and the grade table), and a test like
  `test27_gryphon`. Run `python3 geo_check.py swords`, and look at `python3 stage.py` (every skill) and
  `python3 preview.py swords --sword <id> -o s.png` (all three sheets) before shipping.

## Ships (`gen_ship.py`, `ship_art.py`, `ships.js`)

The user asked for "a designed custom pirate boat with sails and flags and engravings in which 5 players can sit". The
**Copper Narwhal** is our own design (teal hull, copper trim and engravings, a narwhal with a lantern under the bow,
saffron fan sails, its own flag mark). Ships are never copies of the anime's or another add-on's. A ship is a vehicle, so
riding it is fine; transformations are never ridden.

- **The model** is built in pixels with the bow at −Z. `SEATS`, `SINK`, `WATER` (the draught), `BOX` and `HULL` in
  `gen_ship.py` are shared with the entity and the script, so they always agree. A seat's position in the entity is
  `(x / 16, y / 16, −z / 16)`. `lt_*` bones (lanterns, windows) are drawn again unlit, like Pure Light's.
- **The entity** (`truepiece:ship_narwhal`, families `truepiece_ship` and `inanimate`, so skills never target it): no
  gravity, `is_collidable`, a damage sensor that blocks everything, five seats (`min_rider_count` = the seat's index),
  no control component. 1 health, so riding it doesn't draw rows of hearts.
  - Synced floats: `truepiece:run` (sails filled, 0–1), `truepiece:helm` (the wheel, −1 to 1, + is right) and
    `truepiece:open` (unfolded, 0–1). The client eases them in `pre_animation`.
  - Leave out `minecraft:body_rotation_always_follows_head`: the body must follow the facing that `setRotation` turns.
- **Sailing** is all script (`sail()`, every tick while awake, every 5 ticks at rest):
  - The captain is `getRiders()[0]`. `steer()` turns `getMovementVector()` and the look into a wanted speed and turn
    (`SAIL`; `ship_speed` scales it), and eases both.
  - `course()` tries the full move, then sliding along the shore, then only turning. `pilot()` is the judge: no new hull
    point (`kind.hull`, at most 0.95 blocks apart so a single post can't slip through) and no new rider's head
    (`kind.heads`) may touch a solid block, and other ships may not get closer (`crowd()`). **Every move goes through
    it, however small**: an unchecked nudge once let the ship creep ashore.
  - `shift()` applies the move: `clearVelocity()`, `applyImpulse()`, `setRotation()`. When pushes haven't moved the ship
    for `STUCK` ticks it teleports along the same checked course. At rest it holds its mooring (`holdFast`) against
    currents and blasts. `stir` nudges it by 0.004 blocks after it loads or turns on the spot, because a mob's body only
    follows its facing while it moves.
  - The height follows the water's surface (`waterline`, `lineAt`). Without water it settles on the ground.
- **Launching:** `berth()` tries `BERTHS` along the look and needs water under every `hull` and `deck` point, head room,
  a clear line of sight and no other ship. The item is spent only after the entity exists. **Packing up:** `packUp()`
  folds it for `FOLD` ticks, and stops if someone boards.
- **Owners and places:** `tp:owner` and `tp:owner_name` on the ship; the world property `tp:ship_<entity id>` holds the
  owner and the last known place, so `fleet(p)` can list ships that aren't loaded.
- **The captain's hands:** `helm`, `helm_right` and `helm_left` on the controller `truepiece_ship`, sent again to players
  who come near later. A skill or a blow takes them off the wheel for a moment (`rest`).
- **Check:** `python3 geo_check.py ship`, `python3 preview.py ship -o ship.png` and `tests/run.sh test19_ship`.

## Admiral Kizaru (`gen_kizaru.py`, `kizaru.js`)

The first enemy: a boss that spawns in the world and fights with every skill of the Pika Pika no Mi. The look follows
a reference the user sent: a tall man (3 blocks), tan, black slicked-back hair, small round tinted glasses, a thin
mustache and a goatee, a yellow pinstripe double-breasted suit, a teal shirt, a violet tie, white shoes, and a white
coat draped over his shoulders, blue-grey inside, with empty sleeves ending in gold cuffs at hip height. His hands rest
in his pockets. **The coat's writing runs top to bottom: 正 above 義, never side by side** (the user's rule).

- **Model** (`geometry.truepiece.kizaru`, a 512 atlas of 64-px tiles, 152 cubes, `minecraft:scale` 1.3):
  - Bones: `root` → `waist` → `body`, `head`, `rightArm`/`leftArm` → `rFore`/`lFore` (elbow) → `rHand`/`lHand`,
    legs without knees. Names match the player's, so the player's Pika poses play on him unchanged.
  - The stance (`animation.truepiece.kizaru.stance`) bends the elbows into the pockets (`POCKET`) and shrinks the hands
    to 5%. It fades out with `v.cast`, eased from the property `truepiece:cast`, so a pose shows whole.
  - The coat: sloped shoulder pieces on the body (`CAPES`), then `coat` → `coat_low` for the back (`COAT_SLABS`). 正 is
    on the first slab and 義 on the second, so the fold between them never cuts a character. `KANJI` holds their strokes,
    painted on 128-px tiles (`BIG`, twice the coat's detail) by `paint_coat_back`.
    - `coat_r`/`coat_l` and their lower halves (`…2`) lean the sides outward (`WING_TILT`, `LOW_TILT`; outward is +z on
      his right, −z on his left) and carry the back's slanted edges (`GORE`), which close the corners. `wing_*` are the
      side panels, hinged on the back corner (`HINGE`), and the sleeves hang from them.
    - The coat animation swings it with the walk. While he casts it blows back (`BILLOW`) and its sides open (`OPEN`),
      so his arms move freely.
    - `python3 geo_check.py kizaru` poses him 400 ways (standing, on guard, floating, walking, kicking, every gesture and every skill) and fails if an arm,
      a leg or a sleeve pokes through the coat. Run it after touching the coat, his arms or a Pika pose.
  - The face: painted at 64×64 on the skull (`paint_face`), with raised brow ridges, nose, cheeks, mustache, lips and
    chin (`relief`), and the glasses as lens plates with rims. The head has its own pick seed, so changing it doesn't
    move the body's textures.
  - The glow layer, like Pure Light's: `lt_aura_*` shells around every part, `lt_blade` (the sword of light, on
    `rFore`) and `lt_orb`. Two render controllers: `kizaru` hides `lt_*` and everything while he's an orb,
    `kizaru_glow` shows the parts for the property `truepiece:mode` (0 human, 1 Pure Light, 2 orb) and `truepiece:blade`.
  - **Standing still** (`kizaru_idle.py`, `idle_kit.py`): `stand` (at ease), `ready` and `brace` (on guard, the bool property
    `truepiece:alert`, set by `think()`) and `lit` (Pure Light: he floats), each weighted by eased variables.
    - `stance` only holds the pockets. `v.pr` and `v.pl` say how far each hand is in its pocket: it leaves for a skill, on guard (the right
      one), in Pure Light and for the gestures that use it (`out_of_pocket`). `v.hr`/`v.hl` also open that side of the coat.
    - Gestures: `glasses`, `goatee`, `glint`, `yawn`, and `palm` and `ascend` in Pure Light, played by `controller.animation.truepiece.kizaru_idle`.
    - Lean him back from the waist, not the body: the coat hangs from the body and would swing into his legs.
  - The mob kick is `v.attack_time` (the engine sets it for mobs), and `v.is_first_person = 0` in `pre_animation`
    because the player poses read it.
- **Entity:** families `kizaru`, `admiral`, `marine`, `truepiece_boss`, `monster`, `mob`; 600 health, a boss bar
  (`minecraft:boss` needs its `name`, `NAME`, or the bar reads "Unknown"), vanilla melee AI (6 damage) and targeting; no fall, lightning or freezing damage (damage sensor). He despawns when
  nobody is within 64 blocks and he isn't persistent.
- **Spawning** (`spawn_rules/kizaru.json`): like Asa's — `monster` population, surface, brightness 0–15, Easy to Hard,
  weight 1, herd 1, density 1 — in biomes tagged `monster`, not the Nether, the End, oceans or mushroom fields. Its
  `minecraft:spawn_event` fires `truepiece:natural`, which sets the property of that name. The script checks natural
  spawns two ticks later: the world setting `kizaru_spawn` (percent) and no other boss (family `truepiece_boss`) within
  `ALONE` (128) blocks.
  Spawn eggs and `/summon` skip that check.
  - `entitySpawn` also fires when a saved mob loads (cause `Loaded`): those never roll or arrive again. Entity
    properties are saved too, so a new state resets his look (`truepiece:mode`, `cast`, `blade`). The next enemy needs
    both.
- **The script (`kizaru.js`)** casts the players' own skill functions from `pika.js`:
  - Pika's skills aim with `look(p)` and measure with `sizeOf(p)`, which read the map `aims` (entity id →
    `{ dir, size }`, in `kit.js`, so the Seiryu skills read it too; `pika.js` re-exports it). Kizaru sets his aim every
    tick of a cast; players have none and use their view. `beam`, `kick`,
    `jewels`, `flash`, `sword`, `sun`, `act`, `along` and `once` are exported for him.
  - `KIZARU_SKILLS` holds each skill's distance range, cooldown (ticks), cast length and weight; `KIZARU_SETS` the
    human and Pure Light sets. Every 5 ticks `think()` picks a target (the nearest player he sees within `SIGHT`, or
    whoever hurt him in the last 30 s) and a weighted skill that suits the distance, recharged and in line of sight.
  - A cast sets `truepiece:cast`, plants him (Slowness), turns him to the target every tick (`setRotation`) and sets
    his damage: `POW` (0.6) × the difficulty (`DIFF`) × 1.4 in Pure Light. `castAs(k, id, target)` casts one by hand.
  - Pure Light (`glow`, below `LIGHT_AT` 55% health, 40 s, again 60 s after it ends): Speed II and Resistance I.
  - He flies his own way (`takeOff`, `flyTick`, `land`), not with `fly()`, which is for players' items. Yata no Kagami
    lands next to the target; Speed of Light rams through it and lands past it.
  - He can't cast in water, and he never casts in Peaceful.
  - **Who he can hurt** is a filter in `core.js`'s `hitFilters` (`(src, e) => false` blocks a hit): players, tamed
    pets and whoever hurt him, never another admiral. Every skill's `around()` goes through it, so animals and
    villagers near him are safe.
  - **The logia dodge** is a `beforeEvents.entityHurt` on him (melee and projectiles): 35%, 55% in Pure Light, all as an
    orb. Skills always land (`skillMark`).
  - **Level matching:** `mobScales` in `stats.js` (`(attacker, defender scale) => scale`) makes him count as a level
    `BOSS_LEVEL` (50) or as his target's level, whichever is lower, so he hurts players up to level 50 at full
    strength. Mobs that don't add one count as scale 1.
  - **Rewards** (`defeated`): 150 level XP, the `admirals` record, the Pika Pika no Mi and his coat, all through
    `reward()` in `spoils.js` (see What bosses drop). The treasure is his loot table.
    A state outlives its entity by 40 ticks, because the entity can be gone before its death event arrives.
  - He says short lines in his drawl to players within 40 blocks, at most one every 12 s (`SAY`; never quotes from
    the show).
- **The next enemy** can use the same parts: a model whose bones have the player's names, the player's skill functions
  through `aims`, a `hitFilters` entry, a `mobScales` entry, a natural-spawn property, and family `truepiece_boss` (the
  mock gives such entities a head height from their collision box).
- **Check:** `python3 geo_check.py kizaru`, `python3 preview.py kizaru -o k.png`, and `tests/test18_kizaru.mjs` (spawn control, every skill and its
  pose, the aim, Pure Light, the dodge, level matching, difficulty, targets, water, the AI left alone, rewards, the
  Guide and Records pages).

## Kaido of the Beasts (`gen_kaido.py`, `kaido_human.py`, `kaido.js`)

The second enemy: a boss that spawns in the world and fights with every skill of the Uo Uo no Mi, Model: Seiryu, in
three forms. **The user's rule: "Just use the same hybrid and dragon form of kaido you just have ro make human".** So
only the human form is his own sculpt. His hybrid and his dragon are the Seiryu gear players wear, unchanged.

- **The human form** (`kaido_human.py`, sculpted with `tp_sculpt.py` like the Seiryu hybrid, `geometry.truepiece.kaido`,
  a 1024 texture, about 1300 cubes, `minecraft:scale` 1.1): a wild black mane on hair cards (`MANE`, `SIDE_LOCKS`), two
  great horns, a glaring face with a long moustache and beard (`kaido_face.py`), a bare muscled chest, a purple coat with a white fur collar (`PLUME_CARDS`)
  hanging from the shoulders, an orange scale tattoo down one arm (`tattoo`), pale baggy trousers tied with a white rope
  and paper streamers (`shide_paint`), ankle wraps, sandals and a spiked iron club (`club`, `CLUB_LEN`, `CLUB_ROWS`)
  held in the right fist (`GRIP`). Our own design from public descriptions of the character, never copied art.
  - Bones have the player's names (`root` → `waist` → `body`, `head`, `rightArm`/`leftArm` → `rFore`/`lFore` →
    `rHand`/`lHand`, legs), so the player's Seiryu poses play on him unchanged. The club is on `rHand`.
  - **The face** is one height map, `height(x, y)` (brow ridge, eye pockets, bags, cheekbones, nose, lips, chin), which
    `relief()` cuts into boxes. `visage()` paints it as one front view: the step faces sample just inside the next
    box, so the paint runs across the steps. The eye lies in one flat pocket: a step through it smears the iris.
    - The brows (`BROW`), the moustache (`STACHE`) and the loose fringe (`BANGS`) are tufts drawn on hair cards by
      `comb()`, painted on the skin behind them too, so no gap shows from the side. The beard hangs from `BEARD_ROOTS`,
      the hair is swept back from `CREST_ROWS`. The fur collar dips in front (`RUFF_ARC`) so the jaw shows.
    - `OFF` keeps the face's boxes off the collar's and torso's planes (`geo_check.py kaido`).
    - His model sets `g.probe = 0.06`. `Model.cull()` drops the faces it finds buried, testing points `probe` / 15 in
      front of them; the default (0.3) is too coarse for a relief this fine and left holes in the face.
  - Loft phases are in `PHASE`; the left and right ankle wraps and feet have their own, or their faces meet in one plane.
    The club's turned boxes are inset (`cut`) from the shaft's ends, and its widths keep growing past the head (`club_width`).
- **The hybrid and the dragon** (`merged(form)` in `gen_kaido.py`) are the shipped geometries `hybrid_scales` +
  `hybrid_horns` and `dragon_body` + `dragon_head` in one geometry each, with `root` and `waist` added and the gear's
  top bones parented like the player's. The dragon drops the cubes that enclose a player's body (`COVERS`). Their
  textures are the gear's own (`seiryu_hybrid`, `seiryu_dragon`). Re-run `gen_kaido.py` after changing that gear.
- **One entity, three forms:** int property `truepiece:form` (0 human, 1 hybrid, 2 dragon), and the events
  `truepiece:as_human`, `as_hybrid`, `as_dragon`, which swap the component groups (`group(form)`: scale, collision box,
  speed, melee damage `HIT`; the dragon has no gravity and no walking AI). Each form has its render controller, chosen
  by the property, and the animation controller `controller.animation.truepiece.kaido` plays its states (`STATES`).
  - The human form's animations: `build`, `carry` (the club on the shoulder, weighted by `v.hold`), `look`, `smash`
    (the melee swing from `v.attack_time`) and `sway`. The hybrid replays the player's `animation.truepiece.player.hybrid`
    build and the gear's tail and head animations. The dragon replays `dragon_rise`, the gear's `dragon.head`,
    `dragon.roar` (by the bool property `truepiece:jaw`) and `dragon.body`, with the Seiryu `BODY_PRE` in his
    `pre_animation` (`RAGE` is `v.jaw`).
  - Bool `truepiece:cast` fades the carry pose so a skill pose shows whole, like Kizaru's.
  - **Standing still** (`kaido_idle.py`, `idle_kit.py`): `stand` (at ease, the club on the shoulder) and `ready` (the fighting stance) cross over with
    `v.alert`, eased from the bool property `truepiece:alert`, which `think()` sets while he has a target. `brace` holds the fighting
    stance's legs and fades as he walks.
    - A second controller, `controller.animation.truepiece.kaido_idle`, plays one gesture every `EVERY` (12) seconds once he has been
      calm for `WAIT` (5): `v.calm` is no target, no walking, no blow and no skill. It has four gestures as a human and the fruit's
      own as the hybrid (`hy_*`) and the dragon (`dr_*`).
    - `upright(pose)` turns the club hand so the planted club stands straight on the ground.
- **Spawning** works like Kizaru's (`truepiece:natural`, the setting `kaido_spawn`, no other boss within 128 blocks).
- **The script (`kaido.js`)** casts the players' own skill functions from `seiryu.js`:
  - `seiryu.js` exports its skills and `beasts` (entity type → `{ form(e), jaw(e, open) }`). `formNow(p)` asks it for a
    mob's form, so `dragonNow` works on him, and `roar()` opens his jaw through the property instead of swapping a
    worn head. Moves that push the caster go through `leap()` (knockback for players, an impulse for mobs). `aimOut()`
    aims the dragon's breath and blades at `aims[...].at`, and Tatsumaki rises there. Flame Clouds are three cloud
    steps toward his target for a mob (`cloudSteps`). `hybridRise` and `riseFx` are the transformations' effects;
    the player-only giant animations stay off mobs.
  - `KAIDO_SKILLS` (distance range, cooldown, cast length, weight; `free` lets him move while he casts, `lag` slows his
    aim so a breath sweeps, `over` keeps the dragon above the target) and `KAIDO_SETS` per form. The skills' damage is
    `POW` (0.65) × `DIFF` × `FORM_POW` (1, 1.2, 1.35).
  - Forms: the hybrid below `HYBRID_AT` (70%) for good, with Strength I and Speed I; the dragon below `DRAGON_AT` (40%)
    for `DRAGON_TICKS`, again `DRAGON_AGAIN` after it ends, with Resistance II, only with open sky above (`room`).
    A saved dragon loads as the hybrid.
  - **The dragon flies by impulses** (`flyTick`): every tick `clearVelocity()` and `applyImpulse()` ease him toward a
    point on a ring around the target (`FLY.ring`, `FLY.height`), starting from his own bearing so he never cuts over
    the target, or straight above it during the Dragon Twister. He keeps `FLY.hover` over the ground, climbs over
    walls, unsticks himself and turns toward where he flies, or toward his aim while he casts. When it ends
    (`descend`) he falls back to the ground as the hybrid; the damage sensor cancels the fall.
  - The rest is Kizaru's pattern: `targetOf`, `think` every 5 ticks, `castAs`, `hitFilters` (players, tamed pets, his
    foes, never another Kaido), `mobScales` (`KAIDO_LEVEL` 70), rewards (250 level XP, the `emperors` record, the Seiryu fruit and his coat, see What bosses drop) and lines from `SAY` (never quotes from the show).
- **Check:** `python3 geo_check.py kaido`, `python3 preview.py kaido -o k.png`, and `tests/test22_kaido.mjs` (spawning,
  the reused gear, every skill in every form with its pose and damage, both transformations, the dragon's flight and
  landing, targets, damage he ignores, level matching, difficulty, water, Peaceful, creative players, the AI left
  alone through every form, rewards, the Guide and Records pages). The harness applies component groups from events
  and normalises damage-sensor causes (`fire_tick` = `fireTick`).

## What bosses drop (`spoils.js`, `gen_spoils.py`)

The user's rule: "every boss like kaido , kizaru will drop their devil fruits and other things". So every boss, now and
later, drops its Devil Fruit, its coat (or another signature piece to wear) and treasure. `test6_data` fails for any
entity of the family `truepiece_boss` without them.

- **`registerBoss(id, { name, fruit, fruitName, chance, coat, record, xp })`** in the boss's script fills `BOSSES`.
  `reward(id, st, within)` is the one reward function: `st` needs `dim`, `at` and `hitters` (player id → last tick). It
  gives every player who fought in the last `within` ticks the XP and the record, drops the fruit and the coat a little
  apart and tells everyone near. Nobody fought, nothing dropped. `spoilsText(id)` is the Guide's line.
- **The fruit's chance** is a world setting (`kizaru_fruit`, `kaido_fruit`), 100 by default. It used to be 10, and the
  settings page saves every value, so `worldLoad` clears a stored 10 once per world (`tp:spoils_raised`).
- **Treasure** is the loot table, `loot()` in the boss's generator: at least four pools.
- **The coats** (`gen_spoils.py`): `SPOILS` names them, `MAKERS` builds them. Chest slot, 8 armour, no durability,
  enchantable, no powers. The boss's own paint functions colour them, so they match him.
  - Bones: `body` → `shell` → `skirt` → `skirt_r`/`skirt_l` → `wing_r`/`wing_l` (the side panels, which swing open by `OPEN` as the
    skirt lifts), `sleeve_r`/`sleeve_l` on the arms, and `held` on `rightItem`: a small copy of the coat (`replica()`), shown only
    while `c.item_slot` is the main hand. The worn parts hide then.
  - The sleeves of Kaido's coat leave few depths free of coplanar faces: run `python3 geo_check.py spoils` after any change.
- **A new boss:** its fruit, a coat at the END of `SPOILS` with its builder in `MAKERS`, `registerBoss`, its chance in `SETTINGS`
  (default 100), four pools of treasure, `spoilsText` in its Guide topic, and a row in the README's table.
- **Check:** `python3 geo_check.py spoils`, `python3 preview.py spoils -o s.png`, and `tests/test23_spoils.mjs` (the old 10%, the
  drops, picking them up, enchantments).

## Heavy effects (`gen_vfx.py`, `vfx.js`)

The user asked for heavy effects on every skill, "dont copy it make your own", from a reference of a huge burst
(lightning, ground cracks, a vortex, bloom, debris). **They are always on:** "No heavy effects are permanent", so there
is no setting and no switch for them. Never ask for one or add one back.

- **The particles** (`gen_vfx.py`, all `particles_add`, `particles_blend` or `particles_alpha`): `flare`, `rays`, `arcs`
  and `darkarcs` (jagged lightning), `skybolt`, `crack`, `scar` (the crack cooled dark) and `scorch` (a burnt patch),
  `vortex` and `vortexflat`, `blastwave`, `darkwave` and `dustwave` (rings on the ground), `airring` (a ring around the
  path of a punch), `burstring`, `rubble`, `billow` (smoke), `blaze` (flames), `gather` (streaks drawn in), `cinders`,
  `fists`, `rush` (speed lines), `pillar`, `halo` and `spiral`.
  - Every one is tinted by `variable.r/g/b` (the theme's main colour) and `variable.r2/g2/b2` (its deep colour), and
    sized by `variable.size`. Some also read `count`, `life`, `time`, `len`, `height`, `spread`, `speed`, `dx/dy/dz`
    and `spin`.
  - **A billboard's `size` is half its width**, like every Bedrock particle. A ring of radius 3 has size 3.
  - Textures are drawn big and shrunk with `Image.BOX` (LANCZOS rings into dotted lines). The lightning is midpoint
    displacement whose roughness grows level by level (`jag(..., grow)`); one roughness for every level clamps every
    point and draws a straight line.
- **The presets** (`PRESETS`) are lists of layers `(particle, where, size, variables, core)`. `where` is `c` the point,
  `g` the ground under it (skipped with no ground), `b` the ground or else the point, `u` a block above the ground,
  `d` a layer that needs a direction and `p` one repeated along the direction (`n` points over `len`). They are
  `hit`, `punch`, `impact`, `slam`, `cataclysm`, `charge`, `strike`, `beam`, `transform`, `storm`, `fists`, `dust`,
  `sweep`, `roar`, `flash` and `blaze`.
- **Themes** (`THEMES`): `azure`, `storm`, `flame`, `rose`, `earth`, `rubber`, `haki`, `sun`, `gold`, `light`, `blade`, `quake`. `skin` is
  the fists' colour. `dark` themes add the `DARK` twin of a layer (haki's black lightning and dark ring). `calm` themes
  (rubber, blossoms, earth) drop the `CALM` layers, the lightning.
- **Ground layers are stacked** by `LIFT` (scorch, scar, crack, then the rings), so no two lie in the same plane.
- **`vfx(dim, preset, loc, { theme, size, dir, len, ground, depth })`** in `vfx.js`:
  - nothing happens when no player is within 96 blocks;
  - it finds the ground with a ray down from the point (`groundAt`, `depth` 6 blocks); pass `ground` when the script
    already knows it;
  - it sets only the variables in `READS[particle]`: the game ignores the others, and the mock throws on them;
  - one cast shares one `spin`, so the glowing crack and its dark scar line up;
  - it spawns at most 72 emitters a tick; a layer marked `core` always spawns.
- **Who uses what:** Seiryu `azure`, `storm` (thunder) and `flame` (Bolo Breath); Hito `rose` and `earth`; Nika
  `look(p)`: `rubber`, `haki` in Boundman and `sun` in Gear Fifth, with `bulk(p)` for the size; Gatling throws `fists`
  every 4 ticks; Daibutsu `gold`; Pika `light`; Gura `quake` with presets of its own (`quakehit`, `quakepunch`, `quakeslam`…); swords `blade` (Hiryū Kaen `flame`, Gryphon `haki` with presets of its own). Every transformation casts
  `transform`.
- **Check every change:** `python3 vfx_sim.py sheet -o vfx.png` and look at it. `test15_vfx` casts every preset in every
  theme and tests the ground, the air, the themes, the budget and one skill per fruit; `test6_data` checks the presets,
  themes and `READS` against the particle files.

## Level, HP, energy and the HUD (`stats.js`, `hud.js`, `hud_line.js`, `gen_hud.py`)

The user asked for HP, energy and hunger bars "far more improvised than other of our addons", with HP and energy
capped at 1100. The Naruto and JJK packs write their bars as action-bar text; TruePiece draws real bars in JSON UI.

- **The level** (`stats.js`): every player has a level from 1 to 100 (player properties `plv` and `pxp`), separate from
  fruit mastery.
  - `statMax(lv)` is the max HP and energy: 100 at level 1 up to `STAT_CAP` (1100) at level 100. `scaleOf(lv)` is that
    divided by 100.
  - XP comes from `afterEvents.entityHurt` (1 to 5 a hit, 3 on a player, `HIT_XP` a second at most) and `entityDie`
    (3 + a quarter of the max health, at most 50, or 30 for a player, `KILL_XP` a second at most), times
    `setting("level_xp")`. Level L needs `pxpNeeded(L)` = 15 + 5 × L. `addPxp`, `setPlv`, `levelHooks`.
  - HP is the vanilla health on that scale (`hpOf(p)`: health × 5 × scale), so there's no `player.json` and Health
    Boost still counts.
  - Damage: a `beforeEvents.entityHurt` subscription on players multiplies combat damage (a damaging entity, or a
    cause in `COMBAT`) by √(attacker's scale ÷ defender's scale). A mob counts as scale 1. The world's own damage is
    left alone.
- **Energy** (`energyOf`, `drain`, `refill`; saved in the player property `en` every 5 s):
  - `baseCost(m)` is `m.cost`, else a toggle's 80 + `lv`, else 10 + 3 × `cd` + 0.4 × `lv` rounded to 5, at most 150.
    `costOf` multiplies it by `setting("energy_cost")`, and `needOf` caps it at the player's max, so a full bar always
    pays.
  - `castGates` in `fruits.js` holds `(p, move, leaving) => reason or ""`. `cast()` asks them after the cooldown, and
    the stats gate refuses a skill that can't be paid for. Leaving a form is free: `cast()` returns before
    `castHooks`. The stats `castHooks` entry spends the cost.
  - A move with `paid: true` pays for itself. Pika's flights drain `needOf` when the orb forms and `flightDrain(p)`
    every second, and land when the energy runs out.
  - Regeneration every 4 ticks: `regenOf(p)` = (2 + 1.5% of the max) × `energy_regen` a second, doubled out of combat
    (`inCombat`: no hit given or taken and no cast for `COMBAT_TICKS`). None while dead or drained by the sea.
    Respawning refills it.
  - A new skill gets its cost from `baseCost`. Set `cost` on the move to choose it, or `paid: true` if it pays as it
    goes. Its README row needs the Energy column (test6 checks it).
- **The HUD's data channel is the title.** `hud.js` sends `setTitle(line)` with no options: one line of plain ASCII
  that starts with `TAG` (`tphud` and the version letter), then fixed-width fields (`FIELDS` in `gen_hud.py`, exported
  as `HUD` in `hud_layout.js`; `encode` and `decode` in `hud_line.js`), padded with `~`.
  - **No field may start with a digit.** The game reads any piece of text that starts with a digit as a number, and a
    number compared with a quoted string, or joined by `and`, gives nonsense in game (it broke every bar and the skill
    menu on an iPad in 1.19.1). So flags are `y`/`n` (`HUD.off`, `o`, for nothing), the wheel's ring is two letters
    (`step(n)`: `aa`…`jj`, `HUD.steps`), codes are letters, and text fields (`HUD.texts`) start with a `~` that the label
    drops.
  - **A bar's field has a letter for each piece of the bar**: `pixels(kind, n, letter)` lights the left cap, the pieces of
    `BITS` (64, 32, 16… pixels) that add up to the length, the tip and the right cap (`HUD.bars[kind]`). The letter is the
    tint, `o` is dark. `fill()` in `gen_hud.py` is the same sum; keep them equal.
  - The labels' fields (`hpx`, `enx`, `fdx`, `lv`, `mm`, `mq`, `mc`) carry their words ("HP 608/860", "Food 18"), so a bar
    needs one label. **A label's text starts with a letter or is digits only:** the game cuts "20/20" down to "20".
  - Change a field's width or meaning and bump `VERSION` in `gen_hud.py`: the UI ignores lines of another version.
- **The HUD's look** (`hud_art.py`) follows a reference the user sent: a straw hat on a level plaque, a torn Jolly Roger
  on a gold pole, a rope, a scroll, an anchor in the waves, a ship's wheel and thick bars in gold frames. The user's
  words: "make them as original means remake the reference". Everything is drawn by code from scratch. **Never paste
  or trace the reference.**
  - `Layer` is a small relief renderer: `tube`, `ring`, `ball`, `egg`, `plate` and `flat` write a colour, a height and
    a part for each texel, `seams()` outlines where parts meet and `prune()` drops stray texels. Colours come from the
    ramps (`GOLD`, `STEEL`, `STRAW`…) by the surface's angle to `LIGHT`.
  - Shapes are given in GUI pixels on a `W`×`H` canvas (168×63) and drawn at `T` (2) texels a pixel.
  - `TEXT` holds the labels' boxes. The font's glyphs start 0 to 1 px below a label's top (`LINE_TOP` in the preview),
    so leave a pixel above and below.
  - `flag_strip()`, `sea_strip()` and `spin()` are flip-book strips, their frames side by side.
- **The JSON UI** (`truepiece_hud.json`):
  - a `data` control keeps the last marker title in `#preserved_text` (the preserve-title pattern), and every element
    reads its fields from that sibling with `source_control_name: "tp_data"` and `resolve_sibling_scope`. It must be a
    sibling, so every panel that reads the data has its own data control;
  - a field is read with `('%.<w>s' * (#preserved_text - ('%.<k>s' * #preserved_text)))`: `'%.Ns' *` keeps the first
    N bytes and `-` removes every copy of a string. The slices count bytes, so the line must stay ASCII;
  - **what the game follows in a binding**, proven by the user's own iPad screenshots. The generator refuses anything else
    (`simple`), and so does test17. More than these was tried and failed in game: `and`/`or`/`not` between slices, and a
    `#texture` path built in a binding, which stays the magenta missing texture.
    - one slice compared with one letter or code (`eq`, `bit`): `('<slice>' = 'y')`, for `#visible`;
    - a label's text, `((#tp_lead + field) - '~')`. The data control's `#tp_lead` is `§r`, so the bindings stay ASCII;
    - `((#preserved_text - 'x') = #preserved_text)`, true while the text doesn't hold `x` (`HIDDEN`).
  - so every picture has a fixed texture and shows or hides by one question. A bar is a horizontal stack panel of pieces
    (`parts(kind)`, `meter_control`), a white copy per tint coloured by the image's `color`; a hidden piece takes no room,
    so the lit ones close up into one bar. Pulses are `alpha` animations (`pulse_in` and `pulse_out` chained with `next`);
  - the flag, the sea and the spinning wheel are `flip_book` animations: `uv: "@truepiece_hud.flag_wave"`, `uv_size` one
    frame in texels, `frame_step` the frame's width;
  - `elements()` lists the layers: the back 1, trails 2, fills 3–4, glass 5, flag and sea 6, the front (frames, anchor,
    plaque, hat, rope) 7, wheel and shield 8, the XP ring 9, the overlays (`absorb`, `low`, `flash`) 10–11, labels 12.
- **`hud_screen.json`** puts the HUD in the top left corner of `root_panel`, at `SPOT`. `root_panel` already hides
  with the game's own HUD, so the panels have no bindings. The rest makes room for it, only while it shows:
  - `chat_stack` gets gaps on top (`gap`, and `gap_rest` where vanilla has no pocket padding), so the coordinates, the
    day count and the chat start `BELOW` it;
  - nothing touches the boss bar: no file changes `boss_health_panel` (test17 checks it);
  - the vanilla paper doll hides and a copy (`doll`) shows below the HUD;
  - the hearts, hunger and armour are hidden by the script, not the UI: `hearts()` in `hud.js` calls
    `setHudVisibility(HudVisibility.Hide, [Health, Hunger, Armor])` while the bars show and resets the same three when
    they don't. An extra `#visible` binding on their renderers doesn't work, because the game sets its own again. A film
    resets the whole HUD, so its end hides them once more;
  - titles that contain the marker are never drawn (the `hud_title_text/...` entries); other titles still show.
  - The smallest screens are 427×240 (a small window) and about 390×293 (a tablet). The boss bar is 182 px wide at the
    top middle, so on a small window it crosses the HUD's top right. Only the rope and the scroll are there: keep
    numbers and bars out of that corner.
- **Sending** (`hud.js`, every 2 ticks): urgent fields (`URGENT`: HP, energy, the level…) go at once, the others at
  most every `GAP` ticks, and a heartbeat goes every `BEAT` ticks. The HP and energy trails (`trail()`) hold `HOLD`
  ticks after a drop, then catch up `DECAY` steps a pass. When the HUD is off (`hudOn`: the world setting `hud`, the
  player pref `hud`, not spectator; creative keeps it, since skills cost energy there too), it sends one hidden line, then nothing.
  - `filmHooks` in `cinematic.js` hide it when a film starts and bring it back 6 ticks after it ends. Anything new
    that shows a title must pause the HUD the same way, or the HUD's next line replaces the title.
- **The Logbook:** My Stats (`statsPage`, icon `stats`), the level and HP on the hub, cards and Players Online, the
  energy cost on skill pages (`costLine`), the HUD switch in Settings and the Guide topic `stats`. Admins: "Set level"
  on a player's page and `/truepiece:level <players> <level>`.
- **Settings:** `hud`, `energy_cost`, `energy_regen`, `level_xp`. The harness boots with `energy_cost` and `level_xp`
  at 0, so the older tests aren't affected; `test17_stats` turns them on.
- **Check every change:** `python3 gen_hud.py --preview hud.png` (and `--gif hud.gif`), and look at both sheets.

## The skill menu (`skill_menu.js`, `skill_plan.py`, `gen_skills.py`, `gen_hud.py`)

The user's words: "all skills of all fruits and all swords and every skill will have a skill menu instead of skill
glyphs", and with a reference of a list on the right side of the screen: "skill menu like this but make it asthetic and to
change between skills we have to crouch and stand up and to use them just hold screen of touchpad and make it compaitable
across pc , mobile and console". So it is a panel on the HUD, never a full-screen form, and there are no skill items.

- **What opens it:** the held item. `menuOf(p)` gives the list's key: `<fruit>:<form>` for the power item, `<sword>:` for a
  sword outside a form. `MENU` in `skill_plan.py` holds every list (title, subtitle, theme, skills with their mastery);
  at most `SLOTS` (9) rows.
- **Next skill = crouch.** `follow()` watches `isSneaking` every tick and `InputButton.Sneak` as well, because on touch
  the button may be pressed for a single tick. Locked skills are skipped. `s.busy` ignores crouches while riding, in
  orb flight or during a film, and for `LANDED` ticks after. In the air, in water and as the dragon only a short tap
  (`TAP`) counts, because holding crouch sinks. Walk Point's dismount button goes through `pickNext(p)` (`nextHooks`).
- **Use = the game's own use button** (`itemUse`): hold the screen on touch, right-click on PC, the left trigger on a
  controller. `press()` treats uses at most `HELD` ticks apart as one long hold: it casts a skill again once it has
  recharged, but a transformation only on a new press.
- **Words per device:** `deviceOf(p)` reads `inputInfo.lastInputModeUsed` (`t`, `k`, `g`). `HINTS` in `skill_plan.py` are the
  painted keys under the list, `HOW` the chat lines. Never write "hold the screen" for a PC or a controller.
- **Picks** are the player property `picks` (list key → skill id). `pickSkill(p, id)` picks one from the Logbook, which is
  the way to change skills on a ship.
- **Drawing:** `menuFields(p, now)` fills the menu's fields of the HUD line (`FIELDS` in `skill_plan.py`, merged by
  `hud.js`); `CLOSED` is no menu. They are sent even while the bars are off, but not in a film.
  - Each list is one finished picture, `skills/list/<key>`, shown by its code (`mh`), and the lit row another,
    `skills/pick/<id>` (`mp`), so names need no font.
  - The lit row and the hint are moved down by hidden or shown spacers (`mr`, `mn`: the bits of `SPACES`, in rows).
  - `t0`–`t8` are the rows' states (`r`, `l`, `c`, `a`), `c0`–`c8` their seconds, `ms` and `mw` the lit row's. The mastery
    bar `mb` is a bar like the HUD's.
  - Codes are letters: the lists' in `HEADS`, the skills' in `PICKS` (`letters(i)`), written to `skill_data.js` as `head` and
    `picks`. Run `gen_skills.py` and `gen_hud.py` after changing a list.
- **Where it stands:** on touch `DOCK` pixels from the right (`mi` = `t`), clear of the jump button; for a keyboard or a
  controller a spacer (`aside`) pushes it to the edge. `SPOT` leaves room for the potion effect icons on its right. A
  9-row list is as tall as an iPad's screen allows above the sprint button; on a small phone the lower rows lie behind
  the touch buttons.
- **`truepiece:power_<fid>`** is one item per fruit (`syncPower`: exactly one, locked to the inventory, kept on death, back
  within seconds). Eating a fruit puts it in the player's hand two ticks later (`takeInHand` in `fruits.js`: selected if it's
  on the hotbar, moved to the empty selected slot if not), so the menu opens at once. An admin's grant doesn't move it. Upgraded worlds lose their old skill items on the first sync. The old ids still exist as stubs in
  `behavior_pack/items/retired/`, or the game would log every one left in a chest: never delete them.
- **A new skill** needs its place in `MENU`, a shot in `SHOTS` (`skill_shots.py`; it renders the skill's own pose, gear and
  effects) and its name in `MOVES` (`gen_items.py`) or the sword's `skills`. `test6_data` checks that the lists match the
  scripts and that every texture is there.
- **Check every change:** `python3 gen_hud.py --preview hud.png` and look at `hud_skills.png` and `hud_screens.png`, then
  `tests/run.sh test21_skill_menu`.

## Skill poses (`gen_anims.py`, `kit.js`)

The user's rule: "every skill that is used will get its own hand animations, player body animations".

- **Every skill and every transformation plays two animations:** a body pose `<name>` on `truepiece_form`, seen in
  third person, and hands `<name>.fp` on `truepiece_fp`, seen in first person. Walk Point is the exception: the rider
  is invisible and the reindeer has its own poses (`truepiece:act`).
- **Writing them** (`gen_anims.py`):
  - The body poses are keyed in `skill_animations()` with `build()`. Most are `solid` (`-this + value`), so they
    replace the walk swing. The dragon's (`dragon_roar`, `dragon_breath`, `dragon_rake`, `dragon_whirl`) move only the
    clawed arms and legs, add to the giant stance, and use `GIANT_BLEND`.
  - The hands are keyed in `SKILL_FP` (`name: (keys, length[, "hold" | True])`) with the first-person solver
    (`fp_pose`, `fp_build`, the `R_*` arm targets, `both()`, `left()`, `quiver()`, `slowed()`), and built by
    `skill_fp()`. Pika's are in `pika_animations()`, Nika's stretches in the reach code.
  - A 360° spin (Dragon Tail's root) ends on a pre/post keyframe (`unspin()`): `pre` holds 360, `post` drops to 0, so
    the spin doesn't wind back. Put the cut on a baked frame (a multiple of 0.05 s). `preview.py`'s `eval_chan` reads
    pre/post.
  - Held poses (`guard`, `dai_lotus`, `ragna_rise` and their hands) hold on their last frame; `dai_barrage.fp` loops.
- **Which way is sideways (measured on a screenshot of the real game):** in the geometry's
  coordinates an animation's `position` x **adds** to x, it isn't mirrored. The right arm (−x) moves outward with a
  negative x. Rotations are `Rz(−rz)·Ry(ry)·Rx(−rx)`. In first person the camera looks along +z and the right of the
  screen is +x. Until 1.25.0 every sideways offset had the wrong sign, in the generators and in the previews alike, so the
  previews looked right and the game didn't. `test27_gryphon` checks the giants' arms.
- **Playing them:** `pose(p, name)` from `kit.js` plays both; `pose(p, "clear")` clears both. `unpose(p, name)` clears
  only if `name` is still the last pose played on the player, so a held pose that ends (Guard Point, Lotus
  Meditation, Thousand Palms) never cuts a skill cast meanwhile. Nika and Pika use their own `act()`, which also plays
  `<name>.fp`.
- **First-person views stay clear:** the forms hide their body pieces in first person (`dragon.body_fp`,
  `monster.body_fp`, `buddha.body_fp`, `light.body_fp`, Boundman's `bound.first_person`, Gear Fifth's `sun.body_fp`),
  so only the arms show.
- **Check:** `python3 preview.py anims --fruit seiryu|hybrid|dragon|hito|heavy` for the poses, `python3 preview.py fp
  --fruit seiryu|hito|nika|daibutsu|pika` for the hands. `test14_poses` checks that every `pose()`/`act()` name in the
  scripts has both animations, and casts every skill of every fruit.

## Standing poses (`form_idles.py`, `idle_kit.py`, `kit.js`)

The user's rule: "Give every form and npc like kizaru custom still and idle posture". So every form and every NPC, now and later, has its
own standing pose and its own idle gestures (four per form).

- **Worn forms:** `stance(kind, rest, full, length)` breathes between two poses, `gesture(kind, name, length, keys, tremble, spin)` adds a
  gesture. Poses are written whole; `over()` turns a gesture into offsets from the stance, because the game adds the two together.
  - `gen_anims.py` writes `<kind>_stance` and `<kind>_<gesture>`, and `IDLES` in `pose_data.js`. The giants' poses go through `scaled()`,
    the dragon's (`DRAGON_STANCE`, `DRAGON_GESTURES`) through `wyrm()`. Boundman and Gear Fifth keep their older bouncing stances.
  - `spin` is the moment a full turn unwinds.
  - The form's `tick` calls `keepStance(p, "<kind>_stance", offChest(<its chest piece>), "<kind>")`, and its `exit` calls `hush(p, 0)` or
    `pose(p, "clear")`. A form that hovers must be in `AFLOAT` (`kit.js`), or it never counts as standing still.
- **Mobs:** `IK.clock(calm)` in `pre_animation`, `IK.FIRST` in `initialize`, `IK.controller([(condition, names), …])` as an animation controller.
  Their fighting stance hangs on the bool property `truepiece:alert`, which must be reset for a saved mob.
- **Check:** `python3 preview.py idles --fruit <kind> -o i.png` and `tests/run.sh test26_postures`.

## Scripts (`truepiece-addon/behavior_pack/scripts/`)

- **`core.js`:**
  - `task(fn, maxTicks)`: one runner for per-tick work; return `false` to stop. Pass `Infinity` for work that ends only by itself (flying as
    the dragon, whose time limit an admin can switch off).
  - **A skill that runs for a while keeps the dimension it was cast in** and passes it to `around(src, loc, r, dim)`, or stops when the
    caster's dimension changes. `around` alone looks where the caster is now, so a portal used to carry a skill along.
  - An interval of N ticks has no fixed phase: `now % 20 === 0` inside a 4-tick interval may never be true. Write `now % 20 < 4`.
  - `fx()`: particles with a budget of 40 a tick. The heavy effects use `vfx()` from `vfx.js` instead (see Heavy
    effects).
  - `prune(map, stale)`: every minute removes the entries for which `stale(value, now)` is true. Use it for any map keyed by entity ids,
    or a long session fills it up.
  - Settings in world properties (`SETTINGS`, `setting`, `setSetting`).
  - Player storage `pget`/`pset`/`pjson` (`tp:<key>`).
  - `canHit`/`hurt`: every skill hit goes through `hurt`. It skips creative players, the caster's pets and PvP when
    it is off, and scales hits on players by `pvp_mult`.
  - `noFall(p, ticks)` and `safeLanding(p)` (slow falling and no fall damage until the player lands).
- **`fruits.js`:**
  - `registerFruit(def)` with `forms` and `moves`: `name`, `lv`, `cd` and `run(p, ctx)`, or `toggle: "<form>"`,
    or `form: "<form>"`. Optional `onEat(p)`.
  - Each form has `label`, `power`, `exitCooldown`, `enter(p)` (returning `false` cancels), `tick(p, now)` (every 10
    ticks) and `exit(p, why)`. `limit` names the setting that caps its time (`dragon_time`, `monster_time`,
    `gear_time`, `buddha_time`), which the Logbook shows.
  - Hooks other files push into: `powerMods` (`(p) => k`), `cooldownMods` (`(p, move) => k`; not for toggles) and
    `hurtMods` in `core.js` (`(src, e) => k`). `hitFilters` there (`(src, e) => false`) forbid a hit altogether. The Logbook's records listen to `castHooks` (`(p, move)`), `formHooks`
    (`(p, form)`), `eatHooks` (`(p, fid)`), `killHooks` (`(killer, victim)`) and `hitHooks` in `core.js`
    (`(src, e, dmg, dealt)`; `dealt` is capped by the target's health).
  - Mastery 1-100 with XP from hits and kills.
  - `syncPower` keeps the fruit's power item in the inventory; form pieces are locked to their slot. A move with `own(p)`
    instead of a `fruit` is checked by that (see Swords).
  - `cast()` checks the fruit, mastery, sea, form and cooldown. `run` returning `false` skips the cooldown, and a
    number replaces it.
  - The sea drains fruit users. Forms end on death, respawn, rejoin and in the sea.
- **`kit.js`** has what forms share:
  - `wear(p, [[slot, id | null]…])` puts form pieces on and stashes the player's armour, `shed(p, slots, why)` moves
    armour put on mid-form to the inventory, `unwear(p, restore)` takes the pieces off and puts the armour back;
  - `mount(p, typeId, at, setup)`, `mountOf`, `onMount`, `mountAge`, `dismiss` and `mountType(typeId, share)` for
    ridden forms (a sweeper removes mounts nobody rides);
  - `spawnFx`/`killFx` for effect entities, `cone`, `shake`, `grow`, `holdProp`;
  - `pose(p, name)` and `unpose(p, name)` for the skill poses (see Skill poses);
  - `offChest(id)`: the `stopExpression` that ends an animation once that form piece is off the chest;
  - `keepStance(p, name, stop, kind)`: call it from a form's `tick`. It plays a looping stance on `truepiece_stance`, sends it alone to players
    who come near later, and after 5 s of standing still plays one of `IDLES[kind]`'s gestures on `truepiece_idle`. `hush(p, ticks)` clears
    both and keeps them away for that long; `pose()` does it by itself;
  - `giant(p, name, stop, to)` (`to`: players to send it to), `seenBy(p)`, `keepGiant(p, name, stop)` and `forgetGiant(p)` for giant forms (the
    Great Buddha and Monster Point).
- **`seiryu.js`**, **`hito.js`**, **`nika.js`**, **`daibutsu.js`**, **`pika.js`** and **`gura.js`** are the fruits. Write a new fruit as its own
  file with `registerFruit`, import it from `main.js`, and add its items, icons and models to the generators.
  - A fruit needs **at least 5 base skills** and **3 skills per form** plus the form's toggle.
  - Add its README section (the skill tables are checked against the script).
- **Damage timing:** Bedrock ignores a hit that isn't stronger than the last one within 10 ticks. Space repeated hits
  on the same target at least 10 ticks apart.
- **`commands.js`** has the `truepiece:` commands. `/truepiece:fruit` and `/truepiece:logbook` open the Logbook.

## The Logbook (`gen_book.py`, `ui.js`, `menu.js`, `records.js`, `admin.js`)

The player's menu, `truepiece:logbook`. The user's words: "Make the logbook aesthetic". So it isn't the game's grey buttons: it is our own
JSON UI screen, an open leather book with parchment pages, brass corners and a painted picture for every fruit, form, skill, sword, ship and
chapter. Keep every new page in that look.

- **The item:** locked to the inventory and kept on death. `records.js` gives every player one on hotbar slot 9
  (`giveLogbook`) and keeps exactly one (`tidyLogbook`, every 5 s, never on a dead player), unless the world setting
  `logbook` or the player's own pref (`logbook`) is off.
  - Using it opens the hub. Aimed at a player within 8 blocks (`getEntitiesFromViewDirection`), it opens their card.
- **How a form becomes the book:** `ui/server_form.json` wraps the game's `long_form` and `custom_form`. A form whose title starts with the
  codes in `book_plan.py` (`MAGIC`, then the layout: `COVER`, `SPREAD` or `BOARDS`) is drawn by `truepiece_book`. Every other form keeps
  the game's look. If the file loses to another pack, the Logbook opens as plain buttons and still works.
  - After the codes come the parts to leave out (`HIDE`: slips, bar, button, name, crown, which way the page turns), `§r`, and the
    words.
  - Bindings use only the four shapes in `bindings()` (`tests/harness.mjs`): contains, doesn't contain, the first N bytes, the rest.
    See the HUD for what the game doesn't follow. Never compare or show a cut that starts with a digit: put `§r` or a colour before it.
  - A button's icon is its whole picture, given by the script, so no texture path is ever built in a binding.
- **The entries of a page** (`Page` in `ui.js`) are always in this order (`SLOTS`): the plate, Back, four slips, the button, the bar, then
  the rows, padded with blanks to 12. The cover has one per tile (`TILES`).
  - A text is the name, filled up to `NAME` (48) bytes with `§r`, a line break and the note. The screen shows only the note, because the
    name is painted. A screen reader reads both.
  - A row is painted (`page.row(key, note, step)`, `ROWS` in `book_data.js`) or plain, for live data
    (`page.add(name, note, icon, step, turn)`).
- **Colours:** on parchment (the text, the slips, the cover's poster) only §l, §4 (headings, `head()`), §t (names and numbers, `mark()`) and
  §2. On dark wood (row and tile notes) only light ones: §7, §a, §b, §6. The words `Unlocks`, `Recharging` and `Active` in a row's note put
  the padlock, the hourglass and the glow on it (`STATES`).
- **Navigation (`ui.js`):** a step is a function that returns the next step (or a promise of one), or nothing to close.
  - `new Page(plate, text, title)` with `.fact(kind, value)` (at most 4, `CAPTIONS`), `.bar(share, text)`, `.act(kind, step)` (`ACTS`), `.row`,
    `.add` and `.back(step)`. `page.open(p)` shows it and returns the chosen entry's step; `nav(p, start)` runs steps until one returns
    nothing.
  - A page function ends with `return page.open(p)`. An action does its work and returns the page to go back to.
  - Steps marked `"ahead"` or `"behind"` turn the page. Rows and tiles do it by themselves.
  - Sliders and switches are modals: `board(title)`.
  - `show()` retries a busy player (`UserBusy`) for 10 s.
  - `PAGES.hub` lets `admin.js` go back to the hub without importing `menu.js`.
- **Pages (`menu.js`):** the hub, the fruit page (a page per form, with Transform), the Skill Book (a page per skill:
  read it, pick it in the skill menu), Swords (see Swords), Ships (`shipsPage`, `shipPage`), the Encyclopedia, Records, the
  Crew and player cards, the Guide (`TOPICS`, written from the live settings) and the player's Settings.
  - A fruit file adds rows to its fruit page with `menuHooks.extra`: `(p) => [[name, note, icon, act, stay]]`. With `stay`,
    the page opens again after `act`.
- **Records (`records.js`):** counters in the player key `rec` (`records(p)`, `bump`), saved every 5 s, from the
  hooks listed under `fruits.js`. The encyclopedia is the key `dex`: `see(p, fid, 1 | 2)` (seen, eaten). Holding a
  fruit, eating one or opening a user's card fills its page. The Crew hides fruits the viewer hasn't found.
- **Admin (`admin.js`):** `openAdmin(p)` has Players (give a fruit item, grant or swap a power, set the level or mastery,
  `resetCooldowns`, take the fruit, give a sword or a ship), Devil Fruits, Swords, Ships, and `openSettings` (a ModalForm built from
  `SETTINGS`). An admin's card on a player adds "Manage this player".
- **New art comes with new content.** A new fruit, form, skill, sword or ship gets its plate and row by itself, from the models and from its
  shot in `skill_shots.py`. Give a fruit its colours in `FRUIT_THEME` and a sword in `SWORD_THEME` (`book_scenes.py`), then redraw its parts
  and the pictures that show all of them (`plate/fruit plate/swords plate/dex row/swords row/dex tile/`). A new chapter needs its words in `PAGES` or `TOPICS`, its theme
  in `THEME`, a scene in `SCENES`, and a visit in `tests/shelf.mjs`.
- **Look at every change:** `tests/run.sh shelf forms.json` writes every page as the script sends it, then `python3 book_view.py forms.json -o
  out.png --only hub,skill_ready --size 427x240` draws them from the shipped JSON UI, art and page turns (`--t` picks the moment, `--font` the
  smooth font a phone uses, `--touch` hides the scroll bar) and prints every text that doesn't fit. The smallest screens are 427×240 and
  about 390×293.

## Tests and build

- `truepiece-addon/tests/run.sh` runs the mock tests (`tests/mock/`, `tests/harness.mjs`, `tests/test*.mjs`), several at
  a time; `run.sh test18_kizaru` runs one. Each
  fruit has its own test (`test2_moves`/`test3_forms` for Seiryu, `test7_hito` and `test8_monster` for Hito,
  `test9_nika` for Nika, `test10_awakening` for the cutscene, `test12_daibutsu` for Daibutsu, `test13_pika` for Pika, `test28_gura` for Gura); `test5_admin` and `test11_logbook` test the menus, `test29_book` draws every page of the Logbook through the shipped JSON UI (each picture once, every text whole, codes, colours, other add-ons' forms untouched), `test14_poses` the skill poses, `test15_vfx` the heavy effects, `test16_swords` the swords (carrying, the stance and who it's sent to, the combo, every skill, forms, drops, the Logbook pages and the command), `test18_kizaru` Admiral Kizaru, `test22_kaido` Kaido, `test23_spoils` what bosses drop, `test24_edges` what goes wrong between two worlds, in long sessions, with full inventories, swapped powers and players who leave mid-menu, `test27_gryphon` Gryphon and its haki, `test25_idles` the standing poses and gestures of the hybrid and of Kaido, `test26_postures` those of every other form, the reindeer and Kizaru, `test20_camera` the dragon's camera, `test21_skill_menu` the skill menu (every device, taps and holds, locked skills, forms, swords, flying, riding, films, upgraded worlds), `test19_ship` the ship (launching, five riders, steering, shores, posts, bridges, currents, the fallback, packing up, the Logbook and the command) and `test17_stats` the level, energy and HUD (costs, the gate, regeneration, Pika's flights, XP and levelling, damage scaling, the HUD line and when it's sent, the UI files and their textures, the Logbook pages and the command).
- Skills are cast in tests like a player does: `useSkill(p, id)` holds the right item, picks the skill and uses it;
  `pick(p, id)` only picks, `offers(p, id)` says if the open list has it, `crouch(p, ticks)` crouches and stands up,
  `recharge(p, id)` returns how many ticks its last cooldown lasts, and `p._device` sets the device.
- `paint(line, "hud" | "skills")` draws a HUD line through the shipped JSON UI and returns every picture and text that
  shows, with its place. It throws on a binding the game may not follow.
- Menu tests answer forms with `choose(/label/, player)` (the button whose text matches) and `fill(values, player)`
  (a modal's values, or a function of the form), read back with `lastForm(player, /title/)`, and check that every
  button's icon exists with `iconsExist()`. All of them see the words a player reads: `bare(text)` strips the codes, `buttonsOf(form)` leaves
  out a Logbook page's fixed entries, `factsOf(form)` reads its slips and `leaf(form)` draws it through the shipped JSON UI. New vanilla sounds go in the harness's `SOUNDS`; the
  pack's own sounds are read from `sound_definitions.json`. Tests that turn on Gear Fifth for other reasons switch the
  `cutscenes` setting off.
- The mock behaves like the game where mistakes hide:
  - restricted before-events and commands;
  - the clock starts at an odd tick, and an interval's phase depends on when it was registered;
  - a player who left throws on `name` and most other properties;
  - the 10-tick hurt window, simple gravity and ground;
  - unknown sounds, effects, particles (and their variables), entity properties, events and item cooldown categories
    all throw.
- `test6_data.mjs` checks every file's references, the manifests and UUIDs, the README tables, the schema rules
  (no `minecraft:pushable`, no `simulate_waves`, rideable seats as an array, no animation without bones), and that no
  file has comments.
- `./build.sh` writes `dist/TruePiece_v<version>.mcaddon`.

---

# True Jujutsu — `jujutsu-addon/`

A brand-new Jujutsu Kaisen add-on. The user's words: "it will be a whole new addon nothing from jujutsu legacy". Never copy
models, textures, scripts, tools or ids from `jjk-addon/`, and don't change `jjk-addon/` for it. "True Jujutsu" is a
working title (the user hasn't named it); the namespace `jujutsu:` stays if the name changes.

- **Never change its UUIDs:** BP header `9d529644-98b4-4d3e-bd2f-3f14c797db74`, data module
  `3340f41b-b430-4294-9593-7d9d8f524b9e`, script module `9b6ac7d1-401b-4e26-93be-4a7500d924b3`; RP header `aecc9f1f-6e77-4ae8-8c43-188d75a9ab9f`, resources module
  `d550a645-d327-4955-a7c7-c50320830e83`.
- It targets Minecraft 1.26.70 and `@minecraft/server` 2.12.0. The TruePiece notes about that version's schemas and API
  apply.
- **Check new JSON against Mojang's own schemas** before shipping. A content log from the user once showed that the game had
  refused all 14 effect entities, which no mock test could see. The schemas are in `Mojang/bedrock-samples`, in
  `metadata/json_schemas` (`server/entity/<version>/Entity component definitions.json`, `server/item/…`); read them with
  `jsonschema` and never copy them into the repo. Two rules from that log, both now checked by `test_data.py`:
  - from format 1.26.60 a `minecraft:timer`'s `time` is `{"min": …, "max": …}`, never a number or a pair;
  - an animation channel is one value or three. A list with a single expression is refused.
- `entity_alphatest` draws both sides of every face, so a flat plate must show the same picture on both, or two
  plates must stand a little apart.
- The manifests and the Record's Credits page credit Meric (Discord alwaysmeric), like the corner credit. The same general rules apply: no comments, everything visual is generated.

| File (`tools/`) | Makes |
|---|---|
| `sculpt.py` | The kit. `Blob` (a rotated ellipsoid: one muscle), `Model` (bones, boxes, `loft`, `ring`, `ball`, culling, texture packing), colour and noise helpers. Pillow only |
| `gen_mahoraga.py` | Mahoraga's model and texture, then calls the two below. `--anims` skips the model (a second instead of 12) |
| `mahoraga_anims.py` | His animations, `pre_animation` and animation controllers |
| `mahoraga_skills.py` | His skill clips (`CASTS`), the blade of light and its arcs, and `scripts/mahoraga_data.js`. `mahoraga_anims.py` calls it |
| `mahoraga_entity.py` | His behaviour, client entity, render controllers, sounds |
| `gen_effects.py` | The effect models and textures (numpy; about a minute): the blade of light, its arcs, the great wheel, the flying cut and its tear, the pillar, craters, rends, debris and boulders in seven soils. `--planes`, `--solids` or `--entities` runs one part. It calls `effects_entity.py` for their entities |
| `gen_particles.py` | `jujutsu:` particles, their textures, the fogs and `scripts/vfx_data.js` (numpy) |
| `paint.py`, `planes.py` | Not generators: the texture kit (numpy) and the kit for flat glowing planes |
| `molang.py` | Not a generator: a Molang compiler, used by the previews and the tests |
| `stage.py` | Not a generator: plays the real scripts in the mock world and renders what happens (see Skills below) |
| `gen_record.py` | The Jujutsu Record's screen (see The Jujutsu Record below): its art in `textures/ui/jujutsu/`, the prints, the JSON UI and `scripts/record_data.js`. `--screens` writes only the JSON UI and the data (instant), `--art` only the art (10 s), `--prints` only the prints (40 s) |
| `gen_path.py` | The first-join choice (see The two paths below): its art in `textures/ui/jujutsu/path/`, the JSON UI, the awakening poses and `scripts/path_data.js`. `--screens` skips the art, `--only fork,mark` paints by name prefix |
| `path_plan.py`, `path_ui.py`, `path_art.py`, `path_poses.py` | Not generators: the choice's measures and codes, its JSON UI, its painting, and the poses (`path_poses.py --preview out.png`) |
| `gen_hud.py` | The bars, the hotbar and the credit (see The HUD below): `ui/jujutsu_hud.json`, `ui/hud_screen.json`, `textures/ui/jujutsu/hud/`, the hotbar's, experience bar's, air bubbles' and mount's own textures in `textures/ui/`, and `scripts/hud_data.js`. `--screens` writes only the UI and the data |
| `gen_inventory.py` | The main inventory's look: `ui/jujutsu_inventory.json`, `ui/inventory_screen.json`, `ui/inventory_screen_pocket.json` and `textures/ui/jujutsu/inventory/`. `--screens` writes only the UI |
| `hud_plan.py`, `hud_ui.py`, `hud_art.py` | Not generators: the bars' measures and data line, their JSON UI, their painting |
| `screen_view.py`, `hud_view.py`, `container_view.py` | Not generators: a JSON UI renderer and its two commands, for the HUD and for the inventory screens (see The HUD below) |
| `gen_book.py` | The Record as an item: the 3D book held in hand (model, texture, attachable, animations), its icon and `items/record.json`. `--preview out.png` renders it in both hands' views |
| `record_plan.py`, `record_ui.py`, `record_art.py`, `record_plates.py`, `record_fonts.py` | Not generators: the Record's measures and codes, its JSON UI, its painting, its prints and its lettering (`fonts/`, both under the SIL Open Font License) |
| `record_view.py` | Not a generator: draws the shipped JSON UI (see below) |
| `gen_limitless.py` | Everything of the Limitless technique (see Clans and techniques below): the orbs, the Infinity shell, the dark sphere others see around a domain, their textures and entities, the skill items, their icons, the player's poses and `scripts/limitless_data.js`. `--entities` skips the models and textures |
| `gen_void.py` | The inside of Unlimited Void: the sky and its reflection, the black hole, the entity `jujutsu:void_sky`. `--only sky,floor,hole,entity` runs parts (the sky takes 20 s). `void_art.py` paints them |
| `gen_film.py` | The Unlimited Void film's set (see The Unlimited Void film below): the giant eye, the star tunnel, the panes of knowledge and `scripts/film_data.js`. `--only paint,models,entity,data` runs parts |
| `gen_score.py` | The film's original score, synthesised with numpy on the same beats (needs ffmpeg with libvorbis): `sounds/jujutsu/unlimited_void.ogg`. `--wav out.wav` writes a WAV to listen to |
| `film_plan.py`, `film_art.py`, `film_poses.py` | Not generators: the film's plan (beats, shots, fades, captions, sets, poses), its painting and its poses |
| `limitless_plan.py`, `limitless_entity.py`, `limitless_poses.py`, `limitless_art.py`, `limitless_items.py` | Not generators: the skills' names, prices and timings, the effect entities, the poses (`--preview out.png`), the painted icons, the items and the empty-hand attachables |
| `gen_wheel.py` | Mahoraga's Wheel (`jujutsu:divine_wheel`): the 3D model, its hold, icon, item, the player's poses (`animation.jujutsu.player.*`) and `scripts/wheel_data.js`. `--preview out.png` |
| `gen_drops.py` | The 3D drops: `jujutsu:drop` (both packs), a ground model per kind made from its held model, the glowing seal and `scripts/drop_data.js`. Run it after the items' own generators. `--preview out.png` |
| `gen_pack.py` | Pack icons, `item_texture.json`, the lang file (needs numpy: it renders him with `view.py`). Items in `gen_drops.KINDS` get their icon and name by themselves |
| `view.py`, `preview.py`, `check.py` | Not generators (numpy): the renderer and Molang sampler, the preview sheets, the z-fighting check |

## Sculpting (`sculpt.py`)

- A body part is a list of `Blob`s. `g.loft(bone, blobs, lo, hi, paint, step, cost, most)` slices them into slabs and
  fits a few boxes to each slab. Smaller `step` and `cost` mean more boxes.
- **The paint is a function of the 3D point**, `paint(p, face, a, b)`, returning a colour or `None` for transparent.
  `toon(blobs, palette)` shades by the nearest blob's normal and draws an ink line where two blobs meet, so shading runs
  across box edges without seams.
- `Model(tall=…, neck=…)` stretches everything below the neck, so proportions change in one place.
- Two lofts on one bone that overlap need a `phase` (0.03 to 0.06), or their faces share a plane.
- Keep a boss under about 4,500 faces: phones draw it too.

## Mahoraga

- The look follows the user's reference: white cel-shaded muscle, an eyeless ridged head with two pairs of feathered bone
  wings, bared teeth, a tail from the back of the skull, the gold wheel lying flat above him, the ring chain mark on his
  chest, a sash with a dark buckle, dark green balloon trousers, black rings on wrists and ankles, and the blade growing
  from his bandaged right forearm.
- Bones use the player's names, with elbows, knees, fingers and a jaw below them. `wheel` → `wheelTilt` → `wheelSpin`
  hangs from the body.
- **Clips are solved, not only keyed:** `solve()` puts the soles flat on the ground, keeps the wheel level above the head
  and stops the tail from cutting through him, for every frame. Key poses are offsets from the stance.
- The attack cycle follows vanilla's `minecraft:behavior.delayed_attack`, seen on the client as
  `q.is_delayed_attacking`. The hit lands 0.5 s in (`attack_duration` × `hit_delay_pct`), and so must a clip's strike.
- The wheel shows the int property `jujutsu:turn` (0 to 7, a notch each). The script turns it (`notch()`); the client
  takes the shortest way round (`math.min_angle`), so 7 → 0 turns onward.
- Sounds are our own definitions over vanilla's sound files, pitched down.

## Skills

The user asked for "his own high quality, massive vfx skills". They are `extermination`, `severance`, `whirl`, `descent`,
`uproot` and `judgement`, plus `adapt`; titles and numbers are in `SKILLS` (`mahoraga_skills.js`) and the README table,
which `test_data.py` checks.

- **How a cast works:** the script sets the int property `jujutsu:cast` (the clip's place in `CASTS` plus 1) and fires
  `jujutsu:cast_start`, which swaps the group `jujutsu:free` (walking, melee) for `jujutsu:casting` (he stands). The
  client plays the clip from an animation controller on that property. `finish()` undoes both. Entity groups are saved, so
  `know()` also ends any cast left over when he loads.
- **Timing comes from the clips.** `mahoraga_skills.py` writes `mahoraga_data.js` from the solved animation: each clip's
  length in ticks, where the blade's root and tip are at every tick, the rock's release and the judgement's notches. Effects
  use these (`blade(c, t, k)`), so they follow his body. Change a clip and re-run `gen_mahoraga.py --anims`.
- **Layers on his body:** the blade of light (`mahoraga_saber`), its arc (`mahoraga_sweep`) and the held boulder are extra
  geometries on his client entity, each with its own render controller, following his bones by name. The arc is one plane;
  `arcs()` solves its place, tilt and size from the path of the blade's tip. `SABER` and `SWEEPS` hold when they show and
  their tone.
- **Effect entities** (family `jujutsu_fx`, no AI, no collision, they remove themselves): `wheel`, `rift` (the flying cut),
  `tear`, `pillar`, `wave` (rings and domes), `crater`, `rend`, `debris` and `boulder`. `model()` in `vfx.js` spawns one, sets its
  properties and removes it after `life` ticks. Broken ground is only a model: skills never change anyone's blocks.
- **Soil:** `soil(block)` in `core.js` maps the ground to one of the seven soils in `SOILS` (`mahoraga_entity.py`). Keep
  their order the same in both.
- **Particles:** `fx(dim, id, at, colour, variables, core)` in `vfx.js` spawns at most 64 emitters a tick, none where nobody is
  within 96 blocks, and passes only the variables in `READS`.
- **Compound effects** (`mahoraga_vfx.js`): `quake`, `burst`, `strike`, `ignite`, `aura`, `rend`, `trail`, `blow`, `fall` and others. Tones are `holy`
  (teal), `gilt` (gold) and `void` (black and blue). On water they raise spray and open no ground.
- **Fog** goes through `fog(p, name, secs)`, which `tidyFog()` ends. It must lift on the cast's end, his death, his
  unloading, a respawn, a change of dimension and a world load. Keep `fog_end` above 30, or he disappears in it.
- **Who he hits** (`hostile`): survival and adventure players, tamed pets and whoever hurt him in the last 30 s.
- **Adaptation** (`learn`): damage is sorted into `KINDS` by its cause. `NEEDED` (90) of one kind makes him cast `adapt`,
  which raises that kind's step in `RESIST` and lowers the others' by one. It is saved in the dynamic property `adapt`.
- `/scriptevent jujutsu:skill <name>` makes the nearest one cast.
- **A new skill:** a clip in `mahoraga_skills.py` (add it at the end of `CASTS`, and raise the range of `jujutsu:cast`), an
  entry in `SKILLS`, a README row, cameras in `VIEWS` (`stage.py`) and numbers in `test_mahoraga.mjs` (`NEAR`, `LEAST`).
- **Look at every change:** `python3 stage.py -o out.png --only whirl` renders a skill from the shipped files: the script's
  real spawns, the particles, his clip, the fog. `--view pov` is what a player in the fight sees, `--ticks 12,20` picks
  moments and a `.gif` name with `--gif` animates it.

## Everything is 3D: items, drops and the wheel

The user's words: "Everything will be 3d even the drops". So no spawn eggs (they are always flat) and no flat items on the
ground.

- **Drops:** the game draws a dropped item flat, so `drops.js` swaps every `minecraft:item` holding one of ours for a
  `jujutsu:drop` with the real `ItemStack` inside (its one-slot inventory, with the id and amount as a fallback).
  `lay(dim, at, stack)` puts one down. Players take it by walking into it; it lasts ten minutes of loaded time.
  - `KINDS` in `gen_drops.py` lists them. The int property `jujutsu:kind` is the place in that list and is saved in worlds, so
    **add new kinds at the end**. An entry needs the held model's name, where its middle is, and its size and tilt on the ground.
- **Mahoraga's Wheel** replaces the summoning egg. `wheel.js` holds the arm up while it's held (`wheel_hold`, sent again to
  players who come near) and runs the calling: `call(p, paid)` returns why it can't, or nothing. The Record's operator page
  uses it too. `LEAVES` and `STRIKES` (`gen_wheel.py`) tie the script to the pose. `still(boss, ticks)` in `mahoraga.js` gives
  the caller a moment. His loot table leaves one wheel.
- **The Record can't be dropped** (the user's rule). `book.js` locks every copy it finds, takes a book off the ground at
  once and puts it back in its slot, and the item isn't in the creative menu. So it has no ground model.
- See the calling and a drop with `python3 stage.py -o out.png --only calling` (`--view pov` is what the caller sees) and
  `--only treasure`.

## The Jujutsu Record (呪術録)

The user's words: "Make a menu and name it Jujutsu Record … it should be far more improvised, asthetic from the previous one".
So it isn't the game's grey buttons: it is our own JSON UI screen, a lacquered book with washi pages. Keep every new page in
that look.

- **How a form becomes the book:** `ui/server_form.json` replaces only `main_screen_content`. A form whose title starts with
  `MAGIC` (`§c§e`) is drawn by `jujutsu_record.screen`; every other form keeps the game's `long_form`. If the file loses to
  another pack, the Record still opens as plain buttons.
- **The title says what to draw**, in colour codes: `MAGIC`, one code for the layout (`LAYOUTS`: cover, print, still,
  portrait, stamp), two for the heading (`HEADS`), two for the picture (`PLATES`, `STILLS`, `SEALS`), then `FRESH` (the
  opening flash) or `STAY` (no page turn), `§r` and the words a screen reader gets. The UI cuts them out by bytes
  (`cut()`), so a code must stay two characters.
- **A button or line's text starts with its zone** (`ZONES`): `tab`, `here`, `back`, `hero`, `tile1`–`3`, `card`, `act`,
  `seal1`–`3`, `fact` (the left page), `row`. Card names are padded to `NAMED` bytes and line names to `VALUE` with `§r`,
  so the UI can split them. Buttons always come before labels.
- **Icons with derived art:** a chapter's icon `icon_<id>` also needs `_tab`, `_here` and `_tile` (or `_wide` for the hero).
- **Labels don't grow by themselves.** Text that is too long for its box is cut, so keep names and notes short;
  `test_screen.py` finds the ones that don't fit.
- **Scripts:** `leaf.js` builds and shows a page (`Leaf`: `card`, `act`, `fact`, `row`, `put`, `back`, `open`; `follow` runs
  steps). `record.js` has the pages (`PAGES`), the item and the `/jujutsu:record` command. `deeds.js` keeps each player's
  numbers and the seals (player property `deeds`). `rules.js` holds the world's rules (`RULES`, world properties
  `rule_<key>`) and each player's choices (`PREFS`, `pref_<key>`). `book.js` gives everyone one book.
- `mahoraga.js` tells the rest of the pack what happens through `hooks` (`cast`, `struck`, `over`, `learn`), and `closest(p)`
  and `everyone()` find him. Use those for anything new that follows his fights.
- The Record's numbers for his skills are in `SKILL_PAGES` (`record.js`). Change them with the skill and the README.
- **Adding a page:** its heading in `HEADS` (add it at the end), a picture (`STILLS` or `PLATES`), the page in `PAGES`, a line in
  `shelf.mjs`, then `gen_record.py`. A new seal goes at the end of `SEALS` in `record_plan.py`, with its deed in `deeds.js`.
- **Look at every change:** `tests/stage.sh <dir>`, then in that folder
  `JJ_ROOT=<repo>/jujutsu-addon node shelf.mjs forms.json` writes every page as the script sends it, and
  `python3 record_view.py forms.json -o out.png --only contents,seals --size 427x240` draws them from the shipped JSON
  UI, art and animations (`--t` picks the moment). The smallest screens are 427×240 and about 390×293.

## The two paths (`paths.js`, `awaken.js`, `traits.js`, `gen_path.py`)

The user's words: "when someone joins at the first time he will get a selection of if he wants to be a curse or a sorcerer and
this will be fully asthetic and improvised it will have good icons and all". So it is a full-screen painting of its own, never
grey buttons and never a page of the Record.

- **The screen** is a second custom form, namespace `jujutsu_path`, drawn when the title starts with `MAGIC` (`§c§d§e`) and a
  layout code (`fork`, `sorcerer`, `curse`). `gen_record.py` writes `server_form.json` and `_ui_defs.json` for both screens
  (`U.host(path=…)`). Another custom screen joins them there with a magic of its own.
  - A code inside a text must never equal the zone code before it: `-` removes every copy of a string (trait codes are 11 to
    16 for that reason).
- **`traits.js`** knows who is what. `pathOf(e)` is `"sorcerer"`, `"curse"` or `undefined` (also while the rule `path` is off);
  `chosen(p)` ignores the rule. Player properties: `path` and `path_day`. The gifts' numbers and their texts (`GIFTS`) are there
  together; the README table repeats them. It imports nothing that imports it, so any script may use it.
- **`paths.js`** asks: `begin(p)` opens the choice for anyone without a path, `again(p)` lets someone choose anew. Closing it brings
  it back after 6 s, three times, then every minute. `spare(p, ticks)` shelters a player who is choosing or awakening.
- **`awaken.js`** plays the awakening (`awaken(p, path, then)`): the pose, the light, and the camera when there's room (`stage()`).
  Everything it takes (camera, input, HUD, fog) comes back in `release()`, also after leaving the game halfway (player property
  `film`). `LOOKS` holds each path's colours, sounds and pose.
  - At most one camera command a tick: a cut, then its glide on the next tick. The mock fails on two.
  - `oath_sorcerer` and `oath_curse` are the calligraphy particles, uncovered from top to bottom.
- **A new gift:** its key in `TRAITS` in `path_plan.py` (`codes()` in `gen_path.py` numbers them), its icon in `path_art.py`, its text and effect in `traits.js`,
  the README row and a check in `test_paths.mjs`.
- **See it:** `python3 stage.py -o out.png --only sorcerer,curse` (through the awakening's own camera; `--view pov` is a
  bystander), and the pages `fork`, `become_sorcerer`, `become_curse` from `shelf.mjs` with `record_view.py`.

## Clans and techniques (`clans.js`, `arts.js`, `limitless.js`, `gen_limitless.py`)

The user's words: "Now make Gojo clan and Limitless Technique". A sorcerer is born into a clan (`CLANS` in `clans.js`), and a clan has one
technique. The first is the Gojo clan with Limitless. Until there are others, every sorcerer is a Gojo.

- **`clans.js`**: `birth(p, clan)`, `disown(p, forGood)`, `clanOf`, `craftOf` (the technique), `eyesOf` / `seeWith` (the Six Eyes), `thrift(p)`
  (what a skill's price is multiplied by). Player properties: `clan` (`"none"` = taken away, don't roll again), `clan_day`, `eyes`. A sorcerer
  without a clan is born 60 ticks after they're free (not choosing, awakening or dead). The numbers of the Six Eyes are `EYES` in
  `limitless_plan.py`. Mahoraga's defeat opens them (`wins` in `deeds.js`).
- **`arts.js` is the core every technique uses.** `teach(technique, { id: { title, note, cost, cool, run, … } })` registers skills. It gives
  the items (`kit(p)`: one each, locked to the inventory, kept on death, swept every 20 ticks), casts on `itemUse` (`cast(p, id)` returns why
  not), takes the price (`price`, `free`), starts the cooldown and holds the burn-out (`burnOut`).
  - The user's rule stands: a skill needs one plain use, nothing else. Aim by the look.
  - For skills: `prey(p, e)` says who may be hit, `around` / `along` find them, `wound` hurts (players take `AGAINST`, 40%), `drag` and
    `shove` move them, `holdStill` / `letGo` freeze them, `root` slows the caster, `pose(p, name)` plays the body and the `.fp` hands.
    Check `e.isValid` after every `wound`: the blow may have killed them.
  - `quits` holds what to end when a caster dies, leaves, loses the technique or freezes.
- **Shields:** `shields` in `core.js` are asked before any damage to a player (`(ev) => true` when they stopped it). `marked(e)` names the skill
  that is hitting right now, so Infinity knows what cuts through it (`CUTS`). The user's rule: "infinity is unlimited and nothing can bypass it only a certain few things can".
  So it has no upkeep, no price per blow and no breaking, and it stops every cause of damage. Only `CUTS` (a domain, `severance`), Mahoraga's
  `strain` share and `PASSES` (starving, `/kill`, the void) get through. `moors` in `arts.js` are asked before `drag` and `shove`, so skills can't move
  someone behind Infinity. A new skill gets past it only if the user says so.
- **Mahoraga** treats them as the kinds `sorcery` and `infinity`: `strain(boss, kind, amount, p)` counts what he learns and returns how much gets
  through, `hold(boss, ticks)` freezes him, `knows(boss, kind)` is his step.
- **Effects** are in `limitless_vfx.js`. Nothing bright may appear right at the caster's eyes: put flashes at least 3 blocks ahead along the look.
  A tail's size follows the distance already flown (`TAIL`), or it reaches behind the caster.
- **The domain** (`unlimitedVoid`): `domainAt(dim, at)` finds one. Its fog (`dusk`) starts with the sphere and must lift for everyone who leaves,
  dies, changes dimension or when it closes. A second domain can't open within `APART` (120) blocks.
  - The user's rule: "the domain will be unlimited and none of the person can escape until the domain closes or they die". So it has no wall to
    find and nothing breaks it, Mahoraga included. Never add a way out.
  - **Where it really is** (`beyond.js`): everyone caught is lifted straight up, same x and z, into empty sky (`heaven()`: the highest free
    layer; in the Nether the bedrock roof, since nothing can be built above y 127), so no loading screen shows. They stand on `minecraft:barrier`
    tiles laid while the hand sign is made, under a barrier ceiling that keeps the rain out, lit by light blocks. More tiles are laid
    wherever the master walks (`widen()`), and past `LIMIT` blocks the master is folded back toward the middle.
  - Each one's way home is the entity property `home`, and the laid tiles are the world property `beyond`. Both outlive a crash: `leave()` runs on
    rejoining, on loading and on a world load, and the tiles are cleared as soon as their chunks load. Only air is ever replaced, and only our
    own blocks are taken away.
  - What they see is `jujutsu:void_sky` (`gen_void.py`): one opaque sphere of radius 48 around the master's eyes, so the horizon is level with them.
    It follows the master, but never further than `FOLLOW` from the middle, or the captives would end up outside it. Its property `jujutsu:yaw` turns
    the black hole to where the master looked. Set it after `model()`, which takes `yaw` as the entity's rotation. `jujutsu:tone` 1 adds
    the star floor that covers the bedrock.
  - `jujutsu:void_dome` is only what bystanders see on the ground.
- **Skill items** are icons in the hotbar and an empty hand: their attachable has no cubes, and the overridden first-person controller shows the arm
  for items tagged `jujutsu:skill` (`HAND` in `limitless_items.py`). They aren't in the creative menu and have no ground model.
- **A new clan and technique:**
  1. a plan, entities, poses, icons and items in tools like Limitless's, its data file, and a birth in `LOOKS` (`awaken.js`) with its calligraphy;
  2. `<technique>.js` with `teach(...)`, imported in `main.js`, and the clan in `CLANS` with a weight;
  3. in the Record: `HEADS`, `PLATES` and `STILLS` at the ends of their lists, a print per skill (`PLATES` in `record_plates.py`), `ART_PAGES`, the
     guide's topic `clans`, and `shelf.mjs`;
  4. scenes in `tests/trace.mjs`, cameras in `stage.py` (`--view pov` is through the caster's eyes, with their hands), the README's table (checked by
     `test_data.py`) and a test like `test_limitless.mjs`.

## The Unlimited Void film (`film_plan.py`, `void_film.js`, `film.js`, `gen_film.py`, `gen_score.py`)

The user asked for "a full unlimited void cutscene … with original music". It is 28.8 s long. **Never ship the anime's audio or frames:**
the score is our own, and no credit line would change that.

- **The plan is `film_plan.py`.** One bar is 2.4 s. `AT` names the cues in seconds, `SHOTS` are `(t, "cut" | ease, frame, camera, look)`, `FADES`
  the fades, `CODES` what the HUD shows (black bars, captions, the hint), `SETS` which set pieces stand when, `POSES` the master's. The score
  (`gen_score.py`), the set and the script all read it, so after moving a beat run `gen_film.py --only data` and `gen_score.py`.
  - Shots before the lift are measured from the master on the ground, the others from the master in the void (`sky`) or from a set piece
    (`PLACES`: `eye`, `tunnel`). Both set pieces must stay inside the void sky's sphere (radius 48), or it cuts through them. The tunnel is
    drawn at half its size for that (`HALF` in `gen_film.py`).
- **`film.js` is the lock every film uses** (the awakening too): `seize(p, { yaw, code, sneak })`, `release(p)`, `watching(p)`, `show(p, code)`,
  `stage(p, crowd)` (is there room for a camera?) and `clearView`. `release` gives back the camera, input, HUD and fog, also after leaving halfway.
- **`void_film.js`** plays it: `premiere({ p, viewers, valid, rise, settle, over, … })`. `limitless.js` calls it from `unfold`, lifts everyone at
  `rise` and starts the domain's 8 seconds at `over`.
  - The film's time is the ticks, pulled gently toward the wall clock so the pictures stay on the music when the game lags.
  - Nothing bright right in front of the eyes but the two small flares, and at most one camera command a tick.
  - **Sneak skips it:** the master's ends it for everyone, a captive's only their own view. No damage is done while it plays.
  - Captives stand on an arc 8.5 blocks ahead of the master (`arrange`), so the cameras find them where the plan expects.
  - Off switches: the player's choice `film` ("Cutscenes") and the world's rule `film`. Without room, in water or riding, the domain opens the
    short way. The mock world starts with the rule off; `boot({ film: true })` turns it on.
- The black bars and captions are the HUD's own panel (`film` in `hud_ui.py`, the line's field `film`, `Q.FILM`). They sit under the credit, never
  over it.
- **Look at every change:** `python3 stage.py -o out.png --only void_film --view cam --cols 3 --size 560x315 --ticks 20,76,120,240,322` renders the
  film through its own camera, from the real script. `python3 hud_view.py <pack> -o out.png --only film,skip` shows the captions.

## The HUD, cursed energy and the inventory (`hud.js`, `energy.js`, `gen_hud.py`, `gen_inventory.py`)

The user's rules, in their words: "Make customized asthetic hud and ui like ui on inventory and all hp bars , cursed energy bars and all",
"only the hotbar and the main inventory and the bars and all", "Because we have bars hearts should nor be shown and hunger should not be
shown and dont modify boss bars". So:

- **Only** the bars, the hotbar row and the main inventory are ours. Chests, furnaces and every other screen stay vanilla (the crafting
  table shares the inventory's screens, so it changes with them).
- The vanilla hearts, hunger and armour rows are always off (`GONE` in `hud_ui.py`), in every layout. There is no switch.
- Nothing may touch the boss bar: not its look, its place or its layer. It is 182 px wide at the top middle, so on a 427 px screen our bars
  must end before x 122 (`test_hud.py` checks it).
- **The credit** "This fan made addon belongs to Meric / discord - alwaysmeric" (`Q.LINES`) sits in the top right corner. It is one painted
  texture with no bindings, so it shows even if the scripts fail. Never remove it, hide it or give it a switch.

How it works:

- **The bars read one line of text.** `hud.js` sends it with `setTitle(line)`: `jjhud`, then the fixed-width fields of `FIELDS` in
  `hud_plan.py` (numbers padded with zeros, words with `~`). Change a field and raise `VERSION`. `hud_title_text` never draws such a line.
- **A fill is an animated strip with a dark cover on top:** `cover/00` to `cover/99` hide what's missing, first pale at the value, then nearly
  black at the trail. All three bars share them, so `SLANT` is a share of a bar's width.
- `hud.js` sends at most a line every 2 ticks for `URGENT` fields and every 6 for the rest, repeats it every 200, and hides the bars in
  creative, in spectator and while `watching(p)`. **Another title would be replaced by the next line,** so anything new that shows one must
  pause the HUD the same way.
- **Energy** (`energy.js`): `spend(p, n)` returns whether it was there, `gain(p, n)`, `energyOf`, `mostOf`. Other files add to `most` (functions
  that raise the limit) and `pace` (functions that multiply the regeneration), so it imports none of them. Prices are `PRICE` in `traits.js`;
  a new gift that acts should have one, in the README's table and the Record's guide too.
- **The inventory** keeps vanilla's layout and controls and only swaps what draws them. The files change vanilla's by path, so they need its names.
- **Look at every change.** The previews need Mojang's `bedrock-samples` resource pack in the scratchpad (never in the repo):
  `python3 hud_view.py <pack> -o hud.png --boss "Divine General Mahoraga"` (`--touch`, `--size 390x240`, `--crop 0,0,150,62 -k 6`, `--gif 24`)
  and `python3 container_view.py <pack> -o inv.png` (`--touch`). Its chest and furnace must look untouched.

## Checks

- `tests/run.sh` runs all of these at once (a few seconds; a stuck one is stopped after 4 minutes): `check.py` (no visible faces share a plane), `test_data.py` (references, UUIDs,
  Molang, textures, feet on the ground, the arcs following the blade, the README table, no comments),
  `test_mahoraga.mjs` (every skill's damage, budget, fog and clean-up, dodging, walls, roofs, his choices, difficulty,
  adaptation, death and unloading, water, the command), `test_drops.mjs` (the drops, the wheel's poses and the calling), `test_record.mjs` (the book, every page and every button for guests
  and operators, the seals and numbers from real fights, the rules, the choices), `test_paths.mjs` (the first join, closing, busy players, both awakenings, the camera in caves, leaving halfway, every gift, the
  operator's reset, the rule), `test_limitless.mjs` (the birth, the Six Eyes, the items, every skill's damage, price, walls and clean-up, Infinity against everything, the domain, PvP, Mahoraga learning, casters who leave), `test_film.mjs` (the film's cameras, fades, music, skipping, captives, dying and leaving halfway, the switches), `test_hud.mjs` (the line, the trails, creative, the awakening, every energy cost and the regeneration), `test_hud.py`
  (its lines drawn through the shipped JSON UI, no hearts, the boss bar untouched, the credit) and `test_screen.py` (the JSON UI's references
  and expressions, and that all text fits on three screen sizes) on the mock world in `harness.mjs` and `mock/`. `stage.sh` copies the
  scripts there and checks their syntax.
- `python3 preview.py -o out.png --only looks,close,attacks,roar,walk` renders groups or single shots; `--reel` with a
  `.gif` name renders him moving. Look at them before shipping.
- `./build.sh` writes `dist/TrueJujutsu_v<version>.mcaddon`.
