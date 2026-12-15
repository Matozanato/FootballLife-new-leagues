# Competition rules adapter

Experimental Python 3.9+ command-line tool by BobZ96. Only the standard library is required. It produces data for two existing interfaces. No runtime or game files are included.

Run in PowerShell with Get-Content example.json | python -I rules.py or in a POSIX shell with python3 -I rules.py < example.json. Expect exchange and schedule vectors and an expected result beginning with [2, 2, 99001, 99003]. Set flags to zero to reproduce a rejected return fixture. A nonzero exit means the input needs correction. All identifiers are synthetic.

## External configuration

| Input | Meaning and limits |
|---|---|
| upper, lower | Ordered, disjoint lists of 2 to 48 persistent IDs each, range 1 through 262143 |
| down, up | Ordered departures from each source division. Leave at least one club in each source. |
| target | Required upper size after exchange. Neither resulting size can exceed 48. |
| regulation | Integer from 1 through 1022, independent of participant IDs |
| participants | Exact set appearing in the schedule, 2 to 32 distinct IDs |
| days | 1 to 58 nonempty matchdays of ordered home and away pairs, at most 256 games in total |
| flags | Add 512 to permit return legs. Bits 256 and 1024 pass through for replacement and trailing bye. Their runtime effects remain untested. |

Choose promoted teams after resolving any playoffs. The exchange preserves survivors in source order and appends arrivals in caller order. Unequal flows can resize divisions. If several boundaries move together, calculate decisions from a single immutable snapshot and reconcile all divisions before committing. This adapter handles one boundary per call. The schedule is independent so it can describe a different phase. If scheduling the new upper division, verify the participant set against the first output division.

## Integration contract

Convert arrays to contiguous unsigned 32-bit words. Pass exchange and its word count to fl26_join_brstate_move with a separate buffer of 98 words and its capacity. Compare the returned word count and buffer prefix to expected, which contains both new sizes followed by both ordered rosters. Pass schedule and its word count to fl26_swiss_brgrid. Require the returned count to equal schedule[3]. A zero return means failure. Validate in an isolated process before activation because successful grid registration changes process state. The native registry holds 96 combinations of regulation and field size. Registering an existing key replaces it. Never use two simultaneous groups with an identical key.

Compiling JSON offline keeps parsing and allocation out of match processing. Lua could express custom policies but would introduce executable configuration. YAML would add a dependency. Generated C tables would require rebuilding native modules on every rule change. This interface permits patch-specific data outside the engine while retaining its existing bounds.

## Evidence and remaining scope

An offline differential check compiled the two existing C entry points separately with Zig 0.15.2. Across 1000 seeded synthetic cases with equal promotion and relegation counts, all exchange outputs matched word for word and all two-day mirrored grids returned the expected game count. Insufficient exchange buffers and disabled return legs were rejected. Grid contents after registration and in-game scheduling remain unverified.

This slice does not replace the native engines. Regional eligibility, multi-stage dependency graphs, bracket resolution, date allocation, persistence, save migration and season rollover still need adapters and replay tests. Validate multiple seasons in both career modes before claiming compatibility.
