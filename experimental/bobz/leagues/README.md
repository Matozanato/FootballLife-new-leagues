# The MegaPack CONMEBOL leagues: the world as played, and its sources

The two other BobZ pull requests carry code only: the competition engine (#190) and the LoadingFix (#195).
This folder carries the **leagues themselves**, so they can be added to Mod Studio and the GigaPack: every
league of the MegaPack CONMEBOL world with its clubs, the world file the game runs on, and the generators
and data each country was built from.

Nothing here changes Mod Studio. It is data and source to read, compare and port.

## Why send it when `tools/<country>/` already exists

`main` already builds Argentina and eight other CONMEBOL countries through `country_rules`. Our world was
built separately, on our forks of the modules, and it is not the same set of leagues:

- **Brazil is not in `main` at all.** Here it is 100 leagues and 681 clubs: Séries A to D, the state
  championships and their lower divisions, the state cups, the regional cups and the Copa do Brasil routes.
- The other nine countries differ from the `main` rules in divisions, formats, club lists and ids. We did
  not write a league-by-league diff against `tools/<country>/data/*.json`; `world/leagues.csv` and
  `world/clubs.csv` are the lists to diff against.

## What is in the world

Counted from `world/leagues.csv` and `world/clubs.csv` (the `league` lines of the world file and the entries
of the database installed with it):

| Country | Leagues | Clubs |
|---|---|---|
| Brazil | 100 | 681 |
| Peru | 58 | 671 |
| Argentina | 22 | 384 |
| Colombia | 11 | 213 |
| Uruguay | 7 | 154 |
| Bolivia | 6 | 107 |
| Ecuador | 4 | 96 |
| Chile | 4 | 72 |
| Paraguay | 5 | 71 |
| Venezuela | 2 | 31 |
| **CONMEBOL** | **219** | **2,480** |
| Whole world, all confederations | 511 | 6,630 |

A `league` line is one table. Zones, phases, play-offs and cups are not `league` lines, so they are not in
these counts: they are the `lphase`, `xline`, `jline`, `ccup`, `poff`, `split` and `br*` lines of the world
file. `world/conmebol_v2_competitions.csv` lists the 201 competitions the second CONMEBOL round added, by
country, with the competition id, the tier and the number of clubs (in Portuguese, `;` separated).

## Files

| Path | What it is |
|---|---|
| `world/fl26world.txt` | The world file of the installed MegaPack, as the modules read it. The `newfaces`, `newfaces3d` and `realface` lines (player faces, 1,527 lines) were taken out; nothing else was changed |
| `world/leagues.csv` | One row per league: regulation id, competition id, competition code, region, country, confederation, tier, clubs in the world file, clubs entered in the database, promoted, relegated, legs, name |
| `world/clubs.csv` | One row per club of each league: competition id, league, order, team id, team name (10,473 rows) |
| `world/export.py` | Writes the two CSVs from a world file and its `pesdb` folder with `tools/pesdb.py` |
| `world/conmebol_v2_competitions.csv` | The 201 competitions added in the second CONMEBOL round |
| `sources/brasil` | Brazil: regulations, the Copa do Brasil 2027 routes, the Copa Verde draw, the Paulista choices, tie-breaks, and their tests |
| `sources/bezinha` | São Paulo's fifth tier: the 24 clubs and their squads from the FPF match sheets |
| `sources/conmebol` | Argentina, Colombia, Venezuela and the continental cups: first round |
| `sources/piramides` | Bolivia, Chile, Ecuador, Paraguay, Peru, Uruguay: first round |
| `sources/ordem2` | The second round, all ten countries: lower divisions, regional and departmental leagues, cups, the season change between divisions, squads by source |

`sources` is 628 files: Python generators, the JSON of each edition (clubs, fixtures, results, sources),
the C headers the generators write for the modules, C and Python tests, and each round's status report.
Each folder's `STATUS.md` or `README.md` says what was built and what was checked. They are in Portuguese.

## How to use it with Mod Studio

1. **Pick the leagues.** `world/leagues.csv` is the list; filter by `country` (144 Argentina, 145 Bolivia,
   146 Brazil, 147 Chile, 148 Colombia, 149 Ecuador, 150 Paraguay, 151 Peru, 152 Uruguay, 153 Venezuela).
2. **Take the clubs by name.** `world/clubs.csv` gives each league's clubs in entry order. The team ids are
   those of the MegaPack database. They are not the ids of the NewLife Database or of the GigaPack, so match
   by name; `sources/conmebol/argentina_gigapack_ids.json` is such a match for Argentina.
3. **Take the format from the source.** For a league of plain promotion and relegation the CSV row is enough
   for a recipe (`tier`, `clubs`, `promote`, `demote`, `legs`). For anything with zones, phases or a cup, the
   country's JSON in `sources` has the edition (groups, fixtures, dates) and the `.py` next to it has the rule.
4. **Write it as a country rule.** In Mod Studio a country is `tools/<country>/__init__.py` with its data in
   `tools/<country>/data/`, run by `"country_rules"`. Our generators do the same job for our forks: they
   write headers and world-file lines. Porting a country means moving its data into that layout and
   expressing its rules with the engines `main` has.

## What does not carry over as it is

- **The world file will not run on stock modules.** It is written for our forks of `fl26swiss` and
  `fl26join` and for `fl26brasil`. Stock modules skip the kinds they do not know (`brpick*`, `brseriedgroup`,
  `brdivision`, `fieldblock`, `cupdays`, `poff`, `ghome`, `rgroup`, `ftier`, `gset`, `gborder`, `lpoculta`,
  `lpordem`, `lpmenu`, `fdiv`, `cupdraw`, `ftitulo`, `cwc32`), and the `xline` and `jline` lines call exports
  that only our DLLs have. The engine behind them is in pull request #190.
- **The CSVs are the database's league and club content**, not the BINs themselves (`Team.bin`,
  `Competition*.bin`, players).
- **Logos, kits and the database are not in this repository.** As with #171 and #178, the files too big or
  not fit for the repository are shared as zips on the Mod Studio Discord: the competition logos and club
  crests, the kits, and the rest a build needs. The crests and logos that sat in the source folders were
  left out of `sources` for the same reason.
- **Ids.** Competition and regulation ids above 1023 need the capacity work of #190.

## Checked, and not checked

- `world/export.py` ran on the installed world: 511 leagues, 10,473 entries, every entry with a team row.
- In 35 leagues the world file's `clubs=` differs from the number of entries in the database. Both numbers
  are in `leagues.csv` (`clubs_world`, `clubs_db`); we did not go through them one by one.
- The sources were copied from the working tree, not run again from this folder. Three local paths were
  replaced with placeholders.
- Nothing here was built by stock Mod Studio 0.5.x or played on a stock installation.
- The world was played on the MegaPack: FL 2027 (`FL_2027.exe` sha256 `b95b7543…`), Sider 7.4.1.

## Credit

FL Mod Studio, the world builder and the modules are MatoZanato's and the Mod Studio team's. The country
rules in `main` are nissindiaz's.
