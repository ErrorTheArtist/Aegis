# True Jujutsu

An original Jujutsu add-on for Minecraft Bedrock, made by **errorlegend** (Discord: **errorlegend_**).

It is a new add-on, built from nothing. It shares no models, textures, sounds, scripts or ids with Jujutsu Legacy, and
both can be installed side by side. "True Jujutsu" is a working title.

**Needs Minecraft 1.26.70 or newer.** Open `dist/TrueJujutsu_v0_9_0.mcaddon`, then turn on both packs in the world's
settings.

## The two paths (岐路)

The first time you enter a world with this add-on, the screen is torn in two by a slash of light: on one side the moonlit
**Jujutsu Sorcerer** (呪術師), on the other the blood-red **Cursed Spirit** (呪霊). Pick a side to read what it gives you, go
back to compare, and confirm. Then you awaken: the camera steps in front of you, your whole body plays it, and the name of
your path is painted in the air behind you.

| Path | Gift | What it does |
|---|---|---|
| **Jujutsu Sorcerer** | Reinforced Body | Blows hurt you 20% less, Mahoraga's skills too |
| | Black Flash | 1 blow in 20 lands 2.5 times as hard, in black lightning |
| | Exorcist | Your blows wound the undead 25% more |
| **Cursed Spirit** | Regrowth | Heal a heart every 4 s once nothing has hurt you for 5 s |
| | Night Born | At night: see in the dark, move faster and strike 25% harder |
| | Burned by Light | The Sword of Extermination wounds you twice as deeply |

- **Once, for good.** Your path is saved with you. It shows in the Record, under My Record, and next to your name in
  Sorcerers. Only an operator can let someone choose again.
- **Take your time.** Nothing can hurt you while you choose (for two minutes at most) or while you awaken.
- **If you close the screen,** nothing is chosen. It comes back a few seconds later, or type `/jujutsu:path`.
- **Players of an older version** are asked the next time they join.
- In a narrow place, in water or while riding, you awaken without the camera.
- "Blows" are hits by hand or with a weapon, not arrows, fire or falls. "Night" is night in the Overworld.

## The Gojo clan (五条家)

A Jujutsu Sorcerer is born into a clan, and a clan's technique is in its blood. The first one is the **Gojo clan**, and its
technique is **Limitless** (無下限). A few seconds after you awaken, you are born into it: a blue star and a red one circle
above you, meet, and burst into violet light, and the clan's name is painted in the air.

- **For now every sorcerer is born a Gojo,** because it is the only clan. Sorcerers of an older version are born the next time
  they join. Cursed Spirits have no clan.
- **The Six Eyes** (六眼): 1 sorcerer in 10 is born with them. The others open them by defeating Mahoraga. With them every skill
  costs half, and cursed energy comes back 25% faster.

### Limitless

The six skills come to your inventory. **Hold one and use it**, and aim with your eyes: there is nothing else to press. Your hand
stays empty while you hold a skill, and your arms and body play each one. Damage is before armour, and players take 40% of it.

| Skill | What happens | Damage | Reach | Energy | Recharge |
|---|---|---|---|---|---|
| **Infinity** (無限) | A shell of space opens around you. Nothing reaches you: blows, skills, explosions, falls, fire, water and poison all stop, arrows hang in the air, and monsters close to you slow down. It lasts until you use it again | – | Yourself | 10 | 2 s |
| **Blue Step** (瞬移) | Space folds, and you stand where you were looking. You land softly | – | 24 blocks | 12 | 3 s |
| **Lapse: Blue** (蒼) | A star that drags in everyone within 8 blocks, and what lies on the ground. It follows your eyes for 3 seconds, then collapses | 3 every half second, then 12 | 10 blocks | 30 | 10 s |
| **Reversal: Red** (赫) | A bolt from your fingertip that bursts and throws everyone away | 22 in the middle, 11 at the edge | 34 blocks | 25 | 6 s |
| **Hollow Purple** (茈) | Blue in one hand, Red in the other. Joined, they erase whatever stands in their way. It takes 2 seconds, and passes through walls | 44 | 42 blocks | 60 | 30 s |
| **Unlimited Void** (無量空処) | Your domain: a black sphere closes, and everyone in it stands in an endless void under a black hole. Nobody but you can move, strike or use a skill for 8 seconds | 4 a second | 13 blocks around you | 80 | 90 s |

- **Infinity** is unlimited. It never runs out, what it stops costs nothing, and your energy comes back while it is open. Nobody's
  skills can push or pull you either. Only three powers pass it: **a domain**, Mahoraga's **World-Severing Slash**, and **Mahoraga once
  his wheel has turned for Infinity**. The world itself has the last word: starving, falling out of the world and `/kill` still count.
- **Unlimited Void has no walls and no way out.** However far you walk, there is no edge, and nothing takes anyone out: no ender
  pearl, no Blue Step, no portal, no command. It ends for you when the domain closes, or when you die. That holds for Mahoraga too:
  his wheel only turns for it afterwards. The domain closes after 8 seconds, or at once if its master dies or leaves the game.
- Everyone then stands where they were caught, and what the dead dropped inside lies where they were taken. Afterwards the master's
  technique is burnt out: no skill of theirs works for 15 seconds.
- **It opens as a film** of 29 seconds with its own original music: the hand sign, an eye that opens, a tunnel of stars, the black hole,
  and everything there is to know. You and every player you caught see it. Nobody can be hurt and nothing moves until it ends; then
  the 8 seconds begin.
  - **Sneak to skip it.** When the master skips, it ends for everyone and the domain is open at once. When someone caught skips, only
    their own film ends.
  - Switch it off under **Cutscenes** in the Record's Settings: your domains then open in a second. Operators can switch it off for
    the whole world. It also opens in a second when there's no room for a camera, in water or while riding.
- The domain needs open sky far above you (in the Nether, the bedrock roof), and at least 120 blocks between two domains.
- Your skills hit monsters, animals, villagers and players who can be hurt. They leave your own tamed animals, and players when the world's
  PvP is off, alone. Purple and Red break the ground only in looks: none of your blocks is ever changed.
- **The skills can't be lost:** they stay with you when you die and can't be dropped. The Record explains each one, and there you can
  put away the ones you don't want to carry.

## Your bars, hotbar and inventory

The hearts, the hunger icons and the armour icons are gone. The top left corner shows everything instead:

- **The emblem** is your path's: the sorcerer's talisman in blue flame, or the curse's maw in red flame. The ring around it
  fills toward your next level, and the board below it holds the level.
- **HP** is shaped like a blade. It turns green while you're poisoned and grey while you wither, gets a golden rim while
  absorption shields you, and glows red when you're nearly dead. What you just lost stays pale for a moment.
- **CE** is your cursed energy: blue for a sorcerer, violet for a curse. A Black Flash strikes through it. Without a path it
  is tied shut with a paper seal (封).
- **Hunger** is the third bar, with a rice ball in front of it. It glows while saturation keeps you fed. Armour is the number
  beside it.
- **The hotbar, the experience bar, the air bubbles, a mount's hearts and jump bar** are lacquer and gold too, and cursed flame
  licks around the slot you hold.
- **The inventory** (press E, or the three dots on a phone) is washi paper, lacquer and gold, with a painted scene behind you.
  A crafting table opens the same screen, so it matches. Chests, furnaces and everything else look as they always did.
- **The boss bar** is the game's own.
- The bars hide in creative and spectator mode, like the game's own, and while you awaken.
- The top right corner always says whose add-on this is.

### Cursed energy

Everyone with a path has 100, and 10 more for each seal they earn (up to 220). The gifts run on it:

| Gift | Cost |
|---|---|
| Reinforced Body | 4 for each blow it softens |
| Exorcist | 3 a blow |
| Regrowth | 10 a heart |
| Night Born | 3 for each stronger blow |

The skills of Limitless cost what their table says.

- **Black Flash** costs nothing and gives 25 back.
- **It comes back** by itself: 3 a second in a fight, 6 a second after 5 seconds without a blow given or taken. A curse's
  returns half as fast again at night.
- **When it's empty,** the gifts above rest until there is enough again. A new life starts with a full bar.

## Divine General Mahoraga

He stands 4.2 blocks tall, with the golden wheel turning above him.

- **Meeting him:** call him with his wheel (below), or use `/summon jujutsu:mahoraga`. He doesn't appear in the world by
  himself yet.
- **Health:** 800, with a boss bar.
- **Fighting:** he hunts players within 32 blocks and roars when he finds one. He attacks in a cycle of three: a blade
  slash from above, a wide backhand slash and a left-handed ground smash. Each winds up for half a second before
  it lands.
- **Damage:** 16 on Normal, before armour.
- **He can't be knocked back,** falls don't hurt him, and he climbs one-block steps without jumping.
- **Reward:** 500 experience for the player who lands the last hit, and he leaves his wheel behind.

### Mahoraga's Wheel

A golden wheel that floats and turns above your raised palm. It replaces the old summoning egg: eggs from version 0.3.0 and
earlier are gone from the add-on.

- **Getting one:** the creative inventory, `/give @s jujutsu:divine_wheel`, or beating Mahoraga.
- **Using it:** hold it and use it on open ground. It flies up from your hand, grows, turns seven notches over a seal on the
  ground, and he lands 9 blocks in front of you, facing you. He waits a moment before his first skill.
- **It is spent** when it leaves your hand, except in creative. If there is no room or no ground in front of you, nothing is
  spent and you're told why.

### Everything is 3D

Every item of this add-on is a 3D model in the hand, and on the ground too: a dropped wheel hovers and turns over a glowing
seal. Walk into it to take it. It floats on water and lava, keeps the name you gave it and stays for ten minutes. The Jujutsu
Record never lies on the ground, because it can't be dropped.

### His skills

His name for a skill shows above the hotbar as he starts it. He picks the ones that suit the distance, about every 3 to 5
seconds, and faster below half health. Damage is before armour on Normal; Easy is ×0.6 and Hard ×1.4.

| Skill | What happens | Damage | Reach | Recharge | How to get away |
|---|---|---|---|---|---|
| **Sword of Extermination** | The blade ignites in holy light, grows over eleven blocks long and comes down, splitting the ground in a line | 26, ×2 to the undead and Cursed Spirits | 0–14 blocks | 12 s | Step to the side of the line |
| **World-Severing Slash** | The sky goes dark, and he throws a cut that tears space open as it flies | 22 | 6–32 blocks | 14 s | Step aside, or put a wall between you |
| **Revolving Blade** | Two full turns with a blade of light, and a wall of wind | 15 a turn | 0–9 blocks | 10 s | Run out of the ring on the ground |
| **Heaven's Fall** | He leaps some ten blocks up and falls, blade first, onto the golden ring | 26 in the middle, 9 at the edge | 8–30 blocks | 14 s | Leave the ring before he lands |
| **Uproot** | He tears a boulder out of the ground in front of him and throws it where you're heading | 20 for a direct hit, 12 near it | 9–34 blocks | 12 s | Change direction, or put a wall between you |
| **Judgement of the Wheel** | A golden wheel opens in the sky. At each of its eight notches pillars of light fall, and then all of its light comes down at once | 14 a pillar, 30 for the end | 0–30 blocks | 48 s | Watch the rings on the ground. Only below half health |

- The ground breaks in its own material: grass, stone, sand, snow, netherrack, end stone or deepslate. On water he raises
  spray instead. Broken ground fades by itself: no real block is ever changed.
- His skills hit players, tamed pets and whoever attacked him in the last 30 seconds. Other animals and villagers are safe.
- Under a low roof he leaves out Heaven's Fall and Judgement of the Wheel.
- To see one on demand: `/scriptevent jujutsu:skill extermination` (or `severance`, `whirl`, `descent`, `uproot`,
  `judgement`, `adapt`). The nearest Mahoraga within 64 blocks uses it. It needs cheats.

### Adaptation

The wheel is real. He learns from what hurts him, in kinds: blows, projectiles, fire, explosions and sorcery (Blue, Red, Purple and
the Void). An Infinity that stops his blows is one more: each turn for it lets more of them through.

- After 90 damage of one kind he stops, the wheel turns one notch, and he takes **30%** less from that kind. The second
  time it is **55%**, the third **80%**. Each turn heals him 5%.
- Adapting to one kind wears down what he learnt of the others by one step. **Change weapons to beat him.**
- He remembers after you leave and come back.

## The Jujutsu Record (呪術録)

A book every player carries, with everything about you and Mahoraga in it. It opens on a screen of its own: a lacquered
book with washi pages, brushwork, a turning golden wheel, moving prints of his skills, ribbons and red seal stamps.

- **Opening it:** hold the Record and use it, or type `/jujutsu:record`. The command needs no cheats.
- **Keeping it:** it takes the last free hotbar slot, stays with you when you die and **can't be dropped**, not even a copy
  from `/give`. If one ends up on the ground anyway, it goes straight back to its slot. It isn't in the creative inventory,
  since everyone already has one. If you'd rather not carry it, switch it off in its Settings.

| Chapter | What it holds |
|---|---|
| **Mahoraga** | What he is, his six skills (a moving print, the numbers, how to get away, how often you saw it and were hit) and how he adapts. Near one, *The wheel now* shows what he has learned |
| **My Record** | Damage dealt and taken, your hardest blow, victories, your fastest victory, defeats, and how often you made his wheel turn. Your path has a page of its own, and so has your clan: its skills (a moving print, the numbers, a hint, carry it or put it away) and the Six Eyes |
| **Seals** | Twelve deeds, stamped in red with the day you earned them |
| **Sorcerers** | Everyone in the world, their path, their seals and their numbers |
| **Guide** | The two paths, cursed energy, the clans, domains, your bars, meeting him, the fight, his skills, beating the wheel, seals and the Record |
| **Settings** | Carry the Record, show skill names, play cutscenes, announce new seals |
| **Operator** | For operators only (see below). Everyone else sees Credits there |

### The twelve seals

| Seal | | The deed |
|---|---|---|
| **First Meeting** | 遇 | Stand within 24 blocks of Mahoraga |
| **First Blood** | 傷 | Wound Mahoraga |
| **The Wheel Turns** | 輪 | Hurt him the same way until his wheel turns and he adapts to you |
| **Breaker** | 破 | Change weapons. Make him learn something new and forget part of what he knew |
| **Unsevered** | 断 | Be the target of World-Severing Slash, and let it cut nothing of yours |
| **Clear Sky** | 天 | Be the target of Heaven's Fall, and leave the ring unharmed |
| **Verdict** | 裁 | Live through the whole Judgement of the Wheel |
| **Six Witnessed** | 六 | See all six of his skills with your own eyes |
| **Subjugation** | 勝 | Defeat Mahoraga |
| **Alone** | 独 | Defeat Mahoraga with no other player wounding him |
| **Swift Blade** | 速 | Defeat Mahoraga within three minutes of the first blow |
| **Ten Thousand** | 力 | Deal 10,000 damage to Mahoraga, over all your battles |

### For operators

The Operator chapter summons Mahoraga, makes the nearest one use a skill, sends him away and changes this world's rules. A player's page there lets
them choose their path again, gives or takes a clan, and opens or closes the Six Eyes. The rules:

| Rule | Choices |
|---|---|
| **Skill damage** | Half, **Normal**, Heavy (×1.5), Double: his skills and the sorcerers' |
| **Skill pace** | Slow, **Normal**, Fast: how long Mahoraga waits between skills |
| **Adaptation** | **On**, Off |
| **Sorcerers and curses** | **On**, Off: nobody is asked, and the gifts rest |
| **Gifts and skills use energy** | **On**, Off: they are free, and the bar stays full |
| **The Unlimited Void film** | **On**, Off: domains open in a second |
| **Everyone has the Record** | **On**, Off (the command still opens it) |

### With other add-ons

The Record and the choice of a path draw their own screens and leave every other menu as it was. They do so by changing one part of
`ui/server_form.json`: if another add-on changes the same part, the one higher in the list of packs wins. If they lose, they still open and
work, as a plain list of buttons.

The bars and the inventory change parts of `ui/hud_screen.json`, `ui/inventory_screen.json` and `ui/inventory_screen_pocket.json`. Another
pack that changes the same parts can hide or move them; put True Jujutsu above it in the list of packs. The bars travel in the game's
title text, so a title from another add-on or from `/title` is replaced as soon as a bar moves.

## For developers

Everything visible is generated by the Python tools in `tools/`:

```
cd tools
python3 gen_mahoraga.py
python3 gen_effects.py
python3 gen_particles.py
python3 gen_limitless.py
python3 gen_void.py
python3 gen_film.py
python3 gen_score.py
python3 gen_path.py
python3 gen_record.py
python3 gen_inventory.py
python3 gen_hud.py
python3 gen_book.py
python3 gen_wheel.py
python3 gen_drops.py
python3 gen_pack.py
python3 preview.py -o mahoraga.png
python3 stage.py -o skills.png
python3 path_poses.py --preview poses.png
python3 limitless_poses.py --preview limitless.png
python3 gen_book.py --preview book.png
python3 gen_wheel.py --preview wheel.png
python3 gen_drops.py --preview drops.png
cd ..
tests/run.sh
./build.sh
```
