# FL26Perf | BobZ96

Powered by FL ModStudio. Experimental Windows x64 source for a specific FL27 stack. The [portable LoadingFix examples](../loading/README.md) are the starting point for comparing algorithms without local binaries. Studio 0.5.0 already handles overlapping work. Read the [compatibility notes](../ENGINE.md) before selecting a provider.

## Rebuild privately

Use Python 3.11+ and Zig 0.15.2 on Windows x64. From this directory, supply your own authorized input copies. Choose a new output directory outside the repository and any game installation.

~~~powershell
python -B build.py ../../inputs/FL_2027.exe ../../inputs/sider.dll ../../inputs/fl26swiss.dll ../../tools/zig.exe ../../perf-private
~~~

[build.py](build.py) checks three whole-file SHA-256 digests before writing anything. Each of 57 markers in [the template](fl26perf.c.in) selects a file, byte offset and mask. A b keeps a byte and x represents a wildcard. The generator formats arrays, escaped literals or search strings, builds a DLL and runs a separate test executable. Keep the generated C, DLL, test executable and inputs private. A mismatch means the input is unsupported. Do not relax the check.

Expect FL26Perf synthetic checks passed. [The test](test_perf.c) checks a year boundary, the date sentinel, a CRC reference and a search across a block boundary with the scalar path and AVX2 when available. It never calls the runtime installer. The date calculation models 365 days per year. Do not use it as a Gregorian calendar.

## Runtime boundaries

| Entry point | Work | What to check |
|---|---|---|
| fl26perf_boot | Initializes early providers and selects CPU paths. | Capture logs before capacity changes. |
| fl26perf_apply_caps | Reads local capacity changes. | Compare expected and actual counts. Stop on a mismatch. |
| fl26perf_game | Selects engine operations by flag, including tactics search, date arithmetic, competition indexes and team caches. | Check requested versus installed operations. Recheck cache results after changing seasons. |
| fl26perf_set_match | Signals match state for frame limiting. | Check both match entry and return to menus. |

See [Lua loaders and fallback behavior](LOADERS.md). The public template omits retired match and Swiss signature branches while retaining the Swiss match counter. It does not reproduce a historical DLL byte for byte. External fast-forward behavior is outside this package.

For a future isolated trial use identical synthetic fixtures and the same save copy for each run. Compare an unmodified baseline with one provider at a time. Record startup time, menu frame times and season transitions separately. Reject any run with different competition membership, stale results or a failed save reload. No runtime speedup or compatibility claim follows from the build.
