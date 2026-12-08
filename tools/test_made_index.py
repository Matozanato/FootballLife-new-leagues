"""python tools/test_made_index.py

08.12.2026: lbservers.made_rel looked through all the plan's leagues for each club (7788 calls at a
Switch on of the GigaPack, ~1 s); a loop now gives it made_index(pl). The folder is the one of the call
without the index, for every place of every league -- two leagues of one name (the first one's names,
as before), "others" without a name, a place past the names, a club of the game (GAME) -- and a league
that is not there is an IndexError either way. No game.
"""
import os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lbservers as S

N = 0


def ok(name, cond):
    global N
    assert cond, name
    N += 1
    print("ok %d - %s" % (N, name))


def main():
    pl = {"world": "_W", "leagues": [
        {"name": "Liga A", "club_names": ["Dinamo", "Hajduk/Split", "", "Rijeka"]},
        {"name": "Liga B", "club_names": ["Osijek"]},
        {"name": "Liga A", "club_names": ["Other first", "Other second"]},
        {"name": "Liga C"}],
        "others": [{"club_names": ["Free 1", "Free 2"]}, {"name": "Other clubs", "club_names": ["Late"]}]}
    mi = S.made_index(pl)
    calls = 0
    same = True
    for p in pl["leagues"] + pl["others"]:
        league = p.get("name") or "Other clubs"
        for k in range(6):
            calls += 1
            same &= S.made_rel(pl, "_W", league, k) == S.made_rel(pl, "_W", league, k, mi)
    ok("every place of every league: the folder of the call without the index (%d)" % calls, same)
    ok("two leagues of one name: the first one's names", S.made_rel(pl, "_W", "Liga A", 0, mi) == "_W\\Liga A\\Dinamo")
    bad = []
    for idx in (None, mi):
        try:
            S.made_rel(pl, "_W", "No such league", 0, idx)
        except IndexError:
            bad.append(True)
    ok("a league that is not there: IndexError with and without the index", bad == [True, True])
    real = S.replaced_clubs
    S.replaced_clubs = lambda p: {4001: ("Club X", "", None)}
    try:
        ok("a club of the game", S.made_rel(pl, "_W", S.GAME, 4001, mi) == S.made_rel(pl, "_W", S.GAME, 4001))
    finally:
        S.replaced_clubs = real
    print("1..%d" % N)
    print("all passed")


if __name__ == "__main__":
    main()
