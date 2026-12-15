# Keep promotion and relegation consistent across split tables

For Studio 0.5.0 follow the [separate source port](../studio050/README.md). The commands below retain the earlier baseline.

Powered by FL ModStudio. Copyright (c) 2026 Matozanato and the FL Mod Studio team. BobZ96 adapted the standings reader, split rollover and ownership of division exchanges and added the Chilean playoff adapter. Preserve [the license](../LICENSE), [MIT notices](../LICENSE-MIT) and [attribution](../NOTICE.md). Distribute the modified Studio free of charge.

## Build and run offline

Use Windows x64, Git, Zig 0.16.0 and Python 3.10+. From the BobZ repository root, choose new directories outside the source tree.

~~~powershell
git clone https://github.com/Matozanato/FootballLife-new-leagues.git ../studio
python -B chain/build.py ../studio ../zig-0.16.0/zig.exe ../chain-trial
~~~

The [builder](build.py) reads the original chain and layout sources from revision 7189e862338248c8d3a18011d640317cb21ca581. A shallow checkout may lack this revision. It applies the [source changes](chain.patch) and builds fl26chain.dll. No game files are needed. Keep the output private. Never install the resulting DLL alone in an active profile.

## Which layer moves a club?

1. Read the league table from the first handle at offset 0x14 with stride 16. The previous offset 0x10 could miss the terminator and report a full table for a short league.
2. Query fl26_join_pair_moved when Join exports it. Leave a pair already processed by its specialist rule alone. Without that export the generic chain cannot detect this ownership.
3. When a native move already applied a different tie break at the cut, reverse unintended crossings before reconciling lists and club slots. A club cannot belong to both lists.
4. For a split league, the playoff can change the regular phase while leaving the aggregate field stale. poff_total finds a chain whose regular key equals the playoff upper key. If the aggregate already contains the winner, it does nothing. If the loser is present, it replaces that entry with the winner and preserves the registration flag. Neither present is a diagnostic condition.

## Chilean promotion example

The [adapter](ascenso_chain.h) expects a final order of 16 from fl26_swiss_ch_ascenso_order and the playoff winner from fl26_swiss_ch_liguilla_winner in fl26brasil.dll. The rule uses the previous year before day 60 when the year exceeds 2026 and the current year on days 300 through 364. Outside that window it requests year zero.

The Studio playoff vector contains six unsigned 16-bit fields followed by a league and position for each entrant. The fields are cup key, upper key, lower key, holder league, holder place and entrant count. The Chilean dispatch checks cup 720, upper 67, lower 338 and seven entrants. These are regulation bindings. Port both checks in the patch and the lower-key check in the adapter together. Keep the four-team variant on the generic path. The loader must register group sets before playoffs.

The [movement rule](ascenso_chain_movimentos.h) targets the first-place finisher and one winner from places two through eight. Suppose the native mover promoted first and second but fifth won the playoff. It selects the second club in the upper field and the fifth club still in the lower field. It swaps their slots and memberships while leaving any unrelated third-tier move intact. Require two observed promotions, disjoint fields and distinct clubs. A negative result rejects the exchange and zero means no correction.

The [test](test_chain.c) exercises the production comparison, swap planner and split-total function with synthetic handles. It tries all seven winners, different low bits for the same identity, an ineligible winner, an overlapping field, replay and a missing loser. It substitutes memory lists for registration. It does not exercise the game, Sider loader, native slot writes, saved careers or other patches. The full host and cooperating modules remain external requirements for an in-game test.

The reference Zig build produced SHA-256 29c0c9656efdf3c023936c6a365f4b04ecfdcb6afe3bfefa60f668217e3bbacc, matching the archived release digest. This verifies binary provenance only.
