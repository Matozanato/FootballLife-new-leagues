# BobZ competition engine for upstream review

Powered by FL ModStudio · [Proposal](../../docs/developers/competition-expansion.md) · [Component status](COMPONENTS.md) · [Attribution](NOTICE.md) · [Third-party notices](THIRD_PARTY_NOTICES.md)

This directory contains the source implementation for review. Studio's production code does not import it. The [0.5.0 port](studio050/README.md) targets commit c0b8844463ea6c64b86bb08c20e335d2a6db030b. All paths below are local to this pull request. The earlier reference build remains in its own directories to make the development history and different toolchain requirements explicit.

## Eight patches to review for 0.5.0

| Patch | Review question |
|---|---|
| 1 · [Capacity](studio050/capacity.patch) | Do the readers, format checks and sort consumers agree on ID width while preserving reserved keys? |
| 2 · [Swiss](studio050/fl26swiss.patch) | Do periodic updates and the manual retry both restore draw state before advancing? |
| 3 · [Clubs](studio050/fl26clubs.patch) | Can tier and division mappings be optional for existing worlds? |
| 4 · [Competition table](studio050/fl26comptab.patch) | Do extra menu views preserve league slots and their order? |
| 5 · [Confederation groups](studio050/fl26confgroups.patch) | Are localized names independent of group membership? |
| 6 · [Player generation](studio050/fl26regen.patch) | Are new-generation flags off until explicitly enabled with a compatible provider? |
| 7 · [Promotion chain](studio050/chain.patch) | Does a playoff change exactly one place while respecting a pair already moved by Join? |
| 8 · [Match](runtime/fl26match.patch) | Does the matching allocator support the extended range? The Lua input is unchanged between revisions. |

The [preparation script](studio050/prepare.py) selects these eight files. The seven other patch files in capacity, chain and runtime are for earlier pinned revisions. Never apply all patch files recursively.

## Trace one season through the code

1. [Generate a synthetic pyramid](WORLD.md) and [audit the tables](capacity/AUDIT.md). Follow the [generator](capacity/pyramid.py) from competition ID to regulation and entry.
2. Inspect the [registration implementation](join/src/fl26join.c) and [competition host](host/src/fl26swiss.c). Use the [export map](host/EXPORTS.md) to locate the provider for each call. The [host lifecycle](native/HOST.md) explains the order of operations.
3. Compare the [regional rules](native/BRAZIL.md), [ten country guides](countries/README.md) and [national routes](national/ROUTES.md). [Qualification](native/brasil_qualificacao.h) and [cup logic](native/brasil_copa.h) have separate inputs.
4. Review [grid allocation](calendar/README.md), [cup persistence](persistence/README.md) and the [reload checklist](calendar/REPLAY.md). Then check [movement](chain/README.md) and [late admission](join/README.md) against the next season's field.
5. Review optional adapters separately. [Career](career/README.md), [PK32](pk32/README.md), [generation](regen/README.md), [performance](performance/README.md) and [loading](loading/README.md) have distinct dependencies. Their presence does not enable them.

## Run offline without a game

Use a trusted checkout of the PR and a separate Studio clone containing the 0.5.0 tag. From the PR checkout root, export just this directory to an empty folder. This keeps the original examples' relative paths valid. The following PowerShell example requires Git, tar, Python 3.11+, MSVC x64 and the Zig versions indicated. Choose a fresh parent directory on each run.

~~~powershell
$work = Join-Path $env:TEMP ([guid]::NewGuid().ToString())
$source = New-Item -ItemType Directory -Path (Join-Path $work BobZ-Expansion) -Force
git archive --format=tar --output="$work/source.tar" HEAD:experimental/bobz
tar -xf "$work/source.tar" -C $source.FullName
Set-Location $source.FullName
python -B verify_offline.py
~~~

Expect ten Python suites and eleven C programs. [The introductory lab](LAB.md) also has [Portuguese](LAB.pt-BR.md) and [Spanish](LAB.es.md) editions. For the next steps install the [Python dependencies](studio050/README.md), place a trusted clone at ../studio050 and use the actual paths to both compilers.

~~~powershell
python -B runtime/compare.py ../studio050 --studio050
python -B studio050/prepare.py ../studio050 ../private050 --zig16 ../zig-0.16.0/zig.exe
python -B host/build.py ../zig-0.15.2/zig.exe ../host-test
~~~

The second command checks the exact patch inputs, compiles the Lua modules, exercises synthetic records and builds the native chain. The third builds a separate offline host test. Neither runs the game. See [host instructions](host/README.md) and [the roadmap](ROADMAP.md) before drawing conclusions from these tests.

## Scope of the evidence

This review tree is based on BobZ Expansion fe7076b. It omits the fork's artwork, release presentation, audio tools, scoreboard utility and Git-specific publication checks. The synthetic test runner here therefore excludes the audio suite. The competition sources, patch contents and test fixtures remain intact. Private templates deliberately require locally authorized inputs for native builds. No world database, game executable, private save or compiled runtime is supplied.

The earlier binary comparisons in [the matrix](COMPONENTS.md) concern the original reference stack. Only the explicitly named patches and tests were ported to 0.5.0. A full playable installation, runtime ABI compatibility and multi-season behavior still require separate review.
