# TruePiece

An original One Piece add-on for Minecraft Bedrock, made by **errorlegend** (Discord: **errorlegend_**).

TruePiece is built from scratch: its own models, textures, particles and scripts. It starts with the Devil Fruit
system and six fruits:

- the **Uo Uo no Mi, Model: Seiryu** (Fish-Fish Fruit, Model: Azure Dragon);
- the **Hito Hito no Mi, Model: Human** (Human-Human Fruit);
- the **Hito Hito no Mi, Model: Nika** (Human-Human Fruit, Model: Nika);
- the **Hito Hito no Mi, Model: Daibutsu** (Human-Human Fruit, Model: Great Buddha);
- the **Pika Pika no Mi** (Light-Light Fruit),
- the **Gura Gura no Mi** (Tremor-Tremor Fruit).

Every player also has a **level** from 1 to 100, with HP and energy up to **1100**, shown on TruePiece's own HUD. And
out in the wild, [**Admiral Kizaru**](#admiral-kizaru) hunts players with the power of light, and
[**Kaido of the Beasts**](#kaido-of-the-beasts) with the power of the Azure Dragon.

The sea is yours to sail, too: the [**Copper Narwhal**](#ships) is a pirate ship with seats for a crew of five.

More fruits will follow on the same system.

## Requirements

- Minecraft Bedrock **1.26.70** or newer.
- No experimental toggles. The scripts use the stable `@minecraft/server` 2.12.0 and `@minecraft/server-ui` 2.4.0.
- Open `TruePiece_v<version>.mcaddon` and turn on the **TruePiece** behaviour pack for your world. It brings its
  resource pack with it.

## Devil Fruits

- An admin hands out fruits (see [Admin](#admin)), and every boss drops his own when you beat him:
  [Admiral Kizaru](#admiral-kizaru) the Pika Pika no Mi and [Kaido](#kaido-of-the-beasts) the Uo Uo no Mi, Model:
  Seiryu. A fruit is a 3D model in your hand and on the ground.
- **Eat** it by holding use, like food. You can only carry one fruit's power. A second fruit is refused before you
  take a bite.
- Eating it puts **one item** in your inventory: the fruit's power, a gold medallion. It goes straight into your hand,
  so your [skill menu](#the-skill-menu) opens at once; hold it again whenever you want the menu. You hold it
  **empty-handed**, in first and third person. It can't be dropped, and it stays with you when you die.
- **Every skill moves your whole body.** Each skill and each transformation has its own pose that others see in third
  person, and its own hand animation that you see in first person: you breathe fire with your arms braced, wind up a
  cross cut, curl up behind Guard Point, clap your golden palms. Walk Point is the one exception: there you are the
  reindeer, which rears, tosses and charges instead.
- Move the power anywhere in your inventory.
- Lost it or filled your inventory? Free a slot. It comes back on its own within a few seconds, or press **Put my power
  back** on the Logbook's Devil Fruit page.
- **The sea drains you.** In deep water you can't use skills, any form ends, and you sink, weak and slow.

### The skill menu

Hold your fruit's power or a sword and its skills appear as a list on the right side of the screen: a wooden sign with
the name, your mastery and the XP your next level needs (a sword shows its damage and power), and a painted row for every
skill. The lit row is the picked skill.

| | Phone or tablet | PC | Controller |
|---|---|---|---|
| **Next skill** | crouch and stand up (the crouch button) | Shift | the crouch button |
| **Use the lit skill** | hold the screen | right-click | left trigger |

- The menu notices what you play on and shows the right buttons for a few seconds when it opens.
- A row shows the mastery its skill needs, a padlock while it's locked, an hourglass with the seconds while it
  recharges, and **Active** on the form you're in. The lit row also shows its energy cost, red when you can't pay.
  Locked skills are skipped.
- In a form the list changes to the form's skills. Its last row changes you back.
- Each list remembers your last pick, also after you leave the world.
- As the Azure Dragon, or while you swim, glide or fly, crouch **quickly** for the next skill; holding it sinks as usual.
- As the Walk Point reindeer, the dismount button picks the next skill.
- On a ship or a mount, crouching gets you off as usual, so pick a skill from the Logbook's **Skill Book** instead. The
  Skill Book can always pick one for you.
- On touch the list stands left of the jump button and the potion effect icons. On a small phone its lower rows can lie
  behind the touch buttons; you can move those in Minecraft's touch settings.
- Holding the screen casts a skill again each time it has recharged. A transformation needs a new press.

### Mastery

- Mastery goes from **1 to 100**. Mastery level L needs 30 + 6 × L XP to reach L + 1.
- Hitting with your skills gives XP, up to 24 XP a second. Finishing a foe you hit with a skill gives 12 XP (40 for a
  player).
- Every level adds 1% to your skills' damage. Forms add more: Seiryu's Hybrid Form 20% and Dragon Form 35%, Hito's
  Heavy Point 20%, Walk Point 30% and Monster Point 60%, Nika's Gear Fourth 50% and Gear Fifth 80%, Daibutsu's Golden
  Buddha 25% and Great Buddha 60%, Pika's Pure Light 60%.
- New skills unlock as your mastery grows. The Logbook shows your mastery, your form and every skill's state.

## Level, HP and energy

Every player has a **level** from 1 to 100, with or without a Devil Fruit. It is separate from your fruit's mastery.

- **HP and energy** grow with your level: **100** at level 1, about 10 more each level, **1100** at level 100.
- **Level XP** comes from fighting. Hitting a mob gives 1 to 5 XP (3 for a player), up to 18 XP a second. Defeating
  one gives 3 + a quarter of its max health, up to 50 (30 for a player). Level L needs 15 + 5 × L XP to reach L + 1.
  Levelling up fills your HP and energy.
- **Your HP** is your health on TruePiece's scale: at level 100 a full health bar is 1100 HP. Health Boost and other
  extra hearts still count.
- **Mobs hurt you less as your level grows.** A mob's blow deals 1 ÷ √(your max HP ÷ 100) of its damage: all of it at
  level 1, about 30% at level 100. Falls, fire, drowning and other harm from the world hurt everyone alike.
- **Between players**, the higher level hits harder and takes less: a blow is multiplied by √(the attacker's max HP ÷
  the defender's). Two players of the same level fight as before.

### Energy

- Every skill costs **energy**. The skill tables below list each one's cost; the Skill Book shows it too.
- A skill's cost is 10 + 3 × its recharge in seconds + 0.4 × the mastery it needs, rounded to 5, at most 150. A
  transformation costs 80 + the mastery it needs, and changing back is free. A cost bigger than your whole bar is
  paid by a full bar.
- **Flying as light** pays its cost when you become the orb, then 4 + 3% of your max energy every second. You land
  when it runs out.
- Energy comes back by itself: 2 + 1.5% of your max every second while you fight, twice that once you haven't hit,
  been hit or used a skill for 5 seconds. It fills up when you respawn. The sea stops it for fruit users.

### The HUD

TruePiece draws its own pirate HUD in the **top left corner**, in place of the vanilla hearts, hunger and armour:

- **Level**: the plaque with the straw hat. The ship's wheel beside the bars fills with your level XP. When you level
  up, the wheel spins and the gold lights up.
- **HP**: the big red bar that ends at the anchor, with a pale trail that shows what the last blow took. The bar turns
  green when you're poisoned and grey when you wither. Its frame shines gold with Absorption and pulses red below a
  quarter.
- **Energy**: the blue bar, with a pale trail. Hold your power or a sword and the bar shows what the picked skill would
  leave you; it flashes red when you can't pay. It turns grey while the sea drains you.
- **Hunger**: the orange bar with the drumstick, with a yellow line for saturation. It turns sickly green with the
  Hunger effect.
- **Armour**: a shield with your armour points, shown when you wear armour.

The Jolly Roger waves and the sea rolls behind the anchor. Coordinates, chat and the small picture of your character
start below the HUD. Boss bars stay where the game draws them.

It fits the desktop, touch and pocket layouts. It shows in survival, adventure and creative (skills cost energy in
creative too), and hides in spectator and while the Gear Fifth awakening plays. **My Stats** says whether it's on and,
if not, why. Hide it in the Logbook (**My Stats** or **Settings**) and the vanilla bars come back. An admin can switch it off
for the whole world. The [skill menu](#the-skill-menu) still shows then.

## Uo Uo no Mi, Model: Seiryu

A Mythical Zoan fruit: breathe fire, call down thunder and the wind, and become a dragon of the skies.

Damage values are at mastery 1 in human form. Against players, skills deal 60% (an admin can change this).

### Base skills

| Skill | Mastery | Cooldown | Energy | What it does |
|---|---|---|---|---|
| Bolo Breath | 1 | 6 s | 30 | A torrent of dragon fire up to 8 blocks ahead: 3 bursts of 5 damage that set foes on fire. Walls block it. |
| Kaifu | 1 | 5 s | 25 | Three crescent wind blades fly 26 blocks and cut every foe in their path once (7 damage each). |
| Flame Clouds | 10 | 14 s | 55 | For 8 seconds, jump in mid-air to step on burning clouds (6 steps). You never take fall damage from it. |
| Thunder Bagua | 20 | 9 s | 45 | Dash forward and smash the ground with a thunderclap (12 damage around the impact). |
| Tatsumaki | 30 | 16 s | 70 | A tornado rises where you look, up to 22 blocks away. It pulls foes in and lifts them for 5 seconds (3 damage every half second), then flings them away (6 damage). |
| Hybrid Form | 40 | 3 s after leaving | 120 | Turn into the hybrid form, or back. |
| Dragon Form | 60 | 20 s after leaving | 140 | Turn into the Azure Dragon and fly, or change back. |

### Hybrid Form

- You change with a roar, in a swirl of storm and thunder.
- You swell into a scaled brawler half again as tall as a player: great horns sweeping out from the sides of your head
  and four more on the crown, yellow slit eyes, fangs, long whiskers, a black mane and goatee, a bare muscled chest,
  spiked bands on your wrists, a teal sash over indigo trousers, clawed hands and feet, and a long scaled tail with a
  black tuft. You also gain Strength I, Speed I, Jump Boost II and Fire Resistance.
- You walk with a slow, heavy stride. The tail sways as you walk, lifts when you run and tucks in when you sneak.
- You stand like a dragon too: feet planted wide, chest out, clawed arms hanging ready, breathing slowly. Stay still for a
  few seconds and you move on your own: you crack your neck, look over your claws, loom forward to search for prey, or
  spread your arms with a snarl. Moving, sneaking or using a skill ends it at once. Every other form has a stance and
  four gestures of its own too; others see them, and you see them in third person.
- Only your look grows. Your hitbox stays the size of a player, and in first person only your scaled arms show.
- The horns and scales take your helmet and chestplate slots, and your legs and feet stay bare. Your own armour waits
  in your inventory and goes back on when you leave the form. Armour you put on your legs or feet during the form
  goes to your inventory too.
- You need free inventory slots for your armour first.
- In this form, your skill menu holds the form's three skills:

| Skill | Mastery | Cooldown | Energy | What it does |
|---|---|---|---|---|
| Ragnaraku | 40 | 8 s | 50 | Leap high and crash down in a shockwave (14 damage within 6 blocks). No fall damage. |
| Kamaitachi | 45 | 7 s | 50 | A wide fan of seven wind scythes (6 damage each, 24 blocks). |
| Dragon Tail | 50 | 6 s | 50 | Sweep your tail all around you (9 damage within 4.6 blocks) and knock everything away. |

### Dragon Form

- You become the Azure Dragon. Nothing is summoned and there is nothing to ride: a long eastern dragon, more than
  35 blocks from snout to tail, bursts out of you in a storm with a roar and lifts you into the sky, where you swim
  through the air in waves.
- You fly as the dragon:
  - your movement keys fly you forward, back and sideways, the way you look;
  - flying forward while looking up or down climbs or dives;
  - hold jump to climb, and hold sneak to sink lower (a quick crouch picks the next skill);
  - let go and you hover where you are, about 6 blocks above the ground or the water. Hovering, you drift from side to
    side, and now and then you gaze around, rear up, roll over or dip like a wave.
- Your scales give you Resistance II and Fire Resistance, you take no fall damage, and your skills hit 35% harder.
- The form lasts 120 seconds by default, with a countdown on screen. Use Dragon Form again to change back.
- When it ends you float down safely. Getting on a mount or a boat ends it too.
- The head and body take your helmet and chestplate slots, and your legs and feet stay bare. Your own armour waits in
  your inventory and goes back on when you change back. You need free inventory slots for your armour first.
- Only your look changes. Your hitbox stays the size of a player, and so does your first-person view, where only your
  clawed arms show.
- The camera pulls far back while you're the dragon, so you see all of it, from horns to tail. Your skills fly at what
  you look at from there. Choose the camera in the Logbook's **Settings**, even in mid-flight:
  - **Far behind the dragon** is the normal one;
  - **Far behind, backup camera** shows the same view another way, for a game that doesn't move the camera with the
    first one;
  - **The game's own camera** leaves your view as it is.
- Your whole body moves with your skills: it rears up to roar and breathe fire, snaps to rake with its claws and rolls
  like a corkscrew for the twister.
- In this form, your skill menu holds the form's three skills:

| Skill | Mastery | Cooldown | Energy | What it does |
|---|---|---|---|---|
| Bolo Breath: Full Power | 60 | 10 s | 65 | A burning beam of dragon fire up to 48 blocks long for 2 seconds (10 damage every half second). |
| Kamaitachi Rajin | 70 | 9 s | 65 | Five giant wind scythes charged with thunder (14 damage each, 40 blocks). |
| Dragon Twister | 80 | 18 s | 95 | A storm with an 11-block reach follows you for 6 seconds and swallows everything below you (5 damage every half second), then flings it away (10 damage). |

## Hito Hito no Mi, Model: Human

A Zoan fruit: grow a reindeer's strength, antlers, hooves and thick fur, and change between a huge reindeer-man and a
swift reindeer. With a Rumble Ball in your system you can become a giant monster.

Damage values are at mastery 1 in human form. Against players, skills deal 60% (an admin can change this).

### Base skills

| Skill | Mastery | Cooldown | Energy | What it does |
|---|---|---|---|---|
| Kokutei Cross | 1 | 5 s | 25 | Cross your hooves and strike in an X: 8 damage to every foe up to 3.8 blocks in front of you, knocked back. |
| Guard Point | 1 | 14 s | 50 | Puff up into a huge ball of fur for 5 seconds. You take 80% less damage but move slowly, and anyone who hits you from close by bounces off (3 damage). |
| Jumping Point | 10 | 10 s | 45 | Spring high into the air and stomp down where you land (6 damage within 3.5 blocks). No fall damage. |
| Horn Point | 20 | 9 s | 45 | Charge about 10 blocks forward, antlers first. Every foe you hit takes 10 damage and is tossed into the air. |
| Brain Point: Scope | 30 | 18 s | 75 | Mark the foes you look at, up to 24 blocks away, for 10 seconds. Your skills deal them 40% more damage. With no foe in sight nothing happens and there's no cooldown. |
| Heavy Point | 40 | 3 s after leaving | 120 | Turn into Heavy Point, or back. |
| Rumble Ball | 50 | 90 s | 150 | For 40 seconds your skills recharge twice as fast and hit 15% harder, and you gain Speed I. It carries into your forms and ends if you die. Monster Point needs one. |
| Walk Point | 60 | 20 s after leaving | 140 | Turn into a reindeer, or back. |
| Monster Point | 85 | 60 s after leaving | 165 | With a Rumble Ball in your system, turn into the giant Monster Point, or back. It uses up the Rumble Ball. |

### Heavy Point

- You swell into a huge, muscular reindeer-man: brown fur with a cream chest, big antlers, a blue nose, hooves and
  red shorts. You gain Strength II and Resistance I.
- The ears flick, and the tail wags when you move.
- You stand with your fists up and your weight on your back leg. Left alone, you knock your hooves together, sniff the
  air, scratch your head or flex your arms.
- The antlers and fur take your helmet and chestplate slots, and your legs and feet stay bare. Your own armour waits
  in your inventory and goes back on when you leave the form. Armour you put on your legs or feet during the form
  goes to your inventory too.
- You need free inventory slots for your armour first.
- Changing form ends Guard Point.
- In this form, your skill menu holds the form's three skills:

| Skill | Mastery | Cooldown | Energy | What it does |
|---|---|---|---|---|
| Heavy Gong | 40 | 7 s | 45 | A crushing hoof punch that rings like a bell: 15 damage to foes up to 4.4 blocks in front, sent flying. |
| Kokutei Roseo | 45 | 9 s | 55 | Lunge forward and strike every foe you reach twice (10 damage each, half a second apart), leaving blossom-shaped hoof marks that slow them. |
| Kokutei Palme | 50 | 8 s | 55 | A palm strike that blasts the air ahead: 9 damage to everything up to 6.5 blocks in front, pushed far away. |

### Walk Point

- You become a reindeer with big antlers and a blue nose, and run on four legs. Your human body is hidden.
- You control it like a horse:
  - move to run,
  - jump to leap,
  - the dismount button (crouch) picks the next skill instead of getting off.
- Use **Walk Point**, the last row of the list, to change back.
- Damage that hits the reindeer reaches you at 75%. There's no time limit.
- Standing still, you rest a hind leg. Now and then you graze, look around, paw the ground or shake out your fur.
- Your armour waits in your inventory and goes back on when you change back.
- In this form, your skill menu holds the form's three skills:

| Skill | Mastery | Cooldown | Energy | What it does |
|---|---|---|---|---|
| Stampede | 60 | 8 s | 60 | Charge at great speed for 2 seconds, trampling every foe in your way (8 damage, at most twice a second each) and tossing them aside. |
| Hoof Quake | 70 | 10 s | 70 | Rear up and stamp down: 12 damage to everything within 7 blocks, thrown outward. |
| Antler Toss | 80 | 12 s | 80 | Hook the nearest foe in front of you on your antlers (14 damage) and fling it back over you. |

### Monster Point

- It needs a Rumble Ball in your system, and uses it up.
- You become the monster. Nothing is summoned and there is nothing to ride: you grow to three times your height, a
  hunched, shaggy giant with huge antlers, fangs, red eyes, long arms ending in hooves like boulders, and torn red
  shorts. You burst out of your body with a roar, and you bare your fangs whenever you strike.
- You walk, jump and fight as yourself, with long, heavy strides. Walking into foes tramples them (2 damage, pushed
  aside).
- You stand like an ape, your knuckles near the ground and your chest heaving. Left alone, you sniff the ground, drum it
  with your hooves, rake it, or stretch out your arms with a yawn.
- You gain Resistance III, Strength II, Speed I and Jump Boost II, you take no fall damage, and your skills hit 60%
  harder.
- It lasts 45 seconds (an admin can change this), and a countdown shows the time left. Use Monster Point again to
  shrink back.
- When it ends or you shrink back, you are exhausted: Weakness II and Slowness II for 15 seconds. Getting on a mount
  or a boat ends it the same way. Dying ends it without the exhaustion.
- It needs about 4.5 blocks of head room to start.
- The head and body take your helmet and chestplate slots. Your own armour waits in your inventory and goes back on
  when you shrink back.
- Only your look grows. Your hitbox stays the size of a player, and so does your first-person view: the monster's
  body is hidden there so it doesn't block your sight, and you see its furry arms and hooves. In third person the
  giant fills the screen.
- In this form, your skill menu holds the form's three skills:

| Skill | Mastery | Cooldown | Energy | What it does |
|---|---|---|---|---|
| Monster Smash | 85 | 9 s | 70 | Raise both fists and slam the ground about 3 blocks ahead: 12 damage to everything within 5.5 blocks of the impact, launched into the air. |
| Monster Roar | 90 | 14 s | 90 | A roar that hits every foe within 10 blocks for 6 damage, throws them back and leaves them with Weakness and Slowness II for 6 seconds. |
| Rampage | 95 | 12 s | 85 | Swing both arms wildly for 3 seconds: six swipes, left and right in turn, each dealing 5 damage to everything up to 6.5 blocks in front and swatting it aside. |

## Hito Hito no Mi, Model: Nika

A Mythical Zoan fruit: your body turns to rubber. Stretch your arms across the battlefield, pump yourself up through
the Gears, and awaken the Sun God, the warrior of liberation.

Damage values are at mastery 1 in human form. Against players, skills deal 60% (an admin can change this).

- **A rubber body:** you never take fall damage or lightning damage.
- **Your own arms stretch:** the stretching skills stretch your own arms from your shoulders, Boundman's and Gear
  Fifth's arms too. They reach for the first foe or wall you aim at, follow your aim while they are out, and stretch in
  first person as well.

### Base skills

| Skill | Mastery | Cooldown | Energy | What it does |
|---|---|---|---|---|
| Gomu Gomu no Pistol | 1 | 4 s | 20 | Stretch your arm up to 14 blocks into a punch. The first foe it reaches takes 7 damage and is knocked back. Walls stop it. |
| Gomu Gomu no Gatling | 1 | 12 s | 45 | For 3 seconds, both arms pump out a storm of punches up to 6 blocks (less if a foe or wall is closer): everything they reach takes 3 damage a blow, twice a second. |
| Gomu Gomu no Rocket | 10 | 8 s | 40 | Grab a block up to 24 blocks away with both hands and slingshot yourself at it, ramming foes on the way (6 damage). With nothing to grab, nothing happens and there's no cooldown. |
| Gomu Gomu no Bazooka | 20 | 10 s | 50 | Shoot both palms forward: 12 damage to everything up to 7 blocks in front of you, blasted far away. |
| Gear Second | 30 | 90 s | 150 | Pump your blood for 40 seconds: Speed II, your skills hit 25% harder and your other skills recharge 20% faster. Steam pours off you. Gear Fourth and Gear Fifth end it. |
| Gear Third: Elephant Gun | 40 | 14 s | 70 | Blow your arm up to a giant size, raise it and slam it down about 4.5 blocks ahead: 16 damage to everything within 4 blocks of the impact. |
| Gear Fourth: Boundman | 50 | 30 s after leaving | 130 | Turn into Boundman, or deflate. |
| Gear Fifth | 75 | 60 s after leaving | 155 | Awaken Gear Fifth, or go back. |

Both Gears work the same way:

- The form takes your helmet and chestplate slots, and your legs and feet stay bare. Your own armour waits in your
  inventory and goes back on when you leave the form. Armour you put on your legs or feet during the form goes to your
  inventory too.
- You need free inventory slots for your armour first.
- Changing form ends Gear Second.
- It lasts 60 seconds (an admin can change this), and a countdown shows the time left.
- When it ends or you change back, you are exhausted: Weakness II and Slowness II for 15 seconds. Dying ends it
  without the exhaustion.

### Gear Fourth: Boundman

- You blow up into Boundman: your arms swell up huge and harden with black haki laced with red flames,
  your hair bristles up in spikes, steam rolls over your shoulders and you grit your teeth under a fierce red-eyed scowl. You bounce on the spot as you stand, and now and then you
  shadow-box, fold your huge arms, roll your neck or puff out steam.
- You gain Jump Boost III, Resistance II and Strength II.
- In this form, your skill menu holds the form's three skills:

| Skill | Mastery | Cooldown | Energy | What it does |
|---|---|---|---|---|
| Kong Gun | 50 | 6 s | 50 | Pull your fist into your arm and blast it out up to 12 blocks: the first foe it reaches takes 18 damage and is sent flying. |
| Culverin | 55 | 9 s | 60 | Lock on to the nearest foe in front of you, up to 22 blocks away: you turn to face it and your fist chases it for 14 damage. With no foe in sight nothing happens and there's no cooldown. |
| Leo Bazooka | 60 | 10 s | 65 | A twin palm strike of hardened haki: 20 damage to everything up to 8 blocks in front of you, blasted far away. |

### Gear Fifth

- The drums of liberation beat and the Sun God awakens: white hair that flickers like flames, a ring of white cloud
  behind your head, an open white coat over a scarred chest, a purple sash, round pink eyes and a grin from ear to ear. You throw your head back and laugh as you
  change, then sway loosely to the beat. Left alone, you laugh until you slap your knee, dance to the drums, lie back in
  the air with your hands behind your head, or jump into a twirl.
- You gain Speed II, Jump Boost II, Resistance II and Strength II.
- In this form, your skill menu holds the form's three skills:

| Skill | Mastery | Cooldown | Energy | What it does |
|---|---|---|---|---|
| Bajrang Gun | 75 | 12 s | 75 | Your arm grows colossal over your head, then you drive it 18 blocks forward: 26 damage to everything within about 3 blocks of its path. |
| Thunder Grab | 80 | 10 s | 70 | Stretch your arm 7 blocks into the sky, catch a bolt of lightning and hurl it at what you aim at, up to 26 blocks away. It strikes the first foe or wall in your line of sight: 22 lightning damage to everything within 4 blocks. |
| Rubber World | 85 | 14 s | 85 | Slap the ground and turn it to rubber: foes within 10 blocks bounce three times, taking 6 damage each bounce. |

### The Gear Fifth awakening

The first time you use Gear Fifth, a two-minute cutscene plays: you lie beaten on the ground, your heartbeat turns into
the drums of liberation, your hair turns white, you rise and walk out under a huge moon, and you laugh as GEAR 5 lights
up the sky.

- It has its own music, an original score written for TruePiece.
- You can't be hurt while it plays, and Gear Fifth starts the moment it ends.
- Sneak to skip it.
- It needs room: stand still on open, flat ground, out of the water. Anywhere else, Gear Fifth starts as usual and the
  awakening waits for a better spot.
- The Devil Fruit page of your Logbook has a button to watch it again and a switch to turn it off for yourself (also
  in the Logbook's Settings). An admin can turn it off for everyone in the world settings.
- If you leave the game during it, your armour goes back on when you return. Whether you die or leave, it plays
  again the next time you use Gear Fifth.

## Hito Hito no Mi, Model: Daibutsu

A Mythical Zoan fruit: the Great Buddha. Strike with golden shockwaves from your palms, turn into a golden Buddha, and
grow into a towering Great Buddha that flattens the battlefield.

Damage values are at mastery 1 in human form. Against players, skills deal 60% (an admin can change this).

### Base skills

| Skill | Mastery | Cooldown | Energy | What it does |
|---|---|---|---|---|
| Shockwave Palm | 1 | 5 s | 25 | Thrust a palm forward and blast a shockwave: 8 damage to every foe up to 7 blocks in front of you, hurled back. |
| Temple Clap | 1 | 10 s | 40 | Clap your hands and ring out a shockwave: 6 damage to everything within 6 blocks, pushed outward. |
| Heaven's Descent | 10 | 11 s | 45 | Leap into the air and come down hard: landing sends out a golden shockwave, 10 damage within 7 blocks. No fall damage. |
| Rolling Shockwave | 20 | 13 s | 55 | Send a shockwave rolling about 18 blocks along the ground. It follows slopes, stops at walls and cliffs, and throws every foe it passes into the air (8 damage). |
| Lotus Meditation | 30 | 35 s | 125 | Sit on a golden lotus for 4 seconds: Regeneration II and Resistance II, and foes within 4 blocks are pushed away. Moving or casting another skill stands you up. It needs solid ground. |
| Golden Buddha | 40 | 5 s after leaving | 120 | Turn into the Golden Buddha, or back. |
| Great Buddha | 70 | 60 s after leaving | 150 | Grow into the Great Buddha, or shrink back. |

### Golden Buddha

- Your skin turns to gold with dark cel shading: a crown of snail curls over dark bangs, long earlobes, fierce brows,
  gritted teeth and a chest of carved muscle. You wear a rope sash, dark trousers and a coat over your shoulders whose sleeves rise behind them. You
  join your hands in prayer as you change.
- You stand upright with one hand raised in half a prayer. Left alone, you bow, flow through a slow palm form, sit down in
  the air to meditate, or give a blessing.
- You gain Resistance II and Strength I, and your skills hit 25% harder.
- The head and body take your helmet and chestplate slots, and they cover your legs and feet too. Your own armour waits
  in your inventory and goes back on when you leave the form. Armour you put on your legs or feet during the form goes
  to your inventory too.
- You need free inventory slots for your armour first.
- In this form, your skill menu holds the form's three skills:

| Skill | Mastery | Cooldown | Energy | What it does |
|---|---|---|---|---|
| Buddha Palm | 40 | 6 s | 45 | A two-handed palm strike: 13 damage to everything up to 10 blocks in front, blasted far away. Half a second later it echoes in a ring on the ground 7 blocks ahead (6 damage within 3.5 blocks). |
| Thousand Palms | 45 | 10 s | 60 | Strike four times in two seconds, each palm a small shockwave: 5 damage a blow to everything up to 5.5 blocks in front. |
| Lion's Roar | 50 | 14 s | 70 | A roar that blasts everything up to 12 blocks in front of you for 9 damage and leaves it with Slowness II and Weakness for 4 seconds. |

### Great Buddha

- You become the giant. Nothing is summoned and there is nothing to ride: you grow to three times your height, about
  5.5 blocks tall, with a huge round belly and shoulders, a rope sash and a coat that sweeps out into two blades, its
  empty sleeves rising behind your shoulders. You join your hands in prayer as you grow.
- You walk, jump and fight as yourself, with long, slow strides that shake the ground.
- You stand with one great palm held out. Left alone, you laugh and pat your belly, bow, sweep your hand across the
  horizon, or drive your fist into your palm.
- You gain Resistance III and Strength II, and your skills hit 60% harder. They strike from the giant's chest.
- It lasts 60 seconds (an admin can change this), and a countdown shows the time left. Use Great Buddha again to
  shrink back.
- When it ends or you shrink back, you are exhausted: Weakness II and Slowness II for 15 seconds. Getting on a mount
  or a boat ends it the same way. Dying ends it without the exhaustion.
- It needs about 4.5 blocks of head room to start.
- The head and body take your helmet and chestplate slots. Your own armour waits in your inventory and goes back on
  when you shrink back.
- Only your look grows. Your hitbox stays the size of a player, and so does your first-person view: the giant's body
  is hidden there so it doesn't block your sight. In third person the giant fills the screen.
- In this form, your skill menu holds the form's three skills:

| Skill | Mastery | Cooldown | Energy | What it does |
|---|---|---|---|---|
| Great Palm | 70 | 8 s | 60 | Thrust a giant palm: 18 damage to everything up to 16 blocks ahead, sent flying. |
| Heavenly Clap | 75 | 12 s | 75 | A thunderous clap: 14 damage to every foe within 14 blocks, launched into the air. |
| Great Seal | 80 | 14 s | 85 | Press the earth about 4 blocks ahead and send three rings rolling out, half a second apart, to 4, 10 and 16 blocks. Each foe they reach takes 12 damage once. |

## Pika Pika no Mi

A Logia fruit: your body is light (fruit id `pika`). Fire lasers, kick at the speed of light, fly as an orb of light
and become a being of pure light that wields a sword of light and hurls a small sun.

- **Every skill is a plain use:** tap or hold the screen on a phone, right-click on a computer. There is nothing else
  to press and no combination to learn. You aim with your view.
- **Your body is light.** About one blow or arrow in eight passes straight through you, up to one in four at mastery
  100. Skills always hit you.

Damage values are at mastery 1 in human form. Against players, skills deal 60% (an admin can change this).

### Base skills

| Skill | Mastery | Cooldown | Energy | What it does |
|---|---|---|---|---|
| Pika Beam | 1 | 5 s | 25 | Point a finger and fire a laser up to 40 blocks: 12 damage to the first foe in line, and a burst where it lands (6 damage within 2.6 blocks, and a moment of fire). |
| Light Kick | 1 | 6 s | 30 | Flash in a streak of light to the foe you look at, up to 16 blocks away (or 10 blocks ahead), and kick it: 14 damage, sent flying. |
| Yata no Kagami | 5 | 3 s | 20, then per second | Hold it to turn into an orb of yellow light and fly where you look, as long as you hold. Let go and you land softly. Blows and arrows pass straight through the orb. The recharge starts when you land. |
| Yasakani no Magatama | 10 | 14 s | 55 | For two seconds both hands fire a storm of pearls of light up to 28 blocks. Each pearl bursts on what it hits: 5 damage, and a foe can be hit twice a second. |
| Blinding Flash | 20 | 16 s | 65 | A burst of light: 4 damage to every foe within 12 blocks that can see you, with Blindness for 5 seconds and Slowness II for 3. Walls shield them. |
| Pure Light | 50 | 30 s after leaving | 130 | Become a being of pure light, or return to flesh. |

### Flying as light

- Hold **Yata no Kagami** and you become a glowing orb of yellow light with a trail behind it. Let go, or switch to
  another item, and you are yourself again.
- You fly where you look, about 20 blocks a second. Look up to climb and down to dive. The orb keeps a little above
  the ground and stops under ceilings.
- You land softly: no fall damage while you fly or on the way down.
- Your armour waits in your inventory while you fly (free inventory slots first) and goes back on when you land.
- The sea, mounts and boats end the flight.
- Flying uses [energy](#energy): the skill's cost when you become the orb, then a little every second. You land when
  it runs out.

### Pure Light

- Your body turns to pure light: glowing gold with flame-like hair of light, a sun disc turning slowly behind your
  head, a sash with a sun emblem, and a long sword of light in your right hand.
- You float just off the ground, your sword held low. Left alone, you salute with it, spin it, look at the light in your
  palm, or rise with your arms spread wide.
- You gain Speed II, Strength II and Resistance I, and your skills hit 60% harder. You take no fall damage.
- About one blow or arrow in two passes through you.
- It lasts 90 seconds (an admin can change this), and a countdown shows the time left. Use Pure Light again to return
  to flesh.
- When it ends or you return to flesh, you are spent: Weakness II and Slowness II for 15 seconds. The sea ends it the
  same way. Dying ends it without the exhaustion.
- The head and body take your helmet and chestplate slots, and they cover your legs and feet too. Your own armour waits
  in your inventory and goes back on when you leave the form. You need free inventory slots for it first.
- In first person you see your arms of light.
- In this form, your skill menu holds the form's three skills:

| Skill | Mastery | Cooldown | Energy | What it does |
|---|---|---|---|---|
| Ama no Murakumo | 50 | 8 s | 55 | Cut three times with the sword of light in just over a second: 9, 10 and 15 damage to everything up to 5.5 blocks in front. The last cut sends a wave of light 10 blocks ahead (8 damage). |
| Speed of Light | 55 | 2 s | 40, then per second | Hold it to fly as light like Yata no Kagami, but about 30 blocks a second, ramming every foe in your path (10 damage, each foe at most twice a second). Let go to land. |
| Amaterasu | 60 | 18 s | 90 | Gather a small sun above your head for a second, then hurl it where you aim. It explodes on the first foe or wall it meets, or after 32 blocks: 22 damage within 5.5 blocks, with fire and a moment of blindness. |

## Gura Gura no Mi

The Tremor-Tremor Fruit, a Paramecia (fruit id `gura`). Your fists carry earthquakes: a blow cracks the air itself like
glass. Tear up the ground, tilt the land under your foes, call a tidal wave and break the sky with one punch.

- **Seven skills and no transformation**, like the fruit in the story.
- **The air breaks like glass.** Cracks open in mid-air, hang there for a moment and burst into flying shards.
- **The ground you see breaking is the ground you stand on:** grass, stone, sand, snow, Nether or End. It rises, tilts and
  sinks back. Your world's blocks are never changed, and Kaishin's wave leaves no water.
- Aim with your view and use the skill, like every other fruit.

Kaishin, Gekishin, Kabutowari and Shima Yurashi are Whitebeard's techniques. Air Crack, Ground Breaker and World Shatter
are our own names, and how every skill plays is our own design.

Damage values are at mastery 1. Against players, skills deal 60% (an admin can change this).

| Skill | Mastery | Cooldown | Energy | What it does |
|---|---|---|---|---|
| Gekishin | 1 | 6 s | 30 | Wrap a quake around your fist and punch. The air cracks in front of you and the shock hits everything up to 9 blocks ahead for 14 damage and throws it back. Walls stop it. |
| Air Crack | 1 | 8 s | 35 | Strike the air beside you. Cracks race up to 28 blocks along your look until they meet a foe or a wall, and burst there: 17 damage within 4.5 blocks. |
| Ground Breaker | 10 | 12 s | 50 | Drive your fist into the ground. It breaks up in rings around you and tosses every foe within 10 blocks: 16 damage, less further out. |
| Kabutowari | 20 | 14 s | 60 | Leap at the foe you look at, within 6 blocks, and smash a quake down on its head: 30 damage, with Slowness IV and Weakness for 3 seconds. Foes beside it take 11. Without a foe in reach it costs nothing. |
| Shima Yurashi | 35 | 22 s | 90 | Grab the air with both hands and pull. The land rolls like a sea and throws foes within 16 blocks to your left for 11 damage, then slams them back down for 16. |
| Kaishin | 50 | 30 s | 120 | Strike the air on both sides. A tidal wave 28 blocks wide and 11 high rises in front of you and rolls 42 blocks: 20 damage and it carries foes along, then 14 more where it crashes. It climbs gentle slopes; a cliff breaks it. |
| World Shatter | 75 | 45 s | 150 | Gather everything in one punch. The sky ahead cracks, holds its breath and shatters: up to 40 damage within 22 blocks, the ground torn open, and three aftershocks of 6. |

## Swords

Swords are weapons anyone can carry, with or without a Devil Fruit. Each one is a 3D blade with its own way of being
held, its own stance, its own slashes and three skills of its own. Every sword has a grade, as in One Piece: the finer
the grade, the harder it cuts and the stronger its skills.

| Grade | Rank | Each hit | Skill damage |
|---|---|---|---|
| Saijō Ō Wazamono | Supreme Grade | 9 | ×1.25 |
| Ō Wazamono | Great Grade | 8 | ×1 |
| Ryō Wazamono | Skillful Grade | 7 | ×0.85 |
| Wazamono | Grade | 6 | ×0.7 |

- **Hold it** and its three skills open in the [skill menu](#the-skill-menu), just like a fruit's: crouch for the next
  one, use the sword to cast it. A transformation puts them away until you change back.
- You take its stance, which others see in third person; in first person you see the blade in your hand.
- **Hit to slash.** Every hit swings a slash of its own, and hits in a row (three, or four with Gryphon) end in a
  **finishing cut**. Each slash
  also cuts the foes just in front of you for 60% of the sword's damage. The finishing cut hits 130% of it in a wider
  arc, so it reaches the foes beside your target too, and throws them back.
- Sword skills follow the same rules against players as fruit skills. Sword hits don't count toward your fruit's
  mastery.
- A dropped sword floats over the ground in 3D, like a fruit.

### Wado Ichimonji

A white katana with a pale silver blade and a gold guard (sword id `wado_ichimonji`). Grade: **Ō Wazamono**.

- You hold it in both hands, the blade raised in front of you, and its white scabbard hangs at your hip.
- Its slashes: a diagonal cut down from the shoulder, a rising cut back along the same line, then a wide one-handed
  sweep.

Damage values are for its grade.

| Skill | Cooldown | Energy | What it does |
|---|---|---|---|
| Shishi Sonson | 10 s | 40 | Iai, Lion's Song: draw and dash up to 9 blocks in a single cut. A wall stops you short. A moment later every foe you passed takes 16 damage. |
| Sanjūroku Pondo Hō | 8 s | 35 | 36 Pound Phoenix: swing so hard that a crescent of cutting air flies 28 blocks where you look, cutting every foe on its way for 12 damage. Walls stop it. |
| Hiryū Kaen | 14 s | 50 | Flying Dragon Blaze: leap forward, then drive the blade down in a blazing arc. Every foe within 3.5 blocks of where you land takes 18 damage, is thrown back and burns for 5 seconds. No fall damage. |

### Gryphon

Red-Haired Shanks's saber (sword id `gryphon`): a long curved blade with a dark fuller and a crimson line, a guard of two
golden wings around a ruby, a knuckle bow and a black grip. Black and red haki crackles along the blade while you hold
it. Grade: **Saijō Ō Wazamono**, the finest.

One Piece has never given Gryphon a grade. This one, the details of the guard and the scabbard, and the Heaven Splitter are
TruePiece's own choices.

- You hold it low in one hand, at ease, the point toward the ground and its black and gold scabbard at your hip.
- **Stand still for 5 seconds** and you rest the blade on your shoulder, salute, lean on it with its point in the ground or
  spin it in your hand.
- Its slashes: a level cut, a rising backhand, a straight cut from above, then a full turn into a wide finishing cut. Each
  leaves a black and red crescent of haki.

Damage values are for its grade.

| Skill | Cooldown | Energy | What it does |
|---|---|---|---|
| Kamusari | 16 s | 60 | Divine Departure: gather haki in the blade and let it go in one swing. A black and red crescent about 12 blocks wide flies 40 blocks where you look and cuts every foe on its way for 27.5 damage. Where it stops it bursts: 15 damage within 6 blocks, under black lightning. |
| Haoshoku Haki | 24 s | 80 | Conqueror's Haki: the sky turns dark red, and half a second later your will bursts out 20 blocks around you in a dome of black lightning. Every foe takes 10 damage. Creatures with 40 health or less collapse for 8 seconds; stronger ones, and players of a lower level than yours, are slowed and weakened for 5. Players of your level or higher stand firm. |
| Heaven Splitter | 32 s | 105 | Raise Gryphon until a storm gathers above you, then split it. The cut runs 34 blocks ahead, 9 blocks high, for 22.5 damage, tears the ground open and parts the clouds, and black lightning strikes along it for 10 damage each. The ground heals: no block is changed. |

## Ships

### Copper Narwhal

A small two-masted pirate ship, TruePiece's own design: a teal hull with copper trim and engraved scrollwork, a narwhal
under the bow with a lantern on its horn, saffron fan-shaped sails, a pirate flag at the top of the mast, a ship's wheel
and **five seats** (item id `copper_narwhal`). The flags wave, the sails fill as it gathers speed, the wheel turns with
the captain's hands, the lantern glows at night, and it leaves a wake behind it.

Craft it at a crafting table:

| | | |
|---|---|---|
| Wool | Copper Lantern | Wool |
| Block of Copper | Oak Boat | Block of Copper |
| Planks | Planks | Planks |

- **Launch it:** stand at the edge of open water, face it and use the ship. It needs a stretch about 8 blocks long and
  3 wide, and it finds the nearest berth that fits.
- **Get aboard** like any boat. The first aboard has the wheel at the stern, and up to four more sit on the benches.
  The crew and the captain can use the skills that work while riding: pick them in the Logbook's Skill Book, because
  sneaking gets you off, and you step onto the deck.
- **Steer** by looking: push forward and the ship turns to where the captain looks and sails there, about 10 blocks a
  second at full speed. Push sideways to sail left or right of your look, pull back to back up, and let go to glide to a
  stop. When the captain leaves, the next in line takes the wheel.
- It stops at the shore, at other ships and at bridges too low for the crew, and breaks lily pads in its way.
- **Nothing can sink or damage it.** Left alone it stays moored where you leave it.
- **Pack it up** when it's empty: sneak and hit it, or use its page in the Logbook when you're within 64 blocks. It
  folds up and goes back to your inventory. Anyone may sail your ship, but only you (or an admin) can pack it up.
- **Lost it?** The Logbook's Ships page shows where each of your ships lies.
- Its cannons are decoration.

A dropped ship floats over the ground in 3D, like a fruit.

## Admiral Kizaru

The Marine admiral of light: a tall man in a yellow pinstripe suit and tinted glasses, his white coat draped over his
shoulders with 正義, "Justice", written down the back. It blows open when he attacks. He fights with **every skill of
the Pika Pika no Mi**, and he hunts players.

- **He appears by himself** on the surface, by day or night, on Easy difficulty or harder, in most biomes: never in the
  Nether, the End, oceans or mushroom fields. He's rare, and he never appears within 128 blocks of another boss. A
  pillar of light marks where he lands. Creative players also get his spawn egg, and `/summon truepiece:kizaru` works too.
- **At ease** he slouches with his hands in his pockets. Now and then he pushes up his glasses, strokes his goatee, looks
  at the light on his fingertip or yawns. **When he sees someone to fight** he takes one hand out and points a finger at
  them. As Pure Light he floats just off the ground, both hands open.
- **He's a boss** with 600 health and a boss bar. When he's close he kicks for 6 damage. Falls, lightning and freezing
  don't hurt him.
- **His body is light:** about one blow or arrow in three passes straight through him, one in two in Pure Light, and all
  of them while he flies. Skills always hit him.
- **Below 55% health he becomes Pure Light** for 40 seconds: he glows gold, moves faster, hits 40% harder and swaps to
  the skills of Pure Light. He can do it again a minute after it ends.
- **He can't use his skills in water.** Lead him into it for a chance to breathe.
- He goes after players and whoever hurts him, and his skills can catch players' pets too. He leaves villagers, animals
  and creative players alone.
- **He fights as a level 50.** Below that level he hurts you as if you were his equal, so a new player can stand up to
  him. Above it, your level protects you as usual.

| Skill | When he uses it | Damage on Normal |
|---|---|---|
| Pika Beam | From 3 to 36 blocks away. | 7.2, and 3.6 around where it lands |
| Light Kick | From 4 to 16 blocks away: he flashes next to you and kicks. | 8.4, and you're sent flying |
| Yata no Kagami | From 18 to 44 blocks away: he flies to you as an orb of light. | None |
| Yasakani no Magatama | From 5 to 26 blocks away: two seconds of pearls of light. | 3 for each pearl that hits |
| Blinding Flash | Within 10 blocks. | 2.4, with Blindness and Slowness II |
| Ama no Murakumo | Pure Light, within 6 blocks: three cuts of the sword of light. | 7.6, 8.4 and 12.6, then a wave of light |
| Speed of Light | Pure Light, from 6 to 44 blocks away: he rams through you as an orb. | 8.4 |
| Amaterasu | Pure Light, from 7 to 32 blocks away: he hurls a small sun. | 18.5 within 5.5 blocks, with fire |

In Pure Light his Pika Beam hits for 10.1 and each pearl for 4.2. On Easy his skills hit 25% softer and recharge
slower; on Hard they hit 25% harder and recharge faster.

**Beat him** and he leaves [his spoils](#what-bosses-drop): the **Pika Pika no Mi**, **Admiral Kizaru's Coat** and
treasure. Everyone who hurt him in the last minute gets **150 level XP** (times the world's level XP setting) and an
admiral in their Logbook's Records.

An admin can change how often he appears, or stop him completely, and how often he drops his fruit (Admin Panel →
World settings).

## Kaido of the Beasts

The Emperor of the Beasts: a towering pirate with a wild black mane, two great horns and a long beard, bare-chested
under a purple coat with a white fur collar, a dragon-scale tattoo down one arm, pale baggy trousers tied with a white
rope, and a spiked iron club over his shoulder. He fights with **every skill of the Uo Uo no Mi, Model: Seiryu**, and
his hybrid and his Azure Dragon are the same forms the fruit gives players.

- **He appears by himself** on the surface, by day or night, on Easy difficulty or harder, in most biomes: never in the
  Nether, the End, oceans or mushroom fields. He's rare, and he never appears within 128 blocks of another boss. A
  storm marks where he lands. Creative players also get his spawn egg, and `/summon truepiece:kaido` works too.
- **At ease** he stands with his club on his shoulder and a fist on his hip. Now and then he taps the club, plants it in
  the ground and looks around, strokes his beard or throws his head back and laughs. **When he sees someone to fight** he
  takes his fighting stance, the club held low behind him. His hybrid and his dragon stand and move like the fruit's.
- **He's a boss** with 900 health and a boss bar. When he's close he swings his club for 9 damage. Falls, lightning,
  freezing and fire don't hurt him.
- **Below 70% health he takes his hybrid form** for the rest of the fight: horns, blue scales and a dragon's tail. He
  grows stronger and faster, his blows hit for 11, his skills 20% harder, and he swaps to the hybrid's skills.
- **Below 40% health he becomes the Azure Dragon** for 40 seconds. He rises roaring into a storm, circles high above
  you and swoops over you for the Dragon Twister. His scales take the edge off every blow, and his skills hit 35%
  harder. Then he comes back down as the hybrid, and he can take to the sky again a minute after he lands. He needs
  open sky above him to transform.
- **On foot he can't use his skills in water.** Lead him into it for a chance to breathe.
- He goes after players and whoever hurts him, and his skills can catch players' pets too. He leaves villagers, animals
  and creative players alone.
- **He fights as a level 70.** Below that level he hurts you as if you were his equal, so a new player can stand up to
  him. Above it, your level protects you as usual.

| Skill | When he uses it | Damage on Normal |
|---|---|---|
| Bolo Breath | Within 7 blocks: a torrent of dragon fire. | 3.25 three times in a second, and you burn |
| Kaifu | From 4 to 24 blocks away: three crescent blades of wind. | 4.55 for each blade that hits |
| Flame Clouds | From 9 to 24 blocks away: he strides through the air on burning clouds, up to you. | None |
| Thunder Bagua | From 3 to 10 blocks away: he dashes in and smashes the ground with his club. | 7.8 within 4 blocks, and you're thrown back |
| Tatsumaki | From 6 to 22 blocks away: a tornado where you stand. | 1.95 every half second for 5 seconds, then 3.9 when it flings you |
| Ragnaraku | Hybrid, from 2 to 10 blocks away: he leaps high and crashes down. | 10.9 around where he lands, and you're thrown |
| Kamaitachi | Hybrid, from 4 to 22 blocks away: a wide fan of seven wind scythes. | 4.7 for each scythe that hits |
| Dragon Tail | Hybrid, within 4.5 blocks: he sweeps his tail around him. | 7, and you're knocked away |
| Bolo Breath: Full Power | Dragon, from 6 to 40 blocks away: a beam of dragon fire from the sky. | 8.8 every half second for 2 seconds, and you burn |
| Kamaitachi Rajin | Dragon, from 6 to 36 blocks away: five giant wind scythes charged with thunder. | 12.3 for each scythe that hits |
| Dragon Twister | Dragon, within 30 blocks: he flies over you and spins into a storm. | 4.4 every half second for 6 seconds, then 8.8 when it flings you |

In his hybrid form he also breathes Bolo Breath (3.9 a hit) and strikes with Thunder Bagua (9.4). On Easy his skills hit
25% softer and recharge slower; on Hard they hit 25% harder and recharge faster.

**Beat him** and he leaves [his spoils](#what-bosses-drop): the **Uo Uo no Mi, Model: Seiryu**, **Kaido's Coat** and
treasure. Everyone who hurt him in the last minute gets **250 level XP** (times the world's level XP setting) and an
emperor in their Logbook's Records.

An admin can change how often he appears, or stop him completely, and how often he drops his fruit (Admin Panel →
World settings).

## What bosses drop

Every boss drops his Devil Fruit, his coat and treasure when a player beats him.

| Boss | Devil Fruit | Coat | Treasure |
|---|---|---|---|
| Admiral Kizaru | Pika Pika no Mi | Admiral Kizaru's Coat | 8 to 16 emeralds, 4 to 8 gold ingots, 1 to 3 diamonds, 1 or 2 golden apples, 4 to 10 glowstone dust |
| Kaido | Uo Uo no Mi, Model: Seiryu | Kaido's Coat | 14 to 26 emeralds, 6 to 12 gold ingots, 3 to 6 diamonds, 1 or 2 netherite scrap, 1 to 3 golden apples, 3 to 6 blaze rods |

- The fruit always drops. An admin can make it rarer, or stop it, with a world setting for each boss.
- **The coats are clothes you wear** in the chestplate slot. They give 8 armour, never break and
  can be enchanted. Admiral Kizaru's is white with gold cuffs and 正義 down the back; Kaido's is purple with a white
  fur collar.
- A coat is a 3D model when you wear it, hold it or drop it. Its sleeves follow your arms and its tails fly out behind
  you when you run. A transformation puts it in your inventory and gives it back when it ends.
- Dropped coats, swords and fruits keep their enchantments and the names you gave them.

## Heavy effects

Every skill and every transformation has big effects of its own: forks of lightning, glowing cracks that cool into
scorched scars, shockwave rings racing over the ground, flying rubble and smoke, swirling storms, flames, speed lines
and a storm of fists for Gatling. Each fruit has its own colours: blue wind and thunder and orange fire for Seiryu, pink
blossoms and earth for Hito, rubber, black-and-red haki and the white of the Sun God for Nika, gold for Daibutsu,
yellow light for Pika, breaking glass for Gura and white steel for swords.

- They are always on, for everyone.
- They only appear where a player is within 96 blocks to see them.
- A limited number start each tick, so a fight with many skills at once doesn't slow the world down. The core of every
  effect always shows.

## The Logbook

Every player carries a **Logbook**, a leather-bound book with a gold compass on its cover. It's your TruePiece menu.
You get one on your last hotbar slot when you join. It can't be dropped and stays with you when you die. Move it
anywhere in your inventory, or put it away in its Settings.

- **Use** it to open it. **Aim** it at a player up to 8 blocks away to see their card instead.
- `/truepiece:fruit` and `/truepiece:logbook` open it too.

It opens as a real book on your screen, painted for TruePiece from cover to cover:

- **The first page** is a wanted poster with you on it, your level, HP, fruit and mastery. Beside it, a painted tile leads to
  each chapter.
- **Every other page** has a large picture on the left with its numbers on slips of paper below, and the text on the
  right with painted rows to open. Every fruit, form, skill, sword, ship and chapter has its own picture.
- The pages turn as you go on and back. **Back** is the ribbon at the bottom left, and the cross closes the book.
- It works by touch, with a mouse and with a controller.

| Chapter | What's in it |
|---|---|
| Devil Fruit | Your fruit's story, mastery, power, next unlock and forms. A form's page has its power, energy, time limit and skills, and a **Transform** button. **Get my power back** returns a lost power item. Without a fruit, it explains what fruits are |
| Skill Book | Every skill of your fruit, locked ones too, with its state: ready, recharging, active, for another form, or the mastery it unlocks at. Open one to read it, see its recharge and energy cost, and **pick it in the skill menu** |
| Swords | Every sword and its grade, and the grades from finest down. A sword's page shows its damage, skill power and skills; open a skill to read it and pick it in the skill menu |
| Ships | Every ship with its recipe and seats, where each of yours lies, how to sail, and a button to pack up one that's near |
| My Stats | Your level and level XP, HP, energy and how fast it comes back now, what the next level brings, how much of a mob's damage reaches you, and a switch for the HUD |
| Encyclopedia | A page for every Devil Fruit. A fruit's page stays blank until you hold one, eat one, or see the card of a player who has it. A filled page shows the fruit's forms, its skills and the mastery they need, and who has it online |
| Records | Skills used, skill damage dealt, foes and players defeated with your skills, admirals and emperors defeated, transformations, time transformed, highest mastery, fruits eaten, deaths and time played |
| Crew | Everyone in the world with their level, the strongest first. Fruits you haven't found stay secret until you open that player's card |
| Guide | How the skill menu, fruits, levels and energy, mastery, forms, swords and their grades, ships, Admiral Kizaru and Kaido, the sea and fighting players work, with this world's own settings, and the commands you can use |
| Settings | Carry a Logbook, play awakening cutscenes, show the TruePiece HUD, choose the camera of the Dragon Form |
| Admin Panel | Admins only, see [Admin](#admin) |

A player's card is their own page: level, HP, fruit, mastery, form, the swords they carry and their records.

## 3D fruits on the ground

- A dropped Devil Fruit turns into a spinning, bobbing 3D fruit that floats on water and shows its name when you look
  at it.
- Walk into it to pick it up (after a short moment, so you don't grab back what you just threw).
- It vanishes after 10 minutes on the ground.
- Dropped swords and ships do the same: a spinning 3D blade or a little ship with its name.

## Admin

Admins are operators, or players with command permission level Game Directors or higher. They see an **Admin Panel**
on the first page of the Logbook (or use `/truepiece:admin`):

- **Players:** everyone online with their fruit and mastery. A player's page can give them a Devil Fruit item, grant or
  swap a fruit's power (a swap asks first), set their level or mastery, make all their skills ready again, and take their
  fruit, optionally dropping it at their feet. An admin who aims their Logbook at a player gets **Manage this player** on
  the card.
- **Devil Fruits:** every fruit and who has it online. Give yourself one, give one to a player, or grant its power.
- **Swords:** every sword, its grade and who carries it online. Give yourself one or give one to a player. A player's
  page can give them a sword too.
- **Ships:** give yourself a ship or give one to a player.
- **World settings:** the settings below.

Commands (none need cheats):

| Command | Who | What it does |
|---|---|---|
| `/truepiece:fruit` | everyone | Opens your Logbook |
| `/truepiece:logbook` | everyone | Opens your Logbook |
| `/truepiece:admin` | admins | Opens the admin panel |
| `/truepiece:givefruit <players> <fruit>` | admins | Gives the fruit item (dropped at their feet if their inventory is full) |
| `/truepiece:givesword <players> <sword>` | admins | Gives the sword (dropped at their feet if their inventory is full) |
| `/truepiece:giveship <players> <ship>` | admins | Gives the ship as an item (dropped at their feet if their inventory is full) |
| `/truepiece:setfruit <players> <fruit>` | admins | Gives the fruit's power directly, replacing any other |
| `/truepiece:mastery <players> <1-100>` | admins | Sets the mastery of players who have a fruit |
| `/truepiece:level <players> <1-100>` | admins | Sets players' level, which sets their max HP and energy, and fills both |
| `/truepiece:removefruit <players>` | admins | Takes the fruit's power away |
| `/truepiece:info <players>` | admins | Shows each player's level, fruit and mastery |

Fruit ids for the commands: `seiryu`, `hito`, `nika`, `daibutsu`, `pika`, `gura`. Sword ids: `wado_ichimonji`, `gryphon`. Ship ids:
`copper_narwhal`.

Settings (Admin Panel → World settings, saved with the world):

| Setting | Default | Range or notes |
|---|---|---|
| Mastery XP multiplier | 1 | 0.5 – 5 |
| Fruit damage against players | 0.6 | 0 – 1.5 |
| Dragon flight speed | 1 | 0.5 – 2 |
| Dragon form time in seconds (0 = no limit) | 120 | 0 – 600 |
| Monster Point time in seconds (0 = no limit) | 45 | 0 – 300 |
| Gear Fourth and Fifth time in seconds (0 = no limit) | 60 | 0 – 300 |
| Great Buddha time in seconds (0 = no limit) | 60 | 0 – 300 |
| Pure Light time in seconds (0 = no limit) | 90 | 0 – 600 |
| Lose your fruit when you die | off | The fruit drops where you fell |
| The sea drains fruit users | on | |
| Fruit moves can hurt players | on | The world's PvP rule must be on too |
| Play the Gear Fifth awakening cutscene | on | Each player can also switch it off in their Logbook |
| Give every player a Logbook | on | Off takes every Logbook away; `/truepiece:fruit` still opens it |
| Show the TruePiece HUD (HP, energy and hunger bars) | on | Off brings back the vanilla bars for everyone. Each player can also hide it in their Logbook |
| Skill energy cost (0 = skills are free) | 1 | 0 – 2 |
| Energy regeneration speed | 1 | 0.5 – 3 |
| Level XP multiplier (0 = levels never change) | 1 | 0 – 10 |
| Ship speed | 1 | 0.5 – 2 |
| Admiral Kizaru's natural spawn chance in percent (0 = never) | 100 | 0 – 100. A share of the times he would appear |
| Chance Admiral Kizaru drops the Pika Pika no Mi, in percent | 100 | 0 – 100 |
| Kaido's natural spawn chance in percent (0 = never) | 100 | 0 – 100. A share of the times he would appear |
| Chance Kaido drops the Uo Uo no Mi, Model: Seiryu, in percent | 100 | 0 – 100 |

## Playing with other add-ons

- TruePiece doesn't replace the player entity.
- To show an empty hand in first person, it adds one condition to Minecraft's first-person render controller
  (`controller.render.player.first_person`). Another pack that replaces that same controller would undo it.
- The HUD is added to Minecraft's HUD screen. Only while it shows, the script hides the vanilla hearts, hunger and armour
  and the coordinates and chat start lower.
  A pack that rebuilds the HUD screen may hide TruePiece's bars: hide the TruePiece HUD in the Logbook's Settings (or
  for everyone in the world settings) and the vanilla bars come back.
- The HUD gets its numbers from the script through the screen's title, which it never shows. Titles from other
  add-ons still show, but a change to your bars can end one early.
- The Logbook's book is drawn in Minecraft's own form screen (`server_form`). Forms of other add-ons keep the look they
  had. If another pack rebuilds that screen and wins, the Logbook still works as a plain list of buttons.
- Everything else uses its own `truepiece:` names.

## Coming later

- More Devil Fruits and more swords of every grade.
- More fruits and swords to find in the world (for now, admins hand them out and bosses drop their own fruit).
- More enemies to fight.

## For developers

- Every model, texture, icon, particle and sound is generated by the Python tools in `tools/` (Pillow and numpy; the
  score also needs ffmpeg). Change the generator and re-run it, never the generated files.
- `tests/run.sh` runs the script tests against a mock of the game's API.
- `build.sh` builds `dist/TruePiece_v<version>.mcaddon`.
- The repository's `CLAUDE.md` describes the generators and the systems in detail.
