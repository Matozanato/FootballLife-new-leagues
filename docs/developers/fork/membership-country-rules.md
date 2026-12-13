# Country rules and league membership

The previous membership guard rejected any non-empty `country_rules` list in a recipe with an active batch. The validated Brazil/Germany fixture reproduced that rejection with Argentina enabled, even though neither move used an Argentine league or cup.

Build binds and applies membership before writing league tables and deriving cup fields. It captures effective rosters after ordering and again after retained rows are restored, when applicable. The country modules run later on the staged tables and world file. Overlap matters because those hooks can replace regulations, clear participant rows or rewrite positional qualification without rerunning membership.

## Dependency and compatibility matrix

Each domestic scope below is deliberately country-wide. The relevant scripts select familiar league names, compile additional phases and cup rules, and consume existing entries or plan team IDs for seeding, reserve links and runtime exchange. The check also guards the listed fixed shipped IDs in modded databases where the country label could differ.

| Rule | Audited ownership and dependencies | Membership compatibility |
| --- | --- | --- |
| `argentina` | LPF and the Argentine zones, phase regulations, knockouts, promotion and promedios. Reuses Copa Argentina and Supercopa tables and removes their original entry lists. Emits LPF qualification, Santa Fe phases and cup data. Reads the regional directives seeded by Uruguay. The standalone `sud_field` helper mentions Brazil, Chile and Colombia, but has no caller in the active `apply` path. | Protect Argentina, league 22/30, cup 49/59 and super cup 79/92. Brazil Série B and Germany are disjoint from this declared scope. |
| `uruguai` | Primera, Segunda, C/D and OFI phases and seeding. Builds Copa AUF, OFI cups and national selections, seeds the shared regional directives and writes Uruguay's qualification routes. Selection squads can read affiliated club player assignments. | Protect Uruguay. Its role as the regional initializer does not give it ownership of every downstream league. |
| `paraguai` | Primera, Intermedia and lower-tier phases, Pre Copa, Paraguay cups, Interligas and promedios. Composes shared regional directives and uses the Uruguayan OFI/Copa Nacional winner for Copa San Isidro. | Protect Paraguay and its Uruguay dependency. |
| `peru` | Liga 1 halves and playoffs, Liga 2/3, Copa Perú, departmental lanes and national cup phases. Emits regional exchange and Peru's continental entry routes. | Protect Peru. |
| `venezuela` | FUTVE halves, quadrangulars, finals, lower tiers and reserves. Generates Copa and Supercopa fields, then redirects the appropriate Libertadores and Sudamericana routes. | Protect Venezuela. |
| `bolivia` | División Profesional, department rosters, Copa Simón Bolívar and Copa Bolivia. Writes promotion geography, phase/cup fields and Libertadores/Sudamericana routes. | Protect Bolivia. |
| `colombia` | Annual and half-season regulations, lower tiers and regional rounds. Replaces Copa BetPlay and Superliga regulations and entries, and redirects the annual qualification sources. | Protect Colombia, regulations 119/168/169, and cup records 123/126 and 124/131. |
| `equador` | Serie A/B, Ascenso stages, C/D and reserves. Changes relevant regulation links, builds domestic cups, and retargets qualification through Ecuadorian cups and playoffs. | Protect Ecuador. |
| `chile` | Shipped Liga de Primera, lower-tier geography and roster sources, Copa Chile, Copa de la Liga and Supercopa. Replaces the shipped Copa Chile regulation/entries and redirects Chile's qualifying places. | Protect Chile, league 23/67 and cup 56/68. |
| `conmebol` | Shared continental calendar and qualification processing. The early squad fill walks all authored league places, beyond South America. The late pass also assigns Interligas selection data, emblems and crests. | Keep South American, authored-league and explicit access endpoints guarded. A shipped-only batch outside CONMEBOL with resolved confederations and no explicit access on those endpoints can coexist. |

The planner checks every selected rule against the entire batch. It declines unknown rule names, unresolved country scopes and protected endpoints or domestic cup IDs. A successful check preserves the existing country-rule execution order and the modules' own validation and package prerequisites.

## Before publication

For an active batch, Build checks that the staged roster order and Team IDs agree with the captured effective membership. With country rules present, it also compares the before/after competition, regulation and entry records for the affected leagues, domestic cups in the touched regions, and other fields containing moved clubs. It checks relevant league, phase and positional access directives, including continental entry and alternate tokens. A failure stops the staged Build before its destination or live world is replaced.

The offline regression fixture for a full real hook uses a shipped-only French batch with the shared CONMEBOL rule. The Brazil/Germany fixture covers the Argentina planning case. A runtime candidate should combine that production fixture with the complete released Argentina package and its required earlier Uruguay initialization, with the shared `conmebol` rule excluded from that first candidate because it owns part of the fixture's membership surface. Build the combined recipe and its control successfully before seeking separate approval for a new FL27 profile. Compare opening league and cup fields, native exchange and post-rollover reload with Phase 2B.

Split, regional and youth endpoints retain their existing guards. Membership worlds still take the full Build path for renames. This change uses the released native rules and has no UI or recipe schema changes.
