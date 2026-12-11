# GigaPack: install it, play it, change it

> **English** · [hrvatski](../hr/gigapack.md) · [español](../es/gigapack.md) · [português](../pt/gigapack.md) · [français](../fr/gigapack.md)

GigaPack by MatoZanato is a ready world for **Football Life 2027**: 317 leagues and 5,239 clubs, with
their kits, crests, logos and scoreboards. It goes into the game with **FL Mod Studio**. Everything
you need is on this page, in order. **Read each step to the end before you click.** If you see
something else than **You should see**, stop and look in [7. Most common mistakes](#7-most-common-mistakes).

> **The three rules people break most:**
> 1. **Don't unzip GigaPack.** Mod Studio reads the zip itself.
> 2. **Start a NEW Master League** (New game). Continue on an old career never gets the new leagues.
> 3. **Start the game with Mod Studio's green Start the game button** (or FL27's launcher), not by
>    double-clicking `FL_2027.exe`.

## 1. What you need

- **Football Life 2027 with update 1.2**, on Windows. Start it once to the main menu, then close it.
  (Mod Studio 0.4.1 was tested on 1.2.) GigaPack is for FL27 only, not for Football Life 2026.
- **Free space:** the zip is about 6.3 GB, and installed the world takes about 7.5 GB more on the
  disk of the game. Keep at least 15 GB free there.
- **Two downloads** (both free):

| File | Link | md5 |
|---|---|---|
| FL Mod Studio 0.4.1 | [GitHub release](https://github.com/Matozanato/FootballLife-new-leagues/releases/tag/modstudio-0.4.1) (`FL26ModStudio-0.4.1.zip`) | `d65f0bf516d9086fe703e92e0ca387a0` |
| GigaPack 1.0 | [MediaFire](https://www.mediafire.com/file/f6vthj3k0i0gers/GigaPack-1.0.zip/file) | `bbe4637e1bf1e7e49400869fcdb812d1` |

The only official downloads are these and the GigaPack post on our [Discord](https://discord.gg/StQqtk3G3M).
If you paid for GigaPack, you were scammed.

**Is the download complete?** Right-click `GigaPack-1.0.zip` → **Properties**: the size must be
about **6.28 GB** (6,750,536,745 bytes). Smaller means the download stopped: download it again.
To be sure, open **Command Prompt** in the folder of the zip and type
`certutil -hashfile GigaPack-1.0.zip MD5`: it must show `bbe4637e1bf1e7e49400869fcdb812d1`.

## 2. Install Mod Studio

1. Close the game and its launcher.
2. Right-click `FL26ModStudio-0.4.1.zip` → **Extract All...** → **Extract**, into a folder of its own
   (for example `Documents\FL26 Mod Studio`). This zip (Mod Studio) you DO unzip; GigaPack you don't.
3. Open that folder and double-click `FL26ModStudio.exe`. Don't run it from inside the zip, and
   don't move `FL26ModStudio.exe` out of its folder (`_internal` and `pack` must stay next to it).
4. If Windows says "Windows protected your PC": **More info** → **Run anyway**.

**You should see:** the Mod Studio window opens.

**Tell Mod Studio where your game is:**

1. **5. Settings** → **Browse...**.
2. Pick the folder that has `FL_2027.exe` in it (the game's main folder, not `SiderAddons` and not a
   folder inside it) → **Use this folder**.
3. The first time, Mod Studio unpacks the game's tables: a minute or two. Wait.

**You should see:** a green line `Found: FL_2027.exe, Sider in ..., sider.ini.` A list with • in
front instead says what is wrong with that folder: you most likely picked the wrong one.

## 3. Install GigaPack

1. **1. Home** → **Import a world zip**.
2. Pick `GigaPack-1.0.zip` (the zip itself, as you downloaded it) → **Install the world**.
3. Had a GigaPack beta in? It asks to replace it: **Yes** (your saves are not touched).
4. **Wait.** This is a big world: it takes a while, and the Mod Studio window can stop responding
   for a moment. **Don't close it**, it finishes by itself.

**You should see:** `✓ Ready to play: press Start the game and start a new Master League`, and a
window **Ready to play** with a list of ticks. No Build is needed. If it says **Almost ready**, it
lists what to fix: do what it says.

Mod Studio can show you these steps too: **Help** → **Install a Modpack, step by step**.

## 4. Play

1. Click the green **Start the game** at the top right of Mod Studio. Wait for the game's menu.
2. **Master League** → **New game** (not Continue).
3. At **Select Team**, scroll: the new leagues are under their countries. Pick a club and play.

A new career takes about a minute longer to start than in the plain game, and each day a few
seconds more. That is normal with 317 leagues.

## 5. Change GigaPack (leagues, clubs, players, kits)

GigaPack comes ready, so you first make it editable. Then you change it and build it again.
**Do it in this order**: what you change before step 3 is not kept.

1. **Close the game.**
2. **2. My world**: GigaPack's card must be green (in the game). If it is not, click **Activate**
   on its card.
3. **Make it editable...** at the top of **2. My world** → **Yes**. Mod Studio first copies the whole
   world (so it needs about as much free space again), then you can change it.
4. Make your changes in the tabs of **2. My world**:
   - **Leagues**: take a league out (pick it → **Remove**; several at once: **More → World name and
     file...**, pick them with Ctrl+click, then **Remove**), add one, or change one (**Edit league...**).
   - **Clubs**: pick the league, then **Edit club** (name, crest, manager's portrait, stadium).
   - **Players**: a player's **Rating** and **Name**; **Sign players...** and **Transfer to...** move
     players between clubs.
   - **Kits** and **Stadiums**.

   Nothing reaches the game yet.
5. Tab **Build** → **Build and install**. A world this big takes a few minutes: wait until it says
   it is done. Only then are your changes in the game.
6. **Start the game** → **Master League** → **New game**. A career saved before keeps the world it
   started with.

Mod Studio can show you these steps too: **Help** → **Edit a Modpack, step by step**.

**Changed your mind?** **4. Tools → Restore points** has GigaPack as it came: **Put this copy back**
makes it the ready world again.

Every page and option in depth: [user guide](mod-studio-guide.md).

## 6. Updates, another world, the plain game

- **A new Mod Studio:** **Help → Check for updates...** → **Download and install**. Then
  **1. Home → Install now**.
- **A new version of GigaPack:** do [3. Install GigaPack](#3-install-gigapack) with the new zip. It
  asks to replace the old one: **Yes**. Then a **new** Master League.
- **Another world in the game:** every world is a card in **2. My world**; the green one is in the
  game. **Activate** on another card puts that one in the game. Each world keeps its own careers.
- **Back to the plain game:** **Game** → **Put Sider back as before Mod Studio...** Nothing is
  deleted. Your careers stay with the world they were made in.

## 7. Most common mistakes

| What happened | What to do |
|---|---|
| You unzipped GigaPack and copied its folders into the game | Delete the folders you unzipped and copied (Mod Studio doesn't know about them), keep `GigaPack-1.0.zip`, and do [3. Install GigaPack](#3-install-gigapack). Not sure what you copied where? Open a ticket (section 8) before you delete anything. |
| No new leagues at Select Team | You continued an old career. Start a **new** Master League (**New game**). A career started before GigaPack (or on a GigaPack beta) never gets the new leagues. |
| You double-clicked `FL_2027.exe` | Close the game and start it with the green **Start the game** in Mod Studio (or FL27's launcher). |
| `... is not a world zip, a league package or the NewLife Database` | You picked the wrong file, or the zip is broken. Check its size and md5 ([1. What you need](#1-what-you-need)) and download it again if they don't match. |
| `Not enough room for the copy of ...` | Free space on the disk it names, then try again. |
| `There is no sider.ini in SiderAddons.` | Mod Studio is pointed at the wrong folder. In **5. Settings** pick the folder with `FL_2027.exe` ([2. Install Mod Studio](#2-install-mod-studio)). |
| Mod Studio's window stopped responding during the install | Don't close it. A world this big takes a while; it goes on by itself. |
| Your changes are not in the game | Did you click **Make it editable...** first, and **Build and install** at the end? Then a **new** Master League ([5. Change GigaPack](#5-change-gigapack-leagues-clubs-players-kits)). |
| **1. Home** says another mod or a DLL stopped one of our modules | Do what it says: it names the module or the DLL (for example `dinput8.dll`) and what to move out of the game folder. |
| The game crashes when it starts | Start it once more with **Start the game**. Still crashing: **Game** → **Start the game without mods (safe mode)...** to see if the game itself works, then open a ticket (section 8). |
| Your old career (from before GigaPack) is gone | It is kept with the world it was made in: **2. My world** → **Activate** on that world's card brings it back. |

## 8. Still stuck?

1. In Mod Studio: **4. Tools → Diagnostics → Run the checks → Copy a report.**
2. On our [Discord](https://discord.gg/StQqtk3G3M): **#support** → **Open a support ticket** in the
   pinned post. Send the report, a screenshot, `sider.log` and `sider.ini` (the **Game** menu opens
   both). Read the pinned post first: most answers are there.

What GigaPack can't do yet, its known issues, what was tested and who made it:
[GigaPack: details and credits](../../docs/gigapack.md).
