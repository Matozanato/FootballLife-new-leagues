# GigaPack by MatoZanato 1.0 (Football Life 2027)

A big ready-made world for **Football Life 2027**: **317 leagues and 5,239 clubs**, with their kits,
crests, logos and scoreboards. One zip, installed by FL Mod Studio, no Build needed. Free.

## Downloads (you need both)

| File | Link | md5 |
|---|---|---|
| FL Mod Studio 0.4.1 | [GitHub release](https://github.com/Matozanato/FootballLife-new-leagues/releases/tag/modstudio-0.4.1) (`FL26ModStudio-0.4.1.zip`) | `d65f0bf516d9086fe703e92e0ca387a0` |
| GigaPack 1.0 (about 6.3 GB) | [MediaFire](https://www.mediafire.com/file/f6vthj3k0i0gers/GigaPack-1.0.zip/file) | `bbe4637e1bf1e7e49400869fcdb812d1` |

The only official downloads are these and the GigaPack post on our [Discord](https://discord.gg/StQqtk3G3M).

## Install, step by step

About 15 minutes. **Read each step to the end before you click.** Do them in this order and don't
skip one. If you see something else than **You should see**, stop there and look in
[Most common mistakes](#most-common-mistakes).

> **The three rules people break most:**
> 1. **Don't unzip GigaPack.** Mod Studio reads the zip itself. Unzipped folders copied into the
>    game do not work.
> 2. **Start a NEW Master League** (New game). Continue on an old career never gets the new leagues.
> 3. **Start the game with Mod Studio's green Start the game button** (or FL27's launcher), not by
>    double-clicking `FL_2027.exe`.

### Before you start: check these four things

1. **Football Life 2027 with update 1.2** is installed and starts normally: start it once to the
   main menu, then close it. (Mod Studio 0.4.1 was tested on 1.2.)
2. **Free space:** the zip is about 6.3 GB, and installed the world takes about 7.5 GB more on the
   disk of the game. Keep at least 15 GB free there.
3. **Both downloads are complete.** Right-click `GigaPack-1.0.zip` → **Properties**: the size must
   be about **6.28 GB** (6,750,536,745 bytes). Smaller means the download stopped: download it
   again. To be sure, open **Command Prompt** in the folder of the zip and type
   `certutil -hashfile GigaPack-1.0.zip MD5`: it must show `bbe4637e1bf1e7e49400869fcdb812d1`
   (the md5 in the table above).
4. **Close the game and its launcher.**

### Step 1. Mod Studio

1. Right-click `FL26ModStudio-0.4.1.zip` → **Extract All...** → **Extract**, into a folder of its own
   (for example `Documents\FL26 Mod Studio`). This zip (Mod Studio) you DO unzip; GigaPack you don't.
2. Open that folder and double-click `FL26ModStudio.exe`. Don't run it from inside the zip, and
   don't move `FL26ModStudio.exe` out of its folder (`_internal` and `pack` must stay next to it).
3. If Windows says "Windows protected your PC": **More info** → **Run anyway**.

**You should see:** the Mod Studio window opens.

### Step 2. Tell Mod Studio where your game is

1. Click **5. Settings** → **Browse...**.
2. Pick the folder that has `FL_2027.exe` in it (the game's main folder, not `SiderAddons` and not a
   folder inside it) → **Use this folder**.
3. The first time, Mod Studio unpacks the game's tables: a minute or two. Wait.

**You should see:** a green line `Found: FL_2027.exe, Sider in ..., sider.ini.` A list with • in
front instead says what is wrong with that folder: you most likely picked the wrong one.

### Step 3. Install GigaPack (don't unzip it)

1. Click **1. Home** → **Import a world zip**.
2. Pick `GigaPack-1.0.zip` (the zip itself, as you downloaded it) → **Install the world**.
3. Had a GigaPack beta in? It asks to replace it: **Yes** (your saves are not touched).
4. **Wait.** This is a big world: it takes a while, and the Mod Studio window can stop responding
   for a moment. **Don't close it**, it finishes by itself.

**You should see:** `✓ Ready to play: press Start the game and start a new Master League`, and a
window **Ready to play** with a list of ticks. No Build is needed. If it says **Almost ready**, it
lists what to fix: do what it says.

Mod Studio can show you these steps too: **Help** → **Install a Modpack, step by step**.

### Step 4. Play

1. Click the green **Start the game** at the top right of Mod Studio. Wait for the game's menu.
2. **Master League** → **New game** (not Continue).
3. At **Select Team**, scroll: the new leagues are under their countries. Pick a club and play.

A new career takes about a minute longer to start than in the plain game, and each day a few
seconds more. That is normal with 317 leagues.

### Most common mistakes

| What happened | What to do |
|---|---|
| You unzipped GigaPack and copied its folders into the game | Delete the folders you unzipped and copied (Mod Studio doesn't know about them), keep `GigaPack-1.0.zip`, and do [Step 3](#step-3-install-gigapack-dont-unzip-it). Not sure what you copied where? Open a ticket (below) before you delete anything. |
| No new leagues at Select Team | You continued an old career. Start a **new** Master League (**New game**). A career started before GigaPack (or on a GigaPack beta) never gets the new leagues. |
| You double-clicked `FL_2027.exe` | Close the game and start it with the green **Start the game** in Mod Studio (or FL27's launcher). |
| `... is not a world zip, a league package or the NewLife Database` | You picked the wrong file, or the zip is broken. Check its size and md5 ([Before you start](#before-you-start-check-these-four-things), point 3) and download it again if they don't match. |
| `Not enough room for the copy of ...` | Free space on the disk it names (see point 2 above), then **Install the world** again. |
| `There is no sider.ini in SiderAddons.` | Mod Studio is pointed at the wrong folder. Do [Step 2](#step-2-tell-mod-studio-where-your-game-is) again and pick the folder with `FL_2027.exe`. |
| Mod Studio's window stopped responding during the install | Don't close it. A world this big takes a while; it goes on by itself. |
| **1. Home** says another mod or a DLL stopped one of our modules | Do what it says: it names the module or the DLL (for example `dinput8.dll`) and what to move out of the game folder. |
| The game crashes when it starts | Start it once more with **Start the game**. Still crashing: **Game** → **Start the game without mods (safe mode)...** to see if the game itself works, then open a ticket (below). |
| Your old career (from before GigaPack) is gone | It is kept with the world it was made in: **2. My world** → **Activate** on that world's card brings it back. |

**Back to the plain game:** **Game** → **Put Sider back as before Mod Studio...** Nothing is deleted.
Your careers stay with the world they were made in.

**Updating from a GigaPack beta?** Same steps with the new Mod Studio and the new zip, then a new
Master League.

More detail: [Install a ready pack](../guides/en/install-a-pack.md).

## What GigaPack can't do (yet)

- FL27 only: Mod Studio won't put it into Football Life 2026.
- **No SmokePatch face pack.** GigaPack doesn't include SmokePatch's face pack (real player faces):
  that is SmokePatch's work, not ours. If you want it, get it from SmokePatch and install it
  separately.
- Only a NEW Master League gets the new leagues. A career you started before (also on a GigaPack
  beta) doesn't.
- Real kits for 600 clubs in 58 leagues ([the list](gigapack-real-kits-1.0.md)). Every other club
  wears a kit Mod Studio draws in its colours, and on those the player's name sits under the
  number (fixed in the next version).
- Loading takes longer than in the plain game (a new career about a minute more, each day a few
  seconds more).
- The Mod Studio window can freeze for about 2 s (Check the plan or the start of a Build when Mod
  Studio is in another language, the first read of a big zip), then goes on. Don't close it.

## Known issues

- In another language, two status lines of Make it editable stay in English.
- FL27, Become a Legend in a very big world: one report of an empty league Calendar and another
  competition's result screen (not seen in our careers).
- FL27: the two legs of the 3rd European qualifying round are five days apart (Thursday, then
  Tuesday): a full week doesn't fit before FL27's league phase.
- FL27: in the AFC Champions League group stage two clubs from the same country can still land in
  one group (seen once in our test season, 1 of 8 groups).
- After Make it editable + Build, an updated world lists thousands of untouched files as "added or
  changed" (your own files are kept).
- After an Update, a club you edited can leave its old kit folder ("... EDIT") behind.

All of Mod Studio's known issues: [known issues](known-issues.md).

## Tested

**Tested in game on this exact build** with GigaPack 1.0: a new Master League in Poland through two
season ends. European competitions, promotion and relegation and the season calendar work.

**Not confirmed on this build** (automatic tests or an older build only; tell us what you see):

- Kick Off with our leagues: kits to pick, the league's scoreboard and badge
- league cup and third cup on the days set in My world
- European play-off and league phase dates
- club budgets, fans, TV money and sponsors from the pack
- numbers and names on drawn kits, varied boots and gloves
- light and dark competition logos, the trophy ceremony with the real trophy
- Select Team: every new club has its own squad; no player twice in the world
- League Info "Lower League" for a league in the middle of a pyramid
- leagues without 20 clubs: number of matchdays
- Cup mode with our cups, Edit mode save + restart
- a club without a kit while Kit Server is on
- switching careers between worlds (last checked on beta 4)

## Problems?

On our [Discord](https://discord.gg/StQqtk3G3M): **#support** → **Open a support ticket** in the
pinned post, with your `sider.log`, `sider.ini` and a screenshot. Read the pinned post first, most
answers are there.

## Credits

Thank you:

- **evannoteven**: USL Championship kits and club crests
- **Franshu**: Serbian Superliga and Prva Liga club crests, Prva Liga kit designs
- **Yanis**: Belarusian club crests and kits
- **b2y6421**: club crests of Al-Arabi and Al-Njoom
- **djinn6988**: Bangladesh Football League kits and sharper club crests for the Bangladesh and
  Indian top leagues
- **Tysonche35**: Srpska liga club crests
- **Thunder105**: SuperSport HNL scoreboard
- **olmosjr23**: kits of 153 South and Central American clubs
- **Conmegol patch**: some of the South American kits are converted from it. If you made them and
  want them out, tell us
- **_jibibi01**: the tool that converted many of the kits
- **Vicentico**, **Momopool**, **vmican**: more club crests

Also in the pack: **Marijanica98** / **Balkan PES Patch**, **joaako1602**, **SmokePatch** (trophy
cinematics, scoreboards), **Hdv179**, **AHMED**, **Micarodvzla22**, **Dolokhov**, **mich._.alko**,
**mkgunner**, **konsel0532**, **rwee_42432**, **alessandroo2**, **Simone73042**.

Thanks also to **kacemnacer68** for ML Fast Forward, which ran all our test seasons.

If we forgot you or got your part wrong, tell us (on the Discord, or open a ticket in #support) and
we'll add you right away.

## Licence

GigaPack by MatoZanato is free. It contains work from many different authors (kits, crests, logos,
faces, league data), shared with us for free use. Repacking, reuploading or selling GigaPack, or any
part of it, is not allowed without our explicit permission. If you paid for it, you were scammed.
