# Conference League · keeping opponents while correcting home advantage

The 0.4.1b grid had 36 positions. In the development comparison, 24 positions had both fixtures home or both away against at least one pair of pots. An overall count of three home games could still hide the problem. BobZ96 adjusted the orientation of 51 games without moving fixtures or changing opponents in the FL Mod Studio table.

## Verify without a game

Run `python -B runtime/test_swiss.py -v` from the repository root. [The test](test_swiss.py) reads only the public [position grid](fl26swiss_table.h). It rejects a reversed match and a repeated pairing.

| Invariant | How to calculate it |
|---|---|
| 108 games | 36 positions × 6 opponents / 2 |
| Six opponents from six pots | Integer-divide the opponent's zero-based position by 6. Expect each result from 0 through 5 once. |
| One home and one away per pair of pots | Divide the same position by 12. Each of the three blocks must occur once in each direction. |
| Six playing rounds | Divide the internal date index by 2. Each club must appear exactly once per round. |

Follow position 0. It travels to positions 35, 16 and 10 and hosts 27, 23 and 1. The opponents fall into blocks 2, 1 and 0 in both directions. These numbers represent draw positions, never database team IDs.

## Reconstruct the change

Use the [runtime driver](README.md) or run `python -B runtime/montar_swiss.py ../pack/modules/fl26swiss.dll ../trial/fl26swiss.dll` with an existing separate output directory and a new filename. The script checks the original digest and locates one matching table. It compares each date and unordered pair before writing. A change of venue swaps two bytes per fixture, so 51 reversals explain 102 changed bytes. The build driver checks the final digest.

This adjustment has a narrow scope. In a separate qualification investigation a preliminary winner was also selected on merit, leaving only 35 distinct entrants and 102 games. Confirm that completed qualifying ties retain their winners before reallocating vacancies. Test other continental fields for unchanged membership and order. A balanced grid cannot repair a duplicate entrant. Trophy selection and ceremony support also require independent verification. See the upstream [qualification discussion](https://github.com/Matozanato/FootballLife-new-leagues/issues/152).
