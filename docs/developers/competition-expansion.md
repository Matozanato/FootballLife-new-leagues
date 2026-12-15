# Proposal for native competition expansion

[Review the implementation, eight patches and tests in this PR](../../experimental/bobz/README.md)

This is a design review for FL Mod Studio maintainers. It leaves the builder, runtime and existing worlds unchanged. The [reference implementation](https://github.com/BobZ96/BobZ-Expansion/tree/fe7076b9fdc00ef3c49c0a951632dc1561c046f3/studio050) adapts the BobZ96 expansion work to Matozanato's FL Mod Studio 0.5.0. The goal is to let recipe authors describe larger pyramids using Studio itself, without requiring a particular football database.

## Start with a reproducible boundary

Run the following from the Studio root with Python and assertions enabled.

~~~text
python -B tools/test_competition_id_roundtrip.py
~~~

The [test](../../tools/test_competition_id_roundtrip.py) writes every representable competition ID into the middle of three synthetic records for each of Competition, CompetitionRegulation and CompetitionEntry. It checks the adjacent records, rewrites a high ID with a low one, rejects both invalid boundaries and restores the original mode. No installation, executable, game tables or personal saves are required.

On 0.5.0 the narrow bound is 256 and the wide bound is 1024, both exclusive. The prototype keeps the narrow bound and raises the wide one to 4096. Record storage alone cannot prove runtime support. A six-bit order plus a twelve-bit competition ID needs eighteen bits. Every consumer that sorts or compares the packed value must agree on its width. For instance IDs 1 and 1025 with the same order collide after truncation to sixteen bits. Sorting and duplicate detection need independent tests before enabling the wider range.

## Proposed integration order

1. **Keep the default profile.** Introduce an opt-in capacity profile only when the builder and all required runtime consumers support it. Preserve the existing emblem-only reservations, including 145, and batched writes. Reject a mismatched profile before generating output. Test boundaries 255, 256, 1023, 1024, 4095 and 4096 independently of regulation keys.
2. **Give one module ownership of each division exchange.** Keep Studio's lower playoff result. Reconcile the pair only if Join has not already moved it. For two divisions of eight, promote three and relegate one. Require ten and six distinct members, the same combined set and no changes on replay. Test a missing winner and a winner already promoted by the table.
3. **Separate late registration from promotion.** Write each four-team field before opening its one-use admission flag. A repeated callback must not exchange the divisions again. Preserve the regional routes and optional world directives when no extension is present.
4. **Check reloads before advancing a knockout draw.** Exercise both periodic and manual retry paths. Compare a continuous season with a cold reload and an A to B to A switch in the same season. After the draw is stored, require the same participants, round keys, opponents, dates and results. Repeat through two rollovers in Master League and Become a Legend.

## Evidence and decisions for review

The fork reports offline checks for the eight source deltas, Lua parsers, a synthetic pyramid and a native promotion-chain build. Its [season procedure](https://github.com/BobZ96/BobZ-Expansion/blob/fe7076b9fdc00ef3c49c0a951632dc1561c046f3/calendar/REPLAY.md) identifies the remaining in-game checks. The port has no independent gameplay sign-off. Runtime source is isolated under experimental/bobz. No production module loads it by default. No game data or binaries are included.

Would maintainers prefer a separate opt-in profile or an extension of the current wide mode? Which module should own the final participant list when a playoff and late registration coincide? Each change can be reviewed independently after these interfaces are agreed.
