# The NewLife release format

## Expanded catalog (format 2)

NewLife 1.7 requires **Mod Studio 0.5.0** and **Football Life 2027 1.2**
(`version.ini` reports `27.1.2`) or later in the FL27 series. FL27 1.2 is the
reference database. Studio continues to read existing format 1 releases,
including their FL26 mappings.

A format 2 part is a ZIP container named `NewLife-<version>-<part>.newlife`,
with `clubs.csv`, `players.csv`, and `newlife-v2.json` at the root. For
unpacked format 2 input the same manifest basename is required.

```json
{
  "format": 2,
  "min_reader": "0.4.1",
  "min_game": "27.1.2",
  "blocks": {"players": [400000, 999999], "teams": [98304, 199999]}
}
```

All parts must agree on version and compatibility. Release rows use their
full catalog key. The former high boundary remains valid, and IDs up to
199999 may be allocated by the private registry. Native club claims use the
game ID namespace. When a previously native historical ID has lost its
original native identity, list it in that part's optional
`legacy_club_ids` array and keep the CSV row under the same ID with
`in_game=0`. An alias in `game_id` describes the current native claim. A displaced club's `900000 + game_id` lookup key exists
only inside Studio and recipes. It is never issued by the registry or
written in a club CSV.

Distribute native `.newlife` parts with an explicit Studio upgrade notice.
Older readers may ignore minimum-version fields, so format 2 uses both a
distinct file extension and a distinct manifest basename. Keep parts intact
and do not wrap their extracted files in legacy packages. Recipe exports
containing format 2 clubs also require 0.4.1 or newer. The outer release
archive can contain the original `.newlife` parts for transport.

Only selected clubs become world entries. `newlife_ids` keeps a stable map
from full catalog key to allocated runtime ID. On rebuild, a historical
swapped club without a pin recovers its ID from the previous plan's matching
catalog slot. Existing explicit world pins take priority. Runtime allocation,
club limits, kit masks, and game binary formats are shared with legacy releases.



This page describes a NewLife release as Mod Studio reads it: which files it opens, which
columns and keys it uses, and how the ids work. The code is `tools/modstudio/newlife.py` (the
release as leagues), `pages/newlife.py` (the page) and `leaguebuilder.newlife_tids` /
`pin_newlife` (world ids). A fork that wants to read releases, or to make its own data in the
same shape, needs only this page.

Releases are downloaded on their own. They are not in this repository. Mod Studio copies
nothing from a release except into the recipe a person builds, plus the crests and league
logos it unpacks to its cache.

## Whole or in parts

A release comes in one of two shapes:

- **Whole:** a folder (usually `newlife-<version>/`) with `players.csv`, `clubs.csv` and
  `newlife.json`.
- **Parts:** `NewLife-*.zip` files, one per continent or piece of one. Each zip has the
  same three files for its own clubs, and its `newlife.json` has `"part": {"name": ...}`. A
  person downloads the parts they want into one folder and opens that folder. The parts are
  read where they are, without unpacking.

`find()` also looks one folder deeper, because a download is often unpacked into a subfolder.
**Every part must have the same `version`.** A folder that mixes versions is refused.

A release can also carry pictures, in the folder or inside the zips:

- `crests/<club newlife_id>.png`: club crests;
- `logos/*.png`: league logos, each one named in `newlife.json` under `league_logos`.

The ones a recipe uses are unpacked to `%APPDATA%\FL26ModStudio\newlife\<version>\crests|logos\`,
and the recipe points at those files.

## `newlife.json`

| key | read by Mod Studio | meaning |
|---|---|---|
| `name` | yes | shown with the version (`NewLife Database 1.3`) |
| `version` | yes | the release version; parts must agree; written into the recipe (`newlife.version`) |
| `part` | yes | `{"name": ...}` in a part |
| `league_logos` | yes | `[{"file": "logos/x.png", "country": "<Country.bin id>", "league": "<league name>"}]` |
| `format` | no | `1` |
| `player_ids`, `team_ids` | no | the id ranges used, as `[[lo, hi], ...]` |
| `blocks` | no | the id blocks the release keeps to: `{"players": [400000, 999999], "teams": [98304, 114687]}` |
| `counts` | no | players, clubs, and how many of each the game already has |
| `files` | no | sha256 of `players.csv` and `clubs.csv` |
| `made_from` | no | where the data came from (free text) |

Mod Studio ignores keys it does not know, so a release may carry more.

## `clubs.csv`

UTF-8, with a header row:

| column | meaning |
|---|---|
| `newlife_id` | the club's id in the release. For a club the game has, this **is** the game's team id |
| `in_game` | `1` when the game already has the club, else `0` |
| `name` | the club's name |
| `country` | `Country.bin` id of the club's country |
| `league` | the league's name. `country` + `league` together make one league on the NewLife page. A club with no league is in no league list |
| `home_kit`, `away_kit` | shirt words, `"<pattern> #rrggbb #rrggbb #rrggbb"` (for example `plain #cd1018 #cd1018 #080808`), the same form as a recipe's `club_kits` |
| `game_id` | 1.5b5 on, optional. On a club with a NewLife id that is a club of the game after all, the game's team id (`98493` Avaí Futebol Clube is the game's `2452` Avaí FC). Mod Studio then takes the club as that club of the game, under the game's id: it stays in its place, *Bring the game's leagues to this season* gives it the release's squad, and no other club gets its place. The NewLife id stays the club's. It counts only when the tables in use have that club (the same club, as for `in_game`) and the world does not have the NewLife id as a new club already; a world that does keeps it as a new club. Empty or missing: the club is what `in_game` says. On a club of the game (`in_game` `1`) it is the id another game gives the same club (FL27 numbers Tampines `4115` as `69651`): tables that have that id and not the club's own make it that club of the game, under that id. On a new club (`in_game` `0`) with `game_names` it can be the id of a club of the release that has `game_names` too (FL27 has Liaoning Tieren `103240` at Meizhou Hakka's `5181`): tables that have the new club's name at that id make it the club of the game there, and the release's club of that id is a new club meanwhile, under `900000` + its id (`905181`), the key a world keeps for it |
| `game_names` | 1.6b3 on, optional. On a club of the game, the names it has in the games' tables, `\|` between them (`CD La Equidad\|Internacional de Bogotá`). With it the club stays a club of the game only when the tables in use have one of those names, or the release's, under its id; FL27 gave seven ids of FL26 to other clubs of the same country (`5181` Meizhou Hakka is Liaoning Tieren there), and the country alone took them for the release's club. Empty or missing: the club's country, or failing that its name, decides, as before |

## `players.csv`

UTF-8, with a header row, one player per row:

| column | meaning |
|---|---|
| `newlife_id` | the player's id in the release. For a player the game has, this is usually the game's player id. Other players are numbered from 400000 up (`blocks.players`); that is the release's own key -- at Build the game gets a free id below 262144, the most the game's 18-bit player id holds |
| `game_id` | the game's player id when the game has him, else empty |
| `name` | the player's name |
| `birth_date` | the birth date (not used by Build; `Age` is) |
| `club_id` | the `newlife_id` of his club. A player without one belongs to no squad |
| everything after | the 97 fields of `tools/playeredit.py` (`FIELDS`), by their names and in its CSV texts: `Registered Position`, the position ratings (`GK` ... `CF`), `Height (cm)`, `Weight (kg)`, `Age`, `Nationality`, `Stronger Foot`, the abilities, `Playing Style`, the skills and the AI styles |
| `shirt` | optional: the player's number at his club, 1-99. Build keeps each number once in the squad (whoever else wore it takes a free one); a release without the column is numbered by position. Contract and loan columns are not read: the game's tables have no place for them ([player-record.md](../../research/player-record.md)) |

For Player Skills and COM Playing Styles, format 2 applies each populated
flag. Explicit zero clears a flag and one sets it. Missing or blank flags
inherit the native or template value. This allows a complete 48-zero vector
to clear all flags. Format 1 retains the historical behavior of omitting
all skill edits when no flag is enabled.

A field left empty keeps the value of the placeholder player whose place the player takes.
Values are checked at Build, like any `players` edit in a recipe ([recipe-keys.md](recipe-keys.md)).

## What Mod Studio does with it

- **Leagues.** Clubs are grouped by `(country, league)`. A league's new clubs are those with
  `in_game` = 0. Its `in_game` clubs stay where the game has them. They can be brought into the
  league as clubs of the game (`game_clubs`). Within a country, leagues are sorted by
  strength, the mean `overall` of their best players.
- **Squads.** A club gets its best `SQUAD` = 30 players (the squad Build makes; 0.2.2 and 0.2.3 built 22 and left the rest out), with at most three goalkeepers
  (`Release.squad`).
  - Ranking uses `lbplayers.overall`, a mean of the abilities each position leans on.
  - A club the release has fewer than 18 players for (`MIN_SQUAD`) keeps placeholder
    players up to 18. They are brought to the club's level and given names made from the
    league's own players.
- **Players the game has.** A player whose `game_id` is in the person's tables, under the same
  name, moves to the club with a `join`. He keeps his face and id and takes the release's
  fields. If his old club would drop below 18 players, or an earlier league already took him,
  he stays where he is and is left out of the new club. Any other row becomes a new player.
- **Club ids.**
  - NewLife ids of new clubs (98304..114687 in format 1, 98304..199999 in format 2) only identify the club, in
    the recipe's `newlife.clubs`.
  - The club's id in the world is given out at Build by `newlife_tids`, after the builder's
    own clubs and at most `CLUB_ID_MAX` = 81919.
  - `pin_newlife` writes it into the recipe's `newlife_ids` so the club keeps it when other
    leagues change. Kit and crest packs keyed on the world id keep working.
- **Updates.**
  - *Update my leagues to this version* reads a newer release and replaces the clubs and
    squads of every league that came from an older one. The league's own settings, and what
    the person set for a club that stays, are kept.
  - *Bring the game's leagues to this season* moves the game's own clubs between the
    game's leagues as the release has them, and gives them the release's squads. What it
    changed is kept in the recipe's `newlife_game`, so it can be undone exactly.

## Making a release in this format

- Keep the three file names and the column names exactly as above.
- Keep `version` the same in every part.
- Use the game's own ids for clubs and players the game has. For everything new, use ids
  inside the `blocks` ranges, so they never collide with the game's or with a world's own clubs.
- Keep `country` as `Country.bin` ids and the shirt words in the form above.
- A crest goes in `crests/` under the club's `newlife_id`. A league logo goes in `logos/` and
  must be listed in `league_logos`, or it is not found.

### Production runtime admission

NewLife 1.7 production parts declare `"runtime_safety": 1` in
`newlife-v2.json` and require Mod Studio **0.5.0** and FL27 **1.2**.
The part metadata must agree across the whole catalog. Format 1 is unchanged.
Earlier Format 2 development parts remain readable. Refresh saved recipes
from a guarded catalog before building them.

- A nonblank `runtime_hold` is a human-readable reason on a player or club.
  A held record remains in the catalog. Its runtime fields are never applied.
  For a held player without a permanent ID, leave `newlife_id` blank and
  provide a unique opaque `catalog_hold_key`.
- Player nationalities and club countries used at runtime must be present
  in the target Country.bin. Codes 0, 118 and 260 cannot substitute for
  verified values. The builder checks this before writing a world.
- Only a producer-corroborated, explicit player `game_id` may match a native
  player in a guarded catalog. It must be unique and match the target game's
  player name. Do not derive it from a historical catalog ID. Strip absent
  aliases from the game-facing fields and keep that evidence privately.
- Mixed squads skip held players and report their names and reasons. A held
  club blocks the entire affected imported league. A countryless held
  club with the same league label also blocks that label, since the reader
  cannot resolve its country group safely.
- Recipes persist release admission data along with the squad edits. Plan
  and Build both validate held IDs, native overrides and country codes.
  Runtime binary records and club pins keep their existing representations.
