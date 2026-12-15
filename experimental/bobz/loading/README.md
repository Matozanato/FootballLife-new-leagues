# LoadingFix by BobZ96

Powered by FL ModStudio. These four C algorithms come from the integrated performance source. This detached edition replaces live memory access with explicit input ranges, normalized IDs and a cache generation. It has no runtime installer, executable bytes, original game code or third-party loader. The fifth optimization removes waits in the game and has no equivalent in an offline calculation.

## Run the example

From this directory in an x64 Visual Studio Developer PowerShell use a fresh private output directory. Leave assertions enabled.

~~~powershell
New-Item -ItemType Directory ../../loading-test
cl /nologo /W4 /std:c11 test_loading.c /Fo:../../loading-test/test.obj /Fe:../../loading-test/test.exe
../../loading-test/test.exe
~~~

The [synthetic test](test_loading.c) exercises the [source](loading.h) directly. Use one translation unit, one thread and one isolated run per database. Call loading_reset at completion and before reusing a data address for another career.

## Which implementation owns the work?

Matozanato credits BobZ96 for LoadingFix in the [Studio 0.5.0 changelog](https://github.com/Matozanato/FootballLife-new-leagues/blob/modstudio-0.5.0/docs/changelog/changelog-0.5.0.md). Studio reimplemented these changes in fl26compcache. This repository does not copy that implementation. Avoid activating overlapping runtime providers. With the matching Studio version, use the option names in its fl26compcache.off file to disable individual optimizations for diagnosis. Check the Sider log before comparing runs.

| Studio option | BobZ96 mechanism | What to check |
|---|---|---|
| OPT_DB_NOSLEEP | Avoid two repeated waits in the database loader. No standalone algorithm. | Compare elapsed load time separately from frame rate. |
| OPT_TACTICS_BSEARCH | Locate a candidate in a sorted list of 16-byte entries. | The integrated routine samples boundaries and a neighbor. Studio checks ordering. Use tactics_sorted on the entire range before the first lookup and after mutation. If false, scan from the beginning. |
| OPT_PLAYER_LOOP_PREINDEX | For each qualifying competition list add ten per occurrence of a normalized key. | Clear with plb_reset before a batch. Include repeated memberships. Discard the index on failure. The native loop limits use to the owning thread. |
| OPT_ML_CREATE_HASH | Hash club membership during career creation. | The integrated source samples the date and first, middle and last entries. An interior edit can evade those checks. Pass a new generation for any mutation. Studio describes a per-run, thread-specific cache. |
| OPT_ML_CREATE_DUP_HASH | Incrementally index the effective identity and its 16-bit distinguishing field. | Studio 0.5.0 describes a streamlined scan. In this adaptation resolve the effective identity first, then append via dup_insert. Rebuild after deletion, remapping or a change of interpretation. |

Both membership and bonus keys retain the upper 32 and lowest 16 bits. An upper half of zero denotes the shared zero key. Do not use this normalization for arbitrary database primary keys. For duplicate detection, two markers for one identity can be distinct. The stored composite key is incremented so the empty slot remains zero.

Only pass valid aligned arrays. For a short range tactics_lower_bound returns the initial scan position. Continue a linear scan from the result when necessary. The public version adds explicit failure on a full bonus or duplicate index. On failure use the original scan for that batch. Membership falls back to scanning on allocation failure or when the input reaches table capacity.

The tests compare lower bounds against a linear search, detect an interior inversion and check duplicate markers, reset, zero keys and cache invalidation. No loading speed, native correctness, menu behavior or career stability is claimed.
