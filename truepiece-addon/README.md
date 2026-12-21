# TruePiece

An original One Piece add-on for Minecraft Bedrock, made by **errorlegend** (Discord: **errorlegend_**).

TruePiece is built from scratch: its own models, textures, particles and scripts. It starts with the Devil Fruit
system and its first fruit, the **Uo Uo no Mi, Model: Seiryu** (Fish-Fish Fruit, Model: Azure Dragon). More fruits
will follow on the same system.

## Requirements

- Minecraft Bedrock **1.26.70** or newer.
- No experimental toggles. The scripts use the stable `@minecraft/server` 2.12.0 and `@minecraft/server-ui` 2.4.0.
- Open `TruePiece_v<version>.mcaddon` and turn on the **TruePiece** behaviour pack for your world. It brings its
  resource pack with it.

## Devil Fruits

- An admin hands out fruits (see [Admin](#admin)). A fruit is a 3D model in your hand and on the ground.
- **Eat** it by holding use, like food. You can only carry one fruit's power. A second fruit is refused before you
  take a bite.
- Your skills appear on your hotbar as items:
  - **use** casts a skill,
  - **sneak + use** opens your fruit menu.
- Skill items show their icon in the inventory, but you hold them **empty-handed**, in first and third person.
  They can't be dropped, and they stay with you when you die.
- Move skill items anywhere in your inventory. When a form swaps your skills, the new ones take the slots you chose.
- Lost a skill item or filled your inventory? Free a slot. Your skills come back on their own within a few seconds,
  or press **Put my skills on the hotbar** in the fruit menu.
- **The sea drains you.** In deep water you can't use skills, any form ends, and you sink, weak and slow.

### Mastery

- Mastery goes from **1 to 100**. Mastery level L needs 30 + 6 × L XP to reach L + 1.
- Hitting with your skills gives XP, up to 24 XP a second. Finishing a foe you hit with a skill gives 12 XP (40 for a
  player).
- Every level adds 1% to your skills' damage. Hybrid Form adds 20% more and Dragon Form 35%.
- New skills unlock as your mastery grows. The fruit menu shows your mastery, your form and every skill's state.

## Uo Uo no Mi, Model: Seiryu

A Mythical Zoan fruit: breathe fire, call down thunder and the wind, and become a dragon of the skies.

Damage values are at mastery 1 in human form. Against players, skills deal 60% (an admin can change this).

### Base skills

| Skill | Mastery | Cooldown | What it does |
|---|---|---|---|
| Bolo Breath | 1 | 6 s | A torrent of dragon fire up to 8 blocks ahead: 3 bursts of 5 damage that set foes on fire. Walls block it. |
| Kaifu | 1 | 5 s | Three crescent wind blades fly 26 blocks and cut every foe in their path once (7 damage each). |
| Flame Clouds | 10 | 14 s | For 8 seconds, jump in mid-air to step on burning clouds (6 steps). You never take fall damage from it. |
| Thunder Bagua | 20 | 9 s | Dash forward and smash the ground with a thunderclap (12 damage around the impact). |
| Tatsumaki | 30 | 16 s | A tornado rises where you look, up to 22 blocks away. It pulls foes in and lifts them for 5 seconds (3 damage every half second), then flings them away (6 damage). |
| Hybrid Form | 40 | 3 s after leaving | Turn into the hybrid form, or back. |
| Dragon Form | 60 | 20 s after leaving | Turn into the Azure Dragon and fly, or land. |

### Hybrid Form

- You change with a roar, in a swirl of storm and thunder.
- You gain golden horns with purple tips, a black mane and beard, grey dragon scales on your arms, clawed dragon feet
  and a long spiked tail, plus Strength I, Speed I, Jump Boost II and Fire Resistance.
- The tail sways as you walk, lifts when you run and tucks in when you sneak.
- The horns and scales take your helmet and chestplate slots, and your legs and feet stay bare. Your own armour waits
  in your inventory and goes back on when you leave the form. Armour you put on your legs or feet during the form
  goes to your inventory too.
- You need free inventory slots for your armour first.
- In this form, three skills replace your first three:

| Skill | Mastery | Cooldown | What it does |
|---|---|---|---|
| Ragnaraku | 40 | 8 s | Leap high and crash down in a shockwave (14 damage within 6 blocks). No fall damage. |
| Kamaitachi | 45 | 7 s | A wide fan of seven wind scythes (6 damage each, 24 blocks). |
| Dragon Tail | 50 | 6 s | Sweep your tail all around you (9 damage within 4.6 blocks) and knock everything away. |

### Dragon Form

- The Azure Dragon is a long eastern dragon, nearly 28 blocks from snout to tail. It bursts out of a storm with a
  roar and swims through the air in waves.
- You ride it:
  - look to steer,
  - jump to climb,
  - sneak to leave the dragon and float down (this ends the form).
- Damage that hits the dragon reaches you at 60%.
- The form lasts 120 seconds by default, with a countdown on screen.
- When it ends you float down safely.
- In this form, three skills replace your first three:

| Skill | Mastery | Cooldown | What it does |
|---|---|---|---|
| Bolo Breath: Full Power | 60 | 10 s | A burning beam of dragon fire up to 48 blocks long for 2 seconds (10 damage every half second). |
| Kamaitachi Rajin | 70 | 9 s | Five giant wind scythes charged with thunder (14 damage each, 40 blocks). |
| Dragon Twister | 80 | 18 s | A storm with an 11-block reach follows you for 6 seconds and swallows everything below you (5 damage every half second), then flings it away (10 damage). |

## 3D fruits on the ground

- A dropped Devil Fruit turns into a spinning, bobbing 3D fruit that floats on water and shows its name when you look
  at it.
- Walk into it to pick it up (after a short moment, so you don't grab back what you just threw).
- It vanishes after 10 minutes on the ground.

## Admin

Admins are operators, or players with command permission level Game Directors or higher. They see an **Admin
panel** button in the fruit menu, which can:

- give Devil Fruit items,
- grant or replace a fruit's power,
- set a player's mastery,
- take a player's fruit, optionally dropping it at their feet,
- change the settings.

Commands (none need cheats):

| Command | Who | What it does |
|---|---|---|
| `/truepiece:fruit` | everyone | Opens your fruit menu |
| `/truepiece:admin` | admins | Opens the admin panel |
| `/truepiece:givefruit <players> <fruit>` | admins | Gives the fruit item (dropped at their feet if their inventory is full) |
| `/truepiece:setfruit <players> <fruit>` | admins | Gives the fruit's power directly, replacing any other |
| `/truepiece:mastery <players> <1-100>` | admins | Sets the mastery of players who have a fruit |
| `/truepiece:removefruit <players>` | admins | Takes the fruit's power away |
| `/truepiece:info <players>` | admins | Shows each player's fruit and mastery |

Fruit ids for the commands: `seiryu`.

Settings (admin panel → Settings, saved with the world):

| Setting | Default | Range or notes |
|---|---|---|
| Mastery XP multiplier | 1 | 0.5 – 5 |
| Fruit damage against players | 0.6 | 0 – 1.5 |
| Dragon flight speed | 1 | 0.5 – 2 |
| Dragon form time in seconds (0 = no limit) | 120 | 0 – 600 |
| Lose your fruit when you die | off | The fruit drops where you fell |
| The sea drains fruit users | on | |
| Fruit moves can hurt players | on | The world's PvP rule must be on too |

## Playing with other add-ons

- TruePiece doesn't replace the player entity.
- To show an empty hand in first person, it adds one condition to Minecraft's first-person render controller
  (`controller.render.player.first_person`). Another pack that replaces that same controller would undo it.
- Everything else uses its own `truepiece:` names.

## Coming later

- More Devil Fruits.
- Fruits appearing in the world by themselves (for now, admins hand them out).

## For developers

- Every model, texture, icon and particle is generated by the Python tools in `tools/` (Pillow only). Change the
  generator and re-run it, never the generated files.
- `tests/run.sh` runs the script tests against a mock of the game's API.
- `build.sh` builds `dist/TruePiece_v<version>.mcaddon`.
- The repository's `CLAUDE.md` describes the generators and the systems in detail.
