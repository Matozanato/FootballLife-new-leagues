# Calendar kernel

Powered by FL ModStudio. BobZ96 additions to the competition runtime. Preserve the parent project notices and licenses.

Compile with zig cc -std=c11 -O2 test_calendar.c -o test_calendar.exe and run the executable with assertions enabled. Only the standard C library is needed. No game or external data is loaded.

Before including calendar.h define JANELA_FIM(day) as a transfer deadline predicate that handles negative and out-of-range indices. Merge both teams' bookings and protected fixtures into one 365-byte mask. A nonzero byte means busy. Call brreg_nearby_day with a zero-based nominal index, inclusive bounds, search radius and minimum separation in days. Use values in 0..364 for dates and radius and 1..365 for separation. The unchanged regional search prefers the earlier date on ties and returns -1 when infeasible. The host tries gaps 3, 2 and 1 at radius 4 before falling back to the nominal day. Check the final conflict yourself before committing that fallback. Leap days require mapping upstream.

A draw may fill existing fixtures without adding a booking. Keep one zero-initialized signature per career. At each day check pass ordered competition and draw-key pairs to draws_changed with an accurate buffer capacity. A changed signature signals that the caller should rebuild availability and recheck rest periods. Invalid inputs return zero and leave the signature unchanged. The signature is a change heuristic with possible collisions. This version replaces shared engine state and raw records with a caller-owned buffer. The test uses fabricated keys and a fictional blackout day. It covers invalid counts, stable and changed draws, tie breaking, rest relaxation and year boundaries. It does not exercise the native scheduler, persistence or the full runtime.

## Group fixture regression

From this directory run `cl /nologo /std:c11 /utf-8 test_group_fixture.c` and then `.\test_group_fixture.exe`. The synthetic calendar checks draw changes, match spacing and placement conflicts. The host supplies the real window predicate.

[Audit an exported fixture list](AUDIT.md)

## How many fixture plans fit?

The [registry test](test_grid_capacity.c) uses the current [host grid](../host/src/brasil_grid.h) and substitutes local cells for game storage. Run it with `python -B verify_offline.py` from an x64 developer shell. A historical 96-plan test would stop too early on this revision.

Split fourteen synthetic clubs into two groups of seven. Each group plays three matches per round with one bye. Reverse home and away after seven rounds. Expect 14 rounds of six matches, 84 matches total and no cross-group pairing. Register this plan with 512 different keys. A new key must fail at capacity while a repeat of an existing key must still succeed. This checks the registry and cell writer. The deferred-scheduling callback is stubbed and no real match dates are assigned.
