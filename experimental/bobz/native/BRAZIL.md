# Brazil · state leagues and regional cups

Powered by FL ModStudio · BobZ96 · [National pyramid and cup](README.md) · [Continental access](../countries/README.md)

A club can participate in a state league even if it has no national division. Keep the state table, national membership and cup qualification as three distinct lists. Joining a cup must never silently promote the entrant.

## From an opening table to the next season

1. Allocate separate keys for the regular phase, title bracket and parallel placement contests. Reserve follow-on keys before creating fixtures. Use [the world guide](../WORLD.md) for registration.
2. Write the actual pairings. In a single table of eight, each club meets seven opponents and the fixture count is 8 × 7 / 2 = 28. Two groups of six playing across groups produce 6 × 6 = 36. Playing within those groups once would produce only 30. Check the opponents, not just the number of rounds.
3. Freeze the final classification at the point required by each route. In Rio, the main title, Taça Rio and Grupo X run separate paths. In Pernambuco, retain the Forró output for the next Frevo. A secondary bracket winner does not replace the main champion.
4. Calculate national movements before filtering state qualifiers. In [season.c](season.c), two returning entrants, 64 state places and 30 unused ranking entries fill 96 slots. Two ranking entries already occur in the state lists. Set the first quota to one and the selector rejects it because each state must have two to four places and quotas must total 64. Treat a zero return as failure and discard the partial output.
5. Save the resolved field with its edition. On reload, verify the edition and pyramid before granting a new place. See [calendar and recovery](../calendar/SEASON.md).

## All 27 top flights

These are the opening formats recorded in the Brazilian expansion technical report for the 2026 simulation. They describe the project rules, including adaptations. They do not certify that every branch was played. Read 2×2 → 1×1 as two semi-finals over two legs followed by a single final. Regular counts exclude the brackets.

| Federation and competition | Opening format | Clubs | Regular matches | Title phases (ties × legs) |
| --- | --- | ---: | ---: | --- |
| AC · Campeonato Acreano | Single round-robin table | 8 | 28 | 2×2 → 1×1 |
| AL · Campeonato Alagoano | Single round-robin table | 8 | 28 | 2×2 → 1×2 |
| AM · Campeonato Amazonense | Single round-robin table | 8 | 28 | 2×2 → 2×2 → 1×1. Decisive Barezão ties audited in Revision 1. |
| AP · Campeonato Amapaense | Single round-robin table | 8 | 28 | 2×2 → 1×1 |
| BA · Campeonato Baiano | Single round-robin table | 10 | 45 | 2×1 → 1×1 |
| CE · Campeonato Cearense | Single round-robin table | 10 | 45 | 2×1 → 1×2 |
| DF · Campeonato Candango | Single round-robin table | 10 | 45 | 2×2 → 1×1. Candangão semifinal campaign used for the third-place cut. |
| ES · Campeonato Capixaba | Single round-robin table | 10 | 45 | 4×2 → 2×2 → 1×2 |
| GO · Campeonato Goiano | Three groups of four, cross-group | 12 | 48 | 4×1 → 2×2 → 1×2. Separate relegation ties. |
| MA · Campeonato Maranhense | Single round-robin table | 8 | 28 | 2×2 → 1×2 |
| MG · Campeonato Mineiro | Two groups of six, cross-group | 12 | 36 | 4×2 → 2×2 → 1×2. Inconfidência and conditional Interior decider. |
| MS · Campeonato Sul-Mato-Grossense | Single round-robin table | 10 | 45 | 2×2 → 2×2 → 1×2 |
| MT · Campeonato Mato-grossense | Single round-robin table | 10 | 45 | 2×1 → 2×2 → 1×2 |
| PA · Campeonato Paraense | Two groups of six, cross-group | 12 | 36 | 4×1 → 2×1 → 1×2. Feeds the Copa Grão-Pará. |
| PB · Campeonato Paraibano | Single round-robin table | 10 | 45 | 2×2 → 1×2 |
| PE · Campeonato Pernambucano | Ten-club Frevo table | 10 | 45 | 2×2 → 2×2 → 1×2. Separate Forró pathway into the next Frevo. |
| PI · Campeonato Piauiense | Single round-robin table | 8 | 28 | 2×2 → 1×2 |
| PR · Campeonato Paranaense | Two groups of six, cross-group | 12 | 36 | 4×2 → 2×2 → 1×2. Separate relegation ties. |
| RJ · Campeonato Carioca | Two groups of six, cross-group | 12 | 36 | 4×1 → 2×2 → 1×1. Main bracket shown here, plus Taça Rio and Grupo X. |
| RN · Campeonato Potiguar | Single round-robin table | 8 | 28 | 2×2 → 2×2 → 1×2 |
| RO · Campeonato Rondoniense | Two internal groups of four, home and away | 8 | 24 | 2×1 → 2×2 → 1×2. Includes placement logic for the qualifying route. |
| RR · Campeonato Roraimense | Single round-robin table | 8 | 28 | 2×1 → 1×1 |
| RS · Campeonato Gaúcho | Two groups of six, cross-group | 12 | 36 | 4×1 → 2×2 → 1×2. Separate relegation quadrangular. |
| SC · Campeonato Catarinense | Five opponents per club in the adapted opening grid | 10 | 25 | 4×2 → 2×2 → 1×2. Opening uses the ten-club adaptation. |
| SE · Campeonato Sergipano | Two groups of five, cross-group home and away | 10 | 50 | 2×1 → 2×2 → 1×2 |
| SP · Campeonato Paulista | Four groups of four in the published pairing grid | 16 | 64 | 4×1 → 2×1 → 1×2. Eight first-phase games per club, with a separate title bracket. |
| TO · Campeonato Tocantinense | Single round-robin table | 8 | 28 | 2×2 → 1×2 |

## Lower tiers

The 36 entries below count scheduled fixtures, including irregular fields. A dash means the opening list supplied no separate follow-on key. An odd group can require a bye. For a direct knockout skip league generation entirely.

| Tier | Federation and competition | Opening field | Regular fixtures | Separate follow-on |
|---:|---|---|---:|---|
| 2 | AC · Acreano Série B | 4 | 12 | Yes |
| 2 | AL · Alagoano Segunda Divisão | 6 | 15 | Yes |
| 2 | AM · Amazonense Série B | 7 | 21 | Yes |
| 2 | AP · Amapaense Série B | 12 (6 + 6) | 36 | Yes |
| 2 | BA · Baiano Série B | 10 | 45 | Yes |
| 2 | CE · Cearense Série B | 10 (5 + 5) | 40 | Yes |
| 2 | DF · Candango Segunda Divisão | 7 | 21 | Yes |
| 2 | ES · Capixabão Série B | 10 (5 + 5) | 40 | Yes |
| 2 | GO · Goiano Divisão de Acesso | 10 | 90 | — |
| 2 | MA · Maranhense Série B | 12 (6 + 3 + 3) | 27 | Yes |
| 2 | MG · Mineiro Módulo II | 12 (6 + 6) | 60 | Yes |
| 2 | MS · Sul-Mato-Grossense Série B | 8 | 28 | — |
| 2 | MT · Mato-Grossense Segunda Divisão | 10 (5 + 5) | 20 | Yes |
| 2 | PA · Paraense Série A2 | 12 (3 + 3 + 3 + 3) | 24 | Yes |
| 2 | PB · Paraibano Segunda Divisão | 10 | 45 | Yes |
| 2 | PI · Piauiense Série B | 6 | 15 | Yes |
| 2 | PR · Paranaense Segunda Divisão | 10 | 45 | Yes |
| 2 | RJ · Carioca Série A2 | 12 | 66 | Yes |
| 2 | RN · Potiguar Segunda Divisão | 5 | 20 | — |
| 2 | RO · Rondoniense Série B | 2 | Direct knockout | — |
| 2 | RR · Roraimense Série B | 4 | 6 | — |
| 2 | RS · Gauchão Série A2 | 16 | 120 | Yes |
| 2 | SC · Catarinense Série B | 11 | 110 | — |
| 2 | SE · Sergipano Série A2 | 12 (6 + 6) | 30 | Yes |
| 2 | SP · Paulistão Série A2 | 16 | 120 | Yes |
| 2 | TO · Tocantinense Segunda Divisão | 8 | 28 | Yes |
| 3 | CE · Cearense Série C | 7 | 21 | Yes |
| 3 | GO · Goiano Terceira Divisão | 7 | 21 | — |
| 3 | MG · Mineiro Segunda Divisão | 12 (6 + 6) | 30 | Yes |
| 3 | PA · Paraense Série A3 | 12 (3 + 3 + 3 + 3) | 24 | Yes |
| 3 | PR · Paranaense Terceira Divisão | 11 (4 + 4 + 3) | 30 | Yes |
| 3 | RJ · Carioca Série B1 | 12 | 66 | Yes |
| 3 | RS · Gauchão Série B | 10 | 45 | Yes |
| 3 | SC · Catarinense Série C | 5 | 20 | Yes |
| 3 | SP · Paulistão Série A3 | 16 | 120 | Yes |
| 4 | SP · Paulistão A4 | 16 (8 + 8) | 112 | Yes |

## State cup routes

| Source | Opening format | Output used by the simulation |
|---|---|---|
| Espírito Santo | 9 entrants, 36 matches, two-leg semi-finals and final | Champion to the federation's national cup slot |
| Rio | 24 entrants, staggered entry over five two-leg rounds | Winner toward Série D, runner-up toward Copa do Brasil |
| FGF | Two groups of four, 24 matches, two-leg semi-finals and final | Separate federation feeder |
| Santa Catarina | 9 entrants, 36 matches, two-leg semi-finals and final | Winner toward Copa do Brasil, runner-up toward Série D |
| Paulista | Four groups of four, 48 matches, two-leg knockouts | Winner toward Série D, runner-up toward Copa do Brasil |
| Lotese Governo do Estado | 6 entrants, 15 matches, single semi-finals, two-leg final | Sergipe federation feeder |
| Grão-Pará | Six entrants from the state knockout, five single matches | Champion to the reserved Pará place. Use knockout results and accumulated performance. |

The two finalist destinations are simulation choices. For staggered entry, seed the complete registered field before the first tie. An earlier Rio implementation reused another division's field. Check the competition key and make the January menu list late entrants even before their first match.

## Three regional formats

| Cup | Group fixture calculation | After the groups | Total games |
|---|---|---|---:|
| Verde | Four internal groups of six, 4 × 15 | Four single territorial semi-finals, two two-leg territorial finals and a two-leg overall final | 70 |
| Nordeste | Four groups of five paired across groups, 2 × 25 | Four single quarter-finals, two-leg semi-finals and final | 60 |
| Sul-Sudeste | Two groups of six across groups, 6 × 6 | Two-leg semi-finals and final | 42 |

Keep both territorial champions for national cup access even after the Verde overall final. Nordeste and Sul-Sudeste each supply one title route. The [regional selector](brasil_regional.h) fills the latter two from ordered state quotas and then searches the same block for replacements. The Verde draw uses a stricter rule.

## Run the Copa Verde draw

From this folder in an x64 Visual Studio developer shell, run with assertions enabled.

~~~powershell
cl /nologo /std:c11 /utf-8 test_verde.c
.\test_verde.exe
~~~

[verde.h](verde.h) preserves the host's block selection, ranking, pot shuffle and standings digest. The public wrapper replaces fixed state keys and club lists with inputs. [test_verde.c](test_verde.c) provides synthetic data for 100 seasons.

| Input to verde_draw | Meaning |
|---|---|
| st | Frozen year, pyramid fingerprint, ordered regulation keys and ranked IDs. Zero unused slots. Supply at most 48 entrants per state and distinct keys. |
| states | Twelve ordered keys, six for each territory. The leading federation comes first. |
| north, nn, west, nw | Two rankings for the respective leading federations and their lengths. Supply only eligible registered teams. |
| excluded, ne | IDs already committed elsewhere and the length of that list. |
| out | Four rows of BRREG_GROUP_SIZE. Read the first six entries per row only after success. |

In each territory take two eligible clubs from each of the first five states and one from the sixth. Skip exclusions and duplicates. Take the first unused club in the leading federation's ranking as the twelfth. Rank that entrant alongside the first two state qualifiers. Split the top two between groups and pair the third with the sixth state's entrant. Shuffle the six pairs in three pots, with opposite sides going to different groups.

In the example, excluding 90000 moves 90001 and 90002 into the first two places. Only 90003 remains for the ranking berth. Shortening that ranking to three entries must fail. There is no cross-territory fallback. The wrapper also rejects duplicate teams between territories and leaves the caller's output unchanged on failure.

Reordering even an unused state record may change the digest. Preserve the full record order, year and pyramid fingerprint to replay a draw. The offline wrapper expects registration to be checked upstream. It performs no game lookup, menu update or automatic season rollover.
