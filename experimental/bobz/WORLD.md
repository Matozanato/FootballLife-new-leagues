# From country to cup in Football Life

[Home](README.md) / [Capacity build](capacity/README.md) / [National formats](countries/README.md) / [Native rules](native/README.md)

The working example uses the actual FL Mod Studio writer and the BobZ table reader, duplicate checks and paired regulation allocator. The small driver [pyramid.py](capacity/pyramid.py) demonstrates how to connect them. It writes new competition tables. It does not invent player records or turn a missing national association into a licensed country.

## Try the actual writer without game files

Follow [the checkout steps](capacity/README.md) through copying growthprof.py. Stay in the patched Studio directory. Use Python 3.10+ and a sibling checkout named BobZ-Expansion.

~~~powershell
python -B ../BobZ-Expansion/capacity/test_pyramid.py
~~~

The test creates two fictional prototypes and sixteen blank team records in a temporary folder, invokes [the same writer](capacity/pyramid.py) and reopens its packed output. Expect five competition rows, five regulations and 33 entries including one input placeholder. The two divisions must exchange three clubs and the cup must reference all sixteen participants once. The example intentionally omits Country.bin. The example sets country 411 in the recipe. It does not create a playable association or simulate a season. The test also rejects a repeated export, missing participants, an occupied CID and an occupied RID before writing any tables.

## 1. Choose the country and reserve keys

Start with the [pinned checkout](capacity/README.md). Work on an isolated base export from Mod Studio. Keep Country.bin, Team.bin, Competition.bin, CompetitionRegulation.bin and CompetitionEntry.bin together. The three competition tables must be WESYS packed for mkleague.load. Use the same definitions throughout the world.

| Key | Where it belongs | Fictional example |
|---|---|---|
| Country | Existing Country.bin key, assigned to the league in the world recipe | 411 |
| Region | League grouping in Competition.bin, separate from nationality | 60 |
| CID | Competition identity shared by registration and regulation rows | 1201, 1202, 1203 |
| RID | Sporting rules, calendar keys and cross-competition routes | 801, 802, 803 |
| Team key | Persistent link to an existing club, independent of entry order | 99001 through 99016 |

Use a country already present in Country.bin with no playable league. In the League Builder choose the association, an unused region and a free Select Team slot. Record the assigned slot before exporting. A region is encoded by rotating its byte left three bits. Use mkleague.enc_region once. Values above 127 require the regions expansion. A valid competition row alone does not create a menu entry. For a new association absent from Country.bin you must separately supply its country data and menu mapping. That import is outside this example.

## 2. Write two divisions and a domestic cup

Make a working copy of capacity/ next to the upstream checkout. Edit the two ordered lists, country, region and all references to the example CIDs and RIDs together. Use sixteen existing teams eligible for this pyramid. Reject duplicate team keys, including teams that already belong to other active national leagues. The example checks the proposed pair for overlap. Check all existing leagues separately.

Run from the patched upstream directory. Substitute your directory and the two prototype codes found in your own Competition.bin. Choose an ordinary two-leg round robin and a 16-place straight knockout.

~~~powershell
python -B ../capacity/pyramid.py ../private-base/pesdb Aurora FICTION_LEAGUE FICTION_CUP
python -B tools/fl26world.py --show Aurora/fl26world.txt
~~~

The output must be a new directory. Compare counts with the input. Expect three additional competitions, three regulations and 32 entries. The cup reuses both lists. Check Aurora/common/etc/pesdb before adding it as a LiveCPK root. This workflow assumes a clean base. For a world that already contains custom leagues, preserve its existing recipe and merge only the new directives. Never replace it with the two-line league export.

The writer copies the whole prototype, changes the identifiers, count and multilingual names, and creates unique entry keys. A league uses regulation type 4, a knockout 3, a group stage 2 and a playoff 1. The format occupies bits 12–17 of the word at +0x0c. Changing type alone leaves the old format and matchday templates behind. The six-bit bracket field cannot directly describe 128 clubs. See the [Copa do Brasil implementation](native/README.md) for staged selection.

## 3. Make movement and menu selection agree

The first two regulation bytes of the upper division hold the RID directly below it. The lower league must be tier 2. The example sets that link and requires the reader to recover it. Check these fields in the exported world.

~~~text
# fl26world 1
world Aurora
league 801 cid=1201 region=60 country=411 tier=1 promote=0 demote=3 clubs=8 legs=2 name=Aurora Division 1
league 802 cid=1202 region=60 country=411 tier=2 above=801 promote=3 demote=0 clubs=8 legs=2 name=Aurora Division 2
~~~

Preserve the slot assigned by the builder using slot= before name=. The example RIDs have no guaranteed free slot. Confirm both divisions in Select Team. For a third level, set the second regulation's below field, make its demote count match the third tier's promote count, and regenerate. Levels 4–7 require the matching rank extension. The original two-bit runtime tier loses the high bit.

For regional feeders use a grouped exchange. A synthetic top league sending two teams down to two groups that each promote one uses the following group set. Add group=1 to the lower league records and do not also register the same movement as independent chain pairs.

~~~text
gset 1 up=801:2 low=802:1:801,804:1:801
~~~

Resolve the promoted clubs from the same final snapshot before assigning relegated clubs to their home regions. Use [season.c](native/season.c) to check the exchange function. Do not apply both that function and a default exchange to the same boundary.

## 4. Schedule a cup and continental qualification

A cup registration table seeds entrants. The runtime still needs a draw and dates. The upstream mkccup tool builds those templates and prints ccup directives for fl26swiss. The following independent example uses free narrow CIDs, two four-team groups, a semifinal and final, then a super cup. Replace keys before running. Run against your complete working tables with the upstream continental prototypes present.

~~~powershell
python -B tools/mkccup.py --base Aurora/common/etc/pesdb --out AuroraCups --cup "Ocean Cup|OCEAN_CUP|221|811|812|2|801:1,802:1,801:2,802:2,801:3,802:3,801:4,802:4|5" --cup "Ocean Shield|OCEAN_SHIELD|222|813|813|0|811:0,801:1|5" --dry
~~~

Check the generated field for overlap. A league champion who also wins the cup needs a fallback. Resolve that conflict before registering the shield. Remove --dry only on a fresh output. Keep the final cumulative competition tables together. Copy the generated ccup directives into the same world file. In a world with CIDs above 255 ensure the cup builder also runs in wide mode or use it on a narrow base before adding wide leagues. Check the qualifiers after export.

The source notation RID:position selects a table place. Zero selects a cup winner. Group replicas use master RID plus 1024 times the one-based group number. Reserve those keys first. For a four-team double round robin expect six rounds and twelve matches per group. Take the first two clubs of each group into the knockout. Use the actual [country routes](countries/README.md) for opening-season exceptions, alternate qualifiers and playoffs. The domestic table example alone does not activate an annual cup.

## 5. Install in QA and verify rollover

1. Build the [capacity set](capacity/README.md) with your final keys. Start with a separate Football Life installation, matching upstream Sider modules and an independent save directory. Retain the upstream module order. Load only one set of capacity patches.
2. Add the final LiveCPK root containing common/etc/pesdb to the isolated Sider profile and put the merged fl26world.txt in its modules directory. Ensure another database root cannot override the three tables. Confirm fl26comptab, fl26chain and fl26swiss read the same world. The C examples require a host. Never install competition.dll as a replacement for those modules.
3. Start a fresh Master League. Check country, both divisions, eight unique clubs each, 14 league games per club and no same-day double booking. For each national cup verify the first draw and all later rounds. If the league appears only in Edit, inspect slot and region before changing club keys.
4. Save before the final round. Capture the top three of division two and bottom three of division one. Advance past rollover. Each must change division exactly once. Repeat after restart and after loading the earlier save in the same process. Compare the cup entrants to the final table and confirm the second-season draw has no stale teams.
5. Repeat with Become a Legend. Check the player career's club after promotion, transfers, calendar access and the special player growth fallback. Stop on missing records or a different second-season field. These native tests remain outstanding for the public extraction.
