# Check an expanded database before building the world

[Builder](README.md) · [League tutorial](../WORLD.md) · [Source](audit.py) · [Synthetic cases](test_audit.py)

This read-only tool extracts the general checks from the BobZ world validator. The [table reader](formato.py) derives from Matozanato's MIT-licensed tools at revision 6501935. Python 3.11+ needs no external packages. Run from the repository root.

~~~powershell
python -B capacity/test_audit.py
python -B capacity/audit.py ../base/common/etc/pesdb
python -B capacity/audit.py ../base/common/etc/pesdb ../candidate/common/etc/pesdb
~~~

The first command needs no game or database. The others expect your own offline export. Point directly at the table directory, including the extra Database directory if your export groups resources by category. The base needs all ten tables. An overlay supplies complete replacement tables only for the files you changed. Every original row must retain its bytes and relative order. New rows may be interleaved. The tool prints counts and additions after all checks pass. It never merges files.

## Read the keys

Offsets are zero-based bytes. Integers are little-endian. Two offsets joined by a plus sign indicate a low byte and a separate high byte. The reader accepts raw records or a WESYS wrapper with verified compressed and uncompressed lengths. Use trusted exports only because decompression is in memory.

| Table | Bytes | Key | Relationship checked |
|---|---:|---|---|
| Coach | 100 | u32 at 0 | Unique key |
| Team | 1532 | u32 at 8 | Coach at 0 |
| Player | 312 | u32 at 8 | Unique key |
| Competition | 36 | 5 + 7 | Competition identity |
| CompetitionRegulation | 2352 | u16 at 2 | Competition at 8 + 2320 |
| CompetitionEntry | 12 | u32 at 4 | Team at 0, competition at 8 + 11, position at 9 |
| PlayerAssignment | 16 | u32 at 0 | Player at 4, team at 8, packed shirt at 12 |
| Tactics | 12 | u32 at 0 | Team at 4 |
| TacticsFormation | 12 | Tactics key × 256 plus byte 10 | Tactics at 0 |
| Derby | 12 | u32 at 8 | Teams at 0 and 4 |

## Trace one failure

The test uses competition 1201. Split it into low byte 177 and high byte 4. In the entry row, storing 177 alone points to a different competition. The test drops the high byte and expects a missing competition error. If both competitions happen to exist, compare the intended owner against the world recipe separately. A valid reference can still point to the wrong tournament.

Entry positions must be unique within a competition. New entries also require a nonzero position and cannot repeat a team in that competition. Assignment uniqueness is per team. Decode the shirt as the low ten bits plus one. New assignments above 99 fail. An unassigned player does not imply an invalid link.

When a check fails, re-export the affected table and its dependencies together. Preserve ordering by stable key. Never pad a truncated file to force a multiple of the record size. For deliberate changes to existing records use a project-specific review. The private world's exceptions, real rosters and calibration inputs are excluded.

## What still needs testing

A clean result establishes structural consistency for these checks. Country mappings, valid phase transitions, free menu slots, schedule feasibility, career copies and save layouts need separate validation. In particular the [capacity experiment](README.md) requests 300017 player slots while the growth table only addresses IDs below 262144. A row count and a maximum key answer different questions. Check both before starting a new career.
