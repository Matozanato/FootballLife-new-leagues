# Competition host · fl26brasil

Powered by FL ModStudio · [Matozanato and contributors](../NOTICE.md) · BobZ96 extensions · [194 exported functions](EXPORTS.md)

This source edition runs the competition code in a Windows console program. The executable reads a schedule from standard input, registers it through the native grid function and prints the result. You need no game files, Sider, player database or existing career.

**Do not install the offline console build.** The reference host runs as a second instance of the Swiss engine. Executable checks and private sport data have been removed or replaced. Both installation entry points return 9 and DLL initialization rejects loading. Keep the [runtime rebuild](../runtime/README.md) separate. To compile a separate DLL with local inputs, use the [private native build](NATIVE.md).

## Run the complete offline example

Use Windows x64, 64-bit Python 3.11+ and Zig 0.15.2. Run from the repository root in PowerShell. Choose a fresh output directory outside the checkout.

~~~powershell
python -B host/build.py ../zig-0.15.2/zig.exe ../host-qa
~~~

The [builder](build.py) compiles [test_host.c](test_host.c), which includes the actual [host translation unit](src/fl26swiss.c). The synthetic tests run in a separate process. The builder then feeds [the example](../rules/example.json) through the Python adapter and verifies both rows of the C result.

~~~text
regulation,round,home,away,leg
991,1,99001,99003,1
991,2,99003,99001,2
~~~

## Change the league

Write an input file outside the repository using the [adapter schema](../rules/README.md). Keep the move and grid fields. Use your own test keys. This command runs only the schedule through the host. The movement vector belongs to the separate [registration layer](../join/README.md).

~~~powershell
$plan = Get-Content -Raw ../league.json | python -IB rules/rules.py | ConvertFrom-Json
if (-not $plan.schedule) { throw "Review the input" }
($plan.schedule -join ' ') | ../host-qa/host_test.exe --grid
if ($LASTEXITCODE) { throw "Schedule rejected" }
~~~

For a direct four-team example use the following line. Expect two fixtures in round one and two in round two. Replace the last 99004 with 99003 to make one club play twice in round two. The process must reject the plan.

~~~powershell
'991 4 2 4 1 99001 99002 1 99003 99004 2 99001 99003 2 99002 99004' | ../host-qa/host_test.exe --grid
~~~

| Words | Interpretation |
|---|---|
| 991 | Regulation key accepted by br_fixture_reg |
| 4 | Participant count in the low byte. Add 512 for a return leg. |
| 2, 4 | Number of rounds and number of matches |
| Remaining triples | One-based round, home ID and away ID |

[brasil_grid.h](src/brasil_grid.h) builds a temporary grid. It checks participant count, round coverage, pair order and same-round clashes before replacing an existing record. It stores zero-based matchdays and internal positions. The console resolves positions back to IDs and displays one-based rounds and legs. Exit 2 means invalid tokens or arguments. Exit 3 means native registration failed. The portable adapter intentionally accepts fewer pairings than the full host. Keep its limits for general-purpose recipes.

## Trace a continental season

The [qualification parser](src/cq_parser.h) uses a vector of unsigned 16-bit words. Study test_continental in the [example](test_host.c). It uses version 3 and one synthetic ranking to demonstrate the CONCACAF handoff without a real competition list.

1. Write version, main knockout key, preliminary key, edition fill day, both leg days and number of sources. Read the two keys from QA_CCC_KO and QA_CCC_PRE in the host.
2. For each source write regulation, kind, region, capacity and parent. The example uses a normal 28-place ranking with no parent. Version 3 reserves one-based parent references for winner sources.
3. Supply 27 places. Each uses a direct-entry flag, preference count, fallback count, local fallback count, zero-based source index and one-based rank. In version 3 use one preference and zero fallbacks. Five entries must go directly to the next round.
4. At registration, load packed handles into the source. The example shifts synthetic IDs left 14 bits. A pending source yields −1. Invalid input yields zero. A repeated club in place 27 forces a search down to rank 28. Verify that each selected club is distinct.
5. The other 22 clubs form eleven preliminary ties. Require exactly two scheduled matches and no unplayed leg per tie. The winner must belong to that tie. Pair the first five winners with the five direct entrants. The last six winners form three further ties.
6. Use the edition fill as the time origin. With a 365-day year, fill day 300 and first leg day 35, the first leg occurs 100 days after the fill. A snapshot taken on the first-leg date is already too late. The test checks 100 successive year boundaries.

## Find a rule before porting it

| Change | Entry point | What to preserve |
|---|---|---|
| Division and cup keys | [Regulation mapping](src/regulamentos.h) | Distinct positions for paired independent phases |
| State and regional routes | [Regional engine](src/brasil_regional.h), [Verde](src/sorteio_verde.h), [Rio](src/copa_rio.h) | Quotas, exclusions and frozen edition order |
| National cup | [Cup](src/brasil_copa.h), [field](src/brcup_campo.h) | Staggered entry and identity of a restored career |
| International access | [Opening lists](src/abertura_continental.h), [world tournament](src/cwc_nucleo.h) | Priority of explicit places and ranking cycle |
| Scheduling | [Agenda](src/agenda.h), [season guide](../calendar/SEASON.md) | Registered draw, rest window and changes after a late qualifier |
| Career screens | [Selection](src/brasil_selecao.h), [results](src/brasil_resultados.h), [panel](src/brasil_painel.h) | Screen ownership and phase order require independent game testing |
| Persistence | [Save directory adapter](src/fl26savedir.h), [isolated cup checks](../persistence/README.md) | Separate storage per career and edition |

## What changed for publication

The private reference was reconstructed from its development sources. The public edition uses synthetic participant keys, rankings, historical scores and venue coordinates. Ordered field sizes, phase definitions and scheduling algorithms remain visible. The sample country tables are fixtures. Do not treat the synthetic associations as historical results. When adapting them, replace a key consistently across every phase, lookup, qualification source and exclusion. Some regional blocks use contiguous keys and subtraction to compute array offsets. Preserve the entire interval. Packed handles must change together with their underlying keys.

The build includes the 194 source files reachable from the main translation unit. Two adjacent historical headers are excluded from the build. The reference and public console both exercised grid replacement, invalid fixture dates, source readiness, duplicate fallback and the preliminary handoff. The public executable exposed the same 194 function names as the reference DLL. No test established full behavioral equivalence, save migration, UI correctness or native installation. See [the host lifecycle](../native/HOST.md) for those boundaries.
