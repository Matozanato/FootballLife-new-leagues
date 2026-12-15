# Link national leagues, regional cups and qualifiers

BobZ96 experimental offline competition models. Powered by FL ModStudio. Preserve the license and credits. These are edition-specific policies under development. Verify the rules applicable to your season. No official membership list, guest, ranking, host code or score is supplied.

Run `python -B test_routes.py` here with Python 3.10 or newer. The [worked example](test_routes.py) uses the helpers in [mundial.py](mundial.py). Supply unique, stable association keys. Pass tables in finishing order, rankings best first and draws as ordered groups. Keep a separate eligible field per tournament.

## European route

1. [regionais.py](regionais.py) offers uefa_groups for dated rows (ISO date, group tag such as A1, home, away, goals home, goals away). Use a separate access order and disciplinary data for unresolved ties.
2. Pass the group standings to [nations.py](nations.py) uefa_transition with a full membership list. A, B and C each start with four groups of four. D has two groups of three. The bottom two third-place teams and best two fourth-place teams of A face B runners-up. Last-place B teams face C runners-up. Supply both draws and winners. The output consists of three divisions of 18 and the first two places from each A group for finals seeding.
3. Give uefa_2028_matches six teams ordered as three pot pairs. Each team plays its partner twice and four others once. Expect 18 games, three home and three away per team.
4. For [eliminatorias.py](eliminatorias.py) euro2028, give twelve winners, twelve ranked runners-up, the Nations League priority list and four ordered hosts checked against the expected set. At most two hosts take reserved places. Keep the playoff pool separate from direct qualifiers. european_2030_leagues separates A and B from C for the subsequent cycle.

## American route

1. Use concacaf_routes with two groups of six, four of four and three of three. Supply the four seeds separately and include them in the 41-member list. Pass the previous proxima_edicao to detect missing promotion or relegation. Alternatively cnl_2026 expects 106 score rows, a preliminary ranking, group draws, four seeds and the membership list. Ties at an unresolved cross-group cutoff require an additional criterion.
2. Send winners from quartas_A and play_in_AC to gold_prelims. Eight direct places, seven qualifier winners and a guest go into gold_field. Split eight two-team pots across two groups. The four opponents of each team must cover all four bands of adjacent pots. The test builds a valid fixture grid.
3. copa_field filters the overall ranking, excludes the guest and joins six eligible invitees to ten distinct base teams. copa_quarters crosses the top two of A and B and of C and D. two_legs optionally considers away goals before extra time and penalties.
4. For the separate concacaf_2030 route, start with 35 eligible entries. The first 13 join eleven winners. Six groups of four feed three groups of four. Six qualify directly. The top two third-place teams contest a playoff place.

The tests exercise division conservation, draw counts, qualifier selection, fixture bands, cup crossovers, away goals and invalid results. They do not replay an entire dated confederation season, validate a native save, assign squads or certify in-game eligibility.
