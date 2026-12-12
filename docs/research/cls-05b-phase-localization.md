# General competition phase localization

## Scope

This change adds world-scoped phase and round localization for Football Life 2027 27.1.2. The canonical CLS-04 catalog contains 82 shared concepts for all 18 supported locales. The builder emits the concrete variants used by supported display paths. Competition names, explicit names, regulation IDs, scheduling, qualification, and gameplay remain unchanged. FL26 is outside the validation scope.

## Implementation

- The existing WESYS writer composes category 0x03a2 phase labels with any Club World Cup entries, using the effective language assets as its input. It checks for missing language files and occupied phase IDs before publishing localized files. Existing phase labels remain available on failure.
- The Swiss module verifies the FL27 lookup signatures and checks a world marker in the loaded string table. It uses the game's current language and retains the existing text when the localized entry is unavailable. The inline standings path uses the full label if it fits, then the compact label, within 15 UTF-8 bytes plus NUL.
- Domestic bindings use split and competition-stage roles from builder metadata. Regional bindings require a typed round, group, half-season, or midseason display role and matching original text. Compound competition names, explicit names, and ambiguous stage roles keep their existing presentation. The catalog includes additional concepts for future verified bindings.

## Validation

Offline validation covered canonical catalog parity, locale coverage, placeholder expansion, byte limits, asset composition, collisions, missing locales, native lookup fallback, and competition-name preservation. The FL27 package preserved existing entries in all 18 locale files, including unrelated categories and Club World Cup strings. The native module built and loaded offline. Promotion play-off naming, split naming, game text, and CWC confederation regressions passed. The optional desktop name-length test was blocked by an unavailable PySide6 dependency. The legacy naming regression's optional game-table fixture was skipped.

In the existing isolated FL27 laboratory, the Europa League Competition Info menu displayed all three qualifying rounds in Spanish. The same menu showed the native Group Stage caption instead of League Phase. The play-offs item was disabled in May. No baseline comparison has established whether that state predates this change. Regional phase screens, other locales, compact standings, calendar and match titles, and in-game fallback have not been validated as part of this evidence.

The lab-specific package verified and supplied domestic play-off IDs from the active world metadata and regulation table. Builder cup plans can omit the final regulation IDs in their home_cups entries, so equivalent domestic play-off metadata from a fresh Build remains an open integration check. Source references with unclear display ownership or sporting meaning remain unbound.
