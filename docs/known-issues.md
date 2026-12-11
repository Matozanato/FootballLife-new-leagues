# Known issues

Honest list, as of 2026-09-28. Addresses are given so that a fault offset in your Event
Viewer can be matched against them: the offset is the address minus `0x140000000`
(so `0x1414c674d` shows up as exception offset `0x14c674d`).

## Open in Mod Studio 0.5.0 (December 2026)

- With the GigaPack, the Mod Studio window can stop answering for about a second a few times during
  Build.
- Brasileirão: after your match, the round's other results are not shown.
- Colombia: Liga BetPlay and Primera B exchange no clubs.
- Exhibition: the AFC Champions League list misses some countries (Qatar, UAE and others).
- European split leagues (Serbia, Austria, Cyprus, Wales...) play no league match from July to
  mid-September.
- A career that starts on 1 January (an MLS club, for example): the J2 League and the Saudi First
  Division exchange no clubs with the leagues above and below them at the season end. The same in
  0.4.1. A career that starts in July is not affected.
- Competition Info > Regulations of our leagues says "There are no promotions or relegations";
  promotion and relegation still happen.
- An AFC Champions League group can have two clubs of one country.
- My world: the card's subtitle shows "_FL26Megapack" instead of the world's name.
- If you answer **No** to the old-career question on Install the world, the imported zip is gone
  from the list: import it again.
- Players editor: the Choose/Clear buttons can sit below the screen at 1920x1080; scroll down.
- GigaPack 1.0 (the world, not Mod Studio): 26 Belarusian kits have no numbers; the AFC Champions
  League has no J1, Saudi or Chinese clubs.
- Hrvatski, Cups > International: after *Add Club World Cup* the Intercontinental Cup shows its
  English name until Discard.
- Not tried in the game by us: the CONMEBOL countries' rules (they need a league package that asks
  for them) and the Central American and Caribbean Cups.

## Open in Mod Studio 0.4.1 (2026-11-28)

What the 0.4.1 release lists as known. Everything under 0.4.0 below still applies too. Fixed in
0.5.0: renaming a club that a group's zone border names, and the ML Players crash in a new Master
League.

- **Removing a league whose play-off partner stays** (for example one of two groups): the Build
  page shows "1 problem". Go there and remove or edit that league too, then Build.
- **Restore points: putting back a very big world leaves the window still for about 3-4 minutes.**
  Wait, it finishes.
- **Remove the mod on a world you made editable:** the counter stays at 0 for about 3 minutes
  first.
- **Cups page with a very big world:** opening it can take up to about a second.
- **Windows Defender scanning the game folder makes Build slower.**

## Open in Mod Studio 0.4.0 (2026-11-21)

- **FL27: a League mode save made with 0.4.0 or earlier does not load in 0.4.1.** The
  League mode save now has room for a world the GigaPack's size (see the changelog), so its layout
  changed and an older League mode save cannot be read; start the League again. Master League
  careers are not affected.
- **FL27: a Cup mode save made with 0.4.0 or earlier does not load.** It was saved without the cup's
  matches (see the changelog), and loading it stops the game on the first day. Start the Cup again
  after updating.
- **A running career does not get the new leagues, cups and clubs of a world's update.** A career
  keeps its own copy of the clubs, squads and competitions; what an update adds comes only in a
  new Master League. The career goes on with the leagues it has (Install offers Update only when
  it can, see the FAQ, *Updating a shared world without breaking careers*).
- **The Worldpack and Europe pack zips carry FL26's players.** A world zip brings its own player
  tables (`common\etc\pesdb\Player.bin` and the rest), made from FL26's when the pack was built,
  so in FL27 those worlds play with FL26's squads. A world built in FL27 has FL27's players.
- **NewLife is not checked on FL27 yet.** Its clubs and players were matched to FL26's.
- **With a very large world the Mod Studio window can still stop for a moment** (B480; the
  GigaPack). Nothing is lost, do not close it. Most stops are gone in this beta (the Build click,
  the look into a world zip, the end of its install, the first opening of Leagues, *Edit
  league...*). Left: *Make it editable...* about 2-3.5 s when the PC's memory is full, saving an
  edit about 4 s, installing the GigaPack zip, the game starting while Mod Studio is minimized or
  the end of a Build up to about 7 s, opening a very large world when Mod Studio starts about 2.5 s, and Export of a world the GigaPack's size about
  14 s at the very end, while the zip is finished (it does finish). A few shorter ones (changing
  the language, the start screen, opening *Edit league...*) are about 1-1.5 s.
- **Check the plan and the start of a Build can stop the window for about 2 s** (our test of
  0.4.0) when Mod Studio is in Español, Français, Português or Hrvatski. The plan's summary is
  translated line by line (`i18n.tr`, `pages/builder.py`) on the window's thread, not in the
  background. Nothing is lost, do not close it; in English the summary is not translated and
  there is no such stop.
- **At the first start, while Mod Studio reads a very large world zip, the window can stop for
  about 2 s** (our test of 0.4.0, the GigaPack zip). It goes on by itself; do not close it.
- **Make it editable...: its last two lines stay English** in every language. The bar at the
  bottom of the window says "copied into the backup: ..." and "...: made editable (the backup:
  ...)" in English (`worlds.py`, they have no translation yet); the line before them, that
  counts the megabytes copied, is in your language.
- **Update after you built an editable world counts files your Build wrote as yours.** Make the
  GigaPack editable, build it, then install the next version: "Ready to play" says thousands of
  files you added or changed were kept. Most are what the Build itself wrote (`kitmaker.txt` of
  the drawn kits, `Player.bin`, `Team.bin`, kit `.bin`s). Nothing is lost and the new version goes
  in clean; the copies are in `SiderAddons\ModStudio\kept` and can be deleted. A renamed club's
  old kit folder also stays in the game unused (not in `map.txt`).
- **Updating a world you share: new leagues are kept apart, new clubs in old leagues are not**
  (pack makers, FL 2027). Build now keeps every row of the version before in the world's
  competition tables where it was and puts new leagues and cups after them (FAQ, *Updating a
  shared world without breaking careers*, step 5). For a version exported with an older Mod Studio
  (its id list has no order of the tables), set the recipe's `id_tables` to its world zip, or the
  Build lays the tables out the old way and warns. A new league or cup only appears in a new
  Master League; what a running career of the version before does with the new leagues' clubs is
  not checked in the game yet. A club new to the world entered in a league or cup the version
  before has still breaks its careers (a career has none of the club's players): Build and Export
  say so, and Install offers Replace. `tools/check_update_ids.py <old zip> <new zip>` says whether
  an update is safe.
- **Updating a world you share: keep the players' ages** (pack makers). If an update changes the
  age of players it keeps, a career of the version before takes them for regens when it loads
  and gives them new names. GigaPack beta 4 keeps beta 3's ages.
- **An Export counts as shared at once** (pack makers). Every Export that is not a *test zip* is
  kept as the version shared last, even if you never share that zip, and the next Build keeps
  that version's ids. For a zip you did not share, remove its
  `recipes\ledgers\<world>.<lineage>.<n>.fl26ids` (and `.issued`). Two exports of the same world
  at the same moment can get the same version number.
- **Check the plan does not list clubs renamed since the shared version.** The Build log and
  Install name them.
- **Become a Legend: why a player can go missing from 1 to 2 July of the second season is not
  known yet** (B491, `c0000409`, an edited Europe pack on FL 2027). This beta guards it
  (`fl26nullguard15`, in `fl26guards.lua`): the missing player is skipped and the career goes on.
- **FL27: the AFC Champions League has no Individual Titles and Team of the Competition** in
  Competition Info. That is the game's own cup and the game's own rule; the other continental
  cups have them in this beta.
- **New clubs wear a borrowed kit in Player Info and the career menus** (B175). In matches and in
  Edit they wear their own.
- **Kits Mod Studio draws with its own numbers: the player's name is under the back number, not
  above it** (seen in the game on 0.4.0). These are the drawn kits of a game whose kit library
  lends them no numbers (a fresh install); `tools/kitnumbers.py` gives them `NameY` 12 and
  `BackNumberY` 19. Fixed in the next version.
- **A few faces of the South Asia group look European or African.**
- **Build, step "2. Build the world": the question before it says the world will be put in the
  game**, but that step switches nothing; use *3. Switch it on*. After the tables are unpacked
  it can ask twice.
- **A renamed world keeps the old zip name in Install's list.** Rename a world made from a zip,
  then install that zip's next version: Install asks whether to install a mod of the same name
  as well (press Yes), and the list then has two entries of that name, the older one is your
  renamed world. Both worlds are fine; tell them apart by the time.
- **The top bar can show a world zip's old name** after that world was made editable and built
  again; its card in My world is right.
- **SmokePatch's `common\SleeveBadge.lua` logs a Lua error** (`folder` nil, line 367) for the
  clubs a world adds, up to 0.3.0. The game plays on. From the version after 0.3.0 a world's
  competitions get a line in `content\SleeveBadge\map.txt` when the world is switched on, and the
  error is gone.
- **FL27 started without its launcher can close while a new Master League is created or on its
  first days** (no error box; Windows logs `FL_2027.exe` at `0x1531cc313` or `0x1484ed4c0`,
  sometimes `0x141fea5ba`). It happens when `FL_2027.exe` (and Sider) are started directly; started
  through **FL 2027 start.exe**, its shortcut or **Start the game** in Mod Studio, it did not
  (2026-11-03). Start FL27 through the launcher.
- **FL27: the 3rd European qualifying round's two legs are five days apart** (this beta, B463;
  Thursday, then Tuesday). The 2nd qualifying round and the play-off are a week apart (2026/27's
  play-off six days: 27 August, 2 September); a week for all three rounds does not fit between
  the start of a season (5 August) and FL27's own league phase (8 September).
- **A continental cup's preliminary round is a first, simple format** (0.3.0 beta 3, FL27
  only). One round of one-match ties on 20 August for the places marked in the recipe
  (`europe_pre`), 32 clubs at most; the real competitions play two legs and more rounds, which
  come later. There is no dialog for it: the key is written into the recipe by hand. The round
  shows in Competition Info as a competition of its own (`<cup> Preliminary Round`).
- **Colombia's and the MLS's whole season.** Places given to **Liga BetPlay DIMAYOR** or
  **Major League Soccer** go by the two tournaments' tables added together (fl26swiss
  `ssum_keep`, the world file's `seasonsum` line). Checked in the game for Colombia on 0.4.0
  (a one-season test on 20.11.2026): Competition Info > Colombia > Liga BetPlay DIMAYOR >
  Standings shows the whole-season table (38 matches, the Apertura and the Clausura added
  together), and the Copa Libertadores and Copa Sudamericana places went by it. The MLS's split
  season is not checked in the game yet. A league put
  under Colombia's league goes under its first tournament.
- **No club goes up or down between Colombia's league (the game's Liga BetPlay DIMAYOR) and a
  league of yours put right under it** (B330, B565: GigaPack's Primera B de Colombia keeps the
  same clubs every season). The game's own season end exchanges nobody there, and Mod Studio does
  not exchange that pair yet. The leagues further down (Primera C Especial and Primera C in the
  GigaPack) do exchange their clubs at the New Year.
- **The classic Libertadores with places of the game's leagues is not checked in the game yet**
  (next update). A game league given Libertadores places of its own now plays only those; the
  clubs the game added are replaced on the day the field is set (`sider.log`: "is of a league
  whose Libertadores places the world sets"). Checked without the game only as far as the build.
- **A club's B team can end up in the same league as its first team.** There is no rule for
  B teams yet: when a first team goes down into the league its B team plays in (for example
  RSC Anderlecht and RSC Anderlecht Futures in the Challenger Pro League), both stay there and
  play each other. The season goes on normally; only the real-life rule (the B team goes down
  instead) is missing. Seen in a whole-season test on 2026-11-19.

Reported by players and not reproduced or not measured by us yet (each needs a repeat on a game
without other Sider mods, with `sider.ini` and `sider.log`):

- **With a very large world, Master League days and phases can take long** (B460, FL 2027).
  Players report waits of minutes between phases; we measured the start of a career (launcher to
  the hub about 2 minutes), not a manual Advance.
- **A Cyprus club of a very large world loads very slowly** (B471, FL 2027), a few minutes after
  the last scene by the player's count. Not measured by us.
- **Become a Legend in New Zealand's Central League: an empty Calendar and another
  competition's result screen** (B465, FL 2027). Not seen in our careers at Island Bay United (Master League to 2030, Become a Legend).
- **Argentina's lower leagues of a world of your own: no promotion and relegation at the
  season's end** (B472, FL 2027, 0.3.0). `sider.log` says the season table was missing (0 clubs).
- **AFC Champions League: two clubs of one country can still meet in a group** (B464, FL 2027).
  Since 0.4.0 the clubs that fill the field are spread over the groups by country, so a group is no
  longer all Japanese, but a pair of one country can stay: `sider.log` says how many ("groups after
  the stand-ins: N pair(s) of one country in a group"); our test season had one, in one group of eight.
- **Clubs of a few small countries without crests** (B483, FL 2027; São Tomé and Príncipe,
  Macau, Tahiti, East Timor).
- **Kits you linked to clubs yourself are gone after a world's update** (B497, FL 2027). What
  Install keeps of your own files is in `SiderAddons\ModStudio\kept\<world>-<time>`; whether this
  player's kits are there is not known.

## Open in Mod Studio 0.2.4 (2026-10-20)

- **Outside a match a new club can show another club's kit** (B175: in Become a Legend, after a
  transfer to Alcorcón the player's Basic information showed him in Club América's kit, and clubs
  of other leagues looked wrong too, until the game was restarted). A new club's kit has two parts:
  the kit Kit Server (`kserv.lua`) puts on it -- the drawn one, or your kit pack's -- and, below it,
  a kit of the game Build lends it so that it never plays in a blank one, the game's kit nearest its
  colours (the Europack's Alcorcón: Club América's, yellow and blue). Kit Server dresses a club when
  the game sets up its match or Edit mode, not on every menu screen; there the lent kit can show.
  Restarting the game brought the right kit back for the player who reported it. Not fixed yet.

## Open in Mod Studio 0.2.1 (2026-10-10)

- **A league package made from NewLife, with some clubs added by hand, stops Check the plan**
  (Python error `int() argument must be ... not 'NoneType'`). The package lists a NewLife id for
  each club, and a club that is not from NewLife has none. The 0.2.1 changelog says an older
  package with an empty "exchange" field works again; that is true, but this is a different
  field, and it is not fixed yet. Reported on Discord with the EFL League One/Two/National
  package.
- **Players page: a new club refuses to lose more players too early.** The rule is that a new
  club keeps at least 18 players, but the page counts only the club's own squad and forgets the
  players signed for it. Build counts them correctly. Remove a signed player instead, or leave
  the extra player in. See the [FAQ](faq.md).
- **"Make kits for the new clubs": some new clubs still wear another club's kit** (GitHub #129,
  Austria Vienna and Rapid with Kit Server installed). Being looked at.
- **Import kits keeps a club's existing `map.txt` line** unless **Replace kits already set** is
  ticked. That is intended, but a broken old line then looks as if the import did nothing. See
  the [FAQ](faq.md).

## Status summary

Everything below was measured on our own test worlds, by playing Master League seasons
unattended with matches simulated. This section was last checked on **2026-09-29**, against
Mod Studio 0.1.4. The full list, with dates and details, is the rest of this page; the hard
numbers are in [limits.md](research/limits.md).

### Measured and working

- **A Master League career in a new league, or with a club of the game**: the season
  generates, every league gets its fixtures, the Team Sheet shows a real squad (30 players a
  new club; 0.2.2 and 0.2.3 gave 22) and the hub shows the standings. On 2026-09-29 a career with a club of the game, in
  a world with two new South American leagues, played 338 days in one unattended run.
- **Saving and loading**: the club, the squad, the manager, the standings and the fixtures all
  come back, also from a save made after a full season.
- **Season after season.** The added leagues close in July with the game's own and open again
  with empty tables and the right year; leagues that play January to December go on into their
  next season too. Four rollovers in a row on one world, and 655 game days in one run without a crash.
- **Promotion and relegation through whole pyramids**: three up and three down at every joint
  of five chains, one of them under the Championship (2026-09-28). New countries outside Europe
  and January-December leagues go on into their second season (0.1.3.1), and so does a league
  outside Europe with no division below it (0.1.4: Egypt, Morocco and Venezuela, 2026-09-29).
- **The 2024 European format**: the league phase of 36, the play-off and the knockout of all
  three competitions, and in the second season 108 of 108 places filled from the previous
  season's tables.
- **Cups of other continents**: the CAF Champions League and CAF Confederation Cup play their
  groups and knockout; the Copa Sudamericana was drawn with 32 clubs on 2026-09-29, with the
  clubs already in the Copa Libertadores left out. The CAF Super Cup was played in the second
  and third seasons' July between the two CAF winners, each time with that year's winners
  (2026-10-01).
- **Leagues of 10 to 28 clubs** with the right number of rounds, different sizes in one world
  (26 and 28 clubs played their 50 and 54 rounds on 2026-10-25). A league plays 54 rounds at
  most, so 29 to 32 clubs meet once (29 to 31 rounds): the builder takes them, but no such league
  has played a whole season in the game yet.
- **The menus**: up to 36 new leagues in Select Team (past 32 the plan names the ones that take the place of a game's "Other ..." group or get none), every one in Kick Off, Edit mode and Database →
  Competition Info, under its own country's name and flag.

### Known problems

- **Kits drawn before 0.2.4 have the shorts crest sideways** (2026-10-18, B138, thanks Dolokhov).
  The kits Mod Studio draws from a club's colours and crest put the shorts crest on upright, but
  the shorts lie on their side in the kit picture. 0.2.4 turns it; kits drawn before are kept as
  they are. To draw them again: delete the `kitmaker.txt` files in
  `SiderAddons\content\kit-server\<your world>` and press **Build and install**.
- **The game crashes now and then inside its own protected code** (fault offsets `0x84ed4c0`,
  `0x131cc313`, `0x18ecc042`) while a scene is being set up: generating a season, loading a
  match, a season rollover. **They are the game's own:** on 2026-09-25/26, with none of our
  modules and no patch set, 10 of 12 season creations crashed at the manager-settings step, and
  the untouched game started without Sider crashed at the same step in 4 of 8. Start the game
  from its launcher, start again or reload, and **save often**: the saved season is not
  damaged.
- **A saved career belongs to its world.** It loads only with the same world switched on, and
  any change to a league's clubs needs a new career.
- **A new league in Africa, North and Central America or Oceania can read as European in the
  board's objectives** (issues #43, #70): a first division of a new country that plays August to
  May keeps the UEFA code, because the game's July season-end step promotes and relegates only
  for that code, so the Master League board can ask for the Champions League. Its places still
  go to its own continent's cups. For a club of an Asian or South American league the board asks
  for the AFC Champions League or the Libertadores (the objective since 0.2.0, the meeting's
  text since the update after 0.3.0); the game has no objective for the other three continents'
  cups, so that part is not fixed. Fixed along the way: the borrowed League Info line ("... South American based
  leagues", 0.1.7: our leagues carry no such line now), the League Info cup icons (they follow
  the country's confederation from the world file since 0.1.3.1), and the list order (0.1.6: a
  new Asian league comes before *Other Clubs (Asia)*, a CONCACAF one after MLS, and in 0.1.7 a
  South American one after Colombia, before MLS; African and Oceanian countries still come
  after Asia, since the game has no section for them).
- **An Exhibition only league still shows** in Master League's team list (the game has one
  list for Kick Off and Master League). Do not start a career with one of its clubs.
- **February-December seasons** cannot yet be combined with a split, Apertura/Clausura, a
  national cup or a league cup.
- **Only one league per country can be split or Apertura/Clausura.** With two (Iceland, both
  divisions Apertura/Clausura, issue #45) the game mixes up their phases and neither league
  plays a match. Mod Studio refuses such a world since 0.1.4.
- **The Team of the Season of a new league is empty** at the end of a season (11 empty
  places, issue #46). Nothing else in the season is affected. Not looked into yet.
- **A calendar day holds 792 matches** since 0.2.0 (280 before); everything past that is
  dropped in silence. A world of 39 leagues uses about 280 on its busiest day;
  `tools/dayplan.py` measures a running season. Careers started before 0.2.0 do not load in
  0.2.0: the wider calendar changes the save, so start a new career.
- **The competition table can fill up** over many seasons: `fl26hdr255.lua` raises it from 100
  to 255 (0.2.2; it replaces `fl26hdr127.lua` and `fl26hdr192.lua`). Long-running worlds are the most useful
  thing you can report — see the [testing guide](developers/testing-guide.md).
- **2,400 clubs in all** is the wall since 0.2.2 (1,536 up to 0.2.1, when 39 new leagues
  were also the most a world could have). Build stops with a message when regulation ids or
  club room run out; our test world plays 86 new leagues. A league whose regulation id is not
  in the patch set's date table needs a regenerated set ([why](developers/for-developers.md)).
- **A new patch set means a new career**: a save made under one `fl26caps.lua` does not load
  under another, so careers saved before 0.2.2 do not load in 0.2.2. Worlds keep working
  (Build them again), and from 0.2.2 a Build keeps the competition, regulation, region, team
  and cup ids of leagues already built, even when a league is added, removed or the recipe
  reordered.

## Crashes

| where | address | status |
|---|---|---|
| Scene setup: season generation (the manager-settings step), match loading, and season rollovers | `0x1484ed4c0`, also reported as `0x1531cc313` or `0x158ecc042` (all three inside the game's protected, encrypted code) | **All three are the game's own.** Measured on 2026-09-25 and 26 over 81 season creations in different setups. With none of our modules and no patch set, 10 of 12 crashed at the manager-settings step: at `0x141fea5ba` six times, `0x1531cc313` three times and `0x1484ed4c0` once. The untouched game, started without Sider at all, crashed at the same step (at `0x141fea5ba`) in 4 of 8. With our full set it was 13 of 30 -- fewer, because `fl26nullguard.lua` catches `0x141fea5ba`. The rate changes a lot from one session to the next. Earlier, on 2026-09-24, a stock game also crashed at `0x1531cc313` on the first match day, and `0x158ecc042` at start-up happens on a stock game too. Not guarded and not guardable where it faults: the pointer it writes through is already corrupt when it arrives, so skipping the write would trade a crash for silent damage. The save is not damaged. Intermittent: on 2026-09-22 it took three of five season creations here, with and without the hooks of `fl26join.dll`, and passed on the next attempt each time. Start the season again, or reload your last save. |
| Exhibition kick-off with new clubs | `0x141fea5ba` | **Fixed** by `fl26nullguard.lua`. |
| Loading a season, and the board meeting when a season is created (schedule list read) | `0x140cd6a21` (guard site `0x140cd6a18`) | **Fixed** by `fl26nullguard9.lua`, which on 2026-09-22 replaced `fl26nullguard3.lua`. Same unchecked read: a lookup that finds no schedule list is indexed anyway. The old guard covered the load path; the new one covers both, and the two overlap, so only one may be installed. |
| Mid-season, calendar advance | `0x140fc9238` | **Fixed** by `fl26nullguard2.lua`. |
| Calendar advance, coach record walker | `0x141572125` | **Fixed** by `fl26nullguard4.lua`. The root cause (a mis-placed coach table after a load) was a bug in this patch set and is also fixed at the source. |
| Calendar advance, AI lineup pass, field getter | `0x1414c674d` | **Guarded** by `fl26nullguard5.lua`. |
| Calendar advance, AI lineup pass, a day after matchday 1 | `0x1415032f0` | **Fixed 2026-09-16** in `fl26caps.lua` — see below. Update the module if you downloaded earlier. |
| Squad table, first-element read | `0x14128a3a3` | **Fixed** by `fl26nullguard7.lua`. |
| Calendar advance, standings position used as an index | `0x1413236e4` | **Fixed 2026-09-17** by `fl26nullguard8.lua`. A club with no position yet holds −1, and the game indexed a table with it. This was a wall rather than a rarity: before the guard every long run died here, twice at the same point; after it, 313 game days across New Year with no crash. |
| Calendar advance in a February-December career, when a European draw is made (memory grows by gigabytes, then an out-of-memory crash) | `0x140affe1b` (endless loop in `0x140caee00`) | **Fixed 2026-09-30** by `fl26nullguard10.lua`. A walk over linked leagues never ended for a lower league whose league above has no league linked below it; every turn copied a date list, and the game grew from 3 to more than 8 GB in under a minute. Seen on day 30 of the second year of a Korea career, while the Europa League play-off was drawn. |
| UEFA Super Cup setup | `0x1413605a9` | **Guarded** by `sider/experimental/fl26superguard.lua` (2026-09-23). The setup indexes the Champions League and Europa League entries without checking that they were found; when one is missing it read entry −1. With the guard that season simply has no Super Cup. Seen in an August-start career, where the European competitions do not start (see below). |
| Kick-off with Kit Server and **Kits you can edit in the game** (every match with a new club) | `common\kits.lua:1143` (Lua error, `p_home` nil) | **Guarded** by `fl26kitguard.lua` (0.2.0, reported by LumpierTheGunner on Discord 2026-10-07). Kit Server's goalkeeper kit pick reads the outfield kit of each club, and a new club with an editable kit has none; the guard gives that pick a grey kit. |
| Matchday-results screen after *Skip Match*, on the day of the Europa / Conference League play-off first leg | `ucrtbase.dll` offset `0xa527e` (exception `0xc0000409`); the game's side is `0x140ca2203` / `0x140ca21db` | **Guarded** by `sider/experimental/fl26resultsguard.lua` (2026-09-25). The screen takes a page out of a list without checking that the list has any; on that day, with `fl26swiss`, it has none, and the game's own check ends the program. With the guard the page stays empty and the career goes on; both play-offs were played to the end. Reported in issue #9 at the Europa League knockout. Why the list is empty is not known yet. |
| Edit (entering it, or creating Edit Data) with a face pack or another mod that brings its own `PlayerAppearance.bin` | `0x141ef8010`, also `0x141405b0a` (the write itself: `0x1414bd7a0`) | **Fixed 2026-10-06** in `fl26regen.dll` (0.1.9). The game copies every record of that file into a table of 30,024 without a check; a file with more writes past the end, over the counters and the data after it, and Edit crashes later (GitHub #65). FL26 itself fills 27,927. Reproduced here with 30,100 records (crash creating Edit Data); with the fix the game takes the first 30,023 and Edit opens. The records left out are the highest ids: those players keep the default look, and `sider.log` says `appearance loader capped at 30023 records`. |
| New Master League setup, right after the manager settings, with an **Edit Data file saved on an older world** (a rebuilt world numbers its players differently; the saved squads still name the old numbers) | `0x140f325a4` | **Guarded 2026-10-14** by `fl26nullguard11.lua` (in `fl26guards.lua`): a squad entry whose player no longer exists is skipped. Without the guard: move `EDIT00000000` (and `EDIT00000000.fl26x`) out of `Documents\KONAMI\eFootball PES 2021 SEASON UPDATE\<id>\save` before starting the career, and the game writes a fresh one. |
| Master League season, any day with matches, with an **Edit Data file saved on an older world** (the same squads as above) | `0x141321d00` | **Guarded 2026-10-22** by `fl26nullguard12.lua` (in `fl26guards.lua`): the game adds to a value of every player of a team (bits 18–24 of the player record at `+0x13c`, kept within 0–100) and did not check that the player was found. `fl26nullguard11` lets the career start past such a squad entry, but the entry stays in the squad, and this loop met it in the season: two new careers on the Europack, day 301 and day 75. Without the guard: move the old `EDIT00000000` aside as above and start a new career. |
| Master League, late December, when the game picks the clubs of next year's pre-season friendly cup (regulation 106) | `0x14135a384` | **Guarded 2026-10-24** by `fl26nullguard13.lua` (in `fl26guards.lua`): the pick (`0x141359a60`) takes clubs from the end of a list of candidates until the cup is full and never compared with the list's start, so with fewer candidates than places it read below the list. Seen in a World Modpack career (Sporting FC, Costa Rica) three times out of three, day 346–348. The guard stops the loop when the candidates run out; the caller then tops the list up or leaves the cup alone, as the game already does. Without the guard: no workaround known. |
| A cup's bracket screen (Competition Info > the cup > Fixtures, and the page the game opens after your match of a round) when the cup has a field the screen has no layout for (17, 19, 21-23, 25-27, 29 or 31 clubs) | `0x140b34501` (guard site `0x140b344b8`) | **Guarded 2026-11-18** by `fl26nullguard14.lua` (in `fl26guards.lua`; B475, FL 2027, the Worldpack's Copa Argentina of 26): the screen asked for the list of empty places to hide and got none. With the guard it shows the cup's clubs on the first places and hides the rest. The cause is still there: the game fills a country's cup from its leagues, so a world whose top league has fewer clubs than the cup's bracket still gets a cup of that odd size (B278 was the same screen; `fl26chain` cuts only the cups of a world's chained leagues to a size the screen draws, and a cup of the game like this one is not one of them). Checked in the game: without the guard the screen closed the game, with it the game went on. |
| FL 2027 with a world from Mod Studio: every match, while it loads (Kick Off and Master League alike) | `0x141e5cbb6` (Event Viewer: FL_2027.exe fault offset `0x1e5cbb6`, c0000005) | Not ours: the third-party `Real_Coach` / `Real_Coach_ML` cpk (sider.ini `cpk.root`). slowbutdiddy 23.11.2026, GigaPack 1.0: every match closed the game, Arsenal - Chelsea too; with the Real_Coach cpk lines off (a `;` in front) the matches play. The game reads a name through a pointer that is not one (strlen). Turn those cpk lines off; the lua modules alone are not all of a mod -- its cpk folder counts too. Why it clashes with a world was not looked into. |
| Startup, 9–11 seconds in, occasionally | — | Shipped game bug, reproduces on a clean install. Start again. |

## Missing or unverified features

- **Groups of one division and promotion play-offs (GitHub #98), not checked in the game yet.**
  Several leagues under one league (three Serie C groups under Serie B, Regionalliga groups
  under a 3. Liga) and the recipe's `playoff` are built and checked on a fake game image
  (`test_chain_groups.c`) and in Build (`test_league_groups.py`); a whole season in the game
  is still to come. Groups take no split, Apertura/Clausura, February-December season or
  `cup_join`; a country cup with groups below it takes the linked group only. A play-off is
  filled the day after the last round of its leagues and must be played before the season's
  end in July, or the counts stand (`sider.log`: `play-off ... no winner`). A club relegated
  into groups goes to its own region's group when the recipe gives it one (`zone_clubs`) and the
  group has a place, else to a group under the league it fell from, else to the group with the
  most room. When more clubs of one region come down than their group sends up (two of Girone A,
  one place), one plays a season in another group as a guest and goes home at the next season's
  end when there is a place; a federation would move a border club of Girone A instead, which
  fl26chain does only for the clubs the recipe names (`zone_border`): we have no towns or
  coordinates to choose them. Not checked in the game yet (16.11.2026).

- **The hub's "Next" strip shows no European matches (0.2.0).** It reads a per-club event
  table the game fills on its own (at calendar `+0x3f180`, moved by the patch set); the
  European matches are on the calendar and in the club's schedule, only the strip leaves them
  out. A match listed twice on one day is now listed once (`sider.log`: `day lists --`). Not
  checked in the game yet whether that was the cause of the strip's doubled entries.
- **Qualifying rounds in Competition Info (0.2.0), not checked in the game yet.** In August
  the Play-offs item opens the qualifying round in play and names it "2nd Qualifying Round",
  "3rd Qualifying Round" or "Play-offs" (`sider.log`: `Competition Info -- ... shown under
  its play-off item`).
- **The game's year has no 29 February.** The rounds keep each date's real weekday, so in a
  leap year the weekdays jump by two from 28 February to 1 March.

- **Club World Cup: the game's own, every season (Mod Studio 0.2.0).** The Club World Cup is
  the game's: a knockout of four in mid-December (15-19 December), every season, and the
  champions of the continental cups a world builds (CAF, AFC) go into it in place of an entrant
  of their confederation. The Champions League and Europa League play their last December
  matchday on 8-9 December and the Conference League cannot have a Club World Cup club, so
  those never clash. Since 0.2.4 a league that can send a club to the Club World Cup (a
  Champions League, Libertadores or AFC Champions League place, or a champions' cup of ours)
  keeps a league round a day clear of its days (348-352 in the game's year). Not checked in
  the game yet. The
  2025 format (32 clubs in June and July, every four years) is not in Mod Studio.
- **Clubs in no league (Mod Studio 0.1.8): squads are strong.** Checked in the game: a club
  put alone in *Other European teams* shows in Select Team under that group with its crest
  and 30 players. Its players are cloned from a club of the game like every new club's, so a
  BATE Borisov comes out near 4.5 stars. Set the ratings in **Players** (or give the club a
  squad from a table) until the generated squads take a level of their own.
- **Continental competitions: explained, and it is the division flag.** New clubs have been
  seen taking part in the Champions League. The reason is not an overflow and nothing was
  taken from anyone: every league these tools build is a copy of a first-division prototype,
  and the engine offers European places to the **tier-1 leagues of a region**
  (`0x141358bd0`, `0x141359a60`, `0x1413b7910` all gate on tier == 1 before resolving the
  right). Thirty-nine first divisions in England's region are thirty-nine leagues the engine
  considers eligible. Build them with `--tiers 1,2,3` and only the top flight of each
  pyramid is offered places, which is what you would want anyway. Still not done: granting a
  new league places of its OWN deliberately, by extending the rights table in the exe. Cloning a continental competition itself works: the
  tooling copies every phase of a multi-phase competition and renumbers the replicas
  correctly, and cloning the Europa League into a scratch world and reading it back checks
  out — but a clone keeps its source's dates and would collide with it, so nothing playable
  is published. **Since 2026-09-24** the experimental `fl26swiss` stack (see
  [sider/experimental](../sider/experimental/README.md#the-european-format-and-league-sizes-fl26swiss))
  reshapes the Champions League and Europa League to the 2024 format, adds a Conference
  League, and fills all three from a UEFA access list. Since 2026-09-26 that list names only
  the shipped leagues and tops the rest up from the big five; before, it named our world's
  leagues by id, and another world's leagues on the same ids got those countries' places
  (issue #8).
- **The Conference League has no entrance scene of its own.** The walk-out before a
  Champions League or Europa League match comes from FL26's own `Entrance.lua`, which names
  those competitions' stage numbers one by one (2, 3, 1026 ... for the Champions League; 5, 6,
  1029 ... for the Europa League). The Conference League that `fl26swiss` adds plays on stages
  186, 187, 189, 1210, 1213 ... 8381, which that file does not know, so its matches get the
  ordinary entrance. Not ours to change: the file belongs to the game's mod. The scoreboard and
  the other content servers are keyed by stage the same way; Mod Studio's *all stages* choice
  (0.1.9) writes a line for each.
- **In a career that starts in August, the European competitions do not start.** Measured
  2026-09-23 with `sider/experimental/fl26augseason.lua`: the Champions League play-off is
  dated on days 230 and 237 of the year, and the game registers the European competitions
  on day 238, after both. The play-off is drawn but given no matches, so it never finishes,
  the group stage is never filled and the Europa League never begins. The domestic season is
  not affected. With the experimental European format (`fl26swiss`, 2026-09-24) the play-off
  is run by the DLL and all three competitions start and play; without it, this still
  happens.
- **Promotion and relegation between new leagues.** A chain of three of our leagues moved no
  club, and the likely reason is now known and is data, not code: all three were first
  divisions, and the resolver only looks for the league above when the lower league is
  division 2 or 3. Build the pyramid with `--tiers 1,2,3` (see [by-hand.md](developers/by-hand.md#divisions-and-why-they-matter-more-than-they-look)).
  **Played through a rollover on 2026-09-23**, on our world with a third, fourth and fifth
  division under Ligue 2 and under Serie B: with the experimental `fl26chain` (which
  completes the joints of a chain the game skips) and `fl26seasonend` (which lets France and
  Italy into the European season end), three clubs went up and three down at every joint of
  both chains. One thing still wrong there: Ligue 2 came out of that rollover with 21 clubs.
- **The league rank only counts to three, which breaks pyramids deeper than that.** Measured
  2026-09-22: the rank lives in the top two bits of the rulebook's flags word, so a third,
  fourth and fifth division all store the value 3. The League Info panel then shows a league
  as its own lower league (that part had another cause as well, the page's builder itself,
  mended 2026-11-11 in `fl26catlist`: B420), and the relegation gate — which asks "is the league below me a
  third division, and am I a second" — cannot separate them.
  `sider/experimental/fl26rank.lua` moves the field down one bit (147 in-place rewrites, into
  a bit the shipped loader never sets) so it counts to seven, and `fl26deeprank.lua` rewrites
  both copies of that gate to "second division or deeper, and the one below is third or
  deeper". `tools\deepen.py --retier <top ids>` renumbers a pyramid built before the change,
  since the old value 3 is what is stored in your world's files. Verified against the exe,
  seen live in the menus, and in the stack the chains above were played on.
- **Cups: working, with one rule.** A cup built by `mkcup.py` has been carried through a
  Master League season with every round dated — 16 ties, then 8, 4, 2, 1. The rule is that the
  game fills a cup from the **first league in its region** (lowest competition id) and ignores
  the cup's own entry list, and the shipped cup calendar only has dates for a sixteen-club
  bracket. So the feeder league must have sixteen clubs; with twenty, the extra round lands on
  a date row that does not exist and that round never plays. No executable patch is involved.
- **Menu regions: the ceiling is 64, not 29, and headings are a separate table.** (Since 0.2.2
  `fl26reg128.lua` raises it to 128 and replaces `fl26reg64.lua`.) Spreading
  leagues across the shipped countries needs no executable change (`mkworld.py --regions`).
  Above that, two separate things were measured on 2026-09-21. First, the parser that reads a
  competition's region masks it to five bits and throws away anything from 29 up, while the
  runtime field it feeds is six bits and holds 64 — that is one instruction, and
  `sider/experimental/fl26reg64.lua` rewrites it. Second, the menu heading for a region comes
  from a table of 24 rows, each naming a *drawn* label in the menu's texture atlas rather than
  a translated string, and ids 11, 13, 14 and 20 have no row — a league placed on one of them
  shows whatever the previous lookup left behind, because the loop that reads the table falls
  out without touching the register. So a region above the shipped 24 groups correctly and
  borrows a name. The module that gives our regions headings of their own copies the game's
  own rows into spare space; the version that exists carries those rows inside itself as
  shipped bytes, and this repository does not redistribute game data, so it is published only
  once it copies them out of memory at startup.
- **Listed here as "not possible yet" on 2026-09-28, done since:**
  - **Two tournaments a year (Apertura / Clausura) with a play-off**: Mod Studio 0.1.3, driven
    by `fl26swiss`; the phase tables and playoffs of a new country were put right in 0.1.4
    (see below).
  - **A second domestic cup (a League Cup)**: Mod Studio 0.1.3, a knockout of 16, 8 or 4 clubs
    from September to December; since 0.1.7 the clubs past that play a pre-round first.
  - **Leagues for exhibition only (historic squads)**: Mod Studio 0.1.3. Their clubs still show
    in the team list of a new Master League career (the game has one list for Kick Off and
    Master League); do not pick one, their league never plays a season.
- **Kits, names, players.** All placeholders / clones. Not a bug, but a limitation of this
  beta: the tools prove capacity, they do not author content.
- **Transfers and finances**: the game's own transfer market in a career is not observed yet.
  Report what you see. Moving players between clubs before a career starts is a Mod Studio
  feature since 0.1.4 (*Players > Sign players... / Transfer to...*).
- **Second season and beyond**: now played. Four seasons have been run end to end on one
  world, with season rollovers, and the tables no longer carry the previous season's
  results (see below).

- **One split or Apertura/Clausura league per country** (2026-09-30, GitHub #45). A world of
  Mod Studio 0.1.3.1 with Apertura/Clausura in both Icelandic divisions entered both leagues
  and both Apertura phases (`door(191) -> YES`, `door(193) -> YES`), wrote the dates of both
  (`split regular phase of 11/49: 9 rounds on days 254..2`), and still had no table and no
  match in either by 30 October; League Info listed all 20 clubs under the first division.
  Both phases sit under the same competition key (the country, `under key 29` in
  `sider.log`), and the game looks a split's phase up by that key (`0x1414ce270` under
  `0x14134a540`); the shipped data never has two splits in one country. Since 0.1.4 the
  builder refused a second split or Apertura/Clausura league in a country. **Since the next
  version** fl26swiss.dll hands each split's phases only the regulations of their own split
  when they ask their country's list (the nine callers of `0x1415415f0` and the group finder
  `0x1414cee10`, `splits by competition live` in `sider.log`), and the builder takes up to 32
  split leagues, more than one a country. A country with an Apertura/Clausura and a split that
  carries its points is still refused (the carry goes by the key). Being checked in the game.
- **National team call-ups do not stay in a Master League career** (2026-09-30). A world with
  one player called up to South Korea and one dropped: `PlayerAssignment.bin` of the build had
  both changes, and 279 days into a career the live South Korea squad did not have the called-up
  player and had 11 players the file does not list -- the game picks its own national squads in
  a career.
  Whether Kick Off shows the squad of the file is not checked yet. Transfers (`Sign players...`, `Transfer to...`) and the club and
  player ids did stay in the same career.

## Added leagues that never entered the season — fixed 2026-09-22, one season measured

What it looked like: a league exists, has its twenty clubs, shows in every menu, can be
picked as your own club — and never plays a match. Picking a club from it made it worse:
the season opened in **January** instead of August, only 24 countries had a season instead
of 55, less than half the usual matches existed, the hub showed no table and no fixtures,
and a mid-season review cutscene turned up in June on a world whose season the game already
considered over.

Measured on 2026-09-22 on a world of 41 added leagues, each a first division standing in a
country of its own: **8 entered the season and 33 never did**, in any run. The eight were
the ones the game reaches by its own routes — a league hanging under a shipped second
division through the promotion link, and a league whose id the game's own list happens to
carry.

### The cause

Competitions enter a season on two occasions, and both are driven by lists compiled into
the executable. At creation, the season builder admits a fixed list of calendar-year
competitions. Everything else enters in play, when the calendar reaches a registration date
and the game calls its registration routine with the ids due that day — and that vector
comes from a case table over ids 2..175, of which 142 entries are empty. No data file can
add an id to either list. The function every competition goes through on its way in was
measured live and said **yes to every one of our ids it was ever shown**; the only refusals
it has are "no record" and "season flag off". Nothing ever showed it our ids.

Two earlier attempts had widened the builder's include list. Both changed nothing, because
the builder's list is the wrong list: it is for calendar-year competitions, and a league
admitted there gets a January-to-December season the game does not expect for a league.

### The fix, and what is verified

`fl26join.dll`, loaded by `fl26joindll.lua`, appends the listed ids to the vector the
registration routine receives on the first registration day (the game's ids first, then
ours), skipping any id whose record already carries a season year so nothing is registered
twice. When the builder asks about one of our ids at creation, the module answers no, so the
three of our ids that reuse shipped calendar-year ids no longer get a second, doubled
schedule. Nothing is written to any table; the game's own registration then runs exactly
as it does for its own leagues.

Verified in one run: 40 of the 41 listed leagues were present in the world (one id had no
record, harmless), all 40 entered on day 41 of the calendar, **39 were dealt a full 38-round
season** with 10 matches a round, 17,551 match records in all, and the busiest calendar day
held 172 of its 280 places. At the second registration date the module found all 40 already
in a season and appended nothing.

**The second season (updated 2026-09-23).** It did not work, and now it does. The game
closes last season's competitions in July from a list compiled into the exe, and the added
leagues were never on it: they kept last season's year, the next registration refused them,
their points and matches added up season on season (a league at 76 matches after two
seasons), and old matches stayed on the calendar. The updated `fl26join.dll` puts them on
the July list and keeps them off the New Year one (their season runs August to May). Measured
since: at the July rollover the added leagues close and re-open with the shipped ones, the
new season starts with empty tables and the right year, and they carry on past the New Year
after it with points still rising. **If you downloaded `fl26join.dll` before 2026-09-23,
replace it.**

What is **not** verified, stated plainly:

- **A season created with a shipped club as your team** on such a world. The measured run
  picked one of the added clubs.
- **The January opening: fixed experimentally.** With a club from a stand-alone league the
  season used to open in January. `sider/experimental/fl26augseason.lua` makes it open on
  1 August (day 212), measured on two new careers on 2026-09-23. The cost, for now: the
  European competitions do not start in such a career (see "Missing or unverified
  features" above).
- **A split-season format league** (a rulebook of the "two halves" kind, 12 clubs) enters
  the season but is given no fixtures. Different mechanism, not looked at yet.

## The 100-competition wall — fixed 2026-09-17, with a caveat

If you ever saw a league table showing **76 matches played and around 130 points**, this
was why. The season keeps one entry per competition in a table of exactly **100**, and a
39-league world wants more than that. Competitions that did not fit were turned away with
no error at all and went on writing their results into the previous season's table.

`fl26hdr127.lua` widens that table to **127**. Measured on a world built with it, the
season holds 115 and then 124 competitions, and entries 100 upwards carry real
competitions with their own standings — including the multi-group ones, which were exactly
what was being lost. The cost is one of the 600 per-phase standings tables, of which a
running season uses about 375.

**The caveat, because it is not finished.** An entry is never given back: a competition
that has ever run keeps its slot for good, so the count only rises. Watched across four
seasons it went 88, 115, 119, **124 of 127**. Whether it stops there or reaches 127 is not
yet known, and if it reaches 127 the same silent turning-away returns at the higher number.
127 is also the ceiling of this patch's approach, so going further is a different and larger
job (the experimental `fl26hdr192.lua` is that job; since 0.2.2 `fl26hdr255.lua` replaces
both and holds 255). If you are playing many seasons on one
world, this is the thing to watch.

**Three sites added on 2026-09-23 (29 -> 32 patches).** Reading the live code after two
seasons on the 192 version found three places that use the moved tables and that the scan
had missed, because each carries the table start folded together with a field offset: the
byte that says whether a table holds a final standing (+0x314), a copy that walks the tables
(+0x1876), and a header copy that moves entries two at a time and still stopped at 100. The
first one made the season end report "no table" for leagues that plainly had one, so they
were left out of promotion and relegation. The fix was verified in play on the 192 version;
the 127 version is generated by the same tool from the same list and has not been played
yet. **If you downloaded `fl26hdr127.lua` before 2026-09-23, replace it.**

## Later seasons lost their fixtures — fixed 2026-09-17, verified across a rollover

Found and explained on 2026-09-17. If you downloaded before that date, **replace
`sider/fl26caps.lua`** — the one published earlier has this fault.

What it looked like: five seasons played back to back on one world, the number of fixture
records in use falling steadily across them —

    2194  2314  2616  2329  1593  1461  1201  1133  1087  997  883

— until by the fifth season **4 of the 39 new leagues had fixtures and the other 35 had
none**, and the in-game calendar showed empty days because nothing was scheduled.

### The cause

A match record holds its competition at `+0x04` and the year it is played at `+0x08`. The
records were all there — every league had its 380, a 20-club double round robin — but the
year read `0xffff`. A match with no date is never put on a calendar day, and a match that
is not on a calendar day is never played. Counted per competition, the four leagues that
still worked were exactly the four that carried real years.

That came from the patch set, not from the game. The generator takes the list of leagues
that are to be given the big-league calendar, and when the list is not passed it falls back
to a single test league. The set published on 2026-09-16 was regenerated to raise the
fixture list to 8,000 and that regeneration did not pass the list, so it shipped dating one
league where the set before it dated thirty-nine. The one league that kept its date is the
one league that played all six seasons.

Two things that were **not** the cause, though both are real and worth knowing:

- the match table does fill up (26,000 records), because the leagues that kept dates kept
  six seasons of history while the shipped competitions keep two;
- calendar days hold 280 match ids and the surplus is dropped without a word. In the broken
  world nine days sat at exactly 280, all of them the same weekday.

### The fix, and what is verified

The set is regenerated with all 39 leagues and the measured day-spread: **2,760 patches**,
and the edit block, the copy size and every array base are unchanged, so **saves made with
the previous version still load**.

Verified on a fresh season: all 39 leagues are in the calendar, no match record is undated,
and the busiest calendar day is 243 of 280 with no day at the ceiling.

**Now verified across a rollover**, which is what this fault needed, since it only ever
showed itself in the second season and later. A world was played on into its second season:
every one of the 39 leagues was dealt a fresh 380-match season on schedule, every record
carried a real date, and none was dropped.

**One thing is still imperfect, and it is not the same fault.** Five of the 39 leagues do
not keep the *previous* season's matches across the turn of the year. At the point in the
second season where the other 34 hold 760 records — two seasons at once, which is what the
shipped competitions do — those five hold only their new 380. They are scheduled, they play,
their new season is complete; what they lose is history. The cause is not known and is not
the dating fault above, which is fixed and holding. It is written here rather than left out
because "leagues with no fixtures" was the wrong description of it and stood in this file
for a day.

An honest note on how it was missed in the first place: the falling record count was watched
all afternoon and read as the game reclaiming finished rounds, which it does do. A falling
count looks the same whether old rounds are being freed or new ones are never created, and
the more comfortable reading was taken without checking whether matches were actually on the
calendar.

## Things that are by design and will bite you

- **sider.log keeps an old date and the world's leagues are missing: `exe.name` was taken out of
  `sider.ini`.** Without `exe.name = "\FL_2027.exe"` under `[sider]`,
  Sider runs but hooks into no game, so nothing of ours loads and Mod Studio's checks read the
  last log (a player's ini edited by an AI assistant, 23.11.2026). Put the line back; leave
  `sider.ini` to Mod Studio.
- **Touchline (third-party mod): the Master League dashboard said MLLAYOUT DISABLED next to our
  modules** (FL 2027, November 2026). Fixed by Touchline's own update on its author's GitHub;
  confirmed by players with the new version (beny609o). Update Touchline, nothing to change here.
- **A game under Program Files needs Mod Studio run as administrator.** Windows lets only an
  administrator change files there. Since 0.2.4 Mod Studio says so (with a *Restart as
  administrator* button) instead of stopping with a `PermissionError`; moving the game out of
  Program Files is the better fix. See the [FAQ](faq.md).
- **An antivirus can quarantine our DLLs** (`fl26swiss.dll`, `fl26join.dll` ...) right after
  Install the modules. Since 0.2.4 Install the modules, Home and Diagnostics name the missing
  file; add `SiderAddons` as an exclusion and install again. See the [FAQ](faq.md).

- **From the second season on, our leagues start in July; the game's own leagues still start
  in August.** At the July rollover the builder's leagues are dated again, and a league that
  ends early enough gets its first rounds in July (2026-10-05: first round on 25 July instead
  of 22 August, rounds played and kept through the day-216 build). The game's own leagues are
  not dated again at the rollover; they keep the dates their career was made with, so a
  shipped league cannot be moved to July from the world file. The first season of a career
  always starts when the game builds it, in early August.
- **A long league name can show blank in Kick Off.** "Paraguay First Division Primera
  División" (40 characters) was an empty row in Kick Off's league list, "Paraguay First
  Division" showed (#101). Measured in the game: up to 38 characters show, accented letters
  included (they count as one each); 39 or more show blank. Check the plan writes a NOTE for a
  name longer than 38, so keep league names at 38 characters or fewer.
- **Saves are tied to the world.** A save made with world A does not load with world B or
  with the shipped game. Move your saves aside when you switch roots.
- **Rulebook ids must be in the date table** (the 39 ids a default `mkworld.py` run uses,
  shipped in `fl26caps.lua`) **and in the id list of `fl26joindll.lua`** (the same ids; both
  also keep 145 for worlds built before 2026-09-25). A league outside the first is silently
  never scheduled; a league outside the second is only entered into the season if the game
  happens to list it itself. Together these are the single most common way a new league
  ends up existing but never playing. See [by-hand.md, E4](developers/by-hand.md#e4-the-regulation-ids) and
  [how-it-works.md](research/how-it-works.md).
- **Rulebook ids above 175 do work**, but by default a league on one is invisible in the
  **Select Team** list. It generates, schedules and plays a full Master League season; only
  that one menu cannot show it. Easy to mistake for a data error. That list comes from a
  static table in the exe, and `sider/experimental/fl26comptab.lua` copies and extends it so
  those leagues become selectable — not yet verified across a season, which is why it sits in
  the experimental folder.
- **With `fl26comptab.lua` installed, Kick Off loses three shipped entries.** Select Team
  and Kick Off use the same list of slots. Three of our leagues sit on slots 4, 5 and 6,
  which the shipped game uses for the **Asia-Oceania** national teams and the two
  **Classic Teams** entries, so in Kick Off those three entries show our leagues and their
  clubs instead (measured 2026-09-25). Nothing is deleted: remove the module, or give those
  three leagues other slots in its `APPEND` list, and the entries come back. Every other free
  slot is already in use, which is why they were taken.
- **2,400 clubs in total is the wall** since 0.2.2 (0.2.1 and earlier: 1,536 in the season
  generator, independent of the 1,600 table size). Our 0.2.2 test world runs 86 new leagues
  with 1,294 new clubs; up to 0.2.1, 793 new clubs was the most we built and loaded, and the
  world played across four seasons had 39 leagues and 780.
- **A calendar day holds 792 match ids** since 0.2.0 (280 before); overflow is dropped
  silently by the scheduler. More leagues on the same weekday lose fixtures with no error at
  all. Do not trust the
  calendar to tell you: it counts what was accepted, so a day that turned matches away reads
  as a tidy 280. Count the match records instead — measured once at 280 accepted against 351
  that wanted the day. `tools/dayplan.py --demand` does this and prints the day-spread that
  fixes it; see [limits.md](research/limits.md).
- **The calendar is 365 days** and cannot be extended in place.
- Squads are exactly `--per` players (default 23). We do not yet know whether a squad that
  thin is what starves the AI lineup pass at day 238 (see above). Bigger squads cost player
  slots: the budget is 18,266 new players in total.

- **A world's own Team.bin must stay in the world.** It is in the world folder and holds the
  world's clubs and its play-offs. Replacing it with the game's own Team.bin drops both: the
  line-ups only look fixed because the world's clubs are gone (GitHub #75, found 2026-10-03).
  There is no reason to swap it in; build the world again instead.
- **A national cup takes these sizes** (GitHub #95, so answering "the cup picks only 20 of 22
  clubs"): the field is the top division and the first clubs below it. Up to 32 the cup keeps
  only 2-16, 18, 20, 24, 28, 30 and 32, the largest of those that fits -- 22 clubs give a cup
  of 20, the top division and the first 2 of the division below. 33 to 43 become 32. 44, or a
  size a shipped cup has, stays as it is.

## Fixed along the way (so you can confirm)

- 2026-11-20 (next update): **in a big world, the last cups of the world file were never
  played.** fl26swiss.dll took at most 32 `dates` lines and dropped the rest without a word; a
  world of 73 leagues had 35, so the last three cups had no date. The Supercopa do Brasil (a
  game league's super cup, the last line) had its two clubs and its match in January of every
  season and was never played; the two other cups were 296 and 297 of that world. It now takes
  128 and says in sider.log when a world has more. Needs Install mods (the new fl26swiss.dll);
  a career already started should get the dates at its next New Year, when the season is
  built. Not yet checked in the game.
- 2026-10-31 (next update, Discord, thanks leon): **A league on Select Team slot 76, 77 or 80
  was missing from a career's Team Info and transfer lists** (LigaPro Serie A, SuperSport HNL
  and Guatemala in the Modpack and World pack, TOPsport A lyga in the Europe pack), while Edit
  and Competition Info had it. When a Master League is created, the game gives the clubs of
  those three slots no career slot at all. fl26clubs.lua now sends them to the default case,
  like the pool slots before. It takes effect in a new Master League; a career started
  before keeps the missing clubs.
- 2026-10-14 (next update, Discord, thanks Yanis): **With a database mod that moves the game's
  leagues around (UML 2026 v3: Ligue 1 where the Russian Premier Liga was), Mod Studio took a
  game league's country from its regulation id, and NewLife's "in the game" from the plain
  game's clubs.** Settings pointed at the mod's own tables (**Use another tables folder**), but
  the UEFA ranking listed the league in the Russian slot as Russia (and left it out, as Russia
  is by default), the July starts and the Kick Off order (League order) went by the slot's
  country too, and the NewLife Database counted a club as one of the game's whenever the plain
  game has its id -- so a NewLife league whose clubs the mod left out or gave other clubs' ids
  (the Russian league, Ligue 2) was either grey as "the game's own league" or too small to add.
  A game league's country is now the one most of the clubs the tables enter in it are of
  (Competition.bin has no country, only the menu region of the slot), and a NewLife club is in
  the game only when the tables have a club under its id that is the same club (the release's
  country, or failing that its name); the others become new clubs. With the game's own tables
  every answer is what it was: `tools/test_moved_leagues.py` compares the old and new code on
  the plain tables (13 UEFA-key leagues, 7 July starts, the Kick Off order, NewLife 1.4.2, 1.5
  and 1.5b1 with the same 571 clubs in the game), then swaps the entries of Ligue 1 and the
  Russian league and gives the Russian clubs' ids away; it fails on 0.2.3 and passes now.
  Checked without the game and without UML's own files. Still by slot: the menu region headings
  (the exe draws them), the Kick Off slots, *Seasons of the game's leagues* (by region) and the
  shipped European access list. Until the update: in **UEFA ranking** tick the league shown as
  Russia and drag it to France's place (its name is right, only the country in brackets is
  not); there is no way round the NewLife part in 0.2.3 except making that league by hand.
- 2026-10-14 (next update, Discord, thanks pepponeee98): **Build switched off the kit lines you
  set yourself for the clubs of a league package with kits** ("(switched off by FL26 Mod Studio)"
  on his Serie C clubs, and a line of Mod Studio's to `<world>\Italian Serie C Girone C\<club>`
  after it, at every Build). The package's kit folders (`kit_folders`, the *Kits* part of a
  package) went into Kit Server whatever `map.txt` already gave the club; only the kits made in
  the clubs' colours checked for a line of yours first (since 0.2.1), so the leagues without
  package kits were fine. Both now give way to a switched-on line of yours, or one an older Build
  switched off, whose folder is in the library; a line to a kit that is not installed still gets
  ours. The package's kit folders were also kept by place, not by club: Remove, Insert or Move
  club and a NewLife update left the clubs after it wearing their neighbour's kit; they move with
  their club now. Checked without the game (test_own_kit_line, test_lbservers,
  test_newlife_update). In 0.2.3: add the same package again (League packages > Add a package)
  with **Kits (the Kit Server kits of the clubs)** unticked and Build; your lines come back on.
  Adding it again replaces that package's leagues, so changes you made to them since come out.

- 2026-10-14 (next update, Discord, thanks Micarodvzla22): **The February knockout play-off of the
  Champions, Europa and Conference League showed 7 ties (14 clubs) instead of 8**, and in August the
  qualifying rounds had 6 and the play-offs 7 (sider.log: "14 under its ties", "2 tie(s) without a
  winner"). fl26swiss drew all 16; the game never entered the 8th tie. Cause: a world with more than
  300 regulations (the 0.2.1 Modpack: 334) played with the 0.2.1 modules. The game's regulation
  recount (0x1414bc0a0) covers the first 300 records of an array sorted by id, so the highest ids
  -- the last ties of every two-legged round, ids + 7168 / + 8192 -- were left out of the
  register_all walk that enters a round's ties. `fl26regs600.lua` (0.2.2) widens the recount to
  600. Checks now reports a world whose regulation count is above what the switched-on modules let
  the game count (test_regs_recount). To confirm in the game: Install the modules, new career on
  the Modpack world, sider.log says "16 under its ties" for every August round and play-off, and
  the February Play-offs page lists 8 ties.
- 2026-10-14 (next update, Discord, thanks maur0): **Build stopped with `KeyError` in
  `lbplayers.py` (`_renumber`) on a world built before.** Build gives the world's own players
  the ids the last Build gave them (#126, kept in `fl26playerids.json` in the world folder). A
  player listed at two places -- one team id under two club keys, as a NewLife club listed twice
  gets -- was moved once and then looked up again under the id he no longer had; the other place
  also kept a temporary id, which the ids file then recorded, so the Build after next stopped.
  A player is now moved once, every place that lists him follows, and a stale or damaged ids
  file is skipped where it no longer fits. Checked without the game: maur0's recipe (four NewLife
  clubs each in two leagues, or twice in one) built three times in a row stops the 0.2.3 code on
  the third Build with his KeyError and builds three times with the fix; test_keep_ids reproduces
  it too. Until the update: delete
  `<game folder>\SiderAddons\livecpk\<world>\fl26playerids.json` before every Build. The world's
  own players then get their ids in the old order again, so a face given to one of them by his id
  (in Edit mode or a face pack) can end up on another player; faces and ids set in the recipe stay.
- 2026-10-14 (next update, Discord, thanks Vicentico): **NewLife Database: "Bring the game's leagues
  to this season" left out the Brasileirão Série B, as if the game had no Série B.** The game
  ships it (20 clubs), but its line-up is years old: only 6 of the 20 play in the release's 2026
  Série B (3 more came down from Série A), and a release league counted as a game league only
  when it held at least half of the game league's clubs. A league that holds a quarter of them
  now counts too when the two are each other's best match (no other release league holds more
  of the game league's clubs, no other game league holds more of the release league's). Checked
  without the game (NewLife 1.5b1: the plan lists 26 game leagues instead of 25; Série B keeps 9
  squads, swaps 3 clubs with Série A and replaces 11; test_newlife_game passes). Until the
  update, do not add Série B as a new league from the NewLife list: you would get two Série B.
- 2026-10-14 (next update, Discord, thanks Vicentico): **Cup mode: a saved World Cup (or any
  cup) could not be loaded -- the game loaded for a minute or two and closed** (0xc0000409 in
  ucrtbase, with the modules; without them the same save loaded in three seconds). The game keeps
  a cup save as its own copy of the season (teams, coaches, regulations, fixtures and the calendar),
  and writes it back into the live season on load. Three of that copy's destinations -- the cup's
  60 teams, 60 coaches and 40 regulations -- were addressed with a pre-computed offset that the
  raised limits never moved, so on load the cup's teams landed in the table's old place, which
  nothing reads any more, and the live season had no teams at all: the first match of the day
  found no team of yours, looked for the day's key date in an empty list and the game aborted.
  The three destinations now move with the tables (the calendar copy of the same object, which
  overran the cup state, was moved to the end of the object earlier in this update). Checked in
  the game on 2026-10-14: a World Cup save made with the modules loads in a few seconds and shows
  the cup menu (Sweden v Albania, Matchday 1); the live season holds the cup's 32 teams. A save
  made before this update loads too (it was the load, not the save, that went wrong).
- 2026-10-14 (next update, Discord, thanks Vicentico): **League Two: the promotion / relegation
  arrows stuck to the first rows of the standings when you scrolled.** The up-arrow pass only
  runs for leagues with a league below; a league without one skipped it, and since the down-arrow
  pass no longer touches a row past the relegation places, a row widget that once drew an arrow
  kept it when the scrolling list re-bound it to another club. The skip now jumps into the
  "no arrow" branch instead, so every row's icon is reset before the arrows are drawn. Checked
  without the game (the patched branch; the arrows are a 0.2.0 module, fl26rank); in-game check
  pending.
- 2026-10-14 (next update, Discord, thanks diwwanmago): **Build stopped with "players of <club>:
  no player <n> (was the club built?)" on a recipe from 0.2.1.** A 0.2.1 recipe may move the
  23rd..30th player of a new club (new clubs had 30 then; since 0.2.2 they have 22), and a club of
  a renamed league was looked up under its old name. Build now finds the club under the current
  name and skips the transfer of a player the club no longer has, with a NOTE in the log.
- 2026-10-13 (next update, Discord, thanks Vicentico): **a super cup added to a league of the game
  (New leagues > cups of the game's countries) was not a super cup.** The Supercopa de Chile came
  out as a 16-club knockout and the Supercopa Rei as a bracket of every Brazilian club ("from the
  2nd round"); in July the two clubs were taken from the table of a February-December league that
  was still running, and the match was not played properly and kept no stats. It was built on the
  FA Cup's shape, which the game fills with every club of the country. It is now built the way a
  new league's super cup is (a two-club copy of the game's super cup, which the game fills with the
  champion and the cup winner itself), and in a February-December country it is played at the end
  of January, after the season. Checked without the game (Build through Mod Studio: Chile, Brazil
  and Scotland each get a two-club cup in their country, Chile and Brazil dated day 30). Needs
  Build again. Not yet checked in the game.
  2026-10-14, same fix, second half: in a February-December country that alone was not enough.
  The season the game builds at New Year takes only the game's own cups, so a new league's super
  cup is added to it by the season module (from its league line), and a game league, which has
  no such line, was left out: dated in January, never played. Build now writes a `gsuper` line
  for it, the season module adds it to the New Year season, and the cup module fills it with the
  champion and the cup winner of the season just ended (the runner-up when the champion won
  both). Needs Install mods and Build again, then a new career; a world with no new league of its
  own does not start the season module, so there the January super cup is still not played
  (Build says so).
- 2026-10-14 (next update, found with the fix above): **a new division under a February-December
  league of the game (a J2 under the J.League, a second division under Saudi Arabia's or China's)
  could put its own champion into that country's super cup.** The cup module took the league of a
  calendar-year super cup from every league line naming one, and a division's line names its
  country's super cup too (to keep its clubs out of it). It now takes it from a top division's
  line only; the game's super cup is filled by the game again. Needs Install mods. Build's
  summary also said a new February-December league's super cup follows the Belgian one's date;
  it is played at the end of January, and the summary now says so.
- 2026-10-06 (Mod Studio 0.1.9, Discord): **the first round of a new country's national cup paired
  only clubs of the same division.** A cup is drawn in the order its clubs are written (1 v 2, 3
  v 4 ...), and both Build and the cup module (fl26chain, which refills a two-division cup at
  run time) wrote the whole top division before the one below. The two divisions now go in turn, so a first round is top flight against the second division; when one has more
  clubs the extra ones meet each other at the end. A world built before needs Build again and a
  new career.
- 2026-10-06 (Mod Studio 0.1.9, Discord): **Build page text cut off with Windows scaling up.** On
  a short window the European cups and New clubs cards were squeezed and their hints cut in
  half. The hints sit under their option now and the cards scroll on their own; checked at 175%.
- 2026-10-06 (Mod Studio 0.1.9, Discord): **Build stopped with "players of ...: 57 players -- a
  club has at most 40".** A NewLife club keeps its world id from one Build to the next (0.1.8),
  and those ids sit just above the game's. A club made to take a game club's places (Swap leagues
  with a club, a new name) was given the next id up without looking, so it got a NewLife club's
  id: two clubs with one id, two squads of 30 on one club. Every id Build hands out now steps
  round the NewLife ones. Reproduced with the reporter's recipe (Austrian Premier Division, RB
  Salzburg and Sturm Graz swapped for new clubs); with the fix no two clubs share an id.
- 2026-10-07 (Mod Studio 0.2.0, run023): **the AFC cups still took J1 and the Saudi league by squad
  strength in the second summer.** In a world with game seasons both play August to May, but the
  game's own event table closes them at New Year, so the summer teardown never named them and
  their final table was not kept. A league a cup takes places from now has its table kept at the
  summer teardown whenever every match of its season is played, named or not; one still in its
  season (China) goes on by its live table. A rollover in game is still to be seen.
- 2026-10-07 (Mod Studio 0.2.0, GitHub #106): **nobody went up or down under an Apertura/Clausura
  league.** Its Clausura starts from zero points, so the season's total has no table at the end
  ("season table missing, 0 clubs" for Peru and Uruguay) and fl26chain had nobody to relegate.
  The standings are now counted from the played matches of both phases, as for the continental
  places; half a season played gives no table. Checked without the game (test_chain_apclau.c);
  a rollover in game is still to be seen.
- 2026-10-07 (Mod Studio 0.2.0, GitHub #107): **a drag on the Leagues page re-sorted the Build
  order by continent.** The page groups its list by continent and wrote that order back over the
  whole recipe, so North and Central American and Oceanian leagues always came last: always the
  ones without a Select Team place or in place of a game group, whatever Move up / Move down had
  set. A drag now reorders a continent's leagues only among the places they already hold.
- 2026-10-08 (Mod Studio 0.2.0, fl26swiss): **in a big world, league matches were never
  played and no screen said so.** A calendar day holds 280 matches and the game drops the rest
  without a word. Every league took the same few days: the one day left between a midweek
  round and a European week, or between New Year's round and a national cup round, so in a
  world of 34 leagues day 65 asked for 403 matches and nine days were over the 280. 688 to
  1078 matches of a season were lost (calcomp.py: up to 96 in one league). Now only a league
  that sends clubs to Europe keeps clear of the European days, a league round may be two days
  from a national cup round instead of three, and each league's rounds lean a day or two later
  by regulation id, the way real leagues spread over Saturday to Monday. Checked in game (the
  same world, a new career): 2 matches of 14,400 left without a day.
- 2026-10-08 (Mod Studio 0.2.0, fl26caps): **a calendar day holds 792 matches instead of 280.**
  Spreading the leagues kept the 34-league world just under the old ceiling, with no room for
  a bigger one. The patch set now widens every day of the calendar (the `-calendar` part,
  3519 patches in all) and moves the calendar to the top of the edit block. **A career saved
  with an older release does not load in 0.2.0** (it stays on the loading screen): start a new
  one. The worlds themselves are unchanged and need no new Build. Checked in game: a new
  career played a whole season, days of 281 matches included, without a crash.
- 2026-10-08 (Mod Studio 0.2.0, fl26clubs, LaraCroft on Discord): **Other European lost its last
  clubs** -- as many as a Build moved from it into new leagues (Finland took one: Zalgiris was
  gone; Hungary: Wisla). Entering a mode, the game loads the Edit save's own club lists and
  writes the clubs without raising the list's count, which still holds the shorter list the
  game counted at boot. fl26clubs now watches those writes and serves each "other clubs" list
  as far as it was really written.
- 2026-10-08 (Mod Studio 0.2.0, Vicentico12 on Discord): **Cups of the game's countries had no
  logo.** The league cups and super cups Build adds to the game's leagues always got the drawn
  emblem; that window now has a Logo for each.
- 2026-10-08 (Mod Studio 0.2.0, LaraCroft on Discord): **New clubs page: Team ID showed "None"**
  for a club that gets its id at Build. It now says so ("at Build").
- 2026-10-08 (Mod Studio 0.2.0, fl26swiss, rwee on Discord): **the game's own leagues played on
  Champions League days** (the Bundesliga, the Super Lig and the Pro League on the January
  matchday, day 20). The two free days around European and cup days were meant for every
  league since 0.1.8, but the test that picked the game's leagues read a field that is only
  there in the file's record, so none of them was ever spaced. Checked in game: no league
  with European places has a round on a European day.
- 2026-10-08 (Mod Studio 0.2.0, fl26swiss, GitHub #43): **the board's season objective told a
  club of a new Asian or South American league to win the UEFA Champions League.** The owner's
  judges take the continent from the league's competition code, and a league of ours that plays
  August to May keeps the UEFA code on purpose (the season-end filter needs it). Their 18 calls
  now go through fl26swiss, which turns a UEFA answer into the AFC Champions League for a club
  whose country is in the AFC, and into the Libertadores for CONMEBOL; Build writes each
  country's confederation into the world file for this. The game has no objective for the
  African, North American or Oceanian cups, so those clubs keep what the game picks. Checked in
  game: the hook installs and the objectives meeting runs; the AFC objective itself is still to
  be seen on a club the board expects in the continental cup.
- 2026-10-06 (Mod Studio 0.1.9, Discord): **Leagues page: a league dragged to a new place
  disappeared** until the list was filled again (Ours and back to All). The drop moved it and the
  drag then removed the row once more. Fixed; the list is also refilled after a move.
- 2026-10-06 (Mod Studio 0.1.9, GitHub #54): **Build stopped with "No such file or directory:
  ...UniformParameter.bin" on a custom database.** The kit step took "our clubs" to be the ids
  from 71578 up, the first free id under the plain game. A database with fewer clubs leaves a
  lower id free (71213 in the report), so none of the new clubs was found, no kit folder was
  made and writing the kit archive failed. Build now names the clubs it made, and the folder is
  made first. Reproduced and checked with a base whose new clubs start at 71213: 72 clubs, 288
  kit files. A world on the plain game gets the same kits as before, byte for byte.
- 2026-10-05 (Mod Studio 0.1.8, Discord): **a NewLife club played with the placeholder squad --
  players called "FL P00151" ... rated like a top club -- although the NewLife Database has its
  players** (CS Gloria Bistrita, Romanian Second League). Build matched a club's players to it
  by the league's name exactly as Mod Studio wrote it, so a league whose name differed by a
  space or a capital letter from the one Build uses left all its clubs on placeholders, and
  said so only in a quiet log line. Build now matches the name loosely and writes a NOTE for
  every NewLife club that still has no squad ("update or add the league again on the NewLife
  page"). The placeholder players a NewLife club keeps because the release has fewer than 18
  players for it now get a name made from a first name and a surname of their league's
  players instead of "FL Pnnnnn". Confirm: add a NewLife league with small squads, Build, start
  a career: no "FL P" name in its clubs.

- 2026-10-05 (Mod Studio 0.1.8, fl26swiss, GitHub #70): **the CAF Champions League and the
  Confederation Cup played on Mondays and Sundays, the AFC Champions League partly at the
  weekend.** The continental cups the world builds now play midweek, the way the European ones
  do: a cup the league champions go to (CAF Champions League) on Tuesdays, the cup below it
  (Confederation Cup, AFC Champions League Two, Copa Sudamericana) on the Wednesdays of the same
  weeks. The game's own AFC Champions League has every date moved to the nearest Tuesday,
  Wednesday or Thursday. The two free days between matches now also count those cup days.
  Checked in game: AFC Champions League knockout, 2 of 8 dates moved, groups already on
  Wednesdays. Confirm: a world with the CAF cups, Competition Info calendar of the CAF Champions
  League: Tuesdays; Confederation Cup: Wednesdays.

- 2026-10-06 (Mod Studio 0.1.8, fl26swiss, GitHub #70): **the Club World Cup had no club from
  Africa or Asia when the world builds its own continental cups.** The winner of each continental
  champions' cup of the world (CAF Champions League, AFC Champions League of ours) is kept past
  the July teardown and goes into the Club World Cup: into our 32-club one, and into the game's
  own, where it takes the place of an entrant from that confederation. Checked in game: season 2,
  day 332, the CAF Champions League winner went into the game's Club World Cup in place of an
  African entrant.

- 2026-10-06 (Mod Studio 0.1.8, fl26chain, GitHub #79, #81): **nobody went up or down between
  a split league (regular phase, then groups) and the league below it.** The game moves no club
  between a split league and the league under it, and the regular phase is refilled with last
  season's clubs before the season-end pass is over. The pair is now finished like a deeper
  chain, and the regular phase takes the same swap: each relegated club's place goes to a
  promoted one. Checked in game (Egypt, 20 + 18 clubs): after the rollover the top league, its
  regular phase and the second division all had three clubs swapped, the same three.

- 2026-10-05 (Mod Studio 0.1.8, fl26swiss): **the first-season European clubs picked in Mod
  Studio were not taken in a career in a January league (China, Japan ...).** Such a career is
  built on day 0, and the final table the game keeps from its first half-year made the module
  think a season had already been played. Checked in game: a Chinese career, the European draw
  takes the picked clubs (sider.log `first-season list -- 1 / 1 / 1 clubs taken`).

- 2026-10-05 (Mod Studio 0.1.8, fl26swiss, Discord): **a club in Europe played three matches in
  four days (league on Saturday, Champions League on Monday or Thursday, league again two days
  later), and the result screen of a European league-phase match read "Group stage".** The
  Champions League and Europa League league phase now play Tuesday/Wednesday and the Conference
  League Wednesday/Thursday, as in reality. Every league -- the game's own and the League
  builder's, top flights and lower divisions, August-May and calendar-year seasons -- has its
  rounds moved the fewest days needed so that a club always has at least two free days between
  two matches (league, national cup, league cup, European or continental cup); the League builder's league cup moved to days that leave room for it. The
  result screen now reads "League Phase" for all three cups. Checked in game: in the second
  season's calendar, read live, no league has two rounds less than three days apart (sider.log
  `moved for 3 day(s) between matches` for the leagues it moved), the Belgian league's rounds
  are clear of the European and cup days, and every match of the season is on the calendar
  (9486 of 9486, busiest day 252 of the 280 the game allows).

- 2026-10-05 (Mod Studio 0.1.8, fl26swiss, GitHub issue #75): **Champions League, Europa
  League and Conference League matches in the league phase were labelled Matchday 1, 3, 5, ...
  (or 4 for the second round) in the schedule and calendar.** fl26swiss splits each round into
  two halves internally and the game printed the half's number. The label now shows the round:
  both halves read the same matchday; the internal numbering that ties a match to its date is
  unchanged. Checked in game: Anderlecht's second and third Champions League games read
  Matchday 2 and Matchday 3.

- 2026-10-05 (Mod Studio 0.1.8, fl26swiss, GitHub issue #54): **Europa League league-phase
  rounds fell on the same days as league rounds, and one Champions League round (day 20) did
  too, so a club in both played twice in a day or had a match moved.** The Europa League now
  plays on the Champions League days, and the January round moved a day. League rounds of
  leagues built by the League builder that still land on a European day are stepped one to
  three days off it, keeping their order. Checked in game: league and European dates of a
  Belgian club in the Champions League no longer meet.

- 2026-10-05 (Mod Studio 0.1.8, fl26comptab, GitHub issue #43): **A new league on one of the
  game's group slots (the SuperSport HNL on slot 28) showed a category text in the Master League
  Select Team panel -- "In this category, the leagues of the teams you have chosen ... South
  American based leagues" -- instead of its League Info.** The panel picks that text by slot,
  from a list in the executable, whatever league sits there. fl26comptab now turns the panel to
  League Info for every slot one of our leagues is on; slots with none of ours (Other European
  Leagues and the like) keep their category text. Checked in game: the HNL and Prva NL panels
  read like the Premier League's (cups, promotion/relegation, higher and lower league).

- 2026-10-05 (Mod Studio 0.1.8, fl26swiss, GitHub issue #100): **Kick Off > Cup with the
  Champions League or the Europa League showed "Draw Size 36", drew only group A and crashed
  once a club was picked.** Their league phase of 36 is run by fl26swiss, and only in Master
  League; Cup mode draws groups of four from it and cannot. The game has no setting that keeps
  a competition out of Cup mode alone, so fl26swiss now leaves every competition whose group
  phase has more than 32 clubs (the Champions, Europa and Conference League of the new format)
  out of the Cup mode list. Master League is not touched. Checked in game: the list goes from
  EURO straight to the Copa Libertadores.

- 2026-10-05 (Mod Studio 0.1.8, fl26regen, Discord): **regens of a country full of imported
  players got a first name for a surname: a dozen Polish regens all called "Tahj".** Mod Studio
  wrote a player's whole name into all four name slots, the shirt name too. The regen module
  reads a shirt that is the whole name ("WU LEI") as a family-first country's, so a country with
  more imported players than game players (Croatia with an imported HNL, Poland in NewLife) was
  taken as family-first: the regens got another player's first name on the shirt and on screen.
  The module now reads such a player given-first, and Mod Studio writes the family name in
  capitals into the shirt slots, as the game does ("Luka Modrić" -> MODRIĆ). Regens already
  named keep their names until the season is loaded again; then they get the right ones.

- 2026-10-04 (Mod Studio 0.1.8, GitHub issue #86): **a new division under the Saudi Pro League
  started its season in February, though the League window said "August to May".** The game
  plays Saudi Arabia, like Brazil, Argentina, Colombia, China, Chile and Japan, from February to
  December (its region table, read from the game's exe), and a division below one of their
  leagues plays that season with it. The window's Season box now shows that season for a
  division under such a league (or under a new league that plays February to December), and
  *Check the plan* says "plays February to December with the league above it". Nothing in the
  built world changes: it already played that way.

- 2026-10-04 (Mod Studio 0.1.8, GitHub issue #60, Discord): **a club of the game moved into a new
  league (Sparta Prague, Universitario ...) was still listed in its old "Other European Leagues" /
  "Other Latin American Teams" group as well.** The game files a club into those groups at start
  from a value in the club's own record (Team.bin, byte 0x4f, high half), not from the
  competitions, and Build did not touch it. Build now clears it for a moved club, and for the
  club that takes a moved club's place in a league. Checked without the game: in a test world
  Sparta Prague (2 -> 0) and Universitario (6 -> 0) changed and no other club did. Not yet
  checked in the game. **Build the world again.**
- 2026-10-04 (Mod Studio 0.1.8, Discord): **J1 League was missing from the Division list, so no
  league could go under it.** The game's J1 League still points down at regulation 145, the old
  J2, which the tables do not have; the list took that as "already has a league below". A link
  to a regulation that is not there now counts as none, and a J1 League league cup no longer
  follows it. Checked without the game: J1 League is in the list, and a build with a J2 under it
  links 52 -> 11 both ways. Promotion and relegation between J1 and the new league are not yet
  checked in the game.
- 2026-10-04 (Mod Studio 0.1.8, GitHub issue #79): **Colombia showed up twice in the Division
  list** (Liga BetPlay DIMAYOR I and II), and MLS too (First and Second Round). They are the two
  halves of one Apertura/Clausura season of the game, not two first divisions. The list now has
  one entry for each, under the season's name; a league put under it goes under the first half,
  as before. Checked without the game: 18 divisions listed, each once. Promotion and relegation
  under a league like that are not yet checked in the game.
- 2026-10-04 (Mod Studio 0.1.8): **a new league, cup or phase had no name in ten of the game's
  languages.** A regulation keeps its 20 names as two runs of ten with 32 empty bytes between;
  Build wrote twenty in a row, so the second run started 32 bytes early and read empty (and a
  renamed league of the game lost those ten names the same way). All six places that write the
  names now use the two runs. Checked without the game: every league, split phase, Apertura /
  Clausura, play-off, league cup and Conference League regulation of two test worlds has its
  name in all 20 slots, and the bytes between the runs stay zero. **Build the world again.**
- 2026-10-04 (Mod Studio 0.1.8, Discord): **new clubs had no third kit.** Build lent only the
  first, second and goalkeeper kit. It now lends a third kit as well: the donor club's own when
  it has one whose texture is in the game (378 of 708 donors), otherwise the next donor's.
  Checked without the game: 30 clubs got 120 kit definitions. Not yet checked in the game.
- 2026-10-04 (Mod Studio 0.1.8, GitHub issue #86): **a league of the game could not send clubs
  to the AFC Champions League Two (or another continental cup of the League Builder's).** The
  European places window offered it, then Build stopped with "competition 8 is a cup of the
  League Builder's, for new leagues". Such a place now joins that cup together with the new
  leagues' places, and the league keeps its other places. A cup winner's place still cannot go
  to one of these cups. Checked without the game: Saudi Pro League 2nd and 3rd went into the AFC
  Champions League Two (16 clubs) in pot 1 and pot 2, and its AFC Champions League place stayed.
  Not yet checked in the game.
- 2026-10-05 (Mod Studio 0.1.8, GitHub issues #46 and #86): **the Team of the Season of a new
  league was empty, and Competition Info had no Individual Titles or Team of the Season for
  it.** The regulation row a new league sits on said "no season awards" for ten of them (the
  HNL among them), so the game picked no team at the end of the season. The competition module
  now turns the awards on for every new league. Checked in the game: at the end of a season the
  HNL showed both items, and a full Team of the Season of eleven HNL players.
- 2026-10-04 (Mod Studio 0.1.8, GitHub issue #54): **a league round was played on the day of a
  European match, hidden from the calendar, and the result went into both tables.** Each new
  league plays the big leagues' calendar moved by a few days, and the number of days comes from
  its regulation ID. The move was only there to spread the matches of a day and never looked at
  the European days: Romania on ID 93 (+6 days) had five rounds on Conference League days.
  Build now gives a league with European places the ID whose days miss the European ones (and
  its league cup's), from the IDs of the same Select Team rank. Checked without the game: the
  reporter's world went from up to 10 such days per league to at most 1 (a January Europa League
  day and the Conference League final). **A world built again gets other IDs for these leagues,
  so a career started on the old build of that world may not load: start a new one.** Not yet
  checked in the game.
- 2026-10-05 (Mod Studio 0.1.8, GitHub issue #77): **a new country's national cup kept last
  season's goals, assists, individual titles and Team of the Tournament.** The game closes a
  competition at the end of its season (old matches deleted, statistics cleared) only when it
  is on a list in the exe, and a cup of ours is not. `fl26swiss` now closes the cup together
  with the cup of the game it takes its dates from (the FA Cup, for most). Checked in the game
  on a Croatian D1/D2 world: after the July rollover all four lists of the cup were empty, its
  bracket held 20 clubs and opened, and the next season's first round was played. A world
  built before 0.1.8 has no field size for its cup in the world file, and a cup of 22 clubs
  then crashes the bracket screen (#74) once the cup is refilled. **Build the world again.**
- 2026-10-04 (Mod Studio 0.1.8, GitHub issue #78): **Competition Info listed a league cup's
  pre-round ten times under the same name.** A pre-round is one regulation and eight copies
  for its ties, and the list for a country of the game shows every regulation. `fl26swiss`
  now leaves the copies out of that list. Checked in the game: the Premier League's league cup
  shows as two entries (pre-round and main cup), and both open.
- 2026-10-04 (Mod Studio 0.1.8, GitHub issue #64): **Game Plan lagged while fl26regen was on.**
  The module puts the pack faces of regens and new players back every 32 files the game loads,
  and Game Plan loads hundreds of files at once (every bench player's picture). It now does this
  at most four times a second, and at once after a load. Looking for the world's new players in
  the database also skips most players straight away. Not yet checked in the game.
- 2026-10-04 (Mod Studio 0.1.8, Discord): **switching to a profile turned modules and the live
  world off without a word.** A tester switched to "As found" (the setup Mod Studio found the
  first time it ran). That profile is older than the tester's world, so it put an old world back
  and turned off Regen Faces and two `fl26nullguard` modules. League Builder's *Switch on* was
  not the cause. Profiles now lists what goes off and what goes on before anything changes, says
  so when the live League Builder world or League Builder modules are among them, and changes
  nothing until you say yes. A profile that changes nothing just says so. Mod Studio also starts
  on the world switched on in the game now: the header shows it, and when the last recipe open
  was another world, the recipe Build kept for the live one is opened instead (or the status bar
  says which one to open).

- 2026-10-03 (Mod Studio 0.1.7.1, GitHub issue #80): **a new league right under a second division
  of the game (League One under the Championship, Serie C under Serie B ...) stopped *Check the
  plan* with `TypeError: cup_field() takes 1 positional argument but 4 were given`.** Two functions
  had the same name and the second one replaced the first. The one for a country's cup is now
  `cup_field_of_region`. Checked without the game: a plan with League One and League Two under the
  Championship now says the FA Cup keeps the game's divisions 17 and 79. Not yet checked in the game.
- 2026-10-03 (Mod Studio 0.1.7.1, Discord, thanks vector360): **a recipe whose only change was a
  league cup or super cup for a game country** (New leagues > cups of the game's countries) **was
  "nothing to build".** The check now also counts the cups of the game's countries, European places
  of the game's leagues, the UEFA ranking, pre-season cups, competition names and logos, the
  Conference League and CAF Super Cup switches, the Saudi August start and editable kits. Checked
  without the game: a recipe with only a Premier League league cup plans that cup.
- 2026-10-02 (Mod Studio 0.1.7, GitHub issue #74): **a national cup of 22 clubs crashed the game** on
  the cup's bracket (Database > Competition Info > the cup > Fixtures) and after its first round.
  The bracket screen has a layout for byes only for fields of 2 to 16, 18, 20, 24, 28, 30 and 32
  clubs; for 17, 19, 21-23, 25-27 and 29 it reads a layout that is not there. A cup of a top
  division and the one below now takes the largest field the screen can draw (22 -> 20: the top
  division and the first clubs of the one below), and a game's cup only takes our second division
  too when the sum is such a size. The game fills a national cup from the two leagues whatever
  its entry list says, so it is `fl26chain.dll` that writes that field (`cupn=` in the world
  file). **Build the world again** with 0.1.7's modules and start a new career.
- 2026-10-04 (Mod Studio 0.1.8, Discord): **a NewLife player the game already has could end up
  at two clubs.** He is meant to move to his NewLife club (same name in these tables), but when
  the move was refused -- his game club would have dropped below 18 players, or an earlier league
  had already taken him -- the row was added as a **new** player, so the same man was at both
  clubs. A refused move now leaves the player out of the NewLife club; the prototype player of
  his place stays, so the club never drops below 18. Rows with no `game_id`, or an id that is
  not a player of these tables, are still added as new players. The NewLife page says how many
  were left out. **Build the world again** and start a new career.
- 2026-10-04 (Mod Studio 0.1.8, GitHub issues #90 and #88): **a NewLife Database club kept its
  NewLife id (98304 and up) as its team id in Team.bin**, which is outside the block the game
  reads for clubs (up to 81919), so no kit, crest or Kit Server `map.txt` could be keyed on it.
  A NewLife club now gets a world id of its own, counting up after the ids the builder gives its
  own clubs and after any `club_ids` of the recipe, the same ids every time. The **Club id**
  column on New clubs shows it before a build. **A world built before 0.1.8 must be built
  again and the career started new for the kits to follow.**
- 2026-10-04 (Mod Studio 0.1.8, GitHub issue #95): **a national cup of 33 to 43 clubs
  crashed the game** (a Copa Peru of 18 + 17 = 35). The rule above covers fields of 32 or
  fewer; a field of 33 to 43 that no shipped cup has exactly had no bracket either. The cup
  size rule is now: up to 32 the bracket sizes, above that 32, 44 (the FA Cup's own size) or
  a size a shipped cup has exactly. A field of 35 is cut to 32 and the world file's `cupn=`
  names it for fl26chain; a field of 22 still gives 20, and 44 is unchanged. **Build the
  world again** and start a new career.
- 2026-10-04 (Mod Studio 0.1.8, GitHub issues #75 and #63): **a world built from tables
  before SP's "National selection 2.2" update gave wrong starting line-ups and missing
  transfers when it was on together with an edit file.** The builder unpacked only
  `download/data_s2526*.cpk`, so its Team.bin / Player.bin came from the tables before the
  update (`download/data_extra*.cpk`). The update's archives are now unpacked after those,
  over them, and the kit-texture list sees them too; with no `data_extra*.cpk` nothing
  changes. **Unpack the tables again in Settings > Unpack the game's tables** for this to
  take effect -- Mod Studio does not do it by itself.
- 2026-10-01 (Mod Studio 0.1.7, GitHub issue #73): **with 33 or more new leagues, the game's
  "Other European Leagues" and "Other Latin American Teams" groups vanished from Select
  Team** (Sparta Prague, APOEL ... / Penarol, LDU Quito ...). Four of the ids the builder hands
  out sit on the slots of the game's four "other clubs" groups, and they came before the last
  ones. They now come last: the 33rd and 34th league take the two small groups ("Other Clubs
  (Africa)", "Other"), the 35th to 37th get a hidden slot (they play, no career starts in
  them), and only the 38th and 39th take the two big groups. The plan names every league that
  takes a group's place. **Build the world again** and start a new career.
- 2026-09-30 (Mod Studio 0.1.4): **a split or Apertura/Clausura league in a new country showed
  one club on every row** (issue #37, and an Egyptian split). The badge of a row goes by the
  team id, the name and the match by the team record, and the values our new clubs carried in
  split phases pointed at record 0: every row read as one club, a match between two of them
  asked for *"2 Controllers"*, and the phases were never played. `fl26swiss` and `fl26join` now
  give such a value the row of its own record where the values are used to make matches, a
  playoff filled at the end of its phase is started as the game's own group fills are, and a
  playoff whose phase played no match is not filled. Confirm: every club under its own name,
  the Apertura playoff before the Clausura, `fl26swiss` report lines for each phase in
  `sider.log`.
- 2026-09-30 (Mod Studio 0.1.4): **the same clubs played the Copa Libertadores and the Copa
  Sudamericana** (issue #37). The continental cups Mod Studio builds skipped clubs already in
  another of them, but not the game's own Libertadores (regulation 9), its qualifying round (8)
  and the AFC Champions League (15), whose fields are set on day 0. They are now skipped too.
- 2026-09-30 (Mod Studio 0.1.4): **a club sent to the Libertadores qualifying round stayed at
  home** (issue #33). The round holds only shipped clubs, none from the pool the other places
  replace. `fl26swiss` now gives each of our places the place of a shipped club (the last one
  listed of the country with the most clubs in the round, at most half the round), and the
  round's ties follow. `sider.log`: `... in place of <team> (slot ...)`.
- 2026-09-30 (Mod Studio 0.1.4): **the cup of a country the game already has kept a new second
  division out** (issue #32). It now takes both divisions, the top one's clubs first, when its
  calendar dates every round of that field and the field is at most 44 clubs (Build raises the
  cup's bracket in the world's tables); `fl26chain` gives the cup both leagues' clubs.
- 2026-09-30 (Mod Studio 0.1.4): **a CAF cup with fewer than 4 places was not built** ("a cup
  needs 4 clubs"). It now takes the next CAF cup's places, then the next league positions.
- 2026-10-01 (Mod Studio 0.1.6, GitHub issues #53 and #54): **a world with no league of ours
  in the season** (only the European cups, or only exhibition leagues) **started a career with
  no schedule for any league**. Without a league of ours `fl26join.dll` is not loaded, and
  `fl26seasonend.lua` fell back to a guard meant for a setup without it, which took every
  league off the list for the new season. `fl26seasonend` now changes nothing when the world
  file holds no league that plays a season. Confirmed by the reporter.
- 2026-09-30 (Mod Studio 0.1.4): **a national cup needed 12, 16, 18 or 20 clubs** (or 36, 40,
  44 with the division below). Any field up to 44 now plays on the English cup's calendar,
  which dates every round of a field of 9 to 64, with the game's own byes.
- 2026-09-30 (Mod Studio 0.1.4): **a league of a new country outside Europe with no division
  below it played no second season** (an Egyptian, Moroccan or Venezuelan league on its own;
  GitHub issues #40, #41). 0.1.3.1 kept UEFA only on an upper division, and the July
  season-end filter passed over the others: `fl26join.log` said `door(<id>) -> no ... flag OFF`
  from the second season on. With its continent's code such a league also entered its first
  season late, on a registration day after the career started, so rounds dated before that day
  were lost (a K League starting from round 3). The builder now keeps UEFA on every league of a
  new country that plays August to May; February-December countries keep their own code.
  Checked in game on 2026-09-29: Egypt (split), Morocco and Venezuela (Apertura/Clausura) enter
  the season when the career is created and again in July (`door(<id>) -> YES` from
  `141315c0b`), with every match of the second season on a calendar day (Egypt 190, Morocco 240,
  the Apertura 66). Side effect: Select Team's *League Info* panel shows the European cups for
  these leagues; their places still go to their own continent's cups. **Checks** names a world
  built before 0.1.4. **Build the world again** and start a new career.
- 2026-09-29 (Mod Studio 0.1.3.1): **a new country outside Europe lost its leagues after the
  first season.** Since 0.1.3 a new league carries its country's confederation, but the game
  moves clubs between two divisions only when the upper one passes a July season-end filter
  that wants UEFA for the regions of new countries: a Peruvian or African first division
  promoted nobody, and the July season list then left both divisions out, so they had no clubs
  from the second season on. The builder now keeps UEFA on an upper division of a new country
  (the division below keeps its own), and the League Info icons come from the world file's
  `conf` instead. Checked in game: Peru first and second division swapped 3 and 3 clubs in
  July. **Build the world again** and start a new career.
- 2026-09-29 (Mod Studio 0.1.3.1): **a new league that plays January to December played no
  second season**, and the next New Year promoted the same clubs again (duplicates in the
  division above). Two causes in `fl26join.dll`: the July season list let such a league in a
  second time (a doubled schedule that could not be finished), and on day 41 the league,
  flagged again by the promotion at New Year, read as "already in a season" and was left
  out. Now it is judged by whether it has rounds, not by its table. Checked in game: a Saudi
  second division promoted and relegated at New Year and started its next year (30 rounds for
  16 clubs). `fl26join.log`: `door(<id>) YES` once on day 41.
- 2026-09-29 (Mod Studio 0.1.3.1): **with the Conference League off, the Champions League and
  Europa League broke** (issue #33). `fl26swiss.dll` runs their league phase of 36 in every
  world, but with the option off the builder left the game's groups of four. The league phase
  and the Europa League play-off are now built either way; **Checks** flags a world built the
  old way.
- 2026-09-29 (Mod Studio 0.1.3.1): **an Exhibition only league went to the bottom of
  Competition Info** (below Classic Teams). Its region is now in the world file's order line.
- 2026-09-29 (GitHub issue #39): **with 37 to 39 new leagues, the last ones are missing from
  Select Team.** That is the fix for #26 below: Select Team has room for 36 new leagues, and the
  37th to 39th get a hidden slot. They play their season, but no career can start in them. Mod
  Studio 0.1.4 names them in the plan (*NOTE: no place in Select Team for ...*); put the leagues
  you want to play with first in the list.
- 2026-09-29 (Mod Studio 0.1.3.1): **the League window was taller than a 1080p screen**
  (issues #34, #35); it now fits the screen and scrolls.
- 2026-09-28 (GitHub issue #26): **the Asia-Oceania national teams and the Classic Teams
  vanished from Kick Off** in a world with 37 or more new leagues. The 37th to 39th league
  took Select Team slots 4, 5 and 6, which the Kick Off list keeps for those entries. The
  builder now gives those leagues a hidden slot (they play, they are not in the Select Team
  list), and `fl26comptab.lua` refuses slots 4-6 also in world files built before. Confirm:
  Kick Off shows both entries again.
- 2026-09-28 (GitHub issue #27): **a new league that plays January to December** (Colombia,
  Japan and the other calendar-year countries) was closed by the game's July season teardown
  like a European league, and lost its second half. `fl26join.dll` now leaves such a league
  alone in July and its region closes it at New Year, and `fl26swiss` dates it between days
  45 and 333. Confirm: `sider.log` at boot says `calendar-year leagues of ours (closed at New
  Year): <n>`, and the league still has fixtures after July. Measured 2026-09-29 with a Saudi
  second division: all rounds February to December, New Year without a crash. Promotion and
  relegation with the division above at New Year did not happen yet (`fl26join.log`:
  `season end: ... 11(no table) 162(below has none)`); fixed in 0.1.3.1, see above.
- 2026-09-28 (Evo-Web report): **two clubs of one country could meet in the league phase**
  (Manchester United v Manchester City). The draw was a fixed table by list position; each pot
  is now reordered so one league's clubs are spread. Confirm: `sider.log` has `draw spread by
  league: ... before, 0 and 0 after` for the Champions League and the Europa League. The
  Conference League, with more clubs from a few countries, can keep one such pair. Since Mod
  Studio 0.1.4 the draw follows UEFA's rules instead: no club meets a club from its own
  country, and at most two of its opponents come from any one other country (`sider.log`:
  `draw by association: ...`, then one line per club with its opponents' countries). A field
  that no draw can satisfy keeps the closest draw and says so.
- 2026-09-28 (Evo-Web report): **a shirt number typed as 10 came out as 11.** The game stores
  the number minus one; the player editor, the builder and Mod Studio now read and write it
  that way. Numbers set with an older version are one too high: set them again.
- 2026-09-28: **a new league outside Europe sat among the European categories** (an Emirati
  or Peruvian league listed as UEFA). Every new league was a copy of England's row; the builder
  now writes the country's own confederation.
- 2026-09-28: **`mkcup.py --region` took the raw byte**, so `--region 29` put the cup in
  region 35. It is now a region id.
- 2026-09-28 (GitHub issue #28): **Sider in a folder not called `SiderAddons`** was not found.
  Mod Studio and the League Builder now look for the folder that holds `sider.ini`, and
  Settings chooses between several.

- 2026-09-27 (Evo-Web report): **in the first season `fl26swiss` put big clubs such as PSG,
  Real Madrid or Inter in the Conference League.** With no final tables yet, the access list
  read the league's own club list, which is in no useful order. Worse, a new career is built
  on day 216, after the summer capture, so its empty tables were captured as if they were
  final. Now tables with no match played are not kept, and a first season orders each league
  by squad strength (the eleven best players by their ratings). Confirm: start a new career,
  play to the end of August; `sider.log` shows `first season -- reg ... by squad strength`
  and `108 from first-season order`, and the Champions League holds the strongest clubs.
- 2026-09-27: **new clubs played in the plain default kit even after `mkkits.py`.** The tool
  named the files after the team id (`72163_DEF_1st_realUni.bin`), but the engine looks a kit
  up under a shortened number and a range tag: ids 65536..81919 are `<id-65536>_ACL_...`, the
  form the game uses for its own AFC clubs. `mkkits.py` now writes those names. Confirm: rerun
  `mkkits.py ... --archive` into your world, pick one of your clubs in Kick Off; the pre-match
  screen and the Strip screen show its donor's kits.
- 2026-09-27 (GitHub issue #12): **a Master League career in a league on region 29 started on
  1 January with no table and no calendar,** with or without `fl26augseason`. Region 29 was
  never reachable in the stock game, so two tests in the career builder that throw region 29
  out never fired. With `fl26reg64` they do, and the league is removed from the new career
  (it is still there at boot and in the main menu). `fl26reg64.lua` now also patches both
  tests (`0x141264659`, `0x141264b51`). Only careers created after the update keep the
  league. Regions 30 to 63 were never affected.
- 2026-09-27 (GitHub issue #11): **an added league could show another country's flag.** The
  game's own region-to-country table still answers for four regions no shipped league uses:
  11 Poland, 13 Sweden, 14 Norway, 20 Mexico. `spreadregions.py --plan own` hands those
  regions out, so a league placed there wore that country's flag (the tester saw a Swedish one
  on a Lithuanian league). `tools/mkflags.py` now writes each league's own country for those
  regions, or "no country" when it cannot tell, and warns when it overrides the game. It also
  fills the new Select Team flags in `fl26comptab.lua`. Checked against `Country.bin`: every
  flag id in the tables is the country it claims.
- 2026-09-27 (GitHub issue #10): **the UEFA play-offs were skipped in later seasons played
  in one session.** With `fl26swiss`, in seasons 2 and 3 the league phases ended and no
  play-off followed: the Champions League screen showed `%s` and eight empty rows, the Europa
  and Conference League stayed on the league phase. A restart of the game made the next try
  work, which is why it looked intermittent. The DLL guards against drawing a play-off twice by
  keeping the day it was drawn, and the game's day counter is the day of the calendar year: a
  season later the same February day (December for the Conference League) looked "already
  drawn", so nothing was drawn and the game was told it had been handled. The tester's log
  shows exactly that (the progression answered for all three, with no tie lines). The final
  league tables kept for next season's UEFA places had the same flaw from the third season on.
  `fl26swiss.dll` now counts days across New Year for every such check. Not yet followed here
  through two play-offs in one session (the protection crashes above force restarts in our long
  runs); the first play-off of a session is unchanged. A save made after a missed play-off does
  not get it back: replay from a save before the league phase ended (for the Conference
  League, before its last matchday in December).
- 2026-09-26: **every club of every new league had the same manager, "Jorge Jesus".** A club
  names its manager in the first four bytes of its `Team.bin` record (Arsenal's is Mikel
  Arteta's coach id). `mkworld.py` gave each new club a fresh id there but wrote no coach for
  it, and the game fills a missing coach with a copy of its first one. `mkworld.py` now writes
  `Coach.bin` too, one placeholder manager per new club; `tools/mkcoaches.py` does the same for
  a world built before. Checked in Edit > Managers and on an exhibition's pre-match screen.
  Not yet followed through a Master League season.
- 2026-09-26 (GitHub issue #8): **clubs of new leagues turned up in the Copa Libertadores.**
  When a Master League is created the game gives every club a "slot" by a hard-coded remap
  (`0x141263b40`): slots 26, 27, 28, 67 and 74 become 73, 71 becomes 69, and 69, 73 and 75
  are the "other clubs" pools the Libertadores and the Club World Cup are filled from. A
  league on rulebook id 11 keeps the exe's row on slot 28, so all its clubs went into the
  Latin American pool. `fl26clubs.lua` now sets the switch for slots 28, 71 and 74 to "keep
  your own slot", and `fl26clubs.dll` leaves new leagues' clubs out of pool slots 69/73/75 for
  that step. Checked on a new career: none of our clubs on 69/70/73/75 (before: 118). The slot
  is stored in the save when the career is created, so **only careers started after the
  update** get it.
- 2026-09-25: the 25th league of a default world sat on rulebook id **145**, which is the
  shipped J2 League's id, and the shipped **J1 League relegates into 145**. `mkworld.py` now
  puts that league on **190**; `fl26caps.lua`, `fl26joindll.lua`, `fl26comptab.lua`,
  `fl26chain.lua` and `fl26swiss.dll` know 190 and still know 145, so a world built before
  keeps working. In our own runs J1 never actually sent a club into 145, at New Year or at
  the July rollover, but the link is there, so the league was moved rather than trusted.
  Verified on a new world: league 190 enters the season with all its clubs and every round
  dated.
- 2026-11-11 (B427, 0.3.0 beta 3, FL 2027): a Kick Off between two clubs of a league whose
  competition id is past 255 wore **another league's sleeve badge and scoreboard** (a Serbian
  third-tier league showed the J.League's): SmokePatch's `CommonLib.lua` reads the id as one
  byte. `fl26slotnames.lua` now sets CommonLib's lists after every read of
  `CompetitionEntry.bin`. Measured on the GigaPack's built world by `test_kickoff_wide.py`
  (137 mixed lists before, none after).
- 2026-09-25 (GitHub issue #2): `fl26slotnames.lua` left a **blank heading** on any slot of
  its list that has no league of yours on it. It now falls back to the heading the slot
  always had ("Asia-Oceania", "Classic Teams", ...), so the default list is safe in any
  world. Checked in game both ways: our leagues keep their own names, and with a slot
  emptied on purpose its heading reads "Asia-Oceania" again.

- 2026-09-16: a season loaded from a save died a day after matchday 1 in the AI lineup pass,
  with the game asking for a player that does not exist. The cause was in this patch set: the
  regulation accessor's index bound was raised from 300 to 600 while the base displacement
  next to it kept the shipped layout, so on load 293 regulation records were written 0x21b100
  bytes low — straight over the team array. 69 of 1483 clubs came back with 233 broken squad
  entries; 147 pointed at an empty record and 86 silently at the wrong player. The game counts
  a broken entry as an available player and then cannot place it. The coach branch of the same
  function had the identical gap. Both fixed (2,688 → 2,690 patches), and the generator now
  refuses to emit a set while any moved offset is left unpatched and unexplained. Verified by
  loading the same save and checking every squad entry against the live player table: 0 broken
  in all 1473 clubs, and the season then played past the day it used to die on.
  **Save files were never damaged** — only the memory the load filled — so an old save loads
  clean with the new module.
- 2026-09-15: after a load, the manager's name was blank, the standings panel empty, and the
  season crashed within minutes. Cause: the load path wrote the coach table and the rulebook
  table into the wrong place (the club table's growth was added twice). Fixed in the
  generator; verified by comparing the tables byte for byte before saving and after loading,
  three loads in a row.
- 2026-09-15: a saved season lost every club past the shipped count. Cause: the game
  serialises from a second copy of the tables that had kept the shipped sizes. Fixed by
  growing that copy too (`mlcopy` in the set name).
