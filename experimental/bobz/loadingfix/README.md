# LoadingFix (FL26Perf) 1.2.1

The loading and Forward Time accelerator of the MegaPack CONMEBOL (BobZ), as it is installed there
today: one native DLL (`fl26perf.dll`), three Lua modules and the full C source.

Mod Studio 0.5.0 already has seven parts of an older LoadingFix inside `fl26compcache`
(`OPT_DB_NOSLEEP`, `OPT_TACTICS_BSEARCH`, `OPT_PLAYER_LOOP_PREINDEX`, `OPT_ML_CREATE_HASH`,
`OPT_ML_CREATE_DUP_HASH`, `OPT_REG_O1`, `OPT_OVR_CACHE`). This folder is the current whole of it,
with what was written after that port, so the rest can be read, tested and taken piece by piece.

**Read "With Mod Studio" below before installing it on a stock Mod Studio world.** It was built and
played on the MegaPack, whose DLLs are forks. On stock 0.5.x it has not been run in the game.

## What is in this folder

| File | What it is |
|---|---|
| `fl26perf.c` | the whole source, one file, 4,779 lines (sha256 `aa4b7e7a…`) |
| `sider/fl26perf.dll` | the build that is in the MegaPack and was played (sha256 `fac56480…`) |
| `sider/fl26perf_boot.lua` | loads the DLL and installs the Sider-level parts; must be the **first** `lua.module` |
| `sider/fl26caps_fast.lua` | applies the user's own `fl26caps.lua` natively; replaces the `fl26caps.lua` line |
| `sider/fl26perf.lua` | installs the engine parts once the capacity patches are in; goes after `fl26seasonend.lua` |
| `test_livecpk_index.c` | offline harness of the LiveCPK index (includes `fl26perf.c`) |
| `build.sh` | the one-line zig build |

Not included, on purpose: the MegaPack's `fl26caps.bin` (it is that world's capacity table, not
yours; `fl26caps_fast.lua` reads your `fl26caps.lua` and needs no `.bin`) and its edited
`common\kits.lua`, `SleeveBadge.lua`, `scoreboards.lua`, `omb.lua` (other authors' modules, changed
for that pack's content).

## What it was built and played on

| | |
|---|---|
| Game | `FL_2027.exe` sha256 `b95b7543…` (SP Football Life 2027) |
| Sider | 7.4.1 (`sider.dll` `44be1f50…`); the three Sider sites are found by pattern and were also checked on 7.3.3 (`5c77dd83…`) |
| World | MegaPack CONMEBOL: capacity t3600 / h1024, teams 8000, coaches 10000, regulations 2000 |
| Modules | the MegaPack's forks of the Mod Studio 0.4.1b DLLs |

A boot of that installation ends with `fl26perf_game: 18 of 18 requested engine optimizations
installed (0 missing)`.

## How it works

Every part is one bit of a mask. Before it writes anything, each part compares the bytes at its
site with the ones it expects. If they differ (another exe, another module build, another mod at
the same spot) it leaves the game's code alone and says so in `fl26perf.log`, by name. Nothing is
written to saves, to the EDIT file or to the database.

The caches answer with the game's own data: they are either rebuilt inside the call that uses
them, or checked against live memory on every hit. The sampled fingerprints and the negative
caches of the first versions are gone since 1.0.2.

There are three moments:

1. **`fl26perf_boot.lua`, first module.** Loads the DLL and calls `fl26perf_boot(sider, exe, flags,
   modules_dir)`: the Sider log, Sider's memory search, the LiveCPK index. It also arms a DLL-load
   notification so that the parts living in other modules (`fl26swiss`, `fl26match`, `fl26join`,
   `fl26compcache`) are placed when those DLLs load.
2. **`fl26caps_fast.lua`, in the place of `fl26caps.lua`.** Calls `fl26perf_apply_caps` on your
   `fl26caps.lua`: all sites verified first, then written, in one pass over sorted pages. On the
   MegaPack: 8,139 patches in 95 ms. If the DLL is missing, it does the same two passes in Lua. If
   one site does not match, nothing is written (`-9`).
3. **`fl26perf.lua`, after `fl26seasonend.lua`.** Calls `fl26perf_game(exe, flags)`, which reads
   the live layout the capacity patches left (regulation, team and player tables, header and table
   caps) and installs the engine parts on it.

### The parts

`FL26PERF_FLAGS` (environment variable, any C number) replaces the mask. Default: everything
except bits 24, 25 and 27 (`0xf4ffffff`).

| Bit | Name | What it does |
|---|---|---|
| 0 | `OPT_DB_NOSLEEP` | two `Sleep(1)` per record in the database loader (0x1414f6213, 0x1414f6494) are removed |
| 1 | `OPT_TACTICS_BSEARCH` | the walk at 0x1414f672b searches the sorted vector |
| 2 | `OPT_REG_O1_GLOBAL` | regulation by id through an index checked against the live record: `reg_by_id`, `reg_kind`, `has_reg`, 27 getters, 0x1414cb660, 0x1414cac20 |
| 3 | `OPT_DAYS_BETWEEN_O1` | 0x140ac53d0 (days between two dates) by arithmetic; the game's calendar is 365 days, no leap years |
| 4 | `OPT_LEAGUE_OF_TEAM_CACHE` | league of a club (0x141543510, 0x141510160) from a table with an exact checksum of every league's club list |
| 5 | `OPT_PLAYER_LOOP_PREINDEX` | one index of the competitions' lists, alive only inside the batch loops (0x140f59360, 0x141318d20) |
| 6 | `OPT_TEAM_COUNTRY_CACHE` | 0x1414bb650 (country of a club), checked live on every hit |
| 7 | `OPT_SEASON_HDR_INDEX` | season headers (0x14159ebf0 / ecd0 / ee40) by index, dropped when the ML date changes |
| 8 | `OPT_LOAN_SCAN_FAST` | the loan count at 0x140ee36bb: same scan, unrolled and prefetched |
| 9 | `OPT_FL26CLUBS_FAST` | the two ranking lookups of `fl26clubs.dll` |
| 10 | `OPT_SIDER_BUFFERED_LOG` | Sider's `fflush` after every log line becomes one every 80 ms, under Sider's own lock |
| 11 | `OPT_SIDER_AVX2_KMP` | Sider's `kmp_search` (built `/Od`) replaced by an AVX2 search; scalar when the CPU has no AVX2 |
| 12 | `OPT_SWISS_SKIP_IMPDATA` | retired: the bytes it looked for are not in current `fl26swiss` builds; it logs "skipped" |
| 13 | `OPT_FAST_CAPS_BIN` | the native applier of `fl26caps` described above |
| 14 | `OPT_LIVECPK_INDEX` | an index of every file under the `cpk.root` folders, kept on disk (`fl26perf_livecpk.cache`), hooked on Sider's `have_live_file`: a file that is not there costs no `CreateFileW` |
| 15 | `OPT_ML_CREATE_HASH` | new Master League: free players looked up in a hash set (0x14126e162) |
| 16 | `OPT_SWISS_MATCH_COUNT` | `fl26swiss`: match count in one pass instead of nine scans (found by its bytes); the `fl26match` half is retired |
| 17 | `OPT_OVR_CACHE` | 0x1414e2120 (overall) keyed by everything it reads |
| 18 | `OPT_STATIC_REG_CACHE` | 0x1414fdbc0 (static regulation templates) memoised |
| 19 | `OPT_ML_CREATE_DUP_HASH` | new Master League: duplicate check (0x1412646d0) by hash set |
| 20 | `OPT_RANK_SORT_FAST` | the selection sort at 0x14152d530 reads each club's ranking once, not twice per comparison |
| 21 | `OPT_AGG_FIND_FAST` | season turn, 0x140fd3b40: the growing result vector is found by hash, same entry and order |
| 22 | `OPT_LCPK_ONDEMAND` | while the index is still being checked against the disk, it already answers for folders it has verified (new in 1.2.1) |
| 23 | `OPT_SWISS_PRED_BATCH` | `fl26swiss` +0x47e30 ("club already drawn in another competition?"): one histogram of the match table per call, not one scan per cup |
| 24 | `OPT_MENU_FPS_CAP` | **off by default.** 60 fps outside matches (the frame function spins at 157 fps in the menus). Off because match detection fails in the office on match day and it adds about 45 ms to the UI |
| 25 | `OPT_FPS_CAP_FF_GATE` | **off by default.** No cap while Forward Time runs |
| 26 | `OPT_FOX_FREE_DEVIRT` | the engine's `free()` walked about 80 virtual calls to pick the heap; same loop in C, the two known heap classes read inline |
| 27 | `OPT_SWISS_XCALL_AUDIT` | **off by default.** Audit of bit 23, for diagnosis |
| 30 | `OPT_FILEREAD_GUARD` | a crash fix, not a speed-up: the file reader thread slept forever on a missing file whose owner had cancelled the request; it now takes the engine's own "cancelled" exit |

`fl26perf_boot.lua` also carries two crash fixes that are not in the DLL:

- **`memory.write` on heap pages.** Sider's `memory.write` leaves every page it touches
  `PAGE_EXECUTE_READWRITE`. On a private heap page that splits the region in two, and when the
  engine returns that segment the release fails on the second half and the allocator writes into
  freed memory (`FL_2027+0x3fe2cd`, c0000005 at the end of a match). On private `PAGE_READWRITE`
  pages the wrapper copies without touching the protection; everything else goes to the original.
- **`ctx.register` handlers.** Sider keeps a handler on the stack of another `lua_State`, which
  this state's GC does not walk; a closure created inside `init` can be collected and called
  afterwards (`sider.dll+0x2ff8` at match load). The first module keeps every handler registered
  after it alive in `ctx._fl26_handlers`.

### The LiveCPK index

On a cold start the `cpk.root` folders are walked once in parallel and written to
`modules\fl26perf_livecpk.cache` (MegaPack: 773,863 files, 80 MB, loaded in 57 ms). On later
starts a background thread compares every folder's modification time with the index, at background
I/O priority. Folders that changed are rescanned in place; the whole index is rebuilt only when too
many did. Until a folder is verified, lookups under it go to Sider as before.

A file added to or removed from an existing folder changes that folder's time and is picked up. A
file replaced by another with the same name needs nothing: the index holds names, not contents.

## Install

1. Copy the four files of `sider/` to `SiderAddons\modules\`.
2. In `SiderAddons\sider.ini`:
   - `luajit.ext.enabled = 1` (the modules use `ffi`);
   - `cache.size = 16384` below `livecpk.enabled = 1` (what the MegaPack uses);
   - `lua.module = "fl26perf_boot.lua"` as the **first** `lua.module`;
   - the line `lua.module = "fl26caps.lua"` becomes `lua.module = "fl26caps_fast.lua"` (leave
     `fl26caps.lua` itself in the folder: it is what gets applied);
   - `lua.module = "fl26perf.lua"` right after `lua.module = "fl26seasonend.lua"`.
3. Start the game. The first start builds the index in the background.

Then read `SiderAddons\modules\fl26perf.log`. Each part has one line saying what it did, or
`signature mismatch -- skipped`, or `requested but NOT installed`. `fl26perf_stats.log` has the
counters, every 30 s while one of them changes.

**Remove:** delete the three `lua.module` lines (put `fl26caps.lua` back), delete the four files
and `fl26perf_livecpk.cache`. Saves are not touched either way.

**Switch one part off:** clear its bit, for example `set FL26PERF_FLAGS=0xb4ffffff` without the
file read guard.

## With Mod Studio

- **Install the modules rewrites `sider.ini`** from `modules.txt`, which does not know these three
  modules. Add the lines again after each install.
- **`fl26compcache` and this DLL hook the same places.** They are both speed caches over
  0x1414bb000, 0x141543910, 0x1415451a0, 0x141543510 and, since 0.5.0, the seven LoadingFix parts.
  `fl26perf` looks for the `fl26_compcache_install` it knows and turns it into a no-op. On the
  MegaPack's build that line reads `superseded fl26compcache.dll`. On a build it does not know it
  reads `fl26compcache.dll+0x1000 signature mismatch -- NOT superseded (both may hook the same
  sites)`. **With that second line, do not run both.** Either take `fl26compcache.lua` out of
  `sider.ini`, or switch off the overlap here: bits 0, 1, 2, 4, 5, 15, 17, 19
  (`FL26PERF_FLAGS=0xf4f57fc8`) and keep the parts `fl26compcache` does not have. Neither
  combination has been played on 0.5.x.
- **The parts inside `fl26swiss` and `fl26match`** are found by their bytes in the MegaPack's
  forks. A comparison with the 0.5.1-rc19 `fl26swiss` (instructions around each site, no run):
  of four sites, two moved, one changed, one is gone. So on stock DLLs expect bits 16 and 23 to
  report a mismatch and stay out, which is the safe outcome. `fl26clubs` (bit 9) was not compared.
- **The exe parts** depend on `FL_2027.exe` and on what the capacity patches leave, not on the
  world. `fl26perf_game` reads the live layout, so another `fl26caps` is fine as long as the sites
  still carry the expected bytes. `OPT_SEASON_HDR_INDEX` replaces functions that `fl26caps`,
  `fl26hdr255` and `fl26chain` also patch inside (the reason 0.5.0 did not take it): on the
  MegaPack's patch set it installs; on another, check its log line.
- **FL26 (`PES2021.exe` worlds):** not supported. Every address is FL 2027.

## How the MegaPack uses it

The MegaPack is not a Mod Studio build and cannot be installed over one: its world has its own
recipe keys, its `fl26swiss` runs twice (the stock instance and `fl26brasil` as a second one), and
`fl26join`, `fl26chain`, `fl26clubs`, `fl26match`, `fl26regen` and `fl26confgroups` are forks of
0.4.1b. This folder is the one piece of it that does not depend on that world.

In its `sider.ini` the order is `fl26perf_boot.lua`, `fl26gameguard.lua`, `fl26caps_fast.lua`, the
Mod Studio and MegaPack modules, `fl26seasonend.lua`, `fl26trofeus.lua`, `fl26perf.lua`, then the
content modules (kits, stadiums, scoreboards). `fl26compcache.lua` stays in the list and is
superseded at load.

Numbers, all on a Ryzen 5700X3D with the game on NVMe:

| | Before | With it | Measured on |
|---|---:|---:|---|
| Start to main menu | 65.5 s | 23.2 s | 1.0.2, MegaPack Brasil V1 (5,802 clubs, 148,630 players, 1,435 regulations) |
| Database load | 27.8 s | 4.9 s | same |
| New Master League (world generation) | 45.8 s | about 2.1 s | same |
| Load a Master League save | 11.5 s | 4.7 s | same |
| Forward Time, 14 days | 57.7 s | 15.1 to 16.8 s | same |
| Season turn, 29 Dec to 3 Jan | 80.4 s | 7.8 s | same |
| Match loading (Exhibition) | 21.3 s | 15.2 s | same |

Those are from November 2026. The MegaPack CONMEBOL world is several times larger and its own
modules add time, so its totals today are higher (boot to title 36.6 s; a plain Forward Time day
1.2 to 2.1 s). What the later parts bought there: bit 16 in `fl26swiss` was 180 s of the 1 January
turn, bit 26 about 14 s of the same day. The index check on the 177,044 folders takes 1.6 to 3.4 s
in the background with a warm cache; on a hard disk it was estimated in minutes, which is what
bit 22 is for. That estimate was not measured: no idle hard disk was available.

## Build it again

```sh
ZIG=/c/tools/zig-x86_64-windows-0.15.2/zig.exe sh build.sh out/fl26perf.dll
```

`zig cc -target x86_64-windows-gnu -O3 -Wall -Wextra -shared`, zig 0.15.2. A rebuild here gave a
DLL of the same size class with another hash than the shipped one (`71c1d5f1…`); I did not track
down which bytes differ, so take the shipped DLL as "built from this source on 19 December", not as
reproducible. zig 0.16.0, which this repository uses, was not tried.

The offline test of the index (no game needed):

```sh
zig cc -target x86_64-windows-gnu -O2 -Wno-unused-function -o harness.exe test_livecpk_index.c
harness.exe build <cache_dir> <root>\ <root2>\
harness.exe check <cache_dir> <root>\ <root2>\ -q some/file.txt other/file.txt
```

`check` answers each name the way the hook would and compares it with a Sider-like lookup on the
disk; `RESUMO ... diferentes=0` is a pass. Run against this source on a small tree with a missing
root, added and deleted files and a new subfolder: 6 answered by the index, 6 handed to Sider, 0
different.

## How to port a part

What 0.5.0 did with the first seven is the way: take one `install_*` function and its hook, check
its site on your exe, keep its guard or write a stricter one.

- Each part starts at `INST_IF(OPT_..., install_...)` in `fl26perf_game` (or in `fl26perf_boot` for
  the Sider parts). The `install_*` function holds the site address, the expected bytes and the
  replacement; the comment above it says what the original does and why the answer is the same.
- `read_live_layout` shows how the table bases and caps are read back from the patched exe.
- The header of the file lists the parts by wave, with the dates. Comments from December on are
  partly in Portuguese.
- `fl26perf_game` still prints `v1.2.0` in its log line; `fl26perf_boot` prints `v1.2.1`. Same DLL.

## Known limits

- One exe. Nothing here is found by pattern except the three Sider sites and the `fl26swiss`
  match count.
- `cpk.root` pointing at a folder that does not exist used to make the cache stale at every boot
  (an 80 MB rewrite each time); fixed in 1.2.1.
- Career creation in Become a Legend still runs the game's own cubic sort over all clubs
  (`FL_2027.exe+0x152d56b`) after the bar reaches 100%. Not touched.
- Not verified: anything on stock Mod Studio 0.5.x in the game; FL26; a hard disk.

## Licence and credit

Same licence as the repository. Written for the MegaPack Brasil and MegaPack CONMEBOL by BobZ96.
Sider is by juce and nesa24; this only patches it in memory.
