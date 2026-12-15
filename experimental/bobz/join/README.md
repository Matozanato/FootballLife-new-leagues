# Season registration and division exchange

Powered by FL ModStudio. The original season registration engine and Lua loader are by Matozanato and FL Mod Studio contributors. This source follows the 0.4.1b line. BobZ96 extended registration, state and national movement, qualification handoffs, late entry and summer super-cup handling. Nissin contributed foundational Brazilian competition work. Keep the upstream notices and licenses in the repository root.

## Build the Windows x64 DLL

Keep the full checkout, including [the shared participant mapper](../host/slots.py). For joint builds follow [the pair verification procedure](../host/NATIVE.md). Use Python 3.10+ and Zig 0.15.2 on Windows. Supply your own local copies of these exact dependencies. The script reads them without modifying them. Other versions are rejected before writing output.

| File | Required SHA-256 |
|---|---|
| FL_2027.exe | b95b754394cc03e81c43038fd5dc6a47ca0f00f524694c89859d32ffac2be57b |
| fl26swiss.dll | 0171d2df40a3f4193653f0857b11317533d6e69226aecec45950385db5a133c1 |

See the [runtime directory](../runtime/) for the first Swiss instance. Keep the build directory outside all repositories. In PowerShell, change to this directory and replace each path with your local path. The output directory must be new and its parent must exist.

~~~powershell
python -B build.py "PATH/FL_2027.exe" "PATH/fl26swiss.dll" "PATH/zig.exe" "$env:TEMP/join-private-01"
~~~

The script fills GAME and SWISS markers in private copies of the headers and source. It compiles and executes test_cal_exchange.c, then builds fl26join.dll. Keep every output private, including generated source, logs and binaries. The public tree retains comparisons for mod-generated slot and regulation extensions. The raw game and Swiss signature arrays are supplied locally.

## Configure a synthetic pyramid

1. Build a new world in FL Mod Studio. Create two actual regulations and their competition records with eligible teams. Use a separate region with no built-in league for the calendar exchange path. Check the builder output for the real regulation keys. Never use these sample numbers blindly.
2. Inspect the generated modules/fl26world.txt. The following illustration uses fictional regulation numbers. Keep all additional fields produced by your builder. The name must come last.

~~~text
season 45 1
league 851 region=45 conf=2 clubs=12 legs=2 demote=2 name=Highland Premier
league 852 region=45 conf=2 clubs=10 legs=2 above=851 promote=2 name=Highland First
~~~

3. The loader reads the sequence in src/fl26joindll.lua. Season type 1 means January to December. Type 0 uses August to May. The lower division points to the upper by regulation. The pair takes the smaller of the two movement counts. An exhibition-only league is omitted. For a split competition supply an existing regular phase and group keys using the builder's split directive. The regular phase enters with the total and the group keys go into teardown.
4. For calendar-year movement, follow fl26_join_cal_pairs and cal_swap in fl26join.c. The new-year pass compares final standings with membership and checks eligibility before replacing both lists. A stale table must leave both unchanged. In the synthetic test a reserve that cannot rise yields its place to the next eligible team. For state promotion and Série D see [the native rules guide](../native/README.md).
5. Review the country branches before assigning your own keys. This source preserves regulation numbers as dispatch constants where the original rules depend on them. Do not reuse a key assigned to another competition. Review both sides of every exchange, including the companion runtime, when remapping. The Colombian opening lists in col_amador_dados.h, Paraguayan membership and reserve cases in apf_intermedia_join.h, eligibility exceptions in fl26join.c and reserved test ranges in apf_bc_join.h and apf_intermedia_impar.h use synthetic values. Replace these with your own mappings before activating those branches.
6. The Brazilian host registers additional policies through the exported functions in brasil_carreira.h. Specialized competition closures also query fl26brasil.dll. The base loader does not create that second instance or fabricate those results. Review each GetProcAddress dependency before enabling a national route.

## Install and verify in an isolated profile

Use Sider 7 with LuaJIT FFI and the compatible Mod Studio pack. Start from a disposable installation with separate writable saves. Close the game. Preserve the existing load order and replace only the copy of modules/fl26join.dll and modules/fl26joindll.lua with the two files in the private build directory. Ensure sider.ini loads fl26joindll.lua exactly once in its original module position. Retain the matching first Swiss instance and your own generated world. Never load another registration provider alongside this one.

Check the Sider log for the world league count and registration status. A missing world skips registration. On a version or registration error restore the original pair and verify all hashes. Create a new Master League, check fixtures in both divisions, record the last table, advance into January and compare the promoted and relegated clubs. Save, restart, reload and repeat for a second season. Run a separate Become a Legend career. Check a reserve side, an unfinished table and a split competition. Revert the whole disposable profile on inconsistent membership.

## Evidence and boundaries

The private SC128B source reproduced the installed fl26join.dll byte for byte before sanitization. The public build has 54 exported names matching that reference. Zig compiled both targets. The calendar exchange regression passed, and loading the DLL in a separate host confirmed a valid state exchange and rejection of a short output buffer. The offline test supplies its own clock and live-calendar lookup. No game or Sider execution was performed on this build.

Changes for distribution include a mandatory world file, fictional club bindings, removal of internal commentary and local signature generation. The old-save Grao-Para repair is disabled because it requires an edition-specific blank regulation row. Do not re-enable it without supplying and validating your own row. This project does not claim compatibility with unrelated executable builds, arbitrary mod combinations or the current upstream development branch.

For [shared participant mapping](../host/NATIVE.md), supply the same private JSON file to Join and the host through runtime/build.py. Standalone builds accept `--team-map FILE` after the output path.

## Promotion and delayed registration in the same season

The [host](../host/src/brasil_engine.h) forms two four-club groups from the completed first phase. For each group it writes the participants before calling br_late_open. [Join](src/fl26join.c) owns the one-use flag. A successful fl26_join_late_open returns 1. The next rlate_door consumes that flag and returns 0 to allow the registration. A closed gate can put the placeholder clubs back. Opening a gate twice before consuming it does not queue two admissions.

The fl26_join_rlate input is a flat sequence of regulation, placeholder count and unpacked keys. It accepts at most eight regulations and one through eight placeholders per regulation. A malformed record can leave earlier records active. Check the returned count before opening anything. Use distinct regulation keys and distinct clubs in each field.

1. Build with the [three example remaps](../host/NATIVE.md). Check that the two build receipts have identical team_map values and that 94003 replaced 198001 in both generated Colombian headers.
2. The [exchange test](src/test_cal_exchange.c) starts with two groups of eight. Three teams rise and one drops, leaving ten and six. It compares both complete ordered lists, registers two fictional gates 901 and 902 and rejects 903. The packed placeholders correspond to 94001 and 94002 for this mapping.
3. Expect the line "Join: two late entries consumed once, promotion lists unchanged." A repeat of the state feed must also succeed. This checks Join without calling the native club setter or using a save.
4. During a separate future trial, record the ordered host lists immediately after each write and compare them to the corresponding Join registrations before and after a reload. Require four distinct clubs per group, no overlap between these two groups, both flags consumed and the same ten and six division memberships. A club may legitimately appear in a division and a separate cup. Compare within each competition before declaring a duplicate.

The [season replay](../calendar/REPLAY.md) covers the next checkpoints. The offline test cannot confirm the game's actual callback order.
