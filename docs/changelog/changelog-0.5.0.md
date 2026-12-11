# What's new in FL Mod Studio 0.5.0

0.5.0 (December 2026): what you reported since 0.4.1, for **Football Life 2027** and FL26, and the
new things of the closed beta: CONCACAF club competitions with the Leagues Cup, orange arrows for
promotion play-offs, the CONMEBOL countries, youth leagues and regions, a new League Editor, Clubs
page and Players workspace, and faster Export, Install and Build of big worlds. What is FL 2027 only says so. Some
of it came from players and modders: thanks to everyone named below.

## Before you update: FL 2027 careers from Mod Studio 0.3.0 or older

If you play **FL 2027** and the modules in your game are still those of Mod Studio 0.3.0 or older,
a Master League career saved with them **does not load** after you install the modules of this
version (the same goes for 0.4.0 and 0.4.1): the game stays on the loading screen. Since 0.4.0
FL 2027 gets its own set of limits, and that set keeps a career's save in another layout. Start a
new Master League after the update. Mod Studio now asks before it installs the modules (Install
the modules, Build and install, Install of a world zip) when your FL 2027 game still has the old
modules and a career is saved; it lists the save folders those careers are in. FL26 is not
affected: it keeps the same set. (Thanks magronegro_)

## Fixed

- **The new CONCACAF Champions Cup counts for the Club World Cup.** In a world with the new CONCACAF
  Champions Cup (27 clubs, Round One and Round of 16), Cups > International > Club World Cup showed
  CONCACAF 0 / 4 places, and the CONCACAF ranking in the game (Data > Ranking CWC) stayed empty after
  its matches were played: the cup's matches gave no ranking points. Now the page shows 4 / 4, and the
  Champions Cup's Round One and knockout give CONCACAF ranking points as the old CONCACAF cup did.
  Build and install your world again to get it; a career goes on, and its ranking fills from the
  matches played after that.

- **The Leagues Cup is drawn on the GigaPack too.** On the GigaPack, MLS plays its clubs every 3-4
  days from mid August, so no August had three group days with 3 days' rest from the MLS matches
  around them, and the cup was never drawn ("Leagues Cup: no complete edition plan"). When 3 days do
  not fit, the cup now plans with 2 days' rest from other competitions' matches; its own rounds stay 3
  days apart, and a world where 3 days fit plays as before. The log says which one it took
  ("Leagues Cup plan: ... rest=3 other_matches=2").

- **My world's header is never cut off.** In a window narrower than the screen (the first start's
  size), the yellow note ("a world from a zip: changes made here do not reach the game yet") and the
  world's state beside it lost their ends, in every language. They take a second line now.

- **Build and install works on a game without Mod Studio's modules.** On a fresh game (or one with the
  modules of an older Mod Studio), Build and install of a world built before on the high league ids
  stopped at once: "... on regulation ids 920..1022, which the caps set in this game does not date --
  Install the modules of this Mod Studio, then Build again", though that button installs the modules
  first. A big world (GigaPack) stopped the same way on "... new clubs, but the game has room for ...
  more". Its plan now counts on the modules it is about to install: their dates, their room for clubs
  and players, and their Select Team slots. A plain Build still asks for
  Install the modules first, as before.

- **Install's end check warns about an Edit save older than the world.** A player's new clubs showed dummy players in the game: the Edit save in the game's save folder was made before the world was built and still had the old squads, and moving it aside fixed it. After Install, the check now says so when the Edit save is older than the world's tables, and says which files to move out of the save folder (Build finished already warned after a Build). *Unit-tested; not yet checked through the exe.*
- **A Build of a world shared before keeps the clubs of the game in its continental cups, so careers of it go on.** GigaPack 1.0 made editable and built again said "3 entry ids of GigaPack 1.0 hold another club now" and Install offered its careers Replace: since 0.5.0 beta 2 the AFC Champions League Two takes J1's (and China's and Saudi Arabia's) 4th, not the 5th, and no J1 club plays the AFC Challenge League, so three places got another club. Such a place now keeps the club of the game the version before had there, and the log says which. A club of the game moved to another league, or a club of your world, gives its place up as before. Build finished's "Before you play" now says a career saved before goes on when the Build kept the world's competitions where they were (it said to start a new career after every whole Build). *Checked through the exe on the old test PC: GigaPack 1.0 made editable, a whole Build, no Replace; a GigaPack 1.0 career loaded, saved and loaded again after a restart. The AFC cups in that career were not played.*

- **A new name for a club, a league or a player no longer takes a whole Build.** Renaming a club (Edit club or the Clubs page), changing its short name, renaming a league (or giving its cup a name of its own) or renaming a player made Build do everything again (the GigaPack: about 7 minutes). Build now writes just the names into the world, the way a whole Build would write them: the club's name and short name, the player's name, a league's name and the names that come from it (its cup, super cup and play-off, "... Relegation Play-off"), the clubs of a league A-Z again with the clubs a cup lists before its first season, the crest drawn with the new short name, and the kits of a renamed new club (their folder goes by its name). On our test worlds it took 1-3 s instead of 10-13 s. A whole Build still runs, and the log's first line says why, when the change could mean another club or player: two clubs trading names, a club given its first name, a name taken back, or a player of a new club renamed who has no NewLife id (a whole Build knows him by his name). A league added, taken out or moved is still a whole Build. *Not confirmed in the game yet.*

- **Competition Info of a split league shows its table and rankings.** Database > Competition Info of a league that splits into groups (Austria's Bundesliga, Egypt's Premier League) had Standings, Goal Ranking and Assist Ranking greyed all season; only Regulations opened. They stand for the phase in play now: the regular season's table, then, after the split, its group's table with the points carried over. In the group phase the page shows the group still being played (the first one when both are). (Thanks RLP)

- **Build no longer leaves the CONCACAF Champions Cup out without a word.** Switching on the Leagues Cup (or the Central American or Caribbean Cup) on a world made before them moves its cup to the 27-club format, which needs its places in Round One and the Round of 16 (20 + 4 with the Leagues Cup). With the old places the Build finished with every tick and the world had no Champions Cup. Build now stops before anything is built and gives both counts; set the places in Cups > Continental > CONCACAF > Qualification. Like every error that stops a Build, it is shown in the problems list above the log, not only as the log's last line. (Thanks to our test rig)

- **The first Switch on of a world from a zip is quick again.** Its kits' index came with the times of the PC that built it, and the install gives every file the time it is written here, so all its kit stamps were opened one by one (the GigaPack on an older PC: 67 s for the first Switch on, now 22 s).

- **Import kits: the first choice under "Numbers and names from" says what it does.** It read "(none: the game keeps the club's own)", but kits made from pictures then get Mod Studio's own numbers and names, white or dark, whichever shows on each kit. It says so now; pick it when the numbers of the kit you picked do not show on your shirts (xbengax21).

- **Build says so before it draws a world's kits all over again.** When the kits of the world are not in the game (a reinstalled game, or a deleted kits folder), Build drew every one of them again (the GigaPack made editable: over 2 hours) and left the real kits out. It now asks first, with the number of kits and the minutes, and says how to get them back in seconds: install the world's zip again (My world > More > Import a world zip), then Make it editable, and Build.

- **FL 2027: a Master League day no longer closes the game on an empty club list.** Two steps of a day look a club up in a competition's list and read the list's first entry before checking that the list has one; for no competition, or one with no club, the game closed (after a Copa do Brasil match, sacul96; after a final in the Bundesliga, lxd8474). They now take the game's own "not in the list" way (fl26guards). *Checked in the game on the test rig with a player's save that crashed on its next day before (karov1ch): three matches played in full, no crash.*

- **FL 2027: an older career no longer stops in its second season on a cup registered twice.** A Master League career begun with Mod Studio 0.3.0 or 0.4.0 (or saved and loaded on New Year's Day) had each national cup played from February to December registered twice. A round of the second copy had no clubs, and the day it was on never ended: Next went back to the same day, or the screen went black after the match (3 October 2027 in two careers, early July in another). The cup is now registered once, and a round with a side still to be decided is taken off the day (`sider.log` says how many). (drusinho, dingodrum, cavenaghi99, Micarodvzla22) *Checked in the game on the test rig with the saves of three of them: each career went past its stuck day, and two of them saved and loaded again after a restart.*

- **FL 2027: the Promotion / Relegation screen shows the right two leagues.** After a season of a second division with groups below it (LaLiga 2 over the Primera Federación groups), the screen showed LaLiga's logo beside the Primera Federación's, with the wrong clubs, and not the club you had just taken up (awesome_49817). A league with one league above and one below now shows the pair above it, as the game does for its own second division. *Not confirmed in the game yet.*

- **FL 2027: Random Selection Match lists the leagues by confederation too.** Picking a league
  for a Random Selection Match meant scrolling the whole list of a big world's leagues (poku).
  Its team and league picks now go confederation, country, league, the way Select Team of a new
  Master League does. *Not confirmed in the game yet.*

- **FL 2026: a League mode save loads right again.** After saving a League mode season, quitting
  and loading it, the league's logo was gone, the next match ended 3-0 right after its intro and
  Next showed the same match again (itak2035). The League mode save kept only the game's own
  number of matches, clubs, coaches, competitions and fixtures, and the competitions of a save
  were loaded to the place the game had before Mod Studio's modules moved them. Both are fixed.
  A League mode save made before this update does not load: start a new League. Master League is
  not affected. *Not confirmed in the game: FL 2026 is not installed for testing here.*

- **Every final now ends in the trophy ceremony when you win it.** On the GigaPack the Copa
  Sudamericana, the Recopa Sudamericana, the CAF Super Cup, the Supercopa do Brasil and de Chile,
  the national cups and super cups, the league cups and the play-off finals ended without one:
  the game only holds the ceremony for its own competitions, and these are Mod Studio's. Now every
  cup final gets the ceremony of a cup final and every super cup that of a super cup. Relegation
  play-offs stay without one. Your world does not need a new Build: install the modules of this
  version (a Build also gives the ceremony to a final of two legs only after its second leg). The
  "Trophy ceremony" option on a league is no longer needed for it.

- **Game Plan no longer lags when minifaces load in FL27 with a large world.** Opening a player
  with a pack portrait could repeat the same portrait requests in rapid bursts; in the isolated
  GigaPack test 35,184 requests fell to 60, and the visible stutter disappeared. The loader now
  keeps the game's original portrait filename and gives Sider a stable synthetic key that resolves
  to the existing face-pack DDS. The face pack, native DLL, Sider cache settings, imported-player
  faces, names and potential are unchanged. Unit-tested for actual regens and capture mode; the
  runtime measurement had no actual regens, and FL26 runtime compatibility has not yet been checked
  in-game. (Thanks antonimus_)
- **645 more GigaPack clubs wear their own kit in the Master League menus.** Their kits were drawn
  when the club had another number, and the files still carry it (Brisbane Roar's goalkeeper wore
  Shandong Taishan's kit in Player Info). The menus now find those files too. It takes a Build of
  the world with this version.
- **The Ready check now finds a Kit Server or Scoreboard Server sitting in a subfolder of modules.**
  With SPFL26's `kits.lua` in `SiderAddons\modules\common` and no line for it in sider.ini, the
  check said the file "is not in SiderAddons\modules". It now says where the file is and how to
  switch it on: Tools > Lua modules > Add module..., pick that file, Apply. Add module now loads a
  module that is already inside the modules folder from where it is, instead of copying it to the top.
- **A new Master League with "ML Players" on the GigaPack no longer crashes.** Your club got no
  player at all and the game closed before the hub: the Master League takes its made-up players
  from the game's own "ML Default" clubs, and the world's leagues had taken the place where the
  game looks for those clubs. The Master League now finds them again: your club starts
  with the Master League's made-up squad.

- **Mod Studio now says when your Edit save was made without the world's clubs** (andfor88,
  rin_10). Changing a club the world added in Edit mode and pressing Save went back to the menu
  with nothing saved: the Edit save (EDIT00000000) had been made before the world, with the
  game's clubs only, so the added club's manager was not in it and the game's own check before
  the save refused. With a big world the clubs past the Edit save's own room are kept in
  EDIT00000000.fl26x next to it; an Edit save without one (or with an older one) is now said after
  Install mods and Build, and in the ready check, with Move the Edit save aside, whatever its age.
  The game then makes a new Edit save with every club of the world, and Save works for every club.
  Nothing is deleted. Unit test `tools/test_edit_file.py`; not yet checked in the game.
- **Take out of the game and Play the original game also put your Edit data aside when each world
  does not keep its own careers** (sovamarlboro). The Edit data (EDIT00000000) holds the squads as
  they were when it was saved, and the game loads it over its own. With "each world its own Master
  League careers" on (the default) it goes with the world's careers as before; with it off in Settings
  it stayed in the save folder, so the game's clubs kept the world's squads. Now it is renamed aside
  (`EDIT00000000.unmodded`) and Back to my mods puts it back; an Edit data saved in the original game
  meanwhile is kept as `EDIT00000000.before-back-<date>`. Nothing is deleted. Unit test
  `tools/test_unmodded.py`; not yet checked in the game.
- **Latvia's Virsliga gets its own place in Select Team and Edit** (FL27, GigaPack). In Edit > Teams and
  in a tournament, choosing Latvia picked a club on its own (FK Auda) instead of showing the list: the
  league sat on place 256, which FL 2027 also uses for a heading of its own. Build gives it place 464 now
  (the league keeps its id). Build the world again. Unit test `tools/test_league_band.py`; not yet
  checked in the game.
- **A new player's look changed in Edit stays** (david83, FL27, GigaPack). A skin colour (or any
  other part of the look) set in Edit for a player of the world was gone in a new Master League:
  the new players' faces from the face pack were put over it again. Now a look changed in Edit is
  left as it is, also after a restart when the edit data was saved (the players are listed in
  `SiderAddons\modules\fl26regen_edits.txt`; delete that file to give them the pack face again).
  sider.log says "faces: player <id> was changed in Edit ... his look is kept".
- **The super cup of a January-December league is no longer played on 31 January, the transfer
  deadline** (luiggilml, FL27, a world with Peru). On that day a transfer talk put the player into
  the super cup, and after the match the same match came again until the day was over. The super
  cup of a new January-December (or February-December) league, of an Apertura/Clausura one and the
  one Build gives a league of the game are now on 28 January (a league of the game's: a few days
  earlier when its country's cup plays then; an Apertura/Clausura one: a few days later when a day
  of its own by hand is there, but never 30 January-1 February; only "calendar_days" by hand can
  still put it on 31 January). Build the world again and start a new career. Unit test
  `tools/test_supercup_deadline.py`; not yet checked in the game.
- **The CONCACAF Champions Cup is played in a February-December world.** In a world whose CONCACAF
  Champions Cup places all come from February-December leagues (with the MLS) and that has no
  CONCACAF settings, the cup was in the calendar from 17 March but never got clubs: it was filled
  only in late August, and a career in such a league starts on 1 January. It is now filled on
  2 January and played from 3 March to the final on 26 May, the CONCACAF Champions Cup's own
  dates. Worlds with an August-May league in the cup, a preliminary round (GigaPack 1.0) or the
  CONCACAF settings build the same as before. It takes a Build of the world (a career already
  running was not tried).
  Unit test `tools/test_concacaf_legacy_fill.py`; not yet checked in the game.
- **A club that wins a continental cup goes to the Club World Cup for that cup's confederation, not its country's** (teeje4920). An Israeli club (Israel is in UEFA) that won the CAF Champions League was taken as a European club: in the game's own Club World Cup Wydad was added as the African club and the Israeli club took a European club's place, and in the Club World Cup of 32 its title counted for UEFA. Now the winner of the CAF, CONCACAF, OFC, Libertadores, AFC and Champions League cups takes a place of that cup's confederation, and the titles of all confederations are given out before the ranking places. A place won by the ranking still goes by the club's country. Unit test `tools/test_cwc_cup_confed.py`; not yet checked in the game.
- **A promotion play-off's winner goes up after a load, also with an earlier career of the same
  club in the save folder.** The winner of each play-off is kept for the season end and written
  next to your saves; a career of the same club started again there wrote its own winners with the
  same dates, and after a load in late June the earlier career's were read back. At the season end
  the play-off's real winner then stayed down and the club it beat went up (in our season test 28
  of 42 play-offs had "no winner" in `sider.log`, 6 more sent up the wrong club). While a
  play-off's matches are still there they now decide who won, and each winner is written at once.
  Install the modules again; no new Build needed.
- **A Build after you change your own kits makes the kit list again, so a club without a third kit is not lent another club's** (tkkenny, Europack). With kit lines of your own that have p1 and p2 only, the next Build saw no change in the world itself and redrew only the pictures ("only pictures changed since the last Build"); the kit list stayed as it was, and the club still offered another club's kit as its third. Build now notices when the clubs without a third kit of their own are not the same as at the last Build, and makes the kits again (not a full Build): the log says "kits: made again". Unit test `tools/test_quick_build_third.py`; not yet checked in the game.
- **New clubs wear their own drawn kit in the Master League menus too** (Team info, Player info,
  player search), not another club's until their first match (Michele Buonocunto, GigaPack). The
  Build now names the files of the kit Mod Studio drew for the club, and the new part
  `fl26menukits` of `fl26lateguards.lua` serves them from the kit library, nothing copied. A new
  world gets it at its first Build too: the kits drawn when it is switched on are put in the menus
  right after. A world from a zip gets it when made editable and built, or with its next version.
- **Players added to a club keep their ids when one of them is taken out, also in a world made
  editable from a zip** (the GigaPack). Taking out a copy moved every copy after it onto the id of
  the one before (faces, portraits and careers on the wrong player). Now each keeps his own id, and
  the id of the one taken out goes to nobody.
- **Make it editable no longer stops with "unsupported operand type(s) for +: 'NoneType' and
  'str'"** (themarber16_46). It happened every time when the world's last copy in Restore points
  had no copy of one of the world's folders; that folder is now simply copied.
- **A background job that stops (Make it editable, Build...) writes its whole error into
  `errors.log`**, not only the last line in the box, so a report with that file says where it
  stopped (themarber16_46).
- **A damaged .cpk in the game's `download` or `Data` folder no longer stops the Build.** A .cpk
  whose table is cut short (an unfinished download, a half-copied file) stopped the Build with
  `struct.error: unpack requires a buffer of 8 bytes`; Mod Studio now passes over a .cpk it cannot
  read (arnluna).
- **Build of a world made editable no longer copies the whole world first when only pictures or
  kits changed.** The safety copy (Restore points) is made only before a full Build, and its
  progress is written in the Build log as it goes.
- **A kit added to the library no longer has the Build draw every kit of an editable GigaPack
  again** (bjama82: "kits drawn from colours and crests: 900 so far (of at most 2484)" for 18
  minutes and more). On a PC where no kit lends its numbers to the kits Mod Studio draws, that
  choice of none was not written down; the first kit added or copied into the library after
  *Make it editable* then lent its numbers and every drawn kit (3894 in GigaPack 1.0) was drawn
  again. A choice of none is now kept like any other. Checked on the test PC with 0.4.1 (a clean
  Build drew 0 kits, one kit copied in made all 3894 due); the fix is unit-tested, not yet in the game.
- **A Build of a world made editable no longer loses its real kits for good** (cicciopoli: after
  *Make it editable*, new leagues and *Build and install*, all 600 real kits of GigaPack 1.0 were
  gone -- Leicester City in Real Sociedad's kit). A real kit that a world zip brings has only one
  copy on your PC. The backup *Make it editable* makes is now always kept, so a Build can take a
  missing kit back from it, and a Build no longer deletes the kit folder of a club that has a real
  kit. A real kit that cannot be found anywhere is now named in a WARNING at the end of the Build
  log, with what to do. Unit-tested, not yet in the game.
- **Mod Studio run from source on a Mac (the game in CrossOver): real kits and scoreboards are found
  again** (cicciopoli, the cause of the item above in his case). The kit and scoreboard map lines
  hold Windows paths (`_FL26Megapack\League\Club`), and on a Mac Mod Studio looked for that whole
  text as one folder name. Every real kit and every scoreboard was "no folder, skipped", their
  lines went, and the Build then deleted the real kits' folders. Those paths now take the Mac's
  separator; on Windows nothing changes. The same for home stadiums (Stadium Server): on a Mac
  every stadium of the library was "no folder ..., skipped". Unit-tested (a Mac's paths emulated),
  not on a Mac.

- **Club World Cup of 32: no more national-team matches in the middle of the cup.** The cup was
  always played on the same June days, and the June international window fell among them: in
  Become a Legend a player called up had a national-team match between two Club World Cup rounds
  (in the Master League the same happened to a manager who also runs a national team). The cup now
  reads the national-team days of the year, the same days the leagues already keep clear (B254),
  and moves its rounds clear of them, between 2 and 29 June (the season turns on 1 July): the whole cup after or before
  the window when it fits, otherwise at least never on a national-team day. Only a new draw (late
  November) gets the new days; a cup already drawn keeps its days. Not checked in the game yet.
- **The super cup of a February-December league of ours was not played** when the country's cup had
  already been drawn for its new season on New Year's day (the Supercopa de Venezuela of a second
  Master League season): the game names last season's cup winner no more by then, and the super cup
  was left out without a word. The cup module now keeps the cup's winner and runner-up from its
  final on, and the league's final table, and fills the super cup with them; when it still cannot,
  the log says why.
- **A super cup of ours won again showed the first title only.** The Palmarés counts a competition's
  dates, and the DLL took a super cup's record among the last three for "this season's" title, so a
  second or third win was never added; a record it made itself copied the dates of the record
  before it ("2 Supercopas" after one). Each win is now added once, dated, on one record. See
  [palmares.md](../developers/fork/palmares.md).
- **The final of a league play-off with groups gave no title** when another knockout of ours was
  running (the Final del Apertura in June, with the modern Copa Sudamericana's round of 16). The DLL
  now writes it three days after the final, if the game's own result names your club -- also when
  it is your career's first title (it waited for a second title before, sixty days at most).
- **A competition of ours in the Palmarés twice ("1" and "1" instead of "2")** is merged into one row.
- **A club renamed in a group no longer stops the Build with "zone_border names 'X', not a club of
  this group"** (rosev0121_80828, editable GigaPack). The group's zone_border (the clubs it may move
  to a neighbouring group) kept the club's old name; renaming the club (its edit window, Paste names
  or Load names from file) now changes it there too. Unit test
  `tools/test_b542_club_rename_zone_border.py`; not yet checked in the game.
- **The review of Remove leagues shows its accented letters again** (es, fr, pt, hr): about 60 of
  its texts had each accented letter lost to a question mark ("Trofeji ni?ih liga", "D?tails de la
  suppression"), and its lines read "Liga 2 ? Liga 1". Unit test
  `tools/test_lang_no_lost_letters.py`.
- **Remove leagues now says when the removed leagues take places of the modern CONMEBOL
  competitions with them.** Removing South American first leagues from the editable GigaPack let
  Build stop at once on "modern CONMEBOL setup is incomplete", with no word of it before. The
  review of Remove leagues (and the log of the league page's Remove) now lists those leagues and
  their Libertadores and Sudamericana places first, and says Build will not start until other
  South American leagues or countries get them (Cups > Continental > CONMEBOL > Qualification).
  Unit test `tools/test_b537_remove_conmebol.py`; not yet checked in the game.
- **Broken lines in Stadium Server's `map_teams.txt` are now said, not left silent.** A
  `map_teams.txt` with lines broken in two or joined into one (for example after a stadium pack
  was run through a translator) can stop Stadium Server, and then no club gets its stadium. Build
  and install and Put in the game now write each such line in the log ("map_teams.txt line N is
  broken -- why: the line"), and the Stadiums page (Your world's clubs) says how many there are and
  which is the first. Mod Studio does not change your lines; put them right in a text editor.
  Unit test `tools/test_map_teams_broken.py`; not yet checked in the game.

## Faster

- **Export of a big world.** Pictures (.png) and other files that are packed already go into the
  zip as they are, and textures (.ftex) and tables (.bin) at the fastest packing level; packing
  them harder made the GigaPack's export take 16.5 minutes for a zip only about 10 % smaller.
  The files are also read several at a time: the virus scanner looks at each file the first time it
  is read, and one by one that was most of the time. On our test PC the GigaPack's export went from
  726 s to 313 s. While the kits and scoreboards go in, the window now counts the files. Install
  reads these zips as before.
- **Install mods of a big world zip.** The zip is now unpacked on the game's own disk when there
  is room there, and its files are moved into the game instead of copied. With GigaPack 1.0
  (159,674 files) on our test PC, putting the files in place took 85 s instead of 239 s, and
  deleting the unpacked folder afterwards took 4 s instead of 35 s. A file the game already has is
  still copied over as before, with its restore point. When an install stops half way, choose the
  zip again before you retry. An unpack folder that Mod Studio left beside the game more than 12
  hours ago (Mod Studio was closed or crashed) is deleted at the next Install.
- **Forward Time in big worlds, two fixes found by the Real Master League team.** Thanks to the
  RML team, who measured where the time goes on a Mod Studio world (134,488 players, 5,225 teams)
  and shared what they found. `fl26compcache` now does both, on FL 2027 1.2 (and 1.0):
  every AI line-up pick asked the game about 89 times for a kind of team a Mod Studio world does
  not have, and each time the game walked all the teams to find none; now the answer comes at once
  while the world has no such team (about half of every AI match, by their numbers). And the daily
  check for a retirement (farewell) match looked up the club and calendar of every player before
  looking whether the player is about to retire; now it looks at that first (about 9 s on a
  20-day Forward Time, by their numbers). Same answers as before: who retires, the tables and the
  squads do not change. Where the game's code is not the expected one (another version, FL26, or
  another mod's change at the same spot), it is left as it is and `sider.log` says so. Install the
  modules again; no new Build needed. Not checked in the game yet.
- **Loading speed-ups based on LoadingFix by BobZ96 (Megapack Brasil).** Thanks to BobZ96, who
  found where the loading screen and Forward Time spend their time and shared his fixes.
  `fl26compcache` now has the parts of them that give the game's own answers, each one checked
  again on FL 2027 1.2 and with a stricter check where needed. Each one checks the game's code
  before it changes anything, leaves it alone when the code is not the expected one (and says so in
  `sider.log`), and can be switched off on its own: put its name on a line of
  `SiderAddons\modules\fl26compcache.off`. In it now:
  - `OPT_DB_NOSLEEP`: two 1 ms sleeps in a database loading loop, about 5,800 times each, are gone.
  - `OPT_TACTICS_BSEARCH`: the same loading step found its place in a sorted list by reading the
    list from the start, again for every entry; it now searches it, once the list is checked to be
    in order (otherwise it reads it as before).
  - `OPT_PLAYER_LOOP_PREINDEX`: in the long loop over all players (new Master League, season
    change), each player's club looked through every competition's list again. The first player of
    the loop now builds one index of those lists and the rest read from it; the index is thrown
    away when the loop ends, and is used only by the thread running that loop.
  - `OPT_ML_CREATE_HASH`: while a new Master League is made, every player of the database was
    looked for in the list of the clubs' players from its start. That list is now indexed once
    for that run (on that thread only, made again for the next one) and each player is one look.
  - `OPT_ML_CREATE_DUP_HASH`: in the same step, the check "is this player in this team's list
    already" made three calls and one player search for every player of the list. It now reads
    the list straight through and searches for the player once.
  - `OPT_REG_O1`: three more places that ask "is this regulation there" (one of them asked from
    42 places of the game) read the whole regulation list each time. They now ask the same index
    the regulation lookup already keeps, and read the list as before when the index cannot say.
  - `OPT_OVR_CACHE`: a player's rating at a position was worked out again from his attributes
    every time it was asked. Each answer is now kept by everything it is worked out from (the
    attributes, the position and the form), so the same question is answered once.

  Same answers as before. Install the modules again; no new Build needed. Not checked in the game yet.

## New

- **CONCACAF club competitions: the Champions Cup of 27, the Leagues Cup, the Central American Cup
  and the Caribbean Cup** (FL 2027, PR #172). Thanks to vmardonesdev. **My world > Cups >
  Continental > CONCACAF**: the Champions Cup has 27 clubs, five straight into the Round of 16 and
  22 in Round One, as CONCACAF plays it now. The Leagues Cup (18 MLS and 18 Liga MX clubs, two
  groups of 18 and a knockout up to the final), the Central American Cup (20 clubs) and the
  Caribbean Cup (10 clubs) can each be switched on, and each one that is built sends its own clubs
  to the Champions Cup. In **Qualification** one row gives one league position (or a cup winner) to
  one cup; **Auto-assign qualification places** fills a draft you can keep or throw away, and
  **Check current competition plan** says which cups can be built. A cup whose places are not all
  given is left out and the rest of the world builds. In the game, Competition Info of the Leagues
  Cup shows both groups, the knockout and the goals and assists. A world without CONCACAF settings
  (the GigaPack too) keeps its old CONCACAF Champions Cup. The guide: `guides/en/mod-studio-guide.md`.

- **Orange arrows for the promotion play-off places in FL 2027's league tables** (PR #166). Thanks to
  vmardonesdev. A league with a promotion play-off (the Championship's 3rd to 6th, LaLiga 2, Serie
  B...) shows orange arrows on its play-off places, next to the green and red arrows as before.
  It works for the game's own play-offs and for those of a league of ours, and Install the modules
  puts it in by itself. It runs only on the FL 2027 exes it knows (1.1 and 1.2): on another one it
  stays off and the game plays as before. FL26 does not get it.

- **CONMEBOL countries and the whole Argentine pyramid (FL 2027)** (PRs #171, #178, #147). Thanks to
  Nissin. Build can now build each country's pyramid and cups for Uruguay, Paraguay, Venezuela,
  Bolivia, Colombia, Peru, Ecuador, Chile and Argentina (from the Liga Profesional down to the
  Regional Federal Amateur, with the 19 regional leagues of Santa Fe), plus the real 2026 dates of
  the Libertadores and the Sudamericana. It runs only for a world or a league package that asks for
  it (`"country_rules"` in the recipe), for example the Argentina-2026 league package with the
  NewLife Database 1.6b4; every other world, the GigaPack too, builds as before. The details:
  `docs/developers/fork/conmebol.md` and `argentina.md`. Not tried in the game by us.

- **Delete a world completely, also the one in the game, and a clear card for the world that is on.**
  A player asked how to uninstall a world: Delete refused the world in the game, and you had to
  put another world in first. Now **Delete** on the card of the world in the game takes it out of
  the game and off the disk: the game starts as it was before Mod Studio, with its own leagues,
  and Mod Studio's modules go off. Your other mods, your careers and the world's recipe stay. A
  tick *Keep a copy in Restore points* (off) keeps a copy if you want one. On **My world** the card
  of the world in the game is dark with a green border, and one button does both ways: **Activate** on a
  world that is not in the game, **Deactivate** on the one that is (the old *Take out*). After
  Deactivate, Activate of another world switched that world on but left Mod Studio's modules off;
  now it switches them all on again. A deleted world whose leagues Mod Studio keeps stays on
  My world as *Not built yet*, with **Open**: it puts its leagues back on the tabs, and Build and
  install puts the world back in the game. Delete on that card only takes it off the list. Right
  after a Delete, the Build tab and the header say the new state at once (before, they said "built
  already" until Mod Studio started again). (Thanks Vicentico12)

- **Play the original game, or take only your world out, in one click.** Players asked how to
  play without the world or without the modules, and the old *safe mode* left Mod Studio's modules
  on when Mod Studio first saw a game that already had them. **Game → Play the original game (no
  mods)...** now switches off the world, every module and content folder of Mod Studio's and the
  other mods you do not tick (they are listed, none ticked; in FL 2027 also the mods that were
  there before Mod Studio, while FL 2027's own modules stay on), and takes Mod Studio's lines out of
  the kits, scoreboards and stadiums maps in `SiderAddons\content` (FL 2027's own kit and scoreboard
  modules read them too); **Game → Back to my mods...** puts it
  all back byte for byte. On **My world**, **Deactivate** on the card of the world in the game takes
  out only the world and Mod Studio's modules, and **Activate** on that card brings them
  back. Nothing is deleted, the world and its careers stay as they were, and the careers switch
  with the world as at every world switch. Works for FL26 and FL 2027. Not checked in the game
  yet.

- **New League Editor, Clubs page and Players workspace** (antonimus, PR #175). Thanks to
  antonimus, who redesigned them: a league and club picker that searches, the Club Editor, and a
  Players workspace with the editor beside the squad. Several players of a squad can be picked at
  once and edited, transferred or removed in one step, and a player's attributes can be copied to
  another. Transfers, signing and call-ups were reworked; a call-up still takes a player of any
  country, the team's own is preselected. Removing an added player keeps the ids of the other
  added players, so careers and faces stay on the right players. A recipe you only open and save
  stays the same. Not checked in the game yet.

- **Regions for regional groups: a relegated club goes to the group of its own county.** Leagues,
  **Regions of a country** gives a country its regions, one per line (for Hungary its 19 counties
  and Budapest are offered with one click). **Edit league** then ticks the regions a group of a
  division covers (NB III Nyugat: Vas, Zala, Győr-Moson-Sopron ...), and every club has a region:
  the clubs of a group covering one county have it from the start, any other club gets it on the
  Clubs page (**Region...** in More, the Club window, or **Paste regions** for a whole league; a
  Region column shows it, grey when it is the league's). Build turns the regions into each group's
  home clubs, so a club relegated from NB II drops into its county's NB III group, a club relegated
  from NB III into its own Megye I, and a Megye I champion goes up into the NB III group of its
  county. It writes the same lines `zone_clubs` writes, so fl26chain is unchanged. A club's region
  wins over a group's `zone_clubs`: those place only the clubs no region places (beta 4 test on the
  GigaPack, whose NB III groups name clubs by an older list: 6 of 16 NB II clubs went to a group of
  another county), and the Build log names each club its region took. Check the plan stops on a region the country does not have, on two
  groups of one division sharing a region and on regions given to a league that is no group; the
  Build log names the leagues whose clubs still have no region. Recipe keys `zones` (the country's
  list), `zones` on a league and `club_zones` (docs/developers/fork/recipe-keys.md). Tests:
  `test_zone_regions.py`, `test_zone_regions_page.py`. Not yet checked in the game.
- **Youth leagues, the Mod Studio half.** **Edit league → Ages** makes a league a youth league
  (an U19: 15 to 18), and the Clubs page gets a **Parent club** for each of its clubs (More →
  **Parent club...** or **Paste parent clubs**; a club of your other leagues by name, or a club of
  the game by team id). Build gives every player of its new clubs who has no age one within the
  limits, the same at every Build, and makes placeholder squads at a youth level; ages the recipe
  gives are kept and the Build log counts those outside. The world file gets a `youth` line per
  league for the game half below (fl26regen replaces the too old players at New Year). Recipe keys `age_limit`
  and `parent_clubs`. Tests: `test_youth_leagues.py`, `test_youth_leagues_page.py`.

- **Youth leagues, the game half (fl26regen, needs testing).** At New Year, a player of a youth
  league's club who is now older than the league's limit is replaced in place: the game's own
  retirement pass (0x140fd1a30) regenerates him in his club's slot, and fl26regen gives the new
  16-year-old a new name, face and a youth level potential (40-45). No transfer and no refill:
  the squad keeps its size. Only players the world put into the club are replaced (`youthids`
  lines, a regen keeps his id), so a Become a Legend player who joins is the user's to move. A
  world without `youthids` (built before) counts every player of the club, and a `youth` line
  without `clubs=` takes the league's clubs from the game. A baseline season with no module
  (8 clubs of 30, 40-45 rated) showed why it is needed: nobody joined or left in either window,
  and every 19-year-old stayed. The parent club is not used yet: the old player is gone, not moved.

- **Quick Build for logos and kits.** When you change only crests, logos, flags or kits since the
  last Build, Build redoes only those instead of the whole world. This works for a world made
  editable from a zip too, and for a club that gets its first crest. When a full Build is needed,
  the first line of the log says why.

- **Club World Cup of 32: winning the final now counts as the title.** The final was played and
  won, but the Master League history had no Club World Cup and the match ended without a
  ceremony. A new module, `fl26cwctitle`, comes with the Club World Cup option: the final now
  gives the title (checked in the game), and when a Club World Cup trophy scene is installed in
  Sider's cinematics, the trophy ceremony is played after it (checked in the game). Without such
  a scene the final ends with the game's usual celebration, as before. `trophy=0` / `trophy=1`
  on the world file's `cwc32` line turns the ceremony part off or on whatever is installed.

- **Cups > International, and an OFC place in the Club World Cup of 32.** The Club World Cup moved to
  a new tab of the Cups page, International, which always lists the Intercontinental Cup (the game's
  four-club Club World Cup). *Add Club World Cup* adds the cup of 32. Its places are now 12 UEFA,
  6 CONMEBOL, 5 AFC, 4 CAF, 4 CONCACAF and 1 OFC: the best OFC club of the OFC ranking (with none
  in the ranking, the place goes to the AFC). The Master League and League Mode rankings get an
  OFC screen. FL 2027: the ranking module reads the day and the regulation table where FL 2027's
  limits put them, and Competition Info by confederation lists the Intercontinental next to the
  Club World Cup. Build the world again and install the modules. Not checked in the game yet.

- **The Intercontinental's final has its title ceremony, and its semi-finals are one match.** With
  the cup of 32 on, the Intercontinental final ended with the game's generic celebration: the
  game's one Club World Cup trophy went to the cup of 32, and the Intercontinental had none. It now
  gets the Club World Cup trophy too, so its final has the ceremony the old cup had, and its final
  gives the Master League title the way the cup of 32's does. The calendar showed its semi-final as
  home and away with no opponent; its rounds are dated as one match each now. `trophy=0` on the
  `cwc32` line turns the ceremony off for both cups. Install the modules again; no new Build
  needed. Not checked in the game yet.

- **Club World Cup of 32 in Become a Legend.** The cup was played in Become a Legend careers too,
  but their confederation points were never saved with the career (the ranking module knew only
  Master League and League Mode saves), and the Become a Legend menu had no "Ranking CWC". The
  points now go with a Become a Legend save as with the others, and Become a Legend > Data gets the
  same Ranking submenu (UEFA, CONMEBOL, CONCACAF, AFC, CAF, OFC). Build the world again and
  install the modules. Not checked in the game yet.

- **Club World Cup of 32: no more three European clubs in a group in a first season.** A cup
  drawn in the first season of a career had no South American and no CONCACAF club: their
  continental cups start in February, so by the draw in November none of their clubs had ranking
  points, their ten places went to the next ten European clubs, and six groups had three UEFA
  clubs. A confederation without enough clubs in its ranking now takes its places from its best
  clubs in the game's world Club Ranking; only what is still missing goes to the best of the
  whole ranking. Install the modules again; it shows in the next
  draw. Not checked in the game yet.

- **Apertura and Clausura from February to December.** A new country's top division playing
  February to December can now be Apertura/Clausura, as the real Liga FUTVE: the Apertura from
  February to May, the Clausura from late July to October, each with its playoffs of two groups and
  its final, the grand final in December, the cup through the year and the super cup at the end of
  January. Build lays every day clear of the national teams' windows, the Libertadores and the Club
  World Cup; Edit league > Days by hand sets any of them. For now with a grand final, one such league
  in a world, 16 clubs at most. Recipe keys: `season: "calendar"` with `apertura`, `calendar_days`.
- **The Liga FUTVE as a recipe.** `tools/testdata/regress018/liga_futve.json`: the Venezuelan league
  of the FUTVE branch -- Apertura and Clausura with play-off groups, the grand final, the Copa and the
  Supercopa, the trophy ceremony and cinematics, the continental places of the real league, the
  modern CONMEBOL competitions -- in Mod Studio's keys alone, as an example to start from.
- **The modern CONMEBOL rounds' days by hand.** South American places > Days by hand: the
  Libertadores' phases 1 and 2, the Sudamericana's first stage and its play-off on days of your
  choice (`sudamericana_playoff=144,161`). A February-December Apertura/Clausura league is laid clear
  of them, and Build notes a day of such a league you set by hand a day or less from one. Recipe
  key: `conmebol_days`.
- **Nobody abroad in a league's first season.** For a February-December Apertura/Clausura league,
  Edit league > nobody abroad in the first season: with no final table yet, the league sends no
  club to the continental cups in a new career's first year, as the real Liga FUTVE; a place of a
  qualifying round goes to the next club of another league of that round, one with no continental
  place. From the second season as usual. Recipe key: `first_season_abroad`.
- **Continental places in the order of the finals.** For a February-December Apertura/Clausura
  league with the modern CONMEBOL, Edit league > continental places in the order of the finals: the
  champion, the best of the table, the runner-up and the next to the Libertadores, the two finals'
  losers and the next two to the Sudamericana, as the real Liga FUTVE. Off, the table's order (a
  fase 5 world gets its order back with this option). Recipe key: `places_order`.
- **The trophy ceremony for a new league's finals.** Edit league > Trophy ceremony: the league's
  national cup and super cup, its playoffs' finals and its grand final end with the trophy and the
  celebration, like a big final of the game (a two-legged final after its second leg). Recipe key:
  `ceremony` ([futve-playoff.md](../developers/fork/futve-playoff.md)).
- **Cinematics for a new league's finals.** Edit league > Cinematics: for the cup, the super cup,
  the playoffs' finals and the grand final, a folder of your cinematics packs (LIB, UEFA Champions
  League F ...): that final takes its entrance, scenes and ceremony. Install the modules puts the new
  module `fl26cine` before the packs' `common\cinematics.lua`. Recipe key: `cinematics`.
- **A grand final for Apertura and Clausura leagues, in Mod Studio.** With playoffs of two groups of
  four, Edit league > Grand final: the Apertura's and the Clausura's final winners meet after the
  Clausura's final, over two legs or one match, and the winner is the league's champion -- the title
  with the league's name in the Palmarés, the super cup. A club that wins both finals is champion
  without it, and the table's leader gets no title. Any number of such leagues in one world. Recipe
  key: `apertura.grand_final` ([futve-playoff.md](../developers/fork/futve-playoff.md)). A world
  built without it does not change.
- **Apertura and Clausura playoffs of two groups of four, in Mod Studio.** Edit league > Format has,
  next to the playoff size, "a knockout" (as before) or "two groups of four": the 8 clubs play two
  groups (1st, 4th, 5th, 8th and 2nd, 3rd, 6th, 7th), home and away, and the two group winners meet
  in a one-match final. Each final is a competition of its own, so its winner gets its own title in
  the Palmarés, with the final's name and logo. The playoffs and their finals can be named (Playoff
  names, Final names) and the finals have their own logos. Recipe keys: `apertura.playoff_format`,
  `apertura.names`, `apertura.logos`
  ([recipe-keys.md](../developers/fork/recipe-keys.md), [futve-playoff.md](../developers/fork/futve-playoff.md)).
  A world built without them does not change.
- **A league play-off with its own group stage (0.2.5, the Liga FUTVE).** A world file's `ccup` line
  takes `gdays=<day>,...`: the groups are dealt in the order of `entry=` (the world file writes
  group A's clubs first) and dated on those days, instead of a draw and the Libertadores' calendar.
  `adv=1` sends only the winner of each group to the knockout, which is then the final; the better
  placed club of the regular phase goes first (at home in the match record). The final's row is a
  normal cup's (the FA Cup's, cut to two clubs), so the calendar and the match screens call it
  "Final", and `kolike=<shipped cup>` is the shipped cup whose calendar dates it (the Belgium Super
  Cup's, one match). The group stage is filled the day after a split phase ends and
  started and registered the way a qualifying round is (`fl26_swiss_ccup_gdays`, `_adv`, `_kolike`).
  `tools/futve_fixture.py` makes the Táchira-99 test fixture and `tools/futve_test.py` is the
  in-game sandbox of the tests, on a world a Build made (the hand-made worlds of the branch's
  phases 1-5 and their `futve_*` tools are retired: the recipe keys make them now); the
  design is in [futve-playoff.md](../developers/fork/futve-playoff.md).
