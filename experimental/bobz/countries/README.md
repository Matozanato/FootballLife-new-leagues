# Building a national pyramid and feeding two continental cups

[From continental champions to two world tournaments](WORLD_CUPS.md)

These case studies describe BobZ96 development builds for Football Life 2027, including different season profiles. They document decisions in the code, not current federation rules. Check your edition before adopting any quotas. The parent project is FL Mod Studio by Matozanato and contributors. The C/D structure builds on nissindiaz's work in PR 161 and earlier cup research in PR 156. BobZ integrated the state and regional pathways, registration, calendar and rollover. Powered by FL ModStudio.

## Start with the actual field selector

From the repository root in an x64 Visual Studio Developer PowerShell, compile the production header directly into the example. Keep assertions enabled.

    cl /nologo /std:c11 /Inative countries\qualify.c
    .\qualify.exe

Expect "96 qualified, 3 invalid requests rejected, both divisions updated". On a C11 host without Windows exports use compiler flags -std=c11 -Inative and compile countries/qualify.c. The example uses only synthetic IDs. [qualify.c](qualify.c) calls the original [qualification routines](../native/brasil_qualificacao.h), including the exact field-size and duplicate guards. See [season.c](../native/season.c) for the cup and schedule setup. Neither test installs a DLL.

### 1. Define the competitions in your own world

1. Build in a disposable Mod Studio world. Register the country and its clubs in your own database. Inspect the Competition table for a free competition ID (CID). Assign an independent regulation key (RID) to each phase in CompetitionRegulation. Follow existing country and federation links for your target. Changing a display name alone does not create a playable league.
2. Populate CompetitionEntry with your permanent team IDs and unique entry order per competition. Check every participant against Team. Keep the short-lived career references out of the recipe. Build both divisions before linking them. Use distinct RID values for same-size groups in the same calendar.
3. Export your world, then validate the **active** fl26world.txt. In the historical integration the SiderAddons/modules copy and livecpk copy had to agree. brasil_config.lua dispatched xline to fl26brasil.dll and jline to fl26join.dll. The command names below describe this integration. Stock installations need the corresponding reader and exports. The extracted headers alone cannot register a new country in the editor.
4. Validate the recipe before launch. Require every referenced RID to exist, every team in a fixture to be registered and each phase to have a source and an opening condition. Do not overwrite the generated world with another project's recipe.

### 2. Schedule a four-team group

Use the following synthetic single round robin as one recipe line. Substitute a free registered RID for 791 and your team IDs for 101 through 104.

    xline fl26_swiss_brgrid 791 4 3 6 1 101 104 1 102 103 2 103 101 2 104 102 3 101 102 3 103 104

The first four words are regulation, participant count plus flags, rounds and match count. Each remaining triple gives round, home and away. To call [brasil_grid.h](../native/brasil_grid.h) directly, pass those 22 numeric words and their count to fl26_swiss_brgrid. Require a return of six. For two legs use 516 (4 plus flag 512), six rounds and twelve games. Append reversed fixtures with round numbers increased by three. A grid orders matches. The calendar must still allocate dates. In the full build br_dates and br_fixture_days handle date overrides. Avoid scheduling a knockout on the last group date.

For a regional cup, collect state standings after the last relevant match, filter excluded teams, take the applicable quotas and use the remaining order for replacements. [brasil_regional.h](../native/brasil_regional.h) contains the regional selection code. To seed semifinals from two groups, wait for both to close, pair A1 with B2 and B1 with A2, then take the winners. If the regulation uses aggregate campaign rank, sort all eligible teams before pairing. Do not infer the winner from an unfinished table. Verify ties on the exact criteria of the edition, including whether wins precede goal difference.

### 3. Apply access and relegation together

The native fl26_join_brstate_move vector consists of five counts (upper, lower, relegated, promoted, target upper), both complete source lists, then the departures from each list. In qualify.c the last two words remove 103 from the upper tier and promote 201. Both outgoing IDs must occur in their source. The return buffer begins with both new sizes, then surviving upper teams and arrivals, then surviving lower teams and arrivals. An eight-word result represents six clubs. Commit both lists together only after checking the result. Change 201 to 103 in the outgoing lower list to exercise a wrong-origin rejection.

Keep state and national registrations separate. Snapshot all final standings before changing any adjacent division. Resolve playoff outcomes against that snapshot, compute each final list and check conservation across the entire pyramid. A promoted club remains eligible for its own state championship unless a separate rule excludes it.

## Brazil

### State leagues into Serie D

In the published C example, two Serie C relegations enter first. The selector also accepts six. There are exactly 27 state lists. Each quota is two to four and the total must be 64. Ten quotas of three and seventeen of two are a synthetic distribution. Supply extra names after the nominal cutoff. In the example 1000 is already ineligible, so the first state admits 1001, 1002 and 1003.

The fl26_join_brd_qualify input contains these blocks in order:

| Block | Wire format in unsigned 32-bit words |
| --- | --- |
| Exclusions | count up to 68 followed by IDs |
| Relegations | count and IDs |
| States | repeat quota, ordered list length and full list 27 times |
| Previous last 32 | exactly 32 IDs without a count |
| National reserves | count followed by IDs, ending exactly at the buffer boundary |

After the state routes, the last 32 contribute unique eligible clubs. In the test two already have a route or exclusion, leaving 30. That gives 2 + 64 + 30 = 96. Replacing the duplicate with an additional eligible club makes the field overflow and the selector refuses it. National reserves fill shortages. The internal brd_assemble also supports a protected league champion, a selective qualifier and geographic replacements. The compact exported vector does not pass those optional inputs. With no region map, a short state list fails immediately.

The historical Serie D builder opened 16 groups of six with home and away legs, 480 games. The sdko path grouped seven knockout rounds under a single regulation, with a quarterfinal repechage, 130 matches and six promotion places. Check both defeated and winning quarterfinalists. Serie C used a season-dependent rshape and cquad path. One profile produced 276 regular games, two groups of twelve games each and two final games. A later shape used two groups of fourteen with 182 games each. Recompute the shape before constructing next season's entries.

### Copa do Brasil

[brasil_copa.h](../native/brasil_copa.h) separates qualification, seed, draw and takeover. Start from cup() in season.c. The qualification vector supplies 20 top-flight entrants, six ranked title routes, 27 state lists worth 102 slots and a replacement ranking. Each title route may need a fallback when its first candidate is already in the field.

| Phase | New | Field after previous winners | Date slots |
| --- | ---: | ---: | ---: |
| 1 | 36 | 36 | 1 |
| 2 | 66 | 84 | 1 |
| 3 | 6 | 48 | 1 |
| 4 | 0 | 24 | 1 |
| 5 | 20 | 32 | 4 |
| 6 | 0 | 16 | 4 |
| 7 | 0 | 8 | 2 |
| 8 | 0 | 4 | 2 |
| 9 | 0 | 2 | 1 |

Pass RID, year and nine groups of four day numbers to fl26_swiss_brcup. Dates must increase from 1 to 364. Set unused cells to zero. Require nine accepted phases. Seed with the year and 128 unique IDs, then install the route for every later phase before takeover. Each round record holds at most 16 ties, so the 42 ties in phase two need three records. Preserve a single regulation across these records. At re-entry, recognize completed records before scheduling another draw. The reference integration persisted the edition, field fingerprint and integrity information in a cup sidecar. Test interruption after a draw and before its first match.

## Nine other implementations and how to port them

The filenames and callbacks below identify the original integration points. Country-specific runtime files referenced here may be absent from this source selection. Use the numeric examples as structural targets, never as a list of clubs. Each exercise changes one outcome so that a hardcoded opening field cannot pass.

### Argentina — zones and two relegation criteria

The 30-team Primera profile replayed 480 zone games and 30 playoff games. A subsequent 450-game plan changed the pairings. Treat these as distinct calendars. Compute the annual table and multi-season average separately. When the same club is last in both, resolve the second right under the edition's rule before calling lpf_trocar in liga_profesional_join.h. Primera Nacional used two zones of 18. The zone leaders play for the first promotion and the Reducido decides the second. Route the bottom two of each zone to their appropriate branches. virada_argentina.h keeps metropolitan and federal destinations distinct. Reverse the Reducido final and verify that the first promotion stays put.

### Bolivia — cross-group games

Start with 16 elite teams, 30 rounds and 240 league games. Feed the current elite into Copa Pacena after promotion. Four groups of four playing twice internally yield 48 matches. The cup profile had 64 before knockout, so add the 16 cross-group matches explicitly. Four quarterfinals, two semifinals and one final over two legs add 14. Change one elite entrant and verify all 78 matches refer to the new field. simon_movimentos.h handles the lower-tier exchange. If discipline breaks a tie and cards are unavailable, stop adjudication rather than guessing.

### Chile — a playoff winner over the nominal runner-up

In chile_primera_join.h the native mover could not read a final table for a phased competition. The January exchange therefore reads the top division's bottom two and obtains the lower champion from fl26_swiss_ch_ascenso_order and the playoff winner from fl26_swiss_ch_liguilla_winner. Positions two through eight are the playoff pool. Promote the seventh-place club in a controlled replay. Check the runner-up remains below and a subsequent chain pass produces no second exchange. Read the national cup separately via fl26_swiss_chcup_fechamento.

### Colombia — different second stages within one year

The professional fields had 20 and 16 teams. Each semester has 190 and 120 regular matches respectively. In the top tier the first semester uses two-legged quarterfinals through final, 14 games. The second uses two four-team groups with return legs, then a final between the group winners. Feed both champions and the 20-team reclassification into fl26_swiss_col_liga_fechamento's consumer. Read the cup independently with fl26_swiss_betcup_fechamento. Test a repeated champion and ensure the continental allocator does not count that identity twice. colombia_ascenso_join.h covers the promotion boundary.

### Ecuador — splits with carried points

After 240 games, split 16 teams into six for the title, four for the continental route and six for survival. Split the second division's twelve into two six-team groups after 132 games. A double round robin in each of these five groups adds 132 games combined. Carry the first-stage totals forward exactly once. Apply edition-specific points penalties before seeding. In ascenso_ec_join.h reconcile the second tier with its feeders. Replay a case where an ineligible affiliate finishes first and verify the next eligible team takes the promotion. fl26_swiss_ec27_fechamento supplies the top two and ordered 16 for the following year.

### Paraguay — relegation changes the source of promotion

The Intermedia exchange in apf_intermedia_join.h uses a 16-team middle tier and a 14-team interior branch. Classify each of the three relegated clubs by destination. With one interior destination, promote two metropolitan teams and the interior champion. With two, take one metropolitan and two interior teams. With three, take the top three interior teams. Zero uses the special metropolitan growth and interior reserve path. If extra interior qualifiers cannot be resolved, the original fallback reroutes affected relegations to the metropolitan branch. Log and test that fallback separately from normal movement.

### Peru — annual ranking changes the bracket

In liga1_runtime.h, pe1_plano starts from the top two of the annual table and adds semester winners found in places three through eight. Two distinct additional winners produce fourth seed versus first and third versus second. With one additional winner, one finalist advances directly. With the same winner in both semesters, the routine requires that club to lead the annual table before certifying it. Exercise that guard by changing only the annual leader. Read the ordered 18 via fl26_swiss_pe1_fechamento. Keep the Copa Peru local qualification tree independent of the first-division playoff.

### Uruguay — separate annual and intermediate outputs

The fl26_swiss_ur1_fechamento consumer needs a buffer of 20 permanent IDs in the next calendar year. Preserve champion, runner-up, two Inicial or Intermedio finalists and the 16 annual positions in that order. The same identity may appear in several roles. Do not deduplicate the source record. A downstream cup selecting the league winner and the intermediate representative can fall back to the other finalist when the first repeats. Test that substitution without modifying the annual table. fl26_swiss_aucup_fechamento supplies the separate domestic cup pair.

### Venezuela — semester finals and an overall decision

Fourteen teams produce seven games on each of thirteen dates, 91 per semester. Follow futve_finais_runtime.h by giving the two semester group stages separate records, then resolve each semester final before opening the overall decision. Store the winner by semester and year. Change the second final while leaving the first unchanged. Check both records after reload. Include the repeated-winner case in the edition's final eligibility rules before creating a match against the same opponent.

## Libertadores and Sudamericana

1. Keep closing tables before season cleanup. The historical consumers in contrato_continental.py distinguish a result containing permanent IDs from a career table containing live references. Convert at the boundary once. Check output length and edition before allocating a berth.
2. For a first season without completed results, abertura_continental.h accepted a year, regulation and ordered opening entries. A synthetic example is shown below. Zero means dynamic. Named entries must be unique, below 262144 and resolved in the target world. The first-entry callback accepts at most 48 positions per line. Use the appropriate registered preliminary phase in place of 792.

       xline fl26_swiss_first_entry 2042 792 1001 0 1003 0

3. The opening edition modeled 47 entrants in Libertadores and 44 in Sudamericana across entry paths. Do not put every entrant in the group stage. Keep preliminary winners and third-stage losers linked to match results. A year-specific opening override must expire.
4. In the normal cont_build path, reserve both continental titleholders before domestic access. Maintain one used set. A zero starting rank denotes a cup winner. If missing or already selected, read the alternate league from first place. A ranked route scans the retained table from its declared rank and skips used clubs. For example, if 101 holds a continental trophy and wins the cup, and the alternate order is 101, 102, 103, the cup fallback selects 102. A later league route starting first must then select 103. Check each country's eligibility and destination separately.
5. Follow the preliminary progression and then check 32 distinct group entries in each competition. Compare the actual written lists to the computed lists. A historical fault test showed that a successful writer return could mask a 31-team field. Test all ten champions, redirected berths and loser transfers even if the menu displays only one source.

## Installation and season acceptance

Build the published C examples in isolation. For an integrated port, rebuild the matching host with its original toolchain and include the selected headers once. Keep one owner for each exported function. Check exports against the xline and jline names before configuring the reader. Install only in a disposable Sider profile with your own database and compatible executable. The examples are not replacements for fl26brasil.dll or fl26join.dll. The full loader, game-specific registration hooks and country data must be supplied by the host.

Start a new Master League. Inspect registered clubs, group standings, dates and knockout pairings. Save before the final match and after the draw. Replay with a different champion, reload the earlier save without closing the process, then repeat from a fresh process. Compare entrants, advancement routes, number of game records and calendar dates. Advance two year boundaries. Repeat in Become a Legend. For August-to-May ports, also reload in December and verify that January games still count in the same split table. A successful Brazilian January rollover does not establish compatibility with that calendar.

## Compile the actual continental allocator and domestic exchanges

[Selected production functions](routes.h) include cont_build, the first-entry parser and lookup, pe1_plano and three native exchanges. These are extracts from the development sources. The opening group regulation is now supplied by the host through FE_LIBGROUP. [routes_test.c](routes_test.c) provides a synthetic host, not a game loader. From the repository root run the following in an x64 Developer PowerShell.

    cl /nologo /std:c11 countries\routes_test.c
    .\routes_test.exe

1. Use the first-entry example above. At year 2042 the named group places are 1001 and 1003. The explicit opening list replaces ordinary Libertadores access in this builder. Other paths still need their own providers. The parser rejects a duplicate and retains the earlier valid line.
2. Advance the supplied calendar to 2043. The override expires. The cup holder duplicates a reserved continental winner. The alternative league supplies 102 and Sudamericana takes 103. Change cup_winner to return key(104) and expect 104 and 102 respectively. Restore the original assertions afterward.
3. Pass the annual table and semester champions to pe1_plano. Check the resulting pairs, then try the repeated champion outside first place. The code rejects the inconsistent table.
4. Compare lpf_trocar, asc_ec_trocar and apf_bc_trocar. Argentina takes separate arrays of relegated and promoted IDs. Ecuador and the Paraguayan B/C boundary take four IDs with promoted teams first. Each swaps the full career references in place after checking both sources. The Paraguayan B/C helper is separate from the Intermedia geographic rule.

For host integration include the header once at the corresponding definitions in a compatible source tree. Remove the old definitions of these same functions there. Supply the actual host's registration lookup, titleholders, access table, retained standings and calendar. The example's key function invents row numbers and must never be used in a career. The test bypasses the live team array, so it cannot validate row movement, writing the final groups, third-phase loser routing or save persistence.

[Build a 48-team national tournament](../national/README.md)
