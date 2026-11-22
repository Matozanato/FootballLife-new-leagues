# What's new in the next Mod Studio update (not released yet)

The fixes of what you reported since 0.4.0. The version number and the date come when it is
released; until then this page only collects what is done and tested.

## Fixed
- **A league played in a regular season and groups wears its scoreboard in a career** (anto_n1o, GigaPack). In a Master League the matches of the SuperLiga Srbije, the Parva Liga, the SuperLiga României and the other leagues of the world played that way had the default scoreboard, while leagues of one phase (Kategoria Superiore, the HNL) had theirs. Those matches are played under the regulation of the regular season or of a group, and Scoreboard Server's map had a line for the league itself only. Each phase now gets a line to the league's board when the world is put in the game (My world > Put in the game, or Install mods); with GigaPack 1.0 that is 83 lines for its 29 such leagues. Unit test `tools/test_split_boards.py`; not yet checked in the game.
- **Build no longer puts the drawn kit back over a real kit you copied into the world's folder** (bjama82, GigaPack). A club whose kit Mod Studio drew from its colours got the drawn kit again at the next Build when you had put the real kit into its folder by hand: over the files (the drawn kit's note left there) or in a folder you emptied first. Both are now kept as your kit and the log says so; delete the club's folder to have the drawn kit again. Unit test `tools/test_lbservers.py`; not yet checked in the game.
- **Remove the mod or an Update of a world no longer deletes your own kit links** (coutinholovecatss). When a world zip went in and there was no `content\kits\map.txt` yet, Install copied the zip's map whole and counted the file as its own, so Remove the mod, or the next Update of the same world, deleted the whole file, with the lines you had written into it since. The zip's lines now go into a new map as into any other (under the "added by FL26 Mod Studio" line), and only they come out again. For a world installed that way before: when the map was changed after the install it stays, less the world's lines, and a copy goes to Restore points first. Unit test `tools/test_map_created.py`.
- **FL27: a saved League mode game crashed the game while it loaded** (_kcvxdl, luka). The game keeps a separate copy of the edit data for a League mode save, and that copy still had the game's own room: 750 teams, 750 coaches, 180 competition rules, 1750 fixture records and 12360 matches. A world as large as GigaPack has far more, so the save kept only part of the season's schedule; on load the day's match was missing and the game stopped (crash code c0000409). The copy now has the same room as the edit data (8250 teams, 10000 coaches, 2000 rules, 30000 fixture records, 131000 matches), and the rules go back where the world moved them. Install the modules again. **A League mode save made with 0.4.0 or earlier does not load any more: start the League again.** Master League careers are not touched. Unit tests `tools/test_copyb_grow.py`, `tools/test_copy_biased.py`; checked in the game on 22.11. (GigaPack, Kategoria Superiore League: save, restart, load, the same hub and the same UCL results; a 0.4.0 save shows "Loading failed" and the game stays in the menu).
- **FL27: a saved Cup mode game crashed the game while it loaded** (t2_ecom). Our match module gives the matches of an FL27 world numbers from 65536 up, and each match is kept in the place of its number. A Cup mode save stores the cup's matches from the game's own places 0-499, so it stored 500 empty ones; on load the schedule was back but its matches were not, and the game stopped on the first day (crash code c0000409). The Cup save now takes its 500 matches from the places the numbers really use (65536 on). Install the modules again. **A Cup mode save made with 0.4.0 or earlier still does not load: start the Cup again.** Unit test `tools/test_copys_matches.py`; not yet checked in the game.
- **FL27: the Champions League and Europa League goal and assist rankings keep the league phase's goals after it** (micarodvzla22). In FL27 those two cups' league phase and knockout are the game's own, and the knockout of 24 (the eight top clubs and the sixteen of the play-off round) holds lists of its own, so from February the rankings showed only the knockout's goals. The league phase's lists are now added to the knockout's, as they already were for the Conference League. Install the modules again. Unit test `tools/test_lb_native.py`; not yet checked in the game.
- **A league played in a regular season and groups no longer has phases without a name** (xlgyo, GigaPack). Competition Info showed 21 competitions with no name (the phases of the Austrian, Cypriot, Maltese, Gibraltar, Cambodian, Kuwaiti, Lebanese, Egyptian and Salvadoran leagues): each phase was named "<league> <phase>", and a name longer than 38 characters is drawn blank by the game. Build now keeps a phase's name to 38, as it does for play-offs: "Cambodian Premier League Champ. Round", "Bundesliga Championship Round", "El Salvador Apertura". Build the world again. Unit test `tools/test_split_names.py`; not yet checked in the game.
- League Info of a league of the game played in phases with a league of yours under it (the Scottish Premiership, Championship under it): Promotion/Relegation no longer says Off, it shows the league below as the other phases do (scottc1987).
- A league added under a league of the game: when the two leagues together are not a field the cup bracket draws (Scottish Premiership 12 + Championship 10, Eredivisie 18 + Eerste Divisie 20), the national cup no longer keeps the top league alone -- it takes the top league and the first clubs of yours, the largest field it draws (#157). A recipe's `cup_field` still picks it by hand.
- An id file put in `%APPDATA%\FL26ModStudio\recipes\ledgers` with one more extension (Windows hides it, so `_FL26Megapack.fl26ids` saved from the browser became `_FL26Megapack.fl26ids.json`) is now found too (mcattom8115).

- **FL27: the exe text named FL26's exe.** When one of our modules refused the game's exe, Mod
  Studio said "the game's FL_2026.exe ... use the Steam FL_2026.exe" on FL27 too. On FL27 it now
  names `FL_2027.exe` and the build Mod Studio is tested on, Football Life 2027 with update 1.1
  (`checks.exe_problems`, and the CLI check). Unit test `tools/test_hook_conflicts.py`; not
  checked in the game.
- A world from a zip (GigaPack) made editable: the second Build no longer stops with "the recipe's id_lineage is ..., but this PC has no id ledger of it". The first Build now keeps the world's id file on your PC, as Make it editable does, so every Build after it finds it too (maxim_goldun6715, xandemelo6345).
- Build no longer crashes with "AttributeError: 'NoneType' object has no attribute 'get'" when the folder of id files (`%APPDATA%\FL26ModStudio\recipes\ledgers`) holds a folder named like an id file: only files count (xandemelo6345).

- **FL27/FL26: the game could crash when you quit it.** `fl26match.dll` wrote its stats every 5 s from a thread of its own that read the user's club from the game's memory; at exit the game had already freed it (Windows error report: `fl26match.dll` offset `0x4c0d`, `c0000005`). The thread now prints the club the game's own thread saw last and reads nothing of the game. Checked in the disassembly; not yet checked in the game.
- **Build no longer stops with "no Player.bin" in a world of the game's clubs only** (#159, FL 2027 and FL26). When every club of the new leagues was a club of the game and the recipe changed no player, the world keeps the game's players and has no player table of its own, and Build stopped at *players: writing them into the tables* with `no Player.bin in ...\<world>.building\common\etc\pesdb`. Build now reads those clubs' squads from the game's tables to set their money. Build the world again.
- **The Conference League league phase gets its 36 clubs in a career's first season** (#152, FL 2027). At the late-August draw a club of the Conference League play-off could also be given one of the direct places by its league position: in the first season that order is the squads' strength, worked out again at the draw, so the club came back under another position. When it won the play-off it was in the list twice, and the league phase had 35 clubs (102 matches, some clubs with 5 opponents). A club of a play-off or a qualifying round now gets into a league phase only by winning its tie. Install the modules again; a career that already had its draw keeps its 35 clubs that season.
- A world with no league placed under another: `fl26catlist.lua` stopped at start ("attempt to call global 'next'", sider has no `next`), so League Info did not get its promotion and relegation lines.

- A new version of a world (GigaPack) installed over the older one no longer takes out the kits you linked yourself to its clubs (`content\kits\map.txt`, the Kits page or by hand): a club you linked after the older version went in keeps your kit. A line of another kit pack that was there before the world is still replaced, and comes back with Remove the mod (b2y6421).

## New

- **Another mod's module that stops ours is named.** A module of another mod, loaded before ours,
  that changes the same game code (a player's `newblood.lua` wraps the regen, save-load and
  appearance functions: `fl26appcap` then logged ABORTED and `fl26regen` "install FAILED (status
  2)") now shows in Home and Diagnostics as one error: which module, which of ours it stopped, and
  that only one can work (untick it in Tools > Lua modules, or keep it and those parts of Mod
  Studio stay off). It is found from `sider.log`: the game addresses that module logs and the spot
  where ours failed. Unit test `tools/test_hook_conflicts.py`; not checked in the game.
- **fl26regen times itself (Game Plan lag).** A faces pass or a new player's portrait lookup of
  20 ms or more is written into `sider.log` as `fl26regen: slow: ...`, and the overlay / F10
  report count the new players' portraits sent to a pack portrait. This does not fix the lag: it
  tells, on the next test in the game, whether the time is spent in our module or in the game's
  load of the picture. Unit test `tools/test_regen_lua.py` (LuaJIT through lupa).
- Ready check: a boots or gloves pack listed below a world of ours is named, with how to wear its boots (t2_ecom 21.11.).
- Ready check: fl26caps refusing only a spot or two of its thousands (ABORTED, 1 of 7981) now says the exe is right and another mod hooked it (a DLL in the game folder), naming the game's own exe, instead of "use the Steam FL_2026.exe" (three FL27 tickets 21.11.).
- **Leagues page: search by country, continents fold** (PR #165, vmardonesdev). The search box also
  finds leagues by country (accents and aliases such as USA ignored), each continent opens and
  closes on its own and keeps that when the list is filled again. Unit test
  `tools/test_b410_league_search.py`.
- **CONMEBOL qualification** (PR #164, vmardonesdev, without its removal of the classic Copa
  Sudamericana: a classic world keeps it, mato 21.11.). **Auto set continental places** is now
  **Auto-assign qualification places** and takes Colombia's places from the whole season (the
  annual table of Liga BetPlay DIMAYOR), replacing old CONMEBOL rows on its Apertura and Clausura in
  the same draft. **Check current competition plan** is in Competitions only. A game league's key
  written with leading zeros ("0119") is read as the same league. Switching modern CONMEBOL off
  while a pending edit already took a stage place out counts and removes only what is still modern.
  Unit tests `tools/test_conmebol_auto_allocation.py`, `tools/test_continental_competitions.py`.
