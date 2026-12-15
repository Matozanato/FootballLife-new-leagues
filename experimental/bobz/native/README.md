# Native competition rules

Powered by FL ModStudio. BobZ96 developed these extensions for the work of Matozanato and the FL Mod Studio team. Keep the upstream license and MIT notices in the repository root.

## Build and run a complete field selection

Use Windows x64 and the Visual Studio 2022 x64 Native Tools prompt. Work in a temporary copy of this directory. The first command compiles the exact source included by the library into the test process. Leave assertions enabled.

~~~cmd
cl /nologo /std:c11 /utf-8 /W3 season.c
season.exe
cl /nologo /std:c11 /utf-8 /W3 /LD competition.c
dumpbin /exports competition.dll
~~~

Expect the pass line for qualification, cup, regional, grid, standings and draw. The DLL exports the functions prefixed with fl26_join_ and fl26_swiss_. Link competition.lib in a Windows x64 host, copy competition.dll beside that host and declare the functions with the same signatures as the headers. The remaining static functions are available when you compile competition.c into your host as season.c does. Pick a single integration method. The code owns process-wide state. Use one serial caller and a fresh process per independent world.

This is the rules layer. It does not load Sider or open a save. Do not rename the library to replace the full fl26brasil or fl26join DLLs. Native database access, record writing, menus, sidecars and the match scheduler remain the responsibility of the host.

## Reproduce the pyramid

1. Open season.c and start with divisions(). Use persistent unsigned club keys for lists and a separate output buffer. Lengths and capacities are counts of 32-bit words. A zero result rejects the operation. Discard the entire attempted update on failure.
2. Freeze both divisions after playoffs. For fl26_join_brstate_move, write upper size, lower size, relegated count, promoted count, target upper size, then the four lists in that order. The two resulting sizes precede the returned lists. Unmoved clubs keep their order. For multiple boundaries, derive movements from one snapshot and reconcile all destinations before writing.
3. In fl26_join_brd_qualify supply the exclusion count and list, the relegation count and list (2 or 6), then 27 groups of quota, count and ordered candidates. Give each state 2 to 4 spots totaling 64. Append 32 prior-stage survivors without a count, then the national ranking count and list. The example deliberately overlaps two survivors with state qualifiers. With two relegated clubs this leaves exactly 96 distinct entrants. If another survivor is already in, add national replacements. Too many eligible survivors reject the selection.
4. To reserve a selective tournament place, populate brd_state_t.selective and selective_count in the same translation unit and call brd_assemble. keep_league_champion tries the first ranked team first. Provide 27 region bytes to enable regional replacements before national fallback. The exported packed interface is stricter and passes no region map.
5. Run regional(). Put each state key in regs, the valid count in counts and up to 48 ranked IDs in ids. Feed continental qualifiers into blocked. Synthetic league 716 takes 20 clubs from nine states into four groups of five. League 717 takes 12 from six into two groups of six. Edit the quota arrays to match your state keys. Exhausted states trigger a second pass through the same block. Supply a valid br_registered_team callback returning a packed handle before enabling check_registered. The example disables that host lookup.

## Build the nine-round cup

1. Follow cup(). Start with 20 top-flight entrants, then six ordered routes, each prefixed by its length. The first unused candidate from each route enters. Supply 27 state lists totaling 102 places. Each starts with quota (3 to 6) and count. Set bit 256 on a quota to reserve a place and append a length-prefixed separate cup list after that state. Finish with a length-prefixed unique national ranking. Unfilled state quotas cascade to it.
2. fl26_swiss_brcup_qualify orders state champions first, then uses ranking within each category. It emits the lower 36 for round one, the other 66 for round two, six for round three and 20 for round five. The resulting fields have 36, 84, 48, 24, 32, 16, 8, 4 and 2 entrants.
3. Configure fl26_swiss_brcup before seeding. Supply regulation, year and four day slots per round. Use 1,1,1,1,4,4,2,2,1 actual days respectively and zero the remaining slots. Active days are strictly increasing from 1 to 364. This config resets prior cup state. Pass the year and the 128 qualified IDs to fl26_swiss_brcup_seed.
4. Each later phase needs an explicit draw or a permutation. fl26_swiss_brcup_route takes year, one-based phase and one-based source positions. Place winners before new entrants. The example reverses the field. fl26_swiss_brcup_draw accepts persistent IDs instead. If using fl26_swiss_brcup_rnc, pass year and a complete permutation of entrants. Only call brcup_pair_order with a validated zero-based phase, correct field length and packed handles. Verify every route before takeover.
5. Recompute qualification before discarding prior results. Persist the chosen IDs, ranking, year and schedule with your own save transaction. Restart, restore and compare all lists before opening the next edition.

## Schedule and draw

fixtures() registers a double round through fl26_swiss_brgrid. Pack regulation, field size OR flags, rounds, game count and triples of day, home and away. Days start at one. Flag 512 enables return games. Flag 256 lets brgrid_slots replace missing participants in ascending handle order. Packed handles use the upper 18 bits for the key. Registering the same regulation and field size replaces that plan. Use distinct keys for equally sized phases. The grid stores up to 512 plans, 552 fixtures per plan, 32 clubs and 58 days in this source revision. Those are storage bounds.

For district knockout rounds, pass qualified handles, original enrollment, district indices below 40, total entrants, group width and season to pe_sortear_pares. The Peruvian draw shuffles deterministically and backtracks to avoid same-group and same-district pairings. Change one district as shown to force failure. br_sort implements only the basic points, wins, difference, goals and original-position order.

## Source boundaries and native verification

The full brasil_qualificacao.h came from the SC128B fl26join build that matched the installed hash. The G28D fl26swiss extension candidate supplied the other headers. Its complete build differed from the installed fl26brasil. This release preserves its Peru draw and slot map, extracts cup selection and routing, regional selection, sorting, grid registration and handle mapping. Synthetic regulation constants replace local mappings. Additional phase keys use extra_reg. Opening rankings come from the caller. The [Verde selector and state formats](BRAZIL.md) come from a later host snapshot. See the [standalone cup store](../persistence/README.md) and [host walkthrough](HOST.md) for integration boundaries. This library excludes the game-memory writer. The Microsoft intrinsic adapter, compilation unit and test host are packaging additions.

In an isolated host, wire the callbacks at season close, after the final result and before resetting entries. Register grids before fixture creation. Compare the emitted fields against the competition selection screen, check both legs after calendar creation, advance a season, save, restart and compare qualifiers again in both career modes. Repeat with a same-year older save. Only the standalone build and synthetic cases were exercised here.
