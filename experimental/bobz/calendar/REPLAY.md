# Can the same season survive a redraw and a reload?

Powered by FL ModStudio. This exercise uses the BobZ96 [calendar auditor](AUDIT.md), [season examples](SEASON.md) and [cup store](../persistence/README.md). It runs offline with temporary synthetic data. The second half gives acceptance criteria for a separate native trial. No save or runtime is required for the exercise.

## 1. Distinguish a clash, a rest violation and a call-up

Open PowerShell in the repository root with Python 3.10 or later. Club 1 appears in two pending fixtures. Its fictional participant also represents XAA on February 29. Keep calendar indices 7 and 65543 intact even though both end in the same 16 bits. Change only the date of the second match for the first three trials.

~~~powershell
Push-Location calendar
@"
from test_audit_calendar import CalendarTest, match

trial = CalendarTest("test_collision")
trial.setUp()
try:
    for day in ("2044-02-29", "2044-03-01", "2044-03-03"):
        rows = [match(7, 1, 2), match(65543, 3, 1, day)]
        report = trial.audit(rows)
        print(day, report["partidas_unicas_com_times"],
              report["linhas_sem_participantes_ou_data"],
              len(report["colisoes_mesmo_time_e_data"]),
              len(report["possiveis_conflitos_clube_selecao"]))
    rows = [match(7, 1, 2, "2044-03-06"), match(65543, 3, 1, "2044-03-03")]
    report = trial.audit(rows)
    print("final", report)
finally:
    trial.doCleanups()
"@ | python -B -
Pop-Location
~~~

The first three lines give the second date, unique games, skipped rows, club collisions and possible call-up conflicts. The last line prints the complete report for the revised pair.

| Dates in 2044 | Unique | Skipped | Collisions | Call-up risks | Decision under a three-day minimum gap |
|---|---:|---:|---:|---:|---|
| Feb 29 and Feb 29 | 2 | 0 | 1 | 1 | Reject both bookings together |
| Feb 29 and Mar 1 | 2 | 0 | 0 | 1 | Only one day apart |
| Feb 29 and Mar 3 | 2 | 0 | 0 | 1 | Gap passes. Review the first fixture against XAA |
| Mar 6 and Mar 3 | 2 | 0 | 0 | 0 | Pass for these two fixtures and this international date |

The last result also reports one international fixture and a peak of one club match per day. A move to March 1 illustrates why the collision counter alone cannot enforce rest. The example deliberately reverses match order in the final pair. If round order is binding, reject that move and try later dates in order. Only move unplayed fixtures. Repeat the audit over the entire affected schedule, including adjacent editions.

The auditor reads civil dates. The [placement routine](group_fixture.h) has 365 slots. Preserve February 29 in the audit and explicitly resolve the leap-day policy before translating to slots. Mapping leap day and March 1 to one index would invalidate the comparison.

## 2. Check which field returns after a reload

Run the developer PowerShell block in [SEASON.md](SEASON.md) with assertions enabled. The [store test](../persistence/test_store.c) uses a separate fictional 2042 edition. The final PASS covers these observations in sequence.

| Intervention | Expected observation | If it fails |
|---|---|---|
| Request the edition before providing membership, then provide membership without a file | Return -1 then 0 | Check readiness separately from missing evidence |
| Save field A, advance a day, then change the timeline on the same day | Open state survives the day advance and resets on the timeline change. Round markers return to -1000 | Check the timeline guards before daily early returns |
| Save a newer field B with the same pyramid | First ID 2001 without opening evidence | Check write times and directory isolation |
| Supply A's opening while B is newer | First ID 1001 | Check that all 36 saved opening IDs are available |
| Remove B and flip the last byte of A | File read and restore both fail | Reject damaged evidence before consuming cached state |
| Supply A through the one-use handoff with no files | First restore succeeds, next restore fails | Check that the handoff was consumed |

## 3. Collect evidence across two season boundaries

For a future authorized disposable native trial, keep separate career A and B directories. Use the same division membership and different earned qualifiers. Repeat in Master League and Become a Legend where the relevant fixtures exist. Record unsupported modes separately. Keep all captures private.

1. At the close of year Y record the ordered qualifiers and ranks for Y+1. Capture the opening after the draw and again after the first result. Keep an independent copy of each checkpoint and its matching sidecars.
2. Follow A continuously into Y+1. Record the opening, round keys, opponent pairs, dates and played results. Treat this path as the comparison baseline. Check eligibility independently against the closing field.
3. Compare a cold reload of A with a same-process A to B to A switch on the same calendar day. Before a fresh draw, compare earned membership and ranks. After a stored draw, also compare its opponents, dates and results. A fresh randomized draw can legitimately differ.
4. Trigger the next draw. Rebuild reservations, count each expected round once, check leg order and spacing, and rerun the occupancy audit. An empty report with skipped rows is inconclusive. Compare the unique count with the expected fixture count.
5. Repeat at Y+2 with changed qualifiers. A reused opening, lost result, duplicate round or unexplained field substitution fails the trial. Record the first differing checkpoint and provider version.

The offline exercises leave native timeline detection, regional persistence, actual draw callbacks and playable multi-season continuity unverified.
