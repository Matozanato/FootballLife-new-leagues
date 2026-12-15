# FL26PK32Fix and the repeated goalkeeper

**BobZ96 and Pedro Mendes** | Compatibility research for Football Life 2027 | Powered by FL ModStudio

## Has Studio 0.5.0 replaced this fix?

**The duplicate-key case still differs.** The [Studio 0.5.0 lookup by Matozanato and contributors](https://github.com/Matozanato/FootballLife-new-leagues/blob/c0b8844463ea6c64b86bb08c20e335d2a6db030b/tools/native/fl26match.c#L957-L988) supports extended arrays. For a key whose word is 65535, it can consult an ID-only index or scan from the start. Two career records can have the same ID. The choice then matters.

| Synthetic request | Studio 0.5.0 with a populated map | FL26PK32Fix |
|---|---|---|
| ID 501, word 65535, matching records at 21 and 65536 | Slot 21 | Slot 65536 |

The [comparison](compare_studio.c) invokes the original pl_fill and pl_key directly on a fabricated array. It does not establish which providers are active in a particular installation. Earlier project variants used a standalone module or a replacement match library. The [match allocator changes](../runtime/README.md) address competition match identifiers. Those changes alone do not establish a player lookup fix. Check each newer provider with this case before treating the compatibility layer as redundant. Never stack two replacements for one lookup.

## Why a goalkeeper can appear repeatedly

A squad can refer to an extended key while the match context contains the ordinary word for the same ID. If the context search cannot match the pair, its default slot is the first home player. A whole lineup can then appear to be one goalkeeper.

1. For an ordinary word, walk indices separated by 65536 and check the ID. On a miss search the exact pair before an ID-only fallback.
2. For word 65535, check slots starting at 65533 for that word and ID. Cache candidates in a separate table and recheck the live record on each hit. Missing IDs are not cached. A low record is a fallback only after the extended search fails.
3. In the match context, search two sides of 40 slots for an exact match. Retry by ID before falling back to the first home slot. The second pass cannot disambiguate two equally plausible copies.

## Reproduce without game files

From the BobZ checkout root use Windows x64 and an x64 Visual Studio Developer PowerShell. Output paths below should be unused.

~~~powershell
cl /nologo /std:c11 /O2 /Fo../test_pk32.obj /Fe../test_pk32.exe pk32/test_pk32.c
../test_pk32.exe
~~~

Expect FL26PK32FIX_SELFTEST_PASSED. The [test](test_pk32.c) checks the 65532 boundary, slots 65533 and 65535, duplicate IDs, stale cache entries, a previously absent record, null and dummy results, and context slot selection. The standalone direct-index helper assumes the caller has allocated every ordinary slot and a dummy entry. Do not pass a smaller array.

For the comparison, use Zig 0.15.2 and an independent clean Studio checkout at the pinned revision. This only needs the source file from that project. The generated executable is private.

~~~powershell
git clone --branch modstudio-0.5.0 --depth 1 --config core.longpaths=true https://github.com/Matozanato/FootballLife-new-leagues.git ../studio050
if ((git -C ../studio050 rev-parse HEAD) -ne 'c0b8844463ea6c64b86bb08c20e335d2a6db030b') { throw 'Wrong revision' }
zig cc -O2 -I../studio050/tools/native pk32/compare_studio.c -o ../compare_pk32.exe
../compare_pk32.exe
~~~

The expected output reports 21 and 65536 respectively. A changed result requires reviewing the pinned source and the assumed record layout. The [lookup core](pk32_lookup.h) retains the original decision functions with caller-supplied parameters and alignment-safe key reads. This edition omits installation code, executable signatures, protected input files and binaries. These tests establish offline behavior only. They do not certify the Game Plan screen, concurrent updates or compatibility with later Studio revisions.

## Build a private Studio 0.5.0 provider

Use the clean pinned checkout above, Python 3.11+ and Zig 0.15.2 on Windows x64. Run from the BobZ Expansion root with a fresh sibling directory outside both repositories and all installations.

~~~powershell
python -B pk32/integrate.py ../studio050/tools/native/fl26match.c ../tools/zig.exe ../pk32-private
~~~

[The builder](integrate.py) normalizes CRLF and checks the full Studio source SHA-256 before applying three insertions to a private copy. It includes the joint BobZ96 and Pedro Mendes lookup core, copies the verified Studio capacity at initialization and asks for an exact overflow match after the Studio null checks. A miss returns control to the existing Studio lookup. Only word 65535 enters the new branch. Matozanato and contributors retain attribution for the underlying Studio provider. Keep generated sources and binaries private.

[The integrated test](test_integrated.c) initializes the synthetic capacity and null sentinel directly. It calls the modified Studio pl_key, expects the extended row twice, checks ordinary and empty keys, clears the extended row to force fallback, then restores it. Expect "Studio + PK32 lookup passed" and fl26match.dll after successful compilation. A source mismatch requires a new review of layout and insertion points. Keep the digest check enabled.

This experiment builds one provider, without installing it. Never combine providers for the same lookup. The historical standalone installer, match-context routing and dummy helper are outside this integration. No result here certifies the runtime initialization path, concurrent writes, Game Plan screen or a career reload. A future isolated trial should compare lineup identity before and after reload and check both sides in Game Plan.
