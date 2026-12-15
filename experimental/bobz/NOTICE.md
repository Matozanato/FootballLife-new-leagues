# Changes and attribution

BobZ96 adapted the generator, Lua integrations and promotion chain for [Studio 0.5.0](studio050/README.md). Matozanato and the original contributors retain credit for the base, including its youth system, regional routing, batch writer, group handling and playoff logic.

BobZ96 developed FL26Perf and LoadingFix. BobZ96 and Pedro Mendes jointly developed FL26PK32Fix. The comparison harness requires a separate Studio checkout. ML_FastForward and anthem_jacket are external and excluded.

Powered by FL ModStudio

Matozanato and the FL Mod Studio team maintain the [parent project](https://github.com/Matozanato/FootballLife-new-leagues). This branch distributes source changes and examples against the upstream project. Existing history remains reachable. LICENSE and LICENSE-MIT are preserved. The [upstream license](https://github.com/Matozanato/FootballLife-new-leagues/blob/main/LICENSE) requires free distribution, preservation of branding and notices, and disclosure of changes. Previously MIT-licensed portions retain their terms.

BobZ96 contributed the regulation slot logic, offline adapter, profile planner, tests and engineering notes. Upstream independently implemented the optimizations inspired by LoadingFix. Sider by Juce is an external runtime. Crow (KonEllin) are credited in prior fast-forward research. No Sider or fast-forward implementation is distributed here.

## Native rules and capacity source

The release includes BobZ rules extracted from fl26brasil, fl26join and the continental and country extensions, the capacity generator changes and examples invoking upstream tools. See native/README.md and countries/README.md for source boundaries. The format reader is adapted from Matozanato's pesdb and fl26world. The upstream source is pinned in capacity/README.md. The example host, digest checks, synthetic identifiers, documentation and portability changes were prepared for this distribution.

The runtime additions derive from Matozanato and the FL Mod Studio contributors. BobZ96 adapted the match allocator and ported upstream POST_FNS (ed095ed) to the 0.4.1b binary layout, adjusted the Swiss grid and extended the selectors, registration, player generation, competition loader, calendar and cup persistence. Nissin contributed foundational Brazilian competition work. The original six Lua deltas target 1da8ac5a5afe6b4e8514bfa8ef13d61715163bb3. Original binaries and private world data must be supplied separately.

BobZ96 contributed the append-only database checks and the offline international club tournament simulator. The reader in capacity/formato.py is adapted from Matozanato’s MIT-licensed pesdb and fl26world at 6501935. The public tests use synthetic inputs.

The database comparison utility uses synthetic inputs.

The offline host is derived from the Matozanato FL Mod Studio Swiss engine with BobZ96 competition extensions and contributions from Nissin (nissindiaz, #147). The public edition replaces protected data and executable signatures, disables installation and provides a synthetic test program. The original filename fl26swiss.c is retained for source continuity. Powered by FL ModStudio.

The optional private build binds the host to locally supplied inputs. Its field manifest stores offsets, lengths and digests. The replacement routines implement the result strip, slot and table checks, squad guards, panel widths, transfer window and tournament access changes. No original game binary or generated source is distributed.

BobZ96 adapted the Studio chain and guards by Matozanato and added career selectors, ceremony routing, display year and body part resolution. See [chain](chain/README.md), [career](career/README.md), [year](year/README.md) and [body](body/README.md). Powered by FL ModStudio.

BobZ96 contributed the career roster duplicate check and its Lua integration. The public builder reconstructs version checks from a verified local input. No player records or generated module are included.
