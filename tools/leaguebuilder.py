r"""python leaguebuilder.py plan  <recipe.json> [--base <pesdb dir>]
   python leaguebuilder.py build <recipe.json> [--base <pesdb dir>] [--game <dir>] [--replace]
   python leaguebuilder.py on    <world name> [--game <dir>]
   python leaguebuilder.py check [--game <dir>]

The league builder's core: one recipe in, one finished world out. The window (stage C,
docs/developers/mod-studio.md) calls these same functions; this command line is for tests.

A recipe says what a person would say -- which country, how many clubs, how often they meet,
which league sits above -- and nothing about ids:

    { "world": "_FL26BiH",
      "leagues": [
        { "name": "Premijer Liga BiH", "country": "Bosnia and Herzegovina",
          "clubs": 12, "legs": 3,
          "club_names": ["FK Sarajevo", "Zeljeznicar", ...] },
        { "name": "Prva Liga FBiH", "country": "Bosnia and Herzegovina",
          "clubs": 16, "legs": 2, "above": "Premijer Liga BiH", "exchange": 2 },
        { "name": "Split League", "country": "Bosnia and Herzegovina", "clubs": 12,
          "split": { "legs": 2, "groups": [6, 6], "group_legs": 2 } }
      ],
      "uecl": true }

  country     a Country.bin name (flag, Competition Info name, the region's country)
  flag        optional picture of the country's flag; replaces the game's own flag of that
              country (Select Team, nationality) while the world is on
  clubs       10..32 (CLUBS_MAX); 10..28 have played whole seasons, 29..32 meet once
  legs        how many times each pair meets, 1..4, the rounds at most ROUNDS_MAX (54)
  above       a league of this recipe (by name) or a shipped regulation id (e.g. 81, Ligue 2);
              the league becomes the division below it, in its region, promotion both ways
  exchange    clubs going up and down between the two (default 3)
              Groups (GitHub #98): leagues with the same "above" are groups of one division --
              three Serie C groups under Serie B (81/82 or a league of the recipe), two
              Regionalliga groups under a 3. Liga. A group's exchange is the clubs it sends up;
              the league above sends their sum down, shared out so every group keeps its size.
              Groups under groups too: nine Serie D groups, each "above" one of the three Serie
              C groups, are one division under that one -- each promotes into its own league
              above when there is room, and the Serie C groups send their relegated down
              between them (group_sets). fl26chain.dll moves the whole set at once (the world
              file's gset lines). Not with split, Apertura/Clausura or cup_join in the set; a
              February-December set is fine in FL 2027 when all of it plays that season (B404:
              the Primera Nacional's two zones under the Liga Profesional); FL26 refuses it
  relegate    optional, a league of the recipe with groups below it, when it is one of several
              leagues of a division above groups: how many it sends down (default: the groups'
              promoted shared out evenly between the leagues above)
  playoff     optional, on a league with a league above it: a play-off for one place up, a
              knockout (fl26swiss.dll fills it after the last round, fl26chain.dll moves the
              winner): {"places": [3, 6]} -- the 3rd to 6th of this league play for the
              place the counts give to its exchange-th club (the EFL's), "with": ["<group>",
              ...] adds the same places of other groups of the division (group winners
              playing off); {"tie": true} -- the league above's place exchange-from-the-bottom v
              this league's exchange-th, the winner in the league above (the Bundesliga's 16th v
              the 2. Bundesliga's 3rd). 2, 4, 8, 16 or 32 clubs; "playoff_name", "playoff_logo".
              In a February-December season (FL 2027 only) it is played in December, before
              New Year
  split       Scottish style: a regular phase, then top/bottom groups that keep their points
              (tools/mksplit.py); "groups" are club counts adding up to "clubs"
  apertura    optional, true or {"playoff": 8}: the season is two tournaments, Apertura
              (August to December) and Clausura (January to May), each club meeting every
              other once in each, both starting from zero points; the whole season's table
              stays for promotion and relegation. "playoff" 8 or 4 (default 8, 0 = none): the
              first clubs of each tournament then play a knockout, two legs a round and a
              one-match final (fl26swiss.dll fills it from that tournament's table the day
              after its last round; "playoff_logo" is the picture of both playoffs). Built as a split (mksplit, one group of all the clubs, the
              world file's carry=0); "legs" 2: each tournament twice round (Costa Rica,
              Guatemala). 46 dates a season at most (2 x legs x rounds). Not with "split".
              groups of four (1st, 4th, 5th, 8th and 2nd, 3rd, 6th, 7th of the tournament), once
              against each other at home and away over six dates, and the two group winners meet
              in a one-match final that is a competition of its own, with its own title in the
              Palmares (its id is one the game creates at the season's start, CREATION_IDS).
              "names": {"playoff_apertura", "playoff_clausura", "final_apertura",
              "final_clausura": a name}, "logos": the same keys, a picture each -- either may
              leave any out (the default names are "<league> Apertura Playoffs" and "<league>
              Apertura Final"; a play-off's picture defaults to "playoff_logo"). The finals' keys
              are for "groups" only.
              "grand_final": false (the default), true or "two_legs", or "single": with "groups",
              the Apertura's and the Clausura's final winners meet after the Clausura's final, two
              legs or one match; its winner is the league's champion (the title carries the
              league's name, the super cup and fl26swiss.dll's champion are its), and a club that
              won both finals is champion with no match. Its name and logo: "names"/"logos"
              "grand_final" (default "<league> Grand Final")
  ceremony    optional, true: the league's finals end in the game's trophy ceremony -- its national
              cup and super cup, its play-offs' finals and its grand final ("apertura" with
              "groups"; a two-legged one after its second leg). fl26swiss.dll answers the game's
              "which tournament is this" for them with a final tournament of the base game no
              world uses (CEREMONY_TOURNAMENT, 30: the shipped Copa Sudamericana's final): the
              world file's `tmap` lines. Not for a league with none of those. Since 0.5.1 every
              final of the world gets its ceremony with or without it (tmap_lines); the key still
              puts the league's finals first and gives its super cup 30 too
  cinematics  optional, {"cup", "super_cup", "final_apertura", "final_clausura", "grand_final": a
              folder of SiderAddons\content\cinematics ("LIB", "UEFA Champions League F")}: the
              entrance, scenes and ceremony of that final come from that folder (the cup's final
              match; every match of the others, each a final). sider\fl26cine.lua reads the world
              file's `cine` lines; Install the modules puts it before common\cinematics.lua
  season      optional, a top division of a new country only: "calendar" plays the country's
              season February to December, like Brazil, Japan or Saudi Arabia, promotion and
              relegation at New Year; the default, "august", plays August to May. It is the
              region's (the country's) season type, so every division below it follows it: the
              world file's `season <region> 1` line (fl26join.dll gives the region its type,
              fl26joindll/fl26swiss treat its leagues as calendar-year ones). Not with a split or
              a league cup anywhere in the country: their dates are European ones. With
              "apertura" (playoffs of groups and a grand final; one such league in a world, as
              fl26swiss.dll runs the Liga FUTVE's) the top division plays the Apertura from February
              to May and the Clausura from late July to October, each with its play-off and final,
              the grand final in December, the cup's rounds on Wednesdays through the year and the
              super cup on 28 January, before the transfer deadline (cal_layout: clear of
              the transfer deadline (day 30), the national teams' windows,
              the Libertadores and the Club World Cup, CAL_GAP days from them and CAL_SPACE from
              each other)
  places_order  optional, "table" (the default) or "finals": the league's continental places
              ("europe") go in the order the real Liga FUTVE gives them -- 1 the champion (the grand
              final's winner), 2 the best of the table besides it and the runner-up, 3 the runner-up,
              4 the next of the table, 5 and 6 the Apertura's and the Clausura's final losers, 7 and
              8 the next two of the table -- not the table's (fl26swiss.dll, the world file's
              `contorder <reg> finals`). The January-December Apertura/Clausura league with the
              modern CONMEBOL competitions ("conmebol": "modern") only
  first_season_abroad  optional, true (the default) or false: false, the league sends nobody abroad
              in a new career's first season (it has no final table yet, as the real Liga FUTVE's
              first year): its Libertadores places stay with the pool, its cup entries send nobody
              and its pre-round slots go to the next clubs of the round's other leagues, the first
              with no continental place (fl26swiss.dll, the world file's `firstabroad <reg> 0`).
              The January-December Apertura/Clausura league only
  calendar_days  optional, with "season": "calendar" and "apertura": the days of any of its
              pieces by hand, {"apertura": [day, ...], "clausura", "groups_apertura" (6),
              "final_apertura" (1), "groups_clausura", "final_clausura", "grand_final" (1 or 2),
              "cup" (7), "supercup" (1)} -- days of the year, 0 = 1 January, in order; the rest is
              laid around them
  club_names  optional; missing names become "<league> 01", "<league> 02", ...
  game_clubs  optional, clubs the game already has in places of the league:
              [{"at": place (from 0), "id": team id, "swap": ...}, ...]. The club keeps its
              name, crest, kits, manager and players, and plays in this league only. One that
              plays anywhere in the game (a league, a cup, a continental competition) needs
              "swap", the club that takes all its places there: a team id of a club of the game
              in no competition at all, or {"name": ...} for a new club (placeholder squad, a
              numbered badge). So no competition of the game changes its number of clubs --
              the shipped leagues' dates and shapes follow that number. "keep": true and the
              club keeps its places in the continental competitions (CONTINENTAL_CIDS): a
              swap then takes only the rest, and a club the continent is all it plays needs
              none (#84). National teams, the
              special teams and squads under MIN_GAME_SQUAD are refused (game_club_checks).
              The world's nopool line keeps them out of the Master League's other-clubs
              groups (fl26clubs.dll)
  club_ids    optional, the team id of each club ("" or null = the next free one): an id a kit,
              crest or face pack was made for; above the game's clubs, at most CLUB_ID_MAX
  europe      optional European places: [[position, competition], ...], competition 0 Champions
              League, 10 its play-off in August (the winners go on, the losers to the Europa
              League), 1 Europa League, 11 its play-off (the winners go on, the losers to the
              Conference League), 2 Conference League, 12 its play-off (the losers are out),
              3 Libertadores, 4 its qualifying round, 5 AFC Champions League, or one of the cups the game has not got: 6 CAF
              Champions League, 7 CAF Confederation Cup, 8 AFC Champions League Two, 9 Copa
              Sudamericana, 13 CONCACAF Champions Cup, 14 OFC Champions League, 15 AFC Challenge League
              (fl26world.COMPETITIONS); each position once, and only the league's own
              (1..clubs), or 0 (CUP_WINNER) for the winner of the league's national cup ("cup"
              below; for game_europe the country's cup in the game), its place going down the
              league when the winner already has one or there is none yet -- for 6..14 too since
              0.2.0 (#95). 0..5 and 10..12 are written as uefa lines of the world file, after the shipped
              leagues' places (fl26world.uefa_places); 6..9, 14..15 build that cup (see ccup_plan).
              Target 13 requests the modern 27-team CONCACAF engine; Build needs runtime
              contract v1 and optional FL27 Caribbean Cup (docs/developers/fork/concacaf.md).
  concacaf    optional recipe-level object: modules {leagues_cup, central_american_cup,
              caribbean_cup: bool}, all false by default; sources {domestic role: [reg ids
              or new league names]}. Enabled regional modules cannot build until result
              providers exist. Leagues Cup requires MLS and Liga MX; no format selector
  europe_pre  optional, FL 2027: which of the "europe" places of a cup 6, 7, 8, 14 or 15 enter it
              through a preliminary round of one match: [[position, competition], ...] or
              [[position, competition, seed], ...] (seed 1 = the strongest; without it the order of
              the leagues). The cup's other places are direct; the winners of the ties take the
              places left (ccup_pre_plan). A place not in "europe" is ignored
  cup         optional, a top division of a new country only: true gives the country a national
              cup (a knockout copied from a shipped one, see NATIONAL_CUPS). The game fills a
              domestic cup with the region's first league and the league below it, and a cup's
              round dates come from the cup it was copied from, so the copy is picked by that
              count: a shipped cup of exactly that size, else the English one, which dates any
              field up to NATIONAL_CUP_MAX (national_cup); past that the cup keeps the top
              division's clubs only (fl26chain, cup= on the second division's line).
              "cup_name" names it (default "<league> Cup"), "cup_logo" is its picture
  supercup    optional, with cup: true also a super cup, the league's champion v the cup's winner
              in one match before the season (copied from SUPER_CUP_LIKE); "supercup_name",
              "supercup_logo"
  exhibition  optional, true: the league is for Kick Off and exhibition matches only -- its clubs
              are in the Select Team list under it, but it never enters a Master League season
              (a historical league, a league of legends ...). It stands alone: no division above
              or below it, no European places, no cups. Its regulation id is one the season
              builder does not take in at creation (CREATION_IDS), and fl26joindll leaves it out
  select_team optional, "europe", "latam", "africa" or "other": the league takes the Select Team
              place of the game's Other European Leagues / Other Latin American Teams / Other
              Clubs (Africa) / Other group (fl26world.POOL_PICK), whatever the league order; the
              group's own clubs are then not in Select Team (#73). Without it Build gives those
              places out last (vmican 02.11.: a South American world has no use for the Other
              Latin American Teams)
  others      optional, "europe", "latam", "asia", "africa" or "classic": no league at all -- the
              clubs (1..OTHERS_MAX) go in the game's Other European / Latin American / Asia-
              Oceania / Africa teams, or Classic Teams, where the game files its own clubs that
              play in no league. Names, crests, kits, managers and players as in a league; no
              division, season, cups or European places. The "league" is only the recipe's way
              of holding them (pl["others"] after plan(), never pl["leagues"])
  real_calendar  optional (0.2.0): the league's own season dates, {"first": "07-25", "last":
              "05-23", "break": ["12-21", "01-22"] or null, "days": "sat sun", "also": "fri"}
              (month-day, weekday names), or false for the old calendar; without it the
              country's real calendar (tools/realcal.py COUNTRY, by tier), else its
              confederation's. fl26swiss.dll dates the rounds from it (the world's rcal line)
  league_cup  optional, a top division of a new country only: true gives the country a league
              cup (0.2.0, league_ko_cup): the top division and the one below it, as many clubs
              as the bracket screen draws up to 44 (BRACKET_SIZES), one match a round on a copy
              of the FA Cup's shape (LEAGUE_KO_LIKE) -- byes where the field is not a power of
              two go to the top division, every tie drawn at random (cupdraw byes) -- played
              late August to mid-March on the Carabao Cup's weeks (LEAGUE_KO_DAYS; a
              calendar-year league's September to December), the semi-final and the final
              one match too. fl26swiss.dll fills and dates it (the ccup line's
              options, like= and draw=); "league_cup_name", "league_cup_logo".
              "league_cup_days" (FL 2027 only): its own six dates, ["MM-DD", ...] for the first,
              second and third round, the quarter-final, semi-final and final (cup_days)
  trophy      optional, FL 2027 only, a division below the top one (not February-December): a
              third cup like the EFL Trophy, the FA Trophy or the Copa RFEF -- the league cup's
              single-match knockout of this division and the one below it, up to 44 clubs, on
              TROPHY_DAYS (October to an April final) or "trophy_days"; "trophy_name" (default
              "<league> Trophy"), "trophy_logo". Two divisions in a row cannot both have one
  cup_join    optional, a third division: its first clubs join the country's national cup. Under
              the game's second division, the game's cup (B228, cup_join_field); FL 2027 also
              under a second division of the recipe, the new country's own cup of the two
              divisions above it (own_join_field: a field the bracket screen draws, at most 44)
  club_order  optional, FL 2027 only: the league's clubs in Select Team (and Edit) in this order, a
              list of places (from 0, as game_clubs' "at"); a place it leaves out comes after
              them, A-Z. Without it every league of ours lists its clubs A-Z (club_order(), the
              entry order the game lists them by). Only the entries' order changes, never an id
  preseason_cups  (the recipe, not a league) [{"name": ..., "clubs": [...]}]: a knockout of
              4 or 8 invited clubs in July, before the season (PRESEASON_DAYS), paired in the
              order given (first v second ...). A club is "<league>/<k>" (the k-th club of a
              league of the recipe, from 0) or a club id of the game; at least one from a
              league of the recipe (the cup is hosted by its country). A club of the game must
              play in a league that season, or the cup is not filled. "logo": its picture.
              A cup without a picture gets an emblem drawn from its name (mkemblems.py)
  formation   optional, the league's clubs' formation: a label of formations(base) ("4-2-3-1",
              "4-1-2-3 (<club name>)" ...) or the id of a club of the game; the clubs get a copy
              of that club's tactics (mktactics.py) and their best eleven follows its places.
              "club_formations" gives single clubs another one ("" = the league's). Without
              either Build picks the formation the club's squad fits best (0.2.4,
              lbplayers.pick_formation); a club whose squad order the recipe sets keeps the
              engine's fixed 4-2-3-1 (lbplayers.LINEUP)
  club_coaches  optional, the manager of each club by place ("" = a name made up, mkcoaches.py);
              "club_coach_countries" his nationality by place: a Country.bin id or a country's
              name (country_ids); "" = the club's country, as without the list
  game_seasons  (the recipe, not a league) EXPERIMENTAL, a list of the game's countries that play
              February to December -- Brazil, Chile, China, Japan, Saudi Arabia -- to play
              August to May instead (GAME_SEASONS): `season <region> 0`, the leagues dated on
              the European calendar and the cups as an August-May cup of their shape. A
              division of ours below one of them plays August to May with it. The older
              saudi_august: true is ["Saudi Arabia"]
  uecl        (the recipe, not a league) true, the default: the world gets the Conference
              League, cloned from the reshaped Europa League (mkuecl.py: competition 174,
              regulations 186/187, group 1210), and its play-off (mkeuropo.py: 189), the ids
              fl26swiss.dll and the fixture dates know. false: no Conference League. Either
              way the Champions League and Europa League league phase is reshaped to one group
              of 36 (mkreshape.py) and the Europa League gets its play-off (188): fl26swiss.dll
              runs regulations 1027/1029 as that league phase in every world, and on the game's
              own groups of four it would put 36 clubs into group A (issue #33).
              "uecl_logo" is the Conference League's picture; without one it gets a drawn
              UECL emblem (the game has none for 174, issue #36). "uecl_name" is its name in
              the game; without one, "UEFA Conference League"
  europe_first (the recipe, not a league) the clubs of the European league phases in a new
              career's first season, picked by hand (Mod Studio: First-season European clubs):
              {"ucl": [...], "uel": [...], "uecl": [...]}, a club "<league>/<k>" or a club id of
              the game, as preseason_cups. Each list goes in first, the automatic choice fills
              the rest; from the second season the places decide again. fl26swiss.dll, the world
              file's `first <0|1|2> <team id> ...` lines
  game_europe (the recipe, not a league) the continental places of leagues of the game, in place of
              the shipped ones: {"<regulation id of a top division of the game>": [[position,
              competition], ...]}, competitions as europe above plus, with "conmebol" below, the
              modern CONMEBOL ones: 16 Libertadores phase 1, 17 phase 2 and 19 Sudamericana first
              stage (18, phase 3, is filled by the eight phase-2 winners, never by a league).
              Colombia (Liga BetPlay DIMAYOR) and the MLS are seasons of two tournaments with a
              table each: a place given to the first tournament (168, 166) goes by its table, one
              given to the season as a whole (119, 51: game_season_totals) by both tables added
              together, counted when the last one ends -- the world file's `seasonsum <total>
              parts=<half>,<half>` line (fl26swiss ssum_keep); not both
  conmebol    (the recipe, not a league) "modern": the modern CONMEBOL competitions (PR #146,
              vmardonesdev): Libertadores qualifying in three phases, a Copa Sudamericana of 32
              group clubs with a first stage and a play-off, and the Recopa Sudamericana. Mod
              Studio: Cups > Continental > CONMEBOL. Places in phase 1,
              phase 2 or the Sudamericana's first stage, or conmebol_associations, also mean it.
              Left out, a world keeps the classic Libertadores (its places 3 and 4) and Copa
              Sudamericana (9) exactly as worlds before 0.2.5 had them, even with such places.
              With it the game's South American leagues lose their shipped Libertadores places
              unless game_europe gives them their own, and Build wants the whole field: 26
              Libertadores group places, 13 phase 2, 6 phase 1, 12 Sudamericana group places and
              32 first stage, spread over the South American leagues however you like
  conmebol_days (the recipe, not a league) with "conmebol": "modern", the days of any of its
              rounds by hand, {piece: [day, ...]}: "libertadores_1" (phase 1, two legs, days 3-13,
              default 6 13), "libertadores_2" (phase 2, two legs, 15-33, default 18 25),
              "sudamericana_first" (the first stage, one match, 37-48, default 40),
              "sudamericana_playoff" (the play-off after the groups, two legs, 141-199, default 146
              153). A January-December Apertura/Clausura league is laid clear of these days; one of
              them within CAL_GAP of a day of such a league (its days by hand) is a note of the Build
  sudamericana_calendar (the recipe, not a league) the classic Copa Sudamericana (without
              "conmebol") plays February to December on the Libertadores' days, filled in February
              from the same tables as the Libertadores (other places of them) -- since 07.11.2026
              without the key too; false puts it back on August to May
  conmebol_associations (the recipe, not a league) dynamic places for a CONMEBOL association,
              still in the normal two-field schema: {"Bolivia": [[1,3],[2,3],[3,17],[4,16],
              [5,19],...]}. The first number is an association rank, never a team id. If this world
              has that country's top division, the ranks resolve through its table; otherwise
              fl26swiss ranks the country's real Other Latin American clubs at runtime. Missing
              ranks stay unresolved and never take another association's berth
  uefa_rank   (the recipe, not a league) the UEFA key's ranking (tools/uefakey.py, Mod Studio's
              UEFA ranking dialog): ["g<regulation of the game>" or a new league's name, ...],
              strongest first. Applying it writes "europe", "game_europe" and "uefa_seed";
              Build reads only those, so places changed by hand afterwards stand
  uefa_seed   (the recipe, not a league) [[league, position, competition], ...] in the order
              fl26swiss hands the places out (the key's: tier by tier, then by rank), league as in
              uefa_rank: a competition's qualifying places go to its rounds in list order, the
              strongest to the round nearest the league phase. Places not in it come after
  game_cups   (the recipe, not a league) cups for countries of the game: [{"league": <the
              regulation id of a top division of the game>, "league_cup": true, "super_cup":
              false, "name", "logo", "super_name", "super_logo"}, ...]. A league cup is the one a
              new top division gets (league_cup above): 16 clubs of that league and the one
              below it, by position, the rest through a pre-round; fl26swiss fills and dates it. A super cup -- the champion v
              the cup winner, one match -- only where the game has none (Brazil, Chile, Scotland,
              Greece, the USA): the same two-club copy of SUPER_CUP_LIKE a new league's super
              cup is (game_super_cups), which the game fills itself; dated as SUPER_CUP_LIKE
              (July), in a February-December country at the end of January after the season
              (CALENDAR_SUPER_DATE_LIKE), where the world file's gsuper line puts it into the
              New Year season (fl26joindll) and has the champion and the cup winner of the
              season just ended fill it (fl26swiss). 0.2.3 built it on the FA Cup's row, and
              the game filled that with every club of the country (Vicentico 13.10.)
  edits.competitions  (the recipe) new names and emblems for the game's competitions that are
              not leagues -- cups, super cups, the Champions League, the Libertadores ...:
              {"<competition id>": {"name": ..., "logo": ...}}; every regulation of that
              competition (stages, groups) takes the name. game_competitions() lists them
  ccup_names, ccup_logos  (the recipe) names and pictures of the continental cups the world
              builds: {"6": "CAF Champions League", "7", "8", "9", "0" (the CAF Super Cup)}
  caf_super_cup  (the recipe, not a league) true, the default: a world that builds both the CAF
              Champions League and the Confederation Cup also gets the CAF Super Cup, one match
              of the two winners in late July (CAF_SUPER_DAYS), a two-club knockout whose
              entries are the cups' winners (<knockout>:0, fl26swiss.dll). Nobody has won
              either cup in a new career's first season, so it is first played in the second.
              false: none. "caf_super_cup_logo" is its picture
  samerica_super_cup  (the recipe, not a league) true, the default: a world that builds
              the modern Copa Sudamericana also gets the Recopa Sudamericana, one match in late
              February between the previous Libertadores and Sudamericana winners. Both winners
              are retained at the calendar-year rollover by fl26swiss.dll. A new career has no
              previous-season winners, so its first Recopa is normally left unplayed; optional
              "samerica_super_cup_first": [libertadores_team_id, sudamericana_team_id] supplies
              those two clubs without hard-coding them in the builder. false: no Recopa.
              "samerica_super_cup_logo" is its picture
  make_kits   (the recipe) false: no kit is made. Otherwise, with Kit Server installed, every new
              club without a Kit Server folder of its own gets a kit made when the world is switched
              on (lbservers, kitmaker): home, away, third and goalkeeper in its shirt colours
              (club_kits / club_away_kits, NewLife's), or its crest's, with its crest on the chest;
              a club with neither (a numbered badge) in colours picked by its name, no crest, made
              at a Build. Patterns from kitpatterns' library (100+), the kits clearly apart in
              colour, the same for the same club at every Build.
  replaced_kits  (the recipe) false: a club of the game whose place the world gave another club
              (NewLife's "Bring the game's leagues to this season") gets no kit made in the new
              club's colours; the game's kit, or a kit pack's line for its id, stays (B176).
  pack_faces  (the recipe) false: the world's new players get no face of the regen face pack (no
              newfaces lines), so the look the game gives them, or one set in the game's Edit mode,
              stays (Jabo9, 11.10.: Edit-mode looks covered by pack faces in Master League).
  editable_kits  (the recipe) true: the new clubs get no kit lent from a club of the game. A lent
              kit is a licensed one (<key>_1st_realUni.bin) and Edit mode refuses it ("You cannot
              edit this strip"). Instead each club gets plain 1st/2nd/GK definitions of its own
              (mkkits --plain: the 96-byte kind unlicensed clubs carry), which Edit > Teams >
              Strip edits like any unlicensed club's, Paste Image included. Before 0.2.0 it got
              none and wore team 0's fallback, where Paste Image did not stick (#112). Default
              false: lent kits

What plan() decides, so that nothing is left to a person to get wrong:

  regulation ids   mkworld's free list, taking ids that have a Select Team slot
                   (fl26world.DEFAULT_SLOT) -- 11, 49, 60, 61, ... -- first, then the three
                   without one (fl26world.NO_SLOT_IDS: those leagues play, but are not in the
                   Select Team list), the league band 320..499 and, when the game's caps set
                   dates it (TOP_BAND), the top band 920..1022; never one of BAD_REG
  competition ids  from 130 up, the range FL's own added leagues use, never 174 (the
                   Conference League's)
  team ids         a league's "club_ids" where it gives one; every other club counts up from
                   the last shipped one, at most CLUB_ID_MAX
  regions         a league with "above" takes its parent's; a new country gets the next
                   region from 29 up that nothing uses (sider/fl26reg128.lua reads 29..127,
                   an FL 2027 caps set with the regions step 29..255: use_regions)
  tier             1, or the parent's plus one
  split phases     mksplit's ids from 191 up (the range split seasons were tested on)

build() writes the world folder: Team/Coach/Competition* tables (mkleague.add_league, as
mkworld does), squads (mkplayers.py), splits (mksplit.py), the Conference League (above), and
fl26world.txt in the folder -- the world file every module reads, with the uefa lines of the
leagues' European places. on() makes it the live world: the one active _FL26
cpk.root in sider.ini (siderroot.py) and the world file copied to modules\. check() reads
sider.log after a start and says, module by module, whether the world file was taken.
"""
import importlib
import bigjson
import newlife_catalog as Catalog
import newlife_runtime as NewLifeRuntime
import contextlib, copy, glob, io, json, os, re, shutil, struct, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pesdb
import mkleague as M
import mkworld as W
import mkcoaches
import mkuecl
import concacaf
import fl26world
import siderdir
import flpaths
import worldgame
import membership

GAME = os.environ.get("FL26_DIR", r"C:\Football Life 2026")
R_ABOVE = 0x04
LEGS_SHIFT, LEGS_MASK = 12, 7
# 26 and 28 clubs meeting twice (50 and 54 rounds) played every round once fl26swiss adds dates
# (more_dates); with 30 (58 rounds) the game left the 55th round off the calendar (L30 test,
# 25.10.). So a league plays ROUNDS_MAX rounds at most, the most a played league had, and that is
# what holds the size, not the clubs: 29 to 32 clubs meet once (29 to 31 rounds). 32 is the end of
# it: a round of the game's fixture record holds 16 matches (the scheduler at 0x1413509d0 clamps
# to 0x10, the emitter at 0x1413f4430 drops the 17th; the record's stride is 0x208), and the
# regulation keeps 58 round slots (addRoundIndex 0x1414c9db0, cmp 0x3a) right before its club
# list at +0x170. 33 clubs and more would need both made bigger in the exe (docs/research/limits.md).
CLUBS_MIN, CLUBS_MAX, LEGS_MAX = 10, 32, 4
# FL 2027 (use_game) takes leagues of 8 too (mato 07.11.2026: Turkmenistan's Ýokary Liga is eight
# clubs meeting four times, 28 rounds); FL26 keeps 10 (bug fixes only there)
CLUBS_MIN_FL26, CLUBS_MIN_FL27 = 10, 8
# the zones a regional pyramid moves clubs between ("mover": "regional", fl26join) may be smaller: the Argentine
# Regional's zones of 2 to 4 clubs (23.11.2026, played whole through 2026-2028 in FL 2027); split again in even
# parts every New Year (the world file's rzones line)
CLUBS_MIN_ZONE = 2
ROUNDS_MAX = 54
# "others": the game's groups of clubs in no league, by the nibble at T_POOL of a club's record
# (Team.bin: 1 Classic Teams, 2 Other European, 3 Other Asia-Oceania, 6 Other Latin American,
# 7 Other Africa; 5 holds the three "ML Default" clubs). The Discord request of 2026-10-06:
# one club, BATE Borisov, without a league around it.
OTHERS = {"europe": 2, "latam": 6, "asia": 3, "africa": 7, "classic": 1}
OTHERS_MAX = 24                          # clubs in one such group of the recipe
OTHERS_NAMES = {2: "Other European", 6: "Other Latin American", 3: "Other Asia-Oceania",
                7: "Other Africa", 1: "Classic Teams"}
REGION_FIRST, REGION_LAST = 29, M.REGION_MAX
CID_FROM = int(os.environ.get("FL26_CID_FROM") or 130)   # research: FL26_CID_FROM=300 with FL26_CIDWIDE=1
                                         # builds a probe world whose ids all sit past 255 (cidwide)
SQUAD, PLAYER_CAP = 30, 61905            # a new club's squad, and the player records of the lim2400 layout
SQUAD_BASE, SQUAD_MAX = 30, 35           # World options > Players per new club (mato 27.10.: up to 35, not 40 --
                                         # 40 is the game's own wall for one club and leaves no room to sign anyone)
SQUAD_FIT = 22                           # only a world with more new clubs than 30 each leave room for takes
                                         # fewer, down to this (0.2.2/0.2.3 gave every world 22: not agreed, 14.10.2026)
TEAM_CAP = 2400                          # clubs in all, shipped ones included (1536 up to 0.2.1)
# the two above for the caps set each game gets (shipped_source): FL26 0.3.0's, FL 2027's limits set.
# A Master League names a player by a key whose index into the player array is a word, and
# 0xfffd-0xffff are taken (0x1414bc9a0, 0x1414bca10: `movzx eax, dx`), so a career reaches 65533
# players at most whatever the set reserves. That is the key's format, read off the code, not a
# crash: the crashes of 2026-11-05 at 0x141333485 (87143 players at a new ML, 64873 in the first
# season) were lower-tail operands tailscan.py dropped, see its reject()
PLAYER_KEY_MAX = 65533
GAME_CAPS = {"fl26": (2400, 61905), "fl27": (4800, min(123825, PLAYER_KEY_MAX))}


def installed_caps(game, installing=False):
    """(teams, players) of the caps set installed in this game folder, read off the `Caps:` line
    of its modules/fl26caps.lua (patchset.py writes it, from the limits sets of 06.11.2026 on), or
    None when there is no such line (an older set, or nothing installed). players is what a
    career can hold: past PLAYER_KEY_MAX only with the player step of fl26match.lua on
    (`local PLAYERS = true`, the lift16f port: a key whose index word is 0xffff found by its id)
    and the set's pk32 fixes in; else PLAYER_KEY_MAX at most.
    installing: Build and install puts the pack's set in before it builds (B613, rig kb8 G4
    10.12.2026: "4504 new clubs, but the game has room for 1751 more" on a game without our
    modules), so the pack's fl26caps.lua and fl26match.lua count (the game's when there is no pack)"""
    if not game:
        return None
    caps_lua = os.path.join(siderdir.find(game), "modules", "fl26caps.lua")
    match_lua = os.path.join(os.path.dirname(caps_lua), "fl26match.lua")
    if installing:
        try:
            pack = os.path.join(pack_dir(), "modules")
            caps_lua = shipped_source(pack, "fl26caps.lua", game)
            match_lua = shipped_source(pack, "fl26match.lua", game)
        except (BuildError, OSError):
            pass
    try:
        with open(caps_lua, encoding="utf-8", errors="replace") as f:
            head = f.read(4096)
    except OSError:
        return None
    m = re.search(r"^Caps:\s*(.+)$", head, re.M)
    if not m:
        return None
    caps = dict(kv.split("=", 1) for kv in m.group(1).split() if "=" in kv)
    try:
        teams, players, pk32 = int(caps["teams"]), int(caps["players"]), caps.get("pk32") == "1"
    except (KeyError, ValueError):
        return None
    if players > PLAYER_KEY_MAX and not (pk32 and dll_players_on(match_lua)):
        players = PLAYER_KEY_MAX
    return teams, players


def dll_players_on(match_lua):
    """the fl26match.lua at `match_lua` (a modules folder's) has its player step on (`local PLAYERS = true`)"""
    try:
        with open(match_lua, encoding="utf-8", errors="replace") as f:
            return re.search(r"^local PLAYERS\s*=\s*true\b", f.read(), re.M) is not None
    except OSError:
        return False


# The game the plan and the Build are for is FL 2027 (use_game). New things are FL 2027's only
# (mato 06.11.: FL26 gets bug fixes, FL27 the new features): a recipe key of one is refused for
# FL26 (fl27_only) and Mod Studio greys its box there. Tests set it by hand.
FL27 = False


def fl27_only(name, what):
    """BuildError unless the game is FL 2027 (FL27): `what` of league `name` is new in FL 2027"""
    if not FL27:
        raise BuildError("%s: %s is for FL 2027 only -- FL26 keeps its cups as they are" % (name, what))


def use_game(game):
    """TEAM_CAP and PLAYER_CAP of the caps set Install modules puts in this game folder: the
    installed set's own (installed_caps), else the one each game gets (GAME_CAPS)"""
    global TEAM_CAP, PLAYER_CAP, FL27, CLUBS_MIN
    FL27 = bool(game) and is_fl27(game)
    CLUBS_MIN = CLUBS_MIN_FL27 if FL27 else CLUBS_MIN_FL26
    TEAM_CAP, PLAYER_CAP = installed_caps(game) or GAME_CAPS["fl27" if game and is_fl27(game) else "fl26"]
    # and the competition ids: past 255 only when the caps set in the game has the cidwide step
    W.set_cid_wide(bool(game) and cid_wide(game))
    use_top_band(game)
    fl26world.set_slot_count(slot_count(game) if game else fl26world.SLOT_BASE)
    use_regions(game)
    use_calendar(game)                            # B335: FL27 plays Argentina February-December
    import lbplayers
    lbplayers.EXACT = FL27                        # FL27 squads by the game's own rating (lbrating)


CAPS_SET_LINE = re.compile(r"^Set:\s+(\S+)", re.M)


def caps_set(path):
    """the set name a fl26caps lua says it is (patchset.py writes `Set:     <name>` at its top),
    None when the file is missing or not one"""
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            m = CAPS_SET_LINE.search(f.read(4096))
    except OSError:
        return None
    return m.group(1) if m else None


def old_set_careers(game, root):
    """the save folders under `root` (the folder that holds the game's save folder: saves.root())
    whose Master League careers stop loading when Install modules puts this pack's caps set in.
    That is an FL 2027 game that runs FL26's caps set -- the one Mod Studio 0.3.x installed in every
    game (sider/fl26caps.lua; FL 2027's own set, fl26caps.fl27.lua, came with 0.4.0) -- while the
    pack has FL 2027's: the two sets lay a career's save out differently, and the game loads a
    career of the old set without end (magronegro_, 03.12.2026: the calendar walk at 0x1412aab30
    never reaches the save's date). [] when the game is not FL 2027, its set is FL 2027's already,
    none of ours is in, the pack has no FL 2027 set, or no folder holds a career (ML* files): save
    and the save_<world> folders kept aside (modstudio/saves.py)"""
    if not game or not is_fl27(game):
        return []
    try:
        mods = os.path.join(siderdir.find(game), "modules")
    except Exception:
        return []
    have = os.path.join(mods, "fl26caps.lua")
    if not os.path.isfile(have) or ".fl27" in (caps_set(have) or ""):
        return []
    try:
        ships = caps_set(shipped_source(os.path.join(pack_dir(), "modules"), "fl26caps.lua", game))
    except (BuildError, OSError):
        return []
    if ".fl27" not in (ships or ""):
        return []
    out = []
    try:
        names = sorted(os.listdir(root)) if root else []
    except OSError:
        names = []
    for n in names:
        d = os.path.join(root, n)
        if n.lower() != "save" and not n.lower().startswith("save_"):
            continue
        try:
            if os.path.isdir(d) and any(f.upper().startswith("ML") for f in os.listdir(d)):
                out.append(d)
        except OSError:
            pass
    return out


def cid_wide(game, installing=False):
    """the game's caps set reads the competition id's high byte (patchset.py step cidwide,
    tools/cidwide.py): the fl26caps.lua in its Sider modules has it, and so does the copy Install
    modules would put there from the pack, when there is a pack -- a Build installs that one, and
    a world with ids past 255 under a set without the step mixes them with id - 256 * k.
    FL26_CIDWIDE=1 says yes without looking (research builds and tests, like FL26_LOW_CIDS).
    installing: Build and install puts the pack's set in before it builds (B613), so only that one
    counts (the one in the game when there is no pack)"""
    if os.environ.get("FL26_CIDWIDE") == "1":
        return True
    try:
        mods = os.path.join(siderdir.find(game), "modules")
    except Exception:
        return False
    sets = [caps_set(os.path.join(mods, "fl26caps.lua"))]
    try:
        shipped = caps_set(shipped_source(os.path.join(pack_dir(), "modules"), "fl26caps.lua", game))
        sets = [shipped] if installing else sets + [shipped]
    except (BuildError, OSError):
        pass
    return all(s and re.search(r"-cidwide(?=[-.]|$)", s) for s in sets)    # a later step may follow (-regions)


# The top band (fl26world.TOP_BAND, 920..1022): leagues 278..380. On only when the caps set the
# game runs dates those ids -- the date stub of its fl26caps.lua, and of the copy Install modules
# puts there from the pack -- since a league on an id the stub leaves out gets no fixture dates
# and is never scheduled. FL26_TOPBAND=1 says yes without looking (research builds and tests).
TOP_BAND = os.environ.get("FL26_TOPBAND") == "1"
DATE_STUB = re.compile(r'\{va=0x163000000, old="0*", new="([0-9a-f]+)"')


def dates_top_band(path):
    """the fl26caps lua at `path` has the wide date stub (datecave.py) with a league calendar for
    every id of fl26world.TOP_BAND; False when the file is missing, has no stub or a narrow one"""
    import datecave
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            m = DATE_STUB.search(f.read())
    except OSError:
        return False
    if not m:
        return False
    stub = bytes.fromhex(m.group(1))
    table = stub[len(stub) - datecave.TABLE_SIZE:] if len(stub) > datecave.TABLE_SIZE else b""
    return bool(table) and all(table[r] != datecave.NO_CALENDAR and not table[r] & datecave.CUP_BIT
                               for r in fl26world.TOP_BAND)


def top_band(game, installing=False):
    """the game's caps set dates the top band: its fl26caps.lua does, and so does the copy Install
    modules would put there from the pack, when there is a pack (as cid_wide). installing: only the
    pack's copy, which Build and install puts in first (B613)"""
    if os.environ.get("FL26_TOPBAND") == "1":
        return True
    try:
        mods = os.path.join(siderdir.find(game), "modules")
    except Exception:
        return False
    paths = [os.path.join(mods, "fl26caps.lua")]
    try:
        shipped = shipped_source(os.path.join(pack_dir(), "modules"), "fl26caps.lua", game)
        paths = [shipped] if installing else paths + [shipped]
    except (BuildError, OSError):
        pass
    return all(dates_top_band(p) for p in paths)


@contextlib.contextmanager
def planning_install(game):
    """the plan of Build and install, made before its Install the modules: the top band and the wide
    competition ids as the pack's caps set will have them (B613, rig kb6 09.12.2026: on a game without
    Mod Studio's modules, Build and install of a world built on 920..1022 stopped with "Install the
    modules of this Mod Studio, then Build again", though that button installs them first). The
    install reads the game again at its end (use_game); this puts back what was here before.
    Rig kb8 G4 (10.12.2026): the same for the room for new clubs and players (TEAM_CAP, PLAYER_CAP:
    "4504 new clubs, but the game has room for 1751 more") and the Select Team slots"""
    global TOP_BAND, TEAM_CAP, PLAYER_CAP
    was = TOP_BAND, M.CID_WIDE, TEAM_CAP, PLAYER_CAP, fl26world.SLOT_COUNT
    TOP_BAND = bool(game) and top_band(game, installing=True)
    W.set_cid_wide(bool(game) and cid_wide(game, installing=True))
    if game:
        TEAM_CAP, PLAYER_CAP = (installed_caps(game, installing=True)
                                or GAME_CAPS["fl27" if is_fl27(game) else "fl26"])
        fl26world.set_slot_count(slot_count(game, installing=True))
    try:
        yield
    finally:
        TOP_BAND, TEAM_CAP, PLAYER_CAP = was[0], was[2], was[3]
        W.set_cid_wide(was[1])
        fl26world.set_slot_count(was[4])


SLOTS_SUMMARY = re.compile(r"competition slots 123 -> (\d+)")


def slots_in(path):
    """how many competition slots the fl26slots module at `path` makes (its summary line), or
    None when the file is missing or says nothing"""
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            m = SLOTS_SUMMARY.search(f.read(4096))
    except OSError:
        return None
    return int(m.group(1)) if m else None


def slot_count(game, installing=False):
    """the Select Team slots the game will have (fl26world.set_slot_count): the fewest of the
    installed modules/fl26slots250.lua and the copy Install modules puts there from the pack;
    362 (fl26world.SLOT_BASE) when neither says. FL26_SLOTS=<n> says it without looking.
    installing: only the pack's copy (Build and install puts it in first, B613; the game's when
    there is no pack)"""
    if os.environ.get("FL26_SLOTS", "").isdigit():
        return int(os.environ["FL26_SLOTS"])
    try:
        paths = [os.path.join(siderdir.find(game), "modules", "fl26slots250.lua")]
    except Exception:
        return fl26world.SLOT_BASE
    try:
        shipped = shipped_source(os.path.join(pack_dir(), "modules"), "fl26slots250.lua", game)
        paths = [shipped] if installing else paths + [shipped]
    except (BuildError, OSError):
        pass
    got = [n for n in map(slots_in, paths) if n]
    return min(got) if got else fl26world.SLOT_BASE


def use_top_band(game):
    """TOP_BAND for this process: on when the game's caps set dates 920..1022 (top_band)"""
    global TOP_BAND
    TOP_BAND = bool(game) and top_band(game)
    return TOP_BAND


def use_regions(game, caps=None):
    """Use the caps set that the planner's game will run. A module pack supplies
    the set Build installs. A source checkout without a pack uses the set
    already in the selected Sider. Only the regions parser step permits >127."""
    global REGION_LAST
    REGION_LAST = M.REGION_MAX
    if not (game and is_fl27(game)):
        return REGION_LAST
    import regions
    if caps is None:
        try:
            modules = os.path.join(pack_dir(), "modules")
        except BuildError:
            caps = os.path.join(siderdir.find(game), "modules", "fl26caps.lua")
        else:
            caps = shipped_source(modules, "fl26caps.lua", game)
    if regions.caps_wide(caps):
        REGION_LAST = M.REGION_WIDE
    return REGION_LAST


MAX_SPLITS_FL26 = 2
MAX_SPLITS = 32                          # fl26swiss.dll MAX_SPLITS; phase ids 191..255 first, then free
                                         # ids past them (split_phase_ids). Two at a time until 08.11.2026
# national cups to copy, by the clubs the game puts in them: the top division alone, or the top
# division and the one below. European ones only -- a new country plays the European calendar,
# and a cup's round dates are its prototype's. (code, bracket)
NATIONAL_CUPS = {12: ("SCOTLAND_CUP", 12), 16: ("BELGIUM_CUP", 16), 18: ("NETHERLANDS_D1_CUP", 18),
                 20: ("ENGLAND_D1_CUP", 44)}
# Two divisions always go on a bracket of the whole field. The Coupe de France (36 clubs on a
# bracket of 18) and the Coppa Italia (40 on 20) were copied with their own brackets until
# 0.1.7, and a Polish cup of 18 + 18 built on the French one played a first round of 32 and then
# a round of 32 with only its 16 winners in it, the four clubs left over never drawn and the
# final played between two clubs of the same half (Discord, 2026-10-01) -- the DFB-Pokal's
# shipped bracket of 24 lost its round of 16 the same way (#21).
NATIONAL_CUPS_TWO = {44: ("ENGLAND_D1_CUP", 44)}
# Any other number of clubs: the English cup. Its calendar (exe case 6, shared by the Italian,
# Spanish, French, Dutch, Portuguese, German, Russian and Turkish cups) dates round ids 0x2e,
# 0x2f, 0x30 and 0x33..0x35, and the game numbers a knockout's rounds from 0x2e up to the
# quarter-final, which is 0x33 (read from the shipped tables 2026-09-29: 44, 42, 41, 40, 36, 18
# and 16 entries all on that calendar, a 20-club cup of ours measured on it 2026-09-18). So every
# field of 9 to 64 clubs has all its rounds dated; the byes of a field that is not a power of two
# are the game's own (Brazil's 41, Spain's 42).
# The bracket a cup is built with is then always its field (national_cup), whatever the
# prototype's: the game takes the number of rounds from the larger of bracket and field, and
# the first round is the clubs past the round after it. 22 clubs on the FA Cup's bracket of 44
# got six rounds, all 22 played the first and 11 winners went into a round of 32 (#74, measured
# 2026-10-01: 11 matches, then 5); every shipped cup whose bracket equals its field (44, 30,
# 20, 18, 16) plays clean, and Greece's 14 on 16 does too, as 16 makes no extra round.
# Fields of 32 or fewer the bracket screen can show: 0x140b33340 returns a bye layout for 2-16,
# 18, 20, 24, 28 and 30 (32 needs none) and NULL for the rest, which 0x140b34501 then reads
# (#74, a cup of 22, 2026-10-01). Every shipped cup of 32 or fewer is one of these sizes.
# The entry list alone does not do it: the game fills the cup from both leagues (22 again,
# 2026-10-02), so the world file names the field for fl26chain (cupn=).
BRACKET_SIZES = set(range(2, 17)) | {18, 20, 24, 28, 30, 32}
NATIONAL_CUP_ANY = ("ENGLAND_D1_CUP", 44)
NATIONAL_CUP_MAX = 44                    # the FA Cup's 44: no shipped cup has a bigger field
# A shipped cup of the game's two divisions topped up from a new third division under them, as
# the real Coupe de France takes the lower leagues (B228, jibibi 24.10., mato: "mozemo sloziti"):
# Ligue 1 18 + Ligue 2 21 + the first 5 of National = 44. A field past 32 is played on a bracket
# of 64, 64 - n clubs with a bye, and the shipped fields past 32 -- the Coupe de France's 36 and
# 40, the FA Cup's 44 -- leave 28, 24 and 20, bye layouts 0x140b33340 has; Copa Peru's 35 (29)
# crashed after its first round (#95). 48 (16 byes) is not one of them: FL27 laid a cup of 48
# out as 41 places (8 first-round ties, 9 ties and 7 byes after), the FA Cup and the Coupe de
# France alike, and the cup stopped at the quarter-finals (B334, rwee 05.11.; 44 drawn whole in
# game 06.11.). Only when the third division's line asks (cup_join).
CUP_JOIN_SIZES = (44, 40, 36)
# The round ids each shipped domestic cup's calendar dates (tools/caltab.py, 2026-09-29), for a
# second division of ours under a shipped top flight (GitHub #32): the country's cup then takes
# both divisions, as the real DFB-Pokal does, when its calendar dates every round of that field
# (cup_rounds). A 38-club DFB-Pokal on its shipped bracket of 24 lost its round of 16 (#21), so
# the bracket is set to the field (until 0.1.7 it was raised to 44, which leaves a field of 32 or
# fewer without its first round's byes -- see NATIONAL_CUP_ANY, #74).
_CASE6 = {0x2e, 0x2f, 0x30, 0x33, 0x34, 0x35}
CUP_DATED = {23: _CASE6, 24: _CASE6, 25: _CASE6, 26: _CASE6, 27: _CASE6, 28: _CASE6, 53: _CASE6,
             123: _CASE6, 125: _CASE6, 31: _CASE6, 68: _CASE6,
             54: {0x2e, 0x2f, 0x33, 0x34, 0x35}, 55: {0x2e, 0x2f, 0x33, 0x34, 0x35},
             59: {0x2e, 0x2f, 0x33, 0x34, 0x35}, 126: {0x2e, 0x2f, 0x33, 0x34, 0x35},
             127: {0x2e, 0x2f, 0x33, 0x34, 0x35}, 164: {0x2e, 0x2f, 0x33, 0x34, 0x35},
             122: {0x2e, 0x33, 0x34, 0x35}, 124: {0x2e, 0x33, 0x34, 0x35},
             137: {0x2e, 0x33, 0x34, 0x35}, 142: {0x2e, 0x33, 0x34, 0x35}}
SUPER_CUP_LIKE = "BELGIUM_SUPER_CUP"      # two clubs, one match, a European date

# Calendar-year domestic cups. The English cup carries all seven case-6 knockout
# round ids needed by fields up to NATIONAL_CUP_MAX. Give those records explicit
# March-November dates: its last two round ids share the same shipped dates.
# The super cup gets its two records at the end of January.
CALENDAR_CUP_DATE_LIKE = "ENGLAND_D1_CUP"
CALENDAR_CUP_DATE_DAYS = (65, 107, 149, 191, 233, 275, 317)
CALENDAR_SUPER_DATE_LIKE = "JAPAN_SUPER_CUP"
# f1[0] (luiggilml, 29.11., FL27, a January-December Peru): the super cup on day 30 (31 January) is
# the winter transfer deadline (fl26compcache.c: the deadline's per-player scan runs on day 30); a
# negotiation put the player into the super cup and the match came again until the day ended. No
# super cup of ours on it: 28 January (a Wednesday), two days after the modern Libertadores phase 2
# (CAL_MODERN_CONMEBOL 25, CAL_GAP), six before its next day (CAL_LIBERTADORES 34).
TRANSFER_DEADLINE_DAY = 30
CALENDAR_SUPER_DATE_DAYS = (27,)
# A January-December Apertura/Clausura league ("season": "calendar" with "apertura"; fase 6, the
# Liga FUTVE's calendar of phase 4): the days the game's own calendar keeps busy, as fl26swiss's clash
# report read them in FL26 (31.10.): the national teams' windows, the summer tournaments' block, the
# Libertadores and the Club World Cup. Every day of the league's is CAL_GAP from them and CAL_SPACE
# from each other (cal_layout); "calendar_days" gives any of them by hand instead.
CAL_WINDOWS = (88, 91, 94, 153, 156, 159) + tuple(range(182, 204)) + (244, 247, 279, 282, 314, 317)
CAL_LIBERTADORES = (34, 41, 62, 76, 83, 104, 118, 139, 163, 223, 258, 265, 296, 303, 324, 331)
CAL_CLUB_WORLD_CUP = tuple(range(348, 353))
# the modern CONMEBOL rounds a club of the league can play (conmebol: modern): Libertadores phases 1
# and 2, the Sudamericana's first stage, the Recopa and the Sudamericana's play-off -- their days of
# a recipe with no conmebol_days (modern_busy gives a recipe's)
CAL_MODERN_CONMEBOL = (6, 13, 18, 25, 40, 49, 55, 146, 153)
CAL_GAP, CAL_SPACE = 2, 3


def cal_window_blocks(days=CAL_WINDOWS):
    """the national teams' windows as (first, last) day blocks: days 3 or less apart are one block"""
    out = []
    for d in sorted(days):
        if out and d - out[-1][1] <= 3:
            out[-1][1] = d
        else:
            out.append([d, d])
    return [tuple(b) for b in out]
CAL_SAT, CAL_WED = 2, 6                   # day % 7 of a Saturday and a Wednesday (2026: 1 January a Thursday)
# where each piece may go: the Apertura from the day the season lets our leagues in (41: fl26join
# registers a January-December league of ours then) to May, its play-off after it; the Clausura after
# the summer tournaments, its play-off and the grand final before the Club World Cup; the cup's rounds
# on Wednesdays through the year; the super cup at the end of January, before the transfer deadline
CAL_SPANS = {"apertura": (44, 131), "clausura": (205, 292), "end": 346, "cup": (60, 300),
             "supercup": CALENDAR_SUPER_DATE_DAYS}
CAL_KEYS = ("apertura", "clausura", "groups_apertura", "final_apertura", "groups_clausura", "final_clausura",
            "grand_final", "cup", "supercup")
LIBQ_ROOM = 6                             # Libertadores qualifying: 8 places, fl26swiss keeps 2 of the game's
# Modern CONMEBOL Libertadores qualifying.
# F1: 6 clubs -> 3 winners
# F2: 13 domestic clubs + 3 F1 winners -> 8 winners
# F3: the game's native Libertadores qualifying regulation 8 -> 4 winners.
LIBQ_NAME, LIBQ_CODE = "Pre-Libertadores", "FL_LIBQ"
GAME_LIBERTADORES = 5          # the game's Copa Libertadores (Competition.bin): its emblem is emb_0005
LIBQ_P1 = {"fill": 2, "days": [6, 13]}
# B227 (antonimus, 24.10.): phase 2 was on 20 and 27, two of the days the exe ships for Copa Chile and
# Copa do Brasil (16 20 23 27 31 37 44 ..., cupdays_lines), so a Chilean club in it had both on one day.
# 18 and 25 are two days from each of them; 6 and 13 come before the cups start.
LIBQ_P2 = {"fill": 14, "days": [18, 25]}
# #178 (nissindiaz), the real calendar (CONMEBOL 2026 base dates, Wednesdays): F1 4/11 Feb, F2 18/25 Feb, the native
# F3 4/11 Mar (fl26swiss moves reg 8/9/10 to the real days, `sline fl26_swiss_libcal`). F2 is filled the day after
# F1's second leg. Only a world whose recipe has "conmebol" in its country_rules (conmebol_real); every other world
# keeps the days above.
LIBQ_P1_REAL = {"fill": 2, "days": [34, 41]}
LIBQ_P2_REAL = {"fill": 42, "days": [48, 55]}
LIB_F3_REAL = 62                          # fl26swiss LIBR_F3[0]: the native phase 3's first day
LIB_QUAL = 8
LIB_ROOM = 8                              # Libertadores group stage: the pool clubs (73) ours replace, 8 (GitHub #127)
SEASONS = ("august", "calendar")           # a new country's season: August-May, February-December
# the shipped regions whose season is the calendar year, type 1 in the exe's region table
# (0x141576140, read from FL_2026.exe 2026-10-04: 16 18 19 21 23 28, and 24): Brazil, the USA,
# Colombia, China, Chile, Japan, Saudi Arabia. A new division under one of their leagues plays
# February to December with it (GitHub #86: the Saudi First Division "started in February").
# FL26's set; use_game puts the game folder's own in CALENDAR_REGIONS (game_calendar_regions)
FL26_CALENDAR_REGIONS = frozenset({16, 18, 19, 21, 23, 24, 28})
CALENDAR_REGIONS = set(FL26_CALENDAR_REGIONS)
# B335 (Quemer07 on Evoweb, Frosscar #support 05.11.): FL 2027 plays Argentina (region 17) February
# to December -- type 1 in its region table, 3 in FL26's, and the Liga Profesional's date case runs
# day 21 to 346 (FL26: 240 to 149). A division of ours under it was still dated August-May: the
# region's season took it in at New Year with the rounds before it already gone, so it began on
# matchday 14 (28 clubs, one leg) or 21, and closed half way. The table is the one fl26join.c
# reads (STYPE_RDATA, STYPE_EXPECT): 12 .rdata blocks of two (region, type) pairs, in this
# region order, and a 25th pair (24, 1) the function writes itself.
STYPE_RDATA = (0x298b9c0, 0x298b9b0, 0x298b9d0, 0x298b9e0, 0x298ba10, 0x298b9f0,
               0x298ba00, 0x298ba50, 0x298ba20, 0x298ba30, 0x298ba60, 0x298ba40)
STYPE_REGIONS = (2, 4, 5, 3, 7, 6, 22, 8, 9, 27, 15, 10, 11, 12, 14, 13, 16, 18, 23, 19, 17, 20, 21, 28)
STYPE_OWN = (24, 1)
FL27_CALENDAR_FALLBACK = FL26_CALENDAR_REGIONS | {17}    # FL_2027.exe 1.00 (31.10.2026), when it cannot be read


def exe_season_types(exe):
    """{region: season type} of the exe's region table (0 August-May, 1 January-December, 2 and
    3 the other two), read from the file without starting it; None when the file cannot be read
    or its table is not laid out as above (another build: nothing guessed)"""
    try:
        with open(exe, "rb") as f:
            head = f.read(4096)
            pe = struct.unpack_from("<I", head, 0x3c)[0]
            nsec, optsz = struct.unpack_from("<H", head, pe + 6)[0], struct.unpack_from("<H", head, pe + 20)[0]
            secs = [struct.unpack_from("<IIII", head, pe + 24 + optsz + 40 * i + 8) for i in range(nsec)]

            def read(rva, n):
                for vsz, va, rsz, rp in secs:
                    if va <= rva and rva + n <= va + min(vsz, rsz):
                        f.seek(rp + rva - va)
                        b = f.read(n)
                        return b if len(b) == n else None
                return None
            pairs = []
            for rva in STYPE_RDATA:
                b = read(rva, 16)
                if b is None:
                    return None
                pairs += [struct.unpack_from("<II", b, 8 * j) for j in range(2)]
    except (OSError, struct.error):
        return None
    if tuple(r for r, _t in pairs) != STYPE_REGIONS or any(t > 3 for _r, t in pairs):
        return None
    out = dict(pairs)
    out[STYPE_OWN[0]] = STYPE_OWN[1]
    return out


def game_calendar_regions(game):
    """the shipped regions the game in folder `game` plays February to December: FL26's set as it
    always was; in an FL 2027 folder, the type-1 regions of its exe's table (FL_2027.exe 1.00 adds
    Argentina's 17), FL27_CALENDAR_FALLBACK when the exe cannot be read"""
    if not (game and is_fl27(game)):
        return set(FL26_CALENDAR_REGIONS)
    types = exe_season_types(flpaths.game_exe(game))
    if types is None:
        return set(FL27_CALENDAR_FALLBACK)
    return {r for r, t in types.items() if t == 1}


def use_calendar(game):
    """CALENDAR_REGIONS for this game folder (game_calendar_regions), changed in place so every
    reader of the name sees it"""
    regs = game_calendar_regions(game)
    CALENDAR_REGIONS.clear()
    CALENDAR_REGIONS.update(regs)
    return CALENDAR_REGIONS
SAUDI_REGION, SAUDI_CUP, SAUDI_SUPER_CUP = 28, 164, 165    # the region holds KSA's 162/164/165 only
# The game's February-December countries a recipe can move to August-May ("game_seasons",
# Gu 2026-10-07: the J.League goes to August-May from 2026/27): country -> (region, its leagues,
# {cup: the shipped cup whose dates it takes}). The region's season line makes the game run it
# August-May (fl26join), fl26swiss dates the leagues on the European league calendar
# (SHIPPED_REGION_LEAGUES there) and the cups take an August-May cup's dates, one of the same
# bracket where there is one (the English cup's calendar dates every round of 9 to 64 clubs).
# Brazil's and Chile's cups are on the English cup's calendar already. Colombia and the USA
# play Apertura and Clausura and stay as they are.
GAME_SEASONS = {
    "Brazil": (16, (29, 163), {}),
    "Chile": (18, (67,), {}),
    "China": (21, (120,), {127: "BELGIUM_CUP", 132: SUPER_CUP_LIKE}),
    "Japan": (24, (52,), {55: "ENGLAND_D1_CUP", 97: SUPER_CUP_LIKE}),
    "Saudi Arabia": (28, (162,), {SAUDI_CUP: "BELGIUM_CUP", SAUDI_SUPER_CUP: SUPER_CUP_LIKE}),
}
CCUP_SIZES = (32, 16, 8, 4)              # the fields a continental cup can have (fl26swiss.dll)
CCUP_REG_FROM = 197                      # its regulation ids: past the split phases' 191..196
CCUP_KEEP = set(range(186, 197))         # the Conference League's 186..189, 190 (moved 145), splits
MAX_CCUP = 256                           # cups fl26swiss.dll takes from the world file (MAX_CCUP; 16 until
                                         # the limits branch). Only the DLL's arrays sit behind it: each cup's
                                         # competition and regulation ids come from free_comp_ids, checked there
CCUP_KNOCKOUT_MAX = 16                   # a cup with no groups: four two-legged rounds at most
# the ids the season builder 0x1413156e0 admits at creation, whatever fl26joindll says (its
# include list as fl26join.log printed it on 2026-09-28): an exhibition league must not be one
CREATION_IDS = {2, 3, 4, 5, 6, 7, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 30, 49, 50, 53,
                59, 60, 61, 62, 79, 80, 81, 82, 83, 84, 85, 86, 87, 88, 89, 90, 91, 92, 95, 115, 116,
                117, 118, 122, 123, 124, 125, 128, 129, 130, 133, 134, 135, 136, 137, 141, 142, 147,
                148, 151, 155, 156, 159, 172, 175}
# the last id of the case table the game reads its in-play registrations from (fl26join.c)
REG_CASE_MAX = 175
# A league of ours plays on the big-league calendar (case 5) shifted by its regulation id's day
# (datecave.py; the patch set's date_offsets, patches/...-fixtures.json), resampled to its rounds
# by fl26swiss's league_dates. The shift was there to spread the 280 matches a day, and knows
# nothing of Europe: Romania on 93 (+6) played a league round on five Conference League days, the
# result written to both tables (GitHub #54). So a league with European places takes, of the ids
# left with a slot, the one whose days miss EURO_DAYS (plan()); +2 misses nearly all, +4 next.
BIG_LEAGUE_DAYS = [233, 240, 261, 265, 268, 275, 296, 300, 303, 310, 321, 324, 331, 335, 338, 345,
                   356, 359, 363, 2, 13, 16, 20, 23, 31, 34, 37, 51, 58, 65, 72, 79, 100, 107, 114,
                   121, 128, 142]
DATE_SHIFT = {11: 1, 49: 2, 60: 1, 61: 2, 62: 5, 74: 5, 76: 2, 93: 6, 94: 2, 96: 2, 98: 4, 100: 1,
              109: 1, 110: 1, 111: 1, 112: 4, 113: 5, 114: 2, 121: 2, 138: 2, 139: 2, 140: 2, 143: 5,
              144: 2, 145: 2, 146: 6, 170: 4, 171: 6, 173: 1, 174: 0, 176: 1, 178: 6, 179: 4, 180: 0,
              181: 1, 182: 5, 183: 1, 184: 6, 185: 1, 190: 2}     # 190 has 145's (mkworld MOVED_REG)
# ... and the ids past the shipped slots: 197..254 (EXTRA_IDS) as the caps sets date them, and the
# league band 320..499 as a set with the wide date stub must (fl26world.band_shift). Until now the
# dict stopped at 190, so league_days() gave [] for 197..254 and plan() scored every one of them
# as "no European clash".
DATE_SHIFT.update({r: fl26world.band_shift(r)
                   for r in fl26world.EXTRA_IDS + fl26world.LEAGUE_IDS})     # the top band too (920..1022)
# plan() still scores 197..254 as it always has (no days, so the first one left): with their real
# days a fresh plan of a big world with European places picks other ids -- the Worldpack recipe
# (_FL26M2400S) moved 51 of its 86 leagues -- and a world of the 97 must get the ids it always got.
# Empty this set to let the European-day choice see them (a decision: it changes fresh builds).
EURO_PICK_BLIND = frozenset(fl26world.EXTRA_IDS)


def pick_days(rid, rounds):
    """league_days as plan()'s European-day choice sees them (EURO_PICK_BLIND)"""
    return [] if rid in EURO_PICK_BLIND else league_days(rid, rounds)
# fl26swiss.c: the Champions League's and the Europa League's league phase (SWISS_DAYS, the same
# days since #54), the Conference League's (UECL_DAYS), the knockouts (KO_DAYS), qualifying
# (QR_DAYS) and the play-offs (reg 2's moved to 241/248, the Europa/Conference League's 49/56);
# the Champions League's knockouts on Wednesdays since 0.2.0 (69 ..., its play-off 48/55).
# fl26swiss also moves any round of ours still on one of these days (declash), so this only
# steers the choice of id.
_SWISS = [257, 258, 271, 272, 292, 293, 306, 307, 327, 328, 341, 342, 19, 20, 26, 27]
EURO_DAYS = (set(_SWISS)
             | {272, 273, 293, 294, 307, 308, 328, 329, 342, 343, 349, 350}
             | {69, 76, 97, 104, 118, 125, 149, 70, 77, 98, 105, 119, 126, 139, 146}
             | {242, 247, 229, 236, 220, 225, 241, 248, 48, 55, 49, 56})
# The days of the year the domestic knockouts are played on, one per record of the knockout
# fl26swiss borrows (two legs of the last 16, quarter-finals, semi-finals, then the final):
# always seven, a smaller field leaves the first ones unused. A league cup's run September to
# December on Mondays and midweek days chosen so that fl26swiss.rest_dates can keep two free days
# around every round of a 36- or 38-round league as well (the old Mondays every fortnight, 263 +
# 14n, left it no room and every such league fell back to ignoring its cup); a pre-season
# cup's run from early July, after the season's July turn, filled on PRESEASON_FILL.
LEAGUE_CUP_DAYS = [256, 287, 291, 314, 326, 340, 356]
PRESEASON_FILL = 183
PRESEASON_DAYS = [186, 189, 192, 195, 198, 201, 205]
# The CAF Super Cup: filled with the pre-season cups, the day after the July teardown, from the
# winners kept there; the knockout is handed seven days like every one, and a field of two plays
# the last, the final, on 26 July -- after the pre-season cups, before the new season is built
CAF_SUPER_DAYS = [187, 190, 193, 196, 199, 202, 207]
CAF_CL, CAF_CC = 6, 7                    # fl26world.CCUPS numbers of the two cups it takes
SUDAM = 9                                # fl26world.CCUPS number of Copa Sudamericana
# the national first stage: 40, not 44 -- 44 is a Copa Chile / Copa do Brasil day too (B227); 40 is three
# days from 37 and four from 44, and not the Libertadores phase 3 day 41
SAM_FIRST_FILL, SAM_FIRST_DAY = 36, 40
SAM_GROUP_FILL = 49                      # draw groups just after the national first stage
# #178, the real calendar: the national first stage Tuesday 3 Mar (real 2026: 3-5 Mar), filled after the Libertadores F2
# (42): a club the Libertadores takes first is skipped here -- filled before it, three first-stage winners also had a
# Libertadores place and the groups never started (2026-10-15). The groups drawn after the first stage and the
# Libertadores F3 (its four losers come in): F3's second leg is Wednesday 11 Mar (69)
SAM_FIRST_FILL_REAL, SAM_FIRST_DAY_REAL = 45, 61
SAM_GROUP_FILL_REAL = 70
SAM_FIRST_TIES = 16                      # 32 clubs -> 16 national one-match ties
SAM_FIRST_NAME, SAM_FIRST_CODE = "Copa Sudamericana", "FL_SUDA1"
SAM_LIB_LOSERS = 4
LIB_QUAL, QUAL_LOSER = 8, 255
LIBERTADORES_KO = 10                      # native Libertadores final/knockout regulation
SAM_SUPER_FILL = 42                       # fill after both previous-year winners are retained
SAM_SUPER_DAYS = (49, 50, 51, 52, 53, 54, 55)  # field of two uses the last: 24 February
# Modern Sudamericana post-group play-off: 8 group runners-up v 8 Libertadores
# group thirds, two legs. Its eight winners join the eight Suda group winners
# in the round of 16.
SPO_NAME, SPO_CODE = "Copa Sudamericana", "FL_SUDAPO"
SPO_FILL, SPO_DAYS = 140, (146, 153)
# conmebol_days: each round's days by hand -- how many, and the days they go between (after its fill,
# before the next round's: phase 2's fill, the native phase 3 on 34, the groups' draw, the round of 16)
CONMEBOL_DAYS = {"libertadores_1": (2, LIBQ_P1["fill"], LIBQ_P2["fill"], tuple(LIBQ_P1["days"])),
                 "libertadores_2": (2, LIBQ_P2["fill"], 34, tuple(LIBQ_P2["days"])),
                 "sudamericana_first": (1, SAM_FIRST_FILL, SAM_GROUP_FILL, (SAM_FIRST_DAY,)),
                 "sudamericana_playoff": (2, SPO_FILL, 200, SPO_DAYS)}
SPO_FILL_REAL, SPO_DAYS_REAL = 148, (202, 209)    # #178, real 2026: 22/29 Jul; filled when both group stages are done (147)
# the real calendar's pieces (conmebol_real): the same rooms, on its days (the play-off before the Sudamericana's
# round of 16, fl26swiss LIBR_KO[1][0][0] 224)
CONMEBOL_DAYS_REAL = {"libertadores_1": (2, LIBQ_P1_REAL["fill"], LIBQ_P2_REAL["fill"], tuple(LIBQ_P1_REAL["days"])),
                      "libertadores_2": (2, LIBQ_P2_REAL["fill"], LIB_F3_REAL, tuple(LIBQ_P2_REAL["days"])),
                      "sudamericana_first": (1, SAM_FIRST_FILL_REAL, SAM_GROUP_FILL_REAL, (SAM_FIRST_DAY_REAL,)),
                      "sudamericana_playoff": (2, SPO_FILL_REAL, 224, SPO_DAYS_REAL)}


def conmebol_real(recipe):
    """#178: the real 2026 CONMEBOL calendar -- a recipe (or a plan's settings) with "conmebol" in its country_rules"""
    return "conmebol" in ((recipe or {}).get("country_rules") or [])


def conmebol_fills(recipe):
    """the modern CONMEBOL rounds' fill days: {"libq_1", "libq_2", "sam_first", "sam_group", "spo"}"""
    if conmebol_real(recipe):
        return {"libq_1": LIBQ_P1_REAL["fill"], "libq_2": LIBQ_P2_REAL["fill"], "sam_first": SAM_FIRST_FILL_REAL,
                "sam_group": SAM_GROUP_FILL_REAL, "spo": SPO_FILL_REAL}
    return {"libq_1": LIBQ_P1["fill"], "libq_2": LIBQ_P2["fill"], "sam_first": SAM_FIRST_FILL,
            "sam_group": SAM_GROUP_FILL, "spo": SPO_FILL}


LIB_GROUPS = 9
LEAGUE_CUP_SIZES = (16, 8, 4)
# A league cup's clubs past its 16, 8 or 4 play a pre-round first: the last 2x places of the
# field, the strongest v the weakest, home and away; the x winners take the knockout's last x
# places, so nobody is left out (GitHub #70: 4 of 20 clubs never played). The pre-round is a copy
# of reg 2 (mkeuropo.prerounds), eight ties at most; fl26swiss fills it from LEAGUE_PRE_FILL,
# plays it on LEAGUE_PRE_DAYS (246 and 249: the first tie is 21 September, #93), between the
# 250/251), and fills the knockout from LEAGUE_CUP_FILL, before its first day.
LEAGUE_PRE_MAX = 8
LEAGUE_PRE_FILL = 226
LEAGUE_PRE_DAYS = [246, 249]
LEAGUE_CUP_FILL = 253
# The league cup since 0.2.0: one match a round, the way the Carabao Cup, the Taca da Liga and the
# J.League Cup are played, instead of the two-legged knockout of 16 with its pre-round above
# (cup_field, kept for the ids: league_ko_cup). The knockout row is a copy of the FA Cup's
# (ENGLAND_D1_CUP, reg 23: format 2, a single match a round, the bracket = the field), whose
# calendar (exe case 6) dates every round of a field of 9 to 64 -- round ids 0x2e, 0x2f, 0x30
# and the quarter-final 0x33, 0x34, 0x35; fl26swiss moves them to LEAGUE_KO_DAYS, one day a
# round, the last the final. The field is the top division and the one below it, top first, cut
# to the largest size the bracket screen draws (BRACKET_SIZES, 44 above 32: Premier League +
# Championship); where it is not a power of two the game lets the first places through to the
# second round and the cup draw (`draw=byes`) gives those to the top division and draws every
# tie at random. The days are midweek (Tuesday d % 7 == 5, Wednesday 6 on the big leagues'
# grid), at least three days from every European day (EURO_DAYS) and national cup day
# (calendar case 6: 251/254, 286/289), after the fill day and inside September to December, so
# a calendar-year season holds them as well as an August-May one.
LEAGUE_KO_LIKE = 23
LEAGUE_KO_CAL_DAYS = [265, 279, 300, 321, 335, 356]
# 0.2.0: an August-May league's cup on the Carabao Cup's real weeks, one day a round (the first
# rounds a smaller field skips): 27 August, 23 September, 28 October, the quarter-final 23
# December, the semi-final 14 January, the final Sunday 15 March -- midweek clear of the European
# days by two days or more and of the national cups' by three, filled on 15 August. A
# calendar-year league's cup (the J.League's) keeps LEAGUE_KO_CAL_DAYS, inside its season.
LEAGUE_KO_DAYS = [238, 265, 300, 356, 13, 73]
LEAGUE_KO_FILL = 226
LEAGUE_KO_SIZES = sorted(s for s in BRACKET_SIZES | {NATIONAL_CUP_MAX} if s >= 4)
# Request #4 (06.11., FL 2027 only): a third cup for a lower division, the way the EFL Trophy
# (League One and Two), the FA Trophy or the Copa RFEF are played -- the league cup's single-match
# knockout (league_ko_cup: a copy of the FA Cup's row, byes to the higher division, drawn at
# random) of a division of ours below the top one and the division under it. Its days are its
# own: the league cup's six slots (fl26swiss like_slot: the first, second and third round ids
# 0x2e, 0x2f, 0x30, then the quarter-final, semi-final and final), Tuesdays (2026: d % 7 == 5)
# and a Sunday final, none of them a European day and each at least three days from the league
# cup's (LEAGUE_KO_DAYS) and the national cups' (case 6, NATCUP_DAYS) -- the lower divisions
# play the country's cup and the second one the league cup too: 6 October, 10 November,
# 1 December, 3 February, 3 March, the final Sunday 5 April. Filled with the league cup.
TROPHY_DAYS = [278, 313, 334, 33, 61, 94]
TROPHY_FILL = LEAGUE_KO_FILL
NATCUP_DAYS = (251, 254, 286, 289, 6, 9, 41, 44, 83, 86, 132, 135)    # fl26swiss NATCUP_DAYS
# A cup's own days (league_cup_days, trophy_days; FL 2027 only): one date a slot as above, in the
# season's order, from three days after the fill day to the end of May (a calendar-year league's
# cup: to mid-December), at least three days apart, none on a European day.
CUP_DAY_SLOTS = 6
CUP_DAY_GAP = 3
# Apertura/Clausura: fl26swiss dates a split's phases on the Scottish season's 38 dates,
# resampled to its rounds (fl26swiss.c SCOT_DAYS, split_dates); split_days() does the same sums,
# so the playoffs can be put between the league days. Continental cup days (CCUP_GROUP_DAYS,
# CCUP_KO_DAYS there) are kept free when the league has European places.
# 257 is the shipped 254 moved off the national cups' first round (case 6: 251, 254), #70.
SPLIT_LINE = [226, 233, 240, 257, 261, 268, 275, 296, 300, 303, 310, 321, 324, 331, 338, 345, 356,
              359, 363, 2, 13, 16, 20, 23, 31, 34, 37, 51, 58, 65, 72, 79, 100, 107, 114, 121, 128, 142]
# fl26swiss starts our splits on the fourth date (SPLIT_SKIP there): the first three are behind
# a league that joins its season through register_all, and a round dated there went a year on.
SPLIT_SKIP = 3
# A split longer than that (35 rounds) is dated on fl26swiss SPLIT_LONG (2026-11-08): the line from
# 15 September with eleven more dates in its widest gaps, up to 46 rounds, still ending on 22 May.
SPLIT_LONG = [257, 261, 268, 271, 275, 280, 284, 291, 296, 300, 303, 310, 315, 321, 324, 331, 338, 345,
              350, 356, 359, 363, 2, 13, 16, 20, 23, 28, 31, 34, 37, 46, 51, 58, 65, 72, 79, 88, 92, 100,
              107, 114, 121, 128, 137, 142]
SPLIT_MAX_ROUNDS = len(SPLIT_LONG)       # a split's rounds, both phases
# fl26swiss.c CCUP_GROUP_DAYS + CCUP_KO_DAYS: the champions' cups on Tuesdays, the cups below
# them on the Wednesdays of the same weeks (#70). Since B35 (0.2.4) three tables -- a cup whose
# leagues reach the game's Libertadores or AFC Champions League plays in the weeks that one
# leaves free -- and the league here does not say which, so all three
CCUP_DAYS = sorted({327, 334, 26, 33, 40, 47, 75, 82, 96, 103, 117, 124, 138,          # CR_NONE
                    328, 335, 27, 34, 41, 48, 76, 83, 97, 104, 118, 125, 139,
                    19, 54, 68, 89, 110, 131, 145,                                    # CR_LIB
                    20, 55, 69, 90, 111, 132, 146,
                    12, 13})                                                          # CR_AFC
PLAYOFF_SIZES = (8, 4)
# the Apertura/Clausura play-off of two groups of four ("playoff_format": "groups"): the
# group order (the entries are dealt in it, not drawn: 1st, 4th, 5th, 8th / 2nd, 3rd, 6th, 7th),
# the row its final is copied from (the FA Cup's knockout cut to two clubs: a cup final the game
# names) and the shipped one-match calendar fl26swiss.dll dates that final by
PLAYOFF_FORMATS = ("knockout", "groups")
PLAYOFF_GROUP_ORDER = (1, 4, 5, 8, 2, 3, 6, 7)
PLAYOFF_FINAL_SHAPE = NATIONAL_CUP_ANY[0]
PLAYOFF_FINAL_DATES = SUPER_CUP_LIKE
# the trophy ceremony ("ceremony"; every final of the world since 0.5.1, tmap_lines): the tournament of
# the base game our finals answer (fl26swiss tmap, the world file's `tmap` lines) -- a cup's final
# 30 (the shipped Copa Sudamericana's final, regulation 13; FL 2027 has no Sudamericana), a super
# cup's 31 (regulation 14's, the shipped Recopa's place beside it; FL 2027 has no row for 14 either).
# Both pass the exe's ceremony test (notes/ceremony-all-finals.md). TMAP_FIRST: the first regulation
# id no shipped competition has and the exe's map has no pair for (FL 2027 1.2: its rows end at 175,
# its 330 pairs at 175) -- a final under it is the game's own and keeps the game's answer.
CEREMONY_TOURNAMENT, CEREMONY_SUPER, TMAP_FIRST = 30, 31, 176
# the cinematics of a league's finals ("cinematics"): which final, and whether its every match takes
# the folder (a final of its own, a super cup) or only the competition's final (the national cup)
CINE_FINALS = (("cup", "final"), ("super_cup", "all"), ("final_apertura", "all"), ("final_clausura", "all"),
               ("grand_final", "all"))
CINE_MODULE = "fl26cine"
PLAYOFF_NAME_KEYS = ("playoff_apertura", "playoff_clausura", "final_apertura", "final_clausura", "grand_final")
# the grand final ("grand_final"): the two finals' winners, two legs (the default) or one match; its
# knockout row's legs mode (CompetitionRegulation +0x10 bits 9-11: 2 = every tie two legs) and the
# away goals bit, which is cleared -- level on aggregate goes to extra time and penalties
GRAND_FINAL_LEGS = {"two_legs": 2, "single": 1}
KO_LEGS_SHIFT, KO_LEGS_MASK, KO_LEGS_BOTH, AWAY_GOALS_BIT = 9, 7, 2, 1 << 24
SHARED_SLOT_REG = 49                     # shares Select Team slot 49 with the Copa Libertadores (177)
SEASON_TURN = 182                        # the season's July turn: day-of-year order starts here
# The Kick Off and Edit team lists are ordered by a fixed list of 89 slots in the exe (0x1427d5920,
# read by 0x140ead990): a slot that is not on it sorts last, after Classic Teams -- Peru on slot 49
# did (2026-09-28). fl26comptab rebuilds the list with each league of ours after the slot its
# world line names (kickoff=): the league above it, else the end of its continent's leagues in
# the shipped order (read live 2026-09-28: Europe 0..27 ending on the European cups' slot 25,
# South America 28..40 ending on the Sudamericana's 67, Asia 44..49 ending on 70). Shipped
# leagues' slots from the same reading of the parameter table.
# CONCACAF (6) goes after MLS (slot 17, in the Americas block of the exe's list: ... 99, 17, 26,
# 27, 28, 67 ...), so Mexico sits next to the USA, not behind Asia (GitHub #47)
# AFC goes after the J1 League (slot 18), the last Asian league before Other Clubs (Asia) on 70 in
# the exe's list (... 102, 119, 30, 18, 70, 22 ...), so the new Asian leagues sit with the game's
# own and the "Other" entry stays last (GitHub #38, #43); CAF and OFC follow that entry
# CONMEBOL (4) goes after Colombia (slot 99, the game's last South American league before MLS in
# that block) and after any division of the world below it, so the new South American leagues
# sit with the game's own, before MLS and CONCACAF (GitHub #38); it used to be the end of the
# block, after the Sudamericana's slot 67
KICKOFF_AFTER = {2: 25, 4: 99, 3: 18, 6: 17}     # UEFA, CONMEBOL, AFC, CONCACAF
COLOMBIA = 168
KICKOFF_OTHER = 70                        # CAF, OFC: no club list of their own, after Asia
SHIPPED_SLOT = {17: 7, 79: 50, 20: 8, 81: 52, 18: 9, 82: 53, 21: 10, 22: 12, 116: 91, 133: 114,
                19: 11, 80: 51, 117: 94, 118: 96, 50: 16, 30: 14, 29: 13, 163: 122, 67: 15, 119: 99,
                51: 17, 120: 102, 162: 119, 52: 18,
                # the league rows a division can be put under when the game's league is two
                # rows: MLS First/Second Round (51's slot), Colombia's I/II (119's slot) -- #38 --
                # and the regular season of the split leagues: Belgium 88, Denmark 105 (the first
                # two entries of the exe's list), Scotland's first phase (133's slot)
                166: 17, 167: 17, 168: 99, 169: 99, 155: 88, 147: 105, 134: 114}
UECL_CID = mkuecl.CID                    # the Conference League's competition id: no league takes it
# the league phase of the Champions League (phase 2) and Europa League (phase 1) as one group of
# 36, the shape fl26swiss.dll draws and the Conference League is cloned from (mkreshape.py)
RESHAPE = ["UEFA_CHAMPIONS_LEAGUE:2:groups:36:1:-", "UEFA_EUROPE_LEAGUE:1:groups:36:1:-"]
UNIPAR = "common/character0/model/character/uniform/team/UniformParameter.bin"
# how many kits each team has, for the kit menus (mkkits.unicolor): beside the kits file
UNICOLOR = "common/character0/model/character/uniform/team/UniColor.bin"
KIT_TEXTURES = "kit-textures.txt"
# a club id of the recipe's own (a league's "club_ids", so a kit, crest or face pack made for
# that id finds the club): above the game's last club and at most 81919, the end of the id block
# whose kits the engine names <id-65536>_ACL_ (mkkits.kit_key) -- the block the builder's own
# clubs count up in, and new clubs are added at the end of Team.bin in id order
CLUB_ID_MAX = 81919
# the game takes a club as the same club when its id & 0x23fff is (0x1414bdb20: bits 14-16 dropped),
# and the lists of 0x1412659c0 keep only the first of two such: the builder's 71580 was Nam Dinh's
# 6044, 71587 Brunei's 6051 (B63, Nissin 16.10.).  The game's own ids never meet so; a new club's
# id steps round the ones that would (ID_MASK_CLASH), an id it had at an earlier Build stays
ID_MASK = 0x23fff


def id_mask_clash(have):
    """the ids of the new-club block whose id & ID_MASK is a game club's: a new club never gets one"""
    seen = {t & ID_MASK for t in have}
    return {t for t in range(max(have) + 1 if have else 1, CLUB_ID_MAX + 1) if t & ID_MASK in seen}
COUNTRY_RULES = ("argentina", "peru", "uruguai", "paraguai", "venezuela", "bolivia", "colombia", "equador", "chile", "conmebol")   # a recipe's "country_rules": a country's own rules (tools/<name>)
# These are Studio catalog keys. Only allocated world IDs reach game tables.
NEWLIFE_TEAMS = Catalog.CLUBS


def newlife_key_kind(value):
    return Catalog.kind(value, CLUB_ID_MAX)

MARK = "fl26world.txt"                   # a folder holding one was built by this; nothing else is replaced

# the modules that read the world file, and the line each logs when it does (sider.log)
READERS = ["fl26joindll", "fl26chain", "fl26comptab", "fl26editlist", "fl26catlist",
           "fl26clubs", "fl26slotnames", "fl26swiss"]


class BuildError(Exception):
    pass


class PlanProblems(BuildError):
    """every problem plan() found, at once (jibibi, vmican 19.10.: Build stopped at the first one,
    and the next came only after it was put right): problems is [(text, where)], where says what
    to open for it -- {"league": name, "place": k}, {"league": name}, {"club": team id},
    {"players": recipe key} or {}"""

    def __init__(self, problems):
        self.problems = list(problems)
        if len(self.problems) == 1:
            text = self.problems[0][0]
        else:
            text = "%d problems:\n  " % len(self.problems) + "\n  ".join(t for t, _w in self.problems)
        super().__init__(text)


class LedgerProblems(BuildError):
    """17.11.2026 (idledger.py): a Build pinned to the id ledger of the world's last shared version
    would drop ids its careers hold -- a club, a player, a league or cup of that version is gone,
    or has another id, and the recipe's id_retire does not list it. gone: idledger.compare's
    {kind: [(id, what, why)]}; version: the ledger's version name"""

    def __init__(self, text, gone=None, version=None, mass=None):
        self.gone, self.version, self.mass = gone or {}, version, list(mass or [])
        super().__init__(text)

    def __reduce__(self):                 # Build runs in a process of its own (apart.py)
        return (LedgerProblems, (str(self), self.gone, self.version, self.mass))


def ledger_problems(gone, version, mass=None):
    """the LedgerProblems of compare's `gone`; mass: idledger.mass_losses (clubs still in the world
    that lost most of their players: retiring those is most likely wrong)"""
    import idledger
    text = ("%s would break the careers of %s: %s of that version %s gone or %s another id, and the "
            "recipe does not retire them:\n  %s\nPut them back, or retire them (Build asks; or the recipe's "
            "id_retire, with a reason) and Build again." % (
                "This Build", version or "the version shared last", idledger.summary(gone),
                "is" if sum(map(len, gone.values())) == 1 else "are",
                "has" if sum(map(len, gone.values())) == 1 else "have",
                "\n  ".join(idledger.problem_lines(gone))))
    if mass:
        text += ("\nWarning: %d club(s) still in the world lost most of their players' ids: %s. That is most "
                 "likely a squad Build did not follow, not players taken out -- check them before retiring."
                 % (len(mass), "; ".join("%s (%d of %d)" % (nm, n, had) for _t, nm, n, had in mass[:10])))
    return LedgerProblems(text, gone, version, mass)


def ledger_of(pl):
    """the id ledger a plan is pinned to (pl["id_ledger"], a path: Mod Studio's plan_of, main), or None"""
    path = pl.get("id_ledger")
    if not path:
        return None
    import idledger
    try:
        return idledger.load(path, pl.get("world"))
    except idledger.LedgerError as e:
        raise BuildError(str(e))


def say_renamed(ren, ledger, log=print):
    """review 18.11.2026: a name changed under a kept id is a rename -- or another club put in that
    place, which a career of that version would see as the old one: listed, so the author can tell.
    ren: idledger.renamed's [(team id, old name, new name)]"""
    for t, was, now in ren[:30]:
        log("  ids: club %d %s is %s now (the same id: a career of %s sees it as the same club)"
            % (t, was, now, ledger.get("version")))
    if len(ren) > 30:
        log("  ids: ... and %d more clubs with another name" % (len(ren) - 30))


def ccup_hold(plan, game_clubs):
    """rowkeep's hold for a Build that follows a version shared before: its continental cups (the
    plan's "ccup:" and "ccuppre:" cup_ids) and the clubs of the game. mato 08.12.2026 ("stara
    mjesta"): B567 moved GigaPack 1.0's AFC fill (the ACL Two from J1's 4th, not its 5th; no J1 club
    in the Challenge League), and the 3 entry ids that got another club sent its careers to Replace"""
    cids = {w["cid"] for k, w in (plan.get("cup_ids") or {}).items()
            if k.startswith(("ccup:", CCUP_PRE_KEY)) and isinstance(w, dict) and isinstance(w.get("cid"), int)}
    return (cids, set(game_clubs or ())) if cids and game_clubs else None


def keep_ledger_rows(built, ledger, layout, out, log=print, base=None):
    """08.12.2026 (test_ledger_world on k050ab: a club renamed in a world shared before went the quick
    way, its entries moved with the A-Z order, and the next export offered Replace): a Build of names
    only ends as a full Build does on a world pinned to an id ledger -- the competition tables laid out
    as that version had them (keep_rows), the plan's id_ledger_of and rows_kept of this Build"""
    import idledger, rowkeep
    built["id_ledger_of"] = {k: ledger.get(k) for k in ("version", "number", "made")}
    if layout is None:
        built.pop("rows_kept", None)
        return
    db = os.path.join(out, "common", "etc", "pesdb")
    known = rowkeep.team_ids(rowkeep.tables_dir(db, (rowkeep.TEAM,))[rowkeep.TEAM]) \
        | set(idledger.of_ledger(ledger)["clubs"])
    game = rowkeep.team_ids(rowkeep.tables_dir(base, (rowkeep.TEAM,))[rowkeep.TEAM]) if base else ()
    built["rows_kept"] = dict(keep_rows(db, layout, known, ledger.get("version"), log, ccup_hold(built, game)),
                              of={k: ledger.get(k) for k in ("version", "number", "lineage", "digest")})


def prev_layout(pl, ledger, out, log=print):
    """18.11.2026 evening (rowkeep.py, mato: an Update must never break a career of the version
    before): the rows of the competition tables of the version a Build follows (its id ledger), as
    (rows, club ids or None, where) -- its ledger's own, else the recipe's id_tables (that version's
    zip), else the world in the game when it is that version from its zip. None when there is no
    version before (the Build lays the tables out as it always did) or its rows are not known (said)"""
    if ledger is None:
        return None
    import idledger, rowkeep
    notes = []
    tables = str((pl.get("settings") or {}).get(idledger.TABLES_KEY) or "").strip() or None
    try:
        rows, teams, where = rowkeep.prev_rows(ledger, tables, out if os.path.isdir(out) else None, notes)
    except rowkeep.RowsError as e:
        raise BuildError("the recipe's %s: %s" % (idledger.TABLES_KEY, e))
    for t in notes:
        log("  " + t)
    v = ledger.get("version")
    if rows is None:
        log("  warning: rows: the order of the competition tables of %s is not known (its id ledger is of before "
            "18.11.2026 and no zip of it was given): this Build lays them out as before, so a new league or cup may "
            "move rows of %s and careers of it may not go on. Give the recipe \"%s\": the world zip of %s, and "
            "Build again" % (v, v, idledger.TABLES_KEY, v))
        return None
    log("  rows: %d competitions, %d regulations and %d entries of %s keep their places (from %s); new leagues "
        "and cups go after them" % (len(rows["competitions"]), len(rows["regulations"]), len(rows["entries"]), v, where))
    return rows, teams, where


def unlink_new_below_old(pl, layout, version, log=print):
    """an Update does not touch a league of the version before for a new league under it (rowkeep):
    the link down from it (+0x00 of its regulation row) would change a league careers of that
    version are playing. A new league that exchanges no clubs with it is not linked (p["link"]
    False, as all but one group of a set are: group_sets; the world file still says its league
    above, promote 0). One that exchanges clubs stays linked: the old league's season changes, and
    keep_rows says careers of the version before do not go on. Returns the leagues unlinked"""
    if not layout:
        return []
    rids = {r[0] for r in layout[0]["regulations"]}
    names = {p["rid"]: p["name"] for p in pl["leagues"]}
    out = []
    for p in pl["leagues"]:
        if (p.get("above") in rids and p["rid"] not in rids and p.get("link", True)
                and not int(p.get("exchange") or 0)):
            p["link"] = False
            out.append(p["name"])
            log("  rows: %s is not linked below %s in the tables: it exchanges no clubs with it, and the link would "
                "change a league careers of %s are playing" % (
                    p["name"], names.get(p["above"], "regulation %d" % p["above"]), version))
    return out


def keep_rows(db, layout, known, version, log=print, hold=None):
    """the three competition tables in `db` laid out as the version before had them (rowkeep.keep):
    its rows at their index, its entry ids for its places, the new rows after them. Written only when
    that changes them. known: the club ids of the version before (the game's and its ledger's).
    hold: ccup_hold. Returns rowkeep.summary, for the plan ("rows_kept") and the export's careers"""
    import rowkeep
    rows, teams, _where = layout
    raw, head = [], []
    for n in rowkeep.TABLES:
        with open(os.path.join(db, n), "rb") as f:
            d = f.read()
        head.append(d[:3] if d[3:8] == b"WESYS" else None)
        raw.append(rowkeep._unpack(d))
    comp, regs, ents, rep = rowkeep.keep(rows, raw[0], raw[1], raw[2], set(known) | set(teams or ()), hold)
    for n, h, old, new in zip(rowkeep.TABLES, head, raw, (comp, regs, ents)):
        if new != old:
            with open(os.path.join(db, n), "wb") as f:
                f.write(pesdb.wesys_pack(bytes(new), h) if h is not None else new)
    back = rep["back"]
    if any(back.values()):
        log("  rows: put back where %s had them: %d competitions, %d regulations, %d entries (%d new competitions, "
            "%d new regulations after them)" % (version, back["competitions"], back["regulations"], back["entries"],
                                                len(rep["new_competitions"]), len(rep["new_regulations"])))
    for line in rowkeep.lines(rep, version):
        log("  %s: rows: %s" % ("warning" if not rep["ok"] or rep["warn"] else "note", line))
    if rep["ok"]:
        log("  rows: every competition, regulation and entry of %s is where it was: careers of it go on (%d new "
            "competitions, only in a new Master League)" % (version, len(rep["new_competitions"])))
    else:
        log("  warning: rows: careers of %s do not go on in this world: Install offers its players Replace" % version)
    return rowkeep.summary(rep)


class _Below(BuildError):
    """a league under one that has a problem already: left out, not reported again"""


def club_label(info, tid):
    """a club of the game as Build's messages name it: its name and its team id, both (mato
    21.10.: the ids stay visible everywhere)"""
    name = (info["clubs"].get(tid) or ("",))[0]
    return "%s (%d)" % (name, tid) if name else "club %d" % tid


def problem_where(text, leagues):
    """what a problem's text is about, for Go there: a league of the recipe and a place in it
    ("Liga 2, club 4: ..."), a league ("Liga 2: ..."), the players of a club ("players of 101",
    "players of Liga 2/3"), or {}"""
    m = re.match(r"(?:players|manager|home stadium) of (.+?)(?::|, (?:new )?player)", text)
    if m:
        return {"players": m.group(1)}
    for nm in sorted(leagues, key=len, reverse=True):
        if text.startswith(nm + ", club "):
            m = re.match(r"\d+", text[len(nm) + 7:])
            if m:
                return {"league": nm, "place": int(m.group(0)) - 1}
        if text.startswith(nm + ":") or text.startswith(nm + " "):
            return {"league": nm}
    m = re.search(r"\((\d+)\)", text)            # a club of the game, "Fortaleza (1712)"
    if m:
        return {"club": int(m.group(1))}
    return {}


def _problem(errs, names, text):
    errs.append((text, problem_where(text, names)))


def stale_swaps(recipe, base):
    """the recipe's swaps (edits.swaps) that the game's tables have made out of date: the two
    clubs play in the same league there now (jibibi 19.10.: Fortaleza and Remo, swapped in a
    world made before, are both in the game's Serie A of the update). Build leaves them out and
    says so instead of stopping. [(pair, note)]"""
    pairs = (recipe.get("edits") or {}).get("swaps") or []
    if not pairs:
        return []
    info = game_info(base)
    out = []
    for pair in pairs:
        try:
            a, b = (int(x) for x in pair)
        except (TypeError, ValueError):
            continue
        lg = info["league_of"].get(a)
        if a != b and lg is not None and lg == info["league_of"].get(b):
            out.append((pair, "the swap of %s and %s is left out: the game's tables have both in the same league "
                              "now (remove it on Leagues to stop this note)" % (club_label(info, a), club_label(info, b))))
    return out


def squads_cut(said):
    """(clubs given a squad, new clubs) when mkplayers' output says the player cap left it room
    for only some of the new clubs; None when every club got one"""
    m = re.search(r"so (\d+) of the (\d+) new clubs get squads", said or "")
    return (int(m.group(1)), int(m.group(2))) if m else None


def call(mod, args):
    """run a tool's main() in this process (so the frozen .exe needs no Python), return its output"""
    old, buf = sys.argv, io.StringIO()
    sys.argv = [mod.__name__ + ".py"] + [str(a) for a in args]
    try:
        with contextlib.redirect_stdout(buf):
            rc = mod.main()
    except SystemExit as e:
        raise BuildError("%s: %s\n%s" % (mod.__name__, e, buf.getvalue()))
    finally:
        sys.argv = old
    if rc:
        raise BuildError("%s returned %s\n%s" % (mod.__name__, rc, buf.getvalue()))
    return buf.getvalue()


def base_dir(opt=None):
    try:
        return fl26world.base_dir(opt)
    except SystemExit as e:
        raise BuildError(str(e))


_FORMATIONS = {}


def formations(base):
    """[{label, name, club, places, clubs}] -- the formations the game's clubs use, most used
    first (mktactics.catalogue, labels naming a club where two shapes share a name); [] when the
    tables have no Tactics.bin"""
    key = os.path.normcase(os.path.abspath(base))
    if key not in _FORMATIONS:
        import mktactics
        try:
            rows, forms, _h = mktactics.read(base)
        except (OSError, ValueError, AssertionError):
            _FORMATIONS[key] = []
        else:
            names = {t: n for t, (n, _a) in game_clubs(base).items()}
            raw = pesdb.wesys_unpack(open(os.path.join(base, "Team.bin"), "rb").read())
            national = {int.from_bytes(raw[o + W.T_ID:o + W.T_ID + 4], "little")
                        for o in range(0, len(raw), W.T_REC) if raw[o + T_NATIONAL] & 0x80}
            _FORMATIONS[key] = mktactics.catalogue(rows, forms, names, skip=national)
    return _FORMATIONS[key]


def formation_club(base, want):
    """the club of the game whose tactics give formation `want` (a label or a club id), or None"""
    w = str(want or "").strip()
    for e in formations(base):
        if w == e["label"]:
            return e["club"]
    if w.isdigit() and any(e["club"] == int(w) for e in formations(base)):
        return int(w)
    if w.isdigit():
        return int(w) if int(w) in tactic_clubs(base) else None
    return None


_TACTIC_CLUBS = {}


def tactic_clubs(base):
    """the ids of the clubs with tactics in the tables, read once as formations is: per club it
    read the whole of Tactics.bin, 2843 times for _FL26Megapack, a minute of plan and one of Build
    (mato 09.11.)"""
    try:                                  # the tables unpacked again: read again
        key = (os.path.normcase(os.path.abspath(base)),) + stat_of(os.path.join(base, "Tactics.bin"))
    except OSError:
        key = None
    if key not in _TACTIC_CLUBS:
        import mktactics
        rows, _f, _h = mktactics.read(base)
        _TACTIC_CLUBS[key] = frozenset(c for _k, c, _s in rows)
    return _TACTIC_CLUBS[key]


def known_formations(p, base, name):
    """B105: a formation these tables do not have (a league from a pack made over other tables)
    stops nothing: it goes, and the clubs play the one their squad fits ("Picked from each club's
    squad"). Returns the notes for the log."""
    notes = []
    if p["formation"] and formation_club(base, p["formation"]) is None:
        notes.append("%s: no formation %r in these tables -- each club plays the one its squad fits"
                     % (name, p["formation"]))
        p["formation"] = ""
    for i, f in enumerate(p["club_formations"]):
        if f and formation_club(base, f) is None:
            notes.append("%s: club %d's formation %r is not in these tables -- it plays the one its squad fits"
                         % (name, i + 1, f))
            p["club_formations"][i] = ""
    return notes


def club_formations(pl):
    """{new club id: formation} of the clubs that have one"""
    out = {}
    for p in pl["leagues"]:
        own = p.get("club_formations") or []
        gp = game_places(p)
        for k, t in enumerate(p.get("teams") or []):
            if k in gp:                      # a club of the game keeps its own tactics
                continue
            f = (own[k] if k < len(own) else "") or p.get("formation") or ""
            if f:
                out[t] = f
    return out


def cpk_key(path):
    """the order the game layers download\\data_s*.cpk in, for sorted(): data_s2526, a, b, c, d,
    then the 2.2 update's data_s25262b -- the alphabet puts "25262b" before "2526b", so its
    tables (the newest) would be covered by the older ones (13.10.)"""
    m = re.match(r"data_s(\d{4})(\d*)([a-z]*)\.cpk$", os.path.basename(path).lower())
    if not m:
        return (1, 0, 0, os.path.basename(path).lower())
    return (0, int(m.group(1)), int(m.group(2) or 0), m.group(3))


# the season archives: data_s2526* in FL26, data_s2627* in FL27 (31.10.; the same tables)
SEASON_CPKS = ("data_s2526*.cpk", "data_s2627*.cpk")


def season_cpks(download):
    """the game's season archives in download, in the order the game layers them"""
    found = []
    for pat in SEASON_CPKS:
        found += glob.glob(os.path.join(download, pat))
    return sorted(found, key=cpk_key)


KIT_TEXTURES_FEW = 100     # a whole game has thousands (FL27: 2471)


def unpack_tables(game, out, log=print):
    """unpack the game's tables (download/data_s2526*.cpk and the update's data_extra*.cpk, the
    later ones over the earlier, as the game layers them) into <out>; returns the folder with
    Team.bin -- the --base of the rest"""
    import cpkread
    cpks = season_cpks(os.path.join(game, "download"))
    if not cpks:
        raise BuildError("no download/data_s2526*.cpk (FL27: data_s2627*.cpk) in %s -- is that the game folder?" % game)
    # the update's tables ("National selection 2.2") go over the ones above, as the game layers
    # them: an edit file made for the updated database matches what we unpack then (#75, #63)
    cpks += sorted(glob.glob(os.path.join(game, "download", "data_extra*.cpk")))
    data = sorted(glob.glob(os.path.join(game, "Data", "*.cpk")))
    toc = {}
    for c in data + cpks:
        try:
            toc[c] = cpkread.names(c)
        except (OSError, ValueError, KeyError) as e:
            toc[c] = []
            # B527 (rin_10, 23.11.2026): a Data archive the program cannot read was skipped
            # without a word, and Build then had 7 kit textures of 2471 to lend from
            log("  %-20s cannot be read (%s) -- skipped" % (os.path.basename(c), e))
    # the kits file of the game as it came (Data\*.cpk) under the download's: FL26 1.0 without
    # the game's updates has none in download\, and Build then drew no kit (B153)
    for c in data:
        if UNIPAR in toc[c]:
            cpkread.extract(c, out, [UNIPAR])
            log("  %-20s the kits file (UniformParameter.bin)" % os.path.basename(c))
        if UNICOLOR in toc[c]:
            cpkread.extract(c, out, [UNICOLOR])
    for c in cpks:
        if UNICOLOR in toc[c]:
            cpkread.extract(c, out, [UNICOLOR])
        n = cpkread.extract(c, out, ["common/etc/pesdb/", UNIPAR])
        log("  %-20s %d tables" % (os.path.basename(c), n))
    base = os.path.join(out, "common", "etc", "pesdb")
    if not os.path.exists(os.path.join(base, "Team.bin")):
        raise BuildError("the archives held no Team.bin")
    # the kit textures the game has: a kit lent without its texture shows as a blank one
    import re
    tex = set()
    for c in data + cpks:
        tex |= {m for n in toc[c] for m in re.findall(r"(u\d{4,5}[a-z]\d)\.ftex", n)}
    with open(os.path.join(out, KIT_TEXTURES), "w") as f:
        f.write("".join("%s.ftex\n" % t for t in sorted(tex)))
    log("  %d kit textures" % len(tex))
    if len(tex) < KIT_TEXTURES_FEW:
        # FL27's are all in Data\dt34_g4.cpk (2471): a game folder missing it gives Build next
        # to no kit to lend (B527)
        log("  WARNING: only %d kit textures -- the game's Data folder looks incomplete (FL 2027: "
            "Data\\dt34_g4.cpk, about 1.9 GB). Repair or reinstall the game, then unpack again."
            % len(tex))
    rec = _table_cpks(game)
    rec[UNIPAR_SEEN] = [int(os.path.exists(os.path.join(out, UNIPAR.replace("/", os.sep)))), 0]
    with open(os.path.join(out, UNPACKED), "w", encoding="utf-8") as f:
        json.dump(rec, f, indent=1)
    return base


UNPACKED = "fl26-unpacked.json"        # the archives an unpack read: {file name: [size, mtime]}
UNIPAR_SEEN = "UniformParameter.bin"   # in UNPACKED: [1, 0] when that unpack found the kits file (B153)


def _table_cpks(game):
    d = os.path.join(game, "download")
    return {os.path.basename(c): [os.path.getsize(c), int(os.path.getmtime(c))]
            for c in season_cpks(d) +
            sorted(glob.glob(os.path.join(d, "data_extra*.cpk")))}


def tables_stale(game, out):
    """why the tables unpacked into <out> are older than the game's archives, or None: a game
    update added or changed a data_*.cpk since (GitHub #63: tables without the update's
    data_extra changed the starting elevens of the game's clubs). An unpack of an older Mod
    Studio left no record; it counts as stale (B328)."""
    try:
        now = _table_cpks(game)
    except OSError:
        return None
    if not now or not os.path.isdir(out):
        return None
    try:
        was = json.load(open(os.path.join(out, UNPACKED), encoding="utf-8"))
    except (OSError, ValueError):
        # B328 (05.11.): with no record nothing tells which archives that unpack read, so it
        # counts as stale whatever the game has now. Only a data_extra counted before: tables
        # unpacked from FL26 1.3 by 0.1.7 or older stayed in use after the game's 2.2 update
        # (data_s25262*, players up to 183693, not 179672) and Build never asked
        if not os.path.exists(os.path.join(out, "common", "etc", "pesdb", "Team.bin")):
            return None
        return "unpacked by an older Mod Studio, before the game's update archives were read"
    if UNIPAR_SEEN not in was and not os.path.exists(os.path.join(out, UNIPAR.replace("/", os.sep))):
        # unpacked by 0.2.4 or older from FL26 1.0 without the game's updates: no kits file (B153)
        return "unpacked without the game's kits file (UniformParameter.bin)"
    new = [k for k in now if k not in was]
    changed = [k for k in now if k in was and list(was[k]) != now[k]]
    if new or changed:
        return "the game was updated since (%s)" % ", ".join(new + changed)
    return None


def tables_root(base):
    """the unpack folder that holds <base> (…/common/etc/pesdb), or None"""
    parts = os.path.normpath(base).split(os.sep)
    return os.sep.join(parts[:-3]) if parts[-3:] == ["common", "etc", "pesdb"] else None


def kits_file(base):
    """the game's UniformParameter.bin for the tables in <base>, or None: in the unpack folder that
    holds them, else in a folder above <base> -- your own tables over the game's (Settings > Use
    another tables folder) sit in ...-with-your-database/pesdb with the game's kits file beside
    it (B143: there Build drew no kit at all)"""
    d = os.path.normpath(base)
    for _up in range(4):
        f = os.path.join(d, UNIPAR.replace("/", os.sep))
        if os.path.isfile(f):
            return f
        up = os.path.dirname(d)
        if up == d:
            break
        d = up
    return None


# kits files to fall back on when the tables folder has none beside it: Mod Studio puts the
# game's unpacked one here (APPDIR	ables)
KITS_FALLBACK = []


def kits_for(base, game):
    """the kits file Build draws the new clubs' kits from: the one beside the tables (kits_file),
    else the game's unpacked one, else the one of the mod sider.ini serves first. B218
    (Aleperfe87 23.10.): with a whole database mod in livecpk as the tables folder there was
    none beside it, and the world got no kits file, so its new clubs were "unlicensed" and
    wore no kit"""
    k = kits_file(base)
    if k:
        return k
    for f in KITS_FALLBACK:
        if os.path.isfile(f):
            return f
    over = other_uniforms(game)
    return over[-1] if over else None


def load_recipe(path):
    r = bigjson.load(open(path, encoding="utf-8"))
    if not r.get("world", "").startswith("_FL26"):
        raise BuildError("the world name must start with _FL26 (sider.ini roots are found by it)")
    r.setdefault("leagues", [])
    if not r["leagues"] and not has_edits(r):
        raise BuildError("the recipe adds no league and changes nothing")
    return r


def has_edits(r):
    """whether the recipe changes anything Build writes: the edit tab, the players, or a
    recipe-level key plan() reads. A false uecl or caf_super_cup turns one off, so it counts
    too. uefa_rank does not: applying it writes europe/game_europe/uefa_seed, the ones Build
    reads."""
    e = r.get("edits") or {}
    import lbplayers
    lbplayers.SQUAD = SQUAD                # a new club's places: the squads Build makes
    return bool(e.get("leagues") or e.get("clubs") or e.get("competitions") or e.get("swaps")) \
        or lbplayers.has_players(r) \
        or bool(r.get("game_cups") or r.get("game_europe") or r.get("conmebol_associations") or r.get("uefa_seed") or r.get("uefa_suppressed") or r.get("uefa_replaced")
                or r.get("preseason_cups") or r.get("ccup_names") or r.get("ccup_logos")
                or any((r.get("europe_first") or {}).values())
                or r.get("uecl_name") or r.get("uecl_logo") or r.get("caf_super_cup_logo")
                or r.get("samerica_super_cup_logo") or r.get("samerica_super_cup_first")
                or r.get("saudi_august") or r.get("game_seasons") or r.get("editable_kits") or r.get("squad") or r.get("country_order")
                or r.get("conmebol") or r.get("continental_emblems") or r.get("confederation_logos")
                or r.get("country_rules")) or "concacaf" in r \
        or league_navigation(r) == "classic" \
        or bool(r.get(membership.FIELD)) \
        or r.get("uecl") is False or r.get("caf_super_cup") is False or r.get("samerica_super_cup") is False


# ---- what the game already has: its leagues and clubs, for the edit tab ----

def text(b):
    b = bytes(b).split(bytes(1))[0]
    try:
        return b.decode("utf-8")
    except UnicodeDecodeError:
        return b.decode("latin-1")


def game_leagues(base):
    """[(reg id, competition id, name, [team ids])] of every league in the tables -- the
    regulations of type 4 that are not a split phase, with the clubs entered in them"""
    comp, regs, ents = (M.load(base, n) for n in
                        ("Competition.bin", "CompetitionRegulation.bin", "CompetitionEntry.bin"))
    by_cid = {}
    for i in range(len(ents) // M.ENT):
        e = ents[i * M.ENT:(i + 1) * M.ENT]
        by_cid.setdefault(M.ent_cid(e), []).append((e[M.E_ORDER], int.from_bytes(e[M.E_TEAM:M.E_TEAM + 4], "little")))
    out, seen = [], set()
    for i in range(len(regs) // M.REG):
        g = regs[i * M.REG:(i + 1) * M.REG]
        if g[M.R_TYPE] not in (4, fl26world.SPLIT_TOTAL) or fl26world.fmt(g) in (fl26world.F_REGULAR,) + fl26world.F_GROUPS:
            continue
        cid = M.reg_cid(g)
        if cid in seen:
            continue
        seen.add(cid)
        teams = [t for _, t in sorted(by_cid.get(cid, []))]
        if teams:                            # "League 0" has none: nothing to show or change
            out.append((u16(g, M.R_ID), cid, text(g[M.R_NAME:M.R_NAME + M.NAME_SLOT]), teams))
    return sorted(out, key=lambda x: x[2].lower())


def game_season_totals(regrow):
    """{total: [halves, first first]} of the game's seasons of two tournaments -- Colombia's
    Liga BetPlay DIMAYOR (119 = 168 + 169) and the MLS (51 = 166 + 167): a regulation of type 5
    whose halves (type 4, format 7 and 8) name it at +0x06. game_leagues lists only the first
    half of each (one per competition); a place given to the total goes by the whole season's
    table (the world file's seasonsum line), one given to a half by that half's table alone"""
    halves = {}
    for r, g in sorted(regrow.items()):
        if g[M.R_TYPE] == 4 and fl26world.fmt(g) in fl26world.F_SEASON_HALVES:
            t = u16(g, 0x06)
            if t in regrow and regrow[t][M.R_TYPE] == fl26world.SEASON_TOTAL and M.get_tier(regrow[t]) == 1:
                halves.setdefault(t, []).append((fl26world.fmt(g), r))
    return {t: [r for _f, r in sorted(v)] for t, v in halves.items() if len(v) >= 2}


def game_season_halves(base):
    """{total: [names of its halves]} of game_season_totals, read from the tables in base (the
    European places dialog's hint)"""
    regs = M.load(base, "CompetitionRegulation.bin")
    regrow = {u16(regs, i * M.REG + M.R_ID): regs[i * M.REG:(i + 1) * M.REG] for i in range(len(regs) // M.REG)}
    return {t: [text(regrow[h][M.R_NAME:M.R_NAME + M.NAME_SLOT]) for h in hs]
            for t, hs in game_season_totals(regrow).items()}


def game_place_leagues(base, regrow):
    """{reg id: name} of the leagues of the game a continental place can be given to: game_leagues'
    and the seasons of two tournaments as a whole (game_season_totals)"""
    tops = {r: n for r, _c, n, _t in game_leagues(base)}
    for t in game_season_totals(regrow):
        tops[t] = text(regrow[t][M.R_NAME:M.R_NAME + M.NAME_SLOT])
    return tops


def qualification_regulation_id(key):
    """Read a game_europe key without changing its spelling in the recipe."""
    try:
        return int(str(key))
    except ValueError:
        return None


def stale_game_europe(ge, tops):
    """(kept, dropped): ge without the keys whose regulation the tables do not have.

    A key the recipe spells with a non-number is kept -- game_europe() raises its own error for
    it. tops is the dict or set of regulation ids the game's tables have. The kept dict is new;
    the keys keep their spelling and the values are not changed."""
    kept, dropped = {}, []
    for key, value in (ge or {}).items():
        rid = qualification_regulation_id(key)
        if rid is not None and rid not in tops:
            dropped.append(rid)
            continue
        kept[key] = value
    return kept, sorted(dropped)


def season_sums(recipe, regrow):
    """[[total, half, ...]] of the seasons of two tournaments the recipe's game_europe gives
    places to as a whole -- the world file's seasonsum lines"""
    ge = recipe.get("game_europe") or {}
    totals = game_season_totals(regrow)
    given = {qualification_regulation_id(k) for k, rows in ge.items() if rows}
    return [[t] + totals[t] for t in sorted(totals) if t in given]


def seasonsum_lines(pl):
    """the world file's `seasonsum <total> parts=<half>,<half>` lines (fl26swiss ssum_of)"""
    return ["seasonsum %d parts=%s" % (e[0], ",".join(str(h) for h in e[1:]))
            for e in pl.get("season_sums") or [] if len(e) > 1]

def game_clubs(base):
    """{team id: (name, short name)} of Team.bin"""
    raw = pesdb.wesys_unpack(open(os.path.join(base, "Team.bin"), "rb").read())
    out = {}
    for i in range(len(raw) // W.T_REC):
        r = raw[i * W.T_REC:(i + 1) * W.T_REC]
        out[int.from_bytes(r[W.T_ID:W.T_ID + 4], "little")] = (
            text(r[W.T_NAME:W.T_NAME + W.T_NAME_LEN]), text(r[W.T_ABBR:W.T_ABBR + W.T_ABBR_LEN]))
    return out


T_NATIONAL = 0x53                           # top bit set on the 144 national teams, never on a club


def national_teams(base):
    """the team ids of Team.bin's national teams"""
    raw = pesdb.wesys_unpack(open(os.path.join(base, "Team.bin"), "rb").read())
    return {int.from_bytes(raw[o + W.T_ID:o + W.T_ID + 4], "little")
            for o in range(0, len(raw), W.T_REC) if raw[o + T_NATIONAL] & 0x80}
T_COUNTRY = 0x46                            # the country: 9 bits from bit 2 (lbplayers.T_COUNTRY, clubnation.py)
T_POOL = 0x4f                               # high nibble: the game's "Other ..." group the club is filed in at
                                            # boot (2 Other European, 6 Other Latin American, 7 Africa, 0 none)


def game_others(base, leagues):
    """(national team ids, other club ids): the teams in no league -- the game's "Others"
    sections, clubs that only play a cup or a continental competition, or nothing at all"""
    raw = pesdb.wesys_unpack(open(os.path.join(base, "Team.bin"), "rb").read())
    inl = {t for *_, ts in leagues for t in ts}
    nat, other = [], []
    for i in range(len(raw) // W.T_REC):
        r = raw[i * W.T_REC:(i + 1) * W.T_REC]
        tid = int.from_bytes(r[W.T_ID:W.T_ID + 4], "little")
        if tid not in inl:
            (nat if r[T_NATIONAL] & 0x80 else other).append(tid)
    return sorted(nat), sorted(other)


# the recipe's own keys that plan() reads in another form, or not at all (the UEFA ranking, the
# order of the League list, NewLife's bookkeeping, what came from which league package): the plan
# keeps them as the recipe had them ("settings"), so recipe_from_plan gives them back exactly and a
# world made editable again builds the same (0.2.4, editing a ready world)
RECIPE_SETTINGS = ("zones",          # the regions of each country (zone_problems, zone_homes)
                   "game_europe", "uefa_seed", "uefa_rank", "uefa_off", "uefa_suppressed", "uefa_replaced", "europe_first", "game_cups", "preseason_cups",
                   "ccup_names", "ccup_logos", "caf_super_cup", "caf_super_cup_logo", "cup_draw",
                   "country_order", "game_seasons", "saudi_august", "newlife_ids", "newlife_game", "newlife_requirements", "newlife_safety",
                   "league_order", "packs", "conmebol", "conmebol_associations", "samerica_super_cup",
                   "samerica_super_cup_logo", "samerica_super_cup_first", "sudamericana_calendar",
                   "conmebol_days",
                   "concacaf", "continental_emblems", "confederation_logos", "in_game_league_navigation",
                   "id_retire", "pack_version", "id_lineage",    # idledger.py: the ids that may go, the version name
                   "id_not_lineages", "id_ledger",   # id_ledger: absolute (idledger.absolute_ledger), review 3
                   "id_tables",       # the zip of the version shared last, for its rows (rowkeep.prev_rows)
                   membership.FIELD, # versioned league membership movements
                   "notice",          # the author's words for whoever installs the world's zip (export: NOTICE.txt)
                   "club_world_cup",  # International > Club World Cup of 32 (cwc_config)
                   "country_rules")   # a country's own rules after the build (23.11.2026: ["argentina"], tools/argentina)


# ---- the Club World Cup of 32 (Leagues > More > Club World Cup) ----
# recipe "club_world_cup": {"on": true, "every": 4, "first": 2029, "keep_old": true,
#   "old_name": "Intercontinental Cup", "replace": "super:<league>" | "cup:<league>" |
#   "gsuper:<code>" | "glcup:<code>" | null, "logo": <picture> | null}
# logo: the Club World Cup of 32's emblem (competition 1); none keeps the game's. The
# Intercontinental's is the game's Club World Cup's, edits.competitions["1"].logo (Cups >
# International and Competition Names): with the cup of 32 on it goes to the Intercontinental's
# id (picture_jobs), and with none the Intercontinental wears the game's own emblem of
# competition 1 from the person's install.
# on: competition 1 becomes the 2025 format (mkcwc.reshape: eight groups of four, a knockout of
# sixteen on a free regulation id), played in June of every <every>-th year from <first>
# (fl26swiss.dll, the world file's cwc32 line). keep_old: the shipped four-club cup is copied
# onto a competition of its own (mkcwc.intercontinental) and keeps being played every December
# with the game's four entrants. A world with no free competition id gives it the ids of a cup
# it no longer builds: `replace` names that cup (the dialog unticks it in the recipe).
CWC_KEY_KO, CWC_KEY_IC = "cwc:club_world_cup", "cwc:intercontinental"
CWC_EVERY_MAX = 8
CWC_OLD_NAME = "Intercontinental Cup"
# the default name in either language (recipes before 17.11. hold the Portuguese one): a default
# name is written per language, a name of the user's in every language
CWC_OLD_NAMES = {"Intercontinental Cup", "Copa Intercontinental"}
CWC_IC_LATIN = "Copa Intercontinental"
CWC_PT_NAME = "Copa do Mundo de Clubes"
# regulation name slots (mkleague.name_at): 2 Latin-American Spanish, 4 English, 7 Spanish,
# 8 Portuguese, 9 the internal code, 10 Brazilian Portuguese
SLOTS_ES_PT, SLOTS_PT = (2, 7, 8, 10), (8, 10)


def cwc_localize(regs, ic_cid, ic_reg, old_name):
    """names per language: the Club World Cup's Portuguese slots "Copa do Mundo de Clubes" (only
    where they still hold the English name), the Intercontinental "Intercontinental Cup" with
    "Copa Intercontinental" in Spanish and Portuguese when it has the default name"""
    def slot(o, k):
        return bytes(regs[o + M.name_at(k):o + M.name_at(k) + M.NAME_SLOT]).split(b"\0")[0]
    for i in range(len(regs) // M.REG):
        o = i * M.REG
        if M.reg_cid(regs, o) == 1:
            en = slot(o, 4)
            for k in SLOTS_PT:
                if slot(o, k) in (en, b""):
                    M.put(regs, o + M.name_at(k), CWC_PT_NAME, M.NAME_SLOT)
        elif ic_reg and M.reg_cid(regs, o) == ic_cid and u16(regs, o + M.R_ID) == ic_reg \
                and old_name in CWC_OLD_NAMES:
            M.put_names(regs, o, CWC_OLD_NAME, skip=(NAME_CODE_SLOT,))
            for k in SLOTS_ES_PT:
                M.put(regs, o + M.name_at(k), CWC_IC_LATIN, M.NAME_SLOT)
    return regs


def cwc_config(recipe):
    """the recipe's club_world_cup, checked and with its defaults; None when it is off"""
    c = (recipe or {}).get("club_world_cup")
    if not isinstance(c, dict) or not c.get("on"):
        return None
    try:
        every = int(c.get("every", 4))
        first = int(c.get("first", 2029))
    except (TypeError, ValueError):
        raise BuildError("Club World Cup: every and first must be numbers")
    if not 1 <= every <= CWC_EVERY_MAX:
        raise BuildError("Club World Cup: every %d years -- 1 to %d" % (every, CWC_EVERY_MAX))
    if not 2000 <= first <= 2200:
        raise BuildError("Club World Cup: the first one in %d -- a year from 2000 to 2200" % first)
    keep = bool(c.get("keep_old", True))
    name = (c.get("old_name") or "").strip() or CWC_OLD_NAME
    return {"every": every, "first": first, "keep_old": keep, "old_name": name,
            "replace": (c.get("replace") or None) if keep else None, "logo": c.get("logo") or None}


def cwc_last_key(replace):
    """the plan's cup_ids key of a cup the Intercontinental replaces (cwc_replaceable's keys)"""
    kind, _, name = (replace or "").partition(":")
    if kind == "glcup":
        return "ccup:" + name
    return replace or ""


def cwc_pins(prev_cups, last_ids, cfg):
    """the cups' ids of the last Build for this one, with the Club World Cup's: none when it is
    off, the Intercontinental's only when it is kept -- and, the first time, the ids of the cup
    it replaces (cfg["replace"], unticked in the recipe and so gone from prev_cups)"""
    out = {k: v for k, v in prev_cups.items() if not k.startswith("cwc:")}
    if not cfg:
        return out
    if isinstance(last_ids.get(CWC_KEY_KO), dict):
        out[CWC_KEY_KO] = last_ids[CWC_KEY_KO]
    if cfg["keep_old"]:
        mine = last_ids.get(CWC_KEY_IC)
        if not isinstance(mine, dict) and cfg.get("replace"):
            was = last_ids.get(cwc_last_key(cfg["replace"]))
            mine = {f: was[f] for f in ("cid", "reg") if isinstance(was, dict) and isinstance(was.get(f), int)}
            out.pop(cwc_last_key(cfg["replace"]), None)
        if isinstance(mine, dict) and mine:
            out[CWC_KEY_IC] = mine
    return out


def cwc_replaceable(recipe, last_ids=None):
    """[(group, key, name, cid or None)] of the cups this world builds that the Intercontinental
    can take the place of: group "cup" or "super". last_ids: the plan's cup_ids of the last Build"""
    last_ids = last_ids or {}
    out = []
    for L in (recipe or {}).get("leagues") or []:
        if L.get("others"):
            continue
        nm = (L.get("name") or "").strip()
        if not nm:
            continue
        if L.get("cup"):
            out.append(("cup", "cup:" + nm, (L.get("cup_name") or "").strip() or nm + " Cup",
                        (last_ids.get("cup:" + nm) or {}).get("cid")))
            if L.get("supercup"):
                out.append(("super", "super:" + nm, (L.get("supercup_name") or "").strip() or nm + " Super Cup",
                            (last_ids.get("super:" + nm) or {}).get("cid")))
    for g in (recipe or {}).get("game_cups") or []:
        r = g.get("league")
        if not isinstance(r, int):
            continue
        if g.get("super_cup"):
            code = "FL_G%03d_SCUP" % r
            out.append(("super", "gsuper:" + code, (g.get("super_name") or "").strip() or "Super Cup (league %d)" % r,
                        (last_ids.get("gsuper:" + code) or {}).get("cid")))
        if g.get("league_cup"):
            code = "FL_G%03d_LCUP" % r
            out.append(("cup", "glcup:" + code,
                        (g.get("league_cup_name") or "").strip() or "League Cup (league %d)" % r,
                        (last_ids.get("ccup:" + code) or {}).get("cid")))
    return out


def cwc_untick(recipe, key):
    """take the cup `key` (cwc_replaceable) out of the recipe: it is no longer built, and the
    Intercontinental gets its ids. True when something changed"""
    kind, _, name = (key or "").partition(":")
    for L in recipe.get("leagues") or []:
        nm = (L.get("name") or "").strip()
        if kind == "cup" and nm == name and L.get("cup"):
            L["cup"] = False
            L["supercup"] = False
            return True
        if kind == "super" and nm == name and L.get("supercup"):
            L["supercup"] = False
            return True
    for g in recipe.get("game_cups") or []:
        r = g.get("league")
        if kind == "gsuper" and isinstance(r, int) and name == "FL_G%03d_SCUP" % r and g.get("super_cup"):
            g["super_cup"] = False
            return True
        if kind == "glcup" and isinstance(r, int) and name == "FL_G%03d_LCUP" % r and g.get("league_cup"):
            g["league_cup"] = False
            return True
    return False


# The Club World Cup's confederations whose continental cups only Build makes (fl26world.CCUPS
# numbers): the UEFA's, CONMEBOL's and the AFC's are the game's and in every world. A world
# without them has no titles and no ranking points for that confederation (fl26swiss
# cwc_quota_field): its places go to the best clubs of the whole ranking not yet in, the OFC's
# to the AFC first (the user's rule, 2026-11-21).
CWC_BUILT_CONFEDS = (("CAF", 4, (6, 7)), ("CONCACAF", 4, (13,)), ("OFC", 1, (14,)))


def integrated_champions_cup(pl):
    """whether the plan has the integrated CONCACAF Champions Cup (format concacaf27, #172): it is
    not one of the plan's ccups but concacaf_integration's champions_cup, made by build_concacaf
    when its access is ready (B612, antonimus_ 10.12.2026: the Club World Cup page gave CONCACAF
    0 of 4 places and the CONCACAF ranking stayed empty)"""
    access = (pl.get("concacaf_integration") or {}).get("access") or {}
    return bool((access.get("champions_cup") or {}).get("ready"))


def cwc_short_confeds(pl):
    """[(confederation, places)] the Club World Cup gives that this plan has no continental cup
    for (pl: a plan, its ccups and the integrated CONCACAF Champions Cup)"""
    have = {c.get("number") for c in pl.get("ccups") or []}
    if integrated_champions_cup(pl):
        have.add(concacaf.TARGET)
    return [(name, n) for name, n, cups in CWC_BUILT_CONFEDS if not have & set(cups)]


def cwc_short_text(short):
    """the warning of cwc_short_confeds, one sentence per confederation ("" when none)"""
    out = []
    for name, n in short:
        where = ("the AFC" if name == "OFC"
                 else "the best clubs of the whole ranking not yet in, whatever their confederation")
        out.append("No %s continental cup in this world: %s to %s."
                   % (name, "its %d places go" % n if n > 1 else "its place goes", where))
    return " ".join(out)


def club_world_cup(pl, root, db, log=print):
    """the Club World Cup of 32 (and the old one kept as the Intercontinental) into the world's
    tables in <db>; returns the world file's cwc32 line"""
    cfg = pl.get("club_world_cup")
    if not cfg:
        return []
    import mkcwc
    comp, regs, ents = (M.load(db, n) for n in
                        ("Competition.bin", "CompetitionRegulation.bin", "CompetitionEntry.bin"))
    _c, kregs = pinned_ids(pl, db, CWC_KEY_KO)
    kregs = [r for r in kregs if 175 < r < 1024]
    if not kregs:
        raise out_of_ids("the Club World Cup")
    ko = kregs[0]
    ic_cid = ic_reg = 0
    if cfg["keep_old"]:
        cids, iregs = pinned_ids(pl, db, CWC_KEY_IC)
        iregs = [r for r in iregs if r != ko and 1 < r < 1024]
        if not cids or not iregs:
            raise BuildError("no free competition id for %s (the old Club World Cup) -- the world has all "
                             "the competitions the game takes. Pick a cup for it to take the place of in "
                             "My world > Leagues > More > Club World Cup, or untick \"Keep the old Club World "
                             "Cup\" there" % cfg["old_name"])
        ic_cid, ic_reg = cids[0], iregs[0]
        try:
            mkcwc.intercontinental(comp, regs, ents, ic_cid, ic_reg, cfg["old_name"])
        except SystemExit as e:
            raise BuildError("%s: %s" % (cfg["old_name"], e))
        pl.setdefault("cup_ids", {})[CWC_KEY_IC] = {"cid": ic_cid, "reg": ic_reg}
    said = []
    try:
        regs = mkcwc.reshape(regs, ko, log=said.append)
    except SystemExit as e:
        raise BuildError("Club World Cup of 32: %s" % e)
    pl.setdefault("cup_ids", {})[CWC_KEY_KO] = {"reg": ko}
    regs = cwc_localize(bytearray(regs), ic_cid, ic_reg, cfg["old_name"])
    with contextlib.redirect_stdout(io.StringIO()):
        M.write_tables(root, comp, regs, ents)
    log("  Club World Cup of 32: groups on regulation 1 (1025..8193), knockout on regulation %d, "
        "played in June every %d year(s) from %d" % (ko, cfg["every"], cfg["first"]))
    if ic_reg:
        log("  %s (the old Club World Cup, every December): competition %d, regulation %d"
            % (cfg["old_name"], ic_cid, ic_reg))
    short = cwc_short_text(cwc_short_confeds(pl))
    if short:
        log("  warning: Club World Cup of 32 -- " + short)
    return ["cwc32 ko=%d every=%d first=%d ic=%d iccid=%d" % (ko, cfg["every"], cfg["first"], ic_reg, ic_cid)]


# The confederation ranking (fl26cwc.dll) gives points for the continental cups' matches. The
# game's own cups (Champions League 2-4, Europa League 5-6, Libertadores 8-10, AFC Champions League
# 15-16) and the Conference League with the two play-offs (186-189, fixed by mkuecl / mkeuropo)
# have the same ids in every world and are in the DLL. Everything else Build makes takes the first
# free ids of the world (free_comp_ids), so the cwcpts line tells the DLL which regulation is which:
#   cwcpts <reg>=<kind> ...   kind letters: u UEFA, s a secondary cup, q a qualifying or
#   preliminary round, g a group stage, r one regulation per group or tie (reg + 1024 * k); "-" none
# A regulation not on the line gives no points (until 18.11. the DLL had one world's ids written
# in, and in another world they could be a league's or a national cup's).
CWC_SECONDARY = {7, 8, 9, 15}    # fl26world.CCUPS: CAF Confederation Cup, ACL Two, Sudamericana, AFC Challenge League
CWC_CONTINENTAL = {c for c, _n, _code, _conf, _fill in fl26world.CCUPS}


def cwc_points_lines(pl, qlines):
    """the world file's cwcpts line (with the Club World Cup of 32 only): this world's ids of the
    continental rounds that give ranking points"""
    if not pl.get("club_world_cup"):
        return []
    kinds = {}

    def put(reg, kind):
        if isinstance(reg, int) and 0 < reg < 1024:
            kinds[reg] = kind or "-"
    for q in qlines or []:                       # qround lines: (competition 10..12, round, regulation)
        put(q[2], "uq" if q[0] == 10 else "usq")
    for c in pl.get("ccups") or []:
        if c.get("number") not in CWC_CONTINENTAL:
            continue
        s = "s" if c["number"] in CWC_SECONDARY else ""
        if c.get("groups"):
            put(c.get("reg"), s + "gr")
        put(c.get("ko"), s)
        put(c.get("pre_reg"), s + "qr")
    ids = pl.get("cup_ids") or {}
    if integrated_champions_cup(pl):        # B612: its knockout and Round One, as the generic cup's
        import mkconcacaf
        put((ids.get("ccup:" + concacaf.CODE) or {}).get("reg"), "")
        put((ids.get("concacaf:" + mkconcacaf.HELPER_CODE) or {}).get("reg"), "qr")
    if pl.get("suda_first"):
        put(pl["suda_first"].get("reg"), "sqr")                       # the Sudamericana's first stage
        put((ids.get("conmebol:" + SPO_CODE) or {}).get("reg"), "sr")  # and its play-off
    if pl.get("libq"):                                                  # the Libertadores' phases 1 and 2
        for f in ("reg", "reg2"):
            put((ids.get("conmebol:" + LIBQ_CODE) or {}).get(f), "qr")
    if not kinds:
        return []
    return ["cwcpts " + " ".join("%d=%s" % (r, kinds[r]) for r in sorted(kinds))]


def is_plan(r):
    """whether a json read as a recipe is a built world's leaguebuilder-plan.json: the plan has
    the ids Build gave (free_ids, and a rid for every league), a recipe never does"""
    return isinstance(r.get("free_ids"), int) or any(
        isinstance(L, dict) and "rid" in L for L in r.get("leagues") or [])


def recipe_from_plan(pl, base):
    """the recipe a built world was made from, read back from its leaguebuilder-plan.json: for a
    world whose recipe was never saved (Mod Studio opens the live world, 0.1.8), or a ready world
    from a zip made editable (0.2.4). The plan holds everything the recipe said about the leagues;
    the ids it adds (rid, cid, slot, teams ...) are left out: built over that same plan (the world
    folder's leaguebuilder-plan.json, prev_pins) the leagues and clubs get them back. NewLife
    clubs keep theirs through newlife_ids, rebuilt from the plan's newlife_tid."""
    import mkflags
    cty = mkflags.countries(mkflags.table("Country", [base]))
    name_of_rid = {L["rid"]: L["name"] for L in pl.get("leagues") or []}
    out = []
    for L in (pl.get("leagues") or []) + (pl.get("others") or []):
        en = (cty.get(L.get("country")) or ("", None))[0]
        country = mkflags.title(en) if en else ""
        if en and mkflags.by_name(cty, country) != L["country"]:
            # a name two countries share: one only this country has, or the league would take
            # another flag id, and with it another region (plan: the pin wants the same country)
            country = next((n for n in sorted(cty[L["country"]][1]) if mkflags.by_name(cty, n) == L["country"]),
                           country)
        r = {"name": L["name"], "country": country, "clubs": L["clubs"]}
        if L.get("others"):
            r["others"] = next(k for k, v in OTHERS.items() if v == L["others"])
        else:
            r["legs"], r["exchange"] = L.get("legs", 2), L.get("exchange", 3)
        for k in ("logo", "flag", "formation", "scoreboard"):
            if L.get(k):
                r[k] = L[k]
        for k in ("club_names", "club_crests", "club_abbrs", "club_coaches", "club_coach_countries",
                  "club_formations", "club_kits", "club_away_kits", "club_third_kits", "kit_folders"):
            if L.get(k):                # as the recipe had it, a list of blanks too
                r[k] = list(L[k])
        if any(x is not None for x in L.get("club_ids") or []):
            r["club_ids"] = ["" if x is None else str(x) for x in L["club_ids"]]
        nl = L.get("newlife") or {}
        if nl.get("clubs") or any(k != "clubs" for k in nl):
            # the release's version and league key go with the clubs (the NewLife page updates by them)
            r["newlife"] = dict(copy.deepcopy(nl), clubs=list(nl.get("clubs") or []))
        if L.get("europe"):
            r["europe"] = [list(e) for e in L["europe"]]
        if L.get("europe_pre"):
            r["europe_pre"] = [list(e) for e in L["europe_pre"]]
        if L.get("exhibition"):
            r["exhibition"] = True
        if L.get("select_team"):
            r["select_team"] = L["select_team"]
        if L.get("club_order"):
            r["club_order"] = list(L["club_order"])
        if L.get("real_calendar") is not None:          # false (the old calendar) counts too
            r["real_calendar"] = copy.deepcopy(L["real_calendar"])
        gc = []
        for at, e in sorted((L.get("game_clubs") or {}).items(), key=lambda x: int(x[0])):
            g = {"at": int(at), "id": e["id"]}
            if e.get("swap") is not None:
                g["swap"] = e["swap"]
            if e.get("keep"):
                g["keep"] = True
            gc.append(g)
        if gc:
            r["game_clubs"] = gc
        up = L.get("above")
        if up is not None:
            r["above"] = name_of_rid.get(up, up)
        if L.get("cup_top_only") or (L.get("tier") == 2 and up is not None and up not in name_of_rid
                                     and L.get("cup") and "cup_all" not in L):
            r["cup_top_only"] = True        # (an older plan says so only by the cup_all it has not)
        if L.get("cup_field"):
            r["cup_field"] = L["cup_field"]
        if "cup_join" in L or L.get("cup_join_own"):
            r["cup_join"] = True
        oc = L.get("own_cup")
        if oc and L.get("above") is None:
            r["cup"] = True
            r["cup_name"] = oc.get("name") or ""
            if oc.get("logo"):
                r["cup_logo"] = oc["logo"]
            if oc.get("super"):
                r["supercup"] = True
                r["supercup_name"] = oc["super"]
                if oc.get("super_logo"):
                    r["supercup_logo"] = oc["super_logo"]
        lc = L.get("league_cup")
        if lc:
            r["league_cup"] = True
            r["league_cup_name"] = lc.get("name") or ""
            if lc.get("logo"):
                r["league_cup_logo"] = lc["logo"]
            if lc.get("days"):
                r["league_cup_days"] = [day_md(d) for d in lc["days"]]
        t = L.get("trophy")
        if t:
            r["trophy"] = True
            r["trophy_name"] = t.get("name") or ""
            if t.get("logo"):
                r["trophy_logo"] = t["logo"]
            if t.get("days"):
                r["trophy_days"] = [day_md(d) for d in t["days"]]
        if L.get("calendar"):
            r["season"] = "calendar"
        if L.get("calendar_days"):
            r["calendar_days"] = {k: list(v) for k, v in L["calendar_days"].items()}
        if L.get("places_order"):
            r["places_order"] = L["places_order"]
        if L.get("first_season_abroad") is False:
            r["first_season_abroad"] = False
        if L.get("ceremony"):
            r["ceremony"] = True
        if L.get("cinematics"):
            r["cinematics"] = dict(L["cinematics"])
        ap = L.get("apertura")
        if ap:
            # plan() writes Apertura/Clausura as a split of one group: given back as a split, it
            # was refused ("split groups [n] must be 2 or 3 counts")
            r["apertura"] = {"playoff": int(ap.get("playoff", PLAYOFF_SIZES[0]))}
            if ap.get("legs", 1) != 1:
                r["apertura"]["legs"] = ap["legs"]
            if ap.get("format"):
                r["apertura"]["playoff_format"] = ap["format"]
            if ap.get("grand_final"):
                r["apertura"]["grand_final"] = ap["grand_final"]
            for k in ("names", "logos"):
                if ap.get(k):
                    r["apertura"][k] = dict(ap[k])
            if ap.get("logo"):
                r["playoff_logo"] = ap["logo"]
        elif L.get("split"):
            r["split"] = {k: copy.deepcopy(v) for k, v in L["split"].items() if k in ("legs", "groups", "group_legs")}
        if L.get("relegate") is not None:
            r["relegate"] = L["relegate"]
        if L.get("zone_clubs"):
            r["zone_clubs"] = list(L["zone_clubs"])
        if L.get("zone_border"):
            r["zone_border"] = copy.deepcopy(L["zone_border"])
        if L.get("zones"):
            r["zones"] = list(L["zones"])
        if any(L.get("club_zones") or []):
            r["club_zones"] = list(L["club_zones"])
        if L.get("age_limit_raw") is not None:
            r["age_limit"] = copy.deepcopy(L["age_limit_raw"])
        if any(L.get("parent_clubs") or []):
            r["parent_clubs"] = list(L["parent_clubs"])
        if L.get("promo"):
            r["playoff"] = copy.deepcopy(L["promo"])
            for k, f in (("playoff_name", "promo_name"), ("playoff_logo", "promo_logo")):
                if L.get(f):
                    r[k] = L[f]
        out.append(r)
    rec = {"world": pl["world"], "leagues": out, "edits": pl.get("edits") or {},
           "players": pl.get("players") or {}}
    if pl.get("club_money"):
        rec["club_money"] = copy.deepcopy(pl["club_money"])
    if pl.get("conmebol_associations_recipe"):
        rec["conmebol_associations"] = pl["conmebol_associations_recipe"]
    for k in ("uecl", "uecl_logo", "uecl_name", "editable_kits", "game_seasons", "cafsc"):
        if pl.get(k) or k == "uecl":       # (an empty game_seasons is no setting)
            rec[k] = pl.get(k)
    if squad_of(pl) != SQUAD_BASE:
        rec["squad"] = squad_of(pl)
    # a trophy folder on another PC (a world from a zip) is not one this Build can copy
    trophies = {c: f for c, f in (pl.get("trophies") or {}).items() if f and os.path.isdir(f)}
    if trophies:
        rec["trophies"] = trophies
    all_bases = [b for b in ((pl.get("trophy_variants") or {}).get("bases") or []) if b]
    bases = [b for b in all_bases if os.path.isdir(b)]
    if bases:
        rec["trophy_variants"] = {"bases": bases}
    # B481: the trophies whose folders are the maker's stay in the world through its Builds
    # (lbtrophies.carry), they are not dropped with the folders
    if pl.get("trophies_kept") or len(trophies) < len(pl.get("trophies") or {}) or len(bases) < len(all_bases):
        rec["trophies_kept"] = True
    if pl.get("make_kits") is False:
        rec["make_kits"] = False
    if pl.get("replaced_kits") is False:
        rec["replaced_kits"] = False
    if pl.get("pack_faces") is False:
        rec["pack_faces"] = False
    st = pl.get("settings")
    if isinstance(st, dict):
        rec.update({k: copy.deepcopy(st[k]) for k in RECIPE_SETTINGS if k in st})
        import idledger                   # a ledger path of another PC (an export cuts it): left out
        if idledger.LEDGER_KEY in rec and not idledger.own_ledger_there(rec):
            rec.pop(idledger.LEDGER_KEY)
        tabs = str(rec.get(idledger.TABLES_KEY) or "").strip()
        if idledger.TABLES_KEY in rec and not (os.path.isabs(tabs) and os.path.exists(tabs)):
            rec.pop(idledger.TABLES_KEY)      # the same for the zip of the version before (export: source/...)
    else:
        rec.update(settings_from_plan(pl, base))
    # Older or hand-edited plans can carry the original emblem maps at the top level.
    for key in ("confederation_logos", "continental_emblems"):
        if key not in rec and pl.get(key):
            rec[key] = copy.deepcopy(pl[key])
    if "in_game_league_navigation" not in rec and league_navigation(pl) == "classic":
        rec["in_game_league_navigation"] = "classic"
    # every NewLife club keeps the world id it was built with, whatever is added or taken out
    # in front of it (newlife_tids); a pin of a club no longer in the world stays as it was
    nlt = previous_newlife_pins(pl)
    if nlt:
        rec["newlife_ids"] = dict(nlt, **(rec.get("newlife_ids") or {}))
    return rec


def game_access_regs(base):
    """{the regulation the access list names (access_reg): the top division of the game it stands for}"""
    comp, regs = M.load(base, "Competition.bin"), M.load(base, "CompetitionRegulation.bin")
    regrow = {u16(regs, i * M.REG + M.R_ID): regs[i * M.REG:(i + 1) * M.REG] for i in range(len(regs) // M.REG)}
    region_of_cid = {M.comp_cid(comp, i * M.COMP): M.dec_region(comp[i * M.COMP + M.REGION_OFF])
                     for i in range(len(comp) // M.COMP)}
    out = {}
    for r, _c, _n, _t in game_leagues(base):
        if r in regrow and M.get_tier(regrow[r]) == 1:
            out.setdefault(access_reg(r, regrow, region_of_cid), r)
    # a season of two tournaments as a whole (Colombia 119, the MLS 51): its places name itself
    for t in game_season_totals(regrow):
        out.setdefault(t, t)
    return out


def settings_from_plan(pl, base):
    """RECIPE_SETTINGS of a plan from before plan() kept them (0.2.4 and older, the FL26 Modpack
    r6), read back from what plan() made of them. Not in such a plan, so lost: uefa_rank,
    league_order, packs and newlife_game (Build never read them), and newlife_ids pins of clubs
    no longer in the world, and the order of game_cups (a league cup and a super cup are kept
    apart). A game league's place in a continental cup of ours that is also a place the cup fills
    itself from (fl26world.CCUPS) is found by the field's order (ccup_given); one that the order
    does not tell is lost."""
    out = {}
    if (pl.get("concacaf") or {}).get("configuration") is not None:
        out["concacaf"] = copy.deepcopy(pl["concacaf"]["configuration"])
    elif pl.get("concacaf_integration"):
        out["concacaf"] = copy.deepcopy(pl["concacaf_integration"]["configuration"])
    name_of = {p["rid"]: p["name"] for p in pl.get("leagues") or []}

    def club(ref):
        if isinstance(ref, (list, tuple)):
            return "%s/%d" % (name_of[ref[0]], ref[1])
        return int(ref)
    first = {key: [club(x) for x in refs] for (key, _t), refs in zip(EUROPE_FIRST, pl.get("europe_first") or [])
             if refs}
    if first:
        out["europe_first"] = first
    if pl.get("cup_draw") and pl["cup_draw"] != CUP_DRAWS[0]:
        out["cup_draw"] = pl["cup_draw"]
    if pl.get("country_order"):
        out["country_order"] = copy.deepcopy(pl["country_order"])
    cups = pl.get("ccups") or []
    numbers = {c.get("number") for c in cups}
    if {CAF_CL, CAF_CC} <= numbers and 0 not in numbers:
        out["caf_super_cup"] = False
    default = {c: n for c, n, _code, _conf, _fill in fl26world.CCUPS}
    default[0] = caf_super_cup({})["name"]
    names = {str(c["number"]): c["name"] for c in cups if c.get("number") in default
             and c.get("name") and c["name"] != default[c["number"]]}
    logos = {str(c["number"]): c["logo"] for c in cups if c.get("number") in default and c.get("logo")}
    for number, appearance in (pl.get("concacaf_appearance") or {}).items():
        if appearance["name"] != concacaf.CUP_NAMES[int(number)]:
            names[number] = appearance["name"]
        if appearance.get("logo"):
            logos[number] = appearance["logo"]
    if names:
        out["ccup_names"] = names
    if logos:
        out["ccup_logos"] = logos
    pre = [c for c in pl.get("home_cups") or [] if c.get("kind") == "preseason"]
    if pre:
        out["preseason_cups"] = [dict({"name": c["name"], "clubs": [club(x) for x in c.get("refs") or []]},
                                      **({"logo": c["logo"]} if c.get("logo") else {})) for c in pre]
    # game_cups: the league cups (home_cups, FL_G<rid>_LCUP) and super cups (game_supers), in
    # the order both lists had them
    lcup = [(int(c["code"][4:7]), c) for c in pl.get("home_cups") or []
            if c.get("kind") == "league" and re.fullmatch(r"FL_G\d{3}_LCUP", str(c.get("code") or ""))]
    scup = [(int(c["league"]), c) for c in pl.get("game_supers") or []]
    order, a, b = [], [r for r, _c in lcup], [r for r, _c in scup]
    while a or b:
        if a and b and a[0] == b[0]:
            order.append(a.pop(0))
            b.pop(0)
        elif a and a[0] not in b:
            order.append(a.pop(0))
        else:
            order.append(b.pop(0))
    lc, sc = dict(lcup), dict(scup)
    gcups = []
    for r in order:
        g = {"league": r, "league_cup": r in lc, "super_cup": r in sc}
        if r in lc:
            g["name"] = lc[r]["name"]
            if lc[r].get("logo"):
                g["logo"] = lc[r]["logo"]
        if r in sc:
            g["super_name"] = sc[r]["name"]
            if sc[r].get("logo"):
                g["super_logo"] = sc[r]["logo"]
        gcups.append(g)
    if gcups:
        out["game_cups"] = gcups
    ge, seed = {}, []
    if pl.get("game_europe") or pl.get("uefa_seed") or any(c.get("number") in default for c in cups):
        top = game_access_regs(base)
        for a, pos, comp, alt in pl.get("game_europe") or []:
            rid = top.get(alt or a)
            if rid is not None:
                ge.setdefault(str(rid), []).append([CUP_WINNER if alt else int(pos), int(comp)])
        # a game league's places in our continental cups: the cup's entries of leagues not ours.
        # One the cup does not take by itself is one; one it also fills itself from (CCUPS) is
        # told by the order: ccup_plan puts the places it was given before the ones it fills, so
        # the fewest such entries that give the cup's field back are the ones it was given
        tops = set(top.values())
        ours = [(p["rid"], pos, comp, 0) for p in pl.get("leagues") or [] for pos, comp in p.get("europe") or []]
        # places given to a whole season (Colombia 119) fill the cup's places of its first half too
        sums = {h: e[0] for e in pl.get("season_sums") or [] for h in e[1:]}
        for c in cups:
            n = c.get("number")
            fill = next((set(map(tuple, f)) for c2, _n, _code, _conf, f in fl26world.CCUPS if c2 == n), None)
            if n == concacaf.TARGET:
                # Old plans without settings cannot distinguish an explicit MLS place
                # from the old automatic padding. Do not migrate twelve implicit berths.
                fill = set(fl26world.LEGACY_CONCACAF_FILL)
            if fill is None:
                continue
            fill |= {(sums[e[0]],) + tuple(e[1:]) for e in fill if e[0] in sums}
            given, maybe = [], []
            for e in map(tuple, c.get("entry") or []):
                lg = entry_league(e)
                if e[0] == "ko" or lg in name_of or lg not in tops:
                    continue
                (maybe if e in fill else given).append(e)
            if maybe and n != concacaf.TARGET:
                given += ccup_given(n, c.get("entry") or [], ours, given, maybe, sums=sums)
            for e in given:
                ge.setdefault(str(entry_league(e)), []).append([CUP_WINNER if e[0] == "cup" else int(e[1]), int(n)])
        for lg, pos, comp in pl.get("uefa_seed") or []:
            if lg in name_of:
                seed.append([name_of[lg], int(pos), int(comp)])
            elif lg in top:
                seed.append(["g%d" % top[lg], int(pos), int(comp)])
    if ge:
        out["game_europe"] = ge
    if seed:
        out["uefa_seed"] = seed
    return out


def ccup_given(n, field, ours, given, maybe, tries=20000, sums=None):
    """settings_from_plan: which of a continental cup's entries that are also places it fills
    itself from (maybe) were game_europe places too -- the fewest that, with the world's own
    places (ours) and the game's places it surely was given, make ccup_plan build cup n with
    this field; [] when none does within `tries` (that place is then lost)"""
    import itertools
    want = [list(e) for e in field]
    as_place = lambda e: (e[1], CUP_WINNER, n, 0) if e[0] == "cup" else (e[0], e[1], n, 0)
    mine = [x for x in ours if x[2] == n]
    for k in range(len(maybe) + 1):
        for sub in itertools.combinations(maybe, k):
            tries -= 1
            if tries < 0:
                return []
            # game_europe's places go after the world's own, a league at a time (game_europe)
            own = mine + sorted((as_place(e) for e in list(given) + list(sub)), key=lambda x: str(x[0]))
            cup = next((c for c in ccup_plan(own, None, sums)[0] if c["number"] == n), None)
            if cup and [list(e) for e in cup["entry"]] == want:
                return list(sub)
    return []


def club_countries(base):
    """{team id: Country.bin id} of every team in Team.bin (T_COUNTRY)"""
    raw = pesdb.wesys_unpack(open(os.path.join(base, "Team.bin"), "rb").read())
    out = {}
    for i in range(len(raw) // W.T_REC):
        r = raw[i * W.T_REC:(i + 1) * W.T_REC]
        out[int.from_bytes(r[W.T_ID:W.T_ID + 4], "little")] = \
            (int.from_bytes(r[T_COUNTRY:T_COUNTRY + 2], "little") >> 2) & 0x1ff
    return out


def game_league_confeds(base, leagues):
    """{competition id: confederation code} of the game's leagues -- the code most of its
    clubs' countries have (Team.bin T_COUNTRY, Country.bin); 0 when nothing is known"""
    import collections
    conf = confederations(base)
    of = {t: conf.get(c, 0) for t, c in club_countries(base).items()}
    out = {}
    for rid, cid, name, teams in leagues:
        c = collections.Counter(of.get(t, 0) for t in teams if of.get(t, 0))
        out[cid] = c.most_common(1)[0][0] if c else 0
    return out


# The country each league of the game has as shipped, by regulation (measured on the plain tables
# 2026-10-14: every club entered in it is of that country, MLS's two Canadian ones aside). It is
# not what a league is -- game_league_countries reads that from the tables in use -- but what
# the regulation held before a database mod put another country's league in it, for the answers
# that were written for the shipped league (SLOT_COUNTRY's).
SHIPPED_COUNTRY = {17: "England", 18: "Italy", 19: "Spain", 20: "France", 21: "Netherlands",
                   22: "Portugal", 29: "Brazil", 30: "Argentina", 50: "Germany", 52: "Japan",
                   67: "Chile", 79: "England", 80: "Spain", 81: "France", 82: "Italy",
                   115: "Belgium", 116: "Russia", 117: "Greece", 118: "Turkey", 120: "China",
                   133: "Scotland", 141: "Denmark", 162: "Saudi Arabia", 163: "Brazil",
                   166: "Usa", 168: "Colombia"}


def game_league_countries(base, leagues=None):
    """{regulation id: country name (country_ids' spelling)} of the game's leagues (game_leagues,
    or leagues), read from the tables in use: the country most of the clubs entered in the
    league are of (Team.bin T_COUNTRY), as game_league_confeds finds its confederation. A
    league none of whose clubs has a country the tables name is left out.
    Competition.bin has no country of its own, only the region byte, which picks the menu
    heading the exe draws (regions-plan.md) and stays with the slot. A database mod moves
    leagues into other leagues' slots -- UML 2026 v3 has Ligue 1 where the Russian Premier Liga
    was -- so a table of regulation ids named the wrong country (Yanis, 14.10.)."""
    import collections
    names = dict((fid, nm) for nm, fid in country_ids(base))
    of = club_countries(base)
    out = {}
    for rid, _cid, _name, teams in (game_leagues(base) if leagues is None else leagues):
        c = collections.Counter(of[t] for t in teams if of.get(t) in names)
        if c:
            out[rid] = names[c.most_common(1)[0][0]]
    return out


# A club of the game in a league of ours (the league's "game_clubs"): it needs a squad that can
# field a side (lbplayers.MIN_SQUAD), and it keeps its id, name, crest, kits, manager and players.
MIN_GAME_SQUAD = 18
_GAME_INFO = {}


def game_info(base):
    """what the tables say about the game's own teams, for picking clubs of the game:
    {"clubs": {id: (name, short)}, "national": {ids}, "entries": {id: [competition ids]},
     "squads": {id: players}, "league_cids": {competition ids of leagues},
     "comp_names": {competition id: name}, "league_of": {id: league name},
     "friendly_cids": {competition ids of pre-season tournaments},
     "club_country": {id: Country.bin id}}"""
    key = os.path.normcase(os.path.abspath(base))
    if key in _GAME_INFO:
        return _GAME_INFO[key]
    import collections
    raw = pesdb.wesys_unpack(open(os.path.join(base, "Team.bin"), "rb").read())
    national = {int.from_bytes(raw[o + W.T_ID:o + W.T_ID + 4], "little")
                for o in range(0, len(raw), W.T_REC) if raw[o + T_NATIONAL] & 0x80}
    ents = M.load(base, "CompetitionEntry.bin")
    entries = {}
    for i in range(len(ents) // M.ENT):
        o = i * M.ENT
        entries.setdefault(int.from_bytes(ents[o + M.E_TEAM:o + M.E_TEAM + 4], "little"), []).append(M.ent_cid(ents, o))
    asg = pesdb.wesys_unpack(open(os.path.join(base, "PlayerAssignment.bin"), "rb").read())
    squads = collections.Counter(int.from_bytes(asg[o + 8:o + 12], "little") for o in range(0, len(asg), 16))
    regs = M.load(base, "CompetitionRegulation.bin")
    names = {}
    for i in range(len(regs) // M.REG):
        g = regs[i * M.REG:(i + 1) * M.REG]
        names.setdefault(M.reg_cid(g), text(g[M.R_NAME:M.R_NAME + M.NAME_SLOT]))
    leagues = game_leagues(base)
    friendly = friendly_cids(leagues)
    leagues = [L for L in leagues if L[1] not in friendly]
    info = {"clubs": game_clubs(base), "national": national, "entries": entries, "squads": squads,
            "league_cids": {c for _r, c, _n, _t in leagues}, "comp_names": names,
            "league_of": {t: n for _r, _c, n, ts in leagues for t in ts}, "base": base,
            "friendly_cids": friendly, "club_country": club_countries(base)}
    _GAME_INFO[key] = info
    return info


def special_team(name):
    """the teams in no league that are not clubs: the Master League's default squads, the
    classic teams and the all-star selection -- they sit with the other clubs in the tables"""
    n = (name or "").strip()
    return n.startswith("ML Default") or n.endswith(" Classics") or n == "World Selection"


def game_club_problem(info, tid):
    """why club tid of the game cannot play in a league of ours, or None"""
    if tid not in info["clubs"]:
        return "the game has no club %d" % tid
    name = info["clubs"][tid][0] or str(tid)
    if tid in info["national"]:
        return "%s is a national team" % name
    if special_team(name):
        return "%s is one of the game's special teams, not a club" % name
    if info["squads"].get(tid, 0) < MIN_GAME_SQUAD:
        return "%s has %d players; a club needs %d to play" % (name, info["squads"].get(tid, 0), MIN_GAME_SQUAD)
    return None


def friendly_cids(leagues):
    """the competitions of game_leagues that are pre-season tournaments, not leagues: their
    clubs also play in two or more other leagues (SPFL26's three Pre-season friendly Cups hold
    clubs of the Premier League, Serie A, LaLiga ...). A club there keeps its place when it moves
    to a new league, as the Premier League's clubs do."""
    import collections
    of = collections.defaultdict(set)
    for _r, c, _n, ts in leagues:
        for t in ts:
            of[t].add(c)
    return {c for _r, c, _n, ts in leagues
            if len(set().union(*(of[t] for t in ts)) - {c}) >= 2}


# the continental club competitions of the game (Club World Cup, Champions League, Europa League,
# UEFA Super Cup, Libertadores, AFC Champions League and the two ids between): a moved club of
# the game can keep its places there ("keep", #84)
CONTINENTAL_CIDS = frozenset(range(1, 9))


def game_club_where(info, tid, keep=False):
    """the names of the competitions the tables put club tid in, its league first ([] = none);
    a pre-season tournament is left out (the club keeps playing it), and with keep its
    continental competitions too"""
    cids = sorted(set(info["entries"].get(tid) or []) - info.get("friendly_cids", set())
                  - (CONTINENTAL_CIDS if keep else set()),
                  key=lambda c: (c not in info["league_cids"], c))
    return [info["comp_names"].get(c, "competition %d" % c) for c in cids]


def plays_in_nothing(info, tid):
    """True when club tid of the game is in no competition of the tables but pre-season
    tournaments (toro_04: El Ahly, only in FL 2027's Pre-season friendly Cup, showed "Plays in"
    empty but was not offered to take a moved club's place); such a club can take that place"""
    return not set(info["entries"].get(tid) or []) - info.get("friendly_cids", set())


def game_places(p):
    """{place (0-based): {"id": team id, "swap": ...}} of the clubs of the game in league p"""
    return {int(k): v for k, v in (p.get("game_clubs") or {}).items()}


def new_club_count(L):
    """the clubs a build makes for recipe league L: its places less the clubs of the game, plus
    one for every club of the game whose place in the game a new club takes"""
    gc = L.get("game_clubs") or []
    if isinstance(gc, dict):                # a plan's league keeps them by place (game_places)
        gc = list(gc.values())
    return int(L.get("clubs", 0) or 0) - len(gc) + sum(1 for e in gc if isinstance(e.get("swap"), dict))


# letters a decomposition does not take apart (Đ is not D + a mark)
FOLD = {"Đ": "D", "đ": "D", "Ł": "L", "ł": "L", "Ø": "O", "ø": "O", "ß": "SS", "Æ": "AE", "æ": "AE",
        "Œ": "OE", "œ": "OE", "Þ": "TH", "þ": "TH", "ı": "I"}


def ascii_letters(txt):
    """the letters and digits of a name in capitals, marks taken off: Željezničar -> ZELJEZNICAR.
    A short name is three bytes and the game's own are all A-Z and 0-9; the full name keeps
    its letters (UTF-8, as the game's Bayern München)."""
    import unicodedata
    txt = "".join(FOLD.get(c, c) for c in txt)
    txt = unicodedata.normalize("NFKD", txt)
    return "".join(c for c in txt.upper() if c.isalnum() and c.isascii())


def short_name(txt):
    return ascii_letters(txt)[:W.T_ABBR_LEN]


def game_league_edits(pl):
    """edits.leagues of the game's leagues the world still has: a regulation id a new league
    took over (the game's league dropped, its slot reused) keeps the new league's own name and
    logo, not an old rename of the league that left (Matheus 12.10.: Serie C as rid 11 came
    out "Campeonato Carioca")"""
    taken = {p["rid"] for p in pl.get("leagues") or [] if "rid" in p}
    return {int(k): v for k, v in ((pl.get("edits") or {}).get("leagues") or {}).items()
            if int(k) not in taken}


def apply_edits(edits, raw, regs, log=print, leagues=None):
    """the recipe's changes to the game's own clubs and leagues, in the world's tables;
    `leagues` (game_league_edits) in place of edits.leagues"""
    clubs = {int(k): v for k, v in (edits.get("clubs") or {}).items()}
    n = 0
    for i in range(len(raw) // W.T_REC):
        o = i * W.T_REC
        e = clubs.get(int.from_bytes(raw[o + W.T_ID:o + W.T_ID + 4], "little"))
        if not e:
            continue
        if e.get("name"):
            M.put(raw, o + W.T_NAME, e["name"], W.T_NAME_LEN)
        if e.get("abbr"):
            raw[o + W.T_ABBR:o + W.T_ABBR + W.T_ABBR_LEN] = short_name(e["abbr"]).ljust(W.T_ABBR_LEN, bytes(1).decode()).encode("ascii")
        n += 1
    if leagues is None:
        leagues = {int(k): v for k, v in (edits.get("leagues") or {}).items()}
    m = 0
    for i in range(len(regs) // M.REG):
        o = i * M.REG
        e = leagues.get(u16(regs, o + M.R_ID))
        if e and e.get("name"):
            rename_reg(regs, o, e["name"])
            m += 1
    if n or m:
        log("  changed %d of the game's clubs and %d of its leagues" % (n, m))


NAME_CODE_SLOT = 9         # the tenth name is an internal label (ENGLAND_D1_LEAGUE,
                           # UEFA_CHAMPIONS_LEAGUE_PLAYOFF), not a language: a rename keeps it


def rename_reg(regs, o, name):
    """the regulation at regs[o:] called `name` in every language"""
    M.put_names(regs, o, name, skip=(NAME_CODE_SLOT,))


def swap_problems(recipe, base):
    """why the recipe's swaps (edits.swaps: [[team id, team id], ...], two clubs of the game's
    leagues trading places) cannot be built, as sentences"""
    pairs = (recipe.get("edits") or {}).get("swaps") or []
    if not pairs:
        return []
    info = game_info(base)
    taken = set()
    for L in recipe.get("leagues") or []:
        for g in L.get("game_clubs") or []:
            taken.add(int(g["id"]))
            if g.get("swap") not in (None, "") and not isinstance(g["swap"], dict):
                taken.add(int(g["swap"]))
    err, seen = [], set()
    for pair in pairs:
        try:
            a, b = (int(x) for x in pair)
        except (TypeError, ValueError):
            err.append("swap %r: two team ids" % (pair,))
            continue
        ab = "%s <-> %s" % (club_label(info, a), club_label(info, b))
        for t in (a, b):
            if t not in info["league_of"]:
                err.append("swap %s: %s plays in no league of the game" % (ab, club_label(info, t)))
            if t in seen:
                err.append("%s is in two swaps" % club_label(info, t))
            if t in taken:
                err.append("%s plays in a new league of the recipe; it cannot also swap" % club_label(info, t))
            seen.add(t)
        if a == b or (a in info["league_of"] and info["league_of"].get(a) == info["league_of"].get(b)):
            err.append("swap %s: the two clubs play in the same league" % ab)
    return err


def exchange_entries(ents, a, b):
    """teams a and b trade every CompetitionEntry row: each takes the other's places in the
    league, the cups and the continental competitions; returns (rows of a, rows of b)"""
    na = nb = 0
    for i in range(len(ents) // M.ENT):
        o = i * M.ENT
        t = int.from_bytes(ents[o + M.E_TEAM:o + M.E_TEAM + 4], "little")
        if t == a:
            ents[o + M.E_TEAM:o + M.E_TEAM + 4] = b.to_bytes(4, "little")
            na += 1
        elif t == b:
            ents[o + M.E_TEAM:o + M.E_TEAM + 4] = a.to_bytes(4, "little")
            nb += 1
    return na, nb


def clear_league_pools(raw, ents, cids):
    """the "Other ..." nibble (T_POOL) cleared on every club of Team.bin `raw` with a place in
    one of the competitions `cids` (the world's leagues); returns the ids it cleared. The game
    files a club into an "Other ..." group by that nibble at boot, whatever the competitions say
    (#60), so a club of the game renamed into another (edits.clubs, NewLife's replaced places)
    or swapped into a league (edits.swaps) from a place filed in Otros latinoamericanos showed
    up in its league and in the Others list as well (B65, Estudiantes de Rio Cuarto)"""
    row = {int.from_bytes(raw[o + W.T_ID:o + W.T_ID + 4], "little"): o
           for o in range(0, len(raw) - len(raw) % W.T_REC, W.T_REC)}
    out = []
    for i in range(len(ents) // M.ENT):
        o = i * M.ENT
        t = int.from_bytes(ents[o + M.E_TEAM:o + M.E_TEAM + 4], "little")
        if M.ent_cid(ents, o) in cids and t in row and raw[row[t] + T_POOL] & 0xf0:
            raw[row[t] + T_POOL] &= 0x0f
            out.append(t)
    return out


def swap_entries(ents, old, new, skip=()):
    """every CompetitionEntry row of team `old` given to team `new`, but those of the
    competitions in skip; returns how many"""
    n = 0
    for i in range(len(ents) // M.ENT):
        o = i * M.ENT
        if int.from_bytes(ents[o + M.E_TEAM:o + M.E_TEAM + 4], "little") == old and M.ent_cid(ents, o) not in skip:
            ents[o + M.E_TEAM:o + M.E_TEAM + 4] = new.to_bytes(4, "little")
            n += 1
    return n


def u16(g, off):
    return int.from_bytes(g[off:off + 2], "little")


# ---- what the window offers to choose from ----

def country_names(base):
    """the country names of Country.bin, title case, sorted, each once"""
    import mkflags
    cty = mkflags.countries(mkflags.table("Country", [base]))
    return sorted({mkflags.title(en) for fid, (en, names) in cty.items()
                   if en and mkflags.by_name(cty, en) == fid})


# the everyday name of a country the game's table names otherwise. The League window lists these
# too, as "South Korea (Republic of Korea)", so a country is found under the name people look for
COUNTRY_ALIASES = {
    "South Korea": "Republic of Korea", "Korea Republic": "Republic of Korea", "North Korea": "Korea Dpr",
    "DR Congo": "Congo Dr", "Ivory Coast": "Côte D'ivoire", "Taiwan": "Chinese Taipei",
    "United States": "Usa", "Czechia": "Czech Republic", "Cape Verde": "Cabo Verde",
    "Brunei": "Brunei Darussalam", "East Timor": "Timor-leste", "Swaziland": "Eswatini",
    "Democratic Republic of the Congo": "Congo Dr", "Central African Republic": "Central African Rep.",
}


def country_choices(names):
    """[(label, country)] for a country list: every name of `names`, plus an entry per alias whose
    country is there, sorted by label"""
    out = [(n, n) for n in names]
    out += [("%s (%s)" % (a, n), n) for a, n in COUNTRY_ALIASES.items() if n in names]
    return sorted(out, key=lambda x: x[0].lower())


def country_of(text, names):
    """the country `text` means: a name of `names`, a label of country_choices, or an alias;
    anything else comes back as it is"""
    t = (text or "").strip()
    low = {n.lower(): n for n in names}
    for label, n in country_choices(names):
        low.setdefault(label.lower(), n)
    for a, n in COUNTRY_ALIASES.items():
        if n in names:
            low.setdefault(a.lower(), n)
    return low.get(t.lower(), t)


PLAYER_IDS = "fl26playerids.json"     # in the world folder: {club: {player key: id}} of the last Build


def player_ids(game, world):
    """{club: {player key: player id}} the last Build of `world` gave, or {}"""
    import siderdir
    try:
        with open(os.path.join(siderdir.find(game), "livecpk", world, PLAYER_IDS), encoding="utf-8") as f:
            return json.load(f).get("clubs") or {}
    except (OSError, ValueError):
        return {}


def filler_ids(game, world):
    """[player id] the last Build of `world` named as filler players, or [] -- so a check can
    spot one without relying on the old "FL P00001" name (checktwins.py)"""
    import siderdir
    try:
        with open(os.path.join(siderdir.find(game), "livecpk", world, PLAYER_IDS), encoding="utf-8") as f:
            return list(json.load(f).get("fillers") or [])
    except (OSError, ValueError):
        return []


def last_build_ids(game, world):
    """the whole fl26playerids.json of the last Build of `world` ({"clubs": ..., "names": ...}), or {}:
    Build gives the world's own players those ids again (GitHub #126)"""
    import siderdir
    try:
        with open(os.path.join(siderdir.find(game), "livecpk", world, PLAYER_IDS), encoding="utf-8") as f:
            got = json.load(f)
        return got if isinstance(got, dict) else {}
    except (OSError, ValueError, TypeError):
        return {}


def with_local_ids(led, mine):
    """the players' part of a pinned id ledger (`led`) with what the last Build on this PC (`mine`,
    last_build_ids) gave players the ledger does not know: a copy or player added since that version
    keeps his id from Build to Build, and the ids of the ones taken out since stay retired. FL Testovi
    30.11.2026 (k050e, GigaPack made editable): three copies added to Aarhus GF got 173230-173232; the
    first taken out, the other two got 173230 and 173231 -- a pinned Build read only the ledger, so
    keep_id found nothing and the next free ids went out in order. The ledger wins wherever it says
    something: a place it lists, or an id it gives or retires, is never taken from `mine`.
    Returns (players part, how many places taken from `mine`)"""
    if not isinstance(mine, dict) or not isinstance(mine.get("clubs"), dict):
        return led, 0
    out = dict(led)
    clubs = {c: dict(ks) for c, ks in (led.get("clubs") or {}).items() if isinstance(ks, dict)}
    used = set()
    for ks in clubs.values():
        used.update(v for v in ks.values() if isinstance(v, int))
    for x in led.get("retired") or []:
        if str(x).isdigit():
            used.add(int(x))
    extra = {k: {c: dict(v) for c, v in (led.get(k) or {}).items() if isinstance(v, dict)}
             for k in ("names", "people")}
    n = 0
    for club, ks in mine["clubs"].items():
        if not isinstance(ks, dict):
            continue
        have = clubs.get(club) or {}
        for key, pid in ks.items():
            if str(club).isdigit() and not str(key).startswith("+"):
                continue                               # a game club's own player (keyed by his id)
            if key in have or not isinstance(pid, int) or pid in used:
                continue
            clubs.setdefault(club, {})[key] = pid
            used.add(pid)
            n += 1
            for k in ("names", "people"):
                v = ((mine.get(k) or {}).get(club) or {}).get(key) if isinstance(mine.get(k), dict) else None
                if v is not None:
                    extra[k].setdefault(club, {})[key] = v
    retired = list(led.get("retired") or [])
    retired += [x for x in mine.get("retired") or [] if str(x).isdigit() and int(x) not in used]
    out["clubs"], out["retired"] = clubs, retired
    for k in ("names", "people"):
        if extra[k] or k in led:
            out[k] = extra[k]
    return out, n


TWIN_SHARE = 0.9      # twin_build_ids: the share of new clubs two worlds must have in common


def twin_build_ids(game, world, plan, log=None):
    """the ids file of another world built from the same leagues, for a world built for the first
    time ({} when there is none): B155b, pepponeee98 19.10.2026. His Edit (EDIT00000000) went with
    a world of 0.2.3; 0.2.4 makes 30 players a new club, not 22, so the same recipe built under a
    new name numbered the new clubs' players afresh -- 6 of 4625 kept their id -- and the Edit
    showed other people. Only the world's own file (last_build_ids) was read. Now a world with no
    file of its own takes the file of the world whose new clubs are this plan's: nearly all of
    its clubs are new clubs of this plan, and it has nearly all of the plan's clubs the recipe
    gives players (TWIN_SHARE; a file of 0.2.3 lists only those, 229 of pepponeee98's 262), with
    the same NewLife clubs where both files say; the most alike first."""
    log = log or (lambda *_a: None)
    mine = {"%s/%d" % (p["name"], k) for p in plan.get("leagues") or [] for k in range(len(p.get("teams") or []))}
    if not mine:
        return {}
    told = mine & set(plan.get("players") or {}) or mine        # the clubs a recipe gives players
    now = club_newlife(plan)
    root = os.path.join(siderdir.find(game), "livecpk")
    best = None
    try:
        names = sorted(os.listdir(root))
    except OSError:
        return {}
    for w in names:
        if w == world or w.lower().endswith((".building", ".old")):
            continue
        got = last_build_ids(game, w)
        theirs = {k for k in got.get("clubs") or {} if "/" in k}
        both = told & theirs
        if not theirs or len(mine & theirs) < TWIN_SHARE * len(theirs) or len(both) < TWIN_SHARE * len(told):
            continue
        was = got.get("club_nl") if isinstance(got.get("club_nl"), dict) else {}
        said = [k for k in both if k in was and k in now]
        if said and sum(was[k] == now[k] for k in said) < TWIN_SHARE * len(said):
            continue
        score = (len(both), os.path.getmtime(os.path.join(root, w, PLAYER_IDS)))
        if best is None or score > best[0]:
            best = (score, w, got)
    if not best:
        return {}
    log("  player ids: %s has none of its own yet, so it keeps those of %s, built from the same leagues "
        "(%d of %d new clubs): an Edit or a career of %s shows the same players" % (world, best[1], best[0][0],
                                                                                  len(told), best[1]))
    return best[2]


def id_names(plan, ids):
    """{club: {player key: name}} for the keys in ids whose change names the player: the next
    Build keeps a key's id only for the same player"""
    out = {}
    for club, keys in ids.items():
        c = (plan.get("players") or {}).get(club) or {}
        adds = c.get("add") or []
        for key in keys:
            if key.startswith("+") and key[1:].isdigit():
                ch = adds[int(key[1:])] if int(key[1:]) < len(adds) else {}
            else:
                ch = (c.get("edits") or {}).get(key) or {}
            if ch.get("name"):
                out.setdefault(club, {})[key] = ch["name"]
    return out


def id_people(plan, ids):
    """{club: {player key: {"nl": NewLife id, "born": birth date}}} for the keys in ids whose
    change says who the player is (a NewLife squad's): the next Build finds him by it, wherever
    his place in the squad is then (lbplayers._keep_ids)"""
    out = {}
    for club, keys in ids.items():
        c = (plan.get("players") or {}).get(club) or {}
        adds = c.get("add") or []
        for key in keys:
            if key.startswith("+") and key[1:].isdigit():
                ch = adds[int(key[1:])] if int(key[1:]) < len(adds) else {}
            else:
                ch = (c.get("edits") or {}).get(key) or {}
            p = {k: str(ch[f]).strip() for k, f in (("nl", "newlife_id"), ("born", "birth_date"))
                 if str(ch.get(f, "")).strip()}
            if p:
                out.setdefault(club, {})[key] = p
    return out


def club_newlife(plan):
    """{new club key: its NewLife club id} of the plan's leagues"""
    out = {}
    for p in plan.get("leagues") or []:
        nl = (p.get("newlife") or {}).get("clubs") or []
        for k in range(len(p.get("teams") or [])):
            if k < len(nl) and str(nl[k] or "").strip() not in ("", "0"):
                out["%s/%d" % (p["name"], k)] = str(nl[k]).strip()
    return out


ID_PARTS = ("clubs", "names", "people", "club_nl")


def with_away(last):
    """the ids file (last_build_ids) with its "away" clubs back in each part where no club has the
    key now: a club of a league the recipe left out and added again finds its players' ids
    (B287). The rest stay gone (_keep_ids keeps their ids retired)."""
    away = last.get("away")
    if not isinstance(away, dict) or not away:
        return last
    out = dict(last)
    for part in ID_PARTS:
        a = away.get(part)
        if not isinstance(a, dict):
            continue
        cur = dict(last[part]) if isinstance(last.get(part), dict) else {}
        there = set(cur.values()) if part == "club_nl" else ()
        for club, v in a.items():
            if part != "club_nl" or v not in there:    # a NewLife club in the world now is its own
                cur.setdefault(club, v)
        out[part] = cur
    return out


def away_part(last, ids, now):
    """{part: {club: ...}} of the clubs the last Build's file lists (with_away, follow_clubs) and
    this Build gives no ids (ids): they wait in the file's "away" for the club to come back. A
    club follow_clubs put under "gone:" goes back under its own key, unless a club has it now.
    now: club_newlife of this Build; a NewLife club in it is not away, whatever key it had."""
    out = {}
    for part in ("clubs", "names", "people"):
        src = last.get(part)
        if not isinstance(src, dict):
            continue
        got = {}
        for club, v in src.items():
            key = club[5:] if club.startswith("gone:") and club[5:] not in ids else club
            if key not in ids:
                got.setdefault(key, v)
        if got:
            out[part] = got
    was = last.get("club_nl") if isinstance(last.get("club_nl"), dict) else {}
    away = set(out.get("clubs") or {})
    here = set(now.values())
    nl = {k: v for k, v in was.items() if k in away and v not in here}
    if nl:
        out["club_nl"] = nl
    return out


def club_tids(plan):
    """{"<league>/<k>": team id} of a plan's new clubs (idledger.club_tids)"""
    import idledger
    return idledger.club_tids(plan)


def follow_tids(last, before, now):
    """the ids file `last` with each club's players under the key its team id has now: before
    {"<league>/<k>": team id} of the plan `last` was built with, now the same of this plan
    (club_tids). Review 17.11.2026: the file keys a club by its place ("League/k"), so a league
    renamed lost all its players' ids (330 in the probe), and a club taken out moved the next one
    onto its key, whose named players then took the gone club's ids. A club whose team id is in
    no league now goes under "gone:<key>" (its players' ids retire, nobody else's take them); a key
    `before` does not know (a game club's, by its team id) stays. Returns (file, {keys now whose
    team id is the one the file's key had}) -- lbplayers._named_places names a place only there;
    (last, None) without `before`"""
    if not before:
        return last, None
    key_of = {}
    for k, t in now.items():                  # a league's own key last: it wins (club_tids' order)
        key_of[t] = k
    out, same = dict(last), set()
    for part in ID_PARTS:
        src = last.get(part)
        if not isinstance(src, dict):
            continue
        moved, rest = {}, []
        for club, v in src.items():
            t = before.get(club)
            if t is None:
                rest.append((club, v))
                continue
            to = key_of.get(t)
            if to is None:
                to = "gone:" + club
            elif part == "clubs":
                same.add(to)
            moved.setdefault(to, v)
        for club, v in rest:                  # a game club's (digit) or one of an older file
            moved.setdefault(club if club not in moved else "gone:" + club, v)
            if part == "clubs" and str(club).isdigit():
                same.add(club)
        out[part] = moved
    return out, same


def follow_clubs(last, now):
    """the last Build's ids file (last_build_ids) with its new clubs under their keys now: a
    NewLife club whose place in its league changed (a club before it left) is found by its
    NewLife id; one that left the world goes under a key no club has, so its players' ids are
    nobody else's. now: club_newlife of this Build's plan. A file of an older Build (no
    "club_nl") is taken as it is."""
    import collections
    was = last.get("club_nl")
    if not isinstance(was, dict) or not was:
        return last
    count = lambda d: collections.Counter(d.values())
    cw, cn = count(was), count(now)
    key_now = {v: k for k, v in now.items() if cn[v] == 1}
    out = dict(last)
    for part in ("clubs", "names", "people"):
        src = last.get(part)
        if not isinstance(src, dict):
            continue
        moved = {}
        for club, v in src.items():
            nl = was.get(club)
            if nl is None or cw[nl] != 1:
                to = club                              # a club of the game, or listed twice: as it is
            elif nl in key_now:
                to = key_now[nl]
            else:
                to = "gone:" + club                    # left the world
            moved.setdefault(to, v)
        out[part] = moved
    return out


def country_ids(base):
    """[(name, Country.bin id)] sorted by name: a player's Nationality is this id (measured: 146
    Brazil, 144 Argentina, 236 Spain on the game's own players). A name the table has twice
    carries its id, so each entry says which one it is."""
    import mkflags
    cty = mkflags.countries(mkflags.table("Country", [base]))
    seen = {}
    for fid, (en, names) in cty.items():
        if en:
            seen.setdefault(mkflags.title(en), []).append(fid)
    out = []
    for nm, ids in seen.items():
        for fid in ids:
            out.append((nm if len(ids) == 1 else "%s (%d)" % (nm, fid), fid))
    return sorted(out, key=lambda x: x[0].lower())


def shipped_parents(base):
    """[(regulation id, name)] of the shipped divisions (Competition code *_D<n>_LEAGUE) that
    have no league below them yet -- the ones a new division can go under. A link to a
    regulation the tables do not have counts as none: J1 League's points at 145, the old J2"""
    import re
    comp, regs = M.load(base, "Competition.bin"), M.load(base, "CompetitionRegulation.bin")
    code = {M.comp_cid(comp, i * M.COMP):
            bytes(comp[i * M.COMP + M.CODE_OFF:(i + 1) * M.COMP]).split(b"\0")[0].decode("latin-1")
            for i in range(len(comp) // M.COMP)}
    rows = {u16(regs[i * M.REG:(i + 1) * M.REG], M.R_ID): regs[i * M.REG:(i + 1) * M.REG]
            for i in range(len(regs) // M.REG)}

    def name(g):
        raw = bytes(g[M.R_NAME:M.R_NAME + M.NAME_SLOT]).split(b"\0")[0]
        try:
            return raw.decode("utf-8")
        except UnicodeDecodeError:
            return raw.decode("latin-1")
    out, halves = [], set()
    # a shipped split league (Scottish Premiership, 3F Superliga, Jupiler Pro League: a total of
    # type 9 and its phases) takes a division below it on its regular phase, as the Modpack's
    # Championship under 134 and fl26chain's split pair (#79/#81); listed under the league's name
    split_name = {M.reg_cid(g): name(g) for g in rows.values()
                  if g[M.R_TYPE] == fl26world.SPLIT_TOTAL and fl26world.fmt(g) == fl26world.F_TOTAL}
    for rid in sorted(rows):
        g = rows[rid]
        if g[M.R_TYPE] != 4 or u16(g, M.R_BELOW) in rows or fl26world.fmt(g) in fl26world.F_GROUPS:
            continue
        if not re.search(r"_D\d_LEAGUE$", code.get(M.reg_cid(g), "")):
            continue
        if fl26world.fmt(g) == fl26world.F_REGULAR:
            if M.reg_cid(g) in split_name:
                out.append((rid, split_name[M.reg_cid(g)]))
            continue
        # a shipped Apertura/Clausura season is a total (type 5) and its two halves (format 7, 8,
        # +0x06 the total): Liga BetPlay DIMAYOR I and II, MLS First and Second Round. Both halves
        # were listed, and Colombia read as two first divisions (GitHub #79): one entry now, the
        # first half under the season's name, as before the link goes on that half
        parent = u16(g, 0x06)
        if fl26world.fmt(g) in (7, 8) and parent in rows:
            if parent in halves:
                continue
            halves.add(parent)
            out.append((rid, name(rows[parent])))
            continue
        out.append((rid, name(g)))
    return sorted(out, key=lambda x: x[1].lower())


def shipped_calendar(base):
    """regulation ids of the game's leagues whose country plays February to December
    (CALENDAR_REGIONS): a division below one follows that season"""
    comp, regs = M.load(base, "Competition.bin"), M.load(base, "CompetitionRegulation.bin")
    region = {M.comp_cid(comp, i * M.COMP): M.dec_region(comp[i * M.COMP + M.REGION_OFF])
              for i in range(len(comp) // M.COMP)}
    return {u16(regs[i * M.REG:(i + 1) * M.REG], M.R_ID) for i in range(len(regs) // M.REG)
            if regs[i * M.REG + M.R_TYPE] == 4 and region.get(M.reg_cid(regs, i * M.REG)) in CALENDAR_REGIONS}


def split_regulars(base):
    """{regulation id of a shipped split league's regular phase: the split's total} -- the entry
    shipped_parents lists for the Scottish Premiership is 134, its clubs and country are 133's"""
    regs = M.load(base, "CompetitionRegulation.bin")
    rows = [regs[i * M.REG:(i + 1) * M.REG] for i in range(len(regs) // M.REG)]
    total = {M.reg_cid(g): u16(g, M.R_ID) for g in rows
             if g[M.R_TYPE] == fl26world.SPLIT_TOTAL and fl26world.fmt(g) == fl26world.F_TOTAL}
    return {u16(g, M.R_ID): total[M.reg_cid(g)] for g in rows
            if g[M.R_TYPE] == 4 and fl26world.fmt(g) == fl26world.F_REGULAR and M.reg_cid(g) in total}


def shipped_tiers(base):
    """{regulation id: division} of the game's leagues (1 = top), for saying which division a
    new league below one of them becomes"""
    regs = M.load(base, "CompetitionRegulation.bin")
    return {u16(regs[i * M.REG:(i + 1) * M.REG], M.R_ID): M.get_tier(regs[i * M.REG:(i + 1) * M.REG])
            for i in range(len(regs) // M.REG)}


def cup_field_of_region(regrow, region_of_cid, region, up):
    """(cup, top league, second league) for a new division 3 or lower under shipped league up, or
    None. The game fills a domestic cup from the region's first league -- the lowest regulation id
    -- and the league linked below it, and a new league gets a low id: England with League One,
    League Two and the National League added under the Championship (Evo-Web, 2026-10-01) played
    the FA Cup between League One and League Two only. fl26chain gives the cup back the two
    shipped divisions it has in the game (cuptop/cuplow on the league line)."""
    cup = home_cup(regrow, region_of_cid, region)
    r, seen = up, 0
    while r in regrow and M.get_tier(regrow[r]) > 1 and seen < 8:
        r, seen = u16(regrow[r], R_ABOVE), seen + 1
    low = u16(regrow[r], M.R_BELOW) if r in regrow else 0
    if not cup or r not in regrow or M.get_tier(regrow[r]) != 1 or low not in regrow:
        return None
    return cup, r, low


def home_cup(regrow, region_of_cid, region):
    """the domestic cup of a region (a knockout, not a two-club super cup), or None.

    GitHub #21. The game fills a domestic cup from the region's first league and the league
    linked below it. A shipped cup built for one division (the DFB-Pokal's 18, the Russian
    Cup's 16) does not survive that: with a new second division under its league it gets 38
    or 36 clubs, or only the new league's clubs when that league has the lower regulation id,
    and its bracket loses rounds. fl26chain puts the top league's clubs back; this names the
    cup it has to watch."""
    cups = sorted(rid for rid, g in regrow.items()
                  if rid < 1024 and g[M.R_TYPE] == 3 and g[M.R_TEAMS] & 0x3f > 2
                  and region_of_cid.get(M.reg_cid(g)) == region)
    return cups[0] if cups else None


def entries_of(base, cid):
    """how many clubs the shipped tables enter in competition cid (CompetitionEntry.bin): the
    clubs a league plays with, which its regulation's count need not say (Bundesliga: 20 v 18)"""
    ents = M.load(base, "CompetitionEntry.bin")
    return sum(1 for i in range(len(ents) // M.ENT) if M.ent_cid(ents, i * M.ENT) == cid)


def comp_conf(base, cid):
    """the confederation of the game's competition cid (Competition.bin +6, low three bits, see
    CONFED_OFF), or None"""
    comp = M.load(base, "Competition.bin")
    for i in range(len(comp) // M.COMP):
        c = comp[i * M.COMP:(i + 1) * M.COMP]
        if M.comp_cid(c) == cid and 2 <= c[M.FLAG_OFF] & 7 <= 7:
            return c[M.FLAG_OFF] & 7
    return None


def home_supercup(regrow, region_of_cid, region):
    """the super cup of a region (a two-club cup), or None. GitHub #29: the new second division
    under a shipped top flight also put one of its clubs into it; fl26chain swaps it out."""
    cups = sorted(rid for rid, g in regrow.items()
                  if rid < 1024 and g[M.R_TYPE] == 3 and g[M.R_TEAMS] & 0x3f == 2
                  and region_of_cid.get(M.reg_cid(g)) == region)
    return cups[0] if cups else None


# ---- plan: every id, region and link decided, nothing written ----

def clubs_room(base):
    """how many new clubs fit: the club table stops at TEAM_CAP (the wall a 1536th club met,
    fl26-800-klubova-igra), and every new club takes at least SQUAD_FIT of the PLAYER_CAP player
    records the installed patch set allows (SQUAD while they last, squad_size)"""
    n = lambda f, rec: len(pesdb.wesys_unpack(open(os.path.join(base, f), "rb").read())) // rec
    return min(TEAM_CAP - n("Team.bin", W.T_REC), (PLAYER_CAP - n("Player.bin", 312)) // SQUAD_FIT)


def smaller_squads(counts, over, per):
    """the largest squad below per that frees `over` player records, each new club keeping
    min(its squad, the new size); None when even SQUAD_FIT does not"""
    counts = list(counts)
    for p in range(per - 1, SQUAD_FIT - 1, -1):
        if sum(max(0, c - p) for c in counts) >= over:
            return p
    return None


def squad_of(r):
    """the places of a new club in world r (a recipe or a plan): its "squad" (World options >
    Players per new club), SQUAD_BASE to SQUAD_MAX, SQUAD_BASE when it has none"""
    try:
        n = int((r or {}).get("squad") or SQUAD_BASE)
    except (TypeError, ValueError):
        n = SQUAD_BASE
    return max(SQUAD_BASE, min(SQUAD_MAX, n))


def use_squad(r):
    """make world r's squad the one this Build (and Mod Studio's pages) work with: SQUAD here and
    in lbplayers, which read it everywhere a new club's places are counted. Returns it"""
    global SQUAD
    import lbplayers
    SQUAD = lbplayers.SQUAD = squad_of(r)
    return SQUAD


def squad_size(have, made):
    """the squad each of `made` new clubs gets when the tables hold `have` players: SQUAD, unless
    the player records left run out first -- then as many as they give each, down to SQUAD_FIT
    (clubs_room refuses a world below that)"""
    return max(SQUAD_FIT, min(SQUAD, (PLAYER_CAP - have) // max(made, 1)))


def august_countries(recipe):
    """the game's countries the recipe moves from February-December to August-May
    ("game_seasons", 0.2.0; the older "saudi_august" is Saudi Arabia)"""
    got = [c for c in recipe.get("game_seasons") or [] if c in GAME_SEASONS]
    if recipe.get("saudi_august") and "Saudi Arabia" not in got:
        got.append("Saudi Arabia")
    return sorted(got)


def august_regions(recipe):
    return {GAME_SEASONS[c][0] for c in august_countries(recipe)}


def august_leagues(recipe):
    """regulation ids of the game's leagues the recipe moves to August-May"""
    return {r for c in august_countries(recipe) for r in GAME_SEASONS[c][1]}


def pl_saudi_august(recipe, region):
    """whether the recipe moves the game's calendar-year region `region` to August-May"""
    return region in august_regions(recipe)


def prev_pins(prev):
    """{league name, lower case: what the last Build gave it} from that Build's plan (its
    leaguebuilder-plan.json): a league built before keeps its competition, regulation and
    region ids and its new clubs' team ids, so a league added, removed or moved in front of it
    does not hand every league after it new ids. A Master League career, a Kit Server map.txt
    and the scoreboard map all hold those ids (audit 12.10.; only NewLife clubs kept theirs)."""
    out = {}
    for q in list((prev or {}).get("away_leagues") or []) + list((prev or {}).get("leagues") or []):
        if isinstance(q, dict) and q.get("name"):
            out[str(q["name"]).strip().lower()] = q
    return out


def away_leagues(prev, names):
    """[{name, teams, club_names}] of the leagues the last Build had (or kept as away itself) and
    the recipe has not now: their new clubs' team ids wait in the plan, and a league added again
    gets them back (prev_pins), and no other new club takes them while one is free (B287,
    pepponeee98 29.10.: a league removed and added again came back with other team and player ids,
    and the Edit made with it no longer fitted)"""
    now = {str(n).strip().lower() for n in names}
    out, seen = [], set()
    for q in list((prev or {}).get("leagues") or []) + list((prev or {}).get("away_leagues") or []):
        if not isinstance(q, dict) or not q.get("name") or not q.get("teams"):
            continue
        k = str(q["name"]).strip().lower()
        if k in now or k in seen:
            continue
        seen.add(k)
        out.append({"name": q["name"], "teams": [t if isinstance(t, int) else None for t in q["teams"]],
                    "club_names": list(q.get("club_names") or [])})
    return out


def prev_clubs(prev):
    """{club name, lower case: team id} of the last Build's new clubs whose name is the only one
    of its kind in that world: a club moved to another league of the recipe (promoted, relegated,
    put in another group) is the same club and keeps its id (pop1806, 14.11.2026)"""
    seen, twice = {}, set()
    for q in list((prev or {}).get("leagues") or []) + list((prev or {}).get("others") or []):
        if not isinstance(q, dict):
            continue
        for t, nm in zip(q.get("teams") or [], q.get("club_names") or []):
            nm = str(nm or "").strip().lower()
            if not nm or not isinstance(t, int):
                continue
            if nm in seen and seen[nm] != t:
                twice.add(nm)
            seen[nm] = t
    return {nm: t for nm, t in seen.items() if nm not in twice}


def used_tids(prev):
    """every team id an earlier Build of this world gave a club, sorted: the last Build's (its
    leagues, its other clubs, the leagues it kept as away) and the ones Builds before it had
    retired (the plan's retired_tids). An id a club once had is not given to ANOTHER club while
    a free one is left -- a kit, crest or face somebody made for that id would turn up on the
    wrong club (pop1806, 14.11.2026: a renamed club's old id went to another club a Build later)"""
    out = {t for t in (prev or {}).get("retired_tids") or [] if isinstance(t, int)}
    for key in ("leagues", "others", "away_leagues"):
        for q in (prev or {}).get(key) or []:
            if isinstance(q, dict):
                out |= {t for t in q.get("teams") or [] if isinstance(t, int)}
    out |= set(prev_swaps(prev).values())
    return sorted(out)


def prev_swaps(prev):
    """{game club's team id: team id} of the new clubs an earlier Build made to take a game club's
    places (a swap with a name, game_clubs swap_id): the next Build gives each the same id (review
    18.11.2026: a swap counted up into a club's id, that club got another one and Build stopped)"""
    out = {}
    for q in (prev or {}).get("leagues") or []:
        for g in ((q or {}).get("game_clubs") or {}).values() if isinstance(q, dict) else ():
            if (isinstance(g, dict) and isinstance(g.get("swap"), dict) and isinstance(g.get("swap_id"), int)
                    and isinstance(g.get("id"), int)):
                out.setdefault(g["id"], g["swap_id"])
    return out


# GitHub #98: groups of one division. fl26chain.c takes at most this many sets, leagues a side
MAX_GSETS, MAX_GSIDE = 64, 96   # lab 20/11/2026: 32 -> 96 (fl26chain MAX_GSIDE), the Argentine Regional's 70 zones


def below_of(out, rid):
    """the league of the recipe linked below league `rid`: of a set of groups (group_sets) the one
    the game links, else the first one under it, else None"""
    under = [q for q in out if q["above"] == rid]
    return next((q for q in under if q.get("link", True)), under[0] if under else None)


def group_sets(out, regrow, base, errs, names, *, shipped=None, fl27=None):
    """GitHub #98 -- the leagues of one division with groups below them, as sets fl26chain.dll
    moves at once: [{"ups": [(rid, clubs it sends down)], "lows": [(rid, clubs it sends up, the
    league above it)]}]. A division: leagues with the same above, and leagues whose aboves are
    of one division (nine Serie D groups under three Serie C groups). A set is the leagues above
    a division and the division, when either side has more than one league; one league under
    one is a plain pair, as before. Of each set only the group with the lowest regulation id is
    linked to its league above in the tables (p["link"]): the game follows one link down from a
    league (+0x7e) and one up (+0x7c), and with three groups linked to Serie B it put the same
    relegated clubs into all three and lost the promoted ones. Problems go to errs."""
    lows = [p for p in out if p["above"]]
    up = {}

    def find(x):
        while up.get(x, x) != x:
            x = up[x]
        return x

    def join(a, b):
        a, b = find(a), find(b)
        if a != b:
            up[max(a, b)] = min(a, b)
    changed = True
    while changed:
        changed = False
        for i, p in enumerate(lows):
            for q in lows[i + 1:]:
                if find(p["rid"]) != find(q["rid"]) and find(p["above"]) == find(q["above"]):
                    join(p["rid"], q["rid"])
                    changed = True
    divs = {}
    for p in lows:
        divs.setdefault(find(p["rid"]), []).append(p)
    ours = {p["rid"]: p for p in out}
    # The editor has already loaded the shipped leagues. Build still uses the game tables.
    fl27 = FL27 if fl27 is None else fl27
    gname = dict(shipped_parents(base)) if shipped is None else {r: row[0] for r, row in shipped.items()}
    label = lambda r: ours[r]["name"] if r in ours else gname.get(r, "regulation %d" % r)
    def size(r):
        if r in ours:
            return ours[r]["clubs"]
        if shipped is not None:
            return shipped.get(r, (None, 0, False))[1]
        return entries_of(base, M.reg_cid(regrow[r])) if r in regrow else 0
    sets = []
    for _k, D in sorted(divs.items()):
        D = sorted(D, key=lambda p: p["rid"])
        U = sorted({p["above"] for p in D})
        for p in D:
            p["link"] = True
        if len(U) == 1 and len(D) == 1:
            continue
        # lab 21/11/2026 (Argentina): a division moved by fl26join's regional pyramid mover (the world file's
        # `jline fl26_join_regional` line, "mover": "regional" on each of its leagues) is no set of fl26chain's:
        # the mover places every club at New Year (zones by region, relegation by filiation, play-offs' results).
        # The game still follows one link down from a league: the first group keeps it, as in a set
        if all(q.get("mover") == "regional" for q in D):
            for q in D[1:]:
                q["link"] = False
            continue
        what = "%s (groups under %s)" % (", ".join(p["name"] for p in D), ", ".join(label(r) for r in U))
        bad = []
        # B404 (Vicentico 10.11.2026, GigaPack beta 1): FL 2027 plays Argentina February to
        # December, so the Primera Nacional's two zones of 18 under the Liga Profesional were
        # refused here and the pack had a 24 and a made-up third division of 12. fl26chain moves
        # a set in whichever season-end pass writes its leagues (apply_pre/post wrap the New
        # Year one too), so a set is fine when it all plays the one season: every group and
        # every league above it February-December, or none of them
        cal = lambda q: bool(q.get("calendar") or q.get("follows_calendar"))
        on_cal = {cal(p) for p in D} | {cal(ours[r]) for r in U if r in ours}   # (a group under a
        # league of the game follows its season: follows_calendar is that league's)
        if len(on_cal) > 1:
            bad.append("leagues of a February-December season and of an August-May one together")
        elif True in on_cal and not fl27:
            # (FL 2027 only, as its changelog says: in FL26 such a set was always refused and no
            # season of one was ever played there -- review 11.11.2026)
            bad.append("a February-December season (that is for FL 2027 only)")
        for p in D:
            for w, on in (("a split", p.get("split") and not p.get("apertura")), ("Apertura/Clausura", p.get("apertura")),
                          ("cup_join", p.get("cup_join"))):
                if on:
                    bad.append("%s has %s" % (p["name"], w))
        for r in U:
            q = ours.get(r)
            # a split league above (FL 2027, 08.11.2026: the Prva liga Srbije over the four Srpska
            # liga groups): the set moves on its total's table and fl26chain brings the regular
            # phase along (splits_post). Not under Apertura/Clausura: its total has no table
            if q and (q.get("apertura") or (q.get("split") and not fl27)):
                bad.append("%s above them is %s" % (q["name"], "Apertura/Clausura" if q.get("apertura") else "split"))
            game_split = (shipped.get(r, (None, 0, False))[2] if shipped is not None else
                          r in regrow and fl26world.fmt(regrow[r]) == fl26world.F_REGULAR)
            if q is None and game_split:
                bad.append("%s above them is a split season of the game" % label(r))
        if len(U) > 1 and any(r not in ours for r in U):
            bad.append("the leagues above them are of the game and of the recipe")
        if len(U) > MAX_GSIDE or len(D) > MAX_GSIDE:
            bad.append("%d leagues above, %d groups -- %d a side at most" % (len(U), len(D), MAX_GSIDE))
        if bad:
            _problem(errs, names, "%s: groups of one division cannot have %s" % (what, "; ".join(bad)))
            continue
        tiers = {p["tier"] for p in D}
        if len(tiers) > 1:
            _problem(errs, names, "%s: the groups are on divisions %s -- one division" % (what, sorted(tiers)))
            continue
        total = sum(p["exchange"] for p in D)
        given = {r: ours[r]["relegate"] for r in U if r in ours and ours[r].get("relegate") is not None}
        rest = [r for r in U if r not in given]
        left = total - sum(given.values())
        # B528 (Dolokhov 23.11.2026, a Hungarian county pyramid): an upper league with no relegate of
        # its own sends down what the groups right under it send up. Baranya Megyei II. (three groups
        # of 1 under it) had 2 relegation places in the game, as Tolna's and Somogy's (one group, two
        # groups): the even share of the 6 the set's groups send gave each 2, where 3 / 1 / 2 add up.
        # The even share stays for counts that do not add up that way
        own = {r: sum(p["exchange"] for p in D if p["above"] == r) for r in rest}
        if rest and sum(own.values()) == left:
            down = dict(given)
            down.update(own)
        elif not rest:
            down = given
        elif left < 0 or left % len(rest):
            _problem(errs, names, "%s: the groups send %d clubs up, which do not share out evenly between %s "
                                  "-- give each its relegate" % (what, total, ", ".join(label(r) for r in rest)))
            continue
        else:
            down = dict(given)
            down.update((r, left // len(rest)) for r in rest)
        if sum(down.values()) != total:
            _problem(errs, names, "%s: %d go down, %d go up -- relegate and exchange must add up to the same"
                                  % (what, sum(down.values()), total))
            continue
        if not total:
            _problem(errs, names, "%s: no club goes up or down" % what)
            continue
        over = [label(r) for r, n in down.items() if n >= size(r)]
        over += [p["name"] for p in D if p["exchange"] >= p["clubs"]]
        if over:
            _problem(errs, names, "%s: %s would send all its clubs" % (what, ", ".join(over)))
            continue
        for p in D[1:]:
            p["link"] = False
        for p in D:
            p["group"] = len(sets)
        sets.append({"ups": [(r, down[r]) for r in U], "lows": [(p["rid"], p["exchange"], p["above"]) for p in D]})
    if len(sets) > MAX_GSETS:
        _problem(errs, names, "%d sets of groups, fl26chain.dll takes %d" % (len(sets), MAX_GSETS))
    return sets


PROMO_SIZES = (2, 4, 8, 16, 32)
PROMO_LAST_DAY = 148           # the big-league calendar's last day with the largest shift (142 + 6)
PROMO_SHORT = {"Relegation Play-off": "Rel. Play-off", "Promotion Play-off": "Prom. Play-off"}


def promo_default_name(league, what, taken=()):
    """the name Build gives a play-off the recipe names not (playoff_name): "<league> <what>", short
    enough for the game's lists. B489 (Dolokhov, 16.11.2026, a Hungarian world) and B477 (GigaPack,
    15.11.): Competition Info -> Select Competition drew a play-off of a longer name as a crest with
    no name ("Megyei I. Osztály ... Relegation Play-off", "Ukrainian First League Relegation
    Play-off", 42), as Kick Off's league list does past LONGEST_NAME (#101, measured 38 shown, 39
    blank). So: the league's whole name with "Relegation/Promotion Play-off", then "Rel./Prom.
    Play-off", then "Play-off"; still too long, the league's leading words go one by one (its last
    words tell the groups of a division apart: "... Szabolcs-Szatmár-Bereg"), and a single word
    longer than all is cut. A name already in taken (two play-offs that came out the same) gets
    " 2", " 3" ... in place of its last letters."""
    words = league.split() or [league]
    name = None
    for k in range(len(words)):
        head = " ".join(words[k:])
        for w in (what, PROMO_SHORT.get(what, what), "Play-off"):
            if len("%s %s" % (head, w)) <= LONGEST_NAME:
                name = "%s %s" % (head, w)
                break
        if name:
            break
    if name is None:
        name = "%s Play-off" % words[-1][:LONGEST_NAME - len(" Play-off")]
    n, out = 1, name
    while out.lower() in {t.lower() for t in taken}:
        n += 1
        tail = " %d" % n
        out = name[:LONGEST_NAME - len(tail)].rstrip() + tail
    return out


def split_playoff_name(league, tag, kind="Playoffs"):
    """the name of an Apertura or Clausura playoff (playoff_cups): "<league> Apertura Playoffs", kept
    to LONGEST_NAME as promo_default_name keeps a play-off's (B489). 19.11.2026, GigaPack 1.0 review:
    "Primera División de El Salvador Apertura Playoffs" (49) and seven more of Central America were
    left long, and Competition Info draws such a name blank. Too long, the words after the league's
    last small word ("de", "of": the country) come first -- "El Salvador Apertura Playoffs",
    "Guatemala ...", "Honduras ...", "Nicaragua ..." -- else its leading words go one by one, never to
    start on a small word; one word longer than all is cut."""
    what = "%s %s" % (tag, kind)       # PR #155: "Final" for the finals of a play-off of groups, "Grand Final"
    words = league.split() or [league]
    full = "%s %s" % (" ".join(words), what)
    if len(full) <= LONGEST_NAME:
        return full
    small = [k for k in range(1, len(words) - 1) if words[k][:1].islower()]
    if small:
        name = "%s %s" % (" ".join(words[small[-1] + 1:]), what)
        if len(name) <= LONGEST_NAME:
            return name
    for k in range(len(words)):
        if k and not words[k][:1].isupper() and not words[k][:1].isdigit():
            continue
        name = "%s %s" % (" ".join(words[k:]), what)
        if len(name) <= LONGEST_NAME:
            return name
    return "%s %s" % (words[-1][:max(1, LONGEST_NAME - len(what) - 1)], what)


def promo_cups(out, regrow, base, gsets=()):
    """the promotion / relegation play-offs of the recipe's "playoff" keys: knockouts of the
    league's places (as the Apertura playoffs, kind "promo"), filled the day after the last
    league round of the leagues in it (PROMO_LAST_DAY for a league not on the big-league
    calendar or of the game) and played on free days after it, before the July turn. promo_up,
    promo_low and promo_hold go to the world file's poff line (poff_lines).

    A February-December season (FL 2027, 11.11.2026: Norway's and Sweden's ties, Iceland's and
    Chile's places): filled after the leagues' real last weekend (promo_cal_last) and played in
    December, before New Year -- fl26swiss fills it when the last of its leagues is over
    (ccup_fill_leagues_over) and fl26chain reads its winner in the New Year pass, which moves
    those leagues (groups_pre)."""
    by_name = {p["name"].lower(): p for p in out}
    cal = lambda q: bool(q and (q.get("calendar") or q.get("follows_calendar")))
    lands = {}
    ours = {p["rid"]: p for p in out}
    size = lambda r: ours[r]["clubs"] if r in ours else entries_of(base, M.reg_cid(regrow[r]))
    given = [q["promo_name"] for q in out if q.get("promo") and q.get("promo_name")]
    taken = lambda res: given + [c["name"] for c in res]      # promo_default_name: no two the same
    res = []
    for p in out:
        po = p.get("promo")
        if not po:
            continue
        if not p["above"]:
            raise BuildError("%s: a play-off for promotion needs a league above it" % p["name"])
        up = ours.get(p["above"])
        # the league above may be a split (08.11.2026): its places are then its groups' places
        # (split_place), the phases' ids filled in by build() after mksplit
        on_cal = cal(p)
        if p.get("split") or p.get("apertura") or (up and (up.get("apertura") or (on_cal and up.get("split")))):
            raise BuildError("%s: a play-off for promotion is for leagues of one table each, the league "
                             "above one table or (August-May only) a split -- not Apertura/Clausura"
                             % p["name"])
        if on_cal:
            fl27_only(p["name"], "a play-off for promotion in a February-December season")
            if up is not None and not cal(up):
                raise BuildError("%s: its play-off is for two leagues of the one season" % p["name"])
        n = p["exchange"]
        if po.get("tie"):
            if po.get("places") or po.get("with"):
                raise BuildError("%s: a play-off is a tie or places, not both" % p["name"])
            if n < 1:
                raise BuildError("%s: a tie play-off needs an exchange of 1 or more" % p["name"])
            m = size(p["above"])
            if p.get("group") is not None:
                g = gsets[p["group"]]
                n_up = dict(g["ups"])[p["above"]]
                entry, hold = [(p["above"], m - n_up + 1), (p["rid"], n)], None
            else:
                entry, hold = [(p["above"], m - n + 1), (p["rid"], n)], None
            tag, what = "R", "Relegation Play-off"
        else:
            places = po.get("places") or []
            try:
                a, b = int(places[0]), int(places[-1])
            except (TypeError, ValueError, IndexError, KeyError):
                raise BuildError("%s: the play-off's places are [first, last]" % p["name"])
            if not 1 <= a <= b <= p["clubs"]:
                raise BuildError("%s: play-off places %d to %d of %d clubs" % (p["name"], a, b, p["clubs"]))
            grp = [p]
            for nm in po.get("with") or []:
                q = by_name.get(str(nm).strip().lower())
                if q is None or q is p or q.get("group") is None or q.get("group") != p.get("group"):
                    raise BuildError("%s: the play-off's %r is not another group of its division" % (p["name"], nm))
                if b > q["clubs"]:
                    raise BuildError("%s: %s has no %d. place" % (p["name"], q["name"], b))
                grp.append(q)
            if not a <= n <= b:
                raise BuildError("%s: the play-off of places %d to %d decides the place of its %d. club "
                                 "(exchange) -- it must be one of them" % (p["name"], a, b, n))
            entry, hold = [(q["rid"], pos) for pos in range(a, b + 1) for q in grp], (p["rid"], n)
            tag, what = "U", "Promotion Play-off"
        k = len(entry)
        if k not in PROMO_SIZES:
            raise BuildError("%s: a play-off of %d clubs -- 2, 4, 8, 16 or 32" % (p["name"], k))
        order = [split_place(ours.get(r), r, pos) for r, pos in
                 (entry[i] for j in range(k // 2) for i in (j, k - 1 - j))]     # first v last ...
        leagues = sorted({r for r, _pos in entry})
        last, busy = 0, []
        if on_cal:
            # plain days of the year: the last round of each league, then the country's cup
            # (CALENDAR_CUP_DATE_DAYS: its final in November) and Europe's days kept clear
            if not lands:
                import mkflags
                lands.update(cty=mkflags.countries(mkflags.table("Country", [base])), confed=confederations(base))
            last = max(promo_cal_last(ours.get(r), lands) for r in leagues)
            busy = list(CALENDAR_CUP_DATE_DAYS) + (list(CCUP_DAYS) if any(
                (ours.get(r) or {}).get("europe") for r in leagues) else [])
            need = 2 * (k.bit_length() - 1) + 1
            days = None
            # need - 2: the days its matches take (the first round of four clubs is the semi-final)
            for count in (max(7, need), need, max(1, need - 2)):   # fl26swiss takes the last day for any more
                try:
                    days = playoff_days(last, busy, count, calendar=True)
                    break
                except BuildError:
                    pass
            if days is not None and len(days) < 7:
                # B450 (juanjose6124, 13.11.): fl26swiss dates a knockout with the game's seven records
                # (round of 16, quarter-finals, semi-finals: two legs each; the final), and a list of
                # five or three days was not taken at all -- the play-off of a league that ends in
                # December (GigaPack: cups 720 and 733) was never played. A knockout of four plays the
                # last three records, of two the last one: the days found end with those, and the rounds
                # in front, which have no match, get days before them. B446 (the same day): so a league
                # that ends on 8 December still holds a play-off of eight -- five days, not seven.
                pad = 7 - len(days)
                days = [max(1, days[0] - 3 * (pad - i)) for i in range(pad)] + days
            if days is None:
                raise BuildError("%s: no days left for the play-off before New Year (its leagues end on "
                                 "day %d)" % (p["name"], last))
            res.append({"name": p.get("promo_name") or promo_default_name(p["name"], what, taken(res)),
                        "code": "FL_%03d_%sPO" % (p["rid"], tag), "kind": "promo", "logo": p.get("promo_logo") or p.get("logo"),
                        "country": p["country"], "region": p["region"], "groups": 0, "league": p["rid"],
                        "entry": order, "promo_up": p["above"], "promo_low": p["rid"], "promo_hold": hold,
                        "opts": {"fill": last + 1, "national": 1, "days": days}})
            continue
        for r in leagues:
            q = ours.get(r)
            if q and q.get("split"):
                sp = q["split"]
                d1, d2 = split_days(sp["legs"] * rounds_of(q["clubs"]),
                                    group_rounds(sp))
                d = d1 + d2
            else:
                d = league_days(r, q["legs"] * rounds_of(q["clubs"])) if q else []
            last = max(last, season_ord(d[-1]) if d else season_ord(PROMO_LAST_DAY))
            busy += d
        # a day for each leg of each round and the final (fl26swiss takes the last for any more)
        days = playoff_days(season_day(last), busy, max(7, 2 * (k.bit_length() - 1) + 1))
        if season_ord(days[-1]) >= 360:
            raise BuildError("%s: no days left for the play-off before July" % p["name"])
        res.append({"name": p.get("promo_name") or promo_default_name(p["name"], what, taken(res)),
                    "code": "FL_%03d_%sPO" % (p["rid"], tag), "kind": "promo", "logo": p.get("promo_logo") or p.get("logo"),
                    "country": p["country"], "region": p["region"], "groups": 0, "league": p["rid"],
                    "entry": order, "promo_up": p["above"], "promo_low": p["rid"], "promo_hold": hold,
                    "opts": {"fill": season_day(last + 1), "national": 1, "days": days}})
    return res


CAL_PROMO_LAST = 346           # the game's own February-December leagues are over by then (caltab.py)
CAL_PROMO_END = 362            # 29 December: the last day a play-off of such a season may take


def real_calendar(p, cty, confed):
    """realcal's (first, last, break, break, days, also) of plan league p, or None: the recipe
    league's "real_calendar", its country's and tier's, its confederation's (rcal_lines)"""
    import mkflags
    import realcal
    en = mkflags.title((cty.get(p.get("country")) or ("", None))[0] or "")
    return realcal.calendar_of(en, int(p.get("tier") or 1), (confed or {}).get(p.get("country")),
                               bool(p.get("calendar") or p.get("follows_calendar")), p.get("real_calendar"))


def promo_cal_last(q, lands):
    """the last day of the year a February-December league can play a round on: three days
    past its real calendar's last (fl26swiss moves that day within its week, eday), or
    CAL_PROMO_LAST for a league of the game (q None) or one without a real calendar"""
    c = real_calendar(q, lands["cty"], lands["confed"]) if q and not q.get("exhibition") else None
    return c[1] + 3 if c and c[0] < c[1] else CAL_PROMO_LAST


def split_place(q, r, pos):
    """(league, place) of a play-off's entry; a place of a split league is a place of one of its
    groups -- ("group", league, k) until build() knows the phases' ids (mksplit), the k-th group
    holding the places after the groups before it"""
    if not q or not q.get("split") or q.get("apertura"):
        return (r, pos)
    at = pos
    for k, g in enumerate(q["split"]["groups"]):
        if at <= g:
            return (("group", r, k), at)
        at -= g
    raise BuildError("%s: no %d. place in its groups %s" % (q["name"], pos, q["split"]["groups"]))


def poff_lines(pl):
    """the play-offs of the plan (promo_cups) as fl26world.group_lines takes them, with the
    knockout's regulation from the Build's cup_ids"""
    ids = pl.get("cup_ids") or {}
    out = []
    for c in pl.get("home_cups") or []:
        if c.get("kind") != "promo":
            continue
        ko = (ids.get("ccup:" + c["code"]) or {}).get("ko")
        if ko:
            out.append((ko, c["promo_up"], c["promo_low"], c.get("promo_hold"), c["entry"]))
    return out


def zone_homes(pl, homes, set_of=None, said=None):
    """adds to `homes` ({group rid: team ids}) the clubs whose home a group is: by region, then by
    the group's `zone_clubs`. Regions: a group that covers regions of its country (`zones`) is the
    home of every club of the country's leagues whose region is one of them -- the clubs above it,
    and the clubs of the groups below it that come up into the set -- so a club relegated into the
    set goes to its own region's group (Bayern's to Regionalliga Bayern) and not to the one with
    the most room. zone_clubs: the clubs of the leagues above (or further up) a group names, a name
    a club of this Build's leagues, a number a team id (a club of the game's own leagues); they are
    for the clubs no region places. A club with a region that a group of the set covers goes there
    even when another group's zone_clubs names it (kb4 D3, 09.12.2026: the GigaPack's NB III groups
    name clubs by an older list, and 6 of 16 NB II clubs with regions of their own went to a group
    of another region; mato: "Regija pobjeduje"); `said`, a list, gets (team id, the group that
    named it, the region's group) of each. `set_of` ({group rid: set}) tells the sets apart: a club
    has one home in each set (FL 2027, 08.11.2026: a Super Lig club's region group in the TFF 2.
    Lig and again in the TFF 3. Lig below it); None is one set. A club of a group stays that
    group's in its set; a name no league has, or a club named by two groups of one set, is a
    BuildError"""
    set_of = set_of or {}
    by_name = {}
    for p in pl["leagues"]:
        for k, t in enumerate(p.get("teams") or []):
            nm = str((p.get("club_names") or [])[k] if k < len(p.get("club_names") or []) else "").strip().lower()
            if nm and isinstance(t, int):
                by_name.setdefault(nm, t)
    member = {}
    for r in homes:
        member.setdefault(set_of.get(r), set()).update(homes[r])
    # regions first: a club of a group of the set stays its own group's (member)
    by_region = {}                      # (set, team id) -> the name of its region's group
    for p in pl["leagues"]:
        if p["rid"] not in homes or not p.get("zones"):
            continue
        g, mine = set_of.get(p["rid"]), {str(z).strip().lower() for z in p["zones"]}
        for q in pl["leagues"]:
            if q is p or str(q.get("zone_country") or "").lower() != str(p.get("zone_country") or "").lower():
                continue
            for k, t in enumerate(q.get("teams") or []):
                z = club_zone(q, k)
                if not isinstance(t, int) or not z or z.lower() not in mine:
                    continue
                if t in member.get(g, ()) or (g, t) in by_region:
                    continue
                by_region[(g, t)] = p["name"]
                homes[p["rid"]].append(t)
    # then zone_clubs, for the clubs no region placed
    where = {}
    for p in pl["leagues"]:
        if p["rid"] not in homes:
            continue
        g = set_of.get(p["rid"])
        for x in p.get("zone_clubs") or []:
            s = str(x).strip()
            t = int(s) if s.isdigit() else by_name.get(s.lower())
            if t is None:
                raise BuildError("%s: zone_clubs names %r, a club none of the leagues has" % (p["name"], s))
            if t in member.get(g, ()):
                continue
            if where.get((g, t), p["name"]) != p["name"]:
                raise BuildError("%s and %s both have %s in zone_clubs" % (where[(g, t)], p["name"], s))
            where[(g, t)] = p["name"]
            if (g, t) in by_region:
                if by_region[(g, t)] != p["name"] and said is not None:
                    said.append((t, p["name"], by_region[(g, t)]))
                continue
            homes[p["rid"]].append(t)


def club_zone(p, k):
    """the region of the club at place k of league p (recipe or plan): its own (club_zones), else
    the league's when the league covers one region only, else "" -- a club of a group of several
    regions has no region until it is given one"""
    own = [str(x or "").strip() for x in p.get("club_zones") or []]
    if k < len(own) and own[k]:
        return own[k]
    zs = [str(x or "").strip() for x in p.get("zones") or [] if str(x or "").strip()]
    return zs[0] if len(zs) == 1 else ""


def zone_land(cty, country):
    """the one name of a country for the regions: a league's country may be its code ("Hkg") or its
    name ("Hong Kong"), and recipe_from_plan gives it back as the name (test_world_roundtrip,
    hk_two_tiers 08.12.2026) -- both are the name of Country.bin, title case. A country Country.bin
    does not know stays as written"""
    import mkflags
    s = str(country or "").strip()
    fid = mkflags.by_name(cty, s) if s else None
    if fid is None or fid not in cty or not cty[fid][0]:
        return s
    return mkflags.title(cty[fid][0])


def zone_lands(cty, zones):
    """the recipe's {country: [region, ...]} keyed by zone_land; anything that is not that shape is
    passed on as it is, for zone_problems to say so"""
    if not isinstance(zones, dict):
        return zones
    out = {}
    for c, v in zones.items():
        k = zone_land(cty, c)
        if k in out and isinstance(out[k], list) and isinstance(v, list):
            out[k] = out[k] + v
        else:
            out[k] = v
    return out


def zone_problems(out, zones, gsets=()):
    """the recipe's regions, in plain words (plan() reports them all). `zones` is the recipe's
    {country name: [region, ...]} (Mod Studio's Regions of a country: Hungary's counties, say);
    a league's `zones` the regions a group covers, `club_zones` each club's region by place. A
    region is only for a group of a division (several leagues under one league), one region is in
    one group of a division at most, and every region named is one of its country's"""
    errs = []
    if zones not in (None, {}) and not (isinstance(zones, dict) and all(isinstance(v, list) for v in zones.values())):
        return ["zones: a list of region names for each country ({\"Hungary\": [\"Baranya\", ...]})"]
    known = {str(c).strip().lower(): [str(z).strip() for z in v if str(z or "").strip()]
             for c, v in (zones or {}).items()}
    for c, v in (zones or {}).items():
        dup = sorted({z for z in known[str(c).strip().lower()]
                      if [x.lower() for x in known[str(c).strip().lower()]].count(z.lower()) > 1})
        if dup:
            errs.append("%s: the region %s is in the list twice" % (c, dup[0]))
    lows = {}
    for i, g in enumerate(gsets or []):
        for r, _n, _a in g["lows"]:
            lows[r] = i
    by_rid = {p["rid"]: p for p in out}
    for p in out:
        country = str(p.get("zone_country") or "")
        allowed = {z.lower() for z in known.get(country.lower(), [])}
        if p.get("zones"):
            if p["rid"] not in lows:
                errs.append("%s: regions are for a group of a division (several leagues under one league) -- %s "
                            "is not one; take its regions off" % (p["name"], p["name"]))
            if not allowed:
                errs.append("%s: %s has no regions -- give them with Regions of a country" % (p["name"], country))
            else:
                for z in p["zones"]:
                    if z.lower() not in allowed:
                        errs.append("%s: %r is not one of %s's regions" % (p["name"], z, country))
            seen = [z.lower() for z in p["zones"]]
            if len(set(seen)) != len(seen):
                errs.append("%s: a region is ticked twice" % p["name"])
        for k, z in enumerate(p.get("club_zones") or []):
            if not z:
                continue
            nm = str((p.get("club_names") or [])[k] if k < len(p.get("club_names") or []) else "").strip()
            if not allowed:
                errs.append("%s: club %d (%s) has the region %r, but %s has no regions"
                            % (p["name"], k + 1, nm or "no name", z, country))
            elif z.lower() not in allowed:
                errs.append("%s: club %d (%s) has the region %r, not one of %s's regions"
                            % (p["name"], k + 1, nm or "no name", z, country))
    for i, g in enumerate(gsets or []):
        owner = {}
        for r, _n, _a in g["lows"]:
            p = by_rid.get(r)
            for z in (p or {}).get("zones") or []:
                o = owner.setdefault(z.lower(), p["name"])
                if o != p["name"]:
                    errs.append("%s and %s are groups of one division and both cover %s -- a region is in one "
                                "group of a division" % (o, p["name"], z))
    return errs


def zone_notes(out):
    """what Build says, without stopping, about the regions: the leagues of a country with regional
    groups whose clubs have no region yet. Such a club relegated into the groups goes where the
    groups have the most room, as before regions"""
    used = {str(p.get("zone_country") or "").lower() for p in out if p.get("zones")}
    notes = []
    for p in out:
        if str(p.get("zone_country") or "").lower() not in used:
            continue
        n = sum(1 for k in range(len(p.get("teams") or []) or int(p.get("clubs") or 0)) if not club_zone(p, k))
        if n:
            notes.append("%s: %d of its clubs have no region yet -- relegated into regional groups, a club "
                         "without one goes to the group with the most room" % (p["name"], n))
    return notes


# ---- youth leagues (recipe "age_limit", "parent_clubs") ----
# A league whose clubs may only have players of some ages (an U19 league: 15 to 18). Build makes
# their squads that young and writes a "youth" line per league; a game module (not written yet)
# reads it at the season change: players over the limit go to the club's senior club (its
# "parent", when it has room) or become free agents, and the squad is filled again with young
# players. The game has no youth system of its own, so nothing happens without that module.
AGE_MIN, AGE_MAX = 15, 45          # the game stores an age as 15 + 6 bits; 45 is a sane top
# (a youth league's placeholder squads are made at lbplayers.YOUTH_LEVEL, their ages by lbplayers.fill_youth)


def age_limit_of(v):
    """(youngest, oldest) of a recipe's "age_limit" ([15, 18]), or None when it has none or it is
    not two whole numbers (youth_problems says why)"""
    if v in (None, "", []):
        return None
    try:
        lo, hi = (int(x) for x in v)
    except (TypeError, ValueError):
        return None
    return (lo, hi)


def youth_problems(out):
    """the recipe's youth leagues, in plain words (plan() reports them all)"""
    errs = []
    names = {}
    for q in out:
        for k, nm in enumerate(q.get("club_names") or []):
            nm = str(nm or "").strip().lower()
            if nm:
                names.setdefault(nm, []).append((q["name"], k))
    for p in out:
        raw = p.get("age_limit_raw")
        lim = p.get("age_limit")
        if raw not in (None, "", []) and lim is None:
            errs.append("%s: age_limit is two ages, the youngest and the oldest ([15, 18])" % p["name"])
            continue
        if lim:
            lo, hi = lim
            if not AGE_MIN <= lo <= hi <= AGE_MAX:
                errs.append("%s: players aged %d to %d -- the youngest at least %d, the oldest at most %d and "
                            "not younger than the youngest" % (p["name"], lo, hi, AGE_MIN, AGE_MAX))
        par = [x for x in p.get("parent_clubs") or []]
        if any(par) and not lim:
            errs.append("%s: parent clubs are for a youth league (an age limit) -- give it one or take them off"
                        % p["name"])
            continue
        mine = {str(x or "").strip().lower() for x in p.get("club_names") or []}
        for k, x in enumerate(par):
            if not x:
                continue
            nm = str((p.get("club_names") or [])[k] if k < len(p.get("club_names") or []) else "").strip()
            who = "%s: club %d (%s)" % (p["name"], k + 1, nm or "no name")
            if x.isdigit():
                continue                     # a club of the game's own leagues, by team id
            hits = names.get(x.lower(), [])
            if not hits:
                errs.append("%s: its parent club %r is no club of the leagues" % (who, x))
            elif len(hits) > 1:
                errs.append("%s: its parent club %r is the name of %d clubs (%s) -- give one of them another name"
                            % (who, x, len(hits), ", ".join("%s %d" % (a, b + 1) for a, b in hits[:3])))
            elif x.lower() in mine:
                errs.append("%s: its parent club %s plays in the same youth league" % (who, x))
    return errs


def youth_lines(pl):
    """the world file's "youth" lines: one per youth league,
    youth <reg id> min=<age> max=<age> clubs=<team id>:<parent team id or 0>,...
    (after build() gave the clubs their ids: pl's leagues have "teams")"""
    by_name = {}
    for q in pl.get("leagues") or []:
        for k, t in enumerate(q.get("teams") or []):
            nm = str((q.get("club_names") or [])[k] if k < len(q.get("club_names") or []) else "").strip().lower()
            if nm and isinstance(t, int):
                by_name.setdefault(nm, []).append(t)
    out = []
    for p in pl.get("leagues") or []:
        lim = p.get("age_limit")
        if not lim or not p.get("teams"):
            continue
        par = list(p.get("parent_clubs") or [])
        pairs = []
        for k, t in enumerate(p["teams"]):
            if not isinstance(t, int):
                continue
            x = str(par[k] if k < len(par) else "").strip()
            hit = by_name.get(x.lower()) or []
            parent = int(x) if x.isdigit() else (hit[0] if len(hit) == 1 else 0)
            pairs.append("%d:%d" % (t, parent))
        out.append("youth %d min=%d max=%d clubs=%s" % (p["rid"], lim[0], lim[1], ",".join(pairs)))
    return out


def youth_id_lines(pl, db, per=64):
    """the world file's "youthids <team id> <ids>" lines: the players a youth club starts with
    (db's PlayerAssignment.bin), as "a-b" / "a" runs. fl26regen replaces only these when they
    are too old -- a regen keeps his id, so the list holds for every season -- and never a
    player who came from anywhere else: a Become a Legend player in a youth club is the user's
    to move (09.12.2026)."""
    from lbplayers import _runs
    youth = {t for p in pl.get("leagues") or [] if p.get("age_limit")
             for t in p.get("teams") or [] if isinstance(t, int)}
    path = os.path.join(db, "PlayerAssignment.bin")
    if not youth or not os.path.exists(path):
        return []
    asg = pesdb.wesys_unpack(open(path, "rb").read())
    ids = {}
    for o in range(0, len(asg) - 15, 16):
        t = int.from_bytes(asg[o + 8:o + 12], "little")
        if t in youth:
            ids.setdefault(t, set()).add(int.from_bytes(asg[o + 4:o + 8], "little"))
    out = []
    for t in sorted(ids):
        runs = _runs(ids[t])
        out += ["youthids %d %s" % (t, " ".join(runs[k:k + per])) for k in range(0, len(runs), per)]
    return out


def zone_border_problems(out):
    """16.11.2026 (mato: "klubovi moraju po regijama ispadati ... kao u stvarnosti"): the recipe's
    `zone_border` on a group, [{"club": a club of this group, "to": another group of its
    division}, ...] in order of preference -- the clubs the federation would move to a neighbouring
    group when two clubs of the group's region come down and the group has room for one. We have
    no geography (no towns, no coordinates), so which club moves is the recipe's to say; without
    the key no club is moved for another. Problems in plain words (plan() reports them all)"""
    errs = []
    for p in out:
        zb = p.get("zone_border") or []
        if not zb:
            continue
        if p.get("group") is None:
            if p.get("above") and any(q is not p and q.get("above") == p["above"] for q in out):
                continue                     # a set with a problem of its own: group_sets said so
            errs.append("%s: zone_border is for a group of a division (several leagues under one league) -- "
                        "%s is not one" % (p["name"], p["name"]))
            continue
        mates = [q for q in out if q is not p and q.get("group") == p["group"]]
        names = [str(x or "").strip().lower() for x in p.get("club_names") or []]
        ids = [x for x in p.get("club_ids") or [] if x is not None]
        if not isinstance(zb, list):
            errs.append("%s: zone_border is a list of {\"club\": ..., \"to\": ...}" % p["name"])
            continue
        for e in zb:
            if not isinstance(e, dict) or "club" not in e or "to" not in e:
                errs.append("%s: zone_border has %r -- each entry is {\"club\": a club of this group, "
                            "\"to\": another group of its division}" % (p["name"], e))
                continue
            c, to = str(e["club"]).strip(), str(e["to"]).strip()
            if not (c.lower() in names or (c.isdigit() and int(c) in ids)):
                errs.append("%s: zone_border names %r, not a club of this group" % (p["name"], c))
            if to.lower() not in {q["name"].lower() for q in mates}:
                errs.append("%s: zone_border sends %s to %r, not another group of its division (%s)"
                            % (p["name"], c, to, ", ".join(q["name"] for q in mates) or "it has none"))
    return errs


def zone_borders(pl):
    """{group rid: [(team id, neighbour rid)]} of the plan's zone_border, in the recipe's order
    (checked in plan(): zone_border_problems); a name is the group's club of that place, a number
    a team id of one of its clubs"""
    rid = {p["name"].lower(): p["rid"] for p in pl["leagues"]}
    out = {}
    for p in pl["leagues"]:
        zb = p.get("zone_border") or []
        if not zb or p.get("group") is None:
            continue
        teams = p.get("teams") or []
        names = [str(x or "").strip().lower() for x in p.get("club_names") or []]
        for e in zb:
            c, to = str(e["club"]).strip(), str(e["to"]).strip().lower()
            t = int(c) if c.isdigit() else (teams[names.index(c.lower())]
                                            if c.lower() in names and names.index(c.lower()) < len(teams) else None)
            if t is None or t not in teams or to not in rid:
                raise BuildError("%s: zone_border names %r for %r, not a club of this group and another group of its "
                                 "division" % (p["name"], e.get("club"), e.get("to")))
            out.setdefault(p["rid"], []).append((t, rid[to]))
    return out


def group_world_lines(pl, log=None):
    """gset, ghome, poff and gborder lines (fl26world.group_lines) of the plan: the sets of
    group_sets, the clubs each group was built with, the play-offs, the border clubs. log: says
    the clubs a group's zone_clubs named that go to their own region's group instead"""
    teams = {p["rid"]: p.get("teams") or [] for p in pl["leagues"]}
    sets = pl.get("gsets") or []
    homes = {r: list(teams.get(r, [])) for g in sets for r, _n, _a in g["lows"]}
    said = []
    zone_homes(pl, homes, {r: i for i, g in enumerate(sets) for r, _n, _a in g["lows"]}, said)
    if said and log:
        log("  regions: %d club(s) named in a group's zone_clubs go to the group of their own region: %s"
            % (len(said), "; ".join("%d %s -> %s" % (t, a, b) for t, a, b in said[:12])
               + (" ..." if len(said) > 12 else "")))
    return fl26world.group_lines([(g["ups"], [(r, n, a) for r, n, a in g["lows"]]) for g in sets],
                                 homes, poff_lines(pl), zone_borders(pl))

def plan(recipe, base, prev=None, *, player_check=None, exchange_view=False):
    """the plan of `recipe`; `prev` is the plan of the world's last Build, whose ids the
    leagues built then keep (prev_pins)"""
    check_newlife_runtime(recipe, base)
    if "concacaf" in recipe:
        try:
            if recipe["concacaf"] is None:
                raise concacaf.QualificationError("concacaf must be an object")
            concacaf.configuration(recipe["concacaf"])
        except concacaf.QualificationError as e:
            raise BuildError(str(e)) from e
    use_squad(recipe)
    # a recipe made for one game ("game": "fl27", the Megapack's) is not built for the other
    want = str(recipe.get("game") or "").lower()
    if want in worldgame.GAMES and want != ("fl27" if FL27 else "fl26"):
        raise BuildError("%s is a recipe for %s -- choose %s's game folder (Game) and Build there"
                         % (recipe.get("world") or "this world", worldgame.TITLE[want], worldgame.TITLE[want]))
    if recipe.get("conmebol_days"):
        if not recipe_has_modern_conmebol(recipe):
            raise BuildError("conmebol_days are the days of the modern CONMEBOL competitions (conmebol: modern)")
        conmebol_days(recipe)
    pins = prev_pins(prev)
    # 17.11.2026 (idledger.py, review 1/2): with an id ledger, no league or cup takes a regulation or
    # competition id any version of the world gave -- a league that replaced another took its ids
    sp = recipe.get("_id_spent") or {}
    spent_r = {r for r in sp.get("rids") or [] if isinstance(r, int)}
    spent_c = {c for c in sp.get("cids") or [] if isinstance(c, int)}
    comp, regs = M.load(base, "Competition.bin"), M.load(base, "CompetitionRegulation.bin")
    import mkflags
    cty = mkflags.countries(mkflags.table("Country", [base]))
    regrow = {u16(regs, i * M.REG + M.R_ID): regs[i * M.REG:(i + 1) * M.REG]
              for i in range(len(regs) // M.REG)}
    region_of_cid = {M.comp_cid(comp, i * M.COMP): M.dec_region(comp[i * M.COMP + M.REGION_OFF])
                     for i in range(len(comp) // M.COMP)}
    used_cid = set(region_of_cid)
    used_region = set(region_of_cid.values())

    names = [L.get("name", "").strip() for L in recipe["leagues"]]
    if not all(names) or len(set(n.lower() for n in names)) != len(names):
        raise BuildError("every league needs a name, and no two the same")
    # clubs in no league go their own way from here: no regulation, no competition, no region
    others = others_plan([L for L in recipe["leagues"] if L.get("others")], base, cty,
                         prev_pins({"leagues": (prev or {}).get("others")}))
    fnotes = [t for p in others for t in p.pop("formation_notes", [])]
    full = recipe
    recipe = dict(recipe, leagues=[L for L in recipe["leagues"] if not L.get("others")])
    leagues = recipe["leagues"]
    names = [L.get("name", "").strip() for L in leagues]
    # a league renamed since the last Build keeps that Build's ids: built_as holds its names before
    # (project.rename_league), newest last; an old name a league of the recipe has now is its own
    taken, used, renamed = {n.lower() for n in names}, set(), {}
    for L, nm in zip(leagues, names):
        for was in reversed([str(x).strip().lower() for x in L.get("built_as") or []]):
            if nm.lower() in pins:
                break
            if was in pins and was not in taken and was not in used:
                pins[nm.lower()] = pins[was]
                used.add(was)
                renamed[nm] = was

    # a league built on the top band keeps its id only where the caps set dates it: without that
    # its pin would fail and it would take another id -- a career's league moved
    if not TOP_BAND:
        top = sorted(nm for nm in names if (pins.get(nm.lower()) or {}).get("rid") in fl26world.TOP_BAND)
        if top:
            raise BuildError("%s %s on regulation ids 920..1022, which the caps set in this game does not "
                             "date -- Install the modules of this Mod Studio, then Build again"
                             % (", ".join(top), "is" if len(top) == 1 else "are"))
    # mkworld's order (the free list, 145 moved to 190), keeping only ids with a slot
    # nor one of the top band a cup of the last Build holds (a cup took 500..1023 before band-wide)
    cup_top = cup_regs((prev or {}).get("cup_ids")) & set(fl26world.TOP_BAND)
    free = []
    for r in range(1, fl26world.BASE_ID_LIMIT):     # every base id (W.REG_MAX, 600, until the top band)
        if r in regrow or r in W.BAD_REG or r in W.MOVED_REG.values() or r in cup_top:
            continue
        r = W.MOVED_REG.get(r, r)
        if r in fl26world.TOP_BAND and not TOP_BAND:    # slotted since slots-wide, still only with the band on
            continue
        if (r in fl26world.DEFAULT_SLOT or r in fl26world.NO_SLOT_IDS
                or r in fl26world.SHARED_IDS or (TOP_BAND and r in fl26world.TOP_BAND)) and r not in regrow:
            free.append(r)
    free.sort(key=fl26world.id_rank)     # slotted ids first, the game's "other" groups last (#73),
                                         # the league band (320..499) after all of them, the top
                                         # band (920..1022) after the band
    if FL27:
        # FL 2027's bands have a Select Team slot for every id: the three ids with none go last
        # (Megapack 08.11.: K League 2, the Saudi First Division and the UAE First Division were on
        # 183..185 and missing from Select Team, with ids of the bands still free)
        free.sort(key=lambda r: r in fl26world.NO_SLOT_IDS)
    if leagues and len(leagues) > len(free):
        raise BuildError("%d leagues, but the game has room for %d (see docs/developers/mod-studio.md)"
                         % (len(leagues), len(free)))
    # a league built before keeps its competition id; the others take the first free ones
    cid_of, taken_cid = {}, set()
    low = low_cids(prev)
    pool = [c for c in W.cid_pool(CID_FROM, low, keep=held_cids(prev) | spent_c) if c not in used_cid and c != UECL_CID]
    for i, nm in enumerate(names):
        c = (pins.get(nm.lower()) or {}).get("cid")
        if isinstance(c, int) and c in pool and c not in taken_cid and not (split_league(leagues[i]) and ff_cid(c)):
            cid_of[i] = c
            taken_cid.add(c)
    # the leagues that keep their id of the last Build, when the world is pinned to an id ledger (a
    # pack shared before: its careers hold those ids, and the ledger stops a Build that changes one).
    # A world of the player's own still moves a split past 255 under 255 and swaps as before (mp41:
    # its groups never start there; a changed world needs a new Master League anyway)
    kept = set(cid_of) if sp else set()
    # nor a cup's id of the last Build: build() gives the cup its own back (pinned_ids)
    prev_cups = kept_cups(renamed_cups((prev or {}).get("cup_ids") or {}, renamed), names)
    prev_cups = ticked_cups(prev_cups, leagues, names, pins)
    cwc = cwc_config(full)
    prev_cups = cwc_pins(prev_cups, (prev or {}).get("cup_ids") or {}, cwc)
    cup_cids = {w.get("cid") for w in prev_cups.values() if isinstance(w, dict)}
    rest = [c for c in pool if c not in taken_cid and c not in cup_cids and c not in spent_c]
    for i in range(len(leagues)):
        if i not in cid_of:
            sp = split_league(leagues[i])
            cid_of[i] = next((c for c in rest if not (ff_cid(c) and (sp or W.CID_MAX > 255))), None)
            if cid_of[i] is not None:
                rest.remove(cid_of[i])
            if cid_of[i] is None:
                raise BuildError("no free competition ids left")
    # a split's id past 255 is read by its low byte too (mp39-mp41): a split takes a free id under
    # 255, else swaps with a league new to this Build that is no split; only with
    # neither does it stay past 255, on an id whose low byte no other league or cup has
    # khienglovefutbol 23.11.: a league that keeps its id of the last Build is never moved or swapped
    # -- its careers hold that id. Two new split leagues of an editable GigaPack took 235 and 236
    # from Liga FUTVE and the Segunda Division of Uruguay, and the id ledger stopped the Build
    for i in sorted(cid_of):
        if not split_league(leagues[i]) or cid_of[i] < 0xff or i in kept:
            continue
        new_c = next((x for x in rest if x < 0xff), None)
        if new_c is not None:
            rest.remove(new_c)
            rest.append(cid_of[i])
            cid_of[i] = new_c
            continue
        j = next((j for j in sorted(cid_of, key=lambda j: -cid_of[j])
                  if j not in kept and not split_league(leagues[j]) and cid_of[j] < 0xff), None)
        if j is not None:
            cid_of[i], cid_of[j] = cid_of[j], cid_of[i]
            continue
        near = {x for j, x in cid_of.items() if j != i} | cup_cids
        if not split_alias(cid_of[i], near):
            continue
        new_c = next((x for x in rest if not split_alias(x, near | {cid_of[i]})), None)
        if new_c is None:
            raise BuildError("%s: no competition id left for a split league" % names[i])
        rest.remove(new_c)
        rest.append(cid_of[i])
        cid_of[i] = new_c
    # a kept split past 255 stays, so a new league must not take its low byte (it moved before)
    low_kept = {cid_of[i] & 0xff for i in kept if split_league(leagues[i]) and cid_of[i] > 0xff}
    for j in sorted(cid_of):
        if j in kept or cid_of[j] not in low_kept:
            continue
        sp = split_league(leagues[j])
        near = {x for k, x in cid_of.items() if k != j} | cup_cids
        new_c = next((x for x in rest if x not in low_kept
                      and not (sp and split_alias(x, near)) and not (ff_cid(x) and (sp or W.CID_MAX > 255))), None)
        if new_c is None:
            raise BuildError("%s: no competition id left beside the split leagues built before" % names[j])
        rest.remove(new_c)
        rest.append(cid_of[j])
        cid_of[j] = new_c
    AVOID_CIDS.clear()
    AVOID_CIDS.update(c & 0xff for i, c in cid_of.items() if split_league(leagues[i]) and c > 0xff)
    room = clubs_room(base)
    total = sum(new_club_count(L) for L in full["leagues"])
    if total > room and not FL27:
        # mato 07.11.: a world this big is FL 2027's (4800 clubs); FL26 keeps 2400 and 61905 players
        raise BuildError("%d new clubs, but FL26 has room for %d more (a full squad each) -- a world this big "
                         "is for FL 2027: choose FL 2027's game folder (Game) and Build there" % (total, room))
    if total > room:
        raise BuildError("%d new clubs, but the game has room for %d more (a full squad each)"
                         % (total, room))

    out, by_name, country_region = [], {}, {}
    order = order_by_parents(leagues)
    # an exhibition league first takes an id the season builder leaves alone; the others then
    # take what is left, in the usual order
    rid_of, left = {}, list(free)
    # a league that picked the place of one of the game's "other" groups takes that group's id
    # first, before a pin or the order hands it to another league (vmican 02.11.)
    picked = {}
    for i in order:
        want = leagues[i].get("select_team")
        if want in (None, ""):
            continue
        name = names[i]
        if want not in fl26world.POOL_PICK:
            raise BuildError("%s: select_team is one of %s, not %r"
                             % (name, ", ".join(fl26world.POOL_PICK), want))
        if leagues[i].get("exhibition"):
            raise BuildError("%s: an exhibition league keeps its own place in Select Team" % name)
        slot = fl26world.POOL_PICK[want]
        if want in OTHERS and any(q.get("others") == OTHERS[want] for q in others):
            raise BuildError("%s: the place of %s in Select Team is this league's, so the world's own "
                             "clubs in no league cannot go in that group" % (name, fl26world.POOL_SLOTS[fl26world.POOL_PICK[want]]))
        if want == "latam" and recipe.get("conmebol_associations"):
            # assoc_seed (fl26swiss) takes an association's clubs from that group; with the group's
            # place given away they have no slot in the Master League
            raise BuildError("%s: the CONMEBOL associations of this world take their clubs from the game's "
                             "Other Latin American Teams, so that place stays theirs" % name)
        if slot in picked:
            raise BuildError("%s and %s both want the place of %s in Select Team -- one each"
                             % (names[picked[slot]], name, fl26world.POOL_SLOTS[slot]))
        r = fl26world.pool_rid(slot)
        if r not in left:
            raise BuildError("%s: the place of %s in Select Team is not free in this game"
                             % (name, fl26world.POOL_SLOTS[slot]))
        if r in spent_r and (pins.get(name.lower()) or {}).get("rid") != r:
            raise BuildError("%s: the place of %s in Select Team is the regulation id of another league of an "
                             "earlier version of this world (its id ledger) -- a career of it has that league "
                             "there; pick another place" % (name, fl26world.POOL_SLOTS[slot]))
        picked[slot] = i
        rid_of[i] = r
        left.remove(r)
    # a league built before keeps its regulation id (and with it its slot and dates), as long as
    # the id is still free and still suits it (same exhibition kind; a split season off reg 49)
    for i in order:
        if i in rid_of:
            continue
        q = pins.get(names[i].lower()) or {}
        r = q.get("rid")
        if FL27 and r in fl26world.NO_SLOT_IDS and not leagues[i].get("exhibition"):
            continue                    # a league no career can start in takes a slotted id now
        if (isinstance(r, int) and r in left
                and not (r == SHARED_SLOT_REG and (leagues[i].get("split") or leagues[i].get("apertura")))
                and bool(q.get("exhibition")) == bool(leagues[i].get("exhibition"))):
            rid_of[i] = r
            left.remove(r)
    left = [r for r in left if r not in spent_r]
    for i in order:
        if i in rid_of:
            continue
        if leagues[i].get("exhibition"):
            # above REG_CASE_MAX first: the game also enters ids up to it into a running season
            # on their registration day (fl26join.c), and 11, the first id outside CREATION_IDS,
            # was played in the background of a career (GitHub #53, enter_season(11))
            # (not 190: it stands in for 145, the league J1 relegates into)
            r = next((r for r in left if r > REG_CASE_MAX and r in fl26world.DEFAULT_SLOT
                      and r not in W.MOVED_REG.values()), None)
            if r is None:
                r = next((r for r in left if r not in CREATION_IDS), None)
            if r is None:
                raise BuildError("%s: no free regulation id outside Master League for an exhibition "
                                 "league" % names[i])
            rid_of[i] = r
            left.remove(r)
    # leagues with European places next: of the ids as good as the first one left (a slot of
    # their own), the one whose days clash least with the European ones (GitHub #54)
    # a split season stays off reg 49: its Select Team slot is the Copa Libertadores' too
    # (competition 177, fl26comptab), and a Master League made with Uruguay's Apertura/Clausura
    # there crashed while the same split on reg 76 did not (GitHub #122, Discord 09.10.)
    ok = lambda i, r: not (r == SHARED_SLOT_REG and (leagues[i].get("split") or leagues[i].get("apertura")))
    for i in order:
        L = leagues[i]
        if i in rid_of or not L.get("europe") or not [r for r in left if ok(i, r)]:
            continue
        rounds = rounds_of(int(L.get("clubs", 0) or 0)) * int(L.get("legs", 2) or 2)
        # European days first: a clash with a league-cup date only breaks a tie (#54: an 18-club
        # league with a league cup took reg 98, 3 European clashes, to dodge two cup dates)
        cup = set(LEAGUE_KO_DAYS) if L.get("league_cup") else set()
        mine = [r for r in left if ok(i, r)]
        best = fl26world.id_rank(mine[0])
        r = min((r for r in mine if fl26world.id_rank(r) == best),
                key=lambda r: (len(set(pick_days(r, rounds)) & EURO_DAYS),
                               len(set(pick_days(r, rounds)) & cup), left.index(r)))
        rid_of[i] = r
        left.remove(r)
    # past the 97 (the league band): a slot of its own is worth more to a country that has none
    # yet, so a league whose country already has a league on a slot of its own takes a shared id
    # (it shares that slot, share_slots) and leaves the next own slot to another country's league
    # -- only as many as there are not enough own slots for (B346, 07.11.: a league on a shared slot
    # plays with the clubs of the slot's first league, and 23 own slots were left unused)
    cty_of = lambda j: str(leagues[j].get("country") or "").strip().lower()
    share = max(0, sum(1 for i in order if i not in rid_of)
                - sum(1 for r in left if r in fl26world.DEFAULT_SLOT))
    # past the 277 the same for the top band's ids with no slot (fl26world.TOP_SLOT): as many
    # leagues as must go on one take it, each a league whose country already has one on a slot
    # of its own, so the slots left go to countries that have none yet. 0 up to 276 leagues.
    noslot = lambda r: r in fl26world.TOP_BAND and r not in fl26world.DEFAULT_SLOT
    unslot = max(0, sum(1 for i in order if i not in rid_of)
                 - sum(1 for r in left if not noslot(r)))
    for i in order:
        if i not in rid_of:
            r = next((r for r in left if ok(i, r)), None)
            if r is None:
                raise BuildError("%s: no free regulation id for a split season" % names[i])
            if unslot and not noslot(r) and r in fl26world.DEFAULT_SLOT and any(
                    cty_of(j) == cty_of(i) and rid_of[j] in fl26world.DEFAULT_SLOT for j in rid_of):
                s = next((s for s in left if noslot(s) and ok(i, s)), None)
                if s is not None:
                    rid_of[i], unslot = s, unslot - 1
                    left.remove(s)
                    continue
            if share and r in fl26world.EXTRA2_SLOT and any(
                    cty_of(j) == cty_of(i) and rid_of[j] in fl26world.DEFAULT_SLOT for j in rid_of):
                s = next((s for s in left if s in fl26world.SHARED_IDS and ok(i, s)), None)
                if s is not None:
                    r, share = s, share - 1
            rid_of[i] = r
            left.remove(r)
    # a country built before keeps its region: claimed before any league takes the first free one
    for i in order:
        L, q = leagues[i], pins.get(names[i].lower()) or {}
        fid = mkflags.by_name(cty, L.get("country", ""))
        if (L.get("above") in (None, "") and q.get("above") is None and fid is not None and q.get("country") == fid
                and fid not in country_region and isinstance(q.get("region"), int)
                and REGION_FIRST <= q["region"] <= REGION_LAST and q["region"] not in used_region):
            used_region.add(q["region"])
            country_region[fid] = q["region"]
    errs, failed = [], set()        # every problem at once (jibibi 19.10.), the leagues that had one
    for k, i in enumerate(order):
        L = leagues[i]
        name = names[i]
        try:
            n, legs = int(L.get("clubs", 0)), int(L.get("legs", 2))
            if not clubs_min(L) <= n <= CLUBS_MAX:
                raise BuildError("%s: %d clubs -- a league has %d..%d" % (name, n, clubs_min(L), CLUBS_MAX))
            if not 1 <= legs <= LEGS_MAX:
                raise BuildError("%s: clubs meet 1..%d times, not %d" % (name, LEGS_MAX, legs))
            if rounds_of(n) * legs > ROUNDS_MAX:
                raise BuildError("%s: %d clubs meeting %d times play %d rounds -- a league plays %d at most "
                                 "(%d clubs meet %d times at most)"
                                 % (name, n, legs, rounds_of(n) * legs, ROUNDS_MAX, n, max_legs(n, clubs_min(L))))
            fid = mkflags.by_name(cty, L.get("country", ""))
            if fid is None:
                raise BuildError("%s: no country called %r in Country.bin" % (name, L.get("country")))
            p = {"name": name, "country": fid, "clubs": n, "legs": legs, "rid": rid_of[i], "cid": cid_of[i],
                 "slot": fl26world.DEFAULT_SLOT.get(rid_of[i], fl26world.NO_SLOT), "club_names": list(L.get("club_names") or []),
                 # its names before (project.rename_league): the id ledger tells a renamed league from
                 # another one on its regulation id by them (idledger.compare)
                 "built_as": [str(x) for x in L.get("built_as") or []],
                 "exhibition": bool(L.get("exhibition")),
                 "select_team": L.get("select_team") or None,
                 "logo": L.get("logo") or None, "flag": L.get("flag") or None,
                 "club_crests": list(L.get("club_crests") or []),
                 "club_abbrs": list(L.get("club_abbrs") or []),
                 "club_coaches": list(L.get("club_coaches") or []),     # managers' names, "" = made up (mkcoaches)
                 "club_coach_countries": list(L.get("club_coach_countries") or []),   # their nationality, "" = the club's
                 "formation": str(L.get("formation") or "").strip(),
                 "club_formations": [str(x or "").strip() for x in (L.get("club_formations") or [])],
                 "club_ids": [int(x) if str(x or "").strip().isdigit() else None
                              for x in (L.get("club_ids") or [])][:n],     # ids of the recipe's own
                 "club_kits": list(L.get("club_kits") or []),     # shirt words (shieldcrest) for crests
                 "club_away_kits": list(L.get("club_away_kits") or []),   # and for picking kits (mkkits)
                 "club_third_kits": list(L.get("club_third_kits") or []),   # a third kit of the recipe's own
                 "newlife": newlife_of(L),
                 "kit_folders": list(L.get("kit_folders") or []),     # Kit Server folders and the
                 "scoreboard": L.get("scoreboard") or None,           # Scoreboard Server one (lbservers)
                 "exchange": int(3 if L.get("exchange") is None else L["exchange"]),   # null in an old package
                 "relegate": None if L.get("relegate") in (None, "") else int(L["relegate"]),   # group_sets
                 "mover": L.get("mover") or None,   # lab 21/11/2026: "regional" -- fl26join moves it (group_sets)
                 "zone_clubs": list(L.get("zone_clubs") or []),   # clubs above that go down into this group
                 # 16.11.2026: clubs of this group that may make room for one of its region (zone_border_problems)
                 "zone_border": copy.deepcopy(L.get("zone_border") or []),
                 # regions (zone_problems, zone_homes): the regions of the country this group covers, the
                 # region of each club by place ("" = the league's, when it covers one region only)
                 "zones": [str(x).strip() for x in (L.get("zones") or []) if str(x or "").strip()],
                 "club_zones": [str(x or "").strip() for x in (L.get("club_zones") or [])][:n],
                 "zone_country": zone_land(cty, L.get("country")),
                 # youth leagues (youth_problems, youth_lines): the ages its players may have, and
                 # each club's senior club by place ("" none) -- read by a game module at the season change
                 "age_limit": age_limit_of(L.get("age_limit")),
                 "age_limit_raw": copy.deepcopy(L.get("age_limit")),
                 "parent_clubs": [str(x or "").strip() for x in (L.get("parent_clubs") or [])][:n],
                 "promo": dict(L["playoff"]) if isinstance(L.get("playoff"), dict) and L["playoff"] else None,
                 "promo_name": (L.get("playoff_name") or "").strip() or None,
                 "promo_logo": L.get("playoff_logo") if isinstance(L.get("playoff"), dict) else None,
                 "above": None, "tier": 1,
                 "real_calendar": L.get("real_calendar"),     # realcal.py: dates, or false for none
                 "europe": [[int(a), int(b)] for a, b in (L.get("europe") or [])],
                 "europe_pre": [[int(x) for x in e[:3]] for e in (L.get("europe_pre") or [])]}
            q = pins.get(name.lower()) or {}
            if q.get("teams"):
                # the team ids the last Build gave this league's places, and the names they had:
                # build() gives a new club its old id back (pinned_tid)
                p["prev_teams"] = [t if isinstance(t, int) else None for t in q["teams"]]
                p["prev_names"] = [str(x or "").strip().lower() for x in (q.get("club_names") or [])]
            fnotes += known_formations(p, base, name)
            bad = europe_problems(n, L.get("europe") or [], bool(L.get("cup")))
            if bad:
                raise BuildError("%s: European places: %s" % (name, "; ".join(bad)))
            gc = {}
            for e in L.get("game_clubs") or []:
                try:
                    at, tid = int(e.get("at", -1)), int(e.get("id", 0))
                except (TypeError, ValueError, AttributeError):
                    raise BuildError("%s: a club of the game is written wrong: %r" % (name, e))
                if not 0 <= at < n:
                    raise BuildError("%s: a club of the game at place %d, but the league has %d clubs"
                                     % (name, at + 1, n))
                if at in gc:
                    raise BuildError("%s: two clubs of the game at place %d" % (name, at + 1))
                gc[at] = {"id": tid, "swap": e.get("swap"), "keep": bool(e.get("keep"))}
            p["game_clubs"] = gc
            if len(p["club_names"]) > n:
                raise BuildError("%s: %d club names for %d clubs" % (name, len(p["club_names"]), n))
            up = L.get("above")
            if up not in (None, ""):
                if isinstance(up, str) and not up.isdigit():
                    parent = by_name.get(up.strip().lower())
                    if parent is None:
                        if up.strip().lower() in failed:      # its problem is listed already
                            raise _Below(name)
                        raise BuildError("%s: no league called %r above it" % (name, up))
                    p["above"], p["tier"], p["region"] = parent["rid"], parent["tier"] + 1, parent["region"]
                    p["follows_calendar"] = bool(parent.get("calendar") or parent.get("follows_calendar"))
                else:
                    pr = regrow.get(int(up))
                    if pr is None or pr[M.R_TYPE] != 4:
                        raise BuildError("%s: regulation %s is not a shipped league" % (name, up))
                    if u16(pr, M.R_BELOW) in regrow:
                        raise BuildError("%s: regulation %s already has a league below it (%d)"
                                         % (name, up, u16(pr, M.R_BELOW)))
                    p["above"], p["tier"] = int(up), M.get_tier(pr) + 1
                    p["region"] = region_of_cid[M.reg_cid(pr)]
                    p["follows_calendar"] = p["region"] in CALENDAR_REGIONS and not pl_saudi_august(recipe, p["region"])
                    if p["tier"] >= 3:
                        p["cupfield"] = cup_field_of_region(regrow, region_of_cid, p["region"], int(up))
                        # the super cup is filled the same way, from the region's lowest regulation
                        # id: League One 01 played the Community Shield against Liverpool in the
                        # first July (2026-10-01). fl26chain swaps such a club out, as for #29.
                        if p["cupfield"]:
                            p["scup"] = home_supercup(regrow, region_of_cid, p["region"])
                        f = p["cupfield"]
                        if f and L.get("cup_join") and p["tier"] == 3 and f[2] == int(up):
                            # the clubs each plays with are its entries, not its regulation's count:
                            # the game's Ligue 2 has 21 entries on a regulation of 20 and plays with 21
                            # (B228 in the game, 24.10.), and fl26chain.dll counts the league's list
                            two = entries_of(base, M.reg_cid(regrow[f[1]])) + entries_of(base, M.reg_cid(pr))
                            p["cup_join"] = cup_join_field(f[0], two, n)
                            p["cup_two"] = two
                    if p["tier"] == 2:
                        p["cup"] = home_cup(regrow, region_of_cid, p["region"])
                        p["scup"] = home_supercup(regrow, region_of_cid, p["region"])
                        if p["cup"] and not L.get("cup_top_only"):
                            top = entries_of(base, M.reg_cid(pr))
                            p["cup_all"] = top + n if cup_takes_both(p["cup"], top + n) else 0
                            # not for groups of one division under it (Primera Nacional Zona A and B):
                            # which group's first clubs would it take
                            groups = sum(1 for o in recipe["leagues"] if str(o.get("above", "")).strip() == str(up).strip())
                            if not p["cup_all"] and groups == 1:
                                # 21.11. (#157 Scottish Cup 12 + 10, the KNVB Beker 18 + 20): a field of
                                # both that the bracket screen does not draw left the cup to the top
                                # division alone. It takes the league above and the first clubs of this
                                # one, the largest field it draws -- what a recipe's cup_field does (B445)
                                auto = max((k for k in BRACKET_SIZES if top < k < top + n
                                            and cup_takes_both(p["cup"], k)), default=0)
                                if auto:
                                    p["cup_all"], p["cup_n"] = auto, auto
                            f = L.get("cup_field")
                            if f:
                                # B445 (b2y6421, 12.11.: the Saudi King's Cup is 32 clubs, the Pro League's
                                # 18 and 14 of the First Division): the recipe's "cup_field" -- the game's
                                # cup takes the league above and the first clubs of this one, f in all
                                if not (isinstance(f, int) and top < f <= top + n and f in BRACKET_SIZES
                                        and cup_takes_both(p["cup"], f)):
                                    raise BuildError("%s: cup_field %r -- the cup of the league above (%d clubs) "
                                                     "takes a field of %d to %d clubs that the bracket screen "
                                                     "draws" % (name, f, top, top + 1, top + n))
                                p["cup_all"], p["cup_field"] = f, f
                                p.pop("cup_n", None)
                        if p["cup"] and L.get("cup_top_only"):
                            p["cup_top_only"] = True       # for recipe_from_plan
                if p["tier"] > 7:
                    raise BuildError("%s: division %d -- the rank field stops at 7" % (name, p["tier"]))
            else:
                key = fid
                # 30/11/2026: an exhibition league of a country whose leagues all hang below a league of the game (Argentina: the
                # Liga Profesional, region 17) takes that region -- a region of its own (35) made Argentina's competitions show the
                # exhibition leagues only (the Ligas Santafesinas). Only with country_rules (#178): every other world keeps
                # its exhibition leagues' regions
                if p["exhibition"] and key not in country_region and recipe.get("country_rules"):
                    kin = next((q["region"] for q in out if q.get("country") == fid and q.get("region") is not None), None)
                    if kin is not None:
                        country_region[key] = kin
                if key not in country_region:
                    reg = next((r for r in range(REGION_FIRST, REGION_LAST + 1) if r not in used_region), None)
                    if reg is None:
                        raise BuildError("no free region left for %s" % L.get("country"))
                    used_region.add(reg)
                    country_region[key] = reg
                p["region"] = country_region[key]
                if L.get("cup"):
                    p["own_cup"] = {"name": (L.get("cup_name") or "").strip() or name + " Cup",
                                    "logo": L.get("cup_logo") or None}
                    if L.get("supercup"):
                        p["own_cup"]["super"] = (L.get("supercup_name") or "").strip() or name + " Super Cup"
                        p["own_cup"]["super_logo"] = L.get("supercup_logo") or None
                elif L.get("supercup"):
                    raise BuildError("%s: a super cup comes with the national cup (cup: true)" % name)
                if L.get("league_cup"):
                    p["league_cup"] = {"name": (L.get("league_cup_name") or "").strip() or name + " League Cup",
                                       "logo": L.get("league_cup_logo") or None}
                season = str(L.get("season") or SEASONS[0]).strip().lower()
                if season not in SEASONS:
                    raise BuildError("%s: the season is %s, not %r" % (name, " or ".join(SEASONS), L.get("season")))
                if season == "calendar":
                    if p["exhibition"]:
                        raise BuildError("%s: an exhibition league plays no season" % name)
                    p["calendar"] = True
            if L.get("season") and str(L.get("season")).strip().lower() != SEASONS[0] and p["above"]:
                raise BuildError("%s: the season belongs to the country's top division; the divisions "
                                 "below it follow it" % name)
            if p["europe"] and p["above"]:
                # igormarkovic199898 23.11.: a 4th tier with "1 UCL-Q, 2 UEL-Q, 3 UECL-Q" went into the
                # world and its first three would have played the UEFA qualifying; the guide says
                # Europe is the top division's only, and now Build says so too
                raise BuildError("%s: European places are for the country's top division only -- this league "
                                 "is under another one; take them off (Edit league, Europe, Clear)" % name)
            if L.get("league_cup") and p["above"]:
                raise BuildError("%s: a league cup belongs to a country's top division" % name)
            if L.get("league_cup_days") and p.get("league_cup"):
                fl27_only(name, "a league cup on days of its own")
                p["league_cup"]["days"] = cup_days(L["league_cup_days"], name, "the league cup",
                                                   bool(p.get("calendar")))
            if L.get("trophy"):
                # request #4: the third cup of a lower division and the one below it (trophy_cup)
                fl27_only(name, "a third cup (trophy)")
                if not p["above"]:
                    raise BuildError("%s: a third cup (trophy) is for a division below the top one; the top "
                                     "division's own is the league cup" % name)
                if p.get("follows_calendar"):
                    raise BuildError("%s: a third cup (trophy) is not for a February-December season yet" % name)
                p["trophy"] = {"name": (L.get("trophy_name") or "").strip() or name + " Trophy",
                               "logo": L.get("trophy_logo") or None,
                               "days": cup_days(L["trophy_days"], name, "the third cup")
                               if L.get("trophy_days") else None}
            if L.get("cup_join") and FL27 and p["tier"] == 3 and isinstance(up, str) and not up.isdigit():
                # request #4: a third division of a new country joins its national cup (national_cup)
                p["cup_join_own"] = True
            if L.get("club_order"):
                # request #6: the clubs in Select Team in an order of the recipe's, not A-Z
                fl27_only(name, "an own order of the clubs in Select Team")
                p["club_order"] = select_order(L["club_order"], p["clubs"], name)
            if p["exhibition"]:
                bad = [w for w, on in (("the division above it", p["above"]), ("the European places", p["europe"]),
                                       ("the national cup", L.get("cup")), ("the league cup", L.get("league_cup")),
                                       ("the third cup", L.get("trophy")),
                                       ("the split", L.get("split")), ("the Apertura/Clausura", L.get("apertura"))) if on]
                if bad:
                    raise BuildError("%s: an exhibition league stands alone -- take off %s" % (name, ", ".join(bad)))
            sp = L.get("split")
            if sp:
                groups = [int(x) for x in sp.get("groups", [])]
                if len(groups) < 2 or len(groups) > 3 or sum(groups) != n:
                    raise BuildError("%s: split groups %s must be 2 or 3 counts adding up to %d" % (name, groups, n))
                gl = sp.get("group_legs", 1)
                try:
                    gl = [int(x) for x in gl] if isinstance(gl, list) else int(gl)
                except (TypeError, ValueError):
                    raise BuildError("%s: split group_legs is a number or one a group" % name)
                if isinstance(gl, list):
                    # each group its own (Cyprus: the championship group twice, the relegation group once)
                    fl27_only(name, "a split with each group's own legs")
                    if len(gl) != len(groups) or not all(1 <= x <= LEGS_MAX for x in gl):
                        raise BuildError("%s: split group_legs %s: one a group (%d), 1 to %d"
                                         % (name, gl, len(groups), LEGS_MAX))
                p["split"] = {"legs": int(sp.get("legs", legs)), "groups": groups, "group_legs": gl}
                # fl26swiss dates the whole split on one line: the regular phase and the longest
                # group back to back, up to 35 rounds on the Scottish line and up to 46 on
                # SPLIT_LONG (split_dates). Past that it dates nothing and the league never plays
                # (#54: 16 clubs twice, then 6 / 10 twice = 30 + 18 = 48).
                t = (p["split"]["legs"] * rounds_of(n)
                     + group_rounds(p["split"]))
                if t > SPLIT_MAX_ROUNDS:
                    raise BuildError("%s: the split is %d rounds (%d before the split, %d after), a season has "
                                     "%d dates at most -- fewer clubs in the biggest group, or its groups "
                                     "once instead of twice" % (name, t, p["split"]["legs"] * rounds_of(n),
                                                                t - p["split"]["legs"] * rounds_of(n),
                                                                SPLIT_MAX_ROUNDS))
            ap = L.get("apertura")
            if ap:
                if sp:
                    raise BuildError("%s: a league is split or Apertura/Clausura, not both" % name)
                try:
                    po = int((ap if isinstance(ap, dict) else {}).get("playoff", PLAYOFF_SIZES[0]))
                except (TypeError, ValueError):
                    raise BuildError("%s: the playoff is 8, 4 or 0 clubs" % name)
                if po not in (0,) + PLAYOFF_SIZES:
                    raise BuildError("%s: the playoff is 8, 4 or 0 clubs, not %d" % (name, po))
                try:
                    alegs = int((ap if isinstance(ap, dict) else {}).get("legs", 1))
                except (TypeError, ValueError):
                    alegs = 0
                if alegs not in (1, 2):
                    raise BuildError("%s: an Apertura's legs are 1 or 2" % name)
                if alegs != 1:
                    fl27_only(name, "an Apertura/Clausura twice round")
                if 2 * alegs * rounds_of(n) > SPLIT_MAX_ROUNDS:
                    raise BuildError("%s: Apertura and Clausura of %d rounds each need %d dates, a season has %d"
                                     % (name, alegs * rounds_of(n), 2 * alegs * rounds_of(n), SPLIT_MAX_ROUNDS))
                p["split"] = {"legs": alegs, "groups": [n], "group_legs": alegs, "apertura": True}
                p["apertura"] = {"playoff": po, "logo": L.get("playoff_logo") or None, "legs": alegs}
                p["apertura"].update(playoff_style(name, ap if isinstance(ap, dict) else {}, po))
        except _Below:
            failed.add(name.lower())
            continue
        except BuildError as e:
            _problem(errs, names, str(e))
            failed.add(name.lower())
            continue
        if p.get("calendar") and p.get("apertura"):
            # fase 6: a January-December Apertura/Clausura league (the Liga FUTVE's phase 4) -- its
            # playoffs of groups and finals, its days laid by cal_layout or given by hand
            # fl26swiss.dll runs the January-December season of one such league, the Liga FUTVE's of
            # phase 4: its title league -- the one a grand final decides (futve_cal) -- so playoffs of
            # groups, a grand final, and one league of the kind in a world
            if (p["apertura"].get("format") != "groups") or not p["apertura"].get("grand_final"):
                _problem(errs, names, "%s: an Apertura/Clausura league playing January to December has playoffs of "
                                      "two groups of four (playoff_format \"groups\") and a grand_final for now" % name)
                failed.add(name.lower())
                continue
            if p["apertura"].get("legs", 1) != 1:
                # 0.4.0's legs 2 (each tournament twice round) next to PR #155's calendar: cal_layout
                # lays one day a round of a single round robin, so not both for now
                _problem(errs, names, "%s: an Apertura/Clausura league playing January to December plays each "
                                      "tournament once round (legs 1) for now" % name)
                failed.add(name.lower())
                continue
            other = next((q["name"] for q in out if q.get("cal_days")), None)
            if other:
                _problem(errs, names, "%s and %s: one Apertura/Clausura league playing January to December in a world "
                                      "for now" % (other, name))
                failed.add(name.lower())
                continue
            try:
                oc = p.get("own_cup") or {}
                p["cal_days"] = cal_layout(name, p["clubs"], len(CALENDAR_CUP_DATE_DAYS) if oc else 0,
                                           GRAND_FINAL_LEGS.get(p["apertura"].get("grand_final"), 0),
                                           bool(oc.get("super")),
                                           modern_busy(recipe) if recipe_has_modern_conmebol(recipe) else (),
                                           L.get("calendar_days"))
            except BuildError as e:
                _problem(errs, names, str(e))
                failed.add(name.lower())
                continue
            if L.get("calendar_days"):
                p["calendar_days"] = {k: list(v) for k, v in L["calendar_days"].items()}
            po = str(L.get("places_order") or "table").strip().lower()
            if po not in ("table", "finals"):
                _problem(errs, names, "%s: the places_order is table or finals, not %r" % (name, L.get("places_order")))
                failed.add(name.lower())
                continue
            if po == "finals":
                if not recipe_has_modern_conmebol(recipe):
                    _problem(errs, names, "%s: continental places in the order of the finals come with the modern "
                                          "CONMEBOL competitions (conmebol: modern)" % name)
                    failed.add(name.lower())
                    continue
                p["places_order"] = "finals"
            if L.get("first_season_abroad") is False:
                p["first_season_abroad"] = False
        elif L.get("calendar_days"):
            _problem(errs, names, "%s: calendar_days are the days of a January-December Apertura/Clausura league "
                                  "(season \"calendar\" with apertura)" % name)
            failed.add(name.lower())
            continue
        if "first_season_abroad" in L and not isinstance(L["first_season_abroad"], bool):
            _problem(errs, names, "%s: first_season_abroad is true or false, not %r" % (name, L["first_season_abroad"]))
            failed.add(name.lower())
            continue
        if L.get("first_season_abroad") is False and not p.get("cal_days"):
            _problem(errs, names, "%s: first_season_abroad false is for the January-December Apertura/Clausura league "
                                  "(season \"calendar\" with apertura and a grand_final)" % name)
            failed.add(name.lower())
            continue
        if str(L.get("places_order") or "table").strip().lower() != "table" and not p.get("cal_days"):
            _problem(errs, names, "%s: places_order finals is for the January-December Apertura/Clausura league "
                                  "(season \"calendar\" with apertura and a grand_final)" % name)
            failed.add(name.lower())
            continue
        cine = L.get("cinematics") or {}
        if cine:
            keys = dict(CINE_FINALS)
            bad = (not isinstance(cine, dict) or sorted(set(cine) - set(keys))
                   or any(not isinstance(v, str) or not v.strip() or any(c in v for c in '|\\/\r\n') for v in cine.values()))
            if bad:
                _problem(errs, names, "%s: cinematics are {%s: a folder of content\\cinematics}" % (name, ", ".join(keys)))
                failed.add(name.lower())
                continue
            p["cinematics"] = {k: v.strip() for k, v in cine.items()}
        if L.get("ceremony"):
            if not (p.get("own_cup") or (p.get("apertura") or {}).get("format") == "groups"):
                _problem(errs, names, "%s: a trophy ceremony is for its finals -- a national cup, a super cup, "
                                      "or playoffs of groups" % name)
                failed.add(name.lower())
                continue
            p["ceremony"] = True
        by_name[name.lower()] = p
        out.append(p)
    share_slots(out)
    game_club_checks(out, base, errs)
    most = MAX_SPLITS if FL27 else MAX_SPLITS_FL26
    if sum(1 for p in out if p.get("split")) > most:
        _problem(errs, names, "at most %d split leagues%s" % (most, "" if FL27 else " in FL26 (32 in FL 2027)"))
    for p in out:
        # the points carry goes by the country's competition key, not by league (fl26swiss.c
        # split_keys): a Scottish split there would make the Clausura carry its points too
        q = next((q for q in out if p.get("apertura") and q.get("split") and not q.get("apertura")
                  and q["region"] == p["region"]), None)
        if q:
            _problem(errs, names, "%s and %s: a country has Apertura/Clausura or a split that keeps its"
                             " points, not both" % (p["name"], q["name"]))
    # Two splits in one country: the game finds a split's phases by the country's competition key
    # (0x1414ce270 under 0x14134a540; Iceland with Apertura/Clausura in both divisions, GitHub #45,
    # showed all 20 clubs under the first division and played no match in either). Since 08.11.2026
    # fl26swiss cuts that list to the split asking (rk_install), so a country may have more than one
    # -- in FL 2027; FL26 keeps the rule (mato 06.11.: FL26 gets bug fixes, FL27 the new features).
    for p in out if not FL27 else []:
        q = next((q for q in out if q is not p and p.get("split") and q.get("split")
                  and q["region"] == p["region"]), None)
        if q:
            _problem(errs, names, "%s and %s: only one league of a country can be split or Apertura/Clausura"
                             " in FL26 (more in FL 2027)" % (p["name"], q["name"]))
            break
    for p in out:
        if not (p.get("calendar") or p.get("follows_calendar")):
            continue
        # the whole country plays February to December: its cups and phases have European dates.
        # A division under the game's own Feb-Dec league (Colombia's) too (Discord, aaron 07.10.)
        # fase 6: Apertura/Clausura in the top division that plays January to December itself
        bad = [w for q in out if q["region"] == p["region"]
               for w, on in (("a split (%s)" % q["name"], q.get("split") and not q.get("apertura")),
                             ("Apertura/Clausura (%s)" % q["name"], q.get("apertura") and not q.get("cal_days")),
                             ("the league cup", q.get("league_cup"))) if on]
        if bad:
            _problem(errs, names, "%s: a country playing February to December cannot have %s yet -- take it off"
                             % (p["name"], ", ".join(bad)))
    for p in out:
        below = [q for q in out if q["above"] == p["rid"]]
        if below and p["exhibition"]:
            _problem(errs, names, "%s: an exhibition league has no league below it (%s)" % (p["name"], below[0]["name"]))
    # GitHub #98: several leagues under one are groups of one division, moved as one set
    gsets = group_sets(out, regrow, base, errs, names)
    production_membership = None
    if membership.FIELD in full or exchange_view:
        countries = {str(name).casefold(): fid for name, fid in country_ids(base)}
        country_by_reg = {rid: countries.get(str(name).casefold(), 0)
                          for rid, name in game_league_countries(base).items()}
        split = "Choose a league with a single table. Split seasons are outside this release."
        split_regs = split_regulars(base)
        blocked_game = dict.fromkeys(split_regs, split)
        if exchange_view:
            blocked_game.update(dict.fromkeys(split_regs.values(), split))
        for halves in game_season_totals(regrow).values():
            blocked_game.update(dict.fromkeys(halves, "Choose a league without multiple seasonal tournaments."))
        for g in gsets:
            for r, *_ in g["ups"] + g["lows"]:
                blocked_game.setdefault(r, "Choose a league outside the grouped promotion structure.")
        try:
            production_membership = membership.resolve(full, out, base, country_by_reg)
            if production_membership:
                membership.check_endpoints(production_membership, blocked_game, full)
        except membership.Error as e:
            for problem in e.problems:
                _problem(errs, names, problem)
    for t in zone_border_problems(out):
        _problem(errs, names, t)
    for t in zone_problems(out, zone_lands(cty, recipe.get("zones")), gsets):
        _problem(errs, names, t)
    fnotes += zone_notes(out)
    for t in youth_problems(out):
        _problem(errs, names, t)
    for p in out:
        if p.get("own_cup"):
            below = below_of(out, p["rid"])
            third = below_of(out, below["rid"]) if below else None
            national_cup(p, below, third if third and third.get("cup_join_own") else None)
    for t in club_id_problems(out + others, base):
        _problem(errs, names, t)
    # no `avoid` here: this numbering goes by position, and holding back the ids the world's own
    # clubs have now would give them other ids at every Build. Ids of clubs that left the world
    # are kept away from other clubs in build() (retired_tids), pins of absent clubs in here
    # review 18.11.2026: a NewLife club the last Build had keeps that id when the recipe has no pin of
    # it (a Build from the command line writes none); a club new to the recipe steps round every id
    # an earlier Build gave (new_avoid), so it never takes the id of a club that left
    nl_pins = previous_newlife_pins(prev)
    nl_pins.update({str(k): v for k, v in (full.get("newlife_ids") or {}).items()})
    nlt, free_ids = newlife_tids(full.get("leagues") or [], base, nl_pins, new_avoid=used_tids(prev))   # #90 / #88
    for p in out + others:
        p["newlife_tid"] = nlt
    import lbplayers
    lbplayers.SQUAD = SQUAD                # a new club's places: the squads Build makes
    for t in (player_check or lbplayers.check)(full):
        _problem(errs, names, t)
    # a swap the game's tables made out of date is left out with a note (jibibi: Fortaleza and
    # Remo in the same league now); the others are checked
    stale = stale_swaps(recipe, base)
    if stale:
        gone = [pr for pr, _n in stale]
        ed = dict(recipe.get("edits") or {})
        ed["swaps"] = [pr for pr in ed.get("swaps") or [] if pr not in gone]
        if not ed["swaps"]:
            ed.pop("swaps")
        recipe = dict(recipe, edits=ed)
    for t in swap_problems(recipe, base):
        _problem(errs, names, "clubs that swap leagues: " + t)
    for t in competition_problems(recipe.get("edits") or {}, base):
        _problem(errs, names, "competition names: " + t)
    import lbtrophies
    for t in lbtrophies.problems(recipe):
        _problem(errs, names, "trophies: " + t)
    if errs:
        raise PlanProblems(errs)
    # A game_europe key of a league these game tables do not have at all (Denmark's regulation
    # 141 in a game database with its league removed) is out of date. Leave its places out with
    # a note instead of stopping Build. A league the tables do have but below the top division
    # still goes through game_europe's own error.
    tops = game_place_leagues(base, regrow)
    kept, bad = stale_game_europe(recipe.get("game_europe"), tops)
    if bad:
        recipe = dict(recipe)
        recipe["game_europe"] = kept
        if not kept:
            recipe.pop("game_europe", None)
        for rid in bad:
            fnotes.append("European places: regulation %d is not a league in these game tables "
                          "-- its places are left out" % rid)
    # CONMEBOL is opt-in as one complete package. If the recipe never touches
    # South American continental access, keep FL26's vanilla Libertadores and do
    # not build Sudamericana/Recopa or the modern qualifying phases.
    access_recipe = modern_libertadores_recipe(recipe, base)
    modern_conmebol = access_recipe.get("_modern_libertadores_access") == "custom"

    ge, gr, gn, gcc = game_europe(access_recipe, regrow, region_of_cid, base)
    gstaged = game_stage_places(access_recipe, regrow, region_of_cid, base)
    ssums = season_sums(access_recipe, regrow)
    cup_sums = {h: e[0] for e in ssums for h in e[1:]}
    aaccess, accup, astaged, arows, arecipe = conmebol_association_places(
        access_recipe, base, out
    )
    conmebol_stages = own_stage_places({"leagues": out}) + gstaged + astaged
    continental_places = (
        [(p["rid"], pos, comp, 0)
         for p in out for pos, comp in p["europe"]]
        + gcc + accup
    )

    if modern_conmebol:
        reject_legacy_libq_with_modern(access_recipe, out, conmebol_stages)
        validate_modern_conmebol_access(
            out, ge, aaccess, conmebol_stages, continental_places
        )
        libq = libq_plan(conmebol_stages)
        suda_first = sudamericana_first_plan(
            conmebol_stages, continental_places
        )
    else:
        libq = None
        suda_first = None
    room = {p["rid"]: p["clubs"] for p in out}
    room.update({r: entries_of(base, M.reg_cid(regrow[r])) for r, _p, _c, _a in gcc})
    room.update({row["source"]: row["capacity"] for row in arows})
    concacaf_integration = None
    # A recipe without CONCACAF settings (every world made before #172, GigaPack 1.0) keeps its
    # CONCACAF Champions Cup as the generic cup it always had: its places are not read as the
    # 27-club format, which needs its own settings and a new career (25.11.2026, mato: a GigaPack
    # Build or Update must not lose the cup, and an old career must go on).
    if "concacaf" in recipe:
        try:
            config, sources, aliases = concacaf_sources(recipe, base, out, regrow, region_of_cid)
            access = concacaf.integration_access(config, sources, aliases)
            lc = access.get("leagues_cup")
            if lc and lc["ready"]:
                north, mexico = lc["sources"]
                source_by_id = {str(s["id"]): s for s in sources}
                if north != "51" or set(game_season_totals(regrow).get(51, ())) != {166, 167}:
                    lc["errors"].append("Leagues Cup requires the native MLS annual table and its two phases")
                else:
                    from leagues_probe import MLS
                    mx = source_by_id[mexico]
                    if not set(MLS) <= set(source_by_id[north].get("teams", ())):
                        lc["errors"].append("Leagues Cup requires the MLS clubs of its first edition in the game's MLS")
                    elif mx.get("capacity") != LC_SIDE or (mx.get("teams") is not None
                                                           and leagues_cup_mexico(mx["teams"]) is None):
                        # B550 (antonimus_, 07.12.2026): any Liga MX of 18 clubs -- the world's own,
                        # NewLife's, new clubs (their ids come with the Build: build_integrated_leagues)
                        lc["errors"].append("Leagues Cup requires a Liga MX of %d clubs" % LC_SIDE)
                lc["ready"] = not lc["errors"]
                if not lc["ready"]:
                    access = concacaf.integration_access(config, sources, aliases, lc["errors"])
            concacaf_integration = {"configuration": config, "access": access, "sources": sources, "aliases": aliases}
            for key, cup in access.items():
                if not cup["ready"]:
                    details = "; ".join(cup["errors"]) or "configured %s, need %s" % (cup.get("configured"), cup["required"])
                    name = concacaf.CUP_NAMES[concacaf.CUP_NUMBERS[key]]
                    fnotes.append("CONCACAF: omitting %s (%s)" % (name, details))
            continental_places = [p for p in continental_places if p[2] != concacaf.TARGET]
            existing_totals = {e[0] for e in ssums}
            qualified_sources = {str(s["id"]) for s in sources}
            ssums.extend([t] + halves for t, halves in game_season_totals(regrow).items()
                         if str(t) in qualified_sources and t not in existing_totals)
        except concacaf.QualificationError as e:
            raise BuildError(str(e)) from e
    pre_marks = {(p["rid"], e[0], e[1]): (e[2] if len(e) > 2 else 0)
                 for p in out for e in p.get("europe_pre") or [] if [e[0], e[1]] in p["europe"]}
    cups, notes = ccup_plan(continental_places, room, cup_sums,
                            modern_conmebol=modern_conmebol, pre=pre_marks)
    for c in cups:            # "ccup_pre": {"<cup number>": {"fill": day, "day": day}} moves a preliminary round
        q = (recipe.get("ccup_pre") or {}).get(str(c["number"])) or {}
        if c.get("pre") and q:
            c["pre"].update({k: int(q[k]) for k in ("fill", "day") if str(q.get(k, "")).isdigit()})
    if suda_first and not any(c["number"] == SUDAM for c in cups):
        raise BuildError("modern Sudamericana first stage needs the Copa Sudamericana group cup")
    if suda_first:
        # Modern Sudamericana runs on CONMEBOL's February-December calendar.
        # fl26swiss reads cal=1 and borrows the native Libertadores dates, fills
        # the groups immediately after the one-match first stage, and closes it
        # at the calendar-year teardown rather than in July.
        sud = next(c for c in cups if c["number"] == SUDAM)
        sud["opts"] = {"fill": conmebol_fills(recipe)["sam_group"], "national": 0, "days": [], "cal": 1}
    elif recipe.get("sudamericana_calendar") is not False and any(c["number"] == SUDAM for c in cups):
        # the classic Copa Sudamericana on the same calendar (the World Modpack, mato 23.10.; every
        # world since mato 07.11.2026, Vicentico: "that sudamericana that runs from december to april
        # should not exist"): it played August to May, so a Brazilian or Argentine club in the
        # Libertadores (February to November) could be drawn into it as well. Filled in February
        # from the tables the Libertadores is filled from, it takes the clubs after the
        # Libertadores' places. "sudamericana_calendar": false keeps it on August to May
        sud = next(c for c in cups if c["number"] == SUDAM)
        sud["opts"] = {"fill": SAM_GROUP_FILL, "national": 0, "days": [], "cal": 1}
    if "concacaf" not in recipe:
        legacy_concacaf_calendar(cups, out, regrow, region_of_cid, recipe)
    for c in cups:            # a game league's cup winner: its national cup is the game's (#95)
        c["winners"] = [[e[1], home_cup(regrow, region_of_cid, region_of_cid.get(M.reg_cid(regrow[e[1]])))]
                        for e in ccup_all_entries(c) if e[0] == "cup" and e[1] in regrow
                        and e[1] not in {p["rid"] for p in out}]
    home = [league_cup(p, out) for p in out if p.get("league_cup")]
    gcups, gsupers = game_cups(recipe, regrow, region_of_cid, base, out)
    home += gcups
    home += [c for p in out if p.get("apertura") for c in playoff_cups(p)]
    try:
        home += promo_cups(out, regrow, base, gsets)
    except BuildError as e:
        raise PlanProblems([(str(e), problem_where(str(e), names))])
    home += [preseason_cup(c, k, by_name) for k, c in enumerate(recipe.get("preseason_cups") or [])]
    home += trophy_cups(out)            # last: the cups before them keep the ids they had
    if recipe.get("caf_super_cup", True) and {CAF_CL, CAF_CC} <= {c["number"] for c in cups}:
        cups.append(caf_super_cup(recipe))
    if modern_conmebol and recipe.get("samerica_super_cup", True) and SUDAM in {c["number"] for c in cups}:
        cups.append(samerica_super_cup(recipe))
    for c in cups:
        k = str(c["number"])
        c["name"] = ((recipe.get("ccup_names") or {}).get(k) or "").strip() or c["name"]
        c["logo"] = (recipe.get("ccup_logos") or {}).get(k) or c.get("logo")
        if "|" in c["name"]:
            raise BuildError("%s: a name cannot have a | in it" % c["name"])
    if len(cups) + len(home) > MAX_CCUP:
        raise BuildError("%d continental, league and pre-season cups -- fl26swiss.dll takes %d"
                         % (len(cups) + len(home), MAX_CCUP))
    planned = {"world": recipe["world"], "leagues": out, "others": others, "edits": recipe.get("edits") or {},
            "free_ids": free_ids, "players": recipe.get("players") or {}, "uecl": bool(recipe.get("uecl", True)),
            "club_money": dict(recipe.get("club_money") or {}),   # FL 2027: the clubs' money (money_refs)
            "skipped": [t for _pr, t in stale] + fnotes        # what Build leaves out, with why
                       + (modern_clashes(out, recipe) if recipe_has_modern_conmebol(recipe) else [])
                       + window_clashes(out),
            "trophies": dict(recipe.get("trophies") or {}),     # Game content > Trophies (lbtrophies)
            "trophy_variants": dict(recipe.get("trophy_variants") or {}),   # FL 2027 (lbtrophies)
            "trophies_kept": bool(recipe.get("trophies_kept")),  # B481: a zip's world keeps its own
            "uecl_logo": recipe.get("uecl_logo") or None,
            "continental_emblems": copy.deepcopy(recipe.get("continental_emblems") or {}),
            "confederation_logos": dict(recipe.get("confederation_logos") or {}),   # FL 2027 (confgroups)
            "in_game_league_navigation": league_navigation(recipe),
            "uecl_name": (recipe.get("uecl_name") or "").strip() or None,
            "game_europe": ge, "game_replace": gr, "game_names": gn, "season_sums": ssums,
            "association_access": aaccess,
            "conmebol_associations": arows, "conmebol_associations_recipe": arecipe,
            "conmebol_stages": conmebol_stages,
            "libq": libq,
            "modern_libertadores_access": access_recipe.get("_modern_libertadores_access"),
            "suda_first": suda_first,
            "concacaf": None,
            "concacaf_integration": concacaf_integration,
            "concacaf_appearance": {str(n): {"name": ((recipe.get("ccup_names") or {}).get(str(n)) or "").strip() or default,
                                             "logo": (recipe.get("ccup_logos") or {}).get(str(n))}
                                    for n, default in concacaf.CUP_NAMES.items()},
            "uefa_seed": uefa_seed(recipe, out, regrow, region_of_cid),
            **uefa_access_sources(recipe, out, regrow, region_of_cid),
            "assoc_rank": assoc_rank(out, base, access_alias(regrow)),
            "access_alias": access_alias(regrow),
            "away_leagues": away_leagues(prev, names + sorted(used)),   # a renamed league's old name is its own
            "prev_clubs": prev_clubs(prev), "retired_tids": used_tids(prev),   # build(): ids stay with their clubs
            "prev_swaps": {str(k): v for k, v in prev_swaps(prev).items()},
            # build(): the players' ids follow their clubs' team ids (follow_tids); no cup takes a
            # spent id (free_comp_ids, SPENT)
            "prev_club_keys": club_tids(prev), "id_spent": {"rids": sorted(spent_r), "cids": sorted(spent_c)},
            "ccups": cups, "ccup_notes": notes, "home_cups": home, "game_supers": gsupers,
            "gsets": gsets,
            "europe_first": europe_first(recipe, by_name),
            "game_seasons": august_countries(recipe),
            "editable_kits": bool(recipe.get("editable_kits")),
            "squad": squad_of(recipe),
            "make_kits": recipe.get("make_kits", True) is not False,
            "replaced_kits": recipe.get("replaced_kits", True) is not False,
            "pack_faces": recipe.get("pack_faces", True) is not False,
            "country_order": recipe.get("country_order") or None,
            "cup_draw": cup_draw(recipe),
            "club_world_cup": cwc,                              # Leagues > More > Club World Cup
            # the cups' ids of the last Build, {key: {cid, reg, ...}}: build() gives each its own back
            "prev_cup_ids": kept_cups(prev_cups, names, [s["code"] for s in gsupers]),
            # B159: a world built with competition ids under 130 (eu4, r12) goes on with them
            "low_cids": low,
            # the recipe's keys kept as they were, for recipe_from_plan (RECIPE_SETTINGS)
            "settings": {k: copy.deepcopy(full[k]) for k in RECIPE_SETTINGS if k in full}}
    if production_membership is not None:
        planned[membership.PLAN_FIELD] = production_membership
    if exchange_view:
        available = membership._game_leagues(base)
        valid_refs = {(row["competition"], row["regulation"]) for row in available}
        friendly = game_info(base)["friendly_cids"]
        choices, stock = {}, []
        for rid, cid, name, teams in game_leagues(base):
            if cid in friendly:
                continue
            ref = {"kind": "game", "competition": cid, "regulation": rid}
            country = country_by_reg.get(rid)
            problem = membership.endpoint_problem(ref, blocked_game)
            if not problem and ((cid, rid) not in valid_refs or not country):
                problem = "The base tables do not identify a supported league roster or country."
            row = {"ref": ref, "teams": teams, "name": name, "country": country,
                   "tier": M.get_tier(regrow[rid]), "cid": cid, "problem": problem}
            choices["g%d" % cid] = row
            stock.append(row)
        for p in out:
            ref = {"kind": "ours", "league": p["name"]}
            choices["o" + p["name"]] = dict(ref=ref, name=p["name"], country=p["country"],
                                          tier=p["tier"], cid=p["cid"],
                                          problem=membership.endpoint_problem(dict(p, regulation=p["rid"]), blocked_game))
        rosters = membership.exchange_rosters(stock, out, production_membership)
        for row in choices.values():
            row["clubs"] = rosters[membership._node_key(row["ref"])]
        planned["exchange_view"] = choices
    return planned


def ff_cid(c):
    """a competition id whose low byte is 0xff (255, 511, 767, 1023). FL 2027 Megapack 08.11.2026:
    Bulgaria's split on 255 played its whole regular phase (182 of 182 matches) and the game never
    called the phase over, so its three groups stayed empty; the 27 other splits, none on such an
    id, all went on to their groups. The game keeps the competition key (the id, +0x80 of the
    season entry) and somewhere still reads its low byte as the old one-byte "no competition".
    A split never gets one, and in a wide world (FL 2027) no new league does; a league that is
    not a split keeps the id it was built with."""
    return isinstance(c, int) and c & 0xff == 0xff


# FL 2027 Megapack mp40, 08.11.2026: Bulgaria's split, moved off 255 to 703, again played its whole
# regular phase and never went on to its groups -- the only split of 28 whose id's low byte (191)
# was the id of another league of ours (the Nigeria National League, still running in March); the
# 15 others past 255 fall on ids of the game's own. So the game reads the low byte of the split's
# id when it asks whether the phase is over, and 255 was the same thing. A split past 255 takes an
# id whose low byte no other league or cup of the world has (AVOID_CIDS keeps the cups off them).
# mp41 (08.11.): moved to 769 (low byte 1, an id of the game's own), its groups again never started;
# every split under 255 (13 of them) always went on. So plan() puts a split under 255 whenever it
# can -- a free id, or one swapped with a league that is no split -- and split_alias is the last
# resort for a world with no such id left.
AVOID_CIDS = set()


def split_alias(c, others):
    """a split league's competition id `c` is no good: its low byte is 0xff (ff_cid), or, past
    255, 0 (768: the other "no competition" byte) or the id of another league or cup of the
    world (`others`)"""
    return ff_cid(c) or (c > 0xff and ((c & 0xff) == 0 or (c & 0xff) in others))


def split_league(L):
    return bool(L.get("split") or L.get("apertura"))


def low_cids(prev):
    """B159 (AHMED, Tysonche35 19.10.): the last Build gave a league or a cup a competition id
    under CID_FROM (eu4 and r12 were built with FL26_LOW_CIDS=1). Such a world keeps the low ids
    in its pool: without them its own cups found no id ("no free competition ids left", or out
    of ids for a cup) on a Build with nothing changed"""
    p = prev or {}
    cids = [L.get("cid") for L in (p.get("leagues") or []) + (p.get("others") or []) if isinstance(L, dict)]
    cids += [w.get("cid") for w in (p.get("cup_ids") or {}).values() if isinstance(w, dict)]
    return any(isinstance(c, int) and c < CID_FROM for c in cids)


def held_cids(prev):
    """the competition ids the last Build gave its leagues and cups: an id the pool leaves out for new
    worlds (mkworld.EMBLEM_ONLY_CIDS, #178) stays theirs"""
    p = prev or {}
    cids = [L.get("cid") for L in (p.get("leagues") or []) + (p.get("others") or []) if isinstance(L, dict)]
    cids += [w.get("cid") for w in (p.get("cup_ids") or {}).values() if isinstance(w, dict)]
    return {c for c in cids if isinstance(c, int)}


def kept_cups(ids, names, codes=None):
    """the cups' ids of the last Build (renamed_cups) less those of cups the recipe has no more:
    a league taken out held its national and super cup's ids for good (B159), and they are the
    ones a world near 255 competitions needs. `codes`: the game super cups still there, None
    keeps them all"""
    have = {n.lower(): n for n in names}
    out = {}
    for k, w in ids.items():
        kind, _, name = k.partition(":")
        if kind in ("cup", "super") and name.lower() not in have:
            continue
        if kind in ("cup", "super") and "%s:%s" % (kind, have[name.lower()]) not in ids:
            # under its league's name as the recipe spells it now: pinned_ids and ticked_cups look it
            # up so (hugo 02.12.2026: the GigaPack's "Niké liga", a pack's "Niké Liga" -- the league
            # kept its ids, its cup took new ones and the Build stopped on them)
            k = "%s:%s" % (kind, have[name.lower()])
        if kind == "gsuper" and codes is not None and name not in codes:
            continue
        out[k] = w
    return out


def ticked_cups(ids, leagues, names, pins):
    """the cups' ids of the last Build (kept_cups) less those of a cup the league has unticked
    since: its national cup, super cup or league cup is gone from the world, so its id is free
    again. B273 (juanjose6124 29.10.2026): a world near its limit untick cups to make room for
    new leagues, but their ids stayed held until one more Build and it said "no free
    competition ids left" """
    out = dict(ids)
    for L, nm in zip(leagues, names):
        if not L.get("cup"):
            out.pop("cup:" + nm, None)
        if not (L.get("cup") and L.get("supercup")):
            out.pop("super:" + nm, None)
        rid = (pins.get(nm.lower()) or {}).get("rid")
        if not L.get("league_cup") and isinstance(rid, int):
            out.pop("ccup:FL_%03d_LCUP" % rid, None)
        if not L.get("trophy") and isinstance(rid, int):
            out.pop("ccup:FL_%03d_TCUP" % rid, None)
    return out


def renamed_cups(ids, renamed):
    """the cups' ids of the last Build (plan's cup_ids), with a renamed league's national cup and
    super cup under its name now: they are keyed by the league's name ("cup:<name>"), and a
    career holds their ids as it holds the league's (built_as, plan above)"""
    out = dict(ids)
    for nm, was in renamed.items():
        for kind in ("cup", "super"):
            old = next((k for k in ids if k.lower() == "%s:%s" % (kind, was)), None)
            if old and "%s:%s" % (kind, nm) not in out:
                out["%s:%s" % (kind, nm)] = out.pop(old)
    return out


CUP_DRAWS = ("seeded", "random", "off")


def cup_draw(recipe):
    """how the country cups are drawn: "seeded" (the default) puts the top division's clubs into
    the later rounds and spreads them over both halves, so they meet the lower leagues' clubs
    and not each other early; "random" draws the bracket blind; "off" leaves it as the game
    fills it, in list order -- every top club on one side (in game, 07.10.)"""
    v = (recipe.get("cup_draw") or "seeded").strip().lower()
    if v not in CUP_DRAWS:
        raise BuildError("cup_draw %r: one of %s" % (v, ", ".join(CUP_DRAWS)))
    return v


def newlife_of(L):
    """a league's "newlife" as the plan keeps it: the clubs' NewLife ids (None: a club of its own,
    Dale pack) and, as the recipe had them, the release's version and league key, which only the
    NewLife page reads (recipe_from_plan gives them back)"""
    nl = L.get("newlife") if isinstance(L.get("newlife"), dict) else {}
    out = {"clubs": [int(i) if str(i or "").strip().isdigit() else None for i in nl.get("clubs") or []]}
    out.update({k: copy.deepcopy(v) for k, v in nl.items() if k != "clubs"})
    return out


def others_plan(groups, base, cty, pins=None):
    """the plan of the recipe's clubs in no league (the "others" key): what plan() makes of a
    league, less everything that belongs to a competition. `pins`: prev_pins of the last
    Build's groups, whose new clubs keep their team ids as a league's do (prev_teams)"""
    import mkflags
    out = []
    for L in groups:
        name = L["name"].strip()
        pool = OTHERS.get(str(L.get("others")).strip().lower())
        if pool is None:
            raise BuildError("%s: others is %s, not %r" % (name, ", ".join(OTHERS), L.get("others")))
        n = int(L.get("clubs", 0) or 0)
        if not 1 <= n <= OTHERS_MAX:
            raise BuildError("%s: %d clubs -- a group of clubs in no league has 1..%d" % (name, n, OTHERS_MAX))
        fid = mkflags.by_name(cty, L.get("country", ""))
        if fid is None:
            raise BuildError("%s: no country called %r in Country.bin" % (name, L.get("country")))
        bad = [w for w, on in (("the division above it", L.get("above") not in (None, "")),
                               ("the European places", L.get("europe")), ("the national cup", L.get("cup")),
                               ("the league cup", L.get("league_cup")), ("the third cup", L.get("trophy")),
                               ("the split", L.get("split")),
                               ("the Apertura/Clausura", L.get("apertura")), ("exhibition", L.get("exhibition")),
                               ("clubs of the game", L.get("game_clubs"))) if on]
        if bad:
            raise BuildError("%s: clubs in no league have no league around them -- take off %s"
                             % (name, ", ".join(bad)))
        p = {"name": name, "others": pool, "country": fid, "clubs": n,
             "club_names": list(L.get("club_names") or []),
             "club_crests": list(L.get("club_crests") or []),
             "club_abbrs": list(L.get("club_abbrs") or []),
             "club_coaches": list(L.get("club_coaches") or []),
             "club_coach_countries": list(L.get("club_coach_countries") or []),
             "formation": str(L.get("formation") or "").strip(),
             "club_formations": [str(x or "").strip() for x in (L.get("club_formations") or [])],
             "club_ids": [int(x) if str(x or "").strip().isdigit() else None
                          for x in (L.get("club_ids") or [])][:n],
             "club_kits": list(L.get("club_kits") or []),
             "club_away_kits": list(L.get("club_away_kits") or []),
             "club_third_kits": list(L.get("club_third_kits") or []),
             # 21.11.2026: Kit Server folders of the group's clubs, as a league's (lbservers.wanted);
             # without them Honduras Others and the like got only kits drawn from colours
             "kit_folders": list(L.get("kit_folders") or []),
             "newlife": newlife_of(L),
             "game_clubs": {}}
        q = (pins or {}).get(name.lower()) or {}
        if q.get("teams"):
            # a league removed in front of the group moved its clubs' ids (0.2.4, editing a world)
            p["prev_teams"] = [t if isinstance(t, int) else None for t in q["teams"]]
            p["prev_names"] = [str(x or "").strip().lower() for x in (q.get("club_names") or [])]
        if len(p["club_names"]) > n:
            raise BuildError("%s: %d club names for %d clubs" % (name, len(p["club_names"]), n))
        p["formation_notes"] = known_formations(p, base, name)
        out.append(p)
    return out


def game_club_checks(out, base, errs=None):
    """the clubs of the game the leagues of plan `out` take (game_places): each usable, each in
    one place only, and each that plays anywhere in the game (a league, a cup, a continental
    competition) with a club to take its place there -- one in no competition at all, or a new
    one ({"name": ...}), so every competition keeps its number of clubs. Normalises "swap" to
    None, a team id or {"name": ...}. errs: a list to add the problems to (with where they
    are, see plan), not raised"""
    if not any(p.get("game_clubs") for p in out):
        return
    info = game_info(base)
    names = [p["name"] for p in out]

    def bad_(text):
        if errs is None:
            raise BuildError(text)
        _problem(errs, names, text)
    used = {}
    for p in out:
        for at, g in sorted(p["game_clubs"].items()):
            tid = g["id"]
            bad = game_club_problem(info, tid)
            if bad:
                if tid not in info["clubs"] and p.get("newlife"):
                    # B324: a world made with FL26 on FL27, which has 60 of its clubs no more
                    bad += " (NewLife Database > Update my leagues makes it a new club)"
                bad_("%s, club %d: %s" % (p["name"], at + 1, bad))
                g["bad"] = True
                continue
            if tid in used:
                bad_("%s, club %d: %s is in %s and in %s: a club plays in one league"
                     % (p["name"], at + 1, club_label(info, tid), used[tid], p["name"]))
                continue
            used[tid] = p["name"]
    for p in out:
        for at, g in sorted(p["game_clubs"].items()):
            if g.pop("bad", False):
                continue
            tid, sw = g["id"], g.get("swap")
            name = club_label(info, tid)
            where = game_club_where(info, tid, g.get("keep"))
            if not where:
                g["swap"] = None                     # nothing to hand over
                continue
            if sw in (None, "", {}, 0):
                cont = not game_club_where(info, tid, True)
                bad_("%s, club %d: %s plays in %s -- pick the club that takes its place there%s"
                                 % (p["name"], at + 1, name, ", ".join(where),
                                    " (or tick 'It keeps its places in continental competitions' in Club of "
                                    "the game)" if cont else ""))
                continue
            if isinstance(sw, dict):
                nm = str(sw.get("name") or "").strip()
                if not nm:
                    bad_("%s, club %d: the new club taking %s's place needs a name"
                                     % (p["name"], at + 1, name))
                    continue
                g["swap"] = {"name": nm}
                continue
            try:
                sid = int(sw)
            except (TypeError, ValueError):
                bad_("%s, club %d: %r is not a club of the game" % (p["name"], at + 1, sw))
                continue
            bad = game_club_problem(info, sid)
            if bad:
                bad_("%s, club %d: the club taking %s's place: %s" % (p["name"], at + 1, name, bad))
                continue
            if not plays_in_nothing(info, sid):
                bad_("%s, club %d: %s already plays in %s; the club taking %s's place must be one"
                                 " that plays in nothing" % (p["name"], at + 1, info["clubs"][sid][0],
                                                            ", ".join(game_club_where(info, sid)), name))
                continue
            if sid in used:
                bad_("%s is used twice (%s)" % (info["clubs"][sid][0], used[sid]))
                continue
            used[sid] = "%s, in %s's place" % (p["name"], name)
            g["swap"] = sid


def previous_newlife_pins(prev):
    """Recover pins by catalog identity, including swaps built by an older reader."""
    explicit, migrated = {}, {}
    for q in (prev or {}).get("leagues") or []:
        if not isinstance(q, dict):
            continue
        for key, tid in (q.get("newlife_tid") or {}).items():
            cid = Catalog.decimal(key)
            if newlife_key_kind(cid) is not None and type(tid) is int:
                explicit.setdefault(str(cid), tid)
        for value, tid in zip((q.get("newlife") or {}).get("clubs") or [], q.get("teams") or []):
            cid = Catalog.decimal(value)
            category = newlife_key_kind(cid)
            if category in ("swap", "legacy_game") and type(tid) is int and cid != tid:
                key = str(cid)
                prior = migrated.setdefault(key, tid)
                if prior != tid:
                    raise BuildError(f"Conflicting previous world IDs for swapped NewLife club {key}.")
    return dict(migrated, **explicit)


def newlife_tids(leagues, base, pins=None, avoid=(), new_avoid=()):
    """({NewLife club id: world id}, free ids left in the new-club block) for every NewLife club
    of the recipe's leagues that is built as a new club. Counting up after the ids the builder
    gives its own clubs and after any recipe club_ids, in a fixed order (leagues in recipe order,
    clubs in league order), so the same recipe always gives the same ids (#90 / #88). The
    NewLife id of a club the game already has is not here: that club keeps the game's id.
    pins (the recipe's "newlife_ids", {NewLife id as text: world id}) are the ids clubs had at
    an earlier Build: a club keeps its own when a league before it changes, is removed or is
    updated to a newer NewLife, and a Kit Server map.txt keyed on it keeps working (0.1.8).
    A pin whose club is not in the recipe now still holds its id (the club takes it back when it
    returns), and `avoid` (used_tids: every id an earlier Build of the world gave a club) is
    stepped round while an id is free past it, so no club gets an id another club had."""
    raw = pesdb.wesys_unpack(open(os.path.join(base, "Team.bin"), "rb").read())
    have = {int.from_bytes(raw[o + W.T_ID:o + W.T_ID + 4], "little") for o in range(0, len(raw), W.T_REC)}
    taken = set(have)
    clash = id_mask_clash(have)
    rows = []
    catalog_seen = set()
    seen_where = {}          # B576: the league and club that took a catalog id first
    native_clubs = {int.from_bytes(raw[o + W.T_ID:o + W.T_ID + 4], "little")
                    for o in range(0, len(raw), W.T_REC) if not raw[o + T_NATIONAL] & 0x80}
    known_pins = {Catalog.decimal(k) for k in (pins or {})}
    explicit_world = {}
    for L in leagues:
        n = int(L.get("clubs") or 0)
        gc = set()
        for e in L.get("game_clubs") or []:
            try:
                gc.add(int(e.get("at", -1)))
            except (TypeError, ValueError, AttributeError):
                pass
        ids = [int(x) if str(x or "").strip().isdigit() else None for x in (L.get("club_ids") or [])][:n]
        nl = []
        for k, value in enumerate(((L.get("newlife") or {}).get("clubs") or [])[:n]):
            if value in (None, "", 0, "0") and not isinstance(value, bool):
                nl.append(None)
                continue
            cid = Catalog.decimal(value)
            category = newlife_key_kind(cid)
            if category is None:
                raise BuildError(f"Unsupported NewLife club ID {value!r} in {L.get('name', 'league')}.")
            if category == "swap" and cid - Catalog.SWAP_KEY not in native_clubs and cid not in known_pins:
                raise BuildError(f"Unrecognized swapped NewLife club ID {cid} in {L.get('name', 'league')}.")
            if category == "legacy_game" and k in gc:
                # Legacy recipes can repeat the native club ID in this slot.
                nl.append(None)
                continue
            if category:
                if cid in catalog_seen:
                    # B576 (_jibibi01, beta 0.5.0): say which two leagues, or nobody finds them
                    first = seen_where.get(cid, ("?", "?"))
                    names = L.get("club_names") or []
                    here = (L.get("name", "league"), names[k] if k < len(names) and names[k] else "club %d" % (k + 1))
                    raise BuildError(f"Duplicate NewLife catalog club ID {cid} in this world: {first[1]} in "
                                     f"{first[0]} and {here[1]} in {here[0]}. The same club can be in one league "
                                     f"only: take it out of one of them (Leagues > Edit).")
                if k in gc:
                    raise BuildError(f"NewLife catalog club ID {cid} also has a native club at its slot.")
                catalog_seen.add(cid)
                names = L.get("club_names") or []
                seen_where[cid] = (L.get("name", "league"), names[k] if k < len(names) and names[k] else "club %d" % (k + 1))
                if k < len(ids) and ids[k]:
                    explicit_world[cid] = ids[k]
            nl.append(cid)
        rows.append((n, gc, ids + [None] * (n - len(ids)), nl + [None] * (n - len(nl))))
        taken |= {t for t in ids if t}
    top = max(have) if have else 0
    nxt = top + 1
    present = catalog_seen
    pinned = dict(explicit_world)               # explicitly assigned world IDs take priority
    for k, v in sorted((pins or {}).items(), key=lambda kv: str(kv[0])):
        k, v = int(k) if str(k).isdigit() else None, int(v) if str(v).isdigit() else None
        if k in present and k not in pinned and v and top < v <= CLUB_ID_MAX and v not in taken and v not in pinned.values():
            pinned[k] = v
    taken |= set(pinned.values())
    # ids that belonged to another club: a pin of a club not in the recipe now, an id of an
    # earlier Build. Given out again only when the block has no other id left
    held = ({int(v) for v in (pins or {}).values() if str(v).isdigit()}
            | {t for t in avoid if isinstance(t, int)}) - taken
    held = {t for t in held if top < t <= CLUB_ID_MAX}
    # review 18.11.2026: this numbering goes by position, so a NewLife club new to the recipe took the
    # id a club of the world had at the last Build when one before it left. A club without a pin
    # steps round every id an earlier Build gave (new_avoid: used_tids)
    fresh = frozenset(t for t in new_avoid if isinstance(t, int) and top < t <= CLUB_ID_MAX) - set(pinned.values())

    def take(skip=frozenset()):
        nonlocal nxt
        if skip:                          # a new NewLife club: past the ids of the world's clubs (new_avoid)
            v = nxt
            while v in taken or v in clash or v in held or v in skip:
                v += 1
            if v <= CLUB_ID_MAX:
                taken.add(v)
                return v
        while nxt in taken or nxt in clash or nxt in held:
            nxt += 1
        if nxt > CLUB_ID_MAX and held:
            held.clear()
            nxt = top + 1
            while nxt in taken or nxt in clash:
                nxt += 1
        if nxt > CLUB_ID_MAX:
            raise BuildError("no team ids left up to %d: the new-club block %d..%d is full"
                             % (CLUB_ID_MAX, top + 1, CLUB_ID_MAX))
        v = nxt
        taken.add(v)
        nxt += 1
        return v

    def is_newlife(nl, k):
        return k < len(nl) and newlife_key_kind(nl[k]) is not None

    for n, gc, ids, nl in rows:                 # the builder's own clubs first
        for k in range(n):
            if k in gc or (k < len(ids) and ids[k]) or is_newlife(nl, k):
                continue
            take()
    m = {}
    for n, gc, ids, nl in rows:                 # then the NewLife clubs, in the same order
        for k in range(n):
            if not is_newlife(nl, k):
                continue
            m[nl[k]] = pinned[nl[k]] if nl[k] in pinned else take(fresh)
    return m, max(CLUB_ID_MAX - max([nxt - 1] + list(pinned.values()) + [t for t in m.values()]), 0)


def pin_newlife(recipe, base, pl=None):
    """write the world id every NewLife club of the recipe gets into recipe["newlife_ids"], so
    the next Build gives it the same one (newlife_tids). A pin stays when its club leaves the
    recipe: the club takes it back when it returns. True when the recipe changed."""
    pins = recipe.setdefault("newlife_ids", {})
    if pl is not None:                    # the ids plan() gave (it steps round the ids of the clubs that left)
        m = {}
        for q in (pl.get("leagues") or []) + (pl.get("others") or []):
            for k, v in (q.get("newlife_tid") or {}).items():
                m.setdefault(k, v)
    else:
        m, _free = newlife_tids(recipe.get("leagues") or [], base, pins)
    new = {str(k): v for k, v in m.items() if pins.get(str(k)) != v}
    pins.update(new)
    if not pins:
        recipe.pop("newlife_ids")
    return bool(new)



def club_id_problems(out, base):
    """problems with the club ids the recipe gives its own clubs, as sentences"""
    raw = pesdb.wesys_unpack(open(os.path.join(base, "Team.bin"), "rb").read())
    have = {int.from_bytes(raw[o + W.T_ID:o + W.T_ID + 4], "little") for o in range(0, len(raw), W.T_REC)}
    lo = max(have) + 1
    err, seen = [], {}
    for p in out:
        for k, tid in enumerate(p.get("club_ids") or []):
            if tid is None:
                continue
            who = "%s, club %d" % (p["name"], k + 1)
            if tid in have:
                err.append("%s: id %d is a club of the game" % (who, tid))
            elif not lo <= tid <= CLUB_ID_MAX:
                err.append("%s: id %d -- a new club's id is %d..%d" % (who, tid, lo, CLUB_ID_MAX))
            elif tid in seen:
                err.append("%s: id %d is also %s's" % (who, tid, seen[tid]))
            seen[tid] = who
    return err


def cup_field(field):
    """a league cup of `field` (league places, the strongest first): the biggest of
    LEAGUE_CUP_SIZES there are clubs for, and the clubs past it in a pre-round -- the last 2x
    places, the strongest v the weakest, the weaker at home first; the winner of tie k takes
    the knockout's place size - x + k. Returns (knockout entries, pre-round entries), the
    knockout paired the strongest v the weakest and a pre-round winner as ("pre", k); (None, [])
    when there are fewer than LEAGUE_CUP_SIZES[-1] clubs."""
    size = next((s for s in LEAGUE_CUP_SIZES if s <= len(field)), None)
    if size is None:
        return None, []
    x = min(len(field) - size, LEAGUE_PRE_MAX, size)
    pre = field[size - x:size + x]
    pre = [pre[j] for i in range(x) for j in (2 * x - 1 - i, i)]
    main = field[:size - x] + [("pre", k) for k in range(x)]
    return [main[j] for i in range(size // 2) for j in (i, size - 1 - i)], pre


def league_ko_cup(tiers, calendar=False):
    """a single-match league cup of tiers [(league, clubs)] -- the top division and the divisions
    under it, top first: its entries, the top division's places first and then the next
    division's, cut to the largest of LEAGUE_KO_SIZES there are clubs for (only the first two
    divisions play), and its options; (None, None) under LEAGUE_KO_SIZES[0] clubs.
    The options keep the id the two-legged cup's pre-round had (`reserve`): that cup took the
    biggest of LEAGUE_CUP_SIZES its divisions filled and a pre-round of the rest, and every cup
    built after it in the same world keeps the regulation id it had."""
    field = [(r, pos) for r, n in tiers[:2] for pos in range(1, n + 1)]
    size = max((s for s in LEAGUE_KO_SIZES if s <= len(field)), default=None)
    if size is None:
        return None, None
    old = []
    for r, n in tiers:
        if len(old) >= LEAGUE_CUP_SIZES[0]:
            break
        old += [(r, pos) for pos in range(1, n + 1)]
    _main, pre = cup_field(old)
    return field[:size], {"fill": LEAGUE_CUP_FILL if calendar else LEAGUE_KO_FILL, "national": 1,
                          "days": LEAGUE_KO_CAL_DAYS if calendar else LEAGUE_KO_DAYS,
                          "like": LEAGUE_KO_LIKE, "draw": "byes", "reserve": 1 if pre else 0}


def league_cup(p, out):
    """the league cup of top division p: a single-match knockout of its division and the one
    below it (the recipe's), league_ko_cup"""
    tiers, q = [], p
    while q and len(tiers) < 4:
        tiers.append((q["rid"], q["clubs"]))
        q = below_of(out, q["rid"])
    field, opts = league_ko_cup(tiers, bool(p.get("calendar") or p.get("follows_calendar")))
    if field is None:
        raise BuildError("%s has %d clubs, a league cup needs %d"
                         % (p["name"], p["clubs"], LEAGUE_KO_SIZES[0]))
    if p["league_cup"].get("days"):                   # its own days (league_cup_days, FL 2027)
        opts["days"] = list(p["league_cup"]["days"])
    return {"name": p["league_cup"]["name"], "code": "FL_%03d_LCUP" % p["rid"], "kind": "league",
            "logo": p["league_cup"].get("logo"),
            "country": p["country"], "region": p["region"], "groups": 0, "entry": field,
            "opts": opts}


def day_md(d):
    """a day of the year (2026, realcal.day) as "MM-DD" """
    import datetime
    return (datetime.date(2026, 1, 1) + datetime.timedelta(days=d)).strftime("%m-%d")


def cup_days(spec, name, what, calendar=False):
    """the days of the year of a cup's own dates (league_cup_days, trophy_days: CUP_DAY_SLOTS
    "MM-DD"), request #4 (FL 2027): in the season's order inside the cup weeks, CUP_DAY_GAP days
    apart at least, none a European day nor within two days of a national cup's (NATCUP_DAYS).
    BuildError naming what is wrong"""
    import realcal
    if not isinstance(spec, (list, tuple)) or len(spec) != CUP_DAY_SLOTS:
        raise BuildError("%s: %s takes %d dates -- first, second and third round, quarter-final, semi-final "
                         "and final -- not %r" % (name, what, CUP_DAY_SLOTS, spec))
    days = []
    for x in spec:
        try:
            days.append(realcal.day(str(x).strip()))
        except (ValueError, TypeError):
            raise BuildError("%s: %s: %r is not a date (MM-DD)" % (name, what, x))
    fill = LEAGUE_CUP_FILL if calendar else LEAGUE_KO_FILL
    order = (lambda d: d) if calendar else season_ord
    lo, hi = order(fill + CUP_DAY_GAP), order(realcal.day("12-23" if calendar else "05-31"))
    for d, x in zip(days, spec):
        if not lo <= order(d) <= hi:
            raise BuildError("%s: %s on %s -- its rounds are played from %s to %s"
                             % (name, what, x, "09-13" if calendar else "08-18", "12-23" if calendar else "05-31"))
        if d in EURO_DAYS:
            raise BuildError("%s: %s on %s, a European day -- take another one" % (name, what, x))
        if any(abs(d - n) <= 2 or abs(d - n) >= 363 for n in NATCUP_DAYS):
            raise BuildError("%s: %s on %s, two days or less from a round of the national cups" % (name, what, x))
    for a, b, x in zip(days, days[1:], spec[1:]):
        if order(b) - order(a) < CUP_DAY_GAP:
            raise BuildError("%s: %s on %s -- the dates go in order, %d days apart at least"
                             % (name, what, x, CUP_DAY_GAP))
    return days


def trophy_cups(out):
    """the third cups (trophy) of the plan's divisions, trophy_cup each; a division in two of them
    (a third cup on it and on the division above) is refused"""
    res = []
    for p in out:
        if not p.get("trophy"):
            continue
        up = next((q for q in out if q["rid"] == p["above"]), None)
        if up is not None and up.get("trophy"):
            raise BuildError("%s and %s: a third cup takes its division and the one below, so two divisions in "
                             "a row cannot both have one" % (up["name"], p["name"]))
        res.append(trophy_cup(p, out))
    return res


def trophy_cup(p, out):
    """the third cup (trophy) of division p, request #4 (FL 2027): the league cup's single-match
    knockout (league_ko_cup) of p and the division below it, on TROPHY_DAYS or its own"""
    tiers, q = [], p
    while q and len(tiers) < 2:
        tiers.append((q["rid"], q["clubs"]))
        q = next((b for b in out if b["above"] == q["rid"]), None)
    field, opts = league_ko_cup(tiers)
    if field is None:
        raise BuildError("%s has %d clubs, a third cup needs %d" % (p["name"], p["clubs"], LEAGUE_KO_SIZES[0]))
    t = p["trophy"]
    opts = dict(opts, fill=TROPHY_FILL, days=list(t.get("days") or TROPHY_DAYS), reserve=0)
    return {"name": t["name"], "code": "FL_%03d_TCUP" % p["rid"], "kind": "league", "trophy": True,
            "logo": t.get("logo"), "country": p["country"], "region": p["region"], "groups": 0,
            "entry": field, "opts": opts}


def game_tops(base):
    """[(reg id, name, has a super cup)] of the game's top divisions, for game_cups"""
    comp, regs = M.load(base, "Competition.bin"), M.load(base, "CompetitionRegulation.bin")
    regrow = {u16(regs, i * M.REG + M.R_ID): regs[i * M.REG:(i + 1) * M.REG]
              for i in range(len(regs) // M.REG)}
    region_of_cid = {M.comp_cid(comp, i * M.COMP): M.dec_region(comp[i * M.COMP + M.REGION_OFF])
                     for i in range(len(comp) // M.COMP)}
    return [(r, n, bool(home_supercup(regrow, region_of_cid, region_of_cid[c])))
            for r, c, n, _t in game_leagues(base) if M.get_tier(regrow[r]) == 1]


def access_alias(regrow):
    """{"<shipped regulation>": regulation} of the access list's leagues the tables in use do not
    have, each with the top division in its place (fl26world.ACCESS_FALLBACK, request #5: FL 2027's
    Belgium, one league of 18 at 115 with no 155); {} for FL26's tables"""
    return {str(r): f for r, f in sorted(fl26world.ACCESS_FALLBACK.items())
            if r not in regrow and f in regrow and M.get_tier(regrow[f]) == 1}


def access_reg(rid, regrow, region_of_cid):
    """the regulation the access list names for top division rid: itself, or for a league the
    game splits (Scotland, Belgium, Denmark) the phase of the same region the list names"""
    shipped = {e[0] for e in fl26world.SHIPPED_ACCESS if e[0] < 1024}
    if rid in shipped:
        return rid
    reg = region_of_cid.get(M.reg_cid(regrow[rid]))
    return next((r for r in sorted(shipped) if r in regrow
                 and region_of_cid.get(M.reg_cid(regrow[r])) == reg), rid)


# Synthetic access source for a CONMEBOL association with no playable domestic league
# in this world. Real regulation ids and their replicas stay below 0x8000; the
# low nine bits carry Country.bin's id.
ASSOC_SOURCE = 0x8000
ASSOC_COUNTRY_MASK = 0x01ff
FINAL_ASSOC_RANK = 40

CONMEBOL_MODERN = "modern"                 # the recipe's "conmebol" for the modern competitions


def _comp_of(e):
    """a place's competition, or None for a malformed one"""
    try:
        return int(e[1])
    except (TypeError, ValueError, IndexError):
        return None


def modern_conmebol_places(recipe):
    """the places of the recipe only the modern CONMEBOL competitions have: a new league's or a
    game league's place in Libertadores phase 1, 2 or 3 or the Sudamericana's first stage
    (fl26world.CONMEBOL_STAGE_IDS), and every CONMEBOL association rank. [(where, position,
    competition)], where a league's name, "g<regulation>" for a league of the game or
    "a:<country>" for an association: what turning the modern competitions off takes out"""
    out = []
    for L in recipe.get("leagues") or []:
        out += [(L.get("name") or "?", e[0], _comp_of(e)) for e in L.get("europe") or []
                if _comp_of(e) in fl26world.CONMEBOL_STAGE_IDS]
    for key, places in sorted((recipe.get("game_europe") or {}).items(), key=lambda kv: str(kv[0])):
        out += [("g%s" % key, e[0], _comp_of(e)) for e in places or []
                if _comp_of(e) in fl26world.CONMEBOL_STAGE_IDS]
    assoc = recipe.get("conmebol_associations") or {}
    for key, places in sorted(assoc.items() if isinstance(assoc, dict) else [], key=lambda kv: str(kv[0])):
        out += [("a:%s" % key, e[0], _comp_of(e)) for e in places or [] if isinstance(e, (list, tuple))]
    return out


def conmebol_days(recipe):
    """the modern CONMEBOL rounds' days, {piece: (day, ...)} for CONMEBOL_DAYS: the recipe's
    "conmebol_days" by hand, the shipped days for the rest. BuildError for a piece it has not got,
    the wrong number of days, days out of order or out of the piece's room"""
    hand = recipe.get("conmebol_days") or {}
    if not isinstance(hand, dict):
        raise BuildError("conmebol_days: {piece: [day, ...]}, not %r" % (hand,))
    bad = sorted(set(hand) - set(CONMEBOL_DAYS))
    if bad:
        raise BuildError("conmebol_days: no %s -- the pieces are %s" % (", ".join(bad), ", ".join(CONMEBOL_DAYS)))
    out = {}
    for k, (n, after, before, ship) in (CONMEBOL_DAYS_REAL if conmebol_real(recipe) else CONMEBOL_DAYS).items():
        if k not in hand:
            out[k] = tuple(ship)
            continue
        try:
            days = tuple(int(d) for d in hand[k])
        except (TypeError, ValueError):
            raise BuildError("conmebol_days %s: days, not %r" % (k, hand[k]))
        if len(days) != n or list(days) != sorted(set(days)) or days[0] <= after or days[-1] >= before:
            raise BuildError("conmebol_days %s: %d day(s) in order between %d and %d (after its fill, before "
                             "the next round), not %s" % (k, n, after + 1, before - 1, list(days)))
        out[k] = days
    return out


def plan_conmebol_days(pl):
    """conmebol_days of a plan's recipe (its settings: RECIPE_SETTINGS)"""
    return conmebol_days(pl.get("settings") or {})


def modern_busy(recipe):
    """the days a club of a January-December league can play the modern CONMEBOL rounds: every
    conmebol_days piece's and the Recopa's (its first and last day, SAM_SUPER_DAYS)"""
    return tuple(sorted({d for v in conmebol_days(recipe).values() for d in v} | {SAM_SUPER_DAYS[0], SAM_SUPER_DAYS[-1]}))


def modern_clashes(pl, recipe):
    """notes: a modern CONMEBOL day under CAL_GAP from a day of a January-December league (days by
    hand let it come so close; Felix's Apertura final on 157 is a day from the June window too)"""
    names = {d: k for k, v in conmebol_days(recipe).items() for d in v}
    out = []
    for p in pl:
        for k, days in sorted((p.get("cal_days") or {}).items()):
            for d in days:
                near = sorted(m for m in names if abs(m - d) < CAL_GAP)
                for m in near:
                    out.append("%s: its %s day %d is %s from the modern CONMEBOL %s day %d" % (
                        p["name"], k, d, "the same day as" if m == d else "%d day(s)" % abs(m - d), names[m], m))
    return out


def window_clashes(pl):
    """notes: a day by hand of a January-December league inside a national teams' window (under
    CAL_GAP from its first to its last day). FL Testovi 25.11., the Liga FUTVE recipe's final on 157
    (window 153 156 159): Fast Forward took the calendar over 153..159, fl26swiss logged "the calendar
    jumped over day 157" and the final had no winner; the DLL's own report calls it a clash. Felix
    chose 157 with that window known (phase 4 had moved it to 167), so it stays a note, not a refusal."""
    out = []
    for p in pl:
        for k, days in sorted((p.get("cal_days") or {}).items()):
            for d in days:
                for lo, hi in cal_window_blocks():
                    if lo - CAL_GAP < d < hi + CAL_GAP:
                        out.append("%s: its %s day %d is in the national teams' window of days %d-%d -- the game "
                                   "may move the calendar over it (Fast Forward does), and that match is not "
                                   "played; a day %d or more from it is safe" % (p["name"], k, d, lo, hi, CAL_GAP))
    return out


def recipe_has_modern_conmebol(recipe):
    """whether the world builds the modern CONMEBOL competitions (PR #146): only when the user
    picks them -- the recipe's "conmebol": "modern" (Mod Studio: Cups > Continental >
    CONMEBOL), or a place only they have (modern_conmebol_places). Places in Libertadores,
    its legacy qualifying round and Sudamericana alone (3, 4 and 9) do not activate modern
    mode: such a world builds the classic competitions, the classic Copa Sudamericana
    included (mato 08.11.: #154 had retired it, a classic world keeps it)."""
    v = recipe.get("conmebol")
    if v not in (None, "", CONMEBOL_MODERN):
        raise BuildError('conmebol: %r -- "modern" or nothing' % (v,))
    return v == CONMEBOL_MODERN or bool(modern_conmebol_places(recipe))


def drop_modern_conmebol(recipe):
    """turn the modern CONMEBOL competitions off in the recipe (in place): its "conmebol", the
    places only they have, the association ranks (modern_conmebol_places) and their days go; Libertadores,
    qualifying and Copa Sudamericana places stay, as the classic competitions'. Returns how
    many places were taken out"""
    gone = len(modern_conmebol_places(recipe))
    recipe.pop("conmebol", None)
    recipe.pop("conmebol_associations", None)
    recipe.pop("conmebol_days", None)
    for L in recipe.get("leagues") or []:
        if L.get("europe"):
            L["europe"] = [e for e in L["europe"] if _comp_of(e) not in fl26world.CONMEBOL_STAGE_IDS]
    ge = recipe.get("game_europe") or {}
    for key in list(ge):
        ge[key] = [e for e in ge[key] or [] if _comp_of(e) not in fl26world.CONMEBOL_STAGE_IDS]
    return gone


def modern_libertadores_recipe(recipe, base):
    """Return the effective South-American access recipe.

    Vanilla mode leaves FL26's Libertadores untouched.
    Custom mode replaces all shipped South-American domestic access first,
    then uses only the places explicitly configured by the user. This prevents
    hidden vanilla Libertadores/qualifying berths from surviving beside the
    modern allocation.
    """
    out = dict(recipe)
    custom = recipe_has_modern_conmebol(recipe)
    out["_modern_libertadores_access"] = "custom" if custom else "vanilla"

    if custom:
        raw_game = recipe.get("game_europe") or {}
        game = {str(k): [list(e) for e in (v or [])]
                for k, v in raw_game.items()}
        available = {r for r, _n, _clubs, _shipped in game_europe_tops(base)}

        # Empty game_europe means: replace the game's shipped access with none.
        # Explicit user rows remain untouched.
        for rid, _lib, _libq in fl26world.SAM_GAME:
            if rid not in available:
                continue
            key = next((k for k in game if qualification_regulation_id(k) == rid), str(rid))
            game.setdefault(key, [])

        out["game_europe"] = game

    return out


def validate_modern_conmebol_access(leagues, game_access, association_access, stages, continental_places):
    """Require the complete modern package by GLOBAL totals, not country quotas."""
    counts = {
        3: 0,
        fl26world.LIB_F1: 0,
        fl26world.LIB_F2: 0,
        fl26world.LIB_F3: 0,
        9: 0,
        fl26world.SUD_FIRST: 0,
    }

    for p in leagues:
        for e in p.get("europe") or []:
            try:
                comp = int(e[1])
            except (TypeError, ValueError, IndexError):
                continue
            if comp == 3:
                counts[3] += 1

    # Shipped leagues / synthetic associations feed native Libertadores through
    # the normal access list.
    for row in list(game_access) + list(association_access):
        try:
            comp = int(row[2])
        except (TypeError, ValueError, IndexError):
            continue
        if comp == 3:
            counts[3] += 1

    # Every direct Sudamericana place (new league, shipped league or synthetic
    # association) is normalized into continental_places / ccup_plan input.
    for row in continental_places:
        try:
            comp = int(row[2])
        except (TypeError, ValueError, IndexError):
            continue
        if comp == 9:
            counts[9] += 1

    for row in stages:
        try:
            comp = int(row[2])
        except (TypeError, ValueError, IndexError):
            continue
        if comp in (fl26world.LIB_F1, fl26world.LIB_F2,
                    fl26world.LIB_F3, fl26world.SUD_FIRST):
            counts[comp] += 1

    expected = (
        (3, 26, "Libertadores groups"),
        (fl26world.LIB_F2, 13, "Libertadores Fase 2"),
        (fl26world.LIB_F1, 6, "Libertadores Fase 1"),
        (fl26world.LIB_F3, 0, "Libertadores Fase 3 direct"),
        (9, 12, "Copa Sudamericana groups"),
        (fl26world.SUD_FIRST, 32, "Copa Sudamericana Fase 1"),
    )
    bad = [(label, counts[comp], want)
           for comp, want, label in expected if counts[comp] != want]
    if bad:
        detail = "; ".join("%s %d/%d" % (label, got, want)
                           for label, got, want in bad)
        raise BuildError(
            "modern CONMEBOL setup is incomplete: %s. "
            "Once Libertadores or Sudamericana access is customized, the complete "
            "global allocation is required. Places may be distributed among South "
            "American sources however you want." % detail
        )

    return counts


def assoc_source(country):
    country = int(country)
    if not 0 < country <= ASSOC_COUNTRY_MASK:
        raise BuildError("CONMEBOL association: country id %d is outside 1..%d" %
                         (country, ASSOC_COUNTRY_MASK))
    return ASSOC_SOURCE | country


def association_club_capacity(base, country):
    """Number of playable real clubs Team.bin exposes for one Country.bin id.

    This is only a capability check. fl26swiss ranks the available association
    clubs dynamically at runtime; the recipe never contains team ids.
    """
    info = game_info(base)
    raw = pesdb.wesys_unpack(open(os.path.join(base, "Team.bin"), "rb").read())
    n = 0
    for o in range(0, len(raw), W.T_REC):
        r = raw[o:o + W.T_REC]
        tid = int.from_bytes(r[W.T_ID:W.T_ID + 4], "little")
        own = (int.from_bytes(r[T_COUNTRY:T_COUNTRY + 2], "little") >> 2) & 0x1ff
        if own != country or tid in info["national"]:
            continue
        name = (info["clubs"].get(tid) or ("", ""))[0]
        if not name or special_team(name) or info["squads"].get(tid, 0) < MIN_GAME_SQUAD:
            continue
        n += 1
    return n


def conmebol_association_places(recipe, base, leagues):
    """Normalize recipe-level CONMEBOL association access.

    Format stays the normal two-field place schema: {country: [[rank, target], ...]}.
    `target` may be Libertadores (3), Sudamericana groups (9), or one of the logical
    modern stage ids 16..19. If this world has that country's top league, its real
    regulation becomes the source; otherwise 0x8000|country is resolved dynamically
    by fl26swiss. A missing rank stays unresolved and never steals another association's berth.
    """
    raw = recipe.get("conmebol_associations") or {}
    if not raw:
        return [], [], [], [], {}
    if not isinstance(raw, dict):
        raise BuildError("conmebol_associations must be an object: country -> places")

    ids = country_ids(base)
    by_label = {str(n).strip().lower(): i for n, i in ids}
    conf = confederations(base)
    game_tops = game_top_division_countries(base)
    tops = {}
    for p in leagues:
        if p.get("above"):
            continue
        tops.setdefault(p.get("country"), []).append(p)

    access, ccup, staged, rows, normalized = [], [], [], [], {}
    allowed = {3, 9} | set(fl26world.CONMEBOL_STAGE_IDS)

    for key, places in sorted(raw.items(), key=lambda kv: str(kv[0]).lower()):
        if str(key).strip().isdigit():
            country = int(str(key).strip())
            name = next((n for n, i in ids if i == country), str(country))
        else:
            label = str(key).strip().lower()
            if label not in by_label:
                raise BuildError("CONMEBOL association %r is not a country in Country.bin" % (key,))
            country = by_label[label]
            name = next(n for n, i in ids if i == country)

        if conf.get(country) != 4:
            raise BuildError("CONMEBOL association %s (country %d) is not CONMEBOL" % (name, country))
        if not isinstance(places, (list, tuple)):
            raise BuildError("CONMEBOL association %s: places must be a list" % name)

        leagues_here = tops.get(country) or []
        if not leagues_here and country in game_tops:
            gr, gn = game_tops[country]
            raise BuildError("CONMEBOL association %s already has the game's top division %s (reg %d); "
                             "set that league's Own places instead" % (name, gn, gr))
        if len(leagues_here) > 1:
            raise BuildError("CONMEBOL association %s has more than one top division in this world (%s)" %
                             (name, ", ".join(p["name"] for p in leagues_here)))
        if leagues_here:
            source = leagues_here[0]["rid"]
            capacity = leagues_here[0]["clubs"]
            how = "league %s (reg %d)" % (leagues_here[0]["name"], source)
        else:
            source = assoc_source(country)
            capacity = association_club_capacity(base, country)
            how = "association clubs in Team.bin"

        seen, norm, unresolved = set(), [], 0
        for e in places:
            try:
                if len(e) != 2:
                    raise ValueError
                rank, comp = int(e[0]), int(e[1])
            except (TypeError, ValueError, IndexError):
                raise BuildError("CONMEBOL association %s: %r is not [rank, competition]" % (name, e))
            if not 1 <= rank <= FINAL_ASSOC_RANK:
                raise BuildError("CONMEBOL association %s: rank %d is outside 1..%d" %
                                 (name, rank, FINAL_ASSOC_RANK))
            if rank in seen:
                raise BuildError("CONMEBOL association %s: rank %d is listed twice" % (name, rank))
            if comp not in allowed:
                raise BuildError("CONMEBOL association %s: competition %d is not a modern Libertadores/Sudamericana target" %
                                 (name, comp))
            seen.add(rank)
            norm.append([rank, comp])
            unresolved += rank > capacity

            if comp == 3:
                access.append((source, rank, 3, 0))
            elif comp == 9:
                ccup.append((source, rank, 9, 0))
            else:
                staged.append((source, rank, comp, conmebol_stage(comp), 0))

        normalized[name] = norm
        rows.append({"name": name, "country": country, "source": source, "capacity": capacity,
                     "requested": len(norm), "max_rank": max(seen) if seen else 0,
                     "unresolved": unresolved, "how": how})

    return access, ccup, staged, rows, normalized


def game_europe(recipe, regrow, region_of_cid, base):
    """The recipe's game_europe.

    Logical modern-CONMEBOL targets are consumed before the normal access list:
      LIB_F1 / LIB_F2 -> custom qualifying phases
      LIB_F3          -> native Libertadores qualifying (competition target 4)
      SUD_FIRST       -> Sudamericana national first stage

    The function keeps the existing four-value return contract:
    (normal access, shipped regulations replaced, names, League-Builder cups).
    """
    ge = recipe.get("game_europe") or {}

    if not ge:
        return [], [], {}, []

    tops = game_place_leagues(base, regrow)
    ccups = {c: n for c, n, _code, _conf, _fill in fl26world.CCUPS}
    logical = set(fl26world.CONMEBOL_STAGE_IDS)

    places, replace, names, cc = [], [], {}, []
    given = {qualification_regulation_id(k) for k, rows in ge.items() if rows}
    for t, halves in game_season_totals(regrow).items():
        both = [h for h in halves if h in given]
        if t in given and both:
            raise BuildError(
                "European places: %s is given places as a whole season and %s as a tournament of "
                "its own -- one or the other" % (tops[t], ", ".join(tops.get(h) or text(
                    regrow[h][M.R_NAME:M.R_NAME + M.NAME_SLOT]) for h in both)))

    for key, europe in sorted(ge.items(), key=lambda kv: str(kv[0])):
        try:
            rid = int(key)
        except (TypeError, ValueError):
            raise BuildError("European places: %r is not a league of the game" % (key,))

        if rid not in tops or M.get_tier(regrow[rid]) != 1:
            raise BuildError(
                "European places: regulation %d is not a top division of the game" % rid
            )

        clubs = entries_of(base, M.reg_cid(regrow[rid]))
        cup = home_cup(
            regrow,
            region_of_cid,
            region_of_cid.get(M.reg_cid(regrow[rid]))
        )

        bad = europe_problems(clubs, europe or [], cup is not None)

        bad += [
            "competition %d is not one a league's place can lead to" % int(e[1])
            for e in europe or []
            if str(e[1]).isdigit()
            and int(e[1]) not in fl26world.UEFA_LINE
            and int(e[1]) not in ccups
            and int(e[1]) not in logical
        ]

        if bad:
            raise BuildError(
                "European places of %s: %s"
                % (tops[rid], "; ".join(bad))
            )

        source = access_reg(rid, regrow, region_of_cid)
        normal = []
        access_touched = False

        for pos, comp in europe or []:
            pos, comp = int(pos), int(comp)

            if comp == fl26world.SUD_FIRST:
                # Kept only in game_stage_places().
                continue

            if comp in (fl26world.LIB_F1, fl26world.LIB_F2):
                # These replace the shipped continental allocation but do not
                # enter native Libertadores qualifying directly.
                access_touched = True
                continue

            if comp == fl26world.LIB_F3:
                access_touched = True
                normal.append((pos, 4))
                continue

            if comp in ccups:
                cc.append((rid, pos, comp, 0))
                continue

            access_touched = True
            normal.append((pos, comp))

        if access_touched:
            replace.append(source)
            names[str(source)] = tops[rid]

            places += [
                (cup, 0, comp, source)
                if pos == CUP_WINNER
                else (source, pos, comp, 0)
                for pos, comp in normal
            ]

    return places, replace, names, cc


def uefa_seed(recipe, out, regrow, region_of_cid):
    """the recipe's uefa_seed as (regulation the access list names, position, competition)"""
    rid = {p["name"]: p["rid"] for p in out}
    seed = []
    for e in recipe.get("uefa_seed") or []:
        try:
            lg, pos, comp = str(e[0]), int(e[1]), int(e[2])
        except (TypeError, ValueError, IndexError):
            continue
        if lg.startswith("g") and lg[1:].isdigit() and int(lg[1:]) in regrow:
            seed.append([access_reg(int(lg[1:]), regrow, region_of_cid), pos, comp])
        elif lg in rid:
            seed.append([rid[lg], pos, comp])
    return seed


def assoc_rank(leagues, base, alias=None):
    """{regulation: rank in UEFA's association ranking (uefakey.DEFAULT_ORDER)} of the new leagues
    with European places and of the access list's leagues of the game, for place_rank (B250).
    Keys are strings, as the plan's JSON keeps them."""
    import mkflags
    import uefakey
    cty = mkflags.countries(mkflags.table("Country", [base]))
    rank = {r: uefakey.default_rank(c) for r, c in fl26world.ACCESS_COUNTRY.items()}
    for r, f in (alias or {}).items():                  # request #5: FL 2027's Belgium is 115
        rank[int(f)] = rank.get(int(r), fl26world.UNRANKED)
    for p in leagues:
        if p.get("europe") and p.get("rid"):
            rank[p["rid"]] = uefakey.default_rank(mkflags.title((cty.get(p.get("country")) or ("", None))[0] or ""))
    return {str(r): n for r, n in rank.items()}


def uefa_access_sources(recipe, leagues, regrow, regions):
    """Map ranking source keys to the same access regulations used by game_europe."""
    ids = {str(L["name"]): L["rid"] for L in leagues}
    for field in ("uefa_rank", "uefa_off", "uefa_suppressed", "uefa_replaced"):
        for key in recipe.get(field) or []:
            if isinstance(key, str) and key.startswith("g") and key[1:].isdecimal():
                rid = int(key[1:])
                if rid in regrow:
                    ids[key] = access_reg(rid, regrow, regions)
    result = {}
    if "uefa_suppressed" in recipe or "uefa_replaced" in recipe:
        result["uefa_sources"] = {k: ids[k] for k in (recipe.get("uefa_rank") or []) if k in ids}
        for field in ("uefa_suppressed", "uefa_replaced"):
            result[field] = sorted({ids[k] for k in recipe.get(field) or [] if k in ids})
    return result


def uefa_access_options(pl):
    return {"suppress": pl.get("uefa_suppressed") or (), "replace_uefa": pl.get("uefa_replaced") or ()}


def place_rank(pl):
    """the association ranks uefa_places hands the qualifying places out by, or None: a recipe
    with a UEFA ranking of its own (uefa_seed) keeps its order. A world without one put its new
    leagues' places first, and a world of many (the Europack: 31 in the Champions League's
    qualifying) left the Greek champion and Portugal's second out of Europe (B250)"""
    if pl.get("uefa_seed") or not pl.get("assoc_rank"):
        return None
    try:
        return {int(r): int(n) for r, n in pl["assoc_rank"].items()}
    except (AttributeError, TypeError, ValueError):
        return None


def all_places(pl):
    """the world's European places, the new leagues' and game_europe's, as uefa_places takes them:
    in uefa_seed's order where the plan has one (a place's league: its regulation, or for a cup
    winner's place the league in alt), the rest after it as they come"""
    places = (own_places(pl) + [tuple(e) for e in pl.get("game_europe") or []]
              + [tuple(e) for e in pl.get("association_access") or []])
    order = {tuple(s): k for k, s in enumerate(pl.get("uefa_seed") or [])}
    if not order:
        return places
    key = lambda e: order.get((e[0] if e[1] else e[3], e[1], e[2]), len(order))
    return sorted(places, key=key)


def game_europe_tops(base):
    """[(reg id, name, clubs, [[position, competition], ...] shipped)] of the game's top
    divisions, for the European places dialog"""
    comp, regs = M.load(base, "Competition.bin"), M.load(base, "CompetitionRegulation.bin")
    regrow = {u16(regs, i * M.REG + M.R_ID): regs[i * M.REG:(i + 1) * M.REG]
              for i in range(len(regs) // M.REG)}
    region_of_cid = {M.comp_cid(comp, i * M.COMP): M.dec_region(comp[i * M.COMP + M.REGION_OFF])
                     for i in range(len(comp) // M.COMP)}
    out = []
    totals = game_season_totals(regrow)
    first = {h[0]: t for t, h in totals.items()}
    for r, c, n, _t in game_leagues(base):
        if M.get_tier(regrow[r]) != 1:
            continue
        a = access_reg(r, regrow, region_of_cid)
        out.append((r, n, entries_of(base, c),
                    sorted([e[1], e[2]] for e in fl26world.shipped_access(access_alias(regrow)) if e[0] == a)))
        if r in first:
            # the whole season, after its first tournament (game_season_totals)
            t = first[r]
            out.append((t, text(regrow[t][M.R_NAME:M.R_NAME + M.NAME_SLOT]), entries_of(base, c),
                        sorted([e[1], e[2]] for e in fl26world.shipped_access(access_alias(regrow)) if e[0] == t)))
    return out


def game_top_division_countries(base):
    """{Country.bin id: (regulation, league name)} for the game's playable top divisions.

    Used by Mod Studio's CONMEBOL association editor: an association that already has a
    playable top division must be configured through that league, not through the synthetic
    0x8000|country source.
    """
    regs = M.load(base, "CompetitionRegulation.bin")
    regrow = {u16(regs, i * M.REG + M.R_ID): regs[i * M.REG:(i + 1) * M.REG]
              for i in range(len(regs) // M.REG)}
    raw = pesdb.wesys_unpack(open(os.path.join(base, "Team.bin"), "rb").read())
    country = {}
    for o in range(0, len(raw), W.T_REC):
        r = raw[o:o + W.T_REC]
        tid = int.from_bytes(r[W.T_ID:W.T_ID + 4], "little")
        country[tid] = (int.from_bytes(r[T_COUNTRY:T_COUNTRY + 2], "little") >> 2) & 0x1ff
    out = {}
    for rid, _cid, name, teams in game_leagues(base):
        if rid not in regrow or M.get_tier(regrow[rid]) != 1:
            continue
        seen = {}
        for tid in teams:
            c = country.get(tid, 0)
            if c:
                seen[c] = seen.get(c, 0) + 1
        if seen:
            c = max(seen, key=seen.get)
            out[c] = (rid, name)
    return out


ENGLISH = 4                # the regulation's English name (the first is Korean on national-team rows)


def game_competitions(base):
    """[(competition id, name, [regulation ids])] of the game's competitions that are not
    leagues (cups, super cups, continental and national-team ones), by id"""
    regs = M.load(base, "CompetitionRegulation.bin")
    leagues = {c for _r, c, _n, _t in game_leagues(base)}
    out = {}
    for i in range(len(regs) // M.REG):
        g = regs[i * M.REG:(i + 1) * M.REG]
        c = M.reg_cid(g)
        if c in leagues or g[M.R_TYPE] in (4, fl26world.SPLIT_TOTAL):
            continue
        name = text(g[M.R_NAME + ENGLISH * M.NAME_SLOT:M.R_NAME + (ENGLISH + 1) * M.NAME_SLOT])             or text(g[M.R_NAME:M.R_NAME + M.NAME_SLOT])
        if name:
            out.setdefault(c, [name, []])[1].append(u16(g, M.R_ID))
    return [(c, n, r) for c, (n, r) in sorted(out.items())]


def competition_ids(db, base=None):
    """[(competition id, [regulation ids], name, kind, new)] of every competition in the tables at
    <db> (a built world's, or the game's), by id: the ids modules, Sider maps and scoreboards ask
    for, on one page instead of in the files (the poll, LumpierTheGunner and Bon Kirk 11.10.).
    kind is "league" or "cup"; new = not in the tables at <base> (the world made it)."""
    regs = M.load(db, "CompetitionRegulation.bin")
    old = None
    if base and os.path.abspath(base) != os.path.abspath(db):
        try:
            b = M.load(base, "CompetitionRegulation.bin")
            old = {M.reg_cid(b, i * M.REG) for i in range(len(b) // M.REG)}
        except (OSError, ValueError):
            old = None
    out = {}
    for i in range(len(regs) // M.REG):
        g = regs[i * M.REG:(i + 1) * M.REG]
        c, rid = M.reg_cid(g), u16(g, M.R_ID)
        if rid >= 1024:                           # a group or phase row of a competition
            continue
        name = text(g[M.R_NAME + ENGLISH * M.NAME_SLOT:M.R_NAME + (ENGLISH + 1) * M.NAME_SLOT])             or text(g[M.R_NAME:M.R_NAME + M.NAME_SLOT])
        e = out.setdefault(c, [name, [], "cup", old is not None and c not in old])
        e[1].append(rid)
        if g[M.R_TYPE] in (4, fl26world.SPLIT_TOTAL):
            e[2] = "league"
        if not e[0]:
            e[0] = name
    return [(c, sorted(r), n, k, new) for c, (n, r, k, new) in sorted(out.items())]


def competition_problems(edits, base):
    """what is wrong with the recipe's edits.competitions"""
    want = edits.get("competitions") or {}
    if not want:
        return []
    have = {c: n for c, n, _r in game_competitions(base)}
    out = []
    for k, v in want.items():
        if not str(k).isdigit() or int(k) not in have:
            out.append("%s is not a competition of the game (a league is renamed with the leagues)" % (k,))
        elif not (v.get("name") or "").strip() and not v.get("logo"):
            out.append("%s: no new name and no logo" % have[int(k)])
    return out


def rename_competitions(pl, db, log=print):
    """edits.competitions into the world's regulation table: every regulation of a renamed
    competition, once the cups that copy regulations (europe, continental) are built"""
    want = {int(k): v["name"].strip() for k, v in ((pl.get("edits") or {}).get("competitions") or {}).items()
            if (v.get("name") or "").strip()}
    if not want:
        return
    path = os.path.join(db, "CompetitionRegulation.bin")
    regs = M.load(db, "CompetitionRegulation.bin")
    n = 0
    for i in range(len(regs) // M.REG):
        o = i * M.REG
        name = want.get(M.reg_cid(regs, o))
        if name:
            rename_reg(regs, o, name)
            n += 1
    open(path, "wb").write(pesdb.wesys_pack(bytes(regs)))
    log("  renamed %d of the game's competitions (%d regulations)" % (len(want), n))


def game_cups(recipe, regrow, region_of_cid, base, out):
    """the recipe's game_cups for top divisions of the game: (league cups, the same fl26swiss
    cups league_cup() gives a new country; super cups where the region has none, built as a new
    country's by game_super_cups())"""
    res, supers, seen = [], [], set()
    tops = {r for r, _c, _n, _t in game_leagues(base)} if recipe.get("game_cups") else set()
    moved_regions = {GAME_SEASONS[n][0] for n in recipe.get("game_seasons") or [] if n in GAME_SEASONS}
    for c in recipe.get("game_cups") or []:
        try:
            rid = int(c.get("league"))
        except (TypeError, ValueError):
            raise BuildError("game cups: %r is not a league of the game" % (c.get("league"),))
        g = regrow.get(rid)
        if g is None or rid not in tops or M.get_tier(g) != 1:
            raise BuildError("game cups: regulation %d is not a top division of the game" % rid)
        if rid in seen:
            raise BuildError("game cups: league %d is listed twice" % rid)
        seen.add(rid)
        league = text(g[M.R_NAME:M.R_NAME + M.NAME_SLOT])
        region = region_of_cid[M.reg_cid(g)]
        # the league's own confederation: with none, the cup kept the CONMEBOL of the row it is
        # copied from (MiMo 03.10.), and an English league cup sat with South America's cups
        conf = comp_conf(base, M.reg_cid(g))
        if c.get("league_cup", True):
            tiers, q = [], rid
            while q and len(tiers) < 4:
                mine = next((p for p in out if p["rid"] == q), None)
                n = mine["clubs"] if mine else entries_of(base, M.reg_cid(regrow[q]))
                tiers.append((q, n))
                below = u16(regrow[q], M.R_BELOW) if q in regrow else 0
                q = (below if below in regrow else 0) or (below_of(out, q) or {}).get("rid")
            moved = {GAME_SEASONS[n][0] for n in recipe.get("game_seasons") or [] if n in GAME_SEASONS}
            field, opts = league_ko_cup(tiers, region in CALENDAR_REGIONS and region not in moved)
            if field is None:
                raise BuildError("game cups: %s has %d clubs, a league cup needs %d"
                                 % (league, sum(t[1] for t in tiers[:2]), LEAGUE_KO_SIZES[0]))
            res.append({"name": (c.get("name") or "").strip() or league + " League Cup",
                        "code": "FL_G%03d_LCUP" % rid, "kind": "league", "logo": c.get("logo") or None,
                        "country": None, "conf": conf, "region": region, "groups": 0, "entry": field,
                        "opts": opts})
        if c.get("super_cup"):
            if home_supercup(regrow, region_of_cid, region):
                raise BuildError("game cups: %s already has a super cup in the game" % league)
            # the game's own super cup shape, as a new league's (national_cups: a copy of
            # SUPER_CUP_LIKE, two clubs) -- not a fl26swiss knockout on the FA Cup's row: the game
            # fills a format-2 cup of a region from its leagues, so the Supercopa de Chile and Rei
            # came out a 16- and 26-club bracket, drawn in July from the table of a February-
            # December league still running and never played right (Vicentico 13.10.)
            # league, cup, region and conf go to the world file's gsuper line (gsuper_lines): in a
            # February-December country the season the game builds at New Year takes only the
            # shipped cups, so fl26joindll adds ours to it (with its confederation), and
            # fl26swiss fills it with the champion and the cup winner of the season just ended
            # -- what a new league's scup= gives its own super cup. Without them the Supercopa
            # de Chile and Rei were dated in January but never entered a season (Vicentico 13.10.)
            supers.append({"name": (c.get("super_name") or "").strip() or league + " Super Cup",
                           "code": "FL_G%03d_SCUP" % rid, "logo": c.get("super_logo") or None,
                           "league": rid, "league_cid": M.reg_cid(g), "region": region,
                           "cup": home_cup(regrow, region_of_cid, region) or 0, "conf": conf or 0,
                           "calendar": region in CALENDAR_REGIONS and region not in moved_regions})
    return res, supers


def calendar_phase_counts(n, cup_rounds, gf_legs, supercup):
    """Required date counts for every phase scheduled by cal_layout."""
    r = rounds_of(n)
    want = {"apertura": r, "clausura": r, "groups_apertura": 6, "final_apertura": 1,
            "groups_clausura": 6, "final_clausura": 1}
    if gf_legs:
        want["grand_final"] = gf_legs
    if cup_rounds:
        want["cup"] = cup_rounds
    if supercup:
        want["supercup"] = 1
    return want


def cal_layout(name, n, cup_rounds, gf_legs, supercup, modern, manual=None):
    """the days of a January-December Apertura/Clausura league of n clubs: {key: [day, ...]} for
    CAL_KEYS (cup and supercup only when it has them, grand_final with gf_legs > 0). A key of `manual`
    ("calendar_days") is taken as it is -- the right number of days, in order, within the year --
    and the others are laid around it: Saturdays first, then Wednesdays, CAL_GAP from the game's
    busy days (CAL_WINDOWS, CAL_LIBERTADORES, CAL_CLUB_WORLD_CUP and the days of `modern`, the modern
    CONMEBOL rounds' -- modern_busy; True: CAL_MODERN_CONMEBOL)
    and CAL_SPACE from each other. BuildError when a piece does not fit: fewer clubs, or its days by
    hand."""
    manual = manual or {}
    want = calendar_phase_counts(n, cup_rounds, gf_legs, supercup)
    bad = sorted(set(manual) - set(want))
    if bad:
        raise BuildError("%s: no calendar_days %s -- this league has %s" % (name, ", ".join(bad), ", ".join(want)))
    if modern is True:
        modern = CAL_MODERN_CONMEBOL
    # the transfer deadline too (f1[0]): only the super cup is laid that early
    busy = (set(CAL_WINDOWS) | set(CAL_LIBERTADORES) | set(CAL_CLUB_WORLD_CUP) | set(modern or ())
            | {TRANSFER_DEADLINE_DAY})
    out, own = {}, set()
    for k, v in manual.items():
        try:
            days = [int(d) for d in v]
        except (TypeError, ValueError):
            raise BuildError("%s: calendar_days %s are days of the year (0 = 1 January)" % (name, k))
        if len(days) != want[k] or days != sorted(set(days)) or not all(1 <= d <= 363 for d in days):
            raise BuildError("%s: calendar_days %s are %d different days of the year in order, 1 to 363, not %s"
                             % (name, k, want[k], v))
        out[k] = days
        own |= set(days)

    def free(d):
        return (all(abs(d - b) >= CAL_GAP for b in busy) and all(abs(d - o) >= CAL_SPACE for o in own))

    def lay(k, lo, hi, weekdays=(CAL_SAT, CAL_WED)):
        """want[k] days in [lo, hi]: Saturdays first, then Wednesdays, then any day (a league's
        rounds); weekdays () -- a play-off, a final -- the first free days in order"""
        if k in out:
            return out[k]
        got = []
        for wd in list(weekdays) + [None]:
            for d in range(lo, hi + 1):
                if len(got) == want[k]:
                    break
                if (wd is None or d % 7 == wd) and d not in got and free(d) and all(abs(d - g) >= CAL_SPACE for g in got):
                    got.append(d)
            if len(got) == want[k]:
                break
        if len(got) < want[k]:
            raise BuildError("%s: no room for %d %s day(s) between day %d and %d of a January-December season -- "
                             "fewer clubs, or calendar_days %s by hand" % (name, want[k], k.replace("_", " "), lo, hi, k))
        got.sort()
        out[k] = got
        own.update(got)
        return got

    if "supercup" in want:
        lay("supercup", CAL_SPANS["supercup"][0], CAL_SPANS["supercup"][0] + 6, ())
    ap = lay("apertura", *CAL_SPANS["apertura"])
    ga = lay("groups_apertura", ap[-1] + CAL_SPACE, CAL_SPANS["clausura"][0] - 10, ())
    lay("final_apertura", ga[-1] + CAL_SPACE, CAL_SPANS["clausura"][0] - CAL_SPACE, ())
    cl = lay("clausura", max(CAL_SPANS["clausura"][0], out["final_apertura"][-1] + CAL_SPACE), CAL_SPANS["clausura"][1])
    gc = lay("groups_clausura", cl[-1] + CAL_SPACE, CAL_SPANS["end"] - 2 * CAL_SPACE, ())
    fc = lay("final_clausura", gc[-1] + CAL_SPACE, CAL_SPANS["end"] - CAL_SPACE, ())
    if "grand_final" in want:
        lay("grand_final", fc[-1] + CAL_SPACE, CAL_SPANS["end"], ())
    if "cup" in want and "cup" not in out:
        # the rounds spread over the year, around the league: round i from day lo + i * step, its
        # first free Wednesday within a week, else its first free day
        lo, hi = CAL_SPANS["cup"]
        step, got = (hi - lo) // want["cup"], []
        for i in range(want["cup"]):
            a = max(lo + i * step, got[-1] + CAL_SPACE if got else lo)
            d = (next((x for x in range(a, min(a + 7, CAL_SPANS["end"]) + 1) if x % 7 == CAL_WED and free(x)), None)
                 or next((x for x in range(a, CAL_SPANS["end"] + 1) if free(x)), None))
            if d is None:
                raise BuildError("%s: no room for the cup's round %d after day %d -- calendar_days cup by hand"
                                 % (name, i + 1, a))
            got.append(d)
            own.add(d)
        out["cup"] = got
    order = [out[k] for k in ("apertura", "groups_apertura", "final_apertura", "clausura", "groups_clausura",
                              "final_clausura", "grand_final") if k in out]
    flat = [d for v in order for d in v]
    if flat != sorted(flat):
        raise BuildError("%s: the calendar's pieces are out of order (Apertura, its play-off and final, then the "
                         "Clausura's and the grand final) -- check calendar_days" % name)
    return out


def rounds_of(clubs):
    """a single round robin's rounds"""
    return clubs if clubs % 2 else clubs - 1


def clubs_min(L):
    """the fewest clubs a league of the recipe may have: CLUBS_MIN, or CLUBS_MIN_ZONE for a zone of a regional pyramid"""
    return CLUBS_MIN_ZONE if (L or {}).get("mover") == "regional" else CLUBS_MIN


def max_legs(clubs, lo=None):
    """how many times `clubs` clubs can meet in a league (ROUNDS_MAX); 0 past CLUBS_MAX"""
    if not (CLUBS_MIN if lo is None else lo) <= clubs <= CLUBS_MAX:
        return 0
    return min(LEGS_MAX, ROUNDS_MAX // rounds_of(clubs))


def league_days(rid, rounds):
    """the days of the year a league of ours on regulation `rid` plays its `rounds` on, as
    datecave and fl26swiss's league_dates make them; [] when that is not the big-league calendar
    (no shift for the id, or more rounds than it has: the Championship's is borrowed)"""
    s, have = DATE_SHIFT.get(rid), len(BIG_LEAGUE_DAYS)
    if s is None or not 2 <= rounds <= have:
        return []
    days = [(d + s) % 365 for d in BIG_LEAGUE_DAYS]
    return [days[(i * (have - 1) * 2 + (rounds - 1)) // (2 * (rounds - 1))] for i in range(rounds)]


def season_ord(day):
    """a day of the year as a place in the season, which turns in July (SEASON_TURN)"""
    return day - SEASON_TURN if day >= SEASON_TURN else day + 365 - SEASON_TURN


def season_day(o):
    d = o + SEASON_TURN
    return d - 365 if d > 365 else d


def group_legs_of(s):
    """each group's legs of split s: its group_legs, one number for all or one a group"""
    gl = s.get("group_legs", 1)
    return list(gl) if isinstance(gl, list) else [gl] * len(s["groups"])


def group_rounds(s):
    """the rounds after split s's split: its longest group's"""
    return max(l * rounds_of(g) for g, l in zip(s["groups"], group_legs_of(s)))


def split_days(n1, n2):
    """the days fl26swiss gives a split's rounds (split_dates): the regular phase's n1 and the
    group's n2"""
    t = n1 + n2
    line = SPLIT_LINE[SPLIT_SKIP:] if t <= len(SPLIT_LINE) - SPLIT_SKIP else SPLIT_LONG
    if t > len(line):
        raise BuildError("a split of %d rounds: %d dates at most" % (t, len(line)))
    last = len(line) - 1
    at = lambda i: line[(i * last * 2 + (t - 1)) // (2 * (t - 1))]
    return [at(i) for i in range(n1)], [at(i) for i in range(n1, t)]


def playoff_style(name, ap, po):
    """the recipe's "apertura" past "playoff" -- its format, names and logos -- for the plan: {}
    for a knockout with the default names and pictures, so a world built without them is the same.
    BuildError on a format the builder has not, a group play-off of other than 8 clubs, or a name
    or logo key it does not know"""
    fmt = str(ap.get("playoff_format") or PLAYOFF_FORMATS[0]).strip().lower()
    if fmt not in PLAYOFF_FORMATS:
        raise BuildError("%s: the playoff_format is %s, not %r" % (name, " or ".join(PLAYOFF_FORMATS), fmt))
    if fmt == "groups" and po != PLAYOFF_SIZES[0]:
        raise BuildError("%s: a playoff of groups is two groups of four -- playoff %d, not %d"
                         % (name, PLAYOFF_SIZES[0], po))
    out = {"format": fmt} if fmt != PLAYOFF_FORMATS[0] else {}
    gf = ap.get("grand_final") or False
    if gf is True:
        gf = "two_legs"
    if gf:
        if gf not in GRAND_FINAL_LEGS:
            raise BuildError("%s: the grand_final is true, \"two_legs\" or \"single\", not %r" % (name, gf))
        if fmt != "groups":
            raise BuildError("%s: a grand_final is between the finals of a playoff of groups -- playoff_format "
                             "\"groups\"" % name)
        out["grand_final"] = gf
    for key in ("names", "logos"):
        v = ap.get(key) or {}
        if not isinstance(v, dict):
            raise BuildError("%s: the playoff %s are {%s: ...}" % (name, key, ", ".join(PLAYOFF_NAME_KEYS)))
        bad = sorted(set(v) - set(PLAYOFF_NAME_KEYS))
        if bad:
            raise BuildError("%s: no playoff %s %s -- they are %s" % (name, key, ", ".join(bad),
                                                                      ", ".join(PLAYOFF_NAME_KEYS)))
        v = {k: str(x).strip() for k, x in v.items() if x and str(x).strip()}
        if v:
            out[key] = v
    return out


def playoff_days(after, busy, count=7, calendar=False):
    """`count` days after day `after`, in season order: none the day before, of or after a busy
    day, three days apart, the first three days after `after` (the fill window). calendar: of a
    February-December season, in the year's own order and no later than CAL_PROMO_END"""
    to, back, end = ((lambda d: d), (lambda o: o), CAL_PROMO_END) if calendar else (season_ord, season_day, 364)
    b = {to(d) for d in busy}
    out, o = [], to(after) + 3
    while len(out) < count:
        if o > end:
            raise BuildError("no free days for a playoff after day %d" % after)
        if not any(abs(o - x) <= 1 for x in b) and (not out or o - out[-1] >= 3):
            out.append(o)
        o += 1
    return [back(o) for o in out]


def playoff_cups(p):
    """the Apertura and Clausura playoffs of league p: the first `playoff` clubs of each phase,
    the strongest v the weakest, filled the day after the phase's last round and played on
    free days after it. The entries name the league until build() has the phase ids (mksplit)."""
    k = p["apertura"]["playoff"]
    if not k:
        return []
    cal = p.get("cal_days")                  # a January-December league: its days laid already (cal_layout)
    n = p["apertura"].get("legs", 1) * rounds_of(p["clubs"])
    ap, cl = (cal["apertura"], cal["clausura"]) if cal else split_days(n, n)
    busy = (ap + cl + (CCUP_DAYS if p.get("europe") else [])
            + (list(p["league_cup"].get("days") or LEAGUE_KO_DAYS) if p.get("league_cup") else [])
            + (list(p["trophy"].get("days") or TROPHY_DAYS) if p.get("trophy") else []))
    groups = p["apertura"].get("format") == "groups"
    names, logos = p["apertura"].get("names") or {}, p["apertura"].get("logos") or {}
    out = []
    for part, (days_of, tag) in enumerate(((ap, "Apertura"), (cl, "Clausura"))):
        key = tag.lower()
        days = cal["groups_" + key] + cal["final_" + key] if cal else playoff_days(days_of[-1], busy)
        busy = busy + days
        order = ([pos for i in range(k // 2) for pos in (i + 1, k - i)] if not groups
                 else list(PLAYOFF_GROUP_ORDER))
        cup = {"name": names.get("playoff_" + key) or split_playoff_name(p["name"], tag),
               "code": "FL_%03d_%sPO" % (p["rid"], tag[0]),
               "kind": "playoff", "logo": logos.get("playoff_" + key) or p["apertura"].get("logo") or p.get("logo"),
               "country": p["country"], "region": p["region"], "groups": 0,
               "league": p["rid"], "phase": part, "entry": [(p["rid"], pos) for pos in order],
               "opts": {"fill": days_of[-1] + 1 if cal else season_day(season_ord(days_of[-1]) + 1),
                        "national": 1, "days": days}}
        if groups:
            # the same seven days: six group matchdays, then the final, a competition of its own
            # (playoff_finals) that the group winners play once
            cup["groups"] = len(order) // 4
            cup["knockout"] = {"clubs": 2, "like": PLAYOFF_FINAL_SHAPE}
            cup["opts"].update(days=days[-1:], gdays=days[:-1], adv=1, kolike=PLAYOFF_FINAL_DATES)
            cup["final"] = {"name": names.get("final_" + key) or split_playoff_name(p["name"], tag, "Final"),
                            "code": "FL_%03d_%sFI" % (p["rid"], tag[0]), "logo": logos.get("final_" + key)}
        out.append(cup)
    gf = p["apertura"].get("grand_final")
    if gf:
        # after the Clausura's final; fl26swiss.dll fills it once both finals are over (fill 0: every
        # day), with their winners (src=, the play-offs' knockouts by code), or gives the title to the
        # club that won both
        n = GRAND_FINAL_LEGS[gf]
        days = cal["grand_final"] if cal else playoff_days(out[1]["opts"]["days"][-1], busy, n)
        out.append({"name": names.get("grand_final") or split_playoff_name(p["name"], "Grand", "Final"),
                    "code": "FL_%03d_GFI" % p["rid"], "kind": "grand_final", "logo": logos.get("grand_final"),
                    "country": p["country"], "region": p["region"], "groups": 0, "league": p["rid"],
                    "phases": [0, 1], "entry": [(p["rid"], 1), (p["rid"], 1)], "title": p["name"], "legs": n,
                    "knockout": {"like": PLAYOFF_FINAL_SHAPE}, "case": True,
                    "opts": {"fill": 0, "national": 1, "days": days, "kolike": PLAYOFF_FINAL_DATES,
                             "src": [c["code"] for c in out]}})
    return out


def preseason_cup(c, k, by_name):
    """a pre-season cup of the recipe's preseason_cups: its invited clubs, as references until
    build() knows the new clubs' ids, and its host -- the league of its first new club"""
    name = str(c.get("name") or "").strip() or "Pre-season Cup %d" % (k + 1)
    refs, host = [], None
    for x in c.get("clubs") or []:
        s = str(x).strip()
        if s.isdigit():
            refs.append(int(s))
            continue
        lg, _sl, i = s.rpartition("/")
        p = by_name.get(lg.strip().lower())
        if p is None or not i.isdigit() or int(i) >= p["clubs"]:
            raise BuildError("%s: no club %r (a league of the recipe and its club, from 0, or a "
                             "club id of the game)" % (name, s))
        refs.append((p["rid"], int(i)))
        host = host or p
    if len(refs) not in (4, 8):
        raise BuildError("%s: %d clubs -- a pre-season cup has 4 or 8" % (name, len(refs)))
    if len(set(refs)) != len(refs):
        raise BuildError("%s: a club is invited twice" % name)
    if host is None:
        raise BuildError("%s: at least one club from a league of the recipe (the host)" % name)
    return {"name": name, "code": "FL_PRE%d" % (k + 1), "kind": "preseason", "logo": c.get("logo") or None,
            "country": host["country"], "region": host["region"], "groups": 0,
            "entry": [(host["rid"], pos) for pos in range(1, len(refs) + 1)], "refs": refs,
            "opts": {"fill": PRESEASON_FILL, "national": 1, "days": PRESEASON_DAYS}}


EUROPE_FIRST = (("ucl", "Champions League"), ("uel", "Europa League"), ("uecl", "Conference League"),
                ("afc", "AFC Champions League"))
FIRST_MAX = 36
# the AFC Champions League's (mato 05.11.): fl26swiss puts the list in the places of the game's pool
# clubs, up to CONT_MAX of its own (fl26swiss.c)
FIRST_MAX_AFC = 32


def first_max(key):
    """how many clubs the first-season list of competition key takes"""
    return FIRST_MAX_AFC if key == "afc" else FIRST_MAX


def europe_first(recipe, by_name):
    """the recipe's europe_first as [[club, ...] for the Champions, Europa and Conference League and
    the AFC Champions League], a club a team id of the game or (league id, place) until build()
    knows the new clubs' ids"""
    got = recipe.get("europe_first") or {}
    out, seen = [], {}
    for key, title in EUROPE_FIRST:
        refs = []
        for x in got.get(key) or []:
            s = str(x).strip()
            if s.isdigit():
                ref = int(s)
            else:
                lg, _sl, i = s.rpartition("/")
                p = by_name.get(lg.strip().lower())
                if p is None or not i.strip().isdigit() or int(i) >= p["clubs"]:
                    raise BuildError("First-season European clubs, %s: no club %r (a league of the recipe "
                                     "and its club, from 0, or a club id of the game)" % (title, s))
                ref = (p["rid"], int(i))
            if ref in seen:
                raise BuildError("First-season European clubs: %r is in the %s and the %s" % (s, seen[ref], title))
            seen[ref] = title
            refs.append(ref)
        if len(refs) > first_max(key):
            raise BuildError("First-season European clubs, %s: %d clubs -- it takes %d"
                             % (title, len(refs), first_max(key)))
        out.append(refs)
    return out


def first_lines(pl):
    """world file lines `first <0|1|2|3> <team id> ...` from the plan's europe_first (3 the AFC
    Champions League), the new clubs' ids known now (build() handed them out)"""
    teams = {p["rid"]: p.get("teams") or [] for p in pl["leagues"]}
    out = []
    for c, refs in enumerate(pl.get("europe_first") or []):
        ids = []
        for ref in refs:
            if isinstance(ref, (list, tuple)):
                rid, k = ref
                if k < len(teams.get(rid, [])):
                    ids.append(teams[rid][k])
            else:
                ids.append(int(ref))
        if ids:
            out.append("first %d %s" % (c, " ".join(str(t) for t in ids)))
    return out


def caf_super_cup(recipe):
    """the CAF Super Cup: a knockout of two whose entries are the winners of the CAF Champions
    League and the Confederation Cup -- ("ko", number) until continental() has their ids"""
    return {"number": 0, "name": "CAF Super Cup", "code": "FL_CAFSC", "conf": 5, "groups": 0,
            "kind": "super", "logo": recipe.get("caf_super_cup_logo") or None,
            "entry": [("ko", CAF_CL), ("ko", CAF_CC)],
            "opts": {"fill": PRESEASON_FILL, "national": 1, "days": CAF_SUPER_DAYS}}


def samerica_super_cup(recipe):
    """The Recopa Sudamericana: previous Libertadores winner v previous Sudamericana winner.

    The Libertadores is native (regulation 10); Sudamericana is one of our cups and is resolved
    by continental() after its knockout id is known.  number=-1 is deliberately outside
    fl26world.CCUPS so it cannot collide with the Sudamericana/CAF lookups.
    """
    opts = {"fill": SAM_SUPER_FILL, "national": 1, "days": list(SAM_SUPER_DAYS), "cal": 1}
    first = recipe.get("samerica_super_cup_first")
    if first:
        if (not isinstance(first, (list, tuple)) or len(first) != 2
                or not all(str(t).isdigit() and 0 < int(t) < 65536 for t in first)):
            raise BuildError("samerica_super_cup_first: %r -- two team ids of the game" % (first,))
        if int(first[0]) == int(first[1]):
            raise BuildError("samerica_super_cup_first: the two clubs must be different")
        opts["first"] = [int(first[0]), int(first[1])]
    return {"number": -1, "name": "Recopa Sudamericana", "code": "FL_SAMRC", "conf": 4, "groups": 0,
            "kind": "super", "logo": recipe.get("samerica_super_cup_logo") or None,
            "entry": [(LIBERTADORES_KO, 0), ("ko", SUDAM)], "opts": opts}


def cup_rounds(n):
    """the round ids a knockout of n clubs plays: the first is 0x2e, the ones after it count up
    to the quarter-final, which is 0x33 (then 0x34, 0x35) -- a field of eight or fewer starts on
    0x2e and goes straight to 0x34 (Copa America, Asian Cup)"""
    total = max(1, (n - 1).bit_length())
    if total <= 3:
        return {0x2e} | set(range(0x36 - total + 1, 0x36))
    return set(range(0x2e, 0x2e + total - 3)) | {0x33, 0x34, 0x35}


def cup_takes_both(cup, n):
    """whether a shipped domestic cup can take a field of n clubs: every round dated, n <= 44"""
    dated = CUP_DATED.get(cup)
    # only a size the bracket screen draws: 32 or fewer in BRACKET_SIZES, above it 44 alone (#95)
    return bool(dated) and n <= NATIONAL_CUP_MAX and cup_rounds(n) <= dated \
        and (n == NATIONAL_CUP_MAX or n in BRACKET_SIZES)


def cup_join_field(cup, two, third):
    """the field of shipped cup `cup` with its two divisions (`two` clubs) and the first clubs of
    a third division below them (`third` clubs): the largest of CUP_JOIN_SIZES past `two` that
    the third fills and the cup's calendar dates every round of, 0 for none (B228)"""
    dated = CUP_DATED.get(cup)
    return next((n for n in CUP_JOIN_SIZES if dated and two < n <= two + third and cup_rounds(n) <= dated), 0)


def own_join_field(two, third):
    """the field of a new country's national cup of its two divisions (`two` clubs) and the first
    clubs of its third (`third` clubs), request #4 (FL 2027): the largest size past `two` the third
    fills that the bracket screen draws -- BRACKET_SIZES up to 32, above it the shipped fields of
    CUP_JOIN_SIZES up to NATIONAL_CUP_MAX (44, 40, 36: FL27 laid a cup of 48 out wrong, B334) --
    0 for none. The cup is a copy of the FA Cup (NATIONAL_CUP_ANY), whose calendar dates them all."""
    sizes = set(BRACKET_SIZES) | {k for k in CUP_JOIN_SIZES if k <= NATIONAL_CUP_MAX}
    return max((k for k in sizes if two < k <= min(two + third, NATIONAL_CUP_MAX)), default=0)


def national_cup(p, below, third=None):
    """pick the shipped cup to copy for league p's national cup (p["own_cup"]), with the league
    below it (or None). The game fills the cup with both divisions, and so does this: a shipped
    cup of exactly that many clubs when there is one (NATIONAL_CUPS_TWO, NATIONAL_CUPS), else the
    English one, whose calendar dates every round of any field up to NATIONAL_CUP_MAX clubs.
    keep_top (fl26chain keeps the second division out) is left for a field past that.
    `third`: the division under `below` whose first clubs join too (its cup_join, FL 2027 only,
    own_join_field); c["third"] is then its regulation and fl26chain gets it as cupthird="""
    c = p["own_cup"]
    n = p["clubs"] + (below["clubs"] if below else 0)
    k = own_join_field(n, third["clubs"]) if third and below else 0
    c["third"], c["third_wanted"] = (third["rid"] if k else None), bool(third)
    if k:
        c["like"], c["bracket"] = NATIONAL_CUP_ANY
        c["clubs"] = c["bracket"] = k
        c["keep_top"], c["below"] = False, below["rid"]
        return
    exact = NATIONAL_CUPS_TWO if below else NATIONAL_CUPS
    # Calendar-year cups already use the English case-6 calendar. Use its
    # knockout shape too, rather than mixing another cup shape with those dates.
    if (p.get("calendar") or p.get("follows_calendar")) and n <= NATIONAL_CUP_MAX:
        c["like"], c["bracket"] = NATIONAL_CUP_ANY
        c["clubs"], c["keep_top"] = n, False
    elif n in exact:
        c["like"], c["bracket"] = exact[n]
        c["clubs"], c["keep_top"] = n, False
    elif n <= NATIONAL_CUP_MAX:
        c["like"], c["bracket"] = NATIONAL_CUP_ANY
        c["clubs"], c["keep_top"] = n, False
    elif p["clubs"] in NATIONAL_CUPS:
        c["like"], c["bracket"] = NATIONAL_CUPS[p["clubs"]]
        c["clubs"], c["keep_top"] = p["clubs"], True
    else:
        c["like"], c["bracket"] = NATIONAL_CUP_ANY
        c["clubs"], c["keep_top"] = p["clubs"], True
    if c["clubs"] <= 32 and c["clubs"] not in BRACKET_SIZES:
        # the bracket screen has a bye layout for these fields only (0x140b33340: none for
        # 17, 19, 21-23, 25-27, 29); a cup of 22 crashed it at 0x140b34501 (#74). The cup takes
        # the largest field it can draw: the top division and the first clubs of the one below
        c["clubs"] = max(k for k in BRACKET_SIZES if k <= c["clubs"])
    elif 32 < c["clubs"] < NATIONAL_CUP_MAX and c["clubs"] not in exact:
        # the same for a field of 33..43 that no shipped cup has exactly: no bye layout for it
        # either, so the cup takes the 32 the screen draws (#95) and cupn names it (#74). FL 2027
        # keeps the larger shipped field under it, 36 or 40 (the Coupe de France's, 28 and 24
        # byes, as cup_join plays them), instead of cutting 39 clubs to 32 (mato 08.11.)
        c["clubs"] = max([32] + [k for k in CUP_JOIN_SIZES if k <= c["clubs"]] if FL27 else [32])
    c["bracket"] = c["clubs"]           # the field, not the prototype's bracket (#74)
    c["below"] = below["rid"] if below else None


def ccup_short(own, clubs, notes):
    """{cup number: [(league, position)]} of the world's own places, with a cup of a continent the
    game has no leagues to fill from (CAF) brought up to the four clubs a cup needs when it has
    fewer: first the best places of that confederation's next cup of the same kind (2 CAF
    Champions League and 2 Confederation Cup places, Alikhaled_727 2026-09-29: neither cup was
    built, now the Champions League takes all four), then the next positions of its own leagues
    that no place of any competition claims, a league at a time (`clubs`: {league: its clubs})"""
    places = {c: sorted((ccup_entry(r, pos, a) for r, pos, comp, a in own if comp == c), key=entry_key)
              for c, _n, _code, _conf, _fill in fl26world.CCUPS}
    claimed = {}
    for r, pos, _comp, _a in own:
        if pos != CUP_WINNER:
            claimed.setdefault(r, set()).add(pos)
    for i, (c, name, _code, conf, fill) in enumerate(fl26world.CCUPS):
        if fill or not 0 < len(places[c]) < 4:
            continue
        for c2, name2, _code2, conf2, fill2 in fl26world.CCUPS[i + 1:]:
            take = places[c2][:4 - len(places[c])] if conf2 == conf and not fill2 else []
            if take:
                places[c] = sorted(places[c] + take, key=entry_key)
                places[c2] = places[c2][len(take):]
                notes.append("%s: %d place(s) of the %s moved up to it -- a cup needs 4 clubs"
                             % (name, len(take), name2))
            if len(places[c]) >= 4:
                break
        if len(places[c]) >= 4:
            continue
        leagues = []
        for e in places[c]:
            if entry_league(e) not in leagues:
                leagues.append(entry_league(e))
        nxt, pad = {r: max(claimed.setdefault(r, {0})) for r in leagues}, []
        while len(places[c]) + len(pad) < 4:
            before = len(pad)
            for r in leagues:
                if len(places[c]) + len(pad) >= 4:
                    break
                pos = nxt[r] + 1
                while pos in claimed[r]:
                    pos += 1
                if pos <= clubs.get(r, 0):
                    nxt[r] = pos
                    pad.append((r, pos))
            if len(pad) == before:
                break
        if len(places[c]) + len(pad) >= 4:
            for r, pos in pad:
                claimed[r].add(pos)
            places[c] += pad
            notes.append("%s: filled up to 4 clubs with the next places of the same league(s) (%s)"
                         % (name, ", ".join(str(pos) for _r, pos in pad)))
    return places


def ccup_entry(r, pos, alt):
    """a place in one of fl26world.CCUPS as ccup_plan's entry: (league, position), or for a cup
    winner's place ("cup", league) -- the national cup's regulation is known only once Build has
    made it, so continental() puts it in (cup_winners), with the league as the place to fall back
    on: the next club of that league when the cup has no winner yet (a new career) or its winner
    already plays (fl26swiss ccup alt=)"""
    return ("cup", alt or r) if pos == CUP_WINNER else (r, pos)


def entry_league(e):
    return e[1] if e[0] == "cup" else e[0]


def entry_key(e):
    """a league's places best first, its cup winner's after them (the League dialog's order)"""
    return 1000 if e[0] == "cup" else e[1]


def apart(field):
    """a knockout's pairs (first v second, third v fourth ...) with no two clubs of one league
    in a tie where a swap of the second clubs of two ties can avoid it (a cup winner and the
    champion of its league met in the first round)"""
    field = list(field)
    ties = len(field) // 2
    for t in range(ties):
        if entry_league(field[2 * t]) != entry_league(field[2 * t + 1]):
            continue
        for u in sorted(range(ties), key=lambda u: abs(u - t)):
            a, b = field[2 * t], field[2 * u + 1]
            if u != t and entry_league(a) != entry_league(b) and entry_league(field[2 * u]) != entry_league(field[2 * t + 1]):
                field[2 * t + 1], field[2 * u + 1] = field[2 * u + 1], field[2 * t + 1]
                break
    return field


def require_competition_runtime(pl):
    """Reject legacy plans and unavailable feeders before any staging/game writes."""
    if pl.get("concacaf") or any(c.get("format") == concacaf.FORMAT for c in pl.get("ccups") or []):
        import mkconcacaf
        try:
            mkconcacaf.supported(pl.get("concacaf") or {})
            if pl["concacaf"]["modules"]["caribbean_cup"]:
                import caribbean
                caribbean.sources(pl["concacaf"])
        except concacaf.QualificationError as e:
            raise BuildError(str(e)) from e


def check_concacaf_champions(pl):
    """B601 (FL Testovi, 07.12.2026): "Include Leagues Cup" on the editable GigaPack 1.0 turned
    its CONCACAF Champions Cup into the 27-club format (integration_draft puts the 29 places the
    generic cup had in Round One), which needs 20 in Round One and 4 in the Round of 16 with the
    Leagues Cup on. The plan only noted "omitting CONCACAF Champions Cup", the Build finished with
    every tick and the world had no Champions Cup -- a cup the world had, lost unsaid (mato
    25.11.: a Build must not lose the cup). Places given that do not fit stop the Build, with the
    counts; a world that gives the cup no place at all still builds without it."""
    cup = ((pl.get("concacaf_integration") or {}).get("access") or {}).get("champions_cup")
    if not cup or cup.get("ready"):
        return
    configured = cup.get("configured") or {}
    if not any(configured.values()):
        return
    required = cup.get("required") or {}
    stages = (("round_one", "Round One"), ("round_of_16", "the Round of 16"))
    have = ", ".join("%d in %s" % (configured.get(k, 0), t) for k, t in stages)
    need = ", ".join("%d in %s" % (required.get(k, 0), t) for k, t in stages)
    errors = "".join(" (%s)" % e for e in cup.get("errors") or [])
    raise BuildError("CONCACAF Champions Cup: the places give %s, the cups switched on need %s%s. "
                     "Nothing was built. Set the places in Cups > Continental > CONCACAF > Qualification, "
                     "or switch the Leagues Cup / Central American Cup / Caribbean Cup off again."
                     % (have, need, errors))


def check_concacaf_runtime(pl):
    access = (pl.get("concacaf_integration") or {}).get("access", {})
    lc = access.get("leagues_cup", {}).get("ready")
    car = access.get("caribbean_cup", {}).get("ready")
    central = access.get("central_american_cup", {}).get("ready")
    champions = access.get("champions_cup", {}).get("ready")
    if not pl.get("concacaf") and not any((lc, car, central, champions)):
        return
    import mkconcacaf
    try:
        src = os.path.join(pack_dir(), "modules")
        mkconcacaf.check_runtime(os.path.join(src, "fl26swiss.dll"), os.path.join(src, "fl26swiss.lua"),
                                 caribbean=((pl.get("concacaf") or {}).get("modules") or {}).get("caribbean_cup", False),
                                 leagues=lc, caribbean_access=car, central_access=central, champions_access=champions)
    except (OSError, ValueError, struct.error) as e:
        raise BuildError("CONCACAF runtime compatibility: %s" % e) from e


def central_phase_kind(phases, shapes):
    """Validate a Central American annual source and identify a split by division."""
    import central_qualification as annual
    if (not phases or len(phases) > annual.MAX_PHASES
            or any(pid not in shapes or not (2 <= shapes[pid][0] <= 40 and 1 <= shapes[pid][1] <= 7)
                   for pid in phases)):
        return None
    # B608: a split by division is the whole league and at least two groups of it (fl26swiss
    # ca_sources_parse: last_tier >= 2). Apertura + Clausura of the same clubs (two phases, 10 and
    # 10) also sum to the whole; written as tier 1 the runtime rejected the contract and fl26swiss
    # stayed off for the whole career (antonimus_, beta 3).
    tiered = len(phases) > 2 and sum(shapes[pid][0] for pid in phases[1:]) == shapes[phases[0]][0]
    return tiered if tiered or len({shapes[pid][0] for pid in phases}) == 1 else None


def concacaf_sources(recipe, base, leagues, regrow, region_of_cid):
    """Adapt existing domestic access data to the pure planner; no new fixtures or ids.

    Use actual table countries, not hardcoded MLS regulation 51: FL27 and database mods
    move it. National-cup references stay symbolic until the ordinary cup allocator runs.
    """
    config = concacaf.integration_draft(recipe)
    totals = game_season_totals(regrow)
    total_of = {h: t for t, halves in totals.items() for h in halves}
    game = game_leagues(base)
    countries = game_league_countries(base, game)
    conf = game_league_confeds(base, game)
    rows, aliases = {}, {}

    def add(rid, country, capacity, teams=None, cup=None):
        key = str(rid)
        low = country.lower()
        role = "liga_mx" if low == "mexico" else "mls" if low in ("usa", "united states", "united states of america") else "canadian_premier" if low == "canada" else None
        source = {"id": key, "kind": "league", "region": concacaf.region(country), "country": country,
                  "conf": 6, "capacity": capacity, "roles": [role] if role else []}
        if teams is not None:
            source["teams"] = list(teams)
        rows[key] = source
        if cup:
            cr = {"id": "cup:" + key, "kind": "cup", "region": source["region"], "country": country,
                  "conf": 6, "capacity": 0, "roles": ["canadian_championship"] if low == "canada"
                  else ["us_open_cup"] if role == "mls" else []}
            rows[cr["id"]] = cr
            if type(cup) is int:
                aliases[str(cup)] = cr["id"]
                cr["runtime_reg"] = cup

    from central_qualification import database_phase_shapes
    shapes = database_phase_shapes(regrow)
    phase_owners = {}
    for pid in shapes:
        phase_owners.setdefault(M.reg_cid(regrow[pid]), []).append(pid)

    for rid, cid, _name, teams in game:
        if conf.get(cid) == 6 and rid in countries and M.get_tier(regrow[rid]) == 1:
            total = total_of.get(rid, rid)
            add(total, countries[rid], len(teams), teams,
                home_cup(regrow, region_of_cid, region_of_cid.get(cid)))
            if rows[str(total)]["region"] == "central":
                phases = totals.get(total) or (phase_owners.get(cid) if regrow[rid][M.R_TYPE] == 9 else None) or [rid]
                rows[str(total)]["central_annual_supported"] = central_phase_kind(phases, shapes) is not None
            if total != rid:
                rows[str(total)]["membership_reg"] = rid
                aliases.update({str(h): str(total) for h in totals[total]})
    import mkflags
    cty = mkflags.countries(mkflags.table("Country", [base]))
    cconf = confederations(base)
    for league in leagues:
        if cconf.get(league["country"]) != 6 or league.get("above") or league.get("exhibition"):
            continue
        country = (cty.get(league["country"]) or ("",))[0]
        add(league["rid"], country, league["clubs"], cup=bool(league.get("cup")))
        retained = league.get("game_clubs") or {}
        if len(retained) == league["clubs"]:
            rows[str(league["rid"])]["teams"] = [row["id"] for _pos, row in sorted(retained.items())]
        elif country.casefold() == "mexico":
            rows[str(league["rid"])]["retained_membership_incomplete"] = True
        aliases[league["name"]] = str(league["rid"])
        if league.get("cup"):
            aliases["cup:" + league["name"]] = "cup:" + str(league["rid"])
    return config, list(rows.values()), aliases


CCUP_PRE_TIES = 16                       # a cup's preliminary round: one-match ties at most (fl26swiss LPRE_MAX)
# its days: filled on 14 August, played on 20 August -- no African or CONCACAF league or cup of the
# GigaPack plays between 17 and 26 August (Build 5, 11.11.2026), and the cups are drawn on day 239
CCUP_PRE_FILL, CCUP_PRE_DAY = 226, 232
CCUP_PRE_KEY = "ccuppre:"                # its helper competition's key in the plan's cup_ids


def pre_key(e, c):
    """a ccup_plan entry of cup c as the key of the "europe_pre" marks: (league, position, cup)"""
    return (e[1], CUP_WINNER, c) if e[0] == "cup" else (e[0], e[1], c)


def plays_febdec(rid, leagues, regrow, region_of_cid, recipe):
    """whether league rid of a plan plays February to December: a league of ours with "season":
    "calendar" or under one (follows_calendar), or in a shipped calendar-year region
    (CALENDAR_REGIONS) the recipe does not move to August-May (game_seasons)"""
    p = next((q for q in leagues if q["rid"] == rid), None)
    if p is not None and (p.get("calendar") or p.get("follows_calendar")):
        return True
    region = p.get("region") if p is not None else (
        region_of_cid.get(M.reg_cid(regrow[rid])) if rid in regrow else None)
    return region in CALENDAR_REGIONS and not pl_saudi_august(recipe, region)


def legacy_concacaf_calendar(cups, leagues, regrow, region_of_cid, recipe):
    """the generic CONCACAF Champions Cup of a recipe without CONCACAF settings, when every league
    that sends a club to it plays February to December: filled in January and played on the
    CONCACAF Champions Cup's own days (the dedicated engine's mkconcacaf.FILL and KO_DAYS).

    With no fill day fl26swiss fills such a cup only at the Champions League play-off's progression
    (reg 2, late August: ccup_fill) and dates it on CCUP_KO_DAYS (the round of 16 from 17 March).
    A career whose club plays February to December starts on 1 January (fl26augseason: season
    type 1), so the cup's first March came with no clubs and nothing was played. Its places come
    from tables that end in December, so January is when its field is known. A cup with an August
    preliminary round (GigaPack 1.0) or a place of an August-May league keeps the August fill."""
    import mkconcacaf
    cup = next((c for c in cups if c.get("number") == concacaf.TARGET
                and c.get("format") != concacaf.FORMAT), None)
    if cup is None or cup.get("pre") or cup.get("opts"):
        return False
    entries = list(cup.get("entry") or [])
    if not entries or any(e[0] in ("pre", "ko") for e in entries):
        return False
    lgs = {int(entry_league(e)) for e in entries} | {int(a[1]) for a in cup.get("alt") or []}
    if not all(plays_febdec(r, leagues, regrow, region_of_cid, recipe) for r in lgs):
        return False
    cup["opts"] = {"fill": mkconcacaf.FILL, "national": 0, "days": list(mkconcacaf.KO_DAYS)}
    return True


def ccup_all_entries(cup):
    """a planned cup's entries and those of its preliminary round's ties"""
    return list(cup.get("entry") or []) + [e for t in (cup.get("pre") or {}).get("ties") or [] for e in t]


def ccup_pots(field):
    """a cup's field in pots: every league's best place first, then the next ... (ccup_plan)"""
    seen, ranked = {}, []
    for i, e in enumerate(field):
        r = entry_league(e)
        seen[r] = seen.get(r, -1) + 1
        ranked.append((seen[r], i, tuple(e)))
    return [e for _k, _i, e in sorted(ranked, key=lambda x: (x[0], x[1]))]


def ccup_pre_plan(c, name, code, conf, mine, marked, fill, pre, notes):
    """cup c with a preliminary round (11.11.2026, mato: every African and CONCACAF country a way
    into its continent's cups, and a cup holds 32): the places marked in "europe_pre" play one-match
    ties, the strongest v the weakest by their seeds, the weaker club at home; the winners take
    the cup's places its direct places leave -- the biggest of 32/16/8/4 that the ties can fill,
    16 ties at most. Too few marked places are made up from the cup's shipped places (fill), which
    are the strongest; too many, and the weakest get none. Returns the cup as ccup_plan's, with
    "pre": {"ties": [[home, better placed], ...]} and its entries ("pre", k) for the winner of tie
    k -- or None when no size fits (the caller then builds the cup without the round)"""
    only_ko = c in fl26world.CCUP_KNOCKOUT
    direct = [e for e in mine if e not in marked]
    order = sorted(marked, key=lambda e: (pre[pre_key(e, c)] or 10 ** 6, mine.index(e)))
    size = next((s for s in CCUP_SIZES if (s <= CCUP_KNOCKOUT_MAX or not only_ko)
                 and 1 <= s - len(direct) <= CCUP_PRE_TIES and 2 * (s - len(direct)) <= len(order) + len(fill)), 0)
    if not size:
        notes.append("%s: %d direct place(s) and %d for a preliminary round fit no cup of %s -- built "
                     "without the round" % (name, len(direct), len(order), "/".join(map(str, CCUP_SIZES))))
        return None
    ties = size - len(direct)
    pad = [tuple(e) for e in fill if e not in mine][:max(0, 2 * ties - len(order))]
    if len(order) > 2 * ties:
        notes.append("%s: %d places for the preliminary round, it takes %d -- the last %d get none"
                     % (name, len(order), 2 * ties, len(order) - 2 * ties))
        order = order[:2 * ties]
    order = pad + order
    pairs = [[order[2 * ties - 1 - k], order[k]] for k in range(ties)]
    for k in range(ties):                # no two clubs of a league in a tie, where a swap can avoid it
        if entry_league(pairs[k][0]) != entry_league(pairs[k][1]):
            continue
        for u in sorted(range(ties), key=lambda u: abs(u - k)):
            if (u != k and entry_league(pairs[u][0]) != entry_league(pairs[k][1])
                    and entry_league(pairs[k][0]) != entry_league(pairs[u][1])):
                pairs[k][0], pairs[u][0] = pairs[u][0], pairs[k][0]
                break
    entry = ccup_pots(direct) + [("pre", k) for k in range(ties)]
    knockout = size < 8 or only_ko
    if knockout:                         # the strongest v the weakest, as ccup_plan's
        entry = [entry[j] for i in range(size // 2) for j in (i, size - 1 - i)]
    return {"number": c, "name": name, "code": code, "conf": conf, "groups": 0 if knockout else size // 4,
            "entry": entry, "pre": {"ties": pairs, "fill": CCUP_PRE_FILL, "day": CCUP_PRE_DAY}}


def ccup_plan(own, clubs=None, sums=None, *, modern_conmebol=False, pre=None, concacaf_plan=None):
    """the continental cups the new leagues' places lead to (competitions 6..9, 13..15: fl26world.CCUPS),
    each only when some place names it. The field is the places of the world's own leagues and,
    where the cup has them, shipped leagues' places after those: the biggest of 32/16/8/4 clubs
    that there are clubs for, the world's own always in. Pots in the order a league's places
    come -- every league's best place in pot 1, then the next ... -- so two clubs of a league do
    not start in the same pot. 8 or more clubs play groups of four, then a knockout of the first
    two; 4 play a knockout. A cup short of four is helped first (ccup_short). sums: {half: total}
    of the seasons of two tournaments given places as a whole (season_sums) -- a shipped place
    of such a half fills from the whole season's table too. Returns
    ([{number, name, code, conf, groups, entry}], notes). pre: {(league, position, cup): seed} of
    the places that enter their cup through a preliminary round ("europe_pre", ccup_pre_plan)."""
    cups, notes = [], []
    places = ccup_short(own, clubs or {}, notes)
    sums = sums or {}
    pre = pre or {}
    for c, name, code, conf, fill in fl26world.CCUPS:
        if c == concacaf.TARGET and concacaf_plan is not None:
            cup = {"number": c, "name": name, "code": code, "conf": conf, "groups": 0,
                   "entry": [], "format": concacaf.FORMAT, "participants": 27, "runtime_ready": False}
            cup.update({k: v for k, v in (concacaf_plan.get("previous_ids") or {}).items()
                        if k in ("cid", "reg", "ko", "pre_reg")})
            cups.append(cup)
            continue
        mine = places[c]
        if c == concacaf.TARGET:        # the generic cup of a world without CONCACAF settings, as before #172
            fill = fl26world.LEGACY_CONCACAF_FILL
        fill = [(sums.get(e[0], e[0]),) + tuple(e[1:]) for e in fill]
        if not mine:
            continue
        # a shipped place the world gave already (the MLS's 1st, given to the CONCACAF cup as a
        # whole season) is counted once
        fill = [e for e in fill if tuple(e) not in {tuple(m) for m in mine}]
        marked = [e for e in mine if pre_key(e, c) in pre]
        if marked and c == SUDAM:
            notes.append("%s: its preliminary round is the modern first stage -- europe_pre is not read" % name)
        elif marked:
            cup = ccup_pre_plan(c, name, code, conf, mine, marked, fill, pre, notes)
            if cup:
                cups.append(cup)
                continue
        if c in fl26world.CCUP_OWN_TOPUP and not fill:
            mine = ccup_topup(c, name, mine, own, places, clubs or {}, notes)
        size = next((s for s in CCUP_SIZES if s <= len(mine) + len(fill)
                     and (s <= CCUP_KNOCKOUT_MAX or c not in fl26world.CCUP_KNOCKOUT)), 0)
        if not size:
            notes.append("%s: %d place(s), and a cup needs 4 clubs -- not built" % (name, len(mine)))
            continue
        if len(mine) > size:
            notes.append("%s: %d places, the cup takes %d -- the last %d get none"
                         % (name, len(mine), size, len(mine) - size))
            mine = mine[:size]
        field = ccup_pots(mine + [e for e in fill if e not in mine][:size - len(mine)])
        knockout = size < 8 or c in fl26world.CCUP_KNOCKOUT
        if knockout:            # a knockout pairs entries in order: the strongest v the weakest
            field = apart([field[j] for i in range(size // 2) for j in (i, size - 1 - i)])
        cups.append({"number": c, "name": name, "code": code, "conf": conf,
                     "groups": 0 if knockout else size // 4, "entry": field})
    return cups, notes


def ccup_topup(c, name, mine, own, places, clubs, notes):
    """B567 (mato 04.12.2026): a cup of fl26world.CCUP_OWN_TOPUP with no shipped league to fill it
    (the AFC Challenge League: the GigaPack's 31 places would have made a field of 16) brought up to
    the next field when CCUP_TOPUP_MAX or fewer are missing: the next position no competition
    claims of the leagues already in it, a league at a time in the cup's order. A league has the
    positions its clubs give (`clubs`: {league: its clubs}). Returns the places."""
    target = min((s for s in CCUP_SIZES if s >= len(mine)), default=0)
    gap = target - len(mine)
    if not mine or gap <= 0 or gap > fl26world.CCUP_TOPUP_MAX:
        return mine
    claimed = {}
    for r, pos, _comp, _a in own:
        if pos != CUP_WINNER:
            claimed.setdefault(r, set()).add(pos)
    for es in places.values():
        for e in es:
            if e[0] != "cup":
                claimed.setdefault(e[0], set()).add(e[1])
    leagues = []
    for e in mine:
        if entry_league(e) not in leagues:
            leagues.append(entry_league(e))
    nxt, pad = {r: max(claimed.setdefault(r, {0})) for r in leagues}, []
    while len(pad) < gap:
        before = len(pad)
        for r in leagues:
            if len(pad) >= gap:
                break
            pos = nxt[r] + 1
            while pos in claimed[r]:
                pos += 1
            if pos <= clubs.get(r, 0):
                nxt[r] = pos
                claimed[r].add(pos)
                pad.append((r, pos))
        if len(pad) == before:
            break
    if len(pad) < gap:
        return mine
    notes.append("%s: brought up to %d clubs with the next places of its own leagues (%s)"
                 % (name, target, ", ".join("%d %d" % e for e in pad)))
    return sorted(mine + pad, key=entry_key)


CUP_WINNER = 0           # a European place's position 0: the country's cup winner


def conmebol_stage(comp):
    """The internal stage name of a logical CONMEBOL access target, or None."""
    q = fl26world.CONMEBOL_STAGE_TARGETS.get(int(comp))
    return q[2] if q else None


def conmebol_native_target(comp):
    """The old/native target a logical CONMEBOL destination ultimately feeds."""
    q = fl26world.CONMEBOL_STAGE_TARGETS.get(int(comp))
    return q[1] if q else int(comp)


def own_stage_places(pl):
    """Logical CONMEBOL stage places of new leagues.

    A normal row is (league, position, target, stage, 0). A cup-winner row keeps
    the same two-field recipe but becomes (cup regulation, 0, target, stage, league):
    the last value is the same-source fallback when there is no eligible cup winner.
    """
    out = []
    for p in pl["leagues"]:
        for pos, comp in p.get("europe") or []:
            pos, comp = int(pos), int(comp)
            if comp not in fl26world.CONMEBOL_STAGE_IDS:
                continue
            if pos == CUP_WINNER:
                # A new national cup gets its real regulation id only during Build,
                # in national_cups(). Keep the league regulation as a logical
                # placeholder here so Check/plan can count the place already.
                out.append((p["rid"], CUP_WINNER, comp, conmebol_stage(comp), p["rid"]))
            else:
                out.append((p["rid"], pos, comp, conmebol_stage(comp), 0))
    return out


def resolve_new_league_stage_cup_winners(pl):
    # Resolve plan-time cup-winner placeholders after national_cups().
    cups = {
        int(p["rid"]): int((p.get("own_cup") or {}).get("reg") or 0)
        for p in pl.get("leagues") or []
    }

    def resolve(e):
        reg, rank, fallback = int(e[0]), int(e[1]), int(e[2] or 0)
        if rank == CUP_WINNER and fallback and reg == fallback:
            cup = cups.get(fallback, 0)
            if not cup:
                raise BuildError(
                    "modern CONMEBOL: cup-winner place for league regulation %d, "
                    "but its national cup was not built" % fallback
                )
            return (cup, rank, fallback)
        return (reg, rank, fallback)

    q = pl.get("libq")
    if q:
        for key in ("phase1", "phase2"):
            q[key] = [resolve(e) for e in q.get(key) or []]

    q = pl.get("suda_first")
    if q:
        q["ties"] = [
            [resolve(e) for e in tie]
            for tie in q.get("ties") or []
        ]

    stages = []
    for e in pl.get("conmebol_stages") or []:
        reg, rank, comp, stage, fallback = e
        reg, rank, fallback = resolve((reg, rank, fallback))
        stages.append((reg, rank, comp, stage, fallback))
    if stages:
        pl["conmebol_stages"] = stages


def game_stage_places(recipe, regrow, region_of_cid, base):
    """Logical CONMEBOL stage places belonging to leagues of the game.

    Cup-winner rows carry the national cup as their source and the league as their
    same-source cascade fallback; ordinary rows use the league source directly.
    """
    ge = recipe.get("game_europe") or {}
    out = []
    tops = game_place_leagues(base, regrow)

    for key, europe in sorted(ge.items(), key=lambda kv: str(kv[0])):
        try:
            rid = int(key)
        except (TypeError, ValueError):
            continue

        if rid not in tops or rid not in regrow:
            continue

        source = access_reg(rid, regrow, region_of_cid)
        cup = home_cup(regrow, region_of_cid, region_of_cid.get(M.reg_cid(regrow[rid])))

        for e in europe or []:
            try:
                pos, comp = int(e[0]), int(e[1])
            except (TypeError, ValueError, IndexError):
                continue

            if comp in fl26world.CONMEBOL_STAGE_IDS:
                if pos == CUP_WINNER and cup:
                    out.append((cup, 0, comp, conmebol_stage(comp), source))
                elif pos != CUP_WINNER:
                    out.append((source, pos, comp, conmebol_stage(comp), 0))

    return out


def europe_problems(clubs, europe, cup=True, *, competitions=None):
    """what is wrong with a league's European places ([[position, competition], ...]): each a
    position of the league's own, 1..clubs, none twice, and a competition fl26swiss knows.
    Position 0 is the cup winner (CUP_WINNER): only for a league whose country has a cup (cup),
    -- fl26swiss gives it to the cup winner, or, when the winner already has a place through the
    league (or a new career has no winner yet), to the league's next club. Since 0.2.0 that holds
    for the League Builder's continental cups too (GitHub #95: the cup winner to the Copa
    Sudamericana, the Confederation Cup, the AFC Champions League Two)"""
    out, seen = [], set()
    comps = {c for c, _n in fl26world.COMPETITIONS} if competitions is None else set(competitions)
    for e in europe:
        try:
            pos, comp = int(e[0]), int(e[1])
        except (TypeError, ValueError, IndexError):
            out.append("%r is not a position and a competition" % (e,))
            continue
        if pos == CUP_WINNER:
            if not cup:
                out.append("a cup winner's place, but the country has no cup")
        elif not 1 <= pos <= clubs:
            out.append("position %d -- the league has %d clubs" % (pos, clubs))
        if pos in seen:
            out.append("position %d is listed twice" % pos)
        seen.add(pos)
        if comp not in comps:
            out.append("competition %d is not one of %s" % (comp, ", ".join(str(c) for c in sorted(comps))))
    return out


def own_places(pl):
    """Normal continental access places of the new leagues.

    F1/F2 and Sudamericana first-stage places are consumed by the modern
    CONMEBOL stage machinery and must not also enter a native competition.
    F3 is translated to the game's normal Libertadores qualifying target (4).
    """
    out = []

    for p in pl["leagues"]:
        for pos, comp in p.get("europe") or []:
            pos, comp = int(pos), int(comp)

            if comp in (fl26world.LIB_F1, fl26world.LIB_F2, fl26world.SUD_FIRST):
                continue

            comp = conmebol_native_target(comp)

            out.append(
                ((p.get("own_cup") or {}).get("reg", 0), 0, comp, p["rid"])
                if pos == CUP_WINNER
                else (p["rid"], pos, comp, 0)
            )

    return out


def order_by_parents(leagues):
    """recipe indices, every league after the league named above it"""
    names = {L.get("name", "").strip().lower(): i for i, L in enumerate(leagues)}
    done, order = set(), []

    def visit(i, path):
        if i in done:
            return
        if i in path:
            raise BuildError("the leagues above each other go round in a circle: %s"
                             % " -> ".join(leagues[j]["name"] for j in path + [i]))
        up = leagues[i].get("above")
        if isinstance(up, str) and up.strip().lower() in names:
            visit(names[up.strip().lower()], path + [i])
        done.add(i)
        order.append(i)
    for i in range(len(leagues)):
        visit(i, [])
    return order


def place_name(pos, comp):
    return "cup winner %s" % comp if pos == CUP_WINNER else "%d. %s" % (pos, comp)


def nth(n):
    return "%d%s" % (n, "th" if 10 <= n % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th"))


def fill_share(cup):
    """{shipped league: [positions]} of a continental cup's entries the game's leagues fill
    (fl26world.CCUPS: after the world's own places, one of each league in turn). Colombia's
    whole season (a world that gives it places as one, season_sums) fills Colombia's share"""
    out = {}
    for r, pos in cup["entry"]:
        r = fl26world._COL if r == fl26world._COL_SEASON else r
        if r in fl26world.FILL_NAMES and pos:
            out.setdefault(r, []).append(pos)
    return out


def samerica_lines(own, names, cups):
    """Check the plan's list of every South American league's places (GitHub #71): the game's
    leagues -- their Libertadores places (fl26world.SAM_GAME) and the share of the Copa
    Sudamericana they fill -- then the world's own leagues with a Libertadores or Sudamericana
    place. own: (league, position, competition, alt) as own_places gives them, names: {league:
    name}, cups: ccup_plan's. A Sudamericana entry takes the club at that position or, when it
    already plays a continental cup, the next one of its league (fl26swiss ccup_taken)."""
    sud = next((c for c in cups if c["number"] == 9), None)
    share = fill_share(sud) if sud else {}
    lines = ["  South American places (Copa Libertadores, its qualifying round, Copa Sudamericana):"]
    for r, lib, libq in fl26world.SAM_GAME:
        s = sorted(share.get(r) or [])
        lines.append("    %s, a league of the game: Libertadores %s; qualifying %s; %s" % (
            fl26world.FILL_NAMES[r], lib, libq,
            "Copa Sudamericana %d clubs from %s down" % (len(s), nth(s[0])) if s
            else "Copa Sudamericana: none" if sud else "no Copa Sudamericana in this world"))
    cn = {3: "Libertadores", 4: "qualifying", 9: "Copa Sudamericana"}
    mine = {}
    for r, pos, comp, alt in own:
        if comp in cn:
            league = alt if pos == CUP_WINNER and alt else r
            mine.setdefault(league, []).append((comp, pos))
    for league, places in mine.items():
        lines.append("    %s: %s" % (names.get(league, league), "; ".join(
            "%s %s" % (cn[c], ", ".join("cup winner" if p == CUP_WINNER else nth(p)
                                        for cc, p in sorted(places, key=lambda e: e[1]) if cc == c))
            for c in (3, 4, 9) if any(cc == c for cc, _p in places))))
    if any(c == 4 for v in mine.values() for c, _p in v):
        lines.append("    the world's qualifying places take those of the game's leagues: of the league with the "
                     "most clubs in the round, its lowest place first; two stay the game's")
    if sud:
        lines.append("    a Sudamericana club that already plays the Libertadores or its qualifying gives way "
                     "to the next one of its league")
    return lines


LONGEST_NAME = 38       # characters: the longest name of a shipped regulation (its Russian, Greek, Dutch)


def describe(pl, base=None, game=None):
    """the plan's summary (Check, and the head of a Build's log). With the game's tables base and
    its folder game the European lines count as the Build does (europe_rounds): FL 2027's July
    first qualifying round and its wider rounds. Without them, and for FL 2026, the August rounds
    alone -- B425, 11.11.2026: a FL 2027 world's Check said "Champions League qualifying has 54
    places listed for 32 clubs; the last 22 get none" while the Build gave all 54 a tie"""
    e = pl.get("edits") or {}
    lines = ["world %s: %d new leagues, changes to %d of the game's leagues and %d of its clubs"
             % (pl["world"], len(pl["leagues"]), len(e.get("leagues") or {}), len(e.get("clubs") or {}))]
    if pl.get("free_ids") is not None:
        lines.append("  team ids: %d free in the new-club block (%d..%d)"
                     % (pl["free_ids"], CLUB_ID_MAX - pl["free_ids"] + 1, CLUB_ID_MAX))
    for a, b in e.get("swaps") or []:
        lines.append("  clubs %s and %s swap leagues" % (a, b))
    for t in pl.get("skipped") or []:
        lines.append("  note: " + t)
    for cid, v in sorted((e.get("competitions") or {}).items(), key=lambda kv: int(kv[0])):
        lines.append("  competition %s: %s%s" % (cid, v.get("name") or "(its own name)",
                                                 ", own logo" if v.get("logo") else ""))
    lines.append("  Conference League: %s" % ("yes (competition %d, regulations %d/%d)"
                                              % (UECL_CID, mkuecl.REG, mkuecl.KO) if pl.get("uecl") else "no"))
    squads = pl.get("players") or {}
    if squads:
        lines.append("  player changes in %d clubs" % len(squads))
    cnames = dict(fl26world.COMPETITIONS)
    for r in pl.get("game_replace") or []:
        mine = sorted((e[1], e[2]) for e in pl.get("game_europe") or [] if e[0] == r or (e[1] == CUP_WINNER and e[3] == r))
        lines.append("  European places of %s (a league of the game): %s" % (
            (pl.get("game_names") or {}).get(str(r), r), ", ".join(place_name(pos, cnames.get(c, c)) for pos, c in mine) or "none"))
    for p in pl.get("others") or []:
        lines.append("  %-26s no league: %d club(s) in the game's %s teams"
                     % (p["name"], p["clubs"], OTHERS_NAMES[p["others"]]))
    for p in pl["leagues"]:
        shape = "%d clubs x%d" % (p["clubs"], p["legs"])
        if p.get("apertura"):
            shape = "Apertura + Clausura, %d clubs x%d each" % (p["clubs"], p["apertura"].get("legs", 1))
        elif p.get("split"):
            s = p["split"]
            if isinstance(s["group_legs"], list):
                shape = "%d clubs x%d, then %s" % (p["clubs"], s["legs"], " / ".join(
                    "%d x%d" % gl for gl in zip(s["groups"], s["group_legs"])))
            else:
                shape = "%d clubs x%d, then %s x%d" % (p["clubs"], s["legs"], " / ".join(map(str, s["groups"])),
                                                        s["group_legs"])
        lines.append("  %-26s reg %3d  comp %3d  region %2d  slot %3s  division %d%s  %s%s"
                     % (p["name"], p["rid"], p["cid"], p["region"],
                        "-" if p["slot"] == fl26world.NO_SLOT else p["slot"], p["tier"],
                        "  below %d (%d up/down)" % (p["above"], p["exchange"]) if p["above"] else "",
                        shape, "  EXHIBITION ONLY (not in Master League)" if p.get("exhibition") else ""))
        if p.get("calendar"):
            lines.append("      plays February to December, promotion and relegation at New Year")
        elif p.get("follows_calendar"):
            lines.append("      plays February to December with the league above it (the game's season for "
                         "that country), promotion and relegation at New Year")
        if p.get("europe"):
            names = dict(fl26world.COMPETITIONS)
            lines.append("      European places: %s" % ", ".join(
                place_name(pos, names.get(comp, comp)) for pos, comp in sorted(p["europe"])))
    gl = {q["rid"]: q["name"] for q in pl["leagues"]}
    gl_name = lambda r: gl.get(r) or (pl.get("game_names") or {}).get(str(r)) or "the game's league %d" % r
    for gs in pl.get("gsets") or []:
        # GitHub #98: the "(n up/down)" of a group above is its own part only
        lines.append("  groups of one division: %s under %s -- %s down, %s up, every league keeps its size "
                     "(fl26chain moves the set at the season's end)"
                     % (", ".join(gl_name(r) for r, _n, _a in gs["lows"]), ", ".join(gl_name(r) for r, _n in gs["ups"]),
                        " + ".join(str(n) for _r, n in gs["ups"]), " + ".join(str(n) for _r, n, _a in gs["lows"])))
        for r, _n, _a in gs["lows"]:
            q = next((x for x in pl["leagues"] if x["rid"] == r), None)
            if q and q.get("zone_border"):
                # 16.11.2026: only when the recipe names them (no world had them before)
                lines.append("      border clubs of %s (they make room for a relegated club of its region): %s"
                             % (q["name"], ", ".join("%s -> %s" % (e.get("club"), e.get("to")) for e in q["zone_border"])))
    if pl.get("game_seasons"):
        lines.append("  EXPERIMENTAL: the game's leagues of %s play August to May"
                     % ", ".join(pl["game_seasons"]))
    if pl["leagues"] and not own_places(pl):
        lines.append("  no European places: the new leagues send nobody to Europe")
    if not pl.get("uecl") and any(e[2] in (2, 12) for e in own_places(pl)):
        lines.append("  NOTE: Conference League places, but the world gets no Conference League")
    for p in pl["leagues"]:
        if len(p["name"]) > LONGEST_NAME:
            # "Paraguay First Division Primera División" (40) was a blank row in Kick Off's league
            # list, "Paraguay First Division" showed (#101); measured 06.10.: 38 characters show
            # (accented letters count once), 39 are blank
            lines.append("  NOTE: %s is %d characters; Kick Off shows at most %d, a longer name is blank there"
                         % (p["name"], len(p["name"]), LONGEST_NAME))
        nm = p.get("promo_name") if p.get("promo") else None
        if nm and len(nm) > LONGEST_NAME:
            # B489: the recipe's own playoff_name is kept as it is; Build's own name fits (promo_default_name)
            lines.append("  NOTE: the play-off name %s is %d characters; Competition Info shows at most %d, "
                         "a longer name is blank there" % (nm, len(nm), LONGEST_NAME))
    unlisted = [p["name"] for p in pl["leagues"] if p["slot"] == fl26world.NO_SLOT and not p.get("exhibition")]
    if unlisted:
        # the Select Team list has room for 36 new leagues; the ids past it play but have no place (#39)
        lines.append("  NOTE: no place in Select Team for %s: they play, but no career can start in them"
                     % ", ".join(unlisted))
    for p in pl["leagues"]:
        if p["slot"] in fl26world.POOL_SLOTS and not p.get("exhibition"):
            # the group the game shows on that slot is gone from Select Team (#73)
            lines.append("  NOTE: %s takes the place of the game's \"%s\" group in Select Team"
                         % (p["name"], fl26world.POOL_SLOTS[p["slot"]]))
    names = dict(fl26world.COMPETITIONS)
    rounds, q1extra = (europe_rounds(pl, base, game) if base is not None and game else (qual_rounds(pl), []))
    july = (0, 3) in rounds
    if any(s for _c, s in rounds):
        lines.append("  %s qualifying: %s" % ("July and August" if july else "August", fl26world.rounds_text(rounds)))
    listed, over = fl26world.uefa_places(all_places(pl), pl.get("game_replace") or [], bool(pl.get("uecl")),
                                         place_rank(pl), pl.get("access_alias"),
                                         **({"extra": q1extra, "rounds": rounds} if july else {}), **uefa_access_options(pl))
    # the counter (pepponeee 29.10.): each league phase's places against the clubs it takes
    count = fl26world.europe_count([e[2] for e in listed or fl26world.SHIPPED_ACCESS], bool(pl.get("uecl")),
                                   rounds if july else None)
    text = fl26world.europe_count_text(count)
    if july and fl26world.c_world(rounds):      # past the direct entrants = that competition's qualifying, counted below
        text = text.replace(" over)", " into its qualifying rounds)")
    lines.append("  European places (listed / clubs straight into the league phase): %s" % text)
    if july and fl26world.c_world(rounds) and listed:
        # the qualifying rounds' own count, as the Build's notes have it (B424: two holes in the
        # Champions League's qualifying were filled from the big five and nothing said so here)
        have, need = fl26world.qual_places(listed, rounds), fl26world.qual_room(rounds)
        lines.append("  qualifying places (listed / new clubs of the rounds): %s"
                     % ", ".join("%s %d/%d%s" % (names[q], have[q], need[q],
                                                 " (%d more from the big five)" % (need[q] - have[q])
                                                 if have[q] < need[q] else "")
                                 for q in sorted(fl26world.PLAYOFFS)))
    for c, (n, room) in sorted(over.items()):
        lines.append("  NOTE: %s has %d places listed for %d clubs; the last %d get none"
                     % (names[c], n, room, n - room))
    if pl.get("modern_libertadores_access") != "custom":
        libq = sum(1 for e in own_places(pl) if e[2] == 4)
        if libq > LIBQ_ROOM:
            # Legacy Libertadores mode: fl26swiss gives new leagues all but two
            # of the native qualifying round's eight places.
            lines.append("  NOTE: Libertadores qualifying has %d places listed, the round takes %d of them; "
                         "the leagues listed last get none" % (libq, LIBQ_ROOM))
        lib = sum(1 for e in own_places(pl) if e[2] == 3)
        if lib > LIB_ROOM:
            # Legacy Libertadores mode: the native field leaves only the old
            # pool-club replacement room to added leagues.
            lines.append("  NOTE: Copa Libertadores has %d direct places listed, the game leaves %d for new leagues; "
                         "the leagues listed last get none (give the rest qualifying places)" % (lib, LIB_ROOM))
    for p in pl["leagues"]:
        if p.get("cup"):
            lines.append("  %s: the country's cup (regulation %d) %s" % (
                p["name"], p["cup"], "takes both divisions, %d clubs" % p["cup_all"] if p.get("cup_all")
                else "keeps the top division's clubs only"))
        f = p.get("cupfield")
        if f:
            lines.append("  %s: the country's cup (regulation %d) keeps the game's divisions %d and %d%s"
                         % (p["name"], f[0], f[1], f[2],
                            ", and the first %d of this league: %d clubs" % (p["cup_join"] - p["cup_two"], p["cup_join"])
                            if p.get("cup_join") else ""))
            if "cup_join" in p and not p["cup_join"]:
                lines.append("  NOTE: %s: its clubs cannot join the country's cup -- the game's two divisions "
                             "and this league do not make a field of %s clubs"
                             % (p["name"], ", ".join(str(k) for k in sorted(CUP_JOIN_SIZES))))
        c = p.get("own_cup")
        if c:
            total = p["clubs"] + sum(q["clubs"] for q in pl["leagues"] if c.get("below") and q.get("rid") == c["below"])
            third = next((q for q in pl["leagues"] if c.get("third") and q.get("rid") == c["third"]), None)
            lines.append("  %s: national cup of %d clubs (a cup of its own; its rounds and dates follow %s)%s" % (
                c["name"], c["clubs"], c["like"], ", the top division only" if c["keep_top"] else
                ", the two divisions and the first %d of %s" % (c["clubs"] - total, third["name"]) if third else
                ", not all %d of the two divisions: the cup screens draw only some field sizes" % total
                if c["clubs"] < total else ""))
            if c.get("third_wanted") and not third:
                lines.append("  NOTE: %s: the third division's clubs cannot join it -- the three divisions do "
                             "not make a bigger field the cup screens draw (%d at most)" % (c["name"], NATIONAL_CUP_MAX))
            if c.get("super"):
                # a February-December country's is dated as dates_lines dates it: the Japanese
                # super cup's records moved to the end of January, after the season
                lines.append("  %s: super cup, the champion v the cup winner (%s)" % (
                    c["super"], "at the end of January, after the February-December season: dated as %s, day %s"
                    % (CALENDAR_SUPER_DATE_LIKE, ",".join(map(str, CALENDAR_SUPER_DATE_DAYS)))
                    if p.get("calendar") or p.get("follows_calendar")
                    else "its date follows %s" % SUPER_CUP_LIKE))
    for cup in pl.get("ccups") or []:
        if cup.get("format") == concacaf.FORMAT:
            lines.append("  %s: 27 places, 22 in Round One (11 two-leg ties), 5 direct to Round of 16; "
                         "single-match final. Runtime contract v1 and new career required."
                         % cup["name"])
            if (pl.get("concacaf") or {}).get("modules", {}).get("caribbean_cup"):
                lines.append("  Caribbean Cup: 10 clubs, two groups of five, 28 fixtures; one January bye and two Round One places.")
            continue
        if cup.get("kind") == "super":
            if cup.get("code") == "FL_SAMRC":
                lines.append("  %s: the previous Libertadores and Sudamericana winners, one "
                             "match in late February (normally first played in a career's second season)"
                             % cup["name"])
            else:
                lines.append("  %s: the winners of the CAF Champions League and the Confederation Cup, one "
                             "match in late July (first played in a career's second season)" % cup["name"])
            continue
        lines.append("  %s: %d clubs, %s%s" % (
            cup["name"], len(cup["entry"]),
            "%d groups of four, then a knockout of %d" % (cup["groups"], 2 * cup["groups"]) if cup["groups"]
            else "a knockout",
            "; %d of them the winners of a preliminary round of %d clubs, one match a tie"
            % (len(cup["pre"]["ties"]), 2 * len(cup["pre"]["ties"])) if cup.get("pre") else ""))
    if pl.get("conmebol_associations"):
        lines.append("  CONMEBOL association sources (no team ids in the recipe):")
        for a in pl["conmebol_associations"]:
            lines.append("    %s: %d place(s), ranks through %d; %d eligible club(s) from %s%s" % (
                a["name"], a["requested"], a["max_rank"], a["capacity"], a["how"],
                " -- %d requested place(s) unresolved" % a["unresolved"] if a["unresolved"] else ""))
            if a["unresolved"]:
                lines.append("      NOTE: missing ranks stay empty; they are not filled by another CONMEBOL association")
    for note in pl.get("ccup_notes") or []:
        lines.append("  NOTE: " + note)
    own = own_places(pl) + [tuple(e) for e in pl.get("association_access") or []]
    if (pl.get("modern_libertadores_access") != "custom"
            and (any(c["number"] == 9 for c in pl.get("ccups") or [])
                 or any(e[2] in (3, 4, 9) for e in own))):
        sam_names = {p["rid"]: p["name"] for p in pl["leagues"]}
        for a in pl.get("conmebol_associations") or []:
            sam_names[a["source"]] = "%s (association)" % a["name"]
        lines += samerica_lines(own, sam_names, pl.get("ccups") or [])
    for cup in pl.get("home_cups") or []:
        what = {"league": "league cup", "playoff": "playoff, filled on day %d" % cup["opts"]["fill"],
                "super": "super cup in late July",
                "promo": "play-off for a place in the league above, filled on day %d, its winner moved "
                         "at the season's end (fl26chain)" % cup["opts"]["fill"]}
        pre = cup["opts"].get("pre")
        if cup.get("kind") == "grand_final":
            lines.append("  %s: the Apertura's and the Clausura's final winners, %s on day(s) %s; its winner is "
                         "%s's champion (both finals won: champion, no match)"
                         % (cup["name"], "two legs" if cup["legs"] == 2 else "one match",
                            ", ".join(map(str, cup["opts"]["days"])), cup["title"]))
            continue
        if cup.get("final"):
            lines.append("  %s: playoff, filled on day %d, two groups of four on days %s, the winners to "
                         "the final, %s, on day %d" % (cup["name"], cup["opts"]["fill"],
                                                      ", ".join(map(str, cup["opts"]["gdays"])),
                                                      cup["final"]["name"], cup["opts"]["days"][-1]))
            continue
        lines.append("  %s: %s, a %sknockout of %d clubs%s" % (
            cup["name"], "third cup (trophy) of a lower division and the one below it" if cup.get("trophy")
            else what.get(cup["kind"], "pre-season cup in July"),
            "single-match " if cup["opts"].get("like") else "", len(cup["entry"]),
            ", %d of them from a pre-round of %d clubs in late September"
            % (len(pre["entry"]) // 2, len(pre["entry"])) if pre else ""))
    for s in pl.get("game_supers") or []:
        lines.append("  %s: super cup, the champion v the cup winner, %s" % (
            s["name"], "at the end of January (February-December season)" if s["calendar"]
            else "its date follows %s" % SUPER_CUP_LIKE))
        if s["calendar"] and not pl["leagues"]:
            # fl26joindll puts it into the New Year season only when it installs, and it does not
            # install for a world without a league of its own
            lines.append("  NOTE: %s is played only in a world with at least one new league "
                         "(the season module does not start without one)" % s["name"])
    return "\n".join(lines)


# ---- build: tables, squads, splits, world file ----

def club_name(p, k):
    names = p["club_names"]
    if k < len(names) and names[k].strip():
        return names[k].strip()
    return "%s %02d" % (p["name"][:M.NAME_SLOT - 4], k + 1)


def abbr(name, used):
    letters = ascii_letters(name)
    for cand in (letters[:3], letters[:2] + letters[-1:], letters[:1] + letters[-2:]):
        if len(cand) == 3 and cand not in used:
            used.add(cand)
            return cand
    for n in range(1000):
        cand = "%s%02d" % (letters[:1] or "C", n % 100)
        if cand not in used:
            used.add(cand)
            return cand
    return "CLB"


# Country.bin +5 is the country's confederation, in the code Competition.bin +6 uses in its low
# three bits: 2 UEFA, 3 AFC, 4 CONMEBOL, 5 CAF, 6 CONCACAF, 7 OFC (Croatia 2, Japan and the UAE 3,
# Peru 4, Egypt 5, Mexico 6, New Zealand 7). Every league used to be copied from the Premier
# League's row and so came out UEFA wherever it was: a UAE league sat in the Champions League's
# Select Team list and a Peruvian one showed UEFA competitions (Evo-Web, 2026-09-28).
CONFED_OFF, CONFED_MASK = 5, 7
FIRST_OWN_REGION = 29            # regions 0-28 are the game's own, with their own season groups


# FL 2027's own league rows that FL26 does not have: Belgium plays one league at 115 (no 155 regular
# season), on Belgium's slot (Megapack 08.11.: the Challenger Pro League, above=115, sat at the end of
# Europe's leagues, between Belarus and Bosnia)
FL27_SHIPPED_SLOT = {115: 88}


def kickoff_chain(leagues, mine, confed):
    """{rid: kickoff} for the leagues of ours with a slot: a country's leagues one after another,
    by tier and then in the recipe's order (Megapack 08.11.: TFF 3. Lig 1. Grup, under the second
    2. Lig group, came after 2. and 3. Grup, and National 1 Groupe A after B and C -- each followed
    its league above, and leagues after the same slot go in the world file's order). The first of
    a country follows what kickoff_after names; the next follow the one before (a league that
    shares the slot of the one before takes the same kickoff)."""
    by_cty, out = {}, {}
    for n, p in enumerate(leagues):
        if p.get("slot") in (None, fl26world.NO_SLOT):
            continue
        by_cty.setdefault(str(p.get("country")), []).append((int(p.get("tier") or 1), n, p))
    for rows in by_cty.values():
        prev = None
        for _t, _n, p in sorted(rows, key=lambda x: (x[0], x[1])):
            if prev is None:
                out[p["rid"]] = kickoff_after(p, mine, confed)
            elif p["slot"] == prev["slot"]:
                out[p["rid"]] = out[prev["rid"]]
                continue
            else:
                out[p["rid"]] = prev["slot"]
            prev = p
    return out


def kickoff_after(p, mine, confed):
    """the slot league p follows in the Kick Off list: the league above it, else the end of its
    continent's leagues (KICKOFF_AFTER)"""
    up = p.get("above")
    if up:
        q = mine.get(up)
        if q and q.get("slot") not in (None, fl26world.NO_SLOT):
            return q["slot"]
        if up in SHIPPED_SLOT:
            return SHIPPED_SLOT[up]
        if FL27 and up in FL27_SHIPPED_SLOT:
            return FL27_SHIPPED_SLOT[up]
    conf = confed.get(p["country"])
    if conf == 4:
        # after Colombia's own divisions of this world too, so Torneo BetPlay stays next to the
        # Liga BetPlay: the deepest league of the world under the Colombian top division
        at, cur = KICKOFF_AFTER[4], COLOMBIA
        for _ in range(8):
            q = next((q for q in mine.values() if q.get("above") == cur and q is not p
                      and q.get("slot") not in (None, fl26world.NO_SLOT)), None)
            if not q:
                break
            at, cur = q["slot"], q["rid"]
        return at
    return KICKOFF_AFTER.get(conf, KICKOFF_OTHER)


def confederations(base):
    """{flag id: confederation code} from Country.bin"""
    path = os.path.join(base, "Country.bin")
    if not os.path.exists(path):
        return {}
    raw = pesdb.wesys_unpack(open(path, "rb").read())
    out = {}
    for r in pesdb.rows(raw, 1420):
        fid = (int.from_bytes(r[:4], "little") >> 10) & 0x1ff
        if 2 <= r[CONFED_OFF] <= 7:
            out[fid] = r[CONFED_OFF]
    return out


def confed_line(confed):
    """the world file's confed line: each country's confederation, flag id:code, so fl26swiss
    can put a continental champion of ours into the game's own Club World Cup in place of a
    club of the champion's own confederation (0.2.0; until then always an African one)"""
    return "confed " + ",".join("%d:%d" % fc for fc in sorted(confed.items()))


def country_confederations(base):
    """{country name as country_names() gives it: confederation code} -- 2 UEFA, 3 AFC, 4 CONMEBOL,
    5 CAF, 6 CONCACAF, 7 OFC"""
    import mkflags
    cty = mkflags.countries(mkflags.table("Country", [base]))
    conf = confederations(base)
    return {mkflags.title(en): conf[fid] for fid, (en, names) in cty.items()
            if en and fid in conf and mkflags.by_name(cty, en) == fid}


def id_spans(ids):
    """"71578-71587", or "75001-75002, 71580-71587" when a league has ids of its own"""
    out = []
    for t in ids:
        if out and t == out[-1][1] + 1:
            out[-1][1] = t
        else:
            out.append([t, t])
    return ", ".join("%d" % a if a == b else "%d-%d" % (a, b) for a, b in out)

# ---- a new club's money and following (2026-10-08) ----
# Every new club is a copy of the last Team.bin record, so each one had that club's transfer
# budget base (raw 0x34, low 24 bits: the Master League budget is it times the money setting's
# factor) and, missing from the club ranking the game fills at career start (750 clubs at most),
# the top club's following: millions of followers for a third-division side. The NewLife data
# carries no reputation or finance fields, so both go by what a club has on the pitch (the mean
# rough overall of its best eleven) and the division it plays in, on a scale read off the
# shipped clubs: a top-flight eleven of 76 has a base about 11000, of 80 about 90000, of 84
# about 1.4M. The following goes to fl26clubs as world lines "fans <class> <percent> <ids>":
# the ranking class (0..9) a club out of the ranking counts as, and the share of the game's
# figure a lower division keeps.
MONEY_BY_OVR = [(66, 300), (70, 1300), (74, 5500), (76, 11000), (78, 22000), (80, 90000),
                (82, 480000), (84, 1400000)]
MONEY_TIER = [1.0, 0.75, 0.5, 0.35, 0.25]          # division 1, 2, ... (the last for any lower)
MONEY_MIN = 500
MONEY_B = [(86, 1200000), (84, 900000), (82, 300000), (80, 50000), (78, 30000)]   # else 10000
FAME_CLASS = [(84, 8), (82, 7), (80, 6), (79, 5), (78, 4), (77, 3), (76, 2), (75, 1)]
FANS_PCT = [100, 40, 15, 8, 5]
# FL 2027 (07.11.2026): a recipe can give a club its own figures instead ("club_money", keyed
# "<league name>/<k>" or a team id): "budget" the transfer budget base, "followers" the base the
# game keeps at +0x38, "fame" the ranking class 0..9 and "fans" the share of followers (percent)
# of the club's "fans" line. They count for the game's own clubs too: a club of the game takes the
# budget, and the class and share when out of the ranking; it keeps followers of its own.
MONEY_FIELDS = (("budget", 0xffffff), ("followers", 0x7fffff), ("fame", 9), ("fans", 100), ("share", 10000))
# "share" (11.11.2026, FL 2027): the same share as "fans", of 10,000 instead of 100 -- a whole percent
# with fl26clubs' floor of 1,000 left half of a big world's clubs on one figure. It goes to the world as
# "fansx <share> <ids>" next to the club's "fans" line (the percent an older module, and FL 2026, read),
# and fl26clubs also pays the club's broadcasting fee and sponsors by it (never below its wages).


def money_share(m):
    """(percent of the "fans" line, share of 10,000 of the "fansx" line or None) of a club_money entry"""
    sh = m.get("share")
    if not sh:
        return m.get("fans", 100), None
    return max(1, min(100, (sh + 50) // 100)), (sh if FL27 else None)
# B298 (vanni11 30.10.): the game's own clubs a world puts into a league that were in none of the
# game's (the "Other" pools: Zalgiris, HJK, RFS, Hajduk, Ferencvaros...) have no money and no
# following in Team.bin either (base 0, followers 0: 207 clubs of the game). Out of the ranking
# like a new club, they counted as its top class, and the broadcasting fee paid them as better
# than first: Zalgiris bought Endrick for 75M, HJK Estevao for 66M. Such a club gets the new
# clubs' treatment: its money by squad and division, and a "fans" line. A club of the game with
# money of its own keeps it; one with followers but no money (Rakow, Sheriff) gets the money and
# keeps its followers.


def coach_countries(clubs, base):
    """{team id: Country.bin id} of the new clubs whose manager the recipe gives a nationality
    ("club_coach_countries": an id or a country's name per place, "" = the club's country), and
    [problem] for a value that is no country"""
    out, bad, by_name = {}, [], None
    for p in clubs["leagues"]:
        game = game_places(p)
        for k, v in enumerate(p.get("club_coach_countries") or []):
            v = str(v if v is not None else "").strip()
            if not v or k >= len(p.get("teams") or []) or k in game:
                continue
            if v.isdigit():
                out[p["teams"][k]] = int(v)
                continue
            if by_name is None:
                by_name = {nm.casefold(): fid for nm, fid in country_ids(base)}
            fid = by_name.get(v.casefold())
            if fid is None:
                bad.append("manager of %s/%d: no country %r, the club's own taken" % (p["name"], k, v))
            else:
                out[p["teams"][k]] = fid
    return out, bad


def new_club_keys(clubs):
    """{"<league name>/<k>": team id} of the plan's new clubs (lbplayers.apply keys them so)"""
    out = {}
    for p in clubs["leagues"]:
        game = {int(k) for k in (p.get("game_clubs") or {})}
        for k, t in enumerate(p.get("teams") or []):
            if k not in game:
                out["%s/%d" % (p["name"], k)] = t
    return out


def recipe_ordered(filled, clubs):
    """the team ids whose squad order the recipe's players set"""
    team_of = {}
    for p in clubs["leagues"]:
        for k, t in enumerate(p.get("teams") or []):
            team_of["%s/%d" % (p["name"], k)] = t
    out = set()
    for key, c in (filled.get("players") or {}).items():
        if any("order" in ch for ch in (c.get("edits") or {}).values()):
            t = int(key) if str(key).isdigit() else team_of.get(key)
            if t is not None:
                out.add(t)
    return out


def club_strength(rows):
    """the mean rough overall of a squad's best eleven (0 for no squad)"""
    import lbplayers
    lbplayers.SQUAD = SQUAD                # a new club's places: the squads Build makes
    best = sorted((lbplayers.overall(r) for r in rows), reverse=True)[:11]
    return sum(best) / len(best) if best else 0.0


def money_base(q, tier):
    """the transfer budget base of a club of strength q in division tier"""
    import math
    pts = MONEY_BY_OVR
    if q <= pts[0][0]:
        v = pts[0][1]
    elif q >= pts[-1][0]:
        v = pts[-1][1]
    else:
        (x0, y0), (x1, y1) = next((a, b) for a, b in zip(pts, pts[1:]) if a[0] <= q <= b[0])
        v = math.exp(math.log(y0) + (math.log(y1) - math.log(y0)) * (q - x0) / (x1 - x0))
    v *= MONEY_TIER[min(tier, len(MONEY_TIER)) - 1]
    return max(MONEY_MIN, int(round(v / 100.0)) * 100)


def money_refs(filled, clubs):
    """{team id: {"budget", "followers", "fame", "fans"}} of the recipe's "club_money" (keys
    "<league name>/<k>" or a team id), and [problem] for an entry Build cannot use"""
    team_of = {}
    for p in clubs["leagues"]:
        for k, t in enumerate(p.get("teams") or []):
            team_of["%s/%d" % (p["name"], k)] = t
    out, bad = {}, []
    for key, e in (filled.get("club_money") or {}).items():
        t = int(key) if str(key).isdigit() else team_of.get(key)
        if t is None or not isinstance(e, dict):
            bad.append("club_money %r: no such club in the world, left out" % key)
            continue
        v = {}
        for f, top in MONEY_FIELDS:
            x = e.get(f)
            if x is None:
                continue
            if isinstance(x, bool) or not isinstance(x, int) or not 0 <= x <= top or (f in ("fans", "share") and not x):
                bad.append("club_money %r: %s %r is not 0..%d, the estimate taken" % (key, f, x, top))
                continue
            v[f] = x
        if ("fans" in v or "share" in v) and "fame" not in v:
            bad.append("club_money %r: a share of followers needs a class (fame), the estimate taken" % key)
            v.pop("fans", None)
            v.pop("share", None)
        out[t] = v
    return out, bad


def club_money(new_of, pl, db, log=print, game_of=None, money=None, base=None, tiers=None):
    """sets the money of the new clubs (new_of: {id: league or group}) in db's Team.bin by their
    squads and divisions, and of the game's clubs in game_of ({id: league}) that have none of
    their own (B298); money ({id: fields}, money_refs) gives a club, new or of the game, the
    figures the recipe has for it instead. Returns the world's "fans" lines for fl26clubs.
    The squads are db's; a world with no Player.bin of its own (only clubs of the game, no player
    changes: it keeps the game's players) is read from base, the game's tables (#159)"""
    import lbplayers
    lbplayers.SQUAD = SQUAD                # a new club's places: the squads Build makes
    game_of = {t: p for t, p in (game_of or {}).items() if t not in new_of}
    money = money or {}
    tiers = tiers or {}
    if not new_of and not game_of and not money:
        return []
    path = os.path.join(db, "Team.bin")
    raw = bytearray(pesdb.wesys_unpack(open(path, "rb").read()))
    mine = {p["rid"]: p for p in pl.get("leagues") or [] if "rid" in p}
    # #159 (0.3.0): a world of the game's clubs only has no Player.bin of its own, and Build
    # stopped here with "no Player.bin in ...building\common\etc\pesdb"
    own = os.path.exists(os.path.join(db, "Player.bin"))
    squads = lbplayers.Squads(db if own or not base else base)
    groups, fine, n, ng, nr = {}, {}, 0, 0, 0
    for o in range(0, len(raw) - W.T_REC + 1, W.T_REC):
        tid = int.from_bytes(raw[o + W.T_ID:o + W.T_ID + 4], "little")
        p, game, m = new_of.get(tid), False, money.get(tid) or {}
        if p is None:
            p = game_of.get(tid)
            if p is None or struct.unpack_from("<I", raw, o + 0x34)[0] & 0xffffff:
                if m.get("budget") is not None:      # a club of the game with money of its own
                    x = struct.unpack_from("<I", raw, o + 0x34)[0]
                    struct.pack_into("<I", raw, o + 0x34, (x & 0xff000000) | m["budget"])
                    nr += 1
                if "fame" in m:
                    pct, sh = money_share(m)
                    groups.setdefault((m["fame"], pct), []).append(tid)
                    if sh:
                        fine.setdefault(sh, []).append(tid)
                continue
            ng, game = ng + 1, True
        q = club_strength(squads.squad(tid))
        tier = tiers.get(tid) or (1 if p.get("others") else lbplayers.tier_of(p, mine))
        a = m.get("budget", money_base(q, tier)) & 0xffffff
        b = m.get("followers", next((v for z, v in MONEY_B if q >= z), 10000) if tier == 1 else 10000)
        x = struct.unpack_from("<I", raw, o + 0x34)[0]
        struct.pack_into("<I", raw, o + 0x34, (x & 0xff000000) | a)
        x = struct.unpack_from("<I", raw, o + 0x38)[0]
        if not (game and x & 0x7fffff):     # a club of the game keeps followers of its own
            struct.pack_into("<I", raw, o + 0x38, (x & ~0x7fffff & 0xffffffff) | (b & 0x7fffff))
        cls = max(0, next((c for z, c in FAME_CLASS if q >= z), 0) - (tier - 1))
        pct = FANS_PCT[min(tier, len(FANS_PCT)) - 1]
        if "fame" in m:
            cls = m["fame"]
            pct, sh = money_share(m)
            if sh:
                fine.setdefault(sh, []).append(tid)
        groups.setdefault((cls, pct), []).append(tid)
        n += 1
        nr += bool(m)
    open(path, "wb").write(pesdb.wesys_pack(bytes(raw)))
    lines = []
    for (cls, pct), ids in sorted(groups.items()):
        for k in range(0, len(ids), 64):
            lines.append("fans %d %d %s" % (cls, pct, " ".join(str(t) for t in ids[k:k + 64])))
    for sh, ids in sorted(fine.items()):
        for k in range(0, len(ids), 64):
            lines.append("fansx %d %s" % (sh, " ".join(str(t) for t in ids[k:k + 64])))
    if fine:
        log("  a finer followers share, and the season income by it, for %d club(s)" % sum(len(v) for v in fine.values()))
    log("  money and following for %d new club(s), by squad and division" % (n - ng))
    if ng:
        log("  ... and for %d club(s) of the game that had none (B298: in no league of the game)" % ng)
    if nr:
        log("  money from the recipe (club_money) for %d club(s)" % nr)
    return lines


# words a club's name is filed without (FC Augsburg under A): the game's own lists do the same
CLUB_PREFIX = {"fc", "afc", "ac", "as", "sc", "cd", "ca", "cf", "sl", "sv", "vfb", "vfl", "tsg", "fk", "nk",
               "hnk", "gnk", "ks", "sk", "if", "bk", "rc", "rcd", "ud", "sd", "gd", "ogc", "aj", "us", "ss",
               "ssc", "kv", "krc", "kaa", "rsc", "pfc", "cs", "csd", "club", "the", "rb", "scr", "tsv", "fsv",
               "ssv", "sg", "spvgg", "kfc", "fsc", "nac"}


def club_sort_key(name):
    """a club's place A-Z: without the words it is filed without, and with its letters folded as
    ascii_letters folds them (Đakovo under D, Šibenik under S, Ørsted under O): the code points
    put Đ, Š and Ž after Z (HNK Đakovo Croatia came after Vukovar). Only the order of the entries
    changes, never an id"""
    import unicodedata
    words = name.replace(".", " ").split()
    while len(words) > 1 and words[0].casefold() in CLUB_PREFIX:
        words = words[1:]
    txt = unicodedata.normalize("NFKD", "".join(FOLD.get(c, c) for c in " ".join(words)))
    return "".join(c for c in txt if not unicodedata.combining(c)).casefold()


def select_order(order, clubs, name):
    """the recipe's club_order of a league of `clubs` clubs (request #6): its places, each once.
    A place past the league's clubs is dropped (the league lost clubs since it was set)"""
    if not isinstance(order, list):
        raise BuildError("%s: club_order is a list of the clubs' places (from 0)" % name)
    out = []
    for k in order:
        if isinstance(k, bool) or not isinstance(k, int) or k < 0:
            raise BuildError("%s: club_order: %r is not a club's place (0, 1, 2 ...)" % (name, k))
        if k in out:
            raise BuildError("%s: club_order names place %d twice" % (name, k))
        if k < clubs:
            out.append(k)
    return out


def club_order(pl, ents, regs, raw, top_id, log=print):
    """the clubs of our leagues, and of a league of the game a new club joins, entered A-Z: the
    game lists a league's clubs (Select Team, Edit) in entry order, so the clubs of the game
    that came into a league of ours came last, and so did a NewLife club in a refreshed league
    of the game (LaraCroft, AlexRufolo 10.10.). The game's own leagues keep their order.

    A league of ours with a club_order (request #6, FL 2027) has those places first, in that
    order, and the rest after them A-Z. Select Team lists a league's clubs in this entry order:
    the screen's heading builder 0x140c93780 takes the slot's list through 0x141518610 as it is
    (no sort), and fl26clubs.dll serves our slots from the regulation's clubs (+0x170)."""
    name = {int.from_bytes(raw[i + W.T_ID:i + W.T_ID + 4], "little"): text(raw[i + W.T_NAME:i + W.T_NAME + W.T_NAME_LEN])
            for i in range(0, len(raw) - W.T_REC + 1, W.T_REC)}
    leagues = {M.reg_cid(regs, i) for i in range(0, len(regs) - M.REG + 1, M.REG) if regs[i + M.R_TYPE] == 4}
    ours = {p["cid"] for p in pl["leagues"] if p.get("cid") and not p.get("others")}
    first = {p["cid"]: {p["teams"][k]: i for i, k in enumerate(p["club_order"]) if k < len(p.get("teams") or [])}
             for p in pl["leagues"] if p.get("cid") and p.get("club_order")}
    by_cid = {}
    for i in range(0, len(ents) - M.ENT + 1, M.ENT):
        by_cid.setdefault(M.ent_cid(ents, i), []).append(i)
    done = 0
    for cid, rows in by_cid.items():
        team = {i: int.from_bytes(ents[i + M.E_TEAM:i + M.E_TEAM + 4], "little") for i in rows}
        if cid not in ours and not (cid in leagues and any(t > top_id for t in team.values())):
            continue
        rows = sorted(rows, key=lambda i: ents[i + M.E_ORDER])
        rank = first.get(cid) or {}
        want = sorted(rows, key=lambda i: (rank.get(team[i], len(rank)), club_sort_key(name.get(team[i], ""))))
        if want != rows:
            orders = [ents[i + M.E_ORDER] for i in rows]
            for i, o in zip(want, orders):
                ents[i + M.E_ORDER] = o
            done += 1
    if done:
        log("  clubs A-Z in %d league(s)" % done)
    if first:
        log("  clubs in an order of the recipe's in %d league(s)" % len(first))


def write_managers(pl, base, db, raw, min_id, game, world, log=print):
    """Write only the generated world's tables; original-club names are team-specific overrides."""
    overrides = {int(t): e["coach"] for t, e in ((pl.get("edits") or {}).get("clubs") or {}).items()
                 if "coach" in e}
    cpath = os.path.join(base, "Coach.bin")
    if not os.path.exists(cpath):
        if any(overrides.values()):
            raise BuildError("Manager overrides require the source Coach.bin; unpack the game's tables again.")
        with open(os.path.join(db, "Team.bin"), "wb") as f:
            f.write(pesdb.wesys_pack(bytes(raw)))
        return raw
    with open(cpath, "rb") as f:
        craw = f.read()
    coaches = pesdb.wesys_unpack(craw)
    named = {t: (p.get("club_coaches") or [])[k].strip() for p in pl["leagues"]
             for k, t in enumerate(p["teams"])
             if k < len(p.get("club_coaches") or []) and (p["club_coaches"][k] or "").strip()
             and k not in game_places(p)}
    ppath = os.path.join(base, "Player.bin")
    pool = None
    if os.path.exists(ppath):
        with open(ppath, "rb") as f:
            pool = mkcoaches.name_pool(pesdb.wesys_unpack(f.read()))
    nats, bad = coach_countries(pl, base)
    for b in bad:
        log("  " + b)
    add, st = mkcoaches.add_coaches(coaches, bytes(raw), min_id, names=named, pool=pool, nats=nats)
    try:
        coaches, teams, clones = mkcoaches.rename_coaches(coaches + add, bytes(raw), overrides)
    except ValueError as e:
        raise BuildError(str(e)) from e
    # Coach portraits are keyed by ID outside Coach.bin. Copy the visible source portrait for clones.
    if clones:
        from mkcatflags import Source
        source = Source(game, world)
        try:
            for new_id, old_id in clones.items():
                rel = "common/render/symbol/coach/coach_%d.png"
                picture = source.find(rel % old_id)
                if picture:
                    target = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(db))),
                                          *(rel % new_id).split("/"))
                    os.makedirs(os.path.dirname(target), exist_ok=True)
                    shutil.copyfile(picture, target)
                else:
                    log("  manager %d: source portrait %d unavailable; use Manager picture to supply one"
                        % (new_id, old_id))
        finally:
            source.close()
    with open(os.path.join(db, "Coach.bin"), "wb") as f:
        f.write(pesdb.wesys_pack(coaches, craw[:3]))
    with open(os.path.join(db, "Team.bin"), "wb") as f:
        f.write(pesdb.wesys_pack(teams))
    log("  %d managers; %d shared managers copied" % (st["added"], len(clones)))
    return bytearray(teams)


def check_newlife_runtime(recipe, base):
    if not NewLifeRuntime.expected_policy(recipe):
        return
    import mkflags, lbplayers      # one line: test_squad_places reads every "import lbplayers" as a squad step
    countries = {str(fid) for fid in mkflags.countries(mkflags.table("Country", [base]))}
    db = lbplayers.Squads(base)
    def native_matches(target, name):
        pid = int(target)
        return pid in db.index and lbplayers.same_player(name, db.name(pid))
    try:
        NewLifeRuntime.check_recipe(recipe, valid_countries=countries, native_matches=native_matches)
    except ValueError as e:
        raise BuildError(str(e)) from e


def build(pl, base, game, replace=False, log=print, before_full=None, on_ledger=None, keep_old=None,
          before_swap=None):
    settings = pl.get("settings") or {}
    runtime_recipe = {k: v for k, v in settings.items() if k in ("newlife_safety", "newlife_requirements", "newlife_game")}
    runtime_recipe.update({k: pl.get(k) for k in ("leagues", "others", "players")})
    check_newlife_runtime(runtime_recipe, base)
    for notice in NewLifeRuntime.notices(runtime_recipe):
        log(notice)
    required =((pl.get("settings") or {}).get("newlife_requirements") or {}).get("min_game")
    if required:
        try:
            Catalog.check_game(game, required)
        except ValueError as e:
            raise BuildError(str(e)) from e
    require_competition_runtime(pl)
    check_concacaf_champions(pl)
    check_concacaf_runtime(pl)
    flpaths.use_game(game, siderdir.find(game))   # the exe readers (caltab, region headings) look here
    use_game(game)                                # the caps of that game: Mod Studio builds in a new process
    if (pl.get("concacaf") or {}).get("modules", {}).get("caribbean_cup"):
        fl27_only("Caribbean Cup", "the Caribbean Cup runtime")
    if any(cup.get("ready") for cup in (pl.get("concacaf_integration") or {}).get("access", {}).values()):
        fl27_only("CONCACAF", "the explicit qualification runtime")
    use_squad(pl)                                 # World options > Players per new club
    out = os.path.join(siderdir.find(game), "livecpk", pl["world"])
    if os.path.exists(out):
        if not replace:
            raise BuildError("%s exists -- build with replace to rebuild it" % out)
        if not os.path.exists(os.path.join(out, MARK)):
            if not os.path.exists(os.path.join(out, EDITED)):
                raise BuildError("%s was not made by the league builder (no %s) -- left alone" % (out, MARK))
            # 27.11.2026 (LONGBOX exe test): what a Remove of an editable world left (its mark and 8278
            # files of Asset, no world file) is Mod Studio's own: Build went no further with "was not
            # made by the league builder" until the folder was taken away by hand. Built over, as a
            # world is (swap_in: the old folder goes into the backup or away)
            log("%s: only part of the world is there (no %s, Mod Studio's %s mark): built again over it"
                % (out, MARK, EDITED))
    tmp = out + ".building"
    conf_logos_kept(pl, out)
    laps, clock = [], [time.time()]
    if replace and os.path.exists(out):
        learn_club_keys(out)                      # the clubs' key hashes of the last Build (this code's)
    key, key_nk, key_ns, key_nn = input_keys(pl, base, game)
    if replace and os.path.exists(out) and pictures_only(pl, base, game, out, key, log, key_nk, key_ns, key_nn):
        try:
            if is_live(pl["world"], game):
                switch_on(pl["world"], game, log, redraw=True)
        finally:
            _WRITTEN_PLAN.clear()
        return out
    if before_full:
        # 26.11.2026: Mod Studio's copy of an edited world (apart.py) -- only for a full Build, which
        # changes all of it; pictures_only changes no more than the pictures and kits it names
        before_full()
    # 18.11.2026 evening (rowkeep.py): a world shared before keeps that version's competition rows
    ledger = ledger_of(pl)
    layout = prev_layout(pl, ledger, out, log)

    def lap(what):
        # 17.10.: where a Build's minutes go (a tester waited 20+ min to swap one cup's picture)
        now = time.time()
        laps.append("%s %d s" % (what, round(now - clock[0])))
        clock[0] = now

    if os.path.exists(tmp):
        shutil.rmtree(tmp)
    db = os.path.join(tmp, "common", "etc", "pesdb")
    os.makedirs(db)

    comp, regs, ents = (M.load(base, n) for n in
                        ("Competition.bin", "CompetitionRegulation.bin", "CompetitionEntry.bin"))
    raw = bytearray(pesdb.wesys_unpack(open(os.path.join(base, "Team.bin"), "rb").read()))
    nteam = len(raw) // W.T_REC
    have = {int.from_bytes(raw[i * W.T_REC + W.T_ID:i * W.T_REC + W.T_ID + 4], "little") for i in range(nteam)}
    top_id = max(have)
    clash = id_mask_clash(have)                 # B63: ids the game would take for a game club's
    top_alt = max(int.from_bytes(raw[i * W.T_REC + W.T_ALT:i * W.T_REC + W.T_ALT + 4], "little") for i in range(nteam))
    proto = raw[(nteam - 1) * W.T_REC:nteam * W.T_REC]
    made, own, used_abbr, added = 0, 0, set(), []
    abbr_of_country = {}                      # country -> the short names its new clubs have
    confed = confederations(base)
    calendar_regions = {p["region"] for p in pl["leagues"] if p.get("calendar")}
    mine = {t for p in pl["leagues"] for t in p.get("club_ids") or [] if t}
    have |= mine                               # a club id of the recipe's own is nobody else's

    # clubs of the game in our leagues (game_club_checks): a club that plays somewhere in the
    # game hands every place it has there -- league, cups, continental -- to the club named to
    # take it, a club of the game in no competition or a new one made here, so no competition
    # of the game changes size; then it is entered in our league alone. The world file's nopool
    # line keeps them (and a club taking a league place) out of the game's other-clubs pools.
    game_row = {int.from_bytes(raw[i * W.T_REC + W.T_ID:i * W.T_REC + W.T_ID + 4], "little"): i * W.T_REC
                for i in range(nteam)}
    nopool = []
    # a NewLife club's id is pinned by plan() (newlife_tids) and sits just above the game's, so
    # every id handed out here steps round those: the club taking a game club's places once got
    # a NewLife club's id, the two shared one squad record and Build stopped on "57 players -- a
    # club has at most 40" (Discord, rwee and capital030, 0.1.8)
    others = pl.get("others") or []
    nl_ids = {t for p in pl["leagues"] + others for t in (p.get("newlife_tid") or {}).values()}
    # a new club's id from the last Build (plan: prev_teams): kept when it is still free, and no
    # other new club counts up into one (audit 12.10.: a league added in front moved them all)
    pins_all = {t for p in pl["leagues"] + others for t in (p.get("prev_teams") or [])
                if t and top_id < t <= CLUB_ID_MAX and t not in nl_ids and t not in mine}

    # the team ids of the leagues the recipe left out (away_leagues): no other new club counts up
    # into one while an id is free past them, so a league added again finds its own (B287)
    away_tids = {t for q in pl.get("away_leagues") or [] for t in q.get("teams") or []
                 if isinstance(t, int) and top_id < t <= CLUB_ID_MAX} - pins_all - nl_ids - mine

    # ids an earlier Build gave a club that has none of them now: not handed to another club while
    # a free id is left (used_tids), exactly as the away leagues' are
    away_tids |= {t for t in pl.get("retired_tids") or []
                  if isinstance(t, int) and top_id < t <= CLUB_ID_MAX} - pins_all - nl_ids - mine
    moved = pl.get("prev_clubs") or {}
    swap_pins = pl.get("prev_swaps") or {}
    now_names = {}
    for q in pl["leagues"] + others:
        for x in q.get("club_names") or []:
            x = str(x or "").strip().lower()
            if x:
                now_names[x] = now_names.get(x, 0) + 1

    def pinned_tid(p, k):
        """the id the last Build gave this club: by its name in its league; a club that came from
        another league of the world, by its name there (one club of that name then and now); a
        club renamed where it stands -- the name its place had is in the world no more -- keeps
        its place's id (pop1806, 14.11.2026: every renamed club of a pack got a new id, and what
        people had made for the old one was lost)"""
        prev, names = p.get("prev_teams") or [], p.get("prev_names") or []
        cur = [str(x or "").strip().lower() for x in (p.get("club_names") or [])]
        nm = cur[k] if k < len(cur) else ""
        old = (names[k:k + 1] or [""])[0]
        if nm and nm in names:
            j = names.index(nm)
        elif nm:
            t = moved.get(nm) if now_names.get(nm) == 1 else None
            if t in pins_all and t not in have:
                return t
            j = k if old and not now_names.get(old) else None
        else:
            j = k if not old else None
        t = prev[j] if j is not None and j < len(prev) else None
        return t if t in pins_all and t not in have else None
    if any(game_places(p) for p in pl["leagues"]):
        info = game_info(base)
        for p in pl["leagues"]:
            for at, g in sorted(game_places(p).items()):
                sw, tid = g.get("swap"), g["id"]
                if isinstance(sw, dict):
                    r = bytearray(proto)
                    # review 18.11.2026: the id it had at the last Build; else one no club of the world
                    # has or had (pins_all, away_tids: the leagues left out and the ids retired)
                    sid = swap_pins.get(str(tid))
                    if not (isinstance(sid, int) and top_id < sid <= CLUB_ID_MAX and sid not in have
                            and sid not in nl_ids and sid not in clash and sid not in mine):
                        sid = top_id + 1 + own
                        own += 1
                        while sid in have or sid in nl_ids or sid in clash or sid in pins_all or sid in away_tids:
                            sid = top_id + 1 + own
                            own += 1
                    if sid > CLUB_ID_MAX:
                        raise BuildError("no team ids left up to %d" % CLUB_ID_MAX)
                    have.add(sid)
                    r[W.T_ID:W.T_ID + 4] = sid.to_bytes(4, "little")
                    r[W.T_ALT:W.T_ALT + 4] = (top_alt + 1 + made).to_bytes(4, "little")
                    M.put(r, W.T_NAME, sw["name"], W.T_NAME_LEN)
                    short = abbr(sw["name"], used_abbr)
                    r[W.T_ABBR:W.T_ABBR + W.T_ABBR_LEN] = short.ljust(W.T_ABBR_LEN, bytes(1).decode()).encode("ascii")
                    added.append(r)
                    made += 1
                    g["swap_id"], g["swap_abbr"] = sid, short
                else:
                    g["swap_id"] = sw or None
                nopool.append(tid)
                # #60: the game files a club into an "Other ..." group by a nibble of its own record,
                # at boot, whatever the competitions say -- so a moved club showed up there as well
                raw[game_row[tid] + T_POOL] &= 0x0f
                kept = sorted(set(info["entries"].get(tid) or []) & CONTINENTAL_CIDS) if g.get("keep") else []
                if kept:
                    log("  %s keeps its place in %s" % (info["clubs"][tid][0],
                                                       ", ".join(info["comp_names"].get(c, str(c)) for c in kept)))
                if g["swap_id"]:
                    # a pre-season tournament the club taking the place already plays stays the
                    # moved club's (no club twice in one competition)
                    skip = set(CONTINENTAL_CIDS if g.get("keep") else ()) | (
                        set(info["entries"].get(g["swap_id"]) or []) & info["friendly_cids"])
                    n = swap_entries(ents, tid, g["swap_id"], skip)
                    played_league = any(c in info["league_cids"] for c in info["entries"].get(tid) or [])
                    if played_league and not isinstance(sw, dict):
                        nopool.append(g["swap_id"])
                        raw[game_row[g["swap_id"]] + T_POOL] &= 0x0f
                    log("  %s moves to %s; %s takes its %d place(s) in %s"
                        % (info["clubs"][tid][0], p["name"],
                           sw["name"] if isinstance(sw, dict) else info["clubs"][g["swap_id"]][0], n,
                           ", ".join(game_club_where(info, tid, g.get("keep")))))
                elif kept:
                    log("  %s moves to %s" % (info["clubs"][tid][0], p["name"]))
                elif set(info["entries"].get(tid) or []) & info["friendly_cids"]:
                    log("  %s moves to %s and keeps its place in the pre-season tournament"
                        % (info["clubs"][tid][0], p["name"]))
                else:
                    log("  %s (in no competition of the game) moves to %s" % (info["clubs"][tid][0], p["name"]))

    new_of = {}                                        # every new club's id: its league (or group)
    import lbgamestadiums as G
    picked_stadiums = {}

    def stadium_picks(p):
        """[game stadium id] of league (or group) p's clubs; [] when the recipe keeps the old way"""
        if pl.get("game_stadiums") is False:
            return []
        if id(p) not in picked_stadiums:
            n = int(p.get("clubs") or len(p.get("teams") or []) or 0)
            picked_stadiums[id(p)] = p["game_stadiums"] = G.league(
                n, p.get("tier") or 1, p.get("country"), confed, G.fixed_of(pl, p))
        return picked_stadiums[id(p)]

    def new_club(p, k):
        """a new club's Team.bin record, the k-th of league (or group) p: [record, id, abbr]"""
        nonlocal own, made
        r = bytearray(proto)
        ids = p.get("club_ids") or []
        nl = (p.get("newlife") or {}).get("clubs") or []
        key = nl[k] if k < len(nl) else None
        category = newlife_key_kind(key)
        if category is None and (isinstance(key, bool) or key not in (None, "", 0, "0")):
            raise BuildError(f"Unsupported NewLife club ID {key!r} in {p['name']}.")
        if k < len(ids) and ids[k]:
            tid = ids[k]                   # checked by plan(): free, in the block
        elif category is not None:
            cid = Catalog.decimal(key)
            # 0.1.8 (#90 / #88): a NewLife Database club gets a world id of its own, the one
            # plan() gave it; the NewLife id is only how the recipe names the club
            mapping = p.get("newlife_tid") or {}
            tid = mapping.get(cid, mapping.get(str(cid)))
            if tid is None:
                raise BuildError("%s, club %d: no world id for the NewLife club %d"
                                 % (p["name"], k + 1, cid))
        elif pinned_tid(p, k):
            tid = pinned_tid(p, k)
        else:
            tid = top_id + 1 + own
            own += 1
            while tid in have or tid in nl_ids or tid in pins_all or tid in clash or tid in away_tids:    # a NewLife club's pinned id may sit lower
                tid = top_id + 1 + own
                own += 1
            if tid > CLUB_ID_MAX and away_tids:
                # no id left past the away leagues' own: they are given out after all, from the start
                log("  team ids: %d of the left-out leagues' ids are given to new clubs (no other was free)"
                    % len(away_tids))
                away_tids.clear()
                own = 0
                tid = top_id + 1 + own
                own += 1
                while tid in have or tid in nl_ids or tid in pins_all or tid in clash:
                    tid = top_id + 1 + own
                    own += 1
            if tid > CLUB_ID_MAX:
                raise BuildError("no team ids left up to %d" % CLUB_ID_MAX)
        have.add(tid)
        new_of[tid] = p
        r[W.T_ID:W.T_ID + 4] = tid.to_bytes(4, "little")
        r[W.T_ALT:W.T_ALT + 4] = (top_alt + 1 + made).to_bytes(4, "little")
        M.put(r, W.T_NAME, club_name(p, k), W.T_NAME_LEN)
        # the club's country is its league's: the clone is Selangor FC, so without this every
        # new club, and its manager (mkcoaches takes the club's), was Malaysian (Amir, FK Sloboda)
        c = struct.unpack_from("<H", r, T_COUNTRY)[0]
        struct.pack_into("<H", r, T_COUNTRY, (c & ~(0x1ff << 2)) | ((p["country"] & 0x1ff) << 2))
        mine = (p.get("club_abbrs") or [])[k:k + 1]
        # two clubs of one country given the same short name (Pontevedra, Ponferrada: PON) meet
        # in its leagues and cups and would read the same on the scoreboard: the second one gets
        # one of its own. Clubs of two countries may share one (CHA in China and in Iran).
        taken = abbr_of_country.setdefault(p["country"], set())
        if mine and mine[0].strip() and short_name(mine[0]) not in taken:
            short = short_name(mine[0])
            used_abbr.add(short)
        else:
            if mine and mine[0].strip():
                log("  %s: the short name %s is taken in the country, %s gets its own"
                    % (p["name"], short_name(mine[0]), club_name(p, k)))
            short = abbr(club_name(p, k), used_abbr | taken)
            used_abbr.add(short)
        taken.add(short)
        r[W.T_ABBR:W.T_ABBR + W.T_ABBR_LEN] = short.ljust(W.T_ABBR_LEN, bytes(1).decode()).encode("ascii")
        # its home stadium: one of the game's (lbgamestadiums), not Selangor FC's Stadio Nazionale
        # for all of them (0.2.5)
        sids = stadium_picks(p)
        if pl.get(membership.PLAN_FIELD):
            target_tier = membership.target_tier(pl, p, k)
            if target_tier is not None and k not in G.fixed_of(pl, p):
                sids = list(sids)
                sids[k] = G.league(1, target_tier, p["country"], confed)[0]
        if k < len(sids):
            r[G.T_STADIUM], r[G.T_STADIUM + 1] = sids[k], 0
        added.append(r)
        made += 1
        return r, tid, r[W.T_ABBR:W.T_ABBR + W.T_ABBR_LEN].split(bytes(1))[0].decode("ascii")

    unlink_new_below_old(pl, layout, (ledger or {}).get("version"), log)
    for p in pl["leagues"]:
        teams, p["abbrs"] = [], []
        gp = game_places(p)
        for k in range(p["clubs"]):
            if k in gp:
                tid = gp[k]["id"]
                o = game_row[tid]
                teams.append(tid)
                p["abbrs"].append(text(raw[o + W.T_ABBR:o + W.T_ABBR + W.T_ABBR_LEN]))
                continue
            _r, tid, short = new_club(p, k)
            teams.append(tid)
            p["abbrs"].append(short)
        p["teams"] = teams
        M.add_league(comp, regs, ents, p["cid"], p["rid"], M.enc_region(p["region"]), p["name"],
                     "FL_%03d_LEAGUE" % p["rid"], teams, quiet=True, tier=p["tier"])
        conf = confed.get(p["country"])
        # ... except a league of our own regions (29 and up) that plays August to May. The
        # season-end filter 0x141365c50 wants UEFA in July for the region group fl26augseason
        # gives ours, and a league it passes over is neither closed nor let into the next
        # season: a Peruvian first division coded CONMEBOL promoted nobody, and an Egyptian,
        # Moroccan or Venezuelan league on its own played no second season at all (door "no",
        # 2026-09-29). The League Info icons come from the world file's conf= instead. A
        # February-December country is closed at New Year and keeps its own code.
        if conf and p["region"] >= FIRST_OWN_REGION and p["region"] not in calendar_regions:
            conf = None
        if conf:
            co = len(comp) - M.COMP + M.FLAG_OFF          # the row add_league just appended
            comp[co] = (comp[co] & ~CONFED_MASK) | conf
        rows = {u16(regs, i * M.REG + M.R_ID): i for i in range(len(regs) // M.REG)}
        o = rows[p["rid"]] * M.REG
        g = regs[o:o + M.REG]
        if p.get("cup_all"):
            # the bracket is the whole field: 44 left a field of 32 or fewer without its
            # first round's byes, as 22 on 44 did (#74)
            co = rows[p["cup"]] * M.REG + M.R_TEAMS
            regs[co] = (regs[co] & 0xc0) | p["cup_all"]
        if p.get("cup_join"):
            # the same for a shipped cup topped up from this division (B228): the Coupe de
            # France's own 36 (bracket 18) would leave the clubs past it with no round to play
            co = rows[p["cupfield"][0]] * M.REG + M.R_TEAMS
            regs[co] = (regs[co] & 0xc0) | p["cup_join"]
        if p["above"]:
            po = rows[p["above"]] * M.REG
            # the child takes its parent's calendar shape, as deepen.py does, then its own
            # division and legs; the link is written both ways
            struct.pack_into("<I", g, 0x10, struct.unpack_from("<I", regs, po + 0x10)[0])
            M.set_tier(g, p["tier"])
            # GitHub #98: of a set of groups only one is linked (group_sets); fl26chain.dll moves
            # the others' clubs from the world file's gset line
            if p.get("link", True):
                g[R_ABOVE:R_ABOVE + 2] = p["above"].to_bytes(2, "little")
                regs[po + M.R_BELOW:po + M.R_BELOW + 2] = p["rid"].to_bytes(2, "little")
        rules = int.from_bytes(g[0x10:0x14], "little")
        rules = (rules & ~(LEGS_MASK << LEGS_SHIFT)) | (p["legs"] << LEGS_SHIFT)
        g[0x10:0x14] = rules.to_bytes(4, "little")
        regs[o:o + M.REG] = g
        log("  %-26s reg %d, %d clubs %s%s" % (p["name"], p["rid"], len(teams), id_spans(teams),
                                             ", %d of them the game's" % len(gp) if gp else ""))

    # clubs in no league: the game files a club into an "Other ..." group by the nibble at T_POOL,
    # at boot, with no competition behind it -- as its own Dynamo Kyiv or Wydad Casablanca
    for p in others:
        p["teams"], p["abbrs"] = [], []
        for k in range(p["clubs"]):
            r, tid, short = new_club(p, k)
            r[T_POOL] = (r[T_POOL] & 0x0f) | (p["others"] << 4)
            p["teams"].append(tid)
            p["abbrs"].append(short)
        log("  %-26s %d club(s) in no league, %s %s" % (p["name"], len(p["teams"]),
                                                       OTHERS_NAMES[p["others"]], id_spans(p["teams"])))
        if p["others"] == OTHERS["europe"]:
            # B167 (19.10.2026): Cup mode filled the Champions League's last places from Other
            # European teams, and with the game's own such clubs moved into leagues, three Croatian
            # village clubs of a "no league" group were all that was left there
            log("  NOTE: Cup mode can put these clubs in the Champions League (it fills the last places "
                "from Other European teams); for small clubs choose Classic Teams")
    clubs = dict(pl, leagues=pl["leagues"] + others)    # every new club, for what goes by club
    if added and pl.get("game_stadiums") is not False:
        used = {}
        for r in added:
            used[r[G.T_STADIUM]] = used.get(r[G.T_STADIUM], 0) + 1
        log("  game stadiums: %d new club(s) at %d of the game's stadiums (%s)" % (
            len(added), len(used), ", ".join("%s %d" % (G.name(s), n)
                                             for s, n in sorted(used.items(), key=lambda x: -x[1])[:5])))

    # the new clubs go in in id order, as the shipped ones are
    for r in sorted(added, key=lambda r: int.from_bytes(r[W.T_ID:W.T_ID + 4], "little")):
        raw += r
    apply_edits(pl.get("edits") or {}, raw, regs, log, game_league_edits(pl))
    swaps = (pl.get("edits") or {}).get("swaps") or []
    if swaps:                                          # two clubs of the game's leagues trade places
        info = game_info(base)
        for a, b in ((int(x), int(y)) for x, y in swaps):
            na, nb = exchange_entries(ents, a, b)
            log("  %s (%s) and %s (%s) swap leagues: %d and %d place(s)"
                % (info["clubs"].get(a, (a,))[0], info["league_of"].get(a, "?"),
                   info["clubs"].get(b, (b,))[0], info["league_of"].get(b, "?"), na, nb))
    active_membership = pl.get(membership.PLAN_FIELD)
    if active_membership:
        try:
            active_membership = membership.bind(active_membership, pl)
        except membership.Error as e:
            raise BuildError(str(e)) from e
    if active_membership:
        try:
            membership.apply_entries(active_membership, ents)
        except membership.Error as e:
            raise BuildError(str(e)) from e
        pl[membership.PLAN_FIELD] = active_membership
        for move in active_membership["movements"]:
            log("  membership: %s -> %s, team %d%s"
                % (move["from"]["name"], move["to"]["name"], move["team_id"],
                   ": " + move["reason"] if move.get("reason") else ""))
    # B65: a club with a league place is in no "Other ..." group, however it got there -- moved
    # (game_places, above), renamed or swapped by the edits, or a place the tables filed there
    gl = game_leagues(base)
    cids = {c for _r, c, _n, _t in gl} - friendly_cids(gl) | {p["cid"] for p in pl["leagues"]}
    cleared = [t for t in clear_league_pools(raw, ents, cids) if t not in nopool]
    if cleared:
        nopool += cleared
        log("  %d club(s) with a league place out of the game's other-clubs groups" % len(cleared))
    raw = write_managers(clubs, base, db, raw, top_id + 1, game, out, log)
    lineups, donors = {}, {}
    wanted = club_formations(clubs)
    if wanted:
        import mktactics
        donors = {t: formation_club(base, f) for t, f in wanted.items()}
        trows, tforms, _h = mktactics.read(base)
        shown = mktactics.add(trows, tforms, donors)[2]      # written once the squads are known
        lineups = {t: mktactics.roles(places) for t, places in shown.items()}
        log("  formations for %d clubs" % len(shown))
    club_order(pl, ents, regs, raw, top_id, log)
    if active_membership:
        membership.capture_effective(active_membership, ents)
    with contextlib.redirect_stdout(io.StringIO()):
        M.write_tables(tmp, comp, regs, ents)
    lap("clubs and tables")

    import lbplayers
    lbplayers.SQUAD = SQUAD                # a new club's places: the squads Build makes
    import fillernames
    # a filler's name fits the flag next to him: Country.bin's id (the player's Nationality)
    # mapped to a region. No Country.bin: every filler gets a name from the world pool.
    nation_region = fillernames.country_regions(base)
    log("  squads: filling them (a big world takes some minutes)")   # 0.2.4: the window says where Build is
    if "conmebol" in ((pl.get("settings") or {}).get("country_rules") or []):
        # 28.11.2026 (tools/conmebol/squads.py): the collector's real squads and made-up ones for the new clubs that have none, before the placeholders
        try:
            from conmebol import squads as _cm_squads
            clubs["players"] = pl["players"] = pl.get("players") or {}
            _cm_squads.fill(clubs, base, log)
        except ImportError as e:
            log("  conmebol squads not made (%s)" % e)
    try:
        filled = dict(clubs, players=lbplayers.fill_newlife(clubs, base, log))   # the plan kept as it was
        if active_membership:
            membership.prepare_players(filled, pl, base, active_membership)
        filled["players"] = lbplayers.fill_tiers(filled, base, log)
        filled["players"] = lbplayers.fill_youth(filled, log)
    except lbplayers.Error as e:
        raise BuildError(str(e))
    lap("squads")
    # 17.11.2026 (idledger.py): a world with an id ledger keeps the player ids of its last SHARED
    # version, not of the last Build on this PC -- a career of that version holds them
    for t in pl.pop("id_notes", None) or []:     # idledger.find: ledgers left out, one taken from a zip
        log("  " + t)
    SPENT["rids"] = set((pl.get("id_spent") or {}).get("rids") or [])
    SPENT["cids"] = set((pl.get("id_spent") or {}).get("cids") or [])
    own = True
    if ledger is not None:
        last = dict(ledger.get("players") or {})
        log("  ids: pinned to the id ledger of %s (%s)" % (ledger.get("version"), pl["id_ledger"]))
        last, local = with_local_ids(last, last_build_ids(game, pl["world"]))
        if local:
            log("  ids: %d players added since %s keep the id the last Build on this PC gave them"
                % (local, ledger.get("version")))
    else:
        last = last_build_ids(game, pl["world"])
        own = bool(last)
        last = last or twin_build_ids(game, pl["world"], clubs, log)
    # the players' ids go with their clubs' team ids, not with a place in a league (follow_tids)
    last, same_clubs = follow_tids(with_away(last), pl.get("prev_club_keys") if own else None, club_tids(pl))
    last = follow_clubs(last, club_newlife(clubs))
    try:
        retired = {int(x) for x in last.get("retired") or [] if lbplayers.PID_MAX >= int(x) > 0}
    except (TypeError, ValueError):
        retired = set()
    # 24.11.2026: the ids a pinned id ledger gives the world's own players -- a new club's, or one
    # added to a club of the game ("+n"); a player of a game club keyed by his own id is the game's.
    # A player a game update put on one of them is left out (lbplayers.apply, took)
    took = set()
    if ledger is not None:
        for club, ks in (last.get("clubs") or {}).items():
            for key, pid in (ks or {}).items() if isinstance(ks, dict) else ():
                if str(club).isdigit() and not str(key).startswith("+"):
                    continue
                if str(pid).isdigit():
                    took.add(int(pid))
    have = len(pesdb.wesys_unpack(open(os.path.join(base, "Player.bin"), "rb").read())) // 312
    # 0.2.4: the placeholder squads and the recipe's players go in with room to spare, and only the
    # finished table has to fit PLAYER_CAP: the placeholders a NewLife squad replaced are deleted
    # at the end of apply, so a world of 1212 new clubs (the Modpack, 60488 players when done)
    # passed the cap halfway and stopped (exe test 14.10.). When the finished table does not fit,
    # the squads get smaller by what is over, and the players go in again.
    per = squad_size(have, made) if made else 0
    per = SQUAD if made and filled.get("players") else per
    # B264 (Risto 28.10., M2400E with 20 more leagues): the passes were cut at four, and each
    # pass's guess came short again (30, 25, 24, 23: 145 over), when squads of 22 would have fit.
    # Each pass makes the squads smaller (smaller_squads returns less than per) and never below
    # SQUAD_FIT, so they all end, and only a world that does not fit even then is refused.
    for attempt in range(SQUAD_MAX - SQUAD_FIT + 2):
        if made:
            import mkplayers
            for n in ("Player.bin", "PlayerAssignment.bin"):
                if os.path.exists(os.path.join(db, n)):
                    os.remove(os.path.join(db, n))
            said = call(mkplayers, ["--base", base, "--out", tmp, "--per", per, "--cap", have + made * per])
            cut = squads_cut(said)
            if cut:
                # mkplayers fills the clubs in id order and stops at the cap without a word of its
                # own in the log; the clubs after it had no players at all (B28, the Modpack: 80 of
                # 1212 clubs): stop here instead of writing a world the game crashes in
                raise BuildError("%d new clubs, but the player table (%d) has room for squads of %d for %d of "
                                 "them: fewer clubs or smaller squads, else the last %d clubs have no players and "
                                 "the game crashes when one is picked"
                                 % (cut[1], PLAYER_CAP, per, cut[0], cut[1] - cut[0]))
            log("  squads of %d for %d clubs" % (per, made) + ("" if per == SQUAD else
                " (%d new clubs: %d players each would pass the %d player records)" % (made, SQUAD, PLAYER_CAP)))
        faces, ids, portraits, picked, fillers = [], {}, [], {}, set()
        gone = set(retired)                            # apply adds the ids of the players who left
        log("  players: writing them into the tables")
        try:
            lbplayers.apply(lbplayers.plain_copy(filled), base, db, PLAYER_CAP + made * SQUAD, log, faces,
                            lineups=lineups, ids=ids, portraits=portraits,
                            prev=last.get("clubs"), prev_names=last.get("names"),
                            formations=formations(base), picked=picked,
                            prev_people=last.get("people"), retired=gone, same_clubs=same_clubs,
                            took=took, nation_region=nation_region, fillers=fillers)
        except lbplayers.Error as e:
            raise BuildError(str(e))
        pb = os.path.join(db, "Player.bin")
        n = len(pesdb.wesys_unpack(open(pb, "rb").read())) // 312 if os.path.exists(pb) else have
        if n <= PLAYER_CAP:
            break
        # 17.10. (Vicentico, the Modpack: 4 passes of ~60000 players, 20+ min): what is over is taken
        # off the squads the pass made, not spread over every new club -- a club whose squad is
        # shorter than per gives nothing up, so (over / clubs) came short and the next pass was
        # over again. Each new club keeps min(its squad, the new size): one more pass, as a rule.
        nxt = smaller_squads(lbplayers.squad_counts(db, new_of).values(), n - PLAYER_CAP, per) if made else None
        if nxt is None:
            raise BuildError("the player table is full: the world has %d players, the game takes %d -- fewer "
                             "clubs or smaller squads" % (n, PLAYER_CAP))
        log("  the finished world has %d players, %d more than the game takes: squads of %d instead"
            % (n, n - PLAYER_CAP, nxt))
        per = nxt
    else:
        raise BuildError("the player table is full: the world has %d players, the game takes %d -- fewer "
                         "clubs or smaller squads" % (n, PLAYER_CAP))
    # 0.2.4: the tactics go in once the squads are known: a new club with no formation in the
    # recipe gets the one its squad fits (lbplayers.pick_formation), not the engine's fixed
    # 4-2-3-1 -- every club of the Modpack played 4-2-3-1. The recipe's formations stand.
    if donors or picked:
        import mktactics
        mktactics.write(base, db, {**donors, **{t: e["club"] for t, e in picked.items()}})
    if picked:
        import collections
        used = collections.Counter(e["label"] for e in picked.values())
        log("  formations picked for %d clubs from their squads (%s)"
            % (len(picked), ", ".join("%s: %d" % fc for fc in sorted(used.items(), key=lambda kv: (-kv[1], kv[0])))))
    # B298: the game's clubs in the world's leagues, for the ones with no money of their own
    game_of = {e["id"]: p for p in (pl.get("leagues") or []) + (pl.get("others") or [])
               for e in game_places(p).values() if isinstance(e.get("id"), int)}
    money, bad = money_refs(filled, clubs) if FL27 else ({}, [])
    if filled.get("club_money") and not FL27:
        log("  club_money: the recipe's money for its clubs is for FL 2027, left out")
    for b in bad:
        log("  " + b)
    tiers = membership.tier_overrides(active_membership) if active_membership else None
    fans = club_money(new_of, pl, db, log, game_of, money, base, tiers)
    if os.path.exists(os.path.join(db, "Player.bin")):   # a world of cups only keeps the game's players
        lbplayers.sign_keepers(db, log)
        lbplayers.line_up(db, base, recipe_ordered(filled, clubs), log)
        # the captain and set-piece takers the recipe names (players[club]["roles"]); the clubs it
        # names keep them, set_roles below then leaves them alone
        wanted, bad = lbplayers.role_refs(filled.get("players") or {}, new_club_keys(clubs), ids)
        for b in bad:
            log("  " + b)
        lbplayers.recipe_roles(db, wanted, log)
        # a captain and set-piece takers for every club and national team with none: the game made
        # the goalkeeper, first in the squad order, captain of each (mato 18.10.: new clubs and the
        # game's clubs Build wrote squads for alike); a club with its own flags keeps them
        lbplayers.set_roles(db, None, log)
        # every new club can field a side, whatever left it short (B28): the game crashes when a
        # club with no players is picked, and Become a Legend does not start
        short = lbplayers.short_squads(db, new_of)
        if short:
            names = {tid: "%s (%s)" % (club_name(p, k), p["name"]) for p in clubs["leagues"]
                     for k, tid in enumerate(p.get("teams") or []) if tid in short}
            raise BuildError("%d club(s) with fewer than %d players -- the game crashes when one is picked:\n  "
                             % (len(short), lbplayers.MIN_SQUAD)
                             + "\n  ".join("%s, id %d: %d" % (names.get(t, "club"), t, n)
                                           for t, n in sorted(short.items())[:20])
                             + ("\n  ... and %d more" % (len(short) - 20) if len(short) > 20 else ""))
    if ids or fillers:                                 # for Mod Studio's Players page and its CSV
        with open(os.path.join(tmp, PLAYER_IDS), "w", encoding="utf-8") as f:
            # "people" and "club_nl" say who each player and club is, "retired" the ids of the
            # players no longer in the world, "fillers" the players Build named from the name
            # pools (checktwins.py reads them instead of the old "FL P" name): the next Build
            # keeps every id with its own player and gives none of a player who left to somebody
            # else (0.2.4)
            now = club_newlife(clubs)
            f.write(json.dumps({"world": pl["world"], "clubs": ids, "names": id_names(filled, ids),
                       "people": id_people(filled, ids), "club_nl": {k: v for k, v in now.items() if k in ids},
                       "retired": sorted(gone), "fillers": sorted(fillers),
                       "away": away_part(last, ids, now)}, sort_keys=True))   # json.dumps: the C encoder
    lap("players")
    if FL27 and os.path.exists(os.path.join(db, "Player.bin")):
        boots_and_gloves(game, base, db, tmp, log)
    if faces:
        import lbfaces
        for n, (pid, folder) in enumerate(faces):
            lbfaces.install(tmp, pid, folder, n, log)
    lbplayers.player_portraits(portraits, tmp, log)
    lbplayers.coach_portraits(clubs, tmp, log)
    newfaces = lbplayers.new_face_lines(base, db, faces, portraits,   # fl26regen: pack faces (#52)
                                        pool=None if pl.get("pack_faces") is False else
                                        (lambda: regen_pool(game)), log=log)
    if pl.get("pack_faces") is False:                  # the looks of the game / Edit mode stay
        newfaces = [l for l in newfaces if not l.startswith("newfaces")]

    splits = [p for p in pl["leagues"] if p.get("split")]
    phases = {}
    if splits:
        import mksplit
        args = ["--base", db, "--out", tmp, "--ids", ",".join(map(str, split_phase_ids(pl, db, splits)))]
        for p in splits:
            s = p["split"]
            args += ["--split", "%d:%dx%d:%s%s" % (p["rid"], p["clubs"], s["legs"],
                                                   ":".join("%dx%d" % (c, l) for c, l in zip(s["groups"], group_legs_of(s))),
                                                   "@Apertura,Clausura" if s.get("apertura") else "")]
        said = call(mksplit, args)
        log("  %d split season(s)" % len(splits))
        import re
        phases = {int(m.group(1)): [int(x) for x in m.group(2).split(",")] for m in
                  re.finditer(r"^reg (\d+) .*-> split total over \d+ clubs, phases ([\d,]+)", said, re.M)}
        for p in pl["leagues"]:
            if p.get("cal_days") and phases.get(p["rid"]):
                p["phases"] = phases[p["rid"]]             # splitdays_lines: the Apertura's and the Clausura's ids
        for cup in pl.get("home_cups") or []:
            if cup.get("kind") == "promo":             # a place in a split league's group (split_place)
                cup["entry"] = [((phases.get(r[1]) or [])[1 + r[2]] if isinstance(r, (tuple, list)) else r, pos)
                                for r, pos in cup["entry"]]
            if cup.get("kind") in ("playoff", "grand_final"):
                ph = phases.get(cup["league"]) or []
                if len(ph) < 2:
                    raise BuildError("mksplit gave %d no Apertura and Clausura:\n%s" % (cup["league"], said))
                cup["entry"] = [(ph[cup["phases"][i] if cup.get("phases") else cup["phase"]], pos)
                                for i, (_r, pos) in enumerate(cup["entry"])]

    lap("faces")
    rounds, q1extra = europe_rounds(pl, base, game)
    if (0, 3) in rounds:
        log("  July first qualifying round (FL 2027, from a career's second summer): %s; %d champion(s) "
            "of leagues with no European place in it" % (fl26world.rounds_text(rounds), len(q1extra)))
    if fl26world.cw_world(rounds):
        log("  Prijedlog C, wide Conference League: its July first qualifying round and rounds of "
            "62 / 62 / 40 / 40, direct entrants 28 / 12 / 0, %d clubs in the qualifying rounds"
            % sum(fl26world.qual_room(rounds).values()))
    elif fl26world.c_world(rounds):
        log("  Prijedlog C: the Europa League's and the Conference League's August play-offs of 32, "
            "direct entrants 28 / 12 / 4, 112 clubs in the qualifying rounds")
    uecl, qlines = europe(tmp, db, log, bool(pl.get("uecl")), pl.get("uecl_name"), rounds,
                          cup_regs(pl.get("prev_cup_ids")))
    with M.held():                   # B-perf 30.11.2026: one mkcup a cup, the tables packed once at the end
        national_cups(pl, tmp, db, log)
        game_super_cups(pl, tmp, db, log)
    cwc_lines = club_world_cup(pl, tmp, db, log)
    if cwc_lines:
        # fl26contrank's ranking buttons and screens: the menu flows and the texts, in this world
        import lbcwcmenu
        lbcwcmenu.write(tmp, game, siderdir.find(game), log)
    resolve_new_league_stage_cup_winners(pl)
    hc = home_cups(pl, confed)
    own_cup = {p["rid"]: (p.get("own_cup") or {}).get("reg") for p in pl["leagues"]}
    for c in pl.get("ccups") or []:
        c["winners"] = list(c.get("winners") or []) + [[r, own_cup[r]] for r in
                                                       {e[1] for e in ccup_all_entries(c) if e[0] == "cup"}
                                                       if own_cup.get(r)]
    prepare_sudamericana_first(pl, tmp, db, log)
    prepare_cup_prelims(pl, tmp, db, log)
    ccups = continental([c for c in pl.get("ccups") or [] if c.get("format") != concacaf.FORMAT] + hc, tmp, db, log, alt_from(pl), pl.get("prev_cup_ids"),
                        pl.get("low_cids"))
    playoff_finals(hc, db, pl, log)
    ccups += sudamericana_first_line(pl)
    ccups += cup_prelim_lines(pl)
    ccups += sudamericana_playoffs(pl, tmp, db, log)
    ccups += libertadores_qualifying(pl, tmp, db, log)
    ccups += build_concacaf(pl, tmp, db, log, phases=phases)
    modern_conmebol_no_away_goals(pl, db, log)
    for c in (pl.get("ccups") or []) + hc:
        pl.setdefault("cup_ids", {})["ccup:" + (c.get("code") or c["name"])] = {
            f: c[f] for f in ("cid", "reg", "ko", "pre_reg") if isinstance(c.get(f), int)}
    # the confed line also tells fl26swiss which of our clubs the board sends to the AFC
    # Champions League or the Libertadores instead of the Champions League (GitHub #43), so a
    # world with a league outside UEFA gets it even with no continental cup
    # the Club World Cup of 32 too: its field and fl26contrank's rankings go by confederation
    if confed and (pl.get("ccups") or pl.get("association_access") or pl.get("conmebol_stages") or cwc_lines
                   or any(confed.get(p["country"], 2) != 2 for p in pl["leagues"])):
        ccups.append(confed_line(confed))
    for c, h in zip(hc, pl.get("home_cups") or []):
        h["cid"] = c["cid"]                            # for its emblem (pictures)
    rename_competitions(pl, db, log)

    # the world file: the tables' own reading (fl26world.from_tables), with what the recipe
    # knows better -- the country chosen, and how many clubs go up and down
    with contextlib.redirect_stdout(io.StringIO()):
        leagues, split_lines = fl26world.from_tables(tmp, base)
    # Apertura/Clausura: the Clausura starts from zero (fl26swiss leaves its key out of the carry)
    ap_ids = {p["rid"] for p in pl["leagues"] if p.get("apertura")}
    split_lines = [tuple(s) + ("carry=0",) if s[0] in ap_ids else s for s in split_lines]
    mine = {p["rid"]: p for p in pl["leagues"]}
    chain = kickoff_chain(pl["leagues"], mine, confed)
    for L in leagues:
        p = mine.get(L["id"])
        if not p:
            continue
        L["country"] = p["country"]
        if confed.get(p["country"]):
            L["conf"] = confed[p["country"]]           # fl26catlist: the League Info icons (#33)
        L["slot"] = p["slot"]
        if p["slot"] != fl26world.NO_SLOT:
            L["kickoff"] = chain.get(p["rid"]) or kickoff_after(p, mine, confed)
        if p.get("exhibition"):
            L["exhibition"] = 1                        # fl26joindll leaves it out of the season
        if p.get("select_team") and p["slot"] in fl26world.POOL_SLOTS:
            # fl26clubs: a league put on a group's place by choice keeps its clubs in the Master
            # League as well (Team Info, transfers); one there only because no other place was free
            # leaves them out of the pools, as since GitHub #8
            L["pick"] = 1
        if p["above"]:
            L["above"], L["promote"] = p["above"], p["exchange"]
        else:
            L.pop("above", None)
            L["promote"] = 0
        below = below_of(pl["leagues"], p["rid"])
        L["demote"] = below["exchange"] if below else 0
        # a league above groups (GitHub #98) sends down what its set says
        for g in pl.get("gsets") or []:
            for r, n in g["ups"]:
                if r == p["rid"]:
                    L["demote"] = n
        if p.get("group") is not None:
            L["group"] = p["group"]                    # fl26chain: moved by its gset line
        linked = p.get("link", True)
        if p.get("cup") and linked:
            L["cup"] = p["cup"]
            if p.get("cup_all"):
                L["cupall"] = 1                        # fl26chain: the cup takes both leagues (#32)
            if p.get("cup_field") or p.get("cup_n"):  # ... and of ours the first clubs, this many in all
                L["cupn"] = p.get("cup_field") or p["cup_n"]
        if p.get("scup") and linked:
            L["scup"] = p["scup"]
        f = p.get("cupfield")
        # one line per cup: the division that joins it (B228) if there is one, else the first
        same = [q for q in pl["leagues"] if f and q.get("cupfield") == f and q.get("link", True)]
        if f and same and p is next((q for q in same if q.get("cup_join")), same[0]):
            L["cup"], L["cuptop"], L["cuplow"], L["cupall"] = f[0], f[1], f[2], 1
            if p.get("cup_join"):
                # fl26chain: the two divisions and the first clubs of this one, cupn in all
                L["cupthird"], L["cupn"] = p["rid"], p["cup_join"]
        up = mine.get(p["above"]) if p["above"] else None
        if up and up.get("own_cup", {}).get("keep_top"):
            L["cup"] = up["own_cup"]["reg"]            # fl26chain keeps the cup to the top league
            if up["own_cup"]["clubs"] < up["clubs"]:
                L["cupn"] = up["own_cup"]["clubs"]     # and to a field the bracket screen draws (#74)
        c = p.get("own_cup")
        if c and c.get("super_reg"):
            L["scup"] = c["super_reg"]
        if c and c.get("reg") and not c["keep_top"] and (
            below or c["clubs"] < p["clubs"]
            or p.get("calendar") or p.get("follows_calendar")):
            # the game fills the cup from both leagues whatever its entry list says, so fl26chain
            # writes the top league's clubs and the first ones below, a field the bracket screen
            # draws (#74: a cup of 22 crashed Competition Info -> Fixtures). Also when the two
            # leagues fill the bracket exactly (20 + 12 = 32): left alone, a split top league put
            # only its own 20 into the cup of 32
            L["cup"], L["cuptop"], L["cuplow"], L["cupall"] = c["reg"], p["rid"], below["rid"] if below else 0, 1
            L["cupn"] = c["clubs"]
            if c.get("third") and below:
                L["cupthird"] = c["third"]             # fl26chain: and the first clubs of the third (#4)
        # The league cup (league_ko_cup) the same way: the game fills it like a national cup, from
        # the region's league with the lowest regulation id and the one linked below it, not from
        # its entry list. Erax 2026-10-15: Liga Nacional (reg 11, 22 clubs) is the lower id, so the
        # cup of 32 (20 + 12) held the 22 of the second division alone, and Competition Info ->
        # the cup -> Fixtures crashed on a field the bracket screen has no layout for (#74, 22).
        # fl26chain writes the top division and the first clubs below it instead, lcupn in all.
        lc = next((h for h in hc if h.get("code") == "FL_%03d_LCUP" % p["rid"] and h.get("ko")), None)
        if lc:
            L["lcup"], L["lcuplow"], L["lcupn"] = lc["ko"], below["rid"] if below else 0, len(lc["entry"])
        # a third cup (trophy, #4) the same way, on its division's line: it and the one below it
        tc = next((h for h in hc if h.get("code") == "FL_%03d_TCUP" % p["rid"] and h.get("ko")), None)
        if tc and L.get("lcup") is None:
            L["lcup"], L["lcuplow"], L["lcupn"] = tc["ko"], below["rid"] if below else 0, len(tc["entry"])
    # A league cup of a league of the game (game_cups, FL_G<rid>_LCUP) the same way (B122, Jabo9
    # 17.10.): our League One under the Championship got reg 11, England's lowest, so the game
    # filled the Carabao Cup with League One and Two. The game's league has no line of its own,
    # so the cup rides on a line of ours with no lcup= yet, one of its country first; lcuptop=
    # names the game's league.
    free = [L for L in leagues if L["id"] in mine and L.get("lcup") is None]
    for h in hc:
        code = h.get("code") or ""
        if not (code.startswith("FL_G") and code.endswith("_LCUP") and code[4:-5].isdigit()) or not h.get("ko"):
            continue
        top = int(code[4:-5])
        if not free:
            log("  warning: %s -- no league line of the world left to carry it, the game fills it "
                "itself (from the country's lowest league id)" % h["name"])
            continue
        L = next((L for L in free if L.get("region") == h.get("region")), free[0])
        free.remove(L)
        L["lcup"], L["lcuptop"], L["lcupn"] = h["ko"], top, len(h["entry"])
        L["lcuplow"] = next((r for r, _p in h["entry"] if r != top), 0)
    # fl26chain.dll keeps 16 cups to their leagues; fl26chain.lua sends the national cups first
    for c in fl26world.chain_cups(leagues)[fl26world.MAX_CHAIN_CUPS:]:
        log("  warning: cup %d -- more than %d national and league cups in the world, the game "
            "fills it itself (Competition Info -> Fixtures may not draw it)" % (c[0], fl26world.MAX_CHAIN_CUPS))
    uefa, over = fl26world.uefa_places(all_places(pl),
                                       pl.get("game_replace") or [], bool(pl.get("uecl")), place_rank(pl),
                                       pl.get("access_alias"),
                                       **({"extra": q1extra, "rounds": rounds} if (0, 3) in rounds else {}), **uefa_access_options(pl))
    names = dict(fl26world.COMPETITIONS)
    for c, (n, room) in sorted(over.items()):
        log("  NOTE: %s has %d places listed for %d clubs; the last %d get none"
            % (names[c], n, room, n - room))
    if fl26world.c_world(rounds):
        have, need = fl26world.qual_places(uefa, rounds), fl26world.qual_room(rounds)
        for q in sorted(fl26world.PLAYOFFS):
            if have[q] < need[q]:
                log("  NOTE: %s has %d places for %d new clubs; the last %d come from the big five's next "
                    "free places (give the recipe %d more to have none)"
                    % (names[q], have[q], need[q], need[q] - have[q], need[q] - have[q]))
    if uefa:
        log("  European places: %d of the new leagues, %d in all"
            % (sum(1 for e in own_places(pl) if e[2] in fl26world.UEFA_LINE), len(uefa)))
    glines = group_world_lines(pl, log)
    # every final of the world ends in the trophy ceremony: found in the lines that name them
    tmaps = tmap_lines(pl, db, ccups + dates_lines(pl, db) + gsuper_lines(pl) + cwc_lines + glines, bool(uecl))
    fl26world.write_world(os.path.join(tmp, MARK), pl["world"], leagues, split_lines, uefa, uecl,
                          splitdays_lines(pl) + contorder_lines(pl) + firstabroad_lines(pl) + ccups + tmaps
                          + cine_lines(pl, game, log) + dates_lines(pl, db)
                          + gsuper_lines(pl) + season_lines(pl, db) + july_lines(pl, base)
                          + rcal_lines(pl, base, confed) + cupdays_lines(pl, base, db, log) + first_lines(pl)
                          + order_lines(pl, base, confed) + seasonsum_lines(pl)
                          + kickorder_lines(pl, base, confed) + confgroups_lines(pl, base, confed)
                          + (["nopool " + " ".join(str(t) for t in nopool)] if nopool else []) + newfaces
                          + fans + cwc_lines + (cwc_points_lines(pl, qlines) if cwc_lines else [])
                          + youth_lines(pl) + youth_id_lines(pl, db)
                          + ["cupdraw %s" % pl.get("cup_draw", "seeded")],
                          qlines, glines)
    pl.pop("prev_cup_ids", None)      # this Build's own are in cup_ids; the old ones must not pile up
    pl["game"] = game_name(game)      # the game it is built for (worldgame.py; the world file says it too)
    for p in pl["leagues"] + (pl.get("others") or []):
        p.pop("prev_teams", None), p.pop("prev_names", None)
    pl.pop("prev_clubs", None), pl.pop("prev_swaps", None)
    # the ids clubs had at earlier Builds and no club has now: kept so no later Build gives one
    # to another club (used_tids)
    now_tids = {t for q in pl["leagues"] + (pl.get("others") or []) + (pl.get("away_leagues") or [])
                for t in q.get("teams") or [] if isinstance(t, int)} | set(prev_swaps(pl).values())
    pl["retired_tids"] = sorted(set(pl.get("retired_tids") or []) - now_tids)
    if ledger is not None:
        # every id of the shared version is still there, or the recipe retires it: else the Build
        # stops here, before the world in the game is touched (idledger.compare)
        import idledger
        old = idledger.of_ledger(ledger)
        new = idledger.ids_of(pl, {"clubs": ids})

        def checked(mine, say=True):
            unknown = idledger.unknown_retire(mine, old, ledger.get("retire"))
            for kind, keys in sorted(unknown.items()) if say else ():
                log("  ids: the recipe's id_retire names %d %s %s does not have (%s): left out"
                    % (len(keys), kind, ledger.get("version"),
                       ", ".join(keys[:10]) + (" ..." if len(keys) > 10 else "")))
            r = idledger.retire_of(ledger.get("retire") or {}, idledger.drop_entries(idledger.retire_of(mine), unknown))
            return r, idledger.compare(old, new, r)
        retire, gone = checked((pl.get("settings") or {}).get(idledger.RETIRE_KEY) or {})
        if gone and on_ledger is not None:
            # B533 (27.11.2026, rc0411c D3b: three leagues taken out of the GigaPack, the question after
            # 404 s of Build, then Retire started a whole new Build of 12 minutes): the question is asked
            # here (Mod Studio: the Build window, the build process waiting on it) and Retire goes on with
            # this Build -- nothing built so far depends on id_retire, only this check
            more = on_ledger(ledger_problems(gone, ledger.get("version"), idledger.mass_losses(gone, ledger, new)))
            if more is not None:
                pl.setdefault("settings", {})[idledger.RETIRE_KEY] = more
                retire, gone = checked(more, say=False)
                if not gone:
                    log("  ids: retired in the recipe (id_retire) -- this Build goes on")
        if gone:
            raise ledger_problems(gone, ledger.get("version"), idledger.mass_losses(gone, ledger, new))
        went = sum(1 for kind in idledger.KINDS for k in retire[kind] if idledger.retired_now(old, new, kind, k))
        ren = idledger.renamed(old, new)
        log("  ids: every club, league, cup and player of %s keeps its id (%d retired by the recipe, %d "
            "clubs with another name)" % (ledger.get("version"), went, len(ren)))
        say_renamed(ren, ledger, log)
        for rid, nm, diff in idledger.structure_changes(old, new):
            log("  warning: %s plays another %s than in %s: a career of that version has its season laid out "
                "the old way, and the season running may not go right" % (nm, ", ".join(diff), ledger.get("version")))
        pl["id_ledger_of"] = {k: ledger.get(k) for k in ("version", "number", "made")}
        if layout is not None:
            # the last step on the tables: every row of the version shared last where it had it
            pl["rows_kept"] = dict(keep_rows(db, layout, set(game_row) | set(old["clubs"]), ledger.get("version"), log,
                                             ccup_hold(pl, game_row)),
                                   of={k: ledger.get(k) for k in ("version", "number", "lineage", "digest")})
            if active_membership:
                membership.capture_effective(active_membership, M.load(db, "CompetitionEntry.bin"))
    pl.pop("id_ledger", None)             # a path of this PC: not in the world
    # 23.11.2026: a country's own rules, on the tables and the world file just written (tools/argentina: the
    # Argentine pyramid's knockouts, phases and New Year mover, its cups, Competition Info's and Select Team's levels)
    for rules in (pl.get("settings") or {}).get("country_rules") or []:
        if rules in COUNTRY_RULES:   # tools/<rules>/__init__.py: apply(pl, root, base, log)
            importlib.import_module(rules).apply(pl, tmp, base, log)
        else:
            raise BuildError("country_rules: %r -- the rules known are %s" % (rules, ", ".join(COUNTRY_RULES)))
    pl.pop("prev_club_keys", None), pl.pop("id_spent", None)
    # 27.11.2026: without indent, json's C encoder writes it (the Python one took 36 s of the GigaPack's)
    with open(os.path.join(tmp, "leaguebuilder-plan.json"), "w", encoding="utf-8") as f:
        f.write(json.dumps(pl))

    lap("cups and the world file")
    gone = set()                          # pictures whose source is not on this PC (have_picture)
    known = {}                            # the pictures copied from the last Build (drawn_before)
    pictures(pl, tmp, base, log, game, gone, out if os.path.isdir(out) else None, known)
    try:                                  # 02/12/2026: the country rules' real emblems over the drawn ones (argentina/emblems.replay)
        from argentina import emblems as _emb
        _emb.replay(tmp, log)
    except ImportError:
        pass
    if "conmebol" in ((pl.get("settings") or {}).get("country_rules") or []):   # 04/12/2026: the real club crests last --
        from conmebol import crests as _crests                                   # pictures() drew 3197 placeholders over the 1011 found (v25)
        _crests.apply(pl, tmp, base, log)
    lap("pictures and kits")
    region_modules(pl, tmp, game, log)
    mp_column(tmp, game, log)
    team_crest(tmp, game, log)

    import lbtrophies
    lbtrophies.build(pl, tmp, db, log, siderdir.find(game), out)   # FL 2027: variants too
    log("  " + worldgame.stamp(tmp, game_name(game)))   # what Install mods and fl26gameguard.lua read (07.11.)
    write_input(tmp, key, pl, base, key_nk, key_ns, third_state(pl, game), key_nn)   # an edit of pictures, kits or stadiums alone next time redoes just those
    md5s = {}
    hashes = write_manifest(tmp, known, md5s)   # before keep_added: what this Build wrote, not what it kept
    if os.path.exists(out):
        keep_added(out, tmp, log, gone, hashes, known)
    if before_swap:
        # 27.11.2026 (rc0411c D3): Mod Studio's backup of an edited world's content folders copies
        # while the Build works (apart._copy_first); it is done before the world changes
        before_swap()
    swap_in(tmp, out, keep_old)
    import lbservers                      # the crests just hashed: the kits' check reads none again
    lbservers.CREST_MD5.clear()
    lbservers.CREST_MD5.update((os.path.normcase(os.path.abspath(os.path.join(out, r))), v)
                               for r, v in md5s.items())
    lap("regions and the swap")
    log("built %s: %d leagues, %d clubs" % (out, len(pl["leagues"]), made))
    log("  time: " + ", ".join(laps))
    if is_live(pl["world"], game):
        # GitHub #69: the modules read SiderAddons/modules/fl26world.txt, a copy Switch on makes.
        # A world built again while it was already on kept the old copy, and a change (February
        # to December) never reached the game until Switch on was pressed once more.
        log("%s is the live world: switching it on again, so the game reads what was just built" % pl["world"])
        switch_on(pl["world"], game, log, redraw=True)
    return out


# B377 (09.11.): right after a Build wrote its thousands of files, Windows refused the rename of
# the world folder for a moment (Access is denied: a virus scan or the search index reading the
# new files), and _FL26Megapack's 30 min Build stopped at its last step; the same rename went
# through a minute later. A refused rename is tried again for a while before the Build stops
RENAME_TRIES, RENAME_WAIT = 40, 0.5


def _rename(a, b):
    import time
    for i in range(RENAME_TRIES):
        try:
            return os.rename(a, b)
        except OSError as e:
            if i == RENAME_TRIES - 1 or not (isinstance(e, PermissionError)
                                             or getattr(e, "winerror", None) in (5, 32, 33)):
                raise
            time.sleep(RENAME_WAIT)


def _rmtree_rw(path, ignore=False):
    """shutil.rmtree that takes a read-only file too (B515, husjo 23.11.2026: a face of his world
    was read-only, the delete of <world>.old after a Build stopped there and left the folder, and
    every Build after it stopped on that folder with "Windows refused the write", naming another
    face each time he deleted a few by hand). worlds.delete_backup does the same."""
    def unlock(fn, p, _exc):
        try:
            os.chmod(p, 0o666)
            fn(p)
        except OSError:
            if not ignore:
                raise
    shutil.rmtree(path, onerror=unlock)


def swap_in(tmp, out, keep_old=None):
    """the world just built (<out>.building) in the place of the old one. The old one is moved
    aside first and deleted only once the new one is in: until 0.2.4 it was deleted first, and a
    rename that failed then (a file of the world open in another program) left no world, only its
    .building folder (B150). keep_old(<out>.old): B534, the old one goes into a world backup (a
    rename) instead; what it leaves is deleted as before"""
    old = out + ".old"
    if os.path.exists(old):
        _rmtree_rw(old)
    if os.path.exists(out):
        try:
            _rename(out, old)
        except OSError as e:
            raise _held(out, e)
    try:
        _rename(tmp, out)
    except OSError as e:
        if os.path.exists(old):
            _rename(old, out)
        raise _held(out, e)
    if keep_old is not None and os.path.exists(old):
        try:
            keep_old(old)
        except Exception:
            pass                          # no backup then (apart drops the pending one); the Build is done
    if os.path.exists(old):
        _rmtree_rw(old, ignore=True)


def _held(out, e):
    """swap_in's error: a file of the world open in another program. Not Windows refusing Mod
    Studio's writes (B377: the box said to restart it as administrator, which does not help)"""
    if isinstance(e, PermissionError) or getattr(e, "winerror", None) in (5, 32, 33):
        return BuildError("%s could not be replaced: another program has a file of it open -- close it "
                          "(the game, a folder window) and Build again" % out)
    return BuildError("%s could not be replaced (%s) -- close what has a file of it open (the game, a "
                      "folder window) and Build again" % (out, e.strerror or e))


MANIFEST = "leaguebuilder-files.txt"      # the files a Build wrote: path, and a hash for pictures
ADDED_DIRS = ("common/render/",)          # crests and logos: where people put pictures by hand


def built_files(root):
    """relative paths (with /) of every file under root"""
    out = set()
    for d, _dirs, files in os.walk(root):
        for f in files:
            out.add(os.path.relpath(os.path.join(d, f), root).replace(os.sep, "/"))
    return out


def picture(rel):
    return rel.lower().startswith(ADDED_DIRS) and rel.lower().endswith((".png", ".dds"))


def file_hash(path):
    import hashlib
    with open(path, "rb") as f:
        return hashlib.sha1(f.read()).hexdigest()


def stat_of(path):
    st = os.stat(path)
    return st.st_size, st.st_mtime_ns


KIT_CREST = re.compile(r"common/render/symbol/flag/e_\d{6}_r_ll\.png$")   # what lbservers draws kits from


def write_manifest(root, known=None, md5s=None):
    """the record of the files a Build wrote in root, a hash beside each picture; known: {rel:
    (size, mtime, hash[, md5])} of pictures copied from the last Build, not read again while each
    is still the file copied. Returns {rel: hash} of the pictures. md5s (a dict): {rel: (size,
    mtime, md5)} of the crests kits are drawn from, for the kits' check (lbservers.CREST_MD5)"""
    import hashlib
    from concurrent.futures import ThreadPoolExecutor
    import pcopy
    lines, hashes = [], {}
    rels = sorted(built_files(root) - {MANIFEST})
    # 09.12.2026 (the profile of the GigaPack's Build: 17,293 pictures read one by one, 94 s -- the
    # time Windows takes to open a file, see pcopy.py): the pictures not known are read a few at
    # a time first; the manifest is written in the same order with the same hashes as before
    def read(rel):
        with open(os.path.join(root, rel), "rb") as f:
            data = f.read()
        return hashlib.sha1(data).hexdigest(), hashlib.md5(data).hexdigest()
    stats, need = {}, []
    for rel in rels:
        if picture(rel):
            k = (known or {}).get(rel)
            stats[rel] = st = stat_of(os.path.join(root, rel))
            kit = md5s is not None and KIT_CREST.search(rel)
            if not (k and st == k[:2] and (len(k) > 3 or not kit)):
                need.append(rel)
    if len(need) < pcopy.SMALL:
        got = dict(zip(need, map(read, need)))
    else:
        with ThreadPoolExecutor(max_workers=pcopy.WORKERS) as ex:
            got = dict(zip(need, ex.map(read, need)))
    for rel in rels:
        if picture(rel):
            k = (known or {}).get(rel)
            st = stats[rel]
            kit = md5s is not None and KIT_CREST.search(rel)
            if rel not in got:
                hashes[rel], md5 = k[2], k[3] if len(k) > 3 else None
            else:
                hashes[rel], md5 = got[rel][0], kit and got[rel][1]
            if kit:
                md5s[rel] = st + (md5,)
            lines.append(rel + "\t" + hashes[rel])
        else:
            lines.append(rel)
    with open(os.path.join(root, MANIFEST), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")
    return hashes


INPUT = "leaguebuilder-input.json"        # what the last Build was made from (pictures_only)
INPUT_FORMAT = 1                          # raised when the same input builds a different world
PIC_ARG = {"league_logo": 2, "club_crest": 2, "country_flag": 1,   # picture_jobs: the picture's place
           "continental_variant": 2,
           "game_emblem": None}                                     # (none: the game's own, by competition)


_CODE = {}


def code_stamp():
    """_code_stamp, the exe read once while it stays the same file (a Build asks more than once)"""
    if not getattr(sys, "frozen", False):
        return _code_stamp()              # the sources: read each time, they may be edited
    try:
        st = os.stat(sys.executable)
        k = (sys.executable, st.st_size, st.st_mtime_ns)
    except OSError:
        return _code_stamp()
    if k not in _CODE:
        _CODE[k] = _code_stamp()
    return _CODE[k]


def _code_stamp():
    """the Build's code: Mod Studio's exe, whose archive holds the Build's modules, or the sources
    when run from them. B244 (antonimus 26.10.): the version alone is not enough -- every beta of
    0.2.5 is "0.2.5", so a Build after an update took the world for one of pictures alone and the
    update's fixes to the Build (no away goals in the modern CONMEBOL, B241) never reached it."""
    try:
        from modstudio import VERSION
    except ImportError:
        VERSION = "?"
    import hashlib
    h = hashlib.sha1(VERSION.encode())
    if getattr(sys, "frozen", False):
        try:
            with open(sys.executable, "rb") as fh:
                for block in iter(lambda: fh.read(1 << 20), b""):
                    h.update(block)
        except OSError:
            return VERSION + ":?"         # no stamp to compare: never "the same code"
        return h.hexdigest()
    here = os.path.dirname(os.path.abspath(__file__))
    for f in sorted(os.listdir(here)):
        if f.endswith(".py"):
            with open(os.path.join(here, f), "rb") as fh:
                h.update(f.encode() + fh.read())
    # 30/11/2026: the country rules too (tools/<country>/*.py, COUNTRY_RULES): a change in one of them was taken for "only pictures
    # changed" and the Build left the world as it was
    for d in COUNTRY_RULES:
        sub = os.path.join(here, d)
        for f in sorted(os.listdir(sub)) if os.path.isdir(sub) else []:
            if f.endswith(".py"):
                with open(os.path.join(sub, f), "rb") as fh:
                    h.update((d + "/" + f).encode() + fh.read())
    return h.hexdigest()


PIC_EXT = (".png", ".jpg", ".jpeg", ".webp", ".bmp", ".gif", ".dds", ".tga")


def is_picture(v):
    """a value of a plan that names a picture (a logo, crest or flag): a path to an image file"""
    return isinstance(v, str) and v.lower().endswith(PIC_EXT)


KIT_KEYS = ("club_kits", "club_away_kits", "club_third_kits", "kit_folders")   # a league's kits in the plan
STADIUM_KEYS = ("stadium", "game_stadium")     # a club's stadiums in the recipe's players (Edit club)


def no_stadiums(players):
    """the recipe's players without the clubs' stadiums (STADIUM_KEYS); a club left with nothing
    is left out, as a club that never had one"""
    out = {}
    for club, c in (players or {}).items():
        if isinstance(c, dict):
            c = {k: v for k, v in c.items() if k not in STADIUM_KEYS}
            if not c:
                continue
        out[club] = c
    return out


def input_key(pl, base, game, kits=True, stadiums=True):
    """one hash of everything a Build reads but the pictures: the plan before Build with each
    picture as "<pic>" and without the ids of the last Build (prev_*: they come from the world
    being built again, which they give back), the game's tables, its exe, the other mods'
    UniformParameter.bin and the Build's code.
    kits=False: the leagues' kits (KIT_KEYS) left out too -- the key a Build of new kits alone
    has in common with the last one (pictures_only's kits).
    stadiums=False: the clubs' stadiums (STADIUM_KEYS) left out too -- 27.11.2026 (mato: two
    stadiums given, and the world's Build took 40 minutes): a stadium is a line of map_teams.txt
    and a byte of Team.bin, never a full Build (pictures_only's stadiums).
    26.11.2026 (jibibi, mato: "opcenito je glupo za neke stvari raditi kompletni build"): a club's
    crest and a league's logo count as a picture whether there is one or not -- a club given its
    first crest was a full Build of the GigaPack, 20 minutes"""
    k = input_keys(pl, base, game)
    return k[2] if not stadiums else k[0] if kits else k[1]


# 07.12.2026 (mato: a club's new name took 428 s, a full Build of the GigaPack -- "the whole process
# must be fast"): names are a field of a club's or a player's record, never a full Build
CLUB_NAME_KEYS = ("club_names", "club_abbrs")   # a league's clubs' names and short names in the plan
CLUB_EDIT_NAME_KEYS = ("name", "abbr")          # a club of the game's (recipe edits.clubs)


def no_player_names(c):
    """a club's player changes (the recipe's players[club]) without the players' names; c itself
    when it names nobody. A change left with nothing is left out, as a player never changed"""
    if not isinstance(c, dict):
        return c
    ed, add = c.get("edits"), c.get("add")
    named = (isinstance(ed, dict) and any(isinstance(e, dict) and "name" in e for e in ed.values())
             or isinstance(add, list) and any(isinstance(e, dict) and "name" in e for e in add))
    if not named:
        return c
    out = dict(c)
    if isinstance(ed, dict):
        e2 = {}
        for k, e in ed.items():
            if isinstance(e, dict):
                e = {f: v for f, v in e.items() if f != "name"}
                if not e:
                    continue
            e2[k] = e
        if e2:
            out["edits"] = e2
        else:
            out.pop("edits")
    if isinstance(add, list):
        out["add"] = [{f: v for f, v in e.items() if f != "name"} if isinstance(e, dict) else e for e in add]
    return out


def player_names_of(c):
    """the names no_player_names takes out of a club's player changes: [[key, name] of its edits],
    [name or None of its added players]"""
    ed, add = c.get("edits"), c.get("add")
    return [sorted([k, e["name"]] for k, e in ed.items() if isinstance(e, dict) and "name" in e)
            if isinstance(ed, dict) else [],
            [e.get("name") if isinstance(e, dict) else None for e in add] if isinstance(add, list) else []]


LEAGUE_NAME_KEYS = ("name", "built_as", "promo_name", "cup_name")   # a league's (or group's) names in the plan
LEAGUE_CUP_KEYS = ("own_cup", "league_cup")       # its cups, named after it


def league_refs(pl):
    """{name of a league or group of plan pl: a stand-in for it by its place}: what names a league
    by name ("<league>/<n>", "cup:<league>") reads the same whatever the league is called"""
    m = {}
    for key, tag in (("leagues", "L"), ("others", "O")):
        for i, q in enumerate(pl.get(key) or []):
            if isinstance(q, dict) and q.get("name"):
                m.setdefault(str(q["name"]), "\0%s%d" % (tag, i))
    return m


def ref_of(s, m):
    """s with the league it names by name (league_refs m) put as its stand-in"""
    if s in m:
        return m[s]
    for pre in ("cup:", "super:", "o"):
        if s.startswith(pre) and s[len(pre):] in m:
            return pre + m[s[len(pre):]]
    h, sep, t = s.rpartition("/")
    if sep and h in m:
        return m[h] + "/" + t
    return s


def refs_out(x, m):
    """x (a plan or part of one) with every league named by name put as its stand-in (ref_of)"""
    if isinstance(x, dict):
        return {(ref_of(k, m) if isinstance(k, str) else k): refs_out(v, m) for k, v in x.items()}
    if isinstance(x, list):
        return [refs_out(v, m) for v in x]
    return ref_of(x, m) if isinstance(x, str) else x


def no_league_names(rest):
    """input_keys' rest without the names of the leagues and groups (LEAGUE_NAME_KEYS) and of the
    cups named after them (own_cup, league_cup, home_cups: "<league> Cup", "... Relegation Play-off")"""
    out = dict(rest)
    for key in ("leagues", "others"):
        if isinstance(rest.get(key), list):
            ls = []
            for q in rest[key]:
                if isinstance(q, dict):
                    q = {k: v for k, v in q.items() if k not in LEAGUE_NAME_KEYS}
                    for c in LEAGUE_CUP_KEYS:
                        if isinstance(q.get(c), dict):
                            q[c] = {k: v for k, v in q[c].items() if k not in ("name", "super")}
                ls.append(q)
            out[key] = ls
    if isinstance(rest.get("home_cups"), list):
        out["home_cups"] = [{k: v for k, v in h.items() if k != "name"} if isinstance(h, dict) else h
                            for h in rest["home_cups"]]
    return out


def renamed_leagues(x, ren):
    """x (a plan or part of one) with every league or group named by an old name of ren {old: new}
    -- a key or a string: "<league>", "<league>/<n>", "cup:<league>", "super:<league>" -- under its
    new name. The clubs' names (club_names, club_abbrs, abbrs) are left as they are"""
    def one(t):
        if t in ren:
            return ren[t]
        for pre in ("cup:", "super:", "o"):
            if t.startswith(pre) and t[len(pre):] in ren:
                return pre + ren[t[len(pre):]]
        h, sep, tail = t.rpartition("/")
        return ren[h] + "/" + tail if sep and h in ren else t
    if isinstance(x, dict):
        # the squads (most of the plan): their clubs' keys only -- what Mod Studio renames in them
        # (project.rename_in); a player's own changes never name a league
        return {(one(k) if isinstance(k, str) else k):
                (v if k in ("club_names", "club_abbrs", "abbrs") else
                 {(one(c) if isinstance(c, str) else c): s for c, s in v.items()} if k == "players" and isinstance(v, dict)
                 else renamed_leagues(v, ren)) for k, v in x.items()}
    if isinstance(x, list):
        return [renamed_leagues(v, ren) for v in x]
    return one(x) if isinstance(x, str) else x


LEAGUE_TEXT_KEYS = ("name", "promo_name", "super", "super_name")   # a competition's name in the plan


def carry_league_names(src, dst):
    """07.12.2026 (mato: "Pa ne treba za nista puni build"): leagues or groups renamed, or a cup named
    after one: the plan the last Build wrote (dst) under the new names of plan src, in place --
    whatever names a league by name (renamed_leagues: the squads' and club_money's "<league>/<n>",
    cup_ids' "cup:<league>", zone_border, uefa_rank...), and the competitions' names place by place
    (LEAGUE_TEXT_KEYS: the leagues', their cups', the play-offs' "<league> Relegation Play-off",
    built_as). The clubs' and players' own names are carry_names'. Returns ({old name: new} of the
    competitions renamed, {old: new} of the leagues and groups) or a str: why a full Build"""
    ms, md = league_refs(src), league_refs(dst)
    if any(len(src.get(k) or []) != len(dst.get(k) or []) for k in ("leagues", "others"))             or sorted(ms.values()) != sorted(md.values()):
        return "the leagues are not the last Build's"
    by_ref = {v: k for k, v in ms.items()}
    ren = {o: by_ref[v] for o, v in md.items() if by_ref[v] != o}
    if ren:
        fresh = renamed_leagues(dst, ren)
        dst.clear()
        dst.update(fresh)
    pairs = {}

    def walk(p, b):
        if isinstance(p, dict) and isinstance(b, dict):
            for k, v in p.items():
                if k not in b or k in ("players", "edits", "club_names", "club_abbrs", "abbrs"):
                    continue
                w = b[k]
                if k in LEAGUE_TEXT_KEYS and isinstance(v, str) and isinstance(w, str):
                    if v != w:
                        pairs[w] = b[k] = v
                elif k == "built_as" and isinstance(v, list):
                    b[k] = list(v)
                else:
                    walk(v, w)
        elif isinstance(p, list) and isinstance(b, list) and len(p) == len(b):
            for v, w in zip(p, b):
                walk(v, w)
    walk(src, dst)
    for o, n in ren.items():             # the leagues' own names, put in place by renamed_leagues
        pairs.setdefault(o, n)
    return pairs, ren


def put_league_names(out, base, pairs, ren):
    """the names carry_league_names changed into the world: the competitions' regulations that hold an
    old name (CompetitionRegulation.bin, every name slot; a row of the game's own as the game has it
    is left alone) and the world file's lines of them (name=: the leagues', the play-offs'...)"""
    db = os.path.join(out, "common", "etc", "pesdb")
    n_regs = 0
    if pairs:
        path = os.path.join(db, "CompetitionRegulation.bin")
        with open(path, "rb") as f:
            head = f.read()
        regs = bytearray(pesdb.wesys_unpack(head))
        try:
            g = M.load(base, "CompetitionRegulation.bin")
        except OSError:
            g = b""
        game_rows = {bytes(g[i:i + M.REG]) for i in range(0, len(g) - M.REG + 1, M.REG)}
        last = M.NAME_SLOTS - 1
        lens = {k: (M.NAME_SLOT,) if k < last else tuple(sorted({M.NAME_SLOT, M.R_CID_HI - M.name_at(last)}))
                for k in range(M.NAME_SLOTS)}

        def enc(x, n):
            b = bytearray(n)
            M.put(b, 0, x, n)
            return bytes(b)
        coded = {n: [(enc(o, n), enc(w, n)) for o, w in pairs.items()] for n in set(sum(lens.values(), ()))}
        for o in range(0, len(regs) - M.REG + 1, M.REG):
            if bytes(regs[o:o + M.REG]) in game_rows:
                continue
            hit = False
            for k in range(M.NAME_SLOTS):
                at = o + M.name_at(k)
                for n in lens[k]:
                    cur = bytes(regs[at:at + n])
                    new = next((w for oc, w in coded[n] if cur == oc), None)
                    if new is not None:
                        regs[at:at + n] = new
                        hit = True
                        break
            n_regs += hit
        if n_regs:
            with open(path + ".tmp", "wb") as f:
                f.write(pesdb.wesys_pack(bytes(regs), head[:3]))
            os.replace(path + ".tmp", path)
    if pairs:
        wf = os.path.join(out, MARK)
        with open(wf, encoding="utf-8", newline="") as f:
            lines = f.read().split("\n")
        flat = {o.replace("\n", " ").strip(): w.replace("\n", " ").strip() for o, w in pairs.items()}
        for i, l in enumerate(lines):
            h, sep, nm = l.partition(" name=")
            cr = "\r" if nm.endswith("\r") else ""
            if sep and nm.rstrip("\r") in flat:
                lines[i] = h + sep + flat[nm.rstrip("\r")] + cr
        with open(wf + ".tmp", "w", encoding="utf-8", newline="") as f:
            f.write("\n".join(lines))
        os.replace(wf + ".tmp", wf)
    return n_regs


def no_club_names(rest):
    """the plan but the players (input_keys' rest) without the names of the game's clubs it changes
    (edits.clubs: name, abbr); a club left with nothing is left out, as one never changed"""
    clubs = (rest.get("edits") or {}).get("clubs") if isinstance(rest.get("edits"), dict) else None
    if not isinstance(clubs, dict):
        return rest
    c2 = {}
    for t, e in clubs.items():
        if isinstance(e, dict):
            e = {f: v for f, v in e.items() if f not in CLUB_EDIT_NAME_KEYS}
            if not e:
                continue
        c2[t] = e
    ed = dict(rest["edits"])
    if c2:
        ed["clubs"] = c2
    else:
        ed.pop("clubs")
    out = dict(rest)
    if ed:
        out["edits"] = ed
    else:
        out.pop("edits")
    return out


# 08.12.2026: {"old": {pickle hash of a club's edits: [its key hash, without stadiums, without names]} of
# the last Build (its INPUT "clubkeys", taken only with the same code), "now": this Build's, written
# into the INPUT record (write_input)}
_CLUB_KEYS = {"old": {}, "now": {}}


def learn_club_keys(out):
    """the club hashes of the last Build of world folder out into _CLUB_KEYS["old"] -- only when it was
    made by this code; none else (a full Build, another exe)"""
    _CLUB_KEYS["old"] = {}
    try:
        with open(os.path.join(out, INPUT), encoding="utf-8") as f:
            last = json.load(f)
    except (OSError, ValueError):
        return
    if isinstance(last, dict) and last.get("code") == code_stamp() and isinstance(last.get("clubkeys"), dict):
        _CLUB_KEYS["old"] = last["clubkeys"]


def _club_keys(c, strip, digest, skip):
    """[key hash, without stadiums or None, without player names or None] of one club's edits c"""
    sc = strip(c, skip)
    if not isinstance(sc, dict):
        d = digest(sc)
        return [d, d, d]
    # 07.12.2026: the club's bulk (its players' changes but their names, its stadiums) is hashed
    # once; the names and the stadiums are small parts beside it, left out of the key that does
    # without them. A club left with nothing: as one that never had any (no_stadiums)
    nn = no_player_names(sc)
    names = player_names_of(sc) if nn is not sc else []
    stad = {k: nn[k] for k in STADIUM_KEYS if k in nn}
    core = {k: v for k, v in nn.items() if k not in STADIUM_KEYS} if stad else nn
    dc = digest(core)
    return [digest([dc, stad, names]), digest([dc, names]) if core or names else None,
            digest([dc, stad]) if nn else None]


def input_keys(pl, base, game):
    """(input_key(pl, base, game), input_key(..., kits=False), input_key(..., kits=False,
    stadiums=False)) in one pass. 27.11.2026 (the profile of the GigaPack's full Build): each key
    walked the whole plan (286 MB) and read the game's tables again, 20 s a key, three of them
    before Build did anything -- a stadium or a kit for the quick path waited a minute for them.
    The tables, the exe and the other mods' files are read once; the players (the recipe's club
    edits, most of the plan) are walked once, a hash per club, the one without its stadiums beside
    it. A kit key inside a club's edits counts in all three keys (a full Build, never fewer)."""
    import hashlib, pickle
    skip = ("prev_teams", "prev_names", "prev_cup_ids", "prev_clubs", "retired_tids", "prev_club_keys", "id_spent",
            "id_notes", "prev_swaps", "id_check", CONF_KEPT)

    plain = (int, float, bool, type(None))

    def strip(v, sk):
        # 07.12.2026: a number or a string of the plan's millions of leaves is taken here, not by a call
        # each (the GigaPack's four keys 14 s -> 12 s); the same values as is_picture's
        if isinstance(v, dict):
            out = {}
            for k, x in v.items():
                if k in sk:
                    continue
                if k == "club_crests":
                    out[k] = "<pics>"
                elif k in ("logo", "flag") and not x:
                    out[k] = "<pic>"
                else:
                    t = type(x)
                    out[k] = (x if t in plain else ("<pic>" if x[-5:].lower().endswith(PIC_EXT) else x)
                              if t is str else strip(x, sk))
            return out
        if isinstance(v, (list, tuple)):
            return [x if type(x) in plain else ("<pic>" if x[-5:].lower().endswith(PIC_EXT) else x)
                    if type(x) is str else strip(x, sk) for x in v]
        return "<pic>" if is_picture(v) else v

    def digest(x):
        return hashlib.sha1(json.dumps(x, sort_keys=True, default=str).encode()).hexdigest()

    players = pl.get("players") or {}         # none at all: as no club edited (no_stadiums)
    rest = {k: v for k, v in pl.items() if k != "players" and k not in skip}
    if isinstance(players, dict):
        per, per_ns, per_nn = {}, {}, {}
        # 08.12.2026 (a club renamed in the GigaPack: 8.3 s of these 12 went on stripping and hashing the
        # 5,047 clubs' edits, the same as at the last Build): a club's three hashes are kept by the hash of
        # its edits' pickle (_CLUB_KEYS, the last Build's from its INPUT record, this code only) -- the same
        # bytes are the very same edits, so the same three hashes; edits not seen before are worked out
        old, now = _CLUB_KEYS["old"], {}
        _CLUB_KEYS["now"] = now
        for club, c in players.items():
            try:
                raw = hashlib.sha1(pickle.dumps(c, protocol=4)).hexdigest()
            except Exception:             # not picklable: worked out, not kept
                raw = None
            got = old.get(raw) if raw else None
            if not (isinstance(got, list) and len(got) == 3 and isinstance(got[0], str)):
                got = _club_keys(c, strip, digest, skip)
            if raw:
                now[raw] = got
            per[club] = got[0]
            if got[1] is not None:
                per_ns[club] = got[1]
            if got[2] is not None:
                per_nn[club] = got[2]
        # 08.12.2026: a league renamed, its clubs' "<league>/<n>" are the same clubs (league_refs)
        lref = league_refs(pl)
        pk, pk_ns, pk_nn = digest(per), digest(per_ns), digest({ref_of(c, lref): v for c, v in per_nn.items()})
    else:
        pk = pk_ns = pk_nn = digest(strip(players, skip))

    h = hashlib.sha1()

    def feed_file(path, whole=True):
        try:
            with open(path, "rb") as f:
                if whole:
                    h.update(f.read())
                else:                     # the exe: its size and three slices of it
                    n = os.fstat(f.fileno()).st_size
                    h.update(str(n).encode())
                    for at in (0, n // 2, max(0, n - (1 << 20))):
                        f.seek(at)
                        h.update(f.read(1 << 20))
        except OSError:
            h.update(b"-")
    import lbtrophies                     # a file put in a trophy folder is a new Build too
    h.update(json.dumps(lbtrophies.signature(pl)).encode())
    for f in sorted(os.listdir(base)):
        if os.path.isfile(os.path.join(base, f)):
            h.update(f.encode())
            feed_file(os.path.join(base, f))
    k = kits_for(base, game)
    if k:
        feed_file(k)
    feed_file(flpaths.EXE, whole=False)
    for u in other_uniforms(game) + other_unicolors(game):
        h.update(u.encode())
        feed_file(u)
    head, tail = [INPUT_FORMAT, code_stamp()], h.hexdigest()
    def drop(v, sk):                      # strip(v, skip + sk) of what strip(v, skip) gave: no picture checked again
        if isinstance(v, dict):
            return {k: drop(x, sk) for k, x in v.items() if k not in sk}
        if isinstance(v, list):
            return [drop(x, sk) for x in v]
        return v
    rest_s = strip(rest, skip)
    rest_nk = drop(rest_s, KIT_KEYS)
    rest_nn = refs_out(no_league_names(no_club_names(drop(rest_nk, CLUB_NAME_KEYS))), league_refs(pl))
    return (digest(head + [rest_s, pk, tail]), digest(head + [rest_nk, pk, tail]),
            digest(head + [rest_nk, pk_ns, tail]), digest(head + [rest_nn, pk_nn, tail]))


# B-perf 30.11.2026: {(path, size, mtime_ns): sha1} of the pictures the jobs are drawn from. Every Build
# and every pictures_only read each of them whole to sign its job (the GigaPack's thousands of crests and
# logos, twice a Build); a picture of the same size and time as when it was read is not read again --
# within this process, and from the last Build's record (INPUT's "src", taken only with the same code)
_PIC_SHA = {}


def _pic_key(path):
    st = os.stat(path)
    return os.path.normcase(os.path.abspath(path)), st.st_size, st.st_mtime_ns


def pic_hash(path):
    """file_hash(path), not read again while the file keeps its size and time (_PIC_SHA)"""
    k = _pic_key(path)
    h = _PIC_SHA.get(k)
    if h is None:
        h = _PIC_SHA[k] = file_hash(path)
    return h


def learn_pic_hashes(last):
    """the picture hashes of a last Build's INPUT record into _PIC_SHA -- only when it was made by this
    code (B244: another exe never takes the last one's work)"""
    if not isinstance(last, dict) or last.get("code") != code_stamp():
        return
    for row in last.get("src") or []:
        try:
            path, size, mtime, h = row
            _PIC_SHA[(os.path.normcase(os.path.abspath(path)), int(size), int(mtime))] = str(h)
        except (TypeError, ValueError):
            continue


def job_signature(job):
    """a picture job (picture_jobs) with its picture's content in place of its path"""
    fn, args, rels = job
    a = list(args)
    i = PIC_ARG[fn]
    if i is not None and a[i]:
        a[i] = "sha1:" + pic_hash(a[i])
    return json.loads(json.dumps([fn, a, list(rels)], default=str))


def _job_sources(jobs):
    """[[path, size, mtime_ns, sha1]] of the pictures the jobs are drawn from, as _PIC_SHA has them"""
    out, seen = [], set()
    for fn, args, _rels in jobs:
        i = PIC_ARG[fn]
        if i is None or not args[i] or args[i] in seen:
            continue
        seen.add(args[i])
        try:
            k = _pic_key(args[i])
        except OSError:
            continue
        if k in _PIC_SHA:
            out.append([args[i], k[1], k[2], _PIC_SHA[k]])
    return out


def write_input(root, key, pl, base, key_nokits=None, key_nostadiums=None, nothird=None, key_nonames=None):
    """the record pictures_only reads: the key of the plan Build was given, and the picture jobs
    of the plan it made (picture_jobs needs the clubs' ids). "gone": the files of the pictures whose
    source is not on this PC: the world keeps its own there (keep_added), which a job does not draw.
    B239 (jibibi 25.10.): the Modpack's recipe holds logo paths of the PC it was made on, and with
    no record at all every Build of it was a full one (10 minutes for one new crest).
    "code": the Build's code stamp, "stats": each picture file's size and time, by which the next
    Build tells the pictures still as this one left them without reading them (drawn_before).
    "nothird": the clubs lent no third kit (third_state), which hangs on the kit folders, not on the
    recipe: pictures_only makes the kits again when it is not the same any more"""
    gone = set()
    jobs, _flags, _n = picture_jobs(pl, base, lambda *a: None, gone)
    stats = {}
    for rel in sorted({r for _fn, _a, rels in jobs for r in rels}):
        try:
            stats[rel] = list(stat_of(os.path.join(root, rel)))
        except OSError:
            pass
    sigs = [job_signature(j) for j in jobs]
    with open(os.path.join(root, INPUT), "w", encoding="utf-8", newline="\n") as f:
        json.dump({"format": INPUT_FORMAT, "key": key, "key_nokits": key_nokits,
                   "key_nostadiums": key_nostadiums, "key_nonames": key_nonames, "code": code_stamp(),
                   "jobs": sigs, "gone": sorted(gone), "stats": stats, "src": _job_sources(jobs),
                   "nothird": nothird, "clubkeys": _CLUB_KEYS["now"]}, f)


def carry_pictures(src, dst):
    """the pictures of plan src into dst, the plan the last Build wrote, place by place.
    08.12.2026 (a club renamed in the GigaPack, 5.7 s here of a Build of names only): a part of src
    equal to dst's (==, in C) has the same pictures there already, and is not walked -- only what
    differs is, as before (a value that is not a dict or a list is never walked into)"""
    if isinstance(src, dict) and isinstance(dst, dict):
        for k, v in src.items():
            if k in dst:
                d = dst[k]
                if is_picture(v) or is_picture(d):
                    dst[k] = v
                elif isinstance(v, (dict, list)) and v != d:
                    carry_pictures(v, d)
    elif isinstance(src, list) and isinstance(dst, list) and len(src) == len(dst):
        for i, v in enumerate(src):
            d = dst[i]
            if is_picture(v) or is_picture(d):
                dst[i] = v
            elif isinstance(v, (dict, list)) and v != d:
                carry_pictures(v, d)


# 08.12.2026 (a club of the GigaPack renamed): the Build of names wrote the plan, and the Switch on right
# after it read the same 274 MB back (3.3 s here, ~6 s on the old PC). The plan written is kept for that
# one read: {normcase(path): (size, mtime_ns, plan)}, taken while the file is as it was written. The plan
# kept is the one read from the last Build's file with names, pictures and kits of the recipe put in;
# test_quick_build checks it is the file's, type for type
_WRITTEN_PLAN = {}


def note_written_plan(path, plan):
    _WRITTEN_PLAN.clear()
    try:
        st = os.stat(path)
    except OSError:
        return
    _WRITTEN_PLAN[os.path.normcase(os.path.abspath(path))] = (st.st_size, st.st_mtime_ns, plan)


def written_plan(path):
    """the plan just written to path (and forgotten), or None: read the file"""
    got = _WRITTEN_PLAN.pop(os.path.normcase(os.path.abspath(path)), None)
    _WRITTEN_PLAN.clear()
    if got is None:
        return None
    try:
        st = os.stat(path)
    except OSError:
        return None
    return got[2] if (st.st_size, st.st_mtime_ns) == got[:2] else None


def pictures_only(pl, base, game, out, key, log=print, key_nokits=None, key_nostadiums=None, key_nonames=None):
    """17.10. (Vicentico: 20 minutes to give one cup a new name and logo): when nothing has changed
    since the world's last Build but pictures (logos, crests, flags), draws only those again, in
    the world folder, and returns True; False when a full Build is needed. A picture someone put
    in the world by hand stays while the Build draws the same one there as the last time
    (keep_added's rule).
    26.11.2026 (jibibi, mato: "za dresove isto"): kits too -- when nothing but pictures and the
    leagues' kits (KIT_KEYS) changed (key_nokits), the kits are made again (build_kits, in a folder of
    their own, then put in place of the last Build's) with the crests drawn in their colours.
    And a world from a zip (the GigaPack made editable) no longer needs a full Build when a club's
    crest, which was the world's own copy ("gone": its picture is on the PC the recipe was made
    on), gets a picture of this PC. When a full Build is needed, the log says why, and the world
    is as it was (all is drawn and made in folders of their own first)."""
    import lbassets
    try:
        with open(os.path.join(out, INPUT), encoding="utf-8") as f:
            last = json.load(f)
        with open(os.path.join(out, "leaguebuilder-plan.json"), encoding="utf-8") as f:
            built = bigjson.load(f)
    except (OSError, ValueError):
        return False

    def full(why):
        log("a full Build: %s" % why)
        return False
    if last.get("format") != INPUT_FORMAT:
        return full("the last Build was made by another version of Mod Studio")
    learn_pic_hashes(last)
    kits = last.get("key") != key
    stads = names = None
    active_membership = pl.get(membership.PLAN_FIELD) or built.get(membership.PLAN_FIELD)
    if kits and not (key_nokits and last.get("key_nokits") == key_nokits):
        if not (key_nostadiums and last.get("key_nostadiums") == key_nostadiums):
            if not (key_nonames and last.get("key_nonames") == key_nonames):
                return full("more than pictures, kits, stadiums and names changed since the last Build (or the "
                            "game, its tables, another mod's kits or Mod Studio)")
            names = True                   # 07.12.2026: names changed, stadiums and kits maybe too
        stads = True                       # 27.11.2026: stadiums changed, kits maybe too
        kits = not same_kits(pl, built)
    carry_pictures(pl, built)              # the same plan but for its pictures: the last Build's ids
    conf_logos_kept(built, out)
    if kits and not carry_kits(pl, built):
        return full("the leagues are not the last Build's")
    # tkkenny 30.11.2026 (Europack, ModStudio 0.4.1): his own kit lines of p1 and p2 for the Albanian
    # clubs, the world's folders of them deleted, then a Build -- "only pictures changed", the kit
    # definitions not made again, and the home club still offered Granada's kit as its third. Which
    # clubs are lent no third (no_third) hangs on the kit folders and map.txt, not on the recipe the
    # key is made of: when it is not the last Build's, the kits are made again (not a full Build)
    nothird = third_state(built, game)
    if not kits and nothird != (last.get("nothird") or []):
        kits = True
        log("kits: made again -- the clubs with no third kit of their own are not the last Build's "
            "(kit lines of your own in map.txt, or their folders, changed)")
    if stads:
        stads = carry_stadiums(pl, built, out, base)
        if isinstance(stads, str):
            return full(stads)
    lnames = None
    if names:
        lnames = carry_league_names(pl, built)     # first: the squads' keys under the leagues' new names
        if isinstance(lnames, str):
            return full(lnames)
        names = carry_names(pl, built, out, lnames[1])
        if isinstance(names, str):
            return full(names)
        if active_membership:
            if (any(lnames) or names["players"] or not names["teams"] or kits
                    or (stads and (stads["home"] or stads["game"]))):
                return full("membership quick Build requires a club rename on its own")
            problem = carry_membership_names(pl, built, out, base, names["teams"])
            if problem:
                return full(problem)
        if names["kits"] and not kits:     # a new club's kit folder and its placeholder colours go by its name
            kits = True
    gone = set()
    jobs, _flags, _n = picture_jobs(built, base, lambda *a: None, gone)
    was_gone = set(last.get("gone") or [])
    if not gone <= was_gone:
        return full("a picture went missing since the last Build")   # keep_added decides
    sigs = [job_signature(j) for j in jobs]
    old = last.get("jobs") or []
    if len(old) != len(sigs) or any(o[0] != n[0] or o[2] != n[2] for o, n in zip(old, sigs)):
        return full("pictures were added or taken out, not only changed")
    back = was_gone - gone                 # a picture of the same path now on this PC: drawn from it
    changed = [j for o, n, j in zip(old, sigs, jobs) if o != n or back & set(j[2])]
    # 26.11.2026 (D3 of the 617174ca chain, exe de58ef19: the GigaPack installed as a new player, made
    # editable, Adelaide's kit colours changed -> "a full Build: a changed picture is not on this
    # PC", 21 minutes): a club crest job carries the club's kit, so new colours change the job of a
    # crest that is the world's own copy (gone). A full Build keeps that copy byte for byte
    # (keep_added) and draws nothing there; so does this one, when the world has every file of it
    own = [j for j in changed if j[2] and set(j[2]) <= gone
           and all(os.path.isfile(os.path.join(out, r)) for r in j[2])]
    changed = [j for j in changed if j not in own]
    touched = {r for j in changed for r in j[2]}
    if touched & gone:
        return full("a changed picture is not on this PC")
    ours = {}
    try:
        with open(os.path.join(out, MANIFEST), encoding="utf-8") as f:
            for line in f:
                rel, _t, h = line.rstrip("\n").partition("\t")
                if rel:
                    ours[rel] = h
    except OSError:
        return full("the world has no record of the files its last Build wrote")
    if not touched <= set(ours):
        return full("a picture to draw again is not one the last Build wrote")
    work = out + ".pictures"
    if os.path.exists(work):
        shutil.rmtree(work)
    kept, kit_files, kit_same = 0, 0, 0
    try:
        for fn, args, rels in jobs:          # in order: a later job may draw over an earlier one
            if touched & set(rels):
                getattr(lbassets, fn)(work, *args)
        if any(not os.path.isfile(os.path.join(work, r)) for r in touched):
            return full("a picture could not be drawn")
        if kits:
            kw = work + "-kits"
            if os.path.exists(kw):
                shutil.rmtree(kw)
            # build_kits writes kit-colours.json.tmp into its root before mkkits makes any folder: the
            # exe test 26.11.2026 on the GigaPack fell to a full Build with "No such file or directory"
            os.makedirs(kw)
            try:
                try:
                    made = build_kits(built, kw, base, game, log,
                                      team_bin=os.path.join(out, "common", "etc", "pesdb", "Team.bin"), same=out)
                except Exception as e:     # BuildError of mkkits: the full Build says it as before
                    return full("the kits could not be made on their own (%s)" % str(e).strip()[:200])
                if not made:
                    return full("the kits could not be made on their own")
                kit_files, kit_same = _put_kits(kw, out, ours)
            finally:
                shutil.rmtree(kw, ignore_errors=True)
        for rel in sorted(touched):
            src, dst = os.path.join(work, rel), os.path.join(out, rel)
            h = file_hash(src)
            if os.path.exists(dst) and file_hash(dst) != ours[rel] and h == ours[rel]:
                kept += 1                    # replaced by hand, and this Build draws the same as the last
                continue
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            os.replace(src, dst)
            ours[rel] = h
    finally:
        shutil.rmtree(work, ignore_errors=True)
    n_game = put_game_stadiums(out, stads) if stads else 0
    if names:
        # a world shared before (its id ledger): its rows put back where that version had them, as a full Build
        # does last (keep_rows) -- a club renamed moves in the A-Z order, and with it the entries
        ledger = ledger_of(pl)
        layout = prev_layout(pl, ledger, out, log) if ledger is not None else None
        put_names(out, names, base, built, reorder=not active_membership)
        n_comps = put_league_names(out, base, *lnames)
        if ledger is not None:
            keep_ledger_rows(built, ledger, layout, out, log, base)
    with open(os.path.join(out, "leaguebuilder-plan.json"), "w", encoding="utf-8") as f:
        f.write(json.dumps(built))           # the C encoder (no indent), as Build writes it
    note_written_plan(os.path.join(out, "leaguebuilder-plan.json"), built)
    with open(os.path.join(out, MANIFEST), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(r + ("\t" + h if h else "") for r, h in sorted(ours.items())) + "\n")
    write_input(out, key, built, base, key_nokits, key_nostadiums, nothird, key_nonames)
    worldgame.stamp(out, game_name(game))  # a world built before 07.11. gets its game line too
    if os.path.exists(os.path.join(out, ".modstudio")):
        os.remove(os.path.join(out, ".modstudio"))
    if names:
        log("only names%s changed since the last Build: %d club(s), %d player(s) and %d league(s) renamed, "
            "%d competition record(s) in the world's tables"
            % (" (and stadiums, pictures or kits)" if kits or changed or (stads and (stads["home"] or n_game))
               else "", len(names["teams"]), len(names["players"]), len(lnames[1]), n_comps))
        if ledger is not None:
            import idledger
            say_renamed(idledger.renamed(idledger.of_ledger(ledger), idledger.ids_of(built, {})), ledger, log)
        if not (kits or changed):
            return True
    if stads and (not names or stads["home"] or n_game):
        log("only stadiums%s changed since the last Build: %d home stadium(s) go to Stadium Server's "
            "map_teams.txt, %d club(s) get another game stadium in the world's Team.bin"
            % (" (and pictures or kits)" if kits or changed else "", stads["home"], n_game))
        if not (kits or changed):
            return True
    log("only %s changed since the last Build: %d drawn again (%d files)%s%s, the rest of %s left as it was"
        % ("pictures and kits" if kits else "pictures", len(changed), len(touched),
           ", %d kept as put in by hand" % kept if kept else "",
           ", the kits made again (%d files written, %d the same as before left as they were)"
           % (kit_files, kit_same) if kits else "", out))
    return True


def carry_kits(src, dst):
    """the leagues' kits (KIT_KEYS) of plan src into dst, the plan the last Build wrote, league by
    league; False when the two do not have the same leagues.
    26.11.2026 (the exe test: three kits changed on the GigaPack, "a full Build: the leagues are not
    the last Build's"): the plan Build is given has no "teams" yet (the full Build gives them), so a
    league's clubs are counted by "clubs" there, the built plan's by its teams"""
    def count(L):
        return len(L["teams"]) if L.get("teams") else L.get("clubs", 0)
    for part in ("leagues", "others"):
        a, b = src.get(part) or [], dst.get(part) or []
        if len(a) != len(b):
            return False
        for s_, d_ in zip(a, b):
            if s_.get("name") != d_.get("name") or count(s_) != len(d_.get("teams") or []):
                return False
            for k in KIT_KEYS:
                if k in s_:
                    d_[k] = list(s_[k] or [])
                else:
                    d_.pop(k, None)
    return True


def same_kits(src, dst):
    """True when the leagues of plan src wear the kits (KIT_KEYS) the last Build's plan dst has"""
    for part in ("leagues", "others"):
        a, b = src.get(part) or [], dst.get(part) or []
        if len(a) != len(b):
            return False
        for s_, d_ in zip(a, b):
            if any((s_.get(k) or []) != (d_.get(k) or []) for k in KIT_KEYS):
                return False
    return True


def carry_stadiums(src, dst, out, base):
    """27.11.2026 (mato: two stadiums given, a Build of 40 minutes): the clubs' stadiums
    (STADIUM_KEYS) of the recipe's players src into the plan the last Build wrote (dst), with what
    a full Build would do with them:
      - stadium (Edit club > Home stadium): a line of Stadium Server's map_teams.txt, which Switch
        on writes from the world's plan (lbstadiums.write) -- the plan is all there is to change;
      - game_stadium (Edit club > Game stadium): a byte of the club's Team.bin record. The full
        Build picks a league's game stadiums together (lbgamestadiums.league, the clubs picked by
        hand kept), so a league with a club changed is picked again, the same way, for its new clubs.
    Returns {"home": n, "game": {team id: stadium id}} (put_game_stadiums writes them), or why a
    full Build is needed (a str)"""
    import lbgamestadiums as G
    have, built = src.get("players") or {}, dst.setdefault("players", {})
    home, leagues = 0, set()
    for club in set(have) | set(built):
        a = have.get(club) if isinstance(have.get(club), dict) else {}
        b = built.get(club)
        for k in STADIUM_KEYS:
            if a.get(k) == (b.get(k) if isinstance(b, dict) else None):
                continue
            if b is None:
                b = built[club] = {}
            elif not isinstance(b, dict):
                return "club %s of the last Build has no place for a stadium" % club
            if k in a:
                b[k] = a[k]
            else:
                b.pop(k, None)
            if k == "stadium":
                home += 1
            elif "/" in club:                   # fixed_of reads "<league>/<place>"; a team id is not picked
                leagues.add(club.rpartition("/")[0])
    picks = {}
    if leagues and dst.get("game_stadiums") is not False:
        if not os.path.isfile(os.path.join(out, "common", "etc", "pesdb", "Team.bin")):
            return "the world has no Team.bin"
        confed = confederations(base)
        for p in (dst.get("leagues") or []) + (dst.get("others") or []):
            if p.get("name") not in leagues:
                continue
            n = int(p.get("clubs") or len(p.get("teams") or []) or 0)
            sids = p["game_stadiums"] = G.league(n, p.get("tier") or 1, p.get("country"), confed,
                                                 G.fixed_of(dst, p))
            gp = game_places(p)
            for k, tid in enumerate(p.get("teams") or []):
                if k not in gp and k < len(sids) and isinstance(tid, int):
                    picks[tid] = sids[k]
    return {"home": home, "game": picks}


def put_game_stadiums(out, stads):
    """the game stadiums of carry_stadiums into the world's Team.bin (the club records whose byte
    is another); the number of clubs changed"""
    import lbgamestadiums as G, mkworld as W, pesdb
    picks = stads.get("game") or {}
    if not picks:
        return 0
    path = os.path.join(out, "common", "etc", "pesdb", "Team.bin")
    with open(path, "rb") as f:
        head = f.read()
    raw = bytearray(pesdb.wesys_unpack(head))
    n = 0
    for o in range(0, len(raw) - W.T_REC + 1, W.T_REC):
        sid = picks.get(int.from_bytes(raw[o + W.T_ID:o + W.T_ID + 4], "little"))
        if sid is not None and (raw[o + G.T_STADIUM] != sid or raw[o + G.T_STADIUM + 1]):
            raw[o + G.T_STADIUM], raw[o + G.T_STADIUM + 1] = sid, 0
            n += 1
    if n:
        with open(path + ".tmp", "wb") as f:
            f.write(pesdb.wesys_pack(bytes(raw), head[:3]))
        os.replace(path + ".tmp", path)
    return n


def carry_names(src, dst, out, ren=None):
    """07.12.2026 (mato: a club's new name took 428 s, a full Build of the GigaPack): the names of the
    recipe's clubs and players (plan src) into the plan the last Build wrote (dst), with what a full
    Build writes for them:
      - a new club's name and short name (club_names, club_abbrs): its Team.bin record, the short
        name as Build picks it (its own, when no other new club of its country has it; else one
        made from its name). Its kit folder and placeholder colours go by its name: the kits are
        made again (pictures_only);
      - a club of the game's (edits.clubs name, abbr): its Team.bin record, as apply_edits writes it;
      - a player's name (players[club] edits and add): his Player.bin record (name_slots), and the
        ids file's names, by which the next Build knows him (lbplayers._keep_ids).
    A change a full Build would read as another club or player -- a name another club or player had,
    a club given its first name or left without one, a player's name taken back -- is left to a full
    Build (a str says why). Returns {"teams": {team id: (name or None, short name or None)},
    "players": {player id: name}, "kits": bool, "ids": the ids file, changed, or None}.
    ren: {old: new} of the leagues renamed (carry_league_names): the ids file's clubs "<league>/<n>"
    go under the new names"""
    def norm(x):
        return str(x or "").strip().lower()

    def groups(pl):
        return [(p.get("name") or "Other clubs", p) for p in (pl.get("leagues") or []) + (pl.get("others") or [])]
    built = dict(groups(dst))
    old_names = {norm(x) for q in built.values() for x in q.get("club_names") or []} - {""}
    now_names = {norm(x) for _n, p in groups(src) for x in p.get("club_names") or []} - {""}
    teams, plays, kits, renamed = {}, {}, False, []
    for name, p in groups(src):
        q = built.get(name)
        if q is None:
            return "the league %s is not the last Build's" % name
        cn, ca = list(p.get("club_names") or []), list(p.get("club_abbrs") or [])
        qn, qa = list(q.get("club_names") or []), list(q.get("club_abbrs") or [])
        if cn == qn and ca == qa:
            continue
        tids, gp = q.get("teams") or [], game_places(q)
        for k in range(max(len(cn), len(qn), len(ca), len(qa))):
            a = (str(cn[k] if k < len(cn) else "").strip(), str(ca[k] if k < len(ca) else "").strip())
            b = (str(qn[k] if k < len(qn) else "").strip(), str(qa[k] if k < len(qa) else "").strip())
            if a == b:
                continue
            if k in gp or k >= len(tids) or not isinstance(tids[k], int):
                return "a club of %s renamed is not a new club of the last Build" % name
            if norm(a[0]) != norm(b[0]):
                if not norm(a[0]) or not norm(b[0]):
                    return "a club of %s was given its first name or left without one" % name
                if norm(a[0]) in old_names or norm(b[0]) in now_names:
                    return "a club of %s took a name another club had, or another club has its old name now" % name
            renamed.append((p, k, tids[k], q))
        for f in CLUB_NAME_KEYS:
            if f in p:
                q[f] = list(p[f] or [])
            else:
                q.pop(f, None)
    raw = None
    tb = os.path.join(out, "common", "etc", "pesdb", "Team.bin")
    if renamed:
        try:
            with open(tb, "rb") as f:
                raw = bytearray(pesdb.wesys_unpack(f.read()))
        except OSError:
            return "the world has no Team.bin"
        cur = {}
        for o in range(0, len(raw) - W.T_REC + 1, W.T_REC):
            cur[int.from_bytes(raw[o + W.T_ID:o + W.T_ID + 4], "little")] = bytes(
                raw[o + W.T_ABBR:o + W.T_ABBR + W.T_ABBR_LEN]).split(b"\0")[0].decode("ascii", "replace")
        new_of = {}                                   # team id -> country, the new clubs of the world
        for q in built.values():
            gp = game_places(q)
            for k, t in enumerate(q.get("teams") or []):
                if k not in gp and isinstance(t, int):
                    new_of[t] = q.get("country")
        for p, k, tid, q in renamed:
            if tid not in cur:
                return "club %d is not in the world's Team.bin" % tid
            nm = club_name(p, k)
            used = {cur[t] for t in new_of if t != tid and t in cur}
            taken = {cur[t] for t, c in new_of.items() if c == p.get("country") and t != tid and t in cur}
            mine = (p.get("club_abbrs") or [])[k:k + 1]
            if mine and str(mine[0]).strip() and short_name(mine[0]) not in taken:
                short = short_name(mine[0])
            else:
                short = abbr(nm, set(used | taken))
            cur[tid] = short
            teams[tid] = (nm, short)
            ab = q.setdefault("abbrs", [])            # what the crests are drawn with (picture_jobs)
            ab.extend([""] * (k + 1 - len(ab)))
            ab[k] = short
        kits = True
    ce = (src.get("edits") or {}).get("clubs") or {}
    be = (dst.get("edits") or {}).get("clubs") or {}
    for t in set(ce) | set(be):
        a = ce.get(t) if isinstance(ce.get(t), dict) else {}
        b = be.get(t) if isinstance(be.get(t), dict) else {}
        if all(a.get(f) == b.get(f) for f in CLUB_EDIT_NAME_KEYS):
            continue
        if any(b.get(f) and not a.get(f) for f in CLUB_EDIT_NAME_KEYS) or not str(t).isdigit():
            return "a club of the game has its own name or short name back"
        teams[int(t)] = (a.get("name") or None, short_name(a["abbr"]) if a.get("abbr") else None)
        if a.get("abbr"):                             # a club of the game at a place of a league of ours
            for q in built.values():
                ab = q.get("abbrs") or []
                for k, tid in enumerate(q.get("teams") or []):
                    if tid == int(t) and k < len(ab):
                        ab[k] = teams[int(t)][1]
        if "kit" in a:                                # its kit folder goes by its name (lbservers.replaced_clubs)
            kits = True
        e = dst.setdefault("edits", {}).setdefault("clubs", {}).setdefault(t, {})
        for f in CLUB_EDIT_NAME_KEYS:
            if f in a:
                e[f] = a[f]
            else:
                e.pop(f, None)
    idf = None
    if ren:
        try:
            with open(os.path.join(out, PLAYER_IDS), encoding="utf-8") as f:
                idf = json.load(f)
        except (OSError, ValueError):
            return "the world has no record of its players' ids"
        for sect, d in list(idf.items()):        # {club: ...} sections: their keys only
            if isinstance(d, dict):
                idf[sect] = {(renamed_leagues(k, ren) if isinstance(k, str) else k): v for k, v in d.items()}
    sp, bp = src.get("players") or {}, dst.get("players") or {}
    for club in set(sp) | set(bp):
        a = sp.get(club) if isinstance(sp.get(club), dict) else {}
        b = bp.get(club) if isinstance(bp.get(club), dict) else {}
        ch = []
        ae, be2 = a.get("edits") or {}, b.get("edits") or {}
        for key in set(ae) | set(be2):
            x = ae.get(key) if isinstance(ae.get(key), dict) else {}
            y = be2.get(key) if isinstance(be2.get(key), dict) else {}
            if x.get("name") != y.get("name"):
                ch.append((key, x, None))
        aa, ba = a.get("add") or [], b.get("add") or []
        for i in range(max(len(aa), len(ba))):
            x = aa[i] if i < len(aa) and isinstance(aa[i], dict) else {}
            y = ba[i] if i < len(ba) and isinstance(ba[i], dict) else {}
            if x.get("name") != y.get("name"):
                ch.append(("+%d" % i, x, i))
        if not ch:
            continue
        if idf is None:
            try:
                with open(os.path.join(out, PLAYER_IDS), encoding="utf-8") as f:
                    idf = json.load(f)
            except (OSError, ValueError):
                return "the world has no record of its players' ids"
        keys = (idf.get("clubs") or {}).get(club) or {}
        was = (idf.get("names") or {}).get(club) or {}
        joined = {str(r) for r in a.get("join") or []}
        people = (idf.get("people") or {}).get(club) or {}
        fillers = set(idf.get("fillers") or [])
        for key, x, i in ch:
            new = str(x.get("name") or "").strip()
            if not new:
                return "a player of %s has his own name back" % club
            if key in joined:
                return "a player who joins %s was renamed" % club
            pid = keys.get(key)
            if pid is None and club.isdigit() and key.isdigit():
                pid = int(key)
            if not isinstance(pid, int):
                return "player %s of %s is not one the last Build made" % (key, club)
            if any(k2 != key and norm(v) == norm(new) for k2, v in was.items()):
                return "a player of %s took the name another player of the club had" % club
            # a player of a new club, or one added, is known by his NewLife id, else by his name: renamed
            # without the same NewLife id, a full Build takes him for another player (a new id,
            # lbplayers._keep_ids). A filler named for the first time keeps the squad's own figures there
            # (lbplayers.name_fillers), not the filler's
            nl = str(x.get("newlife_id", "")).strip()
            if not (club.isdigit() and key.isdigit()) and (not nl or str((people.get(key) or {}).get("nl", "")) != nl):
                return "a player of %s renamed is known by his name (a full Build gives him a new id)" % club
            if pid in fillers:
                return "a filler player of %s was given a name" % club
            plays[pid] = new
            if key in keys:                           # id_names: the keys of the ids file
                idf.setdefault("names", {}).setdefault(club, {})[key] = new
            c = dst.setdefault("players", {}).setdefault(club, {})
            if i is None:
                c.setdefault("edits", {}).setdefault(key, {})["name"] = new
            else:
                add = c.setdefault("add", [])
                if i >= len(add) or not isinstance(add[i], dict):
                    return "the added players of %s are not the last Build's" % club
                add[i]["name"] = new
    return {"teams": teams, "players": plays, "kits": kits, "ids": idf if plays or ren else None}


def repick(out, was, ents, regs, built):
    """08.12.2026: the clubs a full Build picks by a league's entry order (club_order, A-Z), picked
    again after a club renamed changed that order (ents; was: the entries before): the placeholder
    clubs of a cup made by mkccup (its world file line's entry=, "<league reg>:<place>", mkccup's
    own rule), a play-off final's (the play-off's first two, playoff_finals) and a game league's
    super cup's (the league's first two, game_super_cups). Only rows that still hold what the last
    Build picked: a row a later step of the Build changed is left as it is"""
    cid_of_reg = {u16(regs[i:], M.R_ID): M.reg_cid(regs, i) for i in range(0, len(regs) - M.REG + 1, M.REG)}
    cups = []
    try:
        with open(os.path.join(out, MARK), encoding="utf-8") as f:
            for line in f:
                w = line.split()
                if len(w) > 2 and w[0] == "ccup" and w[1].isdigit():
                    e = next((x[6:] for x in w if x.startswith("entry=")), "")
                    pairs = [tuple(int(v) for v in x.split(":")) for x in e.split(",") if x.count(":") == 1
                             and all(v.lstrip("-").isdigit() for v in x.split(":"))]
                    if int(w[1]) in cid_of_reg:
                        cups.append((cid_of_reg[int(w[1])], pairs))
    except OSError:
        return
    made = {c for c, _p in cups}

    def rows_of(E, cid):
        return sorted((i for i in range(0, len(E) - M.ENT + 1, M.ENT) if M.ent_cid(E, i) == cid),
                      key=lambda i: E[i + M.E_ORDER])

    def team(E, i):
        return int.from_bytes(E[i + M.E_TEAM:i + M.E_TEAM + 4], "little")

    def listed(E):
        out_ = {}
        for i in range(0, len(E) - M.ENT + 1, M.ENT):
            c = M.ent_cid(E, i)
            if c not in made:
                out_.setdefault(c, []).append((E[i + M.E_ORDER], team(E, i)))
        return {c: [t for _o, t in sorted(v)] for c, v in out_.items()}

    def pick(entry, lst):                  # mkccup's rule
        clubs = []
        for r, p in entry:
            if p < 1 or r not in cid_of_reg:
                continue
            ls = lst.get(cid_of_reg[r], [])
            got = [t for t in ls[p - 1:] + ls if t not in clubs]
            if got:
                clubs.append(got[0])
        return clubs

    def put(cid, old, new):
        rows = rows_of(ents, cid)
        if old != new and [team(ents, i) for i in rows] == old and len(rows) == len(new):
            for i, t in zip(rows, new):
                ents[i + M.E_TEAM:i + M.E_TEAM + 4] = t.to_bytes(4, "little")
    lb, la = listed(was), listed(ents)
    for cid, entry in cups:
        put(cid, pick(entry, lb), pick(entry, la))
    for h in built.get("home_cups") or []:
        f = h.get("final") if isinstance(h, dict) else None
        if isinstance(f, dict) and f.get("cid") and h.get("cid"):
            put(f["cid"], [team(was, i) for i in rows_of(was, h["cid"])][:2],
                [team(ents, i) for i in rows_of(ents, h["cid"])][:2])
    for s in built.get("game_supers") or []:
        if isinstance(s, dict) and s.get("cid") and s.get("league_cid"):
            put(s["cid"], lb.get(s["league_cid"], [])[:2], la.get(s["league_cid"], [])[:2])


def apply_team_names(raw, teams):
    for o in range(0, len(raw) - W.T_REC + 1, W.T_REC):
        tid = int.from_bytes(raw[o + W.T_ID:o + W.T_ID + 4], "little")
        name, short = teams.get(tid, (None, None))
        if name:
            M.put(raw, o + W.T_NAME, name, W.T_NAME_LEN)
        if short:
            raw[o + W.T_ABBR:o + W.T_ABBR + W.T_ABBR_LEN] = short.ljust(
                W.T_ABBR_LEN, "\0").encode("ascii")


def order_named_clubs(base, built, db, raw, ents):
    game_teams = M.load(base, "Team.bin")
    top_id = max(int.from_bytes(game_teams[o + W.T_ID:o + W.T_ID + 4], "little")
                 for o in range(0, len(game_teams) - W.T_REC + 1, W.T_REC))
    regs = M.load(db, "CompetitionRegulation.bin")
    club_order(built, ents, regs, raw, top_id, lambda *a: None)
    return regs


def carry_membership_names(pl, built, out, base, teams):
    """Check roster order before any quick Build writes, and refresh the cached membership plan."""
    planned, last = pl.get(membership.PLAN_FIELD), built.get(membership.PLAN_FIELD)
    if not planned or not last or not last.get("evidence") or pl.get("id_ledger"):
        return "membership changes, unverified prior output or a pinned ledger require a full Build"
    db = os.path.join(out, "common", "etc", "pesdb")
    try:
        state = membership.bind(planned, built)

        def identities(bound):
            return [(m["club"], m["team_id"],
                     (m["from"]["cid"], m["from"]["regulation"]),
                     (m["to"]["cid"], m["to"]["regulation"])) for m in bound["movements"]]

        if identities(state) != identities(last) or state["domestic_cup_rules"] != last["domestic_cup_rules"]:
            return "membership identity or domestic cup sources changed"
        raw = M.load(db, "Team.bin")
        shorts = {int.from_bytes(raw[o + W.T_ID:o + W.T_ID + 4], "little"):
                  text(raw[o + W.T_ABBR:o + W.T_ABBR + W.T_ABBR_LEN])
                  for o in range(0, len(raw) - W.T_REC + 1, W.T_REC)}
        if not teams.keys() <= shorts.keys():
            return "a renamed club is missing from the last Build"
        # Full Build allocates automatic abbreviations in club order. Reuse only
        # authored abbreviations whose explicit value and existing bytes agree.
        for league in (built.get("leagues") or []) + (built.get("others") or []):
            original = game_places(league)
            for place, tid in enumerate(league.get("teams") or []):
                if tid in teams and place not in original:
                    explicit = str(((league.get("club_abbrs") or [])[place:place + 1] or [""])[0] or "").strip()
                    if (not explicit
                            or short_name(explicit) != teams[tid][1] or teams[tid][1] != shorts[tid]):
                        return "membership quick Build cannot preserve club abbreviations"
        ents = M.load(db, "CompetitionEntry.bin")
        if membership.capture_effective(state, ents) != last.get("effective_membership"):
            return "membership rosters differ from the last Build's plan"
        if any(name for name, _short in teams.values()):
            apply_team_names(raw, teams)
            before = bytes(ents)
            order_named_clubs(base, built, db, raw, ents)
            if ents != before:
                return "club rename changes league order in a membership world"
    except (OSError, KeyError, ValueError, membership.Error):
        return "membership roster order could not be verified"
    state["evidence"] = last["evidence"]
    built[membership.PLAN_FIELD] = state
    return None


def put_names(out, names, base=None, built=None, *, reorder=True):
    """the names of carry_names into the world's Team.bin, Player.bin and ids file. A club renamed:
    the leagues list their clubs A-Z again (club_order, CompetitionEntry.bin), as a full Build does,
    and what a full Build takes from that order -- the placeholder clubs of a cup before its first
    season -- is picked again (repick)"""
    db = os.path.join(out, "common", "etc", "pesdb")
    if names["teams"]:
        path = os.path.join(db, "Team.bin")
        with open(path, "rb") as f:
            head = f.read()
        raw = bytearray(pesdb.wesys_unpack(head))
        apply_team_names(raw, names["teams"])
        with open(path + ".tmp", "wb") as f:
            f.write(pesdb.wesys_pack(bytes(raw), head[:3]))
        os.replace(path + ".tmp", path)
        if reorder and built is not None and base and any(nm for nm, _s in names["teams"].values()):
            epath = os.path.join(db, "CompetitionEntry.bin")
            with open(epath, "rb") as f:
                ehead = f.read()
            ents = bytearray(pesdb.wesys_unpack(ehead))
            was = bytes(ents)
            regs = order_named_clubs(base, built, db, raw, ents)
            if bytes(ents) != was:
                repick(out, was, ents, regs, built)
                with open(epath + ".tmp", "wb") as f:
                    f.write(pesdb.wesys_pack(bytes(ents), ehead[:3]))
                os.replace(epath + ".tmp", epath)
    if names["players"]:
        import playeredit as E
        path = os.path.join(db, "Player.bin")
        with open(path, "rb") as f:
            head = f.read()
        raw = bytearray(pesdb.wesys_unpack(head))
        for o in range(0, len(raw) - E.P_REC + 1, E.P_REC):
            nm = names["players"].get(int.from_bytes(raw[o + E.P_ID:o + E.P_ID + 4], "little"))
            if nm:
                raw[o + E.P_NAME:o + E.P_NAME + E.P_NAME_LEN * E.P_NAME_SLOTS] = E.name_slots(nm)
        with open(path + ".tmp", "wb") as f:
            f.write(pesdb.wesys_pack(bytes(raw), head[:3]))
        os.replace(path + ".tmp", path)
    if names["ids"] is not None:
        with open(os.path.join(out, PLAYER_IDS) + ".tmp", "w", encoding="utf-8") as f:
            f.write(json.dumps(names["ids"], sort_keys=True))
        os.replace(os.path.join(out, PLAYER_IDS) + ".tmp", os.path.join(out, PLAYER_IDS))


def _put_kits(kw, out, ours):
    """the kits made in kw in place of the last Build's in out: under mkkits.TEAM_DIR and
    TEXTURE_DIR, the files the last Build wrote there (the manifest, ours) go, the new ones come
    in; a file someone put there by hand stays. A file of kw's mkkits.SAME_LIST is the world's own,
    byte for byte what the kits are now: it stays where it is, as one of ours (27.11.2026).
    ours is brought up to date. Returns (the files put, the files left as they were)"""
    import mkkits
    dirs = (mkkits.TEAM_DIR + "/", mkkits.TEXTURE_DIR + "/")
    new = {r for r in built_files(kw) if r.startswith(dirs)}
    same = set()
    try:
        with open(os.path.join(kw, mkkits.SAME_LIST), encoding="utf-8") as f:
            same = {l.rstrip("\n") for l in f if l.startswith(dirs)} - new
    except OSError:
        pass
    same = {r for r in same if os.path.isfile(os.path.join(out, r))}
    for rel in same:
        ours.setdefault(rel, "")     # not a picture (.bin, .ftex): write_manifest records no hash
    for rel in [r for r in ours if r.startswith(dirs) and r not in new and r not in same]:
        try:
            os.remove(os.path.join(out, rel))
        except OSError:
            pass
        del ours[rel]
    for rel in sorted(new):
        dst = os.path.join(out, rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        os.replace(os.path.join(kw, rel), dst)
        ours[rel] = file_hash(dst) if picture(rel) else ""     # as write_manifest records it
    # the record of the kit files (B-perf 30.11.2026): a move keeps each file's size and time, so it holds
    # for the world as it is now
    if os.path.isfile(os.path.join(kw, mkkits.KITS_MANIFEST)):
        os.replace(os.path.join(kw, mkkits.KITS_MANIFEST), os.path.join(out, mkkits.KITS_MANIFEST))
        ours.setdefault(mkkits.KITS_MANIFEST, "")
    return len(new), len(same)


EDITED = ".modstudio-edited"              # modstudio.worlds.EDITED


def keep_added(old, new, log=print, gone=(), hashes=None, same=()):
    """carry into the new build the pictures someone put in the old world folder by hand (a crest
    in common/render/symbol/flag, Xxspedd 04.10.): a Build replaces the whole folder.
    - a file the last Build did not write, and this one does not either: copied over
    - a picture the last Build wrote and someone replaced: theirs stays, as long as this Build
      writes the same picture as the last one (a crest set in the recipe since then wins)
    - gone: the files of a picture whose source is not on this PC (a ready world from a zip, built
      again here): the world's own stay, byte for byte, not a drawn badge (B85)
    A world built before the manifest existed keeps only the pictures this Build does not write.
    hashes: {rel: hash} of the new build's pictures (write_manifest's), same: the files the new build
    copied from the old one as the last Build left them (drawn_before): neither is read again."""
    ours = {}
    try:
        with open(os.path.join(old, MANIFEST), encoding="utf-8") as f:
            for line in f:
                rel, _t, h = line.rstrip("\n").partition("\t")
                if rel:
                    ours[rel] = h
        known = True
    except OSError:
        known = False
    made = built_files(new)
    kept = []
    # .modstudio marks a world installed from a zip (installer.ready_world): once built on this PC
    # it is not one any more, and kept it would switch Build off for the world just built (0.2.4)
    # fl26ids-ledger.json: the id ledger of the zip the world came from (idledger.LEDGER), not a file
    # someone added; export writes the world's own (review 17.11.2026)
    # SWITCHED: the last Build's Switch on record, never a file of the next world (B-perf 30.11.2026)
    for rel in sorted(built_files(old) - {MANIFEST, ".modstudio", EDITED, "fl26ids-ledger.json", SWITCHED}):
        src, dst = os.path.join(old, rel), os.path.join(new, rel)
        if rel not in made:
            if (rel not in ours) if known else picture(rel):
                kept.append(rel)
        elif known and ours.get(rel) and picture(rel) and rel not in same:
            if ((hashes or {}).get(rel) or file_hash(dst)) == ours[rel] and file_hash(src) != ours[rel]:
                kept.append(rel)
    for rel in kept:
        dst = os.path.join(new, rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(os.path.join(old, rel), dst)
    def copied(rel):                      # pictures put it there from the old world, untouched since (27.11.2026)
        try:
            return rel in same and tuple(stat_of(os.path.join(new, rel))) == tuple(same[rel][:2])
        except (OSError, TypeError, IndexError):
            return False
    theirs = [rel for rel in sorted(gone)
              if rel not in kept and os.path.isfile(os.path.join(old, rel)) and not copied(rel)]
    n_own = len([rel for rel in gone if rel not in kept and copied(rel)])
    # a world from a zip made editable stays one (worlds.make_editable): every Build of it backs it up
    theirs += [EDITED] if os.path.isfile(os.path.join(old, EDITED)) else []
    for rel in theirs:
        dst = os.path.join(new, rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(os.path.join(old, rel), dst)
    if [r for r in theirs if r != EDITED] or n_own:
        log("  kept %d picture file(s) of the world whose source is not on this PC"
            % (len([r for r in theirs if r != EDITED]) + n_own))
    if kept:
        log("  kept %d file(s) you added to the world folder (%s%s); Import crests puts them in the recipe"
            % (len(kept), ", ".join(kept[:3]), " ..." if len(kept) > 3 else ""))
    return kept


def is_live(world, game):
    """is <world> the one the modules read now (the world line of modules/fl26world.txt)?"""
    return world is not None and live_world(game) == world


def live_world(game):
    """the world the modules read now (the world line of modules/fl26world.txt), or None.
    B295 (pepponeee98 30.10.): the whole rest of the line is the name, as fl26world.read reads it --
    split() took "_FL26MyWorld 1.4B" for "_FL26MyWorld", another world of his: the modules check
    held the switched-on world's regions against that one's ("older or damaged" after every Switch
    it on), and a Build of the live world did not switch it on again"""
    try:
        with open(os.path.join(siderdir.find(game), "modules", MARK), encoding="utf-8", errors="replace") as f:
            # the file opens with its "# fl26world 1" header; the name is on the "world" line
            for line in f:
                line = line.strip()
                if line == "world" or line.startswith(("world ", "world\t")):
                    return line[6:].strip() or None
    except (OSError, BuildError):
        pass
    return None


def world_modules(game, world=None):
    """{module: its file} of the modules a world brings in livecpk\\<world>\\modules (fl26regions and
    fl26regnames, lbpack.PER_WORLD: they name its own competitions and countries, so they are made
    at its Build and not shipped in the pack); world None: the live one. {} when it has none"""
    world = world or live_world(game)
    if not world:
        return {}
    try:
        d = os.path.join(siderdir.find(game), "livecpk", world, "modules")
        return {f[:-4].lower(): os.path.join(d, f) for f in sorted(os.listdir(d)) if f.lower().endswith(".lua")}
    except (OSError, BuildError):
        return {}



def sudamericana_first_plan(stages, continental_places):
    """Plan the modern Sudamericana national first stage from logical SUD_FIRST places.

    Exactly 32 clubs enter, paired inside their domestic source. A staged cup-winner
    row is (cup, 0, ..., alt=league); it is grouped with that league and seeded as the
    strongest domestic place. The 12 direct group places use ccup_entry(), so cup-winner
    destinations keep the same fallback semantics as every other continental cup.
    """
    first = [(r, pos, alt) for r, pos, comp, _stage, alt in stages
             if comp == fl26world.SUD_FIRST]
    if not first:
        return None
    if len(first) != 2 * SAM_FIRST_TIES:
        raise BuildError("modern Sudamericana first stage: %d clubs -- exactly 32 required" % len(first))
    if len(set(first)) != len(first):
        raise BuildError("modern Sudamericana first stage: the same domestic place is listed twice")

    by_source = {}
    for reg, pos, alt in first:
        source = alt if pos == CUP_WINNER and alt else reg
        by_source.setdefault(source, []).append((reg, pos, alt))

    # No country/source quota is imposed. Pair inside a source while possible,
    # then pair one leftover from odd-sized sources across sources.
    ties, leftovers = [], []
    for source in sorted(by_source):
        entries = sorted(by_source[source], key=lambda e: (e[1], e[0]))
        while len(entries) >= 2:
            ties.append([entries.pop(), entries.pop(0)])
        if entries:
            leftovers.append(entries[0])

    if len(leftovers) % 2:
        raise BuildError(
            "modern Sudamericana first stage: internal pairing error -- "
            "%d unpaired club(s)" % len(leftovers)
        )
    for i in range(0, len(leftovers), 2):
        ties.append([leftovers[i + 1], leftovers[i]])

    if len(ties) != SAM_FIRST_TIES:
        raise BuildError("modern Sudamericana first stage: %d ties -- exactly 16 required" % len(ties))

    direct_raw = [(r, pos, alt) for r, pos, comp, alt in continental_places if comp == SUDAM]
    if len(direct_raw) != 12:
        raise BuildError("modern Sudamericana groups: %d direct clubs -- exactly 12 required" % len(direct_raw))
    if len(set(direct_raw)) != len(direct_raw):
        raise BuildError("modern Sudamericana groups: the same direct domestic place is listed twice")
    first_key = {(alt if pos == CUP_WINNER and alt else r, pos) for r, pos, alt in first}
    direct_key = {(alt if pos == CUP_WINNER and alt else r, pos) for r, pos, alt in direct_raw}
    if first_key & direct_key:
        raise BuildError("modern Sudamericana: a domestic place is both direct to groups and in the first stage")
    direct = [ccup_entry(r, pos, alt) for r, pos, alt in direct_raw]
    return {"ties": ties, "direct": direct}


def prepare_sudamericana_first(pl, root, db, log=print):
    """Build the internal 16-tie one-match competition and replace Suda's group
    entry list with 12 direct + 4 Libertadores-F3 losers + 16 first-stage winners.
    Returns the master regulation id, or None when the modern first stage is off.
    """
    q = pl.get("suda_first")
    if not q:
        return None
    sud = next((c for c in pl.get("ccups") or [] if c.get("number") == SUDAM), None)
    if not sud:
        raise BuildError("modern Sudamericana first stage: Copa Sudamericana was not planned")
    import mkeuropo
    cid, (master,) = helper_ids(pl, db, "conmebol:" + SAM_FIRST_CODE)
    try:
        # Keep the technical helper in continental region 1: region 0 prevents
        # all of its regulation replicas from becoming live at runtime. Its
        # neutral file confederation keeps it out of League Info's CONMEBOL icons;
        # fl26swiss hides the helper itself from Competition Info.
        mkeuropo.prerounds_single(db, root, cid, SAM_FIRST_CODE, SAM_FIRST_NAME,
                                  [(master, SAM_FIRST_TIES)], log=log, one_match=True,
                                  region=1, confederation=0)
    except SystemExit as e:
        raise BuildError("Sudamericana first stage: %s" % e)
    sud["groups"] = 8
    sud["entry"] = (list(q["direct"]) + [(LIB_QUAL, QUAL_LOSER)] * SAM_LIB_LOSERS
                    + [(master + 1024 * (k + 1), 0) for k in range(SAM_FIRST_TIES)])
    q["cid"], q["reg"] = cid, master
    log("  Sudamericana first stage: competition %d reg %d, 32 clubs / 16 one-match ties -> groups"
        % (cid, master))
    return master


def cup_pre_code(cup):
    """the competition code of a continental cup's preliminary round (its helper competition)"""
    return "FL_PRE%d" % cup["number"]


def cup_pre_name(cup):
    return "%s Preliminary Round" % cup["name"]


def cup_pre_table_name(cup):
    """the round's name in the competition table and its regulations, which hold 24 bytes: the
    cup's own name (as the Sudamericana's first stage is "Copa Sudamericana" there), cut when
    longer. The name a player reads is cup_pre_name (cup_emblems). The Build of 11.11. stopped
    here: "CAF Champions League Preliminary Round" is 38 bytes and went into the table as it was"""
    return cup["name"].encode("utf-8")[:24].decode("utf-8", "ignore").rstrip()


def prepare_cup_prelims(pl, root, db, log=print):
    """Build the helper competition of every planned cup's preliminary round (ccup_pre_plan) -- one
    match a tie, a copy of the Libertadores' qualifying round as the modern Sudamericana's first
    stage is -- and put its ties' ids in the cup's entries for the winners. Before continental(),
    which writes the cups with their entries."""
    import mkeuropo
    for cup in pl.get("ccups") or []:
        q = cup.get("pre")
        if not q or not q.get("ties"):
            continue
        code, n = cup_pre_code(cup), len(q["ties"])
        cid, (master,) = helper_ids(pl, db, CCUP_PRE_KEY + code)
        try:
            # region 1 and no confederation, as the Sudamericana's helper: region 0 keeps its
            # regulation replicas from becoming live
            mkeuropo.prerounds_single(db, root, cid, code, cup_pre_table_name(cup), [(master, n)], log=log,
                                      one_match=True, region=1, confederation=0)
        except SystemExit as e:
            raise BuildError("%s, preliminary round: %s" % (cup["name"], e))
        cup["entry"] = [(master + 1024 * (int(e[1]) + 1), 0) if e[0] == "pre" else tuple(e) for e in cup["entry"]]
        q["cid"], q["reg"] = cid, master
        log("  %s preliminary round: competition %d reg %d, %d clubs / %d one-match ties"
            % (cup["name"], cid, master, 2 * n, n))


def cup_prelim_lines(pl):
    """the world file's lpre lines of the cups' preliminary rounds (after continental(): the cup's
    knockout id). A cup winner's place names its national cup, with the league to go down from the
    first position no competition takes (alt_from) when the winner already has a place"""
    out, start = [], alt_from(pl)
    for cup in pl.get("ccups") or []:
        q = cup.get("pre")
        if not q or not q.get("reg"):
            continue
        regs = {int(r): reg for r, reg in cup.get("winners") or []}
        words, alt = [], []
        for i, e in enumerate((e for tie in q["ties"] for e in tie), 1):
            if e[0] == "cup":
                if not regs.get(int(e[1])):
                    raise BuildError("%s, preliminary round: the cup winner of league %s, but its country has no cup"
                                     % (cup["name"], e[1]))
                words.append("%d:%d" % (regs[int(e[1])], CUP_WINNER))
                alt.append("%d:%d:%d" % (i, int(e[1]), min(start.get(int(e[1]), 1), 63)))
            else:
                words.append("%d:%d" % (int(e[0]), int(e[1])))
        out.append("lpre %d cup=%d fill=%d days=%d,%d entry=%s single=1%s" % (
            q["reg"], cup["ko"], q["fill"], q["day"], q["day"], ",".join(words),
            (" alt=" + ",".join(alt)) if alt else ""))
    return out


def lpre_entry_text(entries):
    """(entry text, optional alt text) for lpre world lines.

    An entry may be (source, rank) or (source, rank, fallback_source). The latter is
    used only for a cup-winner slot: alt stores 1-based entry index, fallback source,
    and first fallback rank.
    """
    words, alt = [], []
    for i, e in enumerate(entries, 1):
        reg, rank = int(e[0]), int(e[1])
        fallback = int(e[2]) if len(e) > 2 and e[2] else 0
        words.append("%d:%d" % (reg, rank))
        if rank == CUP_WINNER and fallback:
            alt.append("%d:%d:1" % (i, fallback))
    return ",".join(words), (" alt=" + ",".join(alt)) if alt else ""


def sudamericana_first_line(pl):
    q = pl.get("suda_first")
    if not q or not q.get("reg"):
        return []
    sud = next((c for c in pl.get("ccups") or [] if c.get("number") == SUDAM), None)
    if not sud or not sud.get("ko"):
        raise BuildError("Sudamericana first stage: group cup has no knockout regulation")
    entries = [e for tie in q["ties"] for e in tie]
    entry, alt = lpre_entry_text(entries)
    return ["lpre %d cup=%d fill=%d days=%d,%d entry=%s single=1%s" % (
        q["reg"], sud["ko"], conmebol_fills(pl.get("settings"))["sam_first"], plan_conmebol_days(pl)["sudamericana_first"][0],
        plan_conmebol_days(pl)["sudamericana_first"][0], entry, alt)]


def sudamericana_playoffs(pl, root, db, log=print):
    """Build the modern Sudamericana post-group play-off.

    Tie k: Libertadores group (H..A) third v Sudamericana group (A..H)
    runner-up. The runtime waits until both group stages are complete, fills the
    eight two-leg ties, then builds the round of 16 from the eight Suda group
    winners plus these eight play-off winners.
    """
    sud = next((c for c in pl.get("ccups") or [] if c.get("number") == SUDAM), None)
    if not sud or not pl.get("suda_first") or not sud.get("ko") or sud.get("groups") != 8:
        return []
    import mkeuropo
    cid, (master,) = helper_ids(pl, db, "conmebol:" + SPO_CODE)
    try:
        # Same runtime/presentation split as the first stage: live in region 1,
        # neutral to League Info, and hidden as a standalone Competition Info item.
        mkeuropo.prerounds_single(db, root, cid, SPO_CODE, SPO_NAME,
                                  [(master, 8)], log=log, one_match=False,
                                  region=1, confederation=0)
    except SystemExit as e:
        raise BuildError("Sudamericana play-off: %s" % e)

    spo = plan_conmebol_days(pl)["sudamericana_playoff"]
    if conmebol_real(pl.get("settings")):
        pl["spo_cid"] = cid              # #178, pictures(): the Sudamericana's emblem for it (tools/conmebol worlds only)
    entry = []
    for k in range(8):
        entry += [(LIB_GROUPS + 1024 * (8 - k), 3),
                  (sud["reg"] + 1024 * (k + 1), 2)]

    log("  %s: competition %d reg %d, 8 two-leg ties on days %d/%d; "
        "Suda runners-up v Libertadores thirds -> round of 16 reg %d"
        % (SPO_NAME, cid, master, spo[0], spo[1], sud["ko"]))
    return ["lpre %d cup=%d fill=%d days=%d,%d entry=%s poko=1" % (
        master, sud["ko"], conmebol_fills(pl.get("settings"))["spo"], spo[0], spo[1],
        ",".join("%d:%d" % e for e in entry))]


def reject_legacy_libq_with_modern(recipe, leagues, stages):
    """Do not mix native/legacy Libertadores qualifying with modern F1/F2.

    Competition 4 is the game's generic/native Libertadores qualifying target.
    In a modern world F1 and F2 feed that native round as F3, so a domestic
    place sent directly to competition 4 would bypass F1/F2 and corrupt the
    intended 6 -> 3, 13 + 3 -> 8, 8 -> 4 chain.

    In custom CONMEBOL mode, competition 4 is not a domestic destination:
    Fase 3 is filled only by the eight Fase-2 winners. Vanilla worlds never call
    this guard and keep the game's original Libertadores untouched.
    """
    where = []

    for p in leagues:
        for e in p.get("europe") or []:
            try:
                comp = int(e[1])
            except (TypeError, ValueError, IndexError):
                continue
            if comp == 4:
                where.append(p.get("name") or "a new league")
                break

    for rid, places in (recipe.get("game_europe") or {}).items():
        for e in places or []:
            try:
                comp = int(e[1])
            except (TypeError, ValueError, IndexError):
                continue
            if comp == 4:
                where.append("game regulation %s" % rid)
                break

    if not where:
        return

    raise BuildError(
        "modern Libertadores qualifying is enabled, but the legacy "
        "'Libertadores qualifying' destination is also assigned (%s). "
        "Remove the legacy destination and use Phase 1 / Phase 2 instead; "
        "Phase 3 is filled automatically by the eight Phase-2 winners."
        % ", ".join(where)
    )


def libq_plan(stages):
    """Return the modern Libertadores F1/F2 access plan.

    Entries keep an optional fifth-field fallback from the staged access tuple. For a
    cup-winner destination this means (cup regulation, 0, league source), so runtime can
    cascade to the next eligible club of the same domestic source. F3 itself has no direct
    domestic entrants in the modern format.
    """
    f1 = [(r, pos, alt) for r, pos, comp, _stage, alt in stages
          if comp == fl26world.LIB_F1]
    f2 = [(r, pos, alt) for r, pos, comp, _stage, alt in stages
          if comp == fl26world.LIB_F2]
    f3 = [(r, pos, alt) for r, pos, comp, _stage, alt in stages
          if comp == fl26world.LIB_F3]

    modern = bool(f1 or f2)
    if not modern:
        return None

    if len(f1) != 6:
        raise BuildError("modern Libertadores qualifying: phase 1 has %d clubs -- exactly 6 required" % len(f1))
    if len(f2) != 13:
        raise BuildError("modern Libertadores qualifying: phase 2 has %d domestic clubs plus 3 phase-1 winners -- exactly 13 domestic clubs required" % len(f2))
    if f3:
        raise BuildError("modern Libertadores qualifying: phase 3 has %d direct domestic club(s), but its 8 places must all be the winners of phase 2" % len(f3))

    keys = [(alt if pos == CUP_WINNER and alt else r, pos) for r, pos, alt in f1 + f2]
    if len(set(keys)) != len(keys):
        raise BuildError("modern Libertadores qualifying: the same domestic place is listed in more than one qualifying phase")

    return {"phase1": f1, "phase2": f2}


# Modern CONMEBOL (mato 25.10., antonimus): a two-legged tie level on aggregate goes straight to
# penalties -- no away goals -- in the Libertadores qualifying phases, its play-off (8) and
# knockout (10) and the Copa Sudamericana. The game's Libertadores rows have away goals on, extra
# time off and penalties on (CompetitionRegulation +0x10 bits 24, 25 and 27,
# docs/research/research-findings.md) and our phases are copies of regulation 8; the Copa
# Sudamericana's knockout, from the continental cups' template, has extra time on. Both bits are
# cleared, so every one of them ends as the Libertadores' does. The Recopa (one match) keeps its
# extra time. A world without the modern competitions keeps the game's rows.
AWAY_GOALS, EXTRA_TIME = 1 << 24, 1 << 25


def modern_conmebol_no_away_goals(pl, db, log=print):
    """Clear the away goals rule and extra time on every regulation of the modern CONMEBOL
    competitions in the world's tables in <db>; returns how many rows had either."""
    if not (pl.get("libq") or pl.get("suda_first")):
        return 0
    cids = {M.SHIPPED_CID["COPA_LIBERTADORES"]}
    for code in (LIBQ_CODE, SAM_FIRST_CODE, SPO_CODE):
        got = (pl.get("cup_ids") or {}).get("conmebol:" + code) or {}
        if isinstance(got.get("cid"), int):
            cids.add(got["cid"])
    sud = next((c for c in pl.get("ccups") or [] if c.get("number") == SUDAM), None)
    if sud and isinstance(sud.get("cid"), int):
        cids.add(sud["cid"])
    regs = M.load(db, "CompetitionRegulation.bin")
    n = 0
    for i in range(0, len(regs) - M.REG + 1, M.REG):
        if M.reg_cid(regs, i) not in cids:
            continue
        rules = int.from_bytes(regs[i + 0x10:i + 0x14], "little")
        if rules & (AWAY_GOALS | EXTRA_TIME):
            regs[i + 0x10:i + 0x14] = (rules & ~(AWAY_GOALS | EXTRA_TIME)).to_bytes(4, "little")
            n += 1
    if n:
        with open(os.path.join(db, "CompetitionRegulation.bin"), "wb") as f:
            f.write(pesdb.wesys_pack(bytes(regs)))
    log("  modern CONMEBOL: no away goals or extra time in %d regulation row(s) of competitions %s"
        % (n, ", ".join(str(c) for c in sorted(cids))))
    return n


def libertadores_qualifying(pl, root, db, log=print):
    """Build Libertadores F1 and F2 and return their world-file lpre lines.

    Both phases live in one auxiliary competition copied from native
    Libertadores qualifying. F2 receives F1's three winners and its eight
    winners feed native Libertadores regulation 8 (F3).
    """
    q = pl.get("libq")
    if not q:
        return []

    import mkeuropo

    cid, (m1, m2) = helper_ids(pl, db, "conmebol:" + LIBQ_CODE, 2)

    # F1 = 3 ties; F2 = 8 ties.
    try:
        mkeuropo.prerounds_single(
            db,
            root,
            cid,
            LIBQ_CODE,
            LIBQ_NAME,
            [(m1, 3), (m2, 8)],
            log=log,
            one_match=False,
        )
    except SystemExit as e:
        raise BuildError("Libertadores qualifying: %s" % e)

    # F2 gets its 13 domestic entrants plus the three F1 winners.
    # First v last gives those three F1 winners to the first three listed
    # F2 entrants, following the previously validated implementation.
    full = list(q["phase2"]) + [
        (m1 + 1024 * (k + 1), 0, 0) for k in range(3)
    ]

    if len(full) != 16:
        raise BuildError(
            "Libertadores qualifying: phase 2 resolved to %d clubs, not 16"
            % len(full)
        )

    pairs = []
    for k in range(8):
        pairs += [full[15 - k], full[k]]

    d1, d2 = plan_conmebol_days(pl)["libertadores_1"], plan_conmebol_days(pl)["libertadores_2"]
    e1, a1 = lpre_entry_text(q["phase1"])
    e2, a2 = lpre_entry_text(pairs)

    lines = [
        "lpre %d cup=0 fill=%d days=%d,%d entry=%s po=1%s"
        % (m1, conmebol_fills(pl.get("settings"))["libq_1"], d1[0], d1[1], e1, a1),
        "lpre %d cup=0 fill=%d days=%d,%d entry=%s po=1 feed=8%s"
        % (m2, conmebol_fills(pl.get("settings"))["libq_2"], d2[0], d2[1], e2, a2),
    ]

    log(
        "  Libertadores qualifying: F1 competition %d reg %d "
        "(3 ties, days %d/%d), F2 reg %d "
        "(13 domestic + 3 F1 winners, days %d/%d) -> native F3 reg 8"
        % (
            cid,
            m1,
            d1[0],
            d1[1],
            m2,
            d2[0],
            d2[1],
        )
    )

    return lines

def uefa_country_table(base):
    import mkflags
    if not base:
        return {}
    try:
        return mkflags.countries(mkflags.table("Country", [base]))
    except (OSError, ValueError, SystemExit):
        return {}


def qual_rounds(pl, own=None):
    """the August qualifying rounds the world gets (fl26world.pick_rounds): as many as the European
    places it lists fill -- the play-offs alone with the game's own places"""
    uefa, _over = fl26world.uefa_places(all_places(pl) if own is None else own,
                                        pl.get("game_replace") or [], bool(pl.get("uecl")), place_rank(pl),
                                        pl.get("access_alias"), **uefa_access_options(pl))
    return fl26world.pick_rounds(uefa, bool(pl.get("uecl")))


def q1_tail(pl, base, uefa, countries=None):
    """FL 2027's first qualifying round (mato 06.11., notes/uefa-q1-srpanj.md): every UEFA
    association in (mato: "svi savezi"). The champions of the world's new top divisions in UEFA
    countries (uefakey.DEFAULT_ORDER: Russia left out) that have no European place in the uefa
    lines uefa, one league per country, in UEFA's association order -- as Champions League
    qualifying places (regulation, 1, 10, 0) for uefa_places' extra"""
    import mkflags
    import uefakey
    cty = uefa_country_table(base) if countries is None else countries
    name = lambda c: mkflags.title((cty.get(c) or ("", None))[0] or "")
    country = {p["rid"]: name(p.get("country")) for p in pl["leagues"] if p.get("rid")}
    country.update(fl26world.ACCESS_COUNTRY)
    placed = {country.get(fl26world.place_league(e)) for e in uefa}
    tail, seen = [], set()
    for p in pl["leagues"]:
        n = country.get(p.get("rid"))
        if (not p.get("rid") or p["rid"] in (pl.get("uefa_suppressed") or ()) or p.get("above") or p.get("exhibition") or n not in uefakey.DEFAULT_ORDER
                or n in placed or n in seen):
            continue
        seen.add(n)
        tail.append((uefakey.default_rank(n), p["rid"]))
    return [(rid, 1, fl26world.UCLQ, 0) for _n, rid in sorted(tail)]


def europe_rounds(pl, base, game, *, fl27=None, countries=None, own=None):
    """the qualifying rounds of the world being built and the Champions League qualifying places
    added for them: (rounds, extra). FL 2027: Prijedlog C with the wide Conference League
    (fl26world.CW_CONFIG) when the world's places with q1_tail fill it, else Prijedlog C
    (fl26world.C_CONFIG, mato 07.11.) when they fill that (Conference League places moved up,
    c_places), else Prijedlog A (fl26world.Q1_CONFIG) when they fill that; else, and always in FL
    2026, qual_rounds and none added. The places are counted as the build lists them, with the
    access list's regulations the tables do not have in their places (access_alias: FL 2027's
    Belgium, 115 for 155) -- counted without, Belgium's shipped places stood next to the recipe's
    own for 115 and C looked filled by three Champions League places more than it was"""
    if (bool(game and is_fl27(game)) if fl27 is None else fl27) and pl.get("uecl"):
        args = (all_places(pl) if own is None else own, pl.get("game_replace") or [],
                True, place_rank(pl), pl.get("access_alias"))
        opts = uefa_access_options(pl)
        uefa, _over = fl26world.uefa_places(*args, **opts)
        extra = (q1_tail(pl, base, uefa or fl26world.SHIPPED_ACCESS) if countries is None else
                 q1_tail(pl, base, uefa or fl26world.SHIPPED_ACCESS, countries))
        qw = fl26world.CW_CONFIG
        with_tail, _over = fl26world.uefa_places(*args, extra=extra, rounds=qw, **opts)
        if fl26world.pick_rounds_cw(with_tail):
            return list(qw), extra
        qc = fl26world.C_CONFIG
        with_tail, _over = fl26world.uefa_places(*args, extra=extra, rounds=qc, **opts)
        if fl26world.pick_rounds_c(with_tail):
            return list(qc), extra
        q1 = fl26world.Q1_CONFIG
        with_tail, _over = fl26world.uefa_places(*args, extra=extra, rounds=q1, **opts)
        if fl26world.pick_rounds_q1(with_tail):
            return list(q1), extra
    return qual_rounds(pl, own), []


def fit_uefa_access(pl, base, fl27, managed):
    """Read-only capacity fitting over this plan's UEFA rows and actual format selector.

    `managed` contains the (regulation, position, destination) generated by the
    ranking. Everything else stays in the access list as a fixed reservation.
    """
    import uefakey
    W = fl26world
    countries = uefa_country_table(base) if fl27 else {}
    order = list(pl.get("uefa_sources", {}).values())
    seeded = all_places(pl)
    key = lambda e: (W.place_league(e), e[1])
    mutable = {key(e): e[2] for e in seeded if (*key(e), e[2]) in managed}
    if len(mutable) != len(managed):
        raise BuildError("A ranked UEFA place could not be resolved to a unique planner entry")
    initial = set(mutable)
    uecl = bool(pl.get("uecl"))

    def compose(rows):
        own = [e for e in seeded if key(e) not in initial or e[2] != mutable[key(e)] or key(e) in rows]
        rounds, extra = europe_rounds(pl, base, None, fl27=fl27, countries=countries, own=own)
        args = (own, pl.get("game_replace") or [], uecl, place_rank(pl), pl.get("access_alias"))
        options = uefa_access_options(pl)
        effective, _ = W.uefa_places(*args, extra=extra, rounds=rounds, **options)
        if not effective:
            effective = W.SHIPPED_ACCESS
        accepted, overflow = uefakey.capacity_routes(effective, rounds, uecl)
        return {"rounds": rounds, "accepted": accepted, "overflow": overflow,
                "phase_room": W.direct_room(effective, rounds), "qual_room": W.qual_room(rounds)}

    fitted, routes = uefakey.fit_capacity(mutable, order, compose)
    return fitted, routes


def europe(root, db, log=print, uecl=True, name=None, rounds=(), avoid=()):
    """the European cups of the world being built (tables in <db>, the world folder <root>): the
    Champions League and Europa League league phase as one group of 36, then (uecl) mkuecl's
    clone of the Europa League, mkeuropo's play-offs, and the qualifying rounds in front of them
    of rounds ((competition, stage) pairs, qual_rounds), each in place. Returns the Conference
    League's entrants ([] without it) and the world file's qround lines. avoid: regulation ids the
    rounds CW_CONFIG adds to C_CONFIG's do not take (the last Build's cups', mkeuropo.qualifying).

    The league phase is built with the Conference League off too: fl26swiss.dll always runs
    1027/1029 as a league phase of 36 (the access list, the draw, the top 16 into the knockout),
    and in the game's own format those are group A of the Champions League and of the Europa
    League -- it tops group A up to 36 clubs and hands its top 16 to the round of 16 (issue #33:
    "if the Conference League is off, the Champions League and Europa League break")."""
    import mkreshape, mkeuropo
    args = ["--base", db, "--out", root]
    for r in RESHAPE:
        args += ["--reshape", r]
    said = call(mkreshape, args)
    for row in (1027, 1029):
        if "replica %d kept: 36 clubs" % row not in said:
            raise BuildError("the league phase reshape did not give group %d 36 clubs:\n%s" % (row, said))
    log("  Champions League and Europa League: league phase of 36 (groups 1027, 1029)")
    try:
        clubs = mkuecl.build(db, root, log=log, name=name) if uecl else []
        mkeuropo.build(db, root, log=log, uecl=uecl)
    except SystemExit as e:
        raise BuildError("%s: %s" % ("Conference League" if uecl else "Europa League play-off", e))
    # the rounds in front of the play-offs, and Prijedlog C's play-offs of 32 (fl26world.C_CONFIG)
    extra = [r for r in rounds if (r[1] or (r[0] and fl26world.q_size(rounds, r) > fl26world.PLAYOFF))
             and (uecl or r[0] != 2)]
    qlines = []
    if extra:
        try:
            qlines = mkeuropo.qualifying(db, root, extra, free_comp_ids(db)[1], log=log, avoid=avoid)
        except SystemExit as e:
            raise BuildError("qualifying rounds: %s" % e)
    return clubs, qlines


def out_of_ids(what):
    """the world has every competition the game takes: say what to take out (B154, Tysonche35
    18.10.: a league added to the Europack, and the testers then deleted the world's folder by hand)"""
    return BuildError("no free competition or regulation ids left for %s -- the world has all the "
                      "competitions the game takes (%d). Untick the national or super cups of countries "
                      "you don't play (My world > Cups > Cups of our countries / of the game's countries) "
                      "or take out a league, then Build again" % (what, W.CID_MAX))


def pinned_ids(pl, db, key):
    """free_comp_ids for the cup `key`: its ids of the last Build first when they are still free
    (pl["prev_cup_ids"]), and no other cup's old ids (audit 12.10.: a league added in front gave
    every cup after it new ids, and a career holds them)"""
    want = pl.get("prev_cup_ids") or {}
    cids, regs = free_comp_ids(db, low=pl.get("low_cids"), keep=cup_regs(want), keep_c=cup_cids_of(want))
    mine = want.get(key) or {}
    others_c = {w.get("cid") for k, w in want.items() if k != key}
    others_r = {v for k, w in want.items() if k != key for f, v in w.items() if f != "cid"}
    c0 = [mine["cid"]] if mine.get("cid") in cids else []
    r0 = [mine["reg"]] if mine.get("reg") in regs else []
    return (c0 + [c for c in cids if c not in others_c and c not in c0],
            r0 + [r for r in regs if r not in others_r and r not in r0])


def helper_ids(pl, db, key, nregs=1):
    """a competition id and `nregs` regulation ids for one of the modern CONMEBOL helper
    competitions (the Sudamericana's first stage and play-off, the Libertadores' phases 1 and 2;
    key "conmebol:<code>"): its own of the last Build first, as pinned_ids gives a cup's, and
    noted in the plan's cup_ids for the next. Review of #146: they took the first free ids every
    Build, so a league or cup added later moved them, and a career holds them. Returns
    (cid, [reg, ...]); the regulations' ties are reg + 1024 * k (mkeuropo.prerounds_single)"""
    cids, regs = pinned_ids(pl, db, key)
    mine = (pl.get("prev_cup_ids") or {}).get(key) or {}
    fields = ["reg"] + ["reg%d" % k for k in range(2, nregs + 1)]
    pinned = {mine.get(f) for f in fields if mine.get(f) in regs}
    rest = iter(r for r in regs if r not in pinned)
    got, seen = [], set()
    for f in fields:
        v = mine.get(f)
        if v not in pinned or v in seen:
            v = next(rest, None)
        if v is None or not cids:
            raise out_of_ids(key.partition(":")[2] or key)
        got.append(v)
        seen.add(v)
    pl.setdefault("cup_ids", {})[key] = dict({"cid": cids[0]}, **dict(zip(fields, got)))
    return cids[0], got


def concacaf_appearance(pl, number):
    return (pl.get("concacaf_appearance") or {}).get(str(number), {"name": concacaf.CUP_NAMES[number]})


def build_concacaf(pl, root, db, log=print, phases=None):
    integrated = pl.get("concacaf_integration") or {}
    if integrated:
        access = integrated["access"]
        sources = {str(s["id"]): s for s in integrated["sources"]}
        lines = []
        feeders = {}
        generated_ids = pl["concacaf_emblems"] = {}
        if access.get("leagues_cup", {}).get("ready"):
            generated = build_integrated_leagues(pl, root, db, access["leagues_cup"], integrated, log)
            if generated:
                lines.extend(generated)
                feeders["module:leagues_cup"] = pl["cup_ids"]["concacaf:FL_LC_KO"]["reg3"]
                generated_ids["-14"] = [entry["cid"] for key, entry in pl["cup_ids"].items()
                                        if key.startswith("concacaf:FL_LC_")]
        domestic_cups = {"cup:" + str(p["rid"]): p["own_cup"]["reg"]
                         for p in pl["leagues"] if p.get("own_cup")}
        if access.get("central_american_cup", {}).get("ready"):
            try:
                central_lines, knockout = build_integrated_central(pl, root, db, access["central_american_cup"], sources, log, phases or {}, domestic_cups)
            except concacaf.QualificationError as e:
                log("  CONCACAF: omitting Central American Cup (%s)" % e)
            else:
                lines.extend(central_lines)
                feeders["module:central_american_cup"] = knockout
                generated_ids["-15"] = [pl["cup_ids"][key]["cid"] for key in
                                        ("concacaf:FL_CAC_PROBE", "concacaf:FL_CAC_PLAYIN")]
        if access.get("caribbean_cup", {}).get("ready"):
            import caribbean
            key = "ccup:" + caribbean.CODE
            cid, (group, knockout) = helper_ids(pl, db, key, 2)
            previous = (pl.get("prev_cup_ids") or {}).get(key, {})
            if any(pl["cup_ids"][key].get(field) != value for field, value in previous.items()):
                raise BuildError("Caribbean Cup cannot preserve its previous competition or regulation IDs")
            try:
                lines.extend(caribbean.generate(db, root, {"configuration": integrated["configuration"],
                    "access": access["caribbean_cup"], "sources": sources},
                    cid, group, knockout, log, name=concacaf_appearance(pl, -13)["name"], cup_regs=domestic_cups))
            except concacaf.QualificationError as e:
                log("  CONCACAF: omitting Caribbean Cup (%s)" % e)
            except (ValueError, SystemExit) as e:
                raise BuildError("Caribbean Cup: %s" % e) from e
            else:
                feeders[caribbean.MODULE] = knockout
                generated_ids["-13"] = [cid]
        expected = {key for key, ready in access.get("champions_cup", {}).get("feeders", {}).items() if ready}
        actual = {key for key in concacaf.MODULES if "module:" + key in feeders}
        if expected != actual:
            config = dict(integrated["configuration"], modules={key: key in actual for key in concacaf.MODULES})
            final_access = concacaf.integration_access(config, integrated["sources"], integrated.get("aliases"))
            access["champions_cup"] = final_access["champions_cup"]
            if not access["champions_cup"]["ready"]:
                log("  CONCACAF: omitting Champions Cup; generated feeders require %s domestic places, configured %s" %
                    (access["champions_cup"]["required"], access["champions_cup"]["configured"]))
        if access.get("champions_cup", {}).get("ready"):
            import mkconcacaf
            cid, ko, helper_cid, pre = paired_concacaf_ids(pl, db, "ccup:" + concacaf.CODE,
                                                          "concacaf:" + mkconcacaf.HELPER_CODE)
            feeders.update(domestic_cups)
            try:
                lines.extend(mkconcacaf.generate(db, root, concacaf.explicit_champions_plan(integrated),
                                                 cid, ko, helper_cid, pre, name=concacaf_appearance(pl, concacaf.TARGET)["name"],
                                                 cup_regs=feeders, log=log))
                generated_ids[str(concacaf.TARGET)] = [cid, helper_cid]
            except (ValueError, SystemExit) as e:
                raise BuildError("Champions Cup: %s" % e) from e
        if phases:
            used = {int(row["source"].removeprefix("cup:"))
                    for row in access.get("caribbean_cup", {}).get("sources", ())}
            used.update(int(row["source"].removeprefix("cup:"))
                        for rows in access.get("champions_cup", {}).get("sources", {}).values()
                        for row in rows)
            if used.intersection(phases):
                from central_qualification import database_phase_shapes
                raw = M.load(db, "CompetitionRegulation.bin")
                rules = {u16(raw, i + M.R_ID): raw[i:i+M.REG] for i in range(0, len(raw), M.REG)}
                sizes = database_phase_shapes(rules)
                sums = pl.setdefault("season_sums", [])
                for rid in sorted(used.intersection(phases)):
                    parts = phases[rid]
                    if (1 < len(parts) <= 3 and all(p < 1024 and p in sizes for p in parts)
                            and len({sizes[p][0] for p in parts}) == 1 and not any(row[0] == rid for row in sums)):
                        sums.append([rid, *parts])
        pins = pl.setdefault("cup_ids", {})
        preserved = {"ccup:FL_CONCACAF", "ccup:FL_CARIBBEAN_CUP", "concacaf:FL_CCC_R1", "concacaf:FL_CAC_PROBE",
                     "concacaf:FL_CAC_PLAYIN", "concacaf:FL_LC_KO", *(f"concacaf:FL_LC_PHASE1_{i}" for i in range(1, 7))}
        for key, value in (pl.get("prev_cup_ids") or {}).items():
            if key in preserved:
                pins.setdefault(key, value)
        return lines
    if not pl.get("concacaf"):
        return []
    import mkconcacaf
    cup = next(c for c in pl["ccups"] if c.get("number") == concacaf.TARGET)
    cid, (ko,) = helper_ids(pl, db, "ccup:" + concacaf.CODE)
    key = "concacaf:" + mkconcacaf.HELPER_CODE
    cids, regs = pinned_ids(pl, db, key)
    cids, regs = [c for c in cids if c != cid], [r for r in regs if r != ko]
    if not cids or not regs:
        raise out_of_ids("CONCACAF Round One")
    helper, pre = cids[0], regs[0]
    pl.setdefault("cup_ids", {})[key] = {"cid": helper, "reg": pre}
    cups = {"cup:" + str(p["rid"]): (p.get("own_cup") or {}).get("reg")
            for p in pl["leagues"] if p.get("own_cup")}
    feeder_lines = []
    try:
        if pl["concacaf"]["modules"]["caribbean_cup"]:
            import caribbean
            car_key = "ccup:" + caribbean.CODE
            free_c, free_r = pinned_ids(pl, db, car_key)
            free_c = [c for c in free_c if c not in (cid, helper)]
            free_r = [r for r in free_r if r not in (ko, pre)]
            raw = M.load(db, "CompetitionRegulation.bin")
            occupied = {int.from_bytes(raw[i+2:i+4], "little") for i in range(0,len(raw),M.REG)}
            group = next((r for r in free_r if not {r+1024,r+2048} & occupied), None)
            old = ((pl.get("prev_cup_ids") or {}).get(car_key) or {}).get("reg2")
            knockout = next((r for r in [old, *free_r] if r in free_r and r != group), None)
            if not free_c or group is None or knockout is None:
                raise out_of_ids(caribbean.NAME)
            pl["cup_ids"][car_key] = {"cid": free_c[0], "reg": group, "reg2": knockout}
            feeder_lines = caribbean.generate(db, root, pl["concacaf"], free_c[0], group, knockout, log)
            cups[caribbean.MODULE] = knockout
        lines = mkconcacaf.generate(db, root, pl["concacaf"], cid, ko, helper, pre,
                                    name=cup["name"], cup_regs=cups, log=log)
    except (concacaf.QualificationError, SystemExit) as e:
        raise BuildError("CONCACAF: %s" % e) from e
    cup.update(cid=cid, reg=ko, ko=ko, runtime_ready=True, runtime_version=1, pre_reg=pre)
    pl["concacaf"]["runtime_ready"] = True
    pl["concacaf"]["runtime_version"] = 1
    return feeder_lines + lines


def paired_concacaf_ids(pl, db, primary, auxiliary, extra=0):
    """Allocate both families before either is emitted into the staged tables."""
    cids, regs = pinned_ids(pl, db, primary)
    old = (pl.get("prev_cup_ids") or {}).get(primary, {})
    others = (pl.get("prev_cup_ids") or {}).get(auxiliary, {})
    want = [old[k] for k in ("reg", "reg2")[:extra+1] if k in old]
    if not cids or len(regs) <= extra or any(r not in regs for r in want):
        raise out_of_ids(primary)
    got = (want + [r for r in regs if r not in want])[:extra+1]
    hc, hr = pinned_ids(pl, db, auxiliary)
    hcid = next((c for c in hc if c != cids[0]), None)
    hreg = next((r for r in hr if r not in got), None)
    if (hcid is None or hreg is None or (old.get("cid") not in (None, cids[0]))
            or others.get("cid") not in (None, hcid) or others.get("reg") not in (None, hreg)):
        raise out_of_ids(auxiliary)
    pins = pl.setdefault("cup_ids", {})
    pins[primary] = {"cid": cids[0], "reg": got[0]}
    if extra:
        pins[primary]["reg2"] = got[1]
    pins[auxiliary] = {"cid": hcid, "reg": hreg}
    return (cids[0], *got, hcid, hreg)


def build_integrated_central(pl, root, db, access, sources, log, split_phases, cup_regs):
    import central_probe as central
    import central_qualification as annual
    comps, regulations, _ = central.rows(db)
    by_comp = {M.comp_cid(row): row for row in comps}
    by_reg = {u16(row, M.R_ID): row for row in regulations}
    shapes = annual.database_phase_shapes(by_reg)
    totals = {row[0]: row[1:] for row in pl.get("season_sums") or []}
    seasons = {int(parts[1]): int(parts[2]) for line in season_lines(pl, db)
               if (parts := line.split())[0] == "season"}
    orders = {rid: teams for rid, _, _, teams in game_leagues(db)}
    grouped = concacaf.group_regional_places(access["sources"])
    words, places, tables = [], [], {}
    for index, (key, ranks) in enumerate(grouped.items()):
        source = sources[key]
        rid = int(key)
        cup = concacaf.regional_cup_reg(key, ranks, sources, cup_regs, by_reg)
        membership = int(source.get("membership_reg", rid))
        if membership not in by_reg:
            raise concacaf.QualificationError("missing league membership regulation %d" % membership)
        cid = M.reg_cid(by_reg[membership])
        phases = totals.get(rid) or split_phases.get(membership)
        if not phases and by_reg[membership][M.R_TYPE] == 9:
            phases = [pid for pid, row in by_reg.items() if pid in shapes and M.reg_cid(row) == cid]
        phases = phases or [membership]
        region = M.dec_region(by_comp[cid][M.REGION_OFF])
        calendar = seasons.get(region, int(region in annual.CALENDAR_REGIONS))
        tiered = central_phase_kind(phases, shapes)
        if tiered is None:
            raise concacaf.QualificationError("unsupported annual phases for regulation %d" % rid)
        words.extend([membership, calendar, cup, *(v for i, pid in enumerate(phases) for v in (pid, *shapes[pid], i if tiered else 0)),
                      *([0] * (4 * (annual.MAX_PHASES - len(phases))))])
        places.extend(index * 64 + rank for rank in ranks)
        tables[key] = orders.get(membership) or source.get("teams") or []
    width = len(annual.ASSOCIATIONS)
    if len(grouped) > width or len(places) != 20:
        raise concacaf.QualificationError("need twenty places across no more than seven eligible league sources")
    seeds = concacaf.initial_regional_field(grouped, tables)
    words.extend([0] * ((width - len(grouped)) * (3 + 4 * annual.MAX_PHASES)))
    cid, group, ko, helper_cid, helper = paired_concacaf_ids(pl, db, "concacaf:FL_CAC_PROBE", "concacaf:FL_CAC_PLAYIN", 1)
    try:
        central.generate_tables(db, root, cid, helper_cid, group, ko, helper, seeds, log,
                                name=concacaf_appearance(pl, -15)["name"])
    except (ValueError, SystemExit) as e:
        raise BuildError("Central American Cup: %s" % e) from e
    return ["central_probe 4 data=" + ",".join(map(str, [group, ko, helper, *words, *places]))], ko


LC_SIDE = 18                             # Liga MX clubs in a Leagues Cup (fl26leagues_phase.h LC_SIDE)


def leagues_cup_mexico(members):
    """the Liga MX side of the first Leagues Cup (2026) from the world's Liga MX membership, or None.
    B550 (antonimus_, 07.12.2026, beta 2): it had to be the game's own 18 clubs (leagues_probe.MX),
    so a Liga MX with NewLife's or new clubs lost the Leagues Cup, and the Champions Cup (3 of its
    places come from it) with it. Any 18 distinct clubs now; the game's field keeps its order, so a
    world that has it plays the same first edition as before. Later editions take the membership
    anyway (fl26leagues_probe.h lc_field_for_year)"""
    from leagues_probe import MX
    members = [t for t in members if isinstance(t, int)]
    if set(members) == set(MX) and len(members) == len(MX):
        return list(MX)
    if len(members) != LC_SIDE or len(set(members)) != LC_SIDE or any(not 0 < t < 0x3ffff for t in members):
        return None
    return members


def build_integrated_leagues(pl, root, db, access, integrated, log):
    from leagues_probe import KNOCKOUT, MLS, generate_tables
    mexico = next(s for s in integrated["sources"] if str(s["id"]) == access["sources"][1])
    membership = int(mexico.get("membership_reg", mexico["id"]))
    members = next((teams for rid, _, _, teams in game_leagues(db) if rid == membership), [])
    MX = leagues_cup_mexico(members)
    if MX is None or set(MX) & set(MLS):
        log("  CONCACAF: omitting Leagues Cup because the built Liga MX has %d club(s), not %d distinct ones"
            % (len(members), LC_SIDE))
        return []
    previous = pl.get("prev_cup_ids") or {}
    stems = [(f"concacaf:FL_LC_PHASE1_{batch+1}", 1) for batch in range(6)] + [("concacaf:FL_LC_KO", 3)]
    ids, assigned, used_regs = {}, set(), set()
    for key, nregs in stems:
        free, available = pinned_ids(pl, db, key)
        old = previous.get(key, {})
        cid = next((candidate for candidate in free if candidate not in assigned), None)
        if cid is None or old.get("cid") not in (None, cid):
            raise BuildError("Leagues Cup cannot preserve its competition ID for " + key)
        assigned.add(cid)
        fields = ("reg", "reg2", "reg3")[:nregs]
        pinned = {old[field] for field in fields if field in old}
        ids[key] = {"cid": cid}
        for field in fields:
            value = old.get(field)
            if value is None:
                value = next((r for r in available if r not in used_regs and r not in pinned), None)
            if value is None or value not in available or value in used_regs:
                raise BuildError("Leagues Cup cannot reserve a compatible regulation family for " + key)
            ids[key][field] = value
            used_regs.add(value)
    regs = [ids[key]["reg"] for key, _ in stems[:-1]]
    finals = [(ids[stems[-1][0]][field], ties) for field, (_, ties) in zip(("reg", "reg2", "reg3"), KNOCKOUT)]
    try:
        generate_tables(db, root, [value["cid"] for value in ids.values()], True, log, regs, finals, name=concacaf_appearance(pl, -14)["name"])
    except (ValueError, SystemExit) as e:
        raise BuildError("Leagues Cup: %s" % e) from e
    pl.setdefault("cup_ids", {}).update(ids)
    vector = [*regs, *MLS, *MX, 212, 242, *(r for r, _ in finals),
              membership]
    return ["leagues_probe 2 data=" + ",".join(map(str, vector))]


def share_slots(leagues):
    """a league on a shared id of the band (fl26world.SHARED_IDS) takes the Select Team slot of a
    league of its country that has one of its own -- the top one first (fewest divisions above),
    then the first in the list -- so the slot lists the clubs of both (fl26comptab lets leagues of
    ours of one country share a slot); NO_SLOT when its country has none: the league plays its
    season and is not in the list, as 183..185 do"""
    own = {}
    for p in sorted(leagues, key=lambda p: p.get("tier") or 1):
        if p["rid"] not in fl26world.SHARED_IDS and p["slot"] != fl26world.NO_SLOT:
            own.setdefault(p["country"], p["slot"])
    for p in leagues:
        if p["rid"] in fl26world.SHARED_IDS and p["rid"] not in fl26world.DEFAULT_SLOT:
            p["slot"] = own.get(p["country"], fl26world.NO_SLOT)     # none since B346: own slots


def cup_cids_of(cup_ids):
    """every competition id in a plan's cup_ids / prev_cup_ids"""
    return {w.get("cid") for w in (cup_ids or {}).values() if isinstance(w, dict) and isinstance(w.get("cid"), int)}


def cup_regs(cup_ids):
    """every regulation id (reg, ko, pre_reg, reg2, ...) in a plan's cup_ids / prev_cup_ids"""
    return {v for w in (cup_ids or {}).values() if isinstance(w, dict)
            for f, v in w.items() if f != "cid" and isinstance(v, int)}


def split_phase_ids(pl, db, splits):
    """regulation ids for the phases of `splits` (one per group, and the regular phase): the free
    ones from 191 to 255 first, the range every split before 08.11.2026 took, so a world of two
    splits keeps its ids; then, for more, the highest ids free_comp_ids leaves (the continental cups
    take theirs from the bottom of the same list), never a cup's id of the last Build. fl26swiss
    dates a phase by its id (split_dates), whatever the id."""
    need = sum(1 + len(p["split"]["groups"]) for p in splits)
    regs = M.load(db, "CompetitionRegulation.bin")
    used = {u16(regs, i + M.R_ID) & 0x3ff for i in range(0, len(regs), M.REG)}
    want = pl.get("prev_cup_ids") or {}
    held = cup_regs(want)
    # an id of the world's id ledger (SPENT) a league or cup of an earlier version had stays its own:
    # freed by a league taken out, it would move the phases after it
    low = [r for r in range(191, 256) if r not in used and r not in W.BAD_REG
           and r not in W.MOVED_REG.values() and r not in SPENT["rids"]]
    if len(low) >= need:
        return low[:need]
    high = [r for r in free_comp_ids(db, keep=held)[1] if r not in held and r not in low]
    if len(low) + len(high) < need:
        raise BuildError("%d split phases, but only %d regulation ids are free" % (need, len(low) + len(high)))
    return low + sorted(high[-(need - len(low)):])


SPENT = {"rids": set(), "cids": set()}   # build(): the id ledger's spent ids (plan's id_spent)


def free_comp_ids(db, reserved=(), low=False, keep=(), keep_c=()):
    """competition ids and regulation ids (from CCUP_REG_FROM) nothing in the world's tables in
    <db> uses, nor anything kept for later -- the leagues' ids, the band 320..499 and the top band
    920..1022 too, whether or not this game has it on; `low`: with the ids under 130 (low_cids).
    `keep`: the cups' regulation ids of the last Build -- one of them on the top band stays free for
    its cup (before band-wide a cup took 500..1023, and a career holds its id). SPENT: the ids of the
    world's id ledger no other cup may take; keep and keep_c (a cup's own ids) still come back"""
    comp, regs = M.load(db, "Competition.bin"), M.load(db, "CompetitionRegulation.bin")
    used_cid = {M.comp_cid(comp, i) for i in range(0, len(comp), M.COMP)}
    used_reg = {u16(regs, i + M.R_ID) & 0x3ff for i in range(0, len(regs), M.REG)}
    taken = (used_reg | CCUP_KEEP | W.BAD_REG | set(W.MOVED_REG.values())
             | (set(fl26world.DEFAULT_SLOT) - set(fl26world.TOP_BAND))    # the top band: below, with keep
             | set(fl26world.NO_SLOT_IDS) | set(fl26world.SHARED_IDS) | set(fl26world.SKIP_IDS)
             | (set(fl26world.TOP_BAND) - set(keep)) | set(reserved) | (SPENT["rids"] - set(keep)))
    used_cid = used_cid | (SPENT["cids"] - set(keep_c))
    return ([c for c in W.cid_pool(CID_FROM, low, keep=set(keep_c)) if c not in used_cid and c != UECL_CID and c not in AVOID_CIDS],
            [r for r in range(CCUP_REG_FROM, fl26world.BASE_ID_LIMIT) if r not in taken])


def like_reg(db, code):
    """the regulation id of the shipped competition coded `code` (its first row)"""
    comp, regs = M.load(db, "Competition.bin"), M.load(db, "CompetitionRegulation.bin")
    row = M.find_code(comp, code)        # by code, or by its shipped id (GitHub #54)
    cid = None if row is None else M.comp_cid(comp, row * M.COMP)
    return next((u16(regs, i * M.REG + M.R_ID) for i in range(len(regs) // M.REG)
                 if cid is not None and M.reg_cid(regs, i * M.REG) == cid), None)


# The Select Team list is ordered by region first, in the order of a list of 28 region ids in
# the exe (0x1427d5760; the comparator 0x140eadae0): the club competitions, then Europe, Latin
# America and Asia, each alphabetical with its "other" group last. fl26catlist.lua copies that
# list and appended our regions 29..127 after it, so a new country came after Thailand whatever
# its name. The `order` line puts each of our countries in its continent, by name.
SHIPPED_REGIONS = [                       # (region, name, confederation); None = a group
    (1, None, 0), (26, None, 0),
    (8, "Belgium", 2), (12, "Denmark", 2), (2, "England", 2), (3, "France", 2), (5, "Italy", 2),
    (7, "Netherlands", 2), (6, "Portugal", 2), (9, "Russia", 2), (15, "Scotland", 2),
    (4, "Spain", 2), (10, "Greece", 2), (27, "Turkey", 2), (22, None, 2),
    (17, "Argentina", 4), (16, "Brazil", 4), (18, "Chile", 4), (19, "Colombia", 4), (23, None, 4),
    (21, "China", 3), (28, "Saudi Arabia", 3), (24, None, 3),
    (25, None, 9),
]
CONTINENT = {2: 2, 3: 3, 4: 4, 6: 4, 7: 3, 5: 5}   # confederation -> block: CONCACAF with the
                                                    # Americas, OFC with Asia, CAF a block of its own


# The recipe's "country_order" (Mod Studio's League order, 0.2.0): left out, the countries go by
# continent as above; "az", every country A-Z; a list of country names, that order (a country
# it does not name goes after them, by continent). The countries then come first as one run in
# that order, and the club competitions, the "other" groups and Classic Teams after them in
# their own order -- in Select Team (the `order` line, the club competitions still at the top)
# and in the Kick Off / Edit list (the `kickorder` line, fl26comptab), where a country's
# leagues stay together in the order they had.
# (Not "league_order": that is the Leagues page's drag order of Mod Studio's own list since 0.1.8,
# a list of league keys -- read as country names it matched none and reordered Kick Off anyway.)
# The game's league slots in the Kick Off list (SHIPPED_SLOT's) and their countries; Germany,
# the USA and Japan have no region of their own in Select Team (they sit in the "other" groups),
# so they move only in Kick Off. Saudi Arabia has Thailand's old region 28 (Discord, LaraCroft).
# Region 10 / slot 94 is Greece in FL26 (Switzerland in PES 2021): named Switzerland, a Swiss league
# of ours sorted with it and Select Team showed the two glued together (Discord, LaraCroft 15.10.)
SLOT_COUNTRY = {7: "England", 50: "England", 8: "France", 52: "France", 9: "Italy", 53: "Italy",
                10: "Netherlands", 11: "Spain", 51: "Spain", 12: "Portugal", 13: "Brazil", 122: "Brazil",
                14: "Argentina", 15: "Chile", 16: "Germany", 17: "Usa", 18: "Japan", 88: "Belgium",
                91: "Russia", 94: "Greece", 96: "Turkey", 99: "Colombia", 102: "China",
                105: "Denmark", 114: "Scotland", 119: "Saudi Arabia"}
OTHER_CONFED = {"Germany": 2, "Usa": 6, "Japan": 3}


def moved_countries(base):
    """{regulation id: country} of the game's leagues that the tables in use give another
    country than the game ships in that regulation (game_league_countries v SHIPPED_COUNTRY):
    a database mod's moved leagues, UML 2026 v3's Ligue 1 in the Russian Premier Liga's place.
    Empty with the game's own tables."""
    return {r: nm for r, nm in game_league_countries(base).items()
            if r in SHIPPED_COUNTRY and nm != SHIPPED_COUNTRY[r]}


def slot_countries(base):
    """{Kick Off slot: country} of the game's league slots (SHIPPED_SLOT): SLOT_COUNTRY's, but
    the country of the league the tables in use have there when a database mod moved another
    country's league into it (moved_countries) -- the slot's regulation, or the league whose
    phase it is (Belgium's regular season, MLS's First Round ...), by competition id"""
    moved = moved_countries(base)
    out = dict(SLOT_COUNTRY)
    if not moved:
        return out
    regs = M.load(base, "CompetitionRegulation.bin")
    cid_of = {u16(regs, i * M.REG + M.R_ID): M.reg_cid(regs, i * M.REG) for i in range(len(regs) // M.REG)}
    league_of = {c: r for r, c, _n, _t in game_leagues(base)}
    for reg, slot in sorted(SHIPPED_SLOT.items()):
        nm = moved.get(league_of.get(cid_of.get(reg)))
        if nm:
            out[slot] = nm
    return out


def order_countries(pl, base, confed):
    """[(country name, continent block)] of every country with a league in the game or the
    world, in the default order (by continent, A-Z within it) -- the League order dialog's list"""
    ids = country_ids(base)
    names, fids = dict((fid, nm) for nm, fid in ids), dict(ids)
    got = {nm: c for _r, nm, c in SHIPPED_REGIONS if nm}
    for nm, c in OTHER_CONFED.items():
        got.setdefault(nm, c)
    for nm in sorted(set(moved_countries(base).values())):     # a database mod's league in a game slot
        got.setdefault(nm, CONTINENT.get(confed.get(fids.get(nm)), 5))
    for p in pl.get("leagues") or []:
        c = p.get("country")                # an id once planned, the recipe's name before
        nm = c if isinstance(c, str) else names.get(c)
        if nm:
            got.setdefault(nm, CONTINENT.get(confed.get(fids.get(nm, c)), 5))
    blocks = (2, 4, 3, 5)
    return sorted(((nm, CONTINENT.get(c, c)) for nm, c in got.items()),
                  key=lambda x: (blocks.index(x[1]) if x[1] in blocks else 9, x[0].lower()))


def country_rank(pl, base, confed):
    """{country name: place} for the recipe's country_order, None for the default"""
    want = pl.get("country_order")
    if not want:
        return None
    every = [nm for nm, _c in order_countries(pl, base, confed)]
    if want == "az":
        seq = sorted(every, key=str.lower)
    else:
        seq = [nm for nm in want if nm in every]
        seq += [nm for nm in every if nm not in seq]
    return {nm: i for i, nm in enumerate(seq)}


def reorder_named(seq, name_of, rank):
    """seq with the entries that have a name (name_of) in rank order, together where the first
    of them was; the others keep their order around them"""
    at = [i for i, x in enumerate(seq) if name_of(x) in rank]
    if not at:
        return list(seq)
    moved = sorted((seq[i] for i in at), key=lambda x: (rank[name_of(x)], seq.index(x)))
    rest = [x for x in seq if name_of(x) not in rank]
    return rest[:at[0]] + moved + rest[at[0]:]


def kickorder_lines(pl, base, confed):
    """the world file's `kickorder <regulation>:<place>,...` line (fl26comptab): the Kick Off /
    Edit list's leagues by country, when the recipe has a country_order"""
    rank = country_rank(pl, base, confed)
    if rank is None:
        return []
    names = dict((fid, nm) for nm, fid in country_ids(base))
    out, slots = [], set()
    slot_country = slot_countries(base)
    for reg, slot in sorted(SHIPPED_SLOT.items()):
        nm = slot_country.get(slot)
        if nm in rank and slot not in slots:
            slots.add(slot)
            out.append((reg, rank[nm]))
    for p in pl["leagues"]:
        nm = names.get(p["country"])
        if nm in rank and p.get("slot", fl26world.NO_SLOT) != fl26world.NO_SLOT:
            out.append((p["rid"], rank[nm]))
    return ["kickorder " + ",".join("%d:%d" % x for x in out)] if out else []


# FL 2027 (mato 08.11.): Select Team and Competition Info open by confederation -- a row per
# confederation first, its leagues (countries) under it on Confirm (fl26confgroups.dll). The world
# file's `confgroups` line says which Select Team slot and which Competition Info region is in
# which group: 0 UEFA, 1 CONMEBOL, 2 CONCACAF, 3 AFC, 4 CAF, 5 OFC, from the country's
# confederation (Country.bin; Australia is AFC, Israel and Kazakhstan UEFA there). A slot or
# region the line leaves out stays a row of its own: the club competitions (regions 1, 26),
# Classic Teams (25), the national teams (slots 0..6), "Other" (257) and no slot (123); the
# game's "Other" group on slot 71 and its slot-256 row only when a league of ours sits there.
CONF_GROUP = {2: 0, 4: 1, 6: 2, 3: 3, 5: 4, 7: 5}     # confederation code -> group
CONF_GROUP_NAMES = ("UEFA", "CONMEBOL", "CONCACAF", "AFC", "CAF", "OFC")
GROUP_REGION_CONF = {22: 2, 23: 6, 24: 3}   # the shipped regions of no country: Other European,
                                            # the MLS's (USA), Other Asian
POOL_SLOT_CONF = {69: 2, 73: 4, 75: 5, 70: 3}   # the game's "other clubs" groups, when no league
                                                # of ours sits on their slot (fl26world.POOL_SLOTS)
CONFGROUPS_SKIP_SLOTS = set(range(7)) | {fl26world.NO_SLOT, fl26world.OTHER_SLOT}
CONFGROUPS_SKIP_REGIONS = {1, 26, 25}
CLUB_WORLD_CUP_CID = 1                      # the club competitions' category (region 1): 1 the Club
GROUP_CUPS_UEFA = (2, 3)                    # World Cup, 2 UCL, 3 UEL, 5 the Libertadores, 8 the AFC
GROUP_CUPS_GAME = ((1, 5), (3, 8))          # Champions League; 4 the UEFA Super Cup, 100.. the ICC
CONFNAME_UPPER = {"usa", "us", "dpr", "dr"}   # country_ids' title case: "Usa" is USA
# the recipe's "confederation_logos" {"UEFA": picture, ...}: a confederation's row in Select Team
# shows that logo (mato 09.11.: "zaboravili tu dodati logotipe konfederacija"), written as the
# emblem of competition 9900 + group -- no competition of the game's or ours, ids end below 512
CONF_EMBLEM_CID = 9900


def league_navigation(recipe):
    """Classic is opt-in. Omitted and older settings use the grouped view."""
    return "classic" if recipe.get("in_game_league_navigation") == "classic" else "grouped"


def conf_logo_defaults():
    """Optional pack artwork. Custom worlds and builds work without this folder."""
    try:
        root = os.path.join(pack_dir(), "confederation-logos")
    except BuildError:
        return {}
    defaults = {}
    for name in CONF_GROUP_NAMES:
        path = os.path.join(root, name + ".png")
        if os.path.isfile(path):
            defaults[name] = {"default": path}
            for mode in ("dark", "light"):
                variant = os.path.join(root, "%s_%s.png" % (name, mode))
                if os.path.isfile(variant):
                    defaults[name][mode] = variant
    return defaults


def conf_logos(pl, defaults=None):
    """{group: source} for FL27. A saved override may refer to the world's built copy."""
    if not FL27:
        return {}
    if defaults is None:
        defaults = conf_logo_defaults()
    have, kept = pl.get("confederation_logos") or {}, pl.get(CONF_KEPT) or ()
    logos = {}
    for g, name in enumerate(CONF_GROUP_NAMES):
        path = have.get(name)
        if path:
            if os.path.isfile(path) or name in kept:
                logos[g] = path
        elif name in defaults:
            logos[g] = defaults[name]["default"]
    return logos


CONF_KEPT = "_confederation_logos_kept"


def conf_logos_kept(pl, old):
    """B447 (juanjose6124, 13.11.): a world from a zip built again on the player's PC -- the recipe's
    logo pictures are on the PC that made the zip, conf_logos gave none, the world file lost its
    emblems= and every confederation's row in Select Team read CUSTOM CUP. The confederations whose
    emblem the world folder `old` already holds are noted in the plan: their row stays, and
    picture_jobs names their files as gone, which keep_added carries over."""
    have = pl.get("confederation_logos") or {}
    kept = [nm for g, nm in enumerate(CONF_GROUP_NAMES)
            if have.get(nm) and not os.path.isfile(have[nm]) and old
            and all(os.path.isfile(os.path.join(old, r)) for r in logo_files(CONF_EMBLEM_CID + g))]
    if kept:
        pl[CONF_KEPT] = kept
    else:
        pl.pop(CONF_KEPT, None)
    return kept


def confgroups_lines(pl, base, confed):
    """the world file's `confgroups slots=<slot>:<group>,... regions=<region>:<group>,...
    countries=<slot>:<Country.bin id>,... cups=<group>:<competition id>,...` line and its
    `confnames <id>:<name>|...` line (fl26confgroups.lua), FL 2027 only; none when the world has
    fewer than two groups. A slot or region two leagues of different confederations share is left
    out (no group, where it was); a slot of two countries gets none (a row of its own in its
    group). `cups` are a group's continental cups and the Club World Cup, what Competition Info
    shows on the confederation's right side (mato 08.11.: "za europu ... ucl, uel ... i klupski
    spk"), not the game's International Champions Cups."""
    if not FL27 or league_navigation(pl) == "classic":
        return []
    fids = dict(country_ids(base))
    named = {nm: c for _r, nm, c in SHIPPED_REGIONS if nm}
    named.update(OTHER_CONFED)

    def code_of(nm):
        return named.get(nm) if nm in named else confed.get(fids.get(nm))

    slots, regions, clash = {}, {}, set()

    def put(d, kind, k, code):
        g = CONF_GROUP.get(code)
        if g is None or k is None:
            return
        if d.get(k, g) != g:
            clash.add((kind, k))
        d.setdefault(k, g)

    ours, ctry = set(), {}

    def put_country(s, fid):
        if fid is None:
            return
        if ctry.get(s, fid) != fid:
            clash.add(("country", s))
        ctry.setdefault(s, fid)

    for p in pl["leagues"]:
        c = p.get("country")
        fid = fids.get(c) if isinstance(c, str) else c
        code = confed.get(fid)
        s = p.get("slot", fl26world.NO_SLOT)
        if s is not None and s != fl26world.NO_SLOT:
            ours.add(s)
            put(slots, "slot", s, code)
            put_country(s, fid)
        put(regions, "region", p.get("region"), code)
    for s, nm in sorted(slot_countries(base).items()):
        if s not in ours:
            put(slots, "slot", s, code_of(nm))
            put_country(s, fids.get(nm))
    for s, code in sorted(POOL_SLOT_CONF.items()):
        if s not in ours:
            put(slots, "slot", s, code)
    for r, nm, c in SHIPPED_REGIONS:
        put(regions, "region", r, c if nm else GROUP_REGION_CONF.get(r))
    slots = {s: g for s, g in slots.items() if s not in CONFGROUPS_SKIP_SLOTS and ("slot", s) not in clash}
    regions = {r: g for r, g in regions.items()
               if r not in CONFGROUPS_SKIP_REGIONS and ("region", r) not in clash}
    if len(set(slots.values())) < 2 and len(set(regions.values())) < 2:
        return []
    ctry = {s: c for s, c in ctry.items() if s in slots and ("country", s) not in clash}
    cups = [(g, CLUB_WORLD_CUP_CID) for g in range(len(CONF_GROUP_NAMES))]
    # the Intercontinental of a world with the Club World Cup of 32 (club_world_cup, keep_old):
    # FIFA's like the Club World Cup, so on every confederation's side too, and out of League Info
    ic = (pl.get("cup_ids") or {}).get(CWC_KEY_IC) if pl.get("club_world_cup") else None
    fifa = [ic["cid"]] if isinstance(ic, dict) and isinstance(ic.get("cid"), int) else []
    cups += [(g, c) for c in fifa for g in range(len(CONF_GROUP_NAMES))]
    cups += [(0, c) for c in GROUP_CUPS_UEFA] + ([(0, UECL_CID)] if pl.get("uecl") else [])
    cups += [(g, c) for g, c in GROUP_CUPS_GAME]
    conf_of = {n: code for n, _nm, _code, code, _e in fl26world.CCUPS}
    for c in pl.get("ccups") or []:
        g = CONF_GROUP.get(conf_of.get(c.get("number")))
        if g is not None and isinstance(c.get("cid"), int):
            cups.append((g, c["cid"]))
    names = {fid: " ".join(w.upper() if w.lower() in CONFNAME_UPPER else w for w in
                           (nm[:-len(" (%d)" % fid)] if nm.endswith(" (%d)" % fid) else nm).split())
             for nm, fid in fids.items()}
    used = sorted(set(ctry.values()))
    line = "confgroups slots=%s regions=%s countries=%s cups=%s" % (
        ",".join("%d:%d" % x for x in sorted(slots.items())),
        ",".join("%d:%d" % x for x in sorted(regions.items())),
        ",".join("%d:%d" % x for x in sorted(ctry.items())),
        ",".join("%d:%d" % x for x in cups))
    if fifa:
        line += " fifa=" + ",".join("%d:1" % c for c in fifa)
    logos = conf_logos(pl)
    if logos:
        line += " emblems=" + ",".join("%d:%d" % (g, CONF_EMBLEM_CID + g) for g in sorted(logos))
    named_c = [(c, names[c]) for c in used if names.get(c)]
    return [line] + (["confnames " + "|".join("%d:%s" % (c, nm.replace("|", "/")) for c, nm in named_c)]
                     if named_c else [])


def order_lines(pl, base, confed):
    """the world file's `order` line: the Select Team list's region order with our countries
    in it (see SHIPPED_REGIONS), in the recipe's country_order when it has one"""
    names = dict((fid, nm) for nm, fid in country_ids(base))
    shipped = {r for r, _, _ in SHIPPED_REGIONS}
    rank = country_rank(pl, base, confed)
    ours = {}
    # Exhibition leagues too: they have no Select Team entry, but Competition Info lists every
    # region with a live regulation, and a region the line leaves out goes after all the others
    # -- a Polish exhibition league sat below Classic Teams (evoweb, NadnyNick999, 0.1.3).
    for p in pl["leagues"]:
        r = p["region"]
        if r in shipped or r in ours:
            continue
        ours[r] = (names.get(p["country"], "~"), CONTINENT.get(confed.get(p["country"]), 5))
    if not ours and rank is None:
        return []
    out = []
    for block in (2, 4, 3, 5):
        named = [(nm, r) for r, nm, c in SHIPPED_REGIONS if c == block and nm]
        named += [(nm, r) for r, (nm, c) in ours.items() if c == block]
        group = [r for r, nm, c in SHIPPED_REGIONS if c == block and not nm]
        out += [r for nm, r in sorted(named, key=lambda x: x[0].lower())] + group
        if block == 2:
            out = [1, 26] + out
    out.append(25)
    if rank is not None:
        region_name = {r: nm for r, nm, _c in SHIPPED_REGIONS if nm}
        region_name.update((r, nm) for r, (nm, _c) in ours.items())
        out = reorder_named(out, region_name.get, rank)
        # the "Other ..." groups have no name, so reorder_named left them behind every country
        # (LaraCroft, 09.10.: Other European after Asia): each goes after the last country of its
        # continent again
        block_of = {r: c for r, nm, c in SHIPPED_REGIONS if nm}
        block_of.update((r, c) for r, (nm, c) in ours.items())
        for r, nm, c in SHIPPED_REGIONS:
            if nm or c not in (2, 3, 4) or r not in out:
                continue
            out.remove(r)
            last = [i for i, x in enumerate(out) if block_of.get(x) == c]
            out.insert(last[-1] + 1 if last else len(out) - 1, r)
    return ["order " + ",".join(map(str, out))]


def world_finals(lines, supers=()):
    """[(reg, "cup"|"super")], in order: every final of ours that the world file's lines name --
    the knockout of each `ccup` line (continental cups, league cups, pre-season cups, the title and
    promotion play-offs, finals, grand finals; not a relegation play-off: a `poff` line with no
    hold=), the national cups and super cups of `dates` lines, `gsuper` lines, the Conference
    League's knockout (a `uecl` line: mkuecl.KO), the CONCACAF modules' finals (`central_probe 4`,
    `leagues_probe 2`); never the Club World Cup of 32's knockout or Intercontinental (`cwc32`:
    fl26cwctitle.lua answers those) and never a regulation under TMAP_FIRST (the game's own: a
    league of ours that plays a cup of the game, the J2 League's Emperor's Cup 55). A super cup:
    a `gsuper`, a league's scup=, a cup of two clubs that are two cups' winners (entry=a:0,b:0: the
    CAF Super Cup, the Recopa Sudamericana) or in `supers`. fl26swiss.lua's world_tmap derives the
    same for a world built before 0.5.1 (no `tmapall` line)."""
    finals, skip, supers = {}, set(), set(supers)

    def add(reg, kind):
        if TMAP_FIRST <= reg < 1024 and reg not in finals:
            finals[reg] = kind

    def num(text, key):
        m = re.search(r"(?:^|\s)%s=(\d+)" % key, text)
        return int(m.group(1)) if m else None
    for line in lines:
        word, _, rest = line.strip().partition(" ")
        head = rest.split()
        if word == "ccup" and head and head[0].isdigit():
            ko = num(rest, "ko") or int(head[0])
            entry = (re.search(r"(?:^|\s)entry=(\S+)", rest) or [None, ""])[1].split(",")
            if not num(rest, "groups") and len(entry) == 2 and all(e.endswith(":0") for e in entry):
                supers.add(ko)
            add(ko, "cup")
        elif word == "dates" and head and head[0].isdigit():
            add(int(head[0]), "cup")
        elif word == "gsuper" and head and head[0].isdigit():
            supers.add(int(head[0]))
            add(int(head[0]), "super")
        elif word == "league" and num(rest, "scup"):
            supers.add(num(rest, "scup"))
        elif word == "poff" and head and head[0].isdigit() and num(rest, "hold") is None:
            skip.add(int(head[0]))
        elif word == "cwc32":
            skip.update(v for v in (num(rest, "ko"), num(rest, "ic")) if v)
        elif word == "uecl":
            add(mkuecl.KO, "cup")
        elif word in ("central_probe", "leagues_probe") and head:
            data = [int(x) for x in ((re.search(r"data=([\d,]+)", rest) or [None, ""])[1]).split(",") if x]
            at = {("central_probe", "4"): 1, ("leagues_probe", "2"): 46}.get((word, head[0]))
            if at is not None and len(data) > at:
                add(data[at], "cup")
    return [(r, "super" if r in supers else k) for r, k in finals.items() if r not in skip]


def two_legged_finals(pl, db):
    """the knockout regulations whose final is two legs: the legs mode both (KO_LEGS_BOTH) in the
    built tables, or a play-off's final or grand final of two legs (the Final del FUTVE ida y vuelta:
    fl26swiss dates it as two)"""
    out = {(pl.get("cup_ids") or {}).get("ccup:" + h["code"], {}).get("ko")
           for h in pl.get("home_cups") or [] if h.get("legs") == 2 and h.get("code")}
    if db:
        raw = M.load(db, "CompetitionRegulation.bin")
        for i in range(0, len(raw), M.REG):
            d10 = int.from_bytes(raw[i + 0x10:i + 0x14], "little")
            if (d10 >> KO_LEGS_SHIFT) & KO_LEGS_MASK == KO_LEGS_BOTH:
                out.add(u16(raw, i + M.R_ID))
    return out - {None}


def tmap_lines(pl, db=None, lines=(), uecl=False):
    """the world file's `tmap <reg> <tournament> [noleg0]` lines (fl26swiss.dll's tournament map) and
    `tmapall` after them: every final of the world ends in the trophy ceremony (mato 03.12.2026: the
    Copa Sudamericana, the Recopa, the Supercopa do Brasil ... had none). First the finals of the
    leagues with "ceremony" as before (30: the national cup and super cup, the play-offs' finals and
    grand final), then every other final world_finals finds in the world's other lines: a cup's 30
    (CEREMONY_TOURNAMENT), a super cup's 31 (CEREMONY_SUPER). noleg0: a two-legged final, whose
    first leg ends in none. `tmapall` tells fl26swiss.lua the lines are the whole map (a world
    without it is from before: the Lua side derives its finals itself)."""
    out, seen = [], set()
    two = two_legged_finals(pl, db)

    def add(reg, tid, leg=False):
        if reg and reg not in seen:
            seen.add(reg)
            out.append("tmap %d %d%s" % (reg, tid, " noleg0" if leg or reg in two else ""))
    ids = pl.get("cup_ids") or {}
    for p in pl["leagues"]:
        if not p.get("ceremony"):
            continue
        c = p.get("own_cup") or {}
        add(c.get("reg"), CEREMONY_TOURNAMENT)
        add(c.get("super_reg"), CEREMONY_TOURNAMENT)
        for h in pl.get("home_cups") or []:
            if h.get("league") != p["rid"] or not (h.get("final") or h.get("kind") == "grand_final"):
                continue
            add((ids.get("ccup:" + h["code"]) or {}).get("ko"), CEREMONY_TOURNAMENT, h.get("legs") == 2)
    supers = {(p.get("own_cup") or {}).get("super_reg") for p in pl["leagues"]}
    supers |= {s.get("reg") for s in pl.get("game_supers") or []}
    supers |= {c.get("ko") for c in (pl.get("ccups") or []) + (pl.get("home_cups") or []) if c.get("kind") == "super"}
    supers |= {(ids.get("ccup:" + c["code"]) or {}).get("ko") for c in pl.get("home_cups") or []
               if c.get("kind") == "super" and c.get("code")}
    for reg, kind in world_finals(list(lines) + (["uecl"] if uecl else []), supers - {None}):
        add(reg, CEREMONY_SUPER if kind == "super" else CEREMONY_TOURNAMENT)
    return out + ["tmapall"] if out else []


def cine_lines(pl, game=None, log=print):
    r"""the world file's `cine <reg> <final|all> <folder>` lines: the cinematics folder of each final
    a league names ("cinematics"), for sider\fl26cine.lua. A folder the game's
    SiderAddons\content\cinematics has not got is written all the same and said in the log"""
    out = []
    ids = pl.get("cup_ids") or {}
    have = None
    if game:
        d = os.path.join(siderdir.find(game), "content", "cinematics")
        have = {f.lower() for f in os.listdir(d)} if os.path.isdir(d) else set()
    for p in pl["leagues"]:
        cine = p.get("cinematics") or {}
        if not cine:
            continue
        c = p.get("own_cup") or {}
        regs = {"cup": c.get("reg"), "super_cup": c.get("super_reg")}
        for h in pl.get("home_cups") or []:
            if h.get("league") != p["rid"]:
                continue
            key = ("grand_final" if h.get("kind") == "grand_final" else
                   "final_%s" % ("apertura" if h.get("phase") == 0 else "clausura") if h.get("final") else None)
            if key:
                regs[key] = (ids.get("ccup:" + h["code"]) or {}).get("ko")
        for key, when in CINE_FINALS:
            if key not in cine:
                continue
            if not regs.get(key):
                log("  NOTE: %s: cinematics for its %s, which it has not got -- left out" % (p["name"], key.replace("_", " ")))
                continue
            if have is not None and cine[key].lower() not in have:
                log("  NOTE: %s: no folder %s in content\\cinematics -- the %s keeps the game's scenes until it is there"
                    % (p["name"], cine[key], key.replace("_", " ")))
            out.append("cine %d %s %s" % (regs[key], when, cine[key]))
    return out


def firstabroad_lines(pl):
    """`firstabroad <reg> 0` lines of the world file: the league that sends nobody abroad in its first
    season ("first_season_abroad": false, fl26swiss's first_noabroad and first_sub)"""
    return ["firstabroad %d 0" % p["rid"] for p in pl["leagues"] if p.get("first_season_abroad") is False]


def contorder_lines(pl):
    """the world file's `contorder <reg> finals` line of the league whose continental places follow
    its finals ("places_order": "finals", fl26swiss's futve_cont_club)"""
    return ["contorder %d finals" % p["rid"] for p in pl["leagues"] if p.get("places_order") == "finals"]


def splitdays_lines(pl):
    """the world file's `splitdays <phase> <day>,...` lines of a January-December Apertura/Clausura
    league (cal_layout): the Apertura's and the Clausura's rounds on their own days (fl26swiss's
    fl26_swiss_splitdays; without them its phases took the August-May line)"""
    out = []
    for p in pl["leagues"]:
        cal, ph = p.get("cal_days"), p.get("phases") or []
        if not cal or len(ph) < 2:
            continue
        out += ["splitdays %d %s" % (ph[0], ",".join(map(str, cal["apertura"]))),
                "splitdays %d %s" % (ph[1], ",".join(map(str, cal["clausura"])))]
    return out


def dates_lines(pl, db):
    """World-file `dates` lines for national cups and super cups.

    Normally a new cup takes the dates of the shipped cup it was copied from.
    A calendar-year country instead takes a complete shipped calendar and shifts
    its days into February-December; fl26swiss.dll applies the optional shift.
    """
    out = []
    for p in pl["leagues"]:
        c = p.get("own_cup")
        if not c or not c.get("reg"):
            continue

        calendar = bool(p.get("calendar") or p.get("follows_calendar"))

        # a January-December Apertura/Clausura league: the days cal_layout laid around its phases
        cal = p.get("cal_days") or {}
        cups = (
            (c["reg"], c["like"],
             CALENDAR_CUP_DATE_LIKE, tuple(cal.get("cup") or CALENDAR_CUP_DATE_DAYS)),
            (c.get("super_reg"), SUPER_CUP_LIKE if c.get("super") else None,
             CALENDAR_SUPER_DATE_LIKE, tuple(cal.get("supercup") or CALENDAR_SUPER_DATE_DAYS)),
        )

        for reg, normal_code, calendar_code, days in cups:
            if not reg or not normal_code:
                continue

            code = calendar_code if calendar else normal_code
            like = like_reg(db, code)
            if not like:
                continue

            line = "dates %d like=%d" % (reg, like)
            if calendar:
                line += " days=%s" % ",".join(map(str, days))
            out.append(line)

    for s in pl.get("game_supers") or []:              # a game league's super cup (game_super_cups)
        like = like_reg(db, CALENDAR_SUPER_DATE_LIKE if s["calendar"] else SUPER_CUP_LIKE) if s.get("reg") else None
        if like:
            out.append("dates %d like=%d" % (s["reg"], like) + (
                " days=%s" % ",".join(map(str, super_days(s))) if s["calendar"] else ""))

    return out


def gsuper_lines(pl):
    """world file lines `gsuper <reg> league=<reg> cup=<reg> region=<r> conf=<c>`: the super
    cups Build gave the game's leagues (game_super_cups), with the league whose champion and the
    cup whose winner play it. A new league's super cup is named on its league line (scup=); a
    game league has no line, so this is how fl26joindll puts a February-December country's one
    into the season the game builds at New Year, and fl26swiss fills it (cup=0: the region has
    no cup, the game fills it)"""
    return ["gsuper %d league=%d cup=%d region=%d conf=%d" % (s["reg"], s["league"], s.get("cup") or 0,
                                                              s["region"], s.get("conf") or 0)
            for s in pl.get("game_supers") or [] if s.get("reg")]


def season_lines(pl, db):
    """world file lines `season <region> <type>`: the game gives each region a season type
    (0x141576140, a table of 25 regions: 0 August-May, 1 January-December ...), and a region it
    has not got plays August-May (fl26augseason). fl26join.dll puts the world file's types in
    front of that table, and fl26joindll/fl26swiss take a type-1 region's leagues for
    calendar-year ones (registration, New Year promotion, round dates)"""
    cal = {p["region"] for p in pl["leagues"] if p.get("calendar")}
    # B335: a shipped region the game plays February to December that fl26joindll's and
    # fl26swiss's own list (FL26's, FL26_CALENDAR_REGIONS) has not got -- FL27's Argentina --
    # is said here for a division of ours under its league, or a super cup we gave that league.
    # The line answers what the exe answers already (fl26join.dll reads the region's type off
    # the exe), so the game's season is the same; our modules then close and date ours with it
    cal |= {p["region"] for p in pl["leagues"]
            if p.get("follows_calendar") and p.get("region") is not None
            and p["region"] not in FL26_CALENDAR_REGIONS}
    cal |= {s["region"] for s in pl.get("game_supers") or []
            if s.get("calendar") and s.get("region") is not None and s["region"] not in FL26_CALENDAR_REGIONS}
    out = ["season %d 1" % r for r in sorted(cal)]
    for c in pl.get("game_seasons") or []:
        # the moved country's cups keep their calendar-year dates otherwise (GAME_SEASONS)
        region, _leagues, cups = GAME_SEASONS[c]
        out.append("season %d 0" % region)
        for reg, code in sorted(cups.items()):
            like = like_reg(db, code)
            if like:
                out.append("dates %d like=%d" % (reg, like))
    return out


# The day a country's league really kicks off, as the Saturday of 2026 (day of the year, 1
# January = 0): 191 = 11 July, 198 = 18 July, 205 = 25 July, 212 = 1 August, 219 = 8 August,
# 226 = 15 August. The game starts every league on the big leagues' calendar (about 22 August),
# and the first three weeks of July had no match at all. Countries not listed keep that.
SCOTLAND_SPLIT = 133                      # the Scottish Premiership's first phase (SHIPPED_SLOT)
JULY_START = {
    "Romania": 191, "Poland": 198, "Denmark": 198, "Serbia": 198, "Slovenia": 198, "Slovakia": 198,
    "Czechia": 198, "Czech Republic": 198, "Russia": 198, "Bulgaria": 198,
    "Bosnia and Herzegovina": 198, "Croatia": 205, "Hungary": 205, "Austria": 205,
    "Switzerland": 205, "Belgium": 205, "Montenegro": 205, "North Macedonia": 212,
    "Ukraine": 212, "Scotland": 212, "Netherlands": 219, "Portugal": 219, "Turkey": 219,
    "France": 226,
}


def july_lines(pl, base):
    """world file lines `july <reg> <day>`: a league of a country that kicks off before the big
    leagues has its rounds before New Year brought forward by whole weeks, the first onto that
    day (fl26swiss.dll, from the second season: a new career starts on 4 August)"""
    import mkflags
    import uefakey
    cty = mkflags.countries(mkflags.table("Country", [base]))
    out, seen = [], set()
    for p in pl["leagues"]:
        if p.get("calendar") or p.get("split") or p.get("apertura") or p.get("exhibition"):
            continue
        en = mkflags.title((cty.get(p.get("country")) or ("", None))[0] or "")
        day = JULY_START.get(en)
        if day and p.get("rid") and p["rid"] not in seen:
            seen.add(p["rid"])
            out.append("july %d %d" % (p["rid"], day))
    for rid, country in sorted(uefakey.game_countries(base).items()):
        day = JULY_START.get(country)
        # Scotland is a split (133-136): its first phase is the regulation, not the whole season
        if day and rid not in seen and country != "Scotland" and rid != SCOTLAND_SPLIT:
            seen.add(rid)
            out.append("july %d %d" % (rid, day))
    return out


def rcal_lines(pl, base, confed):
    """world file lines `rcal <reg> <first> <last> <break> <break> <days> <also>` (0.2.0,
    tools/realcal.py): every new league's real calendar -- the recipe league's "real_calendar",
    else its country's (and tier's) real one, else its confederation's -- which fl26swiss.dll
    dates its rounds from. A split, an Apertura/Clausura and an exhibition league get none."""
    import mkflags
    import realcal
    cty = mkflags.countries(mkflags.table("Country", [base]))
    out, seen = [], set()
    for p in pl["leagues"]:
        if p.get("split") or p.get("apertura") or p.get("exhibition") or not p.get("rid") or p["rid"] in seen:
            continue
        c = real_calendar(p, cty, confed)
        if c:
            seen.add(p["rid"])
            out.append(realcal.line(p["rid"], c))
    return out


CUPDAYS_MAX = 48                          # days a `cupdays` line carries (fl26swiss CUPD_DAYS)


def cupdays_lines(pl, base, db, log=print):
    """world file lines `cupdays <league reg> <day> ...`: the days the cups of the league's country
    play on, for fl26swiss.dll to keep its rounds a day clear of. It knew only our own cups, the
    European days and the August-May national cups (calendar case 6); a cup of any other calendar
    -- Copa Chile's February and March rounds (case 9) -- had a new Chile D2 play the league the
    day after its quarter-final (antonimus, 2026-10-12). Every league of a country with a cup
    gets one, the game's leagues as well as ours: the game's cups by the dates the exe ships
    (tools/caltab.py, the switch over regulation ids 2..175), a cup of ours by the cup it is
    dated like (`dates <cup> like=<cup>`). Nothing when the exe cannot be read."""
    try:
        import caltab
        img = caltab.Image()
        cs, idc = caltab.cases(img), caltab.id_case(img)
    except (Exception, SystemExit) as e:            # no exe at hand: the old spacing stays
        log("  NOTE: the game's cup dates could not be read (%s); leagues keep clear of our cups only" % e)
        return []

    natcup = {251, 254, 286, 289, 6, 9, 41, 44, 83, 86, 132, 135}   # fl26swiss NATCUP_DAYS

    def days_of(rid):
        c = idc.get(rid) if rid and rid <= caltab.LAST_ID else None
        d = set(cs[c][2]) if c is not None and c != caltab.CASE_EMPTY and c in cs else set()
        return set() if d <= natcup else d          # case 6: the DLL moves and keeps clear of those

    comp, regs = M.load(base, "Competition.bin"), M.load(base, "CompetitionRegulation.bin")
    region_of_cid = {M.comp_cid(comp, i * M.COMP): M.dec_region(comp[i * M.COMP + M.REGION_OFF])
                     for i in range(len(comp) // M.COMP)}
    cup_days, game = {}, {}
    for i in range(len(regs) // M.REG):
        g = regs[i * M.REG:(i + 1) * M.REG]
        rid, region = u16(g, M.R_ID), region_of_cid.get(M.reg_cid(g))
        if region is None or rid >= 1024:
            continue
        if g[M.R_TYPE] == 3:                        # a knockout cup of the country
            cup_days.setdefault(region, set()).update(days_of(rid))
        elif g[M.R_TYPE] in (4, fl26world.SPLIT_TOTAL):
            game[rid] = region
    for p in pl["leagues"]:                         # a new country's own cups
        c = p.get("own_cup")
        if not c or not c.get("reg") or p.get("region") is None:
            continue
        for reg, code in ((c["reg"], c["like"]), (c.get("super_reg"), SUPER_CUP_LIKE if c.get("super") else None)):
            like = like_reg(db, code) if reg and code else None
            if like:
                cup_days.setdefault(p["region"], set()).update(days_of(like))
    for s in pl.get("game_supers") or []:              # a game league's new super cup
        like = like_reg(db, SUPER_CUP_LIKE)
        cup_days.setdefault(s["region"], set()).update(
            set(super_days(s)) if s["calendar"] else days_of(like) if like else set())
    leagues = dict(game)
    for p in pl["leagues"]:
        if p.get("rid") and p.get("region") is not None and not p.get("exhibition"):
            leagues[p["rid"]] = p["region"]
    out = []
    for rid, region in sorted(leagues.items()):
        days = sorted(cup_days.get(region) or ())[:CUPDAYS_MAX]
        if days:
            out.append("cupdays %d %s" % (rid, " ".join(str(d) for d in days)))
    return out


def cup_seeding(teams, top):
    """the entry order of a national cup, which is its first-round draw (mkcup: entry n meets
    entry n+1): the top division and the one below taken in turn, so a first round pairs a club
    from each instead of the top division among itself (San Marino, 06.10.)"""
    hi, lo = teams[:top], teams[top:]
    out = []
    for i in range(max(len(hi), len(lo))):
        out += hi[i:i + 1] + lo[i:i + 1]
    return out


def national_cups(pl, root, db, log=print):
    """the national cups planned (national_cup) into the world's tables, one mkcup.py each"""
    import mkcup
    for p in pl["leagues"]:
        c = p.get("own_cup")
        if not c:
            continue
        cids, regs = pinned_ids(pl, db, "cup:" + p["name"])
        if not cids or not regs:
            raise out_of_ids(c["name"])
        top = membership.effective_teams(pl, p)
        teams = list(top)
        if not c["keep_top"] and c["below"]:
            teams += membership.effective_teams(
                pl, next(q for q in pl["leagues"] if q["rid"] == c["below"]))
        if c.get("third"):                   # request #4: the first clubs of the third division too
            teams += membership.effective_teams(
                pl, next(q for q in pl["leagues"] if q["rid"] == c["third"]))
        teams = teams[:c["clubs"]]           # a field cut to a size the bracket screen draws (#74)
        teams = cup_seeding(teams, len(top))
        c["cid"], c["reg"] = cids[0], regs[0]
        call(mkcup, ["--base", db, "--out", root, "--teams", ",".join(map(str, teams)),
                     "--cid", c["cid"], "--reg", c["reg"], "--region", p["region"], "--name", c["name"],
                     "--code", "FL_%03d_CUP" % p["rid"], "--like", c["like"], "--bracket", c["bracket"]])
        log("  %s: competition %d, regulation %d, %d clubs (copied from %s)"
            % (c["name"], c["cid"], c["reg"], len(teams), c["like"]))
        pl.setdefault("cup_ids", {})["cup:" + p["name"]] = {"cid": c["cid"], "reg": c["reg"]}
        if c.get("super"):
            cids, regs = pinned_ids(pl, db, "super:" + p["name"])
            if not cids or not regs:
                raise out_of_ids(c["super"])
            pl["cup_ids"]["super:" + p["name"]] = {"cid": cids[0], "reg": regs[0]}
            c["super_cid"], c["super_reg"] = cids[0], regs[0]
            call(mkcup, ["--base", db, "--out", root, "--teams", ",".join(map(str, p["teams"][:2])),
                         "--cid", cids[0], "--reg", regs[0], "--region", p["region"], "--name", c["super"],
                         "--code", "FL_%03d_SUPER" % p["rid"], "--like", SUPER_CUP_LIKE, "--bracket", 2])
            log("  %s: competition %d, regulation %d (copied from %s)"
                % (c["super"], cids[0], regs[0], SUPER_CUP_LIKE))


# the end of January (not the transfer deadline, TRANSFER_DEADLINE_DAY: f1[0]), then a few days
# earlier at a time
CALENDAR_SUPER_TRY = (27, 24, 21, 18)
CALENDAR_SUPER_GAP = 3                      # days clear of the country's own cup either side


def calendar_super_day(region, db, log=print):
    """B198 (antonimus, 22.10.): a February-December game league's new super cup was always on
    day 30 (31 January), and Copa Chile plays its second round on days 30-31: the champion played
    the super cup and a cup leg on two days running. The first day of CALENDAR_SUPER_TRY with no
    cup of the region's (the dates the exe ships, as cupdays_lines reads them) closer than
    CALENDAR_SUPER_GAP days; CALENDAR_SUPER_DATE_DAYS when the exe cannot be read. Never
    TRANSFER_DEADLINE_DAY (f1[0]: the match came again until the day ended)"""
    try:
        import caltab
        img = caltab.Image()
        cs, idc = caltab.cases(img), caltab.id_case(img)
    except (Exception, SystemExit) as e:
        log("  NOTE: the game's cup dates could not be read (%s); super cup on day %d"
            % (e, CALENDAR_SUPER_DATE_DAYS[0]))
        return CALENDAR_SUPER_DATE_DAYS[0]
    comp, regs = M.load(db, "Competition.bin"), M.load(db, "CompetitionRegulation.bin")
    region_of_cid = {M.comp_cid(comp, i * M.COMP): M.dec_region(comp[i * M.COMP + M.REGION_OFF])
                     for i in range(len(comp) // M.COMP)}
    taken = set()
    for i in range(len(regs) // M.REG):
        g = regs[i * M.REG:(i + 1) * M.REG]
        rid = u16(g, M.R_ID)
        if g[M.R_TYPE] != 3 or region_of_cid.get(M.reg_cid(g)) != region or not rid or rid > caltab.LAST_ID:
            continue
        c = idc.get(rid)
        if c is not None and c != caltab.CASE_EMPTY and c in cs:
            taken.update(cs[c][2])
    for d in CALENDAR_SUPER_TRY:
        if all(abs(d - t) >= CALENDAR_SUPER_GAP for t in taken):
            return d
    return CALENDAR_SUPER_DATE_DAYS[0]


def super_days(s):
    """the day(s) a game league's calendar-year super cup is dated on"""
    return (s["day"],) if s.get("day") else CALENDAR_SUPER_DATE_DAYS


def game_super_cups(pl, root, db, log=print):
    """the super cups of the game's leagues (game_supers) into the world's tables, one mkcup.py
    each, the way national_cups() makes a new league's: a copy of SUPER_CUP_LIKE in the league's
    region with its first two clubs, which the game then fills with the champion and the cup
    winner itself (dates_lines dates it)"""
    import mkcup
    ents = M.load(db, "CompetitionEntry.bin")
    for s in pl.get("game_supers") or []:
        listed = sorted((ents[i + M.E_ORDER], int.from_bytes(ents[i + M.E_TEAM:i + M.E_TEAM + 4], "little"))
                        for i in range(0, len(ents), M.ENT) if M.ent_cid(ents, i) == s["league_cid"])
        teams = [t for _o, t in listed][:2]
        if len(teams) < 2:
            raise BuildError("%s: league %d has %d clubs in the tables" % (s["name"], s["league"], len(teams)))
        cids, regs = pinned_ids(pl, db, "gsuper:" + s["code"])
        if not cids or not regs:
            raise out_of_ids(s["name"])
        s["cid"], s["reg"] = cids[0], regs[0]
        call(mkcup, ["--base", db, "--out", root, "--teams", ",".join(map(str, teams)),
                     "--cid", s["cid"], "--reg", s["reg"], "--region", s["region"], "--name", s["name"],
                     "--code", s["code"], "--like", SUPER_CUP_LIKE, "--bracket", 2])
        pl.setdefault("cup_ids", {})["gsuper:" + s["code"]] = {"cid": s["cid"], "reg": s["reg"]}
        if s["calendar"]:
            s["day"] = calendar_super_day(s["region"], db, log)
        log("  %s: competition %d, regulation %d (copied from %s%s)"
            % (s["name"], s["cid"], s["reg"], SUPER_CUP_LIKE,
               ", dated as %s, day %s" % (CALENDAR_SUPER_DATE_LIKE, ",".join(map(str, super_days(s))))
               if s["calendar"] else ""))


def own_id(want, key, field, pool, pinned_ok, used_c, used_r, case=False, spare_case=False):
    """a continental cup's id `field` (cid, reg, ko, ...): its own of the last Build (want) while
    free (pinned_ok, not used yet), else the next of pool. Competition and regulation ids are
    numbers of two tables: a cup's own competition id is not taken by another cup's regulation of
    the same number (09.11.: _FL26Megapack built again moved 11 playoff cups to new ids,
    FL_943_UPO's 758 being FL_368_UPO's regulation, and a career's competitions with them).
    case: the cup needs an id the game creates at the season's start (CREATION_IDS: a grand final,
    PR #155); spare_case: such cups are in the world, so the others take the other ids first"""
    v = (want.get(key) or {}).get(field)
    used = used_c if field == "cid" else used_r
    if v in pinned_ok and v not in used and (not case or v in CREATION_IDS):
        used.add(v)
        return v
    if case:
        v = next((c for c in pool if c in CREATION_IDS), None)
        if v is None:
            raise out_of_ids("%s (an id the game creates at the season's start)" % key.partition(":")[2])
        pool.remove(v)
        return v
    if not pool:
        raise out_of_ids("the continental cups")
    if spare_case:
        v = next((c for c in pool if c not in CREATION_IDS), pool[0])
        pool.remove(v)
        return v
    return pool.pop(0)


def continental(cups, root, db, log=print, start=None, want=None, low=False):
    """build the planned continental cups (ccup_plan) with mkccup.py into the world's tables in
    <db>, with ids nothing in them uses -- a cup's own of the last Build first (want, the plan's
    prev_cup_ids); returns the world file's ccup lines"""
    require_competition_runtime({"ccups": cups})
    if not cups:
        return []
    import mkccup
    want = want or {}
    all_c, all_r = free_comp_ids(db, low=low, keep=cup_regs(want), keep_c=cup_cids_of(want))
    pin_c = {w.get("cid") for w in want.values()}
    pin_r = {v for w in want.values() for f, v in w.items() if f != "cid"}
    cids = [c for c in all_c if c not in pin_c]
    free = [r for r in all_r if r not in pin_r]
    used_c, used_r = set(), set()

    def own(key, field, pool, pinned_ok, case=False):
        return own_id(want, key, field, pool, pinned_ok, used_c, used_r, case=case,
                      spare_case=spare_case and pool is cids)
    pres = [c for c in cups if (c.get("opts") or {}).get("pre")]
    keep = sum(1 for c in cups if (c.get("opts") or {}).get("reserve"))
    # a play-off of groups' finals and a grand final need ids the game creates at the season's start
    # (CREATION_IDS, playoff_finals): with one in the world the other cups take the other ids first
    spare_case = any(c.get("case") or c.get("final") for c in cups)
    if len(all_c) < len(cups) or len(all_r) < sum(2 if c["groups"] else 1 for c in cups) + len(pres) + keep:
        raise out_of_ids("the continental cups")
    args = ["--base", db, "--out", root]
    rounds = []
    for cup in cups:
        cup_winners(cup, start)
    for k, cup in enumerate(cups):
        key = "ccup:" + (cup.get("code") or cup["name"])
        cid = own(key, "cid", cids, all_c, cup.get("case"))
        reg = own(key, "reg", free, all_r)
        ko = own(key, "ko", free, all_r) if cup["groups"] else reg        # a straight knockout is one regulation
        cup.update(cid=cid, reg=reg, ko=ko)
        ko_of = {c.get("number"): c.get("ko") for c in cups[:k]}
        cup["entry"] = [(ko_of[e[1]], 0) if e[0] == "ko" else e for e in cup["entry"]]
        if (cup.get("opts") or {}).get("pre"):         # its ties are <pre> + 1024 * (k + 1)
            cup["pre_reg"] = pre = own(key, "pre_reg", free, all_r)
            rounds.append((pre, cid, cup["name"], len(cup["opts"]["pre"]["entry"]) // 2))
            cup["entry"] = [(pre + 1024 * (e[1] + 1), 0) if e[0] == "pre" else e for e in cup["entry"]]
        elif (cup.get("opts") or {}).get("reserve"):
            free.pop(0)                                # the old cup's pre-round id: later ids stay put
        like = (cup.get("opts") or {}).get("like")
        more = (like,) if like else ()
        if cup.get("knockout") and cup["groups"]:      # a league play-off of groups: its final
            more = ("", cup["knockout"]["clubs"], shipped_reg(db, cup["knockout"]["like"], cup["name"]))
        elif cup.get("knockout"):                      # a grand final: a cup final's row, two clubs
            more = (shipped_reg(db, cup["knockout"]["like"], cup["name"]),)
        if (cup.get("opts") or {}).get("src"):         # a final of two cups: their knockouts
            ko_by_code = {c.get("code"): c.get("ko") for c in cups[:k]}
            if any(not ko_by_code.get(x) for x in cup["opts"]["src"]):
                raise BuildError("%s: its two cups %s are not built before it" % (cup["name"], cup["opts"]["src"]))
            cup["src"] = [ko_by_code[x] for x in cup["opts"]["src"]]
        if (cup.get("opts") or {}).get("kolike"):
            cup["kolike"] = shipped_reg(db, cup["opts"]["kolike"], cup["name"])
        args += ["--cup", "|".join(str(x) for x in (
            cup["name"], cup["code"], cid, reg, ko, cup["groups"],
            ",".join("%d:%d" % tuple(e) for e in cup["entry"]),
            "" if cup.get("conf") is None else cup["conf"], cup.get("region", ""))
            + more)]
    if rounds:                                         # before mkccup, which wants the ties there
        import mkeuropo
        try:
            mkeuropo.prerounds(db, root, rounds, log=log)
        except SystemExit as e:
            raise BuildError("league cup pre-rounds: %s" % e)
    said = call(mkccup, args)
    lines = [l.strip() for l in said.splitlines() if l.startswith("ccup ")]
    if len(lines) != len(cups):
        raise BuildError("mkccup made %d of %d continental cups:\n%s" % (len(lines), len(cups), said))
    lines = [ccup_options(l, cup) for l, cup in zip(lines, cups)]
    lines = [l if not cup.get("alt") else ccup_alt(l, cup["alt"]) for l, cup in zip(lines, cups)]
    lines = [ccup_comp(l, cup) for l, cup in zip(lines, cups)]
    for cup in pres:
        pre = cup["opts"]["pre"]
        lines.append("lpre %d cup=%d fill=%d days=%s entry=%s" % (
            cup["pre_reg"], cup["ko"], pre["fill"], ",".join(map(str, pre["days"])),
            ",".join("%d:%d" % tuple(e) for e in pre["entry"])))
    for cup in cups:
        log("  %s: competition %d, %d clubs, %s" % (
            cup["name"], cup["cid"], len(cup["entry"]),
            "groups %d, knockout %d" % (cup["reg"], cup["ko"]) if cup["groups"] else "knockout %d" % cup["ko"]))
    return lines


def shipped_reg(db, code, what):
    """like_reg, or BuildError: a cup copies or dates by a shipped competition the world has not"""
    reg = like_reg(db, code)
    if reg is None:
        raise BuildError("%s: this world has no %s to copy" % (what, code))
    return reg


def playoff_finals(cups, db, pl, log=print):
    """the final of each league play-off of groups (playoff_cups' "final") made a competition of
    its own: a competition row copied from the play-off's with an id the game creates at the
    season's start (CREATION_IDS: the knockout regulation of a competition the builder has no case
    for is never created), the knockout regulation moved to it and named after it, and two entry
    rows (placeholder clubs, the play-off's first two; fl26swiss.dll writes the group winners when
    it fills the final). The game then gives its winner a title of its own in the Palmares,
    the final's name and emblem, not the play-off's. Its id of the last Build first (pl's
    prev_cup_ids, "final:<code>"), noted in cup_ids for the next."""
    grand_finals(cups, db, log)
    cups = [c for c in cups if c.get("final")]
    if not cups:
        return
    comp, regs = bytearray(M.load(db, "Competition.bin")), bytearray(M.load(db, "CompetitionRegulation.bin"))
    ents = bytearray(M.load(db, "CompetitionEntry.bin"))
    want = pl.get("prev_cup_ids") or {}
    used = {M.comp_cid(comp, i) for i in range(0, len(comp), M.COMP)}
    eid = max((int.from_bytes(ents[i + M.E_EID:i + M.E_EID + 4], "little") for i in range(0, len(ents), M.ENT)),
              default=0) + 1
    for cup in cups:
        f, key = cup["final"], "final:" + cup["final"]["code"]
        others = {w.get("cid") for k, w in want.items() if k != key and isinstance(w, dict)}
        free = [c for c in sorted(CREATION_IDS) if c >= CID_FROM and c != UECL_CID and c not in used]
        mine = (want.get(key) or {}).get("cid")
        cid = mine if mine in free else next((c for c in free if c not in others), None)
        if cid is None:
            raise out_of_ids("the play-off finals (an id the game creates at the season's start)")
        used.add(cid)
        row = next((i for i in range(0, len(comp), M.COMP) if M.comp_cid(comp, i) == cup["cid"]), None)
        ko = [i for i in range(0, len(regs), M.REG) if u16(regs[i:], M.R_ID) == cup["ko"]]
        if row is None or len(ko) != 1:
            raise BuildError("%s: mkccup left no competition %d or knockout %d" % (cup["name"], cup["cid"], cup["ko"]))
        c = bytearray(comp[row:row + M.COMP])
        M.set_comp_cid(c, cid)
        M.put(c, M.CODE_OFF, f["code"], M.COMP - M.CODE_OFF)
        comp += c
        M.set_reg_cid(regs, cid, ko[0])
        M.put_names(regs, ko[0], f["name"])
        teams = [int.from_bytes(ents[i + M.E_TEAM:i + M.E_TEAM + 4], "little")
                 for i in sorted((i for i in range(0, len(ents), M.ENT) if M.ent_cid(ents, i) == cup["cid"]),
                                 key=lambda i: ents[i + M.E_ORDER])][:2]
        for k, t in enumerate(teams):
            e = bytearray(M.ENT)
            e[M.E_TEAM:M.E_TEAM + 4] = t.to_bytes(4, "little")
            e[M.E_EID:M.E_EID + 4] = eid.to_bytes(4, "little")
            M.set_ent_cid(e, cid)
            e[M.E_ORDER] = k + 1
            ents += e
            eid += 1
        f["cid"] = cid
        pl.setdefault("cup_ids", {})[key] = {"cid": cid}
        log("  %s: competition %d, the final of %s (knockout %d)" % (f["name"], cid, cup["name"], cup["ko"]))
    for n, b in (("Competition.bin", comp), ("CompetitionRegulation.bin", regs), ("CompetitionEntry.bin", ents)):
        open(os.path.join(db, n), "wb").write(pesdb.wesys_pack(bytes(b)))


def grand_finals(cups, db, log=print):
    """the grand finals of playoff_cups (kind "grand_final") in the world's tables: no entry rows
    (the game counted a placeholder pair as the title won before the final -- futve_finals.py,
    29.10.; fl26swiss.dll writes the two finalists when it fills it), its regulation named after the
    league in every slot (the champion's title is the league's), the away goals rule off and, for two
    legs, every tie two legs (the legs mode)"""
    cups = [c for c in cups if c.get("kind") == "grand_final"]
    if not cups:
        return
    regs, ents = bytearray(M.load(db, "CompetitionRegulation.bin")), M.load(db, "CompetitionEntry.bin")
    gone = {c["cid"] for c in cups}
    ents = b"".join(bytes(ents[i:i + M.ENT]) for i in range(0, len(ents), M.ENT) if M.ent_cid(ents, i) not in gone)
    for cup in cups:
        rows = [i for i in range(0, len(regs), M.REG) if u16(regs[i:], M.R_ID) == cup["ko"]]
        if len(rows) != 1:
            raise BuildError("%s: mkccup left no knockout %d" % (cup["name"], cup["ko"]))
        o = rows[0]
        M.put_names(regs, o, cup["title"])
        d10 = int.from_bytes(regs[o + 0x10:o + 0x14], "little") & ~AWAY_GOALS_BIT
        if cup["legs"] == 2:
            d10 = (d10 & ~(KO_LEGS_MASK << KO_LEGS_SHIFT)) | (KO_LEGS_BOTH << KO_LEGS_SHIFT)
        regs[o + 0x10:o + 0x14] = d10.to_bytes(4, "little")
        log("  %s: competition %d, regulation %d, %s on days %s, the winners of %d and %d; its title %s"
            % (cup["name"], cup["cid"], cup["ko"], "two legs" if cup["legs"] == 2 else "one match",
               ",".join(map(str, cup["opts"]["days"])), cup["src"][0], cup["src"][1], cup["title"]))
    for n, b in (("CompetitionRegulation.bin", regs), ("CompetitionEntry.bin", ents)):
        open(os.path.join(db, n), "wb").write(pesdb.wesys_pack(bytes(b)))


def home_cups(pl, confed):
    """the league and pre-season cups planned, ready for continental(): the country's
    confederation, and the invited clubs' team ids now that build() has given them out"""
    teams = {p["rid"]: p["teams"] for p in pl["leagues"]}
    out = []
    for cup in pl.get("home_cups") or []:
        c = dict(cup, conf=cup["conf"] if cup.get("conf") else confed.get(cup["country"]),
                 opts=dict(cup["opts"]))
        if cup.get("refs"):
            c["opts"]["clubs"] = [r if isinstance(r, int) else teams[r[0]][r[1]] for r in cup["refs"]]
        out.append(c)
    return out


def alt_from(pl):
    """{league: the first position no competition takes}, where a cup winner's place falls back
    to (cup_winners): a new league's past its European places, a league of the game's past where
    its places in fl26world.CCUPS begin (the ones above go to the game's own cups)"""
    start = {}
    for _n, _name, _code, _conf, fill in fl26world.CCUPS:
        for r, p in fill:
            start[r] = min(start.get(r, p), p)
    for p in pl.get("leagues") or []:
        pos = [q for q, _comp in p.get("europe") or [] if q != CUP_WINNER]
        start[p["rid"]] = max(pos) + 1 if pos else 1
    return start


def cup_winners(cup, start=None):
    """a cup winner's entry ("cup", league) of a continental cup (ccup_entry) -> (the league's
    national cup's regulation, 0), the league kept in cup["alt"] as (entry index, league, the
    position to start at -- alt_from): the world file's alt=, which fl26swiss follows when the
    cup has no winner to send, from that position down so as not to take a club another
    competition takes"""
    regs = {int(r): reg for r, reg in cup.get("winners") or []}
    entry, alt = [], []
    for i, e in enumerate(cup["entry"]):
        if e[0] == "cup":
            if not regs.get(int(e[1])):
                raise BuildError("%s: the cup winner of league %s, but its country has no cup" % (cup["name"], e[1]))
            alt.append((i, int(e[1]), min((start or {}).get(int(e[1]), 1), 63)))
            e = (regs[int(e[1])], 0)
        entry.append(e)
    cup["entry"], cup["alt"] = entry, list(cup.get("alt_fixed") or []) + alt


def ccup_alt(line, alt):
    """a world file ccup line with its cup winners' leagues (cup_winners):
    alt=<entry>:<league>:<first position>,..."""
    head, sep, name = line.partition(" name=")
    return "%s alt=%s%s%s" % (head, ",".join("%d:%d:%d" % tuple(a) for a in alt), sep, name)


def ccup_comp(line, cup):
    """a world file ccup line with its competition, comp=<n>, for a continental cup of
    fl26world.CCUPS (6..9, 13..15): fl26swiss colours the league places that lead to it in the
    standings' zone strip by it (a confederation's top cup blue, the one below orange, the third
    teal). League cups, super cups and play-offs get none"""
    if cup.get("number") not in {c for c, *_rest in fl26world.CCUPS}:
        return line
    head, sep, name = line.partition(" name=")
    return "%s comp=%d%s%s" % (head, cup["number"], sep, name)


def ccup_options(line, cup):
    """a world file ccup line with a domestic cup's options (fl26swiss.lua reads them): the day
    it is filled on, national (no continental rule on who may play), its days, invited clubs"""
    o = cup.get("opts")
    if not o:
        return line
    words = ["fill=%d" % o["fill"], "national=%d" % o["national"],
             "days=" + ",".join(map(str, o["days"]))]
    if o.get("clubs"):
        words.append("clubs=" + ",".join(map(str, o["clubs"])))
    if o.get("like"):                                  # 0.2.0: a single-match league cup
        words += ["like=%d" % o["like"], "draw=%s" % (o.get("draw") or "byes")]
    if o.get("cal"):
        words.append("cal=1")                              # South American February-December calendar
    if o.get("first"):
        words.append("first=" + ",".join(map(str, o["first"])))
    if o.get("gdays"):                                 # a league play-off of groups (playoff_cups)
        words += ["gdays=" + ",".join(map(str, o["gdays"])), "adv=%d" % o["adv"]]
    if cup.get("kolike"):
        words.append("kolike=%d" % cup["kolike"])
    if cup.get("src"):                                 # a final of two cups (playoff_cups' grand final)
        words += ["src=%d,%d" % tuple(cup["src"]), "cid=%d" % cup["cid"]]
    head, sep, name = line.partition(" name=")
    return "%s %s%s%s" % (head, " ".join(words), sep, name)


PICTURE_KEPT = "picture not on this PC, the world's own kept if it has one"
PICTURES_SAID = 5                          # ... lines of it a Build's log holds, then a count


def have_picture(path, name, log, what="crest", instead="drawn badge", gone=None, rels=()):
    """the picture file at `path` when there is one, else None and one line of the log.

    A recipe made on another PC keeps that PC's picture paths, so the file may not be here any
    more.  A picture that is gone is treated as the recipe's empty field: the club gets the
    drawn badge with its initials (or the shield of its shirt), the league, cup or competition
    the drawn emblem, the country no flag of ours.  Build stopped with a FileNotFoundError in
    lbassets.square() before (0.2.1).
    gone: the world-folder files (rels) this picture makes go in it, so that Build keeps the ones
    the world has already (keep_added): a ready world from a zip holds the author's crests and
    logos, and built again on this PC they came out as drawn badges (B85)."""
    if not path or os.path.isfile(path):
        return path
    if gone is not None and rels:
        gone.update(rels)
        log("  %s %s: %s (%s)" % (what, PICTURE_KEPT, name, path))
    else:
        log("  %s picture not found, %s instead: %s (%s)" % (what, instead, name, path))
    return None


def _have_picture_noting(missing):
    """have_picture, and with a dict `missing` the files of a picture that is not on this PC noted in it"""
    if missing is None:
        return have_picture

    def noting(path, name, log, what="crest", instead="drawn badge", gone=None, rels=()):
        if path and not os.path.isfile(path) and rels:
            missing.setdefault(path, []).extend(r for r in rels if r not in missing.get(path, ()))
        return have_picture(path, name, log, what, instead, gone, rels)
    return noting


def logo_files(cid):
    """the world-folder files (rel, with /) of competition cid's emblem (lbassets.league_logo)"""
    import mkemblems
    return ["common/render/symbol/emblemLc/emb_%04d%s.png" % (cid, suf) for suf, _px in mkemblems.VARIANTS]


def crest_files(tid):
    """... of team tid's crest (lbassets.club_crest)"""
    import mkcrests
    return ["common/render/symbol/flag/e_%06d%s.png" % (tid, suf) for suf, _px in mkcrests.flag_sizes(tid)]


def flag_files(fid):
    """... of country flag fid (lbassets.country_flag)"""
    import lbassets
    if not isinstance(fid, int):             # a plan names its country by Country.bin id; else no file
        return []
    return ["common/render/symbol/flag/flag_%03d%s.png" % (fid, suf) for suf, _px in lbassets.FLAG_SIZES]


def picture_jobs(pl, base, log=print, gone=None, missing=None):
    """the pictures of the plan, in the order Build draws them: [(lbassets function, its
    arguments after the world folder, the world-folder files it writes)], and the country flags
    {country: picture}. A later job may write a file an earlier one wrote: the order stands.
    missing: {picture path: [the world-folder files it makes]} of every picture not on this PC
    (Mod Studio shows the world's own copy in its place, world_copy; antonimus 26.11.)"""
    have_picture = _have_picture_noting(missing)
    jobs, flags, done = [], {}, set()
    # 12.11.2026: a world from a zip, made editable and built on another PC, said "picture not on
    # this PC" once for every crest and logo it has -- 5000 lines of a GigaPack Build's log
    # (Xxspedd's, #beta-reports). The first few are said, the rest counted
    told, quiet = log, [0]

    def log(t):
        if PICTURE_KEPT in t:
            quiet[0] += 1
            if quiet[0] > PICTURES_SAID:
                return
        told(t)

    def job(fn, rels, *args):
        jobs.append((fn, args, list(rels)))
    for p in pl["leagues"] + (pl.get("others") or []):
        if not p.get("others"):              # clubs in no league: no competition, no logo
            job("league_logo", logo_files(p["cid"]), p["cid"], p["name"],
                have_picture(p.get("logo"), p["name"], log, "logo", "drawn emblem", gone, logo_files(p["cid"])))
        if p.get("flag") and p["country"] not in done:
            done.add(p["country"])
            flag = have_picture(p["flag"], p["name"], log, "flag", "the game's flag kept",
                                gone, flag_files(p["country"]))
            if flag:                         # no flag picture: the game's own flag stays
                flags[p["country"]] = flag
                job("country_flag", flag_files(p["country"]), p["country"], flag)
        crests, kits = p.get("club_crests") or [], p.get("club_kits") or []
        gp = game_places(p)
        for k, tid in enumerate(p["teams"]):
            if k in gp:                      # a club of the game keeps its crest
                continue
            pic = crests[k] if k < len(crests) else None
            pic = have_picture(pic, club_name(p, k), log, gone=gone, rels=crest_files(tid))
            job("club_crest", crest_files(tid), tid, p["abbrs"][k], pic, kits[k] if k < len(kits) else None)
        for g in gp.values():                # a new club taking a game club's place: a badge
            if isinstance(g.get("swap"), dict) and g.get("swap_id"):
                job("club_crest", crest_files(g["swap_id"]), g["swap_id"], g.get("swap_abbr") or "", None)
    e = pl.get("edits") or {}
    cid_of = {}
    for rid, v in game_league_edits(pl).items():
        if v.get("logo"):
            if not cid_of:
                cid_of = {r: c for r, c, _, _ in game_leagues(base)}
            if int(rid) in cid_of:
                job("league_logo", logo_files(cid_of[int(rid)]), cid_of[int(rid)], v.get("name") or "",
                    have_picture(v["logo"], v.get("name") or "league %s" % rid, log,
                                 "logo", "drawn emblem", gone, logo_files(cid_of[int(rid)])))
    # the Club World Cup of 32 (club_world_cup) is competition 1 now: the game's Club World Cup's
    # logo (edits.competitions["1"]) is the Intercontinental's, on the id it was copied to
    cwc = pl.get("club_world_cup")
    ic = ((pl.get("cup_ids") or {}).get(CWC_KEY_IC) or {}) if cwc and cwc.get("keep_old") else {}
    ic_cid = ic.get("cid") if isinstance(ic.get("cid"), int) else None
    ic_logo = None
    for cid, v in (e.get("competitions") or {}).items():
        if v.get("logo"):
            to = int(cid)
            if cwc and to == CLUB_WORLD_CUP_CID:
                ic_logo = v["logo"]
                continue
            job("league_logo", logo_files(to), to, v.get("name") or "",
                have_picture(v["logo"], v.get("name") or "competition %s" % cid, log,
                             "logo", "drawn emblem", gone, logo_files(to)))
    pic = have_picture(cwc["logo"], "the Club World Cup", log, "logo", "game's emblem", gone,
                       logo_files(CLUB_WORLD_CUP_CID)) if cwc and cwc.get("logo") else None
    if pic:                      # (none: the game's own emblem stays, not a drawn one)
        job("league_logo", logo_files(CLUB_WORLD_CUP_CID), CLUB_WORLD_CUP_CID, "Club World Cup", pic)
    if ic_cid:
        name = cwc.get("old_name") or CWC_OLD_NAME
        pic = have_picture(ic_logo, name, log, "logo", "game's emblem", gone, logo_files(ic_cid)) if ic_logo else None
        if pic:
            job("league_logo", logo_files(ic_cid), ic_cid, name, pic)
        else:                    # the game's own Club World Cup emblem, as the cup had before
            job("game_emblem", logo_files(ic_cid), ic_cid, name, CLUB_WORLD_CUP_CID)
    for tid, v in (e.get("clubs") or {}).items():
        # "kit": a place of the game's NewLife gave another club (refresh_game_leagues, B57); with
        # no crest picture it gets that club's shield (or badge), as a new club does, never the
        # crest of the club that left. The club keeps its id
        if v.get("crest") or "kit" in v:
            pic = have_picture(v["crest"], v.get("name") or tid, log, gone=gone,
                               rels=crest_files(int(tid))) if v.get("crest") else None
            job("club_crest", crest_files(int(tid)), int(tid), v.get("abbr") or v.get("name") or "", pic,
                v.get("kit") or None)
    cups = cup_emblems(pl)
    libq = ((pl.get("cup_ids") or {}).get("conmebol:" + LIBQ_CODE) or {}).get("cid")
    for cid, name, logo in cups:
        if cid == libq and not logo:
            # the Pre-Libertadores: the game's own Copa Libertadores emblem from the person's install
            # (antonimus 24.10.: a drawn placeholder beside the real Libertadores; mato: "do it")
            job("game_emblem", logo_files(cid), cid, name, GAME_LIBERTADORES)
            continue
        job("league_logo", logo_files(cid), cid, name, have_picture(logo, name, log, "logo", "drawn emblem",
                                                                    gone, logo_files(cid)))
    conf_defaults = conf_logo_defaults() if FL27 else {}
    conf_sources = conf_logos(pl, conf_defaults)
    for g, logo in sorted(conf_sources.items()):
        cid = CONF_EMBLEM_CID + g
        job("league_logo", logo_files(cid), cid, CONF_GROUP_NAMES[g],
            have_picture(logo, CONF_GROUP_NAMES[g], log, "logo", "drawn emblem", gone, logo_files(cid)))
    # Background-specific overlays run after default emblems, including generated helpers.
    import continental_emblems as E
    variants = dict(pl.get(E.ROOT) or {})
    for g in conf_sources:
        name = CONF_GROUP_NAMES[g]
        if name in conf_defaults and not (pl.get("confederation_logos") or {}).get(name):
            source = E.key("conf", name)
            variants[source] = {**{m: conf_defaults[name][m] for m in E.MODES if m in conf_defaults[name]},
                                **(variants.get(source) or {})}
    if variants:
        native = E.native_ids(base) if any(k.startswith("game:") for k in variants) else ()
        targets = {E.key("game", cid): [cid] for cid in native}
        targets.update({E.key("generated", c["number"]): [c["cid"]]
                        for c in pl.get("ccups") or [] if c.get("cid")})
        for number, ids in (pl.get("concacaf_emblems") or {}).items():
            targets[E.key("generated", int(number))] = ids
        if pl.get("uecl"):
            targets["uecl"] = [UECL_CID]
        if cwc:
            targets[E.key("international", "club_world_cup")] = [CLUB_WORLD_CUP_CID]
            if ic_cid:
                targets[E.key("international", "intercontinental")] = [ic_cid]
        else:
            targets[E.key("international", "intercontinental")] = [CLUB_WORLD_CUP_CID]
        # the confederation rows of Select Team (fl26confgroups, FL 2027): their logos too, black
        # lettering (UEFA, AFC, Concacaf) was gone on the dark background (Vicentico 10.11.)
        targets.update({E.key("conf", CONF_GROUP_NAMES[g]): [CONF_EMBLEM_CID + g] for g in conf_sources})
        for code, source in ((SAM_FIRST_CODE, E.key("generated", SUDAM)),
                             (SPO_CODE, E.key("generated", SUDAM)),
                             (LIBQ_CODE, E.key("game", GAME_LIBERTADORES))):
            cid = ((pl.get("cup_ids") or {}).get("conmebol:" + code) or {}).get("cid")
            if cid:
                targets.setdefault(source, []).append(cid)
        for c in pl.get("ccups") or []:      # a cup's preliminary round wears the cup's emblem
            cid = ((pl.get("cup_ids") or {}).get(CCUP_PRE_KEY + cup_pre_code(c)) or {}).get("cid") if c.get("pre") else None
            if cid:
                targets.setdefault(E.key("generated", c["number"]), []).append(cid)
        for source, ids in targets.items():
            for mode in E.MODES:
                path = (variants.get(source) or {}).get(mode)
                for cid in ids:
                    rels = E.files(cid, mode)
                    picture = have_picture(path, source, log, "logo", "existing emblem", gone, rels)
                    if picture:
                        job("continental_variant", rels, cid, mode, picture)
    if quiet[0] > PICTURES_SAID:
        told("  ... and %d more picture(s) not on this PC, the world's own kept if it has one"
             % (quiet[0] - PICTURES_SAID))
    return jobs, flags, len(cups)


def drawn_before(jobs, old, gone):
    """the files of the picture jobs that world `old`'s last Build drew from just the same jobs
    with the same code, and that are still as it drew them: a Build copies those instead of
    drawing them again, {rel: its hash}. mato 09.11. (jibibi: 27 minutes to Build again after
    adding two leagues): 5000 crests and logos drawn anew took 4 of them."""
    try:
        with open(os.path.join(old, INPUT), encoding="utf-8") as f:
            last = json.load(f)
        ours = {}
        with open(os.path.join(old, MANIFEST), encoding="utf-8") as f:
            for line in f:
                rel, _t, h = line.rstrip("\n").partition("\t")
                if rel:
                    ours[rel] = h
    except (OSError, ValueError):
        return {}
    if last.get("format") != INPUT_FORMAT or last.get("code") != code_stamp():
        return {}
    learn_pic_hashes(last)

    import collections

    def by_rel(sigs):                    # each file: every job that writes it, in order
        out = collections.defaultdict(list)
        for s in sigs:
            for r in s[2]:
                out[r].append(json.dumps(s, sort_keys=True))
        return out
    try:
        now = by_rel(job_signature(j) for j in jobs)
    except OSError:
        return {}
    then = by_rel(last.get("jobs") or [])
    stats = last.get("stats") or {}
    native = {r for fn, _a, rels in jobs if fn == "game_emblem" for r in rels}   # the install's own
    same = {}
    for rel, sigs in now.items():
        if rel in gone or rel in native or then.get(rel) != sigs or not ours.get(rel):
            continue
        path = os.path.join(old, rel)
        try:                             # not one replaced by hand since: the same size and time, or read
            if stats.get(rel) == list(stat_of(path)) or file_hash(path) == ours[rel]:
                same[rel] = ours[rel]
        except OSError:
            pass
    return same


def _draw_picture(job):
    """one of pictures' draw jobs in a worker process (vmican, PR share-2026-12, 30.11.2026)"""
    root, i, fn, args, rels = job
    import lbassets
    getattr(lbassets, fn)(root, *args)
    return i, rels


PARALLEL_DRAWS = 64     # fewer jobs than this: the workers' start costs more than they save


def draw_all(root, draws, log=print):
    """draw pictures' jobs (i, fn, args, rels); returns (i, rels) of each. With many jobs they are
    drawn by worker processes (vmican's idea, FL26_JOBS = how many, 1 = none). A file written by
    more than one job keeps the last job's picture, so those jobs are drawn afterwards here, in
    their order; a worker that fails sends its jobs back to be drawn here."""
    import collections, lbassets
    try:
        workers = int(os.environ.get("FL26_JOBS") or 0) or max(1, min(8, (os.cpu_count() or 2) - 1))
    except ValueError:
        workers = 1
    count = collections.Counter(r for _i, _fn, _a, rels in draws for r in rels)
    apart = [d for d in draws if all(count[r] == 1 for r in d[3])]
    if workers < 2 or len(apart) < PARALLEL_DRAWS:
        apart = []
    ids = {d[0] for d in apart}
    done = []
    if apart:
        import multiprocessing
        from concurrent.futures import ProcessPoolExecutor
        me = multiprocessing.current_process()
        daemon = me._config.get("daemon")
        try:
            # Mod Studio's Build runs in a daemon process (modstudio/apart.py), which multiprocessing
            # does not let start processes; its workers end with it all the same (they read a pipe
            # that closes with it)
            me._config["daemon"] = False
            with ProcessPoolExecutor(max_workers=workers, mp_context=multiprocessing.get_context("spawn")) as pool:
                done = list(pool.map(_draw_picture, [(root, i, fn, args, rels) for i, fn, args, rels in apart],
                                     chunksize=max(1, len(apart) // (workers * 8))))
            log("  %d pictures drawn by %d worker processes" % (len(done), workers))
        except Exception as e:
            log("  pictures: worker processes failed (%s), drawn here" % e)
            done = []
            ids = set()
        finally:
            me._config["daemon"] = daemon
    for i, fn, args, rels in draws:
        if i not in ids:
            getattr(lbassets, fn)(root, *args)
            done.append((i, rels))
    return done


def pictures(pl, root, base, log=print, game=None, gone=None, old=None, known=None):
    """league logos, club crests and kits for the new leagues (tools/lbassets.py); gone (a set):
    the files of every picture whose source is not on this PC go in it (have_picture). The
    pictures are drawn from picture_jobs, which the Build also records (an edit of pictures alone
    redraws just those, pictures_only); old: the world built before, whose pictures drawn from the
    same jobs are copied (drawn_before), each with its size, time and hash in known (a dict) for
    write_manifest and keep_added."""
    import hashlib, lbassets
    jobs, flags, ncups = picture_jobs(pl, base, log, gone)
    same = drawn_before(jobs, old, gone or ()) if old else {}
    # 27.11.2026 (the profile of a full Build of the GigaPack made editable, 23 minutes): a picture
    # whose source is not on this PC (gone) was drawn as a badge or emblem -- 4354 shields, 5 of
    # the minutes -- and keep_added then put the world's own file in its place. The world's own
    # is taken here instead, in the job's turn (a later job may still draw over it), and keep_added
    # puts the same bytes there again. Drawn only when the world has no such file
    # 27.11.2026 later (pcopy.py: a file opened costs Windows 2-5 ms, 17,000 of them one by one took 95 s):
    # the world's own files are copied a few at a time before the drawing. A job's rels are all it
    # writes (drawn_before counts on that), so the order of one pass is kept: a file drawn by a job
    # before the one that copies it is written again after the drawing, one drawn after it stays drawn
    own, own_at, draws = {}, {}, []
    for i, (fn, args, rels) in enumerate(jobs):
        if same.keys() >= set(rels):
            continue
        if old and rels and gone and set(rels) <= gone and all(os.path.isfile(os.path.join(old, r)) for r in rels):
            for rel in rels:
                own_at[rel] = i
            continue
        draws.append((i, fn, args, rels))
    import pcopy
    got = pcopy.copy_files([(os.path.join(old, rel), os.path.join(root, rel)) for rel in own_at], keep=True)
    own = {rel: got[os.path.join(root, rel)] for rel in own_at}
    again = set()
    for i, rels in draw_all(root, draws, log):
        again.update(r for r in rels if own_at.get(r, -1) > i)
    for rel in sorted(again):
        with open(os.path.join(root, rel), "wb") as f:
            f.write(own[rel])
    if known is not None:
        for rel, data in own.items():        # write_manifest reads none of them again
            try:
                known[rel] = stat_of(os.path.join(root, rel)) + (hashlib.sha1(data).hexdigest(),
                                                                 hashlib.md5(data).hexdigest())
            except OSError:
                pass
    own_jobs = sum(1 for _fn, _a, rels in jobs if rels and not same.keys() >= set(rels) and set(rels) <= set(own))
    # after the drawing: a file a redrawn job wrote too is the last Build's (a few at a time, pcopy)
    got = pcopy.copy_files([(os.path.join(old, rel), os.path.join(root, rel)) for rel in sorted(same)],
                           keep=known is not None)
    if known is not None:                # the md5 too: a kit's crest is not read again (lbservers)
        for rel in sorted(same):
            dst = os.path.join(root, rel)
            known[rel] = stat_of(dst) + (same[rel], hashlib.md5(got[dst]).hexdigest())
        got = None
    cups = range(ncups)
    log("  %d league logos, %d cup logos, %d club crests%s%s" % (
        len(pl["leagues"]), len(cups), sum(len(p["teams"]) - len(game_places(p))
                                           for p in pl["leagues"] + (pl.get("others") or [])),
        ", %d country flags" % len(flags) if flags else "",
        " (%d drawn, %d as the last Build's%s)" % (
            sum(1 for j in jobs if not same.keys() >= set(j[2])) - own_jobs,
            sum(1 for j in jobs if same.keys() >= set(j[2])),
            ", %d the world's own" % own_jobs if own_jobs else "") if same or own_jobs else ""))
    build_kits(pl, root, base, game, log)


def build_kits(pl, root, base, game=None, log=print, team_bin=None, same=None):
    """the new clubs' kits (tools/mkkits.py) into root: their kit definitions, UniformParameter.bin
    and UniColor.bin under mkkits.TEAM_DIR, Kit Server kits worn in the menus under
    mkkits.TEXTURE_DIR. team_bin: the world's Team.bin when root is not the world (pictures_only's
    kits, drawn in a folder of their own). same: the world, whose kit files with the same bytes are
    not written in root but named in its mkkits.SAME_LIST (_put_kits). Returns True when kits were written"""
    if not any(p["teams"] for p in pl["leagues"] + (pl.get("others") or [])):
        return False
    plain = bool(pl.get("editable_kits"))
    unipar = kits_for(base, game)
    if not unipar:
        log("  WARNING: no kits file (UniformParameter.bin) beside the tables, none unpacked from the game and "
            "no mod that has one: the new clubs get no kit (Unpack from game, then Build again)")
        return False
    if unipar != kits_file(base):
        log("  kits drawn on %s (the tables folder has no UniformParameter.bin beside it)" % unipar)
    import mkkits
    ours = our_clubs(pl)            # the clubs this Build made: their ids depend on the database (#54)
    if not ours:
        return False
    args = ["mkkits.py", "--team-bin", team_bin or os.path.join(root, "common", "etc", "pesdb", "Team.bin"),
            "--unipar", unipar, "--root", root, "--archive", "--clubs", ",".join(map(str, ours)),
            "--fill"]               # clubs another editor added get a kit too (Discord 12.10.)
    if same:
        args += ["--same", same]
    over = other_uniforms(game)
    if over:
        # their entries go into ours: ours is read first and would hide them (Kit Studio clubs)
        args += ["--over", ";".join(over)]
    uc = unicolor_for(unipar, game)
    if uc:
        # the kit menus offer as many kits as UniColor.bin says, home and away for a club without a
        # record: every new club had only two to pick, its third kit made but never offered (08.11.)
        args += ["--unicolor", uc]
        uco = other_unicolors(game)
        if uco:                     # another mod's kit counts for the game's clubs (Slotkits_V3)
            args += ["--unicolor-over", ";".join(uco)]
    else:
        log("  WARNING: no UniColor.bin in the game: the kit menus offer the new clubs home and away only")
    if plain:
        # editable_kits: no licensed kit lent; each club gets plain 1st/2nd/GK definitions of its
        # own, the kind Edit > Teams > Strip paints (Paste Image too).  Without them a club wore
        # team 0's fallback and Paste Image did not stick (GitHub #112)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = mkkits.build(args + ["--plain"])
        if rc:
            raise BuildError("kits: %s" % buf.getvalue())
        log("  kits: plain, editable in Edit > Teams > Strip -- " + next(
            (l.strip() for l in buf.getvalue().splitlines() if l.startswith("wrote") and "kit" in l), "written"))
        dressed = plain_but_dressed(pl, ours, game)
        if dressed:
            log("  WARNING: %d new clubs have Kit Server kits (%s), but Plain kits to change in Edit mode is "
                "on: Kit Server does not dress a club with a plain kit, so those kits are not worn. To wear "
                "them, untick Plain kits on the Build page and Build again (B120)"
                % (len(dressed), ", ".join(map(str, dressed[:8])) + (" ..." if len(dressed) > 8 else "")))
        return True
    args += ["--stamp", code_stamp()]     # the kit files' record (mkkits.KITS_MANIFEST), B-perf 30.11.2026
    colours = kit_colours(pl, game)
    if colours:
        cj = os.path.join(root, "kit-colours.json.tmp")
        json.dump(colours, open(cj, "w", encoding="utf-8"))
        args += ["--colours", cj]
    t = unipar[:len(unipar) - len(UNIPAR)].rstrip(os.sep)   # the unpack folder the kits file is in
    if os.path.exists(os.path.join(t, KIT_TEXTURES)):
        args += ["--textures", os.path.join(t, KIT_TEXTURES)]
    # B506: the clubs with Kit Server kits wear them in the menus too, not only from the first match
    real = {t_: d for t_, d in real_kit_folders(pl, game).items() if t_ in set(ours)}
    nothird = no_third(pl, ours, real, game)     # third_state's, which pictures_only compares
    if nothird:
        args += ["--no-third", ",".join(map(str, sorted(nothird)))]
    rj = dj = None
    if real:
        rj = os.path.join(root, "kit-real.json.tmp")
        json.dump(real, open(rj, "w", encoding="utf-8"))
        args += ["--real", rj]
    # the clubs wearing a kit Mod Studio drew: their definitions name its files, fl26menukits serves them
    drawn = drawn_kit_folders(pl, game, set(ours) - set(real))
    if drawn:
        dj = os.path.join(root, "kit-drawn.json.tmp")
        json.dump(drawn, open(dj, "w", encoding="utf-8"))
        args += ["--drawn", dj]
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = mkkits.build(args)
    if colours:
        os.remove(cj)
    for f in (rj, dj):
        if f:
            os.remove(f)
    if rc:
        raise BuildError("kits: %s" % buf.getvalue())
    log("  kits: " + next((l.strip() for l in buf.getvalue().splitlines() if l.startswith("wrote") and "kit" in l), "written"))
    for l in buf.getvalue().splitlines():      # other mods' kits laid in, said (alessandroo 23.11.)
        if "laid over the game's" in l or "entries, " in l and "not in the game's" in l:
            log("  kits: " + l.strip())
    for l in buf.getvalue().splitlines():
        if "in the menus too" in l:
            log("  kits: " + l.strip())
    return True


def our_clubs(pl):
    """the team ids of the clubs a Build makes kits for: the new clubs, and the clubs put in place of
    one of the game"""
    ours = []
    for p in pl["leagues"] + (pl.get("others") or []):
        gp = game_places(p)
        ours += [tid for k, tid in enumerate(p["teams"]) if k not in gp]
        ours += [g["swap_id"] for g in gp.values() if isinstance(g.get("swap"), dict) and g.get("swap_id")]
    return ours


def _listdir(d):
    try:
        return os.listdir(d)
    except OSError:
        return []


def drawn_kit_folders(pl, game, only):
    """{team id: [folder, folder within the kit library]} of the clubs of `only` whose kit Mod Studio
    drew (lbservers, kitmaker.txt) is in the kit library now, with its first kit's texture: the world's
    folder of the club (lbservers.made_rel). A club whose map.txt line in effect names another folder
    (a kit of yours) is left out: its kit in the menus stays the lent one, as before"""
    try:
        import lbservers
        sider = siderdir.find(game) if game else ""
        if not sider or not os.path.isdir(sider):
            return {}
        klib = lbservers.libs(sider)[0]
        w = lbservers.safe(pl.get("world") or "FL26 world")
        served = None
        out = {}
        mi = lbservers.made_index(pl)
        for p in pl["leagues"] + (pl.get("others") or []):
            folders = p.get("kit_folders") or []
            for k, tid in enumerate(p["teams"]):
                if tid is None or int(tid) not in only or (k < len(folders) and folders[k]):
                    continue
                rel = lbservers.made_rel(pl, w, p.get("name") or "Other clubs", k, mi)
                d = lbservers.disk_path(sider, klib, rel)
                # the first kit's texture under the club's id, or the id it was drawn under
                # (mkkits.drawn_blob: 645 GigaPack kits, Brisbane Roar's u71734p1, k050k 01.12.2026)
                if not (os.path.isfile(os.path.join(d, "kitmaker.txt"))
                        and (os.path.isfile(os.path.join(d, "p1", "u%dp1.ftex" % int(tid)))
                             or any(re.fullmatch(r"u\d+p1\.ftex", f, re.I) for f in _listdir(os.path.join(d, "p1"))))):
                    continue
                if served is None:
                    served = served_kits(game)
                s = served.get(int(tid))
                if s and os.path.normcase(os.path.abspath(s)) != os.path.normcase(os.path.abspath(d)):
                    continue
                out[int(tid)] = [d, rel]
        return out
    except (OSError, ValueError, TypeError, IndexError, KeyError):
        return {}


def menu_kits_drawn(built, root, game, log=print):
    """after a Switch on: the clubs whose kits it drew just now (lbservers.DRAWN_NOW) and the Build
    before it could not dress (a new world's first Build: the kits are drawn at its Switch on) get
    their definitions dressed in the world (mkkits.serve_in_world)"""
    import lbservers, mkkits
    now = set(lbservers.DRAWN_NOW)
    if not now:
        return 0
    have = mkkits.read_menu_kits(os.path.join(root, mkkits.TEAM_DIR.replace("/", os.sep), mkkits.MENU_KITS))
    want = now - set(have)
    if not want:
        return 0
    real = real_kit_folders(built, game)
    drawn = drawn_kit_folders(built, game, want & set(our_clubs(built)) - set(real))
    if not drawn:
        return 0
    try:
        n = len(mkkits.serve_in_world(root, drawn))
    except (OSError, ValueError, struct.error) as e:
        log("kits: the kits drawn just now not put in the menus (%s); the next Build does it" % e)
        return 0
    if n:
        log("kits: %d club(s) whose kits were drawn just now wear them in the menus too" % n)
    return n


def served_kits(game):
    """{team id: folder} of the kits Kit Server has for the clubs in <game>: the lines of its
    map.txt whose folder is there, one in effect before one switched off (a world switched off
    for the Build still has its lines, with the mark in front)"""
    import lbservers, lbstadiums
    try:
        sider = siderdir.find(game) if game else ""
        if not sider or not os.path.isdir(sider):
            return {}
        klib = lbservers.libs(sider)[0]
        on, off = {}, {}
        for l in lbstadiums.read(os.path.join(sider, klib, "map.txt"))[0]:
            m = lbservers.LINE.match(l)
            rel = m.group(3).strip() if m else ""
            if not rel:
                continue
            d = lbservers.disk_path(sider, klib, rel)      # a Windows path on a Mac too (B563)
            if lbservers.is_kit_folder(d):
                (off if m.group(1) else on).setdefault(int(m.group(2)), d)
        off.update(on)
        return off
    except (OSError, ValueError, TypeError):
        return {}


def has_third(d):
    """a Kit Server kit folder with a third kit (p3 with its config.txt)"""
    return bool(d) and os.path.isfile(os.path.join(d, "p3", "config.txt"))


def no_third(pl, ours, real, game=None):
    """the clubs of ours dressed by Kit Server (a kit folder in the recipe, real, or a line Kit
    Server serves) none of whose kits has a third: Build lends them none (mkkits --no-third).
    conventinho 23.11.2026: p1 and p2 of his own, and the game offered another club's kit as the
    third. A club whose world kit has a p3 keeps it (lbservers.fill_kit puts it beside yours)"""
    served = served_kits(game) if game else {}
    world = {}                       # {team id: the world's own folder in the kit library}
    try:
        import lbservers
        sider = siderdir.find(game) if game else ""
        if sider and os.path.isdir(sider):
            klib = os.path.join(sider, lbservers.libs(sider)[0])
            w = lbservers.safe(pl.get("world") or "FL26 world")
            mi = lbservers.made_index(pl)
            for p in pl["leagues"] + (pl.get("others") or []):
                for k, tid in enumerate(p["teams"]):
                    if tid is not None:
                        world[int(tid)] = os.path.join(klib, lbservers.made_rel(pl, w, p.get("name") or "Other clubs", k, mi))
    except (OSError, ValueError, TypeError, IndexError, KeyError):
        world = {}
    out = set()
    for tid in set(ours):
        have = [d for d in (real.get(tid), served.get(tid), world.get(tid)) if d and os.path.isdir(d)]
        if have and not any(has_third(d) for d in have):
            out.add(tid)
    return out


def third_state(pl, game=None):
    """sorted ids of the clubs build_kits lends no third kit (no_third, the same real folders), []
    for plain kits or no clubs of ours: what write_input keeps and pictures_only compares"""
    if pl.get("editable_kits"):
        return []
    ours = our_clubs(pl)
    if not ours:
        return []
    real = {t_: d for t_, d in real_kit_folders(pl, game).items() if t_ in set(ours)}
    return sorted(no_third(pl, ours, real, game))


def real_kit_folders(pl, game=None):
    """{team id: Kit Server folder} of the clubs with a kit folder in the recipe: the folder named,
    or, not on this PC (a world from a zip, B482), the copy Kit Server serves for the club"""
    out, served = {}, None
    for p in pl["leagues"] + (pl.get("others") or []):
        folders = p.get("kit_folders") or []
        for k, tid in enumerate(p["teams"]):
            if tid is None or k >= len(folders) or not folders[k]:
                continue
            d = folders[k]
            if not os.path.isdir(d):
                if served is None:
                    served = served_kits(game)
                d = served.get(int(tid))
            if d and os.path.isdir(d):
                out[int(tid)] = d
    return out


def kit_colours(pl, game=None):
    """{team id: [home words, away words]} for mkkits --colours: a NewLife club (club_kits) gets the
    shipped kit nearest its own colours; one without them but with a Kit Server folder (kit_folders)
    the kit nearest that folder's p1\\config.txt, marked "kit server" (mkkits counts its donors
    apart, so the others' stay). B444 (manel 13.11.): Kit Server dresses a club in matches and Edit
    only, the menus (ML Player Info) show the kit Build lent, and it was any colour.
    B482 (15.11.2026): a world from a zip names the folders of its maker's PC ("source/d061/..."),
    which are not here; made editable and built, five GigaPack clubs were lent other kits than in
    the zip. A folder that is not on this PC is read from the copy of it the world brought, the
    one Kit Server serves for the club in <game>"""
    import kitpics
    colours = {}
    served = None
    for p in pl["leagues"] + (pl.get("others") or []):
        home, away = p.get("club_kits") or [], p.get("club_away_kits") or []
        folders = p.get("kit_folders") or []
        for k, tid in enumerate(p["teams"]):
            if k < len(home) and home[k]:
                colours[tid] = [home[k], away[k] if k < len(away) else ""]
            elif tid is not None and k < len(folders) and folders[k]:
                d = folders[k]
                if not os.path.isdir(d):
                    if served is None:
                        served = served_kits(game)
                    d = served.get(int(tid))
                words = kitpics.config_colours(d) if d else None
                if words:
                    colours[tid] = [words, "", "kit server"]
    return colours


def regen_pool(game):
    r"""the bytes of the face pool the game's fl26regen reads (SiderAddons\modules\
    fl26regen_faces.bin), or the pool built from the repository when it is not there yet: the
    "poolface" lines name a face by its place k, the same face with every pack of the pool
    (facepool.py)"""
    try:
        with open(os.path.join(siderdir.find(game), "modules", "fl26regen_faces.bin"), "rb") as f:
            return f.read()
    except (OSError, TypeError, ValueError):
        import facepool
        return facepool.pool_pack()


def boots_and_gloves(game, base, db, root, log=print):
    """FL 2027: the world's own BootsList.bin and GloveList.bin in its folder `root` (lbboots: the
    game keeps who wears which boots in two lists by player id, and a new player of a world has
    no line -- every one of them wore the same black boots, mato 13.11.2026). The game's lines
    stay; every new player gets boots a player of the game wears, every new goalkeeper gloves.
    Nothing is written when the game's archives have no list, or the world no new player."""
    import lbboots, checkratings, shutil, tempfile
    game_ids = set(checkratings.Table(base).players)
    world = checkratings.Table(db).players
    new = sorted(set(world) - game_ids)
    if not new:
        return 0
    took = tempfile.mkdtemp(prefix="fl26boots")
    try:
        src = lbboots.game_files(game, took, season_cpks)
        done = []
        for what, lst, table, rec, ids in (
                ("boots", lbboots.BOOTS, lbboots.BOOTS_TABLE, lbboots.BOOTS_REC, new),
                ("gloves", lbboots.GLOVES, lbboots.GLOVES_TABLE, lbboots.GLOVES_REC,
                 [p for p in new if checkratings.position(world[p][0]) == "GK"])):
            if lst not in src:
                log("  %s: the game's archives have no %s -- left as they are" % (what, os.path.basename(lst)))
                continue
            data = open(src[lst], "rb").read()
            known = lbboots.models(open(src[table], "rb").read(), rec) if table in src else None
            # other mods' lists go into the world's: it is read first and would hide theirs
            others = []
            for p in other_uniforms(game, lst):
                try:
                    others.append(lbboots.read(open(p, "rb").read()))
                    log("  %s: %d line(s) of %s taken in" % (what, len(others[-1]), p))
                except (OSError, ValueError) as e:
                    log("  %s: %s not read (%s)" % (what, p, e))
            game_lines, theirs = lbboots.laid_over(lbboots.read(data), others)
            lines, n = lbboots.merged(game_lines, game_ids, ids, known, what, theirs)
            if not n:
                continue
            out = os.path.join(root, lst.replace("/", os.sep))
            os.makedirs(os.path.dirname(out), exist_ok=True)
            with open(out, "wb") as f:
                f.write(lbboots.write(lines, data[:3] if data[3:8] == b"WESYS" else lbboots.HEAD))
            done.append("%s for %d" % (what, n))
        if done:
            log("  new players: " + ", ".join(done))
        return len(done)
    except (OSError, ValueError, KeyError, AssertionError) as e:
        log("  boots and gloves of the new players: left as they are (%s)" % e)
        return 0
    finally:
        shutil.rmtree(took, ignore_errors=True)


def unicolor_for(unipar, game):
    """the game's UniColor.bin: beside the kits file in its unpack folder, else taken out of the
    game's archives into that folder now (an unpack of an older Mod Studio has none); the newest
    copy, download over Data, as the game reads them. None when the game has none"""
    t = unipar[:len(unipar) - len(UNIPAR)].rstrip(os.sep) if unipar.replace(os.sep, "/").endswith(UNIPAR) else None
    if t:
        f = os.path.join(t, UNICOLOR.replace("/", os.sep))
        if os.path.isfile(f):
            return f
    if not game or not t:
        return None
    import cpkread
    for c in (sorted(glob.glob(os.path.join(game, "Data", "*.cpk"))) +
              season_cpks(os.path.join(game, "download")) +
              sorted(glob.glob(os.path.join(game, "download", "data_extra*.cpk")))):
        try:
            if UNICOLOR in cpkread.names(c):
                cpkread.extract(c, t, [UNICOLOR])
        except (OSError, ValueError, KeyError):
            pass
    f = os.path.join(t, UNICOLOR.replace("/", os.sep))
    return f if os.path.isfile(f) else None


def kit_server_clubs(game):
    """the team ids Kit Server's map.txt gives a kit folder (lines switched on), in the folder the
    game's sider reads: content\\kit-server, or SPFL26's content\\kits"""
    try:
        sider = siderdir.find(game) if game else None
    except (OSError, ValueError):
        sider = None
    out = set()
    for d in ("kit-server", "kits"):
        try:
            text = open(os.path.join(sider, "content", d, "map.txt"), encoding="utf-8-sig", errors="replace").read()
        except (OSError, TypeError):
            continue
        for l in text.splitlines():
            m = re.match(r"\s*(\d+)\s*,", l)
            if m:
                out.add(int(m.group(1)))
    return out


def plain_but_dressed(pl, ours, game):
    """B120: the new clubs (ids ours) that have Kit Server kits -- a kit folder in the recipe or a
    line in Kit Server's map.txt (Import kits) -- in a world built with editable_kits. Kit Server
    leaves a club with a plain (unlicensed) kit undressed ("the team is unlicensed. Disabling
    kits"), so a player who imported kits saw none of them and was told nothing (ZeDosCaes 17.10.)"""
    have = kit_server_clubs(game)
    for p in pl["leagues"] + (pl.get("others") or []):
        for k, f in enumerate(p.get("kit_folders") or []):
            if f and k < len(p["teams"]):
                have.add(p["teams"][k])
    return sorted(t for t in set(ours) if t in have)


def other_unicolors(game):
    """the UniColor.bin files of the other mods sider.ini serves, lowest priority first, as
    other_uniforms. alessandroo 23.11.2026 (GigaPack, Slotkits_V3 under it): Slotkits brings a
    UniColor.bin that gives the game's clubs their extra kits; the world's, built from the game's
    alone and served first, hid it, and the kit menus offered the game's count only, though a
    Build had laid Slotkits' kit entries into the world's UniformParameter.bin"""
    return other_uniforms(game, UNICOLOR)


def other_uniforms(game, rel=UNIPAR):
    """the UniformParameter.bin files (rel: another file beside it) of the other mods sider.ini
    serves, lowest priority first (sider gives the root listed first the priority).  The worlds
    of ours are left out: the one being built is replaced, and an old one is not served."""
    try:
        import siderdir
        sider = siderdir.find(game) if game else None
        if not sider:
            return []
        lines = open(os.path.join(sider, "sider.ini"), encoding="utf-8-sig", errors="replace").read().splitlines()
    except (OSError, ImportError, ValueError):
        return []
    out = []
    for l in lines:
        m = re.match(r'\s*cpk\.root\s*=\s*"([^"]+)"', l)
        if not m:
            continue
        d = m.group(1)
        d = os.path.normpath(d if os.path.isabs(d) else os.path.join(sider, d))
        f = os.path.join(d, rel.replace("/", os.sep))
        if os.path.exists(f) and not os.path.exists(os.path.join(d, "leaguebuilder-plan.json")):
            out.append(f)
    return out[::-1]


def cup_emblems(pl):
    """[(competition id, name, picture or None)] of the cups the world gets: national and super
    cups, league, play-off (and their finals, playoff_finals) and pre-season cups, the continental
    ones, and the Conference League (the game has no emblem for 174 -- a cup without one shows a
    blank in Select Team and the fixtures, issue #36). The label of a drawn one is the initials of its name."""
    out = []
    for p in pl["leagues"]:
        c = p.get("own_cup") or {}
        if c.get("cid"):
            out.append((c["cid"], c["name"], c.get("logo")))
        if c.get("super_cid"):
            out.append((c["super_cid"], c["super"], c.get("super_logo")))
    for c in (pl.get("ccups") or []) + (pl.get("home_cups") or []) + (pl.get("game_supers") or []):
        if c.get("cid"):
            out.append((c["cid"], c["name"], c.get("logo")))
        f = c.get("final") or {}                       # a league play-off's final (playoff_finals)
        if f.get("cid"):
            out.append((f["cid"], f["name"], f.get("logo")))
    helper = (pl.get("cup_ids") or {}).get("concacaf:FL_CCC_R1") or {}
    if helper.get("cid") and not pl.get("concacaf_integration"):
        primary = next((c for c in pl.get("ccups") or [] if c.get("number") == concacaf.TARGET), {})
        out.append((helper["cid"], "CONCACAF Round One", primary.get("logo")))
    for number, ids in (pl.get("concacaf_emblems") or {}).items():
        appearance = concacaf_appearance(pl, int(number))
        out.extend((cid, appearance["name"], appearance.get("logo")) for cid in ids)
    # the modern CONMEBOL helper cups (helper_ids) wear the emblem of the cup they are a round of:
    # with none of their own, the Sudamericana's first stage showed no emblem in the fixtures (B220,
    # antonimus 23.10.)
    sud = next((c for c in pl.get("ccups") or [] if c.get("number") == SUDAM), {})
    for code, name, logo in ((SAM_FIRST_CODE, sud.get("name") or SAM_FIRST_NAME, sud.get("logo")),
                             (SPO_CODE, sud.get("name") or SPO_NAME, sud.get("logo")),
                             (LIBQ_CODE, "Copa Libertadores", None)):
        h = (pl.get("cup_ids") or {}).get("conmebol:" + code) or {}
        if h.get("cid"):
            out.append((h["cid"], name, logo))
    for c in pl.get("ccups") or []:          # and a cup's preliminary round the cup's
        h = ((pl.get("cup_ids") or {}).get(CCUP_PRE_KEY + cup_pre_code(c)) or {}) if c.get("pre") else {}
        if h.get("cid"):
            out.append((h["cid"], cup_pre_name(c), c.get("logo")))
    if pl.get("uecl"):
        out.append((UECL_CID, "UECL", pl.get("uecl_logo")))
    return out


def mp_column(root, game, log=print):
    """the standings tables with an MP column (matches played) between Points and W, the A column
    kept: the world's copy of rankingTeam.bin (tools/mkmpcol.py), which fl26swiss.dll fills. A
    layout it does not know (another mod's) is left as it is, and the tables stay the game's."""
    import mkmpcol
    try:
        out = call(mkmpcol, ["--root", root, "--game", game])
    except BuildError as e:
        log("  no MP column: %s" % str(e).strip().splitlines()[0])
        return
    if out.startswith("left as it is"):
        log("  no MP column: %s" % out.strip().splitlines()[0])
    else:
        log("  standings with an MP column")


def team_crest(root, game, log=print):
    """the clubs' crests in the Team List rows (a league's clubs in Database > Team Info): the
    world's copy of teamSelectSingle.bin with a crest cell in each row (tools/mkteamcrest.py), which
    fl26squadlist.dll fills. A layout it does not know (another mod's) is left as it is, and a
    club row keeps the empty badge."""
    import mkteamcrest
    try:
        out = call(mkteamcrest, ["--root", root, "--game", game])
    except BuildError as e:
        log("  no crests in the Team List: %s" % str(e).strip().splitlines()[0])
        return
    if out.startswith("left as it is"):
        log("  no crests in the Team List: %s" % out.strip().splitlines()[0])
    else:
        log("  crests in the Team List")


def region_modules(pl, root, game, log=print):
    """fl26regions.lua and fl26regnames.lua for this world, into <world>/modules/.

    Both patch the exe with tables that name competitions and regions, so they are made per
    world (tools/mkregioncats.py, tools/mkregnames.py) and switch_on() puts them in place: the
    new leagues get their heading in the competition list, a new country a region heading of
    its own instead of the previous country's -- its own flag, drawn into the world's copy of
    the category menu by tools/mkcatflags.py. Each generator checks every byte it will
    change against the game's own exe first, so a different exe gives no module, not a bad one.
    """
    comps = sorted({p["cid"] for p in pl["leagues"]})
    if not comps:
        return
    import flpaths
    exe = flpaths.game_exe(game)
    if not os.path.exists(exe):
        log("  no region headings: no %s" % exe)
        return
    import flpaths
    flpaths.EXE = exe
    d = os.path.join(root, "modules")
    os.makedirs(d, exist_ok=True)
    import mkregioncats, mkregnames, mkcatflags
    try:
        # the flag of each new country as its heading picture; mkregnames then points the
        # region at it (a country with no flag picture gets the plain international flag)
        call(mkcatflags, ["--root", root, "--game", game])
    except BuildError as e:
        log("  no flag headings: %s" % str(e).strip().splitlines()[0])
    try:
        call(mkregioncats, ["--root", root, "--comps", ",".join(map(str, comps)),
                            "--out", os.path.join(d, "fl26regions.lua"), "--write"])
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = mkregnames.main(["--root", root, "--out", os.path.join(d, "fl26regnames.lua")])
        if rc:
            raise BuildError("mkregnames returned %s: %s" % (rc, buf.getvalue()))
    except (BuildError, SystemExit) as e:
        log("  no region headings: %s" % str(e).strip().splitlines()[0])
        return
    log("  region headings for %d leagues" % len(comps))


def mp_for_world(root, game, log=print):
    """a world built before 0.2.5 (Worldpack r12, Europack eu4 ...) has no rankingTeam.bin of its
    own, so its tables had no MP column: made at switch on as a Build makes it (mp_column). One
    built before 0.3.0 has ours without the zone strips: made again the same way. A
    layout of another mod's is left as it is."""
    import mkmpcol
    f = os.path.join(root, *mkmpcol.PACKAGE.split("/"))
    if os.path.exists(f) and not (mkmpcol.has_mp(f) and not mkmpcol.has_zones(f)):
        return
    mp_column(root, game, log)


def crest_for_world(root, game, log=print):
    """a world built before the Team List had crests has no teamSelectSingle.bin of its own: made
    at switch on as a Build makes it (team_crest)"""
    import mkteamcrest
    if os.path.exists(os.path.join(root, *mkteamcrest.PACKAGE.split("/"))):
        return
    team_crest(root, game, log)


def regnames_for_exe(root, game, log=print):
    """a world built before 0.2.6 brings an fl26regnames.lua with one cave (0x1426d1f20), and
    FL27's exe (SmokePatch, 31.10.2026) has code there, so that module writes nothing: made again
    from the world for the game's own exe, with every cave mkregnames knows"""
    f = os.path.join(root, "modules", "fl26regnames.lua")
    try:
        if "local sets = {" in open(f, encoding="utf-8", errors="replace").read():
            return
    except OSError:
        return
    import flpaths, mkregnames
    exe = flpaths.game_exe(game)
    if not os.path.exists(exe):
        return
    flpaths.EXE = exe
    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf):
            rc = mkregnames.main(["--root", root, "--out", f + ".new"])
    except SystemExit as e:
        rc = e
    if rc:
        log("  region headings kept as the world has them: %s" % str(rc).strip().splitlines()[0])
        try:
            os.remove(f + ".new")
        except OSError:
            pass
        return
    os.replace(f + ".new", f)
    log("  region headings made again for this game's exe (%s)" % os.path.basename(exe))


def regioncats_for_exe(root, game, log=print):
    """a world built before 06.11.2026 brings an fl26regions.lua whose rows sit in the .rdata cave
    behind the game's "cmp eax, imm8" bound: from 128 rows (48 leagues of ours) the byte reads as
    negative and a competition with no row is looked for past the table. Made again from the same
    competitions -- read out of the old module's rows -- with the rows in a page of their own
    (tools/mkregioncats.py). If the game's exe is not the one mkregioncats knows, the world keeps
    the module it has."""
    f = os.path.join(root, "modules", "fl26regions.lua")
    try:
        text = open(f, encoding="utf-8", errors="replace").read()
    except OSError:
        return
    if "fl26regions_VirtualAlloc" in text:
        return
    m = re.search(r'local rows = \{va=0x[0-9a-fA-F]+, old="[0-9a-f]*", new="([0-9a-f]+)"\}', text)
    import flpaths, mkregioncats
    if not m or len(m.group(1)) % 16:
        log("  competition headings kept as the world has them: rows not read")
        return
    rows = bytes.fromhex(m.group(1))[mkregioncats.ROWS_N * 8:]
    comps = [struct.unpack_from("<I", rows, i)[0] for i in range(0, len(rows), 8)]
    exe = flpaths.game_exe(game)
    if not comps or not os.path.exists(exe):
        return
    flpaths.EXE = exe
    try:
        call(mkregioncats, ["--root", root, "--comps", ",".join(map(str, comps)),
                            "--out", f + ".new", "--write"])
    except (BuildError, SystemExit) as e:
        log("  competition headings kept as the world has them: %s" % str(e).strip().splitlines()[0])
        try:
            os.remove(f + ".new")
        except OSError:
            pass
        return
    os.replace(f + ".new", f)
    log("  competition headings made again for %d leagues, in a page of their own" % len(comps))


# ---- install: the modules that read a world ----

def pack_dir():
    """the module pack (tools/lbpack.py): next to the program, inside it, or the repo's build"""
    for d in (os.path.join(os.path.dirname(os.path.abspath(sys.argv[0])), "pack"),
              os.path.join(getattr(sys, "_MEIPASS", HERE), "pack"),
              os.path.join(os.path.dirname(HERE), "out", "lbpack")):
        if os.path.exists(os.path.join(d, "modules.txt")):
            return d
    raise BuildError("the module pack is missing (a folder called pack next to the program)")


def keep_before(path, reason, sider=None, keep_n=30):
    """a copy of `path` before Build, Install the modules or Switch on changes it: a restore point
    in SiderAddons\\ModStudio\\backups (Restore points shows it, Put Sider back as before Mod Studio
    takes the first one). Until 0.2.4 it was <file>.before-builder / <file>.prev next to the file
    and modules\\before-builder-<n>\\ (mato 15.10.: no more copies next to the files)"""
    from modstudio import backups
    return backups.before_change(path, reason, sider, keep_n)


def ini_lines(game):
    ini = os.path.join(siderdir.find(game), "sider.ini")
    if not os.path.exists(ini):
        raise BuildError("no %s -- is Sider installed in this game folder?" % ini)
    return ini, open(ini, encoding="utf-8", errors="replace").read().splitlines()


def module_of(line):
    """the module a lua.module line names, commented out or not, and whether it is live"""
    s = line.strip()
    live = not s.startswith((";", "#"))
    s = s.lstrip(";#").strip()
    if not s.startswith("lua.module") or "=" not in s:
        # 25.11. ticket 3504 (0.4.0): a "lua.module" line with no "=" (a note, "lua.module x.lua") made
        # split("=")[1] an IndexError and Mod Studio died at start; such a line names no module, it is left as it is
        return None, False
    name = s.split("=", 1)[1].split(";")[0].strip().strip('"').lower()
    return (name[:-4] if name.endswith(".lua") else name), live


# Modules of ours a player may switch off for good (Gu, 2026-10-07: "can the regen system be
# disabled completely?"). Unticking one on the Lua modules page lists it in modules\fl26-off.txt,
# and Build / Install / switching worlds then leave its line switched off instead of turning it
# back on as they do every other module of the pack.
OPTIONAL_MODULES = ("fl26regen",)
OFF_FILE = "fl26-off.txt"


def modules_off(mdir):
    """the optional modules the player switched off (OFF_FILE in the modules folder `mdir`)"""
    try:
        with open(os.path.join(mdir, OFF_FILE), encoding="utf-8") as f:
            return {l.strip() for l in f if l.strip() in OPTIONAL_MODULES}
    except OSError:
        return set()


def set_modules_off(mdir, off):
    """write OFF_FILE: the optional modules in `off` stay off; none left removes the file"""
    path = os.path.join(mdir, OFF_FILE)
    off = sorted(m for m in set(off) if m in OPTIONAL_MODULES)
    if off:
        with open(path, "w", encoding="utf-8") as f:
            f.write("# switched off on the Lua modules page; Build leaves them off\n" + "\n".join(off) + "\n")
    elif os.path.exists(path):
        os.remove(path)


def retired_modules():
    """{old module: the bundle that replaced it} (the pack's retired.txt, lbpack.BUNDLES)"""
    try:
        with open(os.path.join(pack_dir(), "retired.txt"), encoding="utf-8") as f:
            return dict(l.split()[:2] for l in f if len(l.split()) >= 2)
    except (OSError, BuildError):
        return {}


OURS_HEAD = "; ---- FL26 Mod Studio: its modules, in the order they load. Mod Studio keeps this block ----"
OURS_END = "; ---- end of the FL26 Mod Studio modules ----"


def group_ours(lines):
    """put the lua.module lines of Mod Studio's modules (fl26..., on or off) together, between
    OURS_HEAD and OURS_END, where the first of them is (0.2.4: "group our modules in sider so it
    is easier to read"). Their order among themselves and every other line's stay as they were;
    only another module that sat between two of ours ends up after the block. Changes `lines` in
    place; True when it moved anything."""
    def ours(l):
        m = module_of(l)[0]
        if m == CINE_MODULE:       # its own place: before common\cinematics.lua (cine_place)
            return False
        if m:
            return "\\" not in m.replace("/", "\\") and m.startswith("fl26")
        # a note someone left in front of one of ours: "; off 25.09. lua.module = "fl26probe.lua""
        t = l.strip()
        return t.startswith((";", "#")) and re.search(r'lua\.module\s*=\s*"fl26', t) is not None
    marks = {OURS_HEAD, OURS_END}
    idx = [i for i, l in enumerate(lines) if ours(l)]
    if not idx:
        return False
    block = [lines[i] for i in idx]
    first = idx[0]
    # blank lines among ours go: they would pile up under the block
    gaps = {i for i in range(idx[0], idx[-1]) if not lines[i].strip()}
    rest = [(i, l) for i, l in enumerate(lines)
            if i not in set(idx) and i not in gaps and l.strip() not in marks]
    at = sum(1 for i, _l in rest if i < first)
    new = [l for _i, l in rest]
    new[at:at] = [OURS_HEAD] + block + [OURS_END]
    if new == lines:
        return False
    lines[:] = new
    return True


def cine_place(lines):
    r"""fl26cine's line just before the first live line of a cinematics module (common\cinematics.lua
    of the packs): sider takes a file from the first module that has it, so the finals' folders must
    come before the shared module's. Without such a line it stays where it is. Changes `lines` in
    place; True when it moved."""
    at = next((i for i, l in enumerate(lines) if module_of(l)[0] == CINE_MODULE and module_of(l)[1]), None)
    cin = next((i for i, l in enumerate(lines) if module_of(l)[1] and module_of(l)[0]
                and module_of(l)[0].replace("/", "\\").rpartition("\\")[2].lower() == "cinematics"), None)
    if at is None or cin is None or at == cin - 1:
        return False
    line = lines.pop(at)
    lines.insert(cin - 1 if at < cin else cin, line)
    return True


def stale_line(base, order, have):
    """the module of `order` (loaded) that `base` is an old form of, or None:
    fl26caps.<set> (patchset.py keeps every set under its own name) beside fl26caps, or another
    count of a numbered one (fl26slots128 beside fl26slots250, fl26regs300 beside fl26regs600).
    Both on, the second refuses the bytes the first patched (B80)."""
    if base in order or not base.startswith("fl26"):
        return None
    head = base.split(".", 1)[0]
    if head != base:
        return head if head in order and head in have else None
    m = re.match(r"^(fl26[a-z]+)(\d+)$", base)
    return next((x for x in order if m and re.match(r"^%s\d+$" % m.group(1), x) and x in have), None)


def ensure_modules(game, order, want, log=print):
    """make every module in `want` a live lua.module line of sider.ini, in `order`'s order.

    A commented-out line is switched back on where it is; a missing one goes in after the
    nearest module before it in `order` that the file already loads (or before the first after
    it). Nothing else in the file moves. Returns the modules it touched.

    A line that loads one of these modules out of a before-builder-<n> folder -- the copies
    install_modules keeps of what it replaced -- is pointed back at the module itself: the
    old copy is out of date, and its Lua looks for its DLL in modules, not next to itself
    (evo-web, 2026-09-29: every fl26 line read before-builder-1/..., LoadLibraryA failed
    with error 126 for all four DLLs, and the diagnostics said none of them was loaded)."""
    off = modules_off(os.path.join(siderdir.find(game), "modules"))
    if off & set(want):
        log("sider.ini: left off as you switched them off: %s" % ", ".join(sorted(off & set(want))))
    want = [m for m in want if m not in off]
    ini, lines = ini_lines(game)
    # a module 0.2.0 bundled (fl26nullguard ... -> fl26guards): its own line goes off, or the
    # fix would be applied twice and the second time refuse the already patched bytes
    # only when the bundle is loaded too: Switch on hands in the world's modules alone, and turned
    # the guards off with no fl26guards line in the file (07.10., the modpack world)
    retired, gone, instead = retired_modules(), [], {}
    have = set(want) | {module_of(l)[0].replace("/", "\\").rpartition("\\")[2]
                        for l in lines if module_of(l)[0] and module_of(l)[1]}
    for i, l in enumerate(lines):
        m, live = module_of(l)
        base = m.replace("/", "\\").rpartition("\\")[2] if m else None
        if live and base in retired and retired[base] in have:
            lines[i] = ";" + l.strip()
            gone.append(m)
            instead[m] = retired[base]
        elif live and m == base and stale_line(base, order, have):
            # B80 (Yanis, 16.10.): an old caps set's own name (fl26caps.<set>.lua, patchset.py) and
            # an older slots count (fl26slots128 beside fl26slots250) stayed on from a hand install;
            # each refused the bytes the shipped one had patched, and the diagnostics blamed the exe
            lines[i] = ";" + l.strip()
            gone.append(m)
            instead[m] = stale_line(base, order, have)
    fixed, plain = [], {module_of(l)[0] for l in lines}
    for i, l in enumerate(lines):
        m, live = module_of(l)
        if not m or "\\" not in m.replace("/", "\\"):
            continue
        folder, _, base = m.replace("/", "\\").rpartition("\\")
        if base in order and folder.split("\\")[-1].startswith("before-builder"):
            # the module's own line already there: the old copy's line is only switched off
            lines[i] = ('' if live and base not in plain else ';') + 'lua.module = "%s.lua"' % base
            plain.add(base)
            fixed.append(base)
    where = {}
    for i, l in enumerate(lines):
        m, live = module_of(l)
        if m and (m not in where or live):
            where[m] = (i, live)
    done = []
    for m in [x for x in order if x in want]:
        if m in where and where[m][1]:
            continue
        if m in where:
            lines[where[m][0]] = 'lua.module = "%s.lua"' % m
        else:
            k = order.index(m)
            before = [where[x][0] for x in order[:k] if x in where and where[x][1]]
            after = [where[x][0] for x in order[k + 1:] if x in where and where[x][1]]
            if before:
                at = max(before) + 1
            elif after:
                at = min(after)
            else:
                mods = [i for i, l in enumerate(lines) if module_of(l)[0]]
                at = (mods[0] if mods else len(lines))
            lines.insert(at, 'lua.module = "%s.lua"' % m)
            where = {x: ((i + 1 if i >= at else i), lv) for x, (i, lv) in where.items()}
        where[m] = (lines.index('lua.module = "%s.lua"' % m), True)
        done.append(m)
    # ours in `order`'s order: fl26caps first, the others check the bytes it moves (Yanis, 09.10.:
    # after fl26swiss, MISMATCH at 0x14154358f, caps aborted), and each one after the modules whose
    # bytes it expects (B80, 16.10.: slot7 before slots250, deeprank before rank, joindll after
    # swiss -- an alphabetical hand install). Our lines trade places; every other line stays.
    seen, ours_at = set(), []
    for i, l in enumerate(lines):
        m, lv = module_of(l)
        if lv and m in order:
            if m in seen:      # the same module twice: the second refuses what the first patched
                lines[i] = ";" + l.strip()
                gone.append(m)
                instead[m] = "its first line"
                continue
            seen.add(m)
            ours_at.append(i)
    now = [lines[i] for i in ours_at]
    want_order = sorted(now, key=lambda l: order.index(module_of(l)[0]))
    if want_order != now:
        for i, l in zip(ours_at, want_order):
            lines[i] = l
        done.append("ordered")
        log("sider.ini: the modules of Mod Studio are in their load order again (%s first)" % order[0])
    if group_ours(lines):
        done.append("grouped")
        log("sider.ini: the modules of Mod Studio are together now, in one block of their own")
    if cine_place(lines):
        done.append("ordered")
        log("sider.ini: %s.lua loads before common\\cinematics.lua (the finals' cinematics)" % CINE_MODULE)
    ext = [i for i, l in enumerate(lines) if l.strip().lstrip(";#").strip().startswith("luajit.ext.enabled")]
    if not ext or lines[ext[0]].replace(" ", "") != "luajit.ext.enabled=1":
        if ext:
            lines[ext[0]] = "luajit.ext.enabled = 1"
        else:
            on = [i for i, l in enumerate(lines) if l.replace(" ", "").startswith("lua.enabled=")]
            lines.insert(on[0] + 1 if on else len(lines), "luajit.ext.enabled = 1")
        done.append("luajit.ext.enabled")
    if gone:
        log("sider.ini: switched off %s -- %s has them now" % (", ".join(gone), ", ".join(
            sorted(set(instead.values())))))
    if fixed:
        log("sider.ini: %d module(s) were loaded from a before-builder folder, now from modules: %s"
            % (len(fixed), ", ".join(fixed)))
        done += [m for m in fixed if m not in done]
    if done or gone:
        keep_before(ini, "Mod Studio's modules switched on", os.path.dirname(ini))
        open(ini, "w", encoding="utf-8", newline="\r\n").write("\n".join(lines) + "\n")
        on = [m for m in done if m not in ("ordered", "grouped")]
        if on:
            log("sider.ini: switched on %s" % ", ".join(on))
    return done + gone


def stale_world_modules(game, names, world, log=print):
    """switch off (;) the live lua.module lines of `names`: modules another world brought
    (fl26regions, fl26regnames) that the world `world` being switched on has none of -- they patch
    the exe with the other world's competition and country names. Its own Switch on puts them back
    on. Returns the modules switched off."""
    if not names:
        return []
    ini, lines = ini_lines(game)
    gone = []
    for i, l in enumerate(lines):
        m, live = module_of(l)
        base = m.replace("/", "\\").rpartition("\\")[2] if m else None
        if live and base in names:
            lines[i] = ";" + l.strip()
            gone.append(base)
    if gone:
        keep_before(ini, "Switch on %s: another world's modules switched off" % world, os.path.dirname(ini))
        open(ini, "w", encoding="utf-8", newline="\r\n").write("\n".join(lines) + "\n")
        log("sider.ini: switched off %s -- %s brings none, they were another world's"
            % (", ".join(sorted(set(gone))), world))
    return gone


DLL_REF = re.compile(r'"([A-Za-z0-9_]+\.dll)"')    # how our Lua names its DLL: "fl26swiss.dll"
AV_WINERRORS = (225, 226)                 # ERROR_VIRUS_INFECTED, ERROR_VIRUS_DELETED


def dll_names(lua_path):
    """the DLLs a module's Lua loads from the modules folder (the quoted names in its text)"""
    try:
        with open(lua_path, encoding="utf-8", errors="replace") as f:
            return sorted(set(DLL_REF.findall(f.read())))
    except OSError:
        return []


def check_dlls(dst, names, src=None):
    """the DLLs of the modules folder `dst` that are not there as they should be, as
    [(dll, why)]: why is "missing", "blocked" (Windows refuses to open it -- an antivirus holds
    or quarantines it) or "changed" (empty, or not the bytes of src's copy when `src`, the pack's
    modules folder, has one).

    B15 (bikolunar42, 13.10.): an antivirus took fl26swiss.dll, fl26join.dll ... out of
    SiderAddons\\modules right after Install modules; the .lua files stayed, sider.log said
    LoadLibraryA failed (error 126), and Mod Studio said nothing."""
    import hashlib
    out = []
    for f in names:
        p = os.path.join(dst, f)
        if not os.path.isfile(p):
            out.append((f, "missing"))
            continue
        try:
            with open(p, "rb") as h:
                data = h.read()
        except OSError:
            out.append((f, "blocked"))
            continue
        ref = os.path.join(src, f) if src else None
        if not data:
            out.append((f, "changed"))
        elif ref and os.path.isfile(ref):
            try:
                with open(ref, "rb") as h:
                    want = h.read()
            except OSError:
                continue
            if len(want) != len(data) or hashlib.sha256(want).digest() != hashlib.sha256(data).digest():
                out.append((f, "changed"))
    return out


def dll_message(problems, dst):
    """what check_dlls found, in plain words: which files, that an antivirus probably took them,
    and what to do"""
    gone = [f for f, why in problems if why != "changed"]
    changed = [f for f, why in problems if why == "changed"]
    text = []
    if gone:
        one = len(gone) == 1
        text.append("%s %s missing from %s (or Windows will not open %s) right after the install. An antivirus "
                    "(Windows Security, Avast ...) has probably removed or quarantined %s. Without %s the game "
                    "starts, but the parts of the new leagues %s run are silently missing (European draws, "
                    "new players, cups)." % (", ".join(gone), "is" if one else "are", dst,
                                             "it" if one else "them", "it" if one else "them",
                                             "it" if one else "them", "it" if one else "they"))
    if changed:
        text.append("%s in %s %s not the file Mod Studio installed (empty or different): an antivirus may have "
                    "changed %s." % (", ".join(changed), dst, "is" if len(changed) == 1 else "are",
                                     "it" if len(changed) == 1 else "them"))
    text.append("Add the SiderAddons folder (%s) as an exclusion in your antivirus (Windows Security: Virus & "
                "threat protection > Manage settings > Exclusions > Add or remove exclusions > Add an exclusion "
                "> Folder), then press Install the modules again (Home > Install now, or Build and edit your "
                "world > Build > Step by step > 0. Install the modules)." % os.path.dirname(os.path.normpath(dst)))
    return " ".join(text)


def shipped_files(src):
    """the files of the pack's modules folder to install. A module a bundle replaced is left out:
    an update unpacked over an older Mod Studio (the updater, or a zip into the same folder) keeps
    the old pack's single files, and each install copied them in only to move them out again --
    Home said "2 modules missing" for ever (B37, a tester's 0.2.4 beta, 15.10.)

    A game's own copy (<name>.fl27.<ext>, shipped_source) is not a file of its own: it goes in
    under the plain name."""
    gone = retired_modules()
    return [f for f in sorted(os.listdir(src))
            if os.path.isfile(os.path.join(src, f)) and GAME_COPY not in f
            and not (f.endswith(".lua") and f[:-4] in gone)]


# FL 2027 gets the caps set of its limits (teams 8000, regulations 2000, players 180017 since
# limits-headroom) and the modules that go with it; FL26 keeps 0.3.0's. The pack carries both:
# fl26caps.lua and fl26caps.fl27.lua, fl26regs600.lua and fl26regs600.fl27.lua (2000 records,
# sider/fl26regs2000.fl27.lua: checks.recount_rows reads its Set line), and the folder's
# exe picks which one goes in as fl26caps.lua / fl26regs600.lua
GAME_COPY = ".fl27."


def is_fl27(game):
    """game is an FL 2027 folder (its exe is FL_2027.exe)"""
    return os.path.basename(flpaths.game_exe(game)).lower() == "fl_2027.exe"


def game_name(game):
    """"fl27" for an FL 2027 folder, else "fl26": the game a Build in `game` is for (worldgame.py)"""
    return "fl27" if game and is_fl27(game) else "fl26"


def shipped_source(src, f, game):
    """the pack's file to install as `f` in game: its FL 2027 copy in an FL_2027.exe folder when
    the pack has one, else f itself"""
    if is_fl27(game):
        stem, dot, ext = f.rpartition(".")
        v = os.path.join(src, stem + GAME_COPY + ext)
        if dot and os.path.isfile(v):
            return v
    return os.path.join(src, f)


def install_modules(game, log=print, settle=2.0):
    """put the pack's modules in the Sider folder's modules and load them from sider.ini.

    Every file it would replace, and sider.ini, is kept first as a restore point (keep_before;
    until 0.2.4 in modules\\before-builder-<n>\\ and sider.ini.before-builder), so the install
    can be undone on Restore points.

    At the end every DLL of the pack must be in modules as it was shipped (check_dlls): an
    antivirus that takes one away a moment after the copy (B15) stops the install with a
    BuildError that names the file and says what to do. `settle`: seconds to give the
    antivirus first."""
    pack = pack_dir()
    order = open(os.path.join(pack, "modules.txt"), encoding="utf-8").read().split()
    ini, _ = ini_lines(game)
    dst = os.path.join(siderdir.find(game), "modules")
    if not os.path.isdir(dst):
        raise BuildError("no %s -- is Sider installed in this game folder?" % dst)
    src = os.path.join(pack, "modules")
    changed, same, kept = [], 0, 0
    sider = os.path.dirname(dst)
    for f in shipped_files(src):
        a, b = shipped_source(src, f, game), os.path.join(dst, f)
        if os.path.exists(b) and open(a, "rb").read() == open(b, "rb").read():
            same += 1
            continue
        changed.append(f)
    if changed:
        for f in changed:
            b = os.path.join(dst, f)
            if os.path.exists(b):
                # a restore point, not modules\before-builder-<n>\ (mato 15.10.); a module's newest
                # 3 copies and its first: the face pack is big
                keep_before(b, "Install the modules: replaced by Mod Studio's", sider, keep_n=3)
                kept += 1
            try:
                shutil.copy2(shipped_source(src, f, game), b)
            except OSError as e:
                if getattr(e, "winerror", None) in AV_WINERRORS:     # Windows: "the file contains a virus"
                    raise BuildError(dll_message([(f, "blocked")], dst))
                raise
        log("modules: %d copied, %d already there%s" % (len(changed), same,
            ("; the %d old one(s) are in Restore points" % kept) if kept else ""))
    else:
        log("modules: all %d already there" % same)
    old = [m for m in retired_modules() if os.path.exists(os.path.join(dst, m + ".lua"))]
    if old:
        # the single files a bundle replaced go out of modules; Restore points keeps them
        for m in old:
            p = os.path.join(dst, m + ".lua")
            keep_before(p, "Install the modules: %s now ships bundled" % m, sider, keep_n=3)
            os.remove(p)
        log("modules: %s now ship bundled; the single files are in Restore points" % ", ".join(old))
    # B177 (Vran 20.10.): the modules a world brings (fl26regions, fl26regnames) are not in the pack;
    # Home said they were switched off and Install now passed them by. The live world's come from
    # its folder, as its Switch on puts them; one no world in the game brings is not switched on
    per = world_modules(game)
    for m, a in sorted(per.items()):
        b = os.path.join(dst, m + ".lua")
        if os.path.exists(b) and open(a, "rb").read() == open(b, "rb").read():
            continue
        if os.path.exists(b):
            keep_before(b, "Install the modules: the world's own", sider, keep_n=5)
        shutil.copy2(a, b)
        log("modules: %s.lua of the world in the game (%s) put in" % (m, live_world(game)))
    shipped = {f[:-4] for f in shipped_files(src) if f.endswith(".lua")}
    have = {f[:-4] for f in os.listdir(dst) if f.endswith(".lua")}
    ensure_modules(game, order, [m for m in order if m in have and (m in shipped or m in per)], log)
    roots = os.path.join(pack, "livecpk")
    for r in sorted(os.listdir(roots)) if os.path.isdir(roots) else []:
        install_root(game, os.path.join(roots, r), log)
    install_playoff_display(game, log, pack)
    dlls = sorted(f for f in os.listdir(src) if f.lower().endswith(".dll"))
    if dlls:
        # B-perf 30.11.2026: the antivirus is given its moment only after a file was written -- with every
        # module already in place byte for byte (a Build again) nothing new is there to scan; the DLLs are
        # checked all the same
        if settle and changed:
            import time
            time.sleep(settle)                 # an antivirus scans a new file a moment after it is written
        bad = check_dlls(dst, dlls, src)
        if bad:
            msg = dll_message(bad, dst)
            log("modules: " + msg)
            raise BuildError(msg)
        log("modules: all %d DLLs in place" % len(dlls))
    # 27.11.2026 (LONGBOX exe test): what this game can hold is read again, now that its caps set is
    # the one just put in. Build > "0. Install the modules" left TOP_BAND as Mod Studio found it at
    # start, and the plan before Build kept saying the caps set "does not date" 920..1022 -- "Install
    # the modules, then Build again" -- until Mod Studio was started again (the Install page did this)
    use_game(game)
    return changed


def install_playoff_display(game, log=print, pack=None):
    """Generate the display-only FL27 override and put its root ahead of the world."""
    from pathlib import Path
    import lbpack
    import mkplayoffbitmap as bitmap

    ini, old = ini_lines(game)
    sider = Path(ini).parent
    root_path = r".\livecpk\%s" % bitmap.ROOT
    root_line = 'cpk.root = "%s"' % root_path
    module_line = 'lua.module = "%s.lua"' % bitmap.MODULE

    def is_ours(line):
        line = line.strip().lstrip(";#").strip()
        key, _, value = line.partition("=")
        return (module_of(line)[0] == bitmap.MODULE
                or (key.strip().lower() == "cpk.root"
                    and value.split(";", 1)[0].strip().strip('"').replace("/", "\\").lower()
                    == root_path.lower()))

    lines = [line for line in old if not is_ours(line)]
    if bitmap.supported(flpaths.game_exe(game)):
        try:
            source = Path(pack or pack_dir()) / lbpack.FL27_PLAYOFF_DIR
            files = {sider / "modules" / f: (source / f).read_bytes()
                     for f in ("fl27playoff.lua", "fl27playoff.dll")}
            asset = sider / "livecpk" / bitmap.ROOT / bitmap.PART
            stock = bitmap.stock_part(Path(game))
            generated = bitmap.make(stock)
            for line in lines:
                key, _, value = line.partition("=")
                if key.strip().lower() != "cpk.root":
                    continue
                path = re.fullmatch(r'\s*"([^"]+)"\s*(?:;.*)?', value)
                if not path:
                    raise ValueError("unrecognized LiveCPK root")
                root = sider / path[1]
                try:
                    with (root / bitmap.PART).open("rb") as item:
                        override = item.read(max(len(stock), len(generated)) + 1)
                except FileNotFoundError:
                    continue
                if override not in (stock, generated):
                    raise ValueError("conflicting promotion icon in %s" % root)
            files[asset] = generated
            for target, data in files.items():
                if target.exists():
                    if target.read_bytes() == data:
                        continue
                    keep_before(str(target), "Install the FL27 playoff indicators", str(sider))
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(data)
            first_root = next((i for i, line in enumerate(lines)
                               if line.partition("=")[0].strip().lower() == "cpk.root"), len(lines))
            lines.insert(first_root, root_line)
            lines.append(module_line)
            if lines != old:
                log("FL27 playoff arrows enabled (FL27 update 1.1 or 1.2)")
        except (OSError, ValueError, BuildError) as e:
            log("FL27 playoff arrows left off (%s)" % e)
    if lines != old:
        keep_before(ini, "Configure FL27 playoff indicators", str(sider))
        with open(ini, "w", encoding="utf-8", newline="\r\n") as f:
            f.write("\n".join(lines) + "\n")


def _same_tree(a, b):
    """True when folder b has the files of folder a, byte for byte, and no others"""
    if not os.path.isdir(b):
        return False
    fa, fb = built_files(a), built_files(b)
    if fa != fb:
        return False
    for rel in fa:
        x, y = os.path.join(a, rel), os.path.join(b, rel)
        try:
            if os.path.getsize(x) != os.path.getsize(y):
                return False
            with open(x, "rb") as f, open(y, "rb") as g:
                if f.read() != g.read():
                    return False
        except OSError:
            return False
    return True


def install_root(game, src, log=print):
    """a livecpk root of the pack (the regen portraits): copied into the Sider folder's livecpk,
    replacing an older copy, and loaded by a cpk.root line of its own. The line goes above the
    first cpk.root there is; its name has no _FL26, so switching worlds (siderroot) leaves it."""
    name = os.path.basename(src)
    dst = os.path.join(siderdir.find(game), "livecpk", name)
    if not _same_tree(src, dst):          # B-perf 30.11.2026: the same files byte for byte stay as they are
        if os.path.exists(dst):
            shutil.rmtree(dst)
        shutil.copytree(src, dst)
    n = sum(len(fs) for _, _, fs in os.walk(dst))
    ini, lines = ini_lines(game)
    want = r'cpk.root = ".\livecpk\%s"' % name
    key = lambda l: l.strip().lstrip(";#").strip().replace(" ", "").lower()
    at = [i for i, l in enumerate(lines) if key(l) == key(want)]
    if at and lines[at[0]].strip() == want:
        log("livecpk: %s (%d files), already loaded" % (name, n))
        return
    if at:
        lines[at[0]] = want
    else:
        roots = [i for i, l in enumerate(lines) if l.strip().startswith("cpk.root")]
        mods = [i for i, l in enumerate(lines) if module_of(l)[0]]
        lines.insert(roots[0] if roots else (mods[0] if mods else len(lines)), want)
    keep_before(ini, "Install the modules: livecpk\\%s loaded" % name, os.path.dirname(ini))
    open(ini, "w", encoding="utf-8", newline="\r\n").write("\n".join(lines) + "\n")
    log("livecpk: %s (%d files), sider.ini loads it" % (name, n))


# ---- on: the live world ----

def world_cids(root):
    """the competition ids of the world at <root> (its Competition.bin, high byte included); empty
    when it brings no table of its own"""
    try:
        comp = M.load(os.path.join(root, "common", "etc", "pesdb"), "Competition.bin")
    except OSError:
        return set()
    return {M.comp_cid(comp, i) for i in range(0, len(comp) - M.COMP + 1, M.COMP)}


SWITCHED = "leaguebuilder-switched.json"   # what a Build's Switch on left (_note_switched)
SWITCHED_FOR = 600                          # seconds: only the Switch on right after the Build takes it


def _switched_key(root, game):
    """one hash of what lbstadiums.write and lbservers.write read and write at a Switch on: the Build's
    code (B244), the world's plan (its size and time: every Build writes it anew) and its stadium
    picks, sider.ini (the modules on), and every map file of the content servers' libraries"""
    import hashlib
    h = hashlib.md5()
    h.update(("%s\0%s\0" % (code_stamp(), os.path.normcase(os.path.abspath(root)))).encode("utf-8"))
    try:
        st = os.stat(os.path.join(root, "leaguebuilder-plan.json"))
        h.update(("plan %d %d\0" % (st.st_size, st.st_mtime_ns)).encode())
    except OSError:
        h.update(b"no plan\0")
    sider = siderdir.find(game)
    h.update(b"ready\0" if os.path.exists(os.path.join(root, ".modstudio")) else b"built\0")
    files = [os.path.join(root, "fl26stadiums.json"), os.path.join(sider, "sider.ini")]
    content = os.path.join(sider, "content")
    for lib in sorted(os.listdir(content)) if os.path.isdir(content) else []:
        d = os.path.join(content, lib)
        if os.path.isdir(d):
            files += [os.path.join(d, f) for f in sorted(os.listdir(d)) if f.lower().endswith(".txt")]
    for p in files:
        h.update(os.path.relpath(p, sider).encode("utf-8", "replace") + b"\0")
        try:
            with open(p, "rb") as f:
                h.update(f.read())
        except OSError:
            h.update(b"-")
        h.update(b"\0")
    return h.hexdigest()


def _note_switched(root, game):
    """the Build's Switch on (redraw) is done: the key of what it left, for the one right after it"""
    import time
    try:
        with open(os.path.join(root, SWITCHED), "w", encoding="utf-8") as f:
            json.dump({"key": _switched_key(root, game), "t": time.time()}, f)
    except OSError:
        pass


def _just_switched(root, game):
    """True when the Build's Switch on of this world was a moment ago and nothing it reads or writes
    changed since: its maps stand. The record is taken once (a later Switch on does all its work)"""
    import time
    p = os.path.join(root, SWITCHED)
    try:
        with open(p, encoding="utf-8") as f:
            rec = json.load(f)
    except (OSError, ValueError):
        return False
    try:
        os.remove(p)
    except OSError:
        return False                       # not taken away: never trusted twice
    try:
        fresh = 0 <= time.time() - float(rec.get("t")) <= SWITCHED_FOR
    except (TypeError, ValueError):
        return False
    return fresh and rec.get("key") == _switched_key(root, game)


def switch_on(world, game, log=print, redraw=False):
    root = os.path.join(siderdir.find(game), "livecpk", world)
    wf = os.path.join(root, MARK)
    if world.lower().endswith((".building", ".old")):
        # B150: a Build's unfinished work folder is no world to switch on
        raise BuildError("%s is what a Build left unfinished, not a world -- Build %s again"
                         % (root, world.rsplit(".", 1)[0]))
    if not os.path.exists(wf):
        raise BuildError("%s has no %s -- not a league builder world" % (root, MARK))
    # mato 07.11.: a world of the other game (an FL 2027 world in FL26 breaks it) is not switched on
    wrong = worldgame.mismatch(root, game)
    if wrong:
        raise BuildError(worldgame.why(world, wrong))
    wide = max(world_cids(root), default=0)
    if wide > 255 and not cid_wide(game):
        raise BuildError("%s has competition ids up to %d, and the game's caps set reads only 255 (it has no "
                         "cidwide step) -- Home > Install now, then switch it on again" % (world, wide))
    with open(wf, encoding="utf-8") as f:
        world_text = f.read()
    def contract_version(name):
        found = re.search(r"^\s*" + name + r"\s+(\d+)\s", world_text, re.M)
        return int(found[1]) if found else 0

    cq, car = contract_version("concacaf"), contract_version("caribbean")
    central, lc = contract_version("central_probe"), contract_version("leagues_probe")
    if (car or central or lc or cq >= 2) and (not is_fl27(game) or (car == 1 and not cq)):
        raise BuildError("This CONCACAF world requires FL27 and matching competition contracts")
    if cq or car or central or lc:
        import mkconcacaf
        modules = os.path.join(siderdir.find(game), "modules")
        try:
            mkconcacaf.check_runtime(os.path.join(modules, "fl26swiss.dll"), os.path.join(modules, "fl26swiss.lua"),
                                     caribbean=bool(car), leagues=lc >= 2, caribbean_access=car >= 3,
                                     central_access=central >= 4, champions_access=cq >= 3)
        except (OSError, ValueError, struct.error) as e:
            raise BuildError("CONCACAF activation refused: install the matching native modules first: %s" % e) from e
    import siderroot
    siderroot.INI = os.path.join(siderdir.find(game), "sider.ini")
    if not os.path.exists(siderroot.INI):
        raise BuildError("no %s -- is Sider installed in this game folder?" % siderroot.INI)
    args = [world, "--require-livecpk"] if cq or car or central or lc else [world]
    log(call(siderroot, args).strip())
    dst = os.path.join(siderdir.find(game), "modules", MARK)
    keep_before(dst, "Switch on %s: the world file" % world, siderdir.find(game))    # was fl26world.txt.prev
    shutil.copy2(wf, dst)
    log("world file -> %s" % dst)
    # B-perf 30.11.2026: Build and install switched the world on twice -- the Build's own (redraw, it draws
    # the kits) and the window's right after it, which read the 286 MB plan again to write the same maps.
    # The second one, when nothing it reads changed since the first (SWITCHED), leaves them as they are
    noted = False
    if not redraw and _just_switched(root, game):
        log("kits, scoreboards and home stadiums: as the Build wrote them a moment ago (nothing changed since)")
    else:
        built = written_plan(os.path.join(root, "leaguebuilder-plan.json")) if redraw else None
        try:                                               # Edit club > Home stadium (Stadium Server)
            if built is None:
                with open(os.path.join(root, "leaguebuilder-plan.json"), encoding="utf-8") as f:
                    built = bigjson.load(f)
        except (OSError, ValueError):
            built = None
        if built is not None:
            import lbstadiums, lbservers
            lbstadiums.write(built, siderdir.find(game), log, lbstadiums.load_edits(root))
            lbservers.write(built, siderdir.find(game), log, root, redraw=redraw)
            menu_kits_drawn(built, root, game, log)
            noted = redraw
    mods = os.path.join(root, "modules")
    regnames_for_exe(root, game, log)
    regioncats_for_exe(root, game, log)
    mp_for_world(root, game, log)
    crest_for_world(root, game, log)
    for f in sorted(os.listdir(mods)) if os.path.isdir(mods) else []:
        dst = os.path.join(siderdir.find(game), "modules", f)
        if os.path.exists(dst) and open(dst, "rb").read() != open(os.path.join(mods, f), "rb").read():
            keep_before(dst, "Switch on %s: its own module" % world, siderdir.find(game), keep_n=5)
        shutil.copy2(os.path.join(mods, f), dst)
        log("%s -> %s" % (f, dst))
    import lbpack
    if os.path.isdir(mods):
        ensure_modules(game, lbpack.ORDER, [f[:-4] for f in os.listdir(mods) if f.endswith(".lua")], log)
    # B177: another world's fl26regions / fl26regnames name that world's competitions and countries
    stale_world_modules(game, set(lbpack.PER_WORLD) - set(world_modules(game, world)), world, log)
    commonlib_leagues(game, world, wf, log)
    import lbtrophies                    # Game content > Trophies: FL26's Entrance.lua shows them
    lbtrophies.switch_on(siderdir.find(game), world, root, log, keep_before)
    install_playoff_display(game, log)
    missing = modules_missing(game)
    if missing:
        log("NOTE: sider.ini does not load %s -- those parts of the world will not work"
            % ", ".join(missing))
    if noted:
        _note_switched(root, game)       # what this Switch on left, all of it done


COMMONLIB_TAG = "-- FL26 world"


def commonlib_leagues(game, world, wf, log=print):
    """the world's leagues into lib\\CommonLib.lua's playable league list. Scoreboard, menu and
    ball servers pick a Kick Off match's competition only when both clubs are of one league on
    that list, and it knows the game's leagues alone: a Kick Off between two clubs of a new league
    got the exhibition scoreboard and menu (in game, 07.10.). One line of ours, replaced on every
    Switch on; nothing else in the file is touched."""
    path = os.path.join(siderdir.find(game), "modules", "lib", "CommonLib.lua")
    if not os.path.exists(path):
        return
    try:
        cids = sorted({int(L["cid"]) for L in fl26world.read_world(wf)[1] if L.get("cid")})
    except Exception as e:                       # an old world file: leave the list as it is
        log("CommonLib: world file not read (%s), playable list left as it is" % e)
        return
    text = open(path, encoding="utf-8", errors="replace", newline="").read()
    m = re.search(r"local\s+playable_league_comp_ids\s*=\s*\{(.*?)\n(\s*)\}", text, re.S)
    if not m:
        log("CommonLib: no playable_league_comp_ids list found, left as it is")
        return
    nl = "\r\n" if "\r\n" in text else "\n"
    body = [l for l in m.group(1).split("\n") if COMMONLIB_TAG not in l]
    if cids:
        body.append("                             %s, %s %s (Mod Studio, Switch on)%s"
                    % (", ".join(map(str, cids)), COMMONLIB_TAG, world, "\r" if nl == "\r\n" else ""))
    new = text[:m.start(1)] + "\n".join(body) + text[m.end(1):]
    if new != text:
        keep_before(path, "Switch on %s: its leagues in the Kick Off list" % world, siderdir.find(game))
        open(path, "w", encoding="utf-8", newline="").write(new)
    log("CommonLib: %d league(s) of %s in the Kick Off league list" % (len(cids), world))


def modules_missing(game):
    ini = open(os.path.join(siderdir.find(game), "sider.ini"), encoding="utf-8-sig", errors="replace").read()
    # a line may carry a comment after the value, no quotes, or a folder (GitHub #65: every
    # module reported missing while sider.log showed them all loaded)
    live = set()
    for l in ini.splitlines():
        m = re.match(r'\s*lua\.module\s*=\s*"([^"]*)"|\s*lua\.module\s*=\s*([^\s;#]+)', l)
        if m:
            live.add(os.path.basename((m.group(1) or m.group(2)).replace("\\", "/")).lower())
    return [m for m in READERS if m + ".lua" not in live]


# ---- check: did the modules take the world file? ----

# what our modules wrote (fl26caps: [i/n] 0x.. old -> new) and where one found other bytes (MISMATCH)
_WROTE = re.compile(r"^\[[\w.-]+\.lua\] [\w ]+: \[\d+/\d+\] 0x([0-9a-fA-F]+) [0-9a-fA-F]+ -> ([0-9a-fA-F]+)")
_MISMATCH = re.compile(r"^\[([\w.-]+\.lua)\] [\w ]+: MISMATCH at 0x([0-9a-fA-F]+): found \S+, expected ([0-9a-fA-F]+)")


_CAPS_SET = re.compile(r"^\[fl26caps\.lua\] fl26caps: set '[^']*', (\d+) patches, verifying")
_CAPS_ROW = re.compile(r'^\s*\{va=0x([0-9a-fA-F]+), old="[0-9a-fA-F]*", new="([0-9a-fA-F]+)"', re.M)


def caps_writes(mdir, n):
    """[(address, length)] of the sites the fl26caps.lua in <mdir> writes, when it holds the n patches
    the log names (else []). Since 25.11.2026 (Football4Life's log cut) it logs its first site,
    every 256th and its last, not each one, so the sites it wrote come from its own patch list."""
    try:
        text = open(os.path.join(mdir, "fl26caps.lua"), encoding="utf-8", errors="replace").read()
    except OSError:
        return []
    rows = [(int(a, 16), len(b) // 2) for a, b in _CAPS_ROW.findall(text)]
    return rows if len(rows) == n else []


def refused_in_exe(lines, mods, mdir=None):
    """of the modules that refused (ABORTED), the ones whose every MISMATCH is at bytes no module of
    ours wrote in that game: FL_2026.exe itself is changed there -- another mod's fix at that spot,
    which Install now cannot mend (B145, Schmiddi 18.10.: fl26nullguard9 next to a crash fix's jump).
    mdir: the game's modules folder; a fl26caps that took the exe wrote every site of its set there."""
    wrote, missed = [], {}
    caps_n, caps_refused = None, False
    for l in lines:
        m = _CAPS_SET.match(l)
        if m:
            caps_n = int(m.group(1))
        if l.startswith("[fl26caps.lua]") and re.search(r"\bABORTED\b", l):
            caps_refused = True
        m = _WROTE.match(l)
        if m:
            wrote.append((int(m.group(1), 16), len(m.group(2)) // 2))
        m = _MISMATCH.match(l)
        if m:
            missed.setdefault(m.group(1), []).append((int(m.group(2), 16), len(m.group(3)) // 2))
    if mdir and caps_n and not caps_refused:
        wrote += caps_writes(mdir, caps_n)
    return [mod for mod in mods if missed.get(mod) and not any(
        a < b + bn and b < a + an for a, an in missed[mod] for b, bn in wrote)]


def modules_not_shipped(game):
    """[(file sider.ini loads it as, what is wrong)] of our modules in the game that are not this
    Mod Studio's own bytes: a switched-on lua.module line of a module of the pack that loads
    another file (a subfolder of another package's) and a .lua or .dll of the pack in
    SiderAddons\\modules that differs from the pack's copy (its FL 2027 copy in an FL_2027.exe
    folder). [] without a pack or a Sider folder.

    msterenergy_ (ticket 24.11.2026, GigaPack 1.0 + another package): a package of others shipped
    fl26swiss and friends changed by an unmerged pull request, the career crashed after two matches
    and the check after a start said the world works as built"""
    try:
        src = os.path.join(pack_dir(), "modules")
        mdir = os.path.join(siderdir.find(game), "modules")
        _ini, lines = ini_lines(game)
    except (BuildError, OSError):
        return []
    if not os.path.isdir(src) or not os.path.isdir(mdir):
        return []

    def same(a, b):
        try:
            if os.path.getsize(a) != os.path.getsize(b):
                return False
            with open(a, "rb") as x, open(b, "rb") as y:
                return x.read() == y.read()
        except OSError:
            return False
    files = shipped_files(src)
    ours = {f[:-4].lower() for f in files if f.lower().endswith(".lua")}
    out, seen = [], set()
    for l in lines:
        m, on = module_of(l)
        if not m or not on:
            continue
        rel = m.replace("/", "\\")
        stem = rel.rpartition("\\")[2]
        if stem in ours and rel != stem and stem not in seen:
            seen.add(stem)
            out.append((rel + ".lua", "loaded from another folder"))
    for f in files:
        b = os.path.join(mdir, f)
        if f[:-4].lower() in seen or not os.path.isfile(b):
            continue
        if not same(shipped_source(src, f, game), b):
            out.append((f, "not the bytes Mod Studio installs"))
    return out


def check(game, log=print):
    path = os.path.join(siderdir.find(game), "sider.log")
    wf = os.path.join(siderdir.find(game), "modules", MARK)
    want = len(fl26world.read_world(wf)[1]) if os.path.exists(wf) else None
    if not os.path.exists(path):
        raise BuildError("no %s yet -- start the game once with the world switched on" % path)
    if os.path.exists(wf) and os.path.getmtime(path) < os.path.getmtime(wf):
        # the log is of a game started before the world was switched on (GitHub #94: every
        # module "not loaded" right after Build)
        log("  sider.log is older than the world switched on -- start the game to the main menu, then check again")
        return False
    text = open(path, encoding="utf-8", errors="replace").read().splitlines()
    ok = True
    # a module that refused the game's exe (GitHub #62: fl26caps ABORTED on another exe while the
    # rest added the leagues, and the check said all was well)
    # -- unless fl26caps took the exe: then the others refused bytes another line of ours had
    # patched first, an old module or one twice or out of order (B80), and Install now mends it
    caps = [l for l in text if l.startswith("[fl26caps.lua]")]
    caps_took = bool(caps) and not any(re.search(r"\bABORTED\b", l) for l in caps)
    aborted = [m.group(1) + ".lua" for m in (re.match(r"^\[([\w.-]+)\.lua\] .*\bABORTED\b", l) for l in text) if m]
    in_exe = refused_in_exe(text, aborted, os.path.join(siderdir.find(game), "modules")) if caps_took else []
    for l in text:
        m = re.match(r"^\[([\w.-]+)\.lua\] .*\bABORTED\b", l)
        if m and m.group(1) + ".lua" in in_exe:
            # the rest is in; only that fix is off where the exe has another mod's change (B145)
            # (the game's own exe name: FL27's is FL_2027.exe, 21.11.)
            log("  %-14s found %s already changed at its spot by another mod, that fix is off: %s"
                % (m.group(1), "FL_2027.exe" if is_fl27(game) else "FL_2026.exe", l.split("] ", 1)[-1].strip()))
        elif m:
            log("  %-14s %s: %s" % (m.group(1), "refused bytes another module had changed" if caps_took
                                    else "refused the game's exe", l.split("] ", 1)[-1].strip()))
            ok = False
    if caps_took and not ok:
        log("  fl26caps took the exe: sider.ini loads an old module of ours, one twice, or ours out of "
            "order -- Install now puts the lines right")
    # a DLL an antivirus took away (B15): the Lua loads, LoadLibraryA fails with error 126
    mdir = os.path.join(siderdir.find(game), "modules")
    names = sorted({d for m in READERS + ["fl26regen", "fl26edit", "fl26walk", "fl26compcache",
                                         "fl26squadlist", "fl26confgroups"]
                    for d in dll_names(os.path.join(mdir, m + ".lua"))})
    bad_dlls = check_dlls(mdir, names)
    if bad_dlls:
        log("  " + dll_message(bad_dlls, mdir))
        ok = False
    for m in READERS:
        mine = [l for l in text if l.startswith("[%s.lua]" % m)]
        took = [l for l in mine if "world file --" in l]
        # the line with the league count: fl26swiss writes its qualifying rounds' line first
        # (Discord, Risto: "6 qualifying round(s) ... <- the file has 39")
        took = [l for l in took if re.search(r"world file -- \d+ leagues?\b", l)] or took
        bad = [l for l in mine if any(w in l for w in ("aborting", "nothing written", "FAILED", "left alone"))]
        if not mine:
            log("  %-14s not loaded" % m)
            ok = False
        elif not took:
            log("  %-14s did NOT read the world file" % m)
            ok = False
        else:
            n = took[0].split("world file --", 1)[1].split()[0]
            same = want is None or n == str(want)
            log("  %-14s %s%s" % (m, took[0].split("world file --", 1)[1].strip(),
                                  "" if same else "   <- the file has %s" % want))
            ok = ok and same
        for l in bad:
            log("      " + l.split("] ", 1)[-1])
    other = modules_not_shipped(game)
    for f, why in other:
        log("  %-14s %s" % (f, why))
    if other:
        log("  a module of ours that is not this Mod Studio's: another package changed it, or it is an "
            "older version. Home > Install now puts Mod Studio's own back (a package that needs its own "
            "copy may stop working then: ask its author)")
        ok = False
    log("the world works as built" if ok else "something is wrong -- see the lines above")
    return ok


def main():
    a = sys.argv[1:]
    get = lambda k: a[a.index(k) + 1] if k in a else None
    if not a or a[0] not in ("plan", "build", "on", "check"):
        print(__doc__)
        return 1
    game = get("--game") or GAME
    use_game(game)
    try:
        if a[0] == "check":
            return 0 if check(game) else 2
        if a[0] == "on":
            switch_on(a[1], game)
            return 0
        base = base_dir(get("--base"))
        recipe = load_recipe(a[1])
        prev = None
        import idledger      # the id ledger of the world's last shared version, when it has one
        try:
            sd = siderdir.find(game)
        except Exception:
            sd = None
        try:
            notes = []
            lpath, led = idledger.find(recipe, a[1], os.path.join(sd, "livecpk") if sd else None, notes)
            idledger.keep_found(lpath, led, os.path.join(sd, "livecpk") if sd else None, notes)
            for t in notes:
                print(t)
        except idledger.LedgerError as e:
            raise BuildError(str(e))
        if led is not None:
            prev = led["plan"]
            print("ids: pinned to the id ledger of %s (%s)" % (led.get("version"), lpath))
        else:
            try:   # the world's last Build: its leagues keep their ids (prev_pins)
                with open(os.path.join(siderdir.find(game), "livecpk", recipe.get("world", ""),
                                       "leaguebuilder-plan.json"), encoding="utf-8") as f:
                    prev = bigjson.load(f)
            except (OSError, ValueError, AttributeError, TypeError):
                pass
        pl = plan(idledger.pinned_recipe(idledger.absolute_ledger(recipe, a[1]), led) if led is not None else recipe,
                  base, prev)
        if led is not None:
            pl["id_ledger"] = lpath
        print(describe(pl))
        if a[0] == "build":
            build(pl, base, game, "--replace" in a)
        return 0
    except BuildError as e:
        print("error: %s" % e)
        return 2


if __name__ == "__main__":
    sys.exit(main())
