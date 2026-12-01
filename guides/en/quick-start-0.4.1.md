# FL Mod Studio 0.4.1 — quick start (FL26 and FL27)

> **English** · [hrvatski](../hr/quick-start-0.4.1.md) · [español](../es/quick-start-0.4.1.md) · [português](../pt/quick-start-0.4.1.md) · [français](../fr/quick-start-0.4.1.md)

Everything you need to start with 0.4.1, in order. 0.4.1 is a fix update of 0.4.0. Every page and
option in depth is in the [user guide](mod-studio-guide.md); a ready world zip is in
[Install a ready pack](install-a-pack.md). Coming from 0.3.0 or older? Read the
[quick start for 0.4.0](quick-start-0.4.0.md) too.

## 1. Before you update

- **Keep a copy of your save folder and your old Mod Studio folder**, as always.
- **Install the modules again after the update: 1. Home → Install now.** Many fixes are in our
  modules in the game.
- **FL27: League mode and Cup mode saves made with 0.4.0 do not load in 0.4.1.** Start the League
  or the Cup again. **Master League careers are not affected.**
- **A running career keeps what its save holds.** New leagues, cups and clubs of an updated world
  come only in a new Master League.
- **Football Life 2027: update 1.2.** 0.4.1 was tested on FL27 update 1.2.

## 2. Get 0.4.1

**You have 0.4.0 or 0.3.0:** **Help → Check for updates...** → **Download and install**. Mod
Studio closes, puts the new files in its folder and starts again.

**First time, or by hand:** download `FL26ModStudio-0.4.1.zip` from the
[latest release](https://github.com/Matozanato/FootballLife-new-leagues/releases/latest)
(md5 `d65f0bf516d9086fe703e92e0ca387a0`). Right-click it → **Extract All...** → a folder of its own
(for example `Documents\FL26 Mod Studio`). Don't run it from inside the zip, and keep `_internal`
and `pack` next to `FL26ModStudio.exe`. Double-click `FL26ModStudio.exe`. If Windows says
"Windows protected your PC": **More info** → **Run anyway**. Your settings, worlds and recipes are
in `%APPDATA%\FL26ModStudio`, so they stay.

**Pick the game:** **5. Settings → Browse...** → the folder with `FL_2026.exe` (FL26) or
`FL_2027.exe` (FL27), not `SiderAddons` → **Use this folder**. The first time, Mod Studio unpacks
the game's tables: a minute or two, wait.

## 3. Your world after the update

1. **1. Home → Install now** (0.4.1's modules).
2. A world you build yourself: **2. My world → Build and install** once. The fixes in Build reach
   your world at its next Build.
3. Load your career and play on (FL27 League mode and Cup mode: start them again, section 1).

A ready world from a zip (GigaPack, a Modpack) needs no Build. When its maker gives you a new
version, install the new zip the same way as the first time (section 4).

## 4. GigaPack (Football Life 2027)

GigaPack by MatoZanato 1.0 is a ready world for **Football Life 2027**: 317 leagues and 5,239
clubs, in one zip, installed by Mod Studio, no Build needed. Downloads, md5, what it can't do yet
and the known issues: [GigaPack](../../docs/gigapack.md).

In short (FL27 update 1.2; close the game and its launcher first):

1. Mod Studio 0.4.1, and the game folder with `FL_2027.exe` (section 2).
2. Don't unzip GigaPack. **1. Home → Import a world zip** → pick `GigaPack-1.0.zip` →
   **Install the world**. Wait for **Ready to play**. If it says **Almost ready**, it lists what
   to fix.
3. Green **Start the game** in Mod Studio (or FL27's launcher, not `FL_2027.exe` directly) →
   **Master League** → **New game**. Only a new Master League gets the new leagues.

Something not right? [Most common mistakes with GigaPack](../../docs/gigapack.md#most-common-mistakes): unzipped zip, an old career, the wrong folder, a broken download.

## 5. New in 0.4.1, and where to find it

| What | Where |
|---|---|
| FL27 League mode and Cup mode saves load again (start them again after the update) | — |
| The Leagues page finds leagues by country too, and each continent opens and closes on its own | **2. My world → Leagues**, the search box |
| CONMEBOL: **Auto-assign qualification places** (Colombia's places from the whole season) | **2. My world → Cups → Continental → CONMEBOL → Qualification** |
| Another mod's module that stops one of ours is named, with what to do | **1. Home** and **4. Tools → Diagnostics**; switch modules on or off in **4. Tools → Lua modules** |
| The ready check names a boots or gloves pack listed below a world | **1. Home** |

And many fixes of what you reported: a big world's Team of the Month, strikers on a new club's
bench, kits (Kit Server, Slotkits, your own kits), split leagues, faces of every new player and
more. Everything, with who reported it: [changelog 0.4.1](../../docs/changelog/changelog-0.4.1.md).

## 6. Something wrong?

1. **4. Tools → Diagnostics → Run the checks → Copy a report.**
2. On our [Discord](https://discord.gg/StQqtk3G3M): **#support** → **Open a support ticket** in the
   pinned post, with the report, a screenshot, `sider.log` and `sider.ini` (the **Game** menu opens
   both).

Known issues: [known issues](../../docs/known-issues.md#open-in-mod-studio-041-2026-11-28) ·
what changed: [changelog 0.4.1](../../docs/changelog/changelog-0.4.1.md) ·
common questions: [FAQ](../../docs/faq.md)
