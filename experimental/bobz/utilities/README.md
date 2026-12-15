# Offline tools for patchmakers

Powered by FL ModStudio · BobZ96 · [Developer tutorial](../LAB.md)

Use Python 3.11+ with standard library modules. Run these commands from the root. They require no game files.

~~~powershell
python -B utilities/test_matching.py
~~~

## Comparing independent databases

An identifier shared by two projects can refer to different people. [matching.py](matching.py) extracts the scoring stage from the BobZ comparator. The public version assumes no trusted shared ID range. It excludes source databases, importers, photos and generated reports.

1. Prepare dictionaries keyed by integer IDs as shown in [test_matching.py](test_matching.py). Normalize names with `norm`. It folds case, strips accents and standardizes punctuation. Supply n for the normalized name, c for the normalized shirt name, nac for nationality, idade for age, alt for height in centimetres and pos for position. Ensure country and position codes mean the same thing on both sides.
2. Call `casar_clubes(source_clubs, source_people, target_clubs, target_people)`. Each club needs nome and elenco, a list of pairs beginning with the person's ID. A normalized name alone can return I. In the test, four shared names with matching club names change the result to C.
3. Build a mapping from each source person to candidate target IDs on the corresponding club. Pass it as the third argument of `casar_jogadores`. The result maps source IDs to target ID, score and confidence class. The matcher gives priority to compatible same-club candidates and allocates each target at most once. This greedy selection can miss a better global assignment.

| Signal | Example score |
|---|---:|
| Exact normalized name | 50 |
| Same nationality | 20 |
| Same age | 15 |
| Height difference up to 2 cm | 8 |
| Same position | 5 |
| Same club | 22 |

The synthetic same-club example totals 120. Scores below 60 do not enter the candidate list. The normal high-confidence path needs at least 85, adequate name evidence and a margin of eight over the next candidate when present. A unique compatible teammate can qualify via the separate age and height rule. In the test, two equally plausible names without club evidence receive I. Treat both C and I as review signals. Never rewrite identities solely from a score.
