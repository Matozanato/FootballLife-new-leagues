# Engineering notebook

## From an empty slot to a playable season

    configuration -> eligibility snapshot -> ordered exchanges
                  -> fixture validation -> registration -> calendar
                  -> season state -> reload and reconciliation

See [native rules](native/README.md), [continental routing](countries/README.md) and [capacity sources](capacity/README.md). Resolve eligibility and tie breakers first. For a regional qualifier feeding a national cup, freeze the final regional rankings, remove already qualified participants, fill each vacancy once and reject an undersized field. Save the decisions before applying exchanges. A later replay must reproduce the same field even if rankings have changed. These are integration requirements.

The optional [JSON adapter](rules/README.md) compiles inputs offline into integer vectors. This keeps parsing and allocation outside the match loop and leaves the native calling convention intact. Generated headers would require a rebuild per edit. Runtime scripting would add a second validation path. Keep native buffers alive until the consumer has finished. Do not infer persistence from a successful registration.

## Capacity experiments

| Structure | Observation on historical builds | Reproduction or failure test |
|---|---|---|
| Regulation key | Low 10 bits identify the parent and six more encode a phase. All 1023 nonzero primary values were occupied in the surveyed world. | Enumerate every unsigned 16-bit value with check.c. Parent zero provides 62 additional codes paired by odd/even phase index. Leave zero and index 63 unused for new pairs. 65535 is a sentinel. |
| Entry sort key | Six bits for the zero-based order leave ten for the competition in a 16-bit key. Widening writers alone leaves stale readers. | Compare sorting (1,1) and (1025,1) under a 16-bit mask. Both produce 64. Repeat with 32-bit keys throughout registration, sorting, field selection and builder checks. The design admits 4095 as the largest CID. The next 12-bit field is a static bound, not a playable count. |
| Career copies | 8000 team slots truncated 11944 records for 7518 clubs. The experimental profile reserves 16000 records and 16384 coaching slots. | Sum the records per club before allocation. Compare registration counts before and after career creation. Slot counts do not predict distinct club capacity. |
| Growth | Large player keys fell back to profile zero. A 262144-entry trial assigned individual profiles to 184616 observed instances. | Test the last valid key and the first overflow. Compare distributions by age and sample size. Small strata failed the statistical gate. The player-career special key remains unverified. |
| Match rows | 131000 rows with a 16-bit reference permit aliases 65536 apart. | Allocate a pair of synthetic rows that share the low word. Reject simultaneous use in one regulation. A prior career run guarded 65039 allocations. Recycling seasons older than the previous year needs an independent replay. |
| Calendar | A bench build increased registrations from 96 to 128 and menu phases from 192 to 256. The group view displayed eight rows. | Test the last accepted entry and one more. Equal field sizes under one regulation can collide. Check actual fixtures after registration. |
| League list | Two historical consumers silently truncated beyond 512 entries. | Compare submitted and returned lengths at 511, 512 and 513. Reject overflow before writing. |

The slot mapper returns FL27_REG_SLOTS for an unsupported key. Never index an array with that result. The 31 pairs measure encoding space only. They do not increase the league list or calendar capacity.

## Career regression protocol

Use a synthetic world and two independent save copies. Advance across a promotion boundary in Master League and Become a Legend. Compare eligible entrants, round dates, low-word aliases and fixture counts. Reload an earlier same-year save in the same process and again after a restart. Historical builds could skip initialization on the first path. Repeat with missing and duplicate sidecars. Stop on inconsistent state. A 16-bit first-participant field can truncate keys above 65535 even when the input adapter accepts them. No native compatibility claim is made here.

## LoadingFix and Mod Studio 0.5.0

Upstream revision c0b8844463ea6c64b86bb08c20e335d2a6db030b reimplemented database wait removal, tactics search, player indexing and two career creation hashes in fl26compcache. Loading both providers risks duplicate changes even when one loads early. Use one owner.

In PowerShell run `'fl26perf_boot.lua','fl26compcache.lua','fl26perf.lua' | python -IB profile_plan.py 0.5.0`. Only fl26compcache.lua should reach stdout. The planner accepts one Lua basename per line, preserves unrelated order and removes both performance loaders, fl26caps_fast.lua and LoadingFix. Restore the matching Studio capacity loader manually if the fast loader was your only capacity provider. This sacrifices other FL26Perf features. Unknown versions, duplicate retained modules and missing compcache fail before output. Running it twice yields the same list.

The version is supplied by the caller. Use only with a fresh profile from the named upstream revision. This tool cannot inspect an installed DLL, aliases, indirect loaders or an active process. Do not combine it with an existing performance pack. If the list fails, verify basenames and version before generating a new profile. No native co-loading is supported.

## Why a club can consume more than one career record

[The host creation routine](host/src/fichas_criacao.h) checks the mode before sharing records. In mode 9, two entries for the same club in a national division and a regional league can share one record. An explicit owner takes priority over the source. Shifting the packed key right by 14 discards the low bits. The cached row must still exist and contain the remembered value. An empty table resets the cache. Outside mode 9 the call passes directly to the original allocator.

Run [the synthetic test](career/test_records.c) through `python -B verify_offline.py` in a Windows x64 developer shell. The test includes the production decision and substitutes a counter for the original allocator. An owner override must reuse the first record. Corrupting that row must force a fresh allocation. Mode 8 is simply a bypass probe.

In one historical sample without sharing, 7,518 distinct clubs occupied 11,944 records and 184,608 distinct player keys produced 281,895 instances. These figures describe a development snapshot separate from the published pack totals. For Become a Legend the estimated range of 279,000 to 301,000 instances crosses the trial ceiling of 300,017. Overflow remains a hypothesis. A camera guard does not change this allocation policy. Before claiming a fix, compare counts at career creation, after a regional registration and after reload. Check whether a single club has divergent squads across its competitions.

## Choose the matching regulation decoder

The introductory [31-pair decoder](regulamentos.h) covers only the zero-parent extension. The [host decoder](host/src/regulamentos.h) adds two windows. Check every consumer before allocating an extended key. The portable table writer and the host have different responsibilities.

| Encoding | Independent league keys | Corresponding cup keys | Pairs |
|---|---|---|---:|
| Zero parent | 1024 through 62464 in steps of 2048 | league key + 1024 | 31 |
| First window | 62976 through 63103 | 64000 through 64127 | 128 |
| Second window | 63232 through 63359 | 64256 through 64383 | 128 |

The host maps 1,024 base positions including zero and 574 additional keys to 1,598 distinct slots. The [capacity test](calendar/test_grid_capacity.c) walks all 65,536 inputs and checks slot uniqueness, pair membership, reuse and rejection of the sentinel. This does not establish that every slot is selectable or that every conventional phase key is available. In particular, 62976 also looks like phase 61 of parent 512 to an older decoder. Never assign both meanings in one world.

From the repository root run `python -B capacity/inventory.py ../Aurora` on a private export with fl26world.txt and common/etc/pesdb. The [inventory](capacity/inventory.py) uses host interpretation. It hashes the inputs, links regulations to competitions, checks parent ownership and counts entries. In the private JSON output, cids_lacunas_fisicas lists gaps in the 12-bit namespace and rids_principais_livres lists free conventional parents. A gap alone does not establish menu, schedule or save compatibility. Keep the report private because it includes competition codes.
