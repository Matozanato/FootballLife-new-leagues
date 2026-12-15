# Scheduling a season and restoring its cup field

Powered by FL ModStudio. The BobZ96 extensions build on the work of Matozanato and the FL Mod Studio contributors. See [attribution](../NOTICE.md).

When a draw assigns opponents to an existing fixture, the number of fixtures can stay constant while a club acquires a second match on the same day. A scheduler that watches only the row count misses this conflict. Loading a career adds a second problem. Two careers in the same season can have different qualifiers, even with identical divisions.

The public examples isolate these problems. They do not open a career. The native calendar writer, save reader, regional sidecar and reference fields remain outside these examples.

## Reproduce both examples

Open an x64 Visual Studio developer PowerShell at the repository root. Keep assertions enabled. The following commands build in a new temporary directory. The persistence test creates its own directory there and removes its synthetic files on success.

~~~powershell
$source = (Get-Location).Path
$scratch = New-Item -ItemType Directory -Path (Join-Path $env:TEMP ([guid]::NewGuid().ToString()))
Push-Location $scratch.FullName
try {
    foreach ($unit in 'calendar/test_calendar','calendar/test_group_fixture','persistence/test_store') {
        $name = Split-Path $unit -Leaf
        cl /nologo /std:c11 /utf-8 "$source/$unit.c"
        if ($LASTEXITCODE) { throw "Build failed for $name" }
        & ".\$name.exe"
        if ($LASTEXITCODE) { throw "Test failed for $name" }
    }
} finally {
    Pop-Location
}
~~~

Expect `calendar OK`, `133225 placements passed` and a PASS line ending in `corruption, handoff`. The placement sweep covers every pair of nominal day and existing match day in a 365-day year for one synthetic scenario. It cannot establish that every possible league calendar is feasible.

## From a draw to a proposed date

1. Keep an ordered list of regulation and draw completion keys. Call [draws_changed](calendar.h) with a separate signature per career. Rebuild bookings when it returns true, when a fixture moves or when a career loads. The hash does not include every opponent or booking. Validate the input count separately because invalid input also returns false.
2. Define `JANELA_FIM(day)` before including [group_fixture.h](group_fixture.h). The predicate must accept out-of-range arguments because the search checks transfer deadlines before bounds. Translate dates to indices 0 through 364. Handle leap days and rest across the year boundary in your adapter.
3. Supply all other scheduled fixtures, excluding the one being moved. The helper marks a day busy if either participant appears on either side. Supply a separate 365-element reservation mask for protected rounds. A reservation imposes the same rest margin as a match. A deadline blocks just the candidate day.
4. Call `place_group_fixture` with today, the latest permitted day, radius 4 and gap 3. Search the entire radius at each gap before trying a smaller gap. A gap of 3 leaves two whole days between matches. Equal offsets favor the earlier date.
5. Commit only resolved placements. Update both clubs' bookings before placing the next fixture. Recheck earlier decisions if opponents change. This greedy search gives no global optimum.

| Result | Interpretation | Caller action |
|---|---|---|
| Resolved, gap 3 | Normal rest preserved | Reserve the proposed day |
| Resolved, gap 2 or 1 | Rest shortened, possibly to consecutive days | Record the exception and enforce any stricter competition rule |
| Unresolved, day nonnegative | Search exhausted, nominal date returned | Hold the match for replanning, even if the date looks valid |
| Unresolved, day negative | Invalid input | Fix the records or bounds before retrying |

### Trace the synthetic group test

In [test_group_fixture.c](test_group_fixture.c), the nominal day is 11, day 10 closes the transfer window and a new opponent is booked on day 12. Day 9 wins at gap 3. Protect day 9 and day 15 wins instead. Cap the search at day 14 and gap 3 becomes impossible. At gap 2, day 14 is closer to day 11 than day 7. Lower the cap to day 13 and day 7 wins. This last pair distinguishes nearest-day selection from choosing the first valid date in chronological order.

### Additional behavior in the private host

The group scheduler reads both clubs' bookings beyond the search radius by the rest margin. Its final fallback returns the nominal date even on exhaustion. The public wrapper exposes that ambiguity through the unresolved flag.

The regional two-leg search in `brreg_spaced_legs` uses stricter rules. For each candidate first leg, search for the return leg no earlier than the first leg plus the required gap. If that fails, try another first leg before committing either. The cup reservation routine protects round dates from the first phase that either club enters through subsequent phases. Rebuild that mask when qualification changes. These host routines are described here for implementers. The public single-match test does not execute them.

## Crossing a season boundary

The native day counter treats a backward jump of more than 182 days from day 300 or later as a new year. Other backward movement increments a timeline counter and resets career markers. This heuristic can miss a same-day save switch or mistake a large rewind for January. An adapter with explicit load notifications should invalidate the career context on every switch, including a switch to another save on the same date.

| Event | State to refresh |
|---|---|
| New season | Rebuild division membership after [registration](../join/README.md), then calculate the pyramid fingerprint and restore the earned cup field |
| Rewind or career switch | Refresh the timeline, clear draw signatures, rebuild bookings and invalidate cached rounds |
| Ordinary forward day | Preserve existing round markers and check for changed draws |

In [cup_store.h](../persistence/cup_store.h), call `brcup_begin_season` with the season year and day after updating the timeline. A different year, backward day or changed timeline clears the cup cache. Run `sd_check_timeline` and `cq_check_timeline` before trusting the respective round markers. The [test host](../persistence/test_store.c) increments the timeline explicitly. It does not test detection by the game.

### Recovering the field

Call `brcup_restore_edition` after the divisions are available. A matching in-memory handoff takes precedence once. Otherwise the reader checks candidate files against the season and pyramid, filters by opening-round membership when available and selects the newest matching write. The selected field includes the participants and their ranks. See the [storage contract](../persistence/README.md).

| Return | Next step |
|---|---|
| 1 | Use the restored field to rebuild cup reservations before placing regional games |
| 0 | No matching field was recovered. Keep qualification unresolved and look for the matching sidecar |
| -1 | Check division readiness and the save-directory adapter before retrying |

Keep each career and its sidecars together. Equal timestamps, copied files and identical pyramids can make file selection ambiguous. A digest checks integrity but cannot identify the owning career. The private host can fall back to a reference field. That cannot prove which teams qualified in a specific save.

## What would establish native compatibility?

In a separate disposable test environment, compare a season transition with a cold reload and a same-process rewind. Capture the opening field, ranks, entrants per phase, two-leg spacing and each club's bookings before and after. Repeat with two careers sharing divisions but different qualifiers. Check that each round appears exactly once, played results remain intact and the next draw triggers another conflict check. These remain native acceptance criteria. The offline tests alone cannot certify a playable career.

Continue with the [four-case replay and two-season acceptance procedure](REPLAY.md).
