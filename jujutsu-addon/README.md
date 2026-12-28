# True Jujutsu

An original Jujutsu add-on for Minecraft Bedrock, made by **errorlegend** (Discord: **errorlegend_**).

It is a new add-on, built from nothing. It shares no models, textures, sounds, scripts or ids with Jujutsu Legacy, and
both can be installed side by side. "True Jujutsu" is a working title.

**Needs Minecraft 1.26.70 or newer.** Open `dist/TrueJujutsu_v0_6_0.mcaddon`, then turn on both packs in the world's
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

The wheel is real. He learns from what hurts him, in five kinds: blows, projectiles, fire, explosions and sorcery.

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
| **My Record** | Damage dealt and taken, your hardest blow, victories, your fastest victory, defeats, and how often you made his wheel turn. Your path has a page of its own |
| **Seals** | Twelve deeds, stamped in red with the day you earned them |
| **Sorcerers** | Everyone in the world, their path, their seals and their numbers |
| **Guide** | The two paths, cursed energy, your bars, meeting him, the fight, his skills, beating the wheel, seals and the Record |
| **Settings** | Carry the Record, show skill names, announce new seals |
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
them choose their path again. The rules:

| Rule | Choices |
|---|---|
| **Skill damage** | Half, **Normal**, Heavy (×1.5), Double |
| **Skill pace** | Slow, **Normal**, Fast: how long he waits between skills |
| **Adaptation** | **On**, Off |
| **Sorcerers and curses** | **On**, Off: nobody is asked, and the gifts rest |
| **Gifts use cursed energy** | **On**, Off: the gifts are free, and the bar stays full |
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
python3 gen_book.py --preview book.png
python3 gen_wheel.py --preview wheel.png
python3 gen_drops.py --preview drops.png
cd ..
tests/run.sh
./build.sh
```
