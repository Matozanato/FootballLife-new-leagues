# Two international club tournaments from one history

[Continental qualifying](README.md) · [Python implementation](clubes.py) · [Synthetic example](test_clubes.py)

The annual Intercontinental Cup uses six champions from one year. The four-year Club World Cup uses four completed editions of each confederation's competition. Keep the two calendars and qualification queries separate. This is the offline simulator used for development. It does not install an in-game tournament.

## Run eight seasons

Use Python 3.11+ with SQLite support. From the root run `python -B countries/test_clubes.py -v`. The example creates two independent temporary careers. It plays eight annual tournaments, builds the 2029 and 2033 fields, then restores a synthetic checkpoint from 2028. The second career must remain empty. After restoration the 2032 query must fail because the later results are gone.

The simulation projects the 2025 allocation forward as a configurable assumption. Supply the host, tie breaks, rankings and pots for your own edition. Do not infer future official regulations from the defaults.

## Feed results

1. Give each career branch a new UUID and pass its private storage directory and UUID string to `abrir`. The returned SQLite connection belongs to that career. Close it after use.
2. Convert each continental campaign to points with `pontos`. The stage count includes the group stage. UEFA awards two per win, one per draw, four for group participation, five for reaching the round of 16 and one per stage beyond the second. The other model awards three per win, one per draw and three per stage. Three wins, one draw and three stages including the round of 16 give 17 and 19 respectively.
3. Call `temporada(db, year, conf, champion, scores)` once per confederation. The champion must occur in the ID-to-points mapping. Replaying a season replaces its edition. Give the annual knockout callback a winner from the two participants, including penalties.
4. After four complete years call `participantes(db, last_year, host, associations, tie_order)`. Use globally distinct association keys. Lower tie-order numbers win. Missing decisive tie orders stop selection.

| Confederation | UEFA | CONMEBOL | AFC | CAF | CONCACAF | OFC | Host |
|---|---:|---:|---:|---:|---:|---:|---:|
| Places | 12 | 6 | 4 | 4 | 4 | 1 | 1 |

Count unique champions first. Repeated winners release ranking places. Ranking additions stop at two clubs per association, while already qualified champions keep their places. Oceania selects by four-year points among its champions. The host must be an additional distinct club. A duplicated host raises an error so the caller can apply the edition's actual replacement rule.

## Draw, play and restore

Pass four pots of eight distinct entrants into `sorteio`. The example slices the selected list for convenience. Production seeding belongs to the caller. Supply a seed and optional allowed groups per entrant. Each group must contain four different associations and at most one representative per confederation except UEFA, which permits two.

`mundial` requests scores for six games per group. Equal points trigger a head-to-head table reapplied to unresolved subgroups. Remaining ties use overall goal difference, goals scored, conduct and finally an explicit draw order. Match 49 pairs the Group A winner with the Group B runner-up. The eight round-of-16 winners feed four quarter-finals, two semi-finals and the final. A completed edition has 48 + 15 = 63 games.

`intercontinental` alternates the AFC and CAF entry order by year. OFC starts in the preliminary tie. The Africa–Asia–Pacific winner meets the winner of the Americas. The challenger then faces UEFA. Exactly five results are recorded.

`copia_save` hashes a checkpoint file and stores a separate SQLite snapshot under the career UUID. With `restaurar=True` it replaces the working simulation database from that snapshot. Use a disposable file as shown in the test. No game save is needed. Save filenames alone cannot distinguish reused slots. Never distribute the SQLite files or private inputs.
