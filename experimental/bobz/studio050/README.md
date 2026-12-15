# BobZ Expansion for FL Mod Studio 0.5.0

Powered by FL ModStudio · [Matozanato and contributors](https://github.com/Matozanato/FootballLife-new-leagues/tree/c0b8844463ea6c64b86bb08c20e335d2a6db030b) · [BobZ96 changes](../NOTICE.md)

This is the source port for Studio commit c0b8844463ea6c64b86bb08c20e335d2a6db030b. It keeps the [earlier build](../runtime/README.md) reproducible. Choose one source line. Combining the old zero-context patches with this release can put code in the wrong function even if Git reports success.

## Build the offline example

Use Windows x64, Python 3.11 or newer, Git and Zig 0.16.0. Start in the BobZ Expansion repository. The paths below assume a new sibling directory for each output and a trusted local compiler.

~~~powershell
git clone --branch modstudio-0.5.0 --depth 1 https://github.com/Matozanato/FootballLife-new-leagues.git ../studio050
python -m pip install lupa==2.8 capstone keystone-engine unicorn==2.1.4 pefile
python -B runtime/compare.py ../studio050 --studio050
python -B studio050/probe_cids.py ../studio050 --limit 1024
python -B studio050/prepare.py ../studio050 ../private050 --zig16 ../zig-0.16.0/zig.exe
~~~

[prepare.py](prepare.py) reads the pinned Git objects, ignoring checkout edits. It creates a private test tree with the Python tools, six Lua files and chain sources. Each patch must apply and pass a reverse check. Game paths point to an empty location. The tests create synthetic tables and compile the promotion chain in a separate directory. Omit --zig16 to skip native compilation. Keep all generated files private. There is no deployment step.

Expected results include eight patch checks, six Lua compilations, 35 capacity checks, five competitions, five regulations and 33 entries. The [ID probe](probe_cids.py) checks all three record layouts, neighboring rows and out-of-range writes. Studio accepts wide IDs 0 through 1023 at this layer. The port accepts 0 through 4095. Both reject 256 in narrow mode. These are storage ranges. Reserved keys and runtime limits reduce usable capacity.

## What changed

| Source | Decision and regression coverage |
|---|---|
| [Capacity](capacity.patch) | Rebased two conflicting inputs. Keep Studio's batched writes and the emblem-only reservation for 145 from [issue 178](https://github.com/Matozanato/FootballLife-new-leagues/issues/178). The wider path extends the ID field while retaining six order bits. See [capacity notes](../capacity/README.md) for storage constraints. |
| [Swiss](fl26swiss.patch) | Preserve the eleven original world results. Append the optional 36-team field as result twelve. A malformed or repeated field falls back to the Studio default. Call the host reload guard before both periodic and regional F8 knockout ticks when available. |
| [Clubs](fl26clubs.patch) | Preserve whole-number parsing. Read ftier, fdiv and ftitulo, and check optional exports before passing live tier and division data. |
| [Competition table](fl26comptab.patch) | Preserve strict league parsing. Add menu views in slots 406 through 464 without reordering a previously assigned slot. Test duplicate views, invalid anchors and existing league positions. |
| [Confederation groups](fl26confgroups.patch) | Preserve confsub and FIFA grouping. Read localized labels and selection views. Sending them requires the respective native exports. |
| [Player generation](fl26regen.patch) | Preserve youth registration, face picks and both portrait callbacks. Studio flags default to 3. NEWGEN requires the stats export and enables 7. CONVERT_OLD additionally enables 15 only when NEWGEN is active. Leave both switches off for the stock module. |
| [Chain](chain.patch) | Retain 96 group sides and Studio's lower playoff selection before reconciliation. Check whether Join already moved the pair. Reject duplicate membership. Test a missing winner, an outsider, an already promoted winner and replacement of the second qualifier. |
| [Match](../runtime/fl26match.patch) | Unchanged Lua input. Reuse the original delta for extended IDs. The [native PK32 experiment](../pk32/README.md) remains separate. |

## Reproduce a failure

Run [check_lua.py](check_lua.py) from the generated directory with Python assertions enabled. Its synthetic file reader exercises the actual parser bodies. The guard test expects GTGT for one periodic and one F8 tick. The tests stub the callbacks. They cannot confirm Sider registration, native exports or memory layout.

If the patch control fails, check the full commit and use a fresh output directory. If a test reports missing LuaJIT, verify that the same interpreter can import lupa.luajit21. For a chain-only rebuild run the following from BobZ Expansion.

~~~powershell
python -B chain/build.py ../studio050 ../zig-0.16.0/zig.exe ../private-chain --studio050
~~~

The [playoff test](test_playoff.c) uses the patched Studio selection function with a synthetic winner. It does not validate the live standings offset. Before any gameplay claim, verify module interfaces, [provider ownership](../ENGINE.md), [late entry](../join/README.md) and [two season transitions](../calendar/REPLAY.md) in an independent environment. No game executable, database, save, club list or DLL is part of this contribution.
